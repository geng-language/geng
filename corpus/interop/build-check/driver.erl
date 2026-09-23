-module(driver).
-export([main/0, log/2]).

%% D371's rule, checked (§TT9): the application `lib` runs here, and a peer
%% loads the same build, then is made to claim another. Each time the peer
%% connects, `geng_nodes` compares the two builds; a different one is an
%% error in the domain [geng].
main() ->
    ok = distributed(),
    register(observer, self()),
    ok = logger:add_handler(driver_capture, ?MODULE, #{level => all, filter_default => stop,
        filters => [{geng, {fun logger_filters:domain/2, {log, sub, [geng]}}}]}),
    ok = logger:remove_handler(default),
    {ok, _} = application:ensure_all_started(lib),
    {ok, Mine} = application:get_env(lib, geng_build),
    io:format("this node's build: a ~B-character digest~n", [byte_size(Mine)]),
    Dirs = [filename:dirname(code:which(M)) || M <- [driver, geng_rt]],
    {ok, _Peer, Node} = peer:start_link(#{name => peer:random_name(), connection => standard_io,
                                          args => lists:append([["-pa", D] || D <- Dirs])}),
    ok = erpc:call(Node, application, load, [lib]),
    reconnect(Node),
    io:format("a peer with the same build: ~0p~n", [events()]),
    ok = erpc:call(Node, application, set_env, [lib, geng_build, <<"another build">>]),
    reconnect(Node),
    [#{node := N, this_build := T, their_build := B, message := M}] = awaited(),
    io:format("a peer with another: ~ts, the node ~s, this build ~s, theirs ~0p~n",
              [M, atom_to_list(N =:= Node), atom_to_list(T =:= Mine), B]),
    erlang:halt(0).

reconnect(Node) ->
    true = erlang:disconnect_node(Node),
    timer:sleep(100),
    pong = net_adm:ping(Node),
    timer:sleep(300).

log(#{msg := {report, Report}}, _) -> observer ! {event, Report};
log(_, _) -> ok.

%% The one event a differing build is logged as, waited for: `geng_nodes`
%% asks the peer over rpc once it has seen the node connect.
awaited() ->
    receive {event, R} -> [R | events([])] after 5000 -> [] end.

events() -> events([]).
events(Acc) ->
    receive {event, R} -> events([R | Acc]) after 0 -> lists:reverse(Acc) end.

distributed() ->
    Epmd = case os:find_executable("epmd") of
               false -> filename:join([code:root_dir(), "bin", "epmd"]);
               Found -> Found
           end,
    _ = os:cmd(Epmd ++ " -daemon"),
    case net_kernel:start(list_to_atom("interop_" ++ os:getpid()), #{name_domain => shortnames}) of
        {ok, _} -> ok;
        {error, Why} -> {no_distribution, Why}
    end.
