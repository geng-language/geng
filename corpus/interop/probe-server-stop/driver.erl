-module(driver).
-behaviour(supervisor).
-export([main/0, init/1]).

%% Starts `Holder` three times under a supervisor and stops it each way a
%% server stops: its supervisor's shutdown, a callback's `Stop`, and a crash
%% on a request no Geng value can be. After each, it prints which of the
%% processes the server's start made are still alive, by what they run.
%%
%% Before D430 the source and the ticker were alive after every stop, the
%% ticker filling a queue nobody could read (m2-interop.md §EI27.2). They end
%% with the server now, and what is left is the process the erlang row
%% started, which nothing of Geng's owns: that row's to link. The owner of
%% the node's table of escaped sources, which the first handle starts and
%% which outlives every tree (D570, m3-memory.md §MM19), is not the server's
%% and is not counted.
main() ->
    register(observer, self()),
    ok = logger:remove_handler(default),
    {ok, Sup} = supervisor:start_link(?MODULE, []),
    unlink(Sup),

    stop_way(Sup, shutdown, fun(_) -> ok = supervisor:terminate_child(Sup, holder) end),
    stop_way(Sup, finish, fun(_) -> gen_server:call(holder, finish) end),
    stop_way(Sup, crash, fun(_) -> catch gen_server:call(holder, {subtract, 1}) end),
    erlang:halt(0).

init([]) ->
    {ok, {#{strategy => one_for_one, intensity => 0, period => 1}, []}}.

stop_way(Sup, Name, Stop) ->
    Before = erlang:processes(),
    {ok, Server} = supervisor:start_child(Sup, #{
        id => holder,
        start => {geng_server, start_link, [{local, holder}, 'app@Holder', #{}]},
        restart => temporary,
        shutdown => 2000
    }),
    Helper = receive {helper, H} -> H after 2000 -> none end,
    timer:sleep(30),
    Made = erlang:processes() -- [ets:info(geng_source_escaped, owner) | Before],
    M = monitor(process, Server),
    Stop(Server),
    Why = receive {'DOWN', M, process, _, W} -> W after 2000 -> still_alive end,
    timer:sleep(50),
    Left = [P || P <- Made, is_process_alive(P)],
    Kinds = lists:sort([kind(P, Helper) || P <- Left]),
    io:format("~s: the server exits ~0kp; of the ~B processes its start made, alive after: ~0kp~n",
              [Name, reason(Why), length(Made), Kinds]),
    [exit(P, kill) || P <- Left],
    _ = supervisor:delete_child(Sup, holder),
    ok.

kind(Helper, Helper) -> helper;
kind(P, _) ->
    case process_info(P, initial_call) of
        {initial_call, {geng_rt, _, _}} -> source;
        {initial_call, {geng_core_time, _, _}} -> ticker;
        {initial_call, {erlang, apply, 2}} -> by_function(P);
        Other -> Other
    end.

%% A `spawn` of a fun is `erlang:apply/2` to `initial_call`; what it runs now
%% tells the source from the ticker.
by_function(P) ->
    case process_info(P, current_function) of
        {current_function, {geng_rt, _, _}} -> source;
        {current_function, {geng_core_time, _, _}} -> ticker;
        {current_function, {erlang, hibernate, _}} -> source;
        Other -> Other
    end.

reason({Reason, _Stack}) when is_tuple(Reason) -> element(1, Reason);
reason(Reason) when is_tuple(Reason) -> element(1, Reason);
reason(Reason) -> Reason.
