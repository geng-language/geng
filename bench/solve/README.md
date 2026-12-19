# The type solver in Geng against the Haskell's

`docs/m4-self-host.md` §SH12, P1 of the compiler in Geng (Dgmk101). The
Haskell compiler, under `GENG_DUMP_SOLVE=DIR`, writes each module's
constraint before it is solved, as `schema/geng/solve/v1.proto`'s `Dump`, and
what its solver made of it as text. `internal/solve` is that solver ported to
Geng, and the drivers here run it on the dumps.

| directory | what |
|---|---|
| `src/` | `SolveAll`, shared by both drivers: decode, solve, render, each timed |
| `node/` | the driver on node, through `FileSystem` |
| `native/` | the driver as a native application, over `os` |

`./run.py` dumps the corpus (every accept and reject case, and the standard
packages they compile, in a `GENG_HOME` of its own), builds both drivers,
solves every directory of dumps with each, and holds each module's text to the
Haskell's byte for byte. Then it times the drivers on `core`'s dumps, beside
the Haskell's own time for the same modules. `--keep` reuses the dumps.

`SOLVE_IN` and `SOLVE_OUT` name the directory of `.solve.pb` files and the
directory the `.solved.txt` files go to, for a driver run by hand. The node
driver needs a large stack for `accept/append-chain-4000`, as `run.py` gives
it. `SOLVE_BRIEF` set writes the brief text that `GENG_DUMP_SOLVE_BRIEF` makes
the Haskell write, which names a filled alias without its body and an aliased
Core record by its alias: puritty's `Main` in full is gigabytes.
