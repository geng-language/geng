# Surface language — the decisions that cannot be unmade

Status: **decided**, except where marked. These are the surface-language
questions that pass the D55 test — *adding it later is additive; removing it
later is impossible* — plus the small specifications that will otherwise be set
by whatever the JS backend happens to do.

Governing decisions: **D10/D11** (typeclasses, tractable subset), **D13**
(`++` dropped — *amended by D138*: kept, as an open-class method), **D35** (`effect module` leaves the language), **D45** (the
kernel splicer dies at M1b), **D53** (`@derive` and `instance`), **F1**
(`@extern` attributes).

---

## S1 · No user-defined operators, anywhere — **DECIDED**

> **The operator table is fixed by the compiler. `infix` leaves the language,
> including from `core`.**

Gren already forbids user-defined operators: `Parse/Module.hs:75` parses `infix`
declarations only when `isKernel projectType`, which is why `Basics.gren:61-79`
is the entire operator set in the language. This goes further — **`Basics` does
not declare them either.** The compiler knows the operators, their precedence
and their associativity, and each desugars to a named function:

| operator | desugars to | notes |
|---|---|---|
| `<\|`, `\|>` | `Basics.apL`, `Basics.apR` | |
| `\|\|`, `&&` | `Basics.or`, `Basics.and` | |
| `==`, `/=` | `Eq.eq` and its negation | class method (`classes.md` §1.1) |
| `<`, `>`, `<=`, `>=` | `Ord.compare` | class method |
| `+`, `-`, `*` | `Num` methods | closed class |
| `/` | `Fractional./` | closed class |
| `//` | `Integral.//` | closed class |
| `^` | `Num.^` | `arithmetic.md` A7 |
| `<<`, `>>` | `Basics.composeL`, `composeR` | |
| `++` | `Appendable.append` | class method (D138 amends D13; `m1b-classes.md` §G34, §G35), and the first infix that names one |

Rationale: allowing them later is purely additive, forbidding them later is not,
and D10 is about to create real pressure for `<$>`, `<*>` and `>>=` — which
`classes.md` §5 already refuses along with do-notation. An unconstrained
operator namespace is the largest single driver of unreadable third-party code
in Haskell, and Elm 0.19 removed user operators for that reason.

Cost, accepted: a parser-combinator library, a lens-style API or a vector-math
package cannot define an operator. This is the most common complaint about Elm
0.19 and it is being adopted deliberately, not inherited by accident.

Rejected: keeping the `isKernel` gate so first-party packages may define
operators (an arbitrary line — the same capability granted or withheld by who
wrote the package, which is exactly the criticism that motivated lifting the
kernel-code restriction in D45).

### S1.1 · `isKernel` disappears entirely

`Parse/Module.isKernel` has exactly two uses, and **both are already gone**:

| use | fate |
|---|---|
| `Parse/Module.hs:75` — `chompInfixes` | S1 |
| `Parse/Module.hs:122` — `effect module` (`Src.Manager`) | D35 |

`Pkg.isKernel` (`author == "gren"`) has three, all kernel-splicing machinery
that D45 deletes at M1b: `Canonicalize/Expression.hs:571` (kernel variable
references), `Canonicalize/Environment/Foreign.hs:66,72` (kernel module imports)
and `Gren/Kernel.hs:221`. `Data/Name.isKernel` goes with them.

So **"some packages are more equal than others" leaves the language**. There is
no capability available to a `gren`-org package that is unavailable to anyone
else. `@externPure` (S2) is the one remaining privileged-feeling thing, and it
is deliberately available to everyone and merely *visible*.

*Amended in review — two caveats, so the claim above is not overstated.*

1. **It holds once D10 opens, not at M1b.** D54 and D70 restrict `class` and
   `instance` declarations to first-party packages until then, and that gate
   needs exactly the check `Pkg.isKernel` was: **"first-party" means the
   toolchain-distributed `core` or a package whose identifier begins with
   `github.com/geng-language/`** (`packaging.md` K7). The check is temporary
   and lifts with D10; it is named here so it is not rediscovered as a
   contradiction.
