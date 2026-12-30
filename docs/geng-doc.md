# `geng doc`: help and documentation for people and for LLMs

Status: **survey, 2026-12-04, on gmktec7; §DC10's three questions decided
the same day (Dgmk43–Dgmk45), and Dgmk46 after. §DC9's piece 1 is built
(§DC11), and Dgmk44's rename (§DC12). Piece 2, targets, is surveyed
(§DC13), decided (Dgmk47–Dgmk49) and built (§DC14). Piece 3, the reader,
is surveyed (§DC15), decided (Dgmk50–Dgmk52) and built (§DC16). Piece 4,
`geng help`, is surveyed, decided (§DC17, Dgmk53–Dgmk56) and built (§DC18);
its pages are read from disk (§DC19, Dgmk57), and the standard library's
docs cite no design (§DC20, Dgmk58). Piece 7, the HTML site, is built
(§DC24, Dnene155), and `geng package preview` serves a package's pages
while its author writes them (§DC26, Dnene177).**
Gilbert asked for a help and documentation system that serves people and LLMs
alike. An LLM writing Geng needs three things it cannot get today: the syntax,
the list of standard packages and their modules, and a package's documentation
as text it can read. This document records what exists, measures what the
documentation format holds for the standard library, and lists the pieces
proposed, in order, with the questions only Gilbert can answer (§DC10).

