# `geng doc`: help and documentation for people and for LLMs

Status: **survey, 2026-12-04, on gmktec7; §DC10's three questions decided
the same day (Dgmk43–Dgmk45), and Dgmk46 after. §DC9's piece 1 is built
(§DC11), and Dgmk44's rename (§DC12).**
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
  `geng package diff` compares instances from the interface, not from the
  docs.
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
2. **Targets in `docs.json`.** Each value's targets, from its externs and
   what it calls. This is the field most worth having for an LLM.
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

