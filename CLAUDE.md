# Working rules for this repository

## Where the code is

This repository holds the compiler, the standard library, the design
documents, the conformance corpus, the benchmarks and the differential
harness. Since the fold (`releasing.md` §RL21, Dnene96) the seven `gren-lang`
forks, `format-lib`, the coverage tool and the `gren-format` CLI are
directories here, with their history:

- `compiler/`: the compiler: the command line, natively and for node, over
  the packages in `internal/`;
- `std/<name>`: the standard packages, `core` among them;
- `internal/<name>`: the front end (`front`, `solve`), the passes, the
  backends, `core-wire`, `own`, `refine`, `sat` and `simulation`;
- `tools/coverage`, and `tools/format`, the standalone formatter CLI
  (§RL21.10).

`vendor/` holds only checkouts that are not folded, named in
`scripts/vendor-pins.tsv`: the separate packages, each a repository of its
own read on `main` (`vendor/geng-language/explore`,
`vendor/gilramir/geng-diff` and `geng-i18next`, releasing.md §RL21.8), and
reference sources. No gate builds from those packages' checkouts: `suites` fetches
each at the commit `harness/pinned.tsv` names (m1b-test.md §TS12). `scripts/vendor.sh` sets them up,
`scripts/push.sh` backs them up, and `scripts/pull.sh` brings another
machine's checkouts, puritty's, the Story Point Saloon's, Oh No! Type!'s, the site's
(`~/prj/geng-language.github.io`) and the standard library documentation's
(`~/prj/packages.geng-lang.org`) too, up to what was pushed (fast-forward
only; a dirty or diverged checkout is reported). `scripts/fetch.sh` fetches
the same checkouts and only reports: behind, ahead or diverged, with nothing
moved.

`devbox run build` inside `compiler/` builds the compiler, which the
`geng-*` harness targets need. On the `compiler` branch `compiler/app` is a
native program (`docs/m4-self-host.md` §SH89): run it as one, not with node.
`build_front_end.sh` builds it with the `app` that is there, or, when there
is none or with `--stage0`, from stage 0, the released Geng that
`compiler/stage0.env` pins, installed at `/opt/geng-<version>` or
`$GENG_STAGE0` by `scripts/stage0.sh` (§SH11). `compiler/app-node` is the
same command line for node, built beside it so that what a node host gives
stays checked (Dnene232). The compiler in Haskell, Gren's fork, is gone since §SH94; the tag
`haskell-last` is the last commit with it. The front end finds `std/` beside the
directory it runs from, as an install's does.

Documents and benchmark records written before the fold name the old paths:
`vendor/gren-lang/compiler` is `compiler/`, `vendor/gren-lang/<name>` and
`packages/<standard name>` are `std/<name>`, `vendor/gilramir/gren-format-lib`
is `std/format`, `vendor/gilramir/gren-coverage-node` is `tools/coverage`, and
`packages/<internal name>` is `internal/<name>`. Since step 5, `packages/explore` is
`vendor/geng-language/explore`, and `vendor/gilramir/gren-argparse`,
`gren-diff` and `gren-i18next` are `vendor/geng-language/argparse`,
`vendor/gilramir/geng-diff` and `geng-i18next`. Since §RL21.10,
`vendor/gilramir/gren-format` is `tools/format`. Since §RL22.21,
`vendor/geng-language/argparse` is `std/argparse`, with its runners
`std/argparse-node`, `std/argparse-os` and, since §RL22.24, `std/argparse-beam`.
Since §RL22.27, the standard package `compiler-common` (`std/compiler-common`)
is `compiler` (`std/compiler`); `gren-lang/compiler-common` and its issue
numbers are still upstream's.
Since `m4-terminal.md` §TU38 (Dgmk128), `vendor/geng-language/terminal`'s
packages are standard: `ansi/` is `std/ansi`, `screen/` is
`std/termui-screen`, `ui/` is `std/termui`, `ui-node/`, `ui-os/` and
`ui-beam/` are `std/termui-node`, `std/termui-os` and `std/termui-beam`, and
its `tests/` and `examples/` are under `std/termui`.

**A dependency that will not build says why.** One whose modules cannot be
found (an import nothing provides, a header naming another module) is reported
with the module and its version; one whose module does not parse or typecheck
is reported with its errors, then `PROBLEM BUILDING DEPENDENCIES` naming it
(`environment-variables.md` §EV10, Dnene178; `GENG_DEP_ERRORS` is gone).

## Committing

