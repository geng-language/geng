# Working rules for this repository

## Where the code is

This repository holds the design documents, the conformance corpus, the
benchmarks and the differential harness. **The compiler is not in it.** The fork
is a separate git checkout at `vendor/gren-lang/compiler`, on branch `geng`,
remote `gilramir`. Changes there are committed there; changes here are committed
here, and a piece of work usually touches both.

`scripts/vendor.sh` sets the checkouts up, `scripts/push.sh` backs them up,
and `scripts/pull.sh` brings another machine's checkouts, visiterm's too, up to
what was pushed (fast-forward only; a dirty or diverged checkout is reported).
`scripts/fetch.sh` fetches the same checkouts and only reports: behind,
ahead or diverged, with nothing moved.
`devbox run build` inside the fork checkout builds it, which the `geng-*`
harness targets need — and it reads vendored working trees, not one: the
fork's `geng.toml` takes `core`, `node`, `compiler-common`, `compiler-node`,
`gren-format-lib`, `gren-toml` and `gren-toml`'s two dependencies as `[sources]`
paths (`docs/m1a-fmt.md` §F9, §F10; `m1b-int.md` §I19.5; `m1b-manifest.md`
§MF8), so a checkout sitting on `main` silently builds the wrong thing.

**When a dependency will not build, set `GENG_DEP_ERRORS=1`.** A dependency
whose modules cannot be found (an import nothing provides, a header naming
another module) is reported with the module and its version; one whose module
does not compile is reported as `PROBLEM BUILDING DEPENDENCIES` and "one of its
modules does not compile", and only the variable prints the errors
(`m2-beam-toptier.md` §TT37).

## Committing

- **Commit straight to `main`.** No task branches unless asked.
- **Commit at good checkpoints** — a coherent, self-contained step, not at the
  end of a session and not after every edit. A checkpoint is a point where the
  corpus still passes and the documents still describe what the code does.
- When one change spans both repositories, commit both at the same checkpoint
  with messages that name the same work.
- **Pushes are the user's.** The sandbox has no ssh agent and `gh`'s PAT is 403
  on `gilramir/gren-compiler`, so `git push` does not work here. Commit, say
  what is unpushed, and leave it. `scripts/push.sh` is what the user runs to
  push all of it — this repo and every vendored fork with commits on `geng` —
  so name it rather than listing `git push` commands. `~/prj/gren-bug-reports`
  is not in it: the user pushes that one by hand, so say when it has
  unpushed commits.
  `scripts/push.sh --dry-run` does work here and is a way to check that a
  checkout with new work has a backup remote.
- The commit message says what changed and why, in the style of the log already
  there: a sentence, not a label. Section references (`§J8`, `D82`, `C4`) are
  how the log points at the documents.

## After a commit: email it

Email **gilbertr@gmail.com** with the commit message, using the Gmail tool. One
mail per checkpoint. Subject is the commit's subject line; the body is the
message, plus which repository it landed in and whether anything is still
unpushed.

## Upstream drift

**Before each close-out step, run `scripts/upstream-drift.sh`** over the
checkouts the step touches (`--path` narrows it to their files). It lists the
upstream commits past each fork's merge base that nobody has decided on yet,
and marks each file the fork has rewritten, since a fix to one of those is a
hand port. Decide on each commit (take it, carry it by hand, or not), and record
the decision in `scripts/upstream-seen.tsv`, so the next run lists only what is
new. It fetches over `https` and works from the sandbox.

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
rule). The plain `D<N>` numbers up to D1102 stay, and no machine adds more.

## The gate

`./harness/run.py` is the criterion: one corpus program, every target, compare
observable output. `./harness/core-golden.py` pins the Core the fork emits,
`./harness/fmt.py` says the formatter does not change one, `./harness/native.py`
runs the kernel's primitives against the JavaScript, and the spike's programs and
five more through the C backend, under clang, gcc
and UBSan (`m3-native.md` §NA21), `./harness/wire.py`
holds the Core wire format to C10's canonical profile with a second codec built
from the schema, `./harness/cache.py` builds every case twice and demands
the same bytes, `./harness/proto.py` holds `geng protobuf`'s reader and
generator to `corpus/proto/`, and `./harness/resolve.py` holds the resolver and
`geng.lock` to `corpus/resolve/` against a local git daemon, `./harness/refine.py`
holds the refinement checker's report of every goal, and the errors it
refuses with, to `corpus/refine/`,
`./harness/oracle.py` puts every question the checker asks its solver to Z3 and
demands the same answer (`m4-refine.md` §RF25, D803), `./harness/own.py` holds
the ownership checker's errors and facts to `corpus/own/`, each case built cold
and warm and the warm report held to the cold one byte for byte (`m4-own.md`
§OW27), and its semver cases' `diff`, `bump`, `validate` and `docs` (§OW33),
`./harness/quad.py` holds the quadratic shapes report to `corpus/quad/`
(`m4-quadratic.md` §QD12, D1070),,
`./harness/browser.py` runs `corpus/browser/` in Playwright's Chromium, Firefox
and WebKit (`browser.md` §BR8, D1098), and
`./harness/suites.py` builds the ported packages' own test suites, `core`'s among
them, and holds each to its count and to the bindings the specializer gives
up on in it (D356), and six of them to the same count on the BEAM (D459) and natively (D759), `./harness/beam.py` compiles the BEAM runtime and holds
it to §E18's rules, and holds the Geng linker to the compiler's own link on
129 of the 131 accept cases, `Geng.Core.Prim` to the compiler's own
primitive table, every emitted form's `-file` attribute to a real Geng row,
and the emitted Erlang to the `-spec`s derived from its Core types under
`dialyzer` (`m2-beam.md` §BM19, §BM21, §BM26), `./harness/embed.py` builds
every pure accept case as a `runtime = "host"` library and holds it to its
expected output from C and Go hosts, threads, `fork` and `GENG_GC_STRESS`
(`m3-embed.md` §EM19), `./harness/scaling.py` holds every sweep probe's
instructions, native bytes and the compiler's own bytes to how they grow over three sizes,
against a recorded list of the flags it must raise (`m3-scaling.md` §SG10, D726),
`run.py --optimize` is the `optimize` gate, the accept cases compiled with
`--optimize` on `geng-hs`, `geng-beam` and `geng-c` (D659, `m3-closeout.md`
§CL11), and `./harness/fmt-fuzz.py` runs the formatter's fuzzers
over Geng's syntax with the `gren-format` CLI built by the fork (§F18). `./harness/gates.py`
runs all of them at once, each into
`.harness-work/gates/<gate>.log`, all nineteen (the eighteen a non-syntax change
needs, and `fmt-fuzz`, 35 minutes on top), `suites` alone first because
some suites measure wall-clock time and the others together after it, instead
of run one after another
(`harness/README.md`, "Running the gates together"). A change that moves any of them without an explanation in the
same commit is not finished.
