%% m3-pushlast.md §PL20 · A growable Array on the BEAM: the candidate forms.
%%
%% Today a Geng `Array` is a flat tuple: `element/2` is O(1), every push,
%% slice and set copies the whole tuple. The candidates for an array that has
%% been grown, beside it:
%%
%%   ea   stdlib's `array`, a 10-way tree; what `tr_` already is (geng_prim).
%%   v32  a 32-way persistent vector with a tail, as Clojure's vector and
%%        Elm's Array are: the last up-to-32 elements in a tuple of their own,
%%        the rest in a tree of 32-wide tuples, sized to what they hold.
%%
%% A grown form must not be a tuple, since any tuple is an `Array`, so v32 is
%% the improper list `[Cnt | {Shift, Root, Tail}]`, told apart by `is_list`.
%%
%%   erlc vec.erl && erl -noshell -run vec main 1024000
-module(vec).
-export([main/1, check/0]).
-export([v_new/0, v_push/2, v_get/2, v_set/3, v_pop/1, v_size/1, v_foldl/3,
         v_to_tuple/1, v_from_tuple/1]).

-define(W, 32).

%% -- v32 ---------------------------------------------------------------------

v_new() -> [0 | {5, {}, {}}].

v_size([Cnt | _]) -> Cnt.

tailoff(Cnt) when Cnt < ?W -> 0;
tailoff(Cnt) -> ((Cnt - 1) bsr 5) bsl 5.

v_push([Cnt | {Shift, Root, Tail}], X) ->
    case Cnt - tailoff(Cnt) < ?W of
        true ->
            [Cnt + 1 | {Shift, Root, erlang:append_element(Tail, X)}];
        false ->
            case (Cnt bsr 5) > (1 bsl Shift) of
                true ->
                    [Cnt + 1 | {Shift + 5, {Root, new_path(Shift, Tail)}, {X}}];
                false ->
                    [Cnt + 1 | {Shift, push_tail(Cnt, Shift, Root, Tail), {X}}]
            end
    end.

new_path(0, Node) -> Node;
new_path(Level, Node) -> {new_path(Level - 5, Node)}.

push_tail(Cnt, Level, Parent, TailNode) ->
    Sub = ((Cnt - 1) bsr Level) band 31,
    Insert =
        case Level of
            5 -> TailNode;
            _ when Sub < tuple_size(Parent) ->
                push_tail(Cnt, Level - 5, element(Sub + 1, Parent), TailNode);
            _ -> new_path(Level - 5, TailNode)
        end,
    case Sub < tuple_size(Parent) of
        true -> setelement(Sub + 1, Parent, Insert);
        false -> erlang:append_element(Parent, Insert)
    end.

v_get([Cnt | {Shift, Root, Tail}], I) ->
    Off = tailoff(Cnt),
    case I >= Off of
        true -> element(I - Off + 1, Tail);
        false -> lookup(Root, Shift, I)
    end.

lookup(Node, 0, I) -> element((I band 31) + 1, Node);
lookup(Node, Level, I) -> lookup(element(((I bsr Level) band 31) + 1, Node), Level - 5, I).

v_set([Cnt | {Shift, Root, Tail}], I, X) ->
    Off = tailoff(Cnt),
    case I >= Off of
        true -> [Cnt | {Shift, Root, setelement(I - Off + 1, Tail, X)}];
        false -> [Cnt | {Shift, assoc(Root, Shift, I, X), Tail}]
    end.

assoc(Node, 0, I, X) -> setelement((I band 31) + 1, Node, X);
assoc(Node, Level, I, X) ->
    S = ((I bsr Level) band 31) + 1,
    setelement(S, Node, assoc(element(S, Node), Level - 5, I, X)).

%% The leaf holding index I, for a pop that empties the tail.
leaf_for(Node, 0, _I) -> Node;
leaf_for(Node, Level, I) -> leaf_for(element(((I bsr Level) band 31) + 1, Node), Level - 5, I).

v_pop([1 | _]) -> v_new();
v_pop([Cnt | {Shift, Root, Tail}]) ->
    case Cnt - tailoff(Cnt) > 1 of
        true ->
            [Cnt - 1 | {Shift, Root, erlang:delete_element(tuple_size(Tail), Tail)}];
        false ->
            NewTail = leaf_for(Root, Shift, Cnt - 2),
            Root1 = case pop_tail(Cnt, Shift, Root) of nil -> {}; R -> R end,
            case Shift > 5 andalso tuple_size(Root1) =:= 1 of
                true -> [Cnt - 1 | {Shift - 5, element(1, Root1), NewTail}];
                false -> [Cnt - 1 | {Shift, Root1, NewTail}]
            end
    end.

pop_tail(Cnt, Level, Node) ->
    Sub = ((Cnt - 2) bsr Level) band 31,
    if
        Level > 5 ->
            case pop_tail(Cnt, Level - 5, element(Sub + 1, Node)) of
                nil when Sub =:= 0 -> nil;
                nil -> erlang:delete_element(Sub + 1, Node);
                Child -> setelement(Sub + 1, Node, Child)
            end;
        Sub =:= 0 -> nil;
        true -> erlang:delete_element(Sub + 1, Node)
    end.

