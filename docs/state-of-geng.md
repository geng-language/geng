# Geng with M3 built

Written 2026-09-13 as a review, for the person who designed the language,
rewritten 2026-09-17 when M1b's close-out finished, brought up to date
2026-09-22 with M2's BEAM backend built, and **again 2026-10-20, with M3's
native backend built and closed out**. It assumes
Gren, the four platforms and the documents' history. What it adds is the whole
picture in one place: what Geng has become beside Gren, what is **built**
against what is only **designed**, and where the milestones stand.

Every claim here was checked against the tree at `8cd4a7fe`, the fork at
`759dd4fd` and `core` at `f7528d9` rather than taken from the documents' own
summaries; what was only read in a document says so. Where a document says one thing and the code says another, this
file says what the code says, and `warts.md` §6 lists the documents that
disagree.

The costs of all this — what runs slower on JavaScript than it did on Gren, and
what the next backends inherit — are in **`docs/warts.md`**, not here. What a
user of the native target must know is **`docs/user/native.md`**.

Status words, used throughout:

- **Built**: in the fork, exercised by the corpus or another gate.
- **Designed**: decided and written down, but no code yet.
- **Open**: not decided.

---

## 1 · What Geng is

Geng is Gren with its semantics made **portable**. Nearly everything about Gren
that was really "whatever JavaScript does" has been replaced with a
specification, so that one program means the same thing on JavaScript, the BEAM,
native code, WasmGC and, after those, the JVM (D173). Three of those five are
built: **the corpus runs on JavaScript, on the BEAM and natively**, held to one
expected output, and every case that diverges on one of them has its reason
written down in a `divergence.txt`.

The syntax is still Gren's. A Gren programmer reading Geng sees:

- one new declaration pair, `class` and `instance`;
- attributes: `@derive`, `@extern`, `@externPure` and `@capability`, and
  `@prim` and `@inline` inside `core` only (`@inline`: D545,
  `m3-bytes-access.md` §BA13);
- constraint arrows (`Eq a =>`) and the expression annotation `(e : T)`, which
  is how a literal is given a type other than its default (D358);
- source files named `.geng`, and a `geng.toml` in place of `gren.json`;

and otherwise the same language. The changes are underneath: `Int` is 32-bit,
`==` is a class method, `String` has no code units, a program is
`main : Task Never {}` with no `Cmd`, `Sub`, ports or effect managers, and a
package reaches its host through typed `@extern` declarations instead of kernel
JavaScript.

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
          built          built          built            M5             M6
```

The Erlang and C backends are themselves written in Geng
(`packages/beam-backend`, `packages/c-backend`), and each reads the serialized
Core a staged build writes: D1's waist carries a whole program to two backends
the Haskell fork does not contain. Native adds one pass of its own before C,
`mono`, which copies polymorphic code per shape (§3).

Core is n-ary, keeps every type and every pattern, has join points (D80), and
travels as a versioned protobuf with a canonical encoding profile (C10), so two
frontends can be held to **byte-identical Core**. That gate is how the
self-hosted frontend will be checked at M4. Core already has two readers: the
Haskell one, and `geng/core-wire`, a Geng program (§2.10). The oracle for
behaviour is a conformance corpus whose expected outputs are **written from the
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
- Hindley–Milner inference with optional annotations;
- `Task` as the type of an effect, with `andThen`, `map`, `onError`,
  `concurrent` and the rest.

### 2.2 · Numbers — **built**

| | Gren | Geng |
|---|---|---|
| `Int` | documented as 32-bit, a JS double in practice | **exactly 32-bit, wrapping** (D2) |
| wider or unsigned | none | `Int64`, `UInt32`, `UInt64` and `Float32`, each with its own module, and since D348 the four narrow ones — `Int8`, `UInt8`, `Int16`, `UInt16` — written in Geng over `Int` for binary protocols and the FFI |
| literals | `number`, resolved by unification | `42` defaults to `Int` and `1.5` to `Float`; another type is asked for with `(42 : Int64)`, or by the signature the literal lands under (D358). The suffixes `42i64` and `1.5f32` were built and then **deleted** (D359, 2026-09-19), since the annotation says the same thing in one syntax. An out-of-range literal is a compile error |
| `x // 0` | `Infinity` leaks into an `Int` | **`0`**. Arithmetic is total (D27), so `remainderBy 0 n == n`, shift counts clamp, and lossy conversions saturate |
| `Float` equality | IEEE: `nan /= nan` | **lawful** (D26): `nan == nan`, `-0.0 == 0.0`, NaN sorts last, so `Dict Float v` works |
| `number` | a hardcoded supertype | closed classes `Num`, `Integral`, `Fractional`, `Bits` |
| float printing | whatever `Number.toString` does | Geng's own Ryu port, identical on every backend; `String.fromFloat 123` is `"123.0"` |

`Time.Posix` is `Int64` milliseconds, and `Time.Duration` is built from `Int64`
(`Time.seconds : Int64 -> Duration`). The random generator is a documented PCG
over `UInt32`.

**Built 2026-09-21:** the fdlibm port for transcendentals (A9). `sin`, `pow` and
the other eight are Geng, and give the same bits on every backend
(`m2-fdlibm.md`, §3).

### 2.3 · Classes, equality and ordering — **built**

This is the biggest change to the language itself.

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
- **`Inbound` is supplied at every type by the compiler** (D419, D422). Its
  one method, `inbound : String -> Handle -> a`, is the check `ffi.md` F3
  generates for a type, reached through a constraint instead of from a
  declared extern type, so a term only Erlang could have supplied is checked
  at the type its caller asked for: `call : Inbound reply => … -> Task x
  reply`. Nobody writes an instance, and no `erlang` extern is constrained —
  the row answers an `Extern.Handle` and the Geng function around it carries
  the constraint.
- **`Outbound` is `Inbound` backwards** (D428), and is supplied at every type
  the same way. Its one method, `outbound : a -> Handle`, hands a value to
  Erlang in D367's shapes, which for a `Dict` or a `Set` means an Erlang map.
  It carries what a row that takes anything at all — a cast's message, a
  call's request, a `send` — has no declared type to convert from, so no value
  crosses in Geng's own representation.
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
single-line, record fields alphabetical, `nan` and `-0.0` spelled out, and a
value whose type is not the literal's default written as the annotation that
would produce it — `(1250000 : Int64)` — which is D360's `inspectAnnotation`,
the method `Inspect` gained when the suffix went. It is byte-identical across
backends by construction.
`Debug.log` is now `Inspect a => String -> a -> a` (D158) and is dev-only.

`Debug.todo` crashes with its module and line on every target (D335,
`accept/debug-todo`).

### 2.5 · Strings and `Char` — **built**

- **`String` is opaque with a codepoint API** (D8). The `*Units` family is gone,
  indexes are codepoint indexes, and `compare` is codepoint order, which differs
  from UTF-16 order for astral characters.
- **A `String` never holds a lone surrogate** (D209). Every door from JavaScript
  replaces one with U+FFFD.
- **`Char` is a codepoint**, a number and not a one- or two-unit string.
  `Char.fromCode` returns a `Maybe`.
