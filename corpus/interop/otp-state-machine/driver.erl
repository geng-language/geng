-module(driver).
-export([main/0]).

%% Starts the build as the OTP application it is, whose tree holds the lock
%% (D450), and prints what each of the machine's events and actions does.
main() ->
    ok = logger:remove_handler(default),
    {ok, _} = application:ensure_all_started(lib),
    First = whereis(lock),
    io:format("label: ~0p~n", [proc_lib:get_label(First)]),
    io:format("status: ~0p~n", [gen_statem:call(lock, status)]),
    io:format("an update of the machine: ~0tp~n", [update(lock, geng_statem)]),
    io:format("and after it: ~0p~n", [gen_statem:call(lock, status)]),

    %% A press while the door is open waits until the state timeout locks it.
    %% The code, the 4 and the status are sent while the machine is
    %% suspended, so all five are in its mailbox before it handles the 1: the
    %% event timeout each digit sets never finds the mailbox empty, the 4 and
    %% the status reach the machine while the door is open, however loaded it
    %% is, and the 4 is answered no sooner than the open state's 100 ms timer,
    %% which `T0` comes before. Pressing 4 after a status call read `open`
    %% lost the race under all the gates at once.
    Lock = whereis(lock),
    true = erlang:suspend_process(Lock),
    T0 = erlang:monotonic_time(millisecond),
    Sent = [gen_statem:send_request(Lock, R) || R <- [{press, 1}, {press, 2}, {press, 3}, {press, 4}, status]],
    true = erlang:resume_process(Lock),
    [P1, P2, P3, Postponed, Status] = [element(2, {reply, _} = gen_statem:receive_response(R)) || R <- Sent],
    Waited = erlang:monotonic_time(millisecond) - T0,
    io:format("press 1, 2, 3: ~0p~n", [[P1, P2, P3]]),
    io:format("status: ~0p~n", [Status]),
    io:format("press 4 while open: ~0p, answered after the lock closed: ~0p~n", [Postponed, Waited >= 50]),
    io:format("status: ~0p~n", [gen_statem:call(lock, status)]),

    %% The event timeout forgets the 4 and then the 1: 2, 3 alone does not open.
    timer:sleep(60),
    io:format("press 1, wait, press 2, 3: ~0p~n",
              [[gen_statem:call(lock, {press, 1}), timer:sleep(60), gen_statem:call(lock, {press, 2}), gen_statem:call(lock, {press, 3})]]),

    %% Armed until it has beaten three times, however long a loaded machine
    %% takes to fire a 20 ms timer three times over: a fixed 150 ms read
    %% fewer under all the gates at once.
    ok = gen_statem:cast(lock, arm),
    Beat = beats_reach(3, 500),
    ok = gen_statem:cast(lock, disarm),
    B1 = beats(),
    timer:sleep(60),
    B2 = beats(),
    io:format("a named timeout beat while armed: ~0p, and stopped when cancelled: ~0p~n", [Beat andalso B1 >= 3, B1 =:= B2]),

    lock ! poke,
    lock ! poke,
    {counts, _, History, Pokes} = gen_statem:call(lock, stats),
    io:format("pokes: ~0p~nhistory: ~0p~n", [Pokes, History]),
    io:format("Beam.Client.call from Geng: ~0p~n", [geng_rt:run('app@Tree':status())]),

    io:format("a bad request: ~s~n", [crash(catch gen_statem:call(lock, {press, <<"x">>}))]),
    Second = restarted(lock, First),
    io:format("restarted by its supervisor: ~0p, status ~0p~n", [Second =/= none, gen_statem:call(lock, status)]),

    Ref = monitor(process, Second),
    ok = gen_statem:cast(lock, stray),
    receive {'DOWN', Ref, process, _, Reason} -> io:format("a Reply with no call: ~0p~n", [reason(Reason)]) end,
    Third = restarted(lock, Second),
    io:format("restarted by its supervisor: ~0p~n", [Third =/= none]),

    io:format("shutdown: ~0p~n", [gen_statem:call(lock, shutdown)]),
    timer:sleep(50),
    io:format("a transient child that stopped normally: ~0p~n", [whereis(lock)]),
    ok = application:stop(lib),
    erlang:halt(0).

beats() ->
    {counts, Beats, _, _} = gen_statem:call(lock, stats),
    Beats.

%% Whether the beats reach N within Tries polls 20 ms apart, 10 s in all.
beats_reach(_, 0) -> false;
beats_reach(N, Tries) ->
    case beats() >= N of
        true -> true;
        false -> timer:sleep(20), beats_reach(N, Tries - 1)
    end.

crash({'EXIT', {{{geng_boundary, Where, _, _}, _}, _}}) -> ["a boundary crash at ", Where];
crash(Other) -> io_lib:format("~0p", [Other]).

reason({{geng_state_machine, What}, _Stack}) -> {geng_state_machine, What};
reason(Other) -> Other.

restarted(Name, Old) -> restarted(Name, Old, 200).
restarted(_, _, 0) -> none;
restarted(Name, Old, N) ->
    case whereis(Name) of
        New when is_pid(New), New =/= Old -> New;
        _ -> timer:sleep(5), restarted(Name, Old, N - 1)
    end.

%% D457 · what an OTP `update` of a Geng process answers, the process
%% suspended as a relup suspends it; it goes on as it was.
update(Name, Module) ->
    ok = sys:suspend(Name),
    Answer = sys:change_code(Name, Module, "0.1.0", []),
    ok = sys:resume(Name),
    case Answer of
        {error, {error, {geng_upgrade, Why}}} -> {refused, Why};
        Other -> Other
    end.
