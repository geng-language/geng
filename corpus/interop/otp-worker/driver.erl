-module(driver).
-behaviour(supervisor).
-export([main/0, init/1, log/2]).

%% Starts `Job`'s workers under a supervisor through `geng_worker`, D406's
%% start function, and prints what each did, what it told the observer (this
%% process), and what OTP logged.
main() ->
    register(observer, self()),
    ok = logger:add_handler(driver_log, ?MODULE, #{level => all}),
    ok = logger:remove_handler(default),
    {ok, Sup} = supervisor:start_link(?MODULE, jobs),

    %% A transient worker that completes ends normal and is not restarted.
    {ok, Short} = supervisor:start_child(Sup, child(short, transient, run, [#{tag => <<"short">>, ms => 20}])),
    ShortWhy = down(Short),
    io:format("short exits ~0kp, and its child is ~0kp~n", [ShortWhy, pid_of(Sup, short)]),
    step("a worker that completes"),

    %% The point-free root, `later/0`, answers a checked function. It sleeps
    %% 20 ms, as `short` does, so that it is still there when `down/1`
    %% monitors it: a sleep of 0 made in place (D470) ends before
    %% `start_child` has returned, and the monitor answered `noproc`.
    {ok, Later} = supervisor:start_child(Sup, child(later, transient, later, [#{tag => <<"later">>, ms => 20}])),
    io:format("later exits ~0kp~n", [down(Later)]),
    step("a point-free root"),

    %% A permanent worker is an OTP process (D404), and the supervisor's
    %% shutdown runs its release and is the reason it exits with (D376).
    {ok, Long} = supervisor:start_child(Sup, child(long, permanent, run, [#{tag => <<"long">>, ms => 60000}])),
    receive {note, <<"acquired long">>} -> ok after 2000 -> io:format("never acquired~n") end,
    {dictionary, Dict} = process_info(Long, dictionary),
    [Parent | _] = proplists:get_value('$ancestors', Dict),
    #{geng_tree := #{processes := N}} = sys:get_state(Long, 1000),
    io:format("long: its ancestor is the supervisor ~s, and sys:get_state answers ~s~n",
              [Parent =:= Sup, N >= 1]),
    Mon = monitor(process, Long),
    ok = supervisor:terminate_child(Sup, long),
    Why = receive {'DOWN', Mon, process, _, W} -> W after 2000 -> still_alive end,
    io:format("terminate_child: long exits ~0kp~n", [Why]),
    step("a supervisor's shutdown"),

    %% A start argument no Geng value can be fails the start, in the
    %% supervisor's process, before any tree exists.
    Bad = supervisor:start_child(Sup, child(bad, permanent, run, [#{tag => <<"bad">>, ms => 1.5}])),
    io:format("start with ms 1.5 = ~s~n", [boundary(Bad)]),
    step("a bad start argument"),

    %% A crash is the supervisor's: a temporary child is not restarted.
    {ok, Crashy} = supervisor:start_child(Sup, child(crashy, temporary, crash, [<<"crashy">>])),
    io:format("crashy exits ~0kp~n", [element(1, down(Crashy))]),
    step("a crash"),

    unlink(Sup),
    exit(Sup, shutdown),
    erlang:halt(0).

init(jobs) ->
    {ok, {#{strategy => one_for_one, intensity => 10, period => 10}, []}}.

child(Id, Restart, Function, Arguments) ->
    #{id => Id, restart => Restart, shutdown => 2000,
      start => {geng_worker, start_link, ['app@Job', Function, Arguments]}}.

down(Pid) ->
    M = monitor(process, Pid),
    receive {'DOWN', M, process, _, W} -> W after 2000 -> still_alive end.

pid_of(Sup, Id) ->
    case lists:keyfind(Id, 1, supervisor:which_children(Sup)) of
        {Id, Pid, _, _} -> Pid;
        false -> gone
    end.

%% The boundary crash somewhere in what `start_child` answered.
boundary({geng_boundary, Where, _Given, Says}) ->
    io_lib:format("a boundary crash at ~s: not ~s", [Where, Says]);
boundary(T) when is_tuple(T) -> first([boundary(E) || E <- tuple_to_list(T)]);
boundary(L) when is_list(L) -> first([boundary(E) || E <- L]);
boundary(_) -> none.

first(Found) ->
    case [F || F <- Found, F =/= none] of
        [F | _] -> F;
        [] -> none
    end.

%% A logger handler: every event's label, in order, to the observer.
log(#{msg := {report, #{label := Label}}}, _) -> observer ! {log, Label};
log(#{msg := {report, _}}, _) -> observer ! {log, report};
log(_, _) -> observer ! {log, text}.

step(Name) ->
    timer:sleep(20),
    {Notes, Logs} = drain([], []),
    io:format("-- ~s: notes ~0kp, logged ~0kp~n", [Name, Notes, Logs]).

drain(Notes, Logs) ->
    receive
        {note, N} -> drain([N | Notes], Logs);
        {log, L} -> drain(Notes, [L | Logs])
    after 0 ->
        {lists:reverse(Notes), lists:reverse(Logs)}
    end.
