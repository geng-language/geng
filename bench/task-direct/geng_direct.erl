%% m2-beam-toptier.md §TT42: a task's sequential parts as plain Erlang calls.
%%
%% A prototype, for measuring only. A task is a fun of one argument, which
%% answers two ways:
%%
%%   T(run)    runs the task here, on this process's own stack, and returns its
%%             value; a failure is `throw({geng_fail, E})` and a cancellation
%%             `throw({geng_cancel, Why})`
%%   T(node)   the node `geng_rt` would have built (§E18.1), whose inner tasks
%%             are funs again, for a scope's children, which the interpreter
%%             runs because a child that waits cannot be suspended on a stack
%%             of its own (`hybrid.diff` teaches `geng_rt` to ask for it)
%%
%% So `andThen` is a call and a tail call, a failure unwinds the Erlang stack
%% to the nearest `onError`, a bracket is a `try`, and a wait is a `receive` in
%% place: a tree of one runs with no scheduler at all. A scope, a race and a
%% `map2` run a `geng_rt` tree nested in this one, as a wait.
%%
%% What it leaves out, since nothing measured needs it: D447's extern-twice
%% report, contexts (D449), `spawn` and `kill` from direct code, sources, and
%% a kill that reaches a nested scope's scheduler, which exits the process
%% where the design would unwind the direct stack.
-module(geng_direct).

-export([task_succeed/1, task_fail/1, task_and_then/2, task_on_error/2,
         task_bracket/3, task_concurrent/1, task_race/2, task_map2/3,
         task_spawn/1, task_kill/1, task_context/0, task_with_context/2,
         extern/2, extern/3, binding/1, request/4, call/3, run/1, run/2]).

-dialyzer({no_improper_lists, [wait/2, request/4, drop_request/1, call/3, call_wait/5]}).

%% ---------------------------------------------------------------------------
%% The constructors, one closure each
%% ---------------------------------------------------------------------------

task_succeed(V) ->
    fun(run) -> V; (node) -> {succeed, V} end.

task_fail(E) ->
    fun(run) -> throw({geng_fail, E}); (node) -> {fail, E} end.

%% The continuation's task is run by a tail call, so a loop of `andThen`s runs
%% in constant stack, as the interpreter's does.
task_and_then(K, T) ->
    fun(run) -> (K(go(T)))(run); (node) -> {and_then, K, T} end.

%% `catch` clauses are outside the protected part, so the handler's task is a
%% tail call too.
task_on_error(K, T) ->
    fun(run) ->
            try go(T)
            catch throw:{geng_fail, E} -> (K(E))(run)
            end;
       (node) -> {on_error, K, T}
    end.

task_bracket(Acquire, Release, Use) ->
    task_and_then(fun(R) -> bracket(fun() -> Release(R) end, Use(R)) end, Acquire).

%% The release runs whichever way the task ends, a cancellation included, and
%% with kills held off while it runs (§E18.5: a release is waited for).
bracket(Rel, T) ->
    fun(run) ->
            try go(T) of
                V -> release(Rel), V
            catch
                Class:Reason:Stack -> release(Rel), erlang:raise(Class, Reason, Stack)
            end;
       (node) -> {bracket, Rel, T}
    end.

release(Rel) ->
    put(geng_mask, mask() + 1),
    try go(Rel())
    after
        put(geng_mask, mask() - 1)
    end,
    case {mask(), erase(geng_held)} of
        {0, {Why, Cancel}} -> cancelled(Why, Cancel);
        {_, undefined} -> ok;
        {_, Held} -> put(geng_held, Held)
    end.

mask() ->
    case get(geng_mask) of undefined -> 0; M -> M end.

%% A task handed over by the interpreter's world -- an answer, a node -- or a
%% fun of this one.
go(T) when is_function(T, 1) -> T(run);
go({succeed, V}) -> V;
go({fail, E}) -> throw({geng_fail, E});
go(Node) -> nested(Node).

%% ---------------------------------------------------------------------------
%% Scopes: a `geng_rt` tree nested in this one, which is a wait
%% ---------------------------------------------------------------------------

task_concurrent(Tasks) ->
    Node = geng_rt:task_concurrent(Tasks),
    fun(run) -> nested(Node); (node) -> Node end.

task_race(First, Rest) ->
    Node = geng_rt:task_race(First, Rest),
    fun(run) -> nested(Node); (node) -> Node end.

