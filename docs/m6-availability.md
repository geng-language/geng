# M6 · Leaving an export out on a target

Status: **a design, agreed by Gilbert 2026-12-29, and built: the mark's syntax
(§AV4.1), the rule for programs and packages with what a `when` has to cover
(§AV7.1), more than one runtime (§AV8.1), and the documentation and `geng
package diff` (§AV9.1). Every gate passes with them (§AV10). `os`'s marks come
with its `java` rows.** Written
2026-12-29 on nene, on the branch `jvm`. The direction was agreed the same day:
an export is marked with the targets it works on, and a package may name more
than one runtime. Dnene261 to Dnene265 are its decisions.

## AV1 · The problem

`os` is to serve the JVM as well as native (Dnene261), and Java has no portable
way to do some of what it offers: put a terminal in raw mode, ask its size, start
a child in a terminal of its own. Those functions should not be there on Java,
and a program that uses one should be told when it is compiled.

A row left out does that today, but a module at a time (D320): one extern with no
row for the target refuses every program that names anything in its module. So
`Os.Process` would have to be split for `spawn` to work on Java.

Gilbert's objection is what this design answers: modules follow Geng's concepts.
If each platform's gaps move functions between modules, the map of modules
becomes a record of which platforms were added and when.

**Dnene261 · `os` on the JVM.** 2026-12-29, Gilbert.

- The runtime `jdk` uses the package `os`, not one of its own.
- Geng's Java calls no C library, so that it stays portable.
- What Java cannot do is left out. For `os` that is raw mode, a terminal's size,
  suspending, and a child's own terminal.
- Signals are provided, through `sun.misc.Signal`. It is not a supported API of
  Java's. On devbox's JDK 21 on Linux it took handlers for INT, TERM, HUP, WINCH,
  USR1, USR2, CONT, TSTP and PIPE and refused QUIT; WINCH, TERM and HUP were
  raised and arrived.

## AV2 · What others do

From memory, not checked for this document.

- **Python** keeps one module and leaves names out of it. Its documentation says
  `Availability: Unix`, and `os.fork` on Windows is an `AttributeError` when the
  line runs.
- **Rust** compiles an item only where its `cfg` holds, and puts much of what is
  one system's under `std::os`. Using a missing one is a compile error.
- **Go** picks files by build tag. A missing function is an undefined name.
- **OCaml** swaps a module's implementation under one interface. Geng's rows are
  that for each function.
- **Haskell** has the C preprocessor, around a constructor and around every
  branch that names it. A GADT can say instead that a value cannot exist, and its
  branch is then not asked for; the platform is in every type that way. Rust
  leaves out the arm of an uninhabited variant likewise.

This is Python's arrangement with Rust's timing. Unlike either, what is
documented is checked: an export's mark has to be true.

## AV3 · What was found first

- **The walk exists.** `Core.Link.link` follows each declaration's references
  from a program's roots to decide what goes into it, over `refsIn`. The target
  check has a coarser walk of its own, `Target.reached`, over modules. The new
  check can use the first.
- **`refsIn` does not tell a constructor built from one matched.** It puts both
  in `ctors`. This design needs them apart (§AV5).
- **No standard module needs a mark today.** A script over the sources of `std/`
  looked for a module whose externs with no Geng body have rows for different
  targets, and found none.
- **The rule is in one file**, `Geng.Front.Target`, and is asked in four places:
  `Make` twice (a project's package, and a program), `Dependencies` (a package
  compiled or read from the cache) and `Docs`.
- **A package's own rule looks only at its own externs.** One at runtime `any`
  with no externs, over `crypto`, is accepted, though it builds only for `js` and
  `wasm`.

## AV4 · The mark

**Dnene262 · `@targets(…)` says which targets an export works on.**

```
@targets(native)
resize : Terminal -> TerminalSize -> Task Error {}


type Connection
    = Integrated
    | External
    | Ignored
    | @targets(native) Terminal TerminalOptions
```

1. **It goes on a value or a constructor** that a package's exposed module
   exposes, between the documentation and the name. A type has none: naming a
   type costs a program nothing.
2. **It names targets**, `beam`, `js`, `jvm`, `native`, `wasm`, one or more,
   without quotes as `@extern(c, …)` names a language. They have to be some of
   the package's targets and not all.
3. **A value's mark has to be exactly true.** The compiler works out what the
   value serves (§AV5) and refuses a mark that says more, or less.