- **Commit straight to `main`.** No task branches unless asked.
- **Commit at good checkpoints** — a coherent, self-contained step, not at the
  end of a session and not after every edit. A checkpoint is a point where the
  commit tier passes (`./harness/gates.py --changed`, below) and the documents
  still describe what the code does.
- When one change spans this repository and a sibling (puritty, the saloon,
  the site), commit both at the same checkpoint with messages that name the
  same work.
- **Pushes are the user's.** Commit, say what is unpushed, and leave it.
  `scripts/push.sh` is what the user runs to push all of it — this repo, the
  vendored libraries with commits on `geng`, and the siblings — so name it rather than listing `git push` commands. `~/prj/gren-bug-reports`
  is not in it: the user pushes that one by hand, so say when it has
  unpushed commits.
  `scripts/push.sh --dry-run` does work here and is a way to check that a
  checkout with new work has a backup remote.
- **A hook refuses an unformatted Geng source** where a clone has turned it on
  (`git config core.hooksPath .githooks`; so far only gmktec7's, `m1a-fmt.md`
  §F25). It changes nothing: run the `geng fmt` it names and stage again.
- The commit message says what changed and why, in the style of the log already
  there: a sentence, not a label. Section references (`§J8`, `D82`, `C4`) are
  how the log points at the documents.
- **Its first line is short, under 100 characters**, as git's norm has it, and
  is itself a short sentence of what changed. A blank line follows, then the
  full sentence with its section references. The log before 2026-12-26 put
  the whole sentence on the first line; new commits do not.

## After a commit: email it

Email **gilbertr@gmail.com** with the commit message, using the Gmail tool. One
mail per checkpoint. Subject is the commit's short first line; the body is the
message, plus which repository it landed in and whether anything is still
unpushed.

## Upstream drift

Geng no longer follows upstream Gren (Dnene98): `scripts/upstream-drift.sh`
and `scripts/upstream-seen.tsv` were retired with the fold (§RL21). If an
upstream change matters later, read its diff and check the code by hand.

## Upstream bugs

When a defect in stock Gren turns up:

1. **Check the issue tracker first.** `gh issue list`/`gh search issues` against
   `gren-lang/compiler` or `gren-lang/core`, searching for the symptom rather
   than the wording — the U+FFFF bug was already open as `compiler#384` and was
   only caught because someone looked.
2. If it is already known, do not write a new report. Note the existing issue
   number where the behaviour is recorded (`corpus/**/divergence.txt`, or a
   report file kept for explanation, as `compiler-u-ffff-becomes-a-surrogate-pair.md` is).
3. If it is new, **write it up as a markdown file in `docs/upstream/`** — the
   format is the files already there: title, `Repository`, `Found against`,
   `Summary`, `Reproduction`, and what the fix is if it is short. Add a row to
   `docs/upstream/README.md`.
4. **Do not file it.** The user reviews the report and posts it. Leave the
   `Filed` column saying it is not yet filed, and say in the session that a
   report is waiting for review.

## Documents

The documents are the deliverable as much as the code. A change to the pipeline
lands with the section that describes it — `docs/m1a-js-on-core.md` for the
JS-on-Core work, `docs/core.md` for the IR, `docs/open-items.md` for the
register — and decisions are numbered (`D82`) and referenced by number
afterwards. Write down what was measured, not what is hoped.

Decision numbers are per machine (Dgmk1, `docs/releasing.md` RL0), since two
machines write decisions and their plain numbers collided. On the machine whose
`hostname` is `gmktec7`, a new decision is `Dgmk<N>`, the next after the
highest `Dgmk` in `docs/`; on `nene`, it is `Dnene<N>`, the next after the
highest `Dnene` (Dnene1 to Dnene3 were D1092 to D1094 there before the
rule); on `Beelink1`, it is `Dbee<N>` (Dbee1), and that machine's lemma
work is committed to the branch `proofs`, not `main`. The plain `D<N>` numbers up to D1102 stay, and no machine adds more.

## The gate

`./harness/run.py` is the criterion: one corpus program, every target, compare
observable output. Twenty-nine gates, and three more before a release, each with its section in
`harness/README.md` (which says what it holds and why):

