# M4 · The compiler in Geng: survey (2026-12-18, on gmktec7)

Status: **survey, measured on gmktec7; §SH9's six questions decided as Dgmk101–Dgmk106 (§SH10). P0 done on nene, 2026-12-19 (§SH11, Dnene185); P1 measured the same day (§SH12, Dnene186); the decision point is passed, the host is native at the end (Dnene187). P2 surveyed (§SH13, Dnene188); its link order is in Geng (§SH14); the JavaScript backend is in Geng (§SH15, §SH16) and since the cut writes every JavaScript build (§SH17, Dnene190); P2 is measured and done (§SH18); P3 surveyed (§SH19, Dnene191); steps 1 to 5 hold every pass to the binary (§SH20 to §SH23); step 6, the cut, is in (§SH25, Dnene193, Dnene194), with `type-depth` at 4,096 left; types with identity surveyed (§SH26) and in (§SH27, Dnene195, Dnene196), with which `type-depth` at 4,096 passes; step 7 measured (§SH28): the cut adds 26 s to a warm build of `compiler/` on node, and natively `inplace`, `drop` and `appends` are no faster than on node; the minors' weak list is why, and a budget that counts it is refused by D766's bound on memory (§SH29); not reading a weak object again while its targets stay pinned is surveyed (§SH30) and built (§SH31, Dnene197); `appends` no longer walks for a freshness the binary never forces (§SH32): native's list of passes takes 52.8 s, against node's 209 s and the binary's 42.5 s; what `appends` allocates, two shapes of it fewer, and what a larger nursery buys (§SH33); an application sets its own nursery, `[native]`'s `nursery-mib` (§SH34, Dnene198); P3 is done (§SH35): native's list of passes takes 49.8 s against the binary's 42.5 s and node's 155.1 s; P4 is surveyed (§SH36), and its five questions decided as Dnene199–Dnene203 (§SH37); step 1 pins the binary's syntax errors, 368 cases reaching 290 of the 314 constructors, every one the parser can reach, and 89% of the renderer's alternatives (§SH38, Dnene204); step 2 is surveyed and the front's parser is a copy of its own (§SH39, Dnene205); canonicalize and numbering in Geng give the binary's dump byte for byte on the corpus, every standard package and puritty, 1,343 modules (§SH40); step 4, the constraint in Geng, is the binary's byte for byte, and solved by `Geng.Solve` to the binary's text, on 1,215 modules (§SH41); step 5 measures the front (§SH42): natively it is the binary's speed or better but on puritty's `Main`, whose solve lost 9.6 s to Dnene195's interning keys (bisected); Core types are interned without a string, and the native solve of `Main` takes 18.4 to 19.0 s again of 24.5 (§SH43); step 3 is surveyed (§SH44): the binary's lowering costs it 5.7 s on `Main` and the rest nearly nothing, and counted with the Core types it leaves lazy, the binary's solve of `Main` is 22.6 s, so the native front is faster there too; the resolve, the checks and the lowering are in Geng and the binary's byte for byte on 1,199 resolves and 1,175 lowerings, puritty's `Main` among them, and natively the front is faster than the binary on the standard packages and puritty, `Main` 25.0 s against 27.9 s (§SH45); step 4 is surveyed (§SH46): the instance closure is 19.2 of the 31.7 MB of interfaces a build of `compiler/` reads, Geng decodes them at 67 MB/s natively, and the cache gate and the interface dump are its oracles; its five questions are decided as Dnene206–Dnene210 (§SH47); a module's interface is made in Geng, the binary's byte for byte on 1,176 modules, on node and natively (§SH48); SHA-256 and the fingerprints are in Geng, 769 of 769 the binary's cache names and `d.dat`s, hashing 13 MB/s on node and 280 MB/s natively (§SH49); the module graph and the project cache are in Geng, 948 of 948 modules the binary's Core and interface and 1,057 of 1,057 later builds recompiling what the binary did, the record protobuf (§SH50, Dnene211); the dependencies are built in Geng into a cache of a directory per package (§SH51, Dnene212), 1,812 of 1,812 dependency modules the binary's Core and 4,874 of 4,874 dependency interfaces the binary's; cold and warm builds measured (§SH52): warm, natively the builder takes 0.29 s for `compiler/` and 0.27 s for puritty against the binary's 0.77 s and 0.61 s, cold 7.65 s and 38.5 s against 6.17 s and 27.6 s; step 4 is done; step 5 is surveyed (§SH53): the reject cases reach 31% of `Error/Type`'s alternatives and 54% of `Type/Error`'s, and the front's parser cannot give the Haskell's syntax errors without its error type remade; five questions for Gilbert; the first decided, the parser is the Haskell's `Parse/` ported, its errors the binary's constructors on 366 of the 368 syntax cases (the other two the crawl's), every bench the binary's again, and it parses faster than the copy it replaced (§SH54, Dnene213); the other four questions are decided as Dnene214–Dnene217 (§SH55); step 5.1's 125 reject cases take the reports' alternatives reached from 31% to 75% of `Error/Type`'s and 54% to 88% of `Type/Error`'s, and what no program reaches is listed with why (§SH56); the document is in Geng, `prettyprinter`'s layout made strict, the Haskell library's in all four renderings of 20,000 random documents, on node and natively (§SH57); the reports' frame, their helpers and the imports' reports are in Geng, the binary's plain, colored and as JSON on the 6 reject cases of the imports, (§SH58); the syntax errors' reports are generated from the Haskell's, the binary's on all 395 syntax cases and on 19,620 of 19,620 errors made for every constructor, with 277 compile cases left (§SH59); the generator infers types, canonicalize's reports are generated from the Haskell's, the binary's on the 126 builds canonicalize refuses and on 6,420 of 6,420 errors made for every constructor, with 151 compile cases left (§SH60); the type errors' reports are generated too, their diff ported by hand, the binary's on the 119 builds the solver refuses and on 12,000 of 12,000 random type errors over three seeds, with 32 compile cases left (§SH61); the reports of the instances, patterns, literals, `main` and capabilities are generated too, the binary's on those 32 builds and on 9,000 of 9,000 random errors over three seeds, so every error of a module has its report (§SH62); the builder's own errors, the refusals of a dependency and the lines of a build's progress are in Geng, what the binary prints on the 713 reject cases and 58 projects made for the rest, plain, colored, as JSON and on a second build (§SH63, Dnene218); the three texts that found wrong are right in both compilers (§SH64, Dnene219); a false alarm of the collector's stress check is gone (§SH65); a race in GHC's `makeStableName` crashed the binary, and it is called by one thread at a time (§SH66, Dnene220); step 5 is measured and done (§SH67): the reports take the native program from 5.9 to 8.3 MB and cost a build nothing that shows, a refused build of `compiler/` takes 0.35 s natively against the binary's 0.79 s, and the lock costs nothing measured. Step 6, `docs.json` and the package commands, is surveyed (§SH68): about 2,900 lines, with cases missing for much of it, and four faults found in what they answer, a lost instance called a PATCH the worst; the questions are decided and the faults fixed in the binary, with 24 cases (§SH69, Dnene221–Dnene224). `docs.json` and the version comparison are in Geng (§SH70), the binary's byte for byte on every standard package and fixture and on 60,000 random pairs, on node and natively; the package commands are in Geng (§SH71), the binary's on 211 of 211 commands, on node and natively, and step 6 is done; step 7, the cut, is surveyed (§SH72) and its questions decided (Dnene226–Dnene229); its first step, `geng make` through the front in Geng behind `GENG_FRONT=geng`, is in (§SH73): every gate that builds passes with it, a warm build is no slower and a cold `compiler/` takes 13 s more on node; its second, the documentation and the package commands, is in too (§SH74, Dnene230); of its third, what the gates need, the front reads a stage it is given (§SH75), `scaling` counts it natively and `simulation` runs it (§SH76), and the third step is done; an accessor of a function field is right in both compilers, and what the solver and lowering take to be impossible is refused (§SH77); the cut is in, the front in Geng is the default and the binary only the oracle (§SH78); `main` at `4490af3c2` is merged and its changes to the front ported (§SH79); P5, the native host and the end of the Haskell, is surveyed (§SH80) and its questions decided (Dnene232–Dnene237); its first step, what only node's build has in a directory of its own, is in (§SH81), and its second, the native host, is begun, with node's `FileSystem` (§SH82); `WebStream` is not ported but left behind, and gzip is a standard package, `compression`, which packs too (§SH83, §SH84, Dnene238, Dnene239); `main` at `0b9e1387c`, 0.2.0, is merged and its changes to the Haskell ported (§SH92); `proofs`, the lemmas, is merged and ported the same way (§SH93); the Haskell compiler and what compared with it are removed, and P5 is done (§SH94).**
The work is on the branch `compiler`, in this repository and in any sibling
that needs a commit for it, so that `main` stays ready for a 0.1.1 (Gilbert,
2026-12-18).

This is the item D797 deferred ("the self-hosted front end is ported after
both"). Both are done: refinement types (`m4-refine.md`) and the difficult
native application (puritty, `m4-puritty.md`), followed by the Story Point
Saloon on the BEAM and in the browser. DESIGN §5's M4 is "self-host the
frontend, incrementally, gated on byte-identical Core against the Haskell
frontend per phase." This survey works out what that takes, against the
tree as it is after 0.1.0.

**Gilbert's constraint (2026-12-18): the bootstrap is a released compiler.**
An installed 0.1.0 compiles the Geng compiler in this workspace. The Haskell
in this tree is never the bootstrap: it stays only as the oracle until it is
removed. §SH7 works out what follows from that.

A word on names. In this tree the "front end" is the Geng command-line
program (`compiler/src`, built as `compiler/app`), and the "backend" is the
Haskell binary (`compiler/geng`), which does the parsing, the type checking,
the lowering, the passes and the JavaScript. That is the opposite of the
usual sense. DESIGN §5's "self-host the frontend" means porting the Haskell
binary. In this document, **the port** means that, and **the compiler in Geng**
means the result: one Geng program that does everything `geng` does today.

## SH1 · What is Geng already

Line counts by `wc -l`, sources only, tests left out.

| piece | where | lines | what the port gets from it |
|---|---|---:|---|
| the command line | `compiler/src`, `compiler/cli` | 37,218 | everything outside the binary: packages, resolution, git, `geng doc`, `help`, `test`, `profile`, protobuf generation. It builds the binary's JSON command (`Compiler/Backend.geng:273`) |
| the parser and the Source AST | `std/compiler` | 13,405 (5,748 of them generated letter tables) | a full parser with positions, literal text as written, and doc comments. It is held to the Haskell parser by `harness/fmt.py` (D86), which requires byte-identical Core after formatting |
| the formatter | `std/format/src` | 29,819 | not on the compile path |
| Core: model, codec, writer, linker | `internal/core-wire` | 9,716 | `Geng.Core`, a reader and a writer byte-identical with the Haskell writer (D381, the `wire` gate), and `Link` (899 lines, a port of part of `Core/Program.hs`) |
| BEAM backend | `internal/beam-backend` | 7,421 | reads Core after the passes |
| C backend | `internal/c-backend` | 10,930 | reads Core after the passes |
| refinement checker | `internal/refine`, `internal/sat` | 26,535 | reads Core as lowered (D797, D798) |
| ownership checker | `internal/own` | 7,138 | reads Core as lowered |

`compiler/app` already compiles about 140,000 lines of Geng: the command
line, the formatter's library, both backends, the checkers and `core`. It is
the largest Geng program there is, and the binary builds it in 31 s (§SH5).

The two backends and the checkers run on node, in a worker thread with a
1 GiB stack (`Terminal/BackendWorker.geng`). No part of the compiler runs
natively in a release. Native builds of it exist only as benchmarks
(`bench/native-self`, `bench/native-fmt`).

## SH2 · What is left in Haskell

`compiler/compiler/src` is 78,749 lines, `compiler/builder/src` 8,407 and
`compiler/terminal` 1,591. Here is what is left, grouped by the phase of §SH8
that would port it:

| phase | Haskell | lines | notes |
|---|---|---:|---|
| P2 · JavaScript | `Generate/` (CoreJS, Prim, Extern, Simulation, JavaScript builder, source maps, Html, Node), `Gren/Kernel.hs` | 6,437 + 293 | reads Core after the passes, as the BEAM and C backends do |
| P3 · Core passes | `Core/Pass/*` (Specialize, FoldSpec, Transient, ArrayTransient, Mono, Inline, Float, FloatIn, Mutual, Case, TailCall, InPlace, Quad), `Core/Pass.hs`, `Erase`, `Lint`, `Prim`, `Program` (the rest of `link`), `Target`, `Order`, `Writes`, `Refs`, `Affine`, `Whole` | about 15,500 | `Core/Pass/*` alone is 12,339. Pass order is `Core/Pass.hs:219` |
| P4 · the front | Canonicalize (7,867), Type (6,540), `Type/Resolve` (1,227, in Type's count), Nitpick (779), `Core/Lower` (2,517), `Optimize/DecisionTree` (476), `Gren/` interfaces, docs, modules, packages (3,296 besides Kernel), Reporting (14,110), Json (1,175), `Compile.hs` (473), the builder (8,407), the terminal (1,591) | about 46,000 | Reporting is the largest single piece: `Error/Syntax` 6,720, `Error/Canonicalize` 2,324, `Error/Type` 2,113, and the builder's `Exit` 1,873 more |
| nothing to port | `Parse/` (10,667), `Core/Wire*` (3,001), `AST/` (1,730, rewritten as each phase needs it), `Core/Pretty`, `Dump`, `Stage` (debug output and the stage cut) | | already Geng, or scaffolding that goes away |

**The size of the result, estimated.** The pieces already ported came out at
1.1 to 1.35 times their Haskell: the parser without its tables is 4,921 lines
of Haskell and 5,308 of Geng, the Core codec 2,610 and 3,512, and `link` 687
and 899. So about 68,000 lines of Haskell to port becomes about 75,000 to
90,000 lines of Geng. The compiler in Geng would then be about 230,000 lines
with what it already holds: one and a half times what the binary compiles
in 31 s today.

## SH3 · The oracles that already exist

Every phase is held to output the Haskell already produces and the harness
already compares.

| oracle | what it pins | where |
|---|---|---|
| `core-golden` | Core for 264 accept cases at four stages: lowered (`accept/`), after the JavaScript passes (`passed/`), after the native passes (`mono/`), and linked (`link/`) | `harness/core-golden/` |
| `geng-hs-staged` | one build as four processes exchanging Core files, one of them Geng: the stage cut from `m2-seam.md` §DS3 | `harness/README.md`, `Core/Stage.hs` |
| `run` | every corpus case's output on every target, JavaScript among them | `harness/run.py` |
| reject cases | 170 cases, each refused with exactly the text in its `expected.txt` | `corpus/reject/` |
| `docs` | `docs.json` for every standard package, and `geng doc` | `harness/docs.py` |
| `cache` | every case built twice gives the same bytes | `harness/cache.py` |
| `refine`, `own` | the checkers' reports, from Core as lowered | already Geng |

What no oracle covers yet:

- **Syntax errors.** Of the 170 reject cases, about a dozen are refused by
  the parser (`UNEXPECTED SYMBOL` 2, `MISPLACED ATTRIBUTE` 5,
  `UNFINISHED PARENTHESES` 1, `WEIRD NUMBER` 1, `UNEXPECTED NAME` 1,
  `DIRECTION CONTROL CHARACTER` 2). `Reporting/Error/Syntax.hs` is 6,720
  lines. The Geng parser reports dead ends (`Compiler/Parse/Module.geng:646`)
  and has none of those messages.
- **Interfaces.** `.greni` and the dependency cache's `.dat` are
  `Data.Binary` (the builder, `Build.hs:805`, `Details.hs:560`). A Geng
  compiler cannot write those bytes and should not try. No gate compares them.
- **The JavaScript as text.** `run` compares what a program does, not the
  bytes `CoreJS` writes. `cache` checks that the same compiler writes the
  same bytes twice, not that two compilers agree.

## SH4 · What the Haskell leans on that Geng does not have

**Mutable state in the type checker.** The checker is impure in every part:

- `Type/UnionFind.hs:42` is a `Point` holding an `IORef`, with weight,
  descriptor and a global counter.
- `Type/Solve.hs` keeps its rank pools in an `IOVector` and its
  closed-alias cache (Dgmk41) in an `IORef`.
- `Unify` is a CPS monad over `IO`.
- `Compile.hs:156` hides all of it behind `unsafePerformIO`.

`ffi.md` §F6 already answered how Geng does this: union-find on `core`'s
transient (`Array.Builder`), threaded linearly. That is O(1) `get` and `set`
on JavaScript and natively, with path compression, and with no new
mechanism. The fallback is a mutable array from the FFI, used only if a
measurement calls for it. §F6 also rules out a compiler hosted on the BEAM,
where the transient is O(log n). What §F6 did not have is a measurement.
`m4-compiler-ram.md` §CR2 has the size it must hold: before Dgmk41, puritty's
`Main` had about 12 million unification variables live. Dgmk41 cut the live
data to about a third, and §CR8 has the build's peak at 2.2 to 3.2 GB.

**Global interning.** `Core/AST.hs:313` hash-conses every Core type into a
global `IORef` table (`intern`), and the passes compare types by its ids.
`Erase` and `Specialize` keep global memo tables of the same kind. In Geng,
the table is a value the passes thread through, or ids are replaced by
structural keys. `core-wire`'s writer already rebuilds the wire's interned
tables from content (D381), so the bytes do not depend on which is chosen.

**Parallelism.** The builder starts one thread per module and per package,
which wait on each other's `MVar`s (`Build.hs:110`, `Details.hs:978`), and the
binary runs with `-N`. A Geng program has one thread on node and one natively
(`concurrency-native.md`). Measured in §SH5: the build loses 25% on one core.

**Compact strings.** `Data.Name` and `Data.Utf8` are `ByteArray#` (imported
in 103 and 25 files). In Geng these are `String`, whose comparisons and
hashing cost what they cost on the host.

**Pretty printing.** Reporting is written over `prettyprinter` and
`ansi-wl-pprint` (`Reporting/Doc.hs`). The command line already has a
printer of its own (`compiler/cli`), and the formatter has one.

## SH5 · Measured: the bar the compiler in Geng has to meet

These are `compiler/app`'s sources built cold, in a copy of the tree, with
their own `GENG_HOME` and `.geng`, under `systemd-run MemoryMax=24G`,
`/usr/bin/time -v`, node 22.22.3 from the devbox, and the binary and `app`
as built on 2026-12-17.

| build | wall | user CPU | peak RSS |
|---|---:|---:|---:|
| cold, 16 cores (two runs) | 31.0, 30.8 s | 51.0, 51.1 s | 1.35, 1.38 GB |
| cold, one core (`taskset -c 3`, two runs) | 41.5, 38.4 s | 39.4 s | 1.32, 1.29 GB |
| nothing changed | 12.0 s | | 1.41 GB |

- **The Haskell binary's share:** 31.2 s of CPU out of 51.1 (a `GENG_BIN`
  wrapper timed it). Its wall time is the whole build's, since it waits
  through the refinement handshake. The other 20 s of CPU is node: the
  command line, and the refinement and ownership checkers on Core.
- **The binary's peak RSS is the build's** (1.37 GB).
- **What `-N` buys:** 25% on this program. One core, which is what the
  compiler in Geng would have, costs 7 to 10 s on a 31 s build.
- **Geng on node against Geng natively, on compiler code**
  (`bench/native-self`, the C backend compiling its own 91-file stage to
  18.3 MB of C, best of three, run today): 655 ms natively under clang,
  689 ms under gcc, 2,446 ms on node. That is 3.7 times faster natively.
  `m3-memory.md` records `geng fmt --check` at 1.30 s natively against 4.19
  on node.
- **puritty's `Main`, the largest module there is:** 2.2 to 3.2 GB peak and
  120 to 150 s for the build (`m4-compiler-ram.md` §CR8). Most of that is
  the type checker on one module.

Each output was compared: the two 16-core builds, the two one-core builds and
the warm build all agree byte for byte. `compiler/app` itself differs from
them, since it was built before the ten commits to the front end since
2026-12-17 20:02.

What is **not** measured, since it needs code that does not exist: how fast a
solver written in Geng is. That is the main risk named in DESIGN §5, and P1
in §SH8 exists to measure it first.

## SH6 · Which runtime the compiler in Geng runs on

The command line is `runtime = "node"`. It reads files, starts git, `erlc`
and the C compiler, and serves `geng package preview` through `node`'s APIs.
The compiler in Geng could:

- **Stay on node.** This is how everything Geng in the compiler runs today.
  It is one process, the backends' worker thread with its large stack stays,
  and nothing new is needed. The cost is §SH5's factor of 3.7.
- **Run natively.** That is 3.7 times faster on compiler code by today's
  measurement, enough to beat what the binary's 16 cores buy. Natively is
  also where `native-faster-than-node` (Gilbert's goal) is measured. The
  cost: the command line moves from `node`'s APIs to `os`'s, every
  release's binary is built by the C backend for each platform it ships
  for, and the deep recursion the worker's 1 GiB stack was made for has to
  fit native stacks.

The code that compiles is portable either way: the parser, the checkers,
`core-wire` and the backends are `runtime = "any"`, and the port would be
too. Only the command line is tied to a host. So the choice can wait until
the port is done, as long as every phase is benchmarked on both, as
`bench/native-self` does for the C backend.

## SH7 · Bootstrapping with 0.1.0

**The stages.** These are the usual three, with a fixed point at the end:

1. **Stage 0** is an installed 0.1.0: its `geng`, its standard library and its
   Haskell binary, as the binary tarball installs them. It is pinned by
   version and by the tarball's SHA-256, and kept outside the tree.
2. **Stage 1** is the compiler in Geng, built by stage 0.
3. **Stage 2** is the same sources, built by stage 1.
4. **Stage 3** is built by stage 2, and must be stage 2 byte for byte. The
   front end's build already does this (`build_front_end.sh`'s second build,
   Dgmk100); here it becomes the gate's.

While the port is partway, stage 1 is the command line plus whichever phases
are Geng, and it still runs the in-tree Haskell binary for the rest
(`GENG_BIN`). That binary is then the oracle and the unported part, and never
what compiles the compiler.

**What follows:**

- **The compiler's sources are written in 0.1.0's language.** A feature added
  on the branch cannot be used by the compiler until a stage 0 that has it is
  pinned. This is the register's "pinned bootstrap compiler" item
  (`open-items.md`, Dnene64): "a bootstrap release the compiler's and `core`'s
  sources are held to by a gate, moved past a feature before the compiler
  uses it." 0.1.0 is that release.
- **Which standard library stage 1 is built against** is open (§SH9 Q3). If
  it is stage 0's own, stage 1 needs nothing the branch adds to `std/`, and
  `std/` can change freely. If it is the workspace's, every `core` change on
  the branch has to compile under 0.1.0's binary: no new primitive, no new
  wire field. That is Dnene64's problem again, which the front end's
  bootstrap build already works around with `GENG_BOOTSTRAP`.
- **`main` keeps moving.** 0.1.x fixes land on `main` and are merged into
  `compiler`. A fix to the Haskell then has to be ported too, so every such
  fix should arrive with a corpus case, which the oracle then holds the port
  to.
- **Stage 0 before the tag.** `v0.1.0` is not tagged yet (§RL21.9: "nothing
  is tagged yet"), and no 0.1.0 is installed on gmktec7. Until nene publishes
  it, a binary tarball built from `main` by `release/bin-tarball.sh` can stand
  in, pinned by its hash and replaced by the release's tarball when there is
  one (§SH9 Q5).
- **The end.** When the last phase lands, the Haskell, `gren.cabal`, GHC in
  the devbox and the source tarball's build of the binary all go. The next
  release is the first built by a Geng compiler, and the release after it
  pins that one as its stage 0.

## SH8 · The phases

Each phase replaces one piece of the Haskell with Geng and is done when that
piece's oracle agrees. Throughout, the corpus passes on every target, since
the Haskell runs the rest.

| phase | what moves to Geng | its oracle | done when |
|---|---|---|---|
| **P0 · stage 0** | nothing. `compiler/app` is built by an installed 0.1.0 instead of the in-tree binary, and the stage 1 → 2 → 3 fixed point becomes a gate | byte-identical stage 2 and 3 | the gates pass with `app` built this way |
| **P1 · the solver, measured** | `Type/UnionFind`, `Unify`, `Solve`, `Occurs`, `Instantiate`, on the transient | the annotations and node types the Haskell writes (`GENG_DUMP_TYPES`), from the same constraints. The constraints come from a dump the Haskell writes for this phase only | it agrees on the corpus and `core`, and puritty's `Main` has been timed and its memory measured, on node and natively. **This is a decision point:** if it is far behind, §F6's fallback is taken, or the plan is looked at again, before anything else is ported |
| **P2 · JavaScript** | `Generate/` and the kernel's chunks, reading Core after the passes as the BEAM and C backends do | `run` on every JavaScript target, and the generated JavaScript compared byte for byte with the Haskell's over the corpus (a new check) | node and browser builds stop the binary at `passed`, as native and BEAM builds do |
| **P3 · the passes** | `Core/Pass/*`, `Erase`, the rest of `link`, the type table | `core-golden`'s `passed/`, `mono/` and `link/` | every build stops the binary at Core as lowered, where the refinement cut already stops it |
| **P4 · the front** | canonicalize, constraints, instance resolution, nitpick, lowering, interfaces, `docs.json`, the builder, Reporting, the JSON command | `core-golden`'s `accept/`, the reject cases' text, `docs`, `cache` | the binary is no longer started |
| **P5 · the Haskell goes** | nothing is left | everything, with no binary in the tree | `compiler/compiler`, `builder`, `terminal` and GHC are removed (done, §SH94) |

**Why this order.** P1 puts the risk DESIGN §5 named ("the performance floor
of the whole compiler") ahead of the work that depends on it. P1 costs about
6,500 lines, plus a dump that is thrown away. After that, the order runs from
the back to the front, and each phase moves the binary's last stage one cut
earlier, along cuts it already has (`GENG_STAGE_WRITE=passed`, the
refinement cut). That way the Haskell runs only one contiguous prefix at
every step, and no intermediate AST other than Core has to be written for
another process. The alternative, from the front to the back, would need
`Can.Module` and the solved types serialized to cross from Geng back into
Haskell. P4 is the largest phase, and it can be broken up internally by
module type (as P1 stands alone), but it lands as one cut, since the first
thing it can be checked against is Core as lowered.

**Things P4 has to decide when it gets there:**

- **The interface format.** `Data.Binary` cannot be kept. The candidate is a
  `.proto` schema compiled by `geng generate protobuf`, as Core's is.
- **Parallel builds.** With one thread, the 25% from §SH5 either goes, or
  comes back by running modules or packages in separate processes, as
  `Terminal/BackendWorker` already runs workers.
- **Syntax errors** (§SH9 Q2).

## SH9 · Questions for Gilbert

1. **Is P1, the solver measured first, worth its throwaway dump?** Leaning:
   yes. It is the one place DESIGN §5 and §F6 both expect trouble, and
   finding it after P2 and P3 would mean 22,000 lines ported before the
   answer.
2. **Do errors have to match the Haskell's text byte for byte?** The reject
   cases make that the bar, and it is what makes P4 checkable. But
   `Error/Syntax.hs`'s 6,720 lines of messages are covered by about a dozen
   cases, and the Geng parser has none of them. Leaning: byte for byte
   everywhere, with corpus cases added first to pin the Haskell's syntax
   messages, so the port has something to agree with. Improving messages
   waits until the Haskell is gone.
3. **Is stage 1 built against stage 0's standard library or the
   workspace's?** Leaning: stage 0's. Then the branch's `std/` is free to
   change, and only stage 2 onward reads it. The cost is that the compiler
   cannot use a new `core` function until stage 0 moves past it.
4. **Which host, node or native, and when is that decided?** Leaning: keep
   node through P4, measure every phase both ways as `bench/native-self`
   does, and decide at P5 on those numbers. The 3.7 times measured today
   argues for native. The move of the command line to `os` is a piece of
   work of its own.
5. **Stage 0 before `v0.1.0` is published:** a binary tarball from `main`
   built here and pinned by hash, swapped for the release's when nene
   publishes it? Leaning: yes, so P0 need not wait.
6. **Byte-identical JavaScript in P2,** a comparison no gate makes today?
   Leaning: yes. `run` alone would let a difference through that no case
   happens to observe. A text diff over the corpus's JavaScript is cheap.

## SH10 · Decided (Gilbert, 2026-12-18)

Gilbert took all six leanings of §SH9:

- **Dgmk101 · The solver is ported and measured first (P1)**, with a
  constraint dump the Haskell writes for that phase only. The measurement on
  puritty's `Main`, on node and natively, is a decision point before P2.
- **Dgmk102 · Errors match the Haskell's text byte for byte** through P4.
  Before the front is ported, corpus cases pin the Haskell's syntax messages,
  which about a dozen reject cases cover today. Better messages wait until the
  Haskell is gone.
- **Dgmk103 · Stage 1 is built against stage 0's own standard library.** The
  branch's `std/` is read from stage 2 on, so the compiler uses a new `core`
  function only after a stage 0 that has it is pinned.
- **Dgmk104 · The compiler in Geng runs on node through P4**, every phase is
  benchmarked on node and natively as `bench/native-self` is, and the host is
  chosen at P5 on those numbers. *The host is native at the end, Dnene187 (§SH12).*
- **Dgmk105 · Stage 0, until `v0.1.0` is published, is a binary tarball built
  here from `main`**, pinned by its SHA-256, and replaced by the release's
  tarball when nene publishes it. *Spent before it was used: `v0.1.0` was
  published before P0 began, and stage 0 is the release's tarball (§SH11).*
- **Dgmk106 · P2 compares the generated JavaScript byte for byte** with the
  Haskell's over the corpus, beside `run`.

**What stage 0 is.** It is the binary tarball unpacked, as
`release/tree/build.sh install` lays it out: `bin/geng` (a shell wrapper
running node on `lib/geng/bin/geng.js`), `geng.js` (the 0.1.0 command line,
`compiler/app`), `geng-backend` (the 0.1.0 Haskell binary, stripped),
`lib/geng/std/` (0.1.0's standard library), and `help/`, `VERSION`,
`SOURCES` and the licences. Node, `erlc` and the C compiler are the
machine's. Stage 0 holds a Haskell binary, but a released, frozen one:
building with it needs no GHC and none of this tree's Haskell. After P5,
the first release built by the compiler in Geng becomes stage 0, and the
bootstrap holds no Haskell at all. The wrapper takes `GENG_BIN` and
`GENG_STD` from the environment, and the gates set both. So P0 runs stage 0
with them cleared, or the workspace's binary and `std/` would be doing the
compiling.

## SH11 · P0: stage 0 builds the compiler (2026-12-19, on nene)

**Dnene185 · Stage 0 is the published `v0.1.0` binary tarball, pinned in
`compiler/stage0.env` by the tarball's SHA-256 and by a hash of the tree it
unpacks to; `build_front_end.sh` builds stage 1 with it, and the gate
`stage0` holds the cold build's stage 3 to stage 2 byte for byte.**

**The pin.** `geng-0.1.0-linux-x64.tar.xz` hashes to
`636d2deace6e75271945f36734cf4e2e3349683adde75f5d22a87a7bd3aa8128`, which is
the line for it in the release's own `SHA256SUMS` (read with `gh release
download`). An install keeps the tree and not the tarball, so the pin also
holds a hash of the tree, `scripts/stage0.sh tree-hash`: every file's path and
mode, then every file's contents, each in a fixed order. The tarball unpacked
afresh and the `/opt/geng-0.1.0` Gilbert unpacked give the same
`b1c2bee2a404259e…`. Stage 0 lives outside the tree, at `$GENG_STAGE0` or
`/opt/geng-<version>`, and `scripts/stage0.sh install TARBALL DIR` puts it
there after checking the tarball's hash.

`scripts/stage0.sh fetch [DIR]` (2026-12-29) downloads the pinned tarball from
its GitHub release first, checks both hashes, and does nothing when DIR has
the pinned tree already. The nightly machine installs its stage 0 so.

**The build.** `compiler/build_front_end.sh` had made its first build with
the previous `app`, unchecked under `GENG_BOOTSTRAP`, or with `bootstrap.js`.
On this branch the first build is stage 0's, with `GENG_BIN`, `GENG_STD`,
`GENG_HELP` and `GENG_BOOTSTRAP` cleared so that 0.1.0's own backend and
standard library compile it (Dgmk103). That is stage 1, and stage 1 builds
stage 2, `app.new`, with the tree's backend and `std/` and every check;
stage 2 builds stage 3 as before, and the two must agree before `app` is
replaced. Stage 1 is compiled from the branch's own checkers, so it reads the
Core the tree's backend writes, and the `GENG_BOOTSTRAP` that Dnene64 needed
for an old `app` reading newer Core is not needed here. The build refuses
when stage 0 is missing or is not the pinned tree, and says how to install
it. `GENG_STAGE0=none` keeps the old first build, and `release/tree/build.sh`
sets it: a source tarball has no stage 0.

**The cache.** Stage 0's builds and the tree's share no compiled artifacts:
the backend keys its cache by its own executable's path, size and
modification time (`Directories.artifactKey`), and stage 0's binary is not
the tree's.

**The gate.** `harness/stage0.py` (`harness/README.md`) copies the
compiler's sources, `std/` and `internal/` into a work directory, and makes
stages 1, 2 and 3 there, each with an empty `.geng/` and an empty
`GENG_HOME`, so that no stage reads what another cached and the tree's
`compiler/.geng` and `compiler/app` are never touched. It holds stage 3 to
stage 2 byte for byte, and prints, without holding it, whether stage 1 is
stage 2 too. It fails with a stage 0 that is not the pinned tree (checked
against an unpacked copy with `VERSION` edited).

**Measured** on nene, node 22.22.3, each build cold:

| stage | built by | wall | peak RSS |
|---|---|---|---|
| 1 | Geng 0.1.0 | 21.4 s | 1.38 GiB |
| 2 | stage 1 | 20.8 s | 1.40 GiB |
| 3 | stage 2 | 21.0 s | 1.39 GiB |

All three are the same bytes,
`2b34326e148314629718303723a9fb8d13059e9ffd76a8ba7cfbc4070198babc`, which is
also the `compiler/app` the tree had before P0. That is expected: nothing in
`compiler/`, `std/` or `internal/` has changed since `v0.1.0`, so the branch's
backend and standard library compile the compiler as the release's do. Stage
1 will stop being stage 2 when the branch's backend or `std/` changes what
they generate; stage 2 must still be stage 3.

**What this fixes for the port.** The compiler's sources are now held, by
every build and by the gate, to what Geng 0.1.0 compiles with its own
standard library: the sources cannot use a language feature, a `core`
function or a standard package added on the branch until a later release is
pinned as stage 0 (§SH7, Dgmk103). The register's pinned-bootstrap item is
this, and is closed.

**Not done in P0.** gmktec7 has no stage 0 installed, so its `stage0` gate,
and its `devbox run build`, fail until `scripts/stage0.sh install` is run
there. Stage 0 is a Linux x64 tarball; other platforms need their own pin
when the compiler is built on them.

## SH12 · P1: the solver in Geng, measured (2026-12-19, on nene)

**Dnene186 · P1's oracle is a constraint dump and a text: under
`GENG_DUMP_SOLVE=DIR` the Haskell writes each module's constraint, before
the solve, as `schema/geng/solve/v1.proto`'s `Dump`, and the result as one
line an entry; `internal/solve`, the solver ported to Geng, reads the first
and must write the second byte for byte. `bench/solve/run.py` holds that over
the corpus and the standard packages, on node and natively. It is a bench,
not a gate, and the hook goes when P4 ports `Type.Constrain`.**

**The dump.** `compiler/src/Type/SolveDump.hs`, called from
`Compile.typeCheck` only when the variable is set. The tables are flat and
each entry names only entries before it: strings and modules (counted from 1,
0 for none), variables (each written where it is first met, with its content
then, which is always a variable the generator made: a structure or a rank
there is the hook's error), solver types, canonical types and constraints,
the last the root. A constraint writes an alias with its whole expansion at
every mention, so the encoder shares: a type value it has met, by its
`StableName`, gets its index back, and an entry whose bytes equal one already
written is that one. Without it puritty's `Main` took more than 40 GB and was
killed; with it `Main`'s dump is 3.7 MB, and `core`'s 55 modules went from
8.0 to 6.7 MB.

**The text.** `annotation`, `node`, `core`, `default` and `literal` lines,
each map in key order, or `error` lines in the order the solver reports them
(`SolveDump.renderResult` and `Geng.Solve.Render` say the forms). Every type
is written in full. That is gigabytes for puritty's `Main`, whose node types
hold `Model`'s expansion thousands of times, so `GENG_DUMP_SOLVE_BRIEF`
writes a filled alias without its body and an aliased Core record by its
alias alone; the corpus is compared in full, puritty brief.
`GENG_DUMP_SOLVE_TIMES` writes neither file, only each module's
`.solve.ns`: the solve, with the result's maps forced as far as their sizes,
by the monotonic clock. The dump costs the Haskell's solve its speed: with
it, `Main`'s solve took 172.8 s, in a build of 17.7 GB, against 14.1 s
without, so every Haskell time below is from a build with only the times.

**The port**, `internal/solve`: 6,195 lines of Geng beside the 3,760 that
`v1.proto` generates:

- `UnionFind`: the store is two builders, five `Int`s a point (link, weight
  and the shared bit, rank, mark, copy) and the contents; `find` is pure and
  `union` compresses both paths, keeping the heavier root and the first on a
  tie, as the Haskell does.
- `Unify`: the Haskell's continuations become a state and whether the step
  succeeded. A failure answers the state the Haskell's error continuation is
  handed, from inside the failing step, and `unifyArgs` and the record fields
  go on with it as the Haskell's do.
- `Solve`: the pools are vectors with an identity. `solveLet` grows the
  vector with `MVector.grow`, a copy, and goes on with it while its caller
  keeps the old one; a pool written after that through one is not seen
  through the other, and the port writes where the Haskell would. The
  closed-alias cache (Dgmk41) is a `Dict` keyed by the alias and its
  arguments written as a string.
- `Names`: the naming walks, error types, annotations and node types. The
  Haskell hands `varNames` a function that registers a name; here it is a
  small type, so the store stays in first-order functions.
- Names compare as `String`s. The Haskell compares bytes, which is code
  point order, and on JavaScript a `String` compares by UTF-16 units; the two
  differ only between a character past U+FFFF and one from U+E000 to U+FFFF,
  which no name has.

**What agreed**, every module byte for byte, on node and natively:

| what | modules |
|---|---:|
| the corpus's accept and reject cases, and the standard packages they compile (in full) | 653 |
| puritty's `app/linux` (brief) | 93 |
| puritty's packages, `vt`, `os`, `core` and the rest (brief) | 174 |

The corpus's errors are 27 `bad-expr`, 2 `too-general` and an `infinite`; no
`bad-pattern` reached the solver. It agreed the first time the drivers ran,
over the first 60 modules, and every difference since was in a driver, not
the solver.

**Measured.** nene, node 22.22.3, the native driver under the devbox's
clang; Geng's times are the drivers' own clocks around the solve, the best
of five for `core`; puritty's are one run each; peak RSS from
`/usr/bin/time -v`.

| solve | Haskell | Geng native | Geng node |
|---|---:|---:|---:|
| `core`, 55 modules | 157 ms | 104 ms | 336 ms |
| puritty `Main` | 14.1 s | 14.6 s | 69.1 s |
| puritty's 93 app modules | 20.6 s | 16.7 s | 58.1 s |
| peak RSS, `Main` | 10.8 GB, the whole build | 8.8 GB | 17.2 GB |

Decoding the dump and writing the text are not in these times (on `Main`,
128 and 153 ms natively). The Haskell's peak is its process in a parallel
build of all 93 modules (84 s wall), which `m4-compiler-ram.md` §CR8 had at
2.5 to 3.2 GB on gmktec7; this is what nene measured.

**What the measurement found besides.**

- **Node needs a larger heap.** Node's default old space of about 4 GB is
  not enough for `Main`: the driver died at 4.3 GB until it was given
  `--max-old-space-size=32768`. The compiler in Geng on node needs the flag,
  and a bound to go with it.
- **And a large stack.** `accept/append-chain-4000` unifies a type 4,000
  deep, recursively as the Haskell does, which overflows node's default stack;
  `run.py` gives the node driver 1 GiB, as D645's worker has. Natively the
  default stack was enough.
- **Node is 4.7 times native** on `Main` and 3.2 on `core`, near the 3.7 of
  `bench/native-self` (§SH5).

**The decision point** (Dgmk101). The solver in Geng, natively, is the
Haskell's speed on the largest module there is and faster over a program,
in less memory than the Haskell's build process; on node it is about five times slower and twice the memory.
The fallback is not needed. What the numbers bear on is Dgmk104: through P4
the compiler in Geng runs on node, where puritty's `Main` would take about a
minute more to solve, so P5's choice of host has its first number, and it
says native. That is Gilbert's to weigh; nothing in P2 depends on it.

**Dnene187 · The compiler in Geng ends native; until then it runs on node,
as Dgmk104 has it (Gilbert, 2026-12-19: when the cutover lands does not
matter to him, the end is a native compiler, and the way there was left to
me).** Node stays the host through P4: until the cutover the Haskell is the
compiler everyone builds with, so node's factor of about five costs only the
port's own comparisons, and on node each phase runs in the process the front
end already is, with no C build in the loop. Every phase is still measured
natively too, and P5 is the switch to the native host, not a choice of one.
What node needs meanwhile is written above: `--max-old-space-size` for a
module the size of puritty's `Main`, and the 1 GiB stack of D645's worker.

## SH13 · P2 surveyed: JavaScript (2026-12-19, on nene)

**What moves.** The JavaScript backend is `compiler/src/Generate/`, 6,437
lines of Haskell, and the JavaScript half of `builder/src/Generate.hs`:

| module | lines | what |
|---|---:|---|
| `CoreJS/Prim` | 2,153 | each primitive's JavaScript, and the helpers it reaches |
| `CoreJS/Expression` | 1,511 | Core expressions as JavaScript statements and expressions |
| `JavaScript/Builder` | 791 | the JavaScript AST, printed with line and column, and the mappings |
| `CoreJS` | 485 | the program: helpers, constructors, then the link order folded |
| `CoreJS/Extern` | 391 | the externs' files, spliced |
| `JavaScript/Name` | 306 | names, short and readable |
| `CoreJS/Simulation` | 216 | the simulation engine (`geng simulate`) |
| `SourceMap`, `VLQ` | 252 | the source map |
| `Functions`, `Literal`, `Node`, `Html`, `Mode` | 332 | `F2`…`F9`, literals, the three wrappers |

and `Core/Program.hs`'s link, 687 lines, of which the Geng linker
(`internal/core-wire`'s `Geng.Core.Link`, the BEAM and C backends') has the
reachable set and not the rest: **the emission order** (C14), which only
JavaScript needs, since a `var` is read after it is assigned, and
`Program.Backend`'s extra edges.

**What does not.** Kernel chunks: `Details.loadKernels` still threads them,
but no package has one since `node`'s last kernel files went
(`open-items.md`), so the map is always empty (`GENG_DUMP_LINK` on the front end's build:
`kernels 0`). The Geng backend will have none, and will refuse a program
whose link names a kernel rather than emit it wrongly.

**Measured.** The front end's own build is the largest JavaScript program
there is: 85 modules, a `passed` stage of 285 files and 13 MB, 8.4 MB of
JavaScript. Resumed from that stage (`GENG_STAGE_READ=passed:`), the Haskell
emits it in 3.7 s and 0.9 GB, starting node and reading the stage included,
and the output is `compiler/app` byte for byte, which is what makes the
check below possible.

**The risks are bytes, not time.** The backend is text in, text out, and
fast; what is hard is writing exactly the Haskell's text:

- **Floats.** `Literal.float` is Haskell's `show :: Double`: `0.1`, `1.0e-2`,
  `1.0e7`, `-0.0`. Geng's `String.fromFloat` writes JavaScript's forms. The
  digits are the shortest that round-trip in both, so the port keeps
  Geng's digits and lays them out as Haskell does.
- **Strings.** `Literal.string` escapes by the specification (§J4), which
  ports as it stands; the bytes are UTF-8, and Geng's strings are UTF-16 on
  node, so a character past U+FFFF is written from its code point, not its
  units.
- **The link order** has to be the Haskell's exactly, since it is the order
  of the output.
- **2,153 lines of primitives' JavaScript** are text, and every one is
  reached by some corpus case or by none: the check tells which is which.

**Dnene188 · P2's check is the backend alone: one `passed` stage, emitted by
the Haskell (`GENG_STAGE_READ`) and by the Geng backend, compared byte for
byte.** Both read the same files, so a difference is the backend's and
nothing before it can cause one. `bench/js/run.py` does it over every
corpus case that builds for JavaScript, dev and `--optimize`, Node scripts,
browser scripts and pages, and simulations; it becomes the gate Dgmk106 asks
for when the cut lands.

**The steps.**

1. **The link order** in `Geng.Core.Link`, against the order
   `GENG_DUMP_LINK` writes, over the corpus.
2. **`internal/js-backend`**: the builder and names, literals, primitives,
   expressions, externs, the program, then the wrappers, the source map and
   the simulation engine, each checked by the bench as it lands.
3. **The cut.** The front end runs a JavaScript build as it runs a BEAM one:
   the binary to `passed`, then the backend in `Terminal.BackendWorker`'s
   worker. `run` on every JavaScript target, `browser`, `simulation`, and the
   bench as a gate.
4. **Measured** on the front end's build and the corpus, on node and
   natively, beside the Haskell's 3.7 s.

## SH14 · P2 step 1: the link order in Geng (2026-12-19, on nene)

`Geng.Core.Link.linkOrder` is `Core.Program.link`'s `_progLinked` ported:
C14's `groups` (`Geng.Core.Order`, from `Core/Order.hs`) over what each
reached binding refers to, then `settle`'s order inside each group of more
than one, over what a member reads when it is made, through the functions it
calls with all their arguments (`strictIn`, `calledIn`, `arityOf`). A
JavaScript link has no kernel modules and no backend edges (§SH13), so the
items are bindings and externs only.

**The order on names is the compiler's**, `QualName`'s derived `Ord`:
module, then package, then name, each by UTF-8 bytes. `Link.compareQual` said
package first, which is not that order; it is fixed, and the only thing it
ordered was the `missing` list, which differed only between same-named
modules of two packages. Geng compares strings by UTF-16 units on node, so a
name holding a character past U+FFFF would sort apart from the Haskell's;
no name in the corpus or the front end does.

**Checked.** The Haskell writes its order under `GENG_DUMP_LINK_ORDER` (one
`package:Module.name` a line, `environment-variables.md` EV7);
`bench/js/run.py` stages every accept case that builds for node
(`GENG_STAGE_WRITE=passed:`), emits each from its stage with the order
dumped, and has `bench/js/node` link the same stage and write `linkOrder`.

| program | items | the same |
|---|---:|---|
| the corpus, 263 cases | 14,994 | 263 of 263 |
| the front end (`compiler/app`) | 6,523 | yes |

A swapped pair of lines in the Haskell's file was reported as the line it
moved, so the comparison can fail.

## SH15 · P2 step 2: the program's JavaScript in Geng (2026-12-19, on nene)

`internal/js-backend` (`github.com/geng-language/js-backend`, 7,770 lines,
on core-wire) is `Generate/CoreJS*` and its printer ported, a module to a
Haskell module:

| module | is | lines |
|---|---|---:|
| `Geng.Js.Builder` | `Generate/JavaScript/Builder.hs`: the AST and its printer, mappings kept | 900 |
| `Geng.Js.Name` | `Generate/JavaScript/Name.hs` | 277 |
| `Geng.Js.Literal` | strings' escapes, and `show :: Double` | 226 |
| `Geng.Js.Prim` | `Generate/CoreJS/Prim.hs`, a primitive by its name | 1,056 |
| `Geng.Js.Expression` | `Generate/CoreJS/Expression.hs` | 2,421 |
| `Geng.Js.Extern` | `Generate/CoreJS/Extern.hs` and `Core/Extern.hs`'s `classify` | 633 |
| `Geng.Js.Program` | `Generate/CoreJS.hs`, and `Generate/Node.hs`'s wrapper | 544 |
| `Geng.Js.Text` | the runtime's fixed text, generated from the Haskell's | 1,713 |

**What the Haskell holds that Geng's `Int` cannot.** A `UInt32` literal is a
64-bit `Int` in the Haskell and prints as `4294967295`; `UInt32.toInt`
saturates at 2,147,483,647 on node, which the bench showed in 13 cases. The
Builder has an unsigned literal of its own (`UIntLit`, `TrackedUInt`),
never negative, and a `UInt32` zero still counts as the Haskell's `JS.Int 0`
to `strictEq`.

**The extern files** are not in a stage directory, so the Haskell writes the
ones a build used under `GENG_DUMP_EXTERN_FILES` (`environment-variables.md`
EV7), and `bench/js/node` reads them from there. (§SH16 folds it into
`GENG_DUMP_JS_REQUEST`.)

**Checked**, by `bench/js/run.py`: each stage emitted by the Haskell and by
`Geng.Js.Program`, the bare `.js` a build to a `.js` file writes, compared
byte for byte.

| program | the same |
|---|---|
| the corpus, dev, 263 cases | 263 of 263 |
| the corpus, `--optimize`, 253 cases (10 use `Debug`, which it refuses) | 253 of 253 |
| the front end (`compiler/app`), 8,428,101 bytes | yes |

One changed byte in a Haskell `out.js` was reported as its offset and line.

**Measured** on the front end's stage, three runs each, on nene: the Geng
backend on node, reading the 285 files, linking and emitting, 3.6 s and
0.84 GB; the Haskell from the same stage, node starting the front end
included, 3.7 s and 0.93 GB.

**Left in step 2**: the browser script and page wrappers (`Generate/Html.hs`),
the source map (`Generate/SourceMap.hs`, VLQ; the Builder keeps the mappings
already), and the simulation engine and its extern files
(`Generate/CoreJS/Simulation.hs`). The bench checks Node's bare shape only so
far; Dnene188's shapes come with those.

## SH16 · P2 step 2 done: every shape, the source map and simulations (2026-12-19, on nene)

`Geng.Js.Program.emit` is `Generate.hs`'s `javaScript` past the link: the
simulation engine before the program in a simulation, the source map after
it (`Geng.Js.SourceMap`, from `Generate/SourceMap.hs` and `VLQ.hs`, with the
Haskell's indented JSON and its own base64), and the wrappers, a Node script
(3 lines before the program), a script a page loads (D1092) and a page
(`Generate/Html.hs`). `Simulation.combined`, which joins an extern file to
its simulation, goes with the choice of extern files, in the front end at
the cut: the backend is handed the files chosen.

**The request is dumped whole.** `GENG_DUMP_JS_REQUEST` replaces §SH15's
`GENG_DUMP_EXTERN_FILES`: the shape and the module it names, whether it
simulates, the extern files, and with `--sourcemaps` each module's text.
`bench/js/run.py` stages a case once and emits it again for each variant
into a directory of its own: for node, the bare `.js`, a Node script with a
source map, and a simulation (left out where an extern has none); for
`corpus/browser`, built as `harness/browser.py` builds it, the page with a
source map and the script a page loads.

| | files | the same |
|---|---:|---|
| dev: 263 accept cases (263 bare, 263 with a map, 245 simulations) and 40 browser cases (40 pages with a map, 40 scripts) | 851 | 851 |
| `--optimize`: 253 and 40 | 823 | 823 |

**Dnene189 · Where the Haskell's JavaScript is wrong, the Haskell is fixed
and the port is written right; where the fix would change what is checked
beyond the bug, it waits for the cut.** The bench found two bugs, both
fixed in the fork, and the Geng side was never written to copy them:

- *`sourcesContent` held each module's text with every non-ASCII character
  encoded twice* (`"café"` as `"cafÃ©"`): `gatherSources` read the bytes as
  one `Char` a byte. It is stock Gren's (`terminal/Make.hs`), written up as
  `docs/upstream/compiler-sourcemap-sources-double-encoded.md`, filed as
  compiler#408. `Make.hs` decodes UTF-8 now.
- *The simulation engine's text had a lone 0xA7 byte*, invalid UTF-8, where
  a comment has `§`: a `ByteString` literal keeps a character's low byte.
  It is built through `B.stringUtf8` now. Geng's own code, not upstream's.

**What the bench does not show: the maps are not accurate.** Read with
node's `SourceMap` (`bench/js/check-map.js`), the front end's map puts 267
of its 2,045 top-level definitions at their name, and the corpus's maps
miss the same way, which the Geng backend copies byte for byte. A likely
cause is that a mapping takes its file from the definition it is emitted in
and its position from a span that inlining can bring from another module.
It goes in the register (`open-items.md`, M4) as Dnene189 says, to be fixed
in the Geng backend after the cut.

**Measured**, on the front end's stage on nene, Node script with a map:
the Haskell is OOM-killed at 12, 24 and 48 GB (the file it leaves is the
program cut short, no map), so it cannot be compared; the Geng backend on
node writes the 23.6 MB file in 5.3 s and 1.3 GB, its first 8,422,092 bytes
the same as what the Haskell wrote before it was killed. Without a map it is
§SH15's 3.6 s and 0.84 GB.

Step 2 is done. Next is step 3, the cut (§SH13): the front end chooses the
extern files, with `Simulation.combined` and `gatherSources` ported, and
runs a JavaScript build's backend on `Terminal.BackendWorker`'s worker, as a
BEAM build's.

## SH17 · P2 step 3: the cut (2026-12-19, on nene)

A JavaScript build's file is written by the backend in Geng. The front end
gives every build a hand-off directory (`GENG_JS_HANDOFF`); the binary's
JavaScript backend leaves there the `passed` stage (`Core.Stage.write`) and
the request (`Generate.writeRequest`, which `GENG_DUMP_JS_REQUEST` writes
too), and `terminal/Make.hs` the file's absolute path, a file made with the
mode the target gets, and the text it would have printed after writing it
(`Reporting.generateText`, `noteText`): the diagram, and a node module's
note. Then the front end has `Terminal.Js.serve` on the backend's worker
(`Terminal.BackendWorker`, as a BEAM build's) link the stage, emit the
request with `Geng.Js.Build` (moved from `bench/js`'s `JsAll`) and write the
file, or answer its text for `--output=/dev/stdout`; the report is printed
after, on the main thread, and the directory is removed either way, a build
the checker refuses before the binary ends included. A headless build
(`geng run`'s, `geng test`'s) prints none of it, as it showed none of the
binary's output. A build that is not a JavaScript one leaves the directory
empty and nothing is done.

**Dnene190 · At the cut the binary keeps every decision a JavaScript build
makes; the front end only emits.** The shape, the path, the extern files
(real or simulated, `Simulation.combined` included), the module texts for a
source map, whether externs are linked as their Geng bodies
(`GENG_EXTERN_BODIES`, `request.txt`'s fourth line, which `run`'s
`geng-hs-bodies` target found missing), every refusal and the report's
text stay in `Generate.hs` and `Make.hs`, and reach the front end as files. §SH13 and §SH16 planned to
port the choice of extern files and `gatherSources` with the cut; that is
the front end's part of P3, which ports what feeds them, and porting it now
would put a second copy of the choice beside the binary's until then. What
the cut moves is what P2 ported and the bench holds, nothing else.
Two details follow from it:

- *The file's mode is the binary's.* `Make.hs` writes a file into the
  hand-off and makes it executable for a Node script, as `writeToDisk` and
  `makeExecutable` leave a new file under the build's umask; the front end
  writes the program into it and copies it to the target, which takes its
  mode (node's `copyFile` does, over an existing file too).
- *`GENG_JS_BACKEND=binary`* sets no hand-off, so the binary writes the
  JavaScript itself. `bench/js` sets it for the binary's side of the
  comparison, which would otherwise be the Geng backend on both sides.

**The simulation's recorded backend records the hand-off.** The front end
in `harness/simulation/backend` is the program simulated, with a recording
of the binary as the stand-in (`m4-simulation.md` §SM23): the recorder
copies the hand-off directory as it copies the stage (`handoff/`, its path
`@HANDOFF@`), and the stand-in writes it back where the simulation's front
end made its own, so the simulated build runs the backend in Geng on its
worker. `hello`'s recording was made again: what the binary printed after
its stage line and its `out.js` are now in `handoff/`. The check that
nothing is left in `/tmp` is what found that a refused build left the
directory.

**Checked.** `compiler/app` built by the cut front end is the one
`bootstrap.js` builds through the binary's own backend, byte for byte
(8,977,123 bytes, mode `rwxrw-r--` under umask 002); a `.js` node module's
build prints the diagram and then the note, as before; no hand-off
directory is left behind. The bench is the `js` gate (`harness/js.py`,
dev and `--optimize`), the gate Dgmk106 asked for.

**Gates**, on nene, every one but `fmt-fuzz` (no syntax changed), 5,504 s:
all 22 pass. `run` is 11,109 case-runs, 9,402 pass, 66 diverge as before
the cut; `browser` 280 of 280; `simulation` 74 of 74; `js` 851 of 851
files the same in dev and 823 of 823 under `--optimize`; `stage0` stage 3
is stage 2 byte for byte. Three things the first runs found, fixed before
this one: `geng test`'s headless build printed the report, the hand-off
of a refused build was left in `/tmp`, and `geng-hs-bodies`'s externs were
linked as externs (223 cases).

Step 3 is done. Next is step 4 (§SH13): measured, on the front end's build
and the corpus, on node and natively, beside the Haskell's 3.7 s.

## SH18 · P2 step 4: measured (2026-12-20, on nene)

`bench/js/time.py` measures; `bench/js/native/Main.geng` is the driver
built natively under clang, which `bench/js/run.py --driver native` (or
`both`) holds to the binary byte for byte like the node driver: 851 of 851
files in dev and 823 of 823 under `--optimize`. Every run is under
`systemd-run MemoryMax=8G` (24G for a build), best of three, node 22.22.3
from the devbox; the drivers print their phases.

**The front end's stage**, 297 files, emitted from `passed`:

| | wall | user CPU | peak RSS | link | emit |
|---|---:|---:|---:|---:|---:|
| bare `.js`, the binary alone | 3.50 s | 6.32 s | 0.93 GB | | |
| bare, the binary with node starting the front end | 3.82 s | 9.12 s | 0.93 GB | | |
| bare, the Geng backend on node | 3.71 s | 5.95 s | 0.84 GB | 2.35 s | 1.25 s |
| bare, the Geng backend natively | 1.35 s | 1.27 s | 0.33 GB | 0.90 s | 0.42 s |
| Node script and source map, the binary alone | 7.39 s | 13.70 s | 1.26 GB | | |
| map, the binary with the front end | 7.71 s | 16.45 s | 1.26 GB | | |
| map, the Geng backend on node | 5.32 s | 7.59 s | 1.24 GB | 2.40 s | 2.75 s |
| map, the Geng backend natively | 1.95 s | 1.82 s | 0.57 GB | 0.90 s | 1.00 s |

Each Geng file is the binary's byte for byte (8,978,495 and 24,807,415
bytes). Reading the stage takes 4 to 14 ms and writing 6 to 41 ms; the
link is the larger part, and natively it is 2.6 times faster than on node,
the emission 3 times.

**§SH16's out-of-memory claim is withdrawn.** It recorded the binary
killed at 12, 24 and 48 GB writing this map; the binary writes it in 7.4
s and 1.26 GB. It is not the `gatherSources` fix: a binary built with the
old `unpack` put back writes it too, in 22.5 s and 1.07 GB (11,412 bytes
longer, the text encoded twice). What §SH16's run did differently was not
written down, so the number is dropped rather than explained.

**A build of `compiler/`** through the front end, in a copy of the tree,
each way writing the same `app`:

| | the hand-off (since §SH17) | `GENG_JS_BACKEND=binary` |
|---|---:|---:|
| warm, nothing changed | 12.09 s, 23.61 s user | 8.27 s, 17.98 s user |
| cold, empty `.geng` and `GENG_HOME` | 25.80 s, 47.36 s user | 22.34 s, 41.94 s user |
| peak RSS (the binary) | 1.63 GB warm, 1.44 GB cold | the same |

The cut costs about 4 s a build. A `GENG_BIN` wrapper splits it: the
binary takes 8.6 s in a hand-off build against 8.0 s when it writes the
JavaScript itself (writing the stage costs more than emitting did), and the
worker 3.6 s, the Geng backend's own time on node. Of that, 2.35 s links a
program the binary has already linked, since under Dnene190 the binary
still chooses the extern files and so still links. Both go at P3, which
moves the rest of the link to Geng (§SH8), and the worker's 3.6 s is 1.35
natively, which the build gets when the host is native at the end
(Dnene187). It goes in the register (`open-items.md`, M4) as that, and
nothing is done about it now.

**Across the corpus** (`run.py --keep`, 851 files in dev, eight at a time,
building the driver included): 63.7 s wall and 891 s user CPU on node,
29.3 s and 86 s natively. A corpus case's program is small, so most of the
node driver's second per file is node starting and compiling the driver.

P2 is done: the JavaScript backend is in Geng, writes every JavaScript build
(§SH17), and has been measured. Next is P3, the passes (§SH8).

## SH19 · P3 surveyed: the passes (2026-12-20, on nene)

P3 moves what runs between the front end's Core and a backend:
`Generate.passed`, which is `Erase.aliases` on every module and then
`Core.Pass.runAccounted`, the passes a target runs in a fixed order
(`Core/Pass.hs`), each checked by `Core.Lint` under `GENG_CORE_LINT`.

| Haskell | lines | runs on |
|---|---:|---|
| `Pass/Specialize` | 1,236 | every target |
| `Pass/FoldSpec` | 948 | every target |
| `Pass/Transient` | 511 | JavaScript, native |
| `Pass/ArrayTransient` (`arraypop`; `arraytr` only when asked) | 1,280 | JavaScript, native |
| `Pass/Mono` | 682 | native |
| `Pass/Inline` (`inline`; `inlinematch` on JavaScript) | 1,920 | every target |
| `Pass/Float` | 149 | every target |
| `Pass/FloatIn` | 473 | every target |
| `Pass/Mutual` | 421 | every target |
| `Pass/Case` | 693 | every target |
| `Pass/TailCall` | 199 | every target |
| `Pass/InPlace` (`inplace`; `drop` and `appends` natively) | 3,211 | JavaScript, native |
| `Pass/Quad` (`GENG_QUAD_REPORT`, a report, the program unchanged) | 616 | when asked |
| `Pass`, `Erase`, `Lint`, `Refs`, `Writes`, `Affine` | 1,276 | |
| `Pretty` (`GENG_DUMP_PASSED`, what `core-golden` reads) | 523 | when asked |

About 14,100 lines, `InPlace` and `Inline` a third of them. Geng has the
Core they read and write already: `Geng.Core`, `Geng.Core.Wire`, which reads
and writes a `.corepb` byte for byte (`harness/core-pass`, the identity
pass), and `Geng.Core.Prim` and `Order`. The helpers the passes share are
their own (`Refs` is imported by seven, `Specialize` by eight). Fresh names
come from counters (`$m3`, `$j7`, `$q12`) and maps are walked in key order,
so matching the Haskell byte for byte is the same kind of work P2 was;
`Geng.Core.Link` already reproduces the Haskell's orders.

**Measured** on the front end's program, 297 modules at `front`, the binary
alone from `front` to `passed` (`GENG_STAGE_READ`, `GENG_STAGE_WRITE`), with
JavaScript's passes added one at a time, best of two:

| passes | wall | user CPU | peak RSS |
|---|---:|---:|---:|
| none (read, erase, write) | 3.61 s | 6.28 s | 0.63 GB |
| + `specialize` | 3.81 s | 6.90 s | 0.64 GB |
| + `foldspec` | 4.59 s | 8.46 s | 0.75 GB |
| + `transient`, `arraypop` | 4.65 s | 8.47 s | 0.76 GB |
| + `inlinematch` | 5.30 s | 9.85 s | 0.77 GB |
| + `float`, `floatin`, `mutual` | 5.66 s | 10.23 s | 0.80 GB |
| + `case`, `tailcall` | 5.86 s | 10.92 s | 0.80 GB |
| + `inplace` (JavaScript's whole list) | 9.04 s | 17.45 s | 1.56 GB |

The passes cost 5.4 s, and `inplace` 3.2 s of it and half the memory. The
Geng identity pass reads and writes the same 297 files on node in 6.6 s
and 0.35 GB, so on node, reading and writing Core is already a larger share
than every pass but `inplace`. After the cut it is paid once, since the
worker hands the passes' Core to the backend in memory.

**What it costs on node until the end.** P1 measured the solver in Geng at
4.9 times the Haskell on node and about level natively (§SH12). If the
passes come out the same, they take some 25 s of a build of `compiler/` on
node until the host is native (Dnene187), against 5.4 s now. That is an
estimate from another program; step 2 below measures it on the first passes
ported, before the rest are.

**Dnene191 · P3's check is each pass alone, from the binary's own input for
it, byte for byte.** The binary runs any list of passes from a stage
(`GENG_CORE_PASSES`), and a `passed` stage read back as `front` runs one
more: `specialize` then `foldspec`, and `specialize,foldspec` then `case`,
each written in two runs, are the bytes one run writes. So for each pass
the bench has the Haskell write the stage before it and after it, has the
Geng pass read the first, and compares what it writes with the second,
module by module. A difference is that pass's alone, whatever the passes
before it do, and the passes can be ported in any order. The cases are
every accept case staged at `front` for node, natively and for the BEAM,
each target's own list, `arraytr` too, and the front end; `GENG_CORE_LINT`
is on throughout. `core-golden` holds the Haskell already, so a Geng pass
that writes its bytes writes its goldens.

**The steps.**

1. **The bench and what every pass needs**: `internal/passes`
   (`Geng.Pass.*`), `Erase`, `Refs`, `Lint`, and `bench/passes/run.py`
   checking `none` (the erase) over the corpus.
2. **The passes one module at a time**: `float`, `tailcall`, `mutual`,
   `case`, `floatin`, measured on the front end against the table above.
3. **The whole-program passes**: `specialize`, `foldspec`, `transient`,
   `arraypop` and `arraytr`, `inline` and `inlinematch`, `mono`.
4. **`inplace`**, with `drop` and `appends`, `Writes` and `Affine`.
5. **What the passes report**: `GENG_QUAD_REPORT`, `GENG_INLINE_REPORT`,
   and `Pretty` for `GENG_DUMP_PASSED`.
6. **The cut.** Every build stops the binary at Core as lowered, at the
   refinement cut, and the front end's worker erases, runs the passes, links
   and emits. The extern files are chosen there too, which takes away
   §SH18's second link. `GENG_CORE_PASSES` is read by Geng. Gates: all of
   them, `core-golden` and `quad` among them.
7. **Measured**, beside the table above.


## SH20 · P3 steps 1 and 2: the bench and the passes one module at a time (2026-12-20, on nene)

`internal/passes` is the package (`github.com/geng-language/passes`):
`Geng.Pass.run names program modules` erases every module (`Erase`) and
runs the passes named, in the order the binary runs them. The bench is
`bench/passes/run.py`, with its driver `bench/passes/node/Main.geng`. It
stages every accept case at `front` for node, natively and for the BEAM,
and has the binary write `none` and then each pass of the target's list,
each from the step before it. Then it has each Geng pass read the step
before its own and compares every module it writes with the binary's step.
`--front-end` does the same for `compiler/`'s own program on node.

**Byte for byte, every stage.** These are on every case of all three
targets (263 for node, 275 natively, 237 for the BEAM) and on the front
end's 297 modules:

| pass | Geng module | what it needed |
|---|---|---|
| `none` (the erase) | `Erase` | |
| `float` | `Float` | `Walk.binders`, `patternBinders` |
| `floatin` | `FloatIn` | `Affine`, `Writes.writing`, `writtenIn`, and `Walk.freeLocals`, `globalsIn` from `Refs` |
| `mutual` | `Mutual` | GHC's `Data.Graph.stronglyConnComp` (containers 0.6.8), copied step by step, since the parts are bound in its order and take their fresh numbers from it |
| `tailcall` | `TailCall` | |
| `case` | `Case` | the constructor table of every module |

Each wrote the binary's bytes on its first full run. `float`'s first
front-end run stopped in the binary, not in Geng, at the second item below.
`mutual` changes three corpus cases on
each target (`let-rec-groups`, `let-rec-generalize`, `mutual-tail-deep`) and
the front end's `Argparse.Parser`, and both of its forms are among them. A
pass that changes nothing would pass this check trivially, so that was
counted. Every other pass changes every case on every target.

**What the bench found in the Haskell.**

- *The binary runs `tailcall` before `case`*, though `Core/Pass.hs`'s
  lists, and §SH19 after them, name `case` first: `runAccounted` applies
  `step "case" … . step "tailcall" …`, and the composition runs `tailcall`
  first. Likewise `arraytr` runs before `arraypop`, and `inline` before
  `inlinematch`. The chain and `Geng.Pass`'s order follow what the binary
  runs. Each pass's check holds either way, but the cut needs the real
  order.
- *Lint refuses the binary's own `float` on the front end*: after `float`,
  `Geng.C.Low.Lower.lowerCase` binds `name` and
  `Geng.Refine.Check.Walk.Effects.callbackLambda` binds `env0` where a
  binder of the same name is in scope. `Float` floats a name bound in two
  sibling scopes on purpose (its comment says so), and Lint's rule
  forbids it. No corpus case does it. The front end's chain is therefore
  built without `GENG_CORE_LINT`, and the corpus's with it. It is in the
  register. The Geng `float` copies the binary, so it writes the same.

**Where the Haskell calls `error`**, the Geng passes answer `Err` with the
same words, because `Debug.todo` is refused in a package and the reason has
to reach the caller. Only `Case` has such places: a constructor no datatype
declares, an array pattern with a tail, and the tree's own invariants. None
is reachable from a program the front end accepted.

**Not done in step 1.** Lint is not ported. The bench does not need it,
since the binary lints its own chain, so Lint moves to the cut (step 6),
where Geng runs the passes and `GENG_CORE_LINT` has to be read by Geng. The
reports that ride on passes, `FloatIn`'s census (`GENG_FLOATIN_CENSUS`)
among them, are step 5's.

**The BEAM's stage.** `geng make` for the BEAM refused a build with
`GENG_STAGE_WRITE` set. It now stops there, as a native build already did
(§NA20), so the bench can stage BEAM cases. `GENG_STAGE_READ` is still
refused. The `beam` gate passes (594 s).

**Measured on node** on the front end's program, from each pass's own
input stage, best of three. The binary's time is its run with the pass
minus its run with `none` from the same stage; Geng's is the driver's time
in its passes, minus the same for `none`:

| pass | binary | Geng on node | ratio |
|---|---:|---:|---:|
| `float` | 0.15 s | 0.23 s | 1.5 |
| `floatin` | 0.29 s | 0.97 s | 3.3 |
| `mutual` | below 0.02 s | 0.12 s | |
| `tailcall` | below 0.02 s | 0.13 s | |
| `case` | 0.17 s | 0.41 s | 2.4 |

The five passes take 1.86 s in Geng on node against some 0.6 s in the
binary: three times, not §SH19's estimate of 4.9 from the solver. The erase
alone takes Geng 0.9 s on node, which the binary's `none` run hides inside
its reading. Over the corpus, a case's passes take Geng tens of
milliseconds; the totals the bench prints (`--times`) are 18 s for the erase
and 28 to 88 s for a pass over all of a target's cases.


## SH21 · P3 step 3: the whole-program passes (2026-12-20, on nene)

`internal/passes` now has the passes that read the whole program. Each is
the Haskell's, rule for rule, and its comments point back at the Haskell's
for the design:

| pass | Geng module | lines (Haskell's) | where the binary runs it |
|---|---|---:|---|
| `specialize` | `Specialize` | 1,788 (1,236) | every target, the front end |
| `foldspec` | `FoldSpec` | 2,182 (948) | every target, the front end |
| `transient` | `Transient` | 817 (511) | node, native, the front end |
| `arraytr`, `arraypop` | `ArrayTransient` | 2,310 (1,280) | `arraypop`: node, native, the front end; `arraytr`: no list |
| `mono` | `Mono`, with `NameHash` for a shape's name | 1,159 (682) | native |
| `inline`, `inlinematch` | `Inline` | 2,985 (1,920) | `inline`: native, the BEAM; `inlinematch`: node, the front end |

**Byte for byte, every stage.** Each pass writes the binary's bytes on
every case of every target whose list has it, and on the front end's
program. With every pass ported so far, the bench's last run compared
3,156 stages on node's 263 cases, 3,300 on native's 275 and 2,133 on the
BEAM's 237, and the front end's 12, and every one was the binary's.

`arraytr` is in no target's list (`Core/Pass.hs` says why, D713), so the
bench now has *side steps*: for node, the binary writes `arraytr` from
`transient`'s output beside the chain, and the Geng pass is checked against
that. On the front end `arraytr` changes 64 modules and `arraypop` 9.

**What the port found.**

- *A pass gives the modules back in the order it was given them.* The
  driver writes the i-th module it gets back under the i-th file it read.
  `specialize` walks the modules in `Canonical` order, as the Haskell's
  `Map` does, and its first front-end run gave them back in that order,
  so every module was written under another's name. Now every
  whole-program pass walks in the Haskell's order and answers in the given
  one.
- *The Haskell's laziness is an order of work.* `Inline` optimizes each
  definition against the others' optimized bodies through a lazy knot.
  Geng is strict, so the definitions are optimized in the order a
  depth-first walk of the reference graph finishes them: callees first. A
  candidate a definition can reach is then finished before it, or it is
  recursive, and a recursive name is never looked through. Each definition
  has its own counter and fuel, so the order changes nothing in what any
  of them becomes. `Mono`'s knot is another: a local holds the
  environment it was bound in, and a recursive group's is the group's own.
  In Geng an environment maps a name to a local's number and the walk's
  state holds the locals by number, so the knot is a lookup.
- *A key made by `inspect` costs most of a pass.* `FoldSpec` knows a copy
  again by its key: the functions it is handed, renamed, with no spans.
  Made with `inspect`, the key took 12 of the pass's 17.3 s on the front
  end. A key written out node by node, injective in the same way, takes
  the pass to 1.8 s.
- *`isClosed` is `Core.typeIsClosed` exactly*: a `forall` is never closed.
  The first ports of `specialize` and `foldspec` closed one whose body was,
  and no case told the difference. They are exact now, and the reruns
  above are with it.
- *A guard that fails falls to the next alternative.* Every port says so
  where it matters: an alternative answers a `Maybe` of its answer, and
  `orElse` tries the next, so the rule that fires is the Haskell's.

**Not here yet**, as §SH19 planned: what the passes report (step 5).
That is `FoldSpec`'s and `ArrayTransient`'s censuses, the `writtenAt` that
only the quadratic shapes report reads, and `Inline`'s account of the
calls it left (`GENG_INLINE_REPORT`). Where the Haskell calls `error`, or
looks up a primitive it knows is there (`dict_owner`, the transient's), the
Geng answers `Err` with the reason.

**Measured on node** on the front end's program, as §SH20 measured, best
of three:

| pass | binary | Geng on node | ratio |
|---|---:|---:|---:|
| `specialize` | 0.24 s | 1.08 s | 4.4 |
| `foldspec` | 0.57 s | 1.54 s | 2.7 |
| `transient` | 0.05 s | 0.32 s | 6.9 |
| `arraytr` | 0.11 s | 0.28 s | 2.5 |
| `arraypop` | 0.04 s | 0.23 s | 5.2 |
| `inlinematch` | 0.60 s | 2.28 s | 3.8 |

These six take 5.7 s in Geng on node against 1.6 s in the binary, 3.6
times, a little above step 2's three. `mono` and `inline` are not in the
front end's chain. Over the corpus, where each case is a whole program
with the standard library in it, the bench's totals for Geng are
`specialize` 58 to 69 s, `foldspec` 72 to 84 s, `transient` 21 to 22 s,
`arraytr` 19 s, `arraypop` 19 s, `mono` 46 s, `inlinematch` 120 s and
`inline` 177 s (the BEAM) and 221 s (native). `inline` is the slowest
pass in Geng there, as on the front end. A case's pass takes from 0.07 s
(`arraypop`) to 0.8 s (`inline` natively), against the erase's 0.06 s.

## SH22 · P3 step 4: `inplace`, `drop` and `appends` (2026-12-20, on nene)

`internal/passes` now has `Geng.Pass.InPlace`, the port of
`Core/Pass/InPlace.hs`: 6,123 lines for the Haskell's 3,211. One module
runs the three passes, as the Haskell's does, in three modes: `inplace`
marks the updates it may make in place (JavaScript and native), `drop`
writes the drops of the transients and owned values a definition is done
with, and `appends` makes the appends that can write in place (both
natively). The rules are the Haskell's, rule for rule, and its comments
point back at the Haskell's for the design.

**Byte for byte, every stage.** On every corpus case of each target that
runs them, and on the front end's program: node's 263 cases (`inplace`),
native's 275 (all three, 825 stages) and the front end's `inplace`. The
BEAM runs none of the three.

**What the port found.**

- *The Haskell's walk is a knot.* A node's walk needs what is read after
  it, and what is read after it depends on what its siblings hold, which
  needs their walks; the Haskell ties this with lazy zips and `scanr`.
  The Geng walks in three stages. A first pass over each definition, done
  once and kept for every round of the facts, numbers the roots and finds
  what each node reads (`mentionsOf`). The walk then works out what each
  value holds, which never depends on what holds it afterwards, and
  finishes each node once it knows that. Each node is walked once.
- *An eager `let` doubles a walk.* A call's fallback for an unknown
  function was a `let` value, so every known call walked its arguments
  twice: the walks of a lambda doubled at each level it was nested, and
  `accept/node-filesystem`'s `run`, a chain of tasks about twenty deep,
  did not finish in 30 minutes. The answers' fallback had the same shape. Both are
  functions now.
- *What the Haskell never forces costs the Geng.* The check that a field
  does not put the record into itself (`embeds`, through `mayContain`
  over the data types' declarations) is the last of the reasons to copy,
  and the Haskell asks it only for an affine record whose other checks
  passed. Computed for every update, it was 49% of the run's profile on
  the front end. It is a function now, asked where the Haskell asks it, and
  it stops at the first field that holds the record. So is `coRead`.
  `Maybe.withDefault` evaluates its default, so a stored answer used
  through it still worked the predicate out.
- *The type predicates are asked at every node of every round.* The
  Haskell keeps them in a memo by type, and the Geng worked each one out
  again. Now a node's `tracks` is kept in the first pass's tree, so it is
  asked once per definition. A type's name is tried by its last part
  before its whole key, since most types are in no set. A field is
  walked once for "holds an affine record or is one", not once for each.
  `answersBy` asks no type for a value that holds nothing.

On the front end these took `inplace` from 195 s to 15.4 s, with the
output the binary's at each step.

**Not here yet**, as §SH19 planned: the reports (step 5),
`GENG_INPLACE_REPORT` and the drops' and appends' among them. The walk
keeps no reasons, and `rootWhat`, which only the report reads, is a set
of the roots a join binds.

**Measured on node** on the front end's program, best of three, each from
the stage before it (`drop` and `appends` from `inplace`'s, since the
front end's chain is JavaScript's):

| pass | binary | Geng on node | ratio |
|---|---:|---:|---:|
| `inplace` | 3.21 s | 15.36 s | 4.8 |
| `drop` | 3.04 s | 21.29 s | 7.0 |
| `appends` | 14.23 s | 101.88 s | 7.2 |

Step 3's six take 3.6 times the binary's time; these three take 4.8 to
7.2. `appends` is the slowest pass in the binary as in Geng: it walks the
program twice, and once more for each loop entry a copy may help
(D1059). Over the corpus the bench's totals for Geng are `inplace` 369 s
(node) and 464 s (native), `drop` 438 s and `appends` 1,436 s, about
5.2 s a case: every case is a whole program with the standard library in
it, and the profile is the walk, with no one function in front. Whether
`appends` needs more before the cut is step 7's question, measured on
the whole chain.

## SH23 · P3 step 5: what the passes report (2026-12-20, on nene)

Every report a pass writes is now in Geng, except the specializer's:

- `GENG_DUMP_PASSED`: `Geng.Core.Pretty` (`internal/core-wire`), the port of
  `Core/Pretty.hs`, 1,064 lines for its 523. A float is written as GHC's
  `show` writes it (`floatToDigits`, shortest digits), and a string as
  Haskell's `show`; on 26,032 floats and 3,007 strings checked against
  GHC's the two agree.
- `GENG_INLINE_REPORT`: `Inline.account`, the reason for each call the
  inliner left, asked in the Haskell's order.
- `GENG_QUAD_REPORT`: `Geng.Pass.Quad`, 1,453 lines for `Core/Pass/Quad.hs`'s
  616, with `ArrayTransient.writtenAt` for the updates it counts as in place.
- `GENG_INPLACE_REPORT`, `GENG_DROP_REPORT` and `GENG_APPEND_REPORT`: the
  reasons are back in `Geng.Pass.InPlace`'s walk, which §SH22 left without
  them, and `rootWhat` says what each root is.
- The censuses: `GENG_FOLDSPEC_CENSUS`, `GENG_TRANSIENT_CENSUS`,
  `GENG_ARRAYTR_CENSUS` (for `arraytr` and `arraypop`) and
  `GENG_FLOATIN_CENSUS`, each written at its pass from that pass's input.

A report is made only when it is asked for (`Pass.run`'s `asked`): a census
pass runs as before unless its census is, and `InPlace` describes its roots
(`rootWhat`) only when one of its three reports is.

**Byte for byte, every report, every stage.** With all ten asked, on every
corpus case of each target (geng-hs 3,419 stages, geng-c 4,125, geng-beam
2,133), on the front end's 13 and on the 12 `corpus/quad/` cases' 156,
which the bench now stages (`--quad`), the reports and the stages are the
binary's. The bench reruns the binary from each step's input with the
reports asked and compares each file (`--reports`).

**What the check found.** One difference, in the FoldSpec census on every
case: an argument that is one of the caller's own static parameters is
`param-static` in the Haskell's `classify`, and the port, which had no use
for the set outside the census, called it `var`. `staticNames` is ported.

**Dnene192 · The censuses are checked in a binary run of their own, and
the specializer's report moves to step 6.** The binary's quad report runs
`specialize`, `foldspec` and `transient` again over a run's input
(`Core/Pass.hs`'s `inPlace`), and with a census asked in the same run those
write it a second time, so the bench asks for the censuses apart
(`run.py`'s `GROUPS`). `GENG_SPECIALIZE_REPORT` is written in `linkCore`,
not by a pass, and goes with the cut.

**Measured on node** on the front end's program with no report asked, best
of three, beside what §SH20, §SH21 and §SH22 measured before the reports
were in:

| pass | binary | Geng on node | before |
|---|---:|---:|---:|
| `foldspec` | 0.66 s | 1.51 s | 1.54 s |
| `transient` | 0.11 s | 0.32 s | 0.32 s |
| `arraypop` | under 0.05 s | 0.23 s | 0.23 s |
| `floatin` | 0.29 s | 0.99 s | 0.97 s |
| `inplace` | 3.21 s | 14.59 s | 15.36 s |
| `drop` | 3.10 s | 21.85 s | 21.29 s |
| `appends` | 14.25 s | 80.41 s or 102 s | 101.88 s |

The reports cost nothing when they are not asked for. `appends` is not
faster: the pass costs the same in both steps, and what moved is V8's
garbage collector.

**`appends` takes one of two times on node, and V8's pretenuring decides
which.** Timed again on the same input, each run alone, as the driver reports the
pass's time (`none`, which a few of the runs subtracted, takes 0.3 s):

| driver | runs | time | scavenges, their pause | full collections, their pause |
|---|---:|---|---|---|
| step 4 | 5 | 100.3–102.6 s, every run | not logged | not logged |
| step 5 | 17 | 79.7–81.5 s in 12, 101.6–103.5 s in 5 | 16,950, 11–12 s (fast); 15,500, 24–27 s (slow) | 7–10, under 1.3 s (fast); 18–19, about 3 s (slow) |
| step 5, `--no-allocation-site-pretenuring` | 4 | 77.1–77.7 s | 17,050, about 9 s | 9–10, under 1 s |
| step 4, `--no-allocation-site-pretenuring` | 3 | 76.4–76.9 s | 16,870, about 9.6 s | 6, under 0.5 s |

The 16 runs whose output was hashed wrote the same bytes. In a slow run the young generation is the
size it is in a fast one (each scavenge frees about 15 MB), but the old
generation fills about three times as fast (1.7 GB at 9 s, against 33 s),
the full collections come every 5 to 10 s, and every scavenge pauses about
2.3 times as long from the start of the run to its end. With
pretenuring off, both drivers take 77 s in every run. Pretenuring is V8
allocating the objects of a site whose objects it has seen survive
straight in the old generation; one whose objects mostly die young after
all fills the old generation with what only a full collection frees, and
each scavenge scans their pointers into the young generation, which is
what the slow runs show. V8 decides from survival it samples as the
program runs, so the same program on the same input can decide
differently from run to run. Which site it pretenures was not caught
(`--trace-pretenuring` writes to stderr, which the runs did not keep). So `appends` costs
77 s on node in both steps; §SH22's 101.88 s was the bad decision, which
step 4's driver made in every run and step 5's in 5 of its 17, for no
reason the step's code gives. The other passes were not timed with
pretenuring off. Whether the front end runs with it off (`node
--no-allocation-site-pretenuring`) is step 7's question, measured on the
whole chain.

## SH24 · P3 step 6 surveyed: what the cut moves (2026-12-20, on nene)

Every build through the front end ends today with the binary writing the
`passed` stage for Geng to finish: a BEAM or native build sets
`GENG_STAGE_WRITE=passed:dir` (`Terminal.Beam`, `Terminal.Native`) and the
backend reads the directory; a JavaScript build's binary links the passed
Core, chooses the extern files from what that link reaches, and leaves the
stage, the request and the files in the hand-off (§SH17). The binary
already writes the stage before the passes, `front`, which is what the
bench reads, and `none` from it is `Erase.aliases` on every module
(§SH20). So the cut is the same for every target: the binary stops at
`front`, and the worker erases, runs the passes, and hands their Core to
the backend in memory, as the bench's driver does.

**What runs past `front` in the binary today, and moves:**

| what | where | Geng has |
|---|---|---|
| `Erase.aliases`, the passes, `GENG_CORE_PASSES` | `Generate.passed`, `Core.Pass` | `Geng.Pass.run` (§SH20 to §SH23) |
| every report the passes write | `Generate.passed`, `Core.Pass` | §SH23 |
| `GENG_DUMP_PASSED`: the dump and each module's `.corepb` | `Generate.passed`, `roundTrip` | `Pretty`, `Geng.Core.Wire` |
| `GENG_WIRE=1`: the passed Core through the bytes again | `roundTrip` | `Geng.Core.Wire` |
| `GENG_CORE_LINT`: each pass's Core checked | `Core.Lint`, 306 lines | nothing |
| the link's checks: a hole is a fault, `GENG_SPECIALIZE_STRICT`, `GENG_MONO_STRICT`, `GENG_SPECIALIZE_REPORT` | `Generate.linkCore` | `Link.complete`; not `unspecialized`, `polymorphic` |
| the extern files: each reachable extern's `src/Ext/<M>.js`, a simulation's `Ext/Sim/<M>.js` joined to it, and the two refusals | `externFiles`, `simulatedExternFiles`, `Simulation.combined` (220 lines) | nothing |
| `GENG_DUMP_LINK` and `GENG_DUMP_PRIMS`, the link before the passes and as emitted; `GENG_DUMP_LINK_ORDER`, `GENG_DUMP_JS_REQUEST` | `dumpLink`, `dumpLinkOrder`, `dumpRequest` | `Link.render`, `renderOrder`; not `renderPrims` |

What stays in the binary is everything before `front`: the build, the
refinement and ownership cut, the target gate, `--optimize`'s refusal of
`Debug`, the roots (`checkRoots`), and for JavaScript the shape, the path,
the module texts for a source map and the report's text (Dnene190). Its
passes stay too: `GENG_JS_BACKEND=binary` builds without a hand-off, and
the bench needs the binary's side.

**Who reads what moves.** The gates build through `compiler/app`, so every
variable above is read by a gate or a bench and must be honored by Geng at
the cut: `core-golden` (`GENG_DUMP_PASSED`, `GENG_DUMP_LINK`,
`GENG_DUMP_PRIMS`, `GENG_CORE_LINT`, `GENG_CORE_PASSES`, `GENG_MONO_STRICT`),
`wire` (`GENG_WIRE`, `GENG_DUMP_PASSED`; its `GENG_DUMP_WIRE` is the
front Core's, which stays), `quad`, `own`, `beam`
(`GENG_DUMP_PRIMS`), `run`'s `geng-hs-spec` (`GENG_SPECIALIZE_STRICT`),
`suites` (`GENG_SPECIALIZE_REPORT`, `GENG_MONO_STRICT`), `scaling`,
`simulation` (`GENG_EXTERN_BODIES` in its recordings), and the benches.

**Dnene193 · At the cut the binary stops at `front` for every target, and
the extern files are chosen in Geng.** The choice reads the linked program
after the passes, so it cannot stay in a binary that no longer runs them;
choosing from the link before the passes could take a file the passes made
unreachable. The binary hands the worker every `Ext.*` source of the
program's packages instead, and the refusals are written in Geng with the
binary's text. This takes away §SH18's second link.

**The sub-steps**, each checked before the next:

1. *What the link needs in Geng*: `Lint`, `unspecialized`, `polymorphic`,
   `renderPrims`, the extern choice with `Simulation.combined`, held to the
   binary by `bench/passes` and `bench/js`.
2. *The binary's side*: a JavaScript hand-off holds the `front` stage, the
   request and the `Ext.*` sources, and the front end has BEAM and native
   builds stop at `front`.
3. *The worker*: erase, the passes, every variable above, the link and the
   backend, for all three targets.
4. *The gates*, every one, `core-golden` and `quad` among them, then step 7.

## SH25 · P3 step 6: the cut (2026-12-21, on nene)

The binary stops at `front` for every target (Dnene193). A JavaScript
hand-off holds the `front` stage, the request (its fifth line `front`) and
`ext-sources/`, every `Ext.*` source of the program's packages with an
`index.tsv` of package, module and file; a BEAM or native build sets
`GENG_STAGE_WRITE=front:dir`. The worker's `Terminal.Passes` decodes the
stage, runs `Pass.run` with `Pass.defaults` for the target or
`GENG_CORE_PASSES`, writes the reports, `GENG_DUMP_PASSED` and `GENG_WIRE`'s
round trip, and `Passes.linked` writes `GENG_DUMP_LINK`, `GENG_DUMP_PRIMS`,
`GENG_SPECIALIZE_REPORT` and `GENG_DUMP_LINK_ORDER` and makes the link's
checks (`Geng.Pass.Linked`); then the backend. Sub-step 1's pieces are
`Geng.Pass.Lint`, `Geng.Pass.Linked`, `Geng.Js.Externs` (the extern choice
and the two refusals, with the binary's text) and `Link.renderPrims`. A
passed-stage read (`GENG_STAGE_READ=passed`) still takes the old hand-off.

**Held to the binary.** With `GENG_CORE_LINT` on the Geng side, Lint gives
the binary's verdict on every stage of the corpus: 3,419 of 3,419 for
geng-hs, 4,125 of 4,125 for geng-c and 2,133 of 2,133 for geng-beam. On
`array-edges` every dump of the cut compiler is the pre-cut binary's (for
JavaScript 6 files and 114 passed modules), and the 33 array cases pass on
all three targets; `extern-no-implementation`'s refusal is the binary's.
Two things are new for the BEAM and native: the link's dumps are written
for them, and `GENG_MONO_STRICT` is checked for native, which the binary
never did, since it stopped at `passed` for both.

**What the first gates found**, each fixed:

- `GENG_DUMP_LINK` listed the recursive groups and the externs in another
  order than the binary (`core-golden`, `fmt`): `Link.recursive` is now
  `Order.groups` over the reached bindings (C14's order), and the externs
  come in link order.
- `geng make --debug-info`'s inline and in-place reports were set in the
  front end's environment, which the worker no longer reads for the
  passes: a native request carries them (`Terminal.Native.passesEnv`).
- The simulation's recordings were made again (a hand-off's `ext-sources`
  replaces its `externs`), and the backend's project names the passes
  package.

**Scaling: the passes in Geng had quadratic spots the binary did not.**
`scaling`'s native build now times node running the passes, and at the cut
22 points failed. Each spot was profiled on a chain of the native pass list
over the probe's `front` stage, fixed so its output stays the binary's
(`bench/passes` on every corpus case: 789, 1,100 and 948 of 948 stages the
binary's for `specialize`, `foldspec`, `inline` and `float`; 263 and 825 for
`inplace`, `drop` and `appends`), and timed again:

| spot | cause | point | before | after |
|---|---|---|---|---|
| `InPlace`'s out tables | each union walked the larger side | `if-chain` 16000, whole build | 304 s | 26 s |
| `Float.bound` | each `let` walked every table below it | `let-block` 4000, the pass | 5.2 s | 0.1 s |
| `Inline.unused` | each `let` walked its body for its free names | `let-block` 4000, the pass | 6.0 s | 0.56 s |
| `FoldSpec.recursion`, `Order` | the walks popped and pushed an array stack, a copy each time | `declarations` chain 64000: `foldspec`, `inline` | 23.6 s, 39.6 s | 2.0 s, 3.0 s |
| `Specialize`'s witnesses | a witness n deep was typed and fingerprinted n times over, and parsed from its `pending` name each time | `type-depth` 1024, the pass | 10.0 s | 1.9 s |

The InPlace tables carry their sizes; `bound` carries its table's size and
starts from the largest child's; `simplify` hands a `let`'s free names to
the one around it when no rule rewrote it; `Order.components` and
`FoldSpec.postorder` keep their stacks in counted dictionaries; a witness
carries its own fingerprint, and the demand keeps the table the Haskell
keeps per witness id (D746), the witnesses by key with their types, which
`pending` names are read from before they are parsed. After them,
`scaling` fails only `type-depth` at 4,096, native build and binary (a
timeout).

**Dnene194 · The worker's heap is three quarters of the memory the process
may use.** That is the machine's, or the control group's limit when it is
less (`process.constrainedMemory`). V8's default, about 4 GiB, ran
`type-depth` at 4,096 out of heap where the binary had built it; a limit of
the machine's whole memory let the heap grow lazily past a probe's cap
(`records` update at 4,000: 4.27 GB resident under a 4G cap; with the limit
measured from the cap it builds in 56 s).

**What is left: types without identity.** Every Core node carries its type,
and `type-depth`'s node at depth k has a type k deep, so a pass that walks
or compares each node's type costs the sum of their sizes, n². The binary
shares its types and keeps facts per type id (`InPlace`'s `_bufInfo`, the
witness table); Geng's Core types have no identity. The native pass list on
`type-depth`, by pass (the chain at 4,096 timed out before `appends`):

| pass | 1,024 | 4,096 |
|---|---|---|
| `specialize` | 1.9 s | 37.3 s |
| `mono` | 0.43 s | 5.6 s |
| `floatin` | 0.66 s | 7.3 s |
| `inplace` | 2.0 s | 14.1 s |
| `drop` | 3.7 s | 39.4 s |
| `appends` | 11.3 s | — |

At 1,024 `appends` is mostly `canHoldBuffer`, a walk of each node's type.

## SH26 · Types with identity, surveyed (2026-12-21, on nene)

§SH25 left `scaling`'s `type-depth` at 4,096: at depth k a node's type is k
deep, so a pass that walks each node's type costs the sum of their sizes.
The binary does not, since D743–D746 (`m3-sweep.md` §SW44): `Core.Type` is
interned in one process-wide table under `unsafePerformIO` (D744), carries
its id, its height, whether it is closed and whether it names a record
alias, `==` is the ids' and `compare` the derived order short-cut on equal
ids; the passes keep per-type facts by id (`InPlace`'s `_bufInfo`), and the
encoder's table keys on the id. Geng's `Geng.Core.Type` is the five plain
constructors. The wire decoder builds each table entry once, so within a
module equal types are one value; across modules, and wherever a pass
builds a type, they are separate values, and neither the derived `==` nor
`compare` checks for one value first (read off the emitted JavaScript).

**Measured: what each slow pass spends on types.** Each pass of the native
list alone on `type-depth`'s stage, profiled, the time inside a function
that walks a type split out (the pass's own time from the bench driver; at
4,096 with the driver's write turned off, since the writer's type table is
most of a profile there):

| pass | 1,024 | of it, walking types | 4,096 | where |
|---|---|---|---|---|
| `appends` | 11.3 s | 6.6 s | — | `canHoldBuffer` |
| `drop` | 3.7 s | 2.2 s | 39.4 s | `canHoldTransient` |
| `inplace` | 2.0 s | 0.8 s | 14.1 s | `holdsRec` |
| `mono` | 0.43 s | 0.2 s | 4.5 s | `FoldSpec.isClosed`, `Erase.hasAlias` (half of it) |
| `floatin` | 0.66 s | 0.1 s | 8.0 s | `Affine.mayHold`, `Erase.hasAlias` |
| `specialize` | 1.9 s | 0.1 s | 35.8 s | not types: see below |

Two findings the plan did not have:

- **`specialize` at 4,096 is not types.** It is `witOf` rebuilding a
  witness from a nested `EWitApp` at every level: where `rewrite` (and
  `sites`) does not rename the outer application, it recurses and builds
  the inner one's witnesses again, n levels for each of n levels (`qual`'s
  hashing of names, 11 s of it, since a witness carries its fingerprint).
  A local fix: build an application's witnesses once, from its children's.
- **The wire writer is quadratic on deep types.** Its table is a
  `Dict Core.Type Int`, and every look-up compares whole types: writing
  `type-depth`'s stage after `specialize` takes 128 s at 4,096. A build
  writes a stage only when asked (`GENG_DUMP_PASSED`, `GENG_WIRE`), but
  those are gates' variables.

Every per-type question above is one the binary answers from the type's id
or its flags: `closed` and `named` are flags (`isClosed`, `hasAlias`), and
`canHoldBuffer`, `canHoldTransient`, `holdsRec` and `mayHold` are memos by
id.

**What it would touch.** 140 places build a type (64 in `internal/passes`,
35 in `refine`, 16 in the BEAM backend, 15 in the C backend, 4 in
`core-wire`, …) and 440 match one, in 43 files; 65 of the matches take
`TVar`'s name. Geng code may write its own `Eq` and `Ord` instances (`Char`,
`Bytes` do), and `@externPure` has `js`, `erlang` and `c` forms
(`Inbound.check`); an extern crosses only scalars, strings, bytes, arrays
and handles (`m1b-extern.md` H13).

**The options:**

- **A · Interned ids, D743's counterpart.** Each constructor's record gains
  `meta = { id, height, closed, named }`, built by smart constructors
  (`Core.tCon` and the rest) at the 140 sites; `TVar` becomes a record, so
  its 65 matches change. The id comes from an `@externPure` table keyed on a
  string of the node's shape and its children's ids, so only a `String`
  crosses and an `Int` comes back: a JavaScript `Map` now, a C hash table
  for the native compiler. Equal types have equal ids, exactly. `==` is the
  ids'; `compare` is today's order, short-cut on equal ids, written by
  hand; the passes' per-type questions become memos by id or the flags,
  and the writer's table keys on the id. Its cost is an extern with hidden
  state, never emptied, which no Geng package has had: D744's
  `unsafePerformIO` in Geng's form.
- **B · A structural hash in place of an id, no extern.** The same `meta`
  with a 64-bit hash built from the children's. Pure, but a hash is not an
  identity: a memo keyed on it either trusts that two types with one hash
  are one type, which a collision would make a miscompile, or checks
  equality on every hit, a walk of the whole type, which is the cost being
  removed.
- **C · Flags only.** `closed`, `named`, and what each predicate needs
  (whether a variable, a function, an open row or which type constructors
  are in it), built from the children's at construction; each predicate
  answered from them. Exact and pure, but it covers only questions of the
  form "is there such a node in it", not the writer's table or the
  `Dict`s and `Set`s keyed by a type, and each new question needs its flag.

**The lean is A.** It is the design the binary already has and was
measured under (§SW44.7), exact, and it answers every question the same
way; C is a subset of it, and B gives up exactness, which the corpus's
byte-identity would not catch. Its cost is the extern, about forty lines
for each of the two runtimes the compiler runs on, and the 140 sites.

**Questions for Gilbert:**

1. **A, B or C?** The lean is A.
2. **An `@externPure` with a process-wide table**, never emptied, in
   `core-wire`: D744 in Geng's form, the first extern with hidden state.
   Its JavaScript form now, its C form when the compiler goes native.
3. **`Specialize`'s rebuilt witnesses fixed first**, on their own, since
   that fix stands whatever the answer to 1.

**Gilbert's answers, 2026-12-21.** Asked what state the extern holds: a map
from a node's key (its shape and its children's ids) to an id, and the next
id; one entry per distinct type the process builds, never emptied, ids in
the order types are first built and never in anything written in order
(D743's rule). "Yes, it's fine. Go with option A. Yes, fix specialize
first."

- **Dnene195 · Core types in Geng carry an interned id (option A).** Each
  constructor's record carries `{ id, height, closed, named }` from smart
  constructors; the id is an `@externPure` table's, keyed on a string of the
  node's shape and its children's ids, never emptied, its JavaScript form
  now and its C form when the compiler goes native: D743 and D744 in
  Geng's form. `==` is the ids'; `compare` is today's order, short-cut on
  equal ids; nothing written in order is keyed on an id.
- **Dnene196 · `Specialize`'s rebuilt witnesses are fixed first**, on their
  own, before the types change.

**Dnene196 done.** `sites` and `rewrite` go through a witness application
bottom up (`sitesApp`, `rewriteApp`): each nested application hands its
witness to the one around it, which builds its own from its arguments'
(`applied`), so a nesting n deep is built once. `specialize` on
`type-depth` went from 1.9 s to 0.47 s at 1,024 and from 35.8 s to 3.5 s at
4,096; what is left of its growth is the witnesses' keys, strings as long
as the witness is deep, which Dnene195's ids take away. Its output is the
binary's on every corpus case (263, 275 and 237 stages) and byte for byte
the earlier pass's on `type-depth`.

**A spike of Dnene195's table**, a scratch package built with 0.1.0: an
`@externPure` of `String -> Int` over a JavaScript `Map`, and over an
open-addressing table in C, gives equal keys one id on node and natively.
The released compiler requires a package whose externs do not serve every
runtime to say so: `core-wire` declares `target = ["js", "native",
"wasm"]`, since no BEAM program builds it. The C form is needed with the
change, not later, since `bench/refine/blast` and `wide-records` build
`core-wire` natively. It needs no lock: Geng runs natively on one thread,
the scheduler's (`m3-inplace.md` §IP7), until §N7.1 gives each thread its
own.

## SH27 · Dnene195 done: Core types carry an id (2026-12-21, on nene)

**What changed.** `Geng.Core.Type`'s five constructors each carry a
`meta : TypeMeta`, `{ id, height, closed, named }`, and a type is built only
through `tVar`, `tCon`, `tFun`, `tRecord` and `tForall`, which work the meta
out from the children's: the binary's `Core.Type` and its `intern` (D743,
D744) in Geng's form. Matching is as before; `TVar` is now a record,
`{ name, meta }`. `Eq` compares ids. `Ord` is the derived order it replaces,
the constructors in declaration order, then each one's fields in alphabetical
order with `meta` left out, and answers `EQ` at once when two subtrees' ids
agree. The 171 construction sites and `TVar` matches in 31 files were
rewritten by a script, and 12 record updates (`Core.tCon { c | args = … }`,
which would carry the old `meta`) were spelled out field by field.

**The table** is `Geng.Core.intern : String -> Int`, an `@externPure` with
three forms, each a map from a node's key (a tag, its children's ids and its
own names, every list and name length-prefixed so that no two nodes have
one key) to an id, never emptied:

| runtime | file | how |
|---|---|---|
| node | `src/Ext/CoreTypes.js` | a `Map`, ids `size + 1` |
| native | `src/Ext/geng_core_wire_intern.c` | open addressing on FNV-1a, keys copied out of the heap; no lock, Geng runs natively on one thread (`m3-inplace.md` §IP7) |
| BEAM | `src/Ext/geng_core_wire_types.erl` | a public named ETS table owned by a holder process of its own, so it outlives the process that first asks; an id is claimed with `ets:update_counter` and `insert_new`, so two processes interning one key at once agree, and the loser's number is a gap |

The BEAM form was not in §SH26's plan: `refine`'s suite runs on the BEAM
(`refine-beam`), and the first gate run failed it with `EXTERNS DO NOT SERVE
THE TARGET`. `core-wire` declares `target = ["beam", "js", "native",
"wasm"]`, sorted, since `resolve`'s `bootstrap.js` check compares the list
as written with the front end's, which sorts it.

**What uses the ids.**

- `InPlace`'s five type predicates (`holdsRec`, `holdsEither`,
  `holdsAffine`, `canHoldTransient`, `canHoldBuffer`) read one `TypeFacts`
  record from a `Dict Int TypeFacts` made once per program over every type
  its expressions and binders have, each entry from its children's: the
  binary's `_typeInfo`, `_trInfo` and `_bufInfo`. A type not in the table is
  answered by the same rules, from its children's facts.
- `FoldSpec.isClosed` and `Specialize.isClosed` are `Core.typeClosed`;
  `Erase.hasAlias` is `Core.typeNamed`.
- The wire writer's type table is keyed on `Core.typeId`, both what a module
  mentions and the index the emitter looks a type up in. The entries are
  still ordered by height and then by `typeSortKey`, over the content, so
  the order the ids were made in reaches nothing written.

- `FloatIn` asks `Affine.mayHoldBy`, over an `Affine.Holding` made the same
  way per program: `mayHold`'s answer by `Core.typeId`, each from its
  children's. Its answer depends on the program's affine declarations, so
  it cannot be a flag in the meta. At 4,096 `floatin` went from 6.6 s to
  0.63 s without its write (0.32 s at 1,024), its output byte for byte the
  same at both sizes. The first reading of the chain had put `floatin` at
  0.14 s, which was the next pass's time.

- `Walk.typeEq`, the Haskell's `==` (`InPlace`, `Mutual`, `Quad`), is
  `Core.typeId a == Core.typeId b`; `FoldSpec.tyVars` and `Linked`'s
  `monomorphic` answer a closed type without walking it.

**A strict default.** `InPlace`'s table first looked a child up with
`Maybe.withDefault (factsOf p c) (Dict.get … below)`, and Geng evaluates
the default whether the look-up finds the child or not: every entry walked
its whole type against the empty table, 529,457 misses at 1,024 for
`inplace` alone, and the table bought little (`appends` 11.2 s to 4.7 s
where it should have bought more). Looking the child up through
`factsOf { p | facts = below }` took `appends` at 4,096 from about 15 s to
7.3 s without its write, the output the same.

`Specialize`'s witness keys are still strings (D746 would make them ids):
its `demandGo`, `matchT` and `nameOf` are what still grows faster than the
program, about 0.5 s at 4,096 under the profiler.

**Measured,** the native pass chain on `type-depth` (each time is the
pass's with its write, but `floatin`'s second, which is without; before is
the chain with the meta and nothing using it yet):

| pass | 1,024 before | 1,024 after | 4,096 after |
|---|---|---|---|
| specialize | 0.52 s | 0.50 s | 3.3 s |
| foldspec | 0.39 s | 0.25 s | 0.45 s |
| inline | 0.94 s | 0.81 s | 3.4 s |
| floatin | 0.69 s | 0.55 s, then 0.32 s | 5.3 s, then 0.63 s |
| inplace | 2.2 s | 1.7 s | 7.1 s |
| drop | 3.6 s | 1.6 s | 7.1 s |
| appends | 11.2 s | 4.7 s | 16.6 s |

The scaling point that failed, `source/type-depth` at 4,096 on native-make
and native-bin, built in 55 s after the first three steps, where it went
past the 120 s `POINT_LIMIT`, and then failed the bound instead: its
instructions above the size-2 baseline (174.2 G, the same to 0.1% over
three runs: since the cut the worker's fixed cost is in every native
build) grew 7.72 and 9.06 times a step. Measured three times, 1,024 was
224.3 G twice and 238.0 G once, so the first ratio was 4.7 with an outlier
and the second was real, 6.15. After the strict default, `typeEq` and the
closed short cuts:

| size | instructions | above the baseline | ratio |
|---|---|---|---|
| 2 | 174.2 G | | |
| 256 | 183.7 G | 9.5 G | |
| 1,024 | 218.8 to 220.3 G | 45.3 G | 4.8 |
| 4,096 | 396.7 to 407.5 G | 228 G | 5.0 |

and 22 s at 4,096. One run at 256 counted 214.4 G, the first after a
rebuild. A compile probe's baseline and each of its points are one run
each (`one_series`), so one run like it fails the gate; the margin left
under 6 is small. Every stage of the chain at 1,024 is byte for byte the
chain's before the change, after each of the three steps (the meta alone,
`InPlace`'s table, the flags and the writer).

**The gates.** All but `fmt-fuzz` (no syntax changed) were run: 19 of 22
passed the first time. `suites` failed `refine-beam` and `resolve` failed
`bootstrap.js`, the two fixes above; `scaling` was not reached. After the
later fixes `bench/passes` holds `specialize`, `foldspec`, `mutual`,
`floatin`, `inplace`, `drop` and `appends` to the binary on every corpus
case (1,052, 1,650 and 711 stages on node, natively and on the BEAM), and
the second run of every gate but `fmt-fuzz` passed 21 of 22. `scaling`
failed there with eight timeouts at the largest sizes (`custom-type` and
`derive` at 16,000, `derive-types` and `records` update at 4,000,
`declarations` chain at 64,000), run beside `run` and `optimize`; three of
them alone took 25 to 40 s, and `scaling` alone passed, 1,585 counts judged
and 0 failures. Since the cut a native build's points are tens of seconds of
node each, so the 120 s limit has less room under load than it had: the
scaling gate is one to run by itself.

## SH28 · P3 step 7: measured (2026-12-21, on nene)

Measured on nene's 32 cores, node 22.24.0. The front end's Core was staged
afresh at HEAD (`GENG_STAGE_WRITE=front:`, 321 modules, 13 MB). Each
measurement was taken with nothing else running, and a pass's time is best
of two.

**A build of `compiler/`** in a copy beside it, `node app make Main` with the
tree's backend and standard library, at HEAD and in a worktree at 4fb5f01a7
(the last commit before the cut):

| | before the cut | after the cut |
|---|---:|---:|
| warm, nothing changed | 12.1 s wall, 23.5 s user | 38.1 s, 53.0 s |
| cold, empty `.geng` and `GENG_HOME` | 26.0 s, 48.1 s | 60.9 s, 90.0 s |
| peak RSS | 1.5 to 1.7 GB | 4.3 GB |

Before the cut the build is §SH18's again (12.09 s and 25.80 s). The cut adds
26 s to a warm build, which is §SH19's estimate ("some 25 s ... until the
host is native"). A warm build still runs every pass, since they are
whole-program; the passes take about 24.5 s of it and erasing 4.2 s (below).

**The passes on the front end's Core**, through the bench driver: on node, and
natively. The native driver is the node one with `Os.File`, `Os.Directory`
and `Os.Env` in place of `FileSystem` and `Node`, built under clang as
`bench/js/native` is. Every stage it writes is the node driver's byte for
byte, and the last stage of each list is the binary's. The binary's time for
a pass is the difference between two cumulative runs from `front`, as §SH19
measured it, so a step under 0.1 s is within its noise. The totals leave the erase out.

| pass | binary | Geng, node | Geng, native |
|---|---:|---:|---:|
| erase (read, erase, write) | 4.5 s | 4.2 s | 1.6 s |
| specialize | 0.39 | 2.35 | 0.49 |
| foldspec | 0.90 | 2.12 | 0.70 |
| transient, arraypop | 0.02 | 1.00 | 0.29 |
| inlinematch | 0.76 | 2.94 | 0.89 |
| float, floatin, mutual | 0.50 | 2.18 | 0.73 |
| tailcall, case | 0.34 | 1.13 | 0.37 |
| inplace | 3.75 | 12.81 | 6.26 |
| **node's list** | **6.7** | **24.5** | **9.7** |
| mono | 0.68 | 0.97 | 0.60 |
| inline | 2.15 | 7.62 | 2.24 |
| inplace, in native's list | 5.19 | 17.38 | 11.57 |
| drop | 5.26 | 17.20 | 14.70 |
| appends | 26.50 | 155.9 | 199.8 |
| **native's list** | **42.5** | **209** | **233** |

On node's list Geng takes 3.7 times the binary's time on node and 1.5 times
natively; most passes run three to five times faster natively than on
node. **`inplace`, `drop` and `appends` do not:** natively they take 0.67,
0.85 and **1.28** times their node times, and `appends`, 200 s, is 7.5
times the binary's. A native compiler is Dnene187's end state, and
Gilbert's aim is that native beats node, so this is the one result here
that asks for work. §SH29 profiles it.

**Pretenuring (§SH23's question).** `appends` alone on node: 158.8 s and
161.4 s as it is, 151.5 s and 153.7 s with `--no-allocation-site-pretenuring`.
That is 5%, not the bimodal 77 s against 102 s of §SH23, so the worker keeps
V8's default.

**`appends` on node (§SH22's question).** 155 s, against 33 s for the binary
on this input (its read and write included). Its time is spread over the
walk the fixed point repeats (`fixFacts` 107 s inclusive, `definition`,
`walkS`, `letsS`, `caseS`), `Dict` updates and the collector (21%), with
no one function in front. The fixed point is the binary's and already walks
again only the definitions whose callees' facts changed. Nothing about it
is quadratic in a way the corpus or the scaling probes show (§SH27): it is
the ratio between Geng and the Haskell, as large as it is because
`appends` is the binary's slowest pass too.

**What is open.** Native `inplace`, `drop` and `appends` (§SH29), and
`Specialize`'s string witness keys (§SH27). The `precut` worktree is kept
until §SH29, since it is what "before the cut" is measured with.

## SH29 · Native `drop` and `appends`: the minors' weak list (2026-12-21, on nene)

§SH28 found `inplace`, `drop` and `appends` no faster natively than on node.
They are not slow natively. What is slow is the native runtime's minor
collection, in one of its steps.

**Alone, cold.** In §SH28 each pass ran in one process after the ones before
it. Run first in a process of its own, natively, `drop` takes 138 s (15 to
22 s in the chain) and `appends` runs past 30 minutes (200 s in the
chain). On node the two times are the same either way. The runtime's
reports for `drop` then `appends` in one process (`GENG_GC_PAUSES`,
`GENG_NURSERY_STATS`): 67,169 minors, 276 s of the run's 320 s, and 27
full collections, 5 s. The early minors take 10 to 16 ms each while
promoting about 150 KB, and at the most 723,694 objects are remembered
weakly at once (`cells_most`).

**Which step.** `minor_scan` timed by step, in a scratch build of the
runtime, `drop` alone:

| step | time | items |
|---|---:|---:|
| the stack, the statics and the `ANY` objects | 0.19 s | |
| the pinned candidates | 0.25 s | |
| scanning the pinned objects | 0.09 s | 1,560,669 |
| the remembered slots, weak and not | 0.01 s | 253,350 |
| **the old objects remembered weakly** | **130.8 s** | **4,460,555,794** |
| the old objects the barrier remembered | 0.01 s | 1,263 |
| what was copied | 2.28 s | |

D766 remembers an old object weakly when, after it is scanned, it still
points at a pinned young object. A pinned object stays pinned as long as a
word of the stack names it, which is the whole of a deep walk, and every
object promoted meanwhile that points at it joins the list. Every minor
reads every object on the list whole, whatever it frees. D735 sized the
nursery so that what a minor scans in any case, the stack and the pinned
objects, is at most what the program allocates before the next minor. The
remembered lists were left out of that.

**Tried: the budget counts what the remembered lists make a minor read**,
every remembered slot's word and every remembered old object's bytes, weak
or not, beside D735's roots and pinned bytes, at one times, as D735 has
it. The change was the budget's sum in `minor_scan`, in `geng.c`, embedded
by `./harness/native.py --embed`. Each pass alone, on the front end's Core,
the same bytes:

| alone, natively | before | the budget counts the lists | 4 times the rescanned bytes | node |
|---|---:|---:|---:|---:|
| `drop` | 138.5 s | 21.2 s | 9.5 s | 17.2 s |
| `appends` | over 30 min | 188 s | 79.6 s, 5.0 GB peak | 156 s |

At one times the weak list is still most of what is left: 15.7 s of
`drop`'s 21.2 s and 142 s of `appends`' 188 s.

**It is not taken: the gates refuse it.** Every gate but `scaling` and
`fmt-fuzz` was run with it. `accept/remembered-pinned-copies` on `geng-c`,
in `run` and in `optimize`, peaks at 512 MB, where the case says at most
130 MB. That case is D766's: two folds copy an array of 12,000 records a
step, each copy too large for the nursery and so allocated old, holding
young records. Built as the harness builds it, with UBSan, it is 525 MB on
each of three runs alone, with the nursery at 7,928 chunks (254 MB) and
Boehm's heap at 517 MB; without UBSan it is 95 MB, which is why a plain
build did not show it. What grew the budget is not the weak list. Counted
in a scratch runtime without the change (§SH30), the case remembers no
object weakly at all; what its minors read is the list of objects allocated
old since the last minor, 39,507 copies of 3,406,886,072 bytes in all and
up to 10,106,768 bytes in one minor. A minor reads each of those once, as
it would copy a young object, and the change counted them as if they were
read again at every minor; a larger nursery then holds more copies to count
at the next. The other failure, `simulation`'s recording of `hello-native`,
is the runtime's change in the program it records. The budget change was
taken back, and `geng.c` is as it was.

A budget that counts only what is read again, the weak lists, would
likely pass the case, which has no weak object; it was not tried, since at
one times it still leaves the weak list most of the time. What would take the cost away is not reading a weakly remembered
object again while nothing it points at has moved. A pinned object does
not move, so an old object pointing only at pinned ones has nothing to
update until one of them is copied, and a list that costs nothing has no
time for the budget to buy. That is the next piece of work, on this branch
(Gilbert, 2026-12-21), surveyed first.

**Where it goes.** `internal/c-backend/runtime/` is unchanged since
v0.1.0, so a change to it would apply to `0.1_fixes` as it is. It lands on
`compiler` for 0.2.0, and whether to carry it to 0.1.x is decided when it
is done (Gilbert, 2026-12-21).

## SH30 · Not reading a weak object again while its targets stay pinned: survey (2026-12-22, on nene)

§SH29 left the weak list as most of native `drop` and `appends`. This
section measures what a minor's reads of that list do, and proposes how to
stop the reads that do nothing. Nothing here is built yet.

**What the reads do.** A scratch runtime (not committed) counted, at each
minor, every weakly remembered old object it read: its bytes, whether
`scan` changed any of them, and the distinct young objects its words point
at. The same Core as §SH29, natively:

| | `drop` alone | `drop`, then `appends`, one process |
|---|---:|---:|
| minors | 11,390 | 67,169 |
| weak objects read | 4,460,525,108 | 8,861,900,973 |
| bytes read | 245.6 GB | 771.3 GB |
| reads that changed nothing | 4,459,199,585 (99.970%) | 8,857,108,940 (99.946%) |
| young words in them | 4,748,608,320 | 13,173,718,605 |
| distinct young targets, a minor, mean | 9.0 | 15.8 |
| distinct young targets, a minor, most | 76 | 345 |
| weak objects at once, most | 723,652 | 723,652 |

(A young word is any word of the object that points into the nursery,
read conservatively, so it is at least what `scan` sees.) The list is
hundreds of thousands of old objects pointing at a handful of pinned ones:
the nodes a deep walk promoted while a word of its stack named their
parent. Nearly every read finds the same pinned pointers and changes
nothing.

**Why a read can be skipped.** An object is on the weak list because, after
the minor that scanned it, it still points at a young object, and every
young object left after a minor is a pinned one. A pinned object does not
move. Until one of its targets is no longer pinned, a weak object's young
words are what they were, and reading it again changes nothing, unless the
program stored a new young pointer into it. A store into an old object goes
through the write barrier (`geng_write_barrier`, `geng_write_barrier_slot`,
`geng_array_written`, the transient's `geng_remember_object`), which
remembers the slot or the object on a list of its own. So a weak object
needs reading only at a minor where one of its targets is not pinned, and
then that minor copies the target and the read moves the pointer.

**The proposal.** Index the weak objects by target:

1. When `remember_again` puts an object on the list, the words `scan` found
   young are its targets; the entry goes under each, in a map from a
   target's address to the entries under it, in malloc's memory as the
   cells are, so that it keeps nothing alive.
2. At a minor, after the pinning, each pinned object is looked up in the
   map and its targets marked as held. Every target not held is taken out,
   and the entries under it are read as now: forwarded, and put back under
   whatever young targets they still have, or dropped. A held target's
   entries are not touched. The cost is the pinned objects, the targets and
   the entries of a target that moved, not the list.
3. An entry under several targets (1.07 young words an object in `drop`,
   1.49 in the chain) is read once a minor however many of its targets
   moved: a minor stamp on the entry, as `cell_keep` stamps cells now.
4. A cell is held while any entry of it is in the map, by a count, in place
   of `cell_keep` touching every carried entry at every minor, which is
   itself a pass over the whole list. A cell Boehm clears, its object dead,
   is found when one of its targets moves, and its entries are dropped then.
   Until then an entry costs its bytes in the map and nothing at a minor.
5. The budget is left as D735 has it. The lists then cost what moved, which
   is the program's own work.

The weak slots, an old array's slots kept the same way, are left as they
are: `drop` reads 253,350 remembered slots, weak and not, in all
(§SH29), next to nothing.

**How it is checked.** Today's whole read would hide a store that missed
the barrier, for an object on the list; the index would not. Under
`GENG_GC_STRESS`, the `geng-c-gc` target's build, every held entry is also
read and the runtime crashes if the read changes a word, so that the corpus
at a collection every 250 allocations holds the claim that skipping is
safe. `remembered-pinned-copies` and the D766 cases bound the memory; the
`scaling` gate and `drop`'s and `appends`' times, alone and in the chain,
say what it bought.

**What it should buy.** In `drop` the list is read at about 29 ns an
entry, of 55 bytes on the mean (130.8 s over 4.46 billion reads, §SH29). The entries
read under the index are the 0.03% whose read changed something, about
1.3 million in `drop`, with a lookup for each pinned object (137 a minor in
`drop`). That would take the weak list from 130.8 s to under a second in
`drop`, and `drop` alone from 138 s to about 8 s, below node's 17.2 s; it
is an estimate from the counts, to be measured.

**Where it goes.** As §SH29: `runtime/geng.c` on `compiler`, for 0.2.0;
whether to carry it to `0.1_fixes` is decided once it is measured.

**For Gilbert:** the index by target, with the stress check, as
Dnene197?

## SH31 · Dnene197 built: a weak object is read when a target moves (2026-12-22, on nene)

**Dnene197 · A weakly remembered old object is listed under each pinned
object it points at, and a minor reads it again only when it does not pin
one of them** (Gilbert, 2026-12-22, on §SH30). It is in
`internal/c-backend/runtime/geng.c`, embedded in the compiler by
`./harness/native.py --embed`, as §SH30 proposes:

- An entry is `weak_entry`: its own disappearing link, the object's
  header, and the minor that last read it. Entries are in chunks that never
  move, as the cells are; the cells are left to the weak slots.
- `scan` keeps the young objects an old object still points at (`TARGET`,
  inside `FORWARD`, a view's block and a string's buffer), and
  `remember_again` lists the entry under each of them in `N.targets`, with
  an index of the targets by address made again at each minor.
- A minor, after pinning, keeps every target it pins and reads the entries
  under each target it does not, once each whatever else they are under
  (`weak_read`). An entry read again that still points at a pinned object
  is listed under it again; one that does not, or whose object Boehm found
  dead, is dropped and its place reused. A listing left in a target's list
  for an entry dropped or reused costs a skip, or a read that is harmless,
  when that target moves.
- Under `GENG_GC_STRESS` (`weak_check`), after every list has been read,
  every entry left unread is read too, and the runtime crashes if that read
  changes a byte.

**What the stress check found while it was built.** Two things, the
second a hole in Dnene197 as first written:

1. The check ran before the barrier's list of old objects to read whole,
   and `embed`'s `json-test-suite` crashed in it, on 3 runs of 3: a
   transient's old object, written since the last minor, is on that list
   and is read later in the same minor. That was the check in the wrong
   place, not a missed store. It runs last now.
2. A layout's field that points into what the field before it points at
   (D1014) is taken again from that field, and through an old view into a
   young block it stays young, but `scan` neither answered young for it nor
   named the block. Under Dnene197 an old object with such a field would not
   be read when the block moved. The block is now a target, and the object
   young. Before Dnene197 the same object, unless something else kept it on
   the list, was not remembered at all; this was found by reading the code,
   and no case was seen to fail from it.

**Measured.** Natively, on the front end's Core, as in §SH28 and §SH29:

| | before | Dnene197 | node |
|---|---:|---:|---:|
| `drop` alone | 138.5 s | 5.7 s | 17.2 s |
| `appends` alone | over 30 min | 48.2 s | 155.9 s |
| in native's list: `inplace` | 11.57 s | 5.63 s | 17.38 s |
| in native's list: `drop` | 14.70 s | 5.59 s | 17.20 s |
| in native's list: `appends` | 199.8 s | 48.6 s | 155.9 s |
| **native's list** | **233 s** | **67.6 s** | **209 s** |

The binary takes 42.5 s for that list, 26.5 s of it `appends`. Every
pass's output is byte for byte what it was. A minor now reads 1,325,525
weak entries in all in `drop` alone, which is the 1,325,523 reads §SH30
counted as changing something. Peak memory: `drop` alone 1.46 GB, `appends`
alone 3.38 GB, the whole list 3.28 GB. `remembered-pinned-copies`, built as
the harness builds it, peaks at 36.6 MB, under its bound of 130.

**The gates.** Every gate but `fmt-fuzz` passed, with `scaling` run alone
after the rest (0 failures). `simulation`'s recording of `hello-native` was
made again, since the program it records holds the runtime. In the full run
`browser` failed `navigation-no-links` on WebKit, as a script, once. That
case passed alone 3 times of 3, and the whole `browser` gate run alone
passed (280 of 280). The browser runs JavaScript, which this change does not
touch.

**What is left.** `appends` is still 48.6 s natively against the binary's
26.5 s, and native's list 67.6 s against 42.5 s. Natively the passes in Geng
are now faster than on node, which is the bar (§SH28). Whether Dnene197
goes to `0.1_fixes` is Gilbert's to decide: `runtime/` there is as it was at
v0.1.0, so the change applies as it is.

## SH32 · Native `appends`: a walk the binary never forces (2026-12-22, on nene)

§SH31 left native `appends` at 48.6 s, against the binary's 26.5 s.

**Where it goes.** `appends` alone natively under callgrind: 892.7 billion
instructions, 91.7% in `appendFacts` and 85.6% in its `fixFacts`, the
fixpoint over every definition's facts, which walks each definition
(`definition`) once and then again whenever what it reads changed. Two
`fixFacts` (the second after D1059's copies) take 136 rounds between them,
and rewalk 31,863 definitions after the first 31,840; each `definition`
walks its body 1.8 times on the mean, to its own fixpoint. The binary does
the same walks, the same number of times. `definition` has two callers in
`fixFacts`, and the one asking for the result's freshness (`freshOf`, a walk
that takes every parameter as exclusive) was 42.1% of all instructions.

**What the binary does not do.** A round reads a definition's freshness
only as `old && fresh` (`next.fresh`), and `old`, once False, stays False.
In the Haskell pass the freshness is a thunk, never forced for a definition
whose `fresh` is already False; in Geng the record is built whole, and the
walk ran for every definition in every round. `walkOne` now runs it only
when the definition's `fresh` is True, which is the value the binary reads.
A freshness kept from an earlier round (`rewalk` for a change of `excl`
only) was worked out under facts whose `fresh` was True whenever it is now.

| natively | before | now | binary |
|---|---:|---:|---:|
| `appends` alone | 48.2 s | 34.3 s | 26.5 s |
| in native's list: `appends` | 48.6 s | 34.3 s | 26.5 s |
| **native's list** | **67.6 s** | **52.8 s** | **42.5 s** |

Every pass's output in native's list is byte for byte what it was, and
`bench/passes/run.py --keep --passes appends --reports GENG_APPEND_REPORT
GENG_DUMP_PASSED` holds `appends` to the binary on all 275 `geng-c` stages,
its report and dumps too; `geng-c` and `geng-c-gc` over the corpus, and
`geng-c` with `--optimize`, pass. Node's list has no `appends`, so a build
on node does not move.

**What is left**, in the same profile and still to be done, none of it a
pass the binary skips:

- About 22% of the instructions are allocating and collecting: `appends`
  alone allocates 238 GB, 233 GB of it young, over 55,779 minors, of which
  6.5 GB is promoted.
- `Dict` inserts are 16.6% inclusive. The mentions and taints are keyed by
  strings built for each one (`mentionKey`, 3.1% inclusive, `taintGroupKey`
  1.4%, `String.fromInt` 3.2%), where the Haskell pass keys a `Set` by the
  values' own order. A record is a `Dict` key in Geng, by the derived order
  (fields alphabetically, constructors as declared), so the strings could
  go, for perhaps 5%; the order a `Dict` of them is walked in changes, which
  the byte-for-byte check would say if it matters.

## SH33 · Native `appends`: what it allocates (2026-12-22, on nene)

§SH32 left a fifth of native `appends` in allocating and collecting. Its
young allocation, `GENG_NURSERY_STATS`, alone on the front end's Core: 233
GB before §SH32 and 170 GB after it, of which 5.3 GB is promoted, over
40,749 minors.

**Who allocates.** The allocator's fast path is inlined, and its slow path
(`geng_alloc_slow`) runs once a 32 KB chunk, so its callers in §SH32's
callgrind run say who allocates the bytes: arrays (`geng_array_alloc`) 15%,
string appends 12%, `Dict`'s nodes (`balance`, `setHelpT`) 13%, and the
rest the walk's own records, spread thin. Of the 1.09 billion arrays, two
shapes stood out:

- `letsS`'s `flowOut`, which rebuilds a `let`'s flow for each place it
  binds, every element not bound there its own one-element array: 118
  million arrays from 6.5 million calls, 5.1% of the instructions, when the
  flow holds no place bound there almost every time.
- `normalExcl`, 27 million calls, each filtering, sorting by length,
  building and sorting again by a string key for each path (`pathKey`),
  where nearly every set of paths is empty or one path, its own normal form.

Both now return what they were given in those cases, which is what the
whole computation returns there. The string keys of `mentionKey` and
`taintGroupKey`, the rest of the string bytes, are as they were (§SH32).

| `appends` alone, natively | young | time |
|---|---:|---:|
| §SH32 | 170 GB | 34.4 s |
| `flowOut` and `normalExcl` | 161 GB | 32.8 s |

The pass check holds `inplace`, `drop` and `appends`, which share both, to
the binary on all 263 `geng-hs` and 825 `geng-c` stages, with their
reports and dumps (`bench/passes/run.py --keep --passes inplace drop
appends --reports ...`); the corpus on `geng-c`, `geng-c-gc` and
`geng-hs`, and with `--optimize` on `geng-c` and `geng-hs`, passes.

**The nursery.** The same pass with `GENG_NURSERY` set, before these two:

| nursery | time | minors | promoted | full collections |
|---|---:|---:|---:|---:|
| 4 MiB, the runtime's | 34.4 s | 40,749 | 5.3 GB | 18 |
| 32 MiB | 30.5 s | 5,086 | 3.3 GB | 12 |
| 128 MiB | 31.3 s | 1,269 | 2.2 GB | 7 |

A larger nursery promotes less of what dies soon after, and 32 MiB is the
best of the three. The runtime's default is every native program's, with
its memory and its pauses, so it stays; how a program sets its own is §SH34.

## SH34 · Dnene198: an application says its nursery (2026-12-22, on nene)

§SH33's nursery measurement left the size the native compiler wants, 32
MiB, with nowhere to say it but `GENG_NURSERY` in the environment of every
run. Gilbert chose a compiled-in default from the manifest (2026-12-22).

**Dnene198 · An application's `[native]` table says its nursery, as
`nursery-mib`,** a whole number of MiB from 1 to 256. Its build passes
`-DGENG_NURSERY_DEFAULT=<bytes>` to the program's C, and `geng.c`'s
`BUDGET` is that, or 4 MiB without it. `GENG_NURSERY` still decides at run
time, so the person running a program has the last word without building
it again; a setuid or setcap program reads none of the runtime's variables
(N4), and starts with its compiled-in size. The rules are `subsystem`'s
(Dnene37):

- a package that says it is refused when its manifest is read, since a
  package is linked into a program and the program says how large its
  nursery is (`corpus/reject/native-nursery-in-package`);
- an application built for another target that says it is told `[native]`
  is for native, as for the table's other keys (D891);
- a value outside 1 to 256 is refused with the value. The runtime reserves
  512 MiB for the nursery, and a budget past half of it leaves no room for
  the chunks a minor keeps.

A build without the key passes nothing, so its commands, and every corpus
case's, are what they were. MiB and not bytes, since the sizes worth
choosing are whole MiB and a byte count is easy to get wrong by a factor
of 1,024; the variable stays in bytes, as it was.

**Why the compiler reads the key twice.** `Compiler.Outline` reads and
checks the key, but `AppOutline` has no field for it. Stage 1 of the
compiler is built against 0.1.0's standard library (Dgmk103), whose
`AppOutline` has no such field, and stage 2 against the branch's: a record
literal with the field breaks stage 1, and one without it breaks stage 2.
This is the first change to `std/compiler-node` since 0.1.0, so the
problem had not come up. `Terminal.Native.nurseryOf` reads `geng.toml` a
second time for the key alone, and goes when stage 0 is a release whose
`AppOutline` has it (register, M4). `toToml`, which writes a whole
manifest, is only `geng init`'s, and the commands that change a manifest
edit its text (`Toml.Edit`), so a manifest keeps its key through them.

`GENG_NURSERY_STATS` now reports `nursery_least_bytes`, the budget the
program started with. The `native` gate builds `harness/native-lines`
without the key (4 MiB), with `nursery-mib = 8` (8 MiB), and with 8 and
`GENG_NURSERY` at 2 MiB (2 MiB), and requires 0 and 300 to be refused.

The nursery's comment in `geng.c` now names `BUDGET`, and
`bench/sweep/canaries/d592.patch`, which carries that comment as context,
carries the new one; `scaling`'s `canary/nursery-record` failed to apply
until it did. Every gate but `fmt-fuzz` passes, `scaling` alone.

`compiler/geng.toml` does not say `nursery-mib = 32` yet: the front end
runs on node until the host is native (Dnene187), and the key is refused
off native.

## SH35 · P3 done (2026-12-22, on nene)

P3 was to be done when every build stops the binary at Core as lowered
(§SH8). It has since the cut (§SH25, Dnene193): the binary stops at `front`
for every target, and the worker runs the passes, the link and the reports
in Geng, each held to the binary's bytes by `core-golden`'s `passed/`,
`mono/` and `link/` and every other gate. What step 7 asked for (§SH28) was
native `inplace`, `drop` and `appends`, which ran no faster natively than on
node. §SH29 to §SH33 found why and fixed it.

**Measured**, native's list of passes on the front end's own Core, in the
scratch drivers §SH20 made (the native one under the devbox's clang), each
pass's time by the drivers' own clocks and the outputs compared byte for byte
with the binary's at every stage:

| pass | binary (§SH28) | Geng native, §SH28 | Geng native, now | Geng node, §SH28 | Geng node, now |
|---|---:|---:|---:|---:|---:|
| `inplace` | 5.19 | 11.57 | 5.17 | 17.38 | 15.99 |
| `drop` | 5.26 | 14.70 | 5.28 | 17.20 | 15.91 |
| `appends` | 26.50 | 199.8 | 33.39 | 155.9 | 103.6 |
| **native's list** | **42.5** | **233** | **49.8** | **209** | **155.1** |

Natively the list takes 1.17 times the binary's time, and every pass is
about three times faster than on node; `inplace` and `drop` take the
binary's own time. `appends` is the gap that is left, 6.9 s, in the
allocation and the string keys §SH32 and §SH33 describe, which wait until
the host is native, when a build's time is held to it.

**Left from P3, in the register:** the lint question about `float`
(§SH20), `Specialize`'s string witness keys (§SH27), the compiler's
`nursery-mib` read (§SH34), and `nursery-mib = 32` for `compiler/` when the
host is native (§SH33). None is P3's done-when, and none blocks P4.

## SH36 · P4 surveyed: the front (2026-12-22, on nene)

P4 moves what the binary still runs: everything from a module's text to its
Core as lowered, the interfaces and dependency cache, the build of a
project's modules, `docs.json`, the package commands and the reports. When it
lands the binary is no longer started (§SH8). This section measures what
that is today, says which oracle holds each piece, and proposes the order.

### What is left in Haskell

`wc -l`, sources only, on the branch today:

| piece | Haskell | lines | what it does now |
|---|---|---:|---|
| parse | `Parse/` | 10,667 | the binary's own parse of every module. The Geng parser (`std/compiler`, 7,657 lines without its letter tables) parses the same programs, held to it by `fmt` (D86), and is what `geng fmt`, `geng doc` and the docs read |
| canonicalize | `Canonicalize/` | 7,867 | names, imports, the environment, instances declared (D122), `NodeId` numbering |
| constraints | `Type/Constrain/` | in `Type/`'s 7,470 | the constraint the solver reads. P1's `GENG_DUMP_SOLVE` writes it (`schema/geng/solve/v1.proto`) |
| solve | `Type/Solve`, `Unify`, `UnionFind`, `Occurs`, `Instantiate`, `Type/Type` | in `Type/` | **ported in P1** as `internal/solve` (6,195 lines beside `v1.proto`'s 3,760), byte for byte on 920 modules |
| instances | `Type/Resolve` | 1,227 | §G23's elaboration, defaulting rounds |
| nitpick | `Nitpick/` | 779 | patterns, capabilities (D258), literals, `main` |
| lower | `Core/Lower/`, `Optimize/DecisionTree` | 2,517 + 476 | `Can.Module` and the node types to Core |
| interfaces, packages | `Gren/` | 3,615 | `Interface` (338), `Docs` (1,183), module and package names, versions, constraints, kernels |
| reports | `Reporting/` | 14,110 | `Error/Syntax` 6,720, `Error/Canonicalize` 2,324, `Error/Type` 2,113, the rest small; and `Doc`, the renderers |
| the JSON command | `Json/` | 1,175 | the command the front end sends, and `docs.json` |
| the builder | `builder/src` | 8,667 | `Build` 1,227 (the module graph, `.greni` and `.grenc` beside each module, the refinement handshake), `Details` 1,204 (the dependencies' cache, one `Data.Binary` file of interfaces, Core, kernels and docs), `Generate` 1,393, `Reporting/Exit` 1,873 (the build's own errors), `Deps/Diff` 472 |
| the command line | `terminal/` | 1,653 | `make`, `docs`, `package validate`, `bump`, `diff` |
| `Compile.hs` | | 492 | the per-module pipeline: canonicalize, number, capabilities, solve, check node types, instances, contexts, nitpick, literals, `main`, lower |

About 52,000 lines, with the solver's share already ported. Two pieces in
the tree no longer run: `Generate/` (6,441, the JavaScript, cut in P2) and
`Core/Pass/` (12,339, cut in P3). They stay until P5 takes the Haskell out,
since nothing gains from taking them out piecemeal.

### Measured: what the binary's front costs

A cold build of `compiler/` (its 87 modules and every package it uses), in a
copy of the tree with a `GENG_HOME` of its own, under `systemd-run
MemoryMax=24G`, node 22.24.0, the binary as built today:

**The build:** 25.2 s wall; the binary 24.8 s wall, 20.5 s user and 6.1 s
system CPU, 1.20 GB peak. Its wall time is the build's, since it waits
through the refinement handshake and the worker's passes.

**The binary's own work is about 3.4 s of it.** `perf record` on the
shipping binary, its samples grouped by the module of each symbol: 71.5% of
them are the runtime, its parallel collector's 32 threads spinning on locks
(`acquire_spin_lock_slow_path` alone is 3.5%) and the scheduler, and 9.3%
are libc. What is left, 12.8% of 26.6 s of CPU:

| share of all samples | what |
|---:|---|
| 2.9% | writing Core to the wire for the worker (`Core.Wire.Encode`) |
| 2.5% | the solver and `Type/Type` (node types to both forms) |
| 2.0% | `containers`, called from all of them |
| 1.8% | `Core.AST`: type interning and comparison |
| 1.6% | the parse |
| 0.8% | `Core.Refs` |
| 0.6% | `Data.Utf8` and `Data.Name` |
| 0.2% each or less | lowering, canonicalize, constraints, JSON, interfaces, nitpick, reports, instances |

A profiling build (`--enable-profiling`, top-level cost centres, a build
directory of its own) puts the same order on it, on one capability: of a
16.4 s mutator, the wire 8.5 s, the solver 3.3 s, lowering 1.4 s, the parse
0.9 s, interfaces 0.5 s, `Core.Refs` 0.5 s, canonicalize 0.35 s, reports,
constraints, JSON and instances 0.2 s each, nitpick 0.07 s. Its cost
centres keep GHC from inlining the small functions the wire encoder is made
of, so it is five times `perf`'s total and overstates the wire; the order is
what it says.

**puritty's `Main`**, the largest module there is, is the solver's (§SH12):
14.1 s of the Haskell's solve in a build of 120 to 150 s, which the port
does natively in 14.6 s.

What this says for P4:

- **On ordinary code the front is small next to the rest of the build.**
  At the ratios P1 and P3 measured (Geng natively about the Haskell's speed
  on the solver, 1.2 times on the passes; node three to five times), the
  front in Geng would take about 4 s natively and 14 to 17 s on node on
  `compiler/`, where the passes after it take 49.8 s natively (§SH35). That
  is an estimate from the ratios, not a measurement.
- **A fifth of the binary's work goes away rather than being ported:** the
  wire write, and the worker's read of it (`read` in the passes' bench,
  0.5 s natively for the front end's program), which exist only because the
  front and the rest are two processes.
- **The type checker on a large module is the one place the front is
  expensive**, and P1 has already measured it.
- **`-N`:** the binary spends most of its CPU in its parallel collector on
  32 cores. That is a cost of the Haskell, not of the port, and goes with it;
  it says nothing for parallelism in the Geng front, since the 3.4 s of work
  it surrounds is what one thread would do.

### The oracles

| piece | oracle | exists |
|---|---|---|
| parse, accepted programs | `fmt` (D86): Core identical after formatting | yes |
| syntax errors | the reject cases' text | 17 of `Error/Syntax`'s 102 titles have a case; its 296 constructors over 37 types against the Geng parser's 88 over 10 |
| canonicalize and constraints | P1's constraint dump (`GENG_DUMP_SOLVE`), byte for byte: it holds every canonical type, every constraint and the variables' order, which is all the solver reads | yes, as a bench (`bench/solve`) |
| canonicalize's errors | reject cases | 32 of `Error/Canonicalize`'s 68 titles |
| solve | the solve dump's text | ported, P1 |
| instances, nitpick, lower | `core-golden`'s `accept/`: Core as lowered, on 263 cases | yes |
| their errors | reject cases | `Error/Type` 4 of 6, `Instance` 4 of 5, `Literal`, `Main` 3 of 3, `Pattern` 1 of 3 |
| interfaces | none: `Data.Binary`, no gate compares them | no |
| `docs.json` | the `docs` gate | yes |
| the builder's own errors | reject cases | `Reporting/Exit` 8 of 54 titles |
| the build as a whole | `run`, `cache`, `optimize`, `stage0` and the rest | yes |

Of the 269 error titles the Haskell has, 74 have a case. A title is not a
message, either: `Error/Syntax` has 296 constructors under its 102 titles,
each with a message of its own.

### What P4 has to decide

The three §SH8 named, and two more:

1. **The interface format.** The binary writes a `.greni` (`Data.Binary`) and
   a `.grenc` (C10's Core wire) beside each module, and one `Data.Binary`
   file for the dependencies' cache. The Geng front cannot write
   `Data.Binary` and should not. Leaning: a `.proto` schema compiled by
   `geng generate protobuf`, as Core's and the solve dump's are; the
   `.grenc` stays as it is. The interface holds canonical types, aliases,
   unions, classes, instances, binops and capabilities, so its schema is
   most of P1's `v1.proto` already. Since no oracle compares interfaces,
   the gate is that a module built against a dependency read back from its
   interface gives the same Core (`core-golden`) and the same errors, which
   `cache` already holds the binary to.
2. **Parallel builds.** Leaning: none in P4. The front's work on
   `compiler/` is about 4 s natively on one thread, the largest module is
   one module, and a build's time is the passes'. If a measurement asks for
   it later, the worker already runs in its own thread and packages could
   be built in separate processes, as `Terminal/BackendWorker` does.
3. **Syntax errors** (Dgmk102). The Geng parser has a third of the
   Haskell's error constructors, and `Error/Syntax` is 6,720 lines whose
   messages the corpus mostly does not pin. Two ways:
   - *as Dgmk102 says:* corpus cases for every `Error/Syntax` constructor
     the parser can reach first (up to 296, fewer by those it cannot), then the Geng parser's
     errors refined to carry the same contexts, then the renderer ported
     and held to them;
   - *or* the syntax errors excepted from Dgmk102: the Geng parser's own
     errors, with messages written for them, and the cases that pin the
     Haskell's 17 titles re-recorded. Better messages were to wait until the Haskell
     is gone, and this would be the first.
   Leaning: the first, since it is what makes the port checkable, and it is
   the one place a regression in what a user is told would not be seen.
4. **Steps inside the cut.** P4 lands as one cut (§SH8), but each piece can
   be held to its oracle before it: canonicalize and constraints to the
   constraint dump, the solver already is, instances to lowering to
   `core-golden`'s `accept/` with the Geng solver's result, each in a bench
   beside the binary as P3's passes were, and the errors to the reject
   cases. Leaning: yes, in that order, which is the pipeline's.
5. **The handshake and the worker.** The refinement handshake
   (`GENG_REFINE_*`) and the worker's Core read exist because the front is
   another process. After the cut the front hands the checkers and the
   passes Core in memory. Leaning: the front runs in the worker, which
   already has the 1 GiB stack the solver needs on node (§SH12), so the
   command line's thread stays as it is.

### The order proposed

1. **Syntax errors pinned:** corpus cases for the Haskell's syntax
   messages, recorded from the binary (if question 3 goes that way).
2. **Canonicalize and constraints** in Geng, held to the constraint dump on
   the corpus, the standard packages and puritty, as P1 was; their errors
   held to the reject cases.
3. **Instances, nitpick and lowering**, from the Geng solver's result, held
   to `core-golden`'s `accept/`.
4. **Interfaces and the dependency cache** in the new format, and the
   module graph: the builder's work on the command line's side, which
   already resolves packages and reads sources.
5. **The reports:** type, canonicalize, instance and the builder's own,
   held to the reject cases; and syntax, held to step 1's.
6. **`docs.json` and the package commands**, held to `docs` and the semver
   cases.
7. **The cut:** `geng make` no longer starts the binary; every gate.

Each step measures itself on node and natively, as P1 to P3 did, and the
largest of them, steps 2 and 5, can be broken up by module of the Haskell.

### Questions for Gilbert (decided in §SH37)

1. **Interfaces as a `.proto` schema** compiled by `geng generate
   protobuf`, held by `core-golden` and `cache` rather than compared
   byte for byte with the `.greni`?
2. **No parallel build in P4**, revisited only if a measurement asks?
3. **Syntax errors:** keep Dgmk102 for them, with corpus cases for every
   constructor first, or let the Geng parser's own errors and messages
   replace the Haskell's now?
4. **The order above**, each piece held to its oracle in a bench before the
   one cut?
5. **The front runs in the worker**, handing the checkers and the passes
   Core in memory, so the handshake and the wire between them go?

## SH37 · P4's five questions decided (2026-12-22, on nene)

Gilbert took all five leanings of §SH36 (2026-12-22):

- **Dnene199 · A module's interface is a `.proto` schema** compiled by
  `geng generate protobuf`, as Core's and the solve dump's are, in place of
  the `.greni`'s `Data.Binary`, and so is the dependencies' cache. The
  `.grenc` stays as it is. No gate compares the new interface with the old;
  the gate is that a module built against a dependency read back from its
  interface gives the same Core (`core-golden`) and the same errors, which
  `cache` already holds the binary to.
- **Dnene200 · P4 builds modules one at a time**, on one thread. The
  front's work on `compiler/` is about 4 s natively by §SH36's ratios, the
  largest module is one module, and a build's time is the passes'. A
  measurement that asks for parallel builds reopens it.
- **Dnene201 · Dgmk102 holds for syntax errors too.** Before the parser's
  errors are ported, corpus cases pin the Haskell's messages, one for every
  `Error/Syntax` constructor the parser can reach; then the Geng parser's
  errors are refined to carry the same contexts, and the renderer is ported
  and held to the cases. Better messages still wait until the Haskell is
  gone.
- **Dnene202 · P4 is built in the pipeline's order, each piece held to its
  oracle in a bench before the one cut:** syntax errors pinned;
  canonicalize and constraints held to the constraint dump; instances,
  nitpick and lowering held to `core-golden`'s `accept/`; interfaces and the
  dependency cache with the module graph; the reports held to the reject
  cases; `docs.json` and the package commands held to `docs` and the semver
  cases; then the cut, after which `geng make` no longer starts the binary.
- **Dnene203 · After the cut the front runs in the worker**
  (`Terminal.BackendWorker`), which already has the 1 GiB stack the solver
  needs on node (§SH12), and hands the checkers and the passes Core in
  memory. The refinement handshake (`GENG_REFINE_*`) and the wire between
  the front and the passes go with the binary; the command line's thread
  stays as it is. Once the host is native (Dnene187) a native program's own
  stack is that size, and the worker is no longer needed for it.

## SH38 · P4 step 1: the binary's syntax errors pinned (2026-12-22, on nene)

Dnene201 asks for a corpus case for every `Error/Syntax` constructor the
parser can reach before the parser's errors are ported. This section counts
the constructors, says which the parser can reach, and pins each of those.

**The constructors.** `Reporting/Error/Syntax.hs` declares 314 error
constructors over 34 types, and `Parse.Symbol`'s `BadOperator` adds five
(§SH36's 296 over 37 was counted differently; this count is read off the
data declarations). The binary now writes which constructor a refused
module reached: under `GENG_DUMP_SYNTAX=<file>`, `Build.crawlFile` appends
the module's path and the error as `show` writes it
(`Reporting.Error.Syntax.dump`). The probes behind the cases were built
with it, and each case pins what it writes.

**Which the parser can reach.** 290 of the 314. The other 24, read off the
parser:

- *never raised:* `AttributeIndentName`, `InstanceIndentWhere`,
  `ExpressionBadEnd`, `ParenthesizedIndentExpr`;
- *only in a kernel package:* `Infix`, since `chompInfixes` runs only
  where `isKernel` holds, and a corpus case cannot be one;
- *masked:* 19 are raised as an empty error, first in an alternative of a
  `oneOf` (which reports its own error when every alternative fails
  empty), a `oneOfWithFallback` (which takes its fallback), or a
  `lookAhead` (which rewinds): `ImportStart`, `ImportAs`, `ImportExposing`;
  `ClassName`, `ClassIndentName`, `ClassWhere`, `ClassIndentWhere`,
  `InstanceIndentHead` (behind `classDeclAhead`, `classBodyAhead` and
  `instanceDeclAhead`); `ClassMethodAlignment`, `InstanceMethodAlignment`,
  `CasePatternAlignment`, `LetDefAlignment` (`checkAligned` first in a
  fallback); `CT_Name`, `CT_Bar`, `CT_IndentBar`, `Dot`, `RecordPipe`,
  `PRecordEquals` and `PIndentStart`.

**The cases.** 295 new reject cases, `corpus/reject/syntax-*`, one for
every distinct pair of a constructor path (positions and names aside) and
a report title, found from 426 probes. They reach 289 constructors;
`reject/module-under-ext` already reaches `ModuleNameReserved`, which needs
a second module. The title is in the pair because the renderer reads the
source at the error as well as the constructor: `ModuleBadEnd` alone is
eight cases, from `UNEXPECTED SEMICOLON` to `WEIRD DECLARATION`. With the
cases already there, the corpus reaches 82 of the 83 titles the renderer
writes as literals; the 83rd is `BAD INFIX`, a kernel package's. A case is
named for its innermost constructor and as many enclosing ones as make it
unique (`syntax-record-equals`, `syntax-has-tab-in-def-space`), with its
title after it when two cases share a path
(`syntax-module-bad-end-unexpected-semicolon`).

**Dnene204 · A syntax case runs only where its wording is recorded, and
pins its constructor.** Its `case.json` says `"runs-where-recorded": true`,
`"error-recorded-for": ["geng-hs"]` and `"syntax-error"`, the constructor
as the binary shows it. `run.py` does not list such a case on another
target: the parse is the same binary on every `geng-*` target, so the other
22 would refuse it again and check nothing more, and 368 cases on 23
targets is 8,464 builds where 368 do. On `geng-hs` the build runs under
`GENG_DUMP_SYNTAX`, and after the text the constructor is compared. The
368 take 25 s at 16 jobs. The constructor is what the parser's port is held
to first (Dnene201's "the Geng parser's errors refined to carry the same
contexts"); the text is what the renderer's is held to after.

**The renderer's own branches.** The binary built with `-fhpc` on
`Reporting/Error/Syntax.hs` alone (a scratch copy of the tree, so nothing
the gates run is instrumented), and every single-module reject case run
through it: with the 295 cases, 78% of the renderer's expressions (8,532
of 10,810) and 77% of its alternatives (381 of 490) run. What did not run
was mostly what the renderer says about the token at the error, a keyword
or a closing bracket or a capital letter, which a case reaches only by
having that token there. So each case's source was varied at its error,
the innermost constructor's row and column: each of 49 tokens put before
what is there, or in its place, and the line cut there or broken there,
28,100 sources in all, each run through the instrumented binary with its
ticks kept. A greedy pick of the variants that tick boxes the corpus does
not gives 73 more cases (`syntax-<path>-<title>-before-<token>`,
`-at-<token>`, `-cut`, `-break`), 368 in all. With them, 90% of the
expressions (9,732) and 89% of the alternatives (440) run, and the boxes
`hpc` counts in the module go from 8,898 to 10,155 of 11,359. A second
round, the 73 varied the same way (7,300 sources), finds 45 boxes more
for 16 cases, and the search stopped there. What is left is the arms of the 24
constructors the parser cannot reach, the derived `Show` instances, and
branches that no single token at the error reaches.

**Found on the way: the Geng parser takes programs the binary refuses.**
Six of the first round's cases parse in `std/compiler`'s parser (and one of
the second's, the `\u{1F}` again), so their `case.json`
does not say `"parses": false`, and the port has to refuse them:

| case | the program | the binary |
|---|---|---|
| `syntax-pstart-in-pparenthesized-pattern-in-decl-def-arg` | `infix left 6 (+) = add` in an application | an infix declaration is a kernel package's; elsewhere it is a definition of `infix` |
| `syntax-instance-where` | `instance C Int` and a method, without `where` | `instance` and an upper-case name commit to an instance |
| `syntax-bad-unicode-length` | `"\u{1F}"` | a code point is four to six digits |
| `syntax-if-indent-else-weird-else-branch` | `else` in column 1 | `WEIRD ELSE BRANCH` |
| `syntax-record-indent-end-need-more-indentation` | a record's `}` in column 1 | `NEED MORE INDENTATION` |
| `syntax-trecord-indent-end-need-more-indentation` | a record type's `}` in column 1 | `NEED MORE INDENTATION` |

`geng fmt` formats the last three into programs the binary builds, so today
the formatter repairs a program the compiler refuses. The seventh case that
parses, `syntax-module-name-mismatch`, is refused after the parse, as it
should be.

**Measured beside it.** Every gate but `fmt-fuzz` and `scaling` with the
276 cases of the first round, 8,974 s: 20 of 21 pass. `run` failed one
case-run of 11,408, `accept/builder-outgrown` on `geng-hs-spec`, node's
`Maximum call stack size exceeded` in `Array.foldlHelp`; it passes alone,
five times of five, and has nothing to do with a reject case. A recursion
that near node's stack limit fails only when V8 has not yet optimized it,
which a loaded machine delays; that is a guess, not a measurement, and the
register holds it. `scaling` alone after.

## SH39 · P4 step 2 surveyed: canonicalize and constraints (2026-12-23, on nene)

Step 2 (Dnene202) ports what turns a parsed module into the constraint the
solver reads: `Canonicalize/` (7,867 lines; `Type` 2,009, `Module` 1,183,
`Derive` 805, `Expression` 672, `Prim` 532, `Environment/Local` 491,
`Instance` 397, `NodeId` 375, `Environment/Foreign` 353, the rest under 320)
and `Type/Constrain/` (1,270: `Expression` 1,011, `Pattern` 175, `Module`
84), over `AST/Canonical` (923). `Compile.compile` runs them as
`NodeId.number <$> canonicalize pkg ifaces modul`, then
`Type.constrain`; between the two, `checkCapabilities` (step 3's, with
nitpick). Canonicalize reads three things: the package's name, the
module's `Src.Module`, and `Map ModuleName.Raw I.Interface`, its imports'
interfaces.

### What the Geng tree lacks

The Geng parser's tree (`std/compiler`'s `Compiler.Ast.Source`, 521 lines)
was read beside `AST/Source` and every use the canonicalizer makes of it.
`NodeId` reads only the canonical module, so the ids depend on the source
only through the declarations' order, the shape `Binops.run` makes, and the
wrappers that make no node (`Parens`, `meant`). What a byte-for-byte port
cannot get from the Geng tree as it is:

- **Source texts.** A refinement's predicate is kept in `Can` with its text
  as written (`_ar_source`, `_fe_source`, `Named`), and canonicalize edits
  that text (`prefixFields`, the `||` grouping, `renameSource`); a
  `@measure`'s text is kept too. The Geng tree keeps neither.
- **Regions it does not record:** the `exposing` list's, the `(..)` of an
  exposed union, an exposed operator's parentheses, a module without docs
  (`NoDocs`'s region), and the binary's start of a parenthesized `(-x …)`
  at two columns in. Others can be rebuilt from what it keeps: an access's
  field, a record pattern's field, a constraint's span, `taken`'s end, a
  declaration's start after its attribute.
- **Shapes that differ:** binary operators nest to the left in the Geng
  tree and are a flat chain in the Haskell's; values, prims and externs are
  three arrays in source order where the Haskell has one list in reverse
  order (`categorizeDecls`), which is the order `stronglyConnComp` and so
  the node ids see; strings and characters are decoded where the Haskell
  keeps `ES.String`'s escaped chunks; an `Int` is its text; the default
  imports are not added, and nothing says an import was written.

So the front needs a tree with more in it than `Compiler.Ast.Source` has,
and step 1 found the parser's errors need the binary's contexts (Dnene201),
which is a change to its error type as well.

**That is where Dgmk103 bites.** Stage 1 is built against 0.1.0's standard
library, so the compiler cannot use a type `std/compiler` changes until a
stage 0 that has the change is pinned (§SH34 met this with
`AppOutline`'s one field). A front that reads a changed
`Compiler.Ast.Source` builds in stage 2 and not in stage 1. The two ways:

1. **The front's own parser:** `std/compiler`'s parser and tree copied into
   a new `internal/front`, at 0.1.0's source (the branch's `std/compiler/src`
   is still 0.1.0's), and changed there: the texts, the regions, the
   Haskell's errors. `std/compiler`'s parser stays what `geng fmt`, `geng
   doc` and a user's program read, held to the binary by `fmt` as now; the
   front's is held by the constraint dump and the syntax cases. Two copies
   of 5,906 lines (the tree, the positions and the parser; the 5,748 lines
   of letter tables need not be copied, since they do not change) until
   0.2.0 is stage 0, when `std/compiler` can take the front's and the copy
   goes.
2. **Dgmk103 amended for `std/compiler` alone:** stage 1 built against the
   branch's `std/compiler` and 0.1.0's other packages, which holds as long
   as `std/compiler` compiles under 0.1.0 and uses no `core` it lacks. One
   parser, but `std/compiler`'s exposed tree changes before a release says
   so, and stage 1 depends on how the resolver mixes two libraries'
   versions, which nothing has tried.

Leaning: the first. It changes no decision, the copy is mechanical and
dated, and the six gaps of §SH38 can be closed in both (they change what the
parser accepts, not its types).

### The oracles

The constraint dump (`GENG_DUMP_SOLVE`, `bench/solve`) holds everything
the solver reads, byte for byte, and is step 2's criterion. Three more
make it usable:

- **The imports' interfaces.** Until step 4, a dependency's interface can
  come only from the binary, and an interface holds more than types: a
  refined alias's predicate is a canonical expression with its text. So the
  binary writes, under a new `GENG_DUMP_INTERFACE`, each interface it gives
  `compile`, in Dnene199's schema (`schema/geng/interface/v1.proto`), and
  the front's bench reads them. That brings step 4's schema forward, and
  gives step 4 a byte-for-byte oracle Dnene199 did not expect to have: an
  interface the front writes against the binary's, in the same schema.
- **The canonical module.** `Can.Module` derives `Show`. Its `show`, after
  numbering, under `GENG_DUMP_CANONICAL`, holds canonicalize before
  constraints are made, and holds what the constraint does not carry
  (exports, unions, binops, docs, the attributes' sets), which step 3
  lowers. Not measured yet: how large it is on puritty's `Main`.
- **Canonicalize's errors.** `Error/Canonicalize` has 107 constructors, and
  the reject cases reach 32 of its titles (§SH36). As step 1 did for syntax
  (Dnene204), the binary writes the `show` of each error under a dump of its
  own, and reject cases pin every constructor it can reach. Their messages
  stay step 5's.

### The order proposed

1. The binary's three dumps, the interface schema, and the cases for
   `Error/Canonicalize`.
2. `internal/front`: the parser and tree, at 0.1.0's source, with the
   texts and regions above.
3. Canonicalize and numbering, held to the canonical dump on the corpus,
   the standard packages and puritty; then its errors, held to theirs.
4. Constraints, held to the constraint dump, and solved by `internal/solve`
   to the same `.solved.txt`.
5. Measured on node and natively.

### Decided

Gilbert took the copy (2026-12-23):

- **Dnene205 · The front's parser and tree are a copy in `internal/front`**
  (`github.com/geng-language/front`, modules `Geng.Front.*`), taken from
  0.1.0's `std/compiler` and changed there: the texts and regions above,
  the Haskell's errors. `std/compiler`'s parser stays what `geng fmt`,
  `geng doc` and a program read, and Dgmk103 is unchanged. The copy goes
  when 0.2.0 is stage 0 and `std/compiler` takes the front's.

The copy is the twelve parser modules, the tree and the positions, letter
tables included (they are not exposed by `std/compiler`, 11,654 lines in
all), renamed and otherwise as they were. `Compiler.ModuleName` is read from
the standard package, since nothing in it changes. It builds with stage 0
and with the workspace's compiler, 14 modules each.

## SH40 · P4 step 2.1: the binary's dumps (2026-12-23, on nene)

**The canonical module.** `GENG_DUMP_CANONICAL=<dir>` writes each module's
`Can.Module`, after numbering, as the derived `Show` writes it, to
`<dir>/<author>/<project>/<Module>.can.txt` (`Type.SolveDump`, beside the
constraint's dump, and going with it). `Can.Module` had no `Show`; it has
one now, and everything inside it already had one but `Parse.Primitives`'
`Snippet`, a doc comment's text, whose derived `Show` printed the pointer it
is read through. Its `Show` is written by hand: the bytes, each as the
character of its value, then the offset, length, row and column. Two runs
from an empty `GENG_HOME` write the same files.

`Show` does not escape a name or a string (`Utf8`'s writes its characters as
they are), so 29 of the corpus's `.can.txt` files hold characters past
ASCII. The file is written as UTF-8 whatever the locale, as step 1's
`GENG_DUMP_SYNTAX` line now is too: `"café 한국"` dumps byte for byte the same
under `LC_ALL=C` and `C.UTF-8`, and a `Snippet` byte past 127, a character
of that value, is its two bytes of UTF-8.

A module canonicalize refuses writes `<Module>.can-errors.txt` instead: the
errors' `OneOrMore` tree as `Show` writes it, which is the order they were
accumulated in. `Error/Canonicalize`'s types and `OneOrMore` derive `Show`
for it.

Every accept and reject case on `geng-hs`, 16 at a time, from an empty
`GENG_HOME`: 852 cases, 56 s, 688 canonical modules (the standard packages'
included), 42.8 MB in all; the largest is `core`'s `Json.Value`, 889 KB.
65 cases are refused by canonicalize, and they reach 46 of the 107
constructors.

**The imports' interfaces.** `schema/geng/interface/v1.proto` is
Dnene199's schema: `Gren.Interface.Interface` field for field, `Can.Type`,
`Can.Union`, `Can.Alias` with its refinement and its fields' elements, the
binops, classes and instances, and a predicate as `Can.putPredicate` writes
one into a `.greni`, the nine nodes D808 and its widenings allow. It
generates `internal/front`'s `Geng.Interface.V1` (2,875 lines), which the
`proto` gate holds it to as it does the other two schemas. A map is
written in its keys' order, which is `Data.Name`'s, unsigned bytes; a
scalar at its default is not written; a message field always is.

`GENG_DUMP_INTERFACE=<dir>` (`Gren.InterfaceDump`): a module about to be
compiled writes `<package>/<Module>.imports.pb`, each name it may import and
the package that name comes from, and each of those interfaces as
`<home>/<Module>.iface.pb`. An interface is written by every module that
imports it, the same bytes each time, each write to a file of its own then
renamed into place, since modules compile at once. So the canonicalizer in
Geng gets exactly the map `Compile.compile` was given, and step 4's
interfaces have an oracle in the same schema.

Measured, the corpus on `geng-hs` as above: 755 modules' imports and 4,524
interfaces, 134 MB, 57 s. Every one of the 5,283 files decodes with
`Geng.Interface.V1` on node and encodes again to its own bytes, which says
the Haskell's writer is the generated encoder's canonical form (26 s). Two
runs agree on every file both write; one case's dependency's files are
dumped by whichever case builds it first in the shared `GENG_HOME`, as
`bench/solve`'s are.

**Canonicalize's errors pinned.** A reject case may say
`"canonicalize-errors"`: each module canonicalize refuses, by name, to the
`.can-errors.txt` the binary writes for it. On a target in
`error-recorded-for`, `run.py` builds it under `GENG_DUMP_CANONICAL` and
compares them after the text, as Dnene204 does a syntax error's
constructor, and a pin with a column changed fails. The 65 cases the
binary refuses in canonicalize say it now, recorded from the corpus's
dump; `run.py -t geng-hs -k reject`, 539 case-runs: 531 pass, 8 skip.

**A case for every constructor canonicalize can reach.** 61 cases more,
`corpus/reject/canonicalize-*`, each probed with the binary under
`GENG_DUMP_CANONICAL`, formatted by `geng fmt`, probed again, and recorded
from `geng-hs`; they say `runs-where-recorded`, as the syntax cases do
(Dnene204), since canonicalize is the front's and the same on every target.
Fifteen of them carry a package, `github.com/geng-language/corpus-classes`,
since a class or an instance may be declared only by a first-party package
(`classes.md` §8.3), and their errors are that package's module's.

With the 65 cases before, they reach 98 of the 107 constructors. The nine
no case can reach, each read in the source:

| constructor | why |
|---|---|
| `DuplicateBinop`, `ImportNotFound` | never raised: nothing in `Canonicalize/` throws them (the builder refuses a missing import first) |
| `ExternNotCompiledYet` | the parser builds `Src.Extern` only where `Canonicalize.Module.toNodeOne` takes it first |
| `PrimUnknown`, `PrimHasNoTypeYet` | `@prim` outside `core` is `PrimOutsideCore` first |
| `ClosedClassMissingInstance` | only `core` declares a closed class |
| `DeriveMethodMissing`, `DeriveMethodShape` | `Eq`, `Ord` and `Inspect`, `core`'s, have the methods and shapes derivation writes |
| `AmbiguousBinop` | an operator imported by name replaces the one before it; two only meet through `exposing (..)`, which only the default imports may write, and no two of them expose one operator |

So types, values, variants and classes are ambiguous only under one alias
(`import A as X`, `import B as X`); exposed by name, the later import's
replaces the earlier's.

**Found on the way: the Geng parser refuses a program the binary parses.**
`type T = T Int Int` is a parse error in `std/compiler`'s parser and
canonicalize's `CustomTypeTooManyParams` in the binary's, which parses any
number of arguments and refuses more than one after.
`canonicalize-custom-type-too-many-params` says `"parses": false`; the
front's parser has to parse it, and the register holds that. The 61 cases:
`run.py -t geng-hs -f canonicalize-`, 61 pass; `fmt.py -f
reject/canonicalize-`, 90 files, none changed, one not parsed.

**The gates.** Every gate but `fmt-fuzz` (no syntax changed) and `scaling`,
on `4b18749a8`: 20 of 21 pass in 8,185 s, `run` with 11,561 case-runs
(9,835 pass, 1,660 skip, 66 diverges, as recorded) and `optimize` with 939
(745 pass, 190 skip, 4 diverges). `fmt` failed on three modules of
`internal/front` whose imports the rename to `Geng.Front.*` had left out of
order; formatted, it passes. After the UTF-8 change, `run.py -t geng-hs -k
reject`: 600 case-runs, 592 pass, 8 skip.
`scaling`, run alone after: passes, 1,373 s.

**Steps 2 and 3 of §SH39 go together.** The parser's tree could be held
alone, as step 1 held its errors, only by a dump of the binary's
`Src.Module` and a Geng writer of its `Show`, and that `Show` carries the
51 comment fields the formatter keeps and canonicalize never reads. The
canonical dump holds the parser through canonicalize anyway: a text,
region or shape the tree lacks is a `.can.txt` that differs. So the tree
gains each of §SH39's texts, regions and shapes when the ported
canonicalize first needs it, held by the canonical dump, and nothing is
changed in it ahead of that.

**The port's first pieces.** `GENG_DUMP_INTERFACE` writes beside a module's
`.imports.pb` the bytes it was parsed from, `<Module>.source.geng`, so a
directory of dumps is all a driver reads. In `internal/front`:

- `Geng.Front.Show`, what GHC's derived `Show` writes: a constructor's
  arguments at precedence 11, so in parentheses when they have arguments, a
  negative number or a map; `showList` without spaces; a `Utf8` (a name, an
  `ES.String`, a float's text) between quotes as it is; a Haskell `String`
  as `showLitString` escapes it, `\&` and `\SO\&H` included.
- `Geng.Front.Canonical`, `AST/Canonical.hs` type for type, and
  `Geng.Front.Canonical.Show`, its `Show`. A Geng variant takes one
  argument, so a constructor of more is given a record; a map is its pairs
  in the Haskell's key order, which for a `Name` is its UTF-8 bytes and for
  a `ModuleName.Canonical` its module before its package. An `Integer` is
  its decimal text, and a primitive its constructor's `Show` in `Core.Prim`.
- `Geng.Front.Canonicalize.Error`, the 107 constructors and their `Show`,
  generated from the Haskell's declaration; a field only an error has (a
  place, a context) is held as its `Show`.
- `Geng.Front.Result`, `Reporting/Result.hs`: `map2` joins two failures as
  `More`, `andThen` and `discard` stop at the first, and a list's traversal
  nests to the right as GHC's does. A `Data.Map` traversal nests as the
  map's balanced tree does, which the port has not copied yet: until it
  has, an error found in more than one entry of a map may be a different
  tree.
- `Geng.Front.Interface`, the interfaces from their `.iface.pb`, and
  `Canonicalize.Environment` and `Environment.Foreign`, the environment a
  module starts from. The default imports are the parser's, before the
  module's own and the last first, which is the order an ambiguous name
  lists its homes in.

`Geng.Front.Graph` is `containers` 0.6.8's `stronglyConnComp`, the
binary's, step for step: nodes sorted by key stably, an edge to a missing
key dropped, the components a search in the reverse of the transposed
graph's post-order, and the transposed graph's edges in the reverse of the
order they were found, as `accumArray (flip (:))` builds them. Held to
`Data.Graph` itself on 400 random graphs of 1 to 12 nodes, with
self-edges and edges to missing keys: the same components in the same
order, all 400.

Canonicalize reads `Geng.Front.Src`, the binary's `AST/Source.hs` without
the formatter's comments, and not the parser's tree: a converter,
`Geng.Front.ToSrc`, makes one from the other, and every difference §SH39
found between the two trees is there (the declarations in
`categorizeDecls`'s reversed lists, the default imports, a flat chain of
operators, a string's escaped text, the regions the parser's tree does not
keep), so that canonicalize's port is the Haskell's read line for line.

`ToSrc` is written, unchecked until canonicalize runs on it. The front's
parser now keeps the exposing list's region, from its `(` to its `)`, and
where the space after it ends, which is a module's `NoDocs` region (the
binary's `Warm` has `NoDocs (Region (Position 1 25) (Position 4 1))`).
Still approximated there: the `(..)` of an exposed type, by its name's
region; an access's field, by the expression's last characters; a
predicate's and a measure's source text. A string is its `ES.String` from
its text (Parse/String.hs's rules: `'` escaped in a string and `"` in a
character, `\u{…}` as `\uXXXX` in capitals or a surrogate pair, a
multi-line string's lines without the opening `"""`'s indentation, joined
by `\n`); an integer's decimal text is `BigInt`'s.

`Canonicalize.Type` is ported whole, refinements and predicates with it,
beside `Dups`, `Binops` and `AST.Utils.Type`'s dealiasing
(`Canonical.Dealias`); `checkBody` waits for `NodeId`, which it reads.
`ToSrc` now gives a predicate its text, from its start to its region's
end, as Parse/Type.hs's `withText` does. A `Dups.detect`, like every
`Map.traverseWithKey` and a map's `sequenceA`, joins its errors as a
list's, in key order, not by `Data.Map`'s tree: the two differ only when
more than one entry fails. A refinement's source text is rewritten word by
word (`prefixFields`, `renameSource`) with a character past ASCII taken as
a letter, where the Haskell asks Unicode's `isAlphaNum`.

`Local` (Environment/Local.hs), `Pattern` and `Expression` are ported.
`Reporting.Result` threads a state, the `info` a pattern gathers its
bindings in and an expression counts its locals' uses in; `Geng.Front.State`
is that result, the state passed on through a failure as through a success
and `<*>` running its right side either way, and a computation that never
reads the state is a `Geng.Front.Result` that `State.lift` makes one. A
`prim` is refused as unknown until `Canonicalize.Prim`'s table is ported,
and `RecursiveAlias` shows its `Src.Type` as `<Src.Type>`, since nothing
writes the Haskell's `Show` of the source tree.

**The first modules the same.** `Canonicalize.Module` is ported, and
`Canonical.NodeId`, the numbering the dump is written after. What it
cannot do yet it refuses with an error of the port's own, `NotPorted`,
naming it, and only where a module needs it: deriving, written instances,
the implicit instances any module with a union has, a closed class's
coverage, `@measure`'s and `@candidate`'s checks, and the needs an
`import … exposing (..)` is told of. An extern's type is not asked whether
it crosses to JavaScript (`Core.Extern.classify`).

`bench/front/run.py` dumps the cases with `GENG_DUMP_CANONICAL` and
`GENG_DUMP_INTERFACE` into one directory each and runs the port, on node,
on every module the binary canonicalized, holding its file to the
binary's by name and bytes. On `_warm` and `reject/import-exposing-all`,
59 modules: 10 the same, the two milestones (`Warm`, `Unused`) and eight of
`core`'s (`Console`, `Geng`, `Json.Encode`, `String.Ryu`,
`String.Ryu.Tables`, `Unicode.Lookup`, `Unicode.Tables`,
`Unicode.Version`), 14 s with the driver's build. Of the 49 others, 31
stop at a `prim` (Prim.hs's table), 10 at the implicit instances, 3 at a
closed class, 2 at deriving, 2 at instances and 1 at an `exposing (..)`'s
needs.

`Canonicalize.Prim` is generated from the Haskell's own table:
`bench/front/gen-prim.ghci`, run in `cabal repl gren:common`, writes each
of `Core.Prim.allPrims`' 240 operations with its name, its constructor's
`Show` and the type `Canonicalize.Prim.lookup` gives it (six have none
yet), and `geng fmt` formats the module after. A `(` followed by `-` is a
path of its own in Parse/Expression.hs, which starts the negation and the
chain it begins two columns after the `(`, past the `-`; `ToSrc` gives
them that start. With both, 24 of the 59 modules are the binary's, and
each of the 35 others stops at a `NotPorted`: 18 at the implicit
instances, 11 at written instances, 3 at a closed class, 2 at deriving and
1 at an `exposing (..)`'s needs.

`Instance`, `Derive` and `Implicit` are ported, and a closed class's
coverage; an instance map is held in the order of `InstanceKey`'s derived
`Ord` (the class's module, package and name, then the type's). Three
regions the front's parser gave its own way now are the binary's: a
constructor pattern ends after its argument's `)`, a record field's
pattern runs from the field to its pattern's end, before the space the
`as` is looked for in, and an exposed operator's region is its
parentheses'. 58 of the 59 modules are the binary's, every one of `core`'s
the two cases compile among them; the 59th stops at an `exposing (..)`'s
needs.

The needs of `import … exposing (..)` are ported: the module is
canonicalized again with the import exposing only what was found so far,
its methods hidden, until a round finds nothing new or 64 have run. All 59
modules of the two cases are the binary's.

**The whole corpus.** `bench/front/run.py`, every accept and reject case
from an empty `GENG_HOME`, 8 jobs: 913 cases, 833 modules, 807 the
binary's byte for byte, 121 s with the dump. The 26 others:

| modules | why |
|---|---|
| 8 | `Measure`'s and `Candidate`'s checks, not ported (`NotPorted`) |
| 7 | a `taken` mark's region, which `ToSrc` gives no width |
| 4 | an exposed or imported `(..)`'s region, still its name's |
| 3 | `Core.Extern.classify`, not ported: the binary refuses the extern |
| 2 | a derived instance's region, a line early |
| 1 | a parenthesized alias pattern's start |
| 1 | `RecursiveAlias`'s source type, shown as `<Src.Type>` |
| 1 | `T Int Int`, which the front's parser refuses (in the register) |

Then each, fixed where the binary's tree has it: a `taken`'s region is
its keyword's; a `(..)`'s is its `..`, which the front's parser now keeps;
a custom type under `@derive` or `@affine` starts at its `type`, not at
the attribute; an alias pattern starts where the pattern it names does,
at a `(` around it. `Measure` and `Candidate` are ported, and with nothing left
to refuse, `NotPorted` is gone. On the whole corpus again (`--keep`): 828 of 833.
The five left: three externs `Core.Extern.classify` refuses,
`RecursiveAlias`'s source type, and `T Int Int`.

Then the five. `Canonicalize.Extern` is `Core.Lower.Type.lowerType` and
`Core.Extern.classify`, over a Core type of its own that holds only what
a problem shows, as the Haskell's derived `Show` writes it. `Local` shows
a recursive alias's `Src.Type` as the binary does, with one difference:
`Src` keeps no comments, so every list of them is written empty, and a
predicate's expression is written `<Src.Expr>`; a recursive alias with a
comment or a refinement inside it would be shown otherwise, and no case
has one. The front's parser reads every term after a variant's name, as
the binary's `chompArgs` does, so that `T Int Int` reaches
canonicalize's `CustomTypeTooManyParams`. On the whole corpus
(`--keep`): **833 of 833 modules the same**, the canonical module or the
errors, byte for byte.

Then the standard packages and puritty, the rest of step 3. `run.py`
builds every standard package as `harness/docs.py` does, each a project
of its own in an empty `GENG_HOME`, so that its dependencies are dumped
with it, and compares a dependency dumped by several once. `--puritty`
exports a puritty checkout's last commit and builds its `Main` the same
way. Puritty's `Main` shows as 664 MB (`TmuxMode` as 114 MB): each alias
in a type is shown with its body, 715,443 `TAlias` and 6,282,536 `TType`
in `Main`'s, where the binary's memory shares them. That is longer than
the longest string node has, so `Geng.Front.Show` gives a `Text`, one
string until 16M characters and the strings it is made of past that, and
the driver writes those as one file. The driver on puritty's `Main` alone
takes 2 min 44 s and 18.5 GB resident; the run gives it 24 GB.

| what | modules | the same |
|---|---:|---:|
| the corpus (with the standard modules it compiles) | 833 | 833 |
| and every standard package's | 1,076 | 1,076 |
| and puritty's `Main` (puritty `47300b21`) | 1,343 | 1,343 |

The whole run with puritty takes 8 min 11 s on nene, the dumps included.
Step 3 is done: canonicalize and numbering in Geng give the binary's
canonical module, or its errors, byte for byte, on all of it.

## SH41 · P4 step 4: constraints in Geng (2026-12-23, on nene)

`Type/Constrain/` is ported into `internal/front` as `Geng.Front.Constrain`
(`Type`, `Pattern`, `Expression`, `Module`), building `internal/solve`'s
constraint (`Geng.Solve.Type`) from the numbered canonical module, with its
variables, as `Geng.Solve.Read.Input`: what the solver takes from a dump.
The front now depends on `github.com/geng-language/solve`.

- **Variables.** The Haskell's are union-find points made in `IO`. Here a
  variable is a number and its content, made through a small state (`Gen`)
  and numbered in the order made. The dump numbers them in the order its
  encoder meets them, so which number a variable is made with reaches
  neither the dump nor, as measured below, the solve.
- **`Instantiate.fromSrcType`** is a pure function here, a variable the names
  do not hold a `PlaceHolder` where the Haskell's `!` would crash.
- **A prim's name.** `CForeign` names a `@prim` by `Core.Prim.primName`, the
  name it was written under. The front's `VarPrim` kept only the op's
  `Show`, so it keeps the written name too, in a field the dump does not
  show (`prim`).
- **`Geng.Front.Constrain.Dump`** is `Type.SolveDump.writeConstraint`'s walk,
  over the same tables in the same order, written with the generated
  `Geng.Solve.V1.encodeDump`: a string, a module and a variable numbered
  when first met, a type and a canonical type once for each distinct entry
  (keyed by the fields that make its bytes), a constraint every time. The
  generated encoder writes what the Haskell's hand-written one does
  (implicit fields left out at their default, a set oneof and a message
  always written, repeated scalars packed), which the bytes confirm.

`bench/front` now dumps with `GENG_DUMP_SOLVE` too (`GENG_DUMP_SOLVE_BRIEF`
for puritty, whose `Main` solved in full is gigabytes of text), and the
driver writes, for each module canonicalize accepts, its `.solve.pb` and
what `Geng.Solve` makes of the front's constraint, given it directly and not
through the dump, as `.solved.txt`. Each is held to the binary's, for every
module the binary solved.

| what | modules | canonical the same | constraints | the same | solves the same |
|---|---:|---:|---:|---:|---:|
| the corpus and every standard package | 1,077 | 1,077 | 948 | 948 | 948 |
| and puritty's `Main` (puritty `47300b21`) | 1,344 | 1,344 | 1,215 | 1,215 | 1,215 |

A module with no constraint is one the binary refused before it solved:
canonicalize's errors, or `checkCapabilities`'. The comparison on kept
dumps, puritty included, took 10 min 31 s, and 6 min 54 s once the encoder
keeps alias expansions (below); with the dumps, 31 min 56 s.
(The corpus counts one module more than §SH40's 1,076, with the same
dumps' rules; not looked into.) Step 4 is done: the constraint in Geng is
the binary's byte for byte on all of it, and `Geng.Solve` given it directly
solves it to the binary's text.

**Where puritty's `Main` spends.** Six builds of the driver, each leaving
one part of the encoder out, run one after another on puritty's `Main`
alone (the driver writes the canonical text before it makes the
constraint, so that the text is not held beside the solve: held beside it,
the driver ran out of a 20 GB heap):

| driver | time | so |
|---|---:|---|
| the constraint made, not encoded | 187 s | canonicalize, the text and the constraint |
| the constraint encoded | 375 s | the encoder takes 188 s |
| canonical types left out of the walk | 375 s | they cost nothing: 631,721 nodes |
| the dump made, not written as bytes | 368 s | writing the protobuf takes about 7 s |
| the walk with no dedup keys made | 285 s | the keys take 83 s; the walk itself 98 s |

The walk visits 112,421,481 type nodes for 53,176 distinct types in the
dump, some 2,100 visits for each: it walked an alias's expansion every
time a type named the alias, where the Haskell's `StableName` memo walks a
shared value once. (Two earlier single runs, 10 min 31 s encoded and
8 min 54 s encoded and solved, had put the encoder at 6 to 7½ minutes;
those were wrong.) The encoder now keeps each alias's expansion by the
alias and the indices its arguments were given, and walks it only the
first time: the same alias with arguments that encode the same is the same
body with the same arguments put in, which the bytes confirm, 1,215 of
1,215 still the binary's. On puritty's `Main` the encoder then takes 3.4 s
(186 s without it, 190 s with it, 18.5 GB either way), and the comparison
on kept dumps, puritty included, 6 min 54 s where it took 10 min 31 s. The
encoder is the bench's oracle only; the compiler will give the constraint
to the solver as it is.

**Found on the way.** An accessor whose field is a function crashes Core's
lowering, in the tree and in 0.1.0 (`open-items.md`); `Constrain.Pattern`
writes a lambda for now.

## SH42 · P4 step 5: the front measured, on node and natively (2026-12-23, on nene)

**What the binary times.** `GENG_DUMP_FRONT_TIMES=<dir>` (`Gren.FrontTimes`)
writes each module's `<package>/<Module>.parse.ns` and `.front.ns`. Each
phase runs again from its input, beside the build's own, and is forced in
full, since the Haskell is lazy and the clock would otherwise count a
phase against whatever forces it later. The parsed and the canonical
module are forced by their `show`. The fastest of three walks of the
evaluated result is taken away, and the difference is signed, so a sum
over many modules is not biased (27 of the 2,780 differences are
negative). The constraint is made and solved together, the solve's maps
forced as far as their sizes, as `.solve.ns` does: the solve walks the
whole constraint, so it is what forces it. Forced through its dump instead,
the times swung by twenty times between like modules, since the encoder
shares a value by its `StableName`, and an unevaluated thunk does not
share one with the value it becomes.

**What the drivers time.** `FrontAll.run` reads `Time.monotonic` between
the phases, in whole milliseconds (a difference of two readings is not
biased, so sums hold). `parse` is the parser and `ToSrc`, `canonicalize`
includes numbering, then `constrain` and `solve`. Neither the bench's
texts nor the dump are timed. `bench/front/native` is the node driver over
`os`, built under clang as `bench/solve`'s is, and every file it writes
is the binary's too.

`./run.py --keep --times --puritty ~/prj/puritty` builds everything again
with only the times, one build at a time, then runs each driver one
directory at a time. On nene, node 22.24.0, with nothing else running, each
group summed over the modules all three sides timed:

| modules | phase | binary | node | native |
|---|---|---:|---:|---:|
| the corpus, 823 | parse | 0.45 s | 8.02 s | 0.95 s |
|  | canonicalize | 0.44 s | 4.42 s | 0.18 s |
|  | constrain and solve | 0.52 s | 5.71 s | 0.50 s |
|  | all | 1.40 s | 18.14 s | 1.63 s |
| the standard packages, 243 | parse | 0.38 s | 2.77 s | 0.64 s |
|  | canonicalize | 0.54 s | 0.95 s | 0.10 s |
|  | constrain and solve | 0.86 s | 2.50 s | 0.52 s |
|  | all | 1.78 s | 6.23 s | 1.27 s |
| puritty's other modules, 266 | parse | 1.10 s | 5.75 s | 1.29 s |
|  | canonicalize | 1.74 s | 0.97 s | 0.22 s |
|  | constrain and solve | 11.28 s | 11.53 s | 4.52 s |
|  | all | 14.12 s | 18.25 s | 6.03 s |
| puritty's `Main`, 1 | parse | 0.03 s | 0.40 s | 0.10 s |
|  | canonicalize | 0.00 s | 0.17 s | 0.04 s |
|  | constrain and solve | 14.87 s | 125.07 s | 27.05 s |
|  | all | 14.90 s | 125.64 s | 27.18 s |

The whole run took 24 min 30 s, and both drivers' every file was the
binary's: 1,344 modules, 1,215 constraints and 1,215 solves each.

- **Natively the front is the binary's speed or better** everywhere but
  puritty's `Main`: canonicalize three to eight times faster, constraints
  and solve as fast on the corpus and faster on puritty's other modules.
  Parsing is the one phase slower everywhere, about twice the binary's
  time on the corpus and 1.7 times on the standard packages.
- **On node** the corpus's 823 modules take thirteen times the binary's
  time. Each corpus case is a driver process of its own, and a process's
  warm-up falls in the first phase it runs, which is the parse; this is not
  separated here. Over puritty's 266 modules in one process, node is 1.3
  times the binary.
- **Constraints are cheap**: on `Main`, 0.58 s natively and 1.45 s on node
  of the 27 s and 125 s. The rest is the solve.
- **The binary's canonicalize on `Main`**, 4.9 ms, is within the noise of
  three walks of its 664 MB `show`. The forcing method does not resolve a
  phase that small beside a result that large.

**The native solve got slower after §SH12.** §SH12 solved `Main`'s dumped
constraint natively in 14.6 s, and it takes 24.5 s now (`bench/solve`'s
driver at HEAD, the same `.solve.pb`). A worktree at §SH12's commit,
`2c43c225c`, built today, solves it in 14.9 s, twice, to the same text.
`git bisect` over the 58 commits since named `32f384140`, Dnene195's Core
types with an interned id (§SH27): 24.5 s there, 14.8 s at its parent,
`9a90a77cf`. The nursery is not it (4 and 32 MiB give 25.0 s each). Two
ablations at HEAD, both writing the same text, split the cost:

| native solve of `Main`'s dumped constraint | time | minor collections |
|---|---:|---:|
| §SH12's commit, `2c43c225c` | 14.9 s | 13,225, 6.2 s |
| HEAD | 24.5 s | 28,711, 7.8 s |
| HEAD, the C table answering at once, the keys still built | 25.5 s | 33,717, 8.0 s |
| HEAD, no id worked out at all | 16.0 s | 14,743, 7.0 s |

The table costs nothing. The keys cost about 9 s: `tCon`, `tFun`,
`tRecord` and the rest build each node's key as a string, a tag, every
child's id in decimal and the qualified name, joined, and the solver's
`Names` makes a Core type for every node type, which on `Main` are records
of hundreds of fields.

**Profiled** (`perf record -e cycles:u --call-graph fp`, once nene's
`perf_event_paranoid` was 1; at 2 no call graph and no hardware counter
could be opened), HEAD on the same input, 24,876 samples:

- 82.6% is under `Names.typeToBoth`, the node types made for the result,
  canonical and Core both; the unification, `Solve.solve`, is 1.2%;
- 48.8% passes through `Geng.Core`'s key helpers (`ids`, `str`, `qual`,
  the constructors) or the C table, half of that (24.0% of all) in a
  collection those allocations started; the leaves are the string appends
  (7.1%), `memmove` (8.7%), `String.intDigits` writing the ids in decimal
  (3.5%) and the table (4.5%);
- collections are 42.3% in all.

It agrees with the ablation, which saves 8.5 s net (the inclusive 12 s
counts collections that would partly come anyway). Taken from the binary (`32f384140`'s commit message
says every gate passed), the passes on the front end's Core were not
measured for it; the solver is where it shows. It is in the register.

## SH43 · Core types interned without a string (2026-12-23, on nene)

§SH42's register item, fixed. `Geng.Core`'s constructors no longer build a
key string: each calls `internNode tag names ids`, the constructor's tag
(a record's says which of its row and alias it has), the node's names
(a variable's name; a constructor's package, module and name; a record's
fields, row and alias; a forall's variables and classes) and its
children's ids. Each target's table takes them as they are:

- **natively**, `geng_core_wire_intern_node` writes them into a scratch
  buffer of its own, every part counted, hashes it and looks it up, and
  copies it out only the first time, so a look-up makes nothing the
  collector sees. The hash is FNV-1a over eight bytes a step: a byte a
  step was 10.4% of the solve below once the strings were gone, since a
  record's node is its hundreds of field names;
- **on node**, `internNode` joins them into one key in JavaScript;
- **on the BEAM**, the ETS key is the term `{Tag, Names, Ids}`: an `Array`
  is a flat tuple and a `String` a binary, so equal nodes are one term,
  and no key is built at all.

`intern`, the string table, is gone. An id still decides equality and
nothing else, so nothing that is written changes.

**Measured** (`bench/solve`'s native driver, puritty's `Main`'s dumped
constraint, the same text each time):

| native solve | time |
|---|---:|
| §SH12's commit | 14.9 s |
| before, string keys | 24.5 s |
| no string, FNV a byte a step | 19.3, 20.0 s |
| no string, FNV a word a step | 18.4, 19.0 s |
| no id worked out at all (§SH42's ablation) | 16.0 s |

What is left over no id at all is the interning a node's size costs, which
Dnene195 chose.

**On node** (`bench/solve`'s node driver, the same input, two runs each, the
same text each time) the fix changes nothing that shows:

| node solve | time |
|---|---:|
| §SH12 (node 22.22.3) | 69.1 s |
| before, string keys built in Geng | 148.0, 152.5 s |
| after, the key joined in JavaScript | 143.5, 149.9 s |
| no id worked out at all | 113.9 s |

So on node interning costs some 34 s, a long string key hashed for every
node as before, and node is another 45 s slower than §SH12 with no id at
all, where natively the same gap is a second (16.0 s against 14.9 s). Both
are in the register; neither is looked into here.

**The gates.** Every gate but `fmt-fuzz` (Geng's syntax did not change)
passes, `gates.py --build`, 21 of 22 in 2 h 42 min, `scaling` failing
there with nine timeouts at its largest sizes beside the other gates, and
passing run alone: 1,036 series, 1,585 counts judged, 0 failures, 18 min.

## SH44 · P4 step 3 surveyed: instances, nitpick and lowering (2026-12-23, on nene)

Gilbert, 2026-12-23: the front's slowdown on node is temporary and not to
be looked into; the host is native at the end (Dnene187). The register's two
node items stay as notes.

Step 3 (Dnene202, §SH36's order) ports what `Compile.compile` does between
the solve and Core. In the order it runs it:

1. `checkCapabilities` (`Nitpick/Capability`, 100 lines), which runs before
   the solve but needs only the canonical module and the interfaces;
2. `resolveInstances`: `Type/Resolve` (1,227) picks an instance for every
   class-method use, elaborates witnesses, and infers the open context of
   an unannotated definition. When D170's defaulting closes a variable, the
   substitution is applied and it is asked again (§G33.2): `Defaulted`,
   then `Answered` or `Refused`;
3. `withContexts`, which puts those contexts back on the annotations;
4. `nitpick` (`Nitpick/PatternMatches`, 525), `checkLiterals` (D63's
   ranges and D172's pattern rules, 134 in `Error/Literal` and about 120 in
   `Compile`), and `checkMain` (`Nitpick/Main`, 77);
5. `Lower.lower` (`Core/Lower/`, 2,517: `Expression` 1,533, `Module` 520,
   `Type` 232, `Literal` 232).

About 5,000 lines in all. `Nitpick/Debug` (77) is not in it: it reads Core
in the builder (`Generate`, `Package/Validate`), so it is step 4's or step
6's. What `compile` returns besides Core, the annotations with their
contexts and the defaulted node types, is what the interface (step 4) is
made from.

### Measured: the binary's step 3

`Compile` re-runs each phase from the solve's result under
`GENG_DUMP_FRONT_TIMES` (`<Module>.later.ns`), forced as `Gren.FrontTimes`
forces the others (a walk of the result, less the fastest of three more).
The elaboration and the instance errors derive `Show` for it. Lowering is
forced by its wire encoding. The solver's Core node types are lazy in the
binary, so they are forced first, as `core-types`; counted inside the
lowering they doubled it. One times-only build, `-j1`:

| modules | parse | canonicalize | constrain, solve | core types | resolve | checks | lower |
|---|---:|---:|---:|---:|---:|---:|---:|
| the corpus, 823 | 0.45 s | 0.40 s | 0.51 s | 0.05 s | 0.16 s | 0.01 s | 0.33 s |
| the standard packages, 243 | 0.37 s | 0.54 s | 0.81 s | 0.12 s | 0.12 s | 0.02 s | 0.50 s |
| puritty's other modules, 266 | 0.97 s | 1.61 s | 19.06 s | 11.18 s | 0.30 s | 0.03 s | 12.50 s |
| puritty's `Main`, 1 | 0.03 s | 0.27 s | 16.69 s | 5.90 s | 0.01 s | 0.00 s | 5.74 s |

Eleven corpus modules are refused at the resolve. Instances and the checks
cost nearly nothing anywhere; the lowering is the step's cost, 5.7 s on
`Main` and 0.9 s on `TmuxMode`, the next largest.

**A correction to §SH42.** The Geng solver builds every node's Core type
inside the solve (`Names.typeToBoth`). The binary leaves them for the
lowering to force, so §SH42's binary column left them out. Counted the same
way, the binary's solve of `Main` is 16.7 + 5.9 = 22.6 s in this run, and
of puritty's other modules 30.2 s. The native Geng solve takes 18.4–19.0 s
on `Main` (§SH43) and is faster than the binary there too, not 4 s slower.

### What Geng has already

- **The Core and the oracle.** `Geng.Core` is the IR, and
  `Geng.Core.Wire.write` writes a module byte for byte (§SH19,
  `harness/core-pass`). The binary's `GENG_DUMP_WIRE` writes every module
  of a program as encoded pre-pass Core. Step 3 can therefore be held to
  the binary's bytes, types and spans included. `core-golden`'s text leaves
  the types out.
- **The solver's result.** `Geng.Solve`'s `Solved` already has what
  `resolveInstances` is given: the annotations, the node types, the Core
  node types, the defaults and the literal widths.
- **The helpers the lowering calls.** `Core.Order` is `Geng.Core.Order`.
  `Core.Prim`'s table is `Geng.Core.Prim`. From `Core.Refs`, `freeLocals`
  and `patternBinders` are in `internal/passes`' `Geng.Pass.Walk`, and
  `refsIn` is in `Geng.Core.Link`. The front would take them from there or
  move them into `core-wire`.
- **Lower.Type's memo.** It shares lowered types by `StableName`, so the
  lowering of a shared type is paid once. Geng's Core types are interned
  (Dnene195, §SH43), so the port needs no memo of its own.

### What has to be decided in the port

- **One canonical type, not two.** The front's tree has `Canonical.Type`,
  and the solver has `T.CanType` (fields in a `Dict`, not an array). The
  Haskell has one. The resolve reads node types on every use and declared
  types (instances, class signatures) less often. The lowering reads Core
  node types almost only (`typeOf`), and `canTypeOf` in four places. The
  module's declared types are as large as its source, and the front already
  converts them (`Constrain.Type.canType`). The solver's node types are
  shared trees, and converting them without a memo is the walk that cost
  §SH41 188 s. So the resolve and the lowering take the solver's
  `CanType`, and the module's own types are converted once.
- **The elaboration's oracle.** The elaboration is what the resolve hands
  the lowering. Held only by the Core, a difference in a witness would
  show in the lowering's output. A text dump of it beside the constraint
  dump, under `GENG_DUMP_SOLVE`, holds the resolve before the lowering is
  ported, as the constraint was held before the solve (§SH41). Its maps
  are walked in key order, which Geng's `Dict` order on UTF-8 names
  matches.
- **The errors.** Step 3 refuses with `Error/Instance` (5 constructors),
  `Nitpick/PatternMatches` (2: an incomplete match, in an argument, a
  destructuring or a `when`, and a redundant one), `Nitpick/Capability`
  (1), `Error/Main` (4) and `Error/Literal` (3). Their reports have 15
  titles, and the reject cases reach 12. None reaches `MISSING PATTERNS`,
  `UNSAFE PATTERN` or `UNSUPPORTED METHOD SIGNATURE`. As step 1 did for
  syntax (Dnene204) and step 2 for canonicalize, each refusal's `show` is
  dumped and held, and cases pin the three titles first. The messages stay
  step 5's.
- **Literals.** `Core/Lower/Literal` reads a float's text with Haskell's
  `read`, and the Core keeps the double. The Geng port has to round each
  literal the same way, and the Core bytes are what catch it.

### The order proposed

1. Cases for the three unreached titles. Then the elaboration's dump, and
   `Show` with a dump for each step 3 error, in the binary.
2. The resolve over `T.CanType`, held to the elaboration's dump on the
   corpus, the standard packages and puritty, and its refusals to the
   reject cases.
3. The checks: capabilities, patterns, literals and `main`, held to their
   refusals.
4. The lowering, held to `GENG_DUMP_WIRE`'s bytes, module by module.
5. Measured on node and natively, as §SH42 measured step 2.

## SH45 · P4 step 3: instances, checks and lowering in Geng (2026-12-23, on nene)

§SH44's first four items are done, in its order. The front resolves the
instances, runs the checks and lowers to Core, and each piece matches
the binary byte for byte on every module the bench reaches: the corpus,
the standard packages and puritty.

### The cases and the binary's dumps

Four reject cases reach the three titles nothing reached before:

- `nitpick-missing-patterns`;
- `nitpick-unsafe-pattern-argument` and `nitpick-unsafe-pattern-destructure`;
- `instance-method-signature-second-class` (`UNSUPPORTED METHOD SIGNATURE`).

The last needs a first-party package of its own, `packages/classes`: a user
package cannot declare a class. All four pass on every target, 92 case-runs.

Under `GENG_DUMP_SOLVE` (not with `GENG_DUMP_SOLVE_TIMES`) the binary now
writes four more files per module, all from `Compile`:

| file | what it holds |
|---|---|
| `<Module>.elab.txt` | the `show` of the `Elaboration`, then of the annotations after `withContexts` |
| `<Module>.refused.txt` | the phase that refused (`instances`, `capabilities`, `patterns`, `literals` or `main`), then the `show` of its errors |
| `<Module>.platform.txt` | the platform the module was compiled for, which decides whether `main` runs |
| `<Module>.core.pb` | the module's Core as the lowering made it, encoded |

`GENG_DUMP_WIRE`, which §SH44 proposed as the oracle, writes only the
modules of a program being generated, and so covers no standard package
built on its own. `.core.pb` is the same encoding, written for every
module. `Show` is derived on the errors of `Nitpick.PatternMatches`,
`Nitpick.Capability`, `Error.Literal` and `Error.Main` to write them.

### The port

In `internal/front`, 5,779 lines against the Haskell's 4,456:

| Geng | Haskell | lines |
|---|---|---:|
| `Geng.Front.Resolve` | `Type/Resolve.hs`, with `Compile`'s `resolveInstances` and `withContexts` | 1,569 |
| `Geng.Front.Resolve.Show` | | 182 |
| `Geng.Front.Literal` | `Core/Lower/Literal.hs`'s `decode` | 94 |
| `Geng.Front.Nitpick` | `Nitpick/Capability.hs`, `Compile`'s `checkLiterals`, and the `show`s | 357 |
| `Geng.Front.Nitpick.PatternMatches` | `Nitpick/PatternMatches.hs` | 572 |
| `Geng.Front.Nitpick.Main` | `Nitpick/Main.hs` | 114 |
| `Geng.Front.Lower.Type` | `Core/Lower/Type.hs` | 194 |
| `Geng.Front.Lower.Expression` | `Core/Lower/Expression.hs` and `Core/Lower/Literal.hs` | 2,095 |
| `Geng.Front.Lower.Module` | `Core/Lower/Module.hs` | 602 |

As §SH44 decided, they read the solver's `CanType`. The module's own
types are converted by `Constrain.Type.canType` where they are read.
The lowering takes the solver's Core node types and lowers again only
the nodes that defaulting closed, as `lowerClosed` does. It writes
through `Geng.Core.Wire.write`. `freeLocals` and `patternBinders` are
copied into `Lower.Expression` rather than imported from
`internal/passes`, so the front does not depend on the passes. The
front now depends on `core-wire` directly.

The bench (`bench/front`) runs the new phases after the solve and times
them apart from writing their dumps: `resolve` (with the capabilities),
`checks` (patterns, literals, `main`) and `lower` (the encoding
included). `run.py` compares `.elab.txt`, `.refused.txt` when the
binary's phase is one ported, and `.core.pb`.

### Measured: the comparison

| | the same |
|---|---:|
| modules canonicalized | 1,350 of 1,350 |
| constraints | 1,221 of 1,221 |
| solves | 1,221 of 1,221 |
| resolves (elaboration and refusals) | 1,199 of 1,199 |
| lowerings (`.core.pb`) | 1,175 of 1,175 |

That is on node, over the corpus, every standard package and puritty.

- **The resolve was the binary's at the first comparison**, on 935 of 935
  modules without puritty.
- **The lowering was 848 of 910 at its first comparison.** All 62
  differences were the primitives' codes. The canonical `VarPrim`'s `op`
  is the `show` of the Haskell constructor; the name the code table is
  keyed by is `prim`.
- **One elaboration is not compared as text.** puritty's `Main`'s
  `.elab.txt` is 1,032,230,908 bytes, since `show` writes out every alias.
  Writing it ran node out of its 20 GB heap. The driver skips the text
  of an elaboration longer than 256 MiB (`run.py`'s `ELAB_LIMIT`). Only
  `Main` is that long; the next, TmuxMode, is 92 MB. `Main`'s resolve is
  held by its Core instead, which is interned and matched.

### Measured: the times

Item 5, as §SH42 measured step 2. `run.py --keep --times --puritty` runs
the binary's times-only build, then each driver, one at a time, on
nene. The driver's `resolve` includes the capabilities, which the
binary counts under `checks`. Each `lower` includes the encoding. The
binary's `core types` is its solve's work, left lazy until `.later.ns`
forces it (§SH44); the drivers' solve builds those types, so their row
is 0. The two drivers again match the binary on every comparison above.

| modules | phase | binary | node | native |
|---|---|---:|---:|---:|
| the corpus, 828 | parse | 0.43 s | 8.10 s | 0.95 s |
|  | canonicalize | 0.43 s | 4.43 s | 0.17 s |
|  | constrain and solve | 0.51 s | 5.69 s | 0.51 s |
|  | core types | 0.05 s | 0.00 s | 0.00 s |
|  | resolve | 0.16 s | 2.24 s | 0.20 s |
|  | checks | 0.02 s | 0.51 s | 0.03 s |
|  | lower | 0.37 s | 5.51 s | 0.75 s |
|  | all | 1.97 s | 26.48 s | 2.60 s |
| the standard packages, 243 | parse | 0.36 s | 2.79 s | 0.64 s |
|  | canonicalize | 0.48 s | 0.94 s | 0.12 s |
|  | constrain and solve | 0.86 s | 2.46 s | 0.51 s |
|  | core types | 0.10 s | 0.00 s | 0.00 s |
|  | resolve | 0.11 s | 0.59 s | 0.11 s |
|  | checks | 0.02 s | 0.14 s | 0.01 s |
|  | lower | 0.53 s | 2.79 s | 0.57 s |
|  | all | 2.46 s | 9.71 s | 1.96 s |
| puritty's other modules, 266 | parse | 0.90 s | 5.65 s | 1.38 s |
|  | canonicalize | 1.52 s | 1.01 s | 0.23 s |
|  | constrain and solve | 20.37 s | 10.52 s | 3.72 s |
|  | core types | 7.87 s | 0.00 s | 0.00 s |
|  | resolve | 0.31 s | 1.65 s | 0.58 s |
|  | checks | 0.06 s | 0.18 s | 0.03 s |
|  | lower | 8.62 s | 10.33 s | 2.42 s |
|  | all | 39.65 s | 29.34 s | 8.36 s |
| puritty's `Main`, 1 | parse | 0.03 s | 0.40 s | 0.10 s |
|  | canonicalize | -0.03 s | 0.17 s | 0.04 s |
|  | constrain and solve | 16.78 s | 117.78 s | 19.67 s |
|  | core types | 5.21 s | 0.00 s | 0.00 s |
|  | resolve | 0.01 s | 5.83 s | 0.42 s |
|  | checks | 0.00 s | 0.03 s | 0.00 s |
|  | lower | 5.90 s | 97.88 s | 4.77 s |
|  | all | 27.90 s | 222.10 s | 25.01 s |

- **Natively, the whole front is faster than the binary on everything but
  the corpus.** The corpus is 828 small modules: 2.60 s against 1.97 s,
  of which parse is 0.52 s and lower 0.38 s. Native's lowering is the
  binary's speed on the standard packages and faster on puritty: 4.77 s
  against 5.90 s on `Main`, 2.42 s against 8.62 s on the rest. The
  resolve of `Main` is 0.42 s against 0.01 s, small either way.
- **On node, `Main`'s lowering is 97.9 s**, 20 times native's. It
  builds Core types, and node's interning is the register's open item
  (§SH43). The node slowdown is temporary (open-items, 12-23) and is not
  chased here.
- The binary's -0.03 s for canonicalizing `Main` is as measured.
  `FrontTimes.forced` takes away the least of three re-runs of the walk
  that forces the result, here `length . show` of the canonical module.
  For `Main` that walk is large, and the subtraction overshoots.

P4 step 3 is done. The error messages are rendered later, as §SH44 said.

## SH46 · P4 step 4 surveyed: interfaces, the dependency cache and the module graph (2026-12-24, on nene)

Step 4 (Dnene202, §SH36's order) moves what the binary keeps between
builds, and the build of a project's modules around the front, to Geng.

### What there is to move

The Geng command line already resolves the packages, reads every source,
its own and each dependency's, and hands them to the binary as the JSON
command (`Compiler.Backend`). The binary does the rest:

| piece | Haskell | lines | what it does |
|---|---|---:|---|
| the interface | `Gren/Interface` | 338 | `fromModule`: a module's exported values, unions, aliases, binops, classes, capabilities, measures, and the instances it can see, its imports' included; and the `Data.Binary` of each |
| the module graph | `Build` | 1,240 | the crawl from the roots, import problems, cycles, roots inside and outside the source directories, what to recompile (`Details.Local`'s source fingerprint and build numbers), each module's `.greni` and `.grenc` |
| the dependency cache | `Gren/Details` | 1,210 | each package's fingerprint (a Merkle hash over its sources and its dependencies'), its build when the cache has none, `Debug` and target checks, and one `Data.Binary` file per package: interfaces, Core, kernels, docs |
| files | `File`, `Directories`, `Gren/Fingerprint` | 657 | atomic writes, the cache's paths and its pruning, SHA-256 |

About 3,300 lines, less the concurrency (Dnene200: one module at a time).
`Generate` (1,393) is what comes after the front: the whole program, the
refinement cut, the checks on roots and `Debug`, and the hand-off to the
worker. It goes in step 7's cut, with the hand-off it ends (Dnene203).
`Reporting/Exit`'s messages are step 5's.

The binary leaves three kinds of file in `Data.Binary`: a `.greni` per
module and `d.dat` (the project's `Details.Header`) in `.geng/`, and a
`<fingerprint>.dat` per dependency under `$GENG_HOME`.

### What Geng has already

- **The schema and a reader.** `schema/geng/interface/v1.proto` (Dnene199)
  and `Geng.Front.Interface.fromV1`, which the front's bench reads every
  interface with (§SH40).
- **An oracle for the interface, byte for byte.** `GENG_DUMP_INTERFACE`
  writes every interface a module is given in that schema. Dnene199
  expected none; the dump is one. It is written by the importers, so a
  module nothing imports (`Main`) has none.
- **An oracle for the builder.** The `cache` gate builds every accept case
  twice and holds the second build to the first's bytes, what was
  recompiled (read from `GENG_DUMP_IR`), `touch` against a changed byte,
  and a damaged cache; and three scenarios, two entrypoints sharing a
  library, three projects sharing a `GENG_HOME`, and a `[sources]` package.
- **Cache files from Geng.** The ownership checker keeps a record per
  module under `$GENG_HOME`, written by rename (`Terminal.Own`).

### Measured: what the cache holds and costs

A cold build of `compiler/`, in a copy of the tree with a `GENG_HOME` of its
own, node 22.22.3, under `MemoryMax=24G`: 60.0 s. A warm build that changes
nothing: 38.2 s, twice; after a line added to `Terminal.Unknown`, 39.8 s.
The warm build is the passes and the backends, not the front.

**The files.** The 87 `.greni` are 9.29 MB, 3.3 times the 2.81 MB of Core
beside them (`Main`'s 439 KB); `d.dat` 0.04 MB; the 14 dependencies' `.dat`
22.6 MB. The same interfaces in the new format (`GENG_DUMP_INTERFACE`, 86
modules in both) are 8.83 MB against 8.85 MB: the format changes nothing in
size.

**The instance closure is most of it.** Each interface carries every
instance its module can see (D122), so each module repeats its imports'.
In the 304 interfaces the build dumped, 1,089 distinct instances (0.43 MB)
are written 48,551 times, 19.15 MB of 31.7 MB, and up to 772 in one
interface. Kept once per package, the same interfaces would be 14.6 MB. The
register's B9 named this from the code and asked for it to be measured.

**The binary's warm build**, from `strace -tt` on its file operations
(which slows it somewhat): it starts, reads the command and the 19 `.dat`
in 0.17 s, then does no file I/O for 2.1 s, decoding the command and the
dependencies' cache and fingerprinting every source, then reads the 87
`.greni` and `.grenc` in 0.8 s, and hands the refinement checker and the
JavaScript stage their Core (49 and 321 `.corepb`), which go at the cut. A
warm crawl parses nothing: a module whose source has the fingerprint
`d.dat` recorded is taken from the cache.

**Hashing.** A build of `compiler/` feeds SHA-256 6.88 MB of its 18
dependencies' sources (the byte counts the `.dat` names begin with) and
2.77 MB of its own. Geng's only SHA-256 is `std/crypto`'s, which is
WebCrypto and has no native form; the passes' `NameHash` is FNV-1a, too
weak to name a cache shared by every build on the machine.

**Geng's decode.** The front's bench now times the decode and conversion
of every interface a module imports (`<Module>.interfaces.txt`), each
importer decoding its own copy as the bench does:

| modules | interfaces read | node | native |
|---|---:|---:|---:|
| the corpus | 237.1 MB | 26.06 s | 3.51 s |
| the standard packages | 87.2 MB | 6.19 s | 1.12 s |
| puritty's other modules | 165.6 MB | 12.22 s | 2.68 s |
| puritty's `Main` | 18.6 MB | 1.23 s | 0.32 s |

About 67 MB/s natively and 9 to 15 MB/s on node. On the corpus the
interfaces cost more than the whole front (2.60 s natively in the same
run, the phases otherwise as §SH45's, `Main`'s lowering 8.75 s natively
in this run against 4.77 s in §SH45's). A builder decodes each interface
once per build, not once per importer; for `compiler/` that is the 31.7
MB above, about 0.5 s natively and 2 to 3 s on node, and 14.6 MB with the
instances kept once.

### What has to be decided

1. **The instances on disk.** The closure is what lets an importer union
   its direct imports' instances and nothing else (D122). One process
   building one module at a time has every interface it read in memory,
   so it can make the closure there, shared, from each module's own. The
   leaning: an interface on disk keeps its own module's instances, the
   builder makes each module's closure in memory, and the bench holds that
   closure, encoded as `v1`, to the binary's `.iface.pb` byte for byte, so
   the oracle stays. Against: nothing reads the files but the builder.
2. **Read only what is needed.** A warm build that recompiles nothing
   needs no interface, and the front needs no dependency's Core; the
   passes need the Core of the modules a program reaches. The leaning: a
   package's cache is its interfaces in one file and each module's Core in
   its own `.corepb`, as `.geng/` already is, and an interface is decoded
   only when a module that imports it is compiled. That is B9's other
   half.
3. **The fingerprint.** SHA-256 in Geng, the same count and 128 bits as
   `Gren.Fingerprint`, on node and natively, one code path, measured on the
   9.7 MB above. The leaning, since a weaker hash that collides gives a
   wrong build silently.
4. **Held before the cut.** A `bench/build` driver: the Geng builder given
   what the command line gives the binary (the command, dumped), compiling
   through the front of steps 2 and 3, writing each module's interface and
   Core and the list of what it compiled; held to the binary's
   `.iface.pb` and `.core.pb` on the corpus, the standard packages,
   puritty and `compiler/`, and run through the `cache` gate's sequences
   beside the binary, the recompiled sets compared. The binary dumps each
   module's own interface too, so `Main`'s is held. Errors are compared by
   their `show`, as in step 3; their messages are step 5's.
5. **What stays in the cache for later steps.** Kernels are carried as
   they are; a package's docs join its cache in step 6, and `geng doc`'s
   side file (Dnene182) with them.

### The order proposed

1. The binary dumps each module's own interface; `Interface.fromModule`
   and its `v1` writer in Geng, held to the dumps.
2. SHA-256 and the fingerprints, held to the binary's `.dat` names and
   `d.dat`'s.
3. The module graph and the project cache, in `bench/build`, held to the
   binary's Core and interfaces and to `cache`'s recompiled sets.
4. The dependency cache in the new layout, with the closure made in memory
   (if question 1 goes that way), held the same way.
5. Measured on node and natively: a cold and a warm build of `compiler/`
   and of puritty.

## SH47 · Step 4's five questions decided (2026-12-24, on nene)

Gilbert took all five leanings of §SH46 (2026-12-24):

- **Dnene206 · An interface on disk keeps only its own module's
  instances.** The builder, one process with every interface it has read
  in memory, makes each module's closure there, shared, from its imports'.
  The bench encodes that closure as `v1` and holds it to the binary's
  `.iface.pb` byte for byte, so the oracle stays. This replaces D122's
  closure in the file, not in what canonicalize is given.
- **Dnene207 · A build reads only what it needs.** A package's cache is its
  interfaces in one file and each module's Core in a `.corepb` of its own,
  as `.geng/` already keeps them; an interface is decoded only when a
  module that imports it is compiled, and the front reads no dependency's
  Core (B9).
- **Dnene208 · The fingerprint is SHA-256 in Geng**, one code path on node
  and natively, with `Gren.Fingerprint`'s shape: the count of bytes fed and
  128 bits of the hash.
- **Dnene209 · The builder is held before the cut in `bench/build`**: the
  Geng builder given the command the binary is given, compiling through
  the front of steps 2 and 3, held to the binary's `.iface.pb` and
  `.core.pb` on the corpus, the standard packages, puritty and
  `compiler/`, and to the `cache` gate's recompiled sets run beside the
  binary. The binary dumps each module's own interface as well. Errors are
  held by their `show` until step 5.
- **Dnene210 · Kernels are carried in the cache as they are; docs join it
  in step 6**, with `geng doc`'s side file (Dnene182). `Generate` goes with
  step 7's cut.

## SH48 · P4 step 4.1: a module's interface made in Geng (2026-12-24, on nene)

Step 4.1 of §SH46's order: the binary dumps each module's own interface,
and the front makes it.

- **The binary** writes a module's interface under `GENG_DUMP_INTERFACE` as
  soon as it is made (`InterfaceDump.writeOwnIfDumping`), in the project's
  build (`Build.compile`) and a dependency's (`Details.compile`): the same
  file and bytes an importer writes, so a module nothing imports, such as
  an application's `Main`, has one too.
- **`Geng.Front.Interface.fromModule`** is `Gren.Interface.fromModule`. It
  takes the canonical module, the solver's annotations with their contexts
  put back (`Resolve.withContexts`) and the interfaces the module imports.
  It keeps what the exports name, makes private the unions, aliases and
  classes they do not, and points each exported infix at a value first and
  a class method second, as `toOp` does. The instances are the module's own
  over its imports', each import's taken in import-name order when two
  give one key, in `Can.InstanceKey`'s order (module, then package, as
  `ModuleName.Canonical` compares). The solver's annotations become
  canonical ones by a walk of their own, without a memo, since an
  exported value's annotation is a tree as it is in the file.
- **`toV1`** is `fromV1` the other way: every map in key order, every
  message field present, as `Gren.InterfaceDump` writes them. The bytes are
  `Protobuf.Encode.encode V1.encodeInterface`.
- **The bench** writes each module that compiles its interface as
  `.iface.pb` and holds it byte for byte to the binary's.

**Measured:** 1,176 of 1,176 interfaces the same, on node and natively, on
the corpus, every standard package and puritty, `Main` among them, the
instance closures included (`bench/front/run.py --native --puritty`). The
other comparisons are unchanged: 1,351 modules, 1,222 constraints and
solves, 1,200 resolves, 1,176 lowerings.

The closure is still made as the binary makes it, from each import's
closure. Dnene206 has the file keep only the module's own instances and the
builder make the closure; that lands with the builder (steps 4.3 and 4.4),
held to these same bytes.

## SH49 · P4 step 4.2: SHA-256 and the fingerprints in Geng (2026-12-24, on nene)

Step 4.2 of §SH46's order (Dnene208): the hash and the fingerprints that name
the dependencies' caches and say whether a project's own record applies.

- **`Geng.Front.Sha256`** is SHA-256 (FIPS 180-4) in Geng, one code path on
  every target: the words are `UInt32`, whose arithmetic wraps at 2^32
  everywhere, the message is read in 64-byte blocks with `Bytes.get`, and the
  last block is copied with its padding. It gives `sha256sum`'s digest on
  the empty string, `abc`, the 448-bit vector, every length from 55 to 65
  bytes where the padding changes shape, and a Korean UTF-8 string.
- **`Geng.Front.Fingerprint`** is `Gren.Fingerprint` feed for feed: the count
  and the chain (the digest before, the run's length as eight bytes least
  significant first, the run), `chars`, `word64`, `fingerprint`, `toHex` and
  `toName`; and `packageFingerprints` and `dependencyFingerprint` as
  `Gren.Details` makes them, each package once, its name, version, exposed
  modules sorted and counted, platform, sources by module name, then its
  direct dependencies' fingerprints in name order, `core` among them for
  every package but `core`. Geng orders strings by code point, which is the
  UTF-8 byte order the binary's `Utf8` compares by.
- **`bench/build`** is the builder's bench (Dnene209). `capture.sh`, as
  `GENG_BIN`, keeps the command the command line writes the binary, the whole
  build as one JSON line and then `go`; the binary is the wrapper's own
  process and `tee` runs beside it through a FIFO, since a pipeline would
  have the shell wait on `tee`, and `tee` on an input the command line closes
  only once the shell exits. The driver decodes each command's dependencies
  and writes their fingerprints; the run holds each to a file of the
  binary's, `artifacts/<package>/<version>/<toName>.dat`, and the set's to
  what the project's `d.dat` begins with.

**Measured** (`bench/build/run.py --native --puritty --compiler`): every
accept case the node target builds, each standard package built as the
`docs` gate builds it, puritty and `compiler/`, 317 commands: **769 of 769
fingerprints the same**, on node and natively. Hashed, by the packages' own
feeds:

| projects | commands | hashed | node | native |
|---|---:|---:|---:|---:|
| the corpus | 267 | 314.03 MB | 23.69 s | 1.12 s |
| the standard packages | 48 | 60.79 MB | 4.58 s | 0.22 s |
| puritty | 1 | 3.94 MB | 0.29 s | 0.01 s |
| `compiler/` | 1 | 6.88 MB | 0.51 s | 0.03 s |

About 13 MB/s on node and 280 MB/s natively. A build of `compiler/` hashes
its 6.88 MB of dependency sources in half a second on node and 25 ms
natively; the project's own 2.77 MB (§SH46), each module's source
fingerprint, is step 4.3's. The binary's own hashing was not timed apart.

## SH50 · P4 step 4.3: the module graph and the project cache in Geng (2026-12-24, on nene)

Step 4.3 of §SH46's order: a project built module by module in Geng, its
own cache kept and read back, held to the binary's Core, interfaces and
recompiled sets (Dnene209).

- **`Geng.Front.Compile`** is `Compile.compile` for one module, in the
  binary's order: parse, canonicalize and number, capabilities, the solve,
  the instances, the patterns, the literals, `main`, then the lowering. The
  first phase that refuses is the error, as its `show` for now. A module
  of `core` is parsed without the default imports, as `Parse.Module`
  parses it; giving them made `core`'s own build a cycle of 27 modules.
- **`Geng.Front.Build`** is `Build.fromMainModules` and `fromExposed` for
  the project's own modules: the crawl from the roots, a module's status
  (cached when its source fingerprint is the record's and its interface
  file has the recorded fingerprint; otherwise parsed, a bad, missing,
  mismatched or reserved name refused), the default imports, the foreigns
  (a module two direct dependencies expose is ambiguous), the cycle check
  over an ascending node list, and the recompile decision with the record's
  pair of build numbers (D99): a module is compiled again when an import is
  new or changed after its last compile, or when its Core file is missing
  or does not have the recorded fingerprint. An interface that comes out
  the same keeps its last change, so nothing that imports it is
  recompiled. The build number is the last one plus one; the record is
  written last, after a build with errors too, and not after a cycle, and
  a module the build did not reach keeps its entry. `Build` is given its
  files as tasks (`Io`), so the drivers give it `FileSystem` on node and
  `os` natively.
- **The cache.** Each module's interface, `<Module>.iface.pb`, with only its
  own instances (Dnene206); `Interface.ownOnly` drops the rest and
  `withImports` gives a cached interface back the instances its imports
  see, in import order, the first kept. Each module's Core, the wire bytes
  of a `.grenc`, in `<Module>.core.pb`. And the record, `details.pb`:
- **Dnene211 · The project's record is protobuf**, `schema/geng/build/v1.proto`,
  generated into `Geng.Build.V1` and held by the `proto` gate like the
  interface's (Dnene199): the dependencies' fingerprint, the outline's text,
  the build number, and per module its path, source fingerprint, imports,
  last change, last compile, and the fingerprints of its interface and
  Core files. Gilbert took it (2026-12-24).
- **`bench/build`** captures each project with every interface the binary
  reads or writes dumped (§SH48) and keeps its `.grenc` files. Each accept
  case the node target builds in a workspace of its own is then built four
  times more by the binary, as the `cache` gate's checks 1, 5 and 6 do:
  warm, a comment added to its root module, that module's `.grenc`
  deleted, and every file of its cache scribbled over, each step's command
  kept with the modules the binary lowered. The gate's check 7 (an
  entrypoint a build sat out while `Lib`'s interface moved) and its
  interrupted build (`Lib`'s new interface written, the record from before
  put back, then `AppA`'s Core cut to half) are captured the same way. The
  driver builds each step from an empty cache of its own, reading the
  dependencies' interfaces from the dump and doing to its cache what the
  step did to the binary's.

**Measured** (`bench/build/run.py --native --puritty --compiler`), 1,372
commands:

- **948 of 948 modules** the first build compiled have the binary's Core
  and interface byte for byte, the interface the closure an importer sees,
  over 291 builds, on node and natively; and no module compiled by one and
  not the other.
- **1,057 of 1,057 later builds** recompiled the modules the binary
  lowered: 263 each of warm, comment, deleted Core and scribbled, and the
  five steps of the two scenarios, on node and natively.
- 2,022 of 2,022 fingerprints the same (§SH49's check, over every step's
  command).

The first build, natively, reading the interfaces not counted:

| projects | builds | modules | native |
|---|---:|---:|---:|
| the corpus | 263 | 521 | 2.8 s |
| the standard packages | 24 | 243 | 2.6 s |
| puritty | 1 | 93 | 31.4 s |
| `compiler/` | 1 | 87 | 1.6 s |
| the scenarios | 2 | 4 | 0.01 s |

On node the 291 took 317.3 s and natively 38.4 s. Errors are not yet held
to the binary's: no build in the run refused, so the crawl's problems, the
cycle and the phases' errors are held by step 5, with their messages.
Step 4.4 moves the dependencies' caches to this layout, the closure made in
memory there too.

## SH51 · P4 step 4.4: the dependency cache in Geng (2026-12-24, on nene)

Step 4.4 of §SH46's order: the project's dependencies built in Geng, each
package once into a shared cache in Dnene207's layout, the instances an
importer sees made in memory (Dnene206), and held as step 4.3 holds the
project.

- **`Geng.Front.Dependencies`** is `Gren.Details.build` and `compileDep`:
  each package after its direct dependencies, read from the cache when it
  can be and compiled when not. A package is compiled from its exposed
  modules, crawled as `crawlModule` crawls them: a name a direct dependency
  exposes is that package's module unless only `core` exposes it, it is
  not a default import and the package has one of its own
  (`gatherForeignInterfaces`' `finalize`, `givesWay`, Dnene137); a name two
  expose is ambiguous; one nothing has is the binary's `CrawlCorruption`,
  with its text. Each module is compiled after its imports, given those
  imports' interfaces as `Details.compile` gives them.
- **Dnene212 · A dependency's cache is a directory**,
  `artifacts/<package>/<version>/<name>/`, `<name>` the package's
  fingerprint's `toName` as the binary's `.dat` is named: each module's
  Core in `<Module>.core.pb`, and `package.pb` written last, a `Package` of
  `schema/geng/build/v1.proto`. It lists the modules in the order they were
  compiled, each with whether the package exposes it, its interface with
  its own instances only, the modules it imports that have an interface
  and the package each is of, and its Core's fingerprint. Reading it
  decodes the interfaces in that order and gives each the instances its
  imports see (`Interface.withImports`), and reads no Core. A
  `package.pb` that is missing, does not decode or names an import nothing
  read gives means the package is compiled again; a package one of whose
  modules' Core will not encode is not written at all, as
  `writeDepArtifacts` writes no `.dat`.
- **The binary dumps a dependency's Core**: under `GENG_DUMP_INTERFACE`,
  each module `Details.compile` compiles writes `<home>/<Module>.core.pb`,
  the wire bytes its `.dat` keeps, beside its interface.
- **`bench/build`**: the driver builds the command's dependencies into a
  cache beside the binary's `GENG_HOME` (`<home>-geng`), shared by the
  captures that share the home, so a package is compiled once as the
  binary compiles it once, and the project is built given the interfaces
  read from it, not from the dump. The run holds each dependency module the
  binary compiled in a capture to the Core in the driver's cache for that
  package, and each interface of a dependency the binary gave a module to
  the one the driver read or made, byte for byte.

**Measured** (`bench/build/run.py --native --puritty --compiler`), 1,372
commands:

- **1,812 of 1,812 dependency modules** the binary compiled have its Core,
  and **4,874 of 4,874 dependency interfaces** it gave a module are the
  driver's, on node and natively.
- 948 of 948 project modules with the binary's Core and interface, built
  now against the interfaces the driver read; 1,057 of 1,057 later builds
  recompiled what the binary did; 2,022 of 2,022 fingerprints.

The corpus's dependencies are compiled once for the corpus's home before
any case is captured (the harness's runner warms it), so its dumps hold
only the packages of cases that have their own; `core` is held through the
standard packages', puritty's and `compiler/`'s captures, each from an
empty home.

Natively, the dependencies and then the project, each capture's first
build:

| projects | builds | packages compiled, of read | dependencies | project |
|---|---:|---:|---:|---:|
| the corpus | 263 | 7 of 313 | 2.8 s | 7.2 s |
| the standard packages | 24 | 52 of 52 | 13.9 s | 4.7 s |
| puritty | 1 | 13 of 13 | 3.6 s | 35.3 s |
| `compiler/` | 1 | 18 of 18 | 6.0 s | 2.8 s |

The project's times are higher than §SH50's (puritty 31.4 s, the corpus
2.8 s) in a run that also builds the dependencies; not looked into, and
step 4.5 measures cold and warm builds apart. The cache: `compiler/`'s
dependencies take 21.1 MB in the new layout, 11.6 MB of it the
`package.pb`s, against 23.9 MB of the binary's `artifacts/`; puritty's
12.2 MB against 13.3 MB.

**Not yet carried**, each a refusal the binary makes of a dependency,
held with the errors in step 5: `refuseDebug` (a package reached by a
version that calls `Debug`, Dnene102) and `targetDrift` (D318), both asked
of the Core, cached or not, which with Core not read on a cached package
means keeping what they need in `package.pb`; a dependency's syntax,
crawl and compile errors, which the module has, by their `show`. A
dependency's documentation and `geng doc`'s side file are step 6's
(Dnene210); the private interfaces of the indirect dependencies'
modules, which only generation reads, go with step 7. No standard package
has a kernel module, so the kernels are not carried; the files are
written in place and not by rename.

## SH52 · P4 step 4.5: cold and warm builds measured (2026-12-24, on nene)

Step 4.5 of §SH46's order: a cold and a warm build of `compiler/` and of
puritty, by the binary and by the builder in Geng (steps 4.3 and 4.4) on
node and natively.

**How** (`bench/build/times.py --native`, after `run.py --puritty
--compiler`): the binary is given the command the command line captured,
on its input, in the project's directory and with the capture's
`GENG_HOME`; it takes no arguments, and with the output `null` it stops
once the build is done (it then refuses for want of the command line's
ownership check, which comes after). The drivers build the same capture,
the dependencies into `<home>-geng` and then the project. Cold is with
every cache removed, warm is the build after it with nothing changed; each
is the median of three runs of the whole process, wall time. The driver's
own counts of its dependencies and its project leave out its start and
the decoding of the command, a 10 MB JSON line for `compiler/`, which the
front in Geng, reading the files itself, will not have; and the writes for
the comparison, which `times.py` turns off.

| project | build | binary | node | | | native | | |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| | | wall | wall | deps | project | wall | deps | project |
| `compiler/` | cold | 6.17 s | 29.58 s | 22.76 s | 6.64 s | 7.65 s | 5.99 s | 1.61 s |
| `compiler/` | warm | 0.77 s | 2.82 s | 1.36 s | 1.32 s | 0.29 s | 0.20 s | 0.05 s |
| puritty | cold | 27.61 s | 285.97 s | 12.60 s | 273.22 s | 38.50 s | 3.53 s | 34.67 s |
| puritty | warm | 0.61 s | 3.20 s | 0.92 s | 2.10 s | 0.27 s | 0.14 s | 0.10 s |

- **Warm, natively the builder is faster than the binary**: 0.29 s against
  0.77 s for `compiler/` and 0.27 s against 0.61 s for puritty, the
  process included. Of that the dependencies are most: each package's
  `package.pb` decoded whole and its instances made again, 0.20 s for
  `compiler/`'s 18 packages. Dnene207 would decode an interface only when
  a module that imports it is compiled; at 0.2 s that is not built
  (register), as a sub-second saving does not buy it.
- **Cold, natively it is slower**: 7.65 s against 6.17 s for `compiler/`,
  38.5 s against 27.6 s for puritty. The binary compiles modules that do
  not depend on each other at once, on every core (§SH36: 71% of its CPU
  is the parallel collector); the builder in Geng compiles one module at a
  time (Dnene200). puritty's project takes 34.7 s natively, of which
  `Main`'s front was 25.0 s alone in §SH45; the rest was not looked into.
- **On node** the cold builds are 4.8 and 10 times the binary's, puritty's
  `Main` most of it, the front's node slowdown that is not chased
  (2026-12-23); warm is 2.8 and 3.2 s.

The first runs counted, in the project's time, the driver encoding every
dependency interface the dump has for the comparison (77% of a warm
build's samples under `perf`), and then, Geng being strict, still made
those bytes when the write was skipped; the numbers above are with the
writes passed as a function and not made.

Step 4 is done: interfaces, the fingerprints, the module graph, the
project cache and the dependency cache are in Geng, the binary's byte for
byte on the corpus, the standard packages, puritty and `compiler/`.

## SH53 · P4 step 5 surveyed: the reports (2026-12-24, on nene)

Step 5 of §SH36's order: what the binary prints when a build fails, and
what it prints when one does not, written by the front in Geng and held to
the binary's. This section measures what that is, what the corpus pins of
it, and proposes the order.

### What there is

`wc -l`, the Haskell's reports and what they lean on:

| piece | lines | what it is |
|---|---:|---|
| `Reporting/Error/Syntax` | 6,740 | the parser's errors: 37 types, 296 constructors, a message for each |
| `Reporting/Error/Canonicalize` | 2,331 | 107 constructors (§SH40) |
| `Reporting/Error/Type` | 2,113 | the solver's errors, by the category and context of each |
| `Type/Error` | 459 | two types compared: the difference an error shows, and its hints |
| `Reporting/Error/{Instance,Pattern,Literal,Main,Import,Capability,Docs}` | 1,153 | the later phases' and the imports' |
| `Reporting/Error/Json` | 388 | `--report=json`, for an editor |
| `Reporting/{Doc,Error,Report,Suggest,Annotation,Result,Warning}`, `Render/{Code,Type,Localizer}` | 1,415 | the document, a report's frame, a code snippet with its carets, a type as an importer names it, the suggestions |
| `builder/src/Reporting/Exit` | 1,873 | the builder's and the commands' own errors, 54 titles |
| `builder/src/Reporting` | 377 | `Compiling (n)`, `Success! Compiled n modules.`, the ending |

The document is `ansi-wl-pprint` 1.1.1, which is a shim over
`prettyprinter` 1.7.2: `renderPretty 1 80` is `layoutPretty` at 80
columns with a ribbon of 1.0, and `plain` drops the colors. The reports
use about 25 of its combinators, `reflow` 887 times, `stack` 235,
`fillSep` 227, `indent` 191, `vcat` 124, and the colors (`dullyellow`
287, `cyan`, `green`, `red`); `hang`, `align`, `sep`, `cat` and `hsep`
a few times each. Nothing on the Geng side renders a report but the
command line's own messages; `std/compiler` has `String.EditDistance`,
which `Suggest` is.

What the front in Geng has of the errors: canonicalize's are the
Haskell's constructors, held by `show` (§SH40); the solver's
`Geng.Solve.Type.Error`, with its `ErrorType`, `Category`, `Context` and
`Expected`, are P1's; the instances', patterns', literals' and `main`'s
are held by `show` (§SH45). **The parser's are not**: the front's parser
is `std/compiler`'s combinator parser, which fails with a list of dead
ends that `Compile.parse` turns into a string, where the Haskell's
`Parse.Primitives` builds the constructor of `Error/Syntax` the failure
is in at each point, and that constructor is what the 368 syntax cases
pin (`"syntax-error"`, Dnene204).

### What the corpus pins

Every reject case's `expected.txt` is the binary's whole output, which the
`run` gate holds with the colors taken out (`normalize`): the report or
reports, and the builder's own after them, `PROBLEM BUILDING DEPENDENCIES`
among them, in 44 cases. The first report's title, by the Haskell module
whose title it is: syntax 365 cases, canonicalize 126, type 21, instance
12, the builder's `Exit` 13, literal 5, pattern 4, `main` 4, import and
capability 1 each; 36 more begin with a title made at run time (`PROBLEM
IN ` and a name) or one the Geng side writes (the refinement checker's).
Nothing pins `--report=json`, or a color.

**Measured: what the reject cases reach** (a copy of the binary with
`-fhpc` on the reporting modules, every reject case staged as the harness
stages it, packages included, 588 runs, the counts summed):

| module | alternatives | expressions |
|---|---:|---:|
| `Error/Syntax` | 89% (440/490) | 90% |
| `Error/Canonicalize` | 77% (194/250) | 74% |
| `Error/Type` | **31% (101/319)** | 33% |
| `Type/Error` | **54% (55/101)** | 54% |
| `Error/Instance` | 80% (25/31) | 91% |
| `Error/Pattern` | 47% (8/17) | 59% |
| `Error/Literal`, `Error/Main` | 100% | 95%, 88% |
| `Error/Import` | 14% (1/7) | 15% |
| `Render/Code` | 82% (28/34) | 96% |
| `Render/Type` | 61% (19/31) | 51% |
| `Render/Type/Localizer` | 72% (8/11) | 70% |
| `Reporting/Doc` | 21% (10/47) | 52% |
| `Reporting/Exit` | 12% (17/134) | 8% |

The type errors are the gap: two thirds of `Error/Type`'s alternatives
and half of the type differences are never run, where most of what a
user is told about a program that does not typecheck is written. Much of
`Exit` is the package commands' and is step 6's; `Doc`'s missing
alternatives are mostly the JSON writer and the colors.

### What has to be decided

1. **The parser.** The syntax cases are held to the Haskell's error
   constructors, and the front's parser cannot give them without its
   error type and its failure points remade on the Haskell's: in a
   combinator parser the error is the dead ends left when every branch
   failed, where the Haskell's names the context it was in at each step
   (`specialize`, each `word1` given its error). Two ways:
   - *the front's parser remade to carry the Haskell's errors*, as
     Dnene201 and Dnene205 have it: every failure point of 5,400 lines
     matched to one of 296 constructors, the dead-end machinery left in;
   - *or `Parse/` ported*: 4,939 lines of the Haskell's parser and its
     primitives in Geng, building `Src` directly, its errors the Haskell's
     by construction. `ToSrc` (1,055 lines) and its approximations (§SH40)
     go with it, and the front's tree is the binary's exactly; the letter
     tables are kept. What was held of the front's parser is held again
     by the benches that hold it (`bench/front`, `bench/build`). The
     front's copy of `std/compiler`'s parser then goes, and `std/compiler`'s
     stays what `geng fmt` and `geng doc` read.
   The leaning: the port, since the error constructors are where the
   parser's control flow is, and it removes `ToSrc`.
2. **Coverage first.** As Dgmk102 had for syntax (§SH38): reject cases for
   each alternative of `Error/Type`, `Type/Error`, `Error/Pattern`,
   `Error/Import`, `Render/Type` and the rest of `Error/Canonicalize` that a
   program can reach, recorded from the binary, before their port; and the
   ones none can reach listed. The leaning: yes, guided by `hpc` as step 1
   was.
3. **What the bench holds beyond the gate.** The gate takes the colors
   out and runs no `--report=json`. The leaning: `bench/build` keeps the
   binary's output for every reject case with `FORCE_COLOR` and with
   `--report=json` as well as plain, and holds the front's renderings to
   all three byte for byte, so colors and the JSON are held without a
   corpus field.
4. **The document.** `prettyprinter` 1.7.2's `layoutPretty` and the 25
   combinators in Geng. The leaning: held first on its own, random
   documents rendered by the Haskell library and by Geng compared, as
   `Graph` was held to `Data.Graph` (§SH40), so that a report that differs
   later is the report's fault.
5. **The builder's errors.** `Exit`'s errors that `make` and `docs`
   reach, the progress and the ending, and the dependencies' refusals left
   from step 4 (`refuseDebug`, `targetDrift`, their errors); the package
   commands' are step 6's. The leaning: in this step.

### The order proposed

1. Cases for the reachable alternatives of the reports `hpc` shows
   unreached, recorded from the binary (if question 2 goes that way).
2. The document in Geng, held to the Haskell library on random documents.
3. The frame (`Report`, `Render/Code`, `Render/Type`, the localizer,
   `Suggest`) and the reports of canonicalize, the types, instances,
   patterns, literals, `main`, capabilities and imports, held in
   `bench/build` to the binary's output, plain, colored and JSON.
4. The parser (question 1), held to the syntax cases' constructors and
   again by every bench that held the front; then `Error/Syntax`'s
   messages, held as in 3.
5. The builder's own: `Exit` for `make` and `docs`, the progress and the
   ending, and step 4's refusals of a dependency.
6. Measured on node and natively.

### Questions for Gilbert

1. **The parser:** port `Parse/` to Geng for the front, removing `ToSrc`,
   rather than remake the front's combinator parser's errors?
2. **Coverage first:** reject cases for every reachable alternative of
   the type, pattern, import and canonicalize reports before they are
   ported?
3. **Colors and `--report=json`** held by the bench, byte for byte,
   rather than by new corpus fields?
4. **The document** held to `prettyprinter` on random documents before
   any report is?
5. **The builder's own errors** for `make` and `docs`, and step 4's
   refusals, in this step, the package commands' in step 6?

## SH54 · The parser ported: the Haskell's errors by construction (2026-12-24, on nene)

Gilbert decided §SH53's first question for the port, and the rest
stand as leanings until he answers them:

- **Dnene213 · The front's parser is the Haskell's `Parse/`, ported**,
  building `Src` directly, with the Haskell's `Reporting.Error.Syntax`
  constructors as its errors. Dnene205's copy of `std/compiler`'s
  combinator parser goes, and `ToSrc` and `Ast/Source` and
  `SourcePosition` with it. `std/compiler`'s parser stays what `geng fmt`
  and `geng doc` read. The letter table is kept as
  `Geng.Front.Parser.Letters`, `std/compiler`'s `Compiler.Parse.Letters`
  line for line under another name.

### What it is

`internal/front/src/Geng/Front/Parser/`, a module for each of the
Haskell's, plus two:

- **`Primitives`** is `Parse/Primitives.hs` in direct style. A parser is a
  function from the state to one of four steps, where the Haskell passes
  four continuations: consumed and succeeded (`Cok`), succeeded without
  consuming (`Eok`), and the two failures (`Cerr`, `Eerr`). Each failure
  carries its row and column and the function that makes its error from
  them, the Haskell's `toError`. `oneOf` tries the next branch only on an
  `Eerr`, as the Haskell's does. The state is the source's bytes, the
  offset, the end, the indent, the row and the column. Rows and columns
  are `Int`s and are not wrapped at 16 bits as the Haskell's `Word16`s
  are. No case of the corpus or of the packages comes near 65,536.
- **`Space`, `Symbol`, `Keyword`, `Variable`, `Number`, `String`,
  `Type`, `Pattern`, `Expression`, `Declaration` and `Module`** are their
  `Parse/` modules. Each failure point gives the constructor the Haskell's
  gives there.
  - The predicate grammar of refinements is in `Type`, as in the
    Haskell's.
  - Comments are not kept: what the formatter's tree holds of them, the
    front never reads.
  - A doc comment is the `Can.DocComment` canonicalize reads.
  - A recursive parser is a function of `{}`, since a top-level value is
    not defined in terms of itself.
- **`Error`** is the 36 types and 327 constructors of
  `Reporting/Error/Syntax.hs`, with `Parse.Symbol.BadOperator` and
  `Gren.Number.Suffix`, and a `show` of each that is GHC's derived
  `Show`. It is generated by `scripts/front-syntax-errors.py`. A
  constructor of more than one field takes a record. Each has a curried
  function to pass where the Haskell passes the constructor.

Without the generated `Error` and the letter table, the port is 6,211
lines, where the Haskell's `Parse/` is 4,939 without its letter table.
The change removes 7,131 lines, `ToSrc`'s 1,055 among them.

The module-name errors are not the parser's. In the Haskell,
`ModuleNameUnspecified`, `ModuleNameMismatch` and `ModuleNameReserved`
come from the builder's crawl, and `Geng.Front.Build.crawlFile` now makes
them as the same constructors. `Build.SyntaxError` is gone, and
`BadSyntax`, `SBadSyntax` and `Dependencies`' `Syntax` and `CrawlSyntax`
carry an `E.Error`.

### Held

- **The syntax cases.** A scratch driver parsed each of the 368
  `"syntax-error"` reject cases' failing module and compared the error's
  `show` with the constructor the case pins. 366 of 368 are the binary's.
  The two left are the module-name cases, `syntax-module-name-mismatch`
  and `syntax-module-name-unspecified`: their errors come from the crawl,
  which the driver did not run. Nothing yet holds the crawl's
  constructors; the reports will, in the order below.
- **Against `ToSrc`.** The same driver parsed every source the front
  bench dumps, 2,916 modules with `core` and the packages each project
  carries, by both parsers, and compared the trees. The new parser
  accepts every one. 1,460 trees are `ToSrc`'s exactly, and the other
  1,456 differ only where `ToSrc` approximated (§SH40):
  - 1,123 differ in where a declaration or a definition starts. The
    Haskell starts a value after its attributes and a destructuring at
    its pattern's parenthesis.
  - 194 differ in a constraint's region. The Haskell's runs through the
    constraint's variable, where `ToSrc`'s ended at the class.
  - 116 have an operator in parentheses, `(|>)`. The Haskell gives it as
    `Op`, where `ToSrc` gave `Parens` around it.
  - 23 differ in a refined field's type, whose `TWhere` the Haskell runs
    to the predicate's end.

  The comparison also found one bug, the pieces of a string literal
  joined in reverse, which is fixed.
- **By the benches.** What follows the parser is held byte for byte to
  the binary, so a region or a tree the Haskell's parser does not give
  would show there.
  - `bench/front`, on the corpus, every standard package and puritty:
    1,351 of 1,351 canonical modules, 1,222 of 1,222 constraints and
    solves, 1,200 of 1,200 resolves, and 1,176 of 1,176 lowerings and
    interfaces.
  - `bench/build`, with puritty and `compiler/`, on node and natively:
    948 of 948 modules with the binary's Core and interface, 1,812 of
    1,812 dependency modules with its Core, 4,874 of 4,874 dependency
    interfaces, and 1,057 of 1,057 later builds recompiling what the
    binary did.

### Measured

`bench/front/run.py --keep --times --keep-times --native --puritty
~/prj/puritty`, on nene, as §SH42 measured, the parse summed per group.
The 2026-12-23 numbers are §SH42's, which counted the combinator parser
and `ToSrc`; the binary's column is its own run each time:

| modules | binary | node, 12-23 | node | native, 12-23 | native |
|---|---:|---:|---:|---:|---:|
| the corpus (823, now 828) | 0.43 s | 8.02 s | 5.96 s | 0.95 s | 0.61 s |
| the standard packages, 243 | 0.36 s | 2.77 s | 1.36 s | 0.64 s | 0.33 s |
| puritty's other modules, 266 | 0.90 s | 5.75 s | 2.52 s | 1.29 s | 1.03 s |
| puritty's `Main` | 0.03 s | 0.40 s | 0.08 s | 0.10 s | 0.03 s |

The port parses faster than the copy it replaces, on node by 1.3 to 5
times and natively by 1.25 to 3.3. Natively it is the binary's speed on
the standard packages and `Main`, and 1.1 to 1.4 times slower on the
rest. The other phases are as §SH45 and §SH52 left them.

### What is next

Step 5's order (§SH53) less its item 4, which this was; the syntax
messages are now ported with the other reports. §SH53's questions 2 to 5
stand as leanings: coverage cases first; the colors and `--report=json`
held by the bench; the document held to `prettyprinter` on random
documents; and the builder's errors in this step.

## SH55 · Step 5's other four questions decided (2026-12-24, on nene)

Gilbert took the four leanings §SH53 and §SH54 left open (2026-12-24):

- **Dnene214 · Coverage first.** Before a report is ported, reject cases
  are recorded from the binary for every alternative of `Error/Type`,
  `Type/Error`, `Error/Pattern`, `Error/Import`, `Render/Type` and the
  rest of `Error/Canonicalize` that a program can reach, guided by `hpc`
  as step 1 was (Dgmk102, §SH38). The alternatives no program reaches are
  listed with why.
- **Dnene215 · Colors and `--report=json` are held by the bench.**
  `bench/build` keeps the binary's output of every reject case plain,
  with `FORCE_COLOR` and with `--report=json`, and holds the front's
  renderings to all three byte for byte; the corpus gains no field.
- **Dnene216 · The document is held first on its own**: `prettyprinter`
  1.7.2's `layoutPretty` and the combinators the reports use, in Geng,
  held to the Haskell library on random documents, before any report is
  held to the binary.
- **Dnene217 · The builder's own errors are in this step**: `Exit`'s
  errors that `make` and `docs` reach, the progress and the ending, and
  step 4's refusals of a dependency (`refuseDebug`, `targetDrift`, the
  dependencies' errors). The package commands' are step 6's.

## SH56 · Step 5.1: cases for the reports' unreached alternatives (2026-12-24, on nene)

Dnene214's first item. The cases must reach every alternative of the
binary's reports that a program can reach. They are recorded from the
binary, before any report is ported. This section is how they were found,
what they reach, and what no program reaches.

### How they were found

The measuring setup is §SH53's: a scratch copy of the tree with `-fhpc` on
the reporting modules, every reject case staged as the harness stages it,
and the counts summed with `hpc sum --union`. Three sources of programs:

- **Variants of the accept cases.** Each single-module accept case had
  one token changed, at sites taken at random: up to 40 in a first round
  and 50 in a second, 25,039 variants in all.
  - The changes: a number replaced by another kind of value, a string by
    a number, an operator by another, a field misspelled, a name or a
    constructor replaced, or an argument added.
  - 19,483 of the variants were refused with a report.
  - A greedy pick of the ones that run boxes the corpus did not, each run
    by at least two new boxes, gave 76.
  - Each of the 76 was then shortened by deleting declarations, and
    elements of arrays and records, while its build kept the same title
    and the boxes it was picked for. Before deleting, the module exposes
    only the declaration the change is in. That took them from 10,853
    lines to 5,630.
  - They are `reject/type-variant-<accept case>`. Each one's doc names
    the case it came from and the report's first sentence.
- **Programs written for the branches the variants missed**: 138 small
  ones aimed at what was still unrun, of which 45 reached something new.
  - They cover:
    - pattern contexts and categories;
    - rigid type variables;
    - the Int and Float casts;
    - `TOO MANY ARGS` for a lambda and for a variant;
    - empty and extensible records;
    - an alias's type variables, unused and unbound;
    - unknown operators and exports;
    - recursive values and aliases;
    - an extern taking `Never`;
    - missing patterns of nested variants and records.
  - They are named for what they are refused for: `type-*`,
    `canonicalize-*` and `pattern-*`.
- **The imports**, written by hand: a module that does not exist, and a
  local module ambiguous with core's default import, with a dependency's
  module, and between two dependencies.
  - The two ambiguous with a local module name the file by the
    workspace's absolute path, which also moves where the paragraph wraps.
  - So their wording is not recorded (`"error-recorded-for": []`). The
    gate holds that they are refused, and `bench/build` holds their text
    in its own workspace (Dnene215).

That is 125 cases, 6,400 lines. Every case but the two path cases says
`"runs-where-recorded": true`, so it runs on `geng-hs` only, where its
text is pinned.

### A reject case starts from a clean build directory

In the first full `run` gate with these cases,
`type-variant-c-post-stall` failed once on `geng-hs`. When it was run alone,
it passed four times out of four. Its MODULE NOT FOUND report suggests
names from every module the build knows, and the build reads the local
modules from `.geng/` in the project. The harness kept that directory
between cases in a workspace, so the list could offer a module from the
case that ran there before. Building `accept/dict-transient-floatin` and
then this case in one directory ends the list with `Case`. With `.geng/`
removed first, it ends with `Extern`, as recorded.
`Workspace.stage` now removes `.geng/` before each reject case. It costs
nothing that could be measured: the reject cases on `geng-hs` took 53.4 s
before and 53.2 s after (`-j 16`). The same report in a real
project still offers a module that was deleted, as long as it is in
`.geng/`. That is the binary's behavior, kept as it is.

### What they reach

The reject corpus before (§SH53's 588 runs) and after, alternatives
run by `hpc report`:

| module | before | after |
|---|---:|---:|
| `Error/Type` | 31% (101/319) | 75% (240/319) |
| `Type/Error` | 54% (55/101) | 88% (89/101) |
| `Error/Canonicalize` | 77% (194/250) | 84% (212/250) |
| `Error/Pattern` | 47% (8/17) | 58% (10/17) |
| `Error/Import` | 14% (1/7) | 85% (6/7) |
| `Error/Instance` | 80% (25/31) | 90% (28/31) |
| `Render/Type` | 61% (19/31) | 87% (27/31) |
| `Render/Type/Localizer` | 72% (8/11) | 81% (9/11) |

By expressions, `Error/Type` goes from 33% to 82% and `Type/Error` from
54% to 86%.

### What no program reaches

These were read in the code and tried with programs, and none reached
them:

- **`Import.AmbiguousLocal`**. Nothing in the Haskell constructs it, so
  two source directories with a module of one name build: the case
  written for it compiled.
- **The left operand's reports of the arithmetic, comparison and append
  operators** (`badAppendLeft`, `badCompLeft`, and `opLeftToDocs`'s arms
  for them). Each of these operators is a class's method, so its left
  parameter is a type variable that any operand fits. The two sides
  clash instead, and that is reported from the right side. Twenty
  programs with a left operand no class takes (a function, a record, a
  Bool, a string) reached none of them; four of the twenty were refused
  for shadowing before typechecking. `(<|)`'s left side, a function
  type, is reachable, and `type-backward-pipe-argument` reaches it.
- **`ClosedClassMissingInstance`**. Only core declares closed classes
  (`Class.fromDeclared`).
- **`DeriveMethodMissing` and `DeriveMethodShape`**. They fire only when
  one of core's derivable classes does not publish a method that derive
  builds.
- **`ExternNotCompiledYet`**. The parser builds an `extern` node only
  inside an extern declaration, which `toNodeOne` takes before
  canonicalizing its body; the comment at the throw says so.
- **A literal among the missing possibilities**: `patternToDoc`'s
  `Chr`, `Str` and `Int` arms. A `when` missing values of a literal's type
  is shown as missing `_`.
- **A report's empty list of notes** (`Report.Report title region []`):
  `hpc` counts the empty list as an expression that no consumer reads.

What is left after these, 79 alternatives of `Error/Type`, 38 of
`Error/Canonicalize` and a few each elsewhere, is not yet classified
alternative by alternative. The reports' port (§SH53's order, item 3)
reads each report's code anyway, and it lists any alternative it finds no
case for, as either reachable (a case is then added) or unreachable (with
the reason).

## SH57 · Step 5.2: the document in Geng, held to `prettyprinter` (2026-12-24, on nene)

Dnene216's item. The binary writes its reports in `ansi-wl-pprint`
1.1.1's compatibility module over `prettyprinter` 1.7.2, colored by
`prettyprinter-ansi-terminal` 1.1.4 (§SH53). `Geng.Front.Doc`
(`internal/front`) is that document in Geng:

- the `Doc` type, the library's constructors but `WithPageWidth`, which
  only `pageWidth` makes and no report uses;
- `text` as `pretty` on a `String` is, a piece per line joined by `line`,
  so a newline in a string is a line break that a group may make a space;
- `group` with `changesUponFlattening` and `flatten`;
- `nest`, `align`, `hang`, `indent`, `fill`, `width`, `column` and
  `nesting`;
- the joins `concatWith` makes, right-nested as `foldr1` makes them;
- the colors and `underline` the reports use, and `plain`, which is
  `unAnnotate`;
- `layout`, which is `layoutPretty` at a ribbon of 1.0;
- the stream rendered as text, and as `renderLazy`'s escape codes, which
  write the whole style in force, from a reset, at each push and each pop.

### The layout, strict

`layoutPretty` lays out both sides of a union lazily, and `fits` reads
the flatter side only up to its first line break. A strict port that laid
out both sides would lay out a `fillSep`'s chain of softlines once for
each union before it, exponentially many times. `Geng.Front.Doc` keeps the
library's `best` but tests the fit on the pipeline itself: `fits` walks
what `best` would emit, without emitting it.

A union met inside that walk fits if either of its sides does. This is
the lazy layout's answer, not an approximation:

- The inner union's choice is made by `fits` with the room left at its
  column, `remainingWidth nl cc`.
- The outer test, having read the characters between the two unions, has
  exactly that much left. `nl` changes only at a line break, and a line
  break ends both tests.
- So if the inner flatter side fits, the outer test reads the same stream
  to the same line break and fits too. If it does not, the outer test
  reads the other side.

One `fits` over `x` or `y` is therefore `fits x || fits y`.

Two more departures:

- **A line break's indentation.** The library drops it when what follows
  is a line break or the end, by looking ahead in its lazy stream. Here it
  is set to 0 by the next token written: the next line break, or the end.
- **`toLine`'s width.** It is `maxBound / 2`, past a 32-bit `Int`. Here it
  is `unboundedWidth`, 2^30 - 1, which no line reaches. `remainingWidth`
  is written as `width - column + min 0 indent`, which is the library's
  `min` at a ribbon of 1.0 and does not pass a 32-bit `Int`.

`Reporting/Doc.hs`'s own helpers (`reflow`, `stack`, `commaSep`, the notes,
hints and links, `cycle`, `encode`) are the reports' and come with them
(§SH53's order, item 3). `reflow` splits with Haskell's `words`.

### Held on random documents

`bench/doc/run.py` makes random documents of the combinators
`Reporting/Doc.hs` uses, with `group`, `nest` and the line breaks, at
widths from 1 to 80. The pieces include words longer than the page, box
drawing and other characters outside ASCII, and strings with newlines,
leading and trailing spaces, or nothing. It writes them as a Haskell
program, built with the units the compiler's build plan names, and as a
Geng program, and compares four renderings of each document: `toString`'s,
`toAnsi`'s, the text `encode` reads (laid out with the styles), and
`toLine`'s.

| run | documents | the same in all four |
|---|---:|---:|
| node, seeds 1, 2 and 3 | 3 × 5,000 | 15,000 |
| native, seed 4 | 5,000 | 5,000 |

Of seed 1's first 300 documents:

- 136 break across lines;
- 90 have a line ending in spaces;
- 63 lay out differently on one line;
- 9 have JSON text that is not the plain text, where a style keeps a line
  break's indentation.

The comparison can fail. With `fits` over a union made the flatter side's
alone, 41 of those 300 differ.

None of the documents fails to lay out (`SFail`), on either side. A
failed layout makes the binary stop with an error; `Geng.Front.Doc` ends
the tokens with `TFail`. How fast the
layout is was not measured on its own. A run of 5,000 documents takes 49 s
on node, both builds included.

## SH58 · Step 5.3 begun: the reports' frame, and the imports' reports (2026-12-24, on nene)

The third item of §SH53's order: the reports in Geng, held to the
binary's text in `bench/build`, plain, colored and as JSON (Dnene215).
This section is its first part: the frame every report is printed in,
the pieces every report is written with, and the first family, the
imports'.

### The modules

In `internal/front`:

- **`Geng.Front.Report`**: `Reporting/Report.hs`'s report and
  `Reporting/Error.hs`'s frame.
  - In the text, the modules are sorted by name. Each report is under a
    bar with its title and the module's path from the root, and a red
    separator stands between two modules.
  - The JSON is `Help.reportToJson`'s, as `encodeUgly` writes it. It has
    the modules in the build's order, each with its absolute path, and each
    message as the one string the JSON writer makes of it. Its strings
    escape only a carriage return, a newline, a quote and a backslash.
  - The text is written plain, or colored as `toAnsi` writes it. The binary
    colors when it writes to a terminal, or when `FORCE_COLOR` is set and
    not `0`, unless `NO_COLOR` is set and not empty.
- **`Geng.Front.Report.Doc`**: `Reporting/Doc.hs`'s own helpers.
  - These are the paragraphs, notes, hints, links and cycles, and the three
    ways a report is made text.
  - `reflow` splits as Haskell's `words` does, on GHC's `isSpace`: a tab to a
    carriage return, the space, and category `Zs`. Geng's own `words` splits
    on Unicode's White_Space, which also has U+0085, U+2028 and U+2029.
- **`Geng.Front.Report.Code`**: `Render/Code.hs`, the snippet, its line
  numbers and carets, and what the source has at a position.
  - Above ASCII, which characters are upper case, lower case or part of a
    name comes from the parser's table, where the binary asks GHC's
    `Data.Char`. `Parser.Variable.letterClass` is exposed for it.
  - The binary numbers lines with a 16-bit counter, which a file of more
    than 65,535 lines would wrap. Here they do not wrap.
- **`Geng.Front.Report.Suggest`**: `Reporting/Suggest.hs`.
  - The distance is `edit-distance` 0.2.2.1's
    `restrictedDamerauLevenshteinDistance` at its default costs, the
    optimal string alignment distance. `std/compiler`'s
    `String.EditDistance` is plain Levenshtein and takes no swaps, so it is
    not this.
  - GHC's `toLower` is Unicode's simple lowercase mapping. Here it is
    `String.toLower` on each character, and `i` for U+0130, the one
    character whose full lowercase is longer.
- **`Geng.Front.Report.Import`**: `Error/Import.hs`, the four
  reports of an import that names no module, or more than one.

`Geng.Front.Build`'s `BadImports` now carries what `Build.toImportErrors`
gives the reports:

- each import's region;
- the modules the build knows of that the importing module does not
  import, which the suggestions are drawn from. These are the record's
  modules, every module the crawl reached, and the dependencies' exposed
  ones.

A cached module whose import goes missing is parsed again for its regions,
as the binary does.

### Held on random strings

`bench/doc/run.py` holds the strings the suggestions and paragraphs are
made with, beside the documents (§SH57), at 2,000 of each by default.

| what | against | the same |
|---|---|---|
| the distance, on pairs of names, most near misses | `edit-distance`'s | 2,000 of 2,000 on seeds 2 and 4 each |
| `words`, on strings with every kind of space | Haskell's | 2,000 of 2,000 on seeds 2 and 4 each |
| `toLower`, on every codepoint | GHC's | 1,433 of 1,433 GHC lowers; the front lowers 55 more |

The 55 are all codepoints GHC's Unicode has not assigned, and the bench
checks that they are. They are letters added after GHC's version, which
`core`'s Unicode 17.0 has. They are left as the difference between the two
versions, not copied.

The comparisons can fail:

- Before U+0130 was mapped to `i`, it was the one codepoint only GHC
  lowered.
- With the swap taken out of the distance, 35 of 300 distances differ.

### Held in `bench/build`

Each reject case is built by the binary three times, from an empty cache:
plain, with `FORCE_COLOR=1`, and with `--report=json`. Its standard error
is kept each time. The driver builds the captured command, renders the
refused modules' errors, and is held to all three byte for byte. A
module whose errors are of a kind not ported yet is counted by kind.

Of the 694 reject cases the binary is given a build of:

| outcome | cases |
|---|---:|
| the binary's in all three | 6 |
| a syntax error, not ported yet | 395 |
| an error of a module's compile, not ported yet | 277 |
| refused after every module compiled | 16 |

- **The six** are the import cases. Among them is
  `type-variant-c-post-stall`, whose MODULE NOT FOUND list of suggestions
  §SH56 found the harness leaking stale modules into.
- **The sixteen** were refused by checks the front's build does not make
  yet: an extern, a host export, a refinement not proved, a `meant`.

Two corrections to the bench came with this:

- **A home for each case with packages.** A reject case with packages
  has its own contents under a name and version that other cases share
  (`corpus-classes` 1.0.0), so each such case builds in a `GENG_HOME` of
  its own. With one home, the binary's cache held only the last case's
  build.
- **No fingerprint for an unbuilt dependency.** A dependency the binary
  refused to build, a case whose error is inside its own package, leaves
  no artifact to hold the fingerprint to, and is not compared.

The rest of the run holds as before. 6,303 of 6,303 fingerprints are the
binary's. All 800 of the project modules built have the binary's Core and interface, and 1,057 of 1,057
later builds recompiled what the binary did. More dependency modules are
compared, 2,473 of 2,473 the binary's Core and 8,110 of 8,110
interfaces, since the reject cases' dependencies are among them. The run was made
without puritty and `compiler/`, which §SH52's 948 modules count.

### Next

- The syntax errors' reports: `Error/Syntax.hs`, 6,740 lines, over the
  parser's error constructors that §SH54 made the binary's.
- Then canonicalize's, carried as constructors instead of shown
  (`Compile.Names` is the `show` text today), and the type errors, the
  patterns', the instances', the literals', `main`'s and the
  capabilities'.
- Then the builder's own errors (Dnene217).

## SH59 · Step 5.3: the syntax errors' reports, generated from the Haskell (2026-12-24, on nene)

The second family of §SH58's order: `Reporting/Error/Syntax.hs`'s reports,
6,177 of its 6,740 lines, one for every constructor of the parser's errors.

### Generated, not ported by hand

`Geng.Front.Report.Syntax` is written by `scripts/front-syntax-reports.py`
from the Haskell, as `Geng.Front.Parser.Error` is by
`scripts/front-syntax-errors.py` (§SH54), and is not edited by hand.

- **Why a generator.** The reports are almost all text: 437 paragraphs,
  152 lists of words, 206 snippets. Porting them by hand would be 10,000
  lines of Geng in which a typo in a message could be checked only where
  a case reaches it. They are written in a small part of Haskell, and the
  generator reads that part:
  - functions of one equation, `case` with guards, `let` with local
    functions, `if`, application and `$`;
  - the operators of strings, documents, comparisons and arithmetic, and
    lists, tuples and literals;
  - `Reporting.Doc`, `Reporting.Render.Code` and a few of the Prelude's
    functions (`map`, `elem`, `show`, `maybe`, `length`, `replicate`,
    `showHex`).

  Anything outside that part stops the generator with its line. So every
  message is the Haskell's own text, with its escapes and string gaps
  read as GHC reads them.
- **Types where Geng's differ.** A string literal is a `Doc` where a `Doc`
  is wanted, as `OverloadedStrings` makes it, and is `D.text` there. The
  generator gives each expression its type for that:
  - from the functions' signatures, the library's and the errors'
    constructors;
  - and from what a local function's body makes of its parameters.

  A tuple is the record the Geng function takes. A snippet's pair is
  `{ before, after }`, and a position `{ row, col }`.
- **What the Haskell does that Geng would not.**
  - **Rows and columns are `Word16`,** and their arithmetic wraps. A
    definition indented less than its annotation is told it "needs 65533
    more spaces", and so it is here: the four sums and differences of
    rows and columns are `modBy 65536`.
  - **A guard that fails falls through** to the alternatives after it.
    Geng's `when` has no guards, so the generator writes the rest of the
    alternatives again under its `else`.
  - **Shadowing.** A name bound again is renamed.
  - **An `if`, a `when` or a `let` as an operand** is in parentheses.
- **The result:** 60 functions and 4 types of the module's own, 10,057
  lines before formatting. `bench/build` found the last two points, as
  the next part says.

### Held on the corpus

`bench/build` renders the syntax errors' reports now, plain, colored and
as JSON, against the binary's.

The first run held 386 of the 395 syntax cases. The 9 that differed were
two mistakes of the generator's:

- The 8 MISSING EXPRESSION cases had lost the end of a sentence. A
  parenthesized `if` in a chain of `++` had been written without its
  parentheses, and the rest of the chain went into its `else`.
- `syntax-def-alignment` said −3 where the binary says 65533: the
  `Word16` arithmetic.

After the fixes, the syntax cases match the binary's in all three modes,
395 of 395, and so do the 6 import cases: 401 of 401. The rest of the
run held as in §SH58: 6,303 of 6,303 fingerprints, 800 of 800 modules
with the binary's Core and interface, and 1,057 of 1,057 later builds
recompiling what the binary did. Of the reject cases, 277 wait for the
compile errors' reports, and 16 were refused after their modules
compiled.

### Held on every constructor

The corpus reaches 89% of the module's alternatives (§SH56). `bench/syntax`
reaches the rest. It makes errors itself:

- **every constructor:** each of the 327 constructors of the 36 types, a
  value for each of 60 things an error's position can start with (a
  keyword, an operator, a closing bracket, a name, a character a report
  names);
- **every context:** each value is a random path of constructors down
  from `Error`;
- **realistic positions:** positions inside the source, a nested error's
  never before the one around it.

It writes the same values as Haskell, linked against the compiler's own
library, and as Geng, and compares every report's title, region, plain
text and colored text.

| run | errors | the same | alternatives the values reach |
|---|---:|---:|---:|
| seed 1, the default | 19,620 | 19,620 | 96% (475/490) |
| seed 2 | 19,620 | 19,620 | |
| seed 3, natively, 10 values each | 3,270 | 3,270 | 91% (446/490) |

Natively the default size did not build. clang at `-O2` spent 37
minutes of CPU on the values module alone: its Core is 8.2 MB, one array
of 19,620 nested literals. That run was stopped, and the native run made
with 10 values per constructor. With fewer values than starting tokens,
the tokens are spread over the list, each constructor's from a different
place in it. A first native run took the first ten tokens instead, all
of them keywords, so it never put an operator, a bracket, a name or a
symbol at an error's position. Its 3,270 of 3,270 held only the keyword
branches of the reports that read the source, and it is not counted
here.

**The alternatives not reached.**

- `Code.Keyword "port"` cannot be reached: `port` is no longer a reserved
  word, so `whatIsNext` never answers it.
- The others need a deep path:
  - a reserved word in a `when` branch's or a `let`'s pattern;
  - an arrow inside a `when`;
  - an operator error inside an array.

**The bench can fail.**

- **With values the parser would not make,** it did. The first version
  put rows past the source and a region's start after its end. The
  Haskell crashed on 62 of 654 values (`Prelude.last: empty list`), and
  the two differed on 88 in the snippet.
- **With realistic values but too few,** it missed two planted mistakes:
  a message's wording and the `Word16` wrap. With 20 values per
  constructor it caught the wrap, in 8 reports. With the 60 starting
  tokens it reaches the dollar-sign report too, and then catches the
  wording, in 2 reports.

### Next

- The compile errors' reports: canonicalize's, carried as constructors
  instead of the `show` text `Compile.Names` is today, then the type
  errors, the patterns', the instances', the literals', `main`'s and the
  capabilities'. `Error/Canonicalize`, `Error/Type` and `Type/Error` are
  written in more of Haskell than `Error/Syntax` is, so the first thing is
  to measure how much of the generator they need.
- Then the builder's own errors (Dnene217).

## SH60 · Step 5.3: the reports' generator infers types (2026-12-24, on nene)

The third family of the order is canonicalize's reports,
`Reporting/Error/Canonicalize.hs`'s 2,331 lines. Then come the type
errors and the rest. §SH59's generator read only as much Haskell as
`Error/Syntax.hs` is written in. Its reader, run over the other report
modules one top-level declaration at a time, stopped on:

| module | declarations read | not read (lines) |
|---|---:|---:|
| `Error/Canonicalize` | 36 | 11 (2,086) |
| `Error/Type` | 102 | 22 (846) |
| `Type/Error` | 52 | 11 (231) |
| `Render/Type` | 19 | 6 (68) |
| `Error/Instance` | 8 | 4 (185) |
| `Error/Pattern`, `Error/Literal`, `Error/Main` | 17 | 4 (122) |

What it stopped on is ordinary Haskell that `Error/Syntax.hs` happens
not to use:

- list and cons patterns, lambdas, operator sections, composition, list
  comprehensions, `where`, and functions of several equations;
- `Map`, `Set` and `List`'s functions, and the Prelude's polymorphic
  ones: `map`, `foldr`, `take`, `length`.

The syntax generator typed an expression from the type its place
wanted, and had no type variables, so it could not follow a `map` or a
`foldr`.

### The generator

`scripts/front-reports.py FAMILY OUTPUT` replaces
`scripts/front-syntax-reports.py`. It writes a family's reports in three
passes:

1. **It parses** the module, with the layout rule. It now reads the
   constructs above, and as-patterns and annotations.
2. **It infers every expression's type by unification,** as GHC does.
   - A string literal is a type variable that must end a list of `Char`
     or a `Doc`. A number literal is one that must end an `Int`, a
     `Word16` or an `Integer`.
   - `String` is a list of `Char`, as in Haskell.
   - A tuple the library has as a Geng record, a position, unifies with
     that record.
3. **It writes the Geng** from the typed tree, so every choice is made
   from a resolved type:
   - `D.text` or a plain string;
   - `String.map` or `Array.map`, and the same for `length`, `null` and
     `take`;
   - `++` or `D.append` for `<>`;
   - a tuple's record names, carried through any `if`, `when` or `let`
     the tuple is the result of.

A library function is one line of `LIBRARY`: its Haskell type, and the
Geng it is written as, a name or a function of its typed arguments. A
family names its Haskell module, its roots, and the front's module of
its errors' constructors, whose field names the generator reads from
the Geng type declarations. Only the functions the roots reach are
written.

**Measured on the syntax family:** the new generator writes
`Geng.Front.Report.Syntax` identically, but for the line of its
documentation that names the script. `bench/syntax`, moved to the new
script's readers, holds it as before: 19,620 of 19,620 reports the same
on seed 1.

### Canonicalize's reports

`Geng.Front.Report.Canonicalize` is generated from
`Reporting/Error/Canonicalize.hs` by `scripts/front-reports.py
canonicalize`. It is 2,868 lines after formatting: `toReport` and the 15
functions it reaches, then the hand-written helpers the family names.
What the family needed beyond the syntax one:

- **The errors' tuples are records.** A Haskell tuple in an error's field
  is a record in the front's `Error`, `{ name : String, region :
  Can.Region }`. The generator reads each field's records from the Geng
  declaration, in the order their braces open. It gives the Haskell
  type's tuples their names, and a `Map`'s entries are `{ key, value }`.
  Such a type is `rec:<names>` to the inference. A tuple unified with it,
  or with a tuple that later is one, forwards to it, so `fst` is `.name`
  wherever the value goes. `Array.popFirst`'s `{ first, rest }` is one
  too.
- **Signatures without type variables are one type.** A function's
  signature is shared by its every use. All functions are inferred
  before any is written, so a record a call gives a tuple is the
  definition's too.
- **List patterns inside a tuple.** `case (unused, unbound) of (u : us,
  []) -> …` matches that column on its `popFirst`.
- **Other modules' constructors.** `PossibleNames`, a record type;
  `ModuleName.Canonical`, which is `Can.ModuleName`; and `Extern.Problem`,
  read from `Core/Extern.hs` and named as `Canonicalize/Extern.geng` names
  them.
- **Hand-written helpers.**
  - `coreType`, `Core.Pretty.typeToBuilder` of `asWritten`. `asWritten`
    rebuilds every record with the `TRecord` pattern, which names no
    alias, so no ` as …` is written.
  - `OneOrMore.destruct`, and `Map.lookup` on a map's entries.

`Reporting/Render/Type.hs` and its localizer are ported by hand as
`Geng.Front.Report.Type` (310 lines). This family uses only `srcToDoc`
and `canToDoc` with the empty localizer, but the type errors use all of
it.

**The front's `Error` carries values.** The fields §SH40 held as their
`Show` text are the Haskell's types now:

- the contexts, places and rules, as seven enumerations in
  `Canonicalize.Error`;
- the extern's `Extern.Problem`;
- the recursive alias's `Src.Type`.

The `Show` of each is written where the error's is, so the
`.can-errors.txt` text is the same (`showSrcType` moved there from
`Canonicalize.Local`). `Compile.Names` carries the errors, left to right
as the binary's `OneOrMore.destruct` lists them, and `bench/build`
renders them.

**Two defects found, both fixed:**

- **The binary garbled a non-ASCII name in an extern's type.**
  `coreType` decoded the printed type's UTF-8 bytes as Latin-1
  (`LChar8.unpack`), and names may be non-ASCII
  (`Parse/Variable.hs`). It decodes them as UTF-8 now
  (`Data.ByteString.Lazy.UTF8`).
- **`Geng.Front.Report.Code` subtracted columns in `Int`.** The
  Haskell's are `Word16` and wrap. With a pair of regions on one line,
  the second before the first, the binary writes 65,530 spaces, and the
  port wrote none. Its differences wrap as the Haskell's do now.

**`bench/canonicalize`** does for canonicalize's 107 constructors what
`bench/syntax` does for the parser's. A field's value is made from its
Haskell type, read by the generator's reader.

Its first runs differed only in the snippets: the bench made regions no
parser gives, an end before its start and two regions of an error
overlapping. So regions are made inside the source, ending at or after
their start, and apart. A `TypeVarsMessedUpInAlias` with no variable
either unused or unbound, where the Haskell's `init` fails, is not
made. The pair's order is left random, which the `Word16` fix holds.

**Measured, seed 1, 60 values for each constructor:** 6,420 of 6,420
reports the same in title, region, plain and colored text. The values
reach 98% of the Haskell's alternatives (246 of 250) and 95% of its
expressions. Most of the expressions not reached are the reports'
suggestion lists: nothing reads them (`Reporting/Error.hs` drops them
from the JSON) and the front's `Report` does not have them.

**`bench/build --keep`:** of the reports of 694 refused builds, 527 are
the binary's in all three modes, plain, colored and JSON. That is up
from 401, so the 126 builds canonicalize refuses are added and none
differs. 151 are left as not ported (the type errors and the later
checks), and 16 are refused after their modules compiled. `bench/front`
is the binary's on node and natively, 1,351 of 1,351 modules and every
later phase, puritty's `Main` among them. `bench/syntax` is 19,620 of
19,620 again.

## SH61 · Step 5.3: the type errors' reports (2026-12-24, on nene)

The fourth family of the order is the solver's errors,
`Reporting/Error/Type.hs`, 2,113 lines, and the diff of two types it
shows, `Type/Error.hs`, 459 lines. Four modules of the front make them:

| module | lines | what it is |
|---|---:|---|
| `Report.Solve` | 2,840 | `toReport` and the 46 functions it reaches, generated by `scripts/front-reports.py type` |
| `Report.TypeDiff` | 764 | `Type/Error.hs` ported by hand: `toDoc`, `toComparison` and its problems |
| `Report.TypeError` | 249 | the errors with the reports' regions, from the solver's, and the nominal aliases |
| `Report.Type` | 343 | §SH60's, with `fromModule`, the localizer of a module's imports |

**The diff is ported by hand.** It is written in `Diff`'s applicative
(`<$>`, `<*>` and `sequenceA`), which the generator does not read. In
the port `Diff` is a record of the two documents and a status, with
`map2` and `sequence`. A `Bag` of problems is an array, in the order
`toList` gives them. The types are the solver's `ErrorType`. A
`Super` is the solver's `Classes`, a set of bits, whose `classList`
gives the classes in `Type.Class`'s order, as the Haskell's list is.

**The solver's errors are converted, not remade.** The solver
(`Geng.Solve.Type`) has its own regions, four numbers, and a record
update's fields as an array. `Report.TypeError` mirrors the four types
of the error that hold a region, `Error`, `Expected`, `Context` and
`PExpected`, with the reports' regions, and the fields as a `Dict`, as
the Haskell's `Map` is. `fromSolve` converts the solver's error to it.
The types without a region, the categories, the other contexts and the
error types, are the solver's own. `Compile.Types` carries the
localizer and the nominal aliases with the errors, as the binary's
`BadTypes` does. `nominals` is `Compile.nominals`: the module's own
nominal aliases and its imports', by the name each import has, and the
module's top-level names.

**What the generator needed beyond §SH60's:**

- **Several Geng modules of the errors.** A family names a list of
  modules and their qualifiers. Each Haskell type's constructors are
  looked up in the first module that has them, and renamed where the
  Geng names them otherwise (the solver's `CatArray` for the Haskell's
  `Array`).
- **Parameterized error types.** A constructor of `Expected tipe` has
  the type's parameter.
- **Maps as `Dict`s.** In this family a `Map` is a `Dict`, and
  `Map.member`, `keys`, `elems`, `difference`, `toList`, `lookupMin` and
  `findWithDefault` are `Dict`'s.
- **Newtypes.** `T.Super s` is `s`. The four functions that take a
  `Super` apart as a list of classes (`classNames`, `alsoNeeds`,
  `badFlexFlexSuper`) are written by hand on the bits, as are the
  nominal walks (`nominalMismatch`, `sameShape`), which the family names.
- **Guards that fall through.** After a guarded `_`, the alternatives
  that follow are in its guards' `else`. An outer alternative whose
  constructor a guarded one before it matched with only variables is
  left out, since that one's `else` has it.
- **Record types in a library's signature.** `R'name'type_ Doc Doc` is
  the record `{ name, type_ }` that `RT.vrecord` takes.

Two library entries the earlier families never used on strings were
wrong (`String.left`, `String.dropLeft`) and are `String.takeFirst` and
`String.dropFirst` now. `Report.Doc` gained `ordinal`. The syntax and
canonicalize families still generate their modules byte for byte.

**`bench/types`** holds the reports to the Haskell's on random type
errors. Each error comes with a source, a module header whose imports
are the localizer (parsed by each side, so `fromModule` is held too),
and random nominal aliases. The solver's error has only four
constructors, and its report turns on the category, the context and
the two types. So the types come in pairs, the second most often the
first changed in one place: a field renamed, dropped or added, an
argument more, `Int` for `Float`, a `Maybe` around it, an alias written
out. Three in ten mismatches are an operator's side, with the operator
one the reports know and the sides of the types they test for.

**Measured, 4,000 errors each:**

| seed | the same | of the Haskell's `Error/Type` alternatives | of `Type/Error`'s |
|---|---:|---:|---:|
| 1 | 4,000 of 4,000 | 85% (273 of 319) | 98% (99 of 101) |
| 2 | 4,000 of 4,000 | 85% (273 of 319) | 97% (98 of 101) |
| 3 | 4,000 of 4,000 | 86% (275 of 319) | 97% (98 of 101) |

"The same" is in title, region, plain and colored text, and the Haskell
failed on none. The expressions reached are 88% to 91% of
`Error/Type`'s and 89% to 92% of `Type/Error`'s. For comparison, §SH56's
reject cases reach 75% of `Error/Type`'s alternatives and 88% of
`Type/Error`'s. What the values miss is chance more than shape:

- the hints for a constrained or rigid variable against each kind of
  type;
- some operator sides (`/`, `//`, `-` and `^` with an `Int` and a
  `Float`);
- `(++)` with a `String` on one side and an `Array` on the other;
- the nominal walks' rarer arms.

`typeReplace` and `ptypeReplace`, and the `"no class"` of an empty
`Super`, are not reached by `toReport` at all.

The first seed's run before the operators were steered reached 76%.
A run of 12,000 was given up: GHC compiled its values module for an
hour without finishing.

**`bench/build --keep`:** of the reports of 694 refused builds, 646 are
the binary's in all three modes, plain, colored and JSON. That is up
from 527, so the 119 builds the solver refuses are added and none
differs. 32 are left as not ported (instances, patterns, literals,
`main` and capabilities), and 16 are refused after their modules
compiled.

## SH62 · Step 5.3: the reports of the checks after the solve (2026-12-25, on nene)

The last of the modules' own errors are five short modules, 693 lines of
Haskell together. All five are generated by `scripts/front-reports.py`,
a family each:

| module | lines | from | the errors are |
|---|---:|---|---|
| `Report.Instance` | 274 | `Reporting/Error/Instance.hs` | `Resolve.Error` |
| `Report.Pattern` | 180 | `Reporting/Error/Pattern.hs` | `Nitpick.PatternMatches.Error` |
| `Report.Literal` | 123 | `Reporting/Error/Literal.hs` | `Nitpick.LiteralError` |
| `Report.Main` | 119 | `Reporting/Error/Main.hs` | `Nitpick.Main.Error` |
| `Report.Capability` | 50 | `Reporting/Error/Capability.hs` | `Nitpick.CapabilityError` |

**What the front changed for them:**

- `Compile.Instances` and `Compile.Main` carry the localizer with the
  errors, as the binary's `BadInstances` and `BadMains` do.
- The instances' and `main`'s errors hold the solver's types.
  `Report.Type.solvedToDoc` writes one, through `Interface.typeOf`.
- A literal in `Nitpick.PatternMatches.Pattern` is as it was spelled,
  `Chr`, `Str` or `Int`, as the Haskell's is. It was the key two literals
  are compared by, which a report cannot write. The key is now made where
  they are compared.

**What the generator needed:** the alternatives of a `case` on one line,
apart by `;`; a comprehension of a guard alone, `[x | c]`; one `data`
declaration read from a module by name; and a guard's fall-through to the
next alternative of the same constructor, written in the `else` with the
variables already bound. The last also takes an arm no value reaches out
of `Report.Solve`. Syntax and canonicalize generate byte for byte what
they did.

**`bench/checks`** holds the five to the Haskell's on random errors, 200
of each of the 15 constructors, each with a source and a module header.
**Measured:** 3,000 of 3,000 reports are the same in title, region, plain
and colored text on each of seeds 1, 2 and 3, and the Haskell failed on
none. On every seed the values reach every alternative of the five
modules but the three of `Literal.regionOf`, which no report calls. With
one character of the capability report changed, the 20 capability errors
of a run differ and no other does. A run of 3,000 takes 26 s on node: the
values are in modules of 250, compiled in parallel, where §SH61's one
list of 12,000 did not compile in an hour.

**`bench/build --keep`:** of the reports of 694 refused builds, 678 are
the binary's in all three modes, up from 646, and none differs. The 32
added are 15 of instances, 8 of patterns, 5 of literals and 4 of `main`.
Of the other 16, 3 are refused after their modules compiled, by checkers
that are Geng already, and 13 were not refused at all: the bench built
with `--output=/dev/null`, which stops before they are (§SH63). The front's
`Compile.Error` has no kind left without a report, so the bench's list of
kinds not ported is gone.

**Not compared there:** 27 more reject cases, which the bench does not
build in Geng, since the binary stopped before the project's modules: 17
where a dependency does not build, and 10 where the project or its
dependencies are refused first. `capability-in-a-dependency` is one of the
17, and the only case with a capability error, so that report is held by
`bench/checks` alone until a dependency's errors are reported. Those 27
and the 16 are the builder's own errors, Dnene217's, which are next.

`bench/front` is unmoved by the literals' change: 1,351 of 1,351 modules,
1,200 of 1,200 resolves and 1,176 of 1,176 lowerings the binary's.
`bench/types`, on the regenerated `Report.Solve`, gives 1,500 of 1,500
the same. The fmt gate passes.

## SH63 · Step 5.5: the builder's own errors (2026-12-25, on nene)

Dnene217's: what `make` and `docs` refuse a build for besides an error of
one of its modules, the refusals of a dependency that §SH51 left out, and
the lines a build prints as it goes.

### The survey

**What `Exit` holds for them.** `makeToReport` and `docsToReport` reach 9
types of `Reporting/Exit.hs`. Of their constructors, these have nothing in
the binary that makes them, and are not ported: `MakeNoOutline`,
`MakeCannotOutputForPackage`, `MakeCannotOutputMainForPackage`,
`DocsNoOutline`, `GenerateCannotLoadArtifacts`, `BP_CannotLoadDependencies`,
the six path problems (`Build.fromPaths` has no caller), `BD_UnsignedBuild`
and `Import.AmbiguousLocal`. Four more are not the front's:

- `GenerateExternUnimplemented` and `GenerateExternUnsimulated` are the
  JavaScript backend's, in Geng since the cut (§SH17).
- `GenerateRefinementsUnchecked` and `GenerateOwnershipUnchecked` say that
  the binary was run without the command line's checkers. They mean
  nothing once the host is Geng.

**The 43 reject cases §SH62 left** sort as:

| cases | refused by |
|---:|---|
| 19 | the binary: 17 where a dependency does not build, and `target-axis-drift` and `target-js-only` |
| 8 | the command line, before the binary runs |
| 3 | the refinement checker, in Geng |
| 13 | nothing, as the bench built them: `--output=/dev/null` stops before what is made is checked. With a file, the binary refuses 9 and checks in Geng the other 4 |

So §SH62 was wrong to count those 13 as refused, and is corrected there.

**What no case of the corpus is:** a package built as the project, several
roots, an HTML or JavaScript output, `docs`, and a dependency reached by a
version. `bench/build/refusals.py` is 58 such projects, 9 of them not
refused.

### What is in Geng

| module | lines | what |
|---|---:|---|
| `Report.Exit` | 879 | the reports, generated from `Reporting/Exit.hs` by `scripts/front-reports.py exit`; `refusalDocs`, whose comprehension the generator does not read, is by hand |
| `Make` | 749 | what refuses a build, in the binary's order: the dependencies, the roots, the project's modules and targets, `Debug` in an optimized build, what is made against what the roots are, and the program (`Generate`'s checks before it links) |
| `Target` | 237 | the targets a module's externs serve, and a package's drift from its rule |
| `Report.Modules` | 91 | a module's errors made reports, the project's or a dependency's; it was the bench's |
| `Progress` | 88 | `Compiling (n)` and how a build ended, held or not |
| `Nitpick.Debug` | 37 | whether a module calls `Debug` |

`Report` has the frame of a report that is not a module's (`Exit`), and
`Dependencies` refuses a package for its targets and for `Debug`.

**Dnene218 · A package's record keeps what it is refused by.** A package
read from the cache is asked both questions again: the rule for its
targets is its manifest's, which its fingerprint does not cover, and
`Debug` is allowed when the package is taken from a path and not when it is
a version. The binary asks them of the Core it has loaded. The front reads
a dependency's Core only when something needs it (Dnene207), so
`package.pb` has, for each module, its externs (name, languages, whether it
has a body) and whether it calls `Debug`.

### Found on the way

- **The front compiled a package again on every `make`.** §SH50's
  `exposed` meant both that the roots are what a package exposes and that
  their documentation is wanted. Only `docs` wants it, and only then does
  the record not vouch for a module. They are two fields now. The bench had
  built packages with `docs` alone.
- **A text that is wrong in the binary too:** a package with no externs
  that declares `target = ["js", "beam"]` is told that "Its JavaScript
  externs serve wasm as well as js". It has none. Fixed in both (§SH64).
- **A package may expose one of its dependencies' modules**, and that is a
  defect, stock Gren's as well (0.6.6). `make` and `docs` succeed, the
  module is not in `docs.json`, and an application that imports it from the
  package gets `MODULE NOT FOUND`. The re-export report is given only when
  two dependencies have a module of the name. `Build.addImportProblems`
  passes a module that is a dependency's. Fixed in both (§SH64), and written
  up in `docs/upstream/compiler-exposed-dependency-module-accepted.md`.
- **An executable with no `main` is refused as "an HTML file"**, stock
  Gren's too; fixed in both (§SH64): `docs/upstream/compiler-no-main-executable-says-html.md`.

### Measured

`bench/build` now runs the command line once for each project and gives the
captured command to the binary alone four times: in each of the three
modes, and again over the cache that left. Standard output is held as well
as standard error.

- **Printed:** the 713 reject cases that reach the binary and 54 projects gave
  the binary's text on every one: 752 refused as it refuses them, and 15
  refused by neither. Four projects more, for the texts those did not
  reach, agree as well: with them the 58 are 49 refused and 9 not. The
  binary writes a dependency's failed modules to JSON as its threads
  finish, so two runs of it can differ; the bench puts them in the order of
  their names, which is the plain report's and the front's.
- **Built:** 842 of 842 modules have the binary's Core and interface, 6,506
  of 6,506 dependency modules its Core, 12,146 of 12,146 dependency
  interfaces are the same, and 1,057 of 1,057 later builds recompiled what
  the binary did. Puritty and `compiler/` were not built in this run.
- **Natively:** the 58 projects print the same from the native driver.
- **It can fail:** with one letter of a title changed, a full stop taken
  from a progress line, and `Debug` read back from the cache as false, the
  projects each concerns differ, 5 of the 10 run, and no other.
- Every text of `Report.Exit` is reached but one: what `DetailsBadDeps`
  says when it has no dependency to name, which needs every failure to be
  a dependency's own dependency's.

The eight older families of reports regenerate byte for byte. `bench/front` gives 1,208 of
1,208 modules, 1,064 of 1,064 constraints and solves, 945 of 945 resolves
and 913 of 913 lowerings and interfaces the binary's, without puritty. The
gates `fmt`, `proto` and `wire` pass; the rest were not run, since nothing
they build has changed.

**Not compared:** the line naming the file a build wrote, which goes with
writing it; and `docs`' own error, `NO DOCS`, which goes with the
documentation. The package commands' errors are step 6's.

Next is step 5's last item, its measurements on node and natively.

## SH64 · What §SH63 found wrong is right in both compilers (2026-12-25, on nene)

Gilbert: fix all three, in the Haskell and in Geng together, so that the
bench still holds one to the other.

**Dnene219 · A package exposes only its own modules.** One that names a
module of a dependency is refused with the text two dependencies already
got: `MISSING MODULE`, and that a package cannot "re-export" another's
modules. `make` and `docs` both say it. In the Haskell, why a module
cannot be exposed is a type of its own now, `ExposedProblem`, instead of
an import's problem, of which one could not happen. No package loses
anything by it: a module exposed this way could not be imported from the
package, and none of the 429 `geng.toml` files with `[modules]` on this
machine has one. A *dependency* that does it is still built, as before,
and an import of the module from it still finds nothing.

**An executable with no `main`** is refused as an executable, "the program
has something to run", and an HTML page as an HTML page. The advice under
both is one text.

**A package's JavaScript externs** are said to serve wasm only when it has
an extern with no Geng body. Without one, it serves every target, and no
JavaScript of its is why.

The last is held for the gates by a new case, `reject/target-no-externs`.
The other two cannot be cases: a case is an application, so it exposes
nothing, and a reject case is built with no `--output`, which asks for no
`main`. `bench/build/refusals.py` holds them, as `exposed-of-a-dependency`
and `exe-no-main`, and its new `dependency-target-short` holds the sentence
about JavaScript externs where it is true.

### Measured

- **`bench/build`**, on every refusal and every reject case with packages
  or a manifest of its own, 95 projects: the front prints what the binary
  prints on all of them, 84 refused and 11 refused by neither, with 58 of
  58 modules and 5,246 of 5,246 dependency modules the binary's. The 18
  projects the three texts concern match natively too. The other reject
  cases were not run again.
- **Gates:** `stage0`, `docs`, `cache` and `fmt` pass. `run` had 19
  failures in 11,912 case-runs. 18 were one case written for this and
  taken out, an executable with no `main`, which the harness compiles as
  said above. The other was `accept/c-post` on `geng-c-gc`, which these
  changes do not reach (§SH65).

## SH65 · The stress check took another thread's count for a move (2026-12-25, on nene)

`accept/c-post` failed once on `geng-c-gc`, in §SH64's `run`: "a weak
object left unread had something moved under it". That is Dnene197's check
(§SH31), which only a stress build has: it copies an old object that the
minor left unread, reads it, and crashed if any byte differed.

A post (D897) is such an object, and its `queued` and `done` are changed by
the threads that send to it. The unchanged binary failed 1 of 40 runs, 30
to 40 at a time. With a sleep put between the copy and the comparison, and
what differed printed, it failed 1 of 16, and the word was the post's
`queued`, 90,455 before and 94,333 after. Nothing had moved, and a build
without the check has nothing wrong.

The check now compares only a word that was a pointer into the nursery,
which is all that reading an object changes. With the collector made to
leave unread what it must read, `c-post` still crashes with the check's
message.

**Measured:** 154 of 154 runs of `c-post` pass, 30 at a time. The corpus on
`geng-c-gc` has no failure in 493 cases, and the gates `native`,
`simulation` and `stage0` pass. `embed` and `suites`, which have stress
builds too, were run after: `embed` passes, and `suites` met §SH66.

## SH66 · The binary crashed in GHC's `makeStableName` (2026-12-25, on nene)

`suites` failed once, on `core`: its build stopped at module 18 of 25 and
said nothing. The binary had died of `SIGSEGV`. Built again, 48 times
beside each other, it did not.

**The cause is a race in GHC's runtime (9.10.3).** The core dump has the
fault in `stg_makeStableName`, at the read of the table of names. The
primitive finds the object's entry under the table's lock, lets the lock
go, and then reads the entry. A thread that finds the table full in
between doubles it, which moves it. Here the thread had entry 16,369 at the
table's old address, and the table was elsewhere, of 32,768 entries.

`Core.Lower.Type.sharedLowering` (D743, 2026-10-16) makes a stable name for
each type it lowers, and modules are compiled at once. **0.1.0 has it too.**

A program with nothing of Geng's, 16 threads that make stable names, shows
it: 50 of 4,000 runs die, and with a lock around the call none of 4,000 do.
It is GHC's #28003, by `hevm`'s issue 1189, the same crash, which names it
(GHC's own page was not readable), and is not fixed: `master` of 2026-12-24
has the same code, and the 9.12, 9.14 and 10.0 branches still move the
table. So no report of ours is written. The fix for `0.1_fixes` is to be
made on gmktec7.

**Dnene220 · A stable name is made by one thread at a time.**
`Data.StableName` is `System.Mem.StableName` with one process-wide lock
around `makeStableName`, and the compiler's two users of it import that.
The front in Geng has nothing of the kind.

**Measured**, with the lock: 21 of the 22 gates run pass (`fmt-fuzz`
was not run). In the other, `scaling`, 8 points of 5 source probes timed out,
with other gates running beside it; run again with nothing beside them, the
5 probes pass. What the lock costs a build is measured with step 5's times.

## SH67 · Step 5 measured: refused builds, the reports' size and the lock (2026-12-25, on nene)

`bench/build/times.py --native`, as in §SH52, now also times a **refused**
build: the warm build with a type error added at the end of `Main`. Its
wall time has the report in it, which the driver writes plain, colored and
as JSON. The plain one is the binary's, on both projects, on node and
natively. `compiler/` is the median of three runs; puritty is one run.

| project | build | binary | node | | | native | | |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| | | wall | wall | deps | project | wall | deps | project |
| `compiler/` | cold | 6.25 s | 24.86 s | 19.29 s | 5.39 s | 6.63 s | 5.26 s | 1.32 s |
| `compiler/` | warm | 0.76 s | 2.74 s | 1.33 s | 1.25 s | 0.29 s | 0.20 s | 0.05 s |
| `compiler/` | refused | 0.79 s | 2.75 s | 1.28 s | 1.34 s | 0.35 s | 0.20 s | 0.11 s |
| puritty | cold | 27.88 s | 271.38 s | 10.68 s | 260.55 s | 39.68 s | 3.64 s | 35.73 s |
| puritty | warm | 0.58 s | 3.13 s | 0.99 s | 2.01 s | 0.26 s | 0.15 s | 0.08 s |
| puritty | refused | 1.81 s | 6.08 s | 0.86 s | 5.05 s | 1.64 s | 0.15 s | 1.43 s |

- **A refused build is natively faster than the binary's**, 0.35 s against
  0.79 s and 1.64 s against 1.81 s. What the module costs before its error
  is found is most of puritty's; the start, the command's decoding and the
  report together are at most 0.06 s natively.
- **Cold and warm are §SH52's or better.** `compiler/` cold went from 7.65
  to 6.63 s natively and 29.58 to 24.86 s on node; which of the changes
  since did it was not looked into. puritty's native cold build is 39.7 s
  against §SH52's 38.5 s, and an hour earlier it was 39.3 s, one run each;
  that was not looked into either.
- **The reports' size.** The driver without its use of the reports is
  5,923,320 bytes natively and 3,905,968 on node; with them, 8,336,720 and
  5,351,592. So they are 2.4 MB of the native program, 29%, and 1.4 MB of
  the JavaScript, 27%. None of it runs in a build that succeeds.

**Dnene220's lock costs nothing that shows.** The same source was built with
the lock and without, and the two binaries took turns at cold builds, the
first round of each thrown away:

| project | binary | wall, median | range | user | runs |
|---|---|---:|---:|---:|---:|
| `compiler/` | without | 6.24 s | 6.03–6.49 s | 18.1 s | 9 |
| `compiler/` | with | 6.31 s | 6.12–6.46 s | 18.1 s | 9 |
| puritty | without | 28.01 s | 27.80–28.03 s | 59.7 s | 5 |
| puritty | with | 27.91 s | 27.25–28.28 s | 61.0 s | 5 |

The medians differ by less than the runs of one binary do. `hevm` left an
`MVar` for a spinlock, as its own use was much heavier; here the `MVar`
stays.

Step 5 is done: every error of a module and of the builder has its report
in Geng. Step 6 is the package commands.

## SH68 · P4 step 6 surveyed: `docs.json` and the package commands (2026-12-25, on nene)

Step 6 of §SH36's order. What the binary does for `geng generate docs`,
`geng doc`, `geng package preview`, `diff`, `bump` and `validate`, what holds
it, and what is wrong in it already.

### What there is

| Haskell | lines | what it does |
|---|---:|---|
| `Gren/Docs` | 1,183 | a module's documentation from its canonical form, refused or lenient (`geng doc`'s); its `@docs` lines parsed; its targets; the ownership facts; `docs.json` written and read |
| `Reporting/Error/Docs` | 258 | the refusals: 5 kinds, 15 messages |
| `Deps/Diff` | 472 | two versions' documentation compared, and the magnitude |
| `Deps/Refinements` | 149 | the values the refinement checker is asked about, and the two runs |
| `Deps/Package` | 27 | which versions a bump may start from |
| `terminal/Docs`, `Package/{Diff,Bump,Validate}` | 850 | the commands, and what `diff` prints |
| `Reporting/Exit`, their part | | 40 constructors, 20 of which nothing makes |

The rest they use is in Geng: the build of a package from its exposed
modules, `docs` in `Geng.Front.Build`'s project, the printed types
(`Report.Type`), the document, `Target.reached`, and `Exit`'s `Docs`. The
command line already resolves both versions, asks git and runs both
checkers; the binary is given two whole projects.

### What the gates reach

A copy of the binary with `-fhpc` on these modules, run by `docs`,
`resolve`, and the semver cases of `own` and `refine`:

| module | alternatives | expressions |
|---|---:|---:|
| `Gren/Docs` | 73% (121/164) | 82% |
| `Reporting/Error/Docs` | **22% (4/18)** | 21% |
| `Deps/Diff` | 68% (54/79) | 87% |
| `Deps/Refinements` | 76% (13/17) | 92% |
| `terminal/Docs` | 70% (24/34) | 83% |
| `Package/Diff` | 77% (31/40) | 82% |
| `Package/Bump` | 62% (10/16) | 64% |
| `Package/Validate` | 57% (11/19) | 78% |

Never run: every fault in an `@docs` line, `module M exposing (..)` in a
package, an exposed value with no annotation, `exposing (..)` read by `geng
doc`, a constructor's contract on an alias's field, an operator compared, a
record's fields compared where they differ, a type removed or opened, a
module added or removed, and a version not the next one.

### Four faults found

Each was tried on the binary. The code is 0.1.0's, unchanged since.

1. **A type that loses an instance is a PATCH.** `@derive(Eq, Ord)` taken
   off a type gives "No API changes detected", `bump` writes 1.0.1, and
   `validate` says "Everything looks good!". Every user who has the type as
   a `Dict` key no longer builds. `diffModule` leaves the documentation's
   classes and instances out. `packaging.md` K4 says the commands *must*
   compare them, and `geng-doc.md` §DC4 says `diff` does, which is not so.
   A class changed or removed is not seen either, by the same reading of
   the code; that was not tried.
2. **A type parameter added to a type is a PATCH** when no exposed value
   names the type: `type Thing a` to `type Thing a b`. A custom type's
   parameters are compared only through its constructors' arguments.
3. **A type with no parameters is printed by `diff` with a space too many:**
   `type Thing ` when it is opaque, `type Thing  = …` when it is not.
4. **A control character in a doc comment makes `docs.json` invalid JSON.**
   The comment is copied with only `"`, `\` and newlines escaped, so a
   U+0001 is written as it is, and Python's `json` refuses the file.

Stock Gren 0.6.6 has 2 and 3, and nothing in its tracker does: they are
written up in `docs/upstream/compiler-package-diff-type-parameter-not-seen.md`,
not filed. It has 4's code too, but does not show it: its `docs.json` had the
text `\u0001` in place of the character, by the bug
`compiler-json-escapes-in-sources.md` reports. Fault 1 is Geng's own.

### What the port is

Pure functions, held to the binary's on two kinds of input:

1. **The faults, in the binary** (question 1), so that the port is held to
   the right answers.
2. **Cases for what is never run**, recorded from the binary, as §SH56's
   were for the reports: about 15 fixtures in `corpus/docs/reject/` and
   `accept/`, and semver cases for each kind of change.
3. **`Geng.Front.Docs`:** the documentation, strict and lenient, `docs.json`
   both ways, the targets and facts. Held byte for byte on every standard
   package and fixture by `bench/build`, on node and natively.
   `Error/Docs`' reports by `scripts/front-reports.py`.
4. **`Geng.Front.Semver`:** `Deps/Diff`, `Deps/Package` and `diff`'s text.
   Both take only two `docs.json`s and the verdicts, so besides the cases
   they can be held on random pairs: a standard package's `docs.json` and
   the same with some entries changed, given to both compilers.
5. **The commands**, whose checkers' answers are arguments and no longer a
   second run: the two runs go with the cut (Dnene203).

### Questions for Gilbert

1. **The faults: fix them in the binary first?** Leaning: yes. An
   instance lost, or one that asks more, is MAJOR; one gained is MINOR; a
   class removed or changed is MAJOR, one added MINOR; a type's number of
   parameters changed is MAJOR. `diff` lists the instances and classes that
   changed. Fault 1 lets a breaking release out as a patch, so it is for
   `0.1_fixes` as well.
2. **A dependency's documentation in the cache:** the binary makes every
   dependency's as it compiles it, and keeps it beside its artifacts for
   `geng doc` (Dnene182). Leaning: the same, a `docs.json` of its own in the
   package's directory, so that a build which needs none does not read it,
   and in `package.pb` the modules each module names, so that the targets
   need no Core.
3. **The 20 error constructors nothing makes** (`DiffUnpublished`,
   `ValidateNoReadme` and others, whose checks the command line makes
   itself): leave them out? Leaning: yes, as the builder's were (§SH63).
4. **The order above**, the cases before the port?

## SH69 · Step 6's four questions decided, and the faults fixed (2026-12-25, on nene)

Gilbert took the four leanings of §SH68:

- **Dnene221 · Two versions' classes and instances are compared, and the
  number of a type's parameters.** An instance lost is MAJOR, and so is one
  that asks more of its type's variables; one gained, or that asks less, is
  MINOR. A class removed or changed in any way is MAJOR, one added MINOR. A
  type with another number of parameters is MAJOR.
- **Dnene222 · A dependency's documentation is made as it is compiled and
  kept in its cache directory**, in a `docs.json` of its own that only
  `geng doc` reads, with the modules each module names in `package.pb`.
- **Dnene223 · The commands' 20 errors that nothing makes are not ported.**
- **Dnene224 · The cases come before the port.**

### The faults, in the binary

- **Instances.** They are matched by their class and their type's
  constructor, over the whole package: one that moves from its class's module
  to its type's is not lost. How an instance came to be, and its words, are
  not compared. Those of a type or class that is itself new or gone are not
  listed, since the type or class is.
- **Classes** by their methods' names, types and constraints, the variables'
  names aside.
- **A fifth fault, found while fixing these:** a method's own constraint was
  not in `docs.json` at all. `biggest : Ord b => (a -> b) -> …` was
  documented without the `Ord b`. A method now has a `context` as a value
  does, when it has constraints beyond its class's, and `geng doc` and the
  site show it. No class of the standard library has such a method.
- **Printing:** `type Thing` has no space after it.
- **A control character** in a comment is written `\u0001`.

### The cases

Six semver cases, each what the binary now says: `instance-lost`,
`instance-gained`, `type-parameter`, `type-opened`, `every-change` (each kind
of change to a type, an alias and a value, and a module added and removed)
and `classes`. Eighteen fixtures of `geng generate docs`: sixteen refused,
for every fault in a `@docs` line and every missing word or type, and two
accepted whose whole `docs.json` is recorded, `everything` with every field
the format has but an operator, which only `core` can declare, and
`control-character`.

What stays unreached, and why:

- `IMPLICIT EXPOSING`, and `geng doc`'s reading of `module M exposing (..)`:
  canonicalize refuses that header first (`EXPOSING EVERYTHING`).
- "I was expecting to see a comma next" and "I am not really sure what I am
  getting stuck on": the parser of a `@docs` line stops at what is not a
  comma, and goes on to the next `@docs`.
- Two operators compared: only `core` declares them.

One oddity is kept, and pinned as `docs-inside-a-word`: `me@docs.example` in
a module's comment is read as a `@docs` line, as stock Gren reads it.

**Measured:** the gates `docs` (81 passed), `resolve`, `oracle` and `stage0`
pass, and `refine`'s 17 semver cases and `own`'s 4 after the space was taken
out of three recorded outputs, the only recorded text that moved. The other
gates were not run.

## SH70 · The documentation and the version comparison, ported (2026-12-25, on nene)

Step 6's third and fourth pieces (§SH68). `docs.json`, both ways, and what
two versions' documentations differ in are made in Geng, on node and
natively, and are the binary's byte for byte on everything below. The
commands themselves are the fifth piece, and next.

### What is in Geng

| module | what |
|---|---|
| `Geng.Front.Docs` | a checked module's documentation, strict and lenient; `docs.json` written and read; the targets and the ownership facts put in it |
| `Geng.Front.Report.Docs` | the reports of a module whose documentation is refused, generated from `Error/Docs.hs` by `scripts/front-reports.py docs` |
| `Geng.Front.Json` | the writer of compact JSON, which the refusals' `--report=json` uses too |
| `Geng.Front.Semver` | `Deps/Diff.hs` and the text `geng package diff` prints; the values the refinement checker is asked about, and its verdicts read |

- **`Geng.Front.Build`** is told whether documentation is wanted: not, made
  (`geng generate docs`), or made and refused where words are missing.
- **`Geng.Front.Dependencies`** writes each dependency's `docs.json` in its
  cache directory, and in `package.pb` the modules each module names
  (Dnene222, `Module.names` in `schema/geng/build/v1.proto`).

### Held to the binary's

- **`bench/build/run.py`** now has each of `corpus/docs/`'s fixtures as well,
  and keeps the `docs.json` the command line wrote and the ownership facts it
  gave the binary. A dependency's is held to the JSON at the head of the
  binary's `.docs` file. Each is also read and written again, which must give
  the same bytes.
- **`bench/build/diffs.py`**, new, compares pairs of `docs.json`: each
  captured one with itself and with the next, and with copies changed at
  random, with verdicts made up. The binary compares the same pairs under a
  debug variable of its own, `GENG_DIFF_DOCS`, which goes with it at the cut.
  What must agree is the values the checker is asked about and the diff in
  color, or that the file is refused.

| what | node | natively |
|---|---|---|
| documentations: 24 standard packages, 4 fixtures and their dependencies' | 110 of 110 | 110 of 110 |
| refusals of `geng generate docs` and of one build, plain, in color and as JSON | 26 of 26 | 26 of 26 |
| pairs compared, three seeds of 20,000 | 60,000 of 60,000 | 60,000 of 60,000 |

Of the pairs, about 56% are MAJOR, 10% MINOR, 23% PATCH and 11% refused.

### Found by it

In the port, all fixed:

1. **A module reached only by a pattern was not seen as part of the
   program.** `Geng.Front.Target` took the modules an expression builds a
   constructor of, and not those whose constructor a `when` matches. So the
   check that a program's modules serve its target (D320), ported in step 5,
   let a program for `beam` name a type of a module that serves only `js`.
   `limitedBy` in two standard packages showed it. The bench's refusal
   `target-by-pattern` pins it.
2. **An exposed module that another exposed module imports had no
   documentation**, when the import was read first.
3. The reader of `docs.json` took a module name that is none, and a
   constructor with something after its arguments.

In the binary, a sixth fault after §SH69's five: **`--report=json` was not
valid JSON when the source line it quotes holds a control character.**
`Json/Encode.hs` escapes it now. `harness/docs.py` reads every refused
fixture's report as JSON too, and `report-control-character` pins it.

One difference is left as it is: the binary's reader of `docs.json` takes an
underscore in a module's name and the port's does not. No source module can
have such a name (D171), so no `docs.json` has one, and `diffs.py` makes
none.

### Measured on the whole bench

The build and the target check are shared with every other command, so all
of `bench/build/run.py --native` was run again, over 2,172 commands. Node
and native give the same counts:

| what | the binary's |
|---|---|
| fingerprints | 3,593 of 3,593 |
| the project's modules, Core and interface | 852 of 852 |
| dependency modules' Core | 8,221 of 8,221 |
| dependency interfaces | 13,873 of 13,873 |
| documentations, every build's dependencies among them | 226 of 226 |
| later builds that recompile what the binary did | 1,057 of 1,057 |
| what reject cases and refusals print | 798 of 798 |

**The gates:** `proto`, `stage0`, `docs`, `own`, `resolve`, `oracle`,
`refine`, `cache` and `fmt` pass. The other gates were not run; all of them
run when step 6 is done.

## SH71 · The package commands, ported (2026-12-25, on nene)

Step 6's fifth and last piece (§SH68): what `geng package diff`, `bump` and
`validate` answer, and the file `geng doc` reads, on node and natively.

### What is in Geng

- **`Geng.Front.Package`:** the answers, as functions. The builds, the
  checkers and the question `bump` asks are the command's own, so a command
  is a few calls in the binary's order, which the module's documentation
  gives. `bump`'s question and its answers, `geng.toml` with its new
  version, `validate`'s two refusals, and `geng doc`'s file, whose
  dependencies each have their documentation or say why not.
- **`Geng.Front.Semver`** has the versions now, and `Deps/Package.hs`'s
  rule for which may follow which.
- **`Geng.Front.Report.Exit`** has the refusals, generated by
  `scripts/front-reports.py exit`: 16 constructors. The 20 nothing makes
  are left out (Dnene223), and `ValidateBadGenerate`, which only a binary
  run without the checkers makes.

The checkers' answers are arguments. The binary's two runs are not copied,
and go with it at the cut (Dnene203).

### Held to the binary's

`bench/build/packages.py`, new. It runs the 20 semver cases of `refine` and
`own` by the command line, and `geng doc` in projects of `corpus/doc/`, with
`capture.sh` for the binary, and keeps each command with what the checkers
said. From those it makes the ones no gate reaches: versions none may
follow or that are not the next, every answer to `bump`'s question, a
`geng.toml` with no version, with one elsewhere or with Windows line ends,
a module or a dependency that does not compile in either version, nothing
exposed, a kept documentation that is damaged. Then the binary and the
drivers are given the same commands.

What must be the same is what each prints on both outputs, plain and in
color, the `geng.toml` it leaves and `geng doc`'s file.

| command | answered | refused |
|---|---:|---:|
| `diff` | 22 | 14 |
| `bump` | 43 | 37 |
| `validate` | 21 | 55 |
| `geng doc`'s file | 14 | 5 |

**All 211 are the binary's, on node and natively.** On node alone the whole
run took 98 s.

### Found by it

1. **Two texts named commands that do not exist**, `geng bump` and `geng
   diff`, in `bump`'s question and in `validate`'s refusals. They say `geng
   package bump` and `geng package diff` now, in both compilers, which moves
   15 recorded outputs and nothing else in them.
2. **Two package commands at once could stop each other.** The ownership
   checker writes its records to a temporary file first, and named that file
   for the stage's directory. A build's has a name of its own, but those of
   `diff`, `bump`, `validate` and `generate docs` are always `old`, `new`
   and `own`: two commands wrote one file, the first moved it, and the
   second failed for want of it. It is the command line's fault, not the
   binary's, and 0.1.0 has it. `Terminal.Own` writes through
   `Terminal.WriteWhole` now, which takes a random name. The bench's
   capture, 12 commands at once in one `GENG_HOME`, failed of it on its
   first run and has not since.
3. **`bump` could move to a version already published.** With 1.0.0 and
   1.1.0 published, a MINOR change to a checkout of 1.0.0 gave 1.1.0, and
   the binary's `validate` then said "Everything looks good!" of it. Stock
   Gren 0.6.6 does the same
   (`docs/upstream/compiler-package-bump-version-already-tagged.md`, not
   filed). Gilbert decided it:

   **Dnene225 · `bump` refuses to move to a version that is published.**
   `VERSION ALREADY PUBLISHED` names the version it would have given and
   the latest one, whose code to start from. `BumpPublished` in both
   compilers, and `corpus/refine/semver/already-published`, whose
   `published.txt` lists the tags published after 1.0.0. `validate` is as it
   was, since it is also run on a version already tagged and pushed.

The `js` gate found a fourth, which piece 3 left (§SH70):

4. **A source map was not JSON when a source held a raw control character.**
   `Json/Encode.hs` escapes them since `ccd410238`, but the JavaScript
   backend in Geng has its own writer for a map's `sourcesContent`, which
   did not, so `accept/string-raw-controls` was no longer the binary's file.
   The gate was not run for that commit. `Geng.Js.SourceMap` escapes them
   now. 0.1.0 has the fault.

**The gates.** Every gate but `fmt-fuzz` ran (no syntax changed), in 2 h
44 min, and 20 of 22 passed. `js` found the fourth fault above. In
`scaling`, 11 points of 7 source probes timed out with other gates beside
it; run again with nothing beside them, all of them pass. A run made just
after the front end is rebuilt fails otherwise, with a first step of `inf`:
the first probes' baselines then compile the standard packages too, which
the gates' `warm:` jobs do beforehand.

With the fix in, `js`, `browser`, `cache`, `simulation`, `stage0` and `own`
pass again, and so do `run` and `optimize` on `geng-hs`, the target a source
map is written for. `bench/build/run.py --native --keep` gives §SH70's
counts again, on node and natively.

## SH72 · P4 step 7 surveyed: the cut (2026-12-25, on nene)

After the cut `geng make` no longer starts the Haskell binary (Dnene202),
and the front runs in the worker (Dnene203).

### What is there and what is not

The binary takes five commands: `make`, `docs` (which `geng doc` uses too),
`packageValidate`, `packageBump` and `packageDiff`. What each decides,
builds and says is in Geng and held to the binary. What only `bench/build`
has, or nothing has:

- **The builder's files.** The reading, the writing and the place of the
  caches are the bench's (`Builds.builderIo`). The command line needs its
  own. It has to replace a file whole, since two builds share a
  `GENG_HOME`.
- **The cache's pruning.** `Directories.pruneCache` and
  `GENG_CACHE_KEEP_DAYS` are the binary's alone. `geng clean` and `geng
  doc`'s lookup have to know the new places.
- **The end of `make`:** the program's record (`wholeProgram`), what is
  written for each output, and the note on running a node module. Small:
  `Make.decide` has the choice, and the JavaScript backend has the externs'
  files and their simulations since §SH25.
- **The checkers from memory.** They read a stage's directory that the
  binary leaves, and answer by variables or on its input. The two runs of
  the package commands go too.
- **More than one message from the worker.** It answers once, in JSON.
  Progress has to show while it works, and `bump`'s question is asked on
  the command line's thread, so its build and its answer are two requests.

### Measured

**A small build**, `accept/float-eq-total` with nothing changed, the
binary's captured command given to each, the whole process, median of five:

| | wall | dependencies | project |
|---|---:|---:|---:|
| the binary | 0.15 s | | |
| the front, node | 0.37 s | 0.17 s | 0.10 s |
| the front, native | 0.03 s | 0.01 s | 0.01 s |

`accept/string-raw-controls` gives the same to 0.01 s. In the command line
the process's start and the command's decoding go, about 0.1 s of the 0.37
on node. A gate builds small cases by the thousand, so the gates will be
slower on node; by how much is measured at the cut. Large builds on node are
§SH67's: 24.9 s cold for `compiler/` against 6.3 s, and 271 s for puritty
against 28 s. Natively they are 6.6 s and 39.7 s.

**0.1.0 compiles the front.** Stage 0 has to, once `compiler/` depends on
it. The bench's node driver, which has the whole front in it, builds with
`/opt/geng-0.1.0` from an empty cache in 18 s.

### Who else runs the binary

- **The benches and the `js` gate** hold Geng to it. They need it for as long
  as it is the oracle.
- **The gates' variables.** Of the binary's, the gates' scripts name
  `GENG_DUMP_WIRE`, `_CANONICAL`, `_IR`, `_PROGRAM_IR`, `_PASSED`, `_LINK`,
  `_PRIMS` and `_TYPES`, `GENG_STAGE_WRITE` and `_READ`, `GENG_WIRE_READ`,
  `GENG_REFINE_CORE`, `_EVERY_MODULE` and the handshake's own, and
  `GENG_CORE_FINGERPRINT`. The passes' are in Geng since §SH25. The front's
  have to be answered there too, except the handshake's, which go.
- **`scaling`** counts the bytes GHC allocated (`front`, `passes`,
  `native-bin`), which mean nothing after the cut.
- **`simulation`** plays the binary's recorded answers. After the cut the
  front is in the simulated program.
- **A source tarball's first build**: `bootstrap.js` hands the binary a
  command. With no binary a tarball needs a released compiler. That is P5's.

### The order proposed

1. **`make` through the front in the worker**, chosen by `GENG_FRONT=geng`,
   with the binary still the default: the builder's files, the cache, the
   checkers and the passes from memory, progress and reports. Every gate
   that builds, run with it.
2. **`docs`, `geng doc` and the package commands** the same way.
3. **The gates' own needs:** the variables, `scaling`'s counts and
   `simulation`'s recordings.
4. **The default changes.** Every gate, then measured on node: a small
   build, `compiler/`, puritty and the gates' time.

### Questions for Gilbert

1. **Does the binary stay in the tree until P5, as the oracle,** reached by
   `GENG_FRONT=binary`, as `GENG_JS_BACKEND=binary` is for the `js` gate?
   Leaning: yes. No build a user makes starts it, and a difference found
   later can still be settled against it.
2. **What does `scaling` count for the front?** Leaning: the instructions
   and bytes of a native driver, as it does for the formatter, with the
   sizes chosen again. They repeat from run to run, and native is what the
   compiler will run on.
3. **Does `simulation` run the front itself?** Leaning: yes, and the
   recorded backend goes. The recordings stood in for a process that will
   not be there, and the front is then simulated with the rest.
4. **The slow time on node.** From the cut until the host is native (P5,
   Dnene187), a cold build of puritty takes about 4.5 minutes. Leaning:
   accept it on the `compiler` branch and start P5 with the native host.
   Nothing is released in between.


## SH73 · The cut, step 1: `make` through the front (2026-12-26, on nene)

`GENG_FRONT=geng` makes `geng make`, and every command that builds as `make`
does, compile with the front in Geng. The binary is still the default until
step 4.

### Decided

§SH72's four questions, as proposed (Gilbert, 2026-12-26):

- **Dnene226: the binary stays in the tree until P5, as the oracle.** Only
  `GENG_FRONT=binary` reaches it after the cut.
- **Dnene227: `scaling` counts a native driver's instructions and bytes for
  the front,** as it does for the formatter, its sizes chosen again.
- **Dnene228: `simulation` runs the front itself,** and the recorded backend
  goes.
- **Dnene229: the slow time on node is accepted** on the `compiler` branch
  until the host is native. P5 starts with that.

### What is in Geng

- **One request to the worker** (`Terminal/Front.geng`) does what the binary
  and the checkers' own requests did: the dependencies, the project, both
  checkers, the passes and the JavaScript. The program's Core stays in memory
  from one to the next. A BEAM or native build stops at the stage
  `GENG_STAGE_WRITE` names, as before, and its backend reads that.
- **The worker says more than one thing.** It sends each line the build
  prints as it is known, and what the checkers found, before its answer
  (`BackendWorker.callTelling`).
- **The command** as the binary decodes it is in the front's package
  (`Geng.Front.Command`), so the benches and the command line read it with
  the same code.
- **The cache** (`Terminal/FrontCache.geng`) is under a key of the version and
  this program's file, `<version>-geng.<16 digits>`, the shape the binary's
  has, so `geng cache clean` and the pruning treat both alike. Each file is
  replaced whole, by rename.
- **What the gates ask for**: `GENG_DUMP_IR`, `GENG_DUMP_PROGRAM_IR` and
  `GENG_DUMP_WIRE`, and for a module refused `GENG_DUMP_SYNTAX` and
  `GENG_DUMP_CANONICAL`. On one corpus case built from cold, its 57 modules'
  files are the binary's byte for byte in each of the first three.

`GENG_BOOTSTRAP` means nothing to the front and is ignored.

### A fact the refinement checker did not show

The binary hands the refinement checker only the modules it will read
(D874). The front has the whole program in memory and gives it that. With a
custom type's declaration among the modules, the checker knows the bounds of
the type's tags, and a report left out a whole fact when any part of it was
such a bound. So `call-reads` lost a line of its report.

Giving the checker less would have hidden it. The report now leaves out the
bounds and shows the rest of the fact (`Goals.withoutTagRanges`). That moved
one report recorded with the binary, for the better: `many-branches` said "I
know nothing here that bears on it" and now shows what it knows, `(c is Red
&& x == 1) || …`.

### The harness

- `native` and `beam` build once for `GENG_DUMP_PRIM_JS` (in Geng since
  §SH75), and `resolve` holds `bootstrap.js`'s command to the one the front
  end gives the binary. Those builds ask for `GENG_FRONT=binary`.
- `cache` knows both caches' file names (`d.dat` and `.grenc`, `details.pb`
  and `.core.pb`).
- `oracle` counts an empty file of questions as none. The front runs the
  checker over a package that owes no goal and the file says so; the binary's
  path never ran it there and left no file.
- `simulation` builds the command line, so its manifest lists `front` and
  `solve`. Its recordings were the binary's until §SH76.

### Held

With `GENG_FRONT=geng`, each of these passes: `run` (all 23 targets, but
`geng-hs-staged` tested nothing then, §SH75),
`optimize`, `core-golden`, `cache`, `wire`, `fmt`, `quad`, `proto`, `resolve`,
`refine`, `oracle`, `own`, `native`, `beam`, `embed`, `browser`, `suites` and
`stage0`. `core-golden` is the one that matters most: every case's Core, and
the Core of what it depends on, is what was recorded with the binary. Left for
the later steps are `docs` (step 2), `simulation` and `scaling` (step 3), and
`js`, which holds the backend to the binary and stays with it.

By default, with the binary, the gates over the shared code pass too: `js`,
`docs`, `simulation`, `refine`, `own`, `cache`, `wire` and `quad`. `scaling`
failed one series of 1,036, `source/exposing`, whose first step it could not
count (`inf`), and passes it twice alone.

`bench/build` finds no difference from the binary: 852 of 852 modules, 8,221
of 8,221 dependency modules, 1,057 of 1,057 later builds, and 779 reports,
with 19 cases that neither refuses. `bench/build/packages.py` has 214 of 214
commands.

### Measured

`make` in the command line, the machine otherwise idle, node 22.24.0. Cold is
an empty `GENG_HOME` and an empty project cache, once; warm is with nothing
changed, the median. The output is the same bytes each time.

| | the binary | the front in Geng |
|---|---:|---:|
| a small program, cold | 4.18 s | 5.02 s |
| a small program, warm (7) | 2.83 s | 2.65 s |
| `compiler/`, cold | 102.0 s | 114.7 s |
| `compiler/`, warm (3) | 68.7 s | 64.3 s |

A warm build is no slower. The checks, the passes and the JavaScript were on
node already and are most of the time, and the program no longer goes from
one process to another through files. Cold, `compiler/` takes 13 s more.
puritty is measured at step 4.

## SH74 · The cut, step 2: the documentation and the package commands (2026-12-26, on nene)

With `GENG_FRONT=geng`, `geng generate docs` (and `--html`), `geng doc`,
`geng package diff`, `bump`, `validate` and `preview` are answered by the front
in Geng. The binary is still the default.

### What is in Geng

- **One request does the whole command** (`Terminal/FrontPackage.geng`). The
  binary ran twice, stopping the first run for the checkers and reading what
  they found in the second. Now the checkers are asked in memory between the
  build and the answer. What is printed keeps the binary's order: `docs` says
  how many modules it compiled only once nothing has refused them.
- **What every command of the worker shares** is `Terminal/FrontWork.geng`,
  taken out of `Terminal/Front.geng`.
- **`bump` asks on the main thread**, where standard input is. The worker
  answers with the question and the next version, and the main thread reads
  the answer and writes `geng.toml`.
- **`preview`** takes the report as text and prints nothing
  (`Front.captured`).
- **The two versions of a comparison have one project cache**, so the first
  one's Core is read before the second is built.
- **A build the checkers refuse still writes `GENG_DUMP_PROGRAM_IR`'s
  files**, as the binary's does. Since step 1 it had not.

### Dnene230: a first version is refused for its ownership, with goals or without

`geng package validate` said "Everything looks good!" of a package `geng make`
refuses: a first version with an ownership violation and also a refinement
goal of its own. The binary stages what `validate` checks under `own` when
there is no version before it. With no goals that was read (Dnene172); with
one, the command line looked under `new`, where there was nothing. Released
0.1.0 does the same. It is fixed on the binary's path too
(`Refine.refuseNewVersion`), and the front always asks both checkers.
`corpus/refine/package/ownership` holds it.

### Where the front differs from the binary

- **`docs` counts every module it compiled.** With an exposed module that
  imports one not exposed, from an empty cache, the binary said `Compiled 1
  module` and the front says 2. The binary's silent first run had compiled
  the other already. Asked again with nothing changed, both say 1.
- **A `docs.json` lost or damaged in the cache is made again by compiling
  that package.** The binary's artifacts held the documentation too, and it
  wrote the file from those. The front's cache has it once. Before this the
  front listed the package with a problem until the cache was cleaned; the
  `docs` gate's `doc/side` found it, and now knows both caches' file names.

### Held

Whole command lines were run with each front, on fresh copies of the same
projects, and their status, both outputs and every file they left were
compared: 199 of 203 are the same, and the other four are the module count
above. They are 94 of `validate`, 39 of `bump` (18 of them typing an answer at
a terminal), 21 of `diff`, 36 of `generate docs` with each kind of output, one
of `--html`, and 12 of `geng doc`.

With `GENG_FRONT=geng`, `docs`, `run`, `cache`, `core-golden`, `wire`,
`refine`, `own` and `resolve` pass, and `oracle` passed before the last
change, which only `geng doc` reaches. By default, with the binary, `docs`,
`own`, `refine`, `oracle`, `resolve`, `stage0`, `cache` and `fmt` pass.

Step 3 is next: the remaining variables, `scaling` (Dnene227) and `simulation`
(Dnene228).

## SH75 · The cut, step 3: the gates' variables (2026-12-26, on nene)

### A target that passed by testing nothing

`run`'s `geng-hs-staged` makes a build of four processes, each reading the
Core the last one left (`GENG_STAGE_READ`). §SH73 says it passes through the
front. The front did not read that variable: it ignored it, compiled each case
from its source again, and gave the right answer. A build told to read a
directory that is not there succeeded.

- **The front reads the stage now** (`Front.readStage`), and refuses what the
  binary refuses: a value it cannot read, a directory that is not there, a
  program that is not this build's (one made without `--optimize` for a build
  with it, say), two files for one module, and a build asked to stop at a
  stage it started at or before. With the source changed after the stage is
  written, the program made from the stage is still the old one.
- **The target cannot do it again.** Before its first case it asks for a
  stage that is not there, and does not run if the build succeeds. With the
  variable taken out of that build's environment, as the front ignored it,
  the target refuses to run.

### The other variables

- **`GENG_DUMP_PRIM_JS`** is written by the JavaScript backend in Geng
  (`Geng.Js.Prim.table`), the binary's file byte for byte (175 lines). So
  `native` and `beam` hold their primitives to the backend that writes every
  program, and no longer ask for the binary.
- **`GENG_WIRE_READ`** stays the binary's: `wire` gives malformed files to
  both readers, and runs the binary by itself. It goes with it in P5.
- **`GENG_DUMP_CANONICAL`**'s `.can.txt`, `GENG_DUMP_INTERFACE` and
  `GENG_DUMP_SOLVE` are read by the benches, which hold the front to the
  binary's. No gate reads them.

### Held

With each front: `geng-hs-staged` on the accept cases, `native` and `beam`.
`js` as well, by default. The others were not run again.

Left in step 3: `scaling` (Dnene227) and `simulation` (Dnene228), both §SH76.

## SH76 · The cut, step 3: `scaling` and `simulation` (2026-12-26, on nene)

### `scaling` counts a native driver (Dnene227)

`harness/scaling/driver` is a native program of the front end's packages and
the passes'. The gate gives it the command the command line writes, and counts
its instructions and the bytes its runtime allocated.

- **`front`** builds a generated program from its source to the Core a backend
  is given. `core` is compiled once, uncounted. The smallest program takes
  0.07 s.
- **`passes`** and **`native-passes`** read that Core and run the passes of a
  JavaScript build and of a native one. `native-passes` replaces `native-bin`,
  which counted the binary's bytes and no longer held any pass.
- **`native-make`** stays. The first native build after the compiler changes
  checks `core` again, which made a baseline too large and a first step `inf`
  now and then. One build goes uncounted first now.
- **The checkers** run in the driver for the two probes that are theirs,
  `local-functions` and `let-helpers`.

**Dnene231: the front is judged on instructions and bytes, the passes on
bytes.** The bytes repeat exactly, three runs of three. Instructions vary by
0.03% in the front and 0.4% in the passes, whose baseline is mostly `core`'s
(10 G, natively 37 G), more than a small probe adds.

With the sizes chosen again, 43 of 44 front series are judged (35 before), 36 of
42 for `passes` (29) and 32 of 42 for `native-passes` (`native-bin` had 36).

### What it found in the front

The binary's counts had never been the Geng front's, and its first measurement
found shapes the binary compiled in proportion and the port did not. Most were
a value Haskell never computed because nothing asked for it, or an order of
arguments that is free there and is not here.

| shape | cause | n | instructions before | after |
|---|---|---|---|---|
| a type nested in constructors | `Lower.call` lowered the arguments for a plain call, then again for a constructor: twice at every level | 64 | over 120 s | 0.7 G, 0.09 s |
| declarations | the environment set again at each `let` (`Dict.union env vars`); the reverse graph copied at each edge | 4,000 | 40.3 G | 3.8 G |
| a custom type | the pattern checker's sets, the gathered one first in `Set.union` | 16,000 | 436 G | 51 G |
| `when`, nested | the same | 16,000 | 417 G | 31 G |
| a chain of constrained functions | `refine` listed every name in scope for every signature | 4,000 | 46.8 G | 7.0 G |
| a function of n parameters | the pairs being unified kept in an array, copied at each level | 4,096 | 33.9 G | 4.2 G |

4,000 declarations take 0.5 s natively where they took 4.2, and 16,000 ran out
of 4 GB before. The passes and the JavaScript backend had 60 more unions with
the gathered set first. They are turned round too, which took 7% off the native
passes' bytes for a function of 4,096 parameters and nothing off most probes. `core`'s `union` is as it was: it costs its first argument and says
so (D577).

**The answers are the same.** The compiler built through each front, and the
official build, are one file byte for byte. `core-golden` passes through the
front.

Eight steps are still too steep, and are the gate's expected flags and the
register's: a call of thousands of arguments, a type, lambdas, parentheses or
records nested hundreds deep, an update of thousands of fields.

### `simulation` runs the compiler itself (Dnene228)

`m4-simulation.md` §SM28. The recorded backend is gone, and only `erlc`,
`escript` and `clang` are stood in for. Its first run failed: with
`GENG_FRONT=geng` and no binary, every build stopped at "Compiler backend not
found", since the command line looked for the binary first. It does not look now.
`geng doc`'s kept lookup, whose key named the binary, names the front end's
script in its place. A build broken by a fault, and the one after it, passed 23
runs in a search of 500 s.


### Held

- **As it ships** (the binary's front): `core-golden`, `stage0`, `js`, `fmt`,
  `docs` and `optimize`, 6 of 6 gates.
- **Through the front in Geng** (`GENG_FRONT=geng`): every accept case on every
  target, 5,788 case-runs passing, 66 recorded divergences and no failure;
  `docs`, `cache` and `oracle`.
- **`simulation`**: 73 checks. **`scaling`**: the `source` family, 44 series and
  299 counts, none off what is expected. The other families were not run again;
  step 4 runs every gate.

## SH77 · An accessor of a function field, and what lowering takes to be impossible (2026-12-26, on nene)

`apply = .f` at `{ f : Int -> Int } -> Int -> Int` crashed the Haskell in
Core's lowering (§SH41). Through the front in Geng it was worse: `geng make`
said Success, and the program died where `apply` ran, `TypeError: null is not
a function`. gmktec7 fixed the Haskell on `0.1_fixes` (`a30e79ca0`), and its
case, built through the front here, is what showed it.

**The accessor** is eta-expanded over its field's arguments in both compilers,
as a constructor is. `accept/accessor-of-a-function-field` is gmktec7's case.

**What cannot be is refused.** The Haskell's lowering stops the *compiler*
with an `error` where a program that passed the checks holds what they rule
out. The port, whose lowering has no such exit, had written an answer in its
place: a node that crashes the *program*, a type of an invented name, a literal
of 0. The solver did so too: a name it could not find was variable 0, which is
some other name's. No program is known to reach any of them but the accessor's.

- **In lowering** they are one marker now, `$impossible`, as a node, a type or
  a pattern: a method, an operator or a negation not resolved, an extern
  lowered as an expression, an `if` with no branch, a `Debug.todo` or an
  accessor that is no function, a node with no type, a pattern's field, element
  or constructor argument with none, a binder past its function's arguments, a
  literal that cannot be read, a primitive with no code, and `True` or `False`
  where `Basics` does not declare them. The walk that orders a module's
  definitions finds the marker, and looks at the predicates of refined types
  too, which no definition holds.
- **In the solver** a name with no variable, and a type variable left over in a
  `let` with no definition, end the solve with `Impossible` and what it was.

Either way the module is refused as a `COMPILER BUG`, which names the
definition where one is known and where to report it, and nothing is built.

**Tried by breaking it.** With the accessor still unfixed, the report named the
case's five definitions that use one. Then a copy of the compiler was made to
fail on purpose, each kind at a name or a number of its own: 15 programs, among
them a literal in a `let`'s lambda and one in an alias's and a signature's
predicate. It refused all 15 and wrote none; it built the one with no trigger,
and the real compiler built all 16. Two were not tried, since only `core` can
hold them: a primitive with no code and a changed `Bool`.

**Not changed:** the exhaustiveness checker drops a row where the Haskell stops
on a column that mixes kinds of pattern. It makes up no type, and what it
decides is only whether to refuse the `when`. A type the solver answers that
holds the marker deep inside, and not as the whole of a node's type, would not
be seen; nothing but a fault in the union-find store itself could make one.

**Held.** On the default path `core-golden` (268, the new case among them),
`wire`, `stage0`, `fmt` and `docs` (82). Through `GENG_FRONT=geng`
`core-golden` (268), `refine` (145) and `own` (35). `bench/front`, against the
Haskell's dumps: 1,209 modules, 1,065 of constraints and as many solves, 946
resolves, 914 lowerings and 914 interfaces, all the same, so none of the new
refusals fires on the corpus or the standard packages. `wire`'s two records
moved by the new case's nodes.

**One count of `scaling` is too close to its baseline.** The `source` family
failed once, on `source/modules SHAPE=chain native-make`: its two-module
baseline counted 178.6 G instructions and its 256 modules 174.3 G, so the first
step was infinite and the second 6.63 against 6. Three more runs of the series
passed, with the baseline at 166.5 to 167.6 G and 256 modules at 170.9 to
171.7 G. What 256 modules add is about 4 G, 2.6% of the baseline, where `choose`
asks for 5% and one count strayed by 11 G. The cut changes what that stage
runs, so its size is chosen again there.


## SH78 · The cut, step 4: the front in Geng is the default (2026-12-26, on nene)

`geng make`, `geng docs`' work, `geng doc` and the package commands compile
with the front in Geng, and nothing starts the compiler binary or looks for it.
`GENG_FRONT=binary` alone asks for it (Dnene226), and it stays in the tree
until P5 as the oracle.

What holds something to the binary, or wraps it as `GENG_BIN` to see what it is
handed, now says `GENG_FRONT=binary` itself, since without it such a bench
would measure the front in Geng and say nothing: `bench/front`, `solve`,
`build`, `passes`, `js` (the `js` gate), `own`, `scaling/survey.py`,
`refine-build`, `refine/wide-records` and the two array censuses, and
`core-golden --geng-bin`.

### What it costs on node

Each build by each front, wall time and the largest process. Cold is an empty
`GENG_HOME` and project cache. puritty is its commit 47300b21, and stops before
clang, which is the same for both.

| build | front in Geng | binary |
|---|---|---|
| a program of one module, cold | 4.9 s, 0.8 GB | 4.0 s, 0.5 GB |
| the same, warm | 2.7 s, 0.5 GB | 2.8 s, 0.5 GB |
| `compiler/`, cold | 114 s, 5.4 GB | 98 s, 6.5 GB |
| `compiler/`, warm | 66 s, 6.5 GB | 65 s, 6.4 GB |
| puritty, cold | 720 s, 22.6 GB | 408 s, 14.8 GB |
| puritty, warm | 388 s, 14.8 GB | 376 s, 14.7 GB |

The one-module program and `compiler/` are the same bytes from both, and
puritty's Core after the passes is the same 268 files. The three stages of
`build_front_end.sh` took 249 s. puritty's cold build is 312 s slower. §SH72's
"about 4.5 minutes" was the front alone, 271 s against the binary's 28; the
checkers, the passes and the C backend run on node for both, and are most of
the binary's 408 s. It is Dnene229's price until the host is native.

### Three loops that were not loops

`scaling`'s sizes had to be chosen again for `native-make`, and one of the
measurements ended the compiler: a string of 4 million characters of escapes,
which the binary compiles. Two functions of the literal's decoder called each
other in tail position. The Haskell makes that a loop, and `Core.Pass.Mutual`
does for a local group, but not for two definitions of a module (D479), so on
node each escape was a frame, and the worker's 1 GiB ran out.

`bench/deep-tail-recursion/census.py`, over the compiler's own Core (its
`report` now takes `--only`), then found 10 more groups of definitions whose
calls to one another are all tail calls. Seven go no deeper than a program
nests or a circuit is wide. Three go as deep as an input is long. Each of the
four is one loop now:

| what | input | before | after |
|---|---|---|---|
| `Front.Literal` | a string of 4 M characters of escapes | stopped | 17.6 s, the binary's program |
| `Front.Parser.Space` | 4 M line comments in a row | stopped | 7.3 s, the binary's program |
| `Front.Parser.String` | a string of 4 M lines | stopped | 10.9 s, the binary's program |
| `core`'s `Bytes.toStringLossy` | 10,000 bytes in a row that are not UTF-8 | `RangeError` on node | 1 M bytes pass |

The last is no fault of the port: it is in 0.1.0, and reading a binary file as
text is enough to meet it. `accept/bytes-to-string-lossy-many` is its case, and
failed on 17 targets before.

### `scaling`

`native-make` counts a build on node, whose instructions drifted by about 10 G
of 172 G between sizes that add nothing (`arity`: 181 G at 16 parameters, 173 G
at 64). `choose` asked a series' smallest point for 5% above its baseline, and
took two sizes for that drift alone. It asks for 8%. Sizes chosen again with
the new front: 25 of the stage's 42 series are judged, and the rest are held by
the `front` and pass stages. `source/modules SHAPE=chain`, which failed once in
§SH77, is now 8.5% clear of its baseline.

A point's limit was 120 s, and five series (`constraint-chain`, `custom-type`,
`derive`, `derive-types`, `exposing`) ran into it at their largest size beside
the other gates; with nothing else running those points take 63 to 91 s. The
limit is only for a build that hangs, and no count depends on it, so it is 300 s.

### Held

Every gate, with the front in Geng as the default and `fmt-fuzz` among them:
22 of 23 the first time, in 10,972 s and 68.9 core-hours.

- **`run`**: 11,935 case-runs, 10,200 passing, 68 recorded divergences, 1,667
  skipped, no failure. **`optimize`**: 945, 751 passing, 4 recorded divergences.
- **`core-golden`** 269, **`cache`** 271, **`refine`** 145, **`own`** 35,
  **`proto`** 35, **`resolve`** 36, **`docs`** 82, **`quad`** 12, **`native`**
  12, **`oracle`** 129 programs, **`embed`** 195 and 8 skipped, **`browser`**
  280, **`simulation`** 73, **`suites`** 53; `fmt`, `wire`, `beam`, `js`,
  `stage0` and `fmt-fuzz`.
- **`scaling`** failed on the five points above and on nothing else. With the
  limit at 300 s, and nothing else running, it passes whole: 1,036 series,
  1,636 counts judged, no failure, 668 s, its slowest point 91 s.

`wire`'s two records and `core-golden`'s moved by the new case and by
`toStringLossy`'s new shape.

The gates took 5,504 s at §SH17, without `fmt-fuzz` and with fewer cases. The
slowest are the ones that build most: `cache`, `run`, `optimize` and
`core-golden` were the last four to finish.

## SH79 · `main` merged, and its changes to the front ported (2026-12-27, on nene)

`main` at `4490af3c2`, 70 commits since the last merge. Since §SH78 the front
is in Geng, so what `main` changed in the Haskell had to be written again in
Geng, or the default compiler would not have it.

| what `main` changed | where it is in Geng |
|---|---|
| the effect restriction (`Type/Effect.hs`, `m3-sweep.md` §SW48, Dgmk124) | `Geng.Front.Effect`; the solver takes the names held to one type; an interface has its definitions' effects |
| its three errors, and the hint under a mismatch | generated by `scripts/front-reports.py`, as the other type errors are |
| `Mono`'s `settle` (§SW47, Dgmk123) | `Geng.Pass.Mono` |
| names outside ASCII in the JavaScript (Dgmk109) | `Geng.Js.Name`, `Builder`, `Expression` |
| Unicode 18's letters | `Geng.Front.Parser.Letters`, which `scripts/unicode-tables.py` writes now |

The Haskell has them too, from the merge, and is still what they are held to.
Its dumps carry what is new: field 8 of the solve's input (the names held) and
field 10 of an interface (the effects). One Haskell error was written as a
record update, which the reports' generator does not read; it is
`Report.withHint` in both now.

### Stage 0 cannot build `geng doc --browse`

`geng doc --browse` (`m4-terminal.md` §TU40) is made of `ansi` and `termui`,
which 0.1.0 and 0.1.1 do not have, and of `Command`, which 0.1.0 has in
`browser`. `main` has no stage 0, so it did not meet this. The code is in a
source directory of its own, `compiler/browse/`, reached through one module,
`Terminal.DocTerminal`. Stage 1 is built from `compiler/stage1/`, which has a
module of that name that only fails, and a manifest and lock written from
`compiler/`'s own by `scripts/stage1.sh`. Stage 1 builds stage 2 and nothing
else, so no compiler anyone runs is without the command.

### A function of n parameters, again

`scaling` failed on the merged tree: the front's instructions for a function of
n parameters grew too steeply. A series fails when both of its steps are over
6. The first was just under before the merge and just over after it. What the
merge added is 0.5% of the profile (`Effect.walk`); the cost was the port's.

| instructions | step 1 | step 2 | at 4,096 |
|---|---|---|---|
| annotated: before the merge | 5.88 | 7.76 | 4.17 G |
| merged | 6.64 | 7.47 | 4.31 G |
| fixed | 5.89 | 5.62 | 2.81 G |
| not annotated: before the merge | 5.77 | 7.93 | 5.13 G |
| merged | 6.37 | 8.18 | 5.17 G |
| fixed | 4.84 | 5.74 | 2.93 G |

(The steps have the baseline taken off; the last column has not, and 0.6 G of
it is the baseline.) Two causes:

- **`Names.funOf`** made a type, holding all its arguments, for the function
  and again for what is left after each argument. The Haskell's are thunks
  over lists that share their tails (`Type.Type`'s `_bothFun`). A function is walked to its result now and one
  type is made; what is left after an argument is written when a node has it.
- **`Occurs.occurs`** kept the variables it had seen in an array, copied and
  searched at each level. The Haskell searches its list too, but copies
  nothing. It is a set here now.

Two of §SH76's flags are gone with it, and their rows are out of
`harness/scaling/expected.tsv`: a call of thousands of arguments (5.27 and
4.98), whose partial function types were the same cost, and nested parentheses
(2.69 and 6.75), which the merged tree had stopped raising before the fix.

### Held

Against the binary, on the merged tree:

| | compared | different |
|---|---|---|
| the front (`bench/front`): modules parsed | 1,311 | 0 |
| constraints; solves | 1,167 each | 0 |
| resolves | 1,043 | 0 |
| lowerings; interfaces | 1,011 each | 0 |
| the passes (`bench/passes`), stages on geng-hs, geng-c, geng-beam | 3,562; 4,290; 2,232 | 0 |

Two records moved for a reason that is not the port:

- `corpus/reject/type-variant-c-post-stall` suggests `Command` where it
  suggested `Extern`: `main` moved `Command` into `core` (Dgmk122), and it is
  nearer to the name the case misspells. The binary says the same.
- `harness/wire/SIZES.txt` goes from 4.0 MB encoded to 5.9 MB. `main` had
  5.88 MB before the merge; it is the Unicode tables.

Every gate passes but `fmt-fuzz`, which was not run: `main` changed a comment
in the formatter and the letters its parser takes, and the fuzzers write no
letter outside ASCII. `scaling` failed first, as above, and passes with its
records brought down. After that fix `stage0`, `js`, `core-golden`,
`simulation`, the corpus on geng-hs and the comparison of the front were run
again; the other gates and `bench/passes` ran before it. `unicode-tables.py
--check` was not run either: this machine has no copy of Unicode's files.

## SH80 · P5 surveyed: the native host, and the Haskell goes (2026-12-27, on nene)

P5 is two pieces of work. The command line moves from node to native
(Dnene187, Dnene229), and then the Haskell is removed. Nothing here is code
yet.

### What native buys

A build of `compiler/` itself, on the merged tree, the machine quiet:

| | cold | nothing changed | peak memory |
|---|---:|---:|---:|
| `geng make` on node, whole | 136.6 s | 71.1 s | 7.4 GB |
| natively: the front, its dependencies too | 10.4 s | 0.5 s | 0.6 GB |
| both checkers, with no records kept | 6.5 s | 6.5 s | |
| the passes of a JavaScript build | 13.1 s | 13.1 s | 2.7 GB |

The native rows are `scaling`'s driver with a 32 MiB nursery (Dnene198), one
run each but the passes, which are two. It does not write the JavaScript, which
§SH18 has at 1.4 s natively for a smaller program. So a native build should
take about 32 s cold and 22 s warm. **That is a sum and not a measurement**:
no native program does the whole of it yet. `geng --version` takes 0.17 s on
node, which every command pays.

With the runtime's 4 MiB nursery the passes take 13.5 s and 3.3 GB. The
nursery is worth 3% here, less than the 11% §SH33 found in one pass.

### What touches node

Every library the compiler is made of is `runtime = "any"`: the front, the
solver, the passes, the three backends, the checkers and the formatter. What
is left is the command line and `std/compiler-node`:

| | modules | lines |
|---|---:|---:|
| do something through node | 43 | 30,068 |
| use only `FileSystem.Path` | 4 | 2,149 |
| neither | 21 | 13,193 |

Most of those 30,068 lines are not about node. They name `FileSystem` or
`ChildProcess` in a type, or read one file. What each part needs:

| on node | used by | natively |
|---|---|---|
| `FileSystem` | 40 modules | `Os.File` and `Os.Directory`; no `checkAccess` |
| `FileSystem.Path` | 44 | `Os.Path`, with other names |
| `ChildProcess` | 16 | `Os.Process` |
| `Node`: variables, exit code | 6 | `Os.Env` |
| `Node.getPlatform` | 4 calls | nothing says it |
| `FileSystem.watchRecursive`, `HttpServer` | `geng package preview` | `Os.Directory.watch`; no HTTP server, only `Os.Net` |
| `HttpClient` | `Backend.download`, which nothing calls | goes |
| the worker, for a stack of 1 GiB | the front and the passes | a native `main` has its own stack |
| an executable bit; is this a terminal | two small JavaScript files | `Os.Env` has the second |

0.1.0's `os` exposes the same names from `File`, `Directory`, `Process`,
`Env`, `Path` and `Error` as this tree's. So stage 0
should be able to build a native command line (Dgmk103), with no wait for a
release. That is compared by name only; nothing has been built.

Two things run only on node:

- **`geng simulate`** and `std/simulation`. The `simulation` gate runs the
  compiler itself simulated (Dnene228), with writes that fail and children
  that do not start, and that is what holds its handling of faults.
- **`tools/format` and `tools/coverage`** use `std/compiler-node`, which is a
  published package. It stays, whatever the compiler does.

### What the Haskell still does

81,796 lines in `compiler`, 8,876 in `builder`, 1,732 in `terminal` and 7,673
of tests. No build starts it. What does:

- **The comparisons:** `bench/front`, `solve`, `passes` and `build`, and the
  `js` gate. They have nothing to compare with once it goes.
- **`core-golden`** can be given it, and `wire` has it read each module back
  (`GENG_WIRE_READ`), beside the gate's own codec in Python.
- **`scaling`** gets a project's command by naming a script as `GENG_BIN`.
- **Generators that read `.hs` files:** `front-reports.py`,
  `front-syntax-errors.py` and `unicode-tables.py`, and the harness's
  `predicate_grammar.py`. What the first two write becomes the source.
- **A source tarball** builds it with GHC 9.10 and cabal 3.12, and
  `bootstrap.js` hands it a command. With no Haskell, a tarball needs either a
  Geng compiler already there or the compiler's own C.

### The compiler's own C

`scaling`'s driver again, which has the front, the passes and the checkers but
no backend and no command line:

| | |
|---|---:|
| a native build of it by the compiler on node | 268.9 s, 8.8 GB |
| of that, clang on the program (`-O2`, one file) | 46.4 s |
| the C, as text | 106 MB |
| the C, under `xz -6` | 4.6 MB |
| the executable; stripped | 11.9 MB; 8.5 MB |

The whole compiler's will be larger. The C is small enough to ship. This was
written for Linux x64; whether one text serves other machines is not checked.

The first row is what each native build costs in P5 until a native compiler
makes them: 222 s of it is the compiler on node.

### The order proposed

1. **A seam, on node.** What the command line asks of its host goes through
   modules of one name, `Host.File`, `Host.Path`, `Host.Process` and
   `Host.Env`, in a source directory chosen by the manifest, as
   `compiler/browse` and `compiler/stage1` are (§SH79). Nothing changes in what
   is built or said, and every gate holds it.
2. **The native host** behind the seam, and a second manifest. The gates that
   build are run with it, and a whole build is measured against the table
   above. The native compiler then builds itself, which should
   take most of the 4.5 minutes off every build after.
3. **Native is the default:** `build_front_end.sh`, `stage0`, the installed
   `bin/geng` and the binary tarball. Stage 3 is stage 2, as an executable.
4. **What the comparisons held is recorded,** and they are run one last time,
   on puritty too.
5. **The Haskell goes,** with GHC and cabal out of the devbox, the containers
   and the source tarball.

### Questions for Gilbert

1. **One host or two?** Leaning: two, native the default and node kept behind
   the seam. `geng simulate` runs only on node, so with native alone the
   compiler's own faults are no longer simulated. The node build is also the
   only one for a machine with no native runtime, such as macOS. The cost is a
   second small set of modules, held by `simulation` and one build.
2. **What does a source tarball build from?** Leaning: the compiler's own C,
   shipped in it, under 5 MB compressed for the part measured. A C compiler is
   then all it needs, where it needs GHC, cabal and node today. The other way,
   a released Geng, cannot start on a machine there is no release for.
3. **What holds the front when there is nothing to compare it with?** Leaning:
   the recordings. `core-golden` has the Core of the accept cases, the reject
   cases have their text, and `docs` and `own` have theirs. The last run of
   the comparisons is checked against them first, to find what only a
   comparison holds; that gets a case.
4. **When does the Haskell go?** Leaning: when native has been the default for
   one full run of the gates and has built puritty and the saloon. A tag marks
   the last commit that has it, so a later doubt can still be settled.
5. **Does `wire` need another reader once the Haskell's goes?** Leaning: no.
   The gate's codec, written from the schema alone, is the independent one, and
   it stays.
6. **`geng package preview` natively.** Leaning: a small server on `Os.Net`
   inside the native host, for this page alone. An HTTP server for `std/os` is
   a design of its own and P5 should not wait for it.

### Decided (Gilbert, 2026-12-27)

Gilbert took all six leanings:

- **Dnene232 · The command line has two hosts.** Native is the default, and
  node's is kept for `geng simulate`, which runs only there, and for a machine
  with no native runtime.
- **Dnene233 · A source tarball ships the compiler's own C** and needs a C
  compiler, not a Geng, GHC, cabal or node.
- **Dnene234 · The recordings hold the front once the Haskell is gone.** The
  comparisons are run a last time first, and what only they hold gets a case.
- **Dnene235 · The Haskell goes** when native has been the default for one full
  run of the gates and has built puritty and the saloon. A tag marks the last
  commit that has it.
- **Dnene236 · `wire` gets no second reader** in the Haskell's place.
- **Dnene237 · `geng package preview` is served natively by a small server of
  the command line's own** on `Os.Net`. An HTTP server for `std/os` is a design
  of its own.

## SH81 · P5 step 1: what only node's build has (2026-12-27, on nene)

§SH80 proposed new modules, `Host.File` and the others, for the command line to
ask its host through. **It needs none.** A native program has no module named
`FileSystem` or `ChildProcess`, so the native build can have modules of node's
names, in a source directory of its own, written over `os`. The 43 modules that
import them then stay as they are, and node's build is unchanged. What they use
of node's is little: 25 names of `FileSystem`, nine of `FileSystem.Path`, about
20 of `ChildProcess`.

D519 is the same idea in one manifest: `[runtime.R]` with source directories for
each. It is decided and not built, and stage 0 could not read it, so there are
two manifests.

**`compiler/node/`** holds what node's build has and the native one will have
another of:

- `Terminal.BackendWorker`, with its JavaScript, as it was;
- `Terminal.Machine`: whether both outputs are terminals, and the bit that
  makes a file executable. They were externs in `Terminal.Color` and
  `Terminal.Js`.

No JavaScript is left in `compiler/src`. `Compiler.Backend`'s `download` and
`downloadUrl` are gone: they fetched Gren's binary, nothing called them, and
they were the only use of `HttpClient`.

**§SH80 missed one thing the native side needs.** `web-streams` says
`runtime = "any"`, but its code is JavaScript alone. 22 modules write their
output through it. Most only write a line; the package bundles and the
collector's C, which a native build carries, are read through its gzip.

**Held.** `stage0`, `simulation`, `docs`, `resolve`, `js`, `native` and `own`
pass, and the suites of the command line, `geng doc --browse`, the formatter's
command line and `geng test`.

## SH82 · P5 step 2: the native host (begun 2026-12-27, on nene)

`compiler/native/` has the modules the native build supplies under node's
names (§SH81), and `compiler/host-tests/run.py` holds each to node's: one
program built both ways has to write the same text.

| module | state |
|---|---|
| `FileSystem.Path`, `FileSystem` | in |
| `ChildProcess`, `Node`, `Terminal`, `HttpServer` | §SH86 |
| `WebStream`, `WebStream.Log` | not to be written (§SH83, Dnene238) |
| `Terminal.BackendWorker`, `Terminal.Machine`, `Terminal.DocTerminal` | §SH86 |

**`FileSystem.Path`** is node's `path.posix` and `path.win32` written in Geng,
from the source of the node in use, since `Os.Path` is another type and keeps
other rules. Every string of one to four of 17 pieces, separators, dots, drives,
devices and names among them, is read and written the same in both formats:
88,740 strings.

**`FileSystem`** has what the command line uses of node's, over `Os.File`,
`Os.Directory` and `Os.Env`. The command line prints a failure's text in 73
places, so the text is node's: `ENOENT: no such file or directory, open 'x'`.
`Os.Error` keeps the system's words for an error and not its number, so
`Host.Failure` finds the number by the words, asking `strerror` for each, and
has libuv's name and words for it. The call in the text is the one node makes,
which is why a missing file is `open`'s and a full disk is `write`'s, and why
`realPath` names the first part of the path that is not there.

`access`, and giving a copy its file's mode, are C functions of the native
host's own (`compiler/native/Ext/linux/geng_host.c`), since `os` has neither.
They are for Linux; Windows has none yet.

`Files.geng` runs 132 steps, done and refused, in a directory with links, a
broken link, a loop, and a file and a directory its user may not open. All 132
answers are node's.

`watchRecursive` keeps a watcher for each directory, since `os` watches one at
a time, and a process that reads them all. `Watching.geng` makes 23 changes and
compares what each is told as. One thing differs and is left so: when a
directory is removed or renamed, node also tells of the files that were in it,
and of the directory as if it were inside itself. The native host tells of the
directory. The preview, the one user, rebuilds on either.

What `metadata` answers is less than node's: the kind, the size, and when it
was read and changed, and a pipe or a socket is a `Device`. The command line
reads no more.

**Found on the way.**

- node 22.24.0's `fs.mkdir`, made recursive under `/proc` (`/proc/x/y`), never
  answered: it held a processor for four minutes until it was stopped. The step
  is left out of `Files.geng`.
- The builder compiles an application's C from `src/Ext` beside its
  `geng.toml`, and not from its other source directories, whose JavaScript it
  does find; the link then fails on the missing functions. Stage 0 has this
  too, so the native build's manifest has to have its C there, and the tests'
  has a link.

## SH83 · `WebStream` is left behind, and gzip is surveyed (2026-12-27, on nene)

§SH80 had the native host supply a `WebStream`. It is the web's Streams API,
which the command line uses only because node's programs are handed their
output and their children's pipes as such streams. Nothing native wants one.

**Dnene238.** The command line stops using `WebStream`:

- its output goes through `core`'s `Console.write` and `Console.writeErr`,
  which every target has, in place of `WebStream.Log`;
- gzip becomes a standard package, `compression`, written in Geng, a function
  from bytes to bytes on every target;
- standard input and children's pipes are a small module of the command line's
  own, one for each host, as `Terminal.Machine` is (§SH81).

**What gzip is used for** is less than was thought when that was decided. The
command line unpacks one thing, the collector's C that a native build carries
(D627), and packs nothing. `compiler-node`'s `loadFromStream` and
`saveToStream`, which read and write a package as gzip, are called by nothing
in this repository, the vendored packages or puritty, so they are to be removed
and not given bytes in place of streams.

**An unpacker in Geng is fast enough.** A prototype, inflate and gzip's checks
with a limit on what it makes, unpacks the collector's C and a file of 20 MB
to the bytes zlib does. Built with `--optimize`, one run, the program's own
clock:

| | packed | unpacked | native | node | node's zlib |
|---|---:|---:|---:|---:|---:|
| the collector's C | 413,909 | 1,669,451 | 9 ms | 47 ms, then 31 ms | 2 to 3 ms |
| the standard packages' source, repeated to 20 MB | 4,737,531 | 20,000,000 | 110 ms | 507 ms | 27 ms |

A native build of the smallest program runs clang on that same C, so 9 ms is
nothing beside it. zlib's speed would cost every program that unpacks a C
library to link, and a browser, whose own gzip is only asynchronous, another
way in. The prototype has not been given damaged input yet; the package's tests
have to.

Its loop is one function, since the first version's two, each ending in a call
of the other, ran natively and overflowed node's stack (D479).

## SH84 · `compression`, a standard package (2026-12-27, on nene)

**Dnene239**, Gilbert's: the package packs as well as unpacks, though the
command line only unpacks, since a package that does half is one somebody has
to remember to finish.

`Compression` has `gzip`, `zlib` and `deflate`, each from bytes to bytes, and
`gunzip`, `unzlib` and `inflate`, which take the most bytes they may make and
answer an `Error`: `WrongFormat`, `CutShort`, `Damaged` with where and why,
`WrongChecksum` or `TooLarge`. The limit is not optional: deflate packs up to
a thousand to one, so a program that unpacks what it is sent has to say what it
is ready to hold. It is Geng throughout, `runtime = "any"`, and the bytes it
packs are the same on every target.

**Packing** looks for copies as zlib's level 6 does: chains of the places with
the same three bytes, at most 128 of them, and a copy put off where the next
byte begins a longer one. A block is 16,384 tokens, and is written with its own
codes, the fixed ones or stored, whichever is shortest. There is no level to
choose; nothing has asked for one.

**Unpacking** refuses what zlib refuses. `gunzip` takes several gzips one after
another, and zeros after the last, as the `gzip` program does, and refuses
anything else there, which node's zlib ignores.

**Held to zlib** by `std/compression/tests/zlib/run.py`, a suite of the
`suites` gate (`compression-zlib`), with Python's zlib as the judge: 25,625
questions a seed, on node and natively. What is packed here has to unpack
there; what zlib packs, at random levels, strategies and memory sizes, has to
unpack here, within the exact limit and not within one byte less; and of 20,000
pieces of data damaged, cut or made up, the two have to accept the same, make
the same bytes of it, and agree which are only cut short. Seeds 1 to 5 have
none wrong. The first run had 18 of 25,625 wrong, each data that was cut short
and was called damaged, by bits past its end; none was accepted or refused
wrongly. What is packed is 1.0002 of zlib's size over these.

The package's own 59 tests run on node, natively and on the BEAM.

| 20 MB of Geng source | native | node | zlib, level 6 |
|---|---:|---:|---:|
| `gzip` | 0.82 s, 4,735,265 bytes | 1.86 s, the same | 0.34 s, 4,737,519 bytes |
| `gunzip` | 0.11 s | 0.52 s | not timed again (§SH83) |

One run of each, the whole program with its reading and writing.

**Used** for the collector's C in `Terminal.Native`, in place of `WebStream`.
`compiler-node`'s `loadFromStream`, `saveToStream` and `LoadFromStreamError`
are gone, with the JSON only they read and wrote. Stage 0's standard library
has no `compression`, so stage 1 is built with the package's sources as a
source directory (`compiler/scripts/stage1.sh`).

**`Console` on node ended a program whose reader went away.** Found by asking
what the command line's output would do on `Console` (Dnene238): `program |
head -1` wrote a stack trace and ended with 1, since node ends a program whose
stream has an error and no listener. `Node.getEnvironment` gives the streams
one, which is why the command line never did. `Console` gives them one of its
own now, held by the `node-console` suite. Natively such a program is ended by
`SIGPIPE`, quietly, as Unix's own are (m3-os.md).

## SH85 · What the command line writes and reads (2026-12-27, on nene)

The first of Dnene238's changes to the command line itself. Its modules no
longer hold streams for its output and its questions, so they need no
`WebStream` for them, and native has none to give.

`Terminal.Output` (`compiler/src`) is where a command writes: `Stdout`,
`Stderr` or `Nowhere`, by `core`'s `Console`. `Nowhere` is for a step whose
words are not the command's to show, such as resolving packages for
`geng run`; a stream that dropped what it was given was made for that before.
`Terminal.Input` is what a question reads: `Input.none`, or the standard
input. It is node's over `WebStream` (`compiler/node`), and native will have
its own of the same name.

What the Haskell binary writes reaches the command line as bytes, in chunks
that can end inside a character, and `Console` takes text. `Output.relay`
writes what is whole and answers the rest, for the next chunk to complete.

**A write that fails is ignored**, where the streams answered an error that
most callers dropped. The relay did not: with its reader gone it said that
something went wrong with the backend. It now goes on, and the exit status is
the build's.

**Checked against the command line from before**, output, errors, exit status
and files: 35 runs of 24 commands, some on a pseudo-terminal, with a report
of 60,000 bytes in Korean and emoji; `geng help` in three forms, and with a
reader that closed early; and the binary's relay on 53 programs of
`corpus/refine` and 8 of `corpus/accept`, each a third time with the binary's
output passed on five bytes at a time, which splits characters and the staged
line. None differed.

What still holds streams is `Main`'s talk with the binary, which goes with the
Haskell (P5 step 5), and `geng doc --browse`, which hands node's standard input
to the terminal packages.

## SH86 · The command line is a native program (2026-12-27, on nene)

`compiler/native/geng.toml` builds the whole of `geng` natively. It has the
command line's own sources (`compiler/src`, `compiler/cli`, `compiler/browse`),
`std/compiler-node`'s as a source directory, since its manifest says
`runtime = "node"`, and `compiler/native/src` in place of what only node's
build has. An application's C is compiled only from `src/Ext` beside its
manifest (§SH82), so §SH82's modules moved from `compiler/native` to there.

| | natively |
|---|---|
| `ChildProcess` | `Os.Process`, which has nearly its shape; no shell and no pipes to a running child |
| `Node` | `Os.Env`; the first two arguments are the executable, where node has itself and the script |
| `Terminal`, `Terminal.DocTerminal` | `Os.Terminal`, `TermUi.Os` |
| `Terminal.Input` | standard input's handle |
| `Terminal.Machine` | also how the program starts itself again, which a workspace's root does for each member |
| `HttpServer`, `HttpServer.Response` | a small server on `Os.Net` for `geng package preview` (Dnene237): `GET` and `HEAD`, one request to a connection |
| `Terminal.BackendWorker` | the request is served in this program |
| `Terminal.Binary` | a report that there is no Haskell here |

**`Terminal.BackendWorker` needs no thread**, since a native `main` has the
stack of 1 GiB that node's worker was for (Dnene203). The modules that make a
request cannot name the function that serves it, which is made of all of them.
So the request goes into a source that C holds, as it goes through one held in
JavaScript under `geng simulate` (§SM23).

**`Terminal.Binary`** is `Main`'s talk with the Haskell binary, moved out of
it. It was all that read a running child's output, and only node's build does
it, for `GENG_FRONT=binary`. It goes in step 5.

**`compiler/browse` is two directories now.** `DocBrowse` is any host's, and
node's way to run it is in `compiler/browse-node`.

**`geng doc` and `geng help --llm` still started the Haskell binary**, when
they had no answer kept, whatever front end was asked for. §SH80 said that
nothing did. They ask the front end in Geng now. 22 questions, six outside a
project and one each in `compiler/` and `std/core`, answer the same as with the
binary; the other 14, in standard packages, are refused in the same words.

### Held to node's

`compiler/host-tests/run.py` has two more programs. `Children` runs and starts
programs in 31 ways: statuses, signals, limits of time and output,
directories, variables, and each way one does not start. `Serving` is asked ten
requests, whole and in pieces, beside a client that says nothing and one that
goes away. Both write the same on node and natively. Two differences are kept
out of them:

- a script with no `#!` line is refused, `ENOEXEC`, where node's library gives
  it to `/bin/sh`;
- a program that `run` starts has an empty standard input, where node's is a
  pipe that never ends.

The two command lines were then given 33 runs of 25 commands, some on a
pseudo-terminal. Output, errors, exit status and the bytes of every file were
the same.

### Measured

`geng make` of `compiler/` itself, each host on its own copy of the tree with
its own cache, one run each:

| | cold | nothing changed | peak memory |
|---|---:|---:|---:|
| on node | 141.6 s | 81.5 s | 6.5 GB; 7.1 GB |
| natively | 37.5 s | 19.5 s | 4.1 GB; 3.8 GB |

Both write the same 16,670,070 bytes. §SH80's sum was 32 s and 22 s.
`geng --version` takes 2 ms, where node's takes 170. The nursery is the
runtime's 4 MiB.

**It builds itself.** The executable node's build makes, the one that makes,
and the one that makes in turn are the same 25,218,384 bytes. Node takes 580 s
for it and 8.8 GB was its peak for less (§SH80); the native compiler takes 195
and 205 s, about half of it clang on the one C file (§SH87), and 7.9 and 8.8
GB.

## SH87 · Where a native build's time goes (2026-12-27, on nene)

The native compiler building itself took 186 s (one run). clang on `program.c`
was 91 of them, on one core. The file is 193.5 MB, 3.2 million lines. Would
writing less of it help?

### The C

Not much. 83.0 MB of it is `#line`, 74.4 of them the line before's again.
Without any, `.text` is byte for byte the same and clang parses 0.4 s sooner.
Shorter names gained nothing either. What clang's time follows is the code:
13.4 MB of it, from 229,000 lines of Geng.

Each candidate was then left out whole, declared and not defined, which is
the most that writing less of it could save. The machine was busy, and the
whole file took 119 s beside them:

| left out | machine code | clang, less |
|---|---:|---:|
| partial applications' makers and callers, 10,502 | 1.1 MB | 12 s |
| the front end's reports and its errors' `show`, 550 | 1.3 MB | 10 s |
| five tables a `when` or a literal builds when first asked | 0.5 MB | 6 s |

Specialized copies are 9% of the code. None of these is begun.

`#line` in every build was D511's, so that `perf` and `addr2line` need no
rebuild. They do need one: without `--debug-info` the executable has no
`.debug_line`, and `addr2line` answers `program.c:?`.

### `InPlace`

Of the time outside clang, `Geng.Pass.InPlace` was 79%. Its appends' walk ran
whole twice: once to choose the copies at a loop's entry (D1059), and again
from the start over the program with the copies in it. Almost every walk of
the second was the first's again.

A walk reads its definition, its own parameters' facts and its callees'
(`knownCall`), and nothing else a round changes. So the first run keeps its
rounds, and round *n* of the second takes a definition's walk from round *n*
of the first where the definition is the same and those facts are equal.
Only the definitions that call a copied function are rewritten, and the rest
are not made ready to walk again. `answersBy`, which read every body in every
round, now reads again only those that name a function whose answer the last
round changed.

With clang left out and the front end's cache warm, the compiler building
itself takes 66 s where it took 94. The C is the same, all 193,699,333 bytes.

### The C in parts

`program.c` was cut into 8 parts by a script, compiled at once and linked,
to see what the backend could do. Every type, declaration and small function
goes in a header each part includes, and each larger function in one part.
The program timed is the compiler building itself, clang left out, warm, the
second and third of three rounds:

| | clang and link | the program, CPU |
|---|---:|---:|
| one file | 91 s | 67.5, 68.1 s |
| 8 parts, functions under 2,500 bytes of C in each | 24 s | 71.2, 71.4 s |
| 8 parts, under 700 | 18 s | 72.7, 72.6 s |
| `llvm-split`, 8 parts | 24 s | 99.6 s |

So parts cost the program 5% or 7%. `llvm-split`'s cost about half as much
again, since a helper is in one part and called from the others.

**`geng_prim.h` holds one counter that must be the program's only one**:
`owners`, which numbers each `Dict` edited in place. With one in each part,
two dictionaries had the same number and one wrote in the other's nodes: the
700-byte compiler refused a valid module. The 2,500-byte one wrote the right
C all the same, so a right answer alone would not have shown it. Parts in the
backend need that counter in `geng.c` first, and a gate that runs the corpus
in parts. Today's builds include the header once and are not affected.

Gilbert took them as an option, off by default (§SH88).

## SH88 · The C in parts, an option (2026-12-27, on nene)

### Dnene240 · `GENG_C_PARTS=8` compiles a native program's C in eight parts

Off unless it is set: a program is worth more fast than built soon, and one
file is the faster program. It is for a large program's builds while it is
worked on, this compiler's first. It is a variable beside `GENG_CC` and
`GENG_CFLAGS`, since it is the build's and not the program's, and works for an
executable, a library and a build with C++.

There is still one `program.c`. With parts, a function whose C is 2,500
characters or more, and every top-level value, is declared without `static`,
hidden, and defined between `#if GENG_PART == n` and `#endif`; the functions
come in the order they did, cut into parts of about one size. All else, the
literals, the structs, the makers and the small functions, is in every part,
so the C compiler inlines it as it did. The build compiles the file once for
each part with `-DGENG_PART=n`, all at once, and links. `compile.sh` of a
`--debug-info` build does them in turn. `GENG_C_PARTS=N:SIZE` gives another
size than 2,500. Without the variable the C is byte for byte what the backend
wrote before.

The count of a `Dict`'s owners (§SH87) is `geng_owners`, in `geng.c`.

**What holds it**: the corpus target `geng-c-parts`, `GENG_C_PARTS=3:0`, every
function in one part alone, under `geng-c`'s sanitizer and warnings; and
`accept/dict-owners-apart`, which fails there with a count in each part
(tried: the first `Dict` answers 400 for 40) and passes everywhere else.

The compiler building itself, front end warm, one run each, and then each
result doing the same work with clang left out, two runs each:

| | the build | the program, CPU |
|---|---:|---:|
| one file | 159.6 s | 67.4, 67.1 s |
| `GENG_C_PARTS=8` | 88.0 s | 68.0, 68.8 s |

So the program is 2% slower, where §SH87's script made it 5%: there each
literal and static closure was in one part, and here each part has its own.
The executable is 27.6 MB, and 25.3 in one. Both write the same C.

Tried once, and held by no gate: five of the corpus's cases about `Dict` in
three parts for Windows, under Wine, and the same five as libraries
(`harness/embed.py`), all right.

## SH89 · The native geng is the checkout's (2026-12-27, on nene)

§SH80's step 3, for a checkout. What an install and the tarballs have is the
next section's.

### Dnene241 · `compiler/app` is a program, and everything runs it as one

`compiler/app` is the native build, and `compiler/app-node` is node's.
Everything here said `node compiler/app`, in about 110 places; now they run
`compiler/app`, which was always executable and names node in its first line,
so the same line runs either kind. puritty, the saloon, Oh No! Type! and the two
packages in `vendor/gilramir` are changed the same way. The three applications
build and pass their tests with the released 0.1.0 too, by `apps.sh` as it
was before §SH90.

What compares the front end in Geng with the one in Haskell runs `app-node`,
since only node's build can start the Haskell (§SH86): `bench/front`, `solve`,
`passes`, `build` and `js`, the command `scaling` keeps, and the check of
`bootstrap.js` in `resolve`. It goes in step 5.

### Dnene242 · The last build's `app` makes the next, and stage 0 the first

`build_front_end.sh` always began with stage 0, the released compiler, which
runs on node. Node takes 369 s and 9.3 GB to make the native program, cold,
where the native program takes 107 s to make itself. So the script begins with the
`app` that is there, and with stage 0 when there is none or when told to
(`--stage0`), which is the way out of an `app` that is itself broken. It does
not go to stage 0 by itself after a failure: most failures are the sources',
and would then be told twice, minutes apart.

The new program builds itself and the two have to be the same bytes. They are
not when the backend, a pass or the runtime changed since the last build; the
second then takes the first's place and is asked once more. Node's build is
made beside it. The native program's C is compiled in eight parts (§SH88).

| `build_front_end.sh` | |
|---|---:|
| from stage 0 | 494.7 s |
| from the `app` there | 211.5 s |

It leaves the same two files both ways, and node's is the one the old script
made, byte for byte.

**The `stage0` gate holds what the script no longer does each time**: that the
released compiler still leads here. It builds stage 1 with stage 0, the native
program and node's with stage 1, and both again with the native one, all cold.
Each has to come out the same bytes.

### The checks that assumed node

Given to the gates as `compiler/app` before this, §SH86's program failed two
checks. `resolve`'s of `bootstrap.js` now asks `app-node`, and `docs`' of a changed compiler
was at fault only for the script that stood in for the program. The `native`
gate runs `compiler/host-tests/run.py`: the native host's modules against
node's, five programs.

### What `scaling` said of §SH87

The gate was not among the ones run for §SH87's change to `InPlace`, and has
one new flag: the bytes the native passes allocate for lambdas nested n deep
grow by 6.17 and 9.50 for each fourfold n, over the bound of 6. They grew by
5.72 and 8.81 before, as the passes for JavaScript do (Dnene231). What
changed is the rest: at n = 2 the passes allocate 7.64 GB where they did 10.60,
and at 1,024, 8.80 GB where they did 11.85. What the nesting itself adds
is less too, 1,159 MB for 1,252. It is recorded with the others of Dnene231.

## SH90 · The tarballs (2026-12-27, on nene)

### The source tarball carries the compiler's C (Dnene233)

`release/src-tarball.py` has `compiler/app` compile the sources that are in
the tarball, stops it at the C compiler, and keeps what it would have
compiled as `compiler/c/`: `program.c`, the runtime and the collector, without
the `#line`s, and `compile.sh`, the two commands `geng make` was about to
run. `build.sh` runs that, has the program it makes build the compiler from
the sources in `compiler/native`, and refuses the two unless they are the same
bytes. So the C cannot be another tree's: a wrong one builds something, but
not itself.

A C compiler is all it needs. GHC, cabal, `hackage/`'s 47 packages and Node are
no longer asked for, and Node only runs what `check` builds for it.

| | |
|---|---:|
| the source tarball | 26.1 MB |
| of it, the compiler's C: as text; under gzip | 110.8 MB; 9.2 MB |
| `build.sh` with clang | 276 s |
| `build.sh` with gcc 15.3 | 413 s |
| an install made with clang; with gcc | 27 MB; 24 MB |

### An install is one program

`lib/geng/bin/geng` is in the place of `geng-backend` and `geng.js`, stripped.
`bin/geng` is still the script that sets `GENG_STD` and `GENG_HELP`, since the
program looks for its help beside itself and an install has it one directory
up. It takes 1 ms.

`release/gate.sh` and `release/apps.sh` look for the program; the stand-in
checkout `apps.sh` makes has it as `compiler/app`.

### What went

`compiler/bootstrap.js` (Dgmk100) and `GENG_STAGE0=none` in
`build_front_end.sh` were for a source tarball, and `harness/bootstrap.py`, in
`resolve`, held the first to the front end. `GENG_BOOTSTRAP` stays in the
Haskell until that goes, and nothing sets it but the check in `refine` that it
lets nothing else through.

`internal/passes` had no `LICENSE`, which `scripts/notices.py` refuses a
release for. It has the one the other packages written for Geng have.

### Tried

In the containers, with no network. The AlmaLinux 8 image (glibc 2.28) built
the source tarball with clang and packed the binary one in 290 s: 6.0 MB.
`release/gate.sh` passes on it in all three images, 48 checks and 2 skipped in each; the images are
from before Erlang was put in them, so the BEAM was not tried there, nor
`geng profile`. `release/apps.sh` built puritty, the Story Point Saloon and
Oh No! Type! with it and ran their tests: all passed,
the Windows program among them.

## SH91 · P5 step 4: the last comparisons, and what holds what they held (2026-12-27, on nene)

Dnene234 has the recordings hold the front once the Haskell is gone, with the
comparisons run a last time first and what only they hold given a check.

### The last run

Every comparison there is, from nothing, on `a8a83e2ee`, with puritty at
d0cd1eab. The binary was built after its last source changed. **No difference
in any.**

| comparison | on node, and natively |
|---|---|
| `bench/front`: modules; constraints and solves; resolves; lowerings and interfaces | 1,599; 1,455 each; 1,330; 1,299 each |
| `bench/build`: commands; fingerprints; the project's modules; dependencies' modules; their interfaces | 2,255; 3,836; 1,101; 9,483; 15,307 |
| of those: documentations; builds that recompile what the binary did; what reject cases and refusals print | 309; 1,105; 803 |
| `bench/build/packages`; `diffs`, three new seeds | 214; 120,000 |
| `bench/solve` | 887 modules |
| `bench/passes`, stages on geng-hs, geng-c, geng-beam, the front end, `quad` | 3,575; 4,305; 2,241; 13; 156 |
| the same with every report and census asked for | 3,575 of 3,575 for JavaScript, 4,320 of 4,320 for the C backend, 2,250 of 2,250 for the BEAM; `quad` 156 of 156 |
| `bench/js`: files in dev; under `--optimize` | 887; 859 |
| `bench/syntax`; `canonicalize`; `types`; `checks`; `doc`, a new seed | 22,890; 7,490; 3,500; 3,000; 2,000 |

(`bench/passes` has its driver on node alone. Its run with the reports has 24
stages more, a new case's, which is below.) Two of the wording benches do
not finish natively at their default size, which is one array of every value:
clang took over two hours on `syntax`'s before it was stopped, as §SH59
found, and `canonicalize`'s was stopped too. They ran in full on node and with
ten values of each constructor natively.

`packages.py` did not run at first. It borrows `refine.py`'s semver cases,
which run `compiler/app`, and that has been native since §SH89 and cannot start
the binary. `refine.py` starts `app-node` now when `GENG_FRONT=binary`.

### What only they held, and what holds it now

| what | held now by |
|---|---|
| what the builder's own refusals print; color and JSON of any report | the new gate `reports`, 262 projects, each form |
| the wording of errors no reject case reaches | `reports`, 6,240 errors, their values committed |
| `package diff`, `bump` and `validate` of what does not build, may not follow or is answered | `reports`, 38 packages through the command line |
| the passes' reports and censuses | `reports`, six cases; `quad` as before |
| the Core JavaScript's passes write: `inlinematch` runs nowhere else | `core-golden`'s `js/deps.sha256`, a digest a module a case |
| the JavaScript's text and the source maps | `js`, fifteen programs |

The refusals, the packages and the errors were recorded and then run again with
the binary (`reports.py --binary`; the errors' text is the Haskell program's own
output): every one is the same. JavaScript, its passes' Core and the passes'
reports are the Geng side's, on a tree where the comparisons above found no
difference.

Not recorded, and why:

- **Constraints, solves and interfaces as such.** What they decide shows in the
  Core, the errors and the documentation, which are.
- **The fingerprints' values.** Nothing outside a cache reads them; `cache`
  holds that a build recompiles what it must and no more.
- **Every program's JavaScript.** Nearly all of it moves with any change to the
  backend, and nobody reads such a difference. The gates run the programs.
- **Whether a source map points at the right place.** It often does not
  (§SH16), and the Geng backend writes the binary's map on purpose. The check
  comes with the fix, once nothing has to match (`open-items.md`).

A recording says less than a comparison did: it sees a change, and does not
know what is right for something new. The random benches become a fixed set.

### Faults planted

A copy of the tree with faults in it, one for each kind of thing the new checks
are for, and what found each:

| fault | found by |
|---|---|
| a letter dropped from the title of a refusal of the builder's | `reports`, refusals |
| a sentence changed in a syntax report no reject case reaches | `reports`, errors |
| the JSON's end column is the start's | `reports`, refusals |
| underlining written as bold | `reports`, refusals, packages and all four families of errors |
| `validate` takes a version too small for the change | `reports`, packages |
| a word dropped from the inliner's report | `reports`, passes, all six |
| `inlinematch` opens no call for the `case` it decides | `core-golden`, `js/` alone |
| `inlinematch` leaves out `sameBranches` | nothing, until it had a case |
| the source map's columns drift by one a segment | `js`, every map |
| a space more in `while (` | `js` |

The `run` gate's reject cases ran over the first tree, which had all of these
but the underlining, the inliner's report and `inlinematch`'s opening. They
saw none of them: 16 failed, but only because the copy was not a git
repository, which moves a path in their titles.

`sameBranches` is a rule of `docs/m3-js-inline.md` §JI3, a `case` whose branches
are all one expression, and no program of the corpus reached it: every accept
case's Core was the same without it. So the comparison over the corpus did
not hold it either. It has `accept/case-with-equal-branches` now, by which
`js/` finds the fault, and the case's front and JavaScript are the binary's.

All the gates pass on it but `fmt-fuzz`, which was not run, since the syntax
did not change: 22 in 5,405 s beside the last comparison, and `suites` alone
in 321 s. `reports` takes 765 s there.

## SH92 · `main` merged again, and its changes to the Haskell ported (2026-12-28, on nene)

`main` at `0b9e1387c`, 18 commits since §SH79's merge: 0.2.0, the work of
`m4-test-gaps.md`, and `Task.bracket`'s two gaps (Dnene251, Dnene252). It is
merged before the Haskell goes, so that what it changed there could be written
in Geng with the Haskell still here to hold it to.

| what `main` changed | where it is in Geng |
|---|---|
| `Task.bracket` under a kill (`m1b-bracket.md`, Dnene251, Dnene252) | `Geng.Js.Text` |
| the floor a Node program states, 20.12 (Dgmk137) | `Geng.Js.Program` |
| a source map names each position's own module, from its definition's file table (`m4-test-gaps.md` §TG6.3) | `Geng.Js.Expression`'s `origin`, and `Program`'s `insideOf` |
| a mapping with no position is left out, and two modules of one name are told apart by package (§TG6.3) | `Geng.Js.SourceMap` |
| a witness copied into a generic's copy takes the parameter's span (§TG6.3) | `Geng.Pass.Specialize`'s `canonical` |
| `package diff`, `bump` and `validate` compare the instances of hidden types a signature names (§TG6.14, Dgmk138) | `Build.DocsAndHidden` and `Docs.withHiddenInstances` |
| `bump` replaces `geng.toml` whole or not at all | `Terminal.WriteWhole`, which `geng.lock` had already |

0.1.1's fixes had been ported to each branch separately, and were already here.

### What was left behind

- **`compiler/bootstrap.js`**, which §SH90 took out.
- **THE COMPILER BACKEND CRASHED**, the report for a backend a signal ended,
  with its case `corpus/resolve/backend-crash`. There is no backend process to
  crash: the front is in the program. The binary behind `GENG_FRONT=binary`
  gives a signal as its status until it goes. The line about it is out of the
  changelog.

`main`'s new gates ran `node compiler/app`; it is a program here (§SH89), and
they run it as one. `rehearse` makes this branch's two backend recordings again
where `main` has five.

### Held

The binary was built from the merged Haskell, and each comparison run from
nothing against it, on node:

| comparison | the same |
|---|---|
| `bench/js`: link orders, files, in dev; under `--optimize` | 327, 923; 317, 895 |
| `bench/front`: constraints' solves; resolves; lowerings and interfaces | 1,193; 1,069; 1,037 each |
| `bench/build`: dependencies' modules; their interfaces; documentations; later builds; what is refused | 9,214; 15,164; 269; 1,153; 803 |
| `bench/build/packages` | 223 |
| `bench/passes`: stages on geng-hs, geng-c, geng-beam | 3,731; 4,485; 2,349 |

`packages` failed on the three new hidden-type cases at first. The fault was
its driver's: it asked the builder for `DocsNeeded`, as the command line did
before this.

The recordings moved by the version, the new cases and `bracket`'s text, and
the source maps by the positions §TG6.3 is about.

### Gates

Every gate but `fmt-fuzz`, since the syntax did not change, in two parts so that
the ones that measure time or run many processes had the machine to themselves.

- **`run`**: 13,675 case-runs, 11,748 passing, 64 recorded divergences, 1,863
  skipped. **`optimize`**: 1,020, 815 passing, 4 recorded divergences.
- **`core-golden`** 291, **`cache`** 293, **`refine`** 148, **`own`** 35,
  **`proto`** 35, **`resolve`** 36, **`docs`** 92, **`quad`** 12, **`native`** 13,
  **`oracle`** 132 programs, **`embed`** 213 and 8 skipped, **`browser`** 280,
  **`simulation`** 83, **`suites`** 66, **`outputs`** 287 maps and 727 reports;
  `fmt`, `wire`, `beam`, `js` and `reports`.
- **`stage0`**: built from 0.1.0, whose range the 0.2.0 packages do not stop.
- **`rehearse`**: 0.2.7 and 1.2.3, each passing `resolve`, `docs`, `simulation`
  and `cache`.

Three failed the first time. `docs` had `compression` at 0.1.0 in one
expectation. `fmt` found four of `harness/reports/errors`'s sources, there since
§SH91, never formatted. `scaling` had no sizes for `main`'s new
`source/nested-literals` on `native-passes`, a target only this branch has: its
sizes are measured here, and its 7 series pass.

## SH93 · `proofs` merged, and its changes to the Haskell ported (2026-12-28, on nene)

`proofs` at `54f227f9e`, 54 commits (`m4-lemmas.md`, Dbee1 to Dbee38): measures
that call themselves, take several arguments and fold, `@lemma`, `@trusted`,
`@proofBudget`, what a sequence holds, and the refusal of a recursion whose end
the checker cannot show. It is merged before the Haskell goes, for §SH92's
reason: its Haskell is the oracle for the Geng written from it.

Most of it is in `internal/refine` and `internal/sat`, which are Geng already
and merged as text. What it changed in the Haskell is ported:

| what `proofs` changed | where it is in Geng |
|---|---|
| `@trusted`, `@lemma` and `@proofBudget(n)` above a definition; `({} where P)`; a call in a predicate with several arguments, each a term (`Parse.Declaration`, `Module`, `Type`) | `Geng.Front.Parser.Declaration`, `Module`, `Type` |
| their checks (`Canonicalize.Trusted`, `Canonicalize.Lemma`) | `Geng.Front.Canonicalize.Trusted`, `Lemma` |
| a measure's body: recursion, `if`, several arguments, folds (`Canonicalize.Measure`) | `Geng.Front.Canonicalize.Measure` |
| a predicate's sequences, lengths and products of up to four values (`Canonicalize.Type`) | `Geng.Front.Canonicalize.Type` |
| Core's fields 23 to 25 | `Geng.Front.Lower.Module`, `Geng.Core.Pretty` |
| the wording of its errors | `Report.Canonicalize`, `Report.Syntax` and `Parser.Error`, generated from the Haskell again (§SH59, §SH60) |

`Generate.Owing`'s cut of the modules the checker reads has no counterpart: the
builder in Geng gives the checker the modules whole.

### What it found

- **A native build of the merged compiler did not finish.** `proofs` had not
  met it, never having built the compiler natively. The appends pass stopped in
  `Geng.Core.Wire.toWire`, which ended in one chain of `Result.andThen`: 10
  walks took 0.10 s with its 8 steps, and with the 11 that three new fields
  made, it passed 10 GB. `toWire` is four functions now. The pass is as it was,
  and `open-items.md` has it.
- **`compression` was refused.** `proofs` learns more of `Deflate.search`'s
  loop, enough to ask about two sums that had not been judged, `place + had` and
  `i + had`, and to refute them at the end of a 2 GB input. They were masked
  after the sum, so nothing was wrong at run time. The byte is read only where
  it is inside now, and nothing is masked. Its 59 tests and 25,625 questions put
  to zlib pass.
- **Four comparisons had been reading an old library.** `bench/syntax`,
  `canonicalize`, `types` and `checks` named the Haskell library
  `gren-0.1.0`, which a tree built before 0.2.0 still had. The version is read
  from `gren.cabal` now.
- **Four reject cases moved.** Three pin errors whose rule changed, and
  `canonicalize-refinement-nonlinear` multiplies five values, since three are
  allowed.
- **The native compiler could follow text as a pointer.** `geng-hs-mono` failed
  one case, `string-front-built-reads`, asking for 891 PB, and passed it when
  run again alone. It was not chance: with the case built in a workspace after
  each of the 541 that `geng-hs-mono` runs, it failed after six of them, with
  the same size each time. `geng_host.c`'s `cpath`, which copies a path for a
  C call, gave its text the header of a `geng_bytes` in place of raw text's
  (since §SH82's port of node's file calls, not `proofs`). A minor collection
  inside such a call, with the path still on the stack, read the path's
  characters, and what came after them, as the struct's pointers. It is
  `GENG_HEADER_RAW` now, as `os` has it. The stress build (`geng-c-gc`) refuses
  a `BYTES` object too small to be one.
- **Stage 0 could not build the merged compiler.** `std/format` reads the
  syntax tree's `lemma`, `trusted` and `proofBudget`, and Geng 0.1.0 compiles
  it against its own `compiler` package, which has none of them. A module of
  stage 1's own cannot stand in for the package's, since 0.1.0 has only
  `core`'s modules give way. `stage1.sh` writes copies of `src/`,
  `std/format`'s sources and `std/compiler`'s tree and parser, where
  `Compiler.Ast` and `Compiler.Parse` are `Stage1.Ast` and `Stage1.Parse`. No
  package of `internal/` takes or gives their types. The copies go when 0.2.0
  is stage 0.

- **`std/ansi` and puritty's core were refused.** Four suites build them, and
  no gate `proofs` ran did. `Ansi.Style.write` added a code's parameters to the
  sequence's before comparing the sum: it compares first, and `parameters`
  stops counting past the most a sequence takes. In puritty, five recursions
  promise something of their result and were not seen to end, and four sums of
  its core and seven of its application could wrap for all their types said.
  Where the bound was a record's field it is a parameter now, and `pushHistory`
  takes a row at each call. The fixes are in puritty (`vt-core.md` §VC88) and
  build with Geng 0.1.1 as well.
- **The difference of two integers is a quantity for up to eight `Int`
  parameters, not six.** puritty's `decodeRun` has seven, with nothing to drop
  but at a cost in the loop that writes every plain character. `termination`
  has a loop with eight, which ends, and one with nine, which is refused.
- **A record nested n deep is flagged on `front`.** Four times the depth takes
  6.2 and 6.5 times the instructions, where it took 6.5 and 5.5, the bound being
  6 at both steps. It is less work than before at each size (738 and 747 million
  at 256, 1,258 and 1,380 at 1,024, 4,679 and 4,761 at 4,096), and it was never
  linear. The same three counts came back in three runs of each. It has its row
  in `expected.tsv`, and stays open: the cause was not traced.

### Kept for when the Haskell is gone

The binary's canonicalize errors are pinned for 28 more reject cases, `proofs`'
own and those that had none. `harness/reports/errors` has 17 constructors of
canonicalize's more and 5 of the parser's, their values taken from the random
ones both compilers printed alike.

### Held

The binary was built from the merged Haskell, and each comparison run from
nothing against it, on node:

| comparison | the same |
|---|---|
| `bench/syntax`: values, over 332 constructors | 19,920 |
| `bench/canonicalize`: values, over 121 constructors | 7,260 |
| `bench/checks`: values, over 15 constructors | 3,000 |
| `bench/js`: link orders, files, in dev; under `--optimize` | 327, 923; 317, 895 |
| `bench/front`: modules; constraints; solves; resolves; lowerings and interfaces | 1,355; 1,199; 1,199; 1,075; 1,042 each |
| `bench/build`: dependencies' modules; their interfaces; documentations; later builds; what is refused | 9,209; 15,263; 269; 1,153; 800 |
| `bench/build/packages` | 223 |
| `bench/passes`: stages on geng-hs, geng-c, geng-beam | 3,731; 4,485; 2,349 |

`bench/types` holds too. `bench/doc` was not run, since `proofs` does not touch
what it compares.

### Gates

Every gate on the final tree, but `fmt-fuzz`, which passed before the checker's
limit and `std/ansi` changed; nothing since moved the syntax.

- **`run`**: 12,993 case-runs, 11,169 passing, 62 recorded divergences, 1,762
  skipped. **`optimize`**: 1,020, 815 passing, 4 recorded divergences.
- **`core-golden`** 291, **`cache`** 293, **`refine`** 175, **`own`** 35,
  **`proto`** 35, **`resolve`** 36, **`docs`** 92, **`quad`** 12, **`native`** 14,
  **`oracle`** 159 programs and 20,153 questions, **`embed`** 213 and 8 skipped,
  **`simulation`** 83, **`suites`** 66, **`outputs`** 287 maps and 743 reports,
  **`scaling`** 1,045 series; `fmt`, `wire`, `beam`, `js` and `reports`.
- **`stage0`**: built from 0.1.0. **`rehearse`**: 0.2.7 and 1.2.3.
- **`browser`**: 280. With 24 other gates beside it, `navigation-no-links`
  failed once in WebKit; it passed 12 of 12 when repeated, and in a run of the
  whole gate alone.

`scaling` failed once for the merge's own fault, a name `main` had renamed, and
once for the nested record above.

## SH94 · The Haskell is removed (2026-12-29, on nene)

P5's step 5, and the last of P5. Dnene235's conditions are met: native has been
the default for full runs of the gates (§SH91 to §SH93) and has built puritty
and the saloon. The tag **`haskell-last`** is on `f762cde40`, the last commit
that has the Haskell compiler and everything that compared with it.

### What went

- **The compiler in Haskell:** `compiler/compiler`, `builder`, `terminal` and
  `tests`, `gren.cabal`, `cabal.project` and the two scripts that built it,
  102,613 lines in 243 files. GHC, cabal and ormolu are out of the devbox and
  the release's containers. Building Geng takes the pinned release, or an
  `app` that is there, and node for the command line's second host.
- **What talked to it.** `geng` started the binary, read what it said and passed
  work between its runs in environment variables. That is gone, with
  `geng paths --backend`, `Compiler.Paths.backendBinary` in `compiler-node`,
  and 21 variables (`environment-variables.md` §EV11).
- **What compared with it:** ten benches (`bench/front`, `solve`, `passes`,
  `syntax`, `canonicalize`, `types`, `checks`, `doc`, `build` and all of
  `bench/js` but its source map check), `bench/refine-build`, the generators
  that wrote the reports from the Haskell's (`scripts/front-reports.py`,
  `front-syntax-errors.py`), and the solver's constraint dump with its schema,
  its reader and its printer. The sources the generators wrote are sources now
  and are edited by hand, so their headers no longer say not to.
- **What only read its source.** `harness/predicate_grammar.py` held four copies
  of the predicates' grammar together, one of them the Haskell's; it holds the
  front end's two and the formatter's. `tools/check-keywords.py` reads the
  front's parser. `scripts/unicode-tables.py` writes one file fewer.

Comments that say what a module was ported from stay. They name files the tag
has. Records under `bench/` of past measurements still name the binary where
they used a prototype of it.

### What held something no other check did

- **The Core lint, and the table of primitives.** The Haskell's own suite
  tested the lint on Core no program makes, and pinned the primitives' codes.
  Geng's lint is a different program and was only seen passing.
  `internal/passes/tests` has the 24 lint tests ported, and pins the code, name
  and arity of all 240 primitives, which the wire format depends on. It is in
  `suites`: 27 tests.
- **Two reports.** `import-ambiguous-default` and `import-ambiguous-package`
  name the project's directory, so `run` does not hold their text, and
  `bench/build` did. `reports` records both now.
- **Licenses.** The removed files' notices went, 40 Haskell packages', GMP's and
  libstdc++'s. But the port contains translations of `containers`,
  `prettyprinter`, `edit-distance` and parts of GHC's `base`, which were
  noticed only as dependencies. `THIRD-PARTY-NOTICES.md` has a table for them.
- **`wire`** has one reader of its own and the compiler's (Dnene236). A probe
  whose build wrote no Core was passed over, since the Haskell reader had met
  it; it is a failure now.

`semver/leftover-handoffs` and the `bootstrap` step of `refine` went with the
variables they planted. `js` is its recordings alone.

`scaling` counts the front in a driver of its own, which was handed what the
command line gave the binary. `GENG_DUMP_COMMAND` writes that to a file.

`harness/run.py`'s target is still called `geng-hs`. The name is in 742
files of the corpus, and renaming it would say nothing new.

### The build and the gates

`devbox run build` takes 3 min 42 s, and the compiler builds itself byte for
byte. `compiler/app` is 28,464,880 bytes and `app-node` 17,333,397.

Every gate but `fmt-fuzz` passes; no syntax changed. The first full run (25
gates in 3,803 s) failed four:

- **`scaling`** still named `compiler/geng` among what its driver is made of,
  and **`reports`** passed an argument its function no longer takes. Both were
  the port's.
- **`wire`** failed all four probes: the new check looked for `LetOrder.corepb`
  where the dump is `app.LetOrder.corepb`. The probes had been read all along.
- **`simulation`** searches by the clock, and beside the other gates got through
  697 of 729 paths. The two checks that ask for every path have 60 s, not 6.

Run again, all four pass: `wire` on 1,433 modules, `reports` with 272 refusals,
38 packages, 6 passes and 6,415 errors as recorded, and `scaling` with 1,691
counts and no failure, after one run with a reading nothing repeats
(`m3-scaling.md` §SG16). No recording changed but the two that are new and
the text around `wire`'s coverage.

## SH95 · One copy of each record alias in the node types (2026-12-29, on gmktec7)

A cold `geng report proofs` of puritty needed 17 to 21 GB. The checker was
blamed first, and wrongly: letting go of what its trial walk learned, a
definition at a time, left the live heap as it was. Sampling the process's
stack every four seconds, under a debugger, showed where the memory was made.
It grew from 4 GB to 10 in `Solve.Names.toNodeTypes` and to 13 in lowering,
before the checker began, and the checker added about one.

**The cause.** `toNodeTypes` writes the type of each expression, for the front
(`CanType`) and for Core, and keeps what each variable came out as (`memo`).
But a variable is one use's. A call of a function on puritty's tmux `State`
instantiates its signature, with variables of its own, so the memo never saw
two calls as on one type, and each wrote the record's 100 fields out again,
twice, and the types in them.

**The fix.** An alias without arguments that comes out as it did before is the
one there was, and the copy is garbage at once (`aliasOnce`). It is found by
the alias's name and the id of its Core type (§SH26), which is one for equal
types. The name alone would be faster and is wrong: a record keeps which
refined alias it came from (`Closure`, Dnene68), and two uses of one alias may
differ in it. Sharing by name could then give one alias's invariant to
another's values. What a `CanType` says beyond its Core type, the names of the
aliases in it, is the declaration's.

**Measured.** Puritty's `app/linux`, without its workspace packages, from an
empty cache, natively, the same report byte for byte:

| | live, at most | process, at most | wall |
|---|---|---|---|
| before | 7.5 GB | 17.9 GB | 122 s |
| after | 2.8 GB | 7.9 GB | 113 s |
| before, `GC_FREE_SPACE_DIVISOR=3` | 7.5 GB | 14.7 GB | 140 s |
| after, the same | 2.7 GB | 5.6 GB | 123 s |

The whole of puritty with its packages, cold, peaks at 6.2 GB, in 262 s
beside another run. The collector's divisor stays 1 (D520): the memory it
traded for time was large only because what was live was.

No gate holds a process's memory. What this may not change, the types, is held
by `core-golden`, by `stage0`'s stage 3 being stage 2, and by the reports.

## SH96 · The compiler as the program under test: `self` (2026-12-29, on gmktec7)

The gates look at what the compiler answers. Two faults this week were in the
compiler as a program (the checker's loop sums, §WR105, and the solver's
memory, §SH95), and no gate would have shown the second at all. No
record says the proofs report was ever run on the compiler either.

**What the reports say of it.** `geng report proofs` on `compiler/native`
(135 s, 0.9 GB): 279 checks hold, 87 fallbacks never run, 3,864 can, 163 open.
`geng report overflow`: 24 results do not fit.

- **Four sort keys packed two numbers into one.** `meants` and
  `Nitpick.order` sorted reports by `row * 65536 + column`, which wraps at
  row 32,768: of two numbers out of range, at lines 6 and 40,010, the second
  was reported first. `Recursion.strongest` and `Check.nub`'s lends packed
  theirs alike. All four sort by an array of the two now;
  `harness/reports/refusals/late-lines.txt` holds the order, and the compiler
  before it fails that.
- **The 163** were listed and judged by definition and sum, not each read. By
  those, most count or index characters, bytes or nodes, and wrap only at two
  thousand million of them. The code was read for the ones that take a value
  from a program or a file by an escape's digits, a wire index, a varint's
  size or a printed float's exponent: each is capped or tested before it can
  matter. `\u{100000041}`, `0x100000001` and `1.0e4294967297` were put to the
  compiler, which refuses the first two and makes the last Infinity. None is
  rewritten.

**Dgmk145 · `./harness/self.py` holds the compiler to its own reports, to
limits, and to itself built to catch faults.**

- **`proofs`**: what is open, and each result that does not fit, held to
  `harness/self/open.txt` and `overflow.txt`, a line each, by definition and
  without rows. A new line fails. The fallbacks that can run are not listed:
  there are thousands, and each is a `Nothing` somebody handles.
- **`limits`**: CPU time and peak memory on nine shapes of large program, each
  at a size and at four times it, and on `report overflow` of itself. A run
  fails at 1.3 times the memory recorded, at 2.5 times the CPU time, or when
  four times the size takes more than eight times as long. `record-uses` is
  §SH95's fault: at 400 functions the compiler before it peaked at 3,161 MB
  and this one at 1,609 MB. A first shape, a chain of calls in one definition,
  showed no difference between the two and was replaced.
- **`ubsan`** and **`gc`**, the gate `self-faults`: the compiler built under
  UBSan, and with `GENG_GC_STRESS`, each building 80 accept cases and 40
  reject ones as the plain compiler does, byte for byte. At the corpus's 1,000
  allocations between collections the compiler did not finish 24 of 25 cases
  in 50 s; it is 1,000,000 here, the nursery every 250,000. UBSan's compiler
  also gave the same overflow report of the compiler itself.

`self` is in the commit tier of any change to the compiler; `self-faults`,
which builds the compiler twice, is the C runtime's and the nightly run's.

## SH97 · Random programs every night: `fuzz` (2026-12-29, on gmktec7)

**Dgmk146 · `./harness/fuzz.py` puts random programs to the compiler, new ones
each day, five minutes a part.** The seed is the date, and is printed; a
failure is written out whole and is to be kept as a case with its fix.

- **`damage`**: corpus sources with tokens taken out, moved and made up. The
  answer is a report or a program, never a signal, a hang or silence; and one
  in eight is put to `app-node` too, which must say and write the same.
- **`edits`**: a program of several modules edited eight times over, each time
  built from the cache the last build left and from none, held to the same
  words and bytes. `cache` holds each case's second build; this holds the
  builds after a refusal, an undone edit or a changed interface.
- **`sound`**: 40 functions a module with refined results, over arithmetic,
  tests and loops. The predicates are true of small arguments and mostly
  false of others. A function the compiler accepts is proved, so it is
  evaluated here, wrapping as `Int` does, at 29 values by 29 and 200 pairs
  more, and an answer its refinement refuses is a proof of something false.
  `oracle` holds the solver to Z3 over the questions it is asked; nothing
  held that the questions are the program's.

**Measured.** The first runs, a minute or less each: 494 damaged programs and
24 edited ones, no failure, and in 287 modules 2,273 functions proved, none
false. With the checker off (`--unchecked`) `sound` found a false one in every
module, 9 of 9. An earlier script of the same kind had put 1,705 damaged
programs to it with no crash and no hang.

## SH98 · Suites for `front` and `solve` (2026-12-29, on gmktec7)

The two packages, 81,000 lines, had no suite: the corpus holds them, through
whole programs. `internal/solve/tests` holds the union-find to a model that has
no trees, after random runs of up to 60 steps, and the occurs check to five
types. `internal/front/tests` holds SHA-256 to Python's at the lengths where its
padding changes, the numbers' parser, the escapes, and the distance between
names. It is a start, on the pieces with an answer known from outside; the
unifier and the exhaustiveness check are next (`open-items.md`).

## SH99 · The nightly run's first five reds with the compiler in Geng (2026-12-29, on gmktec7)

beelink1's run of `692eaa79a` failed five gates of 26, none by a fault of the
compiler:

- **`wire`** read 71 authored files that nothing wrote. The function that
  wrote each one also put it to the Haskell reader, and went with it (§SH94).
  It passed on machines where an earlier run had left them in `/tmp`. The gate
  writes them itself now, into a directory it empties first.
- **`simulation`** held a recorded native program byte for byte, and the linker
  writes the machine's own library directories into its run path where the
  machine has C's development files. A native program is compared by name, as
  a BEAM one is; its arguments and output are still held.
- **`run`**: `accept/string-promoted` passed 180 s under `geng-c-gc`. It takes
  195 s on gmktec7 beside the gates. That target's programs may take three
  times the limit.
- **`native`** wants a gcc on the machine, which had none.
- **`suites`**: npm packages, toml-test's corpus and its runner were not
  there, and puritty was a day old, from before its recursions were seen to
  end. `scripts/nightly/inputs.sh` brings all of it, at setup and before each
  run; puritty only forward, and only with nothing changed in it. One bound on
  time, a million concurrent sleeps in 2,410 ms, was missed by 43 ms and is
  4,810 now: what it holds is that the time is not quadratic.

**On the way: a job killed at its memory cap was given the same cap again.**
`simulation` runs the compiler inside the simulator's process, and with the
compiler in Geng it peaks at 10 GB where it had 1.8. Its cap on gmktec7, from
its history, was 6 GB; it was killed, `gates.py` printed "skip", and nothing
was recorded, so each run would have ended so. A job killed at its cap is a
failure now, recorded with the cap as what it used, and its next cap is three
times that (`test_tiers.py` holds it). What the simulator keeps of a compiler's
run is in the register.

## SH100 · The nightly run of the next commit, and its four reds (2026-12-30, on gmktec7)

beelink1's run of `f33aa63f8` failed four gates of 26, again none by a fault of
the compiler:

- **`suites`**, 11 of 89. Four wanted the npm packages, toml-test's corpus and
  its runner, which §SH99's `inputs.sh` brings, but the run did not call it: the
  loop there was started before `loop.sh` fetched `nightly.py`, and copies the
  checkout's from before each pass, so it runs one commit behind until it is
  started again. The run after this one called it. The other seven build
  puritty's `vt`, which was from before its recursions were seen to end. That
  machine's puritty has its own Windows checkout as its origin, so `git pull`
  had nothing to bring. `inputs.sh` moves it forward from gmktec7 and nene as
  well, on the branch it is on, and says when the two have diverged.
- **`native`**: the stand-in compilers of the check without `GENG_CC` wrote
  `PATH` into a shell script unquoted, and WSL's has `Program Files (x86)` in
  it. Quoted. It had not run there before, for want of a gcc.
- **`self`**: CPU time held to 2.5 times what gmktec7 recorded. beelink1 takes
  3.0 to 4.2 times it beside the other gates, and the same memory within 8%. A
  machine may have its own record, `harness/self/limits-<host>.tsv`, and
  beelink1's is that run's.
- **`wire`**: the generated codec reads 1,433 modules in one process, and
  passed its 900 s. It has an hour.

## SH101 · A record that extends a variable extends what it becomes (2026-12-30, on gmktec7)

**Native programs computed wrong answers**, in 0.1.0, 0.1.1 and on `main`. Of
`type alias Tables a = { a | beans : Array Int, zed : Int }`, a function that
takes a `Tables c`, or a `Tables { b | code : Int }`, read the wrong memory:
`-673185779` for `8,107,10`. node and the BEAM find a field by its name and are
right, and nene saw the JVM, whose backend is on its own branch, stop with a
`ClassCastException`. nene found it. It is no fault of the compiler in Geng:
the one in Haskell had it.

**The cause.** Putting types for variables replaced a variable, and left a
record's row, the `a` of `{ a | ... }`, as it was. The annotation's type then
names a row that its quantifier does not bind. `Mono`, which copies a function
for each layout of its records, finds nothing for the row and closes the record
at the fields it can see, so the record is laid out as `{ beans, zed }` and
handed one of five fields.

**Dgmk150: one rule, `Core.extended`, for a record's row in every substitution.**
A row that is one of the variables is renamed, or is the fields and the row of
the record it stands for. The same omission was in three places of the front
end (an alias expanded for lowering, for canonical types and for the solver's
errors; the first and the last were copies and are one function now) and in
seven of Core's: lowering's patterns, `Specialize`, `Case`, `InPlace`, the
ownership checker, and both backends' lookups. `FoldSpec`'s, which `Mono` uses,
was right, and is the rule.

**A second cause, in `Mono`.** `type Box r = Box { r | beans : Array Int, zed :
Int }` at `Box k` was wrong after the first fix. `Mono` keys a variable by the
record's layout when it is a row, and it was one only where a record in the
type extends it; in `Box k -> String` none does, so `k` was a pointer like any
other. A datatype's parameter that is the rest of a record in one of its
constructors is one now (`rowParams`), through other datatypes and through
itself.

**What would have shown it** is §SH102. `GENG_MONO_STRICT` holds `Mono` to
leaving no variable, and a row closed too early is no variable.

**Held by** `corpus/accept/extensible-aliases`, whose records have fields on both
sides of the alias's own: an alias at its own name, another's, an open record,
a closed one, an alias of an alias, two at once, a datatype, one inside another
that is recursive, and an update.

## SH102 · A value's layout is checked after `Mono`, and random programs look for more (2026-12-30, on gmktec7)

§SH101's defect is one of a class. From `Mono` on a type is a layout: the C
backend reads a field at the offset the type gives and passes a value in the
register it asks for. A type that is wrong there is a wrong answer with no
error, and node and the BEAM, which nearly every test runs on, are right. Two
things look for the class now.

**Dgmk152: `Geng.Pass.Layout`, under `GENG_CORE_LINT`.** After `Mono` and each
pass that follows it, a value's type must have the layout of the place it goes
to: an argument and its parameter, a definition and its uses, a branch and its
`when`, a constructor's argument and its field, a pattern and what it matches, a
jump and its join; and a field read, written or matched must be one its record
has. Only definitions that something calls are read, since `Mono` leaves the ones
it copied as they were. `core-golden` runs it on every accept case.

- A type variable that is left is a pointer: a definition whose variables all
  are is its own copy.
- `{}` inside a type may be what nothing determines, as in `[]`. It goes to a
  place of anything, and only a `{}`, or a copy made for any pointer, comes to a
  place of it. A first version let it agree with everything both ways.
- A datatype's parameter that is the rest of a record must be a record written
  out. Without this one of eight random programs passed the check and printed a
  wrong answer, with the second fix of §SH101 taken out.
- An extern whose type has variables is not compared with it: it has no copies.

**A rule that was tried and dropped:** that a definition's body names no row
variable that its type, or one around it, does not. It refused the first cause of
§SH101 as lowered, and it refused the compiler's own `asked Nothing`, a `Maybe`
of a record of which nothing says what else it has, and no value either.

**The lint had never been run on a program the size of the compiler.** Its
older rule, that no binder shadows one in scope, refused two definitions there
after `Float`, which lets a name it moves out shadow one that is read no more
(`pre-m3-js.md` §JS2). The rule is asked up to `Float` now, and
`corpus/accept/let-names-in-siblings` holds what the later passes do with such
names.

**Random programs, `fuzz.py`'s part `layout`** (`fuzz_layout.py`, Dgmk152). A
program declares aliases and types that extend a variable, aliases of aliases
and types inside types, and functions that take one at any name or at an open
record and hand it on: through a closure, `Maybe`, `Array`, `Dict`, a recursive
type, an update, a local function, another of the program's. Its fields are of
eleven types of every width. It must print natively what it prints on node, and
is built with the check on.

**Measured.** Eight programs of twelve functions, each function called three
times: with 0.1.1, two did not compile and six printed something else or
crashed; with either fix of §SH101 taken out, the check refuses all eight; with
§SH103's taken out, four. With all of them in, 55 programs of 24 functions, in
120 s with five jobs, print the same. The check says nothing of the 290 cases of
`core-golden`, of the compiler built by itself, or of puritty's application, 96
modules, and says nothing of that one without §SH103's fix either, so that
defect was never in it.

## SH103 · A generic function a loop's callback captures is captured once for each type (2026-12-30, on gmktec7)

**A crash, or a wrong answer, from ordinary code**, in 0.1.0, 0.1.1 and on
`main`, only natively:

```elm
let
    choose a b = if flip then b else a
in
Array.foldl (\n acc -> { i = choose (acc.i + n) acc.i, f = choose (acc.f + 0.5) acc.f }) start items
```

`FoldSpec` copies a loop for the function it is handed, and what that function
captures becomes a parameter of the copy. `choose` is one name and is used at
`Int` and at `Float`; a parameter has one type, and was given the first. `Mono`
then made the copy of `choose` for an `Int` and called it with a `Float`, which is
handed over in another register. One that reads a field of two kinds of record
reads both at the first's offset. Where every type is a pointer nothing went
wrong, so the compiler's own code, which does it in `Geng.Own.Check`, was right.

**Dgmk153: a capture is a name at a type.** `FoldSpec.apart` gives a name used
at several types a name for each before the copy is made, and the caller hands
it over once for each. One used at one type is as it was.

**`Geng.Pass.Layout` found it** (§SH102), in the compiler's own code and once its
rule for `{}` was made one way only. It found one more wrong type, which no
program is known to read: a local whose quantifier names a variable that the
definition around it has a type for (`corpus/accept/let-rec-generalize`) was
typed as returning `{}` where it returns an `Int`. `Mono` types it as it judges
it now.

**Held by** `corpus/accept/captured-generic`, and by `fuzz_layout.py`, whose
programs do this too.

## SH104 · One name in two scopes is two variables on JavaScript, and a recursive function in a loop is not made of itself (2026-12-30, on gmktec7)

Random whole programs, built with every pass and with none and compared on
node, found two faults of the JavaScript backend in their first hundred. Both are
in 0.1.0 and 0.1.1. Native programs and the BEAM's were right.

**A closure read another `let`'s variable.** `Float` and the inlining passes widen
a `let`'s scope to take in what follows it, and a scope beside it may have used the
same name:

    let rule = (let one = a in \m -> m + one) in (let one = b in …)
        ⟹     let one = a in let rule = \m -> m + one in let one = b in …

In Core that is the same program. In JavaScript both were `var one`, one
variable of the whole function, so `rule` answered with `b`: a wrong answer with
no error. Where the second scope was written as a function of its own, that
function read its own `one` before it had a value, a `TypeError`. `Float`'s test
that a name is bound once is of each path, so that names used in two branches do
not stop it, and it is right about Core.

`Geng.Core.Apart` runs on each definition before it is written: a variable bound
within another of its name gets a name of its own, `one$again1`, which a source
map still calls `one`. The front end refuses to shadow, so only what the passes
moved is renamed. A join's parameters are left: a loop's are the function's own.

**A recursive function was handed itself before it was made.** A closure made in
a loop is made by a function of what it captures (D580), a recursive group as one
(`lifted`). A group that captured nothing of the loop was passed over as a group,
and then its members were looked at one at a time: each captures itself, so
each was made by a function of itself, `var go = $mk0(go)`. Any fold whose
callback defines a recursive helper that uses nothing around it did this. Such a
group stays where it is: it is the same function in every turn.

**Held by** `corpus/accept/let-name-again-beside-a-closure` and two rows of
`closure-in-tail-loop`.

## SH105 · A known value is not read for another of its name (2026-12-30, on gmktec7)

The same programs on the BEAM and natively, with `GENG_CORE_LINT`, found that
the inliner makes names that shadow: the lint refused 18 of 97. The lint
is off in a user's build, so the question was whether an answer can be wrong. It
can, on every backend, and in 0.1.0 and 0.1.1:

    when (let r = { a = z, b = 2 } in if big r xs > 10 then Just (big r xs) else Nothing) is
        Just n -> Array.map (\r -> r.a + n) [ { a = 100, b = 1 }, … ]

answered with `z + n` for every element. The inliner makes `case (let r = e in c)
of alts` into `let r = e in case c of alts` when no branch *reads* an `r` from
outside; the branch here *binds* one. It then keeps what each `let` is known to
be by its name, and `r.a` in the lambda was the known record's.

**The rule is that no binder shadows another**, which `Core.Lint` states and the
passes rely on, `Beam.Range` in its facts too. Three rules of the inliner broke
it, and `Float`, which the lint was told to excuse:

- a `let` moved out of a `case`'s scrutinee, and a `case` pushed into the
  branches of another: when a branch binds one of the scrutinee's names, the
  scrutinee's are renamed first (`moved`);
- a partial application's arguments moved to its one call (`saturateOnce`): not
  done when they bind a name that is bound on the way;
- `Float`: `Geng.Core.Apart` (§SH104) runs on what it made.

A name bound again is also no longer known, whatever made it. The lint excuses
no pass now.

**Held by** `corpus/accept/let-name-again-beside-a-closure`, whose last three
rows are this, on every target.

## SH106 · Random whole programs, built eight ways (2026-12-30, on gmktec7)

**Dgmk156: a part `programs` of the `fuzz` gate** (`harness/fuzz_programs.py`).
A program is six functions over every kind of number, strings, characters,
records, a sum type and a tree, arrays, dictionaries, sets and functions kept in
data, with few names, so that one is used again as soon as its scope ends. It
is built for node with no pass but `tailcall`, which is the answer the rest
are held to (with none at all, `Inspect` of a long value ends node's stack);
for node with every pass, with `--optimize` and with one pass left out; for the
BEAM; and natively under UBSan, with the collector stressed, and with one pass
left out. All with `GENG_CORE_LINT`. `gen` is the other generator of programs:
it works each answer out itself, so it makes only what it can work out.

**Found**: §SH104's two faults and §SH105's, all three in both releases. Every
gate was green with them: the one corpus case where a pass brings two of a name
together, `let-names-in-siblings`, keeps no closure and reads no known value.

**Measured** with the fixes, on gmktec7: 125 programs of two seeds in twelve
minutes with eight workers, beside other gates, all the same in all eight
builds.

**Not covered**: which passes are left out is one of nine at a time, and what a
program does outside itself, since it only prints.

## SH107 · A program written another way is judged and answers the same (2026-12-31, on gmktec7)

**Dgmk158: a part `rewrites` of the `fuzz` gate** (`harness/fuzz_rewrites.py`).
§SH106's programs are made up. This takes what people
wrote, the corpus's programs, with some of `fuzz_programs.py`'s and of
`fuzz_data.py`'s proofs, and changes what should not matter:

- **`again`**: every local is named from a few, each used again wherever its
  scope has ended, as often as the language lets it be. Written by hand, a name
  is used again now and then; so written, in nearly every function.
- **`apart`**: every local has a name nothing else in the module has.
- **`order`**: the declarations, or each `let`'s, in another order.
- **`wrapped`**: some operands and arguments go through a function that answers
  what it is given, or a test that is true.

The program is run before and after, on one target of node, node with
`--optimize`, the BEAM and native, there under UBSan or with the collector
stressed, all with `GENG_CORE_LINT`. Proofs are not run: which functions are
refused, and for what, is what must not change. `wrapped` may hide what a proof
or a type rested on, so a refusal there passes. A random program goes through
`geng fmt` first, so that holds the formatter to the same answer too. The
places are from `geng generate ast`.

**It would have found §SH104's and §SH105's.** `let-name-again-beside-a-closure`
through `apart` is a program the compiler before those fixes gets right, on node
and natively; through `again`, one it gets wrong on both.

**The compiler and `std` themselves, once, by hand.** 588 modules through
`again`: the build stopped at §SH108. With that fixed, the compiler built from
them, with the lint and every proof asked, writes what the plain one does: 60
corpus programs for node and natively, byte for byte, and the reports of 150
refused ones. On the BEAM the escripts differ as often as one compiler's own do
from build to build.

**Measured**, on gmktec7: 1,215 programs in 1,500 s with eight workers, 1,058
the same and 149 passed over, as the case is not one of that target's or has
nothing to rewrite. One failure was §SH108; seven were the rewriter's own, since
put right.

**Not covered**: a corpus case that asks for a package or a host's feature, and
what a program does outside itself.

## SH108 · What `floatin` moves is set apart from where it lands (2026-12-31, on gmktec7)

`floatin` moves a `let` into the one branch that reads it. It is not moved past
a binder of a name it *reads*. One it *binds*, deep in its own value, it may
land under:

    let a = case m of Just one -> one * 10 in case n of Just one -> a + one
        ⟹     case n of Just one -> let a = case m of Just one -> … in a + one

The inner `one` shadows the outer, which §SH105 says no pass may leave: a pass
after it that keeps a fact by a name takes one for the other. `again` over the
compiler's source made 159 of these, on every target, and `programs`' 740
programs none: a value with a scope inside it, read in one branch only that uses
the same name.

No wrong answer from it is known. The new case is right on every target without
the fix, and in 0.1.0 and 0.1.1. `Geng.Core.Apart` now runs on what `floatin`
made, as on what `float` did. No later pass left one: the 588 modules build
with the lint after every pass.

**Held by** `corpus/accept/let-moved-among-its-names`, whose Core is recorded
with the lint on.

## SH109 · The first nightly run that could count found n² in parentheses (2026-12-31, on gmktec7)

beelink1 had no `perf` until the night of 0dcf782e7, and `scaling`'s last run on
gmktec7 was on 2026-12-28, the day before the compiler in Haskell went from
`main`. So the port's own step (556c9d744) was first counted that night. One
series of 1,045 failed, `source/nesting KIND=parens front instructions`: 7.19 and
8.07 times the work for 4 times the depth where the bound is 6, and the same on
gmktec7.

`Canonicalize.Expression` looks through a parenthesis to the innermost
expression, since an expression with its reason (`Src.Meant`) takes the
region of the parentheses around it, and then went on with the expression one
level in, which looked through all the rest again. It
goes on with the innermost now; what lies between is parentheses, which leave
nothing in the canonical tree.

The same run found `Inline.geng` not formatted. `gates.py --changed` ran `fmt`
for a corpus case and for the formatter, and for no other source; a changed
`.geng` outside `corpus/` is now held to its format before a commit.

That run's `fuzz` failed too, and not by the compiler: four of six programs of
promises "do not build for native". The gate's scope ran out of memory at each,
at 6 GiB, and the kernel killed the build. 61970bd0e had given the gate 10 GiB
as its first guess, which a history overrides, and beelink1's was three runs of
the gate before those programs, at 1.7 GB. `LEAST_MB` now holds whatever was
learned (`harness/test_jobsched.py`), and a build ended by a signal is reported
as killed by it.

## SH110 · A long `exposing` was n² in the ownership checker and n deep in the parser (2026-12-31, on gmktec7)

`scaling` flagged `source/exposing`'s native build: one module of n values
exposed and imported by name, 6.00 and 9.71 times the work a step at 4,000,
16,000 and 64,000 names, over the bound of 6 one run and under it the next.

**The ownership checker.** It looked each definition up in its module's list of
written signatures, twice, in the list of what has a signature, and in the
exports, each from the start of the list. From 16,000 to 64,000 names it went from
26 to 401 G instructions, ×15.6, where the rest of the build went from 73 to
174 G. `Env.signed` holds all three now, by the binder's name and place, made once
a module.

**The parser.** A list was read by a parser that called itself after each item, so
n items were n calls deep, and each small collection reads the whole stack.
`Primitives.loop` goes round instead, and the lists that can be long go through it:
imports, `exposing`, declarations, arrays, records, arguments, operators, `if`
and `when` branches, `let`s, variants, and the methods of classes and instances.
It answers what the calls did, which of the four ways a parser ends among it:
`Test.Units` holds it to the same parser written with calls, on random texts.
Attribute rows, a measure's arguments and a predicate's chains still call
themselves; nobody writes those long.

**Measured**, the native build with a C compiler that compiles nothing, no cache:

| names | | instructions | time | peak RSS |
|---|---|---|---|---|
| 16,000 | before | 128 G | 12.7 s | 1,065 MB |
| | now | 81 G | 7.4 s | 471 MB |
| 64,000 | before | 651 G | 56.3 s | 2,135 MB |
| | now | 195 G | 16.8 s | 1,445 MB |

The parser alone took the 64,000 from 651 to 584 G. `scaling` counts 4.25 and
4.38 times the work a step now, for 4 times the names.

**That it says the same.** 1,400 modules of the corpus, `core` and the front end,
damaged at random places, were built by the compiler before and after with
`--report=json`: the same answers, some 70 kinds of error among them. Four differed
by the name of a temporary file in the linker's message.

**Seen and left.** Each small collection reads all of the program's static data,
2.3 MB in the compiler, whatever it has to collect: about a tenth of this
build's samples were there. It is the same for each collection, so it is not
growth. §SH111 takes most of it away.

## SH111 · A string literal's bytes are read-only, and no collection reads them (2027-01-01, on gmktec7)

A small collection looks for pointers into the nursery in all of the program's
writable statics, since a word there pins what it points at (D767). In the
compiler that was 2.4 MB, 4,500 times over in a build of a large program. 1.6 MB
of it was the text of 14,669 string literals, emitted as `static uint8_t`.

**Dgmk163: the bytes of a string literal are `static const`.** They were never
written (`Print.geng` has said so since they were static), and hold no pointer.
The linker puts them in `.rodata`, which is not a writable segment, so neither
kind of collection reads them. Code that did write to one would now crash where
before it changed the literal for the whole program.

**Measured**, the 16,000 names of §SH110, a C compiler that compiles nothing, no
cache, three runs each in turn:

| | instructions | time |
|---|---|---|
| before | 80.4 to 80.9 G | 6.05 to 6.08 s |
| now | 68.1 G | 5.44 to 5.51 s |

Any native program gains by the size of its literals. `native` holds it: every
literal's bytes in `--debug-info`'s program have to be read-only.

**Left.** The `geng_bytes` in front of each literal (14,228, 455 KB) and the other
statics (about 300 KB) are still read. Those hold pointers that the loader
fills in, so `const` would only move them to `.data.rel.ro`, which is in the
writable segment: the runtime would have to leave that part out as well.

## SH112 · A random program is split over modules and must answer the same (2027-01-01, on gmktec7)

Every random program of `fuzz` was one module, so what crosses from one module
to another (a function inlined or specialized where it is imported, two of one
name, a type and its constructors from elsewhere) was held only by the corpus's
programs, which people wrote.

**Dgmk164: `rewrites` has a way `split`**, for random programs
(`fuzz_programs.split`). The types go to one module, what reads and sets a field
to another, and the functions to one to six more, each importing those before it:
by name, qualified, or under an alias. The functions of every module that is not
imported by name are `g0`, `g1` and so on, so modules share names. The program must
print what it printed as one module. With a call of one function changed to
another, it failed as it should.

**Found: nothing in the compiler.** 335 programs split, on node with and without
`--optimize`, the BEAM, and natively under UBSan and with the collector stressed,
all answered the same, as did 63 programs of `programs` and 280 rewritten ones.
It found two faults of the fuzzer, either of which could have failed a nightly
run with nothing wrong:

- a `Set.fromArray []` handed to a function that ignores it has no type, and the
  program did not build. A composed function now says its type;
- a program that printed 180 MB took the BEAM longer than the two minutes it is
  given, and was called a hang. `programs` passes over one that prints more than
  10 MB. Given the time (273 s, where node took about a
  minute), the BEAM printed the same.
