%% `core`'s `erlang` extern rows, held to the calling convention D387 states.
%% `docs/m2-beam.md` §BM19.2.
%%
%% The implementations are in the `core` checkout, at
%% `vendor/gren-lang/core/src/Ext/geng_core_*.erl`, which is where `ffi.md` F1
%% puts them: ordinary Erlang modules compiled by `erlc`, with no preprocessing
%% and no magic header. `harness/beam.py` compiles them beside the runtime and
%% runs this.
%%
%% Nothing here is the runtime. An extern never names `geng_rt`: it is handed
%% an answer pair and, where its type says so, a Geng function to build the
%% value with and F4's `#{emit, close}` handle in place of a `Source`. That is
%% what makes these files testable without a compiler, which is what this is.

-module(geng_core_ext_rules).
-export([main/0, console/0]).

-define(ROWS, geng_core_ext_rules_rows).

row(Name, Expected, Fun) ->
    Got = (catch Fun()),
    {Ok, Bad} = get(?ROWS),
    case Got of
        Expected ->
            put(?ROWS, {Ok + 1, Bad}),
            io:format("ok   ~s~n", [Name]);
        _ ->
            put(?ROWS, {Ok, Bad + 1}),
            io:format("FAIL ~s~n     wanted ~p~n     got    ~p~n", [Name, Expected, Got])
    end.

%% A `Task` extern is a start function: its arity is its arguments, then
%% `Succeed` and `Fail`, and it answers a cancel `fun/0` or the atom `none`.
%% This calls one and reports what it did, so that a row states the whole
%% convention and not only the value.
start(Fun, Args) ->
    Self = self(),
    Ref = make_ref(),
    Succeed = fun(V) -> Self ! {Ref, ok, V}, ok end,
    Fail = fun(E) -> Self ! {Ref, error, E}, ok end,
    Cancel = apply(Fun, Args ++ [Succeed, Fail]),
    {Ref, Cancel}.

%% What it answered, within `Ms`, or `nothing`.
settled({Ref, _}, Ms) ->
    receive {Ref, Kind, V} -> {Kind, V} after Ms -> nothing end.

%% Run one to completion and answer the outcome.
call(Fun, Args) ->
    settled(start(Fun, Args), 5000).

%% ---- Console (portable-core.md P1, P9) ----------------------------------------