| gate | holds |
|---|---|
| `run` | every corpus case on every target |
| `optimize` | the accept cases with `--optimize` on geng-hs, geng-beam, geng-c |
| `core-golden` | the Core the compiler emits |
| `fmt` | the formatter changes no case |
| `native` | the kernel's primitives and the C backend, under clang, gcc, UBSan; the native host's modules against node's |
| `wire` | the Core wire format, against a second codec from the schema |
| `cache` | every case built twice gives the same bytes |
| `proto`, `resolve` | `geng generate protobuf`; the resolver and `geng.lock` |
| `refine`, `oracle` | the refinement checker's reports; its solver against Z3 |
| `own` | the ownership checker, cold and warm, and its semver commands |
| `quad` | the quadratic shapes report |
| `browser` | `corpus/browser/` in Chromium, Firefox and WebKit |
| `docs` | `geng generate docs` on every standard package, `corpus/docs/`, `geng generate ast` on `corpus/ast/` and every standard module, `geng doc` on `corpus/doc/` and every standard module, `geng package preview` on `rough`, and `geng help`'s pages, examples and `--llm` budget |
| `suites` | the ported packages' own suites and puritty's `vt`, on node and where they run on the BEAM and natively, their counts and give-ups (D356); the Story Point Saloon and Oh No! Type! compiled; the separate packages and both at `harness/pinned.tsv`'s commits |
| `beam` | the BEAM runtime, linker, prims, `-file` rows and `dialyzer` |
| `embed` | every pure case as a host library, from C and Go |
| `scaling` | how instructions and bytes grow over three sizes (D726) |
| `simulation` | `harness/simulation/check.sh`: seeds, faults, `geng simulate`'s search and replay, `geng make` itself with `erlc`, `escript` and `clang` recorded |
| `stage0` | the compiler built cold from the pinned release, stage 0, natively and for node, and stage 3 is stage 2 byte for byte |
| `reports` | what `geng` prints when the builder refuses a project, in color and as JSON too; `geng package diff`, `bump` and `validate`; the wording of every error the front has; the passes' reports |
| `js` | a few programs' JavaScript and source maps as recorded, every shape, dev and `--optimize` |
| `outputs` | every accept case's source map and every reject case's `--report=json`, parsed strictly and held to the source |
| `rehearse` | `resolve`, `docs`, `simulation` and `cache` at two versions no release has had, and the version written only where `set-version.py` writes it |
| `self` | the compiler's own proofs and overflow reports held to lists, and its memory and time on large programs and on itself |
| `self-faults` | the compiler built under UBSan and with its collector stressed, answering as the plain one does |
| `fuzz` | random programs, new each day: damaged sources, edits built from a cache and without, proofs tried at the edges of `Int` and of every other integer type, every promise in `core`'s signatures called on each backend, `core`'s proved functions broken and run where they still prove, recursions that promise what is not so, whole programs built eight ways that must print the same, and programs renamed and reordered that must answer the same |
| `fmt-fuzz` | the formatter's fuzzers, 35 minutes: only when Geng's syntax changed |
| `gen` | release set: 200 generated programs on geng-hs, geng-beam, geng-c with Core.Lint |
| `semver-oracle` | release set: `geng package diff` held to a consumer of every exposed thing |
| `suites-optimize` | release set: every suite a `make` builds, `vt`'s too, with `--optimize`, held to the same counts |

`./harness/gates.py` runs them all but the release set (the ones that fail
under load, `suites`, `scaling`, `simulation` and Wine's
`os-terminal-windows`, each alone; `--release` adds `gen`, `semver-oracle` and
`suites-optimize`, which run before a release, Dgmk139 and Dgmk142), each into `.harness-work/gates/<gate>.log`; `--remote
gmktec7` runs them there. A change that moves any of them without an
explanation in the same commit is not finished.

**Three tiers** (`harness/README.md`, Dgmk143), since the whole set is about
37 core-hours, two to three hours here:

- **Before a commit: `./harness/gates.py --changed`.** It reads the
  uncommitted change's paths against `harness/tiers.py` and runs only what they
  can move: one backend's code runs that backend's family; code every backend
  reads runs every backend's main target, with and without `--optimize`, and
  `core-golden`; a corpus case runs only itself; a document runs nothing. It
  prints each job and why. That is the gate for a commit; do not run the whole
  set for one. Add `--plan` to see the jobs without running them.
- **The nightly run, on beelink1**, every gate but the release set, on each
  new `main` of gmktec7 and nene, pushed or not, mailed to Gilbert.
  `~/prj/geng-nightly/status.sh` (the repository `geng-nightly`, which runs it)
  shows what it is doing and its last runs: **read it at the start of
  a session**, and a red run is the first work, before anything new.
- **Before a release: `./harness/gates.py --release`**, on a commit the nightly
  run found green (`last-green` on beelink1).