Governing decisions: **D59** (the standard library uses `@extern` like any
package), **D121, D139** (`classes.md` §2.4: a type's class set is part of
what a package publishes, and is its instances), **D410** (no REPL), **D439**
(M7: the `geng` command reviewed as a person meets it), **Dgmk30**
(`m4-refine-wrap.md` §WR35: `BigInt` and `BigDecimal` are `core`'s).

---

## DC1 · What exists

- **`geng docs`** builds a package and writes `docs.json`: per module, the
  module comment, and each exposed value, custom type, alias and operator
  with its comment and type. Geng added to Gren's format: a value's
  refinements (`named`, §RF29), its ownership facts (`ownership`, §OW33), a
  type's `affine` flag and constructor `contracts`, an alias's field
  `elements` (§WR32), and a module's exposed `measures` (TO14). `geng package
  diff` and `bump` read the same data.
- **Nothing reads `docs.json` back.** There is no command that shows a
  function's documentation, and no package website.
- **There is no language reference.** `docs/syntax.md` is a list of
  decisions. `docs/user/` has eight topic pages (affine, checks, memory,
  native, performance, profile, quadratic, refinements), written for people.
- **Error messages link to upstream Gren** (§DC7).

## DC2 · `geng docs` on the standard library

Each package was copied out of the tree, its dependencies pointed at their
checkouts with `[sources]`, and `geng docs` run on it, with the fork built
from `geng` at 2026-12-04's head. The 16 packages are `releasing.md` §RL3.1's
standard ones.

| package | `docs.json` | why not |
|---|---|---|
| `core` | **no** | the compiler crashes (§DC3); past that, 6 modules expose a class and 2 names have no `@docs` line |
| `node` | **no** | 2 exposed names in `FileSystem` have no `@docs` line |
| `os` | **no** | 5 in `Os.Process` |
| `beam` | **no** | 3 in `Beam.Application` |
| `browser` | **no** | 155 of 167 exposed names, in 5 of 7 modules |
| `stream`, `url`, `log`, `crypto`, `protobuf`, `test`, `test-tasks`, `test-tasks-node`, `test-runner-node`, `test-runner-beam`, `test-runner-os` | yes | |

**The five packages a program is most likely to use have no documentation
that can be generated.** A build stops at the first module with a docs
mistake, so the counts above come from reading each exposed module's
`exposing` list against its `@docs` lines:

| package | modules | exposed names | not in `@docs` | where |
|---|---|---|---|---|
| `core` | 45 | 801 | 2 | `Bytes.fromUInt8s`, `Unicode.version` |
| `node` | 11 | 207 | 2 | `FileSystem.errorAt`, `metadataFromHost` |
| `os` | 9 | 135 | 5 | `Os.Process.currentId`, `directory`, `foreground`, `foregroundAsBytes`, `isRunning` |
| `beam` | 10 | 93 | 3 | `Beam.Application.ConfigError`, `getEnv`, `getEnvOf` |
| `browser` | 7 | 167 | 155 | `Html` 70, `Html.Events` 41, `Html.Attributes` 29, `Browser.Events` 10, `WebSocket` 5 |

The four small gaps are names added after the module comment was written.
`browser`'s is a module set that was never documented as a package.

Nothing checks this today. `geng package validate` would catch it at
publishing time, but these packages ship with the toolchain and are never
published.

## DC3 · The crash on `core`

`geng docs` on `core` ends in "I ran into something that bypassed the normal
error reporting process", from `Map.!: given key is not an element in the
map`. Running it on copies of `core` that expose one module each finds
one module that crashes, `Basics`. The other 44 build, or stop at a docs
error.

The cause, read from `compiler/src/Gren/Docs.hs`: `Basics` exposes its
operators, declared `infix left 6 (+) = add`. `checkExport`'s
`ExportBinop` case documents an operator by looking up the function it
names, `add`, with `getType`, which does `_iValues info ! name`. `_iValues`
is built by `gatherTypes` from the module's top-level definitions. Eight of
the nineteen operators name class methods (`eq`, `append`, `add`, `sub`,
`mul`, `fdiv`, `idiv`, `pow`), which are not top-level definitions
(`AST/Canonical.hs`: "a method is not a top-level binding"), so the lookup
fails.

This is the fork's, not upstream's: stock Gren has no classes. It is an
internal error where a report belongs, so it is a bug whatever is decided
below. An operator that names a method can be documented with the method's
signature from its class declaration.

## DC4 · What `docs.json` has no place for

- **Classes.** A package that exposes a class cannot generate docs at all:
  `checkExport` refuses it as `CLASS IN DOCS`, an error added with D121
  that says the format question "is still open". `core` exposes 11 classes,
  in `Basics` (`Num`, `Integral`, `Fractional`, `Eq`, `Ord`,
  `Appendable`), `Inspect`, `Inbound`, `Outbound`, `Migrate` and `Bitwise`.
  `browser` declares 2, which it does not expose.
- **Instances.** `classes.md` §2.4 says a type's class set "is published
  with the type", and D139 says that set is its instances. `core` declares
  92 instances, `os` 3, and `beam` and `crypto` one each. None is in
  `docs.json`, so a reader cannot learn whether a type can be a `Dict` key.
  This said that `geng package diff` compares instances from the interface.
  It compared none until Dnene221 (`m4-self-host.md` §SH69).
- **Targets.** A value implemented by an `@extern` exists only on the
  targets it names. `node`'s 84 externs are all JavaScript, `os`'s 71 are
  all C, and `beam`'s 32 all Erlang. `core` has 21 JavaScript, 17 C and 21
  Erlang externs beside 326 `@prim` uses that the compiler provides on
  every target. A package's `[platform]` says which runtime it targets, but
  nothing in `docs.json` says, for a value, "JavaScript only". An LLM is
  most likely to get this wrong, since Gren and Elm have one target.
- **Costs.** 33 of `core`'s module comments carry a `## Costs` section in prose
  (D375's "costs what it costs, named at the call"). It reaches `docs.json`
  as part of the comment, with no structure, which is enough for a reader.

## DC5 · How good the documentation is, where it can be measured

From the 11 packages whose `docs.json` was generated, plus the hosted
libraries that also build:

| package | values | types and aliases | comment under 8 words | has a code block | block shows its result |
|---|---|---|---|---|---|
| `crypto` | 100 | 50 | 62 (61 empty) | 0 | 0 |
| `test` | 99 | 16 | 14 | 41 | 6 |
| `protobuf` | 51 | 9 | 22 (20 empty) | 6 | 0 |
| `url` | 35 | 6 | 7 (4 empty) | 31 | 8 |
| `stream` | 33 | 5 | 5 | 0 | 0 |
| `log` | 16 | 2 | 13 | 1 | 0 |
| `test-tasks` | 13 | 5 | 2 | 0 | 0 |
| four runners | 15 | 6 | 0 | 2 | 0 |
| `gren-toml` | 121 | 32 | 40 (2 empty) | 29 | 16 |
| `gren-civil-time` | 48 | 4 | 14 | 36 | 36 |
| `gren-argparse` | 36 | 14 | 8 | 11 | 0 |

"Empty" is a doc comment with no words: `crypto`'s 61 are its 31
`import…Key` and 30 `export…Key` functions, whose module comment describes
them as a family. "Shows its result" counts a code block with a
line using `==` or `-->`, the forms a doc-test could check (§DC9 piece 5).

For the packages that do not generate, from their sources' doc comments on
annotated definitions:

| package | doc-commented values | with a code block | block shows its result |
|---|---|---|---|
| `core` | 862 | 446 | 342 |
| `node` | 155 | 44 | 2 |
| `os` | 132 | 28 | 2 |
| `beam` | 64 | 29 | 0 |

`core` has the examples: 342 that state their answer, which a doc-test
could hold. Whether they are right today was not measured.

## DC6 · How big it is, for an LLM

Rough token counts, at four bytes a token:

| what | tokens |
|---|---|
| all 11 generated packages' docs, rendered as signatures and comments | about 44,000 |
| the same, signatures only | about 9,100 |
| `core`'s doc comments, from source | about 109,000 |
| `node`, `os`, `beam`'s doc comments, each | about 12,500 |
| `core`'s signatures, from source, private ones included | at most 19,500 |

So the standard library's full documentation is about 200,000 tokens, too
much to hand an LLM at once. Signatures alone for all of it are about
35,000, which can be given at once but is wasteful. The usual shape for a
language model is an index first, and lookups as it needs them: package
and module names with one line each, which for 16 packages and about 110
modules is a few thousand tokens, then `geng doc Module` or
`geng doc Module.value` for what it is about to use.

## DC7 · Error-message links

`Reporting/Doc.hs`'s `link` and the front end's `Terminal.Help.makeLink`
build `https://github.com/gren-lang/compiler/blob/<version>/hints/<name>.md`
from the fork's own version, 0.6.6. The links, built at 24 places in the
compiler and the front end, point at upstream Gren's repository at a tag of Geng's numbering, so
they name a Gren release's hints, not Geng's. The fork's `hints/` has 15
pages. Two are for things Geng deleted, `repl.md` (D410) and
`port-modules.md` (D279). Every docs mistake links `hints/docs.md`, which is not
among them.

A `geng help hint <name>` that prints the page from the binary fixes all
three: it is offline, versioned with the compiler, and the hint set can be
checked at build time against the names the reports use.

## DC8 · Module names two packages expose

`geng doc Name` reaches further than an import does: indirect dependencies,
standard packages a project does not depend on yet, and no project at all.
A module name two packages expose is an `AMBIGUOUS IMPORT` for a project
(`Reporting/Error/Import.hs`), but a doc lookup can meet it anyway.

Proposed rules:

1. **An unqualified name is looked up as the project would import it**, by
   the compiler's own resolver, at the lock's versions. In the code being
   written that is never ambiguous. If the project itself has the
   clash, the lookup reports the same `AMBIGUOUS IMPORT` the build does.
2. **A qualified form always works**: `geng doc <package> <Module[.value]>`,
   the package recognised by its `/` or by being a standard package's bare
   name. `<package>@<version>` outside a project.
3. **Outside the project's scope, one match is shown** with a line saying
   it is not a direct dependency and the `geng package install` that makes
   it one.
4. **Several matches are listed, never chosen between**, each with its
   package, its summary, and the qualified command, with a distinct exit
   status and `{"ambiguous": [...]}` under `--json`. A rule such as "the
   standard package wins" would show an LLM the wrong API without saying so.
5. **Every listing names the package**: search results, type search, and
   the index.
6. **The standard library's module names are unique**, held by a gate,
   so unqualified help works with no project.

Measured 2026-12-04: the 205 module names under `packages/` and `vendor/`
had two in common, `BigInt` and `BigDecimal`, between `core` and the
vendored `gilramir/gren-bignum`. Dgmk30 had already moved both into `core`;
the checkout was left behind. Gilbert retired gren-bignum's `geng` branch
the same day (`19546463`), and the 205 names now have none in common.

## DC9 · The pieces proposed, in order

1. **Make `geng docs` work on the standard library.** Fix §DC3's crash.
   Decide how a class and an instance appear in `docs.json` (§DC10 Q1) and
   lift `CLASS IN DOCS`. Add `@docs` lines for §DC2's 12 small gaps.
   Document `browser` or decide what of it ships. Then a gate: every
   standard package generates its docs, so a gap is found when it is made.
2. **Targets in `docs.json`.** Each module's targets, from its externs and
   the modules it names; §DC13 found the grain is the module, not the value.
   This is the field most worth having for an LLM.
3. **`geng doc` for lookup.** It takes a package, a module, or a
   module's value, as resolved by §DC8. It renders the module comment, signature,
   constraints, refinements, ownership, targets and instances. Coloured text
   to a terminal, markdown when piped, `--json` for tools. Name search, then
   search by type.
4. **`geng help <topic>` and `geng help --llm`.** A language guide built
   into the binary, written as what Geng changes from Elm and Gren, since
   that is what an LLM half knows. It takes in `docs/user/`'s pages and the
   hint pages (§DC7). `--llm` prints the syntax summary, the package and
   module index, and how to use `geng doc`, under a size a gate holds
   (§DC6: the index is a few thousand tokens; the summary a few thousand
   more).
5. **Examples that are checked.** The code blocks in the language guide are
   compiled by a gate. Doc comment examples that show their answer
   (§DC5: 342 in `core`) run under `geng test`, on each target.
6. **`geng init` tells an agent.** It writes a short `AGENTS.md`: run
   `geng help --llm` first, `geng doc` before guessing an API.
7. **HTML**, from the same data, for the website (D1067).
8. **An MCP server**, only if agents with a shell turn out not to be
   enough.

Each piece starts as its own survey section here, measured, as this one did.

## DC10 · Questions for Gilbert

1. **How a class and its instances appear in the documentation.** The
   proposal: a class gets an entry beside a module's types, with its
   methods and their signatures; each type lists the instances its module
   declares (D139's class set), and each class lists the instances the
   package declares for it. Whether derived instances (`@derive`) are
   listed apart from written ones.
2. **The command names.** `geng docs` writes `docs.json` today; `geng doc
   Name` would read. Two commands one letter apart is a trap. The proposal,
   since nothing has users (no-migration): `geng doc` reads, and writing
   `docs.json` moves under `geng package docs`, beside `validate` and
   `diff`, which is the only time a package author needs it.
3. **`browser`.** 155 of its 167 exposed names are undocumented. Document it
   before the alpha, or ship it marked unstable, or leave it out of the
   standard library for now.

### DC10.1 · Gilbert's answers, 2026-12-04

Gilbert took all three proposals.

- **Dgmk43 · A class and its instances are documented.** A class is an
  entry beside a module's types, with its methods and their signatures.
  Each type lists the instances its module declares, which is D139's class
  set. Each class lists the instances its package declares for it.
  `CLASS IN DOCS` leaves the compiler. How an instance is shown is Dgmk46.
- **Dgmk44 · `geng doc` reads, and `geng package docs` writes
  `docs.json`.** `geng docs` goes, with no alias, since nothing has users.
- **Dgmk45 · `browser` is documented before the alpha** (D1067): its 155
  undocumented names get doc comments and `@docs` lines, and the standard
  library's docs gate (§DC9 piece 1) holds it with the rest.
- **Dgmk46 · An instance is shown by how it came to be, and the two kinds a
  reader cannot predict carry words** (Gilbert, 2026-12-04, after hearing
  the three origins out). `docs.json` records each instance's origin:
  `implicit` (a transparent type's, D139: structural over what the reader
  can see), `derive` (`@derive` on an abstract type: structural over what
  the reader cannot see), or `written`. It records the instance's context,
  as `(Eq k, Eq v) => Eq (Dict k v)` has. `geng doc` gives implicit ones
  one line, and says why a class is missing; it lists derived ones as
  derived, and written ones with their doc comment. **A written instance
  needs a doc comment** (`{-| -}` before `instance`, which the parser
  already accepts and dropped), and **a `@derive(Ord)` type's own doc
  comment needs a line starting `Ordering:`**, since its order follows a
  representation the reader cannot see. Gilbert chose that over a second
  `@derive` line with its own comment, which would have been new syntax.
  `geng package docs` refuses either gap. `geng package diff` is unchanged:
  a change of origin changes behaviour, not the class set.

## DC11 · Piece 1, built: `geng docs` on the standard library

Built 2026-12-04 on gmktec7. Every one of `releasing.md` §RL3.1's sixteen
standard packages now generates its `docs.json`, and the `docs` gate
(`harness/docs.py`, the twentieth) holds them to it. The command was still
`geng docs` when this was built; §DC12 renamed it.

**The crash (§DC3).** `Basics` exposes operators whose body is a class
method (`(+)` is `Num`'s `add`), and `checkExport` looked their definition up
among the module's top-level values, where a method is not. An operator now
says which method it is: a binop in `docs.json` carries `method`, the class
and the method's name, and its comment is empty, since the words are the
method's class's. Eight of `Basics`' operators are methods: `==` (`eq`),
`++` (`append`), `+`, `-`, `*` (`add`, `sub`, `mul`), `/` (`fdiv`), `//`
(`idiv`), `^` (`pow`).

**Classes and instances (Dgmk43, Dgmk46).** `CLASS IN DOCS` is gone. A module's
entry has `classes` (name, parameter, comment, methods with their types) and
`instances`: class, type, context, origin (`implicit`, `derive`, `written`)
and the comment. Each field is written only when it is not empty, so a
package with neither has the same `docs.json` it had. An instance is listed
by the module that declares it when a reader of the package can name both
its class and its type: a private type's instance is not listed. `core`'s
docs have 11 classes and 155 instances: 87 written, 58 implicit, 10 derived.

The parser read the `{-| -}` before `instance` and dropped it. It now keeps
it beside the instance's region (`YesDocs` gains a list), and the canonical
`Instance` records its region so the two meet. A written instance with no
comment is refused as `NO DOCS`; an abstract type that derives `Ord` with no
`Ordering:` line in its own comment is refused as `NO ORDERING`. Meeting the
first took 84 comments in `core` (46 in `Basics`, 14 in `Inspect`, 8 in
`Bitwise`, the rest one to three a module), 3 in `os`'s `Os.Path`, and one in
`beam`'s `Beam.Process`. The second took two lines, on `Time.Posix` and
`Time.Duration`, the only two abstract types in the standard library that
derive `Ord`.

**Contexts, which §DC4 did not see.** Neither a value nor an operator carried
its constraints: `Array.sort : Array a -> Array a` was written without
`Ord a =>`, so the docs said something false. A value and a binop now carry
`context`; 39 of `core`'s values have one.

**`geng package diff` missed constraints.** It compared types without their
contexts, so adding `Ord a =>` to a value was reported as no change, and a
caller whose element type had no `Ord` broke under a PATCH release. Two values
are now the same only when their contexts are too, with the variables
renamed as the types' are: `corpus/refine/semver/context` adds a
constraint and must be MAJOR, and `context-renamed` renames constrained
variables and reorders a context and must be PATCH. The diff shows the
context. It still does not compare instances from `docs.json`; it reads them
from the interface, as before (§DC4).

**The small gaps (§DC2).** `@docs` lines for `Bytes`' three names,
`Unicode.version` (and `scripts/unicode-tables.py`'s template, which had
drifted from the checked-in file: it lacked the `## Costs` section and
"It costs O(1)."), `node`'s two `FileSystem` names, `os`'s six in
`Os.Process`, and `beam`'s three in `Beam.Application`.

**`browser` (Dgmk45).** 26 names were undocumented: 19 in `Html.Events`, 7
in `Browser.Events`. Every other exposed name had a doc comment and lacked
only an `@docs` line, which is what §DC2's 155 counted. `Html`, `Html.Attributes`,
`Html.Events`, `Browser.Events` and `WebSocket` now have grouped `@docs`
sections, in Elm's grouping for the first three.

**The gate.** `harness/docs.py` copies each standard package out of the tree
with its dependencies as `[sources]` paths and runs `geng docs`. Then it
checks five things in `core`'s `docs.json` that only `core` can show, and
runs `corpus/docs/`: one accept fixture with every origin, a class, a
constrained value and a private type's instance, and two reject fixtures,
one for each refusal. Changing the fixture's `Ordering:` line's words fails it,
and so does misspelling `Ordering:`. It takes about two minutes.

**Left as they were.** Nine packages in the tree that are not standard still
do not generate, as in the survey: `beam-backend`, `c-backend` and `refine`
have modules with no module comment (`NO DOCS`), and `compiler-common`,
`compiler-node`, `core-wire`, `own`, `gren-format-lib` and `gren-unit-node`
expose names their `@docs` lines leave out. The gate does not run them.
The comments moved `core`'s lines, so `corpus/refine/core/expected.txt` was
recorded again: the same 808 goals, all proved, at new positions, and the
fork's `core-proved` names the new `core` (§RF27, `m4-refine-wrap.md` §WR94).
Until it did, every other `refine` case checked `core`'s goals itself and
failed with them in its report, which is how a stale fingerprint looks.
For the same reason `core-golden`'s digests moved for four of `core`'s
modules, `Array`, `Bytes`, `String` and `Json.Value`: their Core was dumped
from `core` before and after this change, and the only lines that differ are
the `at line:col` of local signatures, which the comments moved down. The
digests were recorded again.
The `core` and `node` modules this touched were not `geng fmt`-clean before
the change either (`core` keeps a layout of its own), and are left so.

## DC12 · Dgmk44 built: `geng package docs` writes `docs.json`

Built 2026-12-04 on gmktec7. The command that writes `docs.json` is `geng
package docs`, beside `validate`, `bump` and `diff`; `geng docs` is gone, with
no alias, and answers `I don't recognize this command: docs`. `geng doc`, the
reader, is §DC9's piece 3 and is not built, so nothing answers to it yet. Its
help says what it refuses: a name left out of `@docs`, an instance with no
comment, an abstract `Ord` derivation with no `Ordering:` line.

What named the old command now names the new one: `harness/docs.py` and
`harness/own.py`, which run it; `docs/user/affine.md`,
`docs/user/refinements.md`, `docs/packaging.md`, `harness/README.md` and
`CLAUDE.md`, which describe the tool as it is. Where the user guide said `geng
docs` *prints* or *says* a function's facts, it now says they are written into
the documentation, since `geng package docs` writes JSON and reading it is
piece 3's. Dated records (`m4-own.md`, `m4-refine.md` and the rest) keep the
name they were written with.

The ownership checker's `generic-many` refusal told the reader that `geng docs`
says which type parameters a function may keep twice. It now says a package's
documentation, which `geng package docs` writes, says so. The six `corpus/own`
cases that quote it were recorded again, and differ only in that sentence;
`bench/owned-pages/refusals.txt` is a dated measurement against puritty
60a4d07 and keeps the words it was measured with.

**A stock bug the rename showed.** `geng package docs --help` gave its usage
as `geng docs`, and every `package` command did the same (`geng package diff
--help` said `geng diff <one-of>`): `Cli.Parser.withPrefix` handed the command
the program's name without the prefix. Stock Gren 0.6.6 does it too (`gren
package validate --help` says `gren validate`, which is refused), and the issue
tracker does not have it, so it is written up as
`docs/upstream/compiler-node-prefixed-command-help-drops-the-prefix.md`, filed
as compiler-node#19 the same day. The fork's `compiler-node` passes the prefix with the name; its parser
suite gains a test for it, which failed before the change, and counts 76.

## DC13 · Piece 2, surveyed: which targets a module can be built for

Surveyed 2026-12-04 on gmktec7. §DC9 proposed "each value's targets, from its
externs and what it calls". What the compiler does says that is the wrong
grain.

### DC13.1 · The rule is per module, and it is already in the compiler

*No longer: since Dnene263 (`m6-availability.md` §AV5) a build is decided by the
values it reaches. `docs.json` still has a module's targets as below until
§AV10's step 4 gives each export its own.*

F1 and D320 (`m1b-manifest.md` §MF9) decide a build's targets a module at a
time. `Core.Target.reached` takes the modules a program names a value or a
constructor of, then every module those name, and so on; `Generate.checkTarget`
refuses the build (`EXTERNS DO NOT SERVE THE TARGET`) if any of them has an
extern with no row for the target and no Geng body, whether or not anything
calls it. A value's targets are therefore its module's, and a per-value field
would say a value works where the build refuses it.

Checked with the compiler: a `beam` application whose `Main` names
`Stream.Log.line`, a function with no extern of its own, is refused, naming
`Stream`'s 16 externs, all `js`; one that names `Log.log` builds.

What a reader needs is, for each module, the targets a program that uses it
can be built for: the intersection of `Core.Target.moduleTargets` over the
modules `reached` from it. Both functions exist and read Core, which the docs
build already has for the package and its dependencies, so the field costs
no new analysis.

### DC13.2 · What the standard library serves, measured

The table is the compiler's own answer: the `docs.json` that §DC14 has
`geng package docs` write, which computes it with `Core.Target` over each
package and its dependencies. The survey's first measurement read Core dumps
with a parser of its own, which missed every `@externPure` (the dump writes
`extern pure name`), and so had `Os.Path`, `FileSystem.Path` and the modules
that name them serving every target; the compiler's answer replaced it.

| package | runtime | `target` declared | exposed modules | what they serve |
|---|---|---|---|---|
| `core` | any | no | 45 | every target |
| `url`, `log`, `protobuf`, `test`, `test-tasks` | any | no | 19 | every target |
| `crypto` | any | no | 1 | `js`, `wasm` |
| `stream` | any | no | 2 | `js`, `wasm` |
| `node` | node | no | 11 | `js`, `wasm` |
| `test-runner-node`, `test-tasks-node` | node | no | 2 | `js`, `wasm` |
| `browser` | browser | `js`, `wasm` | 7 | 6 `js`, `wasm`; `Command` every target |
| `beam` | beam | `beam` | 10 | 7 `beam`; `Beam.Server`, `Beam.StateMachine`, `Beam.Worker` every target |
| `test-runner-beam` | beam | no | 2 | `beam` |
| `os` | os | `native` | 9 | `native` |
| `test-runner-os` | os | no | 1 | `native` |

What the table shows that nothing a reader sees today says:

- **`crypto` and `stream` say `runtime = "any"` and serve only `js`.** All 30 of
  `Crypto`'s externs and all 16 of `Stream`'s have a `js` row and nothing else.
  `state-of-geng.md` records it; their manifests do not, and since neither
  declares `target`, §MF9's check (`TARGET DOES NOT MATCH THE EXTERNS`), which
  runs only on a declared `target`, never sees it. A native program that adds
  `crypto` learns at its first build.
- **Eight exposed modules have no extern of their own and are limited by a
  module they name:** `Stream.Log` (by `Stream`), `Browser`, `Html` and
  `Html.Attributes` (by `VirtualDom`), `Os.Error` (by `Os.Path`'s one `c`
  extern), `Test.Runner.Node` and `Test.Task.Node` (by `node`'s `Node` and
  `FileSystem.Path`), and `Test.Runner.Os` (by `os`'s `Os.Env`). The reason is
  in another module, so the docs name it.
- **A runtime is coarser than its modules.** `browser`'s `Command` and the three
  `Beam` behaviours serve every target. A program for another runtime still
  cannot depend on their packages (`INCOMPATIBLE RUNTIME`), so for these the
  module's targets are true and the package's runtime is what binds.

### DC13.3 · `geng package diff` does not compare targets

`Deps/Diff.hs` has no notion of a target. A module that gains an extern
with only a `js` row stops serving `beam` and `native`, which breaks every
program built for those, and the diff calls it PATCH unless the package
declares `target`. It is §DC11's missing constraints again, one level up.

### DC13.4 · Found on the way: `--output=/dev/null` skips the target check

`geng make Main --output=/dev/null` answered `Success!` for the `beam`
application above that names `Stream.Log`; with a real output path the same
build is refused. `/dev/null` stops before code generation, and the target
check is the first thing code generation does (`Generate.checkTarget`), so a
check-only build passes a program that cannot be built. The harness built
with `/dev/null` at first and saw nothing. It is in the register; the fix is
to run `checkTarget` when there is nothing to write as well.

### DC13.5 · What is proposed

1. **`docs.json` carries each module's targets**, as what a program that uses
   it can be built for, with the modules that limit it when they are not the
   module itself (`"targets": ["js", "wasm"], "limitedBy": ["Stream"]`), and
   the package's, as the union over its exposed modules. Not per value
   (§DC13.1). `geng doc` shows it in a module's heading, beside the package's
   runtime; an LLM reads it before it writes an import. It is computed against
   the dependencies the docs were built with, as every other fact in
   `docs.json` is.
2. **A package whose externs serve less than its runtime implies must declare
   `target`.** `any` implies every target, `node` and `browser` `js` and `wasm`,
   `beam` `beam`, `os` `native`. Today only `crypto` and `stream` fail it.
   Declaring it turns §MF9's check on for them, so the manifest says what the
   externs do and a later `c` or `erlang` row is a declared change.
3. **`geng package diff` compares each exposed module's targets**: one lost is
   MAJOR, one gained MINOR. The docs carry the targets after (1), so the diff
   reads them from both versions' `docs.json`, as it reads values.

A rule per value, so that a portable function in a module that names a `js`
one could be used on `beam`, is not proposed: it changes F1's rule for the
build, not only for the docs, and the eight reach-limited modules are a
package's own layers over its one platform module (`VirtualDom`, `Stream`,
`Os.Path`) or test runners for one runtime. If one is ever wanted portable, the
remedy is to move it out of what limits it.

### DC13.6 · Questions for Gilbert

1. Targets per module in `docs.json` and `geng doc`, with what limits them,
   rather than per value (§DC13.5 item 1)?
2. Must a package whose externs serve less than its runtime implies declare
   `target` (item 2), which today means `crypto` and `stream` each gain a
   `target = ["js", "wasm"]` line?
3. Should `geng package diff` call a lost target MAJOR and a gained one MINOR
   (item 3)?

### DC13.7 · Gilbert's answers, 2026-12-04

Gilbert took all three proposals.

- **Dgmk47 · A module's targets are documented, not a value's** (since
  Dnene263 a value's are too, and `limitedBy` is gone: `m6-availability.md`
  §AV9.1). `docs.json`
  gives each module the targets a program that uses it can be built for, and
  the modules that limit them when they are not the module itself; the package
  has the union over its exposed modules. `geng doc` shows them in a module's
  heading.
- **Dgmk48 · A package whose externs serve less than its runtime implies must
  declare `target`.** `any` implies every target, `node` and `browser` `js`
  and `wasm`, `beam` `beam`, `os` `native`. A package that does not declare
  one is refused when it is built, as §MF9 refuses a declared `target` that
  does not match. `crypto` and `stream` declare `target = ["js", "wasm"]`.
- **Dgmk49 · `geng package diff` compares each exposed module's targets:** a
  target lost is MAJOR, one gained MINOR.

## DC14 · Piece 2, built: targets in `docs.json`, `target` required, and the diff

Built 2026-12-04 on gmktec7. The first and the third are by value since
2026-12-29, `m6-availability.md` §AV9.1.

**Dgmk47.** `geng package docs` gives each module `targets`, and `limitedBy`
when another module limits them, each limiting module by its package and its
name (§DC8). `Docs.withTargets` computes both from the Core of the package's
own modules and its dependencies' (`Details.loadCores`), with `Target.reached`
and `Target.moduleTargets`, the functions the build refuses a target with, so
the documentation and the build cannot disagree. A module whose Core is not in
hand, and a `docs.json` written before the field, have none. §DC13.2's table is
this output.

**Dgmk48.** The front end sends the backend, with a package's outline, its
runtime and the targets that runtime implies (`Compiler.Runtime.impliedTargets`
in `compiler-common`) when it declares no `target`; the backend could not
compute them, since it is told `beam` and `os` as `node`. `Outline.TargetRule`
is `Declared` (its externs must serve exactly that, as before) or `Implied`
(they must serve at least that), and `Details.targetDrift` refuses the second as
`TARGET NOT DECLARED`, naming the runtime, what it builds for, what the
externs serve, the externs that are why, and the line to write. It runs where
§MF9's check runs: a dependency when it is compiled or read from the cache, and
a package built as the project. `crypto` and `stream` declare
`target = ["js", "wasm"]`; no other package in the tree failed it.

**Dgmk49.** `Deps.Diff.ModuleChanges` has the targets a module lost and gained,
from both versions' `docs.json`: lost is MAJOR, gained MINOR, and `geng
package diff` prints them under the module (`No longer builds for: beam,
native`).

**Tests.**

- `corpus/docs/accept/targets` is a package with a `js`-only `Clock`, a
  `Stamp` that names it, and a `Pad` that names nothing, so its three modules
  serve `js` and `wasm`, the same limited by `Clock`, and every target.
- `corpus/docs/reject/target-not-declared` is `Clock` with `runtime = "any"`
  and no `target`.
- `accept/instances` gains its module's targets line.
- `corpus/refine/semver/target-lost` and `target-gained` keep a `js`-only
  `Clock` in both versions and change whether `Refined` names it, so the
  module's targets move while the package's do not: MAJOR and MINOR. For them
  a semver case may now carry a `src/` of shared modules and a `platform.txt`.
- The `docs` gate checks that every module of `core` serves every target, and
  that `Stream.Log` serves `js` and `wasm` because of `Stream`. A `core` module
  doctored to `js` fails it.
- `oracle` failed `semver/context-renamed` from piece 1 on, and failed
  `target-gained` too, because each case's diff asks Z3 nothing: neither version
  has a refinement. A semver case with no ` where ` in either version may now ask
  nothing. One that has a refinement and asks nothing still fails.

**The gates** (all but `fmt-fuzz`, since the syntax is unchanged): 16 of 19
passed in the sweep, and the three that failed are accounted for.

- `oracle`: the two semver cases above, now passing (9 of 9 semver cases).
- `run`, `reject/application-target-mismatch`: Dgmk48 refused its fixture
  package `js-clock`, `runtime = "any"` with one `js` extern, before the
  application's target check could run. The case is about that check, so its
  package now declares `target = ["js", "wasm"]`, and it passes on `geng-hs`,
  `geng-beam` and `geng-c`.
- `run`, `accept/os-write-some-windows` on `geng-c-windows`: it timed out in
  the sweep, and again alone, three times, with Wine's orphans cleared. It is
  the Wine timing `m3-os.md` §OS56 and §OS57 record. This change touches no
  backend and no `os` code.
- `scaling`: `source/declarations` `chain` `native-make` at 64,000 timed out at
  a load of 20 to 29, and the `source` family rerun alone passes, 0 failures.
- `wire`'s two reports moved by a few counts, and are committed as the gate
  wrote them.

Every other package in the tree with externs and no `target` is built by a gate
that passed: the standard ones by `docs`, and six `os` packages under
`corpus/accept/` by `run` on the C targets.

## DC15 · Piece 3, surveyed: `geng doc`, the reader

Surveyed 2026-12-04 on gmktec7. §DC9 piece 3: `geng doc` takes a package, a
module, or a module's value, resolved as §DC8 proposes, and shows it as
coloured text to a terminal, markdown when piped, or JSON with `--json`. Then
name search, then search by type.

### DC15.1 · Where the documentation comes from

- **The project's own modules:** `geng package docs` builds them, and refuses
  any gap (`NO DOCS`, a name `@docs` leaves out, a value without a comment).
  It refuses an application too.
- **A dependency's modules:** their docs are already computed as the package
  compiles (`Details.crawlModule` with `DocsNeeded`), then thrown away.
  `DepArtifacts` keeps interfaces, Core and kernels, and no docs. A module that
  fails one of the checks above gets no docs at all (`makeDocs` answers
  `Nothing`), and its targets are not computed.
- **Outside a project, only `core`.** The front end finds `core` beside its
  install, or at `GENG_CORE` (`Main.findCore`). Every other package reaches
  the backend through a project's resolution. Dnene8 ships the standard library
  inside the toolchain, but finding it relative to the toolchain is §RL8 step 2,
  not built yet.

### DC15.2 · Measured

| what | measured |
|---|---|
| node starting the front end (`geng --help`) | 0.16 s |
| a no-op `geng make` of a one-module application: resolve, load the cached dependencies, build nothing | 0.71 s |
| `geng package docs` on `core`, warm | 1.35 s |
| the standard library's 16 `docs.json` | 1.1 MB in all; `core`'s 527 KB |
| `core`'s cached artifacts (interfaces, Core) | 2.48 MB |

- **Nine packages in this tree would show nothing** under a strict reader
  (§DC11): `beam-backend`, `c-backend` and `refine` have a module without a
  module comment, and six expose names their `@docs` lines leave out. A
  package's first versions are mostly like that. The strict checks exist for
  publishing, and a reader does not need them.
- **The front end has all it needs to read and render:** `core`'s
  `Json.Decode`, the compiler's colour rule (an interactive terminal and no
  `NO_COLOR`), and the resolved project's outlines, which say which package
  exposes which module, as §DC8's rule 1 needs.
- **Types in `docs.json` are strings, fully qualified**
  (`(a -> Basics.Bool) -> Array.Array a -> Basics.Bool`). Showing them as a
  reader writes them (`(a -> Bool) -> Array a -> Bool`) takes a parse. Search
  by type takes the same parse, plus a normal form, so that the order of
  arguments and the names of type variables do not matter.

### DC15.3 · What is proposed

1. **Dependencies keep their docs.** `DepArtifacts` gains each module's
   `Docs.Module`, with its targets (§DC14), in the cache file beside the
   interfaces. That is about a fifth more bytes for `core`, and no more
   compiling: the docs are already made and discarded today.
2. **The reader never refuses.** For `geng doc`, a module's docs are made
   leniently. A missing module comment or value comment is absent and shown as
   such. A name the `@docs` lines leave out is listed after the others, under
   "not in the module's @docs". `geng package docs` keeps every refusal, since
   it is what publishing runs. The project's own modules are documented the
   same lenient way, and so is an application's.
3. **One backend run per lookup.** A backend command, `docs` with a `lookup`
   mode, prints the project's own module docs and every dependency's from the
   cache, as one JSON. The front end decodes that, finds the name, and
   renders it. That costs what a no-op make costs (about 0.7 s), with no new
   cache to keep consistent. A per-project cache can come later if 0.7 s turns
   out too slow for an agent's many lookups.
4. **The command:**
   - `geng doc`: the index. Every reachable package and module, one line each
     from the first sentence of its comment, with the targets.
   - `geng doc List`: a module, which shows its comment, then its classes,
     types and values in `@docs` order, each with its signature and comment.
   - `geng doc List.map`: one value, type, class or operator, with its
     signature, context, refinements, ownership and the module's targets. For
     a type, its instances by origin (Dgmk46). For a class, its methods and
     instances (Dgmk43).
   - `geng doc <package> [Module[.name]]`: §DC8's qualified form.
   - `geng doc --search map`: every name containing the word, each with its
     package and module.
   - `--json`, for tools, and the same output rules as everywhere else: colour
     to a terminal, markdown when piped.
5. **§DC8's rules, as proposed:** an unqualified name is looked up as the
   project would import it, and a clash is the build's own `AMBIGUOUS IMPORT`.
   Several matches are listed, never chosen between, with a distinct exit
   status and `{"ambiguous": [...]}` under `--json`. Every listing names its
   package.
6. **Tests.** A `corpus/doc/` of lookups with their expected output in all
   three forms: a module, a value with refinements and ownership, a class, a
   type with instances of all three origins, a module limited by another, an
   undocumented dependency, an ambiguous name, and a name not found. They are
   held by the `docs` gate. A second check reads every value of every
   standard module through `geng doc --json` and compares it with
   `docs.json`, so the reader cannot drop a field.

### DC15.4 · Questions for Gilbert

1. **Outside a project.** Until §RL8 step 2, only `core` is reachable without a
   project. Should piece 3 bring that step's part forward, finding the
   standard library beside `core`? Or should `geng doc` outside a project show
   `core`, and say that the rest of the standard library needs a project until
   the toolchain carries it? Recommended: the second. §RL8 step 2 decides the
   install layout, and the reader should not guess it.
2. **Search by type.** In piece 3, or after it as piece 3b, once name lookup
   and name search are in use? It needs a type parser in the front end and a
   normal form. Recommended: 3b.
3. **§DC8's rules** were proposed in the survey and not decided: lookup as
   the project imports, clashes listed and never chosen, every listing naming
   its package. Should they stand as written? Recommended: yes.

### DC15.5 · Gilbert's answers, 2026-12-04

Gilbert took the three recommendations.

- **Dgmk50 · Outside a project, `geng doc` shows `core`.** For anything else
  it says that the rest of the standard library needs a project until the
  toolchain carries it (§RL8 step 2, which decides the install layout). (2026-12-18: it does, and Dnene173, §DC25, shows the whole standard
  library outside a project.)
- **Dgmk51 · Search by type is piece 3b**, after lookup and name search are in
  use.
- **Dgmk52 · §DC8's rules stand as written.** An unqualified name is looked up
  as the project imports it. Several matches are listed and never chosen
  between. Every listing names its package.

## DC16 · Piece 3, built: `geng doc`

Built 2026-12-04 on gmktec7, as §DC15.3 proposed, with Dgmk50–Dgmk52.

**What it does.**

- `geng doc` with no name gives the index. It lists every package the project
  can reach (the project first, then direct, then indirect dependencies), each
  module on one line with the first sentence of its comment, and its targets
  when it does not serve every target.
- `geng doc Stamp` shows a module: its comment, with each `@docs` line replaced
  by the entries it names, in that order. Entries no `@docs` line names come
  after, under "Not in the module's @docs".
- `geng doc Shapes.above` shows one value, type, alias, class or operator:
  - its signature, unqualified (`Array a`, not `Array.Array a`), with its
    context;
  - its comment;
  - its refinements, by place (`argument 2 `x`: floor <= x`);
  - the module's targets and what limits them;
  - for a type or a class, its instances by origin (Dgmk46): implicit ones on
    one line, derived ones as derived, written ones with their words.
- `geng doc doc-clock` (a package by its full or its last name) lists its
  modules.
- `geng doc PACKAGE NAME` looks the name up in that package alone.
- `--search WORD` lists every module and name containing the word, exact
  matches first, each with its signature, module and package.
- `--json` answers each of these as JSON.
- On a terminal the output is coloured. Otherwise, or with `NO_COLOR`, it is
  markdown.

**Lookup rules (Dgmk52).**

- A name is looked up first as a module, then as a module's entry.
- One match in the project's own package or a direct dependency (`core`
  counts) is shown.
- Two or more such matches are listed with their packages, summaries and the
  qualified command to pick one. The exit status is 2, and `--json` gives
  `{"ambiguous": [...]}`.
- A match in an indirect dependency alone is shown with the `geng package
  install` that makes it direct.
- Nothing found exits 1 and suggests `--search`.

**Outside a project (Dgmk50).** `geng doc` makes an application with no
dependencies in a temporary directory and reads `core`. A name not in `core`
gets the answer that the rest of the standard library needs a project until
the toolchain carries it.

**How it is built.**

- `Docs.fromModuleLenient` makes a module's documentation without refusing
  anything:
  - a missing comment is empty;
  - an instance without its words is kept;
  - `exposing (..)` documents what the module declares;
  - a value with no annotation, which has no type to show, is left out.
  `fromModule`, which `geng package docs` runs, keeps every refusal.
- A dependency's documentation is made leniently as it compiles. It is kept in
  its cache file as `docs.json`'s bytes (`DepArtifacts._docs`) and carried in
  `Details.Artifacts`.
- The `docs` command's new `lookup` output builds the project's own package, if
  it is one, with `Build.KeepReadDocs`. It decodes each dependency's docs, adds
  targets from every package's Core, and writes one JSON to a file the front
  end names in a temporary directory.
- `Terminal.Doc` in the front end decodes that JSON, finds the name and renders
  it. A lookup takes about 0.5 s, as §DC15.2 measured.

**Found on the way.** The docs decoder dropped a qualified type's module
(`Src.TTypeQual _ _ name args -> Type name …`), so `Shapes.Circle` read back
as `Circle`. Stock Gren has the same line. Nothing in stock or in the fork
decoded `docs.json` until the lookup did, so the defect was invisible there and
is not reported upstream. The fork keeps the module now.

**Not built, and why.**

- Ownership facts. Only `geng package docs` runs the ownership checker (§OW33).
  A lookup shows facts when `docs.json` has them, which a dependency's does not.
- Dgmk46's "says why a class is missing" for an implicit instance. The docs
  record the instances a type has, not the ones it cannot have or the reason.
- An application's own modules. An application exposes none, so the lookup
  documents a package project's modules and an application's dependencies.
- Search by type (Dgmk51, piece 3b).

**Tests (the `docs` gate).**

- `corpus/doc/packages/` holds seven small packages:
  - `shapes`: a class, instances of every origin, and a refined value;
  - `clock`: a `js`-only module and modules over it;
  - `rough`: written without docs;
  - `left` and `right`: they expose the same module;
  - `outer` over `inner`.
- `corpus/doc/cases/` holds 17 lookups, each with its exit status and its
  answer as markdown and as JSON. Two also have the answer under a
  pseudo-terminal, coloured, with the colours removed for comparison.
  - The lookups cover a module, a value, a class, a type of each instance
    origin, a module limited by another, an undocumented package, an ambiguous
    name, a qualified one, an indirect one, a name not found, a search, a
    package, the index, and outside a project.
- For every standard package, an application of its runtime depends on it, and
  `geng doc --json` on each module must give what `geng package docs` wrote,
  ownership facts aside. A doctored `targets` fails it.
- All 16 standard packages and 21 lookup and docs cases pass.

**Gates.** Every gate but `fmt-fuzz` ran (Geng's syntax did not change), on
2026-12-04 at load 25–33. 17 of 19 passed. Three things timed out:
`accept/string-promoted` on `geng-c-gc`, which passes alone; the
`source/declarations` `chain` series at 64000 under `native-make`, whose two
series pass alone (14 counts); and two `geng-c-windows` cases, where
`wineboot --init` hangs on this machine's Wine prefix. That is known and fixed
on another machine, and the fix is not merged here yet.

## DC17 · Piece 4, surveyed: `geng help` and `geng help --llm`

Surveyed 2026-12-04 on gmktec7, against the fork at `5f0a1ef5`. §DC9 piece 4
asks for a language guide built into the binary, written as what Geng changes
from Elm and Gren. It takes in `docs/user/` and the hint pages (§DC7), and
`--llm` prints a syntax summary, the package and module index, and how to use
`geng doc`, under a size a gate holds.

### DC17.1 · What a person meets today

- **`geng help` does not exist.** It answers "I don't recognize this command:
  help", exit 1. Each command's `--help` exists (`geng doc --help` was written
  in piece 3).
- **`geng --help` introduces Gren**: "Hi, thank you for trying out Gren
  0.6.6", "working through <https://gren-lang.org/learn>", "Where it says
  `gren`, this compiler is `geng`", and "ask on the Gren Discord". The text is
  in `src/Terminal/Parser.geng`. The version is 0.6.6, where §RL4 makes it
  0.1.0.
- **Six more places send a Geng user to Gren's site:**
  - `terminal/Main.hs`: gren-lang.org/install.
  - `builder/src/Reporting.hs`: gren-lang.org/community.
  - `builder/src/Reporting/Exit.hs`: packages.gren-lang.org twice,
    gren-lang.org/community, gren-lang.org/learn.
  - `src/Terminal/Parser.geng:847`: packages.gren-lang.org.

  None of these sites knows Geng.

### DC17.2 · The hint links, counted

`D.link`, `D.reflowLink` and `D.makeLink` in the Haskell compiler, and
`Terminal.Help.makeLink` in the front end, build
`https://github.com/gren-lang/compiler/blob/0.6.6/hints/<name>.md`. There are
32 link sites, and they name 12 pages:

| name | links | the fork's `hints/` has it |
|---|---|---|
| `imports` | 7 | yes |
| `custom-types` | 5 | **no** |
| `bad-recursion` | 4 | yes |
| `docs` | 3 | **no** |
| `type-annotations` | 3 | yes |
| `implicit-casts` | 3 | yes |
| `recursive-alias` | 2 | yes |
| `missing-patterns`, `shadowing`, `infinite-type`, `init`, `import-cycles` | 1 each | yes |

- **8 of the 32 links lead nowhere**, even on Gren's site, which has no
  `custom-types` or `docs` page.
- **The other 24 lead to Gren's pages, at Gren's tag 0.6.6**, which describe
  Gren. A mistake met while writing this survey showed it: `String.length`
  does not exist in Geng, and its error ended "Read
  <https://github.com/gren-lang/compiler/blob/0.6.6/hints/imports.md> to see
  how `import` declarations work in Gren."
- **Five of the fork's 15 hint pages are linked from nowhere:**
  - `repl` and `port-modules` describe what Geng deleted (D410, D279).
  - `comparing-custom-types` and `comparing-records` are Elm's answer to
    comparing without classes, which Geng has (D10, D121).
  - `optimize` explains `Debug` under `--optimize`, which §S8 changed.
- **All 15 pages mention Gren or Elm** (3 to 16 times each), in 9,313 words.

### DC17.3 · What there is to take in

- **`docs/user/`** has eight pages, 34,327 words: `affine`, `checks`, `memory`,
  `native`, `performance`, `profile`, `quadratic` and `refinements`. They are
  written for a user, but they cite the design documents 116 times (`[…]:
  ../m4-own.md`) and decision numbers 281 times (`affine.md` 91,
  `refinements.md` 73). A binary carries neither, so a page printed from it
  points at nothing. `refinements.md` alone is 11,695 words.
- **No guide to the language exists.**
  - The nearest is `state-of-geng.md` §2, "The language: Gren, and what
    changed". It is a review written for the designer, last brought up to date
    2026-10-20, and it predates refinements, ownership, `geng doc` and the
    class documentation.
  - `syntax.md` is the decision record, not a guide.
  - Nothing tells an Elm or Gren programmer, in one place, what is new:
    - `main : Task Never {}`, `Console`, permissions minted by `initialize`;
    - classes, `@derive` and `instance`, sized integers, `BigInt`;
    - `@extern`, `geng.toml`, targets;
    - refinements and ownership;
    - no `exposing (..)`, no user operators;
    - `Debug` only in development.

### DC17.4 · Measured

- **The index for `--llm`.** `geng doc`'s index over the 16 standard packages
  (the union of the reader check's projects) is 109 modules in 12,580
  characters, 1,840 words: about 3,200 tokens, as §DC6 estimated.
- **Building pages into the binary costs nothing that matters.** The 23 pages,
  `docs/user/` and `hints/` together, are 254,280 characters. Made into one
  Geng module of string literals and built on node, they took a program from
  39,812 bytes to 339,546, built in 1.3 s, and needed one change: Geng writes
  a `\u` escape with braces (`\u{00a7}`), so the generator writes UTF-8 as
  it is. A string literal is portable, so this holds for a native front end
  too (§RL4): no file to find beside the binary, which §RL8 step 2 has yet to
  settle for `core`.
- **The front end has a renderer already.** Piece 3's `Terminal.Doc` renders
  headings, code, text and items as coloured text or markdown. A page of
  markdown needs only those four.

### DC17.5 · What is proposed

1. **`geng help`** lists the topics, each with one line, and says how to
   use `geng doc`. **`geng help <topic>`** prints a page from the binary,
   coloured on a terminal and markdown otherwise, as `geng doc` does. A
   topic not found lists the topics and exits 1.
2. **The pages live in the fork, under `help/`**, as markdown. A generator
   run by the build makes them a Geng module of strings, as measured. The
   topics:
   - `language`: **Geng for Elm and Gren programmers**, new, a few thousand
     words. It is the list §DC17.3 says nothing has, each change with a short
     example and the topic that says more.
   - The eight pages of `docs/user/`, moved, and rewritten to cite no design
     document and no decision number: a user cannot follow either.
     `docs/user/` keeps a line saying where they went.
   - `hint <name>`: the hint pages, rewritten for Geng. The 13 that are still
     true about the language get rewritten. `repl`, `port-modules` and the two
     `comparing-*` pages go. `custom-types` and `docs` are written, since links
     already name them.
3. **A link becomes a command.** `makeLink "imports"` prints
   `geng help hint imports` in place of a URL to Gren's repository. That works
   offline, matches the compiler's version, and needs no site.
4. **`geng help --llm`** prints, in order:
   - a syntax summary, the dense part of the `language` page;
   - the index;
   - how to use `geng doc` and `geng help`.

   In a project, the index is what `geng doc` lists. Outside one, it is
   `core` and the 16 standard packages' names and summaries, built in. A gate
   holds the whole to a budget, proposed at 12,000 tokens (48,000
   characters).
5. **`geng --help` and the six links to Gren's sites** say Geng, `0.6.6`
   stays until §RL4's renumbering, and each points at `geng help` or at
   `github.com/geng-language/geng` (Dnene10) in place of gren-lang.org.
6. **Tests:**
   - Every name a report links has a page, and every page is linked or listed
     as a topic. This is checked when the fork builds, so a dead link cannot
     ship.
   - `--llm` stays under its budget.
   - Expected output for `geng help`, a topic and a missing topic, as
     `corpus/doc/` holds for `geng doc`.
   - The `language` page's code blocks compile. That is piece 5 brought
     forward for this page alone, since a guide whose examples do not compile
     teaches the wrong language.

### DC17.6 · Questions for Gilbert

1. **`docs/user/` moves into the binary, rewritten without decision numbers
   or links to the design documents?** Or it stays here as it is, and the
   binary carries only the language guide and the hints.
2. **The language guide: I draft "Geng for Elm and Gren programmers" for
   your review?** Its examples are compiled by a gate from the start.
3. **The hint pages: rewrite the 13 and add `custom-types` and `docs`, with
   links printing `geng help hint <name>`?** Or drop Gren's hints and link
   only to pages written for Geng as they come.
4. **Where `geng --help` sends a person for help.** No Geng site or forum
   exists. The proposal is `geng help` and the repository's issues.

### DC17.7 · Gilbert's answers, 2026-12-04

Gilbert took all four proposals. He asked for the list of topics first, and it
was given as follows:

| `geng help …` | from |
|---|---|
| *(nothing)* | new: the topics, one line each, and how to use `geng doc` |
| `language` | new: Geng for Elm and Gren programmers |
| `refinements` | `docs/user/refinements.md` |
| `ownership` | `docs/user/affine.md`, named for what the checker and `geng doc` call it |
| `memory`, `native`, `performance`, `quadratic`, `checks`, `profile` | `docs/user/` |
| `hint <name>` | the fork's `hints/`, rewritten |
| `--llm` | generated: the syntax summary, the index, how to use `geng doc` |

- **Dgmk53 · `docs/user/` moves into the binary, rewritten for users.** The
  eight pages move to the fork's `help/` as the topics above. They cite no
  design document and no decision number, and keep what a user does and sees;
  the design history stays in the design documents. `docs/user/` keeps a
  pointer.
- **Dgmk54 · `geng help language`, "Geng for Elm and Gren programmers", is
  drafted for Gilbert's review, and a gate compiles its examples from the
  start.**
- **Dgmk55 · The hints are Geng's.** The 13 pages still true of the language
  are rewritten for Geng, and `custom-types` and `docs` are written. `repl`,
  `port-modules` and the two `comparing-*` pages go. A report's link prints
  `geng help hint <name>`, and a check made when the fork builds holds every
  linked name to a page.
- **Dgmk56 · `geng --help` and the six messages that sent a user to
  gren-lang.org point at `geng help` and the issues of
  `github.com/geng-language/geng`.**

## DC18 · Piece 4, built: `geng help`

Built 2026-12-04 on gmktec7, as §DC17.5 proposed, with Dgmk53–Dgmk56.

**What it does.**

- `geng help` lists the topics, each with its summary sentence, then the
  hints, `--llm` and `geng doc`.
- `geng help TOPIC` prints a page: `language`, `refinements`, `ownership`,
  `checks`, `performance`, `quadratic`, `memory`, `native` or `profile`.
- `geng help hint` lists the 13 hints, and `geng help hint NAME` prints one.
- A topic or hint that does not exist lists what does, and exits 1.
- A page is markdown when piped. On a terminal its headings and code are
  coloured and its fences dropped.
- `geng help --llm` prints a syntax summary, the index `geng doc` gives for
  the project, the standard packages the project does not reach with their
  summaries, and how to find more.
  - Outside a project it is 8,264 characters; in a project of every node
    package, 11,574. That is about 3,000 tokens, well under the 48,000-character
    budget the gate holds.
- `geng --help` introduces Geng and points at `geng help`, `geng doc` and
  `--llm`. Its last line points at the issues of
  `github.com/geng-language/geng` (Dgmk56).

**How it is built.**

- The pages are markdown in the fork's `help/`:
  - `help/<topic>.md` for the topics;
  - `help/hint/<name>.md` for the hints;
  - `help/llm.md` for `--llm`, with a `{{index}}` line;
  - `help/standard.txt` for the standard packages' checkouts.
- `scripts/help-pages.js`, which `build_front_end.sh` runs first, writes them
  into `src/Help/Pages.geng` as string literals. As §DC17.4 measured, nothing
  is read from disk at run time.
- The same script reads every hint link in the sources:
  - the Haskell `D.link` (its third string), `D.reflowLink` (its second) and
    `D.makeLink`;
  - the front end's `Terminal.Help.makeLink`.

  It fails the build when a named hint has no page (Dgmk55). Run with no
  pages, it listed all 32 link sites and 12 names, so the check can fail.
- `Terminal.Guide` renders pages and puts `--llm` together. `commandDoc`'s
  lookup became `withLookup`, which both `geng doc` and `geng help --llm` call.

**The pages.**

- **`language`** (1,371 words) is new: Geng for Elm and Gren programmers. It
  covers what stays, a program, numbers, classes, `inspect` and `Debug`,
  strings, externs, packages, refinements, ownership and smaller rules, each
  with an example.
- **`llm`** (523 words, plus the index) is the dense form.
- **The eight `docs/user/` pages** (Dgmk53) were rewritten into `help/`,
  34,327 words to 31,079. They cite no decision number, design document,
  gate, corpus path or machine name. `affine` is now `ownership`.
  - Each `docs/user/` file is now a pointer to its topic.
  - The two agents who did the rewrite flagged changes in substance, each
    checked:
    - `performance` said reusing an old builder "quietly copies". The
      compiler refuses it, as `ownership` says; compiled and confirmed.
    - Two rows about a quadratic parser and arrays set in a loop were made to
      agree with the prose below them.
- **The 13 hints** (2,989 words, against Gren's 9,313):
  - 11 of Gren's were rewritten for Geng: `imports`, `bad-recursion`,
    `type-annotations`, `implicit-casts`, `recursive-alias`,
    `missing-patterns`, `shadowing`, `infinite-type`, `init`,
    `import-cycles` and `optimize`.
  - `custom-types` and `docs`, which links named and no page had, are new.
  - `repl`, `port-modules` and the two `comparing-*` pages are gone.
  - §DC17.5 said "the 13 that are still true are rewritten". It is 11, plus
    the 2 new pages, 13 in all.
  - `optimize` is now linked, from the `DEBUG REMNANTS` refusal.

**The messages (Dgmk55, Dgmk56).**

- A link prints `geng help hint NAME` in place of a URL into Gren's
  repository.
- The seven messages that sent a user to gren-lang.org now point at
  `geng help`, `geng doc` or the repository's issues. §DC17.1 counted six;
  the `%` operator message was a seventh.
- 59 lines of error and help text said "Gren" where they meant the language,
  and now say "Geng". The two left are in a module's doc comment, which no
  user sees.
- Five messages said something no longer true and were rewritten:
  - The `DEBUG REMNANTS` refusal explained itself with `Debug.toString`,
    which Geng deleted. It now gives Geng's reason: `log` and `todo` are
    impure functions an optimizer may move or delete.
  - The import errors offered `exposing (..)` as an example.
  - The kernel-code message spoke of Gren's core team signing kernel code.
  - The `%` message linked Gren's `Math.remainderBy`, which Geng has as
    `Integral`'s method.
  - The implicit-casts notes named `round`, which is `Math.round`.
- Six standard packages' summaries said Gren: `core`, `node`, `test` and the
  three test runners. They now say Geng (`core` 38a1831, `node` 59d2067,
  `test` e76dc8d, `test-runner-node` bdc442b; the other two are here).
- 12 `corpus/reject/` recordings moved with this text, every changed line a
  link or the name. They were re-recorded, and all 154 reject runs on
  `geng-hs` pass.

**Piece 3, mended on the way.**

- A class's methods were neither found by `geng doc Basics.remainderBy` nor
  listed by `--search`. Both now find the method and show its class.
- A module's summary ran into a following heading ("Functions for doing math
  ## Costs"). It now stops at the first paragraph.
- The outside-a-project answer cited `releasing.md §RL8`, which a user cannot
  read; it no longer does.

**Tests (the `docs` gate).**

- `help/pages` checks that `src/Help/Pages.geng` is what `help/` makes. It
  failed when a page had changed and the module had not.
- `help/examples` compiles every `geng` block of `language`, `llm` and the
  hints. Each is wrapped in a module that exposes its names, and built under
  a `Main` to a real file, since `/dev/null` skips checks.
  - The other topics hold 70 `geng` blocks. 59 of them are fragments that
    rely on their page's context and do not compile alone; piece 5 has them.
- `help/llm` holds `--llm` to 48,000 characters, outside a project and in
  one of every node package.
- `corpus/doc/cases/` gains `geng help` cases: the list (on a pseudo-terminal
  too), a missing topic, the hint list and one hint. It also gains piece 3's
  method lookup and method search.
- 47 of 47 pass.

**The gate run** (every gate but `fmt-fuzz`, on gmktec7, 9,426 s): 16 of 19
passed, and the three failures were these:

- `refine`: `checks/does-not-compile` quotes the `imports` hint's link. It
  was re-recorded, and the only change is the link.
- `run`: two failures.
  - `reject/polymorphic-recursion`'s recording was shared with stock Gren,
    whose hint is a URL into its repository. The recording now holds Geng's
    wording alone. Stock is still held to refusing the case, and all 308
    reject runs on stock and `geng-hs` pass.
  - `geng-c-windows`: `wineboot --init` hung, as in §DC16. That is fixed on
    another machine.
- `scaling`: one timeout, `source/declarations` at 64,000 under the run's
  load. Alone, its 14 counts pass.

**Found, and left for a decision or a later piece.**

- **The standard library's own documentation cites the design.**
  - The 16 packages' `docs.json` hold 456 decision numbers, design-document
    names and section marks: 210 in `core`, 98 in `beam`, 69 in `os`.
  - `geng doc Debug` explains itself through `syntax.md` S8 and
    `representation.md` R5. `--llm`'s index shows "(geng-lang
    `m2-interop.md` D419, D422)" as a module's summary.
  - Some summaries still say Gren: "Turn JSON values into Gren values".
  - Dgmk53 covered `docs/user/`, not doc comments.
- **S6 and S7, `exposing (..)`, are decided and not enforced**, as
  `state-of-geng.md` §2.8 already records; `core` holds 39 of them. The
  `imports` hint and the guide say so: Geng's rule, and a later compiler will
  refuse it.
- **`geng init` cannot finish outside this tree**: nothing first-party is
  published (`state-of-geng.md` §2.9, §MF8.5). It also offers only `common`,
  `browser` and `node`, not `beam` or `os`.
- **`--output=/dev/null` skips the `Debug` refusal under `--optimize`**, as it
  skips the target check (§DC13.4). The real build refuses.
- **Only the toolchain's packages may declare an instance.** The `docs` hint
  first said otherwise, and a compile corrected it.

## DC19 · Dgmk57 · `geng help` reads its pages from disk

**Dgmk57** (Gilbert, 2026-12-04, after §DC18): "Instead of putting these
documents in the binary, can we install them on disk and the geng program
knows where to find them? Fire a dev workspace like ours, obviously it has
to look in a relative directory." ("Fire" is "for".)

This replaces §DC17.5's choice to build the pages in as string literals,
which §DC17.4 had measured as cheap. On disk, a page can be read, fixed or
added without rebuilding the compiler, and the binary carries no copy of
254 KB of prose.

**Where they are**, in the order the front end looks (`Main.findHelp`):

1. `GENG_HELP`, when it is set.
2. Otherwise `help/` beside the front end, found from the script's real path,
   as `findCore` finds `core` (D297). In a checkout that is the fork's
   `vendor/gren-lang/compiler/help/`, beside its `app`, from any directory and
   through a link.

An install has the same pages at `PREFIX/lib/geng/help`.
`release/tree/build.sh install` copies them there, and the `bin/geng` wrapper
sets `GENG_HELP` to that directory beside `GENG_BIN` and `GENG_CORE`. The
source tarball already held the fork's tracked files, `help/` among them.
`./build.sh check PREFIX` now runs `geng help hint imports` from an
unrelated directory first.

**What changed**:

- `Terminal.Guide.load` reads `help/*.md` (but `llm.md`) as the topics,
  `help/hint/*.md` as the hints, and `help/llm.md`. It takes each summary
  from the page, the paragraph after its title. A topic on `Guide`'s
  `topicOrder` list keeps its place; any other page follows, by name. So a
  page added on disk is listed without a rebuild.
- A directory that cannot be read is refused with exit 1. The message names
  the directory, the error, and `GENG_HELP`.
- `src/Help/Pages.geng` is gone. The standard packages `--llm` lists
  beside the index are data from their manifests, not pages, and stay
  compiled in as `src/Help/Standard.geng`.
  - `scripts/help-pages.js` writes that module from
    `scripts/standard-packages.txt`, which was `help/standard.txt`.
  - It still fails the build when an error message names a hint with no page
    in `help/hint/` (Dgmk55). Moving `optimize.md` aside made it fail,
    naming `builder/src/Reporting/Exit.hs:1765`.

**Measured**:

- `geng help --llm` is the same 8,264 characters outside a project, and
  11,574 in a project of every node package.
- An install into a scratch prefix, built by `build.sh install` from a tree
  linking this checkout, answered `geng help` and `geng help hint imports`
  from `/`.

**Tests**: the `docs` gate's new `help/found` check runs `geng help` in three
ways:

- through a link to the front end, as an install's `bin/` reaches it;
- with `GENG_HELP` naming a copy of the pages with one page added, which
  must be listed;
- with `GENG_HELP` naming nothing, which must exit 1 and name the directory
  and the variable.

With the checkout's `help/` moved aside it fails, and the error shows that
the link resolved to the checkout's `help/`. `help/pages` now checks the
links and `Help.Standard`. The `docs` gate passes 48 of 48.

**Corrected on the way.** The language guide said its examples are "compiled
when the compiler is built". The `docs` gate compiles them (`help/examples`),
not the build, and the page now says "by the compiler's tests". It took
effect with no rebuild, which is the point of Dgmk57.

**Next number.** The standard library's doc-comment question in §DC18 takes
Dgmk58 when it is decided; the email of §DC18 had called it Dgmk57.

## DC20 · Dgmk58 · The standard library's docs cite no design

**Dgmk58** (Gilbert, 2026-12-04, answering §DC18's question whether the
standard library's doc comments should be rewritten the way `docs/user/` was):
"Yes the stdlib docs should not mention decision numbers."

The answer was "yes" to the question as asked, so the rewrite takes out what
Dgmk53 took out of `docs/user/`:

- decision numbers;
- design-document names and "geng-lang";
- section marks and per-document labels (`S8`, `R5`, `A12`, `M1`);
- "Gren" where the text meant this language.

Taking the decision numbers alone would have left "(geng-lang
`m2-interop.md`)" behind them.

**Measured before.** The doc comments (`{-| -}`) of the 16 standard packages
cited the design on 572 lines in 108 files:

- 370 decision numbers;
- 290 document names;
- 162 section marks;
- 132 labels.

474 of those lines are in the 87 modules `geng doc` shows, which are the
ones in each manifest's `[modules.exposed]`. The other 98 are in internal
modules, which no user reads; they and the `--` comments keep their pointers
for the people working on the library.

**How.** The 87 files were split among six agents by package, under one
brief:

- edit only inside `{-| -}`;
- drop a parenthetical pointer and mend the sentence;
- where a sentence existed only to point, say what a user needs or drop it;
- never invent a fact;
- keep "Gren" where it means the other language;
- turn a link to Elm's hint pages into `geng help hint NAME`.

Two checks hold the result:

- A scanner of the doc comments (decision numbers, `.md` names, `§` marks,
  labels, "geng-lang", "Gren") now prints 39 lines, each kept on purpose:
  - real Gren history ("the `<function>` stock Gren prints", the upstream
    concurrency note in `Process`);
  - RFC and Unicode sections (`RFC 8536 §3.3.1`, `§3.9`);
  - hex bytes and TZ rules (`C2 B0`, `M3.2.0`);
  - example data (`"R2-D2"`, `"file.md"`).
- Every changed file is the same as before once its doc comments are taken
  out, with the same comments in the same places and the same `@docs`
  lines. That check caught two blank lines an agent had put between a doc
  comment and its `@prim`; they were removed.

**What changed with the pointers.**

- A label that stood for a rule now states the rule:
  - "the size, offset or position of something outside the process is an
    `Int64`";
  - "arithmetic wraps and conversions saturate";
  - "a new Unicode version comes only with a minor version".
- History that only explained how a thing came to be was cut: how
  `UInt64.maxValue` was once spelled, `Time`'s duration change as a
  "flag day".
- `docs/user/memory.md` became `geng help memory`.
- `Json.Decode`'s link to Elm's `recursive-alias` hint became
  `geng help hint recursive-alias`.
- `Debug`'s notes said `gren make --optimize`; they say `geng make`.
- `Unicode.geng` is generated. `scripts/unicode-tables.py`'s template got the
  same edit, so `--check` passes and a regeneration keeps it. The script's
  other five modules are internal and unchanged.

**Wrong before, corrected.** The agents reported these as wrong. Each was
checked against the instances in `core` and corrected:

- `Basics`' "The sized numeric types" said "four more numeric types" and
  listed five. It now says five, and that the four narrow integers are
  members too.
- `Num`'s summary said arithmetic works on `Int` and `Float`; the sized
  types are members too.
- `Bitwise` now says eight *fixed-width* integer types, since `BigInt` is an
  integer type and not a `Bits` member.
- `Os.Path.windows` said "A `c` row of each platform's says". It now says
  the C runtime built for the platform answers.
- `Integral`'s list of members, "`Int` and D2's other three integer types",
  missed five; it now says "the other integer types".

**What moved in the gates.** Shorter comments moved core's lines. Three
things record those lines:

- `refine`'s `core` case lists core's 564 goals by line. With the positions
  taken out, before and after are the same 564 goals with the same outcomes.
- The fork's `core-proved` names core's fingerprint, so a build whose core
  is not it checks core's goals itself; until it was re-recorded, every
  `refine` case reported core's goals too. It now names `a4e2722036f04a70`.
- `core-golden`'s three `deps.sha256` digest dependency modules' Core, which
  carries source positions (`signature first at 986:1`, "TODO in module
  `Debug` on line 95"). Nine of `bytes-decode-fail`'s dependency modules
  differed, before and after. With positions taken out, none did.

`corpus/doc/cases/method` shows `Basics.Integral`'s text, and was
re-recorded. After these: `refine` 126/126, `core-golden` 254/254, `docs`
48/48, `suites` 51/51, `own` 35/35.

**Not done.**

- Some edited paragraphs keep a short line where a pointer used to end one.
- `Process`'s module comment keeps upstream Gren's first-person note on
  "the long-term vision for concurrency in Gren". It has no reference in it,
  but it speaks of Gren's plans, not Geng's.


## DC21 · A cached documentation file over 64K columns, and a package that could not be read (2026-12-07)

*Why.* Refining `Array.isEmpty`'s result (`m4-refine-wrap.md` §WR101)
made `geng doc` lose all of `core`. `geng doc Basics.remainderBy` said
"core has no module or name Basics.remainderBy". It failed inside a project
too. The docs gate caught it in three fixtures (`doc/method`,
`doc/outside`, `doc/search-method`).

**Two faults:**
- **The cached JSON did not read back.** A dependency's documentation is
  cached with its artifacts as one line of JSON (§DC16). `core`'s is about
  500 KB. `Docs.decoder` reads each type string with the parser, which
  `Json.Decode.customString` started at the string's own row and column in
  the file, and the parser's columns are 16 bits. A token at column 65,536
  was at column 0 once the column wrapped, where no token of a type may
  start. So `String.Parser.int`'s type, `String.Parser.Parser Basics.Int`,
  did not parse once `isEmpty`'s two refinements moved its `Basics.Int`
  onto that column. The lookup listed `core` with a problem ("its cached
  documentation is not in the form docs.json has"). Which package fails,
  and when, depends only on where its bytes fall.
- **The front end hid that.** `Terminal.Doc` showed a package's problem
  in the package index, but a lookup or a search that found nothing said
  only that the name was not there.

**Fixed:**
- `customString` parses a string's contents as a text of their own, from
  row 1, column 1. The code is stock Gren's, which reads JSON with the
  same parser. Whether a stock build meets a line this long has not been
  checked.
- A lookup or search that finds nothing names each package whose
  documentation could not be read, and why: "The documentation of core
  7.4.2 could not be read, so it was not searched: …".

**Tested:**
- **The fork's `tests/Json/DecodeSpec.hs`** reads one type from every start
  column from 65,480 to 65,540. It fails before the fix and passes after.
- **The three fixtures** pass again.
- **The fork's Haskell suite no longer compiled,** and no gate builds it.
  `tests/Gren/DetailsSpec.hs` still gave a package outline no
  `TargetRule`, which `PkgOutline` has taken since Dgmk48 (2026-12-04). It
  now gives one, so the suite builds and the new spec can run. Whether a
  gate should build and run it is a question for the register.

## DC22 · Dnene128 · A class method may carry a doc comment (2026-12-08)

*Why.* The formatter's audit of Geng's syntax (`m1a-fmt.md` §F24) noted
that a class's methods could not be documented one by one. A `{-| -}` above
a method was refused ("I was expecting the name of a method next"), so a
class's comment had to describe every method, as `Integral`'s does for its
four. Gilbert, 2026-12-08: "fix the 'Class methods can't carry doc
comments.'"

### Dnene128 · A method's doc comment sits on the rows above it, at its column

A method may be preceded by a doc comment, as a top-level value is. It
starts at the method's column, and the name starts at that column on a
later row. The class's own comment is still the one `geng package docs`
requires; a method's is optional, since a short class reads well with one
comment. It is written to `docs.json` and shown by `geng doc`.

Alternatives not taken:
- **Beside the name** (`{-| … -} eq : …`), as a variant's may be (TO24).
  A method is a row of its own, like a top-level annotation, and a doc
  beside it would be a second way to write the same thing. It is refused
  as a misaligned method.
- **Required on every method of an exposed class.** No class in the
  standard library has one yet, and the class's comment already covers the
  short ones.

### What changed

- **The Haskell parser** (`Parse/Declaration.chompClassMethod`) reads an
  optional doc comment before a method's name, then checks the name is at
  the doc's column (`Space.checkAligned`). Without that check, a doc at the
  methods' column above a declaration in column 1 made that declaration a
  method. `Src.ClassMethod` carries the doc.
- **Documentation.** `Parse/Module.getDocComments` files a method's doc
  under the method's name, which is unique among the module's values
  (`Canonicalize.Environment.Local` puts methods and values in one
  duplicates check). `Gren/Docs` writes it as the method's `comment` in a
  class's `methods`, only when there is one, so `docs.json` for a class
  whose methods have none is byte for byte as before. A method's doc is
  indented to its column, so its later rows would carry four spaces, which
  markdown reads as code. The method's indent is taken off those rows.
- **`geng doc`** (`Terminal.Doc.classEntry`) shows each method's words as a
  note under the class, `- method area: How much room it covers.`, before
  its instances. A lookup of the method, `geng doc Shapes.area`, shows the
  class with them.
- **compiler-common** (`Parse.Declaration.classMethodDocParser`) parses it
  the same way into `ClassMethod.doc`, refusing the same two shapes.
- **The formatter** prints it on the row above the method at the methods'
  column, its later rows keeping their shape with the least-indented one
  under the `{-|`, as a top-level doc's are, so `docs.json` gets plain
  markdown. That is not a variant doc's layout, whose rows go four columns
  in. A comment written before the doc stays above it: the doc and its
  method are one node (`PrefixMethodDoc`), which the comment anchors on.
  The CLI's `ShiftPositions` moves the doc with the rest.
- **The help pages:** `geng help hint docs` lists a method's comment among
  what a package documents, with an example, and `geng help language`
  says `geng doc` shows it.
- **`gen-random.py`** writes method docs (`GENERATOR.md`).

### What was measured

- **Tests:** compiler-common 546 (542 before; four in `Classes`, "A
  method's doc comment": docs on the first and a later method, a doc in
  column 1 after the class, and the two shapes refused), the formatter
  library 404 (403 before; `Classes/MethodDoc`), the CLI 91.
- **`docs`:** 47 of 47 (46 before; the new `corpus/doc/cases/method-doc`,
  `geng doc Shapes.perUnit` on a method whose doc runs over several rows).
  `class` and `module-own` were recorded again: `Shapes.Area` gained a
  documented method, an undocumented one and a multi-row one, and their
  outputs show the two notes. No other case moved.
- **`fmt`:** passes (1,181 s); no corpus case changes under `geng fmt`.
- **`fmt-fuzz`:** 8 of 8 fuzzers pass (1,416 s at `-j 3`); its six suites
  include `Classes/`, so `MethodDoc` is now in it.
- **The fuzzers over `Classes/`'s thirteen pairs, both halves:** one
  comment per gap, runs of two and three, every ordered pair and triple of
  kinds, two comments at two gaps, decision stability with and without
  runs, whitespace stretch and indent, the predicate audit: no finding.
  `MethodDoc` has 54 gaps; the one `multi` probe skipped there puts the
  comment after a `--` on the same row, which swallows its `{-`.
- **`gen-random.py`:** seeds 300000–300999 against the generator before
  the change: 948 modules unchanged, 52 gained 61 method docs, none
  differed otherwise. Seeds 310000–312999 are clean, 108 of the 3,000
  modules with 133 method docs between them.

## DC23 · Dnene154 · A module's summary is a sentence about it (2026-12-11)

Gilbert ran `geng help --llm` in a project and found, three times over in
the `url` package's index, "In [the URI spec](https://tools.ietf.org/html/rfc3986),
Tim Berners-Lee says a URL looks like this:". The index gives each module
the first sentence of its doc comment, and `Url.Builder`, `Url.Parser` and
`Url.Parser.Query` all open, as Elm's `url` did, with that sentence and the
diagram it introduces.

**Every summary, read.** `--llm` in an empty project on `node`, `os` and
`beam` reaches every standard package between them (Dnene107). Of the 163
lines, besides the three:

- `Url`: `# URLs @docs Url, Protocol, toString, fromString`. The comment has
  no prose, and `firstSentence` took its first paragraph whatever it was.
- `Test.Distribution`: `## Distribution`, the same way.
- `Beam.StateMachine`: cut at 117 characters inside a Markdown link,
  `` [`Se... ``; `Bitwise` and `String.EditDistance` showed their links'
  targets.
- `Compiler.Runtime`, "The runtime axis, D24's hierarchy.", and
  `Compiler.Lock`, "(Geng's `packaging.md` K8 and K9)": design citations
  that §DC20's sweep of the standard library's docs did not catch.
- "an 16-bit" in `Int16` and `UInt16`, "let's you" in `Stream.Log`, "The
  functions in this module allows" in `Array.Builder`, and no period after
  `Math`'s.

**Dnene154: the summarizer takes the first paragraph of prose, without
links, and the docs gate holds every summary to read as a sentence about the
module.**

- `firstSentence` (the fork's `Terminal/Doc.geng`) passes over headings,
  `@docs` lines, fenced examples and indented ones before the first prose,
  and ends the paragraph at any of them after it; a comment with none gives
  no summary, which the index already shows as the module's name alone.
  Markdown links become their text before the summary is cut to length.
- The four `url` modules, `Test.Distribution`, `Compiler.Runtime` and
  `Compiler.Lock` have a first sentence of their own; the diagram stays
  below `url`'s. The grammar is fixed where it was written.
- `harness/docs.py`'s `help_budget` also asks `--llm` in a project on `os`
  and on `beam`, and fails a summary in any of the four answers that starts
  with `#` or `@docs`, ends in a colon, holds `](`, or cites a decision, a
  section mark or a document (`SUMMARY_FAULTS`). Run against the three
  pages captured before the fix, it reported 13 distinct faults in 10
  modules: all of the above but the grammar, which it does not judge.
  After the fix it reports none on any runtime.

## DC24 · Piece 7, built: the documentation site (2026-12-12, on nene)

Gilbert, 2026-12-12: Geng 0.1.0 needs the standard library's documentation on
the web. Gren has packages.gren-lang.org, apart from its home page because it
is a central index of every Gren package. Geng has no central index, so he
asked for HTML renderings of the standard library's docs, kept by version
(0.1.0, 0.1.1, 0.2.0), and a page where people list their own packages and
applications by pull request. He asked what Gren's renderer does and what
Go, Rust and Python do, and what people say they like and dislike in package
documentation sites, and then for a site built from the standard library to
look at. The decisions that came out of the discussion are Dnene155 below and
Dnene156–Dnene157 in `releasing.md` §RL14.12.

### DC24.1 · What Gren's site does

packages.gren-lang.org is `gren-lang/package.gren-lang.org` (commit 33b612b,
read 2026-12-12): a Node server (Koa, EJS templates, SQLite, markdown-it,
htmx) that runs `gren docs` on a package and keeps the modules in SQLite.
Elm's site (`elm/package.elm-lang.org`), which Gren's descends from, is a
Haskell server with an Elm front end.

- A module page is its comment cut at `\n@docs`, each name of a `@docs` line
  looked up and rendered in place. A name not found renders as nothing, with
  no error.
- A signature is text. Every module qualifier is taken out by a regular
  expression (`Dict.Dict` is `Dict`), no type name is a link, and a
  signature of 60 characters or more is broken by a lexer over the text. On
  the live site that gives `Array.partition` a lone `}` on its own line and
  `HttpServer.ServerError`'s record argument needless parentheses.
- Doc comments are markdown-it with no highlighting: an example is a bare
  `<pre><code>`. Pages have no `<!DOCTYPE html>`, so browsers render them in
  quirks mode. No dark mode. Search covers package names and summaries, not
  what a package holds. "Source" is the repository at the version's tag, not
  a definition.
- Elm's site does better in three things: it lays a signature out from the
  type, not the text (one line when it fits, otherwise broken by construct,
  with parentheses from context), links a type's name to its definition
  within the package with the qualified name as a tooltip, and has a filter
  over every module's names. It renders only with JavaScript.

### DC24.2 · What people say about package documentation sites

Read 2026-12-12 from forums, issue trackers and Hacker News; each item has its
source in the session's research notes, and the sources that weigh most are
named here.

- **Go, pkg.go.dev against godoc.org:** praised for search, deprecation flags
  and version history; disliked for a layout people called big, loud and
  cramped, examples behind collapsed links (HN 36271909), docs withheld until
  a license was recognized (go.dev/blog/pkg.go.dev-2020), and features
  godoc.org had (the import graph, source links for hosts other than GitHub,
  heading anchors; golang/go#39144).
- **Rust, docs.rs and rustdoc:** praised for search with keyboard shortcuts
  and search by type (which its own guide calls experimental); disliked for
  visual noise, many link colors, `[src]` everywhere (rust-lang/rust#59829),
  trait impls that look like methods, a confusing sidebar, controls moved in
  a redesign (rust#132386), and search engines landing on old versions
  (docs.rs#1438).
- **Python:** giant pages ("Built-in Types"), too few examples, old versions
  in search results (bpo-35435); Furo is liked for its dark mode.
- **Elixir, HexDocs:** the most praised: fuzzy search over prose too, a
  version dropdown, source links, guides beside the reference, and now a
  markdown twin of every page and `llms.txt`.
- **Haskell, Hackage:** Hoogle's search by type is loved; packages with types
  and no explanation, and missing docs when a build failed, are not.
- **Elm:** docs required for every exposed name is praised; search over names
  and summaries only is not (discourse 7967).
- **For agents:** llms.txt proposes a markdown twin at each page's address and
  a `<link rel="alternate" type="text/markdown">` to it.

What comes up most: search over everything, not only names; an example per
function, shown, not collapsed; stable "latest" addresses and an
old-version banner; little visual noise; a source link per definition;
guides beside the reference; search by type; markdown for agents; dark mode
with good contrast and anchors on every heading. What to avoid: fixed bars
and layouts that jump, collapsed examples, giant pages, instance lists that
look like methods, and moving familiar controls.

### DC24.3 · Dnene155 · The renderer is the compiler's: `geng generate docs --html DIR`

**Dnene155 · `geng generate docs --html DIR` writes a package's documentation
as static pages, into a tree that several packages share; it is part of the
toolchain, so the standard library's site and anyone's own package are made
by the same command.**

- **The tree.** `DIR` holds a directory per package, named by the package
  (`core/`, `github.com/you/pkg/`), and in it a page per module
  (`Array.html`), the same page as `geng doc` writes it in markdown
  (`Array.md`), and an overview (`index.html`): the summary, the modules by
  the manifest's groups with each one's first sentence and its targets when
  it does not serve every target, and the README. At the top: an index of the
  packages, the style (`docs.css`), the script (`docs.js`), the search index
  (`search-index.js`) and `llms.txt`, which lists every module's markdown.
- **The whole tree, every time.** The command keeps what it read as
  `DIR/<package>/package.json` (the manifest's name, version, summary and
  groups, the README, and `docs.json`), and writes every page again from
  every package kept: each directory under `DIR` that holds a
  `package.json`, listed in `DIR/packages.json`. A run writes the tree again
  if a package was kept while it wrote it, so two runs at once into one
  tree leave both packages in it (`m4-test-gaps.md` §TG6.10).
  So packages can be documented into one tree in any order and still link to
  each other, and a tree can be written again by a newer renderer from what
  it keeps. `--output FILE.json` writes `docs.json` as well; without it none
  is written.
- **A module page** is the module's comment cut at its `@docs` lines, as
  `geng doc` does, with each named entry in place: its declaration in a
  panel, its comment, its notes and its instances. Names no `@docs` line
  lists come last, under their own heading. The sidebar lists the package's
  modules by group, and under the current one its sections and their names;
  it keeps the current module in view, and a filter narrows it.
- **Signatures** are parsed from `docs.json`'s text into a type
  (`Docs.Type`) and laid out as Elm's site does: on one line when the line
  fits in 72 characters, otherwise broken at the top-level arrows, then a
  record at its commas, then a type at its arguments, with parentheses from
  where a type stands. A type's name is shown as its module writes it and
  links to its definition wherever the tree documents it, in this package
  or another, with the qualified name as its title. A context (`Ord a =>`)
  links its class.
- **Doc comments** are markdown (`Docs.Markdown`), written for what the
  standard library uses, measured over all 16 packages' comments: 2,097
  indented code lines, 1,027 links, 400 headings, 305 bulleted and 8
  numbered list lines, 235 strong, 33 table lines, 46 reference links, 26
  fence lines, 4 block quote lines. HTML in a comment is shown as text.
  Indented code is Geng, and coloured (`Docs.Highlight`, by tokens, as the
  site's grammar colours them); a fence is coloured when it says `geng`,
  `elm` or `gren`. A link `Module#name`, Elm's `Module-Name#name` or
  `Module.name` goes to that page in the tree. **A code span that names
  something documented is a link**: `` `Array.map` ``, `` `Source` ``, a
  name of the page's own module, or a name of `Basics`, which every module
  sees. The standard library writes most of its references that way, and
  none of them were links before.
- **Notes** are `geng doc`'s, refinements, ownership, an operator's fixity,
  grouped under one label each. **Instances** are a separate box under the
  entry, set apart from the comment, implicit ones on one line and derived
  and written ones with their words, as `geng doc` shows them (Dgmk46).
- **Search** is the script's, over a list of every package, module and name
  with its signature and first sentence: a name, a qualified name, words of
  a summary, or a type (a query with `->` or starting with `:`, matched
  against each signature's type: `String -> Int` finds `String.count`
  first). `/` or `s` reaches it, arrows choose, Enter goes.
- **Without the script** every page reads; the script adds search, the
  filter and the light/dark switch, which shares the `mode` setting
  geng-lang.org's switch keeps. The palette and fonts are the site's (Jade,
  Space Grotesk, Geist, Fira Code); no font is fetched from elsewhere.
- **Not done** (and why): source links, since `docs.json` records no
  regions; a version switcher and a banner on an old version, which wait
  for a second version to exist (Dnene156); search by type beyond a
  substring of the signature.

**Measured** (2026-12-12, nene). The tree of the 16 packages the docs gate
documents, with `toml` and `civil-time`: 139 pages (122 modules, 16
overviews, the index) and 122 markdown files, 6.5 MB in all, of which the
search index is 426 KB (86 KB gzipped) and `Basics.html`, the largest page,
102 KB. `scripts/docs-site.py` makes it in 23 s, every package's run writing
the whole tree again. Of its 22,425 links from page to page or anchor, 27
(16 different) are written in doc comments and go nowhere; every one the
renderer makes reaches its target.

**What the site found in the standard library's docs.** 16 links in doc
comments go nowhere, now listed in `harness/docs-site-known.txt`: three
addresses on Elm's or Gren's package site (`Url`, `Url.Parser`, `Task`,
`Time`), three bare names written for `#name` (`andThen`, `prepend`,
`keep`), and names that moved or were never exposed (`Basics#round`,
`Debug#Maybe`, `Random#map4`, `Crypto#ImportRsaKeyParams` twelve times).
Ten of the 16 packages have no README, so their overview is the module list
alone: `browser`, `beam`, `os`, `stream`, `url`, `log`, `crypto`,
`protobuf`, `test-runner-beam`, `test-runner-os`. And `Basics.Int`'s
example of integer literals has a blank line between each literal in the
source (`core`'s `src/Basics.geng`, line 190), which the page shows.

**The gate.** The docs gate's `site` builds the tree and holds it: a page and
its markdown for every module, the tree's own files, no link that goes
nowhere but the known list's, and a few things only the renderer decides
(`harness/README.md`, the docs gate).

### DC24.4 · The 16 links fixed (2026-12-12, on nene)

Gilbert asked for the links §DC24.3 found to be fixed. Each, and what it
was:

- **Written for `#name`:** `Task`'s `[andThen](andThen)`, `String`'s
  `[prepend](prepend)`, `String.Parser`'s `[keep](keep)`, and
  `HttpServer.Response`'s `HttpServer#setBodyAsString`, which is the
  module's own.
- **A name that moved or was misspelled:** `Basics#round` is
  `Math#round`; `Debug`'s `#Maybe` and `#Result` are `Maybe#Maybe` and
  `Result#Result`; `String.Parser.Advanced`'s `Parser#mapChompedString`
  is `String.Parser#mapChompedString`, and its `scopedPayloadUpdate` is
  `scopedUpdatePayload`.
- **Something Geng does not have:** `Random`'s sentence about a quadtree
  in `map4`'s docs is gone, since `Random` has no `map4`. `Task`'s list of
  common tasks loses Elm's `Browser.Dom.focus`, which `browser` does not
  have. `Url` and `Url.Parser` said to use them with Elm's
  `Browser.application`, which `browser` does not have either; they now say
  a server reads each request's address as a `Url`, the `url` of an
  `HttpServer.Request`.
- **An address on Gren's site:** `Time.every`'s `onAnimationFrame` is
  `Browser.Events#onAnimationFrame` in the tree.
- **An alias used and not exposed:** `Crypto`'s four RSA `import…`
  functions take an `ImportRsaKeyParams`, and `Toml.Table`'s `Value` has
  `TableArrayValue Tables`, but neither module exposed its alias, so a
  reader could not learn what it was. Both are exposed and documented now.
  The renderer, for its part, links a type's name only when the tree
  documents it, so an alias a module keeps to itself is shown as its name
  with its qualified name as the title, and no link.

`harness/docs-site-known.txt` is empty. The docs gate passes 51 of 51, and
the `toml`, `toml-conformance` and `url` suites pass.

## DC25 · Dnene173 · Outside a project, the whole standard library (2026-12-18, on nene)

An agent working outside a project could look up `core` and nothing else, so
`Os.File` and `Test` needed a project first. Dgmk50 kept it so "until the
toolchain carries" the standard library, and since `releasing.md` §RL15 it
does: `std/` is beside the compiler in every install.

**Dnene173 · Outside a project, `geng doc` shows every standard package,
every runtime's.** The temporary application it makes is given every package
in `std/` (`PackageInstall.includeAllStandard`), not only those its runtime
can use, since outside a project no runtime is chosen. In a project, the
packages are still the ones the project's runtime can use (Dnene107). A name
the standard library does not have gets the answer that a package from
anywhere else needs a project that depends on it.

**Measured** in a directory with no project: `geng doc Os.File` shows the
module from `os`, and `geng doc FileSystem.readFile` the function from `node`.
`geng help --llm` there, whose index is now the whole standard library, is
19,431 characters, under its budget of 48,000 (§DC17.5).


## DC26 · Dnene177 · `geng package preview` (2026-12-18, on nene)

Gilbert asked for what Gren's `gren-doc-preview` is to a Gren package author:
the package's documentation drawn as the package site draws it, served from
the author's machine, while they write it. Gren's comes with the site's
server (`gren-packages` 6.0.1 on npm, Robin Heggelund Hansen's): run in a
package, it builds `docs.json`, stores it in the site's database and serves
the site on port 3000. Its README says it does not reload: the author starts
it again after each change. It renders what the site's own code renders, which
is the point of it.

Geng's site is drawn by the compiler (§DC24.3, Dnene155), so a preview needs
no second renderer. `geng generate docs --html` already drew a local package as
the site would, with two gaps for an author at work: it refuses a package
whose documentation has a gap, which is right before publishing and in the
way while writing, and its tree holds only the packages documented into it,
so `String` in a signature is text rather than a link to `core`.

**Dnene177 · `geng package preview` serves a package's documentation from
this machine, as the site draws it, and draws it again when the package
changes. It shows the documentation as it is and says what `geng package
validate` refuses, on every page and in the terminal. It listens on
127.0.0.1, port 8000 or the next free one, and `--host` and `--port` say
otherwise: `--host=0.0.0.0` serves it on every interface.**

- **A build** is two runs of the binary, each with `--report=json` and its
  standard error kept rather than printed (`captureBackend`). The first is
  `geng doc`'s lookup (`DocsLookup`, §DC16): the package's documentation read
  as a reader reads it, never refused (`Build.KeepReadDocs`), and every
  dependency's from the cache. The second is the strict build
  `geng package validate` makes (`DocsDevNull`, `Docs.fromModule`), whose
  refusals are the banner's list. The package is resolved again for each
  build, so a change to `geng.toml` is read.
- **The pages** are `Docs.Site.render`'s, from the package and every
  dependency in the lookup, so a type from `core` or any other dependency is
  a link and its pages are there. They are kept in memory and served from it.
  The title is "Preview of NAME VERSION", and the footer says the preview
  made them, so a screenshot is not mistaken for the site.
- **The banner** goes after each page's `<body>`, as it is served: green when
  validate refuses nothing; amber with each refusal as the terminal shows it
  when it refuses something; red, over the last pages that built, when a
  change does not compile. A strict build stops at a module's first
  refusal, as validate does, so fixing one can show the next.
- **Reloading.** Each page carries a script that asks `/_preview/state`
  every second for the build's number and reloads when it has changed. The
  package's directory is watched (`FileSystem.watchRecursive`); a change to
  a `.geng` file, the README or `geng.toml` starts a build 150 ms later, so an
  editor's several events for one save make one build, and a change during a
  build makes one more after it. Builds run in a process of their own, so
  pages are served while one runs.
- **Listening comes first,** so a port in use is said at once, before a build
  is spent: without `--port`, the next of 20 ports is tried; with it, the
  command stops.

**Node's recursive watch loses a replaced file on Linux.** The first
version's reload missed every change after two `sed -i` edits. Node 22's
recursive `fs.watch` on Linux follows each file by its inode, and after a
file has been replaced twice by renaming another over it, which is how
`sed -i` and many editors save, it reports nothing more about that file. A
watch of the directory, which inotify keeps by name, sees every one.
`std/node`'s `FileSystem.watchRecursive` now does that on Linux
(`watchTree` in `Ext/FileSystem.js`): every directory under the root is
watched, one that appears is watched too, and one that cannot be read is
left out rather than ending the watch. Node's crashes the process in that
case (nodejs/node#66791). The replacement is not reported to node; no open
issue names it. `corpus/accept/node-filesystem-watch` has a row that
replaces a file twice and then writes it. On node's watch the row says "the
write after them is lost (end.txt)" on all 16 node runs; on this one it
passes on all 16, three runs in a row. A recursive watch sees a directory
made after it began, which has a row too.

**The gate.** The docs gate's `preview` check runs the command on the doc
corpus's `rough`, a package written without its documentation. It checks:
the terminal's list of refusals and the URL; a package's directory without
its slash redirected to it with one; the banner and the reload script on a
module page; `Int` as a link into `core`, and `core`'s pages served; a file
replaced twice and then saved, with the next build's banner saying nothing
is missing; a change that does not compile keeping the last pages, with
the problem on them; and a second preview on the same port stopping before
it builds. With node's own watch the check fails with "no build after a
save".

**Measured** on nene: the first build of `std/argparse`'s copy, from start
to the URL, 0.8 s with the cache warm. From a save to the new pages being
served, debounce included, 0.74 s.

## DC27 · Dnene179 · `geng help` fits in 80 columns (2026-12-18, on nene)

`geng help` printed each page as its file holds it, and a person reading it
in a terminal saw paragraphs and list items as single lines of 200 columns
and more: of the index's 22 lines, 16 passed 80, each topic a list item of
its whole summary. A language model reads a long line as well as a short
one; a person does not.

**What it does now.**

- **The index is a menu**: each topic's name, padded to the widest, then
  its page's title, two spaces in. `hint NAME` ends it, and `geng help hint`
  lists the hints the same way. A page's title says what it holds where it
  did not (`testing`, `simulation`, `ownership`).
- **Prose is filled at print time** (`Terminal.Guide.wrap`) to 80 columns,
  or to the terminal's width when that is less; a terminal that reports no
  width (a pty never sized reports 0) is taken as 80. A list item's later
  lines go under its first word. A backquoted span is never broken, so
  `geng help hint optimize` stays something to copy; a span longer than the
  line is left as its words.
- **A table that fits is left as it is.** One that does not is shown a row
  at a time: its first cell as a list item, each other cell under it after
  its column's heading. The performance page's table of loop shapes reads
  as eleven short entries instead of rows of 150 columns.
- **Code is left as it is, and no longer indented** by four spaces on a
  terminal, so a code line has the 80 columns a prose line has. The
  examples that passed 80 were rewritten in the formatter's layout: a
  signature broken before each arrow, a call's arguments one a line.
- **`--llm` is not wrapped**, nor the Markdown a pipe gets beyond the
  filling: what a model reads is unchanged.

**What stays wide.** The formatter keeps a refinement on one line, and a
TOML inline table cannot span lines: four refinements (`Array.get`'s result,
`Move`, `Machine`'s `pc`, `Path`) and one `[sources]` row, listed in the
docs gate's `WIDE_SOURCE`. Tool output shown in a page (`geng report
proofs`, `geng profile`, the quadratic report, a compiler error, a
simulation's failure) is as wide as the tool makes it: 14 lines, up to 148
columns.

**Measured**, every page as a pipe shows it (the index, every topic, every
hint): prose lines over 80, before 16 in the index alone, now 0; tables over
80, 28 rows before, now 0; lines in a code fence over 80, 48 before the
examples were rewritten, now 19, the 14 of tool output and the 5 above.

**The gate.** The docs gate's `help/width` runs `geng help` on every page
and fails on a line over 80 columns outside a bare or `text` fence that
`WIDE_SOURCE` does not name, and on a `WIDE_SOURCE` entry no page still has.
`help/examples` still compiles every example in the gated pages, rewritten
ones included. The doc corpus's four `help-*` cases were re-recorded for the
menu and the filling; no other case moved.

## DC28 · Dnene180 · `geng doc` keeps the standard library's lookup (2026-12-18, on nene)

`geng doc Array` from the rhel8 tarball took about 2.5 s every time on a
host whose home directory is on NFS, cached in memory or not. Here, on local
disk, it took 0.9 s warm and 2.3 s the first time after an install; `geng
help` took 0.13 s.

**Where the time went.** Each lookup (§DC15) resolves a project, outside one
a scratch application of every standard package (Dnene173), and has the
binary write every package's documentation, which the front end reads back.
The written file is 1.3 MB and costs tens of milliseconds. The rest:
- the front end reads every source file of every package it hands the
  binary: about 400 opens in the standard library, from node's four I/O
  threads, and about 150 stats of the install's directories;
- the binary finds each package's cached build by those sources and loads
  all of it, Core included, as `geng make` does: about 14 MB for 26
  packages, 650 ms of its 930 here.

About 1,600 file operations in all, 750 of them on the install and the
cache. On NFS each open and stat is a round trip to the server even when the
data is cached, which is the 2.5 s. Fewer cores is not it: on 2 cores it is
1.05 s, on 4 0.86 s.

**What it does now** (`Terminal.DocCache`). An installed standard library
does not change, so the binary's answer for it is kept in the cache,
`doc/standard-LABEL.json`, and read back instead:
- **outside a project**, every standard package (`all`);
- **in an application** with no `[dependencies]`, no `[sources]`, no
  workspace dependencies and a `geng` range this compiler is in, the
  standard packages of its runtime (`node`, `beam`, `os`, `browser`, ...).
  A manifest names no standard package (§RL15), so its lookup holds the
  standard library alone, and an application's own modules are not in it.

The first line of the kept file is its key: the install's directory, its
`SOURCES` and `VERSION`, and the backend's path, size and modification time.
A file with another key is not used, and the next answer replaces it,
written whole beside it and renamed over it. A standard library that is not
an install's, such as a checkout's (no `SOURCES` beside `std/`), keeps
nothing, since it can change under the cache. A package project, or an
application with any other dependency, asks the binary as before.

**Measured**, on nene, with the rhel8 tarball's backend and this front end:

| | before | after, first run | after, then |
|---|---|---|---|
| outside a project | 0.9 s (2.3 s first) | 2.2 s | 0.14 s |
| application of no dependencies, any runtime | 0.9 s | about 1 s | 0.11–0.14 s |
| file operations on the install and the cache | about 750 | | about 30 |
| application with a dependency, or a package | 0.8 s | 0.8 s | 0.8 s, unchanged |

What is left of a hit is node starting and the launcher's search of `PATH`,
as `geng help` has. Every answer, outside a project, in an application of
each runtime, with a path dependency and in a package, was compared byte for
byte with the front end before this change, for a name, a module, a search,
`--json` and a name that is not there: all the same, on the first run and
the second.

**Left, and measured on the host where it hurt.** A project with
dependencies still reads every standard source file and loads every
package's build. Naming the install's standard library to the binary by its
key instead of by its sources would save the reading. A script run on two
hosts whose home directory is on NFS, a VM and a physical machine, in an
application with one path dependency, measured what that is worth: warm
timings, and the time `strace -T` saw in opens and stats, by where the file
is.

| | `geng help` | `geng doc` | `geng make` | file operations in `doc` | of them, `std/` | file operations in `make` | of them, the cache |
|---|---|---|---|---|---|---|---|
| nene, local disk | 0.10 s | 0.8 s | 1.8 s | 0.006 s | 0.001 s | 0.007 s | 0.001 s |
| NFS, a VM | 0.35 s | 2.0 s | 5.7 s | 0.067 s | 0.035 s | 0.113 s | 0.031 s |
| NFS, a physical host | 0.21 s | 1.68 s | 3.4 s | 0.074 s | 0.027 s | 0.268 s | 0.163 s |

The file operations are 4% of `doc` and 8% of `make` on the physical host,
and every command, `geng help` too, which does little but start node, is
about twice nene's time there and three times on the VM. The cost is CPU,
not NFS (reads were not timed, only opens and stats). So the larger change
is not worth making: it would save about 30 ms. What is worth it is less
work: a warm `geng make` of a two-module application takes 1.8 s on nene,
which an unchanged project should not need. Profiled, it was `core` proved
again in every build, since the install did not ship the record of the
`core` the harness proved: 0.50 s with it (`releasing.md` §RL22.33,
Dnene181).

**The gate.** The docs gate's `doc/kept` lays out an install around this
tree's standard library: outside a project and in an application, the first
run keeps a file and both runs answer as the tree does; a backend whose time
changed is asked again; and the tree's own standard library keeps nothing.
With the backend left unchanged, it fails.

## DC29 · Dnene182 · An application's lookup reads a file beside each dependency (2026-12-18, on nene)

**What it cost.** In an application with dependencies, the lookup asked
the binary, which loaded every dependency as a build does: every module's
interface and Core decoded from the shared cache, to compute the targets each
module serves (§DC13, Dgmk47) by walking the modules every module refers to.
Profiled, 36% of the binary's time was the collector copying what was
decoded, and most of the rest decoding Core and walking it. After §RL22.33 this was the slowest lookup left on the NFS hosts:
1.7 s on a physical one and 2.1 s on a VM.

**Dnene182.** Beside each dependency's artifacts, `NAME.dat`, the binary
writes `NAME.docs`: the exposed modules' documentation, each module's
targets and the modules it refers to (`Docs.Reach`), and the modules that
call `Debug`. They are written from the same artifacts, when the package is
compiled or, for an artifact written before there was the file, when it is
next read. An application's lookup reads only these, and computes the
targets from them by the same walk (`Target.reachedBy`, of which
`Target.reached` is now the case over Core, and `Docs.withTargetsFrom`, of
which `Docs.withTargets` is). When any file is not there or does not
decode, or a package is one a build refuses (a target drift, a `Debug` call
from a package not on a path), the lookup loads the dependencies as before,
which compiles what is missing, writes the files, and reports the refusal as
it always has. A file that does not decode is removed without a notice,
since it only says what its artifact says. A package's own lookup is
unchanged: it builds the package's documentation, which needs the
dependencies' interfaces.

**Measured** on nene, warm, `geng doc Array`, the same front end and
standard library with the binary before and after:

| | before | after |
|---|---|---|
| a two-module application, one path dependency | 0.76 s | 0.33 s |
| puritty's `app/linux`, 33 packages | 1.19 s | 0.51 s |
| of that, the binary | | 0.13 s |

On the NFS hosts of §DC28, `geng-nfs-measure.sh` with a tarball of this
change, the same two-module application:

| warm `geng doc` | before | after |
|---|---|---|
| NFS, a physical host | 1.65–1.75 s | 0.60–0.69 s |
| NFS, a VM | 1.98–2.13 s | 0.94–0.99 s |

What is left of puritty's is the front end reading and showing the lookup,
and the binary's 0.13 s is mostly hashing the sources that name each
dependency's artifacts. Every answer was compared byte for byte with the
binary before: in four applications (the two above and the Story Point
Saloon's server and web client, of the node, beam and browser runtimes), for
the listing, a standard module, a value, a dependency's module and a module
not there, on the first run, which compiles and writes the files, and on the
second: all 32 the same.

**The gate.** The docs gate's `doc/side`, in an application with a path
dependency: the first lookup writes a `.docs` beside each `.dat`; with every
`.dat` overwritten the second answers the same and leaves them as they are,
so it did not read them; with the files removed or damaged the lookup
answers the same and writes them again. With the binary before this change
it fails.
