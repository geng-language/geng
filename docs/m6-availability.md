# M6 · Leaving an export out on a target

Status: **a design, agreed by Gilbert 2026-12-29. Step 1 of §AV10, the mark's
syntax, is built (§AV4.1); nothing asks for a mark yet.** Written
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

The front keeps the marks in `Src` only. Held by `reject/targets-misplaced` and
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
  is refused until it says `["js", "wasm"]`. Whether any package in this
  repository or the siblings is one is to be measured first.
- **An extern no export reaches no longer counts.**

**In the cache**, a package's record has each module's externs and the modules it
names. It would have each exposed value's targets, and each exposed marked
constructor's, so a package is worked out from its dependencies' records without
reading their Core. A program's check reads Core, which it has.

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
