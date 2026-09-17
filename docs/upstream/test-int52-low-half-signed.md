# `Fuzz.float` reads a low half with its top bit set as negative

**Repository:** `gren-lang/test`
**Found against:** `gren` 0.6.6, `gren-lang/test` 5.0.0, `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-09-17-test-int52-low-half-signed`; `./run.sh` prints the
transcript below.
**Filed:** not yet.

## Summary

`MicroBitwiseExtra.int52FromTuple` builds a 52-bit number from two 32-bit
halves, and for the low half it calls `signedToUnsigned` **before**
`keepBits 32`. `keepBits` is `Bitwise.and`, which answers a signed 32-bit
number, so a low half of `0x80000000` or more comes out negative and the result
is `2^32` too small. `int52ToTuple` does the two steps in the right order, so
the pair does not round trip.

`Fuzz.Float.wellShrinkingFloat` calls it for every float whose fractional flag
is clear, which is how `Fuzz.float` makes whole numbers:

| `(hi, lo)` | `wellShrinkingFloat` | expected |
|---|---|---|
| `(0, 0x7FFFFFFF)` | `2147483647` | `2147483647` |
| `(0, 0x80000000)` | `-2147483648` | `2147483648` |
| `(0, 0xFFFFFFFF)` | `-1` | `4294967295` |
| `(1, 0x80000000)` | `2147483648` | `6442450944` |
| `int52FromTuple (int52ToTuple 2147483648)` | `-2147483648` | `2147483648` |

The shrinker takes a smaller `(hi, lo)` to be a simpler float, and between two
neighbouring choices the value jumps from `2147483647` to `-2147483648`.

## Reproduction

```
$ ./run.sh
$ gren make Main && node app
{ hi = 0, lo = 2147483646 }  int52FromTuple = 2147483646  wellShrinkingFloat = 2147483646
{ hi = 0, lo = 2147483647 }  int52FromTuple = 2147483647  wellShrinkingFloat = 2147483647
{ hi = 0, lo = 2147483648 }  int52FromTuple = -2147483648  wellShrinkingFloat = -2147483648
{ hi = 0, lo = 4294967295 }  int52FromTuple = -1  wellShrinkingFloat = -1
{ hi = 1, lo = 0 }  int52FromTuple = 4294967296  wellShrinkingFloat = 4294967296
{ hi = 1, lo = 2147483648 }  int52FromTuple = 2147483648  wellShrinkingFloat = 2147483648
int52FromTuple (int52ToTuple 2147483648) = -2147483648
```

Both modules are internal, so the program puts the package's `src/` on its
source path and calls them directly.

## The fix

```gren
        (lowBits
            |> keepBits 32
            |> signedToUnsigned
        )
```

Found while porting `gren-lang/test` to Geng, whose port keeps both halves as
`UInt32` and does not have the problem (`m1b-test.md` §TS6).
