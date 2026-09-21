%% §FD3: `e_log.c` transliterated by hand into Erlang, words through binary
%% syntax -- the floor a Geng port could reach on the BEAM, which separates what
%% fdlibm costs there from what the emitted Erlang adds. Finite positive normal
%% and subnormal inputs only; the special cases are not what is being timed.
-module(hand_log).
-export([log/1]).
-define(LN2_HI, 6.93147180369123816490e-01).
-define(LN2_LO, 1.90821492927058770002e-10).
-define(TWO54, 1.80143985094819840000e+16).

hi(X) -> <<H:32/signed, _:32>> = <<X/float>>, H.
set_hi(X, H) -> <<_:32, L:32>> = <<X/float>>, <<Y/float>> = <<H:32, L:32>>, Y.

log(X0) ->
    Hx0 = hi(X0),
    if Hx0 < 16#00100000 -> X = X0 * ?TWO54, normal(hi(X), X, -54);
       true -> normal(Hx0, X0, 0)
    end.

normal(Hx0, X0, K0) ->
    Hx = Hx0 band 16#000FFFFF,
    I = (Hx + 16#95F64) band 16#00100000,
    X = set_hi(X0, Hx bor (I bxor 16#3FF00000)),
    K = K0 + ((Hx0 bsr 20) - 1023) + (I bsr 20),
    F = X - 1.0,
    Dk = float(K),
    case (16#000FFFFF band (2 + Hx)) < 3 of
        true ->
            if F == 0.0, K == 0 -> 0.0;
               F == 0.0 -> Dk * ?LN2_HI + Dk * ?LN2_LO;
               true ->
                   R = F * F * (0.5 - 0.33333333333333333 * F),
                   if K == 0 -> F - R; true -> Dk * ?LN2_HI - ((R - Dk * ?LN2_LO) - F) end
            end;
        false ->
            S = F / (2.0 + F), Z = S * S, W = Z * Z,
            T1 = W * (3.999999999940941908e-01 + W * (2.222219843214978396e-01 + W * 1.531383769920937332e-01)),
            T2 = Z * (6.666666666666735130e-01 + W * (2.857142874366239149e-01 + W * (1.818357216161805012e-01 + W * 1.479819860511658591e-01))),
            R = T2 + T1,
            Ij = (Hx - 16#6147A) bor (16#6B851 - Hx),
            if Ij > 0 ->
                   Hfsq = 0.5 * F * F,
                   if K == 0 -> F - (Hfsq - S * (Hfsq + R));
                      true -> Dk * ?LN2_HI - ((Hfsq - (S * (Hfsq + R) + Dk * ?LN2_LO)) - F) end;
               K == 0 -> F - S * (F - R);
               true -> Dk * ?LN2_HI - ((S * (F - R) - Dk * ?LN2_LO) - F)
            end
    end.
