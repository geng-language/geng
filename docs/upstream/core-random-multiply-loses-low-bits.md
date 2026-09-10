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

## The bits that are gone, counted

`peel` ends with `p = word ^ (word >>> 22)`, and a 32-bit value shifted right by
22 twice is zero, so that step is its own inverse: `word = p ^ (p >>> 22)`
recovers the pre-xor word from a number `Random` hands out. Nothing private is
needed to see the defect, only to say what should have stood in its place.

Over 100000 draws of `Random.int 0 4294967295` from `Random.initialSeed 7` —
a range of 2^32, which takes `int`'s power-of-two path with an all-ones mask and
so returns `peel seed0` itself:

```
           Random's  recovered `word`
           output    as written                       with imul
  bit  0    50.05%     0.74% |                    |    50.07% |##########          |
  bit  1    50.14%     1.11% |                    |    49.81% |##########          |
  bit  2    50.06%     2.57% |#                   |    50.09% |##########          |
  bit  3    49.94%     5.71% |#                   |    50.05% |##########          |
  bit  4    50.05%    11.44% |##                  |    49.73% |##########          |
  bit  5    50.00%    23.67% |#####               |    50.14% |##########          |
  bit  6    50.02%    47.81% |##########          |    49.75% |##########          |
  bit  7    49.98%    50.13% |##########          |    49.95% |##########          |
  bit  8    50.15%    49.92% |##########          |    49.87% |##########          |
  bit  9    50.06%    50.01% |##########          |    50.04% |##########          |
  ...       bits 10 through 31 stay within 0.29 points of 50% in all three columns
```

The output is 32 fair coins, which is why this went unnoticed. The word it was
made from is not. Each row of the recovered word, one draw per row, bit 31
leftmost:

```
  as written                           with imul
  #...######..##.##.#.#...##......     #...######..##.##.#.#...##..###.
  ..###..#.#.####..##...#..#......     ..###..#.#.####..##...#..#..####
  ####.#..#.#.###.#......#.#......     ####.#..#.#.###.#......#..##.#..
  #..#.##.#..#..#..#.#..##.#......     #..#.##.#..#..#..#.#..##.#..#.#.
  ..####..#...#.#...##.##.........     ..####..#...#.#...##.##....#....
  #.#..##.#....####...##.##.......     #.#..##.#....####...##.#.##.###.
  .#.#.....#.###..##.#..###.......     .#.#.....#.###..##.#..##.##.#.#.
  ####....####.#......#.##........     ####....####.#......#.#.#####..#
  .#...##...##...######.#.###.....     .#...##...##...######.#.##.#.##.
  ......#.###......###..##........     ......#.###......###..##...#....
  .#.##...#.###..#.##.##.#.#......     .#.##...#.###..#.##.##.#.#...##.
  ##..##.#.###.#..#..##.##.#......     ##..##.#.###.#..#..##.##..##.#..
  #...###.#.#..###...#..####......     #...###.#.#..###...#..###.##...#
  ####.#...####..#.###....##......     ####.#...####..#.###....#.#####.
  #....#...#.##..#.#..##...#......     #....#...#.##..#.#..##...#......
  ##.#.##...#.####....###......#..     ##.#.##...#.####....###.......##
  .#.##...#...##.###.#.#..##......     .#.##...#...##.###.#.#..#.#...#.
  ......####..........#####.......     ......####..........#####.#.###.
  #.##.##.####.#.##...#.####......     #.##.##.####.#.##...#.####...#..
  ####.#....####.#####...##.......     ####.#....####.#####...#.####...
  ..#.###.#..####.....#.#.##......     ..#.###.#..####.....#.#.##.####.
  ###.##..##.#..##..###...##......     ###.##..##.#..##..###...#.#.#..#
                           ^^^^^^^
                           bits 0-6, the room float64 ran out of. The
                           lower the bit, the more completely it is gone.

```

Read without recovering anything, the same measurement says that `word` bit k is
output bit k xor output bit k+22, so a zero there is two bits of `Random`'s own
output that are always equal: bit 0 equals bit 22 in 99.26% of draws, against
49.93% for RXS-M-SH, in which they are independent.

The program that prints this is `src/Bits.gren` in the reproduction repository
below, run by `./bits.sh`. It draws through the published API and walks a
transcription of `peel` alongside; the transcription with `*` reproduces all
100000 draws exactly, which is what licenses reading the `imul` column beside
them as the same generator with one operator changed.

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
implementation the expected stream comes from. `./bits.sh` prints the bit counts
and the bitmap above.

## A sibling report, in the same module and independent of this one

`core-random-int-truncates-above-2-32.md` — `Random.int`'s power-of-two test and
the mask it selects are both answers about an int32 truncation, so a range at or
above 2^32 is mishandled. It was found while reading `Random` for this report and
shares nothing with it mechanically: fixing either leaves the other standing.
