%% BEAM survey · behaviour probes for Source, exit signals and code loading.
%% Each probe prints one line: what was asked, and what OTP answered.

-module(probes).
-export([main/0, foreign_crasher/0]).

say(Q, A) -> io:format("~-72s ~p~n", [Q, A]).

flush() -> receive _ -> flush() after 0 -> ok end.

%% ---- Source as an alias (OTP 24+) -------------------------------------------

alias_probes() ->
    A = alias([explicit_unalias]),
    Self = self(),
    spawn(fun() -> A ! {geng, A, one} end),
    R1 = receive {geng, A, X1} -> X1 after 500 -> timeout end,
    say("emit through an alias from another process reaches its creator", R1),
    unalias(A),
    spawn(fun() -> A ! {geng, A, two}, Self ! sent end),
    receive sent -> ok end,
    R2 = receive {geng, A, X2} -> X2 after 200 -> dropped end,
    say("emit after unalias (Source.close) is dropped by the VM", R2),
    {message_queue_len, Q} = process_info(self(), message_queue_len),
    say("  and leaves nothing in the reader's mailbox", Q),
    %% a second process cannot receive what is sent to someone else's alias
    B = alias(),
    Other = spawn(fun() ->
        R = receive {geng, B, Y} -> {got, Y} after 300 -> nothing end,
        Self ! {other, R} end),
    B ! {geng, B, three},
    R3 = receive {other, O} -> O end,
    say("a process other than the alias's creator reads the source", R3),
    R4 = receive {geng, B, Z} -> {creator_got, Z} after 100 -> none end,
    say("  the message went to the creator instead", R4),
    _ = Other,
    %% a reference that is not an alias: what does a send to it do?
    R5 = try make_ref() ! x of _ -> sent_and_dropped catch error:E -> E end,
    say("a plain make_ref() is not an address: Ref ! Msg", R5),
    flush().

%% ---- selective receive with a backlog ---------------------------------------

backlog(N) ->
    Ref = alias(),
    [self() ! {junk, I} || I <- lists:seq(1, N)],
    Reps = 1000,
    {T, _} = timer:tc(fun() ->
        [begin self() ! {geng, Ref, I}, receive {geng, Ref, _} -> ok end end
         || I <- lists:seq(1, Reps)] end),
    flush(),
    T / Reps.

backlog_probes() ->
    [say(lists:flatten(io_lib:format(
            "Source.next with ~b unrelated messages queued ahead (us per next)", [N])),
         round(backlog(N) * 100) / 100)
     || N <- [0, 1000, 100000]].

%% ---- exit signals -----------------------------------------------------------

foreign_crasher() -> receive go -> exit(boom) end.

exit_probes() ->
    Self = self(),
    %% 1. a fiber that does not trap exits, linked by an extern to a foreign
    %%    process that crashes
    P1 = spawn(fun() ->
        F = spawn_link(?MODULE, foreign_crasher, []),
        F ! go,
        receive never -> ok after 1000 -> Self ! {p1, survived} end end),
    M1 = monitor(process, P1),
    R1 = receive {'DOWN', M1, _, _, Why} -> {died, Why}; {p1, S} -> S end,
    say("fiber not trapping, linked foreign process exits abnormally", R1),
    %% 2. the same, foreign process exits normally
    P2 = spawn(fun() ->
        F = spawn_link(fun() -> ok end),
        _ = F,
        receive never -> ok after 300 -> Self ! {p2, survived} end end),
    M2 = monitor(process, P2),
    R2 = receive {'DOWN', M2, _, _, Why2} -> {died, Why2}; {p2, S2} -> S2 end,
    say("fiber not trapping, linked foreign process exits normally", R2),
    %% 3. trapping: the exit is a message, and a receive for {geng,...} skips it
    _ = spawn(fun() ->
        process_flag(trap_exit, true),
        Ref = alias(),
        F = spawn_link(?MODULE, foreign_crasher, []),
        F ! go,
        R = receive {geng, Ref, X} -> X after 300 -> parked end,
        {message_queue_len, Q} = process_info(self(), message_queue_len),
        Self ! {p3, R, Q, receive E -> E after 0 -> none end} end),
    R3 = receive {p3, A, B, C3} -> {A, {queued, B}, C3} end,
    say("fiber trapping exits, parked on a Source: sees", R3),
    %% 4. a monitor instead of a link: a 'DOWN' message, nothing propagates
    P4 = spawn(fun() ->
        {F, _} = spawn_monitor(?MODULE, foreign_crasher, []),
        F ! go,
        R = receive {'DOWN', _, process, F, Why4} -> {down, Why4} after 300 -> none end,
        Self ! {p4, R} end),
    _ = P4,
    R4 = receive {p4, D} -> D end,
    say("fiber monitoring the foreign process instead", R4),
    %% 5. exit(Pid, kill) cannot be trapped, so nothing on the fiber runs
    P5 = spawn(fun() ->
        process_flag(trap_exit, true),
        receive _ -> Self ! {p5, got_a_message} end end),
    M5 = monitor(process, P5),
    exit(P5, kill),
    R5 = receive {'DOWN', M5, _, _, W5} -> {died, W5}; {p5, X5} -> X5 end,
    say("exit(Pid, kill) on a trapping fiber: release handlers can run?", R5),
    %% 6. a supervisor-style shutdown of a trapping child: an 'EXIT' from the
    %%    parent, which the child can turn into a cancellation
    P6 = spawn(fun() ->
        Parent = self(),
        Child = spawn(fun() ->
            link(Parent),
            process_flag(trap_exit, true),
            receive {'EXIT', Parent, shutdown} -> Self ! {p6, cancelled_by_parent}
            after 1000 -> Self ! {p6, nothing} end end),
        timer:sleep(50),
        _ = Child,
        exit(shutdown) end),
    _ = P6,
    R6 = receive {p6, X6} -> X6 end,
    say("a trapping child sees its linked parent's shutdown as", R6),
    flush().

%% ---- hot code loading ------------------------------------------------------

mod(V) ->
    Src = io_lib:format("-module(hot).~n-export([f/0, loop/0]).~n"
                        "f() -> fun() -> ~b end.~n"
                        "loop() -> receive {call, From, F} -> From ! {r, F()}, loop() end.~n", [V]),
    Path = "hot.erl",
    ok = file:write_file(Path, Src),
    {ok, hot, Bin} = compile:file(Path, [binary, report]),
    Bin.

load(V) -> code:purge(hot), {module, hot} = code:load_binary(hot, "hot.erl", mod(V)).

hot_probes() ->
    load(1),
    Loop = spawn(fun hot:loop/0),
    Fun1 = hot:f(),
    load(2),
    Loop ! {call, self(), Fun1},
    R1 = receive {r, X1} -> X1 after 300 -> none end,
    say("after one reload, a v1 fun still runs, in a process still in v1 code", R1),
    say("  the new f() answers", (hot:f())()),
    M = monitor(process, Loop),
    %% A module keeps two versions. Loading a third purges the oldest, and
    %% code:purge kills every process still running it.
    code:purge(hot),
    R2 = receive {'DOWN', M, _, _, W} -> {killed, W} after 300 -> alive end,
    say("purging v1 while a process still runs its loop", R2),
    R3 = try Fun1() catch error:E -> E end,
    say("calling a fun made by purged v1", R3),
    file:delete("hot.erl").

main() ->
    alias_probes(),
    backlog_probes(),
    exit_probes(),
    hot_probes(),
    halt().
