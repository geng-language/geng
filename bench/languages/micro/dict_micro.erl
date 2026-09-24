%% m2-beam-toptier.md §TT13: what map_sum's and word_count's Dict costs, one
%% change at a time. Every variant does map_sum's work (insert 1..N with value
%% I rem 1000, then fold the values into a sum) or word_count's (count each
%% word of a list), and differs from the one above it in one thing:
%%
%%   emitted     Geng's own emitted code, core@Dict through app@Bench;
%%   map_node    the same left-leaning red-black tree (core's Dict.set and
%%               balance, clause for clause), a node still a tuple around a
%%               five-key map, written by hand: one match per node, no join
%%               closures, no 32-bit wrap;
%%   tuple_node  the same tree with a node as one flat tuple, the way Gleam
%%               and Erlang write a record-like constructor;
%%   gb_trees    Erlang's own balanced tree (ordered, no colour);
%%   maps        an Erlang map, as Gleam's dict and Elixir's Map are.
-module(dict_micro).
-export([main/0, mn_fill/3, tn_fill/3, mp_fill/3]).

-define(RUNS, 9).
-define(N, 200000).

main() ->
    ok = logger:set_primary_config(level, error),
    Words = binary:split(driver:text(?N), <<" ">>, [global]),
    io:format("median of ~B runs, microseconds~n~n", [?RUNS]),
    io:format("map_sum ~B~n", [?N]),
    Sum = 'app@Bench':mapSum(?N),
    row("emitted", fun() -> 'app@Bench':mapSum(?N) end, Sum),
    row("map_node", fun() -> sum(fun mn_fold/3, mn_fill(1, ?N, empty)) end, Sum),
    row("tuple_node", fun() -> sum(fun tn_fold/3, tn_fill(1, ?N, empty)) end, Sum),
    row("gb_trees", fun() -> gb_sum(gb_fill(1, ?N, gb_trees:empty())) end, Sum),
    row("maps", fun() -> maps:fold(fun(_, V, S) -> S + V end, 0, mp_fill(1, ?N, #{})) end, Sum),
    io:format("~nword_count's counting, ~B words already split~n", [length(Words)]),
    Count = 'app@Bench':wordCount(driver:text(?N)),
    WordsT = list_to_tuple(Words),
    Text = driver:text(?N),
    row("emitted (split too)", fun() -> 'app@Bench':wordCount(Text) end, Count),
    row("emitted String.split", fun() -> tuple_size('core@String':split(<<" ">>, Text)) end, length(Words)),
    row("gleam string.split", fun() -> length(gleam@string:split(Text, <<" ">>)) end, length(Words)),
    row("binary:split", fun() -> length(binary:split(Text, <<" ">>, [global])) end, length(Words)),
    row("emitted Array.foldl", fun() -> count_emitted(WordsT) end, Count),
    row("map_node", fun() -> mn_count(lists:foldl(fun mn_bump/2, empty, Words)) end, Count),
    row("tuple_node", fun() -> tn_count(lists:foldl(fun tn_bump/2, empty, Words)) end, Count),
    row("tuple_node, one pass", fun() -> tn_count(lists:foldl(fun tn_bump1/2, empty, Words)) end, Count),
    row("tuple_node, one pass, =:= first", fun() -> tn_count(lists:foldl(fun tn_bump2/2, empty, Words)) end, Count),
    row("gb_trees", fun() -> gb_trees:size(lists:foldl(fun gb_bump/2, gb_trees:empty(), Words)) end, Count),
    row("maps", fun() -> map_size(lists:foldl(fun mp_bump/2, #{}, Words)) end, Count),
    erlang:halt(0).

%% Each run in a process of its own, as driver.erl times them (§TT13).
fresh(F) ->
    {Pid, Ref} = spawn_monitor(fun() -> exit({done, F()}) end),
    receive {'DOWN', Ref, process, Pid, {done, R}} -> R end.

row(Name, F, Expect) ->
    Expect = F(),
    Ts = lists:sort([fresh(fun() -> element(1, timer:tc(F)) end) || _ <- lists:seq(1, ?RUNS)]),
    io:format("  ~-22s ~9B~n", [Name, lists:nth((?RUNS + 1) div 2, Ts)]).

%% Geng's Dict.update over the words, through the emitted code but without
%% String.split, so the two halves of word_count can be told apart.
count_emitted(Words) ->
    Bump = fun(M) -> case M of {just, C} -> {just, C + 1}; nothing -> {just, 1} end end,
    D = lists:foldl(fun(W, Acc) -> 'core@Dict':'update$s0'(W, Bump, Acc) end,
                    rBEmpty_gren_builtin, tuple_to_list(Words)),
    'core@Dict':count(D).

sum(Fold, T) -> Fold(fun(_, V, S) -> S + V end, 0, T).

%% -- map_node: core's tree, a node a tuple around a map -----------------------

node(C, K, V, L, R) -> {rBNode_gren_builtin, #{color => C, key => K, value => V, left => L, right => R}}.

mn_fill(I, N, D) when I > N -> D;
mn_fill(I, N, D) -> mn_fill(I + 1, N, mn_set(I, I rem 1000, D)).

mn_set(K, V, D) ->
    case mn_help(K, V, D) of
        {rBNode_gren_builtin, #{color := red} = M} -> {rBNode_gren_builtin, M#{color := black}};
        X -> X
    end.

mn_help(K, V, empty) -> node(red, K, V, empty, empty);
mn_help(K, V, {rBNode_gren_builtin, #{color := C, key := NK, value := NV, left := L, right := R}}) ->
    if K < NK -> mn_balance(C, NK, NV, mn_help(K, V, L), R);
       NK < K -> mn_balance(C, NK, NV, L, mn_help(K, V, R));
       true -> node(C, NK, V, L, R)
    end.

mn_balance(C, K, V, L, R) ->
    case R of
        {rBNode_gren_builtin, #{color := red, key := RK, value := RV, left := RL, right := RR}} ->
            case L of
                {rBNode_gren_builtin, #{color := red, key := LK, value := LV, left := LL, right := LR}} ->
                    node(red, K, V, node(black, LK, LV, LL, LR), node(black, RK, RV, RL, RR));
                _ ->
                    node(C, RK, RV, node(red, K, V, L, RL), RR)
            end;
        _ ->
            case L of
                {rBNode_gren_builtin, #{color := red, key := LK, value := LV, right := LR,
                    left := {rBNode_gren_builtin, #{color := red, key := LLK, value := LLV, left := LLL, right := LLR}}}} ->
                    node(red, LK, LV, node(black, LLK, LLV, LLL, LLR), node(black, K, V, LR, R));
                _ ->
                    node(C, K, V, L, R)
            end
    end.

mn_fold(_, Acc, empty) -> Acc;
mn_fold(F, Acc, {rBNode_gren_builtin, #{key := K, value := V, left := L, right := R}}) ->
    mn_fold(F, F(K, V, mn_fold(F, Acc, L)), R).

mn_get(_, empty) -> nothing;
mn_get(K, {rBNode_gren_builtin, #{key := NK, value := V, left := L, right := R}}) ->
    if K < NK -> mn_get(K, L); NK < K -> mn_get(K, R); true -> {just, V} end.

mn_bump(W, D) ->
    case mn_get(W, D) of
        {just, C} -> mn_set(W, C + 1, D);
        nothing -> mn_set(W, 1, D)
    end.

mn_count(empty) -> 0;
mn_count({rBNode_gren_builtin, #{left := L, right := R}}) -> mn_count(L) + 1 + mn_count(R).

%% -- tuple_node: the same tree, a node one flat tuple ---------------------------

tn_fill(I, N, D) when I > N -> D;
tn_fill(I, N, D) -> tn_fill(I + 1, N, tn_set(I, I rem 1000, D)).

tn_set(K, V, D) ->
    case tn_help(K, V, D) of
        {node, red, NK, NV, L, R} -> {node, black, NK, NV, L, R};
        X -> X
    end.

tn_help(K, V, empty) -> {node, red, K, V, empty, empty};
tn_help(K, V, {node, C, NK, NV, L, R}) ->
    if K < NK -> tn_balance(C, NK, NV, tn_help(K, V, L), R);
       NK < K -> tn_balance(C, NK, NV, L, tn_help(K, V, R));
       true -> {node, C, NK, V, L, R}
    end.

tn_balance(_, K, V, {node, red, LK, LV, LL, LR}, {node, red, RK, RV, RL, RR}) ->
    {node, red, K, V, {node, black, LK, LV, LL, LR}, {node, black, RK, RV, RL, RR}};
tn_balance(C, K, V, L, {node, red, RK, RV, RL, RR}) ->
    {node, C, RK, RV, {node, red, K, V, L, RL}, RR};
tn_balance(_, K, V, {node, red, LK, LV, {node, red, LLK, LLV, LLL, LLR}, LR}, R) ->
    {node, red, LK, LV, {node, black, LLK, LLV, LLL, LLR}, {node, black, K, V, LR, R}};
tn_balance(C, K, V, L, R) ->
    {node, C, K, V, L, R}.

tn_fold(_, Acc, empty) -> Acc;
tn_fold(F, Acc, {node, _, K, V, L, R}) -> tn_fold(F, F(K, V, tn_fold(F, Acc, L)), R).

tn_get(_, empty) -> nothing;
tn_get(K, {node, _, NK, V, L, R}) ->
    if K < NK -> tn_get(K, L); NK < K -> tn_get(K, R); true -> {just, V} end.

tn_bump(W, D) ->
    case tn_get(W, D) of
        {just, C} -> tn_set(W, C + 1, D);
        nothing -> tn_set(W, 1, D)
    end.

%% Dict.update in one descent: the alter function runs at the key's node (or
%% where it would go), and the path is rebalanced on the way up; core's
%% update is a get and then a set, two descents. Only the insert-or-replace
%% half is written, which is all counting needs.
tn_bump1(W, D) ->
    case tn_up1(W, D) of
        {node, red, NK, NV, L, R} -> {node, black, NK, NV, L, R};
        X -> X
    end.

tn_up1(K, empty) -> {node, red, K, 1, empty, empty};
tn_up1(K, {node, C, NK, NV, L, R}) ->
    if K < NK -> tn_balance(C, NK, NV, tn_up1(K, L), R);
       NK < K -> tn_balance(C, NK, NV, L, tn_up1(K, R));
       true -> {node, C, NK, NV + 1, L, R}
    end.

%% The same, asking equality first: two unequal binaries are told apart by
%% their sizes or first bytes, where `<` walks to the first difference.
tn_bump2(W, D) ->
    case tn_up2(W, D) of
        {node, red, NK, NV, L, R} -> {node, black, NK, NV, L, R};
        X -> X
    end.

tn_up2(K, empty) -> {node, red, K, 1, empty, empty};
tn_up2(K, {node, C, NK, NV, L, R}) ->
    if K =:= NK -> {node, C, NK, NV + 1, L, R};
       K < NK -> tn_balance(C, NK, NV, tn_up2(K, L), R);
       true -> tn_balance(C, NK, NV, L, tn_up2(K, R))
    end.

tn_count(empty) -> 0;
tn_count({node, _, _, _, L, R}) -> tn_count(L) + 1 + tn_count(R).

%% -- gb_trees and maps ---------------------------------------------------------

gb_fill(I, N, D) when I > N -> D;
gb_fill(I, N, D) -> gb_fill(I + 1, N, gb_trees:enter(I, I rem 1000, D)).

gb_sum(T) -> gb_sum_it(gb_trees:next(gb_trees:iterator(T)), 0).
gb_sum_it(none, S) -> S;
gb_sum_it({_, V, It}, S) -> gb_sum_it(gb_trees:next(It), S + V).

gb_bump(W, D) ->
    case gb_trees:lookup(W, D) of
        {value, C} -> gb_trees:update(W, C + 1, D);
        none -> gb_trees:insert(W, 1, D)
    end.

mp_fill(I, N, D) when I > N -> D;
mp_fill(I, N, D) -> mp_fill(I + 1, N, D#{I => I rem 1000}).

mp_bump(W, D) -> maps:update_with(W, fun(C) -> C + 1 end, 1, D).
