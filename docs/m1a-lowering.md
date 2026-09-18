# What the lowering had to decide

Status: **findings, not decisions.** Written 2026-09-05 while building
`Canonical` → Core. `core.md` §C2 is the grammar and it is complete as a
grammar; what follows is the places where writing the lowering against it
turned up something the specification does not settle, or settles in a way that
does not survive contact with the frontend. Nothing here overrides a decision.

---

## L1 · The file table cannot hold file paths

`core.md` §C5 and `Core.AST` both write the span table as `FileId → FilePath`,
so that a node inlined across a module boundary still says where it came from.
The reasoning is right and the type is wrong.

A path is where a machine happened to keep the source. It is absolute in one
build, package-relative in another, and different again when the same package
is built from a tarball in a cache directory rather than from a checkout. C10's
gate is that the Haskell and Geng frontends produce **byte-identical** Core for
the whole corpus, and a path cannot survive it — not across machines, not
across two developers, not between CI and a laptop.

A **canonical module name** is stable, identifies the source exactly as
precisely as a path does, and is already on the module being lowered. Turning
one into a path for an error message is the build system's job, and it already
does it: `Build.hs` carries a `Details.Local path` beside every module it
compiles.

`FileTable` is therefore `FileId → ModuleName.Canonical`. Nothing else in C5
changes: a span is still `(fileId, start, end)`, still three varints, and still
on every node.

## L2 · Type abstraction is the elaborator's, so binder types are unquantified

C2 has `ETyLam`, `ETyApp`, `EWitLam` and `EWitApp`, and R1's specialization
erases exactly those four. At M1a there are no classes, so witnesses do not
exist; the question is whether the lowering should introduce the type half
alone.

It should not, and the reason is not effort. Introducing `ETyApp` means
computing, at every use of a polymorphic name, the substitution that
instantiates it — which is the elaborator's job at M1b, done there with the
constraint solver's answers, for witnesses and types together. Doing the type
half now, separately, in a second implementation, is the same trade `core.md`
§N5's option B was rejected for.

**Binder types are unquantified for the same reason.** A `TForall` with no
`ETyLam` to bind it is decoration; a `TForall` applied to some binders and not
others is a lie the golden test would have to encode. So no expression node
carries a quantified type at M1a, and `isSpecialized` answers `True` for a
module that has not been specialized — which is honest about the nodes and
misleading about the name. It becomes true at M1b.

*Amended at M1b, 2026-09-07 (`m1b-classes.md` §G26).* **The two halves come
apart, and it is the witness half that arrived first.** A witness parameter is a
value parameter: `EWitLam` binds one, `EWitApp` passes one, and neither needs a
type to be abstracted or applied first. Type abstraction is what a
*monomorphizer* needs, so it lands with the specializer rather than with the
elaborator, and this section's argument survives in the form it was really
about — an `ETyApp` with no `ETyLam` to answer it is still decoration.

The rule that replaces "no expression node carries a quantified type" is
narrower and statable: **a definition is quantified in Core exactly when it is
constrained.** Those are the ones with witness binders, so their `TForall` names
something real; every other definition keeps the unquantified type this section
gives it. `isSpecialized` still answers `True` for an unspecialized module, and
now says something false rather than merely misleading — it becomes true when
the specializer lands.

## L3 · Partial application stays implicit

C3 says a partial application is "an `ELam` closing over the supplied
arguments, so it is visible rather than inferred". Deciding that an application
*is* partial requires the callee's arity, and for an imported function that is
not in the module being lowered — it is in an interface, or after DCE, in
whatever survived.

So it is a Core→Core pass, and C11 gives M1a none. `EApp` at M1a means "apply
these arguments", with the callee's arity a separate question. The dual-entry
scheme C3 describes is what makes that safe: a backend always has a curried
entry to fall back on.

The one arity question the lowering *does* answer is constructors, because it
can: a constructor's arity is on the constructor. `Just x` is one saturated
`ECtor` and a bare `Just` is an `ELam` around one. Without that, `ECtor` would
almost never be produced and the node would be describing the AST's shape
rather than the program's meaning.

## L4 · `EPrim` and `ECrash Todo` wait for `core`

C2 says `Debug.log` *is* the primitive `debug_log`, and C5 gives `ECrash` a
`Todo` kind. Neither can be produced yet, and the reason is the same for both:
C13's rule is that only `core` names a primitive, through `@prim`, and `core`
does not have those annotations until it is rewritten at M1b.

