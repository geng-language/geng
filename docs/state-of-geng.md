# Geng at the M1b/M2 boundary

Written 2026-09-13 as a review, for the person who designed the language. It
assumes Gren, the four platforms and the documents' history. What it adds is the
whole picture in one place: what Geng has become, what is **built** against what
is only **designed**, and what the path to M2 looks like, so you can say whether
it is the path you want.

Every claim here was checked against the tree on the day rather than taken from
the documents' own summaries. Where a document says one thing and the code says
another, this file says what the code says.

Status words, used throughout:

- **Built**: in the fork, exercised by the corpus or another gate.
- **Designed**: decided and written down, but no code yet.
- **Open**: not decided.

---

## 1 · What Geng is

Geng is Gren with its semantics made **portable**. Nearly everything about Gren
that was really "whatever JavaScript does" has been replaced with a
specification, so that one program means the same thing on JavaScript, the BEAM,
native code, WasmGC and, after those, the JVM (D173).

The syntax is still Gren. A Gren programmer reading Geng sees one new
declaration pair (`class` and `instance`), attributes (`@derive`, `@extern`),
constraint arrows (`Eq a =>`) and suffixed literals (`42i64`), and otherwise
the same language. The changes are underneath: `Int` is 32-bit, `==` is a class
method, `String` has no code units, and effects will be `Task`s rather than
`Cmd`/`Sub`.

The compiler's design comes down to one decision, D1: **a typed, serializable
Core IR is the waist.** Every backend reads Core and nothing else.

```
source ─▶ parse ─▶ canonicalize ─▶ typecheck + elaborate witnesses ─▶ CORE
                                                                        │
                        Core→Core passes: specialize · case · tailcall  │
                                                                        │
             ┌──────────────┬──────────────┬──────────────┬─────────────┤
             ▼              ▼              ▼              ▼             ▼
            JS           Erlang        C (via Low)     WasmGC          JVM
          built           M2              M3             M5             M6
```

Core is n-ary, keeps every type and every pattern, has join points (D80), and
travels as a versioned protobuf with a canonical encoding profile (C10), so two
frontends can be held to **byte-identical Core**. That gate is how the
self-hosted frontend will be checked at M4. The oracle for behaviour is a
conformance corpus whose expected outputs are **written from the
specification, never captured from a run** (D68).

## 2 · The language: Gren, and what changed

### 2.1 · Unchanged from Gren

Most of the everyday language:

- the module system and `import`;
- `when … is`, `let … in`, `if … then … else`, lambdas and pipelines;
- records, including extensible records;
- custom types whose constructors take **at most one** argument, and no tuples;
- `Array` literals and patterns, and `Maybe`/`Result`;
- purity and immutability, with no exceptions, no `null` and no mutable
  variables;
- forbidden shadowing;
- Hindley–Milner inference with optional annotations.

### 2.2 · Numbers — **built**

| | Gren | Geng |
|---|---|---|
| `Int` | documented as 32-bit, a JS double in practice | **exactly 32-bit, wrapping** (D2) |
| wider or unsigned | none | `Int64`, `UInt32`, `UInt64`, `Float32`, each with its own module |
| literals | `number`, resolved by unification | `42` defaults to `Int` and `1.5` to `Float`. `42i64`, `42u32`, `42u64` and `1.5f32` are monomorphic. An out-of-range literal is a compile error |
| `x // 0` | `Infinity` leaks into an `Int` | **`0`**. Arithmetic is total (D27), so `remainderBy 0 n == n`, shift counts clamp, and lossy conversions saturate |
| `Float` equality | IEEE: `nan /= nan` | **lawful** (D26): `nan == nan`, `-0.0 == 0.0`, NaN sorts last, so `Dict Float v` works |
| `number` | a hardcoded supertype | closed classes `Num`, `Integral`, `Fractional`, `Bits` |
| float printing | whatever `Number.toString` does | Geng's own Ryu port, identical on every backend; `String.fromFloat 123` is `"123.0"` |

`Time.Posix` is `Int64` milliseconds. The random generator is a documented PCG
over `UInt32`.

**Not built:** the fdlibm port for transcendentals (A9). `Math.sin` still calls
the kernel, so `sin` is V8's for now.

### 2.3 · Classes, equality and ordering — **built**

This is the biggest change, and it is finished.

```gren
class Eq a where
    eq : a -> a -> Bool

instance Ord a => Ord (Array a) where
    compare a b =
        compareFrom 0 a b
```

- **Three open classes are derived structurally: `Eq`, `Ord` and `Inspect`.**
  A transparent type (constructors exposed) gets them implicitly. An abstract
  type asks with `@derive(Eq, Ord, Inspect)`, or writes an `instance` when the
  structural answer would be wrong, as `Dict` and `Set` do.
- **The closed numeric classes** are `Num`, `Integral`, `Fractional` and `Bits`.
- **`Appendable`** is an open class whose one method is `++`. D138 kept the
  operator: 852 uses in the trees measured.
- **`==` is `Eq`'s method** (D141), so `==` on a function is a compile error,
  not a runtime crash.
- **`Dict` and `Set` keys are any `Ord` type**, custom types included.
- **Single-parameter classes only.** There are no higher-kinded variables, so
  `Functor` and `Monad` cannot be expressed. Instance resolution terminates by
  grammar: every context constraint is smaller than the instance head, which
  is the Paterson condition, so no separate check is needed (§G22.2).
- **`class` and `instance` declarations are first-party only** (D54, D70) until
  D10 opens them. They are contextual keywords, so `class` is still a usable
  identifier.
- **Defaulting is one fixed rule** (`classes.md` §0): a `Num` variable nothing
  can reach becomes `Int`, or `Float` if `Fractional` is among its
  constraints. Anything else unresolved is an ambiguity error.
- **An unannotated value does not generalize a constrained variable** (D157).
  `zero = 0` takes the type of its first use; writing `zero : Num a => a` keeps
  it polymorphic.
- **A literal at a type variable is `fromInt` through the witness** (D170), so
  `double : Num a => a -> a; double x = x + 1` works at all six numeric types. A
  literal *pattern* at a type variable or at a float is refused (D172).
- **Specialization** removes witnesses in a Core pass and is on by default
  (D169). Measured: a `<` loop runs at 5.5× stock Gren without the pass and
  1.26× with it; a `Dict` at 2.4× and 1.06×. Bundle size moves −0.2%.

### 2.4 · `inspect` and `Debug` — **built**

`Debug.toString` is gone. `inspect : Inspect a => a -> String` replaces it, is
allowed in packages and in optimized builds, and has a **pinned format** (R5):
single-line, record fields alphabetical, `42i64` suffixes, `nan` and `-0.0`
spelled out. It is byte-identical across backends by construction.
`Debug.log` is now `Inspect a => String -> a -> a` (D158) and is dev-only.

