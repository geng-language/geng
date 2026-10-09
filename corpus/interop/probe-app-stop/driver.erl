-module(driver).
-export([main/0]).

%% Starts the build as the OTP application it is, whose tree the manifest
%% names (D436), puts each of its processes in the state the probe is about,
%% stops the application, and prints what ran at the stop and what is left
%% after it (m2-beam-toptier.md §TT38).
main() ->
    register(observer, self()),
    ok = logger:remove_handler(default),
    Before = erlang:processes(),
    {ok, _} = application:ensure_all_started(lib),
    Started = notes(),
    io:format("started: ~0p~n", [Started]),
    R = receive {resources, M} -> M after 2000 -> error(no_resources) end,
    Holder = whereis(holder),
    Tables = [T || T <- ets:all(), ets:info(T, owner) =:= Holder],
    io:format("holder: its ETS tables ~B, rows ~0p~n", [length(Tables), gen_server:call(holder, count)]),

    [gen_server:cast(buffer, {write, integer_to_binary(N)}) || N <- lists:seq(1, 25)],
    io:format("buffer: 25 written, ~0p pending in its state~n", [gen_server:call(buffer, pending)]),

    %% The slow call is inside its bracket before the quick one is made, and
    %% the quick one waits in busy's mailbox before the stop: each is waited
    %% for, where fixed sleeps lost the race under all the gates at once.
    Self = self(),
    spawn(fun() -> Self ! {slow, catch gen_server:call(busy, slow, 120000)} end),
    Acquired = receive {note, <<"busy acquired">>} = A -> A after 10000 -> error(busy_not_acquired) end,
    spawn(fun() -> Self ! {quick, catch gen_server:call(busy, quick, 120000)} end),
    ok = queued(whereis(busy), 500),
    self() ! Acquired,
    io:format("before the stop: ~0p~n", [notes()]),
    #{unlinked := Spawned} = R,
    {group_leader, Leader} = process_info(Spawned, group_leader),
    io:format("the unlinked process's group leader is the application's master: ~0p~n",
              [Leader =:= application_controller:get_master(lib)]),

    T0 = erlang:monotonic_time(millisecond),
    ok = application:stop(lib),
    Took = erlang:monotonic_time(millisecond) - T0,
    io:format("application:stop took at least the slow worker's 200 ms shutdown: ~0p~n", [Took >= 200]),
    io:format("busy's callers: slow ~0p, quick ~0p~n", [caller(slow), caller(quick)]),
    io:format("during the stop, in order: ~0p~n", [notes_in_order()]),

    #{linked := Linked, unlinked := Unlinked, port := Port, listen := ListenPort,
      dets := DetsFile, served := Served, raw := Raw, dir := Dir} = R,
    io:format("holder's ETS tables gone: ~0p~n", [[ets:info(T) || T <- Tables] =:= [undefined || _ <- Tables]]),
    io:format("the linked process gone: ~0p; the unlinked one gone: ~0p~n",
              [not is_process_alive(Linked), not is_process_alive(Unlinked)]),
    io:format("the port closed: ~0p~n", [erlang:port_info(Port) =:= undefined]),
    io:format("the listening port free again: ~0p~n", [listen_again(ListenPort)]),
    io:format("the DETS row: ~0p~n", [dets_row(DetsFile)]),
    io:format("the delayed line on disk: through a file server ~0p, raw ~0p~n", [on_disk(Served), on_disk(Raw)]),
    Left = [P || P <- erlang:processes() -- Before, is_process_alive(P), P =/= Unlinked,
                 not kernels(P)],
    io:format("processes the application made still alive, but the unlinked one: ~0p~n", [length(Left)]),
    exit(Unlinked, kill),
    _ = file:del_dir_r(Dir),
    erlang:halt(0).

%% Polls until Pid has a message waiting, 10 s in all.
queued(_, 0) -> error(quick_not_queued);
queued(Pid, Tries) ->
    case process_info(Pid, message_queue_len) of
        {message_queue_len, N} when N > 0 -> ok;
        _ -> timer:sleep(20), queued(Pid, Tries - 1)
    end.

caller(Tag) ->
    receive {Tag, Answer} -> shape(Answer) after 2000 -> no_answer end.

shape({'EXIT', {Reason, {gen_server, call, _}}}) -> {exit, Reason};
shape(Other) -> Other.

listen_again(Port) ->
    case gen_tcp:listen(Port, [binary, {reuseaddr, false}]) of
        {ok, S} -> gen_tcp:close(S), true;
        {error, Why} -> Why
    end.

dets_row(File) ->
    {ok, T} = dets:open_file(probe_dets_again, [{file, File}, {repair, false}]),
    Row = dets:lookup(T, written),
    ok = dets:close(T),
    Row.

on_disk(File) ->
    case file:read_file_info(File) of
        {ok, Info} -> element(2, Info);
        Other -> Other
    end.

%% A process that is OTP's own, not the application's: `dets`'s server, which
%% the first `dets:open_file` starts under `kernel`.
kernels(P) ->
    case process_info(P, registered_name) of
        {registered_name, Name} -> lists:member(Name, [dets, dets_sup]);
        _ -> false
    end.

notes() ->
    timer:sleep(50),
    lists:sort(notes_in_order()).

notes_in_order() ->
    receive {note, Text} -> [Text | notes_in_order()] after 0 -> [] end.