2. **`@prim` is `core`-only, permanently** (`core.md` C13). That is not a
   package capability — a primitive is the language, and the compiler checks
   the declaration against its own table — but it is a thing only
   `core` may write, and honesty requires saying so. *Built 2026-09-09
   (`m1b-int.md` §I10, D143); `corpus/reject/prim-outside-core` is the rule.*

### S1.2 · Binop resolution stops being a pass

Elm and Gren resolve operator precedence during canonicalization, because
fixity comes from imported packages and so is unknown at parse time. That is
`Src.Binops`, `Env.findBinop`, `canonicalizeBinops` and `runBinopStepper`
(`Canonicalize/Expression.hs:151-205`), `AST/Utils/Binop.hs`, and fixity
entries threaded through `AST/Source.hs`, `Canonicalize/Environment.hs`,
`Canonicalize/Module.hs`, `Canonicalize/Environment/Foreign.hs`,
`Parse/Declaration.hs`, `Parse/Expression.hs`, `Parse/Module.hs` and
`Gren/Docs.hs`.

With a fixed table, **precedence is known at parse time and the parser builds
the tree directly.** The pass, the AST node, the environment entries and the
`Binop` error class all disappear, and the package interface (D51) never carries
fixity.

## S2 · `@externPure` — **DECIDED**

F1 said an extern declaring a non-`Task` return type "is claiming purity and the
compiler believes it," and D45 then lifted the `gren`-org restriction on the
grounds that an `@extern` is type-checked. **Type-checked is not
purity-checked**, and the restriction existed precisely because of that hole.

It matters more here than it did in Gren. Under R1's whole-program
monomorphization, plus DCE, CSE and inlining, a lying pure extern is not merely
impure — the compiler is entitled to call it zero times, once instead of a
thousand times, or hoisted out of a loop. That is a miscompile.

So:

- **`@extern` implies a `Task` return.** An extern whose declared type is not a
  `Task` is rejected.
- **`@externPure` is the opt-in**, spelled differently so it is greppable and
  visible in review.
- **The count and the names are published in the package interface** (D51), so
  tooling can report *"this dependency declares 3 pure externs"* without
  building it.

Available to everyone. The philosophy is P4's: make the dangerous thing visible
in the interface rather than restrict who may write it.

Cost, accepted: the hole still exists. A wrong `@externPure` is still a
miscompile; it is merely auditable.

Rejected: forbidding pure externs outside first-party packages (a package
wrapping a genuinely pure C library — a hash, a parser — would have to return
`Task` and infect every caller); trusting the declared type, as F1 stood (the
hazard that justified Gren's whole kernel restriction, kept while the
restriction is removed).

## S3 · Language evolution — **DECIDED**

> **New keywords are added as needed, at major versions, with a migration tool.**

No reserved-word list, and no policy that everything future must be an
attribute.

Reserving a forward-looking list looks cheap and is a bad bet: `await` is an
obvious word to reserve and is **already a function** in Gren's `Task`. Guessing
correctly is unlikely, and every reserved word never used is a permanent small
tax on identifiers.

Routing everything through `@attribute` is tempting — `@extern` and `@derive`
(D53) already establish the namespace — but it forecloses more than it looks:
do-notation cannot be an attribute, and neither can most syntax worth adding.

**The obligation this creates:** a migration tool has to exist and be trusted
before the first keyword-adding major version, not at it. It is the same
mechanical, testable shape as the rest of the tooling — source → source, with
the parser round-trip property of `DESIGN.md` §8 item 3 as its correctness
argument.

Keywords added so far: `class`, `instance`, `where` (`classes.md` §8) — and
the first two are **contextual, not reserved** (D117, `m1b-classes.md` §G14.2).
A keyword only at the start of a top-level declaration and only when followed
by an uppercase name, so `class : String -> Attribute msg` is still a value and
`{ class = "notice" }` is still a record. Reserving them would have gated every
lowercase identifier in the language, which is `Html.Attributes.class`,
`Svg.Attributes.class`, `classList`'s record field, and every `.class` in every
view function. `alias` was already a contextual keyword, so this is the rule
the parser had rather than a new one, and it is most of what this section's
migration-tool obligation would otherwise have been for.

