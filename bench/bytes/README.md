# What `Bytes` costs as Geng source

Measurements for `docs/m1b-bytes-prim.md`, the survey of the `bytes_` and `bt_`
primitives and their port. Nothing here is `core`'s code.

| file | what it is | section |
|---|---|---|
| `prototype.patch` | `Bytes`, `Bytes.Decode` and `Bytes.Encode` in Geng over a kernel holding only the proposed primitives, as a diff against `core` at `73cb621`; the survey's, kept as its record | §BY2, §BY4 |
| `src/Bench.gren` | every decoder and encoder row by row, and `flatten` and `==` | §BY3, §BY4, §BY14 |
| `depth/src/Depth.gren` | how deep a decoder nests before the stack runs out | §BY2.3, §BY13.1 |
| `scratchify.py` | rewrites a generated program's float bits primitives onto one shared buffer; the survey's hand patch, which the compiler now does (§BY10) | §BY3 |
| `run.sh` | builds `Bench` and `harness/wire-codec` against `core` as built and against `core` at `73cb621`, the last commit with `Bytes.js`; compares the codec's `check` between them and prints medians of `ROUNDS` runs | §BY14 |

`run.sh` makes the kernel's worktree at `.harness-work/core-kernel` if it is not
there, and builds under `.harness-work/bytes-bench`. The codec reads the
`.corepb` files `harness/wire.py` left under `/tmp/geng-wire/dump` and
`/tmp/geng-wire/malformed`, so run the `wire` gate first; `WIRE_INPUTS=DIR`
replaces the timing's inputs, not `check`'s. The survey's version of `run.sh`,
the kernel against the prototype, is the one in geng-lang `3817d17`.

`depth/` is built by hand, once as it is and once with `GENG_CORE` naming
another `core`, whose `gren.json` has to say `"name": "core"` (`m1b-manifest.md`
5b):

```bash
export PATH=$PWD/.devbox/nix/profile/default/bin:$PATH
export GENG_BIN=$PWD/vendor/gren-lang/compiler/geng
cd bench/bytes/depth && node ../../../vendor/gren-lang/compiler/app make Depth --optimize --output=app
node app 1800 && node app 2200
```