Producing them anyway would mean the lowering deciding which `core` functions
are primitives — a second copy of C13's table, in Haskell, that M1b would then
have to keep in step with the real one. `Debug.log` and `Debug.todo` lower as
the ordinary `Debug` functions they still are, and `ECrash` at M1a means
`IncompleteMatch` only.

***`EPrim` is closed, 2026-09-09*** (`docs/m1b-int.md` §I10, D143). `@prim`
parses in both frontends, is refused outside `core`, is checked against
`Core.Prim`'s table by inferring the declaration's body against it, and lowers
to an eta-expanded `EPrim` the way a bare constructor lowers to an
eta-expanded `ECtor`. `Bitwise.and`, `.or`, `.xor` and `.complement` are the
first four `core` functions written that way, and one kernel name —
`gren-lang/kernel:Bitwise.and` — left the linked programs' `missing` list as a
result. *`Basics.add`, `.sub` and `.mul` followed on 2026-09-10 with D144
(§I11), and `Core.Low` gained an `EPrim` case with them, so the C spike's
arithmetic goes through the primitives rather than through a kernel name
monomorphized by representation.*

***`ECrash Todo` is still open***, and the reason above still holds for it: it
waits on `Debug.todo`, not on `@prim`.

***`ECrash Todo` is closed, 2026-09-17: D335*** (`warts.md` §7 item 3). The
interim state was not unfinished but broken (`m1b-extern.md` §H18.4):
`Debug.todo` was a point-free alias of a kernel closure that wanted a module
name and a region, and answered a JavaScript function at any type.

- **What the lowering writes.** `Debug.todo message`, from any module, is
  `ECrash (Todo place message)`: `place` is stock's words for where the
  reference is, `` TODO in module `Main` on line 19 `` (or `on lines 19
  through 21`), rendered from the referring module and the reference's own
  region; `message` is the lowered argument. Anything the result is applied to
  after that is an `EApp` of the crash. `Debug.todo` used as a value is
  `\m -> ECrash (Todo place m)`, so it crashes when it is handed a message, as
  stock's does. `Debug`'s own definition, `todo message = todo message`, is the
  same rewrite and not a recursion.
- **Why the message is an expression** (C5 amended). `Todo Text` could hold a
  literal, and a message need not be one: stock prints whatever string it was
  handed. Keeping it as text would have meant refusing a computed message or
  dropping it, and a crash that loses its reason is the thing this crash
  exists to prevent. So `Todo` is `Todo Text Expr`, the one crash with a
  child, and every walk over Core visits it: `Refs` (its references link),
  the three passes, `isSpecialized`, `Pretty`, and the wire format's `Crash`,
  which gained `Expr message = 3` beside `todo` (`m1a-wire.md`).
- **What a backend does with it.** JavaScript evaluates the message and calls
  `_Crash_todo(place, message)`, an emitted helper that throws stock's
  `Error(place + "\n\n" + message)`, so the program ends the way D257 ends any
  uncaught crash. The C spike has no `String`, so `Core.Low` reports `place`
  and does not evaluate the message.
- **What left the kernel.** `_Debug_todo`, `_Debug_todoCase`,
  `_Debug_crash__PROD`, `_Debug_crash__DEBUG` and `_Debug_regionToString`:
  `Debug.js` went from 322 lines to 229. What is left is `log` and the REPL's
  untyped walker.
- **The corpus.** `accept/debug-todo` writes a line, then `Debug.todo`s with a
  computed message; it pins exit status 1, the first line of stderr as
  `` Error: TODO in module `Main` on line 31 ``, and the line written before.
  It passes on every fork target. Stock has no task `main` and skips it.
- **Gates.** `run.py` 984 case-runs, 847 pass, 37 known divergences, 100
  skips, no failures; `core-golden` adds the case and moves `deps.sha256` for
  `Debug`; `wire` covers `crash` for the first time (2 nodes) and its two
  malformed `Crash` files still separate the readers once the new field is
  `optional`, as C10's profile wants a submessage that may be absent;
  `packages/core-wire`'s `V5.geng` is regenerated and `proto` passes; `fmt`,
  `spike`, `repl`, `cache`, `resolve`, `suites` unmoved; `cabal test` 391/0.