task_map2(F, A, B) ->
    Node = geng_rt:task_map2(F, A, B),
    fun(run) -> nested(Node); (node) -> Node end.

task_spawn(T) -> geng_rt:task_spawn(T).
task_kill(G) -> geng_rt:task_kill(G).
task_context() -> geng_rt:task_context().
task_with_context(C, T) -> geng_rt:task_with_context(C, T).

nested(Node) ->
    case geng_rt:run(Node, get(geng_parent)) of
        {ok, V} -> V;
        {error, E} -> throw({geng_fail, E})
    end.

%% ---------------------------------------------------------------------------
%% Waits
%% ---------------------------------------------------------------------------

extern(Label, Start) ->
    fun(run) ->
            Token = make_ref(),
            Self = self(),
            Cancel = Start(fun(V) -> answer(Self, Token, {succeed, V}) end,
                           fun(E) -> answer(Self, Token, {fail, E}) end),
            wait(Token, Cancel);
       (node) -> {extern, Label, Start}
    end.

%% An extern with a direct form as well (directx/): run in place, `Direct()`
%% does the whole wait itself and answers `{succeed, V}` or `{fail, E}`; as a
%% node, for a scope's child, it is the extern it always was.
extern(Label, Start, Direct) ->
    fun(run) -> go(Direct()); (node) -> {extern, Label, Start} end.

binding(Start) ->
    fun(run) ->
            Token = make_ref(),
            Self = self(),
            wait(Token, Start(fun(T) -> answer(Self, Token, T) end));
       (node) -> {binding, Start}
    end.

%% An answer given in this process is kept in one slot, as `one/5`'s is.
answer(Self, Token, T) ->
    case self() of
        Self -> put(geng_d, {Token, T});
        _ -> Self ! {geng_d, Token, T}
    end,
    ok.

wait(Token, Cancel) ->
    case get(geng_d) of
        {Token, T} -> go(T);
        _ ->
            Reqs = requests(),
            Parent = get(geng_parent),
            receive
                {geng_d, Token, T} -> go(T);
                {geng_d, _, _} -> wait(Token, Cancel);
                {[alias | R], _} = Msg when is_map_key(R, Reqs) ->
                    answered(R, Msg), wait(Token, Cancel);
                {'DOWN', R, process, _, _} = Msg when is_map_key(R, Reqs) ->
                    answered(R, Msg), wait(Token, Cancel);
                {geng_kill, From, KRef} ->
                    cancel({kill, From, KRef}, Cancel, Token);
                {'EXIT', Parent, Why} when Parent =/= undefined ->
                    cancel({exit, Why}, Cancel, Token);
                {'EXIT', _, normal} -> wait(Token, Cancel);
                {'EXIT', _, Reason} -> exit(Reason)
            after next_deadline(Reqs) ->
                expire(Reqs), wait(Token, Cancel)
            end
    end.

%% A kill during a release is held until the release is done (§E18.5).
cancel(Why, Cancel, Token) ->
    case mask() of
        0 -> cancelled(Why, Cancel);
        _ -> put(geng_held, {Why, Cancel}), wait(Token, none)
    end.

%% The wait's own cancel goes first, and what it hands back is waited for,
%% then the stack unwinds through every bracket, innermost first.
cancelled(Why, Cancel) ->
    case is_function(Cancel, 0) of
        true ->
            case Cancel() of
                T when is_tuple(T); is_function(T, 1) -> go(T);
                _ -> ok
            end;
        false -> ok
    end,
    throw({geng_cancel, Why}).

%% ---------------------------------------------------------------------------
%% D445's request, for a direct wait; inside a nested scope it is the
%% interpreter's, since its scheduler is the one receiving
%% ---------------------------------------------------------------------------

request(Server, Request, Milliseconds, OnAnswer) ->
    case get(geng_queue) of
        undefined ->
            R = erlang:monitor(process, Server, [{alias, demonitor}]),
            _ = erlang:send(Server, {'$gen_call', {self(), [alias | R]}, Request}, [noconnect]),
            Deadline = erlang:monotonic_time(millisecond) + Milliseconds,
            put(geng_dreqs, maps:put(R, {Deadline, OnAnswer}, requests())),
            case get(geng_dsoon) of
                Soon when is_integer(Soon), Soon =< Deadline -> ok;
                _ -> put(geng_dsoon, Deadline)
            end,
            fun() -> drop_request(R), ok end;
        _ ->
            geng_rt:request(Server, Request, Milliseconds, OnAnswer)
    end.

