# The Core → C spike — the brief

Status: **not started.** This is the brief that goes before the work, in the
shape `m1a-js-on-core.md` and `m1a-fmt.md` took. §X10 is what needs deciding
before anyone writes a line; everything before it is what was found on disk and
what was measured, 2026-09-06.

Governing decisions: **D22** (M1 is split, and M1a "includes a Core → C spike"),
**D3/D4** (the C backend is two stages, Core → `Low` → printer), **D5** (Boehm
now), **D6** (Cheney-on-the-MTA ruled out), **D14** (trampoline now, `musttail`
only if measured), **D19** (stack exhaustion is a guard page and a signal
handler, never a bare SIGSEGV), **D9/R1** (monomorphization terminates, and is
mandatory natively). `DESIGN.md` §4.3a–c is the specification;
`docs/representation.md` R2 is the value representation.

**Why this exists at all**, in `DESIGN.md`'s own words, because it is the whole
of the spike's purpose and it is easy to lose:

> **Includes a Core → C spike**: ints, floats, records, custom types, closures,
> one trampoline. A week of work that tells us whether Core carries enough for
> layout *before* BEAM consumes it — otherwise nothing validates the native
> premise, which is the whole argument for a typed Core, until M3.

So the deliverable is **a finding**, and the C is how the finding is obtained.
A spike that emits beautiful C and answers nothing has failed; one that emits
ugly C and produces §X9's list has succeeded. Everything below is chosen to
keep that true.

---

## X1 · What is on disk, and the three things that are not

**Core is complete and its consumer is one backend.** `Core.AST` is 543 lines,
`Core.Program` links, `Core.Prim` enumerates 158 primitives, and
`Generate.CoreJS` — 1,377 lines across two modules — reads `Core.Program.link`'s
output and writes JavaScript. Since §J18 there is no other pipeline. That number
is the yardstick for "a week": **the whole JS backend is 1,377 lines**, and it
had `Opt`-shaped predecessors to copy from.

Three things a native backend needs are *not* there, and each is deliberate
rather than missed.

**There is no `EPrim` in emitted Core.** `Core.Lower.Expression` says so in as
many words: `@prim` waits on `core` being rewritten with C13's table at M1b. So
`1 + 1` in Core today is an `EApp` of `EGlobal gren-lang/core:Basics.add`, which
is `core` Gren source, which bottoms out in kernel JavaScript. **At M1a the
leaves of every program are JavaScript** — that is D81, working as intended
("it removes the question from M1a's critical path"), and it is the single
biggest thing shaping this spike.

**There is no specialization.** R1 monomorphizes and R2 says native has "no
uniform boxed representation; monomorphization is mandatory" — and the pass is
M1b's, entangled with the elaborator. `Core.Lower.Expression` emits no `ETyLam`
or `ETyApp` either, so the spike does not meet type abstraction; it meets
ordinary polymorphic functions whose Core types have bare `TVar`s in them.

**There is no serializer.** `DESIGN.md`'s M1a is "define typed Core, lower
`Canonical` → Core, **serialize it**, and re-target the JS backend"; Core has
`Core.Dump`, a text pretty-print that `harness/core-golden.py` pins, and C10's
protobuf profile is written down and unimplemented. A spike reading serialized
Core would test the IR *boundary*; there is nothing to read.

## X2 · What was measured, 2026-09-06

### The entry point costs everything and the language costs almost nothing

Two programs were compiled with the fork and their link reports dumped
(`GENG_DUMP_LINK`, the same report `harness/core-golden/link/` pins).

The floor — a whole Gren program, `main = "x"`:

```
bindings 56    data 10    fields 34    kernels 12    missing 26
```

Then a program with two mutually-independent recursive functions, a two-variant
custom type, a record, a `when`, `Int` and `Float` arithmetic and string
concatenation:

```
bindings 61    data 11    fields 36    kernels 12    missing 28
```

**Five bindings and two kernel names.** Everything the spike is *for* — ints,
floats, records, custom types, closures, recursion — is 5 bindings on top of a
56-binding floor, and the two kernel functions it adds are `Basics.mul` and
`Basics.sub`.