***And `--optimize` refuses it again, 2026-09-18: D346.*** D335 had a side
effect nobody chose. `--optimize` refuses a module that calls `Debug`, and the
fork's check, `Nitpick.Debug.hasDebugUses`, looks for an `EGlobal` whose home
is `Debug`, because canonicalization makes every `Debug` reference one. Once
`Debug.todo` lowered to an `ECrash` instead, the check stopped seeing it, and
`--optimize` accepted a program stock refuses. It came to light with
`accept/bool-short-circuit` (D344), the first case stock runs that calls
`Debug.todo`. Gilbert: refuse it. `hasDebugUses` now also walks each binding
for a `Todo` crash. The other crash kinds are the compiler's and are not
`Debug` uses. The two cases that call `Debug.todo` on purpose, `debug-todo`
and `bool-short-circuit`, say `"debug": true` in `case.json`, and `run.py
--optimize` skips them with that reason, where each would otherwise fail on
every target. Checked by hand:
before the flag, both failed under `--optimize` on every target with
stock's `DEBUG REMNANTS` report.

## L5 · `Gren.String` is not text

`Can.Str` and `Can.Chr` hold `Gren.String`, and a `Gren.String` is **JavaScript
string-literal source**: raw bytes where the source had raw bytes, a backslash
and an `n` where the source had `\n`, and `\uXXXX` — a surrogate *pair* for an
astral code point — where the source had `\u{...}`. The JS backend pastes it
into its output, which is why it is stored that way.

C2's `LString` is UTF-8 and C8's `LChar` is a code point, so both are decoded.
Two consequences worth stating:

- **`"A"` and `"\u{41}"` are one string.** They are two different
  `Gren.String` values, and Core cannot be byte-identical across frontends on a
  representation where a second frontend would have no reason to invent the
  same escaping.
- **`Core.Text` is a separate type from `Gren.String`**, so that putting the
  undecoded form into Core is a type error rather than something to remember.

Reading `Gren/String.hs` closely enough to write the decoder turned up a real
bug in it, written up as
`docs/upstream/compiler-u-ffff-becomes-a-surrogate-pair.md` and fixed in the
fork. It was already known upstream, as `gren-lang/compiler#384`.

## L6 · Constructor argument types are declared, not instantiated

`m1a-node-types.md` §N9's table says a `PCtor` pattern's argument types are
cached on it already, and they are — but the cache holds the type the
constructor was **declared** with. `Just`'s argument is `a`, not the `Int` the
pattern is matching.

Instantiating is a substitution of the datatype's parameters, taken from the
type the pattern is being matched against, which the top-down derivation
already has. It is three lines. The reason it is worth writing down is what
happens without it: not a wrong type on a binder nobody reads, but a hard
failure the moment a constructor argument is itself a record or array pattern
and the lowering asks a type variable for a field. The first real module hit
it.

## L7 · `Bool`'s constructor tags are written down once

Core has no conditional, so an `if` is a `case` on `Bool` — which needs
`True`'s tag, and an `if` node carries no union to read it off. A pattern does:
`Can.PBool` keeps the union.

So the tags are a constant, and every `True` or `False` **pattern** checks the
constant against the union it came from. A reordering of `type Bool = True |
False` in `core` is then a loud failure rather than silently swapped branches.

## L8 · Effect managers and ports are both lowered

**Managers, since 2026-09-06** (`core.md` C17, D83). An `effect module` used to
become a manager node with no Core counterpart at all, and the ten names that
node stands behind — `Task.command`, `Time.subscription` and eight more — were
dangling in every linked program. They are Core now, in two pieces, because a
manager is two kinds of thing:

- `command` and `subscription` are ordinary bindings whose body is
  `Platform.leaf "<module>"` — `'entries'` in `Core.Lower.Module`. That is not a
  re-encoding of the value; the kernel function closes over the module name and
  reads nothing else, so it *is* the value.
- `Core._moduleManager` is a declaration naming the kind and the four or five
  functions a runtime assembles. Registering a manager is a load-time assignment
  into the runtime's own dictionary, of a record with the runtime's own field
  names, and neither is something a Gren expression computes.

`Core.Program` roots the five functions from each entry binding, so reaching
`Task.command` is what makes the `Task` manager live — the rule the old pipeline
gets from its `Opt.Link` to `$fx$`.

**Ports, since 2026-09-06** (`core.md` C18, D84), and they split the same way
with the halves the other way round:

- The **converter** — the JSON encoder or decoder `Optimize/Port.hs` derives from
  the payload type — is ordinary Core. It is applications of `Json.Encode`,
  `Json.Decode` and `Maybe` and nothing else, and `Core.Lower.Port` is that file
  written against `Core.AST`.
