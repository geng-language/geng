%% BEAM survey · the second mapping (§BM13): §E18's scheduler run as it runs
%% on JavaScript, once per Erlang process.
%%
%% geng_rt.erl gives every Geng process an Erlang process of its own. Here the
%% Geng processes of one tree are green threads inside the Erlang process that
%% runs the tree, stepped from a run queue exactly as m1b-bracket.md §E18
%% specifies. So `concurrent`, `race` and `map2` copy nothing. An Erlang process
%% is started only for:
%%   - Task.parallel's children, each a scheduler of its own (§BM13);
%%   - a helper that answers a wait, such as a timer;
%%   - a Source (§BM5), as in geng_rt.
%%
%% The task nodes are the same six as geng_rt's, so survey_demo's rows run on
%% both. The scheduler's state is in the process dictionary, which is where a
%% BEAM backend would keep it: it is per Erlang process by construction.

-module(geng_gt).
-export([run/1, run_main/1, spawn_fiber/2, kill/1,
         succeed/1, fail/1, and_then/2, on_error/2, map/2, bracket/3,
         sleep/1, concurrent/1, race/1, parallel/1,
         source_new/0, source_next/1, source_close/1, emit/2,
         steps/1]).

succeed(V) -> {succeed, V}.
fail(E) -> {fail, E}.
and_then(K, T) -> {and_then, K, T}.
on_error(K, T) -> {on_error, K, T}.
map(F, T) -> {and_then, fun(V) -> {succeed, F(V)} end, T}.
bracket(Acquire, Release, Use) ->
    and_then(fun(R) -> {bracket, fun() -> Release(R) end, Use(R)} end, Acquire).

%% ---- the scheduler of one Erlang process (§E18.3) ---------------------------

run(Task) -> run(Task, undefined).

%% Parent is the Erlang process whose exit cancels this tree (§BM3, rule 2).
run(Task, Parent) ->
    undefined = get(geng_queue),              % one scheduler per process
    put(geng_queue, []),
    Main = new_proc(Task, fun(R) -> put(geng_result, R) end),
    put(geng_main, Main),
    R = sched(Parent),
    [erase(K) || K <- [geng_queue, geng_result, geng_main]],
    R.

sched(Parent) ->
    drain(),
    case get(geng_result) of
        undefined ->
            receive
                {geng_answer, Gid, Token, T} ->
                    deliver(Gid, Token, T),
                    more_answers(),
                    sched(Parent);
                {geng_kill, From, KRef} -> killed(Parent, From, KRef);
                {'EXIT', Parent, _} when Parent =/= undefined -> killed(Parent, undefined, undefined);
                {'EXIT', _, normal} -> sched(Parent);
                {'EXIT', _, Reason} -> exit(Reason)
            end;
        R -> R
    end.

%% Every answer already here joins the same batch, as a JavaScript drain takes
%% every enqueue made before it starts.
more_answers() ->
    receive {geng_answer, Gid, Token, T} -> deliver(Gid, Token, T), more_answers()
    after 0 -> ok end.

deliver(Gid, Token, T) ->
    case get({gp, Gid}) of
        #{wait := Token} = P ->
            put({gp, Gid}, P#{wait := none, cancel := none, root := T}),
            enqueue(Gid);
        _ -> ok                                % late: D286
    end.

enqueue(Gid) -> put(geng_queue, [Gid | get(geng_queue)]).

drain() ->
    case get(geng_queue) of
        [] -> ok;
        Q -> put(geng_queue, []), [step(G) || G <- lists:reverse(Q)], drain()
    end.

%% The tree is cancelled: kill main, run what the kill leaves, then answer.
killed(Parent, From, KRef) ->
    Main = get(geng_main),
    put(geng_result, undefined),
    case rawkill(Main) of
        none -> put(geng_result, killed);
        T -> new_proc(T, fun(_) -> put(geng_result, killed) end)
    end,
    _ = sched_to_end(Parent),
    case From of undefined -> ok; _ -> From ! {geng_killed, KRef} end,
    exit(normal).

sched_to_end(Parent) ->
    drain(),
    case get(geng_result) of
        undefined ->
            receive
                {geng_answer, Gid, Token, T} -> deliver(Gid, Token, T), sched_to_end(Parent);
                {'EXIT', _, normal} -> sched_to_end(Parent);
                {'EXIT', Parent, _} -> sched_to_end(Parent);
                {'EXIT', _, Reason} -> exit(Reason)
            end;
        R -> R
    end.

%% ---- Geng processes (§E18.1, §E18.2) -----------------------------------------

new_proc(Task) -> new_proc(Task, none).
new_proc(Task, OnDone) ->
    Gid = make_ref(),
    put({gp, Gid}, #{root => Task, stack => [], wait => none, cancel => none,
                     killed => false, on_done => OnDone}),
    enqueue(Gid),
    Gid.