*Amended 2026-09-16 (D279, `m1b-source.md` §SO20):* `port` is not reserved any
more. It left with ports, since a reserved word nothing uses is this section's
tax, and `node`'s `{ host, port_ }` records were paying it. `port module` and
`effect module` are still recognized where a header begins, and only there, so
that the parser can say what replaced them.

## S4 · `geng fmt` — **DECIDED**

> **Canonical, zero options, shipped at M1a.**

Available before an ecosystem exists, with a `--check` mode for CI. gofmt's
lesson is the cleanest instance of the D55 test in the whole design: a canonical
format cannot be introduced after styles exist.

**Not a research project — `gren-format` already exists** (`/home/gram/prj/
gren-format`, with `-design`, `-preview` and `-research` alongside). It is a
canonical formatter for Gren, written by the project author, and it is the seed.
`m1a-fmt.md` is the brief on adopting it, and what it found is that the seed is
smaller than this paragraph implies: `gilramir/gren-format-lib` is a **Gren
package** depending on the same `gren-lang/compiler-common` the compiler
front-end already depends on, and upstream has left a `format` subcommand
stubbed and commented out in `Terminal/Parser.gren`.
`DESIGN.md` §9 already calls for its findings to become regression tests in
`compiler-common`; this makes the tool itself an M1a deliverable rather than
only a source of bug reports.

**The one formatting rule worth stating in the language spec**, because it is a
semantic choice rather than a layout detail:

> Where a construct may be written flat or expanded vertically, **the author's
> choice is preserved** — and then formatted properly within that choice. The
> formatter does not decide whether a record, an `Array` literal, a `when`
> branch or an argument list is one line or many; it decides everything else.

This is what makes a canonical formatter tolerable in a language with
expression-shaped layout, and it is why `gren-format` is the right starting
point rather than a from-scratch pretty-printer over `Low`-style boxes.

**Shipped in the binary, and not compiler-enforced. These are two different
things and neither implies the other** *(clarified in review)*:

- **Shipped** — `geng fmt` is a subcommand of the one binary, not a tool to
  install separately. That is the whole of gofmt's lesson, which is about
  *distribution*: a formatter people may or may not have is how styles
  proliferate, and D55 says that cannot be fixed afterwards.
- **Not enforced** — unformatted source compiles; `geng fmt --check` fails.
  Coupling the compiler to the formatter would mean a formatter bug is a
  compiler bug.

`go build` does not care whether you ran gofmt, and they ship in the same
distribution. `gren-format` stays a separate tool for stock Gren regardless;
the two diverge the moment Geng's syntax does, which is what D86 is about.

**It exists** (2026-09-06, `m1a-fmt.md` §F9). `geng fmt` with no arguments
formats the project; with paths it formats those, and a directory is walked all
the way down. `geng fmt --check` writes nothing and exits non-zero with the list
of files that are not formatted. Positional paths are not options — D62's zero
options is about there being nothing to configure *about the format*, and
`gofmt` takes paths for the same reason — and the one flag changes whether files
are written, not what formatted source looks like.

**It does not remove unused imports (D87).** That was the one thing in the
seeded tool that D62's zero options could not simply keep: a flag that changes
what the formatter does to a program has to become always-on or never-on. Never,
because deciding which imports a program uses is name resolution, it would be
the front-end's Gren resolver answering rather than the Haskell one `geng make`
compiles with, and unlike D86's two parsers that pair would disagree silently —
an unused import is invisible in Core, so `harness/fmt.py` could not see the
mistake. `gofmt` and `goimports` are two commands; this is `gofmt`.

## S5 · Small specifications — **DECIDED**

These are not contentious; they are written down because otherwise the
differential harness silently canonizes whatever the JS backend does, and
that becomes the specification by accident.

