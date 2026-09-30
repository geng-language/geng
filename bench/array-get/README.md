# `Array.get` in a loop

`docs/m3-bytes-access.md` §BA12's measurements. `src/Get.geng` reads a million
`Int`s through `Array.get` (a sum, 16 times, and a million binary searches)
beside `Array.foldl`, which reads no `Maybe` and is the floor.

`./run.py` builds it natively (clang), for node and for the BEAM, and prints
each workload's best of seven in milliseconds; every column has to print the
same check values.

`inline-knobs.patch` is the survey's patch to the fork's `Core.Pass.Inline`,
not committed there: `git apply` it in `vendor/gren-lang/compiler` and
`devbox run build`, and these environment variables steer the inliner of every
build after:

| variable | what |
|---|---|
| `GENG_INLINE_FORCE=Array.get` | opens every call to the named functions (and their `$k` copies) whatever their size |
| `GENG_INLINE_SIZE=N` | `sizeLimit` is `N` instead of 24 |
| `GENG_INLINE_FLOAT=1` | a `case` of a `let` is the `let` of the `case`, so case-of-case reaches the `case` inside |
| `GENG_INLINE_REPORT=1` | prints `INLINE-OVER <size> <name>` for every called candidate over the limit |

`count-calls.c` counts calls per function in a native program (its header
says how).
