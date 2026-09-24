%% m2-beam-toptier.md §TT13: the benchmark's own process, reproduced -- the
%% process `erl -run` starts, which builds the word_count text before it times.
-module(slowstate).
-export([main/1]).

t(F) -> F(), lists:nth(3, lists:sort([element(1, timer:tc(F)) || _ <- lists:seq(1, 5)])).

seq(Label) ->
    Fs = [{geng, fun() -> driver:call(geng, map_sum, [200000]) end},
          {map_node, fun() -> dict_micro:mn_fill(1, 200000, empty) end},
          {tuple_node, fun() -> dict_micro:tn_fill(1, 200000, empty) end},
          {erlang, fun() -> driver:call(erlang, map_sum, [200000]) end}],
    B = [t(F) || {_, F} <- Fs],
    Text = driver:text(200000),
    A = [t(F) || {_, F} <- Fs],
    io:format("~s~n", [Label]),
    [io:format("  ~-12s before text ~7B  after ~7B  ~4.1fx~n", [N, X, Y, Y / X])
     || {{N, _}, X, Y} <- lists:zip3(Fs, B, A)],
    byte_size(Text).

main([Mode]) ->
    case Mode of
        "self" -> seq("the -run process");
        "spawn" ->
            S = self(),
            spawn(fun() -> seq("spawned from -run"), S ! ok end),
            receive ok -> ok end
    end,
    halt().