### 2.5 · Strings and `Char` — **built**

- **`String` is opaque with a codepoint API** (D8). The `*Units` family is gone,
  indexes are codepoint indexes, and `compare` is codepoint order, which differs
  from UTF-16 order for astral characters.
- **`Char` is a codepoint**, a number and not a one- or two-unit string.
  `Char.fromCode` returns a `Maybe`.
- **Case mapping, `White_Space` and graphemes (UAX #29)** come from Geng's own
  tables at a pinned **Unicode 17.0.0** (D75, D161). `accept/graphemes` is
  generated from the published test file.
- **`String.Regex` has left `core`** (D165), and `geng/regex` does not exist
  yet.
- **Identifier letters** come from the same pinned database in both parsers.
  Module names are ASCII (D171).

### 2.6 · Effects — **partly built; the larger half is designed**

Built:

```gren
Task.bracket : Task x r -> (r -> Task Never {}) -> (r -> Task x a) -> Task x a
Task.finally : Task Never {} -> Task x a -> Task x a
Task.race    : Task x a -> Array (Task x a) -> Task x a
```

Release runs on success, failure and cancellation. `concurrent` and `race` wait
for their cancelled children's releases before answering (D107).

Designed, not built:

- **`main : Task Never {}` on every runtime** (D35, D72). `Cmd`, `Sub`,
  `Platform.worker`, ports and `effect module` leave the language, and TEA
  becomes a library. The fork's `core` still has `Platform.Cmd`/`Sub` and three
  `effect module`s.
- **`Source msg`** (D71), a pull-based mailbox that replaces `Sub`: a host emits
  into it and a `Task` loop reads it.
- **`core` shrinks to pure computation, `Task` and four effects**: wall clock,
  monotonic clock, entropy and `Console` (D34). `Crypto`, `Stream` and
  `Process` are still in the fork's `core`.
- **Capabilities are opaque tokens on every runtime** (P4), generalizing node's
  `Permission`. Minting one is the application's: a value under `@capability`
  may be referred to only by the application and its own package (D258,
  `m1b-source.md` §SO14), which is what `Init.Task` guaranteed before `main`
  became a task.
- **All concurrency is structured** (D55, D56). There is no `spawn`, only a
  nursery indexed by the error type.

### 2.7 · The FFI — **designed, not built**

Kernel JavaScript and its splicer are replaced by typed declarations in Geng
source, with implementations in ordinary files per language (F1, D42, D77):

```gren
@extern(js,     "geng_time", "now")
@extern(erlang, "geng_time", "now")
@extern(c,      "geng_time_now")
now : {} -> Task x Posix
```

- **An `@extern` must return a `Task`.** `@externPure` is the greppable opt-in,
  and the package interface publishes the count (D60).
- **Marshalling is the identity on JS and the BEAM**, and handles on C (D43).
  Inbound values are normalized by compiler-generated code (F3).
- **`core` has no `@externPure` at all, and only five `@extern`s**: the four
  mandatory effects (`Time.now`, `Time.monotonic`, entropy, and `Console`'s
  two writes). Everything else `core` cannot write in Geng is a `@prim`
  (below).

#### `@prim` — how `core` names a primitive operation (C13, D73)

`@extern` is how a *package* reaches its host. `@prim` is how `core` reaches the
**backend**: an operation on a type whose representation the backend owns.
Those types are the six numerics, `Char`, `String`, `Bytes`, `Array` and its
transient, plus the `Task` and `Source` nodes the scheduler steps.

```gren
@prim("i32_add")
addInt : Int -> Int -> Int

@prim("f64_bits")
toBits : Float -> UInt64
```

A `@prim` declaration is an attribute, a name and a type. There is no equation,
because the attribute names the body. The rules:

- **`core` only, permanently** (`reject/prim-outside-core`). This is the one
  thing only `core` may write. It is not a package privilege of the kind D59
  removes, because a primitive *is* the language.
- **Both sides are compiler-known.** The compiler holds a table of about 150
  primitives, named `<type>_<op>` (`i32_add`, `f64_eq`, `str_slice`, `arr_get`,
  `task_and_then`, `source_next`), and checks the declared type against the
  table by unification. A name with no table entry is refused, as is a type
  that disagrees with its entry.
- **A primitive is the raw operation, and the semantics are Geng source over
  it.** `i32_div` is truncating division with a precondition of a non-zero
  divisor. A3's `n // 0 == 0` is a Geng guard in front of it, and so are A2's
  lawful float `Eq`, A4's shift clamp and A10's saturating conversions. Each rule
  is written once and audited by every backend, rather than reimplemented four
  times. User code cannot reach a primitive, so `core`'s wrappers are what
  guarantee the preconditions.
- **Each backend implements the table**, which is the whole of what a new
  backend owes `core` besides the four effects and a scheduler. `Generate.CoreJS`
  emits `(x + 1) | 0` at the call site; the C spike emits
  `geng_prim_i32_add(a, b)`.
- **Intrinsics are allowed.** A backend may replace any `core` function written
  in Geng with a native one, as long as the corpus cannot tell (`String.split`
  through JS `split`). The rule is switched off for the Unicode-table functions,
  where the host's tables are exactly the divergence.

Instance declarations sit on top of this as ordinary Geng: `instance Num Int`
binds `+` to `addInt`.

**Where it stands:**

- **`@prim` is built** (D143, 2026-09-09). The integer, float, conversion and
  `char_` groups have table entries and are live on JS, with 106 `@prim`
  declarations in the fork's `core`.
- **The `str_`, `bytes_`, `arr_`, `tr_`, `bt_`, `task_` and `source_` groups
  have no entries yet.** Each is a design question — what `str_cmp` returns,
  whether `arr_get` returns a `Maybe` — so those operations still reach
  kernel JavaScript.
- **`@extern` does not exist**, and **15 kernel `.js` files remain**.

### 2.8 · Smaller rules

| rule | status |
|---|---|
| Strict left-to-right evaluation of arguments, fields and array elements (S5) | designed; the JS backend already does it |
| No user-defined operators; `infix` leaves even `core` (S1) | designed; `Basics` still declares `infix` |
| `import X exposing (..)` and `module X exposing (..)` forbidden, while `exposing (Type(..))` stays (D64, D65) | designed; `core` has 20 such imports |
| A top-level recursive value binding (`x = x + 1`) is an error (S5) | designed |
| `Array` is flat and dense, with a full transient `Array.Builder` (`set`/`get`) (C7) | contract built; `Builder` has no `set`/`get` yet |
| New keywords only at major versions, with a migration tool (D61) | designed |
| No REPL (D69) | the inherited Gren REPL still exists and `harness/repl.py` gates it |
| BSD-3-Clause (D67) | done |

### 2.9 · Packaging — **designed, not built**

- **`geng.toml`** declares a `runtime` from D24's hierarchy
  (`any ⊃ browser | node | beam | os ⊃ linux | darwin | windows | host`); the
  `target` axis is derived from the `@extern` languages.
- **A package identifier is a URL path**, `host/path/to/package`.
- **There is no registry** (D78). Packages are fetched from git, and
  `geng.lock` pins commit hashes.
- **`geng protobuf`** generates Geng code from `.proto` files (D52); §2.10.
- **Gren package compatibility ends at the fork** (D23).

**Today the command is `geng`, and it reads `geng.toml`** (since 5c,
`m1b-manifest.md` §MF8; it read `gren.json` until 2026-09-17). D174
(`packaging.md` K10) renames the toolchain in three steps:

1. **The command first** — *done 2026-09-13*: `geng`, `GENG_BIN`, `GENG_HOME`
   and the help and report text, before `geng protobuf` adds a subcommand under
   the old name. The front end no longer downloads stock Gren's backend when it
   cannot find its own.
2. **The manifest and package identity after `@extern`**: `geng.toml`, `core`,
   URL identifiers and `geng.lock`, because `target` is derived from `@extern`
   languages. *5b–5d built 2026-09-17 (`m1b-manifest.md` §MF7–§MF9): `target`
   is derived from each module's externs and checked, and `runtime` on D24's
   hierarchy.*
3. **The file extension decided with step 2.** *Built 2026-09-17 as 5e
   (§MF10): Geng source is `.geng`.*

The Haskell compiler's internals keep their names, because M4 retires them.

### 2.10 · Protobuf — **designed; Core's codec and the Geng runtime are built, the generator is not**

Protobuf matters to Geng twice: as a language feature SEED.md asks for, and as
the format Core itself travels in.

**For user programs** (`packaging.md` K5, D52):

- **A compiler subcommand, `geng protobuf`**, not a `protoc` plugin or a
  separate tool. The name mangling is then part of the language's specification
  rather than one generator's convention, so every generated codebase agrees.
  The accepted cost is a `.proto` parser inside the compiler, maintained
  forever.
- **One Geng module per `.proto` file.** One module per message looks tidier
  and is broken: messages reference each other in both directions, and Gren
  forbids import cycles. `protoc` already forbids cycles between files, so the
  file is the unit that always works.
- **A specified mangling** (K5, completed 2026-09-13 as D180–D182):
  - `foo/bar_baz.proto` becomes module `Foo.BarBaz`, from the path alone;
  - a message becomes `type MyMsg = MyMsg { … }`, always, because record
    aliases cannot be recursive and messages are;
  - a nested `MyMsg.Inner` is flattened to `MyMsg_Inner`;
  - `MY_ENUM_FOO_BAR` becomes the constructor `MyEnumFooBar`, prefix kept, and
    each enum has a `MyEnum_Unrecognized Int` for numbers the schema does not
    name;
  - an `optional` field or a message field is a `Maybe`, a `oneof` is a
    `Maybe` of a custom type, `repeated` is `Array`, and `map` is `Dict`;
  - `my_field` becomes `myField`, and a reserved word gets a trailing
    underscore;
  - each message keeps its unknown fields in `unknown_fields`;
  - each message gets `decodeMyMsg`, `encodeMyMsg` and `defaultMyMsg`.
- **D2 removes half the old problem.** `int32`, `int64`, `uint32`, `uint64`,
  `fixed32` and `fixed64` become `Int`, `Int64`, `UInt32` and `UInt64`
  directly, with no library emulation of 64-bit integers.
- **Two packaging decisions exist for it.** A module may re-export what it
  imports, constructors included (D48), so generated code can present a tree
  under one module. A repository may publish several packages (D49). These fix
  the two limitations SEED.md cited from `elm-protobuf`.

**For Core** (`core.md` C10, D40, D88):

- **Core's wire format is a versioned `.proto`**, `schema/geng/core/v5.proto`,
  with a **canonical encoding profile**: ascending tags, minimal varints, and
  interned string and name tables in a content-defined order. Protobuf allows
  many encodings of one message, and "byte-identical Core" is the gate for
  self-hosting, so the profile removes the choice.
- **The codecs are hand-written against the schema**, not taken from a
  protobuf library, because the profile makes an unknown field a hard error.
  Proto3 requires unknown fields to be preserved, and no conforming library can
  be configured to break its own specification.
- **Built:** the Haskell encoder and decoder, exercised on every corpus run by
  the `geng-hs-wire` target (`GENG_WIRE=1` round-trips each module before
  linking, D90), and a second independent codec in Python (`harness/wire.py`)
  that holds the first to the profile.

**Why it is on M2's critical path.** M2's BEAM backend is a Geng program, so it
reads Core through a Geng decoder. K5 says that decoder is what `geng protobuf`
generates, and C10 says what it produces must match the Haskell bytes exactly.
So `geng protobuf` and a Geng protobuf runtime library (varints, tags,
length-delimited fields over `Bytes`) have to exist before M2 starts. **The
runtime is built; the generator is not.** *(2026-09-14: the generator is built
too, `m1b-protobuf.md` §Q18. Its `v5.proto` codec round-trips every corpus
module, and what is left of M2's reader is the Core layer.)* *(Later the same
day, §Q19: the Core layer is built too, as `geng/core-wire`. M2 has a Geng
reader of Core.)* The survey is `m1b-protobuf.md`,
written 2026-09-13, and D175–D179 decided its questions. Steps 1–3 are done:
`core`'s `Bytes` defects, K5's table, and `geng/protobuf` in `packages/protobuf`
(§Q13), held by two corpus cases on every fork target. Next are the `.proto`
parser and the generator, first run on `v5.proto`.

**An open question the brief had to settle** — *settled by D175: the
generated codec is conforming, and `canonical` is the profile beside it.* B4 says the generator's
output must satisfy Core's profile, including the hard error on an unknown
field. That is right for Core and wrong for an ordinary user's protobuf, where
preserving unknown fields is what makes schema evolution work across mixed
versions. So `geng protobuf` needs either a strict mode for Core and a
conforming default, or Core's reader written by hand over the runtime library.
Nothing decides which yet. *The survey measured a third shape (`m1b-protobuf.md`
§Q2): a conforming generated codec, plus a `canonical` check that rejects unknown
fields and unrecognized enum values and requires re-encoding to reproduce the
input. On the corpus and on §B7's malformed files, that refuses everything the
strict reader refuses for a protobuf reason. It is the survey's leaning, not a
decision.*

## 3 · How the choices land on each platform

| | JS | BEAM | native (C) | WasmGC | JVM |
|---|---|---|---|---|---|
| `Int` | `number`, `\|0` (a third *faster* than float64) | masked integer (~1.5× on arithmetic-heavy code) | `int32_t` | `i32` | `int` |
| `Int64` | `BigInt` (2.2× on timestamp code, 20–30× in tight loops, D74) | masked integer | `int64_t` | `i64` | `long` |
| `Float` | `number` | `float()` or a `nan`/`infinity` atom (~2×, D25) | `double` | `f64` | `double` |
| `String` | engine UTF-16, codepoint compare | UTF-8 binary | UTF-8 | — | UTF-16, as JS |
| record | object | **map** (D32) | monomorphized struct | struct type | generated class |
| custom type | tagged object | tagged tuple | tagged union | struct types | sealed interface |
| `Array` | JS array | **tuple**; transient O(log n) | flat block | wasm array | Java array |
| mutual tail calls | none (V8) | native | trampoline (D14) | native (Wasm 3.0) | trampoline |
| collector | host | host, per process | **Boehm** (D5) | host | host |
| `Task` scheduler | `Scheduler.js` | processes, under OTP | one-thread interpreter at M3 (D18) | host JS | open |
| extern language | `js` | `erlang` | `c` | `js` (D77) | `java` |
| marshalling | identity | identity | handles | host objects | identity, except `null` |
| stack exhaustion | `RangeError` | — | guard page and handler (D19) | exception handling | `StackOverflowError` |

What each platform gives up for portability:

- **JS**: `BigInt` for `Int64`, `Char` as a number, codepoint-order compare,
  and Geng's own Unicode tables and float printer instead of the engine's.
- **BEAM**: a mask after integer arithmetic and tagged floats. Records are maps,
  which is slower than tuples but is what OTP speaks.
- **Native** gives up three things, explained below: mandatory
  monomorphization, a conservative collector, and a trampoline for mutual
  recursion.
- **Everyone** gives up libm speed for transcendentals such as `sin`, explained
  below.

#### Native: mandatory monomorphization (R2)

On JS and the BEAM every value carries enough about itself at runtime — a JS
object is self-describing, an Erlang term is tagged — so a polymorphic function
such as `Array.map` can be compiled **once** and work on an `Array Int`, an
`Array String` or an `Array { x : Float }`.

The native backend deliberately has no such uniform representation. An `Int` is
a bare `int32_t`, a `Float` a bare `double`, and a record a C struct with a
layout computed for its exact field types. That is where native speed comes
from: no boxing and no type tags. But it means compiled code for `Array.map`
must know the element's size and layout. So **every polymorphic function is
copied once per concrete type it is used at**, and there is no generic fallback
to use instead.

What that costs:

- **Compile time and binary size** grow with the number of instantiations.
- **No precompiled polymorphic library.** A Geng package is shipped as Core and
  specialized when the final program is linked (R4). A `.so` for C, Python or
  Go can export only monomorphic functions (D7).
- **A function that cannot be specialized is a compile error on native only**
  (R3). Under whole-program compilation from a monomorphic `main` this cannot
  actually happen, but the error has to exist.

It is safe to require only because D9 guarantees the copying ends: Gren has no
polymorphic recursion and no higher-rank types, so the set of types a program
uses is finite. JS and the BEAM monomorphize by default too (R1), but for them
it is an optimization they could switch off.

##### Why native was designed this way

Before any tradeoff, the choice was about what a value looks like in memory.
A native backend has three options:

1. **A uniform boxed representation**, as OCaml and GHC use. Every value is a
   pointer or a tagged word, and one compiled polymorphic function handles them
   all. This gives up what native is for: an `Int` in its own machine word, a
   `Float` stored inline, a record as a struct.
2. **Two layouts for every type**, unboxed and boxed, converting at the edges.
   Every representational decision in `Low` would then exist twice.
3. **Never need a generic version**, because every polymorphic function is
   copied per type. `DESIGN.md` §3.3 proposed this and R2 decided it. Records
   become structs, `==` on a record compares fields directly, and nothing
   carries a type tag.

The third is out of reach for GHC, whose polymorphic recursion and higher-rank
types make the set of instantiations unbounded: its specialization is
best-effort, with dictionaries as the real semantics. D9 verified that Gren has
neither feature — polymorphic recursion is rejected even with an annotation — so
Geng can invert GHC's arrangement and make specialization the expected path.

##### What "no precompiled polymorphic library" means

It means what it sounds like: a library that exposes generic functions is
compiled, in effect, for each application that uses it. Four things make that
milder than it sounds.

- **It is true on every backend, and Gren already worked this way.** A Geng
  package ships as source plus serialized Core per module (D51, K4), never as
  object code, and specialization happens when the final program is linked
  (R4). Gren's JavaScript compilation is already whole-program, so nothing is
  lost against Gren. What is lost is the C or Haskell model: a binary artifact,
  build time saved by separate compilation, source kept private.
- **It is automatic.** Nobody compiles a library "for" an app. The app's build
  reads the library's Core and makes the copies it needs, as Rust does with
  generic crates or C++ with templates in headers. The accepted cost is that link
  time grows with program size and each application redoes its own
  specialization; caching specialized copies across applications is not
  designed.
- **Geng calling a Geng library has no restriction.** A package can expose
  `map : (a -> b) -> Array a -> Array b` freely.
- **The real restriction is at a foreign boundary.** A native `.so` loaded from
  C, Python or Go (D7) is the one compiled artifact facing code that is not
  Geng, and there is no Geng linker on the other side to make copies:

```gren
-- can be exported from a .so:
sumInts : Array Int -> Int
parseConfig : String -> Result String Config

-- cannot be:
map : (a -> b) -> Array a -> Array b
```

A C host cannot call `map` generically, so the library exports the concrete
instances it chooses when it is built (`mapIntsToStrings`). F5's handle API
passes records, custom types and closures as opaque handles; it does not make a
type-polymorphic function callable. D7 accepts this: an embedded Geng library
offers a fixed, typed API, as most C libraries do.

##### What is not built

The specializer that exists today copies only definitions that carry **class
witnesses** (D126): it turns `sort : Ord a => …` into a copy at `Int`. It does
not copy a plain polymorphic function such as `Array.map` per element type.
That needs something to produce Core's type-application nodes (`ETyLam`,
`ETyApp`), which are in the grammar and the wire format but which no frontend
builds. JS does not need that kind of copying, so R1 records the gap and leaves
it. Native does need it, which makes it **M3 work** — and it is why the C spike
checked only monomorphic programs. It is a known gap rather than a doubt about
the design, but nothing built so far has exercised it.

