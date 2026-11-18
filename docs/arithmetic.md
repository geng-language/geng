# Arithmetic semantics

Status: **in progress.** This is the O2 deliverable from `docs/open-items.md`:
one row per (operation × type), a column per backend, and a named corpus entry
per row. Rows below marked **DECIDED** are settled; the rest are still open.

Governing decisions: **D2** (`Int` is 32-bit wrapping; `Int64`, `UInt32`,
`UInt64`, `Float32` added), **D17** (no target-specific semantics), and
`DESIGN.md` §8's differential harness, which is only worth building if every
row here has one answer rather than four.

---

## A1 · `NaN` and `Infinity` on the BEAM — **DECIDED**

**Geng `Float` is IEEE 754 on every target, including the BEAM.**

Erlang cannot hold a non-finite float: `1.0/0.0` and `1.0e308 * 10.0` both raise
`badarith`, and the binary syntax refuses to decode a NaN bit pattern back into
a float term. So the BEAM backend represents Geng `Float` as a tagged union:

```erlang
float() | 'nan' | 'infinity' | 'neg_infinity'
```

Not a box — a union. Every float primitive guards its operands with `is_float/1`
and wraps the operation in a `try`/`catch` that classifies a `badarith` into the
right sentinel.

Why this and not "unsupported on BEAM":

- One semantics for `Float`, so the arithmetic table has one column and the
  differential harness can actually compare float-producing corpus programs.
- `isNaN` and `isInfinite` keep IEEE meaning everywhere; on the BEAM they are an
  atom test, cheaper than the JS version.
- No target where an otherwise-pure expression crashes.

The cost, accepted: float arithmetic on the BEAM is roughly 2× slower, and the
sentinel atoms are part of the BEAM FFI contract (O4). `is_float/1` guards are
near-free and a non-throwing `try` costs a stack-frame marker, not a call, so
the multiplier lands only on float-heavy code — which is not why anyone chooses
the BEAM.

Rejected: guarded division only (does not cover overflow, `sqrt`, `log`);
NaN/Infinity unsupported with a crashing producer (makes `Float` semantics
target-dependent, against D17); a bit-pattern representation via NIFs (breaks
the pure-Erlang backend and distribution story).

## A2 · `Eq Float` and `Ord Float` — **DECIDED**, and **done** 2026-09-08

**`Float` is lawful, and IEEE equality is given up.**

Implemented in the fork with the `Ord` flag day (`m1b-classes.md` §G29.3):
`instance Ord Float` is written in Gren and orders NaN last, and
`instance Eq Float` answers `True` for two NaNs — so `==`, `/=`, `compare`,
`Dict` and `Set` all agree. The NaN rule was the kernel walker's until D142
(`m1b-classes.md` §G40) and is now the instance's own second line:
`identical a b || (isNaN a && isNaN b)`, paid on the unequal path only. `accept/float-eq-total` and `accept/float-nan-dict-key`
pass on every `geng-*` target and `stock-gren` is the only one still excused.

| | Geng | IEEE / everyone else |
|---|---|---|
| `nan == nan` | `True` | `False` |
| `-0.0 == 0.0` | `True` | `True` |
| `compare nan nan` | `EQ` | unordered |
| `compare nan x` | `GT` for every non-NaN `x` | unordered |
| `compare -0.0 0.0` | `EQ` | unordered-ish (`==` says equal) |

All NaNs are one equivalence class, sorting after `Infinity`. `isNaN` is how you
test for NaN; the `x /= x` idiom does not work and is not needed.

Consequences:

- `Eq Float` is a genuine equivalence relation and `Ord Float` a genuine total
  order, so `a == b ⟺ compare a b == EQ` holds with **no exception** and derived
  instances on records containing floats inherit it. `r == r` is always `True`.
- `Dict Float v` and `Set Float` are correct, including a NaN key. `Dict` uses
  only `compare`, and an intransitive `compare` does not fail — it silently
  loses keys, which is why totalizing was forced rather than optional.

Implementation: on the BEAM the A1 representation makes `'nan' =:= 'nan'` true
already, so this is free there. On JS, float equality is
`a === b || (a !== a && b !== b)` — one extra comparison, only on the unequal
path. On C, an explicit helper.

Cost, accepted: this diverges from `==` on floats in every other mainstream
language and must be documented loudly.

Rejected: IEEE `Eq` with a separately totalized `Ord` (leaves the Eq/Ord law
with a permanent exception that every derived instance inherits); no `Ord Float`
at all, Rust-style (sorting a list of floats is ordinary and should not need a
wrapper type).

## A3 · Integer division and remainder by zero — **DECIDED**

**Total, with the Lean/Coq convention.**

| expression | result |
|---|---|
| `n // 0` | `0` |
| `remainderBy 0 n` | `n` |
| `modBy 0 n` | `n` |

