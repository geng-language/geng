# Geng — compiler and platform architecture

Status: **draft for discussion.** SEED.md states the goals; this document is a
first pass at the shape of the thing, and at the decisions that have to be made
*before* code, because they are the ones that are catastrophic to change later.

Nothing here is settled. Section 10 lists what I need from you.

Background already on disk: `/home/gram/prj/gren-beam/docs/` (survey of eleven
BEAM languages) and `prototype.md` (a decided BEAM implementation plan). This
document deliberately revisits two of that plan's conclusions, because it was
written for a *single* new backend and Geng wants four.

---

## 1. "Platform" is two axes, not one

Gren has one `platform` field with three values: `common`, `browser`, `node`.
That conflates two independent things, and the conflation gets much worse at
five targets:

| | browser | node | BEAM | native exe | native lib | wasm |
|---|---|---|---|---|---|---|
| **codegen backend** | JS | JS | Erlang | machine code | machine code | wasm |
| **runtime / capabilities** | DOM, fetch | fs, net, proc | OTP, processes | POSIX | host-driven | host-driven |
| **entry point** | `Browser.*` | `main` + perms | escript / OTP app | `main` | C ABI exports | exported funcs |
| **scheduler** | event loop | event loop | BEAM processes | our own | host's | host's |

Native-executable and native-library share *everything* in codegen and differ
entirely in entry point and effect model. Browser and node share a backend and
differ in capabilities. WASM-in-browser and WASI share a backend and differ in
capabilities.