#### Native: a conservative collector (D5, Boehm)

A *precise* collector knows exactly which words in memory are pointers. A
*conservative* one — Boehm — does not. It scans the stack and the heap and
treats **anything that looks like an address into the heap as a pointer**. It
needs no help from the compiler, which is why it is the fastest way to get
native running. What it gives up:

- **It cannot move objects**, since it cannot safely rewrite something that
  might be an integer. So there is no compaction, and the heap can fragment.
- **It can keep garbage alive** when an integer happens to look like a pointer
  to it. This is rare on 64-bit, but it is not zero.
- **It stops every thread to collect.** Pause time grows with the live heap,
  which is the ceiling on a multi-threaded native runtime (§N4) and the reason
  a precise collector or reference counting is D5's eventual revisit.
- **It cannot see pointers held outside its own memory.** A Geng value held by
  a Python or Go object would be collected, which is why embedding hands out
  integer handles from a rooted table rather than pointers (D7, F4).
- **It rules out Go-style growable stacks** for lightweight processes, because
  growing a stack means moving it (§N3).

Reversibility is protected by two rules: all allocation goes through one
`geng_alloc()` seam, and tail calls never use Cheney-on-the-MTA, which would
fuse the collector into the calling convention (D6).

#### Native: a trampoline for mutual recursion (D14)

