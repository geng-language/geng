-module(driver).
-export([main/0]).

%% `Beam.Process` across two nodes on this host. The driver makes itself a
%% distributed node and starts a peer, whose processes the Geng code sends to
%% and watches; the watcher and the source stay on this node (§EI17), so what
%% crosses is a message, a monitor and each `'DOWN'`.
main() ->
    ok = distributed(),
    Dirs = [filename:dirname(code:which(M)) || M <- [driver, geng_rt]],
    {ok, Peer, Node} = peer:start_link(#{name => peer:random_name(), connection => standard_io,
                                         args => lists:append([["-pa", D] || D <- Dirs])}),
    io:format("a peer node: ~s~n", [Node =/= node()]),
    R = 'app@Remote',
    Self = self(),

    %% A message crosses the link in D367's shape.
    Echo = erpc:call(Node, erlang, spawn, [fun() -> receive M -> Self ! {echoed, node(), M} end end]),
    [begin
         {ok, #{}} = geng_rt:run(R:tell({pid, Echo1}, Note)),
         receive {echoed, From, Got} -> io:format("tell ~0kp: the peer received ~0kp~n", [Note, Got]), From = Node
         after 2000 -> io:format("tell ~0kp: nothing arrived~n", [Note])
         end
     end || {Echo1, Note} <- [{Echo, {plain, <<"over the link">>}},
                              {erpc:call(Node, erlang, spawn, [fun() -> receive M -> Self ! {echoed, node(), M} end end]),
                               {record, 3, <<"x">>}}]],

    %% Three processes on the peer, ended one at a time once each is watched.
    [T0, T1, T2] = Ts = [waiter(Node) || _ <- lists:seq(1, 3)],
    spawn(fun() ->
        [await_watched(Node, T) || T <- Ts],
        T1 ! {exit, shutdown}, await_down(T1),
        T0 ! {exit, normal}, await_down(T0),
        T2 ! {exit, {custom, 1}}, await_down(T2)
    end),
    {ok, Seen} = geng_rt:run(R:watch(list_to_tuple([{pid, T} || T <- Ts]))),
    io:format("watch, in the order the Downs arrived:~n"),
    [io:format("  ~ts~n", [S]) || S <- tuple_to_list(Seen)],

    %% `sendAfter` to the peer, and the same cancelled before it fires.
    [begin
         Later = erpc:call(Node, erlang, spawn, [fun() -> receive M -> Self ! {echoed, node(), M} end end]),
         Ran = try geng_rt:run(R:Fn({pid, Later}, {plain, <<"later">>})) catch C:E -> {C, E} end,
         receive {echoed, _, Got} -> io:format("~s: ~0kp, the peer received ~0kp~n", [Fn, Ran, Got])
         after 400 -> io:format("~s: ~0kp, nothing arrived~n", [Fn, Ran])
         end
     end || Fn <- [tellLater, tellLaterCancelled]],

    %% D572 · A source sent to a process on the peer, by `send` and by `cast`,
    %% and emitted into from there once this node's pass has run. A reader here
    %% hands each event to a collector.
    [begin
         Feeder = erpc:call(Node, erlang, spawn, [fun feeder/0]),
         Collector = spawn(fun() -> collect(Self, []) end),
         Tree = spawn(fun() -> geng_rt:run(R:feed(ByCast, {pid, Feeder}, {pid, Collector})) end),
         receive {fed, Got} -> io:format("a source sent to the peer by ~s: the reader here got ~0kp~n", [How, Got])
         after 5000 -> io:format("a source sent to the peer by ~s: nothing arrived~n", [How])
         end,
         exit(Tree, kill)
     end || {How, ByCast} <- [{"send", false}, {"cast", true}]],

    %% The peer goes away while one of its processes is watched.
    Lost = waiter(Node),
    spawn(fun() -> await_watched(Node, Lost), peer:stop(Peer) end),
    {ok, Gone} = geng_rt:run(R:watch({{pid, Lost}})),
    io:format("the peer stopped: ~ts~n", [element(1, Gone)]),
    erlang:halt(0).

%% This node as a distributed one, with epmd started if it is not running.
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

%% On the peer: takes the source, and once told to start emits three events
%% into it. `geng_rt:emit/2` is what a handle's `emit` calls, without making a
%% handle, whose own door (D570) would keep the source whatever this one did.
feeder() ->
    S = receive {subscribe, S0} -> S0; {'$gen_cast', {subscribe, S0}} -> S0 end,
    receive start -> ok; {'$gen_cast', start} -> ok end,
    [geng_rt:emit(S, V) || V <- [1, 2, 3]].

collect(Main, Got) when length(Got) =:= 3 -> Main ! {fed, lists:reverse(Got)};
collect(Main, Got) -> receive V -> collect(Main, [V | Got]) end.

waiter(Node) ->
    erpc:call(Node, erlang, spawn, [fun() -> receive {exit, Why} -> exit(Why) end end]).

await_watched(Node, P) ->
    case erpc:call(Node, erlang, process_info, [P, monitored_by]) of
        {monitored_by, []} -> timer:sleep(1), await_watched(Node, P);
        _ -> ok
    end.

await_down(P) ->
    M = monitor(process, P),
    receive {'DOWN', M, process, P, _} -> ok end.
