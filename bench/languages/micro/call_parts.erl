%% m2-beam-toptier.md §TT16: what each piece of one Geng server call costs,
%% alone, N times in a fresh process. The pieces are the operations the
%% client's and the server's side of `Bench.calls` make per call (§TT16.1 lists
%% which side makes which); each row is the piece and nothing else, and the
%% `loop` row is the loop they all run in, to take off.
-module(call_parts).
-export([main/0]).

-define(N, 1000000).
-define(RUNS, 7).

main() ->
    ok = logger:set_primary_config(level, error),
    io:format("~B times, median of ~B runs, nanoseconds each~n", [?N, ?RUNS]),
    Idle = spawn(fun() -> receive stop -> ok end end),
    Map = #{root => x, stack => [], wait => none, cancel => none, killed => false, on_done => none},
    row("loop", fun(_) -> ok end),
    row("make_ref", fun(_) -> make_ref() end),
    row("atomics new + exchange", fun(_) -> A = atomics:new(1, [{signed, false}]), atomics:exchange(A, 1, 1) end),
    row("monitor alias + demonitor", fun(_) -> R = erlang:monitor(process, Idle, [{alias, demonitor}]), erlang:demonitor(R, [flush]) end),
    row("self send + receive", fun(_) -> self() ! {geng_answer, a, b, c}, receive {geng_answer, _, _, _} -> ok end end),
    row("receive after 0, empty", fun(_) -> receive {geng_answer, _, _, _} -> ok after 0 -> ok end end),
    row("monotonic_time", fun(_) -> erlang:monotonic_time(millisecond) end),
    row("function_exported", fun(_) -> erlang:function_exported('app@Bench', 'handleCall$reply', 1) end),
    row("pd put/get/erase, ref key", fun(_) -> K = {gp, make_ref()}, put(K, Map), _ = get(K), erase(K) end),
    row("pd put/get/erase, int key", fun(I) -> K = {gp, I}, put(K, Map), _ = get(K), erase(K) end),
    row("pd update of a gp map", fun(_) -> put(k, (get(k0))#{wait := none, cancel := none}) end, fun() -> put(k0, Map) end),
    row("get() of a server's pd", fun(_) -> [K || {K, _} <- get(), is_tuple(K)] end, fun server_pd/0),
    row("pd get of an absent key", fun(_) -> get(geng_reqs) end),
    row("build: callWithin tree", fun(_) -> 'github_dcom@geng_hlanguage@beam@Beam@Client':'callWithin$s0'(5000, {pid, Idle}, add) end),
    row("build: callWithin + andThen", fun(I) -> T = 'github_dcom@geng_hlanguage@beam@Beam@Client':'callWithin$s0'(5000, {pid, Idle}, add), ((core@Task:andThen())(fun(_) -> I end))(T) end),
    row("build: server callback", fun(I) -> {call, F} = 'app@Bench':handleCall(add), F(I) end),
    row("geng_rt:run succeed", fun(I) -> geng_rt:run({succeed, I}) end),
    row("geng_rt:run succeed, server pd", fun(I) -> geng_rt:run({succeed, I}) end, fun server_pd/0),
    row("geng_rt:run callback", fun(I) -> {call, F} = 'app@Bench':handleCall(add), geng_rt:run(F(I), undefined) end, fun server_pd/0),
    Idle ! stop,
    erlang:halt(0).

%% What a gen_server's process dictionary holds: proc_lib's two and the label.
server_pd() ->
    put('$ancestors', [self()]),
    put('$initial_call', {geng_server, init, 1}),
    proc_lib:set_label({geng_server, 'app@Bench'}).

row(Name, F) -> row(Name, F, fun() -> ok end).

row(Name, F, Setup) ->
    Ts = lists:sort([fresh(fun() -> Setup(), element(1, timer:tc(fun() -> loop(F, ?N) end)) end)
                     || _ <- lists:seq(1, ?RUNS)]),
    T = lists:nth((?RUNS + 1) div 2, Ts),
    io:format("  ~-32s ~6.1f ns~n", [Name, T * 1000 / ?N]).

loop(_, 0) -> ok;
loop(F, N) -> _ = F(N), loop(F, N - 1).

fresh(F) ->
    {Pid, Ref} = spawn_monitor(fun() -> exit({done, F()}) end),
    receive {'DOWN', Ref, process, Pid, {done, R}} -> R end.
