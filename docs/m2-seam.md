# M2 · The driver seam

Status: **survey, written 2026-09-19, before any code.** This is `warts.md`
X20, which `m2-beam.md` §BM12 put first among M2's steps. It was read
against the fork at `b0124d75` and `main` at `c3189a7`. Nothing was built or
run for it: the facts are file and line citations, checked by hand, and the
proposals in §DS5 are kept apart from them. As with the other surveys, these
sections stay as written when the work lands below them.

*Checked against the tree on 2026-09-22, at `e386e51`. §DS5's six commits are
built (§DS6.9) and the seam has carried a second backend since; what a re-check
moves is a fact about the pipeline that M2's later work changed, chiefly the
REPL, which D410 deleted, and the stage switches, which a shipping `geng make`
now sets for itself. **§DS7 is where the seam stands.***

Governing decisions: **D1** (the BEAM backend is Geng reading serialized
Core), **C11** (`core.md`: the passes become a Geng program between the wire
and every backend), **D320** (the target gate runs before any backend),
**D343** (`m1a-wire.md` §B25: post-pass Core round-trips), **D375** (`m2-beam.md`
§BM14: the BEAM scheduler), **D336** (the wire's version).

`C/` below is `vendor/gren-lang/compiler/`.

---

## DS1 · The pipeline as it stands

`node app make …` runs the Geng frontend (`C/src/Main.geng`). The frontend
finds the Haskell backend through `GENG_BIN` (:87–126) and hands it one JSON
command, which `C/terminal/Main.hs` decodes and passes to `Make.run`.

**`C/terminal/Make.hs`.** `runHelp` (:71–145) branches on platform, output
kind and the number of mains. All seven branches bind
`CoreJS.GeneratedResult source sourceMap` from `generate`. The wrappers are
the JS ones, written out: `Html.sandwich` and `Node.sandwich`, plus
`prepareOutput` for the source map (:260). `data Output = Exe | JS | Html |
DevNull | DevStdOut` (:52–58) is JavaScript's list of outputs.
`generate` (:309–314) has the type `Task CoreJS.GeneratedResult`.

**`C/builder/src/Generate.hs`.** `dev` (:58–67) and `prod` (:71–81) run
`checkTarget`, `kernelChunks`, `dumpCore`, `spikeC` (in `dev` only),
`linkCore` and `externFiles`, **and then call `CoreJS.generate`
unconditionally**. `prod` also builds `Mode.Prod (CoreJS.shortenFieldNames
…)`, so the driver holds JavaScript's field-shortening.

**Target selection is validation, not dispatch.** `checkReached` (:98–106)
refuses a module that does not serve the target. Past that point the only
test of the target is `if target == Target.Js then return () else
Task.throw (Exit.GenerateNoBackend target)`.

**The extern language is a literal** at four sites. X20 recorded three, and
their line numbers have moved:

| site | what |
|---|---|
| `Generate.hs:264` | `linkCore`: `chooseExterns Core.ExternJs` |
| `:358` | `dumpCore` |
| `:474` | `linkReplCore` *(deleted with the REPL, D410)* |
| `:562` | `externFiles`: `ExternImpl Core.ExternJs` |

`:400` is the C spike's `Core.ExternC`. There is a map from language to
targets (`Core/Target.hs:70–75`, `served`) but none the other way, from a
backend's target to its extern language, although `Core.ExternErlang` exists
(`Core/AST.hs:284–287`).

**The link is JavaScript's.** `backendFor` (:233–238) builds
`Program.Backend` from JS kernel chunks. So `Program.link`, which every
backend would call, is set up for one backend.

**Core is built three times in a dev build with dumps set.** `linkCore`,
`dumpCore` (:350–375) and `spikeC` (:394–419) each call `programCore`, which is
the own and dependency Core union put through `throughWire` (:125–146). The
last two exist for the harness, but each pays a wire round trip.

**The REPL** (`C/terminal/Repl.hs:412`) calls `Generate.repl` (:448–454),
which calls `CoreJS.generateForRepl`. `linkReplCore` (:462–475) hardcodes
`checkReached Target.Js` and `ExternJs`, and the result is piped to `node`.
Nothing else imports `Generate`.

*Gone, 2026-09-21: **D410 deleted `geng repl`** (`m2-interop.md` §EI19), and
with it `Repl.hs`, `Generate.repl`, `linkReplCore` and
`CoreJS.generateForRepl`. So the assembly that had no stages and the one
caller of `Generate` that was not a build are both gone, which is why three of
this document's later paragraphs about the REPL are marked below rather than
still true.*

**The harness's targets are environment switches on one binary.** In
`harness/run.py`:

| target | line | switch |
|---|---|---|
| `GengHaskell` | :497 | none; its `compile_cmd` is `node app make Root --output=app`, at :440 |
| `GengNoPasses` | :663 | `GENG_CORE_PASSES=none` |
| `GengSpecialize` | :688 | `GENG_CORE_PASSES=specialize`, `GENG_SPECIALIZE_STRICT=1` |
| `GengWire` | :742 | `GENG_WIRE=1` |
| `GengBodies` | :769 | `GENG_EXTERN_BODIES=1` |

Each switch is an `unsafePerformIO` global in `C/compiler/src/Core/Dump.hs`
(:89–259). `compile_cmd` returns one argument list (:395), and
`Workspace.sh` runs one command.

## DS2 · What already exists for a seam at the wire

- **The Haskell codec** works per module: `Core.Wire.encode` and `decode`
  (`Core/Wire.hs:80`, `:107`), `schemaVersion = 6`.
- **The schema**, `schema/geng/core/v6.proto`, has `Module`, `Main`, `Extern`
  and `ExternImpl`. **There is no message for a whole program**: nothing
  carries the roots, the target, the mode or the runtime. *(§DS6.4 built one,
  and the schema is `v7.proto` now; this section stays as surveyed.)*
- **Post-pass Core round-trips** (D343). `passed` (:156–166) runs `Pass.run`,
  and when `GENG_WIRE=1` it round-trips the result. `GENG_DUMP_PASSED` writes
  the post-pass Core, `core-golden.py` pins it under `passed/` and `wire.py`
  checks it. Post-pass dependency Core depends on the program (`core.Array`
  comes in 19 versions, §B25), so no cache entry holds it.
- **`Pass.run`** is `Map Canonical Core.Module -> Map Canonical Core.Module`
  (`Core/Pass.hs:53–59`). It is pure and whole-program: a specialized copy is
  written into the declaring module, so dependency modules change too. What
  it runs is set by `GENG_CORE_PASSES`.
- **The Geng side reads and cannot write.** `packages/core-wire` has
  `Geng.Core.V6` *(regenerated as `Geng.Core.V7` at D378, §DS6.4)*, 3,683
  generated lines with `encode*` functions for the
  messages, and `Geng.Core.Wire.read`, 1,182 lines, which exposes `read` only.
  It returns the generated messages with every index still an index. There is
  no Geng model of Core, and no writer that rebuilds the wire's tables
  (D92–D94). The only Geng program that reads Core today is
  `harness/wire-codec/Main.geng`, which `wire.py` builds (:1381).

## DS3 · What the seam is

D1 and C11 fixed its shape, and X20 restated it: **Haskell frontend, wire,
pass program, wire, backend.** Every stage after the frontend reads and
writes Core files, so the pass program and the BEAM backend can be Geng
without the Haskell binary knowing.

A backend's input, from what `Generate` hands `CoreJS.generate` today:

- post-pass Core, **before** `chooseExterns` and `link`, since both depend on
  the backend: the extern language, and the JS kernel map;
- the root modules and their mains (`coreRoots`, :330);
- the target, the mode and the runtime, and the output the build asked for;
- the extern implementation files for its language;
- for JavaScript only, the kernel chunks and the field table `--optimize`
  fills in.

Its output is a list of files, plus a source map where the backend has one.
Make.hs's wrappers move behind the JavaScript backend, which is where they
belong.

What stays in the driver: `checkForDebugUses` (:590, D346), the target gate,
and the `GENG_SPECIALIZE_*` checks (:271–298).

## DS4 · What is not part of the seam: `Platform`

`m2-beam.md` §BM15 registered `Platform.target` and `runtime` as constants
folded per build. That needs the fold to run before D320's gate, and the gate
runs first today, on raw Core (`checkTarget`, :93–97). It also walks every
binding of every module it reaches, whether `main` reaches it or not
(`Target.reached`, `Core/Target.hs:115–137`). So a dead branch naming an
`erlang`-only module would refuse a JavaScript build. A package that used
`Platform` would also need a new answer for the package-level checks
(`Build.checkDeclaredTarget`, `Build.hs:149–159`, and `Details.targetDrift`,
`Details.hs:613`): they run with no build target in hand, so they cannot fold.

**Gilbert decided, 2026-09-19, that `Platform` waits until the BEAM backend
works.** Then two real platforms exist to test ideas against, and before that
any design is speculation. So the seam does **not** add a fold stage, and the
gate stays where it is. Once the driver has stages, adding one later is a
change to one function.

*The condition is met, 2026-09-22: the BEAM backend works, runs the corpus and
has a platform package of its own (`m2-interop.md` §EI15). `Platform` is still
not built, and it is now ripe rather than waiting — the register carries it,
and the ordering problem this section states is unchanged, since the gate still
runs on raw Core before any fold could.*

## DS5 · The work, as small commits

These are proposals. Each is meant to leave every gate green.

1. **Target to extern language.** `Target.language :: Target ->
   ExternLanguage` (`js` for `js` and `wasm`, `erlang` for `beam`, `c` for
   `native`), threaded through `linkCore`, `dumpCore`, `externFiles` and
   `linkReplCore` in place of the four literals. Nothing changes behaviour.
2. **A backend record and a table.** `data Backend` holds the extern
   language, the link's backend and an `emit` from §DS3's input to files. The
   table replaces `checkReached`'s `if target == Target.Js`. The JavaScript
   entry absorbs `GeneratedResult` and Make.hs's wrappers. The existing
   `backendFor` is renamed, since the name is wanted. *Risk:* the source-map
   and `leadingLines` plumbing, and Make.hs's per-branch errors.
3. **Stages in `Generate`.** Front-end Core (once), the gate, the passes,
   the backend, with `dumpCore` and `spikeC` reading what `linkCore` already
   built instead of building their own. *Risk:* the gate's error text must not
   move. It names modules by `ownCore`'s raw keys, and the reject cases pin
   that text.
4. **A program on the wire.** A small `Program` message beside `Module`
   (roots, target, mode, runtime), and two switches: one that stops the build
   after a stage and writes its Core, and one that starts a build from files.
   *Decision needed:* whether the message is part of v6 or bumps the version
   (D336). *Decided 2026-09-19, D378: **it bumps the wire to version 7.** D336
   exists so that a reader can tell a schema change from the version number,
   and the Geng BEAM backend is the first reader outside the Haskell binary.
   Every reader refuses version 6 by name, as they refuse 5.*
5. **A staged harness target.** Stage one writes front-end Core, stage two
   runs the Haskell passes from files, and stage three runs the backend from
   files. It is held to `geng-hs`'s output and to the `passed/` goldens. This
   proves the seam before any Geng is in it. `run.py`'s `compile_cmd` becomes
   a sequence, with a failure reported by stage.
6. **A Geng identity pass program.** It reads Core with `core-wire`, writes it
   back, and must be byte-identical to its input. This is the first build in
   two languages. It needs a Geng model of Core and a writer that rebuilds the
   tables, and the Geng codec's decode speed has not been measured yet.

**The risks that cut across all six:**

- Post-pass Core cannot be cached, so a staged build writes and reads about
  400 modules each time.
- The switches in `Dump.hs` are process globals, and they have to reach every
  stage.
- The REPL stays JavaScript and node. *It stayed, and then went: D410 deleted
  it (§DS6.7's exclusion with it), so the one part of the pipeline the seam
  could not reach is no longer there to reach.*

Steps 1–3 are ordinary refactoring in the fork. Step 4 has the one decision.
Steps 5 and 6 are where the BEAM backend's own pipeline starts.

---

## DS6 · As built

§DS1–§DS5 stay as written. This section records each of §DS5's commits as it
lands, against the fork's hash.

### DS6.1 · Target to extern language

`Core.Target.language` maps a target to the language its backend reads
externs in: `js` and `wasm` to `js`, `beam` to `erlang`, `native` to `c`. It
is `served` the other way round, and total, because each target has one
language. `linkCore`, `dumpCore` and `externFiles` take the build's target and
choose rows by `Target.language target`. `linkReplCore`, and the REPL's
`externFiles`, pass `Target.Js`, which is the only target the REPL is checked
against. *Both went with the REPL at D410, so `Target.language` has no caller
that is not a build.* The C spike's `Core.ExternC` stays a literal, because the
spike is not a target (§X10).

`externFiles` still writes `src/Ext/<Module>.js` into its error, and still
calls the row a `js` row: only `js` gets past `checkReached`, and the function
moves behind the JavaScript backend in §DS5's second commit.

Nothing changes behaviour. The fork is at `2b9fd77b`. Ten gates pass, all but
`fmt-fuzz`, which only a change to Geng's syntax needs: `run` 960 pass, 33
diverge and 123 skip, as before, and `core-golden` 134 items unchanged.

### DS6.2 · A backend record and a table

Built in the fork at `36ba08f7`.

`Generate.make` is the one entry a build has: the target gate, `--optimize`'s
refusal of `Debug`, and then the target's backend. `checkReached` no longer
asks `if target == Target.Js`; it looks the target up in `backendFor ::
Target -> Maybe Backend` and throws `GenerateNoBackend` when there is none,
which leaves the refusal's error text and its order — refusals first, then the
missing backend — as they were. `dev` and `prod` are gone, and with them
`Make.hs`'s `DesiredMode`; `Generate.Mode` is `Dev` or `Prod`, and the
build's link-time `Program.Backend` builder, which was also called
`backendFor`, is `kernelBackend`.

A `Backend` is what it makes of a build that has passed the gate: one `emit`
from the target, the details, the sources, the artifacts and a `Request` to
the bytes of a file. The language it reads externs in is not in the record —
it is the target's, `Target.language` (§DS6.1).

The `Request` is what `Make` knows and a backend cannot work out: the mode,
the modules' source text when `--sourcemaps` asked for one, and a `Shape`,
which is the file `Make`'s seven branches chose — `Bare`, `NodeScript main` or
`HtmlPage main`. So `Node.sandwich`, `Html.sandwich`, `Html.leadingLines`,
`Node.leadingLines` and `prepareOutput`'s source-map wrapping move into the
JavaScript backend, which is the only place that knows a bundle is
JavaScript, and `Make` writes a builder to a file and reports it. The
per-branch errors stay in `Make`: what has a `main`, what platform it is, and
whether an output kind fits are questions about the project, not about a
backend.

`CoreJS.GeneratedResult` stops crossing the seam. It is `CoreJS.generate`'s
result still, taken apart inside the backend.

**The evidence.** No gate builds with `--sourcemaps`, and none writes an HTML
page, so the ten gates do not cover the part of this that moved. Ten shapes
were built with the commit-1 binary and the commit-2 binary and compared
byte for byte: the default `node` build, `--sourcemaps`, `--output=x.js`,
that with `--optimize`, `--output=/dev/stdout` and `--output=x.html` on a
`node` project, and four builds of a `browser` project. All ten agree,
including the 109 KB source-mapped bundle and the four error reports.

A `browser` project cannot in fact reach `HtmlPage` today: D72 leaves `Task
Never {}` as the only `main`, and the browser runtime refuses it (`BAD MAIN
TYPE`), so `Html.sandwich` is reached by no program the compiler will
compile. That is where `Platform` comes in (§DS4), and it is why the HTML
comparison above is of error text.

### DS6.3 · Stages in `Generate`

Built in the fork at `11b862a6`.

`make` is now the build's stages, in order: the target gate, `--optimize`'s
refusal of `Debug`, the front end's Core through the wire (`programCore`), the
program-core dump, the passes (`passed`), the C spike on a dev build, and the
target's backend. Each runs once. `dumpCore`, `spikeC` and `linkCore` each
called `programCore`, and two of the three called `passed` as well, so a dev
build with `GENG_DUMP_PROGRAM_CORE` and `GENG_SPIKE_C` set put the program
through the wire three times and ran `Core.Pass` twice over; the second and
third answers were thrown away.

The backend is handed `Cores`, which is the front end's Core and the passes'.
§DS3 gives it the passed Core, before `chooseExterns` and `link`, and that is
what `linkCore` now takes as an argument. The front end's is there for one
reason: `GENG_DUMP_LINK` and `GENG_DUMP_PRIMS` report a link made from
**pre-pass** Core, which is not the link any build emits, and
`harness/core-golden/link/` pins it. A refactor is the wrong place to re-record
a golden, so the stages keep the report as it was and open-items registers the
question.

`dumpCore` is two functions now, because it was two things: `dumpProgramCore`
writes the front end's Core module by module and is a stage of the build, with
no backend in it, and `dumpLink` writes the link summary and the primitive
table, which need the JavaScript kernel map and stay behind the backend.
`spikeC` is the driver's, beside the passes rather than inside the JavaScript
backend, and reads the passed Core it used to rebuild.

**The evidence.** The ten output shapes of §DS6.2 are byte-identical again,
and the ten gates pass unchanged: `core-golden` pins the program-core, passed,
link and prims dumps, `wire` the round trips, `spike` the C spike's finding and
`cache` the program-core dump built twice. The gates that set dumps are
faster, which is the duplicated work leaving: measured over the ten run
together, `wire` 1,003 s → 771 s, `cache` 1,026 s → 954 s, `core-golden`
1,442 s → 1,373 s, and the ten together 1,639 s → 1,569 s.

### DS6.4 · The wire carries a program

Built in the fork at `c92812cb`. This is the first half of §DS5's fourth
commit: the message and the four readers. The switches that write a program
file and start a build from one are the second half, and no build writes one
yet.

`m1a-wire.md` §B26 is the record of the format change, and D378 and D379 are
its decisions: the schema is version 7, and the file header says which message
it holds. What the seam gets out of it is the thing §DS3 listed and the wire
did not have — the roots, the target, the mode and the runtime — in a message a
Geng backend can read with `core-wire`.

The four readers all learned the header and the message: the fork's
`Core.Wire` (`encodeProgram`, `decodeProgram`, `kindOfFile`, and `Core.Whole`
for the record), `harness/wire.py`'s codec built from the schema,
`Geng.Core.Wire.readProgram` over the regenerated `Geng.Core.V7`, and
`harness/wire-codec`, which now reads whichever message a file's kind names.
`GENG_WIRE_READ` does the same, so `wire.py` can feed a program file to the
Haskell reader as it feeds it modules.

**The evidence.** `wire` and `proto` pass, with `valid-program` — two roots and
three non-default enums — accepted by all three readers and re-encoded
byte-identically by the Python one, and five new malformed files held:
`version-six`, `kind-unknown`, `kind-non-minimal`, `kind-ended` and
`kind-says-program`. `version-five` is gone, since a version-6 file is now the
predecessor the bump is about. The fork's `cabal test` gains five cases for the
file's header and the round trip.

### DS6.5 · The link reports describe both links — **D380, 2026-09-19**

Built in the fork at `6a633f19`.

§DS6.3 left a question rather than answering it: `GENG_DUMP_LINK` and
`GENG_DUMP_PRIMS` linked the front end's Core, before the passes, while every
backend reads the passed Core. Measured before deciding, by pointing the dump
at the emitted link and running `core-golden` against the existing goldens:

| counter | cases moved | post-pass − pre-pass |
|---|---|---|
| `fields` | 117 | −1 to −21, always fewer |
| `bindings` | 110 | −29 to +35, median −1 |
| `kernels` | 16 | −1 |
| `missing` | 16 | −1 |
| `recursive-groups` | 13 | −1 to −4 |

**122 of the 131 link goldens differed**, so the report described a program no
build emits on 93% of the corpus. The sharpest case is `missing`, which §X5
reads as the C kernel's budget and §J3 item 3 read for the kernel decision. In
`accept/closed-class-constraint` the front end's link says the program needs
the `Basics` kernel and cannot resolve `kernel:Basics.pow <- core:Basics.powFloat`;
the emitted program needs neither, because the passes removed the only path to
it. On 16 cases the budget was overstated by an entry no backend ever sees.

**D380, Gilbert's decision: report both.** One file per case, `== before the
passes` and `== as emitted`. The front end's link is what two frontends must
agree on (C10) and is stable across pass work; the emitted one is what a
backend is handed. Keeping both in one file means a pass's effect on a program
is visible in the diff, which is what no report showed before. The cost is that
the second section moves whenever a pass changes, which is the point.

**D337's prim coverage moves to the emitted table.** The question it asks is
which primitives a backend has to implement, and a primitive no backend is
handed is one nothing implements. It cost no list change: the measurement run
produced no prim-coverage failure, so the two tables agree on every corpus case
today. What would separate them is a pass removing a primitive's last use.

Re-recording is purely additive — every old golden is now its file's first
section — so the 131 files gained 2,307 lines and lost two. `core-golden` 134
items, and the other nine gates unmoved.

### DS6.6 · The build cuts at a stage

Built in the fork at `0787aebb`. This is the second half of §DS5's fourth
commit, and with it the seam is a cut rather than a shape: §DS3's pipeline can
be three processes.

`Core.Stage` is two environment variables and the files between them.

```
GENG_STAGE_WRITE=front:dir    run to the front end's Core, write it, stop
GENG_STAGE_READ=front:dir     take the front end's Core from there instead
GENG_STAGE_WRITE=passed:dir   run the passes, write the result, stop
GENG_STAGE_READ=passed:dir    hand the backend that instead
```

A directory holds one `.corepb` per module, named as `GENG_DUMP_WIRE`'s are so
that the two compare file by file, and a `program.corepb` beside them: D378's
`Whole.Program`, which is what a stage needs and a module does not carry. So a
staged build of the `node` project below is three `geng make` runs, and its
output is byte-identical to the one-process build's:

```
GENG_STAGE_WRITE=front:s1                             geng make Main --output=app
GENG_STAGE_READ=front:s1 GENG_STAGE_WRITE=passed:s2   geng make Main --output=app
GENG_STAGE_READ=passed:s2                             geng make Main --output=app
```

**Environment variables rather than flags**, for the reason §X10 gives the C
spike: this is not a CLI surface the language commits to. It is how §DS5's
fifth commit will drive a build that is three processes, and how the BEAM
backend's own pipeline starts.

*And how it still runs. A shipping `geng make` on a `beam` project sets
`GENG_STAGE_WRITE=passed:<dir>` itself and reads the directory back with the
Geng backend (`m2-beam.md` §BM23.1), so this switch is not only the harness's:
it is the seam a user's build crosses. Because it is a developer's switch as
well, a `beam` build refuses to start when the person already set either
variable, rather than overriding it (§BM23.3), and it removes the directory
once the Erlang is written, leaving it where it is when the build fails
(§BM23.2).*

**A stopped build writes no output.** `Generate.make` returns a
`Maybe B.Builder` and `Make` writes nothing for a `Nothing`, which also tidied
`Make`'s seven branches into one `build shape path names`. The alternative —
returning an empty builder — would have truncated the `--output` file a stopped
build was given, and a stage is not a build that produced nothing.

**The program file is checked, not obeyed.** A resumed process has just built
the project, so it knows the roots, the target, the mode and the runtime; what
it does not know is whether the directory it was pointed at came from a build
that agreed. Resuming a stage-2 directory with `--optimize` is the mistake a
staged harness target will make, and an equality on four small fields turns it
from a silently wrong program into a message. The Core itself comes from the
files, which is the part that is the seam.

**What a backend is handed is now a `Whole.Program` and a `Cores`**, which is
§DS3's list and is exactly what a stage directory holds. It was the
`Build.Artifacts`, from which `coreRoots` recomputed the roots at each of the
three link sites — `linkCore`, `dumpLink` and the link report's second half —
and a backend reading its program from files has no artifacts to recompute
from. `Whole.Program` also supplies the target, so `Backend`'s `emit` lost that
argument too.

**A stage runs its dumps only in the process that runs it.** A build resumed
from `front:dir` did not assemble the front end's Core, so
`GENG_DUMP_PROGRAM_CORE` writes nothing there; it does run the passes, so
`GENG_DUMP_PASSED` writes as usual. A build resumed from `passed:dir` was
handed one Core and reports it as both of D380's links, because it has nothing
from before the passes to report.

**Four mistakes are named rather than survived.** A malformed value
(`GENG_STAGE_WRITE=middle:s3: expected <stage>:<directory>, where <stage> is
front or passed`), a plan that stops at a stage it started at or before, a
directory that is not there, and a program file that is a module —
`s4/program.corepb: byte 8: this Core file holds a module and this reader wants
a program`, which is the first caller to reach D379's wrong-kind refusal from
either side. A switch that silently did nothing on a typo would be one whose
staged build quietly ran unstaged and passed. `Core.Stage.write` also removes
the `.corepb` files already in the directory, since a module left from an
earlier program would enter this one's link as an unreachable binding rather
than as a mistake.

**A resumed process still runs the front end.** It has to: the kernel chunks,
the extern files, the target gate and `--optimize`'s `Debug` check all come from
a built project, and none of them is on the wire. What the switches move is the
Core — the program a backend is handed is the one in the files, not the one this
process lowered. That is enough to prove the seam, which is what §DS5 item 5
will do with it, and not enough to run a stage without the Haskell binary. The
stage that does is a Geng program reading `.corepb` files, which is item 6.

**The evidence.** The three-stage build above, and the two-stage
`front:s1 → JS` one, both produce an `app` byte-identical to the unstaged
build's, on a `node` project whose stage directories hold 67 modules and a
33-byte `program.corepb` each. `Make`'s write path moved, and no gate builds
with `--sourcemaps` or writes an HTML page, so §DS6.2's ten output shapes were
built with the commit-4a binary and this one and compared byte for byte: all
ten agree, bundles, source map and the five error reports alike. The ten gates
a non-syntax change needs pass unchanged, in 1,544 s — `run` 960 pass, 33
diverge, 123 skip; `core-golden` 134 items; `cache` 134; `suites` 23/23 — and
the fork's `devbox run test` is 398 examples, 0 failures.

### DS6.7 · The seam is a harness target

§DS5's fifth commit. `geng-hs-staged` is `geng-hs` with the build cut into
three processes, and it makes §DS6.6's one-off measurement standing: every
accept case in the corpus is compiled by a front end that writes Core to files,
a second process that reads those files and runs the passes, and a third that
reads *those* and runs the backend.

```
GENG_STAGE_WRITE=front:.geng-stage/front                   the front end's Core
GENG_STAGE_READ=front:…  GENG_STAGE_WRITE=passed:…         the passes
GENG_STAGE_READ=passed:.geng-stage/passed                  the backend
```

`Target.compile_steps` is the sequence and `Workspace.compile` runs it: the
first step that fails ends the build and is what the case is judged on, and a
target whose build is one process names no stage, so every other target's
messages are unchanged. A `Step` carries the environment its stage needs, which
is why `Workspace.sh` takes an overlay.

**Reject cases are not staged.** A reject case's subject is a refusal, and most
refusals come before a program exists: the front end never reaches `Generate`,
so stage 1 writes no directory and stage 2 would fail on a directory that is
not there. `run_reject` cannot tell that from a refusal, and would have counted
it as one — a case that stopped being rejected would still have passed. So a
reject case is compiled here in one process. The refusals a staged build could
reach differently are the backend's, and `geng-hs` holds those.

**`repl.py` leaves it out.** `Generate.repl` assembles its own program and has
no stages, which is one of §DS5's cross-cutting risks written down, so a
session on this target is `geng-hs`'s run a second time. `Target.repl_ok` says
so and `repl.py`'s default set skips it; `-t geng-hs-staged` still runs it for
anyone who wants to see that.

*`repl.py` was deleted with the REPL on 2026-09-21 (D410), along with every
target's `repl_ok`, `repl_cmd` and `repl_env`. The exclusion this paragraph
describes is not a thing the harness has any more, and the gates a non-syntax
change runs are ten rather than eleven.*

**What it cost and what it caught.** 186 case-runs, all green on the first
run — the seam needed no fix to survive the corpus. *206 as of 2026-09-22,
still all green, the corpus having grown to 138 accept and 68 reject cases.*
The target is 410 s where
`geng-hs` is 93 s at `-j 3`, 4.4×, because stages 2 and 3 each redo the front
end (§DS6.6) and each writes or reads 67 `.corepb` files. In the gate `run` is
**1,302 case-runs, 1,146 pass, 33 diverge, 123 skip** — the 186 are added and
nothing else moved — and it goes from 1,300 s to 1,747 s, which makes it the
longest of the ten and `gates.py` 1,807 s where it was 1,544 s. That is 17% of
the gate for the one claim M2 rests on, and it is the right price: every other
check of the seam is of a codec, and this is the only one that asks whether a
program survives being three programs. `repl` is 614 s, unmoved, which is the
exclusion above working.

**And to the `passed/` goldens**, which is §DS5 item 5's other half. Stage 2 is
where `Core.Pass` runs in a staged build, so `GENG_DUMP_PASSED` set on it
writes the file `core-golden.py` pins. Checked on eleven accept cases spread
across the corpus — `annotated-literals`, `append-class`, `array-edges`,
`bytes-eq-inspect`, `derive-parameterized`, `ffi-roundtrip`,
`identifier-keyword-prefix`, `int-mod-by-zero`, `node-process`,
`random-generate` and `string-index-surrogate-half` — and each case's own
modules are byte-identical to `harness/core-golden/passed/<case>/`. It is the
same dump code either way, so what this establishes is that a stage that reads
its input from files runs the passes over the same program: the Core that
crossed the wire as files is the Core the golden was recorded from.

### DS6.8 · Core as a Geng value — **D381, 2026-09-19**

§DS5's sixth commit, first half. The commit is "a Geng identity pass program",
and what it needs before it can be a program is a Core to be a pass *over*:
`m1b-protobuf.md` §Q19's D191 built a Geng reader that checks a `.corepb` and
hands back the generated value with every index still an index, and said in as
many words that "what Core becomes as a Geng value … is M2's design, and it
should be settled against what that backend needs, not guessed here." This is
that design, and the half of it that can be held to a byte.

**D381 · Core as a Geng value is `Geng.Core`, `read` gives one back, and
`write` builds the tables again from it.** Three parts.

**The model is `compiler/src/Core/AST.hs`, declaration for declaration.** A
`TCon`'s head is a `QualName` and not the number 41; a span is a row and a
column and not a delta against whatever encloses it; a `Module` has a name,
files, declarations, definitions and externs and **no tables at all**. Four
things differ and each is Geng's rather than a choice: Gren has no tuples, so
`[(Field, Type)]` is an `Array FieldType`; a variant takes at most one
parameter, so a constructor with more than one field takes a record whose
fields are the schema's; the `FileTable` is an `Array FileEntry` in ascending
`id` order, because a file id is an id and the table is keyed rather than
dense; and a row, a column, a constructor tag and a prim code are `UInt32`,
because that is what the schema says and an `Int` is 32 bits *signed* (D2).
The schema's enums are the model's, with no `_Unrecognized` member, since
`canonical` refuses a value the schema does not name before a reader sees one.

**`read` returns the model rather than the generated value**, which is a
change to D191's stated shape and the reason is the one `Core.Wire.Encode`
gives for collecting its tables on a pass of the encoder rather than on a walk
written beside it: the Core layer already resolves every index and every span
**in order to check it**, so building the model is that walk keeping what it
resolved instead of dropping it. A second traversal would be a second
exhaustive walk of Core that can drift from the first, and drift there is a
resolution that disagrees with the check that licensed it. One walk, and the
refusals, their order and their paths are unmoved — `wire.py`'s 35 authored
files get the same answers they got.

**`write` is where the round trip earns its keep.** The model carries no
tables, so writing rebuilds them from the content: every string in UTF-8 byte
order (D92), every qualified name in (package, module, name) order and its
three strings in the table it indexes into (D93), every type hash-consed and
ordered by height then by content with its leaves as indices (D94), and every
span's four deltas recomputed against the innermost `Expr` containing it
(D95). It is `Result String Bytes` and not `Bytes` for the reason
`Core.Wire.Encode.run` returns an `Either`: a table entry the emitter cannot
find is an internal invariant broken, and that is a bug one wants reported
rather than defaulted to index 0.

**What this is a test of.** `wire.py`'s check 2 re-encodes what it decoded, and
the three tables survive that untouched — they are fields of the message like
any other. Check 7, which this adds, throws them away and builds them again
from the content in a second implementation in another language. That is the
half of C10 that does not need a second *frontend*: D92's order, D93's order
and its dependency on the string table, D94's height ordering and
hash-consing, and D95's three bases, all reproduced from `Core/AST.hs`'s shape
alone. §B19–§B21 wrote those orders out precisely because the derived instance
was not them, and this is the first thing that could disagree.

**The collector and the emitter are two walks rather than one.** The fork runs
one `Enc` twice — once collecting, once resolving — so the set collected is by
construction the set written, and the comment there says why: a separate
collecting traversal can drift. Geng has no writer monoid here, so
`Geng.Core.Wire` has a collector and an emitter side by side, and what holds
them together is check 7: a string the collector forgets is a table entry the
emitter cannot find, on the first module that mentions it.

**The evidence.**

| | |
|---|---|
| `wire.py` check 7 | **634 distinct module files** — 223 as the frontend lowered them, and 411 more whose content only the passes produce — read into `Geng.Core` and written back byte-identical, and the four authored valid files with them, `valid-program` included *(665 as of 2026-09-22, with the corpus)* |
| by hand, before the gate | 1,484 `.corepb` files across ten cases chosen for what they contain — classes, instances derived and written, externs with bodies, `Debug.todo`, records with rows, floats and NaN, array patterns with tails — all identical, and a stage directory's `program.corepb` beside them |
| the round trip's cost | 2,017 ms for one `node` project's 74 `.corepb` files, about 27 ms a module, on `--optimize`d output |
| what a read alone costs | over the same files, five rounds: `decode` 2,244 ms, `canonical` 4,726 ms, `read` 5,323 ms — so a read is 2.4 times a plain decode, and the round trip costs about twice a read again |

**The ten gates pass in 1,793 s**, where §DS6.7 left them at 1,807 s. `wire`
goes from 771 s to 808 s, which is what check 7 costs over 638 files: 37
seconds, for the only check in the tree that builds Core's three tables twice
and in two languages.

**It was identical on the first run**, on all 74 modules of the first case
tried and then on all 1,484. That is worth saying because it is the outcome
the documents were written for: the orders are in `m1a-wire.md` §B19–§B21 and
in `v7.proto`'s comments as prose a second implementation can be written from,
and one was, without reading `Core/Wire/Encode.hs` for anything but the
enclosing-span rule and the wrapping subtraction a delta is.

**What is left is the second half**: the program. `Core.Stage` already writes a
stage directory and reads one (§DS6.6), so a Geng program that rewrites one is
the fourth process of a staged build and needs no change in the fork. That is
where §DS5 item 6's "first build in two languages" is, and it is the next
commit.

### DS6.9 · The build is four processes, and one of them is Geng

§DS5's sixth commit, second half, and the end of §DS5. `harness/core-pass` is
the identity pass:

```
node app IN OUT
```

`IN` is a stage directory as `Core.Stage.write` leaves one (§DS6.6). Every
`.corepb` in it is read into `Geng.Core` with §DS6.8's reader — a value with no
tables in it and no span deltas — and written back into `OUT` with both rebuilt
from the content; `program.corepb` goes through `readProgram` and
`writeProgram` beside them. **It is an identity pass, so it checks that it is
one**: a file whose bytes come back different is reported and the process exits
1, which ends the build there rather than handing the next stage a program
nobody compared. A real pass drops that comparison and keeps everything else.

`geng-hs-staged` is now four processes:

```
GENG_STAGE_WRITE=front:front                  the front end's Core
node core-pass front geng                     the Geng identity pass
GENG_STAGE_READ=front:geng GENG_STAGE_WRITE=passed:passed   the passes
GENG_STAGE_READ=passed:passed                 the backend
```

**It is folded into that target rather than given one of its own.** A second
target would re-run the same three Haskell processes to say a second time what
§DS6.7 already says, at four times the cost of the one process it exists to
add: the Geng stage is 101 s of the target's 511 s, and a target of its own
would have been about 510 s on top of `run`'s 1,733 rather than 101. What is
lost by folding is the ability to tell "the Haskell seam broke" from "the Geng
pass broke" without reading which step failed — and the step that failed is
what `Workspace.compile` reports, so it is written down either way (`at the
geng pass stage`).

**The fork is unchanged.** `Core.Stage` already writes a stage directory and
reads one, and a stage directory is a directory of files; a program that
rewrites one needs nothing from the Haskell binary and gets nothing. That is
the seam being a seam.

`Target.prepare` is the one new thing in `run.py`: a hook called once per
target before any case runs, which for this target compiles the pass program
against `packages/core-wire` in a shell of its own. It is not part of
`available()`, because a target whose own tooling will not build is a failure
and not a reason to skip the corpus. The shell is separate for the reason
`wire.py`'s codec has one: in `LOCAL_PACKAGES` the package would be compiled
into every case's workspace and its modules into `core-golden.py`'s
`deps.sha256`, for a package no corpus case imports.

**What the run establishes, and it is stronger than a golden.** Over the 131
accept cases the pass rewrites **9,835 files** — 9,704 modules and a
`program.corepb` each — and it refuses to write one whose bytes it did not
reproduce. So stage 2 is not merely *believed* to see what stage 1 wrote; the
process between them asserts it, 9,835 times a run, and a divergence would end
the build rather than reach the answer. §DS6.7's check of stage 2's Core
against `harness/core-golden/passed/` holds unchanged for that reason.

**The cost.** 186 case-runs, all green, the first time it was run over the
corpus. `geng-hs-staged` is 511 s at `-j 3` where §DS6.7 left it at 410 s, so
the Geng process is 101 s — about 0.8 s a case for 75 files, which is the 27 ms
a module §DS6.8 measured with node's start-up on top. In the gate `run` goes
from 1,733 s to **1,843 s** and the ten together from 1,793 s to **1,901 s**, so
the whole of what a Geng process in every build costs the tree is 110 s, 6% of
the gate. `run` reports what it reported — 1,302 case-runs, 1,146 pass, 33
diverge, 123 skip — and nothing else moved.

**What this is not.** The pass does nothing, by design — an identity is the
only pass whose correctness can be stated as a byte comparison, which is what
makes it the right first one. And a resumed stage still runs the front end
(§DS6.6), so what has been moved into Geng is the Core between two stages and
not a stage of the compiler. The stage that runs without the Haskell binary is
the BEAM backend, and it is M2's next piece.

*It was built next, and it is a stage of the compiler in the sense this
paragraph means: `Geng.Beam` reads a stage directory and writes Erlang, with no
Haskell in that step at all (`m2-beam.md` §BM19.3, §BM19.4). What it still
shares with the pass above is that the process is started after a front end
ran — a `beam` build is one `geng make`, which stages its own Core and reads it
back (§BM23). A passing identity pass in every staged build is what said that
was safe to do.*

With this **§DS5's six commits are built**, and the seam C11 and D1 asked for
exists end to end: a Haskell front end, Core as files, a Geng program, Core as
files again, and a backend.

### DS6.10 · The wrong message is asked for — **2026-09-22**

D379 gave the header a kind and `Geng.Core.Wire` two refusals for a caller
that asked for one message and was handed the other, `WantedModule` and
`WantedProgram`. Every reader the harness drives reads the message the file's
kind names, so neither refusal was reached (`open-items.md`, "`Geng.Core.Wire`'s
wrong-kind refusal is untested"). The Haskell side has had a caller since
§DS6.6, in `Core.Stage`.

`harness/wire-codec` gains `crossed`, which asks each file for the message its
kind does not name — `readProgram` of a module file, `read` of anything else —
and `wire.py` gains **check 8**, which runs it over every distinct module of
the corpus, the authored modules, the authored program and
`kind-says-program`, whose kind says program over a module's bytes. Each must
be `header: WantedProgram` or `header: WantedModule`. Four files whose header
is broken — `bad-magic`, `version-six`, `kind-unknown`, `header-ended` — must
get their header refusal instead, since the kind is read from the header and
cannot be compared before it.

It passed as written: 651 files refused by name and 4 for the header (670 and
4 as of 2026-09-22, with the corpus). With
`readProgram`'s kind comparison removed, the module files came back as
protobuf refusals (`byte 10: UnknownField { number = 4, wireType = 2 }`,
`byte 12: ReservedWireType 7`) rather than `WantedProgram`, which check 8
fails on.


---

## DS7 · Where the seam stands, 2026-09-22

§DS5's six commits were built in two days and the seam has carried a second
backend since. This section is the check of the document against the tree.

### DS7.1 · The table the seam was designed around has one entry, and that is the answer

§DS5 item 2 proposed `backendFor :: Target -> Maybe Backend`, a table the
second backend would join. It is still

```haskell
Target.Js   -> Just javaScript
Target.Beam -> Nothing
```

and **`Nothing` is what a `beam` build wants**. A `beam` build stops at the
passed stage, writes its Core, and the Geng side reads the directory and emits
Erlang; the Haskell binary has no BEAM backend to look up and needs none
(`m2-beam.md` §BM23: *the compiler binary did not change at all*). So the
prediction in §DS3 — that a backend's input is what `Generate` hands
`CoreJS.generate` — held exactly, and the prediction in §DS5 item 2 — that the
table is where a backend is added — held only for a backend written in Haskell.
A backend on the far side of the seam is added by a row in a manifest and a
branch in the front end, which is D382's end state and is what §BM23.1 built.

That is the strongest thing this document can say about its own design: the
seam was specified as a cut, and when the second backend arrived it went in on
the other side of the cut without the first side learning its name.

### DS7.2 · What crosses it, and what holds each crossing

| | held by |
|---|---|
| the format: a `.corepb` is a header, a kind and one message (D378, D379) | `wire.py`'s codec built from the schema, and the fork's `cabal test` |
| the tables and span deltas rebuilt from content alone, in a second language (D381) | `wire.py` check 7: **665 modules and 4 authored files**, read into `Geng.Core` and written back byte-identical |
| a reader that is handed the other message | `wire.py` check 8: **670 files** refused by name, 4 broken headers refused for the header (§DS6.10) |
| a stage directory surviving being written and read | `geng-hs-staged`: **206 case-runs**, every accept and reject case of the corpus, built as four processes |
| the Geng process between two stages asserting it is an identity | `harness/core-pass`, which exits 1 on a file whose bytes it did not reproduce (§DS6.9) |
| the passes seeing what the front end wrote | `core-golden.py`'s `passed/` goldens, recorded from a one-process build and matched by stage 2 (§DS6.7) |
| what a pass does to a program, visible | `core-golden.py`'s link files, both links in one file (D380, §DS6.5) |

And the seam's other consumer is not a gate at all: every `geng make` on a
`beam` project crosses it, which is the shipping use this document's switches
turned out to have (§DS6.6's amendment).

### DS7.3 · What is open

Nothing in the seam itself. Two things this document names are open elsewhere:

- **`Platform` as folded constants** (§DS4). The condition Gilbert set — that
  the BEAM backend works first — is met, so it is ripe rather than waiting. The
  ordering problem §DS4 states is unchanged: D320's gate runs on raw Core,
  before any fold could remove a dead branch, and the package-level checks have
  no build target in hand.
- **The staged target's cost.** `geng-hs-staged` is the price of the one claim
  M2 rests on, and it is paid on every gate run: stages 2 and 3 each redo the
  front end (§DS6.6), because a resumed process needs the kernel chunks, the
  extern files and the target gate, none of which is on the wire. Putting those
  on the wire is what would make a stage runnable without the Haskell binary,
  and nothing has asked for it — the BEAM backend, which is the case that would
  have wanted it, gets what it needs from a build that stages its own Core.