| | Rule |
|---|---|
| **evaluation order** | Strict, **left to right**, for function arguments, record fields, `Array` literals and constructor arguments. The order is observable through `Debug.todo`, `ECrash` and D19's stack exhaustion, so it is specified rather than left to each backend |
| **integer literals** | A literal outside its type's range is a **compile error**, never a wrap. `2147483648 : Int` does not compile. D27's wrapping applies to arithmetic, not to literals |
| **float literals** | Parsed with the same shortest-round-trip correspondence R5 pins for printing, so `inspect (parse s) == s` for every literal in source |
| **shadowing** | Stays **forbidden**, as Gren has it (`Canonicalize/Environment.hs:139`). Allowing it later is additive |
| **escape sequences** | Source escapes are exactly `representation.md` R5's set: `\\`, `\"`, `\'`, `\n`, `\r`, `\t`, and `\u{XXXX}` with uppercase hex and no leading zeros. One set for reading and writing |
| **recursive value bindings** | `x = x + 1` at the top level is a compile error, not a hang. Strictness makes bad recursion a non-termination bug that the frontend can and should catch |
| **negative literals** *(added in review; second half withdrawn 2026-09-11)* | Gren parses `-1` as `Negate (Int 1)` (`Parse/Expression.hs:88`). The out-of-range check is applied to a literal **after folding a directly enclosing `Negate`**, so `-2147483648 : Int` compiles — and so does `-(2147483648)`, which this row used to say would not. `Canonicalize.Expression` discards `Src.Parens`, so by the time a type exists — and a type is what decides which range to check — the two spellings are the same tree (`m1b-int.md` §I20.2). It is the better rule anyway: a parenthesis is not a reason for a number to be a different number. The **lowering** folds the same way, so a negative literal is one `ELit` and not a call to `negate` |
| **suffixed literals** *(added in review; retired by D359, 2026-09-19)* | `42i64`, `42u32`, `42u64`, `1.5f32` and D348's `42i8`, `42u8`, `42i16`, `42u16` were literal syntax, a type ascription on the literal (D154). D359 retired them for `(42 : Int64)`, D358's annotation, which says the same thing in any position (`expr-annotation.md` §EA8, §EA12). A suffix is now a syntax error in both parsers, `NUMBER SUFFIX`, that names the annotation to write; a digit or letter after one is the ordinary `WEIRD NUMBER`, and `0xFFf32` is still the hex number `0xFFF32`. The round trip this row existed for survives: `inspect` writes `(42 : Int64)` (D360), which is source. The range rule is unchanged: `(5000000000 : UInt32)` is an error. |
| **expression annotation** *(D358, 2026-09-19)* | `(e : T)` annotates any parenthesized expression, and only a parenthesized one: a colon anywhere else after an expression is the syntax error it always was. A type variable in it is the enclosing signature's when that signature binds the name, and otherwise the annotation's own, rigid, as in a `let` signature. It takes a type and not a class context, and a pattern has none (`expr-annotation.md` §EA8, §EA9). It is what a literal writes where nothing else gives it a type, and D359 retired the suffix in its favour (§EA12). |
| **named and refined types** *(D814, D815, 2026-10-20)* | `(name : Type)` names an argument or a result, and `(name : Type where predicate)` refines it (`m4-refine.md` §RF13). A predicate is read by its own grammar in each type parser, D808's content and nothing more: integer literals, names, a qualified function applied to a name (`Bytes.length b`), `True`, `False`, `not`, unary `-`, parentheses and `+ - * < <= > >= == /= && \|\|`. Its operators are a chain, given their precedence as any chain is. Both parsers read the form wherever a type is written and the formatter prints it on one line (D820); `geng make` resolves a predicate's names against its signature, and a `let`'s against the signatures around it too (D823), and type-checks it as a `Bool` at `Int` (D821, D822, §RF17), and then refuses every named or refined type until refinements are checked (D819, §RF16) |
| **unused bindings** *(added in review)* | Gren evaluates every `let` binding and every top-level value whether or not it is used; under R1's DCE an unused one disappears, and the difference is observable through the same crash path that motivates the evaluation-order row. Pinned as the weakest rule both satisfy: **a binding that is used is evaluated no later than its first use; whether an unused binding is evaluated is unspecified, and a crash inside one is not guaranteed to occur.** The corpus may not assert on it either way |
| **local versus import** *(added in review)* | A local or top-level definition **silently shadows an unqualified import**, as Gren does (`Canonicalize/Environment.hs` `addLocalBoth`; `Environment/Local.hs:44`). The shadowing ban is between locals only. Two imports exposing the same name are an error at the use site, as today |

