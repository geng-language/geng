%% m2-beam-toptier.md §TT23's timings: each root of `app/src/Bench.geng` run
%% over a table this process made, in a fresh process, best of five rounds, in
%% ns per read (`MIN_HEAP` below); `erlang` is the same loop of `ets:lookup/2` written in Erlang,
%% and `nothing` Bench's loop with no read in it, what a task step costs.
-module(driver).
-export([main/0]).

-define(M, app@Bench).
-define(N, 200000).

main() ->
    Int = table(7),
    Host = table(#{name => <<"alpha">>, port => 4000}),
    Dict10 = table(maps:from_list([{integer_to_binary(I), I} || I <- lists:seq(1, 10)])),
    Dict100 = table(maps:from_list([{integer_to_binary(I), I} || I <- lists:seq(1, 100)])),
    Rows = [
        {"erlang ets:lookup, Int", fun() -> erlang_loop(element(2, Int), ?N) end},
        {"nothing (a task step)", fun() -> geng_rt:run(?M:getNothing(Int, ?N)) end},
        {"Int", fun() -> geng_rt:run(?M:getInt(Int, ?N)) end},
        {"Int believed", fun() -> geng_rt:run(?M:getIntBelieved(Int, ?N)) end},
        {"Host", fun() -> geng_rt:run(?M:getHost(Host, ?N)) end},
        {"Host believed", fun() -> geng_rt:run(?M:getHostBelieved(Host, ?N)) end},
        {"Dict of 10", fun() -> geng_rt:run(?M:getDict(Dict10, ?N div 10)) end, ?N div 10},
        {"Dict of 10 believed", fun() -> geng_rt:run(?M:getDictBelieved(Dict10, ?N div 10)) end, ?N div 10},
        {"Dict of 100", fun() -> geng_rt:run(?M:getDict(Dict100, ?N div 100)) end, ?N div 100},
        {"Dict of 100 believed", fun() -> geng_rt:run(?M:getDictBelieved(Dict100, ?N div 100)) end, ?N div 100},
        {"set Int", fun() -> geng_rt:run(?M:set(Int, ?N)) end},
        {"set Host", fun() -> geng_rt:run(?M:setHost(Host, ?N)) end}
    ],
    [row(R) || R <- Rows],
    ok.

table(Value) ->
    T = ets:new(bench, [set, public]),
    true = ets:insert(T, {1, Value}),
    {table, T}.

erlang_loop(_, 0) -> ok;
erlang_loop(T, N) ->
    [_] = ets:lookup(T, 1),
    erlang_loop(T, N - 1).

row({Name, Run}) -> row({Name, Run, ?N});
row({Name, Run, N}) ->
    Best = lists:min([once(Run) || _ <- lists:seq(1, 5)]),
    io:format("~-24s ~8.1f ns~n", [Name, Best * 1000 / N]).

%% MIN_HEAP=Words runs each round in a process that starts with that heap, so
%% that no collection is in the time (m2-beam-toptier.md §TT16.1).
once(Run) ->
    Self = self(),
    Opts = case os:getenv("MIN_HEAP") of
        false -> [];
        "" -> [];
        H -> [{min_heap_size, list_to_integer(H)}]
    end,
    {Pid, Ref} = spawn_opt(fun() ->
        T0 = erlang:monotonic_time(microsecond),
        Run(),
        Self ! {self(), erlang:monotonic_time(microsecond) - T0}
    end, [monitor | Opts]),
    receive
        {Pid, Us} -> receive {'DOWN', Ref, _, _, _} -> Us end;
        {'DOWN', Ref, _, _, Reason} -> erlang:error(Reason)
    end.
