%% Core's primitives on the BEAM (docs/core.md C13, geng-lang m2-beam.md
%% §BM19.4).
%%
%% `Core.Prim` is 179 operations on the types a backend owns, and this module is
%% one exported function per operation, named exactly as `Core.Prim.primName`
%% names it -- so the BEAM backend's emission for an `EPrim` is a call to
%% `geng_prim` with the primitive's own name on it, and nothing here needs a
%% table.
%%
%% **Nothing is inlined into emitted code**, which is the prototype's rule for a
%% first implementation and the reason it gives is the one that matters: the
%% inlined fast path and the fallback have to agree, or there is no fast path.
%% `i32_div` is where that bites -- Geng truncates toward zero and answers on a
%% precondition of a non-zero divisor, while Erlang's `div` raises `badarith` --
%% and it is where the JavaScript backend's own inlining went wrong first.
%%
%% **A primitive is the raw operation.** A2's totalized `Eq Float`, A3's
%% zero-divisor rule, A4's shift clamping and A6's `checked*` family are Geng
%% source over these, so a precondition here is a precondition: an in-range
%% index, a non-zero divisor, a shift count in `[0, width)`. `core`'s wrappers
%% guard every one and user code cannot name a primitive, so a violation is
%% unreachable and this module may treat it as such.
%%
%% The representations are §BM17.3's: an `Int` is an integer masked to 32 bits
%% after every operation, a `String` is a UTF-8 binary, an `Array` is a flat
%% tuple, a `Bool` is Erlang's own `true`/`false`, and a `Task` is the
%% scheduler's node, which is why the `task_` group is `geng_rt`'s with the
%% `Array`/list conversions its list-shaped arguments need.
%%
%% Every BIF is written fully qualified, because `no_auto_import` in the emitted
%% modules is a blanket one and the same discipline here costs nothing.

-module(geng_prim).
-compile([no_auto_import]).

%% IntOp, all 59 of it: the four widths, and `i32_clz` which D345 appended.
%% `u32` and `u64` have no `shr`, because A11 binds both right shifts on an
%% unsigned type to `ushr` and `Core.Prim.allPrims` has no code for one.
-export([i32_add/2, i32_sub/2, i32_mul/2, i32_neg/1, i32_div/2, i32_rem/2,
         i32_eq/2, i32_lt/2, i32_and/2, i32_or/2, i32_xor/2, i32_not/1,
         i32_shl/2, i32_shr/2, i32_ushr/2, i32_clz/1]).
-export([i64_add/2, i64_sub/2, i64_mul/2, i64_neg/1, i64_div/2, i64_rem/2,
         i64_eq/2, i64_lt/2, i64_and/2, i64_or/2, i64_xor/2, i64_not/1,
         i64_shl/2, i64_shr/2, i64_ushr/2]).
-export([u32_add/2, u32_sub/2, u32_mul/2, u32_neg/1, u32_div/2, u32_rem/2,
         u32_eq/2, u32_lt/2, u32_and/2, u32_or/2, u32_xor/2, u32_not/1,
         u32_shl/2, u32_ushr/2]).
-export([u64_add/2, u64_sub/2, u64_mul/2, u64_neg/1, u64_div/2, u64_rem/2,
         u64_eq/2, u64_lt/2, u64_and/2, u64_or/2, u64_xor/2, u64_not/1,
         u64_shl/2, u64_ushr/2]).

%% FloatOp, both widths. A1's `float() | nan | infinity | neg_infinity` is the
%% argument type and the answer type of every one of them.
-export([f64_add/2, f64_sub/2, f64_mul/2, f64_div/2, f64_neg/1, f64_abs/1,
         f64_sqrt/1, f64_floor/1, f64_ceil/1, f64_trunc/1, f64_eq/2, f64_lt/2,
         f64_isnan/1, f64_isinf/1]).
-export([f32_add/2, f32_sub/2, f32_mul/2, f32_div/2, f32_neg/1, f32_abs/1,
         f32_sqrt/1, f32_floor/1, f32_ceil/1, f32_trunc/1, f32_eq/2, f32_lt/2,
         f32_isnan/1, f32_isinf/1]).

