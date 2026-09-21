-module(f3).
-export([main/0]).

%% Each figure is the best of five runs of N calls, each run in a fresh
%% process, so that no run times the garbage an earlier one left.
us(F, N) ->
    Best = lists:min([once(F, N) || _ <- lists:seq(1, 5)]),
    Best / N.

once(F, N) ->
    Self = self(),
    spawn(fun() ->
        {T, _} = timer:tc(fun() -> loop(F, N) end),
        Self ! {t, T}
    end),
    receive {t, T} -> T end.

loop(_, 0) -> ok;
loop(F, N) -> F(), loop(F, N - 1).

pair(Name, Checked, Raw, N) ->
    C = us(Checked, N),
    R = us(Raw, N),
    io:format("~-44s ~8.3f ~8.3f ~8.3f~n", [Name, C, R, C - R]).

main() ->
    L = 'app@Library',
    B = 'app@Boundary',
    io:format("~-44s ~8s ~8s ~8s~n", ["us a call", "checked", "raw", "check"]),
    pair("Boundary.int 7", fun() -> B:int(7) end, fun() -> B:'int$geng'(7) end, 1000000),
    pair("Library.describe {just, 4}", fun() -> L:describe({just, 4}) end, fun() -> L:'describe$geng'({just, 4}) end, 500000),
    [begin
         S = #{count => 0, log => list_to_tuple([<<"add 12">> || _ <- lists:seq(1, K)])},
         pair(io_lib:format("Library.update, a log of ~B strings", [K]),
              fun() -> L:update({add, 1}, S) end,
              fun() -> L:'update$geng'({add, 1}, S) end,
              max(200, 200000 div (K + 1)))
     end || K <- [0, 10, 100, 1000, 10000]],
    [begin
         Xs = list_to_tuple(lists:seq(1, K)),
         pair(io_lib:format("Library.sumInts, ~B Ints", [K]),
              fun() -> L:sumInts(Xs) end,
              fun() -> L:'sumInts$geng'(Xs) end,
              max(200, 200000 div (K + 1)))
     end || K <- [10, 1000]],
    [begin
         Str = binary:copy(<<"h", 233/utf8, "llo w", 246/utf8, "rld ">>, K),
         pair(io_lib:format("Boundary.string, ~B bytes", [byte_size(Str)]),
              fun() -> B:string(Str) end,
              fun() -> B:'string$geng'(Str) end,
              max(200, 200000 div (K + 1)))
     end || K <- [1, 100]],
    pair("Boundary.twice, an Erlang fun", fun() -> B:twice(fun(X) -> X + 1 end) end,
         fun() -> B:'twice$geng'(fun(X) -> X + 1 end) end, 500000),
    pair("Boundary.give, an extern's Int result", fun() -> B:give(<<"7">>) end,
         fun() -> boundary_ext:give(<<"7">>) end, 1000000),
    halt().
