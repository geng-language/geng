# Open items

Status: **the register is empty again.** O1–O6 were M0; O7–O9 were deferred
on purpose and answered. The 2026-09-05 review decided four blocking gaps
(D71–D74), corrected two rationales (D59, D64), reopened three non-blocking
questions as O10–O12, and those are now closed as D75–D77.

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
| ~~O10~~ | Unicode-dependent operations, and float parsing | `docs/unicode.md` | D75 |
| ~~O11~~ | Package identifier, application manifest, lock file, and where packages come from | `docs/packaging.md` K7–K9 | D76, D78 |
| ~~O12~~ | `wasm` on the extern axis | `docs/ffi.md` F1, `docs/wasm.md` W6 | D77 |

Conventions: `DESIGN §n` is `DESIGN.md`; paths under `core/` and `compiler/`
are the Gren checkout in `vendor/gren-lang/`.

**Swept against the tree on 2026-09-22**, with M2's BEAM backend and its
interop half built, as `warts.md` and `state-of-geng.md` were the same day.
Eight items were open with the work behind them done, and each is ticked where
it stands with what closed it: D417's boundary probe (built as D419–D425 and
D427–D428), `Outbound` (built as D428, under the name this register gave it),
the driver's backend seam (D378–D382), `core`'s own test suite (§TS7, and 805
tests since §TS10), the two dead kernel names the JS backend emitted (gone
with `Utils.js` at D333), the REPL printing a `Char` as a number (deleted with
the REPL at D410, and an incomplete `when` never printed one — it is a
compile-time refusal), `Data.Char`'s three askers (two, since `terminal/Repl.hs`
went), and the `bench/` projects pinned to stock (one left, the other three
deleted with the language features they measured). Three more were still open
but said something untrue about the tree, and say what is true now: the
specializer's port is M4's and 874 lines rather than M2's and 637,
`Platform.target`'s condition is met, and the formatter library's suite is
mostly bought by §F18.

---

## What closing O10–O12 changed

Three things, the first of which reversed the review's own estimate.

1. **The Unicode surface is three tables, not a `Char` module.** The review
   listed `Char.toUpper` and `Char.isAlpha` as hazards; Gren has no
   `Char.toUpper` and its predicates are ASCII by definition (`Char.gren`),
   so they stay ASCII and need nothing. What actually depends on host tables
   is `String.toUpper`/`toLower`, `trim*`/`words`, the grapheme API and R5's
   "non-printable" — and R5's term had never been defined (`unicode.md` U1,
   U2).
2. **The intrinsics rule got its first exception and its first justification
   in the same document.** It is switched off for Unicode-table functions,
   because host tables are the divergence, and it is explicitly *on* for float
   parsing, because IEEE 754 pins the hosts to one answer (U2, U5).
3. **`@extern` names a language, not a target.** Asking where `wasm` sits on
   the axis showed that the axis was mislabelled: `js` externs serve two
   targets. F1 is amended and the wasm backend needs no second implementation
   file from any browser package (D77).

Plus one thing K7 forced: a package's `name` is checked against its directory,
and multi-package repositories tag as `<path>/v<semver>`, which is what makes
K2's independent versioning real through git tags rather than a registry.

4. **The identifier was GitHub in disguise, and there is no registry** (D78).
   D76's first draft wrote `owner/repo`, which is Gren's model and implies
   one host and one index. Reversed to Go's: the identifier is a URL path,
   `core` is the one toolchain-distributed package (no dot in the first
   element, Go's stdlib rule), and everything else is fetched from whatever
   git server the identifier names, with the commit hash pinned in
   `geng.lock` in place of a checksum database (`packaging.md` K7, K9).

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

- [x] Clone the `gren-lang` repos and cut the `geng` branch. *Done:
      `scripts/vendor.sh` sets the checkouts up; the fork is
      `vendor/gren-lang/compiler` on branch `geng`, remote `gilramir`.*
- [x] Differential harness runs against **stock Gren**. It is the baseline, and
      it is only trustworthy if it predates the fork. *Done: `harness/run.py`'s
      `stock-gren` target, which is the half of the old four-target comparison
      that was always the oracle (`m1a-js-on-core.md` §J18).*
- [x] Known `compiler-common` / `core` bugs from `gren-format` fixed with tests.
      *Done 2026-09-07, `m1a-fmt.md` §F10. Nine bugs across the two: seven on
      `compiler-common`'s `geng` branch from 2026-09-05 (281 → 309 tests),
      `gren-lang/core#138` (741 → 748), and one found while closing this box —
      `String.Parser`'s `keyword` ends a word at `Char.isAlphaNum`, so a keyword
      matched the front of any name continuing past ASCII (309 → 313,
      `docs/upstream/core-keyword-treats-non-ascii-as-a-word-boundary.md`,
      filed as `gren-lang/core#144`). None of them reached the binary until the
      fork's `gren.json` took `core` and
      `compiler-common` as `local:` paths rather than from the registry, which
      is the other half of the work. `harness/fmt-known.txt` now lists nothing
      and `corpus/accept/identifier-keyword-prefix` holds the last one.*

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
| `unicode.md` | §U6 |
| `wasm.md` | §W5 — deferred to M5 with the backend |
| `jvm.md` | §V7 — deferred to M6 with the backend |

The corpus today holds **62 accept cases and 27 reject cases**, run against five
targets — 445 case-runs — by `harness/run.py`. It started as one
entry, `corpus/reject/polymorphic-recursion`, the D9 evidence; thirty-six of the
eighty-nine carry `"requires": ["classes"]`, and `corpus/README.md`'s table is
the index. *Recounted 2026-09-13 with D170's and D172's three cases; it said 52
and 21 and 365 on 2026-09-12, and 38 and 17 and 275 before that.*

**Expected outputs are authored, never captured** (D68). Stock Gren is a valid
oracle only until M1b, where D2, D8 and the class signatures deliberately
diverge. After that, cross-backend agreement is all the harness proves, and four
backends agreeing on a wrong answer is a passing test — so every expected output
is written from `docs/arithmetic.md` and the other specifications, not recorded
from a run.

- [x] **The `bench/` projects cannot be built by both compilers any more, and
      four of them are pinned to the one that cannot build them** (2026-09-12;
      the count was five until `dependency-gap` was deleted).
      *One is left, 2026-09-22: `effect-managers`, `flags` and `ports` are
      gone with the language features they measured, and every other project
      in `bench/` is a `geng.toml` on the vendored trees — the fifteen the
      decisions cite, `fdlibm`, `inbound`, `beam-interop` and `beam-survey`
      among them. `deep-tail-recursion` still has a `gren.json` naming
      published `core` 7.4.2 and `node` 6.1.3, and a `gren_packages/` cache
      beside it. It measures what D397 built on the BEAM and what the pre-M3
      gate asks on JavaScript, so it is worth porting rather than deleting —
      but it is a decision, not housekeeping, and it is the whole of what this
      item still holds.*
      *Done 2026-09-26: `deep-tail-recursion` is ported, two `geng.toml`s over
      one `src/` built for node and for the BEAM, and it holds the pre-M3
      gate's shapes beside its own; its README has what they measured. No
      `bench/` project is on a `gren.json` now.*
      The paragraph above says stock stops being an oracle at M1b; this is the
      same fact outside the corpus, and it has been true for longer than anyone
      noticed.

      A `bench/` project is an ordinary Gren application with a `gren.json`, and
      four of them — `deep-tail-recursion`, `effect-managers`, `flags`,
      `ports` — name the **published** `gren-lang/core` 7.4.2, while two —
      `append`, `equality` — name the vendored one as a `local:` path. Each of
      those four has a README recipe that builds the program twice, once with
      stock and once with the fork, because comparing the two emitters was the
      point at M1a. **That recipe can no longer run**: the fork's frontend
      rejects stock's `core` (measured 2026-09-12 on `bench/flags` and on
      `bench/dependency-gap` before it was deleted — `Basics` there declares
      `number`, which D144's `Num` class replaced), and stock's frontend
      rejects the fork's `core` (classes, `@prim`, D2's types). One `gren.json`
      cannot serve both, so every one of these projects has to pick a
      compiler.

      Nothing depends on them running, which is why this is registered rather
      than fixed: the corpus and the six other harnesses are the gate, and
      `bench/` is where a measurement was taken once and written into a
      document. What to decide is per project — whether the number it took is
      worth being able to take again. `append` and `equality` already answered
      yes and point at the fork.

      **`bench/dependency-gap` was the one where the answer was "no", and it is
      deleted** (2026-09-12): both of its programs were written to expose a
      dependency the emitter needs and the linker does not record, and neither
      one did any more. `Chars.gren` reached the kernel `Utils` module through
      `_Utils_chr`, and a character literal is a number now (§T12).
      `Unboxed.gren` reached `Basics.identity` through `Opt.Box` under
      `--optimize`, and the fork does not: `Core.Lower.Expression` eta-expands
      a constructor used as a value, and
      `Generate.CoreJS.Expression.ctorDefinition` writes the identity function
      out inline rather than referring to `Basics.identity` — a documented
      choice, taken so that a constructor definition refers to nothing.
      `harness/deps-gap.py`, which was the check, went with `Generate.FromCore`
      at §J18. A record whose question has one side, whose check is deleted and
      whose two examples are both spent is worse than the sentence it was
      evidence for, so the write-up moved into `m1a-js-on-core.md` §J10 — its
      last subsection, which carries what the README said, what the probes
      actually showed, and the three reasons the directory went.

      *`ord-cost`, added 2026-09-13, points at the fork, and builds a second
      copy of its sources against stock in a scratch directory for its
      before-and-after (`bench/ord-cost/README.md`).*

### M1a — before the lowering

- [x] **Per-node types in the type checker** (`docs/m1a-node-types.md`). Core
      is typed at every node and `core.md` C1 lowers it from "Canonical plus
      the solved type annotations" — but the frontend produced one annotation
      per top-level definition and nothing else, and `AST.Optimized` is
      untyped, so nothing downstream ever needed more. Regions cannot stand in
      for node identity: `detectCycles` gives every nested `Let` in a `let`
      block the same region. So M1a opened with node identity plus per-node
      type recording in `Type/Constrain/*` and `Type/Solve.hs`, not with the
      lowering. *Done 2026-09-05: `Canonicalize.NodeId` numbers every
      expression and every untyped `Can.Def`, `CNode` records a type for each,
      and `GENG_CHECK_NODE_TYPES=1` asserts both that every node has one and
      that a definition's is the function type. Inference is unchanged — a
      40-module app compiles byte-identically against stock 0.6.6 with the
      check on.* The frontend determinism audit below is the other half, and it is
      done too; both were edits to the same phases.

### M1a — the lowering

- [x] **Lower `Canonical` → Core** (`docs/core.md` C2). *Done 2026-09-05:
      `Core.Lower.Type`, `Core.Lower.Literal`, `Core.Lower.Expression` and
      `Core.Lower.Module`. `GENG_DUMP_CORE=<dir>` writes every module's Core as
      it compiles; 116 modules across `core`, `node`, `url`, `test`,
      `test-runner-node`, `compiler-common` and an app all lower, and two runs
      from separate cold caches agree byte for byte.* What the lowering does
      **not** produce, and why, is `docs/m1a-lowering.md` — type abstraction,
      partial application, `EPrim` and `ECrash Todo` are M1b, and the file
      table holds module names rather than paths. Ports and effect managers
      were on that list and have since come off it (C17, C18).

- [x] **Re-target the JS backend onto Core** (D1, D22 — M1a's stated criterion).
      *Done 2026-09-05, in three steps: Core reaches the backend, `Core.Program`
      links and DCEs it, and `Generate.FromCore` builds the graph's value
      definitions from Core behind `GENG_JS_FROM_CORE=1`. The whole corpus is
      answered identically by both paths — `./harness/run.py -t geng-core-js` —
      and `docs/m1a-js-on-core.md` is the survey, the work list and the two
      decisions it raised.* The decision-tree pass, tail calls and effect
      managers have since landed too (§J9, §J11), and §J15 dropped the `Opt`
      hop entirely — `Generate.CoreJS` reads the linked program and writes
      JavaScript, with no `Opt.GlobalGraph` in the path.

- [x] **The seven decisions M1a raised**: the order of a list of Core bindings
      (C14/D79), join points (C15/D80), where kernel JavaScript lives (C16/D81),
      what a loop is in Core (D82), what an effect manager is in Core (C17/D83),
      what a port is (C18/D84) and what a `main` is (C19/D85). Each had a brief
      with measurements before it was taken — `m1a-determinism.md` §T2,
      `m1a-js-on-core.md` §J6, §J7, §J9, §J11, §J12 and §J14.

- [x] **Ports in Core**, the half of §J3 item 5 §J11 left open. *Done
      2026-09-06, `m1a-js-on-core.md` §J12 (C18, D84): the converter is ordinary
      Core and the runtime call around it is not, so a port is a declaration
      that defines a name. `bench/ports` is the program that exercises it —
      nothing in `core`, `node` or `url` declares a port, so what had been
      missing was a program and not a reason. With it, M1a's Core expresses
      everything a module can declare, and the one thing carried beside Core is
      kernel JavaScript, which C16 put in the build system on purpose.*

- [x] **Drop the `Opt` hop** — a JS emitter that reads `Core.Program` and
      nothing else (`m1a-js-on-core.md` §J3 item 6's successor). *Done
      2026-09-06, in three steps.* §J13: C16's two obligations turned out to be
      the linker's work rather than the emitter's — `Core.Program.link` takes a
      `Kernel` per kernel module (names, never code) and produces one ordered
      `_progLinked` list of bindings, ports and kernel modules — and it found
      the linker **under-linking by about 40%**, because kernel JavaScript is
      the only caller of some 37 bindings per corpus case. §J14: `main` is a
      Core declaration (C19, D85), and since the flags decoder is a port decoder
      it cost one call to `Core.Lower.Port`; that deleted
      `Generate.FromCore.keepDeps` and let `harness/deps-gap.py` stop excusing
      `main`, with `bench/flags` as the program that runs it. §J15: the emitter,
      `Generate.CoreJS`, behind `GENG_JS_NATIVE=1`, with `geng-core-native` and
      `geng-core-native-passes` as corpus targets — **102 case-runs over six
      targets, none failing**, and every bench answering the same. A join point
      is a labelled block and a jump rather than a closure and a call, a
      saturated constructor is built inline, an unboxed one writes the identity
      function, `Opt.Link` is gone, and §J4's string encoder is shared
      (`Generate.JavaScript.Literal`, with the U+FFFF case as a unit test). It
      found two ordering bugs, both the linker's: a load-time read inside a cycle
      (C14 now orders a group by the strict relation) and `compiler#387` again,
      which is why a runtime's kernel module is an edge and not a root. §J16
      then removed the native path's last three graph reads, and §J17 the REPL's,
      which was the last one outside a fallback branch: `Generate.repl` links Core
      and `harness/repl.py` is the gate for it, since nothing in the corpus is a
      REPL session.

- [x] **Retire the old pipeline.** *Done 2026-09-06, `m1a-js-on-core.md` §J18:
      **4,315 lines deleted against 404 added**. `Optimize.*`, `AST.Optimized`,
      `Generate.FromCore` and the graph-walking `Generate.JavaScript` are gone,
      and so are `GENG_JS_NATIVE` and `GENG_JS_FROM_CORE` — which were never
      modes but a differential, and stopped paying for themselves when the old
      path stopped being an independent answer. Six corpus targets become three;
      `stock-gren` is what remains of the comparison and is the half that was
      always the oracle. The work was not the deletion: `Optimize.Module` made
      three user-facing rejections nobody else made, so those moved first, into
      `Nitpick.Main` reading the one classification of `main` that C19 states,
      with `reject/main-bad-type`, `reject/main-bad-flags` and
      `reject/main-in-a-cycle` recording the wording against stock 0.6.6 before
      anything was deleted.*

- [x] **The last dangling names in a linked program**: `Task.command`,
      `Time.subscription` and eight more. *Done 2026-09-06, `m1a-js-on-core.md`
      §J11 (C17, D83): a manager is a Core declaration and `command` and
      `subscription` are ordinary bindings. Every `missing` line in every link
      golden is now `kernel`, which C16 already decided stays in the build
      system.*

- [x] **The dependency-set gap `keepDeps` was hiding.** *Done 2026-09-06,
      `m1a-js-on-core.md` §J10: `harness/deps-gap.py` measured it and failed on
      anything unaccounted for. One real hole — the kernel `Utils` module behind
      a character literal — and the union came down to `main`'s flags decoder
      alone, then to nothing (§J14). Both the union and the script that watched
      it went with the old pipeline (§J18).*

- [x] **The Core→Core passes M1a's own work needed**: `Core.Pass.Case`
      (decision trees, C4) and `Core.Pass.TailCall` (self tail calls, C9), both
      behind `GENG_CORE_PASSES` and both exercised by the corpus through what is
      now the `geng-hs-passes` target. *Done 2026-09-05, `m1a-js-on-core.md`
      §J9.*
      The second one closed a real regression: the Core path grew the JS stack
      where the `Optimize` path did not.

### Named risks

- [x] **`Source` (D71) at M1b on JS.** `portable-core.md` P3 removed
      `effect module` and every `Sub`-shaped program now depends on the
      replacement in `ffi.md` F4. The review found F4's first sketch was
      type-broken and replaced it with the pull-based `Source`; it is now
      *specified* but still the least-exercised mechanism in the design, and
      the browser and node TEA packages are its first customers.
      *Built (`m1b-source.md` §SO24, D245–D252): `source_new`, `source_next`
      and `source_close` over the scheduler the JS backend emits, with
      `Time.every` and `node`'s streams on it. Ticked 2026-09-18.*
- [x] **`geng protobuf` and a Geng protobuf runtime, in M1b.** M2's BEAM
      backend is a Geng program reading serialized Core, and `core.md` C10
      requires its serializer to be byte-identical to Haskell's. Both have to
      exist before M2 starts and neither was scheduled.
      *Built (`m1b-protobuf.md`): `geng protobuf` generates `Geng.Core.V6` from
      the schema and `packages/core-wire` reads Core through it, held by
      `harness/proto.py` and `harness/wire.py`. Ticked 2026-09-18.*
- [x] **The `@prim` type table** (`core.md` C13), one entry per primitive,
      checked against `core` at M1b. **Partly done, 2026-09-09** (`m1b-int.md`
      §I10, D143): the mechanism is built and the integer, float and conversion
      groups have entries. What is left is the `str_`, `bytes_`, `arr_`, `tr_`,
      `bt_`, `task_` and `source_` groups, and each of them is a design
      question C13's table does not answer — what does `str_cmp` return, does
      `arr_get` return a `Maybe` — rather than transcription.

      *__The shape question is answered__, and the spike answered it the other
      way round from the way this item feared. It used to say: `core`'s
      `Basics.add` is `number -> number -> number` and `Utils.le` is
      `comparable`, so one Core name is several C functions — `Core.Low`
      monomorphizes the kernel name by the argument's `Rep`
      (`geng_kernel_Basics_add_i_i` against `_d_d`) — so a table with one entry
      per name would not be enough. __It is enough__, because a primitive names
      its own width: `i32_add` and `f64_add` are different names, and D144 made
      the arithmetic reach C through them (`m1b-int.md` §I11.4). `Core.Low`
      emits `geng_prim_i32_add` with nothing to work out, and the
      monomorphize-by-representation finding in `harness/spike/FINDING.txt` is
      held up by `Utils.le` and `Basics.fdiv` now — the two that are still
      `comparable` and still kernel.*

      *This item also used to say the M1a Core → C spike is where the numeric,
      `str_*` and `arr_*` groups are first exercised. It was not:
      `m1a-c-spike.md` §X5 kept `@prim` out on purpose, per D81, and hand-wrote
      the C kernel instead — a spike that first rewrites `core` is not a week.*

      *__Built__: every group has its entries (`Canonicalize.Prim`), 162 live
      of 170 codes, and `accept/prim-coverage` holds a program to the table
      (`m1b-int.md` §I21). Ticked 2026-09-18. 163 of 171 since D345's
      `i32_clz`, and 171 of 179 since D348's narrow conversions.*
- [x] **The Unicode table generator** (`unicode.md` U2) and the bundle-size
      measurement of its three tables under R1, at M1b with the `core`
      rewrite. `GraphemeBreakTest.txt` for the pinned version runs in full.
      *Done: the generator and pin are §T16 (D161), the bundle measurement is
      §T18.2 and §T19.2, and `corpus/accept/graphemes` is the test file in full
      (§T19). Ticked 2026-09-13.*
- [x] **`geng.lock` and the `name`-against-directory check** (D76) land with
      the package manager, before the first package is published. *Built
      (`m1b-manifest.md` §MF8, D308–D317), gated by `harness/resolve.py`.
      Ticked 2026-09-18.*
- [x] **JS bundle size under R1.** Monomorphizing everywhere is unmeasured until
      M1b ships and may need a fast follow. Accepted knowingly rather than
      mitigated in advance.
      *__First numbers__ (§G27.5, 2026-09-08). On every corpus case where the
      specializer does anything the emitted program got __smaller__ — −194 bytes
      on `accept/derive-parameterized`, −2 on `accept/constrained-function` —
      because the instance tables and the generic bindings the copies replace
      cost more than two or three small copies do. A program with no classes is
      byte-for-byte unchanged. This does not close the item: `core` has no
      constrained signatures yet beyond `Eq`'s instances, so verb 7's 246 is
      where the question is actually asked and where the table has to be
      produced again. It also does not measure R1's other position, which
      (D126) has no producer to erase.*

      *__Measured again with `core` rewritten, and closed__ (`m1b-classes.md`
      §G47.6, 2026-09-13). Over all 60 accept cases the fork runs, specialization
      changes total bytes by −0.23% (gzip +0.10%), and 49 programs shrink while 11
      grow, by at most 2.3%. With all three passes the median program grows 0.9%
      and the largest 4.9%. The risk this entry accepted is measured, and it is
      small.*

- [x] **Frontend determinism audit.** Every `Map`/`Set` traversal in
      `compiler/src/` that can affect Core output becomes an ordered traversal
      (`core.md` C6). Part of M1a — the golden test is noise without it. *Done
      2026-09-05: `docs/m1a-determinism.md`, with `harness/core-golden.py` as
      its regression net. It found that `Data.Map` was already ordered and that
      the real question is whether each order is **specified**, which is what
      C14 (D79) answers for every list of bindings. One obligation is left
      behind it: the type-variable naming scheme (§T3), which waits on L2's
      elaborator.*
- [x] **A Go host** exercising the embedding handle table under `GOGC=1`
      (`ffi.md` F8). Go is the hardest of the three hosts and should be the one
      proved against early, not the one reached last.
      *Done 2026-10-08 (`m3-embed.md` §EM19): `harness/embed.py` runs a Go
      host under `GOGC=1`, eight goroutines and a collection every eighth
      call, against every pure case's library, and `bench/embed`'s Go host
      makes 256,000 callbacks into Go. It is the host that found D635.*
- [ ] **A source-to-source migration tool** must exist and be trusted *before*
      the first keyword-adding major version, not at it (D61). The parser
      round-trip property of `DESIGN §8` item 3 is its correctness argument —
      which `m1a-fmt.md` §F6 proposes building for `geng fmt` first, since D62
      needs the same property and arrives earlier.
- [ ] **`geng test` must define a single-exported-value convention for test
      discovery** (D65). Forbidding `module X exposing (..)` removes the
      reflect-over-exports idiom, and a test that silently never runs because
      someone forgot an export is the worst failure a test framework has. This
      lands *with* the runner, not after it.
- [ ] **Specialization is written twice**, once in Haskell at M1b and once in
      Geng at M4 (`core.md` C11). The one accepted duplication in the plan.
      *The Haskell half landed 2026-09-08 — `Core/Pass/Specialize.hs`, §G27. It
      is 480 lines, which is the size the M2 port has to be budgeted at.* *It is
      637 lines as of 2026-09-13, after D140's built witnesses and the rest of
      the class work; that is the budget now.*
      *Not M2's after all, and bigger: **874 lines** on 2026-09-22, with
      `Case.hs`'s 656 and `TailCall.hs`'s 177 beside it. M2 did not need the
      port — D382's seam has the BEAM backend read the Core the Haskell passes
      already produced (`m2-seam.md`), so the passes stayed where they were —
      and the port is M4's, with self-hosting. The budget grows with every
      class decision that touches it, so it is measured when it is picked up
      and not before.*

### M1a — the formatter

- [x] **`geng fmt`, canonical and zero-option** (D62), seeded from the existing
      `gren-format`. *Done 2026-09-06, `m1a-fmt.md` §F9.* This was the one
      deliverable that had to ship before an ecosystem exists, because a
      canonical format cannot be introduced after styles do. The seed was not a
      Haskell tool to port but a Gren package (`gilramir/gren-format-lib`)
      depending on the same `compiler-common` the front-end already does, and
      upstream had left a `format` subcommand stubbed and commented out, so
      integration was a dependency line and an uncommented block.
      `harness/fmt.py` was the gate and was in place first, deliberately.
      `geng fmt` takes paths and one flag, `--check`; it does **not** remove
      unused imports (D87); it costs 120 KB and 8 ms of front-end startup; and
      it produces byte-identical output to the standalone tool over the 25 files
      both were run on. The gate now drives it and grew a fourth check, that
      `--check` fails on exactly the files a real run rewrites.

- [x] **The formatter does not edit the program** (D87). *Decided 2026-09-06,
      `m1a-fmt.md` §F9: `--remove-unused-imports` had to become always-on or
      never-on under D62, and never-on, because an always-on version would be a
      second name resolver beside D86's second parser — and one whose
      disagreement with the compiler is silent, since an unused import is
      invisible in Core and `harness/fmt.py` therefore cannot watch it. `gofmt`
      and `goimports` are two commands.*

- [x] **Geng parses its own syntax twice, and it is accepted** (D86). *Decided
      2026-09-06, `m1a-fmt.md` §F5: the Haskell parser `geng make` compiles with
      and the Gren one `geng fmt` reads with are 3,546 and 3,429 lines — two
      parsers, not a parser and a helper — and the duplication is not
      time-boxed. Affordable only because `harness/fmt.py` makes a disagreement
      fail a run, which it did on its first one (§F8, `gren-lang/core#138`) and
      again on the run after that one was fixed (§F10, the `keyword` boundary).*

### M1a — the Core → C spike (done)

- [x] **The Core → C spike** (D22). *Done 2026-09-06, and it answers the
      question D22 asked: __Core carries enough for layout of monomorphic
      code__. `docs/m1a-c-spike.md` §X12–§X15 is what happened and
      `harness/spike/FINDING.txt` is the list — 17 entries `Low` derived from
      Core, 2 it assumed, and __1 Core could not say__. All eight proposals were
      taken; both questions §X11 handed back were answered — §X4's monomorphic
      limit is accepted, and the spike went before C10's serializer.*

      *The one absent entry is D2's. `Core.AST.LIntLegacy` carries an unbounded
      `Integer`, so a literal says neither its width nor — this was the part
      nobody had noticed — its type: the `2` in `x / 2` over `Float` is an
      integer literal in Core, because that is what was written. `Low` takes the
      representation from the node's type and falls back to the literal's shape
      only when the type is still a bare `number`. D2's `LInt` at M1b removes
      it, and the note in `Core.Low.repOfLiteral` is what should be deleted then.*

      *The two assumed entries are C's problem rather than Core's: what a lambda
      captures (Core gives scope and the body; the difference is closure
      conversion) and renaming a join point's parameters (Core has no scope
      constraint; C cannot redeclare in one scope).*

      *Two things the brief did not anticipate. §X3's scalar root was not enough
      on its own — a kernel module is a link node, so reaching `Basics.add`
      reached `Dict`, `Set` and `Array` through the JavaScript that calls back
      into Gren. The spike links with an empty `Core.Program.Backend`, which
      turns every kernel reference into a `missing` entry and is exactly §X5's
      budget; 22 notes became 5. And `mutual-recursion` at 100,000 passed
      __without__ a trampoline, because an 8 MB C stack swallowed the frames —
      the depth is ten million now, which is SIGSEGV without and constant stack
      with.*

### M1a — the Core wire format (built)

- [x] **C10's serializer** — M1a's last unbuilt deliverable, and it is built. `DESIGN.md`'s M1a
      is "define typed Core, lower `Canonical` → Core, __serialize it__, and
      re-target the JS backend onto Core"; three of the four verbs are done.
      *Brief written 2026-09-06: `docs/m1a-wire.md` §B1–§B14, in the shape §J,
      §F and §X took. All ten proposals taken the same day and all three
      questions answered — §B15 is the record and __D88–D91__ are the four that
      got numbers. The schema is `schema/geng/core/v1.proto`, 541 lines,
      written to be read beside `Core.AST`.*

      *The one proposal amended by its answer is __D89__: §B6 argued for a
      sorted string table and a sorted type table from arithmetic, and the
      arithmetic is not a measurement. The flat 1:1 encoding is built and
      measured first, and §B6's sort rule stands for when the tables land.*

      *What the spike bought by going first (§X15): it heard "Core needs a new
      node" and the answer was no. 17 entries `Low` derived, 2 assumed, 1
      absent — and the absent one is `LIntLegacy`'s missing width, which is D2's
      known M1b change. So the node set is safe to pin and exactly one
      constructor is known to be moving (§B10).*

      *The three proposals that change what gets built: __the codec is
      hand-written in each language__ against the `.proto`, because C10's rule 6
      — unknown fields are a hard error — contradicts the proto3 specification
      and no conforming library can implement it (§B4); __a module carries a
      sorted string table and a sorted type table__, because 15,000 expression
      nodes each carrying a type is the dominant term in the file, with the
      sort keyed on the entries' own encoded bytes so that no traversal order
      leaks in (§B6); and __the serializer is load-bearing at M1a__ through
      `GENG_WIRE=1` and a fourth `geng-hs-wire` target, so the corpus runs
      through the bytes rather than a unit test doing it (§B11).*

      *What it does not do: restore the artifact cache. Four comments in the
      fork — `Build.Module`'s `Cached`, `Generate.programCore`,
      `Generate.ownCore` and `Details.loadCores` — all say they are waiting on
      a Core file. This gives them the format; the missing `d.dat` reader is a
      separate upstream defect
      (`docs/upstream/compiler-artifact-cache-is-write-only.md`). __Done since:__
      `m1a-cache.md`, D96–D100.*

      *And what M1a cannot deliver: C10's conformance test itself. It compares
      two serializers and the Geng one waits on `geng protobuf` at M1b. M1a
      delivers what that test will compare — a pinned schema, a pinned
      encoding, and a second codec to compare against (§B13, §B18).*

      *Built 2026-09-06, §B17–§B18. `Core.Wire` and three modules under it,
      1,682 lines in the fork; `harness/wire.py`, 933 lines here, most of which
      is a second codec driven by the schema alone. Six gates now:
      `run.py` is 80 case-runs with `geng-hs-wire`, `repl.py` 15/15, and
      `wire.py` decodes and re-encodes 63 distinct modules and refuses ten
      authored malformed files with both readers.*

      *__D89's answer, and it refines §B6 rather than confirming it.__ 3,088,805
      bytes for 63 modules, of which __80.2% sits under a `Type`__ — §B3 called
      that and was right. But the largest line is not type structure: it is
      `ModuleName` at __45.6% of the whole file__, because a `TCon`'s head is a
      `QualName` is a `ModuleName` is `gren-lang` + `core` + `Basics` written
      out, tens of thousands of times. __Names are 69% of the file and type
      structure is 19%__, so a string table alone recovers most of what there is
      to recover and a type table is a second, smaller win. Spans, which §B3
      worried about, are 6%.*

      *__What the second codec found on its first run__: the schema version's
      varint was not held to rule 2. It is written and read outside the `Module`
      message — the point of a version stamp — and so outside
      `Core.Wire.Decode`, in a nine-line reader that did not check minimal
      encoding. Nothing else in the format has a second reader and nothing else
      had the bug.*

      *__What the corpus cannot reach__ (`harness/wire/COVERAGE.txt`): 13 of 21
      expression nodes, 7 of 7 patterns, 4 of 9 literals. Seven nodes have no
      producer at M1a — `EPrim` per D81, the four specialization nodes per R1,
      and `EJoin`/`EJump`, which have producers but which a __pre-pass dump
      cannot contain by C11__ whatever `GENG_CORE_PASSES` says. `ECrash` has a
      producer the corpus does not use. All eight are round-tripped by hand in
      `tests/Core/WireSpec.hs` instead, which also covers `Manager`, `Port` and
      `Main` — the three declarations C17, C18 and C19 added after C10 was
      written. The fork's suite is 215 examples.*

      *__The interning decision is taken: D92, §B19.__ Strings are interned —
      a per-module table in ascending UTF-8 byte order, with every former
      `string` field a 1-based index into it — and the type table waits on a
      second measurement, which is the order D89's number argued for rather than
      the order §B6 proposed. Schema version 2. __3,088,805 bytes to 1,484,152,
      a 52% cut, and the table costs 3% of what remains.__*

      *The second measurement then says what neither §B3 nor §B6 anticipated:
      __the dominant cost is now a name's shape and not its letters__.
      `ModuleName` and `QualName` are 47.3% of the file as pure framing — key,
      length and three varint indices for a message that occurs tens of
      thousands of times — ahead of type structure at 28.5% and spans at 14%.
      So __the next table is qualified names, not types__, which only a
      measurement could have said. Not taken; §B19 ranks the three candidates.*

      *Two smaller things it settled. C10's __rule 3 stopped being vacuous__:
      three fields became `repeated uint32` and are now packed. And __tags are
      reused across the version bump__, which sharpens §B10 rather than
      breaking it — the version stamp is checked first and is a hard error, so
      no reader sees version 1's tags, where D91's case keeps the same wire type
      and so still needs a fresh one.*

      *__And the qualified-name table after it: D93, §B20.__ Schema version 3,
      and __1,484,152 → 922,056 bytes, 70% below the flat encoding__, with both
      tables together costing 4.9%. §B19 ranked this first; §B6 had ranked it
      nowhere, because the cost it removes — a name being a nested message —
      did not exist until the string table removed the letters.*

      *Two things D93 settled that D92 had left implicit. __The sort rule is
      stated over the content, not the encoded bytes__: a string's encoding is
      its content, so byte order was both, but a `QualName`'s encoding is four
      varints and their widths would decide the order. And __the derived
      `Ord QualName` is not that order__ — it compares the module before the
      package — which is C6's hazard exactly, so the comparator is written out
      in both codecs. Strings got away with the derived instance only because
      `Ord (Utf8 t)` is byte order, which was checked rather than assumed.*

      *The one bug was the tables' dependency on each other: the name table's
      entries index into the __string__ table, so collecting a qualified name
      has to collect its four strings. That is also why the string table is tag
      1 and the name table is tag 2.*

      *__The third measurement puts §B6's original proposal genuinely first.__
      Type structure is 56.3%, spans are 22.5% (unmoved at 207,224 bytes through
      all three versions — its share tripled and then doubled by everything
      around it shrinking), and names are down from 47.3% to 4.0%. `Type` and
      `TCon` are near-equal at 209,428 and 203,240, which says the `oneof`
      wrapper costs as much as what it wraps. §B20 ranks the three candidates;
      none is taken.*

      *__And the type table after it: D94, §B21.__ Schema version 4, and
      __922,056 → 477,949 bytes, 84.5% below the flat encoding__. The corpus's
      83,566 type occurrences are 4,084 distinct types, which is what §B6 said
      a type table was for and what took four measurements to get to.*

      *__§B6 decided one thing on reasoning and the measurement reverses it.__
      Entries are __hash-consed__, not whole: a nested type is an index into the
      same table. §B6 said the sharing inside a type was small and that
      hash-consing would cost the reader a second pass. The sharing inside a
      type is __4.4×__ — 183,612 bytes of table against 41,430 — and the reader
      needs one pass, because ordering entries __by height__ is both the
      topological order hash-consing needs and the first key of the sort. A
      forward reference is then a hard error like any other bad index.*

      *The order is __(height, then the constructor's tag, then the member's
      fields left to right, each list by its length and then elementwise, every
      leaf as its index)__. Comparing a leaf by its index is still D93's rule —
      an order over the content — because each table before this one is sorted
      by its own content, so index order is content order. Length-prefixing each
      list is what makes the key injective, without which two different
      `TForall`s flatten to the same integers.*

      *__D95 · Spans are deltas, and the first of the five versions that is not a
      table.__ §B22 priced five candidates rather than arguing them, and __a span
      table loses 9.4%__: 86.7% of spans are distinct, so interning — which had
      worked three times running — is the wrong tool, and a number said so rather
      than an intuition. §B23 is the record. `Span` is deleted as a message and
      its five fields are inlined into `Expr` and `Binder`, four of them
      `sint32` deltas; `Expr`'s 21 `oneof` members moved up four tags. Schema
      version 5, and __477,949 → 340,122 bytes, −89.0% against the flat
      encoding__. Spans went 207,224 → 70,967, 11.65 → 3.99 bytes each, and
      1,327 of them now cost nothing at all.*

      *__Three bases, not one, and that is what §B22 did not think to price.__ It
      proposed the start against the enclosing span and the end against the
      start; that is one of 108 assignments and it is fifth, at 80,013. The
      winner is 70,967 and it treats rows and columns differently, because they
      are predicted by different things: __91.6%__ of spans end on the row they
      begin on, so `end_row` goes against the span's own start, while a span's
      width in columns is essentially never zero (0.3%) and __29.0%__ of spans
      end in the column the enclosing span ends in, so `end_col` goes against
      that. The tidy scheme — every coordinate against the enclosing span's
      matching one — is the worst of the four real candidates, at 82,120.*

      *__C6's question, answered.__ A parent-relative span was the first thing in
      the format whose meaning depends on where it sits, and it is legitimate:
      only `Expr` and `Binder` carry a span, so the enclosing one is a property of
      the message tree and not of a traversal, and rule 1 delivers it before
      anything that needs it — the reader stays one pass. §B22's candidate C, an
      absent span meaning "the same as the enclosing one", is __not__ taken:
      inlined, absence already means a real span, 1,327 spans are it and 5 of
      those are not their enclosing span, so the rule would have made five values
      unwritable for bytes the right bases had already collected.*

      *__What is left has no dominant item__, which is where this stops: the
      message tree's own framing is 43.4% and is what a length-delimited protobuf
      message per node costs, spans are 20.9%, and the three tables are 13.1%,
      12.2% and 10.4% of a file that is already as small as its content.
      `harness/span-model.py` and `harness/wire/SPANS.txt` are deleted, D95 having
      been taken.*

      *Nothing is open behind it: __the artifact cache__ was the last thing
      waiting on the format, and it is built — `m1a-cache.md`, D96–D100.*

- [x] **The artifact cache reads what it writes** (D96–D100, `m1a-cache.md`).
      Every build wrote artifacts into `<project>/.gren/<key>/` and no build read
      any of them back, so there was no incremental build at all: a rebuild with
      nothing changed cost what a cold one cost, because it was one. The four
      comments C10 was owed are answered, `d.dat` has a reader, and the seventh
      gate is `harness/cache.py`.

      *__Keyed on content and not on time__ (D96). The frontend solves the
      dependency graph and hands the builder every byte it will compile before
      the build starts, so the question "is this the same source" is asked of the
      bytes. `touch` stops invalidating; two edits inside one filesystem
      timestamp tick both do; and stock's `containsLocalDeps` special case — no
      caching at all for a project with a filesystem-path dependency —
      disappears, because such a dependency's sources are fingerprinted like any
      other's. `Gren.Fingerprint` is a byte count and a 64-bit FNV-1a (D97), and
      it says plainly what it is not.*

      *__Core gets files, in C10's format__ (D98): `.grenc` per project module,
      `c.dat` for the dependencies'. Core is not given a `Binary` instance to
      suit the cache — it has a format of record and a gate, and a second
      encoding here would be a format nobody checked. `Extras` loses
      `ArtifactsCached`, so `Details.loadCores` is total and `Generate`'s
      `fromMaybe Map.empty` — which stood exactly where a missing module would
      have produced a silently smaller program — is gone as a type rather than
      as a comment.*

      *__Content is not the only reason to recompile__ (D99). `Details.Local`
      regains `_lastChange`/`_lastCompile`, which upstream removed a month after
      the `d.dat` reader and which the `NOTE` above the declaration still
      describes. Without them, a module compiled for one entrypoint is served
      stale after a second entrypoint's build moved an interface it depends on —
      three builds, and nothing about anyone's bytes says so.*

      *__Measured, and the cost is a constant while the saving is not__ (§A6, at
      `-O2`). A cold build pays about 175 ms more, in every project, because that
      is the dependency artifacts and the dependency set does not vary with
      project size; a warm one saves 19% at ten own modules and 47% at five
      hundred. Break-even is 5.1 builds at ten and 0.6 at five hundred. Of the
      175 ms, essentially all of it is __encoding the dependencies' Core to
      C10__ — the first time the wire format has been on a build's critical path,
      which is what D90 asked for and had not yet cost anything. Writing
      `.grenc` measured as free.*

      *Still open, and priced rather than argued: the dependency artifacts are
      the same bytes for every project with the same package versions and the
      same compiler, and they sit in the __project's__ cache, so every project
      and every fresh checkout pays the 175 ms. They belong in the package cache
      (§A9), which is roughly where stock kept them before that half was removed
      too.* — __taken the next day, below.__

- [x] **A compiled package is the machine's, not the project's** (D101–D102,
      `m1a-cache.md` §A10). `i.dat`, `c.dat` and `k.dat` are deleted. One file
      per package version, at
      `~/.cache/gren/<artifact key>/artifacts/<author>/<name>/<version>/<fingerprint>.dat`,
      holding that package's interfaces, its Core in C10's format and its kernel
      chunks — so the 175 ms is paid once per machine rather than once per
      project and once per fresh checkout.

      *__The name is a Merkle fingerprint__ (D101): a package's name, its
      version, every byte of its sources, and the fingerprints of the packages
      it was compiled against, length-prefixed and in ascending order. That is
      what dissolves the two questions §A9 said the decision had — nothing has
      to identify a package __set__, because a package's artifacts depend on
      that package and on what it was compiled against and the number says
      exactly that; and a local-path dependency needs no special case, because
      its sources are in its own fingerprint and D96 had already made sure the
      compiler is handed them. Adding a dependency to a project recompiles that
      dependency and nothing else.*

      *__What is cached is what compiling the package produced__, before the
      project has a view of it. `addInterfaces` privatizes a package the project
      depends on only indirectly, which is a fact about the project; caching the
      privatized map would let a project that depends on `url` directly hand its
      view to one that does not. Files are written by rename, which nothing in a
      project's own cache needed and a directory every build on the machine
      writes does.*

      *__One path through `load`, not two__ (D102). `reuse` read `d.dat` and the
      three files and returned; `verifyDependencies` compiled everything. The
      path that skipped `verifyDependencies` was the path that could not notice
      a package it had not compiled, and it is gone: every build reads or builds
      each package. `Header` loses its foreigns, which are derived from the artifacts
      and were only stored because the skipped branch had no artifacts to derive
      them from. A project that loses `d.dat` now recompiles its own modules and
      reads its dependencies for nothing.*

      *__What is left__ (§A11): nothing evicts anything — a content-named file
      whose content changed is left behind, and every rebuild of the fork gets a
      fresh `artifactKey` and a fresh directory. Stock has the same problem with
      `packages/` and neither has a `gren clean`.*

### M1b — `Int` is 32-bit, and three more integer types

- [x] ~~**D2, and it is a class change before it is a width change**~~ —
      **done 2026-09-11** (`docs/m1b-int.md` §I10–§I20; D143–D154, and D63).
      All six of §I8's steps. `Int` is 32-bit and wrapping on every backend,
      every arithmetic rule in `arithmetic.md` is written at the type it is
      about, the four types exist with every instance and every A10 conversion,
      a literal takes its width from its type and can say so with a suffix, a
      literal the type cannot hold is a compile error, `Core.AST.LIntLegacy` is
      deleted, and `int64-migration.md` M5's table is in the code.

      *__The measurement that says it is finished__ is not in this repository's
      corpus: `harness/spike/FINDING.txt`, the Core → C spike's record of
      everything `Core.Low` had to compute that Core could not say, reads
      __`absent — 0`__. Its one entry was "the width of an integer literal",
      found by six of the seven spike programs. `harness/wire/COVERAGE.txt`
      says the same thing from the other side: `Literal.literal` is __8 of 8
      encoded, 0 the corpus cannot reach__, where it was 8 of 9 with `i32` at
      zero.*

      ***Step 1, `@prim`, landed 2026-09-09 (§I10, D143)*** and closed
      `m1a-lowering.md` L4's `EPrim` half. The attribute parses in both
      frontends, is refused outside `core`
      (`corpus/reject/prim-outside-core`), is checked against `Core.Prim`'s
      table by __inferring the declaration's body against it__ rather than by a
      comparison written by hand, lowers to an eta-expanded `EPrim`, and has
      JavaScript. `Bitwise.and`, `.or`, `.xor` and `.complement` are the first
      four `core` functions written that way, and
      `gren-lang/kernel:Bitwise.and` left the linked programs' `missing` list —
      `ffi.md` F7's `Bitwise.js` row starting to come true. __The table is
      partial on purpose__ (D143): the integer, float and conversion groups
      have entries because their types are mechanical, and `str_`, `arr_`,
      `bytes_`, `tr_`, `bt_` and `task_` have none because C13 does not say
      what they return. The rule for the remaining steps is that __an entry
      lands with the Geng type it names and its JavaScript lands with its
      entry__.

      ***Step 2, `Num` grows methods, landed 2026-09-10*** (§I11, D144).
      `class Num a where add, sub, mul, negate`, with `instance Num Int` over
      the `i32` primitives and `instance Num Float` over the `f64` ones, and
      the three kernel functions deleted. **`corpus/accept/int-wrapping` is
      green on every fork target** — `2147483647 + 1` is `-2147483648`,
      `negate minInt` is `minInt`, and `Math.abs` needed no edit because it is
      `-n` and `negate` wraps. `harness/spike/int-arith`'s divergence is
      deleted too: the C spike and the JS backend agree on wrapping now.

      *__D144 is the decision it took__: a closed class is passed a witness like
      an open one. The no-witness property was a fact about `Num` having no
      methods, not about being closed, so `Can.witnessOrder` is deleted and
      `contextOrder` is the only list. What "closed" still means is the
      membership table in `Type.Class` — `members`, one list, with `admitsAtom`
      a lookup in it — and that only `core` may write an instance, which
      `Canonicalize.Module` now checks in both directions it can.*

      *__What it spends__ (§I11.2): §G32.3's licence for an unannotated __value__
      to publish an inferred numeric constraint. `zero = 0` takes §0's default
      and is an `Int`. That is one row of `accept/inferred-constraint` and every
      REPL session — `harness/repl.py` went from 4/20 agreeing with stock to
      0/20, because a bare numeric entry prints `42 : Int` where stock prints
      `42 : number`. A __function__ still keeps its inferred context, which is
      §G33's line and is visible three lines apart in the same session.*

      *__What it cost to keep fast__ (§I11.3): `basicsCall`'s `add`/`sub`/`mul`/
      `negate` entries are deleted, and a general rule replaced them — a
      saturated call to a binding whose whole body is one primitive emits the
      primitive. Without it `x + 1` would be two calls instead of one. It also
      deletes `bitwiseCall`'s four entries, which were step 1's leftover
      duplication.*

      ***Step 3, the other three classes, landed 2026-09-10*** (§I12, D145,
      D146, D147). `class Integral` and `class Fractional` in `Basics`,
      `class Bits` in **`Bitwise`**, with an instance each and A3's total
      division, A4's clamped shift count, A7's negative exponent and A11's
      `divFloor` all written in Geng over the primitives. `^` joined `Num`, so
      the loose end step 2 left is closed. **The three corpus cases §I8 promised
      turned green** — `int-remainder-by-zero`, `int-mod-by-zero`,
      `pow-negative-exponent` — and two more were written because the work
      produced them: `shift-count-saturates` and
      `random-is-the-documented-pcg`. Three backend tables are deleted
      (`bitwiseCall`, `mathCall`, and `basicsCall`'s `fdiv`/`idiv`), and the C
      kernel lost its last suffixed arithmetic name.

      *__D145 is where a closed class lives__: where its operators are declared,
      which makes three of the four `Basics`'s. `Bits` has no operators and one
      disqualification — its methods are named `and`, `or` and `xor`, which are
      `Basics`'s `Bool` operations — so it is `Bitwise`'s, and every spelling
      users already write is unchanged. `remainderBy` and `modBy` left `Math`
      for `Basics` because a method lives in its class's module; `abs` did not,
      because it is already generic and one body beats six.*

      *__D146 amends `classes.md` §1.2's "closed classes pay no superclass
      cost"__: true at a concrete type, false at a rigid variable, and the
      difference is D144's witness. `f : Integral a => a -> a` may not say
      `x + x`; a function wanting both writes `(Num a, Integral a) =>`, exactly
      as §1.3 has `(Eq a, Ord a) =>`. `Type.Class.reduce` and `entails` are
      deleted — a reduction that fired would have dropped the witness `+`
      projects out of, which is §G43.3's failure shape a third time.*

      *__What step 3 found__ (§I12.5): __stock Gren's `Random` is not the PCG it
      documents.__ `peel`'s multiply by `277803737` is a float64 multiply on a
      32-bit state, the product reaches 2^59, and the low bits are gone before
      `>>> 22` reads them. A6's wrapping `*` is `Math.imul` and keeps them, so
      the fork's stream is the algorithm and stock's is an approximation —
      verified against an independent BigInt implementation, not against either
      compiler. `docs/upstream/core-random-multiply-loses-low-bits.md` was
      **filed 2026-09-11 as
      [core#146](https://github.com/gren-lang/core/issues/146)**. It was found by a corpus case written to say
      nothing had changed, which is the lesson: __write that case anyway__, and
      __a divergence is a question about the other side's callers__, not only a
      row. `accept/int-wrapping` had held the same fact since step 2 and nobody
      had asked what in `core` depended on the wrong answer.*

      *__What it cost the corpus__ (§I12.6): `int-remainder-by-zero` and
      `int-mod-by-zero` lost their `stock-gren` column and are
      `requires: ["classes"]`, because `remainderBy` changed module and stock
      cannot compile the source at all. `pow-negative-exponent` kept its,
      because `^` is an operator and is spelled the same whatever its method
      does. __Write a case against an operator where one exists__ — steps 4–6
      are the broad API migration and this is how it goes dark.*

      ***Step 4, the four types, landed 2026-09-10 in half*** (§I13, D148,
      D149, D150). `Int64`, `UInt32`, `UInt64` and `Float32` are Gren types;
      every instance `classes.md` §1.2 promises is written; and each width has a
      module holding its bounds and its conversions to and from `Int`.
      `accept/sized-integer-widths` is 56 rows and
      `accept/float32-single-precision` is 19. The line drawn was that a width
      can be *entered and left from `Int`*, which is what
      `int64-migration.md` M5's whole table needs.

      ***A10's sized-to-sized pairs landed the same day*** (§I14, D151):
      the six ordered pairs among `Int64`, `UInt32` and `UInt64`, as fourteen
      functions, with `accept/sized-to-sized-conversions` at 42 rows. **D151
      says where a conversion lives when D150 is silent** — D150's "the module
      of the non-default type" decides nothing when both types are non-default,
      so a conversion lives in the module of the type it **produces** and is
      named `from<Source>`, and `to<Target>` exists only because `Int` and
      `Float` have no module for a `from` to live in. **What is left of step 4**
      is A10's last shape: `truncate`/`round`/`floor`/`ceiling` at each of the
      four integer widths, saturating, with `NaN -> 0`.

      *__What it measured__: `core` gained fourteen functions and no primitive —
      90 `@prim` declarations before and 90 after, by a count that recomputes as
      87 (§I15.2). `Core.Prim`'s table was sized
      from the six types rather than from what `core` had used, so every
      crossing existed; three of these pairs had already been written as private
      helpers of §I13's `Int` conversions, because those conversions at 64 bits
      __are__ compositions of the sized-to-sized ones. A table of raw machine
      crossings composes, so a surface that looks combinatorial is mostly
      naming.*

      ***A10's float-to-integer family landed 2026-09-11, and step 4 is
      done*** (§I15, D152). Sixteen functions —
      `truncate`/`round`/`floor`/`ceiling` at each width, from `Float` only —
      nine `@prim` declarations naming five table entries that already existed,
      no new entry in `Core.Prim` and no compiler change.
      `accept/float-to-integer` is 59 rows. **D152 says `Int`'s four
      stay in `Math`**, where every version of Gren and of Elm has kept them,
      and that is D150's and D151's standing exception rather than a new one:
      `Int` has no module, which is the only reason a `to<Target>` name exists
      at all.

      *__What it measured__: the surface that looked combinatorial was mostly
      naming, for the third time this milestone (§I14.2 twice over). There are
      three implementations behind sixteen names — `Math` and `Int64` write the
      rounding and the saturation out, `UInt32` narrows `Int64`'s answer
      because its whole range is inside one, and `UInt64` borrows `Int64`'s
      below `2^63` and handles the band above it by subtracting the modulus and
      reinterpreting. That last one needs no `f64_to_u64_trunc` because
      __every double at or above `2^63` is already an integer__: the spacing up
      there is 2048, so all four roundings are the identity and only the
      conversion is left.*

      *__And it found a hole no gate could__ (§I15.4): `Math.round`,
      `.floor`, `.ceiling` and `.truncate` were one kernel call each, so after
      §I13 made `Int` 32-bit, `Math.round 1.0e30` was a value typed `Int`
      holding `1e30` and `Math.round (0 / 0)` held a `NaN`. `stock-gren` cannot
      disagree — there an `Int` is a double and the answer is right — so the
      differential harness is blind to it and D2's own text is what catches it.
      __A hole the harness cannot see is one a decision has to name.__*

      *__The `NaN` test comes before the bounds tests, and A2 is why__
      (§I15.3): A2's `Ord Float` is a total order that puts a `NaN` above every
      number, so `x >= maxValue` is `True` for one and a conversion that checks
      its bounds first saturates a `NaN` to `maxValue` instead of answering
      `0`. This is the total order's first bill — §G29.3 wrote it to stop a
      `Dict Float v` losing keys — and the rule is that code branching on a
      `Float` says what it does with a `NaN` first.*

      ***Step 5 is done*** (§I16 and §I18, D153 and D154, 2026-09-11). Both of
      D86's parsers carry a numeric literal exactly, at every value D2 admits,
      which is what had to stand in front of `42i64`; and both read `42i64`,
      `42u32`, `42u64` and `1.5f32`. *(Superseded by D359, 2026-09-19: the suffix
      is retired for `(42 : Int64)`, `expr-annotation.md` §EA12.)* **D154 is that a suffix is a type
      ascription written on the literal** — accepted wherever the annotation
      would be, on whatever the literal is written as, with the type checker
      rather than the grammar deciding whether the combination means anything.
      So `42f32` is a `Float32` for the reason `42 : Float` types, and `1.5i64`
      parses and is a `TYPE MISMATCH`, which keeps D86's two grammars free of
      type knowledge and so free of a fifth place to drift.
      `corpus/accept/suffixed-literals` is 28 rows and `inspect` renders R5's
      suffixed forms at three of the four widths. **What is left of D2 is step
      6, the flag day.**

      *__Q1's answer — a literal pattern takes its width from the scrutinee__,
      and a suffix pins it (§I18.2). The type half is four lines. Underneath it
      was a second defect the first one had been hiding: `Generate.CoreJS`'s
      `patternLiteral` turned every integer width into a JavaScript number, so
      `42n === 42` was `false` and an `Int64` literal pattern compiled and
      matched nothing. Nobody had been able to write one, so nothing had ever
      asked the backend to emit one. __When a frontend restriction is lifted,
      look for what it was preventing anyone from testing__, not for what it was
      protecting against.*

      *__And the finding__ (§I18.4): `Core.Lower.Literal.int` named `Int64`,
      `UInt32` and `UInt64` and let `Float` and `Float32` fall through to
      `LIntLegacy`, so `one : Float32 = 1` was a pre-D2 `Int` in the IR. It is
      invisible on JavaScript, where both are a double, so every observable gate
      was green over it; `core-golden` had been recording `1int` under a
      `Float32` annotation since §I13. Adding the two rows moved eight recorded
      cases and six `core` module hashes. __§I17.5 had predicted that Core would
      not move and said that if it did, something had been misunderstood — and
      that is the value of writing the prediction down.__*

      *__D86's third shape is closed__ (§I17.1, §I18.6): `chompExponentHelp`
      was the one exit from `Parse.Number` with no `isDirtyEnd` check, so the
      Haskell parser read `1.5e10f32` as an application while the second parser
      refused the file. Every exit goes through one `endOfNumber` now. It also
      makes `1.5e10x` a syntax error where it used to be an application —
      nothing writes that shape, checked, and the second parser has always
      rejected it, so the two grammars converged rather than one narrowing.*

      *__`syntax.md` S5's own example of the range rule was inside the range__
      (§I18.7): "the suffix does not change the range rule: `3000000000u32` is
      an error" — and `3000000000` is a perfectly good `UInt32`. Corrected to
      `5000000000u32`. It was caught not when the sentence was written, nor when
      §I17 surveyed the suffix and quoted it, but when the corpus case needed a
      row for the value a width cannot hold. __A specification sentence is
      checked by trying to write the test for it.__*

      *__`Inspect Float32` is registered rather than written__ (Q4, §I18.5):
      R5's `1.5f32` is the shortest digits that round-trip as a __single__, and
      `String.fromFloat` gives the double's — `0.1 : Float32` would have been
      pinned into a corpus case as `0.10000000149011612f32`. It lands with
      Ryu's single-precision variant — which it did, a day later
      (`m1b-ryu.md` §Y14, D156). The three integer instances are not free
      the way a derived one is: they are __called__, and
      `link/inspect-format.txt` went from 178 bindings to 226. A dead instance
      is free (§G42.2); a called one is a dependency (§Y10).*

      ***Step 6, the flag day, landed the same day*** (§I19 and §I20). The API
      migration first — `Time.Posix` to `Int64` with a new `Duration`,
      `Random.Seed` to `UInt32`, and `node`'s file-shaped signatures — because
      D63's range check would otherwise have failed on `core`'s own timestamps;
      then the check on at every width, then `LIntLegacy` deleted.
      `corpus/reject/literal-out-of-range` is one row per width plus a pattern
      and a suffixed literal; `accept/time-past-2-to-the-31`,
      `accept/duration-arithmetic` and a seventh row on
      `accept/random-is-the-documented-pcg` are M6's obligations.

      *__The range check is a phase of `Compile`, not of the lowering__ (§I20.1),
      which is where §I8.3 put it. The lowering has no way to report an error
      and its result is lazy, so a check there would be an `error` call or one
      that sometimes did not run. What the __solver__ contributes is a new
      `CLiteral` constraint modelled on `CNode`: it carries no obligation and
      exists only to pair a literal's region with the type the solver gave it,
      which is the one thing a later phase cannot reconstruct — §N9 says a
      pattern literal has no node id and no recorded type, and a pattern literal
      is half of what D63 checks.*

      *__S5's parenthesised half is not implementable and is withdrawn__
      (§I20.2). It said `-(2147483648)` should still be an error;
      `Canonicalize.Expression` discards `Src.Parens`, so by the time a type
      exists — and a type is what decides which range to check — the two
      spellings are one tree. Both compile. It is the better rule anyway.*

      *__Folding the `Negate` into the literal made nine programs smaller__
      (§I20.3). §I16.4 registered that `-9223372036854775808` reached the right
      answer by wrapping twice; the lowering folds now, so a negative literal is
      one `ELit` and `Int64.minValue` is its digits rather than
      `Bitwise.complement maxValue`. Nine of the corpus's link reports lost two
      bindings each: __writing a negative number used to link `negate` into your
      program.__*

      *__And `Math.maxSafeInteger` was a lie the flag day made loud__ (§I19.5).
      It was typed `Int` and returned 2^53 − 1, which stopped being an `Int` the
      moment an `Int` became 32 bits (§I15.4 registered it). It is a `Float` now
      — it describes what a `Float` holds exactly, which is R2's territory — and
      its four call sites were all using it as `Int`'s maximum under another
      name. __It forced a packaging change__: `gren-lang/compiler-node` was the
      last vendored tree still taken from the registry, so a `core` signature it
      used could not be changed at all. It is a `local:` path now. __A vendored
      checkout that is not wired in is not vendored__; it is a copy nobody
      reads, and the first change that needs it is when you find out.*

      *__A fifth D86 disagreement, found by survey__ (§I20.5):
      `Compiler.Parse.Pattern.topLevelParser` read a pattern's number with the
      sign-accepting parser, so `geng fmt` formatted a `-42 ->` that `geng make`
      refuses with a message of its own. `corpus/reject/negative-literal-pattern`
      holds both halves. (Since Dnene139 both read `-42 ->`, `syntax.md` S11.) That is the fourth of the five found by reading rather
      than by a gate, and all of them have been in __the number parsers__.*

      *__What D2 leaves__ (§I20.7): D149's hole at a rigid variable, which the
      range check shares and which wants a `fromInt` method or a witness
      projection; a float literal is not range-checked, because S5's rule is
      about integers and "too large for a `Float`" is an infinity rather than a
      value the type cannot hold; and the `Negate` fold is integers only,
      because a float carries its digits as text.*

      *__D148 says where a closed class's instances live__: in the module that
      declares the class, because `Canonicalize.Module` checks coverage there
      and `Basics` cannot import a module that imports `Basics`. So the four
      types are declared in `Basics`, twelve instances are `Basics`'s and four
      are `Bitwise`'s, and the four modules hold the bounds and the conversions.
      __§I8.2's supporting example was wrong__ — `String` declares its own type
      rather than re-exposing one, nothing in `core` re-exports an imported
      type, and none of it was needed: `Basics` is a default import, so `Int64`
      is in scope unqualified without `import Int64`.*

      *__D149 was not in the plan and is not optional__: a numeric literal takes
      its width from its solved type. `1 : Int64` has to be the JavaScript `1n`,
      and the old lowering emitted `1` — a `TypeError` at the first arithmetic,
      which is loud, and at `Float32` it would have been __silent__, since the
      double `0.1` in a `Float32` is a different number from the binary32
      nearest a tenth. A float literal is `Fractional a => a` now rather than
      `Float`, which is a type-checker change and which `classes.md` §0's
      defaulting rule had already described a milestone before the variable
      existed. `harness/wire/COVERAGE.txt` went from "4 of 9 literal
      constructors encoded" to "8 of 9"; the one left is the flag day's.*

      *__The hole D149 leaves is registered__: a literal whose type is still a
      __variable__ has no width, so `f : Num a => a -> a` saying `x + 1` gets an
      `Int` value at every member. `Math.abs` is `core`'s only such function and
      it survives by accident — JavaScript's `<` compares a BigInt to a number
      numerically and `<` is all it asks; `===` would not, and `1n === 1` is
      `False`. See the item below.*

      *__D150 names the direction rather than inventing two modules__:
      `Int64.toInt`, not `Int.fromInt64`. A10 wrote the second spelling and
      there is no `Int` module and no `Float` module — those types are
      `Basics`'s, imported unqualified by every program, so `Basics.fromInt64`
      would be a bare `fromInt64` in everyone's namespace. It is also fewer
      names: the two spellings are one function. The saturating conversion keeps
      the plain name and the low-bits one says `Wrap`, which is the `Time` bug
      class D2 exists to end.*

      *__What it measured__ (§I13.5): replacing a monomorphic helper with a
      generic one converts resolved method calls into witness projections, so
      the witness __records__ it needs stop being droppable. A7's
      square-and-multiply written once over `//` and `remainderBy` put
      `Integral Int` in the linked set of __every program that says `+`__ —
      eight bindings and five record fields in the smallest program in the
      corpus, to reach a guard against a divisor of `2`. Handing the raw
      primitives in instead costs one binding and one field everywhere and five
      more in the program that actually uses `^`. __Check which classes a
      generic helper needs before reaching for the convenient one.__*

      *The paragraphs below are the survey as written, and steps 5 and 6 are
      unchanged by steps 1 to 4.*

      *__The IR is finished and the language has none of it__ (§I1), which is
      §G1's shape one layer down. `Core.Prim` has `IntType = I32|I64|U32|U64`,
      fifteen `IntPrim` operations, every conversion and every sized literal,
      all with wire codes. Meanwhile `Int64`, `UInt32`, `UInt64` and `Float32`
      are declared in __no `core` module__; `42i64` is `WEIRD NUMBER`, measured;
      ~~`@prim` is unknown to the frontend; `EPrim` has no producer~~ (step 1,
      2026-09-09); and `Integral`, `Fractional` and `Bits` do not exist —
      `Type.Class.Class` is one constructor.*

      *__The crux is one line of `core`__ (§I3, and it is built as of §I11).
      `class Num a` had __no methods__, and `add`/`sub`/`mul` were
      `Num a => a -> a -> a` implemented by a single kernel function, `a + b`. That works only because a JavaScript
      `Int` and `Float` are both doubles. After D2 `add` at `Int` is
      `(a + b) | 0`, at `Float` is `a + b`, at `Int64` is
      `BigInt.asIntN(64, a + b)` — so `Num` grows methods and its six members
      grow instances, which is the shape verb 7 already ran for `==` and `++`.
      __That makes D2 a class change before it is a width change__, and it is
      not what D2's register row suggests.*

      *__The API migration is the small half__ (§I6). M1's rule keeps almost
      everything `Int`: about a dozen signatures move, against 339 occurrences
      of `Int` in `core` and 61 in `node`. All the ones that stay change
      __meaning__, which is the work.*

      *__The flag day is pre-wired__: `Core.AST.LIntLegacy` holds a pre-D2 `Int`
      as an unbounded `Integer` and its own comment says it is removed at M1b
      and why it is a separate constructor — deleting it is a compiler error at
      every site rather than a silent widening. 36 occurrences across 18 files.*

      *__The three questions are answered__ (2026-09-09, in review).
      __`core` writes the instances__: ordinary `class … where` and
      `instance … where` declarations over `@prim` bodies, so D2 reuses what
      §G15–§G27 built rather than adding machinery. "Closed" then means three
      rules and only the first is new — `core` alone may write one (§8.3
      already refuses a third party; a first-party package that is not `core`
      is the new refusal), membership stays `Type.Class.admitsAtom`'s table
      because §0's defaulting rule asks it before any instance exists, and
      __the table and the instances must agree with nothing checking that__,
      which is §G43.3's lesson and wants a check while there are two members.*

      *__Four new modules__ — `Int64`, `UInt32`, `UInt64`, `Float32` — with the
      types still in `Basics` the way `Int` and `Float` are, because `Num a`
      and the defaulting rule name them. A10's conversions are three names per
      lossy pair and that surface needs somewhere to live.*

      *__The flag day converts with a range check__ rather than rejecting the
      source first: the `LIntLegacy` sites become compile errors and an
      out-of-range literal is `corpus/reject/literal-out-of-range`. Rejecting in
      the parser cannot express D63's rule that the check folds a directly
      enclosing `Negate` — `-2147483648` is two tokens there and one value only
      after canonicalization. __The check did not go where this said either__
      (§I20.1): `Core.Lower.Literal` has no error channel and its result is
      lazy, so it is a phase of `Compile` reading a new `CLiteral` the solver
      records.*

      *__The order__ is §I8's six steps, and the shape of it is that steps 1–3
      (`@prim`; `Num` with methods and `Int`/`Float` instances; then
      `Integral`/`Fractional`/`Bits`) turn all four corpus cases green
      __before any new type exists__ — the hard part and the broad part kept
      apart.*

- [x] **A numeric literal at a rigid type variable has no width** (D149;
      *decided 2026-09-13 as D170: `Num` gains `fromInt` and the literal is
      elaborated through the witness, `m1b-classes.md` §G48.2 listing what the
      build needs; __built 2026-09-13, §G49__, with D172 for the pattern half
      and D157 split out below as what is left of the blocker*;
      `m1b-int.md` §I13.3, 2026-09-10). The body of `f : Num a => a -> a` that
      says `x + 1` compiles the `1` as a JavaScript number at every member,
      which is right at `Int`, `UInt32` and `Float32` and is a `BigInt` type
      error waiting at `Int64` and `UInt64`. Nothing closes the variable:
      `classes.md` §0 defaults an **ambiguous** one and a rigid one is not
      ambiguous, and `Num` has no `fromInt` for a witness to carry.

      `core` has exactly one such function, `Math.abs`, and it works by
      accident: JavaScript's `<` compares a BigInt to a number numerically and
      `<` is the only thing `abs` asks. `==` would not — `1n === 1` is `False`
      and `Eq Int64`'s method is `===`. **A polymorphic literal is numerically
      right and representationally wrong**, and `===` is where that shows.

      Two candidates. **`fromInt : Int -> a` as a `Num` method**, which is
      Haskell's `fromInteger` and is correct — the cost is that a literal at a
      rigid variable becomes a witness projection the elaborator has to be
      taught to insert, which nothing in `Type.Resolve` does for a literal
      today. Or **refuse the literal**, which costs `Math.abs` and every
      generic numeric helper a user might write. Suffixed literals (step 5) do
      not touch this: a suffix *pins* a width and this is a literal that has
      none.

      ***The hole is larger than this item said, and Ryu's port found it***
      (`m1b-ryu.md` §Y13, 2026-09-11). It is not only the body of an
      `f : Num a => a -> a`. It is **any binding with no annotation whose type
      generalizes to `Num a => a`** — `let one = 1` inside an ordinary
      monomorphic function, or a top-level `shared = 1`:

      ```gren
      plain : UInt64 -> UInt64
      plain x =
          let
              one =
                  1
          in
          x - one
      ```

      That compiles, emits `var one = 1`, and throws `TypeError: Cannot mix
      BigInt and other types` the first time it runs. Nothing defaults `one`,
      because defaulting closes an *ambiguous* variable and this one is used —
      at `UInt64`. So the blast radius is a line a user writes without
      thinking, at four of the six numeric types, and the failure is a runtime
      crash.

      ***A third candidate, which the inferred case answers on its own, and it
      is D157 as of 2026-09-12*** (`classes.md` §0.3): **do not generalize a
      value binding whose type carries a class constraint** — the monomorphism
      restriction, which Haskell has for this exact reason. Then the use site
      fixes the width, a binding nothing fixes is genuinely ambiguous and
      `classes.md` §0's defaulting already closes it at `Int`, and what it costs
      is that a binding used at two widths becomes an error — the honest answer
      while `Num` has no `fromInt`. It does not touch the rigid case, which
      still wants one of the two candidates above.

      *__What D157 turned out to be__ is not a new rule but the reversal of one
      exemption. D137 already refuses to generalize an argument-less unannotated
      definition's constrained variable when the class is __open__, because a
      witness costs a parameter and a value would become a function; it exempted
      the closed numeric half on the grounds that a closed constraint passes no
      witness, "so nothing about the value's shape would change". D2 spent that
      sentence: a closed constraint picks a __representation__, D149 reads it off
      the solved type, and a generalized variable has none. So the rule gets
      shorter rather than longer — an argument-less unannotated definition
      generalizes no constrained variable at all — and the fork's own comments
      say where it lands: `Type.Solve.generalize`'s last block does the
      generalizing, `Type.Solve.defaultStuck` already closes what no use pins
      (its `rank /= noRank` test is exactly what protects a generalized
      `let n = 1` today), and `Core.Lower.Literal` does not move.*

      ***The failure is not always a crash, and that is worse*** (`m1b-ryu.md`
      §Y15.3, 2026-09-12). The paragraph above says "the failure is a runtime
      crash", which is the lucky half of `1n === 1` being `False`. The unlucky
      half is a comparison that merely answers wrong. Ryu's `scaleUp` and
      `scaleDown` build their result as an unannotated `base = { …,
      lastRemoved = 0, … }`; the record generalizes over the one field a bare
      literal reaches, the literal is lowered at `Int`, and the emitted
      JavaScript holds `0` where every neighbouring `UInt64` holds `0n`. Then
      `lastRemoved == 0` is `0 === 0n`, which is *false* rather than fatal, a
      flag that should have stayed set is cleared, and **the round-half-to-even
      rule in the shortest-round-trip printer became unreachable**. 750 of
      3,401,741 doubles and 8.4 million of the 2^32 singles rendered with a
      wrong last digit, through two gates that could not see it (§Y15.5).

      So the blast radius is not only a crash on a line a user writes without
      thinking. It is a silently wrong answer in a function whose entire
      purpose is to be identical on every backend.

      ***What is left of this item***, after D157 was written up: the **rigid**
      half, which is what its title says and what the two candidates above are
      for, and **D157's implementation**, which is decided and unbuilt and wants
      a review first because it changes what typechecks. Its cases are written
      and skipped — `accept/constrained-binding-monomorphic` is the twelve rows
      a use site has to pin and `reject/binding-used-at-two-widths` is the cost —
      both naming the feature `constrained-binding-monomorphic`, which no target
      declares. Ryu's port still works around the defect with six annotations —
      `mmShift` at both widths and `base` in all four scaling functions — each
      with a comment saying the annotation is load-bearing, and they are what
      should come out the day the fork has the feature.

      ***Built as D170*** (`m1b-classes.md` §G49, 2026-09-13). The rigid half
      is closed: `Num` has `fromInt`, `Fractional` has `fromFloat`, a literal
      at a type variable is `Type.Resolve.literal`'s method use, and
      `Specialize` folds it back into the literal once it knows the instance.
      `accept/literal-at-a-type-variable` holds it at all six widths on every
      fork target, with and without the passes. The survey found the same hole
      in __patterns__, which `fromInt` cannot reach: `when x is 1` at an `Int64`
      under `Num a` answered `False`, and a literal pattern at a `Float` stopped
      the compiler. Both are refused as __D172__ (§G49.7). §G48.2's fifth
      question, whether D157 stays, is answered yes (§G49.8): a value that takes
      a witness is a function, and D157's own case still throws on the new
      compiler. So the inferred half is its own entry now, directly below.

- [x] **D157 is decided and unbuilt, and it is the M1b blocker** (`classes.md`
      §0.3, `m1b-classes.md` §G49.8, 2026-09-13). What D170 leaves of D149's
      hole is every literal that reaches its use through an __unannotated value
      binding__: `let one = 1` used at a `UInt64`, `base = { …, lastRemoved =
      0 }` in Ryu, and `let one = 1` inside an annotated `Num a =>` body, where
      `one` generalizes over a variable of its own and never sees the witness.
      Measured after D170: `accept/constrained-binding-monomorphic` throws
      `Cannot mix BigInt and other types` on both pipelines, and so does
      `plusOne : Num a => a -> a` written with a `let`. The rule, and where it
      goes in `Type.Solve.generalize`, are in §0.3; its two cases are written and
      skipped under `constrained-binding-monomorphic`. With it built, D172's one
      misjudged shape goes too (§G49.7), and Ryu's six load-bearing annotations
      can come out.

      *__Built 2026-09-13__ (`m1b-classes.md` §G50). A `CRestrict` around an
      argument-less definition's `CLet` tells `Type.Solve.generalize` to give its
      constrained variables the enclosing rank. `defaultStuck` now sweeps the
      environment as well, which the build found it had to (§G50.2). Both
      cases pass on every fork target, `plusOne`'s `let` answers at `Int64`, the
      D172 shape compiles, and Ryu's six annotations are deleted. The literal
      half of D149 has no open entry left.*

- [x] ~~**Neither parser can carry a literal D2 admits**~~ — **done
      2026-09-11** (D153, `m1b-int.md` §I16). Two ceilings, one on each side of
      D86, and step 5 could not start with either standing.

      `Can.Int` held a machine `Int` (§I13.6), so `9223372036854775808` — one
      past `maxBound :: Int` — could not survive canonicalization even though
      its negation is a perfectly good `Int64`, and every `UInt64` above
      `2^63 - 1` was out of reach the same way. `Compiler.Parse.Number` read a
      decimal literal with `String.toInt`, whose result is the **host** `Int`, a
      double — so it was wrong above `2^53` and silent about it, and `geng fmt`
      wrote the wrong number into the file (§I14.5, `m1a-fmt.md` §F12).

      **D153 is that a parser does not decide what number a literal is**: it
      carries one at unbounded precision, an `Integer` where the host has one
      and the source **text** where it does not, and the narrowing happens at
      the lowering from the solved type. Which is D149 read backwards — if a
      literal takes its width from its type then nothing before the solver may
      have picked a width already, and both parsers had.

      *__The second parser cannot hold a value even now__, and that is the part
      worth keeping: no Gren type spans `Int64.minValue` to `UInt64.maxValue`,
      so D2's four new types do not help it and text is the only carrier there
      is. The formatter therefore does no arithmetic on a literal at all — a
      decimal prints as written and a hex is normalised by upper-casing and
      unpadding its characters — which is exact at every width and shorter than
      what it replaced.*

      *__What it did not fix, and what did__: `-9223372036854775808` compiled
      after §I16 but as `negate` of a literal that wrapped to the bottom and
      wrapped back (§I16.4). D2's flag day folds a directly enclosing `Negate`
      in both the range check and the lowering (§I20.3), so it is one literal
      now and `Int64.minValue` is its digits rather than
      `Bitwise.complement maxValue`. `gren-lang/core#134` was never this — that
      was the 24 values just below `2^53`, it is fixed, and this range was
      explicitly out of its scope.*

- [ ] **`gren-format-lib`'s own test suite cannot build in this checkout**
      (`m1b-int.md` §I16.3). `tests/run-tests.sh` is that package's main gate —
      fixtures, AST equivalence, idempotency, the divergence index — and its
      test application pins published `gren-lang/core` and builds with the
      stock compiler, which cannot parse the class syntax `compiler-common` has
      carried on the `geng` branch since §I10. It fails identically with the
      working tree stashed, so it is not any one change's doing; it has simply
      been dark for a while and nothing said so. **What it costs**: an edit to
      the formatter is covered by `harness/fmt.py` over the corpus and by
      nothing finer — which is the right gate for how `geng fmt` is used and
      says nothing about the divergence catalogue, the idempotency fuzzing or
      the fixture suites.

      ***The first estimate of the fix was wrong and is corrected here.*** It
      said "a `gren.json` and a script", on the theory that the test
      application only had to point at the fork's `core` and build with the
      fork's `app` the way `build_front_end.sh` does. **It cannot stop there:
      D131** (`m1b-classes.md` §G29.4) **says a published package does not
      compile against the rewritten `core`** — "a package written against magic
      type variables is a package written against a language the fork no longer
      has, and there is no version of `core` that is both" — and this test
      application has **six** published dependencies besides `core`:
      `gilramir/gren-argparse`, `gilramir/gren-diff`,
      `gilramir/gren-unit-node`, `gren-lang/node`, `gren-lang/parser` and
      `gren-lang/test`. `node` is already vendored; the other five would each
      have to be checked and, where D131 bites, vendored and ported the way
      `node` was. That is the package-set work D131 predicted, one level above
      where it first landed, and it is not a thing to do in passing.

      **So it is not scheduled against a step**, and the recommendation is to
      leave it that way until something needs it: the formatter work left in
      D2's step 5 is a suffix on a literal, which `fmt.py` sees, and the suite's
      value is in layout — comments, nesting, the divergence catalogue — which
      nothing is currently changing. It should be done before the next piece of
      work that changes formatter *layout*, and it is a milestone-sized item of
      its own when it is.

      *Something did need it, and most of it is bought (`m1a-fmt.md` §F18,
      2026-09-19). Geng's own syntax was the formatter layout change this item
      was waiting for. `vendor/gilramir/gren-format`'s CLI is a `geng.toml`
      application built by the fork, `gren-diff` is vendored and ported, the
      CLI's own suite is 92 tests in `harness/suites.py`, and
      `harness/fmt-fuzz.py` is the eleventh gate: the library's idempotency
      fuzzer, both halves of the matrix with its comment axis and
      `gen-random.py`, over Geng's syntax, at 1,852 s. What is still stock is
      the library's own test **application** (`tests/gren.json` and the
      published dependencies behind it), so the AST-equivalence and
      divergence-catalogue runs that go through it are the part left — a
      narrower item than the one written above.*

- [x] **`core`'s own test suite cannot build in this checkout either**
      (`m1b-str.md` §T21.4, found 2026-09-12). `core/tests` pins published
      `gren-lang/test` 5.0.0, whose `MicroDictExtra.updateWithDefault` is
      `UNCONSTRAINED TYPE VARIABLE` against the fork's `Ord`-keyed `Dict` — D131
      again, one package over. It fails identically at `core`'s `HEAD`. Nothing
      had said so, and D8's step 6 deletes twelve of its tests; the corpus is
      the gate that actually runs. The fix is the item above's: vendor and port
      `gren-lang/test` (and `test-runner-node`) when something needs the suite.
      *Both are vendored and ported (`m1b-test.md` §TS6, 2026-09-17). `core`'s
      suite has not been built against them.* *__Done__ (§TS7, 2026-09-17):
      `core/tests` is a `geng.toml` application on the ports and passes 731,
      where stock ran 741 at the pin, every difference accounted for, and
      `harness/suites.py` runs it as a gate (D327). It is **805** since §TS10
      added 74 tests for what the coverage survey found, and the gate holds it
      to that count.*

- [x] ~~**`Math.maxSafeInteger` and `Math.minSafeInteger` are typed `Int` and
      hold `±(2^53 - 1)`**~~ — **done 2026-09-11** with D2's flag day
      (`m1b-int.md` §I19.5), which is where §I15.4 said it belonged. They are
      `Float` now, which is what they describe: the largest integer a `Float`
      holds exactly (R2). **All four call sites were using one as `Int`'s
      maximum under another name** — `String.Regex`'s three unbounded counts,
      `gren-format-lib`'s empty-range sentinel and `compiler-node`'s
      `maxColumns` — and each is `2147483647` behind a named constant now.

      *__It forced a packaging change__, and that is the part to carry forward:
      `gren-lang/compiler-node` was the last vendored tree the fork still took
      from the registry, so a `core` signature it used could not be changed at
      all. It is a `local:` path now, like `core`, `node`, `compiler-common` and
      `gren-format-lib`. __A vendored checkout that is not wired in is not
      vendored__ — it is a copy nobody reads, and the first change that needs it
      is when you find out.*

- [x] **The C kernel has no primitive at the three new widths**, and that is
      correct until a spike program needs one (`m1b-int.md` §I13.7). §X5 makes
      the kernel budget "only names the linker reports as missing", so writing
      `geng_prim_i64_add` before a program calls it fails `spike.py` rather than
      passing it. The C is `int64_t` and `uint32_t` and is not interesting; the
      work is the spike program, which is one module under `harness/spike/` and
      an authored `expected`.
      *Ticked 2026-10-20 with the evidence `m3-closeout.md` §CL4 gives (§CL31): `geng_prim.h` has `geng_prim_i64_add` and the
      rest (§NA22, D505).*

### M1b — `String` is opaque, and `Char` is a codepoint

- [x] **D8, C8 and U2 — verb 7's second half** (`docs/m1b-str.md`, surveyed
      2026-09-12; **all six steps done 2026-09-13** — step 6 surveyed in §T20,
      its prerequisite in §T21 (D163), the parser rewrite and the family's
      deletion in §T22 (D164), and `String.Regex` leaving `core` in §T23
      (D165)). The survey measures what is
      true
      today, names the four questions that block it (§T9) and proposes six
      steps (§T10): `Char` becomes a codepoint on JS and goes first and alone;
      `compare` becomes codepoint order; an index becomes a codepoint index; the
      three Unicode tables and their generator arrive cheapest-first; graphemes
      with `GraphemeBreakTest.txt`; and the `*Units` family leaves, which is a
      rewrite of `String.Parser.Advanced`'s offset model.

      *__What the survey found__ (§T2): `firstIndexOf`, `lastIndexOf` and
      `indices` answer in UTF-16 code units while every function that takes an
      index takes a codepoint index, so the obvious composition is silently wrong
      for any string with an astral character before the match. Inherited from
      stock, the same mistake as `core#130` — which upstream fixed on the
      consuming side only — and not in the tracker.
      `corpus/accept/string-index-units` records it on all five targets and
      `docs/upstream/core-string-index-functions-return-utf16-offsets.md` is the
      report, __filed 2026-09-12 as core#148__.*

      *__And what it found that is not a defect__: `Core.AST` already carries
      `LChar !Int32` and `Generate.LowC` already emits `INT32_C`, so the IR and
      the C spike agree with C8 and the JS backend does not — a `Char` there is a
      one-character string with a dev-mode `String` box. Nothing compares them,
      because no spike program has a `Char` in its output. And the 14 `str_*`
      primitives are declared with wire codes and produced by nothing: `core`
      declares 100 `@prim`s and every one is arithmetic, which is the same
      position `debug_log` is in (§G46.5).*

      *__Step 1 is done__ (§T12, D159, 2026-09-12), which closes the second
      half of that paragraph: a `Char` is a codepoint on JS, the dev-mode box is
      deleted along with `Gren/Kernel/Char.js`, and `Char.toCode` __is__ the
      `char_to_i32` primitive — so two of the declared-and-unreachable
      conversions are live and one `missing` line is off every link summary.
      `Char.fromCode : Int -> Maybe Char` is C8's signature, which turns
      `accept/char-fromcode-invalid` green after it had been skipped by every
      target since the corpus was seeded. It also came with an answer the survey
      had not listed: __`Ord Char` is codepoint order now__, for free, because a
      codepoint is a number — `accept/char-compare-codepoint-order` is the new
      case and `stock-gren` is alone in its `divergence.txt`. Steps 2 and 3 are
      next and are independent of each other.*

      *__§T9's third question is answered__ — yes, first and alone — and its
      other three are untouched: the parser's offset model, which Unicode
      version to pin, and what `Cli/Report.gren` should call.*

      *__Step 2 is done__ (§T13 measured it, §T14 built it, 2026-09-12). One
      instance body and one kernel function: `Ord String` names
      `Gren.Kernel.String.compare` instead of `Gren.Kernel.Utils.compare`, and
      that one is a surrogate test on both strings, native `<` when neither has
      one, a unit scan and `codePointAt` when either does — 2.5× the wrong
      answer's cost against the obvious unit scan's 9.2× on keys with a long
      shared prefix, which is the shape a compiler's `Dict String v` holds.
      `accept/string-compare-codepoint-order` named all five targets and names
      `stock-gren` alone now, the same shape and the same upstream defect
      (`core#143`) as the `Char` half. Everything that orders a `String` routes
      through the class method, so `<`, `Array.sort`, `Dict` and `Set` came with
      it and nothing else was edited. Not `str_cmp`: §T6 still says D8 does not
      produce the `str_*` primitives, and this one would force a decision about
      its return type that step 2 did not need. `bench/js_string_cmp.js` gained
      a fuzz against `Array.from` — 457,600 pairs, which is what makes the
      transcription into the kernel trustworthy rather than merely argued.
      __Steps 3 and up remain__, and step 3 is independent of everything done so
      far.*

      *__Step 3 is done__ (§T15, D160, 2026-09-12), which closes `core#148` in
      the fork: `firstIndexOf`, `lastIndexOf` and `indices` answer codepoint
      indices, so an index that comes out of one can be handed to `slice`.
      Signatures and Core are unchanged — the same three kernel names, different
      bodies — and no `link/*.txt` moved. The conversion is a pair-counting regex
      rather than an interpreted loop (20 µs against 180 on a 30 KB source with
      astral characters in it), and `indices` converts every match in one pass
      rather than one pass each. `accept/string-index-units` names `stock-gren`
      alone now.*

      *__D160 came out of it, and a second upstream report__: a match that does
      not land on codepoint boundaries at both ends is not a match, so
      `firstIndexOf`, `contains`, `startsWith` and the rest all refuse half of a
      surrogate pair (§T15.4). Reachable through `sliceUnits`, which is what
      `accept/string-index-surrogate-half` uses — and that case caught the fork
      checking only the *start* of a match, which is the natural mistake.
      `docs/upstream/core-string-matches-half-a-surrogate-pair.md` is the report
      for stock's half of it, __filed 2026-09-12 as core#150__.*

      *__Step 4 has its pin and its first table__ (§T16, D161, 2026-09-12).
      §T9's second question is answered: __Unicode 17.0.0__, vendored under
      `vendor/unicode/17.0.0/` by `scripts/ucd.sh` against checksums in
      `scripts/ucd-pins.tsv`, with `scripts/unicode-tables.py` generating
      `Unicode` and `Unicode.Tables` into the `core` fork in
      `scripts/ryu-tables.py`'s shape, `--check` and all. The checksum is the
      pin and the URL is not. All three tables are generated; the `White_Space`
      one has a reader, so `trim`, `trimLeft`, `trimRight` and `words` are Geng
      now and `str.trim()` and the `/\s+/` split are out of
      `Gren/Kernel/String.js`. `accept/string-trim-whitespace` names `stock-gren`
      alone, which makes it __three of the four cases that were red on every
      target__ when the survey was written; `string-case-mapping` is the fourth.*

      *__And the pin disagrees with a host on the machine that made it__: the
      devbox node 22 carries ICU 78.3 and Unicode 17.0, the system node 18
      carries ICU 74.2 and Unicode 15.1. Two runtimes, one machine, two answers.
      That is U2's argument as a fact rather than a prediction.*

      *__A second upstream report came out of it__, __filed 2026-09-12 as
      core#151__: `words ""` is `[ "" ]` on stock — one word, and that word is
      empty — because `str.trim().split(/\s+/g)` funnels every whitespace-only
      input into `"".split`. It is a defect rather than a choice because `words`
      drops empty pieces everywhere else, so every caller may assume a word is
      non-empty. `docs/upstream/core-words-of-nothing-is-one-empty-word.md`, with
      `~/prj/gren-bug-reports/2026-09-12-words-of-nothing` as the reproduction.
      Five rows in `accept/string-trim-whitespace` hold it, beside the rows that
      hold the whitespace divergence, because `trim` and `words` read one table.*

            *__§T4's table was short by two__ (§T15.5). `String.Parser.Advanced` also
      calls `String.firstIndexOf` and `String.indices` on unit slices and adds
      the result to a unit offset, which step 3 would have broken silently in
      `geng fmt`. They moved to `Gren.Kernel.String.indexOfUnits` and
      `indexesUnits`, kernel-private, so the exposed `*Units` family stays at
      five and §T9's first question — the offset model — is still open and still
      step 6's.*

      *__Step 4's second table is done__ (§T17, 2026-09-12). `toUpper` and
      `toLower` are Geng, over 688 uppercase delta runs and 677 lowercase ones
      plus 103 multi-codepoint entries, and `toUpperCase()`/`toLowerCase()` are
      out of the kernel. `accept/string-case-mapping` names `stock-gren` alone,
      which makes it __all four of the cases the survey opened with as red on
      every target__. U6's "a character assigned in the pinned version's most
      recent release" row could finally be written and is two rows — U+A7CE and
      the astral U+16EA0, both new in 17.0 — and `accept/unicode-version` is new
      beside them, the first corpus entry that is __expected__ to change when the
      pin moves. ASCII is one case-mapping run in each direction and the
      generator __checks__ that rather than assuming it, which is what makes the
      3× fast path an optimization rather than a second copy of the property.*

            *__Step 4 is finished__ (§T18, 2026-09-12): three tables, three readers,
      one generator, one pin. `Inspect.escape` asks the category table instead
      of testing `code < 0x20 || code == 0x7F`, so __R5's "non-printable" is a
      definition rather than an approximation__ — U2's eight general-category
      classes — and five of those eight used to print as themselves. U+00A0 is
      the one worth naming: a no-break space looked exactly like a space in the
      output of the one tool whose job is to make values visible.
      `accept/inspect-nonprintable` is new and was green the first time it ran,
      which is worth something because it was written against U2's list of
      classes and not against the implementation. One class is in the table and
      unreachable from any corpus source: `Cs`, because a `\u{D800}` escape is
      what the two frontends disagree about.*

      *__And R1's bundle number is measured__ (§T18.2), which U2 had owed since
      it was written. All three tables reachable is __34,166 B, 20.1% of a
      169,828 B program__; U2's estimates were low by about 2.4× because they
      counted entries rather than digits. What is __not__ wrong is R1 itself: a
      table with no reader is genuinely absent from the output, at the value
      granularity U2 assumed and nobody had checked. The measured 14 bytes an
      entry is a number step 5 gets to choose a representation with, which is
      the one thing §T5's estimates could not give it.*

            *__Step 5 is done__ (§T19, D162, 2026-09-12). `String.graphemes`,
      `graphemeLength` and `foldlGraphemes` are UAX #29's sixteen rules in Geng,
      and `corpus/accept/graphemes` is `GraphemeBreakTest.txt` for the pinned
      version — 766 lines, in full, __generated from the file__ (both halves,
      by `scripts/unicode-tables.py`) and green on the four fork targets the
      first time it ran. `accept/grapheme-api` is the hand-written case beside
      it, for the twelve things a file of boundaries cannot ask — starting with
      the empty string, which is where `words` had its upstream defect.*

      *__The three properties are one table__ (§T19.1), packed three values to a
      range, because a segmenter asks all three of nearly every character and
      three tables would be three searches. And __half of that table was
      arithmetic__: 798 of its 1,631 ranges were Hangul syllables the UCD writes
      out one at a time and Unicode §3.12 defines as a rule, so D162 computes
      them and the generator checks all 11,172 against the file before dropping
      them. 28,669 B of table becomes 14,305 B — __the grapheme tables are
      14,682 B, 8.9% of a 165,518 B program__, which is the last of U2's four
      size estimates and the only one that came in near it.*

      *__And the fork is faster than the host, for the first time in this work__
      (§T19.3). The specialized `graphemeLength` of a 1 KB paragraph is 60 µs
      against `Intl.Segmenter`'s 280 µs, where §T16.2 had `trim` at 10× node's
      own. The honest reading is that the comparison is against an __API__ —
      `Intl.Segmenter` allocates an object per segment — rather than against
      ICU's algorithm. The same measurement says three quarters of
      `String.graphemes` over that paragraph is `Array.pushLast` copying, which
      is the registered `pushLast` defect at four times the cost of the work
      around it.*

      *__And two things registered on the way, neither of them step 2's work__:
      six kernel functions no `.gren` file names — `_Utils_lt`/`le`/`gt`/`ge`,
      `_Array_sort`, `_Array_sortBy` — dead since D131 made `Ord` a class and
      `sort` became `sortWith compare` (§T13.1); and `_Utils_cmp`'s array walk,
      which is now unreachable from Gren, because the four instances that still
      name `Utils.compare` (`Ord Int`, `Ord Bool`, `Ord Char`, `Ord Float`'s
      non-NaN branch) all hand it a number or a boolean and take its first line
      (§T14.4).*

      *__Step 6's parser half is done__ (§T22, D164, 2026-09-13).
      `String.Parser.Advanced` reads an `Array Char` that `run` builds once, and
      its offset, its column and what a predicate sees are all codepoints.
      `unitLength`, `getUnit`, `foldlUnits`, `foldrUnits` and `sliceUnits` are
      deleted, and no `target = "js"` package receives them, because after the
      conversions nothing calls them. `geng fmt` on the largest source in the
      tree went from 1.02 s to 0.87 s. The census came out short a third time:
      `takeLast` and `dropFirst` in `String.gren` itself used `unitLength` as a
      slice end.*

      *__And it found two upstream defects and a corpus gap__. No corpus case
      ran a `String.Parser` at all, and `accept/parser-codepoint-offsets` is
      the one that does now. On stock it shows the column after `😀` depending
      on which combinator consumed it, and `chompUntilEndOr` reporting a column
      one short at the end of input after a newline. Both are new, and both were
      filed 2026-09-24:
      `docs/upstream/core-parser-column-counts-code-units-in-token.md`
      (`core#158`) and
      `docs/upstream/core-chompuntilendor-column-one-short.md` (`core#157`).*

      *__What is left is `String.Regex`, and it has a caller__ (§T22.6):
      `compiler-common`'s `Parse/Variable.gren` asks `\p{Lu}` and `\p{Ll}`,
      which means the host's Unicode version decides what a letter is.
      Removing `Regex` needs a letter table (151 ranges at 17.0.0), and first a
      check of whether the two frontends already disagree about title-case
      letters.*

      *__Done__ (§T23, D165, 2026-09-13), and the check found more than it was
      looking for. The two frontends disagreed about seven of thirteen names,
      in two ways. `compiler-common` refused `Lt`, `Lm` and `Lo` letters that
      the Haskell frontend accepts, which is upstream's defect too and a third
      report waiting for review. The Haskell frontend refused letters assigned
      after Unicode 15, because it asked GHC. One generated table, from the
      pinned 17.0.0 and 1,900 ranges long, now goes into both frontends.
      `String.Regex` is deleted, and nothing else named it.
      `accept/identifier-letters` is green on all five targets, and
      `accept/identifier-letters-unicode-17` on the four that have the pin.*

- [x] **A `\u{...}` escape may name a surrogate, and the two frontends now
      disagree about it** (§T12.4, 2026-09-12). The Haskell parser accepts
      `"\u{D800}"` and emits a lone surrogate — the "related question" at the end
      of `docs/upstream/compiler-u-ffff-becomes-a-surrogate-pair.md` — and
      `compiler-common`'s parser refuses it as of step 1, because it asks
      `Char.fromCode`, which is C8's `Maybe` now. So `geng fmt` rejects a source
      `geng` compiles.

      Nothing fails today: no source in the corpus or in the five vendored trees
      contains such an escape, which is also why the disagreement is registered
      rather than urgent. D8 says where it ends up — an opaque `String` with a
      codepoint API cannot hold half a surrogate pair, so the escape leaves the
      language rather than one parser — and that makes it a **syntax decision**
      (*but see §T22.3: with the `*Units` family gone, `Json.Decode.string` of a
      `\uD834` escape still yields a lone surrogate, so a program can hold one
      whatever the source syntax allows*)
      (`syntax.md`) and not a parser bug. What the old `compiler-common` code
      did is worth keeping in view when it is decided: it looked for U+FFFD
      coming back from `Char.fromCode` and called that the failure, which
      accepted every surrogate and crashed with a `RangeError` on anything past
      `0x10FFFF`.

      *That question had an answer in it.* U+FFFD is what **Elm**'s
      `_Char_fromCode` returns out of range; Gren's rewrite to
      `String.fromCodePoint` dropped the guard and kept the doc comment, so
      stock `Char.fromCode -1` throws from a function that is total in its type
      — invisibly, because a crashing program exits zero (`compiler#385`).
      `docs/upstream/core-char-fromcode-throws-out-of-range.md` is the report,
      reproduction `~/prj/gren-bug-reports/2026-09-12-char-fromcode-range`,
      **filed 2026-09-12 as core#149**. C8's `Maybe` is Geng's answer and predates the
      discovery by a milestone.

      *__Decided and built as D167__ (`m1b-str.md` §T24.1, 2026-09-13). The
      Haskell parser refuses a surrogate escape with the same `BAD UNICODE ESCAPE`
      as one past `10FFFF`, so the two frontends agree. `reject/escape-surrogate`
      is the case, under a new feature `scalar-value-escapes`. `Json.Decode` still
      produces lone surrogates, so D160 stays.*

- [ ] **`geng/regex` does not exist** (`portable-core.md` P2, P9;
      `m1b-str.md` §T23.4, 2026-09-13). `String.Regex` left `core` with no
      caller left in the tree, so nothing is broken. But a Geng program has no
      regular expressions, and the reviewer has agreed that Geng needs an
      engine of its own. It starts as a survey, the way M1b's pieces have. The
      questions to settle: which dialect; Unicode classes over the same pinned
      tables as `core`, since U2's argument applies to `\p{L}` exactly as it
      did to `\p{Ll}` in `compiler-common`; and whether matching is linear
      time or backtracking, and how backtracking is bounded if it is.

- [x] **Three places in the Haskell tree still ask `Data.Char` what a letter
      is** (§T23.2, 2026-09-13). `Parse/Variable.hs` reads the pinned table
      since D165, so the parser no longer does. What is left:
      - `builder/src/Build.hs:1059` accepts a module name with `Char.isUpper` and
        `Char.isAlphaNum`, which are Unicode and at GHC's version.
        `compiler-common`'s `Compiler.ModuleName` uses the ASCII `Char`
        predicates, so the two may already disagree about a module name with a
        non-ASCII letter in it. That has not been probed.
      - ~~`terminal/Repl.hs` uses `Char.isAlphaNum` to classify a line.~~
        *Gone with the REPL (D410): `terminal/` holds `Main`, `Command`,
        `Make`, `Docs` and `Package/`.*
      - `Reporting/Render/Code.hs` uses `Data.Char` only to colour a name in an
        error message.

      None of them decides what a program means. **Two** places since
      2026-09-21, and the `Build.hs` one is still the one to probe.

      *__Probed__ (`m1b-str.md` §T24.5, 2026-09-13), and it found a different
      problem. `Build.hs`'s check is unreachable from `geng make`. The rule that
      matters is `compiler-node`'s `Compiler.Outline`: source file names must be
      ASCII letters and digits with no `_`, so `module A_b`, `module A中` and
      `module Ǆa` parse but no project can contain them. Stock 0.6.6 is the same.
      Which rule module names should follow is __a language decision for the
      review__. The leaning is ASCII module names, refused by the parser with a
      reason, because a module name is a file name and file systems disagree about
      Unicode normalization.*

      *__Decided and built as D171__ (`m1b-str.md` §T25, 2026-09-13): ASCII module
      names, refused by both parsers at the declaration. What remains here is
      `Build.hs`'s `isGoodName`, which `geng make` does not reach, and the REPL's
      and the error renderer's `Data.Char` calls.*
      *Closed 2026-12-29 (`m4-self-host.md` §SH94): that tree is gone.*
- [ ] **The formatter carries a second, hand-written definition of
      "printable"** (§T19.5, 2026-09-12). `gren-format-lib`'s
      `Formatter/Logical/LiteralFormat.gren` decides whether a `\u{...}` escape
      may be spelled as the character itself, and it does it from ranges written
      out by hand — `isControlOrFormat`, `isSeparatorOtherThanSpace`,
      `isSurrogateOrPrivateUse`, `isNoncharacter` — whose comment says they were
      checked against **Unicode 15.0**. `Inspect` now answers the same question
      from U2's generated table at **17.0.0** (§T18).

      Two copies of one property is the thing U2 exists to prevent, and this one
      is not a hypothetical: the two sets already differ. The formatter exempts
      U+3000 on purpose (its divergence #35, and the argument for it is good),
      and it emits an *unassigned* codepoint verbatim where U2 escapes it,
      because "a table of every assigned code point is not worth shipping in a
      formatter" — which was true when it was written and is what
      `Unicode.Tables` is now.

      Not fixed here, and the reason is structural rather than a matter of time:
      `Unicode.Lookup` is **not exposed** from `core` (`gren.json` exposes
      `Unicode` and its version alone), so no package can read the table. Three
      things would have to be decided together — whether the lookups become
      public API, whether the formatter's U+3000 exemption survives contact with
      a shared definition, and whether a formatter is allowed to depend on the
      Unicode version at all, since a pin bump would then reformat sources.

- [x] **Every node program ships the 10 KB lowercase table for a five-letter
      ASCII string** (§T17.3, 2026-09-12). `gren-lang/node`'s
      `Node.platformFromString` and `archFromString` call `String.toLower` on
      `process.platform` and `process.arch`, which since §T17 reaches the
      Unicode case-mapping table. Measured with `--optimize`: 10,632 bytes of
      table in a program whose own subject is `String.trim`, which is **7.3%**
      of it, and 23,845 bytes — 15.3% — in one that uppercases.

      R1's dead-code elimination is not the problem and is doing exactly what
      U2 assumed: `upperRuns` is *absent* from the first program and
      `nonPrintableRanges` from both. The problem is the sentence U2 wrote —
      "the cost lands only where the function is used" — being read as a
      reassurance when the function is used one package over, on `"linux"`.

      Three ways out, none taken yet because each is a decision rather than an
      edit. **Delete the calls**: `process.platform` and `process.arch` are
      documented lowercase, so the `toLower` is defensive and buys nothing —
      but it is a second vendored package's semantics and it is only these two
      call sites, not a rule. **An ASCII-only entry point**, which is a `core`
      API question and starts the "two spellings of `toLower`" argument U2
      exists to end. **Or nothing**, and R1's number is what it is. The
      measurement is here so the choice is made against a number.

      *__Done__ (`m1b-str.md` §T24.3, 2026-09-13): the first of the three ways out.
      Both `toLower` calls are deleted from vendored `node`, since `process.platform`
      and `process.arch` are documented lowercase. A node program that trims a string
      went from 139,079 B to 123,593 B with `--optimize`, and `lowerRuns` is no
      longer in it.*

- [x] **`a < b` at `Int` allocates a closure per comparison when the specializer
      is off** (§T16.2, 2026-09-12). `a < b` emits
      `A2(Basics$lt($i$Ord$Int), a, b)`: the dictionary application builds a
      fresh `F2` on every comparison, and the comparison itself is a kernel call
      answering an `Order` value that is then tested. A CPU profile of
      `String.words` over a 1 KB paragraph puts 6% in `Basics.lt` and
      `Ord Int`'s `compare`, 24% in `A2` and 15% in the collector, and the same
      program built with the specializer is **2.3 to 2.6× faster**.

      Nothing is wrong: §G27's specializer is exactly what erases this, and
      `geng-hs-passes` runs it. What the measurement adds is a number where
      there was none, and the sentence it supports — **`geng-hs`, the target
      with no passes, is a differential-testing pipeline and not one to ship
      anything from.** It is registered here rather than fixed because the fix
      already exists; what is missing is a decision about whether specialization
      is a default rather than a pass, which is a `core.md` question and not
      `m1b-str.md`'s.

      *__The runtime cost is measured__ (`m1b-classes.md` §G47.5, 2026-09-13). With
      no passes, a loop of `<` is 5.5× stock and a `Dict` 2.4×. With `specialize`,
      1.26× and 1.06×. §G47.7 recommends that `specialize` is on by default, since
      §G47.6 finds it costs no bundle size. It is not flipped, because that
      redefines what `geng-hs` tests and D41 moves the passes to a Geng program at
      M2. __For the review.__*

      *__Decided as D169__ (`m1b-classes.md` §G48.1, 2026-09-13): all three passes
      run by default, and `geng-hs-nopasses` is the harness's "without" half. A
      default build no longer allocates a closure per comparison, so the entry is
      closed.*

- [x] **`String.toArray` and `Array.pushLast` are O(n) per element** (§T16.2's
      neighbourhood, 2026-09-12, and stock's as much as the fork's).
      `Array.pushLast` is `splice1`, which is `toSpliced`, which copies; and
      `String.toArray` is `foldl Array.pushLast []`, so turning a 1 KB string
      into its characters copies half a million array slots. `Array.Builder`
      exists for exactly this and `toArray` does not use it — and cannot be made
      to from `String`, because `Array.Builder` imports `Random` which reaches
      `Task` and `Platform`, and `String` is underneath all of them.

      Found while choosing how `words` should walk a string (§T16.2), and not
      acted on: it is upstream's shape as much as the fork's, it is a
      performance defect rather than a wrong answer, and the import cycle means
      the fix is a `core` restructuring rather than an edit. Registered so the
      next person who reaches for `String.toArray` in a loop knows.

      *__It is step 6's prerequisite now__ (§T20.2, measured 2026-09-12).
      Materialising a 61 KB source as an `Array Char` takes __6.6 seconds__
      through `String.toArray` and __3.0 milliseconds__ through `Array.Builder`,
      and the `Array Char` offset model D8 wants for `String.Parser.Advanced`
      materialises the source once per parse. The walk over it is free — the
      same 0.5 ms and 1.0 ms as today's code-unit walk — so this defect is the
      __entire__ cost of that model. Three ways to fix it and no measurement
      between them: move `Array.Builder` below `Random`, give `String` a kernel
      `toArray`, or make `Array.pushLast` amortised.*

      *__Fixed for `String`__ (§T21, D163, 2026-09-12), and the import cycle was
      not one: `Array.Builder` took `Random.maxInt` from `Random`, a literal, and
      nothing else. With the import gone, `String.toArray`, `String.graphemes`
      and `String.words` build through `Array.Builder`, and materialising the
      61 KB source is __1.7 ms__. `Array.pushLast` keeps C7's O(n); the
      transient is how an array is built. __Left open for `Dict`__:
      `Dict.keys`, `Dict.values` and two more folds in `Dict.gren` are the same
      `foldl Array.pushLast []`, and nothing prevents the same conversion now.*

      *__`Dict`'s four folds are converted too__ (`m1b-str.md` §T24.4, 2026-09-13).
      What is left is `Array.partition`, which cannot use `Array.Builder` from inside
      `Array`, and it has its own entry below.*

- [x] **`Array.partition` copies per element** (`m1b-str.md` §T24.4,
      2026-09-13). It folds with `pushLast` into two arrays, which D163's
      reasoning says is quadratic. `Array.Builder` imports `Array`, so `Array`
      cannot build through it. The fix is a kernel `partition` (C13 has the
      `tr_` row for it) or moving the transient's three functions below `Array`.
      Not measured, and nothing in the corpus partitions a large array.
      *Measured 2026-10-06 by the sweep's canary (`m3-sweep.md` §SW10):
      quadratic. 3.46 s at 64,000 elements and 61.8 s at 256,000 on node,
      5.83 s and a timeout on the BEAM, 0.28 s and 3.18 s natively.*
      *Fixed 2026-10-07 (`m3-sweep.md` §SW14): it loops into two
      `Array.Transient`s, which `Array` has imported since §BY12.2. 256,000
      elements take 0.046 s natively, 0.080 s on node and 0.221 s on the
      BEAM.*
      *Gilbert, 2026-10-06: fixed together with the sweep's other findings
      (§SW12).*

- [x] **The REPL and an incomplete `case` print a `Char` as a number**
      (D159, §T12.2, 2026-09-12). `'x'` prints `120 : Char` and
      `String.toArray "hi"` prints `[104, 105] : Array Char`. The kernel's
      untyped walker cannot tell a `Char` from an `Int`, and a `Char` is a
      codepoint now; the dev-mode `String` box that used to make the difference
      visible was there for exactly this and is not coming back in a `Number`
      form.

      This is the same hole §G45.6's second bullet registers and the sharpest
      form of it, so it closes the same way: the REPL printing with `inspect`.
      A special case for a top-level `Char` in `Generate.CoreJS.printForRepl` —
      which does have the entry's type — would fix `'x'` and leave
      `[104, 105]`, so it is not the fix. `harness/repl/values/divergence.txt`
      carries both rows.
      *Closed 2026-09-22, both halves, and neither by the fix above. The REPL
      is deleted (D410, `m2-interop.md` §EI19), and with it the walker, the
      gate and the divergence file this entry cites. The incomplete `when` is
      a **compile-time** refusal — `MISSING PATTERNS`, whose missing
      possibility prints as `_`, checked again today — so nothing there
      renders a value at all. `inspect` is the one printer, which is the
      close §G45.6 asked for, reached by deleting the other one.*

### M1b — classes, the milestone's spine

- [x] **Classes in the Haskell frontend** — `DESIGN.md` §5's seven verbs, and
      `docs/m1b-classes.md` is the brief (2026-09-07). §G12's six proposals
      were taken the same day as **D111–D116** (§G13); verbs 1 and 2 are what
      is being built.

      *__All seven verbs are done__ (ticked 2026-09-13, found by the pre-M2
      audit of this register). Parse (§G17), `SuperType` replaced (§G18,
      D120), witnesses (§G23), `Eq`/`Ord`/`Inspect` derive (§G25, §G37, §G42,
      §G43), defaulting (§G28), specialization (§G27), and `core` rewritten
      against the classes (§G29–§G39), `Int` (`m1b-int.md` §I20) and `String`
      (`m1b-str.md` §T23). What the class work still owes is in its own
      entries below — §0's ambiguity error first. The paragraphs from the brief
      that follow were filed under the `push.sh` entry until the same day.*

      *__The two ends are in opposite states__ (§G1). Core is finished:
      `ClassDecl`, `InstanceDecl`, `Constraint = CClass`, `Openness`, `Origin`
      and `TForall ![Name] ![Constraint] !Type` all exist, are pretty-printed,
      are in `v5.proto` and round-trip through the wire codec — and
      `Core/Lower/Module.hs:76` fills `_moduleClasses` and `_moduleInstances`
      with `[]` while `Core/Lower/Type.hs:70` emits `TForall vars [] …` under a
      comment saying M1b is when that changes. The milestone fills three empty
      lists. The frontend, meanwhile, does not parse `=>` at all: the probe
      fails in the __parser__ with `EXPECTING DEFINITION`, one layer earlier
      than "typechecker surgery" suggests.*

      *__Measured__ (§G2): `SuperType` is __106 references across seven files__,
      one of them the fork's own `Core/Lower/Type.hs` — "replace the enum" is
      106 sites, not a data-type swap. `core` is 30 modules and 15,421 lines,
      and the three magic type variables appear __246 times across 20 of
      them__. There is __no defaulting anywhere__ in `Type/`, so `classes.md`
      §0's rule is new machinery rather than an extension. *(Built 2026-09-08,
      §G28: about sixty lines in `Type/Solve.hs` and one function in
      `Type/Class.hs`, which is the size §G4 predicted — the cost was the
      placement, not the code.)* And every syntax
      addition lands __twice__, because `compiler-common` is a second frontend
      of 4,950 lines that `harness/fmt.py` holds to agreement (D86).*

      *__The one forced ordering__ (§G5): verb 7 cannot be split from verb 2.
      The moment `SuperType` stops meaning `number`, all 246 sites in `core`
      are compile errors, and `core` is what the compiler is built against —
      so there is a window in which nothing builds, and the plan is to make it
      short rather than to pretend it is avoidable.*

      *__Two things the brief found that were not written down__: instances are
      __global, not exported__, so `Gren.Interface`'s four restricted maps have
      no shape for them and the instance environment is the transitive closure
      of dependencies — which is sound at M1b only because §8.3 rejects
      third-party instances, making that restriction load-bearing rather than
      conservative (§G6). And two of the corpus's nine divergences —
      `float-eq-total`, `float-nan-dict-key` — are __`Ord` questions, not D2
      ones__, and will otherwise look like they are waiting on the integer
      rewrite (§G8).*


      *__The six__ (§G13). A constraint is a qualified annotation, not a type
      (D111) — `Can.Annotation`'s `FreeVars = Map Name ()` becomes
      `Map Name [Class]` and `Src.Type_` gains no constructor, because
      `Eq a =>` says something about the binder and a constraint constructor
      inside `Type_` would be legal in positions the language does not have.
      `CompAppend` is deleted rather than migrated (D112), and `Appendable`
      with it. Constraint solving is a phase after unification (D113) rather
      than an extension of `Type/Unify.hs`. `Interface` grows a fifth field
      that `restrict` does not restrict (D114, and `classes.md` §8.6 now says
      so). Verbs 1 and 2 land together and 7 lands with 2 (D115), so §G5's
      window is planned. And the constraint list's layout is decided before
      either parser is written (D116, §G13.1): redundant parentheses around a
      single constraint are removed, two or more are always parenthesized, and
      flat-or-expanded is one choice with the annotation rather than two —
      settled first because `harness/fmt.py`'s first check is that __both__
      parsers accept every source, so there is no later commit that could
      discover the disagreement.*

      *__Verb 1, part one is on disk__ (§G14, 2026-09-07). The Haskell frontend
      parses a constraint context: `Src.Annotation` carries a `Maybe Context`
      beside the `Type`, `Src.Value` and `Src.Def.Define` hold it, and the §G1
      probe now fails in the __canonicalizer__ rather than the parser, with a
      deliberately temporary `UNSOLVED CONSTRAINT`. Rejecting is the honest
      intermediate: `Can` still has `FreeVars = Map Name ()` and there is no
      instance environment until verb 3, and the alternative — parsing the
      context and dropping it — typechecks the annotation as though the
      constraint were not written. Ten cases in `tests/Parse/ConstraintSpec.hs`,
      half of them about what must not be read as a context.*

      *__One backtracking primitive__ (§G14.1). `Parse.Primitives.lookAhead`
      exists because both shapes of a context are already something else —
      `Eq a` is a type and `(` opens a parenthesized one — and only the `=>`
      several tokens later tells them apart. The cost, stated: a malformed
      context is not a context, so `(Eq a, Ord) => …` is reported as a bad
      type. Verb 3 gets the committed prefix that fixes it.*

      *__`class` and `instance` are contextual keywords__ (D117, §G14.2).
      `syntax.md` S3 said new keywords are added with a migration tool and did
      not say whether they are reserved. Reserving them gates every lowercase
      identifier: `Html.Attributes.class`, `Svg.Attributes.class`,
      `classList`'s record __field__, and every `.class` in every view
      function. So a keyword only at a top-level declaration start and only
      before an uppercase name — the rule `alias` already follows.*

      *__Verb 1, part two__ (§G15, 2026-09-07). `class Eq a where` parses, and
      so does every `class` that was already an identifier — seven cases in
      `tests/Parse/ClassSpec.hs`, four of them the identifier half. A method is
      a name and an `Annotation`, so a method may carry a context of its own.
      __No default methods and no superclass context__, both deliberately:
      `classes.md` has neither, and §1.3's `class Eq a => Ord a` arrives with a
      solver rule rather than with a parser. `Src.Module` grows `_classes`,
      `E.DeclClass` is fourteen error constructors with reports, and the
      canonicalizer rejects a class for the reason it rejects a constraint —
      `Can.Module` has no field for one, so a class that parsed and was
      forgotten would be a class nothing could ever be an instance of.*

      *__Verb 1's Haskell half is complete__ (§G16, 2026-09-07). `instance`
      and `@derive` parse too. The instance head is parsed by
      `Type.annotation`, because an instance head __is__ an annotation's shape
      and `Eq (Array a)` is a type expression whether or not `Eq` names a
      class; splitting it here would ask the parser a question only the
      environment can answer. Instance methods take no annotation of their own.
      `@derive` is the first attribute — nothing in `Parse/` handled `@` — and
      where it may not go is the part with tests: a type alias and a value are
      both `MISPLACED ATTRIBUTE`, and an unknown attribute name is its own
      error.*

      *__Three rejections, and only two share a reason__ (§G16.1). A constraint
      would compile a promise nothing checks; an instance would leave a program
      that still compiles and is still wrong. `@derive` would be a __no-op
      rather than a lie__ — Gren's equality is structural already — and what
      makes accepting it wrong is that §8.1 calls it a redundancy error on a
      __transparent__ type, which is precisely what the compiler cannot yet
      tell from abstract.*

      *__Verb 1 is done__ (§G17, 2026-09-07). All four constructs parse in both
      frontends and `geng fmt` lays them out. `compiler-common` needed no
      `lookAhead` of its own — `String.Parser.Advanced` is elm/parser-shaped, so
      `backtrackable` already says it. The formatter needed
      `Compiler.Ast.Compare` to learn constraints, `@derive`, classes and
      instances, which is what makes a dropped one a __failure__ rather than a
      silent loss; `ListParen` to gain a `ParenKind`, because three modules
      assumed it was exclusively an exposing list and `SortSymbols` acts on that
      by sorting the contents alphabetically; and `=>` to join `->` as a
      signature segment boundary.*

      *__D118 amends §G13.1's third clause.__ The constraint list's layout is
      its own, read off its own rows like every other bracketed list, not the
      annotation's. The clause as written would have had the formatter expand a
      list the author wrote flat, which is the formatter deciding a break — the
      one thing D62 says it does not do. __D119__: a class body packs like a
      union's variants and an instance body spaces like `let` bindings, one
      blank line, written or not.*

      *__A fixture caught a real bug__ (§G17.3): the Gren parser's class-body
      loop had no column rule, so a top-level `x : Int` under a class parsed as
      another method and the module lost a declaration. Both parsers now end the
      block where the indentation ends, and both have a test.*

      *__Verb 2 is done__ (§G18, 2026-09-07). `SuperType` is gone from the
      unifier: `Type/Class.hs` holds the class vocabulary and its membership
      tables, and `Content` carries a __set__ of classes. Three things fell out
      of the set that the enum could not have. `CompAppend` __deletes now__ —
      it existed only to name the one pair a one-slot representation could not
      hold, so it was a fact about the representation rather than about `++`,
      and only `Appendable` waits for D13. __Inhabitance became a question that
      has to be asked__, because a set can hold `{Num, Appendable}` where the
      enum answered by having no constructor for it. And __entailment is a
      containment fact__, not §1.3's absent superclass rule: `Num`'s members are
      among `Ord`'s, which is why it is written beside the tables that have to
      be re-derived when D2 changes them.*

      *__The real reach was 68 sites in four files__, not §G2's 106 in seven.
      `Type/Error.hs` has a second `Super` enum — the error IR — and
      `Reporting/Error/Type.hs` renders it; those 37 sites are __untouched__,
      because `number` and `comparable` are what a programmer writes and what
      every message says until D13 changes that. 137 lines deleted, 104 added.*

      *__D120 amends D115__: verb 2 lands without verb 7. §G5's premise was
      right and its conclusion did not follow — `SuperType` did not have to
      stop meaning `number`, and `Class.fromName` is the deletable bridge that
      keeps `core` compiling. What forced it was a measurement: `++` is not
      gone (it is exported from `Basics`, used ten times in `core` and across
      the corpus and benches), so D112's deletion is downstream of a
      corpus-wide edit rather than of the enum. Pairing 2 with 7 would have put
      the largest mechanical change inside the same non-building window as D2,
      D8, the `++` removal and 246 signature rewrites. §G5 asked for that window
      to be short; this is what makes it short.*

      *__What says it still behaves the same__ (§G18.3), since the corpus has
      four reject cases and none mentions a constrained variable: seventeen
      probes over every cell of the old table, compiled against a build with
      the change and a build stashed without it, produce __byte-identical__
      output; seventeen unit tests pin the algebra that is now derived rather
      than written down; and the REPL gate's fifteen inferred-type comparisons
      are where a lost variable name would have shown.*

      *__Verb 3 begins__ (§G19, 2026-09-07). D111 is real in `Can`:
      `FreeVars = Map Name [Class]`, and `Core/Lower/Type.hs` carries the
      payload into `Core.TForall`'s constraint list — connected at both ends,
      and it does not change again when the payload fills. Every list was empty
      for __two__ reasons with two different ends: an author's constraint had
      no class to resolve to, and the unifier's own class sets had no module to
      name (which is D120's bridge seen from the other side, and ends with
      verb 7). Working out the order from that end gave the one answer §G5 did
      not: __a class declaration is self-contained__ (§G19.1), because the
      constraint it publishes on each method names the class being declared, so
      declarations come first and resolution is built against what they create.
      And __what a method is was already decided__ (§G19.2), in Core: a class
      declares signatures, an instance holds bodies, a method is not a top-level
      binding and a use of it is an ordinary `EGlobal`. C10 wrote that into
      `v5.proto` before any of this was built.*

      *__A class declaration goes end to end__ (§G20, 2026-09-07). `class Sizey
      a where size : a -> Int` in `core` emits
      `size : forall a. (Basics.Sizey a) => (a -> Basics.Int)` — the first
      non-empty constraint list the pipeline has produced from real source —
      and in an application it is `classes.md` §8.3's gate rather than an
      interim rejection. `Can.ClassDecl`, `Can.Module._classes`, a restricted
      `Gren.Interface._classes`, both environment indexes, and
      `Core.Lower.Type.lowerClass` fill the first of Core's three empty lists.
      __D121__ amends §G19.2's one detail: a class is exposed like a type, by
      its upper-case name, and its methods travel with it rather than living in
      `_values` — `_values` means "the names this module defines" and a method
      has no definition, and a class whose methods are not exposed cannot be
      used at all. A class shares the __upper-case namespace__ with the types
      (§G20.2), because §G16 already decided an instance head is parsed as a
      type. Calling a method is the __fourth__ temporary rejection (§G20.3),
      for §G16.1's reason exactly: with no instances there is no `Bind`, and a
      call that typechecked would lower to a dangling `EGlobal`.*

      *__Two things it found__ (§G20.4). A higher-kinded class is refused by
      the __grammar__, not by the kind system §8.3 credits — Gren's types have
      no application of a lower-case name, so `f a` does not parse. A stronger
      guarantee and a much worse message, pinned by
      `corpus/reject/higher-kinded-class` so improving it is visible. And the
      __REPL crashed__ on `class` and `instance`: verb 1 added two
      `Parse.Declaration.Decl` constructors and left `Repl`'s case over them
      non-exhaustive, which `-Wincomplete-patterns` reported and nobody read.*

      *__A constraint resolves__ (§G21, 2026-09-07). `UNSOLVED CONSTRAINT` is
      gone: `Eq a =>` finds its class and lands in `Can.FreeVars`' payload,
      which is what D111 built the payload for.
      `Canonicalize.Type.toAnnotation` takes the context beside the type, and
      checks two things about the __annotation__ rather than about the class —
      the variable has to be one the type binds, and a constraint may not be
      written twice. Because §G20.2 put classes in the upper-case namespace,
      the third of the four errors can say `Order` is a __type__ rather than
      merely failing to find a class. A class body needs __two passes__
      (§G21.1): §G19.1's self-containment is true of the constraint a class
      puts on its own methods and not of a context a method writes for itself,
      and resolving one needs only names, so the declarations in a module stay
      unordered. Core __sorts__ the constraint list and `Can` keeps what was
      written (§G21.2), amending §G19's second lowering test: `(Eq a, Ord a)`
      and `(Ord a, Eq a)` are the same type, and Core is where types are
      compared.*

      *__Instances go end to end__ (§G22, 2026-09-07). `instance Sizey Int` and
      `instance Sizey a => Sizey (Array a)` written in `core` lower to Core's
      `_moduleInstances`, the second of its three empty lists;
      `UNSUPPORTED INSTANCE DECLARATION` is gone and in an application the same
      declaration is §8.3's gate. __An instance head is an annotation__
      (§G22.1) — split off the class and what is left is a context and a type,
      so `Canonicalize.Type.toAnnotation` resolves an instance's context with
      the same code and the same two checks a signature's gets. Its shape is
      stored __split__, a constructor and its arguments, so the rule cannot be
      violated by the representation, and the pair (class, head constructor) is
      one decision doing three jobs: the resolution index, the overlap check,
      and a map key that gives a duplicate nowhere to go.*

      *__D11's Paterson check has nothing left to reject__ (§G22.2). A
      constraint's argument is a variable by grammar (D111, §G16), a context
      variable must be one the head binds (§G21), and a head is a constructor
      applied to arguments — so every constraint is already strictly smaller
      than its head and the conditions hold for everything that parses. It is
      §G20.4's shape again: a stronger guarantee than a check, at the cost of
      a corpus obligation that now has __no source to write__.
      `reject/instance-nontermination` is amended in §8.5 rather than written,
      and `accept/instance-recursive` waits for verb 7, because a corpus accept
      case is a third-party package and §8.3 rejects a third-party instance.*

      *__D122__: the interface publishes the __closure__ — a module's own
      instances plus its imports' — so D114's transitive environment is a union
      over direct imports computed where interfaces are made, and nothing in
      `Build.hs` or `Details.hs` learns that instances exist. Why an import
      closure is the right one is an argument rather than a definition
      (§G22.3): a module that can mention a type imports the module declaring
      it, and an instance lives with its type. That is the orphan rule, which
      D54 defers to D10, so §8.3's restriction stands in for it here too.*

      *__Verb 4 is done for `Eq`__ (§G25, D124, 2026-09-08). `@derive(Eq)` on an
      abstract type produces a working instance, `UNSUPPORTED ATTRIBUTE` is gone
      — the last of §G16.1's four temporary rejections — and
      `corpus/accept/derive-abstract` compares eight pairs through generated
      code. The instance is generated as __`Can`__: not as source, which would
      let a module's own `eq` capture the generated call, and not as Core, which
      would leave the generator unchecked. As `Can` it is type-checked against
      the signature `Canonicalize.Instance.specialize` computes, so a generator
      bug is a `TYPE MISMATCH` rather than wrong JavaScript, and §G23's
      resolution and D123's binding treat it as the ordinary instance it is.*

      *__Transparent from abstract is the export list__ (§G25.2), and that was
      the whole of §G16.1's blocker: `Can.isAbstract` is eleven lines. A type the
      module does not expose at all is __transparent__, because structure is the
      meaning when structure is public and a private type's structure is public
      to everyone who can name it. Four refusals and four different facts:
      `REDUNDANT DERIVE` (§8.1), `DUPLICATE DERIVE`, `CANNOT DERIVE THIS` for a
      function component (§2.3's headline), and `CANNOT DERIVE THIS YET` for a
      type with a variable in it — which is verb 6's, reported by the generator
      rather than by the resolver because the resolver's message would be about
      a call the author did not write. __The fourth is gone__ (§G26, 2026-09-07):
      `@derive(Eq)` on `type Box a` writes `instance Eq a => Eq (Box a)`, whose
      body compares the payload with the witness the instance was handed.
      `corpus/accept/derive-parameterized` nests it two deep.*

      *__An instance method is a definition with a type it did not write__
      (§G22.4): specialize the class's published signature at the head and the
      method takes the path an annotated top-level definition takes, down to
      `TYPE MISMATCH` on a wrong body. The class's variables are renamed out of
      the way of the head's, not the other way round, because the author wrote
      the head and not the class body — and capture is a bug that __compiles__,
      so what pins it is a program that must be rejected.*

      *__Verb 3 is done: a call resolves to an instance__ (§G23, 2026-09-07).
      `UNSUPPORTED CLASS METHOD` is gone, and a program calling `size` on an
      `Int` compiles, links and runs against the `Sizey Int` instance written
      in `core`. Resolution is a phase between the solver and the lowering
      because it needs both halves of them: the canonicalizer has no type to
      pick an instance by, and `Core.Lower` is total and has no way to say
      there is no instance. What the solver hands it is not the node's type but
      the __class parameter's__ — `CMethod` is `CForeign` plus the one line that
      keeps the instantiation's variable, rather than a second, weaker match of
      the solved type against the declared one afterwards.*

      *__D123: an instance method is a Core binding with a compiler-made name.__
      §G19.2's "no name anything may refer to" does not survive a resolved call,
      which has to name code that lives in another module's Core. So the bodies
      are ordinary `_moduleDefs` bindings and `_instMethods` holds an `EGlobal`
      naming one — the field is still `[(Name, Expr)]`, so C10's wire format and
      its second codec are untouched, and `Core.Refs`, `Core.Program`, both
      passes, DCE and `Generate.CoreJS` need to learn nothing. Measured: the
      instance method a program calls is in the JavaScript once and the one it
      does not call is not in it at all. The name is __published__ on the
      instance head rather than derived from its key, because deriving it means
      flattening four names into one and `$` does not keep that injective —
      `A$B$C$D$E$size` reads as two different instances (§G23.3).*

      *__Two errors, because there are two questions__ (§G23.4). `NO INSTANCE`
      is about the program: the type is settled and nothing declares an instance
      for it. `UNRESOLVED CLASS METHOD` is about this compiler: the class
      parameter is still a variable, so the instance has to be passed in rather
      than picked, which is verb 6's. A single message would tell someone to
      change a program that is correct.*

- [x] **A resolved constraint is not enforced** (§G21.3, 2026-09-07), and what
      it waits on is __verb 7__, more specifically than D113 made it sound.
      `Solve.srcTypeToVariable` still reads the variable's name rather than its
      constraint list, not because the list is empty — it no longer is — but
      because `Type.Class.Class` is the three-constructor enum
      `Num`/`Ord`/`Appendable` and `Basics.Sizey` is not one of them. The
      unifier's class vocabulary has to become the declared one, which is the
      same edit that deletes `Class.fromName`.

      *__Something does depend on it now__ (§G23.6, 2026-09-07). The sentence
      here used to end "nothing can depend on the unchecked promise meanwhile:
      the only thing a constraint buys is calling a method, and a method call is
      rejected". Method calls resolve as of §G23, and resolution keys on
      (class, head constructor) alone — so `instance Sizey a => Sizey (Array a)`
      answers for an `Array (Int -> Int)`, measured, and the context that says
      it should not is the constraint nothing checks. Nothing is unsound that
      was not unsound before; what changed is that a program can now reach it.*

      *__That half is closed__ (§G26, 2026-09-07), and by the elaborator rather
      than by the unifier. Choosing an instance is still a lookup on
      (class, head constructor); __using__ one means building its witness, and
      building the witness for `Eq (Box a)` means building one for `Eq a` — so
      `Eq (Box (Int -> Int))` now has no answer and says which half of it does
      not. `corpus/reject/instance-context-not-discharged` is the program that
      used to compile. What is still unenforced is the __signature's__ promise:
      `Solve.srcTypeToVariable` reads the variable's name, so a constraint on an
      annotation still buys nothing at unification time, and that is verb 7's.*

      *__Closed__ (§G32, D135, 2026-09-08). `core` declares `class Num a` and
      `class Appendable a`, `Type.Class` is keyed by those declared names rather
      than by a type variable's spelling, and `Solve.srcTypeToVariable` reads
      the resolved constraint list. So a signature's promise is checked at the
      definition, at every use, and across a module boundary —
      `corpus/reject/num-constraint-violated` is the program that used to
      compile. `Type.Type.toAnnotation` publishes the constraint too, which is
      what carries it across the boundary; it returned every variable
      unconstrained until now because the enum had no module to name.*

- [x] **Implicit structural derivation is not implemented** (§G25.4,
      2026-09-08). §2.1 has two halves and `@derive` is the explicit one; the
      implicit one — every transparent type derives structurally with no
      attribute — needs each component type's class set, which for a component
      in another module means `Gren.Interface` publishing one per type and a
      fixpoint over the import graph. §2.4 makes that set semver-relevant, so it
      is a published property to design rather than a cache to add.

      *__Done__ (§G37, D139, 2026-09-08), and __the interface change was
      already in the interface__. An instance for `Eq Foo` published in `Foo`'s
      module __is__ the statement that `Foo` derives `Eq`;
      `Gren.Interface._instances` carries it, D122 already makes it the
      transitive closure, and `Canonicalize.Module` already holds the union
      before it canonicalizes anything. What was left of the fixpoint is the
      module's __own__ types, which is thirteen lines and a local SCC rather
      than a graph problem. 24 of 51 dependency modules' Core moved and __no
      program's did__: every module now carries an instance per transparent
      type and the linker drops the ones nothing reaches.*

- [x] **A record derives structurally only where it is compared inline**
      (§G37.4, 2026-09-08). **Closed by D140** (§G38, 2026-09-09): a witness for
      a record type is built where it is needed, out of its fields' witnesses,
      so `Array { start : Int }` derives and so does a bare
      `{ x = 1 } == { x = 1 }`. It could not be closed by declaring anything —
      an instance is keyed by a type constructor and a record has none — and it
      is the one witness that is a value written out rather than a reference.
      `accept/eq-at-a-record` is the case; `Core.Pass.Specialize` learned a
      fourth `Wit` so that a built witness still erases (§G38.4).
      *`Canonicalize.Implicit` kept the old rule until D293 (`m1b-test.md`
      §TS6.5, 2026-09-17): a transparent type with a `Maybe` of a record in a
      variant had no instance at all. `accept/derive-record-argument` holds
      it.* The original statement follows.

      §2.1's table gives a record one row and `Array a`
      another, and composing them says `Array { start : Int }` derives. It does
      not. A record that is a __component__ — a constructor's argument, or a
      field of one — is compared inline by the generated code and needs no
      instance, which is just as well because an instance is keyed by a type
      constructor and a record has none. A record that is an __argument__ of a
      type constructor is compared by that constructor's instance, which is
      handed a witness for its element, and there is no instance to supply one.

      So `Canonicalize.Implicit.componentDerives` carries a `Position` and a
      type that puts a record in argument position does not derive.
      `Time.Zone` is `core`'s example — an `Array Era` where `Era` is a record
      alias — and it costs nothing there because `Zone` is abstract anyway.

      Closing it means a __structural witness__ for a record type synthesized
      at the use site: a third kind of `Type.Resolve.Witness` and a per-class
      generator in `Core.Lower`, because only `Eq`, `Ord` and `Inspect` have a
      structural definition to generate. The same mechanism is what would make
      a bare `record == record` work.

- [x] **`==` at a primitive still runs the structural walker** (§G39.6,
      2026-09-09). **Closed by D142** (§G40, 2026-09-09). The five primitive
      instances are `Gren.Kernel.Utils.identical` — `===`, written as the
      operator by `Generate.CoreJS.Expression.kernelCall` rather than reached
      through `A2` — and `Gren.Kernel.Char.identical`, which unwraps the dev
      build's boxed `Char` the way `scrutinised` already unwraps a character
      pattern. `_Utils_eq`, `_Utils_eqHelp`, `_Utils_equal`, `Basics.equal`,
      `Debug.crash(5)` and `hints/5.md` are all deleted: 95 lines of
      `Utils.js` for 13.

      **Two of the three things this item said to settle first had been settled
      by D141 and nobody had looked** (§G40.2). `Bytes`, `Array.Builder`, `Dict`
      and `Set` are abstract types with no written instance, so `==` at any of
      them has been a `NO INSTANCE` error since the flag day — the walker's
      `DataView` branch, its `_Array_Builder` branch and its hand-written
      `Dict`/`Set` special case were already unreachable from Gren, and deleting
      them announces nothing. Only `Char` was real.

      Every benchmark row moved, including the two the change does not touch,
      because a primitive instance is the **leaf** of every derived one:
      `Int` 51 ms → 23 ms of work, `String` 55 → 29, a three-constructor type
      54 → 30, a record 112 → 95 (§G40.5). A seven-member recursive group left
      every program with the walker's imports (§G40.6). `accept/eq-at-a-primitive`
      is the case, and it passes on `stock-gren` too. The original statement
      follows.

      `Eq Int`'s method is `Basics.equal`, which is
      `Gren.Kernel.Utils.equal`, which is `_Utils_eq` — a loop with an explicit
      stack that reads the shape of two values at run time. D141 changed which
      name gets there and not what it does, and `bench/equality` measures `==`
      at `Int` as unchanged across the flag day for exactly that reason.

      A structural walk is the wrong tool for an `Int` and is correct for one
      only by accident. Giving the five primitive instances a reference-equality
      kernel primitive — with `Eq Float` keeping `arithmetic.md` A2's rule that
      all NaNs are one equivalence class — makes `_Utils_eq`, `_Utils_equal` and
      `Basics.equal` unreferenced, and **the whole walker deletes**. That is the
      payoff `reject/eq-without-derive`'s comment has been describing since
      §G24: the hand-written `Dict` and `Set` special cases inside it are proof
      that structural equality on an abstract type is wrong, and they go with it.

      Three things to settle first, which is why it is registered rather than
      done: `Char` is a boxed `String` object under `_Utils_chr__DEBUG`, so
      `===` on one is reference equality and would be wrong if that path is
      live; `Bytes` is a `DataView` and `Array.Builder` is an object, and both
      are compared by the walker today and would need instances or nothing;
      and `Dict`/`Set` would go from comparing wrongly to not comparing at all,
      which is §2.5's intent and is still a change to announce.

- [x] **`Dict`, `Set`, `Bytes` and `Array.Builder` cannot be compared at all**
      (§G40.2, 2026-09-09). Not a D142 change — D141 made it so, and D142 is
      only where it was noticed. All four are abstract with no written instance,
      so `a == b` at one is `NO INSTANCE`. For `Bytes` and `Array.Builder` that
      may well be the right answer. For `Dict` and `Set` it is not: `classes.md`
      §2.5 names them as the two types whose structural answer is *wrong* and
      which therefore write their own instance, and §7's conformance list has
      "two `Dict`s with identical contents built by different insertion orders
      compare equal" as a test. That instance is unwritten. It is `Eq k => Eq v
      => Eq (Dict k v)` over `toArray`, and it wants `Ord`'s generator (the item
      below) no more than `Eq` does — it is a `core` edit and a corpus case.

      **Done for `Dict` and `Set`** (§G41, 2026-09-09), as
      `instance (Eq k, Eq v) => Eq (Dict k v)` over `keys` and `values` and
      `instance Eq a => Eq (Set a)` over `toArray`, with
      `corpus/accept/eq-at-a-dict` as §7's test. Two things came with it that
      the estimate did not have: the parser's `instance` lookahead could not see
      a **two-constraint** context and had to learn `Type.context` (§G41.2),
      and writing the instance made `gren-lang-node`'s
      `ChildProcess.EnvironmentVariables` start **deriving** `Eq`, because D139
      derives for a transparent type once its components have instances
      (§G41.3). `Bytes` and `Array.Builder` are left with none deliberately;
      the item below is what `Ord` for all of them waits on.

- [x] **No gate formats a multi-constraint instance head** (§G41.5,
      2026-09-09). `harness/fmt.py` formats the corpus, the `core-golden`
      probes and the benches, and §8.3's gate makes every corpus case
      third-party, so no corpus source may contain an `instance` at all. The
      only `instance (Eq k, Eq v) => …` in the tree is `core`'s, and `fmt.py`
      does not read `core`. It was checked by hand when it was written and the
      formatter round-trips it unchanged; nothing would say so again. The fix
      is either a probe that may declare an instance or `fmt.py` reading
      `core`'s sources, and the second is the stronger check — formatting is
      already allowed to change a file, so the 30-odd unformatted modules in
      `core` are not an obstacle.

      *__Done__ (`m1b-classes.md` §G47.4, 2026-09-13). The stronger of the two fixes:
      `harness/fmt.py` reads `core/src` as a fourth tree and runs the three
      source-level checks on all 40 modules.*

- [ ] **`compare` at a primitive still runs a type dispatch** (§G40.7,
      2026-09-09). The `Eq` half of `Gren/Kernel/Utils.js` is deleted; the `Ord`
      half is the same argument with `compare` in place of `eq` and is not.
      `Ord Int`, `Ord Float`, `Ord Char` and `Ord String` all call
      `Gren.Kernel.Utils.compare`, which is `_Utils_cmp`, which asks
      `typeof x !== "object"` before doing anything — and `Ord (Array a)` is
      written in Gren (§G29), so the array recursion inside `_Utils_cmp` is as
      unreachable as the walker's `Dict` branch was. What is *not* dead is its
      `__DEBUG` `instanceof String` arm, for the same boxed `Char` §G40.3 is
      about.

      So this is one primitive per instance and a mode-aware one for `Char`,
      exactly as D142 was, and `docs/ffi.md`'s "`Utils.js` deleted" row finishes
      when it lands. What it needs first is a number: the item below says what
      `Ord` costs has never been measured, and a three-way branch is a smaller
      prize than a stack machine was.

      *__Two of the four are gone and the `__DEBUG` arm with them__, for reasons
      that were not this item's. `Ord Char` still calls `Utils.compare` but a
      `Char` is a number now, so the boxed-`Char` arm is deleted and there is no
      mode-aware primitive left to write (§T12). `Ord String` calls
      `Gren.Kernel.String.compare` as of 2026-09-12, because `<` was the wrong
      order and not merely a dispatch away (`m1b-str.md` §T14). What is left is
      `Ord Int`, `Ord Bool`, `Ord Char` and `Ord Float`'s non-NaN branch —
      every one of them handing `_Utils_cmp` a number or a boolean, so the array
      walk underneath is now unreachable in fact and not only in argument
      (§T14.4).*

- [ ] **A built record witness is rebuilt at every use** (§G38.4, 2026-09-09).
      `Type.Resolve` builds one witness expression per site that needs one, so
      two `==` at the same record type build two identical records with two
      identical lambdas in them. `bench/equality` measures a record comparison
      as 10% slower than the walker it replaced, and this is where that goes.

      `Core.Pass.Specialize` already treats a built witness as a value keyed by
      its type, so hoisting one to a module-level binding and sharing it is a
      pass rather than a redesign.

- [x] **Only `Eq` derives** (§G37.5, 2026-09-08). `Canonicalize.Derive` writes
      an `eq` body and refuses every other class, so both halves of §2.1 write
      `Eq` and nothing else. `Ord` is declared and its generator is what §2.3's
      headline — custom types and records as `Dict` keys — is actually waiting
      on; `Inspect` has nowhere to live yet (the item below).

      **`Ord` derives** (§G42, 2026-09-09). `corpus/accept/derive-ord` is
      §2.2's two rules and §2.3's headline, and `Bool` was the surprise: it is
      declared `True | False`, so the derived answer is `True < False` where §7
      asks for `False < True`, and `core` writes `instance Ord Bool` by hand —
      the first time §2.5's escape has been needed at a *transparent* type
      (§G42.3). Measured: the accept corpus's Core grew 4.3% and 23 of 51
      dependency modules changed hash, while every linked program is
      byte-identical, because a derived instance nothing compares is dropped
      (§G42.2). `Inspect` is the item below and is not blocked on this.

- [ ] **A6's `checked*` family has no home** (D147, `m1b-int.md` §I12.3,
      2026-09-10). Twelve `Maybe`-returning siblings, and **nine of them cannot
      be where `arithmetic.md` A6 puts them**: `Num` and `Integral` are declared
      in `Basics`, because that is where `+` and `//` are, and `Basics` cannot
      name `Maybe` — `Maybe` imports `Basics`. That is §G24.3's rule, the one
      that sent `Inspect` out of `Basics` for naming `String`, and A6 predates
      it. `Bits`' three could stay where they are, since `Bitwise` may import
      `Maybe`, and nine in one place with three in another is worse than twelve
      in one.

      *Three candidates, and §I12.3 argues for the third: a class of its own
      above `Maybe` (three more closed classes); `Maybe`'s type declaration moves
      into `Basics` beside `Bool` and `Order`, so A6 stands as written (costs a
      migration, and `Result` will want the same); or __plain generic functions
      over `(Integral a, Ord a)` and `Bits a`__ — one implementation for all six
      widths rather than one body per member, which is what A5 rejected
      per-module functions for not being able to have. On that reading `Float`
      leaves the family, and should: a float does not wrap, it reaches
      `Infinity`, so `addChecked` at a `Float` is always `Just`.*

      *Two facts for whoever takes it. Four of the twelve — `negateChecked`,
      `absChecked` and the two right shifts — __cannot be tested__ until step 4's
      unsigned widths exist, because what they detect does not happen at `Int`
      or cannot be distinguished there. And `mulChecked` needs __both__ divisions
      checked: `idiv r a /= b` alone answers `Just` for `minInt * -1`, where
      `idiv r b /= a` catches it.*

- [x] **`abs` at a `Float`, and whether it is a method** (D145,
      `m1b-int.md` §I12.1, 2026-09-10). `Math.abs` is
      `(Num a, Ord a) => a -> a` written once and correct at every member,
      `abs minInt == minInt` included, which is why D145 left it alone rather
      than writing six identical instance bodies. The one thing a method buys is
      `f64_abs` at a `Float`, and it **changes an answer**: `abs -0.0` becomes
      `0` instead of `-0`. That is the IEEE result and agrees with A2's
      `-0.0 == 0.0`, so it is probably right — but it is a semantic change
      nobody has decided and `String.fromFloat` makes it visible. One corpus row
      either way, and A6's `absChecked` will want to live wherever this lands.

      *__Not small, it turns out__ (`m1b-classes.md` §G47.8, 2026-09-13). The generic
      `Math.abs` cannot produce IEEE's `abs -0.0 == 0.0`: without a literal zero at
      `Num a` (D149), every formula without one breaks `minInt`, an unsigned type
      or `-infinity`. It needs either `abs` as a method with `f64_abs`, or `Num`
      gaining `fromInt`. __For the review__, beside D149.*

      *__Decided as D170__ (`m1b-classes.md` §G48.2, 2026-09-13): `fromInt` closes
      D149, and `abs` stays generic over it with the IEEE `abs -0.0 == 0.0`. A
      negative NaN's sign bit is not cleared, which only `toBits` can see; that
      is documented in `arithmetic.md` A6 and accepted. Built with D149, so
      this box closes when that one does.*

      *__Built__ (`m1b-classes.md` §G49.6, 2026-09-13): `abs n = if n <= 0 then 0
      - n else n`, and `accept/literal-at-a-type-variable` has `abs -0.0 = 0.0`
      at both float widths beside `minInt`, `-infinity`, `NaN` and the unsigned
      rows.*

- [x] **Ryu, which is R5's `Float` row and `String.fromFloat`'s at once**
      (§G43.4, 2026-09-09). `inspect` at a `Float` renders `nan`, `infinity`,
      `-infinity`, the sign of `-0.0` and a decimal point where JavaScript
      omits one — all on top of `String.fromFloat`, which is
      `Number.prototype.toString`. `representation.md` R5's shortest
      round-trip and its `1.0e21` exponent form are not built, and R5 says why
      delegating cannot work: JS and Erlang disagree on exponent rendering in
      exactly the cases the differential harness exists to catch.
      `corpus/accept/inspect-format` keeps to values where they agree, and
      R6's `inspect-floats` vector case waits on this.

      *__Surveyed 2026-09-09, `docs/m1b-ryu.md`.__ Three things the survey
      found, each of which changes what the work is.*

      *__R5's digits are already right on JavaScript.__ `Number::toString` is
      shortest-round-trip by specification, and measured: over 299,876 random
      finite doubles, zero renderings could lose a significant digit and still
      round-trip. So "digit generation" and "rendering" are separate questions
      and the runtimes disagree on only the second — which R5's own wording
      says, and which means the format can be closed before the algorithm is
      written (§Y6). Erlang's half of R5's claim was __unverified__ until
      2026-09-12 and holds: §Y15.*

      *__R5's exponent threshold did not match itself__ (§Y3). It said
      scientific "below −5 or above 20"; JavaScript switches at ≥ 21 and ≤ −7.
      The upper agreed, the lower was one decade early, and there is no reading
      of "decimal exponent" under which both ends match. __Decided 2026-09-09:
      −6, matching JavaScript__, on the grounds that where to switch is
      arbitrary in a way the digits are not. R5 is amended. That is what makes
      §Y6's normalizer and §Y7's port produce identical bytes, so the corpus
      case can be written before the algorithm.*

      *__The arithmetic does not exist__ (§Y5). Ryu's `mulShift` is 64×64→128,
      and `Int64`/`UInt64` are designed in `Core.Prim` and declared in no `core`
      module; A9's `Float.toBits : Float -> Int64` is a signature in a document.
      __Decided 2026-09-09: 32-bit limbs__, so this does not wait on D2, and the
      kernel `f64_bits` it needs is a primitive C13 already names. Measured:
      the limbs are __24 bits__ — `Bitwise` has no `imul`, so a 32×32 product
      has nothing exact to compute it with, and 24 leaves an order of magnitude
      of headroom under 2^53. 200,000 random 64×64 products checked against
      `BigInt`, zero mismatches.*

      *__Step 2 of §Y8 is built__ (§Y10, 2026-09-09). `String.fromFloat` lays
      out R5 — the point, the thresholds, the `1.0e21` form — over digits that
      are still `Number::toString`'s, and `corpus/accept/inspect-floats` is
      written in full, 33 rows. Validated over 3,001,680 doubles: no rendering
      fails to read back, none violates R5's grammar, and __none gains or loses
      a digit__, which is the property the port needs. The Gren and the
      JavaScript transcription that was measured agree on 205 boundary vectors.*

      *__What it cost__: two corpus expectations moved, both whole-valued floats
      gaining `.0`, and the user-visible half is that `String.fromFloat 123` is
      `"123.0"` — a `Float` no longer looks like an `Int`. The Core → C spike
      needed R5's layout too, which is the first time this project has watched
      two backends disagree about a float: `%.17g` printed `4` where `geng-hs`
      said `4.0`. Four lines of C, and the comment there now separates the
      layout half (done) from the digit half (Ryu's).*

      *__And `inspect 0.0` had been `-0.0` since §G43__ (§Y10.3):
      `isNegativeZero` asked whether `1.0 / f` was infinite rather than
      negative, and both zeros answer yes. `inspect-format` had the negative row
      and not the positive one, so nothing asked — a case that pins the
      exceptional value and not the ordinary one beside it pins nothing.*

      *__Step 1 is built too__ (§Y11, D155, 2026-09-11), a day after step 2 and
      in the other order than §Y8 listed them. The four `*_bits` primitives were
      C13's last unimplemented row: they are two typed arrays over one buffer in
      the JavaScript backend, and `Math.toBits` / `Math.fromBits` /
      `Float32.toBits` / `Float32.fromBits` in `core`. __D155 is that a
      reinterpretation is one operation and not two conversions__, so both
      directions live in the module of the float rather than D151's
      module-of-the-result; A9's sketch is amended twice over, because it wrote
      them at `Float.*` (a `Float` has no module — D152) and at `Int64` (a bit
      pattern read through a sign bit is not one). `corpus/accept/float-bits`
      pins 31 rows, every one authored from IEEE 754 and every one passing on
      the first run, and it pins `NaN` by its __shape__ — full exponent field,
      non-empty mantissa, survives the round trip — because A1 gives Gren one
      `NaN` and the payload is the host's business.*

      ***The port is built*** (§Y12, 2026-09-11), and step 4 with it.
      `String.Ryu` is the algorithm, `String.Ryu.Tables` is 618 128-bit powers
      of five generated by `scripts/ryu-tables.py` from two formulas, and
      `String.fromFloat` does not call `Number::toString` at all any more — the
      JavaScript backend has no float formatting of its own left in `core`.
      __No row of `inspect-floats` moved__, which is what the ordering was for.
      §Y5's 32-bit limbs were never written: D2 landed first, so `mulShift` is
      the reference's own 64-bit path over `UInt64`.*

      *__Measured against the compiled Gren itself__, by replacing the emitted
      module's export line with an assignment that hands `String.fromFloat` to
      node: __3,401,688 doubles__ — three million from an xorshift, every decade
      from 10^-330 to 10^310, and 200,000 bit patterns at each end of the range
      — with __zero__ failures of all three properties, the third being that the
      digits are `Number::toString`'s.*

      *__The link cost, which §Y10.4 asked to have measured once the table
      existed__: a do-nothing program that prints one float went from 120,484
      to 170,490 bytes, __+42%__, of which the four tables are 27,147 — 16% of
      the program and a little over half of what the port cost. It is per
      program and constant, not per call. Ryu's `RYU_OPTIMIZE_SIZE` variant and
      the question of whether an indexed table can be pruned at all are the two
      things that could be done, and neither is worth doing before a backend
      exists that cares.*

      ***Step 5 landed the same day*** (§Y14, D156, 2026-09-11), which finishes
      §Y8 and R5's scalar table with it. `String.Ryu.decimal32` is `f2d` at 24
      bits of mantissa, `String.fromFloat32` lays it out with the same `place`,
      and `instance Inspect Float32` renders `0.1f32` as `0.1f32` where a
      widening would have said `0.10000000149011612f32`. __D156 is that the
      suffix stops where the literals stop__: `nan`, `infinity` and `-infinity`
      are unsuffixed at both widths because there is no literal for them at
      either, and `-0.0f32` keeps its suffix because there is.*

      *__The tables are the double's__, which the survey had guessed wrong:
      §Y12.5 said "a different pair and smaller", and they are the __top halves
      of the same two__, read at bitcount 61 instead of 125 — the reference
      implementation's own default build, whose `f2s_full_table.h` is an option
      nobody ships. So the second width adds no table bytes, and a program that
      prints a `Float32` and no `Float` links __half__ the powers of five
      (13,600 bytes of 26,965) because the low halves are reachable from
      nothing it calls: 158,488 bytes against the double's 171,171. Adding the
      width to a program that already prints a double is 13,235 bytes of code
      and no table; the double-only program grew by __124 bytes__, which is the
      one field `Scaled` gained so that step 4's removal loops could be shared
      rather than written twice.*

      *__And it is checked over every `Float32` there is__:
      `scripts/ryu-f32-sweep.py`, sixteen shards, the compiled Gren called the
      way §Y12.4 called it, over all __4,278,190,080__ finite bit patterns —
      __zero__ failures of four properties: the rendering reads back, it matches
      R5's grammar and form, nothing shorter reads back, and the digits are the
      nearest of that length that does.*

      ***The first run of it found a bug the corpus could not*** (§Y14.5). The
      reciprocal table's high half needs a `+ 1` — §Y12.3's roundings go
      opposite ways, and dropping the low half of an entry that was rounded up
      truncates it a second time — and without it __1,375,209 renderings of the
      2^32 have a wrong last digit__, 600,742 of them unreadable. Every row of
      `accept/inspect-float32` passes either way. A sample would have found it
      too; what exhaustiveness buys is the line above being about every value.

      *__And one thing that is not a bug__ (§Y14.6, and a new item below):
      "reads back" means one correct rounding, which is what `strtof` does and
      what Ryu is written against. JavaScript cannot do it — `Number` rounds to
      a double and `Math.fround` rounds again — and at one `Float32` of the 2^32
      the two roundings disagree. The digits are right; the __parse__ is what
      `core` is missing.*

- [ ] **`String.toFloat32`, a decimal parse that rounds once** (§Y14.6,
      2026-09-11). `String.fromFloat32` writes the shortest decimal that rounds
      onto a `Float32` under **one** correct rounding, which is what R5 means by
      "reads back" and what `strtof` does. `core` has no function that reads one:
      the pair that looks like the inverse — `String.toFloat` and then
      `Float32.fromFloat` — rounds twice, and at one value of the 2^32
      (`7.038531e-26`, either sign) the two roundings disagree and the value
      comes back as its neighbour. Nothing
      about the digits changes (a rendering picked to survive JavaScript's double
      rounding would differ from every other backend's, which is what R5 exists
      to prevent); what is missing is the parse. It is a kernel function per
      backend — C has `strtof`, the BEAM has a 32-bit `binary_to_float`, and
      JavaScript needs the correction step `Number` does not do — and it is what
      `inspect (parse s) == s` needs to hold at `Float32`, which is the property
      S5 gives the suffix for.

- [x] ~~**Erlang's `float_to_list(F, [short])` has never been run**~~ — **done
      2026-09-12** (`m1b-ryu.md` §Y15). "The runtimes agree on digits" is a
      sentence anyone may repeat: over the 23 rows of
      `corpus/accept/inspect-floats` a BEAM float can hold, and over the same
      3,401,741 doubles §Y12.4 used, Geng, JavaScript and Erlang give the same
      digits every time. `scripts/ryu-erl-sweep.py` is the measurement and it
      keeps all three renderers, so the claim is re-checkable rather than
      recorded.

      ***There was an `erl` the whole time.*** `devbox.json` has pinned
      `erlang 27` since `int64-migration.md` needed a BEAM for `bench:beam`, so
      `escript` sits in the devbox profile beside `node` and `gren`. What
      blocked this item for three days was a premise in a document that nobody
      checked, and it was repeated here twice and in `representation.md` once.

      *__What it found__ (§Y15.3): Geng's own digits were wrong at every exact
      tie — 750 of the 3,401,741, and 0.19% of every `Float32` — because
      D149's hole below had made Ryu's round-half-to-even rule unreachable.
      Fixed in the port by annotation; the compiler defect is still open.*

      *__The layout half is sharper than R5's example__ (§Y15.2): the two
      runtimes do not merely spell an exponent differently, they choose the
      form by different kinds of rule — JavaScript on a threshold, Erlang by
      which string is shorter — and disagree on __1.2% of doubles__.*

      *__`corpus/accept/inspect-float32` cannot be run against it at all__
      (§Y15.4): the BEAM has no single-precision float, so what
      `float_to_list` renders is the widened double's digits. 7 of its 20
      finite rows agree, and those seven are the small dyadics.*

- [x] **`String.fromFloat` and `inspect` disagree on four values, and R5 says
      they share an implementation** (§Y4, 2026-09-09). R5 pins `inspect` at
      `nan`, `infinity`, `-infinity` and `-0.0`; `String.fromFloat` gives
      `NaN`, `Infinity`, `-Infinity` and `0`. Either `String.fromFloat` adopts
      R5's spellings (a breaking change that drags `String.toFloat` with it), or
      the two keep different contracts — a debug rendering against a data
      conversion whose inverse is `String.toFloat` — and R5 narrows "shared" to
      the digit generator. `docs/m1b-ryu.md` recommends the second.

      *__Decided 2026-09-09: separate contracts.__ The four values stay
      different and the difference is specified rather than incidental; R5
      carries the sentence. The consequence for the port is that
      `String.fromFloat` is not `inspect` without the quotes — the shared code
      is the digit generator plus the finite-value layout, and each function
      wraps it with its own answer for NaN, the infinities and negative zero.
      `String.gren`'s two docstrings are the other half and are the
      implementation's to write.*

      Underneath it is an upstream bug found while surveying:
      `String.fromFloat` renders a NaN as `"NaN"` and `String.toFloat "NaN"` is
      `Nothing`, so the pair does not compose on the one value nothing rules
      out. `docs/upstream/core-fromfloat-nan-does-not-round-trip.md` —
      **reviewed 2026-09-09 and not being filed**, so the round trip is Geng's
      own question. This line said "waiting for review" until 2026-09-12.

- [x] **`core`'s own transparent types above `String` derive no `Inspect`**
      (§G43.6, 2026-09-09). Implicit derivation fires only where the module can
      see the class, and `Inspect` names `String`, so `Basics`, `Maybe`,
      `Result` and `Array` are beneath it and have their instances written in
      `Inspect` itself. The modules *above* it — `Time`, `Json.Decode`,
      `Bytes`, `Crypto`, `Stream` — could derive and do not, because they do
      not import `Inspect`. One import each; mechanical, and deliberately not
      in the same commit as the class.

      *__Done__ (§G44, 2026-09-09), and the list was wrong. Computing the set
      rather than recalling it gives __eight__ modules, not five: `Bytes.Decode`
      and both `String.Parser` modules were missed. Seven of the eight imports
      turn something on and __`Json.Decode`'s turns on nothing__ —
      `Json.Decode.Error`'s `Failure` constructor holds a `Json.Encode.Value`,
      which is abstract and has no instance, and the other three constructors
      are recursive in `Error`, so §G37's greatest fixpoint strikes the whole
      type out with nobody to report to. That import was removed again rather than
      left as a line that does nothing, and the `Value` instance is the item
      below. `corpus/accept/inspect-core-types` is fifteen rows over the seven
      that did.*

- [x] **`String.fromFloat` writes a NaN that `String.toFloat` cannot read**
      (§Y4, 2026-09-09, and Geng's own question as of the same day).
      `String.fromFloat (0.0 / 0.0)` is `"NaN"` and `String.toFloat "NaN"` is
      `Nothing`, so the pair does not compose on the one `Float` value nothing
      in the language rules out — it arrives from `0/0`, from `sqrt -1`, and
      from any JSON or FFI boundary. Identical on stock 0.6.6 and the fork,
      measured.

      `m1b-ryu.md` §Y4 decided that `inspect` and `String.fromFloat` keep
      separate contracts **because `fromFloat` writes what `toFloat` reads**,
      so this is that decision's own premise failing. The fix is three lines in
      `_String_toFloat` — accept `"NaN"` before the `n === n` guard that is
      there to reject `"cats"` — and the guard itself is right and stays.

      Written up as
      `docs/upstream/core-fromfloat-nan-does-not-round-trip.md` and **reviewed
      2026-09-09 as not worth filing upstream**, which is what makes it an item
      here: it is Geng's to fix or to decide against, and waiting on
      `gren-lang/core` is no longer the reason it is open. What a corpus case
      would have to pin is what `String.toFloat` *reads*;
      `corpus/accept/inspect-floats` pins only what `fromFloat` writes.

      The `-0.0` half of the report is the weaker sibling and travels with it:
      `String.fromFloat -0.0` is `"0.0"`, so the sign does not survive either.
      §Y4 decided that one deliberately — `inspect` keeps the sign and
      `fromFloat` does not — so it is not a defect unless the round trip is
      taken as the stronger contract, which is the same question.

      *__Fixed as D168__ (`m1b-str.md` §T24.2, 2026-09-13). `toFloat "NaN"` is `Just`
      a NaN, and every other NaN-making string is still refused.
      `accept/float-string-round-trip` checks it, with stock's refusal recorded as a
      divergence. The `-0.0` half stays as §Y4 decided and the case pins it.*

- [x] **`Json.Encode.Value` has no `Inspect` instance, so
      `Json.Decode.Error` does not derive** (§G44.2, 2026-09-09). The obvious
      rendering is `Json.Encode.encode 0 value` — the compact JSON text, which
      round-trips and is what a person wants to see when a decoder fails. It is
      registered rather than written because a JSON object's **key order** is
      its backend's (insertion order in a JavaScript object, term order in an
      Erlang map), so this would be the one row of `representation.md` R5 that
      is not byte-identical across backends by construction. Pinning the
      instance means pinning a key order in R5 first.
      `Json.Decode.errorToString` is the tool for this today, so nothing
      regresses by waiting.
      *`m1b-json.md` §O3 (2026-09-15): once `Value` is a Geng tree its key
      order is the tree's, not a backend's, so the blocker goes with `Json.js`.
      D218 decides `Inspect Value` as `encode 0` and `Eq` derived, so this
      closes when the port lands.*
      *__Done__ (`m1b-json.md` §O13, 2026-09-15). `Value` has both instances,
      `Json.Decode` imports `Inspect`, and `Error` derives both.
      `Eq` is written rather than derived, because `Obj`'s `Array` of records
      has no witness (§G37.4), and it answers what a derived one would.
      `accept/json-instances` pins them.*

- [x] **Whether `Inspect.arg` parenthesizes a leading `-`** (§G44.3,
      2026-09-09). `arg` parenthesizes on a top-level space, and `-300` has
      none, so `inspect (Time.Offset -300)` is `Offset -300` — which parses as
      subtraction. R5 promises a pinned, byte-identical, readable line and not
      a Gren expression, and `Gren/Kernel/Debug.js` makes the same call for the
      same reason (`indexOf(" ") < 0`), so this is not a regression against what
      `inspect` replaces. It is registered because R5 is pinned and this is the
      one place the rule was decided by implication, and because Ryu adds
      `-infinity` to the same category.
      `corpus/accept/inspect-core-types` pins the current answer.

      *__It was already decided__ (`m1b-classes.md` §G47.8, 2026-09-13):
      `representation.md` R5's bullet "A negative number as a constructor argument is
      not parenthesized" says so and gives the reason. `-infinity` falls under the
      same rule, measured: `inspect (Just (-1 / 0))` is `Just -infinity`.*

- [x] **`Debug.toString` is still there** (§G43.6, 2026-09-09).
      `syntax.md` S8 and D66 say it goes and D16 says `inspect` replaces it.
      `inspect` exists now, so this is a flag day rather than a blocked item:
      delete `toString`, delete `Gren/Kernel/Debug.js`'s tag-matching for
      `Dict` and `Set` — which `Inspect`'s instances have already replaced —
      and find every use.

      *__Done__ (§G45, 2026-09-09), and the middle clause was wrong. The
      tag-matching is not `Debug.toString`'s: `_Debug_toAnsiString` has three
      other callers, and `inspect` cannot serve any of them. __`Debug.log`__ is
      `String -> a -> a` with no constraint, so there is no instance to pick;
      __`_Debug_crash` case 9__ renders whatever an incomplete `case` was
      scrutinizing; and __the REPL__ prints an entry of any type. So the walker
      stays, `Dict` and `Set` special case included, and Geng has two printers.
      The item below is what would close that.*

      *__Finding every use__ turned up one that was not a use.
      `Generate.replRoots` rooted `Debug.toString` by name — not because
      anything called it, but because that binding reached the kernel `Debug`
      module the REPL's printer enters through. `m1a-js-on-core.md` §J17 had
      already written down that this should be an __edge__ under §J13's rule
      and gave one reason for the root: keeping the same root as the old
      graph-walking REPL. __§J18 deleted that REPL__, so the reason had been
      false for a milestone and nothing said so. `Generate.replBackend` supplies
      the edge now. A registered __reason__ is not a registered fact and nothing
      re-reads it (§G45.3).*

      *__It cost one line__ of `core-golden`'s `deps.sha256` —
      `gren-lang-core.Debug`, which lost a binding — and no `link/*.txt` at
      all. `Debug.toString` was already dead in every program the corpus has,
      since it is dev-only and nothing calls it; the one place it was reachable
      was the REPL, and only because `replRoots` named it (§G45.5).*

- [x] **`Debug.log` is unconstrained, so the kernel's untyped printer cannot
      go** — **done 2026-09-12** (D158, §G46). `Debug.log` carries
      `Inspect a =>`, renders with `inspect` in Gren, and hands the kernel the
      finished line; `corpus/reject/debug-log-at-a-function` is the cost and
      `harness/repl/effects` is the evidence — one `Dict`, printed by both
      printers on adjacent lines.

      *__Two of the item's claims did not survive it.__ It said the constraint
      "would let `_Debug_toAnsiString` be deleted": it removes __one of that
      function's three callers__, and the incomplete-`case` crash message and the
      REPL still want the other two, so Geng still has two printers — now a
      statement about a crash path and a development shell rather than about
      ordinary code. And it said "constraining `log` would keep the primitive at
      arity 2 and move nothing in C13's table", which is true of the arity and
      wrong about the table: the row now says the first argument is the finished
      line, which is the whole of what a backend gains.*

      *__What it cost in the fork was two lines, and neither was in `core`.__
      `Type.Resolve.expr`'s `Can.VarDebug` case was `return ()` and
      `Core.Lower.Expression`'s emitted a bare `EGlobal`, both correct while
      `Debug` exposed nothing with a context. With `core` alone changed the
      program compiled and __misapplied__: `A2(Debug$log, tag, value)` against a
      function that had grown a witness parameter, so the witness slot took the
      tag and the crash landed inside `Dict.count`, in the expression that used
      the logged value. A form skipped because it cannot be constrained
      records an assumption, and nothing re-reads it (§G46.1).*

      ***The original entry, for the record***: `Debug.log : Inspect a => String -> a -> a`
      would let `_Debug_toAnsiString` be deleted and would make `core.md` C13's
      `debug_log` take an already-rendered `String` — which matters beyond
      tidiness, because `debug_log` is a primitive on **every** backend, so an
      unrendered value obliges the C and BEAM runtimes each to carry a
      tag-walking printer that knows a `Dict` is a red-black tree. That is
      exactly the debt D142 paid off on the equality side (§G40), and
      `portable-core.md` P1's argument is that a backend should need no walker.
      **Nothing produces `DebugLog` yet** — `Debug.log` lowers as an ordinary
      global — so no backend has been asked the question and the cost above is
      C13's design rather than a measurement. Constraining `log` would keep the
      primitive at arity 2 and move nothing in C13's table (§G45.2).

      The cost is the property `Debug.log` exists for: it could no longer be
      sprinkled on a `Task`, a `Json.Encode.Value` or a function. It is the same
      trade `classes.md` §2.3 makes for `==` and calls the payoff, and it is a
      different matter in the one tool whose purpose is being put anywhere. A
      decision, so registered rather than taken inside a flag day.

      Two callers would remain either way and are their own questions:
      `_Debug_crash` case 9 renders the value an incomplete `case` was handed,
      and the REPL prints an entry of any type (D69 says there is no REPL,
      which makes the second an inherited surface rather than a Geng one).

- [x] **S10's `accept/debug-log-barrier` has nowhere to live** (§G46.6,
      2026-09-12). `run.py --optimize` compiles every accept case with
      `--optimize`, and `--optimize` refuses a `Debug` reference before it emits
      anything — `DEBUG REMNANTS`. So an accept case containing `Debug.log`
      turns the `--optimize` run red however green the ordinary one is, and
      S10's obligation — "`Debug.log` inside a loop runs once per iteration in a
      dev build, and is not hoisted or deduplicated" — cannot be written as an
      ordinary case. It wants either a `case.json` key for a dev-only case, which
      `run.py --optimize` and `cache.py` would both have to honour, or a gate of
      its own like `spike.py`. Not guessed at inside §G46, for §G45's reason.

      *And a measurement whoever writes it needs first: two `Debug.log`s in one
      `let` print in __name order__ on the fork and in source order on stock.
      That is `core.md` C6's binding order, which C6's own paragraph on
      `Debug.log` predicted in advance, and not S8's barrier — a __pass__ may not
      move a `debug_log`, and the lowering is not a pass. The case has to be
      about a loop, as S10 says, or it tests C6 and fails.*
      *Built 2026-10-09 with D640 (`m3-sweep.md` §SW24). The key was there:
      `"debug": true`, which `run.py --optimize` has skipped since D346 for
      `accept/debug-todo`, and no other gate compiles with `--optimize`. The
      case is about a loop, a pair, an unused binding and each native shape,
      and a new `stderr` key holds its lines on every target.*

- [x] **`NO INSTANCE` at a function says "compare" whatever the class is**
      (§G46.4, 2026-09-12). `corpus/reject/debug-log-at-a-function` records the
      message `Reporting/` gives for `Inspect (Int -> Int)`: "A function has no
      structure to compare, and no `instance Inspect` can give it one." The
      sentence was written for `Eq` (§G39), where it is exact, and `inspect`
      compares nothing. The fix is a class-specific clause rather than a shared
      one, and it moves a recorded expectation, so it is its own change.

      *__Done__ (`m1b-classes.md` §G47.2, 2026-09-13). `Eq` and `Ord` compare,
      `Inspect` shows, and another class is told there cannot be an instance.
      `reject/debug-log-at-a-function` moves by those words.*

- [ ] **`Ord` for `Dict` and `Set`** (§G42.5, 2026-09-09). §G41 wrote their
      `Eq` and `classes.md` §2.5 names `Eq` and `Ord` together; both are
      abstract, so neither derives and `compare` at one is `NO INSTANCE`.
      Nothing asks for it — a `Dict` was not a `Dict` key under `comparable`
      either — and the ordering a written instance would pick (keys
      lexicographically, then values) is a choice rather than a reading of
      §2.2, which is why this is registered rather than guessed. `Bytes` and
      `Array.Builder` are the same question with a likelier answer of "none".

- [x] **§7's function-component bullet has no corpus case** (§G42.5,
      2026-09-09). "A record with a function field derives none of the three
      classes, and the error names the field."
      `Error.DeriveComponentIsFunction` does name it, for `@derive(Eq)` and now
      for `@derive(Ord)`, and nothing in the corpus reads the wording. It is a
      reject case with an `expected.txt`, and the implicit half needs a
      different case again: a transparent type with a function field derives
      *nothing* and there is nobody to report to, so what says so is a missing
      instance where someone used one (§G37's split).

      *__Written__ (`m1b-classes.md` §G47.3, 2026-09-13), as
      `reject/derive-function-field`. The error names the field now (the field `run`
      of argument 1) rather than only the argument, which is what §7 asked for.*

- [x] **`Inspect` has no module to declare it in** (§G24.3, 2026-09-08).
      `inspect : a -> String` and `Basics` cannot name `String`, because
      `String` imports `Basics`. The only default-imported module that can name
      it is `Debug`, whose own comment says it is not for packages or
      production. The candidates are a new default-imported `core` module —
      which adds `inspect` to every program's namespace, since D121 makes
      exposing a class expose its methods — or `String`, or `Debug`.
      `classes.md` §1.1 shows the three open classes together and never says
      where they live.

- [x] **`Ord` is not declared** (§G24.2, 2026-09-08). `Basics.compare` is exposed
      and `core` calls it at a type variable in `Dict`, `Set` and every sort, so
      the moment it is a method each of those is a call at a variable. That was
      the sharpest statement of why verb 6 comes before `core`'s rewrite: the
      first constrained signature `core` writes for a function with a body did
      not compile. `Eq` slipped through because its five instances are all at
      concrete types.

      *__Unblocked, not done__ (§G26, 2026-09-07). A call at a variable compiles
      and runs; what remains is `core`'s own edit — declaring the class,
      writing the instances, and putting `Ord k =>` on every `comparable`
      signature in `Dict`, `Set` and the sorts, which is verb 7's 246 and not a
      separate item.*

      *__Done__ (§G29, D130, 2026-09-08). `Basics` declares `class Ord a where
      compare : a -> a -> Order` with five instances, the last of them the
      recursive `Ord a => Ord (Array a)` that `comparable` was hardcoding.
      `comparable` is an ordinary variable name; `Class.Ord` is deleted from the
      unifier rather than pointed at the declared name, because __D130__ makes
      an open class's constraint the elaborator's and a closed one's the
      unifier's — which is also what splits verb 7's flag day in two. `Ord
      Float` is `arithmetic.md` A2's total order, and both float corpus cases
      pass on the fork.*

- [x] **The specializer is not written** (§G26.6, 2026-09-07).
      *__Done__ (§G27, D126, D127, 2026-09-08). `Core/Pass/Specialize.hs`,
      behind `GENG_CORE_PASSES=specialize`, gated by `harness/run.py`'s
      `geng-hs-spec`. Both undecided questions turned out to have answers rather
      than preferences. __D126__: it erases witnesses and not types, because
      `ETyLam` and `ETyApp` have no producer — monomorphizing every polymorphic
      definition would mean building type abstraction first in order to erase it
      in the same pass, which is a frontend obligation and not R1's code-size
      knob. __D127__: `isSpecialized` stays an expression predicate and the
      module-scale question is malformed, because a module legitimately holds a
      binding whose only instantiations are elsewhere; `Core.Program.unspecialized`
      asks it of a linked program, where reachable is defined, and
      `GENG_SPECIALIZE_STRICT=1` refuses to emit one that fails. Measured: on
      every corpus case where it does anything the emitted program got smaller
      (−194 bytes on `accept/derive-parameterized`), and a program with no
      classes is emitted byte-for-byte unchanged.*

      **A new default-imported module, `Inspect`** (§G43, 2026-09-09), chosen
      over `String` and `Debug`: `String` is the module about one type and this
      is a class about every type, and `Debug` says it is not for packages or
      production, which is the opposite of what D16 makes `inspect`. The module
      holds the class, the instances for everything beneath it in the import
      graph, and the three functions a derived body calls, so R5's format is one
      Gren file. `corpus/accept/inspect-format` is 48 rows of R5.

      Two things came with it. A **record** needed its witness built at the use
      site for `Inspect` and for `Ord` — `Type.Resolve.isStructural` still said
      `Eq` alone, so §G42 had shipped with `compare { x = 1 } { x = 2 }` failing
      and nothing asking; both are built and `derive-ord` has the rows now
      (§G43.3). And R5 needed four corrections, including that its `Cons 1 Nil`
      example is not a program: a Gren constructor takes at most one parameter.

- [x] **A local constrained definition is not specialized** (§G27.6,
      2026-09-08). `Core.Pass.Specialize` indexes top-level bindings, so a
      `let`-bound annotated definition carrying a constraint keeps its
      `EWitLam` and its call sites keep their `EWitApp`. Correct and slow, per
      §G27.3. Nothing in the corpus or in `core` writes one; what will say so
      when something does is `GENG_SPECIALIZE_STRICT`, which is on for
      `geng-hs-spec`.

      *__D170 makes one easier to write without meaning to__ (`m1b-classes.md`
      §G49.9, 2026-09-13). A local helper whose only numeric content is a
      literal used to take no witness, because the literal raised nothing. It
      is a `fromInt` now, so its context is inferred. In the front end that is
      `node`'s `FileSystem.accessPermissionsToInt` and its `numberFor`, which
      calls `$w2.fromInt(0)` at run time. `accept/literal-at-a-type-variable`
      leaves out a local-function row for this reason: `GENG_SPECIALIZE_STRICT`
      refuses one, and it refuses the same program with `y + y` in place of the
      literal.*

      *__Measured across the suites__ (`m1b-classes.md` §G54.5, 2026-09-18).
      Every program `suites.py` builds, 27, was built with
      `GENG_SPECIALIZE_STRICT=1`. Fourteen fail it, every one through a local
      constrained definition: `test`'s `Test.Runner.String.Format.escapeUnicodeChars`
      (a local `isAsciiChar`) in every program on `test-runner-node`, and
      `core`'s `Random.weighted` (a local `normalize`) in every one that fuzzes,
      which is where the 3 or 5 bindings in most of them come from, and a local
      helper in a suite's own
      code for the rest: `core`'s suite 10, `test`'s 8 and 5, `compiler-common`
      5, `bignum` 1 (`BigDecimal.fromFloat`'s `go`), `gren-toml`'s two 3 each
      (`Toml.chooseError`). The thirteen that pass are `node`'s integration
      programs, `gren-argparse`'s examples, `gren-unit-node`'s and
      `gren-civil-time`'s. `suites.py` holds each program to its list now
      (D356, §G54.6): a site the pass newly gives up on fails the gate, and so
      does one it stops giving up on, until the record comes down.*

      *__The corpus reached one in `node`__ (`m1b-source.md` §SO15.3,
      2026-09-16). `HttpServer.dictFromPairs` has an unannotated local `mapper`
      that calls `Dict.set`, so it generalizes over the constraint. Its only
      caller used to be kernel code. Once `onRequest` became Geng,
      `accept/node-http-server` failed on `geng-hs-spec` alone, naming
      `Dict.setHelp`, `Dict.set` and `dictFromPairs`. A pure program with the
      same eleven lines fails the same way. The helper now has a monomorphic
      annotation, and the gap itself is untouched. **What will reach it next is
      unannotated helpers like this one**, in package code written for stock
      Gren, not the annotated definitions this entry was written about.*

      ***Done: D357** (`m1b-classes.md` §G55, 2026-09-18). A local gets one
      copy per closed witness row in its own group, inside a copy of its
      enclosing definition too, and is dropped once nothing refers to it.
      `accept/local-constrained` holds the shapes, and every list `suites.py`
      records is empty.*

- [ ] **Type-level monomorphization has no producer to erase** (D126, §G27.1,
      2026-09-08). `ETyLam` and `ETyApp` are in C2, in the wire format and in
      `tests/Core/WireSpec.hs`, and nothing builds one. Turning R1's knob to its
      other position — a copy per *type* instantiation, not only per witness —
      needs the lowering to emit them first, which `Core/Lower/Expression.hs`
      declined at M1a for a reason that still holds: an instantiation computed
      at every use site for a node nothing reads. Not a defect; the precondition,
      written down.

- [ ] **A witness-abstracted binding's Core type omits its witnesses**
      (§G26.1, 2026-09-07). The `EGlobal` for one carries the type it has after
      they are applied, and so does the `EWitApp` at the use site. It is L2's
      simplification for binder types rather than a new one.
      *__Amended__ (§G27.6, 2026-09-08): it does __not__ end with the
      specializer, because the specializer does not read those types — it reads
      the witness expressions, which name their instances outright. A copy's own
      type is the generic one with the constraint list dropped and the `TForall`
      kept, so it still quantifies variables the instantiation has fixed. Same
      looseness, one more instance of it, and it ends when something reads these
      types.*

      *__The copy's half is done__ (§G29.8, 2026-09-08), and the thing that read
      the types was the Core → C spike: `Low` gave a specialized copy boxed
      parameters where the call site passed an `int32_t`. A copy's type is now
      the generic one with the variables its key fixed substituted in, read off
      the witnesses — an instance's table binding carries the concrete type, and
      matching it against the generic witness parameter is where the answer was
      already written. `Core.Pass.Specialize` grew `fixed`, `witType`, `matchT`
      and a `retype` traversal. What remains open is the __use site__: an
      `EGlobal` for a witness-abstracted binding still carries the type it has
      after the witnesses are applied.*

- [ ] **A method whose own signature names a second class is refused**
      (§G26.5, 2026-09-07). §G21.1 lets `class Ord a where compare : Eq a => …`
      canonicalize; one class picks the instance and nothing passes a witness
      for the other, so it is `UNSUPPORTED METHOD SIGNATURE`. Registered rather
      than built: nothing declares such a method, and `classes.md` §1.3 keeps
      the open classes free of superclasses on purpose.

- [x] **Calling a method on a literal needs verb 5** (§G23.5, 2026-09-07).
      `size 5` reports `UNRESOLVED CLASS METHOD` naming `number`: a numeric
      literal's type is an unsolved numeric variable and a variable is not a
      lookup key.
      *__Done__ (§G28, D128, D129, 2026-09-08). `same 3 3` compiles and runs.
      __D128__: the rule has __two moments__, not the one §G4's brief named —
      an annotated definition whose type has no variables is a
      `CLet [] [] header …`, which pops no rank and generalizes nothing, so
      `main : String` with a literal in it never reaches generalization time at
      all. Measured before it was written down: with only the
      generalization-time rule, not one `FlexSuper` reached `generalize` in the
      whole module. The second moment is the end of the solve, and the two are
      one rule with two witnesses that nothing can reach the variable — the
      header, or the module environment plus never having been generalized.
      __D129__: the rule is an ordered candidate list checked against the
      unifier's own membership table, so §0's `Fractional` clause falls out and
      its "type error" clause turns out to be `Class.inhabited`'s already.
      Measured: it fires nowhere in `core` (`deps.sha256` unmoved) and nowhere
      in the pre-existing corpus, so its evidence is `accept/defaulting` and
      `reject/method-at-a-numeric-variable`.*

- [x] **An unannotated definition cannot carry an inferred constraint**
      (§G29.6, 2026-09-08). **Done** the same day (§G33, D136, D137).

      Both shapes, and they got the two different answers §G29.6 predicted they
      would want. __D136__: an unannotated definition that takes *arguments*
      carries the context the elaborator infers for it, and `Type.Resolve.run`
      is a fixpoint over the module — a use of a name is answered against the
      contexts the pass before it knew, an error saying "this constraint is at
      an unconstrained variable" is attributed instead of reported, and a pass
      that learned nothing is a pass whose errors are real. Recursion needs no
      special case; it is what the second pass is for. __D137__: one that takes
      *none* does not, because a witness would turn a value into a function —
      `classes.md` §0's rule closes its variable instead, which is Haskell's
      monomorphism restriction reached from the cost rather than from the
      syntax. The closed half is exempt for the same reason it is the rule: a
      closed constraint passes nothing, so `zero = 0` keeps `Num a => a`.

      §G29.6 said closing it meant "the elaborator's answers reaching the
      solver", which is D113's phase-after-unification design. **That was
      wrong** and the estimate is worth keeping: the missing piece was not a
      phase but a scope — the elaborator was asking one question per use site
      when the question is one per module. About 300 non-comment lines over
      seven modules, no new phase, and `Ord` stayed out of the unifier.

      What it unblocked, which is what §G30.2 said was the point: six
      workarounds came out of three vendored packages, `core`'s `Random`
      included, and only those three modules' Core moved.

- [x] **`Appendable` is closed, method-less, and dispatches on `typeof`**
      (§G34, D138, 2026-09-08). **Closed the same day** (§G35, §G36).
      `class Appendable a` has no methods, so
      `append : Appendable a => a -> a -> a` passes no witness, so
      `Gren.Kernel.Utils.append` decides what it was handed at runtime:
      `if (typeof xs === "string")`. It is the last such test in the operator
      set, and D2, D8 and R2 leave it nowhere to live — a string append and an
      array append are different machine operations on different
      representations.

      **D138 is taken and the plan is §G34.6**: promote `Appendable` to an open
      class with `append : a -> a -> a` and instances for `String` and
      `Array a`, and make `++` its method. This *amends* D13's second half,
      which said `++` would be dropped. Three things moved the decision — the
      "typechecker magic" it was argued on is already gone (§G18, D135, leaving
      31 occurrences over seven files); the replacement it named is the
      **reversed** function, so applying it literally would have silently
      reversed 852 concatenations; and the drop measured at 852 `++` in 532
      chains over nine trees, a third of them chains with no two-argument form.

      Six steps, each leaving the gates green, ending with a corpus case at both
      types and a `bench/` note on whether the direct kernel call beats the
      `typeof`. The one piece of compiler work — an infix declaration naming a
      class method — is what `(==) → eq` needs next anyway. Priced before
      starting: 17 of 51 pinned dependency modules and 13 corpus goldens move,
      `appendable` leaves the error vocabulary, and D132's silent arity break
      cannot fire because no kernel JavaScript calls `_Utils_append`.

      *__Built__ (§G35, §G36, 2026-09-08). `Gren.Kernel.Utils.append` is
      deleted, `Type.Class.Class` is one constructor, and no call site changed.
      __The step order was wrong and the plan says why__ (§G34.7): steps 1 and 3
      are one step, because a module may not declare a method and a value of one
      name (§G20), so the compiler work had to come first rather than second.
      Against the estimate: __19__ of 51 dependency modules moved, not 17 — the
      count was made by grepping `++`, and a module that only reaches it through
      another is invisible to that; 13 corpus goldens, exactly; and __no__
      reject recording moved at all. `accept/append-class` is the new case and
      `accept/closed-class-constraint` was rewritten to `Num`, which is now the
      only closed class.*

- [ ] **`++` no longer folds a literal chain into one JavaScript `+`**
      (§G36.6, 2026-09-08). `Generate.CoreJS.Expression.append` flattened a run
      of `Basics.append` and emitted one `+` chain whenever a literal appeared
      in it. D138 deletes the name it was keyed on, so `"{-" ++ text ++ "-}"` is
      now two calls to the `String` instance's method where it was one `+`.

      Measured in `bench/append`: about 5% on the operation with nothing else in
      the loop, about 2% on a whole program, and nothing at all at `Array a`.
      The same change made the *non*-literal case about 30% faster by deleting
      the `typeof`, so `++` is ahead on balance.

      The fix is to key the special case on the `String` instance's binding
      instead, which is **sounder** than what it replaced — chosen by the type
      rather than by asking the value at run time — and is five lines. What is
      wrong with it is that it writes a mangled instance name,
      `String.$i$Appendable$String$append`, into the backend. Left undone
      deliberately; do it if `++` shows up in a profile, and do it for
      `Array a`'s `.concat` at the same time.

- [x] **What `Ord` costs at runtime is not measured** (§G29.8, 2026-09-08).
      Every `<` is a `compare` and an `Order` now, `Array.sort` is
      `sortWith compare` rather than the kernel's structural sort, and comparing
      two arrays is a Gren loop rather than `_Utils_cmp`. The specializer removes
      the witness and folds the projection, so what is left is a call and an
      allocation per comparison. `bench/` is where that gets a number and it has
      not been run against this.

      *One of them is asymptotic rather than constant and is worth naming:
      `Array.sortBy` was `_Array_sortBy`, which computed each key once; it is
      `sortWith (\x y -> compare (toKey x) (toKey y))` now, which computes two
      per comparison. Decorating and undecorating in Gren would restore the
      count at the price of an allocation per element, and which is better is a
      measurement rather than a preference.*

      *__Measured__ (`m1b-classes.md` §G47.5, 2026-09-13; `bench/ord-cost`). Against
      stock, specialized: `Array.sort` 1.39×, `sortBy` 1.43×, a `<` loop 1.26×, a
      `Dict` 1.06×. The sort constant is the Gren merge loop, not the dispatch.
      Decorating `sortBy` by hand is no faster (4.25 ms against 4.11 ms), so
      `sortBy` stays as it is. The unspecialized numbers are what §G47.7's
      recommendation rests on.*

- [x] **`Array` has no `Eq` instance** (§G29.9, 2026-09-08). `Ord (Array a)`
      exists because `comparable` admitted an array of comparables; its `Eq`
      twin was not written because nothing needs it yet. `@derive(Eq)` on a type
      with an array component will.

      *__Written__ (§G37, 2026-09-08), because implicit derivation needed it
      immediately: a recursive transparent type reaches itself through an
      `Array` more often than through anything else. Lengths first, then an
      element walk that stops at the first difference — which `Ord`'s cannot do,
      because it has to say which way round the difference goes.*

- [x] **§0's ambiguity error is not built** (§G28.5, 2026-09-08). A variable
      that is unresolved and __not__ defaultable — an ambiguous `appendable`, or
      a user class alone — is left as it is rather than reported. Nothing
      produces one today: a declared class's constraint never reaches the
      unifier's vocabulary (§G21.3), so the only non-defaultable sets are
      `Appendable`'s and D13 deletes those. It becomes reachable, and therefore
      writable, in verb 7.

      *__Reachable now__ (§G33.2, D137, 2026-09-08), and with a program that
      says so: `empty = Set.fromArray []` is a value whose only constraint is an
      open class, so §0's rule has no candidate to close it with. What it
      reports is `UNCONSTRAINED TYPE VARIABLE`, which is true and whose
      suggested fix — write the context down — works. The message §0 asks for
      is still owed.*

      *__Built as D166__ (`m1b-classes.md` §G47.1, 2026-09-13). `AMBIGUOUS TYPE`
      names the variable and the class for a variable no signature names, which is
      `inspect []` and `empty = Set.fromArray []`. A rigid variable keeps
      `UNCONSTRAINED TYPE VARIABLE`. `reject/ambiguous-type` holds all three.*

- [x] **An inferred closed constraint does not reach Core** (§G33.5,
      2026-09-08). `countDown`'s published annotation says `(Num a, Ord a) =>`
      and its `Core.TForall` names only `Ord`, because `Core.Lower` reads the
      elaborator's answer and the elaborator only ever sees open classes. Not a
      regression — an unannotated definition's Core type has never carried a
      closed constraint, and `zero = 0` still lowers as `zero : number` with no
      quantifier at all — but half a context reaching Core is worse to explain
      than none of it. The closed half is on the solved annotation, so what is
      missing is a merge, at the one place that has both.

      *__Closed by D144__ (`m1b-int.md` §I11.2), which merged the solved
      closed constraints into what `Core.Lower` reads.
      `harness/core-golden/accept/inferred-constraint/Helper.core` says
      `forall number. (Basics.Num number, Basics.Ord number) => …` now. The
      box was left open by oversight and ticked 2026-09-13.*

- [ ] **A signature may promise more than it delivers, in dead code** (§G33.1,
      2026-09-08). `f : a -> Bool` with an unused `let g y = x <= y` in its body
      compiles: `g` gets an inferred `Ord a` and a witness parameter that
      nothing ever supplies. Sound — the parameter is never applied, and any
      *use* of `g` is refused — and looser than GHC, which rejects it outright.
      It is the cost of `quantifier` not consulting an enclosing signature,
      which it cannot do by name (§G33.3) and has no other handle for.

- [x] **A method call at a type variable is not compiled** (§G23.4, 2026-09-07).
      Inside `f : Sizey a => a -> Int`, and inside the body of
      `instance Sizey a => Sizey (Array a)`, `size` is used at a variable and
      there is no instance to pick: the call needs a witness passed in. Core has
      `EWitLam`/`EWitApp` and R1 says every backend must emit them; none does,
      and `Generate.CoreJS` errors on both. So it is an error message today,
      and what removes it is verb 6 — specialization, or the witness path R1
      keeps for the semantics.

      *__Done, and it is the witness path__ (§G26, D125, 2026-09-07). A witness
      for `C t` is a __record of the class's methods at `t`__, so `EWitLam` is a
      function, `EWitApp` is a call and `EAccess` takes a method out of one:
      `Generate.CoreJS` gained two lines and no machinery. Every instance now
      has one more Core binding holding its method table, under the name its
      head already published, and an instance with a context is an `EWitLam`
      over that context — so the recursive case falls out by construction rather
      than by a deeper lookup. Measured: no `link/` golden moved, because a
      witness nothing needs is dead code the linker already drops.*

      *`CMethod` is gone with it. The question is no longer asked only of method
      uses, and the solver has a different constraint form for each of the four
      ways a name is used — one of which, `CLocal`, copies a generalized
      variable without naming its parts. So the elaborator matches a name's
      declared type against the type the solver recorded for the node instead,
      which is one rule for all four and is possible only because M1a records a
      type per node for an unrelated reason (§G26.2).*

- [ ] **`gren docs` has nowhere to put a class** (§G20.5, 2026-09-07). The
      published docs format has values, unions, aliases and binops, and a
      package that declares a class cannot generate documentation — it is a
      hard error rather than a silent omission, so it cannot be forgotten.

      *__It was a silent omission on a warm cache__, found 2026-09-08 while
      making `core` declare one and fixed in the same breath. `Build.crawlKnown`
      took the cached path for any module whose bytes had not changed, and
      `SCached` carries no docs — so the second `gren docs` of an unchanged
      package wrote `{}` and exited 0, for every package, class or no class.
      Measured on `core`: 310,869 bytes cold and 2 bytes warm, against stock
      producing the same 310,869 both times. A module whose docs are wanted is
      no longer eligible for that path.*
      `classes.md` §2.4 makes a type's class set part of what a package
      publishes, so this is a docs-format question (and `packaging.md` K4's)
      rather than a missing case.

- [x] **Every declared class lowers as `Core.Open`** (§G20.5, 2026-09-07).
      `classes.md` §1.2's four closed classes are compiler-known — their
      membership is a table in `Type/Class.hs` — and there is no source syntax
      that says `closed`, so nothing a module can write is one. What marks them
      when `core` declares `class Num a where` is verb 7's question; guessing
      at it now would put an answer in a field a backend reads for layout.

      *__Done__ (§G32, D135, 2026-09-08). The table is what marks them.
      `Core.Lower.Type.lowerClass` asks `Class.isClosed` of the qualified name,
      so `Basics.Num` is `Core.Closed` and everything a
      user declares is `Core.Open` — which is §8.3's gate said in the IR, since
      an instance is the only way into an open class and there is no way at all
      into a closed one. The declaration itself is ordinary source: __D133__
      makes a class body optional, because a closed class has no methods and the
      constraint still has to be nameable.*

- [ ] **`gren-format-lib`'s suite has four stale comment fixtures** (§G17.3,
      found 2026-09-07). Its `tests/` pinned the published `compiler-common`
      3.0.0 while `geng fmt` ships the `geng` branch, so the suite was green
      against a parser the tool does not use. M1b's AST change forces the
      pairing — 3.0.0 no longer has the types the formatter needs — and against
      the real parser **4 of 419** fixtures fail.

      *__Folded into the `Int` section's "`gren-format-lib`'s own test suite
      cannot build in this checkout"__ (2026-09-13). The suite has not built
      since D131, so these four cannot be seen until that entry closes; this
      one records what the suite will say when it runs again, and is not
      separate work.*

      *__They are not the class work's.__ The experiment is running the
      unmodified formatter against each parser in turn: 415/415 against
      registry 3.0.0, 411/415 against the `geng` branch. The four are
      consequences of the fork's own earlier parser fixes — `15ea594`
      "declaration start positions" and `2b32d95` "a keyword ends where the
      grammar says it does" — reaching a formatter whose comment-placement
      fixtures were written against the behaviour those commits corrected.
      Three are a comment inside an `import` and the sort; one is
      `type {- c -} alias`.*

      *This is D86's hazard in its plainest form, and it was invisible for as
      long as the two halves were tested against different parsers.*

- [x] **A repository the user owns keeps `geng` on its own `origin`, and both
      scripts now say so** (2026-09-07, confirmed in review). There is no fork
      of one's own project, so `geng` is pushed to and restored from the real
      repository. `vendor-pins.tsv`'s header and `vendor.sh`'s own comment had
      always said this; neither script implemented it, because the rule had
      never run on a user-owned checkout — none had work past its pin until
      `gilramir/gren-format-lib` got the formatter's half of verb 1.

      *__`push.sh`__ demanded a backup remote from every fork and called an
      empty column "this work exists only on this machine". Found by
      `--dry-run`, which is what it is for.*

      *__`vendor.sh` was the worse half__, and nothing would have reported it:
      restoring `geng` was reachable only through a backup remote, so a fresh
      clone of a user-owned repo fell through to __cutting `geng` at the
      pin__ — discarding, on a new machine, exactly the work that only origin
      held. Both now pick the remote from who owns the repo and take the same
      path through it.*

      *__And that origin has to be pushable__: `ssh`, not `https`. `vendor.sh`
      cloned everything over https, which is right for a `gren-lang/*` fork —
      its origin is upstream and is only ever fetched — and wrong for a repo
      the user owns, whose origin is the thing `push.sh` pushes to. User-owned
      checkouts are now cloned from `git@github.com:` and an existing https
      origin is corrected in place, since these two predate the rule. A fork's
      origin is left exactly as found.*

### M1b — resource safety in `Task`

- [x] **`Task.bracket` and `Task.finally` in `core`** (D57, D103–D106,
      `docs/m1b-bracket.md`). Gren had no resource-safety combinator at all;
      without one, M3's `os` programs leak every file handle on the failure
      path. Release runs on success, failure and cancellation.

      *__It could not be a library__ (D103). The nine-line version on `andThen`
      and `onError` satisfies three of the four clauses and fails the fourth,
      because `_Scheduler_rawKill` drops `proc.__stack` whole and every frame a
      library `bracket` parked there goes unrun. Cancellation is not
      hypothetical: `Task.concurrent`'s own failure handler is `killAll()`, so
      a bracket in a sibling of a failing task leaks on stock Gren today. So
      the release handler is a third kind of stack frame — one the unwind loop
      reaches on success and failure alike, because its tag matches neither —
      and 58 lines of `Gren/Kernel/Scheduler.js`. `finally` is three lines of
      Gren on top.*

      *__The corpus reads the fork's `core` now__ (D104), which it never had:
      the one project shell pinned the registry's 7.4.2, so every gate here was
      running the fork's compiler against stock's `core` — five source files
      behind the checkout, `core#138` among them. `stock-gren` keeps the
      published one, because it is the pre-fork oracle. Of the 46 dependency
      modules `deps.sha256` pins, three moved: `Crypto`,
      `String.Parser.Advanced` and `Task`. The corpus did not move at all.*

      *__A case can be an effect__ (D105). `bracket`'s release handler is a
      `Task Never {}` and has nothing it can contribute to a `results` array,
      so `"shape": "task"` exposes
      `run : (String -> Task Never {}) -> Task Never {}` and the ordering of
      the lines is the expectation. The writer is a parameter because
      `Console.write` (P1) does not exist yet.*

      *__Cancellation releases in a process of its own__ (D106), innermost
      first, and `__root` stays the only field a kill clears — the first
      version cleared `__stack` too and crashed the corpus, because `rawKill`
      is reachable from inside a callback whose caller reads `__stack` on the
      next line.*

- [x] **`Task.concurrent` waits for its cancelled children's releases** (D107,
      D108, `docs/m1b-bracket.md` §E11–§E13). Taken the same day D106 deferred
      it, because D106 deferred it for a wrong reason worth recording: it
      called the missing guarantee an *interleaving*, which P7 and §N7.3 forbid
      the corpus asserting on. It is not one. An interleaving is the order two
      **running** children's effects reach the world; this is a happens-before
      edge — the release handler had finished before `concurrent` answered —
      and §N9.3 states it and P2 hands it to `concurrent`. It was already
      specified. It was a bug, not unscheduled work.

      *__Cancellation is a task, not a signal__ (D108). `_Scheduler_rawKill`
      returns what the cancellation has left to do, and its two callers wait
      rather than start. That is what lets `concurrent` keep the promise; it
      also makes `Process.kill` answer after the killed process's release
      handlers rather than after they are queued — which is what §N9.2's
      `cancel : Fiber x a -> Task Never {}` has to mean — and it makes
      `bracket`'s innermost-first survive a scope boundary, since a binding's
      kill may hand back a task and `rawKill` sequences it before the process's
      own release frames. D106 had shipped an outer handler racing an inner
      scope's in a second process.*

      *__The case fails against D106's scheduler__, which is what says it pins
      something: it loses three of its lines, two of them because the parent's
      write raced a release handler's write — §E9's `Stream` defect surfacing
      as a corpus diff.*

- [x] **`Task.race` does not exist** — built the same day it was registered
      (D109, D110, `docs/m1b-bracket.md` §E14–§E16). Kept below as written,
      because both questions it said a decision had to answer were answered.
      `portable-core.md` P2's module table
      lists `core`'s `Task` as having `concurrent` **and `race`**, and §N9.2
      gives it a signature — `race : Array (Task x a) -> Task x a`, a scope
      whose first *result* settles it and cancels the rest. Gren has only
      `concurrent`, and nothing in this register had asked for the other; it
      was found while reading P2 for D107.

      *__The first result is the first to settle, not the first to succeed__ —
      §N9.2's "first result" reads either way and the difference is the whole
      function. The canonical use is a timeout,
      `race [ work, sleep n |> andThen (\_ -> fail Timeout) ]`, whose winning
      branch **fails**; under first-success-wins a timeout could never win. The
      signature says the same thing: with first-success-wins, all-children-fail
      has to answer with one `x` chosen from n errors, and there is nowhere to
      put the rest. §N9.3's fail-fast default agrees. So `race` is not — as an
      earlier draft of this entry said — `concurrent`'s `settle` with the roles
      exchanged; it is simpler, and any child settling settles the scope.*

      *__What D107 and D108 give it for free__: the losers are cancelled, their
      `bracket` release handlers run, and `race` does not answer until they
      have. `race [ readTheFile, timeout ]` has closed the handle by the time
      the caller sees `Timeout`.*

      *__Two things a decision has to say__, neither of them answered anywhere:
      what `race []` does — it has no `a` to produce and no `x` to fail with,
      so it either never completes, which is an honest deadlock and a bad
      default, or the signature changes; and that which child wins when two
      settle in the same round stays __unspecified__ (P7, §N7.3).*

      *__Both answered__ (D110, D109). The signature changes:
      `race : Task x a -> Array (Task x a) -> Task x a`, so the empty array
      stops being expressible and the caller — who is the one who knows what an
      empty set of mirrors means — says so at the call site. "Never complete"
      was rejected on the grounds the design already used once: P7 will not let
      an unanswerable wait hang either, and makes `Source.next` on an empty
      source a crash. Ties stay unspecified. `concurrent` and `race` are one
      function in the kernel, `_Scheduler_scope`, differing in what a child
      succeeding means — so a scope's fail-fast, its cancellation and D107's
      waiting have one implementation and the second scope did not
      reimplement them.*

- [x] **A sequential `race` is not a race** — and P7 and §N9.2 both currently
      say M3 runs one. §N9.2: "M3's single-process interpreter runs them
      (sequentially, order unspecified)". For `concurrent` that is sound —
      running the children in some order still produces all of their results,
      and only the interleaving of effects differs, which §N7.3 already keeps
      unspecified. For `race` it is not: running the children in order means
      the first one to be *started* is the first to settle, so `race` returns
      element 0 always, a timeout never fires, and P7's carefully unspecified
      **order** becomes the specified **answer**.

      So one of three things has to give, and P7 says nothing about it today
      because its table does not list `race` at all: D18's interpreter
      interleaves at effect boundaries, which is the "scheduler with one
      process" §N7.2 already asks for and would make `race` work; or `race` is
      refused on `os` at M3, which costs P7 its "nothing needs to be refused";
      or `race` is specified as returning the first *element* on a
      single-threaded runtime, which is not a semantics anyone should write
      down. §N7.2's scheduler is the answer this register expects, and it is
      already an obligation — this is the first thing that makes it load-bearing
      rather than tidy.
      *Ticked 2026-10-20 with the evidence `m3-closeout.md` §CL4 gives (§CL31): §NA7 built §E18's scheduler natively (D495)
      and `geng-c` runs `task-race`.*

- [ ] **A kill racing a settle in the same `concurrent`.** Killing a
      `Task.concurrent` that is already settling — finalizers spawned, answer
      deferred behind them — does not wait for that chain a second time,
      because the spawned finalizer process is not a handle anything holds. It
      costs an ordering rather than a release. Closing it wants a scheduler
      that can join a process, which is M3's shape anyway (§N7.2).

- [x] **A kill between an acquisition's answer and the body leaked what was
      acquired** (Dnene251, `m1b-bracket.md` §E19), on all three schedulers.
      *Fixed 2026-12-28: the frame is there from before the acquisition;
      `bracket-killed-after-acquire`.*

- [x] **A kill while a release handler waited abandoned the rest of it**
      (Dnene252, `m1b-bracket.md` §E20), on all three schedulers.
      *Fixed 2026-12-28: a handler once begun runs to its end and the kill
      waits for it; `bracket-killed-while-releasing`. With it, a release
      handler that calls a `gen_server` while its whole BEAM tree is killed no
      longer hangs.*

### M1b close-out — before M2

The order the pre-M2 review agreed on 2026-09-13 (`state-of-geng.md` §6 item 1).
The M1b *language* work is done; this is the rest of the charter that M2 cannot
start without, in dependency order. Items already registered elsewhere are
referenced rather than repeated.

- [x] **Rename the command from `gren` to `geng`** (D174 step 1,
      `packaging.md` K10). The binary, `GENG_HOME` and the cache directory, the
      help and report text, `GREN_BIN` in `build_front_end.sh` and the front
      end's `Main.gren`, and the harness's names for the fork. Stock Gren and
      the `stock-gren` target keep theirs. First, because `geng protobuf` is
      the next subcommand and should not be added under the old name.
      *Done 2026-09-13 (K10 "As built"): both binaries, `GENG_BIN`,
      `GENG_HOME`, the reports and the harness. The front end no longer
      downloads a backend, since the one it fetched was stock's.*
- [ ] **`geng protobuf` and a Geng protobuf runtime** — registered under
      "Named risks". Starts as a brief (survey before code) and has to settle
      `state-of-geng.md` §2.10's open question: `m1a-wire.md` §B4 holds
      generated code to C10's unknown-field hard error, which is right for Core
      and wrong for ordinary proto3.
      *Surveyed 2026-09-13 (`m1b-protobuf.md`).* §Q2 measures that a conforming
      codec plus a `canonical` check refuses everything the strict reader
      refuses for a protobuf reason. §Q3 finds K5's enum-prefix rule collides.
      §Q4 finds three `Bytes` defects that come first: `fail` crashes, `bytes`
      reads past its input (two new upstream reports), and `flatten` ignores
      offsets (core#137). §Q7 holds seven questions, and §Q8 the steps.
      *§Q7 decided 2026-09-13 as D175–D179. Step 1 done the same day (§Q11): the
      three `Bytes` defects are fixed in the fork, with three corpus cases.*
      *Steps 2 and 3 done 2026-09-13. §Q12: K5's table is complete (D180–D182),
      and §B4 carries D175's amendment. §Q13: the runtime `geng/protobuf` is in
      `packages/protobuf` (D183), held by `accept/protobuf-wire` and
      `accept/protobuf-messages`. Writing it found a D2 hole in
      `Bytes.Decode.unsignedInt32` and that `Bytes` had no `Eq` (D184).*
      *2026-09-14, §Q14: a third case, `accept/protobuf-edges`, holds the edges
      the first two left. It found `Bytes.toString` dropping a leading U+FEFF
      (fixed in the fork, `accept/bytes-tostring-bom`, a new upstream report)
      and a nesting cliff (below). Next is step 4, the `.proto` parser in the
      front end.*
      *2026-09-14: D185 puts the generator in the front end, and D186 scopes
      step 4's parser to accept `map` and refuse `import` (§Q10).*
      *2026-09-14, §Q16: D187 is done. A failed decode says where and why, and
      `canonical` names the rule. Next is step 4.*
      *2026-09-14, §Q17: step 4 is done. `geng protobuf [--describe]` reads
      proto3 in the front end (`Proto.*`), refuses what `protoc` refuses and
      what it does not read yet, and matches `protoc`'s descriptor on
      `v5.proto`. `harness/proto.py` is the eighth gate. Next is step 5, the
      generator, first run on `v5.proto`.*
      *2026-09-14, §Q18: step 5 is done. `geng protobuf --output=DIR` writes a
      module per file (`Proto.Generate`, D189, D190), refuses D182's
      collisions, and writes `Demo` and `Edges` as they were written by hand.
      Its `v5.proto` module round-trips all 149 corpus modules and gives
      `wire.py`'s authored files the answers written for them, as `wire.py`'s
      sixth check. Next is step 6, the Core layer over the generated types.*
      *2026-09-14, §Q19: step 6 is done. `Geng.Core.Wire.read`, in
      `packages/core-wire` beside the checked-in `Geng.Core.V5` (D191), reads
      all 149 corpus modules and refuses all 34 of `wire.py`'s malformed files,
      twelve of them new. Steps 7 (user schemas) and 8 (the conformance
      runner) are what is left, and neither is needed by M2.*
- [ ] **`geng protobuf` refuses `packed = false` and `allow_alias = true`**
      (D188, `m1b-protobuf.md` §Q17.1). `protoc` accepts both. The first needs an
      encoder that writes a repeated number unpacked, which D181's table does not
      have, and `canonical`'s `NotPacked` rule would then refuse what such a
      writer wrote. The second needs a rule for which of two constructors a
      decoded number becomes, beside D176's. Neither is in `v5.proto`; both
      are wanted before user schemas (§Q8 step 7).
- [ ] **`geng protobuf` refuses `import`** (D186). An import path, file
      resolution and one module per imported file, with K5's `import` row and
      the well-known types behind it. Not needed for `v5.proto`; wanted before
      user schemas (§Q8 step 7) are more than one file.
- [x] **`geng/protobuf` cannot say why a decode failed** (`m1b-protobuf.md`
      §Q13). *__Planned 2026-09-14 as D187__ (§Q16), for the next session and
      ahead of step 4. `core` gains `Bytes.Decode.failWith` and
      `decodeWithReason`, and the runtime names each rule it fails on.* `Bytes.Decode.decode` answers `Maybe`, so `decode` and `canonical`
      answer `Nothing` with no byte offset and no rule. The Haskell reader's
      messages remain the reference for §B7's table. Wants either a `core`
      addition or a `Result` threaded through the runtime, decided when step 6's
      Core layer shows what M2 needs.
      *__Done 2026-09-14__ (§Q16.4). `decode` and `canonical` answer
      `Result Protobuf.Decode.Error a`, an offset and a `Protobuf.Rule.Rule`.
      `canonical` names which of C10's rules a refused input breaks, by reading
      it once more with the rules checked field by field, which needed the
      decoder to know `optional` and `oneof` members: two new functions,
      `Protobuf.Decode.optional` and `oneof`. `accept/bytes-decode-reason` is
      new, and the three protobuf cases' refusal rows name offset and rule. A
      successful decode costs under 1% more (`bench/protobuf-decode`).*
- [ ] **A message nested a few hundred deep fails, and where depends on the JIT**
      (`m1b-protobuf.md` §Q14.2, measured 2026-09-14 on `geng-hs`). Cold,
      `decode` answers `Nothing` at 700 deep and `encode` crashes the program at
      1,000; after warm-up the same thresholds are 1,600 and 2,000, and a
      derived `==` crashes at 1,600. All three are JavaScript's stack. `decode`'s
      `Nothing` is core#47 still reachable, because a stack overflow is a
      `RangeError`. The corpus's Core nests at most 54 deep. Wants a decision
      before M4's compiler is a Core input: a runtime that does not recurse per
      message, or a fixed depth limit that Core is held to, as C++ and Go have
      (not measured here).
      *Since D187 (§Q16.4), `decode` answers `Err { offset = 0, rule =
      StackExhausted }` rather than `Nothing`, so a deep message can be told
      from a malformed one. `Bytes.Decode.decodeWithReason` tells the two
      `RangeError`s apart by V8's message. `encode` and `==` still crash.*
      *D331 (`warts.md` §7, 2026-09-17) answers the question: neither a
      runtime that does not recurse nor a fixed limit, but a corpus floor per
      shape, above which depth is the platform's. D334 set the first floor
      (`classes.md` §2.3) for a derived comparison through the type's own
      constructor; a message's optional submessage recurses through `Maybe`'s
      instance and is below no floor yet. What is left here is choosing
      `geng/protobuf`'s floor, and the corpus case that holds it.*
- [x] **A derived `==` on deeply nested data overflows the stack where stock
      Gren's does not** (`warts.md` §3, measured 2026-09-17, `--optimize`,
      devbox node). `type Chain = End | Link { rest : Chain, value : Int }` built
      n deep and compared with a copy is equal at 1,000 on both, and at 10,000
      the fork throws `RangeError` while stock 0.6.6 answers equal, as it does at
      100,000: stock's `_Utils_eq` moves pending pairs to an explicit stack past
      depth 100, and a derived instance recurses per level with the record's
      comparisons under `&&`. `Link Chain`, whose comparison is a tail call, is
      equal at 100,000 on the fork. A fork regression, the general case of the
      one D241 fixed for `Eq (Array a)` by tail position, which does not reach a
      record with a recursive field. It belongs with the depth decision in the
      item above. No corpus case holds it.
      *Done 2026-09-17 as D334 (`m1b-classes.md` §G52). The recursion was not
      mutual — a record's fields were already compared inline — but `rest`
      sorted before `value`, so it was under an `if`. A derived `eq` now
      compares the component mentioning its own type last, which the
      tail-call pass makes a loop; `compare` keeps §2.2's order.
      `accept/eq-deep-chain` and `ord-deep-chain` hold the 100,000 floor.*
- [ ] **A signalling-NaN `float` does not survive a read and a write**
      (`m1b-protobuf.md` §Q16.4, measured 2026-09-14 on `geng-hs`, node 22,
      x86-64). A `float` field holding `0x7F800001` decodes and encodes as
      `0x7FC00001`: the quiet bit is set on the way through the JavaScript
      number `Float32.fromBits` returns. `canonical` therefore refuses a valid
      message, as `ReencodingDiffers` at the float's third byte, and a
      read-modify-write changes the bits. A `double` holding `0x7FF0000000000001`
      comes back unchanged. ECMAScript leaves a NaN's bits to the
      implementation, so this is D2's `Float32` on JS, not something to report
      upstream, and no corpus row pins it. Wants a decision on whether a
      `Float32` on JS carries its bits, before a user schema's floats are
      promised to round-trip.
- [ ] **`geng/protobuf`'s speed is unmeasured** (§Q13). Nothing large enough to
      time exists before step 5 generates `v5.proto`'s codec. §Q4's walker was
      1.2× CPython; the runtime does more per field (a closure per lookup, a
      record rebuilt per field). Measure over the 132 corpus modules at step 5.
      *One number exists since D187 (`bench/protobuf-decode`): a 185 KB `Demo`
      message decodes in about 44 ms, 4.2 MB/s, and `canonical` takes about
      102 ms. It was taken to time D187's cost, not the runtime's speed.*
- [x] **`Bytes` offsets dropped outside `Bytes`** (`m1b-protobuf.md` §Q11's
      audit, 2026-09-13, not reproduced). `core`'s `Platform.js` copies a port's
      or the flags' `Bytes` with `value.buffer.slice()` in five places, and
      `node`'s `HttpClient.js` sends a body as `new Uint8Array(bytes.buffer)`.
      Both drop a slice's offset and length, which is the defect D179 fixed in
      `flatten`. Ports leave with P3. The request body does not, so it wants a
      reproduction and, if confirmed, an upstream check.
      *Both confirmed against stock 2026-09-14, and both are still in the fork.*
      **Ports:** all five copies (flags, outgoing, incoming, task-port input
      and result) hand over the whole backing buffer. A 3-byte
      `Bytes.Decode.bytes` slice leaves as its 5-byte message, and a Node
      `Buffer.from([4, 5])` sent in arrives as 8,192 bytes. Nothing on the
      tracker, so `docs/upstream/core-port-bytes-carry-the-whole-buffer.md` is
      a new report, filed 2026-09-14 as [core#153](https://github.com/gren-lang/core/issues/153), with the fix checked in a patched
      bundle.
      **Request body:** already upstream as
      [node#57](https://github.com/gren-lang/node/issues/57), filed 2026-08-16,
      so there is no new report. It also covers `sendChunk`, which calls the
      same `_HttpClient_prepBytes`. Measured here, it leaks memory: two bytes
      of `ChildProcess.run` stdout sent with `withBytesBody` put 8,192 bytes on
      the wire, including an earlier child's output (`password=hunter2`),
      because `Buffer.concat` allocates from Node's pool. The same reading cleared the other kernel `.buffer` uses in
      `core` 7.4.2 and `node` 6.1.3: `Bytes.fromString` and `Crypto`'s random
      bytes own exact buffers, `HttpClient`'s `res.arrayBuffer()` is fresh,
      and every other site passes `byteOffset` and `byteLength`.
      *__Both fixed in the fork 2026-09-14__ (`m1b-protobuf.md` §Q15).
      `Platform.js` copies the window in all five places, and `prepBytes`
      passes the offset and length. `bench/ports` now crosses a slice both ways
      and holds the port fix. Nothing holds the request body, because it has no
      bench.*
- [x] **`@extern`, and the kernel splicer's deletion** (D45, `ffi.md` F7, D60).
      **Done as far as it goes alone, 2026-09-15** — the title's second half was
      never this item's to finish, which §H6 found on the first day and §H18
      measured on the last: the splicer's deletion is close-out item 4's last
      step, and it also waits on A9 and on §H18.3's four names. All eight steps
      of §H8 are built.
      15 kernel `.js` files remain on 2026-09-13. The `@prim` groups still
      without table entries (`str_`, `bytes_`, `arr_`, `tr_`, `bt_`, `task_`,
      `source_`; registered under "Named risks") are the same work from the
      other side.
      *Surveyed 2026-09-14 (`m1b-extern.md` §H1–§H9).* `core` has 15 kernel
      files (4,174 lines) and `node` 9 (2,165), with 191 and 87 names called
      from Gren. §H2 measures that F2's identity marshalling holds only in a
      dev build: `--optimize` renames record fields and numbers constructor tags,
      on stock too. §H6 finds the splicer's deletion is the end of item 4, not of
      this item, since `Platform` and `Scheduler` go with `Cmd`/`Sub`. §H7's six
      questions were decided the same day as D192–D197, the leanings accepted
      (§H10), and `ffi.md` F2, F3 and F7 amended. Next is §H8 step 2,
      `@extern` and `@externPure` in the front half.
      *Steps 2 and 3 done 2026-09-14 (§H11, §H12): both front ends parse and
      check externs, and Core carries them at `Module` tag 15, still version 5.
      Step 4's census of `node` (§H13) found 60 of its 72 in-scope names build a
      structured value in JavaScript, which makes type variables cross; its six
      questions were decided as D198–D203 (§H14), and `ffi.md` F1 and F3
      amended. Next is step 4 itself, the JS backend.*
      *Step 4 done 2026-09-14 (§H15): a `js` extern builds and runs in dev and
      under `--optimize`, held by five `accept/ffi-*` cases and four new reject
      cases. Next is step 5, `node`'s effects as `@extern`.*
      *Step 5 done 2026-09-15 (§H16): every in-scope `node` name but
      `Sqlite`'s (D204) is an `@extern`, and `node`'s kernel is 964 lines of
      2,165, left with its 20 subscription and effect-manager names. All six
      census defects were real; five are fixed, and four upstream reports wait
      for review. Next is step 6, `core`'s effects.*
      *Step 6 done 2026-09-15 (§H17): `Time`, `Process.sleep`, `Stream` and
      `Crypto` are 50 externs, still in `core` (the move is item 4's), and
      `core`'s kernel is 12 files and 2,941 lines of 15 and 4,174. D205, a JSON
      Web Key crossing as its text, accepted the same day. Next is step 7, the
      primitive groups, `str_` first (D195).*
      *Step 7's `str_` group is surveyed, 2026-09-15 (`docs/m1b-str-prim.md`
      §Z1–§Z8): C13's codepoint-indexed `str_slice` and `str_index_of` make a
      Geng `split` quadratic on any text above U+00FF (500 KB of Greek: 63 s
      against native's 3 ms), and primitives over an opaque offset run at
      native speed. §Z6's six leanings were accepted the same day as
      D206–D211 (§Z9).*
      *`str_` built the same day (§Z10): 166 primitives, `String.gren` and
      `Bytes`'s UTF-8 on them, `String.js` deleted, `core`'s kernel 11 files
      and 2,522 lines. Two defects fixed (`split ""` cutting astral characters,
      reported for review; `toInt` past 32 bits). Next is `Json`'s group,
      starting with D209's lone surrogate in `Json.Decode.string`.*
      *`Json`'s group is surveyed, 2026-09-15 (`docs/m1b-json.md` §O1–§O9).
      `Json.js` behaves as JavaScript's `JSON` in twelve recorded ways, two of
      them stock defects reported for review (`field` finding array and
      inherited properties; `int` accepting `1e400` as `Infinity`) and one the
      fork's (`int` past 32 bits). A Geng prototype parses at 5 to 8 times
      `JSON.parse`, decodes at the kernel's speed, and agrees with it on all
      290 JSONTestSuite files a `String` holds; it crashes past about 1,350
      levels of nesting. §O7's nine leanings were accepted the same day as
      D212–D220 (§O10), §O7.4 amended in review: the Geng parser defines
      `decodeString` on every backend and is tuned in the port, and JavaScript
      gets a fast path held to it as a later step (D215). Next is §O8 step 1,
      `accept/json-kernel-edges` recorded against the kernel.*
      *§O8 step 1 is done, 2026-09-15 (§O11): 226 rows recorded against
      `Json.js`, and two more stock defects reported for review
      (`errorToString` writes every path backwards; `Encode.object` drops a
      member named `__proto__`).*
      *§O8 step 2 is done the same day (§O12): `Json` is Geng over the `str_`
      primitives and `Json.js` is deleted, leaving `core`'s kernel at 10 files
      and 2,198 lines. `Value` lives in the unexposed `Json.Value`, with the
      compiler's port checks following it (D221, accepted the same day).
      `Platform.js` walks host values by D220. 61 of the recorded rows moved,
      one fewer than §O11.2 counted. The new `accept/json-deep` holds D216 at
      100,000 levels, which needs `Core.Pass.TailCall`. Tuned, parsing is 3.8 to
      6.1 times `JSON.parse`. Next is step 3, the instances (D218).*
      *§O8 step 3 is done the same day (§O13): `Eq Value`, written because a
      record in an `Array` has no witness and keeping its own stack as the
      parser does, and `Inspect Value` as `encode 0`; `Json.Decode.Error`
      derives both. The new `accept/json-instances` has 84 rows. Next is step
      4, JSONTestSuite as a corpus case.*
      *§O8 step 4 is done the same day (§O14): `scripts/json-test-suite.py`
      writes 291 of the suite's 318 files into `accept/json-test-suite`
      (every verdict as its prefix asks; 111 of 116 accepted values parse back
      equal, the other five being overflows D214 writes as `null`) and
      `accept/json-test-suite-messages` (D217 over 175 refusals). A message
      showed a word joiner between quotes, so the parser now names every
      `Cc`, `Cf`, `Zs`, `Zl` and `Zp` character by number. Next is step 5,
      `bench/json` against the built `Json`.*
      *§O8 step 5 is done the same day (§O15): medians of five runs put parsing
      at 3.9 to 6.1 times `JSON.parse` and 1.8 to 3.8 times `JSON.parse` +
      tree, decoding past the parse below `Json.js`'s cost on the numbers and
      1.6 to 1.7 times it on the records and text, encoding at `String.fromFloat`'s cost (D219), and `==`
      at a third of a parse or less. Next is step 6, the gates, then step 7,
      JavaScript's fast path, as its own design.*
      *§O8 step 7 is designed the same day (§O16), nothing built: a prototype
      extern (`bench/json/fast`) walking `JSON.parse`'s answer into Geng
      builders agrees with the Geng parser on all 291 JSONTestSuite files and 22
      edge inputs, giving up on an index-like first key, a failure and a deep
      walk, and parses 2.1 to 2.8 times faster in the same program. `core`
      needs a new mechanism, an extern with a Geng body. Six questions wait
      for Gilbert (§O16.5).*
      *Accepted the same day as D222–D227 (§O17), and §O16.6 step 1 is built
      (§O18): an extern may have a Geng body, compiled wherever the backend has
      no row in its language and everywhere under `GENG_EXTERN_BODIES=1`.
      Next is step 2, the `geng-hs-bodies` target.*
      *Step 2 is done the same day (§O19): `geng-hs-bodies` runs the whole
      corpus with `GENG_EXTERN_BODIES=1`, clean but for `ffi-extern-body`'s
      recorded `path` row, and adds 67 s to the `run` gate. Next is step 3,
      `core`'s `Ext/Json.js`.*
      *Step 3 is done the same day (§O20): `decodeString` on JavaScript asks
      `Json.Value.parseWith`, an extern with a Geng body, and every `json-*`
      case is `expected.txt` with the fast path taken and not. Next is step 4,
      `bench/json/built` against it.*
      *Step 4 is done the same day (§O21): parsing is 1.9 to 2.7 times
      `Json.js` where it was 3.9 to 6.1, within 7% of `JSON.parse` + tree on the
      records and numbers, and 1.7 to 2.9 times the Geng parser, which a
      `GENG_EXTERN_BODIES=1` build of the same source times where §O15 left it.
      `==` on a tree the fast path built is twice as fast on the records, not
      explained. Next is step 5, the generated-documents differential (D226).*
      *Step 5 is done the same day (§O22), and with it §O8:
      `bench/json/fast/differential.js` runs generated documents through both
      builds. Its first run found the fast path keeping two keys that are one
      once made well formed (`{"\ud800":1,"\udc00":2}`), which it now gives up
      on (D228, amending D224), with four rows in `json-kernel-edges`; after
      the fix 200,000 documents over ten seeds agree, and four of five
      deliberate mistakes in `Ext/Json.js` are caught, the fifth changing no
      answer. D228 was accepted by Gilbert the same day.*
      *`bytes_` and `bt_` are surveyed, 2026-09-15 (`docs/m1b-bytes-prim.md`
      §BY1–§BY8), over a prototype of `Bytes`, `Bytes.Decode` and
      `Bytes.Encode` in Geng that gives the kernel's output on all 6,729
      `wire-codec` checks and passes the corpus. A decode cannot throw, so it
      answers failure as a value: +8% on a Core decode, and a failing decode 65
      times faster. The float bits primitives allocate three objects per call on
      JavaScript, which made float reads 5.7 to 6.9 times the kernel's; a shared
      buffer takes that to 1.3 to 2.4. A decode too deep for the stack crashes
      where the kernel answered `Err`. The table needs `bt_set_bytes` and not
      four of C13's. §BY6's seven leanings were accepted the same day as
      D229–D235 (§BY9).*
      *Step 1 is done the same day (§BY10, D235): the float bits primitives
      share one buffer on JavaScript. `String.fromFloat` is 8% faster and the
      prototype's float reads and writes 68 to 79%. Next is step 2,
      `accept/bytes-widths` recorded against the kernel.*
      *Step 2 is done the same day (§BY11): `accept/bytes-widths`, 147 lines
      computed by Python's `struct` over every width in both byte orders, the
      float classes, out-of-range writes, reads one byte short and the host's
      byte order; the kernel and the prototype both match it. Next is step 3,
      the table and the types.*
      *Step 3 is done the same day (§BY12): D233's eight primitives have types
      and JavaScript, `bt_set_bytes` is appended at code 166 and the retired
      four keep theirs. The prototype, pointed at the table, passes all 133
      corpus case-runs. It found the helpers colliding with the kernel's
      `_Bytes_slice`, now `_BytesPrim_*`, and that `Bytes.Transient` can hold
      only the type, `bt_new` and `bt_set_u8` without an import cycle. Next is
      step 4, the three modules in Geng and `Bytes.js` deleted.*
      *Step 4 is done the same day (§BY13): `Bytes.js` is deleted and `Bytes`,
      `Bytes.Decode` and `Bytes.Encode` are Geng over the primitives, with
      `Ext/Bytes.js` holding `getHostEndianness` and the stack guard, which
      answers `"the stack was exhausted"` past 2,000 levels as the kernel did.
      `core`'s kernel is 9 files. Every case gives what it gave; 18 link
      goldens moved. The kernel's `getHostEndianness` answered `LE` on every
      host, a stock defect written up for review. Next is step 5, the codec
      check and `bench/bytes` against the kernel at `73cb621`.*
      *Step 5 is done the same day (§BY14), and with it §BY7: `bench/bytes/run.sh`
      builds `Bench` and `harness/wire-codec` against `core` and against a
      worktree at `73cb621`, and compares the codec's `check` itself. The two
      builds print the same 6,895 lines over every corpus `.corepb` and every
      malformed one, a Core `decode` costs 6% and a `read` 3%, and every
      micro-row lands where the prototype's did or better, the failing decode 56
      times faster. The group is finished; the next groups are `arr_` and `tr_`
      (D195).*
      *`arr_` and `tr_` are surveyed, 2026-09-15 (`docs/m1b-arr-prim.md`
      §AR1–§AR10), over a prototype of `Array`, `Array.Builder` and an internal
      `Array.Transient` in Geng that passes all 133 corpus case-runs, agrees
      with the kernel on 321 index-rule lines, and makes `geng fmt` — 937
      `Array` call sites, the array-heaviest program in the tree — print the
      same 43 lines 3% slower. The table is C13's fourteen with nothing added
      or retired, the first group of which that is true. A reading loop in Geng
      is at or below the kernel's time and a building one is 1.1 to 2.4×;
      sorting is 1.7 to 1.8× unsorted and 7.8× on an already-sorted array,
      because V8's TimSort finds runs and a plain merge sort does not. Two
      defects turned up on the way: `==` on an array of 9,000 elements is a
      stack overflow, since `eqFrom`'s recursion sits under `&&` and so is not
      a tail call (a fork regression against stock's kernel loop, fixed by
      writing it as an `if`), and `Array.repeat -1` crashes on `new Array(-1)`,
      which is upstream's and is written up for review.*
      *§AR8 was accepted as written the same day, as D236–D243 (§AR11), and
      steps 1 and 2 are done. Step 1 (§AR12, core 0dc32f7): the three fixes
      that need no table — `Eq (Array a)` recursing in tail position,
      `initialize` answering `[]` below one, and `Ext/Stream.js`'s rejection
      handlers no longer covering `succeed` — with `accept/array-eq-large` and
      `accept/array-empty-build`. Step 2 (§AR13): `accept/array-edges`, 320
      rows generated by `scripts/array-edges.py` with its expectations computed
      from the rules rather than captured, which every target passes including
      `stock-gren`. Step 3 (§AR14, compiler 8dffda41): `Canonicalize.Prim` has
      D236's fourteen types, all polymorphic in the element, with the transient
      as the parameterized `Array.Transient.Transient`, and
      `Generate.CoreJS.Prim` writes the seven `arr_` ones as the JS method of
      the same shape and the seven `tr_` ones as `_ArrayPrim_` helpers. The
      group is fourteen, not the thirteen §AR8.1 said as written — the list was
      right and the numeral was wrong. Nothing in `core` declares them yet, so
      no golden moved.*
      *Step 4 is done, 2026-09-15 (§AR15, core b874bd4): `Array`,
      `Array.Builder` and `Array.Transient` are Geng over the fourteen, and
      `src/Gren/Kernel/Array.js` is deleted — `core`'s kernel is 8 files and
      1,710 lines, from 9 and 1,964 — with `Debug.js`'s `_Array_Builder` branch
      deleted beside it, since `Debug.log` carries `Inspect a =>` and a builder
      has no instance. The corpus is unchanged to the number: 816 case-runs,
      709 pass, 33 diverge, 74 skip, the same three §AR13 printed with the
      kernel in place, and `accept/array-edges` passes on every target. 99 of
      102 golden items moved, all the same way — the `Array` kernel leaves the
      link and its 13 `missing` entries with it.*
      *Step 5 is done and **the group is complete**, 2026-09-15 (§AR16):
      `bench/arrays/run.sh` now builds against `core` and against a worktree at
      `0dc32f7`, the last commit with `Array.js` and one that already carries
      §AR12's fixes, so the columns differ by the port alone. Both differentials
      are identical — the formatter's whole output over `core`'s 44 modules,
      34,781 lines of printed Gren rather than `--check`'s verdict, and the
      codec's 7,209 `check` lines over every corpus and malformed `.corepb`.
      The formatter costs **1.6%**, where the survey's prototype cost 3%, and
      seventeen of the thirty-one micro rows are at or below the kernel's time,
      because the prototype reached kernel bindings as functions and the built
      group reaches primitives that inline (`foldr` 1.85 → 1.00, `map`
      1.61 → 1.16, `reverse` 2.39 → 1.45). Sorting is still 1.4× unsorted and
      5.9× on an already-sorted array, which is what D238 took deliberately.
      With this, §H8 step 7's four primitive groups are all built and `core`'s
      kernel is eight files; what is left belongs to step 8 and close-out
      item 4.*
      *__Step 8 is done and with it close-out item 3__, 2026-09-15 (§H18). It is
      a hand-over, not code: a census of every kernel name still standing,
      taken against the tree, which corrects §H6 and §H8 in two places. `Process`
      is already gone, and **five files remain that no step of item 3 or item 4
      owns** — `Debug.js`, `Utils.js`, `Math.js`, `Basics.js` and `Bitwise.js`
      — so the splicer waits on three things rather than one: item 4 (which
      takes `Platform.js`, `Scheduler.js`, `Time.js` and all eleven effect
      managers), **A9** (`Math.js` and `pow`, registered above), and the four
      questions in §H18.3 (also registered above). The census found `Debug.todo`
      silently broken, registered above, and 131 lines of dead kernel — 12 and 7 in
      `Utils.js`, 4 in `Math.js`, 108 in `Debug.js` — plus a stale compiler
      table, all listed in §H18.4 for whoever removes them — left in place
      here, because removing them moves goldens and this step is a hand-over.*
- [x] **`==` on two arrays of 9,000 elements was a stack overflow.** *Fixed
      2026-09-15 as D241 (core 0dc32f7, `m1b-arr-prim.md` §AR12), with
      `accept/array-eq-large` comparing two 100,000-element arrays; the two
      targets without `Core.Pass.TailCall` still run out of stack there and say
      so in `divergence.txt`.*
      `Eq (Array a)`'s `eqFrom` recurses under `&&` — `eq x y && eqFrom (index
      + 1) a b` — and `&&` is an expression, so the call is not in tail
      position and the backend's tail-call pass does not see it. The emitted
      JavaScript is one frame per element, and two equal 9,000-element arrays
      raise `RangeError: Maximum call stack size exceeded` under `--optimize`
      on node 22. `Ord (Array a)`'s `compareFrom` is fine to a million, because
      its recursive calls sit in `when` branches. Found 2026-09-15 by the
      `arr_` survey (`m1b-arr-prim.md` §AR5.2), which carries the fix in its
      prototype: writing the body as `if eq x y then eqFrom … else False`
      makes `==` work on a million elements, and nothing else changes. **It is
      a fork regression** — stock compares arrays with `_Utils_cmp`, a loop in
      `Utils.js`, and D2's instances replaced it. No corpus case compares two
      arrays that long, which is why no gate caught it. §AR9's step 1 fixes it
      with the case.
- [x] **`Ext/Stream.js` reported an exception raised after a write as
      "the implementation completed more than once".** `write`'s promise chain
      is `.then(… succeed(stream) …).catch(err => fail(…))`, so anything the
      program throws after `succeed` — which is where the rest of the program
      runs — is caught by that `.catch` and turned into a second completion.
      D193's guard then reports the second completion and the original error is
      gone; `closeWritable` has the same shape. Found 2026-09-15 by the `arr_`
      survey (§AR5.3), where it hid a `RangeError` for an hour. Upstream's
      version of the same defect is filed as `core#142`
      (`core-stream-write-swallows-exceptions.md`), but this file is the fork's
      own, ported in §H17, so the fix is ours to make: let `succeed` run
      outside what the `.catch` covers. *Fixed 2026-09-15 as D243 (core
      0dc32f7, §AR12): `read`, `write`, `closeWritable` and `pipeTo` are
      two-argument `.then`s and the file has no `.catch` left. It has no corpus
      case — node prints an absolute source path as the first line of stderr
      for either throw, so the harness cannot tell them apart — and what the
      corpus does hold is `accept/core-stream`'s cancelled write, read and
      transformation, the rejection paths the fix had to keep.*
- [x] **`geng fmt` does not reproduce four of the formatter's fixtures**
      (`m1b-manifest.md` §MF10.6, measured 2026-09-17). Each `.dirty.geng`
      formats, stably, to something other than its `.formatted.geng`, and each
      is a comment inside a declaration's keywords or an import:
      `Declarations/AliasKeywordComment` and three `ImportStatements/ImportInner*`.
      The other 367 pairs reproduce, and `NegativeHexLiteral` is refused by the
      fork's parser on purpose. Whether the library's own runner, which stock
      builds, passes them was not measured. *__Done__ (§MF10.7, D326): the
      four were compiler-common#25's fix changing where a declaration starts.
      The three imports keep the comment after `import` and their expectations
      changed. `type alias` leads the declaration across rows as on one, a
      formatter change. `NegativeHexLiteral` is deleted, and `harness/fmt.py`
      checks all 371 pairs.*
- [x] **`geng fmt` refuses a `when` whose later branches sit at the `when`'s
      column**, which `geng` and stock 0.6.6 both compile: `when … is` with the
      patterns at the column of `when`, and the second pattern `_ ->` is
      "Invalid character in variable name". Found 2026-09-15 formatting
      `compiler-common`'s `src/SemanticVersionRange.gren` (line 189), and
      reproduced in a twelve-line module. The formatter's parser disagrees with
      the compiler's, which D86 says it may not; `harness/fmt.py` did not catch
      it because no corpus source is laid out that way. **It is
      `gren-lang/compiler-common#11`** ("Gren parser is more strict with
      indentation in when..is expressions", open, no example), so no new
      report: `whenParser` scopes the whole `when` to its line's start with
      `Space.scopeIndentToLineStart`, and every branch after the first must pass
      `checkIndent`'s `col > indent`, so a branch at the `when`'s own column
      fails. #14 is the same strictness at a function call's arguments, and its
      proposed fix (`gilramir/gren-compiler-common` d72f04f, not on `geng`)
      changes only that call site, so it would not fix this one. #11 would
      benefit from this twelve-line example, which is for Gilbert to post.
      *Fixed 2026-09-18 as D352 (`m1a-fmt.md` §F13), with #14 beside it: the
      second parser takes a `when`'s indentation from its first branch and
      holds an argument to the enclosing indentation, as the Haskell parser
      does. `compiler-common/tests`' `Test.Compiler.Parse.Indentation` holds
      it, and `fmt.py` now parses every package the fork builds. Upstream's
      #11 and #14 are still open; #11's examples were added to #14, which
      Gilbert filed.*
- [ ] **Run detection in `Array`'s sort, and a random input to weigh it on**
      (`m1b-arr-prim.md` §AR17, D330, 2026-09-17). D330 hands an already
      ordered array back after one scan and keys `sortBy` once — 5.85× the
      kernel became 0.54× and 6.48× became 4.55× — but it is not run
      detection, and D238's condition for that, a profile that asks, still
      stands. What it is worth is measured: a natural merge that rescans for
      runs each pass is 1.1–1.4× on partly ordered input and **1.4× slower**
      on a closure comparator, so done properly it is TimSort's run stack,
      minimum run length and galloping. **First, the benchmark:** `pseudo`
      is an arithmetic progression modulo a prime, so every "unsorted" row in
      `bench/arrays` is 792 non-descending runs of about 126 — TimSort's good
      case, and the whole of `sortBy`'s remaining 4.55× — and no sort in the
      tree has been timed on a truly random input. Add that row before run
      detection is weighed. `bench/arrays/sorts` is the differential any new
      sort must reproduce.
- [ ] **`Int64` as a lo/hi pair on JavaScript wants a program that notices**
      (`representation.md` R2.1, D329, 2026-09-17). D74 keeps `BigInt`, and
      D329 amended *why*: the ground it was rejected on — that it is "an object
      every FFI call has to marshal" — was measured and does not hold, and
      neither does the unexamined assumption under `js_int64.js`, whose loops
      never let the value escape. Made to
      escape, the pair is 3.5× on an `Array` of a million, 1.4× in a record
      field and 2.8× on equality; the shipped libraries declare twelve 64-bit
      FFI crossings and every one is a syscall or a timer; and on F3's common
      inbound path, a host `number`, the pair is *cheaper* than `BigInt`
      (9.7 ns against 17.2). What holds the decision now is that **nothing measured
      notices**: protobuf varints showed no difference at all (§Q4), `Time` is
      cold, and the workloads where the pair wins 3–6× are the LCGs and hashing
      D2 gave `Int` and `UInt32` for. **What would move it is a profile of a
      real Geng program with `Int64` arithmetic at the top**, and that program
      does not exist here. Taking it would amend F2's "marshalling is the
      identity" and F3's inbound table, rewrite `Prim.hs`'s twenty-five 64-bit
      cases into emitted helpers, and move the recordings of the four
      `accept/ffi-*` cases that pin the boundary. It is not the answer to float
      printing: the same pair is 18.0 ns against `BigInt`'s 78.4 on Ryu's
      `umul128`, perhaps 3–4× on `String.fromFloat`, where D328 is 7×.
      `bench/int64-escape.js` is the measurement.
- [ ] **Eight live primitives that no program outside `core` can reach**
      (`m1b-int.md` §I21.2, D337, 2026-09-17). `f64_abs`, `f64_sqrt`,
      `f32_abs`, `f32_ceil`, `f32_floor`, `f32_sqrt` and `f32_trunc` are typed
      in the table and declared nowhere in `core`; `tr_length` is declared in
      the unexposed `Array.Transient` and called by nothing. Every backend owes
      all eight (X2) and `accept/prim-coverage` lists them as
      `prims-unreachable`. Either `core` declares them where it would use them
      — `Math.sqrt` over `f64_sqrt` would take a name off `Math.js` without
      waiting on A9 — or they are retired, keeping their codes. Taking one off
      the list is a change to the case's `case.json`, which the check asks for.
      *`f64_sqrt` left it with D344 (`m1b-extern.md` §H18.6): seven now.*
- [x] **The pre-M2 list: seven items, in order** (`warts.md` §7, D332,
      2026-09-17). Decided over the whole of `warts.md` after rows 1–3 were
      taken one at a time: (1) `Ord` and `Eq` at `Int`, `Float`, `Bool` and
      `Char` over `i32_lt`/`f64_lt`/`i32_eq`/`f64_eq`, which closes "Every
      `Int` comparison is a kernel call" and retires two of X3's names;
      (2) a derived `==` through a constructor's record in constant stack,
      which closes "A derived `==` on deeply nested data overflows the stack"
      and sets the first depth floor under D331; (3) `Debug.todo` as `ECrash
      Todo`; (4) wire schema version 6; (5) `accept/prim-coverage` and
      `reject/row-polymorphic-recursion`; (6) D73 and P1/C13 amended to what
      `core` does, and §6's stale rows; (7) D328 built. Each item in §7 says
      what to change, how to measure and when it is done. **D331**, decided
      with it, is the rule the harness rests on: values are the same on every
      platform and are not reopened for floats; resource limits (depth,
      memory, time, `concurrent`'s order) are the platform's above a corpus
      floor, which answers X8. Everything else in `warts.md` waits, and its
      "Left alone" table says why.
      *All seven built 2026-09-17/18: D333 (1), D334 (2), D335 (3), D336
      (4), D337 (5), D338 and D339 (6), D340 (7); `warts.md` §7 has each.*
- [x] **`String.fromFloat` is about 40 times slower than `Number::toString`
      on JavaScript** (`m1b-json.md` §O4, 2026-09-15). 3.2 µs a float against
      75 ns, measured over 4 million floats in `bench/json`. The time is in
      `String.Ryu`'s `UInt64` arithmetic, which is `BigInt` on JavaScript
      (`representation.md` R2): shifts, `and`, `umul128` and
      `String.fromUInt64`. Every `inspect` of a float and every
      `Json.Encode.float` pays it. `Number.prototype.toExponential()` with no
      argument gives the same shortest digits (1,999,031 random doubles, no
      disagreement) at 85 ns, so a primitive for the shortest digits and
      exponent, with the Ryu port as the portable implementation, is what U5
      and R5 already allow. Cheaper `UInt64` on JavaScript is the other road,
      and would help `Int64` too. Wants its own short measurement and decision
      (D219 keeps it out of `Json`'s group).
      *__And it is most of what `Json`'s port added to every bundle__
      (`m1b-json.md` §O12.7, 2026-09-15). `Platform.js` imports
      `errorToString` for its development-build flags crash, which reaches the
      encoder and Ryu, so a program that writes `hello` went from 106 KB to
      176 KB under `--optimize` (25 KB to 46 KB gzipped). `String.Ryu` and its
      tables are 42.7 KB of that. A shortest-digits primitive would take them
      out of every JavaScript bundle.*
      *__Measured and decided 2026-09-17: D328__ (`m1b-ryu.md` §Y16). The
      digits come from a primitive and the Ryu port stays as its portable
      implementation, measured at 7.0× on the compiled `core` — 2,713 ns a
      float to 385, with R5's layout still in Geng. Three quarters of the cost
      is not the multiply but the `BigInt` traffic around it, and the ratio is
      engine-dependent: 86× on node 18, about 35× on node 22. §Y5's 24-bit limbs are
      ten times the multiply and still lose to the primitive, so they stay
      rejected; the lo/hi `UInt64` belongs to R2.1 and not here. Two paragraphs
      above are now wrong: `Platform.js` is deleted, `hello` is 48,632 bytes
      and links no Ryu at all, and what printing a `Float` costs is 65,959
      bytes of which 26,965 are tables (§Y16.5). `Float32` keeps Ryu — the host
      search disagrees on 0.196% of singles, every one a tie (§Y16.4). The
      implementation is §Y16.7's five steps, and every number is in the tree
      as `bench/ryu`.*
      *__Built 2026-09-18__ (`m1b-ryu.md` §Y16.8, D340): the "primitive" is
      `String.shortestDigits`, an `@externPure` whose JavaScript row is
      `toExponential()` and whose Geng body is Ryu, answering `15e-7` for Geng
      to split. `String.fromFloat` is 319 ns, 7.2× the Ryu path and 4.5× the
      host, a program printing a `Float` links no Ryu table (114,591 bytes to
      67,374), and `accept/float-shortest-digits` holds the host to Ryu over
      2,955 values, the 2,000 ties among them.*
- [x] **`Json.Encode.float` still prints with Ryu** (`warts.md` §7, "After
      the seven, measured", 2026-09-18). D340 routed `String.fromFloat` through
      `String.shortestDigits` and nothing else. `Json.Value.number`, which
      `Json.Encode.float` writes through, calls `String.Ryu.decimal` itself and
      lays out `JSON.stringify`'s form from its mantissa and exponent, so
      encoding 200,000 floats is 9,034 ms against `Json.js`'s 290, where
      `String.fromFloat` of the same floats is 1,899, and a program that
      encodes a float links the Ryu tables. The likely change is
      `Json.Value.number` over `shortestDigits`' `15e-7` form with its own
      layout kept, which `String` would have to expose to `Json.Value`; it
      wants a decision, because it is the one place D340's shape did not reach
      and the layout differs from `fromFloat`'s (zero is `0` and not `0.0`,
      `NaN` and the infinities are `null`).
      *__Done 2026-09-18 as D341__ (`m1b-ryu.md` §Y16.9): not by exposing it,
      which would have made `15e-7` public API, but by `Json.Value` declaring
      `@externPure(js, "String", "shortestDigits")` again, privately, with the
      same Ryu body — one JavaScript function, two wrappers. Encode numbers
      9,031 ms to 2,092, records 2,203 to 1,143, and a program encoding a
      float links no Ryu table; `accept/json-encode-floats` holds 2,967 values
      to `JSON.stringify` on all five fork targets.*
- [ ] **The JSON encoder answers a rope** (`warts.md` §7, "After the seven,
      measured", 2026-09-18). The float-free text input encodes at 3.1×
      `Json.js`; about half of that is V8 flattening the cons string
      `encodeLoop` builds a piece at a time, paid by whatever reads the text
      first, and the encoder alone is 1.8×, most of it `escapeRun`'s
      codepoint-at-a-time scan. Collecting the pieces and joining once, and
      scanning a clean run with a primitive, are the two directions; neither is
      taken until a program is seen to pay.
- [x] **Every `Int` comparison is a kernel call** (`m1b-json.md` §O12.6,
      2026-09-15). With the default passes, `a >= b` at `Int` compiles to
      `Basics.ge`'s specialization, which calls `Ord Int`'s `compare`, which is
      `A2(_Utils_compare, a, b)`: a curried kernel call that answers an `Order`,
      which is then tested. D169's specializer removes the dictionary and leaves
      the call. Writing `Json.Value`'s comparisons over `i32_lt` instead took
      parsing from 1,058 to 700 ms on 3.3 MB of numbers, and a scanning loop's
      share of the profile from 19% to 3%. `String`'s loops, `Dict` and every
      program's own `Int` code pay the same. `Core.Prim` has `i32_lt` and
      `i32_eq`, and `Ord Int64` and `Ord UInt32` already compare over their `lt`
      primitives with `compareOver`, so the likely fixes are `Ord Int` over
      `i32_lt` plus a way for `<` and its three siblings to reach the primitive
      without building an `Order`: comparison methods in the class, or a pass
      rewriting a specialized `lt` at `Int`. Wants its own measurement and
      decision. `Json.Value`'s four helpers go when it is fixed.
      *Done 2026-09-17 as D333 (`m1b-classes.md` §G51): `Ord` and `Eq` at
      `Int`, `Float`, `Bool` and `Char` are written over the primitives as
      an `if`, not `compareOver`, which measured slower than the kernel call;
      a `<` loop is 0.55× what it was and below stock, no `Ord` method was
      needed, `Utils.js` is deleted and so are `Json.Value`'s helpers.*
- [x] **An extern's `String` check needs node 20**: `_Extern_String` calls
      `String.prototype.isWellFormed`, which node 18 does not have, so a
      program whose extern answers a `String` crashes on node 18 with
      `v.isWellFormed is not a function` (seen 2026-09-15 running the front end
      with the system node, 18.19.1). Every program reaches one, since
      `FileSystem.Path` is an extern. Either state node 20 as the floor in
      packaging, or check well-formedness without it.
      *Done 2026-12-11 as Dgmk69 (`m1a-js-on-core.md` §J19): node 20 is the
      floor, and every program checks for `isWellFormed` before it runs,
      stopping with an error that names Node.js 20, Chrome 111, Firefox 119
      and Safari 16.4.* Since Dgmk137 (`m4-test-gaps.md` §TG6.9) the error
      names Node.js 20.12, where `deflate-raw` came to `CompressionStream`.
- [x] **`Debug.todo` does not crash — it answers a closure, at any type**
      (`m1b-extern.md` §H18.4, found 2026-09-15 by step 8's census). `v : String
      ; v = Debug.todo "boom"` compiles, runs, and prints the *source of a
      JavaScript function*. The kernel binding is
      `function _Debug_todo(moduleName, region)` returning a function, and
      stock's code generator fills those two arguments in; the fork's does not,
      because `Debug.gren`'s `todo` is a point-free alias of the kernel value,
      so the call passes the message as `moduleName` and evaluates to the inner
      closure. **Stock 0.6.6 is correct** — it prints ``Error: TODO in module
      `Main` on line 19`` — so this is the fork's own regression and there is no
      upstream report to write. `m1a-lowering.md` §L4 predicted the shape and
      did not notice it was wrong: it says `Debug.todo` "lowers as the ordinary
      `Debug` function it still is", and the ordinary function has the wrong
      arity for an ordinary call. The fix is `ECrash Todo`, which C5 and §L4
      already name and which §L4 lists as its one remaining open case, so this
      is lowering work rather than a kernel patch — and until it is done,
      `_Debug_crash`, `_Debug_todoCase`, `_Debug_toString` and
      `_Debug_regionToString`, 108 of `Debug.js`'s 342 lines, are unreachable
      behind it. No corpus case covers `Debug.todo` at all, which is why no gate caught
      it.
      *Done 2026-09-17 as D335 (`m1a-lowering.md` §L4): `ECrash (Todo place
      message)`, the message an expression (C5 amended), thrown by an emitted
      `_Crash_todo` in stock's words; `accept/debug-todo` holds it.*
- [x] **The kernel splicer waits on A9, and nothing had said so**
      (`m1b-extern.md` §H18.2). `Math.js` and `Basics.js`'s `pow` are the
      transcendentals, and `Core.Prim` has no primitive for any of them on
      purpose: A9 makes every one a Geng port of fdlibm, because V8, glibc, musl
      and Erlang disagree in the last bits. A9 is listed as allowed to run
      beside M2 rather than before it, so as written the splicer cannot be
      deleted until A9 lands. Either A9 comes forward, or `Math.js` outlives the
      splicer and the splicer's deletion is not what closes `Gren/Kernel.hs`.
      *Measured 2026-09-20 (`m2-beam.md` §BM19.10): the second backend exists
      and this is the whole of what it costs. `accept/float-transcendentals`
      and `accept/float32-single-precision` are the only two accept cases the
      BEAM backend refuses — `Basics.pow` and `Math`'s nine — and they are the
      same two `harness/beam.py`'s link half skips. Every other case in the
      corpus runs there. So A9 is no longer "a hole the moment a second backend
      exists"; it is two named cases and nothing else.*
      *Surveyed 2026-09-20 (`m2-fdlibm.md`). A Geng `e_log.c` is bit-identical
      to `StrictMath` on 20,027 inputs on both backends, and costs 12.7× the
      host on JavaScript and 40.4× on the BEAM, where A9 estimated 2–5×
      (§FD3). `pow` has to be written inside `Basics`, which imports nothing
      (§FD4). §FD7 has five questions with leanings, word primitives first,
      and §FD8 the order.*
      *Decided 2026-09-20 as leaned (D391–D395, §FD9), and the first two
      steps are built (§FD10): the three word primitives, and `log` and
      `log10` in `Math.Fdlibm`, bit-identical to `StrictMath` on both
      backends at 5.3× the host on JavaScript. `Math.js` has seven names
      left, and `Basics.js` has `pow`.*
      *`atan`, `atan2`, `asin` and `acos` followed on 2026-09-21 (§FD11), and
      `sin`, `cos` and `tan` the same day (§FD12): **`Math.js` is deleted**.
      `Basics.js`'s `pow` is what is left of A9, and after it `Debug.js` is
      the splicer's only file.*
      *Done 2026-09-21 (§FD13): `pow` is `e_pow.c` inside `Basics`, and
      `Basics.js` is deleted. No corpus program links a kernel module. The
      splicer still serves `Debug.js`, which is `warts.md` X21's, so whether
      it outlives M2 is that item's question now, not A9's.*
- [x] **Four kernel names that no step of item 3 or item 4 owns**
      (`m1b-extern.md` §H18.3). `Utils.js` needs an `Ord` primitive at `Int`,
      `Float`, `Bool` and `Char` — its `_Utils_compare` is the one genuine
      curried kernel call left in `core` — and a home for `_Utils_update`, which
      the backend emits for record update and which no Geng source names.
      *Record update has one since `m1b-source.md` §SO24 (D288): it is
      `_Record_update`, a helper the backend emits, because deleting
      `Scheduler.js` showed that nothing had linked `Utils.js` on its account.*
      `Bitwise.js` needs an `i32_clz`, its `countLeadingZeros` being the only
      name D145 left behind. `Basics.js`'s `not`, `and`, `or`, `xor` and
      `toFloat` (*Geng since D344, `m1b-extern.md` §H18.6*) are reached only as *unsaturated values*, every saturated call
      being rewritten to a JavaScript operator, so they are a fallback nothing
      in the tree takes. `Debug.js`'s walker is the REPL's printer and nothing
      else — `_Debug_toAnsiString` is emitted in exactly one place,
      `Generate.CoreJS.printForRepl` — so whether `geng repl` should print
      through a value walker at all, now that D158 made `inspect` the way values
      become text, is a question nobody has asked.
      *Closed 2026-09-22 (`warts.md` X3, X21): every name here is gone.
      `Utils.js` went at D333, `Bitwise.js` at D345, `Basics.js` at D344 and
      A9's port, and `Math.js` with the rest of A9. The walker question was
      answered by deleting its only caller: D410 deleted `geng repl`
      (`m2-interop.md` §EI19), and `Debug.js` is 37 lines holding `log` alone,
      which `core.md` C13's `debug_log` primitive covers. One kernel name is
      what a new backend inherits.*
- [x] ~~**`Sqlite` still needs the kernel splicer**~~ (D204, `m1b-extern.md`
      §H16.3). *Removed from the fork's `node` by D284 (`m1b-source.md`
      §SO24), with its kernel file, `FilePath.js`, which only it used, and its
      integration test.*
- [ ] **Port `Sqlite` when upstream releases it** (D284). The fork's `node`
      has no `Sqlite` since `m1b-source.md` §SO24. Upstream's module was
      unreleased and still changing when D204 checked (2026-09-14). A port
      against a released API decides then how a JSON value crosses an extern,
      which `Crypto`'s JWK answered for small values (D205) and nothing has
      answered for a large one.
- [x] **The backend still emits two kernel names, and one is undefined**
      (`m1b-source.md` §SO24.3). `Generate.CoreJS.Expression` writes
      `_Utils_cmp` for its `lt`/`gt`/`le`/`ge` rows and `_Utils_ap` for a run of
      `++` with no literal in it. §H18.4 found the comparison rows unreachable,
      since a class-constrained `lt` is an `EWitApp`, and the `append` row
      fires on `EGlobal Basics.append`, which is the same shape. `Utils.js` no
      longer defines `_Utils_ap`, and neither name has a link edge, which is
      how D288's `_Utils_update` failed once its accidental import chain went.
      Delete the rows, or make them helpers.
      *Deleted, with `Utils.js` itself, by D333 (`m1b-classes.md` §G51):
      `Generate/CoreJS/Expression.hs` carries a comment where the rows were,
      saying nothing reached them. Found closed 2026-09-22.*
- [x] **`Json.Value.Value` has a derived `Ord` nobody decided on**
      (`m1b-test.md` §TS6.5, D293). D218 and `m1b-json.md` §O13 gave `Value` a
      written `Eq` and `Inspect`, and no `Ord`. §O13.2 writes the `Eq` for two
      reasons: implicit derivation refused `Obj`'s `Array` of records, and a
      written instance keeps its own stack, so a value 100,000 levels deep
      compares without overflowing. D293 removed the first reason, and the
      implicit rule now derives `Ord Value`, which recurses on JavaScript's
      stack. `Json.Decode.Error`, which holds a `Value`, derives `Ord` as a result. Either `Value` is
      meant to be ordered, and `compare` gets a stack of its own like `==`, or
      it is not, and nothing can currently say so, since derivation stops only
      where an instance is written.
      *Decided and built (`releasing.md` Dnene115, §RL18.5): `Value` is
      ordered, by a written `compare` over `==`'s stack that answers what the
      derived one did. `accept/json-deep-order` compares at 100,000 levels;
      under the derived instance it ran out of stack on node.*
- [ ] **The fork reports some dependency failures with no reason**
      (`m1b-test.md` §TS1.6). A dependency that imports a module it does not
      depend on (`gren-argparse` importing `Stream.Log` and the deleted `Init`)
      fails as `PROBLEM BUILDING DEPENDENCIES` with an empty information block,
      even with `GENG_DEP_ERRORS=1`.
- [ ] **A dependency's errors from several modules interleave character by
      character** (`m1b-test.md` §TS1.6). `gren-lang/test`'s reports for three
      modules came out mixed into one unreadable block. The same sources as an
      application's `src/` report cleanly.
- [ ] **A fold of 300,000 `Task.map2`s is a fifth slower since the scheduler
      moved into the backend** (`m1b-source.md` §SO24.5, `bench/tasks`). The
      call site and the helper's body match the kernel's, property names are
      not the cause, and with a 64 MB young generation the two builds take the
      same time, so it is how this shape's allocation meets V8's collector.
      No program in the tree nests scopes like this. Worth another look if a
      real program does.
- [x] **The `Ext` and `Gren.Kernel` module prefixes are reserved in fact and
      not in any rule** (`m1b-extern.md` §H15). A package with `src/Ext/Time.gren`
      and `src/Ext/Time.js` hands the backend two sources named `Ext.Time`, and
      one replaces the other without a word. Refuse a Gren module under either
      prefix, or key an implementation file by its path.
      *Refused since `releasing.md` §RL18.5: a module named under either
      prefix is a "RESERVED MODULE NAME", held by
      `corpus/reject/module-under-ext`.*
- [ ] **`Source`, `main : Task Never {}`, and `core`'s shrink** (D71, D72,
      D35, D34). `Cmd`, `Sub`, `Platform.worker` and the three `effect module`s
      leave; `Console` arrives; `Crypto`, `Stream` and `Process` leave `core`.
      `Source` is registered under "Named risks". `@extern` comes first, because
      a subscription is an extern emitting into a `Source`.
      *Surveyed as four changes, D244–D253 (`m1b-source.md`). Built so far:
      `Source` (§SO11), `main : Task Never {}` beside the older mains
      (§SO12, D255–D257), `Console` (§SO13, D259), and application-only
      capabilities with `Init`'s removal (§SO14, D258), which P8's premise had
      hidden, and the six subscription managers as listeners over a `Source`
      (§SO15, D260–D263). That step took `HttpServer.Response` from step 5,
      and found that a task `main` nothing could wake ended with status 0.
      Step 5 made `Random`, `ChildProcess` and `HttpClient` tasks (§SO16,
      D264–D267) and left `Task`'s manager for step 6, since the CLI and 28
      other source files are still `Program`s. Step 6 is surveyed (§SO17) as
      three checkpoints: 6a, every program a task `main` while `Platform`
      exists, which the self-building front end forces; 6b, the mechanism;
      6c, the syntax. Seven questions, one of which reopens P8's
      `defineProgram` line. 6a is built (§SO18, D268–D270): the CLI, the
      harness's codec and 32 benchmark programs are task mains, `Node.exit`
      is a task, and `FileSystem.Lock` is `withLock`, which found a stock
      defect in the old `Lock`. §SO17.4 was answered as its leanings (D271–D277),
      and 6b is built (§SO19): `Platform`, `Cmd` and `Sub` are gone, and with
      them `Task`'s manager, `Node`'s program API, managers, ports and every
      `main` but a task, through the compiler, the schema and both readers.
      6c is built (§SO20, D279–D280): `port module` and `effect module` are
      refused by both parsers, the formatter and its fixtures lose them, and
      `port` is an ordinary name. Step 7 is built (§SO21, D281): `Stream`,
      `Stream.Log` and `Crypto` are `geng/stream` and `geng/crypto` in
      `packages/`, and `node` depends on the first. Step 8, the `task_`
      group, is surveyed (§SO22) as two checkpoints: 8a fixes the behaviour
      in the kernel, and 8b moves the scheduler into the backend with nothing
      observable changing. C13's row has no primitive for `map2`, `spawn` or
      `kill`, and `Sqlite.js` and `_Platform_export` keep the kernel files
      alive. The survey found that a cancelled task runs on once an operation
      with no cancel function finishes, which is stock's and written up, that a
      zero-argument task extern breaks D252's rule, and that `Task.sequence`
      is quadratic, which is stock's and written up. Six questions, two of them
      choices, taken as their leanings (D282–D287). 8a is built (§SO23): a
      wait is the process's (D286), `sequence` splits in halves (D287), and
      `accept/task-combinators`, `accept/task-cancel-stops` and `bench/tasks`
      hold them. 8b is built (§SO24, D288): `Task` and `Process` are Geng over
      the `task_` primitives, the scheduler, `runMain`, the export and record
      update are helpers the backend emits, and `Scheduler.js`, `Platform.js`,
      `Sqlite` and `node`'s last kernel files are gone. **Item 4 is built.**
      Over the link goldens, bindings fall from 15,593 to 13,620.*
- [x] **`node`'s `port_` fields can be `port`** (D279, `m1b-source.md` §SO20).
      `HttpServer.createServer` and `WebSocketServer.createServer` take
      `{ host, port_ }` because `port` was reserved, and it is not any more.
      Renaming them is an API change in six places and one corpus case
      (`accept/node-http-server`), so it is registered here rather than made in
      passing.
      *Renamed in `releasing.md` §RL18.5, with `url`'s `Url.port_` and
      `toml`'s use of it.*
- [x] **Upstream's own test runners are `Program`s on published packages**
      (D276, `m1b-source.md` §SO19). `core/integration_tests`,
      `node/integration-tests/*`, `compiler-common/tests`, `compiler-node/tests`,
      `gilramir/gren-format`'s tests and `gren-format-lib/tests` are built by
      stock against published `core` 7.4.x and `test-runner-node`, and none of
      them could have been built by the fork since D131; after §SO19 they also
      name `Platform`, which the fork has no more. No gate runs any of them.
      Answered when the packages are extracted (D174 step 2), together with the
      two suite items above and the port of `gren-lang/test`. *Those are done
      (`m1b-test.md` §TS7), so nothing blocks these any more. Each is a port on
      `core/tests`' pattern, a `geng.toml` with `[sources]` paths and a task
      main, joining `harness/suites.py` with its count. None is started.*
      *2026-09-18: `compiler-common/tests` (403), `compiler-node/tests` (75)
      and `compiler-node/integration-tests` (10) are ported and in
      `suites.py` (`m1b-test.md` §TS8). The first found D351.*
      *2026-09-18: `node`'s unit suite and six integration suites,
      `core/integration_tests` and `gren-argparse`'s suite are ported too, on
      `blaix/gren-effectful-tests` ported into `packages/` (§TS10). What stays
      stock is `gren-format` and `gren-format-lib`'s runner, by D323.*
      *2026-09-18: the effectful port moved to a `vendor/` fork,
      `vendor/blaix/gren-effectful-tests`, whose example is a suite (D354,
      `m1b-test.md` §TS10.7).*
- [ ] **`blaix/gren-effectful-tests` 7.0.** The fork is on 6.0.0, which
      `core/integration_tests` and `gren-argparse/tests` name. Upstream's 7.0.0
      (2026-07-17) makes `run` take a `Config` from an `Init`-based
      `initialize`, which D271 removed, adds `Test.Runner.Browser` over a
      WebDriver with a new dependency (`blaix/gren-base64`), drops `fuzz2` and
      `fuzz3`, and has a `tests/` suite against a local server. Taking it means
      porting `initialize` to a task, deciding whether the browser runner is
      in scope, and moving both consumers (`m1b-test.md` §TS10.7).
- [x] **The manifest and package identity** (D174 step 2, with step 3's
      file-extension decision). After `@extern`, because D50 derives `target`
      from it; before the package ports, so they are not ported twice. Two
      outline readers need TOML: `builder/src/Gren/Outline.hs` and
      `compiler-node`'s `Compiler/Outline.gren`. `packages/protobuf` is the
      first package this repository publishes, named `geng/protobuf` in a
      `gren.json` for now (D183). It takes a K7 identifier at this step.
      *Surveyed 2026-09-16 (`m1b-manifest.md`) as five checkpoints, 5a to 5e:
      the TOML ports, identity with toolchain `core`, `geng.toml` with
      `geng.lock` and K9's resolver, the two axes, and the extension. There is
      one manifest reader, not two, since the backend never reads `gren.json`,
      but the name's two parts reach the schema, JavaScript names, the cache
      and 1,051 golden lines. `gren-toml`'s two dependencies do not build on
      the fork. The `github.com/geng-lang` prefix the documents assume is a
      GitHub user account nothing here records the owner of. Ten questions,
      two of them Gilbert's alone.* *Both are answered: D289 and D290.
      Starting 5a found that checking the ports needs `gren-lang/test` on the
      fork, whose fuzzer keeps unsigned 32-bit values in `Int`; D291 ports it
      first (`m1b-test.md`). The first is answered as D289
      (§MF6): first-party packages are `github.com/geng-language/`, an
      organization Gilbert created on 2026-09-17. The second, where the
      ported TOML packages live (§MF4.2), is answered as D290.* *The
      other eight leanings were taken as D295–D302 (§MF6, 2026-09-17), so 5b
      starts with no open question.* *__5a is built__ (`m1b-test.md`
      §TS6, 2026-09-17): `gren-bignum` 208, `gren-civil-time` 101 and
      `gren-toml` 266 pass on the fork as on stock, and the official TOML
      runner 214, 214 and 467. Their `geng` branches are in Gilbert's own
      repositories (D290). Building them found two gaps in the fork, closed as
      D293 (implicit derivation refused a record inside a `Maybe`) and D294
      (`Time.Posix` had no `Eq`).* *__5b is built__ (`m1b-manifest.md` §MF7,
      2026-09-17): identifiers everywhere a name reaches and toolchain `core`,
      in `gren.json`, with `url` moved into `packages/`. D296's escape was not
      injective as written and ends its package with `$$` (D303).* *__5c is
      built__ (§MF8, 2026-09-17, D308–D317): every manifest the fork builds is
      a `geng.toml` read by `gren-toml`, with `geng.lock` and all of K9's
      resolution by minimal version selection, and `harness/resolve.py` is a
      ninth gate over `corpus/resolve/` against a local `git daemon`. The
      backend still receives the outline as JSON.* *__5d is built__ (§MF9,
      2026-09-17, D318–D322): a package's `target` is `"any"` or the array of
      targets its externs serve, checked wherever its Core is in hand (Gilbert,
      D318); an application's is checked against every module the build is
      made of before any backend runs; and a package may declare any of D24's
      runtimes, checked on the hierarchy.* *__5e is built__ (§MF10,
      2026-09-17, D323–D324): Geng source is `.geng`, 542 files renamed, and a
      `gren.json` project, which only stock builds, keeps `.gren`, which
      narrows D301 for the formatter's fixtures. Item 5 is done.* *The
      fixtures are `.geng` too (D325, §MF10.6).*
- [x] **Port `gren-lang/test` and `test-runner-node`**, so `core`'s own suite
      builds again — registered above as the item "`core`'s own test suite
      cannot build in this checkout either". *The ports are __done__
      (`m1b-test.md` §TS6, 2026-09-17, D291): `gren-lang/test`'s own suite
      passes 382 and 1 on the fork, as it does on stock once brought to 0.6.6,
      with choices as `UInt32` and failures shown through `inspect`, and
      `test-runner-node` runs it as a task main (D292). `core`'s suite against
      them is not tried yet, which is what keeps this open. Gilbert created
      the two backup repositories, `gilramir/gren-lang-test` and
      `gilramir/gren-lang-test-runner-node`, on 2026-09-17 (§TS4.4).*
      *__Item 6 is done__ (§TS7, 2026-09-17): `core`'s suite passes 731 on the
      ports. Every suite `m1b-test.md` names is the tenth gate,
      `harness/suites.py`, held to its exact count (D327).
      `gren-argparse`'s examples and suite stay unported (§TS6.3).*
- [x] **A long summary in `geng.toml` crashes the backend** (found by
      puritty, `renderer.md` §R9, 2026-11-02). The backend's outline
      decoder (`builder/src/Gren/Outline.hs`, `summaryDecoder`) refuses a
      summary of 80 characters or more; the front end reads `geng.toml`
      without that check and hands it on, so a dependency whose summary is
      too long stops `geng make` with `DecodeProblem` and the whole outline
      as JSON, a stack trace and `Field "summary" ... InvalidInput`, naming
      the package but not saying what is wrong. The front end should refuse
      it with the manifest's own error, as it does for a bad name or
      version. *Fixed 2026-11-02: `Compiler.Outline.summaryDecoder` holds
      the summary to the backend's bound, fewer than 80 bytes as JSON
      writes it, and refuses it as an invalid `geng.toml` naming the
      package, `package.summary` and the length;
      `corpus/resolve/summary-too-long` holds the report. No summary in
      either repository is that long.*
- [ ] **`core` in an install** (D307, `m1b-manifest.md` §MF7). The front end
      looks for `core` beside the directory it runs from, which is right for a
      checkout and for an npm install's `bin/`, but `package.json`'s `files`
      does not ship a `core` and the checkout's `core` is a sibling repository.
      Settled when the toolchain is packaged.
- [ ] **The first-party repositories' layout** (D304). The tree's first-party
      packages are named flat, `github.com/geng-language/node`, where K8's
      example writes `platforms/node`. 5c's check of a name against its
      directory in its repository decides which, and renaming then moves the
      goldens again. *5c built the check (§MF8, `PACKAGE NAME MISMATCH`): a
      manifest's name must be the identifier it was found under. Which layout
      the organization's repositories take is decided when the first one is
      published, which is also what `geng init` waits for (next item).*
- [ ] **Releasing the toolchain and the standard library** (`releasing.md`,
      2026-11-06). A plan, with §RL9's questions for Gilbert: the standard
      library shipped in the toolchain as Go's is, a tarball per platform
      from 0.7.0, and CI. It settles the next two items and "`core` in an
      install".
- [ ] **The compiler's memory on a large program** (Gilbert, 2026-11-20,
      from puritty's work on nene): `geng` alone peaks at 10.3 GB when any
      module of puritty's app changes and at 16.6 GB when its 8,400-line
      `Main` does, against 1.7 GB with every module cached, measured by
      sampling every process of the build. Most of it is a pass over the
      whole program, so splitting `Main` cannot lower it. Next after the
      §WR leftovers: find the pass by measurement before choosing a fix;
      dropping the Haskell front end is one possible answer, not yet a
      decision. It bears on releasing: a first release may ship the
      Haskell front end so it builds from source, and a second the Geng
      one, built by the first (Gilbert, undecided). The two would be close
      together, so a first release whose Haskell front end still has the
      problem, fixed in the second, is probably acceptable; decided after
      measuring.
      *Surveyed 2026-11-20 (`m4-compiler-ram.md`): it is not a
      whole-program pass but the type checker on `Main`, 3.45 GB live
      and 7 GB in use, 93% of it an annotation's closed alias (`Model`)
      built anew at each of its mentions. Sharing one variable per closed
      alias (a prototype) takes it to 1.32 GB live and 2.8 GB RSS, the
      corpus unchanged; §CR6 has the questions.* *Built (Dgmk41, §CR7):
      a closed alias is one variable for the module and a mismatch leaves
      it as it is; `geng` peaks at 2.0–2.8 GB on `Main` where it peaked at
      5.3–9.3 GB. The upstream report is filed as compiler#397. Compaction,
      measured again (§CR8), saves 0.3–0.9 GB for a fifth more time
      and is left off.*
- [ ] **Nothing first-party is published** (§MF8.5). `geng init` and `geng
      package install` of a `github.com/geng-language/` package resolve against
      an organization with no repositories, so `init` cannot finish. The tree
      builds only from `[sources]` paths and never fetches.
- [ ] **The resolver's network paths beyond `git://`** (§MF8.5).
      `harness/resolve.py` serves `git://` from a local daemon, so `https://`,
      the `ssh://` fallback and the well-known-host table are not exercised by
      any gate, and nor are `geng package validate`, `bump` and `diff`, which
      stay GitHub-only (D300). `bump`'s write is a line edit of `version =` in
      `[package]` (D314).
- [x] **A final pre-M2 review session with Gilbert**, after every item above is
      done and before the BEAM survey starts. It is the same kind of session as
      the 2026-09-13 review (`state-of-geng.md` §6): a whole-picture status,
      checked against the tree, and read before M2 opens. Gilbert asked for it on
      2026-09-14. M2 does not start without it.
      *Held 2026-09-19. M2 is open; its first code is X20's driver seam.*

Allowed to run beside M2 rather than before it: what is left of the three
package ports (D23) — they are ported, except `gren-argparse`'s examples and its
suite — fdlibm (A9), and `geng/regex`'s survey.

Registered and not scheduled: **TEA as a library, with the browser package**
(D271, `m1b-source.md` §SO19). `Node.defineProgram` was deleted rather than
rebuilt on tasks, since nothing on node used the architecture; `Browser.sandbox`
and its siblings are where it is the point, and `state-of-geng.md` §5.3
sketches it over `Source`. It needs a command type of its own, which is a design
to check against a browser program, not a node one.

### Pre-M2 gap review — 2026-09-18

Gilbert asked, after the warts pass, whether M1 had left anything M2 would meet
by surprise. `warts.md` §8 has the findings (X19–X24) with their evidence; this
is the work, in the order to do it. The pipeline's shape is not among it: D1
has the BEAM backend in Geng reading serialized Core, and C11 the passes as a
Geng program between the wire and both backends (X20, corrected).
Each item is small, and lands as one checkpoint with its documents.
The next session starts here.

- [x] **Post-pass Core through the wire, and a post-pass golden** (X19). A
      switch that round-trips after `Pass.run`, so `geng-hs-wire` covers the
      Core a backend actually reads; a golden of post-pass Core beside
      `core-golden`'s pre-pass one, so a Geng port of the passes is held byte
      for byte, which is what C11 claims and does not have. `wire.py`'s
      `NOT_IN_A_PRE_PASS_DUMP` census then empties.
      *Built as D343 (`m1a-wire.md` §B25), 2026-09-18. `join` 1,918 and `jump`
      5,166 in the census's post-pass column; `harness/core-golden/passed/`.*
- [x] **The driver's backend seam** (X20). Under D1 and C11 every stage after
      the frontend reads the wire, so the driver dispatches on the target
      rather than validating it: `Generate.dev` and `prod` stop returning
      `CoreJS.GeneratedResult`, the extern language stops being the literal
      `Core.ExternJs` at three call sites, and the harness gains a two-stage
      build. The first M2 commits are this refactor; the BEAM survey says
      what the second backend needs from it.
      *Surveyed and built 2026-09-19 to 2026-09-20 (`m2-seam.md`, D378–D382):
      a build stops at a stage and writes Core under `GENG_STAGE_WRITE`, a
      backend is a program that reads it, and `Geng.Beam` is the first one.
      The harness runs it as the `geng-hs-staged` and `geng-beam` targets.*
- [x] **Retire the kernel names that are already primitives or literals**
      (X21): `Math.js`'s five constants as Geng literals, `sqrt` over
      `f64_sqrt`, `toFloat` over `i32_to_f64`, `not`/`and`/`or`/`xor` as Geng
      over `when`, and `i32_clz` for `countLeadingZeros`; delete `Math.js`'s
      four dead names. What remains, A9's set with `pow`, `log`, `log10` and
      `Debug.log`, is then the whole kernel a backend owes. `m1b-extern.md`
      §H18.3's question is answered by this.
      *D344 (`m1b-extern.md` §H18.6), 2026-09-18: all of it but `i32_clz`,
      and `&&`/`||` now short-circuit in Core rather than in the JavaScript
      backend alone, which the review had not seen. `i32_clz` is D345
      (§H18.7), and `Bitwise.js` is deleted. Ticked 2026-09-18.*
- [x] **Take JavaScript out of the corpus's pins** (X22): the kernel rows out
      of `prim-coverage` into a case of their own; `main-crash-exit-status`
      rebased on `Debug.todo`; a per-target `stderr-first-line`, as `exit` has;
      a platform entry in the `requires` vocabulary for the seven cases that
      import `node`, `crypto` or `stream`.
      *D347 (`warts.md` X22), 2026-09-18: the transcendentals are their own
      case; `main-crash-exit-status` requires `node` rather than being rebased,
      since rebased it would be `debug-todo`; `extern-js`, `node`, `stream` and
      `crypto` join the vocabulary, required by 30 cases.*
- [x] **D342, narrow integer types** (`arithmetic.md` A12): the brief
      `docs/m1b-narrow-int.md` first, then the build, before the BEAM backend
      writes its primitive table.
      *The brief is written, 2026-09-18: eight primitives rather than four,
      `Bytes`' cascade a dozen lines, F3's mask rather than a range check, and
      a second-parser defect (`42i640` formats to `42i64 0`) fixed with the
      suffixes. §NI6 has five questions with leanings and §NI7 the three
      steps.*
      *Built 2026-09-18: D348 is the types, the eight primitives and both
      parsers (§NI8); D349 is `Bytes` at its own widths (§NI9). Gilbert took
      §NI6's five leanings as written. Ticked 2026-09-18.*
- [x] **Two questions added to the BEAM survey** (below): D263 on the BEAM
      (X23), and which sections of `gren-beam/prototype.md` are struck before
      it is read (X24).
      *Both were already in the survey's list, written by the review.
      Checking X24's premise before ticking it found that it struck too
      little. The prototype's §0 chose the Haskell backend and `AST.Optimized`,
      so every section read off `Opt.*` falls with it. It also struck one
      section too many: §3.3's tuples are C7. `warts.md` X24 now has a
      verdict per section. Ticked 2026-09-18.*
- [x] **`m1b-bracket.md` §E6 rewritten against the emitted scheduler's names**,
      or replaced by the mechanism specification X5 asks for; and
      `Core.Extern.arity`'s JavaScript convention noted where `ffi.md` F3
      states the per-language rule.
      *Replaced, 2026-09-18: §E18 (D350) is the mechanism specification, and
      §E6 is marked superseded. The per-language arity rule is in F1's "How
      arity and types are checked", which is where the table is, not F3. The
      function moved as well as being noted: it had one caller, the JavaScript
      wrapper, so it is `Generate.CoreJS.Extern.implementationArity` now.
      Ticked 2026-09-18.*
- [x] **Housekeeping**: rows in `scripts/upstream-seen.tsv` for the seven
      `node` commits of 2026-09-18 (all `Sqlite`, removed under D284, and a
      `gren.json` bump); `vendor/gren-lang/test`'s untracked
      `tests/gren_packages/` ignored or deleted; the dead `_Utils_ap` and
      `_Utils_cmp` rows in `Generate/CoreJS/Expression.hs` (X6).
      *Done 2026-09-18. Seven rows, and the `gren.json` one is a re-indent with
      no change under `-w`, so the drift script lists nothing for `node`. The
      directory held one stale stock cache, `gren_lang_url__6_0_0.pkg.gz`,
      from before the suite took `url` as a path, and it is deleted. The
      dead rows went with the `lt`, `gt`, `le`, `ge` and `append` rows that
      wrote them (X6). With this the pre-M2 gap review's checklist is done
      but for X20's driver seam, which is M2's first commits. Ticked
      2026-09-18.*

### What the coverage survey left — 2026-09-18

`m1b-test.md` §TS9.5. `harness/coverage.py` is rerun before M2's backend is held
to the corpus, and these are what it found that a test does not answer.

- [ ] **Delete `core`'s dead code.** `Json.Value.foldHost` is exposed, with
      `foldLoop`, `take`, `toArray` and the `Visit` and `Built` types behind it,
      and its only callers, `Platform.js` and `Sqlite.js`, are gone (§SO19,
      §SO24). `Maybe.isJust` is private and nothing calls it. The deletion moves
      `core-golden`'s dependency Core, so it is a checkpoint of its own.
      *`foldHost` and what stood behind it are gone (`releasing.md` §RL18.5);
      `Maybe.isJust` is left.*
- [x] **`url.percentEncode` has no Geng body.** It is `@externPure(js, …)` and
      nothing else, so the BEAM backend owes it an implementation, or `url`
      owes it a body that `geng-hs-bodies` would then hold to the host's.
      *Done 2026-10-17 (`m3-closeout.md` §CL10): it and `percentDecodeWith`
      have Geng bodies, which native runs, and `accept/url-percent` holds
      every target to them.*
- [ ] **`core-wire`'s refusals no malformed file reaches.** Five in
      `Geng.Core.Wire` (`each`, `ascending`, `compareArrays`, `qualKey`,
      `content`) and an unrecognized `MainKind` and `ExternLanguage` are never
      taken; `wire.py`'s malformed table could gain a file for each.

### `(e : T)` and the literal suffix — 2026-09-19

`expr-annotation.md` is the survey and §EA8 the decisions. The work is §EA8's
four steps, each a checkpoint.

- [x] **Decide Q1–Q7** (`expr-annotation.md` §EA6). *§EA8, 2026-09-19: D358,
      D359, D360.*
- [x] **Build `(e : T)`** (D358) in both parsers, the formatter, coverage and
      `Can`, with the hints. *§EA9, 2026-09-19.*
- [x] **Rewrite the 215 suffixed literals** by script, never by hand, since 67
      of them compile to a different program with the suffix deleted (§EA1.3).
      *§EA10, 2026-09-19: no Core moved.*
- [x] **`inspect` as D360**, with `Inspect`'s two new methods.
      *§EA11, 2026-09-19: one new method, `inspectAnnotation`; a second one
      doubled a record's witness at every level of nesting.*
- [x] **Delete the suffix** (D359).
      *§EA12, 2026-09-19: refused by both parsers with an error naming the
      annotation; no Core moved but for renamed row labels.*
- [ ] **Delete the `NUMBER SUFFIX` error**, later. It is a development aid
      for catching our own leftover suffixes, not a migration path: Geng has no
      users but Gilbert, so there is no history to be kind to (2026-09-19).
      Deleting it means the eight suffix spellings in `Parse.Number` and
      `compiler-common`'s `retiredSuffix`, `E.NumberSuffix`, `Number.RetiredSuffix`,
      `Gren.Number` itself, their tests, and `reject/number-suffix-retired`,
      after which `42i64` is the ordinary `WEIRD NUMBER`.

### The formatter and Geng's syntax — 2026-09-19

`m1a-fmt.md` §F14. Every Geng construct has fixture pairs now, and the probes
and the comment sweep behind them are clean. Three layouts are stable and
pinned, but they are choices for the author of the rules, not bugs, and the
sweep itself is not a gate.

- [x] **A constraint list written across rows where the annotation cannot
      expand.** *D363, `m1a-fmt.md` §F15: it drops below the name at +4 and
      the rest of the annotation stays on its `)` row, as a record type does in
      a `let` annotation. The parenthesized type below is still open.* An instance head, a class method and a `let` annotation hang
      it from where it starts, `instance ( Eq k` ⏎ `, Eq v` ⏎ `) => Eq (Pair
      k v) where`. `m1b-classes.md` §G17.1 says a flat annotation cannot
      carry a vertical list. So either the list flattens there (the formatter
      deciding a break, which D62 says it does not do), or the head expands as
      a top-level annotation does, or §G17.1 is amended to say this shape.
      Pinned by `Classes/ContextAcrossRows`.
- [x] **A parenthesized type the author broke inside an instance head** hangs
      from where it starts, `instance Show (Pair` ⏎ `a` ⏎ `b` ⏎ `) where`.
      *Left as it is, 2026-09-19: it is stock's rule for a parenthesized type
      in an annotation that cannot expand, which a `let` annotation follows in
      stock `gren-format` and a class method follows too, so it is not a shape
      only instance heads produce. Pinned by `Classes/InstanceAuthorBreaks`.*
- [x] **A dropped `(e : T)` whose type is written across rows** puts the colon
      on a row of its own, `:` ⏎ `{ x : Int` …, the way `name :` sits above a
      broken signature's type. *D364, `m1a-fmt.md` §F16: a type that starts
      with a record is glued to the colon, `: { x : Int`, with its rows under
      the `{`.*
- [x] **A dropped annotation after an `if` or `let`** puts `: Int` at `(`+4,
      the same column as the last branch's body. *D365, `m1a-fmt.md` §F17:
      after an `if`, `when` or `let` it goes in the keyword's column.*
- [x] **The comment sweep is not a gate.** `fuzz-idempotency.py` and the other
      python gates drive the stock-built CLI, which reads none of Geng's
      syntax, so nothing re-runs §F14's sweep. *§F18: the CLI is built by the
      fork, the fuzzers generate Geng, and `harness/fmt-fuzz.py` is the
      eleventh gate.*
- [x] **The second parser applies a block term to an argument the first
      refuses.** A token pushed left of a `when` branch (a multi-line comment
      does it) becomes an argument of the whole `when` in `compiler-common`,
      where the Haskell grammar cannot apply a bare block. It is the half of
      upstream's `compiler-common#14` that D352 did not reach, and
      `idempotency-known-baseline.json` registers the findings it causes
      (§F18). The permissive direction, so `geng make` compiles no program
      the formatter changes. *D366, `m1a-fmt.md` §F19: an `if`, `when`, `let`
      or lambda is a whole expression or an operator's last operand, never a
      term, as in the Haskell grammar. The six baseline entries are gone, and
      a lambda accepted as an argument, the same rule, is reported upstream
      (`docs/upstream/compiler-common-lambda-as-argument.md`, filed 2026-09-24 as
      `compiler-common#39`).*
- [ ] **D366 may be the wrong direction for the lambda.** Gilbert suspects
      `compiler-common` took `f a \b -> b` on purpose, and that the
      relaxation will become Gren's grammar, with the Haskell parser the one
      left behind. D366 holds the second parser to today's `geng make` for
      now; revisit it when upstream says which it meant, and relax both
      parsers together (D86) if it is the relaxation. The applied block
      (`(when …) 2` from a token left of the branches) is a different matter
      and stays refused either way. Registered 2026-09-19. Filed as
      `compiler-common#39` on 2026-09-24, which is where upstream will say.
      *Upstream answered 2026-10-05: intended, and the next `gren make`
      parses with `compiler-common`. Decided 2026-10-10 as D657
      (`m3-sweep.md` §SW32.2): both parsers accept it. Not built.*
- [ ] **D362 is the wrong direction for a declaration's head.** Reviewed
      2026-09-24: `compiler-common` accepting a type or alias variable, `=`,
      class variable or `where` in column 1 is an intended improvement over
      the Haskell-based compiler, so
      `docs/upstream/compiler-common-type-head-column-one.md` is not being
      filed. D362 refuses those heads in the fork's second parser to match
      the first; the decision to make is relaxing both parsers together (D86),
      with the formatter's column-1 head then a layout choice rather than a
      reparse that only passed by the bug. Not built. Registered 2026-09-24.
      *Decided 2026-10-10 as D658 (`m3-sweep.md` §SW32.2): both parsers
      accept those heads. Not built.*

### The formatter's literals — 2026-10-06

`m1a-fmt.md` §F22. Decided and built on 2026-10-06, but for one message.

- [x] **`geng fmt` changes what a program computes.** A multi-line string that
      ends in spaces, a blank line or `\u{0020}` loses them, and one whose
      first content line is blank changes value when it is moved. The two
      parsers read the string by different rules, and the formatter's check
      reads both sides with `compiler-common`, so nothing caught it. D602 and
      D603 together fix it. *Since D603 the two parsers agree and formatting
      keeps every value measured, and since D602 it respells nothing either.* The `compiler-common` half is written up as
      `docs/upstream/compiler-common-multiline-string-ending.md`, not filed.
- [x] **D603: one multi-line rule in both parsers.** The indentation is the
      opening `"""`'s column, measured on the raw source, and only the closing
      line is removed. No program in the repository changes value, and four
      formatter fixtures do. *Built 2026-10-06 (§F22): every shape measured has
      one value under both parsers and keeps it through `geng fmt`;
      `accept/multiline-string-indentation` and
      `reject/multiline-string-misaligned` hold it. Of 592 published files, 4
      are refused for it, as `geng fmt` already refused them. gren-format-lib's
      suite runs again, as a Geng application, and passes 399.*
- [x] **D602: every literal is written as its source text,** strings,
      characters, multi-line strings and hex integers, in expressions and
      patterns. D601's `Context.escapes` and `Formatter.Logical.Escapes` are
      taken out, seven fixtures change, and divergences #35 and #36 are
      retired. *Built 2026-10-06 (§F22): the parser keeps each literal's
      text beside its value, and eight fixtures had pinned a rewrite, the two
      hex ones included; `compiler-common` also refuses a raw line break in a
      single-line string or a character now, as `geng make` does.*
- [x] **D604: direction controls are refused written raw** in literals and
      comments in both parsers, U+202A–U+202E and U+2066–U+2069, with the
      escape accepted in a literal. *Built 2026-10-06 (§F22): two reject cases
      and an accept case; no source in the repository or the published
      packages held one.*
- [ ] **D604's error shows the line it refuses as written,** so a terminal
      reorders the snippet as the controls direct. The caret is right; the
      line is not what the compiler read. Showing the line with the control
      escaped would say it plainly. Registered 2026-10-06 (§F22).

### M2 — the BEAM survey

M2 opens only after the final pre-M2 review session above. It starts the way M1b's pieces did: a survey document that measures before the
backend is designed. `gren-beam/prototype.md` survives for codegen (`DESIGN
§4.2`); what it could not answer is how Geng code meets Erlang *processes*,
because it predates D55, D71 and P3. `docs/state-of-geng.md` §5.6 has the shape
and the examples. Added 2026-09-13.

- [x] **The BEAM survey is written** before any backend code, answering:
      - **Exit signals.** What a Geng fiber sees when a linked foreign Erlang
        process exits abnormally: a failed `Task`, a cancellation, or its own
        process dying. §N9.6 maps scopes onto links and says nothing about a
        process started by an extern inside a scope.
      - **Raw `spawn` in a `beam` package.** D55 is about the portable API.
        Whether a `runtime = "beam"` package may expose an unstructured
        `spawn : … -> Task x Pid`, or only supervised starts, is undecided.
      - **Erlang calling back into Geng.** A closure crosses as a `fun/N`
        (F2). How Erlang runs a Geng function that returns a `Task` — which a
        `gen_server` with Geng callbacks needs — is not designed.
      - **Sending to a pid.** `Source` (D71) covers receiving; there is no typed
        `send`. Whether the BEAM's `Process` API and native's are one API is
        §N8's question, and this is where it gets answered for the BEAM.
      - **Message cost.** O(n) sends between BEAM processes against O(1) on
        native (§N2) is a per-runtime complexity divergence that has to be
        published, as C7's transient table is.
      - **Distribution and hot code loading.** Distribution is "OTP's, through
        the FFI" (§N8) with nothing behind it. Hot code loading is unmentioned,
        and R1's whole-program specialization compiles a module's copies into
        its callers, so what reloading a module means has to be stated — even
        if the answer is "not supported".
      - **A stalled `main` on the BEAM** (X23). D263 exits 1 when node's event
        loop empties with `main` still parked, and
        `accept/main-stalled-exit-status` pins it. A BEAM process in a
        `receive` with nothing left to send is a hang, so the runtime has to
        know what can still emit — timers, externs holding a cancel, foreign
        processes — or the case goes to a divergence record with a reason.
      - **What survives of `gren-beam/prototype.md`** (X24). Measured
        section by section in `warts.md` X24's table: its §0 and §4 chose the
        Haskell backend over `AST.Optimized`, which D1 and C11 did not, so
        they are struck with §3.2, §3.4, §3.5, §5.1 and §6.2–§6.5; §3.3's
        tuples stand, as C7 says; naming, the calling convention, `-spec`
        emission, §5.2–§5.4, §5.6–§5.8, the escript and the verification plan
        stand. The survey reads the prototype with that table beside it.
      The first, third and fourth decide whether a Geng `gen_server` is
      pleasant to write, and are the ones to answer first. Each answer that is
      backend-shaped is held to `jvm.md` §V5 as well (D173).
      *Written 2026-09-19 as `docs/m2-beam.md`, measured on OTP 27 with the
      programs in `bench/beam-survey/`, among them a prototype of §E18 with
      one Erlang process per Geng process that meets the corpus's scheduler
      rules. Every question has an answer and a leaning. The decisions are
      §BM12's eight, below.*
- [x] **Gilbert decides the survey's eight** (`m2-beam.md` §BM12): the
      process mapping, the exit-signal rule, a read with a deadline that cannot
      lose an event, Geng-to-Geng send, a stable term shape for `beam`
      packages, supervised tasks as `Task Never {}`, what is written down as
      not supported, and `main-stalled-exit-status` as a BEAM divergence.
      *Decided 2026-09-19: items 3–8 are D367–D372 (§BM14). Items 1 and 2
      were accepted, then reopened when Gilbert asked whether Q5's cost could
      be cut; that discussion also gave D373 (`Task.parallel`) and D374 (no
      per-platform files).*
- [x] **Gilbert confirms the BEAM's process mapping** (`m2-beam.md` §BM13).
      The second prototype runs a tree's fibers as green threads in one
      Erlang process, with `Task.parallel` the only fibers that are
      processes. `map2` over a captured 100,000-entry `Dict` goes from 5.6 ms
      to 4.5 µs, and `map2` of two `succeed`s from 4.7–5.3 µs to 1.8–2.0 µs,
      JavaScript's figure. §BM12 items 1 and 2 are numbered once he chooses.
      *Confirmed 2026-09-19: D375 (the mapping) and D376 (the exit rule per
      hosting process) replace §BM12 items 1 and 2.*
- [x] **`Task.parallel` in `core`** (D373): `concurrent` on JavaScript, a
      primitive the BEAM backend can tell apart, and a corpus case holding it
      to `concurrent`'s contract on every target. *Done 2026-09-21
      (`m2-beam.md` §BM29, D398): the primitive `task_parallel`, code 182,
      emitted as `concurrent` on JavaScript and as `geng_rt:parallel` on the
      BEAM, rather than a pure extern whose row would have had to name the
      runtime; `accept/task-parallel` passes on all seven Geng targets, and a
      `parallel` that does not wait for its children's releases fails it.*
- [x] **Gilbert decides `m2-interop.md`'s eight** (§EI9), M2's second half:
      what Erlang may call (a library build rooted at exposed values), under
      what name (a constrained root refused), F3's normalizer on the BEAM for
      roots and extern results (two bad terms are answered silently wrongly
      today), D367's spelling kept, a nested `run` refused by name, a
      supervised tree exiting with its parent's reason and answering system
      messages, `runtime = "beam"` built, and the `geng/beam` package. The
      steps are in §EI9's order, the runtime axis first. *Surveyed 2026-09-21
      with the probes in `bench/beam-interop/`. Decided 2026-09-21: all eight
      as leaned, D399–D406 (§EI10), built in §EI9's order.* *Steps 1–3 built
      2026-09-21: D405 (§EI11), D403 and D404 (§EI12), D399 and D400, the
      library build (§EI13), which also begins step 6's `corpus/interop/`.*
      *Step 4 built 2026-09-21: D401, F3's normalizer on the BEAM for roots and
      `erlang` externs (§EI14), with its cost measured.* *Step 5's first part
      built 2026-09-21: the `beam` package's platform (§EI15), with the backend
      renamed `beam-backend` so the platform could have the name.* *Its
      second part built 2026-09-21: the OTP wrappers, `Beam.Server` over
      `geng_server` and `Beam.Worker` over `geng_worker` (§EI16, D408).* *Its
      third part built 2026-09-21: `Beam.Process`, with `Pid`, `send`, `self`
      and a monitor into a `Source` (§EI17), and D409, `main`'s process and a
      `Task.parallel` child's dropping foreign messages as `spawn_tree`'s do.
      D406 is built.* *§EI9's sixth step, the `corpus/interop/` gate,
      declared done 2026-09-21 (§EI18.1): every finding of the survey is held
      by a rule. §EI9 is finished.*
- [x] **Delete `geng repl`** (D410, `m2-interop.md` §EI18.5; D69, `warts.md`
      X13). The command in the fork, `harness/repl.py` and its gate, and the
      part of `Debug.js`'s walker that only the REPL needs, measured first.
      Decided 2026-09-21; the next step. *Done 2026-09-21 (§EI19): all of the
      walker went, since the REPL's printer was its last caller, so Geng has
      one printer, `inspect`; the gates are ten.*
- [x] **Gilbert: is any of D401's checks turned off?** (`m2-interop.md`
      §EI14.4). Measured 2026-09-21: a scalar argument, a small custom type,
      an extern's scalar result or a function's wrapping costs under 40 ns a
      call, and a structure costs its size, about 25 ns per string of an
      `Array String` and 13 ns per `Int`. A `gen_server` that hands its whole
      Geng state back through a root on every call pays 3.1 times the call at a
      1,000-string state. *Leaning: keep every check, and have D406's
      `gen_server` wrapper hold the state on the Geng side and call the root's
      unchecked `'f$geng'` entry, so that only the message is checked. The
      other shape, a per-root attribute that turns the check off, makes F3's
      sharp edge the author's choice. Not decided.* *Decided 2026-09-21,
      D407: every check stays on (§EI14.7).*
- [x] **Gilbert: D408 changes D407's mechanism** (`m2-interop.md` §EI16.1).
      D407 said `geng_server` holds the state and calls the root's unchecked
      `'f$geng'`. Built instead: a callback is a root of the message alone,
      answering a function of the state the wrapper holds, because no entry
      checks one argument of a root and not another, and `'f$geng'` is not
      promised to Erlang (§EI13). The aim is D407's and is measured: a call
      costs 1.25–1.30 µs at every state size, where the checked root costs
      27 µs at 1,000 strings. Built 2026-09-21. *Gilbert kept it, 2026-09-21.*
- [ ] **What `geng_server` does not do yet** (`m2-interop.md` §EI16). A
      callback cannot stop its server (`{stop, Reason, …}`) or defer its reply
      (no `From`), and there is no `terminate`, so a state holding a handle is
      not closed when the server stops. A `handleInfo` whose type does not hold
      a message the server is sent is a boundary crash, where `gen_server`'s
      default logs and drops it. None has a caller yet. Registered 2026-09-21.
      *The grid port is the first caller (`m2-interop.md` §EI21): stopping
      and `init`'s `ignore` are D415, built 2026-09-22 (§EI21.4, `otp-server-stop`); the
      deferred reply and `terminate` stay here.* *Both probed 2026-09-23
      (§EI27.2, §EI27.3, `probe-server-stop`, `probe-slow-call`): a slow call
      holds every caller behind it, and a deferred reply alone does not help
      without a place to run the work, which Geng does not have by design;
      `terminate` would cover every stop but `kill`, but only for what an
      author remembers to close, and what a stopped server leaks today is
      mostly the runtime's (the entry below). Both are §EI27.5's questions
      for Gilbert, leaning hold.* *Held by Gilbert 2026-09-23 as **D431**
      (§EI28.2), and documented where a server's author reads it:
      `Beam.Server` says a server runs one callback at a time and where slow
      work goes, and what goes and what stays when a server stops.*
- [x] **The runtime's processes outlive the process that made them**
      (`m2-interop.md` §EI27.2, found by `probe-server-stop` 2026-09-23). A
      `Time.every` ticker is a bare `spawn`, linked to and watching nothing,
      and an open `Source` stays alive when its creator ends, so a server
      keeping a ticker into a source in its state leaves both behind however
      it stops, and the ticker fills a queue nobody can read: 86 KB ten
      seconds after the stop at a 5 ms tick, about 29 MB an hour for each
      stopped server, and a set per restart. The candidate: the ticker ends
      with its host, as `monitor`'s watcher already does, and a `Source` ends
      with the tree it belongs to, which needs the tree's root handed to a
      `Task.parallel` child, since a child may make a source and hand it up.
      §EI27.5 question 1, for Gilbert, leaning yes. *Gilbert took it
      2026-09-23, built the same day as **D430** (§EI28.1): a source belongs
      to its tree's root and ends with it, a `Task.parallel` child is handed
      its parent's root, `emit` into an ended source answers `closed`, and
      the ticker stops there. `probe-server-stop` now leaves only the row's
      helper.*
- [ ] **What `Beam.Process` does not do yet** (`m2-interop.md` §EI17.4). A
      `Beam.Server` cannot be told of a process ending in `handleInfo`: a
      monitor delivers into a `Source`, which a callback would have to block
      on, and the server wants the watcher to send it a `Down` instead. There
      is no link to a pid (a link's exit is D376's and ends the tree), no
      registered name to `send` to or look up, and no receive from a pid
      outside a server, which §EI7 rules out on purpose. None has a caller
      yet, and all of it is carried past M2 (§EI18.4). Registered 2026-09-21.
      *Registered names have a caller now, the grid port, and are D416's
      (§EI21), with a call and cast from Geng and `send_after`; the `Down`
      into `handleInfo` and a link stay here.*
      *The `Down` into `handleInfo` is **D429**, built 2026-09-23 (§EI27.1,
      `corpus/interop/server-monitor`): `monitorMessage`, the host's own
      monitor so Erlang's order holds, turned into the Geng message by
      `geng_server`. A link was probed (§EI27.4, `probe-link`): it behaves as
      Erlang's does, and a link made in a `Task.parallel` child belongs to the
      child and is gone with it. §EI27.5 question 4, leaning no: the row that
      starts a process links it.* *Held by Gilbert 2026-09-23 as **D431**
      (§EI28.2): `Beam.Process` says there is no link and what to use, and
      `ffi.md` F4 says a row that starts a process links it.*
      *The `demonitor` property that `corpus/interop/process` does not hold
      was probed (§EI18.3): on one node the early answer cannot be told from
      the right one, in 3,000 adversarial rounds, so it is argued and not
      held.* *Two nodes do not observe it either, since the watcher, the helper
      and the source are always on the tree's node (§EI20); what two nodes
      hold instead is the remote case, `corpus/interop/process-remote`.*
- [x] **D402's spelling rule is not written where a `beam` package author
      reads it** (`m2-interop.md` §EI10, §EI26.3). D402 kept D367's spelling —
      a constructor's atom is its name with the first letter lowered and
      nothing is special-cased, so a `Result` is `{ok, V}` and `{err, E}` and
      not Erlang's `{error, E}`, a `Maybe` is `{just, V}` and `nothing`, and
      `HTTPError` is `hTTPError` — and the decision's own words are that the
      rule is documented where such an author will read it. It is written in
      `m2-interop.md` §EI3 and `m2-beam.md` §BM19.4, which is where a compiler
      author reads it; `ffi.md` F2's table gives `{just, X}` and `nothing` as
      rows without stating the rule, and the `beam` package's own
      documentation does not mention it. A paragraph in F2 beside the table is
      the fix. Found 2026-09-22 while checking `m2-interop.md` against the
      tree. *Written the same day: `ffi.md` F2 carries the rule as an
      amendment beside D192's, since the two promises run in opposite
      directions — `--optimize` is why a JavaScript extern may not read a
      record or a constructor, and the BEAM renaming nothing is why an
      `erlang` one may. It states the four shapes, that `Ok` and the two
      `Bool` constructors are the only places the rule lands on Erlang's own
      spelling, that a package converts at its own boundary if it wants
      `{error, E}`, and the two kinds of value that are not their
      declaration's shape (a `Dict` and a `Set`, and the types whose values
      are the runtime's). Checking it found a second thing: `Erl.lowerAscii`'s
      comment said a constructor's first character is an ASCII upper-case
      letter, which is D171's rule for a **module** name and not a type's —
      both frontends accept `type Éa` (`m1b-str.md` §T23.1). Built one: it
      emits `{'\x{C9}a', integer()}`, one atom per constructor as before.
      The comment says that now.*
- [x] **A refused `beam` build costs the last good one** (`m2-interop.md`
      §EI13). `Terminal.Beam.prepare` clears `<output>.ebin/`'s modules and
      makes `geng-build/` before the compiler runs, so a build refused for
      anything, a type error included, leaves an empty directory with the
      scratch directory in it where the previous build's modules were. The
      fix is probably to stage into `geng-build/` and clear only once the
      compiler has succeeded. Found 2026-09-21, not built. *Fixed
      2026-09-21 (§EI18.2): the modules are cleared once the backend has
      emitted a program, and the scratch goes on any refusal; `beam.py`
      rebuilds `prim-coverage` with a type error and holds all 95 files and
      the escript to their bytes.*
- [x] **Move the `erlang` pin past `erlang/otp#10077`** (`m2-beam.md`
      §BM19.7). `devbox.json` pins `erlang@27` and the profile has **27.2**,
      whose `erlc` has an internal error in `ssa_opt_destructive_update` —
      *no function clause matching
      `beam_ssa_destructive_update:patch_literal_term(<<"-">>,
      {self,init_writable}, N)`* — on a helper that answers a literal binary
      appended to a binary another function built. It is fixed upstream in
      `af399381`, which adds exactly that clause, and ships from **OTP
      27.3.4.17**. `geng_prim:f64_from_decimal` carries the workaround (a
      `case` in place of the helper) and names the issue. The pin is a
      toolchain bump that every gate runs on, so it is worth doing on purpose
      and with the twelve gates around it, not in the middle of a group; the
      nineteen-line reduction is in §BM19.7 so the fix can be checked first.
      *Done 2026-09-21 (`m2-beam.md` §BM27): OTP 27.3.4.17 (erts 15.2.7.13),
      pinned as `erlang_27` at a nixpkgs revision because devbox's search
      index stops at 27.2. The fix shipped from 27.3.4.3 and 28.1, not
      27.3.4.17 as this said — read out of each tag's source. The reduction
      compiles, and so does `geng_prim` with the helper put back; the `case`
      stays anyway, because the carried runtime is compiled by whatever
      `erlc` a build is given (D390) and nothing states an OTP floor (D396).*
- [ ] **Numbers that cost more than the host** (`warts.md` §9). A ledger, per
      platform, of the number operations where Geng is considerably slower
      than the platform's own: fdlibm's ten at 1.0–5.6× on node 22 and
      16.7–78.5× on OTP 27, float printing, `BigInt`-backed 64-bit arithmetic,
      the BEAM's float and `Int` representations. Opened 2026-09-21 at
      Gilbert's request with his sketch in §9.3 — the Geng implementation as
      the definition, and an optional native library (a Node-API addon on a
      host, a NIF on the BEAM) compiled from the same C for bit-identical
      answers — **recorded, not decided**. Each new backend adds its rows;
      the NIF and Node-API call costs and the BEAM's `String.fromFloat` are
      unmeasured.
      *Native's rows measured 2026-10-18 (§9.4, `m3-closeout.md` §CL18):
      within 0.9–4.2× of glibc's libm, `^` the widest, and 4–9× node on
      every row; `String.fromFloat` 0.6× `snprintf`.*
- [x] **D372's divergence record** for `accept/main-stalled-exit-status`,
      written when the BEAM target exists in the harness. *Done 2026-09-20
      (`m2-beam.md` §BM19.10): `corpus/accept/main-stalled-exit-status/divergence.txt`,
      with a `hangs: yes` header that `run.py` grew for it — a divergence with
      no output to compare and no status to check. `warts.md` X23 is still the
      question behind it.*
- [ ] **`Platform.target` and `Platform.runtime` as folded constants —
      registered, not built** (`m2-beam.md` §BM15). Both branches are
      type-checked on every build, and the dead one is removed before D320's
      gate. It waits for a library that needs it, because a program that
      branches on it gives different output per platform (D331).
      *Gilbert, 2026-09-19: it waits until the BEAM backend works, and is
      designed then against two real platforms (`m2-seam.md` §DS4). The
      driver seam adds no fold stage for it.*
      *The condition is met, 2026-09-22: the BEAM backend works, and a program
      that wants to branch on its platform now has two real ones to be
      designed against. Still not built, and now ripe rather than waiting —
      the first caller decides its shape, and the grid port did not ask for
      it.*
- [x] **`Task.race` around `Source.next` loses events, on every backend**
      (`m2-beam.md` §BM5.1). The race's loser can take an event and finish,
      and a loser's result is discarded. The fork's five JavaScript targets
      lose it when one host callback settles the deadline and then emits. The
      prototype loses about 270 in 2,000 on the BEAM even with the unpark
      handshake. The case that pins it comes first, then §BM12 item 3's answer.
      Found 2026-09-19. *Item 3 was D369, a read with a deadline decided by
      the source. D377 supersedes it the same day (`m2-beam.md` §BM16): the
      loss under a scheduler that steps the whole tree, JavaScript's and
      D375's, is an answered read killed before it stepped, and the fix is a
      scheduler rule. Killing a process that holds an unread `Source` answer
      returns the event to the front of the queue. The work: the case above,
      the rule in `Generate.CoreJS.Prim`'s scheduler, and §E18.8 amended.
      The BEAM prototype loses 0 in 2,000 with it.*
      *Built 2026-09-19: `_SourcePrim_answer` in `Generate.CoreJS.Prim`
      carries `giveBack`, `rawKill` calls it, and the step clears it.
      `accept/source-race-give-back` pins it and failed on all five fork
      targets before. §E18.8 is amended.*

### M2 — the driver seam (X20)

- [x] **The seam is surveyed** before any code: `docs/m2-seam.md` §DS1–§DS5,
      2026-09-19, read against the fork at `b0124d75`.
- [x] **§DS5's six commits**: target to extern language, a backend table,
      stages in `Generate`, a program on the wire (version 7, D378),
      a staged harness target, and a Geng identity pass program.
      *The first five are built (§DS6.1–§DS6.4, §DS6.6, §DS6.7), 2026-09-19:
      the wire is version 7, with the `Program` message and the header's kind
      varint (D378, D379, `m1a-wire.md` §B26); `Core.Stage`'s
      `GENG_STAGE_WRITE` and `GENG_STAGE_READ` cut a build into processes that
      hand each other `.corepb` files; and `geng-hs-staged` runs every accept
      case that way, 186 case-runs green, with stage 2's Core held to the
      `passed/` goldens. The sixth's first half is built too (§DS6.8, D381):
      `Geng.Core` is Core as a Geng value, `Geng.Core.Wire.read` gives one back
      instead of the generated value, and `write` rebuilds D92–D94's tables and
      D95's deltas from the content — held by `wire.py`'s new check 7 to a
      byte-identical round trip on every distinct module of the corpus. And the
      sixth's second half with it (§DS6.9): `harness/core-pass` is the identity
      pass, `geng-hs-staged` is four processes with it between the front end and
      the passes, and it rewrites 9,835 files a run and refuses to write one
      whose bytes it did not reproduce. 186 case-runs green the first time; the
      target is 511 s where it was 410 s. The fork is unchanged — a stage
      directory is a directory of files, which is the seam being a seam. __All
      six are built.__*
- [x] **`Geng.Core.Wire`'s wrong-kind refusal is untested** (D379). Every
      reader in the harness reads whichever message a file's kind names, so
      `WantedModule` and `WantedProgram` — what a caller gets when it asks for
      one message and the file holds the other — are reached by nothing the
      gates drive. *The Haskell side has a caller now: `Core.Stage` asks a
      stage directory's `program.corepb` for a program and each other file for
      a module, and a module put in the program file's place is refused by name
      (§DS6.6). The Geng side still wants one: `Geng.Core.Wire` has
      `readProgram` and `writeProgram` as well now (D381), and check 7
      round-trips a stage directory's `program.corepb` with the modules beside
      it, but every caller still asks for the message the file's kind names.*
      *Held 2026-09-22 (`m2-seam.md` §DS6.10): `wire-codec crossed` asks every
      file for the other message, and `wire.py`'s check 8 requires
      `WantedProgram` or `WantedModule` of 651 files and the header's own
      refusal of 4 whose header is broken. Removing `readProgram`'s kind
      comparison fails it.*
- [x] **`GENG_DUMP_LINK` and `GENG_DUMP_PRIMS` report a link no build emits**:
      they link the front end's Core, before the passes, while every backend
      reads the passed Core, so the summary and the primitive table describe a
      program that is not the one emitted whenever a pass changes what is
      reached. `harness/core-golden/link/` pins the pre-pass report, and
      §DS6.3's stages kept it rather than re-record a golden inside a
      refactor. Deciding it means saying which link the report is of, and
      re-recording `link/` and the prims coverage if it is the emitted one.
      *D380, 2026-09-19 (`m2-seam.md` §DS6.5): both, in one file per case, with
      the prims check moved to the emitted table. Measured first — 122 of 131
      goldens differed, and on 16 the emitted `missing` list is empty where the
      front end's is not.*

### M2 — the BEAM backend

`m2-beam.md` §BM17 is the measured plan, written 2026-09-20 against the fork at
`0787aebb`. The seam is built, so the backend is the first stage that runs
without the Haskell binary (D1, C11). The commits are §BM17.8's six.

- [x] **The backend is measured before it is written** (`m2-beam.md` §BM17):
      what a backend is (the JS backend is ~4,850 lines, ~3,400 of them
      JavaScript's own), what `Core.Program.link` does that the BEAM backend
      must do for itself and what it need not, the emitted Erlang gathered from
      the decisions already taken, the runtime as a module rather than emitted
      code, where the backend lives, and the 106 of 131 accept cases a BEAM
      target can run. *Written 2026-09-20.*
- [x] **Gilbert decides §BM17.7's five**: where the backend lives, top-level
      values (prototype §3.7's three tiers or recomputation), the 255-byte atom
      limit, `-spec` emission, and what the output artifact is.
      *Decided 2026-09-20, every one the leaning: D382–D386 (`m2-beam.md`
      §BM18). The backend is a package here; the literal tier now and the
      memoizing one measured first; `.beam` files and an escript; the atom
      limit measured before it is worked around; `-spec` after the corpus
      runs.*
- [x] **The runtime module** (§BM12 step 3, §BM17.4, §BM17.8 commit 1):
      `bench/beam-survey/geng_gt.erl` grown into §E18 in full, with `gt_demo`'s
      rows as its tests. It comes first because it is the only piece that runs
      today and because the extern shape below is determined by it.
      *Built 2026-09-20 (`m2-beam.md` §BM19.1): `packages/beam-backend/runtime/` holds
      `geng_rt.erl` — the `task_`/`source_` primitives in `Core.Prim`'s
      spelling, D283's spawn and kill, §E18.7's endings, the `Source`, F4's
      extern handle and D375's blocking-call helper — and `geng_rt_rules.erl`,
      26 rows each naming the corpus case that pins it. `harness/beam.py` is
      the twelfth gate, 8 s, with no compiler in it. Writing the test found
      one thing the prototype had wrong: `run_main` did not trap exits, which
      D376 requires of the process hosting a tree.*
- [x] **The scheduler's state is in the process dictionary** (§BM19.1). §BM13
      measured 0.37 µs an `andThen` step against 0.25 for state in a loop's
      arguments, and `beam.py` measures 0.35. Moving it needs the scopes to
      stop being bindings whose children run side-effecting continuations and
      to become nodes the scheduler owns. Do it when a program's profile asks
      for it, not before.
      *Asked for by `server_calls` (D448) and built 2026-09-24 for the case
      that asks (`m2-beam-toptier.md` §TT19): a tree of one Geng process keeps
      it in `one/4`'s arguments and goes into the dictionary only when a
      second one appears or a kill, a parent's exit or a `sys` request
      arrives. A client call's work 729 → 508 ns, its allocation 182 → 128
      words. Trees of several processes are the scheduler as before; moving
      those out is still waiting for a program that asks.*
      *A tree of several measured 2026-09-26 (`m2-beam-toptier.md` §TT41,
      `bench/fanout`): the dictionary is at most 10 to 15% of its time, and
      arguments would need a map in its place; what would pay is fewer
      writes per scope (14 for one child). The profile found a defect
      instead: every wait took the soonest deadline over every request
      outstanding, 83 µs a call at 4,096 processes, 4.0 with `soonest`.
      §TT42.4 asks Gilbert whether to build it and close this item.*
      *Closed 2026-09-26 as **D468** (`m2-beam-toptier.md` §TT43): a tree
      of one in `one/5`'s arguments, a tree of several in the dictionary;
      the deadline fix built as **D467**.*
- [ ] **A scope makes fourteen writes for one child** (`m2-beam-toptier.md`
      §TT41.3): each a copy of the Geng process's eight-key map, about 390 of
      a one-child scope's 964 ns, and seven more for each other child.
      Fewer writes, not where they are kept, is what would pay. Not blocking;
      when a program's profile asks.
- [ ] **An extern's declared direct form** (`m2-beam-toptier.md` §TT43.1):
      a row naming a second function that waits in place, which a call would
      take from 489 to about 350 ns and an extern answering at once from 124
      to about 80, at the price of `@extern` syntax, a field in Core's wire
      format and a second implementation of the row. D470 was built in place
      instead. Not blocking; when a program's profile asks.
- [x] **`erlang` rows for `core`'s ten externs, and the Erlang extern shape**
      (§BM12 step 4, §BM17.8 commit 2). The evidence is D320's gate: a `beam`
      build of a `Console` program stops being refused.
      *Built 2026-09-20, D387 (`m2-beam.md` §BM19.2). A `Task` extern takes
      its arguments, then `Succeed` and `Fail`, and answers a cancel `fun/0`
      or `none` — D193's JavaScript shape argument for argument, so that
      adding an `erlang` row beside a `js` one is porting a body and not
      re-shaping a function. A Geng function argument is a plain n-ary `fun`
      (D194) and a `Source` argument is F4's `#{emit, close}` handle, so an
      extern never names the runtime. The five implementations are in `core`'s
      `src/Ext/`, `beam.py` compiles them and holds them to 12 rows, and the
      `Console.write` row checks the bytes on the file descriptor. A `beam`
      build of a `Console` program now answers `NO BACKEND FOR THE TARGET`.*
- [x] **A reject case, and a check, for a bad `erlang` row.** `checkJsExtern`
      holds a `js` row's module to a module-name segment and its function to a
      JavaScript identifier, and `reject/extern-js-module-name` pins it. An
      `erlang` row is checked for nothing but its arity of two, so a module
      string that is not an Erlang atom, or a function that is not an Erlang
      function name, is found by `erlc` at the end of a build rather than by
      the front end. *The mirror of `reject/extern-target-gating` — a `beam`
      build of a module whose only row is `js` — was the other half of this
      item and is built: `reject/extern-target-gating-beam` (§BM23.5).*
      *Built 2026-09-22 (`m2-beam.md` §BM30, D411): both names are bare atoms,
      the module without `@`, checked by `checkErlangExtern` beside
      `checkJsExtern`; `reject/extern-erlang-module-name` and
      `extern-erlang-function-name` pin it. Probing first found the item's
      premise half right — a bad module was an `erlc` syntax error, but the
      function was quoted and could be anything, and a module no package has
      built and failed when it ran — and found OTP 27's `else` missing from
      the emitter's reserved words (`accept/erlang-reserved-words`).*
- [x] **An `erlang` row naming a module no package has builds, and fails when
      it runs** (`m2-beam.md` §BM30). `@externPure(erlang, "probe_missing",
      "triple")` with no `src/Ext/probe_missing.erl` anywhere builds and
      answers `undefined function probe_missing:triple/1` at the call. D387's
      other refusal is missing beside it: two packages each carrying
      `src/Ext/<name>.erl` compile into one `.beam`, the later over the
      earlier, silently. Both are one check in `Terminal.Beam`'s build, which
      lists every package's `src/Ext` already and has every reached extern's
      home. **It waits on a question:** may a row name an OTP module directly
      (`@externPure(erlang, "erlang", "phash2")`)? D387 says the module names
      the file, which says no, and the check would make it a rule.
      *Gilbert, 2026-09-22: a row may name an OTP module. Built the same day
      (`m2-beam.md` §BM32, D413): `src/Ext` modules may not collide with each
      other or the runtime (checked before `erlc`) or shadow OTP, and each
      row's function must be exported at D387's arity, checked after `erlc` by
      `geng_check.erl` under the build's `escript`; three reject cases and
      `accept/extern-erlang-otp`.*
- [x] **D414: a reached callback module is a root** (`m2-interop.md`
      §EI21). A module whose exposed `init` answers `Beam.Server.Init`, or
      that exposes a `Beam.Worker.Worker`, is rooted on `beam` whether or not
      the build names it; the grid port died at start with `undefined
      function app@Grid@Scheduler:init/0` for want of it. Decided 2026-09-22.
      *Built 2026-09-22 (§EI21.4): `Generate.coreRoots`, and
      `corpus/interop/callback-roots`. Not covered: a module only a child
      specification names, and a dependency's callback module.*
      *The second grid port found what "not covered" costs (§EI24.2): a build
      compiles what its named roots reach, so a callback module nothing
      imports is not compiled and so not rooted. Open below.*
- [x] **D416: call, cast, names and `send_after` from Geng** (§EI21). In
      `geng/beam`, the call made in a helper process as D375 requires and
      failing with a reason. The reply's check waits on D417. Decided
      2026-09-22.
      *Names and timers built 2026-09-22 (§EI21.7, `process-names`); the call
      and the cast wait on D419.*
      *Built 2026-09-22 (§EI23.6): `Beam.Client`'s `call`, `callWithin` and
      `cast`, over a `Pid`, with the reply checked at the caller's type by
      D422's shape and the call waiting in a linked process of its own
      (`corpus/interop/otp-call`).*
- [x] **D417: a type variable and a `Dict` at the boundary, at run time**
      (§EI21). Pin in `corpus/interop` what an extern whose result is a type
      variable, and one whose result holds a `Dict`, do with the terms Erlang
      hands them, then decide each. Decided 2026-09-22.
      *Probed 2026-09-22 (§EI21.5, `corpus/interop/boundary-believed`): a
      believed term fails far from the boundary as a `function_clause`, and a
      `Dict` refuses an Erlang map and accepts a hand-built tree out of order.
      Two questions for Gilbert, with leanings: an `Inbound a` constraint for
      a type variable Erlang hands in, and `Dict`/`Set` crossing as maps.*
      *Decided 2026-09-22 (§EI21.6): D419, `Inbound a =>` on such a
      variable, and D420, `Dict` and `Set` as maps. Both to be built; D416's
      call waits on D419.*
      *D419's refusal clause is spent by the census (§EI22.4): 31 of 33
      `erlang` rows fail at a free variable and 7 use a variable on purpose.
      For Gilbert, with a leaning: refuse only a variable no argument can
      produce, and check the rest at run time.*
      *Decided 2026-09-22, D421 (§EI22.5): refuse only a variable only
      Erlang can supply; a builder's is believed, and a free failure or
      never-answered variable is a run-time boundary crash.*
      *Surveyed 2026-09-22 (§EI22.6–§EI22.10, `bench/inbound`): a
      Geng-written instance costs 5 to 60 times D401's `'$in$N'`; an
      instance can instead be an identity row at its type, whose wrapper is
      `'$in$N'` (about 20 ns more), and a constraint can sit on a Geng
      function around a row answering a `Handle`, so no extern is
      constrained. A `Dict` crossing costs its `Dict.set`s (513 µs a
      thousand), not its checks. Two questions for Gilbert (§EI22.10):
      where the constraint sits, and a `Dict` nested in a checked
      structure.*
      *Decided 2026-09-22 (§EI22.11): D422, rows stay unconstrained, the
      constraint sits on the Geng function around a `Handle`-answering row,
      and every type's `Inbound` instance is an identity row whose check is
      `'$in$N'`; D423, a nested `Dict` or `Set` is built by its `core`
      instance, handed to the generated check. To be built.*
      *Decided 2026-09-22, D424 (§EI23.1): a `Dict` or `Set` where no
      witness reaches (a row's declared result, a root's argument) is
      refused; declare a `Handle` and apply `inbound`. Build plan in §EI23.2.*
      *Superseded 2026-09-22 by D425 (§EI23.4), on Gilbert's decision, after
      a `Dict` in a constructor's field turned out to be reachable by
      neither half: the BEAM builds a `Dict` and a `Set` from a map under a
      comparison generated from the key's type. D423's holes for them and
      D424's refusal are both withdrawn, and `core` needs no instance.
      Built the same day.*
      *Closed 2026-09-22: D419, D420, D421, D422 and D425 are built (§EI23.3–
      §EI23.6), D423 and D424 withdrawn, and D416's call and cast built on
      them. What the probe asked — what an extern's type variable and a
      `Dict` do with the terms Erlang hands them — is answered in every
      direction, including the two this item did not think to ask about,
      which §EI25 built as D427 and D428.*
- [x] **A nested `Dict` built in Erlang** (`m2-interop.md` §EI22.9 (a)).
      For a key type whose Erlang term order is Geng's `Ord` (`Int` and the
      sized integers, `Char`, `String`, `Bool`), a generated normalizer can
      sort and build the tree in Erlang: 230 µs a thousand entries against
      about 500 through `Dict.set`. Not bought: 2.2 times on a crossing that
      already costs its size. Revisit if a program's profile shows it.
      *Bought 2026-09-22 as D425 (§EI23.4), and for every key type rather
      than those five, since a comparison generated from the key's type is
      what `classes.md` §2.2 means by a structural `Ord`. It was taken for
      reach and not for speed: it is the only way a `Dict` in a
      constructor's field can be built at all.*
- [x] **`Outbound`: a `Dict` inside a value at a type variable going out**
      (§EI22.9, §EI23.4). A `Dict` at a concrete type goes out as a map by a
      generated walk (built 2026-09-22: an extern's argument, a root's
      result, a callback's answer and a `Task`'s value); one at a type
      variable — `Beam.Process.send`'s `msg`, or `out : a -> Handle` — goes
      out as the tree, since nothing there says it is a `Dict`. Waits for
      something that sends a `Dict` to an Erlang process that reads it.
      *Something did, the same day: the grid port, written again, cast a
      `Dict` from one Geng server to another and the receiving check refused
      the tree (`m2-interop.md` §EI24.3). Built as **D428** (§EI25.3), with
      the name this item gave it: `Outbound` is a class in `core` whose
      instance the compiler supplies at every type, as `Inbound`'s is, and
      `Beam.Client.call`, `cast`, `Beam.Process.send` and `sendAfter` carry
      it, so their rows take a `Handle` and the value is converted before it
      crosses. A server's reply is D427. What is left is the walk's holes,
      registered below.*
- [x] **Geng's own sources outside `corpus/` are not all formatted**
      (§EI21.2). `geng fmt` rewrites `Geng.Beam.Emit`, `Geng.Beam.Erl` and
      `harness/wire-codec/Main.geng`, and no gate reads them. Found
      2026-09-22. *Fixed the same day: the 40 of 101 are formatted, `fmt.py`'s
      check 6 holds every tracked `.geng` outside `corpus/` to `--check`, and
      `beam.py --embed` writes `Geng.Beam.Runtime` as the formatter would.*
- [x] **A row may not name a third-party Erlang library** (`m2-beam.md` §BM32).
      D413 checks a row against the toolchain's code path, which is OTP's, so
      a module a rebar3 release would bring — `jsx`, say — is refused as not
      there. Nothing asks for one yet. When something does, the build needs to
      be told where such modules are (a `geng.toml` key, or `ERL_LIBS`), and
      the check reads it. *Something asks now: the grid port's cowboy and
      esqlite, and `erlc`'s missing code path with them. D418, decided
      2026-09-22 (§EI21).*
      *Built 2026-09-22 (§EI21.8): `erlang-libraries` in a `beam`
      application's manifest, as `ERL_LIBS` to `erlc`, D413's check and
      `geng run`; `corpus/interop/erlang-libraries`,
      `reject/erlang-libraries-on-js`.*
- [x] **The backend reads a stage directory and links** (§BM17.8 commit 3).
      *Built 2026-09-20 (`m2-beam.md` §BM19.3). `packages/beam-backend` is a package
      with `Geng.Beam.Link` in it, `Core/Program.hs`'s `link` and
      `chooseExterns` over `Geng.Core`, and `harness/beam-backend/Main.geng`
      is the driver. **129 of the 131 accept cases link to the same program
      the compiler linked, field for field**; the two that do not are
      `float32-single-precision` and `float-transcendentals`, whose emitted
      link names a kernel module, which is A9's port and X4's hole. The
      comparison earned its keep: the first draft took the recursive groups
      from `Module.defsRec`, and `derive-implicit` showed that R1's
      specialization makes cycles across packages, so they are Kosaraju's now.
      Asked for the `erlang` link instead of the `js` one, 47 cases differ by
      1 to 68 more bindings, which is D222's four `@externPure` bodies. The
      gate is 202 s at `-j 4`.*
- [x] **`accept/console-write` runs on the BEAM** (§BM17.8 commit 4): 36
      bindings, one extern, one string literal, and `main`'s first ending, as a
      `geng-beam` target in `run.py`.
      *Built 2026-09-20 (`m2-beam.md` §BM19.4). `Geng.Beam.Erl` is the
      mangling, `Geng.Beam.Emit` is Core to Erlang, `geng_prim.erl` is
      `Core.Prim` on the BEAM with nothing inlined, and `Geng.Core.Prim` is the
      179 names in `allPrims` order. The compiler changed in one place:
      `Generate` demands a backend where it emits rather than before the build,
      so a `beam` build can stop at a stage — and D320's gate still runs in
      that process, so a JavaScript-only extern is refused by the compiler and
      not by a list in the harness. **The measurement is that of 2,986 binding
      refusals across the other 105 accept cases, not one is an expression
      form**: every one is a primitive `geng_prim` does not implement yet, 151
      of them distinct. Writing it found two things wrong in the runtime: two
      primitives spelled camelCase where `Core.Prim` spells them snake_case,
      and the empty record answered as `{}`, which is also what an empty
      `Array` is, where §BM17.3 makes a record a map.*
- [x] **A top-level value recomputes on every reference** (§BM19.4, prototype
      §3.7). `f/0` is the value and there is no tier 2: `core`'s
      `Unicode.Tables` and `String.Ryu.Tables` are the values that make a
      `persistent_term` memo matter, and §BM17.3 wants a program to measure
      before one is written.
      *Measured and built 2026-09-22 (`m2-beam.md` §BM31, D412). The two
      named values are Erlang literals already, free to reference. What did
      recompute was a program's own value: `bench/protobuf-decode` reads
      `input`, which encodes 185 KB, inside its loop, and on the BEAM encoded
      it every round, 0.204 s against 0.074 s kept. A value that is not a
      constant is now computed once and kept in `persistent_term`, through
      `geng_rt:memo/2`; the bench goes from 4.4 s to 1.8 s at 20 rounds, and
      `corpus/interop/value-once` counts the computations with an extern.*
- [x] **A `-file` attribute on every emitted form** (§BM19.4, §BM20.3 item 1).
      The prototype's most reliable finding was six-for-six — every project
      threaded spans as far as the printer and none shipped the attribute —
      and this had not shipped it either.
      *Built 2026-09-20 (`m2-beam.md` §BM21). One attribute per form, carrying
      the span's own file as `package/Module.geng` — a name and not a path,
      which is C5's rule — and `startRow - 1`, because `erlc` numbers the
      attribute's own line, so the head lands on the row the definition's name
      is on and the body's first line on the row after it. `Link.Program`
      carries the span tables now, since a span's file id indexes the table of
      the module it was lowered in. A frame that said
      `{file,"core@Basics.erl"},{line,7}` says `{file,"core/Basics.geng"},{line,2094}`,
      and that row is `f x`. **Of 28,363 forms over the 107 emittable accept
      cases, 80.4% are two lines and 92.4% report only rows inside the
      definition they name**; the 7.6% that can drift do so by a median of 2
      rows and at most 136, and closing that needs the abstract format instead
      of text, which §BM17.3 decided against for a reason that still holds.
      The emitted text grows 39 KB to 46 KB at the median; the `.beam` is 3 KB
      smaller and `erlc` takes the same 0.96 s. The one cost is that `erlc`'s
      own diagnostics now name a Geng row for a defect that is the backend's.*
- [x] **A build writes `.beam` files and an escript** (D384, §BM20.3 item 2).
      `run.py` ran `erl -noshell -pa … -s geng_main main`, which is neither of
      them, and an incantation naming two directories on a machine is not
      something anyone can be handed.
      *Built 2026-09-20 (`m2-beam.md` §BM22). The escript is a **zip archive**
      carrying the runtime beside the emitted modules, so it runs from a
      directory holding nothing but itself with no `-pa`; `geng_main` emits
      `main/1` for it beside the `main/0` a release enters, and
      `-escript main geng_main` in the emulator arguments is why the escript's
      filename carries no meaning. `packages/beam-backend/build/geng_escript.erl`
      writes it — the package's first build-time Erlang, there rather than in
      the harness because `geng make` is the next caller (D382) — with sorted
      entries and a fixed modification time, so two builds of the same modules
      are byte-identical. **56 KB of runtime is the floor**, a small corpus
      program is 64,070 B and `prim-coverage` is 230,026 B; writing one
      is 0.12 s a case and running one is 8 ms a start more than `erl -pa`.
      The corpus is unmoved at 151 pass / 2 diverges / 33 skip, and what it
      fixes is the failure path: an exception `run_main` does not catch used to
      terminate the node during boot and leave a 2.4 MB `erl_crash.dump`, and
      now prints a stack trace naming a Geng line (§BM21) and exits 127.
      `beam.py` runs `prim-coverage` both ways and holds them to the same
      bytes, because the escript is gated 151 times a run and the directory
      would otherwise be gated by nothing.*
- [x] **A mutually recursive join group, and an `ELetRec` of non-functions,
      are refused** (§BM19.4). Each is named in the backend's `cannot` list
      rather than compiled wrongly. Lambda-lifting the group into module-level
      functions is what would make the first work; nothing in the corpus has
      asked. *Done 2026-09-21 (`m2-beam.md` §BM28, D397): the reachable shapes
      were next to these. Mutually recursive `let` functions — any `isEven`
      and `isOdd` — were refused, and so was a recursive local with a
      constraint of its own whenever its witness survived. Both are emitted,
      the group as one `fun` dispatching on a member's index;
      `accept/let-rec-groups` holds them, and `beam.py` builds it with the
      passes off too. A mutual join group has no producer, and a
      non-function `ELetRec` member is `CYCLIC VALUE` in the frontend; both
      stay refused.*
- [x] **The 179 primitives, by group** (§BM17.8 commit 5): `IntOp` 59,
      `FloatOp` 28, `ConvOp` 31, `StrOp` 20, `BytesOp` 12, `ArrOp` 7,
      `TransientOp` 7, `TaskOp` 14, `DebugLog` 1. Thirteen were implemented at
      §BM19.4, and the corpus named the 151 the remaining 105 accept cases
      wanted. A commit per group, in `geng_prim.erl` with its rows and in
      `Geng.Beam.Prim`'s `implemented` list, measured by the corpus: a case
      stops being a measured skip and starts passing, with no list to edit.
      *Built 2026-09-20 over six commits (`m2-beam.md` §BM19.5–§BM19.10).
      **All 171 live primitives are implemented** — `task_finally` is retired
      by D282 and seven more codes keep no type — and the corpus went from 3
      passing to 151 pass, 2 diverges and 33 skip with nothing failing. The
      gate grew a second half on the way: `harness/beam-prim-diff` runs every
      primitive at every combination of a list of edge values against the
      JavaScript the JS backend emits for the same one, which is 38,252 rows
      over 142 primitives and is the half of the claim nobody can read by
      hand. `beam.py` holds 164 of the names to the exact codes the compiler
      gave them.*
- [x] **`geng make` drives a BEAM build**, with the front end — which is Geng
      — reading the stage directory the Haskell driver wrote.
      *Built 2026-09-20 (`m2-beam.md` §BM23). `backendFor Target.Beam` did not
      have to stop being `Nothing`: §BM19.4 had already moved the refusal to
      the `emit` step, so a `beam` build stops after the passes on its own and
      the compiler binary is untouched. What was missing was `RunOptions`
      gaining an `environment` field in `compiler-node` — the one reason the
      commit spans three checkouts — two `[sources]` rows in the fork, and
      `Terminal.Beam`. D388: a build writes `<output>` and `<output>.ebin/`,
      the stage under it removed on success and left on failure. It cost the
      front-end bundle 521 KB, 22%, which is the backend and the Core reader
      compiled into the compiler. It found `reject/extern-target-gating`
      passing on `geng-beam` because every build there was refused for having
      no backend, not because of the gate the case is about; the case pins its
      own `js` target now and `reject/extern-target-gating-beam` holds F8's own
      direction, which the corpus could not state before.*
- [x] **`geng make` finishes the artifact**: `erlc` and D384's escript from
      inside the build.
      *Built 2026-09-20 (`m2-beam.md` §BM24). D389: the runtime and the escript
      writer are carried in the compiler, in a generated `Geng.Beam.Runtime`
      that `./harness/beam.py --embed` writes and the gate holds to the four
      `.erl` beside it, because the runtime is the backend's the way the JS
      kernel is the JS backend's; a package's `src/Ext/*.erl` is not carried
      and is found at that package's own path, which is the same split the JS
      backend has. D390: `--erlc=`/`--escript=`, then `GENG_ERLC`/`GENG_ESCRIPT`,
      then the bare name on `PATH`, and **no shell** — under one a machine with
      no Erlang was told its build was a defect in the backend, because the
      shell's 127 arrived as though `erlc` had run. No `+debug_info` in a
      user's build: it is 725,988 B of `.beam` against 379,880 over
      `prim-coverage`'s 42 modules, and the escript is 196 KB where §BM22
      measured 230 KB. A build is 5.0 s for a small program, 0.30 s of it the
      runtime's `erlc`, which nothing caches; the corpus target is 247 s, the
      same ~4 minutes four processes took. `beam.py`'s D384 check builds with
      `geng make` now and runs the program both ways, so the `.beam` directory
      is gated against the escript that `run.py` runs 152 times.*
- [x] **`geng run` on a `beam` project** answered `NO BACKEND FOR THE TARGET`:
      it built through `Terminal.Run`, which asks the binary for an `Exe` and
      runs it with `node`.
      *Built 2026-09-20 (`m2-beam.md` §BM25). It is `geng make`'s build now,
      not a second one: `Terminal.Run.make` stopped starting the backend —
      which is what had kept it out, since a `beam` build's backend has to be
      started with `GENG_STAGE_WRITE` in its environment — and answers the
      encoded command, the resolution and whether the target is `beam`
      instead, so `Main`'s `beamMake` serves both commands. `beamTarget` moved
      into `Terminal.Beam.isTarget`. The program goes under `.gren/` as a
      `geng run`'s always has, escript and `.ebin` both. **What runs it is
      `escript <path>` and not `./app` by its shebang**: the shebang is
      `/usr/bin/env escript` and resolves on `PATH`, so a machine building
      with `GENG_ESCRIPT` or `--escript=` would build and then fail to run;
      `geng run` gained both flags for the same reason. `beam.py`'s D384
      check runs `accept/prim-coverage` a third way now, and the three must
      agree on bytes and status — which also pins `geng run`'s standard
      output to the program's, its compile being headless: 4,350 bytes where
      `geng make` writes its 37-byte success line. Twelve gates green in
      2,583 s, `run` unmoved at 1,304 pass, 35 diverges, 157 skip.*
- [x] **D386: `-spec` emission, and `dialyzer` over the result** (§BM20.3
      item 4).
      *Built 2026-09-20 (`m2-beam.md` §BM26). `Geng.Beam.Spec` writes a
      `-spec` for every form and a `-type` for every reached data
      declaration, §BM17.3's table in Erlang's type syntax; over
      `prim-coverage`, 1,583 forms and 1,583 specs, 2.5% of them `any()`
      throughout. A type the link kept no declaration for is `any()` — which
      is how `Task`, built by primitives and never by its own constructor, is
      not described as the atom `task` — and a type named like one of
      Erlang's predefined types gets no declaration, because `-type map()`
      shadows the builtin for the rest of the module. `dialyzer`'s default
      warnings say nothing about a spec the body breaks; `-Wmissing_return`
      is the one that does, and **it found two**: `geng_prim:f64_neg/1` and
      `f32_neg/1` ended in an unguarded `-A` and could answer an integer as a
      `Float`, and `str_from_codepoints/1` handed
      `unicode:characters_to_binary/1`'s `{error, …}` tuple back as a
      `String`. Neither reachable from a well-typed program, both silent;
      guarded and made to crash. `beam.py` runs `dialyzer` twice and requires
      the difference to be empty, and holds the 30 dead clauses C4's decision
      tree emits to a count. The head of every form lands on the row it did
      before specs, all 1,583 compared. It also found `dialyzer --raw`
      crashing on any warning, OTP 26 to 29.0-rc1, written up for `erlang/otp`
      and filed 2026-09-23 as [otp#11695](https://github.com/erlang/otp/issues/11695).*
- [x] **D377's "a deadline racing an emit" lost an event once, and it has not
      happened since.** `geng_rt_rules`' row races a `Source` read against a
      deadline 2,000 times and requires every event to arrive exactly once —
      in the race or in the drain after it. In a run of eleven gates at once
      on 2026-09-20 it answered 1 lost, 883 read in the race and 1,116 after.
      `geng_rt.erl` was not changed by the commit being gated, and the row
      touches no primitive that was. **Not reproduced in 716,000 further
      iterations**: 6,000 idle, 10,000 under 32 busy loops on 16 cores, and
      698,000 through an instrumented copy looping beside a rerun of the same
      eleven gates, which passed. Two explanations and nothing yet between
      them. The row's own window: it closes the source 2 ms after the race
      settles, an emit into a closed source is dropped by design, and an
      emitter process that had not run by then would be counted as lost
      though nothing lost it. Or D377's give-back: the event handed to the
      reader the race then cancelled, and not put back. **What would settle
      it** is the row waiting for the emitter to have sent before it closes
      — then only the give-back can fail it, so the change sharpens the rule
      rather than easing it — and the instrumented copy, which records when
      the emit happened against when the close did, is the way to read a
      failure if one comes. Not done here because it rewrites a rule of §E18
      on the strength of one failure no one has seen twice.
      *Seen a second time on 2026-09-22*, in ten gates at once, gating D416's
      names and timers and D418 (`m2-interop.md` §EI21.7, §EI21.8): 1 lost,
      914 read in the race and 1,085 after. Neither change touches
      `geng_rt.erl` or `Source`. So it has now been seen twice, both times
      under the full gate load and never alone; the rule change above is
      Gilbert's call.
      *Changed on Gilbert's word, 2026-09-22 (`m2-interop.md` §EI21.9): the
      row closes the source only once the emitter has emitted and the source
      has taken the event, so a loss is the give-back's alone. A broken
      give-back fails it with 86 lost; three runs as it is lost none.*
- [x] **Nothing caches the BEAM runtime's `erlc`** (§BM24.4). A build writes
      out the three runtime modules it carries and compiles them every time,
      which is 0.30 s of a 5.0 s build and about 46 s of the `geng-beam`
      target's 247 s.
      *Not being built, decided 2026-09-20: 0.30 s is not worth a cache, and
      almost all of what a cache would save is the harness's rather than a
      person's, who builds one program at a time. The design is written down
      here so that it does not have to be derived again if something turns up
      that saves more.* **Where**: `~/.cache/geng/<version>/beam-runtime/`,
      beside the `packages/` and `repl/` that already hang off the cache root,
      so `Compiler.Paths` gains a third accessor. Not `<output>.ebin`, which
      the build clears so that a module of a different program cannot survive
      into this one's archive, and not `.gren/<key>/`, which is per project
      where the compiled runtime is per machine. **The key** is three things,
      on `Directories.artifactKey`'s principle that you fingerprint what
      produced the bytes rather than bump a number by hand: a hash of the
      carried runtime text, so a fork rebuild that did not touch `geng_rt.erl`
      keeps the cache warm; a fingerprint of the resolved `erlc` — canonical
      path, size, mtime, the three `artifactKey` uses — because a `.beam` is
      *that* `erlc`'s output and loading OTP 27's on OTP 26 fails when the
      user's program runs rather than when it builds; and the flags, since
      D386's `dialyzer` will want a `+debug_info` variant. Fingerprinting
      `erlc` by path rather than asking it its version is what keeps the
      lookup cheaper than the compile it avoids, and under devbox that path is
      a content-addressed store path, which distinguishes OTP releases on its
      own. **Installed by a rename** out of a temp directory, because
      `run.py -j 3` and `gates.py` build concurrently and a half-written cache
      entry is worse than no cache.

      *Closed as decided 2026-09-26, **D471** (`m2-beam-toptier.md` §TT43.4):
      measured again at 0.44–0.53 s CPU of a build's 10, six modules now;
      about 5% of a build, as it was, and not cached.*
- [x] **D414 roots a callback module the build compiled, and a program whose
      servers are started by Erlang imports none of them** (`m2-interop.md`
      §EI24.2). The grid port, written again on D414, dropped its seven server
      modules from `geng make`'s command line and died at start with
      `{error, nofile}` out of `code:ensure_loaded` in `geng_server:init/1`:
      a `beam` build compiles what its named roots reach, and nothing reaches
      a module whose only caller is an Erlang child specification. One of the
      seven was rooted, and only because `Grid.Http` imports it for two pure
      helpers. The port names all nine modules again. **Three answers**, for
      Gilbert: root every callback module in the project's own source rather
      than only the compiled ones; or leave D414 and make
      `geng_server:init/1` say which module is missing and why, instead of a
      `badmatch`; or both.
      *Gilbert took both, 2026-09-22. Built the same day as **D426**
      (§EI25.1): `Build.Reach` — a `beam` build compiles every Geng module the
      project has (`WholeProject`, asked for by `Make.reachOf` on `beam`
      alone), and D414 roots the callback modules out of that set.
      `Build.gengModules` keeps the crawl off the extern implementation files
      `Sources` also holds. `geng_server:init/1` raises
      `{geng_no_callback_module, …}` for a module that is still not there,
      which is a child specification's misspelling or a dependency's callback
      module.*
- [x] **A `Dict` or a `Set` may not be in a message between two Geng
      servers** (`m2-interop.md` §EI24.3). D425 makes an inbound `Dict` an
      Erlang map, and `Inbound.outward` converts one out of an extern's
      argument, a root's result, a `Task`'s value and a callback's answer —
      but not out of a `gen_server` reply, a `Beam.Client.cast` message or a
      `Beam.Process.send`, which leave as the `Dict`'s own tree and are then
      checked as inbound values. The grid port's probe is the crash:
      `{geng_boundary,<<"Beam.Client.call's reply">>,{rBNode_gren_builtin,...},
      <<"Dict, which is a map">>}`. **Three answers**, for Gilbert: the check
      takes either shape, which believes a tree it did not walk; or the reply
      and the message are `outward` sites too, which pays §EI22.7's 586 µs a
      thousand keys both ways for a collection that never left Geng; or the
      compiler refuses such a type where it is written and names the `Array`
      round trip.
      *Gilbert took the second, 2026-09-22, in its whole form rather than the
      interim refusal. Built the same day as **D427** (§EI25.2): a
      `Beam.Server` callback's reply is an outward site, emitted as
      `f$reply/1` beside the root and applied by `geng_server`; and **D428**
      (§EI25.3): `Outbound`, `Inbound`'s mirror, which carries the conversion
      at a row that takes anything at all, so a cast's message, a call's
      request and a `send` cross as maps too. `corpus/interop/server-collections`
      and `corpus/accept/outbound-round-trip`.*
- [ ] **`core@Basics:never/1`'s `-spec` is one `dialyzer` refuses**
      (`m2-beam-toptier.md` §TT22, found 2026-09-24). `Geng.Beam.Spec` writes
      `Basics.Never` as `none()`, and its comment says `Never` is the one
      declaration with no constructors, but `core`'s is `type Never =
      JustOneMore Never`, so `never`'s body matches `{justOneMore, _}` and
      `dialyzer` answers: *Invalid type specification for function
      core@Basics:never/1. The success typing is core@Basics:never
      ({'justOneMore', {'justOneMore', {_, _}}}) -> no_return() But the spec
      is core@Basics:never (none()) -> any()*. No corpus case reached
      `never` on the BEAM before; `Beam.StateMachine.withEnter` did, and was
      written without it. Any program that calls `never` gets the warning.
      The fix is in `Spec.geng`: a spec for `never` that holds, or none.
- [x] **An outward walk has no holes** (`m2-interop.md` §EI25.3). The inbound
      side calls a hole at a subterm whose type is still a variable; `Out` is
      a conversion or nothing. So a reference to `Outbound.out` whose type
      still holds a variable — a use at a structure containing the enclosing
      definition's variable, where the specializer gave the site up — is
      refused by name rather than converted without the hole, which would send
      a `Dict` as the tree Geng holds it as. No corpus case reaches it. The
      first program that does decides whether `Out` grows `Hole` and `CallH`
      as `Norm` has them; the shape to copy is `Inbound.normalizerIn`.
      *Closed as decided 2026-09-26, **D472** (`m2-beam-toptier.md` §TT43.5):
      the type checker asks a generic sender for `Outbound a =>`, the
      specializer then leaves no variable, and it gives up nowhere since D357,
      so nothing reaches the refusal; one that did would be fixed in the
      specializer.*
- [x] **A `beam` build is not an OTP application** (`m2-otp-app.md`,
      surveyed 2026-09-23 at Gilbert's request, to support it with as much of
      the BEAM's normal output as possible). A build writes an escript and
      `<output>.ebin/` with no `.app`, so no release tool can take it, and the
      manifest has no name or version to give one. Measured: with an `.app`
      written by hand, a build is an ordinary application — `systools` makes
      and boots a release of it in embedded mode, `rebar3` and `mix` compile
      its Erlang on OTP 28 and release it — but two Geng builds in one release
      are refused as 21 duplicate modules, since R1 and D426 make every
      Geng-compiled module the build's own; the `applications` list must be
      computed, since `core`'s `Random` row needs `crypto` and an embedded
      release without it answers `undef`; a `main` must stop the node with
      `init:stop(Status)`, not `halt`; and a `restart_application` upgrade,
      D371's whole-build replacement, leaves a Geng server under another
      application's supervisor running v2's code on v1's state. §OA7 has
      seven questions for Gilbert. *Gilbert took all seven, 2026-09-23, as
      D432–D438 (§OA8), **all built by 2026-09-23** (§OA9, §OA11, §OA12). **Built** (§OA9): D432, `[application] name` and
      `version`; D433, `<output>.otp/`, an OTP application with a computed
      `.app`, `src/`, `src/ext/` and a `rebar.config`; D434, `geng_app` as
      every application's start module, a `main` stopping the node with
      `init:stop`, and a stop that erases the kept values D412 made, which an
      upgrade otherwise met as `badfun`; D435, one build to a release.
      Then D436, `Beam.Supervisor` (§OA11), and D437 and D438, `geng
      release` with its appup and relup (§OA12).*

### M2 — a top-tier BEAM target (D440)

**D440 · Geng is to be a top-tier choice for BEAM programs, and M2 stays open
until it is: every gap `beam-production.md` found, built before M3 starts.**
Gilbert's direction, 2026-09-23, on the review of Erlang, Elixir, Gleam and
Geng in production (`beam-production.md` §4, §6). What is BEAM-only goes in the
`geng/beam` package; what every platform has (logging) gets a portable API
whose BEAM row is OTP's, so the BEAM gets the full benefit and nothing is
BEAM-shaped that need not be. Each item starts as a survey where its shape is
not obvious. The order below is the order to build in: the OTP application
work first, since the rest stands on an application that owns its processes.

*Every item below is built, and Gilbert closed M2 on 2026-09-27, with the
pre-M3 gate's questions answered (D479–D487). The pre-M3 gate's open items are
registrations to act on when a program shows them. None of them holds M3.*

- [x] **A supervision tree declared in Geng** (D436, `m2-otp-app.md` §OA8),
      with **dynamic children**: a supervisor Geng code adds a child to and
      removes one from, which is `DynamicSupervisor` in Elixir and a
      `simple_one_for_one` in Erlang. Starting a child under a supervisor is
      D368's one way a Geng task gets a life of its own, so it is inside that
      decision, not an exception to it. `big-experiment` partitioned 600k such
      children 16 ways (`beam-production.md` §1). *Built 2026-09-23
      (`m2-otp-app.md` §OA11, `corpus/interop/otp-tree`): `Beam.Supervisor`,
      servers named by their callbacks (`Beam.Server.spec`), workers by their
      task, nested and dynamic supervisors, and the application's tree named
      by `[application] supervisor`; a `restart_application` upgrade now
      restarts every server the tree owns.*
- [x] **`geng release`** (D437) and **the generated `.appup`** (D438).
      *Built 2026-09-23 (`m2-otp-app.md` §OA12): a release with ERTS, a
      tarball and a start script, all from `systools`; an earlier version in
      the directory gets an appup and relup, and `bin/<name> upgrade` installs
      the new one on a running node. `beam.py` upgrades a running deployment
      of `otp-tree` from 0.1.0 to 0.2.0 on every run.*
- [x] **Logging: a portable `Log` API whose BEAM row is OTP's `logger`.**
      Levels, a message and structured metadata, so a Geng program's lines
      join the crash and supervisor reports in one stream, under the
      release's handlers, levels and rotation; on JavaScript, a leveled line
      on standard error. General and not BEAM-specific, because every
      program logs; where it finally lives (`core`, P1, or a package of the
      standard collection) is M7's question (D439), so it is built as a
      package now. *Decided as D441 (`m2-beam-toptier.md` §TT1.6), with
      `setLevel` added; step 1 built 2026-09-23 (§TT1.7, `packages/log`,
      `interop/log`, `accept/log-lines`); step 2, `Log.withFields` over a
      per-fiber context in both schedulers, is next.* *The context decided
      2026-09-24 as D449 (`m2-beam-toptier.md` §TT20): string baggage, in
      `Task.Context`, inherited by spawned processes.* *Built 2026-09-24
      (`m2-beam-toptier.md` §TT21, `accept/task-context`, `interop/log`):
      `task_context` and `task_with_context` in both schedulers, `core`'s
      `Task.Context`, and `Log.withFields` over it.*
      *Found 2026-09-25 (§TT29.2): OTP's default handler drops every event
      in a domain other than `[otp, sasl]`, so no `[geng]` line had been
      written on a node with the default handler; `geng_rt:logger_geng/0`
      now lets `[geng]` through, from `geng_app` and `run_main`.*
- [x] **Application configuration**: reading the application environment
      (`sys.config`, `application:get_env`) from Geng, checked at the type the
      program asks for (`Inbound`), so a misconfigured release fails at the
      read with the key's name. BEAM-only. *Built 2026-09-23
      (`m2-beam-toptier.md` §TT3, `interop/app-config`): `Beam.Application`'s
      `getEnv` and `getEnvOf`.*
- [x] **A state machine**: `gen_statem` with Geng callbacks, as `Beam.Server`
      is `gen_server`'s — typed states and events, timeouts, postponement.
      `big-experiment` used one per job for admission. *Decided 2026-09-24
      as D450 (§TT20): one `handle` over every state, `withEnter`, one reply
      type, named timeouts by `String`.* *Built 2026-09-24
      (`m2-beam-toptier.md` §TT22, `interop/otp-state-machine`):
      `Beam.StateMachine` over `geng_statem`, started by
      `Supervisor.stateMachine`, and called through `Beam.Client` as a
      server is.*
- [x] **State migration across an upgrade** (`code_change`): a server's
      state carried from v1's type to v2's rather than lost to a restart,
      which `restart_application` (D438) cannot do. The hard one: v1's state
      is a Geng value of v1's representation, so v2 needs a typed way to read
      it (`Inbound` at v1's type, or a declared migration). A survey first,
      held against `upgrades.md`'s finding that data outlives code.
      *Surveyed 2026-09-25 (`m2-beam-toptier.md` §TT25, `bench/upgrade`):
      OTP's `load_module` upgrade takes a Geng application down at its first
      restart after the purge (a spec's local funs, a soft purge blind to
      funs, the supervisor's retained specs, D412's kept values); a
      specialization's counter name can mean another type in the next build;
      D401's check reads v1's state declared again in v2 except its `Dict`.
      Six questions for Gilbert in §TT25.7.* *Decided 2026-09-25 as
      D452–D457 (§TT26): state kept per server, decided at release time;
      `Server.withMigration`; workers and changed dynamic children restarted
      or stopped; specializations named by instance (first); meanwhile a
      `code_change` that says why.*
      *D457 and D456 built 2026-09-25 (§TT27); D452–D455 built the same
      day (§TT28, §TT29), with D458 amending D453 and D454: a spec carries
      `Migrate state`, and the upgrade keeps, migrates or restarts each
      server by whether the new build's check reads the old state.
      `bench/upgrade/release.sh` upgrades one deployment through four
      releases.*
      *D458 reviewed 2026-09-26 (§TT40): a migration runs only when the
      check fails, as built, and a change of meaning is a change of type
      (D466); its other three points accepted as built.*
- [x] **ETS**: a typed table — keys and values checked in and out as
      `Inbound`/`Outbound` do — with the access and ownership modes
      `big-experiment`'s hot data used (public, read-concurrent, owned by a
      supervised process). *Decided 2026-09-24 as D451 (§TT20): every read
      checked, named tables, ordered sets and `select` later.* *Built
      2026-09-24 (`m2-beam-toptier.md` §TT23, `interop/ets-table`):
      `Beam.Table`, a `set` table of `{Key, Value}` rows named as `Dict`'s
      operations are; a checked read costs nothing measurable over a believed
      one for a scalar or a record (§TT23.1), so there is no believed form.
      Ordered sets, match specs and `select` wait for a program that asks.*
- [x] **A test framework that runs on the BEAM**: today the ported suites run
      on node only (`harness/suites.py`), so nothing tests a `beam` program in
      its own runtime; and process-aware testing (a server under test, a
      message awaited) as ExUnit has it.
      *Surveyed 2026-09-25 (`m2-beam-toptier.md` §TT30, `bench/beam-test`):
      `core`, `test`, `compiler-common`, `url` and `diff` pass on the BEAM
      with their node counts, given `erlang` rows for `runThunkWith` and
      `url`'s two externs; a test that recurses without end takes the
      machine (54 GB, as ExUnit's would) unless it runs in a process with a
      heap limit (`core` 0.64 → 0.72 s for 806 tests); the escript runs `main`
      without the application's tree; a test cannot own a process or receive
      a message, and nothing times one out. Five questions for Gilbert in §TT30.6.*
      *Decided 2026-09-25 as D459–D463 (§TT31): the suites on the BEAM as a
      gate; a test's thunk in a process with a 256 MB heap limit; `geng test`,
      starting the application first; a test's own supervisor and mailbox;
      task tests with errors shown, deadlines, and results as they end.*
      *D459 and D460 built 2026-09-25 (§TT32): `core`, `test`,
      `compiler-common`, `url` and `diff` run on the BEAM in `suites.py` as
      `NAME-beam`, on `packages/test-runner-beam`, each test in a process
      with a 256 MB heap limit.* *D461 built the same day (§TT33, §TT34):
      `geng test` finds the modules exposing `tests`, writes the `main`, and
      on the BEAM starts an application with a tree before the first test;
      `suites.py`'s `geng-test` fixtures hold it.* *D462 and D463 built the
      same day (§TT35, §TT36): `test-tasks`' `Test.Task` (`await`,
      `awaitError`, `perform`, `within`), each result written as its test
      ends and every await under a 60 s deadline; on the BEAM each await's
      subtree has a supervisor of its own that `Test.Beam.start` starts
      under, and `Test.Beam.mailbox`/`receive` give a test a checked
      mailbox. The item is done.*
- [x] **A benchmark against Erlang, Elixir and Gleam**: the `grid` port timed
      beside the other three at the same load, and the costs Geng adds
      measured where they are paid (the checked boundary, the scheduler in the
      process dictionary, §BM19.1). *Measured 2026-09-23
      (`m2-beam-toptier.md` §TT10, `bench/languages`): Geng is 4.5–7.3×
      Erlang on all four workloads, Elixir its equal, Gleam 1.4–2.6×; for
      `fib` most of it is cross-module call chains and the rest D2's 32-bit
      wrap.*
- [x] **Geng's speed on the BEAM** (§TT10.2), from the benchmark: a Core
      inliner across modules, primitives emitted inline, local calls for a
      module's own functions, and the 32-bit wrap only where needed. To
      survey and build under D440, measured against `bench/languages`.
      *Step 1 built 2026-09-23 as D442 (`m2-beam-toptier.md` §TT11): the Core
      inliner and inline primitives; `fib` 7.16× → 1.45× Erlang, `map_sum`
      4.46× → 3.72×; `word_count` and `server_calls` unmoved. §TT12 measured join points
      as functions of their module, and local calls, and neither pays; the
      next step is §TT13: sample every workload, read the generated
      code beside Gleam's and Elixir's, and bring any design decision that
      is the cause to Gilbert (his direction, 2026-09-23). Geng should be at
      least competitive with Gleam. The tools are ready
      (`bench/languages/profile.sh`); `perf` needs
      `kernel.perf_event_paranoid` at 1 or lower.*
      *§TT13 carried out 2026-09-23 as §TT14. The benchmark had timed every
      run in one process whose heap made the Dict workloads mostly
      collection; timed in fresh processes, `map_sum` is 1.2–1.3× Erlang
      (1.55× Gleam), `word_count` 8.1× (1.7× Gleam), `server_calls` 4.7×
      (3.6× Gleam). The causes, measured one at a time: a constructor's
      record is a tuple around a map (2.2× on `map_sum`), `String.split`
      (22× `binary:split`), `Dict.update`'s two descents (1.6×), the tree
      against a hash map on `String` keys (2.1×), and a waiter process per
      `Beam.Client.call` (1.2 of 3.7 µs). **Waiting on Gilbert: §TT14.6's
      Q1 (flat tuples for a record-carrying constructor), Q2 (keep `Dict`
      ordered) and Q3 (the scheduler waits on `send_request`'s reply).**
      §TT14.7's `String.split` primitive and one-descent `update` are not
      decisions and come after.*
      *Gilbert took all three on 2026-09-24 (§TT15): D443 flat tuples, D444
      `Dict` stays ordered, D445 the scheduler waits on the reply. D445,
      D446 (`String.split`'s `erlang` row) and the one-descent `update` are
      built: `word_count` 8.1× → 3.7–3.9× (ahead of Gleam), `server_calls`
      4.7× → 3.0–3.3×. D443 is next.* *D443 built the same day (§TT15.5):
      `map_sum` 0.76–0.78× Erlang, ahead of Erlang and Gleam; `word_count`
      2.9–3.0×, ahead of Gleam. Left against Gleam (§TT15.6): `fib` 1.35×
      (D2's wrap) and `server_calls` 2.2× (the Task machinery around a call,
      to measure part by part next).*
      *Measured part by part 2026-09-24 (§TT16): the client adds about
      860 ns and 210 words to a call and the server 400 ns and 130 words,
      then collection on top. Six changes priced as patches to the build;
      five together take a Geng-to-Geng call from 2.6 to about 1.6 µs
      (1.9× Erlang): `geng_rt:run` stepping a task until its first wait
      without a scheduler (0.5 µs off every server call), an in-process
      answer delivered directly as JavaScript does, the emitted code of
      §TT14.7, the deadline's bookkeeping, and no write-back before a
      continuation that cannot kill. **Waiting on Gilbert: §TT16.6, D387's
      report of an extern answered twice (the `atomics` flag, 118 ns a
      call).** The rest is §TT16.5's build list, then §BM19.1.*
      *Gilbert took (b) the same day, D447 (§TT17): the scheduler reports a
      second answer by the token of the wait its process last finished.
      Built with §TT16.5's runtime items (the fast path in `run/2`, direct
      delivery, no write-back before a program's continuation, the deadline
      fold): `server_calls` 2.9–3.0× → 1.96× Erlang (Gleam 1.31×). Next:
      §TT14.7's emitted-code items, then §BM19.1 against what is left.*
      *§TT14.7's items built the same day as three folds in the Core inliner
      (§TT18): a `let`-bound partial application applied at once is the one
      saturated call (every `x |> f a`), a field of a record written out is
      that field, and a lambda applied at once is its body. Faster and
      smaller with collection held off; with the default heap the client's
      heap settles lower two runs in five (§TT18.1), which is D448's to
      answer: take allocation down (§BM19.1), with a per-server heap option,
      and no larger default.*
      *`Beam.Table` (§TT23.1) gives the same list a second number: a
      `Table.get` costs about 200 ns over a task step, against `ets:lookup`'s
      20, and none of it is the check; it is the task an extern call builds
      (the `Succeed` and `Fail` closures, the binding, the `Task.map` over
      the answer), which every `erlang` row pays.*
      *Allocation off the call path, 2026-09-24 (§TT24): an extern is a node
      whose `Succeed` and `Fail` a tree of one makes itself, the answer slot
      is kept rather than rewritten, the request map erased when it empties,
      and `geng_server` finds its callback once. A client call 120 → 102
      words, a server call 129–133 → 93–95 ns; with the default heap Geng →
      Geng 1.72–1.75 → 1.42–1.49 µs, and `server_calls` 1.90× → 1.62–1.75×
      Erlang (Gleam 1.27×). `Task.map` as a node was priced at six words and
      not built: it needs a primitive of its own. What is left is the Task
      representation's own nodes and closures, which nothing measured asks
      to change.*
      *D470 took `server_calls` to 1.55–1.58× (§TT43). The exit test is
      **D473** (Gilbert, 2026-09-26): every workload within 1.1× of Gleam,
      with D2's wrap kept. Surveyed 2026-09-26 (`m2-beam-toptier.md` §TT44):
      range checks and a local range analysis take `fib` from 1.49× to
      0.98–1.05× Erlang (Gleam 1.09–1.17×); a declared direct form, declared
      in the row's Erlang with no syntax or wire change, takes
      `server_calls` to 1.06–1.12× Gleam. Four questions for Gilbert in
      §TT44.4.*
      *Built 2026-09-26 as D474–D477 (§TT45–§TT47): D478's measure, the median
      of six runs of Geng ÷ Gleam, is `fib` 0.864, `map_sum` 0.933,
      `word_count` 0.617 and `server_calls` 1.078, every one within D473's
      1.10. Closed.*
- [x] **What the console shows**: process labels (`proc_lib:set_label`) so
      observer names Geng's processes, and a way to read a Geng term and a
      mangled module name (`app@Grid@Store`) in the Erlang shell, since there
      is no Geng REPL (D410). *Built 2026-09-23 (`m2-beam-toptier.md` §TT8):
      labels on every Geng process a tree starts, and the runtime's `geng`
      module (`name`, `module`, `modules`).*
- [x] **One build across nodes, checked** (D371, §BM7): two nodes exchanging
      closures must run the same build, and nothing checks it; a build
      identity compared when nodes meet. *Built 2026-09-23 (§TT9,
      `interop/build-check`): `geng_build` in every `.app`, and `geng_nodes`
      logging an error when a connecting node runs another build.*
- [x] **`terminate`, reviewed once D436's supervision trees are built**
      (Gilbert, 2026-09-23). D431 held it because a stopped server's leak was
      mostly the runtime's, which D430 fixed; with trees that own their
      servers, what a server has to release when its application stops is
      the question to review. A deferred reply and a link stay held under
      D431. *Reviewed 2026-09-26 (`m2-beam-toptier.md` §TT38,
      `interop/probe-app-stop`): at an application's stop the BEAM takes
      everything a server holds, an unlinked process a row started included,
      since it shares the application's group leader; what is lost is work on
      the way out, which a worker's `Task.finally` does and a server or a state
      machine has no place for — a buffering server lost 5 of 25 writes, on
      the path SIGTERM, `main`'s end and an upgrade's restart all take.
      §TT38.5's two questions for Gilbert: a `withRelease` for servers and
      machines (leaning yes), and whether it is told why (leaning no).*
      *Built 2026-09-26 as **D464** and **D465** (§TT39,
      `interop/server-release`): `withRelease` for servers and state machines
      and an exposed `release` for a module-based server, run at every stop
      but a kill, within the child's shutdown time, and not told why.*
- [x] **The M2 items that were waiting for a program**: the scheduler's
      state in the process dictionary (§BM19.1), the uncached runtime `erlc`
      (§BM24.4), and the outward walk's holes (§EI25.3), each closed or
      decided rather than left.
      *§BM19.1 surveyed 2026-09-26 with a task's sequential parts as Erlang
      calls beside it (`m2-beam-toptier.md` §TT41, §TT42): four questions
      for Gilbert in §TT42.4 — build the deadline fix, close §BM19.1, leave
      the task representation, give externs a direct form.*
      *Answered and built 2026-09-26 as D467–D470 (§TT43): §BM19.1 is closed;
      §BM24.4 is closed as decided, D471 (§TT43.4), and §EI25.3, D472
      (§TT43.5).*

### Pre-M3 gate — looked at again before M3 starts

Opened 2026-09-21. Questions tabled on purpose, to be decided before the native
backend's work begins rather than inside it.

- [x] **Mutual tail recursion has no depth guarantee on JavaScript.** A local
      `isEven`/`isOdd` pair is unbounded on the BEAM since D397 (`m2-beam.md`
      §BM28), where every call between members is a tail call — ten million
      deep in constant stack — and overflows node 22's stack between 5,000 and
      10,000 on JavaScript, where `Core.Pass.TailCall` loops only
      self-recursion. Measured 2026-09-21. It is accepted today as the same
      limit stock Gren has (`warts.md` §3, D331's resource-limit rule), and
      M3 meets it too: `warts.md` N4 says native mutual tail calls need D14's
      trampoline. **The cheaper candidate**, not decided: a Core pass that
      rewrites a local group whose calls between members are all in tail
      position into one self-recursive function over a member index — D397's
      BEAM shape, one level up — so `TailCall` makes it a loop on every
      backend, C included. It would not reach non-tail mutual recursion or
      top-level groups. To decide with a survey: how often the shape occurs in
      the corpus, `core` and the suites, and what the rewrite costs per
      backend. *Tabled by Gilbert 2026-09-21 for this gate.*
      *Surveyed 2026-09-26 (`pre-m3-tail.md`): nothing in 679 modules goes
      deep through a mutual tail call. Seven local groups are all-tail, four of
      them `let-rec-groups`' and three state machines over command-line tokens
      or a test name, two of those with members of different signatures. One
      top-level group is, at depth 1. The rewrite, written by hand, is 1.7 to
      10.8× faster on both backends, and a sum type for different signatures
      is still faster than today; the BEAM's D397 builds a closure per call
      between members of two arguments (26.31 s against 2.58). §MT4.1 asks
      Gilbert three questions: build the pass for both forms, D397's closure,
      and D331's floor for the shape.*
      *Answered and built 2026-09-26 (§MT5): D479 is `Core.Pass.Mutual`, both
      forms; D481's floor is a million deep, held by `accept/mutual-tail-deep`;
      D480 registers D397's closure, below.*
- [ ] **D397 builds a closure per call between members of more than one
      argument on the BEAM** (D480, `pre-m3-tail.md` §MT3, §MT5). A member
      takes one argument at the head of the group's `fun`, so a member of two
      returns a closure over the first: 26.31 s against 2.58 for a thousand
      million calls. D479's groups no longer reach D397's dispatch; the groups
      left have a call that is not a tail call, or a member used as a value.
      The fix, when a program shows it, is a dispatch that takes every argument
      of the widest member, since Erlang is untyped.
- [ ] **A top-level group of tail calls goes deep in a real program, and
      overflows on JavaScript** (found 2026-11-22, in puritty's code review
      work: puritty `docs/code-review/README.md` VPN1). puritty's VT parser,
      `ground`, `printAscii`, `printUnicode`, `escape` and the rest back
      through `resume`, is a top-level all-tail group that recurses once a
      row of text: one `Vt.feed` of about 30 KB (3,000 rows) overflows node's
      stack, and the same input runs natively in 12 ms. `Core.Pass.Mutual`
      takes local groups only (D479), and §MT4.1's survey found one top-level
      all-tail group in 679 modules, at depth 1; this is a deep one.
      Gilbert's choice: puritty's parser keeps its shape (its native costs
      are measured, `vt-core.md` §VC13, §VC17), since puritty runs natively
      and only its unit suites run the core on node, feeding large inputs in
      pieces. For whoever extends D479: a top-level group is the case to take
      next, and this one is a test for it.
- [x] **A local recursive group's recorded types can be more general than its
      body** (found 2026-09-26, `pre-m3-tail.md` §MT5, §MT6). In
      `accept/mutual-tail-deep`'s `words`, the frontend records `inWord` as
      `forall number1 number2. (Int, Int, number1, number2 -> Int)`, where its
      body resolves `max` at `Int` and passes the result to `inSpace`, recorded
      `(Int, Int, Int -> Int)`; stock's checker refuses a `Float` there, so the
      checker knows `Int` and only the Core type is loose. In `let-rec-groups`'
      `cycle` the members disagree with each other (`a` three witnesses, `b`
      one). Harmless on JavaScript and the BEAM, which erase types; wrong for
      M3, where `Low` takes a value's layout from its Core type. Gilbert wants
      it fixed; §MT6 traces the cause.
      *Fixed 2026-09-26 as D482 (§MT6): `recDefsHelp` introduced each member's
      variables in the next member's pattern `let` rather than the group's,
      stock's and Elm's code alike, and it is the cause of compiler#389 too.
      `accept/let-rec-generalize` holds it.*
- [x] **What M2 learned, asked of JavaScript** (`pre-m3-js.md`, surveyed
      2026-09-26 at Gilbert's question). `bench/js-languages` puts
      `bench/languages`' workloads on node beside stock Gren and plain
      JavaScript: `fib` even with stock, `map_sum` ahead (0.84×), `split` 3.4×
      and `word_count` 1.4× behind. D442's inliner, built for the BEAM, leaves
      a `let` in expression position that the JS backend emits as an
      immediately-invoked function: 7,988 in the compiler's front end against
      621 without it, a bundle 36% larger, and `geng fmt --check` 17% slower
      (4.9 s against 4.2). D446's `split` and D443's flat constructors transfer
      as they stand; `_Str_cmp`'s regex is §T13's trade and stays. §JS6 asks
      Gilbert four questions: float nested `let`s after `Inline`, a `js` row
      for `split`, flat constructors on JavaScript, and `emit` answering
      `closed` there.
      *All four taken and built 2026-09-26 as D483–D486 (§JS7–§JS10):
      `Core.Pass.Float` and three more fixes to what the inliner leaves (the
      formatter 5.0 → 4.66 s, 7,988 → 2,596 functions called in place),
      `split`'s `js` row held by `accept/string-split-astral` (3.4× → 1.55×
      stock), flat constructors (`map_sum` 0.84× → 0.75× stock), and `emit`
      answering `'closed'` held by `accept/time-every-closed-source`.*
- [x] **The inliner still costs JavaScript 12% on the formatter**
      (`pre-m3-js.md` §JS7). With D483, `geng fmt --check` over 1.3 MB is
      4.63–4.69 s and the same build without `inline` 4.14–4.17. A bisect
      over the 1,462 candidates found no one of them responsible (every
      halving below 99 fell inside the noise), a limit of 2 nodes costs
      nothing and 3 costs 150 ms, and four times the input keeps the gap. The
      micro-benchmarks gain from it (`fib` 19 → 15 ms, `map_sum` 66 → 59). For
      Gilbert: keep it on JavaScript as it is, run it there only at a smaller
      size, or leave it to the BEAM. Measured 2026-09-26.
      *Decided by Gilbert 2026-09-27 and built as D487 (§JS12): `inline` is
      not among JavaScript's default passes; the BEAM keeps it. The formatter
      is 4.17–4.19 s against 4.58–4.66 with it. `fib` pays: 1.4× stock, where
      it was even. To look at again only with better benchmarks than four
      micro-workloads and one program.*
- [ ] **`fib` on JavaScript is 1.4× stock without the inliner** (`pre-m3-js.md`
      §JS12): 19.1–19.3 ms a round against stock's 13.2–13.8. Why has not
      been measured. Registered 2026-09-27.
- [ ] **A `core` extern's result is checked like any other** (`pre-m3-js.md`
      §JS8). `split`'s `js` row answers through `_Extern_Array` and
      `_Extern_String`, a copy and an `isWellFormed` per piece: 2.4 ms of
      8.6 over 200,000 pieces, where stock is 5.5. Whether `core`'s own rows
      are believed is F3's rule, not D484's. Registered 2026-09-26.
- [x] **No gate runs `--optimize`** (`pre-m3-js.md` §JS9). D485 broke four
      cases under it (`Map.!` on a field the program never writes), and only
      a hand run found it; `run.py --optimize` is 211 passing and 2 skipped
      with the fix. A gate, or a target in `run.py`, would hold it.
      Registered 2026-09-26.
      *Decided 2026-10-10 as D659 (`m3-sweep.md` §SW32.2): it is a gate. Not
      built.* *Built 2026-10-17 (`m3-closeout.md` §CL11): the `optimize`
      gate, the accept cases on `geng-hs`, `geng-beam` and `geng-c`.*

### M3 — the native survey

Opened 2026-09-27, the day M2 closed. `docs/m3-native.md` is the survey,
§NA1–§NA14 measured and §NA15 the questions for Gilbert.

- [x] **§NA15's ten questions** — where the backend lives, monomorphizing by
      shape, `{}` for undetermined variables, `keepName`, amending D18/P7,
      Boehm's configuration, D19's thread, C's flags, the toolchain, and the
      order of the executable, `os` and the embedding ABI. Surveyed
      2026-09-27; nothing is built until they are answered.
      *Questions 6, 7 and 8 answered by Gilbert 2026-09-27 with the leanings:
      D488 (Boehm's configuration), D489 (D19 as a thread with a guarded
      stack, exit 1), D490 (the rules for emitted C) — §NA17. The other seven
      the same day, also with the leanings: D491–D497. §NA16's steps are the
      plan.*
- [x] **Core records two flexible variables with one name** (§NA3). A `let`
      of `{ a = Nothing, b = Nothing }` is `{ a : Maybe a, b : Maybe a }` in
      Core where the checker has `a` and `a1`: `keepName` in `Type/Type.hs`
      keeps a flexible variable's hint as it rightly keeps a rigid one's.
      Three programs of 175 show it (`accept/core-crypto`, `gren-format`, the
      front end). Harmless on JavaScript and the BEAM; a wrong layout under
      monomorphization. Found 2026-09-27.
      *Fixed 2026-09-27 by D494 (§NA18): a flexible variable is renamed on a
      clash. It was also why three lines of `core`'s tests type-checked: an
      undetermined variable took a numeric one's default through the shared
      name (`reject/ambiguous-beside-a-number`).*
- [x] **D18, `portable-core.md` P7 and `concurrency-native.md` §N7.4 are out
      of date** (§NA7). Since `race`, `Process.sleep`, `Time.every` and
      cancellation that waits, the portable corpus needs §E18's scheduler
      with a timer heap on native: five cases fail under P7's sequential
      interpretation and two sleep through waits they should cancel. To be
      amended when §NA15's fifth question is answered.
      *Amended 2026-09-27 by D495 in DESIGN.md's D18, P7 and §N7.4.*
- [x] **§NA16 step 2: `Core.Pass.Mono`**, shape-keyed, `{}` for what nothing
      determines, pinned by `core-golden.py`, with a strict flag.
      *Built 2026-09-27 (§NA19, D498): native's default passes; `run.py`'s
      `geng-hs-mono` runs the corpus through it on node with
      `GENG_MONO_STRICT=1`, `core-golden.py`'s `mono/` pins it, and
      `accept/mono-shapes` holds a copy per shape with its types. The suites
      pass through it (31 of 31), and the front end is 1.14× its bindings and
      1.057× its bundle, and still compiles itself byte for byte.*
- [x] **§NA16 step 3: the native target**, to the passed stage, and the C
      toolchain in `devbox.json`.
      *Built 2026-09-27 (§NA20, D499, D500): `os` is a runtime the compiler
      builds, `core`'s ten host externs have `c` rows, and `run.py`'s `geng-c`
      builds 118 accept cases for native and reads each stage back in Geng,
      with the three §NA4 named refused at the gate for want of rows.
      clang, gcc and Boehm come from OTP's nixpkgs revision.*
- [ ] **nixpkgs' wrapper adds `-fwrapv` and more to every C compile** (§NA20).
      It turns off UBSan's overflow check and makes devbox's builds differ from
      any other compiler's. Step 5's compiles set `NIX_HARDENING_ENABLE=""`;
      whether a released build wants any of the wrapper's hardening waits for
      a program to measure.
- [x] **§NA16 step 4: `packages/c-backend`**, `Low` ported and widened, the
      printer, the spike's programs through it and the spike deleted.
      *Built 2026-09-27 (§NA21, D501–D504): 118 of 118 native cases print as C
      and type-check under `run.py`'s `geng-c`; `harness/native.py` runs the
      seven programs and two more under clang, gcc and UBSan.*
- [x] **`Low` calls a closure at the arity its type says** (§NA19). After
      monomorphization, as before it, polymorphic code can call a closure
      with fewer arguments than the closure takes (`apR` at `b = String ->
      Int` calls with one and is handed one that takes two, C3's collapse), or
      more. The C backend needs an apply for an unknown closure that handles
      either, as OCaml's `caml_applyN` does. §NA16 step 4's.
      *Built 2026-09-27 as D502 (§NA21): an apply per call signature, and a
      function makes its own partial applications; `harness/native/apply-arity`
      holds it.*
- [x] **A generalizing `let` of a value is built once per copy** (§NA19).
      Pure, so only a cost, and `Debug.log` inside one prints once per copy.
      Not measured; revisit if a program shows it.
      *Recorded 2026-10-17 (`m3-closeout.md` §CL10): `accept/let-generalized-log`,
      whose `divergence.txt` holds the second line for `geng-hs-mono`, `geng-c`
      and `geng-c-gc` by a new `# stderr:` header.*
      *2026-12-24: not only a cost. A right side that writes in place writes
      once for each copy. A record of a `Builder.pushLast` and a `Nothing` was
      pushed twice, because a field read asked for a `{}` copy of its own
      (`m3-sweep.md` §SW47). Dgmk123 fixes that shape: a field read whose
      field has no open variable takes another use's copy. A value used at
      two determined shapes, or whole or by such a field while a variable is
      open, is still built for each. The census in
      §SW47 found three such values in the corpus, all pure, and none in a
      standard module. Open.*
      *Closed 2026-12-24 by Dgmk124 (`m3-sweep.md` §SW48): a value whose
      right side may write in place or call `Debug.log` has one type, so it
      has one copy and runs once. A value that only computes may still be
      built once per copy, which is a cost and nothing a program can see.
      `let-generalized-log`'s divergence is gone.*
- [x] **`Mono.shapeOf` and `Low`'s layout are one rule in two places**
      (D498). `Mono.provided` makes `String`, `Task`, `Source`, `Process.Id`
      and the transients pointers; if the native runtime makes `Process.Id` an
      integer, or `Low` unboxes a one-field datatype, `shapeOf` moves with it.
      To be settled as `Low` is ported (§NA16 step 4).
      *Settled 2026-09-27 (§NA21, D501): `Geng.C.Low.shapeOf` is
      `Mono.shapeOf` and `provided` line for line, and the corpus holds the two
      together — a disagreement calls a `$P` copy with a scalar, and `geng-c`'s
      type check refuses the C. A change to either moves both.*
- [x] **Seven primitives are called at more than one C signature** (§NA21):
      `arr_get`, `arr_set`, `tr_get`, `tr_set`, `tr_push` by element shape,
      `str_foldl` by accumulator, `task_succeed` by value. Step 5's kernel
      names them by shape; every other primitive has one signature in the
      corpus.
      *Decided 2026-09-27 as D505 (§NA21): a name per shape, `static inline`.
      Built 2026-09-27 (§NA22): no primitive is called at two signatures.*
- [x] **C evaluates a call's arguments in an unspecified order** (§NA21).
      `Geng.C.Print` writes a nested call as an argument, so two arguments
      that log or crash may do it in a different order from JavaScript and the
      BEAM. To be settled before step 6 runs the logging cases: hoist every
      call that is not pure into a temporary, or show none is reached.
      *Decided 2026-09-27 as D506 (§NA21): every argument that is a call is
      hoisted, so arguments run left to right. Built 2026-09-27 (§NA22).*
- [ ] **D483's `|>` rewrite does not fire on native** (§NA21). `Inline.pipe`
      matches `Basics.apR` by name and `mono` has renamed it `apR$kPP`, so a
      pipeline is the general inlining of a copy, which D483 measured at a
      tenth of the formatter's time on node. Match the copy's name too;
      measure with step 8's benchmark.
      *Measured 2026-09-28 (§NA32.5): no `apR` or `apL` call survives in the
      C of either benchmark, the backend's own source included; what the rule
      would save natively is compile time.*
- [x] **`Terminal.Native`**: `geng make` of a native application stops at the
      passed stage (§NA20, §NA21). The driver that runs `packages/c-backend`
      and the C compiler inside the build carries the kernel, so step 5's.
      *Moved to step 6 by D508.* *Built 2026-09-27 (§NA25): `geng make` makes the
      executable, and `geng-c` runs it.*
- [x] **`geng run` of a native application** (§NA25): `Terminal.Run` runs the
      output with node or as an escript; a native build's is an executable.
      *Built 2026-09-28 (§NA28, D510): the make at `-O0`, then the executable.*
- [x] **§NA16 step 8: the benchmark, and the backend compiling itself.**
      *Built 2026-09-28 (§NA32): `bench/native-languages/` (Geng native,
      node and BEAM against C and Go) and `bench/native-self/`, the C backend
      compiling its own passed stage natively and on node to the same 11.5 MB
      of C, 1.6× node's time as built. Its source found two defects, fixed:
      the inliner's substituted names now keep D503's concrete side
      (`accept/accessor-through-shape-copy`), and `Terminal.Native` asks
      `Print.Output.noEntry` rather than searching the C for a string.*
- [x] **Boehm's heap and interior pointers** (§NA32.4, §NA32.7 questions 1
      and 2): 75–80% of the allocation-heavy programs' time is Boehm. A
      free-space divisor of 1 is 1.3–1.6×; interior pointers off, with
      displacements below 4 KB registered, 5–30% quicker and 26–39% less
      allocated. Gilbert to decide; the premise of turning interior pointers
      off has no test yet.
      *Question 1 built 2026-09-28 as D520 (§NA35): a free-space divisor of
      1, and the self-compile is 1.1× node where it was 1.7×. Question 2 is
      answered (off, with the premise tested) and is to be built.*
      *Question 2 built 2026-09-28 as D521 (§NA36): off, a view holds its
      block, and `geng-c-gc` runs the corpus with a collection every
      thousand allocations. The premise failed as §NA32.4 left it: a
      `String` or `Bytes` slice deep into a dropped value lost its bytes.*
- [x] **Flat constructors in `Low`** (§NA32.5, §NA32.7 question 3): D443's
      rule natively, a `Dict` node one allocation where it is two. Leaning
      yes; Gilbert to decide.
      *Built 2026-09-28 as D522 and D523 (§NA37): flat constructors, locals
      that stand for their record rather than allocating it, and structs
      packed. `map_sum` is 1.2× node where it was 4.5×, `word_count` 1.1×
      (gcc ahead of node), and the self-compile is level with node.*
- [ ] **Reference counting with reuse analysis natively** (§NA32.5, §NA32.7
      question 4; `DESIGN.md` §4.3c, `core.md` C7, `concurrency-native.md`
      §N4): the answer to the `Dict` rows that tuning Boehm is not. A survey,
      after M3; reopens D5.
      *Widened 2026-09-29 by D525 (§NA38): one survey with three arms,
      reference counting with reuse, D518's transient and a nursery of our
      own in front of Boehm (mostly copying, Boehm as the old generation),
      measured over `map_sum`, `word_count`, the self-compile, `geng fmt` and
      programs added for patterns those lack.*
      *Surveyed 2026-10-01 in `m3-memory.md`: memory management is 51–84%
      of every native program's time (an inline bump arena takes the
      self-compile from 2.81 s to 0.46, `geng fmt` from 3.57 to 0.93); by
      hand over `Dict`, reference counting ties the other arms on `map_sum`,
      loses to the transient on a large live `Dict`, and leads only where
      every version is kept. Five questions for Gilbert (§MM9), leaning: a
      nursery prototype first, the transient second, reference counting not
      taken.*
      *Decided 2026-10-01 as D554–D558 (§MM10): reference counting with reuse
      is not taken (D557), and the item is closed as measured. A nursery
      prototype is first (D554), its objects saying their layouts in a header
      word (D555); the transient's survey comes after it (D556).*
- [x] **A nursery in front of Boehm** (`m3-memory.md` §MM9.1, D554, D555):
      a prototype, measured on §MM2's seven programs before anything is
      decided about keeping it. Four steps: a header word on every object,
      measured alone; the nursery behind `geng_alloc`, Boehm as the old
      generation, the stack scanned conservatively and pinning, the barrier at
      §MM7's writes, large objects old, and `geng-c-gc` forcing minor
      collections; the seven programs again; then D518's survey over it
      (D556).
      *Step 1 built 2026-10-01 as D559 and D560 (§MM11): every allocation
      hands `geng_alloc` its header word, built in C from `offsetof`, and
      `geng-c-gc` allocates by it, Boehm's typed allocation, so a header
      that leaves out a pointer fails the corpus. Stored before every Boehm
      object it cost 10–60% (`undo` +60%, `cache` +28%: a 32-byte `Dict`
      node moves to Boehm's 48-byte class), so Boehm's objects do not store
      it (D560); the nursery stores it for its own and promotes without it.*
      *Steps 2 and 3 built 2026-10-02 as D561 and D562 (§MM12): the nursery
      in `geng.c`, inline bump in 32 KB chunks, conservative roots pinning,
      survivors copied into Boehm, `ANY` objects and large ones old, the
      barrier on transient writes; `geng-c-gc` collects it every 250
      allocations and checks every pointer it follows. Native ahead of node
      on all seven programs: the self-compile 2.80 s → 0.79 (node 2.32),
      `geng fmt` 3.56 → 1.30 (node 4.19); `undo` 1.06 → 1.48. Whether to keep
      it is §MM12.1's question 1, open.*
      *Kept 2026-10-02 as D563 (`m3-memory.md`); ticked 2026-10-20, found
      still open in the document pass (`m3-closeout.md` §CL31).*
- [x] **An `ANY` object and a young object that point at each other are never
      freed** (`m3-memory.md` §MM12): the `ANY` object pins the young one,
      whose chunk Boehm sees as a root. Precise layouts for the scheduler's
      structs, so they can be young and copied, would remove it. Not measured
      in any program; §MM12.1 question 3.
      *Measured 2026-10-02 (§MM13): a reader parked on an abandoned `Source`
      whose continuation holds the source leaks it, about 4 KB a reader;
      `bench/memory`'s `CycleKept`, 200,000 of them, takes 2.05 s and 777 MB
      where Boehm alone took 0.29 s and 11 MB (node 0.17 s, 58 MB). A program
      heavy in tasks is slower too (`CycleFree`, no cycle: 0.29 s → 0.45).
      Leaning (§MM13.1): precise, young scheduler and row structs with the
      barrier on their stores, next.*
      *Decided 2026-10-02 as D565 and D566 (§MM13.2): precise, young
      scheduler and row structs with the barrier on their stores, and
      `CycleKept` as a corpus case bounded in memory.*
      *Built 2026-10-02 (§MM14): no object in the tree is `ANY`; the
      scheduler's and the rows' structs say their pointers (a `LAYOUT` table
      marks a slot), its lists are `geng_array`s (of slots where they hold
      values), and every store into one that may be old passes the barrier.
      `accept/source-abandoned-readers` bounds its peak memory at 150 MB
      (`case.json`'s new `peak-resident-mb`): `geng-c` 403 MB before, 13
      after. The BEAM keeps every parked process (583 MB), recorded with a
      bound of its own.*
- [ ] **The BEAM keeps every abandoned reader, and every closed source**
      (`m3-memory.md` §MM15): a source is an Erlang process that ends only
      with its root, closed or not, and a parked reader is an entry in the
      root's dictionary, so neither is ever unreachable to the BEAM. An
      abandoned reader is 5.4 KB of RSS, 2,696 B of it the source's process
      and 580–646 B the entry; 100,000 sources made and closed keep
      100,001 processes and 280 MB. Remedies surveyed: a closed, drained
      source ends; a pass of the scheduler's own that marks from the live
      entries, with a refc-binary tag on each source as its escape test (its
      count is the number of heaps, queues and tables that hold it); a
      hibernated source is about 1,020 B. §MM15.1's three questions, open.
      *Decided and built 2026-10-02 as D567 (§MM15.2, §MM16): a closed source
      cannot end by itself, since a read may be on its way to it, so the pass
      frees closed sources too. Sources are tagged and registered, a reader
      parks as `{reading, Pid}`, and a pass every hundred sources or more
      (doubling with what it leaves, a budget of 256 words a source) ends
      what it does not reach. `accept/source-closed-freed`: 350–360 MB to
      81–86 on `geng-beam`; `source-abandoned-readers`: 572–583 MB to
      114–119, under the case's own 150, and its record is gone. Left: a
      source's pid on another node, readers with release frames, sources a
      `Task.parallel` child made.*
- [x] **A tree's sources outlived it on the BEAM** (`m3-memory.md` §MM16's
      third limit): a tree's registry went with it, so a `Task.parallel`
      child's sources and every `Beam.Server` callback's lived until the root
      ended. *Built 2026-10-02 as D569 (§MM18): the tree's end frees what its
      outcome does not hold, and a child hands its parent the rest.
      `interop/server-sources-freed`: 10,000 calls left 10,000 sources, now
      0; `accept/source-parallel-children-freed`: 670–674 MB to 119–121 on
      `geng-beam`. The escape test now counts references, not heaps.*
- [x] **The pass cannot see another node** (`m3-memory.md` §MM17): a source
      whose only holder outside its tree is on another node is freed, and a
      listener fed from there stops (measured, `beam_remote.erl`). Gilbert
      chose doors (D570). *The handle's built 2026-10-03 (§MM19): a source a
      handle is made for is kept, Example A 0 events after the pass to 15.*
      *`Outbound`'s door built 2026-10-04 as D572 (§MM22), the node's edge
      Gilbert chose from §MM21: `send`, `call` and `cast` to a pid on another
      node walk the value, closures included, and mark each source in it.
      `interop/process-remote`'s source sent to the peer: nothing arrived,
      now three events, by `send` and by `cast`. Left, and documented: Erlang
      code on this node that relays a source it was sent to another node
      (`m3-outbound-door-choice.md` Example C), for the BEAM's release notes
      (below, M7).*
- [x] **`Beam.Process.sendAfter` to a pid on another node crashes**
      (`m3-memory.md` §MM22): `erlang:send_after/3` takes only a pid of this
      node or a name, and answers `badarg` for any other (OTP 27.3.4.17), so
      the extern crashes the tree where `send` to the same pid works. Found
      while placing D572's door; no corpus case sends after a delay to
      another node. Fixing it is a timer of the extern's own that sends when
      it fires, with `cancelTimer` cancelling that; or the documentation
      saying so. *Fixed 2026-10-04 as D573 (`m2-interop.md` §EI29), the
      timer of the extern's own, Gilbert's rule being that a crash is worse
      than anything else: `interop/process-remote`'s `tellLater` crashed with
      `badarg` and now delivers, and its cancelled one delivers nothing.*
- [x] **The escaped table's owner is unsupervised and unguarded**
      (`m3-memory.md` §MM19): a bare `spawn` the first handle starts, which
      no OTP tree accounts for, and a kill of it drops every row, so the next
      pass frees escaped sources whose handles are held and their emits are
      lost silently. Found by `interop/probe-server-stop`, whose driver killed
      it. *Fixed 2026-10-03 as D571 (§MM20): there is no table and no owner;
      the handle sends the source a copy of its tag, the source marks itself
      escaped, and the pass asks for the mark. A handle 0.22–0.38 µs, where
      the row cost 0.37–0.62.*
- [x] **A bracketed abandoned reader is kept on the BEAM** (§MM17): its
      `Process.Id` is an uncounted reference that may be in a table, and a
      kill must still run its handler. 5.4 KB each; no program we have makes
      one. Leaning: leave. Open.
      *Doors measured 2026-10-04 (§MM23): a walk at every door costs about
      the copy the door makes (+75% on a `Table.set` loop) and is ruled out;
      a counted `Id`, a 66-byte tag the BEAM counts, costs a `Process.spawn`
      0.2 µs and nothing at any door, and takes 100,000 abandoned bracketed
      readers from 7.4 s and 688–765 MB to 1.45 s and 118–130 MB. Leaning: the
      counted `Id`; Gilbert's to decide (§MM23.1).*
      *Fixed 2026-10-04 as D574 (§MM24): Gilbert took the counted `Id`.*
- [ ] **Hibernating an idle source on the BEAM** (D568, `m3-memory.md`
      §MM15): 2,824 B to 1,016–1,048 a source process; what waking costs an
      event was not measured. Not now: since D567 it would shrink only the
      sources a program really holds.
- [ ] **Pretenuring for programs that keep what they make** (§MM12): `undo`
      copies every version once, 1.06 s → 1.48 with the nursery. A site whose
      objects mostly survive could allocate them old. §MM12.1 question 2:
      nothing now (Gilbert, 2026-10-02).
- [ ] **Parallel marking** (§NA38.1): `GC_MARKERS=4` takes `MapSum` from
      1.80 s to 1.51 s wall (node 1.46), at 1.97 s of CPU where it was 1.74;
      as built Boehm marks on one thread. Could be set in `geng_main` as D520
      set the divisor. `word_count` and the self-compile not measured; not
      decided.
      *`geng fmt` natively (`m3-os.md` §OS21), 2026-09-30: 3.71 s wall one
      marker, 3.29 s with four, at 3.95 s of CPU where it was 3.57.*
      *Over D525's seven programs (`m3-memory.md` §MM3), 2026-10-01: four
      markers take the self-compile from 2.81 s to 1.92 (node 2.33), `cache`
      from 4.06 to 3.20, and make `undo` slower (1.05 to 1.22). Leaning (§MM9
      question 5): not now, since a nursery takes most marking away.*
      *D558 (`m3-memory.md` §MM10), 2026-10-01: not now; revisited over the
      nursery prototype, whose minor collections leave Boehm less to mark.*
- [x] **`interop/otp-state-machine`'s timer line fails under load.** "a
      named timeout beat while armed" read `false` in `beam` twice on
      2026-09-28, each time with all ten gates running at once (D520's run and
      D522's), and passed with `beam` alone both times. The case times a
      named timeout against a wait, and the full gate load stretches the
      wait. Not looked at: the fix is a margin the case can give, or a wait
      for an event rather than a time.
      *2026-09-30, D537–D541's run: it failed again under all ten gates, and
      beside it `interop/probe-app-stop`, whose "busy's callers" row read
      `slow <<"slow done">>, quick <<"quick done">>` where `{exit,shutdown}`
      was expected, the callers having finished before the stop reached them.
      Neither case reads `Bytes` or `os`.*
      *2026-10-04, D577's run: both failed again under the ten gates, the
      same rows, and passed with `beam` alone (695 s).*
      *2026-10-07, D607's run: `otp-state-machine` alone failed again under
      the ten gates, the same row, and passed with `beam` alone (715 s).*
      *Fixed 2026-10-09: each case waits for an event where it waited a
      time. `otp-state-machine`'s driver arms the beat and polls `stats`
      until it has beaten three times, for up to 10 s, where it slept 150 ms
      for three 20 ms timers re-armed one after another. `probe-app-stop`'s
      `Slow` holds its bracket for a minute, which only the stop ends, where
      300 ms could run out before a loaded machine reached the stop; its
      driver waits for the "busy acquired" note before making the quick
      call, and for that call to wait in `busy`'s mailbox before stopping,
      where it slept 50 and 20 ms. The rows they print are unchanged. The
      drivers' other sleeps, such as the 50 ms before `otp-state-machine`
      reads that its stopped child is gone, have never failed and are left.
      The fix's own gate run found the third case of the kind:
      `server-release`'s `busy` holds the same 300 ms bracket (it failed
      once before, in D634's run), and read `<<"slow done">>`. It takes the
      same minute, and its driver waits for "busy acquired" where it slept
      50 ms.*
- [x] **`interop/otp-state-machine`'s press-4 row fails under load.**
      "press 4 while open: …, answered after the lock closed" read `false`
      in D780's gate run, all thirteen beside each other, and passed with
      `beam` alone (`m3-closeout.md` §CL20.6). The driver reads `status` as
      `open` and then presses 4, expecting the press to be postponed until
      the open state's 100 ms timeout locks the door; on a loaded machine the
      100 ms ran out between the two calls, so the press found the door
      locked and was answered in under 50 ms. The 2026-10-09 fix above left
      this row. The fix is an event, not a margin: open the door and press
      in one step the machine sees, or have the reply say it was postponed.
      *Fixed 2026-10-19: the driver suspends the machine, sends 1, 2, 3, 4
      and `status` as requests, and resumes it, so all five are in its
      mailbox before it handles the 1. The 4 and the status then reach it
      while the door is open, and no digit's 30 ms event timeout finds the
      mailbox empty, the same race between the code's three calls, which had
      not failed. `Waited` is timed from before the sends, so the 100 ms
      timer only lengthens it. With 300 ms slept before each send, the
      driver passes; with the suspension taken out it fails, the 3 answered
      `locked`. `beam` passes alone, and beside 16 busy loops, one a
      thread. The rows it prints are unchanged.*
- [ ] **Updating in place where a backend can mutate** (§NA33, D518): a
      family of optimisations natively and on JavaScript, never on the BEAM
      and never a complexity contract. The first case is a `Dict` threaded
      through a loop, done by a compiler-inserted transient with owner tags,
      since knowing a variable is dead does not tell you its nodes are
      unshared. Survey first (§NA33.2): whether the analysis fires, a
      hand-written prototype, and the tag word's cost; compare it with the
      reference-counting survey above.
      *Surveyed 2026-10-04 (`m3-inplace.md`): the transient by hand takes
      `map_sum`, `word_count` and `cache` to 0.62, 0.72 and 0.93 s over the
      nursery (from 1.03, 1.11, 2.34), and the owner costs nothing in the
      colour's spare bits, but must not wrap. The analysis reaches 0.31% of
      the self-compile's bytes: folds are not specialised on their lambdas,
      and its largest `Dict` site is `core-wire` calling `Set.union` the
      wrong way round (81.6 MB, quadratic). Four questions wait on Gilbert
      (§IP8); leaning: a fold-specialising pass first.*
      *Decided 2026-10-04 (§IP9): D575, a pass that specialises a fold on its
      lambda first, then this counted again; D576, where the owner lives;
      D577, `core-wire`'s unions swapped (built, §IP9.1); D578, an array
      transient registered, below.*
      *Built 2026-10-05 for `Dict` (`m3-fold.md` §FL10, `m3-inplace.md`
      §IP10; D582, D583), over the fold pass below: `map_sum`, `word_count`
      and `cache` 0.95, 1.08 and 2.34 s to 0.61, 0.76 and 0.88 natively, and
      1.48, 2.56 and 4.24 to 1.20, 2.15 and 1.91 on node; the self-compile and
      `geng fmt` unmoved. The family stays open: the items below are its next
      cases.*
- [x] **A pass that specialises a fold on its lambda** (D575,
      `m3-inplace.md` §IP9): `Array.foldl`, `indexedFoldl`, `foldr` and
      `Dict.foldl` at a lambda or known function become loops of their own.
      Survey first: the call sites it reaches in `bench/memory`'s seven
      programs, what the code grows by, what it saves before anything is
      done in place.
      *Surveyed 2026-10-04 (`m3-fold.md`), with a prototype pass
      (`bench/memory/fold/foldspec.patch`): the four folds reach every fold
      site in the self-compile (78) and `geng fmt` (114), for 3.0% and 6.1%
      more C and 8.8% and 10.5% more JavaScript, and save nothing
      measurable alone on any of the seven programs; the same rule for every
      loop that takes a function costs 23–29% of C and 42–47% of JavaScript
      and moves only `records` (8% natively, 14% on node). Three questions
      wait on Gilbert (§FL8); leaning: build it for the folds, with the
      transient rather than alone, after the item below.*
      *Decided 2026-10-04 (§FL9): D579, the pass for the six folds, built
      with the transient; D580, #90 fixed first (below); D581, the pass
      opens its own wrapper copies.*
      *Built 2026-10-05 (§FL10), with the `Dict` transient: every fold site
      in the self-compile (78) and `geng fmt` (114) reached, 65 and 112 of
      them by opening `Array.foldl` where it is called; 9.8% and 9.0% more
      JavaScript, 3.0% and 4.3% less native text.*
- [x] **A closure made in a self-tail-recursive loop shares the loop's
      variables on JavaScript** (`m3-fold.md` §FL6): the backend writes the
      loop as `while (true)` with the body's `let`s as `var`s and the
      parameters reassigned, so every closure built in it sees the last time
      round's values (`30,30,30` where `10,20,30` is right; natively right).
      Stock Gren 0.6.6 does the same: **gren-lang/compiler#90**, open, so no
      report is written. Nothing in the corpus held it; with D575's prototype
      on, seven accept cases fail on `geng-hs` from it. Fix in
      `Generate.CoreJS` (per-iteration bindings where the body makes a
      closure), with a corpus case that fails without it, and measure what
      it costs a loop on V8 first.
      *Decided 2026-10-04 (`m3-fold.md` §FL9, D580): fixed first, before
      D579's pass.*
      *Built 2026-10-04 (§FL9.1): a lambda in a loop's body that names a
      variable the loop binds is made by a function declared before the loop
      (+32% on a loop that only makes closures, against +44% for one made on
      the spot and +68% for `let`s); 7 loops in the self-compile and `geng
      fmt`, whose times do not move. `accept/closure-in-tail-loop` holds it,
      with `stock-gren`'s divergence naming #90. The ten gates other than
      `fmt-fuzz` pass (4,706 s).*
- [ ] **`Refs.freeLocals` counts a name a `let` binds as free when a later
      binding of the same `let` names it** (`m3-fold.md` §FL9.1), where its
      comment says it treats a `let`'s bindings as sequential. Its callers in
      `Specialize`, `Inline` and the lowering use it to ask whether something
      is closed or still used, where a name too many keeps what could go;
      each was not checked further. D580's makers count free names
      themselves. Make it exact and see what moves in the goldens.
- [x] **Natively, `when Array.get k items is Just (Just v)` does not compile**
      (`m3-fold.md` §FL9.1): clang refuses a `switch` on a `void *` and an
      `int32_t` answered from a pointer, through `Array.get` or
      `Array.first`, while the same `when` on a `Maybe (Maybe Int)`
      parameter compiles, and all of them compile and answer right without
      the inliner. The inliner's opening of `Array.get`'s body under a nested
      constructor pattern gives the inner `Maybe Int` the wrong shape. No
      corpus case holds it yet.
      *Does not reproduce at HEAD, 2026-10-17 (`m3-closeout.md` §CL4): D593
      (§AR13) fixed it the next day. To be ticked with a nested-`Maybe` row
      in `accept/case-through-shape-copy`.* *Ticked with it (§CL10).*
- [x] **A `Set` threaded through a loop is not updated in place**
      (`m3-fold.md` §FL10.4): `Set.set` and `Set.remove` wrap `Dict.set` and
      `Dict.remove` and are not twins, so D583's rule refuses a loop over a
      `Set`; the self-compile's `Link` loops are `Set` loops. Twins for
      `Set`'s two, or a rule that sees through the wrapper, and the census
      again.
      *Built 2026-10-05 (§FL11, D584): the pass makes `Set`'s twins of
      `set`, `remove` and `toggle` itself, from each copy's body, by its own
      rule with the `Set` as the version. The self-compile's
      `Link.walkComponent` and `Set.fromArray`'s fold are taken; its other
      `Set` loops are not, for the two reasons registered below.*
- [ ] **A version read in a lambda a known function applies and drops**
      (§FL11.4): `Link.walkFinish` reads `seen` in `Array.keepIf (\c -> not
      (Set.member c seen))` before it sets into it, and D583's rule refuses
      any lambda that names the version, since it cannot know the lambda is
      not kept. A list of `core`'s functions that apply their function
      argument only while they run (`keepIf`, `map`, the folds) would take
      it.
- [ ] **`Set.union` and `Dict.union` are not updates** (§FL11.4):
      `Link.walk` and `Link.collectComponents` add to `seen` with
      `Set.union`, whose fold is a transient loop of its own with its own
      owner, so `seen`'s nodes are copied once per union rather than kept
      by one owner across the loop. A twin of `union` taking the caller's
      owner would.
- [ ] **A loop bound by a `let` is not taken by the transient pass**
      (§FL10.4): D583's rule is checked on top-level functions only, so `let
      go i d = … in go 0 Dict.empty` keeps every version. Extend it to a
      `let` group that calls itself, measured on a program that has one.
- [ ] **A `Dict` in a record or `Result` accumulator** (§IP2's 32% of the
      self-compile's `Dict` bytes then): D583 follows a version only as
      itself. A version as a field of a record built and taken apart in the
      same loop is the next case, and the array transient's (D578) first
      one too.
- [ ] **The colour mask costs persistent `Dict` code 3% natively**
      (§FL10.8): `cache` with neither pass 2.32–2.34 s against 2.26–2.27
      before the mask. It is what a `Dict` loop the transient does not take
      pays; the three items above shrink that set. Measure again on a
      program whose `Dict` work is all persistent before anything else.
- [ ] **An array transient the compiler inserts** (D578, §IP6): registered,
      not surveyed until D575's pass exists. The large programs' array bytes
      are pushes into arrays held in a fold's record or `Result`
      accumulator; `Array.set` has no live call site in them.
      *Surveyed 2026-10-05 (`m3-array.md`): five sites a pass could reach,
      167 MB of the self-compile's 762 MB of arrays and 456 of `geng fmt`'s
      2,039, if it followed an array into `Ok`, a record's field, a lambda
      `Result.map` applies and a library's own fold. Written by hand with
      `Array.Builder`, they take the self-compile from 0.84 to 0.82 s natively
      and move nothing else, native or node. `core-wire`'s `Wire.at`, which no
      pass reaches, takes 264 MB and 5% of the self-compile on both as a
      library change. A long array pushed in a fold is quadratic (210× a
      `Builder` natively at 10,000 elements), and native is slower than node
      there. Five questions wait on Gilbert (§AR9); leaning: no pass now,
      `pushLast`'s documentation says what it costs, `Wire.at` changed now.*
      *Decided 2026-10-05 (§AR10): D585, no pass now, and `Array.pushLast`
      says what it costs; D586, `Wire.at`'s path a chain; D587,
      `compareArrayItems` by index, in the fork and upstream; D588 and D589
      below. The pass stays registered with §AR4's ceiling.*
- [x] **Native is slower than node on a long array** (D588, `m3-array.md`
      §AR11): an array too large for a chunk is allocated in Boehm, whose
      heap stays small when nothing survives, so it collects every ~470 KB
      and scans the nursery as a root each time: 65% of the time at 10,000
      elements. A floor on Boehm's bytes between collections at the nursery's
      budget takes 60.15 s to 15.51 (node 41.40) and 85.14 to 26.06 at
      100,000 (node 386), slows none of the eight programs and takes `undo`
      from 1.51 to 1.22. Four ideas, one waiting on Gilbert; leaning: build
      the floor.
      *Built 2026-10-05 (§AR12, D590): `set_budget` floors Boehm's bytes
      between collections at the nursery's budget.*
- [ ] **What else would make a large short-lived block cheaper natively**
      (`m3-array.md` §AR12, kept to revisit with D590): a larger fixed heap
      or floor (measured: no quicker, costs its size everywhere); a minor
      collection before a full one, so the nursery is not a root (not
      measured); young large objects a minor collection frees, as V8's
      young large-object space does (not measured). Revisit when a program's
      full collections, not its copies, are its cost under D590's floor,
      such as large short-lived blocks beside a large live heap.
      *The second idea built 2026-10-05 as D592 (`m3-array.md` §AR13), in
      the form a case asked for: what is allocated old counts toward the
      nursery's budget, so a minor collection runs before dead young
      records have kept 3.6 GB of a fold's copies alive. The other two
      stand.*
- [x] **Quadratic loops in the formatter and the parser, and the nursery
      that kept their copies** (`m3-array.md` §AR13). *Built 2026-10-05:*
      D591, `gren-format-lib`'s six folds built whole, merged from GitHub;
      D594, every collecting loop in the fork's parser keeps an
      `Array.Builder`, and the same for stock is written up for upstream
      (`docs/upstream/compiler-common-parser-loops-are-quadratic.md`, not
      filed); D592, old bytes count toward the nursery's budget; D593, the
      inliner types an inlined body's tails by the call, which the merged
      formatter needed to compile natively. `geng fmt` of 20,000
      declarations: 31.9 s and 14 GB natively before, 0.68 s and 147 MB
      after. `--optimize` for the formatter's CLI is not needed: Geng's
      JavaScript boxes no `Char`.
- [ ] **`Array.pushLast` allocates a singleton to append** (D589,
      `m3-array.md` §AR6): `primAppend array [ value ]`, so two allocations a
      push, and on node a `concat` that costs 3× a `Builder` push at 10
      elements. A primitive that copies once with the value at the end, on
      every target. Measure first.
- [x] **Scaling sweeps** (`m3-sweep.md`, planned 2026-10-06). §AR13's
      defects went unseen because every input was realistic in size and the
      quadratic dimension was never large. The plan is `bench/sweep/`, which
      runs one program shape at sizes growing 4× on every target and flags
      growth above what the probe expects, native slower or larger than
      node, any failure, and a regression against the last committed run. It
      has to flag known-bad canaries first. Six families: the library, the
      compiler and formatter on unusual source, the native runtime's object
      lifetimes, depth, the BEAM, and `os`. Four questions wait on Gilbert
      (§SW9).
      *Decided 2026-10-06 (§SW9.1) as the leanings: D595, a scaling gate over
      the fixed defects' probes once step 1 has measured the noise; D596,
      native slower or larger than node is always a flag; D597, stock Gren
      runs beside the fork; D598, results are committed.*
      *Step 0 built 2026-10-06 (§SW10): `bench/sweep/sweep.py`, every
      canary caught, and `Array.partition` measured quadratic.*
      *Step 1's probes written 2026-10-06 (§SW11): 18 for `core`, building on
      every target and on stock; the full run waits for the next session.*
      *Step 1 run 2026-10-06 (§SW12): 6,957 points in 2 h 25 min, no
      mismatch. Seven findings, each with its own entry below, and two
      upstream reports waiting for review. It is run on demand and is not a
      gate. D595's gate waits for a second run to measure noise against.*
      *2026-10-15, D725 (`m3-scaling.md` §SG3): the noise is measured. A
      time ratio is too noisy for a gate at affordable sizes; §SG9.1 asks
      whether D595's gate counts instructions and bytes instead.*
      *Ticked 2026-10-20 with the evidence `m3-closeout.md` §CL4 gives (§CL31): `harness/scaling.py`, D726–D731, is the
      gate.*
- [x] **Native: the nursery rescans large old objects whole** (§SW12.2 item
      1). A Boehm-allocated pointer array stays on the remembered list, and
      is rescanned in full at every minor, while a pinned element is young;
      `empty_context` and `scope_run`'s scope are pinned for good. `task`
      `concurrent` takes 73.8 s natively at 4,096,000 against node's 2.42,
      and 3.02 s patched. Fix: transients unremembered, pinned objects
      promoted in place, a large array's young slots kept rather than the
      array.
      *Built 2026-10-06 as D600 (`m3-sweep.md` §SW13): an old array is
      remembered by its young slots after its first scan, and
      `empty_context` and the scope are allocated old (`geng_alloc_old`).
      `concurrent` 2.90 s; `equality`, `bytes` and `join` no longer slower
      than node. A transient's buffer stays remembered for its one scan,
      since it is copied past the barrier.*
- [ ] **Native: a pinned object's referrers are rescanned while it is
      pinned** (`m3-sweep.md` §SW13). An object a Geng frame holds while the
      program allocates past several minor collections leaves every promoted
      object pointing at it remembered and scanned again at each one. Promoting
      it in place would leak its chunk, since nothing learns when it dies. No
      probe has measured it; the runtime's own two cases are allocated old
      (D600).
- [x] **Native: prepending to a `String` is quadratic** (§SW12.2 item 2).
      `piece ++ acc` and `String.pushFirst`: 25.7 s at 1,024,000 natively,
      0.10 on node. Fix: spare room at the front of `geng_buffer`. The BEAM
      has the same shape (9.8 s), and its fix is separate.
      *Built 2026-10-07 as D607 (§SW16): room at both ends, and `++`
      writes in place before its right operand as after its left. 0.11 s
      at 4,096,000 for `piece ++ acc`, `pushFirst` and a string grown at
      both ends, where the first two timed out.*
- [x] **BEAM: building a `String` from the front is quadratic** (§SW12.2
      item 2, §SW16). A binary extends only at the back, so `piece ++ acc`,
      `String.pushFirst` and `"(" ++ s ++ ")"` copy the accumulator each
      time: `wrap` takes 5.3 s at 1,024,000 and 81.9 s at 4,096,000, against
      native's 0.11 s and node's 0.43 s.
      *Surveyed 2026-10-07 (§SW17): a rope is ruled out, since a term cannot
      keep its flattening and every read would flatten again (34 s for a
      thousand reads at 1,024,000). The leaning is a string in two parts,
      the front held reversed so a prepend is an append; `wrap` takes 0.24 s
      at 4,096,000 in plain Erlang. Decided the same day as D608–D610
      (§SW17.6): two parts, T of 64 or more, flattened in `Outbound`.
      Built the same day (§SW18): `piece ++ acc`, `pushFirst` and `wrap`
      take 1.72 s, 2.00 s and 2.01 s at 4,096,000, where the first two
      timed out; a string read behind a front costs up to 20% more per
      character, which `json`'s `decode-string` shows.*
- [x] **`String.Parser.sequence` is quadratic on every target** (§SW12.2
      item 3): `pushLast` in `sequenceEnd`'s loop. Fix: `Array.Builder`, as
      in compiler-common `841f6e8`. Line 1380 of `Advanced.geng` has the
      same shape and has not been measured.
      *Fixed 2026-10-07 (§SW14): the loops carry an `Array.Builder`. 1.51 s
      natively and 4.28 s on node at 4,096,000. Line 1380's
      `gatherEqualsBy` is left: a `partition` and a `popFirst` per group
      already cost what its `pushLast` does.*
- [x] **BEAM: `arr_slice` converts the whole tuple** (§SW12.2 item 4), so
      the parser is quadratic on the BEAM alone. Fix: `element/2` over the
      slice's range, in `Geng/Beam/Runtime.geng`.
      *Fixed 2026-10-07 (§SW14): `element/2` over the range. The parser's
      `loop` takes 0.44 s at 64,000, where it timed out, and 10.9 s at
      1,024,000; what slope is left there is item 5's page faults.*
- [x] **`core`'s `String.Parser.keyword` still ends a word at ASCII**
      (§SW14). The fork's `keyword` tests the next character with
      `Char.isAlphaNum c || c == '_'`, so `keyword "let"` matches the front of
      `letés`: core#144, which compiler-common works around with a `keyword`
      of its own (`m1a-fmt.md` §F10). Upstream fixed it in 7.5.0 (`4250172`)
      with `\p{L}` or `_`, which drops the digits, written up as
      `docs/upstream/core-keyword-matches-before-a-digit.md`. The port is
      `[\p{L}\p{N}_]`, and the fork's `core` has no general-category table to
      test it with, so it waits on one. `4250172` is undecided in
      `scripts/upstream-seen.tsv` until then.
      *2026-10-07: Gilbert files the digit report himself; the table is
      written later, as its own piece of work (§SW14.1).*
      *Fixed 2026-10-09 by D641 (§SW25): `Unicode.Tables.wordRanges`, `L*`
      and `N*` from the pinned UCD, which `scripts/unicode-tables.py`
      already wrote the other tables from; `keyword` asks it or `_`.
      `accept/parser-keyword-boundary` holds it on every target. Combining
      marks are not word characters, which nothing pins.*
- [ ] **`Time.here` is a fixed offset, not the zone** (core#124, open
      upstream since 2026-03-30). `here` is `customZone offset []` from the
      offset in force when it runs, on every backend: JavaScript's
      `getTimezoneOffset` of now, the BEAM's difference between its two
      clocks, and natively `localtime_r`'s `tm_gmtoff` of now. So a time on
      the other side of a DST change is an hour off. Run natively on
      2026-10-09 with `TZ=America/Chicago`, 18:00 UTC on 2026-01-15 answers
      hour 13 (−05:00, today's CDT) where it is 12 (CST, −06:00); the July
      time answers 13, which is right. To be fixed in Geng: `here` answers
      the zone's eras, which natively and on the BEAM the host's zoneinfo
      gives (`localtime_r` or the TZif file `getZoneName` already finds),
      and on JavaScript core#124's scan of `getTimezoneOffset`. Not reported
      again: core#124 is the same defect.
- [x] **BEAM: an `Array` holds at most 16,777,215 elements** (§SW14). An
      `Array` is a flat tuple (§BM17.3), and the BEAM makes no tuple larger
      than 2^24 − 1, so building a longer one raises `badarg`, and the
      program crashes where native and node go on.
      `String.Parser.run` over a 30 MB input (`String.toArray`) is where it
      was found. `core`'s documentation says nothing of a limit, and no
      other target has one this low.
      *Decided 2026-10-07 as D605 (§SW14.1): past the limit, an `Array` is
      held in chunks; below it, the flat tuple stays. Starts as a survey of
      the layout and the primitives it touches. Not scheduled; upstream's
      `Array.maxLength` (`d4b1995`) waits on it.*
      *2026-10-09: `d4b1995` no longer waits on it, decided not taken as
      D642 (§SW25), since no 32-bit `Int` reaches its limit.*
      *2026-10-14: `m3-pushlast.md` §PL20 (D714) prototyped an `Array` on
      the BEAM that is a tuple or a persistent 32-way tree; a tree has no
      length limit, so this item would ride with it if it lands (§PL20.6).*
      *Landed 2026-10-14 as D715 (§PL21): an `Array` grown past the limit
      is a tree and no longer crashes. What is made whole is still a tuple
      (`tr_to_array`, which `Builder.toArray` and the whole-array functions
      answer, and the externs' `list_to_tuple`), so those still raise
      `badarg` past it; D717 takes `Builder` to the tree next, and with it
      the rest of this item.*
      *Closed 2026-10-14 by D723 (`m3-pushlast.md` §PL22): what the runtime
      makes whole is a tree past the limit, `Builder.toArray` and the
      whole-array functions among it, and so are the arrays the task
      primitives, `geng_table` and an upgrade hand Geng. Only an array
      leaving Geng for Erlang is a tuple, which past the limit Erlang could
      not hold either.*
- [x] **Native: an `Array.Builder` capacity hint is allocated whole**
      (§SW22). `Builder.empty n` makes a buffer of `n` with no element size,
      and the first `pushLast` gives it the element's size at the full
      length (`geng_transient_writable`), so a hint of 2^31 − 1 followed by
      one push asks for about 16 GB and crashes with "out of memory". On node
      `new Array(n)` is sparse and the same program runs. A hint is a guess
      a caller may take from untrusted input. Fix: cap what the first write
      allocates and let the doubling grow it; measure that `initialize` and
      `repeat`, which pass an exact count, cost no more. Read from the code,
      not run.
      *Built 2026-10-09 as D638 (§SW23): run, it was worse than read, the
      `String` series out of memory at 1,000 elements, and node 12 times
      slower under the hint. `Builder.empty` takes a hint above 65,536 as
      65,536, on every target; `core`'s loops that know their count call
      `T.new`. `initialize` and `repeat` cost what they did; an exact hint
      above the cap now costs what no hint does.*
- [x] **BEAM: large heaps fault every page again** (§SW12.2 item 5). Sort
      over 4,096,000 takes 45.1 s, half of it system time; with `+MMscs 3000`
      it takes 18.9 s, at 1.9 GB instead of 1.0. Whether the runner reserves
      a carrier is Gilbert's decision.
      *Decided 2026-10-06 as D599 (§SW12.4): programs reserve nothing; the
      user sets `ERL_FLAGS="+MMscs 1024"` or more for heaps past about 1 GB,
      and the BEAM's release notes say so (entry below).*
- [x] **`Task.map2` spawns on every target** (§SW12.2 item 6): a two-task
      `concurrent` per call, so a fold of `map2` keeps N scopes. Fix: a
      `map` when either argument is settled, or one child rather than two.
      *Built 2026-10-07 as D606 (§SW15): a `succeed` on either side is a
      `map` of the other, and a `fail` first is that failure, on every
      target. A `fail` second keeps the scope. `map2-fold` at 1,024,000 takes
      0.50 s natively, 0.63 on node and 0.87 on the BEAM, where it took 1.48,
      7.15 and 12.4. One child rather than two when neither side is settled
      is not built, since no measured shape needs it.*
- [x] **Native: small objects are wide** (§SW12.2 item 7): a 128-byte
      `geng_task` for every node; about 88 bytes for a short string, from
      `fromInt`'s digit-by-digit appends and a 32-byte minimum buffer;
      promotion copies a buffer at full capacity. Memory only. Fix: a layout
      per tag, one `fromInt` primitive, buffers trimmed when promoted.
      *Surveyed 2026-10-07 (§SW19), nothing built; four questions wait on
      Gilbert (§SW19.6). A layout per tag, prototyped, halves every `task`
      series' memory and makes native faster than node on all five
      (`concurrent` 2,714 MB, 2.87 s → 1,218 MB, 1.64 s; node 1,926 MB,
      2.51 s). The string fix is inlining strings of at most 32 bytes when
      they are promoted: `array-string` 765 → 509 MB, `dict-build` over
      string keys 566 → 431 MB, below node's 528. Trimming adds 10 MB on
      `decode-string` alone. The `fromInt` primitive has no case: native
      `fromInt` is twice node's speed, and its memory was the promoted
      buffer.*
      *Decided the same day as D611–D614 (§SW19.8): all four leanings.*
      *D611 built the same day (§SW20): every `task` series at 4,096,000 is
      half its memory or less and faster than node, `concurrent` 1,218 MB
      and 1.63 s against node's 1,926 MB and 2.51 s.*
      *D612 and D613 built the same day (§SW21): a promoted string of at most
      32 bytes is one object. `array-string` 765 → 509 MB, `dict-build` over
      string keys 566 → 431 MB (node 528), the `json` decoders and
      `encode-object` 68–313 MB smaller and 6–13% faster.
      `accept/string-promoted` holds it. Two of §SW19.3's smaller numbers
      were run-to-run noise, which §SW21.2 says. JSON decoding's gap is its
      own entry, below.*
- [x] **Native: JSON decoding is slower than node** (§SW12.2 item 7,
      §SW19.3): `json` `decode-string` takes 0.164 s and 94 MB at 4,096,000
      with §SW19's patches, against node's 0.105 s and 81 MB. The decoder
      appends a slice for every run between escapes
      (`Json/Value.geng:800-878`). Gilbert, 2026-10-07: when native JSON
      decoding is taken up, see whether simdjson's techniques help, with
      SIMD instructions finding the quotes, backslashes and structural
      characters many bytes at a time rather than one. Not surveyed.
      *Done otherwise 2026-10-18, D776 (`m3-closeout.md` §CL18.1): a string
      with an escape is decoded by a `c` row, one string made; 0.144 s → 0.060
      at 4,096,000 against node's 0.042, the rest and the memory being the
      probe's input, copied natively and a rope on node (§CL18.2). simdjson
      is not taken up: no measured JSON row asks for it.*
- [x] **The embedding ABI** (§NA16 step 10, `m3-embed.md`). Surveyed
      2026-10-08 with prototypes in `bench/embed/`: a library built from a
      native program's C, loaded by C and Go hosts. Six of the decisions'
      premises have moved (§EM1), among them that the nursery scans the host's
      static data and not the library's (§EM3), and that a callback into Go on
      the library's stack kills the host (§EM4). The leanings: each call
      switched onto the library's 1 GiB stack on the caller's thread by hand,
      25 ns a call (§EM4); Boehm private to the library and single-threaded
      (§EM10); layer 0 prefixed and the runtime hidden (§EM8); a status of its
      own for a crash inside the runtime, and a 256 KB stack reserve (§EM6).
      Six questions wait on Gilbert (§EM12). A library for others to load needs
      an old glibc baseline (§EM9), which is M7's.
      *Decided 2026-10-08 (§EM12.1): all six leanings, D615–D620. A Python
      host added the same day (§EM14): built against the system's glibc,
      with Boehm inside it, the library loads into the system's Python 3.12
      and a 3.14 through `ctypes`, and every check passes. A Python binding
      must turn a callback's exception into `GENG_CRASH`. Next is §EM13's
      step 1, the compiler's side.*
      *Step 1 built 2026-10-08 (§EM15, D621–D623): `runtime = "host"`
      reaches the wire as `RUNTIME_HOST`, a library's roots are the exposed
      values of its one module, kept whole by being roots, and an export with
      a type variable or a `Task`, `Source` or `Process.Id` is refused by
      name. The build stops after the link. Next is step 2, the runtime's
      side.*
      *Step 2 built 2026-10-08 (§EM16, D624–D626): the boundary is the
      runtime's `geng_embed.c`, compiled into a library only, with `geng.c`'s
      differences under `GENG_LIBRARY`; init runs its own work on the
      library's stack; Boehm 8.2.12 is vendored in `packages/c-backend/boehm`.
      The prototype's library, built against it unedited, passes every C,
      Go and Python check at the prototype's cost. Next is step 3, the
      generator, whose first question is whether the compiler carries
      Boehm's 1.35 MB of source.*
      *Step 3's first part built 2026-10-08 (§EM17, D627–D629): `geng make`
      writes a library and its header from a `host` module, with nothing
      written by hand. Scalars, `Bool`, enumerations and the empty record
      cross by value; everything else is a handle of a checked type; a host
      function is made for each function type an export takes. Boehm's
      source is carried in the compiler gzipped (D627, Gilbert's choice, to
      revisit if wanted): the bundle is 4.81 MB from 4.26. C, Go and Python
      hosts pass at the prototype's cost. Next: §EM17.4's four questions, on
      record names, custom types' accessors, calling a Geng closure from the
      host, and reads from inside a host function; then step 4, the gate.*
      *§EM17.5 decided and step 3's second part built 2026-10-08 (§EM18,
      D630–D633): records are named by their aliases, which Core now
      carries (`Module.aliases`, wire field 17); a custom type whose module
      exposes its constructors has a tag, makers and readers, which needed
      `DataDecl.transparency` written truly at last; every function type
      that crosses has a caller beside its `_new`; reads run from inside a
      host function at 5.5 ns. All of it is Core bindings `Low` synthesizes,
      not C. Next is step 4, the gate.*
      *Step 4 built 2026-10-08 (§EM19, D634): `harness/embed.py`, the
      twelfth gate, builds every pure accept case as a library under UBSan
      and `-Werror` and holds it to `expected.txt` from C (once, threads,
      `fork`), Go (goroutines under `GOGC=1`) and a `GENG_GC_STRESS` build,
      then two libraries in one process and `bench/embed generated`. It
      found `qsort` handed a null array by a collection with no candidate,
      and a borrowed String moved by another thread's call, which D635 fixes
      by pinning a lent String until its release (`ffi.md` F5 amended). The
      Python host is not in it.*
      *A Python host for the generated library, 2026-10-08 (§EM20, D636):
      `bench/embed/generated/pyhost.py`, typed from `gen.h`, found a child
      forked while another thread called waiting forever on D20's lock. A
      fork now waits for a running call's Geng code, and a child forked while
      another thread's call is suspended in a host function answers
      `GENG_UNUSABLE`; the gate's `host fork` forks while 4 threads call. It
      also measured the cost of lent Strings (item below), and two things a
      Python binding must do.*
      *Ticked 2026-10-20 with the evidence `m3-closeout.md` §CL4 gives (§CL31): built, §EM15–§EM21, with `embed.py`. Its
      old-glibc line is in `docs/user/native.md`, and making a library for
      an old glibc is M7's.*
- [x] **A String lent to a host costs every minor collection until its
      release** (`m3-embed.md` §EM20). D635 pins each lent String and its
      bytes' chunk at every minor collection, so a host keeping many lent
      does quadratic work: a million `greet` answers kept and lent take
      6.90 s and 401 MB, kept unlent 1.01 s and 122 MB; 10,000 lent cost
      0.02 s. Not changed: no host keeps that many lent yet, and a host that
      copies and releases pays nothing. Revisit if a binding hands out bytes
      without copying, as a `memoryview` would; a String old enough to be in
      Boehm is not pinned at all, so promoting a String when it is lent is
      one way.
      *Fixed 2026-10-09 by D639 (§EM21), not by promotion: a young String's
      bytes are copied once into `malloc`'s memory, which the handle owns
      and its release frees, since promoting allocates where a host
      function's read may not. A million kept and lent take 2.51 s and
      310 MiB, a quarter's time constant from first to last.*
- [ ] **A Python binding** (`m3-embed.md` §EM14, §EM20), when the generator
      writes one: every host function it hands in catches every exception,
      `KeyboardInterrupt` among them, and answers `GENG_CRASH`, since a
      `ctypes` callback that raises answers whatever libffi's return slot
      held (`GENG_OK` against the prototype, `GENG_CRASH` against the
      generated library); and every `int` is range-checked before it is
      passed, since `ctypes` truncates (`add1(2**40 + 5)` is 6).
- [x] **Natively, a recursion that allocates on every frame falls off a
      cliff** (`m3-embed.md` §EM6). `deepAlloc` reaches 8,000,000 frames in
      1.45 s and had not reached 16,000,000 after 588 s; `deep`, which does
      not allocate, fills the 1 GiB stack in 0.41 s. Inferred, not verified:
      each frame pins a 40-byte young `String`, 16,000,000 of them are more
      than the nursery's 512 MiB reservation, and from then on every
      allocation is old and starts a minor collection that scans the whole
      stack. So D19's crash can take minutes to arrive. Boehm printed `GC
      Warning: Repeated allocation of very large block` to stderr on the way,
      which a library should send to `GC_set_warn_proc` instead (§EM7);
      *a library's runtime does, since §EM16, and sends them nowhere.*
      *Analysed 2026-10-09 (`m3-sweep.md` §SW26): verified. Once pinned
      objects fill the reservation, every allocation runs a minor collection
      over the whole stack (`perf`: `minor_scan` and its sort). A prototype
      that collects by D592's budget once the reservation is full takes
      `string` at 16,000,000 frames from a timeout to 4.29 s, and reaches the
      stack-exhausted crash in 8.86 s. It uncovers a second problem: past
      about 20,000,000 frames Boehm's mark stack overflows thousands of times
      behind a deep `String` recursion and its heap reaches 42 GB of address
      space. Not built; the prototype and a survey of the overflow wait on
      Gilbert.*
      *Fixed 2026-10-09 by D643 (§SW27): the prototype, built, with
      `harness/native/full-reservation` holding it under a 4 MiB
      reservation (0.13 s; more than 600 s without). The heap's growth is
      the next item.*
- [x] **Natively, a full collection behind a GiB of stack black-lists every
      new page** (`m3-sweep.md` §SW28). Boehm's black list is 2^18 bits
      indexed by page number modulo 2^18, as nixpkgs builds `libgc`; the
      false references from a deep stack and the pinned nursery form one
      contiguous run of about 1 GiB, which sets 98.5% of it, and Boehm then
      grows its heap 8 MiB at a time rather than use a black-listed page:
      18.3 GB at 24,000,000 `String` frames, where a 2^24 table gives 435 MB
      and 4.44 s instead of 6.26. The mark stack overflows seen with it cost
      about 4% and are not the cause. A fix is a Boehm built here, with a
      larger table, for programs (with the thread files a library's lacks)
      and for libraries; which waits on Gilbert.
      *Fixed 2026-10-09 by D644 (§SW29): every native build compiles the
      carried Boehm with a 2^22 table, an executable's threaded as the
      release's configure builds it. 24,000,000 frames: heap 434 MB, 4.32 s.*
- [ ] **Every native build compiles Boehm** (`m3-sweep.md` §SW29, D644):
      1.40 s of a small program's 9.1 s `geng make` with clang at `-O2`,
      0.22 s at `geng run`'s `-O0`, 2.47 s with gcc, 2.22 s under the
      harness's UBSan flags; a library paid it already. A cache of the
      object under `~/.cache/geng`, keyed by the compiler, its flags and the
      carried source's digest, would take it away; not built, since nothing
      yet measures a build's time as a person waits for it.
- [x] **Natively, `Dict` and `Set` at 4,096,000 got 1.5 to 2.5 times slower
      and twice as large since 2026-10-06** (`m3-sweep.md` §SW29): twelve
      points of `library/dict-ops` and `library/set-ops`, `set-ops`
      `remove` from 1.03 s and 118 MB to 2.59 s and 289 MB. Not D644 (the
      machine's `libgc` gives the same). Every other probe is unchanged.
      Between are D600 and D606–D643, natively D611's layouts and D612's
      short strings among them. To bisect.
      *Not a regression (§SW29): §SW13 changed these probes' keys so that
      none repeats, and at 4,096,000 the old keys made a `Set` of about a
      million, the new ones of four million. Built today with the old keys
      they take what 2026-10-06 recorded, `set-ops` `remove` 1.07 s and 117
      MB. No bisect was needed. `sweep.py compare` cannot see that a probe's
      source changed under its name; whether it should say so is open.*
- [x] **`gren-format` natively** (§NA14's last macro item) waits for step
      9's files and directory walk.
      *Built 2026-09-30 as `bench/native-fmt` (`m3-os.md` §OS21): `geng fmt
      --check`'s work over `core`'s and the compiler's sources, 3,718 ms
      natively against 4,286 on node and 4,389 for the front end, at 47 MB
      against 190.*
- [x] **The `os` package** (§NA16 step 9): surveyed 2026-09-29
      (`m3-os.md`), with seven questions for Gilbert (§OS12) and the build
      order after them (§OS13). Nothing built.
      *Decided 2026-09-29 as D526–D531 (§OS14): questions 1–6 as leaned.
      Question 7, what `exit` does with what `Console` buffered (§NA26),
      is open and blocks §OS13's third step.*
      *Question 7 answered the same day as D532: `Console` is unbuffered.*
      *§OS13 step 1 built as §OS16 (the loop's `poll`, `argc`/`argv`), step 2
      as §OS17 (`Os.Path`, D533).*
      *Step 3 built as §OS18 (`Os.Env`, D534); `Os.setExitCode` moved there.*
      *Step 4 built as §OS19 (`Os.File`, `Os.Directory`, `Os.Error`, D535),
      with `accept/os-filesystem`, `os-no-file-leak` and `os-non-utf8-name`.*
      *Step 5 built as §OS20 (`Os.Process`, D536), with
      `accept/os-process-run` and `os-process-spawn`. Step 6, `gren-format`
      natively, is what is left.*
      *Step 6 built as §OS21 (`bench/native-fmt`); `bench/native-self`'s
      driver moved onto `os` with it. §OS13 is done.*
- [x] **A child nobody waits for stays a zombie** (`m3-os.md` §OS20): `os`
      reaps a child only in `waitForExit`, so one that is spawned and never
      waited for keeps its process-table entry and its pidfd until the
      program ends. node reaps every child on `SIGCHLD`. A long-running
      program that spawns and forgets would run out of descriptors. A wait
      registered at spawn that reaps and keeps the code would fix it, but a
      registered wait is also what keeps the scheduler from reporting a
      stall, so it has to be one the stall rule does not count.
      *Built 2026-10-18 as D774 (`m3-os.md` §OS24): that wait, a quiet one
      (`geng_io_quiet`); `waitForExit` parks on the child and makes it
      count. `accept/os-process-reaped` and `os-stalled-beside-child`.*
- [x] **Handing bytes to a child** (§OS20, D536): `Os.Process` takes the
      program, its arguments and its variables as `String`s, so a `Raw`
      path (D533) cannot be passed as an argument without its repair.
      Nothing in the census passes one. A second `run`/`spawn` taking
      `Bytes`, or an argument type with both, is the way; not decided.
      *Built 2026-09-30 as part of D546 (`m3-os.md` §OS22): `runAsBytes`,
      `spawnAsBytes` and the two `…AsBytes` variables, held by
      `accept/os-euc-kr`.*
- [x] **Standard input as an `Os.File.Handle`** (D529, §OS20): not built.
      `PackageBump`'s yes-or-no and `bench/json/fast` read it on node.
      *Built 2026-09-30 with D546 (§OS22): `Os.File.standardInput`,
      `standardOutput` and `standardError`; a read waits for `POLLIN` in the
      scheduler, and `close` leaves the descriptor open.*
- [ ] **`Os.Process` on the BEAM** (§OS20's table): `open_port` has no
      separate standard error, closes its input only by closing itself,
      and OTP has no call to signal a process, so an `erlang` row set needs
      a temporary file for standard error and `kill` run on the `os_pid`.
      Registered for when `os` gains `erlang` rows (D526).
- [ ] **`run` waits for its pipes' end, not its child's** (§OS20): a child
      that leaves a grandchild holding standard output (`sh -c "sleep 100
      &"`) keeps `run` waiting after it exits, and past a `runDuration`,
      whose `SIGTERM` reaches only the child. node's `execFile` waits the
      same way. A process group per child and a signal to the group is the
      way out; not built.
- [x] **Two repairs of bytes that are not UTF-8** (`m3-os.md` §OS17, D533).
      `Os.Path` gives one U+FFFD for each maximal subpart, as JavaScript's
      `TextDecoder` does; `geng/beam`'s `text` gives one for each byte, so
      `E2 82` is one U+FFFD on `os` and two on the BEAM. §OS13's third step
      repairs arguments and variables and should use `Os.Internal.repair`;
      whether `geng/beam` changes to match, or the repair moves to `core`,
      is open.
      *§OS18 does: `Os.Env` repairs arguments and variables with it.*
      *Decided and built 2026-09-30 as D547 (§OS22): maximal subparts on
      every platform, as `core`'s `Bytes.toStringLossy`; `geng/beam`'s rows
      answer bytes and `Beam` repairs them with it.*
- [ ] **An EUC-KR variable under a UTF-8 locale on the BEAM** (§OS22,
      `m2-interop.md` §EI15.3): `os:getenv` hands a value that is not UTF-8 as
      a list of its bytes, read as code points, so
      `Beam.getEnvironmentVariablesAsBytes` gives `C2 B0 C2 A1` for `B0 A1`.
      Under an EUC-KR or C locale it is exact. On Linux `/proc/self/environ`
      holds the bytes the program started with, but not what `os:putenv` set
      since; not decided.
- [ ] **A codec package** (§OS22, Gilbert 2026-09-30): EUC-KR, and other
      encodings, between `Bytes` and `String`, so that a program in Korea can
      treat a name as text. A package of its own, not `core`; later.
- [x] **A read that loses a race loses its bytes** (`m3-os.md` §OS27,
      2026-11-02): `Os.File.read` answers at once when bytes are there, and
      when two branches of a `Task.race` answer in one drain the loser is
      killed with its answer in it. Two reads of one terminal raced lost a
      fifth of `gitlog`. D377's give-back, built for `Source` alone, is the
      leaning for C rows; a question for Gilbert. JavaScript and BEAM not
      measured.
      *Decided 2026-11-02 as D1045 (§OS27): the give-back for C rows, and
      `os`'s read giving its bytes back to the handle.* *Built 2026-11-02
      (§OS28): `geng_succeed_giving_back`, a handle's kept pieces in the
      order they were read, `accept/os-race-give-back`. `os` is native
      only, so there was no JavaScript or BEAM `os` to measure.*
- [ ] **A race inside a race drops an item its inner branch is acting on**
      (`releasing.md` §RL19, Dnene122, 2026-12-07). Since Dnene122 a
      branch that steps a reader's answer commits its race, and a race whose
      branch did only pure work after the read carries the give-back out.
      What is left is an inner race whose branch read and then acted (an
      emit, a write), killed by the outer race: 1 item of 9,000 in
      `bench/race-give-back`'s `nested-emit`. Covering it means giving back
      from a process at work (§RL19.3's option 5), which needs the answer
      kept until the process settles and the effects done since undone, and
      the runtime cannot undo an emit to a reader or a write to a pipe in
      general. `Task.race`'s documentation says to act on an item once the
      race has answered.
- [x] **The fork's Haskell suite is not gated** (`geng-doc.md` §DC21,
      2026-12-07). `cabal test gren-tests` had not compiled since Dgmk48
      (2026-12-04), when `PkgOutline` gained a `TargetRule` that
      `tests/Gren/DetailsSpec.hs` did not give, and nothing noticed. It
      builds again, and only the new `Json.DecodeSpec` was run. Whether the
      rest pass is not known, and a gate that builds and runs it is the
      fix.
      *Closed 2026-12-29 (`m4-self-host.md` §SH94): the suite went with the
      Haskell. What it held that nothing else did, the Core lint's own tests
      and the table of primitives, is `internal/passes/tests`, in `suites`.*
- [ ] **Does stock Gren lose a JSON string's type past column 65,536?**
      (`geng-doc.md` §DC21). `Json.Decode.customString` is stock Gren's,
      and it parsed a string from the string's own place in the file, with
      16-bit columns. The fork's cached documentation met it. A stock build
      that reads a one-line `docs.json` this long, as `gren diff` does,
      would too. It is not reproduced against stock yet, so there is no
      report.
- [ ] **`String`, `Dict` and `Set`'s `isEmpty` say nothing of a count**
      *`Dict` and `Set` closed on `proofs` by `m4-lemmas.md` §LM26, a
      `@trusted` contract (Dbee22); `String`'s is left.*
      (`m4-refine-wrap.md` §WR101). `Array.isEmpty` and `Bytes.isEmpty`
      say `empty == (length == 0)`. `String.isEmpty` is `string == ""`,
      and `Dict`'s and `Set`'s match on a tree, so neither body shows a
      count. The ohnotype game used `Array`'s. Doing the others needs
      either a body that counts, which costs time, or a fact the checker
      takes on trust.
- [x] **An empty `Set` or `Dict` met no `Int` element's refinement**
      (`m4-refine-wrap.md` §WR102). *Built 2026-12-10:
      `refine/empty-containers`.*
- [x] **Six refusals of true element claims** (`m4-refine-wrap.md`
      §WR102.1): a join of sides with no element, a record element of a
      non-literal array, a record element through a new container, a
      `Dict` row's record values, a `Dict` merge's keys, and a `Maybe` or
      `Result` merge with a written `Just` or `Ok`. *Built 2026-12-10
      (§WR102.2): `refine/join-empty-sides`, `record-elements-asked`,
      `dict-merge-keys`, `payload-merge-written`.*
- [x] **`core` functions with no element row** (`m4-refine-wrap.md`
      §WR102.1): `Array.minimum`, `maximum`, `popFirst`, `popLast`,
      `flatten`, the `withDefaultLazy`s, `Result.onError`,
      `Array.Builder.moveWithin` and `appendSlice`. *Built 2026-12-10
      (§WR102.2): `refine/element-rows`.*
- [ ] **A top-level array constant's elements** (`m4-refine-wrap.md`
      §WR102.1): an unannotated `table = [ 1, 2, 3 ]` has its length known
      and not its elements (`constantOf` keeps only `ConstSized`).
- [x] **Error texts that cite decision numbers to the user**: the
      MISPLACED REFINEMENT error ("D869, Dnene14, …"), `geng protobuf`'s
      refusals (D176–D186), and `geng release`'s and an `erlang` row's
      (D387, D413, D432, D437).
      *Done 2026-12-11: no message a user reads cites a decision or a
      design document's section any more, 48 in all: the front end's
      refusals, the builder's exits, the API diff, `geng protobuf`, the BEAM commands,
      the refinement report's "not checked" reason, a refused `update` of
      a Geng process, the extern check in `geng_check.erl` and the
      library runtime's `#error`. Comments written into generated files
      (the Erlang and C runtimes' headers) still cite them, since they are
      for the reader of the source, as this repository's are.*
- [x] **A `when` over more than two branches is not merged** (`m4-refine.md`
      §RF27, D850; `m4-refine-wrap.md` §WR102.1): its value, an `Int`, a
      container, a record or a custom type, is unknown, so a claim that
      reads it is refused.
      *Built 2026-12-11 as Dgmk68 (§WR103): up to 32 branches merged under
      their conditions, past 32 an `Int` or a container one of the
      branches' values; `refine/many-branches`.*
- [x] **A write cannot be raced** (`m3-os.md` §OS30, puritty
      `phase3-input.md` §5): a pty takes 15–37 KB, and a loop that waits
      on `File.write` hangs on a paste into a program that echoes; a write
      that loses a race says nothing of what it wrote.
      *Decided 2026-11-02 as D1049: `Os.File.writeSome`, which never waits
      and answers the count, and `Os.File.writable`, a wait that takes
      nothing.* *Built 2026-11-02 (§OS31): `accept/os-write-some`.*
- [ ] **D1047 adds 7.5% to puritty's `resize/*/long-10000`** (puritty
      `phase3-input.md` §12): 312.7 M instructions against 290.9 M recorded at
      puritty `3716cb3` (12:50 on 11-02), and the same 312.7 M from that
      commit's core built with today's compiler. The only fork commit
      since the record is `58d59f90` (D1047), so it is D1047's by order; not
      measured by building the fork before it. Its throughput inputs did not
      move. Which walk gained drops, and whether they were owed, is not looked
      into.
- [x] **User code has no byte writer** (`m4-puritty.md` §VA61): an
      EUC-KR decoder in Geng is 4× C on Korean text, building each byte
      through `Array.Builder UInt8` and two copies; `core` keeps
      `Bytes.Transient` to itself (D233).
      *Decided 2026-11-02 as D1050 (§VA62): `Bytes.Builder` in `core`.*
      *Built 2026-11-02 (§VA63): `pushLast`, `pushCodePoint`, `append`,
      `toBytes`; `accept/bytes-builder`. The decoder is 2.4× C on Korean
      text, 1.3× on ASCII.*
- [ ] **`Bytes.Builder.pushLast` allocates its record for every byte**
      natively, though its builder is `taken`: the byte goes in place, then
      a new 24-byte `{ buffer, count }` is made in the nursery (its header
      `0x10010` written by `g_core__Bytes_oBuilder__pushLast`), and the
      call is not inlined. Measured 2026-12-17 in puritty (`pixelgui.md`
      PX5 there): inflating a 1.8 MB frame a byte at a time, `pushLast` was
      42% of the samples and `minor_scan` 23%, the collection those records
      feed; puritty's whole cost for 300 such frames 2.45 s of CPU, where
      the same frames read from shared memory cost 0.74 s. The module's
      "writes a byte in place, O(1)" holds for the buffer, not the record
      around it. The `inplace` pass could reuse a taken record's cell, or
      `pushLast` could be inlined so the record never leaves registers; not
      looked into which, nor whether `Array.Builder.set` pays the same.
      *Done 2026-12-17 as Dnene169 (`m4-memory-proofs.md` §MP21): both.
      `pushLast` is an update of its record, which `InPlace` marked already
      and the C backend now writes into the builder's own cell, and is
      `@inline` with its growing apart. puritty's inflate, measured alone:
      17.14 G instructions to 11.14 G, 2.54 G cycles to 1.61 G, no cell a
      byte; puritty under PixelGUI's inline frames, 2.42 s of CPU to
      1.58 s. `Array.Builder` is its transient, with no record around it.*
- [x] **`Bytes.Builder.pushCodePoint` builds its record anew for every code
      point**, as `pushLast` did before Dnene169 (§MP21): its four
      encodings follow a growing path they share, so none is an update of
      the record matched. Splitting the growing off as `pushLast`'s was
      would make each an update the C backend writes into the cell.
      *Done 2026-12-17 as Dnene170 (`m4-memory-proofs.md` §MP22): split as
      `pushLast` was, its encodings in an inlined `encodeAt`; 30 M code
      points, 2.18 G instructions to 1.39 G, 328 M cycles to 254 M.*
- [x] **Two updates of one constructor's record in a row, both inlined,
      make a record and a cell** (§MP21): `bump (push x l)`, each
      `Log { l | … }`, opened in the caller, is an in-place update of the
      fresh record `push`'s update made, then a new `Log` around it; one
      write into `l`'s cell would do. Seen in the first form of
      `corpus/accept/flat-ctor-update-in-place`; not measured anywhere it
      matters.
      *Done 2026-12-17 as Dnene170 (§MP22): one update under `float`'s
      `let`s made a cell too. A `let` bound to such an update writes the
      cell and stands for its record, and `reuse` looks through `let`s:
      both shapes allocate nothing a step where they made a cell.*
- [x] **`core` has no way to read a byte but `Bytes.Decode`** (§OS17), and
      natively a decoder allocates its state for each byte: splitting a
      40-byte path that way took 9.5 µs, node 0.7. `Os.Path` avoids it by
      working on `String` whenever a path is UTF-8, and only a path that is
      not walks its bytes. A program that parses bytes has no such way round.
      `Bytes.get` and `Bytes.slice` over the existing `bytes_get_u8` and
      `Decode.bytes`, or a decoder the native backend does not allocate for,
      are the two ways out. Not decided.
      *Surveyed 2026-09-30 in `m3-bytes-access.md`, from Gilbert's review of
      D533 (`Path` to be bytes alone): `get` is 20× to 100× `Decode` a byte on
      every backend, and a byte path splits natively as fast as `String`.
      Six questions for Gilbert (§BA6). The self-compile spends 45% decoding
      its stage (§BA5), which is this item's second way out.*
      *Decided 2026-09-30 as D537–D541 (§BA8): `Bytes.get` (`Maybe UInt8`)
      and `Bytes.slice`, `Array`'s rule for a negative index, and `Os.Path`
      as bytes alone. The §BA5 finding is to be revisited with Gilbert, not
      left here.*
      *2026-10-01: Gilbert took §BA5's first way as D549 (§BA15), the
      protobuf reader on `get` and `slice`, ahead of D525. Measured first
      (`bench/wire-decode`): reading is 47% of the native self-compile, and
      `Bytes.Decode`'s stepping, what D549 removes, about half of decoding
      (566 ms of 1,179; 8 through `get`). The re-encode `canonical` compares
      against costs as much as decoding and is not D549's (§BA16, to come).*
      *Surveyed 2026-10-01 (§BA16): `Diagnose`, which checks C10's rules as
      it reads, costs 9% over `Strict` where the re-encode and comparison
      cost 99% (126% on node), and it agrees with the comparison on every
      file in the tree and 4,080 mutated ones. Four questions for Gilbert
      (§BA16.1), leaning: `canonical` decides by `Diagnose`, then D549.*
      *Decided 2026-10-01 as D550–D553 (§BA17); D550 built: a read of the
      stage is 1,755 ms natively where it was 2,762. D549 next.*
      *D549 built 2026-10-01 (§BA18), which closes this: `geng/protobuf`
      and `Geng.Core.Wire` read through `get` and `slice` on a cursor. A
      read of the stage is 667 ms natively (1,481 on node) where D550 left
      1,755 (2,228); the self-compile is 2,747 ms natively and 2,267 on
      node.*
- [ ] **`Protobuf.Encode` builds a tree for `Bytes.Encode` to walk** (D552,
      `m3-bytes-access.md` §BA16): encoding the self-compile's 4 MB stage
      takes about 1.1 s natively and 2.1 on node, a third building the
      `Encoder`'s tree and two thirds in `Bytes.Encode.write`. Since D550 no
      reader pays it; every writer of Core in Geng does. An encoder that
      writes into a buffer is the way out. To come with a program whose
      writing shows the need.
- [x] **`Bytes.flatten` allocates a record a piece** (`m3-bytes-access.md`
      §BA9): its fold carries `{ t, offset }`, a Boehm allocation a piece
      natively, and it is most of why a byte `Path`'s `parent` is 118 ms per
      100,000 where `Text`'s `String.join` gave 90. Threading the offset
      through a helper, or a primitive, is the way out. Measured 2026-09-30.
      *Next, at Gilbert's word (2026-09-30), after the byte `Path` landed.*
      *Built 2026-09-30 (§BA10): a loop, not a fold. It moved `parent` 118 →
      112 and nothing else past noise, so the record was not the cost.*
- [x] **A byte `Path` parses 10–20% slower than `Text` did**
      (`m3-bytes-access.md` §BA10): 83 ms per 100,000 against 74, about 16 ns
      a byte where a `get` loop reads one in 0.2. `perf` says allocation;
      which allocation `String.split` did not make is not found. Level with
      node on every row but `append`. Revisit if a program shows it.
      *Found and fixed 2026-09-30 (§BA11): `Bytes.get` was not inlined. With
      D542 and D543 a byte `Path` is faster than `Text` on every row.*
- [x] **The inliner does not open `Array.get`** (`m3-bytes-access.md`
      §BA11, §BA11.1): its negative-index rule puts it past `sizeLimit`, 24
      nodes, so natively and on the BEAM every `Array.get` in a loop is a call
      answering an allocated `Just`. `Bytes.get` met the same and dropped the
      rule (D543). **The next task, at Gilbert's word (2026-09-30), surveyed
      first**: call sites in loops, the four benchmarks with it inlined by
      hand, and the ways (a larger limit, not counting a cold branch, inlining
      the hot branch only, `Array.get` split in `core`).
      *Surveyed 2026-09-30 (§BA12): inlining it alone removes nothing
      natively, since case-of-case cannot see through the `let`s at the top
      of its body; a fold of a `case` of a `let` does, and the two together
      are 16× on a `get` loop and 3–4% on `geng fmt` (19 M calls). A limit of
      28 opens it too but gains nothing on `geng fmt`. Two questions out
      (§BA12.4): the fold, and naming `Array.get` by a `core`-only
      annotation.* *Built 2026-09-30 as D544 and D545 (§BA13, §BA14):
      `geng fmt` natively is 0.83 of node, from 0.86.*
- [ ] **Case-of-case gives up on a leaf it cannot see** (`m3-bytes-access.md`
      §BA12.3): a function whose cold arm is a call (`Array.get` split into a
      hot arm and a `getFromEnd`) keeps its `Just` in the hot arm too, since
      every leaf must be a known value. Leaving the outer `case` around the
      one unknown leaf (the branches copied, or a join point) would open that
      shape. Revisit with a function that needs it.
- [ ] **A family of sized reads** (D542, §BA11): `bytes_get_u8` answers
      `UInt8` now; `u16`, `u32`, `f32` and `f64` with a byte order would each
      be one table row and one call on every backend (`getUint32(o, le)`,
      `<<X:32/little>>`, a load and a swap). They wait for a profile that shows
      fixed-width reads hot; §BA5's decoding is varints, which they would not
      touch.
- [ ] **`Bytes.indexOf` and `Bytes.fromArray`** (D540, `m3-bytes-access.md`
      §BA3): not built. `indexOf` in Geng took node's path split from 116 to
      80 ms and moved nothing else; as a primitive it would be `memchr`,
      `Uint8Array.indexOf` and `binary:match`. `fromArray` has two sites in
      the tree, each `Encode.sequence` of `unsignedInt8`s. Each comes with a
      program that shows the need.
- [x] **A `Maybe` a byte on node** (`m3-bytes-access.md` §BA4): with no
      inliner on JavaScript (D487), a function answering `Maybe` costs node a
      `Just` a call, which V8 does not remove: 99.6 ms per 16 MiB against 7.1
      for the read. With the inliner the `Just` goes (161 → 93 ms), and what
      is left is `&&` emitted as a function called in place, `pre-m3-js.md`
      §JS7's second way, not built.
      *To be revisited with Gilbert (§BA8), not left here.*
      *Put to him 2026-10-10 (`m3-sweep.md` §SW32.2) with three ways: an
      inliner on JavaScript narrowed to a function answering a constructor
      its caller matches, with §JS7's second way for the guard; an unexposed
      unchecked read for callers that have checked; or nothing. Leaning: the
      first, as a survey re-measured first, against the formatter's 12%.*
      *Decided 2026-10-10 as D660 (`m3-sweep.md` §SW32.2): the narrow
      inliner, surveyed; no unchecked read in `core`; the general answer is
      M4's refinement-typed `getProven`. The survey is not started.*
      *Surveyed 2026-10-20, D791 (`m3-js-inline.md`): D660's rule as written
      did not open `get` and made `WordCount` 9% slower; with three rules
      (open only a call the `case` is then decided by, open `core`'s
      one-primitive wrappers, fold a `case` of identical branches) and
      §JS2's second way in the backend (a `let`'s block as statements),
      prototyped, the byte loops are 3× faster (`sum x16` 160 → 53 ms), the
      stage read 15%, `geng fmt` 2%, `fib` 22%, nothing measured slower, and
      the front end 1% smaller. Five questions wait on Gilbert (§JI8).*
      *Done 2026-10-20, D792–D796 (`m3-js-inline.md` §JI9, §JI10): JavaScript
      runs `inlinematch` in `inline`'s place, the backend writes a `let`'s
      block as statements, and a one-primitive wrapper of its parameters is
      its primitive with no `let`; a `get` loop makes no function and builds
      no `Just`. D487 stands for the full inliner.*
- [ ] **The narrow inliner's two folds for the full one** (D795,
      `m3-js-inline.md` §JI7): `sameBranches` (a `case` of identical
      branches) and the rule that a candidate is opened in a `case` only when
      the `case` is then decided are `inlinematch`'s alone. They would apply
      to `inline` on the BEAM and natively, where neither has been measured;
      the BEAM's and native's goldens pin `inline`'s output, so it is their
      own piece of work.
- [ ] **A block that binds a written name is still a function on node**
      (D796, `m3-js-inline.md` §JI7): D793 writes a `let`'s block as
      statements only when every name it binds is one the passes made; the
      front end still makes and calls 221 functions in place, among them the
      blocks that bind a name someone wrote (`Just b ->`) or make a closure,
      not counted apart. Taking the first needs every
      local bound once in a definition, which nothing promises: a specialized
      witness method keeps its names (D780). Not measured; revisit if a
      profile shows them.
- [ ] **A regular-file call on `os` holds the scheduler for as long as it
      takes** (`m3-os.md` §OS4): 1 ms for a cold 1.3 MB file and 80 ms for
      100 MB, and indefinitely on a stalled network filesystem. A worker
      thread is the way out, at 7 µs a call where in place is 1.1. Revisit
      when a program shows the latency.
      *§OS19 adds a case: a FIFO or a device opened with `Os.File.open`
      blocks the scheduler in `open` and in every `read`, for as long as no
      writer comes, since `Os.File` makes every call in place. A pipe
      `Os.Process` makes waits in `poll` (D527); one found in the file
      system does not. `O_NONBLOCK` and a `geng_io_wait` on `EAGAIN` when
      `fstat` says it is not a regular file is the way out.*
      *§OS20 builds half of it: `Os.File.read` and `write` wait in `poll` on
      `EAGAIN` for any handle. What is left is `open` making a FIFO's
      descriptor non-blocking.*
      *§OS24 builds that, D775: `open` is non-blocking, a FIFO's handle is a
      pipe whose read waits first, and an open to write retries on a timer
      until a reader comes (`accept/os-fifo`). What is left of the FIFO is
      `readFile`, `writeFile`, `appendFile` and `copy`, which still open and
      read in place; the rest of the item, a regular file's latency, stands.*
- [ ] **A Geng walk of `/usr/include` on `os` is 1.6× C's** (`m3-os.md`
      §OS19): 85 ms against `fsops.c`'s 54, and 5.5× faster than node's
      `FileSystem` (470 ms). 78% of its samples are in the kernel, and it
      allocates a block for each of 7,576 files where the C reuses one
      buffer. Not looked at further.
- [ ] **gcc is 1.5× clang on `split` and `word_count`, and 2× on `fib`**
      (§NA32.1). Not looked at.
- [ ] **Allocating inline from Boehm's free lists** (§NA32.4): 7% on
      `MapSum` with interior pointers off, nothing with them on. Not built;
      revisit with a collector change.
- [x] **`geng test` on a native project** (§NA28) still builds through the
      binary's own backend, which has none for native. *Built 2026-10-17
      (`m3-closeout.md` §CL13, D759, D764).*
- [x] **§NA16 step 7: `c` rows for a package's externs**, and the three cases
      §NA4 named. *Built 2026-09-28 (§NA31): a type variable at a row crosses
      as a slot (D515), a `Handle` holding a Geng value is a boxed slot that
      `Low` opens at the use's shape (D516), and `Log` writes node's line
      natively (D517). `inbound-round-trip`, `outbound-round-trip` and
      `log-lines` pass on `geng-c`, `log-lines`' standard error included, and
      `inbound-native-shape-crash` holds the shape check.*
- [x] **A `c` row handed a Geng function** (§NA31) has only `core`'s
      `geng_call_*`, for the constructors `core`'s rows build answers with.
      The general way is D507's adapters. No row outside `core` takes a
      function yet; the first that does builds it.
      *Built 2026-10-17, D757 (`m3-closeout.md` §CL9): every function a `c`
      row takes is followed by its adapter, and `geng_call` replaces the
      four `geng_call_*`.*
- [x] **Source rows for gdb, perf and gcov on native** (§NA29). Surveyed
      2026-09-28 with a prototype (`bench/line-survey/`). *Built the same day
      (§NA30, D511–D514): `#line` always, `--debug-info` for `-g` and the kept
      build directory, `-ffile-prefix-map` to real files, and the call site's
      span kept by `Core.Pass.Inline`.*
- [ ] **A gdb plugin for Geng** (§NA29.8 item 6): the names a person sees
      (`g_app__Main__fib`, `v_n_P0`), values (`void *`), the scheduler's
      frames, a process's pending steps. A survey first.
- [ ] **Coverage in Geng's terms** (§NA29.5): gcov marks a covered `when` as
      partly covered, for the `incomplete match` arm the C has. Per `when` arm,
      as a Core pass on every target. A survey first.
- [ ] **One application, two targets** (§NA28). A manifest chooses one target
      and runtime, and the platform package follows; a program on `core` alone
      builds for `js` and `native` both. Two manifests over one source tree
      work today (measured); K8's `--target` is not built and would have to
      carry the runtime and the platform dependency with it. Gilbert to decide.
      *Decided 2026-09-28 as D519 (§NA34): `runtimes = [...]` lists what can
      be built, `[runtime.R]` tables carry each runtime's source directories
      and dependencies, one lock resolves them all, and `--runtime`,
      `GENG_RUNTIME` or a single listed runtime chooses. To build.*
- [x] **§NA16 step 6's first part: the runtime.** *Built 2026-09-27
      (§NA24): §E18's scheduler in C, `TaskOp`, `core`'s ten `c` rows, Boehm
      and D489's thread; `geng-c` compiles every case under UBSan and runs it,
      118 of 118.*
- [x] **A native twin of `main-crash-exit-status` and a case that recurses ten
      million deep** (D489's floor and crash, settled with the corpus). The
      guard is measured (§NA24) but not yet a corpus case, and D489 says the
      message's text is settled with those cases.
      *The twin is built (`accept/os-stack-crash`, D532), with the text as it
      stands. The ten-million-deep floor is not.* *It is, 2026-10-17
      (§CL10): `accept/recursion-ten-million`, on the targets with the
      `deep-stack` feature, native and the BEAM.*
- [x] **`Debug.log` on native** reaches a kernel reference (`Gren.Kernel.Debug.log`)
      that `Low` refuses; no native case calls it yet (the logging cases need
      `node`). `geng_debug_log` is in the runtime for it.
      *Built 2026-10-09 as D640 (`m3-sweep.md` §SW24): `Debug.log` reaches
      C13's `debug_log`, a primitive on every backend, which writes the line
      on standard error everywhere; the BEAM had refused it too.*
- [x] **A stack crash on native loses what `Console.write` buffered**
      (§NA26). `core`'s `c` rows write through stdio where §NA6 said
      `write(2)`, and D489's fault handler ends with `_exit(1)`, which does not
      flush: to a file or pipe, `main-crash-exit-status`'s line is lost, to a
      terminal it is kept. Measured 2026-09-28. Not decided: `write(2)`, line
      buffering, or a buffer of the runtime's own the handler can write out.
      Settled with D489's floor and crash cases.
      *Built 2026-09-29 as D532 (`m3-os.md` §OS15): `Console` is `write(2)`,
      and `accept/os-stack-crash` holds it through a pipe. 100,000 short
      lines take 95–145 ms where stdio took 52–57 (node 191–249).*
- [ ] **`Os.setExitCode` takes an `Int` or a `UInt8`** (§NA27, D509). Built
      2026-09-28 as a stopgap with `Int`, node's and the BEAM's type, which a
      POSIX parent sees mod 256 (Go's `os.Exit` does the same, measured). To
      be decided, with where `setExitCode` lives, by the `os` survey (§NA16
      step 9).
      *Where it lives is settled: `Os.Env.setExitCode`, beside
      `exitWithCode`, which takes an `Int` too (§OS18, D534). The width is
      still open.*

### M3 — the compile sweep, Family B (`m3-sweep.md` §SW30)

- [x] **Native and the BEAM refuse a Core term about 1,000 deep** (§SW30.2
      item 1): *done, D645 (§SW31): the backend runs on a worker thread with a
      1 GiB stack, and a crash there is a report.* an `else if` chain, a sum, a `|>` chain or a `let` of 1,000
      definitions (each using the one before, or independent and all used)
      gives `app.Probe.corepb: byte 10: StackExhausted`, since `protobuf`'s
      decoder recurses on node's default stack. `Geng.Core.Wire`'s conversion
      runs outside `Decode.run`'s guard and once ended a build with node's
      uncaught trace instead. Leaning: the backend in a `Worker` with
      `resourceLimits.stackSizeMb`, the conversion inside the same guard;
      a reader with its own stack later. To decide.
- [ ] **The fork's JS writes a `when` over `Int` or `String` literals as
      nested `if` blocks** (§SW30.2 item 2): *the fork's half done, D651
      (§SW31): an alternative that ends is followed by the next, not nested,
      which flattens `else if` chains too. Left: the `+` and `|>` chains.* node refuses the program at
      4,000 branches, where stock emits a `switch` and runs it. Fix: a
      `switch`. The `else if` chain, `+` and `|>` chains nest in stock too
      (`docs/upstream/compiler-long-chains-overflow-node.md`, not filed); a
      fix here would emit them flat, as that report says.
- [x] **Derived `Ord` is quadratic in a type's constructors, and a private
      type derives it unasked** (§SW30.2 item 3): *done, D650 (§SW31): past
      sixteen constructors, a derived index.* a private type of 1,000
      variants takes the front end past 4 GB; made abstract, 3.4 s and
      146 MB. Fix: a derived `index` of one branch per constructor, compared
      where two values' constructors differ.
- [x] **Natively, `==` on a type nested more than 16 deep is refused**
      (§SW30.2 item 4): *done, D649 (§SW31): the cap is a growth rule, since a
      nested type's derived `Eq` is polymorphic recursion the type checker
      allows.* `Specialize.hs`'s `depthCap`, kept for polymorphic
      recursion, which the type checker refuses (`m2-beam-toptier.md`
      §TT43.5). Leaning: drop the cap.
- [x] **The front end is super-linear where stock is flat** (§SW30.2 item
      5): *done, D686–D690 (§SW40): a profiled build put it in the Core
      encoder's lists and its walk of every type occurrence, `Core.Order`'s
      Kahn loop, `witnessNameOf` and stock's `addLocals`; every row is linear
      but the per-node types, below, and 64,000 declarations take 3.4 s where
      stock takes 79.* a 1,000-field record update 14.9 s and 2 GB (stock 0.3 s), a type
      256 deep 20.9 s, arrays and records nested 256 deep 6.5–7.7 s, a
      4,000-branch `if` chain 21.2 s, a 16,000-term sum 83 s, a 256-module
      mesh 12.1 s. The Core written is small, so the time is before it. Next
      step: a profiled build of the compiler.
- [x] **Every expression's type is a copy of its own** (§SW40.6): a type
      of size s at n nodes costs n·s in `Type.toNodeTypes`, the lowering and
      the encoder, in time and memory. A 4,000-field record update 9.1 s and
      5.8 GB, a type 4,096 deep 23.6 s and 3.9 GB, records nested 4,096 deep
      past 6 GB; stock takes 0.35 s and 0.30 s for the first two. A design question about
      `m1a-node-types.md`'s representation. Leaning: intern Core types into
      a table at the lowering, as the wire format already does (D94), and
      carry indices.
      *Decided 2026-10-12 (§SW41.1): D692, the leaning — Core types interned
      into a table at the lowering and carried as indices. Not built; it
      starts as a design section.*
      *Designed 2026-10-16 (`m3-sweep.md` §SW44): measured again after
      §SW40 and §SW41, the front end costs n·s in `toNodeTypes`, the
      lowering and the encoder, and `type-depth`'s passes in `Specialize`'s
      witness keys (60.4 s at 1,024). The lean is to intern in place, a
      `Core.Type` carrying its id and height behind pattern synonyms,
      rather than indices in the AST. Four questions wait on Gilbert
      (§SW44.5).*
      *Built 2026-10-16, D743–D746 (§SW44.6–§SW44.8): interned in place,
      one process-wide table, a `Data.Map`, `Specialize`'s witnesses with
      it. `type-depth`'s and `nesting`'s front ends are linear and off
      `expected.tsv`; what is left is the two items below.*
      *Both built 2026-10-16, D747–D749 (§SW45).*
- [x] **The `geng` binary every build runs is `-O0`** (§SW40.1, §SW40.6):
      *done, D691 (§SW41.1): `devbox run build` builds `-O2`, as a release
      is built, and `devbox run build-dev` the `-O0` one; the non-dev build
      had not compiled since §I20, and does. A clean build is 89 s where
      `-O0`'s is 33.* `devbox run build` builds `-f dev`, 5 to 7 times slower than `-O2`
      (fixed cost 2.14 s against 0.30 s, a 64,000-branch `if` chain 20.1 s
      against 3.8 s). Whether the gates and a user's build go to `-O2`, at
      the cost of the build's time, is Gilbert's to decide.
- [ ] **`module-mesh` costs the fork 3 times stock's** (§SW40.4): 15.0 s at
      1,024 modules where stock takes 4.75 s, linear in the source; the
      difference is a constant per import, each import's instance closure
      unioned (D122). Not pursued.
- [x] **The Core passes are super-linear on branches and chains** (§SW30.2
      item 6): *done, D693–D695 (§SW41): after §SW40 only `when` was left,
      in the Case pass's edges, path choice and leaf lookup (D693), and the
      front end's pattern checks, stock's `Nitpick.PatternMatches` (D694),
      and the derived `Ord`'s walk of every constructor (D695); a `when` of
      64,000 branches builds in about 1 s in each stage.* a `when` of 4,000 `Int` branches 13.1 s and 16,000 past
      120 s; 1,000 nested-pattern branches 11.8 s. Same next step.
- [ ] **Keeping programs linear, in Gilbert's order** (2026-10-12,
      §SW41.7): Geng makes a quadratic easy to write, an `Array` grown in a
      loop above all. The order, each its own piece of work:
      1. §SW30.2 item 6 — *done, above.*
      2. The survey for D656's pass, an `Array` a loop only appends to
         rewritten to an `Array.Builder`, below ("Building an array by
         `pushLast` in a loop"), with D655's native spare capacity.
         *Surveyed 2026-10-12, D696 (`m3-pushlast.md`); Gilbert answered
         five of §PL8's six (§PL9): D697, the pass takes rules A and B;
         D698, D655 withdrawn; D699, D700, D701. §PL8.2, the
         `Parser.loop` and library-fold cases, is open: their shapes and
         the approaches that could cover them are to be gone over first.*
         *Landed 2026-10-13 and 2026-10-14 (`m3-pushlast.md` §PL15–§PL17,
         §PL21): the slice natively and on JavaScript, D699's popped slot
         on every target, and the BEAM's `Array` a tree once it grows
         (D715), which leaves only a fork and a drop-then-push quadratic,
         natively and on JavaScript (D708).*
      3. A scaling gate counted in work, not time: each sweep probe and
         ported suite at n and 4n, the native runtime's bytes allocated and
         copied, failing when the ratio is well past 4.
         *Surveyed 2026-10-15, D725 (`m3-scaling.md`): bytes allocated
         natively repeat to the byte and instructions to a median 0.13–2.2%,
         where time spreads 3–5% and up to 85%; at sizes whose largest point
         takes 0.5 s, one run each, two steps past a bound of 6 flag no
         linear series of about 890 on three targets and both quadratic
         canaries, in 2–4 minutes a target. Bytes cannot see a quadratic
         that allocates nothing (`canary/member-scan`); the suites take no
         size. Six questions wait on Gilbert (§SG9).*
         *Decided 2026-10-15 (§SG9.1) as the leanings: D726 the gate on
         instructions and bytes, D727 the counter lands, D728 the `source`
         family's front end, passes and formatter, D729 the suites out, D730
         the canaries, D731 the probes' keys.*
         *Built 2026-10-15 (§SG10): `harness/scaling.py`, the twelfth gate,
         judges 1,377 counts over 936 series in 411 s alone and 1,279 s
         beside the other gates, and raises its 17 expected flags; the
         counter is in the runtime.*
      4. A `let` binding read by one branch moved into it (pure, so the
         meaning is the same but for where a crash happens), and a warning
         where an `Array` accumulator grows in a loop D656's pass did not
         rewrite. *The warning is withdrawn, D719 (`m3-pushlast.md`
         §PL21): Gilbert wants no compiler warnings about cost. The
         float-in stays.*
         *Surveyed 2026-10-23 (`m3-floatin.md`, D878): a prototype moving a
         pure binding into the one branch that reads it, through `let`s, a
         scrutinee and the operands evaluated once, makes `performance.md`'s
         fork linear natively and on node (0.888 s and 27.6 s at 80,000 to
         0.042 and 0.067) at no measurable cost to `geng fmt`; it never moves
         a binding that can reach a `debug_log` or calls a local function.
         Today's code has no fork for it; 521 bindings move. Renaming a
         binding does not make the fork linear, as `performance.md` said; the
         sentence is corrected. Six questions for Gilbert, §FI9.*
         *Built 2026-10-23 (`m3-floatin.md` §FI11, §FI12, D879–D884):
         `Core.Pass.FloatIn`, `floatin` in every target's defaults; a
         binding moves or goes only when evaluating it can reach no
         `debug_log` (C2, amended), the cases `accept/float-in` and
         `accept/float-in-barrier`, and `library/array-branch` in the
         scaling gate. The JavaScript backend's `let` in an expression is
         registered under M3's close-out.*
      5. An audit of `core` for operations dearer than they look, with each
         function's cost in its documentation (C7 promises none), and a
         scaling assertion for users in `gren-unit-node`.
         *Surveyed 2026-10-16, D750 (`m3-cost.md`): twelve operations
         measured quadratic in a loop on some target where the name says
         otherwise (`Array.set`, `remove 0`, `insert 0`, `++` on the BEAM,
         `Builder.toArray`, `Dict.count`, `Set.diff`, `String.slice` and its
         family, `firstIndexOfFrom`, `startsWith`, `endsWith`,
         `Json.Decode.field`, nested `inspect`, `Bytes.flatten`); eight doc
         comments state a cost, one of them wrong since D715, and C7's table
         is stale. `string-scan` and `string-graphemes` had never measured
         their operations (§CO2), repaired. No target exposes a work count
         to a program. Six questions wait on Gilbert (§CO8).*
         *Decided 2026-10-16 (§CO9), D751–D756: every function's cost in its
         doc comment, six fixes, `Array.Builder.set` and `get`, a work
         count per target for the assertion (reductions, CPU time), the
         assertion in `gren-lang/test`, the sweep's variants by name.*
         *Built 2026-10-16 and 2026-10-17 (§CO10–§CO14): D756 the sweep's
         variants by name; D752's six fixes; D753 `Array.Builder.set`, `get`
         and `length`; D754 `Process.work` and D755 `Test.Scaling`; D751 a
         cost sentence on every exposed function, 638 of them. What is left
         is registered: the quadratic `core-loops` series D750's rows hold,
         `inspect` nested on the BEAM, and an extern builder at an unboxed
         type natively.*

      *2026-10-14, D721 (`m3-pushlast.md` §PL21): steps 3 and 5 are how a
      user finds a quadratic; there is no report on request.*
      *Amended 2026-10-25, D917 (`m4-unique.md` §UQ13): a report on request
      is added beside measuring, never a warning; its form is
      `m4-unique-questions.md` Q1, "The report", built with D913's pass.*
- [x] **The `pushlast` canary is linear on every target** (`m3-scaling.md`
      §SG8.1, 2026-10-15): since D703 and D715, `canary/pushlast` grows
      linearly natively, on node and on the BEAM, and its three
      `must_flag` rows cannot hold, so `./sweep.py canaries` fails on it.
      Decided, D730 (§SG9.1): it becomes a control (`must_not_flag`), and
      `canary/member-scan`, added with the survey, holds a quadratic on
      every target with `set-union` `acc-first`. *Done (§SG10.1).*
- [x] **Four sweep probes' keys are sorted below 132,107** (`m3-scaling.md`
      §SG8.2, 2026-10-15): `dict-class-key`, `dict-ops`, `set-ops` and
      `dict-build`'s `random` order take `modBy 16777213 (i * 127)`, which does not wrap below
      i = 132,107, so their points to 64,000 are over ascending keys and
      from 256,000 over interleaved ones; `remove-asc` allocates 116 bytes
      an element at 64,000 and 700 at 256,000. Decided, D731 (§SG9.1): a
      permutation shuffled at every size, and those probes swept again.
      *Done (§SG10.1): 27 `growth-time` flags past n log n, natively at
      slopes 1.40–1.51, where the instructions grow ×4.19 a step and the
      time ×6.0: a random walk of a large tree misses the caches. Stock
      times out at 256,000 on `keys`, `values` and `toArray`.*
- [x] **Native: every minor collection scans the whole C stack**
      (`m3-scaling.md` §SG10.3, 2026-10-15): a recursion of depth d that
      allocates in proportion to d costs d² in instructions. The native
      formatter on `nesting` `parens` at 4,096 runs 217 minors and 9.74
      billion instructions with the default nursery, 13 and 1.72 billion with
      64 MB, the same bytes; the step to it is ×12.6 and ×10.5, so something
      else grows too. Five `source` series are on the scaling gate's
      known-open list for it. Fix: a scan that stops where the last one
      did (a stack barrier), or roots off the C stack.
      *Surveyed 2026-10-15, D732 (`m3-scaling.md` §SG11): the premise is
      spent. The stack scan is 2.5% of that run, and D561 already sizes the
      budget to it; the d² is the pinned objects, whose kept chunks are
      walked header by header twice at every minor, one filler for each
      dead object, and every candidate word sorted. Merging the fillers and
      a bit set for the candidates take `parens` at 4,096 from 9.74 to 2.63
      billion instructions and at 16,384 from 159.5 to 29.5; cutting
      Boehm's `GC_arrays`, 1.17 MB, out of the statics every minor scans
      takes ordinary formatting from 21.1 to 14.4 billion (1.50 s to 1.13);
      counting pinned bytes in the budget keeps `comments` `nested` under
      the bound. Patches in `bench/scaling/stackscan/`, none applied; four
      questions for Gilbert (§SG11.6).*
      *Done 2026-10-15, D733–D735 (§SG11.7): merging the fillers, the bit
      set, `GC_arrays` out of the statics and pinned bytes in the budget,
      in one runtime change. §SG10.3's five series pass the gate and are off
      its known-open list; `parens` at 4,096 takes 2.25 billion instructions.*
- [ ] **Native: a minor collection walks every pinned object again**
      (`m3-scaling.md` §SG11.7, D737, 2026-10-15): a recursion that keeps a
      young object on every frame pins them all, and since D735 the minors
      fall about ×3 apart in depth, each walking every pinned frame. The
      total is linear, but `depth/alloc-recursion` `array` costs 208–416
      instructions a frame depending on where the last minor fell (684–1,382
      before D733), and the gate stepped by 2× read the saw as 7.76 and
      7.78. D737 steps the probe by 4×, where it passes at 7.77 and 3.22. A
      fix would be a minor that skips pinned objects holding no young
      pointer, which needs the write barrier to remember stores into pinned
      chunks. Unsurveyed and unmeasured. *2026-10-16, D739 (`m3-sweep.md`
      §SW42): it lined up again on `source/type-depth`'s `fmt-native`
      instructions, 6.13 and 6.79, after D738's parser, which with a 4 GB
      nursery is 2–3% cheaper at every size. That series is on
      `expected.tsv` until this is fixed.* *2026-10-16, D742 (§SW43): it is
      off again. D741 took the d² out under it, and with the default nursery
      it steps 5.94 and 5.45; the saw is still there.* *2026-10-23, D885
      (`m3-floatin.md` §FI12): the float-in's build stepped 6.50 and 6.18
      there, and the build without it 6.63 and 5.60; with a 4 GB nursery
      both are ×4. From 64 every step is 5.6–6.6, so the series is judged
      from 16, where the first step is 4.2–4.5.*
- [x] **The formatter writes a comment from inside `@extern(` before the
      attribute, where it does not parse** (`m3-sweep.md` §SW42,
      2026-10-16): *done, D740 (§SW43): an `@extern` row's leaf was at its
      language's row, so a comment of two rows written before the language
      ended on the leaf's row and glued in front of it; `compiler-common`'s
      `ExternImpl` now carries where its `@` is, and the leaf is there.*
      `fmt-fuzz`'s `fuzz-idempotency`, splicing `{- ¤` ⏎
      `second row -}` after `@extern(` on `ExternDeclaration.dirty.geng`'s
      line 8 (`./repro.py ExternDeclaration.dirty.geng multi 143`), gets
      `{- ¤` ⏎ `second row -} @extern(js, "Console", "write")` from the
      first pass, which the second refuses: a declaration starts at column 1.
      It is the same without D738. The gate last passed on 2026-10-11, before
      D685 (§SW39), the likely cause; not bisected. Until it is fixed,
      `fmt-fuzz` fails on this one finding.
- [x] **The formatter's `exprAlwaysBreaks` is d² on nesting**
      (`m3-scaling.md` §SG11.1, 2026-10-15): *done, D741 (§SW43): the
      insertion answers it as it recurses, each construct from its
      children's; with no minor collection `nesting` `array` steps ×3.92 from
      1,024 to 4,096 and `parens` ×3.91, and at 4,096 take 0.61 and 0.46
      billion instructions where they took 1.88 and 0.96.* `gren-format-lib`'s
      `InsertExpressions.exprAlwaysBreaks` recurses over the whole subtree
      and is called at every level, so with no minor collection at all (a
      400 MB nursery) the native formatter on `nesting` `array` steps ×8.8
      from 1,024 to 4,096, `exprAlwaysBreaks` going from 51 to 799 million
      instructions and `Array.findFirst`'s helper from 28 to 469. Past the
      scaling gate's sizes; node's driver was not measured at these sizes.
- [x] **A record's access keeps its row alive** (`m3-sweep.md` §SW44.7,
      2026-10-16): *done, D747 (§SW45.1): the subject is checked against a
      variable of its own, made the record type first, so its node records
      the whole record; `records` `update`'s front end at 4,000 takes 0.79 s
      and 70 MB resident where it took 5.07 s and 1.28 GB, and at 16,000,
      past the 12 GB cap before, 1.85 s. Seven bad accesses print the same
      errors before and after.* Each `x.f` on an n-field record records its subject's
      type as `{ row | f : a }`, and the row, the other n-1 fields, is a
      solver variable of its own, so the node types hold n rows of n-1
      fields until the lowering is done. After D743 `records` `update` at
      4,000 still takes several seconds and over a gigabyte, n² in the
      solver's graph and not in what is built from it. Recording the
      subject at a variable of its own would let the rows go; it changes
      constraint generation, which an error message can show. Unmeasured
      beyond that.
- [x] **`Specialize` writes each copy's witness out whole** (`m3-sweep.md`
      §SW44.7, D746, 2026-10-16): *done, D748 and D749 (§SW45.2): a witness
      applied to witnesses is one node until `rewrite` names its copy, the
      top-level keys are held by ids, and a nested witness is fingerprinted
      as the key it is, which renames the copies that have one;
      `type-depth`'s passes at 4,096 take 1.56 s where they took 169 s, and
      are linear.* Before `rewrite`, a copy's body holds its
      witness as a chain as deep as its type, every node typed with the
      generic parameter's type, so `retype` substitutes and interns into
      each; and a copy's name is a fingerprint of its whole witness, which
      names in output depend on. `type-depth`'s passes are n², on
      `expected.tsv` as D746. A body could hold its nested witnesses by
      their copies' names from the start.
- [x] **Natively, an extern's builder at an unboxed type is called through the
      wrong function type** (`m3-cost.md` §CO13, 2026-10-16): `Process.work`
      was first `workWith identity`, with `workWith : (Int64 -> a) -> Task x
      a`, and natively the C row calls its builder as `geng_call_I8`, a
      function from an `int64_t` to a boxed `void *`, while `identity`
      specialized at `Int64` answers the integer itself; UBSan refused the
      call (`call to function g_core__Basics__identity_dkI8 through pointer to
      incorrect function type`). Every `core` extern's builder makes a
      constructor, as `Time.now`'s makes a `Posix`, which is boxed, so nothing
      shipped meets it, and `Process.work` builds a `Work` now. Nothing checks
      that a builder answers a boxed type; the backend could box at the call,
      or the type checker could refuse the instantiation. Not looked into.
      *Wrong, 2026-10-17 (`m3-closeout.md` §CL2): shipped `core` meets it.
      `Time.every` hands its row `\millis -> tagger (Posix millis)` at the
      user's `msg`, and into a `Source Float` natively at `-O2` it delivers
      `6.8e-310` where node gives `1792233213579.0`, with no error; UBSan
      refuses every unboxed `msg`, and a user's own row reaches it too. The
      type checker cannot refuse it, since only `Mono` knows the type;
      boxing at the call through D507's adapter is the fix §CL6 leans to.*
      *Fixed 2026-10-17, D757 (`m3-closeout.md` §CL9), and held by
      `accept/extern-builder-unboxed`.*
- [ ] **`inspect` of a nested value is still super-linear on the BEAM**
      (`m3-cost.md` §CO10, 2026-10-16): after D752's scan, `core-loops`
      `inspect-nested` steps ×4 natively and on node and on the BEAM 2.8,
      5.0, 10.1 from 16,000 to 1,024,000 (a value 10,240 deep, 0.55 s). The
      rendering is built by `"(" ++ r ++ ")"` and `"Nest " ++` at each level,
      so the BEAM's two-part string appends are the likely rest. Not looked
      into.
- [ ] **A reject case's two streams can come out in either order under
      load** (`m3-cost.md` §CO10, 2026-10-16): beside the other gates,
      `run` read `reject/negative-literal-pattern` on `geng-hs` with
      `Compiling ...` where the recording has `Detected problems in 1
      module.`, and alone it passes three runs of three. The harness joins
      the compiler's stdout and stderr, whose order under load is not the
      program's to keep. Seen once. Seen again beside the gates of D788
      (`m3-closeout.md` §CL29), `reject/escape-surrogate` on `geng-hs`
      without its closing `Detected problems in 1 module.`, which passes
      alone.
- [x] **Two BEAM runtime rules fail under load** (`m3-sweep.md` §SW45.3,
      2026-10-16): beside the other eleven gates, `geng_rt_rules`' "sys
      during a declared sleep is answered, and the sleep still ends" got
      `{'EXIT',{normal,{sys,get_state,…}}}` and "a parent's shutdown: the
      tree releases and exits shutdown, unreported" got its tree's
      `{ok,done}` reported; `harness/beam.py` alone holds all 111 rows. A
      race in the rows' timing or in the runtime, not looked into. Seen
      once, and again, both rows, beside the gates of D788 (`m3-closeout.md`
      §CL29), where `harness/beam.py` alone held all 111 three runs of
      three. Seen a third time beside the gates of D790 (`m3-closeout.md`
      §CL31.4) with two more of the same family: "sys during a sleep made
      in place is answered, and the sleep still ends" and "sys during a
      direct function's call is answered, and the ordinary start takes the
      reply"; alone all 111 hold. A fourth time beside the gates of D893
      (`m4-puritty.md` §VA3.3), all four rows at once, each getting a
      neighbouring row's answer (one wanted `{ok,42}` and got `{ok,done}`,
      the next the reverse); alone all hold. A fifth, the same four,
      beside the gates of D894 (§VA4.3), and a sixth beside D895's
      (§VA5.3): on every full run of the gates since D893, so no longer
      rare
      **Closed** (`m2-beam-toptier.md` §TT48, 2026-10-23): one late row and
      three that read its answer. The rows share a mailbox, and "sys during
      a sleep made in place", with a 200 ms nap, left its tree's report there
      when it ran late; each `{reported, _}` reader after it took the one
      before's. A row's leftovers are now dropped when it is done, and the
      two naps are 1 s. All 111 held beside the gates.
- [x] **`accept/os-signal` reads SIGUSR1 still blocked after `stop` under
      load** (`m2-beam-toptier.md` §TT48.3, 2026-10-23): beside the gates,
      `optimize` on `geng-c` printed `threads blocking SIGUSR1 after stop: 2
      of 2` where 1 of 2 is recorded; alone it holds eight runs of eight. The
      line reads each thread's `SigBlk` from `/proc` right after
      `Signal.stop`, so either the unblock (D896, `m4-puritty.md` §VA5.2)
      lands after `stop` answers, or the read beats it. Seen once.
      **Closed** (`m4-puritty.md` §VA5.5, 2026-10-23): the read. glibc's
      `posix_spawn` blocks every signal on the program's thread until the
      shell it starts has `exec`'d, and under load the shell read that mask
      (4 of 300 in a C reproduction, 0 idle). The case now waits until no
      thread blocks `SIGSEGV`, which only that window does; `stop` was right.
- [ ] **A line past 65,535 columns does not parse** (`m3-sweep.md` §SW45.3,
      2026-10-16): `Parse.Primitives` keeps rows and columns as `Word16`, as
      stock does, so `type-depth` at 8,192, whose annotation is one line of
      about 65,500 columns, fails with a missing `)` at column 3, before and
      after D747–D749. A file past 65,535 rows is presumably the same.
      Upstream has it open as `gren-lang/compiler#147` ("parsing long
      single-line array literals fails", after `elm/compiler#2281`), so no
      report is written. Not measured further.
- [ ] **The formatter's access chain copies its text at every link**
      (`m3-sweep.md` §SW43, 2026-10-16): `InsertExpressions.insertAccess`
      maps `.a` onto the base's last leaf, so `x.a.a.…` n links long is n
      strings of growing length, d² in characters. On `nesting` `record` at
      4,096, whose probe reads `x` back through 4,096 accessors, it is a
      fifth of the native formatter's samples, and with no minor the series
      steps ×4.96 from 1,024 to 4,096 where `array` and `parens` step ×3.9.
      Collecting the chain's accessors and writing them once would fix it,
      but a bracketed base glues each link as its own `Glue` node, which
      comment placement reads, so the shape is not the fix's to change
      unasked. The scaling gate does not flag it at the sizes it runs.
- [ ] **Two canaries no longer show their defect** (`m3-scaling.md`
      §SG10.2, 2026-10-15): since D703, `nursery-record` with `d592.patch`
      out is 7.7 MB natively against node's 54–58, and `fmt-wide`'s
      formatter from before D591 and D594 is linear; both are
      `open_question` until a program shows D592 and an old quadratic of
      the formatter again.
- [ ] **The front end's bytes grow faster than the depth of nested parentheses**:
      274 MB for 4,096 of them, 8.9 times what 1,024 take (`m6-jvm.md` §JV22). On
      `main` as well. What allocates it was not looked into.
- [ ] **The node formatter driver cannot see `comments` `line`'s
      quadratic** (`m3-scaling.md` §SG10.4, 2026-10-15): natively the
      series steps [14.01, 17.7] in instructions, on node [2.6, 1.9] at
      16,000 in 2.4 s. Why node's driver does not grow was not looked into;
      the gate holds the quadratic on the native driver alone. *2026-10-17
      (`m3-remset.md` §RS4): node's user instructions do grow, 8.5, 16.6,
      34.6 and 102 billion at 4,000 to 64,000, and its wall clock more (0.43
      to 49.9 s); the native fix leaves native's own instructions quadratic
      (1.0 to 211 billion), the formatter's copying.*
- [x] **A native build grows on `nesting` `lambda` and `if-chain` where the
      front end and the passes do not** (`m3-scaling.md` §SG6, 2026-10-15):
      the Haskell binary's bytes in a native `geng make` step ×7.5 then
      ×11.9 on `nesting` `lambda` from 16, and ×9.2 on `if-chain` from
      1,000, while the same programs' front end and passes stay under ×6.
      Which of the native target's passes grows was not looked into.
      *Located 2026-10-19 (`m3-closeout.md` §CL19.3): the `inline` pass,
      ×8.3 with it and ×4.1 without on `if-chain`; part of it is `thinned`'s
      `freeLocals` and whole comparison at every case (guarding them took
      4.26 GB to 2.80 at 4,000, ×6.6); the rest not located. How to fix it
      waits on Gilbert.* *Fixed 2026-10-19, D780 (`m3-closeout.md` §CL20.2):
      `thinned` leaves a pattern that binds nothing, and a large lambda
      applied in place that no argument can fold into keeps its body; the
      ×6.6 was a size-2 build that also rebuilt the packages, and the guard
      alone gives ×4.06. `if-chain` ×4.06 and `nesting` `lambda` ×5.1 for
      ×5 the levels. The applied lambda's parameters are kept only where the
      definition binds each once: `record-witness-deep` caught a copy
      shadowing its own copy. The scaling gate's new `native-make` stage holds
      both, and found `mono` quadratic on `nesting` `record` and `array`,
      fixed too (§CL20.4).*
- [x] **`mono` rebuilds every node's type, closed or not** (`m3-closeout.md`
      §CL20.4, 2026-10-19): `closeT` walked and re-interned a whole type at
      every node, n² on a record or array nested n deep, `record` 0.68 GB
      to 10.0 from 1,024 to 4,096. *Fixed the same day, D780: a closed type
      is answered as it is. ×4.2 on both.*
- [x] **Natively, a `when`'s labels are checked against every arm before
      them** (`m3-closeout.md` §CL20.5, 2026-10-19): `when` on `Int` and
      `String` stepped ×6.55 and ×12.41 in a native build's instructions
      from 4,000 branches, 84% of the backend in `Low`'s `Array.any` over the
      arms so far. *Fixed the same day, D780: an `Int`, `Char` or `String`
      label is looked up in a set. 64,000 branches 18.1 s to 4.8.*
- [x] **Natively, a record update's lowering is quadratic in its fields**
      (`m3-closeout.md` §CL20.5, 2026-10-19): `records` `update`, one
      update of every field of an n-field record, takes a native build's
      instructions 1.7 and 13.2 billion above size 2 at 250 and 1,000, and
      at 4,000 the backend's worker runs out of heap after 23 s. The binary's
      bytes are linear, so it is `Low` or `Print`: a flat constructor's
      update looks every layout field up in the updated fields with
      `findFirst`, and the fields' reads may search the layout too. Not
      located further. JavaScript builds it.
      *Fixed 2026-10-19, D781 (`m3-closeout.md` §CL21): it was the struct's
      name, every field spelled, written at each read, 9.48 MB of C at
      1,000. Past 64 characters the name is a hash, and a name given two
      layouts is an `#error`; 0.49 MB at 1,000, and 4,000 builds in 18.9 s.
      The O(n) left at each read is the next item.*
- [ ] **Natively, a record field read rebuilds the record's layout and name**
      (`m3-closeout.md` §CL21.3, D781's option B): `Low` builds the layout
      from the record's type and `Print` spells the struct name from it at
      every read, O(n) a read, so `records` `update` stays quadratic in
      instructions: 3.4, 18.1 and 259.8 billion above size 2 at 250, 1,000
      and 4,000 (×5.4, ×14.4). Fix: give a record type an identity, a key
      from the wire's type table or a fingerprint made when the type is
      decoded, and key a table of layouts and names built once. That changes
      `Geng.Core`'s `TRecord` and its ten or so constructions in `core-wire`,
      the C backend and the BEAM backend; the hard part is a cheap collision
      check across modules. `native-make` for the series is unjudged until
      then.
- [x] **Natively, a 4,096,000-line string literal exhausts the backend's
      heap** (§CL20.5, 2026-10-19): `strings` `multiline` is linear in the
      native build up to 1,024,000 lines (7.4 s), and at 4,096,000 the
      worker stops on node's heap limit, where `escapes` at the same size
      builds in 8.2 s. A limit, not a growth, and JavaScript builds it.
      *Fixed 2026-10-19, D782 (`m3-closeout.md` §CL22): it was a growth.
      The heap needed went ×6.7 for ×4 of literal, 610 MB to 4,114, since
      `String.join` on JavaScript was a rope of one 32-byte cell a piece and
      `Print.utf8` joined one piece a byte. `join` is a JavaScript extern
      writing runs of short pieces flat, and `utf8` keeps one array; 191 MB
      and 735 MB, and 4,096,000 lines build in 14.5 s.*
- [ ] **No gate counts the backend worker's heap** (`m3-closeout.md`
      §CL22, 2026-10-19): `scaling.py`'s `native-make` counts a native
      build's instructions and `native-bin` the Haskell binary's bytes, and
      neither saw the worker's heap grow ×6.7 a step, since a rope costs no
      instructions. Counting it needs the worker to report its own peak, or
      the build to be run at a fixed `--max-old-space-size` per size.
- [x] **clang crashes on a record nested 768 deep** (`m3-closeout.md`
      §CL20.5, 2026-10-19): `nesting` `record` builds natively at 512 and
      at 768 clang 21 overflows its parser's stack, `stack nearly exhausted`
      and signal 11, on one C expression as deep as the record. gcc compiles
      1,024 in 1.47 s and 4,096 in 4.87. JavaScript builds it. `array` at
      the same depth is not one expression and builds. Fix: `Low` binds an
      argument past some depth to a temporary, as it binds a `let`.
      *Fixed 2026-10-19, D783 (`m3-closeout.md` §CL23): `Low`'s last pass
      binds a value's child to a temporary where it reaches 64 levels of C,
      so no expression is deeper; clang's limits are 600 field reads and
      1,480 nested calls. 768 and 4,096 build with clang; the corpus's C is
      unchanged; `corpus/accept/deep-record` holds it.*
- [x] **Natively, a local's C name is its path, so deep nesting writes
      quadratic C** (`m3-closeout.md` §CL19.3, 2026-10-19): `Low` names a
      local or a switch's scrutinee by `ctx.path`, one character a step, and
      the n-th `else if` is n levels down. `if-chain`'s `program.c` is 6.9 MB
      at 1,000 and 99.3 MB at 4,000, names of 100 characters or more 96.2 MB
      of it; clang takes 8.3 s of a 10.9 s build there. At 16,000 the
      backend fails in `String.append`, past node's longest string, on a
      program JavaScript builds. D652 took the nesting and indentation out
      and left the names. Fix: a counter per function in place of the path.
      How to fix it waits on Gilbert. *Fixed 2026-10-19, D780 (§CL20.1): a
      path past 32 characters is spelled by a 64-bit hash of its steps, not
      a counter, which would have threaded state through the whole lowering;
      a collision is a C error, the program's C making a shadowed name one.
      `program.c` 99.3 MB to 3.73 at 4,000; 16,000 builds.*
- [x] **clang is quadratic on a long chain of `if`s** (`m3-closeout.md`
      §CL20.3, 2026-10-19): a plain C chain of `if (k == i) return …;` takes
      clang 21 0.15, 1.42 and 23.2 s at 1,000, 4,000 and 16,000, and gcc 0.04,
      0.07 and 0.46; `InstCombinePass` is 6.4 of 7.3 s on `if-chain`'s C at
      4,000. A 16,000-branch `if` passes the sweep's 120 s natively with clang,
      17.1 s with gcc. LLVM's; its tracker not searched. Emitting a `switch`
      for a chain over one value is the backend's way round, if a program
      needs it. *Fixed 2026-10-19, D784 (§CL24): a `switch` was not the way
      round, quadratic too at half the constant, and the return block's cost
      is LLVM #90419, open, whose advice is smaller functions. `Low` moves a
      tail past 128 returns into tail-called functions of about 64, and a
      `when` past 128 arms into switches of 64 first; `if-chain` at 16,000
      is 3.42 s of clang, 64,000 is 9.90.*
- [ ] **A long `when` or `if` chain outside a tail is left whole natively**
      (`m3-closeout.md` §CL24.3, 2026-10-19): D784 cuts only tail positions,
      so a `when` on a `String` of 16,000 arms whose value is an argument
      still crashes clang 21's parser (`stack nearly exhausted`, signal 11),
      its `else if`s nesting one in the next, and an `Int` one there keeps a
      switch's quadratic InstCombine. Switches of 64 in place would nest
      n / 64 blocks, past clang's bracket depth of 256 at 16,384 arms; a
      tree of chunks, or the `when` moved whole into a function returning
      its value to a join, are the shapes to measure.
- [ ] **The backend's deep recursion makes node's collections quadratic**
      (§CL20.3, 2026-10-19): the C backend's worker collects for 0.20, 0.50 and
      3.33 s on `if-chain` at 1,000, 4,000 and 16,000, the rest of its time
      linear; every scavenge scanning the whole stack is the likely cause. A
      256 MB young generation takes 16,000 from 17.5 to 15.0 s and is not
      taken. A lowering that does not recurse per level would end it.
      *Measured 2026-10-19, D785 (`m3-closeout.md` §CL25): the stack it is,
      about 55 ns a frame a scavenge; 4.04 s of 9.5 at 16,000 and 44.4 of
      60.8 at 64,000. Lowering is the smaller part: 60% is `Protobuf.Decode`
      reading the stage, a message a level. Only every pass from the decoder
      to `Print` run as heap-held continuations ends it; a larger young
      generation costs every build about 100 MB and is not taken. Left until
      a program needs it.*
- [x] **Both Geng backends are quadratic in a string literal's length**
      (§SW30.2 item 7): *done, D648 (§SW31).* `Print.utf8`'s `acc ++ encode …` natively (a
      16,000-line string 49.5 s), `Erl.binaryChar`'s `Array.pushLast` per
      character outside printable ASCII on the BEAM (256,000 escapes 77.7 s).
      Fix: a `Builder`, or `String`'s UTF-8 bytes directly.
      *Measured 2026-10-10 (§SW32.1): every `strings` series' backend phase
      is flat to its ceiling, 4,096,000 escapes 2.63 s natively.*
- [x] **The Core reader is quadratic in a repeated field's length**
      (§SW30.2 item 8): *done, D647 (§SW31): runs into a builder;
      `Wire.typeTable` keeps its shape.* `Protobuf.Decode`'s repeated delimited fields and
      `Wire.each` push one element at a time; 14.3 s of 38 s at a
      64,000-item literal. `m3-array.md` §AR8 named the decoder's and left it
      untried. Fix: `Wire.each` with a `Builder`; the decoder with a builder
      in its per-field state.
      *Measured 2026-10-10 (§SW32.1): `int` at 64,000 is 0.65 s natively
      where it was 16.7. Two remainders are entries of their own, below.*
- [x] **The BEAM backend is super-linear on a 64,000-element literal**
      (§SW32.1): *done, D661 (§SW33): `collect` pushed one element at a
      time; a `Builder`, 1.33 s where it was 9.46.* `beam.backend` 0.16–0.47 s net at 16,000 and 8.1–9.5 s at
      64,000, for `int`, `string` and `record` alike, with D647's reader. In
      the BEAM backend's own part. Not profiled.
- [x] **The native backend is super-linear on a literal of 64,000 strings**
      (§SW32.1): *done, D662 (§SW33): the printer's string table pushed one
      literal at a time; a `Builder`, 2.30 s where it was 10.50.* `native.backend` 0.40 s at 16,000 and 8.97 s at 64,000,
      where 64,000 `Int`s take 0.65 s. Not profiled.
- [x] **erlc takes about 7 KB for each character outside printable ASCII in
      a string literal** (§SW32.1): *done, D663 (§SW33): one quoted segment,
      octal escapes; 256,000 newlines 295 MB where they took 1.37 GB. erlc is
      linear now, about 400 bytes a source character, its own cost.* `Erl.binary` writes each as a segment of
      its own (`16#A/utf8`), so 256,000 lines take erlc 1.73 GB and the BEAM
      reaches the 4 GB cap at 1,024,000 lines and 4,096,000 escapes. Fix: the
      characters inside the quoted segment, as `\n` and octal escapes of
      their UTF-8 bytes.
- [x] **clang is super-linear on a large array of record literals**
      (§SW30.2 item 9): *done, D664 (§SW33): a table of the constants and a
      loop, allocated at run time as before; 16,000 records' C 0.60 s and
      176 MB where it took 55.2 s and 693 MB.* 52.2 s at 16,000 records, 6.4 s at 4,000. Leaning:
      a literal of constants emitted as static data. Not investigated.
      *2026-10-10 (§SW32.1): strings as well, clang 22.2 s and 2.27 GB at
      64,000.*
- [x] **gcc cannot compile a program of about 1,000 modules** (§SW30.2 item
      10): *done, D646 (§SW31).* one `-ffile-prefix-map` per module, 135 KB of options, past
      Linux's 128 KB limit on `COLLECT_GCC_OPTIONS`. Fix: one map per source
      directory.
- [x] **Natively, remembered slots at pinned objects pile up** (§SW30.2 item
      11, §SW13's open case): the formatter 30 times slower than node and
      1.1 GB against 160 MB at 4,000 variants; 6.68 billion slot visits in
      944 minor collections, 23.6 million slots at once, and every dead array
      copy behind a slot kept alive. Needs a design: promoting a pinned
      object in place, which D600 set aside for its leak, or dropping a
      slot whose array a full collection found dead. *The formatter's `when`
      and `custom-type` no longer reach it, since D680 (§SW38.3) took out the
      copies it kept: 3.55 s and 12.3 s at 64,000, where both reached the
      4 GB cap at 16,000. The mechanism stands for any other program that
      copies an array per step.* *Surveyed 2026-10-17, D765
      (`m3-remset.md`): three lists keep the copies, D600's slots, the
      barrier's and old records remembered whole again; the targets are
      top-level parsers pinned for the whole run by their static slots and
      live locals of the comment fold. A prototype (weak lists, top-level
      values as precise roots, the scan's young test) runs `comments`
      `line` at 32,000 in 4.26 s and 121 MB against 14.9 s and 9.5 GB, and
      node's 12.6 s and 325 MB; four questions for Gilbert (§RS10).*
      *Done 2026-10-17, D766–D768 (`m3-remset.md` §RS12): 32,000 comments
      3.70 s and 154 MB; `accept/remembered-pinned-copies` bounds it.*
- [ ] **The formatter has a cubic and a recursion node's stack cannot hold**
      (§SW30.2 item 12, `gilramir/gren-format-lib`): *the cubic done, D665
      (§SW33): 1,000 comments 0.53 s in the CLI. The quadratic it left is
      done too, D666–D668 (§SW34), with a second cubic found on the way, a
      list whose items each carry a crossing `{- c -}`: 4,000 comments in a
      body 0.50 s where they took 4.65, and 500 such list items 0.22 s where
      they took 21.75. Its two remainders are entries of their own, below.
      §SW30's `let` `wide` quadratic is done, D669 (§SW35): 16,000
      definitions 3.80 s where they took 7.53.
      Operator chains, one-row sums and pipelines no longer reach node's
      stack, D672–D674 (§SW36). Node's stack for the other shapes done too,
      D786 (`m3-closeout.md` §CL26): `geng fmt` formats on D645's worker with
      its 1 GiB stack, and every sweep shape that overflowed formats at 16,384,
      a record 1,000 deep in 0.71 s, at 0.1 s more for every run. Left: what the
      overflow hid, four shapes faster than linear in the library, `let`
      `sequence` 0.76, 3.92 and 61.96 s at 1,000, 4,096 and 16,384, `nesting`
      `lambda` 0.86, 3.10 and 22.69, `nesting` `record` and `type-depth` about
      ×3 and ×6 a step.* 1,000 consecutive line
      comments 28.9 s on node, 3.75 s natively, in
      `Formatter.Logical.Comments`; and on node a stack overflow from about
      1,000 deep (`let` chains, nesting, comments) or 4,000 long (operator
      chains).
- [x] **Placing a comment copies its parent's children** (§SW34.3,
      §SW35.3): *the bounds done, D670 and D671 (§SW35): updated from the
      child that changed, and the owner and insertion point found by
      bisection; 16,000 commented list items 18.4 s where they took 52.6.*
      What is left is the copy: each insertion appends and slices a children
      array that holds every item and every comment placed so far, 69% of
      `lst` at 16,000. Placing a container's comments in one pass would remove
      it, and needs a design. *Done 2026-10-17, D769 (`m3-comments.md` §CM7):
      the path from the declaration down is held open, each level's children
      split at a gap grown in place, so every comment shape is linear; 16,000
      commented list items 4.6 G instructions natively where they took 103 G,
      and 84 MB where they peaked at 3.39 GB, node 1.68 s where 19.8. The
      output is byte for byte the old one's over 20,000 random modules.*
- [x] **On the library's `main`, placing a comment still copies its
      parent's children** (`m3-comments.md` §CM4, D770): the open path
      relies on Geng's in-place append (D703) and view `dropFirst`, which
      stock JavaScript arrays copy, so it is on `geng` alone; stock Gren
      keeps §SW35's quadratic. *Done 2026-10-18, D771 (§CM8): both halves
      are `Seq`s, windows onto arrays, and the top level's `rest` too;
      placement at 16,000 commented list items 0.58 s where 24.4 s on node,
      and the output byte for byte the old one's over 20,000 random modules.*
- [ ] **After D771, the stock `gren-format` CLI is quadratic in its parse**
      (`m3-comments.md` §CM8, 2026-10-18): with comment placement linear
      on the library's `main`, the parse is most of what is left at 16,000
      commented items, 72 of 83 s in `decls` and 27 of 32 s in `let`. In
      `decls`, `findSubString` takes 66% of the parse, core 7.4.2's
      per-line-comment slice (§SW34.1), fixed upstream in 7.5.0, which the
      CLI cannot take yet (the item on core 7.5.0 and 7.6.0 below); most of
      the rest is `compiler-common` 3.0.0's loops, fixed on its `main` by
      `fbb5972` (compiler-common#40, which Robin opened from
      `docs/upstream/compiler-common-parser-loops-are-quadratic.md`'s
      reproduction), unreleased, and needing core 7.5.0, all but record
      patterns, which Gilbert posted as a comment on #40 (2026-10-18).
      Not to be fixed in the library (Gilbert, 2026-10-18). Next step: the
      stock CLI on a core past 7.6.0 with `findSubString` fixed (the item
      below), which takes the first away, then a `compiler-common` release.
- [x] **The formatter's operator chain nests one `OpAndRhs` in the next**
      (§SW34.3): *done, D672–D674 (§SW36): the chain is flat, what read the
      nesting is given its value, the parser's left spines are walked in loops,
      and five folds that grew an array are linear; 4,000 commented terms 0.88 s
      on node's default stack, where they took 13.7 s on a raised one, and
      16,000 5.17 s. Left: a chain on one row with inline comments
      (`binopChainFlow`) still composes a box per level, and overflows at 1,000
      terms as before.* The kth comment of a chain descends k levels, 4,000 in
      11.6 s, and node runs out of heap at 16,000. The same nesting overflows
      node's stack at 4,000 operators (§SW30.2 item 12). A flat chain in the
      logical tree, which the renderer would have to read.
- [x] **Natively, a full collection aborts when the nursery's chunks are
      scattered** (`m3-closeout.md` §CL27.4): `push_nursery` gives Boehm one
      `GC_push_all` for each run of chunks in use, and `GC_push_all` aborts
      with `Unexpected mark stack overflow` when the mark stack is full. A
      deep stack pins chunks among free ones: the native formatter on
      `type-depth` at 8,192 crashes. Surveyed 2026-10-19. *Fixed 2026-10-19,
      D787 (§CL28): the mark stack is filled by Boehm's scan of a deep stack
      before `push_nursery` runs, and every range it pushes now goes through
      `geng_gc_push_range`, eager when the mark stack is near full;
      `harness/native/deep-old-roots` holds it.*
- [x] **A nested `let` restacks every line under it** (`m3-closeout.md`
      §CL27.2, `gren-format-lib`): `Box.stack1` copies a child's lines at
      every level, so `let` `sequence` is quadratic on both targets, 18.6 s
      natively and 15.2 on node at 8,192. A `Box` of line trees would end it.
      *Fixed 2026-10-20, D789 (§CL30), on `geng`: a `Stack` keeps its first
      and last lines and a tree of the rest; `let` `sequence` at 8,192 3.61 s
      on node, linear, and 3.97 s natively, where the rest is §CL27.5's
      collections; the output byte for byte the old one's over 20,000 random
      modules.*
- [x] **On the library's `main`, a nested `let` still restacks its lines**
      (`m3-closeout.md` §CL30, D789): the line tree is on `geng` alone, so
      the stock CLI keeps the quadratic (not timed on `main`; `geng`'s CLI
      took 15.29 s at 8,192 before it). The change uses only
      `Array.Builder`, which stock core 7.4.2 has, so it would port as D788
      did. *Fixed 2026-10-20 (§CL30.4, 769af79): the same patch; the stock
      CLI takes 7.37 s at 8,192 where 15.18, linear, and all 20,000 random
      modules format the same.*
- [x] **The AST comparison builds its context eagerly** (`m3-closeout.md`
      §CL27.3, `gren-format-lib`): one string per level, 40 bytes a level
      longer each time; free on node, quadratic natively, 6.86 GB of `let`
      `sequence` at 8,192 where 622 MB without it. *Fixed 2026-10-20, D788
      (§CL29), on `geng` and `main`: a path of cells joined only for an
      error; `let` `sequence` at 8,192 natively 13.24 s and 638 MB, every
      message the same.*
- [ ] **A binop chain on one row with inline comments nests when rendered**
      (§SW36.4): `binopChainFlow` composes a box per level from
      `rnNestBinopChain`, and overflows node's stack at 1,000 terms, as before
      D672. Needs that composition said flat.
- [x] **A long call or record on one row is quadratic in the formatter**
      (§SW36.4): *done, D675, D678 and D679 (§SW37): the flow's current row,
      the parser's call arguments and fifteen folds that pushed what each
      step added build into `Builder`s; through the CLI, `call` at 64,000
      3.74 s where it took 72.4, `record` 6.61 s where 24.0. Building it
      natively found a miscompilation, D676 and D677: a `let`-bound function
      that generalized, copied by the specializer or the fold specializer,
      had its variable made `{}` by `Mono`.* `long-lines` `call` 69.3 s and
      `record` 22.4 s on node at 64,000. In `call`, the flow's current row in
      `MakeRenderBox.assembleFlowImpl` and `compiler-common`'s
      `Expression.pushStateArg` each push one element at a time; the second is
      the fork's front end too.
- [x] **A `when` or a custom type of many branches is quadratic in the
      formatter on node** (§SW37.5): *done, D680 (§SW38): `stackWithBlanks`,
      `renderWhenBranchesBox` and a third fold the profile of `custom-type`
      then named, `makeUnionBodyVerticalBox`, build into `Builder`s; through
      the CLI at 64,000, `when` `int` 7.14 s, `custom-type` 21.1 s where it
      took 138.* `when` `int` and `string` about 56 s at
      64,000, slope near 1.97; `custom-type` past the 120 s timeout at 64,000.
      The profile of `when` `int` at 64,000 names two folds that grow an
      array, both in the renderer: `BoxOps.stackWithBlanks`, `acc ++ [
      B.blankLine, b ]`, 45%, and `renderWhenBranchesBox`'s `boxes`, 24%;
      `custom-type` at 16,000 spends 32% in the first. The same fix as
      D679's.
- [x] **`compiler-common`'s parser takes a first declaration off column 1**
      (§SW37.4, upstream 4d2d37f, to carry by hand): *done, D681 (§SW38):
      carried, and an attribute's declaration held to column 1 too.* A later
      one is refused, but a module whose first declaration is indented parses,
      and `geng fmt` writes it at column 1, where the compiler refuses the
      module.
- [x] **Natively, the formatter's `custom-type` and `when` `nested` grow
      faster than linearly** (§SW38.3): slopes 1.41 and 1.54 to 64,000;
      `custom-type` 1.73 s at 16,000 and 12.3 s at 64,000, `when` `nested`
      2.28 s and 19.3 s. Node grows 4.5 and 4.3 times over the same range.
      Not profiled. *Re-measured 2026-10-19 (`m3-closeout.md` §CL19.1):
      linear, ×4.1 in time; 4.42 s and 6.34 s at 64,000 against node's
      19.07 and 31.41.*
- [x] **`compiler-common`'s parser takes a block comment glued in front of an
      import, or of a definition under its signature** (§SW38.2): *done, D685
      (`m3-sweep.md` §SW39): an import starts at column 1 and a definition in
      its annotation's column, and the comment was only one way off them.
      Stock has both, reported as
      `docs/upstream/compiler-common-import-and-definition-off-column.md`, not
      yet filed.*
      `{- c -} import Os` and `foo : Int` ⏎ `{- c -} foo =` parse, where
      `geng make` refuses both; 4d2d37f holds only a declaration's head to
      column 1. The permissive direction, as `compiler-common#37` was. Next
      step: reproduce on stock `compiler-common`, and a report in
      `docs/upstream/` if it is there.
- [ ] **The stock `gren-format` CLI does not work on core 7.5.0 or 7.6.0**
      (§SW35.2): it pins 7.4.2, whose `findSubString` makes line comments
      quadratic (§SW34.1). On 7.5.0 it exits 0 and prints nothing; on 7.6.0
      15 of its 93 tests fail, `--remove-unused-imports` keeping an unused
      import with a comment above it. *Located 2026-10-18 (`m3-comments.md`
      §CM8.5): on 7.5.0 it is core#174, a binding run a second time
      stopping the program, fixed in 7.6.0; on 7.6.0 it is a new core bug,
      `findSubString` adding the parser's offset twice since `d90f90d`, so
      every line comment after the first byte swallows what follows it.
      With `newOffset = idx` patched in, the CLI on 7.6.0 passes its 93
      tests, and 16,000 commented declarations format in 10.3 s where 7.4.2
      takes 82.3. Reported as
      `docs/upstream/core-chompuntil-counts-its-offset-twice.md`, filed
      2026-10-18 as core#175.* Next step: a core release with that fix,
      then the CLI moves to it.
- [x] **Rebuilding a module that imports 1,024 modules takes the binary
      1.1 GB** (§SW30.2 item 13), against 231 MB from scratch and stock's
      356 MB at 4,096; at 4,096 it reaches the 4 GB cap. Cause not located.
      *Not to be fixed, D761 (`m3-closeout.md` §CL8): the Haskell compiler is
      to be replaced by one written in Geng. Measured at HEAD 2026-10-17: 509
      MB at 1,024 and 1.71 GB at 4,096, linear since D743–D749.*
- [x] **`REDUNDANT DERIVE` on a private type says it "exposes its
      constructors"** (§SW30.2 item 14), *done, D653 (§SW31)*, and `classes.md` §2.5 defines
      abstract more loosely than `m1b-classes.md` §G25.2 rules. Fix the
      message per case, and move §G25.2's three cases into §2.5.
- [x] **Natively, polymorphic recursion is refused** (§SW31, D649): a nested
      type, `type Nest a = Leaf a | Deeper (Nest (Array a))`, derives an `Eq`
      that calls itself at a larger type, which the type checker allows in an
      instance. No specializer can copy every instance it asks for, so the site
      keeps its dictionary, which runs on JavaScript and the BEAM; the C backend
      has none and refuses the program with "a witness abstraction, which
      specialization should have erased", which names the compiler's problem
      and not the program's. `accept/nested-type-eq` holds the other targets.
      To decide: a dictionary path natively for these sites alone, or a
      refusal that says what the program did.
      *Decided 2026-10-10 as D654 (§SW32.2): a dictionary path natively.*
      *Built 2026-10-17 as D763 (`m3-closeout.md` §CL12).*
- [ ] **Building an array by `pushLast` in a loop is easy to write and
      quadratic** (Gilbert, 2026-10-10, on §SW30): D585 left the array
      pass out on a 2% ceiling over two programs, and documented `Builder`
      instead; §SW30 found the shape in five places in the toolchain's own
      code (items 7, 8 and 11). Leaning: survey extending D583's transient
      pass to an `Array` a loop only appends to, rewritten to an
      `Array.Builder` (linear on every target, the BEAM included); measure
      native spare capacity, as D607 gives `String`, as a second question;
      and decide whether C7's "no complexity contract from reuse" holds for
      it.
      *Decided 2026-10-10 (§SW32.2): D655, native spare capacity; D656, C7
      stands, the pass a speedup held by sweep probes, not a promise. The
      survey is next.*
      *Surveyed 2026-10-12 (`m3-pushlast.md`, D696): D583's rule generalised
      would have caught 8 of the 89 growth loops fixed by hand since §T21,
      18 with a record's field, 26 with `Ok` and `Just`; 43 were in a
      `Parser.loop` or a library's own fold, which no Core pass sees as a
      loop. D655's premise does not hold: a native `Array` is a flat block,
      not a view as `String` was, so spare capacity is a representation
      change (§PL6). Six questions for Gilbert, §PL8.*
      *Decided 2026-10-12 (§PL9): D697, rules A and B (bare, a record's
      field) on every target, C after; D698, D655 withdrawn; D699, a
      transient `popLast` under D583's safety rule, after A and B; D700,
      §PL7's sites registered, each measured before it is changed; D701,
      `array-build` split into `array-build` and `array-build-missed` when
      the pass is built. Open: §PL8.2, the loops no Core pass reaches.*
      *Surveyed 2026-10-13 (§PL11–§PL13, D702): `Array` as a Go-style slice
      with D607's high-water mark, built natively as a runtime-only patch
      (`bench/pushlast/slice/native/slice.patch`, the emitted C unchanged),
      costs 0% on the self-compile and +1–2% on `geng fmt`, makes all 13
      `array-build` series and a `popFirst` walk linear (4,096,000 pushes in
      0.11–0.14 s), and passes `geng-c`, `geng-c-gc`, `native.py` and
      `embed.py`; pops-then-pushes and two pushes from one version stay
      quadratic, and which push claims the room follows C14's order of `let`
      names. Elm's `List` measured as a custom type: 6× the memory per
      `Int`, +38% to sum. Six questions for Gilbert, §PL13.6, leaning to the
      slice natively, a JS prototype next, and no `List`.*
      *Decided 2026-10-13 (§PL13.7): D703, the slice natively, the pass kept
      for the BEAM; D704, JS prototyped first; D705, the quarter rule and a
      retention probe; D706, the BEAM keeps D656's terms; D707, no `List`;
      D708, the forked shapes left to D699 and the step-4 warning.*
      *Prototyped 2026-10-13 (§PL14): the JS slice, a JS array or a
      `_Slice` told apart by `Array.isArray`, in the backend
      (`bench/pushlast/slice/js/slice-js.patch`): the self-compile on node
      unchanged, `geng fmt` +2.5%, every growth series and walk linear
      (4,096,000 pushes in 0.26–0.29 s), reads up to +39% in the worst micro
      case, the forked shapes 1.5× control; `geng-hs` and all 31 suites pass
      with it. Open: §PL14.5, whether to take it, leaning yes with D703.*
      *Landed 2026-10-13 (§PL14.6, §PL15): D709, the JS slice with D703's
      native one; D710, a copy by JavaScript's own `slice` and `concat`;
      D711, `ffi.md`'s note on arrays at a type variable. Every
      `array-build` growth series is linear natively and on node (1,024,000
      in 0.06 and 0.13 s); the self-compile is level on both, `geng fmt`
      +1–2% natively and +2.5–5% on node; three sweep probes added
      (`array-slice`, `array-forked`, `array-retain`); all eleven gates
      pass. Still open: D697's pass (now the BEAM's only cover), D699,
      the step-4 warning (D708), §PL8.2.*
      *Built 2026-10-13 (§PL16): D697's pass, `Core.Pass.ArrayTransient`
      (`arraytr`), rules A and B, in the BEAM's defaults alone (D703). On the
      BEAM seven `array-build` series and `dict` grow 1,024,000 in 0.51–1.02 s
      where they timed out at 256,000; `result`, `local`, `string`, `front`
      and `escape` stay quadratic. Held by `corpus/accept/array-transient`
      and a new `geng-hs-arraytr` target. Still open: rule C (`Ok`, `Just`),
      D699, the step-4 warning (D708), §PL8.2.*
      *Built 2026-10-13 (§PL17): rule C, the array or record inside `Ok` or
      `Just`, through `when`, `Ok`, `Result.map` and `andThen` (and
      `Maybe`'s), the BEAM's with A and B; `result` grows 1,024,000 in 0.50 s
      on the BEAM where it timed out at 256,000. D699 as D712, a pop pushed
      back written into the popped slot by C7's `tr_set` under a safety
      check, no new primitive; D713, every target's, as `arraypop` natively
      and on JavaScript, taking only popping loops. `array-build` gains
      `glue`, linear on all three (1,024,000: 0.066 s natively, 0.18 on
      node, 1.05 on the BEAM). Still open: the step-4 warning (D708) and
      §PL8.2.*
      *Surveyed 2026-10-13 (§PL18): a census in the pass
      (`GENG_ARRAYTR_CENSUS`, `bench/pushlast/warn.py`) over the 28
      programs finds no fork, 40 refused loops that grow an array (some as
      long as the input, some bounded by a nesting depth), and 49 growing
      steps, mostly single pushes outside any loop. Natively and on
      JavaScript the slice and D699 leave one of §PL8.2's 47 loops, a fork;
      on the BEAM all 47 remain. Four questions for Gilbert, §PL18.5,
      leaning to the library fix and a fork warning on every target.*
      *Summarized 2026-10-14 for Gilbert (§PL19), who does not want
      warnings; surveyed the same day (§PL20, D714): an `Array` on the BEAM
      that is a tuple or, once grown, a persistent 32-way tree.*
      *Decided and landed 2026-10-14 (§PL21), Gilbert taking every leaning
      of §PL19.5 and §PL20.7: D715, the tree on the BEAM; D716, `arraytr`
      out of the BEAM's defaults; D717, `Builder` as the tree with D605,
      next; D718, no view over a tuple until a program pays for one; D719,
      no warnings, D708 and §SW41.7's step 4 amended; D720, the library fix;
      D721, a user finds a quadratic by measurement, §SW41.7's steps 3 and
      5. Every growth shape is linear on the BEAM; natively and on
      JavaScript a fork and a drop-then-push stay quadratic (D708). What is
      left is registered below.*

- [x] **`Array.Builder` on the BEAM as D715's tree, and D605 with it**
      (`m3-pushlast.md` §PL21, D717). C7's transient on the BEAM is still
      stdlib's `array`, whose push is 2.5 times the tree's in plain Erlang
      (§PL20.2). Make it the tree, with `tr_set` past the live length
      (`Array.sort`'s merge) the one thing the tree must learn, and make
      `tr_to_array` answer a tree past 2^24 − 1 elements, which with the
      externs' `list_to_tuple` is what is left of D605's item. Measured on
      `array-builder-hint` and `array-sort`, whose transients are
      `Builder`s, and the seven BEAM suites. Next.
      *Done 2026-10-14 as D722 and D723 (§PL22): the transient is the tree
      with the leaf being written held apart (a focus), since the plain tree
      made `Array.sort` 35–66% slower at 4,096,000; with it a sort takes
      about half as long as on `array` (21 s against 40), and every
      whole-array function and `Builder` 5–40% less. What the runtime makes
      whole is a tree past 2^24 − 1 elements.*

- [ ] **A view over a tuple, on the BEAM** (`m3-pushlast.md` §PL20.5,
      D718): a third form beside the tuple and the tree, which would make a
      one-off slice of a long tuple O(1) and leave reads on the tuple. Under
      D715 a slice dropping at most 32 elements of a long tuple makes it a
      tree, `slice 1 (n − 1)` +37% at 4,096,000 (1.34 s against 0.98), and
      `Array.intersperse` +32% (5.71 s against 4.34). Not built until a real
      program is found paying for it.

- [x] **The library half of keeping arrays linear** (`m3-pushlast.md`
      §PL18.5, §PL19.4 B, D720): `String.Parser.loop`'s documentation says
      that a `oneOf` builds every alternative's `succeed` each step, so a
      push in two alternatives is a fork; `core` gains a collecting parser
      and a collecting `Result` fold, the shapes `geng fmt`'s two collectors
      are (`m3-sweep.md` §SW37), each offered upstream. Not started.
      *Done 2026-10-14 as D724 (§PL22): `String.Parser.many`,
      `Result.sequenceMap` and `loop`'s documentation, in `core`;
      `docs/upstream/core-parser-loop-example-quadratic.md` offers them
      upstream and waits for review.*

- [ ] **A version dropped from in one step and pushed onto in the next stays
      quadratic** (`m3-pushlast.md` §PL17.4): `array-forked`'s `poppush`,
      `Array.dropLast 1` of a pushed array handed back to the loop, copies
      at every push on every target (80,000: 1.49 s natively, 29.5 s on
      node, 81 s on the BEAM). D699's rewrite (D712) needs the pop's
      `initial` and the push that refills its slot in one `when`; this
      shape needs a shrinking transient, `tr_pop`, on three backends, and
      the safety rule carried across the loop's call. None of §PL4's 89
      fixed loops has the shape. Not scheduled.
      *2026-10-14: linear on the BEAM since D715 (§PL21), a tree's every
      version being kept; native and JavaScript as above.*

- [ ] **A `List` as a library type, beside `Array`** (Gilbert, 2026-10-13:
      to look into later, not now). A persistent stack, `type List a = Nil |
      Cons a (List a)`, with no syntax: `[ ]` stays `Array`'s, and D707
      stands. It would make the shapes nothing else covers linear on every
      target (two pushes from one version, a pop then a push, a
      `Parser.loop` step's eager pushes, `array-forked`), and on the BEAM it
      could be an Erlang list, the natural type at the extern boundary.
      Known from §PL13.3 and §PL14.3: 24 bytes a cell against 4 for an
      `Int` in an `Array`, +38% to sum natively; a recursion as deep as the
      list overflows node's stack, so its API would have to be tail
      recursive or guarded as Elm's `List.foldr` is. To survey when taken
      up: the BEAM representation (an Erlang list or a tagged chain), the
      extern boundary, and the API.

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
      rewrite, and the scheduler `Generate.CoreJS` emits (`taskHelpers` in
      `Generate/CoreJS/Prim.hs`, `m1b-source.md` §SO24) is the working
      reference; `Gren/Kernel/Scheduler.js` was, until D246 deleted it.
- [ ] **`Task.concurrent`'s sequential order at M3 stays unspecified** — an
      implementation, not a semantics. Nothing in the corpus or the docs may
      assert it, or real concurrency becomes a breaking change (P7).
- [ ] **Cross-process ordering of the four mandatory `core` effects is
      documented as unspecified** from the start (P1).
- [ ] **Release handlers hang off the process state, not the C stack**, so that
      cancellation running `bracket` handlers (D57) is an extension rather than
      a redesign. Unreachable at M3, where there is no cancellation.
      *Reachable at M3 since D495: the runtime is §E18's, whose release
      handlers are process state.*
- [ ] **§4.3c's two reversibility conditions hold**: all allocation behind
      `geng_alloc()`, and D6's ban on Cheney-on-the-MTA. These are now what keep
      D5's *successor* trigger — a multi-threaded native runtime — affordable.

### M3 close-out — 2026-10-17

§SW41.7's order and §NA16's steps are all built, so M3 has no planned step
left; this is what stands between it and done. `m3-closeout.md` is the
survey, every open item read for what bears on native.

- [x] **The close-out survey's questions** (`m3-closeout.md` §CL7): six wait
      on Gilbert. Found: `Time.every` delivers a wrong value natively at an
      unboxed `msg` (§CL2); `url` does not build natively; `core`'s 908
      tests have never run natively, `geng test` having no native runner;
      `decode-string`, `SplitCount` and `comments` `line` slower than node,
      the last through remembered slots, a leak that ends at the memory cap;
      zombies and a FIFO's blocking `open` in `os`; D654 not built; no
      `--optimize` gate; `warts.md` §5.2 and `state-of-geng.md` from before
      M3, and no native release notes. §CL6 is the order the leanings give.
      *Answered 2026-10-17, D757–D762 (§CL8).*
- [x] **`Time.every` at an unboxed `msg`** (§CL2), D757: every function a
      `c` row takes comes with its adapter. *Built 2026-10-17 (§CL9).*
- [x] **`url`'s `percentEncode` as a Geng body** (§CL3.1), so `url` builds
      natively and on the next targets. *Done (§CL10).*
- [x] **`geng test` natively, and `suites.py` holding the suites on it**,
      `core`'s first (D759, §CL3.2). What it finds is close-out work.
      *Built 2026-10-17 (§CL13, D764): a test's crash is caught natively,
      `test-runner-os`, `geng test` on a native project, and `core`, `test`,
      `compiler-common`, `url` and `diff` held natively at their counts. They
      found nothing in the kernel; `test`'s runaway test hung, clang having
      made its recursion a loop, and is rewritten.*
- [x] **The coverage cases** (§CL3.2): nested-`Maybe` rows in
      `case-through-shape-copy`, the ten-million floor natively, `c` test
      externs for the four portable cases held only on JavaScript, the
      generalizing `let` as a recorded `geng-c` divergence; and **the
      `--optimize` gate** D659 decided. *The first, second and fourth done
      (§CL10). The four cases need a row's close of a source natively, which
      F4 gives a host and only JavaScript has, and `source-fan-in`'s
      `wrongType` row is JavaScript's check of an emitted value.* *The rest
      done (§CL11): `geng_source_shut`, three cases on every target,
      `main-exit-status` left to JavaScript, and the `optimize` gate.*
- [x] **Natively, a row's emit is not checked against the source's type**
      (§CL11): a C row hands `geng_source_emit` a slot, and a reader takes
      it at its own shape, so a row that emits an `Int` into a
      `Source String` is read as a pointer. JavaScript throws at the emit and
      the BEAM crashes the emitting implementation (D401). The slot carries
      its shape and a parked reader's is known (`waiting_shape`, and
      `geng_next`'s for a queued one), so a boundary crash naming the shapes
      is a comparison in `geng_source_emit` and `next_run`, as D515's handles
      have; a type below the shape (`Bool` against `Int`) is not seen.
      *Built 2026-10-18, D772 (§CL16): the source keeps its element's shape
      from `Source.new`, so the check is at the emit, in the emitting row,
      queued reader or not; `source-emit-native-shape-crash` holds it.
      Below the shape a row's values are trusted, D773, written into
      `ffi.md` F3 and native's release notes (M7).*
- [x] **`os`: a child nobody waits for, and a FIFO's `open`** (§CL3.1).
      *Built 2026-10-18, D774 and D775 (`m3-os.md` §OS24, §CL17): a quiet
      wait on each child's pidfd reaps it; `open` is non-blocking, a FIFO's
      read waits first and its open to write retries until a reader comes.*
- [x] **Where native is slower than node, explained** (D758, §CL3.3):
      `decode-string`, `SplitCount`, and native's number rows in `warts.md`
      §9; each fixed or decided with Gilbert.
      *Done 2026-10-18 (§CL18): every `library` probe against node. Fixed:
      `memchr` searches, atomic strings and bytes, D776 (`decode-string`'s
      `c` row), D777 (`repeatsKey` and a short decimal by one division;
      `json-field` 51.0 s → 11.8 against node's 27–34), D778 (a string's
      count kept, the ASCII index loops linear and ahead of node), D779 (one
      static table of the 128 one-byte strings) and `String.repeat`'s last
      doubling. Explained: the non-ASCII index loops, quadratic on both;
      the 48-byte string, which `SplitCount` (8.2 ms against 7.4) and the
      memory rows are, an M7 note; UTF-8 against UTF-16; `int-div` noise.
      `warts.md` §9.4 holds native's number rows, none slower than node.*
- [x] **Remembered slots at pinned objects, a survey** (D760, §CL3.3).
      *Written 2026-10-17, D765 (`m3-remset.md`); Gilbert's answer: build
      the fix, D766–D768 (§RS11), and fix the formatter eventually.*
- [x] **Build the remembered-slots fix** (D766–D768, `m3-remset.md`
      §RS11): weak lists, top-level values as precise roots, the scan's
      young test; a corpus case bounding peak memory; the stress checks.
      *Built 2026-10-17 (§RS12).*
- [x] **The formatter places a comment by copying its parent's children,
      to be fixed** (Gilbert, 2026-10-17, §RS11): the runtime's fix leaves
      `comments` `line` quadratic in instructions; see "Placing a comment
      copies its parent's children" below. *Surveyed 2026-10-17, D769
      (`m3-comments.md`); Gilbert's answer: build the open path, on the
      library's `geng` branch alone (D770). Built the same day (§CM7):
      `comments` `line` linear, its two scaling flags gone. Ported to the
      library's `main` 2026-10-18, D771 (§CM8).*
- [x] **A top-level value computed young is pinned for the whole run
      natively** (`m3-remset.md` §RS2, 2026-10-17): `defineCaf`'s static
      slot is scanned conservatively by every minor, so the value is never
      promoted; 17 of `compiler-common`'s parsers in the formatter, and 25
      of the formatter's 63 MB over the real sources. The prototype `cafs`
      (a section of precise roots) takes it away. *Done, D767 (§RS12).*
- [ ] **A large array copy costs natively more than on node even unpinned**
      (`m3-remset.md` §RS7, 2026-10-17): a copy over a chunk is old from
      birth and scanned whole at the next minor, dead or not; the
      reproduction's control at 32,000 takes 4.53 s against node's 3.44 and
      Boehm alone's 1.38. The scan's young test (`inline.patch`) makes it
      2.89 s; young large objects (option H) would take the dead copies'
      scan away. For D758's explanations. *D768 built the young test
      (§RS12): 2.58 s. Still native-slower below 32,000 (0.62 s against
      0.22 at 16,000) and native-larger (116 MB against 100 at 64,000,
      Boehm growing its heap to about 100 MB before its first collections),
      with or without a pin: `canary/remembered-pinned` shows both.*
      *Explained for D758 (`m3-closeout.md` §CL18.2) and left open with
      option H, young large objects, as its design.*
- [x] **`comments` `line` at 64,000 does not pile up, and 24,000 and
      32,000 do** (`m3-remset.md` §RS3, 2026-10-17): at 64,000 a minor's
      slots name 26 arrays and Boehm collects 763 times; at 16,000–32,000
      up to 30,000 arrays and 8–10 collections. Why the larger copies change
      the regime was not found; the leaning is that a fix makes it moot.
      *Explained 2026-10-17 (§RS13): not the size. At the start of each
      formatting pass, an inlined `Array.length` leaves a young node's address
      in a stack slot. The comment fold's frames then cover that slot without
      writing it, at 16,000 for 485 minors. The pile-up comes when no minor
      runs between that write and the fold's descent, since a minor run in
      that window overwrites the word with its own frames: 2 and 0 minors at
      16,000, 13 in each pass at 64,000. A 16 MB nursery makes 64,000 pile up
      too. D766 already bounds it to the one node.*
- [ ] **A stale stack word still keeps what it pins, and all that object
      reaches** (`m3-remset.md` §RS13, 2026-10-17). D766 stopped the remembered
      lists from keeping dead copies behind a pin. A pinned object still lives,
      and so does everything reachable from it, until a later call or a
      collector frame happens to overwrite the dead stack slot. In
      `comments` `line` that is one LPNode. In another program it could be a
      large subtree, kept for as long as the frame below it runs, and how long
      that is depends on where minors fall. Bounded, and a leak, not a crash.
      Only clearing stale words (§RS9 option D) would end it, and nothing
      measured asks for that. Fix if a program is found where a stale pin's
      reachable graph is large.
- [x] **Stale words under a nursery filler keep dead arrays** (`m3-remset.md`
      §RS14, surveyed 2026-12-10). Boehm scans a kept chunk whole, fillers
      and all, and a chunk being allocated in past its bump pointer. Dead
      views' words there hold whatever array is later allocated at their
      address: `accept/remembered-pinned-copies` keeps 34 to 51 MB of dead
      copies and peaks at 132 to 198 MB by layout, 210 MB once under the
      gates. W, Boehm given a chunk's objects alone, takes its median from
      140 MB to 83 MB at no cost on puritty's throughput. *Built
      2026-12-10 as Dnene149 (§RS15); the case is held to 130 MB.*
- [ ] **What else the collector keeps: an oracle's findings** (`m3-remset.md`
      §RS16, surveyed 2026-12-10). A precise trace checked against Boehm's
      marks at every full collection found no fault in 268 corpus programs
      and puritty (no live object unmarked, no freed block read), and
      `geng-c-gc` now poisons fillers and every ownership free. It found
      what Boehm keeps that nothing reads: F1, a pointer one past an empty
      array's end keeps the next object, and a run of them a chain (10.5 MB
      in `json-deep-order`); F2, a young object's bytes and a buffer's room
      read as pointers (21.5 MB in `json-deep`); F3 and F4, dead young
      objects and the nursery's lists as roots until a minor (up to 24 MB);
      F5, stale stack below a deep return. puritty keeps 2.84%. *F1 and F2
      built 2026-12-11 as Dnene150 (§RS17): `derived` retention is gone and
      `young-word` fell from 14.7 GB to 6 MB summed over a forced corpus
      run; puritty keeps 1.59%. F3, F4 and F5 are open, F3 and F4 now most
      of what is kept.* *F3 and F4 measured 2026-12-11 (§RS18): a minor
      before each full collection (F3) takes what is kept from 62% to 0.65%
      of what is marked over the corpus and about halves the longest stop;
      it costs `remembered-pinned-copies` 24% more instructions and
      `json-deep-order` 20% more peak. F4 alone keeps as much (dead young
      objects hold what the lists did). F3, refined for those costs, is
      recommended; nothing is decided.* *F3 built 2026-12-11 as Dnene151
      (§RS19): what a full collection keeps falls to 1.85% of what it
      marks, every case measured runs fewer instructions but one short
      program, and the longest stop is about halved. F4 not built. F5
      (stale stack below a deep return, `json-deep`) is what is left.*
      *F5 built 2026-12-11 as Dnene152 (§RS20): 4 KB below the marking
      frame zeroed; retained over `accept` 3.41% → 0.72% with the oracle
      corrected, `json-deep`'s peak −10%. Left: `remembered-pinned-copies`'
      remembered set, other threads' stale stacks, and a `young-word`
      retention in `json-deep` that varies with the clear's size.*
      *Closed 2026-12-11, the two left not pursued: the remembered set's
      2.6 MB is one stress case's, about 0.3% of what is marked over
      `accept`, and freeing it is F4, measured and dropped (§RS18); other
      threads' stale stacks keep at most 0.32 MB (`source-race-shapes`),
      and below a stopped thread's stack pointer runs Boehm's suspend
      handler, so clearing there needs each thread's own cooperation, a
      crash risk for a fraction of a megabyte. What a full collection
      keeps unread is 0.72% of what it marks, from 61.9% before Dnene151.*
- [x] **Polymorphic recursion natively, D654** (D762, §CL3.1). *Built
      2026-10-17 as D763 (`m3-closeout.md` §CL12).*
- [ ] **A `let` in an expression on JavaScript is a function called on the
      spot** (D483's cost, D883, `m3-floatin.md` §FI6). `float` takes out
      the ones the inliner leaves in a `let`'s right-hand side; a binding
      the float-in moves into a branch the backend writes as an expression
      (an `if` in a call's argument) makes another: one in the compiler's
      front end, beside 151 already there, at no measurable cost. The
      backend could write such a `let` as assignments to the function's own
      variables and remove all of them. Fix if a program is found paying for
      one.
- [ ] **Specialize's written-out chain of tables types every inner node at
      the outer node's type** (§CL12): `Mono` would key an inner table from
      the wrong type natively. Reached only by a hand-written instance whose
      context recurses, which no shipped package writes and no user package
      may. Fix with user-defined classes, with a case that reaches it.
- [x] **The re-measures** of §CL3.3's last paragraph. *Done 2026-10-19
      (§CL19): the formatter's slopes are linear; the front end's memory on
      `custom-type` and `derive-types` is linear and re-recorded; the native
      build on `if-chain` and `nesting` `lambda` still grows, located in the
      `inline` pass and in `Low`'s path names, and `if-chain` fails at
      16,000. Both registered under M3.*
- [x] **The documents** (§CL3.5): `warts.md` §4, §5.2 and §6 for native,
      `state-of-geng.md` with M3 built, `docs/user/native.md`, the two
      ordering sentences in `Task`; and §CL4's items ticked.
      *Done 2026-10-20 (`m3-closeout.md` §CL31): the ordering sentences are
      D790, in `Task` and `Console`, and the audit moved `accept/log-lines`
      off an unspecified order.*

### M4 — refinement and dependent types, and the Haskell compiler's lifetime

*Added 2026-10-09 (Gilbert).* After native (M3) is done and before WASM (M5)
and the JVM (M6), two pieces of work, explored first and decided after, as
every milestone piece starts (a survey that is meant to find things):

- [ ] **What refinement types and dependent types would mean for Geng.**
      Explore the possibilities before choosing any: what a refinement could
      state (an `Int`'s range, a non-empty `Array`, an index within bounds)
      and what a dependent type could (a type indexed by a value, such as an
      `Array`'s length); what each costs Gren's type inference; whether
      checking needs a solver and so a new dependency; whether the types are
      erased before Core, leaving every backend as it is, or reach Core; what
      syntax they need, which both parsers (D86) would have to accept while
      there are two; and what of the existing language they would make
      checkable rather than documented. Measure on Geng's own code where it
      can be measured: how many of the crashes and clamps the corpus and the
      registers record would a given design have caught.
      *Notes from a first discussion, 2026-10-09, to start the survey from,
      not decisions.* Refinement types in the Liquid Haskell manner look
      workable: a base type and a predicate, checked by a pass after
      Hindley-Milner inference, which is unchanged, and erased before Core,
      so no backend changes. Full dependent types look unworkable for Geng:
      inference stops being decidable and annotations become mandatory. Most
      of what they would give is reached by refinements with *measures*
      (`Array.length` named in a predicate), where a later argument's type
      names an earlier argument's value, as in
      `getProven : (arr : Array a) -> (i : Int where 0 <= i && i < Array.length arr) -> a`.
      `where` is already a keyword (classes), and free in a type. Open:
      the solver (Z3, or a decision procedure for linear integer arithmetic
      written in Geng), and whether `Int`'s 32 bits are modelled, since
      `i + 1 > i` is false at 2^31 − 1.
      **The payoff is as much new APIs as caught bugs**: `Array.getProven`, with
      no `Maybe`, is a refinement type's API, not a dependent type's. Its
      bounds check can be dropped only if every caller was checked. A
      compiler that parses refinements and erases them unchecked, as the
      Haskell one would, must not drop it: an unproven call that slips
      through would corrupt memory natively, where a kept check crashes
      cleanly. So the first version keeps the check, and the refinement
      removes only the `Maybe`; dropping the check is a later, measured
      optimization, behind a mark in Core that the program's refinements
      were verified. *Gilbert, 2026-10-09: the Haskell compiler will be
      dropped at some point, so this constraint is temporary, not a reason
      to shape the design around it.*
      **A census of "impossible" branches, beside the crashes and clamps.**
      Count the `when` branches in Geng's own code (`core`, the packages,
      the compiler's Geng half) that their authors marked impossible, or
      that answer a placeholder to appease exhaustiveness, and classify
      each: a *size* fact (linear arithmetic over a measure such as
      `Dict.count`), a *membership* fact (a key known to be in a `Dict`,
      which needs set reasoning in the solver), or a *structural* fact
      (back-pointers, as in a doubly-linked list held in a `Dict`, which
      needs far more than refinements). For each, say whether the design
      would remove it, and whether restructuring the type so the state
      cannot be built is the cheaper answer. Look hardest for branches that
      are reachable after all: Gilbert's `gren-lrucache` had one, `put`'s
      "impossible" `Nothing`, reached by `newLRUCache 0 |> put "a" 1`, and a
      refinement checker would have refused it until the size was
      constrained.
      *A fourth class, from the same package rewritten (its 1.0.1): a
      **pairing** fact between two collections.* The cache is now two Dicts,
      each key's value and last-used tick, and the keys by tick. Their
      agreement splits four ways. Equal counts, the same keys
      (`Dict.keySet entries == Dict.valueSet recency`) and fresh ticks
      (`Dict.maxKey recency < nextTick`) are measures, arithmetic and sets,
      which a first design reaches: it would prove the kept `size` field,
      `insert`'s "not already there", and `put`'s room after an eviction,
      and a `Dict.first` refined to a non-empty `Dict` drops
      `evictOldest`'s `Nothing`. That each tick names its own key,
      `recency[entries[k].tick] == k`, is not: it is a property of every
      key–value pair, mentioning the sibling Dict, and stating it takes a
      refinement on the Dict's value type over its key, Liquid Haskell's
      *abstract refinements*. Without them it stays trusted, in the two
      lines of `delete`. Any bidirectional index has this fact, so the
      census should count it as its own class: it marks where plain
      refinements stop.
      *An API to start from, 2026-10-10 (D660, `m3-sweep.md` §SW32.2):
      `Bytes.getProven : (b : Bytes) -> (i : Int where 0 <= i && i < Bytes.length b) -> UInt8`.
      `Protobuf.Wire.byte` (`packages/protobuf/src/Protobuf/Wire.geng:80`)
      is a size fact for the census: "an offset the caller has checked is
      inside the input", answering 0 for the `Nothing` it cannot meet, where
      the caller checked `at + n <= Bytes.length data`. On node it is also
      §BA4's whole cost, the `Just`, gone with the check kept. `varintEndFrom`
      beside it keeps its `Maybe`: there the input really can end.*
      *What the survey must settle, from the same discussion (2026-10-10).*
      Gilbert: done well, this is a feature worth having in Geng, since no
      program can write a read that crashes today and a precondition in the
      type gives one that cannot crash and needs no `Maybe`. The pattern is
      not `core`'s alone: `core` holds the trusted primitive (`getProven`'s body
      is `primGetU8`, proved from its own refinement), and any package can
      export a function built on it whose refinement its own body proves,
      such as a `Protobuf` `fixed32 : (b : Bytes) -> (at : Int where 0 <= at
      && at + 4 <= Bytes.length b) -> Int`. A caller meets the precondition
      with the test it writes anyway: the checker is path-sensitive, so
      inside `if at >= 0 && at + 3 < Bytes.length b` four `getProven`s are
      proved, and without the test the call is refused at that call.
      - **`Int` is 32 bits, and the obvious test is unsound.** `at + 4 <=
        Bytes.length b` holds for `at` near 2^31 − 1, where the sum wraps
        negative. Liquid Haskell models `Int` as an unbounded integer and
        would prove that read safe. Geng's checker must model the wrap (bit
        vectors, or linear arithmetic with each `+` and `-` given its own
        overflow obligation), or the survey says which tests it accepts,
        such as `at <= Bytes.length b - 4`, whose subtraction cannot wrap
        when the length is at least 0.
      - **Loops carry their invariant in a refinement.** A recursive reader
        that walks `at` up to a checked end needs the end's fact on its own
        argument. Measure how many of Geng's own loops liquid inference
        (inferred predicates from a set of qualifiers) reaches, and how many
        need the author to write one.
      - **A refinement is part of a module's interface.** Callers in other
        packages are checked against it, so it is carried in the interface
        a package publishes; tightening it breaks callers, and a semver check
        must see that.
      - **No unchecked form for programs.** An "unsafe, trust me" call would
        bring back a crash, or natively a corrupted heap; the trusted
        primitives stay in `core`.
      - **Errors name the call and the fact.** "cannot show `at <
        Bytes.length b`" at the call, with the facts the checker had there,
        is the bar; an error from a solver that names neither is not
        usable.
      - The same pattern turns other `Maybe`s a programmer knows are `Just`
        into plain values: `Array.getProven`, the first element of an array
        known not to be empty, a `Dict` lookup of a key known to be present
        (a membership fact, which needs sets in the solver).
- [x] **A pinned bootstrap compiler for the self-hosted compiler**
      (`m4-refine-wrap.md` Dnene64). The front end's first build is now
      unchecked and its second checked and reproducing itself, which got
      past an old `app` that could not read a newer Core. A compiler written
      in Geng alone keeps that, and still needs its first stage to compile
      the new sources: to decide, a bootstrap release the compiler's and
      `core`'s sources are held to by a gate, moved past a feature before
      the compiler uses it.
      *Dnene64, 2026-11-21: Gilbert asked whether the self-hosted compiler
      has the problem; the Haskell-binary half of it goes, the rest is this.*
      *Dgmk100, 2026-12-17 (`releasing.md` §RL22.26): the JavaScript front
      end's first build needs no earlier `app` now, `compiler/bootstrap.js`
      writing the backend's command; a compiler in Geng alone still needs a
      first stage, which is this item.*
      *2026-12-18, on gmktec7 (`m4-self-host.md`): Gilbert, the port starts,
      on a branch `compiler`, and an installed 0.1.0 is the first stage:
      it compiles the compiler in Geng, and the in-tree Haskell is only
      the oracle. §SH7 works out the stages and what the compiler's
      sources may then use; §SH8 proposes six phases, the solver measured
      first; six questions in §SH9.*
      *Done, Dnene185, 2026-12-19, on nene (`m4-self-host.md` §SH11): the
      published `v0.1.0` is stage 0, pinned in `compiler/stage0.env`;
      `build_front_end.sh` builds with it, and the gate `stage0` holds a
      cold stage 3 to stage 2 byte for byte. The compiler's sources are held
      to 0.1.0 and its standard library; `std/` on the branch is not
      (Dgmk103).*
- [ ] **Before 0.2.0: the compiler's faults are tested on the native geng, by
      a small program of their own** (Gilbert, 2026-12-27, on nene). `geng`
      is a native program now (`m4-self-host.md` §SH89), and its handling of
      a write that fails and of a program that does not start is still held
      by simulating node's build of it (`m4-simulation.md` §SM23 to §SM28),
      with recordings of what `erlc`, `escript` and `clang` do. That does
      not run the native host's own files and processes, which are what
      ships, and a runtime change makes the recordings again.
      *A shape for it, not decided:* a small C library loaded before the
      program (`LD_PRELOAD`) that counts its writes, renames, opens and
      program starts and fails the one it is told to. A script counts them in
      a build that works, then builds once for each with that one failing,
      and holds that each reports it, exits 1 and leaves the last good output
      and a cache the next build can use. The native build must link libc
      dynamically for it, as it does. What it would not have is the
      simulation's choice of the order tasks run in, so what the front end's
      simulations hold about order is to be listed first.
      *Then:* node's build is kept for this gate and for a machine with no
      native runtime (Dnene232). With this only the second is left, and
      whether that is worth a second host is to be asked again. `geng
      simulate`, for applications, does not need it.
- [ ] **Source maps point a large share of definitions at the wrong
      place** (`m4-self-host.md` §SH16, Dnene189). Read with node's `SourceMap`, the
      front end's map puts 267 of 2,045 top-level definitions at their
      name; corpus maps miss the same way (`prim-coverage`'s `q101` points
      past the end of its file), and the Geng backend writes those maps byte
      for byte, so the format is what is off. A likely cause, not yet
      checked: a mapping's file is the definition it is emitted in
      (`_home env`), its position the expression's span, which inlining
      can bring from another module. (§SH16 also said the Haskell could
      not write the front end's map within 48 GB; §SH18 withdraws that: it
      writes it in 7.4 s and 1.26 GB.) Fix in the Geng backend after the cut, when nothing has to match the
      Haskell: give a mapping its span's own file, and check the map the
      way §SH16's script does (`bench/js/check-map.js`). *Nothing has to match
      the Haskell since §SH94, so this is ready to be done.*
- [x] **The JavaScript hand-off costs about 4 s a build of `compiler/` on
      node** (`m4-self-host.md` §SH18). Measured on nene: a warm build is
      12.1 s against 8.3 s with `GENG_JS_BACKEND=binary`, a cold one 25.8 s
      against 22.3 s. The binary takes 0.6 s more (writing the stage costs
      more than the JavaScript did), and the worker 3.6 s, of which 2.35 s
      links again what the binary linked to choose the extern files. The
      double link goes at P3, which moves the rest of the link to Geng
      (§SH8); the worker's work natively is 1.35 s, which a build gets at
      the end, when the host is native (Dnene187). Nothing to do before
      then unless a build's time is held to it.
      *Closed 2026-12-29 (`m4-self-host.md` §SH94): there is no hand-off; one
      process writes the JavaScript from the Core in memory (§SH78).*
- [ ] **The native compiler wants a 32 MiB nursery** (`m4-self-host.md`
      §SH33, §SH34). Measured on nene, `appends` alone on the front end's Core in
      the scratch native driver: 34.4 s with the runtime's 4 MiB budget,
      30.5 s with `GENG_NURSERY` at 32 MiB (promoted 5.3 GB to 3.3, minors
      40,749 to 5,086), 31.3 s at 128 MiB. The runtime's default is every
      native program's, with its memory and its pauses, so the compiler is
      to set its own when the host is native (Dnene187), with nothing to
      set it in before then: the front end runs on node. Gilbert agreed to
      the 32 MiB, 2026-12-22. An application says its nursery in
      `[native]`'s `nursery-mib` since Dnene198 (§SH34), so what is left is
      `nursery-mib = 32` in `compiler/geng.toml` when it is built native.
- [ ] **The compiler reads `nursery-mib` from `geng.toml` itself**
      (`m4-self-host.md` §SH34, Dnene198). `Compiler.Outline` checks the
      key but its `AppOutline` does not carry it, since stage 1 is built
      against 0.1.0's `AppOutline` (Dgmk103) and a new field breaks one of
      stage 1 and stage 2 whichever way it is written.
      `Terminal.Native.nurseryOf` reads the manifest a second time instead.
      When stage 0 is a release with the field, the field replaces the
      read.
- [x] **A Core type's interning key costs the native solve 9 s on puritty's
      `Main`** (`m4-self-host.md` §SH42, 2026-12-23). Dnene195's `tCon`,
      `tFun`, `tRecord`, `tVar` and `tForall` build each node's key as a
      string (a tag, every child's id in decimal, the names joined) before
      the C table looks it up. The solver's `Names` makes a Core type for
      every node type, so `Main`'s dumped constraint solves in 24.5 s natively
      where it took 14.9 s before `32f384140` (bisected); with no id worked
      out it takes 16.0 s, and with the table answering at once and the keys
      still built, 25.5 s; `perf` puts 48.8% of the run under the key
      helpers and the table, half of it collections. The way out is a key
      that is not a string: the
      tag, the names and the children's ids handed to the table as they
      are, hashed there, and copied only the first time.
      Done (§SH43): `internNode` takes the tag, names and ids, and the
      native solve takes 18.4 to 19.0 s.
- [ ] **Interning still costs node 34 s on puritty's `Main`'s solve**
      (`m4-self-host.md` §SH43, 2026-12-23): 143.5 to 149.9 s, against
      113.9 s with no id worked out. The JavaScript table joins each node
      into one string key, which V8 hashes in full for every look-up.
- [ ] **Node's solve is 45 s slower than §SH12's with no id at all**
      (§SH43): 113.9 s on puritty's `Main`, against §SH12's 69.1 s, where
      natively the same comparison is 16.0 s against 14.9 s. Not bisected;
      the node version moved from 22.22.3 to 22.24.0 between them.
      Both node items are notes, not work (Gilbert, 2026-12-23): node is the
      host only until P5's native one, so the slowdown is temporary.
- [ ] **A dependency's package is decoded whole on every build**
      (`m4-self-host.md` §SH52, 2026-12-24). Dnene207 would decode an
      interface only when a module that imports it is compiled; the builder
      decodes each `package.pb` and makes every module's instances again,
      0.20 s of a warm build of `compiler/` natively (0.14 s of puritty's),
      against 0.05 s for the project. Not built: a warm build is 0.29 s
      against the binary's 0.77 s already.
- [ ] **Refusals of a dependency not yet carried by the builder in Geng**
      (§SH51): `refuseDebug` (Dnene102) and `targetDrift` (D318), both
      asked of a package's Core cached or not, so `package.pb` has to keep
      what they read; and a dependency's syntax, crawl and compile errors,
      held by `show` only in step 5.
- [ ] **A cold build in Geng compiles one module at a time** (§SH52):
      natively 7.65 s for `compiler/` against the binary's 6.17 s on every
      core, 38.5 s for puritty against 27.6 s, puritty's project 34.7 s of
      which `Main`'s front was 25.0 s in §SH45.
- [x] **An accessor whose field is a function crashes Core's lowering**
      (found in `m4-self-host.md` §SH41, 2026-12-23). `apply : { f : Int ->
      Int } -> Int -> Int` with `apply = .f` typechecks, then the compiler
      stops with `Core.Lower.Expression: an accessor is not a one-argument
      function`, in the tree and in 0.1.0: Core flattens the accessor's type
      to `TFun [record, Int] Int`, and `accessor` takes only `TFun [record]
      result`. The fix is to eta-expand over the rest, `\r a -> r.f a`, as
      `ctorValue` does for a constructor. `internal/front`'s
      `Constrain.Pattern` writes `\acc -> acc.gen`, and keeps it while stage 0
      is 0.1.0. **Done** in both compilers, `m4-self-host.md` §SH77.
- [ ] **The Geng parser refuses a two-argument variant the binary parses**
      (`m4-self-host.md` §SH40). `type T = T Int Int` is a parse error in
      `std/compiler`'s parser and `CustomTypeTooManyParams` in canonicalize
      in the binary's; `reject/canonicalize-custom-type-too-many-params` says
      `"parses": false`. The front's parser (`internal/front`, Dnene205)
      parses it since §SH40's last five, so that canonicalize refuses it as
      the binary does; `std/compiler`'s still refuses it, until the two
      copies of the parser are one (below).
- [ ] **Two copies of the parser** (`m4-self-host.md` §SH39, Dnene205).
      The front's parser and tree are `internal/front`'s copy of 0.1.0's
      `std/compiler`, changed there to carry what the Haskell's
      canonicalizer reads and the Haskell's syntax errors, since the
      compiler cannot use a type `std/compiler` changes before a stage 0
      has it (Dgmk103). When 0.2.0 is stage 0, `std/compiler` takes the
      front's parser and the copy goes.
- [ ] **The Geng parser takes six programs the binary refuses**
      (`m4-self-host.md` §SH38): an `infix` declaration outside a kernel
      package, `instance` without `where`, `"\u{1F}"`, and an `else` or a
      record's or record type's `}` in column 1. The cases are
      `corpus/reject/syntax-*`, without `"parses": false`; the parser's port
      (P4 step 5, Dnene202) refuses them, and then each case says it. `geng
      fmt` formats the last three into programs the binary builds.
- [ ] **`accept/builder-outgrown` overflowed node's stack once on
      `geng-hs-spec`** (`m4-self-host.md` §SH38), in `Array.foldlHelp`,
      during a full gate run (1 of 11,408 case-runs); alone it passes five
      times of five. Not yet measured: how close its recursion is to node's
      limit, and whether a loaded machine's later optimization is what
      tips it.
- [ ] **Lint refuses what `float` writes for two of the front end's
      definitions** (`m4-self-host.md` §SH20). With `GENG_CORE_LINT=1`, the
      binary stops after `float` on `compiler/`'s program: `name` shadows a
      binder in scope in `Geng.C.Low.Lower.lowerCase`, and `env0` in
      `Geng.Refine.Check.Walk.Effects.callbackLambda`. `Core/Pass/Float.hs`
      floats a name bound in two sibling scopes by design, and
      `Core/Lint.hs`'s rule forbids it, so one of the two is wrong. No corpus
      case does it, so the gates that lint (`core-golden`) do not see it.
      Not yet looked into: which is wrong, and whether a backend that does
      not rename locals is hurt by it. P3's `float` copies the binary, so
      the decision is made once, after the cut.
- [x] **How long the Haskell compiler is kept, and when the self-hosted,
      Geng-based compiler takes over.** The Haskell compiler is useful as a
      point of comparison with Gren; M4 already gates the self-hosted
      frontend on byte-identical Core against it, phase by phase. To decide:
      whether it is kept after that as an oracle, for how long, and how far it
      follows upstream Gren meanwhile; and whether new language features such
      as the types above are built only in the Geng-based compiler, which
      would make them the point at which the two stop being comparable.
      *D761, 2026-10-17 (`m3-closeout.md` §CL8): Gilbert, "at the end we're
      going to replace the haskell compiler with a compiler written in geng";
      meanwhile its front end's costs are recorded, not fixed, as the
      rebuild importing 1,024 modules is.*
      *Dnene186, 2026-12-19, on nene (`m4-self-host.md` §SH12): P1, the
      solver ported to Geng (`internal/solve`), writes the Haskell's result
      byte for byte on 920 modules, the corpus's and puritty's. Natively it
      solves puritty's `Main` in 14.6 s against the Haskell's 14.1, on node
      in 69.1 s with a 17 GB heap. The dump hook (`GENG_DUMP_SOLVE`) goes
      with P4.*
      *2026-12-20, on nene (`m4-self-host.md` §SH20): P3 steps 1 and 2, the
      passes `float`, `floatin`, `mutual`, `tailcall` and `case` in Geng
      (`internal/passes`), write the binary's bytes on every corpus case
      for node, native and the BEAM and on the front end; on node they take
      about three times the binary's time.*
      *2026-12-20, on nene (`m4-self-host.md` §SH21): P3 step 3, the
      whole-program passes `specialize`, `foldspec`, `transient`,
      `arraytr`, `arraypop`, `mono`, `inline` and `inlinematch`, write the
      binary's bytes on every corpus case of each target that runs them and
      on the front end; on node the front end's six take 3.6 times the
      binary's time.*
      *2026-12-20, on nene (`m4-self-host.md` §SH22): P3 step 4, `inplace`,
      `drop` and `appends` in Geng, write the binary's bytes on every
      corpus case of node and native and on the front end; on node they
      take 4.8, 7.0 and 7.2 times the binary's time there.*
      *Dnene192, 2026-12-20, on nene (`m4-self-host.md` §SH23): P3 step 5,
      every report the passes write in Geng (the dump, the inline, quad and
      ownership reports, the four censuses) writes the binary's bytes on
      every corpus case of each target, the front end and `corpus/quad/`;
      asked for nothing, the passes take their earlier time. The
      specializer's report goes with the cut (step 6).*
      *Dnene193 and Dnene194, 2026-12-21, on nene (`m4-self-host.md`
      §SH25): P3 step 6, the cut: the binary stops at `front` for every
      target and the worker runs the passes, the link's checks and dumps and
      the extern choice. The passes' quadratic spots the corpus never showed
      were fixed; `scaling` fails only `type-depth` at 4,096, where every
      node's type is walked and Geng's Core types have no identity. The
      worker's heap is three quarters of the memory the process may use.*
      *Dnene195 and Dnene196, 2026-12-21, on nene (`m4-self-host.md`
      §SH26, §SH27): Geng's Core types carry an interned id, height and
      closed and named flags, from an `@externPure` table with a node, a C
      and an Erlang form; `InPlace` and `FloatIn` answer per type from a
      table by id, the closed and alias questions read the flags, and the
      wire writer keys its type table on the id. `Specialize` builds a
      nested witness once. `scaling` passes, `type-depth` at 4,096 too;
      what still grows faster than the program is `Specialize`'s string
      witness keys (D746's ids would end it).*
      *2026-12-22, on nene (`m4-self-host.md` §SH28 to §SH35): P3 is done.
      Native `inplace`, `drop` and `appends`, step 7's question, were the
      minors' weak list (Dnene197) and work the binary's lazy fields never
      do; natively native's list of passes takes 49.8 s, the binary 42.5 s,
      node 155.1 s, every output byte for byte.*
      *2026-12-22, on nene (`m4-self-host.md` §SH36): P4 surveyed. On a
      cold build of `compiler/`, the binary's own work is about 3.4 s of
      CPU (`perf`), a fifth of it writing Core for the worker, which goes
      rather than being ported; the rest of its 26.6 s is its parallel
      collector. Five questions wait for Gilbert: the interface format,
      parallel builds, syntax errors and Dgmk102, the order, and the front
      in the worker.*
      *2026-12-22, on nene (`m4-self-host.md` §SH37): Gilbert took all five
      leanings, Dnene199 to Dnene203: interfaces as a `.proto` schema, one
      module at a time, Dgmk102 for syntax errors too, the pipeline's order
      with each piece held to its oracle, and the front in the worker.*
      *2026-12-22, on nene (`m4-self-host.md` §SH38): step 1's first round.
      295 syntax cases pin the binary's report and constructor for 290 of
      `Error/Syntax`'s 314 constructors, every one the parser can reach, and
      82 of its 83 literal titles; they run on `geng-hs` only (Dnene204).
      The renderer's own branches were 77% run; 73 cases more, found by
      varying each case's token at its error under `hpc`, make it 89% of
      its alternatives and 90% of its expressions, 368 cases in all.*
      **D797, 2026-10-20 (Gilbert agreed): the Haskell front end stays
      through refinement types and the native application that follows
      them; the self-hosted front end is ported after both.** M4's work is
      now refinement types, then a difficult native application (new
      packages, many ports) to see how Geng holds up, then WASM or the JVM.
      The reasons, measured or read off the code that day:
      - *The port is large.* The fork's Haskell is 77,829 lines; what a Geng
        front end would still have to write is canonicalize (5,002), type
        inference (5,620), reporting (13,085), Core's lowering and passes
        (16,025) and the JavaScript generator (5,612). The parser
        (`compiler-common`), the Core wire reader and the BEAM and C backends
        are already Geng. Porting first would put that, gated phase by phase
        on byte-identical Core, in front of both pieces of work.
      - *A new front end would confound the application.* The application is
        there to find what Geng lacks; on an untested front end every
        surprise has two suspects. Its ports, packages, runtime and backend
        do not depend on which front end compiled it.
      - *Refinements need not be Haskell work thrown away.* The refinement
        checker is written in Geng, as the backends are: the Haskell side
        parses the syntax (into both parsers, D86, as any syntax change
        must), carries each predicate into Core and runs the checker over
        Core as lowered, before any pass rewrites it; the refinements are
        erased after it. The solver, the path-sensitive checking, the
        32-bit wrap and the error messages then carry over to the
        self-hosted compiler unchanged, and since erased Core is unchanged
        the Haskell compiler stays a valid oracle for the port, which
        answers this item's "stop being comparable" question.
      - *To settle first in the survey:* whether lowered Core carries what
        the checker needs (positions fine enough to name the call, the case
        structure, the written names), and what the wire format must add if
        not. If it cannot, the checker belongs in the Haskell type pass,
        and this decision is to be looked at again.
      - *The port comes after the application*, against a language that its
        refinements and the application's findings have settled, so it is
        done once.
      *Answered 2026-10-20, D798 (`m4-refine.md` §RF1–§RF5): lowered Core
      carries what the checker reads (spans on every node, written names,
      `&&` and `if` as cases on `Bool`, `Int`'s comparisons and arithmetic as
      a fixed table of instance names, measures as calls, no call opened),
      so D797 holds. What it lacks is the refinements: a field on `Binder`,
      schema v8, from both parsers through canonicalize and the type checker.
      The checker runs after the Haskell process over the Core it already
      writes to `.grenc`, not at a stage cut, which would redo the front end
      (§DS6.6). The rest of the survey is §RF6, the census first.*
      *The census, 2026-10-20 (`m4-refine.md` §RF7): 748 sites, 350
      impossible branches, RT1 removes 122 with or without a written
      invariant; the wrap is the finding (§RF7.5).*
      *`Int`'s 32 bits, 2026-10-20 (`m4-refine.md` §RF8): unbounded `Int`
      proves all five wrap defects safe; obligations on each `+` and `-` a
      fact depends on refuse them in linear arithmetic at 0.2 ms a
      condition; a length cap of 2³⁰ − 1 proves the cursor and midpoint
      idioms again. Three questions for Gilbert (§RF8.5): obligations, the
      cap and its value, obligations only where a refinement depends.*
      *Answered: D799 (obligations, M1) and D800 (only where a refinement
      depends); D801, no cap on lengths for now, to look at again after
      the native application with its count of refused sums.*
      *The solver, 2026-10-20 (`m4-refine.md` §RF9): a 1,078-line Omega test
      in Geng agrees with Z3 on §RF8's 146 conditions and on all 1,981 of
      2,000 random problems it decides, at 0.1 ms a condition natively and
      0.38 on node; Z3 is 40 MB. Three questions for Gilbert (§RF9.6): the
      procedure in Geng, Z3 as a gate's oracle, sets after RT1.*
      *Answered: D802 (the procedure in Geng), D803 (Z3 as a gate's oracle,
      a development dependency), D804 (sets after RT1).*
      *Loops, 2026-10-20 (`m4-refine.md` §RF10): inferred invariants prove
      23 of `core`'s 34 unchecked reads with no annotation; the open 11 are
      3 caller-checked helpers and 8 a richer reader reaches; 38 of 72
      `Maybe` reads in loops use `Nothing` as the loop's end. Two questions
      for Gilbert (§RF10.5).*
      *Answered: D805 (invariants inferred, contracts written) and D806
      (candidates from the program's comparisons too).*
      *Interfaces, 2026-10-20 (`m4-refine.md` §RF11): 14 of 119 reachable
      sites are in an exposed function; semver by entailment (an argument
      that asks no more, a result that promises no less) decides nine cases
      as intended; four questions for Gilbert (§RF11.5).*
      *Answered: D807 (magnitude by entailment, MAJOR when undecided), D808
      (arguments, literals and `core`'s measures only), D809 (exact
      arithmetic in a refinement), D810 (the comparison in the CLI over Core;
      documentation prints refinements).*
      *Errors, 2026-10-20 (`m4-refine.md` §RF12): the Geng procedure gives
      counterexamples, all 1,513 checked by Z3 sound, nearest 0; four drafts
      on census sites; three questions for Gilbert (§RF12.5).*
      *Answered: D811 (the five parts), D812 (Core carries the source text),
      D813 (rewrites from a fixed list only).*
      *Syntax, 2026-10-20 (`m4-refine.md` §RF13): `(name : Type where
      predicate)` on any argument or the result, naming any argument; free
      today in both parsers; a predicate grammar in the type parser avoids
      the Expression → Type import cycle. Three questions (§RF13.5). §RF14
      is the order of the work. The survey's seven items are all written.*
      *Answered: D814 (the form, any argument named, callbacks included),
      D815 (a predicate grammar in each type parser), D816 (aliases, record
      fields and expression annotations after the native application).
      The census's defects are fixed (§RF15).*
      *Step 1, the syntax, built 2026-10-20 (`m4-refine.md` §RF16): both
      parsers read `(name : Type where predicate)`, the formatter prints it
      on one line (D820), and `geng make` refuses it until it is checked
      (D819). `docs/user/refinements.md` drafts the user's page from the
      decisions.*
      *Step 2, names and types, built 2026-10-21 (`m4-refine.md` §RF17): a
      predicate's names resolve against its signature and it is type-checked
      as a `Bool`, its operators at `Int`; a name nothing reads is refused
      (D821); a predicate reads only `Int`s directly and compares sums
      (D822); D819's refusal now follows the type checker. Gilbert answered
      §RF17.4 the same day: a `let`'s predicate reads the arguments the
      signatures around it name (§RF17.5, D823).*
      *Step 3, into Core, built 2026-10-21 (`m4-refine.md` §RF18): every
      named signature is a table on `Module`, wire field 18 at version 7
      (D824), each predicate lowered as a body is with its source text, read
      by all three codecs; `GENG_UNCHECKED_REFINEMENTS` builds one unchecked
      so that `core-golden`'s `probe/refined-signatures` pins it (D825).*
      *Step 4, the checker, planned 2026-10-21 in five pieces (`m4-refine.md`
      §RF19, D826–D829); piece 4a, the solver, is built as
      `packages/refine` with its own suite (§RF20); piece 4b, the
      conditions, walks lowered Core and `harness/refine.py` pins its report
      over `corpus/refine/` (§RF21); piece 4c, D799's obligations, gives
      each sum a goal reaches its own obligation (§RF22, D830); piece 4d
      infers each loop's invariant over a probe walk and checks it at every
      call (§RF23, D831, D832); piece 4e checks every build on every target
      and refuses on the checker's word, retiring D819 (§RF24, D833–D835).
      **Step 4 is done.** Next: step 5, the Z3 gate over every condition.*
      *Step 5, the oracle gate, built 2026-10-21 (`m4-refine.md` §RF25,
      D836–D838): `harness/oracle.py` puts every question the checker asks
      its solver to Z3 5.1.0, models included, over `corpus/refine/`, the
      accept and reject cases and every module of `core`. Z3 agrees on all
      2,651. Repeated hypotheses had left two of `core`'s undecided at the
      branch budget, and are dropped (D838). Next: step 6, the errors.*
      *Step 6, the errors, built 2026-10-21 (`m4-refine.md` §RF26,
      D839–D844): a refused goal is an error of its own with D811's five
      parts, its excerpt from the source the CLI sent the binary, its facts
      the goal's cone written as a program would, and D813's two rewrites
      offered only when the solver proves them. `refine.py` pins 33 errors
      over eight cases; a build stopped for the checker holds its
      `Success!`. Next: step 7, `core`'s refined API.*
      *Step 7's first piece, `core`'s primitives, built 2026-10-21
      (`m4-refine.md` §RF27, D845–D852): `Core.Prim`'s preconditions on
      `Array`'s, the transient's and `Bytes`' index primitives as trusted
      refinements, and all 271 goals `core` then owes proved, held by
      `corpus/refine/core`; no build checks `core` (D845), *unless it is not
      the `core` that case proved, by the fingerprint the case records
      beside the binary (`m4-refine-wrap.md` §WR94, Dnene73, review R16,
      2026-11-25)*. Three checker
      defects fixed (D848–D850), and four sums in the merge sort that wrapped
      past 2^30 elements (D851). Next: the API, §RF28.*
      *Step 7's second piece, the API, built 2026-10-21 (`m4-refine.md`
      §RF28, D853): `Array.getProven` and `Bytes.getProven` with the index refined
      and no test, nine `Array` functions' result lengths and the indexed
      callbacks' index; a predicate that gives the caller a fact owes it
      nothing, in the build's cut and in D829's refusal, and a function
      passed for a refined callback is checked as the lambda that calls it.
      320 goals in `core`, all proved. **Step 7 is done.** Next: step 8,
      semver.*
      *Step 8, semver, built 2026-10-22 (`m4-refine.md` §RF29, D854–D856):
      `geng package diff`, `bump` and `validate` decide a changed refinement
      by entailment in the CLI, over both versions' Core, between two runs
      of the binary; each place is matched by path and asked knowing the
      starting version's requirements on its arguments, and a MAJOR shows
      values that break it. The docs and the diff print each signature's
      names and predicates. `corpus/refine/semver/` holds §RF11.4's nine
      changes and the callbacks' in three cases; Z3 agrees on their 48
      questions. **Every step of §RF14 is built.** Left: a package's own
      goals unchecked by `validate`, and the rest of §RF29.3.*
      *A package's own goals surveyed 2026-10-22 (`m4-refine.md` §RF30,
      D857): `geng make` with no module, `geng docs` and `validate` accept a
      package whose goals are not proved; every application listing it is
      refused for them, imported or not, and pays 0.87 s a build where 0.29 s
      without it. Gilbert's answers are D858–D861: correctness first.*
      *Built 2026-10-22 (§RF31): `geng make` in a package and `validate`, a
      first release too, refuse a package whose goals are not proved; an
      application still checks every dependency each build (D860), and a
      dependency's error names the package and version (D861).
      `corpus/refine/package/` holds it. Left: (b) below, and `bump`/`diff`
      do not check own goals.*
      *Closed 2026-12-29 (`m4-self-host.md` §SH94, Dnene235): the compiler is
      the one in Geng, a native program, and the Haskell is removed; the tag
      `haskell-last` marks the last commit with it.*
- [x] **`Bytes`' sizes reach unchecked writes** (`m4-refine.md` §RF27.4):
      *Done 2026-10-22 (§RF32, D863, D864): every write into a bytes
      transient is proved within its length, the new measure
      `Bytes.Transient.length`; a size past 2^31 − 1 ends the program naming
      the limit, and `flattenChecked`, `encodeChecked`, `toHexStringChecked`
      and `toStringLossyChecked` answer `Nothing`. `arr_append`'s half was
      already a crash naming the limit natively.*
      `Bytes.flatten` sums its pieces' lengths with `+`, which wraps past
      2^31 − 1 bytes in all, and `toHexString` sizes its output as
      `count * width - (width - 2)`, which wraps past about 715 million bytes;
      the buffer `Bytes.Transient.new` makes from either is smaller than what
      `bt_set_bytes` and `bt_set_u8` then write, and natively those index
      without a check. `Bytes.Transient` has no length to refine them by.
      Needs the transient's size as a measure, and a decision on what a
      `flatten` past `Int`'s range answers. A trusted `arr_append` assumes
      the same of arrays: natively the sum of the lengths is formed in 32 bits.
- [x] **A callback's result requirement is compared without its arguments'
      facts** (`m4-refine.md` §RF29.3): *done 2026-10-22 (§RF33, D865):
      each way is asked knowing what both versions promise the callback's
      arguments; `corpus/refine/semver`'s `bounded` is a PATCH and
      `stretch` a MINOR, both MAJOR before.*
- [x] **Refined type aliases** (`m4-refine.md` §RF34, D816, D866):
      *built 2026-10-22 (§RF35, D867–D872): the whole body refined, no
      value parameters, refused where no value is named; `core`'s `Basics`
      exposes `Nat`, and its 16 `0 <= x` places use it.* Surveyed first: `type alias Nat = (n : Int where 0 <= n)`
      parses and formats today; only `canonicalizeAlias` refuses it.
      Expanded at the signature position it is used in, it needs nothing of
      the checker; its predicate must go in the defining module's interface
      so that D99 recompiles its users. An alias refines its own value only,
      21 of `core`'s 132 refined places; the index shape (20) needs value
      parameters.
- [x] **The Haskell backend's memory on puritty's app: about 10 GB for any
      change, 16.6 GB when `Main` changes** (measured 2026-11-19 on nene,
      puritty's `app/build.sh`, every process the build starts sampled every
      0.2 s; puritty's `sftp.md` FT13). The memory is `geng`'s alone, the
      fork's Haskell backend; `node`'s driver peaks at 1.6 GB and `clang` at
      0.6 GB after it. With nothing changed the build hits the cache and
      `geng` peaks at 1.7 GB. A comment changed in `Clock.geng` (85 lines)
      takes it to 10.3 GB, and in `Main.geng` (8,400 lines) to 16.6 GB,
      each about 160 s in `geng`, both peaks some 55 to 59 s in. So most of
      it is a pass over the whole program, which splitting `Main` cannot
      lower; the 6 GB more when `Main` changed might or might not shrink
      with a split, untested. A build under puritty's 12 GB cap was killed
      for it, and puritty now builds under 24 GB. Recorded, not fixed (D761):
      a target for the Geng-based compiler, and a size a CI machine must
      have until then. Which pass holds it is not measured.
      *Closed 2026-12-29 (`m4-self-host.md` §SH94): that backend is gone. What
      the compiler in Geng takes on puritty is §SH92's and §SH93's to say.*
- [ ] **What refined aliases leave** (`m4-refine.md` §RF35.3): an alias
      with value parameters (D868), which `core`'s 111 places reading
      another argument would need; an alias of
      a function type with names inside it, and an alias whose body is
      another refined alias (`(s : Nat where s < 10)`), are refused; an
      alias's predicate rewritten the same way, or its name changed, is a
      MAJOR in the diff; an alias whose name nothing reads says "This
      signature names", where it is a type alias.
- [ ] **Refined record fields: puritty's `Screen` is the first case**
      (`m4-puritty.md` §VA25, E2; D816 deferred them "until the native
      application has shown whether they are wanted"). The probe's five
      hot `Builder` reads are in range, and the checker proves none:
      nothing tells it that `phys` answers a slot below `s.size`, that
      `s.size` is the length of `s.rows` and of `s.extent`, or that an
      extent is at most its row's length. With those as refinements of the
      record's fields, held at every update of it, the reads could be a
      refined `Builder.getProven` with no test: at most 73 instructions a line
      of `vte-scrolling` (816 → 743, built unchecked as a bound).
      *Gilbert 2026-10-27 (§VA26): not now; come back once the probe's own
      logic is smaller.*
      *2026-11-07 (`m4-refine-t1.md` TO7): `Screen`'s invariant written as a
      refined alias over its record (12 conjuncts) proves `slot` and `phys`;
      it cannot be `Term`'s field (D869), so `Term` repeats it, and its 44
      callers owe a `y` range their loops do not infer.*
- [ ] **A refined alias cannot be renamed or be another alias's field**
      (`m4-refine-t1.md` TO7, D869): `type alias Term = State.Term`, a
      package's re-export, is refused, and so is `{ screen : Screen }` in
      `Term`'s own alias and `term : Vt.Term` in an application's `Model`.
      A rename is the same alias, and a field of an alias could carry its
      predicate as Dnene14's signature record does; until then a refined
      record is held only inside the package that defines it.
      *2026-11-07 (TO8, Dnene15): a record with refined fields is refused
      there too, `{ inner : { index : Int where index >= 0 } }`, for the
      same reason.*
- [ ] **An extensible record cannot carry a field predicate**
      (`m4-refine-t1.md` TO8, Dnene15): `{ r | index : Int where index >= 0 }`
      is refused. The whole-record form over an extensible record is not, so
      the sugar could mean the same; refused until a program wants it.
- [ ] **Frame facts are most of a record invariant's writing**
      (`m4-refine-t1.md` TO7.1): once `t.screen.rows == t.rows` ties two
      records, each of puritty's 35 `Screen -> Screen` functions needs
      `r.rows == s.rows && r.cols == s.cols` on its result, though each only
      updates other fields. Inferring what a function keeps, or a shorthand
      for it, would remove most of them.
- [ ] **The checker's time grows with an invariant's conjuncts**
      (`m4-refine-t1.md` TO7.1): `vt` checks in 1.8 s with one, 39 s with
      17 and 4 min 21 s with 43 over two records, with 26 goals undecided at
      the 1024-case budget, each an invariant asked of an updated record.
- [ ] **A fact defined after it is tested is not reached**
      (`m4-refine-t1.md` TO6.1): `cp = if len > room then -1 else len`, then
      `if cp >= 0 then need (room - len)` is refuted, since the goal's cone
      follows a definition from its atom and never back (D1069).
- [ ] **An exposed operator is compared by its type only** (`m4-refine.md`
      §RF29.3, §RF33.2): a `Binop` in the docs carries no names. It cannot
      arise today: only `core` declares an operator, and none of its
      nineteen names a function a refinement can be written on (eight are
      class methods, the rest take `Bool`s or type variables, D822). Build
      it when `core` gains an operator whose function takes an `Int` or a
      type with a measure: names on `Docs.Binop`, the stage naming each
      version's function, verdicts for binops, and a test package that is
      `core`.
- [ ] **A fact moved between a callback's arguments is MAJOR**
      (`m4-refine.md` §RF33.4): each callback argument is compared without
      its siblings' facts, so `x <= y` moved from `y` to `x`, the
      conjunction unchanged, is MAJOR. Compare a callback's argument facts
      as one conjunction to make it a PATCH.
- [ ] **A long callback signature prints its parentheses alone on lines**
      (`m4-refine.md` §RF33.4): `geng package diff`'s D854 printer breaks
      `(` and `)` onto lines of their own around a callback that does not fit.
- [ ] **Growth past 2^31 − 1 has a checked form only in `Bytes`**
      (`m4-refine.md` §RF32.4, D864): `++` on `String` and `Array`,
      `String.repeat`, `Array.pushLast` and the rest end the program past the
      limit, natively with a message (a push onto a full builder segfaulted
      until review-2026-11-21 N4) and on node far sooner for a string, and
      have no `Checked` form; `os`'s lossy text ends it with
      `Bytes.toStringLossy`. Add one where a caller asks.
- [ ] **A refined build decodes every module** (`m4-refine.md` §RF24, D834):
      a warm build of `accept/refinements-checked` takes 1.11 s against 0.44 s
      unrefined, about a third of it in the CLI between the two runs, mostly
      decoding every module's Core, `core`'s 78 among them. Writing only the modules the checker
      reads (those with a signature or a call of a refined function) is the
      fix; D828's record is the other, and is not built. Revisit when a real
      program measures it. A refined dependency puts every application
      that lists it on this path: 0.87 s against 0.29 s (§RF30.2).
      D860 keeps that check; its other fix, a record per dependency version
      keyed by the version, its dependencies' resolved versions and the
      checker, is registered here and not built (§RF30.4's (b)).
      *Surveyed 2026-10-22 (`m4-refine.md` §RF36, D873): 2 of 196 accept
      cases, no suite and not the CLI pay it; the CLI with one
      `Array.getProven` call takes 6.65–6.73 s against 2.81–2.86 s, the front
      end run twice (1.2 s), all 210 modules decoded (1.34 s) and `Main`
      walked whole (1.02 s). Three fixes that skip no goal, a stage cut to
      what the checker reads, a walk cut to the owing definitions, one run
      held at the cut, wait on Gilbert (§RF36.5); the record stays
      registered.*
      *The three built 2026-10-23 (§RF37, D874–D876): the CLI with one
      `getProven` call builds in 3.04–3.09 s, `refinements-checked` in
      0.51–0.52 s against 1.20–1.23 s, and an application listing a
      refined package in 0.30–0.33 s against 0.26–0.29 s without it. What
      is left here is D828's record (D877), and `validate`, `bump` and
      `diff`, which still run twice (0.43–0.46 s for a first `validate`).*
- [ ] **A refinement error lists facts that name nothing the goal reads**
      (`m4-refine.md` §RF38, 2026-10-23): with `temps = Array.map f
      readings`, "What I know here" lists `Array.length readings ==
      Array.length temps` from `map`'s result refinement, and the
      counterexample gives `readings` a value, though the goal and the
      program's line name only `temps`. The fact is how `temps`' length is
      tied to anything, so leaving it out is a choice about what to show, not
      what to check. The report that found it called it lower priority; not
      surveyed.
- [x] **What the refinement census found** (`m4-refine.md` §RF7.4): **all
      fixed or settled, 2026-10-20 (§RF15, D817, D818).** `Bytes.Decode.bytes`
      and `sized` test what is left (`accept/bytes-decode-length-wrap`); `geng
      fmt` on right-nested parentheses is linear, 0.23 s where 6.04 s at depth
      24, on the library's `geng` and `main`; `protobuf`'s delimited ends and
      `geng protobuf`'s `\U` cannot wrap; `Fuzz.frequency`'s roll is bounded
      by its index; the CLI refuses a TOML file that is not UTF-8 and reads
      git lossily (D817); `gren-toml`'s empty path names no key (D818);
      `gren-diff`'s empty side is `0,0`; `SemanticVersion.fromString` is
      fixed in the fork; `os`'s capture limit and the C backend's
      `fieldTypes` under a `TForall` are fixed; the BEAM's `taskArg` is no
      defect, Core's function types being collapsed. Left: `upToNextBreaking`
      at 2³¹ − 1 (defensible), `HttpServer`'s IPv6 `Host` (upstream `url#7`),
      and `SemanticVersion`'s upstream report, not filed
      (`docs/upstream/compiler-common-semver-fromstring-drops-parts.md`).
- [ ] **A compile error's report can lose its last line under load.** Seen
      once, 2026-10-20, in the fourteen gates beside each other (`m4-refine.md`
      §RF16): `reject/extern-erlang-function-name` on `geng-hs` lost the
      "Detected problems in 1 module." tally that ends the report on stdout,
      and passed on every target run alone. The likeliest cause is the CLI
      ending the process before node has written a piped stdout; not looked
      into.
- [ ] **A BEAM source row found one of ten parallel children's sources
      freed under load.** Seen once, 2026-11-22, in the eighteen gates
      beside each other (`m4-refine-wrap.md` §WR68's run): `geng_rt_rules`'
      "a parallel child's source a handle was made for is kept by its
      parent's pass" wanted 10 alive and got 9; `beam` alone passed. The row
      counts after a `timer:sleep(20)` and a pass over 200 sources, so a
      late start is one reading; a source freed while a handle names it,
      which would be a runtime bug, is the other, and it is not looked into.
- [ ] **`interop/probe-link`'s first row fails under load.** Seen once,
      2026-10-24, in the fifteen gates beside each other: "the helper
      crashes" read "the server lives on" where `exits boom` is right, and
      `beam` alone passed. The driver ends one side, sleeps 50 ms, and
      reads each process's `'DOWN'` with `after 0`; the server's death is
      the helper's exit signal crossing the link, which on a loaded machine
      took longer than 50 ms. As with otp-state-machine's press-4 row, the
      fix is an event, not a margin, but the rows that expect "lives on"
      have no event to wait for, so it needs a way to know every signal
      bound for a process has reached it (§EI27.4).
- [x] **`accept/c-post` on `geng-c --optimize` failed once under load:
      "post_thread: no thread"**, `pthread_create` refusing, in 2026-10-24's
      fifteen gates beside each other (D900's run); five runs alone pass.
      The harness runs a native program under `ulimit -v 4000000`, and the
      case's address space peaks at 2.7–3.1 GB idle, with up to 102 of its
      threads alive at once: each has an 8 MB stack reserved, and glibc
      reserves 64 MB a malloc arena for threads that allocate, which the
      posts' messages do. On a loaded machine more of them overlap, and one
      more stack does not fit. Not confirmed by a run at the cap. Smaller
      stacks for `geng_thread_start`'s threads, or the case starting fewer
      at once, would leave it room (§VA6, D897).
      *Again 2026-10-25, on plain `geng-c`, in D931's fifteen gates beside
      each other (`m4-own.md` §OW13); three runs alone pass.*
      *Again 2026-10-27, on plain `geng-c`, in D984's sixteen gates beside
      each other (`m4-puritty.md` §VA17); three runs alone pass.*
      *Again 2026-10-27, on plain `geng-c`, in D996's sixteen gates beside
      each other with probe builds and callgrind runs alongside
      (`m4-puritty.md` §VA24); a run alone passes on `geng-c` and
      `geng-c-gc`.*
      *Fixed 2026-10-27 (`m4-puritty.md` §VA26): in D1000's gates it
      failed alone, five runs of five, and measured it fails under the cap
      about half the time with the runtime and compiler as committed too
      (16 of 30, UBSan as the harness builds it; 23 of 30 with D998–D1000,
      inside the noise of 30). It is glibc's malloc arenas: on this 32-core
      machine up to 256, each reserving 64 MB and more while it is made,
      for the helper's mallocs on 100 threads. With `MALLOC_ARENA_MAX=8`
      both pass 30 of 30, so the native targets' run command sets it
      beside the `ulimit` (`harness/run.py`). The stacks were not it.*

#### The native application: puritty (D797, D888–D910, `m4-puritty.md`)

**D888, 2026-10-23 (Gilbert): D797's difficult native application is
puritty,** a terminal emulator Gilbert will use every day, Linux first.
Its design and its plan live in its own repository, `~/prj/puritty`:
`docs/synthesis.md` (the language-neutral design) and `docs/geng-plan.md`
(the Linux product in Geng, its phases and probes). What it finds about
Geng, and the work it asks of Geng, is tracked here, each change a decision
of its own when it is answered. The plan's G numbers are its proposals.

**D889, 2026-10-23 (Gilbert): a native executable must run on RHEL8**,
while development stays on Mint with devbox. Measured the same day in an
AlmaLinux 8 container (`podman`, `almalinux:8`): glibc 2.28, and in its
repositories HarfBuzz 1.7.5, FreeType 2.9.1, fontconfig 2.13.1, libxcb
1.13.1, libxkbcommon 0.9.1 and tmux 2.7. RHEL8's kernel is 4.18; a
container cannot show what that kernel has, and Gilbert has a RHEL8 host
to look at. There puritty runs in an ETX remote X11 desktop on a VM with
no GPU (Gilbert, 2026-10-23), so its server-side X11 renderer is the main
path. **RHEL8 is platform 2**: Gilbert uses puritty on his Mint machine
first, so the items below that are RHEL8's alone (`os`'s pidfds on 4.18, the
release toolchain) wait for puritty's platform-2 phase.

What the plan measured, 2026-10-23 (`geng-plan.md` §1, probes in puritty
`probes/geng/`): a pure `c` row costs about 1 ns a call and a `Task` row
that answers at once about 33 ns; a package's C reached the X server
through libxcb; a grid of immutable rows takes `ls`-like output at about
160 MB/s and a cursor-addressed cell at about 118 ns.

- [x] **A package cannot declare the C libraries it links** (G1).
      *Built 2026-10-23 (`m4-puritty.md` §VA2, D890–D892): a `[native]`
      table's `pkg-config` list in a package's or a native application's
      `geng.toml`; that package's C compiled apart with the `--cflags`, the
      `--libs` after every object; devbox gains `pkg-config` and `zlib.dev`
      for `accept/native-pkg-config`. The release container is not built.* A
      package's `src/Ext/*.c` is compiled with no include path or library of
      its own; `GENG_CFLAGS` is the only lever, the application's, and
      `Terminal.Native` puts it before the objects, so `-lxcb` there was
      dropped as unneeded and every symbol undefined until
      `-Wl,--no-as-needed` came first. devbox's clang does not search
      `/usr/include`, so a system header is not found either; the probe was
      built with `/usr/bin/gcc`. Proposed: a `[native]` table in a package's
      `geng.toml` naming `pkg-config` modules, their `--cflags` on that
      package's compile and `--libs` after every object, a missing module an
      error naming both; libraries from Nix for development and gates, a
      system toolchain for releases (D889).
      **D890, 2026-10-23 (Gilbert): as proposed.** A package's `geng.toml`
      has a `[native]` table whose `pkg-config` list names the modules its C
      needs; their `--cflags` go on that package's C and their `--libs`
      after every object; a module `pkg-config` does not know is an error
      naming the package and the module. Development and the gates take the
      libraries from Nix through devbox; a release is built in an AlmaLinux
      8 container, its C compiler reached through `GENG_CC`. Built
      2026-11-13 for puritty's RHEL8 preview (puritty `app/distro/build.sh`,
      `docs/rhel8-etx.md` RE4).
- [x] **`os` starts children with pidfds, and RHEL8's kernel is 4.18**
      (D889, G10). `pidfd_open` came in Linux 5.3 and `waitid(P_PIDFD)` in
      5.4; whether RHEL8 backports either is not checked. If not, `os`
      needs a start and a wait that are still safe against pid reuse there.
      A release build also needs a toolchain whose glibc is 2.28, which
      devbox's (2.42) is not.
      **Done 2026-11-13 (Dnene53, `m3-os.md` §OS36):** RHEL 8.10 answers
      `ENOSYS`; `os` names children by pid there, woken by `SIGCHLD`. The
      glibc 2.28 toolchain is puritty's AlmaLinux 8 container
      (puritty `docs/rhel8-etx.md`).
- [x] **A `c` row is not checked against its declaration** (G8). `ffi.md`
      F1's prototype header is not built (`m3-native.md` §NA31); a wrong
      type in a row corrupts memory. puritty will have hundreds of rows, so
      it asks for this before its X11 phase: a header per package with each
      row's prototype, the package's C compiled against it.
      *Built 2026-10-23 (`m4-puritty.md` §VA3, D893): `geng_rows.h`, the
      program's row prototypes, included after each `src/Ext/*.c`. Arity,
      scalar types and a row's shape are checked; which pointer is not (the
      next item).*
- [ ] **Which pointer a `c` row takes is not checked** (`m4-puritty.md`
      §VA3.4): every Geng value a pointer holds is `void *` in a row's
      prototype, so a `String` where an `Array` is declared compiles. Typed
      prototypes (`geng_bytes *`, `geng_array *`) would catch it, at the cost
      of every row's signature: 72 of the tree's pointer parameters are
      written `void *`. Not surveyed further.
- [x] **Signals end a native program with no release handler run** (G2,
      `user/native.md`). A terminal must close its shells in order on
      `SIGTERM` and `SIGHUP`. Proposed: rows that block a signal, read it
      from a `signalfd` in the scheduler's `poll` and emit it into a
      `Source`.
      *Built 2026-10-23, D895 and D896 (`m4-puritty.md` §VA5): the rows
      alone could not work, since `geng_main`'s thread took the signal the
      program's thread blocked (20 runs of 20 killed); `geng_main`'s thread
      now blocks every signal, and `Os.Signal.listen` delivers into a
      `Source`.*
- [ ] **`node` and `beam` have no `Os.Signal`** (`m4-puritty.md` §VA5):
      node has `process.on('SIGTERM')` and OTP has `os:set_signal/2` for a
      few signals, so the same module could be written for both. Not wanted
      by anything yet.
- [x] **A C thread cannot complete a `Task`** (G5). It can wake the loop
      only through an fd the loop polls, so each package would write its
      own eventfd and queue. Proposed: one runtime call, backed by one
      eventfd and a locked queue, that answers a row's wait from any thread.
      *Built 2026-10-23, D897 (`m4-puritty.md` §VA6): the pattern by hand
      crashed 5 runs of 5, the wait kept in `malloc`'d memory moved by the
      nursery. A post, opened on the program's thread and sent to from any,
      delivers each message to its `ready` there, about 170 ns a message;
      `geng_thread_start` makes a row's thread with every signal blocked
      (§VA5.4's item).*
      Gilbert is open to exploring real threads (2026-10-23) if puritty
      needs them; the plan's view is that it is too early, and the
      measurement that would say otherwise is the next item and puritty's
      frame cost.
- [x] **GC pauses on puritty's heap are over the budget** (G7). The bar is
      no pause over one frame (16 ms), 4 ms the goal.
      *Measured 2026-10-24 (`m4-puritty.md` §VA7, D899's `GENG_GC_PAUSES`):
      minor collections 0.3 ms at worst; Boehm's full collections about
      7.5 ms each 100,000 rows of scrollback, 16 ms at one pane, 31–38 at
      four, 57–62 at eight. Cold pages joined into one `Bytes` each: 4.5 ms
      at four panes, 4.1 at eight. §VA7.6's options (A–M) await Gilbert;
      recommended A in puritty and atomic self-contained strings and bytes
      (D) in the runtime.*
      *Answered 2026-10-24 (§VA7.7): Gilbert chose A and D. D900 makes a
      self-contained string or bytes atomic at every size, D901 is
      puritty's joined pages; with both the longest pause is 3.0–3.7 ms at
      four panes and 3.0 at eight. Parallel marking (E) and collecting when
      idle (F) stay for when the real loop is built and measured.*
- [x] **A promotion carried the nursery's leftover words into Boehm**,
      which read them as pointers: a 200 MB `cat` into 100,000 lines of
      scrollback kept nearly every row it scrolled away, the heap 908 MB.
      *Fixed 2026-10-24, D898 (`m4-puritty.md` §VA7.2): a string's end, an
      append buffer's room and a granule's last word are zeroed;
      `accept/gc-leftover-words` holds it.*
- [ ] **A `geng_slot`'s padding can carry a stale half-word to Boehm**
      (§VA7.2, not fixed): `shape` is 4 bytes of an 8-byte word, and a slot
      written as a compound literal may leave the other 4 as the stack had
      them; a promoted slot array or an `ANY` object takes them to Boehm.
      The same class as D898, rarer. Zeroing the word where a slot is made,
      or §VA7.6's H (typed allocation), would close it.
- [ ] **`accept/gc-leftover-words` on node without the passes keeps
      something that grows with the rows**: `geng-hs-nopasses` and
      `geng-hs-spec` peak at 341 MB with 2,000,000 rows and 590 with
      4,000,000, and run out in a 300 MB old space, where `geng-hs` peaks at
      181 MB. Recorded with a bound of its own (`divergence.txt`); what they
      keep was not looked into.
- [x] **`Time.monotonic`** is wanted now (G6): frame pacing, the paint
      cooldown and the synchronized-output timeout need it. D339's
      `Time.monotonic` item says it is built when a program needs one;
      this is that program.
      *Built 2026-10-23, D894 (`m4-puritty.md` §VA4): a `Duration` of whole
      milliseconds, as P1's table has it, over `performance.now()`,
      `erlang:monotonic_time` and `CLOCK_MONOTONIC`.*
- [ ] **Fuzzing Geng code** (G9): the plan builds puritty's core as a
      `runtime = "host"` library and drives it from libFuzzer in C, beside
      libghostty-vt for a differential gate. To be checked: that an export
      takes and answers `Bytes` without a copy it need not make.
      *2026-10-24 (§VA9.1): layer 0 has `bytes_from`, and devbox's clang
      links `-fsanitize=fuzzer`; the copy is still to be measured.*
      *2026-10-29 (§VA51): it had not; the name was reserved and never
      built. D1020 builds it (`m3-embed.md` §EM22), a copy, which is the
      one F5 meant. puritty's fuzzer is built on it; the copy's share of
      an input's time is not measured.*
      *2026-10-29 (§VA52): its first two-hour run found two defects of the
      core's and, through the fix of one, a miscompile in `FloatIn` (next
      item).*
- [x] **`FloatIn` moved a read of a builder past a write through a local
      that aliased it** (`m4-puritty.md` §VA52): the inliner binds every
      argument that is not atomic to a local, `$n0 = s.cells`, and
      D976's rule compared names, so a read through `$n0` crossed a write
      of `s.cells` and saw it in place (`99` for `2` natively).
      *Fixed 2026-10-29, D1021: the rule compares what names alias, a local
      bound to one or to a call on one, and a pattern's binder to its
      scrutinee (`accept/float-in-field`). No pinned Core moved.*
- [x] **`own.py`'s oracle refuses the inliner's local of a field**
      (`m4-puritty.md` §VA52): after `inline` alone, `Builder.get x
      s.cells` followed by `Builder.set x 99 s.cells` is `$n0 = s.cells`,
      two reads of `$n0`, then the write, and the checker counts the
      binding as taking `s.cells`, as it does in source, and so the write
      as a second take. The order is right; the report is about the shape.
      So the ownership corpus cannot hold D1021's case, which
      `accept/float-in-field` holds instead. To decide: the inliner
      substitutes a field of a local as it does a local, or the checker
      takes a binding of a field read only by reads as a borrow, as it
      does a local's. The first would also leave `FloatIn` no such alias
      to see, and moves pinned Core across the corpus, so it is measured
      before it is chosen.
      *Done 2026-10-30, D1022 (`m4-puritty.md` §VA53): the inliner
      substitutes a field of a local as it does the local. Natively within
      noise, binaries a little smaller; 172 pinned items re-pinned; the
      corpus holds the case as `own/passes-field`.*
- [ ] **A mutable byte buffer for programs** (G4): only if puritty's real
      core, measured, is too slow on immutable rows. Not before.
      *Measured 2026-10-24 (`m4-puritty.md` §VA9; puritty
      `phase1-core.md`): it is. A probe core on immutable rows is 1.2–15×
      over D902 on twelve inputs; the same core on a screen of
      `Array.Builder`s halves most of them. The survey proposes that G4 is
      the builder, made sound (the next item) and given a write of a run, a
      fill and a block move. Awaits Gilbert.*
      **D904, 2026-10-24 (§VA9.4): G4 is `Array.Builder`**, given a write of
      a run, a fill and a block move, each one call and one handle.
      *Built 2026-10-24 (§VA11, D908): `setMany`, `fill` and `copyWithin`,
      over four primitives appended as codes 191–194; a run written in place
      records the run it replaced. Natively an erase is 2.0 → 0.18 ns a cell
      and a 25-row scroll 3.2 → 0.5 ns a row. A printable run made with
      `initialize` and written with `setMany` is no faster than a `set` a
      cell (next item but one).*
- [x] **A builder read after another was made from it sees the newer
      write** (`m4-puritty.md` §VA9.2). Natively and on node, `tr_set`
      writes in place and answers a new handle over the same buffer; the old
      handle is marked so that a later write copies, but a read through it,
      or an `Array` `toArray` hands out from it, sees the newer value, and a
      top-level builder set once is changed for every reader. 11 of 12
      targets fail puritty's `probes/geng/builder-stale/case/`; the BEAM
      passes. D753's, not stock's: stock's builder only pushes, past every
      old handle's view. `Array.Builder`'s documentation says a non-linear
      use stays correct; for a read it does not. Options A–D in §VA9.2,
      leaning A (the old handle becomes the write's undo record). Awaits
      Gilbert.
      *Built 2026-10-24, D903 (§VA10): a transient is a persistent array,
      natively and on node; an older handle holds the record of what the
      write through it replaced, a buffer is passed on at most as many
      times as it has room for items, and natively an owner a minor
      collection has seen copies. `accept/builder-stale` passes on the 11
      fork targets. It costs: natively 3.8 → 5.0 ns a `Builder.set` into a
      row, the builder probe 15–25% slower (`ls` 264 → 330 ms), on node
      3.2 → 5.4 ns a row `set`.*
- [x] **A builder's write allocates a handle, and D903 a larger one**
      (§VA10): 48 bytes natively, 32 before; half of the builder probe's
      `ls` is the handles. D904's run, fill and block move make a run one
      handle. What would make a write cost a store is §VA9.2's C, the
      compiler proving the older handle dead and writing with no record;
      D903 is what makes that safe to attempt. After D904 and D907's
      measurement.
      *Measured 2026-10-25, D907 (§VA14): with D904's writes in the builder
      probe, `Builder.set` a cell is 39% of `ls`, the largest single cost on
      the inputs over D902, and the handle is what `keepIf` and `map` pay an
      element. §VA14.1 asks Gilbert whether C is surveyed next.*
      *Surveyed 2026-10-25 (`m4-unique.md`): with no handle and no record
      (an unsound mode, `bench/unique/`) the builder probe is 1.1–2.1×
      faster and meets D902 on 4 inputs of 13; `bench/memory`'s ten
      programs do not move. A proof would fire on most of `core` given
      borrowing reads and the fold and one-shot facts (§UQ6); puritty's
      rows need an exchange first (§UQ7). §UQ11 asks Gilbert.*
      *Answered 2026-10-25, D913 (§UQ12): the analysis is built, the
      exchange first; the plan is `m4-unique-questions.md` Q1.*
      *Done 2026-10-26 another way, D976 (`m4-own.md` §OW35): the ownership
      checker refuses every program that could see an older handle, so a
      write is a store into the buffer and answers the same 24-byte handle;
      `ls` 154–159 → 80–85 ms.*
- [x] **A builder inside a builder has two owners while an element is out**
      (`m4-unique.md` §UQ7): puritty takes a row out with `get`, writes it
      and puts it back with `set`, so no uniqueness rule proves the row's
      writes, and under D903 each is a record. `Builder.swap` or
      `Builder.update i f` (Lean's `Array.modify`, Swift's `_modify`) would
      make them linear. §UQ11 question 1.
      *D913, 2026-10-25: `update`, `swap` and `moveWithin` are its first
      step.*
      *Built 2026-10-25 (`m4-unique.md` §UQ14), core's suite 961, puritty's
      probe on them with every screen as it was: level on text, 7–16% slower
      on region scrolls, two D903 writes where there was one. They pay with
      the proof.*
      *Paid 2026-10-26 (`m4-own.md` §OW35): with writes in place both are
      stores, and the region scrolls are 1.3–1.6× faster than D903.*
- [ ] **The barrier does not merge remembered slots** (`m4-unique.md`
      §UQ5): writing pointers in place into an old buffer with no copy rule
      took `bottom_small_region` 247 ms → 7.4 s, 95% in the nursery's
      `forward` and `minor_scan`. D903's copy once a collection is what keeps
      it away today; anything that writes old objects in place more than
      D903 does needs a card table or a deduplicating remembered set first.
      *D916, 2026-10-25 (§UQ12): it merges before anything writes old
      buffers in place past D903's copy; first, measure a pointer buffer
      over 1 MiB, which D903 already writes with an entry a write.*
      *Measured 2026-10-26 (`m4-own.md` §OW34.3): in place, the copy once a
      collection is the cheapest merge (`bottom_small_region` 182 ms; a hash
      set at the barrier 360, a sort at each collection 2,900, nothing
      10,000), and a hash set costs 15–45% where nothing repeats. A pointer
      buffer over 1 MiB, written scattered or over a window of 64 slots, is
      not pathological with an entry a write. §OW34.6 asks Gilbert to keep
      the copy for piece 7 and leave D916 unbuilt.*
      *D975, 2026-10-26 (§OW35): the copy stays; D916 waits for a program
      it costs.*
- [x] **Two passes after the ownership checker change what it checked**
      (`m4-own.md` §OW34.4): `Core.Pass.FloatIn` moves a read of a builder
      past a write of it (`core`'s "an array toArray handed out of a copy
      does not change" reads the write in place), and
      `Core.Pass.ArrayTransient` (`arraypop`, `arraytr`) makes a transient
      of an `Array` used twice, or its length read after it grew
      (`accept/array-transient`'s "pop what a push made"). Correct under
      D903, which copies; wrong once a write is a store. Piece 7 waits on
      them (§OW34.6 question 2).
      *Fixed 2026-10-26, D976 (§OW35): `FloatIn` moves no binding past
      another use of an affine local it names, `ArrayTransient` holds the
      copy it makes to `linear`, and `harness/own.py` checks the passes'
      Core with the checker (`passes-order`, `passes-array`).*
- [x] **An unchecked build makes a program** (`m4-own.md` §OW34.4):
      `GENG_UNCHECKED_OWNERSHIP` and the binary run without the CLI. Right
      under D903; once a builder is written in place, a refused program may
      answer wrong (`fmt-wide`'s parser, §UQ5). §OW34.6 question 3.
      *Fixed 2026-10-26, D977 (§OW35): the binary run without the CLI
      refuses to generate a program (`OWNERSHIP NOT CHECKED`), the switch is
      gone, and `fmt-wide` is pinned after D923.*
- [ ] **Geng's types do not say who owns a value** (`m4-unique-questions.md`
      Q2): uniqueness, once-ness and locality are at most inferred (D913),
      so a refactor can silently lose an in-place write. Gilbert is open to
      modes, multiplicities beside the refinements, or counting combined
      with them, for speed. Q2 leans to a design survey after D913's pass
      and census; asked again.
      *D918, 2026-10-25 (§UQ13): surveyed, after D913's steps 1–3 (D919);
      the aim is the guarantee, fragility made an error.*
      *Started 2026-10-25, `m4-own.md`; §OW4 measured an affine rule over the
      code there is: 149 of 188 builder writes proved with no annotation;
      under an affine builder, 208 errors in seven shapes, 163 of them the
      parser's (its payload's builder under backtracking, and two
      alternatives capturing one accumulator).*
      *§OW5–§OW7, the same day: the higher-order facts (`once` for
      `Task`'s callbacks, borrowing closures for folds that only read), the
      design (H: affine builders and transients, persistent types as they
      are, an ownership kind with inferred parameters), and five questions
      for Gilbert.*
      *§OW8, the same day: D920 (`taken` on a parameter of an affine type
      that the function takes, nothing for the default, nothing at call
      sites) and D921 (`@affine` on a type written in place and on a custom
      type holding one).*
      *Answered 2026-10-25 (§OW9): D922 H, D923 the parser first, D924 an
      ownership kind, D925 F5 surveyed next, D926 D913's rest held.*
      *D923 built the same day as D927 (§OW10): the parser's comments and
      loop accumulators are `Array`s again (D594 reversed, its premise spent
      by D703), not `many`, which drops an expected set from the errors;
      the census's 208 violations outside the tests are 44, and 146 of 157
      builder writes are proved. Next: D925's survey.*
      *D925 surveyed the same day (§OW11), and waits on Gilbert's five
      answers: second-class borrows, escape summaries and borrowed results,
      all inferred, measured with `census.py --borrow`, accept every F5 site
      once `core` has a copying read of a builder; 222 of 506 function
      parameters escape; `Array.mergeRuns` keeps an element twice, F2 seen
      from the borrow side. The user's guide is drafted ahead of the
      checker, `docs/user/affine.md`.*
      *Answered 2026-10-25 (§OW12): D928 the borrow rule, D929 escaping
      inferred and not written, D930 borrowed results the same, D931
      `Builder.slice` and `Builder.copy`, D932 `sortWith` refused at an
      affine element type. Next: D931 in `core`, then §OW8's open rules.*
      *D931 built the same day (§OW13): `Builder.slice` and `Builder.copy`
      in `core`, a loop over the transient's `get` and `push` whose
      indexes the refinement checker proves; core's suite is 971 on every
      target. Next: §OW8's open rules.*
      *§OW8's open rules measured the same day (§OW14), with
      `census.py --open`: two sites in all the code read a plain field
      after its record was moved, both puritty's; 269 of 952 polymorphic
      definitions keep a value of a type parameter twice as the census
      counts it, and none is instantiated at an affine type. A record's
      fields are evaluated by name, natively and on node. Five questions
      for Gilbert (§OW14.3): plain fields readable, fields evaluated as
      written, duplication inferred, a callback given a borrow, and
      container splitters refused at affine elements.*
      *Answered the same day (§OW15): D933 plain fields readable after a
      move, D934 fields evaluated as written, D935 duplication inferred and
      not written, D936 a callback given a borrow when the function keeps
      the value, D937 splitters refused at affine elements (Q5's B left for
      M7, below). §OW8's open rules are decided. Next: the checker's design,
      and D934's field order as its own compiler change.*
      *The checker's design the same day (§OW16): Geng over Core as
      lowered, a module at a time, each module's facts and verdict kept by
      its Core, its imports' facts and the checker's version (D860's (b),
      built here since every build needs it). Measured: the census, a
      whole-program pass, takes the CLI from 2.3 s to 18 s, 8 rounds of
      its fixed point; Core carries a type and a span on every expression
      and binder, and its record fields alphabetically. Seven pieces, D934
      first; three questions for Gilbert.*
      *Answered the same day (§OW17): D938 the checker as designed, D939
      `core`'s below-the-rule functions named in the checker, no attribute,
      D940 the pieces in order. Next: D934.*
      *Starting D934, its premise failed for a `let` (§OW18): C14 orders
      a `let` run's independent bindings by the least name, so a read and
      a push of one builder in two bindings are judged by what they are
      called. Answered the same day (§OW19): D941 a `let` run's ready
      bindings in written order; modules and the program keep the least
      name. Next: D934 and D941 together.*
      *Both built the same day (§OW20): a `let` run tie-broken by where a
      binding is written, and a record's computing fields bound in written
      order where they are out of name order; `FloatIn` takes a `let`
      chain as one run, which D934's shape made quadratic. The census
      accepts `m4-own-let-order.md`'s examples and refuses a push written
      before a read whatever the names. Next: the checker's marks.*
      *The marks built the same day (§OW21): `taken` and `@affine` in both
      parsers, Core (`Named.moved`, `DataDecl.affine`), the wire and
      docs.json, checked by nothing; D942–D946, `core`'s two transients
      `@affine`. Next: the checker as a report.*
      *The checker as a report the same day (§OW22, D948–D951):
      `packages/own`, the census in Geng a module at a time, writes the
      census's lines exactly over the same Core in all three rule sets, on
      `known/` and on all 39 programs `census.py` builds; a build asks for it
      with `GENG_OWN_REPORT`. Under the rules decided it finds 66 of `core`'s
      parameters taken and unmarked. Next: those marks, D936, the cache.*
      *Gilbert put F4's `once` with the refusal (§OW23, D952), and `core`'s
      66 taken parameters are `taken` (D953), every `core` `M` line agreeing.
      Next: D936 in the checker, then the cache.*
      *D936 built the same day (§OW24, D954, D955): a callback is lent what
      the function uses again on the same path, an `L` line, a lambda lent
      its argument checked to only look; 41 `G` lines lose every variable
      they kept, six gain one. Asked of Gilbert: `Array.map` over builders
      (§OW24.3). Next: the cache.*
      *The cache built the same day (§OW26, D957, D958): the binary keys
      each module's record and stages only what has none; the CLI's report
      goes from +4.75 s to +0.4 s warm. Next: the refusal.*
      *The refusal built the same day (§OW27, D959–D963): every build is
      checked on the backends' worker and refused with `OWNERSHIP` errors;
      the checker corrected where the survey found it wrong (a borrow kept
      at a type variable, `once` and what holds a closure, a local's facts);
      `core`, its tests, `gren-format-lib` and puritty rewritten, nothing
      the gates build refused; `harness/own.py` over `corpus/own/`, warm
      held to cold. +0.45 s on the CLI's warm build. Next: D920's marks
      held, then the census goes.*
      *The marks held (§OW28, D964, D965), a pattern's binders read as
      paths into what they matched (§OW29, §OW30, D966–D968), and the
      census gone, the same day (§OW31, D969): the checker has one set of
      rules, `GENG_OWN_RULES` and the census's three rule sets are out of
      it, the report is the same 102,061 lines over the 39 programs' Core;
      `known/` is `corpus/own/known`, and `bench/own/measure.py` measures
      a rule change over the 39 programs. Next: piece 6, the facts in
      `geng docs` and `geng package diff` (§OW16.6).*
      *Piece 6 surveyed the same day (§OW32): 452 of 2,031 exposed
      functions have a fact a caller can break on; the two facts piece 6
      did not name (a generic parameter taken, 295; a callback called more
      than once, 165) are the commonest, and one rule change moved 35
      functions' facts with no code changed. Five questions for Gilbert
      (§OW32.5).*
      *Piece 6 built the same day (§OW33, D970–D974): every exposed
      function's facts in `docs.json` and under its signature in words,
      compared by `diff`, `bump` and `validate` over both versions checked
      by the running checker; `corpus/own/semver/` holds a MAJOR, a MINOR
      and a PATCH. `geng docs` on `url` 0.24 s to 0.53 s warm. Next: piece
      7, the runtime (§OW16.6).*
      *Piece 7 surveyed 2026-10-26 (§OW34): in place, puritty's builder
      screen is 1.1–2.0× faster than D903 with every checksum the same;
      D903's copy once a collection is the cheapest barrier merge measured;
      with every builder written in place the corpus and suites break only
      where `FloatIn` and `ArrayTransient` change what the checker checked.
      Three questions (§OW34.6).*
      *Piece 7 built the same day (§OW35, D975–D977): a builder is one
      handle written in place with no record, natively and on node;
      puritty's builder screen 1.1–3.0× faster than D903; the passes held
      to the checker by `own.py`'s oracle; nothing builds a refused program.
      §OW16.6's seven pieces are built.*
- [x] **`scaling`'s BEAM instruction counts do not repeat on
      `array-builder-hint`'s `string` series** (`m4-own.md` §OW21): run
      alone, twice or three times over the same build, `ELEM=string`'s
      `exact` and `huge` series flag or not from run to run, with a first
      step of `inf` (no work above the baseline at the smallest size), and
      `core-loops`' `array-remove-front` and `inspect-nested` once each. The
      same with the change under test stashed. A count is meant to repeat
      (§SG3.1); find what in the BEAM count moves, or raise the probe's
      smallest size above its floor.
      *Done 2026-10-25 (`m3-scaling.md` §SG12, D947): idle schedulers'
      spinning was counted, 32 of them, and moved the empty program's count
      by 140M with the host's load, where the 4,000 point does 37M of work.
      Counted on one scheduler that does not spin, the empty program repeats
      to 0.5% under a full host and the gate passes in 516 s.*
- [ ] **`beam`'s "a source sent to a process on this node, which drops it,
      is freed" counts too soon under load** (`m4-own.md` §OW31): found
      2026-10-26 with all sixteen gates at once, `{2,0}` where `{1,0}` is
      wanted; `beam` alone passed straight after. `sources_left` waits a
      fixed 20 ms (`timer:sleep(20)`, `geng_rt_rules.erl`) before counting
      the source processes still alive, and 1,000 spawned receivers that
      drop a source each may not all have run by then on a loaded host. A
      wait until the count stops falling, with a deadline, would hold the
      same rule without the race.
- [ ] **`@affine` and `@derive` on one type** (`m4-own.md` §OW21, D944): a
      declaration takes one attribute, so an affine custom type derives
      nothing. Whether an affine type may derive `Eq` or `Inspect` at all
      (each looks at the value, so a borrow) is the checker's question;
      the syntax for two attributes is the parsers' and the formatter's,
      once a type wants both.
- [ ] **`Builder`'s length is not a measure a program may read**
      (`m4-own.md` §OW21, `m4-refine.md` §RF7.3): D920's own example,
      `setLine`, refines a moved builder by `Builder.length`, and only
      `core` may read `Array.Transient.length`. `accept/ownership-marks`
      writes `where True` in its place.
- [ ] **`Array.map` over builders is refused** (`m4-own.md` §OW24.3):
      `map`, `indexedMap` and `foldl` lend each element (D928, D954), so
      `Array.map Builder.toArray rows` is `callback-keeps` even when `rows`
      is dead after the call; `core`'s own Builder tests do it three times.
      Asked of Gilbert, leaning to leave it lent and weigh it with D937's
      splitters before the public release.
      *Answered 2026-10-26 (§OW25, D956): left lent for now; weigh it with
      D937's list before the public release (M7).*
- [x] **F4's `once`, when a program needs it** (`m4-own.md` §OW22.5):
      the report finds one call that `once` would accept, puritty's
      `Task.andThen` in `main`; the other five `closure-many` are
      `Array.foldl`. Designed, it is an inferred fact as D929's escapes are,
      the task primitives' callbacks declared. Asked of Gilbert whether to
      build it with the refusal.
      *Answered 2026-10-26 (§OW23, D952): with the refusal, piece 5.*
      *Done 2026-10-26 (§OW27, D960): the task primitives' callbacks run
      once, and a task or a record holding a closure that took a builder is
      tracked as the closure is, so running the task twice is refused.*
- [x] **The report runs only when asked** (`m4-own.md` D948): a build with
      `GENG_OWN_REPORT` stages and decodes every module; every build pays for
      it once piece 4's cache keeps each module's facts.
      *The cache built 2026-10-26 (§OW26, D957, D958): on the CLI the report
      costs +0.4 s warm, +1.1 s after an edit and +5.3 s once for a
      dependency set. Whether every build runs it is the refusal's.*
      *Done 2026-10-26 (§OW27, D963): every build runs the check, which is
      the refusal; +0.45 s on the CLI's warm build, +0.16 s on a small
      program's.*
- [ ] **The ownership records' key for project modules is coarse**
      (`m4-own.md` D958): an edit to one project module checks all of them
      again (+1.1 s on the CLI). The finer key needs the build's own imports
      in `Generate`, since `Details` holds the last build's.
      Gilbert (2026-10-26) wants it looked at in detail: what `Build` knows
      of this build's imports and fingerprints that `Generate` is not handed,
      and what a key of a module's Core and its imports' facts (D938's
      early cutoff) would save after an edit.
- [ ] **Ownership records are never removed** (`m4-own.md` §OW26.4), as
      the dependencies' artifacts are not.
- [x] **No gate holds the ownership records to a cold check**
      (`m4-own.md` §OW26.2): the equivalence was measured over the 39
      programs' dumps and the CLI's builds, not gated. The refusal's gate
      (piece 5, `corpus/own/`) builds each case cold and warm with a
      `GENG_HOME` of its own and demands the same report, as `cache.py` does
      for the artifacts.
      *Done 2026-10-26 (§OW27.6): `harness/own.py` builds each of
      `corpus/own/`'s cases twice with a fresh `GENG_HOME` and holds the warm
      report and errors to the cold ones byte for byte.*
- [x] **D920's marks are not held** (`m4-own.md` §OW27.7): a signature
      that takes an affine parameter it does not mark `taken` is refused by
      D920, and is not yet: 71 `M` lines outside `core` differ (puritty 34,
      `gren-format-lib` 32, `os` 3, `protobuf` 3, `core-wire` 1, `url` 1, a
      test 1). Holding them needs Core to say which definitions have a
      written signature; Core carries one only with a named argument, and an
      empty one would change what the refinement checker infers. Next.
      *Done 2026-10-26 (§OW28, D964, D965): `Module.typed`, wire field 19,
      lists every definition written with a signature, and the checker holds
      each to its marks at the definition (`not-taken`, `taken-looks`,
      `taken-plain`). 90 parameters were marked, every one an accumulator
      or state threaded through and answered; `corpus/own/marks` holds the
      kinds.*
- [x] **A pattern takes what it matches** (`m4-own.md` §OW28.3): a `when`
      that binds an affine value takes its scrutinee, and a constructor or
      record pattern in an argument takes the argument, so a function that
      reads an `@affine` type through its constructor must be marked
      `taken` (`accept/ownership-marks`' `render`), and its error shows the
      take at the function's name. Gilbert, 2026-10-26: not as borrows
      (D966), which would refuse a value rebuilt from its binder. **Next, a
      survey:** a binder as a path into what it matched, as a record's field
      is under D933; prototype it and count the `M`, `G` and `V` lines that
      move over the census's 39 programs before deciding.
      *Surveyed 2026-10-26 (§OW29): no `V` or `M` line moves over the 39
      programs or `corpus/own`; 12 `G` lines lose type variables kept twice
      and 132 parameter facts move, +6% on the report. Gilbert took both
      leanings (D967, D968); built 2026-10-26, §OW30.*
- [ ] **puritty's `core-ops` probe is refused** (`m4-own.md` §OW28.3): a
      borrow escapes `builderBoth` (since §OW27) and two parameters want
      `taken`. No gate builds it; rewrite it when it is next measured.
- [ ] **A local's generic field takes the record** (`m4-own.md` §OW27.7,
      D961): `\r -> r.count == 0` makes `count` a `number`, handed to `==`
      through an instance the checker cannot see, so the local takes `r`;
      `gren-format-lib`'s `rowIsEmpty` has a signature and its `step` counts
      rows first for it. A parameter's facts by field, the leaves of its
      type, would let a call take only `r.count`.
- [ ] **A generic value lent to a callback and handed on keeps it twice**
      (`m4-model-check.md` §MK10, 2026-12-04): `f copy node i acc =
      ... f copy node (i + 1) (Array.pushLast (copy node) acc)` reports
      `G n` (keeps-twice), as does `Array.map (\c -> step c (copy node))`;
      the same two calls without the recursion or the lambda do not. A
      function parameter is lent its argument (D954), but the self-call, or
      the lambda's capture, is taken to keep `node` beside the copy. The
      explorer's search is written around it: `split : n -> { kept, copy }`,
      each half handed on once, and a frontier of `Builder (Maybe entry)`
      taken out with `swap`. Probes a1 to a11 in the section.
- [x] **No `Inspect` for a builder or `Bytes.Owned`** (`m4-model-check.md`
      §MK17, 2026-12-04; **done** by Dnene91, §MK18: both instances, their
      forms in R5, the corpus case `inspect-builder`): `Array.Transient` and `Bytes.Owned` have no
      instance, so nothing holding a `Vt.Term` can be inspected, and a
      model checker cannot key on puritty's state. A probe added both (a
      builder as its elements through `Array.Builder.slice`; `Owned`
      through `toBytes`; `Inspect` cannot import `Bytes.Owned`, which
      imports `Bytes`, which imports `Inspect`, so that one lives in
      `Bytes.Owned`); with them every type of `TmuxMode.State` had one.
- [ ] **A class method takes its argument** (§MK17): `inspect x` on a
      record holding a builder is refused where `x` is only looked at, as
      the method's parameter is not lent. A copy works around it; a method
      whose parameter is only looked at would not need one.
- [ ] **A fifth use of a value on one path keeps it twice**
      (`m4-model-check.md` §MK16, 2026-12-04): `Geng.Explore`'s step read
      a new node with `key`, `ended`, `steps`, `owed` and `open` before
      keeping it, and the package was refused for a node of builders
      (`G node`, keeps-twice); any four of the five pass, and so does
      `ended` called twice beside three others. A parameter's use list
      keeps four spans (`Check/Module.geng` `handOf`, `seqU`), and a full
      one gives no hand. The search reads a node once through a top-level
      function (`looker`) that answers all four, so a node is used three
      times on its way. Calling the same through a partial application
      (`look = looker key ended steps owed keep`) was refused too.
- [ ] **A local closure takes its captures where it is made**
      (`m4-own.md` §OW27.7): one only called, never stored or handed on,
      could take them at each call; `gren-format-lib`'s `ownLine` is handed
      its fields instead.
- [ ] **A value that hands a function to something that calls it at once
      is not followed for a cycle** (`core.md` §C14, review-2026-11-21 P3):
      `xs = Array.map f [ 1 ]` with `f` reading `xs` reads `xs` before it
      is made, and is accepted, since the check follows only the functions
      a definition calls itself; following every function it names refused
      `gren-toml`'s parser, which hands `arrayStep` to `P.loop`. Knowing
      which parameters a callee calls before it returns (a fact like the
      ownership checker's escape summaries) would close it.
- [x] **A top-level `Task` or record whose closures capture a builder is
      shared** (`m4-own.md` §OW41.3, review-2026-11-21 O5): a top-level
      function is walked as used many times, but a value that only holds
      closures is not, since walking all of it so refused `main`'s own
      builders, which it uses once when it is made. A top-level task run
      twice runs its closures twice; holding only the closures to `Many`,
      and not the value's own work, is the fix. *Done 2026-11-26*
      (`m4-own.md` §OW44): `madeOnce`, with a lambda applied where it is
      written and a local function only called exempt;
      `corpus/own/closures-in-top-level-values`.
- [x] **A function composed with `<<` or `>>` escapes where a lambda would
      not** (`m4-own.md` §OW32.3): `Array.all` is `findFirst (not << fn)`,
      and the closure `<<` makes holds `fn`, so `all`'s callback escapes
      where `any`'s stays, and a lambda that reads a builder is refused by
      `all` and accepted by `any`. The closure goes straight to a parameter
      that does not escape; the checker follows a lambda there (D928) and
      not a closure a call made. Once the facts are published (§OW32),
      rewriting such a function is a MINOR change.
      *Done 2026-11-26* (`m4-own.md` §OW45): a complete `g << f` is read
      as its lambda; `corpus/own/composed-callback`.
- [x] **The Haskell build writes and reads Core more than it needs to**
      (review-2026-11-21 B9, found by reading the code, not measured): a
      module is encoded up to three times per build, `readDepArtifacts`
      decodes every module of every dependency on every build, and each
      `.greni` carries the transitive instance closure (37 KB for a
      20-line module). Not acted on: it is compile time in the Haskell
      compiler, which the Geng compiler is to replace, and runtime comes
      first. Measure it before any change.
      *Closed 2026-12-29 (`m4-self-host.md` §SH94): that build is gone.*
- [x] **`geng package validate` is not checked for ownership**
      (`m4-own.md` §OW27.7): it runs the binary through D855's comparison,
      which had no ownership stage; `geng make` in the package is checked.
      Since §OW33 both versions are checked for their facts (D972), and the
      new version's violations are found and not turned into a refusal.
      *Fixed 2026-10-26 (§OW36): `validate` refuses a version the checker
      refuses, with a build's errors; `corpus/own/semver/refused`.*
- [x] **The binary alone is not checked** (`m4-own.md` §OW27.7): a run of
      `geng` without the CLI holding it builds unchecked, as before. Decide
      with the runtime change (piece 7), when an unchecked build is no longer
      correct whatever it does.
      *Fixed 2026-10-26, D977 (§OW35): a program build no CLI holds is
      refused, `OWNERSHIP NOT CHECKED`.*
- [x] **puritty's region scrolls pay a write more until the runtime
      changes** (`m4-own.md` §OW27.3): +4% on `vte-scrolling`, +5–8% on the
      top-region scrolls, the `swap` that takes the leaving row out before
      its slot is written, which D903 records. Measure again with piece 7.
      *Measured 2026-10-26 (§OW35.2): with writes in place the region
      scrolls are 1.3–1.6× faster than under D903 and `vte-scrolling` 1.2×.*
- [ ] **`taken` on an `@extern`'s argument** (`m4-own.md` §OW21, D943): an
      extern's annotation takes no names, so a pure extern over a buffer
      written in place (§OW6.6's Q7) has no way to say it takes one. Decide
      with that buffer.
- [ ] **`FloatIn` is still above linear on a wide record update**
      (`m4-own.md` §OW20, `m3-floatin.md` §FI13): `source/records`'
      `update` probe's passes grow 5.3 and 7.6 for each fourfold step, where
      linear is 4, natively 5.0 and 7.2; the gate's bound is 6 on both steps.
      What is left is `sink` asking each of the record's N operands whether
      it reads a binding, for each of N bindings. A record of 250 fields is
      the probe's smallest size; look again if a program's record shows it.
- [ ] **A `tr_slice` primitive, if a program copies builders in a loop**
      (`m4-own.md` §OW13): `Builder.slice` and `copy` are a loop of `get`
      and `push`, 2.3 ns an element natively and 4.1–5.5 on node, where a
      primitive copy (`Array.flatten`) is 0.29 and 2.2. puritty copies a
      row a scrolled line, so it is not built.
- [ ] **Other values written in place, for a user, later** (`m4-own.md`
      §OW6.6): today `Array.Builder` is the only one a program outside `core`
      can name (`Array.Transient` is its alias, `Bytes.Transient` is
      `core`'s own, and `Dict`'s owned nodes are the compiler's). Likely
      candidates, each affine under §OW6's H: a bytes builder over
      `Bytes.Transient`, a `Dict` builder, and Q7's mutable buffer in C
      behind a pure extern (`m4-unique-questions.md`). Look at them once
      §OW7 is answered.
      *The bytes builder is not needed for writing bytes a piece at a
      time: `Array.Builder UInt8` and D1018's `Bytes.fromUInt8s` do it
      (`m4-puritty.md` §VA47, §VA48).*
- [ ] **How many allocations never leave their function is not measured**
      (`m4-own.md` §OW5): stack allocation, OxCaml's locality, can win only
      inside Q0's column (`m4-unique-questions.md`), within 0.1 s of an
      arena that never frees on six programs of eight. Measure if that
      column grows.
- [ ] **Eight steep steps in the compiler's own front end and passes**
      (`m4-self-host.md` §SH76, Dnene231, 2026-12-26). `scaling` holds each as
      expected: a call of thousands of arguments (front and passes), a type,
      lambdas, parentheses or records nested hundreds deep, and an update of
      thousands of fields. None is a shape people write at those sizes. Reopen
      one when a real program meets it.
- [ ] **`scaling`'s `library/dict-ops` is unstable on the BEAM**
      (`m4-unique.md` §UQ14, 2026-10-25): on most runs one operation or
      another (`any`, `findFirst`, `build`, `update`) is flagged with a first
      step of "inf", its count at 1,000 at or below the empty program's, with
      `core` at HEAD as with D913's first step. Not looked into; the "inf"
      says only that the first size's count is not above the baseline.
- [ ] **Boehm is conservative** (`m4-unique.md` §UQ9 D): a precise collector
      of Geng's own would remove pinning, false retention and the
      conservative scan's defects (D565, D898), and give the old generation a
      card table. *D915, 2026-10-25: registered, not now; UQ4 leaves it
      little time to win and none of its defects is open.*
- [ ] **`undo`'s shape is the generational collector's worst case**
      (`m4-unique.md` §UQ4): a history where every version is kept spends
      0.52 s of 0.77 copying out of the nursery and marking, against an arena
      that never frees; on six other programs the collector is within 0.1 s
      of it. §MM6 had reference counting best there. Revisit if a real
      program keeps a long history.
      *D914, 2026-10-25 (§UQ12): counting does not replace the collector;
      this shape stays the reason to look again.*
- [x] **`Array.repeat`, `initialize` and `flatten` push an element at a
      time** (§VA9.1): 3–6 ns an element natively through `tr_push`, where
      `prepend` is one `memcpy`. A fill and a block copy would do.
      *D905, 2026-10-24 (§VA9.4): to be built with D904.*
      *Built 2026-10-24 (§VA11): natively `repeat` 3.3 → 0.11 ns an
      element, `initialize` 3.3 → 1.6, `flatten` 2.25 → 0.13; on node
      3.7 → 0.9, 3.7 → 1.1 and 6.6 → 1.7.*
- [x] **No encoder from code points to UTF-8 `Bytes` in one call**
      (§VA9.1): puritty's joined pages (D901) cost 2.5 µs a line through
      `String.fromArray` and 5 through `Bytes.Encode`, where a page of raw
      cells costs 0.7.
      *D905, 2026-10-24 (§VA9.4): `core` gains one, with D904.*
      *Built 2026-10-24, D909 (§VA11): `Bytes.fromCodePoints`, which
      answers the index of the first value that is not a scalar value; a
      160-cell line costs 138 ns natively where `String` took 1,670, and
      0.8–1.0 µs on node where it took 3.1.*
- [x] **Two source cases are over their memory bound on the BEAM** on the
      second machine (`m4-puritty.md` §VA11): `accept/source-parallel-
      children-freed` peaks at 166–177 MB and `source-bracketed-readers-
      freed` at 151–157 against 150, alone, with or without D904 and D905;
      `run` and `optimize` fail on them. §VA8 had them as node's, under
      load. Not looked into: whether the bound or the BEAM's memory moved.
      *Answered 2026-10-24, D910 (§VA12): neither; the BEAM's peak follows
      its scheduler count, a scheduler a hardware thread, 32 here and 16
      before. At 16 the first case is 120 MB, D569's own figure, and with
      the per-scheduler allocator instances off it is 97 at 32: freed
      carriers each instance keeps, not a leak. `run.py` runs a
      memory-bounded case on `geng-beam` with `ERL_FLAGS=+S 16`; all six
      pass, with and without `--optimize`.*
- [ ] **A printable run costs a call an element however it is written**
      (§VA11): made with `initialize` and written with one `setMany`, a run
      of 40 cells costs 2.3 ns a cell natively against 2.1 for a `set` a
      cell, and a run of 8 is slower; `initialize`'s call through the
      adapter is 1.6 ns of it. A builder write from a function, or a
      cheaper call from a primitive, would be what takes it out. After
      D907 says whether the builder probe's text is still where its time
      goes.
      *2026-10-25 (§VA14): it is: `ls` spends 39% in `Builder.set` a cell.*
- [x] **`Array.map`, `keepIf` and `mapAndFlatten` write their result an
      element at a time** (§VA14): a 48-byte handle an element natively, and
      the hot loop of puritty's joined pages, which cost 270 ms of `ls`'s
      425 (`attrRuns`' `Bytes.Encode` sequence is 16% more). A
      `mapAndKeepJust` a cell is worse, 484: a one-element array a cell
      makes minor collections frequent, and after each a builder under
      1 MiB is copied (D903). Written as runs, where the length is known or
      bounded, or answered by §VA9.2's C.
      *Answered 2026-10-26 by D976 (§VA15.2): each element is a store; with
      joined pages `ls` is 252–262 ms where D903 took 424–427, and
      `Array.mapHelp` is 0.16% of it.*
- [x] **puritty's core is 1.3–5.3× over D902 on eight inputs of thirteen**
      (§VA15): the scrolls most (`vte-scrolling` 220 ms against 42), where a
      line is 2,085 instructions; every cost is a layer of 30–140
      instructions, and a scroll copies its line into the scrollback. P1
      (parameters in a builder) and P3 (a width table) are measured fixes;
      the scroll's design is the open question. §VA15.9 asks Gilbert five.
      *2026-10-26 (§VA16, D978–D983): the screen's ring holds recent
      scrollback and pages are joined from it 256 rows at a time; with P1,
      P3, `tr_new` told its element and the print's closure gone, six
      inputs meet the budget, `vte-scrolling` is 143–145 (3.4×) and
      `bottom_region` 160–163 (4.4×). §VA16.6 asks Gilbert two.*
      *Re-measured 2026-11-02 on puritty b912f76 (the core, not the
      probe, `harness/perf.py`): all thirteen meet D902 on the least of
      five. `vte-scrolling` is the one with no room: 40–42 ms against 42,
      and over 40 runs 40 least, 42 median, 45 most. It is 1,439.5 M
      instructions, 540 a line against the probe's 499 (§VA48, 39–41 ms),
      and 0.78% above §VC34's first record (1,428.4 M); the time has been
      40–43 since the core was written (`vt-core.md` §VC34). The next
      nearest is `vte-cursor_motion`, 24 against 28.*
      *Surveyed 2026-11-02 (puritty `vt-core.md` §VC43): the probe built
      today is 481 a line, and the core's 58 more are all in printing an
      ASCII character, where its rules for wide characters, REP, row flags
      and any size cost what they do to clang's code for `ground`'s loop.
      One edit keeps every rule and saves 2 a line; a copy of the print
      without the wide-head test costs 5 more. Three questions wait on
      Gilbert.*
      *Answered 2026-11-02: all three leanings. The 2-a-line edit, built,
      cost `vte-light_cells` 2.4%, `vte-unicode` 2.6% and the 10,000-row
      resize 5.4% (`perf.py`), and is not kept (§VC43). The margin is
      left to `perf.py`; the page's 137 instructions a line is registered
      there as a survey of its own.*
- [x] **`tr_new` does not know its element's size** (§VA15.7): it
      allocates an empty buffer the first write replaces, two allocations
      and the copy routine for every new builder, most of the 176
      instructions a cursor move's parameter builder costs.
      *D981, 2026-10-26 (§VA16.3): the C backend names it by its element,
      and a cursor move is 701 → 576 instructions.*
- [x] **An affine record is copied on every update** (§VA15.7): the checker
      proves `Term` used once, and writing its updates in place is worth
      10–25% on puritty's scrolls, but D933 lets a plain field be read
      after the move, and a build that writes in place answers wrong on
      three inputs. Sound, the compiler must know each old record is dead.
      *Surveyed 2026-10-26 (§VA16.4, D980): one update of 55 in the probe
      has its old record read after it, `feed`'s `csi` call; with the other
      54 in place every input answers right, 10–24% faster. The checker
      marking each update whose base nothing reads after it is the design;
      §VA16.6 asks Gilbert whether to build it.*
      *Built 2026-10-27 (§VA17, D984–D987), as a pass rather than in the
      checker: `Core.Pass.InPlace`, last, over the whole program, since a
      caller's read after a call is the same hazard and only the program
      shows it. 80 of the probe's 84 updates of `Term` and `Screen` are
      written in place, every checksum the same.*
- [x] **D14's trampoline costs a print 64 instructions** (§VA16.3), and a
      plain call costs the CSI parser more, since its functions take eight
      arguments and clang cannot make those calls jumps (`cup` 77 → 132
      ms). A trampoline that bounces only where a jump cannot be made, or
      `musttail` where both C compilers have it. After §VA16.6's first.
      *Gilbert 2026-10-27 (§VA17): after the in-place updates, which are
      built. Next.*
      *Built 2026-10-27 (`m4-puritty.md` §VA18, D989): a group's members
      take one signature of typed slots, and a sibling tail call is a
      `musttail` call under clang and the trampoline elsewhere, from one
      text. A print is 83 instructions cheaper, `cup` 60 → 45 ms, and ten
      of the probe's thirteen inputs meet the budget.*
- [x] **The three scrolls are still over the budget** (`m4-puritty.md`
      §VA19; since §VA42 only `vte-scrolling` is): `scrolling` 2.1×, `bottom_region` 2.6×, `top_small_region`
      1.4× with the probe changes F1 and F2. A scroll's own work is small;
      what costs is each `Builder` call's checks around it, paid per row
      moved, and the placeholders (`holeRow {}`, two allocations) and
      blank rows the moves need. §VA19.3 asks Gilbert three things: take
      F1 and F2 into the probe, a rotation in core's `Builder` for region
      scrolls, and the print run's closure next for `scrolling`.
      *Gilbert 2026-10-27: all three leanings (§VA20). F1, F2 and
      `Builder.rotate` (D990, D991) are built: eleven inputs of thirteen
      meet the budget, `top_small_region` 180 → 85–88 ms. `scrolling`
      (2.1×) and `bottom_region` (2.4×) are left; the print run's closure
      is next (D992).*
      *Surveyed 2026-10-27 (§VA21): the closure was gone already (D982). A
      line of `scrolling` is 1,106 instructions to Alacritty's 431; paging
      the scrollback out is about 390 of it, the checks around each
      `Builder` call about 400. Four sound changes take it to 956 and
      79–80 ms (1.9×), `bottom_region` to 84–89 (2.3×). §VA21.3 asks
      Gilbert five things: V1 and V2 into the probe, U3 and U4 in the C
      backend, D982's fold binding a call argument, the paging (leaning:
      the scrollback kept as rows in the ring, its pauses measured first),
      and the checks after it.*
      *Gilbert 2026-10-27: all five leanings. V1 and V2 are in the probe
      (puritty §16), U3 and U4 are D993 and D994 binds the call argument
      (§VA22): `scrolling` 956 instructions a line, 79–81 ms. The paging
      is §VA23.*
      *Measured 2026-10-27 (§VA23): (b)'s premise does not hold, since
      in steady state every row is paged once whatever the ring's size;
      a ring of 40 pages pauses under 1.4 ms and costs 1.4–2.2% more. V3
      (a page read by physical slot) and (a) prototyped take `scrolling`
      to 832 and 68–71 ms (1.6×). §VA23.3 asks Gilbert four things: V3,
      `Builder.appendSlice` as a primitive, (b) not built, and question 5
      next.*
      *Gilbert 2026-10-27: all four leanings. V3 is D995 and
      `Builder.appendSlice` D996 (§VA24): `scrolling` 835 instructions a
      line, 68–70 ms (1.6×). The checks around each call are §VA25.*
      *Surveyed 2026-10-27 (§VA25, D997): three sound changes, `@inline`
      on `Builder.get` (E1), a fold of a `case` of a name bound just
      before it (E4) and the ownership test as one compare (E3), take
      `scrolling` to 739 a line and 61–64 ms (1.5×), `bottom_region` to
      76–79 (2.1×). Refined record fields (E2) would buy at most 73 more.
      §VA25.2 asks Gilbert five things.*
      *Gilbert 2026-10-27: all five leanings. E1, E4 and E3 are D998, D999
      and D1000 (§VA26): `scrolling` 739 a line, `bottom_region` 76–79
      ms. Refined fields are registered; the probe's own logic is §VA27.*
      *Surveyed 2026-10-28 (§VA27, D1007), with `geng profile` and
      `bench/compare`: five changes to the probe's own logic (an extent
      in its row, no record at a line feed, the pages in a builder, a
      page's rows read once, cells past a row's extent left unwritten)
      take `scrolling` to 556 a line and 51–53 ms (1.2×), `bottom_region`
      to 47–49 (1.3×), every output and page the same. §VA27.4 asks
      Gilbert three things.*
      *Gilbert 2026-10-28: all three leanings (§VA28). The five are in the
      probe (puritty d462226): `scrolling` 556 a line, 51–53 ms. P8, a
      print that reads each byte once, is next.*
      *Surveyed 2026-10-28 (§VA29): P8d (the run's first byte read once)
      is 535 a line; a single pass costs a round trip through the row,
      37 a run, and pays only on long runs. What a byte of a run costs is
      the builder's checks, 16 of 42. §VA29.1 asks Gilbert two things.*
      *Gilbert 2026-10-28: P8d is in the probe (puritty 1fbe568), 535 a
      line; §VA30 is the line by its work. Surveyed (§VA31, D1011): the
      index checks are 68 instructions a line and no time (NOIDX, a
      bound), the ownership test of a row put back 15 and no time (SAME);
      the probe runs at 5.6 instructions a cycle, and `vte-scrolling`'s
      time is a third memory, five L1 misses a line in the paging and the
      incoming row. §VA31.1 asks Gilbert two things.*
      *Gilbert 2026-10-28: the survey turns to the cycles; SAME, NOIDX and
      the hoisted test are registered below. Surveyed (§VA32, D1012):
      `bottom_region`'s time is 65% the turn of its region (`rotate`'s
      `idiv` and its `memmove` at an offset; RB, no `modBy` of a turn in
      range, is 6% of it); `vte-scrolling`'s misses are met by the L2;
      both are latency, a chain of eight loads to a cell and stores
      loaded back. §VA32.4 asks Gilbert four things.*
      *Gilbert 2026-10-28: all four leanings (§VA33). RB is in core
      (D1013, core's suite on every target); next, a builder's items one
      load from its handle, surveyed as a runtime design (§VA34).*
      *Surveyed 2026-10-28 (§VA34): the handle's size decides it, a
      32-byte body in Boehm's 32-byte class, and 8 bytes more costs 6–15%
      of a scroll; with the items in `owner`'s place and the collector
      moving them (RG+W), `vte-scrolling` is 9.5% fewer cycles, 46–49 ms.
      §VA34.3 asks Gilbert two things.*
      *Gilbert 2026-10-28: both leanings. Built (§VA35, D1014): the
      handle keeps its items in `owner`'s place and its owner as a
      thread's number in `state`, held to 32 bytes by a `_Static_assert`;
      `vte-scrolling` 530 instructions a line, 9% fewer cycles, 46–49 ms.
      Next, §VA32.4's region turned through a kept hole.*
      *Surveyed 2026-10-28 (§VA36): a kept hole costs more (a `swap` is
      about 90 instructions), and turning the ring with a two-row
      `rotate` 7% more cycles, since the region's turn costs its three
      libc calls, not its length; RW, `tr_rotate` holding one item in a
      word, is 4–6% fewer cycles on every region scroll. §VA36.1 asks
      Gilbert two things.*
      *Gilbert 2026-10-28: both leanings. RW built (§VA37, D1015):
      `bottom_region` 524 instructions a line, 216 M cycles, 42–43 ms.
      Next, `screenUp`'s and `regionUp`'s store-to-load conflicts.*
      *Surveyed 2026-10-29 (§VA38): D1014 removed most of them; 0.03–0.05
      a line are left in the two functions, under 1% of `vte-scrolling`'s
      cycles, on the register saves around calls and the screen's fields
      read back. A promoted object takes Boehm's lock (2.3% of
      `vte-scrolling`). §VA38.1 asks Gilbert two things.*
      *Gilbert 2026-10-29: both leanings (§VA39). The conflicts stay;
      §VA32.4's four questions are answered. Promotion under one lock is
      registered below. `vte-scrolling` 46–49 ms to a budget of 42,
      `bottom_region` 42–43 to 37.*
      *Reported 2026-10-29 (§VA40, `m4-puritty-scrolls.md`): 44–45 ms
      and 39–40 today, 89 and 81 cycles a line against about 83 and 73;
      the line feed is two thirds of both, and four higher-level changes
      are set out with their ceilings for Gilbert.*
      *Gilbert 2026-10-29: H2, then H1 if still over. H2 built (§VA41,
      puritty §20): `vte-scrolling` 464 instructions a line, 42–44 ms
      against 42; `bottom_region` 461, 36–38 against 37. At the budget,
      not under. H1 next.*
      *H1 built (§VA42, puritty §21): a region keeps its own turn;
      `bottom_region` 373 instructions a line, 30–32 ms against 37, every
      region scroll 18–19% fewer. Twelve inputs of thirteen meet the
      budget. `vte-scrolling` is left, 477 a line and 42–45 ms against 42;
      §VA40's H3 and H4 are Gilbert's to choose.*
      *H4 surveyed (§VA43): the screen as one builder of cells brings all
      thirteen inputs under the budget, `vte-scrolling` 39–42 ms against
      42; long runs pay 6 instructions a byte (clang's codegen), an edit
      0.2 µs. The survey found two bugs in the probe, one a hole in the
      ownership checker (below). §VA43.4 asks Gilbert three things.*
      *Gilbert 2026-10-29: all three. D1016 closes the hole; H4 is in the
      probe (§VA44, puritty §22). **All thirteen inputs meet the budget;
      this entry closes.***
- [x] **A primitive that stores its argument many times is read as using
      it once** (`m4-puritty.md` §VA43.2, B1; §OW14 predicted it):
      `Geng.Own.Check.primModes` gives `tr_fill`'s value (and
      `tr_move_within`'s filler) the mode `Consume`, so D935 never marks
      `Array.repeat`, `Builder.fill` or `Builder.moveWithin` as keeping
      their value twice, and a builder filled into many slots is accepted.
      Natively a write through one slot writes them all:
      `bench/compare/va43/fill-aliases.geng` prints `7 7 7` for `7 0 0`.
      JavaScript and the BEAM not yet run. **A soundness hole; the
      leaning is to fix it before the next probe change.**
      *Fixed 2026-10-29 (D1016, `m4-own.md` §OW37): `tr_fill` and
      `tr_copy_within` keep their element twice and `moveWithin` keeps
      what its body keeps, so `repeat`, `fill`, `copyWithin` and
      `moveWithin` are refused at an affine element. JavaScript printed
      `7 7 7` too; the BEAM `7 0 0`. Held by `corpus/own/fill-rows`.*
- [x] **`Builder.set`'s index check costs a byte of a run 6 instructions in
      a large builder** (`m4-puritty.md` §VA44): from the same C, clang
      makes the flat screen's check seven branch-free instructions where
      the row's was a sign branch and a compare. An unsigned compare of the
      wrapped index in `core`'s `Builder.set`, or the C backend's form of
      it, would reach every builder write. Not measured beyond the probe.
      *Built 2026-10-29, D1017 (`m4-puritty.md` §VA45): `actualIndex`
      tests the index's sign first. Telling clang the length is not
      negative did not drop the sign test. 1–6.6% fewer instructions on
      every probe input; `vte-scrolling` 36–38 ms against 42.*
- [x] **puritty meets D902 only with scrollback pages of cells, not
      D901's bytes** (`m4-puritty.md` §VA46, H3): in D901's form the
      probe takes 199 ms of `vte-scrolling` (`points`), 77–80 made in one
      pass (`onepass`), against 42 and 35–36 as cells; cells hold 2.3–3.6×
      the memory (about 100 MB a pane of `ls` against 30). `gitlog` and
      `ls` meet the budget in D901's form with `onepass`. A public bytes
      builder (§OW6.6) is what Geng lacks to write a page straight from
      the cells; not measured. §VA46.4 asks Gilbert.
      *Gilbert 2026-10-29: keep D901; survey the bytes builder (§VA47).
      `Bytes.fromUInt8s : Array UInt8 -> Bytes` over an `Array.Builder
      UInt8` makes D901's pages at 42–43 ms of `vte-scrolling` (budget
      42), every other input under; its byte loop is 2.8 ms of that, a
      `memcpy` as a primitive. §VA47.2 asks Gilbert three things.*
      *Gilbert 2026-10-29: all three. D1018 built (§VA48): `fromUInt8s` is
      the `bytes_from_array` primitive on every backend, and the probe
      pages in D901's form by default (puritty §23). **All thirteen
      inputs meet the budget at D901's memory**, `vte-scrolling` 39–41 ms
      against 42; this entry closes.*
- [ ] **`Array.get` and `Array.set` keep the index check D1017 took out of
      the builder** (`m4-puritty.md` §VA45): the wrapped index tested at
      both ends, which clang makes branch-free flags. Written sign first
      they are 7 Core nodes larger once inlined, and `Array.popFirst` falls
      over the inline pass's 24-node limit; written with four leaves,
      D998's match through `get` builds a `Just` again. No measured program
      pays for the check. Revisit with one that reads arrays by index in a
      hot loop, or if the inline limit counts differently.
- [ ] **A minor collection takes Boehm's lock once for each object it
      promotes** (§VA38): `old_alloc` → `GC_malloc_explicitly_typed` →
      `GC_malloc_kind_global`, since Boehm's thread-local free lists serve
      only its first kinds and a typed object is not one; the lock is 2.3%
      of `vte-scrolling`'s cycles, 0.6% of `gitlog`'s. The design: the
      collector takes the lock once and allocates each promoted object
      inside it, through an entry in `geng_gc.c` over Boehm's inner
      allocator. Revisit if a scroll that pages needs 2%.
      *Gilbert 2026-10-29: register only (§VA39).*
- [ ] **A kept hole and a turned ring do not pay for a region's scroll**
      (§VA36): a `swap` is about 90 instructions, an answer of a record and
      a `Just`, both allocated, and a store tested and barriered, so a
      region walked through a hole the screen keeps is 38% more cycles on
      `bottom_region` and 5× on `top_small_region`; turning the ring and
      the outside rows back with a two-row `rotate` is 7% more. Revisit if
      `swap` stops allocating its answer, which a probe that moves rows one
      at a time pays as well.
- [ ] **The checks at each write cost instructions, not time, on Zen 5**
      (§VA31): SAME (a set of the pointer a builder already holds makes no
      test) is 15 instructions a line of `vte-scrolling`, NOIDX (no index
      checks, a bound) 68, and the ownership test is not hoisted by the C
      compiler; none moves the cycles at 5.6 instructions a cycle.
      Revisit on a narrower machine (an ARM core) or JavaScript's engines,
      where instructions are nearer time.
- [ ] **`tr_fill` inlined buys nothing on a fill of one cell** (§VA27, R1):
      the probe's 49 instructions to clear one cell are the same with the
      fill always inlined, as `tr_set` is. Since P7 the probe clears no row
      at a scroll, so nothing measured now pays for a faster short fill;
      revisit against a program whose fills are short runs.
- [ ] **The probe's hot loop moves by up to 30% with code layout alone**
      (§VA21.1): U4's build ran `light_cells` 30% more cycles with fewer
      instructions, and a build with no barriers (strictly less work) ran
      `gitlog` 4% more; with `-falign-loops=64` the base, U3 and U4 are
      level. A change to the probe's C measured by time alone can read as a
      loss or a gain it is not. Time each change aligned as well, and
      whether native builds should align hot loops is not asked yet.
- [ ] **The native formatter's instructions on nested types grow faster
      than its bytes** (§VA22.2): `scaling`'s `source/type-depth` on
      `fmt-native`, above its size-2 baseline, grows 6.06×, 6.39×, 5.44× and
      6.86× from 16 to 4,096 in steps of four, where the bytes it allocates
      grow 3.4–3.9× and the same driver on node 3.2–3.5×; what it promotes
      grows 4.6–10× a step. It was 5.87× and 6.31× before D994, one step
      past the bound; D994 made the smallest size 2.5% cheaper and so both,
      and `harness/scaling/expected.tsv` holds the flag. Not traced: the
      minor collections' scanning of a deep tree that stays live is the
      first suspect.
      *2026-10-27 (§VA26): D999 brings it back under the bound, 5.63× and
      6.16× at 16, and `expected.tsv`'s row is gone. The growth is what it
      was; the item stays open.*
- [ ] **A region turn of the ring's rows pays the barrier item by item**
      (§VA20): 54 instructions a line of `bottom_region`, so the builder of
      rows is old when `rotate` writes it, which D975's copy once a
      collection means to make rare. Not traced.
- [ ] **gcc 15.3 crashes on D989's `musttail` calls at `-O2`** (§VA18):
      `cc1` recurses until killed on puritty's parser group, from two
      sites that form a cycle (`escape` ↔ `ground`); `-fno-inline` avoids
      it, and a by-hand reduction did not crash. So `geng.h` turns
      `musttail` on under clang only, and gcc takes the trampoline, 12–48%
      more instructions per operation on the probe than clang. Reduce it (cvise is not
      in devbox), check gcc's Bugzilla again (124532 and 121389 are near,
      not it), and turn gcc on at the first version that compiles the probe.
- [ ] **`Core.Pass.InPlace` copies where a finer analysis would not**
      (§VA17.3): a link between a value and what it was made from stands for
      the other root whole, so `eraseDisplay`'s `line.screen`, linked to `t`
      while `t.y` is still read, keeps `blankRows`'s parameter shared; what a
      value escapes into is shared for the rest of the definition, not only
      after; a call's result is fresh or not for the whole function, not by
      branch; and a record that holds no affine value is never marked (D980),
      though nothing in the analysis needs it to.
- [ ] **The fill for a narrow element is 16-byte stores** (§VA16.3): the
      baseline x86-64 the runtime is compiled for; 64-byte blocks are 142 →
      122 instructions a 160-cell row, 1.5% of a scroll, and not taken.
      Wider stores need the fill chosen at start-up.
- [ ] **A new primitive takes two builds of the fork** (§VA16.5): the CLI
      that builds the compiler is the old one, whose ownership checker
      cannot read a module holding the new code, so `core`'s use of it goes
      in after a first build. `tr_slice` (D983) went in that way.
- [ ] **`Unicode.Grapheme` is not exposed** (§VA9.1): the streaming UAX #29
      state machine a terminal needs is in `core`, behind the `String`
      functions over whole strings. puritty would otherwise carry a second
      copy and its tables.
      *D906, 2026-10-24 (§VA9.4): `core` exposes it. To be built.*
      *Built 2026-10-24 (§VA13): exposed, and D912 makes its `State` one
      opaque `Int`, `step` answering the next state and `isBoundary` reading
      it, with a printable ASCII character answered without the table:
      natively 7.1 → 1.6 ns a character, on node 9.2 → 3.2.*
- [ ] **A non-ASCII character costs a binary search** (§VA13): a Thai or
      Devanagari character is about ten `Array.get`s over `Unicode.Lookup`'s
      833 grapheme ranges, 14 ns natively and 42 on node a `step`, where
      ASCII is 1.6 and a Hangul syllable 4.3. The search is shared with
      `trim`, `toUpper` and `inspect`; a two-level table would make it a
      constant, and U2 (ranges and a search) is the rule it would change.
      After D907 says whether non-ASCII text is where puritty's time goes.
- [ ] **`String.graphemeLength` of mixed text is 10% slower on node since
      D912** (§VA13): 37.1 → 41.1 ns a character, where the walk under it is
      faster in isolation (34.5 → 31.5) and natively it is 21.5 → 20.5. Not
      looked into.
- [x] **A package's cached build did not see its exposed list** (§VA13.1):
      exposing `Unicode.Grapheme` with no source change got `core`'s old
      artifacts and `MODULE NOT FOUND`, since D101's fingerprint covered a
      package's sources and not its manifest.
      *Fixed 2026-10-24, D911: the fingerprint includes the exposed modules,
      sorted, and the platform; `target` stays D321's check.*
- [x] **puritty's core has no throughput budget** (phase 0 item 7).
      *Measured 2026-10-24 (`m4-puritty.md` §VA8; puritty `geng-plan.md`
      §1.2, `probes/throughput/`): Alacritty, Ghostty, xterm and st in a
      window, Ghostty's and Alacritty's cores headless, on §1's two
      workloads, a colour `git log -p` and vtebench's ten. Alacritty is the
      fastest in a window on every input; a shell's pty is a floor by itself
      (`ls`, 24.3 MB: 170 ms with no terminal, 52 raw).*
      **D902, 2026-10-24: headless, puritty's core takes each input at
      least as fast as Alacritty's core with its default 10,000 lines of
      scrollback, keeping puritty's own 100,000 lines a pane** (`ls` 195 ms,
      `cup` 85 ms, the rest in `geng-plan.md` §1.3). Phase 1's exit holds the
      core to it.
      *D907, 2026-10-24 (§VA9.4): it stays the bar until D903–D905 are built
      and the builder probe is measured again.*
      *Measured 2026-10-25 (§VA14): the builder probe on D904's writes meets
      it on `top_region`, is level on `fullscreen`, and is 1.3–6.3× over on
      eleven (`ls` 1.3×, `cup` 2.4×, `vte-scrolling` 6.3×). It stays the
      bar.*
- [x] **A cell write into a grid of immutable rows is 2.6× over D902**
      (§VA8): §1's grid probe takes 113 ns a cell after each CUP, against
      42 for Alacritty's core; as written it allocates the cell's run and
      copies its row and the row array. Not yet the real core's number:
      phase 1 measures that first. If it is over too, an in-place update of a
      row held in its grid, proved safe by the compiler, or G4's buffer.
      *Measured 2026-10-24 (§VA9.1): over. A cell through a row and the
      screen costs 34 ns alone, Alacritty's core 42 ns for the CUP and the
      cell; the probe core on immutable rows takes `cup` in 264 ms against
      85. G4's item carries it on.*

- [x] **`inplace`'s hoist made a closure's read outside the `let` that
      bound what it read** (§VA49): a read of `$n.turn` in `let $n =
      t.screen; $m = $n.turn in …` inside a closure was made when the
      closure was, naming `$n`; the C backend refused puritty's core.
      *D1019 built 2026-10-29: a `let`'s names screen its values' reads too
      (`corpus/accept/inplace-hoist-let`).*
- [ ] **A hot path's speed turns on clang inlining a function called once**
      (§VA50): puritty's `Vt.dispatch`, 602 Core nodes, was inlined into
      the parser's loop only by LLVM's bonus for a static function with one
      caller; additions elsewhere in it took it past the bonus, and an
      out-of-line call for every CSI cost `cup` 12% of its time on 3% more
      instructions. puritty keeps the rare sequences in a function called
      from two places. What `inline.tsv` says stops at Geng's own pass; what
      clang inlined is not reported, and a program has no way to say a call
      is hot. Look again if another program's time moves without its Core
      doing so: the profile could carry clang's inlining remarks, or the C
      backend could say something of the call sites it knows are a loop's.
      *Seen again 2026-11-02 (puritty `vt-core.md` §VC43): the print's
      rules in `vte-scrolling`'s loop cost more by the shape clang gives
      the loop than by their own work, and a copy that skips one costs
      more. Gilbert: in the far future Geng might emit LLVM IR itself,
      which could take such choices back from clang; not planned.*

- [x] **A top-level value made of literals is computed on first use**
      (§VA54): the inliner's `fold` computes `+`, `-`, `*`, negation, `==`
      and `<` of two literals, not the bitwise primitives or the shifts, so
      `packSpecial = Bitwise.or 0xE00000 (Bitwise.or bgBit protectBit)`
      stays a value the program fills on first use, with a flag tested at
      every read. In puritty's page-packing loop it cost 17 instructions a
      cell, 331 M (10%) on `gitlog`; puritty writes the literal. `fold`
      taking `IAnd`, `IOr`, `IXor`, `INot`, `IShl`, `IShr` and `IUshr` at
      each width would make such a value a literal, which the inliner then
      substitutes; it moves `core-golden`'s pins wherever a library writes
      a mask so.
      *Done 2026-10-30, D1023 (`m4-puritty.md` §VA55): `fold` computes the
      bitwise primitives and the shifts of literals at every width, a shift
      only by a count in `[0, width)` (`accept/bitwise-fold-literals`).*

- [x] **A pty: in `os`, or a package of puritty's** (`m4-puritty.md`
      §VA56, puritty `phase2-window.md` §4, §8 item 1). puritty's probe
      starts a program on a pty with `posix_spawnp`, `POSIX_SPAWN_SETSID`
      and the slave opened as fd 0, and reads the master through
      `geng_io_wait`: `os`'s spawn with one flag and one file action, and
      its pipe handle with `TIOCSWINSZ` beside it. The leaning is a
      terminal `Connection` in `Os.Process` and a resize, so that the
      pidfd, reaping and signal-mask logic (D527, D531, D774) has one copy.
      *Decided 2026-10-30, D1024 (`m4-puritty.md` §VA57): in `os`, a
      terminal `Connection` and a resize. To build: a design section in
      `m3-os.md` first.*
      *Designed 2026-11-02 (`m3-os.md` §OS25): `Connection`'s `Terminal`
      with a size, an opaque `Terminal` with its handle and `resize`; the
      master's `EIO` read as the end, which `bench/os-survey/pty-end.c`
      shows comes after every byte; closing the handle hangs the program
      up. Four questions wait on Gilbert, `IUTF8` among them.*
      *Built 2026-11-02, D1042–D1044 (§OS26): `Terminal { columns, rows,
      utf8 }`, the size 1 to 65,535 or an error before the spawn;
      `accept/os-process-terminal`, each rule failing it when broken.
      puritty's probe runs on it, and its `Pty` package is gone.*
- [ ] **A terminal's pixel size** (`m3-os.md` §OS25): `ws_xpixel` and
      `ws_ypixel` are left at 0, which programs that draw images read.
      `TerminalOptions` and `TerminalSize` take them when puritty draws
      images.
- [x] **A builder of `n` copies is made through an array** (§VA58):
      `Builder.fromArray (Array.repeat n x)` makes the array and copies
      it at the first write, which was 40% of puritty's resize of a
      full 80 by 50 screen once its rows were slices.
      *Done 2026-11-01, D1025 (`m4-puritty.md` §VA58): `Builder.repeat`.*
- [ ] **A renderer's reads of the core are refused in two shapes**
      (`m4-puritty.md` §VA56): `let s = t.screen` then `t.screen` again
      (the binding takes the builder in it; D1022 substituted such a
      binding in the inliner, so source still refuses it), and a lambda
      that only reads the screen handed to `Array.initialize` ("may call
      it more than once"). Both written as loops in the probe; neither
      blocks. Look again when the renderer is built, if they are the shapes
      it keeps writing.
- [ ] **A string literal's memory is written at start, used or not**
      (2026-12-05, asked about puritty's translations). The printer emits
      each literal as `static uint8_t geng_sd_N[]` and a `static
      geng_bytes geng_sl_N = { length, 0, geng_sd_N, NULL, NULL }`
      (`packages/c-backend/src/Geng/C/Print.geng`, the "string literals"
      block), neither `const`, so both land in `.data` side by side, and in
      a PIE build the header's pointer is an `R_X86_64_RELATIVE` the loader
      writes at start. Measured on puritty's Linux build (8.4 MB): 4,598
      headers (147 KB) and 4,765 byte arrays (215 KB); 7,842 relocations
      in `.data`, on 71 of its 102 pages, so about 284 KB is private and
      dirty before `main` runs. `Words.geng`'s 519 English and Korean
      entries (about 27 KB of text a language) sit on 13 of those pages,
      1,533 relocations. The tables themselves cost no heap until used
      (`defineCaf`: once, on first use), so a language nobody chose costs
      only those pages; ten languages would be about 300 KB. A custom ELF
      or PE section would not help: the cost is the relocation, not the
      section. Fix, in the order to try: the bytes `const`, into
      `.rodata` (shared, demand-paged, never written), with the headers
      grouped apart so only their own pages are dirtied; then a header
      without an absolute pointer (an offset from a base, or made on first
      use), if nothing in the runtime writes a literal's header. Not
      investigated: whether the runtime writes those `0`/`NULL` fields of a
      static literal, which decides the second step. Check with
      `readelf -rW` and a count of relocated pages, before and after, and
      puritty's resident memory at start.

#### Profiling tools (D1001, `m4-profile.md`)

- [ ] **The puritty surveys' profiling as tools** (`m4-profile.md`,
      D1001): T1 `bench/compare` (variants, held to the base, instructions
      with their noise, time plain and aligned, the documents' tables), T2
      `geng profile` (native, opt-in: kinds from a table in the runtime,
      out-of-line calls charged through callgrind's call graph,
      allocations by site and type), T3 the compiler's account of what it
      did not inline, fold or write in place, T4 the checks joined with the
      refinement checker, and pages over their reports (a survey's
      waterfall, the annotated source, a flame graph, scaling plots).
      Surveyed 2026-10-27; §PF6 asks Gilbert six things.
      *Gilbert 2026-10-27: all six leanings, with text, JSON and a
      self-contained page as the outputs. T1 is built (§PF7, D1002,
      D1003): `bench/compare`, and `--debug-info` keeps `compile.sh`. T2
      next.*
      *T2 built 2026-10-27 (§PF8, D1004): `geng profile`, kinds from
      `geng.h`'s table held by `native.py`, agreeing with `costs.py`
      within a few instructions a line in every kind; half a run's
      instructions have a line of the program, which the report says. T3
      next.*
      *T3's first part built 2026-10-27 (§PF9, D1005): the Inline pass's
      account of the calls it left calls, kept as `inline.tsv` by
      `--debug-info` and joined to the profile's lines, and the in-place
      pass's (D1006), as `inplace.tsv`. Left of T3: the partial
      applications D982 and D994 did not fold.*
      *First used 2026-10-28 (§PF10, §VA27): the profile shows only the
      in-place reasons that bear on a copy (D1008), and a `bench/compare`
      variant can take its own check patch.*
      *2026-10-28 (§PF11): a line's runs, how many of its instructions ran
      how many times (D1010), and an `else if`'s test on its own row
      (D1009), after Gilbert read 25 instructions on an ASCII test that
      takes 3 a byte.*
- [x] **A resize leaves its buffers for the collector to find**
      (`m4-free.md`): puritty's resize builds a new ring and new pages
      and drops the old, 2.1 MB a resize on a line of 10,000 rows and 23
      MB on `gitlog`, and the heap grows from 8 to 33 MB over the first 20
      resizes, which is most of §VC35's 1.35 against Ghostty. Freed by hand
      where a proof would free them (`bench/owned-free/`), 20 resizes 16
      → 11 ms (Ghostty 10.4) and 100 46 → 33 (Ghostty 42), the dumps the
      same; with them freed the collector costs a resize nothing
      measurable. The ring's free is provable from the affine checker
      today; the pages' `Bytes` are three quarters of it and are not.
      Surveyed 2026-11-01; §FR8 asks Gilbert five things, among them
      giving up the collector (leaning no).
      *Answered 2026-11-01 (§FR9): all five leanings. D1026 frees a
      builder's buffer where the checker sees it dropped, natively; D1027
      holds puritty's pages affinely, after it; D1028 keeps the collector;
      D1029 and D1030 are puritty's. Not built.*
      *D1026 built 2026-11-01 (§FR11): native's last pass, `drop`
      (`InPlace.runDrops`), wraps the binding that reads a record holding
      builders last in `tr_drop`, where nothing after reads or shares them;
      a `taken` parameter is the function's own on the checker's word. In
      puritty `resizeTo` frees each screen it reflows: 20 resizes of the
      10,000-row line 15 → 12 ms, the dumps the same. `accept/drop-builder`.
      D1027 is next.*
      *D1027 surveyed 2026-11-01 (`m4-owned-pages.md`): every read of a
      page can borrow; a page made affine gets 16 refusals in five shapes,
      each with a rewrite under today's rules, and three `Bytes` views in
      `Recut` become page indexes. A new affine read-only bytes type in
      `core` (B), laid out as `Bytes`, keeps pages small on node and the
      BEAM where `Builder UInt8` would not; the compiler also needs drops
      through an array or builder of affine records. §OP9 asks Gilbert
      five things.*
      *Answered 2026-11-01 (§OP10): all five. D1031 `Bytes.Owned` in
      `core`; D1032 drops through containers, natively; D1033 the
      takeFirst tail and container buffers left to the collector; D1034
      below, built first (§OP12); D1035 the order: geng-lang first, then
      puritty, then measured. D1031–D1033 not built.*
      *D1031 and D1032 built 2026-11-01 (§OP13): `core`'s `Bytes.Owned`,
      seven `bo_` primitives (codes 199–205), natively a `geng_bytes` whose
      bytes are a block of their own, emptied when given back; the drop
      pass drops owned bytes, records of them, and an `Array` or `Builder`
      of such elements by a loop it writes. Three fixes to the walk that
      `accept/drop-owned` found, one of them a wrong drop (`$P` read as
      plain). puritty's rewrite is next (D1035).*
      *D1035's rewrite built 2026-11-01 (§OP15), not landed: it answers
      as 60a4d07 does (replay 324, esctest2 392, 153 dumps the same), but
      a page made an affine record makes the marks follow `Builder Page`,
      and the marks take every primitive's result as not its own, so the
      term copies at each write (21 updates in place of 302; vte-scrolling
      +92%, the scrolling regions +126%). And the drop pass takes a loop's
      result as holding all it reads, so `recut`'s new pages "may hold" the
      old ones and only RIS gives pages back. Both are compiler work;
      §OP16 asks Gilbert. `bench/owned-pages/rewrite.sh` rebuilds it.*
      *Answered 2026-11-01 (§OP17): D1036 survey the marks over a builder
      of affine records; D1037 the drops link a loop's result through its
      jumps; D1038 that order, then the rewrite lands; D1039 puritty's
      ED 3 fix, done (puritty 9db8e51, §VC38). D1036 is next.*
      *D1036 and D1037 built 2026-11-01 (§OP18): the marks ask which
      arguments a call can hand back, and a primitive that reads a part
      no longer makes its answer shared (21 in place → 312); the drops run
      a join to a fixed point, so a loop's answer is linked to what its
      jumps hand back. `accept/drop-through-loop`,
      `accept/inplace-affine-elements`. The rewrite landed (D1038,
      puritty 9496e75, §VC39, §OP19): the same answers, both fuzzers
      clean, the first 20 resizes of the 10,000-row line 15 → 9 ms
      (Ghostty 9.1), `gitlog` 1,372 → 1,084. Left: `dropOver` writes over
      the oldest page with `Builder.set`, which drops nothing, so a feed's
      heap is as before.*
      *D1040 (§OP20): `dropOver`'s page is left to the collector, and
      D1027 is closed. `Builder.swap` takes it out, but the marks fall to 29
      in place (`swap`'s result is not fresh to them), and the drop pass
      still does not drop it. The feed's heap is mostly `core-bench`'s
      input; the terminal's share is about 9 MB at the 4 MB limit, and full
      collections are 3 either way. Registered: the marks learning `swap`,
      or the drops freeing what `set` writes over. Revisit if a many-pane
      terminal measures this heap.*
      *Measured 2026-11-01 (§OP21), at Gilbert's asking: freeing the page by
      hand halves a full pane's memory (`gitlog` peak 57.6 → 41.7 MB, the
      terminal's part 32 → 16 MB), with feed times flat. §OP20's estimate
      was a mid-feed snapshot. Proposed: D1041, the drop pass drops what
      `tr_set` writes over in a builder that is its own. Three questions
      wait on Gilbert.*
      *Answered and built 2026-11-01 (§OP22): D1041, a call of
      `Array.Builder.set` over owned elements drops what it writes over,
      on the checker's word (`set`'s builder `taken`, `get` lent).
      `accept/drop-over-set`. puritty's feed: `gitlog` peak 57.7 → 41.8 MB,
      `ls` 50.6 → 38.4. `setMany` and the marks learning `swap` are left.*
      *D1030 surveyed in puritty 2026-11-01 (puritty 43355e7, `vt-core.md`
      §VC40). `gitlog`'s resize is its recut, and each coloured byte is
      walked twice. Splitting the recut's `plain` into "no style" and "a
      byte a cell" takes 10% off its resizes, with the same dumps. The
      ring's rows are about half of the 10,000-row line's resize, 0.38 ms,
      where the core is level with Ghostty. Three questions wait on
      Gilbert.*
      *Answered 2026-11-01: all three leanings. A is built (puritty a46a997,
      §VC41). B (a row header bit for "a byte a cell", at most 17% more of
      `gitlog`'s recut, paid by output on every page) and C (the ring's
      rows written straight into the new ring, at most 0.4 ms a resize
      where the core is ahead of Ghostty) are registered there with
      §VC40's numbers. D1030 is closed.*
      *2026-11-02: B and C are reopened only on a measurement: B when a
      resize benchmark puts the core behind Ghostty or a header bit is
      paid for by output anyway, C when a resize's collections miss G7's
      pause budget (§VC40).*
- [x] **`Maybe.map` over a borrow is refused** (`m4-owned-pages.md`
      §OP11, D1034): `map`'s `Maybe` was summarized as consumed, the worst
      case over every callback, so a borrow handed to it was refused even
      when the callback only looks and answers nothing affine.
      *Built 2026-11-01 (§OP12), at Gilbert's asking, before D1031: a
      parameter taken only to be handed to a callback has a hand, and a
      call that gives it a borrow lends the callback instead. No finding
      moves over the 38 programs; `Maybe.map`, `andThen`, `map2`, `map3`,
      `|>` and `<|` are hands; `Result.map` is not (its `Err` keeps).*
- [ ] **A builder held in a local of its own is not dropped** (`m4-free.md`
      §FR11): the drop pass makes a drop only for a closed record's
      builder fields. A bare `Builder` local the walk follows, and could
      drop the same way; none of puritty's resize needs it.
- [ ] **A walk's roots are numbered afresh in each item of a literal**
      (`m4-owned-pages.md` §OP13): `siblings` walks every item of an array,
      record or call from the same `_next`, so two items' first `let`s are
      one root number, and a taint the walk records in one (a `Place`, by
      number) lands on the other. It only ever refuses a drop or a mark;
      `accept/drop-owned`'s rows met it until a read of an element stopped
      tainting. Numbering each item from past the last one's would remove it.
- [x] **The marks read `Mono`'s pointer shape as holding no affine record**
      (`m4-owned-pages.md` §OP13): D1032 found the drops reading
      `Basics.$P`, the type `Mono` gives a value whose type it erased, as
      plain, which lost the link between a borrow `arr_get` answered and its
      array, and made a wrong drop. `holdsRecAffine` reads it the same way
      for D984's marks. Not shown wrong for a mark: the checker refuses most
      of the shapes that would need it. To be looked at as the drops were,
      with what moves in `core-golden`'s `mono/` and in puritty.
      *Done 2026-11-01 (§OP14), at Gilbert's asking, before puritty's
      rewrite: `$P` can hold an affine record for the marks too. No mark
      moves in `core-golden` or puritty (the same 302 in place, the same
      `core-bench` binary); the checker had covered it, since an update
      writes a base it owns.*
- [x] **The drops' root numbers collide** (`m4-owned-pages.md` §OP23):
      two locals could share a root number, and the taint, `_outDerived`
      and `_outDropped`, keyed by it, then said of one what was so of the
      other. *Done by D1047 (§OP24): each walk numbers in a range of its
      own; five drop cases gain drops the collisions refused, puritty's
      drops do not move.*
- [ ] **A buffer of pointers is not given back** (`m4-free.md` §FR11):
      `geng_tr_drop` declines one, since the nursery may have remembered a
      slot in it (`m3-remset.md`). puritty's `Back.pages`, a `Builder
      Page`, is one. Giving one back would need its remembered slots
      dropped first.
- [ ] **An application may ask for a heap at start** (`m4-free.md`
      §FR10): `GC_INITIAL_HEAP_SIZE=32M` takes the 10,000-row line's 20
      resizes from 14 ms to 11 by halving the full collections, with the
      same faults, and gains nothing on 10,000 short lines, where it
      faults 8,341 pages against 4,729. Mapping or touching memory ahead
      is not wanted (the faults are the smaller part). Whether `geng.toml`
      gets a setting for it is measured again once D1026 and D1027 are
      built.
- [ ] **A record one word larger moves where Boehm's full collections
      fall, and puritty's perf gate counts them** (puritty
      `phase3-select.md` §16, 2026-11-03). Four fields added to puritty's
      `Term` put its 10,000-row line's 20 resizes 5.9% over their record,
      one nested field 3.09%; the nursery statistics for that case are 43
      minor collections either way and 18 full ones against 13 before,
      with the feeding's count the same to 2,000 instructions. Two fields
      added a step earlier counted 0.35% under. About a third of the
      case's instructions are the collector's. The record is not copied:
      `Term`'s updates are stores into the same object, so its extra word
      is not more bytes allocated per update, and why it moves the full
      collections is not known. puritty recorded the four long resize
      cases again with the change.
      *Gilbert, 2026-11-03: the gates keep counting the collector's
      instructions with the program's, since what the collector does is
      part of what a program costs and the count is the more realistic
      for it. The way to fewer collections is more of what ownership
      proves freed (D1028), not a measurement without them. A survey of
      other collectors waits for his daily use of puritty on Mint.*
      *Surveyed 2026-11-03 (`m4-memory-proofs.md`): what dies old on that
      case is 60% `joinLines`' line outgrowing its buffer and 27% rows
      sliced out and copied; freeing a builder's outgrown buffer and an
      accumulator's (a stand-in for the proof) takes its full collections
      from 14 to 8 and its time from 22 ms to 18. §MP8 asks Gilbert.*
- [ ] **Three proofs for fewer collections** (`m4-memory-proofs.md`,
      2026-11-03): frees from uniqueness, owned types like `Bytes.Owned`,
      scoped regions. A census of what dies old on puritty's resize, feed
      and frame loop and on the self-compile (`bench/old-census`) finds
      the largest source everywhere is a buffer outgrown by an accumulator
      or a builder. A builder's outgrown buffer is never freed though D976
      proves no one reads it; a persistent accumulator is rarely unique as
      written, since an append adopts its operand (`[] ++ b` is `b`).
      Both frees together leave every answer the same and take the long
      line's 100 resizes 84 → 75 ms (61 → 32 full collections) and the
      self-compile 410 → 391 ms. Owned arrays' two candidates and most of
      a region's reach are intermediates puritty could stop making.
      §MP8's five questions wait on Gilbert, leaning 1 and 2 (builder
      growth, `String.join` sized first) first.
      *Decided 2026-11-03 (§MP9): every leaning taken, D1051–D1055 — the
      outgrown builder buffer freed, `String.join` sized first by a
      `str_join` primitive (Gilbert's choice of the two ways §MP9 found),
      `_u` appends by inference after both, no owned array now, regions
      registered.* *D1051 built 2026-11-03 (§MP10):
      `geng_tr_outgrown`, `accept/builder-outgrown`; 12,736 buffers
      (302.6 MB) given back on `gitlog`'s 20 resizes.*
- [x] **D1052: `String.join` sized first** (`m4-memory-proofs.md` §MP9):
      a `str_join` primitive that sums the pieces' lengths and copies
      each once, natively and on the BEAM; JavaScript keeps its
      `Array.join`.
      *Built 2026-11-03 (§MP11): code 206, `accept/string-join-sized`;
      the self-compile 407 → 381 ms, puritty's resizes unmoved. A
      primitive `core` uses needs a bootstrap `app` built against `core`
      without the change.*
- [ ] **D1053: `_u` appends by inference** (§MP9): after D1051 and
      D1052, with the census run again first.
      *Census taken again 2026-11-03 (§MP12.1): `joinLines`' line is 66%
      of what the resize leaves to die old and `evict`'s worklist 28% of
      the frames'. D1056: the proof is a third mode of `InPlace`'s walk,
      `appends`, native after `drop` (§MP12.2, §MP12.3).*
      *D1056 built 2026-11-03 (§MP13): the pass, four primitives (207–210:
      `_u` never adopts the right operand, `_uu` adopts as an append does,
      each frees what the result does not keep), `accept/append-accumulator`,
      `GENG_APPEND_REPORT`; sixteen gates. It gives back nothing on the
      resize, the frames or the self-compile: the walk's exclusiveness is a
      root's, and a record with one shared field (`joinLines`' first line,
      `lineDirectives`' `want`, `evict`'s neighbours) is shared whole. Open:
      exclusiveness by place. The pass costs 1.45 s of the self-compile
      driver's 3.31 s build, recorded only (compile time matters less,
      Gilbert 2026-11-03).*
      *D1057 built 2026-11-03 (§MP14): exclusiveness by place, in the
      appends' walk only; `accept/append-by-field`. The self-compile gives
      back 24.5 MB (`lineDirectives`), its heap 219 → 163 MB in the same
      time; the frames 0.3 MB (`collectRow`); the resizes nothing. Left:
      `evict`'s worklist, reached only through `pullDir` and `evictDir`
      handed to `Array.foldl` as partial applications (leaning: `foldspec`
      makes a fold over a known partial application a loop that calls it by
      name), and `joinLines`' first line (leaning: register; peel the
      loop's first round only if the census still puts it first). The pass
      costs 1.87 s of the self-compile driver's 3.53 s build, recorded
      only.*
      *D1058 built 2026-11-04 (§MP15): `foldspec` copies a fold for a
      partial application of a global, and a call's own result parts are
      held by what holds its arguments' own parts;
      `accept/append-fold-partial`. The frames give back 123.2 MB
      (`evict`), seven fewer full collections, 2% of the time. Left:
      `joinLines`, registered below as D1059.*
- [x] **D1059: `joinLines`' first round** (§MP15, §MP16): a loop whose
      first round is handed a line the caller holds and whose later rounds
      are not, so one fact per loop parameter says "shared" for all of them.
      *Built 2026-11-04 (§MP16), as a copy where the function is called
      rather than a peel (a plain append may write into the caller's buffer,
      so a peeled round would not have owned its line either): `str_fresh`
      and `arr_fresh` (211, 212), made only where no call is in a loop (a
      copy inside the function made `Json` encoding quadratic, which the
      scaling gate caught); the appends' taints made to hold only after
      them, in their own arm, not across a jump into the join that binds
      them again, and one per place; `accept/append-loop-entry`. The long
      resize gives back 35.9 MB, less than half the full collections; its
      heap is a Boehm state higher (37.6 MB, from 29.2), not looked into;
      `gitlog.txt`'s resizes give back nothing, not looked into. The pass
      is 4.3 s of the self-compile driver's 7.95 s build, recorded only.*
      *Both looked into 2026-11-04 (§MP17), no code changed: `gitlog`'s two
      long lines are deep in the packed scrollback, which a resize cuts on
      its bytes through builders D1051 already gives back (302.2 MB), and
      its ring rows are short, so the appends have only young buffers;
      the larger heap is Boehm counting a free against the next collection,
      so it collects less and grows instead (live data the same, 10–16 MB).*
- [ ] **D1055: regions** (§MP9): registered, not built; D928–D930
      already give the escape half.
      *D1072, Gilbert 2026-11-04 (§MP18): if they come, they are an escape
      analysis in Go's style, invisible: a value proven not to outlive its
      call goes to that call's arena, anything else to the heap as now;
      nothing written, refused or warned about; a report on request. Not
      OxCaml's `local` and `exclave`.*

#### Quadratic shapes, reported (D1060, D1061)

Registered 2026-11-04, after D1059's search for loops made the scaling
gate's `source/if-chain` and `source/let` probes quadratic to build (§MP16).
The appends report already names one kind (an append that copies its
accumulator each round); the scaling gate finds the rest by measurement,
after the fact. Gilbert: survey the first two shapes next, the bounds later.
An opt-in report, as the appends' is, never a warning.

- [ ] **D1060: survey, two quadratic shapes a report could name.** To
      start as a measured survey doc, run over the corpus, the ported
      suites, puritty and the self-compile, counting what each check
      flags and how much of it is a real quadratic:
      1. *A recursion that walks again what it is walking:* a function
         recursing on a part of its argument (size-change) that at each
         step calls another recursive walk of that same part. D1059's
         `callSites` did this with `jumpsIn v` at every join, which is
         O(size × depth) over a decision tree's joins.
      2. *An append onto a growing left side:* `go rest ++ xs` with the
         recursive result on the left, or `acc ++ [x]` in a loop, where
         the left operand grows with the input. The first fix of the same
         `callSites` had it (a join binding's calls gathered again at each
         level). The appends' walk already knows which operand is the
         accumulator.
      The questions: what each check misses and wrongly flags on real
      code, whether the report belongs beside `GENG_APPEND_REPORT` or is
      its own, and whether it must wait for the compiler written in Geng
      for its own code to benefit.
      *Surveyed 2026-11-04 (`m4-quadratic.md`); leanings wait on Gilbert
      (§QD9).* Shape 2 is not quadratic in Geng: every append onto a growing
      left side measured is linear natively, on node and on the BEAM (stock
      Gren's `Array` is slope 2.0); only a version appended to twice is
      (D708), node 1.97. Shape 1 is quadratic everywhere on a list or a
      sliced array. A prototype report (`bench/quadratic/`, a patch, not
      built in) flags 275 sites over the corpus, the suites, the
      self-compile and puritty. 170 are appends and linear; of the other
      105, read one by one, 12 sites in 8 functions are quadratic in real
      code: `refine`'s `Dict.union acc x` three times (D577's shape again),
      `Toml.Edit.removeTable`, the C backend's `when` arms on labels
      D780's `labelKey` does not key, `gren-format`'s `dedupeExposed`,
      `splitByLengthHelper` twice, and Omega's `opposite`. Misses: index
      loops, walks handed in as functions, Haskell. Its own report, not
      the appends'; it serves the Geng-written toolchain now.
      *Answered 2026-11-04 (§QD10): all four leanings taken, D1068–D1071.*
- [x] **D1069: the eight quadratics of §QD5 fixed**, one checkpoint each
      where the package is ours, and a `Dict.union` canary beside
      `canary/set-union`. *Built 2026-11-04 (§QD11), in `refine`, the C
      backend, `gren-format`, `gren-toml`, `gren-argparse` and
      `compiler-node`: `removeTable` 1.59 s to 0.01 at 8,000 tables, the
      splitter 1.21 s to 0.01 natively, a `when` of 32,000 `Int64` arms 11.5
      s to 8.7; `canary/dict-union` flags `acc-first` on all three targets.*
- [x] **D1070: `GENG_QUAD_REPORT`** built from `bench/quadratic/`'s patch,
      a report of its own, before the passes, on request (D1068: no append
      checks but `forked`), after D1069. *Built 2026-11-04 (§QD12):
      `Core.Pass.Quad`, `corpus/quad/`'s eleven cases and `harness/quad.py`,
      the eighteenth gate; `docs/user/quadratic.md`.*
- [x] **puritty: `pointer`'s `Bytes.flatten [ m.out, bytes ]`** copies the
      queued output on every pointer event, quadratic in what is queued if
      the pty stops reading (§QD10). *Measured 2026-11-04 (puritty
      `phase3-select.md` §19, 43e593c): a 16 MB paste and 2,000 reports
      after it 3,106 ms, the reply cap filled 1,620 ms; an `Array Bytes`
      with small leading pieces joined before a write, 15 and 8 ms. As a
      queue the slice is linear and flat in memory over 16 million turns.
      Not built; Gilbert to decide.* *Built 2026-11-04 as V51, a
      two-list queue (puritty `phase3-select.md` §20, c0787f7): V48's
      400,000 unread cursor-position requests 6,832 ms to 65 ms.*
- [ ] **D1061: research, inferred cost bounds.** A degree for each
      function, in the line of automatic amortized resource analysis
      (RAML), which infers polynomial bounds for first-order functional
      programs; the refinement checker's solver may carry them. Higher-order
      code (`Array.foldl` with a closure, most real code) is the hard part.
      Separate from D1060 and after it; registered only.

#### Windows: puritty, the compiler, the work (D1062–D1065)

Registered 2026-11-04, from Gilbert's plan: after a while of using
puritty on Linux, a Windows puritty with an ssh client built in, which
needs Geng compiling for Windows, the compiler running there, and Claude
Code and the dev tools on his Windows machine. Geng work then goes on from
both, shared through git and GitHub. Not started; each to begin as a
survey (what is below is what the documents already say, not measured).

*Order, Gilbert 2026-11-04: the Windows compiler first, then the Windows
puritty.* Read as: the self-hosted compiler (D797's port) and the Windows
target (D1062), then the compiler cross-compiled from Linux to Windows
(D1063), so the Windows setup (D1064) needs no GHC; then puritty on
Windows. The Haskell compiler stays on Linux as the port's oracle and as
the way to build the first Geng-written compiler from source.

- [ ] **D1062: a Windows native target.** `windows` is a platform name
      with nothing built under it (`m3-native.md` §NA10, `state-of-geng.md`).
      Known so far: the embed runtime's stack switch is x86-64 assembly,
      where Windows has fibers, and its guard needs a vectored handler
      (`m3-embed.md`); `str_to_float` rests on glibc's `strtod` being
      correctly rounded, and Windows' C runtime was never measured
      (§NA9); an OS string on Windows is UTF-16 units (`m3-os.md`), and
      `os`' process and file APIs are POSIX-shaped. Cross-compiling
      from Linux and running on Windows may come before a native build.
      *Surveyed 2026-11-04 (`m4-windows.md` §WN1–§WN11), under Wine 11.0
      with nixpkgs' cached `ucrt64` clang and gcc: all 221 of the accept
      corpus's emitted programs compile for Windows unchanged, so the work
      is the runtime, Boehm's threads (`win32_threads.c` was never
      carried), `os` and the build driver. mingw's `strtod` is correctly
      rounded on §NA9's 249,995 strings, and that holds on Windows; the
      UCRT's must be measured there. stdio's text mode would turn `\n`
      into `\r\n`. The loop's readiness wait (D527) has no Windows
      equivalent for pipes or the console, which is the main design
      question (§WN6). Nine questions for Gilbert, with leanings
      (§WN10).*
      *Answered 2026-11-05 (§WN12): all nine leanings taken, D1073–D1081.
      Step 1 built the same day (§WN13): the mingw compilers and Wine at
      devbox.json's pin, through `scripts/windows-toolchain.sh` rather than
      devbox.json, whose packages put Windows headers into every Linux
      compile and moved a native case; `bench/windows-survey/`'s probes
      (19 checks under Wine), and Boehm's `win32_threads.c` carried, with the defines configure gives
      a static mcf build; four threads keep their lists across every
      collection under Wine. Next is step 2, a Geng program that prints.*
      *Step 2 built 2026-11-05 (§WN14, D1082–D1086): `geng make
      --platform=windows` builds `app.exe`, and a corpus case prints its
      expected output under Wine. The runtime's platform code is in
      `linux/` and `windows/` beside the shared files, and so is `core`'s
      and `os`'s C (D1082). An `os` application resolves every platform's
      packages, and the build refuses another platform's (D1083). On
      Windows the stack's exhaustion is caught by a vectored handler that
      goes on below the innermost catch (D1084), the catch jumps without
      unwinding (D1085), and the loop waits on a completion port (D1086).
      Wine commits a thread's whole stack, which hid the overflow until the
      last page; the runtime's own guard page fixes that. Next is step 3,
      `geng-c-windows` over the accept corpus.*
      *Step 3 built 2026-11-05 (§WN15): `geng-c-windows` in `run.py`,
      mingw clang with UBSan trapping, run under Wine in a prefix of its
      own. 284 cases pass, two are recorded (`core-time`'s zone name,
      `let-generalized-log`'s Mono copy), `process-work` is skipped since
      Wine's 10 ms process times are coarser than its loop, and the 24
      `os` cases wait for step 4. It is in the `run` gate. Next is step 4,
      `os`'s Windows rows.*
      *Step 4 built 2026-11-05 (§WN16–§WN18, D1087–D1089): every `os` row
      has its Windows C. `Os.Path` reads Windows' syntax there (D1087);
      files, directories and children use overlapped pipes on the loop's
      port; a child on a terminal is on a pseudo console, closed when the
      child ends (D1088); `Os.Signal` is a console's control events
      (D1077). Cases whose spec is the platform's are `posix` or
      `windows`, with twins, and the twins that need a program Windows
      lacks start their own program again (D1089). Wine does not resize a
      pseudo console or hand its Ctrl-C and close to a handler, and ends a
      program on Ctrl-Break: those rows are held to a divergence record
      and are on §WN9's list for Windows itself. Next is step 5 (§WN11),
      §WN9's list run on a Windows machine, which is Gilbert's to run.*
      *Step 5's kit built 2026-11-05 (§WN19): `bench/windows-kit/build.py`
      packs the 217 accept cases `geng-c-windows` runs, `run.py` to judge
      them, and probes for each item of §WN9's list into a zip that needs
      only Python on Windows. Checked under Wine. Waiting on Gilbert's run.*
      *Step 5 run 2026-11-05 (§WN20, D1090, D1091): Gilbert's Windows 11
      machine. 211 of 217 cases passed, and the four failures were the
      cases' (Wine's `cmd`, a status's last byte, a pseudo console's
      redraws), fixed. It measured UTF-8 garbled in a console under code
      page 437, so the runtime writes a console UTF-16 (D1090), and timers
      in 15.6 ms steps, so the loop waits on a high-resolution timer
      (D1091). Next: the kit again on Windows, to measure both.*
      *Step 5 again 2026-11-06 (§WN21): D1090 shows the text as written in
      all three consoles, and D1091 brings `Time.every 1` from 16 ms gaps to
      1.7 ms. 213 of 217 cases passed. `os-signal-windows` ended at its
      first Ctrl-C, since its helper made a console after the case listened
      and Windows drops the handlers then; the helper now makes it first.
      It passed on Windows the same day, so every case passes or matches
      its record there. Step 5 is done.*
- [x] **A console's input on Windows.** D1090 writes a console UTF-16, but
      a read of a console's standard input still answers its code page's
      bytes. `ReadConsoleW`, with a surrogate pair split across reads held
      back, is the other half. A probe that reads typed text comes first
      (§WN20).
      *Built 2026-11-06 (§WN23, Dnene2): a console is read with
      `ReadConsoleW` and answered as UTF-8, a held high surrogate, Ctrl-Z
      at a line's start the end, and a read Ctrl-C interrupts restarted.
      Measured under Wine with a pseudo console; the kit's console probe
      waits for Windows' old console.*
      *On Windows 11 2026-11-06 (§WN25): the pseudo console's two typed
      rows pass, and the console probe reads `café 日本語 😀` as its UTF-8
      bytes in the old console, under code page 65001 and in Windows
      Terminal, a Ctrl-C pressed during the read restarting it.*
- [x] **A long-path manifest.** A Windows `.exe` Geng makes has no
      manifest, so a plain path over 260 characters fails (§WN20, item 7).
      A manifest with `longPathAware` and `activeCodePage` UTF-8, linked
      into every `.exe`, is the fix; the `LongPathsEnabled` setting still
      has to be on.
      *Built 2026-11-06 (§WN22, Dnene1): the Windows runtime carries the
      manifest as a resource written in assembly, with `asInvoker` too, so
      a program named like an installer does not ask for an administrator.
      Measured under Wine, and on Gilbert's Windows 11 the same day: the
      code page is UTF-8, a 366-character plain path is made and read, and
      `setup.exe` starts without an administrator.*
- [ ] **Stronger refinements** (`m4-refine-next.md`, survey 2026-11-06):
      T0 reaches 13% of 563 impossible branches and stated properties; a
      package's own measures and refinements inside records, type arguments
      and `when` (T1) reach 46%, element predicates 60%, reflection 85%.
      Arithmetic that is not linear (puritty's `row * stride`), resources
      that must be used, and facts the front end established are outside the
      ladder (RX5). RX7 lists the order the survey suggests; Gilbert to
      decide.
      *Begun 2026-11-06 (`m4-refine-t1.md`): Gilbert left the order to the
      work; Dnene12 takes T1 records first, then measures with
      constructors, contracts with `modBy`, and type arguments last (30,
      84, 116, 164 of 182 rows). Refined records are surveyed (TO2) and
      planned (TO3), and built (TO4–TO8, Dnene13–Dnene15); measures with
      constructors are surveyed (TO9) and ordered into six pieces
      (Dnene16), reaching 45 of their 86 rows; Gilbert took TO9.5's three
      syntax leanings (Dnene17); a builder's length (TO10) and
      constructors in the checker (TO11), which constructor a `Maybe` is
      (TO12) and refined payloads (TO13) are built: 31 of the 86 rows.
      A package's own measures, `@measure` (TO14), built 2026-11-08: 39
      of the 86. Recursive measures (piece 6) are next.*
- [x] **A measure's body changed is unseen by `geng package diff`**
      (`m4-refine-t1.md` TO14.1): a refinement that calls a package's own
      `@measure` is compared by its text, so a version that changes the
      measure's body changes what every such refinement means, and the
      diff says nothing. The comparison would hold the measure's two bodies
      to each other, as it holds two predicates. Waits on a package that
      publishes a measure.
      *Done 2026-11-25 (`m4-refine-wrap.md` §WR93, review-2026-11-21 R17),
      by the text: a measure's declaration written otherwise is MAJOR.*
- [ ] **A type's contracts are unseen by `geng package diff`**
      (`m4-refine-wrap.md` §WR62): it compares signatures only, so a
      constructor's contract (TO13), a record alias's invariant (TO17) and
      the elements a variant's or an alias's record's fields name (§WR32,
      §WR62) may tighten between versions and the diff says nothing. Each
      is a `Named` keyed by its path, as a signature's is, so the comparison
      would be Semver's, run over each type's contracts by its name.
      *Done 2026-11-25 for an open type's constructors' contracts (§WR93,
      review R17), by the text, as a refined alias's (D872): any change is
      MAJOR. An exposed record alias's invariant and its fields' elements
      are compared with the alias. Left: a private alias's invariant or
      elements under an exposed signature, which the documentation does not
      show.*
- [ ] **`Array.Builder.get` has no result refinement** (`m4-proof-report.md`
      PR13): `Array.get`'s, `Maybe.isJust r == (index < length && 0 <= index
      + length)`, is not provable of `Builder.get` as `actualIndex` is
      written. Its negative branch tests `len + index`, a sum, and a goal's
      cone follows a sum to its operands but never back from them (D827),
      so the test does not reach a goal about `index`. The two forms the
      checker proves move puritty's throughput counts: an `if` for `actual`,
      as `Array.get` has, costs 1.1–3.0% on twelve of thirteen inputs; a
      test of `index >= 0 - len` moves them from −0.6% to +4.8%, since
      `get` is inlined into the core's hot loops. Wanted for the sites that
      read a screen's cells, which wait on the nesting limit as well
      (PR11), so it is taken up with that: a cone that follows a sum back
      when its operands are all reached, or a form that compiles as today's.
      Since 2026-11-14 a cone follows a sum back when a fact tests it
      (`m4-refine-t1.md` TO29.2, Dnene60), which `actualIndex`'s test of
      `len + index` is; whether that proves `Builder.get`'s refinement is not
      yet tried.
- [ ] **The gates' scheduler: below 54 minutes** (Dnene24,
      `harness/README.md`, "Scheduled by what each job costs"). The
      eighteen went from 5,216 s to 3,231 s by running `run` and `optimize`
      a job per target, by learned cost, with long jobs given more workers.
      What is left, in order: (1) a quick mode that runs only the gates and
      targets a change's files reach, since the full set is 20 core-hours, a
      floor of 2,253 s on 32 CPUs whatever the order; (2) the load check,
      which let the load reach 72: find from the start column which jobs
      crowd, and count `scaling`'s capped runs (and `native`, `oracle`,
      `own`, `suites`'s) in their job; (3) `run.py --shard i/n` for a target
      that stays the longest job with 8 workers (`geng-c-gc` was 1,877 s
      with 3).
- [ ] **Gates on another machine: the placement** (Dnene28,
      `harness/README.md`, "Gates on another machine"): with gmktec7 the
      nineteen took 2,866 s where they took 3,585 s, but gmktec7 sat idle
      for 17 minutes at a `slow` factor of 1.3, now 1.1, not yet run. A job
      waiting here for a slot could be judged by when it would start here,
      not only by its chain; and a remote job that outlives an interrupted
      `gates.py` is not stopped.
- [x] **puritty's `vt` took 12 minutes to check with its invariants**
      (`m4-refine-t1.md` TO19.3, Dnene25): every `or` of a question was
      split in turn, and two of `printPoint`'s walked 13,477 Omega tests
      each to come back undecided. *Built 2026-11-09: an `or` is split only
      where the solver's values break it, the last broken first, and the
      Omega test keeps only the tightest of a bound's copies; `vt` builds
      in 7.4 s. Some counterexamples show other values.*
- [x] **A callee's predicate that read a field's record knew nothing of it,
      and a branch dropped a call inside a call** (`m4-refine-t1.md` TO19.5,
      TO19.6, Dnene26). *Built 2026-11-09: a record a predicate reads a field
      of keeps its invariant; a branch keeps the facts that reach its value
      through its own and through its value's definition.*
- [x] **puritty's scrollback counts were not bounded, and one wrapped**
      (`m4-refine-t1.md` TO19.8): `back.gone` grew without end and would
      wrap after 2^31 rows. *Built 2026-11-09, Gilbert's choice: `Back`
      counts at most 2^29 rows held and 2^29 dropped, saturating.*
- [x] **A screen out of a `Maybe` field did not keep its invariant in
      puritty** (fixed 2026-11-09, `m4-refine-t1.md` TO20.1: a constructor
      whose fields are type variables makes nothing foreign) (`m4-refine-t1.md` TO19.8): `Vt.Scroll.hiddenHist`, a `when`
      over `Maybe Screen` answering `main.hist`, was refuted with `hist =
      -1`; the same shape over a two-field `Screen`, in one module or two,
      with a builder field, is proved. `GENG_REFINE_EXPLAIN` says why
      (`m4-investigate.md` IV6): the `Just` was taken as from a module that
      cannot see `Screen`'s invariant (TO18.3's boundary), in a dependency
      package; the small programs never crossed one. puritty clamps.
- [ ] **A record chosen by a three-way `if` is not decided** (TO19.6): with
      its branches' facts carried, each field is a disjunction at each level
      and the search runs out of its 1,024 tests (`printPoint`'s insert,
      `toAlt`). A merge that keeps one choice for all of a record's fields,
      or a search that fixes a `case`'s branch once for every disjunction
      that names it, would decide it; puritty uses functions of their own.
- [ ] **An `Int` chosen by an `||` test lost its link in `decodeRun`**
      (`m4-refine-t1.md` TO19.8): `cp = if len == 0 || len > n - i then -1
      else wellFormed …`, then `w` chosen from `cp`, then `i + len` under
      `w == 1`, was refuted with `len > n - i` true, in puritty's
      `Vt.Print.decodeRun`, a loop; the same shape outside a loop is proved
      (`orTest` in a scratch program). Not reduced; puritty now tests a
      `fits` it names.
- [ ] **A sum the checker proves could be emitted without wrapping**
      (puritty `docs/vt-core.md` §VC52): `geng_prim.h` adds through
      `uint32_t`, so clang assumes nothing of a sum. Every sum unwrapped,
      unsoundly, measured the most it could give puritty: `gitlog` 948 to
      907 ms, the rest within a few ms. Measured again with
      `Bytes.spanWithin` in (2026-11-09, the least of nine runs of each
      input ten times over): `gitlog` 876 and 876 ms, `vte-scrolling` 376
      and 368, `vte-light_cells` 58 and 62, the rest within 3 ms; the
      first gain was in the ASCII scan the primitive replaced. Not built:
      it would buy at most 2% here, and a sum emitted without wrapping
      that a checker bug proved wrongly is undefined behaviour in C. A
      design if a program needs it: the checker gives the C backend the
      spans (start and end) of the sums it proved, both in the CLI's
      process, and the backend emits signed arithmetic at those alone.
- [ ] **Code generation through C depends on how clang reads it**
      (Gilbert, 2026-11-09): puritty's parse loop moved by 10% to 75% with
      edits elsewhere in it (§VC51, §VC52), and facts the compiler proves
      (no wrap, a branch never taken, a builder used once) have no
      dependable way into C. Emitting LLVM IR, or lower, would carry them
      (`nsw`, branch weights, `noalias`) and fix the layout's inputs. To
      weigh once the C's fragility costs more than a backend would.
- [x] **Profile-guided builds** (puritty `docs/vt-core.md` §VC53,
      2026-11-09): puritty's kept C compiled with clang's
      `-fprofile-instr-generate`, run over its thirteen bench inputs, and
      compiled with `-fprofile-instr-use`: every input 7% to 32% fewer
      cycles, the same output. Trained on six of the thirteen, two of the
      seven left out were slower (`vte-light_cells` +10.8%,
      `vte-scrolling_top_region` +3.8%), so the training runs are part of
      the build. Nothing in the toolchain does it: a design would name the
      training runs in the program's `geng.toml`, build, run and rebuild
      under one `geng make` option, and keep no `.profdata` in the tree,
      since it belongs to one clang. It also gives branch weights and
      layout to the C, the inputs the entry above says the C lacks;
      `llvm-profdata` is not in the devbox and was fetched from the Nix
      cache for the measurement. **Built** (`m4-profile.md` §PF12,
      Dnene31): `geng make --profile-generate` and `--profile-use=PATH`;
      the training runs are the project's, not `geng.toml`'s, since the
      program that trains is not always the one built.
- [ ] **Code inlined into one large function compiles by its neighbours**
      (puritty §VC51, §VC52): puritty's parser is one C function, and a
      change anywhere in it moved its ASCII scan by 10% to 75%, both ways.
      `Bytes.spanWithin` took the scan out (Dnene27); cell reads with
      `getProven`, fewer tests, are still slower there. Whether the inliner
      should keep a loop's callees apart, or the backend mark cold paths,
      is open.
- [ ] **A record crossing an invariant's boundary is asked even if it is only
      read** (`m4-refine-t1.md` TO18.4, Dnene23): a call of a package that
      cannot see a refined record alias, answering a record of its shape, is
      asked the invariant at the call, with nothing known, so it is refuted
      unless trivially true, even where the caller only reads its fields.
      Asking only where such a record is passed on (an argument, a field of
      a record built, a constructor's argument, a result) would let a module
      test the fields first and build its own. Gilbert, 2026-11-08: to do.
- [ ] **`Array.getProven` over an array of pages costs puritty 12 M**
      (`m4-proof-report.md` PR13): `Vt.Resize.lineStart` reading its page
      with `getProven` counts `short-10000`'s resizes 341.4 M, with
      `when Array.get … is` 329.2 M; `lineStart`'s own C is the shorter of
      the two, so the cost is elsewhere, not isolated. `getProven` over
      rows in the same resize costs nothing measured. A page holds owned
      buffers (`m4-owned-pages.md`); whether an element read without a
      `Maybe` changes what the ownership or in-place passes decide of
      `pages` after it is the question.
- [x] **The appends pass makes short lines' reflow 35% dearer**
      (puritty `vt-core.md` §VC47, survey 2026-11-08): `Resize.joinLines`
      starts each line from `[]`, and an `_u` append onto an empty left
      allocates a buffer twice the right's length and copies it, where the
      plain append answers the right. puritty's `short-10000` resizes count
      470 M with the pass and 347 M without; long lines are 15% cheaper with
      it. Options: leave it; an empty left answers the right with only an
      accumulator's own buffers given back (a mark on the buffer, a change
      to D1056's rule); `joinLines` written to make no form; or an exact
      buffer on an empty left (one line, half the cost back). Leaning: the
      exact buffer now, the mark after a survey of its own. Gilbert to
      decide; puritty's `perf.py` fails on three resize cases until then.
      *The mark surveyed 2026-11-08 (`m4-memory-proofs.md` §MP19,
      `bench/appends-b/runtime.patch`): `short-10000` at its record,
      `long-10000` +1.3%, the self-compile giving back 34.1 MB where it gave
      24.7, the native corpus passing under `GENG_GC_STRESS`; it frees a
      subset of what today's rule frees. Leaning now: the mark.*
      **Dnene19 · the mark, built 2026-11-08** (§MP20): puritty's resizes
      within their record, which is written again.
- [x] **A refined constructor passed as a value names Core's lambda
      argument** (`m4-refine-t1.md` TO13.3): `Array.map Decoder bytes` is
      refused, as it should be, but its counterexample reads `$0 = -1`, the
      name Core gives the lambda it wraps the constructor in. It should say
      the constructor's argument.
      *Done 2026-11-08: shown as the contract's name, `lead = -1`, with a
      note that the constructor is used as a function and what to write.*
- [x] **`Array.range` past 2³¹ − 1 elements answers `[]`**
      (`m4-refine-next.md` RX6): `to - from + 1` wraps. It should crash
      naming the limit, as running out of memory does.
      *Done 2026-11-06 (§RF41, Dnene5): it ends the program naming the
      limit on every backend, through a new primitive, `tr_new_or_crash`,
      and `Array.rangeChecked` answers `Nothing`.*
- [x] **Rename `moved` to `taken`?** Gilbert, 2026-11-06: `taken` was the
      first suggestion for D920's mark, and `moved` was chosen as Rust's
      word; written in code, `(taken b : Builder Line)` reads more
      naturally. Gilbert to decide; it touches the fork's parser, `core`,
      the corpus and `affine.md`.
      **Dnene18 · `moved` is renamed `taken`.** Gilbert, 2026-11-07, after
      the case for each: `taken` says what the function does to the value,
      the contract and not a mechanism Geng does not have, and Rust's word
      brought Rust's default, which is the reverse of Geng's. The errors say
      a value was taken. To be built after the visiterm → puritty rename and
      before T1's piece 4; no users, so no migration (the old word is simply
      refused, as retired syntax is).
      *Built 2026-11-07 (`m4-own.md` §OW38): both parsers read `taken`,
      `(moved b : T)` is `MOVED IS NOW TAKEN` with the form to write, and
      the errors, printed Core, `geng diff`, the docs JSON, `v7.proto`'s
      field name (the same tag), the names inside the compilers, every
      source, the guides and the site say `taken`. All nineteen gates.*
- [x] **`Bytes.Builder` is an exposed record alias** (RX6): a forged
      `count` answers bytes never written. Make it opaque, as
      `Array.Builder` is.
      *Done 2026-11-06 (§RF42): a one-constructor type over the record.
      Wrapped, it cost 7% natively for a tag nothing read, so a type's only
      constructor has no tag natively now (Dnene7).*
- [x] **puritty's `Vt.Charset.Decoder` is an exposed record alias** (RX6):
      a forged `lead` reads the EUC-KR table from its end. puritty's own
      item: make it opaque.
      *Done 2026-11-06 (§RF42): `type Decoder = Decoder Int`, and
      `Charset.pending` for the charset harness.*
- [x] **Windows zone names.** `Time.getZoneName` on Windows answers the
      offset unless `TZ` names a zone (§WN14, `accept/core-time`'s
      record). CLDR's `windowsZones` table maps
      `GetDynamicTimeZoneInformation`'s key to an IANA name. It is about 140
      rows carried in `core`'s Windows C and kept in step with CLDR. Windows'
      own ICU has the same mapping (`ucal_getTimeZoneIDForWindowsID`), but a
      static `.exe` would load it at run time, and Wine may not have it. To
      decide with step 4 or when puritty on Windows needs it.
      *Built 2026-11-06 (§WN24, Dnene3): CLDR's table, 363 rows from CLDR
      49 with IANA's current names, generated into `core` by
      `scripts/windows-zones.py`; the user's country picks the row. Under
      Wine `core-time` names the zone and its record is gone; the kit's
      `zone` probe waits for Windows.*
      *Measured on Gilbert's Windows 11 2026-11-06 (§WN25): "Central
      Standard Time" in the US is `America/Chicago`.*
- [ ] **A variable's name has no case on Windows** (`m4-windows.md` §WN16).
      `Os.Env.getEnvironmentVariables` answers a `Dict` keyed by the
      names' bytes, and Windows spells `PATH` as `Path`, so a program's
      `Dict.get "PATH"` finds nothing there. Rust's `env::var` ignores case
      on Windows, since it asks the system for one name. The choices are
      a lookup call that asks the system, keys folded to one case on
      Windows, or a note that says to fold them. To decide before puritty
      on Windows reads one.
- [x] **A Windows package's system libraries and the GUI subsystem**
      (puritty `docs/windows.md` WS15, 2026-11-09). puritty's Windows
      window calls `gdi32`, `user32` and `imm32`, which have no
      `pkg-config` module for a `[native]` table to name (D890), and has to
      be linked for the GUI subsystem (`-mwindows`), or Windows opens a
      console beside it. Geng's build has neither; its probe passes both in
      `GENG_LDFLAGS`, which reaches every program in the shell. Candidates:
      a `[native]` key for system libraries and one for the subsystem in
      an application's manifest, or a package's own `.pc` file for the
      libraries. Gilbert to choose.
      *Built 2026-11-09 (`m4-windows.md` §WN26, Dnene36, Dnene37):
      `[native]`'s `libraries` and an application's `subsystem = "gui"`.*
- [ ] **D1063: the compiler on Windows.** The self-hosted compiler,
      cross-compiled from Linux with D1062's target (clang for
      `x86_64-w64-mingw32`, tested on Windows), and from then built on
      Windows by itself; it still calls a C compiler there. The Haskell
      fork could build on Windows (GHC does) but is not the path chosen. Today's build is
      `devbox run build` over vendored working trees, and the harness
      leans on `systemd-run`, `perf` and Linux paths.
      *Not before the first release (Dgmk42, `releasing.md` §RL11): the
      first release is a Linux toolchain that cross-compiles.*
- [ ] **D1064: the dev setup on Windows.** Claude Code and the tools on
      Gilbert's Windows machine. The first question is WSL2 (the Linux
      tooling unchanged, Windows binaries tested on the host) or native
      Windows (devbox, Nix-based, needs WSL2 there as far as is known),
      and which gates must run on each.
- [ ] **D1065: the standard library in one repository.** The packages
      the fork builds from are separate checkouts today (`scripts/vendor.sh`;
      the fork's `geng.toml` `[sources]` paths), which a second machine
      has to set up again. Could wait; it gets cheaper to decide before
      D1064's setup than after.
- [ ] **D1066: a second application, before WASM and the JVM.** Gilbert,
      2026-11-04: an online collaboration site (no name yet), its server
      in Geng on the BEAM and its front end in Geng on JavaScript in the
      browser; like puritty, a large codebase meant to find what Geng
      lacks. Built on Linux, alongside the Windows work above (D1062–D1064).
      It is the first application on either of those targets, and the
      first with Geng on both ends of a connection, so code and types
      shared between server and browser. Not started; to begin as a
      survey of what the BEAM and browser targets have and lack for it.
      *The browser first, Gilbert's choice 2026-11-05: a minimal browser
      package before the app's spike, rather than a page driven from
      hand-written JavaScript. Surveyed the same day (`browser.md`): no
      `main` is accepted on `browser` (D273), stock's virtual DOM is nearly
      self-contained, its architecture stands on what D271–D278 removed.
      Seven questions in §BR5.* *Decided the same day as D1092–D1098
      (§BR7): a task `main` on `browser` (amending D273), `packages/browser`,
      `Command` with no `Sub`, stock's `VirtualDom.js` carried, a Playwright
      gate. Building from §BR6 step 1.* *Steps 1 to 3 built the same day
      (§BR8–§BR10): a browser `main`, the browser gate, `Html`,
      `Html.Attributes`, and `Html.Events` over a decoder of the live event
      (D1099), with `Browser.view` and `Browser.sandbox`; step 4 the same
      day (§BR11): `Browser.element`, `Command` and `Browser.Events`. Found:
      Geng cannot emit into a `Source`, so the package carries an extern;
      a core `Source.emit` is the question it leaves. Next, step 5:
      `WebSocket` and `Html.foreign`.* *Gilbert, the same day: fix it
      properly rather than keep the extern. Surveyed in `source-emit.md`,
      four questions in §SE3; step 5 waits for it.* *Decided as
      D1100–D1102 and built the same day (`source-emit.md` §SE5–§SE7,
      `browser.md` §BR12): `Source.emit` and `Source.deliver` in core on
      every target, the extern gone, `Command.map` built. Next, step 5.*
      *Step 5 built the same day (`browser.md` §BR13): `WebSocket` and
      `Html.foreign`. Then the app's first spike, in
      `hangil-collab/spike/beam/` (`collab-spike.md`): a model shared by
      page and server, the server in Geng but for a cowboy handler and the
      database glue, a release deployed and upgraded twice. It works; it
      leaves four items for Gilbert to register or not (§CS3).*
- [ ] **puritty's ssh client** is puritty's own item: an ssh
      implementation (written in Geng, or bound through the FFI) and the
      crypto under it. To be registered in puritty when it starts.

- [ ] **A proof about sequences: puritty's 2.x keys** (puritty
      `docs/tmux-checks.md` TK3.4). `sendBytesPlain`'s result holds
      `deliver27 out == b` for every byte sequence `b`, where `deliver27`
      models tmux 2.7's parser; to state as a refinement on the result,
      the checker needs Z3's sequences and induction over a fold. Until
      then exhaustive small cases and the real 2.7 hold it (TK3.1, TK3.3).
      **The first step, on `proofs`** (`m4-lemmas.md` §LM42, Dbee24): a
      fold counts its turns, so `sendBytesPlain`'s `Array.length r <=
      Bytes.length bytes` is proved on puritty's `proofs` branch.
      **The second** (§LM43, Dbee26): a measure may fold an array, so
      puritty's `runsOf` is proved to send exactly the bytes there are,
      `runBytes r == Bytes.length bytes`. Still to do: what `deliver27`
      gives of them in order, a fact about each element, which needs a
      theory of sequences. **The third, begun** (§LM44, Dbee28): the
      checker's own, not Z3's (Gilbert: "we have to keep it internal to
      Geng"), reads instantiated and reduced to Omega, planned in six
      steps; the solver layer of the first, `Geng.Refine.Sequence`, is
      built and tested, not yet called by the checker. The predicate's
      side (Dbee29) is proposed, for Gilbert to see.
- [ ] **A model checker for pure state machines** (puritty
      `docs/tmux-checks.md` TK4): `TmuxMode` is `event -> State -> {
      state, commands }`, and an explicit-state explorer of the real code
      against a tmux model is built in puritty first. Later, a Geng tool
      turning such a machine, through Core, into a formula for a SAT or SMT
      solver, every path at once (bounded model checking). Research, after
      the refinement work it would share a solver with.
      **The explorer is built** (puritty TK10, 2026-11-15) and found three
      ways puritty's replies fell out of step. Measured there: puritty's
      state holds builders written in place, and nothing copies one deep,
      so a search that branches cannot keep a state for each branch; each
      node is replayed from the start instead (5 × 532 states, about 50 s
      on node). A deep copy of an owned value (`Builder.copy` copies one
      level, D931), or a way to fork a state, would make branching
      searches cheap; a symbolic checker would not need either.
      **A TLA+ trial beside it** (puritty `docs/tla.md`, 2026-12-03): the
      restore files' protocol between windows' processes, written as a
      520-line spec and checked by TLC in 8 scenarios (15 s), found three
      faults, one confirmed on the real program (windows closed at once
      kept none), and checked the fixes before they were written. What it
      had that the explorer lacks: liveness under fairness ("every saved
      window is eventually restored", shown able to fail), and a kill or a
      pause of any length between any two steps at the cost of one action.
      What it costs: the spec drifts from the code, and the one fault it
      could not see was in that gap (a file the model kept apart was named
      so the code's listing took it for a window's, TL5). So a checker for
      Geng should keep the explorer's virtue, running the real step
      function, and add what TLC showed was worth having: fairness and
      eventually-properties, and a step that fails between any two effects.
      **Surveyed** (`m4-model-check.md`, 2026-12-03): 95% of the explorer's
      steps are replays a search that kept nodes would do once (236 s of
      the app suite's 332 s on node), and keeping one needs a deep copy
      `core` cannot give yet (§MK3); eventually-properties add nothing
      while scenarios end, as both sets do (§MK5); Task-chained protocols
      are best written as step functions to be explored (§MK6). Next: a
      `Vt.Term` copy, measured against a step.
      **The four steps built** (2026-12-04): `Vt.copy` and a native
      `Builder.copy`, so the explorer keeps nodes (§MK9); the search as a
      package, `Geng.Explore` (§MK10), written around an ownership-checker
      imprecision now in the register; `Ssh.Transfer` explored, two faults
      found and fixed (§MK11); and puritty's `Restore` as a step machine,
      explored in the TLA+ model's scenarios with kills, at no measured cost
      to the program (§MK12). Left: eventually-properties (§MK5), and a
      symbolic checker.
      **Both surveyed** (2026-12-04, §MK13–§MK15). `Restore`'s wait
      modeled as the code has it breaks `LastCloseKeeps`. A window that
      gives up its turn forgets its tabs, so windows closed at once keep
      none (puritty RV7). Modeled as a loop, a fair-cycle search over the
      kept graph shows that the give-up is what lets every window exit when
      a turn's holder hangs. It costs 13% on the search, and ≤1.1 s per
      graph of up to 197,000 states. Symbolic: a machine's own invariant
      already goes on its constructors and is proved for every value
      (§MK14); whole-system proofs wait for T2. Recommended next:
      obligations and fairness in `Geng.Explore` (§MK13.4).
      **Built** (2026-12-04, §MK16): `Geng.Explore.eventually` (0.2.0),
      what is owed held to come under weak and strong fairness (Tarjan,
      Emerson-Lei), reported as a lasso; puritty's `RestoreExplorer` waits
      three ways and holds every window's exit with a holder hung; RV7
      built (a window that gives up its turn keeps its tabs), checked on
      the real program; `FakeTmux` keeps paused panes and none may be left
      paused; `RestoreMachine`'s tries refined. Left: a state-based key for
      the tmux explorer, before any loop there (puritty TK18).
      **Tools for TLA+ models surveyed** (2026-12-09, §MK19).
      - `Restore.tla` had already drifted: RV7 went into the code only.
      - Trace validation (the real machine's walks, observed through the
        files, checked by TLC against the spec) found that drift. It also
        found an atomic step the spec assumes and the code doesn't.
        With that step split, it accepts all 211 model-scenario walks.
        Two mutants are rejected even in scenarios where every
        property holds.
      - A transitions report read from Core names 6 transitions that
        neither checker covers, all I/O failures or id collisions.
      - A vocabulary generated from types, and the AST as JSON, are not
        worth building.
      - The Saloon's `Room` explored: a round left waiting after every
        engineer leaves and a voter rejoins (`Room.join` never settles),
        found in 2.8 s; every other rule holds over 189,585 states.
      Recommended: trace validation in puritty's `harness/tla/run.sh`; a
      Core machine report as a diff against an explorer's coverage. The
      Saloon fix is Gilbert's to decide.
      **Built from it, and a report tried on LLMs** (2026-12-09, §MK20).
      - Trace validation in puritty's `harness/tla/run.sh` (TL13); the
        Saloon's `join` settles and its room explorer is a test; puritty's
        explorer injects faults (TL14), which found a forget race, fixed.
      - A machine report over Core, given to agents with the source, did
        not change their scores on `RestoreMachine` (Sonnet and Haiku at
        or near 12/12 and 20/20 either way). Dgmk59: it stays a
        prototype in `harness/machine-report/`. The test still to run is
        keeping a spec through a change, with the report's diff; run the
        same day (§MK20.5): five changes, eight runs, no difference
        (Sonnet 8/6 vs 8/8 of 8, Haiku 8/8 either way). Dgmk59 stands.
      - Left for puritty after TL14, all three since done:
        `notForgotten` answers `NotForgotten`, and a read that fails is
        passed over (TL15); `fresh` closes and removes its `.lock.new`
        when `TryLock` errors, held by the explorer's
        `FreshLeavesNothing` (TL16, puritty fc0deb2).
      **Deterministic simulation of `Task` programs surveyed**
      (2026-12-09, `m4-simulation.md`): on JavaScript the scheduler is
      already deterministic, and only the externs' callbacks are not; a
      prototype that simulates `sleep` and `write` (`harness/simulation/`)
      replays any seed and finds a lost update that exact timers hide.
      Concuerror runs on Geng's BEAM output once it has debug info
      (§SM8): it finds the room-limit race in the Saloon's old code on its
      first interleaving, and the fix holds over 7,096 within a delay
      bound of 4 (22 s). Dgmk60: Geng's simulator targets JavaScript
      first, and the BEAM uses Concuerror; Dgmk61: seeds and every path,
      the second bounded. Next: the simulator's design document.
      - [x] `Beam.Registry.count` counts processes that have ended until
        the registry handles their `DOWN` (§SM8); `whereis` does not.
        Built: one `select`, each pid checked (§SM10).
      - [x] `geng make` builds the BEAM without debug info; Concuerror
        needs a flag for it (Dgmk60). Built: `--debug-info` (Dgmk62).
      Every path by replay costs 0.04 to 0.2 ms a run in one node process
      (§SM11); the JavaScript simulator is designed in §SM12: a
      `--simulate` build from `src/Ext/Sim/`, one engine, `core`'s 12
      first, `geng simulate` with bounded search, seeds and replay.
      Gilbert agreed its names (Dgmk63). Built: `geng make --simulate`,
      the engine, `core`'s simulations and the refusals (§SM13; the
      `geng-hs-sim` target, 397 pass, and `harness/simulation/check.sh`).
      `geng simulate` and `geng/simulation` built (§SM14): bounded
      search, then seeds, replay, and crash, stall and endless runs as
      failures. node's file system simulated (§SM15), answering as node does
      on 46 steps; a simulation missing a function is refused at build
      time. Child processes through stand-ins a simulation gives (§SM16,
      Dgmk64). Streams as the engine's own (§SM17), and node's handles,
      links, file streams and piped children (§SM18): core-stream,
      node-filesystem and node-filehandle-metadata pass simulated. A real
      program (§SM19): the compiler's front end builds simulated, and its
      package resolution passes three simulations, one on every path; a
      directory's listing order is now a choice. A stand-in can be a task
      that writes the simulated file system (§SM20, Dgmk65): git's clone,
      and two builds racing to place one, which the search reaches.
      Faults within a budget each simulation sets (§SM21, Dgmk66): a
      failed writeFile leaves the file empty, as node's does, and one
      fault left the front end's `geng.lock` empty, which stopped every
      later build. The lock and the manifest are now written whole
      (`Terminal.WriteWhole`). The backend as a stand-in surveyed
      (§SM22): every build is a held run, the stage is about 1 MB of
      real Core. Gilbert's answers built (§SM23, Dgmk67): stand-ins that
      talk and see the child's environment, `Simulation.withFiles`,
      `hostFiles`, `withEnvironment`, `noMoreFaults`, the worker's
      requests served in-process on a runner thread with its 1 GiB stack,
      and `geng make` from its command line with a recording of the real
      backend, a build and a refusal, about 3.5 s a run. BEAM and native
      builds with erlc, escript and clang replayed, and a refused BEAM
      build keeping the last good one (§SM24); erlc is not deterministic
      on geng_rt.erl (erlang/otp#11748, closed). `geng help simulation`
      and the website's guide, whose example check.sh runs (§SM25);
      recordings no longer change with the front end's build. **The track
      is finished (2026-12-10, §SM26).** HTTP, watching, ownership,
      partial-order reduction, partial writes and BEAM faults are left
      until a program needs them. §SM26 says what would reopen each.
      **The Saloon's server modelled in TLA+** (2026-12-09, §MK21): two
      creates pass the room limit; a room nobody joins, or one restarted
      after a crash, never ends; every ended room stays in its
      supervisor. All three fixed in the Saloon, and the four properties
      hold over 433,297 states (Saloon `server/tla/run.sh`, 32 s). The
      model is not checked against the code as it changes.

- [ ] **Wrapping arithmetic, bit operations and other integer types in
      the checker** (`m4-refine-wrap.md`, Dgmk5, 2026-11-15): remainders by
      a literal in code and predicates, `==` on records, equal calls known
      equal, small top-level functions walked at each call, the report as
      JSON, `@candidate` refinements, `Bitwise` by a constant,
      `Bitwise.popCount`, the other integer types, and a scaling bench;
      then surveys of element refinements, bit operations between values
      (shared with the model checker above), a type wider than 64 bits and
      a step loop updating an array in place. The probe is run (§WR1);
      pieces 1 to 10 are built (§WR4 to §WR16, Dgmk6 to Dgmk16), and the
      checker runs on the CLI's worker (§WR17, Dgmk17), and a chain of
      conditional names is no longer cubic (§WR18, Dgmk18), and a step
      of 300 fields and 3,000 names checks natively in 6.1 s (§WR19,
      Dgmk19), and `Bitwise` is read at every integer type (§WR20,
      Dgmk20), and bit operations between values are surveyed (§WR21)
      and go to a SAT solver in Geng (Dgmk21), whose prototype is fast
      enough (§WR22), built as `packages/sat` (§WR23), and the
      bit-blaster built, every goal answered right (§WR25), and a
      question of bit operations between values the Omega test does not
      prove answered by it, its refutations' values ones the program can
      have and the oracle holding it as bit vectors (§WR26, Dgmk23), and
      a predicate may say it, `popCount` among it (§WR27, Dgmk24), and
      refinements on an array's elements surveyed (§WR28: 11 tables of
      indexes read through defaults, the probe's 15 goals refused, ten of
      `Array`'s functions with no length), lengths first and elements by a
      table chosen (Dgmk25), every array `core` builds saying how long
      it is (§WR29), and an array's elements refined at a signature's
      arguments and result, read and owed by a table of `core`'s functions
      (§WR30, Dgmk26), and the elements `map`, `indexedMap` and
      `initialize`'s callback makes, the callback walked again for each
      element read or owed (§WR31, Dgmk27), and a record alias's fields'
      elements, owed where a record is built or updated and known wherever
      one is met (§WR32, Dgmk28), and a `Maybe`'s payload, its element,
      refined where an array's element may be, which ends Dgmk25 (§WR33,
      Dgmk29), and a fixed-width unsigned type wider than 64 bits surveyed
      (§WR34: each platform's own integer 2 to 241 times as fast as an
      `Array UInt8` on node and the BEAM, and read as one integer every
      goal answered), and a `core` `BigInt` chosen, each platform's own
      integer (Dgmk30), its type, sixteen primitives and `BigInt` and
      `BigDecimal` modules built and `gren-bignum` left, every operation at
      most 160 ns to 512 bits on every target (§WR35), and the checker
      reading it, a type with no range and its module's functions exact
      (§WR36), and `^` between two literals in a predicate, folded where
      it is read (§WR37, Dgmk31), which ends Dgmk30, and `2 ^ k` with `k`
      a value, code's `pow` known by its facts, a `BigInt`'s shifts, mask
      and fit by a value width through it (§WR38, Dgmk32), and a step loop
      updating a large array surveyed (§WR39: an owned builder in place at
      every size, 7 to 21 ns a step natively and on node where `Array.set`
      copies, the checker's goals the same over either), which ends §WR3's
      surveys; Dgmk33 taken (a step loop's memory is an owned builder),
      and `Array.set` in a loop's body measured on puritty's `vt`, 2 to 5
      times as fast in place where a loop sets each cell of a row
      (§WR39.7), and a loop's own `Array.set`, `update` and `get` written
      through the transient (§WR40, Dgmk34). Quad's `accwalk` no longer
      names a set the pass writes in place (§WR41). An element a callback
      of `core`'s is handed is known as one of its array's, and a `let`'s
      constant is read as a top-level one is (§WR42, Dgmk33). A function's
      own callback promised only its container's elements, `(x : a where
      Array.member x items)`, asked where called and known in a caller's
      lambda (§WR47, Dgmk36), which §WR42 left. Left by §WR47, both built: an
      element of `reverse`'s or `keepIf`'s array as one of the original's
      (§WR51), and a value one of a container's by equality (§WR58).
      A function passed by its name, or partially applied, where `core`
      hands its callback elements is the lambda that calls it (§WR48,
      Dgmk37), which §WR42 and §WR47 left. Left by §WR48: a name handed
      to a package's own function taking a callback with nothing refined,
      stored, or returned (D829).
      `Set`'s elements and `Dict`'s keys and values
      refined, known where read and handed to `core`'s callbacks, and
      owed where made (§WR46, Dgmk35). A name a pop left read by `get` before
      the push, through the transient (§WR44), which §WR40 left. Code's `b ^ k` owes its type's range (§WR45). Left by §WR38: a
      floored quotient by a value divisor (`shiftRightBy k`), built in
      §WR63; a join's `2 ^ (2 * k)`, a product bounded by a product, left. `BigInt`'s exact functions in a predicate (§WR43).
      Left by §WR43, built in §WR52: `BigInt.abs`, `min` and `max` in a
      predicate, the comparison split on the choice. Left by §WR36, built in §WR55: its divisions'
      `Maybe`s, a square known to be at least 0 at every type. Left by §WR33: a custom type's
      arguments; `withDefault` of a `Maybe` a callback made and
      `String.firstIndexOf`'s index are built (§WR53), and `Result`'s `Ok`
      (§WR54). Left by §WR32, all built: a signature's record's fields'
      elements (§WR61, Dgmk40), a variant's record's (§WR62), and an
      element written as a refined alias (§WR60). Left by §WR31, all
      built: `update`'s, `mapAndKeepJust`'s and `mapAndFlatten`'s elements
      (§WR51), a join's callbacks (§WR56) and `Dict.update`'s values
      (§WR57). Left by §WR21, built in §WR59:
      a call inside a remainder is bracketed, and a refutation whose model
      gives a call other than `Bitwise`'s a value says the value may be
      impossible (§WR26 settles `Bitwise`'s; `pow`'s are computed).
      Left by §WR19, built in §WR49 (Dgmk38): a cone grown by a worklist
      from an index of its facts, shared by a conjunction's conjuncts, and a
      branch's definitions found by key; `layers` at 1,000 fields 30.9 s to
      19.0 s natively. Left by §WR49, built in §WR50 (Dgmk39): each sum's
      obligation indexed every fact in scope again (36% at `layers`
      1,000); the facts the walk learns are indexed as it learns them, and
      `layers` at 1,000 fields is 12.2 s natively, growing linearly.
- [x] **A record of 20 fields or more is copied into a slow object on
      JavaScript** (found 2026-11-16, `m4-refine-wrap.md` §WR23.3):
      `_Record_update` copied with `for … in` into `{}`, by a computed
      key, and V8 keeps such an object as a dictionary from its 20th field
      (4 in the object and 15 in its store, past the 12 a computed key may
      fill), 1.21 µs a copy at 20 fields and 1.69 µs at 33 against 0.21 µs
      at 16; first written here as "17 or more". **Done** (§WR24,
      Dgmk22): an update is `{ ...r, f: v }` where it is written, 20 ns
      against 313 over eight shapes, and §WR23.3's first solver, 33 fields
      copied at every step, 8,113 ms to 457 on `clearLowest`.
- [x] **A fold copy of a `let`'s function typed in its own row variables
      read a record's fields at the wrong offsets natively** (found
      2026-11-20, `m4-refine-wrap.md` §WR49.2): `Core.Pass.FoldSpec` matched
      a `let`'s function to its use's type, which inside another generic
      `let` still carried the function's rows, so a function it captured was
      typed in them; Mono closed the row to the fields written and laid the
      records out by it. The refinement checker's native driver refuted
      goals the CLI proves. **Fixed**: matched to the callee's parameter at
      the call, rows included; `corpus/accept/fold-captured-row`.
- [ ] **An update made in place is a call that loops over an object**
      (found 2026-11-16, `m4-refine-wrap.md` §WR24): `_Record_assign(r,
      { f: v })` builds the object of fields and writes them by a computed
      key, 17.7 ns an update against 4.6 for `(r.f = v, r)` written where
      it is. Written there, every value must still be read before the
      first field is written, and the base evaluated once. `Geng.Sat`,
      all in place, did not move with §WR24, so it is not its cost; left
      until something measures it.
- [x] **The refinement checker runs on node's own stack** (found
      2026-11-16, `m4-refine-wrap.md` §WR16): `Terminal.Refine` read the
      staged Core and checked it on the CLI's main thread, so a step of
      some hundreds of bindings, a `let` that deep, was refused with
      `CANNOT CHECK REFINEMENTS` (`StackExhausted`) or ended the CLI on a
      JavaScript `RangeError` in `Geng.Core.Wire`. **Done** (§WR17,
      Dgmk17): the check runs on `Terminal.BackendWorker`'s 1 GiB stack
      and answers its goals as the report's JSON; `corpus/refine/deep-let`
      (1,000 names, refused from 600 before) holds it.
- [x] **A chain of names, each an `if` of the one before, costs the
      solver N^3** (found 2026-11-16, `m4-refine-wrap.md` §WR17):
      `n<i> = if held then n<i-1> else x` over 160 names is 65 s through
      the CLI, 17 s natively, and 400 names did not build in 600 s. The
      Omega tests grow linearly (two case splits of 2N), and each test
      eliminates over the whole chain. Substituting a name defined by an
      equality before the Omega test, or splitting on a condition once
      rather than once for each name that reads it, would each answer it.
      **Done** (§WR18, Dgmk18): what a split settles is settled in every
      `or` before the next test (three tests a question), and the Omega
      test normalises and chooses in one pass a step; 1,000 names check in
      1.7 s natively, 6.5 s through the CLI; `corpus/refine/chain-let`.
- [x] **A case on a value just built, on the BEAM** (found 2026-11-15,
      by §WR12's unit tests under `suites.py`'s `refine-beam`): `m /= Just
      (BigInt.fromInt v)` left a fallback `erlc` proves never matches.
      *Fixed 2026-11-15 in the Core inliner, for every backend
      (`m4-refine-wrap.md` §WR13, Dgmk13,
      `accept/case-of-known-constructor-field`).*

- [x] **The largest hand-written sources split for maintainability**
      (Gilbert, 2026-11-20, from a census of every `.geng` file here and in
      the vendored packages: median 44 lines, 99th percentile 1,861). Four
      split, each a move of whole definitions, every one checked to appear
      verbatim exactly once afterwards (`scripts/split/`):
      `packages/refine`'s `Check.geng` (14,346 lines) into `Check` (the
      entry points) and `Check.Types`, `Terms`, `Elements`, `Cases`,
      `Calls`, `Goals`, `Loops`, `Results` and `Walk` (the definitions that
      call one another, 3,400 lines), with the goal types the compiler
      reads in an exposed `Geng.Refine.Goal`; `packages/c-backend`'s
      `Low.geng` (5,949) into `Geng.C.Low` (the IR's types) and
      `Low.Names`, `Reading`, `Calls`, `Size`, `Trampoline`, `Libraries`
      and `Lower`; `packages/own`'s `Check.geng` (4,657) into `Check` and
      `Check.Types`, `Affine`, `Uses`, `Walk` and `Module`, with the record
      it writes in an exposed `Geng.Own.Record`; and the fork's
      `parseUserArgs` (994 lines in one function) into a dispatch of 353
      lines and a function for each large command (`commandMake`,
      `commandRun`, `commandTest`, …), its helpers top-level functions of
      the context. A module may not import one that imports it, so each
      split follows the definitions' dependencies: what calls back into the
      walk stays with it. Left as they were: the formatter's
      `MakeRenderBox` and `Comments`, and the files of 2,900 to 3,600 lines
      (`Print`, `Wire`, `Emit`, `Crypto`, `Toml.Edit`).

- [ ] **A refutation shows a record's `Bool` field as a number**
      (§WR64): `lagging-copy`'s `nextCopyWrong` is refuted "with
      `m.pending = 1`", where a reader expects `True`.
- [ ] **A loop nothing calls reads as proved** (found 2026-11-20, writing
      the home page's binary search): a recursive function that is not
      exposed and has no caller has its parameters' invariant inferred over
      no entries, which leaves every candidate, contradictory ones among
      them (`low == high && low > high`), so every goal in its body is
      proved, an overflow included. That is sound, since the body never
      runs, but the report should say the loop is never called rather than
      that its goals hold.

- [ ] **A file read as a stream of fixed-size records** (Gilbert,
      2026-11-20; `m4-file-records.md`): replaying a large recorded input
      log without loading it all. Surveyed: a loop over `Os.File.read`
      already folds 1.6 GB of 16-byte records in 24 MB natively at about
      2.8 GB/s, so the runtime is not in the way; what a program lacks is
      the loop, with the record that straddles two pieces. An API is
      proposed (`Os.File.foldRecords`, `Bytes.foldRecords`) and **not
      built**: Gilbert wants it settled against the real program that
      needs it (§FR4's questions).

- [x] **A goal decided alone is undecided in a larger problem** (found
      2026-11-21, bringing puritty's work from nene onto this checker):
      `Vt.Jpeg.transformed`'s `64 * blockIndex`, with `blockIndex` clamped
      to 6,250,000, is "could not decide" under `geng checks`, while the same
      lines alone are proved by `make` and by `checks`; the block index is
      an element of `Array.range 0 (bpl * f.mcusY * c.v - 1)`, whose end is
      a product, and the cone that reaches it loses the proof.
      `Vt.Parse.printUnicode`'s fallback at line 379 is undecided the same
      way, where nene's checker (before §WR2) decided it. Since §WR7 a cone
      follows a call's arguments; puritty's bounds (its 2026-11-21 commits)
      stand in for what this item should give back. **Done 2026-11-21
      (`m4-refine-wrap.md` §WR65):** a question past the search's budget is
      asked again of the facts nearest its goal; a counterexample through
      products is made exact by holding a factor of each; a product of
      products is bounded from the inner one's. Puritty's checks list has
      nothing open.
- [ ] **A sum beside a goal owes its range though the proof does not use
      it** (2026-11-21): since §WR7 a goal's problem reaches the sums and
      products in a call's arguments beside the value it is about, and each
      one reached owes its range. Built against nene's toolchain, puritty
      owed none of its 26 such in `vt`; Gilbert chose to bound them in
      puritty rather than narrow the rule. Left as the rule stands: a sum
      the cone reaches owes, whether or not the proof needs its value.
- [x] **A recursion that never answers can promise any fact**
      (`m4-lemmas.md` §LM4, found 2026-12-23): `claimPing n = claimPong n`
      and `claimPong n = claimPing n`, each `(n : Int) -> (r : {} where 0
      <= n && n < 3)`, are proved by each other's promise; a checked build
      accepts `Array.getProven 1000000` of a three-element array after
      `proof = claimPing x`, the backend drops the unused pure call, and
      node prints `0`. The checker has no termination check, and reads a
      self-recursive function as a loop only for some predicates.
      §LM6 item 1 has the two fixes. Closed on the branch `proofs` by the
      termination check (§LM8, §LM10, §LM12, Dbee9): both calls are refused,
      `RECURSION MAY NOT END`, nothing going down on the way round, and so
      is the same pair inside a `let`. Not on `main` until Gilbert ports it
      (Dbee2).
- [x] **A sum in one branch said something of every value**
      (`m4-lemmas.md` §LM53, found 2026-12-29 by nene's `fuzz`): `atLeast a =
      5 + (if a < 0 then a + 2147483642 else 0)` was proved to be at least
      `a`. Closed by Dgmk147. **Geng 0.1.0 and 0.1.1 have it**, and 0.1's
      branch has not been changed. The seed that found it (20261229) had two
      more programs of the kind; run again on the merge with `jvm`, its 627
      programs prove nothing false.
- [x] **A termination line proved under an inferred invariant its path
      contradicts** (`m4-lemmas.md` §LM13, found 2026-12-23 on `proofs`):
      McCarthy's 91 function, unattributed, is read as a loop with `n > 100`
      inferred, and its two termination lines say `n goes down: proved` at
      a call of `n + 11`, vacuously, on a path where `n <= 100`. The build is
      refused for the invariant, which the outer call cannot keep, so nothing
      unsound passes. The line should say what it was proved under, or the
      termination question should not be asked under an inferred invariant
      the same build refutes. Closed on `proofs` by §LM14 (Dbee14): a loop
      nothing calls from outside gets no inferred invariant, so the
      unattributed function is refused, `RECURSION MAY NOT END`. Called only
      with 200, it keeps `n > 100`, and its lines say `never reached` and are
      not refuted.
- [ ] **`Set`'s and `Dict`'s contracts trust every `Ord`** (`m4-lemmas.md`
      §LM15, Dbee15, on `proofs`): `Set.set`, `Set.remove`, `Dict.set` and
      `Dict.remove` are `@trusted` to say what they do to `member` and
      `count`. That holds only when `compare` is a total order, as it is
      for every instance `core` writes. A hand-written `instance Ord` that
      breaks the laws makes them false, and the checker proves what follows.
      Asking each instance for its laws waits for `@lemma`. *§LM27: no
      program can write an instance today, and the standard library's 17
      are total orders, so it holds. When instances open to programs, a
      written `Ord` withholds the callee's promise (Dbee23).*
- [x] **A container's member and its count are not tied**
      (`m4-lemmas.md` §LM15): a counterexample can give `Dict.count d = 0`
      with `k` a member of `d`. Nothing says a member makes a count of at
      least 1, nor that no value is a member of an empty one. A lemma for
      `@lemma`. The first half is said, when asked, by §LM21's
      `Set.memberCounts` and `Dict.memberCounts`; the second, closed on
      `proofs` by §LM26, by `Set.emptyHasNoMember` and
      `Dict.emptyHasNoMember`.
- [x] **Three faults in how a refused goal is shown** (`m4-lemmas.md`
      §LM15):
      - a counterexample names a `Dict`'s keys `v2#keys`, where it should
        say `Dict.member k d`;
      - a fact line wrapped at the width breaks inside a word (`Dict.co` /
        `unt d`);
      - the canonicalizer's last case, `NOT CORE'S IN A REFINEMENT`, names
        any call it cannot read `?`.

      Closed on `proofs` by §LM16, which also gave a measure called through
      a prefix no import gives an error of its own.
- [x] **A measure's unfolding owes its arithmetic at the caller, shown
      oddly** (`m4-lemmas.md` §LM20): `useIt` calling `twice k` with no
      lemma has the line `Main.useIt 13:9 the sum 2 + twice ((k - 1))
      stays within Int: refuted`. Owing it is sound. The line names the
      caller at a span in `twice`'s body, and the argument is in two pairs
      of parentheses. Closed on `proofs` by §LM22: the line is at
      the call, `in twice k unfolded`, and the argument in one pair.
- [x] **A refused goal at a measure's call names places in its body**
      (`m4-lemmas.md` §LM22): what it knows reads `the case at 37:5` and
      `the test on line 37`, the measure's `if`. Closed on `proofs` by
      §LM31: a case in the body is named by the call, `the case on line 37
      in twice (k - 1) unfolded`, its facts are from the measure's
      definition, and a counterexample leaves it out.
- [x] **A measure unfolded at a written value walks the arms it cannot
      take** (`m4-lemmas.md` §LM31): `countBelow k` of a `Nil` the program
      wrote names `the constructor at 146:67.Cons.0.head`, from the `Cons`
      arm. Closed on `proofs` by §LM32: in an unfolding, an arm of
      another constructor is not walked.
- [x] **The standard library's axioms** (`m4-lemmas.md` §LM20, Dbee18):
      `Set.memberCounts` and `Dict.memberCounts` as `@lemma @trusted`.
      Closed on `proofs` by §LM21.
- [x] **A product of sums is not expanded** (`m4-lemmas.md` §LM19):
      `sumToFormula`, `2 * sumTo n == n * (n + 1)`, is undecided in
      `corpus/refine/recursive-measures`, since its hypothesis holds
      `(n - 1) * (n - 1)` and the checker cannot relate that to `n * n`.
      Expanding a product whose factors are sums into products of atoms is
      what it needs. Closed on `proofs` by §LM25: a code sum's product, and
      a product with a factor the hypotheses fix (Dbee21).
- [x] **The simulation gate's BEAM and native recordings are stale**
      (`m4-lemmas.md` §LM12, §LM38): `hello-beam`, `refused-beam` and
      `hello-native` hold `std/core`'s sources as `proofs` had them before
      §LM12. `hello` and `refused` are recorded again (§LM38); these need
      `erlc`, `escript` and `clang`, a machine with devbox's toolchain.
      Closed on `proofs` by §LM40: devbox in WSL, `check.sh` 74/74.
- [x] **A product of three values is not multiplied out** (`m4-lemmas.md`
      §LM25): a sum of cubes needs `n * n * n`. Closed on `proofs` by
      §LM37: up to four values, one atom however grouped, Nicomachus's
      theorem proved in `refine/product-degrees`.
- [x] **A counterexample shows two atoms with the same text**
      (`m4-lemmas.md` §LM25): `sumTo (n - 1) = 0` twice, for the sum code
      computed and the predicate's `n - 1`. Closed on `proofs` by §LM36:
      equal by `callLemmas`, shown once.
- [x] **A function with no result refinement owes no sum's range**
      (`m4-lemmas.md` §LM37): `n * n` with `n` up to 100000 in a function
      answering a plain `Int` gives no line. Not a defect: D800, an
      obligation is raised only where a refinement depends on the value,
      and `geng help refinements` says so ("Arithmetic that feeds no
      refinement wraps").
- [x] **The oracle gate was not run on §LM25** (`m4-lemmas.md` §LM25):
      Beelink1's devbox has no `z3`; `fixedFactors` adds solver questions.
      Closed: run with Z3 5.5.0 from the `z3-solver` wheel, 131/131, after
      `oracle.py` built `refine/trusted` with its own `std`.
- [x] **A recursive measure of a custom type, or answering a `Bool`**
      (`m4-lemmas.md` §LM19, Dbee16): only a measure of one `Int` answering
      an `Int` could call itself. Closed on `proofs` by §LM23.
- [x] **A recursive measure of several arguments** (`m4-lemmas.md` §LM19,
      §LM23): a measure takes one argument. Closed on `proofs` by §LM24.
- [x] **An `if` inside a measure's `when` arm** (`m4-lemmas.md` §LM24):
      `drop n xs`, which tests `n` in its `Cons` arm, is not a measure.
      Closed on `proofs` by §LM28: an arm, and an `Int` measure's `if`,
      may be an `if` of terms, `refine/measure-arms`.
- [x] **A code call of a recursive measure stops at a known argument**
      (`m4-lemmas.md` §LM28): `countBelow k` of a written list, with
      `k == 3` known, is unfolded one level, where `countBelow 3` is read
      to its end. `reentered` asks a constant, not a known value. Closed
      on `proofs` by §LM30: an `Int` beside a known constructor unfolds
      again (`unfoldsAgain`).
- [x] **Another module's measure takes one argument in a predicate**
      (`m4-lemmas.md` §LM24): its own module may give it several. Closed
      on `proofs` by §LM29: qualified or exposed, typed from its
      annotation, `refine/foreign-measures`.
- [x] **A payload's field is shown by the checker's path**
      (`m4-lemmas.md` §LM23): `length xs.Cons.0.rest`, where the
      pattern's `rest` would read better. Closed on `proofs` by §LM33: a
      part a program's pattern binds is shown by the binder's name. A
      predicate's unfolding binds none, so its parts keep their paths.
- [x] **A value the program wrote is shown by its place**
      (`m4-lemmas.md` §LM24): `countBelow k the constructor at 146:67`,
      where the program wrote `Nil`. Closed on `proofs` by §LM34: shown as
      written, `(Cons { head = 5, rest = Nil })`, up to 48 characters.
- [x] **A `Result`'s recovered value is shown by the checker's own name**
      (`m4-lemmas.md` §LM16): `member x v6#recovered` in
      `corpus/refine/element-rows`' errors, as a `Dict`'s keys were before
      §LM16. Closed on `proofs` by §LM35: `the callback's answer at
      121:48`.
- [ ] **Two checks fail on Beelink1's WSL under load** (`m4-lemmas.md`
      §LM42): `core-integration`'s million 10 ms sleeps must end in 2.4 s,
      and took 3.9 s with other suites beside it. The simulation gate's
      `each way a run ends` has a 6-second search budget, and covered 473
      of its 729 paths with two refine runs beside it. Each passes alone.
      A bound that scales with the machine, or a count of paths rather than
      seconds, would hold anywhere.
- [ ] **Two `resolve` cases wrap their path where the recording machine
      did** (`m4-lemmas.md` §LM42): `package-name-mismatch` and
      `workspace-unversioned` fail in WSL on Beelink1. The report is
      wrapped at 80 columns with the real work path in it, and `{WORK}` is
      put in after, so a path of another length breaks the title line at
      another column. Putting `{WORK}` in before wrapping, or the
      harness's work under a path of fixed length, would hold on every
      machine.

- [ ] **The refinement checker on one very large function**
      (`m4-refine-wrap.md` Dnene66): a generated program of about 6,300
      lines, one step function, ran over 40 minutes without an answer, and
      after Dnene66 ran its checking thread out of JavaScript heap at 33
      minutes. Sampled, the time is in taking the atoms of very deep
      formulas, a value a nested `if` merges defined over its branches'
      conditions; Dnene66 stopped recomputing a definition's atoms for each
      question, which cut that work to under a third, and the walk's own
      taking of them once each is what is left. The formulas' size is the
      question: a merged value's definition holding its branches'
      conditions by reference, an atom of their own, rather than written
      out. Until then such a program checks as smaller functions.
- [ ] **A memo of the refinement checker's questions** (`m4-refine-wrap.md`
      §WR73, Dnene70, review-2026-11-21 RP5): 39.8% of puritty's 26,692
      questions are exact repeats, but they are the cheap ones: at most
      4.6 s of a 76 s build, 1.2 s of the Omega test's 11.5 s and 3.4 s of
      the bit-blaster's 13.3 s. Not built. The design is a dictionary in
      `State` from a question's text to its verdict and tests, with a blasted
      question keyed apart. Revisit when a build's repeats cost more.
- [ ] **Interning the refinement checker's atoms** (`m4-refine-wrap.md`
      §WR89, Dnene72, review-2026-11-21 §8.1): a structural key to an id,
      the parts in a side table. Its correctness reasons are met (§WR69,
      §WR72, §WR75); what is left is speed. On puritty, comparing atoms as
      `Dict` keys is about 4 s and reading their parts 0.75 s of a 68 s
      build; names are 12 characters at the median and 5,109 at most. Not
      built. Revisit when a build's names are longer or that share grows.
- [x] **The JavaScript backend's string comparison tests for surrogates at
      each call**
      (`m4-refine-wrap.md` §WR74, review-2026-11-21 RP6): the fork's
      `_Str_cmp` (`Generate/CoreJS/Prim.hs`) runs a regular expression
      over both strings for surrogates before it compares them, and that
      was 2.3 s of self time in the refinement worker on puritty, of
      48.8 s, through every `Dict` with `String` keys. A comparison that
      walks code units and looks for a surrogate only where the strings
      first differ gives the same order (D8's code point order). Not
      changed; measure it on the gates' programs before changing it.
      *Measured and kept 2026-11-26*: one candidate per node process, 900
      keys compared all against all, best of seven. In ns per comparison,
      for long shared prefixes, `word_count` keys and atom-like keys:
      - the regex guard that ships: 21.4, 18.3, 18.5;
      - the register's suggestion, a scan to the first difference: 85.2,
        9.5, 16.5;
      - a hybrid scanning 16 units and guarding past them: 63.5, 9.5, 13.5,
        its order right on 400,000 fuzzed pairs.
      On the checker's atom-like keys the hybrid would save about a quarter
      of the 2.3 s, some 0.6 s of 48.8 s, and it costs three times the
      guard on long prefixes, so the guard stays. `bench/js_string_cmp.js`
      measured the same in one process in September, and
      `bench/js_string_cmp_isolated.js` is this run.
- [ ] **Loop inference drops a candidate for a sum it does not need**
      (`m4-refine-wrap.md` §WR98): a candidate is kept only when every sum
      in its proof's cone stays within `Int` (D848), and the cone holds
      every fact connected to it, needed or not. Since §WR98 a record read
      out of an array a callback made brings the callback's arithmetic in,
      and puritty's `Vt.Jpeg.frameOf` infers `True` where it inferred
      `0 < acc`. Asking again without the sum kept the candidate, but the
      final walk re-asks a kept invariant under its whole cone (`Walk.Call`'s
      `decideQuietly`), and 13 of puritty's sums became refuted goals. Both
      sides have to leave out the same facts.
      The same re-ask at a recursive function's call from outside also turns
      a stronger callee into a refused caller. Refining
      `Vt.Cell.byteAt`'s result (puritty 2d9f9e0, which brought `frameOf`
      back to `0 < acc`) let `Inflate.pushBytes` infer `from <= to`. Its
      quiet goal at `stored`'s call reached `(st.pos + 7) // 8` and the
      size test's `length out + len`, both of which may wrap, so the build
      was refused for an invariant nothing wrote. puritty was rewritten so
      that neither sum can wrap. A checker fix would keep a candidate only
      when its calls from outside can owe what they reach, or drop it there
      as D848 drops it in the body.
- [ ] **A loop's inference does not see two facts that hold where it asks**
      (`m4-refine-wrap.md` §WR100; puritty `docs/vt-core.md` VC80). Met
      while puritty's checks list went from 50 to 0, each written around in
      puritty. (1) A call's result refinement learned in one branch of an
      `if` is not visible at a fold's entry in another branch, though it
      holds of the call's value wherever the value is: `Vt.Dump`'s
      `checksumAttributes c a`, at most 0xFC, was read as any `Int` at the
      marks' fold, until it was bound in the enclosing `let`. (2) A
      counter's range known only inside its own loop is not a fact at
      another loop's entry in its body: `Vt.Sixel.paintBits`' `0 <= k <= 5`
      at the `paintRows` call, written there as `clamp 0 5 k`. And a step
      value's own range is not a candidate (`modBy 65521 (a + b)` keeps `a`
      below 65,521, Adler-32's `go`, written as its signature), the same
      kind as §WR99's `fold-step` `grows`.
- [ ] **A loop that writes back an element it read from its builder loses
      freshness, and the terminal is copied at every feed** (puritty
      `docs/vt-core.md` VC81, 2026-11-28). puritty's `Vt.Compact.remapPages`
      read each page out of the scrollback's builder (`Builder.get`, a
      loan), and wrote it back updated (`Builder.set`, and also
      `Builder.update`). It was never fresh: `GENG_INPLACE_REPORT` says
      "jumps to $t0 with argument 2 shared ... not its own: a join's
      parameter pages". Through `compacted` and `compactIfDue`, `Vt.feed`'s
      result was not fresh, and every feed's `Parse.feed` copied the whole
      terminal at its entry: vte-scrolling 1.41 G instructions to 2.59 G,
      for a compaction that never ran. Swapping each page out
      (`Builder.swap`) into a new builder was not fresh either, as a page
      `swap` answers is "not its own". puritty copies each page's bytes
      into a new builder now, which is fresh. `InPlace.hs`'s facts start
      from all fresh and shrink, so it is a rule of the walk that makes
      this loop shared: find which. A `Builder.update` of an element of a
      `taken` builder is the idiom the ownership checker's own hint names
      ("take it out of what holds it"), and it should keep the builder its
      own. puritty's `scripts/inplace.py` holds `feed`'s path fresh and is
      the test: give `remapPages` back its in-place form and it should pass.
      *Surveyed 2026-11-28 (`m4-owned-pages.md` OP25):* an element read is
      a part of its builder with no step, so a write back at the same index
      cannot be told from aliasing. It starts in `core`'s own
      `Builder.update` and `swap`. A fix is an element place with its index
      or a "take out" primitive. Each is large, and the pattern reaches four
      functions in puritty, none hot. Not built until a hot path needs it.
- [x] **A cold build of a large module held 7.5 GB, and its process 17 to
      21** (2026-12-29): it was the type solver's node types, a record alias
      written out again at each use, and not the refinement checker. One copy
      of each now, and puritty's cold check peaks at 6.2 GB
      (`m4-self-host.md` §SH95).
- [ ] **Lowering writes out types the solver already has**
      (`m4-self-host.md` §SH95): `Lower.Type.lowerType` makes a new Core type
      for each binder and signature. The table that numbers Core types
      (`internNode`) could answer the type it has instead of its number, and
      every type would be one copy. Measure what of the 2.8 GB still live in
      puritty's `app` is that before building it.
- [ ] **A measure of a part matched inside another is not known**
      (`m4-lemmas.md` §LM55, 2026-12-30): after `when p is Cons c -> when
      c.tail is Nil ->`, the checker knows `c.tail is Nil` and `total Nil == 0`
      and not `total c.tail == 0`, so a list rebuilt with `Nil` there is
      refused, where one rebuilt with `c.tail` is proved. Nothing false is
      proved by it. Define a measure's atom of what a `when` matches in each
      arm, as a parameter's is.
- [ ] **Two shapes the compiler is slow on** (2026-12-29, §SH96): a chain of
      4,000 nested lambdas takes 6.4 s and 1.3 GB, in more than proportion,
      and an unannotated `when` on 2,000 numbers takes 10.7 s to be refused,
      four times as long for twice the branches (annotated, it is in
      proportion). Neither is a program anyone wrote.
- [ ] **Two simulated native builds hold 4 to 5 GB each** (2026-12-29,
      §SH99): `geng simulate` of `geng make` building a native program, with a
      budget of 4 and of 20 runs. Whether the runs' memory is let go between
      one and the next is the first thing to measure.
- [ ] **Suites for the unifier and the exhaustiveness check** (§SH98): unify
      against a model on random types, and `PatternMatches.check` against
      every value of small types.
- [x] **An opt-in to owe every sum** (`m4-refine-wrap.md` §WR99, Dnene74):
      measured, about 2,350 sums in puritty, and not built. In its place
      `geng report overflow` lists the ones that ordinary values overflow,
      15 lines there, and refuses nothing (§WR104, Dgmk144).
- [ ] **The refinement checker reads a class method by its first witness,
      and `a == a` by `Eq` being reflexive** (review-2026-11-21 R19g,
      `m4-refine-wrap.md` §WR92): `operation` (`Check/Ops.geng`) identifies
      a method by its first witness only, and an instance's name carries
      only short names (`Core/Lower/Module.hs` `lowerInstance`). Sound while
      only the toolchain's packages may declare instances. Fix with
      user-defined classes: key a method by every witness and the
      instance's package, and ask `a == a` of an instance only where the
      instance is `core`'s.
- [ ] **A lemma's partner atom takes the type of the atom it is derived
      from** (review-2026-11-21 R19a, `Atom.geng`, `Bits.geng`): harmless
      while two spellings of one value are two atoms; interning
      (§WR89, Dnene72, not built) would make it R7's hole at each wide type.
      Fix with interning: type a partner by its own operands.
- [ ] **A combining mark in a name gets the parser's fallback message**
      (`m4-unicode.md` UN9, UN14 Q4; Gilbert, 2026-12-21): a name is
      letters (`Parse.Letters`), so `cafe` followed by U+0301 is refused,
      rightly, as "I got stuck while parsing the `cafe` definition", with
      no word about why. Text that arrives decomposed (NFD), as macOS file
      names often do, meets it. The message should say that a name is
      letters and that the text may be decomposed, in both parsers, with a
      reject case.
- [x] **A nested array literal is code, not a table, in the C backend**
      (`m4-unicode.md` UN16, Dgmk112): a literal of sixteen or more constants
      is a static table and a loop (D664), but an array of arrays is an
      allocation and a store for each inner array's items, in one function.
      `std/unicode`'s compatibility decompositions held that way were a
      function of 43,044 lines, and clang with D490's UBSan flags took 126 s
      and 6 GB over the program. The package now holds them flat (1.9 s).
      Gilbert wants the fix in 0.1.1, so it is made on the branch
      `0.1_fixes` (its `releasing.md` §RL23, Dgmk113, and `m3-sweep.md`
      §SW46, Dgmk114), which is not merged into `main`. Ported to `main`
      on 2026-12-27 with 0.1.1's other fixes (`m4-test-gaps.md` §TG6.5),
      with §SW46 in `main`'s `m3-sweep.md`.
- [ ] **The appends pass does not finish on one long chain of
      `Result.andThen`** (`m4-self-host.md` §SH93, 2026-12-28).
      `Geng.Core.Wire.toWire` ended in 11 `andThen` steps, each adding a
      field to the record of the last, and each step's array made by a
      function that may append. With 8 steps the pass walked it 10 times in
      0.10 s; with 11 it did not finish, and passed 10 GB, so that a native
      build of `compiler/` could not be made. `toWire` is split in four
      functions now, which is a way round it and not a fix: a program of a
      user's own with that shape would stop the build the same way. It is
      not reduced yet: a chain made up of `Array.pushLast` steps, 4 to 14 of
      them, builds in 1 to 2 s. The case to reduce is `Wire.geng` at
      `54f227f9e`, and the pass is `Geng.Pass.InPlace`.

### M7 — before the public release (D439)

**D439 · A milestone after every platform is built and before Geng is released
to the public: the `geng` command and the standard library, reviewed.**
Recorded 2026-09-23 at Gilbert's request. Nothing here is scheduled before M7,
and each item starts as a survey, as every milestone piece has, measured against the
platforms as they are by then.

**D1067 · An alpha release before M7, with puritty's (Gilbert,
2026-11-04).** When puritty (then visiterm) is ready to share, renamed, Gilbert releases
it as open source, and Geng's alpha with it, since code in Geng is of no use
without a compiler. That is before WASM and the JVM, so not every platform
is built by then. The alpha is when this section's work starts: the
standard library's shape, how the compiler is packaged and published, and
a website for Geng that is of use (`https://geng-lang.org`, built from
the `geng-language.github.io` repository; `geng-language.org` redirects
to it). Being an alpha, none of it has to be final: the standard library,
the APIs and the command line may still change after it. The review
below, as D439 put it, stays the bar for a release past alpha.

- [ ] **Help and documentation for people and LLMs (`geng-doc.md`, Gilbert
      2026-12-04).** A `geng doc` that reads documentation, `geng help` with a
      language guide built in, and an index sized for an LLM. Surveyed
      2026-12-04 (§DC1–§DC10): `geng docs` cannot generate `core`, `node`,
      `os`, `beam` or `browser`. `core` crashes on `Basics`' operators that
      name class methods (§DC3). Classes, instances and targets have no place in
      `docs.json` (§DC4). Error links point at upstream Gren (§DC7). Pieces
      in §DC9; three questions for Gilbert in §DC10, decided as
      Dgmk43–Dgmk46. Piece 1 built 2026-12-04 (§DC11): every standard
      package generates, with classes, instances by origin, and contexts,
      held by the `docs` gate; `geng package diff` now sees a constraint
      change. Dgmk44's rename built the same day (§DC12): `geng package docs`
      writes. Piece 2, targets, surveyed (§DC13): per module, not per value;
      `crypto` and `stream` say `runtime = "any"` and serve only `js`;
      `package diff` ignores targets. Decided as Dgmk47–Dgmk49 and built
      2026-12-04 (§DC14): `docs.json` gives each module's targets and what
      limits them, a package serving less than its runtime must declare
      `target` (`crypto` and `stream` do), and the diff makes a lost target
      MAJOR and a gained one MINOR. Piece 3, the `geng doc` reader, surveyed
      (§DC15), decided (Dgmk50–Dgmk52) and built (§DC16). Piece 4, `geng
      help`, surveyed, decided (§DC17, Dgmk53–Dgmk56) and built (§DC18); its
      pages are read from disk, `GENG_HELP` or `help/` beside the front end
      (§DC19, Dgmk57).
      The standard library's doc comments no longer cite the design (§DC20,
      Dgmk58); `exposing (..)` (S6, S7) is still not enforced.
- [ ] **After 0.1.0, from the Windows tool's notes (`releasing.md`
      §RL14.15, Dnene147).** A package's C has no compile options of its own
      (`cflags` or `defines` in its `[native]`), and is compiled on every
      build: a cache of each package's objects, keyed by its sources, the
      compiler, the flags and the platform, wants a measurement first (the
      tool's 9.5 MB SQLite amalgamation). A finalizer for a resource a `c`
      row owns, so that a forgotten `close` is not a leak. And `geng test`
      linking only what the test modules reach, so that a project whose
      packages are Windows-only tests its pure modules on Linux without a
      second project.
      Next is piece 3b (search by type) or piece 5 (checked examples).
- [ ] **After 0.1.0: `geng coverage`** (`m4-coverage.md`, Gilbert
      2026-12-17). `tools/coverage` is Node-only and indexes the sources with
      a second parse; the plan is a `geng coverage` command on an index the
      compiler emits, shared with `geng report proofs`, then native and BEAM
      after §CV4's survey. Nothing is started.
- [ ] **`geng make --output=/dev/null` skips the target check**
      (`geng-doc.md` §DC13.4, found 2026-12-04). A check-only build stops
      before code generation, where `Generate.checkTarget` runs, so it
      answers `Success!` for a program its target refuses. Run the check
      when there is nothing to write as well.
- [ ] **The command-line tool, as a person meets it.** Every command and flag
      of `geng` (`make`, `run`, `fmt`, `init`, the package commands,
      `protobuf`, and `release` once D437 is built), their names, defaults,
      help text and reports, reviewed together rather than as each milestone
      left it. What each platform added — `--erlc`/`--escript`, `.otp/`
      outputs, a backend that is a separate program (D382) — was designed
      for that platform alone.
      *Also for this review (`pre-m3-js.md` §JS5, §JS6): a JavaScript build's
      stack trace names the bundle's lines, where the BEAM's names
      `package/Module.geng` (§BM21). `--sourcemaps` with `node
      --enable-source-maps` names `Crash:9:8`, the module without its
      directory or extension, for a bundle 3.0× the size; `geng run` asks for
      neither.*
- [x] **"Core dump" reads as a crash (Gilbert, 2026-11-10).** A tool or
      variable that says it dumps Core sounds to a developer like a
      segfault's core file, which is alarming. Either such tools are renamed
      (`coreir-dump`, say) or the IR itself is. Where the name shows today:
      the fork's `GENG_DUMP_CORE`, `GENG_DUMP_PROGRAM_CORE`, `Core.Dump`;
      the `core-golden` gate; and puritty's `harness/dump/core-dump`
      (`core-dump.exe` on Windows), whose "core" is the terminal core and
      not the IR, but which reads the same. Decided with the command-line
      review above, as part of naming what a person meets.
      *The variables are `GENG_DUMP_IR` and `GENG_DUMP_PROGRAM_IR` since
      `releasing.md` §RL18.5. `Core.Dump`, the `core-golden` gate and
      puritty's `core-dump` stay as they are: Gilbert, 2026-12-06, "the
      haskell-based compiler will disappear later anyway".*
- [ ] **The standard library's shape.** Gilbert's direction: **one large,
      varied collection of packages that comes with the language**, as Go's
      standard library, Python's and OTP's applications do, rather than a
      small `core` (D73, P1) and first-party packages found one at a time.
      To survey: what the collection holds and how it is versioned against
      the compiler (with it, as OTP's are, or on its own); what stays `core`,
      which `portable-core.md` P1 keeps small on purpose so that every backend
      carries it; how a package that only some platforms can run (`beam`,
      `node`, `browser`) sits in one collection (D24, D318); and what is
      missing, measured against the programs written by then —
      `~/prj/beam-experiment`'s ports (§EI21, §EI24), the corpus, the
      ported suites — and against what Go's, Python's and OTP's cover.
- [ ] **An operating-system string is bytes before it is a `String`.**
      Environment variables and program arguments reach Geng today only as
      `String`, repaired to UTF-8 with U+FFFD for each byte that is not part
      of a character (`m2-interop.md` §EI15.3 on the BEAM; node's decoding on
      JavaScript), so a value that is not UTF-8 loses its bytes before a
      program can see them. **Gilbert may need to run Geng in an EUC-KR
      locale**, where a Korean value in the environment is exactly that. The
      fix is an API that answers the bytes — `Bytes`, beside the `String`
      form — on every platform, with the decoding the program's to choose,
      and a corpus case run under a non-UTF-8 locale (`platform-c-locale` is
      the `C` locale only). File paths and anything else the operating system
      hands over as bytes belong in the same survey.
      *2026-09-30, D546 (`m3-os.md` §OS22): done for `os` and `beam`. Every
      operating-system string `os` handles has a byte form, and
      `accept/os-euc-kr` runs under `LC_ALL=ko_KR.EUC-KR`. Left: `node`,
      whose `process.argv` and `process.env` are strings before Geng sees
      them, the BEAM under a UTF-8 locale (above), and a codec (above).*

- [ ] **Each target's release notes: what to consider before using it.**
      Recorded 2026-10-04 at Gilbert's request. As the first release nears,
      every target (JavaScript, the BEAM, native, and any after them) gets a
      document of what a person using it must know that the language does not
      show: where the target behaves differently from the others, what it
      cannot see, and what it leaves to the program. Gathered from the
      register and the milestone documents as they stand then. Known entries:
      - *JavaScript:* a program needs Node.js 20.12 or later, or Chrome 111,
        Firefox 119, Safari 16.4 or later; on a runtime older than Node.js 20
        or those browsers it stops before it runs, with an error that says so
        (Dgmk69, `m1a-js-on-core.md` §J19). On Node.js 20.0 to 20.11 a program
        runs, but `deflate-raw` compression throws (Dgmk137, `m4-test-gaps.md`
        §TG6.9).
      - *The BEAM:* a source Geng sends to Erlang code on this node, which
        forwards it to another node, can be closed while it is used there
        (D572, `m3-outbound-door-choice.md` Example C); Erlang code is meant
        to be handed a source as a handle (D570).
      - *The BEAM:* a `Process.Id` that leaves this node without passing
        Geng's own sends, relayed by Erlang code it was sent to or by a
        `Task.parallel` child of its tree, is not counted, so once nothing on
        this node holds it a reader inside a `bracket` it names is freed, and
        a later kill finds nothing and runs no handler (D574, §MM24).
      - *The BEAM:* a process heap that grows past about a gigabyte spends
        as much time in the kernel as in the program, faulting fresh pages
        each time the heap is resized. Running the program with
        `ERL_FLAGS="+MMscs 1024"` (megabytes, at least the heap's peak)
        reserves the memory up front: a sort of 4,096,000 elements goes from
        43.4 s to 20.1 s, and peak RSS from 1.0 to 1.3 GB. Below a gigabyte
        it gains nothing and costs memory, so built programs leave it off
        (D599, `m3-sweep.md` §SW12.4).
      - *The BEAM:* a program's peak memory grows with the machine's
        hardware threads, a scheduler each, each keeping the memory its share
        of the processes freed: a case of 100 parallel children a round peaks
        at 72 MB on one scheduler, 120 on 16 and 168 on 32. `ERL_FLAGS="+S
        N"` caps the schedulers, and `+Mea min` (one allocator instance) took
        that case at 32 to 97 MB. The corpus runs its memory-bounded cases on
        16 (D910, `m4-puritty.md` §VA12).
      - *The BEAM:* an `Array` is a tuple, so a push, a slice and a `set`
        each copy it. A loop that grows an array is linear only where the
        `arraytr` pass takes it (D697, D706, `m3-pushlast.md` §PL16), and a
        `popFirst` walk is quadratic, where natively and on JavaScript both
        are linear (D703, D709): the same source can be linear on two targets
        and quadratic on the third. `docs/user/performance.md` §1 lists the
        loops the pass takes and what to write instead.
      - *Native:* every native program links the Boehm-Demers-Weiser
        collector, whose licence asks that its notice go with every copy, so
        a program given to others goes with `lib/geng/LICENSES/Boehm-GC.txt`
        (Dgmk99, `releasing.md` §RL22.25). The release notes and the site's
        platforms page say so.
      - *Native and JavaScript:* a slice or a pushed array keeps its whole
        buffer alive, up to four times what it holds (D705) and twice its
        length while it grows (`m3-pushlast.md` §PL13.1): a leak, not a
        crash.
      - *JavaScript:* an `Array` reaches an extern as a JavaScript array only
        where the extern's type says `Array`; through a type variable it may
        be a `_Slice` (D711, `ffi.md`).
      - *JavaScript:* `Debug.log` writes on standard error, where stock
        Gren's `console.log` wrote on standard output, as the BEAM and
        native do (D640, `m3-sweep.md` §SW24).
      - *Native, a library:* a process forked while another thread's call
        into the library is suspended in a host function has the library
        `GENG_UNUSABLE` in the child, and a fork waits for a running call to
        finish (D636, `m3-embed.md` §EM20). A child that will call the
        library is forked when no other thread is inside a host function,
        or started by `spawn`.
      - *Native:* a recursion that never ends may run forever instead of
        crashing. clang makes `1 + f (n + 1)` a loop that touches no stack
        (its tail-recursion elimination with an accumulator), where node and
        the BEAM end the program; `gren-lang/test`'s runaway test hung so
        (`m3-closeout.md` §CL13). One whose work after the call is a call
        into the runtime, as an allocation is, exhausts the stack and
        crashes (D489).
      - *Native:* `geng test` catches a test's crash in the process, so a
        crash inside a collection, which may have left it half done, still
        ends the run (D764).
      - *Native:* a `c` row's values are checked by shape alone (D773,
        `ffi.md` F3, `m3-closeout.md` §CL16). A number emitted or handed
        back where a pointer belongs is a boundary crash; a wrong pointer,
        a record where a `String` is asked for, is read as the type says and
        can corrupt memory, and a `Bool` or enum tag out of range is a wrong
        answer. A row's author holds it to its declared type.
      - *Native, C++:* a package's C++ is compiled and the program linked by
        `clang++` or `GENG_CXX` (`ffi.md` F9, Dgmk70). An exception that
        leaves a row ends the program (`std::terminate`, measured), and a
        Geng value held in a C++ container across making another is not seen
        by the collector: a row catches its exceptions and makes Geng values
        straight into Geng arrays. A program with C++ links the C++ runtime,
        dynamically on Linux; for Windows the C++ compiler has to be one that
        links its own runtime, which nixpkgs' cross `clang++` does not.
      - *Native, a library:* bytes `string_to_utf8` lends are good until
        the handle's release, and no longer: a young String's are a copy
        the release frees (D639, `m3-embed.md` §EM21). A host keeping a
        String lent pays its bytes once more, in `malloc`'s memory, until it
        releases it.
      - *Native:* a `String` costs 48 bytes before its text, a 40-byte
        `geng_bytes` and its header, against V8's 16 to 20, so a program
        holding many short strings (a split, an array of words, a `Dict` of
        string keys) takes up to 1.4 times node's memory, and its strings'
        promotion is most of `SplitCount`'s time (`m3-closeout.md`
        §CL18.2). Single ASCII characters are shared (D779). A smaller layout is a
        change through the runtime, its views and buffers and the embedding
        ABI, taken up when something needs it. Gilbert, 2026-10-26: to be
        studied before the public release, not left to a later one. The
        struct is 32 bytes (`length`, the count in `pad`, `data`, `buffer`,
        `block`), with an 8-byte header in the nursery and Boehm's 16-byte
        rounding after promotion; V8 is smaller by having a kind per shape
        (flat, sliced, cons), which a layout here would copy.
      - *Native, Windows:* a recursion that exhausts the stack inside
        `geng test`'s catch leaves the pages it used committed for the rest
        of the run, up to a gigabyte, where Linux gives them back (D1084,
        `m4-windows.md` §WN14). Until §WN9 is measured, a console whose code
        page is not 65001 shows a program's UTF-8 in that code page, and
        `Time.getZoneName` answers the offset unless `TZ` names a zone. `Process.work` moves at the clock's tick (10 ms under Wine,
        likely 15.6 ms on Windows), so a cost of a few milliseconds reads as
        nothing (§WN15).
      *Native's are written, 2026-10-20: `docs/user/native.md` gathers the
      native entries above and §CL3.5's (a C compiler, Linux on x86-64, an
      executable tied to the machine that built it, a library's old glibc,
      the 1 GiB stack and `Bytes.Decode.guard`, the address space reserved
      at start, Boehm, `String` indexes, the packages with no `c` row, the
      file calls that hold the thread), with D708's shapes left to
      `performance.md`. The item stays open for JavaScript's and the
      BEAM's.*
- [ ] **`Os.Net.limitUnsent` does nothing on Windows** (Dnene62,
      `m4-puritty.md` §VA68). Windows has no `TCP_NOTSENT_LOWAT`; what
      might stand for it is its ideal send backlog (`SIO_IDEAL_SEND_BACKLOG_QUERY`
      and its notification) or a send buffer set small, neither measured.
      Until then a puritty upload on Windows can sit in front of the
      session's keys by as much as Windows buffers: measure the echo
      during an upload on beelink1 first (puritty's `sftp.md` FT12).
- [x] **`Os.File` cannot set a file's times** (puritty's `sftp.md` FT17).
      *Done, Dnene63 (`m3-os.md` §OS39):* `Os.File.setTimes` sets the
      modified and accessed times by path, either one left as it is, by
      `utimensat` on Linux and `SetFileTime` on Windows. puritty's
      downloads keep the host's time.
- [ ] **Container splitters at an affine element type** (D937,
      `m4-own.md` §OW15, `m4-own-questions.md` Q5). `Array.remove`,
      `removeMany`, `insertMany`, `setMany`, `splice`, `popLast` and
      `Task.sequence` are refused on an `Array` of builders, since each takes
      its array twice and the checker cannot prove the parts disjoint.
      Gilbert expects Q5's B to be needed sometime: the seven written below
      the rule, as `Builder.update` is, each declared to hand each element on
      once and held by its tests. If no program has asked for it by the
      release, weigh building it before, so that the first users do not meet
      the refusal.
- [x] **`FileSystem.Lock` judges staleness by the directory's access time**
      (found 2026-12-03, while building Dnene89). `aquireExisting` takes a
      lock over when `lastAccessed` is more than five seconds old. On a
      `relatime` mount, which is Linux's default, reading the directory sets
      its atime to now whenever the atime is not newer than its mtime. So any
      process that lists the directory makes a stale lock look fresh, and a
      lock left by a killed process is then never taken over. On nene on
      2026-12-03, `compiler-node-cli` failed 2 of its 10 in most runs and
      passed in some. Its "Ignores stale locks" test makes a lock and then
      dates it 1970 with `utimes(0, 0)`, as two steps. The test then leaves
      the `.lock` behind, and "Acquires and releases lock" fails after it.
      The same failure happened with this change's edits to `compiler-node`
      and `compiler-common` stashed, and nothing in `FileSystem.Lock` or the
      test has changed since 2026-09-17.
      **What reads it** (measured 2026-12-03): Claude Code, the session
      running the gate. Its process (`claude`, 2.1.334) held 3,214 inotify
      watches over the tree, and it was the only process with one on
      `integration-tests/`. A directory made there gains a watch (3,214 to
      3,215), and the directory's atime is set to now 1.1 ms after the
      `mkdir`, in 20 trials of 20: the watcher reads each new directory to
      watch inside it. A `utimes(0, 0)` made 1.5 s after the `mkdir` is
      kept, and so is one made at once in an unwatched directory on the
      same file system (`~/.cache`). So the test fails when its `utimes`
      lands before that read, and passes when the read comes first. This
      is a race against an editor or agent watching the tree, which is
      also how an application's users will run it. It could not be traced
      to the system call: `ptrace_scope` is 1 and the process is not a
      child of the shell, and there is no root here for `fanotify` or
      `fatrace`. The heartbeat writes both times (`changeTimes`), so
      `lastModified` would serve as well, and reading a directory does not
      change it. Nothing in the compiler uses the
      lock today, only its tests, so it is the package's API that is wrong.
      Decide before the release, with `compiler-node`'s place in it.
      *Fixed 2026-12-03 (Gilbert: switch to mtime): `aquireExisting` reads
      `lastModified`. A new test, "Ignores a stale lock that something has
      read", dates a lock 1970 and lists it before the app runs. It fails
      against the old code and passes with the new, and the suite is 11 of
      11 three runs in a row with Claude Code's watcher on the tree. A
      holder's process id, or the OS's own file locks, would notice a dead
      holder at once rather than after five seconds; neither is needed
      while nothing in the compiler takes the lock.*
      *`FileSystem.Lock` is deleted, with its tests (`releasing.md`
      Dnene118, §RL18.5): nothing in the tree took the lock.*

- [x] **`geng checks` on a module that is not there is an internal error**
      (found 2026-12-03, `stdlib-refinements.md` §SR5). `geng checks Nope`
      in a project with no `Nope` ends with "I ran into something that
      bypassed the normal error reporting process! … Error from `Nope`
      should have been reported already" (`Build.hs` `addInside`, `RNotFound`),
      exit 1, where `geng make Nope` answers MODULE DOES NOT EXIST.
      Found by running it over hangil-collab's server, whose root module is
      `Collab.Server.Tree`, not `Main`.
      *Fixed 2026-12-03: `checks` asks what `make` asks (`verifyEntryPoints`,
      `Main.geng`), and `geng run`, which crashed the same way, asks after
      `prepare` (`Terminal.Run.inProject`), so `geng test`'s generated root
      counts. `corpus/resolve/missing-module` holds `make`, `checks` and
      `run` to MODULE DOES NOT EXIST.*

- [x] **A native build is quadratic in its module count past about 1,000
      modules** (`releasing.md` §RL17.7, 2026-12-05). The scaling gate's
      `source/modules` `native-make` series, `SHAPE=chain` and `SHAPE=star`,
      grow ×6.1 to ×7.1 from 256 to 1,024 modules against a bound of 6, and
      ×12.7 from 1,024 to 4,096, above a fixed cost of about 48 billion
      instructions. They passed in a full gate run that day and fail alone.
      Step 1.1's reading of every module's imports (Dnene106, Dnene108) is
      the first suspect. Not yet measured.
      *Fixed 2026-12-06 (`releasing.md` §RL17.8): it was step 1.1's.
      `Terminal.StandardLibrary.include` rebuilt the set of every module
      the project provides once per module. Built once, 4,096 modules
      take 91.9 billion instructions where they took 370.7, and the
      steps are ×3.7 to ×3.9.*
- [ ] **A Windows-only exit call that takes the full 32-bit code**
      (`releasing.md` Dnene116, 2026-12-06). The portable `exitWithCode`
      and `setExitCode` take `UInt8`. A Windows program that has to
      report an installer's 3010 or 1641, or a Win32 error number,
      needs a call in a module only a Windows build can import, as
      puritty's `packages/win32` is. Nothing needs it yet.
- [ ] **Nothing removes an old compiler build's cache directory**
      (`releasing.md` §RL18.1, 2026-12-06). Every development build of
      the fork adds `~/.cache/geng/0.6.6-geng.<hash>/`, and on nene they
      came to 750 directories and 72 GB. A release has one key per
      version, so this is the developers' cost: a cleanup step, or a
      `geng paths --cache` that says how much is there.
- [ ] **`accept/os-net` crashed once on geng-c-windows under Wine**
      (2026-12-08). A full gate run had it exit 139 with "Segmentation
      fault (core dumped)" and no other output. It passed in the two full
      runs before that one, and in 45 runs by itself afterwards (5, then 40
      under load from another gate run), so it happened once in 48. The
      gate run's changes touched no code `os-net` builds. It crashed the
      same way a second time on 2026-12-09, in the full gate run for
      Dnene123 (front end and manifest only, again nothing `os-net`
      builds), and passed 3 runs by itself right after. A third time on
      2026-12-19, in the run gate for §SH16 (the JavaScript backend's
      source map and simulation text, nothing `os-net` builds); 4 runs by
      itself passed right after. Not looked into
      yet: whether it is the native `Os.Net` code or Wine's sockets. The
      next steps are a core dump from Wine, or a loop of runs on beelink1's
      real Windows.
- [ ] **A package in a directory of its repository cannot be validated or
      bumped** (`workspaces.md` §WK10, 2026-12-09). K2 allows several
      packages a repository, each tagged `<dir>/v<version>`, and resolution
      reads such tags (`Git.tagName`). `geng package validate`, `bump` and
      `diff` ask `Git.fetchVersions` with the package's identifier, which
      reads no `[sources]`, and `hasLocalTag` and
      `hasNoLocalChangesSinceTag` look for `v<version>`. A workspace's
      package member is such a package, so publishing one waits on this.
      Measured on a scratch workspace member: `validate` stops at "FAILED
      TO FETCH VERSIONS FOR PACKAGE". Before 0.1.0 only if a workspace's
      member is to be published with it.
- [ ] **A workspace member's run and test outputs are in its own `.geng/`**
      (§WK10). The compile cache is under the root's `.geng/members/`, but
      `geng run`'s program and a package's generated test runner are
      written in the member's directory, since the output path is worked
      out before the build knows its workspace. Harmless; a second
      `.geng/` to ignore.
- [x] **argparse has no runner for the BEAM** (`releasing.md` §RL22.21
      answer 4, Dgmk97). `Argparse.Parser` is runtime `any` and parses on
      every target, but `Argparse.Program`, which reads the command line,
      runs the parse and sets the exit status, existed only as
      `argparse-node` and `argparse-os`. **Built** 2026-12-17 (§RL22.24,
      Dgmk98): `argparse-beam`, with the `beam` package's
      `standardOutputTerminal` and `standardErrorTerminal` to colour and wrap
      by.

- [ ] **A fresh clone cannot build its own front end.** `compiler/app` is
      ignored (`compiler/.gitignore`), and `build_front_end.sh` builds the
      next `app` with the one before it: with none it stops ("no ./app to
      bootstrap from"), and no Geng release is published yet to take one
      from. Found 2026-12-17 on nene, building puritty from a fresh clone at
      `1da494da8`: `devbox install`, `prepare-deps` and `build_bin.sh` passed,
      the front end stopped there. Gilbert chose to seed it with the old
      checkout's `app` (from 2026-12-13): the bootstrap build, unchecked, then
      the new bundle building itself, checked and the same byte for byte.
      What a person with only the repository does is not settled: a release's
      `app`, the stock-Gren chain the script's comment names, or an `app`
      kept where a clone can fetch it.

### Terminal programs — 2026-12-20

- [ ] **A library for terminal programs and TUIs (`m4-terminal.md`, Gilbert
      2026-12-20).** The sequences a program writes and reads, asking the
      terminal what it does, widths, a cell buffer with a diff, the tty in
      each platform package, and a TEA framework whose view is a tree the
      runtime lays out, hit-tests and focuses. Surveyed 2026-12-20 on the
      `terminal` branch (§TU1–§TU10). `os` has no raw mode for the program
      itself, and no `SIGWINCH`, `SIGTSTP` or `SIGCONT` (§TU2). node puts termios
      back after a crash but leaves the alternate screen and mouse reporting on
      (§TU3). tmux 3.4 answers no DECRQM at all, so a probe needs *unknown*
      as well as *yes* and *no* (§TU5.3). `core`'s Unicode is 17.0.0 and
      puritty's width table 18.0.0 (§TU6). Five questions for Gilbert in §TU11.
      Widgets from other packages are closure records (Dgmk107).

### The gate tiers and the nightly machine — 2026-12-29 (Dgmk143)

`harness/README.md`'s "Three tiers" and "The nightly machine". Built:
`gates.py --changed` over `harness/tiers.py`, the quiet jobs, and
`scripts/nightly/` set up on beelink1. Left:

- [x] **Playwright's system libraries on beelink1.** Installed by Gilbert
      2026-12-29 with `setup.sh`'s command (root); Chromium 156, Firefox 157
      and WebKit 27.2 each load a page there in the gate's environment. A
      check under `devbox run` still reports GTK and libstdc++ missing, as
      on Linux Mint: Nix's `ldd`, which `browser.py` already steps past.
- [ ] **An interrupted `gates.py` leaves its jobs running.** Seen
      2026-12-29: a SIGINT ended `gates.py`, and the four jobs in their
      systemd scopes went on until stopped by hand. `jobsched.run` should
      stop its scopes when it is interrupted.
- [ ] **The table is a first guess.** Each rule says what a path's change
      can move, as read from the layout, not from a measured miss. A nightly
      failure whose commit tier passed is a rule to correct: write which path
      and which gate here.
- [ ] **Real Windows on the nightly machine.** beelink1 is Windows 11, and
      `geng-c-windows` runs under Wine there as here. The
      `bench/windows-kit` cases ran on it by hand (`m4-terminal.md` §TU16.5);
      as a nightly target they would hold what Wine only approximates.
- [ ] **The JVM's family** (D173): a row in `tiers.FAMILIES` and its paths in
      `RULES` when its backend and target exist; `test_tiers.py` fails on a
      family whose target `run.py` does not have.

### Held for later — existential types (Dgmk107)

Recorded 2026-12-20 at Gilbert's request, from the TUI survey
(`m4-terminal.md` §TU8.3, §TU12). Not scheduled; Dgmk107 takes the closure
encoding for now.

- [ ] **Existential types, perhaps.** A value of *some* type together with
      the class methods for it, so that one `Array` can hold widgets, codecs
      or sinks of different state types: Go's interface values, Rust's `dyn
      Trait`, Haskell's `ExistentialQuantification`. The sketch, in Geng:

          type AnyWidget =
              exists s. (Widget s, Inspect s) => AnyWidget s

      Packing is calling the constructor, `AnyWidget picker`, which is where
      the dictionary is captured. That is an allocation, made at a named
      call, as D373 and D375 ask of hidden costs and `classes.md` §4's refusal
      of implicit widening ask. Unpacking is `when`, and the hidden type may
      not leave the branch (an escape check, and its own error). There is no
      way back to the concrete type, unlike Go's type assertion. There is no
      `Eq` on the box, since two boxes can hide different types. `Inspect`
      works only when the declaration asks for it.

      **What it needs first:**
      1. **User-written classes** (D10; `classes.md` §8.3 keeps class and
         instance declarations first-party). An existential over a class only
         first-party code can implement buys almost nothing.
      2. **How the C backend lays out a field whose type is not known at the
         site.** D9 monomorphizes, and `Core.Pass.Specialize` removes
         dictionaries where the type is known. An existential's never is, so
         its dictionary is always kept (D356's give-ups show kept dictionaries
         already run), and its field needs a uniform, boxed layout natively.
         Not checked.
      3. **The rest of the toolchain**: a constructor with a hidden dictionary
         field in Core (D144 already makes witnesses values, so this is a
         small step), the wire format and `core-golden`, the formatter,
         `geng doc`, and the `own` and `refine` checkers, which cannot speak
         of the hidden type and would treat a boxed value conservatively.

      **Where it would be used**, and where it would not. A *closed* set of
      types is a sum type, better than an interface: puritty's
      `SshCrypto.Cipher` is `ChaCha20Poly1305 | Aes128Gcm | Aes256Gcm`, and
      `when` checks it is covered. An *open* set used once is mapped to a
      common type early (`Html.map`, `Decoder.map`, argparse's subcommands). What is
      left is an open set with **long-lived state the consumer calls into
      repeatedly**: widgets from other packages, stateful stream codecs a
      user plugs into a library's pipeline, log sinks and middleware with
      state, fuzzers of different types in one suite, and OTP behaviours, a
      supervisor holding its children's state.

      **Against Dgmk107's closure records** they add: the state stays a value
      (`Inspect`, debugging, a simulation's replay), one dictionary per type
      rather than closures per value, binary methods within one box, and a
      shape Go and Java programmers read at once. Neither does anything the
      other cannot.

      **What reopens it:** third-party stateful widgets in the TUI library
      (`m4-terminal.md`) turning out painful as closure records, measured on
      a real program, and D10 opening. This is a language-identity question of
      `classes.md` §5's kind, and Elm and Gren both answer it no.

### M6 — the JVM

- [x] **`m6-jvm.md` §JV9's questions**, decided 2026-12-28 as Dnene243 to
      Dnene248: before WASM, class files from `Low`, Java shells for plugins,
      `jvm` over `jdk` and `android`, Java 21 and API 26. Ghidra first, then
      Android, then Jenkins (Dnene259).
- [x] **Step 1, the spike** (§JV8, §JV11): `internal/jvm-backend` writes class
      files from `Low`, which is shared as it stands. 11 of `harness/native/`'s
      12 programs run on Java 21; in five benchmarks it is never slower than node.
- [x] **Which `String` the JVM gets** (§JV12): Java's, or a rope until it is
      read, Dnene249. All 12 of `harness/native/`'s programs run.
- [x] **Which `Array` the JVM gets** (§JV13): a Java array, or a view of part of
      one, Dnene250.
- [x] **Step 2, the primitives** (§JV8, §JV14): all but the scheduler's, which
      are step 5's. 195 of the pure corpus's 205 cases run; the other ten need a
      `c` row, step 4's. `Array UInt8` is a `byte[]`.
- [x] **Step 5's first half, the scheduler and `main`** (§JV15), before step 4:
      244 of the accept corpus's 329 cases pass on `geng-jvm`, 85 are skipped.
- [x] **Step 4, `java` rows, the target and the runtimes**: surveyed in §JV17
      and decided as Dnene253 to Dnene256, in five parts: the
      language and the target (§JV18, Dnene257), the runtimes (§JV19),
      `core`'s rows and what crosses to a package's Java (§JV20, Dnene258),
      `geng make` and `geng run` (§JV21, Dnene260), and the gate (§JV22).
- [ ] **Step 5's second half**: `os`'s rows in Java, from the arguments and the
      exit status on, and a loop another thread can wake.
- [ ] **`geng test` on the JVM** (§JV21) needs a runner package, as the other
      targets have; and a `docs/user` guide for `jdk` and `java` rows, before a
      release has them.
- [ ] **`geng make` of a native module with no `main`** says it cannot read the
      stage, "program.corepb: a stage directory has one and this has none", where
      `geng run` says `NO MAIN`. Found 2026-12-29.
- [ ] **Symbols in a file beside a native program**, as a `.pdb` is, so that a
      stripped one can still be read. Gilbert wants it, later (2026-12-29). A
      stripped binary keeps its functions, strings, closures and arities and no
      Geng name (`~/prj/ghidra-geng`, `docs/survey.md`). To be designed: the
      format, what it says of types, and how a program and its file are matched.
- [ ] **The runtime against `android.jar`** (§JV15): D8 is given the JDK as its
      library, so a class Android lacks passes. `Process.work` uses one.
- [x] **`bracket` leaked what it acquired when killed at once** (§JV15), on
      every backend, **and a kill while a release handler waited abandoned the
      rest of it.** *Fixed 2026-12-28: Dnene251 and Dnene252, on `main` for the
      other three and here for the JVM.*
- [x] **Port that fix to `Geng.Js.Text`** (§JV15). *Done where `main` was merged
      into `compiler`, and here since 2026-12-29.*
- [x] **A literal past 64 KB of code that is not of integers** (§JV14, §JV16)
      is filled by methods of its own when it is of constants alone. *Done
      2026-12-29.* One that names a local is still refused by name.
- [x] **`fold`'s memory on the JVM** (§JV12): the runtime boxed a callback's
      arguments, half of what was allocated, and no longer does; the rest is how
      large a heap Java starts with. It runs in 32 MB as fast.
- [ ] **On Windows, a read of standard input that is given up loses its bytes to
      every other handle** (§JV23). `Os.File.standardInput` answers a new handle
      each time, the read's thread goes on, and what it reads is kept on the
      handle that asked. Another handle's read then misses it: of `one`, `two` and
      `three` on standard input `os-standard-input` read nothing under Wine. The
      kept bytes and the read under way belong to the input and not to a handle, as
      Java's rows have them. The case then loses its `posix`.
- [ ] **On Windows, closing a pipe loses what `writeSome` said was written** and
      the reader has not read yet (§JV23): `geng_os_file_close` cancels the write
      in flight, and Linux's bytes are in the pipe by then. Found by reading, not
      by a case. `Os.File.writeSome` says so now. Java's close waits.
- [ ] **Why native's `fold` takes over twice the JVM's time** (`bench/jvm/run.py`,
      §JV12: 2.48 s against 1.06 s). Not looked at.
- [ ] **A library build's class names** (§JV4.1): Ghidra loads every extension
      in one class loader. Before step 6.
- [x] **The Android SDK's license**, accepted by Gilbert 2026-12-30; the SDK is in
      `~/Android/Sdk` on nene, with Android 16 (API 36) and an emulator. Geng uses the
      SDK and carries none of it: `android.jar` is only compiled against, and a
      user's build uses the SDK that user installed.
- [x] **A method of over 8,000 bytes is never compiled by HotSpot, and a loop past
      32 KB was refused** (§JV29). *Done 2026-12-30, Dnene288 (§JV30): a long function
      is cut into methods. puritty's core went from 5 to 70 times native's time to
      about 1.3 to 2.3, and its app builds.*
- [x] **`argparse-os` on `jdk`** (§JV29), and `Os.Env.standardOutputTerminal` and
      `standardErrorTerminal` in Java. *Done 2026-12-30, Dnene290 (§JV31), and
      `test-runner-os` with it.*
- [ ] **What `os` and the JVM runtime call that Android lacks** (§JV31, §JV32).
      Each call of `os` that Android has not is answered there since 2026-12-30.
      Left: children and listening have not been run on Android; `geng/Core`'s
      `OperatingSystemMXBean`; and a gate that holds the list, which needs the SDK's
      `api-versions.xml`.

### Standing constraint — keeping the JVM reachable (D173)

Not scheduled work either. `docs/jvm.md` §V5 has the reasoning; D173 makes the
JVM a target after WASM, so every decision from M2 on is held against a typed,
host-GC'd target with no tail calls and 64 KB methods, and one that fails says
so in its own record. The obligations:

- [ ] **`core` has no `@externPure` without a Geng body** (D73, amended by
      D338 on 2026-09-18, `core.md` C13): a new `core` function is a primitive
      or Geng source, never a host file only some backends have. `core` has
      three, `Json.Value.parseWith` (D222), `Bytes.Decode.guard` (D231) and,
      since D340, `String.shortestDigits`, each with a Geng body every backend
      compiles, and that is the rule they keep.
- [x] **`core` has no monotonic clock** (`warts.md` §6, found 2026-09-17). P1
      names a monotonic clock among the four mandatory effects and C13 lists
      `time_monotonic`, but no `core` module declares one. `core`'s host effects
      are `Time`'s now, here, every, cancel and zone name, `Process.sleep`,
      `Random`'s entropy, `Bytes.hostEndianness` and `Console`. Either P1 and C13
      are amended to that list, or `Time.monotonic` is built, before M2 writes
      the BEAM's `erlang` rows against the list.
      *Answered 2026-09-18 by D339: P1 and C13 are amended to that list, and
      the clock is the item below.*
- [x] **`Time.monotonic`** (D339, `portable-core.md` P1). One `@extern` on
      JavaScript, over `process.hrtime.bigint`, answering an `Int64` of
      nanoseconds, and an `erlang` row at M2 over
      `erlang:monotonic_time(nanosecond)`. Built when a program needs one; until
      then P1's table does not list it.
      *Built 2026-10-23 for puritty, D894 (`m4-puritty.md` §VA4), as P1's
      `Task x Duration` in milliseconds rather than nanoseconds.*
- [ ] **No semantics rests on guaranteed tail calls or `goto`.** D80's
      tail-position rule for jumps is what keeps Core's control flow
      structured; loosening it breaks this.
- [ ] **`Low` does not become C-shaped** — D4's condition, now with two more
      consumers (WasmGC and the JVM) that have no pointers, unboxed stack
      structs or `setjmp`.
- [ ] **Nothing observable depends on pointer identity** (D141: every `==` is
      `Eq`).
- [ ] **The extern language table and D24's runtime axis stay open-ended**: no
      closed enumeration of either in the wire format, K4's artifact or
      `geng.toml`. None exists as of 2026-09-13 (`schema/geng/core/v5.proto`).
- [ ] **The transient's owning-thread check (§N7.1) holds on every
      multi-threaded runtime**, not only the M3 `os` one.
- [ ] **Does D976 already give §N7.1's guarantee for Geng code?**
      (`m4-puritty.md` §VA34.3): the ownership checker refuses every use
      of a builder after it is given up (D963), so two threads cannot hold
      one live builder through Geng code. What is not checked is a host
      calling in from its own threads (`jvm.md` §V5 point 6; `m3-embed.md`'s C and
      Go hosts): whether one can hand the same builder to two threads. If
      none can, the owner test guards only host entry points; until then
      it stays on every write's slow path. RG+W keeps it, as a thread's
      number in `state`.
- [ ] **A portable API never assumes a UTF-8 representation** (D8).
- [ ] **The host-dependency design (npm, hex, Maven), when it comes, is per
      extern language** (`jvm.md` §V4.5).
