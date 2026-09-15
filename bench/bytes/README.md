# What `Bytes` costs as Geng source

Measurements for `docs/m1b-bytes-prim.md`, the survey of the `bytes_` and `bt_`
primitives. Nothing here is `core`'s code.

| file | what it is | survey |
|---|---|---|
| `prototype.patch` | `Bytes`, `Bytes.Decode` and `Bytes.Encode` in Geng over a kernel holding only the proposed primitives, as a diff against `core` at `73cb621` | §BY2, §BY4 |
| `src/Bench.gren` | every decoder and encoder row by row, and `flatten` and `==` | §BY3, §BY4 |
| `depth/src/Depth.gren` | how deep a decoder nests before the stack runs out | §BY2.3 |
| `scratchify.py` | rewrites a generated program's float bits primitives onto one shared buffer | §BY3 |
| `run.sh` | builds `Bench` and `harness/wire-codec` against `core` and against the prototype, and prints medians of `ROUNDS` runs | §BY2.2, §BY4 |

`run.sh` makes the prototype's worktree at `.harness-work/core-bytes` if it is
not there, and builds under `.harness-work/bytes-bench`. The codec reads the
distinct `.corepb` files `harness/wire.py` left under `/tmp/geng-wire/dump`, so
run the `wire` gate first, or give `WIRE_INPUTS=DIR`.

`depth/` is built by hand, once with this directory's `gren.json` and once with
`gren-lang/core` pointed at the worktree:

```bash
export PATH=$PWD/.devbox/nix/profile/default/bin:$PATH
export GENG_BIN=$PWD/vendor/gren-lang/compiler/geng
cd bench/bytes/depth && node ../../../vendor/gren-lang/compiler/app make Depth --optimize --output=app
node app 1800 && node app 2200
```
