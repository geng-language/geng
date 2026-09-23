-module(driver).
-export([main/0]).

%% Starts `Keeper` through `geng_server` and has it watch processes with
%% `Beam.Process.monitorMessage` (D429), then prints what reached its
%% `handleInfo`: each end as the Geng message, after everything the process
%% sent the server, with its reason, and nothing for a watch that was stopped,
%% even when the process had already ended.
main() ->
    process_flag(trap_exit, true),
    ok = logger:remove_handler(default),
    {ok, Keeper} = geng_server:start_link({local, keeper}, 'app@Keeper', #{}),

    %% Each worker sends the server its result and then ends, so its 'DOWN'
    %% is sent after its result: Erlang orders the two because both come from
    %% the worker's side of one pair, and the watch is the server's own.
    N = 500,
    Workers = [worker(I) || I <- lists:seq(1, N)],
    [call({watch, #{label => label(I), pid => {pid, W}}}) || {I, W} <- lists:zip(lists:seq(1, N), Workers)],
    [W ! go || W <- Workers],
    Seen = seen(2 * N, []),
    InOrder = length([I || I <- lists:seq(1, N),
                           index(label(I), <<" result ">>, Seen) < index(label(I), <<" down ">>, Seen)]),
    Reasons = lists:usort([R || L <- Seen, [_, R] <- [binary:split(L, <<" down ">>)]]),
    io:format("~B workers: ~B lines, result before down for ~B, reasons ~0kp~n",
              [N, length(Seen), InOrder, Reasons]),

    %% Every reason Beam.Process.Reason names, and one it does not.
    Normal = ender(fun() -> ok end),
    Shut = ender(fun() -> exit(shutdown) end),
    Other = ender(fun() -> exit({gone, 1}) end),
    Killed = ender(fun() -> receive never -> ok end end),
    Dead = spawn(fun() -> ok end),
    wait_dead(Dead),
    [call({watch, #{label => L, pid => {pid, P}}}) || {L, P} <- [{<<"normal">>, Normal}, {<<"shutdown">>, Shut},
                                              {<<"other">>, Other}, {<<"killed">>, Killed},
                                              {<<"dead">>, Dead}]],
    [P ! go || P <- [Normal, Shut, Other]],
    exit(Killed, kill),
    io:format("reasons: ~0kp~n", [lists:sort(seen(5, []))]),

    %% A watch stopped before its process ends sends nothing.
    Before = ender(fun() -> receive never -> ok end end),
    call({watch, #{label => <<"before">>, pid => {pid, Before}}}),
    call({unwatch, <<"before">>}),
    exit(Before, kill),
    wait_dead(Before),
    io:format("stopped, then the process killed: ~0kp~n", [tuple_to_list(call(seen))]),

    %% A watch stopped after its process ended, while the 'DOWN' waits in the
    %% server's mailbox behind the callback that stops it, sends nothing too.
    After = ender(fun() -> receive never -> ok end end),
    call({watch, #{label => <<"after">>, pid => {pid, After}}}),
    Self = self(),
    spawn(fun() -> Self ! {unwatched, call({unwatchAfter, #{label => <<"after">>, ms => 100}})} end),
    timer:sleep(20),
    exit(After, kill),
    wait_dead(After),
    receive {unwatched, _} -> ok after 2000 -> io:format("the unwatch never answered~n") end,
    io:format("killed, then stopped with its 'DOWN' queued: ~0kp~n", [tuple_to_list(call(seen))]),

    %% Stopping the server's watch from a Task.parallel child, a process of
    %% its own, is a crash naming what happened.
    Child = ender(fun() -> receive never -> ok end end),
    call({watch, #{label => <<"child">>, pid => {pid, Child}}}),
    Crash = (catch gen_server:call(keeper, {unwatchInChild, <<"child">>})),
    Exit = receive {'EXIT', Keeper, Why} -> Why after 2000 -> still_running end,
    io:format("stopped from a parallel child: the call ~0kp, the server ~0kp~n",
              [crash(Crash), crash(Exit)]),
    exit(Child, kill),
    erlang:halt(0).

call(Request) -> gen_server:call(keeper, Request).

label(I) -> <<"w", (integer_to_binary(I))/binary>>.

%% Waits for `go`, sends the server its result, and ends with `done`.
worker(I) ->
    spawn(fun() ->
        receive go -> ok end,
        keeper ! {result, #{label => label(I), n => I}},
        exit(done)
    end).

%% Waits for `go`, then runs `Ends`.
ender(Ends) ->
    spawn(fun() -> receive go -> Ends() end end).

wait_dead(P) ->
    M = monitor(process, P),
    receive {'DOWN', M, process, _, _} -> ok end.

%% Every line the server saw, until there are `Want` of them.
seen(Want, Acc) when length(Acc) >= Want -> Acc;
seen(Want, Acc) ->
    timer:sleep(5),
    seen(Want, Acc ++ tuple_to_list(call(seen))).

index(Label, Kind, Seen) ->
    Line = <<Label/binary, Kind/binary>>,
    length(lists:takewhile(fun(L) -> binary:longest_common_prefix([L, Line]) < byte_size(Line) end, Seen)).

%% The atom an exit reason starts with, which is what names it.
crash({'EXIT', Reason}) -> crash(Reason);
crash(Reason) when is_tuple(Reason) -> crash(element(1, Reason));
crash(Reason) -> Reason.
