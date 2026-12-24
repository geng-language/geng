# The front in Geng against the Haskell's

`docs/m4-self-host.md` §SH40, P4 step 2 of the compiler in Geng. The Haskell
compiler, under `GENG_DUMP_INTERFACE=DIR`, writes each module's source
(`<package>/<Module>.source.geng`), the names it may import
(`.imports.pb`) and their interfaces (`<home>/<name>.iface.pb`), and under
`GENG_DUMP_CANONICAL=DIR` what canonicalize made of it, `<Module>.can.txt`
or `<Module>.can-errors.txt`. `internal/front` is the parser and
canonicalize ported to Geng, and the driver here runs them on the dumps.

| directory | what |
|---|---|
| `src/` | `FrontAll`: one module parsed, made the binary's source tree, canonicalized, numbered, constrained, solved, resolved, checked and lowered, each phase timed, and written |
| `node/` | the driver on node, through `FileSystem` |
| `native/` | the driver natively, through `os`, under clang (`--native`, `--times`) |

For each module canonicalize accepts, the driver also makes its constraint
(`Geng.Front.Constrain`) and writes it as the binary's `GENG_DUMP_SOLVE`
does, `.solve.pb`, and what `Geng.Solve` makes of it, given it directly, as
`.solved.txt` (§SH41); both are held to the binary's.

After the solve it resolves the instances, runs the checks and lowers the
module to Core (§SH45). The binary writes the same under `GENG_DUMP_SOLVE`,
and each is held to it: the elaboration as `.elab.txt`; the first check
to refuse, by phase, as `.refused.txt`; the Core, encoded, as `.core.pb`;
and the platform the module was compiled for, as `.platform.txt`, which
the driver reads. An elaboration longer than 256 MiB is not written
(puritty's `Main`'s is 1 GB); its Core is compared instead. A line of
`FRONT_LIST` ending in `TAB -elab` asks for that.

A module that compiles also gets its own interface (`Interface.fromModule`,
written by `toV1`) as `.iface.pb`, held byte for byte to the one the binary
writes under `GENG_DUMP_INTERFACE` after compiling it (§SH48), the
instances it can see included.

`./run.py` dumps the corpus (every accept and reject case, and the standard
packages they compile, in a `GENG_HOME` of its own) and every standard
package, each built as `harness/docs.py` builds it; builds the driver; runs
it on every module the binary canonicalized; and holds each module's file to
the Haskell's: the same name and the same bytes. `--keep` reuses the dumps;
`--only accept/NAME …` dumps only those cases. `--puritty CHECKOUT` dumps
puritty's `Main` too, from the checkout's last commit: its canonical text is
664 MB, and the driver takes 18.5 GB and 3 min 10 s on it with its
constraint made and encoded (§SH41).

`--times` (§SH42) times the front: the binary builds everything again
with only `GENG_DUMP_FRONT_TIMES` set (each module's parse, canonicalize,
and constraint made and solved, run again from its input and forced), one
build at a time; both drivers run, one directory at a time, each writing
its phases' milliseconds as `<Module>.times.txt`; and the run prints each
group's phases side by side. Each driver also writes how long it took to
decode and convert the interfaces a module imports, and their bytes, as
`<Module>.interfaces.txt`, which the run prints after the phases (§SH46).

The canonical text is written in pieces (`Geng.Front.Show`'s `Text`), each
at most 16M characters, since a module's can be longer than one of node's
strings.

`FRONT_IN`, `FRONT_OUT` and `FRONT_LIST` name the directory of a case's
dumps, the directory to write to, and a file of lines `<package> TAB
<Module>` (with `TAB -elab` to skip the elaboration's text), for the driver
run by hand.

`internal/front`'s `Geng.Front.Canonicalize.Prim` is generated, from the
Haskell's `Core.Prim` and `Canonicalize.Prim`, by `gen-prim.ghci`: run
`devbox run -- cabal repl gren:common -v0 < ../bench/front/gen-prim.ghci`
in `compiler/`, then `geng fmt` the module it writes.
