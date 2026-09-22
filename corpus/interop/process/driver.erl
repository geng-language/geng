-module(driver).
-export([main/0]).

%% Calls `Watch`'s roots with `geng_rt:run`, in this process, and talks to
%% `Relay`, a `geng_server`, to show D406's third part: `self`, `send`, a
%% monitor delivered into a `Source`, and what each hands across.
main() ->
    W = 'app@Watch',
    Me = {pid, self()},

    {ok, Who} = geng_rt:run(W:whoAmI()),
    io:format("whoAmI is the caller's pid: ~s~n", [Who =:= Me]),

    %% A message leaves in D367's shape.
    [begin
         {ok, #{}} = geng_rt:run(W:tell(Me, Note)),
         receive Got -> io:format("tell ~0kp: received ~0kp~n", [Note, Got])
         after 1000 -> io:format("tell ~0kp: nothing arrived~n", [Note])
         end
     end || Note <- [bare, {plain, <<"hi">>}, {record, #{text => <<"x">>, count => 3}}]],

    %% A pid from Erlang is `{pid, P}`: a bare one is refused at the boundary,
    %% and the handle inside is believed, so a wrapped atom fails at the send.
    show("tell a bare pid", fun() -> geng_rt:run(W:tell(self(), bare)) end),
    show("tell {pid, nope}", fun() -> geng_rt:run(W:tell({pid, nope}, bare)) end),

    %% Six processes into one source: one already gone, and five ended one at a
    %% time by a helper, once each is watched. They are printed by process and
    %% not in the order they arrived: each monitor is a watcher process of its
    %% own, so a Down emitted by one can overtake another's, and the helper
    %% waiting for each process to end orders the exits, not the emits.
    %% Nothing promises an order across monitors (§EI17, §EI21.8).
    Dead = spawn(fun() -> ok end),
    await_down(Dead),
    [P1, P2, P3, P4, P5] = Live = [waiter() || _ <- lists:seq(1, 5)],
    spawn(fun() ->
        [await_watched(P) || P <- Live],
        P2 ! {exit, shutdown}, await_down(P2),
        P1 ! {exit, normal}, await_down(P1),
        exit(P3, kill), await_down(P3),
        P4 ! {exit, {shutdown, <<"bye">>}}, await_down(P4),
        P5 ! {exit, {custom, 1}}, await_down(P5)
    end),
    {ok, Seen} = geng_rt:run(W:watchAll(list_to_tuple([{pid, P} || P <- Live ++ [Dead]]))),
    io:format("watchAll, each Down by its process:~n"),
    [io:format("  which ~B: ~ts~n", [Which, Reason]) || #{which := Which, reason := Reason} <- lists:sort(fun(#{which := A}, #{which := B}) -> A =< B end, tuple_to_list(Seen))],

    %% A stopped watch emits nothing: `first` is ended before `second`, and the
    %% one Down read is `second`'s.
    First = waiter(),
    Second = waiter(),
    Driver = self(),
    Helper = spawn(fun() ->
        receive {plain, <<"demonitored">>} -> ok end,
        {monitored_by, By} = process_info(First, monitored_by),
        Driver ! {first_watched_by, length(By)},
        exit(First, kill), await_down(First),
        exit(Second, kill), await_down(Second)
    end),
    {ok, One} = geng_rt:run(W:demonitorFirst({pid, Helper}, {pid, First}, {pid, Second})),
    receive {first_watched_by, N} -> ok end,
    io:format("demonitorFirst: first watched by ~B once demonitor completed; read ~0kp~n", [N, One]),

    %% A watch lasts until it is stopped, or until the process that ran the
    %% tree ends.
    Watched = waiter(),
    {ok, #{}} = geng_rt:run(W:watchThenStop({pid, Watched})),
    io:format("watchThenStop: watched by ~B afterwards~n", [watchers(Watched)]),
    Host = spawn(fun() ->
        {ok, #{}} = geng_rt:run(W:watchAndLeave({pid, Watched})),
        Driver ! ran,
        receive go -> ok end
    end),
    receive ran -> ok end,
    During = watchers(Watched),
    Host ! go,
    await_down(Host),
    io:format("watchAndLeave: watched by ~B while its host runs, ~B once the host has ended~n",
              [During, await_unwatched(Watched, 200)]),

    relay(Me),
    erlang:halt(0).

%% `Relay` is a server, so `self` in a callback is the server, and what is sent
%% there reaches `handleInfo`, checked.
relay(Me) ->
    {ok, Relay} = geng_server:start_link({local, relay}, 'app@Relay', #{}),
    {me, {pid, Self}} = gen_server:call(relay, whoAmI),
    io:format("relay whoAmI is the server: ~s~n", [Self =:= Relay]),
    done = gen_server:call(relay, {forward, #{to => Me, text => <<"via relay">>}}),
    receive Forwarded -> io:format("relay forward: received ~0kp~n", [Forwarded]) after 1000 -> io:format("relay forward: nothing~n") end,
    {ok, #{}} = geng_rt:run('app@Watch':tell({pid, Relay}, {record, #{text => <<"from geng">>, count => 2}})),
    relay ! bare,
    io:format("relay seen: ~0kp~n", [gen_server:call(relay, seen)]),

    %% A callback that monitors and waits is handed the Down through its
    %% source, and the server's own mailbox never sees a 'DOWN'.
    Victim = waiter(),
    Self2 = self(),
    spawn(fun() -> Self2 ! {waited, gen_server:call(relay, {waitFor, {pid, Victim}})} end),
    await_watched(Victim),
    exit(Victim, kill),
    receive {waited, Ended} -> io:format("relay waitFor: ~0kp~n", [Ended]) after 2000 -> io:format("relay waitFor: no answer~n") end,
    io:format("relay afterwards: the same server ~s, seen ~0kp, mailbox ~B~n",
              [whereis(relay) =:= Relay, gen_server:call(relay, seen),
               element(2, process_info(Relay, message_queue_len))]).

%% A process that ends when it is told to, with the reason it is told.
waiter() ->
    spawn(fun() -> receive {exit, Why} -> exit(Why) end end).

watchers(P) ->
    case process_info(P, monitored_by) of
        {monitored_by, By} -> length(By);
        undefined -> gone
    end.

await_watched(P) ->
    case watchers(P) of
        0 -> timer:sleep(1), await_watched(P);
        _ -> ok
    end.

await_unwatched(P, 0) -> watchers(P);
await_unwatched(P, K) ->
    case watchers(P) of
        0 -> 0;
        _ -> timer:sleep(5), await_unwatched(P, K - 1)
    end.

await_down(P) ->
    M = monitor(process, P),
    receive {'DOWN', M, process, P, _} -> ok end.

show(Name, Call) ->
    try Call() of
        V -> io:format("~s = ~0kp~n", [Name, V])
    catch
        error:{geng_boundary, Where, _Given, Says} ->
            io:format("~s = a boundary crash at ~s: not ~s~n", [Name, Where, Says]);
        Class:Reason:Stack ->
            [{M, F, Args, _} | _] = Stack,
            io:format("~s = ~p ~0P in ~s:~s/~B~n", [Name, Class, Reason, 4, M, F, length(Args)])
    end.
