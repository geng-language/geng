%% `geng_rt` held to `m1b-bracket.md` §E18, rule by rule.
%%
%% This is `bench/beam-survey/gt_demo.erl` turned from a demonstration into a
%% test: every row that printed a value now states the value it must have, and
%% names the corpus case that pins the rule on the JavaScript side. A row whose
%% answer is not the one written here fails the run, which is how the runtime
%% stays §E18's implementation rather than a program that once behaved like it.
%%
%% `harness/beam.py` compiles and runs this. `main/0` halts 0 when every row
%% holds and 1 otherwise.
%%
%% Three rows measure instead of asserting, and say so: they are cost, and
%% §BM13 is where the numbers belong.

-module(geng_rt_rules).
-export([main/0, foreign_crasher/0]).

-import(geng_rt, [task_succeed/1, task_fail/1, task_and_then/2, task_on_error/2,
                  task_bracket/3, task_concurrent/1, task_race/2, run/1]).

%% ---- the little framework ---------------------------------------------------

-define(ROWS, geng_rt_rules_rows).

start() -> put(?ROWS, {0, 0}), ok.

%% A row: what it is, what it must answer, and what answering it is.
%%
%% Every row runs in this one process, so a message a row's tree sends after
%% the row has stopped reading -- a `{reported, _}` from a row that failed
%% partway -- would be the next row's answer. What a row leaves in the mailbox
%% is dropped once it is done, so that one late row fails alone and not with
%% three neighbours each reading the one before's answer (§TT48).
row(Name, Expected, Fun) ->
    Got = (catch Fun()),
    flush(),
    {Ok, Bad} = get(?ROWS),
    case Got of
        Expected ->
            put(?ROWS, {Ok + 1, Bad}),
            io:format("ok   ~s~n", [Name]);
        _ ->
            put(?ROWS, {Ok, Bad + 1}),
            io:format("FAIL ~s~n     wanted ~p~n     got    ~p~n", [Name, Expected, Got])
    end.

flush() -> receive _ -> flush() after 0 -> ok end.

%% A row whose answer is a time or a rate, which is measured and not asserted.
measured(Name, Fun) ->
    io:format("     ~s: ~w~n", [Name, (catch Fun())]).

%% ---- helpers ------------------------------------------------------------------