**Proposal:** `geng.toml` carries `target` (codegen) and `runtime`
(capabilities) as separate fields. Package compatibility is checked against
both. A package can be `target = "any"` / `runtime = "any"` (today's `common`),
or pin either axis — a package of BEAM bit-syntax helpers is `target = "beam",
runtime = "any"`; a package wrapping `epoll` is `target = "native", runtime =
"posix"`.

This matters immediately because it decides what `core` is allowed to contain.

---

## 2. The load-bearing decision: a typed Core IR is the compiler's waist

Everything else in this document is downstream of one choice: **where do the
backends attach, and what do they see?**

```
  source ──▶ parse ──▶ canonicalize ──▶ typecheck ──▶ ┌──────────┐
                                                       │   CORE   │  ◀── the waist
                                                       └────┬─────┘
                    shared Core→Core passes ────────────────┤
                    (specialize, inline, DCE, coverage,      │
                     profiling hooks, decision trees)        │
                                       ┌──────────┬──────────┼──────────┐
                                       ▼          ▼          ▼          ▼
                                      JS      Erlang       C/LLVM     wasm
```

**Core is serializable and versioned.** That single property buys four things
that are otherwise four separate projects:

1. **Backends are separate programs.** Each backend reads Core and writes text.
   A backend can be written in whatever language suits it — Geng for JS and
   Erlang emission, Rust for anything touching LLVM/Cranelift — without
   dragging the whole compiler into that language.
2. **Self-hosting becomes incremental and *testable*.** Port the frontend to
   Geng one phase at a time; the gate for each phase is "old frontend and new
   frontend emit byte-identical Core for the corpus." That is a far stronger
   test than "the output still runs," and it turns a terrifying 38k-line
   rewrite into a mechanical, verifiable grind — which is exactly the shape of
   work that AI assistance is good at and that your test-heavy policy wants.
3. **Cross-target differential testing.** One program, four backends, compare
   observable behaviour. Every backend audits every other backend forever.
4. **Tooling instruments Core, not source.** Coverage counters, profiling
   hooks, and `--checked` style contracts become one Core→Core pass that works
   on all four backends for free. Go-style built-in tooling across five targets
   is otherwise five implementations.

### 2.1 Core must be *typed*. This is where I disagree with `prototype.md`.

`gren-beam/prototype.md` §Q0.2 chose `AST.Optimized` as the IR, and for a BEAM
backend alone that was the right call — BEAM is dynamically typed, so throwing
types away costs nothing, and `Opt.GlobalGraph` arrives pre-DCE'd.

For a *native* backend it is fatal. `Opt.Expr` (`compiler/src/AST/Optimized.hs`)
carries no types at any node. Without types you cannot:

- choose a memory layout for a record or a custom type;
- unbox an `Int` or a `Float`;
- monomorphize or specialize;
- decide whether `==` on this value is a pointer compare, a word compare, or a
  structural walk;
- emit a C struct or an LLVM aggregate type at all.

`prototype.md` worked around this by reading `I.Interface` *alongside* the
optimized AST — types for exported values only, which is enough for `-spec`
emission and FFI arity checks but nowhere near enough for codegen.

There are two further JS-shaped losses in `Opt.Expr` that Geng should not
inherit:

- **Patterns are already lowered to decision trees** (`Opt.Case` +
  `Decider`/`Choice`). BEAM wants real `case … of` clauses and multi-clause
  function heads; `prototype.md` §12 lists "pattern reconstruction from
  `Canonical`" as deferred work precisely because the information was thrown
  away one stage too early. Keep patterns intact in Core and make decision-tree
  construction an *optional Core→Core pass* that the JS and C backends run and
  the Erlang backend skips.
- **`_g_fields` record-field frequency counting** exists solely to shorten JS
  property names. It is dead weight for every other target.

**Proposal:** Core is a typed, explicit-datatype IR lowered from `Canonical` +
the solved type annotations — GHC Core / OCaml Lambda shaped, not STG shaped.
Every binder and every node carries a type. Datatype declarations are preserved
so backends can compute layout. Patterns are preserved.

This is more work than reusing `Opt.Expr`, and it is the difference between
"we got BEAM working" and "we have a multi-target compiler."

---

## 3. Semantics that must be frozen before any backend is written

These are language decisions, not backend decisions, and each one is
expensive-to-impossible to change once there are packages in the wild. All of
them are invisible on JS alone, which is why Gren has not had to answer them.

### 3.1 Integers — the biggest one

Gren's `Basics.gren:98` documents `Int` as *"well-defined in the range `-2^31`
to `2^31 - 1`"*, outside of which behaviour is undefined. The JS implementation
actually gives ~53 bits, and `core` has recent commits fixing `String.toInt`
"near max safe integer" — the contract and the implementation have drifted, and
every target would resolve that drift differently:

| | JS | BEAM | native |
|---|---|---|---|
| natural int | float64 (53-bit safe) | arbitrary precision | 64-bit machine word |

**DECIDED: `Int` becomes exactly 32-bit signed with defined wrapping, and Geng
gains explicit sized types — `Int64`, `UInt32`, `UInt64`, `Float32`.**

Reasoning:
- It is *within* Gren's documented contract, so it is a specification tightening
  rather than a breaking change on paper (code that relied on >2^31 was already
  undefined).
- Cheap on JS (`|0`, `Math.imul`) and free on native.
- Costs a mask on BEAM after arithmetic, since Erlang integers are bignums.
  That is the one real price; `erlc` optimizes small-integer paths well and I
  think it is worth paying.
- **It falls straight out into protobuf support**, which SEED.md wants:
  `int32`/`int64`/`uint32`/`uint64`/`fixed32`/`fixed64` stop needing library
  emulation and become native types.

The alternative — `Int` = 64-bit — makes native and BEAM natural and forces JS
onto `BigInt` or lo/hi pairs, which is a large, permanent JS performance loss on
the heritage platform. Rejected on that basis.

### 3.2 Strings

Gren's `String` is a JS UTF-16 string. The public API is codepoint-oriented,
but it *also* exposes the code-unit layer: `unitLength`, `getUnit`,
`foldlUnits`, `foldrUnits`, `sliceUnits`, documented as *"code units are
represented by a 16-bit value."*

BEAM binaries are UTF-8. Native and WASM want UTF-8. Those five functions are
unimplementable off JS without a representation change or an O(n) transcode.

**DECIDED: `String` is UTF-8 everywhere, opaque, codepoint-indexed.**
Drop the `*Units` family from the portable API; if UTF-16 code units are needed
for browser interop, they belong in a `target = "js"` package. Add explicit
`Bytes` conversions and a grapheme API. JS pays for this (either a wrapper type
or transcoding at the FFI boundary) — that is the right direction to push the
cost, because the alternative poisons the other three targets permanently.

### 3.3 The magic polymorphic primitives

`==`, `compare`, `Debug.toString` (and later JSON and hashing) are magic in
three different ways today:

- **`==`** is `a -> a -> Bool`, implemented as a universal runtime walker
  (`_Utils_eq` in `Gren/Kernel/Utils.js`) that inspects `$` tags and `typeof`.
  It **crashes at run time on functions**.
- **`compare`** is constrained by a hardcoded supertype enum —
  `Type/Type.hs:110` is literally `data SuperType = Number | Comparable |
  Appendable | CompAppend`. This is why `Dict` and `Set` keys are restricted.
- **`Debug.toString`** is another universal walker.

All three require **runtime type information in every value**. Free on JS, where
objects are self-describing. On native it is the difference between a record
being `{int32_t x; double y;}` and being `{tag, ptr, ptr}` with two heap boxes —
it blocks unboxing permanently. On BEAM it is `prototype.md` §3.3's problem
verbatim: if `Array` becomes an Erlang tuple, a walker cannot tell it from a
constructor.

**Proposal, in two layers.**

**Layer 1 — semantics: witnesses in Core.** `==` stops being a primitive and
takes an `Eq a` witness; likewise `Ord`, `Show`, later JSON and hashing. The
*surface language does not change* — the user writes `a == b` and never sees a
dictionary; the elaborator inserts it. This is what makes the feature
well-defined and separately compilable.

**Layer 2 — performance: specialization as a Core→Core pass.** Monomorphize so
the witnesses evaporate and `eq_MyRecord` compares an unboxed `int32` field
directly.

#### Why layer 2 terminates — measured, not assumed

Full monomorphization terminates only if the set of type instantiations
reachable from a monomorphic root is finite, and **polymorphic recursion is
exactly what makes it infinite**. Measured against stock `gren 0.6.6`:

```gren
type Nested a = Nil | Cons { head : a, rest : Nested (Array a) }

depth : Nested a -> Int
depth n =
    when n is
        Nil -> 0
        Cons r -> 1 + depth r.rest
```

> `TYPE MISMATCH — The value at .rest is a Nested (Array a) but depth needs
> Nested a`

Rejected **even with a full annotation**: the recursive occurrence is
monomorphic, as in textbook HM. This matches `constrainRecursiveDefs`
(`Type/Constrain/Expression.hs:478`), where an annotated definition's body is
checked against rigid skolems that its own recursive occurrence shares.

Gren also has no higher-rank types and no first-class polymorphism. Those three
absences together are what make monomorphization decidable.

**Consequence: Geng can monomorphize far more confidently than GHC can.** GHC
has all three features, so it needs dictionaries as the real semantics with
`SPECIALIZE` as unpredictable best-effort. We can invert that — specialization
is the expected path, witness passing the fallback.

*(This belongs in the conformance corpus §8: if a later syntax change admits
polymorphic recursion, it silently breaks monomorphization, and a test is how we
find out.)*

#### What it buys

- No RTTI in values → unboxing on native; records become real structs.
- Dissolves the BEAM tuple/constructor ambiguity of `prototype.md` §3.3.
- **`==` on a function becomes a compile error instead of a runtime crash** —
  directly on SEED.md's "no exceptions" goal.
- `Debug.toString` becomes total.
- Per-type generated accessors for the C ABI, which D7 needs anyway.
- **`Dict` and `Set` keys stop being restricted to magic `comparable`.** Custom
  types as dictionary keys — a long-standing Elm/Gren pain point, and the change
  users will actually notice.

#### User-writable instances — typeclasses

**Direction: wanted.** What follows is the cost, given D1–D9.

**The architecture does not change.** Layer 1 + layer 2 above *is* the
implementation of typeclasses — dictionary passing plus specialization is how
GHC does it. An open instance set instead of a closed one changes nothing in
Core, `Low`, or any backend. **The entire incremental cost is in the frontend:**
instance resolution, coherence, termination checking, ambiguity, error messages.

**But the decision cannot be deferred**, because `core`'s *signatures* depend on
it and `core` is M0. `==` is either `a -> a -> Bool` or `Eq a => a -> a -> Bool`;
`Dict.insert` either takes a magic `comparable k` or an `Ord k` constraint. That
is every function in `Dict`, `Set`, `Json` and much of `Basics`. Deciding late
means a breaking change to every package in the ecosystem.

##### The four costs

**1. Coherence — corrupts data rather than failing.** If two packages can both
define `Ord MyType`, a `Dict` built with one ordering and read with another
silently loses keys. Not a type error; wrong answers. Today `comparable` is
compiler-defined, so there is exactly one ordering per type *by construction*,
and `Dict` correctness rests on that. Haskell has this bug class via orphan
instances. Rust does not, because of the **orphan rule** — implement a trait for
a type only if you own one of them. Enforceable; take it.

**2. A termination obligation that does not exist today.** D9 survives —
term-level polymorphic recursion stays rejected. But instances add a second
source of divergence: `instance Eq a => Eq (Array a)` makes dictionary
construction itself recursive. That case terminates because the type shrinks;
the general case does not, which is why Haskell has the Paterson conditions and
why `UndecidableInstances` exists. Rust hits the same wall from the other side —
`fn f<T>(x: T) { f(vec![x]) }` yields "reached the recursion limit while
instantiating", a compiler-gave-up error rather than a type error. **We would
need an instance-termination checker; nothing like it exists in the compiler
today.**

**3. Ambiguity, and D2 makes it worse.** Constrained inference admits ambiguous
types; the standard mitigation is defaulting rules, universally regarded as a
wart. With D2 this lands immediately: what type is `1` in `1 + 2` when `Int32`,
`Int64`, `UInt64` and `Float32` all have `Num`? Elm avoids this entirely because
`number` is a *closed* supertype resolved by unification. Open it and defaulting
is needed on day one, in the most common expression in the language.

**4. Error messages — in direct tension with the project's stated goals.**
`No instance for (Eq Foo) arising from a use of '=='` is the archetype of a bad
Haskell error. **Elm's error quality is partly a consequence of not having
typeclasses**: unification failures localize cleanly, constraint-resolution
failures do not. We inherit 11.9k lines of `Reporting/` built around the former.
Not a reason to refuse, but the bill comes due in the part of the compiler
SEED.md most wants excellent.

Two smaller ones: `deriving` is required alongside user instances (hand-writing
`Eq`/`Ord`/`Show` per custom type is intolerable), plus a rule for when a type is
both structurally derivable and has a user instance.

##### `comparable` and `appendable`

**DECIDED: `comparable` becomes an ordinary `Ord` class; the `appendable`
overload is dropped.** `Ord` as a real class is what unlocks custom types as
`Dict`/`Set` keys — the headline win above. `appendable` exists only to overload
`++` across `String` and `Array`: a lot of typechecker magic for very little,
and explicit `String.append` / `Array.append` costs users almost nothing. Two of
the four `SuperType` cases disappear outright, leaving `Num` (closed, per D11).

##### The tractable subset

Not all typeclass designs cost the same. Constrain the design up front:

- **Single-parameter classes only** — no multi-param, no fundeps, no associated
  types. Haskell 98, not modern GHC. Decidable, and good errors are achievable.
- **Rust-style orphan rule, enforced.** Kills cost 1 outright.
- **Paterson-style instance termination, with no escape hatch.** Bounds cost 2.
- **Numeric literals stay on a closed, compiler-known mechanism** even though
  everything else is open — `Num` as a *closed* class over the sized types.
  Highest-leverage constraint here: it buys typeclasses without buying
  Haskell's *user-configurable* defaulting. Mostly dissolves cost 3.
  **Amended:** one fixed defaulting rule is unavoidable under D2, because an
  unresolved numeric type variable has no machine representation to compile to.
  See `docs/classes.md` §0.

##### Sequencing

Under D1 the frontend at M0–M3 is still the *Haskell* frontend, so this is built
in Haskell and ported at M4 (mechanical, and the byte-identical-Core gate covers
it), or it waits for self-hosting while `core` sits frozen without it.

**Therefore: design the surface and the witness encoding now, implement
resolution later.** `core` is written against constrained signatures from the
start; in the interim the compiler derives every instance structurally and
rejects user-written ones. Same signatures, closed instance set, no coherence or
termination questions yet. Opening it later is purely additive.

#### Wrinkles to design through

- **Opaque types** cannot be derived structurally from outside. A package must
  *declare* which interfaces its opaque type supports and export the witness —
  a real addition to the package interface format.
- **JS code size** grows under monomorphization. Because it is a Core pass, the
  aggressiveness is tunable per backend: full monomorphization for native,
  selective specialization with witness fallback for JS.
- **Whole-program.** Full monomorphization wants it. Already true of Gren's JS
  path (`Opt.GlobalGraph` is whole-program), but it interacts with shipping a
  precompiled polymorphic library under D7 — either witnesses are retained in
  the artifact, or specialization happens at final link.

#### Convergence with D2

Sized integers mean `Int32`, `Int64`, `UInt32`, `UInt64` and `Float32` all need
`+`, and `number` is a **hardcoded four-value enum in the typechecker**. Adding
six numeric types to that enum is untenable; a real `Num` witness subsumes it.
D2 and this decision push the same direction, and the witness machinery should
be designed to absorb `number` / `appendable` / `comparable` rather than sitting
beside them.

### 3.4 Effects, `Task`, and concurrency — the project killer

`prototype.md` §11 is emphatic and correct about this: *three of the four dead
projects in the BEAM survey died at exactly this point, with codegen fully
working.* Gren implements `Task`/`Process` via `Gren/Kernel/Scheduler.js`, a
green-thread interpreter. Reimplementing that interpreter on the BEAM is
building a worse BEAM on top of the real one; on native it is a whole async
runtime; on WASM it depends entirely on the host.

**Proposal: the effect layer is an abstract, compiler-known interface with a
per-runtime implementation, not a portable library.** `Task` keeps a portable
*type* and a portable *combinator API*; its scheduler is supplied by the
runtime — BEAM processes, an async runtime on native, the microtask queue on
JS, the host on WASM. Effect managers, `Cmd`/`Sub`, and `Process` are then
runtime-provided rather than core-provided.

I would keep this entirely out of the first backend milestone, as
`prototype.md` did — but the *type-level* shape has to be designed now, because
it determines what `core` may contain and therefore what "portable package"
means.

### 3.5 Ports vs FFI — and killing the kernel splicer

Today, kernel code is JS text with a magic comment header, spliced by
`Gren/Kernel.hs` at chunk granularity (`GrenVar`, `JsVar`, `GrenField`,
`JsEnum`, `__Debug_crash` markers). It is a preprocessor over one specific
target language. Generalizing it to four targets means four splicers and four
hand-maintained copies of every kernel module, with no arity or type checking on
any of them.

**Recommendation, answering SEED.md's question: keep ports *and* add a typed
FFI, with different jobs.**

- **Ports** stay as the portable, effect-safe application boundary. Unchanged
  in spirit.
- **FFI** is how kernel and platform packages are written. The *declaration*
  lives in Geng source with a real Geng type signature; the *implementation*
  lives in per-target files. The compiler checks arity and marshalling against
  the declared type — `prototype.md` §6.2 found compiler-absorbed arity to be
  "the highest-leverage decision" for the BEAM backend, and it generalizes.
- FFI is gated on the `target` axis from §1: a package that uses `extern "js"`
  declares `target = "js"` and cannot be imported by a BEAM build. That is what
  makes the two-axis platform field earn its keep.

This lets `core` be written once, in Geng, with a handful of FFI declarations
whose implementations are supplied per target — rather than four forks of
`core`.

---

## 4. Backends, sketched

### 4.1 JavaScript
Port the existing backend to consume Core rather than `Opt.Expr`. This is not
busywork: **it is the proof that Core is sufficient.** If the JS backend can be
rebuilt on Core with no regressions against the existing test suite, the waist
is real. Do this before writing a second backend, not after.

### 4.2 BEAM
`gren-beam/prototype.md` is a decided, phased plan and most of it survives the
move to a typed Core IR — the calling convention (`f/N` body, `f/0` value), the
kernel-as-ordinary-`.erl`-modules decision, the `-spec` emission, the atom and
module naming scheme, and the whole verification approach all carry over
unchanged. Two things get *better* with typed Core: patterns survive, so real
`case` clauses and multi-clause heads are available in v1 instead of being
deferred; and types are available at every node, not just at exports.

### 4.3 Native — four separate decisions, don't collapse them

**(a) Codegen target. DECIDED: C, with LLVM IR left open as a later addition.**
Rationale: it is the cheapest way to get the project running, and because
backends hang off Core (§2), adding an LLVM backend later is additive rather
than a rewrite.

**One condition attached to "later, if we see the need."** It is only cheap if
the C backend is built as *two* stages, not one:

```
Core ──▶ [ Low ] ──▶ C printer
              └────▶ LLVM printer   (later, if needed)
```

`Low` is where closure conversion, boxing decisions, the calling convention,
and GC root handling live — everything that is about *lowering*, not about
syntax. The C printer is then a dumb pretty-printer over `Low`. If those
decisions instead get made inside the C emitter, "add LLVM later" becomes "write
a second native backend," and the option we are paying for now is worth nothing.

Concretely, that means not leaning on C features with no IR analogue for
anything load-bearing.

The comparison that led here:

| | LLVM IR (textual, via `llc`) | C | Cranelift |
|---|---|---|---|
| toolchain weight | heavy, C++ | already everywhere | Rust crate, light |
| x86/arm/Linux/Mac/Windows | yes | yes, for free | yes |
| wasm **linear-memory** | yes | yes | yes |
| wasm **GC** | no — see §4.4 | no | no |
| **embedding as a C library** | yes | trivially | yes |
| emitter is target-independent | **no** — per-triple | **yes** | no |
| debug info | good | poor | improving |
| codegen quality | best | good | good |

All three reach WebAssembly; LLVM's wasm backend is in-tree and is what Clang
and Rust's `wasm32-*` targets use. The differences are elsewhere:

- **Emitter portability, which is the real one.** LLVM IR is *not*
  target-independent: every module carries a `target triple` and a `datalayout`,
  and pointer size, struct ABI lowering and calling conventions vary. wasm32 has
  32-bit pointers, x86-64 has 64-bit — so for a GC'd language with boxed values,
  **object layouts change per target**. C insulates us from exactly that. This
  applies to arm32-vs-x86-64 just as much as to wasm.
- **Toolchain and libc.** C output gets wasi-libc, the sysroot, `wasm-ld` and
  emscripten's JS glue for free, because they are built around a C compiler
  driver. Emitting IR ourselves means owning more of the link step. Plumbing,
  not a capability gap.
- **WasmGC.** None of the three reach it. See §4.4.

Emitting textual LLVM IR and shelling out to `llc` keeps the compiler pure —
important if the compiler is a Geng program. But **C output deserves a serious
look**, because one backend covers native, wasm linear-memory, *and* the
embedding ABI with no exotic dependencies and no per-triple layout logic. Nim,
Chicken, Gambit and early GHC all took this route.

**(b) Guaranteed tail calls — the classic C-backend problem.** A pure
functional language needs them; **C does not guarantee TCO**, and this is a
calling-convention decision that shapes everything else in the backend.

Gren already handles *self* tail calls above the backend — `Opt.TailCall` /
`Opt.TailDef` become a `while` loop, and plain C `while` serves identically.
That covers most Elm-shaped code. The hard cases are mutual recursion and
CPS-style code. Options:

| | portability | cost | notes |
|---|---|---|---|
| self-calls → loops only | total | none | insufficient alone; mutual recursion breaks |
| trampoline | total | indirection on every call | the safe default |
| `musttail` attribute | clang, recent gcc | none | clean, but pins the C compiler |
| Cheney-on-the-MTA | total | fuses GC + calling convention | Chicken Scheme; elegant, and hard to back out of |

**DECIDED: trampoline now; `musttail` only if measurement justifies it.** Self
tail calls are already `while` loops above the backend, so only mutual and
general tail calls pay the indirection, and it builds with any C compiler rather
than pinning us to clang 13+ / gcc 15+ — which would cut against part of why D3
chose C. Same pattern as D5: portable thing now, measured upgrade later.

Note the last row **fuses this decision with (c)**. Given that (c) is decided as
*Boehm now, revisit later*, **Cheney-on-the-MTA is ruled out**: it is exactly
the option that would turn a later collector swap into a rewrite. The live
choice is trampoline vs. `musttail`, and both keep allocation behind a
`geng_alloc()` seam.

**(c) Memory management.** This, not codegen, is the hard part of a native
functional language, which allocates constantly.

| | native | wasm linear-memory | effort |
|---|---|---|---|
| conservative (Boehm) | works | **no** — see below | least |
| precise + shadow stack | works | works | moderate |
| precise + LLVM statepoints | works | works | moderate, LLVM-only |
| refcounting + reuse analysis | works | works | most |

**Conservative collection does not work on wasm.** The wasm operand stack and
locals are not addressable from inside the module, so a conservative collector
cannot find its roots. Boehm-on-wasm needs a shadow stack or forced spills to
linear memory — at which point we have done the work that precise collection
needed anyway.

So the GC choice is coupled to §4.4 and does not fall out of the native backend
for free: Boehm gets us running natively fastest but is a dead end for wasm; a
precise collector with a shadow stack is portable across every target we want;
refcounting with reuse analysis (Roc, Lean) is the best fit for a pure
functional language and much the most compiler work.

**DECIDED: Boehm now; revisit before wasm becomes a release target.** wasm is
not a primary target for the first milestones, and Boehm is the fastest route to
"it runs natively." The portable (precise, shadow-stack) collector is revisited
when wasm matters for a public release.

**What keeps that reversible.** The swap is a change in `Low` (§4.3a) rather
than a change to emitted code everywhere, *provided* two things hold:

1. All allocation goes through a single `geng_alloc()` seam — no direct Boehm
   calls in emitted code, and no Boehm types in `Low`.
2. Tail calls are trampoline or `musttail`, **not** Cheney-on-the-MTA (§4.3b),
   which fuses the collector into the calling convention.

If either is violated, "revisit later" silently becomes "rewrite later." These
are cheap to hold to now and expensive to retrofit.

**Choosing C also narrows what the eventual replacement can be.** LLVM
statepoints are off the table — we are not emitting IR — so precise collection
means an explicit shadow stack, which is in fact natural in C: emit a frame
struct per function and link it into a root chain. The revisit is therefore a
choice between **precise + shadow stack** (portable to every target we want,
costs a push/pop per call) and **refcounting + reuse analysis** (Roc/Lean; best
fit for a pure functional language, most work).

**(d) The embedding ABI. DECIDED: AOT, loadable from C / Python / Go. Runtime
source loading is rejected, not deferred.**

SEED.md pointed at gluon for "embed like Lua," which conflates two products:

- **AOT** — compile a Geng package to a shared library plus a generated C
  header. All Geng code is fixed at *our* build time; the host links or `dlopen`s
  it. This is the goal.
- **Runtime loading** (gluon, Lua) — the host feeds Geng *source* at run time.
  For a statically typed language that means the parser, typechecker and
  codegen live inside the embedded runtime, which is why gluon is 90k lines of
  Rust. **Not a backend — a second implementation of Geng.** Rejected.

"Loadable from C, Python and Go" is a stronger requirement than a static archive
and a header, and it drives four things:

**A handle table, and it is mandatory.** This is the hard part of embedding, and
Boehm (D5) makes it harder rather than easier. Boehm is *conservative*: it finds
roots by scanning the C stack and static data. A Geng pointer held by a Python
object on Python's heap, or by a Go value, **is invisible to it** and gets
collected. So the boundary cannot hand out raw pointers. The host receives an
opaque integer handle; the library keeps a handle table; the table is registered
as a GC root (`GC_add_roots`), and `geng_release(h)` drops it.

This does not overturn D5 — Boehm works fine behind a handle table. It converts
the table from an ergonomic nicety into a correctness requirement.

**Go is the hardest of the three hosts** and should be the one we prove against,
not the one we get to last. cgo forbids passing Go pointers to C that C retains,
and a Go process would be running two garbage collectors with two notions of the
stack (Go's stacks move; cgo calls run on a system stack). The handle discipline
above is what makes it work: Geng owns all Geng memory, and only handles and
copied bytes cross. If the design survives Go, C and Python are easy.

**Two ABI layers, not one.**

| | shape | for |
|---|---|---|
| generated natural signatures | `int32_t mypkg_fib(int32_t n);` | types with a direct C representation |
| handle-based generic API | `geng_call`, `geng_release`, accessors | records, custom types, closures, anything else |

Most hosts want the first and need the second to exist underneath it.

**It is the same design as §3.5's FFI, in the opposite direction.** §3.5 is Geng
calling *out* to C; embedding is C calling *in*. One type↔C mapping and one set
of marshalling rules should serve both. If they diverge we have designed the
same thing twice and will maintain two.

**DECIDED: synchronous, pure entry points only in v1.** Exported functions are
pure; anything effectful is the host's job. No scheduler in the embedded
runtime, and it sidesteps §3.4 entirely for the first release. The cost is
accepted: an embedded Geng library computes, and the host acts. Host-stepped
scheduling (`geng_step()`) is the natural later extension once §3.4 is settled;
an embedded runtime owning its own thread is rejected — two schedulers in one
process is worst-case under D7's Go host and makes Boehm-in-a-host considerably
harder.

### 4.4 WASM — two different targets wearing one name

There are two wasm stories and only one of them is reachable from §4.3.

**(a) Linear memory.** wasm32 as an ordinary LLVM/Clang target. We ship our own
GC compiled into the module and manage a heap inside a byte array. Essentially
free once §4.3 exists — but it means shipping a collector in every binary, and
every value crossing the JS boundary is marshalled into and out of that
linear-memory island.

**(b) WasmGC.** The typed structured-heap extension: the host VM owns the heap
and collects it. Small modules, no shipped GC, and real object-level interop
with the host instead of marshalling. For a garbage-collected pure functional
language in a browser this is plausibly the *right* target.

**LLVM does not target WasmGC, and this is not an oversight** — WasmGC's typed
heap does not map onto LLVM's IR model. Everything that targets it (Kotlin/Wasm,
Dart, `wasm_of_ocaml`, Guile's Hoot) emits wasm directly. So WasmGC is a
**fourth backend off Core**, not a target triple.

That gives three positions, and the choice reaches back into §4.3b:

1. **Linear memory only** — free with §4.3, forces a portable (non-conservative)
   GC, marshalling cost at the JS boundary, larger modules.
2. **WasmGC only** — a separate backend, but the browser story is much better
   and it needs no GC of ours at all.
3. **Both** — linear memory for WASI/server-side, WasmGC for the browser.

Toolchain support here moves quickly; the WasmGC-through-LLVM question in
particular is worth re-verifying before this is decided rather than taken from
this document.

Separately, and true in all three cases: the genuinely wasm-specific work is the
effect/runtime layer (§3.4), not codegen. That is an argument for getting
§3.4's *types* right early even though the implementation is deferred.

---

## 5. Self-hosting, and the conflict with SEED.md's Milestone 1

SEED.md Milestone 1 is: port the Haskell compiler to Geng, targeting JS,
*before* any new platform work. The concern with that ordering:

- It is ~38k lines of Haskell (`compiler/src` 32.6k, `builder/src` 5.8k,
  `terminal` 1.7k), of which `Reporting/` alone is 11.9k.
- It ports a **JS-shaped compiler**, so the multi-target restructuring in §2
  happens afterwards — meaning much of the ported code gets reworked.
- The pieces where a Geng port is genuinely risky are the ones you'd hit first:
  `Type/UnionFind.hs` and `Type/Solve.hs` depend on mutable state and are the
  performance floor of the whole compiler.
- Nothing is learned about the platform problem until it is done.

**DECIDED: the alternative ordering below.** Core IR first, self-hosting later,
gated on byte-identical Core.

- **M0 · Freeze semantics.** §3.1–3.5. Cheap now, catastrophic later. Includes
  fixing the known `compiler-common`/`core` bugs you've been hitting via
  `gren-format`, with tests, since that code is the seed of the Geng frontend.
- **M1 · Core IR in the Haskell fork.** Define typed Core, lower `Canonical` →
  Core, serialize it, and **re-target the JS backend onto Core**. Ship the
  conformance corpus and the differential harness. Success = existing JS test
  suite passes with the JS backend reading Core.
- **M2 · Second backend from Core — BEAM.** Written in Geng, consuming
  serialized Core. Proves the IR boundary is real, and builds the self-hosting
  muscle on 4k lines instead of 38k.
- **M3 · Native.** Backend + GC + C ABI.
- **M4 · Self-host the frontend**, incrementally, gated on byte-identical Core
  against the Haskell frontend per phase.
- **M5 · WASM**, and the runtime/effect layer per target.

The trade, accepted knowingly: this route keeps a Haskell dependency around
longer than SEED.md wants. What it buys is that the restructuring happens once,
the self-hosting port has a machine-checkable oracle, and we find out whether
the design works at M2 instead of after M1's grind.

---

## 6. Tooling, and why Core pays for itself again

SEED.md wants Go-style batteries: test, coverage, profiling, format, docs.
Across five targets that is nominally five implementations of each. It isn't,
if they attach at Core:

- **Coverage** — a Core→Core pass inserting counters. Works on every backend.
- **Profiling** — same, instrumentation at Core.
- **`geng test`** — the runner is per-runtime (it has to be), but the
  instrumentation and the reporting are shared.
- **`geng fmt`, `geng docs`, LSP** — these attach at the *source/Canonical*
  end, not at Core, and they are the strongest argument for eventually
  self-hosting the frontend: they want the frontend as a library, in a language
  you can iterate in.

Your existing packages (`gren-argparse`, `gren-unit-node`, `gren-toml`) are the
CLI and config substrate for all of this, and `gren-toml` is what makes the
`gren.json` → `geng.toml` move cheap.

---

## 7. Packaging, namespaces, protobuf

SEED.md notes `elm-protobuf`'s trouble with the absence of nested packages.
Concretely: one package per repo, a flat `exposed-modules` list, no
sub-packages, no re-export, and no stable mangling from a `.proto` FQN to a
module/type name. Generated code from a large `.proto` tree therefore either
collides or gets very ugly.

Things worth designing together, since they interact:
- module re-export / aliasing, so generated code can present a tree;
- whether a repo may publish multiple packages;
- a specified mangling for generated code;
- `geng.toml` replacing `gren.json`, carrying the `target`/`runtime` axes.

Sized integer types (§3.1) remove the other half of the protobuf problem.

---

## 8. Testing

The multi-target design hands us test leverage that single-target languages
don't have — worth building the harness early, given SEED.md's emphasis:

1. **Differential execution.** One corpus program, every backend, compare
   observable output. Every backend audits every other, forever.
2. **Golden Core.** Source → serialized Core, byte-compared. Catches frontend
   regressions with no backend involved, and is the gate for the self-hosting
   port (§5).
3. **Parser round-trip and fuzzing.** `parse → print → parse` is stable. This is
   where your `gren-format` findings become regression tests.
4. **Golden error messages.** `Reporting/` is a third of the compiler and is
   pure data → text — the most mechanical part to port and the easiest to test
   exhaustively.
5. **Conformance corpus.** One suite every backend must pass, from day one, so
   "supported platform" has a definition.
6. **Constraint-failure provenance.** Per D12, the solver must *retain why* it
   was looking for an instance — the originating call site and the chain of
   instance steps — rather than reporting only that resolution failed. GHC's
   errors are poor largely because that provenance is discarded before
   reporting. This is a constraint on the solver's design, so it has to be a
   goal before the checker is written, not a reporting pass bolted on after.

---

## 9. What I'd do first, concretely

Independent of how §5's ordering question resolves:

1. Clone the `gren-lang` repos into place and cut the `geng` branch (SEED.md
   step 1) — nothing below depends on the ordering question.
2. Write the conformance corpus and the differential harness against **stock
   Gren**, before any fork diverges. It is the baseline, and it is only
   trustworthy if it predates the fork.
3. Fix the known `compiler-common` / `core` bugs with tests (SEED.md step 2).
   That code is the seed of the Geng frontend either way.
4. Write down the §3 semantic decisions as a spec with tests that encode them.

---

## 10. Decision register

**Decided**

| # | Decision | Where |
|---|---|---|
| D1 | Build order: **Core IR first**, JS backend re-targeted onto it, then BEAM, self-host later gated on byte-identical Core | §5 |
| D2 | `Int` = **32-bit signed, wrapping**, plus `Int64` / `UInt32` / `UInt64` / `Float32` | §3.1 |
| D3 | Native codegen: **C**, with LLVM IR kept open as a later *additive* backend | §4.3a |
| D4 | C backend is **two stages** — Core → `Low` → printer — so D3's option stays cheap | §4.3a |
| D5 | GC: **Boehm now**, revisit before wasm is a release target | §4.3c |
| D6 | **Cheney-on-the-MTA ruled out** for tail calls; it would make D5's revisit a rewrite | §4.3b |
| D7 | Embedding: **AOT, loadable from C / Python / Go**. Runtime source loading rejected. Implies a mandatory handle table and one type↔C mapping shared with the §3.5 FFI | §4.3d |
| D8 | `String` is **UTF-8 everywhere**, opaque, codepoint-indexed; the `*Units` API leaves `core` for a `target = "js"` package | §3.2 |
| D9 | **Monomorphization terminates** — verified against stock gren 0.6.6: polymorphic recursion is rejected even when annotated. Goes in the conformance corpus | §3.3 |
| D10 | **Typeclasses are the direction.** Surface and witness encoding designed now so `core` carries constrained signatures; resolution implemented later, closed (compiler-derived) instance set in the interim. Opening it is additive | §3.3 |
| D11 | Typeclass design is constrained to the tractable subset: **single-parameter classes, enforced orphan rule, Paterson-style termination, numeric literals on a closed mechanism with one fixed defaulting rule** — *amended*: "no defaulting" proved unachievable under D2, see `docs/classes.md` §0 | §3.3 |
| D12 | **Constraint-failure provenance is a solver design goal**, not a later reporting pass: the solver retains the originating call site and instance chain | §3.3, §8 |
| D13 | `comparable` → an ordinary **`Ord` class**; the **`appendable` overload is dropped**. Two of four `SuperType` cases disappear; only closed `Num` remains | §3.3 |
| D14 | Tail calls: **trampoline now**, `musttail` only if measured. Self tail calls are already loops, so only mutual/general calls pay | §4.3b |
| D15 | Embedding v1 exposes **synchronous, pure entry points only**. Host-stepped scheduling is the later extension; an embedded runtime with its own thread is rejected | §4.3d |
| D16 | Derived stringification is **`inspect`, available in optimized builds and in packages**, format documented as unstable. Elm's dev-only restriction was an artifact of the runtime walker and does not survive §3.3. `Debug.todo` stays dev-only | §3.3, `docs/classes.md` |

**Open**

All questions in this document are answered. The class hierarchy that D10 and
D13 require of `core` is specified in **`docs/classes.md`**, which carries its
own open sub-decisions.