4. **A constructor's mark is taken at its word**, since nothing about a
   constructor says where it works. This is the one mark that can go stale.
5. **An unmarked export has to serve every target of the package.** Leaving one
   out is therefore written down. A forgotten `java` row is an error in the
   package, not a function that quietly disappears.

Not proposed: a mark on a whole module. `Os.Terminal` would have one on each
function that needs it, so that adding Java to one of them later removes one
line. A module whose every value is marked `native` is shown as native only.

### AV4.1 · The syntax as built

2026-12-29. Both parsers, the front's and `std/compiler`'s, accept and refuse the
same programs, and what the design left open came out so:

- **On a declaration it is the first attribute**, over `@inline`, `@measure`,
  `@proofBudget`, the `@extern` rows or `@prim`. One order is one way to write
  it. It wants an annotated value, as the other attributes do.
- **A `@lemma` can have none**: a lemma is never in a program.
- **On a variant it is the only attribute**, after the doc comment and before the
  name, and stays on the name's row.
- A second `@targets`, an empty one, one on a type, a class or an instance, and
  one under another attribute are refused by the parser. Whether the names are
  targets at all, and the package's, is step 2's.
- **The formatter compares marks** in the check it makes of its own output, so
  one cannot be dropped in silence. A comment inside the parentheses goes on the
  row above, as other attributes' do; on a variant that is above its `|`. The
  first version left it after the `|`, where a second pass moved it, and
  `fmt-fuzz` found that.
- **`geng generate ast` is version 2**: each declaration and variant has a
  `"targets"` (`generate-ast.md`).

Held by `reject/targets-misplaced` and
`reject/targets-variant-attribute`, four values in `harness/reports/errors/syntax`,
eleven tests in `std/compiler`'s suite, `Attributes/TargetsAttribute` in the
formatter's, and the fuzzer's generator, which marks values, externs, primitives
and variants.

## AV5 · What a value serves

**Dnene263 · A build is refused for what it reaches, and not for the modules it
names.** This amends D320 and `ffi.md` F1, and replaces `geng-doc.md` §DC13.1.

A value serves a target when everything it reaches does:

- **An extern** serves the targets of its rows. One with a Geng body, on a target
  it has no row for, serves what its body reaches. Today a body is taken to serve
  everything, whatever it calls.
- **Building a marked constructor** serves the constructor's targets.
- **Matching a marked constructor** limits nothing. On a target outside its mark
  the branch is not followed, because no value of it can exist there: nothing
  that builds one is accepted, and a union does not cross from Java, C or
  JavaScript.
- **An instance** is followed as the functions in it are. It cannot be marked, so
  an exposed one has to serve all of its package's targets. A derived instance
  that builds a marked constructor, a decoder say, is refused by that rule.

The third point is what lets `spawn` stay one function. It matches on
`Terminal TerminalOptions`, and what it does there may call something with only a
`c` row.

### AV5.1 · What a `when` has to cover

**Dnene265 · A `when` covers each constructor that can exist on at least one
target its code is built for.** 2026-12-29, Gilbert, who objected to code having
to handle a value nothing can make there.

The targets are an application's one, and a package's declared or implied ones,
not those of the build a package is part of. So a package's code is accepted or
refused alike for everyone who uses it, and its record in the cache does not
depend on the build.

| code | has to handle `Terminal`, marked `native` |
|---|---|
| an application for `native` | yes |
| an application for `jvm` | no |
| a package for both | yes |
| a package for `jvm` | no |

- **It holds inside a pattern**: with `Nothing` and `Just Integrated` covered,
  `jvm` does not need `Just (Terminal _)`.
- **The branch may always be written**, and is dropped where it cannot run. It is
  not reported as redundant, nor is a `_` that covers only such constructors: two
  applications for different targets may share the module.
- **It rests on Dnene263.** A `when` may leave the constructor out because a
  program that builds one, in any of its packages, is refused.

**A branch has no mark of its own.** Rust's arm needs its `#[cfg]` because the
variant is gone and the arm would name nothing. Here the constructor is always
there and says where it works, so a mark on each branch would repeat it, and be
wrong in every `when` missed when it changed. On a branch whose constructor has no
mark it would be conditional compilation, which is another feature (§AV11).

### AV5.2 · The branch leaves the program

**The branch has to leave the program too**, or the backend would meet an extern
with no row. Before the link, each alternative whose pattern names a constructor
outside the target is dropped, where `chooseExterns` already picks between an
extern's row and its body. A `case` left with nothing is a crash that cannot be
reached.