## S6 · `import X exposing (..)` is forbidden — **DECIDED**

> **A written import must list what it brings into scope.
> `import X exposing (..)` is rejected.**

Two things are explicitly *not* affected.

**`exposing (Type(..))` stays.** `import Maybe exposing (Maybe(..))` is a
different `(..)`: it is bounded by the type's own definition, and adding a
constructor to a type is *already* a breaking change, so nothing can arrive
behind your back. It is also the common case — in `core` today, `Type(..)`
imports outnumber module-level `(..)` imports 38 to 21.

**The implicit default-import preamble stays.** `Basics` and the other default
imports are brought into scope by the compiler, not by a written `exposing
(..)`, and they are unaffected. `1 + 2` still works in an empty module. This
is consistent with S1, where the operators are compiler-known anyway.

### Why, precisely — *corrected in review*

The readability argument is the usual one and is not the strongest. The sharp
argument is that **`(..)` makes the set of names in scope depend on a
dependency's *version*, so a non-breaking upstream release can be a downstream
compile error.**

The first draft of this section said the collision was with a *local*
definition and that D63's shadowing ban made it fail. **That was wrong on
stock Gren.** A local or top-level definition silently wins over an
unqualified import: `Canonicalize/Environment.hs`'s `addLocalBoth` returns
`Local` when the existing entry is `Foreign`, and `Environment/Local.hs:44`
merges top-level names with a left-biased `Map.union`. The shadowing error is
raised only between two locals. S5 now pins that rule for Geng too.

The hazard that actually exists needs **two imports**. A module writes
`import A exposing (..)` and either `import B exposing (..)` or
`import B exposing (foo)`, and uses `foo` from `B`. `A` then adds a `foo` in a
minor release. Every use of `foo` in the module is now `AMBIGUOUS NAME`
(`Env.Ambiguous`, raised at the use site by `findVar`). The downstream author
did nothing, the upstream author did nothing wrong, and the build breaks. It is
a narrower trigger than the draft claimed, and it is still a mechanism by
which the names in a module depend on a dependency's version, which is the
property that matters. K1's re-export makes the exposed surface larger and the
hazard correspondingly worse.

The decision stands on that plus readability; it does not need the stronger
claim, and the stronger claim is withdrawn.

Precedent runs one way: Go has no unqualified imports at all — every use is
`pkg.Name`. Python's `from x import *` and Haskell's unqualified imports are
allowed and universally discouraged. Geng's explicit `exposing` list is the
middle ground, and `(..)` is the hole in it.

### The migration is smaller than it looks

