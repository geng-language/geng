# M3 · The native survey

Status: **survey, written 2026-09-27, before any backend code; every one of
§NA15's questions decided the same day (D488–D497, §NA17); §NA16's first
four steps built the same day (§NA18–§NA21).** M2 closed the
same morning (D487). `DESIGN.md` names M3 in one line — "Backend + GC + C ABI"
— and a great deal has been decided for it since M0: C through `Low` (D3, D4),
Boehm behind one `geng_alloc()` (D5, D6, D47), a trampoline (D14), a stack guard
(D19), an embedding ABI (D7, D15, D20, D21, `ffi.md` F5), mandatory
monomorphization (R2), an `os` runtime (D18, D24, `portable-core.md` P5–P7)
and six constraints from `concurrency-native.md` §N7. Most of it was decided
before there was a Core to measure, and the M1a spike (`m1a-c-spike.md`) was
the one measurement: seven monomorphic programs. This document measures the
rest against the tree as it is, at geng-lang `f5ba91a` and compiler
`92df3d42`. As with `m2-beam.md` §BM1–§BM17, these sections stay as written
when the work lands below them.

What it built, all in `bench/native-survey/`:

- **`mono/mono.py`**, which walks a program's passed Core from `main`, doing
  what a monomorphizer would do without writing anything, and counts the
  copies, their size, the layouts and what stays open (§NA3);
- **`census/`**, which classifies every corpus case by what a native target
  would need to run it, counts the primitive table per backend and lists
  `core`'s host rows (§NA4, §NA5, §NA6);
- **`spike-boehm/`, `alloc-heavy/`, `deep-stack/`**, the spike's programs and
  an allocation-heavy one on Boehm, and D19 prototyped under Boehm (§NA8);
- **`int-ub/`, `float/`, `compile-time/`**, what C's undefined behaviour,
  its floating point and its compile times mean for the emitted code (§NA9,
  §NA10).

Governing decisions: **D1** (a backend after JavaScript is Geng reading
serialized Core), **D3/D4** (C, through `Low`), **D5/D6/D47** (Boehm, no
Cheney-on-the-MTA), **D7/D15/D20/D21** and `ffi.md` F5 (the embedding ABI),
**D9** and `representation.md` R1–R4 (monomorphization terminates, and native
has no uniform representation), **D14** (trampoline), **D18** and
`portable-core.md` P7 (the `os` runtime interprets `Task`), **D19** (stack
exhaustion is a Geng crash), **D24** (`os` is portable, Linux first),
**D173** and `jvm.md` §V5 (held to the JVM), **D331** (values are the same on
every platform; resource limits are not), **D350** and `m1b-bracket.md` §E18
(the scheduler's specification).

---

## NA1 · What the spike left, and what it did not reach

`harness/spike.py` is a gate and passes: seven programs through `Core.Low`
(1,694 lines) and `Generate.LowC` (966), in the fork, each checked against a
value a human wrote. Its finding is that **Core carries enough for the layout
of monomorphic code**; `FINDING.txt` lists 22 things `Low` derived from Core,
2 it had to compute (a lambda's captures, a join's renamed parameters) and
nothing Core could not say.

What it covers is small, on purpose (§X10). `Low`'s `Rep` has nine cases —
`Int`, `Float`, `Char`, `String`, the empty record, an enum, a datatype, a
record and a closure — and its C kernel supplies **15 of the 178 live
primitives** (`i32` and `f64` add, sub, mul, neg, div, eq, lt, and `i32`
rem). Not in it at all:

| | what native needs |
|---|---|
| `Int64`, `UInt64`, `UInt32`, the narrow integers, `Float32` | a `Rep` each (R2.1) and their primitives |
| `Array`, `Bytes`, the transient | a flat block (R2), `ArrOp`/`BytesOp`/`TransientOp`, and §N7.1's owning thread |
| `String` as `core` has it | D8's UTF-8 with `StrOp`'s 18 primitives |
| `Task`, `Source` | §E18's scheduler (§NA7) |
| polymorphic code | §NA3 |
| a collector | the spike never frees (§X8) |

So the spike answers the question D22 put to it and is a small fraction of a
backend: the BEAM's backend is 7,874 lines of Geng, and its primitive table and
runtime another 2,000 of Erlang (§NA5).

## NA2 · Where the backend lives

The spike is Haskell in the fork. D1 put M2's backend in Geng — "proves the IR
boundary is real, and builds the self-hosting muscle" — and `m2-seam.md` §DS7.1
found that it was added on the far side of the seam without the Haskell side
learning its name: a `beam` build stops at the passed stage, writes Core, and
`packages/beam-backend` reads it.

Three things lean the C backend the same way, and one is new:

- **The seam is built and carries a backend.** A `c` target is a row in the
  target table and a branch in the front end, as `beam` was (§BM23).
- **`Low` is meant to outlive C.** D4 exists so that `Low` can feed a second
  printer; M5's WasmGC backend will be Geng (D1), and a `Low` in Haskell would
  be ported for it anyway, or duplicated.
- **The backend is its own first real program.** A C backend written in Geng
  compiles, at the end of M3, to a native executable of itself. M2 needed
  `~/prj/beam-experiment` to find what the BEAM backend lacked (§EI21); M3 has a
  compiler — if it is the BEAM backend's size, 8,000 lines of Geng with every
  shape a compiler has — as its first user,
  and a native `geng-c` against the same program on node is the benchmark M3 is
  measured by. `gren-format`, 1,977 definitions and already Geng, is the second.

What stays in Haskell is **the monomorphization pass** (§NA3), for the reason
the specializer is there: the passes are the fork's (`Core.Pass`), they run
before the passed stage is written, and `Core.Pass.Specialize` already has the
matching and substitution a type-level pass needs (`matchT`, `substituteT`,
exported for `Core.Pass.Inline`). A native build would run it and write
monomorphic Core; the Geng backend never sees a type variable.

**Leaning: `packages/c-backend`, Geng, reading the passed stage; `Low` ported
from the spike rather than rewritten; monomorphization a Haskell pass that
runs for the `c` target.** The spike stays as the gate it is until the Geng
backend passes its seven programs, and is then deleted with its kernel.

## NA3 · Monomorphization, measured

R2 decides that native has no uniform boxed representation, so every
polymorphic definition is copied per type. `state-of-geng.md` §3 records what
is not built: the specializer copies only definitions a class witness rides on
(D126), and nothing produces `ETyLam`/`ETyApp`, so "Native does need it, which
makes it M3 work — and it is why the C spike checked only monomorphic
programs." Nothing had measured what it would cost or whether Core can drive
it.

**Core can drive it without the two nodes.** Every expression carries its type
(C2), so a use of a polymorphic global carries the type it is used at, and
matching the definition's type against it is the instantiation. `mono.py` does
exactly that from `main`, over 175 programs — the 144 corpus accept cases, the
30 programs `suites.py` builds, and the compiler's front end — as the passed
Core `bench/deep-tail-recursion/census.py dump` writes. Three things the walk
had to learn about Core on the way, each a fact a real pass needs:

1. **Quantification is implicit.** `Core.Lower.Expression` leaves binder types
   unquantified — "a `TForall` with no `ETyLam` to bind is decoration" — at the
   top level and in a `let` alike. A top-level definition's variables are the
   free variables of its type, and a local's are what is still free in its type
   once the enclosing instantiation is applied.
2. **A use site's function type is not in the definition's arity shape.**
   `Task.mapError` uses `composeL`, declared `(b -> c), (a -> b), a -> c`, at
   `(b -> c), (a -> b) -> (a -> c)`; and `Json.Decode.map3` uses `map2` with
   its `value` bound to a function, so the substituted type has an arrow
   inside an arrow. C3's "maximal collapse" holds for a type as written and
   has to be applied again after a substitution; matching flattens arrows.
3. **One defect** — below.

### What it costs

`copies` is (definition, instantiation) pairs against the distinct definitions
reached; `nodes` is expression nodes over every copy against every definition
once. Medians and maxima per population:

| | programs | definitions reached | copies × | nodes × |
|---|---:|---:|---:|---:|
| corpus | 144 | 100 (median) | 1.20 (max 2.59) | 1.08 (max 2.00) |
| suites | 30 | 596 (median) | 1.84 (max 4.73) | 1.35 (max 2.30) |
| the compiler's front end | 1 | 3,059 | **5.60** | **2.67** |

The front end is the number that matters, and it is where the corpus stops
being representative: 3,059 definitions become 17,120 copies, and 147,126 nodes
become 392,650. The most copied are `Basics.apR` (`|>`, 1,888 types) and
`apL` (`<|`, 1,109), which are two nodes each, then `String.Parser.Advanced.map2`
(426), `Bytes.Decode.map` (422) and `Array.map`, `foldl` and their helpers
(240 each). 2,423 distinct closed record types are reached, so 2,423 struct
layouts.

### Copying by shape, not by type

A copy of `Array.map` at `Array { name : String }` and one at `Array Token`
are the same C: after the specializer, a polymorphic definition does nothing
with a value of type `a` but move it — store it, load it, pass it, return it —
so what its code depends on is the value's **size and register class**, not
its type. The witness path is what makes that true: anything that inspects an
`a` (`==`, `compare`, `inspect`, arithmetic) does so through a witness, and the
specializer has already made those copies per type (D126). Go stencils its
generics by "GC shape" for the same reason.

The argument holds where the specializer gives up, too. A site polymorphic
recursion keeps (D649) gets its witness at run time instead of compile time.
A copy per shape still does nothing with an `a` but move it, and takes the
witness as a parameter (D763, `m3-closeout.md` §CL12).

`mono.py` keys a copy by the shape of each type argument as well: `I1`, `I2`,
`I4` (`Int`, `UInt32`, `Char`, and an all-nullary datatype, which the spike made
its tag), `I8` (`Int64`, `UInt64`), `F4`, `F8`, `U` (the empty record) and `P`
(every pointer: a record, a datatype with a field, a closure, a string, an
array). A **row variable** is keyed by the record's layout — each field's name
and shape — because it fixes the offsets of the fields beside it; that moved
the front end by one copy. Pointers are kept apart from `I8` although they are
the same size under Boehm, so that a precise collector could still be given a
pointer map (`DESIGN.md` §4.3c's reversibility).

| | copies × by type | by shape | nodes × by type | by shape |
|---|---:|---:|---:|---:|
| corpus, median (max) | 1.20 (2.59) | 1.08 (1.76) | 1.08 (2.00) | 1.04 (1.51) |
| suites, median (max) | 1.84 (4.73) | 1.11 (1.31) | 1.35 (2.30) | 1.04 (1.19) |
| the front end | 5.60 | **1.12** | 2.67 | **1.06** |

**Keyed by shape, monomorphization costs the front end 6% more code**, where
keyed by type it costs 167%. R1 already calls the extent a code-size knob and
not a semantic choice, and the knob has a setting nobody had measured.

What shape-keying asks of `Low`: a copy is named by its shapes, a datatype's or
record's layout is computed from its fields' shapes (so `Maybe { name : String }`
and `Maybe Token` are one layout, a tag and a pointer), and a closure's C
signature is its parameters' and result's shapes. It is also the right key for
the two targets after C: on WasmGC and the JVM every `P` is one reference type
(`anyref`, `Object`), so the same key gives each a copy per primitive shape and
one for everything else, which is what those runtimes want (`jvm.md` §V5).

### What stays open: 26 programs, all of one kind

A **residue** is a node whose type is still open once every enclosing
instantiation is applied. 16 corpus programs, 10 suite programs and the front
end have some (678 nodes in all). Every one read is a variable that nothing
in the program determines:

- the error type of a task that never fails — `Task x {}` from
  `Console.write`, `Task error Bytes` in `core`'s crypto tests;
- the success type of one that never succeeds — `Task.fail` into
  `Task.andThen`, `bracket`'s resource where acquiring fails;
- the message type of a `Source` nothing emits to, an empty `[]`, a
  `Result` that is never `Ok`, a `Decoder b` whose value is thrown away.

No value of such a type is ever built, so any layout serves, as long as every
occurrence of the variable gets the same one. **Leaning: default an
undetermined variable to `{}`**, `U`, which is GHC's `Any` and costs no storage;
it is the only rule that needs no analysis.

### The defect: two variables with one name

Three programs fail to match rather than stay open, and all three are one
defect. In `accept/core-crypto`'s `aesGcm`,

```gren
defaults =
    { iv = twelve, additionalData = Nothing, tagLength = Nothing }
```

is recorded in Core as `{ additionalData : Maybe a, iv : Bytes, tagLength :
Maybe a }` — **one variable where the checker has two**; the error message for
the same binding says `{ a : Maybe a1, b : Maybe a }`. Eight lines reproduce it
(`{ a = Nothing, b = Nothing }` in a `let`). The same happens in `gren-format`'s
`renderGluedLambdaField` (`comment` and `lambdaBodyBox`, both `Maybe a`) and in
the front end's `latestVersion` (four `Dict`s recorded as one `Dict k v`).

The cause is `keepName` in `Type/Type.hs`, which `toNodeTypes` uses to name the
variables of every node type in a module at once. It keeps a variable's own
name rather than renaming on a clash, on purpose: two definitions that each
write `a` in their signature are not a clash, and renaming would make a body's
type disagree with its signature, which is how a witness parameter is looked up
(§G26). The reasoning is right for **rigid** variables, which are scoped to one
definition. A **flexible** variable named from a constructor's own parameter —
`Nothing : Maybe a`, instantiated twice — is two variables with the hint `a`,
and `keepName` makes them one. Node types are the fork's alone
(`m1a-node-types.md`), so this is not stock's, and nothing but a pass that
reads types can see it: JavaScript and the BEAM erase them. §MT5's defect was
the same class — a Core type looser or tighter than the checker's — found the
same way, by a pass that believed the types.

Natively it is a wrong layout, not a crash: the monomorphizer would bind `a` to
the first field's type and lay out the second field with it. **It is to be
fixed before monomorphization is built**, and `mono.py`'s mismatch column is
the test: zero across the 175 programs.

## NA4 · The corpus a native target can run: 116 of 144

`census/corpus.py` classifies every accept case by what running it needs. A case
declares no runtime of its own — the harness writes one into the manifest
(`run.py`) — so what decides is its `requires` and what it imports.

| | accept cases |
|---|---:|
| **portable: `core`'s effects only** | **116** (100 `pure`, 12 `task`, 4 `main`) |
| needs a `c` row of its own (`inbound-round-trip`, `outbound-round-trip`) | 2 |
| needs `c` rows in a package (`log-lines`: `Log`, and `core`'s `Outbound.out`) | 1 |
| JavaScript only — the 25 `geng-beam` does not run | 25 |

Of the 116, 104 link no host extern but `Console.write`; the other 12 link
`Process.sleep` (8), `Time.now` (2), `Time.every` (2) and one each of the rest
(§NA6). The BEAM runs 119: these 116 and the three with `erlang` rows. Three of
the BEAM's are recorded divergences — `bytes-widths` (A1's non-finite floats),
`main-stalled-exit-status` and `time-every-closed-source` (D372's stall
detection) — and a native runtime, with IEEE floats and one process, should
pass all three.

The 25 are ten FFI cases that are about `js` (`ffi-roundtrip`, `source-fan-in`,
`task-cancel-stops` …), whose native twins are `c` rows rather than an `os`
package, and fifteen `node` and package cases:

| | cases | native needs |
|---|---|---|
| P5's `os` modules as written | `node-filepath`, `node-filehandle-metadata`, `node-process`, `node-childprocess` | `Os.Path`, `Os.File`, `Os.Env`, `Os.Process` (`node-process` also asks for the platform and architecture, which P5 does not list) |
| `os` with streaming reads | `node-filesystem`, `node-childprocess-spawn` | a `Stream` over a file or a pipe, and a timer beside a child |
| outside P5 | `node-filesystem-watch`, `node-signals`, `node-http-server`, `node-httpclient`, `core-stream`, `core-crypto`, `core-crypto-unreleased`, `inspect-core-types`, `main-crash-exit-status` | `Os.Net` is post-M3 (built since, `m4-puritty.md` §VA66, Dnene41); signals are not portable (P5 rule 3); crypto and Web Streams have `js` rows only; the crash case's expected text is V8's |

So **the portable corpus is M3's floor and the `os` package is its second
half**, as the `beam` package was M2's.

## NA5 · The primitive table: 178 live, and what each backend spent on it

`Core.Prim.allPrims` has 186 entries (`Core/Prim.hs`), 7 of them retired and
`DebugLog` without a type, so **178 live primitives** — D73's "~150" has grown
with `Task`'s context and map (D449, D477) and the float-word conversions.
`census/prims.py` compiled every accept case with `GENG_DUMP_PRIMS` and
`census/sizes.py` counted each group's implementation (lines, then lines of
code):

| group | live | the corpus reaches | JavaScript | BEAM `geng_prim.erl` |
|---|---:|---:|---:|---:|
| `IntOp` | 59 | 59 | 142 / 78 | 212 / 65 |
| `FloatOp` | 28 | 22 | 42 / 25 | 253 / 130 |
| `ConvOp` | 34 | 34 | 132 / 65 | 212 / 106 |
| `StrOp` | 18 | 18 | 140 / 107 | 175 / 77 |
| `BytesOp` | 8 | 8 | 63 / 38 | 80 / 29 |
| `ArrOp` + `TransientOp` | 7 + 7 | 7 + 6 | 107 / 72 | 69 / 18 |
| `TaskOp` | 17 | 17 | 736 / 480 (the scheduler) | 74 / 26 (the scheduler is `geng_rt`) |

The seven the corpus never reaches are exactly `prim-coverage`'s own
`prims-unreachable` list (`f32_abs`, `ceil`, `floor`, `sqrt`, `trunc`,
`f64_abs`, `tr_length`), and eight more are reached only by `prim-coverage`.
A native case reaches between 7 and 171 primitives, median 26, so **a C kernel
of about 30 primitives runs half the corpus**, and `prim-coverage` is the case
that says the table is complete, as it was on the BEAM (§BM19.5–§BM19.10).

What C makes different from both hosts, group by group, is §NA9's: `IntOp` is
where C's undefined behaviour lives, `FloatOp` and `ConvOp` are where its
floating point and its locale do, and `StrOp`'s semantics are the BEAM's —
both are UTF-8 with byte offsets (D8), so `geng_prim.erl`'s `StrOp` rows are
the specification to port rather than JavaScript's.

## NA6 · `core`'s host rows: ten, and none of them is hard

`census/externs.py`: `core` has 18 externs. Five `@externPure` have a Geng body
every backend compiles (`Bytes.Decode.guard`, `Json.Value.parseWith`, both
`shortestDigits`, and `String.split`, which also has `js` and `erlang` rows),
so native needs nothing for them. Three are the BEAM boundary's
(`Inbound.check`, `Outbound.out`, `Migrate.check`) and are reached only by the
three cases in §NA4 that need `c` rows. **The ten `@extern`s are what a C
runtime has to supply:**

| extern | C |
|---|---|
| `Console.write`, `Console.writeErr` | `write(2)` in a loop until every byte is written *(built as `fwrite` to stdio's buffer instead, §NA26, and `write(2)` again since D532, `m3-os.md` §OS15)* |
| `Time.now` | `clock_gettime(CLOCK_REALTIME)`, milliseconds as `Int64` |
| `Time.here` | `localtime_r`'s `tm_gmtoff` |
| `Time.getZoneName` | `TZ`, then `/etc/localtime`'s link, then `/etc/timezone`, then the offset — `geng_core_time.erl`'s order |
| `Time.every`, `Time.cancel` | a timer in the scheduler's heap, emitting into a `Source` and retired when `emit` answers `closed` (D486) |
| `Process.sleep` | a timer in the same heap, cancellable (§NA7) |
| `Random.entropy` | `getrandom(2)` |
| `Bytes.hostEndianness` | a constant |

**No `c` row exists anywhere** — in `core` or any package; the three in the
tree are corpus cases (`accept/ffi-extern-body`, which has a body, and two
rejects). `Core.Target` already maps `ExternC` to `Native`. The rows above are
543 lines of JavaScript and Erlang together in `core/src/Ext` today; `Time.js`
is 41 lines and `geng_core_time.erl` 121.

## NA7 · The runtime: D18's premise has not held since `race`

D18 (2026-09-04) says "M3's native runtime interprets `Task` synchronously with
blocking I/O, single-threaded", and `portable-core.md` P7 spells it out:
`Task.concurrent` runs its children **sequentially**, `Source.next` with no
pending emitter is a crash "since nothing in a single-threaded blocking runtime
could ever wake it", and timers are packages the `os` runtime does not provide.
§N7.2 already amended the first part — the interpreter is to be "a scheduler
with one process, not a direct recursive evaluator" — and §N7.4 says "M3's
single-threaded interpreter has no cancellation".

**The corpus contradicts all three**, and the reason is what M1b added after
D18: `Task.race`, `Process.sleep` and `Time.every` in `core` (D339's table of
P1's effects), cancellation that waits for release handlers (D107, D108), and
`Source` (D71). Portable cases a sequential evaluator gets wrong:

| case | what a sequential, blocking runtime does |
|---|---|
| `task-race` | the first child, a bracketed `sleep 5000`, wins; the loser is never started, so "released the loser" is missing |
| `task-parallel` | a child waits on a `Source` a later child closes: deadlock in argument order; and a `race` must cancel a child asleep for 5 s |
| `task-context` | a loser listed first sleeps 5,000 ms and wins; a spawned child closes a gate its parent waits on |
| `task-combinators` | `map2` must answer the second child's failure; a killed sleeping process runs on |
| `time-every` | two tickers fan into one `Source` while the reader is parked — P7's crash rule kills it |
| `time-every-closed-source`, `main-stalled-exit-status` | need stall detection: an empty run queue and no live timer is exit 1 with §E18's line |
| `concurrent-cancel-waits`, `prim-coverage` | right output, after sleeping through 5 s waits instead of cancelling them |

So the native runtime is **§E18 itself**, as JavaScript's and the BEAM's are:
process trees of §E18.1's nodes, a run queue drained in batches, waits with
tokens, kills that collect release handlers, `concurrent` and `race` as a scope
that settles once, and `Source` with one parked reader. The JavaScript helpers
that implement it are 575 lines (374 of code) plus 84 for `Source`
(`Generate/CoreJS/Prim.hs`); `geng_rt.erl` is 1,650 but carries OTP too.

**What it waits on is only a clock.** None of the 116 portable cases needs a
file descriptor's readiness: the one external wake is a timer, and a console
write may block. So the loop is: drain the run queue; if it is empty and a timer
is live, `clock_nanosleep` to the earliest deadline and fire it; if it is empty
and none is, `main` has stalled. That is simpler than an event loop and is
still not D18's blocking evaluator. **`poll` arrives with the `os` package**,
the day something waits on a pipe, a child, `inotify` or a socket beside a
timer (`node-childprocess-spawn`, `node-filesystem-watch`, `node-http-server`),
and not before.

This amends D18, P7 and §N7.4, which are to say what §N7.2 already does:
one thread, one scheduler, §E18's semantics, and a blocking call only where
nothing else could be waiting. §N7's other obligations are unchanged and are
cheaper for it — release handlers already hang off the process state in §E18
(§N7.4's "not the C stack"), and `concurrent`'s order stays unspecified (§N7.3).

## NA8 · Boehm and the stack, measured

**D5 holds; its cost is object size, not collection.** `alloc-heavy/` is C in
the shapes `Low` emits, best of three at `-O2` (seconds, and ns an
allocation):

| workload | never free | `GC_malloc` | `GC_malloc_atomic` where there is no pointer |
|---|---|---|---|
| a list of 10 × 10M cells, folded | 1.16, 11.6 ns (RSS 2.3 GB) | 1.71, 17.1 ns (23 collections, 425 ms, RSS 484 MB) | — |
| a tree, 42M allocations | 0.76, 18.0 ns | 1.08, 25.7 ns | — |
| 100M closures over one `Int` | 0.85, 8.5 ns | 0.78, 7.8 ns | 0.64, 6.4 ns |
| 200M boxed `{ x, y }` | 1.62, 8.1 ns | 2.85, 14.3 ns | 2.01, 10.1 ns |
| 240 MB live and nine lists of garbage | 1.16 | 2.23 (heap 922 MiB) | — |

So Boehm costs 1.4–1.9× a heap that never frees, and the arena is not free
either (half a second to a second of page faults per 1–3 GB). Three findings a
decision has to take:

- **An atomic twin of `geng_alloc`.** Pointer-free objects — a record of
  scalars, a string, a byte block, a closure whose environment holds no heap
  pointer (its code pointer is into the text) — are 1.4× faster allocated
  atomic, and `Low` knows which they are from their representations.
- **Object size is the largest effect.** The spike lays out `Cons Int` in 24 B
  (a tag, four bytes of padding, then the payload); moving a leading 4-byte
  field into the tag's padding makes it 16 B, which Boehm still puts in a 32 B
  slot while all-interior-pointers is on (its default adds a byte to every
  object). Both together take the list from 1.68 to 0.96 s and its heap from 434
  to 154 MiB. Turning interior pointers off needs a rule that emitted code never
  holds only an interior pointer to a live object, or `GC_REGISTER_DISPLACEMENT`
  for the offsets it does hold, and an optimizer that keeps a derived pointer
  and drops the base is the risk.
- **Parallel marking is off unless asked for, and should stay off.** It halved
  the tree's collections (199 → 91 ms) and made small frequent ones 2.5× slower
  (the records, 2.9 → 7.1 s); a list does not parallelize.

**The toolchain.** The nix store's Boehm 8.2.12 is linked against nix's glibc
2.42 and will not load into a program linked by the system's gcc against glibc
2.39; `build-boehm.sh` builds the release against the system's. A backend that
emits C needs the C compiler, its libc and Boehm to come from one place, which
for this repository is `devbox.json`, as OTP 27 is for the BEAM (§BM24.1).

**D19, prototyped with Boehm** (`deep-stack/`). `main` calls `GC_INIT()`, then
runs the program on a thread `GC_pthread_create` makes with a 1 GiB stack and a
1 MiB guard; the thread installs its own `sigaltstack` and a `SIGSEGV` handler
that checks the fault address against the guard, writes the message with
`write(2)` and exits 3. It works:

| | |
|---|---|
| the default 8 MiB stack, a naive `sum` over a million | `SIGSEGV`, 139 |
| 1 GiB: `sum` over 1M, 10M, 60M | 0.05, 0.52, 2.8 s |
| 1 GiB: `sum` over 70M, 100M | the message, exit 3 |
| 2 GiB: `sum` over 100M | 4.7 s |

A 16-byte frame is about 67 million a GiB and a 128-byte one 8.4 million.
Boehm scans only the used part of a stack, conservatively, at 50–90 ms a GiB
on one core, and every cell held only from a deep stack survived a collection;
the negative control, a disguised pointer, is collected as it should be. Four
things the prototype found: a thread Boehm was not told about aborts the
program the first time it allocates, so the program thread must be Boehm's; the
stack's pages stay resident after a deep recursion returns (`madvise` would
give them back); a frame larger than the guard is the one hole, closed by gcc's
default `-fstack-clash-protection` and to be passed explicitly to clang; and
Ubuntu's gcc adds a stack-protector canary to a frame that takes a local's
address, which doubles a small frame.

The alternative — raise `RLIMIT_STACK` and re-exec — also works, and passes the
huge limit on to every child process. **Leaning: the thread.**

## NA9 · What C's semantics ask of the emitted code

**Integers** (`int-ub/`). Wrapping `+`, `-`, `*` and `negate` done in the
unsigned type and cast back is byte-identical to signed arithmetic under
`-fwrapv`, in gcc and clang at `-O2`, and without either both compilers fold
`i + 1 > i` to true. The one cost found is an `Int` loop counter clang would
vectorize if overflow were undefined (7.5 ms against 35.5), which generated code
rarely has and the hand-written kernel avoids by indexing with `size_t`.
`INT_MIN / -1`, `INT_MIN % -1` and a division by zero are `SIGFPE` on x86 for
all eight widths; A3's guards cost nothing measurable (1.26 → 1.24 ns). A shift
of a negative value left, or by the width or more, is undefined; `shl` and
`ushr` shift the unsigned type. A float-to-integer cast out of range is
undefined, and A10 saturates in Geng before the primitive, whose precondition
is "in range". The spike's seven programs are clean under
`-fsanitize=undefined,float-cast-overflow`.

The spike's primitives are out-of-line calls into `geng_kernel.c`, so every `+`
is a call: 1.04 ns against 0.18 inline. **The kernel's primitives are
`static inline` in a header.**

**Floating point** (`float/`). Four rules, each with the measurement that
makes it one:

- **`-ffp-contract=off`, always, explicitly.** gcc with `-std=gnu17` and
  `-march=native` fuses `a * b + c` into an FMA — in one expression, across
  `static inline` primitives, across two statements — and changes fdlibm's
  answers (sin 140 differences over 20,027 inputs, cos 77, tan 162, pow 6 …);
  clang fuses a single expression even under `-std=c11`, and on aarch64 at its
  default target. `-std=c11` alone stops gcc and not clang; gcc ignores
  `#pragma STDC FP_CONTRACT OFF`. With the flag both compilers give zero
  differences, which is D331 and `m2-fdlibm.md`'s bit-for-bit rule on one
  more target.
- **Never `-ffast-math`**, and x86-64's SSE (`FLT_EVAL_METHOD` 0) rather than
  x87, which `-m32` would emit.
- **Never `setlocale`.** Under a `de_DE` `LC_NUMERIC`, `strtod("3.25")` is 3
  and `printf` writes `3,25`. A program starts in the `C` locale and the
  runtime leaves it there; Geng's strings are UTF-8 and need none. This is
  the C half of M7's EUC-KR item: the locale is the program's data, not the
  runtime's mode.
- **glibc's `strtod` is correctly rounded** — it matched Python's `float` on
  all 249,995 strings tried, hard cases and 50,000 exact midpoints among them
  — so `ConvOp`'s parse can be it, in the `C` locale.

**What could not be measured:** i386 and aarch64 at run time, musl's `strtod`,
and Windows.

## NA10 · Compile time, and how the output is cut

`compile-time/` times gcc and clang on generated C of `Low`'s shape (wall
seconds; peak memory):

| | 100k lines, one unit | 100k, 16 units at once | 1M lines, one unit | 1M, 16 units |
|---|---|---|---|---|
| gcc `-O0` | 2.8 | 0.47 | 29.7 (1.8 GB) | 4.4 |
| gcc `-O2` | 12.3 | 1.48 | 149.8 (2.8 GB) | 13.5 |
| clang `-O0` | 1.2 | 0.32 | 10.6 | 1.9 |
| clang `-O2` | 11.1 | 1.41 | 108.7 | 13.5 |

Time is linear in size, and 16 units at once cost 1.7–2× the CPU (the header
is read in every unit) and a seventh to a tenth of the wall time. A program's
C is therefore **cut into units and compiled in parallel**, which costs
inlining across units unless LTO is on, and the header of types and prototypes
grows with the program (35,000 lines at a million). How many lines of C the
front end's 155,807 shape-keyed nodes make is not known until `Low` exists;
it is the number that decides the default optimization level for `geng make`.

## NA11 · The C ABI: both directions, and D19 in someone else's process

"Backend + GC + C ABI" is M3's line, and the ABI is two things `ffi.md` decided
without a backend to hold them to.

**Calling out: `c` rows.** F1's syntax takes `c` today and `Core.Target` maps it
to `Native`; nothing implements it. On JavaScript and the BEAM what crosses an
extern is the host's own types, checked on the BEAM (D401, `Inbound`/
`Outbound`); in C there is no host type for a record or a custom type, so F2's
"handles" is what crosses, and F2's scalar rows (`int32_t`, `double`, a
`uint8_t` buffer and a length for `Bytes`, UTF-8 for `String`) are what a `c`
row sees. The two corpus cases in §NA4 (`inbound-round-trip`,
`outbound-round-trip`) and `log-lines` are the first users, and `ffi-roundtrip`
and its siblings want `c` twins.

