%% m2-beam-toptier.md §TT23.1: the checks a `Table.get` makes, timed alone,
%% a million calls, best of five: `host/2` is the check the backend emits for
%% `Bench.Host`, copied from the build, and the others are `geng_in`'s own.
%% The loop over `Table.get` in driver.erl moves by as much as 100 ns a read
%% with the heap's collections, which is more than any check here costs.
-module(checkcost).
-export([main/0]).
host(W, V) ->
    case V of
        #{name := X0, port := X1} when map_size(V) =:= 2 -> #{name => geng_in:string(W, X0), port => geng_in:int(W, X1)};
        _ -> error(bad)
    end.
loop(_, _, 0) -> ok;
loop(F, V, N) -> _ = F(<<"w">>, V), loop(F, V, N - 1).
t(Name, F, V) ->
    N = 1000000,
    Ts = [begin {T, _} = timer:tc(fun() -> loop(F, V, N) end), T end || _ <- lists:seq(1, 5)],
    io:format("~-28s ~6.1f ns~n", [Name, lists:min(Ts) * 1000 / N]).
main() ->
    H = #{name => <<"alpha">>, port => 4000},
    t("nothing", fun(_, V) -> V end, H),
    t("geng_in:int", fun geng_in:int/2, 4000),
    t("geng_in:string alpha", fun geng_in:string/2, <<"alpha">>),
    t("geng_in:string 100 bytes", fun geng_in:string/2, binary:copy(<<"a">>, 100)),
    t("Host check", fun host/2, H),
    halt().
