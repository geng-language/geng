# Canonicalize in Geng against the Haskell's

`docs/m4-self-host.md` §SH40, P4 step 2 of the compiler in Geng. The Haskell
compiler, under `GENG_DUMP_INTERFACE=DIR`, writes each module's source
(`<package>/<Module>.source.geng`), the names it may import
(`.imports.pb`) and their interfaces (`<home>/<name>.iface.pb`), and under
`GENG_DUMP_CANONICAL=DIR` what canonicalize made of it, `<Module>.can.txt`
or `<Module>.can-errors.txt`. `internal/front` is the parser and
canonicalize ported to Geng, and the driver here runs them on the dumps.

| directory | what |
|---|---|
| `src/` | `FrontAll`: one module parsed, made the binary's source tree, canonicalized, numbered and written |
| `node/` | the driver on node, through `FileSystem` |

`./run.py` dumps the corpus (every accept and reject case, and the standard
packages they compile, in a `GENG_HOME` of its own), builds the driver, runs
it on every module the binary canonicalized, and holds each module's file to
the Haskell's: the same name and the same bytes. `--keep` reuses the dumps;
`--only accept/NAME …` dumps only those cases.

`FRONT_IN`, `FRONT_OUT` and `FRONT_LIST` name the directory of a case's
dumps, the directory to write to, and a file of lines `<package> TAB
<Module>`, for the driver run by hand.

`internal/front`'s `Geng.Front.Canonicalize.Prim` is generated, from the
Haskell's `Core.Prim` and `Canonicalize.Prim`, by `gen-prim.ghci`: run
`devbox run -- cabal repl gren:common -v0 < ../bench/front/gen-prim.ghci`
in `compiler/`, then `geng fmt` the module it writes.
