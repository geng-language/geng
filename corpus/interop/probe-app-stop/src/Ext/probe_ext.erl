-module(probe_ext).
-export([resources/2]).

%% What an `erlang` row can hand a server to keep, made in the server's own
%% process, as a row that opens a connection or a file would: a process it
%% links, one it does not, a port, a listening socket, a DETS table with a row
%% written, and two files with a line written through `delayed_write`, so that
%% the line is in a buffer and not yet on disk. It tells the driver's
%% `observer` what it made.
resources(Succeed, _Fail) ->
    Dir = filename:join(os:getenv("TMPDIR", "/tmp"), "geng-probe-app-stop-" ++ os:getpid()),
    ok = filelib:ensure_path(Dir),
    Linked = spawn_link(fun() -> receive never -> ok end end),
    Unlinked = spawn(fun() -> receive never -> ok end end),
    Port = open_port({spawn, "cat"}, [binary]),
    {ok, Listen} = gen_tcp:listen(0, [binary, {reuseaddr, false}]),
    {ok, ListenPort} = inet:port(Listen),
    DetsFile = filename:join(Dir, "table.dets"),
    _ = file:delete(DetsFile),
    {ok, Dets} = dets:open_file(probe_dets, [{file, DetsFile}]),
    ok = dets:insert(Dets, {written, 1}),
    Served = filename:join(Dir, "served.txt"),
    Raw = filename:join(Dir, "raw.txt"),
    {ok, ServedFd} = file:open(Served, [write, binary, {delayed_write, 1048576, 60000}]),
    ok = file:write(ServedFd, <<"a line in the buffer\n">>),
    {ok, RawFd} = file:open(Raw, [write, binary, raw, {delayed_write, 1048576, 60000}]),
    ok = file:write(RawFd, <<"a line in the buffer\n">>),
    observer ! {resources, #{linked => Linked, unlinked => Unlinked, port => Port,
                             listen => ListenPort, dets => DetsFile,
                             served => Served, raw => Raw, dir => Dir}},
    Succeed({resources, {Linked, Unlinked, Port, Listen, Dets, ServedFd, RawFd}}),
    none.
