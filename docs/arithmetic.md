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
returning `Maybe`, for code that wants the failure.

Today: JS gives `Math.trunc(x / 0)` = `Infinity`, which is not an `Int` at all
(`Gren/Kernel/Basics.js:19`) though `|0` collapses it to `0`; BEAM raises
`badarith`; C raises SIGFPE. Under D2 the JS path already lands on `0`, so this
is close to a no-op for existing code.

Cost, accepted: a divide-by-zero bug yields a plausible-looking `0` rather than
failing loudly. That is the standard critique of Elm-style totality and it
applies here.

**Coupled case:** `minInt // -1` overflows — `-2147483648 // -1` is `2147483648`,
not representable. Under D2's wrapping rule it wraps back to `minInt`. C's
behaviour here is undefined, so the C backend guards it explicitly.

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

Membership is compiler-fixed, so per `classes.md` §1.2 it is a table lookup with
no solver cost and no superclass entailment.

Rationale: under D2 there are four integer types, so today's `Bitwise` module
either becomes a class or is copied four times. A portable popcount, bitset or
protobuf varint helper should be writable once. `classes.md` §1.2 as drafted had
no home for these operations at all — this closes that gap.

Rejected: per-module functions (`Int64.and`) — every generic bit helper is then
written four times or not at all, in exactly the module where sized types matter
most; folding them into `Integral` — a function needing only `//` would carry a
constraint promising twelve operations.

`classes.md` §6.3's question (do `remainderBy` and `modBy` coincide on unsigned
types, and should both be exposed) now has a sibling: arithmetic and logical
right shift also coincide on `UInt32`/`UInt64`. Both should be answered the same
way. Still open.

## A6 · Overflow, and `negate` / `abs` at the minimum — **DECIDED**

**Wrapping, with no exception, plus a `checked*` family.**

***Built for `+`, `-`, `*` and `negate` on 2026-09-10*** (D144,
`m1b-int.md` §I11): they are `Num`'s methods, `instance Num Int` binds each to
an `i32` primitive, and `corpus/accept/int-wrapping` is green on every fork
target and in the C spike. `Math.abs` needed no edit — it is `-n` at a negative
`n`, so it wraps because `negate` does, which is what "one rule and no
carve-out" buys. The `checked*` family and `abs` as a method are step 3's.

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
`Integral` and `Bits`:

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

That guarantee covers exactly the operations IEEE 754 requires to be correctly
rounded. It does **not** cover the transcendentals — see A9.

## A9 · Transcendental determinism across backends — **DECIDED**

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
Float.toBits   : Float -> Int64
Float.fromBits : Int64 -> Float
Float32.toBits   : Float32 -> Int32
Float32.fromBits : Int32 -> Float32
```

Precedent: Java's `StrictMath` is exactly this, and has been for thirty years.
Java shipped it *alongside* a platform-libm `Math`, found the split a persistent
source of confusion, and in JDK 17 made `Math` delegate to `StrictMath` for most
functions. Geng takes the endpoint directly.

Cost, accepted: transcendentals run roughly 2–5× slower than native libm, and
fdlibm's argument reduction is subtle. It is mechanical, heavily referenced, and
testable against published vectors.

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
| float → integer | `Int.truncate`, `Int.round`, `Int.floor`, `Int.ceiling` | **saturates**; `NaN → 0`, `+Infinity → maxT`, `-Infinity → minT` |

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

---

## Still open in O2

- A named `corpus/accept/` entry per row above. The corpus today holds one
  entry (`corpus/reject/polymorphic-recursion`, the D9 evidence).
