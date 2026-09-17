# A shrinking test passes when the value it got is a substring of the one it expected

**Repository:** `gren-lang/test`
**Found against:** `gren` 0.6.6, `gren-lang/test` 5.0.0, `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-09-17-test-simplify-check-is-substring`; `./run.sh` prints the
transcript below.
**Filed:** not yet.

## Summary

The suite's shrinking tests check their answer with `String.contains`.
`tests/src/Helpers.gren`'s `testSimplifyingWith` passes when
`String.contains given description`, where `given` is the value the fuzzer shrank
to and `description` is the expected value written as text. A value whose text
is inside the expected text passes.

One row passes only because of this. `FuzzerTests`' `floatRange` row
"(0,+) non-zero" expects `1.1102230246251567e-15`, and the fuzzer shrinks to `5`:

| | |
|---|---|
| shrunk to | `5` |
| expected | `1.1102230246251567e-15` |
| `String.contains given description` | `True` |
| `given == description` | `False` |

## Reproduction

The row built as the helper builds it, with its label, seed `2242652938` and
1,000 runs:

```
$ ./run.sh
$ gren make Main && node app
simplified to:       5
expected:            1.1102230246251567e-15
String.contains given description = True
given == description = False
```

## The fix

`simplifiesTowardsMany` joins several expected values with `|`, which is
probably why the check is `contains`. Split and compare exactly:

```gren
                Just g ->
                    if Array.member g (String.split "|" description) then
                        Ok {}
```

The "(0,+) non-zero" row then fails, and its expected value should be `5`.

The suite does not build on 0.6.6 as released (`test-suite-does-not-build.md`);
this was found with that report's fixes applied, while porting `gren-lang/test`
to Geng (`m1b-test.md` §TS6).