A pure functional language loops by recursion, so a call in tail position has
to run in constant stack. **C does not guarantee that.** A C compiler may turn
a tail call into a jump, but it does not have to.

- **Self tail calls are free.** A function calling itself in tail position is
  rewritten into a loop before any backend sees it (`Core.Pass.TailCall`,
  D82), on every backend.
- **Mutual tail calls are the problem.** `isEven` calls `isOdd`, which calls
  `isEven`, and so on: two functions, so no single loop. Compiled as ordinary C
  calls, a deep chain overflows the stack.
- **A trampoline fixes it by never making the call.** The function returns a
  small "call this next, with these arguments" value to a driver loop, and the
  loop makes the call. The stack never grows, and each such call pays one extra
  return and one indirect jump. Only mutual and general tail calls pay; ordinary
  calls and self-loops do not.

The alternative is clang and gcc's `musttail` attribute, which guarantees the
jump at no cost but ties the build to recent compilers and does not exist on
MSVC. D14 takes the trampoline now and `musttail` only if a measurement says
the indirection matters.

For comparison, **JS today has neither**: V8 does no tail calls, so ten million
mutually recursive calls is a `RangeError` on the JS backend while the C spike
runs them in constant stack (`harness/spike/mutual-recursion`). The BEAM and
WasmGC have real tail calls, so they need nothing.

