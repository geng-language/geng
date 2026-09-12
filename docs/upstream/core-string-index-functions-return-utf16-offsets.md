# `firstIndexOf`, `lastIndexOf` and `indices` return UTF-16 offsets, which no other `String` function accepts

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22
**Reproduction:** `2026-09-12-string-index-units`; `./run.sh` prints the figure
below.
**Filed:** 2026-09-12 as
[core#148](https://github.com/gren-lang/core/issues/148).

## Summary

`String` is character-oriented: `count`, `slice`, `takeFirst`, `dropFirst`,
`reverse`, `toArray` and `pad` all work in codepoints, and
[#130](https://github.com/gren-lang/core/issues/130) was fixed by making
`_String_slice` count codepoints rather than UTF-16 code units.

The three functions that *produce* an index were not part of that fix.
`firstIndexOf`, `lastIndexOf` and `indices` are `String.prototype.indexOf` and
`lastIndexOf`, so they answer in **UTF-16 code units** — the unit no other
function in the module accepts. For any string with a non-BMP character before
the match, an index handed straight back to `slice` points past where it was
found:

```gren
s = "𝄞ab"                      -- U+1D11E, then "a", then "b"

String.count s                 -- 3          (codepoints)
String.unitLength s            -- 4          (code units)

String.firstIndexOf "a" s      -- Just 2     (code units; the character is at 1)
String.slice 2 3 s             -- "b"        (codepoints; "a" is at 1)
```

So the natural composition is wrong, silently, and only for strings containing
astral characters — emoji, mathematical alphanumerics, most historic scripts, the
higher CJK extensions:

```gren
when String.firstIndexOf needle haystack is
    Just i ->
        String.slice i (i + String.count needle) haystack   -- not the match
    Nothing ->
        ""
```

`String.indices` has the same problem and compounds it: its loop advances by
`sub.length`, which is also code units, so every offset it returns is shifted by
the number of astral characters before it.

## Reproduction

`𝄞` is U+1D11E: one codepoint, two UTF-16 units. So in `"𝄞ab"` the character
`"a"` is at codepoint index 1 and code-unit index 2, and that one-unit
difference is the whole of the bug. `needleAt` below is the natural
composition — find a needle, slice at what was found — and it is the row to
read first.

```gren
module Main exposing (probe)


clef : String
clef =
    "𝄞ab"


needleAt : String -> String
needleAt needle =
    when String.firstIndexOf needle clef is
        Just i ->
            String.slice i (i + String.count needle) clef

        Nothing ->
            "not found"


showIndex : Maybe Int -> String
showIndex m =
    when m is
        Just n ->
            String.fromInt n

        Nothing ->
            "-"


probe : Array String
probe =
    [ needleAt "a"
    , needleAt "b"
    , needleAt "𝄞"
    , showIndex (String.firstIndexOf "a" clef)
    , showIndex (String.lastIndexOf "b" clef)
    , String.join "," (Array.map String.fromInt (String.indices "b" clef))
    , String.join "," (Array.map String.fromInt (String.indices "𝄞" "𝄞a𝄞"))
    , String.slice 1 2 clef
    , String.fromInt (String.count clef)
    , String.fromInt (String.unitLength clef)
    ]
```

| expression | expected, in codepoints | actual |
|---|---|---|
| `needleAt "a"` | `"a"` | **`"b"`** |
| `needleAt "b"` | `"b"` | **`""`** (index 3 is past the end) |
| `needleAt "𝄞"` | `"𝄞"` | `"𝄞"` (index 0, so nothing to shift) |
| `String.firstIndexOf "a" clef` | `Just 1` | **`Just 2`** |
| `String.lastIndexOf "b" clef` | `Just 2` | **`Just 3`** |
| `String.indices "b" clef` | `[2]` | **`[3]`** |
| `String.indices "𝄞" "𝄞a𝄞"` | `[0,2]` | **`[0,3]`** |
| `String.slice 1 2 clef` | `"a"` | `"a"` (consumers are already codepoints) |
| `String.count clef` | `3` | `3` |
| `String.unitLength clef` | `4` | `4` (the one function specified in units) |

The first two rows are the failure a caller sees: `needleAt "a"` returns the
character *after* the one it found, and `needleAt "b"` returns the empty string
because the index it was handed is past the end of a three-codepoint string.
Neither reports an error. A string of BMP-only text produces the expected
column throughout, which is why this has gone unnoticed.

## The fix

The three kernel functions have to convert their answer, or search over
codepoints. Converting is the smaller change and keeps `indexOf`'s native
search:

```js
// Codepoints before UTF-16 offset `unitOffset`.
function _String_cpOffset(str, unitOffset) {
  var count = 0;
  for (var i = 0; i < unitOffset; ) {
    i += str.codePointAt(i) > 0xffff ? 2 : 1;
    count++;
  }
  return count;
}
```

`_String_indexOf` and `_String_lastIndexOf` then wrap their result in it, and
`_String_indexes` maps over its own. A string of BMP-only text costs one pass
over the prefix; a `charCodeAt` loop with no surrogate in it is cheap, and the
alternative — iterating codepoints while matching — gives up
`indexOf`'s native search.

`String.indices`'s `i = i + subLen` advance stays in code units, since it is an
offset into the same string it searched; only what is pushed onto the result
needs converting.

Two API notes, since this is a behaviour change either way:

- The documentation does not currently say which unit any of the three answers
  in — "Unless otherwise noted, all functions in this module deal with code
  points" is the module's header, and these three are not noted. So the fix is
  the documented behaviour rather than a new one.
- If the code-unit offsets are wanted, they belong beside the rest of the
  `*Units` family (`unitLength`, `getUnit`, `sliceUnits`) as
  `firstIndexOfUnits` and friends, where a caller asking for units says so.

## What Geng did with it

`corpus/accept/string-index-units`, with a `divergence.txt` recording the
code-unit answers for both compilers. Geng's D8 makes `String` opaque with a
codepoint API (`DESIGN.md` §3.2), and `core.md` C13's `index_of` primitive is
specified as a codepoint index on every backend, so the fork answers `1` once
`docs/m1b-str.md` §T10's step 3 lands. The survey that found it is
`docs/m1b-str.md` §T2.