then(T1, T2) -> task_and_then(fun(_) -> T2 end, T1).
map(F, T) -> task_and_then(fun(V) -> task_succeed(F(V)) end, T).
race(Ts) -> task_race(hd(Ts), tl(Ts)).
sleep(Ms) ->
    geng_rt:binding(fun(Answer) ->
        Timer = spawn(fun() -> receive cancel -> ok after Ms -> Answer(task_succeed(#{})) end end),
        fun() -> Timer ! cancel end
    end).

%% A log the tasks append to, so the order of release handlers is visible. It
%% is a mailbox rather than a variable because the writers are Geng tasks.
logger() -> Self = self(), fun(Line) -> Self ! {log, Line} end.
log_task(L, Line) ->
    geng_rt:binding(fun(Answer) -> L(Line), Answer(task_succeed(#{})), none end).
%% The lines a row expects, waited for, and then a moment longer for one it does
%% not, so that "these lines and no others" stays a claim.
%%
%% Waiting for a *count* and not for a clock is what makes these rows hold on a
%% machine running the other ten gates beside this one. The first version gave
%% every row 50 ms, which is generous for a release handler in the same process
%% and not generous at all for one in a tree whose owner has just exited: under
%% a load average near 20 the shutdown row read an empty log and failed
%% (2026-09-20, the run that added the `geng-beam` target).
log_read(Wanted) -> log_read(Wanted, []).

log_read(Wanted, Acc) when length(Acc) < Wanted ->
    receive {log, X} -> log_read(Wanted, [X | Acc]) after 5000 -> lists:reverse(Acc) end;
log_read(_, Acc) ->
    receive {log, X} -> log_read(0, [X | Acc]) after 50 -> lists:reverse(Acc) end.

%% ---- §E18.8 · `Source` (corpus: source-fan-in, prim-coverage) -----------------

%% An extern runs in the calling Geng process: `burst` emits from there, `later`
%% from a foreign process, `after_close` is an implementation's own close.
burst(S, Label, N) ->
    geng_rt:binding(fun(A) ->
        [geng_rt:emit(S, Label ++ integer_to_list(I)) || I <- lists:seq(0, N - 1)],
        A(task_succeed(#{})),
        none
    end).

later(S, V) ->
    geng_rt:binding(fun(A) ->
        spawn(fun() -> timer:sleep(1), geng_rt:emit(S, V) end),
        A(task_succeed(#{})),
        none
    end).

%% The two things an implementation may do to a source, through the handle F4
%% hands it, and not through the source itself.
after_close(S) ->
    geng_rt:binding(fun(A) ->
        #{emit := Emit, close := Close} = geng_rt:source_handle(S),
        Close(),
        Emit("ignored"),
        A(task_succeed(#{})),
        none
    end).

drain(S, Acc) ->
    task_and_then(fun([]) -> task_succeed(lists:reverse(Acc));
                    ([V]) -> drain(S, [V | Acc])
                 end,
                 geng_rt:source_next(S)).

with_source(Use) ->
    task_and_then(fun(S) -> task_bracket(task_succeed(S), fun geng_rt:source_close/1, Use) end,
                 geng_rt:source_new()).

source_rows() ->
    row("fan-in: two implementations, one reader, arrival order",
        {ok, ["a0", "a1", "b0", "b1"]},
        fun() ->
            run(with_source(fun(S) ->
                then(burst(S, "a", 2),
                     then(burst(S, "b", 2),
                          then(geng_rt:source_close(S), drain(S, []))))
            end))
        end),

    row("a reader parked before the event exists is woken",
        {ok, ["woken"]},
        fun() ->
            run(with_source(fun(S) -> then(later(S, "woken"), geng_rt:source_next(S)) end))
        end),

    row("next after close and drain answers []",
        {ok, []},
        fun() ->
            run(with_source(fun(S) ->
                then(burst(S, "x", 1),
                     then(geng_rt:source_close(S),
                          then(geng_rt:source_next(S), geng_rt:source_next(S))))
            end))
        end),

    row("close is idempotent",
        {ok, []},
        fun() ->
            run(with_source(fun(S) ->
                then(geng_rt:source_close(S),
                     then(geng_rt:source_close(S), geng_rt:source_next(S)))
            end))
        end),

    row("an event emitted after close is dropped",
        {ok, []},
        fun() -> run(with_source(fun(S) -> then(after_close(S), geng_rt:source_next(S)) end)) end),

    %% prim-coverage's row: the read is a race child, not the creator
    row("a Source read inside a race child (prim-coverage)",
        {ok, ["y0"]},
        fun() ->
            run(with_source(fun(S) ->
                then(burst(S, "y", 1),
                     race([geng_rt:source_next(S),
                           then(sleep(100), task_succeed(nothing_arrived))]))
            end))
        end),

    %% D377, source-race-give-back: the deadline wins and the cancelled reader
    %% must not have taken the event with it.
    row("next with a deadline that passes, then the next event",
        {ok, {deadline, ["late0"]}},
        fun() ->
            run(with_source(fun(S) ->
                task_and_then(
                    fun(First) ->
                        then(burst(S, "late", 1),
                             map(fun(Second) -> {First, Second} end, geng_rt:source_next(S)))
                    end,
                    task_on_error(fun(E) -> task_succeed(E) end,
                                 race([geng_rt:source_next(S),
                                       then(sleep(10), task_fail(deadline))])))
            end))
        end),

    lost_events().

%% D377 · a deadline racing an emit, 2,000 times. The event arrives exactly
%% once — in the race, or in the drain after it — and never nowhere. §BM16's
%% table is where the split between the two belongs; what is a rule is the
%% first number being nought.
%%
%% The source is closed only once the emitter has emitted and the source has
%% taken the event, so a loss can only be the give-back's. It used to close
%% 2 ms after the race settled, and twice under ten gates at once (2026-09-20,
%% 2026-09-22) it counted one event lost, which an emitter not yet run by then
%% would also explain, since an emit into a closed source is dropped by design
%% (open-items.md, geng-lang m2-interop.md §EI21.9).
lost_events() ->
    N = 2000,
    {Lost, InRace, After} =
        lists:foldl(fun({A, B, C}, {X, Y, Z}) -> {A + X, B + Y, C + Z} end,
                    {0, 0, 0},
                    [lost_once(I) || I <- lists:seq(1, N)]),
    row("a deadline racing an emit, 2,000 times: events lost", 0, fun() -> Lost end),
    io:format("     read in the race / after it: ~p~n", [{InRace, After}]).

lost_once(I) ->
    Meet = spawn_link(fun meet/0),
    {ok, R} =
        run(with_source(fun(S) ->
            {geng_source, Source, _} = S,
            Emit = geng_rt:binding(fun(A) ->
                spawn(fun() ->
                    busy((I rem 100) * 4),
                    geng_rt:emit(S, ev),
                    %% The source has taken the event once it answers an
                    %% unpark sent after the emit: one sender, so in order. An
                    %% unpark for a reference it never gave out changes nothing.
                    Ref = make_ref(),
                    Source ! {unpark, Ref, self()},
                    receive {unparked, Ref} -> ok end,
                    Meet ! emitted
                end),
                A(task_succeed(#{})),
                none
            end),
            Emitted = geng_rt:binding(fun(A) -> Meet ! {wait, A}, none end),
            %% The deadline is spread over the same range, independently, so
            %% that both orders happen whatever the scheduler's setup costs.
            Deadline = geng_rt:binding(fun(A) ->
                spawn(fun() -> busy(((I * 37) rem 100) * 4), A(task_fail(deadline)) end),
                none
            end),
            then(Emit,
                 task_and_then(
                     fun(Raced) ->
                         then(Emitted,
                              then(geng_rt:source_close(S),
                                   map(fun(Rest) -> {Raced, Rest} end, drain(S, []))))
                     end,
                     task_on_error(fun(_) -> task_succeed(timed_out) end,
                                  race([geng_rt:source_next(S), Deadline]))))
        end)),
    case R of
        {[ev], []} -> {0, 1, 0};
        {timed_out, [ev]} -> {0, 0, 1};
        {timed_out, []} -> {1, 0, 0}
    end.

%% Answers the wait once the emitter has emitted, in whichever order the two
%% arrive.
meet() ->
    receive emitted -> ok end,
    receive {wait, A} -> A(task_succeed(#{})) end.

busy(0) -> ok;
busy(N) -> _ = lists:seq(1, 200), busy(N - 1).

%% ---- §E18.2, §E18.5, §E18.6 · bracket and the scopes --------------------------

hold(L, Name) ->
    task_bracket(task_succeed(Name),
                 fun(N) -> log_task(L, {released, N}) end,
                 fun(_) -> then(sleep(1000), task_succeed(late)) end).

scope_rows() ->
    L = logger(),

    %% bracket-release-on-failure: the release runs and the body's error
    %% survives it.
    row("bracket, body fails: the outcome and the log",
        {{error, body_failed}, [{released, r}]},
        fun() ->
            R = run(task_bracket(task_succeed(r),
                                 fun(R0) -> log_task(L, {released, R0}) end,
                                 fun(_) -> task_fail(body_failed) end)),
            {R, log_read(1)}
        end),

    %% concurrent-cancel-waits: the failing child cancels its siblings, and
    %% their releases have finished before the scope answers.
    row("concurrent, one child fails: the siblings release before it answers",
        {{error, boom}, [{released, a}, {released, b}, {scope_answered, boom}]},
        fun() ->
            R = run(task_on_error(fun(E) -> then(log_task(L, {scope_answered, E}), task_fail(E)) end,
                                 task_concurrent([hold(L, a),
                                                  then(sleep(10), task_fail(boom)),
                                                  hold(L, b)]))),
            {R, log_read(3)}
        end),

    %% task-race: the first to settle wins, a failure included.
    row("race, the failure settles first",
        {error, fast},
        fun() ->
            run(race([then(sleep(50), task_succeed(slow)), then(sleep(10), task_fail(fast))]))
        end),

    %% bracket-nested: a race cancels a concurrent, whose children release
    %% before the race answers, innermost first within each child.
    row("race cancels a concurrent of two brackets: innermost first",
        {{error, timeout},
         [{released, {inner, 1}}, {released, {outer, 1}},
          {released, {inner, 2}}, {released, {outer, 2}},
          race_answered]},
        fun() ->
            Nest = fun(N) ->
                task_bracket(task_succeed({outer, N}),
                             fun(X) -> log_task(L, {released, X}) end,
                             fun(_) -> hold(L, {inner, N}) end)
            end,
            R = run(task_on_error(fun(E) -> then(log_task(L, race_answered), task_fail(E)) end,
                                 race([task_concurrent([Nest(1), Nest(2)]),
                                       then(sleep(20), task_fail(timeout))]))),
            {R, log_read(5)}
        end),

    %% bracket-killed-after-acquire (Dnene251, §E19): the acquisition is
    %% answered in the batch its sibling fails in, so it is killed before it
    %% goes on. What it acquired is released, and what waits a second time had
    %% acquired nothing.
    row("concurrent, a sibling fails as an acquisition is answered: it is released",
        {{error, boom}, [{released, now}]},
        fun() ->
            Now = fun(V) -> {binding, fun(Answer) -> Answer({succeed, V}), none end} end,
            Held = fun(Acquire) ->
                task_bracket(Acquire,
                             fun(N) -> log_task(L, {released, N}) end,
                             fun(_) -> log_task(L, body) end)
            end,
            R = run(task_concurrent([Held(Now(now)), Held(then(Now(once), sleep(1000))), task_fail(boom)])),
            {R, log_read(1)}
        end),

    %% concurrent [] is SUCCEED [] without a scope (§E18.6).
    row("concurrent of nothing", {ok, []}, fun() -> run(task_concurrent([])) end),

    %% map2 is concurrent of two and then the function, and the function is a
    %% Geng value, applied one argument at a time (C3).
    row("map2 of two succeeds",
        {ok, {1, 2}},
        fun() ->
            run(geng_rt:task_map2(fun(A) -> fun(B) -> {A, B} end end,
                                  task_succeed(1),
                                  task_succeed(2)))
        end).

%% ---- D373 · `Task.parallel` (corpus: task-parallel) ---------------------------
%%
%% `concurrent`'s contract, row for row, with each child a scheduler in an
%% Erlang process of its own. The rows are `scope_rows`' with `parallel` in
%% `task_concurrent`'s place, and one more that says where the children ran.

parallel_rows() ->
    %% A child answers and then ends, linked to the tree's process, which may
    %% be a caller's that traps exits; its `'EXIT'` is taken out with the
    %% answer and not left there (m2-beam-toptier.md §TT17). 50 ms is for an
    %% exit that would arrive late, and the claim is that none does.
    row("parallel leaves no child's EXIT in a trapping caller's mailbox",
        {{ok, [1, 2]}, []},
        fun() ->
            R = run(geng_rt:parallel([task_succeed(1), task_succeed(2)])),
            timer:sleep(50),
            {R, exits()}
        end),

    L = logger(),
    Par = fun geng_rt:parallel/1,

    row("parallel of nothing", {ok, []}, fun() -> run(Par([])) end),

    %% Argument order, whatever order the children finish in.
    row("parallel answers in argument order, not finishing order",
        {ok, [1, 2, 3]},
        fun() ->
            run(Par([then(sleep(30), task_succeed(1)),
                     task_succeed(2),
                     then(sleep(10), task_succeed(3))]))
        end),

    %% Each child is a process of its own and none of them is the scheduler's:
    %% the one thing that tells `parallel` from `concurrent`, and only because
    %% an Erlang implementation can ask `self()`.
    row("parallel: every child runs in a process of its own",
        {3, false},
        fun() ->
            Me = geng_rt:binding(fun(A) -> A(task_succeed(self())), none end),
            {ok, Pids} = run(Par([Me, Me, Me])),
            {length(lists:usort(Pids)), lists:member(self(), Pids)}
        end),

    %% concurrent-cancel-waits: the failing child cancels its siblings, and
    %% their releases, which run in their own processes, have finished before
    %% the scope answers.
    row("parallel, one child fails: the siblings release before it answers",
        {{error, boom}, [{released, a}, {released, b}, {scope_answered, boom}]},
        fun() ->
            R = run(task_on_error(fun(E) -> then(log_task(L, {scope_answered, E}), task_fail(E)) end,
                                 Par([hold(L, a),
                                      then(sleep(10), task_fail(boom)),
                                      hold(L, b)]))),
            {R, log_read(3)}
        end),

    %% bracket-nested: a race cancels a parallel, whose children release
    %% before the race answers, innermost first within each child.
    row("race cancels a parallel of two brackets: innermost first",
        {{error, timeout},
         [{released, {inner, 1}}, {released, {outer, 1}},
          {released, {inner, 2}}, {released, {outer, 2}},
          race_answered]},
        fun() ->
            Nest = fun(N) ->
                task_bracket(task_succeed({outer, N}),
                             fun(X) -> log_task(L, {released, X}) end,
                             fun(_) -> hold(L, {inner, N}) end)
            end,
            R = run(task_on_error(fun(E) -> then(log_task(L, race_answered), task_fail(E)) end,
                                 race([Par([Nest(1), Nest(2)]),
                                       then(sleep(20), task_fail(timeout))]))),
            {R, log_read(5)}
        end),

    %% A child's own `concurrent` runs in the child's scheduler, and its
    %% failure is the child's.
    row("parallel of concurrents: each child is a whole tree",
        {ok, [[1, 2], [3, 4]]},
        fun() ->
            run(Par([task_concurrent([task_succeed(1), task_succeed(2)]),
                     task_concurrent([then(sleep(5), task_succeed(3)), task_succeed(4)])]))
        end),

    %% Nothing is left behind: every child process has exited once the scope
    %% has answered, on success and on failure.
    row("parallel leaves no process behind, on success or failure",
        {0, 0},
        fun() ->
            Me = geng_rt:binding(fun(A) -> A(task_succeed(self())), none end),
            {ok, P1} = run(Par([Me, Me])),
            Before = self(),
            Spy = geng_rt:binding(fun(A) -> Before ! {spy, self()}, A(task_succeed(ok)), none end),
            {error, boom} = run(Par([then(Spy, sleep(1000)), then(sleep(5), task_fail(boom))])),
            P2 = receive {spy, P} -> [P] after 1000 -> [] end,
            timer:sleep(20),
            {length([P || P <- P1, is_process_alive(P)]),
             length([P || P <- P2, is_process_alive(P)])}
        end).

%% ---- D430 · a source ends with its tree's root --------------------------------

%% A process of its own that runs `Task` as a tree's root, hands the test what
%% it answered, and then waits to be told to end.
root_answering(Task) ->
    Self = self(),
    Root = spawn(fun() ->
        {ok, V} = run(Task),
        Self ! {answered, self(), V},
        receive finish -> ok end
    end),
    receive {answered, Root, V} -> {Root, V} after 5000 -> error(no_answer) end.

finish(Root) ->
    M = monitor(process, Root),
    Root ! finish,
    receive {'DOWN', M, process, _, _} -> ok end.

source_alive({geng_source, Pid, _}) ->
    timer:sleep(20),
    is_process_alive(Pid).

lifetime_rows() ->
    row("an open source outlives the task that made it, and ends with its root",
        {true, false},
        fun() ->
            {Root, S} = root_answering(geng_rt:source_new()),
            Before = source_alive(S),
            finish(Root),
            {Before, source_alive(S)}
        end),

    row("a source made in a parallel child ends with the root, not the child",
        {true, false},
        fun() ->
            {Root, [S]} = root_answering(geng_rt:parallel([geng_rt:source_new()])),
            Before = source_alive(S),
            finish(Root),
            {Before, source_alive(S)}
        end),

    row("an ended source: emit answers closed, next answers []",
        {closed, {ok, []}},
        fun() ->
            {Root, S} = root_answering(geng_rt:source_new()),
            finish(Root),
            _ = source_alive(S),
            {geng_rt:emit(S, x), run(geng_rt:source_next(S))}
        end),

    row("a reader outside the tree, parked when the root ends, is answered []",
        {ok, []},
        fun() ->
            {Root, S} = root_answering(geng_rt:source_new()),
            erlang:send_after(30, Root, finish),
            run(geng_rt:source_next(S))
        end),

    %% The cancel of a parked read is a handshake with the source. A
    %% `Task.parallel` child reading its root's source is cancelled because the
    %% root died, by which time the source has ended too and answers nothing.
    row("a parallel child parked on its root's source ends when the root is killed",
        false,
        fun() ->
            Self = self(),
            Spy = geng_rt:binding(fun(A) -> Self ! {child, self()}, A(task_succeed(ok)), none end),
            Root = spawn(fun() ->
                run(task_and_then(fun(S) -> geng_rt:parallel([then(Spy, geng_rt:source_next(S))]) end,
                                  geng_rt:source_new()))
            end),
            Child = receive {child, C} -> C after 5000 -> error(no_child) end,
            timer:sleep(20),
            exit(Root, kill),
            timer:sleep(200),
            is_process_alive(Child)
        end).

%% ---- D567 · the pass that frees sources nothing reaches -----------------------

%% `N` sources made one after another in one tree, `Each` run on each, and every
%% source's pid sent to this process, which holds no count of its tag. Answers
%% how many of the pids are still alive once the tree has made them all, and
%% how many Geng processes the tree's dictionary holds, `main`'s among them
%% once it has more than one, both counted while the tree is still running,
%% since a tree that ends frees its sources too (D569).
sources_left(N, Each) -> sources_left(N, task_succeed(#{}), Each).

%% The same, with `Before` run first, in the same tree.
sources_left(N, Before, Each) ->
    Self = self(),
    Report = fun({geng_source, Pid, _} = S) ->
        geng_rt:binding(fun(A) -> Self ! {made, Pid}, A(task_succeed(S)), none end)
    end,
    Loop = fun Loop(0) -> task_succeed(#{});
               Loop(K) -> task_and_then(fun(S) -> then(Each(S), Loop(K - 1)) end,
                                        task_and_then(Report, geng_rt:source_new()))
           end,
    Root = spawn(fun() ->
        {ok, _} = run(then(Before, then(Loop(N), geng_rt:binding(fun(A) ->
            Self ! {entries, length([K || {{gp, _} = K, _} <- get()])},
            receive counted -> ok end,
            A(task_succeed(#{})),
            none
        end)))),
        Self ! done,
        receive finish -> ok end
    end),
    Pids = [receive {made, P} -> P after 5000 -> error(no_source) end || _ <- lists:seq(1, N)],
    Entries = receive {entries, E} -> E after 5000 -> error(no_entries) end,
    timer:sleep(20),
    Alive = length([P || P <- Pids, is_process_alive(P)]),
    Root ! counted,
    receive done -> ok after 5000 -> error(not_done) end,
    finish(Root),
    {Alive, Entries}.

%% D572 · A pid of another node, made from its external form, which this node
%% need not be distributed to hold. Nothing is sent to it.
elsewhere() ->
    Node = <<"elsewhere@nohost">>,
    binary_to_term(<<131, 88, 119, (byte_size(Node)), Node/binary, 1:32, 0:32, 1:32>>).

%% D569 · A tree that makes `N` sources and answers what `Answer` makes of
%% them: how many of the sources are alive once it has answered, before its
%% root ends.
alive_after(N, Answer) ->
    Self = self(),
    Made = fun Made(0, Acc) -> task_succeed(Acc);
               Made(K, Acc) -> task_and_then(fun(S) -> Made(K - 1, [S | Acc]) end, geng_rt:source_new())
           end,
    Root = spawn(fun() ->
        {ok, _} = run(task_and_then(fun(Sources) ->
                                        Self ! {made, [P || {geng_source, P, _} <- Sources]},
                                        task_succeed(Answer(Sources))
                                    end, Made(N, []))),
        Self ! answered,
        receive finish -> ok end
    end),
    Pids = receive {made, Ps} -> Ps after 5000 -> error(no_sources) end,
    receive answered -> ok after 5000 -> error(no_answer) end,
    timer:sleep(20),
    Alive = length([P || P <- Pids, is_process_alive(P)]),
    finish(Root),
    Alive.


pass_rows() ->
    row("1,000 sources made and dropped in a tree of one: the pass at the last ends the rest",
        {1, 0},
        fun() -> sources_left(1000, fun(S) -> geng_rt:source_close(S) end) end),

    %% The tree's entries are `main`'s and the sleeping process's.
    row("1,000 sources made and dropped while another Geng process sleeps",
        {1, 2},
        fun() ->
            sources_left(1000, geng_rt:task_spawn(sleep(1000)), fun(_) -> task_succeed(#{}) end)
        end),

    %% A process slept beside each source: by the last pass the dictionary is
    %% more than a hundred sources' budget can walk, so the pass keeps
    %% everything, and the sources since the one before it are left. Since
    %% D574 each sleeping process's entry keeps its `Id`'s tag, a few words
    %% more to walk, and the pass before the last is over its budget too.
    row("a pass over its budget keeps every source",
        {199, 1001},
        fun() ->
            sources_left(1000, fun(_) -> geng_rt:task_spawn(sleep(1000)) end)
        end),

    row("a source another process holds is kept, its tag counted there",
        {1000, 0},
        fun() ->
            sources_left(1000, fun(S) ->
                geng_rt:binding(fun(A) ->
                    spawn(fun() -> receive never -> S after 1000 -> ok end end),
                    A(task_succeed(#{})),
                    none
                end)
            end)
        end),

    %% `source-abandoned-readers`, in a tree: each reader's frames hold its
    %% source, and the pass frees the readers and their sources alike. Left
    %% are `main`'s entry and the last reader, whose source is the one the
    %% pass ran for.
    row("1,000 readers parked and abandoned: the pass ends their sources and erases them",
        {1, 2},
        fun() ->
            sources_left(1000, fun(S) ->
                geng_rt:task_spawn(task_and_then(fun(_) -> geng_rt:source_close(S) end,
                                                 geng_rt:source_next(S)))
            end)
        end),

    %% Whoever holds a source may emit into it, so a source reached, here by
    %% its tag's count, keeps the readers parked on it.
    row("readers parked on sources another process holds are kept",
        {1000, 1001},
        fun() ->
            sources_left(1000, fun(S) ->
                then(geng_rt:binding(fun(A) ->
                         spawn(fun() -> receive never -> S after 1000 -> ok end end),
                         A(task_succeed(#{})),
                         none
                     end),
                     geng_rt:task_spawn(geng_rt:source_next(S)))
            end)
        end),

    row("a tree that ends frees the sources it made that its answer does not hold",
        1,
        fun() -> alive_after(10, fun([S | _]) -> S end) end),

    row("a tree that ends keeps the sources its answer holds",
        10,
        fun() -> alive_after(10, fun(Sources) -> Sources end) end),

    %% Each child makes two sources and answers one: the other ends with the
    %% child's tree, and the parent registers the one it is handed, so its own
    %% pass frees it once the parent drops it.
    row("a parallel child's sources: the one it answers is its parent's, the other ends with it",
        {10, 10, 0},
        fun() ->
            Self = self(),
            Reported = fun(T) ->
                task_and_then(fun({geng_source, P, _} = S) ->
                                  geng_rt:binding(fun(A) -> Self ! {made, P}, A(task_succeed(S)), none end)
                              end, T)
            end,
            Child = task_and_then(fun(S) -> map(fun(_) -> S end, Reported(geng_rt:source_new())) end,
                                  Reported(geng_rt:source_new())),
            Answered = fun(Sources) ->
                geng_rt:binding(fun(A) ->
                    Self ! {answered, [P || {geng_source, P, _} <- Sources]},
                    A(task_succeed(#{})),
                    none
                end)
            end,
            Count = geng_rt:binding(fun(A) ->
                timer:sleep(20),
                Self ! count,
                receive counted -> ok end,
                A(task_succeed(#{})),
                none
            end),
            Root = spawn(fun() ->
                {ok, _} = run(then(task_and_then(Answered, geng_rt:parallel(lists:duplicate(10, Child))),
                                   then(Count, then(sources_made(200), Count)))),
                receive finish -> ok end
            end),
            Made = [receive {made, P} -> P after 5000 -> error(no_source) end || _ <- lists:seq(1, 20)],
            Pids = receive {answered, Ps} -> Ps after 5000 -> error(no_answer) end,
            receive count -> ok after 5000 -> error(no_count) end,
            Before = length([P || P <- Made, is_process_alive(P)]),
            Root ! counted,
            receive count -> ok after 5000 -> error(no_count) end,
            Left = length([P || P <- Pids, is_process_alive(P)]),
            Root ! counted,
            finish(Root),
            {length(Pids), Before, Left}
        end),

    %% D570 · An implementation handed the handle may give it to another node,
    %% where no count here sees it, so a source a handle was made for is kept
    %% even once the handle is dropped.
    row("a source a handle was made for is kept, the handle dropped",
        {1000, 0},
        fun() ->
            sources_left(1000, fun(S) ->
                geng_rt:binding(fun(A) ->
                    _ = geng_rt:source_handle(S),
                    A(task_succeed(#{})),
                    none
                end)
            end)
        end),

    %% D572 · Outbound's door is the node's edge: a source sent to a process
    %% on this node is counted there and freed once dropped, as on node and
    %% natively; one sent to another node escapes, wherever in the term it is.
    %% The row waits for the process to end: under the gates' load it had not
    %% run yet when the sources were counted, and one was left (D1051's gates).
    row("a source sent to a process on this node, which drops it, is freed",
        {1, 0},
        fun() ->
            sources_left(1000, fun(S) ->
                geng_rt:binding(fun(A) ->
                    P = spawn(fun() -> receive _ -> ok end end),
                    Message = {note, S},
                    geng_rt:leaving(P, Message),
                    Down = monitor(process, P),
                    P ! Message,
                    receive {'DOWN', Down, process, P, _} -> ok end,
                    A(task_succeed(#{})),
                    none
                end)
            end)
        end),

    row("a source in a closure in a map in a list sent to another node is kept",
        {1000, 0},
        fun() ->
            Elsewhere = elsewhere(),
            sources_left(1000, fun(S) ->
                geng_rt:binding(fun(A) ->
                    geng_rt:leaving(Elsewhere, {note, [#{emit => fun() -> S end}]}),
                    A(task_succeed(#{})),
                    none
                end)
            end)
        end),

    row("a tree that ends keeps a source a handle was made for",
        10,
        fun() -> alive_after(10, fun(Sources) -> [geng_rt:source_handle(S) || S <- Sources], #{} end) end),

    %% An adopted source's count is compared with the references its own heap
    %% has, the copy of its tag the handle sent it among them, so only the
    %% mark it keeps says it has escaped.
    row("a parallel child's source a handle was made for is kept by its parent's pass",
        10,
        fun() ->
            Self = self(),
            Child = task_and_then(fun(S) ->
                                      geng_rt:binding(fun(A) -> _ = geng_rt:source_handle(S), A(task_succeed(S)), none end)
                                  end, geng_rt:source_new()),
            Answered = fun(Sources) ->
                geng_rt:binding(fun(A) ->
                    Self ! {answered, [P || {geng_source, P, _} <- Sources]},
                    A(task_succeed(#{})),
                    none
                end)
            end,
            Count = geng_rt:binding(fun(A) ->
                timer:sleep(20),
                Self ! count,
                receive counted -> ok end,
                A(task_succeed(#{})),
                none
            end),
            Root = spawn(fun() ->
                {ok, _} = run(then(task_and_then(Answered, geng_rt:parallel(lists:duplicate(10, Child))),
                                   then(sources_made(200), Count))),
                receive finish -> ok end
            end),
            Pids = receive {answered, Ps} -> Ps after 5000 -> error(no_answer) end,
            receive count -> ok after 5000 -> error(no_count) end,
            Left = length([P || P <- Pids, is_process_alive(P)]),
            Root ! counted,
            finish(Root),
            Left
        end),

    %% D574 · A reader with a release frame is freed like any other once
    %% nothing holds its `Id`, and its handler does not run, as on node: the
    %% `Id`'s tag is counted on every heap, queue and table of this node.
    row("1,000 bracketed readers abandoned, their Ids dropped: freed, no handler run",
        {{1, 2}, 0},
        fun() ->
            Self = self(),
            Left = sources_left(1000, fun(S) -> geng_rt:task_spawn(bracketed(Self, S)) end),
            {Left, released(0)}
        end),

    row("bracketed readers whose Ids another process holds are kept, and their sources",
        {1000, 1001},
        fun() ->
            Self = self(),
            sources_left(1000, fun(S) ->
                held(geng_rt:task_spawn(bracketed(Self, S)), fun(Id) ->
                    spawn(fun() -> receive never -> Id after 2000 -> ok end end)
                end)
            end)
        end),

    row("bracketed readers whose Ids are in a table are kept",
        {1000, 1001},
        fun() ->
            Self = self(),
            Table = ets:new(ids, [public]),
            sources_left(1000, fun(S) ->
                held(geng_rt:task_spawn(bracketed(Self, S)), fun(Id) -> ets:insert(Table, {Id}) end)
            end)
        end),

    row("bracketed readers whose Ids in a closure went to another node are kept",
        {1000, 1001},
        fun() ->
            Self = self(),
            Elsewhere = elsewhere(),
            sources_left(1000, fun(S) ->
                held(geng_rt:task_spawn(bracketed(Self, S)), fun(Id) ->
                    geng_rt:leaving(Elsewhere, {note, [#{f => fun() -> Id end}]})
                end)
            end)
        end),

    row("bracketed readers whose Ids a timer will send to another node are kept",
        {1000, 1001},
        fun() ->
            Self = self(),
            Elsewhere = elsewhere(),
            sources_left(1000, fun(S) ->
                held(geng_rt:task_spawn(bracketed(Self, S)), fun(Id) -> geng_rt:ids_leaving(Elsewhere, Id) end)
            end)
        end),

    %% `KilledLater` (m3-memory.md §MM17): the pass runs while the `Id` is
    %% only in the table, and the kill must still find the handler.
    row("a bracketed reader killed by an Id read back from a table runs its handler",
        {1, 1},
        fun() ->
            Self = self(),
            Table = ets:new(ids, [public]),
            Kill = geng_rt:binding(fun(A) ->
                [{_, Id}] = ets:lookup(Table, worker),
                A(geng_rt:task_kill(Id)),
                none
            end),
            {ok, _} = run(task_and_then(fun(S) ->
                              then(held(geng_rt:task_spawn(bracketed(Self, S)),
                                        fun(Id) -> ets:insert(Table, {worker, Id}) end),
                                   then(sources_made(300), Kill))
                          end, geng_rt:source_new())),
            {released(0), ets:info(Table, size)}
        end).

%% D574 · A reader inside a bracket whose handler tells `Self`.
bracketed(Self, S) ->
    task_bracket(task_succeed(#{}),
                 fun(_) -> geng_rt:binding(fun(A) -> Self ! released, A(task_succeed(#{})), none end) end,
                 fun(_) -> geng_rt:source_next(S) end).

%% `Spawn`, its `Id` handed to `Keep`, and then dropped.
held(Spawn, Keep) ->
    task_and_then(fun(Id) ->
                      geng_rt:binding(fun(A) -> _ = Keep(Id), A(task_succeed(#{})), none end)
                  end, Spawn).

%% How many handlers have told this process they ran.
released(N) ->
    receive released -> released(N + 1) after 50 -> N end.

sources_made(0) -> task_succeed(#{});
sources_made(N) -> then(geng_rt:source_new(), sources_made(N - 1)).

%% ---- D283 · task_spawn and task_kill ------------------------------------------

process_rows() ->
    L = logger(),

    %% task-cancel-stops: a kill answers when the cancellation is finished, so
    %% the fiber's release has run before `kill` does.
    row("kill a spawned fiber: its release ran before kill answered",
        {ok, [{released, held}]},
        fun() ->
            R = run(task_and_then(fun(Gid) ->
                                     then(sleep(5),
                                          map(fun(_) -> log_read(1) end, geng_rt:task_kill(Gid)))
                                 end,
                                 geng_rt:task_spawn(hold(L, held)))),
            R
        end),

    %% D286: an answer that arrives after a kill is dropped rather than
    %% stepping a process that is gone.
    row("a wait answered after its process was killed is dropped",
        {ok, killed},
        fun() ->
            Slow = geng_rt:binding(fun(A) ->
                spawn(fun() -> timer:sleep(20), A(task_succeed(too_late)) end),
                none
            end),
            run(task_and_then(fun(Gid) ->
                                 then(sleep(5), map(fun(_) -> killed end, geng_rt:task_kill(Gid)))
                             end,
                             geng_rt:task_spawn(Slow)))
        end).

%% ---- D447 · an extern answered twice, and D403 before the first wait --------

%% An extern whose start function is `Start`, as the backend emits one.
twice(Start) -> geng_rt:extern(<<"Rules.twice">>, Start).

%% The `'EXIT'` messages waiting in this process's mailbox.
exits() ->
    receive {'EXIT', P, Why} -> [{P, Why} | exits()] after 0 -> [] end.

%% What a run raised, without the stack trace.
raised(F) ->
    try F() catch error:R -> {raised, R} end.

extern_rows() ->
    row("an extern that answers once answers",
        {ok, 1},
        fun() -> run(twice(fun(S, _) -> S(1), none end)) end),

    row("an extern that answers twice at once ends the tree with geng_extern_twice",
        {raised, {geng_extern_twice, <<"Rules.twice">>}},
        fun() -> raised(fun() -> run(twice(fun(S, F) -> S(1), F(2), none end)) end) end),

    %% The second answer comes from another process, while the Geng process
    %% that took the first is waiting again: the scheduler reports it.
    row("a second answer from elsewhere, before the next wait ends, ends the tree",
        {raised, {geng_extern_twice, <<"Rules.twice">>}},
        fun() ->
            raised(fun() ->
                run(then(twice(fun(S, _) -> spawn(fun() -> S(1), S(2) end), none end),
                         sleep(200)))
            end)
        end),

    %% What D447 gives up: once the Geng process has finished its next wait, a
    %% late second answer is dropped as any stale answer is (D286). The
    %% extern's process answers the second time only when the third wait asks
    %% it to, and that wait ends only once it has, so the order is the
    %% messages' and not a clock's.
    row("a second answer after the next wait ended is dropped",
        {ok, done},
        fun() ->
            Self = self(),
            Late = twice(fun(S, _) ->
                Pid = spawn(fun() -> receive {go, Helper} -> S(2), Helper ! sent end end),
                Self ! {late, Pid},
                S(1),
                none
            end),
            Third = geng_rt:binding(fun(A) ->
                Pid = receive {late, P} -> P end,
                spawn(fun() -> Pid ! {go, self()}, receive sent -> A(task_succeed(done)) end end),
                none
            end),
            run(then(Late, then(sleep(1), Third)))
        end),

    %% §TT19: a tree of one Geng process keeps it in the loop's arguments, and
    %% a second one moves the tree into the scheduler, where D447 and the rest
    %% hold as they did.
    row("a tree of one that waits writes no Geng process into the dictionary",
        {ok, []},
        fun() ->
            Probe = geng_rt:binding(fun(A) ->
                A(task_succeed([K || {{gp, _} = K, _} <- get()])),
                none
            end),
            run(then(sleep(1), then(sleep(1), Probe)))
        end),
    row("a spawn in the middle of a tree of one goes on in the scheduler",
        {ok, [spawned, true]},
        fun() ->
            Probe = geng_rt:binding(fun(A) ->
                A(task_succeed(get({gp, one}) =/= undefined)),
                none
            end),
            run(then(sleep(1),
                     task_and_then(fun(_) ->
                                       then(sleep(1),
                                            map(fun(InScheduler) -> [spawned, InScheduler] end, Probe))
                                   end,
                                   geng_rt:task_spawn(sleep(1)))))
        end),
    %% §TT24: an extern is a node of its own, whose `Succeed` and `Fail` a tree
    %% of one makes itself, and the slot keeps an answer after its wait ends in
    %% place of `{done, Token}`.
    row("an extern's failure in a tree of one is the task's",
        {error, nope},
        fun() -> run(twice(fun(_, F) -> F(nope), none end)) end),
    row("an extern answered from another process in a tree of one answers",
        {ok, 3},
        fun() -> run(twice(fun(S, _) -> spawn(fun() -> S(3) end), none end)) end),
    row("an extern answered again in this process after its wait ended ends the tree",
        {raised, {geng_extern_twice, <<"Rules.twice">>}},
        fun() ->
            raised(fun() ->
                First = twice(fun(S, _) -> put(rules_succeed, S), S(1), none end),
                Again = geng_rt:binding(fun(A) ->
                    (erase(rules_succeed))(2),
                    A(task_succeed(again)),
                    none
                end),
                run(then(First, Again))
            end)
        end),
    row("a request answered leaves no entry for requests behind it",
        {ok, {{reply, hi}, undefined}},
        fun() ->
            Server = spawn(fun() ->
                receive {'$gen_call', {_, [alias | R] = Tag}, Request} -> R ! {Tag, Request} end
            end),
            Call = geng_rt:binding(fun(A) ->
                geng_rt:request(Server, hi, 1000, fun(X) -> A(task_succeed(X)) end)
            end),
            Probe = geng_rt:binding(fun(A) -> A(task_succeed(get(geng_reqs))), none end),
            run(task_and_then(fun(X) -> map(fun(Left) -> {X, Left} end, Probe) end, Call))
        end),
    row("an extern that answers twice in the scheduler ends the tree too",
        {raised, {geng_extern_twice, <<"Rules.twice">>}},
        fun() ->
            raised(fun() ->
                run(task_concurrent([twice(fun(S, F) -> S(1), F(2), none end), sleep(1)]))
            end)
        end),

    %% m2-beam-toptier.md §TT16.5: a task is stepped without a scheduler until
    %% its first wait, and D403 holds there as it does after.
    row("a task that never waits answers and leaves no scheduler state",
        {{ok, 3}, []},
        fun() ->
            R = run(task_and_then(fun(V) -> task_on_error(fun(_) -> task_succeed(0) end,
                                                          task_succeed(V + 2)) end,
                                  task_succeed(1))),
            {R, [K || {K, _} <- get(), scheduler_key(K)]}
        end),
    row("a failure before the first wait is the run's",
        {error, nope},
        fun() -> run(task_and_then(fun(_) -> task_fail(nope) end, task_succeed(1))) end),
    row("a run inside a task's first steps is refused (D403)",
        {raised, {geng_rt, nested_run}},
        fun() -> raised(fun() -> run(task_and_then(fun(_) -> run(task_succeed(1)) end,
                                                    task_succeed(0))) end) end),
    row("a task that waits after steps runs them in order",
        {ok, [b, a]},
        fun() ->
            run(task_and_then(fun(Xs) -> map(fun(_) -> Xs end, sleep(1)) end,
                              map(fun(X) -> [b, X] end, task_succeed(a))))
        end).

%% ---- D467, D470 · deadlines, and waits made in place (m2-beam-toptier.md §TT43)

%% A call as `geng_client:call` makes one, and a sleep as `core`'s row does.
call(Server, Ms) ->
    geng_rt:binding(fun(A) -> geng_rt:request(Server, hi, Ms, fun(X) -> A(task_succeed(X)) end) end).
nap(Ms) ->
    geng_rt:binding(fun(A) -> geng_rt:sleep(Ms, fun() -> A(task_succeed(#{})) end) end).

%% A server that takes calls and answers none.
mute() -> spawn(fun Loop() -> receive _ -> Loop() end end).

%% A server that answers one call with whether its caller had entered the
%% request for the scheduler, read from the caller's dictionary once the
%% caller has had time to enter it.
witness() ->
    spawn(fun() ->
        receive {'$gen_call', {Caller, [alias | R] = Tag}, _} ->
            timer:sleep(20),
            {dictionary, D} = process_info(Caller, dictionary),
            Entered = lists:any(fun({geng_reqs, Reqs}) -> is_map_key(R, Reqs); (_) -> false end, D),
            Caller ! {Tag, {entered, Entered}}
        end
    end).

%% A task in a bracket whose release logs `released`.
released(L, T) ->
    task_bracket(task_succeed(r), fun(_) -> log_task(L, released) end, fun(_) -> T end).

%% Dnene252 (§E20): the tree is killed while a release handler waits in place.
%% The wait goes on, the handler ends, the bracket around it releases, and only
%% then is the killer answered.
killed_releasing(What, Wait) ->
    row("a kill while a release handler waits lets it end: " ++ What,
        {[{ended, true}, released], normal},
        fun() ->
            L = logger(),
            T = task_bracket(task_succeed(r),
                             fun(_) -> task_and_then(fun(V) -> log_task(L, {ended, V =/= late}) end, Wait) end,
                             fun(_) -> task_succeed(#{}) end),
            Tree = geng_rt:spawn_tree(then(released(L, T), log_task(L, went_on)), fun(_) -> ok end),
            M = monitor(process, Tree),
            timer:sleep(20),
            ok = geng_rt:kill_tree(Tree),
            {messages, Now} = process_info(self(), messages),
            Lines = [X || {log, X} <- Now],
            [] = log_read(0) -- Lines,
            receive {'DOWN', M, _, _, Why} -> {Lines, Why} end
        end).

%% Replies 42 after 100 ms.
slow() ->
    spawn(fun() -> receive {'$gen_call', {Caller, Tag}, _} -> timer:sleep(100), Caller ! {Tag, 42} end end).

releasing_rows() ->
    killed_releasing("a sleep", nap(100)),
    killed_releasing("a declared sleep", declared_nap(100)),
    killed_releasing("a call", call(slow(), 5000)),
    killed_releasing("a call that times out", call(mute(), 100)),
    killed_releasing("a direct call", direct_call(slow(), 5000)),
    killed_releasing("a wait of the scheduler's", sleep(100)),
    killed_releasing("two processes", task_concurrent([sleep(100), call(slow(), 5000)])),
    %% The handler is begun by the kill, and its call is answered then too.
    row("a release handler a kill begins may make a call",
        {[{called, {reply, 42}}], normal},
        fun() ->
            L = logger(),
            Tree = geng_rt:spawn_tree(
                task_bracket(task_succeed(r),
                             fun(_) -> task_and_then(fun(V) -> log_task(L, {called, V}) end, call(slow(), 5000)) end,
                             fun(_) -> nap(60000) end),
                fun(_) -> ok end),
            M = monitor(process, Tree),
            timer:sleep(20),
            Tree ! {geng_kill, self(), make_ref()},
            Lines = log_read(1),
            receive {'DOWN', M, _, _, Why} -> {Lines, Why} after 1000 -> exit(Tree, kill), {Lines, hung} end
        end).

inplace_rows() ->
    releasing_rows(),
    row("a tree of one waits for a reply in place, entering no request",
        {ok, {reply, {entered, false}}},
        fun() -> run(call(witness(), 5000)) end),
    row("a call in a scope is entered for the scheduler",
        {ok, [{reply, {entered, true}}, #{}]},
        fun() -> run(task_concurrent([call(witness(), 5000), sleep(1)])) end),
    row("a call made in place times out as a request does",
        {ok, timeout},
        fun() -> run(call(mute(), 30)) end),
    row("a call made in place to a server that is gone answers its exit",
        {ok, noproc},
        fun() ->
            Gone = spawn(fun() -> ok end),
            M = monitor(process, Gone), receive {'DOWN', M, _, _, _} -> ok end,
            run(map(fun({error, {Why, _}}) -> Why end, call(Gone, 1000)))
        end),
    row("a kill during a call made in place releases, then answers the killer",
        {[released], normal},
        fun() ->
            L = logger(),
            Tree = geng_rt:spawn_tree(released(L, call(mute(), 60000)), fun(_) -> ok end),
            M = monitor(process, Tree),
            timer:sleep(20),
            ok = geng_rt:kill_tree(Tree),
            Lines = log_read(1),
            receive {'DOWN', M, _, _, Why} -> {Lines, Why} end
        end),
    row("the parent's exit during a call made in place releases, and the tree exits with its reason",
        {[released], shutdown},
        fun() ->
            L = logger(),
            Self = self(),
            Parent = spawn(fun() ->
                process_flag(trap_exit, true),
                Self ! {tree, geng_rt:spawn_tree(released(L, call(mute(), 60000)), fun(_) -> ok end)},
                receive go -> exit(shutdown) end
            end),
            Tree = receive {tree, T} -> T end,
            M = monitor(process, Tree),
            timer:sleep(20),
            Parent ! go,
            Lines = log_read(1),
            receive {'DOWN', M, _, _, Why} -> {Lines, Why} end
        end),
    row("sys during a call made in place is answered, and the reply still reaches the call",
        {1, {reported, {ok, {reply, 42}}}},
        fun() ->
            Self = self(),
            Server = spawn(fun() ->
                receive {'$gen_call', {Caller, Tag}, _} -> receive go -> Caller ! {Tag, 42} end end
            end),
            Tree = geng_rt:spawn_tree(call(Server, 60000), fun(R) -> Self ! {reported, R} end),
            timer:sleep(20),
            #{geng_tree := #{processes := N}} = sys:get_state(Tree, 5000),
            ok = sys:suspend(Tree, 5000),
            ok = sys:resume(Tree, 5000),
            Server ! go,
            receive {reported, _} = Rep -> {N, Rep} after 5000 -> {N, no_report} end
        end),
    row("a sleep made in place answers after it",
        {ok, done},
        fun() -> run(then(nap(5), task_succeed(done))) end),
    row("a kill during a sleep made in place releases, then answers the killer",
        {[released], normal},
        fun() ->
            L = logger(),
            Tree = geng_rt:spawn_tree(released(L, nap(60000)), fun(_) -> ok end),
            M = monitor(process, Tree),
            timer:sleep(20),
            ok = geng_rt:kill_tree(Tree),
            Lines = log_read(1),
            receive {'DOWN', M, _, _, Why} -> {Lines, Why} end
        end),
    row("sys during a sleep made in place is answered, and the sleep still ends",
        {1, {reported, {ok, done}}},
        fun() ->
            Self = self(),
            %% 1 s and not 200 ms: beside the gates, the 20 ms below has run
            %% past 200 ms and found the tree gone (§TT48).
            Tree = geng_rt:spawn_tree(then(nap(1000), task_succeed(done)), fun(R) -> Self ! {reported, R} end),
            timer:sleep(20),
            #{geng_tree := #{processes := N}} = sys:get_state(Tree, 5000),
            receive {reported, _} = Rep -> {N, Rep} after 5000 -> {N, no_report} end
        end),
    row("a request's time limit holds after one with a sooner limit has ended (D467)",
        {{ok, [{reply, {entered, true}}, timeout]}, in_time},
        fun() ->
            T0 = erlang:monotonic_time(millisecond),
            %% Margins a load average near 20 leaves room in (§TT46): the
            %% witness answers after 20 ms, well inside its 1 s, and the mute
            %% server's call must time out at 1.5 s, after the soonest
            %% deadline it would have been waiting on has gone.
            R = run(task_concurrent([call(witness(), 1000), call(mute(), 1500)])),
            Took = erlang:monotonic_time(millisecond) - T0,
            {R, case Took < 6000 of true -> in_time; false -> {late, Took} end}
        end),
    inplace_direct_rows(),
    measured("4,096 Geng processes in calls, µs a call (D467; 83 before, §TT41.2)",
        fun() ->
            Echo = spawn(fun Loop() -> receive {'$gen_call', {C, Tag}, X} -> C ! {Tag, X}, Loop() end end),
            Each = fun Each(0) -> task_succeed(0);
                       Each(K) -> task_and_then(fun(_) -> Each(K - 1) end, call(Echo, 5000)) end,
            {Us, {ok, _}} = timer:tc(fun() -> run(task_concurrent([Each(10) || _ <- lists:seq(1, 4096)])) end),
            exit(Echo, kill),
            round(Us / 40960 * 10) / 10
        end).

%% ---- D476 · rows declared to run in place (m2-beam-toptier.md §TT46) ----------

%% A declared row that answers at once, as `-geng_direct([{Fn, Arity}])` makes
%% the backend emit it, and a call through a direct function of its own, as
%% `{Fn, Arity, Direct}` does, whose ordinary start is what a `sys` request
%% hands the request back to.
declared(Start) -> geng_rt:extern(<<"Rules.declared">>, Start, direct).
direct_call(Server, Ms) ->
    geng_rt:extern(<<"Rules.directCall">>,
                   fun(S, F) -> geng_rt:request(Server, hi, Ms, fun({reply, R}) -> S(R); (Other) -> F(Other) end) end,
                   fun() -> case geng_rt:call(Server, hi, Ms) of {reply, R} -> {succeed, R}; Other -> {fail, Other} end end).
declared_nap(Ms) ->
    declared(fun(S, _) -> geng_rt:sleep(Ms, fun() -> S(#{}) end) end).

inplace_direct_rows() ->
    row("a declared row that answers at once runs in place, leaving no slot",
        {ok, {5, undefined}},
        fun() ->
            Probe = geng_rt:binding(fun(A) -> A(task_succeed(get(geng_one))), none end),
            run(task_and_then(fun(V) -> map(fun(Slot) -> {V, Slot} end, Probe) end,
                              declared(fun(S, _) -> S(5), none end)))
        end),
    row("a declared row's failure is the task's",
        {error, nope},
        fun() -> run(declared(fun(_, F) -> F(nope), none end)) end),
    row("a declared row that answers twice ends the tree",
        {raised, {geng_extern_twice, <<"Rules.declared">>}},
        fun() -> raised(fun() -> run(declared(fun(S, _) -> S(1), S(2), none end)) end) end),
    row("a declared row that does not answer before it returns ends the tree",
        {raised, {geng_extern_unanswered, <<"Rules.declared">>}},
        fun() -> raised(fun() -> run(declared(fun(_, _) -> none end)) end) end),
    row("a declared row in a scope is the extern it always was",
        {ok, [7, #{}]},
        fun() -> run(task_concurrent([declared(fun(S, _) -> spawn(fun() -> S(7) end), none end), sleep(1)])) end),
    row("a direct function's call answers the reply, entering no request",
        {ok, {entered, false}},
        fun() -> run(direct_call(witness(), 5000)) end),
    row("a direct function's call times out",
        {error, timeout},
        fun() -> run(direct_call(mute(), 30)) end),
    row("a kill during a direct function's call releases, then answers the killer",
        {[released], normal},
        fun() ->
            L = logger(),
            Tree = geng_rt:spawn_tree(released(L, direct_call(mute(), 60000)), fun(_) -> ok end),
            M = monitor(process, Tree),
            timer:sleep(20),
            ok = geng_rt:kill_tree(Tree),
            Lines = log_read(1),
            receive {'DOWN', M, _, _, Why} -> {Lines, Why} end
        end),
    row("sys during a direct function's call is answered, and the ordinary start takes the reply",
        {1, {reported, {ok, 42}}},
        fun() ->
            Self = self(),
            Server = spawn(fun() ->
                receive {'$gen_call', {Caller, Tag}, _} -> receive go -> Caller ! {Tag, 42} end end
            end),
            Tree = geng_rt:spawn_tree(direct_call(Server, 60000), fun(R) -> Self ! {reported, R} end),
            timer:sleep(20),
            #{geng_tree := #{processes := N}} = sys:get_state(Tree, 5000),
            Server ! go,
            receive {reported, _} = Rep -> {N, Rep} after 5000 -> {N, no_report} end
        end),
    row("sys during a declared sleep is answered, and the sleep still ends",
        {1, {reported, {ok, done}}},
        fun() ->
            Self = self(),
            %% 1 s, as the sleep made in place above (§TT48).
            Tree = geng_rt:spawn_tree(then(declared_nap(1000), task_succeed(done)), fun(R) -> Self ! {reported, R} end),
            timer:sleep(20),
            #{geng_tree := #{processes := N}} = sys:get_state(Tree, 5000),
            receive {reported, _} = Rep -> {N, Rep} after 5000 -> {N, no_report} end
        end).

%% ---- D449 · a Geng process's context (m2-beam-toptier.md §TT21) --------------

%% The runtime keeps a context and never reads it, so these rows use atoms.
ctx() -> geng_rt:task_context().
with(C, T) -> geng_rt:task_with_context(C, T).
both(A, B) -> task_and_then(fun(X) -> map(fun(Y) -> [X, Y] end, B) end, A).

context_rows() ->
    row("a tree starts with the empty context",
        {ok, {}},
        fun() -> run(ctx()) end),
    row("a task sees the context it runs under, and the one before is back after it",
        {ok, [c1, {}]},
        fun() -> run(both(with(c1, ctx()), ctx())) end),
    row("the context before is back after a failure",
        {ok, {}},
        fun() -> run(then(task_on_error(fun(_) -> task_succeed(x) end, with(c1, task_fail(boom))), ctx())) end),
    row("the context holds across a wait",
        {ok, [[c1, c1], {}]},
        fun() -> run(both(with(c1, both(ctx(), then(sleep(1), ctx()))), ctx())) end),
    row("an inner context replaces the outer one for its task only",
        {ok, [[c2, c1], {}]},
        fun() -> run(both(with(c1, both(with(c2, ctx()), ctx())), ctx())) end),
    row("a spawned process starts with its spawner's context",
        {ok, c1},
        fun() ->
            Self = self(),
            Report = task_and_then(fun(C) -> log_task(fun(L) -> Self ! {log, L} end, C) end, ctx()),
            run(with(c1, then(geng_rt:task_spawn(Report), sleep(5)))),
            receive {log, C} -> {ok, C} after 1000 -> none end
        end),
    row("a scope's children inherit, and one child's context is not its sibling's",
        {ok, [[c2, c1], c1]},
        fun() ->
            run(with(c1, both(task_concurrent([with(c2, then(sleep(1), ctx())), then(sleep(1), ctx())]),
                              ctx())))
        end),
    row("a Task.parallel child inherits in a process of its own",
        {ok, [c1, c1]},
        fun() -> run(with(c1, geng_rt:parallel([ctx(), then(sleep(1), ctx())]))) end).

%% ---- §E18.7 · `main`, and how a program ends ----------------------------------

main_rows() ->
    %% main-exit-status: a `main` that completes ends the program with 0.
    row("main completes: status 0", 0, fun() -> in_process(fun() -> geng_rt:run_main(task_succeed(#{})) end) end),

    %% Node.setExitCode, read at the end rather than when it was set.
    row("main completes after setExitCode 3: status 3",
        3,
        fun() ->
            in_process(fun() ->
                geng_rt:run_main(geng_rt:binding(fun(A) ->
                    geng_rt:set_exit_code(3),
                    A(task_succeed(#{})),
                    none
                end))
            end)
        end),

    %% D406: the status is the program's, so a `Task.parallel` child, which is
    %% another Erlang process, sets the one `main` exits with.
    row("setExitCode 4 from a parallel child: status 4",
        4,
        fun() ->
            in_process(fun() ->
                geng_rt:run_main(geng_rt:parallel([geng_rt:binding(fun(A) ->
                    geng_rt:set_exit_code(4),
                    A(task_succeed(#{})),
                    none
                end)]))
            end)
        end),

    %% D406: `Beam.getEnvironment`'s arguments are what `geng_main` started
    %% the program with, and a tree that is not a program has none.
    row("run_main's arguments are args/0, from any process of the program",
        {[<<"a">>, "b"], [<<"a">>, "b"]},
        fun() ->
            Self = self(),
            in_process(fun() ->
                geng_rt:run_main(geng_rt:binding(fun(A) ->
                    Here = geng_rt:args(),
                    Me = self(),
                    spawn(fun() -> Me ! {there, geng_rt:args()} end),
                    There = receive {there, T} -> T after 5000 -> timeout end,
                    Self ! {args, {Here, There}},
                    A(task_succeed(#{})),
                    none
                end), [<<"a">>, "b"])
            end),
            receive {args, Got} -> Got after 5000 -> timeout end
        end),

    %% D409: `Beam.Process.self` hands Geng code the pid of the process running
    %% `main`, or of a `Task.parallel` child, so each owns its mailbox as
    %% spawn_tree's does (D404): a foreign message is dropped, and the tree
    %% still answers.
    row("main drops what is not its own, and still completes",
        {0, 0},
        fun() ->
            Self = self(),
            Status = in_process(fun() ->
                geng_rt:run_main(then(junk_self(1000), then(sleep(10), queue_length(Self))))
            end),
            {Status, receive {queue, Q} -> Q after 5000 -> timeout end}
        end),
    row("a parallel child drops what is not its own, and still answers",
        {{ok, [done]}, 0},
        fun() ->
            Self = self(),
            R = run(geng_rt:parallel([then(junk_self(1000), then(sleep(10), then(queue_length(Self), task_succeed(done))))])),
            {R, receive {queue, Q} -> Q after 5000 -> timeout end}
        end),

    %% main-crash-exit-status: the error goes to standard error and the status
    %% is 1. The report below this line is the row working, not a failure.
    io:format("     (the next line is the crash report main-crash-exit-status wants)~n"),
    row("main fails: status 1", 1, fun() -> in_process(fun() -> geng_rt:run_main(task_fail(boom)) end) end).

%% A thousand messages no Geng code is waiting for, sent to the process
%% running the tree, and that process's queue once it has waited.
junk_self(N) ->
    geng_rt:binding(fun(A) -> [self() ! {junk, I} || I <- lists:seq(1, N)], A(task_succeed(#{})), none end).

queue_length(To) ->
    geng_rt:binding(fun(A) ->
        {message_queue_len, Q} = process_info(self(), message_queue_len),
        To ! {queue, Q},
        A(task_succeed(#{})),
        none
    end).

%% A scheduler belongs to an Erlang process, and `run_main` sets one up, so
%% each of these rows needs a process of its own.
in_process(Fun) ->
    Self = self(),
    Ref = make_ref(),
    spawn(fun() -> Self ! {Ref, Fun()} end),
    receive {Ref, R} -> R after 5000 -> timeout end.

%% ---- D376 · exit signals, per hosting process ---------------------------------

foreign_crasher() -> receive go -> exit(boom) end.

%% An extern that starts a linked foreign process and returns at once.
start_linked_crasher(DelayMs) ->
    geng_rt:binding(fun(A) ->
        F = spawn_link(?MODULE, foreign_crasher, []),
        erlang:send_after(DelayMs, F, go),
        A(task_succeed(F)),
        none
    end).

exit_rows() ->
    L = logger(),

    %% A foreign process an extern linked crashes. It ends the hosting process
    %% with that reason and takes the tree unreleased, as a crash does on
    %% JavaScript — so the sibling's release does *not* run, and that is the
    %% rule rather than a defect (D376, and §BM13's first differing row).
    row("a linked foreign process crashes: status 1, and no release ran",
        {1, []},
        fun() ->
            Status = in_process(fun() ->
                geng_rt:run_main(task_concurrent(
                    [then(start_linked_crasher(10), sleep(1000)),
                     task_bracket(task_succeed(sibling),
                                  fun(N) -> log_task(L, {released, N}) end,
                                  fun(_) -> sleep(1000) end)]))
            end),
            {Status, log_read(0)}
        end),

    %% An OTP-style shutdown: the process that owns a tree exits. The hosting
    %% process traps exits, so it is a cancellation and the release runs.
    row("the owner of a tree shuts down: the tree is cancelled",
        [{released, held}],
        fun() ->
            spawn(fun() ->
                _ = geng_rt:spawn_tree(hold(L, held), fun(_) -> ok end),
                timer:sleep(20),
                exit(shutdown)
            end),
            log_read(1)
        end),

    %% §BM9: a fiber computing in pure code takes its kill at its next wait, so
    %% a race waits for it and the busy fiber wins. This is JavaScript's
    %% behaviour too, and it is why D375's scheduler has no preemption.
    row("race against a fiber busy in pure code: the busy fiber wins",
        {ok, #{}},
        fun() ->
            Busy = geng_rt:binding(fun(A) -> A(task_succeed(spin(40000000))), none end),
            run(race([task_and_then(fun(_) -> sleep(1) end, Busy),
                      then(sleep(5), task_fail(timeout))]))
        end).

spin(0) -> done;
spin(N) -> spin(N - 1).

%% ---- D403, D404 · a tree as an OTP process (m2-interop.md §EI4, §EI5) --------

%% A tree started by spawn_tree from a process that sends us its pid, so the
%% row can watch it while its parent does what a supervisor does.
tree_under(Task) ->
    Self = self(),
    Parent = spawn(fun() ->
        Tree = geng_rt:spawn_tree(Task, fun(R) -> Self ! {reported, R} end),
        Self ! {tree, self(), Tree},
        receive {stop, Why} -> exit(Why) end
    end),
    receive {tree, Parent, Tree} -> {Parent, Tree} end.

down_reason(Pid) ->
    M = monitor(process, Pid),
    receive {'DOWN', M, process, Pid, Why} -> Why after 5000 -> still_alive end.

otp_rows() ->
    L = logger(),

    %% D403: a run inside a running tree is refused by name, and the outer tree
    %% is not hurt by the refusal.
    row("a run inside a running tree is {geng_rt, nested_run}, and the outer one finishes",
        {ok, refused},
        fun() ->
            Inner = geng_rt:binding(fun(A) ->
                A(task_succeed(case catch run(task_succeed(1)) of
                                   {'EXIT', {{geng_rt, nested_run}, _}} -> refused;
                                   Other -> Other
                               end)),
                none
            end),
            run(Inner)
        end),

    %% §EI14: a tree that crashes out of `run` leaves nothing behind, so the
    %% process that caught the crash can run another. It was refused as a
    %% nested run, since the crashed tree's state was still in the dictionary.
    row("a run that crashes leaves no scheduler behind, and the next run in the process answers",
        {caught, {ok, 2}, []},
        fun() ->
            Crashing = geng_rt:binding(fun(_) -> erlang:error(boom) end),
            Caught = try run(task_and_then(fun(_) -> Crashing end, task_succeed(1))) of
                         _ -> not_caught
                     catch
                         error:boom -> caught
                     end,
            Next = run(task_succeed(2)),
            Left = [K || {K, _} <- get(), scheduler_key(K)],
            {Caught, Next, Left}
        end),

    %% D404 (a): the parent's exit is the tree's exit, after the releases.
    row("a parent's shutdown: the tree releases and exits shutdown, unreported",
        {shutdown, [{released, sup}], none},
        fun() ->
            {Parent, Tree} = tree_under(hold(L, sup)),
            timer:sleep(20),
            Parent ! {stop, shutdown},
            Why = down_reason(Tree),
            Rep = receive {reported, R} -> R after 50 -> none end,
            {Why, log_read(1), Rep}
        end),
    row("kill_tree is an orderly stop: the tree exits normal",
        {normal, [{released, k}]},
        fun() ->
            {_Parent, Tree} = tree_under(hold(L, k)),
            timer:sleep(20),
            M = monitor(process, Tree),
            ok = geng_rt:kill_tree(Tree),
            Why = receive {'DOWN', M, process, Tree, W} -> W after 5000 -> still_alive end,
            {Why, log_read(1)}
        end),

    %% D404 (b): a proc_lib process.
    row("a tree is a proc_lib process, with its parent among its ancestors",
        {true, true},
        fun() ->
            {Parent, Tree} = tree_under(sleep(1000)),
            {dictionary, D} = process_info(Tree, dictionary),
            Ancestors = proplists:get_value('$ancestors', D, []),
            Initial = proplists:is_defined('$initial_call', D),
            Parent ! {stop, shutdown},
            _ = down_reason(Tree),
            {lists:member(Parent, Ancestors), Initial}
        end),

    %% D404 (c): sys is answered, and sys:terminate is a cancellation.
    row("sys:get_state and a suspend and resume, while a tree waits",
        {true, {ok, done}},
        fun() ->
            Self = self(),
            %% Long enough that the three `sys` calls land while it waits
            %% under every gate at once, which 30 ms was not (§TT29).
            Tree = geng_rt:spawn_tree(then(sleep(300), task_succeed(done)), fun(R) -> Self ! {reported, R} end),
            #{geng_tree := #{processes := N}} = sys:get_state(Tree, 1000),
            ok = sys:suspend(Tree, 1000),
            ok = sys:resume(Tree, 1000),
            Rep = receive {reported, R} -> R after 2000 -> none end,
            {N >= 1, Rep}
        end),
    row("sys:terminate runs the tree's releases and exits with its reason",
        {because, [{released, t}]},
        fun() ->
            {_Parent, Tree} = tree_under(hold(L, t)),
            timer:sleep(20),
            M = monitor(process, Tree),
            catch sys:terminate(Tree, because, 2000),
            Why = receive {'DOWN', M, process, Tree, W} -> W after 5000 -> still_alive end,
            {Why, log_read(1)}
        end),
    row("an owned tree drops what is not its own, and still answers",
        {0, {ok, done}},
        fun() ->
            Self = self(),
            Tree = geng_rt:spawn_tree(then(sleep(40), task_succeed(done)), fun(R) -> Self ! {reported, R} end),
            [Tree ! {junk, I} || I <- lists:seq(1, 1000)],
            timer:sleep(10),
            {message_queue_len, Q} = process_info(Tree, message_queue_len),
            Rep = receive {reported, R} -> R after 2000 -> none end,
            {Q, Rep}
        end).

%% The other side of (c), a call queued behind a Geng callback in a gen_server,
%% is held by corpus/interop/otp-server through D406's real wrapper,
%% `geng_server`, with §BM4's rows that were here (m2-interop.md §EI16).

%% ---- cost, measured (§BM13) -----------------------------------------------------

cost_rows() ->
    N = 1000000,
    measured("andThen steps per microsecond",
             fun() ->
                 {T, {ok, N}} = timer:tc(fun() -> run(steps(N)) end),
                 round(N / T * 100) / 100
             end),
    measured("concurrent of 10,000 trivial children, us per child",
             fun() ->
                 K = 10000,
                 {T, {ok, L}} = timer:tc(fun() ->
                     run(task_concurrent([task_succeed(I) || I <- lists:seq(1, K)]))
                 end),
                 K = length(L),
                 round(T / K * 100) / 100
             end),
    %% D373's cost and D373's point, in one pair of numbers: what a child
    %% costs, and what four CPU-bound children cost each way.
    measured("parallel of 1,000 trivial children, us per child",
             fun() ->
                 K = 1000,
                 {T, {ok, L}} = timer:tc(fun() ->
                     run(geng_rt:parallel([task_succeed(I) || I <- lists:seq(1, K)]))
                 end),
                 K = length(L),
                 round(T / K * 100) / 100
             end),
    measured("four CPU-bound children, {ms concurrent, ms parallel, schedulers}",
             fun() ->
                 Spin = fun() ->
                     geng_rt:binding(fun(A) -> A(task_succeed(spin(30000000, 0))), none end)
                 end,
                 {Tc, {ok, _}} = timer:tc(fun() -> run(task_concurrent([Spin() || _ <- [1, 2, 3, 4]])) end),
                 {Tp, {ok, _}} = timer:tc(fun() -> run(geng_rt:parallel([Spin() || _ <- [1, 2, 3, 4]])) end),
                 {Tc div 1000, Tp div 1000, erlang:system_info(schedulers_online)}
             end),
    measured("map2 of two succeeds, us per call",
             fun() ->
                 M = 10000,
                 {T, _} = timer:tc(fun() ->
                     [run(task_concurrent([task_succeed(1), task_succeed(2)]))
                      || _ <- lists:seq(1, M)]
                 end),
                 round(T / M * 100) / 100
             end).

spin(0, Acc) -> Acc;
spin(N, Acc) -> spin(N - 1, (Acc * 31 + N) band 16#FFFFFF).

%% A chain of N andThen steps, as `Task.sequence` of N succeeds would build.
steps(N) -> steps(N, task_succeed(0)).
steps(0, T) -> T;
steps(N, T) -> steps(N - 1, task_and_then(fun(X) -> task_succeed(X + 1) end, T)).

%% ---- the run --------------------------------------------------------------------

main() ->
    io:format("geng_rt against m1b-bracket.md §E18, on OTP ~s~n",
              [erlang:system_info(otp_release)]),
    start(),
    process_flag(trap_exit, true),
    source_rows(),
    lifetime_rows(),
    pass_rows(),
    scope_rows(),
    parallel_rows(),
    process_rows(),
    extern_rows(),
    inplace_rows(),
    context_rows(),
    main_rows(),
    exit_rows(),
    otp_rows(),
    cost_rows(),
    {Ok, Bad} = get(?ROWS),
    io:format("~n~p rows: ~p held, ~p failed~n", [Ok + Bad, Ok, Bad]),
    halt(case Bad of 0 -> 0; _ -> 1 end).

scheduler_key(geng_queue) -> true;
scheduler_key(geng_result) -> true;
scheduler_key(geng_main) -> true;
scheduler_key({gp, _}) -> true;
scheduler_key({scope, _}) -> true;
scheduler_key(geng_reqs) -> true;
scheduler_key(geng_one) -> true;
scheduler_key(_) -> false.
