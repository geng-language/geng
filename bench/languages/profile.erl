%% m2-beam-toptier.md §TT13: one language's one workload, run over and over for
%% a number of seconds, for a profiler to look at. Two ways:
%%
%%   loop    runs it and nothing else, for `perf` to sample from outside the VM
%%           (profile.sh starts erl with +JPperf true, so the JIT's code has
%%           names perf can read);
%%   sample  runs it in one process and samples that process's stack from
%%           another, every millisecond, in the VM itself -- which needs no
%%           kernel permission, and does not trace, so it does not charge a
%%           call more than the call costs. §TT12 is why that matters: eprof
%%           traces, and it put 30% of map_sum where there was none.
%%
%% `sample` prints the functions most often on top of the stack (self time)
%% and most often anywhere on it (inclusive time), as a share of samples.
-module(profile).
-export([main/1]).

main([Lang, Workload, Seconds, Mode]) ->
    ok = logger:set_primary_config(level, error),
    L = list_to_atom(Lang),
    W = list_to_atom(Workload),
    Args = args(W),
    Until = erlang:monotonic_time(millisecond) + list_to_integer(Seconds) * 1000,
    case list_to_atom(Mode) of
        loop ->
            Runs = loop(L, W, Args, Until, 0),
            io:format("~s ~s: ~B runs~n", [Lang, Workload, Runs]);
        sample ->
            Self = self(),
            Worker = spawn(fun() -> Self ! {runs, loop(L, W, Args, Until, 0)} end),
            Samples = sample(Worker, []),
            Runs = receive {runs, R} -> R end,
            report(Lang, Workload, Runs, Samples)
    end,
    erlang:halt(0).

args(fib) -> [27];
args(map_sum) -> [200000];
args(word_count) -> [driver:text(200000)];
args(server_calls) -> [100000].

loop(L, W, Args, Until, N) ->
    _ = driver:call(L, W, Args),
    case erlang:monotonic_time(millisecond) < Until of
        true -> loop(L, W, Args, Until, N + 1);
        false -> N + 1
    end.

sample(Worker, Acc) ->
    case erlang:process_info(Worker, current_stacktrace) of
        undefined -> Acc;
        {current_stacktrace, Stack} ->
            receive after 1 -> ok end,
            sample(Worker, [[{M, F, A} || {M, F, A, _} <- Stack] | Acc])
    end.

report(Lang, Workload, Runs, Samples) ->
    Total = length(Samples),
    Self = count([hd(S) || S <- Samples, S =/= []]),
    Incl = count(lists:append([lists:usort(S) || S <- Samples])),
    io:format("~s ~s: ~B runs, ~B samples~n~nself~n", [Lang, Workload, Runs, Total]),
    show(Self, Total),
    io:format("~ninclusive~n"),
    show(Incl, Total).

count(Items) ->
    lists:reverse(lists:keysort(2, maps:to_list(lists:foldl(
        fun(I, M) -> maps:update_with(I, fun(C) -> C + 1 end, 1, M) end, #{}, Items)))).

show(Counts, Total) ->
    [io:format("  ~5.1f%  ~p~n", [100 * C / Total, MFA]) || {MFA, C} <- lists:sublist(Counts, 25)].