step(Gid) ->
    case get({gp, Gid}) of
        undefined -> ok;
        #{killed := true} -> erase({gp, Gid});
        #{root := Root, stack := Stack} = P -> step(Gid, P, Root, Stack)
    end.

step(Gid, P, {succeed, V}, Stack) -> unwind(Gid, P, ok, V, Stack);
step(Gid, P, {source_answer, _, V}, Stack) -> unwind(Gid, P, ok, {just, V}, Stack);
step(Gid, P, {fail, E}, Stack) -> unwind(Gid, P, error, E, Stack);
step(Gid, P, {and_then, K, T}, Stack) -> step(Gid, P, T, [{ok, K} | Stack]);
step(Gid, P, {on_error, K, T}, Stack) -> step(Gid, P, T, [{error, K} | Stack]);
step(Gid, P, {bracket, Rel, T}, Stack) -> step(Gid, P, T, [{release, Rel} | Stack]);
step(Gid, P, {binding, Start}, Stack) ->
    Token = make_ref(),
    put({gp, Gid}, P#{root := waiting, stack := Stack, wait := Token, cancel := none}),
    Self = self(),
    Cancel = Start(fun(T) -> Self ! {geng_answer, Gid, Token, T}, ok end),
    case get({gp, Gid}) of
        #{wait := Token} = P2 -> put({gp, Gid}, P2#{cancel := Cancel});
        _ -> ok
    end.

unwind(Gid, P, Kind, V, []) ->
    erase({gp, Gid}),
    case P of #{on_done := none} -> ok; #{on_done := F} -> F({Kind, V}) end;
unwind(Gid, P, Kind, V, [{Kind, K} | Rest]) ->
    %% The continuation may kill this very process (a scope's handler that
    %% cancels its siblings and itself), so the state is written before it
    %% runs and read again after (§E18.5, step 3).
    put({gp, Gid}, P#{root := running, stack := Rest}),
    Next = K(V),
    case get({gp, Gid}) of
        #{killed := true} -> erase({gp, Gid});
        undefined -> ok;
        P2 -> step(Gid, P2, Next, Rest)
    end;
unwind(Gid, P, Kind, V, [{release, Rel} | Rest]) ->
    step(Gid, P, {and_then, fun(_) -> outcome(Kind, V) end, Rel()}, Rest);
unwind(Gid, P, Kind, V, [_ | Rest]) -> unwind(Gid, P, Kind, V, Rest).

outcome(ok, V) -> {succeed, V};
outcome(error, E) -> {fail, E}.

%% §E18.5: answer the task the cancellation still has to run, or none.
rawkill(Gid) ->
    case get({gp, Gid}) of
        undefined -> none;
        #{stack := Stack, wait := W, cancel := C, root := Root} = P ->
            %% Answered by its source but not yet stepped: the event has not
            %% been read, so it goes back to the front of the source's queue.
            %% On JavaScript this is the only way §BM5.1's loss can happen.
            case {W, Root} of
                {none, {source_answer, Src, V}} -> Src ! {push_front, V};
                _ -> ok
            end,
            First = case W of
                        none -> [];
                        _ -> case C of
                                 none -> [];
                                 _ -> case C() of T when is_tuple(T) -> [T]; _ -> [] end
                             end
                    end,
            Rels = [Rel() || {release, Rel} <- Stack],
            case W of
                none -> put({gp, Gid}, P#{killed := true, root := none,
                                          stack := [F || F <- Stack, element(1, F) =/= release]});
                _ -> erase({gp, Gid})
            end,
            seq(First ++ Rels)
    end.

seq([]) -> none;
seq([T]) -> T;
seq([T | Ts]) -> {and_then, fun(_) -> seq(Ts) end, T}.

%% ---- the scopes (§E18.6), inside the scheduler --------------------------------

concurrent([]) -> {succeed, []};
concurrent(Tasks) -> scope(Tasks, all).
race(Tasks) -> scope(Tasks, first).

scope(Tasks, Mode) ->
    {binding, fun(Answer) ->
        Sid = make_ref(),
        N = length(Tasks),
        put({scope, Sid}, #{settled => false, abandoned => false, results => #{}, kids => []}),
        Kids = [new_proc(child(Sid, I, T, Mode, N, Answer))
                || {I, T} <- lists:zip(lists:seq(1, N), Tasks)],
        S = get({scope, Sid}),
        put({scope, Sid}, S#{kids := Kids}),
        fun() -> scope_cancel(Sid) end
    end}.

child(Sid, I, T, Mode, N, Answer) ->
    {on_error,
     fun(E) -> settle(Sid, {fail, E}, Answer), {succeed, {}} end,
     {and_then,
      fun(V) ->
          case Mode of
              first -> settle(Sid, {succeed, V}, Answer);
              all ->
                  S = #{results := Rs} = get({scope, Sid}),
                  Rs2 = Rs#{I => V},
                  put({scope, Sid}, S#{results := Rs2}),
                  case map_size(Rs2) of
                      N -> settle(Sid, {succeed, [maps:get(K, Rs2) || K <- lists:seq(1, N)]}, Answer);
                      _ -> ok
                  end
          end,
          {succeed, {}}
      end,
      T}}.

settle(Sid, Outcome, Answer) ->
    case get({scope, Sid}) of
        #{settled := false, kids := Kids} = S ->
            put({scope, Sid}, S#{settled := true}),
            case seq([T || K <- Kids, (T = rawkill(K)) =/= none]) of
                none -> erase({scope, Sid}), Answer(Outcome);
                Rest ->
                    new_proc({and_then,
                              fun(_) ->
                                  case erase({scope, Sid}) of
                                      #{abandoned := true} -> ok;
                                      _ -> Answer(Outcome)
                                  end,
                                  {succeed, {}}
                              end, Rest})
            end;
        _ -> ok
    end.

scope_cancel(Sid) ->
    case get({scope, Sid}) of
        undefined -> none;
        #{kids := Kids} = S ->
            put({scope, Sid}, S#{abandoned := true}),
            seq([T || K <- Kids, (T = rawkill(K)) =/= none])
    end.

%% ---- Task.parallel: a child is a scheduler in an Erlang process of its own ---

parallel([]) -> {succeed, []};
parallel(Tasks) -> scope([remote(T) || T <- Tasks], all).

%% A wait answered by another Erlang process running the task. Its cancel is a
%% kill that waits for the child's release handlers, which run over there.
remote(T) ->
    {binding, fun(Answer) ->
        Owner = self(),
        Pid = spawn_link(fun() ->
            process_flag(trap_exit, true),
            Answer(case run(T, Owner) of {ok, V} -> {succeed, V}; {error, E} -> {fail, E} end)
        end),
        fun() -> unlink(Pid), kill(Pid), ok end
    end}.

%% ---- processes seen from Erlang ------------------------------------------------

spawn_fiber(Task, Report) ->
    Parent = self(),
    spawn_link(fun() ->
        process_flag(trap_exit, true),
        Report(run(Task, Parent))
    end).

kill(Pid) ->
    M = monitor(process, Pid),
    KRef = make_ref(),
    Pid ! {geng_kill, self(), KRef},
    receive
        {geng_killed, KRef} -> demonitor(M, [flush]), ok;
        {'DOWN', M, _, _, _} -> ok
    end.

run_main(Task) ->
    Self = self(),
    {Pid, M} = spawn_monitor(fun() ->
        process_flag(trap_exit, true),
        Self ! {main_done, run(Task)}
    end),
    receive
        {main_done, _} -> receive {'DOWN', M, _, _, _} -> ok end, 0;
        {'DOWN', M, _, Pid, Reason} ->
            io:format(standard_error, "~p~n", [Reason]), 1
    end.

%% ---- a timer and a Source, as in geng_rt ---------------------------------------

sleep(Ms) ->
    {binding, fun(Answer) ->
        Timer = spawn(fun() -> receive cancel -> ok after Ms -> Answer({succeed, {}}) end end),
        fun() -> Timer ! cancel end
    end}.

source_new() ->
    {binding, fun(Answer) ->
        Creator = self(),
        Pid = spawn(fun() -> monitor(process, Creator), geng_rt:source_loop_entry() end),
        Answer({succeed, {geng_source, Pid}}),
        none
    end}.

source_next(S) -> geng_rt:source_next(S).
source_close(S) -> geng_rt:source_close(S).
emit(S, V) -> geng_rt:emit(S, V).

steps(N) -> geng_rt:steps(N).
