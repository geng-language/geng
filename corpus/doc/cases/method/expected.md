exit 0
## Basics.Integral  (core 7.4.2)

Builds for every target.

```geng
class Integral a where
    divFloor : a -> a -> a
    idiv : a -> a -> a
    modBy : a -> a -> a
    remainderBy : a -> a -> a
```

The types you can divide with `//`, take a remainder of, and ask for a
floor.

`Integral` is `Int` and D2's other three integer types; `Fractional` is `Float`
and `Float32`. Nothing is in both, which is what `classes.md` §0's defaulting
rule leans on: `7 // 2` is an `Int` and `1 / 2` is a `Float` with neither
written down.

`//` truncates toward zero, so `10 // 4` is `2` and `-5 // 4` is `0 - 1`, and
the remainder is discarded -- `3 // 4` gives what `truncate (3 / 4)` gives.

**Every member is total.** `docs/arithmetic.md` A3 gives a zero divisor an
answer rather than a crash, and the answer is picked so the division identity
survives it: `n // 0` is `0` and `remainderBy 0 n` is `n`, because
`n == (n // d) * d + remainderBy d n` at `d == 0` reads `n == 0 + n`. With `0`
as the remainder it would read `n == 0`.

`minInt // -1` wraps back to `minInt` the way every other integer operation
wraps (A6): the true quotient `2147483648` has no 32-bit representation.

A11 pairs each remainder with the division it is the remainder of:

| pairing | division | remainder | identity |
|---|---|---|---|
| truncating | `//` | `remainderBy` | `n == (n // d) * d + remainderBy d n` |
| Euclidean | `divFloor` | `modBy` | `n == divFloor d n * d + modBy d n` |

Gren shipped both remainders and only one of the divisions, which is why the two
names never managed to explain themselves: one of them was the odd one out.

`modBy` is the one that behaves the way school arithmetic does at a negative
dividend, and a common trick is `modBy 2` to tell even from odd:

    Array.map (modBy 4) [ -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5 ]
        --             == [  3,  0,  1,  2,  3, 0, 1, 2, 3, 0, 1 ]

    Array.map (remainderBy 4) [ -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5 ]
        --                    == [ -1,  0, -3, -2, -1, 0, 1, 2, 3, 0, 1 ]

Daan Leijen's [Division and Modulus for Computer Scientists][dm] is the paper
behind both, and A11's table is its two rows.

[dm]: https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/divmodnote-letter.pdf

- instance: Integral BigInt (`//` and `remainderBy` truncate toward zero; `divFloor` and `modBy` round
toward negative infinity (see [`Integral`](#Integral)). A zero divisor gives
an answer, not a crash: `n // 0` is `0` and `remainderBy 0 n` is `n`.)
- instance: Integral Int (`//` and `remainderBy` truncate toward zero; `divFloor` and `modBy` round
toward negative infinity (see [`Integral`](#Integral)). A zero divisor gives
an answer, not a crash: `n // 0` is `0` and `remainderBy 0 n` is `n`.
`-2147483648 // -1` wraps back to `-2147483648`.)
- instance: Integral Int16 (`//` and `remainderBy` truncate toward zero; `divFloor` and `modBy` round
toward negative infinity (see [`Integral`](#Integral)). A zero divisor gives
an answer, not a crash: `n // 0` is `0` and `remainderBy 0 n` is `n`.
The smallest `Int16` divided by `-1` wraps back to itself.)
- instance: Integral Int64 (`//` and `remainderBy` truncate toward zero; `divFloor` and `modBy` round
toward negative infinity (see [`Integral`](#Integral)). A zero divisor gives
an answer, not a crash: `n // 0` is `0` and `remainderBy 0 n` is `n`.
The smallest `Int64` divided by `-1` wraps back to itself.)
- instance: Integral Int8 (`//` and `remainderBy` truncate toward zero; `divFloor` and `modBy` round
toward negative infinity (see [`Integral`](#Integral)). A zero divisor gives
an answer, not a crash: `n // 0` is `0` and `remainderBy 0 n` is `n`.
The smallest `Int8` divided by `-1` wraps back to itself.)
- instance: Integral UInt16 (`//` and `remainderBy` truncate toward zero; `divFloor` and `modBy` round
toward negative infinity (see [`Integral`](#Integral)). A zero divisor gives
an answer, not a crash: `n // 0` is `0` and `remainderBy 0 n` is `n`. For an unsigned type
truncating and flooring agree.)
- instance: Integral UInt32 (`//` and `remainderBy` truncate toward zero; `divFloor` and `modBy` round
toward negative infinity (see [`Integral`](#Integral)). A zero divisor gives
an answer, not a crash: `n // 0` is `0` and `remainderBy 0 n` is `n`. For an unsigned type
truncating and flooring agree.)
- instance: Integral UInt64 (`//` and `remainderBy` truncate toward zero; `divFloor` and `modBy` round
toward negative infinity (see [`Integral`](#Integral)). A zero divisor gives
an answer, not a crash: `n // 0` is `0` and `remainderBy 0 n` is `n`. For an unsigned type
truncating and flooring agree.)
- instance: Integral UInt8 (`//` and `remainderBy` truncate toward zero; `divFloor` and `modBy` round
toward negative infinity (see [`Integral`](#Integral)). A zero divisor gives
an answer, not a crash: `n // 0` is `0` and `remainderBy 0 n` is `n`. For an unsigned type
truncating and flooring agree.)
