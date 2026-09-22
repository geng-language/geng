%% m2-interop.md §EI22's timings, and since D425 (§EI23.4) the d401 column
%% for a Dict is the map the backend builds the tree from, not a tree: each root of `app/src/Bench.geng` over the
%% same term, in a fresh process, best of five rounds, in ns per call with
%% the root call alone (`handle`) taken off. `map_tree` is D420's other way,
%% a normalizer that builds the tree in Erlang (§EI22.2's first), written by
%% hand here as the least it could cost.
-module(driver).
-export([main/0]).

-define(M, app@Bench).

main() ->
    Msgs = list_to_tuple([msg(I) || I <- lists:seq(1, 1000)]),
    Ints = list_to_tuple(lists:seq(1, 1000)),
    SMap = maps:from_list([{integer_to_binary(I * 7919 rem 100003), I} || I <- lists:seq(1, 1000)]),
    IMap = maps:from_list([{I * 7919 rem 100003, I} || I <- lists:seq(1, 1000)]),
    %% Since D425 a root's Dict goes out as the map it came from (§EI23.4).
    SMap = (?M:protoDictString())(SMap),
    SMap = (?M:leanDictString())(SMap),
    STree = map_tree(SMap),
    Base = time(fun ?M:handle/1, 7, 200000),
    io:format("root call alone: ~.1f ns~n", [Base]),
    Rows = [
        {"Int", 7, 200000, 0},
        {"MaybeInt", {just, 7}, 200000, 0},
        {"State", #{count => 3, log => {<<"a">>, <<"b">>}}, 200000, 0},
        {"Msg", {named, #{label => <<"x">>, by => 2}}, 200000, 0},
        {"ArrayInt", Ints, 2000, 1000},
        {"ArrayMsg", Msgs, 2000, 1000},
        {"DictString", SMap, 200, 1000},
        {"DictInt", IMap, 200, 1000}
    ],
    io:format("~-11s ~10s ~10s ~10s ~7s ~7s~n", ["type", "d401 ns", "proto ns", "lean ns", "proto/", "lean/"]),
    [row(Row, Base) || Row <- Rows],
    true = erlang:is_map(?M:fillDict(1000)),
    Fill = time(fun ?M:fillDict/1, 1000, 200) - Base,
    io:format("~-11s ~10.1f   (1,000 Dict.set into an empty Dict Int Int, no check)~n", ["fillDict", Fill]),
    TM = time(fun tree_map/1, STree, 200),
    io:format("~-11s ~10.1f   (Dict String Int -> map, in Erlang: D420 going out)~n", ["tree_map", TM]),
    Shape = #{kind => {square, #{side => 2.0, label => <<"s">>}}, tags => {<<"a">>, <<"b">>}},
    VS = time(?M:viaShape(), Shape, 200000) - Base,
    DS = time(?M:d401Shape(), Shape, 200000) - Base,
    io:format("~-11s ~10.1f ~10.1f   (d401, then the Viaext instance whose method is a D401 row)~n", ["Shape", DS, VS]),
    Bad = #{kind => {square, #{side => 2, label => <<"s">>}}, tags => {}},
    io:format("viaShape, a bad side: ~0kp~n", [catching(fun() -> (?M:viaShape())(Bad) end)]),
    io:format("callMaybe {just, 5}: ~0kp~n", [catching(fun() -> geng_rt:run((?M:callMaybe())({just, 5})) end)]),
    io:format("callMaybe {just, <<\"5\">>}: ~0kp~n", [catching(fun() -> geng_rt:run((?M:callMaybe())({just, <<"5">>})) end)]),
    MT = time(fun map_tree/1, SMap, 200),
    io:format("~-11s ~10.1f   (map -> checked, sorted, balanced tree, in Erlang)~n", ["map_tree", MT]),
    ok.

row({Name, Term, N, _Size}, Base) ->
    {D401Term, ProtoTerm} = case Term of
        _ -> {Term, Term}
    end,
    D = time(?M:(list_to_atom("d401" ++ Name))(), D401Term, N) - Base,
    P = time(?M:(list_to_atom("proto" ++ Name))(), ProtoTerm, N) - Base,
    L = time(?M:(list_to_atom("lean" ++ Name))(), ProtoTerm, N) - Base,
    io:format("~-11s ~10.1f ~10.1f ~10.1f ~7.1f ~7.1f~n", [Name, D, P, L, P / D, L / D]).

msg(I) ->
    case I rem 3 of
        0 -> {add, I};
        1 -> reset;
        2 -> {named, #{label => <<"x">>, by => I}}
    end.

time(F, Arg, N) ->
    Self = self(),
    Best = lists:min([begin
        {Pid, Ref} = spawn_monitor(fun() ->
            {T, _} = timer:tc(fun() -> loop(F, Arg, N) end, nanosecond),
            Self ! {done, self(), T}
        end),
        receive
            {done, Pid, T} -> T;
            {'DOWN', Ref, process, Pid, Why} -> io:format("~p~n", [Why]), erlang:halt(1)
        end
    end || _ <- lists:seq(1, 5)]),
    Best / N.

loop(_, _, 0) -> ok;
loop(F, Arg, N) -> _ = F(Arg), loop(F, Arg, N - 1).

%% A map to a Dict String Int, checked, sorted in Erlang's term order (which
%% is Geng's for a binary key), and built as a balanced tree whose nodes are
%% all black but the last level's, which is red when the level is not full.
map_tree(M) ->
    W = <<"map_tree">>,
    L = lists:sort([{geng_in:string(W, K), geng_in:int(W, V)} || {K, V} <- maps:to_list(M)]),
    T = list_to_tuple(L),
    build(T, 1, tuple_size(T), depth(tuple_size(T)), 1).

depth(N) -> depth(N, 0).
depth(0, D) -> D;
depth(N, D) -> depth(N bsr 1, D + 1).

build(_, Lo, Hi, _, _) when Lo > Hi -> rBEmpty_gren_builtin;
build(T, Lo, Hi, Depth, Level) ->
    Mid = (Lo + Hi) div 2,
    {K, V} = element(Mid, T),
    Color = case Level =:= Depth of true -> red; false -> black end,
    {rBNode_gren_builtin, #{color => Color, key => K, value => V,
        left => build(T, Lo, Mid - 1, Depth, Level + 1),
        right => build(T, Mid + 1, Hi, Depth, Level + 1)}}.

catching(F) -> try {ok, F()} catch error:E -> {error, E} end.

tree_map(T) -> tree_map(T, #{}).
tree_map(rBEmpty_gren_builtin, M) -> M;
tree_map({rBNode_gren_builtin, #{key := K, value := V, left := L, right := R}}, M) ->
    tree_map(R, tree_map(L, M#{K => V})).

same_dict(A, B) -> entries(A, []) =:= entries(B, []).
entries(rBEmpty_gren_builtin, Acc) -> Acc;
entries({rBNode_gren_builtin, #{key := K, value := V, left := L, right := R}}, Acc) ->
    entries(L, [{K, V} | entries(R, Acc)]).
