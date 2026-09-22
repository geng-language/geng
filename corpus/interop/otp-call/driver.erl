-module(driver).
-export([main/0]).

%% Starts the two servers, the Erlang one and the Geng one, and asks the
%% client module to call each. A root answers a Task, which geng_rt:run runs.
main() ->
    %% The servers are started by a keeper process of their own, which traps
    %% exits. `geng_rt:run` runs a tree in the process that calls it, and a
    %% process linked to that one ending abnormally ends the tree with its
    %% reason (D376) — so a server started here with a link would take the
    %% call that crashes it with it, instead of the call answering Crashed.
    %% One call crashes its server on purpose, and OTP reports that on
    %% stdout, which is the output this case is held to.
    logger:set_primary_config(level, none),
    Keeper = erlang:spawn(fun keeper/0),
    ok = awaitRegistered([counter, geng_counter]),
    C = 'app@Client',
    [show(Name, Call) || {Name, Call} <- [
        {"askErlang", fun() -> C:askErlang(<<"counter">>) end},
        {"askWrongShape", fun() -> C:askWrongShape(<<"counter">>) end},
        {"bumpThenAsk", fun() -> C:bumpThenAsk(<<"counter">>) end},
        {"askSlow", fun() -> C:askSlow(<<"counter">>) end},
        {"askCrash", fun() -> C:askCrash(<<"counter">>) end},
        {"askGone", fun() -> C:askGone(<<"nobody_here">>) end},
        {"askGeng", fun() -> C:askGeng(<<"geng_counter">>) end}
    ]],
    Keeper ! stop,
    erlang:halt(0).

keeper() ->
    erlang:process_flag(trap_exit, true),
    {ok, _} = counter_srv:start_link(counter),
    {ok, _} = geng_server:start_link({local, geng_counter}, 'app@Counter', #{}),
    receive stop -> ok end.

awaitRegistered([]) ->
    ok;
awaitRegistered([Name | Rest]) ->
    case erlang:whereis(Name) of
        undefined ->
            timer:sleep(5),
            awaitRegistered([Name | Rest]);
        _ ->
            awaitRegistered(Rest)
    end.

show(Name, Call) ->
    try geng_rt:run(Call()) of
        {ok, V} -> io:format("~s = ~ts~n", [Name, V]);
        {error, E} -> io:format("~s = failed ~0tkp~n", [Name, E])
    catch
        error:{geng_boundary, Where, Given, Says} ->
            io:format("~s = a boundary crash at ~s: ~0tkp is not ~s~n", [Name, Where, Given, Says]);
        Class:Reason ->
            io:format("~s = ~p ~0tP~n", [Name, Class, Reason, 8])
    end.
