%% BEAM survey · a prototype of m1b-bracket.md §E18 with one Erlang process per
%% Geng process.
%%
%% Not the runtime. It is the smallest thing that can be held to §E18's rules
%% on the BEAM, so the survey's answers about exit signals, callbacks and
%% Source are measured rather than argued. What the backend would emit for a
%% Task is written here by hand as the six node kinds of §E18.1:
%%
%%   {succeed, V} | {fail, E} | {and_then, K, T} | {on_error, K, T}
%%   | {bracket, ReleaseThunk, T} | {binding, Start}
%%
%% A BINDING's Start is fun(Answer) -> CancelFun | none, as on JavaScript, and
%% Answer may be called before Start returns, later, from any process, or never.
%%
%% The mapping being tested:
%%   - A Geng process is an Erlang process that traps exits (§BM4).
%%   - A wait is a receive on the process's own wait token. Nothing else it
%%     receives is looked at, except a kill and an exit signal.
%%   - A kill is a message. The killed process runs its own release handlers,
%%     in its own process, then answers the killer, which waits (D107).
%%   - An exit signal from the process's parent is a kill. An abnormal one from
%%     any other linked process -- a child that crashed, a foreign process an
%%     extern linked -- ends this process with the same reason.
%%   - A Source is a process holding §E18.8's queue, so any Geng process can
%%     read it (§BM5).

-module(geng_rt).
-export([run/1, run_main/1, spawn_fiber/2, kill/1,
         succeed/1, fail/1, and_then/2, on_error/2, map/2, bracket/3,
         sleep/1, concurrent/1, race/1,
         source_new/0, source_next/1, source_close/1, emit/2,
         steps/1, source_loop_entry/0]).

%% ---- constructors, as core's Geng would build them --------------------------

succeed(V) -> {succeed, V}.
fail(E) -> {fail, E}.
and_then(K, T) -> {and_then, K, T}.
on_error(K, T) -> {on_error, K, T}.
map(F, T) -> {and_then, fun(V) -> {succeed, F(V)} end, T}.
bracket(Acquire, Release, Use) ->
    and_then(fun(R) -> {bracket, fun() -> Release(R) end, Use(R)} end, Acquire).

%% ---- the step (§E18.2), run inside whichever Erlang process calls it --------

%% run(Task) -> {ok, V} | {error, E}. This is what Erlang calls to run a Geng
%% function's Task in its own process: a gen_server callback, an escript's main.
run(Task) -> step(Task, [], undefined).

step({succeed, V}, Stack, P) -> unwind(ok, V, Stack, P);
step({source_answer, _, V}, Stack, P) -> unwind(ok, {just, V}, Stack, P);
step({fail, E}, Stack, P) -> unwind(error, E, Stack, P);
step({and_then, K, T}, Stack, P) -> step(T, [{ok, K} | Stack], P);
step({on_error, K, T}, Stack, P) -> step(T, [{error, K} | Stack], P);
step({bracket, Rel, T}, Stack, P) -> step(T, [{release, Rel} | Stack], P);
step({binding, Start}, Stack, P) ->
    %% A kill that arrived while this process was computing is taken before the
    %% next wait begins, which is the first point anything observable happens.
    receive {geng_kill, From, KRef} -> killed(Stack, From, KRef)
    after 0 ->
        Token = make_ref(),
        Self = self(),
        Cancel = Start(fun(T) -> Self ! {geng_answer, Token, T}, ok end),
        wait(Token, Cancel, Stack, P)
    end.

