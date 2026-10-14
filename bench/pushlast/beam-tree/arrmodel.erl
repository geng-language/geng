%% m3-pushlast.md §PL20 · geng_prim's array primitives with beam-tree.patch applied, held
%% to a list by random operations, every old version checked unchanged after
%% what was made from it, and the rule that an array under arr_tree_from() is a
%% tuple. Run beside a geng_limits whose arr_tree_from() is 64:
%%
%%   erlc geng_prim.erl geng_limits.erl arrmodel.erl && erl -noshell -eval 'ok = arrmodel:run(), halt().'
-module(arrmodel).
-export([run/0]).
-define(P, geng_prim).
inv(A, L) ->
    L = ?P:arr_to_list(A),
    N = length(L),
    N = ?P:arr_length(A),
    case N < 64 of true -> true = is_tuple(A); false -> ok end,
    [true = (?P:arr_get(A, I) =:= lists:nth(I + 1, L)) || I <- pick(N)],
    ok.
pick(0) -> [];
pick(N) -> lists:usort([0, N - 1 | [rand:uniform(N) - 1 || _ <- lists:seq(1, 5)]]).
run() ->
    rand:seed(exsss, {11, 12, 13}),
    [model(K) || K <- [200, 2000, 20000, 20000, 20000]],
    ok.
model(K) -> model(K, {}, []).
model(0, A, L) -> inv(A, L);
model(K, A, L) ->
    N = length(L),
    X = rand:uniform(1000000),
    {A1, L1} =
        case rand:uniform(14) of
            R when R =< 3 -> {?P:arr_append(A, {X}), L ++ [X]};
            R when R =< 5 -> {?P:arr_append({X}, A), [X | L]};
            6 when N > 0 -> F = rand:uniform(N + 1) - 1, T = F + rand:uniform(N - F + 1) - 1,
                  {?P:arr_slice(A, F, T), lists:sublist(L, F + 1, T - F)};
            7 when N > 0 -> {?P:arr_slice(A, 1, N), tl(L)};
            8 when N > 0 -> {?P:arr_slice(A, 0, N - 1), lists:droplast(L)};
            9 when N > 0 -> I = rand:uniform(N) - 1, {?P:arr_set(A, I, X), lists:sublist(L, I) ++ [X | lists:nthtail(I + 1, L)]};
            10 -> I = rand:uniform(N + 1) - 1, {?P:arr_insert(A, I, X), lists:sublist(L, I) ++ [X | lists:nthtail(I, L)]};
            11 when N > 0 -> I = rand:uniform(N) - 1, {?P:arr_remove(A, I), lists:sublist(L, I) ++ lists:nthtail(I + 1, L)};
            12 -> M = rand:uniform(150) - 1, B = list_to_tuple(lists:seq(1, M)),
                  case rand:uniform(2) of 1 -> {?P:arr_append(A, B), L ++ lists:seq(1, M)}; 2 -> {?P:arr_append(B, A), lists:seq(1, M) ++ L} end;
            13 -> M = rand:uniform(40), {lists:foldl(fun(Y, G) -> ?P:arr_append(G, {Y}) end, A, lists:seq(1, M)), L ++ lists:seq(1, M)};
            _ -> {A, L}
        end,
    inv(A1, L1),
    %% the old version is unchanged by what was made from it
    inv(A, L),
    model(K - 1, A1, L1).
