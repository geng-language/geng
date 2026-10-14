%% m3-pushlast.md §PL20 · v32 (vec.erl) with a start offset, so an array
%% grows and shrinks at both ends.
%%
%% Indices into the tree are absolute: the live elements are [Start, End).
%% `popFirst` and `dropFirst` move Start; `pushFirst` writes slot Start - 1,
%% and when Start is 0 the tree gains a root with the old one as its last
%% child, the 31 before it empty (`{}`), so there is room again at the front.
%% The tail holds slots [TailOff, End), TailOff the last multiple of 32 below
%% End, so up to 31 dead slots below Start may sit in it. A view that keeps
%% under a quarter of its slots live is copied (D705's rule), which bounds what
%% a dropped front keeps alive and keeps a popFirst walk linear.
%%
%%   erlc dq.erl && erl -noshell -run dq main 1024000
-module(dq).
-export([main/1, check/0]).
-compile({no_auto_import, [size/1]}).
-export([new/0, size/1, get/2, push/2, push_first/2, pop/1, pop_first/1,
         set/3, foldl/3, to_list/1, from_list/1]).

-define(W, 32).

%% [Cnt | {Start, Shift, Root, Tail}]
new() -> [0 | {0, 5, {}, {}}].

size([Cnt | _]) -> Cnt.

tailoff(End) -> ((End - 1) bsr 5) bsl 5.

from_list(L) -> lists:foldl(fun(X, A) -> push(A, X) end, new(), L).

get([Cnt | {Start, Shift, Root, Tail}], I) ->
    J = Start + I,
    Off = tailoff(Start + Cnt),
    case J >= Off of
        true -> element(J - Off + 1, Tail);
        false -> lookup(Root, Shift, J)
    end.

lookup(Node, 0, I) -> element((I band 31) + 1, Node);
lookup(Node, Level, I) -> lookup(element(((I bsr Level) band 31) + 1, Node), Level - 5, I).

push([0 | _], X) -> [1 | {0, 5, {}, {X}}];
push([Cnt | {Start, Shift, Root, Tail}], X) ->
    End = Start + Cnt,
    case End - tailoff(End) < ?W of
        true ->
            [Cnt + 1 | {Start, Shift, Root, erlang:append_element(Tail, X)}];
        false ->
            case (End bsr 5) > (1 bsl Shift) of
                true ->
                    [Cnt + 1 | {Start, Shift + 5, {Root, new_path(Shift, Tail)}, {X}}];
                false ->
                    [Cnt + 1 | {Start, Shift, push_tail(End, Shift, Root, Tail), {X}}]
            end
    end.

new_path(0, Node) -> Node;
new_path(Level, Node) -> {new_path(Level - 5, Node)}.

push_tail(End, Level, Parent, TailNode) ->
    Sub = ((End - 1) bsr Level) band 31,
    Insert =
        case Level of
            5 -> TailNode;
            _ when Sub < tuple_size(Parent) ->
                push_tail(End, Level - 5, element(Sub + 1, Parent), TailNode);
            _ -> new_path(Level - 5, TailNode)
        end,
    put_child(Parent, Sub, Insert).

%% A child at Sub, appended when Sub is one past the end, padded with empty
%% subtrees when it is further.
put_child(Node, Sub, X) when Sub < tuple_size(Node) -> setelement(Sub + 1, Node, X);
put_child(Node, Sub, X) when Sub =:= tuple_size(Node) -> erlang:append_element(Node, X);
put_child(Node, Sub, X) -> put_child(erlang:append_element(Node, {}), Sub, X).

push_first([0 | _], X) -> [1 | {0, 5, {}, {X}}];
push_first([Cnt | {0, Shift, Root, Tail}], X) ->
    %% No room at the front: a new root, the old one its last child.
    Delta = 31 bsl (Shift + 5),
    Root1 = erlang:append_element(erlang:make_tuple(31, {}), Root),
    push_first([Cnt | {Delta, Shift + 5, Root1, Tail}], X);
push_first([Cnt | {Start, Shift, Root, Tail}], X) ->
    J = Start - 1,
    Off = tailoff(Start + Cnt),
    case J >= Off of
        true -> [Cnt + 1 | {J, Shift, Root, setelement(J - Off + 1, Tail, X)}];
        false -> [Cnt + 1 | {J, Shift, assoc(Root, Shift, J, X), Tail}]
    end.

set([Cnt | {Start, Shift, Root, Tail}], I, X) ->
    J = Start + I,
    Off = tailoff(Start + Cnt),
    case J >= Off of
        true -> [Cnt | {Start, Shift, Root, setelement(J - Off + 1, Tail, X)}];
        false -> [Cnt | {Start, Shift, assoc(Root, Shift, J, X), Tail}]
    end.

%% A write at I, making the path where the front is still empty.
assoc(Node, 0, I, X) ->
    Leaf = case tuple_size(Node) of 0 -> erlang:make_tuple(?W, undefined); _ -> Node end,
    setelement((I band 31) + 1, Leaf, X);
assoc(Node, Level, I, X) ->
    S = (I bsr Level) band 31,
    Child = case S < tuple_size(Node) of true -> element(S + 1, Node); false -> {} end,
    put_child(Node, S, assoc(Child, Level - 5, I, X)).

leaf_for(Node, 0, _I) -> Node;
leaf_for(Node, Level, I) -> leaf_for(element(((I bsr Level) band 31) + 1, Node), Level - 5, I).

pop([1 | _]) -> new();
pop([Cnt | {Start, Shift, Root, Tail}]) ->
    End = Start + Cnt,
    case End - tailoff(End) > 1 of
        true ->
            [Cnt - 1 | {Start, Shift, Root, erlang:delete_element(tuple_size(Tail), Tail)}];
        false ->
            NewTail = leaf_for(Root, Shift, End - 2),
            Root1 = case pop_tail(End, Shift, Root) of nil -> {}; R -> R end,
            [Cnt - 1 | {Start, Shift, Root1, NewTail}]
    end.

pop_tail(End, Level, Node) ->
    Sub = ((End - 2) bsr Level) band 31,
    if
        Level > 5 ->
            case pop_tail(End, Level - 5, element(Sub + 1, Node)) of
                nil when Sub =:= 0 -> nil;
                nil -> erlang:delete_element(Sub + 1, Node);
                Child -> setelement(Sub + 1, Node, Child)
            end;
        Sub =:= 0 -> nil;
        true -> erlang:delete_element(Sub + 1, Node)
    end.

pop_first([1 | _]) -> new();
pop_first([Cnt | {Start, Shift, Root, Tail}]) when Cnt - 1 >= 64, (Cnt - 1) * 4 < Start + Cnt ->
    %% Under a quarter of the slots live: copy, as D705 does natively.
    from_list(tl(to_list([Cnt | {Start, Shift, Root, Tail}])));
pop_first([Cnt | {Start, Shift, Root, Tail}]) -> [Cnt - 1 | {Start + 1, Shift, Root, Tail}].

foldl(_F, Acc, [0 | _]) -> Acc;
foldl(F, Acc, [Cnt | {Start, Shift, Root, Tail}]) ->
    End = Start + Cnt,
    Off = tailoff(End),
    Acc1 = case Start < Off of
               true -> fold_node(F, Acc, Root, Shift, 0, Start, Off);
               false -> Acc
           end,
    fold_tuple(F, Acc1, Tail, max(Start, Off) - Off + 1, End - Off).

%% Elements of the subtree at Base whose index is in [Lo, Hi).
fold_node(F, Acc, Leaf, 0, Base, Lo, Hi) ->
    fold_tuple(F, Acc, Leaf, max(Lo - Base, 0) + 1, min(Hi - Base, ?W));
fold_node(F, Acc, Node, Level, Base, Lo, Hi) ->
    Span = 1 bsl Level,
    First = max((Lo - Base) bsr Level, 0),
    fold_children(F, Acc, Node, Level, Base, Lo, Hi, First, Span).

fold_children(F, Acc, Node, Level, Base, Lo, Hi, I, Span) when I < tuple_size(Node), Base + I * Span < Hi ->
    Acc1 = fold_node(F, Acc, element(I + 1, Node), Level - 5, Base + I * Span, Lo, Hi),
    fold_children(F, Acc1, Node, Level, Base, Lo, Hi, I + 1, Span);
fold_children(_, Acc, _, _, _, _, _, _, _) -> Acc.

fold_tuple(F, Acc, T, I, Last) when I =< Last -> fold_tuple(F, F(element(I, T), Acc), T, I + 1, Last);
fold_tuple(_, Acc, _, _, _) -> Acc.

to_list(V) -> lists:reverse(foldl(fun(X, L) -> [X | L] end, [], V)).

%% -- correctness: random operations against a list ---------------------------

check() ->
    rand:seed(exsss, {4, 5, 6}),
    [run_model(Steps) || Steps <- [10, 100, 1000, 5000, 40000, 40000, 40000]],
    ok.

run_model(Steps) -> run_model(Steps, new(), [], 0).

run_model(0, V, L, _) -> L = to_list(V), ok;
run_model(K, V, L, N) ->
    N = size(V),
    {V1, L1} =
        case rand:uniform(12) of
            R when R =< 4 -> X = rand:uniform(1 bsl 20), {push(V, X), L ++ [X]};
            R when R =< 7 -> X = rand:uniform(1 bsl 20), {push_first(V, X), [X | L]};
            8 when N > 0 -> {pop(V), lists:droplast(L)};
            9 when N > 0 -> {pop_first(V), tl(L)};
            10 when N > 0 ->
                I = rand:uniform(N) - 1, X = rand:uniform(1 bsl 20),
                {set(V, I, X), lists:sublist(L, I) ++ [X | lists:nthtail(I + 1, L)]};
            _ when N > 0 ->
                I = rand:uniform(N) - 1,
                true = get(V, I) =:= lists:nth(I + 1, L),
                {V, L};
            _ -> {V, L}
        end,
    case K rem 997 of 0 -> L1 = to_list(V1); _ -> ok end,
    run_model(K - 1, V1, L1, length(L1)).

%% -- the measurements ----------------------------------------------------------

t(Reps, F) ->
    lists:min([begin erlang:garbage_collect(), {T, _} = timer:tc(F), T / 1.0e6 end || _ <- lists:seq(1, Reps)]).

loop(I, N, Acc, _) when I >= N -> Acc;
loop(I, N, Acc, F) -> loop(I + 1, N, F(I, Acc), F).

walk(V, S) -> case size(V) of 0 -> S; _ -> walk(pop_first(V), S + get(V, 0)) end.

main([NS]) ->
    N = list_to_integer(NS),
    ok = check(),
    Reps = 5,
    Seq = lists:seq(0, N - 1),
    V = from_list(Seq),
    rand:seed(exsss, {7, 8, 9}),
    Rnd = list_to_tuple([rand:uniform(N) - 1 || _ <- Seq]),
    Rows = [
      {push, t(Reps, fun() -> loop(0, N, new(), fun(I, A) -> push(A, I) end) end)},
      {push_first, t(Reps, fun() -> loop(0, N, new(), fun(I, A) -> push_first(A, I) end) end)},
      {walk_pop_first, t(Reps, fun() -> walk(V, 0) end)},
      {seq_get, t(Reps, fun() -> loop(0, N, 0, fun(I, S) -> S + get(V, I) end) end)},
      {rnd_get, t(Reps, fun() -> loop(0, N, 0, fun(I, S) -> S + get(V, element(I + 1, Rnd)) end) end)},
      {fold, t(Reps, fun() -> foldl(fun(X, S) -> S + X end, 0, V) end)},
      {words_pushed, erts_debug:flat_size(V) / max(N, 1)},
      {words_front, erts_debug:flat_size(loop(0, N, new(), fun(I, A) -> push_first(A, I) end)) / max(N, 1)}
    ],
    io:format("n ~p~n", [N]),
    [io:format("~-16s ~p~n", [K, R]) || {K, R} <- Rows],
    ok.
