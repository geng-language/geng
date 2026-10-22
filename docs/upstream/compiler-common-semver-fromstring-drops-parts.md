# `SemanticVersion.fromString` drops parts that are not numbers before counting them

**Repository:** `gren-lang/compiler-common`
**Found against:** `gren` 0.6.6, `gren-lang/compiler-common` 4.0.0, `gren-lang/core` 7.6.1, `gren-lang/node` 6.2.0, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-10-20-semver-fromstring-drops-parts
**Filed:** no; fixed upstream 2026-10-22 by `d510bb9` (`compiler-common` 4.1.0), the same fix this report gives, so it need not be filed.

## Summary

`SemanticVersion.fromString` answers `Just 1.2.3` for strings that are not
versions, whenever three of their `.`-separated parts are numbers:

| call | answer | expected |
|---|---|---|
| `fromString "1.2.3"` | `Just 1.2.3` | `Just 1.2.3` |
| `fromString "1.2.3.x"` | `Just 1.2.3` | `Nothing` |
| `fromString "1.x.2.3"` | `Just 1.2.3` | `Nothing` |
| `fromString "1.2.3."` | `Just 1.2.3` | `Nothing` |
| `fromString "1.-1.2.3"` | `Just 1.2.3` | `Nothing` |
| `fromString "x.1.2.3"` | `Just 1.2.3` | `Nothing` |
| `fromString "1.2.3.4"` | `Nothing` | `Nothing` |

It splits on `.`, keeps only the parts `String.toInt` reads and that are not
negative (`Array.mapAndKeepJust String.toInt`, then `Array.keepIf (\num ->
num >= 0)`), and only then asks for exactly three. A part that is not a number
is removed rather than refused.

## Reproduction

`gren.json`: a node application with `"gren-lang/compiler-common": "4.0.0",
"gren-lang/core": "7.6.1", "gren-lang/node": "6.2.0"` (indirect
`"gren-lang/url": "6.0.0"`). `src/Main.gren` prints `fromString` of each string
in the table:

```gren
show : String -> String
show input =
    let
        answer =
            when SemanticVersion.fromString input is
                Just v ->
                    "Just " ++ SemanticVersion.toString v

                Nothing ->
                    "Nothing"
    in
    "fromString \"" ++ input ++ "\" = " ++ answer ++ "\n"
```

## Fix

Refuse the string when any part is not a non-negative integer: map the parts
with `String.toInt` and match exactly three `Just`s, each `>= 0`, instead of
dropping the parts that fail.
