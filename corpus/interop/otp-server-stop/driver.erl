-module(driver).
-behaviour(supervisor).
-export([main/0, init/1, log/2]).

%% Starts `Actor` under a supervisor as a transient child, again and again,
%% and stops it from each callback in turn.
main() ->
    register(observer, self()),
    ok = logger:add_handler(driver_log, ?MODULE, #{level => all}),
    ok = logger:remove_handler(default),
    {ok, Sup} = supervisor:start_link(?MODULE, []),

    %% init answers Stop: gen_server's ignore, alone and under a supervisor.
    io:format("start_link with -1 = ~0kp~n", [geng_server:start_link('app@Actor', -1)]),
    io:format("start_child with -1 = ~0kp~n", [supervisor:start_child(Sup, child(-1))]),
    io:format("the supervisor's child = ~0kp~n", [children(Sup)]),
    ok = supervisor:delete_child(Sup, actor),
    step("init declines"),

    %% A call that stops answers first, and then the server exits normal.
    A = start(Sup, 5),
    io:format("call bump = ~0kp~n", [gen_server:call(A, bump)]),
    io:format("call finish = ~0kp~n", [gen_server:call(A, finish)]),
    io:format("the server exits ~0kp; the supervisor's child = ~0kp~n", [down(A), children(Sup)]),
    step("a call stops"),

    B = start(Sup, 5),
    ok = gen_server:cast(B, bump),
    io:format("after cast bump, call bump = ~0kp~n", [gen_server:call(B, bump)]),
    ok = gen_server:cast(B, quit),
    io:format("after cast quit, the server exits ~0kp; the supervisor's child = ~0kp~n", [down(B), children(Sup)]),
    step("a cast stops"),

    C = start(Sup, 5),
    C ! tick,
    io:format("after the message tick, call bump = ~0kp~n", [gen_server:call(C, bump)]),
    C ! done,
    io:format("after the message done, the server exits ~0kp; the supervisor's child = ~0kp~n", [down(C), children(Sup)]),
    step("a message stops"),

    unlink(Sup),
    exit(Sup, shutdown),
    erlang:halt(0).

init([]) ->
    {ok, {#{strategy => one_for_one, intensity => 10, period => 10}, []}}.

child(Start) ->
    #{id => actor,
      start => {geng_server, start_link, ['app@Actor', Start]},
      restart => transient}.

%% A fresh transient child, in place of the one that stopped.
start(Sup, Start) ->
    _ = supervisor:delete_child(Sup, actor),
    {ok, Pid} = supervisor:start_child(Sup, child(Start)),
    erlang:monitor(process, Pid),
    Pid.

down(Pid) ->
    receive {'DOWN', _, process, Pid, Why} -> Why after 2000 -> still_running end.

%% What the supervisor holds for the child: a process, or none.
children(Sup) ->
    timer:sleep(20),
    [case P of undefined -> undefined; _ when is_pid(P) -> pid; _ -> P end
     || {actor, P, _, _} <- supervisor:which_children(Sup)].

%% A logger handler: every event's label, in order, to the observer.
log(#{msg := {report, #{label := Label}}}, _) -> observer ! {log, Label};
log(#{msg := {report, _}}, _) -> observer ! {log, report};
log(_, _) -> observer ! {log, text}.

%% What OTP logged since the last step.
step(Name) ->
    timer:sleep(20),
    io:format("-- ~s: logged ~0kp~n", [Name, drain([])]).

drain(Logs) ->
    receive
        {log, L} -> drain([L | Logs])
    after 0 ->
        lists:reverse(Logs)
    end.
