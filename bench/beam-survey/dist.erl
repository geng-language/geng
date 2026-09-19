%% BEAM survey Q6 · a Geng value crossing a node boundary.
%%
%% Two nodes on this host. A message holding only data crosses as it does
%% between local processes. A closure crosses as a reference to the code that
%% made it, so it runs on the other node only if that node has loaded the same
%% build of the same module.
%%
%% Run from this directory, inside ~/prj/gren-beam's devbox:
%%   erlc dist.erl
%%   erl -sname peer -noshell -pa . -setcookie survey &
%%   erl -sname main -noshell -pa . -setcookie survey -s dist main

-module(dist).
-export([main/0, closure/1, apply_it/2]).

closure(N) -> fun(X) -> X + N end.
apply_it(F, X) -> try F(X) catch error:E -> {error, element(1, E)} end.

say(Q, A) -> io:format("~-66s ~p~n", [Q, A]).

main() ->
    [_, Host] = string:split(atom_to_list(node()), "@"),
    Peer = list_to_atom("peer@" ++ Host),
    Ok = net_kernel:connect_node(Peer),
    say("connected to a second node", Ok),
    Dict = {rbnode, black, 1, 2, rbempty, rbempty},
    say("data (a Geng Dict) round-trips", rpc:call(Peer, erlang, hd, [[Dict]]) =:= Dict),
    say("a closure, same build loaded on both nodes",
        rpc:call(Peer, dist, apply_it, [closure(10), 1])),
    %% rebuild the module on the peer with a different body, same name
    Src = "-module(dist).\n-export([main/0, closure/1, apply_it/2]).\n"
          "main() -> ok.\nclosure(N) -> fun(X) -> X * N end.\n"
          "apply_it(F, X) -> try F(X) catch error:E -> {error, element(1, E)} end.\n",
    ok = file:write_file("/tmp/dist_v2.erl", Src),
    {ok, dist, Bin} = rpc:call(Peer, compile, file, ["/tmp/dist_v2.erl", [binary]]),
    {module, dist} = rpc:call(Peer, code, load_binary, [dist, "dist.erl", Bin]),
    say("a closure, a different build loaded, the old one kept as old code",
        rpc:call(Peer, dist, apply_it, [closure(10), 1])),
    rpc:call(Peer, code, purge, [dist]),
    say("a closure, only the different build left on the peer",
        rpc:call(Peer, dist, apply_it, [closure(10), 1])),
    rpc:call(Peer, init, stop, []),
    halt().
