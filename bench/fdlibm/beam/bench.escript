#!/usr/bin/env escript
%%! -pa app.ebin -pa .
%% §FD3: the `beam` build of the Geng `log` prototype, against StrictMath's
%% bits and against `math:log`. Run from bench/fdlibm/beam after `geng make`.
%% Inputs go through `geng_prim:f64_from_bits`, so a NaN or an infinity is the
%% atom the backend represents it by (warts.md A1) rather than a crash.
-mode(compile).

main([Inputs, Oracle]) ->
    Xs = [geng_prim:f64_from_bits(binary_to_integer(L, 16)) || L <- lines(Inputs)],
    Want = [binary_to_integer(L, 16) || L <- lines(Oracle)],
    [agree(M, log, Xs, Want) || M <- ['app@Fdlibm', 'app@FdlibmWords', 'core@Math@Fdlibm']],
    agree('core@Math@Fdlibm', log10, Xs, [binary_to_integer(L, 16) || L <- lines(filename:dirname(Oracle) ++ "/j.log10")]),
    Ys = [I / 7 + 0.001 || I <- lists:seq(1, 1000000)],
    io:format("OTP ~s~n", [erlang:system_info(otp_release)]),
    H = bench("math:log", fun math:log/1, Ys),
    G = bench("Geng log, as compiled", fun 'app@Fdlibm':log/1, Ys),
    W = bench("Geng log, words by binary syntax", fun 'app@FdlibmWords':log/1, Ys),
    C = bench("core's Math.Fdlibm.log, D391's words", fun 'core@Math@Fdlibm':log/1, Ys),
    Hand = bench("e_log.c by hand in Erlang", fun hand_log:log/1, Ys),
    io:format("as compiled: ~.1fx the host; with a word primitive: ~.1fx; core: ~.1fx; by hand: ~.1fx~n", [G / H, W / H, C / H, Hand / H]).

agree(M, F, Xs, Want) ->
    Got = [geng_prim:f64_bits(M:F(X)) || X <- Xs],
    Bits = length([x || {G, W} <- lists:zip(Got, Want), G =/= W]),
    Value = length([x || {G, W} <- lists:zip(Got, Want), G =/= W, not (nan(G) andalso nan(W))]),
    io:format("~s:~s, ~p inputs: ~p differ in bits, ~p differ beyond a NaN's sign~n", [M, F, length(Xs), Bits, Value]).

nan(B) -> (B bsr 52) band 16#7FF =:= 16#7FF andalso B band (1 bsl 52 - 1) =/= 0.
lines(F) -> {ok, B} = file:read_file(F), binary:split(B, <<"\n">>, [global, trim_all]).

bench(Name, F, Ys) ->
    Best = lists:min([begin {T, _} = timer:tc(fun() -> loop(F, Ys, 0.0) end), T end || _ <- lists:seq(1, 7)]),
    Ns = Best * 1000 / length(Ys),
    io:format("~-40s ~7.1f ns~n", [Name, Ns]),
    Ns.

loop(_, [], Acc) -> Acc;
loop(F, [Y | Ys], Acc) -> loop(F, Ys, Acc + F(Y)).