**Calling in: F5's embedding ABI**, a `.so` with a generated header, status
returns (D21) and a handle table rooted in Boehm (D7). Two things this survey
found against it:

- **D19 was written for an executable.** An embedded library runs on the host's
  thread, whose stack Geng did not size and whose guard page and signal
  handlers are the host's — Go's runtime installs its own `SIGSEGV` handler,
  and a Go host's cgo calls run on a system stack of its choosing. The executable's design does not
  carry. What would is running each entry point on a stack Geng owns — a
  `swapcontext` onto it, which is not a thread and so not what D15 rejected —
  registered with Boehm and guarded as §NA8's is, with D21's `longjmp` back to
  the boundary from the handler. That is a prototype, not a measurement, and
  it is not done.
- **§NA8's thread rule is D20's global lock from the other side.** Boehm aborts
  on an allocation from a thread it does not know; a host calls in from
  whichever thread it likes, so every entry point registers its thread
  (`GC_register_my_thread`) under the lock. F5 has the lock and not the
  registration.

**Leaning: `c` rows and the executable at M3's first half, the embedding ABI
at its second**, with Go as the first host, as `DESIGN.md` §4.3d says ("the one
we prove against, not the one we get to last").

## NA12 · The `os` package

P5 designed the `os` surface's shape — `Os.Path`, `Os.File`, `Os.Directory`,
`Os.Env`, `Os.Process`, no descriptors, no `errno`, Rust's `ErrorKind` — and §NA4
shows which of the corpus's `node` cases it would carry: four as written, two
more with streaming reads. Three things have moved since P5 was written:

- **`Stream`** (`packages/stream`) exists and is `node`'s answer to a file or
  a pipe read in pieces; `os` has to decide whether its `File` reads answer a
  `Stream`, which is D24's first package that is `any` in its API and per-runtime
  in its rows.
- **M7's operating-system strings.** `Os.Env` is where environment variables and
  arguments are first read on native, and M7 registered that they are bytes
  before they are a `String` (Gilbert may run in an EUC-KR locale). Designing
  `Os.Env` at M3 answering `String` only would be building what M7 is to undo.
- **Capabilities** (P4, D258): `node` mints its tokens in `main`; `os` needs the
  same shape, and the rule that only the application mints.

Leaning: **`os` is M3's second half and starts as its own survey**, as
`geng/beam` did (`m2-interop.md`), with the six `node` cases as its first
corpus.

## NA13 · Held to the JVM and WasmGC (D173, `jvm.md` §V5)

- **`Low` does not become C-shaped.** §NA3's shape key is the first thing to
  hold to it: on WasmGC and the JVM every `P` is one reference type, so the same
  key gives those targets a copy per primitive shape and one for all references,
  which is what their runtimes want. What is C's alone — the atomic twin, the
  tag packing, interior pointers — stays in the printer and the runtime, not in
  `Low`'s representation.
- **No semantics on `musttail` or `goto`**: the trampoline stays D14's (D479
  made local mutual tail groups loops on every backend already).
  *D989 (`m4-puritty.md` §VA18) makes the C backend's tail calls between a
  group's members `musttail` calls under clang, the trampoline elsewhere:
  an implementation of D14's constant stack in C, not a semantics `Low`
  carries.*
- **Nothing observable on pointer identity** (D141), which a flat array and a
  struct-per-record make no easier to break than today.
- **§N7.1's transient owner** is a field of the transient from the first line.

## NA14 · What M3 is measured against

M2 had `bench/languages`: fib, `map_sum`, `word_count` and `split`, against
Erlang, Elixir and Gleam (§TT10), and `bench/js-languages` on node. The same
four workloads natively, against hand-written C as the ceiling and **Go**
(`go1.27.1` is installed) as the peer — a garbage-collected native language
whose programs look like Geng's — and against Geng's own node and BEAM
numbers, is the micro half. The macro half is §NA2's: the C backend compiling
itself, native against node, and `gren-format` over the 1.3 MB `geng fmt
--check` measures on JavaScript (4.17 s, §JS12). OCaml, the closer peer, is not
installed; nix has it, and whether it is worth the toolchain is Gilbert's.

## NA15 · What blocks the work — for Gilbert

1. **Where the backend lives.** `packages/c-backend` in Geng reading the passed
   stage, with `Low` ported from the spike (§NA2)? *Leaning: yes; the
   monomorphization pass in Haskell, beside `Specialize`.*
2. **Monomorphize by shape.** Copies keyed by each type argument's size and
   register class, pointers apart, row variables by layout — 1.06× the front
   end's code where copying by type is 2.67× (§NA3)? *Leaning: yes, and R1's
   "a code-size knob" is where it is recorded.*