**A program is walked from its roots**: `main`, or what a library exports. An
application's own function that `main` does not reach may use what the target does
not have. D320 looked at all of an application's modules.

**The walk is over the program as written**, before any pass, so that
`--optimize` never changes which programs are accepted.

## AV6 · What is printed

As designed; what is printed now is in `harness/reports/refusals/mark-*.txt`, and
§AV7.1 says where it differs.

A program, with the shortest path from the root to the marked export, or to the
extern when no mark is on the way:

```
-- NOT AVAILABLE ON THIS TARGET ------------------------------------------------

This program is built for the jvm target, and it uses what is not there:

    Os.Process.resize works on native
        Main.main -> Backend.start -> Os.Process.resize

    The constructor Os.Process.Terminal works on native
        Main.main -> Backend.start -> Os.Process.Terminal
```

A package, for an unmarked export that falls short:

```
-- EXPORT DOES NOT SERVE THE TARGET --------------------------------------------

The geng.toml of os says its targets are jvm and native, and this does not serve
jvm:

    Os.Process.resize
        resizeExtern has rows for: c

Give it a row for jvm, or say where it works, above its type:

    @targets(native)
```

A third report is for a mark that is wrong: not true, not among the package's
targets, on something not exposed, or in an application, which has one target.

## AV7 · A package's targets

D318's rule stays, over unmarked exports: a declared `target` is exactly what
they all serve. `os` says `["jvm", "native"]`. With none declared they serve at
least what the runtime implies (Dgmk48).

Two things change for packages with no mark:

- **What a package calls in others counts**, so the package over `crypto` in §AV3
  is refused until it says `["js", "wasm"]`. §AV7.1 has which were.
- **An extern no export reaches no longer counts.**

**In the cache**, a package's record has each module's externs and the modules it
names. It would have each exposed value's targets, and each exposed marked
constructor's, so a package is worked out from its dependencies' records without
reading their Core. A program's check reads Core, which it has.

### AV7.1 · The rule as built

2026-12-29. The rule is `Geng.Front.Reach`: `program` for a build and `rule` for
a package, both over Core as the front writes it. Where a mark may be is
`Geng.Front.Nitpick.Marks`, checked with the module, so that error has a place in
the source.

- **A constructor's targets are in its interface and in Core** (`Ctor.targets`),
  and a value's in Core alone (`Module.available`). No pass and no backend reads
  either but `Core.Link.dropBranches`, which runs before the first pass.
- **A package's record keeps what falls short**, `Package.shorts`: each value, or
  marked constructor, that does not serve every target. For most packages that
  is nothing. A package is worked out from those of its dependencies.
- **A package's targets are part of what it was compiled from.** They are in its
  fingerprint, and an application's target is in its key, since they decide what
  a `when` has to cover. A record read from the cache is therefore of a package
  that was accepted, and is not checked again; before, a `target` edited
  afterwards needed that (D321).
- **A path hides what the source does not say**: an instance is named and its
  dictionary is not. Things that fall short are sorted by name, each once, with a
  shortest path.
