# `chompUntil`, `chompUntilEndOr` and `lineComment` overshoot by the offset they start at, so a parser fails after its first line comment

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.6.0 (and 7.5.0, and `main`
at the same code), `gren-lang/node` 6.2.0, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-10-18-chompuntil-skips-ahead
**Filed:** 2026-10-18 as
[core#175](https://github.com/gren-lang/core/issues/175).

A language's whitespace parser skips a `--` comment and then the line break
after it:

```gren
P.succeed {}
    |> P.skip (P.token "x")
    |> P.skip P.spaces
    |> P.skip (P.lineComment "--")
    |> P.skip (P.chompChar '\n')
    |> P.skip (P.token "y")
    |> P.skip P.end
```

On `"x -- c\ny"` this parses with core 7.4.2. With core 7.5.0 and 7.6.0 it
fails at row 1, column 7, the end of the comment. `lineComment` consumed the
`\n` and the `y` too, so `chompChar '\n'` finds nothing to chomp.

The same goes for `chompUntil` and `chompUntilEndOr`. Each of the three
overshoots, and the amount it overshoots by is the offset it started at:

- At the start of the input, the offset is 0, so it stops in the right place.
  That is why a test that runs one of them on its own passes.
- After `token "abcd"` has consumed 4 characters, `chompUntil "h"` on
  `"abcdefghij"` stops 4 characters past the `h`.

Going too far has three visible effects:

- `getChompedString` returns too much: `"efghij"` where it should be `"efg"`.
- `getOffset` returns a number past the target. Here it returns 11, which is
  past the end of the 10-character input.
- The next parser starts in the wrong place, which is why the pipeline above
  fails.

The row and column are still right, so after one of these calls
`getPosition` and `getOffset` no longer agree.

## Reproduction

`./run.sh` (it runs under `devbox`, which provides `gren` 0.6.6 and node 22)
builds and runs `src/Main.gren`. Each row runs the prefix, a `token` or
nothing, and then the chomper, under `getChompedString`, and then
`getOffset` and `getPosition`:

| parser | source | answer | expected |
|---|---|---|---|
| `chompUntil "c"` | `"abc"` | "ab" offset 2, row 1, col 3 | "ab" offset 2, row 1, col 3 |
| `token "a", then chompUntil "c"` | `"abc"` | "bc" offset 3, row 1, col 3 | "b" offset 2, row 1, col 3 |
| `token "abcd", then chompUntil "h"` | `"abcdefghij"` | "efghij" offset 11, row 1, col 8 | "efg" offset 7, row 1, col 8 |
| `chompUntilEndOr "\n"` | `"-- c\nxyz"` | "-- c" offset 4, row 1, col 5 | "-- c" offset 4, row 1, col 5 |
| `token "x ", then chompUntilEndOr "\n"` | `"x -- c\nyz"` | "-- c\ny" offset 8, row 1, col 7 | "-- c" offset 6, row 1, col 7 |
| `token "x ", then lineComment "--"` | `"x -- c\nyz"` | "-- c\nyz" offset 10, row 1, col 7 | "-- c" offset 6, row 1, col 7 |

`"abcdefghij"` is 10 units long, and `getOffset` answers 11. The same
program against core 7.4.2 gives the expected column on every row, and the
pipeline above parses.

`compiler-common` 3.0.0's whitespace parser is that pipeline, so any tool
built on it stops parsing at the second line comment of a module, or the
first that is not at the very start: with core 7.6.0, `gren-format` cannot
format a module whose header is followed by `-- a comment`.

## Cause

`findSubString` in `src/String/Parser/Advanced.gren`, which `chompUntil` and
`chompUntilEndOr` call and `lineComment` calls through `chompUntilEndOr`,
was rewritten in `d90f90d` ("Fix parsers position reporting when faced with
code points", released in 7.5.0) to search from the parser's offset:

```gren
findSubString smallString offset row col bigString =
  when String.unitFirstIndexOfFrom offset smallString bigString is
    Just idx ->
      let
        slice =
          String.sliceUnits offset idx bigString
        ...
      in
      { newOffset = offset + idx
      , ...
```

`String.unitFirstIndexOfFrom` answers an index into the whole string, as its
documentation shows (`unitFirstIndexOfFrom 4 "try" "try and try again" ==
Just 8`), and `sliceUnits offset idx` uses it that way. `newOffset` adds the
offset to it a second time. Before `d90f90d` the search ran over a slice that
started at the offset, so its index was relative and the addition was right.

## Fix

`newOffset = idx`. This is correct because `idx` is already the position of
the match in the whole input, which is exactly where the parser should stop.
The function itself treats `idx` that way when it computes `slice`
(`sliceUnits offset idx`), and the new row and column are counted from that
slice, which is why they come out right. Only `newOffset` treats `idx` as
relative to `offset`, and the fix makes it agree with the rest of the
function. The `Nothing` branch does not use `idx`, so it is unchanged.

With that one change made in `gren-format`'s compiled
JavaScript against core 7.6.0, its 93 tests pass, where 15 failed, and it
formats a module with a line comment after its header.
