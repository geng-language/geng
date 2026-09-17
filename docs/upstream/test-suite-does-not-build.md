# `gren-lang/test`'s own test suite does not build with gren 0.6.6

**Repository:** `gren-lang/test`
**Found against:** `gren` 0.6.6, `gren-lang/test` 5.0.0, `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3, `gren-lang/test-runner-node` 7.0.0, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-09-17-test-suite-does-not-build`; `./run.sh` prints the
transcript below.
**Filed:** not yet.

## Summary

`tests/` was last changed on 2024-06-22 and still targets Gren 0.4, so the
library that tests Gren programs has a suite nobody can run on the current
compiler. Its `gren.json` names `gren-version` 0.4.0, `core` 5.0.0, `node`
4.0.0 and `test-runner-node` 4.0.0, none of which install on 0.6.6, and
`run-tests.sh` passes a file path to `gren make`, which 0.6.6 refuses. With the
dependencies moved to the current releases, the suite does not parse:

```
$ gren make TestsMain
-- UNEXPECTED ARROW ------------------------------------------- src/Helpers.gren
-- UNEXPECTED ARROW --------------------------------------- src/RunnerTests.gren
-- MISSING EXPRESSION ------------------------- src/ShrinkingChallengeTests.gren
```

| what | where | today's spelling |
|---|---|---|
| `case … of` | 30 places, 5 modules | `when … is` |
| a variant with more than one parameter | `Heap`, and the calculator's `Add` and `Div`, in `ShrinkingChallengeTests` | a record |
| `AbsoluteOrRelative a b` | `FloatWithinTests`, 5 places | `AbsoluteOrRelative { absolute = a, relative = b }` |
| `String.length`, `Array.flatMap`, `Array.filterMap` | `Helpers`, `FuzzerTests`, `ShrinkingChallengeTests` | `String.unitLength`, `Array.mapAndFlatten`, `Array.mapAndKeepJust` |
| `gren make src/TestsMain.gren` | `run-tests.sh` | `gren make TestsMain` |

## The fix

The changes in the table. With them, on gren 0.6.6, `TestsMain` passes 382 of
382 and `SeedTestsMain` 1 of 1. The suite is what says whether the fuzzer and its
shrinking are right, so it matters more than most tests do.
