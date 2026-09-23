-module(driver).
-export([main/0]).

%% Starts the Geng server with an Erlang map and asks it from both sides:
%% Erlang, which sees every collection as a map, and Geng, whose
%% `Beam.Client.call` checks the reply at the type it declared (D425, D427).
main() ->
    logger:set_primary_config(level, none),
    Keeper = erlang:spawn(fun keeper/0),
    ok = await(store),

    io:format("put = ~0kp~n", [gen_server:call(store, {put, #{key => <<"c">>, value => 3}})]),
    io:format("all = ~0kp~n", [gen_server:call(store, all)]),
    {theKeys, Keys} = gen_server:call(store, keys),
    io:format("keys = ~0kp~n", [Keys]),
    io:format("keys through sets = ~0kp~n", [lists:sort(sets:to_list(Keys))]),

    %% A cast from Erlang hands the server a map, which its check builds.
    ok = gen_server:cast(store, #{<<"d">> => 4}),
    io:format("after a cast from Erlang, all = ~0kp~n", [gen_server:call(store, all)]),

    C = 'app@Client',
    [show(Name, Call) || {Name, Call} <- [
        {"askAll", fun() -> C:askAll(<<"store">>) end},
        {"askKeys", fun() -> C:askKeys(<<"store">>) end},
        {"mergeThenAll", fun() -> C:mergeThenAll(<<"store">>) end}
    ]],

    Keeper ! stop,
    erlang:halt(0).

%% The server is started by a keeper process, which traps exits, so that this
%% process is not linked to it (D376).
keeper() ->
    erlang:process_flag(trap_exit, true),
    {ok, _} = geng_server:start_link({local, store}, 'app@Store', #{<<"a">> => 1, <<"b">> => 2}),
    receive stop -> ok end.

await(Name) ->
    case erlang:whereis(Name) of
        undefined ->
            timer:sleep(5),
            await(Name);
        _ ->
            ok
    end.

show(Name, Call) ->
    case geng_rt:run(Call()) of
        {ok, V} -> io:format("~s = ~ts~n", [Name, V]);
        {error, E} -> io:format("~s = failed ~0tkp~n", [Name, E])
    end.