#### Everyone: transcendentals written in Geng (A9, D29)

IEEE 754 requires `+`, `-`, `*`, `/` and `sqrt` to be **correctly rounded**,
which means the same bits on every conforming machine. It requires nothing of
the *transcendental* functions: `sin`, `cos`, `tan`, `exp`, `log`, `pow`,
`atan2` and friends. Each platform's math library computes them its own way, and
V8, glibc, musl and Erlang's `math` module disagree in the last
bit for some inputs. So `sin 1.0` can print differently on JS and on the BEAM.
That would put a permanent hole in the differential harness, and it breaks
anything that expects the same program to compute the same numbers everywhere:
simulations, replays, hashes of float data, and float-keyed dictionaries built
on one backend and read on another.

**The fix is to stop asking the platform.** `sin` and the rest are written once,
in Geng, as a port of **fdlibm** — Sun's freely distributable math library, the
one Java's `StrictMath` uses. It is built only from the correctly rounded
operations and from reading a float's bits (`Math.toBits`), so it gives the same
bits on every backend. Ryu is the same idea applied to printing floats, and it
is already built.

What it costs:

- **Speed.** A platform libm is hand-tuned, often in assembly. `arithmetic.md`
  A9 **estimates** 2–5× slower; it has not been measured. Code that calls `sin`
  in a hot loop — graphics, physics, signal processing — will notice. Ordinary
  application code will not.
- **A risk to measure when it lands.** fdlibm reads a float's high 32 bits on
  most calls, and `Math.toBits` returns a `UInt64`, which is a `BigInt` on JS
  (D74). So JS may pay more than the estimate unless its backend reads those
  bits some cheaper way.
- **No escape hatch.** A backend may not substitute the platform's `sin`,
  because the corpus *can* tell the difference. Offering a fast `Math` beside a
  strict one is what Java did and later undid (A9).

**Not built yet:** `Math.sin` in the fork still calls V8's.

The monomorphization rule (R1) holds on every backend because D9 guarantees it
terminates: Gren rejects polymorphic recursion even with an annotation, and has
no higher-rank types.

## 4 · Where things stand

### 4.1 · Milestones

- **M0 · semantics frozen — done.** O1–O12 closed as documents.
- **M1a · Core IR in the Haskell fork — done.**
  - Canonical → Core lowering, and the JS backend rebuilt to read Core. The
    old pipeline is deleted.
  - `geng fmt`.
  - The Core → C spike, where Core carried everything layout needed.
  - The wire format, at schema v5 with string and name interning: 70% smaller
    than the flat encoding.
  - A determinism audit, and cache reproducibility.
- **M1b · the language — the language work is done; the charter is not.**

M1b, built:

- classes, from end to end;
- D2's integer types, suffixes and the arithmetic table;
- D8 (strings, `Char`, Unicode 17);
- Ryu;
- `Task.bracket`, `finally` and `race`, with cancellation that waits;
- the `@prim` mechanism (§2.7).

M1b, not built:

| item | decision | note |
|---|---|---|
| `Source` | D71 | built in `core` over the `source_` primitives (`m1b-source.md` §SO11); no manager uses it yet |
| `main : Task Never {}`, and removing `Cmd`/`Sub`/`effect module` | D35, D72 | *Updated 2026-09-16:* a task is the only `main`, and `Platform`, `Cmd`, `Sub`, managers and ports are gone (`m1b-source.md` §SO12–§SO19); the `effect module` and `port module` headers are refused by both parsers and `port` is an ordinary name (§SO20) |
| `@extern`, and deleting the kernel splicer | D45 | 15 kernel files remain |
| Moving `Crypto`/`Stream`/`Process` out of `core`, adding `Console` | D34 | *Updated 2026-09-16:* `Console` added (§SO13); `Crypto` and `Stream` are the packages `geng/crypto` and `geng/stream` (§SO21); `Process` stays until the concurrency package (D248) |
| `geng protobuf` and a Geng protobuf runtime | K5, D175–D184 | surveyed and decided (`m1b-protobuf.md`). Steps 1–3 are done: the `Bytes` fixes (§Q11), K5's complete table (§Q12) and the runtime `geng/protobuf` (§Q13). The `.proto` parser and the generator are next. **M2 needs it**: the BEAM backend is a Geng program that reads serialized Core |
| Hand-porting gren-argparse, gren-unit-node, gren-toml | D23 | not started |
| fdlibm | A9 | not started |
| `@prim` tables for strings, bytes, arrays, the transient, `Task` and `Source` | C13 | each is a design question, not transcription |
| Renaming `gren` to `geng` | D174 | the command is done (K10 step 1); the manifest follows `@extern` |

