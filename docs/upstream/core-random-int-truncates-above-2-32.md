# `Random.int` returns its lower bound forever when the range is 2^32 + 1

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22

## Summary

`Random.int` chooses between two algorithms with a power-of-two test, and masks
with `range - 1` when it takes the fast path:

```gren
                range =
                    hi - lo + 1
            in
                -- fast path for power of 2
                if (Bitwise.and (range - 1) range) == 0 then
                    { value = (Bitwise.shiftRightZfBy 0 (Bitwise.and (range - 1) (peel seed0))) + lo, seed = next seed0 }
```

`Bitwise.and` is JavaScript `&`, which coerces **both** operands to a signed
32-bit integer before looking at them. An `Int` is a float64 and holds far more
than that, so once `range` reaches 2^32 the test is answering a question about
the truncation rather than about `range` — and the mask is then `range - 1`
truncated the same way.

Six draws from `Random.initialSeed 7`:

| call | `range` | result |
|---|---|---|
| `Random.int 0 0xFFFFFFFF` | 2^32 | `2412620543 962486949 4105077394 2526171418 1015690994 2793901850` — correct, full spread |
| `Random.int 0 0x100000000` | 2^32+1 | `0 0 0 0 0 0` — **always the lower bound** |
| `Random.int 0 0x17FFFFFFF` | 1.5 × 2^32 | `265136895 962486949 1957593746 378687770 1015690994 646418202` — never exceeds 2^31−1, a third of the interval asked for |

The middle row is the sharp one. `range - 1` is 2^32, `2^32 | 0` is `0`, the mask
is zero, and every draw is `lo` — a generator that has stopped generating, with
no error and no warning. The third row is the same arithmetic less visibly: the
mask truncates to `0x7FFFFFFF` and two thirds of the requested interval is
unreachable.

**The first row works only by coincidence**, and it is the row that matters most,
because it is the call the module itself makes — `Random.int 0 0xFFFFFFFF` in
`independentSeed`. `range - 1` truncates to `-1` and `range` truncates to `0`, so
`-1 & 0` is `0`: the test says "power of two", which for 2^32 is the right answer
reached for the wrong reason, and a mask of `-1` then leaves `peel`'s 32 bits
alone, which is also right. Two wrongs, one usable result, at exactly the one
width `core` depends on.

## Reproduction

```gren
module Main exposing (main)

import Random


{-| Six draws from one seed, so the spread is visible rather than one value.
-}
draws : Int -> Int -> String
draws lo hi =
    Array.foldl
        (\_ acc ->
            let
                drawn =
                    Random.step (Random.int lo hi) acc.seed
            in
            { out = acc.out ++ [ String.fromInt drawn.value ], seed = drawn.seed }
        )
        { out = [], seed = Random.initialSeed 7 }
        [ 1, 2, 3, 4, 5, 6 ]
        |> .out
        |> String.join " "
```

`draws 0 0x100000000` is `"0 0 0 0 0 0"`.

## Cause

`Bitwise.and`, `.or`, `.xor`, `.complement` and the shifts are the JavaScript
operators, which are defined on int32. `Random.int` is the only place in `core`
that hands one a value derived from user-supplied bounds rather than from a
32-bit quantity it produced itself, so it is the only place where the coercion is
reachable from the outside.

## Suggested fix — and one that looks right and is worse

The obvious guard is a trap, so it is worth writing down before anyone tries it:

```gren
-- do NOT do this
if range <= 4294967296 && Bitwise.and (range - 1) range == 0 then
```

It keeps 2^32 on the fast path, where it works, and sends everything wider to the
rejection-sampling branch — which is **worse than the bug**. That branch's
threshhold is `2^32 % range`, computed as
`remainderBy range (Bitwise.shiftRightZfBy 0 -range)`, and `peel` only ever
produces values in `[0, 2^32)`:

| range | threshhold | `peel` values accepted | acceptance rate |
|---|---|---|---|
| 2^32+1 | 4294967295 | 1 | 2.3 × 10⁻¹⁰ |
| 1.5 × 2^32 | 2147483648 | 2147483648 | 0.5 |

`accountForBias` recurses, so the first row is a hang or a blown stack rather
than a wrong number.

**The real constraint is that `peel` yields 32 bits**, so at most 2^32 distinct
values are reachable however they are post-processed, and no range wider than
that is satisfiable by this generator at all. The 1.5 × 2^32 range is uniform
under neither branch — the fast path reaches the low third of the interval, the
rejection branch would reach the low two thirds. There are not enough bits, and
no arrangement of masks and remainders makes more.

So the fix is to make that limit real rather than to reroute around it:

- reject, or saturate, when `hi - lo + 1 > 2^32`, and say which; and
- document the limit on `int` itself. `maxInt`'s "the `maxInt` that works well is
  `2147483647`" is the only warning in the module, and it is attached to a
  constant nobody reads on the way to calling `int`.

Returning `lo` forever is the one outcome that should not survive either way: it
is the failure that gets diagnosed three modules away from its cause.

## Reproduction repository

`~/prj/gren-bug-reports/2026-09-10-random-int-wide-range` — `./run.sh` prints the
three rows above.

## A sibling report, in the same module and independent of this one

`core-random-multiply-loses-low-bits.md`, filed as
[core#146](https://github.com/gren-lang/core/issues/146) — `peel`'s multiply by
`277803737` is a float64 multiply on a 32-bit word, so it loses the low bits
PCG's RXS-M-XS specifies and `Random`'s stream is not the algorithm its comment
cites. This
report was found while reading `Random` for that one. They share nothing
mechanically: fixing either leaves the other standing.