`n` rather than `0` for the remainders is what preserves the division identity
`n == (n // d) * d + remainderBy d n` at `d == 0`.

`Integral` also carries `divChecked`, `remainderByChecked` and `modByChecked`,
returning `Maybe`, for code that wants the failure. ***Not built, and not where
this says*** — see A6.

***Built 2026-09-10*** (D145, `m1b-int.md` §I12). `class Integral` is declared in
`Basics` with `//`, `divFloor`, `remainderBy` and `modBy`, and `instance Integral
Int` writes all four over `i32_div` and `i32_rem` — whose own precondition is a
**non-zero** divisor, so the three rows above are a Geng guard in front of the
primitive rather than anything a backend implements. `remainderBy` and `modBy`
moved out of `Math` to get here: a method lives in its class's module, which also
puts each remainder beside the division it is the remainder of.
`accept/int-remainder-by-zero` and `accept/int-mod-by-zero` are green, and both
**lost their `stock-gren` column** doing it — stock cannot compile a source that
calls `remainderBy` unqualified (§I12.6).

Today: JS gives `Math.trunc(x / 0)` = `Infinity`, which is not an `Int` at all
(`Gren/Kernel/Basics.js:19`) though `|0` collapses it to `0`; BEAM raises
`badarith`; C raises SIGFPE. Under D2 the JS path already lands on `0`, so this
is close to a no-op for existing code.

Cost, accepted: a divide-by-zero bug yields a plausible-looking `0` rather than
failing loudly. That is the standard critique of Elm-style totality and it
applies here.

**Coupled case:** `minInt // -1` overflows — `-2147483648 // -1` is `2147483648`,
not representable. Under D2's wrapping rule it wraps back to `minInt`. C's
behaviour here is undefined, so the C backend guards it explicitly — and it does:
`geng_prim_i32_div` branches on a divisor of `-1` and negates in `uint32_t`,
which `harness/spike/int-arith` reaches. On x86 the unguarded form raises SIGFPE,
which is the failure this row exists to name.

## A4 · Shifts at, past, and below the width — **DECIDED**

**Mathematical saturation: the shift count is clamped to `[0, width]`.**

| count | `<<` | logical `>>` | arithmetic `>>` |
|---|---|---|---|
| `< 0` | identity | identity | identity |
| `0 .. width-1` | ordinary | ordinary | ordinary |
| `>= width` | `0` | `0` | `0` if non-negative, `-1` if negative |

This is the limit of the shift as the count grows, so it is what people expect,
and it is the only rule that does not require memorizing a per-target quirk.

Today: JS masks the count to 5 bits, so `x << 32 == x`; C says a count at or
past the width is undefined behaviour (x86 masks, ARM does not, and the
optimizer may assume it never happens); the BEAM's `bsl` is unbounded and grows
a bignum.

Cost, accepted: a compare-and-branch per shift on JS and C. Shift counts are
overwhelmingly literals, so constant folding erases it in the code that would
notice.

***Built 2026-09-10*** (D145, `m1b-int.md` §I12). The clamp is Geng in
`Bitwise`, once, over `i32_shl`/`i32_shr`/`i32_ushr`, whose precondition is a
count in `[0, width)`. `accept/shift-count-saturates` is the table above with a
computed count, and `bitwiseCall` — the backend table that held the three shifts
— is deleted.

**The row this table did not have, and A10 owns it: the *result*.** A logical
right shift on an `Int` produces an `Int`, so `shiftRightZfBy 0 x == x`. Stock
Gren answers `4294967295` for `shiftRightZfBy 0 -1`, because `>>>` yields an
unsigned 32-bit value and nothing stops an `Int` from holding it — the third
`Int`-holding-a-non-`Int` row in this document after `remainderBy 0` and `2 ^ -1`,
and the only one `core` itself was built on: `Random` used that idiom as its
conversion to an unsigned reading (§I12.4). The unsigned reading belongs to
`UInt32`, where A11 already makes the two right shifts coincide.

**The width is per-instance and the class does not carry it.** `Bitwise`'s `32`
is `Int`'s; `instance Bits Int64` needs `64`. That is the first thing in D2 that
wants a per-width constant, and §I8.2 already puts `minValue`/`maxValue` in the
four modules. ***Built 2026-09-10*** (§I13): the four instances are four copies
of the clamp with a different width in each, and `accept/sized-integer-widths`
has the `>= 64` rows.

Rejected: masking to width−1 (free, but `x << 32 == x` is the most surprising
line in any bit API and turns an off-by-one into a no-op); crashing on an
out-of-range count (fires on ordinary loop-derived counts, and adds a crashing
case to a language that advertises none).

## A5 · Where bitwise operations live — **DECIDED**

**A fourth closed class, `Bits`, beside `Num` / `Integral` / `Fractional`.**

```gren
class Bits a         -- Int, Int64, UInt32, UInt64
    and, or, xor, complement,
    shiftLeftBy, shiftRightBy, shiftRightZfBy
```

