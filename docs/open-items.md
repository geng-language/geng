# Open items — the M0 checklist

Status: **working checklist.** These are the questions `DESIGN.md` §10 leaves
open after the 2026-09-05 review. O1–O6 must be answered before implementation
starts; they *are* milestone M0. O7–O9 are deferred on purpose and listed so
they are refused rather than drifted into.

Each item says where it is discussed, what "done" looks like, and what it
unblocks. Check boxes as the answer lands in the named document. When an item
closes, move its decision into the `DESIGN.md` §10 register as a `D` row and
strike the `O` row.

Conventions: `DESIGN §n` is `DESIGN.md`; `classes §n` is `docs/classes.md`;
paths under `core/` and `compiler/` are the Gren checkout in `vendor/gren-lang/`.

---

## O1 · Core IR definition — `DESIGN §2.2` — unblocks M1a

Done when `docs/core.md` exists and a reader could write a backend from it.

- [ ] **Grammar.** Node list for expressions, bindings, patterns, literals,
      primitives. Every binder and node carries a type.
- [ ] **Type representation** in Core, including how class constraints and
      witness arguments appear (`classes §1`), and how extensible record rows
      appear.
- [ ] **Datatype declarations** preserved in Core so backends can compute
      layout; abstract-vs-transparent recorded (`classes §2.5`).
- [ ] **Patterns preserved**, with decision-tree construction as an optional
      Core→Core pass (`DESIGN §2.1`).
- [ ] **Source spans** on every node, for errors, `Debug.todo`, and debug info.
- [ ] **Naming discipline** so serialized Core is byte-deterministic: fresh
      variables and type variables canonical (de Bruijn or ordered renumbering);
      every `Map` traversal in the Haskell frontend ordered.
- [ ] **Wire format** chosen. Proposed: a `.proto` schema, versioned. Record
      the alternative considered and why it lost.
- [ ] **Which Core the golden test compares** (pre-pass vs post-pass), and
      where the shared Core→Core passes live — one program, one language,
      producing a second artifact. Name the language.
- [ ] **`Array` is a Core primitive**, with a per-backend representation table
      and a published complexity contract (`get`, `set`, `pushLast`, slice).
      Resolve `gren-beam/docs/openQuestions.md` §1.1's BEAM question here.
- [ ] **`Char` representation** decided (proposed: a codepoint, `Int32`-sized)
      and its JS consequence noted.
- [ ] **`_g_fields` and `TailCall`/`TailDef`**: state which `Opt.Expr`
      concepts are dropped, which become passes, which survive.

## O2 · Arithmetic semantic table — `DESIGN §3.1` — unblocks M0, corpus

Done when `docs/arithmetic.md` has one row per (operation × type) with a
column per backend, and each row names its corpus test.

- [ ] Integer `//`, `remainderBy`, `modBy` by zero, per sized type.
      (Today: `Math.trunc(x/0)` = `Infinity` on JS, `badarith` on BEAM, SIGFPE
      in C.)
- [ ] Float `/` by zero, `0.0 / 0.0`, and **what `NaN` and `Infinity` mean on
      BEAM**, where Erlang floats cannot represent them. Choose one: boxed
      floats with a sentinel; guarded division producing a tagged value; or
      "unsupported on BEAM, producing operation crashes." Record the cost.
- [ ] `isNaN` / `isInfinite` semantics given the above (`classes §1.2`).
- [ ] `compare` on `NaN`, and `NaN` as a `Dict` key — `Ord Float` is not a
      total order; say what `Dict` does.
- [ ] Overflow and wrap rule for `Int`, `Int64`, `UInt32`, `UInt64`; `negate`
      and `abs` at the minimum value.
- [ ] Shifts at and past the type width; `Bitwise` on every sized type.
- [ ] `^` on integers with a negative exponent (`classes §6.2`).
- [ ] Every conversion in the numeric conversion family (`classes §4`):
      truncation, saturation, or wrap, per pair.
- [ ] `Float32` rounding on JS, where the engine has only float64.
- [ ] Each row above has a named entry under `corpus/accept/`.

## O3 · Portable `core` boundary — `DESIGN §3.4` — unblocks M0, M2

Done when `docs/portable-core.md` lists every `core` module with its
`target`/`runtime` axis values and the `Task` type surface is written.

- [ ] Module-by-module table for `core/src/*`: `runtime = "any"`, or which
      runtime, or "moves to a runtime package."
- [ ] `Task`: is it a `core` type with portable combinators and a
      runtime-supplied interpreter? Write the portable API.
- [ ] `Process`, `Cmd`, `Sub`, `Platform.worker`, effect managers: `core` or
      per-runtime package, each.
- [ ] What `main` looks like on each runtime (`DESIGN §1` table), and what the
      node permission acquisition becomes.
- [ ] The M3 synchronous native `Task` interpreter (D18): which effects it
      supports in v1 (stdin/stdout/files/exit) and what it refuses. Linux
      only at M3.
- [ ] The `runtime = "os"` API surface (D24): portable over Linux, macOS and
      Windows even though only Linux is implemented at M3. No file
      descriptors, signal numbers or `errno` values in any signature; paths
      are an abstract type, not `String`, or the Windows port pays for it.
