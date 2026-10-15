%% m3-pushlast.md §PL22 · geng_prim's array transient as D717 makes it, with
%% its focus, held to a model by random operations: a map of the slots
%% written and the live length, every old transient checked unchanged after
%% what was made from it, `tr_to_array` checked against the model's live
%% prefix and a short answer checked a tuple. Each transient starts from
%% `tr_new`, from a tuple or from a tree, so `tr_from_array`'s three cases are
%% each reached. Run beside a geng_limits whose arr_tree_from() is 64:
%%
%%   erlc geng_prim.erl geng_limits.erl trmodel.erl && erl -noshell -eval 'ok = trmodel:run(), halt().'
-module(trmodel).
-export([run/0]).
-define(P, geng_prim).

run() ->
    rand:seed(exsss, {21, 22, 23}),
    [model(K, Start) || K <- [300, 3000, 20000], Start <- [new, tuple, tree, short]],
    big(),
    ok.

start(new) -> {?P:tr_new(rand:uniform(100)), #{}, 0};
start(short) -> from(lists:seq(1, rand:uniform(40)));
start(tuple) -> from(lists:seq(1, 64 + rand:uniform(3000)));
start(tree) ->
    %% a grown array, which is a tree, with a dropped front
    A = lists:foldl(fun(X, G) -> ?P:arr_append(G, {X}) end, list_to_tuple(lists:seq(1, 64)), lists:seq(65, 64 + rand:uniform(3000))),
    [{_, _, _, _, _}] = A,
    N = ?P:arr_length(A),
    B = ?P:arr_slice(A, 3, N),
    from_array(B).

from(L) -> from_array(list_to_tuple(L)).
from_array(A) ->
    L = ?P:arr_to_list(A),
    {?P:tr_from_array(A), maps:from_list(lists:zip(lists:seq(0, length(L) - 1), L)), length(L)}.

model(K, Start) ->
    {T, M, Live} = start(Start),
    model(K, T, M, Live).

model(0, T, M, Live) -> inv(T, M, Live);
model(K, T, M, Live) ->
    X = rand:uniform(1000000),
    Slots = maps:size(M),
    {T1, M1, Live1} =
        case rand:uniform(11) of
            R when R =< 5 -> {?P:tr_push(T, X), M#{Live => X}, Live + 1};
            R when R =< 8, Slots > 0 ->
                I = rand:uniform(Slots) - 1,
                {?P:tr_set(T, I, X), M#{I => X}, Live};
            9 ->
                %% past what has been written, as JavaScript's trSet may
                I = Slots + rand:uniform(5) - 1,
                {?P:tr_set(T, I, X), M#{I => X}, Live};
            10 when Slots > 0 ->
                %% a run of consecutive writes, as a merge pass makes, which
                %% the focus takes in one leaf
                From = rand:uniform(Slots) - 1,
                Is = lists:seq(From, min(Slots - 1, From + rand:uniform(70))),
                lists:foldl(fun(I, {T0, M0, L0}) -> {?P:tr_set(T0, I, X + I), M0#{I => X + I}, L0} end, {T, M, Live}, Is);
            _ -> {T, M, Live}
        end,
    inv(T1, M1, Live1),
    inv(T, M, Live),
    model(K - 1, T1, M1, Live1).

inv(T, M, Live) ->
    Live = ?P:tr_length(T),
    [true = (?P:tr_get(T, I) =:= V) || {I, V} <- pick(M)],
    A = ?P:tr_to_array(T),
    Want = [maps:get(I, M, undefined) || I <- lists:seq(0, Live - 1)],
    Want = ?P:arr_to_list(A),
    Live = ?P:arr_length(A),
    case Live < 64 of true -> true = is_tuple(A); false -> ok end,
    ok.

pick(M) when map_size(M) =:= 0 -> [];
pick(M) ->
    N = maps:size(M),
    Keys = lists:usort([0, N - 1 | [rand:uniform(N) - 1 || _ <- lists:seq(1, 4)]]),
    [{I, maps:get(I, M)} || I <- Keys, maps:is_key(I, M)].

%% Past the largest tuple: pushes onto a transient and the answer a tree, an
%% append of two long tuples, and a list made an array.
big() ->
    N = 16#FFFFFF + 40,
    T = lists:foldl(fun(X, Acc) -> ?P:tr_push(Acc, X) end, ?P:tr_new(0), lists:seq(1, N)),
    A = ?P:tr_to_array(T),
    [{N, _, _, _, _}] = A,
    N = ?P:arr_get(A, N - 1),
    H = list_to_tuple(lists:seq(1, 16#FFFFFF - 10)),
    B = ?P:arr_append(H, list_to_tuple(lists:seq(1, 100))),
    16#FFFFFF + 90 = ?P:arr_length(B),
    100 = ?P:arr_get(B, 16#FFFFFF + 89),
    C = ?P:arr_from_list(lists:seq(1, N)),
    [{N, _, _, _, _}] = C,
    77 = ?P:arr_get(C, 76),
    D = ?P:arr_insert(list_to_tuple(lists:seq(1, 16#FFFFFF)), 5, x),
    x = ?P:arr_get(D, 5),
    16#FFFFFF + 1 = ?P:arr_length(D),
    ok.
