# Geng — compiler and platform architecture

Status: **draft for discussion.** The original statement of goals, `SEED.md`,
is retired; `git log -- SEED.md` has it. This document is a
first pass at the shape of the thing, and at the decisions that have to be made
*before* code, because they are the ones that are catastrophic to change later.

Reviewed 2026-09-05, and §10's register was reopened at that review. **M0 is
now closed**: O1–O6 are answered, each as a document under `docs/`, and their
decisions are D25–D45 in §10. Where a section below is superseded by one of
those, it carries an **Amended by M0** note pointing at the document — the
original text is kept so the reasoning that led there survives.

**O7–O9 are closed too**, as D46–D54. **Reviewed again 2026-09-05** (D71–D74
and the amendments listed under "Decided in review" in §10): four gaps that
would have blocked M1a/M1b are decided, two rationales were corrected, and
three non-blocking items were reopened as O10–O12 and then closed as
D75–D77. The register is empty again.

The documents: `docs/core.md` (O1), `docs/arithmetic.md` (O2),
`docs/portable-core.md` (O3), `docs/ffi.md` (O4),
`docs/int64-migration.md` (O5), `docs/representation.md` (O6),
`docs/wasm.md` (O7), `docs/packaging.md` (O8), `docs/classes.md` §8 (O9),
`docs/unicode.md` (O10).
`docs/open-items.md` records what closing them changed and tracks what is left
to do.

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
| **runtime / capabilities** | DOM, fetch | fs, net, proc | OTP, processes | `os` (fs, net, proc) | host-driven | host-driven |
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
"linux"`.

**The runtime axis is a hierarchy, not a flat enum.** The first draft wrote the
native runtime as "POSIX". SEED.md lists Windows as a native target, and Windows
is not POSIX: no `fork`, no POSIX signals, `HANDLE`s rather than file
descriptors, UTF-16 paths with drive letters. Go and Rust never expose POSIX to
the user; each ships a portable OS layer (`os`/`net`/`time`; `std::sys::unix` and
`std::sys::windows`) with a per-OS implementation underneath. Geng does the same:
the native runtime value is **`os`** — a portable file, network, process,
environment and clock API, implemented once in the C runtime with per-OS source
files. Below it sit `linux`, `darwin` and `windows` for packages that reach raw
system calls, and `any` sits above everything:

```
any ─┬─ browser
     ├─ node ─────────── (a node package that shells out to `ls` is node-on-linux)
     ├─ beam
     ├─ os ───┬─ linux
     │        ├─ darwin
     │        └─ windows
     └─ host
```

A package declares the *most general* runtime it works on; a build is compatible
with a package when the build's runtime is at or below the package's declared
runtime. Go's `GOOS` build tags are the flat version of this rule. (D24)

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

### 2.2 What Core still lacks — **closed, see `docs/core.md`**

> **Amended by M0.** The list below is answered in full by `docs/core.md`
> (D38–D41). Three answers were not anticipated here: Core is **n-ary**
> rather than curried, protobuf's **non-determinism** had to be pinned with a
> canonical encoding profile before "byte-identical Core" was a usable gate,
> and the `Array` question dissolved rather than being answered — nothing walks
> values at runtime once `Eq`, `Ord` and `inspect` are monomorphized, so a
> plain BEAM tuple works.

§2.1 says what Core must preserve; it does not say what Core *is*. Before any
code, the following need writing down:

- **A grammar.** Node list, type representation, datatype declarations,
  patterns, primitives, source spans. "GHC Core shaped" is a direction, not a
  definition.
- **A naming discipline.** "Byte-identical Core" is only a usable gate if fresh
  variables and type variables are canonical — de Bruijn indices or ordered
  renumbering — and if the frontend's own iteration order (every `Map` walk in
  the Haskell) is deterministic. Otherwise the golden test is noise.
- **A wire format.** The M2 backend is Geng reading Core produced by Haskell,
  and a later native backend may be Rust. Defining Core's schema in `.proto`
  serves all three, gives version stamping for free (a lesson `gren-beam`
  recorded from Hamler's unstamped `.info` sidecars), and exercises the
  protobuf support SEED.md wants.
- **Which Core the golden test compares.** Pre-pass, presumably — but then the
  shared Core→Core passes in the diagram above live in one program, in one
  language, and their output is a *second* serialized artifact that backends
  consume. Decide where that program lives.
- **Whether `Array` is a Core primitive.** It must be — literal syntax and
  patterns need it — with a per-backend representation and a *published
  complexity contract*. `gren-beam/docs/openQuestions.md` §1.1 calls the BEAM
  representation "the single biggest open question," and this document had
  not carried it forward.
- **`Char`.** Never mentioned. A codepoint (`Int32`-sized) is the natural
  choice; it changes the JS representation, where `Char` is today a one- or
  two-unit string.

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
  on paper (code that relied on >2^31 was already undefined). **In practice it
  is a breaking change to `core` itself** — see "What D2 breaks" below.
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

#### What D2 breaks — **closed; D2 is final, see `docs/int64-migration.md`**

> **Amended by M0.** The migration list exists and both benchmarks were run
> (`bench/`). BEAM masking costs ~1.5× on arithmetic-dominated code and ~1.1×
> where 32-bit semantics are wanted, where it beats the `rem` an Erlang
> programmer would write. On JS `|0` is a **third faster** than float64 — the
> claim below was understated — and the float64 baseline returns wrong answers
> while being slower. D2 stands (D30).

`core/src/Time.gren:68` is `type Posix = Posix Int`, and `posixToMillis :
Posix -> Int`. Milliseconds since the epoch passed 2^31 in January 1970. Under a
32-bit `Int`, `Time` is wrong on every platform on day one. So D2 requires a
**list of which `core` (and `node`) APIs move to `Int64`**, and the register
cannot call D2 closed until that list is written. Candidates:

- `Time` — `Posix` and everything that touches it;
- `Bytes` lengths and offsets, and file sizes / offsets in the node package;
- `Random` seeds and internal state;
- anything protobuf-shaped by construction.

Also needed: the rule for `Array.length` and `String.length`. "They stay `Int`;
arrays over 2^31 elements are unsupported" is an acceptable answer, but it has
to be said.

**Measure the BEAM mask before freezing.** The one real price of D2 is a `band`
after every integer operation on BEAM, and D2 is listed as catastrophic to
change. Ten lines of Erlang and a benchmark settle whether that is a 10% cost
or a 3× cost, and the number should exist before the decision is final.

#### The arithmetic semantic table — **closed, see `docs/arithmetic.md`**

> **Amended by M0.** Every row below is answered (D25–D29). The BEAM rows
> resolved toward uniformity: `Float` is IEEE on every target, with the BEAM
> paying for it via a tagged representation. Two rows were missing here — bitwise
> operations had no home under D2's four integer types, and transcendentals are
> not bit-reproducible across host libms for `Float`, not only `Float32`.

Every operation below behaves differently on at least two backends today, and
nothing in this document specifies which behaviour is Geng's:

| operation | JS today | BEAM | C |
|---|---|---|---|
| `x // 0` | `Math.trunc(x / 0)` = `Infinity`, not an `Int` (`Gren/Kernel/Basics.js:19`) | `badarith` | SIGFPE |
| `1.0 / 0.0` | `Infinity` | **`badarith` — Erlang floats have no `Infinity`** | `inf` |
| `0.0 / 0.0` | `NaN` | **`badarith` — no `NaN` either** | `nan` |
| `compare` on `NaN` | not a total order | unrepresentable | not a total order |
| shift past width | count masked to 5 bits | unbounded | undefined behaviour |
| `Int` overflow | float64 drift | bignum | wraps (D2) |
| `^` with negative `Int` exponent | fractional result | — | — |

The BEAM rows are the serious ones. `docs/classes.md` §1.2 puts `isNaN` and
`isInfinite` in `Fractional` and assumes IEEE semantics; **Erlang cannot
represent either value.** The options are all unpleasant and one has to be
chosen deliberately: box floats on BEAM with a NaN/Infinity sentinel; guard
every float division and produce a tagged value; or specify that NaN and
Infinity are unsupported on BEAM and a producing operation crashes. This is a
language decision, not a backend one.

**Required before Core exists:** a table, per operation, per numeric type, per
backend, covering integer division and remainder by zero, float division by
zero, NaN in `compare` and as a `Dict` key (a real `Ord Float` is not a total
order), `^` on integers, shifts at and past width, the wrap rule for every
sized type, and every conversion in the §4 family of `docs/classes.md`. Each
row is a conformance-corpus entry (§8).

### 3.2 Strings

Gren's `String` is a JS UTF-16 string. The public API is codepoint-oriented,
but it *also* exposes the code-unit layer: `unitLength`, `getUnit`,
`foldlUnits`, `foldrUnits`, `sliceUnits`, documented as *"code units are
represented by a 16-bit value."*

BEAM binaries are UTF-8. Native and WASM want UTF-8. Those five functions are
unimplementable off JS without a representation change or an O(n) transcode.

**DECIDED, as amended: `String` is opaque, and the portable API is codepoint-
and grapheme-oriented. The encoding is per backend.** Drop the `*Units` family
from the portable API; if UTF-16 code units are needed for browser interop, they
belong in a `target = "js"` package. Add explicit `Bytes` conversions and a
grapheme API.

The first draft of this decision read "UTF-8 everywhere," with JS paying via a
wrapper type or transcoding at the FFI boundary. That was reviewed and
withdrawn: a `Uint8Array`-backed `String` on JS transcodes on every DOM call,
JSON decode, string literal, concat and comparison, and reimplements by hand
what the engine does natively — a larger permanent JS regression than the
`BigInt` cost §3.1 rejected for a 64-bit `Int`. What actually has to be
portable is the **API**, not the encoding. So: UTF-8 on BEAM and native, engine
strings on JS, and the API never exposes the difference. The one observable
encoding leak is `String.toBytes`, which is specified as UTF-8 on every target.

