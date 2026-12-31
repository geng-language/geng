%% Core's primitives on the BEAM (docs/core.md C13, geng-lang m2-beam.md
%% §BM19.4).
%%
%% `Core.Prim` is 183 operations on the types a backend owns, and this module is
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

%% IntOp, all 63 of it: the four widths, `i32_clz` which D345 appended, and
%% `popcnt` at each width, which geng-lang Dgmk14 appended.
%% `u32` and `u64` have no `shr`, because A11 binds both right shifts on an
%% unsigned type to `ushr` and `Core.Prim.allPrims` has no code for one.
-export([i32_add/2, i32_sub/2, i32_mul/2, i32_neg/1, i32_div/2, i32_rem/2,
         i32_eq/2, i32_lt/2, i32_and/2, i32_or/2, i32_xor/2, i32_not/1,
         i32_shl/2, i32_shr/2, i32_ushr/2, i32_clz/1]).
-export([i32_popcnt/1, i64_popcnt/1, u32_popcnt/1, u64_popcnt/1]).
-export([i64_add/2, i64_sub/2, i64_mul/2, i64_neg/1, i64_div/2, i64_rem/2,
         i64_eq/2, i64_lt/2, i64_and/2, i64_or/2, i64_xor/2, i64_not/1,
         i64_shl/2, i64_shr/2, i64_ushr/2]).
-export([u32_add/2, u32_sub/2, u32_mul/2, u32_neg/1, u32_div/2, u32_rem/2,
         u32_eq/2, u32_lt/2, u32_and/2, u32_or/2, u32_xor/2, u32_not/1,
         u32_shl/2, u32_ushr/2]).
-export([u64_add/2, u64_sub/2, u64_mul/2, u64_neg/1, u64_div/2, u64_rem/2,
         u64_eq/2, u64_lt/2, u64_and/2, u64_or/2, u64_xor/2, u64_not/1,
         u64_shl/2, u64_ushr/2]).

%% BigOp, all 16 (geng-lang m4-refine-wrap.md Dgmk30): a `BigInt` is an Erlang
%% integer, and nothing wraps.
-export([big_add/2, big_sub/2, big_mul/2, big_neg/1, big_quot/2, big_rem/2,
         big_eq/2, big_lt/2, big_and/2, big_or/2, big_xor/2, big_shl/2,
         big_shr/2, i32_to_big/1, i64_to_big/1, big_to_i64/1]).

%% FloatOp, both widths. A1's `float() | nan | infinity | neg_infinity` is the
%% argument type and the answer type of every one of them.
-export([f64_add/2, f64_sub/2, f64_mul/2, f64_div/2, f64_neg/1, f64_abs/1,
         f64_sqrt/1, f64_floor/1, f64_ceil/1, f64_trunc/1, f64_eq/2, f64_lt/2,
         f64_isnan/1, f64_isinf/1]).
-export([f32_add/2, f32_sub/2, f32_mul/2, f32_div/2, f32_neg/1, f32_abs/1,
         f32_sqrt/1, f32_floor/1, f32_ceil/1, f32_trunc/1, f32_eq/2, f32_lt/2,
         f32_isnan/1, f32_isinf/1]).

%% ConvOp, all 34: A10's raw conversions, A9's bit reinterpretations, D348's
%% narrow widths, D210's decimal and D391's words.
-export([i32_to_i64/1, u32_to_i64/1, u32_to_u64/1, i64_to_i32/1, u64_to_u32/1,
         i32_as_u32/1, u32_as_i32/1, i64_as_u64/1, u64_as_i64/1,
         i32_to_f64/1, i64_to_f64/1, u64_to_f64/1,
         f64_to_i32_trunc/1, f64_to_i64_trunc/1, f32_to_f64/1, f64_to_f32/1,
         f64_bits/1, f64_from_bits/1, f32_bits/1, f32_from_bits/1,
         char_to_i32/1, i32_to_char/1, f64_from_decimal/1,
         i8_to_i32/1, u8_to_i32/1, i16_to_i32/1, u16_to_i32/1,
         i32_to_i8/1, i32_to_u8/1, i32_to_i16/1, i32_to_u16/1,
         f64_high_word/1, f64_low_word/1, f64_from_words/2]).

%% StrOp, all 18 that are live. `str_to_codepoints` and `str_index_of` keep
%% their codes with no type (D206, §Z9), so no `core` declares them and there
%% is nothing here to call.
-export([str_length/1, str_append/2, str_slice/3, str_eq/2, str_cmp/2,
         str_foldl/3, str_foldr/3, str_from_codepoints/1,
         str_to_utf8/1, str_from_utf8/1, str_utf8_valid/1,
         str_end/1, str_find/3, str_find_last/3, str_offset_to_index/2,
         str_next/2, str_prev/2, str_char_at/2, str_join/2]).
%% D610: a `String` made one binary, for `Outbound`'s walk and the runtime.
-export([str_flat/1]).

%% What a Geng `String` is here, which the emitted `-spec`s name (D608).
-type str() :: binary() | {gs, binary(), binary()}.
-export_type([str/0]).

%% What a Geng `Array` is here (m3-pushlast.md §PL20): a tuple, or a tree.
-type arr() :: tuple()
             | [{non_neg_integer(), non_neg_integer(), pos_integer(), tuple(), tuple()}].
-export_type([arr/0]).

%% ArrOp, all 7, and BytesOp's 8 live of 12: `bytes_append`, `bytes_cmp`,
%% `bytes_to_array` and `bytes_from_array` keep their codes with no type.
-export([arr_length/1, arr_get/2, arr_set/3, arr_slice/3, arr_append/2,
         arr_insert/3, arr_remove/2]).
%% §PL20: an `Array` as a list, for the runtime and `Outbound`'s walk, and a
%% list as an `Array`, for the runtime and the externs (D717).
-export([arr_to_list/1, arr_from_list/1]).
-export([bytes_length/1, bytes_get_u8/2, bytes_slice/3, bytes_eq/2, bytes_from_array/1,
         bt_new/1, bt_set_u8/3, bt_set_bytes/3, bt_to_bytes/1, bt_length/1]).

%% D1031's seven, `Bytes.Owned` (geng-lang m4-owned-pages.md §OP13).
-export([bo_from_builder/1, bo_length/1, bo_get_u8/2, bo_append_to/4,
         bo_take_first/2, bo_to_bytes/1, bo_drop/2]).

%% Dnene27: a run of bytes in a range (geng-lang m3-bytes-access.md §BA19).
-export([bytes_span_within/5]).

%% D1056's four (geng-lang m4-memory-proofs.md §MP12): only the native appends
%% pass makes one, and here each is the append it is made of.
-export([str_append_u/2, arr_append_u/2, str_append_uu/2, arr_append_uu/2]).

%% D1059's two copies (geng-lang m4-memory-proofs.md §MP16): only the native
%% appends pass makes one, and here each is the value it copies.
-export([str_fresh/1, arr_fresh/1]).

%% TransientOp, all 14: D904's and D905's four (geng-lang m4-puritty.md
%% §VA11), §VA16's tr_slice, §VA20's tr_rotate and §VA24's tr_append_slice
%% last, and D1026's tr_drop after them.
-export([tr_new/1, tr_new_or_crash/1, tr_from_array/1, tr_push/2, tr_set/3, tr_get/2,
         tr_length/1, tr_to_array/1,
         tr_fill/4, tr_set_array/3, tr_copy_within/4, tr_generate/4, tr_slice/3,
         tr_rotate/4, tr_append_slice/4, tr_drop/2]).

%% Dnene32's three (geng-lang m3-bytes-access.md §BA21): a code point's
%% UTF-8 onto bytes, a run of words alike under a mask, and words' low bytes.
-export([tr_push_utf8/2, tr_span_masked/5, tr_append_narrowed/4]).

%% DictOp, all 4 (D582, geng-lang m3-fold.md §FL10).
-export([dict_owner/1, dict_node/6, dict_edit/5, dict_edit_value/3]).
-export([debug_log/2]).

%% TaskOp, the 13 that are live of 14: `task_finally` is retired by D282 and
%% keeps its code with no type. The scheduler's, adapted where Geng's `Array`
%% meets Erlang's list.
-export([task_succeed/1, task_fail/1, task_and_then/2, task_on_error/2,
         task_concurrent/1, task_race/2, task_bracket/3, task_map2/3,
         task_spawn/1, task_kill/1, task_parallel/1,
         task_context/0, task_with_context/2, task_map/2,
         source_new/0, source_next/1, source_close/1,
         source_emit/2, source_deliver/2]).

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

