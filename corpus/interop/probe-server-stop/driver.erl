-module(driver).
-behaviour(supervisor).
-export([main/0, init/1]).

%% Starts `Holder` three times under a supervisor and stops it each way a
%% server stops: its supervisor's shutdown, a callback's `Stop`, and a crash
%% on a request no Geng value can be. After each, it prints which of the
%% processes the server's start made are still alive, by what they run, and
%% whether the ticker is still delivering into the source nobody reads.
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
    Made = erlang:processes() -- Before,
    M = monitor(process, Server),
    Stop(Server),
    Why = receive {'DOWN', M, process, _, W} -> W after 2000 -> still_alive end,
    timer:sleep(50),
    Left = [P || P <- Made, is_process_alive(P)],
    Kinds = lists:sort([kind(P, Helper) || P <- Left]),
    Ticking = ticking(Left),
    io:format("~s: the server exits ~0kp; of the ~B processes its start made, alive after: ~0kp; "
              "the ticker still delivering: ~s~n",
              [Name, reason(Why), length(Made), Kinds, Ticking]),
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

%% The source's reductions grow while the ticker still emits into it.
ticking(Left) ->
    Sources = [P || P <- Left, by_function(P) =:= source],
    case Sources of
        [] -> "no source left";
        [S | _] ->
            {reductions, R1} = process_info(S, reductions),
            timer:sleep(100),
            {reductions, R2} = process_info(S, reductions),
            {message_queue_len, _} = process_info(S, message_queue_len),
            atom_to_list(R2 > R1)
    end.

reason({Reason, _Stack}) when is_tuple(Reason) -> element(1, Reason);
reason(Reason) when is_tuple(Reason) -> element(1, Reason);
reason(Reason) -> Reason.
