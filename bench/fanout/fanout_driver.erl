%% m2-beam-toptier.md §TT41: a tree of several Geng processes against Erlang,
%% as bench/languages/driver.erl times the tree of one. Each row runs once to
%% warm up and then five times, each in a fresh process, and the median is
%% reported; Geng's answer is checked against Erlang's before its time counts.
-module(fanout_driver).
-export([main/0, main/1, geng/3, servers/2, loop/1]).

-define(RUNS, 5).

main() -> main([]).

main(Only) ->
    ok = logger:set_primary_config(level, error),
    io:format("OTP ~s, ~B schedulers; median of ~B runs~n",
              [erlang:system_info(otp_release), erlang:system_info(schedulers_online), ?RUNS]),
    io:format("~-34s ~8s ~12s ~12s ~9s~n", ["", "calls", "erlang us", "geng us", "x erlang"]),
    [row(R) || R <- rows(), Only =:= [] orelse lists:member(atom_to_list(element(2, R)), Only)],
    erlang:halt(0).

%% {label, workload, servers, arguments, calls made}
rows() ->
    [{"sequential, 100000 calls", sequential, 1, [100000], 100000},
     {"fanout, 1 server x 20000", fanout, 1, [20000], 20000},
     {"fanout, 4 servers x 20000", fanout, 4, [20000], 80000},
     {"fanout, 16 servers x 5000", fanout, 16, [5000], 80000},
     {"fanout raced, 4 servers x 20000", fanout_raced, 4, [20000], 80000},
     {"fanout raced, 16 servers x 5000", fanout_raced, 16, [5000], 80000},
     {"fibers, 16 x 5000, 4 servers", fibers, 4, [16, 5000], 80000},
     {"fibers, 256 x 312, 4 servers", fibers, 4, [256, 312], 79872},
     {"fibers, 4096 x 20, 4 servers", fibers, 4, [4096, 20], 81920}].

row({Label, W, K, Args, Calls}) ->
    {TE, AE} = time(fun() -> erlang_run(W, K, Args) end),
    {TG, AG} = time(fun() -> geng(W, K, Args) end),
    AG =:= AE orelse error({W, geng_answered, AG, erlang_answered, AE}),
    io:format("~-34s ~8B ~12B ~12B ~8.2fx   (~.2f / ~.2f us a call)~n",
              [Label, Calls, TE, TG, TG / TE, TE / Calls, TG / Calls]).

erlang_run(W, K, Args) ->
    Servers = [fanout_erl:start() || _ <- lists:seq(1, K)],
    R = apply(fanout_erl, W, [Servers | Args]),
    [gen_server:stop(S) || S <- Servers],
    R.

%% Both sides start their servers inside the timed run: a few, in well under
%% a millisecond, where a row's run is tens of them.
servers(geng, K) ->
    [begin {ok, P} = geng_server:start_link('app@Fanout', #{}), unlink(P), P end
     || _ <- lists:seq(1, K)].

geng(W, K, Args) ->
    Servers = servers(geng, K),
    Tuple = list_to_tuple([{pid, P} || P <- Servers]),
    {ok, R} = geng_rt:run(apply('app@Fanout', geng_name(W), [Tuple | Args])),
    [gen_server:stop(S) || S <- Servers],
    R.

geng_name(fanout_raced) -> fanoutRaced;
geng_name(W) -> W.

time(F) ->
    _ = fresh(F),
    Runs = [fresh(fun() -> timer:tc(F) end) || _ <- lists:seq(1, ?RUNS)],
    lists:nth((?RUNS + 1) div 2, lists:keysort(1, Runs)).

fresh(F) ->
    {Pid, Ref} = spawn_monitor(fun() -> exit({done, F()}) end),
    receive {'DOWN', Ref, process, Pid, {done, R}} -> R end.

%% perf.sh's entry: one Geng row, run again and again for SECONDS, so that a
%% profile is of that row alone. `-run fanout_driver loop W K ARG... SECONDS`.
loop(Strs) ->
    [W, K | Rest] = Strs,
    {ArgStrs, [Secs]} = lists:split(length(Rest) - 1, Rest),
    Args = [list_to_integer(A) || A <- ArgStrs],
    End = erlang:monotonic_time(millisecond) + 1000 * list_to_integer(Secs),
    N = loop(list_to_atom(W), list_to_integer(K), Args, End, 0),
    io:format("~B runs~n", [N]),
    erlang:halt(0).

loop(W, K, Args, End, N) ->
    case erlang:monotonic_time(millisecond) >= End of
        true -> N;
        false -> _ = fresh(fun() -> geng(W, K, Args) end), loop(W, K, Args, End, N + 1)
    end.
