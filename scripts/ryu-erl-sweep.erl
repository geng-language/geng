#!/usr/bin/env escript
%%! -noshell
%%
%% One half of `scripts/ryu-erl-sweep.py`: Erlang's own shortest-round-trip
%% renderer over the driver's vectors. `docs/m1b-ryu.md` §Y15.
%%
%%   escript ryu-erl-sweep.erl <vectors.bin> <out.txt>
%%
%% `vectors.bin` is 8 bytes per value, big-endian IEEE 754 -- which is what
%% `<<F:64/float>>` reads, so there is no decoding here to get wrong. Every
%% value is finite: a BEAM float cannot be a NaN or an infinity (`arithmetic.md`),
%% so the driver never writes one and the catch-all clause below says so rather
%% than crashing in a way that looks like a bug in the renderer.
%%
%% `float_to_binary(F, [short])` is OTP 24+'s shortest round trip and is what
%% `representation.md` R5 names as Erlang's half of "the runtimes agree on
%% digits". It is the only thing this file measures; the comparison is the
%% driver's, so that both sides are normalised by one piece of code.

main([In, Out]) ->
    {ok, Bin} = file:read_file(In),
    {ok, Fd} = file:open(Out, [write, raw, binary, {delayed_write, 4194304, 2000}]),
    walk(Bin, Fd, 0),
    ok = file:close(Fd);
main(_) ->
    io:format(standard_error, "usage: ryu-erl-sweep.erl <vectors.bin> <out.txt>~n", []),
    halt(2).

walk(<<F:64/float, Rest/binary>>, Fd, N) ->
    ok = file:write(Fd, [float_to_binary(F, [short]), $\n]),
    walk(Rest, Fd, N + 1);
walk(<<>>, _Fd, _N) ->
    ok;
walk(<<Bits:64, _/binary>>, _Fd, N) ->
    io:format(standard_error,
              "value ~p (0x~16.16.0b) is not a BEAM float~n", [N, Bits]),
    halt(3).
