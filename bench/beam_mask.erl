%% O5 · What does D2's 32-bit masking cost on the BEAM?
%%
%% D2 makes Geng's `Int` a 32-bit wrapping machine word. Erlang integers are
%% arbitrary precision, so every Int operation must be followed by a wrap to
%% signed 32 bits. DESIGN.md §3.1 calls this "the one real price" of D2 and
%% asks for a number before the decision is final.
%%
%% Baseline is idiomatic Erlang integer arithmetic on fixnum-range values —
%% i.e. what a hand-written Erlang program would cost. The masked variants are
%% what a Geng-on-BEAM backend would emit.

-module(beam_mask).
-export([main/0]).

%% Branchless wrap to signed 32-bit, two spellings.
%%   v1: band, band, bsl, sub   (4 ops)
%%   v2: add, band, sub         (3 ops)
-define(W32A(X), (((X) band 16#FFFFFFFF) - (((X) band 16#80000000) bsl 1))).
-define(W32B(X), ((((X) + 16#80000000) band 16#FFFFFFFF) - 16#80000000)).

-define(N, 30000000).
-define(REPS, 5).

%% ---- additive loop: values stay in fixnum range, so the mask is pure overhead

add_plain(0, A) -> A;
add_plain(N, A) -> add_plain(N - 1, A + N).

add_maskA(0, A) -> A;
add_maskA(N, A) -> add_maskA(N - 1, ?W32A(A + N)).

add_maskB(0, A) -> A;
add_maskB(N, A) -> add_maskB(N - 1, ?W32B(A + N)).

%% ---- multiplicative loop (LCG): unmasked this grows an unbounded bignum, so
%% ---- the honest baseline is what an Erlang programmer writes instead: `rem`.

mul_rem(0, A) -> A;
mul_rem(N, A) -> mul_rem(N - 1, (A * 1103515245 + 12345) rem 2147483648).

mul_maskB(0, A) -> A;
mul_maskB(N, A) -> mul_maskB(N - 1, ?W32B(A * 1103515245 + 12345)).

%% ---- mask coalescing: three operations in one expression, masked after each
%% ---- vs masked once at the end. Intermediates cannot leave fixnum range here,
%% ---- so the end result is identical and only the mask count differs.

coal_each(0, A) -> A;
coal_each(N, A) ->
    X = ?W32B(A + N),
    Y = ?W32B(X * 3),
    Z = ?W32B(Y - 7),
    coal_each(N - 1, Z).

coal_once(0, A) -> A;
coal_once(N, A) ->
    coal_once(N - 1, ?W32B((A + N) * 3 - 7)).

%% ---- realistic mix: a record built and matched, two arithmetic ops per
%% ---- iteration. This is what Gren-shaped code actually looks like, and it is
%% ---- the ratio that matters for the decision, not the bare integer loop.

mix_plain(0, A) -> A;
mix_plain(N, A) ->
    P = {point, A + N, A - N},
    {point, X, Y} = P,
    mix_plain(N - 1, X + Y).

mix_mask(0, A) -> A;
mix_mask(N, A) ->
    P = {point, ?W32B(A + N), ?W32B(A - N)},
    {point, X, Y} = P,
    mix_mask(N - 1, ?W32B(X + Y)).

%% ---- harness

time_it(Name, F) ->
    Ts = [begin
              T0 = erlang:monotonic_time(microsecond),
              R = F(),
              T1 = erlang:monotonic_time(microsecond),
              {T1 - T0, R}
          end || _ <- lists:seq(1, ?REPS)],
    {Best, Res} = lists:min(Ts),
    NsPerOp = (Best * 1000) / ?N,
    io:format("~-16s ~8.1f ms   ~6.2f ns/iter   (result ~p)~n",
              [Name, Best / 1000, NsPerOp, Res]),
    NsPerOp.

main() ->
    io:format("OTP ~s, ~p iterations, best of ~p~n~n",
              [erlang:system_info(otp_release), ?N, ?REPS]),

    io:format("-- additive loop (mask is pure overhead) --~n"),
    A0 = time_it("add plain", fun() -> add_plain(?N, 0) end),
    A1 = time_it("add mask v1", fun() -> add_maskA(?N, 0) end),
    A2 = time_it("add mask v2", fun() -> add_maskB(?N, 0) end),

    io:format("~n-- multiplicative loop (LCG) --~n"),
    M0 = time_it("mul rem", fun() -> mul_rem(?N, 1) end),
    M1 = time_it("mul mask v2", fun() -> mul_maskB(?N, 1) end),

    io:format("~n-- mask coalescing, 3 ops per iteration --~n"),
    C0 = time_it("mask each (3x)", fun() -> coal_each(?N, 0) end),
    C1 = time_it("mask once", fun() -> coal_once(?N, 0) end),

    io:format("~n-- realistic mix: record build + match + 3 arithmetic ops --~n"),
    X0 = time_it("mix plain", fun() -> mix_plain(?N, 0) end),
    X1 = time_it("mix masked", fun() -> mix_mask(?N, 0) end),

    io:format("~n-- ratios --~n"),
    io:format("add:  mask v1 / plain = ~.2fx,  mask v2 / plain = ~.2fx~n",
              [A1 / A0, A2 / A0]),
    io:format("mul:  mask v2 / rem   = ~.2fx~n", [M1 / M0]),
    io:format("coal: each / once     = ~.2fx~n", [C0 / C1]),
    io:format("mix:  masked / plain  = ~.2fx~n", [X1 / X0]),
    halt(0).
