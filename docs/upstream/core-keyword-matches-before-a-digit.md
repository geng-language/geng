# `String.Parser.keyword` matches in front of a digit since 7.5.0

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.5.0 (and `main` at
`2bd7c75`), `gren-lang/node` 6.2.0, node 22
**Filed:** not yet. It follows up
[core#144](https://github.com/gren-lang/core/issues/144), closed by `4250172`.

## Summary

`4250172` fixed core#144: `keyword` took a non-ASCII letter after the keyword as
a word boundary. The fix replaces the boundary test
`Char.isAlphaNum c || c == '_'` with `\p{L}` or `_`. That adds the letters
outside ASCII and drops the digits. So since 7.5.0, `keyword "let"` succeeds
in front of `1`, where 7.4.2 refused it.

`run (P.keyword "let") source`:

| source | 7.4.2 | 7.5.0 | should be |
|---|---|---|---|
| `letters` | `Err` | `Err` | `Err` |
| `let_` | `Err` | `Err` | `Err` |
| `let1` | `Err` | **`Ok`** | `Err` |
| `let9x` | `Err` | **`Ok`** | `Err` |
| `let١` (U+0661) | `Ok` | `Ok` | `Err` |
| `letés` (U+00E9) | `Ok` | `Err` | `Err` |
| `let` | `Ok` | `Ok` | `Ok` |

A parser for a language whose names may contain digits, which is most of them,
now reads `let1 = 5` as the keyword `let` followed by `1 = 5`. As with
core#144, `keyword` succeeds and the error comes later, about something else.

## Reproduction

`~/prj/gren-bug-reports/2026-10-07-keyword-before-digit`: `./run.sh` builds and
runs `src/Main.gren` under `devbox`, which provides `gren` 0.6.6 and node 22.
It prints each source with `keyword "let" |> skip end` and then `keyword "let"`
alone. Changing `gren.json` to core 7.4.2 and node 6.1.3 gives the 7.4.2 column.

## Fix

core#144 suggested `[\p{L}\p{N}_]`, which keeps the digits and adds the rest of
Unicode's:

```gren
letterRegex =
    Regex.fromString "[\\p{L}\\p{N}_]"
        |> Maybe.withDefault Regex.never

isKeywordInner c =
    String.fromChar c |> Regex.contains letterRegex
```