Consequences:
- `String.length` and indexing are specified as O(n); the JS backend may do
  better but may not be relied on.
- `docs/classes.md` §2.2's "free byte-order compare" holds only on the UTF-8
  backends. JS needs a codepoint-aware compare, because UTF-16 code-unit order
  differs from codepoint order for astral characters. Corpus entry.

### 3.3 The magic polymorphic primitives

`==`, `compare`, `Debug.toString` (and later JSON and hashing) are magic in
three different ways today:

- **`==`** is `a -> a -> Bool`, implemented as a universal runtime walker
  (`_Utils_eq` in `Gren/Kernel/Utils.js`) that inspects `$` tags and `typeof`.
  It **crashes at run time on functions**. Reproduced on stock gren 0.6.6 /
  core 7.4.2, dev and `--optimize` builds alike: `inc == dec` on two distinct
  top-level functions typechecks and then throws `Trying to use (==) on
  functions`. This is *documented* behaviour, not a bug to file — the doc
  comment on `Basics.eq` says "It will crash if possible" and promises a
  compile-time check "in a future release," text inherited unchanged from Elm.
  Two details worth knowing: `inc == inc` returns `True` because the walker's
  `x === y` fast path runs before the function check, so the crash depends on
  reference identity; and the generated `app` wrapper catches the throw and
  exits 0, so a crashed program reports success to the shell.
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

**Settled, 2026-09-09.** `Dict` takes `Ord k` (D130, `docs/m1b-classes.md`
§G29) and `==` is `Eq`'s method (**D141**, §G39). What that last one turned out
to need was not the signatures: it was implicit structural derivation (D139,
§G37) and a witness for a record type (D140, §G38), because `==` works on
everything and a class method works on whatever has an instance.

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

**Amended 2026-09-08 by D138** (`docs/m1b-classes.md` §G34), and every sentence
above about `appendable` is why. The typechecker magic is already gone — §G18
deleted `SuperType` and D135 made `Appendable` an ordinary declared class, so
what remained was 31 occurrences over seven files. "Explicit costs users almost
nothing" measured at **852 `++` in 532 chains over nine trees**, a third of them
chains of three to nine operands with no two-argument form. And
`String.append` / `Array.append` are the **reversed** functions —
`String.append "butter" "fly" == "flybutter"` — so the replacement this
paragraph names would have silently reversed all 852. What survives the
re-derivation is that `Gren.Kernel.Utils.append` is a runtime `typeof` test,
which a closed method-less class cannot avoid and R2 cannot keep; an *open*
`Appendable` with two real instances removes it and costs no call site.

**Built 2026-09-08** (§G35, §G36). `Gren.Kernel.Utils.append` is deleted,
`Type.Class.Class` is one constructor, and all 852 `++` still say `++`.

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
- **Representation policy per backend — closed, see `docs/representation.md`.**
  *Amended:* the rule proposed in this bullet is adopted for native and `.so`,
  but the JS half is reversed — **every** backend monomorphizes by default
  (D31), because the choice is unobservable under D9 and so is a code-size knob
  rather than a design decision. Original text follows.

  Any polymorphic function
  that survives specialization needs a uniform boxed representation. On native
  that means two layouts for every type, or a rule. Proposed rule: **native is
  always whole-program monomorphized; a `.so` under D7 exports only monomorphic
  entry points; a uniform boxed representation exists only on JS and BEAM.**
  Gren's extensible records (`{ r | x : Int }`) are the same question in
  another guise — row-polymorphic functions specialize only when every call
  site is known — and this document had not mentioned row polymorphism at all.
- **`inspect` output must be specified, not merely "unstable".** §8's
  differential harness compares program output across backends; any corpus
  program that calls `inspect` needs the format identical on all four. So the
  format is pinned per compiler version even though it is unstable across
  versions. Those are compatible, but only the second had been written down.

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

**This section was a proposal, not a decision.** It is now closed by
`docs/portable-core.md` (D34–D37), and the answer went further than the
boundary: **`Cmd`, `Sub`, `Platform.worker` and `effect module` leave the
language**, `main : Task x {}` on every runtime (since narrowed to
`Task Never {}` by D72), and TEA is demoted to a package. `core` keeps `Task` plus exactly four mandatory effects. Original
text follows.

What M0 actually needs is not the scheduler but the *boundary* (O3):

- **A module list.** Which `core` modules are `runtime = "any"`. Is `Task` a
  core type with portable combinators and a runtime-supplied interpreter? Are
  `Process`, `Cmd`, `Sub`, `Platform.worker` and effect managers in `core` or
  in per-runtime packages? An afternoon's work, and it defines "portable
  package."
- **No target-specific syntax.** BEAM capabilities such as `receive`,
  `spawn`, links and monitors are packages behind the §3.5 FFI, never language
  constructs. `gren-beam/docs/hamlerVsPurescript.md` documents Hamler freezing
  itself out of every other target by putting `receive` in the language.
  SEED.md still says "we might need extra syntax to support the BEAM"; this
  document takes the opposite position and the two should agree. **DECIDED
  (D17): no target-specific syntax; Core is uniform across targets.**
- **Native has no I/O story at M3 without this.** D15 sidesteps effects for
  *embedding*, but a native *executable* with no effect layer is a calculator.
  **DECIDED (D18): M3's native runtime interprets `Task` synchronously with
  blocking I/O, single-threaded, and targets Linux only.** Concurrency on
  native is a later runtime, not a precondition for M3. macOS and Windows are
  follow-ups to M3, not part of it: SEED.md names Linux/x86 as the environment
  that must work, and the blocking-I/O runtime is exactly where a POSIX
  assumption would first leak into the `os` layer (§1). The rule for keeping
  the follow-ups cheap is that the `os` API is designed portable from the
  start — no integer file descriptors, no signal numbers, no `errno` values in
  any `runtime = "os"` signature — and only its Linux implementation is
  written at M3.
  *Amended by D495 (2026-09-27, `docs/m3-native.md` §NA7): "synchronously
  with blocking I/O" did not survive `race`, `Process.sleep` and `Time.every`
  joining `core`. The runtime is §E18's scheduler on one thread, with a timer
  heap and cancellation; the Linux-only scope and the portable `os` API
  stand.*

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

**The design — closed, see `docs/ffi.md`** (D42–D45). *Amended:* the splicer
dies at **M1b**, not M2 — `core` is rewritten there anyway for D2, D8 and the
class signatures, and doing the kernel twice is the one duplication worth
refusing. Roughly two thousand of `core`'s 3,942 kernel lines are *deleted* by
decisions already made rather than ported. Original text follows.

"Declaration in Geng,
implementation per target" is a direction. Needed before M2, which is where the
kernel splicer dies:

- the declaration syntax;
- which types may cross the boundary, and the marshalling for records, custom
  types, closures and `Array`;
- the ownership and lifetime rule for anything the other side retains;
- the per-target implementation file convention.

This is the same type↔host mapping that D7 says it shares, so one document
covers both directions; writing them separately is how they diverge.

It is also on the critical path for **M4**, not just M2: `Type/UnionFind.hs`
needs mutable arrays and Gren has none. The self-hosted typechecker either uses
a persistent union-find (slower, and the solver is the compiler's performance
floor) or reaches mutable storage through this FFI. That choice should be made
before M4 is assumed to be mechanical.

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

*Amended 2026-09-18 (`docs/warts.md` X24).* "Most of it survives" was measured
section by section, and it is fewer sections than this paragraph says. The
prototype's §0 chose the Haskell backend over `AST.Optimized`, and D1 did not,
so its §0, §1, §4, §5.1, the reading of `Opt.*` in §5.5 and the kernel
mechanics of §6.2–§6.5 are struck with the representation rows D2, D8 and D164
changed. What is listed above does carry over, and so do §3.3's tuples, §5.2–§5.4
and §7's escript. X24's table is what the M2 survey reads.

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

**Built, at M1a, and the condition held** (`m1a-c-spike.md` §X6, §X12). `Core.Low`
is 1,676 lines and `Generate.LowC` is 918, and the cheap test of the split is
that **`Generate.LowC` does not import `Core.AST`** — every representational
question is answered before the printer sees anything. Two decisions that would
have been easy to make inside an emitter and were not: closure conversion (Core
gives scope and the body, and the capture set is the difference), and
monomorphizing a kernel name by representation, because `core`'s `Basics.add` is
`number -> number -> number` and C needs one function per `Rep`.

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

**Deep non-tail recursion.** Traversals over recursive custom types use the C
stack. JS throws a `RangeError`; C delivers SIGSEGV, which is an unacceptable
failure mode for a language that advertises no exceptions. **DECIDED (D19): a
large main stack, a guard page, and a signal handler that reports a Geng-shaped
"stack exhausted" crash.** A deep-recursion case goes in the corpus. The
signal handler is the Unix mechanism; on Windows the same design is a guard
page via `SetThreadStackGuarantee` and a vectored exception handler. Both live
in the per-OS part of the runtime, so `Low` sees one "stack exhausted" crash
path regardless. Windows lands with the post-M3 port (D18). Related: D21's
`longjmp` works on Windows but interacts with structured exception handling,
and MSVC has no `musttail` — one more reason D14's trampoline default holds.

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

> **Amended by O7 (D47): the revisit trigger is retired.** It existed because
> linear-memory wasm needs a collector Boehm cannot be. §4.4 is now decided as
> **WasmGC only** (D46), and WasmGC needs no collector of ours at all — the host
> VM owns the heap. So Boehm is the native collector, revisitable for
> *performance* but no longer scheduled. The two reversibility conditions below
> still hold and are still worth holding to, because a performance-motivated
> swap remains possible.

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

