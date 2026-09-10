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

## Reproduction repository

`~/prj/gren-bug-reports/2026-09-10-random-pcg-multiply` — `./run.sh` prints both
numbers and both streams, and `reference.js` beside it is the BigInt
implementation the expected stream comes from.

## A sibling report, in the same module and independent of this one

`core-random-int-truncates-above-2-32.md` — `Random.int`'s power-of-two test and
the mask it selects are both answers about an int32 truncation, so a range at or
above 2^32 is mishandled. It was found while reading `Random` for this report and
shares nothing with it mechanically: fixing either leaves the other standing.