`BigInt` (geng-lang `m4-refine-wrap.md` Dgmk30) is the one integer type outside
it: a member of `Num` and `Integral`, but `shiftRightZfBy`, `complement` at a
width and `popCount` of a pattern all need a width it does not have, so its bit
operations are the `BigInt` module's, on two's complement of unbounded width.

Membership is compiler-fixed, so per `classes.md` §1.2 it is a table lookup with
no solver cost — though "no superclass entailment" turned out to mean less than
it said once a closed class carried methods; see `classes.md` §1.2 as amended by
D146.

***Built 2026-09-10*** (D145, `m1b-int.md` §I12), **in `Bitwise` and not in
`Basics`.** A5 chose a class over per-module functions and said nothing about
where the class lives, and the answer is blunt: `and`, `or` and `xor` are
`Basics`'s names for the `Bool` operations, and one module cannot hold two values
of one name (§G20). Every spelling users already write — `Bitwise.and`,
`Bitwise.shiftLeftBy` — is unchanged.

A shift count is an `Int` rather than an `a`: `shiftLeftBy : Int -> a -> a`. A
count is not a quantity of the same kind as the value, and an `Int64` count would
make every call site convert a number that cannot exceed 64.

Rationale: under D2 there are four integer types, so today's `Bitwise` module
either becomes a class or is copied four times. A portable popcount, bitset or
protobuf varint helper should be writable once. `classes.md` §1.2 as drafted had
no home for these operations at all — this closes that gap.

***All four members as of 2026-09-10*** (`m1b-int.md` §I13, D148). The three
new instances are in `Bitwise` beside `Int`'s, because a closed class's
instances live in the module that declares it — and A4's clamp is per width, so
`instance Bits Int64` says `64` where `instance Bits Int` says `32`. On the two
unsigned types both right shifts bind to `ushr`, which is A11's resolution
applied here.

Rejected: per-module functions (`Int64.and`) — every generic bit helper is then
written four times or not at all, in exactly the module where sized types matter
most; folding them into `Integral` — a function needing only `//` would carry a
constraint promising twelve operations.

`classes.md` §6.3's question (do `remainderBy` and `modBy` coincide on unsigned
types, and should both be exposed) now has a sibling: arithmetic and logical
right shift also coincide on `UInt32`/`UInt64`. Both are answered the same way by
A11: **both exposed**, and the redundant instance method binds to the other one's
body.

## A6 · Overflow, and `negate` / `abs` at the minimum — **DECIDED**

**Wrapping, with no exception, plus a `checked*` family.**

***Built for `+`, `-`, `*` and `negate` on 2026-09-10*** (D144,
`m1b-int.md` §I11): they are `Num`'s methods, `instance Num Int` binds each to
an `i32` primitive, and `corpus/accept/int-wrapping` is green on every fork
target and in the C spike. `Math.abs` needed no edit — it is `-n` at a negative
`n`, so it wraps because `negate` does, which is what "one rule and no
carve-out" buys.

***`^` joined them 2026-09-10*** (D145, §I12), which completes the wrapping
rule's coverage of `Num`: `powInt` is square-and-multiply over the `i32`
primitives, so `2 ^ 32` is `0` rather than a float.

***`abs` stayed a function and is not a method*** (D145). It is already
`(Num a, Ord a) => a -> a` and already right at every member, `abs minInt`
included — one body serving six types rather than six identical ones. A method
would buy `f64_abs` at a `Float`, which makes `abs -0.0` the IEEE `0` instead of
`-0`; that is an improvement and nobody has decided it, so it is registered.

***Decided 2026-09-13 as D170*** (`m1b-classes.md` §G48.2). `abs` stays one
function and gives the IEEE `abs -0.0 == 0.0`, written as
`if n <= fromInt 0 then fromInt 0 - n else n` once `Num` has `fromInt`, which is
how D149 is being closed. It is not bit-for-bit IEEE `fabs` in one place: **a
negative NaN keeps its sign bit.** `abs` of a NaN is a NaN, and every comparison
and `isNaN` agree, but `Math.toBits (abs nan)` can differ from what C's
`fabs` would give. Accepted, since only `toBits` can observe it. Making `abs` a
method over `f64_abs` is the change that would remove it.

***Built 2026-09-13*** (`m1b-classes.md` §G49.6), as `if n <= 0 then 0 - n else
n`: `<=` so that `-0.0` takes the first branch, and `0 - n` because `negate -0.0`
is `-0.0` again. `accept/literal-at-a-type-variable` has the rows — `abs -0.0`
at both float widths, `minInt`, `-infinity`, `isNaN (abs nan)` and the unsigned
maximum. It has no row for the sign bit, because A1 leaves a NaN's bit pattern
to the host.

