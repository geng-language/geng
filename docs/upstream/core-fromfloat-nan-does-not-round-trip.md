# `String.fromFloat` on a NaN produces a string `String.toFloat` rejects

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22
**Status: not filed.** Reviewed 2026-09-09 and held back — the judgement is
that upstream is unlikely to want it, for the reasons in
`docs/upstream/README.md`. The report is kept because the defect is real and
because `m1b-ryu.md` §Y4 rests on it; what it asks for is Geng's own decision
now, registered in `docs/open-items.md`.

## Summary

`String.fromFloat` renders a NaN as `"NaN"`, and `String.toFloat "NaN"` is
`Nothing`. The two functions are each other's inverse for every other finite
and infinite value, so this is the one input where the pair does not compose:

```gren
String.toFloat (String.fromFloat (0.0 / 0.0))   --> Nothing
String.toFloat (String.fromFloat (1.0 / 0.0))   --> Just Infinity
String.toFloat (String.fromFloat 0.1)           --> Just 0.1
```

Nothing in the language rules a NaN out of a `Float`. It arrives from `0/0`,
from `sqrt -1`, from `logBase` of a negative, and from any JSON or FFI boundary
that hands one over — so a program that serializes a `Float` with `fromFloat`
and reads it back with `toFloat` loses exactly one value, silently, and only
for inputs it may never have in a test.

## Reproduction

```gren
module Main exposing (main)


nan : Float
nan =
    0.0 / 0.0


inf : Float
inf =
    1.0 / 0.0


main : String
main =
    String.join "\n"
        [ "fromFloat nan  = " ++ String.fromFloat nan
        , "fromFloat inf  = " ++ String.fromFloat inf
        , "roundtrip nan  = " ++ show (String.toFloat (String.fromFloat nan))
        , "roundtrip inf  = " ++ show (String.toFloat (String.fromFloat inf))
        ]


show : Maybe Float -> String
show m =
    when m is
        Nothing -> "Nothing"
        Just f -> "Just " ++ String.fromFloat f
```

| expression | result |
|---|---|
| `String.fromFloat nan` | `NaN` |
| `String.fromFloat inf` | `Infinity` |
| `String.toFloat (String.fromFloat nan)` | `Nothing` |
| `String.toFloat (String.fromFloat inf)` | `Just Infinity` |

The operands are computed rather than literal, so this is not constant folding.

## Cause

`core/src/Gren/Kernel/String.js`:

```js
function _String_fromNumber(number) {
  return number + "";
}

function _String_toFloat(s) {
  if (s.length === 0 || /[\sxbo]/.test(s)) {
    return __Maybe_Nothing;
  }
  var n = +s;
  // faster isNaN check
  return n === n ? __Maybe_Just(n) : __Maybe_Nothing;
}
```

`fromFloat` is JavaScript's `Number::toString`, which spells a NaN `"NaN"`.
`toFloat`'s `n === n` is there to reject garbage — `+"cats"` is NaN, and the
documented example `String.toFloat "cats" == Nothing` depends on it. That check
is right and is not the bug. The bug is that `fromFloat` emits a spelling
outside the language `toFloat` accepts, and `"NaN"` is caught by the same guard
that catches `"cats"` because `+"NaN"` and `+"cats"` are the same value.

`"Infinity"` escapes only by accident: `+"Infinity"` is a number that equals
itself, so the guard lets it through.

Elm has the same two definitions and the same behaviour, so this is inherited
rather than introduced.

## Suggested fix

Accept the spelling `fromFloat` produces, in `toFloat`, before the `n === n`
guard:

```js
function _String_toFloat(s) {
  if (s.length === 0 || /[\sxbo]/.test(s)) {
    return __Maybe_Nothing;
  }
  if (s === "NaN") {
    return __Maybe_Just(NaN);
  }
  var n = +s;
  return n === n ? __Maybe_Just(n) : __Maybe_Nothing;
}
```

Three characters of behaviour change and no existing result moves: `"NaN"` is
the only string `+` maps to NaN that anyone would write on purpose, and it is
the only one `fromFloat` can produce.

The alternative — have `fromFloat` render a NaN as something `toFloat` already
reads — has no candidate. There is no numeric literal for NaN.

Whether `toFloat` should also accept `"nan"`, `"Infinity"` in other cases, or
the other spellings a JSON decoder might hand it is a separate question and not
part of this report; the claim here is only that `toFloat . fromFloat` should
be total.

## A second, weaker asymmetry in the same pair

`String.fromFloat -0.0` is `"0"`, so the sign of negative zero does not survive
the round trip either:

```gren
String.fromFloat -0.0                 --> "0"
String.toFloat "0"                    --> Just 0.0
```

This one is arguable rather than clearly wrong — `-0.0 == 0.0` is `True`, so
the two values are indistinguishable by `==` — but they are distinguishable
by `1 / x`, and every other Gren-visible property of the pair is preserved by
`fromFloat`. `Number::toString` is the whole cause again: JavaScript spells
negative zero `"0"`. It is noted here rather than filed separately because a
fix for it would land in the same function.
