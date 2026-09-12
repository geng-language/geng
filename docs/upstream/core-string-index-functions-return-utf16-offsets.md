# `firstIndexOf`, `lastIndexOf` and `indices` return UTF-16 offsets, which no other `String` function accepts

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22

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

```gren
module Main exposing (probe)


clef : String
clef =
    "𝄞ab"


probe : Array String
probe =
    let
        showIndex m =
            when m is
                Just n ->
                    String.fromInt n

                Nothing ->
                    "-"
    in
    [ "count = " ++ String.fromInt (String.count clef)
    , "unitLength = " ++ String.fromInt (String.unitLength clef)
    , "firstIndexOf a = " ++ showIndex (String.firstIndexOf "a" clef)
    , "lastIndexOf b = " ++ showIndex (String.lastIndexOf "b" clef)
    , "indices b = " ++ String.join "," (Array.map String.fromInt (String.indices "b" clef))
    , "slice 1 2 = " ++ String.slice 1 2 clef
    ]
```

Observed:

```
count = 3
unitLength = 4
firstIndexOf a = 2
lastIndexOf b = 3
indices b = 3
slice 1 2 = a
```

Expected, if an index is a codepoint index as `slice` reads it: `1`, `2`, `2`.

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