wait(Token, Cancel, Stack, P) ->
    receive
        {geng_answer, Token, T} -> step(T, Stack, P);
        %% an answer to a wait that is over: dropped, or every later receive
        %% scans it (§BM5's backlog)
        {geng_answer, _, _} -> wait(Token, Cancel, Stack, P);
        {geng_kill, From, KRef} ->
            cancel_wait(Cancel),
            killed(Stack, From, KRef);
        {'EXIT', P, _} when P =/= undefined ->
            cancel_wait(Cancel),
            killed(Stack, undefined, undefined);
        {'EXIT', _, normal} -> wait(Token, Cancel, Stack, P);
        {'EXIT', _, Reason} -> exit(Reason)
    end.

cancel_wait(none) -> ok;
cancel_wait(F) -> F().

unwind(Kind, V, [], _P) -> {Kind, V};
unwind(Kind, V, [{Kind, K} | Rest], P) -> step(K(V), Rest, P);
unwind(Kind, V, [{release, Rel} | Rest], P) ->
    %% release, then the same outcome (§E18.2 step 1)
    step({and_then, fun(_) -> outcome(Kind, V) end, Rel()}, Rest, P);
unwind(Kind, V, [_ | Rest], P) -> unwind(Kind, V, Rest, P).

outcome(ok, V) -> {succeed, V};
outcome(error, E) -> {fail, E}.

%% §E18.5: release innermost first, in this process, then answer the killer.
killed(Stack, From, KRef) ->
    [run(Rel()) || {release, Rel} <- Stack],
    case From of
        undefined -> ok;
        _ -> From ! {geng_killed, KRef}
    end,
    exit(normal).

%% ---- processes ---------------------------------------------------------------

%% A Geng process: linked to the process that spawned it, trapping exits so
%% that its parent's exit is a cancellation and not an unannounced death.
spawn_fiber(Task, Report) ->
    Parent = self(),
    spawn_link(fun() ->
        process_flag(trap_exit, true),
        Report(step(Task, [], Parent))
    end).

%% Kill and wait for the release handlers (D107). A process already finished
%% answers through its monitor.
kill(Pid) ->
    M = monitor(process, Pid),
    KRef = make_ref(),
    Pid ! {geng_kill, self(), KRef},
    receive
        {geng_killed, KRef} -> demonitor(M, [flush]), ok;
        {'DOWN', M, _, _, _} -> ok
    end.

%% ---- the scopes (§E18.6) ------------------------------------------------------

concurrent([]) -> {succeed, []};
concurrent(Tasks) -> scope(Tasks, all).
race(Tasks) -> scope(Tasks, first).

%% The scope is a BINDING whose Start runs a small coordinator. The coordinator
%% is the children's parent, so killing it (the scope cancelled from outside)
%% reaches every child as a parent exit.
scope(Tasks, Mode) ->
    {binding, fun(Answer) ->
        Owner = self(),
        Coord = spawn_link(fun() ->
            process_flag(trap_exit, true),
            Me = self(),
            Kids = [{I, spawn_fiber(T, fun(R) -> Me ! {geng_child, I, R} end)}
                    || {I, T} <- lists:zip(lists:seq(1, length(Tasks)), Tasks)],
            Outcome = collect(Kids, Mode, #{}, length(Tasks), Owner),
            [kill(Pid) || {_, Pid} <- Kids],
            Answer(Outcome),
            unlink(Owner)
        end),
        fun() -> kill_coordinator(Coord) end
    end}.

collect(Kids, Mode, Done, N, Owner) ->
    receive
        {geng_child, _, {error, E}} -> {fail, E};
        {geng_child, _, {ok, V}} when Mode =:= first -> {succeed, V};
        {geng_child, I, {ok, V}} ->
            Done2 = Done#{I => V},
            case map_size(Done2) of
                N -> {succeed, [maps:get(K, Done2) || K <- lists:seq(1, N)]};
                _ -> collect(Kids, Mode, Done2, N, Owner)
            end;
        {geng_kill, From, KRef} ->
            [kill(Pid) || {_, Pid} <- Kids],
            From ! {geng_killed, KRef},
            exit(normal);
        {'EXIT', Owner, _} ->
            [kill(Pid) || {_, Pid} <- Kids],
            exit(normal);
        {'EXIT', _, normal} -> collect(Kids, Mode, Done, N, Owner);
        {'EXIT', _, Reason} -> exit(Reason)
    end.

kill_coordinator(Coord) -> unlink(Coord), kill(Coord).

%% ---- a timer and a Source, as core's externs and primitives -----------------

%% Process.sleep: a BINDING answered from another process, with a cancel.
sleep(Ms) ->
    {binding, fun(Answer) ->
        Timer = spawn(fun() -> receive cancel -> ok after Ms -> Answer({succeed, {}}) end end),
        fun() -> Timer ! cancel end
    end}.

%% Source (§E18.8) as a process of its own: a queue, at most one parked reader
%% and a closed flag, which is the specification's mailbox verbatim. Any Geng
%% process may read it, since `next` is a request and not a receive.
source_new() ->
    {binding, fun(Answer) ->
        Creator = self(),
        Pid = spawn(fun() -> monitor(process, Creator), source_loop_entry() end),
        Answer({succeed, {geng_source, Pid}}),
        none
    end}.

source_next({geng_source, Pid}) ->
    {binding, fun(Answer) ->
        Ref = make_ref(),
        Pid ! {next, Ref, Answer},
        %% Cancelling a parked read is a handshake. The source may already
        %% have answered this reader, whose kill then takes the event with it,
        %% so the source says which it was and puts a taken event back first.
        fun() ->
            Pid ! {unpark, Ref, self()},
            receive {unparked, Ref} -> ok end
        end
    end}.

source_close({geng_source, Pid}) ->
    {binding, fun(Answer) -> Pid ! close, Answer({succeed, {}}), none end}.

emit({geng_source, Pid}, V) -> Pid ! {emit, V}, ok.

source_loop_entry() -> source_loop(queue:new(), none, false).

%% Last is the reader answered most recently and what it was given. Under
%% structured concurrency a cancelled reader's unpark arrives before any other
%% reader can ask, since whoever cancels it waits for it (D107), so one is
%% enough.
source_loop(Q, Parked, Closed) -> source_loop(Q, Parked, Closed, none).

source_loop(Q, Parked, Closed, Last) ->
    receive
        {emit, _} when Closed -> source_loop(Q, Parked, Closed, Last);
        {emit, V} ->
            case Parked of
                none -> source_loop(queue:in(V, Q), none, false, Last);
                {Ref, Answer} -> Answer({source_answer, self(), V}), source_loop(Q, none, false, {Ref, V})
            end;
        {next, Ref, Answer} ->
            case queue:out(Q) of
                {{value, V}, Q2} -> Answer({source_answer, self(), V}), source_loop(Q2, Parked, Closed, {Ref, V});
                {empty, _} when Closed -> Answer({succeed, nothing}), source_loop(Q, Parked, Closed, Last);
                {empty, _} -> source_loop(Q, {Ref, Answer}, Closed, Last)
            end;
        {unpark, Ref, From} ->
            From ! {unparked, Ref},
            case {Parked, Last} of
                {{Ref, _}, _} -> source_loop(Q, none, Closed, Last);
                {_, {Ref, V}} -> source_loop(queue:in_r(V, Q), Parked, Closed, none);
                _ -> source_loop(Q, Parked, Closed, Last)
            end;
        %% an event handed to a reader that was killed before it read it
        {push_front, V} ->
            case Parked of
                {Ref, Answer} -> Answer({source_answer, self(), V}), source_loop(Q, none, Closed, {Ref, V});
                none -> source_loop(queue:in_r(V, Q), none, Closed, Last)
            end;
        close ->
            case Parked of
                {_, Answer} -> Answer({succeed, nothing});
                none -> ok
            end,
            source_loop(Q, none, true, Last);
        %% The creator is gone. A closed source it made has nothing left to
        %% say, so it goes with it. An open one may still be read by a fiber
        %% the creator handed it to, and it stays until it is closed.
        {'DOWN', _, process, _, _} when Closed -> ok;
        {'DOWN', _, process, _, _} -> source_loop(Q, Parked, Closed, Last)
    end.

%% ---- main (§E18.7) -------------------------------------------------------------

run_main(Task) ->
    Self = self(),
    {Pid, M} = spawn_monitor(fun() ->
        process_flag(trap_exit, true),
        Self ! {main_done, step(Task, [], undefined)}
    end),
    receive
        {main_done, _} -> receive {'DOWN', M, _, _, _} -> ok end, 0;
        {'DOWN', M, _, Pid, Reason} ->
            io:format(standard_error, "~p~n", [Reason]), 1
    end.

%% ---- cost ----------------------------------------------------------------------

%% A chain of N andThen steps, as `Task.sequence` of N succeeds would build.
steps(N) -> steps(N, {succeed, 0}).
steps(0, T) -> T;
steps(N, T) -> steps(N - 1, {and_then, fun(X) -> {succeed, X + 1} end, T}).