Two debts worth knowing about:

- **`core`'s own test suite and `gren-format-lib`'s cannot build in the fork.**
  Both pin published Gren packages that do not typecheck against `Ord`-keyed
  `Dict` or class syntax. The corpus is the gate that runs.
- **The `browser` package is not vendored at all.** Only `node` is, and it has
  not been rewritten.

### 4.2 · The numbers

- **Decisions:** D1–D173. `docs/` is about 30,000 lines.
- **This repository:** 217 commits since 2026-09-04.
- **The corpus:** 62 accept and 27 reject cases, run across five harness
  targets, 445 case-runs. Every target is JavaScript today. There is no second
  backend until M2.
- **Upstream reports:** three waiting for you in `docs/upstream/`.

### 4.3 · Tooling

The toolchain is the fork's `gren` binary plus its `app` front end, built with
`devbox run build` in `vendor/gren-lang/compiler`, with the vendored `core`,
`node`, `compiler-common`, `compiler-node` and `gren-format-lib` as local
paths.

| tool | what it is |
|---|---|
| `gren make` | Geng compilation: Core, three passes, JS |
| `gren fmt [--check]` | canonical and zero-option (D62); keeps the author's flat-or-expanded choice |
| `harness/run.py` | the differential harness: every corpus case on every target, also with `--optimize` |
| `harness/core-golden.py` | pins the **pre-pass** Core every accept case emits |
| `harness/fmt.py` | every source parses and formats idempotently, and formatted source gives byte-identical Core |
| `harness/wire.py` | a second, independent codec built from the `.proto`, holding the Haskell one to C10 |
| `harness/cache.py` | builds twice and demands the same bytes |
| `harness/repl.py` | the inherited REPL, differentially |
| `harness/spike.py` | the Core → C spike and its generated finding |
| `bench/` | the measurements decisions cite: BEAM mask, JS `Int64`, ord cost, Unicode tables, JVM limits |
| `scripts/` | Unicode and Ryu table generators, the Erlang/JS Ryu sweeps, vendoring, `push.sh` |

#### `geng fmt` is part of the standard toolchain

The formatter is not a separate tool. `syntax.md` S4 and D62 make it a
subcommand of the one compiler binary, shipped with it, for the reason gofmt
gives: a canonical format cannot be introduced after styles exist, and a
formatter people may or may not have installed is how styles multiply.

- **Canonical, with zero options.** Nothing about the output can be configured.
  `geng fmt` formats the project, `geng fmt <paths>` formats those files and
  directories, and `geng fmt --check` writes nothing and fails with the list of
  unformatted files, for CI.
- **One rule is part of the language specification:** where a construct may be
  written flat or expanded — a record, an `Array` literal, a `when` branch, an
  argument list — **the author's choice is preserved**, and everything else is
  normalized.
- **Shipped, not enforced.** Unformatted source compiles. Coupling the compiler
  to the formatter would make a formatter bug a compiler bug; `go build` does
  not care whether you ran `gofmt` either.
- **It does not remove unused imports** (D87). That is name resolution, and a
  second resolver disagreeing silently with the compiler's is a worse problem
  than an unused import. `gofmt` and `goimports` are two commands; this is
  `gofmt`.
- **It is written in Gren.** It is `gren-format`'s library
  (`gilramir/gren-format-lib`) over `compiler-common`'s parser, running in the
  compiler's front-end bundle. That makes it the second parser D86 accepts, and
  `harness/fmt.py` holds the two parsers to agreement: every corpus source
  formats idempotently, and formatted source compiles to byte-identical Core.
- **Built 2026-09-06, at M1a.** Today it is invoked as `gren fmt`, because the
  binary has not been renamed. Its library's own test suite does not build in
  the fork (§4.1), so `harness/fmt.py` is its only running gate.
  `gren-format` stays a separate tool for stock Gren.

Environment switches that matter: `GENG_CORE_PASSES`, `GENG_WIRE=1`,
`GENG_SPECIALIZE_STRICT=1` and `GENG_DEP_ERRORS=1`.

Two things are **deliberately not tooling yet**: `geng test` (whose
test-discovery convention D65 obliges it to define), and the migration tool
(D61).

## 5 · What Geng code looks like

The first program uses only syntax that is **built** and would compile in the
fork today, apart from `Console`. The rest are **hypothetical**, written against
the designed APIs so you can judge them as code rather than as decisions. Where
a document names only a shape, the function names are invented and marked.

### 5.1 · A pure module: classes, derivation, sized integers — *built syntax*

```gren
module Inventory exposing (Sku, Item, Stock, restock, lowItems, summary)

import Dict exposing (Dict)


{-| Abstract: constructors not exposed, so it asks for its instances. -}
@derive(Eq, Ord, Inspect)
type Sku
    = Sku { vendor : String, code : UInt32 }


{-| Transparent record alias: Eq, Ord and Inspect come for free. -}
type alias Item =
    { sku : Sku
    , name : String
    , priceCents : Int64
    , weightKg : Float32
    }


type alias Stock =
    Dict Sku Int                    -- a custom type as a Dict key: Ord Sku


restock : Sku -> Int -> Stock -> Stock
restock sku count stock =
    Dict.update sku (\old -> Just (Maybe.withDefault 0 old + count)) stock


{-| Generic over any numeric type; the `0` is `fromInt 0` through the witness. -}
total : Num a => Array a -> a
total values =
    Array.foldl (+) 0 values


lowItems : Int -> Stock -> Array Sku
lowItems threshold stock =
    stock
        |> Dict.keepIf (\_ count -> count < threshold)
        |> Dict.keys


summary : Array Item -> String
summary items =
    let
        cents : Int64
        cents =
            total (Array.map .priceCents items)

        heaviest : Maybe Item
        heaviest =
            Array.sortBy .weightKg items |> Array.last
    in
    "value " ++ inspect cents ++ ", heaviest " ++ inspect (Maybe.map .sku heaviest)
    -- e.g. "value 1250000i64, heaviest Just (Sku { code = 7u32, vendor = \"acme\" })"
```

What a Gren programmer notices: `@derive`, `Num a =>`, the sized types, and
`inspect` in place of `Debug.toString`. What they don't see is also new:
`cents` can pass 2^53 correctly, `Dict Sku` needs no `comparable`, and the
rendered string is the same on every backend.

### 5.2 · A command-line program on `os` — *hypothetical (D72, P4, P5, D57)*

