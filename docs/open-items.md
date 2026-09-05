# Open items

Status: **O1–O9 closed; O10–O12 reopened by the 2026-09-05 review.** O1–O6
were M0; O7–O9 were deferred on purpose and answered. The review then decided
four blocking gaps (D71–D74), corrected two rationales (D59, D64), and left
three non-blocking questions open below. None of the three blocks M1a.

| | Question | Deliverable | Decisions |
|---|---|---|---|
| ~~O1~~ | Core IR definition | `docs/core.md` | D38–D41 |
| ~~O2~~ | Arithmetic semantic table | `docs/arithmetic.md` | D25–D29 |
| ~~O3~~ | Portable `core` boundary | `docs/portable-core.md` | D34–D37 |
| ~~O4~~ | FFI and embedding type mapping | `docs/ffi.md` | D42–D45 |
| ~~O5~~ | D2 migration list and BEAM benchmark | `docs/int64-migration.md` | D30 |
| ~~O6~~ | Representation policy per backend | `docs/representation.md` | D31–D33 |
| ~~O7~~ | WASM position | `docs/wasm.md` | D46, D47 |
| ~~O8~~ | Packaging, namespaces, protobuf | `docs/packaging.md` | D48–D52 |
| ~~O9~~ | Instance and deriving syntax | `docs/classes.md` §8 | D53, D54 |

| O10 | Unicode-dependent operations | — | **open** |
| O11 | Package identifier syntax and the application manifest | — | **open** |
| O12 | The `wasm` name on the extern target axis | — | **open** |

Conventions: `DESIGN §n` is `DESIGN.md`; paths under `core/` and `compiler/`
are the Gren checkout in `vendor/gren-lang/`.

---

## Reopened by the review

### O10 · Unicode-dependent operations — **open, needed by M1b's `core` rewrite**

`Char.toUpper`, `Char.isAlpha` and the rest of the `Char` predicates,
`String.toUpper`/`toLower`, the grapheme API D8 promises, and R5's
"non-printable" all depend on Unicode property tables. Today they are JS
`toUpperCase()` and friends; on native they would be the libc or ICU the box
has, and on the BEAM `string:uppercase/1`'s tables. Those disagree by Unicode
version, so this is `arithmetic.md` A9's hazard again: a corpus program that
uppercases a string can differ across backends, which holes `DESIGN §8`'s
harness.

Recommendation: the A9 answer. Tables generated from a **pinned Unicode
version** into Geng source, shipped in `core`, with `String.toUpper` and
grapheme segmentation implemented once over them; the Unicode version is part
of the language version and bumps deliberately. The intrinsics rule
(`core.md` C13) lets the JS backend keep `toUpperCase` *only* where the corpus
proves agreement, which for case mapping it will not. Cost: table size in the
JS bundle, which R1 already flagged as unmeasured. Not decided here because
the table size is the kind of number that should exist first.

Also under this item: `String.toFloat`, JSON number decoding and S5's float
literals need a **correctly rounded** decimal → binary parser, stated as a
requirement. ECMAScript, glibc and musl `strtod` and Erlang's
`list_to_float` are all correctly rounded in practice, so this may need only
a corpus entry rather than a port; R5 pins the printing side and should say
which.

### O11 · Package identifier and application manifest — **open, needed before any package is published**

K2 decided multiple packages per repository *because* the identifier format
lands in every dependency specification forever — and then did not write the
format. `name = "geng-lang/core"` has no path segment. `geng.toml` in K3 is a
package manifest; an application has to *choose* a `target` and a `runtime`,
and nothing says where.

Recommendation: `owner/repo` for a package at the repository root and
`owner/repo/path/to/dir` otherwise, with the path taken literally; an
application manifest is the same file with `[application]` in place of
`[package]`, carrying `target` and `runtime` as chosen values rather than
declared constraints. Cheap, but it is the user's identifier format and should
be chosen rather than defaulted.

### O12 · `wasm` on the extern target axis — **open, decide before M5 but reserve the name now**

D46 makes WasmGC a fourth backend, and F1's `@extern` targets are `js`,
`erlang` and `c`. A WasmGC module in the browser reaches the host through JS
imports, so either `@extern(js, …)` is honoured by the wasm backend or there
is an `@extern(wasm, …)` with its own implementation-file convention. The
enum value is in every manifest and every package interface, so the *name*
`wasm` is reserved now even though the rule is M5's.

