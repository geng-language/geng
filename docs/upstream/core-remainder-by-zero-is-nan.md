# `remainderBy 0` puts `NaN` in an `Int`, while its sibling `modBy 0` crashes

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22

## Summary

Three functions in `Math` divide, and a zero divisor gets three different
answers:

| expression | result | kind of answer |
|---|---|---|
| `7 // 0` | `0` | a number |
| `Math.remainderBy 0 7` | `NaN` | not an `Int` |
| `Math.modBy 0 7` | *program dies* | a runtime exception |

`remainderBy` is the one to fix first. Its type is `Int -> Int -> Int`, and it
returns a value that is not an integer, with no error, no `Maybe`, and no note
in its documentation. The `NaN` then propagates: it compares unequal to
everything including itself, it survives `String.fromInt` as the text `"NaN"`,
and it corrupts any `Int` accumulator it reaches.

## Reproduction

The divisor is computed, so this is not constant folding:

```gren
zero : Int
zero =
    String.count "ab" - String.count "ab"


r : Int
r =
    Math.remainderBy zero 7
```

| expression | result |
|---|---|
| `String.fromInt r` | `NaN` |
| `r == 0` | `False` |
| `r == r` | `False` |
| `toFloat r` | `NaN` |

## Cause

`core/src/Gren/Kernel/Math.js`:

```js
var _Math_remainderBy = F2(function (b, a) {
  return a % b;
});
var _Math_modBy = F2(function (modulus, x) {
  var answer = x % modulus;
  return modulus === 0
    ? __Debug_crash(11)
    : …
});
```

`modBy` guards the zero divisor; `remainderBy` does not. `//` is unguarded too
but survives by accident: `_Basics_idiv` is `Math.trunc(a / b)`, which is
`Infinity`, and the code generator's inline form appends `| 0`, which turns
that into `0`.

## Suggested fix

Whatever answer is chosen, the three should agree on the shape of it. Three
options, in the order I would rank them:

1. **Total, with the division identity preserved.** `remainderBy 0 n == n` and
   `modBy 0 n == n`, matching `n // 0 == 0`, so that
   `n == (n // d) * d + remainderBy d n` still holds at `d == 0`. Lean and Coq
   define division this way for the same reason. This is what Geng does, and
   the value of it is that no arithmetic expression in the language has a
   non-answer.
2. **Both crash.** Consistent with today's `modBy`, and at least the failure is
   loud — but it puts a second runtime exception into a language that
   advertises none, and `//` would have to join them to be consistent.
3. **`Maybe`-returning siblings**, with the plain names doing (1).

What should not stay is the current state, where the sibling functions
disagree about whether a zero divisor is a crash, a `NaN`, or a `0`.

If (1) is taken, `_Math_remainderBy` becomes:

```js
var _Math_remainderBy = F2(function (b, a) {
  return b === 0 ? a : a % b;
});
```

and `_Math_modBy`'s `__Debug_crash(11)` becomes `x`.

## Documentation, either way

`modBy`'s docstring does not mention that a zero modulus terminates the
program. Whatever is decided about the behaviour, the crash — while it exists —
belongs in the documentation of the only two functions in `core` that can end a
program on ordinary numeric input.