```gren
module Main exposing (main)

import Bytes
import Console
import Os.Env
import Os.File
import Os.Path exposing (Path)
import Task exposing (Task)


main : Task Never {}
main =
    run
        |> Task.onError (\err -> Console.writeErr (errorToString err))
        -- a chosen exit status would be Os.Env.exit; completing is exit 0


type Error
    = Usage
    | FileError Os.File.Error


errorToString : Error -> String
errorToString err =
    when err is
        Usage ->
            "usage: count FILE\n"

        FileError fileError ->
            fileError.operation ++ ": " ++ fileError.detail ++ "\n"


run : Task Error {}
run =
    Os.Env.arguments                                   -- name illustrative
        |> Task.andThen
            (\args ->
                when args is
                    [ file ] ->
                        Os.File.permission             -- the capability token (P4); name illustrative
                            |> Task.andThen (\perm -> countLines perm (Os.Path.fromString file))

                    _ ->
                        Task.fail Usage
            )


countLines : Os.File.Permission -> Path -> Task Error {}
countLines perm path =
    Task.bracket
        (Os.File.open perm path |> Task.mapError FileError)
        (\handle -> Os.File.close handle)              -- runs on success, failure, cancellation
        (\handle ->
            Os.File.readAll handle
                |> Task.mapError FileError
                |> Task.andThen
                    (\bytes ->
                        when Bytes.toString bytes is   -- UTF-8 on every target
                            Just text ->
                                Console.write (String.fromInt (Array.length (String.lines text)) ++ "\n")

                            Nothing ->
                                Console.write "not UTF-8\n"
                    )
        )
```

This is the same program on native at M3, on node, on the BEAM and on the JVM;
only the build's `runtime` changes. There is no `Cmd`, no `Init` and no
`defineProgram`. A failure has to be handled before `main`, because `main`'s
error type is `Never`.

### 5.3 · TEA as a library, on `Source` — *hypothetical (D35, D71)*

```gren
module Counter exposing (main)

import Browser                                        -- the rewritten browser package
import Html exposing (Html, button, div, text)
import Html.Events exposing (onClick)
import Task exposing (Task)


type Msg
    = Increment
    | Decrement


view : Int -> Html Msg
view count =
    div []
        [ button [ onClick Decrement ] [ text "-" ]
        , text (String.fromInt count)
        , button [ onClick Increment ] [ text "+" ]
        ]


update : Msg -> Int -> Int
update msg count =
    when msg is
        Increment ->
            count + 1

        Decrement ->
            count - 1


main : Task Never {}
main =
    Browser.sandbox { init = 0, view = view, update = update }
```

User code does not change shape. What changes is inside `Browser.sandbox`,
which is now ordinary Geng:

```gren
sandbox : { init : model, view : model -> Html msg, update : msg -> model -> model } -> Task Never {}
sandbox app =
    Task.bracket Source.new Source.close
        (\events ->
            let
                loop model =
                    Dom.render events (app.view model)       -- extern; handlers emit into `events`
                        |> Task.andThen (\_ -> Source.next events)
                        |> Task.andThen
                            (\next ->
                                when next is
                                    Just msg -> loop (app.update msg model)
                                    Nothing -> Task.succeed {}
                            )
            in
            loop app.init
        )
```

No `Router`, no `sendToSelf` and no compiler privilege: a mailbox and a loop,
which is all `Sub` ever was.

### 5.4 · A package with externs — *hypothetical (D42, D50, D60, D77, D173)*

```toml
# geng.toml
[package]
name    = "github.com/acme/hash"
version = "1.0.0"
license = "BSD-3-Clause"

[platform]
runtime = "any"          # target is derived: js + erlang + c + java externs → every backend

[modules]
exposed = ["Hash"]
```

```gren
module Hash exposing (sha256, nowMillis)

import Bytes exposing (Bytes)
import Task exposing (Task)
import Time


{-| Pure, and declared as such: greppable, and counted in the package interface. -}
@externPure(js,     "hash", "sha256")
@externPure(erlang, "hash", "sha256")
@externPure(c,      "acme_hash_sha256")
@externPure(java,   "Hash", "sha256")
sha256 : Bytes -> Bytes


{-| An effect, so a Task; implementations live in src/Ext/. -}
@extern(js,     "hash", "now")
@extern(erlang, "hash", "now")
@extern(c,      "acme_hash_now")
@extern(java,   "Hash", "now")
nowMillis : {} -> Task x Time.Posix
```

Drop the `erlang` lines and the package is still valid, but a BEAM build that
depends on it fails at resolution with a message naming the missing language.

### 5.5 · Structured concurrency — *`race` built; `scope` designed (D55, D56)*

```gren
fetchWithDeadline : Http.Permission -> Url -> Task FetchError Response
fetchWithDeadline perm url =
    Task.race (Http.get perm url)
        [ Time.sleep (Time.seconds 5) |> Task.andThen (\_ -> Task.fail Timeout) ]
        -- first to settle wins; the loser is cancelled and its brackets released
        -- before `race` answers


fetchAll : Http.Permission -> Array Url -> Task FetchError (Array Response)
fetchAll perm urls =
    Concurrency.scope                                 -- the concurrency package
        (\nursery ->
            urls
                |> Array.map (\url -> Concurrency.spawn nursery (fetchWithDeadline perm url) |> Task.mapError fromScopeClosed)
                |> Task.sequence
                |> Task.andThen (Task.sequence << Array.map Concurrency.await)
        )
        -- first failure cancels the siblings and fails the scope; nothing outlives it
```

### 5.6 · Erlang processes, from Geng — *hypothetical (D17, D55, D71, P3, §N9.6)*

Geng code on the BEAM reaches processes in two layers, and neither is syntax
(D17).

**Portable code starts fibers, and on the BEAM a fiber is a process.** There is
no unstructured `spawn` in the portable API (D55). The concurrency package's
nursery is the mechanism, and §N9.6 maps it straight onto the BEAM: `scope` is
`spawn_link` per child, plus monitors, plus a wait. A failing child cancels its
siblings and fails the scope. `Task.concurrent` and `Task.race` in `core` are
the fixed-child-set forms of the same thing.

```gren
fetchBoth : Http.Permission -> Task Error { a : Response, b : Response }
fetchBoth perm =
    Concurrency.scope
        (\nursery ->
            Task.map2 (\fa fb -> { a = fa, b = fb })
                (Concurrency.spawn nursery (Http.get perm urlA) |> Task.mapError fromScopeClosed)
                (Concurrency.spawn nursery (Http.get perm urlB) |> Task.mapError fromScopeClosed)
                |> Task.andThen
                    (\fibers ->
                        Task.map2 (\a b -> { a = a, b = b })
                            (Concurrency.await fibers.a)
                            (Concurrency.await fibers.b)
                    )
        )
```

