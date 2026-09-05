# WASM

Status: **position decided; implementation deferred to M5.** This is the O7
deliverable from `docs/open-items.md`. It also **retires D5's revisit trigger**,
which is the larger consequence.

Governing decisions: **D3/D4** (C backend via `Low`), **D5** (Boehm now,
revisit before wasm is a release target), **D14** (trampoline tail calls),
**D19/D21** (crash paths), **R1** (whole-program monomorphization on every
backend).

---

## W1 · Re-verification — **LLVM still does not reach WasmGC**

`DESIGN.md` §4.4 asked for this to be re-checked before deciding rather than
taken from the document. Checked September 2026:

- **LLVM has no WasmGC support and no clear path to it.** The LLVM discussion
  concludes that some support has been explored but that it is hard to see how
  full support could even work. GC is not a focus for LLVM, because essentially
  every language using it — C, C++, Rust, Swift, Zig — is a linear-memory
  language. Nothing has changed this and nothing looks likely to.
- **WebAssembly 3.0 became a W3C standard in September 2025**, standardizing
  nine features at once: WasmGC, exception handling, tail calls, 64-bit memory
  and 128-bit SIMD among them.
- **The toolchain question is settled by convergence.** Dart (`dart2wasm`),
  Kotlin, Java (J2Wasm), OCaml (`wasm_of_ocaml`) and Scheme (Hoot) all emit
  wasm **directly** and finish with Binaryen's `wasm-opt`. Binaryen is the only
  toolchain with a mature WasmGC implementation, and it is a C++ library with a
  C API — infrastructure to call, not a compiler to retarget.

So `DESIGN.md` §4.4's premise holds, and more firmly than when it was written:
**WasmGC is a fourth backend off Core, not a target triple.**

Sources: [LLVM discussion on WasmGC status](https://discourse.llvm.org/t/wasmgc-implementation-status/74821),
[V8 on porting GC languages to Wasm](https://v8.dev/blog/wasm-gc-porting),
[Binaryen](https://github.com/WebAssembly/binaryen).

## W2 · The position — **DECIDED: WasmGC only**

Geng targets **WasmGC**. There is no linear-memory wasm target.

### Why not linear memory, which looked free

`DESIGN.md` §4.3 suggested wasm32 falls out of the C backend at no cost. It does
not, and §4.3c already contains the reason: **Boehm cannot find its roots on
wasm**, because locals and the operand stack are not addressable from inside the
module. Binaryen has a `SpillPointers` pass for exactly this — and once pointers
are spilled to linear memory, the shadow stack that precise collection needed
has been built anyway.

So linear memory costs three things, not zero:

1. the D5 revisit — a precise, shadow-stack collector;
2. shipping that collector inside every module;
3. marshalling every value across the JS boundary into and out of a
   linear-memory island.

### Why WasmGC

- **No collector of ours ships at all.** The host VM owns the heap and collects
  it. The expensive part of a wasm target disappears rather than moving.
- **R1 is exactly the analysis a WasmGC backend needs.** `dart2wasm` runs
  type-flow analysis specifically to map Dart types onto concrete wasm struct
  types; whole-program monomorphization gives us that for free, and the
  monomorphized record and custom-type layouts the native backend already
  computes map onto wasm `struct` and `array` types directly.
- **Real object-level interop with the host**, rather than marshalling into an
  island — which matters most in the browser, and the browser is Geng's
  heritage platform.
- **Wasm 3.0 supplies mechanisms the C backend has to fake.** Guaranteed tail
  calls mean D14's trampoline is a C-backend concern only. Exception handling
  gives D19's stack-exhaustion report and D21's no-abort boundary a real
  mechanism instead of a guard page and `longjmp`.

Rejected: linear memory only (three costs above, for the worse browser story);
both (a fourth backend *and* the D5 revisit *and* two wasm value
representations to keep behaviourally identical in the differential harness —
the most expensive option, for a second target with no identified customer).

**The accepted cost:** a WASI or edge runtime without WasmGC support cannot run
Geng. If one turns out to matter, the door reopens as a linear-memory backend
plus the precise collector — the same work, deferred rather than foreclosed.

## W3 · D5's revisit trigger — **RETIRED**

`DESIGN.md` §4.3c holds Boehm provisionally: *"Boehm now; revisit before wasm
becomes a release target."* O7 asked for that trigger to be written down
concretely.

**It never fires.** The trigger existed because linear-memory wasm needs a
collector Boehm cannot be, and WasmGC needs no collector of ours at all. So:

> **D5 is no longer provisional.** Boehm is the native collector, and the reason
> to revisit it is *performance*, not portability. `DESIGN.md` §4.3c's two
> reversibility conditions still hold and are still worth holding to — all
> allocation behind a single `geng_alloc()` seam, and D6's ban on
> Cheney-on-the-MTA — because a future performance-motivated swap to precise
> collection or refcounting is still possible. It is simply no longer scheduled.

This also settles a loose end in `core.md` C7, which rejected refcount reuse
analysis partly on the grounds that it reopens D5. That rejection is now firmer:
D5 has nothing left to reopen it for.

## W4 · Sequencing

Unchanged: **M5**, after the runtime and effect layer per target. `DESIGN.md`
§4.4's closing observation stands and is the reason the type-level work in
`portable-core.md` mattered early — the genuinely wasm-specific work is the
effect and runtime layer, not codegen.

The backend itself is: Core → `Low` (shared with C, since both want closure
conversion and a calling convention) → direct wasm emission → `wasm-opt`. The
`Low` sharing is worth checking at design time rather than assuming, since
WasmGC's typed heap may want layout decisions made earlier than C does.

## W6 · Externs on wasm — **DECIDED (D77)**

The wasm backend honours **`@extern(js, …)`**; there is no `wasm` extern
language. `ffi.md` F1 (as amended) holds the language → target table, where
`js` serves both `js` and `wasm`. The `src/Ext/<Name>.js` module a package
already ships is the WasmGC module's import object, so a browser package
written for the JS backend runs on the wasm backend with no second
implementation file. F3's inbound normalization applies at the import
boundary exactly as it does on JS.

## W5 · Corpus obligations

Deferred to M5 with the backend, but named now so they are not rediscovered:

- The full conformance corpus, as for every other backend.
- `corpus/accept/wasm-host-interop` — a record, an `Array` and a closure cross
  to JS and back as host objects rather than marshalled copies.
- `corpus/accept/deep-recursion` on wasm uses native tail calls, not D14's
  trampoline, and still reports a Geng-shaped crash when genuinely exhausted.
- `corpus/accept/wasm-js-extern` — a package with only `@extern(js, …)`
  declarations builds and runs on the wasm target with the same `Ext/*.js`
  file (W6).