%% StrOp, ArrOp.
-export([str_append/2, arr_length/1, arr_get/2, arr_slice/3, arr_append/2]).

%% TaskOp: the scheduler's, adapted where Geng's `Array` meets Erlang's list.
-export([task_succeed/1, task_and_then/2]).

-define(WIDTH32, 16#100000000).
-define(SIGN32, 16#80000000).
-define(WIDTH64, 16#10000000000000000).
-define(SIGN64, 16#8000000000000000).

%% -- IntOp -------------------------------------------------------------------
%%
%% A6: arithmetic wraps. Erlang integers are arbitrary precision, so every
%% result that can leave the width is brought back into two's complement by
%% hand, which is what JavaScript's `| 0` does at `Int` and what
%% `BigInt.asIntN(64, x)` does at `Int64`. The unsigned widths are the same
%% instruction read the other way -- `>>> 0` and `BigInt.asUintN` -- and here
%% they are a mask, because a non-negative value in range is its own two's
%% complement.
%%
%% **The wrap is applied where the operation can leave the range and nowhere
%% else**, with one exception that is deliberate: the bitwise operations at a
%% signed width cannot leave it, because Erlang's `band`, `bor`, `bxor` and
%% `bnot` work on an infinite sign extension and two in-range operands give an
%% in-range answer, and they are wrapped anyway so that what the line claims is
%% the type's and not the argument's.
%%
%% **A shift count is an `Int` at every width** (A5), in `[0, width)` by A4's
%% clamping, which `core` does in Geng. So `bsl` and `bsr` are the operation
%% with no guard, and `bsl` at a signed width needs the wrap because Erlang
%% grows the integer where the type would drop the bits.
%%
%% **Division and remainder truncate toward zero** on both runtimes: Erlang's
%% `div` and `rem` do, as JavaScript's `(a / b) | 0` and `%` do. Only the zero
%% divisor differs -- `badarith` against `Infinity` -- and A3 makes that
%% `core`'s, so it never arrives.

%% -- IntOp I32 --

i32_add(A, B) -> wrap32(A + B).

i32_sub(A, B) -> wrap32(A - B).

%% Not `Math.imul`'s problem here: an Erlang integer product is exact, so the
%% wrap is the whole of it. JavaScript needs `Math.imul` because a product of
%% two 32-bit values can pass 2^53, past which the double has already lost the
%% low bits that `| 0` would have kept (§I12.5).
i32_mul(A, B) -> wrap32(A * B).

%% A6's one overflowing negation: `-(-2147483648)` is 2147483648 and wraps back
%% to where it started, which is what `Int.negate` answers and why `Int.abs` is
%% not total.
i32_neg(A) -> wrap32(-A).

%% Truncating divide with a non-zero divisor as a precondition. Erlang's `div`
%% truncates toward zero, as JavaScript's `(a / b) | 0` does, so only the
%% zero case differs and Geng's `//` has already handled it (A3). The wrap is
%% not decoration: `-2147483648 div -1` is 2147483648 and does not fit.
i32_div(A, B) -> wrap32(A div B).

%% `rem` takes the dividend's sign, as JavaScript's `%` does (A11), and no
%% remainder of two in-range values leaves the range -- `-2147483648 rem -1` is
%% 0. JavaScript wraps that one because `%` answers `-0` for it and `-0` is not
%% an `Int`; Erlang has no negative zero integer, so there is nothing to undo.
i32_rem(A, B) -> A rem B.

i32_eq(A, B) -> A =:= B.

i32_lt(A, B) -> A < B.

%% `band` on two 32-bit two's-complement integers is already the 32-bit answer,
%% because Erlang's bitwise operators work on an infinite sign extension; the
%% wrap is there so that the claim is the type's and not the argument's.
i32_and(A, B) -> wrap32(A band B).

i32_or(A, B) -> wrap32(A bor B).

i32_xor(A, B) -> wrap32(A bxor B).

%% `bnot X` is `-X - 1` on any integer, which is the two's complement
%% complement at every width at once.
i32_not(A) -> wrap32(bnot A).

%% The wrap is the operation: Erlang grows the integer to the left where a
%% 32-bit shift drops the bits that leave.
i32_shl(A, B) -> wrap32(A bsl B).

%% `bsr` is arithmetic -- it fills with the sign -- which is what `>>` is, and
%% no arithmetic right shift of an in-range value leaves the range.
i32_shr(A, B) -> A bsr B.

%% JavaScript's `>>>`: the value read as unsigned, shifted, and read back as
%% signed. `arithmetic.md` A11 binds both right shifts on an unsigned type to
%% this one, and A4 clamps the count in Geng, so the count is in `[0, 32)`.
i32_ushr(A, B) -> wrap32((A band 16#FFFFFFFF) bsr B).

%% D345, against `Math.clz32`. The BEAM has no count-leading-zeros BIF and
%% `math:log2` is a float answer to an exact question, so this is the shift
%% loop, over the value's unsigned reading so that a negative answers 0.
i32_clz(A) -> clz(A band 16#FFFFFFFF, 32).

clz(0, N) -> N;
clz(U, N) -> clz(U bsr 1, N - 1).

%% -- IntOp I64 --
%%
%% The same lines at 64 bits. JavaScript pays a BigInt here (D2, M2); Erlang
%% pays nothing that it does not already pay at 32, because an integer past a
%% machine word is the one the emulator already had.

i64_add(A, B) -> wrap64(A + B).

i64_sub(A, B) -> wrap64(A - B).

i64_mul(A, B) -> wrap64(A * B).

i64_neg(A) -> wrap64(-A).

i64_div(A, B) -> wrap64(A div B).

i64_rem(A, B) -> A rem B.

i64_eq(A, B) -> A =:= B.

i64_lt(A, B) -> A < B.

i64_and(A, B) -> wrap64(A band B).

i64_or(A, B) -> wrap64(A bor B).

i64_xor(A, B) -> wrap64(A bxor B).

i64_not(A) -> wrap64(bnot A).

i64_shl(A, B) -> wrap64(A bsl B).

i64_shr(A, B) -> A bsr B.

%% BigInt has no `>>>` at all -- an arbitrary-precision integer has no top bit
%% to shift into -- so the JavaScript backend reads the value unsigned, shifts
%% arithmetically and wraps back. That is this line, and it is why the pair
%% `i64_as_u64`/`u64_as_i64` exists.
i64_ushr(A, B) -> wrap64((A band 16#FFFFFFFFFFFFFFFF) bsr B).

%% -- IntOp U32 --
%%
%% A `UInt32` is an integer in `[0, 2^32)`, so the coercion is a mask rather
%% than a wrap and every operation that can leave the range needs one --
%% including the bitwise ones, which is the mirror image of the signed widths,
%% where only `ushr` did. `bnot` is where that bites: `bnot 0` is -1.

u32_add(A, B) -> mask32(A + B).

u32_sub(A, B) -> mask32(A - B).

u32_mul(A, B) -> mask32(A * B).

u32_neg(A) -> mask32(-A).

%% Both operands are non-negative, so `div` and `rem` are already in range.
u32_div(A, B) -> A div B.

u32_rem(A, B) -> A rem B.

u32_eq(A, B) -> A =:= B.

u32_lt(A, B) -> A < B.

u32_and(A, B) -> mask32(A band B).

u32_or(A, B) -> mask32(A bor B).

u32_xor(A, B) -> mask32(A bxor B).

u32_not(A) -> mask32(bnot A).

u32_shl(A, B) -> mask32(A bsl B).

%% The value is non-negative, so an arithmetic right shift fills with zeroes
%% and `>>>` is `bsr`.
u32_ushr(A, B) -> A bsr B.

%% -- IntOp U64 --

u64_add(A, B) -> mask64(A + B).

u64_sub(A, B) -> mask64(A - B).

u64_mul(A, B) -> mask64(A * B).

u64_neg(A) -> mask64(-A).

u64_div(A, B) -> A div B.

u64_rem(A, B) -> A rem B.

u64_eq(A, B) -> A =:= B.

u64_lt(A, B) -> A < B.

u64_and(A, B) -> mask64(A band B).

u64_or(A, B) -> mask64(A bor B).

u64_xor(A, B) -> mask64(A bxor B).

u64_not(A) -> mask64(bnot A).

u64_shl(A, B) -> mask64(A bsl B).

u64_ushr(A, B) -> A bsr B.

%% -- The four coercions ------------------------------------------------------

wrap32(N) -> ((N + ?SIGN32) band (?WIDTH32 - 1)) - ?SIGN32.

wrap64(N) -> ((N + ?SIGN64) band (?WIDTH64 - 1)) - ?SIGN64.

mask32(N) -> N band (?WIDTH32 - 1).

mask64(N) -> N band (?WIDTH64 - 1).

%% -- FloatOp -----------------------------------------------------------------
%%
%% A1: **a Geng `Float` is IEEE 754 on every target, and the BEAM cannot hold a
%% non-finite one.** `1.0/0.0` and `1.0e308*10.0` both raise `badarith` and the
%% binary syntax will not decode a NaN bit pattern back into a float term, so a
%% `Float` here is a tagged union rather than a box:
%%
%%     float() | nan | infinity | neg_infinity
%%
%% Every primitive in this group is therefore three things at once: the machine
%% operation on two finite operands, a `try` that classifies the `badarith`
%% those two can still produce, and IEEE's own table for the sentinels. The
%% cost A1 accepted is roughly 2x on float-heavy code; `is_float/1` is near-free
%% and a `try` that does not throw is a stack-frame marker.
%%
%% **What raises and what does not.** Only overflow, a zero divisor and a
%% negative square root do. Underflow answers `0.0` on the BEAM as it does in
%% IEEE, so nothing here catches it, and `math:floor/1`, `math:ceil/1` and
%% `erlang:abs/1` are total on a float.
%%
%% **`-0.0` is a value and not a rounding.** `erlang:abs(-0.0)` is `0.0`,
%% `math:ceil(-0.5)` is `-0.0` and `math:sqrt(-0.0)` is `-0.0`, all of which
%% IEEE asks for; `0.0 == -0.0` is true and `0.0 =:= -0.0` is false, which is
%% why `f64_eq` is `==` and the sentinel comparisons are `=:=`.
%%
%% **These are the IEEE operations and not A2's lawful ones.** `f64_eq(nan,
%% nan)` is `false` here. `instance Eq Float` answering `True` for two NaNs is
%% Geng source over this primitive and `f64_isnan` (A2, `m1b-classes.md` §G40),
%% written once and audited once, which is C13's whole rule.

%% -- FloatOp F64 --

f64_add(nan, _) -> nan;
f64_add(_, nan) -> nan;
f64_add(A, B) when erlang:is_float(A), erlang:is_float(B) ->
    %% Two finite floats can only leave the range upwards, and only when they
    %% share a sign, so the overflow takes `A`'s.
    try A + B catch error:badarith -> inf(sgn(A)) end;
f64_add(infinity, neg_infinity) -> nan;
f64_add(neg_infinity, infinity) -> nan;
f64_add(infinity, _) -> infinity;
f64_add(_, infinity) -> infinity;
f64_add(neg_infinity, _) -> neg_infinity;
f64_add(_, neg_infinity) -> neg_infinity.

f64_sub(nan, _) -> nan;
f64_sub(_, nan) -> nan;
f64_sub(A, B) when erlang:is_float(A), erlang:is_float(B) ->
    try A - B catch error:badarith -> inf(sgn(A)) end;
f64_sub(infinity, infinity) -> nan;
f64_sub(neg_infinity, neg_infinity) -> nan;
f64_sub(infinity, _) -> infinity;
f64_sub(neg_infinity, _) -> neg_infinity;
f64_sub(_, infinity) -> neg_infinity;
f64_sub(_, neg_infinity) -> infinity.

f64_mul(nan, _) -> nan;
f64_mul(_, nan) -> nan;
f64_mul(A, B) when erlang:is_float(A), erlang:is_float(B) ->
    try A * B catch error:badarith -> inf(sgn(A) * sgn(B)) end;
%% One side at least is an infinity: `inf * 0` is IEEE's one invalid product.
f64_mul(A, B) ->
    case zero(A) orelse zero(B) of
        true -> nan;
        false -> inf(sgn(A) * sgn(B))
    end.

f64_div(nan, _) -> nan;
f64_div(_, nan) -> nan;
f64_div(A, B) when erlang:is_float(A), erlang:is_float(B) ->
    case zero(B) of
        %% A3 makes `x / 0` `core`'s business at the *integer* widths, where the
        %% answer is a decision; at `Float` it is IEEE's, and the sign is the
        %% sign of both operands, `-0.0` included.
        true ->
            case zero(A) of
                true -> nan;
                false -> inf(sgn(A) * sgn(B))
            end;
        false ->
            try A / B catch error:badarith -> inf(sgn(A) * sgn(B)) end
    end;
f64_div(A, B) ->
    case {finite(A), finite(B)} of
        {true, false} -> zero_of(sgn(A) * sgn(B));
        {false, true} -> inf(sgn(A) * sgn(B));
        {false, false} -> nan
    end.

f64_neg(nan) -> nan;
f64_neg(infinity) -> neg_infinity;
f64_neg(neg_infinity) -> infinity;
f64_neg(A) -> -A.

f64_abs(nan) -> nan;
f64_abs(infinity) -> infinity;
f64_abs(neg_infinity) -> infinity;
f64_abs(A) -> erlang:abs(A).

%% `math:sqrt/1` raises on a negative and answers `-0.0` for `-0.0`, which is
%% IEEE's rule, so the guard is `< 0.0` and not `=< 0.0`.
f64_sqrt(nan) -> nan;
f64_sqrt(infinity) -> infinity;
f64_sqrt(neg_infinity) -> nan;
f64_sqrt(A) when A < 0.0 -> nan;
f64_sqrt(A) -> math:sqrt(A).

f64_floor(nan) -> nan;
f64_floor(infinity) -> infinity;
f64_floor(neg_infinity) -> neg_infinity;
f64_floor(A) -> math:floor(A).

f64_ceil(nan) -> nan;
f64_ceil(infinity) -> infinity;
f64_ceil(neg_infinity) -> neg_infinity;
f64_ceil(A) -> math:ceil(A).

%% There is no `math:trunc/1` -- `erlang:trunc/1` answers an *integer* -- so
%% truncation is the two roundings picked by the sign. `-0.0` is not `< 0.0`,
%% so it floors to itself, which is what `Math.trunc(-0)` answers.
f64_trunc(nan) -> nan;
f64_trunc(infinity) -> infinity;
f64_trunc(neg_infinity) -> neg_infinity;
f64_trunc(A) when A < 0.0 -> math:ceil(A);
f64_trunc(A) -> math:floor(A).

%% IEEE equality: NaN is equal to nothing, `-0.0` equals `0.0`. The last clause
%% is `=:=` and not `==` because it compares a sentinel with something, and
%% `infinity == 1.0` would be false for the wrong reason.
f64_eq(nan, _) -> false;
f64_eq(_, nan) -> false;
f64_eq(A, B) when erlang:is_float(A), erlang:is_float(B) -> A == B;
f64_eq(A, B) -> A =:= B.

%% IEEE order: NaN is unordered with everything, so every comparison against it
%% is false. Erlang's own term order would have said `1.0 < nan` -- a number
%% sorts before an atom -- which is why none of this is `<` alone.
f64_lt(nan, _) -> false;
f64_lt(_, nan) -> false;
f64_lt(A, B) when erlang:is_float(A), erlang:is_float(B) -> A < B;
f64_lt(neg_infinity, neg_infinity) -> false;
f64_lt(neg_infinity, _) -> true;
f64_lt(_, neg_infinity) -> false;
f64_lt(infinity, _) -> false;
f64_lt(_, infinity) -> true.

%% A1: on the BEAM these are an atom test, which is cheaper than JavaScript's
%% `a !== a` and the pair of comparisons against the two infinities.
f64_isnan(A) -> A =:= nan.

f64_isinf(A) -> A =:= infinity orelse A =:= neg_infinity.

%% -- FloatOp F32 --
%%
%% A8: a `Float32` is a `Float` rounded to single precision after every
%% operation that can leave it, which on the BEAM is `<<X:32/float>>` and in
%% JavaScript is `Math.fround`. The two agree, including on overflow: the
%% binary syntax writes the single-precision infinity pattern for a double
%% past the single range, and `float32/1` reads that pattern back as A1's
%% sentinel.
%%
%% **Five operations round and the rest would be wrong to.** Negation and
%% absolute value touch the sign bit alone; `floor`, `ceil` and `trunc` of a
%% single-precision value are single-precision already; the comparisons and the
%% predicates answer a `Bool`. That is the JS backend's list, line for line.
%%
%% Each of these rounds the *double* answer, which is a double rounding and is
%% deliberate: `Math.fround(a + b)` is what the JavaScript backend emits, so
%% the two backends round the same way at the same moment.

f32_add(A, B) -> float32(f64_add(A, B)).

f32_sub(A, B) -> float32(f64_sub(A, B)).

f32_mul(A, B) -> float32(f64_mul(A, B)).

f32_div(A, B) -> float32(f64_div(A, B)).

f32_neg(A) -> f64_neg(A).

f32_abs(A) -> f64_abs(A).

f32_sqrt(A) -> float32(f64_sqrt(A)).

f32_floor(A) -> f64_floor(A).

f32_ceil(A) -> f64_ceil(A).

f32_trunc(A) -> f64_trunc(A).

f32_eq(A, B) -> f64_eq(A, B).

f32_lt(A, B) -> f64_lt(A, B).

f32_isnan(A) -> f64_isnan(A).

f32_isinf(A) -> f64_isinf(A).

%% -- What A1's union costs, in one place -------------------------------------

%% The sign of a Geng float as 1 or -1, which is the sign *bit* and so is -1
%% for `-0.0`. That matters: `1.0 / -0.0` is `neg_infinity` and no comparison
%% against zero would have said so.
sgn(infinity) -> 1;
sgn(neg_infinity) -> -1;
sgn(X) ->
    case <<X:64/float>> of
        <<1:1, _:63>> -> -1;
        _ -> 1
    end.

inf(1) -> infinity;
inf(-1) -> neg_infinity.

zero_of(1) -> 0.0;
zero_of(-1) -> -0.0.

zero(X) -> erlang:is_float(X) andalso X == 0.0.

finite(X) -> erlang:is_float(X).

%% A8's rounding, and the one place a non-finite bit pattern is read: the
%% binary syntax writes `7F800000` for a double past the single range and will
%% not decode it, so an exponent of all ones is taken apart by hand.
float32(nan) -> nan;
float32(infinity) -> infinity;
float32(neg_infinity) -> neg_infinity;
float32(X) ->
    <<S:1, E:8, M:23>> = <<X:32/float>>,
    case {E, M} of
        {16#FF, 0} when S =:= 0 -> infinity;
        {16#FF, 0} -> neg_infinity;
        {16#FF, _} -> nan;
        _ ->
            <<Y:32/float>> = <<S:1, E:8, M:23>>,
            Y
    end.

%% -- StrOp -------------------------------------------------------------------

str_append(A, B) -> <<A/binary, B/binary>>.

%% -- ArrOp -------------------------------------------------------------------
%%
%% `core.md` publishes the JavaScript cost model for `Array`, and an Erlang
%% tuple reproduces it: `element/2` is O(1), building a new one is O(n).

arr_length(A) -> erlang:tuple_size(A).

%% Precondition: `0 =< I < length`.
arr_get(A, I) -> erlang:element(I + 1, A).

%% Precondition: `0 =< From =< To =< length`.
arr_slice(A, From, To) ->
    erlang:list_to_tuple(lists:sublist(erlang:tuple_to_list(A), From + 1, To - From)).

arr_append(A, B) ->
    erlang:list_to_tuple(erlang:tuple_to_list(A) ++ erlang:tuple_to_list(B)).

%% -- TaskOp ------------------------------------------------------------------
%%
%% The scheduler owns these nodes (§E18), so each is `geng_rt`'s under the same
%% name. They are routed through here rather than emitted as `geng_rt:` calls so
%% that one rule covers every primitive there is, and because the group's
%% list-shaped members -- `task_concurrent` and `task_race` -- take and answer
%% Erlang lists where Geng has an `Array`, and that conversion is a primitive's
%% job and not the scheduler's.

task_succeed(V) -> geng_rt:task_succeed(V).

task_and_then(K, T) -> geng_rt:task_and_then(K, T).
