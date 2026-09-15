# What `Array` costs as Geng source

Measurements for `docs/m1b-arr-prim.md`, the survey of the `arr_` and `tr_`
primitives. Nothing here is `core`'s code.

| file | what it is | section |
|---|---|---|
| `prototype.patch` | `Array`, `Array.Builder` and a new internal `Array.Transient` in Geng over a kernel holding only the proposed primitives, as a diff against `core` at `80a0c04` | §AR2, §AR7 |
| `src/Bench.gren` | every traversal, constructor, deque operation, sort and instance row by row | §AR6, §AR7 |
| `edges/src/Edges.gren` | every index rule the public API has and the primitives do not — 321 lines the kernel and the prototype agree on | §AR3, §AR5.4 |
| `run.sh` | builds `Bench`, `harness/wire-codec` and the front-end bundle against `core` and against the prototype, and prints medians of `ROUNDS` runs | §AR7, §AR7.1 |

`run.sh` makes the prototype's worktree at `.harness-work/core-arr` if it is not
there, and builds under `.harness-work/arr-bench`. `PARTS="micro fmt"` runs only
those parts (`micro`, `wire`, `fmt`); the `wire` part reads the `.corepb` files
`harness/wire.py` leaves under `/tmp/geng-wire/dump`, so run the `wire` gate
first or give `WIRE_INPUTS=DIR`.

The `fmt` part is the interesting one: `geng fmt` is the array-heaviest program
in the tree, and `run.sh` builds the whole front-end bundle against each column
by rewriting the compiler's own `gren.json` with `core` pointed at it. Both
builds must print the same thing, and they do.

The edge probe is run by hand, once per column:

```bash
export PATH=$PWD/.devbox/nix/profile/default/bin:$PATH
export GENG_BIN=$PWD/vendor/gren-lang/compiler/geng
cp bench/arrays/edges/src/Edges.gren .harness-work/arr-bench/edges-kernel/src/
cd .harness-work/arr-bench/edges-kernel && node ../../../vendor/gren-lang/compiler/app make Edges --optimize --output=app && node app
```

`.harness-work/arr-bench/edges-kernel` and `-proto` are two projects whose only
difference is which `core` they point at; §AR9's step 2 turns the probe into
`accept/array-edges`.

The corpus is run against the prototype with a scratch copy of `harness/run.py`
whose `REPO`, `WORK` and `FORK_CORE` are replaced — 133 case-runs, all passing.
