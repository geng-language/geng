-module(driver).
-export([main/0]).

%% Hands each extern its terms, through the roots that use them, and prints
%% what came back or how the call ended.
main() ->
    B = 'app@Believed',
    [show(Name, Call) || {Name, Call} <- [
        {"length a string", fun() -> B:length(<<"a string">>) end},
        {"length an int", fun() -> B:length(<<"an int">>) end},
        {"length a list", fun() -> B:length(<<"a list">>) end},
        {"replyLength a string", fun() -> geng_rt:run(B:replyLength(<<"a string">>)) end},
        {"replyLength an int", fun() -> geng_rt:run(B:replyLength(<<"an int">>)) end},
        {"dictCount a map", fun() -> B:dictCount(<<"a map">>) end},
        {"dictCount in order", fun() -> B:dictCount(<<"in order">>) end},
        {"dictGet in order a", fun() -> B:dictGet(<<"in order">>, <<"a">>) end},
        {"dictCount out of order", fun() -> B:dictCount(<<"out of order">>) end},
        {"dictKeys out of order", fun() -> B:dictKeys(<<"out of order">>) end},
        {"dictGet out of order c", fun() -> B:dictGet(<<"out of order">>, <<"c">>) end}
    ]],
    erlang:halt(0).

show(Name, Call) ->
    try Call() of
        V -> io:format("~s = ~0kp~n", [Name, V])
    catch
        error:{geng_boundary, Where, _Given, Says} ->
            io:format("~s = a boundary crash at ~s: not ~s~n", [Name, Where, Says]);
        Class:Reason ->
            io:format("~s = ~p ~0P~n", [Name, Class, Reason, 6])
    end.
