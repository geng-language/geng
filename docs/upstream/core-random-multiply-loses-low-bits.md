# `Random` is not the PCG it documents: `peel`'s multiply overflows float64

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22

## Summary

`Random.peel` implements PCG's RXS-M-SH, and its own comment cites the
reference:

```gren
-- This is the RXS-M-SH version of PCG, see section 6.3.4 of the paper
-- and line 184 of pcg_variants.h in the 0.94 (non-minimal) C implementation,
-- the latter of which is the source of the magic constant.
word =
    (Bitwise.xor state (Bitwise.shiftRightZfBy ((Bitwise.shiftRightZfBy 28 state) + 4) state)) * 277803737
```

RXS-M-SH multiplies a 32-bit word by `277803737` **modulo 2^32**. In Gren that
`*` is a float64 multiply, so for a 32-bit operand the product reaches 2^60 —
well past the 2^53 a double holds exactly — and the low bits are already gone
when `Bitwise.shiftRightZfBy 22` and the following `xor` go looking for them.

```
2000000001 * 277803737, low 32 bits
  exact                     3672205017
  Gren / JavaScript float   3672204992
```

Every state above roughly 2^24 loses bits this way, which is all but one in 256
of them. So `Random`'s output is not the generator the comment names. The
numbers are still well distributed — this is not a "random numbers come out in
a pattern" report — but they are not PCG's, the low bits are not the ones the
algorithm specifies, and the documented reference cannot be used to predict,
test or reproduce the stream.

## Reproduction

The defect is visible without `Random` at all — the multiply is the whole of it:

```gren
module Main exposing (main)

import Bitwise
import Node
import Stream
import Task


state : Int
state =
    -- computed rather than literal, so this is not constant folding, and below
    -- 2^31 so that `Bitwise.xor`'s signed result is the number it reads as
    Bitwise.xor 2000000000 1


-- RXS-M-SH's middle step: multiply by the magic constant, keep 32 bits
lowBits : Int -> Int
lowBits n =
    Bitwise.shiftRightZfBy 0 (n * 277803737)
```

`lowBits state` is `3672204992`. The exact low 32 bits of
`2000000001 * 277803737` are `3672205017`, and `Math.imul(2000000001, 277803737)`
in the same node process returns `-622762279` — which is `3672205017` read as a
signed 32-bit integer. The wrapping multiply keeps exactly the bits the float64
one loses.

End to end, eight `Random.int 1 6` draws from `Random.initialSeed 7`:

| | stream |
|---|---|
| `gren-lang/core` 7.4.2 | `6 4 5 5 3 3 6 4` |
| RXS-M-SH, exact arithmetic | `4 3 5 1 5 5 6 3` |

The second row is from an independent implementation of the same generator in
JavaScript `BigInt` — `next`, `peel`, the `2^32 % range` rejection threshold and
`initialSeed` transcribed from `Random.gren` with every step taken mod 2^32 and
nothing else changed.

## Cause

`*` on `Int` compiles to JavaScript `*`, which is the float64 operation. The
other multiply in the module is safe by luck rather than by design:
`state0 * 1664525` in `next` reaches only 2^52.6, just under the exact range.

## Suggested fix

`Math.imul` is the 32-bit wrapping multiply and is the operation RXS-M-SH asks
for. A one-line change to `peel`'s kernel path, or to whatever helper the module
is given:

```js
var word = Math.imul(state ^ (state >>> ((state >>> 28) + 4)), 277803737);
```

`Math.imul` returns a *signed* 32-bit integer, so whatever reads `word` has to
finish with the `>>> 0` the module already writes.

This changes `Random`'s stream for every seed, which is the point — it is the
difference between the documented algorithm and an approximation of it — so it
wants a changelog line. Anything depending on the old numbers was depending on
float64 rounding.

A narrower alternative is to leave `peel` alone and correct the comment to say
that the low bits are not PCG's. That is worse: the reference implementation is
the only specification the function has.

## A second finding in the same module: `Random.int` above a range of 2^32

Independent of the multiply, and worth its own issue if you would rather split
them.

`Random.int` picks between two algorithms with a power-of-two test:

