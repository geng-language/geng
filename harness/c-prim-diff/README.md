# `c-prim-diff` — `geng_prim.h` against the JavaScript, primitive by primitive

`docs/m3-native.md` §NA22. `harness/native.py` runs this.

`harness/beam-prim-diff/gen.js` writes the table: every primitive, at every
combination of a list of edge values, answered by the JavaScript the JS
backend emits for it: the numeric groups' expressions are the compiler's own,
written by `GENG_DUMP_PRIM_JS` from a build of `accept/prim-coverage`
(`run.dump_prim_js`, `docs/m2-beam.md` §BM34), not a copy. `check.c` reads the same table and applies
`internal/c-backend/runtime/geng_prim.h`'s primitive of the same name, and
`native.py` compiles and runs it three ways — clang `-O2`, gcc `-O2`, clang
under UBSan — as it compiles every program.

`beam-prim-diff/README.md` has the encoding and the argument for why this is a
test and not a tautology; the C kernel is a third implementation of the same
specification beside the JavaScript and the Erlang.

A primitive's C signature is its shapes (D501), so a `UInt32` is stored in an
`int32_t`: `check.c`'s `PRIMS` table gives every primitive's Geng argument and
result types, which say how a value is decoded into its storage and printed
back. A row for a primitive the table does not have is counted and named, not
failed, and a primitive in the table with no row is a failure. Each group of
§NA16's fifth step adds its entries here.