v_foldl(F, Acc, [_Cnt | {Shift, Root, Tail}]) ->
    fold_tuple(F, fold_node(F, Acc, Root, Shift), Tail, 1).

fold_node(F, Acc, Leaf, 0) -> fold_tuple(F, Acc, Leaf, 1);
fold_node(F, Acc, Node, Level) -> fold_children(F, Acc, Node, Level, 1).

fold_children(F, Acc, Node, Level, I) when I =< tuple_size(Node) ->
    fold_children(F, fold_node(F, Acc, element(I, Node), Level - 5), Node, Level, I + 1);
fold_children(_, Acc, _, _, _) -> Acc.

fold_tuple(F, Acc, T, I) when I =< tuple_size(T) -> fold_tuple(F, F(element(I, T), Acc), T, I + 1);
fold_tuple(_, Acc, _, _) -> Acc.

v_to_tuple(V) -> list_to_tuple(lists:reverse(v_foldl(fun(X, L) -> [X | L] end, [], V))).

%% A tuple made a v32 in one pass: its 32-element chunks are the leaves,
%% the last chunk (1 to 32 elements) the tail.
v_from_tuple(T) ->
    N = tuple_size(T),
    case N of
        0 -> v_new();
        _ ->
            Off = tailoff(N),
            Tail = list_to_tuple(slice(T, Off + 1, N)),
            Leaves = [list_to_tuple(slice(T, S, S + 31)) || S <- lists:seq(1, Off, 32)],
            {Shift, Root} = build(Leaves, 5),
            [N | {Shift, Root, Tail}]
    end.

slice(T, From, To) -> [element(I, T) || I <- lists:seq(From, To)].

build([], Shift) -> {Shift, {}};
build(Nodes, Shift) when length(Nodes) =< ?W -> {Shift, list_to_tuple(Nodes)};
build(Nodes, Shift) -> build(chunk(Nodes), Shift + 5).

chunk([]) -> [];
chunk(L) when length(L) =< ?W -> [list_to_tuple(L)];
chunk(L) -> {H, T} = lists:split(?W, L), [list_to_tuple(H) | chunk(T)].

%% -- correctness, against a list ----------------------------------------------

check() ->
    rand:seed(exsss, {1, 2, 3}),
    lists:foreach(fun(N) -> check_n(N) end, [0, 1, 31, 32, 33, 1023, 1024, 1025, 1056, 32768, 32800, 40000]),
    ok.

check_n(N) ->
    L = lists:seq(1, N),
    V = lists:foldl(fun(X, A) -> v_push(A, X) end, v_new(), L),
    N = v_size(V),
    L = tuple_to_list(v_to_tuple(V)),
    L = [v_get(V, I) || I <- lists:seq(0, N - 1)],
    V2 = v_from_tuple(list_to_tuple(L)),
    L = tuple_to_list(v_to_tuple(V2)),
    L = [v_get(V2, I) || I <- lists:seq(0, N - 1)],
    %% pop all the way down, checking the last element each time
    pop_down(V, N),
    pop_down(V2, N),
    %% sets
    case N of
        0 -> ok;
        _ ->
            Is = [rand:uniform(N) - 1 || _ <- lists:seq(1, 200)],
            {VS, LS} = lists:foldl(fun(I, {VA, LA}) -> {v_set(VA, I, -I), setnth(I + 1, LA, -I)} end, {V, L}, Is),
            LS = tuple_to_list(v_to_tuple(VS))
    end,
    %% push after pops, across leaf boundaries
    lists:foreach(fun(K) when K =< N ->
                          P = popn(V, K),
                          P2 = lists:foldl(fun(X, A) -> v_push(A, X) end, P, [a, b, c]),
                          Exp = lists:sublist(L, N - K) ++ [a, b, c],
                          Exp = tuple_to_list(v_to_tuple(P2)),
                          Exp = [v_get(P2, I) || I <- lists:seq(0, length(Exp) - 1)];
                     (_) -> ok
                  end, [1, 2, 31, 32, 33, 1024]),
    ok.

popn(V, 0) -> V;
popn(V, K) -> popn(v_pop(V), K - 1).

pop_down(_, 0) -> ok;
pop_down(V, N) ->
    N = v_get(V, N - 1),
    pop_down(v_pop(V), N - 1).

setnth(1, [_ | T], X) -> [X | T];
setnth(I, [H | T], X) -> [H | setnth(I - 1, T, X)].

%% -- the measurements ----------------------------------------------------------

%% Best of `Reps` runs, in seconds.
t(Reps, F) ->
    lists:min([begin erlang:garbage_collect(), {T, _} = timer:tc(F), T / 1.0e6 end || _ <- lists:seq(1, Reps)]).

loop(I, N, Acc, _) when I >= N -> Acc;
loop(I, N, Acc, F) -> loop(I + 1, N, F(I, Acc), F).

%% Reads as Geng code makes them: through a function that, in the mixed form,
%% first asks which form it has.
get_mixed(A, I) when is_tuple(A) -> element(I + 1, A);
get_mixed(V, I) -> v_get(V, I).

