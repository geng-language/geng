# The builder in Geng against the Haskell's

`docs/m4-self-host.md` §SH49 to §SH52, P4 step 4 of the compiler in Geng:
what the binary keeps between builds, made in Geng and held to the binary's
(Dnene209). Step 4.2 is here, the fingerprints that name the dependencies'
caches and say whether the project's own record still applies; and step
4.3, the project built module by module by `Geng.Front.Build`, held to the
Core and interfaces the binary wrote and to what it recompiled.

| file | what |
|---|---|
| `capture.sh` | the binary with the command the command line writes it kept, as `GENG_BIN` |
| `src/` | `Prints`: one captured command's dependencies, each one's fingerprint (`Geng.Front.Fingerprint`) and the set's, timed, and written; `Builds`: one captured build made by `Geng.Front.Build`; `Refusals`: what the command prints; `Diffs`: two `docs.json` compared |
| `node/` | the driver on node, through `FileSystem` |
| `native/` | the driver natively, through `os`, under clang (`--native`) |

The command line writes the binary the whole build as one JSON line, every
dependency's outline and sources among it, then `go`. `capture.sh` runs the
binary with that input copied to `$GENG_CAPTURE/command-<pid>.json`; the
binary is the wrapper's own process, so the command line waits on it alone.

`./run.py` builds every accept case in a `GENG_HOME` made empty for the run
and shared by the cases, and every standard package as `harness/docs.py`
builds it, each in a `GENG_HOME` of its own, all through `capture.sh`,
keeping each project's `d.dat` beside its commands. `--puritty CHECKOUT`
builds puritty from the checkout's last commit, and `--compiler` the tree's
`compiler/`, each in a `GENG_HOME` of its own. Then the driver reads every
command and writes `<command>.prints.txt`: a line per dependency, `<name>
<version> <toName>`, then `project <toName> <digest>`, the set's, then
`hash <ms> <bytes>`.

The run holds each dependency's name to a file of the binary's,
`<GENG_HOME>/<key>/artifacts/<package>/<version>/<name>.dat`, and the set's
fingerprint to the project's `d.dat`, which begins with it: the count as
eight bytes big-endian, the digest's length, and the 32 bytes of the
digest. It prints how many agree, the first `--show` (default 20) that do
not, and each driver's milliseconds and the bytes it hashed. `--keep` reuses
the captures; `--only accept/NAME …` builds only those cases.

**The builds.** The binary dumps every interface it reads or writes
(`GENG_DUMP_INTERFACE`, §SH48), and the run keeps the project's `.grenc`
files beside the capture, below `binary/`. Each accept case the node target
builds in a workspace of its own is then built four times more by the
binary, as `harness/cache.py`'s checks 1, 5 and 6 do: warm, with a comment
added to its root module, with that module's `.grenc` deleted, and with
every file of its cache overwritten. Each step's command and the modules the
binary lowered (`GENG_DUMP_IR`) are kept in `steps.json`. The cache gate's
two scenarios, the entrypoint a build sat out (check 7) and the build that
died before its record was written, are captured the same way below
`scenario/`.

The driver, with `BUILD_MODE=build`, builds each capture's steps in order
from an empty cache of its own, `geng-cache/`, reading the dependencies'
interfaces from the dump, doing to its cache what the binary's step did to
the binary's (`delete-core`, `truncate-core`, `scribble`, `save-record` and
`restore-record`), and writing each module it compiled, its interface with
the instances it sees and its Core, and `build.txt`, what became of each
module. The run holds the first build's Core to the binary's `.grenc` and
its interfaces to the binary's dump, byte for byte, and each later step's
compiled modules to the ones the binary lowered.

**The dependencies** (§SH51). The binary also dumps the Core of each
dependency module it compiles, `dump/<package>/<Module>.core.pb`. The
driver builds the command's dependencies with `Geng.Front.Dependencies`
into `<GENG_HOME>-geng/artifacts`, beside the binary's home and shared as
it is, and builds the project against the interfaces it read there; it
writes `deps.txt`, each dependency's directory and whether it was
compiled, and below `deps/` the interfaces of the dependencies' modules
the dump has. The run holds each dumped Core to the one in the driver's
cache and each dumped interface of a dependency to the driver's.

**The times** (§SH52). `./times.py [--native] [--runs N] [--only compiler
puritty]`, after a run with `--puritty` and `--compiler`, times a cold, a
warm and a refused build (a type error added to `Main`, §SH67) of each by
the binary, given its captured command on its input
in the project's directory, and by the drivers, which it builds again; the
median of `--runs` (default 3) wall times, and the drivers' own counts of
their dependencies and project. A driver line with the action `time`
writes only `build.txt`, and with `time-report` what the command prints too,
which must be the binary's.

**What is printed** (§SH58, §SH63, Dnene215). Each reject case, and each
project of `refusals.py`, is run once by the command line, which captures
the command and the variables the binary reads. The command is then given
to the binary alone four times:

- plain, as to a pipe, from an empty project cache;
- colored, with `FORCE_COLOR=1`, as to a terminal, from an empty one;
- with `report-json`, as `--report=json` asks, from an empty one;
- plain again, over what that left (`warm`).

What it wrote is kept, standard error as `binary.<mode>.txt` and standard
output as `binary.<mode>.out.txt`; what the command line printed is
`cli.txt`. The output is a file, since a build of `/dev/null` stops before
what is made is checked.

The driver builds the captured command with the action `report`
(`src/Refusals.geng`), cold into `geng/` and warm into `geng-warm/`. It
writes `stdout.txt`, the lines of the build's progress, and for a build
that is refused `report.plain.txt`, `report.ansi.txt` and
`report.json.txt`. The run holds each to the binary's, byte for byte. A
build the binary does not refuse has to have no report.

`refusals.py` has what no case of the corpus can be: packages, several
roots, other outputs, `docs`, and dependencies reached by a version, for
which the captured command is edited.

The driver runs as `--jobs` processes, the captures that share a
`GENG_HOME` in one of them, so its milliseconds are of a busy machine;
`times.py` is what times a build.

**The documentation** (§SH70). `run.py` captures `corpus/docs/`'s fixtures
with the other refusals (`refusals.py`), and keeps each `docs.json` the
command line wrote, `binary.docs.json`, and the ownership facts it gave the
binary, `facts.tsv`. The driver writes the project's `docs.json` and, read
and written again, `docs.again.json`; the dependencies' are in its cache.

`./diffs.py [--native] [--pairs N] [--seed N] [--jobs N]`, after a run,
compares pairs of `docs.json` with `Geng.Front.Semver` and with the binary
(`GENG_DIFF_DOCS`): the captured ones and copies changed at random. 20,000
pairs on node and natively take about half a minute.

**The package commands** (§SH71). `./packages.py [--native] [--jobs N]
[--keep]`, which needs no run before it, captures the semver cases'
`diff`, `bump` and `validate` and `geng doc`'s command, makes others from
them, and holds what `Geng.Front.Package` answers (`src/Packages.geng`) to
what the binary prints and leaves, byte for byte. About a minute and a half
on node.