- **Case mapping, `White_Space` and graphemes (UAX #29)** come from Geng's own
  tables at a pinned **Unicode 17.0.0** (D75, D161). `accept/graphemes` is
  generated from the published test file.
- **`String.Regex` has left `core`** (D165), and `geng/regex` does not exist
  yet.
- **Identifier letters** come from the same pinned database in both parsers.
  Module names are ASCII (D171).
- **`String` is Geng over the `str_` primitives** (D206–D211). They search and
  slice over an opaque `String.Offset` — a code-unit offset on JavaScript, a
  byte offset on a UTF-8 backend — so nothing is quadratic on either, and
  codepoint indexes appear only at the public API. Natively a string keeps
  its count once counted (D778), so on ASCII text an index is O(1); on other
  text it counts from the start, as `warts.md` N10 records.

### 2.6 · Effects — **built, except structured concurrency**

`Cmd`, `Sub`, `Platform`, ports, effect managers and `Init` are gone, from
`core`, `node`, the compiler, the wire schema and both Geng codecs
(`m1b-source.md` §SO12–§SO20). What replaced them:

- **`main : Task Never {}` is the only `main`** (D35, D72). Its error type
  must be `Never` or an unconstrained variable (D256). A program ends when
  `main` completes, after its output is flushed, and a crash exits 1 (D257); a
  `main` that can never complete says so and exits 1 (D263).
- **`port module` and `effect module` are refused** by both parsers, naming
  `@extern` and `Source` as what to use instead, and `port` is an ordinary
  name (D279, D280).
- **`Source msg`** (D71) is a pull-based mailbox that replaces `Sub`, built in
  `core` over the `source_` primitives (§SO11):

  ```gren
  Source.new   : Task x (Source msg)
  Source.next  : Source msg -> Task x (Maybe msg)
  Source.close : Source msg -> Task x {}
  ```

  A host emits into it and a `Task` loop reads it. The six subscription
  managers are now listeners that take the caller's `Source`, for example
  `Time.every : Float -> Source msg -> (Posix -> msg) -> Task x Timer` with
  `Time.cancel` (D260). A `Source` has one reader, which is not enforced
  (D245), and lasts as long as the tree that made it: on the BEAM it ends
  with the Erlang process running that tree, and a timer delivering into it
  stops (D430); before that if nothing can reach it (D567).
- **`Console`** is `core`'s: `write` and `writeErr : String -> Task x {}`,
  adding no newline and completing when the write has landed (D259).
- **`core` shrank.** `Crypto` and `Stream` are the packages
  `github.com/geng-language/crypto` and `…/stream` in `packages/`, unchanged
  (D281); `url` moved there too (D298). **`Process` stays in `core`**, with
  `spawn`, `kill` and `sleep`, until the concurrency package exists (D248).
- **Capabilities are opaque tokens minted only by the application** (P4, D258).
  A value under `@capability` may be referred to only by the application and
  its own package; anywhere else it is `CAPABILITY IN A DEPENDENCY`. `node`
  declares eight, among them `Node.getEnvironment` and
  `FileSystem.initialize : Task x Permission`.
- **Task semantics the scheduler now guarantees:** release runs on success,
  failure and cancellation; `concurrent` and `race` wait for their cancelled
  children's releases before answering (D107); a wait belongs to the process,
  so a cancelled task stops even when what it waited on cannot be cancelled
  (D286); `Task.sequence` splits in halves, taking 100,000 tasks from 20 s to
  38 ms, where stock's is quadratic (D287).
- **`Task.parallel` is the one call that costs what the backend can give**
  (D373, D398, built 2026-09-21). `concurrent` interleaves on one scheduler
  everywhere; `parallel` asks for real parallelism and gets it where the host
  has it — four CPU-bound children take 56 ms on the BEAM against 204 ms
  concurrently, and the same 204 ms on JavaScript, which has one thread.
  Natively the runtime has one thread too, and `parallel` is `concurrent`.
- **Order** (D790). The results of `concurrent`, `parallel` and `map2` are in
  the order the tasks were given, and the first failure to happen is the
  answer; the order the tasks run in, and between the effects of tasks that
  wait for nothing of each other's, is not specified, on one scheduler or
  across `parallel`'s processes. Each `Console.write` arrives whole. All of it
  is in `Task`'s and `Console`'s doc comments.

```gren
Task.bracket : Task x r -> (r -> Task Never {}) -> (r -> Task x a) -> Task x a
Task.finally : Task Never {} -> Task x a -> Task x a
Task.race    : Task x a -> Array (Task x a) -> Task x a
```

Designed, not built:

- **All concurrency is structured** (D55, D56). There is no portable `spawn`,
  only a nursery indexed by the error type, in a concurrency package that does
  not exist yet. Until it does, `Process.spawn` and `kill` are the interim
  (D248).
- **A monotonic clock.** P1 names it as one of `core`'s four mandatory
  effects; `core` has none (`warts.md` X9).

### 2.7 · The FFI — **built on JavaScript, the BEAM and native**

Kernel JavaScript and its splicer are replaced by typed declarations in Geng
source, with implementations in ordinary files per language (F1, D42, D77).
This is what `core`'s `Time.now` is today:

```gren
now : Task x Posix
now =
    nowWith millisToPosix


@extern(js, "Time", "now")
nowWith : (Int64 -> posix) -> Task x posix
```

```js
// src/Ext/Time.js — a plain script, not an ES module (D198)
function now(millisToPosix, succeed, fail) {
  succeed(millisToPosix(BigInt(Date.now())));
}
```

The rules as built (`m1b-extern.md` §H10–§H17, `ffi.md` F1–F3 as amended):

- **An `@extern` must return a `Task`.** `@externPure` is the greppable opt-in
  for a pure one.
- **Languages are `js`, `erlang` and `c`.** `js` and `erlang` name a module and
  a function, `c` one symbol, and a `js` module is a capitalized Geng module
  name whose file is `src/Ext/<Module>.js` (D198). One row per language.
- **Only JavaScript's own types cross on JS** (D192): numbers, `BigInt`,
  strings, booleans, `Uint8Array`, arrays of these, opaque handles
  (`Extern.Handle`, D199) and functions. A record or a custom type is built by
  a Geng function handed in, as `millisToPosix` is above, because `--optimize`
  renames fields and numbers tags. So F2's "marshalling is the identity" holds
  for scalars only on JS. A type variable crosses unchecked (D200), functions
  cross in argument position only (D201), `Bytes` crosses as a view (D202), and
  `{}` is refused as an argument (D203).
- **A task extern is `function(…args, succeed, fail)`**, which completes once
  and may return a cancel function (D193). An extern that takes a `Source` is
  handed an object with `emit` and `close`, and what it emits is checked like
  a returned value (§SO11.2).
- **Values coming in are checked** against the declared type by generated code
  (F3).
- **An extern may have a Geng body** (D222). A backend with a row for its
  language calls the implementation; any other backend compiles the body.
  `GENG_EXTERN_BODIES=1` compiles every body, which is the `geng-hs-bodies`
  harness target (D225). `Json.Value.parseWith`, JSON's JavaScript fast path,
  is the first user.
- **On the BEAM, what crosses is checked** against the declared type (D401),
  in D367's shapes; §5.6 has the rest.
- **Natively, a value crosses as its shape's C type** (`m3-native.md` §NA31):
  a type variable as a slot tagged with its shape (D515), a Geng value a row
  keeps as a `Handle` opened at its shape (D516), and a function with an
  adapter for the shapes its use calls it at (D757). A task row is D193 in C:
  its arguments and a wait, answered through `geng_succeed` or `geng_fail`,
  or `geng_succeed_giving_back` for an answer that took something a race's
  loser must give back (D1045).
  Below the shape a `c` row is trusted (D773). Its C is the package's
  `src/Ext/*.c`.
- **Core carries the externs**, in `Module.externs` (tag 15, D196).
- **The target is checked before any backend runs** (D320, Dnene263): a program
  is refused for anything its `main` reaches that does not work on its target, as
  `NOT AVAILABLE ON THIS TARGET`, with the path to it. An export that works on
  some of a package's targets says so with `@targets(…)` (`user/targets.md`).

**What is in the tree:** `core` has 11 `@extern`s, each with a `js`, an
`erlang` and a `c` row — `Console`'s two, `Time`'s now, here, every, cancel
and zone name, `Process.sleep` and `work`, `Random`'s entropy and
`Bytes.hostEndianness` — and 9 `@externPure`s, every one with a Geng body
(D338), which a backend with no row for it compiles. Their implementations are
`core`'s `src/Ext/`: 10 JavaScript files, 9 Erlang and 6 C, 1,019 lines.
Elsewhere: `node` 83 rows, `js` only; `crypto` 30 and `stream` 16, `js` only;
`url` 2 with Geng bodies; `beam` 30, `erlang` only; `os` 34, `c` only; `log`
3 in each language. So a native program cannot import `node`, `crypto` or
`stream`, and a JavaScript one cannot import `os`.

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
- **Both sides are compiler-known.** The compiler holds a table of primitives,
  named `<type>_<op>` (`i32_add`, `f64_eq`, `str_slice`, `arr_get`,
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
- **A primitive answers a sentinel, never a Geng constructor** (D206, D239,
  D254): `source_next` cannot answer a `Maybe`, and a helper a backend emits
  may not name one either.
- **Each backend implements the table.** `Generate.CoreJS` emits
  `(x + 1) | 0` at the call site; the C backend calls
  `geng_prim_i32_add(a, b)`, a `static inline` in the runtime's
  `geng_prim.h` (D490), named per shape where a primitive is called at more
  than one (D505).
- **Intrinsics are allowed.** A backend may replace any `core` function written
  in Geng with a native one, as long as the corpus cannot tell. The rule is
  switched off for the Unicode-table functions, where the host's tables are
  exactly the divergence. None has been added since D208 asked for one to be
  measured first.

Instance declarations sit on top of this as ordinary Geng: `instance Num Int`
binds `+` to `addInt`.

**Where it stands: every group is built, on all three backends.** The table
has **190** codes (`tests/Core/PrimSpec.hs`), of which 182 are live; 8 are
retired and keep their codes (`core.md` C13 keeps the running count, the last
four the `dict_` primitives of D582). `core` has **270** `@prim` declarations
naming 177 of them. The groups after the numeric ones were each
surveyed and decided before they were written: `str_` (D206–D211), `bytes_`
and `bt_` (D229–D235), `arr_` and `tr_` (D236–D243), `source_` (D252) and
`task_` (D282–D288).

Deleted with them: `String.js`, `Json.js`, `Bytes.js`, `Array.js`,
`Scheduler.js`, `Platform.js`, the kernel `Time.js` and `Process.js`, every
one of `node`'s kernel files, and then the last three, `Basics.js`, `Math.js`
(A9's port, D391–D395) and `Debug.js`. **No kernel file remains**: `Debug.log`
is the `debug_log` primitive, and what `core` asks of a host is its externs.

### 2.8 · Smaller rules

| rule | status |
|---|---|
| Source files are `.geng` (D301, D323, D325) | **built**; a `gren.json` project, which only stock builds, keeps `.gren` |
| Strict left-to-right evaluation of arguments, fields and array elements (S5) | designed; the JS backend already does it |
| No user-defined operators; `infix` leaves even `core` (S1) | designed; `Basics` still declares 19 `infix` lines. Only `core` may declare one (D305), so `url`'s `</>` and `<?>` became `slash` and `questionMark` |
| `import X exposing (..)` and `module X exposing (..)` forbidden, while `exposing (Type(..))` stays (D64, D65) | designed, not enforced; `core`'s sources hold 39 of them |
| A top-level recursive value binding (`x = x + 1`) is an error (S5) | inherited from Gren, which already refuses it as `CYCLIC DEFINITION`; no corpus case holds it |
| `Array` is flat and dense, with a transient `Array.Builder` (C7) | built over `arr_`/`tr_`; natively and on JavaScript a slice over a buffer that grows at either end (D703, D709), on the BEAM a tuple and past 64 elements a tree (D715); `Builder` has `get`, `set` and `length` since D753. What each costs is in its doc comment (`m3-cost.md`) and in `docs/user/performance.md` |
| New keywords only at major versions, with a migration tool (D61) | designed |
| No REPL (D69) | done: `geng repl` was deleted 2026-09-21 (D410), with its gate and its `Debug` walker |
| BSD-3-Clause (D67) | done; every manifest says so |

### 2.9 · Packaging — **built**

Close-out item 5 built all of `packaging.md` K7–K10 (`m1b-manifest.md`
§MF7–§MF10). A package's manifest, from `packages/url`:

```toml
[package]
name = "github.com/geng-language/url"
version = "6.0.0"
summary = "Create and parse URLs."
license = "BSD-3-Clause"
geng = "0.6.0 <= v < 0.7.0"

[platform]
runtime = "any"

[modules]
exposed = ["Url", "Url.Builder", "Url.Parser", "Url.Parser.Query"]
```

- **A package identifier is a URL path**, `host/path/to/package`. First-party
  packages are `github.com/geng-language/…`, an organization created for them
  (D289); Gilbert's own ports keep `github.com/gilramir/…` (D290). The
  identifier reaches the Core wire schema's `ModuleName` as one string (D295),
  and a JavaScript name through an injective escape (D296, D303).
- **`core` belongs to the toolchain.** It is found beside the front end or at
  `GENG_CORE`, and listing it as a dependency is `CORE IS NOT A DEPENDENCY`
  (D297, D307).
- **There is no registry** (D78). Packages are fetched from git, resolution is
  minimal version selection (D299, D310), and `geng.lock` pins roots and
  commits and decides nothing, so a warm build runs no git and a moved tag is
  refused (D311). The package cache is keyed by commit (D313).
- **`[sources]`** replaces where a package comes from: a local path, a URL
  prefix rewrite, a root, or `{ git, rev }` (D309). The tree builds its own
  packages only from paths, and each application commits a lock of them
  (D316).
- **`runtime`** is one of D24's hierarchy, or for a package an array of them
  (Dnene264)
  (`any ⊃ browser | node | beam | os ⊃ linux | darwin | windows | jvm ⊃ jdk |
  android | host`). A
  package may declare any of the twelve; an application only one the compiler
  builds for, which today is `any`, `browser`, `node`, `beam`, `os` and `host`
  (D319, D405, D500, D619), each with the targets it admits: `beam` the BEAM,
  `os` and `host` native. `linux`, `darwin` and `windows` are names with no
  runtime behind them. The JVM's three came on 2026-12-29, and an application
  may say `jdk`, which `geng make` builds as a JAR (`m6-jvm.md` §JV21), or `host`
  with the target `jvm`, a library Java calls (§JV28). Compatibility follows the hierarchy (`INCOMPATIBLE
  RUNTIME`). One application for several runtimes is decided (D519) and not
  built.
- **`target`** is derived from the `@extern` rows. A package may write `"any"`
  or exactly the derived set, so a package with `js` rows writes
  `["js", "wasm"]` (D318, D77); anything else is refused. An application's
  target is one string, `js` unless written, gated against every module the
  build refers to (D320), and a target with no backend is refused after that
  (D322).
- **`geng generate protobuf`** generates Geng code from `.proto` files (D52); §2.10.
- **Gren package compatibility ends at the fork** (D23). Gilbert's ports of
  `gren-lang/test`, `test-runner-node`, `gren-unit-node`, `gren-toml`,
  `gren-bignum` and `gren-civil-time` build on the fork and pass their suites
  at their stock counts, and `gren-argparse`'s library is ported (D290, D291,
  `m1b-test.md` §TS6).

**The rename (D174) is finished.** The command became `geng` on 2026-09-13; the
manifest, `core`'s identity, URL identifiers and `geng.lock` on 2026-09-16 and
17 (5b–5d); the `.geng` extension on 2026-09-17 (5e). The Haskell compiler's
internals keep their Gren names, because M4 retires them.

**Not built or not exercised:** nothing first-party is published, so
`geng init` cannot finish (§MF8.5); the resolver's `https://` and `ssh://`
paths and `geng package validate`, `bump` and `diff` are not held by any gate
(D300); how `core` ships in an install is open (D307).

### 2.10 · Protobuf — **built through M2's needs**

Protobuf matters to Geng twice: as a language feature SEED.md asks for, and as
the format Core itself travels in.

**For user programs** (`packaging.md` K5, D52, `m1b-protobuf.md`):

- **A compiler subcommand, `geng generate protobuf`**, not a `protoc` plugin or a
  separate tool. The name mangling is then part of the language's specification
  rather than one generator's convention. It lives in the Geng front end
  (D185).
- **One Geng module per `.proto` file.** Messages reference each other in both
  directions, Geng forbids import cycles, and `protoc` already forbids cycles
  between files, so the file is the unit that always works.
- **A specified mangling** (K5, D180–D182):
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
- **The codec is conforming, and `canonical` is the profile beside it** (D175).
  A generated decoder keeps unknown fields, as proto3 requires; `canonical`
  refuses unknown fields and unrecognized enum values and requires re-encoding
  to reproduce the input, which is what Core needs. Both answer where and why
  they refused, naming the rule (D187).
- **D2 removes half the old problem.** `int32`, `int64`, `uint32`, `uint64`,
  `fixed32` and `fixed64` become `Int`, `Int64`, `UInt32` and `UInt64`
  directly, with no library emulation of 64-bit integers.
- **Two packaging decisions exist for it.** A module may re-export what it
  imports, constructors included (D48), and a repository may publish several
  packages (D49).

**For Core** (`core.md` C10, D40, D88):

- **Core's wire format is a versioned `.proto`**, `schema/geng/core/v5.proto`,
  with a **canonical encoding profile**: ascending tags, minimal varints, and
  interned string and name tables in a content-defined order.
- **Built, three codecs held to one another:** the Haskell encoder and decoder,
  exercised on every corpus run by the `geng-hs-wire` target (D90); a second,
  independent codec in Python (`harness/wire.py`); and **`geng/core-wire`**, a
  Geng reader over the module `geng generate protobuf` generates from `v5.proto`, which
  reads a `.corepb` with its header, the canonical profile and every Core rule
  the Haskell decoder enforces (§Q19, D191). **M2 has a Geng reader of Core.**

**Built:** the runtime `geng/protobuf` (§Q13), the proto3 reader (§Q17, the
`harness/proto.py` gate) and the generator (§Q18), whose `v5.proto` module
round-trips every corpus module. **Not built, and not needed by M2:** user
schemas that `import` (refused, D186), `packed = false` and `allow_alias`
(refused, D188), and a conformance runner. **A Core AST in Geng is built**: it
is what `packages/beam-backend` reads, and `harness/wire.py` holds the Geng
codec and the Haskell one to C10's profile against each other.

## 3 · How the choices land on each platform

| | JS | BEAM | native (C) | WasmGC | JVM |
|---|---|---|---|---|---|
| `Int` | `number`, `\|0` (a third *faster* than float64) | masked integer (~1.5× on arithmetic-heavy code) | `int32_t` | `i32` | `int` |
| `Int64` | `BigInt` (2.2× on timestamp code, 20–30× in tight loops, D74) | masked integer | `int64_t` | `i64` | `long` |
| `Float` | `number` | `float()` or a `nan`/`infinity` atom (~2×, D25) | `double` | `f64` | `double` |
| `String` | engine UTF-16, codepoint compare; offsets are code units | UTF-8 binary; offsets are bytes | UTF-8, offsets bytes, its count kept once counted (D778) | — | UTF-16, as JS |
| record | object | **map** (D32) | a struct laid out by its fields' shapes, one copy per shape (D492, D501) | struct type | generated class |
| custom type | tagged object | tagged tuple | a struct per constructor, tag first; an enum if none has a field (D488, D522) | struct types | sealed interface |
| `Array` | JS array, or a slice over one (D709) | **tuple**, and past 64 elements a tree (D715) | a slice over a buffer with room at both ends (D703) | wasm array | Java array |
| inlining across modules | narrow: a call a `case` matches and decides, and `core`'s `@prim` wrappers (D792); a `let`'s block as statements (D793) | D442's inliner | D442's inliner, after `mono` | — | — |
| mutual tail calls | a local group is a loop (D479); none otherwise (V8) | native | a local group is a loop (D479); a top-level one D14's trampoline | native (Wasm 3.0) | trampoline |
| collector | host | host, per process | a copying nursery of Geng's own in front of **Boehm** (D5, D561) | host | host |
| `Task` scheduler | helpers the backend emits (§SO24) | `geng_rt`, one scheduler per process: a tree's fibers are green threads in the process that runs it, and `Task.parallel` is what spreads work across cores (D375) | §E18's scheduler in C on one thread, waiting in `ppoll` (D495, D527); `parallel` is `concurrent` | host JS | open |
| extern language | `js` (built) | `erlang` (built) | `c` (built: `src/Ext/*.c`) | `js` (D77) | `java` (designed; refused today) |
| what crosses an extern | JS's own types; records built by Geng functions (D192); nothing is checked (D200) | D367's shapes, **checked against the declared type** at every boundary (D401), with `Dict` and `Set` as Erlang maps both ways (D425, D428) | C types by shape, slots for a type variable, handles for a Geng value kept (D515, D516, D757); **trusted below the shape** (D773) | host objects | designed as identity, except `null` |
| stack exhaustion | `RangeError` | the process's own limit, which OTP grows | a 1 GiB stack and a guard: exit 1 and a message (D489) | exception handling | `StackOverflowError` |
| what a program is | a `node` script, or a bundle | an OTP application directory, `<output>.otp/`, and an escript, or a library OTP calls into (D399, D433) | an executable, or a shared library and a header (`runtime = "host"`, D619) | a module | a jar |

What each platform gives up for portability:

- **JS**: `BigInt` for `Int64`, `Char` as a number, codepoint-order compare,
  and Geng's own Unicode tables, float printer, JSON parser, `Array` and
  `Bytes` code instead of the engine's. `warts.md` §1–§3 has what each costs.
- **BEAM**: a mask after integer arithmetic and tagged floats. Records are maps,
  which is slower than tuples but is what OTP speaks. Measured since: float
  transcendentals cost 16–78× the host's, which is the representation and not
  the port (`m2-fdlibm.md` §FD3), and a value crossing from Erlang is walked
  by a generated check rather than believed.
- **Native** gives up three things, explained below: mandatory
  monomorphization, a conservative collector, and a trampoline for mutual
  recursion. Measured since: it is ahead of node on all seven whole programs
  `bench/memory` measures (`m3-memory.md` §MM12), and slower where a string's 48-byte header, UTF-8
  on non-ASCII text or a large array copy shows (`m3-closeout.md` §CL18,
  `docs/user/native.md`).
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
  actually happen, but the error has to exist. *It cannot happen now even
  where specialization does stop (below): native passes that witness.*

It was safe to require because D9 guaranteed the copying ends: Gren has no
polymorphic recursion and no higher-rank types, so the set of types a program
uses is finite. JS and the BEAM monomorphize by default too (R1), but for them
it is an optimization they could switch off. *D9 holds for a function, not for
an instance (D649, `m3-sweep.md`):
`type Nest a = Leaf a | Deeper (Nest (Array a))` derives an `Eq` that asks for
`Nest (Array a)`'s at every level down, which the type checker accepts. The
specializer stops where a binding grows and keeps the dictionary there, and
natively `Mono` copies that definition once per shape with its witness a
parameter (D763, `m3-closeout.md` §CL12): one generic path, used only where
the types do not close. `accept/nested-type-eq` holds it on every target.*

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
(A nested type's instance is the one exception, above, and the expected path
held: it is the only place native passes a dictionary.)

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

*Built 2026-10-08 (`m3-embed.md`, D619–D623): a `runtime = "host"` build's
exports are its one module's exposed values, and one with a type variable, a
`Task`, a `Source` or a `Process.Id` is refused by name, as `EXPORT DOES NOT
CROSS`.*

##### What was not built before M3

The specializer copied only definitions that carry **class
witnesses** (D126): it turns `sort : Ord a => …` into a copy at `Int`. It does
not copy a plain polymorphic function such as `Array.map` per element type.
That needs something to produce Core's type-application nodes (`ETyLam`,
`ETyApp`), which are in the grammar and the wire format but which no frontend
builds. JS does not need that kind of copying, so R1 records the gap and leaves
it. Native does need it, which makes it **M3 work** — and it is why the C spike
checked only monomorphic programs. It is a known gap rather than a doubt about
the design, but nothing built so far has exercised it.

*Built 2026-09-27 — `m3-native.md` §NA19, D491–D493, D498.* `Core.Pass.Mono`
does it without the two nodes, since every Core node carries its type, and it
copies per **shape** rather than per type (D492): `Array.map` at `Array Token`
and at `Array { name : String }` is one copy, since its code only moves the
elements, and the element's size and register class are all it depends on. A
variable nothing determines is `{}` (D493). It is native's pass only; the
corpus runs through it on node (`geng-hs-mono`) and natively with a flag that
refuses a reachable binding with a type variable left in it, and the
compiler's front end comes out 1.14× its bindings and 1.057× its bundle.

A shape is one of `I1`, `I2`, `I4`, `I8`, `F4`, `F8`, `U` for `{}`, or `P`
for every pointer, so `Int` is an `int32_t`, `Float` a `double`, and a record
or a constructor a struct behind a pointer laid out by its fields' shapes,
its members ordered to pad least (D501, D523), with a leading small field
packed into the tag's padding, so `Cons Int` is 16 bytes (D488). The backend
that reads it, `packages/c-backend`, is Geng (D491): `Geng.C.Low` makes every
representational decision, closures included, called eval/apply (D502), and
`Geng.C.Print` writes C, one translation unit beside a runtime of 5,004 lines
the compiler carries.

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

*What was built, 2026-09-27 to 10-20.* Boehm alone made the C backend
compiling itself 1.6 times node's time, three quarters of it collecting
(`m3-native.md` §NA32). Boehm is now compiled into every program from the
source the compiler carries (D644), tuned to collect at twice the live data,
with interior pointers off and marking serial (D488, D520, D521), and has
**a nursery of Geng's own in front of it** (D561–D566, `m3-memory.md`): an
inline bump allocator in 32 KB chunks whose survivors are copied into Boehm.
The stack is still scanned conservatively, so what a stack word points at is
pinned rather than moved, and the scheduler's structs are precise. With it
native is ahead of node on all seven memory programs, the backend compiling
itself in 0.79 s against node's 2.32 (§MM12). The seam held: the nursery went
behind `geng_alloc` without changing `Low`. What the conservative scan still
costs is in `docs/user/native.md`: a stale stack word keeps what it reaches
(`m3-remset.md` §RS13), and reference counting (D557) was measured and not
taken.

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

For comparison, **V8 does no tail calls**, so ten million mutually recursive
calls through top-level functions is a `RangeError` on JavaScript, while
natively they run on the trampoline in constant stack
(`harness/native/mutual-recursion`). A local group of mutual tail calls is a loop on every
backend since D479, a million deep (`accept/mutual-tail-deep`). The BEAM and
WasmGC have real tail calls, so they need nothing.

*Built: `Low` trampolines a top-level group whose members are functions with
one result shape. A non-tail recursion runs on a 1 GiB stack with a guard
(D489), ten million frames deep at the least.*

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
  A9 estimated 2–5× slower. **Measured on a prototype of `log`, it is 12.7× on
  JavaScript and 40× on the BEAM** (`m2-fdlibm.md` §FD3). Code that calls `sin`
  in a hot loop — graphics, physics, signal processing — will notice. Ordinary
  application code will not.
- **Why it is more than the estimate.** fdlibm reads a float's high 32 bits on
  most calls, and `Math.toBits` returns a `UInt64`, which is a `BigInt` on JS
  (D74). That is half of JavaScript's cost, and a primitive that reads the word
  directly would bring it to 5.8×. On the BEAM, every float operation Geng emits
  is a function call wrapped in a `try`, because Erlang cannot hold an infinity
  (A1), and fdlibm does about thirty of them per call.
- **No escape hatch.** A backend may not substitute the platform's `sin`,
  because the corpus *can* tell the difference. Offering a fast `Math` beside a
  strict one is what Java did and later undid (A9).

**Built 2026-09-21** (`m2-fdlibm.md` §FD10–§FD13). All ten are fdlibm 5.3 in
Geng, bit-identical to Java's `StrictMath` over about 900,000 inputs on
JavaScript and on the BEAM. They cost 1.0× to 5.6× the host on JavaScript and
16× to 78× on the BEAM. Natively, where every build passes
`-ffp-contract=off` so the bits stay the same (D490), they cost 0.9× to 4.2×
glibc's libm and are 4 to 9 times faster than node (`warts.md` §9.4). `Math.js` and `Basics.js` are deleted, and the kernel
splicer's last file is `Debug.js`.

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
- **M1b · the language and its close-out — done**, with the pre-M2 review and
  the warts pass it asked for (D332–D341, D351–D356) done before M2 started.

M1b's language work, built before 2026-09-13:

- classes, from end to end;
- D2's integer types and the arithmetic table (the literal suffixes it came
  with were replaced by `(e : T)` in M2's run-up, D358 and D359);
- D8 (strings, `Char`, Unicode 17);
- Ryu;
- `Task.bracket`, `finally` and `race`, with cancellation that waits;
- the `@prim` mechanism.

The close-out agreed at the 2026-09-13 review, all six items built in that
order:

| item | where | built |
|---|---|---|
| 1 · rename the command to `geng` | D174, K10 | 2026-09-13 |
| 2 · `geng generate protobuf`, `geng/protobuf`, `geng/core-wire` | D175–D191, `m1b-protobuf.md` §Q10–§Q19 | 2026-09-14 |
| 3 · `@extern`, and every `@prim` group | D192–D243, `m1b-extern.md`, `m1b-str-prim.md`, `m1b-bytes-prim.md`, `m1b-arr-prim.md`, `m1b-json.md` | 2026-09-15 |
| 4 · `Source`, `main : Task Never {}`, `Console`, `@capability`, `core`'s shrink | D244–D288, `m1b-source.md` | 2026-09-16 |
| 5 · `geng.toml`, URL identifiers, `geng.lock`, resolution, `runtime` and `target`, `.geng` | D289, D290, D295–D326, `m1b-manifest.md` | 2026-09-17 |
| 6 · `gren-lang/test` and `test-runner-node` ported; `core`'s own suite builds | D291–D294, D327, `m1b-test.md` | 2026-09-17 |

`core`'s own suite passes on the port, where stock ran 741 at the fork point,
and each of the ten differences is accounted for (`m1b-test.md` §TS7.1). It
found no defect in `core`. It was 731 then, 805 after §TS10 added 74 tests
for what the coverage survey found, and is **910** now, on node, the BEAM and
natively, which `harness/suites.py` holds it to.

- **M2 · the BEAM — done**, closed 2026-09-27. The backend and its interop
  half were built 2026-09-18 to 2026-09-22 (`m2-beam.md` and `m2-interop.md`),
  the top-tier BEAM target by 2026-09-26 (D440), and the pre-M3 gate's
  questions were answered by D479–D487. The last of those, D487, takes D442's
  inliner off JavaScript's default passes (`pre-m3-js.md` §JS12); D792 gave
  JavaScript a narrow one in its place (`m3-js-inline.md`).

M2's work, in the order it was built:

| piece | where | what it is |
|---|---|---|
| the driver seam | `m2-seam.md`, D378–D382 | a build stops at a stage and writes Core (`GENG_STAGE_WRITE`); a backend is a program that reads it |
| `Geng.Beam`, the backend | `m2-beam.md` §BM19, D383–D389 | **written in Geng**, in `packages/beam-backend`: Core to Erlang, `geng_prim` the primitive table, `geng_rt` the scheduler |
| the toolchain | §BM24, §BM25, D390, D396 | `geng make` and `geng run` on a `beam` project, `--erlc`/`--escript`, OTP 27.3.4.17 pinned |
| `-spec`s and `dialyzer` | §BM26, D386 | every emitted form carries its Core type, and the gate holds the two to each other |
| the shapes that cross | `ffi.md` F3, D367, D401 | a record is a map, a custom type a tagged tuple, an `Array` a tuple; what Erlang hands in is checked against the declared type |
| fdlibm | `m2-fdlibm.md`, D391–D395 | nine transcendentals in Geng, bit-for-bit with StrictMath on all seven targets |
| the `geng/beam` package | `m2-interop.md` §EI15–§EI17, §EI27.1, D406–D409, D429 | `Beam.Server`, `Beam.Worker`, `Beam.Process`, `Beam.Supervisor`: OTP callbacks, pids, monitors (into a `Source` or, D429, as a message to a server), names, timers, and supervision trees declared in Geng with dynamic children (D436) |
| a library build | §EI13, D399, D400 | a build with no `main` is an OTP application Erlang calls into, its roots the named modules' exposed values |
| OTP applications and releases | `m2-otp-app.md`, D432–D438 | every build is an OTP application with a computed `.app`; `geng release` makes a release with ERTS, a tarball, a start script, and an appup and relup that upgrade a running node |
| calling out | §EI23.6, D416, D422 | `Beam.Client.call`, `callWithin` and `cast`, with the reply checked at the caller's type |
| the boundary's classes | §EI23, §EI25, D419–D428 | `Inbound` and `Outbound`, supplied at every type, so nothing crosses unchecked or in Geng's own representation |

The BEAM is held by `harness/beam.py`, which is the eleventh gate: the Geng
linker against the compiler's own link on 137 of 138 programs, the primitive
table, every `-file` attribute, `dialyzer`, and 24 `corpus/interop` cases
driven by Erlang.

**The first program outside the corpus** is the `grid` job scheduler in
`~/prj/beam-experiment/geng`, ported to Geng beside its Erlang, Elixir and
Gleam implementations, and then **written a second time** on what its first
port asked for (§EI21, §EI24). It passes the experiment's five end-to-end
tests and its supervision experiments, and both ports are where D414–D428 come
from.

- **M3 · native C — done**, 2026-09-27 to 2026-10-20. Surveyed and decided
  the first day (`m3-native.md` §NA1–§NA17, D488–D497), built in §NA16's ten
  steps, then measured across sizes until what was quadratic was found
  (`m3-sweep.md`, `m3-scaling.md`), and closed out against the register
  (`m3-closeout.md`, D757–D790). M4 waits on it, and nothing in the register
  holds it now.

M3's work, in the order it was built:

| piece | where | what it is |
|---|---|---|
| `Mono` | `m3-native.md` §NA19, D491–D493, D498 | a Haskell pass, native's alone: every polymorphic definition copied per shape |
| the native target | §NA20, D499, D500 | `target = "native"`, `runtime = "os"`; `core`'s ten externs get `c` rows |
| `Geng.C`, the backend | §NA21, D501–D504 | **written in Geng**, `packages/c-backend`: `Low` decides every layout, `Print` writes C; the spike deleted |
| the kernel and the runtime | §NA22–§NA25, D505–D508 | the primitives as `static inline` C, §E18's scheduler in C, `geng make` builds an executable through clang |
| the toolchain | §NA26–§NA31, D509–D517 | `geng run`; `#line` and `--debug-info` for gdb, perf and gcov; `c` rows for a package's externs |
| Boehm tuned, and a nursery in front of it | §NA32–§NA38, `m3-memory.md`, D518–D523, D554–D566 | the self-compile from 1.6 times node's time to a third of it |
| `os` | `m3-os.md`, D526–D536, D546–D548 | `Os.Path`, `Env`, `File`, `Directory`, `Process`, `Error`; `poll` in the scheduler; every OS string readable as bytes |
| reading bytes | `m3-bytes-access.md`, D537–D553 | `Bytes.get` and `slice`; the Core reader on a cursor |
| updating in place | `m3-inplace.md`, `m3-fold.md`, D575–D584 | a `Dict` or `Set` threaded through a loop and kept by nothing else is updated in place, natively and on JavaScript |
| the scaling sweeps | `m3-sweep.md`, `m3-array.md`, `m3-scaling.md`, D585–D749 | one program shape at sizes growing 4× on every target; what grew too fast fixed, and `harness/scaling.py` holding the rest |
| the embedding | `m3-embed.md`, D615–D636, D639 | `runtime = "host"`: a shared library and a header, called from C, Go and Python |
| `Array` as a slice | `m3-pushlast.md`, D696–D724 | a push onto the last version in place, natively and on JavaScript; a tree on the BEAM |
| costs written down | `m3-cost.md`, D750–D756 | every `core` function's doc comment says what it costs on each target |
| the close-out | `m3-closeout.md`, D757–D790 | `Time.every` at an unboxed type; `url` natively; `geng test` natively; polymorphic recursion natively; the `os` pair; where native was slower than node; deep nesting in the C compiler; the formatter linear on deep input |

The native backend is held by three gates of its own beside `run.py`'s
`geng-c` and `geng-c-gc` targets: `harness/native.py` (the kernel's
primitives against JavaScript's, and twelve programs under clang, gcc and
UBSan), `harness/embed.py` (every pure accept case as a library, from C and
Go) and `harness/scaling.py`. Five ported suites run natively at their
node counts, `core`'s 910 tests among them (D759).

**What M3 found that nobody had asked** (`warts.md` §5.2): the C compiler is a
dependency with limits of its own, whose parser crashes on a deep expression
and whose optimizer is quadratic in a long `if` chain, so the backend cuts
both (D783, D784); a derived instance of a nested type is polymorphic
recursion, so native has one dictionary path after all (D649, D763); and
`Time.every` at an unboxed type answered a wrong value with no error, in
shipped `core`, until D757.

What is left, and where it may run:

| item | when |
|---|---|
| `geng/regex`, as a survey | registered |
| `gren-argparse`'s examples and suite | registered |
| the concurrency package (D55, D56), retiring `Process.spawn`/`kill` | not scheduled |
| the `browser` package, and TEA as a library over `Source` (D271) | registered, not scheduled |
| `protobuf` steps 7–8: user schemas with `import`, a conformance runner | registered |
| publishing a first-party package; `core` in an install (D307) | registered |
| one application for several runtimes (D519) | decided, not built |
| native's registered costs: a stale stack word's leak (§RS13), a large array copy, the minor collection over a deep stack (D737), Boehm compiled on every build | registered; `docs/user/native.md` carries them meanwhile |
| **M4 · refinement and dependent types, and the Haskell compiler's lifetime** — the Haskell front end stays through refinement types, whose checker is written in Geng over Core, and a difficult native application after them; the front end is ported to Geng after both (D797), which is why its costs are not worth fixing meanwhile (D761) | the refinement survey started: lowered Core carries what the checker reads, and the census (`m4-refine.md` §RF7, D798) found RT1 removing a third of 350 impossible branches and a crash in `Bytes.Decode` from a 32-bit wrap |
| **M5 · WasmGC**, **M6 · the JVM** | after M4, the JVM first (Dnene243) |
| **M7 · before the public release**: the `geng` command reviewed, the standard library reviewed as one large collection of packages, operating-system strings readable as bytes (D439), and each target's release notes, native's written (`docs/user/native.md`) | after M6, before Geng is public |

### 4.2 · The numbers

- **Decisions:** D1–D790. `docs/*.md` is about 93,000 lines, `docs/upstream/`
  another 9,179, and `docs/user/` two documents for people writing Geng.
- **This repository:** 739 commits at `8cd4a7fe`, all since 2026-09-04.
- **The corpus:** 207 accept, 81 reject and 33 `interop` cases, run across
  **twelve** harness targets — `stock-gren`, `geng-hs`, `geng-hs-nopasses`,
  `geng-hs-spec`, `geng-hs-mono`, `geng-hs-arraytr`, `geng-hs-wire`,
  `geng-hs-bodies`, `geng-hs-staged`, `geng-beam`, **`geng-c`** and
  **`geng-c-gc`** (the native one under `GENG_GC_STRESS`): **3,456
  case-runs**, of which 2,955 pass, 446 are skipped for a target that cannot
  reach the case, and **55 diverge**, every one recorded with its reason in
  one of 48 `divergence.txt`s; 30 of them are stock Gren's. `geng-c` passes 256
  of its 288, skips 31 for `stream`, `crypto`, `node` or a `js` extern, and
  diverges on one, `let-generalized-log`. The accept cases with `--optimize` on
  `geng-hs`, `geng-beam` and `geng-c` are 621 case-runs more, 4 recorded
  diverges. Beside it, `corpus/proto/` holds 8 accepted and 48 refused
  `.proto` files and `corpus/resolve/` 10 resolution cases.
- **Gates:** fourteen (§4.3); the thirteen a non-syntax change needs took
  3,716 s together on 2026-10-20.
- **Upstream reports:** 68 in `docs/upstream/`. 49 are filed, 2 were already
  open upstream, 5 are deliberately not filed, 1 is reviewed for you to file,
  and **11 wait for your review**.

### 4.3 · Tooling

The toolchain is the fork's `geng` backend plus its `app` front end, built with
`devbox run build` in `vendor/gren-lang/compiler`. The front end's `geng.toml`
takes the vendored `core`, `node`, `compiler-common`, `compiler-node`,
`gren-format-lib`, `gren-toml` and its two dependencies, and
`packages/beam-backend` and `packages/c-backend`, as `[sources]` paths — so a
vendored checkout sitting on the wrong branch silently builds the wrong thing.

| command | what it is |
|---|---|
| `geng make` | Geng compilation: Core, the passes, then JS; or Erlang compiled by `erlc` into an OTP application (`<output>.otp/`, D433) and an escript; or C compiled by clang into an executable at `-O2`, or a shared library and a header for `runtime = "host"` |
| `geng run` | make and run: `node` for the js target, the escript for beam, the executable for native (at `-O0`, D510) |
| `geng test` | a project's tests, through `test-runner-node`, `test-runner-beam` or `test-runner-os` by target (D759) |
| `geng release` | an OTP release with ERTS, a tarball, a start script, and appups (`m2-otp-app.md`) |
| `--debug-info` | native only: `-g`, and the C and the runtime's sources kept, for gdb, perf and gcov (D512) |
| `geng fmt [--check]` | canonical and zero-option (D62); keeps the author's flat-or-expanded choice |
| `geng generate protobuf` | reads proto3 and generates one Geng module per file |
| `geng docs` | a package's documentation |
| `geng init`, `geng package …` | project creation, and install, uninstall, outdated, validate, bump, diff |

**There is no `geng repl`.** It was the one inherited command, and D410 deleted
it on 2026-09-21: it evaluated by generating JavaScript and had no answer for a
second backend, its `Debug` walker was the last caller of a printer `inspect`
had replaced, and D69 had already said a REPL is not part of the language. So
`inspect` is the one printer, and there is no REPL on any target. Deliberately
not tooling yet: the migration tool (D61).

| gate | what it holds |
|---|---|
| `harness/run.py` | every corpus case on every target |
| `run.py --optimize` (`optimize`) | the accept cases built with `--optimize` on `geng-hs`, `geng-beam` and `geng-c` (D659) |
| `harness/core-golden.py` | the **pre-pass** Core every accept case emits, its link reachability and its dependency digests |
| `harness/fmt.py` | every source parses and formats idempotently, formatted source gives byte-identical Core, `geng fmt` reproduces the formatter's fixture pairs, and every tracked `.geng` outside `corpus/` is formatted |
| `harness/native.py` | the C kernel's primitives against JavaScript's, and twelve programs through the C backend under clang, gcc and UBSan (`m3-native.md` §NA21) |
| `harness/wire.py` | the Haskell codec held to C10 by an independent Python codec, and the generated Geng codec and `geng/core-wire` held to both |
| `harness/cache.py` | builds twice and demands the same bytes |
| `harness/proto.py` | `geng generate protobuf`'s reader and generator against `corpus/proto/` |
| `harness/resolve.py` | the resolver and `geng.lock` against `corpus/resolve/`, over a local git daemon |
| `harness/suites.py` | 38 suites: every ported package's own, held to its exact count (D327) and to the bindings the specializer gives up on in it (D356), five of them also on the BEAM (D459) and natively (D759) |
| `harness/beam.py` | the BEAM runtime and §E18's rules, the Geng linker against the compiler's own link, the primitive table, every `-file` attribute, `dialyzer` against the emitted `-spec`s, and `corpus/interop` |
| `harness/embed.py` | every pure accept case built as a `runtime = "host"` library and held to its output from C and Go hosts, threads, `fork` and `GENG_GC_STRESS` (`m3-embed.md` §EM19) |
| `harness/scaling.py` | every sweep probe's instructions, native bytes and the compiler's own bytes held to how they grow over three sizes, against a recorded list of the flags it must raise (`m3-scaling.md` §SG10, D726) |
| `harness/fmt-fuzz.py` | the formatter's own fuzzers over Geng's syntax, with the `gren-format` CLI the fork builds (§F18); run only for a syntax change |
| `harness/gates.py` | all of them at once, logs in `.harness-work/gates/`; `suites` alone first, because some suites measure wall-clock time |

`bench/` holds the measurements decisions cite — `sweep/`, `scaling/`,
`memory/`, `embed/`, `native-self/` and the language comparisons among them —
and `scripts/` the Unicode and Ryu table generators, the corpus generators
(`array-edges.py`, `json-test-suite.py`), vendoring, `upstream-drift.sh` and
`push.sh`.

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
  than an unused import.
- **It is written in Geng.** It is `gren-format`'s library
  (`gilramir/gren-format-lib`, a `geng.toml` package) over `compiler-common`'s
  parser, running in the compiler's front-end bundle. That makes it the second
  parser D86 accepts, and `harness/fmt.py` holds the two parsers to agreement
  over the corpus and every package the fork builds. The last known
  disagreement, a `when`'s branches and a call's arguments at their own column
  (`compiler-common#11`, `#14`), is fixed as D352 (`m1a-fmt.md` §F13).
- **Its fixtures are checked.** The library's own runner is still a stock-built
  program no gate runs, but `harness/fmt.py` reproduces all 371 of its fixture
  pairs with `geng fmt` (D325, D326), 385 of them now, and `harness/fmt-fuzz.py`
  runs the library's own fuzzers over Geng's syntax. `gren-format` stays a separate tool for
  stock Gren.
- **It is linear on deep input.** The sweep found it quadratic or worse on a
  deep `let`, a deep record and a long chain of comments; since M3's close-out
  it runs on the compiler's 1 GiB worker thread (D786) and formats them in
  linear time (D769–D771, D788, D789). Built natively it is about four times
  faster than on node on large real modules (`m3-closeout.md` §CL19.1), and
  level with node on a `let` 8,192 deep, where minor collections walk the
  deep stack (§CL30, D737).

Environment switches that matter: `GENG_BIN`, `GENG_HOME`, `GENG_CORE`,
`GENG_CORE_PASSES`, `GENG_WIRE=1`, `GENG_EXTERN_BODIES=1`,
`GENG_SPECIALIZE_STRICT=1`, `GENG_MONO_STRICT=1`, `GENG_STAGE_WRITE` (the
driver seam a backend reads, D382), `GENG_CC` and `GENG_CFLAGS` (the C
compiler and what it is given, D496), `GENG_ERLC` and `GENG_ESCRIPT`. (`GENG_DEP_ERRORS=1` was here too; since
Dnene178 a dependency's errors are always shown, and the variable is gone.) The dump hooks
(`GENG_DUMP_CORE`, `GENG_DUMP_LINK`, `GENG_DUMP_WIRE` and others) are for
debugging.

## 5 · What Geng code looks like

§5.1 and §5.2 compile and run in the fork today. The rest are **hypothetical** where
they say so, written against the designed APIs so you can judge them as code
rather than as decisions; where a name is real, it is the name in the tree.

### 5.1 · A pure module: classes, derivation, sized integers — *built; compiled and run*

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
    -- e.g. "value (1250000 : Int64), heaviest Just (Sku { code = (7 : UInt32), vendor = \"acme\" })"
```

What a Gren programmer notices: `@derive`, `Num a =>`, the sized types, and
`inspect` in place of `Debug.toString`. What they don't see is also new:
`cents` can pass 2^53 correctly, `Dict Sku` needs no `comparable`, and the
rendered string is the same on every backend. With a constructor helper and a
`Console.write` main added, the fork prints exactly the string in the comment.

### 5.2 · A command-line program on `os` — *built; compiled and run natively (D526–D536)*

An application with `runtime = "os"` and `target = "native"`, depending on
`github.com/geng-language/os`. `getEnvironment` and `initialize` are
`@capability` tasks, so only the application can call them (P4, D258).

```gren
module Main exposing (main)

import Bytes
import Console
import Os.Env
import Os.Error
import Os.File
import Os.Path
import Task exposing (Task)


main : Task Never {}
main =
    run
        |> Task.onError
            (\err ->
                Console.writeErr (errorToString err)
                    |> Task.andThen (\_ -> Os.Env.setExitCode 1)
            )


type Error
    = Usage
    | FileError Os.Error.Error


errorToString : Error -> String
errorToString err =
    when err is
        Usage ->
            "usage: count FILE\n"

        FileError fileError ->
            Os.Error.toString fileError ++ "\n"


run : Task Error {}
run =
    Os.Env.getEnvironment
        |> Task.andThen
            (\env ->
                when env.args is
                    [ file ] ->
                        Os.File.initialize
                            |> Task.andThen (\perm -> countLines perm (Os.Path.fromString file))

                    _ ->
                        Task.fail Usage
            )


countLines : Os.File.Permission -> Os.Path.Path -> Task Error {}
countLines perm path =
    Os.File.readFile perm path
        |> Task.mapError FileError
        |> Task.andThen
            (\bytes ->
                when Bytes.toString bytes is
                    Just text ->
                        Console.write (String.fromInt (Array.length (String.lines text)) ++ "\n")

                    Nothing ->
                        Console.write "not UTF-8\n"
            )
```

Built with `geng make Main --output=count`, it prints `65` for its own source,
`readFile nope: No such file or directory` and exit 1 for a missing file, and
the usage line and exit 1 with no argument. There is no `Cmd`, no `Init` and
no `defineProgram`, and a failure is handled before `main`, because `main`'s
error type is `Never`. `env.argsAsBytes` has the same arguments as the bytes
the program was given, for one that knows their encoding (D546).

What did not survive from the design's version of this program: `Os.File` has
whole-file calls (`readFile`), so a `Task.bracket` around an open handle is
needed only for a handle, and the exit status is `Os.Env.setExitCode`, set
before `main` completes. The same program on node uses `Node.getEnvironment`
and `FileSystem.initialize`; `os` has no `js` row, and one application for
both runtimes is D519, decided and not built.

### 5.3 · TEA as a library, on `Source` — *hypothetical (D35, D71, D271)*

`Source.new`, `next` and `close` are real, with these names and types; `Browser`,
`Html` and `Dom.render` are not, and TEA as a library is registered with the
browser package rather than scheduled.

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
which is all `Sub` ever was. `node`'s listeners are already this shape.

### 5.4 · A package with externs — *the shape built and run on all three backends, as `core`'s and `log`'s rows are; this package itself is illustrative*

```toml
# geng.toml
[package]
name    = "github.com/acme/hash"
version = "1.0.0"
summary = "SHA-256 and a clock, on every backend."
license = "BSD-3-Clause"
geng    = "0.6.0 <= v < 0.7.0"

[platform]
runtime = "any"
target  = "any"          # derived: js + erlang + c rows serve js, wasm, beam and native

[modules]
exposed = ["Hash"]
```

```gren
module Hash exposing (sha256, now)

import Bytes exposing (Bytes)
import Task exposing (Task)
import Time


{-| Pure, and declared as such, which is greppable. -}
@externPure(js,     "Hash", "sha256")
@externPure(erlang, "hash", "sha256")
@externPure(c,      "acme_hash_sha256")
sha256 : Bytes -> Bytes


{-| An effect, so a Task. A Posix cannot cross on JS (D192), so the
implementation is handed the function that builds one. -}
now : Task x Time.Posix
now =
    nowWith Time.millisToPosix


@extern(js,     "Hash", "now")
@extern(erlang, "hash", "now")
@extern(c,      "acme_hash_now")
nowWith : (Int64 -> posix) -> Task x posix
```

```js
// src/Ext/Hash.js — sha256 omitted
function now(millisToPosix, succeed, fail) {
  succeed(millisToPosix(BigInt(Date.now())));
}
```

Drop the `erlang` rows and `target = "any"` is refused: the manifest must
write exactly the derived set, here `["js", "native", "wasm"]` (D318). An
application built for `beam` whose `main` reaches `Hash`'s extern then fails
before any backend runs, as `NOT AVAILABLE ON THIS TARGET`, naming it and the
path to it (Dnene263). With all three rows, `geng make` builds it for `js`,
`beam` and `native`, each backend a Geng package the front end imports (D382),
and `NO BACKEND FOR THE TARGET` (D322) is what `wasm` alone still answers.
The implementations are `src/Ext/Hash.js`, `src/Ext/hash.erl` and a C file in
`src/Ext/`, and what crosses each is that backend's: JavaScript's own types
(D192), D367's shapes checked at the declared type (D401), and C types by
shape, a `Bytes` as a pointer to the runtime's `geng_bytes` (`m3-native.md` §NA31). A
native `nowWith` is handed `millisToPosix` with an adapter for its shapes
(D757). (`java` rows are refused as an unknown language until M6.)

### 5.5 · Structured concurrency — *`race` built; `scope` designed (D55, D56)*

```gren
fetchWithDeadline : HttpClient.Permission -> Url -> Task FetchError Response
fetchWithDeadline perm url =
    Task.race (fetch perm url)                        -- `fetch` illustrative, over node's HttpClient
        [ Process.sleep 5000 |> Task.andThen (\_ -> Task.fail Timeout) ]
        -- first to settle wins; the loser is cancelled and its brackets released
        -- before `race` answers


fetchAll : HttpClient.Permission -> Array Url -> Task FetchError (Array Response)
fetchAll perm urls =
    Concurrency.scope                                 -- the concurrency package; not built
        (\nursery ->
            urls
                |> Array.map (\url -> Concurrency.spawn nursery (fetchWithDeadline perm url) |> Task.mapError fromScopeClosed)
                |> Task.sequence
                |> Task.andThen (Task.sequence << Array.map Concurrency.await)
        )
        -- first failure cancels the siblings and fails the scope; nothing outlives it
```

### 5.6 · Erlang processes, from Geng — *the OTP half is built (D406–D428); the nursery is still designed (D55, D56)*

Geng code on the BEAM reaches processes in two layers, and neither is syntax
(D17).

**Portable code starts fibers, and on the BEAM a fiber is a process.** There is
no unstructured `spawn` in the portable API (D55). The concurrency package's
nursery is the mechanism, and §N9.6 maps it straight onto the BEAM: `scope` is
`spawn_link` per child, plus monitors, plus a wait. A failing child cancels its
siblings and fails the scope. `Task.concurrent` and `Task.race` in `core` are
the fixed-child-set forms of the same thing.

```gren
fetchBoth : HttpClient.Permission -> Task Error { a : Response, b : Response }
fetchBoth perm =
    Concurrency.scope
        (\nursery ->
            Task.map2 (\fa fb -> { a = fa, b = fb })
                (Concurrency.spawn nursery (fetch perm urlA) |> Task.mapError fromScopeClosed)
                (Concurrency.spawn nursery (fetch perm urlB) |> Task.mapError fromScopeClosed)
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

**Real OTP is a package, and it is built.** P3 checked that everything wanted
for v1 is an ordinary `@extern(erlang, …)`; `packages/beam` is that package
(`m2-interop.md` §EI15–§EI17, §EI23.6, D406–D428). It gives Geng the callee's
side of a `gen_server`, the caller's side, pids, monitors, registered names and
timers. A callback module is a Geng module, and OTP starts it from an ordinary
child specification:

```gren
module Counter exposing (State, init, handleCall, handleCast)

import Beam.Server as Server
import Task


type alias State =
    { count : Int }


init : { start : Int } -> Server.Init State
init config =
    Server.init (Task.succeed { count = config.start })


{-| A call replies, and may stop the server: the reply goes out first, and it
then exits `normal` (D415). -}
handleCall : Request -> Server.Call State Int
handleCall request =
    Server.callOrStop
        (\state ->
            when request is
                Bump ->
                    Task.succeed { next = Server.Continue { count = state.count + 1 }, reply = state.count + 1 }

                Finish ->
                    Task.succeed { next = Server.Stop, reply = state.count }
        )
```

```erlang
%% an ordinary Erlang child spec; the Geng module's atom is 'app@Counter'
#{id => counter, start => {geng_server, start_link, [{local, counter}, 'app@Counter', #{start => 0}]}}
```

Four things make that work, and each was a question this section used to leave
open:

- **The shapes are promised and checked** (D367, D401). A record is a map with
  atom keys, a custom type a tagged tuple with its constructor's first letter
  lowered, an `Array` a tuple — and **what Erlang hands in is checked against
  the declared type** before Geng sees it, so a wrong term is a boundary crash
  naming the callback, the term and what the type admits. D192's worry about
  identity marshalling was answered by checking rather than by builders.
- **Calling out is `Beam.Client`** (D416, D422): `call`, `callWithin` and
  `cast` over a `Pid`, with the reply checked at the type the caller declared,
  and the reply waited on by the scheduler running the tree, among its other
  messages, so the call blocks nothing (D375) and starts no process (D445,
  `m2-beam-toptier.md` §TT15.3).
- **Nothing crosses in Geng's own representation** (D425, D427, D428). A `Dict`
  or a `Set` is an Erlang map in both directions, at an extern's argument, a
  root's result, a `Task`'s value, a server's reply and a message — which is
  what `Inbound` and `Outbound` are for.
- **Supervision is OTP's, and Geng code cannot spawn** (D368). A Geng task is
  given a life of its own only as an OTP child — `Beam.Server`, `Beam.Worker`
  — or as a `Task.parallel` child, so its errors are handled before they reach
  a supervisor. Writing supervisors in Geng is tabled until a second program
  asks (§EI21.3).

What the design had wrong, and the survey and the ports corrected:

- **`Source` on the BEAM is a process of its own**, not a `make_ref()` (§BM5).
- **A message's O(n) copy is paid by portable code too**: every child of
  `Task.concurrent`, `race` and `map2` copies what it captures (§BM2). Gilbert
  chose green threads in one process, with `Task.parallel` (D373, D375) the one
  call that spreads work across cores and pays the copy — so "those fibers are
  real Erlang processes" above is true of `parallel`'s children, not of
  `concurrent`'s.
- **A defect in portable code** came out of the same survey: `Task.race` around
  `Source.next` could take an event and discard it, on JavaScript too
  (§BM5.1), fixed by a scheduler rule (D377, amended §EI21.9).

**Still not answered**, and not scheduled: distribution beyond what
`Beam.Process` reaches across two nodes (§EI20), hot code loading, which R1
makes awkward because a reloaded module's specialized copies are compiled into
its callers, and whether a `beam` package may expose a bare `spawn` at all
(`core`'s own `Process.spawn` is still there, D248).

## 6 · Where you might disagree

These are the places where the path depends on a judgement, not a
measurement. The first review's items are kept with what became of them.

1. **The M1b charter's remaining items.** *Agreed 2026-09-13 and done
   2026-09-17* (§4.1). Nothing on the close-out list is open; M2 starts after
   this review.
2. **Accepted costs you will feel as a user:**
   - capability tokens threaded on every runtime (P4), now built as
     `@capability` and `Permission`;
   - no `exposing (..)` in imports, including `import Html exposing (..)`
     (designed; not yet enforced);
   - no user-defined operators (designed; not yet enforced);
   - `Int64` is slow on JS;
   - D157's "annotate a polymorphic numeric constant or it's monomorphic";
   - **new since the first review:** the JavaScript backend is slower than
     Gren's in several measured places, of which `String.fromFloat` (about
     40× `Number::toString`) and sorting already-sorted input (5.85× the old
     kernel) are the largest. `warts.md` §1 lists them all with their numbers.
     *Since 2026-09-17 the first is decided and not built (D328, a
     shortest-digits primitive, 7× measured) and the second is fixed (D330,
     0.54× the kernel); `Int64`'s reason for staying a `BigInt` was re-measured
     and changed (D329).*
3. **Two parsers** (D86), the Haskell one and `compiler-common`'s, until
   self-hosting. `harness/fmt.py` catches disagreements, and it has caught
   real ones, most recently the declaration start of `compiler-common#25`
   (D326).
4. **Specialization written twice** (D41): 648 lines of Haskell to port to Geng
   at M4's self-hosting. M2 did not need it — the BEAM backend reads the Core
   the Haskell passes already produced — so this is still open, and the count
   has not been re-measured.
5. **The REPL.** D69 says there is none, but `geng repl` is still built and
   gated, and it is now the only reason `Debug.js`'s value walker exists.
   Either delete it or amend D69; carrying both is incoherent. *Decided
   2026-09-21, D410: delete it (`m2-interop.md` §EI18.5). Done the same day
   (§EI19).*
6. **The name.** *Decided 2026-09-13 as D174 and finished 2026-09-17*: the
   command, the manifest and package identity, and `.geng`.
7. **Ordering after M2.** The plan is M3 native, M4 self-host, M5 WasmGC, then
   M6 JVM, then **M7, the review before the public release** (D439, added
   2026-09-23): the command-line tool and the standard library, once every
   platform is done. Native before WasmGC follows SEED.md's priorities. If the browser
   matters more than native to you now, M5 could move ahead of M3; nothing
   technical forces the order. *M3 is done (2026-10-20). M4 became, on
   2026-10-09, refinement and dependent types and the Haskell compiler's
   lifetime, explored before WASM, and D761 says where the second is heading:
   a compiler written in Geng replaces the Haskell one at the end.*
8. **Processes on the BEAM** (§5.6). *The six questions were answered by the
   survey and then built* (`m2-beam.md`, `m2-interop.md`): a `gen_server`
   whose callbacks are Geng, pids, `send`, monitors, names, timers, calls and
   casts all exist, and D368 keeps `spawn` out of Geng's hands — a task is
   given a life of its own only as an OTP child. What is left to disagree with
   is narrower: portable code still gets fibers rather than processes
   (`concurrent` is green threads in one process, D375), supervisors are
   written in Erlang, and distribution and hot code loading have no design.
9. **What the JavaScript FFI decided for everyone.** D192–D203 were taken for
   JavaScript, and the BEAM answered the question they raised differently:
   *neither* identity nor builders, but **a generated check at the declared
   type** (D401), so a term that is not a value of the type is a boundary crash
   naming where it came in. That decision then grew a class each way —
   `Inbound` for what a row cannot describe coming in (D419–D422), `Outbound`
   for what it cannot describe going out (D428) — and D200's "a type variable
   is believed" survives only on JavaScript.
10. **Where the documents and the tree disagree** about `core`'s
    obligations to a new backend — `core` has two `@externPure`s where D73
    says none, and no monotonic clock where P1 names one (`warts.md` §6).
    Either the decisions are amended or `core` changes; M2's survey reads these
    documents. *Both amended 2026-09-18 (D338, D339); `warts.md` §6 has had a
    pass at each milestone since, the last on 2026-10-20.*
11. **2026-09-18: the gap review** (`warts.md` §8). Six things §4 and §5 did
    not have. X20 first asked you whether the BEAM backend is Haskell or Geng;
    D1 had already decided it, Geng reading the wire, and you confirmed it, so
    X20 became the driver's backend seam (`m2-seam.md`, D378–D382) and the
    backend is Geng. And D342: `Int8`, `UInt8`, `Int16` and `UInt16`, built as
    D348 and D349.

12. **New, 2026-09-22: what a second program is worth.** D414–D428 all come
    from one real program outside the corpus — the `grid` scheduler, ported to
    Geng and then written again on what the first port asked for (§EI21,
    §EI24). Six of its seven servers silently not being compiled, and a `Dict`
    that could not travel between two Geng processes, were both invisible to a
    corpus of cases written to exercise decisions. Whether the next milestone
    gets a program like that before its close-out, rather than after, is a
    judgement about how much of that to pay for again.

13. **New, 2026-10-20: what M3 decided that you might not have.**
    - *Native beating node is a goal, not a bar* (D758). Every place it does
      not hold is explained (`m3-closeout.md` §CL18) and the user-facing ones
      are in `docs/user/native.md`; none is fixed by a promise.
    - *One thread natively.* `Task.parallel` is `concurrent` there, so the
      BEAM is the one target where CPU-bound work spreads across cores. A
      multi-threaded native runtime would need the transient's owner check,
      a lock per descriptor for D790's whole writes, and a collector that
      stops more than one thread.
    - *The collector stays conservative.* The nursery in front of Boehm made
      native faster than node on every whole program measured, and reference
      counting was measured and not taken (D557). What a conservative stack
      scan keeps alive is bounded and registered (`m3-remset.md` §RS13).
    - *A `c` row is trusted below its shape* (D773), as C is, where the BEAM
      checks every term against its type (D401).
    - *What `core` promises about order* (D790): results by position, the
      first failure, whole writes, and nothing between tasks that do not wait
      for each other. Promising whole writes is new; the other three were
      what every backend already did, now said where a programmer reads.
