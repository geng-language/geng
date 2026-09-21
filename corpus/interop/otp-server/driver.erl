-module(driver).
-behaviour(supervisor).
-export([main/0, init/1, log/2]).

%% Starts `Counter` under a supervisor through `geng_server`, D406's wrapper,
%% and prints what each call answers, what the Geng callbacks told the
%% observer (this process), and what OTP logged.
main() ->
    register(observer, self()),
    ok = logger:add_handler(driver_log, ?MODULE, #{level => all}),
    ok = logger:remove_handler(default),
    {ok, Sup} = supervisor:start_link(?MODULE, counter),
    step("started"),

    show("call {add, 5}", fun() -> gen_server:call(counter, {add, 5}) end),
    show("call get", fun() -> gen_server:call(counter, get) end),
    show("call logLength", fun() -> gen_server:call(counter, logLength) end),
    ok = gen_server:cast(counter, {add, 2}),
    show("after cast {add, 2}, call get", fun() -> gen_server:call(counter, get) end),
    counter ! tick,
    show("after the message tick, call get", fun() -> gen_server:call(counter, get) end),
    step("calls"),

    %% A call queued behind a callback that waits is answered after it: the
    %% server's mailbox is not the scheduler's to drop from (D404).
    Self = self(),
    spawn(fun() -> Self ! {a, gen_server:call(counter, {slow, 40})} end),
    timer:sleep(5),
    spawn(fun() -> Self ! {b, gen_server:call(counter, get)} end),
    A = receive {a, X} -> X after 2000 -> none end,
    B = receive {b, Y} -> Y after 2000 -> none end,
    io:format("a call queued behind {slow, 40} = ~0kp~n", [{A, B}]),

    %% The state is Geng's value, held by the wrapper; the parent is the
    %% supervisor, whose exit cancels a running callback.
    #{module := M, parent := P, state := #{count := C, log := L}} = sys:get_state(counter),
    io:format("sys:get_state = module ~s, parent is the supervisor ~s, count ~B, log ~B~n",
              [M, P =:= Sup, C, tuple_size(L)]),
    step("queued"),

    %% A request no Geng value can be stops the server, for the supervisor to
    %% restart, and the restarted server has init's state.
    First = whereis(counter),
    show("call {subtract, 1}", fun() -> gen_server:call(counter, {subtract, 1}) end),
    Second = restarted(First),
    show("restarted, call get", fun() -> gen_server:call(counter, get) end),
    step("a bad request"),

    counter ! {tock, 1},
    Third = restarted(Second),
    show("after the message {tock, 1}, restarted, call get", fun() -> gen_server:call(counter, get) end),
    step("a bad message"),

    %% A casting server with no handleCast would drop the cast; this one has
    %% one, so a cast of a bad request stops it too.
    ok = gen_server:cast(counter, {add, 1.5}),
    Fourth = restarted(Third),
    show("after cast {add, 1.5}, restarted, call get", fun() -> gen_server:call(counter, get) end),
    step("a bad cast"),

    %% The supervisor stops the server while a callback waits inside a
    %% bracket: the release runs and the server exits shutdown, which OTP
    %% does not report (§EI4, D404, D406).
    Mon = monitor(process, Fourth),
    spawn(fun() -> Self ! {held, catch gen_server:call(counter, {hold, <<"h">>}, infinity)} end),
    receive {note, <<"acquired h">>} -> io:format("note: acquired h~n") after 2000 -> io:format("never acquired~n") end,
    ok = supervisor:terminate_child(Sup, counter),
    Why = receive {'DOWN', Mon, process, _, W} -> W after 2000 -> still_alive end,
    Held = receive {held, {'EXIT', {E, _}}} -> E; {held, Other} -> Other after 2000 -> none end,
    io:format("terminate_child during hold: the server exits ~0kp, the caller exits ~0kp~n", [Why, Held]),
    step("shutdown during a callback"),

    unlink(Sup),
    exit(Sup, shutdown),
    erlang:halt(0).

init(counter) ->
    {ok, {#{strategy => one_for_one, intensity => 10, period => 10},
          [#{id => counter,
             start => {geng_server, start_link, [{local, counter}, 'app@Counter', #{start => 10}]},
             shutdown => 2000}]}}.

%% A logger handler: every event's label, in order, to the observer.
log(#{msg := {report, #{label := Label}}}, _) -> observer ! {log, Label};
log(#{msg := {report, _}}, _) -> observer ! {log, report};
log(_, _) -> observer ! {log, text}.

show(Name, Call) ->
    try Call() of
        V -> io:format("~s = ~0kp~n", [Name, V])
    catch
        exit:{{{geng_boundary, Where, _Given, Says}, _Stack}, _Call} ->
            io:format("~s = the call exits with a boundary crash at ~s: not ~s~n", [Name, Where, Says]);
        Class:Reason ->
            io:format("~s = ~p ~0P~n", [Name, Class, Reason, 8])
    end.

%% The server registered as `counter` once it is not `Old`.
restarted(Old) -> restarted(Old, 200).

restarted(_, 0) -> none;
restarted(Old, N) ->
    case whereis(counter) of
        New when is_pid(New), New =/= Old -> New;
        _ -> timer:sleep(5), restarted(Old, N - 1)
    end.

%% What the callbacks noted and what OTP logged since the last step, each in
%% the order it arrived.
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