```gren
                range =
                    hi - lo + 1
            in
                -- fast path for power of 2
                if (Bitwise.and (range - 1) range) == 0 then
                    { value = (Bitwise.shiftRightZfBy 0 (Bitwise.and (range - 1) (peel seed0))) + lo, seed = next seed0 }
```

`Bitwise.and` is JavaScript `&`, which coerces **both** operands to a signed
32-bit integer before it looks at them. An `Int` is a float64 and can hold far
more than that, so for any `range` at or above 2^32 the test answers a question
about the truncation rather than about `range` — and then the fast path masks
with `range - 1` truncated the same way.

Measured against `gren-lang/core` 7.4.2, six draws from `Random.initialSeed 7`:

| call | `range` | result |
|---|---|---|
| `Random.int 0 0xFFFFFFFF` | 2^32 | `2412620543 962486949 4105077394 …` — correct, full spread |
| `Random.int 0 0x100000000` | 2^32+1 | `0 0 0 0 0 0` — **always zero** |
| `Random.int 0 0x17FFFFFFF` | 1.5 × 2^32 | `265136895 962486949 1957593746 …` — never exceeds 2^31−1, so a third of the stated range |

The middle row is the sharp one: `range - 1` is 2^32, `2^32 | 0` is `0`, so the
mask is zero and every draw is `lo`. The third row is the same arithmetic less
visibly: the mask truncates to `0x7FFFFFFF` and two thirds of the requested
interval is unreachable.

**The first row works, and only by coincidence.** `range - 1` truncates to `-1`
and `range` truncates to `0`, so `-1 & 0` is `0` — the test says "power of two",
which for 2^32 is the right answer reached for the wrong reason, and a mask of
`-1` then leaves `peel`'s 32 bits alone, which is also right. That is the call
`independentSeed` makes (`Random.int 0 0xFFFFFFFF`), so the module's own use of
this path is the one width where the accident is harmless.

None of these widths is inside the contract the module documents, and none of
them reports an error either — they answer, confidently and wrongly.

### What the fix is not

The one-line guard is the obvious move and it is a trap — I tried it before
writing this paragraph:

```gren
-- do NOT do this
if range <= 4294967296 && Bitwise.and (range - 1) range == 0 then
```

It keeps 2^32 on the fast path, where it works, and sends everything wider to the
rejection-sampling branch, where it is worse than the bug. That branch's
threshhold is `2^32 % range` computed as `(Bitwise.shiftRightZfBy 0 -range)`,
which for `range = 2^32 + 1` comes out as `4294967295` — and `peel` only ever
produces values in `[0, 2^32)`, so exactly **one** of 4294967296 possible draws
clears it:

| range | threshhold | `peel` values accepted | acceptance rate |
|---|---|---|---|
| 2^32+1 | 4294967295 | 1 | 2.3 × 10⁻¹⁰ |
| 1.5 × 2^32 | 2147483648 | 2147483648 | 0.5 |

`accountForBias` recurses, so the first row is a hang or a blown stack rather
than a wrong number.

### What the fix is

**`Random.int` cannot satisfy a range wider than 2^32 at all**, and that is the
root of it: `peel` yields 32 bits, so at most 2^32 distinct values are reachable
however they are post-processed. The 1.5 × 2^32 range terminates under either
branch and is uniform under neither — the fast path reaches the low third of the
interval (the mask truncates to `0x7FFFFFFF`) and the rejection branch would reach
the low two thirds (`peel` is below 2^32). No post-processing fixes that; there
are not enough bits.

So the fix is to make the limit real rather than to reroute:

- reject, or saturate, when `hi - lo + 1 > 2^32`, and say so; and
- document the limit on `int` itself. `maxInt`'s "the `maxInt` that works well is
  `2147483647`" is the only warning in the module, and it is attached to a
  constant nobody reads on the way to calling `int`.

Either way the `0 0 0 0 0 0` has to go: a generator silently returning its lower
bound forever is the failure that gets diagnosed three modules away.

## Reproduction repository

`~/prj/gren-bug-reports/2026-09-10-random-pcg-multiply` — `./run.sh` prints both
numbers, both streams and the three `Random.int` rows above, and `reference.js`
beside it is the BigInt implementation the expected stream comes from.