`core`'s 21 module-level `(..)` imports are dominated by `import Basics
exposing (..)` (`Set.gren:45`, `Time.gren:46`, `Result.gren:36`, `Maybe.gren:25`,
`Bytes.gren:34`, `Array.gren:52`, `Json/Encode.gren:30`, and more), which is
**redundant with the implicit preamble** — those lines simply delete. A couple
more are inside doc comments. The real migration cost in `core` is close to
zero.

> **Measured when it landed (Dnene121, `releasing.md` §RL18.5): not in
> `core`.** `core`'s modules are built without the preamble
> (`Parse/Module.hs`: the defaults import `Maybe`, `Array` and `String`, which
> `core` defines), so its `import Basics exposing (..)` lines were the only
> thing putting `Basics` in scope. Each now lists what its module uses, as the
> refusal's error gave it. Outside `core` the lines did simply delete.

For applications, `import Html exposing (..)` is the case that hurts, and
expanding `(..)` to the set actually used is exactly a source-to-source
transform. It is a good first customer for D61's migration tool, and the kind of
edit an LSP does on demand.

Cost, accepted: `import Html exposing (..)` is a real convenience in view code,
and losing it is the most visible day-to-day change in this document.

## S7 · `module X exposing (..)` is forbidden too — **DECIDED**

> **Every module lists what it exports.** `module X exposing (..)` is rejected,
> in applications as well as packages.

`exposing (Type(..))` in an export list stays, for D64's reason: it is bounded
by the type's own definition.

### Why, and it is not the same reason as D64

D64's argument was version skew, and it does not apply here — what a module
publishes does not change when a dependency is upgraded. This one has two
different arguments.

**It defeats unused-code reporting.** Under R1 everything is whole-program
monomorphized, so a private helper that nothing calls is *detectable*. With
`exposing (..)` there are no private helpers: everything is public, nothing is
ever provably unused, and the warning can never be issued. Core-level DCE will
still delete the code, silently — so the cost is not bytes, it is that the
compiler cannot tell you about work you no longer need. That applies to
applications exactly as much as to packages, which is why there is no
application exemption.

**An export list is an API decision, and `(..)` is the absence of one.** Adding
a helper to a package module publishes it, which makes it semver-relevant
without anyone choosing that. `classes.md` §2.4 already makes the published
class set a versioned property; the published *name* set should not be an
accident.

### Two costs, one of which needs an answer

**Test modules.** The common idiom is `module SomeTest exposing (..)` so a
runner can discover tests by reflection over the exposed values. Requiring an
explicit list means adding a test and forgetting to export it — a test that
silently never runs, which is the worst failure mode a test framework has.

**The answer is that `geng test` defines the convention**: a module contributes
tests through **one exported value** of a known type, and adding a test edits
that value rather than an export list. SEED.md asks for `geng test` to be
shipped alongside the compiler, so the convention is ours to set rather than a
package's to guess. This has to land with the runner, not after it.

**Internal application modules.** `module Page.Home exposing (..)` while
splitting an app is genuinely convenient and now has to be a list. Accepted;
it is the same trade as D64 and the same tools help.

### Migration

One instance in all of `node` (`node/src/Sqlite.gren:1`). Application code is
where it lives.

D61's migration tool can expand `(..)` into the module's actual top-level
definitions, which **preserves behaviour but not intent** — it exports
everything, because that is what `(..)` meant. Narrowing the list afterwards is
a human judgement the tool must not pretend to make. Worth saying plainly, so
nobody expects the tool to produce a good API.

## S8 · `Debug` is dev-only, and `Debug.log` is an optimization barrier — **DECIDED**

`core/src/Debug.gren:55` is:

```gren
log : String -> a -> a
```

An impure function typed as pure — **exactly what S2 forbids**. It survives in
Gren because nothing reorders it. Under R1 it would not: DCE, CSE and inlining
may call it once instead of a thousand times, hoist it out of a loop, or delete
it entirely, so `Debug.log` would stop working precisely in the situations you
reach for it.

The resolution keeps it and makes the compiler honour it:

- **`Debug` stays dev-only**, as Gren already documents it — *"not available for
  use in packages or production"* (`Debug.gren:3-4`). A `Debug` reference is
  rejected in a package and in an optimized build.
- **`Debug.log` is a Core primitive that passes may not touch.** It may not be
  eliminated, duplicated, reordered with respect to another `Debug.log`, hoisted
  out of a loop, or moved across a `Task` boundary. It is a barrier, and every
  Core→Core pass must know it.
- `Debug` exposes `log` and `todo` only. `Debug.toString` is gone — D16 replaced
  it with `inspect`, which is total, available everywhere, and pure.

This is the one sanctioned exception to S2, and it is affordable exactly because
it cannot appear in a package or a release build.

**The last bullet is built** (2026-09-09, `m1b-classes.md` §G45).
`core/src/Debug.gren` exposes `log` and `todo`, `corpus/reject/debug-tostring-removed`
is the rejection, and the REPL — which rooted `Debug.toString` by name in order
to reach the kernel module its printer calls — reaches that module through an
edge now, which is what `m1a-js-on-core.md` §J13 always said it should do.

**What did not go with it is the kernel walker.** `Gren/Kernel/Debug.js`'s
`_Debug_toAnsiString`, `Dict` and `Set` tag-matching included, has three callers
that `inspect` cannot take: `Debug.log`, whose type is `String -> a -> a` with
no constraint and therefore no instance to reach; the value an incomplete `case`
was handed; and the REPL, which prints an entry of any type. So Geng has two
printers — one pinned by `representation.md` R5 and written in Gren, one
untyped and per-runtime — and closing that is a decision about `Debug.log`'s
signature rather than a cleanup. It is registered, with `core.md` C13's
`debug_log` as the reason it matters beyond tidiness: a primitive handed an
unrendered value obliges every backend to carry a tag-walking printer.

**The signature is decided and built: `Debug.log : Inspect a => String -> a -> a`**
(**D158**, 2026-09-12, `m1b-classes.md` §G46). `log` renders with `inspect` in
Gren and hands the kernel the finished line, so what this section's first bullet
calls the dev-only exception no longer drags a printer into every backend:
C13's `debug_log` takes a `String`. One of the walker's three callers goes; the
crash path and the REPL keep it, and Geng still has two printers, which is now a
statement about a crash message and a development shell rather than about
ordinary code. *The crash path stopped calling it at D335 and D410 deleted the
REPL, so the walker is gone and `inspect` is Geng's one printer
(`m2-interop.md` §EI19, 2026-09-21).* The cost is that `Debug.log` cannot be put on a function, a
`Task`, or an abstract type whose author wrote no instance —
`corpus/reject/debug-log-at-a-function` is that half.

*And a measurement S10's barrier case needs before it is written* (§G46.6): two
`Debug.log`s in one `let` print in **name order** on the fork and in source order
on stock. That is `core.md` C6's binding order, which C6's own paragraph on
`Debug.log` predicted, and not this section's barrier — a pass may not move a
`debug_log`, and the lowering is not a pass. So `accept/debug-log-barrier` must
be about a loop, and it cannot live in the accept corpus at all while
`run.py --optimize` compiles every accept case with `--optimize`: `--optimize`
refuses a `Debug` reference before it emits anything.

*Built 2026-10-09 (D640, `m3-sweep.md` §SW24): the case is a loop, as this
says, and says `"debug": true`, which `run.py --optimize` already skipped.
`Debug.log` writes on standard error on every backend, where stock writes on
standard output.*

*The package half is built (2026-12-06, Dnene102, `releasing.md` §RL18.5).
Geng has no publish step, so it is refused where an author and a user each
meet the package: `geng package validate` and `bump` refuse a version whose
modules call `Debug`, and a build refuses a dependency reached by a version
whose modules do, naming the package. A package taken from a `[sources]` path
may call it in a development build, so that a library can be debugged from an
application, and `--optimize` refuses it there, since that check now reads the
dependencies too. `Debug` itself, in `core`, is the one module the check
skips. `corpus/resolve/debug-in-dependency` and
`corpus/refine/semver/debug-added` are the cases.*

*`@targets(…)` (Dnene262, `m6-availability.md` §AV4.1), 2026-12-29: on an
annotated value, before its other attributes, and on a constructor, before its
name.*

## S9 · Still open

Nothing here.

## S10 · Corpus obligations

- `corpus/reject/infix-declaration` — an `infix` declaration is rejected, in a
  first-party package as well as a third-party one.
- `corpus/accept/operator-precedence` — the fixed table, exercised at every
  precedence level and associativity, parsed identically with no imports in
  scope.
- `corpus/reject/extern-impure-type` — an `@extern` with a non-`Task` return
  type is rejected; the same declaration with `@externPure` compiles.
- `corpus/accept/evaluation-order` — argument, record-field and array-literal
  evaluation order is observable and identical on all four backends.
- `corpus/reject/literal-out-of-range` — `2147483648 : Int`.
- `corpus/accept/format-idempotent` — `geng fmt` is idempotent over the corpus,
  and preserves flat-versus-expanded choices.
- `corpus/reject/import-exposing-all` — `import X exposing (..)` is rejected,
  while `import X exposing (Type(..))` compiles and the implicit preamble still
  puts `Basics` in scope.
- `corpus/reject/debug-in-package` — a `Debug` reference in a package is
  rejected, and so is one in an optimized build.
- `corpus/accept/debug-log-barrier` — `Debug.log` inside a loop runs once per
  iteration in a dev build, and is not hoisted or deduplicated.
- `corpus/reject/module-exposing-all` — `module X exposing (..)` is rejected in
  an application as well as a package, while `module X exposing (Type(..), f)`
  compiles.
- `corpus/accept/negative-literal-min` — `-2147483648 : Int` compiles and
  equals `minInt`; `corpus/reject/literal-out-of-range` gains `-(2147483648)`.
- `corpus/accept/annotated-literals` — each sized literal is typed by
  `(n : T)` and round-trips through `inspect`; it was `accept/suffixed-literals`
  until D359 (`expr-annotation.md` §EA12), and `corpus/reject/number-suffix-retired`
  holds the old spelling to its error.
- `corpus/accept/local-shadows-import` — a top-level definition with the same
  name as an unqualified import compiles and the local is the one used; the
  same name from two imports is rejected at the use site.
- `corpus/accept/negative-number-patterns` — a pattern matches a negative
  number (S11), and `corpus/reject/negative-literal-pattern` refuses a minus
  sign with a space after it.

## S11 · A pattern matches a negative number — **DECIDED (Dnene139)**

**Dnene139 · `-1 ->` is a pattern.** Ohnotype's wishlist item 5, put on the
list by Gilbert on 2026-12-07. Gren refused a negative number in a pattern as
"not possible … at this time", and Geng did too (`m1b-int.md` §I20.5). The
workaround was an `if`.

The rule is the expression's, written in a pattern: a minus sign with the
digits right after it, decimal or hexadecimal, `-1`, `-0x10`, wherever a
number pattern can stand (a `when` branch, a constructor's argument
`Just -1`, an array's or a record's element, a function's argument). `(-1)`
is the same pattern, and `geng fmt` drops its parentheses as it does any
simple pattern's. A minus sign with a space after it is no pattern
(`reject/negative-literal-pattern`), as `- 1` is negation rather than a
literal in an expression. The value is what the range check sees, so `-128`
matches an `Int8`, `-129` is out of its range, and any minus on an unsigned
type is out of its range.

What it took:

- **The Haskell parser** (`Parse/Pattern.hs`) reads `-` only when a digit
  follows (`minusBeforeDigit`), and gives `PInt` the negated value. A plain
  `word1 '-'` broke `core` at once. After a constructor's argument the
  parser tries for another, and the `-` there is the branch's `->`.
- **The Geng parser** (`Compiler.Parse.Pattern`) reads the signed number
  `backtrackable`, in `topLevelParser` and in `term`, for the same reason:
  a lambda's arguments try for another pattern at `->`.
- **The Geng parser's operators** now check the indentation first, as the
  Haskell parser's `chompExprEnd` does (D86). Before, a branch that began
  `-1 ->` was read as the previous branch's body going on with a
  subtraction. Nothing could expose that while no branch began with an
  operator's character. It was a D86 disagreement in its own right: the Geng
  parser read a `|>` step written after a bare `when`, back at the
  pipeline's column, as part of the last branch. gren-format-lib's
  `Divergence/D34` pinned that reading, and its `elmFormatComparison.md` #34
  said the text compiles. Stock Gren 0.6.6 and the fork both refuse it ("I
  was not expecting to see a |> here"), and now so does the formatter. The
  fixture drops that function, and #34 says what was measured. Four
  compiler-common tests had an operator at a row's first column, which only
  a new declaration has in a file. Three now indent it, and the fourth
  holds that the expression ends there.
- **Nothing after the parsers changed.** `Can.PInt` already held an
  `Integer`, and every backend matched a negative constant.
  `accept/negative-number-patterns` matches `-1`, `(-2)`, `-0x10`, `Just
  -1`, `[ -1, x ]`, `{ at = -3 }`, `Int`'s least value, two `Int64`
  values, and `Int8`'s `-128` and `-1`. It passes on every target. Stock
  Gren refuses it, so it requires the fork's `negative-number-patterns`.
- **The formatter's fuzzers** see the new syntax.
  `gren-format-lib/tests/testfiles/NegativePatterns` is a seventh Geng
  suite for `fmt-fuzz`. In `gen-random.py`, a quarter of the number
  patterns are negative.