- The **call around it** is not. `_Platform_incomingPort` and its two siblings
  are raw uncurried JavaScript functions with no `F3` wrapper, so no Core
  application compiles to the call; and an input-less task port passes a
  JavaScript `null` where the encoder goes and another where the input goes.
  `Core._modulePorts` names the pieces, `PortTask` carries the absent input as a
  `Maybe`, and each backend assembles what its runtime wants.

A port needs no rule to keep it alive, unlike a manager: a program refers to it
by name and the declaration defines that name, so `Core.Program` links it the
way it links a binding.

One thing changed in the port. A `Maybe` payload decodes with
`Json.Decode.nullable`, which `core` defines as the very expression
`Optimize/Port.hs` inlines — `oneOf [ null Nothing, map Just d ]`. Naming the
function rather than re-deriving it is what keeps `Maybe`'s constructor *tags*
out of a pass that sees one module's declarations and not `core`'s.

**`main`, since 2026-09-06** (`core.md` C19, D85), and it splits the same way
again. The binding is ordinary Core; what a runtime *does* with it is chosen by
its type — printed for a `String`, handed to the virtual DOM for an `Html msg`,
applied to a flags decoder for a `Program` — and the emitted code no longer has
the type. `Core._moduleMain` records the choice, and for a `Program` the decoder
beside it. The decoder cost nothing to write: flags arrive from the same
JavaScript an incoming port's payload does, `Optimize.Port.toFlagsDecoder` was
*defined* as `toDecoder`, and `Core.Lower.Port` was already written.

Which kernel function each kind is handed to stays out of Core, as it does for a
port. `Core.Program` adds edges from the `main` binding to what the decoder
names, so the decoder is reachable exactly when the entry point is.

**Nothing is dropped any more,** so `unloweredEffects` and the dump's `-- not
lowered:` trailer are both gone. They existed so that a quietly shorter list of
definitions could not pass for a complete one; a function whose answer is always
empty reads as though something is still being checked, which is worse than no
function.

## L9 · Obligations

- [ ] `ETyLam`/`ETyApp` and quantified binder types, with the elaborator (L2).
- [ ] The partial-application pass (L3), with the other Core→Core passes at M1b.
- [x] `EPrim`, with `core`'s `@prim` table (L4). *Done, 2026-09-09:
      `docs/m1b-int.md` §I10 (D143). The lowering eta-expands, so `EPrim` is
      saturated wherever it appears; `Generate.CoreJS.Prim` is the JS side and
      covers the widths whose Gren types exist. Both backends consume one as of
      2026-09-10 (§I11, D144): `Core.Low` emits `geng_prim_<name>` and
      `Generate.CoreJS` emits the primitive inline at a saturated call to a
      binding that is one.*
- [x] `ECrash Todo` (L4). *Done, 2026-09-17: D335. `Todo` carries the
      message as an expression, and `accept/debug-todo` holds it.*
- [x] Effect managers (L8). *Done, 2026-09-06: `core.md` C17 (D83). A manager
      is a Core declaration and `command`/`subscription` are ordinary bindings,
      which is what took the last `MissingValue` out of a linked program.*
- [x] Ports (L8). *Done, 2026-09-06: `core.md` C18 (D84). A port is a
      declaration whose converters are Core, and `bench/ports` is the program
      that exercises it — nothing in `core`, `node` or `url` declares a port, so
      the thing that had been missing was a program rather than a reason. It
      found an upstream ordering bug on the way,
      `docs/upstream/compiler-a-port-is-emitted-before-its-kernel.md`.*
- [x] The frontend determinism audit (`core.md` C6). *Done, 2026-09-05:
      `docs/m1a-determinism.md`.* `Map` does not happen to iterate — `Data.Map`
      is an ordered tree — so the evidence was better than it looked and the
      audit's real subject turned out to be whether each order is *specified*
      well enough for a second frontend to reproduce it. It also found that the
      earlier "two cold runs agree" was measured on a non-threaded dev build;
      the bytes now agree across `-N1`, `-N16` and `-O0`/`-O2`. One decision came
      out of it and is taken: a module's definitions were in whatever order
      `Data.Graph.stronglyConnComp` produced (§T2), and are now in `core.md`
      C14's — dependency order, least-named ready group first — which the
      lowering, a `let` run and the linker all get from `Core.Order`.