%% The bytes `console/0` writes, which `harness/beam.py` compares against what
%% it actually got: a combining mark, a two-byte character, an astral-plane
%% one, and a NUL, because a Geng `String` is a UTF-8 binary and the extern
%% writes one through rather than re-encoding it.
-define(CONSOLE_BYTES, <<"e", 16#CC, 16#81, " caf", 16#C3, 16#A9, " ",
                         16#F0, 16#9F, 16#99, 16#82, 0, "\n">>).

%% Run by `harness/beam.py` as a program of its own, because what is under test
%% is the bytes on the file descriptor.
console() ->
    geng_rt:setup_io(),
    {ok, {}} = call(fun geng_core_console:write/3, [?CONSOLE_BYTES]),
    halt(0).

console_rows() ->
    row("Console.write answers the empty record and has nothing to cancel",
        {{ok, {}}, none},
        fun() ->
            S = start(fun geng_core_console:write/3, [<<>>]),
            {settled(S, 1000), element(2, S)}
        end),
    row("Console.writeErr likewise",
        {{ok, {}}, none},
        fun() ->
            S = start(fun geng_core_console:writeErr/3, [<<>>]),
            {settled(S, 1000), element(2, S)}
        end).

%% ---- Time (m1b-extern.md §H8, m1b-source.md §SO15) -----------------------------

time_rows() ->
    %% D192 · a `Posix` is a Geng value, so the extern is handed the function
    %% that builds one and answers what that function returned.
    row("Time.now builds its answer with the function it was given, off the node's clock",
        ok,
        fun() ->
            Before = os:system_time(millisecond),
            {ok, {posix, Ms}} = call(fun geng_core_time:now/3, [fun(X) -> {posix, X} end]),
            After = os:system_time(millisecond),
            case Before =< Ms andalso Ms =< After of
                true -> ok;
                false -> {out_of_range, Before, Ms, After}
            end
        end),

    %% A `Duration` is a Geng value too, so `monotonic` is handed its builder,
    %% and its reading lies between two of the node's monotonic clock.
    row("Time.monotonic builds its answer with the function it was given, off the node's monotonic clock",
        ok,
        fun() ->
            Before = erlang:monotonic_time(millisecond),
            {ok, {duration, Ms}} = call(fun geng_core_time:monotonic/3, [fun(X) -> {duration, X} end]),
            After = erlang:monotonic_time(millisecond),
            case Before =< Ms andalso Ms =< After of
                true -> ok;
                false -> {out_of_range, Before, Ms, After}
            end
        end),

    %% Minutes east of UTC, which is `-getTimezoneOffset()`'s sign, a newline,
    %% and the zone's rules (docs/time-zones.md TZ4).
    row("Time.here starts with minutes east of UTC and a newline",
        {ok, <<(integer_to_binary(offset_minutes()))/binary, $\n>>},
        fun() ->
            {ok, {zone, Got}} = call(fun geng_core_time:here/3, [fun(X) -> {zone, X} end]),
            Head = hd(binary:split(Got, <<"\n">>)),
            {ok, <<Head/binary, $\n>>}
        end),

    row("Time.here's rules are the file TZ names under the zoneinfo tree",
        {ok, true},
        fun() ->
            true = os:putenv("TZ", "Europe/Oslo"),
            {ok, {zone, Got}} = call(fun geng_core_time:here/3, [fun(X) -> {zone, X} end]),
            true = os:unsetenv("TZ"),
            [_, Rules] = binary:split(Got, <<"\n">>),
            {ok, File} = file:read_file("/usr/share/zoneinfo/Europe/Oslo"),
            {ok, Rules =:= File}
        end),

    row("Time.here's rules for a TZ that names no file are that TZ as a rule",
        {ok, <<"rule <+05>-5">>},
        fun() ->
            true = os:putenv("TZ", "<+05>-5"),
            {ok, {zone, Got}} = call(fun geng_core_time:here/3, [fun(X) -> {zone, X} end]),
            true = os:unsetenv("TZ"),
            [_, Rules] = binary:split(Got, <<"\n">>),
            {ok, Rules}
        end),

    row("Time.here's rules for an empty TZ are UTC's",
        {ok, <<"rule UTC0">>},
        fun() ->
            true = os:putenv("TZ", ""),
            {ok, {zone, Got}} = call(fun geng_core_time:here/3, [fun(X) -> {zone, X} end]),
            true = os:unsetenv("TZ"),
            [_, Rules] = binary:split(Got, <<"\n">>),
            {ok, Rules}
        end),

    row("Time.getZoneName answers TZ when the environment sets one",
        {ok, {name, <<"Europe/Oslo">>}},
        fun() ->
            true = os:putenv("TZ", "Europe/Oslo"),
            R = call(fun geng_core_time:getZoneName/4,
                     [fun(N) -> {name, N} end, fun(O) -> {offset, O} end]),
            true = os:unsetenv("TZ"),
            R
        end),

    %% POSIX lets `TZ` carry a leading colon and means the same zone by it.
    row("Time.getZoneName strips TZ's optional leading colon",
        {ok, {name, <<"Europe/Oslo">>}},
        fun() ->
            true = os:putenv("TZ", ":Europe/Oslo"),
            R = call(fun geng_core_time:getZoneName/4,
                     [fun(N) -> {name, N} end, fun(O) -> {offset, O} end]),
            true = os:unsetenv("TZ"),
            R
        end),

    %% With no `TZ`, the *host* is asked -- `/etc/localtime`'s symlink into the
    %% zoneinfo tree, then `/etc/timezone` -- which is where
    %% `Intl.DateTimeFormat().resolvedOptions().timeZone` reads on the other
    %% backend. So this row cannot state which of the two it gets, because that
    %% is the host's to decide and `accept/core-time` runs on both kinds. What
    %% it states is that each answer is well formed: a name is a zone and not a
    %% path, and the fallback's sign is the opposite of `here`'s, which is what
    %% `ZoneName`'s documentation says.
    row("Time.getZoneName asks the host when TZ is unset, and either answer is well formed",
        true,
        fun() ->
            true = os:unsetenv("TZ"),
            case call(fun geng_core_time:getZoneName/4,
                      [fun(N) -> {name, N} end, fun(O) -> {offset, O} end]) of
                {ok, {name, N}} ->
                    is_binary(N) andalso byte_size(N) > 0 andalso binary:at(N, 0) =/= $/;
                {ok, {offset, O}} ->
                    O =:= -offset_minutes()
            end
        end),

    %% F4 · the extern is handed the two things it may do to a source, and not
    %% the source. `every` answers a `Handle`, which `cancel` takes.
    row("Time.every emits through the handle it was given, and cancel stops it",
        {ticked, stopped},
        fun() ->
            Self = self(),
            Handle = #{emit => fun(V) -> Self ! {tick, V}, ok end,
                       close => fun() -> ok end},
            {ok, H} = call(fun geng_core_time:every/5,
                           [5.0, Handle, fun(Ms) -> {at, Ms} end]),
            Ticked = receive {tick, {at, _}} -> ticked after 1000 -> no_tick end,
            {ok, {}} = call(fun geng_core_time:cancel/3, [H]),
            timer:sleep(30),
            _ = flush_ticks(),
            Stopped = receive {tick, _} -> still_ticking after 30 -> stopped end,
            {Ticked, Stopped}
        end),

    %% D430 · a source ends with its tree's root, and `emit` then answers
    %% `closed`: the ticker ends there rather than ticking for ever into it.
    row("Time.every's ticker ends when emit answers closed",
        {3, false},
        fun() ->
            Self = self(),
            Counter = counters:new(1, []),
            Handle = #{emit => fun(_) ->
                                   counters:add(Counter, 1, 1),
                                   case counters:get(Counter, 1) >= 3 of
                                       true -> closed;
                                       false -> Self ! tick, ok
                                   end
                               end,
                       close => fun() -> ok end},
            {ok, H} = call(fun geng_core_time:every/5, [5.0, Handle, fun(Ms) -> Ms end]),
            %% Waited for rather than slept on: a fixed 100 ms was too short for
            %% three 5 ms ticks under the gates' load (2026-09-24).
            Ref = erlang:monitor(process, H),
            receive {'DOWN', Ref, process, H, _} -> ok after 5000 -> ok end,
            {counters:get(Counter, 1), is_process_alive(H)}
        end).

