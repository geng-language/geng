# `^` with a negative exponent puts `0.5` and `Infinity` into an `Int`

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22

## Summary

`^` is `Math.pow` with no integer case, so an `Int`-typed expression evaluates
to a fraction, or to `Infinity`:

```gren
2 ^ -1      --> 0.5         -- typed Int
0 ^ -1      --> Infinity    -- typed Int
```

Both are reachable with a computed exponent, no cast, no `Float` anywhere in
the expression, and no warning. `String.fromInt` on the first prints `0.5`.

## Reproduction

Operands are computed rather than literal, so this is not constant folding, and
both the inlined and the kernel path are shown, in case the two ever differ as
they do for `//` (#383):

```gren
apply : (Int -> Int -> Int) -> Int -> Int -> Int
apply f a b =
    f a b


two : Int
two =
    String.count "ab"


minusOne : Int
minusOne =
    negate (String.count "a")
```

| expression | result |
|---|---|
| `String.fromInt (two ^ minusOne)` | `0.5` |
| `String.fromInt (apply (^) two minusOne)` | `0.5` |
| `String.fromInt ((two - two) ^ minusOne)` | `Infinity` |

## Cause

`core/src/Gren/Kernel/Basics.js`:

```js
var _Basics_pow = F2(Math.pow);
```

`Math.pow` is the float operation. Elm has the same definition and the same
behaviour, so this is inherited rather than introduced.

## Suggested fix

Truncate the true value toward zero for the integer case, which is what every
other integer operation in the language does with a fractional result:

| expression | result |
|---|---|
| `2 ^ -1` | `0` |
| `1 ^ -n` | `1` |
| `(-1) ^ -n` | `1` if `n` is even, `-1` if odd |
| `0 ^ -1` | `0`, matching `0 // 0 == 0` |

That keeps one `^` for both `Int` and `Float` and makes the integer case total
with a single branch. It requires the code generator to know which of the two
it is emitting, which it does — the operand type is known at the call site.

The alternative shapes are worse: an unsigned exponent makes the bad case
unrepresentable but forces a conversion at nearly every call site and takes `^`
out of `number`; crashing fires on a computed exponent rather than on an
obvious mistake, and adds a third way for arithmetic to end a program.

## Relationship to #383

Different operator, same class of defect: an `Int`-typed expression whose value
is not an `Int`, because a JS float operation was used unguarded. #383 is `//`
disagreeing with itself depending on inlining; this one is `^` agreeing with
itself and being wrong in both places. A pass over the numeric kernel asking
"which of these can return a non-integer for `Int` operands?" would find both,
plus `remainderBy 0` (filed separately).