3. **Undetermined variables default to `{}`** (§NA3)? *Leaning: yes.*
4. **Fix `keepName` for flexible variables first** (§NA3's defect)? *Leaning:
   yes, as the first commit, with `mono.py`'s mismatch column at zero as the
   test and a corpus case of the eight lines.*
5. **Amend D18, P7 and §N7.4**: the native runtime is §E18's scheduler on one
   thread, with a timer heap and stall detection, and `poll` when the `os`
   package needs it (§NA7)? *Leaning: yes.*
6. **Boehm's configuration** (§NA8): an atomic `geng_alloc`, the tag-padding
   packing, serial marking; interior pointers left on until `Low` can promise
   to keep base pointers. *Leaning: the first three now, interior pointers
   measured again on real programs.* **Taken: D488 (§NA17).**
7. **D19 as a thread with a big stack**, 1 GiB and a 1 MiB guard, exit 3 and a
   message in §E18's shape (§NA8)? *Leaning: yes; the size to be settled against
   D331's floor with a corpus case.* **Taken: D489 (§NA17), with exit 1, as
   every crash has, in place of the prototype's 3.**
8. **C's flags and rules** (§NA9): unsigned arithmetic, not `-fwrapv`;
   `static inline` primitives; `-ffp-contract=off -fno-fast-math
   -fstack-clash-protection`; no `setlocale`; a UBSan build of the corpus as a
   gate. *Leaning: all of them.* **Taken: D490 (§NA17).**
9. **The toolchain in `devbox.json`**: one C compiler, its libc and Boehm from
   nix together (§NA8)? And gcc or clang as the default? *Leaning: clang,
   which is quicker at `-O0` (1.2 against 2.8 s a 100k lines) and
   `-O2` (108.7 against 149.8 s a million); gcc kept in the harness as a
   second compiler, as `geng-hs-nopasses` is a second pipeline.*
10. **Scope and order**: the executable and `c` rows first, then the `os`
    package, then the embedding ABI with Go as its host (§NA11, §NA12)?
    *Leaning: yes, each of the last two starting as its own survey.*

## NA16 · The steps, in order

1. **`keepName`** for flexible variables, and `accept/record-nothing-fields`
   (the eight lines) — the corpus holds the checker and Core to the same
   variables. `mono.py` reads zero mismatches over 175 programs.
2. **`Core.Pass.Mono`**, shape-keyed, for the `c` target, with `{}` for what
   nothing determines; `core-golden.py` pins its output for the corpus, and a
   strict flag says no reachable binding has a type variable, as
   `GENG_SPECIALIZE_STRICT` does for witnesses. *Built 2026-09-27 (§NA19).*
3. **The `c` target** in the fork's table and the front end, stopping at the
   passed stage (`m2-seam.md`), and `devbox.json`'s C toolchain. *Built
   2026-09-27 (§NA20).*
4. **`packages/c-backend`: `Low`**, ported from the spike and widened to
   every representation §NA1 lists, and the printer; the spike's seven
   programs pass through it, and the spike and its kernel are deleted. *Built
   2026-09-27 (§NA21).*
5. **The kernel**: the primitives, group by group as §BM19.5–§BM19.9 did,
   `static inline`, with `prim-coverage` the case that says the table is done,
   and a `geng-c` harness target running what it can. *145 of the table built
   2026-09-27 (§NA22, §NA23); the rest lands with step 6 (D508).*
6. **The runtime**: Boehm behind `geng_alloc` and its atomic twin, D19's thread
   and guard, §E18's scheduler with the timer heap, the ten host rows; the 116
   portable cases pass, and the three the BEAM records as divergences should
   pass here too. *Built
   2026-09-27 (§NA24, §NA25).*
7. **`c` rows** for a package's externs, and the three cases that need them.
   *Built 2026-09-28 (§NA31, D515–D517).*
8. **The benchmark** (§NA14), and the backend compiling itself. *Built
   2026-09-28 (§NA32): both halves but `gren-format`, which waits for step 9.
   `gren-format` built 2026-09-30 (`m3-os.md` §OS21).*
9. **`os`**, a survey first. *Surveyed 2026-09-29 in `m3-os.md`, with its
   questions for Gilbert in §OS12. Built 2026-09-29 and 30 (`m3-os.md`
   §OS16–§OS21), the last step `gren-format` natively (§OS21).*
10. **The embedding ABI**, a survey first, with D19 on a host's thread
    prototyped before anything is built on it. *Surveyed 2026-10-08 in `m3-embed.md`, with
    both ways of reaching a stack Geng owns built and run from C and Go
    hosts; its questions for Gilbert are §EM12.*

## NA17 · The decisions, 2026-09-27

Gilbert took §NA15's leanings on questions 6, 7 and 8 first, and the other
seven after them (D491–D497, below).

### D488 · Boehm's configuration

- **`geng_alloc` has an atomic twin**, `geng_alloc_atomic`, and `Low` calls it
  for every object its representation says holds no heap pointer: a record or
  constructor of scalars, a string, a `Bytes` block, an array of scalars, and
  a closure whose environment captures only scalars (its code pointer is into
  the text). It is a second call behind the same seam, so §4.3c's first
  reversibility condition holds as it stands. Measured: 200M records 2.85 →
  2.01 s (§NA8).
- **`Low` packs a leading field of four bytes or fewer into the tag's
  padding**, so `Cons Int` is 16 B where the spike made it 24. It is layout
  inside `Low`, and it is what makes the next bullet worth asking again.
- **Interior pointers stay on**, Boehm's default. Turning them off took the
  list from 1.68 to 0.96 s with the packed layout, and makes correctness
  depend on the C compiler never keeping only a derived pointer to a live
  object, which emitted code cannot promise. To be measured again on real
  programs once `Low` emits them, and turned off only if it holds there.
- **Marking is serial**, Boehm's default for a program that starts no thread.
  Parallel marking halved a tree's collections and made small frequent ones
  2.5× slower. Revisited for a program with a large live heap.
- **Heap growth is Boehm's own policy**; its knobs stay environment
  variables, and nothing is tuned before a real program says what to tune.
- *Amended 2026-10-09 by D644 (`m3-sweep.md` §SW29): the executable's Boehm
  is no longer the machine's. It is compiled from the source the compiler
  carries, as the release's configure builds it, with a black list of 2^22
  pages, which a 1 GiB stack filled at the default 2^18 (§SW28).*

### D489 · D19 is a thread with a guarded stack

- The runtime's `main` calls `GC_INIT()` and runs the program on **one thread
  made by `GC_pthread_create`, with a 1 GiB stack and a 1 MiB guard page**,
  and waits for it. Rejected: raising `RLIMIT_STACK` and re-executing, which
  doubles startup and hands the 1 GiB limit to every process `Os.Process`
  spawns. The thread is needed in any case, since Boehm aborts the first
  allocation from a thread it does not know.
- That thread installs its own `sigaltstack` and a `SIGSEGV`/`SIGBUS`
  handler. A fault inside the guard is **stack exhaustion, a crash like any
  other: exit 1** (P8, as `debug-todo` and `main-crash-exit-status` pin), with
  its message on stderr written by `write(2)`. The prototype's exit 3 is not
  kept. Any other fault is re-raised with the default action.
- **The size is held by the corpus, not chosen here.** D331 makes depth a
  resource limit above a floor, and a native twin of `main-crash-exit-status`
  and a case that recurses ten million deep without a tail call are the floor
  and the crash. The message's text is settled with those cases.
- Frames larger than the guard are closed by `-fstack-clash-protection`
  (D490). Handing back resident stack pages after a deep recursion
  (`madvise`) waits for a program that needs it.
- **An embedded library is outside this decision** (§NA11): it runs on the
  host's thread, and D19 there is its own prototype in the embedding survey.

### D490 · The rules for emitted C

- **Arithmetic that wraps is written in the unsigned type and cast back**, not
  left to `-fwrapv`: the same code at `-O2` in both compilers, and correct
  whatever flags a user or an embedding build passes. Division and remainder
  carry A3's guards for zero and `MIN / -1`; `shl` and `ushr` shift the
  unsigned type.
- **Primitives are `static inline` in the kernel's header.** The spike's
  out-of-line calls make each `+` 5.8× slower.
- **Every build passes `-ffp-contract=off -fno-fast-math
  -fstack-clash-protection`**, explicitly, whatever the compiler and target.
  Neither `-std=c11` nor the `FP_CONTRACT` pragma stops contraction in both
  compilers, and fdlibm's bit-for-bit results (D331) depend on it. The target
  is x86-64's SSE; a 32-bit x87 target is refused rather than approximated.
- **The runtime never calls `setlocale`**, and parses floats with glibc's
  `strtod`, which is correctly rounded in the `C` locale a program starts in.
- **A UBSan build of the corpus is a gate** (`-fsanitize=undefined,
  float-cast-overflow -fno-sanitize-recover=all`) from the day the `geng-c`
  target runs a case.
- **Not decided here:** the default optimization level and how the output is
  cut into translation units (§NA10), both waiting on how much C the front
  end makes, and the compiler (question 9).

### D491–D497 · The other seven, 2026-09-27

Gilbert took the remaining leanings the same day. With them every question
§NA15 asked is answered, and §NA16's steps are the plan.

- **D491 · The C backend is Geng** (question 1): `packages/c-backend`, reading
  the passed stage as `packages/beam-backend` does, with `Low` ported from the
  spike and widened to §NA1's representations. The spike stays a gate until the
  Geng backend passes its seven programs, and is then deleted with its kernel.
  Monomorphization is a Haskell pass, `Core.Pass.Mono`, beside `Specialize`,
  run for the `c` target; the backend never sees a type variable.
- **D492 · Monomorphization is keyed by shape** (question 2): a copy per
  definition and per the shape of each type argument — `I1`, `I2`, `I4`, `I8`,
  `F4`, `F8`, `U`, or `P` for every pointer — with a row variable keyed by the
  record's layout. A datatype's and a record's layout, and a closure's C
  signature, are computed from shapes. The front end measures 1.06× its code
  (§NA3). Amends R1, which named the extent a code-size knob and set it at
  witnesses; for native it is set here.
- **D493 · A type variable nothing determines is `{}`** (question 3), in every
  copy, after every enclosing instantiation is applied. Its shape is `U`.
  *Amended by D676 (`m3-sweep.md` §SW37): a local's own variables are its
  type's with the quantifier taken off. The specializer binds a local's copy
  at `forall a. …`, and `Mono` took that `a` for bound, walked the copy as
  though closed and made `a` `{}`, though values of it are built.*
- **D494 · `keepName` renames a flexible variable whose name another variable
  has** (question 4), keeping rigid variables' names as §G26 needs, and it is
  built first, with a corpus case of §NA3's eight lines. `mono.py`'s mismatch
  column over the 175 programs is its measure: zero. *Built 2026-09-27 (§NA18).*
- **D495 · The native runtime is §E18's scheduler** (question 5): one thread,
  a run queue of processes, cancellation that runs release handlers, a heap
  of timers for `Process.sleep` and `Time.every`, and stall detection; it
  sleeps to the earliest deadline when nothing can run, and `poll` joins it
  with the first `os` API that waits on a descriptor. **Amends D18** (its
  "synchronously with blocking I/O" becomes "on one thread"), **`portable-core.md`
  P7** (`concurrent` and `race` run as §E18 says, not sequentially; `Source.next`
  parks as it does everywhere; `Process.sleep` and `Time.every` are `core`'s),
  and **`concurrency-native.md` §N7.4** (cancellation exists at M3). D18's
  Linux-only scope and portable `os` API stand.
- **D496 · The toolchain is devbox's** (question 9): a C compiler, the libc it
  links and Boehm come from `devbox.json` together, as OTP does for the BEAM.
  **clang is the default compiler**; gcc is a second `geng-c` configuration in
  the harness, since the two differ where D490 had to be explicit.
- **D497 · The order** (question 10): the executable and `c` rows first, then
  the `os` package, then the embedding ABI with Go as its first host, each of
  the last two beginning as its own survey, and D19 on a host's thread
  prototyped before anything is built on it (§NA11).

## NA18 · Step 1 built: a flexible variable is renamed on a clash (D494)

Built 2026-09-27, compiler `ef2dcc61` and core `3431c52`.

`Type.Type.toNodeTypes` no longer registers each name as it meets it. It
collects every named variable in the module's node types first, then decides:

- **kept** as it stands: a rigid variable, for §G26's reason, which `keepName`
  gave and which still holds; and every variable a top-level annotation
  reaches. `toAnnotation` has already named and published those, and the
  elaborator matches an annotation's context against a node type by name
  (`Type.Resolve.solverContext`), so renaming one there would move a published
  constraint off its variable;
- **renamed** on a clash: any other flexible variable whose name another
  variable already has, by `addName`, as a message does (`a` becomes `a1`).
  Its name was a hint copied from the scheme it was instantiated from, and two
  `Nothing`s are two variables that both carry it.

The kept names are registered before any renamed one, so a flexible variable
never takes a name a signature uses later in the module, which in a `let`
inside that signature's definition would be a clash in scope.

### What it moved besides Core's types: three test lines in `core`

The census found it before any gate did. `core`'s own suite stopped compiling
at three lines: `Expect.equal Nothing (Maybe.andThen (\a -> Just a)
Nothing)`, the same with `(\a -> Nothing) (Just 1)`, and `Expect.equal Nothing
(Result.firstOk [ Err 1, Err 2, Err 3 ])`. Each compares a `Maybe` whose
element type nothing decides, which `classes.md` §0 makes an ambiguity error,
as `reject/ambiguous-type` holds. They compiled because the undetermined
variable was named `a`, a numeric variable elsewhere in the module was named
`a` too, and the elaborator's defaults are keyed by name (`_envDefaults`), so
the number's default, `Int`, closed both. **Whether a program type-checked
depended on what an unrelated variable was called.** That is the defect's
second face, and the fix closes it with the first: the three lines now say
`Maybe Int` through a helper, as the module's `equalWithStringError` already
did for `Result` (core, 806 tests on node and on the BEAM, as before).

`reject/ambiguous-beside-a-number` is that face as a case:
`inspect (Result.firstOk [ Err "no" ])` beside an unannotated `add a b = a + b`.
Built at compiler `92df3d42`, before the fix, the module compiles as far as its
`main`; after it, the `inspect` is §0's ambiguity error at `Maybe a1`.

### How the corpus holds it

`accept/record-nothing-fields` is §NA3's eight lines, a `let` of
`{ first = Nothing, second = Nothing }` used at `Int` and at `String`. It
passes everywhere, before and after, because JavaScript and the BEAM erase
types; what holds it is its Core. The dump leaves types out, so a case may now
say `"core-types": true`, and `core-golden.py` has its own modules dumped with
every node's and binder's type (`GENG_DUMP_TYPES`, which names modules, so no
dependency's digest moves). Its golden reads `defaults : { first : Maybe.Maybe
a, second : Maybe.Maybe a1 }`.

### Measured: no mismatch in 176 programs

`mono.py` over the census again (`bench/native-survey/mono/census-d494.txt`:
the 175 programs and the new case): **mismatches 9 in 3 programs → 0**, the
front end's 5, `core-crypto`'s 2 and `gren-format`'s 2 among them. The other
columns say what the old names were hiding:

- **Residue 678 nodes in 27 programs → 689 in 31.** The new case has 2, its
  own undetermined `a2` and `a3`. Three node suites (`http-server`,
  `http-client`'s server, `websocket`) have 3 each where they had none: a
  `Task x1 {}` from a task that never fails, §NA3's first kind of residue,
  which was called `x` like a bound variable in scope and so read as
  determined. It was a wrong binding, not a closed one.
- **Copies keyed by type** rise in fifteen programs (the most,
  `core-integration`, 2,478 → 2,744), because an open instantiation is keyed
  by its variables' names and they are distinct now. **Copies keyed by shape**,
  what D492 builds, move by at most eight (`websocket` 84 → 92); the front
  end's are 3,430 → 3,427, still 1.12× its definitions and 1.06× its code.

### One message moved

`reject/instance-context-not-discharged` says `Box (a1 -> a1)` where it said
`Box (a -> a)`: `identity`'s instantiated `a` is flexible, and `Box a`'s
parameter, which the derived instance's signature carries, is rigid and keeps
`a`. The variable in the message is not `Box`'s, and it no longer shares its
name. Renaming is module-wide, not scoped to a definition, so a flexible
variable avoids every signature's names; that costs a digit in a message and
nothing else, and scoping it would need the definition each node sits in,
which the naming walk does not have.

## NA19 · Step 2 built: `Core.Pass.Mono`, shape-keyed (D491–D493, D498)

Built 2026-09-27, compiler `3f33014d`: `compiler/src/Core/Pass/Mono.hs`, in native's
default passes and nobody else's.

What it does is §NA3's walk with the writing added. Every closed top-level
binding, and every `main`, is walked where it is; a use of a polymorphic global
is matched against the global's type, each variable is read as a shape (a row
variable as its record's layout), and the use becomes a reference to the copy
for those shapes, which is made in turn. A `let` binding whose type is still
open under the copy's substitution is copied the same way, per key its uses ask
for, and bound where it was; one nothing uses is dropped. What is still open in
any node once every substitution is applied is `{}` (D493), a row variable
closes its record, and a quantifier goes. So after the pass no binding a
program reaches has a type variable in it, which `GENG_MONO_STRICT=1` checks on
the linked program as `GENG_SPECIALIZE_STRICT` checks witnesses. It runs after
`specialize`, whose per-type copies are what makes shapes enough (D492), and
before `inline`, so that what the inliner copies is monomorphic already.

### D498 · How a shape is written in Core

- **A copy's variables become shape types**: `Basics.$I1`, `$I2`, `$I4`, `$I8`,
  `$F4`, `$F8` and `$P`, names no source can write since `$` cannot appear in
  one; `{}` for `U`; and for a row, the closed record of its fields at their
  shape types. So `Array.map` at `Array Token` and at `Array { name : String }`
  is one binding, `map$kPP`, whose types say `Array $P`.
- **A copy is named by its key**: the binding's name, `$k`, and each variable's
  shape in sorted order (`pair$kI4P`); a row is `R` and the sixteen hex digits
  of its layout's fingerprint (eight until review-2026-11-21 P7, which found
  two layouts could share them unnoticed; `Specialize.reorder` now refuses two
  bindings with one name). Each code is self-delimiting, and the name is a
  function of the key alone, as D456 made the specializer's. `$m` was the first choice and is
  `Core.Pass.Case`'s prefix already.
- **A type in a monomorphic program is concrete or a shape, and the backend
  lays both out by one rule**: a scalar by its width, an enum by its tag, a
  datatype by the shapes of its arguments, a record by its fields' names and
  shapes, anything else a pointer. A reference to a copy keeps the concrete
  type it was used at, so `Maybe Token` at a use and `Maybe $P` in the copy
  meet, and they are one layout by that rule. `Mono.shapeOf` is the rule's half
  in the fork, and `Low`'s layout has to agree with it: were `Low` to unbox a
  one-constructor, one-field datatype, its shape would stop being `P` here too.

Decided in the building, not asked: it is the representation D492 left open,
and the C backend is the first reader it has. *Accepted by Gilbert as written,
2026-09-27.*

### What it found on the way

- **`core`'s runtime types look like enums.** `String`, `Task`, `Source`,
  `Process.Id` and the two transients are declared with a constructor nothing
  builds (`type String = String -- NOTE: The compiler provides the real
  implementation`), so "every constructor has no field" made each of them
  `I4`: `record-nothing-fields`' second copy came out `defaults$kUI4` where it
  is `defaults$kUP`, and `Maybe.withDefault`'s `I4` copy was inlined at a
  string. JavaScript erases types, so the corpus ran green on it; the pinned
  types are what showed it. `Mono.provided` names them, each a pointer.
  `Process.Id` is one because the BEAM's is a pid and JavaScript's an object;
  if the native runtime makes it an integer, it moves to `I4` here with it.
- **An unannotated `main` is polymorphic.** `accept/main-exit-status`'s is
  `Task x {}`, so it had a variable, was taken for a generic definition, was
  never walked, and the strict check named it. A `main` is a root nothing
  instantiates, so its variables are ones nothing determines, and it is walked
  where it is with them `{}`.
- **A local annotation's variables are the signature's.** In `both : a -> …`,
  a local `f : a -> a` is the outer `a`, rigid (`f 1` is a type error), so one
  name is one variable within a definition and substituting by name is
  right; a local `f : b -> b` used at `Int` and at `v : a` is `f$kI4` and
  `f$kP` inside `both$kP`. Checked on a probe, not pinned.

### How it is held

- **`run.py`'s `geng-hs-mono`** runs the corpus on node with native's pass list
  (`NATIVE_PASSES`) and `GENG_MONO_STRICT=1`. JavaScript does not need the
  copies, but it runs them, so every copy, name and rewritten reference is held
  to what the program answered before the pass, and a program the pass leaves a
  variable in does not build.
- **`core-golden.py`'s `mono/`** pins every accept case's own modules after
  native's passes, and `mono/deps.sha256` their dependencies per case, as
  `passed/` is pinned. A copy's name says its shapes, so the untyped dump
  shows which copies a program asked for.
- **`accept/mono-shapes`** uses `same : a -> a` at one type of every shape —
  `Int`, `Char`, `Bool`, an enum, `Int64`, `UInt8`, `Int16`, `Float`,
  `Float32`, `{}`, a string, a record, a `Maybe`, an array and a function —
  a two-variable `pair`, a row-polymorphic `relabel` at two layouts, a
  generalizing local at two shapes, and a `Nothing` nothing determines, and is
  `"core-types"`, so `mono/mono-shapes` pins each copy with its types:
  `same$kI1` … `same$kU` (eight, the pointers one), `pair$kI4P`, two
  `relabel$kR…`, `wrap$kI4` and `wrap$kP`.

### Measured

- **The suites.** `suites.py` with native's passes and `GENG_MONO_STRICT=1` in
  its environment: **31 of 31 pass at their counts**, node and BEAM, `core`'s
  806 and `core-integration`'s 1,022 among them (a measurement, not a gate).
- **The front end** (`Main`, as `build_front_end.sh` builds it), with and
  without `mono`:

  | | without | with | × |
  |---|---:|---:|---:|
  | bindings emitted, `specialize` alone | 3,015 | 3,428 | 1.14 |
  | bundle, `specialize` alone | 3,389,857 B | 3,721,495 B | 1.10 |
  | bindings emitted, every pass | 2,146 | 2,440 | 1.14 |
  | bundle, every pass | 4,161,759 B | 4,398,113 B | 1.057 |
  | build, every pass | 10.1 s | 11.5 s | |
  | the build's peak memory | 570–585 MB | 772–775 MB | |

  §NA3's census predicted 3,427 shape-keyed copies from 3,059 definitions
  reached, 1.12×, and 1.06× the code; the pass makes 3,428 bindings where the
  linker keeps 3,015 without it. The census counts definitions reached and the
  linker bindings kept, which is why the two denominators differ by 44.
- **The front end monomorphized is still the compiler.** Built with native's
  passes, it compiles `Main` to a bundle byte-identical to the one the ordinary
  front end compiles.

### What it leaves for the backend

- **A closure is called at the arity its type says, which need not be the arity
  it was built with.** `apR : a, (a -> b) -> b` at `b = String -> Int` calls
  its function with one argument and gets a closure back, and the closure it is
  handed may take two (C3 collapses `Int -> (String -> Int)`). That was true of
  polymorphic code before this pass and is not made by it, but it is `Low`'s
  now: a call through an unknown closure needs an apply that handles the
  closure taking more or fewer arguments than the call gives, as OCaml's
  `caml_applyN` does. Registered.
- **A generalizing `let` of a value is evaluated once per copy.** A `let` bound
  to a record of two `Nothing`s used at two shapes is two records built. It is
  pure, so only the time is the program's; `Debug.log` in one would print
  twice. Not measured, since no program the corpus has does much of it.
  *It was not only time: a right side that writes in place, a `Builder` or
  puritty's terminal, writes once for each copy, and a use that only reads a
  field asked for a copy at `{}` of its own. Since Dgmk123 (`m3-sweep.md`
  §SW47) that use takes a copy another use asked for. Since Dgmk124
  (§SW48) a value that may write or log is not generalized at all, so it has
  one copy.*
- **A library's generic exports have no copies.** The pass is not told the
  roots and copies only what a closed binding reaches, which is a program's
  whole world and not an embedded library's. That is §NA11's survey's.

## NA20 · Step 3 built: the native target, to the passed stage (D499, D500)

Built 2026-09-27, compiler `ba379793`, compiler-common `3f9f5f4`,
compiler-node `11e0525` and core `f8922f5`. §NA16's third step asked for the `c` target in the fork's
table and the front end, stopping at the passed stage, and the C toolchain in
`devbox.json`. The table had the target already — `Target.Native`, `native` in a
manifest, `ExternC` its extern language — and the binary already stopped a build
with no backend wherever `GENG_STAGE_WRITE` said (§BM23: `Generate.emit` asks
for a backend only where one is needed). What stood between a program and its
passed stage was two walls, one behind the other:

- **The manifest.** A `native` application's runtime has to be one the target
  reaches — `any`, `os` or below `os` (`m1b-manifest.md` §MF9.5, D405) — and
  the compiler built for none of them but `any`, which has no `main`.
- **D320's gate.** Past the manifest, every program that prints was refused,
  since `Console.write` had `js` and `erlang` rows and no `c` one:

  ```
  core
      Console: write (js, erlang), writeErr (js, erlang)
  ```

### D500 · A native application runs on `os`, and the compiler builds for it

`Compiler.Runtime.toPlatform` answers `node`'s platform for `os`, as D405 made
it answer for `beam`: in the backend a platform decides which `main` a program
may have, and `node`'s is D72's `Task Never {}`, a native program's too. Nothing
of Node's reaches an `os` build through it: `runtimesFor "native"` does not
reach `node`, and the gate keeps the `node` package's externs out. The wire's
`Program.runtime` says `node` for an `os` build, as it does for `beam`, and
nothing reads it.

`linux`, `darwin` and `windows` stay unbuilt: they are for packages below `os`,
and there is none until the `os` package is (§NA12). A native application says
`runtime = "os"` and `target = "native"`; `runtime-node-for-native` holds the
table's refusal of anything else.

The lists that name the runtimes the compiler builds for were three string
literals, two of them already stale (`PackageInstall`'s said `any, browser and
node` after D405). They are `Runtime.built` and `Runtime.builtNames` now.

**The front end's `NO BACKEND FOR THE TARGET`** said the compiler "has one
backend, which writes JavaScript". It says now that it writes JavaScript for
`js` and Erlang for `beam`, and that a build for another target can still stop
after the passes with `GENG_STAGE_WRITE=passed:<directory>`, which is what a
`geng make` of a native application answers until `packages/c-backend` exists.

### D499 · `core`'s ten host externs have `c` rows

Each of §NA6's ten `@extern`s has a row beside its `erlang` one, and the symbol
is the Erlang module and function joined: `geng_core_console_write`,
`geng_core_console_writeErr`, `geng_core_time_now`, `_here`, `_every`,
`_cancel`, `_getZoneName`, `geng_core_process_sleep`,
`geng_core_random_entropy`, `geng_core_bytes_hostEndianness`. The name keeps the
Geng function's case, as the Erlang row does, so a row in one language says what
it is in the other without a table. No C defines them yet: they are what §NA16
step 6's runtime supplies, and the rows are here now because the gate asks for
them before anything else can be measured.

The three BEAM-boundary externs (`Inbound.check`, `Outbound.out`,
`Migrate.check`) have no row, and nor does `log`: those are step 7's, with the
three cases §NA4 names.

### How it is held: `geng-c`

`run.py`'s `geng-c` builds every case as a `native` application on `os`, with
`GENG_STAGE_WRITE=passed:` and `GENG_MONO_STRICT=1` in every build's
environment, and adds a second process to an accept case's build:
`harness/core-pass`, `geng-hs-staged`'s identity pass, reading the stage back
with `Geng.Core.Wire` and failing unless it writes the same bytes. That is the
reader `packages/c-backend` will have, so the stage a native build leaves — a
monomorphic program whose types name D498's `Basics.$I4` and the rest — is held
to reach Geng intact before any Geng is written against it. A case that builds
is then skipped, with a skip that says it built (`Target.unrun`); a case refused
at the gate is skipped naming the externs with no `c` row (`Target.unbuilt`), as
`geng-beam` names what it has no Erlang for. The stage variable is in a reject
case's environment too, so a build nothing refuses exits 0 as a finished native
build will, rather than on `NO BACKEND FOR THE TARGET`, which `run_reject` would
count as the refusal.

Measured, the whole corpus on `geng-c`: **0 failures**. Of 146 accept cases,
**118 build and are read back** — §NA4's 116 portable cases and the two added
since, `record-nothing-fields` and `mono-shapes`; **3 are refused at the gate**,
exactly §NA4's (`inbound-round-trip`, `outbound-round-trip`, `log-lines`); and
25 require what the target has not (`extern-js`, `node`, `stream`, `crypto`),
`geng-beam`'s same 25. The 72 reject cases are refused, their wording checked
where it was recorded for `geng-hs`.

`reject/extern-target-gating-native` is `extern-target-gating-beam` for native,
and holds D499 as well: the refusal names the application's `js`-only module
and not `core`, which it named first before the rows.

### The toolchain (D496), and what nix adds to it

`devbox.json` has `clang` (21.1.8), `gcc` (15.3.0) and `boehmgc` (8.2.12), all
from the nixpkgs revision OTP 27 is pinned to, so the compiler, the glibc it
links (2.42) and Boehm are one set. Both compilers build and run an
allocation loop against Boehm (200 lists of 100,000 cells, 205 collections, the
same sum), and the binary runs outside `devbox` too, the store's paths being in
its `RUNPATH`. §NA8's mismatch — the store's Boehm refusing to load into a
program linked against the system's glibc — does not arise, and
`build-boehm.sh` is the survey's alone.

**nixpkgs' compiler wrapper hardens every compile, and one of its flags is
D490's refusal.** `NIX_HARDENING_ENABLE` is set in the devbox environment, and
the wrapper adds, with nothing on the command line asking:

| flag | from | what it does to emitted C |
|---|---|---|
| `-fwrapv` | `strictoverflow` | signed overflow defined; **UBSan's `signed-integer-overflow` check is off** |
| `-fstack-protector-strong` | `stackprotector` | a canary in every frame with an array |
| `-fzero-call-used-regs=used-gpr` | `zerocallusedregs` | registers cleared on every return |
| `-D_FORTIFY_SOURCE=2` | `fortify` | checked `memcpy` and the rest |

plus `-fstack-clash-protection` (D490 asks for it), PIE and `relro`. Measured:
`INT_MAX + 1` under `-fsanitize=undefined -fno-sanitize-recover=all` runs to
completion and prints `-2147483648` under both compilers as devbox sets them
up, and with `NIX_HARDENING_ENABLE=""` both report the overflow and exit 1.
D490 writes wrapping arithmetic in the unsigned type so that it does not depend
on `-fwrapv`; with the wrapper's `-fwrapv` in every build, a signed operation
that D490 missed would be correct under devbox and wrong under any other
compiler, and the UBSan gate D490 makes would not see it. **So a native compile
the harness or the build runs sets `NIX_HARDENING_ENABLE=""`** (part of D500),
from the first one step 5 makes, and the flags are D490's and nothing else; whether a released build wants any of the
wrapper's hardening is its own question, measured when there is a program to
measure it on.

One more thing a step-5 target needs: the harness puts only the profile's
`bin` on `PATH`, and the wrapper finds Boehm's header and library through
`NIX_CFLAGS_COMPILE` and `NIX_LDFLAGS`, which only `devbox run` or `devbox
shell` sets. A compile from the harness either runs under `devbox run` or passes
the profile's `include` and Boehm's `lib` itself.

### What it leaves

- `geng make` of a native application answers `NO BACKEND FOR THE TARGET`, and
  `GENG_STAGE_WRITE=passed:` gives the stage. The Geng side of the seam — a
  `Terminal.Native` that runs the binary, the C backend and the C compiler, as
  `Terminal.Beam` does — is step 4's and step 5's.
- The ten symbols are declared and not defined (step 6).
- A gate-refused compile prints `Success!` after its error; it is what
  `extern-target-gating-beam` has recorded since §BM23, and is not this step's.

## NA21 · Step 4 built: `packages/c-backend` (D501–D504)

Built 2026-09-27, compiler `063cc1e5`. §NA16's fourth step asked for `Low` ported from the spike and
widened to every representation §NA1 lists, and the printer, with the spike's
seven programs passing through it and the spike and its kernel deleted. What
exists now:

| | lines | what |
|---|---:|---|
| `Geng.C.Low` | 2,348 | a linked program to `Low`: shapes, layouts, closure conversion, the calling convention, eval/apply's nodes, the trampoline |
| `Geng.C.Print` | 1,760 | `Low` to C text, reading no `Core.Type` |
| `Geng.C.Build` | 132 | a stage directory's bytes to C, for the two drivers there will be |
| `runtime/geng.h`, `geng.c`, `geng_prim.h` | 250 | the closure header, the allocators, the crash and the entries; the spike's bump allocator and its fifteen primitives until steps 5 and 6 |
| `harness/c-backend/Main.geng` | 151 | the driver: a stage in, `program.c` out, from the program's roots or `--root` |

(Line counts are after `gren-format`, which lays out more lines than the spike's
Haskell did; the spike was 2,660 lines for nine `Rep`s.)

**The link moved.** `Geng.Beam.Link` is `Geng.Core.Link` in `packages/core-wire`:
it was the BEAM backend's port of `Core/Program.hs`'s `link`, and it is now two
backends'. Nothing in it changed.

**The spike is gone.** `Core.Low`, `Generate.LowC`, `GENG_SPIKE_C` and
`GENG_SPIKE_ROOT` are deleted from the fork (−1,694, −966 and the hooks), with
`harness/spike/kernel/` and `FINDING.txt`; the finding stays where
`m1a-c-spike.md` wrote it down. The seven programs are `harness/native/` now,
and `harness/spike.py` is `harness/native.py` (D504).

### D501 · A value's C type is its shape

`Low`'s `Rep` had nine cases; `Geng.C.Low`'s `Shape` has D492's eight less
`Row`, since a row variable is a closed record by the time a type holds it:

| shape | C | what |
|---|---|---|
| `I1` `I2` `I4` `I8` | `int8_t` … `int64_t` | the integers, `Char`, and an all-nullary datatype's tag |
| `F4` `F8` | `float`, `double` | |
| `U` | `geng_unit` (`uint8_t`) | `{}` |
| `P` | `void *` | everything else |

**Every pointer is `void *`**, in a local, a parameter, a field and a result.
A function's C signature is then a function of its shapes alone, so a copy
`Mono` made at `$P` and the concrete code that calls it with a `Maybe Token`
have one signature, and a closure's code is cast at an indirect call to exactly
the type it has — which is the spike's cast argument, made by shapes where it
was made by `Rep`s. A use reads through a cast: `((struct geng_r_… *) p)->f_x`.

**A layout is named by its key**, so it is a function of the tree: a record's
struct by its fields and their shapes (`geng_r_offset_I4__t_P`), a datatype's
by its name and its arguments' shapes (`geng_d_core__Maybe__Maybe__P`), which
is D498's rule — `Maybe Token` and `Maybe $P` are one struct. **Each
constructor is a struct of its own, the tag first**, so a leading field of four
bytes or fewer sits in the tag's padding with nothing moved: `Cons Int` is a tag,
an `int32_t` and a pointer, 16 bytes, which is D488's packing. A constructor
with no field of a type that has some is one static object and allocates
nothing. An object with no `P` field is allocated by `geng_alloc_atomic` (D488).

**Names are paths, not counters.** A C name is escaped injectively (an escape
is `_` and a lowercase letter, so `__` is only where two parts meet:
`g_core__Array__map_dkPP`), and a local is its Core name and the path of the
node that bound it, a lifted lambda its binding's name and the lambda's path.
`Low` threads no state and names nothing twice, and the same stage prints the
same C.

The corpus holds `Low`'s half of the shape rule to `Mono`'s (`Mono.shapeOf`,
`Mono.provided`, the open item §NA19 registered): were the two to disagree about
a type, a copy `Mono` keyed `$P` would be called with a scalar, and the C does
not type-check (below).

### D502 · Eval/apply

§NA19 registered it: after monomorphization a closure may be called with fewer
arguments than it takes (`apR` at `b = Int -> Int` hands its function one), or
more (a closure of one that answers a closure, called with two). The spike's
calls were all at the closure's arity.

- **A closure is `{ code, info }`**, and a capturing one a struct of its own
  with its captures after the header. `info` is a static `geng_info`: the
  arity, and for each number of arguments short of it, the function that makes
  a partial application holding them.
- **A call through a closure goes through `geng_apply_<shapes>`**, one per call
  signature, which switches on the arity: the same, a direct cast call; fewer,
  a call with as many as it takes and the rest applied to the closure it
  answers, through the helper for what is left; more, `info->paps[n - 1]`. A
  result that is not `P` cannot be a partial application, and crashes there.
- **The function makes its own partial applications**, because it is the only
  one that knows the shapes of the arguments it has not been given yet: a
  partial application of `f` holding `j` arguments is a struct of the closure it
  was made from and the `j` values, its code calls `f` with them and its own,
  and its `info` has the makers for holding more. A function of arity `m` that
  is ever a closure carries `m − 1` codes and `m(m − 1)/2` makers.
- A known function given fewer arguments than it takes is one maker call; given
  more, a direct call and an apply of the rest.

`harness/native/apply-arity` holds all of it: a partial application of a
partial application (`add3_1_1`), a closure of two called with one through a
type variable, a closure of one called with two, and a capturing closure through
`apR`. It answers 1430 under clang, gcc and UBSan.

### D503 · The inliner keeps the concrete side of a shape

The corpus found it on the first run: 16 cases failed on `access .t` from a
variable typed `$P` in `Bytes.Encode.writeSequence`. `mono` leaves a reference
to a copy at its concrete type (D498), and then `inline` inlines the copy —
`apR$kPP`, `|>` — binding each parameter by a `let` at the copy's type, `$P`,
where the argument was a `{ offset : Int, t : Transient }`; a field read from
that variable had lost the record it reads. Binding at the argument's type
instead made the other side visible on `json-test-suite-messages`: a lambda
inlined at `f x` inside `Maybe.map$kPP` builds a record, and the call it is
inlined at is the copy's, typed `$P`, so retyping the result to the call's type
lost the record there.

Neither side is always the specific one, and D498 lays a shape and the type it
stands for out alike, so `Inline.bindAll` keeps both: **`refine` takes the
concrete side of every shape it meets**, structurally — a parameter's `let` and
the inlined result are typed by it. It is two lines of `bindAll` and a
twenty-line function. Nothing but a shape type is ever replaced, so a program
without shapes compiles as it did. Two pinned goldens moved with it, and nothing else in
`core-golden.py`: `mono-shapes`' `relabel` binds its two records at `{ count :
Int, label : String }` and `{ flag : Bool, label : String }` where it wrote the
row `{ r | label : String }`, and `record-nothing-fields`' copy binds `Maybe
Int` where it wrote `Maybe $I4`.

### D504 · The spike's gate is the C backend's, and the corpus holds the rest

`harness/native.py` builds each of its programs as a `native` application on
`os` whose `main` prints the `answer`, runs `harness/c-backend` over the stage
with `--root=<Module>.answer` — the C `main` prints the root by its type, since
there is no runtime to run a `main` with — and compiles the C three times:
clang `-O2`, gcc `-O2`, and clang with `-fsanitize=undefined,float-cast-overflow
-fno-sanitize-recover=all`, which is D490's UBSan gate from the first program
rather than from step 5. Every compile has D490's flags, `NIX_HARDENING_ENABLE=""`
and `-Werror`. The same application under `geng-hs` is the cross-check, as it was
the spike's. Two programs join the seven, for what the spike never reached:
`apply-arity` (D502) and `patterns` — a boxed constructor's tag, an array's
length, a string's literals, a nested pattern, a record update. All nine pass:

```
closures 211 · custom-types 2049 · deep-self-recursion 10000000 · float-arith 4.0
int-arith 322 · mutual-recursion 1 (geng-hs diverges) · records 212
apply-arity 1430 · patterns 83
```

`mutual-recursion` runs ten million deep on D14's trampoline, as it did in the
spike. X5's budget — a kernel function only where the linker reported one
missing — went with the kernel: a primitive is `@prim` now, and step 5 writes
the table.

**The corpus is the rest of the gate.** `run.py`'s `geng-c` adds two steps to
each build: the C backend over the stage, linked from `main`, and `clang
-fsyntax-only -Werror` with D490's flags over what it prints. There is no
kernel to include, so `--prototypes` declares each primitive by the signature
it is called at (`geng_prim_arr_get__PI4_I4`), and the C type-checks on its own.
A program `Low` cannot lower in full is refused, naming each node, so a
representation `Low` has not reached is a failure, not a stub.

### What the corpus found

The first run printed 91 of 118 cases. Beside D503:

- **The case pass leaves a leaf's pattern whole.** A branch's variables are
  read by re-destructuring its original pattern with every test in it a
  wildcard (`Core.Pass.Case.destructure`), so `Just { first, rest }` and
  `RBNode { left = RBNode { … } }` arrive nested, as a case of one alternative
  and no fallback. Such a case is known to match — the tree has tested it, or
  the frontend proved it covers the type — so `Low` reads every variable out of
  it, through constructors, records and arrays, and tests nothing (103 of the
  first run's refusals). A case of more alternatives still refuses a nested
  refutable pattern; none reaches it.
- **An array's case is a switch on its length** (27): the tree tests an array
  by how many items its pattern has. A pattern with a rest is refused and none
  reaches it.
- **An extern's C signature is the call's.** `Mono` leaves an extern with a row
  alone, so `hostEndianness : e -> e -> Task x e` is called at an enum, which is
  `int32_t`, and declared from its type it took two pointers. A `c` row is
  declared by the signature the program calls it at, as a primitive is.

After them, all of it: **118 of 118 cases print, and all type-check.** The
three §NA4 names are refused at the gate for want of rows, as before, and the
25 about JavaScript are skipped.

### Measured

`bench/native-survey/c-size.py` builds the corpus through `geng-c`'s own steps:

- **Lines of C per program**: 108 to 47,641, median 3,242, 673,856 in all. The
  largest is `prim-coverage`, which reaches every primitive; clang compiles it
  in 0.46 s at `-O0` and 1.54 s at `-O2`, gcc in 1.11 s and 3.13 s — §NA10's
  rate (about 1.2 s for 100,000 lines at clang `-O0`), so one translation unit
  is not yet what decides the default optimization level. The front end's
  number, which does, needs its `node` externs to have rows.
- **Seven primitives are called at more than one signature**, each by an
  element's or an accumulator's shape: `arr_get` at all eight shapes,
  `arr_set`, `tr_get`, `tr_set` and `tr_push` at two to five, `str_foldl` at
  `I4` and `P` accumulators, `task_succeed` at `I4`, `P` and `U`. Those are the
  ones step 5's kernel names by shape; every other primitive has one C
  signature in the whole corpus.

### What it leaves

- **`Terminal.Native`**: `geng make` of a native application still stops at
  the passed stage. The driver that runs the backend and the C compiler inside
  the build, as `Terminal.Beam` does, carries a kernel, so it is step 5's.
- **The kernel** (step 5): `geng_prim.h` has the spike's fifteen; the table is
  178, and the seven above want a name per shape. `geng.c`'s string and array
  are stand-ins.
- **C evaluates a call's arguments in an order it does not promise.** The
  printer writes a nested call as an argument, so `f(g(x), h(y))` may run `h`
  first; only a `Debug.log` or a crash can tell, and the corpus's cases that log
  are step 6's to run. Registered.
- **D483's `|>` rewrite does not fire on native.** `Inline.pipe` matches
  `Basics.apR` by name, and `mono` has renamed it `apR$kPP` by the time `inline`
  runs, so a pipeline on native is the general inlining of a copy, which D483
  measured as a closure per step on node. Registered, for step 8's benchmark.

### Gilbert's answers, 2026-09-27

**D501–D504 are accepted as written**, D503's change to `Inline.bindAll`
among them. Two questions the step left were answered with them:

- **D505 · A primitive called at more than one signature has a C name per
  shape**, as `Mono` names a copy: `geng_prim_arr_get_I4`, `…_P`, each `static
  inline` at its exact types (D490), and only the ones a program calls are
  compiled. Rejected: one function taking the element's size at run time,
  which moves the value as bytes rather than as its C type. The seven §NA21
  measured are the list today; `--prototypes`' report is what finds a new one.
- **D506 · Every argument that is itself a call is computed into a temporary
  first**, so a call's arguments run left to right, as they do on JavaScript
  and the BEAM, and a `Debug.log` or a crash in two of them is observed in the
  same order everywhere. Rejected: hoisting only what can log or crash, which
  wants an effect analysis in `Low`, and leaving the order unspecified. The
  temporaries cost nothing at `-O2`. To be built before step 6 runs the logging
  cases.

## NA22 · Step 5, first group: the numeric kernel, and D505 and D506 built

Built 2026-09-27. §NA16's fifth step is the kernel, and it lands a group at a
time, as §BM19.5–§BM19.10 landed the BEAM's. This is the first: **`IntOp`,
`FloatOp` and `ConvOp`, 120 primitives** — the four integer widths and
`i32_clz`, both float widths, every conversion, D348's narrow widths and D391's
words. `f64_from_decimal` takes a `String` and comes with `StrOp`.

### How it is held: `harness/c-prim-diff`

`beam-prim-diff/gen.js` already writes the table the BEAM was held to: the
JavaScript the JS backend emits for each primitive, transcribed and run over
each group's edge values — every width's boundaries and their neighbours, the
products that pass 2⁵³, IEEE's zeros, infinities, NaN, subnormals and the
single-precision boundary. `harness/c-prim-diff/check.c` reads that table and
applies the C primitive of the same name. Since a primitive's C signature is
its shapes (D501) and a `UInt32` travels in an `int32_t`, the checker's table
says each argument's and result's Geng type, and decodes and prints by it.
`native.py` builds and runs it under all three of its compiles. A row for a
primitive the kernel does not have is counted and named, not failed.

```
35603 rows over 120 primitives: 0 disagreed        (clang -O2, gcc -O2, clang UBSan)
2746 rows of 25 primitives not in the kernel yet
```

It agreed on the first run. What the C had to state that the JavaScript did
not:

- **Every wrapping operation is done in the unsigned type** (D490), and every
  unsigned `Geng` type is stored in its signed twin, so `u32_lt` and `u64_lt`
  compare through `uint32_t` and `uint64_t`, and `u8_to_i32` widens through
  `uint8_t`. A same-width reinterpretation (`i32_as_u32` and the other three)
  is the identity.
- **A shift takes its count modulo the width**, as JavaScript's does; C's is
  undefined at the width or past it. An arithmetic right shift is written as
  one, since C leaves `>>` of a negative value to the implementation.
- **A3's guards stay in the primitive**: a zero divisor answers 0 (a remainder,
  the dividend), and `MIN / -1` is `MIN`, through the negation.
- **A NaN's bits are the one quiet pattern.** x86 leaves `0xFFF8…` from `0/0`,
  and `f64_bits` of it would have told the machine's NaN from JavaScript's;
  `f64_bits`, `f32_bits` and the words answer `0x7FF8…` and `0x7FC0…` for every
  NaN, as the BEAM does, whose `nan` has no bits to keep (A1).
  *Withdrawn 2026-09-27 (§NA24): wrong, and the corpus said so the first time
  it ran. JavaScript keeps a NaN's bits (D235), `accept/bytes-widths` reads four
  NaNs with payloads from bytes and writes them back, and the BEAM's answer is
  its registered divergence, not the specification. The bits are moved as bits.*
- **A `Float32` operation is done in `float`**, one rounding on SSE, which is
  JavaScript's `Math.fround` of the double operation for `+ − × ÷ √`, since a
  double holds more than twice a float's precision.

### D505, built: a primitive per shape

`Low` names each of the seven primitives §NA21 found at more than one signature
by the shape that varies, as `Mono` names a copy: an array's or a transient's
element (`arr_get_I4`, `arr_set_F8`, `tr_get`, `tr_set`, `tr_push`), a fold's
accumulator (`str_foldl`, `str_foldr`), a task's value (`task_succeed`).
Re-measured over the corpus, **no primitive is called at more than one
signature**; `arr_get` alone is called at all eight shapes, by `prim-coverage`.

`--prototypes` changed with it. The program includes the real `geng_prim.h` and
then redeclares every primitive it calls, `static inline`, at the signature it
calls it at: a primitive the kernel defines is held to its definition, since a
declaration that disagrees is a conflicting type, and one it does not is only
declared (`-Wno-undefined-internal`). So `geng-c`'s type check now holds every
call the corpus makes to the 120 against the kernel, and still 118 of 118 pass.

### D506, built: a call's arguments run left to right

`Geng.C.Print` computes an argument that is itself a call — of a function, an
extern, a closure or a CAF — into a temporary first, named for the call's node
(`Low`'s call nodes carry the path now). A primitive is a value for this rule,
except `debug_log`: nothing else a primitive does can be observed, and hoisting
`i32_add` would change no program. Measured: 8,440 temporaries over the corpus,
678,909 lines of C where there were 673,856 (+0.75%); `prim-coverage`
compiles in 0.54 s at clang `-O0`. No case the native corpus builds calls
`debug_log` — the cases that log need `node` — so the order is held by
construction until step 6 runs one. *`accept/debug-log-barrier` runs one since
D640 (`m3-sweep.md` §SW24).*

*Amended 2026-11-23 (review-2026-11-21 N2): the premise, that nothing a
primitive does but a log can be seen, stopped holding with D976, after which
a builder's push writes in place. `{ count = Builder.length s.lines, lines =
if x > 0 then Builder.pushLast x s.lines else s.lines }` printed 3 3 under
clang where node prints 2 3, since the `if` printed as statements before the
record and the read was left in the record's call; gcc, evaluating arguments
right to left, moved a push beside the read too. Now `Size.ordered` is one
table: a primitive that is seen (`debug_log`, a `source_`), frees
(`tr_drop`, `bo_drop`), ends the program (`tr_new_or_crash`) or writes in
place (a transient's or a bytes builder's writes, `bo_`'s, the `_u` appends),
and a name the primitive table does not hold, is written into a temporary of
its own; and `Size.shallow`, where a later child runs anything before its
node (a call, an ordered primitive, a statement, a `Dict` edit), binds every
child before it that is not a leaf ahead of it, as it already did for depth
(D783). A primitive that only reads, `tr_get`, is left where it is: a write
runs first only where it is written first. `accept/builder-read-beside-write`
holds the three shapes on clang and gcc. The C it adds was not counted; the
`scaling` gate's 1583 counts judged pass with it.*

## NA23 · Step 5, second group: strings, bytes, arrays and transients

Built 2026-09-27. `StrOp`, `BytesOp`, `ArrOp` and `TransientOp` land together,
as §BM19.8–§BM19.9 did, because they meet: `str_from_codepoints` takes an
`Array Char`, `str_to_utf8` answers `Bytes`, and every `Array` loop in `core`
builds through a transient. With `f64_from_decimal` that is **145 of the
table** (the other 40 are `TaskOp`'s, `debug_log` and the retired codes).

### The representations, decided in the building within D8 and R2

- **`String` and `Bytes` are one struct**: a length and a pointer to the
  bytes, UTF-8 for a `String`. So `str_to_utf8` and `str_from_utf8` are the
  identity, as on the BEAM (§BM19.8); `str_slice` and `bytes_slice` are views,
  O(1), their parent's bytes kept alive by the interior pointer Boehm sees
  (D488); and **a string literal is a static object** the program emits, where
  `geng.c`'s stand-in allocated one each time it was evaluated. D206's offsets
  are byte offsets, the BEAM's (§Z3).
- **An `Array` is a flat block whose header holds the element's size and
  whether elements are pointers.** *(Since D703, `m3-pushlast.md` §PL13, a
  slice: the flat block is one of three forms, beside a view and a growable
  buffer, and the header also says which and where the items are.)* The primitives that take or give an element
  are named by its shape (D505) and know it; `arr_slice`, `arr_append` and
  `arr_remove` do not change with it, so they read it from the header, and
  step 6's allocator reads `pointers` to choose the atomic call.
- **C7's transient is JavaScript's, transcribed**: a header of the live count,
  whether its buffer has escaped, **§N7.1's owning thread** (§NA13 asked for it
  from the first line) and the buffer. Every write answers a new header and
  marks the one it was given escaped, so a transient used again after being
  handed on copies before it writes — non-linear use is correct, and linear use
  mutates. `tr_new`'s argument is a capacity hint and does not say the
  element's size, so a buffer learns it from its first write. A bytes transient
  is a `Bytes` written in place and handed over by `bt_to_bytes` as it is, as
  JavaScript's `DataView` is.
- **The two folds call their Geng closure through an apply of their own**, one
  per accumulator shape: the program's `geng_apply_` helpers are the
  program's, and the closure may take the character and the accumulator at
  once or one at a time. `str_foldr` and `arr_insert` vary by shape as the
  seven D505 named do, and are named with them.

### How it is held

- **`c-prim-diff`, extended**: `gen.js`'s every row, now including `StrOp`'s
  ten that answer no offset, the arrays, the bytes, the two folds against a
  fixed mixing closure, and the three compositions — `bt_build`,
  `tr_build`, `tr_reverse` (the last is `Array.sort`'s shape, reading one
  transient while writing through the next). **38,349 rows over 145
  primitives, none disagreeing, under all three compiles, on the first run.**
- **`c-prim-diff/rules.c`**, 25 rows: the eight `str_` primitives whose offsets
  are the backend's, which the table cannot carry. Each is a row of
  `geng_prim_rules.erl`'s, so the two UTF-8 backends answer the same byte
  offsets; the corpus's compositions pin them to JavaScript.
- **`harness/native/strings`**: `core`'s `String.split`, `Array.sort`,
  `String.join`, `String.count`, `String.reverse` over a two-byte character,
  `String.indices`, `Bytes.fromString`, `String.toFloat` and `String.fromFloat`
  — which is Ryu written in Geng, over the first group — as one program
  answering `brown,fox,quick,the 5 9 bña 1;3;5 0.1 5.0`, 6,655 lines of C.
  It passed on its first run once its expectation was right: `5.0`, not the
  `5` first written, is R5's layout, and `geng-hs` agrees.
- **`geng-c`** type-checks every call the corpus makes to the 145 against
  their definitions: 118 of 118.

What the corpus cannot do yet is run: every case is a `main`, and a `Task`
wants §E18's scheduler, which is step 6's. `TaskOp` lands with it.

### Gilbert's answers, 2026-09-27: D507 and D508

- **D507 · A task's value is a shape-tagged slot.** The C scheduler (§E18,
  D495) moves values of every shape and hands each to a Geng closure whose
  signature is its shape (D501), so a node holds its value in a 64-bit union
  beside the shape, which `task_succeed_I4` and the rest already know (D505),
  and the scheduler calls a continuation through one switch over the eight
  shapes. Rejected: boxing every scalar a task answers, which is simpler C at
  an allocation per scalar result and a change to `Low` so that continuations
  unbox.
- **D508 · Step 5 closes at 145 primitives; `TaskOp`, `debug_log` and
  `Terminal.Native` land with step 6's runtime**, so that the first `geng
  make` of a native program makes a binary that runs, and the corpus starts
  running on `geng-c` in the same step. §NA16's steps 5 and 6 are one piece of
  work from here.

## NA24 · Step 6, first part: the runtime, and the corpus runs

Built 2026-09-27. With D508, `TaskOp` and the runtime land together. What
exists now:

- **`runtime/geng_rt.c`, §E18's scheduler** on one thread (D495): the
  JavaScript backend's `taskHelpers` transcribed — nodes, processes, the run
  queue, cancellation that waits for release handlers, `bracket`, the scopes of
  `concurrent`, `race` and `map2`, `spawn` and `kill`, D71's single-reader
  source with D377's give-back, D449's context — with the event loop JavaScript
  gets from node written out: when the run queue is empty the loop sleeps to
  the earliest timer on its heap, and when there is no timer and `main` is
  still waiting, nothing can wake it, which is the stall, reported in
  JavaScript's words and exit 1 (D263).
- **`TaskOp` in the kernel**, sixteen primitives, each a node builder.
- **`core`'s ten `c` rows**, in the `core` checkout's `src/Ext/*.c` where F1
  puts an implementation, beside the Erlang rows and answering as they do.
- **Boehm behind the two allocators, and D489's thread** (`runtime/geng.c`):
  `GC_malloc` and `GC_malloc_atomic`, marking serial (D488); the program runs
  on a `GC_pthread_create` thread with a 1 GiB stack and a 1 MiB guard, and a
  fault in the guard writes its message and exits 1. Measured: a recursion
  that is not a tail call, a hundred million deep, compiled at `-O0` by clang
  and by gcc, ends `stack exhausted: the program recursed deeper than its 1 GiB
  stack` and status 1 in 0.54 s. (At `-O2` clang makes the same program a loop
  and answers it.)

### Decided in the building

- **A Geng function the runtime calls goes through an adapter** (D507's
  second half). `and_then`'s continuation, `on_error`'s, `map`'s and
  `map2`'s functions and `bracket`'s `release` and `use` are each handed a
  static adapter the program generates for the shapes at that call site, from
  its own `geng_apply_` helpers, so an arity mismatch is handled as any other
  call's (D502) and the scheduler never dispatches on a shape to call. `Low`
  reads the shapes off the `Task x a` in the Core types, which is also how
  `task_concurrent`, `task_parallel` and `source_next` are named by their
  element (D505) and `task_fail` by its error.
- **A `c` row whose Geng type is a `Task` is D193's convention in C**: called
  with its arguments and then the `geng_wait *` it answers through
  `geng_succeed` or `geng_fail`, returning what cancels it or nothing. The
  program wraps a call of one in a binding node holding the arguments. A Geng
  function a row is handed — `core`'s rows are handed the constructors they
  answer with — is called through `geng_call_*` in `geng.h`; a general way for
  a package's rows is step 7's.
- **`Debug.todo` crashes in JavaScript's words**, `Error: ` and the place, then
  the message (`accept/debug-todo`), as §BM19.8 made the BEAM's.

### What running the corpus found

`geng-c` now compiles every case with the runtime and `core`'s rows under
D490's UBSan build (`-O1 -fsanitize=undefined,float-cast-overflow
-fno-sanitize-recover=all`), which makes it D490's UBSan gate over the corpus,
and runs it. **The first run passed 115 of 118**; the three were:

- **`bytes-widths`: a NaN's payload.** §NA22 had `f64_bits` answer the one
  quiet pattern for every NaN, following the BEAM — whose `nan` cannot carry
  bits, which the corpus records as *its* divergence (A1). JavaScript keeps
  the bits (D235) and so can C: they are moved as bits now, and §NA22's
  paragraph is withdrawn where it stands.
- **`debug-todo`**: the wording, above.
- **`json-deep`: out of memory**, on the bump allocator, and with Boehm under
  it, **more than five minutes at `-O2`** where JavaScript takes under a
  second. `str_append` copied both sides, and `Json.Encode` builds a
  100,000-level document by appending to one accumulator: quadratic.
  JavaScript's strings are ropes and the BEAM appends to a binary in place, so
  a string's bytes are in a buffer with room now, and an append to a string
  that ends where its buffer's written bytes end writes into the room and
  answers a longer view — every string already made sees only bytes before
  that end, so none changes — and otherwise copies into a buffer of twice the
  size. **0.89 s**, and the case passes.

And one warning, which D490's `-Werror` made a failure: gcc at `-O2`, having
inlined a `keep`, saw a payload read on a path where the value might be the
four-byte static `Nothing`, and could not see that the tag test closes the
path. A nullary constructor's static object is a union of every constructor of
its type the program has now, as large as anything read through it.

**After them, 118 of 118**: every accept case the native target builds runs
and prints what the specification says, with `main-stalled-exit-status`,
`time-every-closed-source` and `bytes-widths` — the three the BEAM records as
divergences — among them.

## NA25 · Step 6 closed: `geng make` builds a native program

Built 2026-09-27, compiler `c1360f72`. D508 put `Terminal.Native` in step 6, so that the first
`geng make` of a native application makes a binary that runs; it does:

    geng make Main --output=app       the front end and the passes, then here:
      app.native-build/program.c      linked, lowered and printed (Geng.C.Build)
      app.native-build/geng*.{c,h}    the runtime, which the compiler carries
      app                             the C compiler over those and each
                                      package's src/Ext/*.c, with Boehm

`Terminal.Native` in the fork is `Terminal.Beam`'s shape without a release or
an escript: the binary runs with `GENG_STAGE_WRITE` and stops at the passed
stage, and this process finishes the build. Measured on the `closures` probe:
6.8 s for the whole `geng make`, an ELF executable that prints 211.

### Decided in the building

- **The runtime is carried** (`Geng.C.Runtime`, D389's reason for the BEAM's):
  `geng.h`, `geng_prim.h`, `geng.c` and `geng_rt.c` as strings the compiler
  writes beside the program, generated by `./harness/native.py --embed` and
  held to the files by a plain run of that gate. A package's `src/Ext/*.c` is
  found at its own path, as F1 puts it.
- **The C compiler is the machine's**, found as D390 finds `erlc`:
  `GENG_CC`, then `clang` on `PATH` (D496). `GENG_CFLAGS`, split on spaces, is
  added to its command line, which is how a machine says where Boehm's header
  and library are when its compiler does not know; the harness passes the
  devbox profile's.
- **A user's build is `-O2`**, with D490's flags whatever else is asked and
  `NIX_HARDENING_ENABLE` empty (D500), and no warning flags. §NA10's open
  question, the default optimization level, is answered for now by the
  corpus's size — `prim-coverage`, the largest, is 1.8 s at clang `-O2` — and
  stays open for the front end's.
- **A build of modules with no `main` is refused**: a native library is the
  embedding ABI's (§NA16 step 10).

### How it is held

`run.py`'s `geng-c` is `geng-beam`'s shape now: one step, the command a person
runs, and the executable. The flags come in through `GENG_CFLAGS` — D490's
UBSan build and `-Wall -Wextra -Werror` — so the target is still the corpus's
UBSan gate. The `harness/core-pass` read-back and the `--prototypes` type check
of §NA20–§NA23 are gone from it: the stage is read by `Geng.C.Build` inside the
build, and every call is compiled against the whole kernel. **218 case-runs: 184
pass, 34 skip**, the 118 accept cases and every reject case among the passes.
A native `geng make` given `GENG_STAGE_WRITE` stops at the stage and compiles
no C, as §NA20 documented: `native.py`, which links from `answer`, and
`bench/native-survey/c-size.py` read the stage that way. The first gates run
found that the new target had refused the variable as `Terminal.Beam` does.

Measured, the ten gates together: **3,819 s**, `run.py` the longest at 3,709
s — twice §BM's last measure, since `geng-c` now builds and runs every case in
full; `geng-c` alone is 458 s at `-j 3`.

### What it leaves

- **`geng run` of a native application** still goes through `Terminal.Run`'s
  node or escript; it wants the executable run instead.
- **`Debug.log`**, and **D489's floor and crash as corpus cases**, are in the
  register (§NA24).

## NA26 · `Console`'s rows write through stdio, and a stack crash loses what they wrote

Found 2026-09-28, reading `core`'s `src/Ext/geng_core_console.c` against §NA6.
§NA6 has `Console.write` and `writeErr` as `write(2)` in a loop until every
byte is written. What §NA24 built is `fwrite` to `stdout` or `stderr`: the task
succeeds once stdio's buffer has the bytes, `writeErr` flushes `stdout` first,
and the runtime flushes both when `main` completes (`geng_run_main`) and before
a crash's message (`geng_crash`, `geng_crash_todo`), and `geng_debug_log`
flushes `stdout` before it writes.

One exit does not flush: D489's fault handler, which on a fault in the guard
writes its message with `write(2)` and calls `_exit(1)`. It cannot call
`fflush`, which is not async-signal-safe, and `_exit` does not flush. When
`stdout` is a file or a pipe, stdio buffers it fully, so what `main` wrote
before running out of stack is lost. Measured with
`main-crash-exit-status`'s program built by `geng make` with `-O0` added
through `GENG_CFLAGS` (at `-O2` clang makes the recursion a loop, §NA24):

| `stdout` is | what reaches it | stderr | status |
|---|---|---|---|
| a terminal | `before the crash` | the stack message | 1 |
| a file | nothing (0 bytes) | the stack message | 1 |

That breaks P8's claim as the case states it, that what was written before a
crash is not lost with it. Nothing in the corpus shows it:
`main-crash-exit-status` is node's (`"requires": ["node"]`), and its native
twin is D489's open corpus case (§NA24).

`Console`'s doc comment says a write's task completes "once the runtime has
taken the text", which stdio's buffer satisfies; the ordering it promises
holds either way. What differs is the crash, and the cost: a `write(2)` per
call is a system call per `Console.write`, where the buffer is one per 4 KiB.
**Not decided.** The ways out are `write(2)` as §NA6 has it; stdio line
buffered, which still loses a partial line; or a buffer of the runtime's own
that the fault handler can hand to `write(2)`, since that is async-signal-safe
where `fflush` is not. To be settled with D489's corpus cases, which are what
would hold it. *Settled 2026-09-29 as D532 (`m3-os.md` §OS15): `write(2)`, held by
`accept/os-stack-crash`.*

Go is a data point (measured 2026-09-28, go 1.27.1): its `os.Stdout` is an
unbuffered file, so each `fmt.Print` is a `write(2)`, and text printed just
before `os.Exit` or a crash is never lost. A Go program that wants a buffer
asks for one with `bufio.Writer` and flushes it itself.

## NA27 · `Os.setExitCode`, a stopgap for a native program's status

*It moved to `Os.Env.setExitCode` with §OS13's third step (`m3-os.md` §OS18).*

Built 2026-09-28. Until today a native program could end with 0 (`main`
completes) or 1 (a crash, or the stall), and nothing else: P8 puts a chosen
status in the runtime's package (`Node.setExitCode`, `Beam.setExitCode`, and
`Os.Env.exit` as P8 guessed at `os`'s), and §NA16's ninth step, the `os`
package, is a survey not yet started.

### D509 · `packages/os` has `Os.setExitCode`, and nothing else yet

Gilbert, 2026-09-28: add `setExitCode` to native now, as a stopgap, with its
argument's type not decided.

- **`github.com/geng-language/os`**, in `packages/os`, declares `runtime =
  "os"` and `target = ["native"]`, as `packages/beam` declares `beam`. Its one
  module is `Os`, named as `Node` and `Beam` are, and it exposes one function:

      setExitCode : Int -> Task x {}

  It has `Node.setExitCode`'s and `Beam.setExitCode`'s meaning: the status the
  program ends with once `main` completes, the last one set winning, and the
  program not ended by it. A crash is still 1.
- **Its row is `geng_os_setExitCode`** in `packages/os/src/Ext/geng_os.c`,
  D193's convention as `core`'s rows are, answering at once. It is the first
  `c` row outside `core`, and it needed nothing of §NA16 step 7: that step is
  a general way for a package's row to be handed a Geng function, and this one
  is handed an `Int`.
- **The runtime keeps the status.** `geng_set_exit_status` in `geng_rt.c`
  sets it, and `geng_run_main` answers it where it answered 0, so it reaches
  the process through `geng_main` and D489's thread as 0 did. It is in
  `Geng.C.Runtime`, regenerated by `./harness/native.py --embed`.
- **The name and the module are provisional.** When the `os` survey places
  the rest (`exitWithCode`, the arguments, the environment), `setExitCode`
  moves with them if they move; there are no users (the project is
  unreleased), so the move costs a corpus case.

### Not decided: `Int` or `UInt8`

A POSIX parent sees the status's low eight bits (`WEXITSTATUS`), so an `Int`
is truncated by the kernel: 256 reads as 0, a success, and -1 as 255. The
choice is between keeping node's and the BEAM's `Int`, and saying the width
in the type with D342's `UInt8`. Windows is the argument against a byte: its
status is 32 bits, and `os` has `windows` under it (D24). Measured, for
comparison, Go 1.27.1's `os.Exit(code int)`, which does not check the code
and whose documentation says only "for portability, the status code should
be in the range [0, 125]" (126 and up mean things to a shell):

| `os.Exit(n)` | status seen |
|---|---|
| 3 | 3 |
| 255 | 255 |
| 256 | 0 |
| 257 | 1 |
| -1 | 255 |
| 100000 | 160 |

`Os.setExitCode` behaves the same today, since the row hands the `Int` to
`exit`'s status unchanged. Go also has no `setExitCode`: `os.Exit` ends the
program at once, deferred calls not run, and a `main` that returns exits 0.

### How it is held

`accept/os-exit-status` sets 2 and then 3, writes a line after, and says the
program writes both lines and exits 3. The case needs the feature `os`, which
only `geng-c` has, and a native project's shell in `run.py` holds
`packages/os` as a BEAM one holds `packages/beam`. The `exit` key in
`case.json`, which until now only gave a crash's status beside
`stderr-first-line`, gives a completing program's status too
(`harness/README.md`). Changing the expected status to 2 fails the case, as it
should.

## NA28 · `geng run` builds and runs a native program

Built 2026-09-28. §NA25 left `geng run` of a native application going through
`Terminal.Run`'s `node` or escript. It is §BM25's shape now: the build `geng
make` does, headless, into `.gren/app`, and then that executable.

```
geng run Main
  .gren/app.native-build/     the stage and the C, gone when the build succeeds
  .gren/app                   the executable, and what this then runs
```

### D510 · `geng run` compiles the C at `-O0`

Gilbert's, 2026-09-28. A `geng run` build is scratch and is run once, so it
compiles at `-O0` where `geng make` keeps `-O2`; D490's flags are the same in
both. `GENG_CFLAGS` comes after the level on the command line, so an `-O` in it
is the one the compiler takes, for either command. Measured over
`accept/prim-coverage`, the corpus's largest program, with only Boehm's paths
in `GENG_CFLAGS`, twice each: `geng make` 10.9 and 10.8 s, `geng run` 7.5 and
7.4 s, the run included. §NA10's question, the default level for `geng make`,
stays open.

### Decided in the building

- **The executable is started as itself**, with no shell and no interpreter.
  §BM25.2 runs `escript <path>` rather than the shebang because the escript's
  interpreter has to be the one the build resolved; a native program has
  none, so nothing is resolved. Its status is `geng run`'s: `Os.setExitCode`'s
  (D509) and a crash's 1 (D489) reach the caller. As on the BEAM, the program
  is given no arguments.
- **An earlier run's `.gren/app` goes before the build**, as
  `Terminal.Beam.forgetProgram` does for the BEAM. The one successful build
  that writes no program is one a person's `GENG_STAGE_WRITE` stopped at the
  stage (§NA25), and it is now refused as `THE BUILD STOPPED AT THE STAGE`
  where it would have run the last program built.
- `Terminal.Run.RunConfig`'s `escript : Maybe String` is a `Runner` now:
  `Escript`, `Executable` or `ByPlatform`.
- **`geng test` on a native project is not built.** It still builds through
  the binary's own backend, which has none for native. *Built 2026-10-17
  (`m3-closeout.md` §CL13, D759, D764).*

### How it is held

`native.py` runs `accept/prim-coverage` and `accept/os-exit-status` both ways,
`geng make` and `./app` against `geng run`, and demands the same bytes on
standard output, the same status, and the status the case gives: 4,462 bytes
and 0, and 3 (D509). As §BM25.3 says of the BEAM, the compile is headless, so a
build that printed progress to standard output would be caught here and by
nothing in `run.py`. Under the harness `GENG_CFLAGS` carries `-O1` for UBSan,
so this holds what runs, not the level.

### Not decided: one application for two targets

An application's `geng.toml` chooses one `target` and one `runtime`
(`packaging.md` K8), and its platform package follows from them (`node`, or
`os`). A program that uses only `core`, as a `Task Never {}` `main` writing to
`Console` does, builds for either. Today a person can have both by keeping two
manifests over one source tree, and that works as it stands, measured with two
project directories whose `source-directories` is `["../src"]`: `geng run Main`
in each prints the same line, through `node` in one and the executable in the
other. K8's `--target` flag, which "overrides the manifest for the one build",
is not built, and cannot be only a flag: the runtime and the platform
dependency change with the target. In the register.
*Decided 2026-09-28 as D519 (§NA34): the manifest lists the runtimes an
application can be built for, with per-runtime source directories and
dependencies, and the build chooses one.*

## NA29 · Survey: `#line`, so that gdb, perf and coverage see Geng

Asked 2026-09-28: what it takes for a debugger, a profiler and a coverage tool to
map a native program back to its Geng source. The C a native build compiles
said nothing about it: every Core node carries a span (C5), and
`packages/c-backend` dropped all of them — `Low`'s `Expr` has no field for one.
The BEAM backend closed the same gap with a `-file` attribute per form
(§BM21); C's equivalent is the `#line` directive, which the compiler carries
into DWARF's line table, and every tool that reads the line table then reports
the Geng file and row.

This is a survey, measured with a prototype that is **not** in the tree:
`bench/line-survey/c-backend.patch` and `inline.patch` are it, and
`bench/line-survey/build.py` builds its two programs (`shapes`, a custom type,
a `when`, a non-tail recursion and a lambda; `fib`, a longer run) with a
`GENG_CC` wrapper that keeps the build directory `geng make` deletes. Tools:
clang 21.1.8 and gcc 15.3.0 (devbox), gdb 15.1, perf, gcov 15.3.0 (from the
store path of devbox's gcc), and an `llvm-cov`/`llvm-profdata` of LLVM 21.0.0.

### NA29.1 · The prototype

- **`Low` wraps a node in `XAt { file, row, body }`** where its location
  differs from its parent's, the file named as §BM21 names it — the package
  and the module's path, `app/Main.geng`, `core/Basics.geng`, since C5 keeps no
  paths. Every function body is rooted at its location, since a C function
  starts in C's own lines. Ten functions in `Low` and `Print` learn the node,
  each in a line or two.
- **`Print` writes a marker line where a location starts and ends**, and one
  pass over the text makes them directives. `#line N` renumbers every line after
  it, so a node printed as ten lines of C would claim ten rows counting up from
  N; the pass gives **every C line under a Geng location its own `#line`**, and
  writes `#line <true line> "program.c"` where the Geng code ends, so the
  helpers, the eval/apply table and the entry keep their own lines.
- A call hoisted into a temporary (D506) is on the temporary's line, so that
  line has the call's row and not its parent's.
- A function's head and closing brace have its body's location: the compiler
  puts the prologue and the epilogue there. Before that change, 26.6% of `fib`'s
  samples under perf were on `program.c`'s head and brace lines.

### NA29.2 · What gdb shows

At `-O0 -g`, with gdb's `set substitute-path` from `app` and `core` to their
directories: `break Main.geng:28` stops there, `bt` names Geng files and rows
through recursion, `list` shows Geng source, `step` and `next` move by Geng
rows. Through a closure the backtrace is Geng, the eval/apply helper
(`program.c`), and `core`'s `Array.foldlHelp` at `Array.geng:1130`.

**The Core passes lose the call site, and that is the finding that matters
most.** The first build had no code at all on `area`'s lines (15–20) or on
`depth`'s `if` (24): the arithmetic and comparisons were inlined from `core`
and their nodes carry `Basics.geng`'s rows (C5 wants that: an inlined node's
span names the module it came from, `Core.Pass.Inline`). `break Main.geng:20`
then stopped on line 25 of another function, silently. Three changes in the
prototype, measured one at a time:

| change | where | what it fixed |
|---|---|---|
| a node from a file other than its binding's own keeps its parent's row | `Low` | inlined `core` rows inside other modules' functions: 855 of the first build's 4,175 directives named `Basics.geng`, 72 after |
| case-of-case keeps the outer case's span for the case it rebuilds | `Inline.hs` `caseOfCase` | `if n <= 0` (line 24): no code before, code after |
| an inlined body's root takes the call site's span when the body is from another file | `Inline.hs` `bindAll` | `w * h` (line 19) was line 14; `3.0 * r * r` kept line 16 only because its argument had been let-bound |

A body inlined from the *same* file keeps its own row, so `area` inlined into
`total`'s lambda is on `area`'s lines, as a C debugger shows an inline
function. What is left: `area`'s `when` is on line 14, the definition's row,
not 15; and a function the Geng inliner removed (`area`) has no symbol, so
`break Main.geng:15` works and `break area` does not.

**Locals are C's names**: `v_n_P0` for `n`, `v__dn1_12110` for a temporary
the inliner named. Values are what `Low` made them — `void *` for anything
boxed. Both are the gdb plugin's, not this survey's.

At `-O2 -g`, clang's own inlining appears as gdb's inline frames, still named
by Geng rows; `depth 5` was folded away, as C at `-O2` is; and `step` enters
the kernel's `static inline` primitives in `geng_prim.h`, which gdb's
`skip file` would hide.

### NA29.3 · Paths

gdb needs the file. **`-ffile-prefix-map=app/=<project>/src/` and
`core/=<core>/src/` at the C compile put real paths in the debug information,
under clang and gcc both**, and gdb then finds every source with no setting at
all. The C keeps C5's names, so Core and the C stay the same on every machine
and only the compile command, which `Terminal.Native` makes and which knows
every package's root, carries the machine's paths. **The map is a plain string
prefix**: `app=` also rewrote the build directory `app6.native-build/` to
`src6.native-build/`. It has to end in `/`.

Two things gdb cannot find either way: `program.c`, for the helpers' frames,
and the runtime's `geng.c`, `geng_rt.c` and `geng_prim.h`, which live in the
build directory `geng make` deletes when it succeeds.

### NA29.4 · What perf shows

`perf report --sort sym` names the Geng functions by their C names
(`g_app__Main__fib`, `g_app__Main__build__l1200`). `--sort srcline` and
`perf annotate -l` give Geng rows: after the head-and-brace change, `fib`'s
samples are `Main.geng:29` 40.6%, `Main.geng:33` 12.5%, and the rest the
kernel's primitives (`geng_prim.h:55`, 34.4%) and code the compiler merged
(`Main.geng:0`). A primitive clang inlined is reported at its own line, not at
the Geng row that called it. Short programs are Boehm's: in a 0.3 s run of
`fib`, `GC_mark_from` and `GC_push_contents_hdr` together are 28%.

### NA29.5 · What coverage shows

| tool | reports | how |
|---|---|---|
| gcc `--coverage`, gcov 15.3.0 | **Geng rows**, counts per line, and per C function where several share a row (`total` and its lambda on line 33) | the line table, so it follows `#line` |
| clang `--coverage`, `llvm-cov gcov` | **Geng rows**, counted differently from gcc's (line 24: 12 against 6) | the same |
| clang `-fprofile-instr-generate -fcoverage-mapping`, `llvm-cov report` | **`program.c` only**, by its physical lines | its coverage mapping is the source's own lines; `#line` is not read |

gcov marks a row with a `*` when a block on it never ran, and every `when` in
the C has a `default:` arm, `geng_crash("incomplete match")`, that never runs.
So a fully covered `when` reads as partly covered. A report in Geng's terms
would leave those out, which is an argument for coverage as a Core pass.

### NA29.6 · What it costs

`accept/prim-coverage`, the corpus's largest program: 89,983 lines of C with
the directives, 41,757 of them `#line`, 48,226 without. `program.c` alone,
compiled with D490's flags to an object by clang, best of two:

| | no `#line` | with `#line` |
|---|---|---|
| `-O0` | 0.47 s, 775,080 B | 0.50 s, 775,080 B |
| `-O0 -g` | 0.69 s, 1,656,192 B | 0.70 s, 1,624,584 B |
| `-O2` | 3.71 s, 894,728 B | 3.73 s, 894,728 B |
| `-O2 -g` | 4.85 s, 2,443,840 B | 4.87 s, 2,436,056 B |

**The directives cost nothing measurable and do not change the code**: the
objects without `-g` are the same size. `-g` is what costs, 0.2 s at `-O0`
and 1.1 s at `-O2`, and about twice the object.

The pass that writes them first cost 15 s: `geng make` of `prim-coverage` went
from 10.9 s to 26.2 s, because it built the 90,000 lines with `Array.pushLast`,
which copies the array on the JavaScript runtime. Accumulated as a string it
is 10.7 s, the same as without the prototype.

### NA29.7 · The corpus, with the prototype

`run.py -t geng-c`: **219 case-runs, 185 pass, 34 skip**, as without it —
UBSan and `-Wall -Wextra -Werror` see nothing in the directives. `core-golden`
moves 142 of its 149 items, 489 module files (248 after the passes, 241
monomorphized), and **every changed line is a file-table entry**: the pinned
text prints no rows, and the tables shrink because an inlined body's root and a
rebuilt case now name the call site rather than the module the code came from
(`annotated-literals`' `Case` loses `Basics`, `Float32` and `Int64`). Built,
the two `Inline` changes are a `core-golden` update with that explanation.

### NA29.8 · What it leaves

The prototype answers the survey's question: **`#line` is enough for gdb,
perf and gcov to speak Geng rows, at no measurable cost, once the passes keep
the call site.** What building it would decide:

1. **Emit `#line` always, or only under `-g`.** They change no code
   (§NA29.6), so always is the leaning: a `perf` or a crash's `addr2line`
   needs no rebuild.
2. **`-g` for `geng run`**, whose build is scratch and at `-O0` (D510): 0.2 s
   on the largest program. `geng make` without it, and a flag or
   `GENG_CFLAGS=-g` for it.
3. **The span rule in `Core.Pass.Inline`**: the call site for a body inlined
   from another file, the outer span for a case case-of-case rebuilds. It is a
   change to what C5's spans mean after the passes — the module an inlined
   node came from is no longer recorded — and it moves `core-golden`
   (§NA29.7). The BEAM's `-file` and JavaScript's source maps read the same
   spans, so all three would change together.
4. **Paths by `-ffile-prefix-map`**, one per package root, ending in `/`,
   made by `Terminal.Native`, which has the resolution. Or the backend is
   handed the paths and writes them, which puts machine paths in the C.
5. **Keep what a debugger needs**: the build directory holds `program.c` and
   the runtime's sources, and is deleted. Keeping it under `-g`, or writing the
   runtime's files somewhere stable, lets `list` work in every frame.
6. **Not answered here**: the names a person sees (`g_app__Main__fib`,
   `v_n_P0`), values (`void *`), the scheduler's frames, and a Geng process's
   pending steps — the gdb Python plugin's survey; and coverage in Geng's own
   terms, per `when` arm, which is a Core pass on every target rather than a
   C tool's report.

## NA30 · `#line` built: gdb, perf and gcov see Geng rows

Built 2026-09-28 from §NA29's prototype, on Gilbert's answers to §NA29.8 the
same day.

### D511 · Every native build writes `#line`

On every C line under a Geng location, whatever the flags: they change no code
and cost nothing measurable (§NA29.6), and a `perf` or an `addr2line` over a
build nobody asked for debug information then still needs no rebuild. `Low`
wraps a node in `XAt { file, row, body }` where its location is not its
parent's; `Print` writes markers and `lineDirectives` makes them `#line`s once
the text is whole, as §NA29.1 describes. The one change from the prototype is
that pass, which now needs only to know whether the line before was Geng's:
since every Geng line gets its own directive, the prototype's reckoning of what
the compiler's own count would say was never used.

### D512 · `--debug-info` on `geng make` and `geng run`

`-g`, and **the build directory kept** beside the program, less the stage:
`program.c` and the runtime's sources are what gdb shows for the frames that
are not Geng's, and the build deleted them. Neither command compiles with `-g`
without the flag, `geng run` included (D510's `-O0` stays). Only the native
target reads it. A `GENG_CFLAGS=-g` still works, and keeps nothing.

### D513 · The debug information names real files

The C names a module by its package and path, as C5 keeps them (`app/Main.geng`,
`core/Basics.geng`, `github.com/example/tiny/Tiny/Sum.geng`), so the C is the
same on every machine. `Terminal.Native` passes `-ffile-prefix-map` for each:
every module of the project by its own path, since the project chooses its
source directories, and every package, `core` among them, by its `src/`, each
ending in `/` (§NA29.3's collision). `program.c`, which is what the C calls
itself where the Geng code ends, is mapped to the file in the build directory.
Always passed, like D511. Measured: gdb with no settings stops at
`Main.geng:19`, in a package's `Sum.geng:10` (built at `-O0`: at `-O2` clang
folds `sumTo 10` to 55), and lists `core`'s `Array.geng` and the kept
`program.c`.

### D514 · Inlining keeps the call site's span

`Core.Pass.Inline`: the root of a copy from another file has the call's span,
and a case that case-of-case rebuilds has the outer case's (`core.md`, amended).
A copy from the same file keeps its own rows, as a C debugger shows an inline
function. `Low` gives every other node from a file other than its binding's
own its parent's location. `core-golden` moves on every item whose Core the
passes touch, and on nothing but file tables: the pinned text prints no rows,
and a module's table no longer lists a module only its inlined nodes named.
The BEAM's `-file` (§BM21) and JavaScript's source maps read the same spans,
and name the call's row where they named `core`'s.

### How it is held

`native.py` builds `harness/native-lines/` with `geng make --debug-info` at
`-O0` and reads its line table with devbox's `readelf`: every file the table
names has to exist, which holds D513, and `Main.geng` rows 16, 19, 24, 25 and
28 have to have code, which holds D514 (they had none before it, §NA29.2). A
build without the flag has to leave no build directory. Every other `geng-c`
case builds with the directives.

## NA31 · Step 7: `c` rows for a package's externs

Built 2026-09-28. §NA4 named the three accept cases a native target could not
build for want of rows: `inbound-round-trip` and `outbound-round-trip`, whose
own externs have a type variable in them, and `log-lines`, which needs `Log`'s
rows and `core`'s `Outbound.out`. All three pass on `geng-c` now, and nothing
in the corpus is skipped there for want of a row.

What the three asked of the backend was not a way to hand a row a Geng
function, which §NA27 guessed step 7 would be, but two other things: what a
row sees where its type is a variable, and what a `Handle` is when it holds a
Geng value.

### D515 · A type variable at a `c` row crosses as a slot

`out : a -> Handle` is one C function, and `Mono` leaves an extern alone, so
each use calls it at its own shape: an `Int` in one call, a pointer in the
next. Until now `Print` declared a row by the signature of its call, which
for such a row is two declarations of one function, and C has no overloading.
So **where a row's declared type is a type variable, it is handed a
`geng_slot`, and answers one**: the 64-bit union and shape tag the scheduler
already moves values of every shape in (D507). `Low` has a ninth shape for it,
`S`, which no Geng value has; `XSlot` makes one of a value at its shape
(`geng_slot_I4(x)`), `XUnslot` reads one as the shape the use asks for
(`geng_get_I4(s)`), and an extern used as a function has a wrapper per shape
it is used at. A variable inside a type (`Array a`, `Maybe a`) is a pointer
whatever `a` is, and crosses as one; a `Task`'s value was a slot already.

One of `core`'s rows had a bare variable: `Bytes.hostEndianness : endianness
-> endianness -> Task x endianness`, whose C took two `int32_t`s. The gate
found it — `bytes-widths` under UBSan, a `geng_wait` at address `0x1`, since
the slots moved the wait — and the row takes two slots and answers the one it
chooses as it came. Nothing but a run holds a row's C to its declared type:
the row is compiled apart from the program, and C does not check a call
against a definition in another file.

### D516 · A `Handle` that holds a Geng value is a slot in the heap

`Outbound.out` and `Inbound.check` are `core`'s, referred to by the compiler
at every type it supplies an instance for, applied first to a function per
hole. On the BEAM the backend generates the conversion and the check in their
place and the `erlang` rows are never called; on JavaScript the holes are
dropped and both rows are the identity (D200). **`Low` makes both in place**,
as those backends do, from the reference's type:

- `Outbound.out h1 … hn v` is `geng_handle_box(geng_slot_S(v))`: the value's
  slot, boxed, with `geng_alloc_atomic` when it holds no pointer.
- `Inbound.check h1 … hn place h` is `geng_handle_open_S(place, h)`, read at
  the shape `S` the type asks for. A box holding another shape is a crash
  naming `place`, before anything is read: `Error: the Handle at Main.count
  holds a value in the heap where its type asks for an Int, a UInt32, a Char
  or an enum`. `Migrate.check` is the same.
- The holes are dropped, as JavaScript drops them: a `Dict` goes out as the
  tree it is, and comes back as it went. Given fewer arguments than it takes,
  either is a closure taking the rest.

So a `Handle` in C is JavaScript's value rather than the BEAM's term — what a
row reads of it is the program's representation, and a row does not read it —
with the one check the representation allows: the shape. A row that hands a
Geng value out makes the box with `geng_handle_box`, as `inbound-round-trip`'s
`out` does. A `Handle` a row made of something of its own, a `FILE *`, is the
row's, and opening one with `inbound` reads what is not a slot; a tag word in
the box would catch it, and is not built, since nothing does it.

`core`'s three have `c` rows now, `geng_core_outbound_out`,
`geng_core_inbound_check` and `geng_core_migrate_check`, which D320's gate
needs and no C defines, as their `erlang` rows are never called.

### D517 · `Log` writes JavaScript's line natively

`packages/log/src/Ext/geng_log.c`: the time in UTC to the millisecond, the
level, the message and the rendered fields, one line on standard error, the
threshold `notice` unless `GENG_LOG_LEVEL` names another, and `setLevel`
moving it — `Log.js` line for line. There is no `logger` to hand a report to,
and a native program, like a node one, is run from a shell or by something
that keeps its standard error, so it makes node's choice rather than a third. The fields' `Handle`, the BEAM's, is not read.
`Bool`'s tags, which the row answers `enabled` with, are the program's
`#define`s and the row is compiled apart from it, so the program defines
`geng_true` and `geng_false` for rows, from them.

### How it is held

- `inbound-round-trip`, `outbound-round-trip` and `log-lines` pass on
  `geng-c`, the first two with `c` rows of their own in `src/Ext/*.c`.
- `log-lines`' `stderr-js` is held on `geng-c` as on JavaScript: `run.py`
  compares standard error on every target but the BEAM, and changing one of
  its lines fails the case (tried).
- `core-golden` moves on the three rows' modules' and `Log`'s digests and on
  the two round-trip cases' pinned Core, each by its new `c` line, and on
  nothing else.
- `accept/inbound-native-shape-crash` hands a `String` out and takes it back as
  an `Int`, and demands the crash and status 1. It needs `os`, the runtime only
  a native program has: JavaScript would believe the value and the BEAM checks
  the whole type with its own message. Changing the place in the expected line
  fails it (tried).

### What it leaves

- **A row handed a Geng function** still has only `core`'s `geng_call_*`, for
  the constructors `core`'s rows build answers with. The general way is the
  adapters of D507, which the scheduler already calls closures through; no row
  outside `core` takes a function yet, and `ffi-roundtrip` and its siblings,
  which are about `js`, are where one would. *Built 2026-10-17, D757
  (`m3-closeout.md` §CL9): every function a row takes comes with its
  adapter, and `geng_call_*` are gone.*
- A record or a custom type still does not cross to a row (`ffi.md` F2): a
  row that wants one takes a `Handle` of it, or its fields.

## NA32 · Step 8: the benchmark, and the backend compiling itself

Measured 2026-09-28. §NA14 asked for two halves, and both are built:
`bench/native-languages/` is the micro half and `bench/native-self/` the
macro half. Most of this section is where the time goes, which is Boehm, and
four questions for Gilbert at the end.

### NA32.1 · The micro half

`bench/native-languages/run.py` builds `bench/js-languages`' Geng source four
ways, natively with `geng make` under clang (`c`, the default) and gcc, on node
and on the BEAM, and times it beside hand-written C (`plain/ref.c`, the
ceiling) and Go 1.27.1 (`plain/ref.go`, the peer). A round is `bench/js-languages`'
(best wall time less the best of `Base`, over 20 rounds), every answer is held
to `ref.c`'s first, and every run is in a 4 GB scope. `./run.py --runs 7`,
milliseconds a round:

| workload | Geng native, clang | Geng native, gcc | Geng on node | Geng on the BEAM | C | Go |
|---|---:|---:|---:|---:|---:|---:|
| `Base`, the whole run | 88.3 | 89.1 | 93.6 | 473.9 | 19.5 | 31.8 |
| `fib 32` | 4.9 | 2.2 | 19.7 | 15.0 | 8.7 | 8.1 |
| `map_sum 200000` | 314.1 | 318.6 | 70.0 | 67.1 | 9.2 | 8.6 |
| `split`, 200,000 words | 14.1 | 8.6 | 8.8 | 18.1 | 2.1 | 1.7 |
| `word_count`, 200,000 words | 266.3 | 179.3 | 125.5 | 311.4 | 4.9 | 4.1 |

- **Arithmetic and calls are ahead of C.** `fib` is 4× node and 1.8× the
  hand-written C, whose `uint32_t` casts are D2's arithmetic written out;
  gcc's copy is twice clang's. Why Geng's C is quicker than `ref.c`'s has not
  been looked at.
- **Allocation is behind node, by 4.5× on `map_sum` and 2.1× on
  `word_count`.** Both are `Dict`, a persistent red-black tree (D444): every
  insert copies a path. The rest of this section is those two rows.
- **C and Go are a ceiling, not a peer, on the `Dict` rows.** They use hash
  tables, as `ref.js` uses `Map`; D444 keeps `Dict` ordered, so a tree in
  either would be the comparable program, and neither has one.
- **gcc is 1.5× clang on `word_count` and `split`.** Not looked at. clang is
  the default for its compile times (§NA15 question 9, D496).

### NA32.2 · The macro half: the C backend compiling itself

`bench/native-self/src/Compile.geng` is what `Terminal.Native` hands
`packages/c-backend`: a stage directory's files, linked, lowered and printed
as C. `native/Main.geng` runs it as a native executable, with four rows of its
own for files and the environment (`native/Ext/geng_self.c`), since `os` has
no files yet (step 9); `node/Main.geng` runs it on node through
`FileSystem`. The stage both read is the native driver's own passed stage, 77
files and 3.75 MB of Core wire format, so the program being compiled is the C
backend, `core-wire` and `core`, and so is the program compiling it. Each
driver times itself between reading the files and writing the C, and the two
C files, 11.47 MB, have to be the same bytes before anything is printed. They
are.

`./run.py --runs 5`, best of five, milliseconds:

| | native, clang | native, gcc | node |
|---|---:|---:|---:|
| compile | 8,554 | 8,094 | 5,221 |
| the whole run | 8,620 | 8,156 | 5,366 |

The native backend is 1.6× node on its own source as `geng make` builds it
today. §NA32.4 is where that goes: with Boehm tuned it is 0.8–1.1×.

### NA32.3 · What the backend's own source found

§NA2 wanted the backend as its own first user because it has every shape a
compiler has, and it found two things the corpus did not have.

- **A field read through an inlined accessor.** `Result.map .text` in
  `Geng.C.Build` did not lower, and neither did thirteen other bindings of
  `c-backend` and `core-wire`: *"a field .text read from something that is not
  a record"*. `Mono` makes one `Result.map` for every pointer, whose value is a
  `$P` (D498), and the inliner opens `.text`'s lambda at that `$P` variable, so
  the field is read from something whose type does not say its layout. D503
  had met the same shape at a name the inliner *binds* and fixed it with
  `refine`; this is a name it *substitutes*, which D503 did not cover. **The
  inliner's `freshen` now keeps the concrete side of the two types at every
  name it replaces** (compiler, `Core.Pass.Inline`), which is D503's rule
  where it was missing, and not a new decision. `accept/accessor-through-shape-copy`
  holds it on every target: `Result.map .text`, `Maybe.map .size` and a field
  of what `Array.findFirst` answers, which fails on `geng-c` without the change
  (tried) and passes with it.
- **"No `main`" was a search of the C for a string.** `Terminal.Native` read
  whether a program had an entry by looking for `/* no entry:` in the text
  `Print` wrote, and the C backend's source holds that string as a literal, so
  a program containing the backend was refused as a library. `Print.Output`
  now has `noEntry : Maybe String`, the reason when there is no entry, and the
  driver asks it.

### NA32.4 · Where the time goes: Boehm

`perf` over `MapSum` (with §NA30's `--debug-info`): **80% of the time is in
`libgc`**, marking (`GC_mark_from`, `GC_push_contents_hdr`, 48%), sweeping and
allocating; the three `Dict` functions are 12%. The self-compile is the same
picture at 75%. A round of `map_sum` allocates 300 MB, 1.5 KB an insert, and
`MapSum` collects 327 times, each marking the whole live tree:
Boehm is neither generational nor moving, where V8's young generation
bump-allocates and never looks at the old tree to free the garbage.

Three things make it that much, each measured by a runtime with knobs
(`GC_expand_hp`, `GC_set_free_space_divisor`, `GC_set_all_interior_pointers`
and `GC_register_displacement`, each from the environment, the rest of
`geng.c` as `geng make` has it), over `MapSum`, `WordCount` and the
self-compile:

1. **The heap is small.** Boehm grows the heap to about three times the live
   data (free-space divisor 3) and collects whenever that is used: 50 MB for
   `MapSum`, where node's resident set is 229 MB.
2. **Every object is one byte longer.** With interior pointers on (D488's
   default), Boehm adds a byte to every object so that a pointer one past its
   end still points into it. A `Dict` node is two objects (§NA32.5), 16 bytes
   and 28, which the byte makes 32 and 48; without it they are 16 and 32, and
   `MapSum` allocates 3,693 MB where it allocated 6,096.
3. **The allocation call.** Once the heap is big enough, `GC_malloc`'s path,
   through a thread-local lookup in a shared library, is a third of what is
   left.

Whole runs, milliseconds, best of three (20 rounds for the two workloads,
so not the per-round figures of §NA32.1), and the resident set:

| Boehm | `MapSum` | `WordCount` | self-compile, `compile` | self, RSS |
|---|---:|---:|---:|---:|
| as built (D488) | 7,109 | 6,381 | 8,928 | 254 MB |
| free-space divisor 1 | 4,445 | 4,747 | 5,933 | 382 MB |
| initial heap 256 MB | 3,105 | 3,342 | 6,605 | 370 MB |
| initial heap 512 MB | | | 4,861 | 628 MB |
| interior pointers off, displacements to 4 KB | 4,997¹ | 5,095¹ | 8,526 | 192 MB |
| the same, divisor 1 | 3,508¹ | 3,918¹ | 5,767 | 301 MB |
| the same, initial heap 256 MB | 2,482 | 3,128 | 5,895 | 344 MB |
| the same, initial heap 512 MB | | | 4,292 | 624 MB |
| node | 1,560² | 2,900² | 5,221 | 440 MB |

¹ without the displacements, which change nothing measurable: 2,501 and
3,143 ms at 256 MB without them, 2,482 and 3,128 with. ² one run, under
`/usr/bin/time`, which also gave node's resident set: 229 and 190 MB.

- **Turning interior pointers off does not have to give up pointers into an
  object.** `GC_register_displacement` for every offset below 4 KB makes a
  pointer into the first 4 KB of any object keep it, at no measurable cost.
  What it gives up is the end byte, so a pointer one past an object's end, or
  into an array past its first 4 KB, no longer keeps it. Whether emitted C
  ever keeps only such a pointer is the premise D488 left interior pointers on
  for, and it is not measured here: every program in this section answered
  right without them, which is not a proof.
- **Allocating inline gains 7%.** Boehm's `GC_MALLOC_WORDS_KIND`, from free
  lists the runtime owns (one thread allocates), took `MapSum` from 2,625 to
  2,445 ms with interior pointers off and a 256 MB heap, and nothing with
  them on. With them on it is also wrong unless each size is rounded past the
  end byte: a first version handed out exact sizes and crashed, and Boehm's
  header says the macro is for interior pointers off. The free lists also have
  to be emptied at the start of every collection, since a list of pointer-free
  objects is reachable only at its head. Not worth building at 7%.
- **Node's memory is the fair comparison.** At the resident set node uses for
  the same program, the native backend compiles itself in 0.8–1.1× node's
  time. `WordCount` comes to 1.1× node's whole run, and `MapSum` stays 1.6×
at any heap Boehm is given.

### NA32.5 · What is left: two objects a node, and no generations

- **A `Dict` node is two allocations**: `RBNode_gren_builtin` holding a
  record. D443 flattened a constructor whose one field is a closed record into
  one tuple on the BEAM (`Geng.Beam.Flat`), and `pre-m3-js.md` §JS4 measured
  the same on node at 1.4× on the tree alone. `Low` lays a constructor out as
  a struct of its fields, so the flat layout is one struct; D498 notes that
  `Mono.shapeOf` has to agree with any unboxing `Low` does, which this is not
  (the node stays a pointer). Unmeasured natively until it is built.
- **A tracing collector without generations pays for the live heap on every
  collection.** Tuning moves how often, not what each costs. The other answer
  `DESIGN.md` §4.3c names for a native functional language is reference
  counting with reuse analysis (Perceus, Lean, Roc): immutable values form no
  cycles but recursive closures, and a `Dict.set` on a dict nothing else holds
  reuses the path it copies, which is where `map_sum`'s 300 MB a round goes.
  `core.md` C7 rejected it for `Array.set`, because it would make `set` O(1)
  natively and O(n) on JavaScript and the BEAM, and `concurrency-native.md`
  §N4 noted that C7's other objection, no reason to pay for it, would weaken
  once there was one. This section is one. It is a survey, not a step.
- **D483's `|>` rewrite not firing natively** (§NA21, registered "measure with
  step 8"): no call to `apR` or `apL` survives in either benchmark's C, since
  the general inliner opens every copy; what the rewrite would save natively
  is the inliner's time at compile time, not the program's.

### NA32.6 · How it is held

Neither benchmark is a gate: timing is not a pass or a fail. What the
self-compile holds is correctness: `bench/native-self/run.py` stops unless the
native and node drivers write the same C from the same stage, which makes it
the largest program run natively and compared. `accept/accessor-through-shape-copy`
is the corpus's half. All ten gates pass (4,039 s); `core-golden` and `fmt`
failed only for the new case's missing goldens and its line in
`mono/deps.sha256`, and pass on the re-record (1,578 s). The inliner's change
moves no golden already pinned.

### NA32.7 · For Gilbert

1. **Boehm's heap.** D488 left heap growth to Boehm "until a real program
   says what to tune". Two programs say it: a free-space divisor of 1 is
   1.3–1.6× quicker on all three for about 1.5× the memory, still under
   node's; a fixed
   initial heap does better on the small programs and costs its size on every
   program, `hello` included. *Leaning: `GC_set_free_space_divisor(1)` in
   `geng_main`, left to `GC_FREE_SPACE_DIVISOR` when that is set.*
2. **Interior pointers.** D488 said measure them again on real programs, and
   turning them off takes 5% off the self-compile and 20–30% off the `Dict`
   loops, and 26–39% off what is allocated. *Leaning: off, with every
   displacement below 4 KB registered, if a way to hold the premise can be
   found first (a corpus run with a collection forced at every allocation,
   which the Boehm in devbox cannot do without a debug build); otherwise left
   on, and this table kept.*
3. **Flat constructors in `Low`**, D443's rule natively. *Leaning: yes, built
   and measured as the next thing, with `Geng.Beam.Flat`'s rule and the BEAM's
   corpus cases.*
4. **Reference counting with reuse**, `DESIGN.md` §4.3c's other native
   collector. *Leaning: registered as a survey after M3, since it is the answer
   to the `Dict` rows that tuning is not, and it reopens D5.*
   *Answered in part 2026-09-28: D518 (§NA33) takes updates in place wherever
   a backend can mutate, the first case being a compiler-inserted `Dict`
   transient for a loop, and this survey is to compare the two.*
   *Widened 2026-09-29 by D525 (§NA38): a third arm, a nursery of our own in
   front of Boehm, and a set of programs that includes `geng fmt`.*

*Gilbert's answers, 2026-09-28: question 1 yes, question 2 off with the
premise tested (a debug build of Boehm that collects at every allocation, run
over the corpus), question 3 yes, and question 4 waits for its survey. The
first three are to be built in that order.*

The macro half's last §NA14 item, `gren-format` over the 1.3 MB `geng fmt
--check` measures on JavaScript, needs files and a directory walk from `os`,
and waits for step 9. *Built 2026-09-30 as `bench/native-fmt` (`m3-os.md`
§OS21): 3.72 s natively against 4.29 s on node, at a quarter of the memory.*

## NA33 · Updating in place where a backend can mutate (D518)

Decided 2026-09-28, from §NA32.5's finding: the `Dict` rows are Boehm marking
the whole live tree, 327 times in `MapSum`, to find that the path each
`Dict.set` copied away is dead. Tuning moves how often, not what each costs
(§NA32.4). This section is the direction and what a survey measures first.
Nothing is built.

*Its first case, a `Dict` threaded through a loop, is built 2026-10-05,
over a pass that makes a fold handed a lambda a loop (`m3-fold.md` §FL10,
`m3-inplace.md` §IP10).*

### D518 · A backend that can mutate may update in place where nothing can see the old value

Where a backend's representation can be mutated — natively, and on
JavaScript, whose objects and arrays can be — the compiler may overwrite a
value in place instead of copying it, wherever it can show that nothing will
read the old value again. It is an optimisation and never a meaning: a program
answers the same on every backend, with or without it.

- **It is a family, not one pass.** The loop of §NA33.1 is the first case.
  Other patterns are taken as they are found, each one with its own
  measurement, and each one only on the backends where it applies.
- **The BEAM has none of it.** An Erlang term cannot be mutated. It also needs
  it least: each process has its own generational heap, so a dead path is
  collected without the old tree being marked.
- **It is not a complexity contract.** C7 (`core.md`) rejected reference
  counting with reuse as the way to make `Array.set` cheap, because `set`
  would then be O(1) natively and O(n) elsewhere, and a program would come to
  depend on that. D518 promises nothing a program could depend on. An update
  in place is a speedup where it fires, and the published cost of every
  function stays what it is on every backend. C7's own "Worth taking
  regardless" (a static last-use analysis, "free where it fires … cannot be
  *relied* on") is D518's first instance, and `Array`'s transient (D240) stays
  the way to get a cost that can be relied on.
- **A mutable value the compiler makes is confined to one thread.**
  `concurrency-native.md` §N7.1 requires that a transient carry its owning
  thread. One made for a loop never leaves the loop, so it cannot reach
  another thread.

### NA33.1 · The first case: a `Dict` threaded through a loop

`MapSum`'s `fill` (`bench/js-languages/geng/src/Work.geng`) hands each `d` only
to the next call:

```elm
fill i n d =
    if i > n then d
    else fill (i + 1) n (Dict.set i (modBy 1000 i) d)
```

**Knowing that `d` is not used again does not tell you that its nodes are not
shared.** An `Array` is one block, so a dead array can be overwritten. A
`Dict` is a tree whose nodes are shared between versions, and a `set` in
place has to overwrite every node on its path:

```elm
grown = fill 10 20 base      -- base is used after this
```

`d` is used linearly inside `fill`, but the first `d` is `base`. The first
`set` has to copy its path. The subtrees that `set` did not touch are still
`base`'s, and a second `set` that walks into one of them and overwrites it
would change `base`.

That leaves two ways:

1. **Prove the whole tree fresh.** In `MapSum` the dict starts as
   `Dict.empty`, so every node was built in the loop. The specializer would
   clone `fill` for a caller whose argument is fresh, and `set` would get an
   in-place version. This fires only on a dict built from nothing inside the
   loop.
2. **A transient the compiler inserts, with owner tags** (Clojure's editable
   nodes). `toTransient` at the loop's entry makes a fresh tag. `setT`
   overwrites a node that carries the tag and copies one that does not,
   stamping the copy with the tag. `persistent` at the exit retires the tag.
   A node of `base`'s is copied once, the first time the loop touches it, and
   overwritten after that. The analysis then has to prove only what it can
   prove: that no intermediate `d` escapes the loop.

**The second is the one to survey**, since it does not depend on where the
dict came from, and it works on JavaScript as well as natively.

The analysis gives up as soon as an intermediate `d` escapes: into a closure,
into a list or an undo history, used after the loop, or used on one branch
and not the other. Those keep today's path copying. Reference counting with
reuse (§NA32.7 question 4) catches them at run time, and is still the answer
there.

**Arithmetic, not a measurement:** at about 80 bytes for a new leaf (§NA32.4's
two objects), 200,000 inserts allocate about 16 MB a round, where
§NA32.4 measured 300 MB.

### NA33.2 · What the survey measures first

1. **Whether the analysis would fire where it matters:** `fill` after
   `tailcall`, `WordCount`'s `List.foldl` after inlining, the backend's own
   passes under `bench/native-self`. Count the loops that qualify and the
   ones that do not, and the reason for each.
2. **A hand-written prototype before any pass:** `MapSum` and `WordCount`
   written against a `setT` in `core`, natively and on node, which puts a
   ceiling on what the pass could win.
3. **The tag's cost on every other `Dict`:** a word per node, on every
   backend that carries it, in every program. Measure that against the
   alternatives: a tag only on nodes a transient made, or knowing which
   nodes are fresh some other way. It interacts with §NA32.7 question 3's
   flat node.
4. **How it sits beside reference counting:** which rows each one moves, so
   that §NA32.7 question 4's survey compares the two rather than assuming
   one.
5. **Other patterns D518 admits:** a record updated field by field in a loop,
   and `Array.set` on a dead array without the explicit transient. List them
   from the same programs, and do not build any of them yet.

*Surveyed 2026-10-04 as `m3-inplace.md`: by hand, the transient takes
`cache` from 2.34 s to 0.93 over the nursery and from 4.33 to 1.85 on node,
but the analysis fires on 0.31% of the self-compile's bytes, since no fold is
specialised on its lambda; four questions for Gilbert (§IP8).*

## NA34 · One application, several runtimes (D519)

Decided 2026-09-28, answering what §NA28 left open. Nothing is built.

Gilbert's premise: many applications will build for all or most platforms, so
an application's manifest should say what it *can* be built for. What it *is*
built for is the choice of the person building it. K8 had the opposite: an
application *chooses* one `target` and one `runtime`, and `--target`
"overrides the manifest for the one build". A package's manifest already
works the way the premise asks: it declares the most general runtime it works
on (K3).

The choice decided three things, and each needs another home:

1. **The platform package.** An application that uses files depends on `node`
   on JavaScript and `os` natively. They are different packages with
   different APIs.
2. **The lock.** `geng.lock` was resolved for one dependency set.
3. **What a build with no flags does.**

`bench/native-self` is the case as it stands: one source tree, and three
generated project directories whose manifests differ only in `runtime`,
`target` and the platform dependency.

### D519 · An application lists the runtimes it can be built for, and the build chooses one

```toml
[application]
geng     = "0.6.0 <= v < 0.7.0"
runtimes = ["node", "os", "beam"]

[dependencies]                        # every one must work on every runtime listed
"github.com/acme/argparse" = "2.0.0 <= v < 3.0.0"

[runtime.node]
source-directories = ["src", "src-node"]
dependencies = { "github.com/geng-language/node" = "6.1.3 <= v < 7.0.0" }

[runtime.os]
source-directories = ["src", "src-os"]
dependencies = { "github.com/geng-language/os" = "0.1.0 <= v < 0.2.0" }
```

- **The list names runtimes, and each runtime implies its target:** `node` and
  `browser` → js, `os` → native, `beam` → beam. It names runtimes rather than
  targets because `browser` and `node` are both js but make different
  applications. The list replaces `runtime` and `target` in `[application]`.
- **Code that differs between platforms lives in each runtime's source
  directories.** It is never conditional compilation. For example,
  `src-node/Platform.geng` and `src-os/Platform.geng` expose one module, each
  written against its own platform package, and `src/` imports `Platform`.
  Each variant is type-checked whole when it is built for its runtime.
  `[runtime.R]`'s `source-directories` replaces the top-level key for that
  runtime (it does not add to it), so the whole search path is written in one
  place. A program on `core` alone needs no `[runtime.R]` table.
- **The list is declared and checked, not derived.** It could be derived from
  the dependencies, but a derived list shrinks without anyone noticing when a
  node-only dependency is added, which is K3's argument for declaring a
  package's `runtime`. Resolution fails, naming the package, when a
  top-level dependency does not work on some listed runtime, or when a
  runtime's own dependency does not work on that runtime.
- **One `geng.lock` for all listed runtimes.** Every runtime is resolved at
  once, and a package that only some runtimes use is marked with them. This is
  how Cargo treats target-specific dependencies, and it means that building
  for another runtime never rewrites the lock.
- **The build chooses.** `geng make --runtime os` (`--target native` where it
  names one listed runtime), and `geng run` and `geng test` likewise. With no
  flag:
  - one listed runtime is that one;
  - otherwise `GENG_RUNTIME` in the environment is the person's default;
  - otherwise the build refuses and lists the runtimes.

  The manifest never holds a preference.
- **Each runtime builds into its own place.** `.gren/<runtime>/…` holds its
  program and its cache, so building one runtime does not throw another's
  away.
- **A one-runtime manifest is `runtimes = ["os"]`.** `runtime` and `target`
  are retired from `[application]`, with no migration (the language has no
  users). Every manifest the harness and the benchmarks write moves with the
  build.

### NA34.1 · Later: a platform package that is itself portable

Most of the difference between `src-node` and `src-os` would be files, the
environment and processes, which `node` and `os` expose as different APIs.
P5 already shapes `os`'s API to be portable. With `js` rows over node and
`erlang` rows on the BEAM, `os` would serve all three, and most applications
would need no `[runtime.R]` table. That needs `os` to be something `node` and
`beam` sit below in D24's hierarchy, either by `os` itself widening or by a
level above all three, which amends D24. It is not decided here, and D519
stands either way.

## NA35 · Boehm collects at twice the live data (D520)

Built 2026-09-28, §NA32.7 question 1 as Gilbert answered it.

### D520 · A free-space divisor of 1

`geng_main` calls `GC_set_free_space_divisor(1)` before `GC_INIT`, so the heap
grows to about twice the live data before Boehm collects, where its default of
3 collected at about a third more. `GC_INIT` reads `GC_FREE_SPACE_DIVISOR`
over it, so a person can still set it from the environment.
`GC_FREE_SPACE_DIVISOR=3` gives back the old heap (tried: `MapSum` 6.3 s where
the default is now 4.0 s).

Measured the day it was built, the same programs as §NA32.1 and §NA32.2:

| | before (§NA32) | D520 | node |
|---|---:|---:|---:|
| `map_sum`, ms a round, clang | 314.1 | 200.2 | 70.7 |
| `map_sum`, gcc | 318.6 | 204.7 | |
| `word_count`, clang | 266.3 | 219.2 | 125.8 |
| `word_count`, gcc | 179.3 | 176.7 | |
| `split`, clang | 14.1 | 11.3 | 8.8 |
| self-compile, `compile`, clang (ms) | 8,928 | 5,583 | 5,019 |
| self-compile, gcc | | 5,516 | |
| `MapSum`'s resident set, whole run | 61 MB | 97 MB | 229 MB |

`bench/native-languages/run.py --runs 3` and `bench/native-self/run.py`; the
resident set is `/usr/bin/time`'s, and node's is §NA32.4's. The self-compile
is now 1.1× node, and `map_sum` 2.8× (it was 4.5×). What is left on the `Dict`
rows is §NA32.7 questions 2 and 3, and D518.

### How it is held

The divisor is a timing matter, not a correctness one, so no case holds it.
All ten gates pass (4,162 s); `run`'s `geng-c` is 190 cases as before. `beam`
failed once beside the other nine, on `interop/otp-state-machine`'s "a named
timeout beat while armed", a line about timers, and passed alone (745 s).
D520 changes nothing the BEAM runs.

## NA36 · Interior pointers off (D521)

Built 2026-09-28, §NA32.7 question 2 as Gilbert answered it: off, with the
premise tested.

### What the premise missed

§NA32.4 turned interior pointers off, registered every displacement below
4 KB, and found every program still answered right. It asked whether emitted C
ever keeps an object only through a pointer past its first 4 KB. The runtime
does: **a `String` or `Bytes` slice is a view** (`geng_bytes_view`, §NA23),
whose `data` is `of->data + from`, anywhere in the block it was cut from.
When that block is otherwise dropped and the slice is more than 4 KB in,
Boehm frees the bytes the slice still reads. None of §NA32's programs cut a
slice that deep and then dropped its source. `accept/gc-deep-views` does: it
cuts views 40,000 bytes into a 48,889-byte string and a `Bytes` of the same
length, drops both, and allocates a 20,000-key `Dict`. With interior pointers
off and nothing else changed, **it fails on plain `geng-c`**: the `Bytes`
view reads `(not UTF-8)`, and under the stress switch below it reads spaces.

Boehm's own rule narrows where to look (`gc.h`, `GC_register_displacement`):
a pointer on a stack or in a register keeps any object it points into, with
interior pointers off or on. So what matters is only what the heap holds: a
struct field pointing deep into another object. In the runtime that is a
view's `data`, and nothing else. `str_append`'s in-place result points into a
buffer that its `buffer` field also holds by its start, and an array, a
transient, a closure and a task hold their objects by their starts.

### D521 · Interior pointers off, and a view holds its block

- `geng_main` calls `GC_set_all_interior_pointers(0)` before `GC_INIT` and
  registers every displacement from 1 to 4,095 after it, as §NA32.4 measured.
  Boehm no longer adds a byte to every object.
- `geng_bytes` has a fifth field, `block`. A view sets it to a pointer into the
  first 4 KB of the block its bytes are in: its source's `block`, or its
  source's `buffer`, or else its source's `data`, which for a string made by
  `geng_bytes_new` is 32 bytes into its own header, and for a row's separately
  allocated bytes is the start of them. Everything else leaves it `NULL`,
  including a literal, which `Geng.C.Print` now writes with a fifth
  initializer. The struct is 32 bytes where it was 24, which costs nothing:
  Boehm's allocation granule is 16 bytes, so 24 was already 32.
- **The stress switch.** Built with `-DGENG_GC_STRESS=N`, `geng_alloc` and
  `geng_alloc_atomic` call `GC_gcollect` before every Nth allocation, so an
  object held only by a pointer Boehm does not recognise is freed and its
  memory given to a later allocation. No debug build of Boehm is needed.
  `accept/gc-deep-views` takes 0.1 s at N = 10,000, 1.0 s at 1,000 and 9.3 s
  at 100, and does not finish at 1.

### How it is held

- **`geng-c-gc`**, a new `run.py` target: `geng-c` at N = 1,000. With the
  fix, the whole corpus passes under it but for `accept/json-deep`, which
  timed out: its 100,000-level document is live throughout, so collecting
  every thousand allocations makes it quadratic. It is skipped by name in the
  target (`Target.skipped`). The corpus was not run under stress before the
  fix, so whether anything besides the views depended on interior pointers
  is answered only by the run after it: nothing did.
- `gc-deep-views` fails on `geng-c` itself without the `block` field (tried),
  so the premise is held on both targets, not only under stress. It passes on
  every other target but `geng-hs-nopasses` and `geng-hs-spec`, where it is a
  recorded divergence: its 10,000-element arrays exhaust JavaScript's stack
  without the tail-call pass, as `array-eq-large` and `json-deep` do.
- `run`: `geng-c` passes 191 (190 and the new case), and `geng-c-gc` 190 with
  32 skips, `json-deep` the one more. `core-golden` moves only by the new
  case and its line in `mono/deps.sha256`, and the wire reports only by its
  module (246 where there were 245). All ten gates pass (4,366 s; `run`,
  `core-golden` and `fmt` failed only for the new case, its missing goldens
  and its divergence on the two targets without tail calls, and pass after:
  `core-golden` and `fmt` 1,561 s, the case on every target).
- The self-compile's C is 11,478,099 bytes where it was 11,472,981, the
  literals' fifth initializer, and the same from every column.

What it does not hold: a pointer more than 4 KB into an object, stored in the
heap by C that the corpus does not reach. A `c` row that keeps such a pointer
is the row's defect, and `ffi.md`'s rules for rows should say so when a
package outside this tree writes one.

Measured the day it was built, beside D520 (§NA35):

| | D520 | D521 | node |
|---|---:|---:|---:|
| `map_sum`, ms a round, clang | 200.2 | 151.8 | 66.4 |
| `map_sum`, gcc | 204.7 | 153.9 | |
| `word_count`, clang | 219.2 | 172.3 | 122.9 |
| `word_count`, gcc | 176.7 | 150.5 | |
| self-compile, `compile`, clang (ms) | 5,583 | 5,302 | 4,725 |
| self-compile, gcc | 5,516 | 5,079 | |
| `MapSum`'s resident set, whole run | 97 MB | 79 MB | 229 MB |

`map_sum` is 2.3× node and `word_count` 1.4×; the self-compile is 1.1×.

## NA37 · Flat constructors natively (D522), and packed structs (D523)

Built 2026-09-28, §NA32.7 question 3 as Gilbert answered it, with a second
step the first one showed was needed, and a third the layout offered.

### D522 · A constructor whose one field is a closed record is laid out as that record's fields

D443's rule (`m2-beam-toptier.md` §TT15.5), natively. `Low`'s constructor
table gives such a constructor, in a type the runtime does not provide, the
record's fields as its own, in Core's order, and remembers their names
(`CtorInfo.flat`). A `Dict` node is one struct, a tag and five fields, where
it was a constructor holding a pointer to a record. The Geng program still
builds and matches it with the record, and `Low` turns one into the other:

- **Building one:** a record written out in place gives its fields straight
  to the constructor. Any other record is read field by field once, from a
  `v_flat_` temporary. A constructor used as a function takes the record.
  The corpus never reaches that last path, since the passes turn a
  constructor used as a value into a lambda, which is the path before it.
- **Matching one:** a constructor pattern's argument reads as a record made
  of the constructor's payloads. A record pattern over it reads the payloads
  (`fieldOf`), so it allocates nothing.
- **A local bound to that record stands for it** (`Local.inline`) and has no
  C variable. **This was the second step.** Built without it, `map_sum` went
  from 152 to 257 ms a round, slower than the two-object node: the case pass
  matches `RBNode_gren_builtin { color = Red, … }` as `RBNode_gren_builtin $m2`
  and then a record pattern on `$m2`, so every match allocated the record it
  had just taken apart. With it, a field read or a record pattern on such a
  local is a payload, an update of it is the record built with the new
  fields, and only a use of it as a whole value allocates it. A closure that
  captures one captures the record, built where the closure is.

`Mono.shapeOf` is untouched (D498): the node is still a pointer, and only what
it points to changed.

### D523 · A struct's members are declared in the order that pads least

A constructor's fields were declared in their order. The flat `Dict` node with
`Int` keys and values came to 40 bytes: tag, colour, key, four bytes of
padding, two subtrees, value and four more. `Geng.C.Print` declares a
constructor's four-byte members first, into the four bytes after its tag,
then its two- and one-byte ones, then the eight-byte ones. A record's members
go from largest to smallest. Every member is read and written by name, and
the only positional initializer, a static nullary constructor's, sets just the
tag, so only the declarations move. Since Dnene7 (`m4-refine.md` §RF42) a
type's only constructor has no tag, and its members go in a record's order. The node is 32 bytes, one of Boehm's
16-byte size classes smaller. A node with `String` keys is 40 bytes either
way (three pointers), and `word_count` does not move.

### Measured

`bench/native-languages/run.py --runs 3`, ms a round, and
`bench/native-self/run.py`:

| | D521 (§NA36) | D522 | D522 and D523 | node |
|---|---:|---:|---:|---:|
| `map_sum`, clang | 151.8 | 96.7 | **81.3** | 66.6 |
| `map_sum`, gcc | 153.9 | 100.3 | 83.2 | |
| `word_count`, clang | 172.3 | 131.5 | 131.8 | 121.7 |
| `word_count`, gcc | 150.5 | **118.2** | **117.5** | 121.7 |
| self-compile, `compile`, clang (ms) | 5,302 | 4,775 | 4,908 | 4,770 |
| self-compile, gcc | 5,079 | **4,521** | **4,623** | |
| `MapSum`'s resident set | 79 MB | 88 MB | 70 MB | 229 MB |

The flat node without D522's inline locals, for the record: `map_sum` 257.0,
`word_count` 265.6, the self-compile 5,712 ms. Where it began (§NA32.1):
`map_sum` 314.1 and `word_count` 266.3, 4.5× and 2.1× node. Now `map_sum`
is 1.2× node, `word_count` 1.1× (gcc ahead of node), and the self-compile is
level with node (gcc 3% ahead). The self-compile's two clang figures, 4,775 and
4,908, are within its run-to-run spread; D523 is not what moved it.

### How it is held

- `accept/flat-constructor-uses` builds, matches, binds whole, binds with
  `as`, captures, updates, compares and holds as values the constructors of a
  type with a flat constructor, and a flat `Box a` at `Float` (an unboxed
  `double` in the node) and at `String`. It passes on every target, stock
  Gren's included. On the BEAM it holds D443 by the same rows. Its C has the
  flat structs and the `v_flat_` path.
- `geng-c` passes 192 and `geng-c-gc` 191, the two new cases among them, so
  every native case but `json-deep` also runs with the heap collected under
  it every thousand allocations.
- The self-compile's C is the same from node and natively, 11,203,659 bytes.
- `core-golden` moves only by the new case and its line in
  `mono/deps.sha256`, and the wire reports only by its module (247). All ten
  gates pass (4,392 s). `beam` failed beside the others on
  `otp-state-machine`'s timer line, as it did with D520 (§NA35), and passed
  alone (738 s); the register has it.

## NA38 · Where `map_sum`'s last 20% goes, and a survey with three arms (D525)

Measured 2026-09-29 on the build §NA37 measured, from Gilbert's question of why
`map_sum` is still behind node and whether the `Dict` needs reference counting
to live with several versions of a tree at once. Nothing is built.

### NA38.1 · What node does that Boehm does not

`MapSum`'s whole run, 20 rounds and `Base`: 1.78 s natively under clang, 1.46 s
on node. `perf` over the native one:

| | share | about |
|---|---:|---:|
| marking (`GC_mark_from`, `GC_push_contents_hdr`, `GC_clear_hdr_marks`) | 29% | 510 ms |
| allocating (`GC_malloc_kind`, `GC_malloc`, `geng_alloc`, both PLT stubs, `GC_end_stubborn_change`, the TLS lookup) | 21% | 370 ms |
| sweeping (`GC_reclaim_generic`) | 10% | 170 ms |
| the program (`balance`, `setHelp`, `foldl`) | 28% | 500 ms |

`GC_PRINT_STATS=1`: 77 collections, every one of them full and with the world
stopped, 551 ms together, 507 of it marking. At the last collection the live
data is about 22 MB and the heap 62 MB.

Node's run, by `--trace-gc`: 375 scavenges, 305 ms together, and 3
mark-compacts, 24 ms. `perf stat` counts 24.7 G instructions on node against
19.0 G natively, at 3.1 instructions a cycle against 2.2, on 1.39 CPUs against
0.99. The emitted C does less work than V8's code does. What node has:

1. **Generations.** An immutable program's new object points only at older
   ones. The path a `Dict.set` copies away dies young, and a scavenge copies
   out what survives and never looks at the dead path or at the old tree.
   Boehm marks the whole live tree, about 200,000 nodes, on each of its 77
   collections to find the same dead paths.
2. **Bump allocation inline**, in the JIT's code. Ours is a call through the
   PLT into `libgc`, with a thread-local lookup (§NA32.4's third item).
3. **Helper threads.** The scavenges are parallel, and the old generation is
   marked concurrently.
4. **Memory.** Node's resident set is 223 MB, ours 70 MB.

**Several versions of a tree need no reference counting to be correct.**
Versions sharing subtrees is exactly what a tracing collector handles, and
Boehm handles it now. Reference counting, like D518, is a question of speed:
the reuse it gives when a version is the only reference.

Two of Boehm's own knobs, tried from the environment on the same binary, best
of three:

| | wall | user |
|---|---:|---:|
| as built (one marker) | 1.80 s | 1.74 s |
| `GC_MARKERS=2` | 1.58 s | 1.78 s |
| `GC_MARKERS=4` | 1.51 s | 1.97 s |
| `GC_ENABLE_INCREMENTAL=1` (one run) | 4.19 s | 3.28 s |
| node | 1.46 s | 1.87 s |

- **Parallel marking brings the wall time level with node's**, at more CPU.
  Boehm says "Single marker thread, turning off parallel marking" as built.
  It is one environment variable away, and like D520's divisor it could be
  set in `geng_main` and left to the environment. It is not decided here.
  Whether it moves `word_count` and the self-compile has not been measured.
- **Boehm's generational mode is 2.3× slower.** It learns which pages were
  written by protecting them, and that costs more here than the collections it
  saves. It is not the answer to point 1.

### NA38.2 · A nursery of our own in front of Boehm

The third way to answer point 1, beside D518's transient and reference counting
with reuse. **It is a swap for every allocation, not a collector for
containers only.** Generations sort objects by age, not by type. With only
`Dict` nodes young, every record, closure or list cell that Boehm allocated
after a `set` could point at a young node, and a minor collection would have
to scan Boehm's heap to find those pointers. That is the whole-heap marking it
exists to avoid.

It does not replace Boehm either. The shape to survey:

- **A nursery per thread**, bump-allocated inline in the emitted C, into which
  every object goes. This answers point 2 as well.
- **Minor collections that mostly copy** (Bartlett's scheme). Stacks and
  registers are still scanned conservatively, and a young object one of them
  points at is pinned and promoted where it is. Pointers inside objects are
  scanned precisely and rewritten. Precise stack maps, which DESIGN.md §4.3c
  prices as a shadow stack in every emitted frame, are not needed.
- **Boehm as the old generation.** A survivor is copied into a `GC_malloc`'d
  block. A full collection sees the nursery as roots, or runs after a minor
  one.
- **A write barrier only where a value is changed after it is built.** Geng
  code never points an old object at a young one, since an object can only
  point at what existed before it. What mutates is a short list, which the
  survey counts from the runtime and `Low` rather than from memory: `Array`'s
  transient (D240), D518's transients if they are built, a recursive closure
  filled in after it is allocated, and the runtime's builders.

What it costs, to be measured:

- **A layout for every object.** Copying needs to know which words are
  pointers; Boehm needs only pointers-or-not. `Low` knows every layout, so
  this is a header or a descriptor per tag. It is memory on every object, and
  it takes back some of what D523 packed.
- **Views.** A `String` or `Bytes` view points into its block (D521).
  Copying the block means rewriting `data` from `block` and an offset, so the
  scanner has to know a view. Large buffers would be allocated old.
- **Rows.** A row holding a young pointer across an allocation is safe on the
  stack, where it pins, and nowhere else. `ffi.md` would need the rule.
- **Threads.** A value sent to another thread is promoted first, a cost on
  §N7's message passing to be made explicit where it is paid.
- **`geng-c-gc`** would need a mode that forces minor collections.

DESIGN.md §4.3c's first condition, a single `geng_alloc()` seam, still holds
if the seam becomes an inline function in the emitted C; the second, the
trampoline, is untouched.

What it does not give is reuse. `fill` would still allocate §NA33's 300 MB a
round, cheaply, where reuse would allocate about 16 MB.

### D525 · The native memory survey has three arms, and runs over a set of programs that do real data-structure work

§NA32.7 question 4's survey, which D518 widened to compare the transient with
reference counting, is widened again:

1. **Reference counting with reuse** (Perceus, Lean, Roc; DESIGN.md §4.3c's
   last row). Reopens D5.
2. **D518's transient**, and whatever other in-place patterns D518 admits
   (§NA33.2).
3. **A nursery in front of Boehm** (§NA38.2).

Each is measured over the same programs, beside today's Boehm and node, for
time, CPU, resident set and bytes allocated. The arms can combine: a transient
cuts allocation under either collector, and reference counting and a nursery
each serve the cases the transient's analysis gives up on. The survey says
which rows each moves, alone and together.

**The programs** are chosen for data-structure work that looks like real code,
not for one loop the analysis can be tuned to:

- `map_sum` and `word_count` (§NA32.1): one `Dict`, built from nothing and
  threaded through a loop, with `Int` keys and with `String` keys.
- **The self-compile** (§NA32.2): the C backend over its own 77-file stage,
  many structures of many shapes, some kept and some thrown away.
- **`geng fmt` over a tree of Geng**, the formatter's own work of parsing,
  building and laying out, over §NA14's 1.3 MB. It needs `os`'s files and a
  directory walk (step 9). If the survey comes first, a driver with rows of its
  own for files, as `bench/native-self/native/` has, will do. *Built as
  `bench/native-fmt` over `os` (`m3-os.md` §OS21): 7.75 GB allocated with at
  most 7.3 MB live, where `map_sum`'s cost is a large live tree.*
- **More as they are found**, each one added for a pattern the others lack: a
  `Dict` whose old versions are kept (an undo history), one shared between
  closures, `Array` work, and a long-running process whose live data stays
  large. The first two are where reuse does not fire and a nursery should
  still help; a program that keeps every version is where reference counting
  pays its counts for nothing.

Held to §NA32.6's rule: timing is not a gate. Each program's answer is checked
against node's before it is timed, as `bench/native-languages` and
`bench/native-self` already do.

*Surveyed 2026-10-01 in `m3-memory.md`, over these four and three programs of
its own (`cache`, `undo`, `records`): memory management is 51–84% of native
time, a 4 MB nursery would promote 3.5–12% on all but the programs that keep
their data, and by hand over `Dict` the three arms tie on `map_sum`. Questions
for Gilbert in §MM9.*