| expression | `Int` |
|---|---|
| `negate minInt` | `minInt` |
| `abs minInt` | `minInt` — negative |
| `maxInt + 1` | `minInt` |
| `0 - 1 :: UInt32` | `4294967295` |

`abs` returning a negative number is the price. It is worth paying because
"every integer operation wraps, without exception" is a shorter and more
testable rule than one carrying a two-input carve-out, and because `negate x`
and `0 - x` must agree — the second already wraps. C, Rust and Go all land here.

The safety valve is a **`checked*` family** returning `Maybe`, on `Num`,
`Integral` and `Bits`.

***Amended, 2026-09-10 (D147, §I12.3): nine of the twelve cannot be there.***
`Num` and `Integral` are declared in `Basics`, because that is where `+` and `//`
are, and **`Basics` cannot name `Maybe`** — `Maybe` imports `Basics`, so the
reverse import is a cycle. That is `m1b-classes.md` §G24.3 exactly, the rule that
sent `inspect` out of `Basics` for naming `String`; this paragraph was written
before it existed. `Bits`' three could stay, since `Bitwise` may import `Maybe`,
and nine in one place with three in another is worse than twelve in one.

So the family is **deferred with its home as the open question**, and §I12.3
argues the answer is probably not a class at all: `addChecked`'s overflow test is
`(b > 0 && r < a) || (b < 0 && r > a)`, which is correct for a signed *and* an
unsigned two's-complement type, so one generic function over
`(Integral a, Ord a)` serves all six widths — and `Float` leaves the family,
because a float does not wrap, it reaches `Infinity`.

```
addChecked, subChecked, mulChecked, negateChecked, absChecked, powChecked,
divChecked, remainderByChecked, modByChecked,
shiftLeftByChecked, shiftRightByChecked, shiftRightZfByChecked
```

No `saturating*` or `wrapping*` families: the default *is* wrapping, and
saturation is reachable through the checked form.

Rejected: saturating at the minimum (gives D2 a two-input exception and
disagrees with `0 - x`); crashing (a crash on an input rare enough to arrive
first in production).

## A7 · `^` with a negative integer exponent — **DECIDED**

**`^` stays in `Num` with signature `Num a => a -> a -> a`.** One signature
covers `2 ^ 3` and `2.0 ^ 0.5`. The integer case with a negative exponent
truncates the true value toward zero:

| expression | result |
|---|---|
| `2 ^ (-1)` | `0` |
| `1 ^ (-n)` | `1` |
| `(-1) ^ (-n)` | `1` if `n` even, `-1` if `n` odd |
| `0 ^ (-n)` | `0`, by A3 |

Total, one branch, and it closes `classes.md` §6.2.

***Built 2026-09-10*** (D145, `m1b-int.md` §I12). `^` is a `Num` method;
`instance Num Int` binds it to `powInt`, which is the table above in front of
square-and-multiply over the `i32` primitives — 31 wrapping multiplications at
worst rather than the two billion repeated ones an `Int` exponent could ask for.
`instance Num Float` keeps one `Math.pow`, which A9 destines for the fdlibm port
rather than for a primitive. `accept/pow-negative-exponent` is green on the four
fork targets and **keeps its `stock-gren` column**, because `^` is spelled the
same in both languages however its method moves (§I12.6).

Rejected: an unsigned exponent (`pow : Integral a => a -> UInt32 -> a`) — makes
the bad case unrepresentable, but forces `UInt32.fromInt` at nearly every call
site and removes `^` from `Num`; crashing on a negative exponent (fires on a
computed exponent, not on an obvious mistake).

## A8 · `Float32` representation per backend — **DECIDED**

**`Float32` is bit-exact IEEE binary32 on every backend.**

| backend | representation |
|---|---|
| C / native | `float` |
| JS | a float64 that is always the image of `Math.fround`; every operation is `Math.fround(op)` |
| BEAM | a float64 rounded through `<<X:32/float>>`, which *is* `fround`; plus the A1 sentinels |

The JS trick is exact, not approximate: double rounding is provably harmless
when the wider format has more than `2p+2` bits, and float32's `p` is 24, so
50 ≤ 53. `+`, `-`, `*`, `/` and `sqrt` computed in float64 and rounded to
float32 give the correctly-rounded float32 result.

***Built on JS 2026-09-10*** (`m1b-int.md` §I13). `Math.fround` wraps exactly
the five operations above and nothing else: negation and absolute value touch
only the sign bit, `floor`, `ceil` and `trunc` of a single-precision value are
single-precision already, and the predicates return a `Bool`. **A literal is
rounded in the frontend**, once, so `0.1 : Float32` is the binary32 nearest a
tenth and not the double sitting in a `Float32` — D149, and the one width bug in
this family that would have been silent. `accept/float32-single-precision` is
the same arithmetic at both widths, side by side.

