-module(driver).
-export([main/0]).

%% The build is the application `lib`, whose tree is `Config`'s. Its
%% environment is set before it starts, as a release's sys.config would, and
%% read from Geng inside the application and by name from outside it.
main() ->
    ok = logger:remove_handler(default),
    ok = application:load(lib),
    ok = application:set_env(lib, port, 8080),
    ok = application:set_env(lib, peers, {<<"a">>, <<"b">>}),
    ok = application:set_env(lib, limits, #{max => 3, name => <<"small">>}),
    {ok, _} = application:ensure_all_started(lib),
    io:format("the server read at its start: ~0p~n", [gen_server:call(cfg, get)]),
    io:format("port of lib: ~0p~n", [run('app@Config':portOf())]),
    io:format("limits of lib: ~0p~n", [run('app@Config':limitsOf())]),
    io:format("a key that is not set: ~0p~n", [run('app@Config':missing())]),
    io:format("getEnv from no application: ~0p~n", [run('app@Config':fromHere())]),
    ok = application:set_env(lib, port, "8080"),
    io:format("port set to a list, read as an Int: ~s~n", [crash(catch run('app@Config':portOf()))]),
    erlang:halt(0).

run(Task) -> geng_rt:run(Task).

crash({'EXIT', {{geng_boundary, Where, _, _}, _}}) -> ["a boundary crash at ", Where];
crash(Other) -> io_lib:format("~0p", [Other]).
