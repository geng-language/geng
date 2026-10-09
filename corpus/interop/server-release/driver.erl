-module(driver).
-export([main/0]).

%% Starts the build as the OTP application it is, stops a module-based server
%% each way a server stops, puts the tree's children in the state the case is
%% about, stops the application, and prints each release's note in the order
%% they came (m2-beam-toptier.md §TT39, D464).
main() ->
    register(observer, self()),
    ok = logger:remove_handler(default),
    {ok, _} = application:ensure_all_started(lib),
    io:format("started, declines ignored: ~0p~n", [whereis(declines) =:= undefined]),

    %% A module-based server: a call that answers Stop, a crash, gen_server:stop.
    process_flag(trap_exit, true),
    {ok, A} = geng_server:start_link('app@Counter', 5),
    io:format("counter: bump ~0p, finish ~0p~n", [gen_server:call(A, bump), gen_server:call(A, finish)]),
    io:format("  exits ~0p, notes ~0p~n", [exit_of(A), notes()]),
    {ok, B} = geng_server:start_link('app@Counter', 7),
    io:format("counter: bump ~0p, a bad request ~0p~n", [gen_server:call(B, bump), shape(catch gen_server:call(B, not_a_request))]),
    io:format("  exits ~0p, notes ~0p~n", [exit_of(B), notes()]),
    {ok, C} = geng_server:start_link('app@Counter', 9),
    io:format("counter: gen_server:stop ~0p, notes ~0p~n", [gen_server:stop(C, shutdown, 5000), notes()]),
    _ = exit_of(C),

    [gen_server:cast(buffer, {write, integer_to_binary(N)}) || N <- lists:seq(1, 25)],
    io:format("buffer: 25 written, ~0p pending~n", [gen_server:call(buffer, pending)]),
    io:format("door: push ~0p, push ~0p~n", [gen_statem:call(door, push), gen_statem:call(door, push)]),
    %% The slow call is inside its bracket before the stop: waited for, where
    %% a fixed sleep lost the race under all the gates at once.
    Self = self(),
    spawn(fun() -> Self ! {slow, catch gen_server:call(busy, slow, 120000)} end),
    Acquired = receive {note, <<"busy acquired">>} = Note -> Note after 10000 -> error(busy_not_acquired) end,
    self() ! Acquired,
    io:format("before the stop: ~0p~n", [notes()]),

    T0 = erlang:monotonic_time(millisecond),
    ok = application:stop(lib),
    Took = erlang:monotonic_time(millisecond) - T0,
    io:format("application:stop took slow's 200 ms shutdown and not its release's 1000: ~0p~n",
              [Took >= 200 andalso Took < 1000]),
    io:format("busy's caller: ~0p~n", [receive {slow, Answer} -> shape(Answer) after 2000 -> no_answer end]),
    io:format("during the stop, in order:~n"),
    [io:format("  ~s~n", [N]) || N <- notes()],
    erlang:halt(0).

exit_of(Pid) ->
    receive {'EXIT', Pid, Why} -> short(Why) after 2000 -> still_running end.

short({{geng_boundary, _} = B, _Stack}) -> {crash, element(1, B)};
short({Reason, Stack}) when is_list(Stack) -> {crash, reason(Reason)};
short(Why) -> Why.

reason(R) when is_tuple(R) -> element(1, R);
reason(R) -> R.

shape({'EXIT', {Reason, {gen_server, call, _}}}) -> {exit, short(Reason)};
shape(Other) -> Other.

notes() ->
    timer:sleep(50),
    receive_notes().

receive_notes() ->
    receive {note, Text} -> [Text | receive_notes()] after 0 -> [] end.
