%% `Beam.Terminal`'s externs (geng-lang docs/m4-terminal.md §TU17, Dgmk117):
%% the program's own terminal, standard input and output, made raw and put
%% back, as the BEAM's own TUI libraries do it (§TU16.3).
%%
%% Raw is OTP 28's `shell:start_interactive({noshell, raw})`, and then `stty
%% raw -echo -iexten` on the terminal, named through `/proc/<pid>/fd/0`, since
%% OTP leaves `isig` and `iexten` on, and Ctrl-C would be a signal rather than
%% a byte, Ctrl-V and Ctrl-O the terminal driver's (§TU16.2;
%% `os:cmd`'s child has no controlling terminal, so `/dev/tty` cannot be
%% used). Before OTP 28 the call answers `ok` and does nothing a program could
%% read (§TU16.1), so the release is read, and below 28 `make_raw` fails with
%% the reason. Where `/proc/<pid>/fd/0` is missing, as on macOS, the `stty`
%% step is left out and `isig` stays on.
%%
%% The VM puts the terminal's modes back itself at every ending measured,
%% `SIGKILL` included (§TU16.2). What it cannot do is write the program's
%% restore bytes: `restore_now/0` writes them, and puts the modes back for the
%% endings that do not end the VM at once. It is called
%%
%%   - by `geng_rt`'s ending hook (`geng_rt:ending/0`), when `main` completes
%%     or crashes and before `Beam.exitWithCode` halts;
%%   - from this module's handler in `erl_signal_server` at `SIGTERM`,
%%     which OTP's own handler, after this one, then ends the program at, as
%%     it always does (`init:stop()`);
%%   - at `SIGHUP` and `SIGQUIT` while the terminal is raw, which an escript
%%     leaves at their defaults otherwise: they are handled only while raw,
%%     and raised again, at their defaults, after the restore, so the program
%%     ends by the signal as it would have;
%%   - and at `SIGTSTP` while raw, before the process stops itself; when it
%%     is continued, the terminal is made raw again (`suspend`'s comment says
%%     how, past OTP's own `SIGCONT`).
%%
%% `SIGINT` is the VM's (its `BREAK` handling) and cannot be handled here; a
%% Ctrl-C typed while raw is a byte and sends none (Dgmk117's Q10).
%%
%% The state is in a public ETS table, owned by a process of this module's
%% that does nothing else, so that a signal handler and the ending hook can
%% read it from any process.

-module(geng_beam_terminal).
-behaviour(gen_event).

-export([is_terminal/2, size/2, make_raw/2, restore/2, set_restore_bytes/3, suspend/2,
         listen_resize/4, listen_input/4, stop/3]).
-export([restore_now/0]).
-export([init/1, handle_event/2, handle_call/2, handle_info/2, terminate/2, code_change/3]).

-define(TABLE, geng_beam_terminal).

%% --- the state -------------------------------------------------------------

table() ->
    case ets:whereis(?TABLE) of
        undefined ->
            Self = self(),
            Ref = make_ref(),
            spawn(fun() ->
                _ = (catch ets:new(?TABLE, [named_table, public, set])),
                Self ! Ref,
                receive never -> ok end
            end),
            receive Ref -> ok end;
        _ ->
            ok
    end.

lookup(Key, Default) ->
    case ets:whereis(?TABLE) of
        undefined ->
            Default;
        _ ->
            case ets:lookup(?TABLE, Key) of
                [{_, Value}] -> Value;
                [] -> Default
            end
    end.

store(Key, Value) -> ets:insert(?TABLE, {Key, Value}).

%% --- the terminal ----------------------------------------------------------

is_terminal(Succeed, _Fail) ->
    Options = try io:getopts(standard_io) catch _:_ -> [] end,
    Is = is_list(Options)
        andalso proplists:get_value(stdin, Options, false) =:= true
        andalso proplists:get_value(stdout, Options, false) =:= true,
    Succeed(case Is of true -> 1; false -> 0 end),
    none.

packed_size() ->
    dimension(catch io:columns(standard_io)) * 65536 + dimension(catch io:rows(standard_io)).

dimension({ok, N}) when is_integer(N), N > 0, N < 32768 -> N;
dimension(_) -> 0.

size(Succeed, _Fail) ->
    Succeed(packed_size()),
    none.

release() ->
    case string:to_integer(erlang:system_info(otp_release)) of
        {N, _} when is_integer(N) -> N;
        _ -> 0
    end.

%% The terminal by a path a child of `os:cmd` can open, or `none`. Not
%% `filelib:is_file/1`, which answers `false` for a device.
device() ->
    Path = "/proc/" ++ os:getpid() ++ "/fd/0",
    case file:read_file_info(Path) of
        {ok, _} -> Path;
        {error, _} -> none
    end.

stty(none, _Args) -> "";
stty(Device, Args) -> os:cmd("stty -F " ++ Device ++ " " ++ Args ++ " 2>/dev/null").

make_raw(Succeed, Fail) ->
    case release() of
        N when N < 28 ->
            Fail(<<"a raw terminal needs Erlang/OTP 28 or later, and this is OTP ",
                   (list_to_binary(erlang:system_info(otp_release)))/binary>>);
        _ ->
            table(),
            case raw_on() of
                ok ->
                    store(raw, true),
                    handle_signals(),
                    geng_rt:on_ending(fun ?MODULE:restore_now/0),
                    Succeed(#{});
                {error, Reason} ->
                    Fail(iolist_to_binary(io_lib:format("the terminal would not be made raw: ~p", [Reason])))
            end
    end,
    none.

%% OTP's raw mode, then `stty`'s, then the signals only a raw terminal takes.
raw_on() ->
    case shell:start_interactive({noshell, raw}) of
        ok ->
            _ = stty(device(), "raw -echo -iexten"),
            [os:set_signal(S, handle) || S <- [sighup, sigquit, sigtstp, sigcont]],
            ok;
        {error, _} = Error ->
            Error
    end.

%% Puts the modes back as `make_raw` found them, and `SIGHUP`, `SIGQUIT` and
%% `SIGTSTP` at their defaults again. OTP's cooked mode sets the whole of the
%% terminal's modes it read when it started, `stty`'s changes too (measured:
%% `isig`, `iexten`, `ixon`, `icrnl` and `opost` all back), so nothing of
%% `stty`'s is kept to undo.
modes_back() ->
    _ = (catch shell:start_interactive({noshell, cooked})),
    [os:set_signal(S, default) || S <- [sighup, sigquit, sigtstp]],
    ok.

restore(Succeed, _Fail) ->
    case lookup(raw, false) of
        true ->
            store(raw, false),
            modes_back();
        false ->
            ok
    end,
    Succeed(#{}),
    none.

set_restore_bytes(Bytes, Succeed, _Fail) ->
    table(),
    store(restore, Bytes),
    handle_signals(),
    geng_rt:on_ending(fun ?MODULE:restore_now/0),
    Succeed(#{}),
    none.

%% Writes the restore bytes and puts the modes back. Safe to call more than
%% once, and from any process.
restore_now() ->
    case still_there() of
        true ->
            case lookup(restore, <<>>) of
                <<>> -> ok;
                Bytes -> _ = (catch io:put_chars(standard_io, Bytes)), ok
            end,
            case lookup(raw, false) of
                true -> modes_back();
                false -> ok
            end;
        false ->
            ok
    end.

%% Whether the terminal is still there to be written to. After a hangup, a
%% closed window or a dropped connection, it is not, and the bytes or the
%% modes sent through `prim_tty` then fail its writer, which stops `kernel`
%% and halts the VM with a crash dump in the working directory (§TU32). `stty`
%% fails on a terminal that has hung up. Where `/proc/<pid>/fd/0` is missing,
%% as on macOS, it cannot be asked, and is taken to be there.
still_there() ->
    case device() of
        none -> true;
        Device -> os:cmd("stty -F " ++ Device ++ " -g >/dev/null 2>&1 && echo there") =:= "there\n"
    end.

%% Restore, stop the whole process as `SIGTSTP`'s default would, and when it
%% is continued make the terminal raw again if it was.
%%
%% The terminal is made raw again by this module's handler, not here: at
%% `SIGCONT` OTP's own handler, after this one, asks `user_drv` to set
%% `prim_tty`'s modes again, which turns `isig` back on, and a `stty` from
%% here could come before that or after. So the handler, at `SIGCONT`, queues
%% an event of its own to `erl_signal_server`, which is handled after OTP's
%% has sent its message; it then makes the terminal raw from the same
%% process, and its call reaches `user_drv` after that message. `suspend`
%% waits to be told, so that the program reads a raw terminal when it is
%% answered; 2 s at the most, past which it answers anyway.
suspend(Succeed, _Fail) ->
    Ref = make_ref(),
    store(waiting, {self(), Ref}),
    stop_self(),
    receive Ref -> ok after 2000 -> ok end,
    Succeed(#{}),
    none.

%% The restore, and the whole process stopped, as `SIGTSTP`'s default would.
%% It answers when the process is continued.
stop_self() ->
    restore_now(),
    store(stopped, lookup(raw, false)),
    _ = os:cmd("kill -STOP " ++ os:getpid()),
    ok.

%% At the event queued at `SIGCONT`: raw again if it was when it stopped,
%% and `suspend`, if it is waiting, told.
continued() ->
    case lookup(stopped, false) of
        true -> store(stopped, false), _ = raw_on(), ok;
        false -> ok
    end,
    case lookup(waiting, none) of
        {Pid, Ref} -> store(waiting, none), Pid ! Ref, ok;
        none -> ok
    end.

%% --- signals ---------------------------------------------------------------

%% This module's handler, added once, ahead of OTP's own: `gen_event` calls
%% the handler added last first, so the restore is written before OTP's ends
%% the program.
handle_signals() ->
    Handlers = gen_event:which_handlers(erl_signal_server),
    case lists:member(?MODULE, Handlers) of
        true -> ok;
        false -> ok = gen_event:add_handler(erl_signal_server, ?MODULE, [])
    end.

%% A listener is a process that is sent `resize` or that reads; `stop/3`
%% ends it.
listen_resize(Source, Build, Succeed, _Fail) ->
    table(),
    #{emit := Emit} = Source,
    Pid = spawn(fun() -> resizes(Emit, Build) end),
    store({resize, Pid}, true),
    os:set_signal(sigwinch, handle),
    handle_signals(),
    Succeed(Pid),
    none.

resizes(Emit, Build) ->
    receive
        stop ->
            ets:delete(?TABLE, {resize, self()});
        resize ->
            case Emit(Build(packed_size())) of
                closed -> ets:delete(?TABLE, {resize, self()});
                _ -> resizes(Emit, Build)
            end
    end.

%% Reads standard input as it comes, each read the bytes that were there, and
%% emits them until the source closes, the input ends or the listener is
%% stopped.
listen_input(Source, Build, Succeed, _Fail) ->
    #{emit := Emit} = Source,
    Pid = spawn(fun() -> reads(Emit, Build) end),
    Succeed(Pid),
    none.

reads(Emit, Build) ->
    case io:get_chars(standard_io, "", 1024) of
        eof ->
            ok;
        {error, _} ->
            ok;
        Chars ->
            Bytes = case unicode:characters_to_binary(Chars) of
                B when is_binary(B) -> B;
                _ -> iolist_to_binary(Chars)
            end,
            case Emit(Build(Bytes)) of
                closed -> ok;
                _ -> reads(Emit, Build)
            end
    end.

stop(Pid, Succeed, _Fail) ->
    exit(Pid, kill),
    _ = (catch ets:delete(?TABLE, {resize, Pid})),
    Succeed(#{}),
    none.

%% --- the handler in `erl_signal_server` ------------------------------------

init(_) -> {ok, []}.

handle_event(sigwinch, State) ->
    [Pid ! resize || [Pid] <- ets:match(?TABLE, {{resize, '$1'}, true})],
    {ok, State};
handle_event(sigterm, State) ->
    restore_now(),
    {ok, State};
handle_event(Signal, State) when Signal =:= sighup; Signal =:= sigquit ->
    restore_now(),
    os:set_signal(Signal, default),
    _ = os:cmd("kill -" ++ name(Signal) ++ " " ++ os:getpid()),
    {ok, State};
handle_event(sigtstp, State) ->
    stop_self(),
    {ok, State};
handle_event(sigcont, State) ->
    gen_event:notify(erl_signal_server, {?MODULE, continued}),
    {ok, State};
handle_event({?MODULE, continued}, State) ->
    continued(),
    {ok, State};
handle_event(_, State) ->
    {ok, State}.

name(sighup) -> "HUP";
name(sigquit) -> "QUIT".

handle_call(_, State) -> {ok, ok, State}.
handle_info(_, State) -> {ok, State}.
terminate(_, _) -> ok.
code_change(_, State, _) -> {ok, State}.