**A `Float32` prints its own digits as of 2026-09-11** (`m1b-ryu.md` §Y14):
`String.fromFloat32` is Ryu at 24 bits of mantissa, so `inspect 0.1f32` is
`0.1f32` rather than the `0.10000000149011612` that widening gives. The case
above deliberately keeps to the widening, because the widening is its evidence
that a rounding happened; `accept/inspect-float32` is the other half.

That guarantee covers exactly the operations IEEE 754 requires to be correctly
rounded. It does **not** cover the transcendentals — see A9.

## A9 · Transcendental determinism across backends — **DECIDED**, and **built** 2026-09-21

*`m2-fdlibm.md` is the survey and the build (D391–D395): all ten functions are
fdlibm 5.3 in Geng, `Math.Fdlibm`'s nine and `Basics.powFloat`, bit-identical to
`StrictMath` on both backends, and `Math.js` and `Basics.js` are deleted.*

**`sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `exp`, `log`, `pow` and
friends are implemented once, in Geng, and are bit-identical on every backend.**

This row was missing from O2 and is the more serious half of A8. IEEE 754
requires correct rounding for `+`, `-`, `*`, `/` and `sqrt`, and requires
*nothing* of the transcendentals. V8's `Math.sin`, glibc's `sin`, musl's `sin`
and Erlang's `math:sin` already disagree in the last bits — for `Float`, not
only `Float32`. So a corpus program computing `sin 1.0` diverges across
backends today, and `DESIGN.md` §8 item 1 is the load-bearing testing argument
of the entire project.

The implementation is an **fdlibm port into Geng**, on top of the IEEE-pinned
primitives plus a bit-level pair that Core must therefore provide:

```gren
Math.toBits   : Float -> UInt64
Math.fromBits : UInt64 -> Float
Float32.toBits   : Float32 -> UInt32
Float32.fromBits : UInt32 -> Float32
```

***Built 2026-09-11*** (D155, `m1b-ryu.md` §Y11), and the signatures above are
the built ones rather than the sketched ones. This row first wrote them at
`Float.*` and with a signed width; **a `Float` has no module of its own** — D152
keeps its operations in `Math`, where §I19.5 put `maxSafeInteger` — and a bit
pattern read through a sign bit is not a bit pattern, so both widths are
unsigned. D155 is why the two directions live in the module of the *float*
rather than D151's module-of-the-result: a reinterpretation changes no value, so
it is one operation and not two conversions.

Precedent: Java's `StrictMath` is exactly this, and has been for thirty years.
Java shipped it *alongside* a platform-libm `Math`, found the split a persistent
source of confusion, and in JDK 17 made `Math` delegate to `StrictMath` for most
functions. Geng takes the endpoint directly.

Cost, accepted: transcendentals run roughly 2–5× slower than native libm, and
fdlibm's argument reduction is subtle. It is mechanical, heavily referenced, and
testable against published vectors.

***Measured 2026-09-20, and the estimate is wrong*** (`m2-fdlibm.md` §FD3).
`e_log.c` in Geng is 12.7× the host on JavaScript and 40.4× on the BEAM: 5.8×
and 24.8× with its words read by a primitive rather than through `Math.toBits`'s
`UInt64`, and 5.3× and 7.6× written by hand in each host language. The
determinism premise holds. V8 agrees with fdlibm bit for bit on eight of the
ten functions and glibc disagrees on 2–16% of inputs (§FD2), so the two
runtimes disagree today. Whether the cost is still accepted at these sizes is
§FD7's Q2.

Rejected: platform libm with a 1-ulp tolerance in the harness (a permanent hole
in "every backend audits every other," and identical source giving different
answers per target breaks simulation, hashing and float-keyed data); shipping
both a fast and a strict API (Java's documented mistake).

## A10 · Numeric conversions — **DECIDED**

**Rule: arithmetic wraps, conversions saturate.**

Conversions are **per-module functions**, not a class. This is forced rather
than preferred: a `Convert a b` class is multi-parameter, which D11 rules out,
and the single-parameter workaround needs one class per source type. Closes
`classes.md` §6.1.

Three shapes:

| shape | example | behaviour |
|---|---|---|
| lossless widening | `Int64.fromInt`, `UInt64.fromUInt32`, `Float.fromFloat32` | total and exact; one name, no variants |
| integer narrowing | `Int.fromInt64`, `UInt32.fromInt` | **saturates** at the target's bounds |
| float → integer | `Math.round`, `Int64.truncate`, `UInt32.floor`, `UInt64.ceiling` | **saturates**; `NaN → 0`, `+Infinity → maxT`, `-Infinity → minT` |

Every lossy pair carries three names:

- plain — saturating;
- `*Wrap` — integer pairs only, the low bits, for protobuf, hashing and bit
  manipulation;
- `*Checked` — `Maybe`.

Float-to-integer conversions are defined only from `Float`; a `Float32` widens
first. That keeps the surface to four operations in each of the four integer
modules rather than a combinatorial table.

`Int64 → Float` and `UInt64 → Float` lose precision above 2^53 and round to
nearest, ties to even. They are conversions, so they saturate at nothing — the
result is always a finite float — and they are the one lossy-but-total case with
no `*Wrap` sibling.

***Half built 2026-09-10*** (D150, `m1b-int.md` §I13): every conversion between
`Int` and one of the four sized types, in the sized type's module. ***The
sized-to-sized pairs landed the same day*** (D151, §I14) -- the six ordered
pairs among `Int64`, `UInt32` and `UInt64`, as fourteen functions, and no new
primitive: `Core.Prim`'s table was sized from the six types rather than from
what `core` had used, so every crossing was already there and three of them had
already been written privately. ***The float-to-integer family landed
2026-09-11*** (D152, §I15): sixteen functions, five `@prim` declarations, and
still no new entry in `Core.Prim` -- a `UInt64` reaches the band above `2^63`
by subtracting the modulus and reinterpreting, because every double up there is
already an integer.

**D150 amends the spelling and not the rule.** A conversion is named for the
direction it goes and lives in the module of the **non-default** type:
`Int64.toInt`, not `Int.fromInt64`. There is no `Int` module and no `Float`
module — those two types are `Basics`'s, and `Basics` is imported unqualified by
every program, so a bare `fromInt64` would be in everyone's namespace. Naming
the direction is also fewer names: the two spellings above are one function.

**D152 finishes it for the family that has no `from` name at all.** The four
roundings live in the module of the integer type they produce -- `Int64.round`,
`UInt32.floor` -- and at `Int` they stay in `Math`, where every version of Gren
and of Elm has kept them. That is not a new exception: it is D150's and D151's
standing one, that `Int` and `Float` have no module, seen at a family whose
names are older than the rule. `m1b-int.md` §I15.1 has the argument, and the
cost of the alternative -- moving `Math.round` -- is the reason it was not
taken.

**D151 finishes the spelling, for the pairs D150 is silent about.** "The module
of the non-default type" decides nothing when *both* types are non-default,
which is every pair in this table that has neither `Int` nor `Float` in it. So:
a conversion lives in the module of the type it **produces** and is named
`from<Source>`, unless that type is `Int` or `Float` -- which have no module,
and are therefore the only reason a `to<Target>` name exists at all. The
deciding argument is that a saturating conversion saturates at its *target's*
bounds, and those live in the target's module; `m1b-int.md` §I14.1 has the
other two. The table above already spelled it this way in `UInt64.fromUInt32`.

Rejected: wrapping conversions (silently yields a negative from a large
positive, exactly the `Time` bug class D2 introduces, and wrapping a float to an
integer is meaningless); `Maybe` by default (lands on `round`, `floor` and
`truncate`, which are common and obviously safe, training people to unwrap
reflexively).

## A11 · `remainderBy`, `modBy`, and a second division — **DECIDED**

**Both remainders stay, and `divFloor` joins them so each has a matching
division.**

```gren
class Integral a     -- Int, Int64, UInt32, UInt64
    (//), divFloor, remainderBy, modBy,
    divChecked, remainderByChecked, modByChecked
```

| pairing | division | remainder | identity |
|---|---|---|---|
| truncating | `//` | `remainderBy` | `n == (n // d) * d + remainderBy d n` |
| Euclidean | `divFloor` | `modBy` | `n == divFloor d n * d + modBy d n` |

Elm and Gren ship `remainderBy` and `modBy` with no matching pair of divisions,
which is why the names never manage to explain themselves: one of them is the
odd one out. With both pairings complete, each name is the remainder of a
division that also exists, and the documentation writes itself.

On `UInt32` and `UInt64` the two pairings coincide and compile to the same code.
That redundancy is accepted rather than removed: a class member exists for every
member type, so exposing only one on unsigned would mean splitting `Integral`
into signed and unsigned classes, or moving these to per-module functions and
losing generic `Integral a` code. Both cost more than the redundancy.

The same holds in `Bits`: `shiftRightBy` and `shiftRightZfBy` coincide on
unsigned types, for the same reason and with the same resolution.

Zero divisors follow A3 for both pairings: `divFloor 0 n == 0`, `modBy 0 n == n`.

Closes `classes.md` §6.3.

***Built 2026-09-10*** (D145, `m1b-int.md` §I12), minus the three `checked*`
members, which are A6's and are deferred with the rest of that family. All four
of the others are `instance Integral Int`, and the Euclidean correction is **one
helper used twice**: a truncating remainder whose sign disagrees with the divisor
is one divisor away from the flooring one, so `divFloor` and `modBy` are the same
line with a different thing added to it. The identity rows are corpus rows —
`accept/int-mod-by-zero` checks `divFloor 4 -5 * 4 + modBy 4 -5 == -5` and
`accept/int-remainder-by-zero` checks the truncating one at `d == 0`.

---

## A12 · Narrow integer types: `Int8`, `UInt8`, `Int16`, `UInt16` — **DECIDED (D342)**

Decided 2026-09-18, at the end of the pre-M2 gap review (`warts.md` §8), when
Gilbert noticed that D2 gave Geng 32- and 64-bit integers and nothing narrower.
The record had never asked the question: `DESIGN.md` §3.1 took 32 from what
JavaScript's `|0` and the BEAM's small integers do naturally and 64 from `Time`
and protobuf, and `Float32` and `UInt32` came for protobuf. So this extends D2
rather than reopening it, and it is not a D2-sized change if it is shaped the
way C13 already shapes a value whose operations are another type's.

**What they are for: binary protocols and the FFI**, and nothing else. Gilbert
named those two. They are not for memory density — on JavaScript a `UInt8` in
an `Array` is still a number, and only a `Bytes` is packed — and the brief
below measures nothing on that axis.

**Where the gap shows today.**

- `Bytes.Decode.signedInt8` answers an `Int` by hand-written sign extension,
  `shr (shl x 24) 24`, and `signedInt16` the same at 16; `unsignedInt8` and
  `unsignedInt16` answer an `Int` that a program then has to keep in range by
  itself. `Bytes.Encode.signedInt8 : Int -> Encoder` and its three siblings
  take an `Int` and truncate silently. That is the bug class D2 fixed at
  `unsignedInt32` on 2026-09-13 (`m1b-protobuf.md` §Q13), still standing at the
  two narrower widths.
- `Bytes.get` and `Bytes.toArray` hand out bytes as `Int`.
- At M3, M5 and M6 an extern parameter that is a C `uint8_t`, a WASM `load8`
  or a Java `byte` has no Geng type, so F3's inbound check cannot state a
  range, and D192's "only the host's own types cross" has no byte to name.

### D342 · The rule

1. **Four types**, `Int8`, `UInt8`, `Int16` and `UInt16`, each declared in
   `Basics` (D148) with a module of its own in `core` on the pattern of
   `UInt32.geng`, carrying the six instances (`Num`, `Integral`, `Bits`, `Eq`,
   `Ord`, `Inspect`).
2. **Stored as a canonical `Int` on every backend.** An `Int8` is its
   sign-extended 32-bit value and a `UInt8` its zero-extended one; the same
   at 16. Arithmetic is `Int`'s primitive followed by one wrap, written in Geng
   over `i32_*`, which is C13's first corollary applied. `Eq` and `Ord` are
   `i32_eq` and `i32_lt` as they stand, because two canonical values are equal
   or ordered exactly when their wide forms are.
3. **The only new primitives are four wraps**, `Int -> Int8` and the other
   three, appended to `Core.Prim`'s table under C13's append-only rule (the
   brief fixes the names; `i32_wrap_i8` is the shape). A4's shift clamp, A6's
   wrap at the minimum and A11's second division are Geng over these, as they
   are at the four sized types.
4. **Literals** carry the suffixes `i8`, `u8`, `i16` and `u16`, with D63's
   range check at the type, so `200i8` is a compile error. A narrow literal is
   an in-range `i32`, so it is `LInt` at the narrow type: no new literal
   constructor and no new wire tag. *To verify in the brief* against
   `Core/Lower/Literal.hs`, whose `numericType` keys on the `Basics` name.
5. **Conversions go through `Int` only.** A10 kept the sized types to twelve
   ordered pairs; eight integer types would be fifty-six, each with three
   names. The rule that keeps it small is the one A10 already uses for floats,
   which convert only from `Float`: a narrow type widens losslessly to `Int`
   in its own module (`Int8.toInt`), and every narrowing is from `Int` in the
   narrow type's module with A10's three names (`Int8.fromInt` saturating,
   `Int8.fromIntWrap`, `Int8.fromIntChecked`). There is no `Int8.fromInt64`
   and no `UInt16.fromUInt32`; a program writes `Int64.toInt` first.
6. **`Bytes` is retyped.** `get` and `toArray` are over `UInt8`; the sized
   decoders and encoders at 8 and 16 bits are at their own types, as
   `unsignedInt32` is at `UInt32` and `signedInt32` at `Int`. This is where the
   work is: `crypto`, `stream`, `node`'s bodies and the protobuf runtime's
   `bytes` fields follow. Protobuf's own wire types have no 8- or 16-bit width,
   so the generated code does not move.
7. **`inspect` prints the suffix** (R5: suffixes on the non-default types),
   `42i8` and `200u8`.
8. **The extern scalar table gains the four** (`Core.Extern.scalar`), and F3's
   check on each backend is a range check on the host's number, since on
   JavaScript a `Uint8Array` element already crosses as a number.

**Per backend**, the canonical form is a JavaScript number, a BEAM small
integer behind a narrower mask, a C `int8_t` or an `int32_t` as `Low` chooses at
M3 (the value is the same either way), a WASM `i32` with `extend8_s` and
`extend16_s` for the signed wraps, and a JVM `int` with a `(byte)` or `(short)`
cast. None needs anything beyond the wrap.

**Rejected.**

- *A full primitive group per width*, as the four sized types have: about 68
  codes for operations that are `Int`'s plus a wrap, implemented once per
  backend and once in the JS emitter's shape, and 68 more rows for
  `prim-coverage` and the C spike. The four wraps are the whole difference.
- *A literal constructor and wire tag per width*: a narrow literal is an
  in-range `i32`, and the tag would buy nothing but a schema bump that the
  first reader outside the Haskell binary, M2's, would meet.
- *Pairwise conversions among all eight integer types*: fifty-six pairs times
  three names, for crossings a program spells in two steps through `Int`.
- *`UInt8` alone.* It carries most of the value, but the lexer, the table, the
  extern rows and the module pattern cost the same for one type as for four,
  and the decoders' hand-written sign extension needs `Int8` and `Int16` to
  go.

**Sequencing.** A brief first, `docs/m1b-narrow-int.md`, on the pattern of
`m1b-int.md` (survey before code): it verifies item 4, settles the primitive
names and the lexer's shape — `chompSuffix` reads exactly three bytes and
`i8`/`u8` are two, and both parsers and `geng fmt` must learn the suffixes
(D86) — and lists every `Bytes` caller that moves. Then the build, as
checkpoints: the suffixes in both parsers, the four modules and wraps, the
`Bytes` retyping and its cascade, the corpus. It is built **before the BEAM
backend writes its primitive table**, so the wraps are implemented once and
`prim-coverage` moves while one backend reads it, and it runs beside the M2
survey rather than before it. Estimated two to four days after the brief, most
of it the `Bytes` cascade and the second parser.

**Corpus obligations.**

- `accept/narrow-integer-widths`: wrap at each width, `negate` and `abs` at the
  minimum, shifts at and past 8 and 16, the three conversion names from `Int`
  at each type, literals at the bounds, and `inspect` at each type.
- `accept/bytes-narrow-widths`: a round trip through `Bytes` at every width and
  both endiannesses, and a byte read back as a `UInt8`.
- `reject/narrow-literal-out-of-range`: `200i8`, `70000u16` and `-1u8`.
- `accept/prim-coverage` gains the four wraps; `accept/sized-integer-widths`
  does not move; `accept/inspect-format` gains four rows.

***The brief is written, 2026-09-18*** (`m1b-narrow-int.md`), and it corrects
this section in four places without reversing it. Item 3's four primitives are
**eight**: `@prim` checks a declared type exactly, so the instances need the
widening as well as the wrap, which is `Char`'s `char_to_i32`/`i32_to_char`
shape (§NI2.1, §NI3). Item 4 holds, but `Compile.range` and
`Literal.converted` are silent at a type they do not list, so both gain rows in
the same commit (§NI2.2). Item 6's `Bytes.get` does not exist and `toArray` is
private; the bug class is the encoders', and the cascade is about a dozen lines
in four packages plus fourteen corpus cases, five of which lose their stock
oracle (§NI2.3). Item 8's "range check" is F3's mask (§NI2.4). And the second
parser reads `42i640` as `42i64 0`, a D86 defect already present at the
existing suffixes, fixed with the new ones (§NI2.5).

***Built 2026-09-18 as D348*** (`m1b-narrow-int.md` §NI8): the four types,
the eight conversions as codes 171–178, the six instances at each, the four
modules, the suffixes in both parsers with the guard, and F3's four rows as
masks. Item 8 reads "masked to width" in F3's table, not "a range check".
***Item 6 built the same day as D349*** (§NI9): the four `Bytes` decoders
and encoders at 8 and 16 bits take their own types. The primitives underneath
stay at `Int`. Five corpus cases stop running on stock.

---

## Still open in O2

- **The `checked*` family has no home** (A6, D147). Nine of its twelve members
  cannot be where A6 puts them, the question is where and what, and
  `m1b-int.md` §I12.3 lays out the three candidates and argues for generic
  functions over a class.
- ~~**`abs` at a `Float`** (A6, D145).~~ Decided as D170: the IEEE `0`, from
  the generic function over `fromInt`, with a negative NaN's sign bit left as
  it is (A6 above). Built with D149's `fromInt`.
- ~~A named `corpus/accept/` entry per row above.~~ A3, A4, A6, A7 and A11 each
  have one or more as of §I12: `int-division-by-zero`, `int-remainder-by-zero`,
  `int-mod-by-zero`, `shift-count-saturates`, `int-wrapping`,
  `pow-negative-exponent`, `bitwise-primitives` and
  `random-is-the-documented-pcg`. A1, A2, A8, A9 and A10 do not — A2 has two
  (`float-eq-total`, `float-nan-dict-key`), and the rest are waiting on backends
  or types that do not exist.
