%% The wide type survey's workloads (docs/m4-refine-wrap.md §WR34) written
%% in Erlang over its own integers: what a `core` integer type whose BEAM
%% representation is an Erlang integer would cost, the floor for
%% `src/Main.geng`'s `beam big` column. The values and the check values are
%% `src/Main.geng`'s.
%%
%%     escript platform.erl
-module(platform).
-mode(compile).
-export([main/1]).

-define(ROUNDS, 5).
-define(COUNT, 1000).
-define(OPS, 100000).

wrap(V) -> ((V + 16#80000000) band 16#FFFFFFFF) - 16#80000000.

byte_of(_Width, I, J) ->
    V = wrap(wrap(I * 7919) + wrap(J * 104729) + wrap(wrap(I * J) * 31) + wrap((I div 7) * 13)),
    ((V rem 256) + 256) rem 256.

from_bytes(Width, I) ->
    lists:foldl(fun(J, Acc) -> (Acc bsl 8) bor byte_of(Width, I, J) end, 0, lists:seq(0, Width div 8 - 1)).

check(A) -> A band 16#FFFFFF.

time(Width, Name, Work) ->
    Best = lists:foldl(
        fun(_, {Ms0, C0}) ->
            T0 = erlang:monotonic_time(nanosecond),
            C = Work(),
            Ms = erlang:monotonic_time(nanosecond) - T0,
            if Ms < Ms0 -> {Ms, C}; true -> {Ms0, C0} end
        end, {1 bsl 62, 0}, lists:seq(1, ?ROUNDS)),
    {Ns, C} = Best,
    io:format("~s\t~b\t~b\t~b~n", [Name, Width, Ns div ?OPS, ((wrap(C) rem 16777216) + 16777216) rem 16777216]).

each(F) -> each(F, 0, 0).
each(_, ?OPS, Acc) -> Acc;
each(F, I, Acc) -> each(F, I + 1, F(I, Acc)).

main(_) ->
    lists:foreach(fun run/1, [64, 128, 256, 512]).

run(Width) ->
    Half = Width div 2,
    Mask = (1 bsl Width) - 1,
    HalfMask = (1 bsl Half) - 1,
    Values = list_to_tuple([from_bytes(Width, I) || I <- lists:seq(0, ?COUNT - 1)]),
    Copies = list_to_tuple([from_bytes(Width, I) || I <- lists:seq(0, ?COUNT - 1)]),
    Highs = list_to_tuple([V bsr Half || V <- tuple_to_list(Values)]),
    Lows = list_to_tuple([V band HalfMask || V <- tuple_to_list(Values)]),
    At = fun(I, T) -> element((I rem ?COUNT) + 1, T) end,
    VList = tuple_to_list(Values),
    Rep = lists:seq(1, ?OPS div ?COUNT),
    time(Width, "compare", fun() -> each(fun(I, Acc) -> case At(I, Values) < At(I + 1, Values) of true -> Acc + 1; false -> Acc end end) end),
    time(Width, "equal", fun() -> each(fun(I, Acc) -> case At(I, Values) =:= At(I, Copies) of true -> Acc + 1; false -> Acc end end) end),
    time(Width, "add", fun() -> check(lists:foldl(fun(_, S) -> lists:foldl(fun(V, D) -> (V + D) band Mask end, S, VList) end, 0, Rep)) end),
    time(Width, "sub", fun() -> check(lists:foldl(fun(_, S) -> lists:foldl(fun(V, D) -> (D - V) band Mask end, S, VList) end, 0, Rep)) end),
    time(Width, "low half", fun() -> each(fun(I, Acc) -> Acc + check(At(I, Values) band HalfMask) end) end),
    time(Width, "high half", fun() -> each(fun(I, Acc) -> Acc + check(At(I, Values) bsr Half) end) end),
    time(Width, "shift 13", fun() -> each(fun(I, Acc) -> Acc + check(At(I, Values) bsr 13) end) end),
    time(Width, "field 16", fun() -> each(fun(I, Acc) -> Acc + ((At(I, Values) bsr (Half - 5)) band 16#FFFF) end) end),
    time(Width, "join", fun() -> each(fun(I, Acc) -> Acc + check((At(I, Highs) bsl Half) bor At(I + 1, Lows)) end) end),
    time(Width, "xor", fun() -> each(fun(I, Acc) -> Acc + check(At(I, Values) bxor At(I + 1, Values)) end) end).
