-module(driver).
-export([main/0]).

%% Each row starts the server and an Erlang helper that does not trap exits,
%% has the server link to the helper, ends one side one way, and prints what
%% became of the other.
main() ->
    ok = logger:remove_handler(default),
    process_flag(trap_exit, true),
    row("the helper crashes", link, fun(_, H) -> exit(H, boom) end),
    row("the helper ends normally", link, fun(_, H) -> H ! {stop, normal} end),
    row("the server stops with Stop", link, fun(_, _) -> gen_server:call(linker, finish) end),
    row("the server crashes on a bad request", link, fun(_, _) -> catch gen_server:call(linker, {subtract, 1}) end),
    row("the server is shut down", link, fun(S, _) -> exit(S, shutdown) end),
    row("linked from a Task.parallel child, then the helper crashes", linkInChild,
        fun(_, H) -> exit(H, boom) end),
    erlang:halt(0).

row(Name, How, End) ->
    {ok, Server} = geng_server:start_link({local, linker}, 'app@Linker', #{}),
    Helper = spawn(fun helper/0),
    ok = gen_server:call(linker, {How, {pid, Helper}}) =:= #{} andalso ok,
    timer:sleep(20),
    Linked = lists:member(Helper, element(2, process_info(Server, links))),
    SM = monitor(process, Server),
    HM = monitor(process, Helper),
    End(Server, Helper),
    timer:sleep(50),
    io:format("~s (linked to the server: ~s): the server ~s, the helper ~s~n",
              [Name, Linked, fate(SM), fate(HM)]),
    [kill(P) || P <- [Server, Helper]],
    flush(),
    ok.

helper() ->
    receive {stop, Why} -> exit(Why) end.

fate(M) ->
    receive {'DOWN', M, process, _, Why} -> io_lib:format("exits ~0kp", [short(Why)])
    after 0 -> "lives on"
    end.

short({Reason, _}) when is_tuple(Reason) -> element(1, Reason);
short(Reason) -> Reason.

kill(P) ->
    M = monitor(process, P),
    exit(P, kill),
    receive {'DOWN', M, process, _, _} -> ok end.

flush() ->
    receive _ -> flush() after 0 -> ok end.