**Two rules D7 needs that were missing.**

1. **Single entry, global lock.** Boehm scans only the threads it has
   registered, and a Python or Go host will call in from whichever thread it
   likes. **DECIDED (D20): the v1 embedded runtime is single-entry behind a
   global lock, like Lua.** Re-entrancy and multi-threaded hosts are a later
   extension.
2. **No entry point may abort.** `Debug.todo`, stack exhaustion and any other
   crash cannot `abort()` inside a host process. **DECIDED (D21): every
   exported entry point returns a status; the runtime unwinds to the boundary
   via `longjmp` and reports the crash through it.** This reshapes the
   "generated natural signatures" row below — `int32_t mypkg_fib(int32_t n)`
   has nowhere to report a crash, so the natural form is an out-parameter or a
   status-returning wrapper. The exact shape is part of O4.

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

*Re-argued 2026-10-08 (`docs/m3-embed.md` §EM4, D615).* The rejection stands
for other reasons than these. A thread that runs only while its caller waits
is no second scheduler, and it is the easier case for Boehm. But a forked
child's calls wait forever, a host's callback runs off its own thread, and a
call costs 360 ns spinning or 5.8 µs sleeping, where switching the caller's
own thread onto the library's stack costs 25.

### 4.4 WASM — two different targets wearing one name

> **Closed by O7 — see `docs/wasm.md` (D46, D47).** Re-verified September 2026:
> the analysis below holds, and LLVM still has no WasmGC path. **Position 2 is
> taken: WasmGC only.** Position 1 was not the free option this section implies
> — Boehm cannot find roots on wasm, so linear memory costs the D5 revisit, a
> collector shipped in every module, *and* JS-boundary marshalling. Choosing
> WasmGC also retires D5's revisit trigger (D47). Original text follows.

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

### 4.5 JVM — planned after WASM, see `docs/jvm.md`

Not in SEED.md's list; added 2026-09-13 (D173). The JVM is a typed target with
a host collector — the two backend families above at once — and it fits the
decisions already taken closely: `Int` and `Int64` are Java's `int` and `long`,
`String` takes JS's strategy, tail calls take C's, and D73 means `core` needs
host code only for P1's four mandatory effects. Implementation is **M6**, after WASM. What is decided now
is that no decision forecloses it, and `jvm.md` §V5 is the check.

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

- **M0 · Freeze semantics.** §3.1–3.5, which now means writing the open items
  O1–O6 in §10. Catastrophic to change later — but not cheap: it is the `Int`
  and `String` rework across `core`, the class signatures, the arithmetic
  table and the portable-module boundary. Includes fixing the known
  `compiler-common`/`core` bugs you've been hitting via `gren-format`, with
  tests, since that code is the seed of the Geng frontend.
- **M1a · Core IR in the Haskell fork.** Define typed Core, lower `Canonical` →
  Core, serialize it, and **re-target the JS backend onto Core** with `==`,
  `compare` and `number` still magic and `core` signatures unchanged. Ship the
  conformance corpus and the differential harness. Success = existing JS test
  suite passes with the JS backend reading Core. **Includes a Core → C spike**:
  ints, floats, records, custom types, closures, one trampoline. A week of
  work that tells us whether Core carries enough for layout *before* BEAM
  consumes it — otherwise nothing validates the native premise, which is the
  whole argument for a typed Core, until M3.
- **M1b · Classes in the Haskell fork.** Parse `Eq a =>` constraints, elaborate
  witnesses, derive instances structurally, replace the `SuperType` enum with
  closed `Num` / `Integral` / `Fractional`, implement the defaulting rule, and
  specialize (or emit dictionary code) for JS. Rewrite `core` against the new
  signatures, `Int`, and `String`. `core` is not published until M1b lands.
  *Added in review:* M1b also carries **`Source` on the JS runtime** (D71),
  because the browser and node packages rebuild TEA on it the day `Sub`
  leaves; and **`geng generate protobuf` in the Haskell compiler plus a Geng protobuf
  runtime library** (`packaging.md` K5), because M2's BEAM backend is a Geng
  program that reads serialized Core and C10 requires its serializer to be
  byte-identical to Haskell's. Neither was on the milestone list.