requests() ->
    case get(geng_dreqs) of undefined -> #{}; Reqs -> Reqs end.

set_requests(Reqs) when map_size(Reqs) =:= 0 -> erase(geng_dsoon), erase(geng_dreqs);
set_requests(Reqs) -> put(geng_dreqs, Reqs).

answered(R, Msg) ->
    {{_, OnAnswer}, Reqs} = maps:take(R, requests()),
    set_requests(Reqs),
    case Msg of
        {'DOWN', R, process, Server, Reason} -> OnAnswer({error, {Reason, Server}});
        {_, Reply} -> erlang:demonitor(R, [flush]), OnAnswer({reply, Reply})
    end.

next_deadline(Reqs) when map_size(Reqs) =:= 0 -> infinity;
next_deadline(_) -> max(0, get(geng_dsoon) - erlang:monotonic_time(millisecond)).

expire(Reqs) ->
    Now = erlang:monotonic_time(millisecond),
    [begin drop_request(R), OnAnswer(timeout) end
     || {R, {D, OnAnswer}} <- maps:to_list(Reqs), D =< Now],
    case [D || {D, _} <- maps:values(requests())] of
        [] -> erase(geng_dsoon);
        Ds -> put(geng_dsoon, lists:min(Ds))
    end,
    ok.

drop_request(R) ->
    set_requests(maps:remove(R, requests())),
    erlang:demonitor(R, [flush]),
    receive {[alias | R], _} -> ok after 0 -> ok end.

%% `Beam.Client.call`'s direct form: `gen_server:call`'s receive, with the
%% two things a Geng wait must also take -- a kill and its parent's exit --
%% and a reply matched by its request only, as D404 asks. It answers what
%% `geng_client:call` would have handed `Succeed` or `Fail`.
call(Milliseconds, {pid, Server}, Request) ->
    R = case get(geng_selfreply) of
        true -> R0 = erlang:monitor(process, self(), [{alias, demonitor}]), self() ! {[alias | R0], 1}, R0;
        _ -> R0 = erlang:monitor(process, Server, [{alias, demonitor}]),
             _ = erlang:send(Server, {'$gen_call', {self(), [alias | R0]}, Request}, [noconnect]), R0
    end,
    call_wait(R, Server, Milliseconds, none, get(geng_parent)).

call_wait(R, Server, Ms, Deadline, Parent) ->
    receive
        {[alias | R], Reply} ->
            erlang:demonitor(R, [flush]),
            {succeed, Reply};
        {'DOWN', R, process, _, Reason} ->
            {fail, call_error(Reason, Server)};
        {geng_kill, From, KRef} ->
            call_cancel(R, {kill, From, KRef});
        {'EXIT', Parent, Why} when Parent =/= undefined ->
            call_cancel(R, {exit, Why});
        {'EXIT', _, normal} ->
            D = case Deadline of none -> erlang:monotonic_time(millisecond) + Ms; _ -> Deadline end,
            call_wait(R, Server, max(0, D - erlang:monotonic_time(millisecond)), D, Parent);
        {'EXIT', _, Reason} ->
            exit(Reason)
    after Ms ->
        erlang:demonitor(R, [flush]),
        receive {[alias | R], _} -> ok after 0 -> ok end,
        {fail, timedOut}
    end.

call_cancel(R, Why) ->
    erlang:demonitor(R, [flush]),
    receive {[alias | R], _} -> ok after 0 -> ok end,
    case mask() of
        0 -> throw({geng_cancel, Why});
        _ -> put(geng_held, {Why, none}), ok
    end.

call_error(noproc, _) -> noServer;
call_error(noconnection, _) -> noServer;
call_error(Reason, _) -> {crashed, iolist_to_binary(io_lib:format("~0tkp", [Reason]))}.

%% ---------------------------------------------------------------------------
%% Running a tree
%% ---------------------------------------------------------------------------

run(T) -> run(T, undefined).

run(T, Parent) ->
    Before = put(geng_parent, Parent),
    try go(T) of
        V -> {ok, V}
    catch
        throw:{geng_fail, E} -> {error, E};
        throw:{geng_cancel, {kill, From, KRef}} -> From ! {geng_killed, KRef}, exit(normal);
        throw:{geng_cancel, {exit, Why}} -> exit(Why)
    after
        put(geng_parent, Before),
        erase(geng_d)
    end.
