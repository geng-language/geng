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
    Dir = filename:dirname(Oracle),
    Oracle1 = fun(F) -> [binary_to_integer(L, 16) || L <- lines(Dir ++ "/j." ++ atom_to_list(F))] end,
    [agree('core@Math@Fdlibm', F, Xs, Oracle1(F)) || F <- [log10, atan, asin, acos, sin, cos, tan]],
    Rs = [geng_prim:f64_from_bits(binary_to_integer(L, 16)) || L <- lines(Dir ++ "/reduction.txt")],
    [agree('core@Math@Fdlibm', F, Rs, [binary_to_integer(L, 16) || L <- lines(Dir ++ "/jr." ++ atom_to_list(F))])
     || F <- [sin, cos, tan]],
    Pairs = [[geng_prim:f64_from_bits(binary_to_integer(W, 16)) || W <- binary:split(L, <<" ">>)]
             || L <- lines(Dir ++ "/binary.txt")],
    agree('core@Math@Fdlibm', atan2, Pairs, Oracle1(atan2)),
    %% §FD13: Float's ^, which is Basics.powFloat
    agree('core@Basics', powFloat, Pairs, Oracle1(pow)),
    PowEdges = [[geng_prim:f64_from_bits(binary_to_integer(W, 16)) || W <- binary:split(L, <<" ">>)]
                || L <- lines(Dir ++ "/powedges.txt")],
    agree('core@Basics', powFloat, PowEdges, [binary_to_integer(L, 16) || L <- lines(Dir ++ "/jp.pow")]),
    Ys = [I / 7 + 0.001 || I <- lists:seq(1, 1000000)],
    io:format("OTP ~s~n", [erlang:system_info(otp_release)]),
    H = bench("math:log", fun math:log/1, Ys),
    G = bench("Geng log, as compiled", fun 'app@Fdlibm':log/1, Ys),
    W = bench("Geng log, words by binary syntax", fun 'app@FdlibmWords':log/1, Ys),
    C = bench("core's Math.Fdlibm.log, D391's words", fun 'core@Math@Fdlibm':log/1, Ys),
    Hand = bench("e_log.c by hand in Erlang", fun hand_log:log/1, Ys),
    %% §FD11: every function `core` has ported, against `math`'s, over inputs
    %% inside each one's domain.
    Zs = [(I rem 2000) / 1000 - 1.0 || I <- lists:seq(1, 1000000)],
    M = 'core@Math@Fdlibm',
    Ratios = [begin
                  Hn = bench("math:" ++ N, Hf, In),
                  Cn = bench("core's " ++ N, Cf, In),
                  io_lib:format("~s ~.1fx", [N, Cn / Hn])
              end
              || {N, Hf, Cf, In} <- [{"atan", fun math:atan/1, fun M:atan/1, Ys},
                                     {"asin", fun math:asin/1, fun M:asin/1, Zs},
                                     {"acos", fun math:acos/1, fun M:acos/1, Zs},
                                     {"atan2", fun(Y) -> math:atan2(Y, 1.5) end, fun(Y) -> M:atan2(Y, 1.5) end, Ys},
                                     {"log10", fun math:log10/1, fun M:log10/1, Ys},
                                     {"sin", fun math:sin/1, fun M:sin/1, Ys},
                                     {"cos", fun math:cos/1, fun M:cos/1, Ys},
                                     {"tan", fun math:tan/1, fun M:tan/1, Ys},
                                     {"pow", fun(Y) -> math:pow(Y, 1.7) end, fun(Y) -> 'core@Basics':powFloat(Y, 1.7) end, Ys}]],
    io:format("~s~n", [lists:join("; ", Ratios)]),
    io:format("as compiled: ~.1fx the host; with a word primitive: ~.1fx; core: ~.1fx; by hand: ~.1fx~n", [G / H, W / H, C / H, Hand / H]).

agree(M, F, Xs, Want) ->
    Got = [geng_prim:f64_bits(if is_list(X) -> apply(M, F, X); true -> M:F(X) end) || X <- Xs],
    Bits = length([x || {G, W} <- lists:zip(Got, Want), G =/= W]),
    Value = length([x || {G, W} <- lists:zip(Got, Want), G =/= W, not (nan(G) andalso nan(W))]),
    io:format("~s:~s, ~p inputs: ~p differ in bits, ~p differ beyond a NaN's sign~n", [M, F, length(Xs), Bits, Value]).

nan(B) -> (B bsr 52) band 16#7FF =:= 16#7FF andalso B band (1 bsl 52 - 1) =/= 0.
lines(F) -> {ok, B} = file:read_file(F), binary:split(B, <<"\n">>, [global, trim_all]).

%% Each timing runs in a process of its own, holding only its inputs: the
%% agreement checks above keep close to a million inputs alive in this one,
%% and every collection there would copy them, which doubled some rows (§FD13).
bench(Name, F, Ys) ->
    Self = self(),
    {Pid, Ref} = spawn_monitor(fun() ->
        Self ! {self(), lists:min([begin {T, _} = timer:tc(fun() -> loop(F, Ys, 0.0) end), T end || _ <- lists:seq(1, 7)])}
    end),
    Best = receive {Pid, B} -> B end,
    receive {'DOWN', Ref, process, Pid, _} -> ok end,
    Ns = Best * 1000 / length(Ys),
    io:format("~-40s ~7.1f ns~n", [Name, Ns]),
    Ns.

loop(_, [], Acc) -> Acc;
loop(F, [Y | Ys], Acc) -> loop(F, Ys, Acc + F(Y)).
