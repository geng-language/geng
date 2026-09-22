-module(driver).
-export([main/0]).

%% Starts the two modules `Front` only imports, as OTP would, and says which
%% of the reached modules export what.
main() ->
    {ok, Server} = geng_server:start_link('app@Counter', #{start => 10}),
    io:format("call {add, 5} = ~0kp~n", [gen_server:call(Server, {add, 5})]),
    io:format("call get = ~0kp~n", [gen_server:call(Server, get)]),
    process_flag(trap_exit, true),
    {ok, Worker} = geng_worker:start_link('app@Job', run, [#{ms => 3}]),
    Exit = receive {'EXIT', Worker, Why} -> Why after 2000 -> still_running end,
    io:format("the worker exits ~0kp~n", [Exit]),
    [io:format("~s exports ~0kp~n", [M, exported(M)])
     || M <- ['app@Front', 'app@Counter', 'app@Job', 'app@Helper']],
    erlang:halt(0).

%% The exported Geng names, without the `$geng` entries and module_info.
exported(M) ->
    case code:ensure_loaded(M) of
        {module, M} ->
            lists:usort([F || {F, _} <- M:module_info(exports),
                              F =/= module_info,
                              string:find(atom_to_list(F), "$") =:= nomatch]);
        _ ->
            not_emitted
    end.
