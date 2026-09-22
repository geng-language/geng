-module(driver).
-export([main/0]).

%% Hands each root a good term and a bad one, and prints what came back or
%% how the call ended.
main() ->
    C = 'app@Checked',
    Point = #{x => 1, y => 2},
    Tree = {node, #{left => leaf, value => 1, right => {node, #{left => leaf, value => 2, right => leaf}}}},
    [show(Name, Call) || {Name, Call} <- [
        {"int 7", fun() -> (C:int())(7) end},
        {"int 2^40", fun() -> (C:int())(1 bsl 40) end},
        {"int <<\"7\">>", fun() -> (C:int())(<<"7">>) end},
        {"float 1.5", fun() -> (C:float())(1.5) end},
        {"float 1", fun() -> (C:float())(1) end},
        {"bool true", fun() -> (C:bool())(true) end},
        {"bool yes", fun() -> (C:bool())(yes) end},
        {"char $a", fun() -> (C:char())($a) end},
        {"char a surrogate", fun() -> (C:char())(16#D800) end},
        {"string", fun() -> (C:string())(<<"héllo"/utf8>>) end},
        {"string latin-1", fun() -> (C:string())(<<255, 254>>) end},
        {"unit anything", fun() -> (C:unit())(anything) end},
        {"point", fun() -> (C:point())(Point) end},
        {"point with an extra field", fun() -> (C:point())(Point#{z => 3}) end},
        {"point missing y", fun() -> (C:point())(#{x => 1}) end},
        {"point y a float", fun() -> (C:point())(#{x => 1, y => 2.0}) end},
        {"shape circle", fun() -> (C:shape())({circle, 1.0}) end},
        {"shape square", fun() -> (C:shape())({square, #{side => 2.0, label => <<"s">>}}) end},
        {"shape dot", fun() -> (C:shape())(dot) end},
        {"shape triangle", fun() -> (C:shape())({triangle, 3}) end},
        {"shape square, side an int", fun() -> (C:shape())({square, #{side => 2, label => <<"s">>}}) end},
        {"shapes", fun() -> (C:shapes())({dot, {circle, 2.0}}) end},
        {"shapes, a list", fun() -> (C:shapes())([dot]) end},
        {"shapes, one bad", fun() -> (C:shapes())({dot, {circle, 2}}) end},
        {"tree", fun() -> (C:tree())(Tree) end},
        {"tree, a leaf deep down wrong", fun() -> (C:tree())({node, #{left => leaf, value => 1, right => {node, #{left => leaf, value => <<"2">>, right => leaf}}}}) end},
        {"adder", fun() -> C:adder(fun(X) -> X + 1 end) end},
        {"adder answering a float", fun() -> C:adder(fun(X) -> X + 0.5 end) end},
        {"adder, not a function", fun() -> C:adder(1) end},
        {"maybeInt just", fun() -> (C:maybeInt())({just, 5}) end},
        {"maybeInt nothing", fun() -> (C:maybeInt())(nothing) end},
        {"maybeInt just a binary", fun() -> (C:maybeInt())({just, <<"5">>}) end},
        {"maybePoint just", fun() -> (C:maybePoint())({just, Point}) end},
        {"maybePoint just a bad point", fun() -> (C:maybePoint())({just, #{x => 1}}) end},
        {"pairOfInts", fun() -> (C:pairOfInts())(#{first => 1, rest => {2, 3}}) end},
        {"pairOfInts, rest holding a float", fun() -> (C:pairOfInts())(#{first => 1, rest => {2, 3.0}}) end},
        {"reply just a point", fun() -> geng_rt:run((C:reply())({just, Point})) end},
        {"reply just 5", fun() -> geng_rt:run((C:reply())({just, 5})) end},
        {"failNow", fun() -> geng_rt:run((C:failNow())(whatever)) end},
        {"neverAnswers", fun() -> geng_rt:run((C:neverAnswers())(whatever)) end}
    ]],
    erlang:halt(0).

show(Name, Call) ->
    try Call() of
        V -> io:format("~s = ~0tkp~n", [Name, V])
    catch
        error:{geng_boundary, Where, Given, Says} ->
            io:format("~s = a boundary crash at ~s: ~0tkp is not ~s~n", [Name, Where, Given, Says]);
        Class:Reason ->
            io:format("~s = ~p ~0P~n", [Name, Class, Reason, 6])
    end.
