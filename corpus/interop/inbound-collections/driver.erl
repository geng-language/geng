-module(driver).
-export([main/0]).

%% Hands each root its terms, and prints what came back or how the call
%% ended. A Dict that came in is printed as the map it goes back out as.
main() ->
    C = 'app@Collections',
    Counts = #{<<"b">> => 2, <<"a">> => 1, <<"c">> => 3},
    [show(Name, Call) || {Name, Call} <- [
        {"counts", fun() -> (C:counts())(Counts) end},
        {"counts, keys in Dict's order", fun() -> C:ordered(Counts) end},
        {"counts, a list", fun() -> (C:counts())([{<<"a">>, 1}]) end},
        {"counts, a value not an Int", fun() -> (C:counts())(#{<<"a">> => <<"1">>}) end},
        {"counts, a key not a String", fun() -> (C:counts())(#{a => 1}) end},
        {"members, sets' version 2", fun() -> (C:members())(sets:from_list([3, 1, 2], [{version, 2}])) end},
        {"members, a map to true", fun() -> (C:members())(#{1 => true}) end},
        {"members, a member not an Int", fun() -> (C:members())(#{1.5 => []}) end},
        {"tally", fun() -> (C:tally())(#{name => <<"t">>, counts => Counts, tags => #{<<"x">> => []}}) end},
        {"tally, tags a list", fun() -> (C:tally())(#{name => <<"t">>, counts => Counts, tags => [<<"x">>]}) end},
        {"holder holding", fun() -> (C:holder())({holding, #{2 => <<"two">>, 1 => <<"one">>}}) end},
        {"holder empty", fun() -> (C:holder())(empty) end},
        {"holder holding a value not a String", fun() -> (C:holder())({holding, #{1 => one}}) end},
        {"byMaybeKey, Geng's order", fun() -> C:byMaybeKey(#{{just, 1} => <<"one">>, nothing => <<"none">>}) end},
        {"handedOut 3", fun() -> C:handedOut(3) end},
        {"tallyOut", fun() -> C:tallyOut(<<"t">>) end},
        {"tallyOut's tags are a set", fun() -> sets:to_list(maps:get(tags, C:tallyOut(<<"t">>))) end},
        {"reply 3", fun() -> geng_rt:run(C:reply(3)) end},
        {"replyCounts", fun() -> geng_rt:run((C:replyCounts())(Counts)) end},
        {"replyCounts, not a map", fun() -> geng_rt:run((C:replyCounts())(counts)) end},
        %% D425: the comparison the backend generated from the key's type
        %% against Geng's own Ord, over keys Erlang's term order would put
        %% another way round.
        {"order Int", fun() -> C:orderInt(counted([5, -3, 0, 1 bsl 40, 7])) end},
        {"order String", fun() -> C:orderString(counted([<<"b">>, <<"A">>, <<"ábc"/utf8>>, <<>>, <<"aa">>])) end},
        {"order Char", fun() -> C:orderChar(counted([$z, $A, 16#1F600, $0])) end},
        {"order Bool", fun() -> C:orderBool(counted([true, false])) end},
        {"order Float", fun() -> C:orderFloat(counted([1.5, -2.0, nan, infinity, neg_infinity, 0.0])) end},
        {"order Maybe Int", fun() -> C:orderMaybe(counted([nothing, {just, 3}, {just, -1}])) end},
        {"order Array Int", fun() -> C:orderArray(counted([{1, 2}, {}, {1}, {2}, {1, 2, 3}])) end},
        {"order record", fun() -> C:orderRecord(counted([#{a => 2, b => <<"x">>}, #{a => 1, b => <<"z">>}, #{a => 1, b => <<"a">>}])) end},
        {"order custom", fun() -> C:orderCustom(counted([spades, {hearts, 2}, clubs, {diamonds, true}, {hearts, 1}, {diamonds, false}])) end},
        {"order nested", fun() -> C:orderNested(counted([nothing, {just, {$b}}, {just, {}}, {just, {$a, $b}}])) end},
        {"passedToErlang 4", fun() -> C:passedToErlang(4) end},
        {"throughCallback 5", fun() -> C:throughCallback(5) end},
        {"lostOnRemove, sizes 1 to 60", fun() -> lists:sum([C:lostOnRemove(maps:from_list([{K, K * 10} || K <- lists:seq(1, N)])) || N <- lists:seq(1, 60)]) end}
    ]],
    erlang:halt(0).

%% Keys as a map to an Int each, in whatever order the map holds them.
counted(Keys) ->
    maps:from_list([{K, I} || {K, I} <- lists:zip(Keys, lists:seq(1, length(Keys)))]).

show(Name, Call) ->
    try Call() of
        V -> io:format("~s = ~0tkp~n", [Name, out(V)])
    catch
        error:{geng_boundary, Where, Given, Says} ->
            io:format("~s = a boundary crash at ~s: ~0tkp is not ~s~n", [Name, Where, Given, Says]);
        Class:Reason ->
            io:format("~s = ~p ~0P~n", [Name, Class, Reason, 6])
    end.

%% Every Dict and Set a root answers is a map by the time Erlang sees it
%% (D420), so there is nothing here to unwrap.
out(V) -> V.