get_plain(A, I) -> element(I + 1, A).

size_mixed(A) when is_tuple(A) -> tuple_size(A);
size_mixed(V) -> v_size(V).

main([NS]) ->
    N = list_to_integer(NS),
    ok = check(),
    Reps = 5,
    Seq = lists:seq(0, N - 1),
    Tup = list_to_tuple(Seq),
    V = v_from_tuple(Tup),
    EA = array:from_list(Seq),
    rand:seed(exsss, {7, 8, 9}),
    Rnd = list_to_tuple([rand:uniform(N) - 1 || _ <- Seq]),
    Rows = [
      %% growing one element at a time
      {push_tuple, if N =< 64000 -> t(1, fun() -> loop(0, N, {}, fun(I, A) -> erlang:append_element(A, I) end) end); true -> skipped end},
      {push_ea, t(Reps, fun() -> loop(0, N, array:new(), fun(I, A) -> array:set(I, I, A) end) end)},
      {push_v32, t(Reps, fun() -> loop(0, N, v_new(), fun(I, A) -> v_push(A, I) end) end)},
      {push_v32_then_tuple, t(Reps, fun() -> v_to_tuple(loop(0, N, v_new(), fun(I, A) -> v_push(A, I) end)) end)},
      %% two pushes onto one version each step, one kept
      {fork_v32, t(Reps, fun() -> loop(0, N, v_new(), fun(I, A) -> _ = v_push(A, -I), v_push(A, I) end) end)},
      %% pop the last element and push it back changed (comment glue), every other step
      {glue_v32, t(Reps, fun() -> loop(0, N, v_push(v_new(), 0), fun(I, A) -> case I band 1 of 0 -> v_push(A, I); 1 -> v_push(v_pop(A), I) end end) end)},
      %% reads: every index in order, and n random ones
      {seq_get_tuple_plain, t(Reps, fun() -> loop(0, N, 0, fun(I, S) -> S + get_plain(Tup, I) end) end)},
      {seq_get_tuple_mixed, t(Reps, fun() -> loop(0, N, 0, fun(I, S) -> S + get_mixed(Tup, I) end) end)},
      {seq_get_v32, t(Reps, fun() -> loop(0, N, 0, fun(I, S) -> S + get_mixed(V, I) end) end)},
      {seq_get_ea, t(Reps, fun() -> loop(0, N, 0, fun(I, S) -> S + array:get(I, EA) end) end)},
      {rnd_get_tuple_plain, t(Reps, fun() -> loop(0, N, 0, fun(I, S) -> S + get_plain(Tup, element(I + 1, Rnd)) end) end)},
      {rnd_get_tuple_mixed, t(Reps, fun() -> loop(0, N, 0, fun(I, S) -> S + get_mixed(Tup, element(I + 1, Rnd)) end) end)},
      {rnd_get_v32, t(Reps, fun() -> loop(0, N, 0, fun(I, S) -> S + get_mixed(V, element(I + 1, Rnd)) end) end)},
      {rnd_get_ea, t(Reps, fun() -> loop(0, N, 0, fun(I, S) -> S + array:get(element(I + 1, Rnd), EA) end) end)},
      %% length, asked n times
      {len_tuple_mixed, t(Reps, fun() -> loop(0, N, 0, fun(_, S) -> S + size_mixed(Tup) end) end)},
      {len_v32, t(Reps, fun() -> loop(0, N, 0, fun(_, S) -> S + size_mixed(V) end) end)},
      %% a fold over the whole array
      {fold_tuple, t(Reps, fun() -> fold_tuple(fun(X, S) -> S + X end, 0, Tup, 1) end)},
      {fold_v32, t(Reps, fun() -> v_foldl(fun(X, S) -> S + X end, 0, V) end)},
      {fold_ea, t(Reps, fun() -> array:foldl(fun(_, X, S) -> S + X end, 0, EA) end)},
      %% n sets at random indices
      {set_tuple, if N =< 64000 -> t(1, fun() -> loop(0, N, Tup, fun(I, A) -> setelement(element(I + 1, Rnd) + 1, A, I) end) end); true -> skipped end},
      {set_v32, t(Reps, fun() -> loop(0, N, V, fun(I, A) -> v_set(A, element(I + 1, Rnd), I) end) end)},
      %% conversions, once
      {from_tuple_v32, t(Reps, fun() -> v_from_tuple(Tup) end)},
      {to_tuple_v32, t(Reps, fun() -> v_to_tuple(V) end)},
      %% words per element
      {words_tuple, erts_debug:flat_size(Tup) / max(N, 1)},
      {words_v32_built, erts_debug:flat_size(V) / max(N, 1)},
      {words_v32_pushed, erts_debug:flat_size(loop(0, N, v_new(), fun(I, A) -> v_push(A, I) end)) / max(N, 1)},
      {words_ea, erts_debug:flat_size(EA) / max(N, 1)}
    ],
    io:format("n ~p~n", [N]),
    [io:format("~-22s ~p~n", [K, R]) || {K, R} <- Rows],
    ok.
