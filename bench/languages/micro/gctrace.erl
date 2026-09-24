%% m2-beam-toptier.md §TT13: the collections one run makes, before and after
%% the benchmark's process has built its word_count text.
-module(gctrace).
-export([main/1]).

main(_) ->
    Fs = [{tuple_node, fun() -> dict_micro:tn_fill(1, 200000, empty) end},
          {erlang, fun() -> driver:call(erlang, map_sum, [200000]) end}],
    [F() || {_, F} <- Fs],
    [count(N, "before text", F) || {N, F} <- Fs],
    Text = driver:text(200000),
    [count(N, "after text", F) || {N, F} <- Fs],
    _ = byte_size(Text),
    halt().

count(Name, When, F) ->
    Me = self(),
    Tracer = spawn(fun() -> tracer(#{}) end),
    erlang:trace(Me, true, [garbage_collection, {tracer, Tracer}]),
    {T, _} = timer:tc(F),
    erlang:trace(Me, false, [garbage_collection]),
    Tracer ! {done, Me},
    receive {counts, C} -> ok end,
    io:format("~-11s ~-12s ~7B us  ~p~n", [Name, When, T, C]).

tracer(C) ->
    receive
        {trace, _, gc_minor_start, I} -> tracer(bump(minor, I, C));
        {trace, _, gc_major_start, I} -> tracer(bump(major, I, C));
        {trace, _, _, _} -> tracer(C);
        {done, P} -> P ! {counts, C}
    end.

bump(K, I, C) ->
    H = proplists:get_value(heap_block_size, I),
    O = proplists:get_value(old_heap_block_size, I),
    maps:update_with(K, fun({N, _, _}) -> {N + 1, H, O} end, {1, H, O}, C).
