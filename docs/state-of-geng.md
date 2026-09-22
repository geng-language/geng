# Geng at the M1b/M2 boundary

Written 2026-09-13 as a review, for the person who designed the language, and
**rewritten 2026-09-17 when M1b's close-out finished**, as the whole-picture
status the final pre-M2 review reads (`open-items.md`, "M1b close-out — before
M2"). It assumes Gren, the four platforms and the documents' history. What it
adds is the whole picture in one place: what Geng has become beside Gren, what
is **built** against what is only **designed**, and what M2 starts from.

Every claim here was checked against the tree at `93feddf` (the fork's
`geng` branches as of the same day) rather than taken from the documents' own
summaries. Where a document says one thing and the code says another, this
file says what the code says, and `warts.md` §6 lists the documents that
disagree.

The costs of all this — what runs slower on JavaScript than it did on Gren, and
what the next backends inherit — are in **`docs/warts.md`**, not here.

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

The syntax is still Gren's. A Gren programmer reading Geng sees:

- one new declaration pair, `class` and `instance`;
- attributes: `@derive`, `@extern`, `@externPure` and `@capability`, and
  `@prim` inside `core` only;
- constraint arrows (`Eq a =>`) and suffixed literals (`42i64`);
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
          built           M2              M3             M5             M6
```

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
| wider or unsigned | none | `Int64`, `UInt32`, `UInt64`, `Float32`, each with its own module |
| literals | `number`, resolved by unification | `42` defaults to `Int` and `1.5` to `Float`. `42i64`, `42u32`, `42u64` and `1.5f32` are monomorphic. An out-of-range literal is a compile error |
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

`Debug.todo` is a registered fork regression: it answers a closure rather than
crashing (`warts.md` X16).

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
  codepoint indexes appear only at the public API.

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
  (D245).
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

### 2.7 · The FFI — **built on JavaScript**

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
- **Core carries the externs**, in `Module.externs` (tag 15, D196).
- **The target is checked before any backend runs** (D320): a build refuses
  every module it refers to whose externs do not serve its target, as
  `EXTERNS DO NOT SERVE THE TARGET`, naming the declarations.

**What is in the tree:** `core` has 10 `@extern`s and 2 `@externPure`s, all
`js`: `Console.write`/`writeErr`, `Time`'s now, here, every, cancel and zone
name, `Process.sleep`, `Random`'s entropy, `Bytes.hostEndianness`, and the two
pure ones with Geng bodies (`Json.Value.parseWith`, `Bytes.Decode.guard`).
`node` has 83, `packages/crypto` 30, `stream` 16 and `url` 2. **No declaration
in any package has a row in a language other than `js`.**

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
  `(x + 1) | 0` at the call site; the C spike emits `geng_prim_i32_add(a, b)`.
- **Intrinsics are allowed.** A backend may replace any `core` function written
  in Geng with a native one, as long as the corpus cannot tell. The rule is
  switched off for the Unicode-table functions, where the host's tables are
  exactly the divergence. None has been added since D208 asked for one to be
  measured first.

Instance declarations sit on top of this as ordinary Geng: `instance Num Int`
binds `+` to `addInt`.

**Where it stands: every group is built.** The table has **170** codes
(`tests/Core/PrimSpec.hs`), of which 162 are live and typed; 7 are retired and
keep their codes, and `debug_log` has no type. `core` has **205** `@prim`
declarations naming 152 of them. The groups after the numeric ones were each
surveyed and decided before they were written: `str_` (D206–D211), `bytes_`
and `bt_` (D229–D235), `arr_` and `tr_` (D236–D243), `source_` (D252) and
`task_` (D282–D288).

Deleted with them: `String.js`, `Json.js`, `Bytes.js`, `Array.js`,
`Scheduler.js`, `Platform.js`, the kernel `Time.js` and `Process.js`, and every
one of `node`'s kernel files. **Three kernel files remain, all in `core`**:
`Basics.js`, `Debug.js` and `Math.js`, 290 lines. `Utils.js` went with D333 and
`Bitwise.js` with D345, and D344 took the constants, `sqrt`, `toFloat` and the
four booleans out, so what `core`'s Geng reaches is `pow`, the nine
transcendentals A9 ports, and `Debug.log` (`warts.md` X21). The splicer
(`Gren/Kernel.hs`) waits on fdlibm for `Math.js`.

### 2.8 · Smaller rules

| rule | status |
|---|---|
| Source files are `.geng` (D301, D323, D325) | **built**; a `gren.json` project, which only stock builds, keeps `.gren` |
| Strict left-to-right evaluation of arguments, fields and array elements (S5) | designed; the JS backend already does it |
| No user-defined operators; `infix` leaves even `core` (S1) | designed; `Basics` still declares 19 `infix` lines. Only `core` may declare one (D305), so `url`'s `</>` and `<?>` became `slash` and `questionMark` |
| `import X exposing (..)` and `module X exposing (..)` forbidden, while `exposing (Type(..))` stays (D64, D65) | designed; `core` has 22 such imports |
| A top-level recursive value binding (`x = x + 1`) is an error (S5) | inherited from Gren, which already refuses it as `CYCLIC DEFINITION`; no corpus case holds it |
| `Array` is flat and dense, with a transient `Array.Builder` (C7) | built over `arr_`/`tr_`; `Builder` still has no `set`/`get`, which wait (D240) |
| New keywords only at major versions, with a migration tool (D61) | designed |
| No REPL (D69) | the inherited REPL still exists as `geng repl`, and `harness/repl.py` gates it (§6) |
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
- **`runtime`** is one of D24's hierarchy
  (`any ⊃ browser | node | beam | os ⊃ linux | darwin | windows | host`). A
  package may declare any of the nine; an application only one the compiler
  builds for, which today is `any`, `browser` or `node` (D319). Compatibility
  follows the hierarchy (`INCOMPATIBLE RUNTIME`).
- **`target`** is derived from the `@extern` rows. A package may write `"any"`
  or exactly the derived set, so a package with `js` rows writes
  `["js", "wasm"]` (D318, D77); anything else is refused. An application's
  target is one string, `js` unless written, gated against every module the
  build refers to (D320), and a target with no backend is refused after that
  (D322).
- **`geng protobuf`** generates Geng code from `.proto` files (D52); §2.10.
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

- **A compiler subcommand, `geng protobuf`**, not a `protoc` plugin or a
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
  Geng reader over the module `geng protobuf` generates from `v5.proto`, which
  reads a `.corepb` with its header, the canonical profile and every Core rule
  the Haskell decoder enforces (§Q19, D191). **M2 has a Geng reader of Core.**

**Built:** the runtime `geng/protobuf` (§Q13), the proto3 reader (§Q17, the
`harness/proto.py` gate) and the generator (§Q18), whose `v5.proto` module
round-trips every corpus module. **Not built, and not needed by M2:** user
schemas that `import` (refused, D186), `packed = false` and `allow_alias`
(refused, D188), and a conformance runner. A Core AST in Geng is M2's.

## 3 · How the choices land on each platform

| | JS | BEAM | native (C) | WasmGC | JVM |
|---|---|---|---|---|---|
| `Int` | `number`, `\|0` (a third *faster* than float64) | masked integer (~1.5× on arithmetic-heavy code) | `int32_t` | `i32` | `int` |
| `Int64` | `BigInt` (2.2× on timestamp code, 20–30× in tight loops, D74) | masked integer | `int64_t` | `i64` | `long` |
| `Float` | `number` | `float()` or a `nan`/`infinity` atom (~2×, D25) | `double` | `f64` | `double` |
| `String` | engine UTF-16, codepoint compare; offsets are code units | UTF-8 binary; offsets are bytes | UTF-8 | — | UTF-16, as JS |
| record | object | **map** (D32) | monomorphized struct | struct type | generated class |
| custom type | tagged object | tagged tuple | tagged union | struct types | sealed interface |
| `Array` | JS array | **tuple**; transient O(log n) | flat block | wasm array | Java array |
| mutual tail calls | none (V8) | native | trampoline (D14) | native (Wasm 3.0) | trampoline |
| collector | host | host, per process | **Boehm** (D5) | host | host |
| `Task` scheduler | helpers the backend emits (§SO24) | processes, under OTP | one-thread interpreter at M3 (D18) | host JS | open |
| extern language | `js` (built) | `erlang` (accepted by the parser; no backend) | `c` (same) | `js` (D77) | `java` (designed; refused today) |
| what crosses an extern | JS's own types; records built by Geng functions (D192) | designed as identity (F2) | handles | host objects | designed as identity, except `null` |
| stack exhaustion | `RangeError` | — | guard page and handler (D19) | exception handling | `StackOverflowError` |

What each platform gives up for portability:

- **JS**: `BigInt` for `Int64`, `Char` as a number, codepoint-order compare,
  and Geng's own Unicode tables, float printer, JSON parser, `Array` and
  `Bytes` code instead of the engine's. `warts.md` §1–§3 has what each costs.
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
16× to 78× on the BEAM. `Math.js` and `Basics.js` are deleted, and the kernel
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
- **M1b · the language and its close-out — done**, pending the final pre-M2
  review.

M1b's language work, built before 2026-09-13:

- classes, from end to end;
- D2's integer types, suffixes and the arithmetic table;
- D8 (strings, `Char`, Unicode 17);
- Ryu;
- `Task.bracket`, `finally` and `race`, with cancellation that waits;
- the `@prim` mechanism.

The close-out agreed at the 2026-09-13 review, all six items built in that
order:

| item | where | built |
|---|---|---|
| 1 · rename the command to `geng` | D174, K10 | 2026-09-13 |
| 2 · `geng protobuf`, `geng/protobuf`, `geng/core-wire` | D175–D191, `m1b-protobuf.md` §Q10–§Q19 | 2026-09-14 |
| 3 · `@extern`, and every `@prim` group | D192–D243, `m1b-extern.md`, `m1b-str-prim.md`, `m1b-bytes-prim.md`, `m1b-arr-prim.md`, `m1b-json.md` | 2026-09-15 |
| 4 · `Source`, `main : Task Never {}`, `Console`, `@capability`, `core`'s shrink | D244–D288, `m1b-source.md` | 2026-09-16 |
| 5 · `geng.toml`, URL identifiers, `geng.lock`, resolution, `runtime` and `target`, `.geng` | D289, D290, D295–D326, `m1b-manifest.md` | 2026-09-17 |
| 6 · `gren-lang/test` and `test-runner-node` ported; `core`'s own suite builds | D291–D294, D327, `m1b-test.md` | 2026-09-17 |

`core`'s own suite passes 731 on the port, where stock ran 741 at the fork
point, and each of the ten is accounted for (`m1b-test.md` §TS7.1). The suite
found no defect in `core`.

What is left, and where it may run:

| item | when |
|---|---|
| **The final pre-M2 review** | before M2; this document is its input |
| **the pre-M2 gap review's items** (`open-items.md` "Pre-M2 gap review", `warts.md` §8) | before the BEAM backend's primitive table |
| ~~**narrow integer types**, D342 (`arithmetic.md` A12)~~ | built 2026-09-18 as D348 and D349 (`m1b-narrow-int.md` §NI8, §NI9) |
| ~~fdlibm (A9)~~ — built 2026-09-21; the splicer now waits only on `Debug.js` (X21) | beside M2 |
| `gren-argparse`'s examples and suite | beside M2 |
| `geng/regex`, as a survey | beside M2 |
| the concurrency package (D55, D56), retiring `Process.spawn`/`kill` | not scheduled |
| the `browser` package, and TEA as a library over `Source` (D271) | registered, not scheduled |
| `protobuf` steps 7–8: user schemas with `import`, a conformance runner | registered, not needed by M2 |
| publishing a first-party package; `core` in an install (D307) | registered |

The **`browser` package is not vendored at all**. `node` has been rewritten:
every effect is an `@extern`, its kernel files are gone, its managers are
listeners over `Source` or tasks, `Node.defineProgram` is deleted (D271), and
`Sqlite` was removed until upstream releases it (D284).

### 4.2 · The numbers

- **Decisions:** D1–D330. `docs/*.md` is 42,409 lines, and `docs/upstream/`
  another 5,516.
- **This repository:** 322 commits at `93feddf`, all since 2026-09-04; 104 of
  them since the first version of this document.
- **The corpus:** 113 accept and 48 reject cases, run across six harness
  targets (`stock-gren`, `geng-hs`, `geng-hs-nopasses`, `geng-hs-spec`,
  `geng-hs-wire`, `geng-hs-bodies`): **966 case-runs**. Beside it,
  `corpus/proto/` holds 4 accepted and 24 refused `.proto` files,
  `corpus/resolve/` 10 resolution cases, and `harness/repl/` 5 sessions. Every
  target is JavaScript. There is no second backend until M2.
- **Gates:** ten (§4.3). `cabal test` is 391 passing, 0 failing.
- **Upstream reports:** 46 in `docs/upstream/`. 21 are filed, 2 were already
  open upstream, 1 is deliberately not filed, and **22 wait for your review**.

### 4.3 · Tooling

The toolchain is the fork's `geng` backend plus its `app` front end, built with
`devbox run build` in `vendor/gren-lang/compiler`. The front end's `geng.toml`
takes the vendored `node`, `compiler-common`, `compiler-node`,
`gren-format-lib`, `gren-toml`, `gren-bignum`, `gren-civil-time` and
`packages/stream` and `url` as `[sources]` paths; `core` comes from beside the
front end or `GENG_CORE`.

| command | what it is |
|---|---|
| `geng make` | Geng compilation: Core, three passes, then JS or a BEAM program |
| `geng run` | make and run: `node` for the js target, the escript for beam |
| `geng fmt [--check]` | canonical and zero-option (D62); keeps the author's flat-or-expanded choice |
| `geng protobuf` | reads proto3 and generates one Geng module per file |
| `geng init`, `geng package …` | project creation, and install, uninstall, outdated, validate, bump, diff |
| `geng repl` | the inherited REPL (§6) |

There is **no `geng test`**: a suite is a task-main application on the ported
`test-runner-node`. Deliberately not tooling yet: `geng test` itself (whose
discovery convention D65 obliges it to define), and the migration tool (D61).

| gate | what it holds |
|---|---|
| `harness/run.py` | every corpus case on every target, also with `--optimize` |
| `harness/core-golden.py` | the **pre-pass** Core every accept case emits, its link reachability and its dependency digests |
| `harness/repl.py` | the inherited REPL, differentially |
| `harness/fmt.py` | every source parses and formats idempotently, formatted source gives byte-identical Core, and `geng fmt` reproduces all 371 of the formatter's fixture pairs |
| `harness/spike.py` | the Core → C spike and its generated finding |
| `harness/wire.py` | the Haskell codec held to C10 by an independent Python codec, and the generated Geng codec and `geng/core-wire` held to both |
| `harness/cache.py` | builds twice and demands the same bytes |
| `harness/proto.py` | `geng protobuf`'s reader and generator against `corpus/proto/` |
| `harness/resolve.py` | the resolver and `geng.lock` against `corpus/resolve/`, over a local git daemon |
| `harness/suites.py` | every ported package's own suite, held to its exact count (D327) |
| `harness/gates.py` | all ten at once, logs in `.harness-work/gates/` |

`bench/` holds the measurements decisions cite, and `scripts/` the Unicode and
Ryu table generators, the corpus generators (`array-edges.py`,
`json-test-suite.py`), vendoring, `upstream-drift.sh` and `push.sh`.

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
  pairs with `geng fmt` (D325, D326). `gren-format` stays a separate tool for
  stock Gren.

Environment switches that matter: `GENG_BIN`, `GENG_HOME`, `GENG_CORE`,
`GENG_CORE_PASSES`, `GENG_WIRE=1`, `GENG_EXTERN_BODIES=1`,
`GENG_SPECIALIZE_STRICT=1` and `GENG_DEP_ERRORS=1`. The dump hooks
(`GENG_DUMP_CORE`, `GENG_DUMP_LINK`, `GENG_DUMP_WIRE` and others) are for
debugging.

## 5 · What Geng code looks like

§5.1 compiles and runs in the fork today. The rest are **hypothetical** where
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
    -- e.g. "value 1250000i64, heaviest Just (Sku { code = 7u32, vendor = \"acme\" })"
```

What a Gren programmer notices: `@derive`, `Num a =>`, the sized types, and
`inspect` in place of `Debug.toString`. What they don't see is also new:
`cents` can pass 2^53 correctly, `Dict Sku` needs no `comparable`, and the
rendered string is the same on every backend. With a constructor helper and a
`Console.write` main added, the fork prints exactly the string in the comment.

### 5.2 · A command-line program on `os` — *hypothetical (D72, P4, P5, D57)*

`Console`, `Task.bracket`, `Bytes.toString` and the shape of `main` are real;
`Os.*` does not exist, and no application can build for `runtime = "os"` yet
(D319). On node today the same program takes `Node.getEnvironment` for its
arguments and `FileSystem.initialize` for its permission, both `@capability`
tasks.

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
                        Os.File.initialize             -- a @capability, as node's is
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
`defineProgram` — which is now true on node as well. A failure has to be
handled before `main`, because `main`'s error type is `Never`.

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

### 5.4 · A package with externs — *built syntax, compiled and run on JS; the `erlang` and `c` rows have no backend*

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
application built for `beam` that refers to `Hash` then fails before any
backend runs, as `EXTERNS DO NOT SERVE THE TARGET`, naming the module and its
declarations (D320). A build for `beam` gets past that step now — `geng make`
and `geng run` both build one, the backend being a Geng package the front end
imports (D382, `m2-beam.md` §BM23–§BM25) — and `NO BACKEND FOR THE TARGET`
(D322) is what the `c` and `wasm` targets still answer. What an `erlang` or `c` implementation
file looks like, and what crosses it, is not designed yet (`warts.md` X7).
(`java` rows are refused as an unknown language until M6.) The module above,
with `sha256`'s implementation added and used from an application, compiles
and runs on the fork today; the manifest's `target` rule is D318's as written,
not run.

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

**Real OTP is an Erlang package behind the FFI.** P3 checked that everything
wanted for v1 — `spawn`, `link`, `monitor`, `gen_server`, `supervisor`,
`application` — is an ordinary `@extern(erlang, …)`:

```gren
module Otp.Worker exposing (Worker, Event(..), start, stop)

import Extern

type Worker = Worker Extern.Handle  -- abstract; an Erlang pid underneath (D199)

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

Four decisions are meant to make this work:

- **No marshalling on the BEAM (D32, D43).** A Geng record is an Erlang map
  with atom keys and a constructor is a tagged tuple, so `{reading, #{...}}`
  sent from Erlang simply is a Geng `Event`. **This is the design, and it is
  now in question:** on JavaScript, D192 found identity marshalling of records
  holds only in a development build and replaced it with Geng builder
  functions. Whether the BEAM backend can promise a stable term shape, or needs
  builders too, is for M2 to settle (`warts.md` B7).
- **Checked on the way in (F3).** Generated code checks every emitted value
  against `Event`; a malformed term is a boundary crash, not a corrupt value.
  This is built on JS: `emit` gets the same check a returned value does.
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
   offer one is undecided. (`core`'s own `Process.spawn` is still there, D248.)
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

*Answered with measurements 2026-09-19 in `docs/m2-beam.md`, whose §BM12 lists
the decisions left for Gilbert.* Two of the answers move this section.
`Source` on the BEAM is a process of its own, not a `make_ref()` (§BM5). And the
O(n) cost of question 5 is paid by portable code too: every child of
`Task.concurrent`, `race` and `map2` copies what it captures (§BM2). The survey
also found a portable defect: `Task.race` around `Source.next` can take an
event and discard it, on JavaScript too (§BM5.1). The defect is fixed by a scheduler rule, D377 (§BM16). The decisions are in
§BM14. Q5's cost led to a second prototype (§BM13):
a tree's fibers as green threads in one Erlang process, with `Task.parallel`
(D373) the one call that spreads work across cores and pays the copy.
Gilbert chose it (D375), so "on the BEAM those fibers are real Erlang
processes" above is true of `Task.parallel`'s children, not of `concurrent`'s.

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
   at M2.
5. **The REPL.** D69 says there is none, but `geng repl` is still built and
   gated, and it is now the only reason `Debug.js`'s value walker exists.
   Either delete it or amend D69; carrying both is incoherent. *Decided
   2026-09-21, D410: delete it (`m2-interop.md` §EI18.5). Done the same day
   (§EI19).*
6. **The name.** *Decided 2026-09-13 as D174 and finished 2026-09-17*: the
   command, the manifest and package identity, and `.geng`.
7. **Ordering after M2.** The plan is M3 native, M4 self-host, M5 WasmGC, then
   M6 JVM. Native before WasmGC follows SEED.md's priorities. If the browser
   matters more than native to you now, M5 could move ahead of M3; nothing
   technical forces the order.
8. **Processes on the BEAM** (§5.6). Portable code gets fibers, not `spawn`,
   and OTP comes through an Erlang package. If you expect to write Erlang-style
   code in Geng — pids, `send`, a `gen_server` whose callbacks are Geng — the
   six open questions in §5.6 are where that is won or lost, and the M2 survey
   should answer them first.
9. **New: what the JavaScript FFI decided for everyone.** D192–D203 were taken
   for JavaScript, but they set the pattern the BEAM will be asked to follow:
   records built by Geng functions rather than crossing as themselves, a
   callback-shaped task extern, plain-script implementation files. Whether
   `erlang` rows keep F2's identity promise or follow JS's builders is the
   first FFI question M2 meets (`warts.md` X7).
10. **New: where the documents and the tree disagree** about `core`'s
    obligations to a new backend — `core` has two `@externPure`s where D73
    says none, and no monotonic clock where P1 names one (`warts.md` §6).
    Either the decisions are amended or `core` changes; M2's survey reads these
    documents.
11. **New, 2026-09-18: the gap review** (`warts.md` §8). Six things §4 and §5
    did not have. X20 first asked you whether the BEAM backend is Haskell or
    Geng; D1 had already decided it, Geng reading the wire, and you confirmed
    it, so X20 is now the driver's backend seam. And D342: `Int8`, `UInt8`,
    `Int16` and `UInt16`, for binary protocols and the FFI, as Geng over
    `Int` plus four wraps (`arithmetic.md` A12).