- **A package's report keeps its two titles**, `TARGET NOT DECLARED` and `TARGET
  DOES NOT MATCH THE EXPORTS`, rather than §AV6's one, since what `target` ought to
  say is the other way out. Both now offer `@targets`, and when no target is served
  by every export, only `@targets`. The third report is `MARK IS NOT TRUE`; the
  rest of the wrong marks are `MARK IN AN APPLICATION`, `MARK ON SOMETHING NOT
  EXPOSED`, `MARK LEAVES NOTHING OUT`, `NOT A TARGET OF THE PACKAGE`, `NO SUCH
  TARGET` and `TARGET NAMED TWICE`.

**What it refused that was accepted before.** Of the 43 packages in `std/` and
`internal/`, none in `std/` and nine in `internal/`: those over `core-wire`, whose
`internNode` has no `java` row. They now declare the four targets `core-wire`
does. The row itself has to wait, since stage 0 does not know the language `java`;
when a release that does is stage 0, the row goes in and the ten `target` lines
come out. An `app` built before this step refuses those lines, so a checkout that
moves over it builds once with `build_front_end.sh --stage0`. Sixteen
packages outside this repository, puritty's, the saloon's, Oh No! Type!'s and the
three in `vendor/`, are accepted as they are.

**What it accepts that was refused before**: an application whose own function
uses a module with no row for the target, when `main` does not reach it
(`built-target-by-pattern`). Three cases of the corpus were that program,
`reject/extern-target-gating` and its `-beam` and `-native`: they imported a
module with an extern and never called it. They call it now.

**What it costs**: under 0.1% of the samples, both of a warm build of a small
program (4.1 s, nearly all of it clang) and of a build of `geng` itself (193 s
under `perf`). When nothing in a program falls short of its target, reached or
not, there is no walk at all.

Held by eighteen projects in `harness/refusals.py`, of which six build;
`reject/targets-unknown` and `reject/targets-named-twice`; and five files of
`harness/wire.py`. A program that matches the marked constructor and names the
marked function in that branch was run by hand on JavaScript, the BEAM, native and
the JVM, with and without `--optimize`, and prints the same. A case in the corpus
waits for `os`'s marks, since a case uses only standard packages.

## AV8 · More than one runtime

**Dnene264 · A package's `runtime` is a name or an array of them.**

```toml
[platform]
runtime = ["jdk", "os"]
target = ["jvm", "native"]
```

- A project may use the package when its runtime is one of those or below one.
- The targets implied are those of all of them.
- An array has two or more, none named twice and none above another: `["any",
  "os"]` is refused, since `any` says it already.
- An application still has one.

`os` names `jdk` and not `jvm`, so Android does not get it. The other way, putting
`jdk` under `os`, would let a JVM program depend on every package at runtime `os`,
most of which have only C.

### AV8.1 · As built

2026-12-29. `Compiler.Outline`'s `PkgOutline` has `runtimes`, an array, where it
had `runtime`, and `Compiler.Runtime` has what is asked of several: `serves`,
`impliedTargetsOfAll`, `toPlatformOfAll` and `names`. A test runner's list stays
`[test] runtimes`, which is another thing: what `geng test` builds for.

- **An array is refused** when it is empty, has one name (`runtime = "os"` is how
  one is written), names one twice, or has one above another.
- **A package of several runtimes, as the project, may use what is usable on
  each of them**: one for `["jdk", "os"]` cannot use a package for `os` alone,
  since it would not build for `jdk`. A standard module it imports is held to
  the same.
- **`geng test` with no `[test] runtimes`** tests such a package on those of its
  runtimes that have a runner, `os` of `["jdk", "os"]`. When none has, it says so.
- **For a native build**, one that names a system under `os`, `["jdk", "linux"]`,
  is refused on another system as one for `linux` alone is (D1074).
- **To the front**, a package of runtimes that are all built as `node` is one of
  them; one of `browser` and `beam` has what both have, as `any` does.

Held by eleven projects in `harness/refusals.py`, three of which build, and four
tests in `std/compiler`. Run by hand: an application for `jdk` and one for `os` over
one package for both, and `geng test` of that package. No package in the
repository has two yet; `os` is the first, with its `java` rows.

## AV9 · Documentation and versions

- `docs.json` has a value's or a constructor's targets when they are fewer than
  its package's. The site and `geng doc` show them beside its type: *Works on:
  native*.
- `limitedBy`, which names modules now, goes: a module is no longer limited by
  another.
- `geng package diff` compares them for each export, as Dgmk49 does for modules:
  one lost is MAJOR, and one gained by a value MINOR. **One gained by a
  constructor is MAJOR**: a `when` for that target alone may have left it out
  (Dnene265), and stops compiling, as when a type gains a constructor.
- **It compares runtimes too**, which it does not do yet even for one: a package
  that no longer works on a runtime it did is MAJOR, and one more is MINOR.

### AV9.1 · As built

2026-12-29. What a value works on is `Reach.package`'s answer, which the build
refuses a program with, so the two cannot disagree. `Docs.withTargets` puts it in
the documentation.

- **A module's `targets` are what all of its unmarked values work on**, as a
  package's are (§AV7). When every value has a mark they are what at least one
  works on. A module with no value builds for every target.
- **A value has its own `targets` when they are not its module's**, where §AV9 said
  its package's. A module of native functions then says so once, and not at each.
  `docs.json` has it when a value works on *more*, too, which the diff needs;
  `geng doc` and the site show only one that works on less, as a note, `targets:
  native only`, and say in the module's line that there are some.
- **A constructor's mark is shown as it is written**, in its type.
- **The first version took a module's `targets` as the union of its values'**, and
  the recorded index of the standard library showed that to be wrong: node's
  `FileSystem` read as building for every target, because `errorToString` does.
  With the rule above the index is what it was, for every standard module.
- **The diff compares values, and not modules**, each by the targets it works on in
  the two versions. A target that all of a module's values lost, or gained,
  together is said once, for the module. A value that is added or removed says
  nothing of the others.
- **A constructor whose mark changed at all is MAJOR**: a target lost is one it can
  no longer be built for, and one gained is §AV9's.
- **Runtimes are compared by the builds that can use the package**, so from `os`
  to `any` gains `browser`, `node` and the rest and loses nothing. Each is named by
  the most general runtime under `any` that covers it.
- **`limitedBy` is gone**, and with it `Target.reached` and what else asked by
  module.

**Found on the way, and step 2's**: a package with a mark on an extern built once
and then failed, unable to read its own ownership record, which keeps no externs
and had kept the mark. `declarationsOf` drops the marks now. `reports` builds
each `corpus/docs` case twice, and `docs-accept-marks` is the first with a mark.

Held by `corpus/docs/accept/marks`, `corpus/doc/cases/marks`, and in
`corpus/refine/semver/` by `mark-value-lost`, `mark-value-gained`,
`mark-ctor-gained`, `runtime-lost` and `runtime-gained`, beside `target-lost` and
`target-gained`. The site's page for the marked package was read by hand.

## AV10 · What changes

| where | what |
|---|---|
| the front's parser, and `std/compiler`'s, which the formatter uses | the mark, on a declaration and on a variant |
| `std/format`, `geng generate ast` | it is printed and dumped; `@targets` stays on the variant's line |
| the interface, Core and the build record's schemas | a constructor's mark; an export's targets |
| `Core.Link` | constructors built and matched apart; the branches dropped |
| `Target`, `Make`, `Dependencies`, `Docs` | the rule |
| the check that a `when` is complete, `Nitpick.PatternMatches` | the code's targets, and the constructors' marks |
| `std/compiler-node`'s outline, `PackageInstall`, `geng init` | an array of runtimes |
| `Deps.Diff`, the site, `geng doc` | targets for each export |
| `ffi.md`, `packaging.md`, `syntax.md`, a page in `docs/user/` | the rules |

**Stage 0** cannot parse a mark. The packages stage 1 is built from,
`compression`, `format`, `compiler`, `compiler-node` and those in `internal/`,
can have none until a release that knows them is stage 0. `os` is not one.

**The order**, a commit each, with the gates it can move:

1. The mark parsed, formatted, dumped and kept, with nothing asking for it. The
   syntax changes, so `fmt-fuzz` runs.
2. The rule, for programs and for packages, and what a `when` has to cover. The
   two land together, since the second is safe only with the first.
3. The array of runtimes.
4. Documentation, `geng doc` and `geng package diff`.
5. Every gate. Then `os`'s `java` rows.

All five are done. The last ran 2026-12-30 on nene, on `jvm` at `f6aeee124`: 30 of
30 gates in 6,427 s, `fuzz` at seed 20261230 and `fmt-fuzz` among them.

**To be measured** in step 2: the time the walk adds to building `geng` itself,
and to a warm build of a small program. The link does the same walk, so if it is
too slow the two can share one.

**`os`'s marks, as they look now**: the constructor `Os.Process.Terminal`;
`resize`, `foreground`, `foregroundAsBytes` and `directory` in `Os.Process`;
`standardOutputTerminal` and `standardErrorTerminal` in `Os.Env`; and those
functions of `Os.Terminal` that call C. `Os.Process.terminal` needs none: it calls
no C, and answers `Nothing` on Java, where no child has a terminal. `argparse-os`
and `test-runner-os` use the two in `Os.Env`, so they stay native, and Java's
runners are packages of their own, as node's and the BEAM's are.

## AV11 · Not in this design

- **A way to ask whether something is available**, Python's `hasattr`. One source
  for two targets that uses a function on only one of them has nothing to write
  yet. Until something needs it, each target has a `Main` of its own over shared
  modules.
- **Marks finer than a target**: Linux and not Windows, or `jdk` and not
  `android`.

## AV12 · What was asked, and the answers

2026-12-29, Gilbert, each as recommended.

1. **The name is `@targets(…)`**, which matches `target` in `geng.toml`. `@only(…)`
   was shorter and did not say what kind of thing it names.
2. **An application is checked for what `main` reaches** (§AV5), so two
   applications can share a module that has a function for each. The cost is that
   a mistake in a function nobody calls yet is found later.
3. **A whole module has no mark** (§AV4).