---

## What answering them changed

Nine things came out that were not in the checklist, and several are larger than
anything that was.

1. **Bitwise operations had no home.** `classes.md` §1.2 had `Num`, `Integral`
   and `Fractional`, and D2 gives us four integer types. A closed `Bits` class
   joins them (`arithmetic.md` A5).
2. **Transcendentals are not bit-reproducible across libms** — for `Float`, not
   only `Float32`. `sin` differs between V8, glibc, musl and Erlang, which would
   have quietly holed `DESIGN §8`'s differential harness. They become an fdlibm
   port written in Geng, after Java's `StrictMath` (A9). Float *formatting*
   needs the same treatment and gets a portable Ryu (`representation.md` R5).
3. **Protobuf is not deterministic by specification.** "Byte-identical Core" is
   the gate for the whole self-hosting plan, and two frontends using two
   protobuf libraries would not have satisfied it. The schema is pinned with a
   canonical encoding profile and a serializer conformance test (`core.md` C10).
4. **`effect module` leaves the language** (`portable-core.md` P3). Eleven
   effect managers are rewritten and the port mechanism is rebuilt — and it
   makes the BEAM plan *simpler*, because supervision becomes OTP's problem
   rather than ours.
5. **`ST`-style scoped mutation was already foreclosed.** It needs rank-2
   polymorphism, and `DESIGN §3.3` names the absence of higher-rank types as one
   of the three properties that make monomorphization decidable under D9
   (`core.md` C7).
6. **The kernel mostly evaporates.** Roughly two thousand of `core`'s 3,942
   lines of kernel JS are deleted by decisions already made, before anyone
   writes an `extern` (`ffi.md` F7). That is what moved the splicer's death from
   M2 to M1b.
7. **Linear-memory wasm was never the free option** §4.3 implied. Boehm cannot
   find roots on wasm, so it costs the D5 revisit, a collector in every module,
   and boundary marshalling (`wasm.md` W2).
8. **Choosing WasmGC retires D5's revisit trigger** (`wasm.md` W3). Boehm stops
   being a provisional decision with a fuse on it.
9. **`classes.md` §2.5's hardcoded privileged list cannot express
   `Eq a => Eq (Array a)`.** A recursive instance needs a resolver, so M1b
   implements real instance declarations rather than a table (§8.3).

Three questions answered themselves. `Type/UnionFind.hs` at M4 needs neither a
persistent structure nor an FFI escape — the C7 transient is O(1) `get`/`set` on
JS and native (`ffi.md` F6). The BEAM `Array` representation, which `gren-beam`
called its single biggest open question, dissolves once nothing walks values at
runtime (`core.md` C7). And "one module per protobuf message" is ruled out by
mutual recursion rather than by taste (`packaging.md` K5).

---

## Execution — what must happen before and during code

### Before any fork diverges — `DESIGN §9`

- [ ] Clone the `gren-lang` repos and cut the `geng` branch.
- [ ] Differential harness runs against **stock Gren**. It is the baseline, and
      it is only trustworthy if it predates the fork.
- [ ] Known `compiler-common` / `core` bugs from `gren-format` fixed with tests.

### The corpus

Each document ends with its own obligations. Collected:

| Source | Section |
|---|---|
| `DESIGN.md` §8 | items 7–11 |
| `arithmetic.md` | final section |
| `int64-migration.md` | §M6 |
| `representation.md` | §R6 |
| `portable-core.md` | §P9 |
| `core.md` | §C12 |
| `ffi.md` | §F8 |
| `packaging.md` | §K6 |
| `classes.md` | §7 and §8.5 |
| `syntax.md` | §S10 |
| `core.md` §C13, `representation.md` §R2.1 | review additions, listed in §C12 and §R6 |
| `wasm.md` | §W5 — deferred to M5 with the backend |

The corpus today holds one entry: `corpus/reject/polymorphic-recursion`, the D9
evidence.

**Expected outputs are authored, never captured** (D68). Stock Gren is a valid
oracle only until M1b, where D2, D8 and the class signatures deliberately
diverge. After that, cross-backend agreement is all the harness proves, and four
backends agreeing on a wrong answer is a passing test — so every expected output
is written from `docs/arithmetic.md` and the other specifications, not recorded
from a run.