- [ ] Confirm D17 holds against the BEAM package design: every OTP feature
      wanted for v1 is expressible as an FFI package with no new syntax.
      (`gren-beam/docs/concurrency.md` is the input.)

## O4 · FFI and embedding type mapping — `DESIGN §3.5, §4.3d` — unblocks M2, M3, M4

Done when `docs/ffi.md` covers **both** directions in one type↔host table.

- [ ] Declaration syntax for an `extern` in Geng source, with its Geng type.
- [ ] Which Geng types may cross, and their representation per host (JS,
      Erlang, C). Records, custom types, closures, `Array`, `String`, `Bytes`,
      sized ints, `Maybe`/`Result`.
- [ ] Marshalling rules and ownership/lifetime for anything the host retains
      (the handle table, `geng_release`).
- [ ] Per-target implementation file convention, and how the compiler checks
      arity and types against the declaration.
- [ ] Gating: `extern "js"` forces `target = "js"` in `geng.toml`.
- [ ] Embedding direction: the two ABI layers, the handle API, and the
      **status-returning entry shape** required by D21 (no entry point may
      abort). Show the generated header for one record and one closure.
- [ ] Global-lock / single-entry rule (D20) written into the ABI contract.
- [ ] `Type/UnionFind.hs` at M4: persistent union-find, or mutable storage via
      this FFI? Decide, with a note on the solver performance floor.
- [ ] When the kernel splicer dies: which milestone, and what `core`'s kernel
      files look like the day after.

## O5 · D2 migration list and BEAM benchmark — `DESIGN §3.1` — unblocks M1b

Done when D2's register row loses its "not final" note.

- [ ] List of `core` and `node` APIs that move to `Int64`. Start with `Time`
      (`core/src/Time.gren:68`, `Posix` wraps an `Int`, and epoch milliseconds
      passed 2^31 in 1970). Check `Bytes`, `Random`, file sizes/offsets, and
      anything protobuf-shaped.
- [ ] Rule for `Array.length` and `String.length` (proposed: stay `Int`,
      arrays over 2^31 unsupported).
- [ ] BEAM cost of masking after every `Int` operation: write the ten-line
      Erlang benchmark, record the number, and decide whether D2 stands.
- [ ] JS cost check: `|0` / `Math.imul` on a hot loop, so the "cheap on JS"
      claim is measured, not assumed.
- [ ] `corpus/accept/time-past-2^31` written.

## O6 · Representation policy per backend — `DESIGN §3.3` — unblocks M1a spike, M3

Done when the rule is a `D` row and the M1a Core→C spike has exercised it.

- [ ] Adopt or reject the proposed rule: native always whole-program
      monomorphized; a `.so` exports monomorphic entry points only; a uniform
      boxed representation exists only on JS and BEAM.
- [ ] Extensible records (`{ r | x : Int }`) under specialization: what happens
      when not every call site is known, per backend.
- [ ] JS selective-specialization policy: what triggers specialization vs.
      witness passing, and the code-size budget.
- [ ] Precompiled polymorphic libraries under D7: witnesses retained in the
      artifact, or specialization at final link. Pick one.
- [ ] `inspect` output format pinned per version (D16 as amended), so the
      differential harness can compare it across backends.

---

## Deferred on purpose

### O7 · WASM — `DESIGN §4.4`

- [ ] Re-verify whether any LLVM/Clang path reaches WasmGC before deciding.
- [ ] Choose: linear memory only, WasmGC only, or both.
- [ ] Trigger for revisiting D5 (Boehm → precise collector) is "wasm becomes a
      release target"; write down what that means concretely.

### O8 · Packaging, namespaces, protobuf — `DESIGN §7`

- [ ] Module re-export / aliasing so generated code can present a tree.
- [ ] Multiple packages per repo: yes or no.
- [ ] Specified mangling from a `.proto` FQN to a Geng module/type name.
- [ ] `geng.toml` schema, including the `target`/`runtime` axes.
- [ ] The compiled package artifact: interface format grows class sets
      (`classes §2.4`), instances, FFI declarations, both axes, and serialized
      Core per module.

### O9 · Class hierarchy sub-decisions — `classes §6`

- [ ] Numeric conversions: per-module functions (`Int64.fromInt`) or a closed
      `Convert` class. Leaning per-module.
- [ ] Is `^` really in `Num`? (Interacts with O2.)
- [ ] `remainderBy` / `modBy` on unsigned types: keep both or expose one.
- [ ] Surface syntax for instances and explicit deriving on abstract types
      (rides with D10).

---

## Not questions, but must be done before code — `DESIGN §9`

- [ ] Clone the `gren-lang` repos and cut the `geng` branch.
- [ ] Differential harness runs against stock Gren, before any fork diverges.
- [ ] Known `compiler-common` / `core` bugs from `gren-format` fixed with tests.
- [ ] The corpus entries named in `DESIGN §8` items 7–11 and `classes §7`
      exist, even if some are marked "expected to fail" until M1b.