The same program runs on node, native and the JVM. On the BEAM those fibers are
real Erlang processes, with real preemption and parallelism.

**Real OTP is an Erlang package behind the FFI.** P3 checked that everything
wanted for v1 — `spawn`, `link`, `monitor`, `gen_server`, `supervisor`,
`application` — is an ordinary `@extern(erlang, …)`:

```gren
module Otp.Worker exposing (Worker, Event(..), start, stop)

type Worker = Worker                -- abstract; an Erlang pid underneath

type Event
    = Tick
    | Reading { sensor : String, value : Float }


{-| Starts a linked Erlang process that emits into the given Source. -}
@extern(erlang, "geng_otp_worker", "start")
start : Source Event -> { intervalMs : Int } -> Task StartError Worker

@extern(erlang, "geng_otp_worker", "stop")
stop : Worker -> Task Never {}
```

```erlang
%% src/Ext/geng_otp_worker.erl, an ordinary Erlang module
start(Source, #{intervalMs := Ms}) ->
    {ok, spawn_link(fun() -> loop(Source, Ms) end)}.

loop(Source, Ms) ->
    receive stop -> ok
    after Ms ->
        geng:emit(Source, {reading, #{sensor => <<"t1">>, value => 21.5}}),
        loop(Source, Ms)
    end.
```

The Geng side reads the messages in an ordinary loop, with the worker's lifetime
held by a `bracket`:

```gren
monitor : Task Never {}
monitor =
    Task.bracket Source.new Source.close
        (\events ->
            Task.bracket (Otp.Worker.start events { intervalMs = 1000 } |> Task.onError handleStart)
                Otp.Worker.stop
                (\_ -> readLoop events)
        )
```

Four decisions make this work:

- **No marshalling (D32, D43).** A Geng record is an Erlang map with atom keys
  and a constructor is a tagged tuple, so `{reading, #{...}}` sent from Erlang
  simply is a Geng `Event`.
- **Checked on the way in (F3).** Generated code checks every emitted value
  against `Event`; a malformed term is a boundary crash, not a corrupt value.
- **`Source` on the BEAM is `make_ref()`.** `Source.next` is
  `receive {geng, Ref, X} -> X end` and `emit` is `!`. The tag is what lets an
  ordinary Erlang pattern do the selective receive.
- **Supervision is OTP's.** A package that wants a `gen_server` under a
  supervisor starts one through an extern, and OTP answers who supervises and
  what happens on a crash, the questions P3 inherited from `gren-beam`.

**Not answered yet**, and each will surface at M2:

1. **Exit signals.** When a linked Erlang process crashes, nothing says what the
   Geng fiber sees: a failed `Task`, a cancellation, or its own process dying.
   §N9.6 covers scopes mapping onto links, not foreign processes linked into a
   scope.
2. **Raw `spawn` in a `beam` package.** D55 forbids unstructured spawn in the
   *portable* API. Nothing stops a `beam` package from exposing
   `spawn : … -> Task x Pid`. A worker under an OTP supervisor is structured,
   just by OTP; a bare fire-and-forget spawn is not, and whether packages may
   offer one is undecided.
3. **Erlang calling back into Geng.** A Geng closure crosses as a `fun/N`, so
   Erlang can call a pure Geng function. If that function returns a `Task`, the
   Erlang side has no documented way to run it — and that is what a
   `gen_server` with callbacks written in Geng needs.
4. **Sending typed messages to a pid.** `Source` covers receiving. There is no
   `send : Pid msg -> msg -> Task x {}`, and §N8 leaves open whether the BEAM's
   and native's process APIs should be one API.
5. **Message cost.** Sending a large `Dict` is O(n) between BEAM processes and
   O(1) on native (§N2). The design says the divergence must be published; it
   is not yet.
6. **Distribution and hot code loading.** Distribution is "OTP's, through the
   FFI" (§N8), with no design work behind it. Hot code loading is not mentioned
   anywhere, and R1 makes it awkward: a reloaded module's specialized copies
   are compiled into its callers.

Questions 1, 3 and 4 decide whether a Geng `gen_server` is pleasant or painful to
write. They are M2's BEAM survey (`open-items.md`, "M2 — the BEAM survey"),
answered before the backend is designed rather than found in the middle of it.

## 6 · Where you might disagree

These are the places where the path depends on a judgement, not a
measurement. Each was taken deliberately, and each is worth a yes from you
before M2 builds on it.

1. **The M1b charter's remaining items.** This is the pre-M2 review's real
   question.
   - `geng protobuf` has to come before M2, because M2 reads Core through it.
   - `@extern` and `Source` are one mechanism (an extern emits into a
     `Source`). They can move together.
   - The package ports are the same "published packages don't build" problem
     as `core`'s test suite.
   - My proposal: protobuf, `@extern` with kernel removal, `Source` with `main`,
     and a `gren-lang/test` port before starting the BEAM backend. The three
     package ports and fdlibm can run beside M2.
   - *Agreed 2026-09-13.* The order is recorded in `open-items.md` as "M1b
     close-out — before M2", with D174's first step at its head.
2. **Accepted costs you will feel as a user:**
   - token threading on every runtime (P4);
   - no `exposing (..)` in imports, including `import Html exposing (..)`;
   - no user-defined operators;
   - `Int64` is slow on JS;
   - D157's "annotate a polymorphic numeric constant or it's monomorphic".
3. **Two parsers** (D86), the Haskell one and `compiler-common`'s, until
   self-hosting. `harness/fmt.py` catches disagreements, and it has caught
   real ones.
4. **Specialization written twice** (D41): 637 lines of Haskell to port to Geng
   at M2.
5. **The REPL.** D69 says there is none, but the inherited one is still built
   and gated. Either delete it or amend D69; carrying both is incoherent.
6. **The name.** The binary, the manifest and every error message said
   `gren`. *Decided 2026-09-13 as D174* (`packaging.md` K10, and §2.9 above):
   the command first, the manifest and package identity after `@extern`, the
   file extension with the manifest. The command was renamed the same day.
7. **Ordering after M2.** The plan is M3 native, M4 self-host, M5 WasmGC, then
   M6 JVM. Native before WasmGC follows SEED.md's priorities. If the browser
   matters more than native to you now, M5 could move ahead of M3; nothing
   technical forces the order.
8. **Processes on the BEAM** (§5.6). Portable code gets fibers, not `spawn`,
   and OTP comes through an Erlang package. If you expect to write Erlang-style
   code in Geng — pids, `send`, a `gen_server` whose callbacks are Geng — the
   six open questions in §5.6 are where that is won or lost, and the M2 survey
   should answer them first.
