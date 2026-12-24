# The builder in Geng against the Haskell's

`docs/m4-self-host.md` §SH49, P4 step 4 of the compiler in Geng: what the
binary keeps between builds, made in Geng and held to the binary's (Dnene209).
Step 4.2 is here: the fingerprints that name the dependencies' caches and
say whether the project's own record still applies.

| file | what |
|---|---|
| `capture.sh` | the binary with the command the command line writes it kept, as `GENG_BIN` |
| `src/` | `Prints`: one captured command's dependencies, each one's fingerprint (`Geng.Front.Fingerprint`) and the set's, timed, and written |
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
