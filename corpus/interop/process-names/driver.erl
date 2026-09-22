-module(driver).
-export([main/0]).

%% Starts `Named`, which registers itself as `named_server`, and asks it what
%% its names and timers did.
main() ->
    {ok, Server} = geng_server:start_link('app@Named', <<"named_server">>),
    io:format("whereis(named_server) is the server: ~0kp~n", [whereis(named_server) =:= Server]),
    Call = fun(R) -> gen_server:call(Server, R) end,
    {found, {just, {pid, P}}} = Call({lookup, <<"named_server">>}),
    io:format("lookup named_server finds the server: ~0kp~n", [P =:= Server]),
    io:format("lookup never_made_geng_atom = ~0kp~n", [Call({lookup, <<"never_made_geng_atom">>})]),
    io:format("never_made_geng_atom is still not an atom: ~0kp~n",
              [try binary_to_existing_atom(<<"never_made_geng_atom">>, utf8) of _ -> false catch error:badarg -> true end]),
    true = register(taken_name, self()),
    io:format("register again = ~0kp~n", [Call({register, <<"another">>})]),
    %% A second server, with no name yet, is refused a taken one and a bad one.
    {ok, Plain} = geng_server:start_link('app@Named', <<"taken_name">>),
    io:format("a server whose init found its name taken is unnamed: ~0kp~n",
              [erlang:process_info(Plain, registered_name)]),
    Call2 = fun(R) -> gen_server:call(Plain, R) end,
    io:format("register taken_name = ~0kp~n", [Call2({register, <<"taken_name">>})]),
    io:format("register undefined = ~0kp~n", [Call2({register, <<"undefined">>})]),
    io:format("register 256 characters = ~0kp~n", [Call2({register, binary:copy(<<"x">>, 256)})]),
    io:format("register plain_server = ~0kp, whereis finds it: ~0kp~n",
              [Call2({register, <<"plain_server">>}), whereis(plain_server) =:= Plain]),
    timer:sleep(100),
    io:format("ticks after 100 ms = ~0kp~n", [Call(ticks)]),
    erlang:halt(0).
