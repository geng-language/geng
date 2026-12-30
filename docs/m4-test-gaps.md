# What 0.1.1's fixes say the gates miss

Status: **survey, 2026-12-27, on gmktec7.** Nothing here is built. §TG3's
proposals wait for Gilbert's answers. No decision is numbered yet.

Gilbert, after 0.1.1 was released (`releasing.md` §RL23 on `0.1_fixes`):
look at each bug fixed for it, work out how development missed it, and
recommend tests for `main` that would flush out more like it, the compiler's
above all. He is worried there are more. §TG1 goes through the bugs, §TG2
says what they have in common, §TG3 proposes tests, §TG4 an order, and §TG5
answers the worry.

## TG1 · The bugs, and how each got past the gates

There are twelve. Ten groups were fixed on the branch (§RL23 items 1 to 10).
Two more turned up while 0.1.1 was being cut (item 11).

| # | Bug | Where | Found by | Why no gate saw it |
|---|---|---|---|---|
| 1 | A name with a letter past the engine's Unicode stopped the JavaScript loading (Dgmk109) | JS backend | `main`'s move to Unicode 18 | Every JS run uses the harness's one Node.js, whose Unicode was the compiler's. The engines the notes promise (Node.js 20, Chrome 111, Firefox 119, Safari 16.4) were never run. |
| 2 | A nested array literal became a statement per item in C: 126 s and 6 GB in clang (Dgmk114) | C backend, compile cost | writing `std/unicode` | `scaling` grows chosen shapes, and nesting literals is not one of them. The corpus's literals are small. |
| 3 | Every minor collection read the whole weak list, 723,652 entries 11,390 times, 99.97% to no effect (Dnene197) | native runtime, cost | the self-hosted compiler's `drop` pass, on nene | No gate counts a collection's work. Corpus programs are short, and the cost needs a long deep walk. |
| 4 | `erlc` warned "expression updates a literal" after inlining | BEAM emitter | puritty's `vt`, built for the BEAM | `suites.py` failed a build that `erlc` warned about, and `run.py` did not. The shape only exists after inlining, which a hand-written case seldom sets up. Failing on warnings found two more cases that warn. |
| 5 | `.f` on a field holding a function crashed Core's lowering | Core lowering | the self-hosted compiler (`\|> .gen`) | One combination: an accessor whose field is a function, with Core's arrows flattening a curried one. No case wrote it. |
| 6 | A generalized `let` whose value writes in place wrote twice, natively (Dgmk123) | `Core.Pass.Mono`, native | a TermUi property test against `vt`, failing only natively | Three features at once: generalization, writing in place, monomorphizing. JavaScript and the BEAM were right, so `run`'s comparison of targets would have flagged it, had any case had the shape. |
| 7 | The backend died of SIGSEGV making a stable name (GHC #28003, Dgmk132) | the toolchain's runtime | one silent stop in a `suites` run on nene | It is rare: the report's program died in 51 of 2,000 runs. The build stopped with no message, and one failed build reads as a flake. |
| 8 | `geng package diff` compared no instances and no classes, so a lost `Eq` was a PATCH (Dgmk133) | package commands | nene, porting the commands | `packaging.md` K4 says the commands compare a type's instances. No case was written from that sentence. |
| 9 | Five faults of the package commands (Dgmk134) | package commands | nene, porting the commands | `validate` and `make` reach a verdict by two paths. `bump` never asked what was published. Messages named `geng bump` and `geng diff`, which do not exist. Two commands at once shared one temporary file. A JSON writer did not escape control characters. |
| 10 | Four faults of the front end (Dgmk135) | front end | nene, porting the commands | No case is built with `--sourcemaps` and has its map read back: `coverage.py` builds with maps, and nothing compares `sourcesContent` with the source. The exposed-module check covered a missing module, not a dependency's. The text for an executable with no `main` was the HTML one, and only the HTML kind had a case. |
| 11 | `bootstrap.js` gave a standard dependency the range `0.1.1 <= v`, where the front end gives `0.1.0 <= v` | the first build's script | cutting 0.1.1 | The two ways of writing that range agree at x.y.0. Every gate had only ever run at 0.1.0. |
| 12 | Two hard-coded `0.1.0`s: core's `Geng.version`, and the simulated install's cache path | core, the simulation gate | cutting 0.1.1 | Same as 11: the version never changed under the gates. |

## TG2 · What they have in common

- **No gate found any of them.** Most were found on nene's `compiler`
  branch, the port of the compiler to Geng:
  - 3 and 5 by the self-hosted compiler, the largest Geng program;
  - 7 in a `suites` run there;
  - 8 to 10 by porting the package commands, which meant reading every
    command's code line by line. Three were found by other real programs:
  puritty's `vt`, TermUi and `std/unicode` (2, 4, 6). One came from a
  language change (1), and two from cutting the release (11, 12).
- **The corpus tests one feature at a time, and the bugs are in
  combinations or at scale.** Bugs 4, 5 and 6 are combinations; bugs 2 and 3
  only appear at scale. The 326 accept cases are each written by hand to
  show one thing.
- **For the combinations, the gates had the oracle and lacked the input.**
  Every case runs on every target, and the targets must agree. Bugs 5 and 6
  break that agreement or crash, and bug 4 fails `geng-beam` now. Any program
  with the shape would have been caught. So the cheapest new tests are new
  *programs* fed to the comparison that already exists.
- **Two implementations of one rule drifted, and nothing compared them.**
  `validate` and `make` disagreed (9), `bootstrap.js` and the front end (11),
  and `run.py` and `suites.py` on warnings (4).
- **The environment was held at one value.** One Node.js (1), one version
  number (11, 12), and thread schedules that seldom hit the race (7).
- **Some sentences of the spec had no case.** Packaging K4 (8) said the
  commands compare instances, and none did.

## TG3 · Proposed tests for `main`

Each proposal names the bugs above it would have found.

**P1 · A generator of well-typed programs, run on every target (5, 6, and
likely 4).** The largest proposal, and the one that grows with the language.
- Generate Geng programs typed by construction, from a grammar that knows
  the types: records, extensible ones too, accessors, constructors used as
  values, partial application, `let` that generalizes, `when`, closures,
  `Array` builders and the operations that write in place, classes and
  instances. Each program prints a deterministic answer.
- The oracle is three checks: every target gives the same answer (`geng-hs`,
  `geng-js`, `geng-beam`, `geng-c`, `geng-c-gc` under stress, and
  `--optimize`), the compiler never crashes, and `Core.Lint` passes after
  every pass.
- A failure is shrunk (`std/test` already has `Fuzz` and `Simplify`) and
  becomes a corpus case.
- Pairs of features are listed and weighted, so that every pair appears
  together, since that is where 4 to 6 were.
- As a gate: a fixed set of seeds inside `run`'s time, and a long run on new
  seeds, as `fmt-fuzz` is.
- Like any milestone piece, it starts as a survey: of the generators other
  compilers use (Csmith's kind, QuickCheck's for typed lambda calculi), and
  of what a generated Geng program can and cannot hold.

**P2 · Each expression form at each type shape (5, directly).** P1's
cheapest slice, and buildable now.
- The forms: an accessor, a constructor used as a value, an operator
  section, a record update, a partially applied function, `|>` and `<|`.
- The type shapes: `Int`, a function of one argument and of two, a record,
  an extensible record, a type variable, `Maybe` of a function, and a nested
  record.
- The cases are generated, then held by `run` and `core-golden`.

**P3 · Real programs as gates, on every target (in practice 2 to 6).**
- `suites.py` holds some already. The big ones (puritty's `vt`, TermUi,
  `std/unicode`) should be built on every target with and without
  `--optimize`, and their tests compared.
- Once the `compiler` branch merges, the strongest oracle there is becomes
  possible: compile the standard library and the corpus with the
  self-hosted front end and with the Haskell one, and compare their Core.

**P4 · One warning policy for every tool and every harness (4).**
- emitted C already builds with `-Werror` in `run`.
- Write the policy down in `harness/README.md`. It covers `erlc`, the C
  compiler, Node.js's warnings on standard error, and the backend's.
- Add a check that `run.py`, `suites.py` and `release/gate.sh` apply the
  same set.

**P5 · The oldest engines the notes promise (1).**
- Add a target that runs the JS corpus under Node.js 20, the floor the notes
  name. `0.1_fixes`'s `older-engine` flag does this for one case, under the
  compiler's own pin.
- On `main`, with Unicode 18, more letters are past Node.js 20's 15.1.
- The browser floors, Chrome 111, Firefox 119 and Safari 16.4, are harder to
  pin. Recording which versions Playwright ran is the least to do.

**P6 · Cost cliffs: shapes from the grammar, and collection work (2, 3).**
- `scaling` gains every literal and data form nested two and three deep: an
  array of arrays, a record of arrays, an array of tuples, string tables. The
  sizes run to 10⁴ and 10⁵, judged on compile time and memory as now.
- Natively, a counting build reports the objects read per minor collection.
  A deep-walk canary is held to a bound on those reads per live object, as
  `canary/remembered-pinned` is held on memory.

**P7 · Crashes found by repetition, and never taken for flakes (7).**
- A stress gate builds `std/` and the big programs many times at once, with
  every core. Any backend death by signal, or exit with no report, fails it.
- Across every gate, `gates.py` reports an exit by signal (139, 134) as its
  own kind of failure, so that it is never retried in silence.

**P8 · Every normative sentence has a case (8).**
- In `packaging.md` and the command help pages, each sentence that says what
  a command does names the case that holds it.
- A script lists the sentences that name none.

**P9 · A semver oracle made of the compiler (8, 9's `bump`).**
- Generate changes to a package's API: values, types, constructors,
  instances, classes and parameters, each added, removed or changed.
- Generate a consumer that uses every exposed thing every way it can: as a
  `Dict` key, in a pattern, through an instance, by constructing it.
- Then `geng package diff` must say MAJOR exactly when the consumer stops
  building, and MINOR when the change only adds.

**P10 · Two paths, one verdict (9's `validate`, 11).**
- For every `refine` and `own` case set up as a package, `validate` refuses
  exactly when `make` refuses.
- `resolve` already compares `bootstrap.js` with the front end. P11 makes
  that comparison happen at more than one version.

**P11 · A version rehearsal (11, 12).**
- A gate step sets the version to other values, such as 0.1.7 and 1.2.3, in
  a scratch tree. Then it builds and runs `resolve`, `docs`, `simulation`
  and `cache` there.
- A check that the current version is written out only in a list of
  allowed files.
- Both bugs found while cutting 0.1.1 would have shown up here first.

**P12 · Odd inputs everywhere, and every machine-readable output parsed
strictly (9's JSON, 10's source map).**
- A metamorphic pass over the accept cases rewrites identifiers, strings and
  comments past ASCII, and adds control characters in comments, CRLF line
  ends, tabs and a BOM. The program must behave the same.
- Every machine-readable output must parse with a strict parser and keep the
  source's text exactly: `--sourcemaps`, `--report=json`, `docs.json`, and
  `geng doc`'s JSON.
- At the least, build every case once with `--sourcemaps` and check the map.

**P13 · Every command that writes, run twice at once (9's temporary
file).**
- `simulation` runs two installs at once already. Extend it to `make`,
  `package validate`, `bump` and `diff`, `generate docs` and `cache clean`:
  two at once in one project, under `geng simulate`'s every-path search.

**P14 · The messages, by kind of build (10's two texts).**
- For each refusal and each `--output` kind (JavaScript, HTML, executable,
  library, BEAM application), a reject case.
- A check that every `geng <command>` a message or help page names is a
  command the command line knows.

## TG4 · The order proposed

By what each should find, against what it costs:

1. **Cheap and certain, a day or less each:** P4, P11, P14's command-name
   check, P12's strict parse of source maps and JSON, and P7's own class of
   failure for a signal.
2. **Days:** P2, P5's Node.js 20 target, P13 and P10.
3. **Large, each a survey first:** P1, P9, P3's comparison of the two
   compilers once the `compiler` branch merges, and P6.

`main` does not have items 2 and 7 to 10 yet. They are fixed on the
`compiler` branch, or only on `0.1_fixes`, and item 2 stays open in
`open-items.md`. Until the `compiler` branch merges, `main` has those bugs.
When it merges, check that their cases come with it.

## TG5 · Are there more?

Yes, very likely.
- Twelve faults came to light in about a week of new uses, and no gate found
  any of them. The first large program to reach an area found most.
- More are most likely where real programs have reached least:
  - the package commands (`validate`, `bump`, `diff`, `upgrade`);
  - the BEAM after inlining;
  - native writes in place under generalization;
  - Windows;
  - JSON outputs and source maps.
- P1 and P3 are the two proposals whose reach grows by itself. P1 makes
  combinations no one would write, and P3 brings real programs' scale. The
  rest close the particular holes this release showed.

## TG6 · Built

Gilbert answered "Yes" on 2026-12-27 to §TG4's order: group 1 first.

### TG6.1 · P7: a crashed backend is reported, and never counts as a refusal (2026-12-27, on gmktec7)

- **The front end says that the backend crashed.** When a signal ended the
  backend, the front end passed on only the status, 128 and the signal's
  number, and wrote nothing. That is how bug 7's build stopped with no
  message. `talkWith` and `talkHeld` in `Main.geng` now end through
  `backendEnded`. It writes `THE COMPILER BACKEND CRASHED`, which names the
  signal, says the fault is Geng's, and says where to report it. The status
  is as before: 139 for SIGSEGV.
  - `ended` in `talkWith` takes `{}`. A report written there is an effect,
    so a definition with no arguments would get one type (Dgmk124), and
    its two uses need two.
- **`corpus/resolve/backend-crash`** holds it. A resolve step can now name
  a stand-in for the backend (`"backend": "crash.sh"`, as `GENG_BIN`). The
  stand-in reads its command for a second, as the backend reads it whole,
  then kills itself with SIGSEGV. A stand-in that died before reading made
  the front end's write fail with EPIPE first, which a real crash does not
  do. With 0.1.1's front end the case gets no output and status 139, so it
  fails there.
- **`run.py` calls a crash a crash.** A reject case on a target whose
  wording is not recorded passed on any non-zero status, so a crash counted
  as the refusal the case asked for. An accept case's crash read as "did not
  compile". `crashed` now finds three things: a signal's negative status, a
  status past 128, or the report above. Either kind of case fails on it, as
  "the compiler crashed: status 139, signal 11".

  `crashed` gives none for 1, 2 and 0, and names 139 with the report and -11.

Gates: `resolve` 37 of 37, with the bootstrap check; `run -t geng-hs -k
reject` 168 pass and 7 skip of 175.

Not done yet: P7's stress gate, which builds `std/` and the big programs
many times at once.

### TG6.2 · P14: every command a message names exists (2026-12-27, on gmktec7)

`docs.py` gains `help/commands`. It reads the command line's own lists:
`geng --help`'s commands, each command's own `--help` for subcommands,
`geng help`'s topics and `geng help hint`'s pages. Then it holds every
`geng X`, `geng X Y`, `geng help X` and `geng help hint X` in the help
pages and in the front end's, the backend's and `std/compiler`'s sources to
those lists. A "geng" that ends a word (`src/Main.geng`) is skipped, and so
is one followed by a word of English ("the geng repository"). So is
`Terminal/Unknown.geng`, whose misspellings are its examples.

It found eleven places on `main`:
- `geng diff` and `geng bump` in eight messages of `Reporting/Exit.hs` and
  one of `Package/Bump.hs`. This is bug 9's third fault, which `0.1_fixes`
  fixed and `main` had not yet.
- `geng docs` in two doc comments of `Terminal/Own.geng`, for `geng generate
  docs`.

The messages now say `geng package diff` and `geng package bump`, in the
words `0.1_fixes` used, so the `compiler` branch's merge meets the same
change. Nine recorded outputs under `corpus/refine/semver/` and
`corpus/own/semver/` move by those two lines; no line wraps differently.
With `geng docs` put back, the check fails and names `Own.geng:88`.

Gates: `docs.py -f help` 12 of 12, `refine.py -f semver` 11 of 11,
`own.py -f semver` 4 of 4.

### TG6.3 · P12: what the compiler writes for other programs, read back strictly (2026-12-27, on gmktec7)

A twenty-second gate, `outputs` (`harness/outputs.py`, `harness/README.md`).
It builds every accept case on `geng-hs` with `--sourcemaps` and reads the
map the way a debugger does. The map must be base64 of UTF-8 and strict JSON
with no lone surrogate. It must be version 3, with one `sourcesContent` per
source, and each source's text must be its file's, byte for byte. Every
mapping must be well-formed VLQ and fall inside its source's lines. The gate
also builds every reject case with `--report=json` and parses standard error
as strict JSON. `accept/source-text-past-ascii` is the odd input: names,
strings and comments past ASCII, a character past the BMP, and a tab, BEL, US
and DEL in a comment. `run` holds it on all 23 targets.

Its first run on `main` found five faults beyond the gate's own:
- **Bug 9's escape and bug 10's encoding, not yet on `main`.** A control
  character went into JSON as itself (`string-raw-controls`'s map), and
  `sourcesContent` had each character past ASCII encoded twice (`₃₂` as
  `â\x82\x83â\x82\x82`). Both now carry `0.1_fixes`'s fixes, in its words
  (`Json/Encode.hs`, `Make.hs`'s `gatherSources`).
- **Positions credited to the wrong module.** This fault is new. `0.1_fixes`
  has the same code, for it and for the next three, and none is fixed there.
  The JS backend took every mapping's module from the definition being
  generated. Code that Inline or FoldSpec copied in from
  `core` was credited to the caller, at `core`'s line numbers. In
  `string-join-sized`, `Case.foldlHelp$q101` mapped to line 293 of a
  89-line `Case`. Node's own `SourceMap` agreed: 448 of 44,942 sampled
  positions were past the end of their source. The file tables those passes
  keep now reach the backend (`Program._progFiles`). Each node's module is
  its span's file, read in its definition's table.
- **The same, through Specialize.** A copy lives in the generic binding's
  module, but a witness built at the call site (§G38) kept the call site's
  spans. Their file numbers were read in the wrong table, so
  `eq-at-a-record` credited `Case`'s line 53 to an 18-line `Helper`. A copy's
  witness now takes the parameter's span throughout, as `canonical` already
  said a copy's witness does ("a copy is a function of its key alone").
- **Two sources under one name.** `local-module-over-core` has its own
  `Dict`, and `core`'s modules still use `core`'s. The map named both
  `Dict`, with one text for the two. A name two packages share is now written
  with its package, `core/Dict`.
- **No position, written as line −1.** In the `nested-type-*` cases, code made
  with no source (row 0) was written as line −1 of `Array`. A mapping with no
  position is now left out, as the format allows.

The gate's flaw was reading `sources` as paths. They are module names, and it
now reads each in the case's `src` or the one standard package that has it.
With `Make.hs`'s old decode put back, `source-text-past-ascii` fails, naming
`Basics` and `String`.

Two recordings move with the Specialize change: `hello-beam`'s and
`hello-native`'s staged Core of `core`'s `Array`, `Inspect`, `Maybe` and
`String.Parser.Advanced`, whose copies' built witnesses now have the
parameter's span. So do the wire reports, which also count the new case's
module. The new case has its Core goldens.

Gates: the sweep of all but `fmt-fuzz` passed 17 of 21. `outputs` gave 274 of
274 maps and 168 of 168 reports. Of the four that failed, `fmt` lacked the new
case's goldens and `simulation` the two recordings. `scaling` timed out on one
native build at full load, and `run` timed out on one case,
`os-terminal-windows`, under Wine. Run alone, `fmt`, `simulation` and
`scaling` pass, and the case is back to its recorded divergence.

### TG6.4 · P4: one warning policy (2026-12-27, on gmktec7)

Before this, three tools each treated warnings their own way:
- `run.py` failed a BEAM build that `erlc` warned about, unless the case
  recorded the warning. It built emitted C with `-Werror`. It never looked
  at the backend's output or at Node.js's standard error.
- `suites.py` failed a `beam` suite's build on `erlc`'s `Warning:` and built
  C with `-Werror`. Nothing else was checked.
- `release/session.sh` asked only that each step's output contain its text,
  so a warning beside the text passed.

`harness/warning_policy.py` is now the one policy (`harness/README.md`):
- A build warns with a line holding `Warning: ` or `warning: `. That covers
  `erlc`, the C compiler, the backend, and Node.js running the front end.
- A run warns with a standard-error line starting `(node:PID) `.

`run.py`, `suites.py` and `session.sh` all apply it. `session.sh` carries its
own copy of the two patterns, since it runs alone in the release images, and
`run.py` will not start unless that copy matches.

Measured: no build and no run warns today. `run` passed 11,546 case-runs,
`suites` 61 of 61, and `session.sh` against this tree 54 steps. Its one
failure is the step that expects no `git` on `PATH`, which holds only in the
images. The checks can fail:
- With Node.js made to emit a warning (`NODE_OPTIONS=--require`),
  `partial-application-log` fails with "the build warns".
- `session.sh`'s `expect` fails a step whose output has a Node.js
  deprecation or an `erlc` warning.


### TG6.5 · 0.1.1's fixes, ported to `main` (2026-12-27, on gmktec7)

Measuring P11 (a release rehearsal) found two of §TG1's bugs still on
`main`. `release/set-version.py 0.1.7` was run in a scratch tree, and there
`resolve` failed `bootstrap.js`'s check with bug 11, and `simulation` failed
with bug 12. Bugs 11 and 12 had been fixed only in `0.1_fixes`'s version
commit. A check that reverse-applied each `0.1_fixes` commit to `main` then
found six more fixes missing. Their decision numbers (Dgmk132 to Dgmk135,
Dnene197, Dgmk114) were nowhere in `main`'s code. Gilbert asked for all six
before `main` moves to 0.2.0.

They are three-way applied from `0.1_fixes`, without its `CHANGELOG.md`,
`docs/releasing.md` and `release/notes/` edits. `main`'s own lines are
in its `CHANGELOG.md`:

| `0.1_fixes` | Fix | `0.1_fixes`'s section |
|---|---|---|
| bedc955d2 | stable names made under one lock (bug 7) | §RL23 item 7, Dgmk132 |
| ccd198aac | `geng package diff` compares instances and classes (bug 8) | Dgmk133 |
| f0cf7a42e | five faults of the package commands (bug 9) | Dgmk134 |
| cf2f432bd | four faults of the front end (bug 10) | Dgmk135 |
| 7bdf9e94d | the weak list read only when a minor needs it (bug 3) | `m3-remset.md` RS21, Dnene197 |
| 9bd9bd474 | a nested array literal is one table (bug 2) | `m3-sweep.md` §SW46, Dgmk114 |
| fc4d4e685, in part | `bootstrap.js`'s range is the front end's, and the simulated install's cache path is `Meta.version` (bugs 11, 12) | §RL23 item 11 |

Four conflicts, each resolved by hand:
- `Json/Encode.hs` and `harness/README.md`: `main`'s versions kept. P12
  (§TG6.3) had already made `main`'s encoder escape control characters, and
  `main`'s README has P7's, P12's and P4's sections.
- `docs/m3-sweep.md`: the branch's §SW46 goes before `main`'s §SW47 to §SW49.
- The `hello-native` recording's binary: re-recorded. The runtime's
  `geng.c` changed (Dnene197), so the program it links changed too.
  Nothing else in the recording moved.

`open-items.md`'s nested-literal item, held open on `main` until now, is
closed. `release/set-version.py` is new. It makes every edit of a version
commit: `compiler/package.json`, `gren.cabal`, `Meta.geng`, core's
`Geng.version`, each standard and internal `geng.toml`, and the tracked
`geng.lock` entries for them. Run against `fc4d4e685^` on `0.1_fixes`, it
makes every version edit 0.1.1 made. It also updates two benchmark locks
that 0.1.1 left at 0.1.0.

Measured with the ports: 19 of 21 gates passed in the full sweep. `run` had
11,569 case-runs, `docs` 91, `refine` 145 and `resolve` 37, with
`bootstrap.js`'s command matching the front end's. `simulation` failed on
the `hello-native` binary and on one search that ran out of time under
load (681 runs, where alone it covers all 729 paths). `scaling` failed one
native build at 64,000 that timed out under load. Run alone after the
re-recording, both pass.

### TG6.6 · `main` is 0.2.0 (2026-12-27, on gmktec7)

Gilbert: `main` becomes 0.2.0 now, as a commit of its own, set by
`release/set-version.py` (§TG6.5) after the ports. The script found two
gaps of its own, both from 0.1.1 being a patch:
- A manifest asks for a standard package in the range `X.Y.0 <= v <
  X.(Y+1).0`, and `0.1.0 <= v < 0.2.0` does not admit 0.2.0. The front end's
  own build stopped with `CANNOT FIND COMPATIBLE VERSION`. 0.1.1 stayed
  inside its range, so nothing had to move. On a new minor or major the
  script now moves the range for each package it bumps, in every tracked
  file outside `vendor/` and `docs/`. Fifteen manifests moved: the
  compiler's, the internal packages' and their tests', the simulation's
  backend and install projects', and three refine benchmarks'. The bench scripts' range for
  `github.com/geng-language/beam` is a name from before the fold, so it is
  left alone. So are the ranges for packages that are not versioned with
  the compiler: `geng-diff`, `puritty-vt`, `inbound-proto` and the
  `corpus/resolve` fixtures' own packages.
- `corpus/resolve/compiler-range-from-gren` named a "newer" compiler as
  `0.2.0 <= v`, which is now this compiler, so the step built where it
  should have refused. The step now uses `99.0.0 <= v`.

Recorded again, and checked to differ only by the version:
- `resolve`: `geng init`'s `geng = "0.2.0 <= v"`, the compiler's version in
  `INCOMPATIBLE COMPILER`, and the cache path `cache/geng/0.2.0/`.
- `docs`: `geng doc`'s headings in `corpus/doc/`.
- `core-proved` (refine 145 of 145), core-golden's three `deps.sha256`, and
  the simulation recordings' `core.Geng` Core, commands, manifests and
  `d.dat`. The BEAM recordings' `.beam` files and escript keep their
  recorded bytes, since check.sh compares them by name.

The script made 67 edits over 61 files (Meta.geng three and Geng.geng two).

Measured at 0.2.0: 18 of 21 gates passed in the full sweep. `run` had
11,569 case-runs, `docs` 91, `resolve` 37, `refine` 145 and `outputs` 274
and 169. The three that failed have each failed under load before:
`os-terminal-windows` under Wine, one `simulation` search that ran out of
time (689 runs, where alone it covers all 729 paths), and one `scaling`
native build at 64,000 that timed out. Run alone, `simulation` and
`scaling` pass, and `os-terminal-windows` is back to its recorded
divergence.

### TG6.7 · P11: a release rehearsal (2026-12-27, on gmktec7)

`harness/rehearse.py` is the twenty-third gate, `rehearse`. It does what
cutting a release does, at versions no release has had: by default
`X.Y.7`, a patch in this series, and `1.2.3` (or `(X+1).2.3`), a new major.
Before any of that it checks one thing in this tree.

**The version is written only where `set-version.py` writes it.** A
`git grep` of the version `Meta.geng` holds, over the source code
(`*.geng`, `*.hs`, `*.js`, `*.py`, `*.sh`, `*.erl`, `*.c`, `*.h`, `*.go`,
outside `vendor/`, `docs/`, `corpus/`, `bench/` and the simulation
recordings), finds `std/core/src/Geng.geng`. Every other line it finds must
be on a line of `harness/rehearse/allowed.txt`. Those lines name another
program's version that happens to be the same: geng-diff's and https.py's
`0.1.0 <= v < 0.2.0`, beam.py's upgrade to its own 0.2.0, uucode 0.2.0, and
a comment in `bootstrap.js`. To check that it can fail, `# cache/geng/0.2.0/`
was added to `harness/outputs.py` for a moment. The check named that line,
and the file was then put back.

**Then, for each version,** in a scratch worktree of this commit with its
tracked changes:
1. `set-version.py`, and the build.
2. What digests the standard library is made again: `core-proved`, and the
   five simulation recordings.
3. The expectation files under `corpus/resolve/` and `corpus/doc/` get the
   new version. They get it only in the forms the compiler writes it: the
   range (`X.Y.0 <= v < …`), `geng init`'s series floor
   (`geng = "X.Y.0 <= v"`), `INCOMPATIBLE COMPILER`'s version, and the cache
   path `ng/<version>/`.
4. `resolve`, `docs`, `simulation` and `cache` are run there.

The worktree is removed afterwards unless `--keep` is given.

What building it found:
- **`cache`'s widget fixture** asked for `geng = "0.1.0 <= v < 1.0.0"`, so at
  1.2.3 its local dependency was refused with `INCOMPATIBLE PACKAGE`. Its
  range is now made from `compiler/package.json`'s version (`0.2.0 <= v <
  0.3.0` today).
- **Mapping every 0.2.0 was wrong.** The first rehearsal at 0.2.7 replaced
  every `0.2.0` in the expectations, and 7 `resolve` cases failed from the
  mapping alone. One reason is that `geng init` writes the series floor, not
  the version. Another is that `validate-subdirectory`'s fixture tag `v0.2.0`
  is not the compiler's. Mapping only the forms above, all 37 cases pass.
- **The Gren-0.6 hint cannot fire from Geng 0.6 on.** At 1.2.3,
  `compiler-range-from-gren`'s first step fails. The hint that a range in
  0.6 is Gren's numbering is given only for a range above this compiler, and
  0.6 is not above 1.2.3. That is the design, so the gate counts it as
  expected (`KNOWN` in rehearse.py, from 0.6.0). Only that case may fail, and
  `bootstrap.js` must still agree. Before Geng reaches 0.6, it is
  Gilbert's to decide what a Gren 0.6 range should mean, since a 0.6.x Geng
  would accept one.

**Measured.** With bug 11 put back in the scratch tree's `bootstrap.js` (a
range of `${version} <= v`), `resolve` failed with `bootstrap: bootstrap.js's
command is not the front end's`. Bug 12 was not put back to try. The full
default run passed both versions: 0.2.7 in 1901 s, with 11 expectation
files mapped, and 1.2.3 in 1916 s, with 17 mapped and
`compiler-range-from-gren` reported as expected. `gates.py` gives it a first
wall time of 3800 s.

### TG6.8 · P2: each expression form at each type shape (2026-12-27, on gmktec7)

Bug 5 was one form at one shape, an accessor at a function, and no case
wrote it. `scripts/expression-shapes.py` writes every pair of the two lists,
as seven accept cases, `corpus/accept/expression-shapes-<form>`:
- The forms are an accessor, a constructor used as a value, an operator used
  as a value, a record update, a partially applied function, `|>` and `<|`.
- The shapes are `Int`, a function of one argument and of two, a record, an
  extensible record, a type variable, `Maybe` of a function, and a nested
  record.

Each form is used four to six ways: point-free, applied, mapped, partially
applied, piped, passed to another function, composed, and of an extensible
record. That makes 35 ways and 280 rows.

Every row carries a shape's sample value through the form and shows it, so
the script states each row's expected text itself and nothing is captured
from a run (D68). A function's value is shown by applying the form's result
where it stands: `String.fromInt ((.held { held = (\x -> x * 2 + 1), tag = 1 }) 3)`
is a call with more arguments than the accessor's own type has, which is the
call bug 5 was. The helpers' annotations parenthesize a shape that is an
argument and leave a result bare, so a curried function as a result reaches
Core's flattened arrows, as `.f` did.

The cases are held by `run` (every target) and `core-golden`, as any accept
case is, and by `optimize`, `fmt`, `cache`, `embed` and `outputs`. `run.py`
first runs the script's `--check`, so a hand edit to a case, or a change to
the script that was not run again, fails the gate.

What Geng does not let the lists say:
- A variant takes at most one argument, so there is no constructor of two to
  apply partially. The constructor's rows compose it (`Box >> unbox`) and give
  it a record payload instead.
- `pickOther`, the partial application of two arguments, has no annotation.
  It fixes the value it is given first, so at the extensible record and the
  type variable the shape's own annotation would be more general than its
  body.

**Measured.** On all 23 of `run`'s targets, stock Gren 0.6.6 among them,
the 7 cases pass: 161 case-runs. No bug was found. Bug 5's fix
(`accept/accessor-of-a-function-field`) was already on `main`. To check that
the cases can fail, one row's expected text was changed from 7 to 8: `run`
failed that case, and `--check` named the file. A line appended to another
case's `expected.txt` stopped `run.py` before it built anything.

### TG6.9 · P5: the oldest engines the notes promise (2026-12-28, on gmktec7)

The notes promise that a program runs on Node.js 20 or later, Chrome 111,
Firefox 119 or Safari 16.4 (Dgmk69). Every JavaScript target had run the
devbox's one Node.js (22.22 and 22.23 here), so nothing had held the
promise.

**Node.js 20.0.0.** devbox offers `nodejs@20.0.0`, at Unicode 15.0. A
target, `geng-hs-node20`, runs `geng-hs`'s programs under it. The node comes
from a devbox project of its own, `harness/node20`, so it is on no other
target's PATH. Reject cases are skipped there, since they compile as they do
on `geng-hs`. `GENG_HARNESS_NODE20` names another node to run in its place.
The accept corpus under 20.0.0 is 334 case-runs, and 4 failed:

| case | at 20.0.0 | first right on | what it was |
|---|---|---|---|
| `core-crypto` | the JWK's members in another order | none of 20.x or 22.0 | `exportJwk` wrote `JSON.stringify` of the engine's object |
| `node-filepath` | `\\.\nul` read as `//./nul/` | none of 20.x or 22.0 | `FilePath.js` took the root from `path.win32`, which changed |
| `core-stream` | `CompressionStream("deflate-raw")` throws, exit 1 | 20.12.2 (20.11.1 throws) | the engine has no `deflate-raw` |
| `core-crypto-unreleased` | an `ExperimentalWarning` for Ed25519 | 20.19.3 (20.19.2 warns), 22.13.1 (22.12.0 warns) | the engine's warning |

The first two answered by the host's release on every release tried, so
they are fixed in the libraries:
- `exportJwk` writes the members in the order of their names, as RFC 7638's
  thumbprint does. The case's expected JWK is now in that order.
- A Win32 path that is only a device root (`\\.\nul`, `\\?\C:`, `\\.\pipe`)
  keeps no separator after it, as Node.js 22.22 reads it and as Windows
  means it. Node.js 20.0.0, 22.0.0 and 22.23.2 were checked on six such
  roots.

After the fixes, 20.19.3 passes the whole accept corpus (334 case-runs:
281 pass and 53 skip), and 20.0.0 still fails `core-stream` and
`core-crypto-unreleased`. Node.js 20 has been past its end of life since
April 2026, and nixpkgs refuses to evaluate its last release, 20.20.2, as
insecure.

**Ed25519's warning is allowed (Gilbert, 2026-12-28).** A user may run a
release of Node.js that gives it, and the notes say it does. So
`harness/warning_policy.py` gains `ALLOWED`, one pattern for the warnings
that are not findings. This is the first. `run.py` and `suites.py` read it,
and `release/session.sh` holds the same as `WARN_ALLOWED`, which `run.py`
checks as it checks the other two. The 0.2.0 notes and `Crypto`'s Ed25519
section quote the warning and name the releases that give it. A Node.js
warning of any other kind still fails, in both copies of the policy.

With the warning allowed, `core-stream` alone failed at 20.0.0: below
20.12, `deflate-raw` crashes the program. 20.11.1 throws, and 20.12.2, the
first 20.12 devbox has, does not. Every 22.x tried has it.

**Dgmk137 · Node.js 20.12 is the floor (Gilbert, 2026-12-28).** The notes
promise Node.js 20.12 or later, and the error every program gives on an
older runtime (Dgmk69) names 20.12. That error is still made by checking
`isWellFormed`, which Node.js 20.0 has. So 20.0 to 20.11 run a program,
and only `deflate-raw` throws there. Refusing every program on them would
be more than the fault is. `geng-hs-node20` runs at 20.12.2, the oldest
20.12 that devbox offers (20.12.0 and 20.12.1 are not in its index), and
passes the accept corpus there.

**The browsers.** Their floors are harder to pin, so the `browser` gate now
names what Playwright 1.64.1 ran, beside them: Chromium 156.0.8078.4
(Chrome 111 promised), Firefox 157.0 (119) and WebKit 27.2 (Safari 16.4).
What it holds is held at those versions, not at the floors. `run.mjs`
reports the engine's `browser.version()`.

### TG6.10 · P13: commands that write, run twice at once (2026-12-28, on gmktec7)

The simulation gate ran two of the front end's resolutions at once in one
project, and two builds' clones into one cache (§SM19, §SM20). P13 asks the
same of every command that writes. What each writes, and where:

| command | writes | by |
|---|---|---|
| `make` | `geng.lock`; the output; `.geng/<build>/` and the package cache | the front end (`WriteWhole`, `Git.place`); the backend (`File.writeBinaryAtomic`) |
| `package validate`, `diff` | clones of earlier versions in the cache | the front end (`Git.place`) |
| `package bump` | `geng.toml`'s version line | the backend (`Outline.writeVersion`) |
| `generate docs --html DIR` | `DIR/<package>/package.json`, `DIR/packages.json`, every page | the front end (`Terminal.DocsHtml`) |
| `cache clean` | removes the cache's version and build directories | the front end (`Terminal.CacheClean`) |

Five simulations are new. Four are in `harness/simulation/install`, which
runs the front end's own sources, and one is in `harness/simulation/backend`,
which runs `geng make` against the recorded backend (§SM23):

- **Two `cache clean`s at once** failed on the search's first path: each
  lists the directories, and the second's removal of one the first had
  removed was "I cannot remove …: ENOENT". A directory gone since the
  listing is now not this clean's and not a failure, and the message counts
  what this clean removed. The backend's own pruning ignores every error,
  so it has no such failure.
- **A `cache clean` during a resolution:** the resolution may fail, and the
  next must resolve and lock what the first would have. It passed as it
  was: 1588 runs within 2 departures, then seeds.
- **Two packages documented into one `--html` directory at once** lost one,
  on the search's first path. Each run read `packages.json`, added its
  package and wrote the list again, so the later write had only its own
  package. Now:
  - the list is the directory's: each directory under `DIR` that holds a
    `package.json`;
  - `package.json` and `packages.json` are replaced whole (`WriteWhole`), so
    a run reading them while another writes finds whole text;
  - a run writes the tree, lists again, and writes the tree again if the
    list grew. The run that lists last finds every package, and its pages
    are the last written.

  The simulation checks the list and that the tree's `index.html` names
  both. With only the first two changes, the search passed, but seed 33
  found an index without `b`. `check.sh` replays those choices against a
  copy with the second listing removed, and against the real code, which
  passes them.
- **One package documented twice at once** passed, before and after.
- **Two `make`s at once in one project** with the recorded backend pass.
  Each run takes about 3.6 s, so a 400 s budget gave 56 runs within 0
  departures, then 55 seeds, and the gate's 15 s gives a few. It holds that
  two builds at once both finish and leave no stage; it is far from every
  path.

`check.sh` names the four install simulations and the make one with the
others. With the two fixes taken out of a copy of the front end, it checks
that the search finds two cleans failing at run 1, and that the replay
finds the docs tree without one package.

**`bump` is fixed by reading the code.** `Outline.writeVersion` wrote
`geng.toml` with `writeFile`, which empties the file before it writes. That
is the fault `WriteWhole` was made for (§SM21), and a build reading the
manifest during a bump would find it empty. It now writes with
`File.writeBytesAtomic` beside the file and renames it over. A link is
followed first, so a linked manifest stays a link. The backend is a
recording under simulation, so no simulation reaches this write. No test
holds it.

`package validate` and `diff` write only clones, through `Git.place`,
which two builds at once already hold (§SM20). They are not simulated
again: their backend runs would need recordings of their own.

0.1_fixes has all three bugs: `CacheClean`, `DocsHtml`'s `packages.json`
and `writeVersion`'s `writeFile`. They are not ported, unless asked.

### TG6.11 · P10: validate gives make's verdict (2026-12-28, on gmktec7)

`geng package validate` and `geng make` reach the checkers by two paths.
`validate` builds the exposed modules in the backend's own validate command,
and `make` goes through the front end's build. P10 asks that, for every
`refine` and `own` case set up as a package, `validate` refuses exactly when
`make` does.

`harness/as_package.py` makes each case a package. `Main` is its one exposed
module, and it reaches the others. A package's rules ask for three changes,
and none of them moves what a checker reads:

- `main` is a `Task`, which a package may not expose (BAD MAIN TYPE), so it
  is renamed `program`, on its own lines;
- the module comment gains an `@docs` line, or `Main` gains a comment
  holding one (DOCS MISTAKE);
- an exposed value with no comment of its own gets one (NO DOCS).

The package gets a README and a LICENSE, and its 1.0.0 is tagged and
published, as `refine.py`'s package cases are. Then:

- `make` in the package must refuse exactly when the case's `errors.txt` is
  not empty, with its errors' headers;
- `validate` must print `make`'s errors exactly. Both build the same copy,
  so the errors' lines are the same.

`refine.py` and `own.py` run it for every case beside their own builds.

**What it found.** Over the 136 cases (105 `refine`, 31 `own`), 134 agree,
both refused and accepted. No checker verdict differs between the two paths.
The other two, `refine/explain` and `refine/results`, call `Debug`, which
`validate` refuses in any package (DEBUG IN A PACKAGE) before anything else.
They are skipped, and their lines say why.

**It can fail.** `own/twice` with its `errors.txt` emptied fails: make
refuses where the case is accepted. `refine/explain` with the `Debug` skip
taken out fails: validate's errors are not make's.

`resolve` already compares `bootstrap.js` with the front end, and P11's
rehearsal runs that at two more versions.

### TG6.12 · P1's survey: a generator of well-typed programs (2026-12-28, on gmktec7)

P1 asks for programs typed by construction, run on every target, with three
checks: every target gives the same answer, the compiler never crashes, and
`Core.Lint` passes after every pass. This survey built the generator, ran it,
and measured what a gate of it would cost. Making it a gate is not yet
decided.

**The tools.** `harness/gen_programs.py OUT SEED COUNT [ROWS [DEPTH]]` writes
COUNT accept cases. Each is a `results` array of ROWS rows (8), each an
expression DEPTH deep (4), of a type the generator chose first. The generator
evaluates each expression as it writes it, so `expected.txt` is its own
answer and no target is the reference. A program is the same for the same
seed. `harness/gen_run.py` runs such cases, from outside the corpus, on any
of `run.py`'s targets; `--lint` sets `GENG_CORE_LINT`. `gen_programs.py
--split CASE OUT` writes each row as a case of its own, with the helpers it
calls, the first step in shrinking.

**The forms.** Literals; arithmetic held small (`modBy 997`); `if`; `let`,
one-line and a helper's block; lambdas and closures; application and partial
application of top-level helpers of two and three arguments; operators as
values; records and extensible records; accessors applied, point-free and
mapped; record update; `Maybe` and a custom type, matched by `when` in
helpers; constructors as values; `Array` literals, `map`, `foldl`, `get`,
`length`, and `pushLast` in a fold (written in place natively); pipes both
ways; composition; and a `let` that generalizes, used at two types.

**What it found.** On its first run of 200 programs (seed 3), 2 failed on
`geng-beam`, both `erlc`'s warning that the result of `map_get/2` is
ignored: a field read of a record holding a function, passed to a function
that ignores it (`m3-sweep.md` §SW52). It is fixed, with
`accept/ignored-read-of-a-record-holding-a-function`, which fails on the
emitter from before the fix. 0.1.x has the same fault; it is not ported.
Nothing else failed, and no target crashed the compiler or failed lint.

**What it ran,** all with `--lint`, at `-j 12`:

| programs | targets | time each |
|---|---|---|
| 200 (seed 3) | `geng-hs`, `geng-hs-nopasses`, `geng-hs-mono`, `geng-c`, `geng-c-gc`, `geng-beam` | 85 s, 40 s, 173 s, 354 s, 351 s, 165 s |
| 200 (seed 3), `--optimize` | `geng-hs`, `geng-c` | 83 s, 351 s |
| 1000 (seed 4) | `geng-hs`, `geng-beam`, `geng-c` | 396 s, 750 s, 1606 s |
| 300 (seed 5), depth 6 | `geng-hs`, `geng-beam`, `geng-c-gc` | 120 s, 226 s, 492 s |
| 120 (seed 6), from the tools in `harness/` | `geng-hs-spec`, `geng-hs-without-inplace`, `geng-hs-staged` | 29 s, 41 s, 145 s, the second run of them |

`stock-gren` cannot run them: the programs call `modBy`, which is Geng's
name.

Before the fix, `geng-beam` passed 198 of the 200, with and without
`--optimize`; every other run passed them all. After it, the two pass, and so
do all of the 1000 and the 300, which ran after it.

**What a program costs.** About 0.4 s on `geng-hs`, 0.75 s on `geng-beam`
and 1.6 s on `geng-c` of the machine at `-j 12`, most of it the build. A
gate of 200 seeded programs on those three targets is about 22 minutes.

**What is missing,** against P1 as proposed:

- classes and instances, `Dict` and `Set`, strings beyond concatenation and
  `fromInt`, `Float`, recursion, and tasks;
- the pairs of features are not listed or weighted: forms are drawn
  uniformly, so a pair is there by chance;
- shrinking stops at a row (`--split`); within a row it was done by hand, and
  `std/test`'s `Simplify` is not used;
- the generator is Python, so its evaluator is a second implementation of
  the forms it knows, and a form it gets wrong fails every target alike.

**Proposal** (Gilbert's decision): a gate `gen` of a fixed 200 programs
(seed 3) on `geng-hs`, `geng-beam` and `geng-c` with `--lint`, about 22
minutes, and a long run on new seeds, as `fmt-fuzz` is, before a release.
Before that, classes, `Dict`, recursion and pair weighting, since 4 to 6
were in pairs, and the forms here, drawn uniformly, found one fault in 1500
programs.

**The gates.** `run` is 12264 case-runs, 10414 pass, 1788 skip and 62
diverges, all known: the new case passes on all 24 targets, and the 62nd
diverge is `os-terminal-windows`, which failed under load in §TG6.9's sweep
and is back to its recorded divergence. `optimize` 1005 (800 pass, 201 skip,
4 diverges), `core-golden` 286 with the new case's goldens, `wire` 402
pre-pass and 1042 post-pass modules (401 and 1041 before: the new case),
`cache` 288, `embed` 210 pass and 8 skip, `outputs` 282 and 169, `beam`,
`suites` 61/61 and `simulation` 84. `fmt` found two of §TG6.10's sources not
formatted, `DocsHtml.geng` and the install simulation's `Simulations.geng`;
they are formatted here, with no change but layout.

### TG6.13 · P9's survey: a semver oracle made of the compiler (2026-12-28, on gmktec7)

P9 asks that `geng package diff` say MAJOR exactly when a consumer that uses
every exposed thing every way stops building, and MINOR when the change only
adds. This survey built such an oracle, by hand rather than generated, and
it found a hole.

**The tool.** `harness/semver_oracle.py` has one package of three modules:

- `Refined`, exposed: a custom type with its constructors, an opaque type
  with an `Eq` instance, a record alias, a type with a parameter, an
  instance, and values plain, polymorphic, over an extensible record, and
  returning a type of `Hidden`'s;
- `Classes`, exposed: a class;
- `Hidden`, not exposed: a type with its constructors, and its instance of
  `Classes`' class.

The consumer is an application that lists the package by path. It matches
every constructor without a wildcard, makes each one, uses one as a
function, compares with `==`, uses a type as a `Dict` key, annotates each
value at its old type, passes a bigger record to the extensible one, calls
methods at the package's instances, and does all of that to the value of
`Hidden`'s type, which it cannot name. Each of 32 changes is published as
1.0.0 then changed, and then the consumer is built again and `geng package
diff 1.0.0` asked. The consumer is the judge, and one run takes 85 s.

**What it found.** 25 agree: values added, removed and retyped, a variable
renamed, a record closed, constructors added and removed, a type made
opaque, an opaque type's inside changed (even to hold a function), its
instance removed, alias fields, type parameters added and renamed, method
types, instances added and removed, a module added, and the doc comments.

Three are holes, all the same one. A type in a module the package does not
expose, reached through an exposed value, lost something the consumer used,
and `diff` said "No API changes detected, so this is a PATCH change":

| change in `Hidden` | the consumer's error |
|---|---|
| its type gains a field that is a function | NO INSTANCE for `==` and for the `Dict` key |
| its constructors are hidden, behind a function | NO INSTANCE for `==` and for the `Dict` key |
| its instance of `Classes.Area` removed | NO INSTANCE for `Classes.area` |

A consumer cannot name the type, but it has the type's derived `Eq`, `Ord`
and `Inspect` (`classes.md` §2.1: a type with its constructors exposed by
its module derives them) and its declared instances. `diff` reads the
documentation, and that covers exposed modules only. Where an exposed type
wraps the hidden one, `type Wrapped = Wrapped Hidden.Shape`, `diff` does say
MAJOR, and names the three derived instances `Wrapped` lost, so the instances
of exposed types are covered.

Four say more than this consumer needs, and none is wrong:

- a value generalized (`Array a -> Int` to `b -> Int`) and an alias written
  out where it is used: `diff` compares the text of a type, so a type that
  means the same, or more, is a change;
- a constraint added (`Ord a =>`): it breaks a use at a type without `Ord`,
  which this consumer does not make;
- a method added to a class: it breaks an instance outside the package, and
  only the toolchain's packages may declare instances now.

**What is missing,** against P9 as proposed: the consumer is written by
hand for one package, not generated from the old version's documentation;
there are no operators, no type with a refinement, and no ownership
contract, which the corpus's semver cases cover; and a change is a text
edit from a list, not drawn.

**The fix is a decision** (Gilbert's), between two:

1. `diff` also compares the instances, derived and declared, of every type
   of an unexposed module that an exposed signature names, as it compares
   an exposed type's. A hidden type then loses `Eq` as `Wrapped` does, as a
   MAJOR change.
2. `validate` refuses an exposed signature that names a type of an
   unexposed module, so there is no type a consumer has but cannot see. It
   is simpler, and the documentation, which today cannot link
   `Hidden.Shape`, has every type it shows. A package that does this now
   must expose the module, or wrap the type.

Either way, the oracle's three HOLE lines become `ok`, and the three changes
become semver cases in `corpus/refine/semver/`.

### TG6.14 · Dgmk138 and Dgmk139: `diff` follows a hidden type, and a release set of gates (2026-12-28, on gmktec7)

Gilbert chose §TG6.13's first fix, and asked for the generator as a gate run
before a release and not on every commit.

**Dgmk138 · `diff` compares the instances of a hidden type an exposed
signature names.** A build for comparing versions (`KeepDocsAndCore`, which
`diff`, `bump` and `validate` use) now also makes the documentation of each
module the package does not expose, leniently, since such a module owes no
doc comments. `Build.withHiddenInstances` then gives each exposed module the
instances, derived and declared, of every unexposed type its signatures name
(values, aliases, constructors' arguments, operators and class methods),
followed through an unexposed module's aliases. A type named by two exposed
modules goes with the first by name. `Deps.Diff` compares them as any
other instance, so a lost one is MAJOR and a gained one MINOR; one that moves
from one exposed module to another is not lost, since a removal is checked
against the whole package's instances. The published documentation is
unchanged: `KeepDocs` and `WriteDocs` make none for an unexposed module.

`semver_oracle.py` now gives 28 `ok` and 4 `OVER`, and no `HOLE`. The three
changes are semver cases, each MAJOR:

| case | `diff` says, under `Refined` |
|---|---|
| `hidden-type-loses-eq` | removed: `instance Basics.Eq Hidden.Shape`, and `Ord` and `Inspect` |
| `hidden-type-made-opaque` | the same three, removed |
| `hidden-instance-lost` | removed: `instance Basics.Eq Hidden.Shape`, which `Hidden` declared |

`refine.py`'s semver cases gain `unexposed.txt`, the modules of `src/`,
`old/` or `new/` the package does not expose. Before the fix, the oracle gave
these three changes HOLE: `diff` said PATCH.

**Dgmk139 · A release set of gates.** `gates.py` holds two gates it leaves
out unless `--release` or `-g` names them:

- `gen` (`harness/gen.py`): 200 programs of seed 3 from `gen_programs.py`,
  on `geng-hs`, `geng-beam` and `geng-c` with `Core.Lint`; `--seed` and
  `--count` make the long run on new seeds;
- `semver-oracle` (`semver_oracle.py`).

`gen_run.py` now exits 1 when a case does not pass, which a gate needs.

**The gates.** `refine` 148/148 (145 before: the three cases), `own` 35,
`resolve` 37, `docs` 91, `cache` 288, `fmt`, and `simulation` 84 (run again
alone: under load its "each way a run ends" search stopped at 497 of 729
runs). The release set: `semver-oracle` 32 changes and no hole, and `gen`
200/200 on each of `geng-hs` (305 s), `geng-beam` (641 s) and `geng-c`
(1285 s) at `-j 3`, 2269 s in all beside the others.

### TG6.15 · P6's survey: cost cliffs, nested literals and the weak list (2026-12-28, on gmktec7)

P6 asks for the shapes `scaling` does not grow: literals nested two and three
deep, at 10⁴ and 10⁵, on compile time and memory (bug 2, Dgmk114); and a
deep walk held to the collector's work (bug 3, Dnene197). This survey added
both as probes, measured them, and found three more of bug 2's cliffs, which
`scaling` cannot see.

**`source/nested-literals`** (`bench/sweep/source.py`), N leaves in rows of
eight, seven shapes: `ints` and `strings` (an array of arrays, `std/unicode`'s
tables), `records-holding-arrays` (`{ key = 1, values = [ ... ] }`),
`arrays-of-records`, `maybe-arrays` (`Just [ ... ]`), `record-of-arrays` (one
record of two long arrays) and `cube` (three deep). `sweep.py run` built each
from 1,000 to 256,000 leaves on the front end, the passes, JS, native (clang
and gcc) and the BEAM, timing each phase with its peak.

Everything grows about linearly but natively, where three shapes do not. The
C's largest function is written a statement per item, as bug 2's was, and
clang's cost on it grows faster than the function:

| shape | leaves | largest C function | clang -O2 | peak |
|---|---:|---:|---:|---:|
| `ints`, a table (Dgmk114) | 64,000 | 128,034 lines, constants | 2.6 s | 138 MB |
| `arrays-of-records`, a table | 64,000 | 128,034 lines, constants | 3.3 s | 173 MB |
| `records-holding-arrays` | 16,000 | 48,014 lines | 10.9 s | 761 MB |
| | 64,000 | 192,014 | 96.4 s | 2.7 GB |
| `maybe-arrays` | 16,000 | 39,214 | 19.5 s | 3.9 GB |
| | 64,000 | 156,814 | 78.1 s | 2.5 GB |
| `cube` | 64,000 | 156,014 | 24.5 s | 2.4 GB |
| | 256,000 | 624,014 | 311 s | 2.4 GB |

Dgmk114 makes a table of an array literal whose items are array literals of
constants. An array literal inside a record or a constructor is not one, and
a literal three deep is written item by item at the top. In the sweep the
native build timed out, at 117 s, at 64,000 for the first two and at
256,000 for `cube`. gcc's are worse at the sizes it reached
(`records-holding-arrays` 21.7 s at 16,000, where clang took 14.1 s in the
build).

Beside the C, the slopes are mild: `strings` in the front end reaches 876 MB
at 256,000 (slope 1.64), `arrays-of-records` 2.4 GB there (16.5 s), and
`erlc`'s peak on `strings` 1.1 GB; the native backend takes 26.6 s and
2.5 GB on `arrays-of-records` at 256,000, and no other phase passes 20 s.

**`scaling` does not see the three.** With their sizes chosen (`scaling.py
measure`, then `choose --merge`), the gate over the new probes gives "9
series, 39 counts judged, 0 failures". Its native stages build through a C
compiler that compiles nothing (`native-make`, D780) and count the backend,
so the C's size and clang's work are not counted, and a statement per item
is linear in the backend's work. Bug 2 would have passed `scaling` with its
shape there too; `native.py`'s `nested-literal-tables` holds it, by
`max-c-lines`, at one size.

**`canary/deep-walk-pinned`**: two records that words of the stack keep
pinned while a walk builds a chain of N links, each pointing at one of them,
so every link joins the weak list (`free` points each at a record of its
own). The weak list grows with N, to 10,239,098 at 10,240,000. Its
instructions, natively, with the default nursery, against the same C linked
with `geng.c` from before Dnene197's port (`c865104a7^`):

| N | now | ratio | before Dnene197 | ratio |
|---:|---:|---:|---:|---:|
| 640,000 | 2.71G | | 12.0G | |
| 2,560,000 | 11.5G | 4.2 | 173G | 14.5 |
| 10,240,000 | 50.8G | 4.4 | 2,823G (166 s) | 16.3 |

`scaling`'s linear bound is 6, so both steps of the old runtime are flagged;
now it passes, in under 4 s a point. `free` is the same on both runtimes.
The runtime's `weak_read` counter, which Dnene197 added, reads 0 now: an
entry is read again only when its target moves. So instructions are enough,
and P6's second half, a count of reads per minor, needs no new count. The
canary is in `scaling`'s set now, with its sizes.

**Proposals** (Gilbert's decisions):

1. Write the three shapes as tables natively, as Dgmk114 does for an array of
   arrays: an array literal of record or constructor literals that hold
   array literals of constants, and a literal three deep. Each a
   `native.py` program held to `max-c-lines`, as `nested-literal-tables` is.
2. Make `scaling` see the C: a count for `native-make`, the written C's
   largest function by its statements (a table's constants not counted),
   expected not to grow with a literal. It costs nothing, since the C is
   written anyway. Counting clang's own instructions at three sizes would be
   direct, but a point takes up to minutes where the C is bad.

### TG6.16 · Dgmk140 and Dgmk141: a large literal filled a part at a time, and `scaling` counts the C (2026-12-28, on gmktec7)

Gilbert took both of §TG6.15's proposals. The first is built differently from
how it was proposed, and the reason is the decision.

**Dgmk140 · An array literal that neither of the C backend's tables takes,
whose items are built of constants, records, constructors and array literals
only, and whose items have more than 512 nodes in all, is filled by functions
of their own, each at most 512 of its items' nodes, marked `GENG_COLD`.** The
function the literal is in allocates the array, as before, and calls each part
with it; a part makes its items and stores each under the write barrier, as
the literal written as it is does (`Print.fillsIn`, `fillParts`,
`fillFunctions`). Tables were proposed: one for an array of records that hold
array literals, one for a literal three deep. Each is a layout of its own, as
Dgmk114's is beside D664's, and a `Just` of an array, a record holding two, or
a record inside a constructor inside an array would each want another. What
cost clang was not the stores but one function holding all of them, so the
fix bounds the function, whatever the literal's shape. A table stays first
where it applies: it is smaller C and a loop.

`cold`, from the runtime's `GENG_COLD` (`geng.h`), has clang and gcc optimize a
part for size and put it out of the way. A part runs once, when its literal is
first made. Without it, 64,000 leaves of records holding arrays still took
clang 39.0 s and 919 MB, about five times what 16,000 took (7.6 s); with it,
10.3 s and 436 MB.

clang `-O2` on the written C (`program.c` alone, as §TG6.15 measured it, the
link left out), before and after:

| shape | leaves | before | | after | |
|---|---:|---:|---:|---:|---:|
| records holding arrays | 16,000 | 10.9 s | 761 MB | 4.3 s | 202 MB |
| | 64,000 | 96.4 s | 2.7 GB | 10.3 s | 436 MB |
| `Maybe` arrays | 16,000 | 19.5 s | 3.9 GB | 4.2 s | 194 MB |
| | 64,000 | 78.1 s | 2.5 GB | 10.7 s | 395 MB |
| three deep | 64,000 | 24.5 s | 2.4 GB | 6.0 s | 227 MB |
| | 256,000 | 311 s | 2.4 GB | 16.3 s | 539 MB |

The largest function is now 1,093 to 1,213 lines at every size; it was
39,214 to 624,014. Steps of four in size cost 2.4 to 2.7 times in clang's
time. An array of arrays of integers at 64,000, a table, is 2.6 s (§TG6.15),
so a fill costs clang about four times what a table does, and it covers what
no table does.

**`harness/native/nested-literal-fills`** holds the three shapes: 1,000
records each holding eight integers, 1,000 `Maybe` arrays of eight (a fifth
`Nothing`), and 64 cubes of eight by eight, summed with weights. It passes
under clang, gcc and UBSan with `GENG_GC_STRESS=1000`, as
`nested-literal-tables` does. Its `max-c-function` is 1,000, a new file
`native.py` reads: the most statements the C's largest function may have.
Each part is at most 612 statements now. With `fillsIn` made to find nothing,
the program fails "the C's largest function is 12004 statements, and
max-c-function allows 1000". Its values and `expected` came from this Python
(the module around them is in the program):

```python
W = range(8)
recs = [(r, [r * 8 + c for c in W]) for r in range(1000)]
maybes = [None if r % 5 == 0 else [r * 8 + c + 1 for c in W] for r in range(1000)]
cubes = [[[q * 64 + r * 8 + c for c in W] for r in W] for q in range(64)]
rec_sum = sum((i % 7 + 1) * (k + sum(vs)) for i, (k, vs) in enumerate(recs))
maybe_sum = sum((i % 3 + 1) * sum(m) for i, m in enumerate(maybes) if m is not None) + sum(1 for m in maybes if m is None)
cube_sum = sum((q % 5 + 1) * sum(sum(row) for row in plane) for q, plane in enumerate(cubes))
print(rec_sum + maybe_sum + cube_sum)  # 206426028
```

**Dgmk141 · A compile probe's `c_sizes` holds the written C's largest
function, by its statements, to growing at most 1.25 a step and 64 statements
besides.** `scaling`'s stub C compiler, given `GENG_STUB_KEEP`, copies
`program.c` before it compiles nothing, and `run.c_largest` counts the lines
ending in `;` in each function. A table's rows end in `,`, so a table is not
counted and a statement per item is. It is a check of its own, not a fourth
count beside instructions and bytes: one native build at each of three sizes,
no `perf`. `source/nested-literals` has `c_sizes = [2000, 8000, 32000]`, and
every shape holds flat now: 151 statements (a function the probe does not
change) for five shapes, 552 for records holding arrays, 612 for `Maybe`
arrays. With the fills off, three shapes fail:

| shape | 2,000 | 8,000 | 32,000 |
|---|---:|---:|---:|
| records holding arrays | 3,004 | 12,004 | 48,004 |
| `Maybe` arrays | 2,454 | 9,804 | 39,204 |
| three deep | 314 | 1,254 | 5,004 |

The gate over the probe took 131 s with the check.

**Gates.** `run` 12,264 case-runs: 10,414 pass, 1,788 skip, 62 diverges, the
same as §TG6.12's (`accept/os-terminal-windows` failed once under Wine and is
its divergence again alone). `optimize` 1,005 (800 pass, 201 skip, 4
diverges), `native` 14 programs, `embed` 210 pass and 8 skip, `cache` 288,
`outputs` 282 and 169, `wire`, `suites` 61 of 61, `fmt` 286 items, and
`scaling` 1,045 series, 0 failures (`source/declarations` `chain` timed out in
`native-make` once, under the other gates' load, and passes alone). The
formatter laid out `canary/deep-walk-pinned`'s `Probe.geng`, which §TG6.15
committed unformatted.

### TG6.17 · P3's survey: the suites on every target, and with `--optimize` (2026-12-28, on gmktec7)

P3's first half asks for the big programs on every target, with and without
`--optimize`, their tests compared. Its second half, the two compilers' Core
compared, waits for the `compiler` branch to merge.

`suites.py` holds 36 suites of its own; 10 of them are also built for the
BEAM and natively (`NAME-beam`, `NAME-native`), and none is built with
`--optimize`. puritty's `vt` suite, the largest program in Geng, is held by
puritty's `vt/tests/run.sh` (node) and `native/run.sh`, which name every Core
pass in `GENG_CORE_PASSES`; nothing here runs it, and nothing runs it on the
BEAM. The survey drove `suites.run_suite` itself, without changing
`suites.py`, in three passes: each suite not yet built for a target, derived
for it as `NAME-beam` and `NAME-native` are; every suite with `--optimize`
after `make`; and `vt`, derived from puritty's workspace into a project of its
own (a Geng range, `vt` by path, the runner's directory). Each run is held to
the suite's own node count, as the gate holds the existing variants.

**Nothing disagreed.** Every build that built ran its whole suite to its
count on its target:

| | builds | pass | their time |
|---|---:|---:|---:|
| new targets, `test-runner-node` suites | 16 | 6 | 158 s |
| new targets, `unit-node` suites | 10 | 6 | 170 s |
| `--optimize`, every node, BEAM and native suite | 44 | 41 | 1,100 s |
| `vt` on node, the BEAM and natively | 3 | 3 | 295 s |
| `vt` with `--optimize`, three targets | 3 | 3 | 291 s |

The twelve that pass on a new target: `own`, `beam-backend`, `unicode`,
`bigint` and `civil-time` on the BEAM and natively, and `cli` and `browse`
natively. `vt` passes 269 of 269 everywhere, in 64 s on node, 100 s on the
BEAM and 127 to 129 s natively.

**What did not build, and why:**

- `test` with `--optimize`, on all three: its suite calls `Debug`, which
  `--optimize` refuses ("DEBUG REMNANTS"). That is the flag's rule, not a
  defect.
- `node`, `argparse`, `format`, `toml` and `format-cli` on the BEAM and
  natively: each uses `node`'s `FileSystem` or `ChildProcess`, so the project
  is refused ("INCOMPATIBLE RUNTIME"). Each would need its I/O written
  against `os` and the BEAM's modules to run there.
- `core-integration` on both: `crypto`'s ciphers and key derivation have only
  JavaScript rows ("EXTERNS DO NOT SERVE THE TARGET"), as m4's register has it.
- `cli` and `browse` on the BEAM: a module of each imports
  `FileSystem.Path`, which only `node` has. A BEAM build reads every module
  of its project, where a native build reads only what `main` imports, so
  only the BEAM meets it; `beam_skip` exists for this.

**Proposals** (Gilbert's decisions):

1. Add the twelve to `suites.py`, as `NAME-beam` and `NAME-native` are added:
   `beam = True` and `native = True` on `own`, `beam-backend`, `unicode`,
   `bigint` and `civil-time` (the `unit-node` ones need the derivation to
   accept their kind), `native = True` on `cli` and `browse`, and `cli` and
   `browse` on the BEAM with their `FileSystem.Path` modules in `beam_skip`.
   328 s of builds and runs, spread over the gate's three workers.
2. Add puritty's `vt` to `suites.py` on all three targets, from
   `~/prj/puritty`, which `scripts/pull.sh` already keeps: the derivation the
   survey used, a Geng range and `vt` by path in place of the workspace. It is
   the program most like a user's, and it is the only one that reaches the
   SAT, JPEG, GIF and Unicode tables together. About 5 minutes; the gate
   skips it, saying so, where puritty is not checked out.
3. Make `--optimize` a set of its own: every suite, `vt` included, built with
   the flag and held to the same count. Its runs took 1,391 s in all, about 8
   minutes over three workers, so a `suites-optimize` gate in the release set beside `gen` and
   `semver-oracle` (Dgmk139), not in every commit's.

### TG6.18 · Dgmk142: the suites on every target they build on, `vt` among them, and `suites-optimize` (2026-12-28, on gmktec7)

Gilbert took §TG6.17's three proposals.

**Dgmk142 · `suites` builds every suite on each target it builds on, puritty's
`vt` among them, and the release set's `suites-optimize` builds every suite a
`make` builds with `--optimize`, held to the same counts.**

- **Thirteen more variants.** `own`, `beam-backend`, `unicode` and
  `civil-time` are `beam` and `native`; `bigint` is `beam` (natively it is
  `bigint-native` already, a project of its own, and a derived one would
  take its name); `cli` and `browse` are both. The `unit-node` kind derives
  as `test-runner-node` does: its suites' `main` is `Test.Runner.Node`'s too.
- **`beam_reachable`.** `cli` and `browse` hold node-only modules
  (`Cli.Report`, the front end's 37 of 55 that import `node`'s modules) beside
  what they run. A BEAM build reads every module of its project, which D414's
  callback modules need, so for these two only the BEAM project is a copy of
  the modules their runs reach by imports, as a native build reads them. With
  it both pass on the BEAM, which the survey could not build.
- **`vt`.** A suite from `$GENG_PURITTY` (default `~/prj/puritty`), marked
  `outside`, and skipped, saying "is not checked out", where it is not there.
  Its project is a member of puritty's workspace, so `derive` now gives a
  member's BEAM or native project the workspace's `geng` range and each
  `"workspace"` dependency its member by path, at a range of its version.
- **`suites-optimize`.** `suites.py --optimize` adds the flag to every `make`,
  into `.harness-work/suites-optimize/`, over the kinds a `make` builds and a
  count holds; `test`'s three are `optimize=False`, since its suite calls
  `Debug`. In `gates.py` it is in the release set (`--release`), alone as
  `suites` is, and local, as `suites` is.

**Measured.** `suites` 77 of 77 in 726 s, where it was 61 in 657 s.
`suites-optimize` 57 of 57 in 553 s. With `vt`'s count made 270, `vt-beam`
fails "passed: expected 270, got 269"; with `GENG_PURITTY=/nonexistent`, `vt`
is skipped, saying so.