The floor is not the language. It is what `main : String` on the `node` platform
means: a `Program`, and therefore `Task`, `Platform`, `Scheduler`, `Json`,
`Process` and `Node` — twelve kernel modules and twenty-six kernel JavaScript
functions, among them `Platform.leaf`, `Platform.executeCmd`, `Scheduler.spawn`
and `Json.encode`. Hand-writing those in C is a runtime, not a spike.

The corpus is worse, and for the same reason. A corpus accept case links through
`Harness.Runner`, and its report reads `bindings 92 … kernels 14 … missing 49`.

### The corpus's Core uses twelve of Core's twenty-one expression nodes

A census over every `harness/core-golden/**/*.core` — 20 pinned modules, the
programs the project already believes in:

| node | occurrences |
|---|---|
| `EApp` | 476 |
| `ERecord` | 126 |
| `ECtor` | 83 |
| `ELam` | 54 |
| `ECase` | 25 |
| `EArray` | 25 |
| `EAccess` | 10 |
| `ELet` | 5 |
| `ELetRec` | 1 |
| `EVar`, `EGlobal`, `ELit` | throughout |
| `EUpdate`, `EPrim`, `EJoin`, `EJump`, `ECrash`, `ETyLam`, `ETyApp`, `EWitLam`, `EWitApp` | **0** |

The nine zeroes are three different facts. `EPrim` and the four
specialization nodes are not emitted at M1a (X1). `EJoin`/`EJump` are zero
because C11 pins **pre-pass** Core and the passes that produce them are off by
default. `EUpdate` and `ECrash` are simply absent from these programs and will
appear in others.

### One fact about the shape of Gren data

A custom-type constructor takes **at most one parameter** — the compiler rejects
`Rect Float Float` with "TOO MANY PARAMETERS … can have at most 1", and multi-field
variants are written as a record. So R2's "tagged union, layout computed" is a
tag plus at most one field, and the interesting layout question is the record's,
not the variant's.

## X3 · The entry point is not `main` — **PROPOSED**

A spike program is a module exporting one scalar-typed binding:

```gren
module Spike.SumTo exposing (answer)

answer : Int
```

and the linker is rooted at `Spike.SumTo.answer` rather than at a `main`.
`Core.Program.link` takes its roots as a plain `[QualName]`, so this is an
argument at the call site and not a mechanism.

What it buys is X2's whole finding: the kernel surface drops from 26 functions
including a scheduler to the handful the arithmetic itself needs. What it costs
is that a spike program is not a *program* — it computes a value and the C
runtime's `main()` prints it. That is the right trade for a week, and it is
worth saying out loud that the spike therefore does **not** exercise `main`,
`Task`, ports, managers or effects. Those are C19/C17/C18, they are already
Core declarations, and a native runtime for them is M3.

## X4 · Polymorphism: the spike's programs are monomorphic, and that is a finding — **PROPOSED**

R2 is unambiguous that native has no uniform boxed representation, and the pass
that makes that true is M1b's. Three ways to sit with that:

| | |
|---|---|
| **Box uniformly for the spike** | Contradicts R2 and answers a question nobody asked. Every layout decision the spike then makes is a decision about a representation Geng will not have. |
| **Write a mini-monomorphizer** | This is M1b's specialization arriving early, in the milestone D22 split it *out* of, and it is more than a week on its own. |
| **Write monomorphic programs** | The spike's programs use no polymorphic function. Free, honest, and it makes the boundary visible rather than papering over it. |

The third is proposed. The consequence is the finding, and it should be written
down rather than discovered: **the spike proves Core carries enough for layout
of monomorphic code, and says nothing about polymorphic code.** The native
premise has two halves and this validates one. If that is not acceptable, the
answer is not a bigger spike — it is that the C backend waits for M1b, which is
a schedule decision and belongs in the open.

## X5 · Where the kernel bottoms out: a hand-written C kernel, and its size is the budget — **PROPOSED**