- **M2 · Second backend from Core — BEAM.** Written in Geng, consuming
  serialized Core. Proves the IR boundary is real, and builds the self-hosting
  muscle on 4k lines instead of 38k. *Widened 2026-09-23 (D440): M2 stays open
  until Geng is a top-tier choice for BEAM programs — an OTP application with
  a supervision tree, releases and upgrades, logging, configuration, a state
  machine, ETS, testing on the BEAM and a benchmark against Erlang, Elixir and
  Gleam (`beam-production.md`, `open-items.md` "M2 — a top-tier BEAM
  target").* *Closed 2026-09-27: every item built, and the pre-M3 gate's
  questions answered (D479–D487, `pre-m3-tail.md`, `pre-m3-js.md`).*
- **M3 · Native.** Backend + GC + C ABI. *Surveyed 2026-09-27
  (`docs/m3-native.md`), and every question it asked decided by Gilbert
  the same day (D488–D497, §NA17); §NA16 is the order of the work, and its
  first three steps, flexible variables renamed on a clash (D494, §NA18),
  monomorphization by shape (D498, §NA19) and a native build to the passed
  stage on the devbox toolchain (D499, D500, §NA20), are built.*
- **M4 · Self-host the frontend**, incrementally, gated on byte-identical Core
  against the Haskell frontend per phase. *Widened 2026-10-09 (Gilbert): once
  native is done and before WASM and the JVM, explore what refinement types
  and dependent types would mean for Geng, and decide how long the Haskell
  compiler is kept — it is useful as a point of comparison with Gren — and
  when the self-hosted, Geng-based compiler takes over, which may be the
  place for new language features such as these types (`open-items.md`,
  "M4 — refinement and dependent types, and the Haskell compiler's
  lifetime"). D797, 2026-10-20: the Haskell front end stays through
  refinement types, whose checker is written in Geng over Core, and through a
  difficult native application after them; the self-hosted front end is
  ported after both.* *Started 2026-12-18 on the branch `compiler`, as a
  survey (`docs/m4-self-host.md`): bootstrapped from an installed 0.1.0,
  in six phases, the solver measured first.*
- **M5 · WASM**, and the runtime/effect layer per target.
- **M6 · JVM** (D173, `docs/jvm.md`). *Added 2026-09-13.* Deferred, not
  optional: every milestone before it is held to `jvm.md` §V5. *Surveyed
  2026-12-28 on the branch `jvm` (`docs/m6-jvm.md`), with Jenkins plugins and
  Android apps as outputs; whether it goes before M5 is asked there.*
- **M7 · Before the public release: the command-line tool and the standard
  library** (D439). *Added 2026-09-23.* Once every platform is built and
  before Geng is released to the public, a review of `geng` as a person meets
  it and of the libraries that come with it — with a standard library in view
  that is one large, varied collection of packages, as Go's, Python's and
  OTP's are, rather than a small `core` and scattered packages — and the
  fixes such a review is already known to need: an operating-system string,
  an environment variable or an argument, readable as the bytes it is, since a
  program may run in a locale that is not UTF-8, such as EUC-KR
  (`open-items.md`, "M7").

The trade, accepted knowingly: this route keeps a Haskell dependency around
longer than SEED.md wants. What it buys is that the restructuring happens once,
the self-hosting port has a machine-checkable oracle, and we find out whether
the design works at M2 instead of after M1's grind.

**Why M1 is split (D22).** The first draft described M1 as "re-target the JS
backend with no regressions," and D10 as "signatures now, resolution later."
Together those understated M1 badly: writing `core` against constrained
signatures requires the Haskell frontend to accept and elaborate constraints,
which is typechecker surgery in `Type/Type.hs`, `Type/Constrain/`,
`Type/Solve.hs` and much of `Reporting/`, plus the D2/D8 rework across `core`.
M1a is the IR milestone; M1b is the language milestone. The cost of the split
is that `core` stays unpublished through M1a, which is acceptable.

**The spike ran, and Core carries enough** (`m1a-c-spike.md`). D22's reason for
putting a Core → C spike inside M1a was that otherwise nothing validates the
native premise until M3. It is built: seven programs — ints, floats, records,
custom types, closures, a trampoline — through `Core → Low → C`, each checked
against a value a human wrote. The finding is `harness/spike/FINDING.txt`, and
it is **17 things `Low` derived from Core, 2 it had to compute itself, and 1
Core could not say**. The one is `LIntLegacy`: an M1a integer literal carries
neither its width nor its type, so the `2` in `x / 2` over `Float` is an integer
literal in Core. D2's `LInt` at M1b removes it.

The limit, stated rather than buried: the spike validates the premise for
**monomorphic** code only. R1's specialization is M1b's, and R2 gives native no
uniform boxed representation to fall back on.

**Gren package compatibility ends at the fork (D23).** Changed `==` and `Dict`
signatures, dropped `++` and `*Units`, a 32-bit `Int`, and `geng.toml` together
mean no existing Gren package typechecks against Geng. That is the right call
and it is being made on purpose, but SEED.md reads as if the ecosystem carries
over, and nothing had said that it does not. Your own packages
(`gren-argparse`, `gren-unit-node`, `gren-toml`) are ported by hand at M1b.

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
- `geng.toml` replacing `gren.json`, carrying the `target`/`runtime` axes;
- the compiled package artifact: today's `.gri` interface must grow class sets
  (`docs/classes.md` §2.4), instances, FFI declarations and the two platform
  axes, and the artifact must carry serialized Core per module for
  cross-package specialization. "What is a compiled package" deserves its own
  answer.

None of this is decided (O8).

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
7. **Arithmetic edge cases.** Every row of the §3.1 semantic table: integer and
   float division by zero, NaN and Infinity on every backend, shifts at and
   past width, wrap on every sized type, `^` with negative exponents.
8. **`Time` past 2^31 milliseconds**, which is every timestamp since 1970.
9. **Deep non-tail recursion** produces a Geng-shaped crash, not a signal.
10. **String ordering on astral characters** agrees between the UTF-8 backends
    and JS.
11. **`inspect` output is byte-identical across backends** for every corpus
    type.

**The corpus's expected outputs are the specification, and must be written by
hand.** §9 item 2 has the harness run against stock Gren before the fork
diverges, which is right — but D2, D8 and the class signatures *deliberately*
diverge at M1b, so from that point stock Gren is no longer a valid oracle. What
remains is cross-backend agreement, and four backends agreeing on a wrong answer
is a passing test. So from M1b onward the oracle is `docs/arithmetic.md`'s tables
and the corpus's own expected outputs, **authored from the specification and
never captured from a backend run**. Capturing them is how the first backend to
run silently becomes the specification — the same failure D63 exists to prevent,
one level up.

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
| D2 | `Int` = **32-bit signed, wrapping**, plus `Int64` / `UInt32` / `UInt64` / `Float32`. *Amended:* a breaking change to `core` in practice (`Time`); not final until the `Int64` migration list (O5) and the BEAM mask benchmark exist | §3.1 |
| D3 | Native codegen: **C**, with LLVM IR kept open as a later *additive* backend | §4.3a |
| D4 | C backend is **two stages** — Core → `Low` → printer — so D3's option stays cheap | §4.3a |
| D5 | GC: **Boehm now**, revisit before wasm is a release target | §4.3c |
| D6 | **Cheney-on-the-MTA ruled out** for tail calls; it would make D5's revisit a rewrite | §4.3b |
| D7 | Embedding: **AOT, loadable from C / Python / Go**. Runtime source loading rejected. Implies a mandatory handle table and one type↔C mapping shared with the §3.5 FFI | §4.3d |
| D8 | `String` is **opaque with a codepoint/grapheme API; encoding is per backend** (UTF-8 on BEAM and native, engine strings on JS); the `*Units` API leaves `core` for a `target = "js"` package. *Amended* from "UTF-8 everywhere," which was a JS regression larger than the one D2 rejected | §3.2 |
| D9 | **Monomorphization terminates** — verified against stock gren 0.6.6: polymorphic recursion is rejected even when annotated. Goes in the conformance corpus. *In a function; a nested type's derived instance recurses at a larger type, so specialization gives up there (D649) and native passes that witness (D763)* | §3.3 |
| D10 | **Typeclasses are the direction.** Surface and witness encoding designed now so `core` carries constrained signatures; resolution implemented later, closed (compiler-derived) instance set in the interim. Opening it is additive | §3.3 |
| D11 | Typeclass design is constrained to the tractable subset: **single-parameter classes, enforced orphan rule, Paterson-style termination, numeric literals on a closed mechanism with one fixed defaulting rule** — *amended*: "no defaulting" proved unachievable under D2, see `docs/classes.md` §0 | §3.3 |
| D12 | **Constraint-failure provenance is a solver design goal**, not a later reporting pass: the solver retains the originating call site and instance chain | §3.3, §8 |
| D13 | `comparable` → an ordinary **`Ord` class**; the **`appendable` overload is dropped**. Two of four `SuperType` cases disappear; only closed `Num` remains. *Amended* by **D138**: the appendable *magic* is dropped and `++` is kept, as an ordinary open-class method — the "typechecker magic" the drop was argued on is already gone, and the replacement it named was the wrong function, see `docs/m1b-classes.md` §G34. **Built** §G35, §G36 | §3.3 |
| D14 | Tail calls: **trampoline now**, `musttail` only if measured. Self tail calls are already loops, so only mutual/general calls pay | §4.3b |
| D15 | Embedding v1 exposes **synchronous, pure entry points only**. Host-stepped scheduling is the later extension; an embedded runtime with its own thread is rejected | §4.3d |
| D16 | Derived stringification is **`inspect`, available in optimized builds and in packages**, format documented as unstable across versions but **pinned per version** so §8's differential harness can compare it. `Debug.todo` stays dev-only | §3.3, `docs/classes.md` |
| D17 | **No target-specific syntax.** BEAM processes, `receive`, links etc. are packages behind the FFI; Core is uniform across targets. Supersedes SEED.md's "we might need extra syntax for the BEAM" | §3.4 |
| D18 | M3's native runtime interprets **`Task` synchronously with blocking I/O**, single-threaded, **Linux only**; macOS and Windows are post-M3 ports, kept cheap by designing the `os` API portable from the start. *Amended by D495 (2026-09-27, `m3-native.md` §NA7, §NA17): the runtime is §E18's scheduler on one thread, with a timer heap and cancellation, since `race`, `Process.sleep` and `Time.every` joined `core`; blocking only where nothing else could be waiting* | §3.4 |
| D19 | Native stack exhaustion: **large stack, guard page, signal handler** reporting a Geng-shaped crash, never a bare SIGSEGV. On Windows the same design via `SetThreadStackGuarantee` and a vectored exception handler, in the per-OS runtime | §4.3b |
| D20 | Embedded runtime v1 is **single-entry behind a global lock**, like Lua | §4.3d |
| D21 | **No exported entry point may abort**: every entry returns a status, the runtime `longjmp`s to the boundary. Shapes the natural C signatures | §4.3d |
| D22 | **M1 is split**: M1a re-targets JS onto Core with `==`/`compare`/`number` still magic and includes a Core → C spike; M1b adds classes, D2, D8 and rewrites `core` | §5 |
| D23 | **Gren package compatibility ends at the fork.** No compatibility layer; own packages ported by hand at M1b | §5 |
| D24 | The **runtime axis is a hierarchy**: `any` ⊃ `os` ⊃ `linux` / `darwin` / `windows`. Native runtime is portable **`os`**, not "POSIX" — Windows is a SEED.md target and is not POSIX. Compatibility = build runtime at or below the package's declared runtime | §1 |

**Amended:** D2, D8, D16, D18, D19 (see their rows). D11 was amended earlier
(`docs/classes.md` §0).

**Decided at M0 — the O1–O6 documents**

O1–O6 are closed. Each is a document in `docs/`; the rows below index their
decisions. `docs/open-items.md` records what closing them changed.

| # | Decision | Where |
|---|---|---|
| D25 | `Float` is **uniform IEEE 754 on every target**. The BEAM, which cannot hold a non-finite float, represents it as `float() \| 'nan' \| 'infinity' \| 'neg_infinity'` with guarded primitives. ~2× on BEAM float arithmetic, accepted | `arithmetic.md` A1 |
| D26 | **`Float` is lawful and IEEE equality is given up**: `nan == nan`, `-0.0 == 0.0`, all NaNs one equivalence class sorting last. `Eq`/`Ord` agree with no exception, so `Dict Float v` is correct | `arithmetic.md` A2 |
| D27 | **Arithmetic is total; arithmetic wraps and conversions saturate.** `n // 0 == 0`, `remainderBy 0 n == n`; shift counts clamp to `[0, width]`; `abs minInt == minInt`; lossy conversions saturate. A `checked*` family returns `Maybe` throughout | `arithmetic.md` A3, A4, A6, A7, A10 |
| D28 | A closed **`Bits`** class joins `Num`/`Integral`/`Fractional`; `divFloor` joins `Integral` so each remainder has a matching division | `arithmetic.md` A5, A11 |
| D29 | **Transcendentals and float formatting are implemented once in Geng** — an fdlibm port and a Ryu port — and are bit-identical on every backend. Neither is bit-reproducible across host libms, which would have holed §8's harness | `arithmetic.md` A9, `representation.md` R5 |
| D30 | **D2 is final.** Measured: BEAM masking costs ~1.5× on arithmetic-dominated code and ~1.1× where 32-bit semantics are wanted; on JS `\|0` is a *third faster* than float64, which is also producing wrong answers. Width rule: an index into memory is `Int`, a size outside the process is `Int64`. `Posix` widens to `Int64` millis and gains `Duration`; `Random` becomes `UInt32` | `int64-migration.md` |
| D31 | **Every backend monomorphizes whole-program by default.** *Amends §3.3's* "selective specialization on JS": the choice is unobservable under D9, so it is a code-size knob revisitable per version. Witness passing stays in Core as the semantics, on no default path | `representation.md` R1 |
| D32 | **Records are Erlang maps on the BEAM**; constructors are tagged tuples. Structural records *are* maps, and maps are what OTP speaks | `representation.md` R2 |
| D33 | The **`inspect` format is written out and pinned**: single-line, alphabetical record fields, suffixes on non-default numeric types, shortest-round-trip floats. Extends D16 from "pinned" to specified | `representation.md` R5 |
| D34 | **`core` is pure computation, `Task`, and four mandatory effects** — wall clock, monotonic clock, OS entropy, stdout/stderr. `Crypto`, `String.Regex`, `Stream` and `Process` leave; `String.Regex` was baking JS regex dialect into the language spec | `portable-core.md` P1, P2 |
| D35 | **`main : Task x {}` on every runtime** — *amended to `Task Never {}` by D72*. `Cmd`, `Sub`, `Platform.worker` and **`effect module` leave the language**; TEA is demoted to a package. Eleven effect managers are rewritten and ports are rebuilt on the replacement, which is D71's `Source` | `portable-core.md` P3 |
| D36 | **Capabilities are opaque tokens on every runtime**, generalizing Gren's node `Permission` pattern. A signature states what a function can reach — the property D7's embedding and any sandbox want | `portable-core.md` P4 |
| D37 | **`Path` is abstract** with platform-defined `Eq`/`Ord`. Structural equality on a path is wrong on two of three target platforms | `portable-core.md` P6 |
| D38 | **Core is n-ary** in lambdas and applications, not curried; backends emit the dual-entry scheme (direct `name/N` plus a synthesized curried entry) | `core.md` C3 |
| D39 | **`Array` is flat and dense** — O(1) `get`, O(n) `set` — and `Array.Builder` becomes a **full transient** with `set`/`get`, closing the O(n²) index-wise construction gap. `Char` is an `Int32` codepoint. BEAM `Array` is a plain tuple; `gren-beam`'s "single biggest open question" dissolves | `core.md` C7, C8 |
| D40 | Core's wire format is a **versioned `.proto` with a pinned canonical encoding profile** and a serializer conformance test, because protobuf is not deterministic by specification and byte-identical Core is D1's gate | `core.md` C10 |
| D41 | **Core→Core passes are Haskell through M1b, then a standalone Geng program at M2**; the golden test compares **pre-pass** Core. Cost accepted: specialization is written twice | `core.md` C11 |
| D42 | An **`extern` is a per-language attribute** on an ordinary declaration, and the set of declared languages determines the module's `target` constraint through a compiler-held table (*amended by D77*: `js` serves `js` and `wasm`) — no separate field to drift | `ffi.md` F1 |
| D43 | **FFI marshalling is the identity on JS and the BEAM** (the representation is shared, per D32) and **handles on C**. Inbound normalization is compiler-generated from the declared type, never hand-written | `ffi.md` F2, F3 |
| D44 | The **embedding ABI**: status-returning entries with out-parameters (D21), a handle table with generation counters (D7), borrowed string pointers, and D20's global lock written into the contract. Go is the host to prove against, early | `ffi.md` F5 |
| D45 | **The kernel splicer dies at M1b**, not M2 — `core` is rewritten there anyway and doing it twice is the one duplication worth refusing. The `gren`-organization restriction on kernel code goes with it: an `@extern` is type-checked, gated and normalized, so any package may declare one | `ffi.md` F7 |

**Amended by M0:** D2 (now final, D30), D11 (`Bits` added, D28), D16 (format
specified, D33), and §3.3's specialization policy (D31), §3.4's `Cmd`/`Sub`
proposal (D35), §3.5's "the splicer dies at M2" (D45).

**Decided after M0 — the O7–O9 documents**

O7–O9 were deferred on purpose and are now answered.

| # | Decision | Where |
|---|---|---|
| D46 | **WASM is WasmGC only.** Re-verified September 2026: LLVM still has no WasmGC path and no clear route to one; every toolchain that reaches it (Dart, Kotlin, J2Wasm, `wasm_of_ocaml`, Hoot) emits wasm directly and finishes with Binaryen. Linear memory is *not* free — Boehm cannot find roots on wasm — so it would cost the D5 revisit, a shipped collector per module, and JS-boundary marshalling | `wasm.md` W1, W2 |
| D47 | **D5's revisit trigger is retired.** It existed because linear-memory wasm needs a collector Boehm cannot be; WasmGC needs no collector of ours. Boehm is now the native collector, revisitable for *performance* but no longer scheduled. §4.3c's two reversibility conditions still hold | `wasm.md` W3 |
| D48 | **A module's `exposing` list may name imported values and types.** Re-exporting a type carries its constructors if they were exposed to the re-exporter. The `type alias` workaround does not work — aliases do not carry constructors, which is the elm-protobuf limitation SEED.md cites | `packaging.md` K1 |
| D49 | **A repository may publish multiple packages**, each a directory with its own `geng.toml`, versioned independently. Nothing forces it; decided now because the identifier format is in every dependency spec forever | `packaging.md` K2 |
| D50 | **`geng.toml` declares `runtime` and derives `target`.** The target axis is derived from the `@extern` languages (D42, D77), so it cannot drift; an optional declaration that disagrees is a compile error. TOML per SEED.md | `packaging.md` K3 |
| D51 | The **package artifact** carries the interface, **class sets per type**, instance declarations, `@extern` declarations, both axes, and **serialized Core per module** — the last not optional, since R4 specializes at final link. `geng diff`/`bump` must compare class sets | `packaging.md` K4 |
| D52 | **Protobuf: one Geng module per `.proto` file**, with a specified mangling, generated by a shipped **`geng generate protobuf`** subcommand. One module per *message* is forced out by mutual recursion, since Gren forbids circular imports and protoc already forbids circular file imports | `packaging.md` K5 |
| D53 | **`@derive(Eq, Ord, Inspect)` for structural derivation on abstract types; `instance C T where` for hand-written ones** — Rust's split. Attributes-only was rejected: it works today only because all three open classes have one method each | `classes.md` §8.1, §8.2 |
| D54 | **M1b implements real instance declarations**, restricted to first-party packages, plus enough resolution for recursive instances (`Eq a => Eq (Array a)`) and D11's Paterson termination check. *Amends* `classes.md` §2.5's hardcoded privileged list, which cannot express the recursive case. D10 opening is then just lifting the restriction | `classes.md` §8.3 |

**Amended after M0:** D5 (no longer provisional, D47), `classes.md` §1.2 (`Bits`
and `divFloor` added), §2.5 (syntax settled; privileged list replaced by D54),
§6 (all four sub-decisions closed).

**Decided while sketching native concurrency** — `docs/concurrency-native.md`
is otherwise a not-scheduled design note, but §N9 had to be settled now, because
once `spawn` is in the tutorials it is unremovable while adding it later is
additive.

| # | Decision | Where |
|---|---|---|
| D55 | **All concurrency is structured; there is no unstructured `spawn` in the portable API.** The argument is Geng-specific: `spawn : Task x a -> Task y Id` discards both the result *and* the error, in the language that deleted exceptions so errors would be values you cannot ignore — and P3 made `Task` the effect vehicle on every runtime. `Task.concurrent` is already a fixed-child-set nursery, so this generalizes what exists | `concurrency-native.md` §N9.1 |
| D56 | The scope primitive is a **nursery indexed by the error type** — `scope : (Nursery x -> Task x a) -> Task x a` — with `concurrent` and `race` as sugar. First failure cancels siblings and fails the scope, as `_Scheduler_concurrent` already does. A nursery can escape its scope and rank-2 types would have stopped it (the second time D9's absence of higher-rank types has bitten, after `core.md` C7), so spawning into a closed scope is a typed `ScopeClosed` failure rather than a crash | `concurrency-native.md` §N9.2, §N9.5 |
| D57 | **`Task.bracket` and `Task.finally` join `core` at M1b** — scheduled work, not future work. Gren's `Task` has no resource-safety combinator at all, so P7's `os` file API would open files at M3 with no way to close them on the failure path, in a runtime with no concurrency. Release runs on success, failure and cancellation; the third is unreachable at M3 and constrains every later scheduler. *Amends* `portable-core.md` P2 | `concurrency-native.md` §N9.4 |

**Surface-language decisions that cannot be unmade** —
`docs/syntax.md`, written by asking which remaining choices have D55's shape.

| # | Decision | Where |
|---|---|---|
| D58 | **No user-defined operators, anywhere — including in `core`.** The operator table is fixed by the compiler and each operator desugars to a named function; `infix` leaves the language. Gren already gates `infix` on `isKernel`; this removes the gate *and* the capability rather than opening it, because D10 is about to create pressure for `<$>` and `>>=` that `classes.md` §5 refuses | `syntax.md` S1 |
| D59 | **`isKernel` disappears entirely.** Its two parse-level uses are `infix` (D58) and `effect module` (D35); its three package-level uses are splicer machinery deleted by D45. No capability remains that a `gren`-org package has and others do not — *amended in review:* true once D10 opens; until then D54/D70's first-party gate on `class`/`instance` is a check for `core` or the `github.com/geng-language/` identifier prefix, and `@prim` (D73) is `core`-only permanently. Operator-precedence resolution also stops being a canonicalization pass, since a fixed table is known at parse time | `syntax.md` S1.1, S1.2 |
| D60 | **`@extern` implies a `Task` return; `@externPure` is a distinct, greppable opt-in**, with its count and names published in the package interface. *Amends F1 and F7*, which left purity unchecked while removing the restriction that existed for it — and under R1 a lying pure extern is a miscompile, not merely an impurity | `syntax.md` S2 |
| D61 | **Keywords are added as needed, at major versions, with a migration tool** — no reserved list (`await` is already a `Task` function, which is how badly that bet goes) and no attributes-only policy (do-notation cannot be an attribute). The migration tool becomes an obligation that must exist *before* the first such version | `syntax.md` S3 |
| D62 | **`geng fmt` is canonical, zero-option and ships at M1a**, seeded from the existing `gren-format`. Its one spec-level rule: where a construct may be flat or expanded, **the author's choice is preserved** and everything else is normalized. Not compiler-enforced — a formatter bug must not be a compiler bug | `syntax.md` S4 |
| D64 | **`import X exposing (..)` is forbidden**; `exposing (Type(..))` and the implicit default-import preamble are unaffected. The argument is that `(..)` makes the names in scope depend on a dependency's version: with two imports exposing the same name, a *non-breaking* upstream release becomes a downstream `AMBIGUOUS NAME`. *Corrected in review:* the first draft said the collision was with a local definition under D63's shadowing ban; stock Gren lets a local silently win (`Environment.hs` `addLocalBoth`), and S5 now pins that rule. `core`'s uses are dominated by a `Basics` import redundant with the preamble, so the migration there is ~zero | `syntax.md` S6 |
| D65 | **`module X exposing (..)` is forbidden too**, in applications as well as packages; `exposing (Type(..))` stays. Different argument from D64: under R1 it defeats unused-code *reporting*, because with no private helpers nothing is ever provably unused — DCE still deletes the code, but the compiler can never tell you about it. Requires `geng test` to define a single-exported-value convention so a forgotten export cannot silently disable a test | `syntax.md` S7 |
| D66 | **`Debug` is dev-only and `Debug.log` is an optimization barrier.** It is an impure function typed as pure — exactly what D60 forbids — and under R1 the passes would elide, hoist or deduplicate it. Kept as the one sanctioned exception, affordable only because `Debug` is rejected in packages and in optimized builds. `Debug.toString` is gone; D16 replaced it with `inspect` | `syntax.md` S8 |
| D67 | **Geng is BSD-3-Clause**, carrying the upstream notices — Evan Czaplicki's and The Gren CONTRIBUTORS'. A fork-point decision with D55's asymmetry: relicensing once outside contributors exist is effectively impossible | `LICENSE` |
| D68 | **The corpus's expected outputs are the specification and are authored, never captured.** Stock Gren stops being a valid oracle at M1b, where D2, D8 and the class signatures deliberately diverge; from there, cross-backend agreement alone would let four backends agree on a wrong answer | §8 |
| D69 | **No REPL.** Not planned, not wanted. `classes.md` §0 cited REPL expressions as a justification for the defaulting rule; that justification is withdrawn, and the rule is *better* supported without it — ambiguity turns out to be common, not rare | `classes.md` §0 |
| D70 | **Class declarations and instance declarations are gated together** — first-party only at M1b, open to everyone when D10 opens. Forced: a user class with no instances is inert, since structural derivation is defined only for `Eq`/`Ord`/`Inspect`. Opening classes is less risky than it looks because `Functor`/`Monad` are blocked by the **kind system** — Gren has no higher-kinded type variables — not by the gate. Cost accepted: an unbounded constraint vocabulary, which is the main input to D12's error quality | `classes.md` §8.3 |
| D63 | **Small specifications pinned**: strict left-to-right evaluation of arguments, record fields and array literals; an out-of-range integer literal is a compile error rather than a wrap; shadowing stays forbidden; source escapes match R5's `inspect` set; top-level recursive value bindings are rejected. *Extended in review:* the range check folds a directly enclosing `Negate`, so `-2147483648 : Int` compiles; suffixed literals `42i64`/`42u32`/`42u64`/`1.5f32` exist and are monomorphic; whether an unused binding is evaluated is unspecified; a local silently shadows an unqualified import, as in Gren | `syntax.md` S5 |

**Decided in review, 2026-09-05** — a pass over the register looking for
decisions whose stated reasoning was wrong and for gaps that would block M1a
or M1b. Four blocking ones were decided; the rest were folded into the
documents as amendments (D59, D63, D64, `classes.md` §0) or reopened in
`docs/open-items.md` (O10–O12).

| # | Decision | Where |
|---|---|---|
| D71 | **Subscriptions are pull-based: `Source msg` in `core`** — `new`, `next : Source msg -> Task x (Maybe msg)`, `close`. An extern that delivers events takes a `Source` argument and its host side *emits* into it; F3 normalizes each event. F4's first sketch, a callback `event -> {}`, was type-broken (a pure unit-returning function can do nothing) and a callback returning a `Task` would be D55's unstructured spawn with the error erased. Fan-in is free, which is all `Sub` ever was. Not a fifth effect: a scheduler primitive beside `Task.andThen`. **Lands at M1b on JS**, on `Scheduler.js`'s existing mailbox, not with the unscheduled native scheduler | `ffi.md` F4, `portable-core.md` P1–P3 |
| D72 | **`main : Task Never {}`** on every executing runtime. `Task x {}` left a failed `main` with an unprintable `x` and an unspecified exit status; D55's own argument — errors are values you cannot ignore — closes it. Exit `0` on completion, non-zero on a crash; a chosen status is the runtime package's `exit` | `portable-core.md` P8 |
| D73 | **The primitive set is written down** (~150 `PrimOp`s): a primitive exists for an operation on a type whose representation the backend owns — the six numerics, `Char`, `String`, `Bytes`, `Array` and its transient — plus the `task_*`/`source_*` nodes. Raw semantics only; A2/A3/A4/A6/A10/A11 are Geng source over them, and a backend may replace Geng-source `core` functions with intrinsics when the corpus cannot tell. `core` names them with `@prim`, `core`-only. *Amends F7:* `String`/`Array`/`Bytes` are intrinsics, not FFI, so `core` has **zero** `@externPure`. *Amended by D338 (2026-09-18): an `@externPure` in `core` must carry a Geng body every backend compiles; `core` has three since D340* | `core.md` C13 |
| D74 | **`Int64`/`UInt64` are `BigInt` on JS**, wrapped with `asIntN`/`asUintN`; `UInt32` is a `number` via `>>> 0`. Measured (`bench/js_int64.js`): timestamp-shaped code pays ~2.2× against a float64 that is wrong past 2^53, and a lo/hi pair is no better there while being a Geng-private representation every FFI call would marshal. Cost accepted: 20–30× on arithmetic-dominated `Int64` loops, which is the code D2 gave `Int`/`UInt32` for. Unobservable from Geng under D9, so revisitable per version; the FFI boundary is what is pinned | `representation.md` R2.1, `ffi.md` F2/F3 |
| D75 | **Unicode-dependent operations are implemented once in Geng over tables from a pinned Unicode version**, and the intrinsics rule is switched off for them. The surface is smaller than feared: Gren's `Char` predicates are already ASCII and stay so; what depends on tables is `String.toUpper`/`toLower` (full, non-locale case mapping), `trim*`/`words` (`White_Space`), the grapheme API (UAX #29), and R5's "non-printable" (now defined as the `C*`/`Z*` classes). ~25 KB of tables, DCE'd per function. The Unicode version bumps at minor releases with the corpus diff published. Normalization and anything locale-aware go to a `geng/unicode` package. Float *parsing* is decided alongside: correctly rounded, Geng reference (Eisel–Lemire), hosts allowed as intrinsics because IEEE pins them | `unicode.md` |
| D76 | **Package identifier is a URL path**, `host/path/to/package` — *amended by D78 from `owner/repo`, which baked GitHub into every dependency spec*. The `name` is checked against the directory, versions are tagged `<path>/v<semver>`, and the module namespace is flat and separate from the path. **`core` is the one toolchain-distributed package**, identified by a first element with no dot, Go's stdlib rule; every other package, first-party included, is hosted. **Applications** use an `[application]` table that *chooses* `target` and `runtime` where a package declares them, carry a `geng` compiler constraint, and resolve constraints into a generated, committed **`geng.lock`** | `packaging.md` K7, K8 |
| D78 | **No package registry.** A package is fetched from the git server its identifier names, over `https://` then `ssh://`, from any host — GitHub, GitLab, a company's own server — with the repository root found by a `[sources]` entry, a `.git` path marker, a well-known-host table, or `ls-remote` probing recorded in the lock file. Versions are git tags; **`geng.lock` pins the commit hash**, so a moved tag is refused, which is what stands in for a checksum database. `[sources]` in the application manifest or the user config maps identifier prefixes to transports, mirrors, local paths or pinned commits. Gren's GitHub-plus-index requirement is refused as D55-shaped: a language that starts with a registry never loses it. Cost accepted: no uniqueness-by-construction and no publishing gate | `packaging.md` K9 |
| D77 | **No `wasm` extern language.** An `@extern` names an implementation *language* (`js`, `erlang`, `c`), and a compiler-held table maps languages to targets: `js` serves both `js` and `wasm`, because a WasmGC module's JS import object *is* the `Ext/<Name>.js` module a package already ships. *Amends F1*, which named targets. A JS-less WasmGC host would need its own language, additively | `ffi.md` F1, `wasm.md` W6 |

**Decided while executing M1a, 2026-09-05 and 2026-09-06** — questions the work
itself raised, each with a brief and numbers behind it before it was taken:
`docs/m1a-determinism.md` §T2, `docs/m1a-js-on-core.md` §J6, §J7, §J9 and §J11,
`docs/m1a-fmt.md` §F5 and §F9, and `docs/m1a-wire.md` §B4, §B6, §B9, §B11 and
§B19 and §B20.
D82 is the one the previous three made cheap: it needed no decision of its own
once D80 had been taken. D83 went the other way — §J3 item 5 had already
sketched an answer, and building it showed the sketch was wrong. D89 is the only
one taken *against* its own brief's proposal: §B6 argued for interning from
arithmetic rather than from a measurement, and the measurement comes first
instead.

| # | Decision | Where |
|---|---|---|
| D79 | **A list of Core bindings is in least-name-first topological order** — components in dependency order, the least-named ready group first, a group's members by name — and the same sentence orders a module's definitions, a `let` run and a linked program. The order was `Data.Graph.stronglyConnComp`'s: deterministic, unwritten, and reproducible only by reimplementing `containers`' DFS, which is exactly the dependency C10's byte-identical-Core gate exists to remove. A destructuring `let` is an item like any other, ordered by the least name it binds; export lists are sorted by name for the same reason | `core.md` C14 |
| D80 | **Join points are Core nodes** — `EJoin`/`EJump`, with a jump only in tail position inside the join that binds it. A decision tree reaches some bodies from more than one place, and the alternatives were duplicating the body (measured at 4 join points in the compiler's own front end, so the bill is small and the exponential cliff is still there), binding a closure and hoping every backend un-says it, or giving up C4's "the pass's output is still Core". Every backend has the construct already: a labelled block, a local tail call, a `goto`. The constructors land with the pass that produces them, which is also when the JS backend can receive one — `Opt.Case` ties its own join points to a case | `core.md` C15 |
| D82 | **A loop is a join point, so self tail calls need no node of their own.** C9 said tail-call rewriting would be "a pass, not a node" and never said what a loop is in Core; §J3 item 4 reopened it as a choice between a new node, an annotation on `Bind`, and recognition inside each backend. D80's join point answers it: a function whose body is a join over its own parameters, entered once with them, *is* a `while (true)` with a `continue` at every tail call, and `Opt.DefineTailFunc`/`Opt.TailCall` are that construct written in the JS backend's own IR. `Core.Pass.TailCall` is the rewrite; before it, a 200,000-deep self recursion through the Core path was a stack overflow | `core.md` C9, C15, `m1a-js-on-core.md` §J9 |
| D83 | **An effect manager is a Core declaration, not an expression**, and `command`/`subscription` are ordinary bindings — `Platform.leaf "<module>"`, which is what the value is. Registering a manager is an assignment into a runtime's own dictionary, performed once at load, storing a record with that runtime's field names; Core names the kind and the five functions and each backend assembles what it wants. Reaching an entry binding is what makes a manager live, as an *edge* to the five functions rather than a root set, because a runtime reads them at load time and they have to be emitted first. Rejected: §J3 item 5's own suggestion, `$fx$` as a binding holding a record of the five — nothing refers to it, so DCE drops it, and the record it would hold is not the one the runtime stores. Ports were left unlowered here and are D84's | `core.md` C17, `m1a-js-on-core.md` §J11 |
| D84 | **A port is a Core declaration whose converters are ordinary Core.** `Optimize/Port.hs` derives a JSON encoder or decoder from the payload type out of `Json.Encode`, `Json.Decode` and `Maybe` — nothing about it is JavaScript, so Core carries it (`Core.Lower.Port`). The call around it is not a value, and for a sharper reason than D83's: the runtime's port constructors are raw *uncurried* JavaScript functions with no `F3` wrapper, so no Core application compiles to the call, and an input-less task port passes a JavaScript `null` where the encoder goes and another where the input goes. `_modulePorts` names the pieces and each backend assembles. Unlike a manager a port needs no rule to stay alive, because a program refers to it by name and the declaration defines that name. A `Maybe` payload decodes with `Json.Decode.nullable`, which `core` defines as the expression `Optimize/Port.hs` inlines, because a per-module lowering cannot know `Maybe`'s constructor tags. Rejected: three new C13 primitives, for a subsystem with a deletion date; and naming the converters as generated top-level bindings, which buys nothing a manager's named user functions buy | `core.md` C18, `m1a-js-on-core.md` §J12 |
| D85 | **A module's `main` is a Core declaration.** `main` stays an ordinary binding; what a runtime does with it is chosen by the binding's *type* — printed for a `String`, handed to the virtual DOM for an `Html msg`, applied to a decoder derived from the flags for a `Program` — and the emitted code no longer has the type. So `_moduleMain` records the choice, and for a `Program` the flags decoder as ordinary Core: the same function a port's payload gets, since `Optimize.Port.toFlagsDecoder` is *defined* as `toDecoder`. Which runtime function each kind is handed to stays out of Core, as D81 and D84 require. Rejected: leaving the decoder to the backend, which is what forced `Generate.FromCore.keepDeps` to union the old pipeline's dependency set into the Core one for `main` — a superset, so the corpus could not tell a complete Core walk from an incomplete one. Unlike D83 and D84 this one outlives M1b | `core.md` C19, `m1a-js-on-core.md` §J14 |
| D86 | **Geng parses its own syntax twice, and their agreement is a gate.** `compiler/src/Parse` (Haskell) is what `geng make` compiles with; `compiler-common/src/Compiler/Parse` (Gren) is what the front-end and `geng fmt` read with. Within 3% of each other in size — 3,546 lines against 3,429 — so this is two parsers and not a parser and a helper. Every syntax change lands in both or the formatter and the compiler disagree about what Geng is. Unlike D-none/C11's specialization this duplication is **not** time-boxed: it ends at M2's self-hosting or not at all. Accepted because the alternatives are worse — the formatter needs comments and layout, which `Src` discards, and replacing the Haskell parser is M2 arriving early for one reason — and affordable because `harness/fmt.py` makes the disagreement fail a run rather than reach a user. It found one on its first run (`gren-lang/core#138`, astral identifiers) | `m1a-fmt.md` §F5, §F6 |
| D87 | **`geng fmt` does not remove unused imports.** D62's "zero options" left `gren-format`'s `--remove-unused-imports` to become always-on or never-on. Never-on: always-on would make the formatter decide which imports a program *uses*, answered by the front-end's Gren resolver rather than the Haskell one `geng make` compiles with — a second name resolver on top of D86's second parser. D86 is affordable because a disagreement fails a run; this one would disagree **silently**, deleting an import the compiler needed or keeping one it did not, and §F6's gate could not see it either way: an unused import is invisible in Core (measured — `import Dict` added to `accept/int-wrapping` leaves its golden byte-identical and `deps.sha256` unchanged). Go drew the line as two commands, `gofmt` and `goimports`; `geng fmt` is `gofmt`, and `RemoveUnusedImports` stays in the standalone tool that has a test suite and a flag for it | `m1a-fmt.md` §F9, `syntax.md` S4 |
| D88 | **C10's `.proto` is the schema of record and both codecs are hand-written against it** — the Haskell one now, the Geng one `geng generate protobuf` generates at M1b (K5). Not a packaging preference: C10's rule 6, "unknown fields are a hard error on read, not preserved", is the *opposite* of conforming proto3, where preserving them is required behaviour, and a library cannot be configured to violate its own specification. Rules 1 and 2 are the same from the other side — ascending tags and minimal varints are what every writer happens to do and what no reader checks, and the profile is worth having because a violation is caught. So the reader is ours whatever else happens. The bytes stay protobuf and any protobuf tool can read them. Rejected: `proto3-wire` (the varint primitives and none of the rules, as a dependency with a version bound); `proto-lens`/`proto3-suite` (`protoc` in a toolchain that is `ghc`, `cabal-install`, `nodejs`, `ormolu`, and a codegen stage in a cabal file that has none) | `core.md` C10, `m1a-wire.md` §B4 |
| D89 | **The flat Core encoding is built and measured before any interning.** §B6 proposed a sorted string table and a sorted type table on arithmetic — ~15,000 expression nodes each carrying a type, against a type-elided text dump of 530 KB for one 48-module program — and arithmetic is not a measurement. The 1:1 encoding is written first, §B12's size check runs, and the tables land if the number says so; nothing is wasted, because that check already required the encoder to run with interning off. Cost: the schema is written twice, and C10's format is not final until the measurement. **§B6's sort rule stands for when it is**: both tables keyed on their own encoded bytes, type entries whole rather than hash-consed, so that the one new order a wire format introduces is not a traversal order (C6) | `m1a-wire.md` §B6, §B15 |
| D90 | **The serializer is load-bearing at M1a.** `GENG_WIRE=1` makes `Generate` encode every module and decode it back before linking, and a fourth harness target `geng-hs-wire` is in the default set — `run.py` goes from 60 case-runs to 80. A codec nothing calls is a codec whose bugs are found at M2, and a whole-program run fails on a program computing a different answer where a round-trip assertion cannot. Rejected: an opt-in target (cheaper, and a gate nobody runs by default rots); no target at all | `m1a-wire.md` §B11, §B15 |
| D91 | **`LIntLegacy` is `sint64` on the wire, and a literal outside its range is a hard error naming the literal.** `Core.AST` carries an unbounded `Integer` and protobuf has no bignum. The constructor is transitional — D2's `LInt` deletes it at M1b — and `sint64` covers every millisecond timestamp since 1970 with three orders of magnitude spare, on an `Int` that is a JS double exact only to 2^53; a literal past it is already broken under the backend it compiles to. Its tag becomes `reserved` at M1b and D2's width-carrying `LInt` takes a fresh one rather than inheriting it. Cost, accepted: a user-facing error message. Rejected: two's-complement bytes carrying a bignum, which is schema surface for a constructor M1b deletes and which the second frontend would have to implement | `core.md` C10, `m1a-wire.md` §B9 |
| D92 | **Core's strings are interned; the type table waits on a second measurement.** A `Module` carries every string it mentions once, in ascending UTF-8 byte order, and the thirty fields that held a `string` in schema version 1 hold a 1-based index into it — zero being the empty string, which is what keeps rule 5 saying what it said. This is D89's measurement acted on rather than `core.md` C10's §B6 proposal taken whole: names were 69% of the flat encoding and type structure 19%, so the string table alone was most of the win. **It cut a 63-module program from 3,088,805 bytes to 1,484,152 — 52% — and the table costs 3% of what remains.** §B6's sort rule is unchanged and is the whole of what makes the table reproducible: a property of the content, never of a traversal (C6). The second measurement then says something neither §B3 nor §B6 anticipated — **the dominant cost is now a name's *shape*, not its letters**: `ModuleName` and `QualName` are 47.3% of the file as pure framing, ahead of type structure at 28.5% and spans at 14%. So the next table is qualified names, not types. Cost, accepted: schema version 2, tags reused across the bump (safe because the version stamp is checked first and is a hard error — unlike D91's case, where the successor keeps the same wire type), and C10's rule 3 stops being vacuous | `m1a-wire.md` §B19, `core.md` C10 |
| D93 | **Core's qualified names are interned too.** A `Module` carries every `QualName` it mentions once, ordered by (author, project, module, name) with each part compared as UTF-8 bytes, and the twenty fields that held a `QualName` in schema version 2 hold a 1-based index into it. D92's measurement ranked this first and `core.md` C10's §B6 had ranked it nowhere — §B6 proposed a string table and a type table, and the win between them was a table §B6 could not have thought of, because the cost it removes did not exist until the string table did. **It took a 63-module program from 1,484,152 bytes to 922,056 — 70% below the flat encoding — with both tables together costing 4.9%.** Two things it settled that D92 had left implicit: **the sort rule is stated over the *content*, not over the encoded bytes** (a string's encoding is its content, a qualified name's is four varints whose widths would decide the order), and **the derived `Ord QualName` is not that order** — it compares the module before the package, which is C6's hazard exactly, so the comparator is written out in both codecs. The tables are ordered by their dependency: the name table's entries index into the string table, so it is tag 2 and the string table is tag 1. Cost: schema version 3. The third measurement then puts §B6's original proposal genuinely first — type structure at 56.3%, ahead of spans at 22.5%, with `Type`'s `oneof` wrapper costing as much as the `TCon` inside it | `m1a-wire.md` §B20, `core.md` C10 |
| D81 | **Kernel JavaScript stays in the build system**, not in Core and not in a blob beside it. 298 of the 308 names a link over `core`, `node` and `url` cannot resolve are kernel functions, and a Core-based emitter reads them from the graph `Gren.Kernel` already fills — so Core stays clean, `core` stays untouched, and C13's `@prim` table stays M1b's work rather than being brought forward into M1a. It removes the question from M1a's critical path rather than answering it early: what it decides is *when* `core` stops having a kernel, which is F7's business | `core.md` C16, `m1a-js-on-core.md` §J7 |

**Decided 2026-09-13 — a sixth target.** Asked ahead of the pre-M2 review,
whether the JVM is reachable from the design as it stands; it is, and the
answer is recorded as a constraint rather than as scheduled work.

| # | Decision | Where |
|---|---|---|
| D173 | **The JVM is a planned target, after WASM (M6); implementation is deferred and no decision may foreclose it.** Measured against OpenJDK 21: D2's `Int` and D74's `Int64` are Java's `int` and `long` with no mask, D8 takes JS's UTF-16 strategy, D14 takes C's trampoline (no tail calls on the JVM), D19's crash is a caught `StackOverflowError`, and D73's zero-`@externPure` `core` needs host code only for P1's four mandatory effects. What it adds — a `java` extern language, a `jvm` runtime value — is additive under D77 and D24. `jvm.md` §V5 is the standing check every later backend-shaped decision is held against. Cost accepted: a fifth backend in the differential harness, for a platform without a user yet | `jvm.md` V1, V5 |

**Decided 2026-09-13 — the name.** Asked in the same review, once the status
document had noted that every user-facing surface still says `gren`.

| # | Decision | Where |
|---|---|---|
| D174 | **The rename from `gren` to `geng` happens in three steps, not one flag day.** *First*, as the M1b close-out begins: the binary, `GENG_HOME` and the cache directory, the help and report text — before `geng generate protobuf` (K5) adds a subcommand under the name, and while two `gren` binaries (stock 0.6.6 and the fork) can still be confused. *After `@extern` and before the package ports*: `gren.json` → `geng.toml`, `core` as the toolchain-distributed package, URL identifiers, `geng.lock` — not earlier, because D50 derives `target` from `@extern`. *With that second step*: whether `.gren` becomes `.geng`. The Haskell internals, `Gren.Kernel.*` and the `stock-gren` target are not renamed | `packaging.md` K10 |

**Decided 2026-09-13 — protobuf, from the survey.** `docs/m1b-protobuf.md`
§Q7's leanings, accepted as written.

| # | Decision | Where |
|---|---|---|
| D175 | **`geng generate protobuf` generates an ordinary proto3 codec, and C10's profile is a check beside it.** `canonical` decodes, refuses unknown fields and unrecognized enum values, re-encodes and compares bytes. Core's reader is `canonical` followed by a hand-written Core layer (header, tables, indices, spans). Measured on the corpus and §B7's malformed files: it refuses everything the strict reader refuses for a protobuf reason. Amends §B4's sentence on generated code; D88 stands for the Haskell codec | `m1b-protobuf.md` §Q2, §Q10 |
| D176 | **An enum value's constructor is its proto name in `PascalCase`, prefix kept** (`COLOR_RED` → `ColorRed`); a nested enum's values take the flattened message name as types do; and every enum has one more constructor, `<Enum>_Unrecognized Int`, for an open enum's unknown number. Replaces K5's prefix-stripping row, which collides on the style guide's `_UNSPECIFIED` | `packaging.md` K5, `m1b-protobuf.md` §Q3 |
| D177 | **Generated records preserve unknown fields**, as proto3 requires, in a field no proto field name can mangle to | `m1b-protobuf.md` §Q7 |
| D178 | **M1b's `geng generate protobuf` is proto3's binary format only.** `proto2`, editions, services and the JSON mapping are registered and not built | `m1b-protobuf.md` §Q7 |
| D179 | **`core`'s three `Bytes` defects are fixed in the fork before any runtime is written**, each with a corpus case: `Decode.fail` gives `Nothing`, `Decode.bytes` is bounded by its input, and `flatten` honours a slice's offset | `m1b-protobuf.md` §Q4, §Q11 |
| D180 | **A generated message is `type MyMsg = MyMsg { … }`, always.** A singular message field and an `optional` scalar are `Maybe`, `repeated` is `Array`, `map` is `Dict`, a `oneof` is a `Maybe` of a custom type with one constructor per member (`MyMsg_Member`), and every message holds `unknown_fields : Array Protobuf.Unknown.Field`. Measured: a record alias cannot be in a cycle even through `Maybe` or `Array`, and `Array` of one has no `Eq`, `Ord` or `Inspect` (§G37.4). A per-cycle choice is refused for D176's reason. Replaces K5's `type alias` row | `packaging.md` K5, `m1b-protobuf.md` §Q12 |
| D181 | **The proto3 scalars' Geng types, and what the encoder writes.** `float` is `Float32`, and each `sint`/`fixed`/`sfixed` variant takes its plain sibling's type. A `string` must be UTF-8. A float field with implicit presence is a default only when its bits are zero, so `-0.0` is written, and a map entry holds key and value both, in key order. Both rules were measured against Python's `upb` and Go's `protobuf`, which agree | `packaging.md` K5, `m1b-protobuf.md` §Q12 |
| D182 | **The names.** The module comes from the file's path alone, and `package` does not take part. A type name capitalizes each `_`-separated part, so `_` in a Geng type name only means nesting. Field names are protoc's JSON name with the first letter lowered, and a reserved word gets a trailing `_`. Generated values are `decodeX`, `encodeX`, `defaultX`. Generated code writes every imported name qualified, because a local declaration shadows a default import (measured). A collision after mangling is refused by the generator, naming both declarations, and never renamed | `packaging.md` K5, `m1b-protobuf.md` §Q12 |
| D183 | **The protobuf runtime is `geng/protobuf`, in `packages/protobuf` of this repository.** It has `Protobuf.Decode`, `Protobuf.Encode`, `Protobuf.Unknown`, and an unexposed `Protobuf.Wire`. Decoders and encoders are values that know their wire type and default. A message is a field-number dispatch function. `decode` is proto3's conforming reader, and `canonical` is the same loop refusing unknown fields and enum numbers, then re-encoding and comparing bytes. A tenth varint byte above 1 is refused, as Go does (Python's `upb` drops the bits). Held by `accept/protobuf-wire` and `accept/protobuf-messages` on every `geng-*` target | `m1b-protobuf.md` §Q13 |
| D184 | **`Bytes.Decode.unsignedInt32` and `Bytes.Encode.unsignedInt32` are at `UInt32`, and `Bytes` has `Eq` by content and `Inspect`** (`Bytes [1, 2]`). The first was a D2 hole: an `Int` holding `4294967295` that was `-1` after `+ 0`. The second is what lets any record holding `Bytes`, and so every generated message, have `==` | `m1b-protobuf.md` §Q13 |

**D5's successor revisit trigger.** D47 retired "wasm becomes a release
target," leaving D5 with no scheduled reason to be revisited.
`docs/concurrency-native.md` §N4 supplies the successor: **a multi-threaded
native runtime**, motivated by performance rather than portability — Boehm stops
the world across every thread, which is the ceiling on a CSP or actor runtime.
§4.3c's two reversibility conditions are what keep that swap affordable and are
still worth holding to.

**Still open**

Nothing in this register. O10–O12, reopened by the review, are closed as
D75–D77 (`unicode.md`, `packaging.md` K7–K8, `ffi.md` F1 / `wasm.md` W6), and
the five questions M1a raised are closed as D79–D83. **The Core → C spike this
section names is built** (`docs/m1a-c-spike.md`), which was M1a's last unbuilt
deliverable; **M1a's remaining item is C10's serializer**, whose brief is
`docs/m1a-wire.md` (§B1–§B14, written 2026-09-06 and unbuilt). What remains is
execution:
`DESIGN.md` §9's four first actions, the corpus obligations named across the
`docs/` documents, a Go host for the embedding handle table (`ffi.md` F8), the
Unicode table generator and its bundle-size measurement (`unicode.md` U2), and
the six constraints M3 must not spoil if SEED.md's CSP/actor goal is to stay
reachable (`concurrency-native.md` §N7). The frontend determinism audit
(`core.md` C6) is done — `docs/m1a-determinism.md`, with one obligation left
behind it: the type-variable naming scheme (§T3), which waits on L2's
elaborator. `docs/open-items.md` tracks them.
