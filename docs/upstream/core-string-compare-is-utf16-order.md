# `compare` on `String` orders UTF-16 code units, not characters

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22
**Not filed yet.**

## Summary

Every other `String` function in `core` is character-oriented: `count`, `slice`,
`toArray`, `foldl` and the rest walk codepoints, and `Char.toCode` reports a
codepoint. `compare` is the exception — it hands the two strings to JavaScript
`<`, which compares UTF-16 code units. Because a lead surrogate is
0xD800–0xDBFF, **every astral character sorts below every character in
U+E000–U+FFFF**:

```gren
compare "\u{FFFE}" "\u{10000}" == GT   -- both characters are one codepoint
compare "\u{10000}" "\u{FFFE}" == LT
```

The result is a consistent total order, just not the order the rest of the API
implies, so nothing raises and nothing looks wrong. `Array.sort`, `Dict` and
`Set` consult `compare` and nothing else, so they inherit it: a `Dict String v`
iterates its keys in UTF-16 order.

Strings of ASCII, Latin-1 or ordinary BMP text are unaffected, which is why this
does not show up in practice — the two orders diverge only when a string
containing an astral character (emoji, most historic scripts, mathematical
alphanumerics, and the higher CJK extensions) is compared against one starting
in U+E000–U+FFFF.

## Reproduction

```gren
module Main exposing (probe)

import Dict


probe : Array String
probe =
    let
        codes s =
            String.toArray s
                |> Array.map (\c -> String.fromInt (Char.toCode c))
                |> String.join "+"

        strings =
            [ "\u{10000}", "\u{FFFE}", "\u{10FFFF}", "\u{0041}" ]
    in
    [ Array.map codes (Array.sort strings) |> String.join ","
    , Array.foldl (\k d -> Dict.set k 0 d) Dict.empty strings
        |> Dict.keys
        |> Array.map codes
        |> String.join ","
    ]
```

| expression | characters, by codepoint | actual |
|---|---|---|
| `Array.sort strings` | `65,65534,65536,1114111` | **`65,65536,1114111,65534`** |
| `Dict.keys` | `65,65534,65536,1114111` | **`65,65536,1114111,65534`** |

U+FFFF is deliberately absent from the reproduction: that one literal is
miscompiled for an unrelated reason
([compiler#384](https://github.com/gren-lang/compiler/issues/384)), and one bug
per report.

## Cause

`core/src/Gren/Kernel/Utils.js`:

```js
function _Utils_cmp(x, y) {
  if (typeof x !== "object") {
    return x === y ? /*EQ*/ 0 : x < y ? /*LT*/ -1 : /*GT*/ 1;
  }
  …
```

A `String` is a JavaScript string, so it takes the first branch, and `<` on
JavaScript strings is defined as a lexicographic comparison of UTF-16 code
units. `_Utils_compare`, `_Utils_lt` and friends all route through it, and so
does every `Dict` and `Set` operation.

## Suggested fix

Compare codepoints. JavaScript's string iterator already yields codepoints
rather than code units, so the comparison is a short loop:

```js
function _Utils_cmpStrings(x, y) {
  if (x === y) return 0;
  const xs = x[Symbol.iterator]();
  const ys = y[Symbol.iterator]();
  for (;;) {
    const a = xs.next();
    const b = ys.next();
    if (a.done) return b.done ? 0 : -1;
    if (b.done) return 1;
    if (a.value !== b.value) {
      const ax = a.value.codePointAt(0);
      const bx = b.value.codePointAt(0);
      return ax < bx ? -1 : 1;
    }
  }
}
```

Two notes on the cost, since `compare` is on the hot path for every `Dict`:

- The fast path can stay. `x < y` and codepoint order agree unless one string
  contains a surrogate pair, and a cheap pre-check (`/[\uD800-\uDBFF]/` on
  either operand, or a comparison of the first differing code unit against
  0xD800) keeps ASCII and BMP comparisons at one native `<`.
- An alternative that needs no iteration is the standard code-unit remap: at
  the first differing code unit, compare `remap(a)` against `remap(b)`, where
  `remap(u)` is `u - 0x800` for `u >= 0xE000` and `u + 0x2000` for a surrogate
  (`0xD800 <= u < 0xE000`), and `u` otherwise. That sends the BMP tail down to
  0xD800–0xF7FF and the surrogates up to 0xF800–0xFFFF, which is codepoint
  order. The iterator version above is clearer, and the pre-check makes it as
  fast where it matters.

Whether `compare` should be codepoint-ordered at all is a documentation
question as much as an implementation one: nothing in `Basics.compare`'s docs
says which it is. But the rest of the `String` API answers it — `count` and
`slice` are in characters — and a `Dict String v` whose iteration order depends
on UTF-16 is a surprise that costs more to document than to fix.

## What Geng did with it

`corpus/accept/string-compare-codepoint-order`, with a `divergence.txt`
recording the UTF-16 answers for both compilers. Geng's D8 specifies codepoint
order for `String` (`DESIGN.md` §3.2, `docs/classes.md` §2.2), where it is free
on the UTF-8 backends and needs the comparison above on JS — which is the corpus
entry §3.2 asked for and did not have.
