%% m3-pushlast.md §PL22 · `Array.sort`'s merge passes (core's sortPasses,
%% mergePass and mergeRuns) over a transient, in plain Erlang: `old` is the
%% transient on stdlib's `array` before D722, `new` geng_prim's. Run beside
%% geng_prim and a geng_limits whose arr_tree_from() is 64:
%%
%%   erlc geng_prim.erl geng_limits.erl sortb.erl && erl -noshell -eval 'sortb:run(new, 4096000), halt().'
-module(sortb).
-export([run/2]).
new_from(A) -> geng_prim:tr_from_array(A).
run(Form, N) ->
    rand:seed(exsss, {1,2,3}),
    A = list_to_tuple([rand:uniform(1 bsl 30) || _ <- lists:seq(1, N)]),
    {T, _} = timer:tc(fun() -> sort(Form, A, N) end),
    io:format("~p ~p ~.3f s~n", [Form, N, T / 1.0e6]).
from(new, A) -> new_from(A);
from(old, A) -> {geng_tr, tuple_size(A), array:from_list(tuple_to_list(A))}.
get(new, T, I) -> geng_prim:tr_get(T, I);
get(old, {geng_tr, _, A}, I) -> array:get(I, A).
set(new, T, I, V) -> geng_prim:tr_set(T, I, V);
set(old, {geng_tr, L, A}, I, V) -> {geng_tr, L, array:set(I, V, A)}.
sort(F, A, N) -> passes(F, from(F, A), from(F, A), 1, N).
passes(_, Src, _, W, N) when W >= N -> Src;
passes(F, Src, Dst, W, N) -> passes(F, mpass(F, Src, Dst, 0, W, N), Src, W + W, N).
mpass(_, _, Dst, Lo, _, N) when Lo >= N -> Dst;
mpass(F, Src, Dst, Lo, W, N) ->
    Mid = min(Lo + W, N), Hi = min(Mid + W, N),
    mpass(F, Src, runs(F, Src, Dst, Lo, Mid, Mid, Hi, Lo), Lo + W + W, W, N).
runs(F, S, D, I, Mid, J, Hi, Out) when I < Mid, J < Hi ->
    L = get(F, S, I), R = get(F, S, J),
    if R < L -> runs(F, S, set(F, D, Out, R), I, Mid, J + 1, Hi, Out + 1);
       true -> runs(F, S, set(F, D, Out, L), I + 1, Mid, J, Hi, Out + 1) end;
runs(F, S, D, I, Mid, J, Hi, Out) when I < Mid -> runs(F, S, set(F, D, Out, get(F, S, I)), I + 1, Mid, J, Hi, Out + 1);
runs(F, S, D, I, Mid, J, Hi, Out) when J < Hi -> runs(F, S, set(F, D, Out, get(F, S, J)), I, Mid, J + 1, Hi, Out + 1);
runs(_, _, D, _, _, _, _, _) -> D.
