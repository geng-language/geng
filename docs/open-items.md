# Open items — the M0 checklist

Status: **O1–O6 are closed.** They were the deliverables of M0. Each is now a
document in `docs/`, and the decisions have been folded into the `DESIGN.md`
§10 register. O7–O9 remain deferred on purpose, and the "must be done before
code" list at the bottom is still open.

| | Question | Deliverable | Unblocked |
|---|---|---|---|
| ~~O1~~ | Core IR definition | `docs/core.md` | M1a |
| ~~O2~~ | Arithmetic semantic table | `docs/arithmetic.md` | M0, corpus |
| ~~O3~~ | Portable `core` boundary | `docs/portable-core.md` | M0, M2 |
| ~~O4~~ | FFI and embedding type mapping | `docs/ffi.md` | M2, M3, M4 |
| ~~O5~~ | D2 migration list and BEAM benchmark | `docs/int64-migration.md` | M1b |
| ~~O6~~ | Representation policy per backend | `docs/representation.md` | M1a spike, M3 |

Conventions: `DESIGN §n` is `DESIGN.md`; `classes §n` is `docs/classes.md`;
paths under `core/` and `compiler/` are the Gren checkout in `vendor/gren-lang/`.

---

## What closing O1–O6 changed

Six things came out of M0 that were not in the checklist, and two of them are
larger than anything that was.

1. **Bitwise operations had no home.** `classes §1.2` has `Num`, `Integral` and
   `Fractional`, and D2 gives us four integer types. A closed `Bits` class joins
   them (`arithmetic.md` A5).
2. **Transcendentals are not bit-reproducible across libms** — for `Float`, not
   only `Float32`. `sin` differs between V8, glibc, musl and Erlang, which would
   have quietly holed `DESIGN §8`'s differential harness. They become an fdlibm
   port written in Geng, after Java's `StrictMath` (`arithmetic.md` A9). Float
   *formatting* needs the same treatment, and the same answer: a portable Ryu
   (`representation.md` R5).
3. **Protobuf is not deterministic by specification.** "Byte-identical Core" is
   the gate for the whole self-hosting plan, and two frontends using two
   protobuf libraries would not have satisfied it. The schema is pinned with a
   canonical encoding profile and a serializer conformance test
   (`core.md` C10).
4. **`effect module` leaves the language** (`portable-core.md` P3). That is
   eleven effect managers rewritten and the port mechanism rebuilt, and it makes
   the BEAM plan simpler rather than harder — supervision becomes OTP's problem.
5. **`ST`-style scoped mutation was already foreclosed.** It needs rank-2
   polymorphism, and `DESIGN §3.3` names the absence of higher-rank types as one
   of the three properties that make monomorphization decidable under D9
   (`core.md` C7).
6. **The kernel mostly evaporates.** Roughly two thousand of `core`'s 3,942
   lines of kernel JS are deleted by decisions already made, before anyone
   writes an `extern` (`ffi.md` F7).

Two questions the checklist asked turned out to answer themselves:
`Type/UnionFind.hs` at M4 needs neither a persistent structure nor an FFI escape
— the C7 transient is O(1) `get`/`set` on JS and native (`ffi.md` F6) — and the
BEAM `Array` representation, which `gren-beam` called its single biggest open
question, dissolves once nothing walks values at runtime (`core.md` C7).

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
- [ ] `geng.toml` schema, including the `target`/`runtime` axes. Note that
      `ffi.md` F1 makes the `target` axis **derived** from a module's `@extern`
      attributes rather than declared, so the schema must not let the two drift.
- [ ] The compiled package artifact: interface format grows class sets
      (`classes §2.4`), instances, FFI declarations, both axes, and serialized
      Core per module.

### O9 · Class hierarchy sub-decisions — `classes §6`

- [x] ~~Numeric conversions: per-module functions or a closed `Convert` class.~~
      **Per-module.** Forced rather than preferred: `Convert a b` is
      multi-parameter, which D11 rules out (`arithmetic.md` A10).
- [x] ~~Is `^` really in `Num`?~~ **Yes**, with the integer negative-exponent
      case truncating toward zero (`arithmetic.md` A7).
- [x] ~~`remainderBy` / `modBy` on unsigned types: keep both or expose one?~~
      **Both**, and `divFloor` joins them so each remainder has a matching
      division (`arithmetic.md` A11).
- [ ] Surface syntax for instances and explicit deriving on abstract types
      (rides with D10). Now has three real customers: `Dict`/`Set`
      (`classes §2.5`), `Path` (`portable-core.md` P6), and every abstract type
      in `core`.

---

## Not questions, but must be done before code — `DESIGN §9`

- [ ] Clone the `gren-lang` repos and cut the `geng` branch.
- [ ] Differential harness runs against stock Gren, before any fork diverges.
- [ ] Known `compiler-common` / `core` bugs from `gren-format` fixed with tests.
- [ ] The corpus entries named in `DESIGN §8` items 7–11, `classes §7`, and the
      obligation sections of the six M0 documents:
      `arithmetic.md` (final section), `int64-migration.md` §M6,
      `representation.md` §R6, `portable-core.md` §P9, `core.md` §C12,
      `ffi.md` §F8.
- [ ] **Frontend determinism audit**: every `Map`/`Set` traversal in
      `compiler/src/` that can affect Core output becomes an ordered traversal
      (`core.md` C6). Part of M1a, and the golden test is noise without it.
- [ ] **A Go host** exercising the handle table (`ffi.md` F8). This is the proof
      obligation for the whole embedding design and it belongs early, not at the
      end of M3.
