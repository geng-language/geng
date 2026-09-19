%% BEAM survey · geng_rt held to §E18's rules, and the survey's questions run.
%% Each row prints what was run and what came back; the rule it is held to is in
%% the comment above it.

-module(survey_demo).
-export([main/0, foreign_crasher/0]).

-import(geng_rt, [succeed/1, fail/1, and_then/2, on_error/2, map/2, bracket/3,
                  sleep/1, concurrent/1, race/1, run/1]).

say(Q, A) -> io:format("~-66s ~p~n", [Q, A]).

%% A log the tasks append to, so the order of release handlers is visible.
log_start() -> put(log, []), ok.
logger() -> Self = self(), fun(Line) -> Self ! {log, Line} end.
log_task(L, Line) -> {binding, fun(Answer) -> L(Line), Answer(succeed({})), none end}.
log_read() -> log_read([]).
log_read(Acc) -> receive {log, X} -> log_read([X | Acc]) after 50 -> lists:reverse(Acc) end.

then(T1, T2) -> and_then(fun(_) -> T2 end, T1).

%% ---- Source (source-fan-in's rows, with Erlang externs) ----------------------

%% An extern runs in the calling Geng process: burst emits from there, later
%% emits from a foreign process, shut is the implementation's close.
burst(S, Label, N) -> {binding, fun(A) ->
    [geng_rt:emit(S, Label ++ integer_to_list(I)) || I <- lists:seq(0, N - 1)],
    A(succeed({})), none end}.
later(S, V) -> {binding, fun(A) ->
    spawn(fun() -> timer:sleep(1), geng_rt:emit(S, V) end), A(succeed({})), none end}.
after_close(S) -> {binding, fun(A) ->
    {geng_source, Pid} = S, Pid ! close, geng_rt:emit(S, "ignored"), A(succeed({})), none end}.

drain(S, Acc) ->
    and_then(fun(nothing) -> succeed(lists:reverse(Acc));
                ({just, V}) -> drain(S, [V | Acc]) end,
             geng_rt:source_next(S)).

with_source(Use) ->
    and_then(fun(S) -> bracket(succeed(S), fun geng_rt:source_close/1, Use) end,
             geng_rt:source_new()).

source_rows() ->
    Rows =
      [{"fan-in: two implementations, one reader, arrival order",
        with_source(fun(S) -> then(burst(S, "a", 2), then(burst(S, "b", 2),
                     then(geng_rt:source_close(S), drain(S, [])))) end)},
       {"a reader parked before the event exists is woken",
        with_source(fun(S) -> then(later(S, "woken"), geng_rt:source_next(S)) end)},
       {"next after close and drain is Nothing",
        with_source(fun(S) -> then(burst(S, "x", 1), then(geng_rt:source_close(S),
                     then(geng_rt:source_next(S), geng_rt:source_next(S)))) end)},
       {"close is idempotent",
        with_source(fun(S) -> then(geng_rt:source_close(S), then(geng_rt:source_close(S),
                     geng_rt:source_next(S))) end)},
       {"an event emitted after close is dropped",
        with_source(fun(S) -> then(after_close(S), geng_rt:source_next(S)) end)},
       %% prim-coverage's row: the read is a race child, not the creator
       {"a Source read inside a race child (prim-coverage)",
        with_source(fun(S) -> then(burst(S, "y", 1),
                     race([geng_rt:source_next(S),
                           then(sleep(100), succeed(nothing_arrived))])) end)},
       %% the deadline idiom, then an event after it: the cancelled child
       %% must not have taken it
       {"next with a deadline that passes, then the next event",
        with_source(fun(S) ->
            and_then(fun(First) -> then(burst(S, "late", 1),
                                        map(fun(Second) -> {First, Second} end,
                                            geng_rt:source_next(S))) end,
                     on_error(fun(E) -> succeed(E) end,
                              race([geng_rt:source_next(S), then(sleep(10), fail(deadline))])))
        end)}],
    [begin {ok, V} = run(T), say(Name, V) end || {Name, T} <- Rows],
    lost_events().

%% A deadline racing an emit, many times: how often does the event go to the
%% cancelled reader and vanish?
lost_events() ->
    N = 2000,
    {Lost, InRace, After} = lists:foldl(fun({A, B, C}, {X, Y, Z}) -> {A + X, B + Y, C + Z} end,
                                        {0, 0, 0}, [lost_once(I) || I <- lists:seq(1, N)]),
    say("deadline racing an emit, 2,000 times: lost / read in the race / read after",
        {Lost, InRace, After}).

lost_once(I) ->
    {ok, R} = run(with_source(fun(S) ->
        Emit = {binding, fun(A) ->
            spawn(fun() -> busy((I rem 100) * 4), geng_rt:emit(S, ev) end), A(succeed({})), none end},
        %% a deadline spread over the same range, independently, so that both
        %% orders happen whatever the scheduler's own setup costs
        Deadline = {binding, fun(A) ->
            spawn(fun() -> busy(((I * 37) rem 100) * 4), A(fail(deadline)) end), none end},
        then(Emit,
             and_then(fun(Raced) ->
                          then(sleep(2), then(geng_rt:source_close(S),
                               map(fun(Rest) -> {Raced, Rest} end, drain(S, []))))
                      end,
                      on_error(fun(_) -> succeed(timed_out) end,
                               race([geng_rt:source_next(S), Deadline])))) end)),
    %% the event arrives exactly once: in the race, or in the drain after it
    case R of
        {{just, ev}, []} -> {0, 1, 0};
        {timed_out, [ev]} -> {0, 0, 1};
        {timed_out, []} -> {1, 0, 0}
    end.

busy(0) -> ok;
busy(N) -> _ = lists:seq(1, 200), busy(N - 1).

%% ---- bracket and the scopes --------------------------------------------------

scope_rows() ->
    %% bracket-release-on-failure: release runs, the body's error survives
    log_start(), L = logger(),
    R1 = run(bracket(succeed(r), fun(R) -> log_task(L, {released, R}) end,
                     fun(_) -> fail(body_failed) end)),
    say("bracket, body fails", {R1, log_read()}),

    %% concurrent-cancel-waits: the failing child cancels its sibling, and the
    %% sibling's release has run before concurrent answers
    Hold = fun(Name) -> bracket(succeed(Name), fun(N) -> log_task(L, {released, N}) end,
                                 fun(_) -> then(sleep(1000), succeed(late)) end) end,
    R2 = run(on_error(fun(E) -> then(log_task(L, {scope_answered, E}), fail(E)) end,
                      concurrent([Hold(a), then(sleep(10), fail(boom)), Hold(b)]))),
    say("concurrent, one child fails", {R2, log_read()}),

    %% task-race: the first to settle wins, a failure included
    R3 = run(race([then(sleep(50), succeed(slow)), then(sleep(10), fail(fast))])),
    say("race, the failure settles first", R3),

    %% nested scopes: a race cancels a concurrent, whose children release
    %% before the race answers, innermost first within each child
    Nest = fun(N) -> bracket(succeed({outer, N}), fun(X) -> log_task(L, {released, X}) end,
                     fun(_) -> Hold({inner, N}) end) end,
    R4 = run(on_error(fun(E) -> then(log_task(L, race_answered), fail(E)) end,
                      race([concurrent([Nest(1), Nest(2)]), then(sleep(20), fail(timeout))]))),
    say("race cancels a concurrent of two brackets", {R4, log_read()}).

%% ---- Q1 · exit signals -------------------------------------------------------

foreign_crasher() -> receive go -> exit(boom) end.

%% An extern that starts a linked foreign process and returns at once.
start_linked_crasher(DelayMs) -> {binding, fun(A) ->
    F = spawn_link(?MODULE, foreign_crasher, []),
    erlang:send_after(DelayMs, F, go),
    A(succeed(F)), none end}.

exit_rows() ->
    Self = self(),
    L = fun(Line) -> Self ! {log, Line} end,
    %% A foreign process linked by an extern in one child of a concurrent
    %% crashes. The child dies with the foreign reason, its scope's coordinator
    %% dies with it, and the sibling sees its parent exit: a cancellation, so
    %% the sibling's release runs. main then dies with the same reason.
    Status = geng_rt:run_main(
        concurrent([then(start_linked_crasher(10), sleep(1000)),
                    bracket(succeed(sibling), fun(N) -> log_task(L, {released, N}) end,
                            fun(_) -> sleep(1000) end)])),
    say("foreign linked process crashes inside a concurrent: exit status", Status),
    say("  and the sibling's release handler ran", log_read()),

    %% An OTP-style shutdown: the process that owns a Geng fiber exits with
    %% `shutdown`. The fiber traps exits, so it is a cancellation.
    Owner = spawn(fun() ->
        _ = geng_rt:spawn_fiber(bracket(succeed(held), fun(N) -> log_task(L, {released, N}) end,
                                        fun(_) -> sleep(5000) end), fun(_) -> ok end),
        timer:sleep(20),
        exit(shutdown) end),
    _ = Owner,
    say("the owner of a fiber shuts down: the fiber", log_read()),

    %% Cancelling a fiber that is in the middle of a pure computation: the kill
    %% is taken at its next wait, so a race waits for it.
    Busy = fun() -> {binding, fun(A) -> A(succeed(spin(40000000))), none end} end,
    {T, R} = timer:tc(fun() ->
        run(race([and_then(fun(_) -> sleep(1) end, Busy()), then(sleep(5), fail(timeout))])) end),
    say("race against a fiber busy in pure code: answer, and ms taken", {R, T div 1000}).

spin(0) -> done;
spin(N) -> spin(N - 1).

%% ---- Q3 · a gen_server whose callbacks are Geng functions --------------------

genserver_rows() ->
    %% handle_call is a Geng function Request -> State -> Task x {Reply, State}.
    %% It uses concurrent and a bracket, so it needs a scheduler, and the
    %% scheduler it gets is geng_rt:run in the gen_server's own process.
    HandleCall = fun({add, N}, Count) ->
                         map(fun([A, B]) -> {A + B, Count + A + B} end,
                             concurrent([then(sleep(5), succeed(N)), succeed(N)]));
                    (explode, _) -> fail(refused)
                 end,
    {ok, Pid} = gen_server:start(geng_server, {HandleCall, 0}, []),
    say("gen_server:call, a Geng callback running concurrent", gen_server:call(Pid, {add, 3})),
    say("  and again, state carried", gen_server:call(Pid, {add, 4})),
    M = monitor(process, Pid),
    R = try gen_server:call(Pid, explode) catch exit:E -> {caller_exit, element(1, E)} end,
    say("a callback's Task fails: the call", R),
    receive {'DOWN', M, _, _, Why} -> say("  and the server stops with", Why) end.

%% ---- cost ---------------------------------------------------------------------

cost_rows() ->
    N = 1000000,
    {T1, {ok, N}} = timer:tc(fun() -> run(geng_rt:steps(N)) end),
    say("andThen steps per microsecond, one process", round(N / T1 * 100) / 100),
    K = 10000,
    {T2, {ok, L}} = timer:tc(fun() -> run(concurrent([succeed(I) || I <- lists:seq(1, K)])) end),
    K = length(L),
    say("concurrent of 10,000 trivial children, us per child", round(T2 / K * 100) / 100),
    M = 10000,
    {T3, _} = timer:tc(fun() ->
        [run(concurrent([succeed(1), succeed(2)])) || _ <- lists:seq(1, M)] end),
    say("map2 of two succeeds (a scope of two), us per call", round(T3 / M * 100) / 100),
    %% Source as a process: an emit and then a next, in one Geng process
    E = 100000,
    {ok, S} = run(geng_rt:source_new()),
    Pair = and_then(fun(_) -> geng_rt:source_next(S) end,
                    {binding, fun(A) -> geng_rt:emit(S, x), A(succeed({})), none end}),
    {T4, _} = timer:tc(fun() -> [run(Pair) || _ <- lists:seq(1, E)] end),
    say("Source: an emit then a next, us per event", round(T4 / E * 100) / 100).

main() ->
    io:format("OTP ~s~n", [erlang:system_info(otp_release)]),
    process_flag(trap_exit, true),
    source_rows(),
    scope_rows(),
    exit_rows(),
    genserver_rows(),
    cost_rows(),
    halt().