flush_ticks() ->
    receive {tick, _} -> flush_ticks() after 0 -> ok end.

offset_minutes() ->
    Local = calendar:datetime_to_gregorian_seconds(calendar:local_time()),
    Utc = calendar:datetime_to_gregorian_seconds(calendar:universal_time()),
    (Local - Utc) div 60.

%% ---- Process (§E18.4's three completions, and §E18.5's cancel) ------------------

process_rows() ->
    %% D754 · a count that grows with the work done, built by the function it
    %% was given (geng-lang m3-cost.md).
    row("Process.work answers the reductions so far, growing with the work done",
        ok,
        fun() ->
            {ok, {work, A}} = call(fun geng_core_process:work/3, [fun(X) -> {work, X} end]),
            _ = lists:foldl(fun(X, Acc) -> X + Acc end, 0, lists:seq(1, 100000)),
            {ok, {work, B}} = call(fun geng_core_process:work/3, [fun(X) -> {work, X} end]),
            case erlang:is_integer(A) andalso B - A >= 100000 of
                true -> ok;
                false -> {not_growing, A, B}
            end
        end),

    row("Process.sleep answers later, not at once",
        {nothing, {ok, {}}},
        fun() ->
            S = start(fun geng_core_process:sleep/3, [30.0]),
            {settled(S, 0), settled(S, 1000)}
        end),

    %% The one extern in `core` that returns a cancel function. A cancelled
    %% sleep never answers, and §E18.4's rule that a late answer is dropped is
    %% the scheduler's half of the same thing.
    row("Process.sleep answers a cancel function, and a cancelled sleep never answers",
        {true, nothing},
        fun() ->
            {Ref, Cancel} = start(fun geng_core_process:sleep/3, [30.0]),
            Yes = is_function(Cancel, 0),
            Cancel(),
            {Yes, settled({Ref, Cancel}, 200)}
        end),

    %% A1 · a `Float` may be a sentinel, and a sleep of infinity is one that
    %% never answers.
    row("Process.sleep of infinity never answers",
        nothing,
        fun() -> settled(start(fun geng_core_process:sleep/3, [infinity]), 100) end).

%% ---- Random and Bytes -----------------------------------------------------------

other_rows() ->
    %% D194 · a Geng function crosses as a plain n-ary fun, so the two words
    %% are one call.
    row("Random.entropy answers two whole 32-bit words",
        ok,
        fun() ->
            {ok, {seed, A, B}} = call(fun geng_core_random:entropy/3,
                                      [fun(X, Y) -> {seed, X, Y} end]),
            case is_integer(A) andalso is_integer(B)
                 andalso A >= 0 andalso A < 4294967296
                 andalso B >= 0 andalso B < 4294967296 of
                true -> ok;
                false -> {not_words, A, B}
            end
        end),

    row("Bytes.hostEndianness reads the order out of a buffer",
        {ok, case <<1:32/native>> of <<1, 0, 0, 0>> -> le; _ -> be end},
        fun() -> call(fun geng_core_bytes:hostEndianness/4, [le, be]) end).

%% ---- the run ---------------------------------------------------------------------

main() ->
    io:format("core's erlang extern rows, on OTP ~s~n", [erlang:system_info(otp_release)]),
    put(?ROWS, {0, 0}),
    console_rows(),
    time_rows(),
    process_rows(),
    other_rows(),
    {Ok, Bad} = get(?ROWS),
    io:format("~n~p rows: ~p held, ~p failed~n", [Ok + Bad, Ok, Bad]),
    halt(case Bad of 0 -> 0; _ -> 1 end).