With X3's entry point, a monomorphic arithmetic program needs `Basics.add`,
`sub`, `mul`, `le`, `compare` and `append` — six kernel functions, and X2's
measurement is the evidence that the number stays small. The spike hand-writes
them in C, in the same shape D81 puts JavaScript in: **the build system's, not
Core's**.

Two rules keep this from becoming a `core` port:

1. **The C kernel may only implement names the linker reports as `missing`.**
   That list is already produced (`Core.Program`'s `Missing`), so the budget is
   mechanical rather than a matter of taste.
2. **If a spike program needs more than ~15 of them, the program is wrong, not
   the budget.** The spike is a layout experiment; a program that drags in
   `String.split` is asking a `core` question.

There is a real temptation here to bring C13's `@prim` forward for the numeric
group — it would delete the C kernel entirely and it is where the `@prim` table
is first exercised anyway (`core.md` C13's own open item says so). **Proposed:
do not.** D81 scoped `@prim` out of M1a deliberately, and a spike that first
changes `core` is not a week.

## X6 · Two stages, because D4 is the reason the spike is affordable — **PROPOSED**

D4 says the C backend is `Core → Low → C printer`, and `DESIGN.md` §4.3a
attaches a condition to it: "it is only cheap if the C backend is built as *two*
stages… If those decisions instead get made inside the C emitter, 'add LLVM
later' becomes 'write a second native backend'."

A spike is exactly where that condition is most likely to be quietly dropped, so
it is proposed as the spike's *structure* rather than as advice:

- `Core.Low` — closure conversion, the calling convention, layout, and every
  allocation site. This is the spike's actual deliverable.
- `Generate.LowC` — a printer. If it contains a decision, the decision is in the
  wrong module.

The test of the split is cheap and should be applied: **the C printer must not
read a `Core.Type`.** Everything about representation has been decided by then
or `Low` is not doing its job.

## X7 · Tail calls: the join point is already a `goto` — **PROPOSED**

D80 wrote C15's join point with this backend in mind — "a labelled block and a
`break` on JS, a local tail call on the BEAM, **a `goto` in C**" — and D82 made
`Core.Pass.TailCall` the producer for self recursion. So:

- **The spike runs with the passes on** (`GENG_CORE_PASSES=case,tailcall`).
  It is the first consumer for which the join point is the *natural* form rather
  than a translation, and `harness/run.py`'s `geng-hs-passes` target already
  says the passes preserve behaviour.
- **`EJoin` is a label, `EJump` is `goto`.** Self tail calls therefore cost
  nothing and D14's "self tail calls are already loops" holds literally.
- **The trampoline is for the rest**, and the spike must contain at least one
  mutually recursive program — `isEven`/`isOdd` at a depth C's stack would not
  survive — or D14 is untested and "one trampoline" has not been built.
- **D19's guard page and signal handler are out of scope.** A spike that
  SIGSEGVs on deep non-tail recursion has demonstrated the problem D19 already
  decided the answer to; building the answer is M3's.

## X8 · Memory: `geng_alloc()` from the first line, and it never frees — **PROPOSED**

§4.3c names two reversibility conditions, and the first is that **all allocation
goes through `geng_alloc()`**. That is what keeps D5's collector a link-line
decision instead of a rewrite, and it costs nothing to hold from the start.

The spike implements `geng_alloc()` as a bump allocator that never frees.
Justification: a spike program computes one value and exits, so a collector
would collect nothing; and what the spike must prove is that `Low` can *name*
every allocation site, which is exactly what the seam makes checkable. Swapping
in Boehm is then `-lgc` and one function body, which is the point.

The second condition — no Boehm types in `Low` — follows for free and should be
checked at the end rather than assumed.

## X9 · The criterion — **PROPOSED**

Two halves, and the second is the one D22 asked for.

**Mechanical.** A new tree, `harness/spike/<name>/`, in the shape
`harness/core-golden/probe/` already has: a module, and an authored expected
value. Expectations are **authored, never captured** (D68) — the C output must
equal a number a human wrote from the specification, not a number the JS backend
produced. `harness/spike.py` compiles each program twice, once through the C
spike and once through `geng-hs` behind a generated runner, and requires both to
equal the authored value. Cross-checking against `geng-hs` is nearly free and
catches the spike agreeing with itself.

The programs, one per thing `DESIGN.md` named:

| | what it forces |
|---|---|
| `int-arith` | `int32_t`, wrapping, the six kernel functions |
| `float-arith` | `double`, and that `Float` and `Int` are not the same C type |
| `records` | R2's monomorphized struct, fields alphabetical |
| `custom-types` | a tag and at most one field (X2), and `ECase` over it |
| `closures` | closure conversion in `Low` — the environment, its layout, its allocation |
| `mutual-recursion` | D14's trampoline |
| `deep-self-recursion` | that D82's join point really is a `goto` |

**The finding.** The spike produces one written list: **everything `Low` had to
compute that Core does not carry.** That is the answer to "does Core carry
enough for layout", and it is the only artifact that outlives the spike.

Reading it:

- An entry that `Low` *derives* from Core — a struct layout from a `TRecord`, a
  tag width from a `DataDecl` — is Core working. That is what an IR waist is
  for.
- An entry `Low` had to **guess**, or get from outside Core, is the finding, and
  each one is either a Core change to make at M1b or a documented native-side
  obligation.
- An entry that needs a new Core *node* is the serious result, and it is worth
  more than a working `.c` file.

The spike passes if that list exists and every entry is classified. It does not
pass by compiling.

## X10 · What the spike is not

Written down because a week's work in this area attracts scope like nothing else
in the plan.

- **Not a backend.** No `geng make --output=x.c`, no target in
  `harness/run.py`, no corpus. When it is over, `Generate.CoreJS` is still the
  only backend.
- **Not a runtime.** No scheduler, no `Task`, no ports, no effect managers, no
  `main` (X3).
- **Not `core` on C.** No `String` beyond what X5's six functions need, no
  `Array`, no `Dict`, no `Bytes`.
- **Not the embedding ABI.** D7's handle table and `ffi.md` F5 are M3's, and
  `ffi.md` F8's Go host is a named risk of its own.
- **Not wasm.** `wasm.md` W-anything shares `Low` later and is not a
  constraint on `Low`'s first draft beyond D4's split.
- **Not measured for speed.** The spike is about whether the information is
  there, not about how fast the output runs. A benchmark is the fastest way to
  spend the week and learn nothing about Core.

If the week runs out, the order to cut is: `float-arith` and `records` last,
`closures` and `mutual-recursion` never — they are the two that decide whether
`Low` is real.

## X11 · What is being asked

Eight proposals, all above, and only the first four change what gets built:

| | |
|---|---|
| §X3 | The entry point is a scalar-typed binding, not `main`, and the linker is rooted there |
| §X4 | The spike's programs are monomorphic, and "says nothing about polymorphic code" is a stated limit rather than a gap |
| §X5 | A hand-written C kernel bounded by the linker's own `missing` list; `@prim` stays M1b's |
| §X6 | `Core.Low` and `Generate.LowC` are two modules, and the printer may not read a `Core.Type` |
| §X7 | Passes on; join point is `goto`; one trampoline for mutual recursion; D19 out of scope |
| §X8 | `geng_alloc()` from the first line, bump-allocating and never freeing |
| §X9 | Authored expectations (D68), seven programs, and a written list of what `Low` needed and Core did not carry |
| §X10 | The six things it is not |

Two questions the brief cannot answer for itself, and they are the ones to take
first:

1. **Is X4's limit acceptable?** The spike validates the native premise for
   monomorphic code only. The alternative is not a longer spike; it is moving
   the C backend behind M1b's specialization, which is a schedule decision.
2. **Does the spike block anything?** M1a's other unfinished business is C10's
   serializer, and the two touch: a spike that read serialized Core would test
   the IR boundary as well as its content. Doing the serializer first makes the
   spike stronger and makes it later.