%% geng-lang Dgmk14: the one bits of the value's pattern at its width. The
%% runtime has no population count, so each clears the lowest one bit
%% until none is left, at most the width's count of steps,
%% over the unsigned reading, so a negative counts its two's complement bits.
%% The answer is at most 64, so it is the same integer at every width.
i32_popcnt(A) -> popcnt(A band 16#FFFFFFFF, 0).
i64_popcnt(A) -> popcnt(A band 16#FFFFFFFFFFFFFFFF, 0).
u32_popcnt(A) -> popcnt(A, 0).
u64_popcnt(A) -> popcnt(A, 0).

popcnt(0, N) -> N;
popcnt(U, N) -> popcnt(U band (U - 1), N + 1).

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

%% -- BigOp -------------------------------------------------------------------
%%
%% `div` truncates and `rem` takes the dividend's sign, as `big_quot` and
%% `big_rem` do; `band`, `bor` and `bxor` read a negative integer as two's
%% complement of unbounded width, and `bsr` floors. An `Int` and an `Int64` are
%% integers already, so widening one is the identity.

big_add(A, B) -> A + B.

big_sub(A, B) -> A - B.

big_mul(A, B) -> A * B.

big_neg(A) -> -A.

big_quot(A, B) -> A div B.

big_rem(A, B) -> A rem B.

big_eq(A, B) -> A =:= B.

big_lt(A, B) -> A < B.

big_and(A, B) -> A band B.

big_or(A, B) -> A bor B.

big_xor(A, B) -> A bxor B.

big_shl(A, B) -> A bsl B.

big_shr(A, B) -> A bsr B.

i32_to_big(A) -> A.

i64_to_big(A) -> A.

big_to_i64(A) -> wrap64(A).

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

%% The last clause of each of these is guarded, and the four below it are not,
%% because these two answer whatever kind of number they are given and those
%% four answer a float whatever they are given: `-A` and `erlang:abs(A)` of an
%% integer are an integer, and `math:sqrt/1`, `math:floor/1` and `math:ceil/1`
%% answer a float for any number. An unguarded `-A` is a Geng `Float` that is
%% an Erlang integer, which nothing downstream expects and every later
%% primitive is then wrong about. A well-typed program cannot reach it -- and
%% `dialyzer` over the emitted Erlang is what found it anyway (§BM26.4), which
%% is the whole argument for pointing it there.
f64_neg(nan) -> nan;
f64_neg(infinity) -> neg_infinity;
f64_neg(neg_infinity) -> infinity;
f64_neg(A) when erlang:is_float(A) -> -A.

f64_abs(nan) -> nan;
f64_abs(infinity) -> infinity;
f64_abs(neg_infinity) -> infinity;
f64_abs(A) when erlang:is_float(A) -> erlang:abs(A).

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
    <<B:32>> = <<X:32/float>>,
    bits32(B).

%% A single-precision bit pattern as A1's union, which is `f32_from_bits` and
%% is also the second half of the rounding above.
bits32(B) ->
    <<S:1, E:8, M:23>> = <<B:32>>,
    case {E, M} of
        {16#FF, 0} when S =:= 0 -> infinity;
        {16#FF, 0} -> neg_infinity;
        {16#FF, _} -> nan;
        _ ->
            <<Y:32/float>> = <<B:32>>,
            Y
    end.

%% -- ConvOp ------------------------------------------------------------------
%%
%% A10's raw forms. Saturation, `NaN -> 0` and every `*Checked` sibling are
%% Geng in the four width modules; what is here is the truncation or the
%% widening itself, with the precondition C13 gives it.
%%
%% Most of the group is nothing at all on this runtime, and that is worth
%% saying rather than hiding: an Erlang integer is arbitrary precision, so
%% widening a 32-bit value to 64 changes no bits and needs no `BigInt`, where
%% JavaScript has to build one. What is left is the four coercions, the two
%% truncations, A9's bit reinterpretations and D210's decimal.

i32_to_i64(A) -> A.

u32_to_i64(A) -> A.

u32_to_u64(A) -> A.

i64_to_i32(A) -> wrap32(A).

u64_to_u32(A) -> mask32(A).

%% Same-width reinterpretation: the two coercions read against each other.
%% None of the four changes a bit pattern.
i32_as_u32(A) -> mask32(A).

u32_as_i32(A) -> wrap32(A).

i64_as_u64(A) -> mask64(A).

u64_as_i64(A) -> wrap64(A).

%% Integer to float: exact below 2^53 and round-to-nearest-even above it, which
%% is what `erlang:float/1` does and what `Number` of a BigInt does.
i32_to_f64(A) -> erlang:float(A).

i64_to_f64(A) -> erlang:float(A).

u64_to_f64(A) -> erlang:float(A).

%% Float to integer. The precondition is finite and in range, so this
%% truncates rather than wraps -- and the wrap is there anyway because
%% `erlang:trunc/1` of a float past the range is an exact big integer, and
%% `wrap32` of that is exactly what JavaScript's `| 0` answers for the same
%% value. So the two agree on every finite float rather than only on the ones
%% the precondition allows.
f64_to_i32_trunc(A) -> wrap32(erlang:trunc(A)).

%% No wrap here, because JavaScript has none: `BigInt(Math.trunc(a))` of a
%% float past the 64-bit range is a BigInt past it too.
f64_to_i64_trunc(A) -> erlang:trunc(A).

%% Widening a `Float32` is free -- a single-precision value is already a
%% double, sentinels included -- and narrowing is A8's rounding.
f32_to_f64(A) -> A.

f64_to_f32(A) -> float32(A).

%% A FLOAT'S BITS (A9, `m1b-ryu.md` §Y11). JavaScript needs two typed arrays
%% over one buffer because it has no operator that reads a double's bit
%% pattern; Erlang's binary syntax is that operator. What Erlang does not have
%% is a non-finite float, so A1's three sentinels are written out: one quiet
%% NaN, because Geng has one NaN (A2) and `nan` carries no payload to preserve.
f64_bits(nan) -> 16#7FF8000000000000;
f64_bits(infinity) -> 16#7FF0000000000000;
f64_bits(neg_infinity) -> 16#FFF0000000000000;
f64_bits(A) ->
    <<B:64>> = <<A:64/float>>,
    B.

f64_from_bits(B) ->
    <<S:1, E:11, M:52>> = <<B:64>>,
    case {E, M} of
        {16#7FF, 0} when S =:= 0 -> infinity;
        {16#7FF, 0} -> neg_infinity;
        {16#7FF, _} -> nan;
        _ ->
            <<F:64/float>> = <<B:64>>,
            F
    end.

f32_bits(nan) -> 16#7FC00000;
f32_bits(infinity) -> 16#7F800000;
f32_bits(neg_infinity) -> 16#FF800000;
f32_bits(A) ->
    <<B:32>> = <<A:32/float>>,
    B.

f32_from_bits(B) -> bits32(B).

%% A `Char` *is* its code point (C8, `m1b-str.md` §T12), so both of these are
%% the identity, as they are on JavaScript since the `chr` box went.
%% `i32_to_char` is unchecked and that is `core`'s to guard.
char_to_i32(A) -> A.

i32_to_char(A) -> A.

%% D348's narrow types (`m1b-narrow-int.md` §NI3). Each is an integer already
%% sign- or zero-extended from its width, so widening is the identity and the
%% wrap is a mask or a mask and a shift of the sign into place.
i8_to_i32(A) -> A.

u8_to_i32(A) -> A.

i16_to_i32(A) -> A.

u16_to_i32(A) -> A.

i32_to_i8(A) -> ((A + 16#80) band 16#FF) - 16#80.

i32_to_u8(A) -> A band 16#FF.

i32_to_i16(A) -> ((A + 16#8000) band 16#FFFF) - 16#8000.

i32_to_u16(A) -> A band 16#FFFF.

%% D391 · A double's two words (`m2-fdlibm.md` §FD9): fdlibm's `__HI` and
%% `__LO`, each a signed `Int`, and the double two words make. The binary
%% syntax reads a finite float directly; a sentinel goes through `f64_bits`,
%% and a pattern `<<F:64/float>>` will not match is one of the three, which
%% `f64_from_bits` classifies.
f64_high_word(A) when erlang:is_float(A) ->
    <<H:32/signed, _:32>> = <<A:64/float>>,
    H;
f64_high_word(A) ->
    <<H:32/signed, _:32>> = <<(f64_bits(A)):64>>,
    H.

f64_low_word(A) when erlang:is_float(A) ->
    <<_:32, L:32/signed>> = <<A:64/float>>,
    L;
f64_low_word(A) ->
    <<_:32, L:32/signed>> = <<(f64_bits(A)):64>>,
    L.

f64_from_words(H, L) ->
    case <<H:32, L:32>> of
        <<F:64/float>> -> F;
        <<B:64>> -> f64_from_bits(B)
    end.

%% D210 · A decimal string to a `Float`, correctly rounded.
%%
%% The precondition is R5's grammar, which `String.toFloat` checks in Geng:
%% an optional sign, then `Infinity`, or digits with an optional point and
%% fraction (either side of the point may be empty but not both), then an
%% optional exponent. JavaScript's `Number` reads exactly that and is correctly
%% rounded, which is why the primitive exists.
%%
%% `erlang:binary_to_float/1` is correctly rounded too -- it is `strtod` -- but
%% it reads a narrower language than R5's: it refuses `1`, `1e5`, `.5`, `5.`
%% and `+1.5`, every one of which `String.toFloat` accepts. So this normalizes
%% first, and the normalization is the whole of the work: a mantissa with a
%% digit on each side of exactly one point, and an exponent that is always
%% written.
%%
%% **The one `badarg` a normalized R5 string can still raise is overflow.**
%% `1.0e400` raises and `1.0e-400` answers `0.0`, both of which were measured
%% rather than assumed, so the `catch` is the infinity and nothing else --
%% which is what `Number("1e400")` answers.
f64_from_decimal({gs, _, _} = S) ->
    f64_from_decimal(str_flat(S));
f64_from_decimal(S) ->
    {Sign, Rest} =
        case S of
            <<"-", R/binary>> -> {-1, R};
            <<"+", R/binary>> -> {1, R};
            _ -> {1, S}
        end,
    case Rest of
        <<"Infinity">> ->
            inf(Sign);
        _ ->
            {Mant, Exp} = split_exponent(Rest),
            Body = <<(pointed(Mant))/binary, "e", Exp/binary>>,
            %% The sign is put back with a `case` and not by a helper that
            %% answers `<<>>` or `<<"-">>`. That second shape crashes `erlc`
            %% in `ssa_opt_destructive_update` -- *no function clause matching
            %% beam_ssa_destructive_update:patch_literal_term(<<"-">>,
            %% {self,init_writable}, N)* -- which is **erlang/otp#10077**, fixed
            %% in af399381 and shipped from OTP 27.3.4.3 and 28.1. The pin is
            %% past it, but this file is compiled by whatever `erlc` a build
            %% is given (D390), so the `case` stays (D396).
            Norm =
                case Sign of
                    -1 -> <<"-", Body/binary>>;
                    1 -> Body
                end,
            try erlang:binary_to_float(Norm)
            catch error:badarg -> inf(Sign)
            end
    end.

split_exponent(B) ->
    case binary:match(B, [<<"e">>, <<"E">>]) of
        nomatch ->
            {B, <<"0">>};
        {At, 1} ->
            {binary:part(B, 0, At), binary:part(B, At + 1, erlang:byte_size(B) - At - 1)}
    end.

pointed(M) ->
    case binary:match(M, <<".">>) of
        nomatch ->
            <<M/binary, ".0">>;
        {At, 1} ->
            Int = binary:part(M, 0, At),
            Frac = binary:part(M, At + 1, erlang:byte_size(M) - At - 1),
            <<(digits_or_zero(Int))/binary, ".", (digits_or_zero(Frac))/binary>>
    end.

digits_or_zero(<<>>) -> <<"0">>;
digits_or_zero(D) -> D.

%% -- StrOp -------------------------------------------------------------------
%%
%% §Z2: a `String` is **UTF-8**, and D206's group takes and gives an *opaque
%% offset* -- a code unit offset on JavaScript and **a byte offset here**
%% (§Z3). That is the one place in the whole table where the two backends do
%% not answer the same number, and it is by design: a codepoint index exists
%% only at D8's public API, converted once by `str_offset_to_index`, because
%% counting codepoints on every call is what §Z2 measured at a minute per
%% 500 KB of Greek.
%%
%% D608 (geng-lang `m3-sweep.md` §SW17): the bytes are one binary, or two
%% parts, `{gs, Rev, Back}`, where `Back` is the bytes from some split onwards
%% and `Rev` is the bytes before it, *reversed*. OTP writes an append into the
%% spare room after a binary that is the latest result of an append, and a
%% binary has no room before it; so `acc ++ piece` was linear and
%% `piece ++ acc` copied `acc` every time. In two parts a prepend is an append
%% to `Rev`, and gets the same reuse. Nothing here flattens a string to read
%% it, because a term cannot keep its flattening: every reader reads the two
%% parts where they are, and only the ones that are linear anyway
%% (`str_foldl`, `str_foldr`, `str_to_utf8`) make the one binary first.
%%
%% D609: a string shorter than `geng_limits:str_parts_from()` bytes is always
%% one binary. That is 64, or one more than the program's longest string
%% literal in a pattern, which the emitter writes: a literal pattern is a
%% binary pattern, and a two-part string, being longer, is never equal to it.
%% `str_slice` always answers one binary. D610: a `String` leaving Geng is made
%% one binary by `str_flat/1`, in `Outbound`'s walk.
%%
%% What UTF-8 buys, and it is most of this group:
%%
%%   * `str_to_utf8` and `str_from_utf8` are the **identity** on a binary,
%%     where JavaScript pays a `TextEncoder` and a `TextDecoder`.
%%   * `str_cmp` is `memcmp`, because UTF-8's byte order *is* codepoint order --
%%     where JavaScript needs §T13's guarded scan, its `<` being code unit order
%%     and the two differing wherever a surrogate is involved.
%%   * `str_find` needs no boundary check at all. D160's rule is that a match
%%     splitting a character is not a match, and on a UTF-8 backend the *types*
%%     enforce it: a needle is a `String`, so its first byte is a lead byte,
%%     and every non-boundary offset in the haystack holds a continuation byte
%%     -- so no needle can begin mid-character, and a match that begins on a
%%     boundary spans whole sequences and so ends on one. The JavaScript
%%     helper's `_Str_splitsPair` loop has nothing to do here. What is *not*
%%     true is the looser claim that a byte search cannot find a character's
%%     bytes inside it: `<<16#9F, 16#99, 16#82>>` is found inside U+1F642 at
%%     offset 1. It is not a `String`, which is the whole of the argument.
%%
%% Every offset a primitive is given came from another primitive in this group
%% or from `str_end`, so it is on a character boundary by construction, which
%% is the precondition the decoding ones are written to.

%% Below this a result is one binary without asking `geng_limits`.
-define(STR_SMALL, 64).
%% The first window a search or a comparison in two parts reads, doubled at
%% each miss.
-define(STR_WINDOW, 16).
%% `rev/1` reverses at most this many bytes as one integer.
-define(REV_CHUNK, 32768).

%% A character is one lead byte and continuations, and only the lead bytes are
%% counted, so the order of `Rev` does not matter.
str_length(S) when erlang:is_binary(S) -> codepoints_in(S, 0);
str_length({gs, R, K}) -> codepoints_in(R, 0) + codepoints_in(K, 0).

%% Each case writes in place when the part it extends is the latest result of
%% an append, and copies when it is not, which is the BEAM's own rule. The
%% shorter operand is the one written: a fold adds to the side its pieces are
%% on, and a string grown at both ends writes at both. Two binaries make two
%% parts only when the first is at most a quarter of the second: a fold from
%% the front is past that after its first few pieces, and before it each copy
%% costs at most five times its piece, so it is linear either way; a join of
%% two halves, as `String.repeat` doubles, stays one binary and is read as one.
%% A string appended to a longer one is copied into one binary, either way
%% round: no fold does that, and the copy costs what reversing it would.
str_append(<<>>, B) -> B;
str_append(A, <<>>) -> A;
str_append(A, B) when erlang:is_binary(A), erlang:is_binary(B) ->
    SA = erlang:byte_size(A),
    Total = SA + erlang:byte_size(B),
    case SA * 5 =< Total andalso Total >= ?STR_SMALL
             andalso Total >= geng_limits:str_parts_from() of
        true -> {gs, rev(A), B};
        false -> <<A/binary, B/binary>>
    end;
str_append(A, {gs, R, K} = B) when erlang:is_binary(A) ->
    case erlang:byte_size(A) =< str_end(B) of
        true -> RA = rev(A), {gs, <<R/binary, RA/binary>>, K};
        false -> FB = str_flat(B), <<A/binary, FB/binary>>
    end;
str_append({gs, R, K} = A, B) when erlang:is_binary(B) ->
    case erlang:byte_size(B) =< str_end(A) of
        true -> {gs, R, <<K/binary, B/binary>>};
        false -> FA = str_flat(A), <<FA/binary, B/binary>>
    end;
str_append({gs, R1, K1} = A, {gs, R2, K2} = B) ->
    case str_end(A) =< str_end(B) of
        true -> RK1 = rev(K1), {gs, <<R2/binary, RK1/binary, R1/binary>>, K2};
        false -> RR2 = rev(R2), {gs, R1, <<K1/binary, RR2/binary, K2/binary>>}
    end.

%% The one binary, which is what leaves Geng (D610) and what the linear
%% readers fold over.
str_flat(S) when erlang:is_binary(S) -> S;
str_flat({gs, R, K}) -> RR = rev(R), <<RR/binary, K/binary>>.

%% Precondition: `0 =< From =< To =< str_end`, both on character boundaries.
%% Inside this module the offsets may be any bytes, as `cmp_from` and the
%% searches cut windows, and the answer is then those bytes.
str_slice(S, From, To) when erlang:is_binary(S) -> binary:part(S, From, To - From);
str_slice({gs, R, K}, From, To) ->
    RL = erlang:byte_size(R),
    if
        To =< RL, To - From =< ?REV_CHUNK ->
            Bits = (To - From) * 8,
            Skip = RL - To,
            <<_:Skip/binary, V:Bits/little, _/binary>> = R,
            <<V:Bits/big>>;
        To =< RL -> rev(binary:part(R, RL - To, To - From));
        From >= RL -> binary:part(K, From - RL, To - From);
        true ->
            Front = rev(binary:part(R, 0, RL - From)),
            Rest = binary:part(K, 0, To - RL),
            <<Front/binary, Rest/binary>>
    end.

%% Two strings of different sizes are different at once, as they were when
%% both were binaries; two of one size are compared a window at a time.
str_eq(A, B) when erlang:is_binary(A), erlang:is_binary(B) -> A =:= B;
str_eq(A, B) -> str_end(A) =:= str_end(B) andalso cmp_from(A, B, 0, ?STR_WINDOW) =:= 0.

%% UTF-8's byte order is codepoint order, and Erlang's `<` on two binaries is
%% byte order with a prefix sorting first -- so D8's rule (`m1b-str.md` §T13)
%% is `memcmp` here and a scan on the other backend.
str_cmp(A, B) when erlang:is_binary(A), erlang:is_binary(B) ->
    if
        A =:= B -> 0;
        A < B -> -1;
        true -> 1
    end;
str_cmp(A, B) -> cmp_from(A, B, 0, ?STR_WINDOW).

%% Byte order from offset `P`, a window of `W` bytes of each at a time, the
%% window doubling, so that the first difference costs about its own offset
%% however long the strings are.
cmp_from(A, B, P, W) ->
    LA = str_end(A) - P,
    LB = str_end(B) - P,
    case erlang:min(W, erlang:min(LA, LB)) of
        0 ->
            if
                LA =:= LB -> 0;
                LA < LB -> -1;
                true -> 1
            end;
        N ->
            X = str_slice(A, P, P + N),
            Y = str_slice(B, P, P + N),
            if
                X =:= Y -> cmp_from(A, B, P + N, W * 2);
                X < Y -> -1;
                true -> 1
            end
    end.

%% A continuation is a Geng function of two arguments, so it is applied one at
%% a time (C3). `/utf8` in a pattern decodes one character, which is the loop
%% JavaScript writes as `for (var c of s)`.
str_foldl({gs, _, _} = S, Acc, F) -> str_foldl(str_flat(S), Acc, F);
str_foldl(<<>>, Acc, _F) -> Acc;
str_foldl(<<C/utf8, Rest/binary>>, Acc, F) -> str_foldl(Rest, (F(C))(Acc), F).

str_foldr(S, Acc, F) ->
    lists:foldr(fun(C, A) -> (F(C))(A) end, Acc, codepoints(str_flat(S))).

%% An `Array Char` is a tuple of integers (C7, C8).
%% `unicode:characters_to_binary/1` answers a tuple rather than a binary when
%% a codepoint cannot be encoded -- a lone surrogate, or anything past
%% U+10FFFF -- exactly as `str_utf8_valid` below says it does, and that tuple
%% would otherwise leave here as a Geng `String`. `Char.fromCode` refuses both
%% ranges, so no well-typed program reaches it; this is here so that a backend
%% that one day does crashes instead of handing a tuple to `String.append`.
%% `dialyzer` over the emitted Erlang is what noticed (§BM26.4).
str_from_codepoints(A) ->
    case unicode:characters_to_binary(arr_to_list(A)) of
        Bin when erlang:is_binary(Bin) -> Bin;
        Other -> erlang:error({geng_crash, {str_from_codepoints, Other}})
    end.

%% D1052 (geng-lang `m4-memory-proofs.md` §MP11): the strings with the
%% separator between each two, as one binary that `iolist_to_binary` sizes
%% before it copies, where a fold of appends copied the result so far at each
%% piece that did not fit the room after it. A piece that is half the result
%% or more is an accumulator being extended, `join "" [ acc, piece ]` in a
%% fold, and that join is appends, which reuse `acc`'s room as the C does.
str_join(Sep, A) ->
    case arr_to_list(A) of
        [] -> <<>>;
        [Only] -> Only;
        [First | Rest] = All ->
            Ends = [str_end(S) || S <- All],
            Total = lists:sum(Ends) + str_end(Sep) * erlang:length(Rest),
            case lists:max(Ends) * 2 >= Total of
                true ->
                    lists:foldl(fun(S, Acc) -> str_append(str_append(Acc, Sep), S) end, First, Rest);
                false ->
                    FS = str_flat(Sep),
                    erlang:iolist_to_binary([str_flat(First) | [[FS, str_flat(S)] || S <- Rest]])
            end
    end.

%% `Bytes` is a binary and a `String` is UTF-8, so these two are the identity
%% on one binary and the whole of the cost is the validity test between them
%% -- which `core` performs, because `str_from_utf8`'s precondition is
%% `str_utf8_valid` and `Bytes.toString` asks first.
str_to_utf8(S) -> str_flat(S).

str_from_utf8(B) -> B.

%% Strict UTF-8: an overlong form, a surrogate codepoint, a value past
%% U+10FFFF and a truncated sequence are each invalid, which is what
%% `TextDecoder`'s `fatal` mode refuses and what D209 keeps out of a `String`.
%% `unicode:characters_to_binary/3` is that test and answers a tuple rather
%% than a binary when it fails.
str_utf8_valid(B) ->
    case unicode:characters_to_binary(B, utf8, utf8) of
        Bin when erlang:is_binary(Bin) -> true;
        _ -> false
    end.

str_end(S) when erlang:is_binary(S) -> erlang:byte_size(S);
str_end({gs, R, K}) -> erlang:byte_size(R) + erlang:byte_size(K).

%% -1 when absent, as `indexOf` answers. The offsets are clamped the way
%% JavaScript clamps them, and an empty needle is found at the clamped offset,
%% because `"abc".indexOf("", 9)` is 3 and `binary:match/3` raises on an empty
%% pattern instead. A needle in two parts is made one binary: it is read whole
%% at every step of the search anyway.
str_find(S, Needle0, From) ->
    Needle = str_flat(Needle0),
    Len = str_end(S),
    At = clamp(From, Len),
    case Needle of
        <<>> ->
            At;
        _ when erlang:is_binary(S) ->
            case binary:match(S, Needle, [{scope, {At, Len - At}}]) of
                nomatch -> -1;
                {Found, _} -> Found
            end;
        _ ->
            find_from(S, Needle, At, Len, ?STR_WINDOW)
    end.

%% In `Rev`, a window of starts `P` to `P + W - 1` at a time, the window
%% doubling, so a match costs about its distance from `P`; past the split,
%% `binary:match` over `Back` itself.
find_from({gs, R, K} = S, Needle, P, Len, W) ->
    RL = erlang:byte_size(R),
    NL = erlang:byte_size(Needle),
    if
        P + NL > Len ->
            -1;
        P >= RL ->
            case binary:match(K, Needle, [{scope, {P - RL, Len - P}}]) of
                nomatch -> -1;
                {Found, _} -> Found + RL
            end;
        true ->
            Window = str_slice(S, P, erlang:min(Len, P + W + NL - 1)),
            case binary:match(Window, Needle) of
                {Found, _} -> P + Found;
                nomatch -> find_from(S, Needle, P + W, Len, W * 2)
            end
    end.

%% The last match whose *start* is at or before `From`, which is what
%% `lastIndexOf` answers and which may end past it. `binary:matches/2` is not
%% this: it answers non-overlapping matches, so `"aaa"` and `"aa"` would lose
%% the one at offset 1. This walks forward from the front and keeps the last
%% one in range, stopping as soon as a match starts past it. In two parts the
%% same walk runs over a window of starts ending at `From`, the window
%% doubling as it moves towards the front.
str_find_last(S, Needle0, From) ->
    Needle = str_flat(Needle0),
    Len = str_end(S),
    At = clamp(From, Len),
    case Needle of
        <<>> -> At;
        _ when erlang:is_binary(S) -> last_match(S, Needle, At, Len, 0, -1);
        _ -> last_from(S, Needle, At, Len, ?STR_WINDOW)
    end.

last_from(S, Needle, At, Len, W) ->
    Lo = erlang:max(0, At - W + 1),
    Window = str_slice(S, Lo, erlang:min(Len, At + erlang:byte_size(Needle))),
    case last_match(Window, Needle, At - Lo, erlang:byte_size(Window), 0, -1) of
        -1 when Lo =:= 0 -> -1;
        -1 -> last_from(S, Needle, Lo - 1, Len, W * 2);
        Found -> Lo + Found
    end.

last_match(S, Needle, Limit, Len, From, Best) when From =< Len ->
    case binary:match(S, Needle, [{scope, {From, Len - From}}]) of
        nomatch -> Best;
        {Found, _} when Found > Limit -> Best;
        {Found, _} -> last_match(S, Needle, Limit, Len, Found + 1, Found)
    end;
last_match(_S, _Needle, _Limit, _Len, _From, Best) ->
    Best.

clamp(N, _Len) when N < 0 -> 0;
clamp(N, Len) when N > Len -> Len;
clamp(N, _Len) -> N.

%% §Z3's one conversion: an offset to the codepoint index D8's API speaks in.
%% On JavaScript it counts surrogate pairs; here it counts characters. The
%% first `Offset` bytes of a two-part string are the last `Offset` of `Rev`
%% while they are inside it.
%% An offset past the end is the end, as `String` promises (geng-lang
%% `m4-lemmas.md` §LM57).
str_offset_to_index(S, Offset) when erlang:is_binary(S) ->
    codepoints_in(binary:part(S, 0, erlang:min(Offset, erlang:byte_size(S))), 0);
str_offset_to_index({gs, R, K}, At) ->
    RL = erlang:byte_size(R),
    Offset = erlang:min(At, RL + erlang:byte_size(K)),
    case Offset =< RL of
        true -> codepoints_in(binary:part(R, RL - Offset, Offset), 0);
        false -> codepoints_in(R, 0) + codepoints_in(binary:part(K, 0, Offset - RL), 0)
    end.

%% The width of the sequence that starts at `Offset`, read from its lead byte.
%% A byte in `[16#80, 16#BF]` is a continuation and cannot start a sequence, so
%% the second clause is `[16#C0, 16#DF]` and no guard is needed for it.
str_next(S, Offset) -> Offset + width(byte(S, Offset)).

width(C) when C < 16#80 -> 1;
width(C) when C < 16#E0 -> 2;
width(C) when C < 16#F0 -> 3;
width(_) -> 4.

str_prev(S, Offset) -> back_over_continuations(S, Offset - 1).

back_over_continuations(S, At) ->
    case byte(S, At) band 16#C0 of
        16#80 -> back_over_continuations(S, At - 1);
        _ -> At
    end.

%% The byte at an offset: in `Rev`, mirrored.
byte(S, At) when erlang:is_binary(S) -> binary:at(S, At);
byte({gs, R, K}, At) ->
    RL = erlang:byte_size(R),
    case At < RL of
        true -> binary:at(R, RL - 1 - At);
        false -> binary:at(K, At - RL)
    end.

%% The sub-binary is a view and not a copy, so this is the decode and nothing
%% else.
str_char_at(S, Offset) when erlang:is_binary(S) ->
    <<_:Offset/binary, C/utf8, _/binary>> = S,
    C;
str_char_at({gs, R, K}, Offset) ->
    RL = erlang:byte_size(R),
    case Offset >= RL of
        true ->
            Skip = Offset - RL,
            <<_:Skip/binary, C/utf8, _/binary>> = K,
            C;
        false ->
            %% A split is always between two characters, since every append
            %% joins whole strings, so the character is all in `Rev`, its lead
            %% byte at the mirrored offset and its continuations before it.
            %% A `String` is valid UTF-8 (D209), so this is the decode alone.
            At = RL - 1 - Offset,
            case binary:at(R, At) of
                B0 when B0 < 16#80 ->
                    B0;
                B0 when B0 < 16#E0 ->
                    ((B0 band 16#1F) bsl 6) bor (binary:at(R, At - 1) band 16#3F);
                B0 when B0 < 16#F0 ->
                    ((B0 band 16#0F) bsl 12) bor ((binary:at(R, At - 1) band 16#3F) bsl 6)
                        bor (binary:at(R, At - 2) band 16#3F);
                B0 ->
                    ((B0 band 16#07) bsl 18) bor ((binary:at(R, At - 1) band 16#3F) bsl 12)
                        bor ((binary:at(R, At - 2) band 16#3F) bsl 6) bor (binary:at(R, At - 3) band 16#3F)
            end
    end.

%% A character is one lead byte and zero or more continuation bytes, so
%% counting characters is counting the bytes that are not continuations --
%% which needs no decoding and is total on any binary.
codepoints_in(<<>>, N) -> N;
codepoints_in(<<C, Rest/binary>>, N) when C band 16#C0 =:= 16#80 ->
    codepoints_in(Rest, N);
codepoints_in(<<_, Rest/binary>>, N) -> codepoints_in(Rest, N + 1).

codepoints(<<>>) -> [];
codepoints(<<C/utf8, Rest/binary>>) -> [C | codepoints(Rest)].

%% A binary's bytes in the opposite order, as one integer read little-endian
%% and written big-endian, which is the fastest of the four ways measured
%% (`bench/beam-string/`), a chunk at a time past `?REV_CHUNK`.
rev(B) when erlang:byte_size(B) =< ?REV_CHUNK ->
    Bits = erlang:bit_size(B),
    <<X:Bits/little>> = B,
    <<X:Bits/big>>;
rev(B) ->
    erlang:list_to_binary(rev_chunks(B, [])).

rev_chunks(<<C:?REV_CHUNK/binary, Rest/binary>>, Acc) -> rev_chunks(Rest, [rev(C) | Acc]);
rev_chunks(C, Acc) -> [rev(C) | Acc].

%% -- ArrOp -------------------------------------------------------------------
%%
%% `core.md` publishes the JavaScript cost model for `Array`, and an Erlang
%% tuple reproduces it for reads: `element/2` is O(1). Building a new tuple is
%% O(n), so on a tuple alone every push, slice and set copies the array and a
%% loop of them is quadratic (geng-lang m3-pushlast.md §PL2). D239 puts every
%% bound in Geng, so an index here is in range and a splice bound is clamped
%% already.
%%
%% So an `Array` is a tuple, or -- once it is at least
%% `geng_limits:arr_tree_from()` long and has been grown, sliced or set -- a
%% tree (m3-pushlast.md §PL20):
%%
%%     [{Cnt, Start, Shift, Root, Tail}]
%%
%% a persistent 32-way vector, as Clojure's and Elm's are, with a start
%% offset. Its live elements are the slots [Start, Start + Cnt) of the tree;
%% the last up to 32 slots are `Tail`, a tuple of their own, and the rest are
%% in `Root`, tuples 32 wide (each sized to what it holds) `Shift` bits deep.
%% A push at the end appends to `Tail`, or moves a full tail into the tree; a
%% push at the front writes slot Start - 1, and when Start is 0 the tree gains
%% a root with the old one as its last child, so there is room at the front
%% again. A slice moves Start, or pops a few slots off the end. Each copies a
%% path of 32-wide tuples, O(log32 n), and every old version stays as it was,
%% so a push onto a version pushed onto before is as cheap as the first.
%%
%% It is a list of one so that `is_tuple` tells the two forms apart: any
%% tuple is an `Array`. (An improper list, a word shorter, is what `dialyzer`
%% warns of at every cons.) An array shorter than `arr_tree_from()` is always a
%% tuple, so the tuple patterns `Emit` writes for array patterns never meet a
%% tree, as D609's rule keeps string patterns off a two-part string.

-define(W, 32).
%% What `arr_tree_from()` is at the least, so a short append need not ask.
-define(TREE_FROM_LEAST, 64).
%% The largest tuple the BEAM makes, 2^24 - 1. An array longer than it is a
%% tree whatever made it (D605, D717).
-define(TUPLE_MAX, 16#FFFFFF).

tree_from() -> geng_limits:arr_tree_from().

arr_length(A) when erlang:is_tuple(A) -> erlang:tuple_size(A);
arr_length([{Cnt, _, _, _, _}]) -> Cnt.

%% Precondition: `0 =< I < length`.
arr_get(A, I) when erlang:is_tuple(A) -> erlang:element(I + 1, A);
arr_get(G, I) -> ga_get(G, I).

%% `Array.with(i, v)`. A long tuple is made a tree first: that costs what the
%% `setelement` would have, and the sets after it cost a path each.
arr_set(A, I, V) when erlang:is_tuple(A) ->
    case erlang:tuple_size(A) >= tree_from() of
        true -> ga_set(ga_from_tuple(A), I, V);
        false -> erlang:setelement(I + 1, A, V)
    end;
arr_set(G, I, V) -> ga_set(G, I, V).

%% Precondition: `0 =< From =< To =< length`. A short result is a tuple; a
%% long one is a view of a tree. A tuple is made a tree only when the slice
%% drops at most 32 elements, which is what a walk by `popFirst`, `popLast` or
%% `dropFirst 1` does each step; any other slice of a tuple copies its range,
%% as it always has, so a short slice of a long array costs its own length
%% (geng-lang m3-sweep.md §SW12.2 item 4) and a one-off slice no more than it
%% did.
arr_slice(A, From, To) ->
    L = To - From,
    N = arr_length(A),
    T = tree_from(),
    if
        L =:= N -> A;
        L < T -> erlang:list_to_tuple(range_list(A, From, To));
        erlang:is_tuple(A), N - L > ?W -> erlang:list_to_tuple(range_list(A, From, To));
        erlang:is_tuple(A) -> ga_view(ga_from_tuple(A), From, To);
        true -> ga_view(A, From, To)
    end.

%% Two tuples, neither of them short and the shorter at least a quarter of the
%% longer, are joined as one tuple, as they always were. Otherwise the shorter
%% side is pushed onto the longer, one element at a time: `acc ++ [ x ]` and
%% `[ x ] ++ acc` on a long array, or anything joined to a tree. The quarter is
%% what keeps `acc ++ chunk` in a loop linear: two tuples of any lengths over
%% 32 were joined whole, so an accumulator grown by chunks of 33 or more stayed
%% a tuple copied at every step (geng-lang m3-cost.md §CO4, D752), while a
%% join of comparable halves, or an array doubled, still costs its length and
%% keeps its reads O(1).
arr_append(A, B) when erlang:is_tuple(A), erlang:is_tuple(B),
                      erlang:tuple_size(A) > ?W, erlang:tuple_size(B) > ?W,
                      erlang:tuple_size(A) + erlang:tuple_size(B) =< ?TUPLE_MAX,
                      4 * erlang:tuple_size(A) >= erlang:tuple_size(B),
                      4 * erlang:tuple_size(B) >= erlang:tuple_size(A) ->
    erlang:list_to_tuple(erlang:tuple_to_list(A) ++ erlang:tuple_to_list(B));
arr_append(A, B) ->
    LA = arr_length(A),
    LB = arr_length(B),
    if
        LB =:= 0 -> A;
        LA =:= 0 -> B;
        LA + LB < ?TREE_FROM_LEAST -> erlang:list_to_tuple(arr_to_list(A) ++ arr_to_list(B));
        true ->
            case LA + LB < tree_from() of
                true -> erlang:list_to_tuple(arr_to_list(A) ++ arr_to_list(B));
                false when LB =< LA -> lists:foldl(fun(X, G) -> ga_push(G, X) end, as_tree(A), arr_to_list(B));
                false -> lists:foldl(fun(X, G) -> ga_push_first(G, X) end, as_tree(B), lists:reverse(arr_to_list(A)))
            end
    end.

%% `toSpliced(i, 0, v)` and `toSpliced(i, 1)`, which the BEAM has as BIFs of
%% its own for a tuple; a tree is copied, as a tuple is, unless the change is
%% at an end.
arr_insert(A, I, V) when erlang:is_tuple(A), erlang:tuple_size(A) < ?TUPLE_MAX ->
    erlang:insert_element(I + 1, A, V);
arr_insert(A, I, V) when erlang:is_tuple(A) -> arr_insert(ga_from_tuple(A), I, V);
arr_insert([{Cnt, _, _, _, _}] = G, Cnt, V) -> ga_push(G, V);
arr_insert(G, 0, V) -> ga_push_first(G, V);
arr_insert(G, I, V) ->
    {H, T} = lists:split(I, arr_to_list(G)),
    ga_from_list(H ++ [V | T]).

arr_remove(A, I) when erlang:is_tuple(A) -> erlang:delete_element(I + 1, A);
arr_remove([{Cnt, _, _, _, _}] = G, I) -> arr_slice_remove(G, I, Cnt).

arr_slice_remove(G, 0, Cnt) -> arr_slice(G, 1, Cnt);
arr_slice_remove(G, I, Cnt) when I =:= Cnt - 1 -> arr_slice(G, 0, I);
arr_slice_remove(G, I, _Cnt) ->
    {H, [_ | T]} = lists:split(I, arr_to_list(G)),
    norm(ga_from_list(H ++ T)).

%% The runtime's own reads of a whole array.
arr_to_list(A) when erlang:is_tuple(A) -> erlang:tuple_to_list(A);
arr_to_list([{Cnt, _, _, _, _}] = G) -> range_list(G, 0, Cnt).

%% An array of a list's elements: a tuple if one can hold them, and a tree
%% past the largest tuple (D605), so that what the runtime and the externs hand
%% Geng has no limit either.
arr_from_list(L) ->
    case erlang:length(L) > ?TUPLE_MAX of
        true -> ga_from_list(L);
        false -> erlang:list_to_tuple(L)
    end.

range_list(A, From, To) when erlang:is_tuple(A) -> tuple_range(A, From + 1, To, []);
range_list(G, From, To) -> lists:reverse(ga_fold(fun(X, L) -> [X | L] end, [], G, From, To)).

tuple_range(A, Low, I, Acc) when I >= Low -> tuple_range(A, Low, I - 1, [erlang:element(I, A) | Acc]);
tuple_range(_, _, _, Acc) -> Acc.

as_tree(A) when erlang:is_tuple(A) -> ga_from_tuple(A);
as_tree(G) -> G.

%% A tree that has shrunk below `arr_tree_from()` is a tuple again.
norm([{Cnt, _, _, _, _}] = G) ->
    case Cnt < tree_from() of
        true -> erlang:list_to_tuple(range_list(G, 0, Cnt));
        false -> G
    end;
norm(A) -> A.

%% THE TREE

ga_tailoff(End) -> ((End - 1) bsr 5) bsl 5.

ga_get([{Cnt, Start, Shift, Root, Tail}], I) ->
    J = Start + I,
    Off = ga_tailoff(Start + Cnt),
    case J >= Off of
        true -> erlang:element(J - Off + 1, Tail);
        false -> ga_lookup(Root, Shift, J)
    end.

ga_lookup(Node, 0, I) -> erlang:element((I band 31) + 1, Node);
ga_lookup(Node, Level, I) -> ga_lookup(erlang:element(((I bsr Level) band 31) + 1, Node), Level - 5, I).

ga_push([{Cnt, Start, Shift, Root, Tail}], X) ->
    End = Start + Cnt,
    case End - ga_tailoff(End) < ?W of
        true ->
            [{Cnt + 1, Start, Shift, Root, erlang:append_element(Tail, X)}];
        false ->
            case (End bsr 5) > (1 bsl Shift) of
                true ->
                    [{Cnt + 1, Start, Shift + 5, {Root, ga_new_path(Shift, Tail)}, {X}}];
                false ->
                    [{Cnt + 1, Start, Shift, ga_push_tail(End, Shift, Root, Tail), {X}}]
            end
    end.

ga_new_path(0, Node) -> Node;
ga_new_path(Level, Node) -> {ga_new_path(Level - 5, Node)}.

ga_push_tail(End, Level, Parent, TailNode) ->
    Sub = ((End - 1) bsr Level) band 31,
    Insert =
        case Level of
            5 -> TailNode;
            _ when Sub < erlang:tuple_size(Parent) ->
                ga_push_tail(End, Level - 5, erlang:element(Sub + 1, Parent), TailNode);
            _ -> ga_new_path(Level - 5, TailNode)
        end,
    ga_put_child(Parent, Sub, Insert).

%% A child at Sub: appended when Sub is one past the end, padded with empty
%% subtrees when it is further.
ga_put_child(Node, Sub, X) when Sub < erlang:tuple_size(Node) -> erlang:setelement(Sub + 1, Node, X);
ga_put_child(Node, Sub, X) when Sub =:= erlang:tuple_size(Node) -> erlang:append_element(Node, X);
ga_put_child(Node, Sub, X) -> ga_put_child(erlang:append_element(Node, {}), Sub, X).

ga_push_first([{Cnt, 0, Shift, Root, Tail}], X) ->
    Delta = 31 bsl (Shift + 5),
    Root1 = erlang:append_element(erlang:make_tuple(31, {}), Root),
    ga_push_first([{Cnt, Delta, Shift + 5, Root1, Tail}], X);
ga_push_first([{Cnt, Start, Shift, Root, Tail}], X) ->
    J = Start - 1,
    Off = ga_tailoff(Start + Cnt),
    case J >= Off of
        true -> [{Cnt + 1, J, Shift, Root, erlang:setelement(J - Off + 1, Tail, X)}];
        false -> [{Cnt + 1, J, Shift, ga_assoc(Root, Shift, J, X), Tail}]
    end.

ga_set([{Cnt, Start, Shift, Root, Tail}], I, X) ->
    J = Start + I,
    Off = ga_tailoff(Start + Cnt),
    case J >= Off of
        true -> [{Cnt, Start, Shift, Root, erlang:setelement(J - Off + 1, Tail, X)}];
        false -> [{Cnt, Start, Shift, ga_assoc(Root, Shift, J, X), Tail}]
    end.

%% A write at I, making the path where the front is still empty.
ga_assoc(Node, 0, I, X) ->
    Leaf = case erlang:tuple_size(Node) of 0 -> erlang:make_tuple(?W, undefined); _ -> Node end,
    erlang:setelement((I band 31) + 1, Leaf, X);
ga_assoc(Node, Level, I, X) ->
    S = (I bsr Level) band 31,
    Child = case S < erlang:tuple_size(Node) of true -> erlang:element(S + 1, Node); false -> {} end,
    ga_put_child(Node, S, ga_assoc(Child, Level - 5, I, X)).

ga_leaf_for(Node, 0, _I) -> Node;
ga_leaf_for(Node, Level, I) -> ga_leaf_for(erlang:element(((I bsr Level) band 31) + 1, Node), Level - 5, I).

%% The last element off, Cnt >= 2.
ga_pop([{Cnt, Start, Shift, Root, Tail}]) ->
    End = Start + Cnt,
    case End - ga_tailoff(End) > 1 of
        true ->
            [{Cnt - 1, Start, Shift, Root, erlang:delete_element(erlang:tuple_size(Tail), Tail)}];
        false ->
            NewTail = ga_leaf_for(Root, Shift, End - 2),
            Root1 = case ga_pop_tail(End, Shift, Root) of nil -> {}; R -> R end,
            [{Cnt - 1, Start, Shift, Root1, NewTail}]
    end.

ga_pop_tail(End, Level, Node) ->
    Sub = ((End - 2) bsr Level) band 31,
    if
        Level > 5 ->
            case ga_pop_tail(End, Level - 5, erlang:element(Sub + 1, Node)) of
                nil when Sub =:= 0 -> nil;
                nil -> erlang:delete_element(Sub + 1, Node);
                Child -> erlang:setelement(Sub + 1, Node, Child)
            end;
        Sub =:= 0 -> nil;
        true -> erlang:delete_element(Sub + 1, Node)
    end.

%% Elements [From, To) of a tree at least `arr_tree_from()` long. Up to 32
%% are popped off the end; more are copied. A view that would keep under a
%% quarter of its slots live is copied, as D705 does natively, which bounds
%% what a dropped front keeps alive and keeps a `popFirst` walk linear.
ga_view([{Cnt, _, _, _, _}] = G, From, To) when Cnt - To > ?W ->
    ga_from_list(range_list(G, From, To));
ga_view([{Cnt, _, _, _, _}] = G, From, To) when To < Cnt ->
    ga_view(ga_pop(G), From, To);
ga_view([{Cnt, Start, Shift, Root, Tail}] = G, From, To) ->
    L = To - From,
    case L * 4 < Start + Cnt andalso Start + Cnt > ?W * 4 of
        true -> ga_from_list(range_list(G, From, To));
        false -> [{L, Start + From, Shift, Root, Tail}]
    end.

%% Folds elements [From, To) of a tree, in order.
ga_fold(_F, Acc, _G, From, To) when From >= To -> Acc;
ga_fold(F, Acc, [{Cnt, Start, Shift, Root, Tail}], From, To) ->
    End = Start + Cnt,
    Off = ga_tailoff(End),
    Lo = Start + From,
    Hi = Start + To,
    Acc1 = case Lo < Off of
               true -> ga_fold_node(F, Acc, Root, Shift, 0, Lo, erlang:min(Hi, Off));
               false -> Acc
           end,
    case Hi > Off of
        true -> ga_fold_tuple(F, Acc1, Tail, erlang:max(Lo, Off) - Off + 1, Hi - Off);
        false -> Acc1
    end.

ga_fold_node(F, Acc, Leaf, 0, Base, Lo, Hi) ->
    ga_fold_tuple(F, Acc, Leaf, erlang:max(Lo - Base, 0) + 1, erlang:min(Hi - Base, ?W));
ga_fold_node(F, Acc, Node, Level, Base, Lo, Hi) ->
    Span = 1 bsl Level,
    First = erlang:max((Lo - Base) bsr Level, 0),
    ga_fold_children(F, Acc, Node, Level, Base, Lo, Hi, First, Span).

ga_fold_children(F, Acc, Node, Level, Base, Lo, Hi, I, Span)
  when I < erlang:tuple_size(Node), Base + I * Span < Hi ->
    Acc1 = ga_fold_node(F, Acc, erlang:element(I + 1, Node), Level - 5, Base + I * Span, Lo, Hi),
    ga_fold_children(F, Acc1, Node, Level, Base, Lo, Hi, I + 1, Span);
ga_fold_children(_, Acc, _, _, _, _, _, _, _) -> Acc.

ga_fold_tuple(F, Acc, T, I, Last) when I =< Last -> ga_fold_tuple(F, F(erlang:element(I, T), Acc), T, I + 1, Last);
ga_fold_tuple(_, Acc, _, _, _) -> Acc.

%% A tuple made a tree in one pass: its 32-element chunks are the leaves, the
%% last chunk (1 to 32 elements) the tail.
ga_from_tuple(T) ->
    N = erlang:tuple_size(T),
    Off = ga_tailoff(N),
    Tail = erlang:list_to_tuple(tuple_range(T, Off + 1, N, [])),
    Leaves = [erlang:list_to_tuple(tuple_range(T, S, S + 31, [])) || S <- lists:seq(1, Off, ?W)],
    {Shift, Root} = ga_build(Leaves, 5),
    [{N, 0, Shift, Root, Tail}].

%% A list of at least one element made a tree in one pass, without a tuple of
%% the whole of it between, which past `?TUPLE_MAX` there could not be.
ga_from_list(L) ->
    {Leaves, Tail, N} = ga_chunks(L, 0, []),
    {Shift, Root} = ga_build(Leaves, 5),
    [{N, 0, Shift, Root, Tail}].

%% The 32-element leaves in order, and the last chunk, 1 to 32 elements, as
%% the tail.
ga_chunks(L, N, Acc) ->
    case ga_take(L, 0, []) of
        {Chunk, K, []} -> {lists:reverse(Acc), erlang:list_to_tuple(Chunk), N + K};
        {Chunk, _, Rest} -> ga_chunks(Rest, N + ?W, [erlang:list_to_tuple(Chunk) | Acc])
    end.

ga_take(Rest, ?W, Acc) -> {lists:reverse(Acc), ?W, Rest};
ga_take([], K, Acc) -> {lists:reverse(Acc), K, []};
ga_take([X | Rest], K, Acc) -> ga_take(Rest, K + 1, [X | Acc]).

ga_build([], Shift) -> {Shift, {}};
ga_build(Nodes, Shift) when erlang:length(Nodes) =< ?W -> {Shift, erlang:list_to_tuple(Nodes)};
ga_build(Nodes, Shift) -> ga_build(ga_chunk(Nodes), Shift + 5).

ga_chunk([]) -> [];
ga_chunk(L) when erlang:length(L) =< ?W -> [erlang:list_to_tuple(L)];
ga_chunk(L) -> {H, T} = lists:split(?W, L), [erlang:list_to_tuple(H) | ga_chunk(T)].

%% -- BytesOp -----------------------------------------------------------------
%%
%% D233's group (`m1b-bytes-prim.md` §BY4). A `Bytes` is a binary, where
%% JavaScript needs a `DataView` over its own slice of a buffer, so five of the
%% eight are one call each and `bytes_slice` is O(1) in both -- an Erlang
%% sub-binary is a view, as a `DataView` is.
%%
%% Equality is content and not identity, which a binary gives for nothing:
%% `=:=` compares two sub-binaries of different buffers by their bytes, and
%% JavaScript has to write the loop (core#137).
%%
%% Three of the twelve codes are retired with no type -- `bytes_append`,
%% `bytes_cmp`, `bytes_to_array` -- so no `core` declares them and there is
%% nothing here to call. `bytes_from_array` was the fourth until D1018 gave it
%% a type again (geng-lang m4-puritty.md §VA47).

bytes_length(B) -> erlang:byte_size(B).

%% Precondition: `0 =< I < length`.
bytes_get_u8(B, I) -> binary:at(B, I).

%% Precondition: `0 =< From =< To =< length`.
bytes_slice(B, From, To) -> binary:part(B, From, To - From).

%% Dnene27: the first index from `From`, below `Stop` and the length, whose
%% byte is outside `Lo..Hi` (both included); `From` when there is none to look
%% at (geng-lang m3-bytes-access.md §BA19).
bytes_span_within(B, Lo, Hi, From, Stop) ->
    End = erlang:min(Stop, erlang:byte_size(B)),
    I = erlang:max(From, 0),
    if
        I >= End -> From;
        true -> span_within(B, Lo, Hi, I, End)
    end.

span_within(B, Lo, Hi, I, End) when I < End ->
    C = binary:at(B, I),
    if
        C >= Lo, C =< Hi -> span_within(B, Lo, Hi, I + 1, End);
        true -> I
    end;
span_within(_B, _Lo, _Hi, I, _End) -> I.

bytes_eq(A, B) -> A =:= B.

%% D1018: an `Array UInt8`'s bytes, a tuple or a tree, each element 0..255.
bytes_from_array(A) -> erlang:list_to_binary(arr_to_list(A)).

%% BYTES.OWNED (D1031, geng-lang m4-owned-pages.md §OP13). A binary, as
%% `Bytes` is: an owned value is only read once it is made, so nothing here
%% differs from `Bytes` but how it is made. `bo_to_bytes` answers it as it is
%% and `bo_drop` its value, since a binary is the collector's to free; only
%% natively is an owned value's block given back where it is dropped.

%% A builder of `UInt8`s, a tree, as its bytes.
bo_from_builder(T) -> erlang:list_to_binary(arr_to_list(tr_to_array(T))).

bo_length(O) -> erlang:byte_size(O).

%% Precondition: `0 =< I < length`.
bo_get_u8(O, I) -> binary:at(O, I).

%% Precondition: `0 =< From =< To =< length`. Pushed as `tr_append_slice`
%% pushes a builder's slots.
bo_append_to(T, _O, From, To) when To =< From -> T;
bo_append_to({geng_tr, Live, G, F}, O, From, To) ->
    Run = erlang:binary_to_list(binary:part(O, From, To - From)),
    tr_write_list(Live + To - From, G, F, Live, Run).

%% Precondition: `0 =< N =< length`. A sub-binary, which keeps the whole of
%% what it was cut from alive, as a view of `Bytes` does.
bo_take_first(O, N) -> binary:part(O, 0, N).

bo_to_bytes(O) -> O.

bo_drop(_O, V) -> V.

%% THE BYTES TRANSIENT.
%%
%% JavaScript's is a `DataView` it mutates in place. The BEAM has no mutable
%% binary, and a splice per byte would make `Bytes.Encode.encode` quadratic, so
%% this is **a binary holding the prefix that has been written**, with the
%% declared size carried beside it:
%%
%%     {geng_bt, Size, Filled}
%%
%% A write at `byte_size(Filled)` is `<<Filled/binary, Chunk/binary>>`, which
%% the emulator does in place and grows geometrically -- the same amortized
%% O(1) an append to a `DataView` would be. A write before the end splices and
%% a write past it pads with zeroes first, both O(n), and neither is what
%% `core` does: `Bytes.Encode.write` works each write's offset out from the
%% widths before it, so the offsets arrive in order and contiguous, and
%% `Bytes.flatten` walks its pieces the same way. The other two shapes are here
%% because a transient is a value and nothing checks how it is used (D240), not
%% because anything reaches them.
%%
%% `bt_to_bytes` pads to `Size`, which is `bt_new`'s zero-filled buffer arriving
%% at the end rather than at the beginning. A `Filled` longer than `Size` is a
%% precondition violation and raises here rather than answering a `Bytes` of
%% the wrong length.

%% A size below 0 stands for one past 2^31 - 1, which ends the program naming
%% the limit (D863, geng-lang m4-refine.md §RF32).
bt_new(Size) when Size < 0 -> erlang:error({geng_limit, <<"Bytes: the result is longer than 2^31 - 1 bytes">>});
bt_new(Size) -> {geng_bt, Size, <<>>}.

bt_set_u8({geng_bt, Size, Filled}, I, V) -> {geng_bt, Size, poke(Filled, I, <<V>>)}.

bt_set_bytes({geng_bt, Size, Filled}, I, B) -> {geng_bt, Size, poke(Filled, I, B)}.

%% D863: the length `bt_new` was given, the checker's measure
%% `Bytes.Transient.length` (geng-lang m4-refine.md §RF32).
bt_length({geng_bt, Size, _}) -> Size.

bt_to_bytes({geng_bt, Size, Filled}) when erlang:byte_size(Filled) =:= Size ->
    Filled;
bt_to_bytes({geng_bt, Size, Filled}) ->
    <<Filled/binary, 0:((Size - erlang:byte_size(Filled)) * 8)>>.

poke(Filled, I, Chunk) ->
    End = erlang:byte_size(Filled),
    if
        %% The append, which is every write `core` makes.
        I =:= End ->
            <<Filled/binary, Chunk/binary>>;
        I > End ->
            <<Filled/binary, 0:((I - End) * 8), Chunk/binary>>;
        true ->
            Over = I + erlang:byte_size(Chunk),
            Head = binary:part(Filled, 0, I),
            case Over < End of
                true ->
                    Tail = binary:part(Filled, Over, End - Over),
                    <<Head/binary, Chunk/binary, Tail/binary>>;
                false ->
                    <<Head/binary, Chunk/binary>>
            end
    end.

%% -- TransientOp -------------------------------------------------------------
%%
%% C7's transient, D236's seven. JavaScript's is a JS array it mutates when it
%% owns it and copies when the transient has escaped, so the type is
%% *persistent* even though the common use is linear -- a transient read after
%% being passed on answers what it held, at the cost of a copy.
%%
%% An immutable structure is that contract for nothing, and the question is
%% only which one. A flat tuple is wrong: `setelement/3` copies, so
%% `Array.sort`'s merge passes, which are `tr_get` and `tr_set` over the whole
%% array log n times, would be O(n^2 log n). It is the `Array`'s own tree
%% (m3-pushlast.md §PL21, D717), where it was stdlib's `array` until then,
%% whose push costs 2.5 times a push onto the tree (§PL20.2):
%%
%%     {geng_tr, Live, G, Focus}
%%
%% `G` is `empty` or a tree of at least `Live` slots, and `Focus` the leaf
%% being written (THE FOCUS, below) or `none`. `Live` is beside it
%% because `tr_set` may write past it and must not move it, as JavaScript's
%% `trSet` does not; the slots it skips hold `undefined`, and `tr_to_array`
%% leaves the slots past `Live` out. Nothing in `core` writes past `Live`
%% today: `Array.sort`'s two transients are each the whole array.
%%
%% `tr_from_array` of a tree is the tree itself, persistence being what makes
%% the copy unnecessary, and of a long tuple one pass over it. `tr_to_array`
%% answers a tuple if the array is short, and otherwise a tuple too, as
%% an array made whole is (§PL20.3), unless it is past `?TUPLE_MAX`.
%%
%% `tr_new`'s argument is a capacity hint on JavaScript, and `Array.flatten`
%% passes 0 and then pushes; a tree needs no capacity.

tr_new(_Capacity) -> {geng_tr, 0, empty, none}.

%% Dnene5: `tr_new`, where a count below 0 stands for one past 2^31 - 1 and
%% ends the program naming the limit, as `bt_new` does for bytes (geng-lang
%% m4-refine.md §RF41).
tr_new_or_crash(Capacity) when Capacity < 0 ->
    erlang:error({geng_limit, <<"Array: the result is longer than 2^31 - 1 elements">>});
tr_new_or_crash(Capacity) -> tr_new(Capacity).

tr_from_array(A) when A =:= {} -> {geng_tr, 0, empty, none};
tr_from_array(A) when erlang:is_tuple(A) -> {geng_tr, erlang:tuple_size(A), ga_from_tuple(A), none};
tr_from_array([{Cnt, _, _, _, _}] = G) -> {geng_tr, Cnt, G, none}.

tr_push({geng_tr, Live, G, F}, V) -> tr_write(Live + 1, G, F, Live, V).

%% `Live` is unchanged, as JavaScript's `trSet` leaves it.
tr_set({geng_tr, Live, G, F}, I, V) -> tr_write(Live, G, F, I, V).

tr_get({geng_tr, _Live, [{_, Start, _, _, _}], {Base, Leaf}}, I)
  when Start + I >= Base, Start + I < Base + ?W ->
    erlang:element(Start + I - Base + 1, Leaf);
tr_get({geng_tr, _Live, G, _F}, I) -> ga_get(G, I).

tr_length({geng_tr, Live, _G, _F}) -> Live.

%% Slots `From` up to `To` as an array, the transient as it was
%% (m4-puritty.md §VA16).
tr_slice(_T, From, To) when To =< From -> {};
tr_slice({geng_tr, _Live, G, F}, From, To) ->
    arr_from_list(range_list(tr_flush(G, F), From, To)).

tr_to_array({geng_tr, 0, _, _}) -> {};
tr_to_array({geng_tr, Live, G0, F}) ->
    case tr_flush(G0, F) of
        [{Live, _, _, _, _}] = G -> tr_whole(G);
        G -> arr_from_list(range_list(G, 0, Live))
    end.

%% THE FOCUS. A write to a leaf in the root is a `setelement` of the leaf,
%% held beside the tree as `{Base, Leaf}`, Base its first slot; the leaf goes
%% back into the tree, one path copied, only when a write lands in another
%% leaf, or the transient is read whole. A merge pass writes its slots in
%% order, so 32 writes copy one path, where a write straight into the tree
%% copies a path each: `Array.sort` on the tree was half as slow again as on
%% stdlib's `array` until the focus (m3-pushlast.md §PL22). Every version
%% keeps its own leaf, so the transient stays persistent.
tr_write(Live, [{_, Start, _, _, _}] = G, {Base, Leaf}, I, V)
  when Start + I >= Base, Start + I < Base + ?W ->
    {geng_tr, Live, G, {Base, erlang:setelement(Start + I - Base + 1, Leaf, V)}};
tr_write(Live, G, F, I, V) ->
    G1 = tr_flush(G, F),
    case tr_in_root(G1, I) of
        {true, Base, Leaf} ->
            [{_, Start, _, _, _}] = G1,
            {geng_tr, Live, G1, {Base, erlang:setelement(Start + I - Base + 1, Leaf, V)}};
        false ->
            {geng_tr, Live, tr_slot(G1, I, V), none}
    end.

%% Slot I's leaf, if it is a leaf of the root rather than the tail or past
%% the end.
tr_in_root(empty, _I) -> false;
tr_in_root([{Cnt, Start, Shift, Root, _Tail}], I) when I < Cnt ->
    J = Start + I,
    case J < ga_tailoff(Start + Cnt) of
        true -> {true, J band (bnot 31), ga_leaf_for(Root, Shift, J)};
        false -> false
    end;
tr_in_root(_, _) -> false.

tr_flush(G, none) -> G;
tr_flush([{Cnt, Start, Shift, Root, Tail}], {Base, Leaf}) ->
    [{Cnt, Start, Shift, ga_put_leaf(Root, Shift, Base, Leaf), Tail}].

ga_put_leaf(_Node, 0, _J, Leaf) -> Leaf;
ga_put_leaf(Node, Level, J, Leaf) ->
    S = ((J bsr Level) band 31) + 1,
    erlang:setelement(S, Node, ga_put_leaf(erlang:element(S, Node), Level - 5, J, Leaf)).

%% Slot I written in the tree itself: the one past the end is a push, and one
%% further pads.
tr_slot(empty, 0, V) -> [{1, 0, 5, {}, {V}}];
tr_slot(empty, I, V) -> tr_slot([{1, 0, 5, {}, {undefined}}], I, V);
tr_slot([{Cnt, _, _, _, _}] = G, I, V) when I < Cnt -> ga_set(G, I, V);
tr_slot([{Cnt, _, _, _, _}] = G, Cnt, V) -> ga_push(G, V);
tr_slot(G, I, V) -> tr_slot(ga_push(G, undefined), I, V).

%% D904's and D905's four (m4-puritty.md §VA11), one call each where a loop
%% of `tr_set` or `tr_push` was a call an item on JavaScript and natively. A
%% tree is persistent whatever writes it, so each is a loop of `tr_write`s
%% here, O(n log n): the transient's contract, not a faster path, which the
%% BEAM's builder did not lack. A write past `Live` lengthens it, as a push.
tr_fill(T, _I, N, _V) when N =< 0 -> T;
tr_fill({geng_tr, Live, G, F}, I, N, V) ->
    tr_fill(erlang:max(Live, I + N), G, F, I, I + N, V).

tr_fill(Live, G, F, I, End, _V) when I >= End -> {geng_tr, Live, G, F};
tr_fill(Live, G, F, I, End, V) ->
    {geng_tr, _, G1, F1} = tr_write(Live, G, F, I, V),
    tr_fill(Live, G1, F1, I + 1, End, V).

tr_set_array({geng_tr, Live, G, F} = T, I, A) ->
    case arr_length(A) of
        0 -> T;
        N -> tr_write_list(erlang:max(Live, I + N), G, F, I, arr_to_list(A))
    end.

tr_write_list(Live, G, F, _I, []) -> {geng_tr, Live, G, F};
tr_write_list(Live, G, F, I, [V | Rest]) ->
    {geng_tr, _, G1, F1} = tr_write(Live, G, F, I, V),
    tr_write_list(Live, G1, F1, I + 1, Rest).

%% The run is read whole before any of it is written, as `copyWithin` does
%% where the two overlap.
tr_copy_within(T, _To, _From, N) when N =< 0 -> T;
tr_copy_within(T, To, To, _N) -> T;
tr_copy_within({geng_tr, Live, G, F} = T, To, From, N) ->
    Run = [tr_get(T, K) || K <- lists:seq(From, From + N - 1)],
    tr_write_list(Live, G, F, To, Run).

%% `N` slots from `From` turned `By` places toward the start, those that pass
%% it coming back in at the end (geng-lang m4-puritty.md §VA20, D991).
tr_rotate(T, _From, N, By) when By =< 0; By >= N -> T;
tr_rotate({geng_tr, Live, G, F} = T, From, N, By) ->
    Run = [tr_get(T, K) || K <- lists:seq(From, From + N - 1)],
    {Front, Back} = lists:split(By, Run),
    tr_write_list(Live, G, F, From, Back ++ Front).

%% `S`'s slots `From` up to `To` pushed onto the transient, `S` as it was
%% (geng-lang m4-puritty.md §VA24, D996): read whole, then written as
%% `tr_set_array` writes an array's.
tr_append_slice(T, _S, From, To) when To =< From -> T;
tr_append_slice({geng_tr, Live, G, F}, S, From, To) ->
    Run = [tr_get(S, K) || K <- lists:seq(From, To - 1)],
    tr_write_list(Live + To - From, G, F, Live, Run).

%% Dnene32: a code point's UTF-8 pushed, U+FFFD's for a value that is not a
%% scalar value.
tr_push_utf8({geng_tr, Live, G, F}, Cp) ->
    Bytes = utf8_of(Cp),
    tr_write_list(Live + erlang:length(Bytes), G, F, Live, Bytes).

utf8_of(Cp) when Cp >= 0, Cp < 16#80 -> [Cp];
utf8_of(Cp) when Cp < 0; Cp > 16#10FFFF; Cp >= 16#D800, Cp =< 16#DFFF -> [16#EF, 16#BF, 16#BD];
utf8_of(Cp) when Cp < 16#800 -> [16#C0 bor (Cp bsr 6), 16#80 bor (Cp band 16#3F)];
utf8_of(Cp) when Cp < 16#10000 ->
    [16#E0 bor (Cp bsr 12), 16#80 bor ((Cp bsr 6) band 16#3F), 16#80 bor (Cp band 16#3F)];
utf8_of(Cp) ->
    [16#F0 bor (Cp bsr 18), 16#80 bor ((Cp bsr 12) band 16#3F),
     16#80 bor ((Cp bsr 6) band 16#3F), 16#80 bor (Cp band 16#3F)].

%% Dnene32: the first index from `From`, below `Stop` and the length, whose
%% word masked is not `Want`; `From` when there is none to look at.
tr_span_masked(T, Mask, Want, From, Stop) ->
    End = erlang:min(Stop, tr_length(T)),
    I = erlang:max(From, 0),
    if
        I >= End -> From;
        true -> span_masked(T, Mask, Want, I, End)
    end.

span_masked(T, Mask, Want, I, End) when I < End ->
    case tr_get(T, I) band Mask of
        Want -> span_masked(T, Mask, Want, I + 1, End);
        _ -> I
    end;
span_masked(_T, _Mask, _Want, I, _End) -> I.

%% Dnene32: `S`'s words `From` up to `Stop`, clamped, pushed as their low
%% bytes, `S` as it was: `tr_append_slice` with a conversion.
tr_append_narrowed(T, S, From, Stop) ->
    Start = erlang:max(From, 0),
    End = erlang:min(Stop, tr_length(S)),
    if
        End =< Start -> T;
        true ->
            {geng_tr, Live, G, F} = T,
            Run = [tr_get(S, K) band 16#FF || K <- lists:seq(Start, End - 1)],
            tr_write_list(Live + End - Start, G, F, Live, Run)
    end.

%% D1026 (m4-free.md): the value, the transient left to the collector. Only
%% the native drop pass makes one; a tree has no buffer to give back.
tr_drop(_T, V) -> V.

%% D1056: an accumulator's append natively; a binary or a tree here, as the
%% append is.
str_append_u(A, B) -> str_append(A, B).

arr_append_u(A, B) -> arr_append(A, B).

str_append_uu(A, B) -> str_append(A, B).

arr_append_uu(A, B) -> arr_append(A, B).

%% D1059: a loop's accumulator copied at its entry natively; a binary or a
%% tree has no buffer of its own to give back, so the value is its own copy.
str_fresh(A) -> A.

arr_fresh(A) -> A.

%% `F(First)` onward, `First + K` wrapping as an `Int` does.
tr_generate(T, _First, N, _Fun) when N =< 0 -> T;
tr_generate(T, First, N, Fun) -> tr_generate(T, First, 0, N, Fun).

tr_generate(T, _First, N, N, _Fun) -> T;
tr_generate(T, First, K, N, Fun) ->
    tr_generate(tr_push(T, Fun(wrap32(First + K))), First, K + 1, N, Fun).

%% The whole of a tree whose slots are all live, as an array.
tr_whole([{Cnt, 0, _, {}, Tail}]) when Cnt =< ?W -> Tail;
tr_whole([{Cnt, _, _, _, _}] = G) when Cnt > ?TUPLE_MAX -> G;
tr_whole([{Cnt, _, _, _, _}] = G) -> erlang:list_to_tuple(range_list(G, 0, Cnt)).

%% -- TaskOp ------------------------------------------------------------------
%%
%% The scheduler owns every node in this group (§E18), so each of these is
%% `geng_rt`'s under the same name. They are routed through here rather than
%% emitted as `geng_rt:` calls so that one rule covers every primitive there
%% is, and because three of them need a conversion the scheduler has no
%% business knowing about: **Geng's `Array` is a flat tuple (C7) and the
%% scheduler's lists are lists**, and a primitive is where the two meet.
%%
%% `task_finally` is retired (D282) and has no type, so nothing declares it.

task_succeed(V) -> geng_rt:task_succeed(V).

task_fail(E) -> geng_rt:task_fail(E).

task_and_then(K, T) -> geng_rt:task_and_then(K, T).

task_on_error(K, T) -> geng_rt:task_on_error(K, T).

%% `Array (Task x a) -> Task x (Array a)`, and the scope answers its results as
%% a list in the children's order. Both ends convert, and the answer converts
%% *inside* the task -- an `and_then` on the front -- because the conversion has
%% to happen when the scope settles and not when the node is built.
task_concurrent(Tasks) ->
    geng_rt:task_and_then(
      fun(Results) -> geng_rt:task_succeed(arr_from_list(Results)) end,
      geng_rt:task_concurrent(arr_to_list(Tasks))).

%% The first task is apart from the rest, as `Task.race` is, so a race can
%% never be given none (D110). What it answers is one value, so only the
%% argument converts.
task_race(First, Rest) -> geng_rt:task_race(First, arr_to_list(Rest)).

%% D373 · `concurrent`'s contract with each child a scheduler in an Erlang
%% process of its own, and the same conversion on both sides.
task_parallel(Tasks) ->
    geng_rt:task_and_then(
      fun(Results) -> geng_rt:task_succeed(arr_from_list(Results)) end,
      geng_rt:parallel(arr_to_list(Tasks))).

task_bracket(Acquire, Release, Use) -> geng_rt:task_bracket(Acquire, Release, Use).

task_map2(F, A, B) -> geng_rt:task_map2(F, A, B).

task_spawn(Task) -> geng_rt:task_spawn(Task).

task_kill(Pid) -> geng_rt:task_kill(Pid).

%% D449 · A Geng process's context, an `Array` of `{ key, value }` records --
%% a tuple of maps -- which the scheduler keeps and a process it starts
%% inherits. No conversion: the scheduler holds the Geng value as it is.
task_context() -> geng_rt:task_context().

task_with_context(Context, T) -> geng_rt:task_with_context(Context, T).

%% D477 · `Task.map`, a node of its own (m2-beam-toptier.md §TT46).
task_map(F, T) -> geng_rt:task_map(F, T).

%% D252: a zero-arity primitive, as `task_context` is (D449). `Source.new` is a `Task`, and a
%% `Task` allocates nothing until it is run, so a unit argument would buy no
%% delay the type does not already give.
source_new() -> geng_rt:source_new().

%% §E18.8 and D254: `next` answers `[V]`, or `[]` once the source is closed and
%% drained -- a list and not a `Maybe`, so that nothing the runtime provides
%% names a Geng constructor. The Geng type is `Array a`, so the list becomes a
%% tuple here, which is the same conversion `task_concurrent` makes and for the
%% same reason: D254 is about the *runtime*, and a primitive is not the runtime.
source_next(S) ->
    geng_rt:task_and_then(
      fun(Event) -> geng_rt:task_succeed(erlang:list_to_tuple(Event)) end,
      geng_rt:source_next(S)).

source_close(S) -> geng_rt:source_close(S).

%% D1100: `deliver` answers whether the source took the event, and Geng makes
%% `false` its `Closed` failure.
source_emit(S, V) -> geng_rt:source_emit(S, V).

source_deliver(S, V) -> geng_rt:source_deliver(S, V).

%% -- DictOp ------------------------------------------------------------------
%%
%% D579's `Dict` transient writes a node in place where a loop made it. The
%% BEAM writes nothing in place (D518) and the transient pass is not among its
%% defaults, but a stage another target's passes wrote may hold its twins, so
%% these are the primitives' plain meaning: owner 0, which is no loop's, and
%% every edit a node built anew. A `Dict` node is D443's flat constructor,
%% `{rBNode_gren_builtin, Color, Key, Left, Right, Value}`.

dict_owner(_Unit) -> 0.

dict_node(_Owner, C, K, V, L, R) -> {rBNode_gren_builtin, C, K, L, R, V}.

dict_edit(_Owner, {rBNode_gren_builtin, _C, K, _L, _R, V}, C, L, R) ->
    {rBNode_gren_builtin, C, K, L, R, V}.

dict_edit_value(_Owner, {rBNode_gren_builtin, C, K, L, R, _V}, V) ->
    {rBNode_gren_builtin, C, K, L, R, V}.

%% S8's barrier (D640): the line `Debug.log` rendered with `inspect`, on
%% standard error as on every backend, and the value. `io:put_chars` is
%% synchronous, so a log is written before anything the program does after it.
debug_log(Line, Value) ->
    io:put_chars(standard_error, [str_flat(Line), $\n]),
    Value.