### Named risks

- [ ] **`Source` (D71) at M1b on JS.** `portable-core.md` P3 removed
      `effect module` and every `Sub`-shaped program now depends on the
      replacement in `ffi.md` F4. The review found F4's first sketch was
      type-broken and replaced it with the pull-based `Source`; it is now
      *specified* but still the least-exercised mechanism in the design, and
      the browser and node TEA packages are its first customers.
- [ ] **`geng protobuf` and a Geng protobuf runtime, in M1b.** M2's BEAM
      backend is a Geng program reading serialized Core, and `core.md` C10
      requires its serializer to be byte-identical to Haskell's. Both have to
      exist before M2 starts and neither was scheduled.
- [ ] **The `@prim` type table** (`core.md` C13), one entry per primitive,
      checked against `core` at M1b. The M1a Core → C spike is where the
      numeric, `str_*` and `arr_*` groups are first exercised.
- [ ] **JS bundle size under R1.** Monomorphizing everywhere is unmeasured until
      M1b ships and may need a fast follow. Accepted knowingly rather than
      mitigated in advance.
- [ ] **Frontend determinism audit.** Every `Map`/`Set` traversal in
      `compiler/src/` that can affect Core output becomes an ordered traversal
      (`core.md` C6). Part of M1a — the golden test is noise without it.
- [ ] **A Go host** exercising the embedding handle table under `GOGC=1`
      (`ffi.md` F8). Go is the hardest of the three hosts and should be the one
      proved against early, not the one reached last.
- [ ] **A source-to-source migration tool** must exist and be trusted *before*
      the first keyword-adding major version, not at it (D61). The parser
      round-trip property of `DESIGN §8` item 3 is its correctness argument.
- [ ] **`geng test` must define a single-exported-value convention for test
      discovery** (D65). Forbidding `module X exposing (..)` removes the
      reflect-over-exports idiom, and a test that silently never runs because
      someone forgot an export is the worst failure a test framework has. This
      lands *with* the runner, not after it.
- [ ] **Specialization is written twice**, once in Haskell at M1b and once in
      Geng at M2 (`core.md` C11). The one accepted duplication in the plan.

### M1a — the formatter

- [ ] **`geng fmt`, canonical and zero-option** (D62), seeded from the existing
      `gren-format`. This is the one deliverable that *must* ship before an
      ecosystem exists, because a canonical format cannot be introduced after
      styles do.

### M1b — resource safety in `Task`

- [ ] **`Task.bracket` and `Task.finally` in `core`** (D57,
      `concurrency-native.md` §N9.4). Gren has no resource-safety combinator at
      all; without one, M3's `os` programs leak every file handle on the failure
      path. Release runs on success, failure and cancellation.

### M3 constraints — keeping SEED.md's CSP/actor goal reachable

Not scheduled work, but constraints on scheduled work.
`docs/concurrency-native.md` §N7 has the reasoning; the obligations are:

- [ ] **The C7 transient carries its owning thread**, and a push, set or
      `toArray` from any other thread takes the copy path. It is the only
      mutable value in the language and therefore the only data race Geng could
      have. Free to implement at M3, where the comparison always succeeds;
      awkward to retrofit once transients are in every array-building loop.
- [ ] **D18's interpreter is a scheduler with one process**, not a direct
      recursive evaluator over `Task`. M:N is then an extension rather than a
      rewrite, and `Gren/Kernel/Scheduler.js` is the working reference.
- [ ] **`Task.concurrent`'s sequential order at M3 stays unspecified** — an
      implementation, not a semantics. Nothing in the corpus or the docs may
      assert it, or real concurrency becomes a breaking change (P7).
- [ ] **Cross-process ordering of the four mandatory `core` effects is
      documented as unspecified** from the start (P1).
- [ ] **Release handlers hang off the process state, not the C stack**, so that
      cancellation running `bracket` handlers (D57) is an extension rather than
      a redesign. Unreachable at M3, where there is no cancellation.
- [ ] **§4.3c's two reversibility conditions hold**: all allocation behind
      `geng_alloc()`, and D6's ban on Cheney-on-the-MTA. These are now what keep
      D5's *successor* trigger — a multi-threaded native runtime — affordable.
