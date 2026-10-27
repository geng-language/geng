# Native concurrency — CSP and actors

Status: **not scheduled, and not a decision record.** SEED.md's "Future"
section names CSP-like channels and an in-process actor model as things to
explore eventually. This document exists to answer one question — *is that still
reachable from where the design now stands?* — and then to write down the small
number of things M3 must not spoil to keep it cheap.

Nothing here is committed. §N7 is the part with teeth: it constrains M3, which
*is* scheduled.

Governing decisions: **D5** (Boehm, now permanent per D47), **D14**
(trampoline tail calls), **D15/D20** (the embedded runtime is pure,
synchronous, single-entry), **D17** (no target-specific syntax), **D18** (M3's
native runtime is synchronous, blocking, single-threaded, Linux only), **P1/P3**
(`main : Task Never {}`; `Process` is a runtime package), **C7** (the `Array`
transient). Background: `gren-beam/docs/concurrency.md`.

---

## N1 · The answer: yes, and three decisions actively help

**`main : Task Never {}` with `Process` outside `core`** (P1, P3) is the enabling
one. Concurrency lives in a runtime package, so a future multi-threaded `os`
runtime adds processes and channels without touching the language, `core`, Core,
or any other backend. D17's "no target-specific syntax" is not an obstacle here;
it is the reason this stays a package rather than becoming a fork of the
language.

**The machinery already exists in miniature.** `Gren/Kernel/Scheduler.js` was a
green-thread interpreter with a run queue and per-process mailboxes —
`gren-beam/docs/concurrency.md` §2 calls it, correctly, "a small BEAM." A
`Task` is a reified tree of `SUCCEED` / `FAIL` / `BINDING` / `AND_THEN` /
`ON_ERROR` / `RECEIVE` nodes stepped by a scheduler. That is the seed of a
native scheduler, not something to invent. *The file is deleted since D246
(`m1b-source.md` §SO24): the same interpreter is now helpers the JavaScript
backend emits (`taskHelpers` in `Generate/CoreJS/Prim.hs`), behind the `task_`
and `source_` primitives, and that is the reference now.*

**D14's trampoline is a preemption point.** Mutual and general tail calls
already bounce through an indirection, so a scheduler can check a preempt flag
there for very close to nothing. That is the BEAM's reduction counter, arriving
free from a decision made for entirely unrelated reasons.
*Under clang D14's tail calls are `musttail` calls since D989
(`m4-visiterm.md` §VA18), which do not return to a loop; a preemption check
there is a check before the call, not free.*

## N2 · Purity buys something here that it buys nowhere else

Go needs channels *because* memory is shared and mutable; the channel is the
discipline that makes the sharing safe. In Geng, values are immutable, so
sharing across threads is safe by construction — there is no data race available
on Geng data.

Combined with D5's single shared heap, that has a consequence worth stating
plainly:

> **Sending a large `Array`, `Dict` or record over a native channel is a pointer
> copy — O(1).**

On the BEAM the same send is O(n), because messages are copied between per-process
heaps (`gren-beam/docs/openQuestions.md` §1.1 and `concurrency.md` Q4.4; large
binaries are the refcounted exception). So a native CSP runtime would **beat the
BEAM** on message-heavy workloads. That is not the outcome anyone would predict
from "the BEAM is the concurrency platform," and it falls out of decisions
already made.

The corresponding cost is §N4's, and the two are the same trade seen from both
ends: one shared heap gives cheap sends and a global pause; per-process heaps
give expensive sends and independent collection.

**This is a per-runtime complexity divergence and would have to be published**,
exactly like C7's transient table. Message-send cost is O(1) on `os` and O(n) on
`beam`.

## N3 · Obstacle 1 — stacks, and why Go's model is unavailable

Goroutines are cheap because a goroutine stack starts small and is **copied**
when it grows. Copying requires precise pointer maps, so the runtime knows what
to relocate. **A conservative collector cannot move a stack**, because it cannot
distinguish a pointer from an integer that looks like one, and must not rewrite
either. So Go's model is unavailable while D5 stands, and D19's guard-page
design is a per-thread mechanism that does not scale to a hundred thousand
processes.

The four candidates:

| | scales to | preemption | needs |
|---|---|---|---|
| one OS thread per process | thousands | OS | nothing new |
| fixed-size stacks | ~10⁵ at 64 KB = 6.4 GB | guard page per stack | nothing new |
| segmented stacks | high | prologue check | a stack-limit check in every C function prologue; Go abandoned these in 1.3 over the hot-split problem |
| **interpreted `Task`, process as a heap object** | millions | at task steps, plus §N1's trampoline hook | nothing new |

**The last is the answer, and it is continuous with what already exists.** A
process is a heap object rather than an OS stack, so there is nothing to grow
and nothing to move; the scheduler then runs M:N across OS threads for real
parallelism. It also makes `Process.kill` trivially correct — dropping a heap
object — which dissolves `gren-beam` Q4.1's worry about killing a task that has
become a call stack.

Its one weakness is that a long *pure* computation between task steps is not
preemptible. Two mitigations, both cheap and both precedented:

1. the trampoline preempt check of §N1;
2. a Core→Core pass inserting yield checks in loops — the BEAM's reduction
   counting, and Go's own pre-1.14 cooperative preemption.

## N4 · Obstacle 2 — the global GC pause, and D5's next revisit trigger

Boehm stops the world across every registered thread, so pause time scales with
live heap. Boehm's thread support is mature and it has parallel marking, so this
*works* — it is the ceiling, not a blocker. But the BEAM's per-process heaps and
Go's concurrent collector both exist specifically to avoid it, and a server
running many small processes is exactly the workload that notices.

D47 retired D5's revisit trigger, on the grounds that WasmGC needs no collector
of ours and portability therefore no longer forces a change. That left D5 with
no scheduled reason to be revisited. This supplies the successor:

> **"A multi-threaded native runtime" is D5's next revisit trigger**, replacing
> "wasm becomes a release target." The motivation is performance rather than
> portability, which is exactly the kind D47 said remains live.

`DESIGN.md` §4.3c's two reversibility conditions are what keep that swap
affordable, and they were already worth holding to:

1. all allocation behind a single `geng_alloc()` seam — no direct Boehm calls in
   emitted code, no Boehm types in `Low`;
2. D6's ban on Cheney-on-the-MTA, which would fuse the collector into the
   calling convention.

The candidates when it is revisited are unchanged: precise collection with a
shadow stack, or refcounting with reuse analysis. The second acquires a second
argument at that point, since `core.md` C7 rejected refcount reuse partly for
lack of a reason to pay for it.

## N5 · Obstacle 3 — blocking FFI on an M:N scheduler

A blocking syscall parks a carrier thread. Go solves this with the netpoller
plus a handoff to a fresh thread; the BEAM uses dirty schedulers. Geng would
need one of: non-blocking I/O in the `os` runtime with the scheduler as an event
loop, a handoff pool for blocking calls, or both.

D18 deliberately defers all of this — M3 is blocking and single-threaded — and
nothing about `portable-core.md` P5's `os` API forecloses it. `Os.File` is an
opaque handle rather than a file descriptor precisely so that the runtime can
change what sits behind it.

## N6 · What it looks like in the language

No syntax. D17 forbids it and it is not needed:

```gren
Process.spawn   : Task x a -> Task y (Process a)
Process.kill    : Process a -> Task x {}

Channel.new     : Int -> Task x (Channel a)          -- capacity
Channel.send    : Channel a -> a -> Task x {}
Channel.receive : Channel a -> Task x a
Channel.select  : Array (SelectCase msg) -> Task x msg
```

`select` is the one place Go's syntax genuinely buys something, because its
cases are heterogeneous in type and mix sends with receives. In a typed
functional language that becomes a `SelectCase` sum type — more verbose, and
more honest about what is being matched.

Actors and CSP are then two packages over one scheduler, since a mailbox is a
channel with a fixed owner and a channel is a mailbox with several readers.
Whether they are really two APIs or one is a genuine question, and deferring it
costs nothing.

**How fibers are spawned is *not* deferred — see §N9.** It is the one part of
this document that is decided, because it is the part that cannot be changed
later.

**Two runtimes, not one.** D15 and D20 keep the *embedded* runtime pure,
synchronous and single-entry behind a global lock. A multi-threaded standalone
executable and an embedded `.so` are different runtimes on D24's axis (`os`
versus `host`), and the axis already separates them. Host-stepped scheduling
(`geng_step()`) stays the later extension for the embedded side; it does not
have to arrive together with this.

## N7 · What M3 must not spoil

This is the part that constrains work already scheduled.

### 1. The transient must be thread-confined — **the only race Geng could have**

`core.md` C7's transient is the single mutable value in the language, and its
`finalized` flag is a plain non-atomic write (`Gren/Kernel/Array.js:207-211`;
*since D240 the flag is `escaped` on the backend-emitted `_ArrayPrim_Transient`,
`arrayHelpers` in `Generate/CoreJS/Prim.hs`, and the write is as plain*).
A transient escaping to another thread is a data race, and it is the *only* one
available, because every other Geng value is immutable.

The fix is cheap designed in and awkward retrofitted, once transients are in
every array-building loop in the ecosystem:

> **A transient carries its owning thread. A push, set or `toArray` from any
> other thread takes the copy path**, exactly as a non-linear use already does.

That is a thread-local read and a comparison on the hot path, not an atomic
operation. It is also *correct today* on a single-threaded runtime, where the
comparison always succeeds — so M3 can implement it now and pay nothing.

### 2. D18's interpreter must be a scheduler with one thread, not an evaluator

The synchronous blocking interpreter is the natural place to write a direct
recursive evaluator over `Task`. **Don't.** Write it as a scheduler with a run
queue holding exactly one process, stepping a reified `Task`. M:N is then an
extension of the same structure rather than a rewrite of it, and the JS
scheduler is a working reference for the shape.

### 3. `Task.concurrent`'s sequential order at M3 must stay *unspecified*

`portable-core.md` P7 runs `Task.concurrent` sequentially on native at M3.
That is an implementation, not a semantics. If corpus entries or documentation
assert the order, programs will come to depend on it, and real concurrency
becomes a breaking change. P7 already says the differential harness must not
assert on effect interleaving; this is the reason it matters.

### 4. Cancellation must run `bracket` release handlers

§N9 puts `Task.bracket` in `core` at **M1b**, before any scheduler exists. Its
contract is that release runs on success, on failure *and on cancellation*. M3's
single-threaded interpreter has no cancellation, so the third case is
unreachable there — and the interpreter must still be written so that adding it
is not a redesign. *Amended by D495 (`m3-native.md` §NA7): it has
cancellation, because `race` and `Process.sleep` are `core`'s and the corpus
cancels a sleeping child; the third case is reachable at M3, and the
constraint below is met by §E18's process state.* Concretely: release handlers hang off the process's state,
not off the C stack.

### 5. Hold `DESIGN.md` §4.3c's two reversibility conditions

Per §N4. They are cheap now and expensive to retrofit, and they are what keep
the collector swap a change in `Low` rather than a rewrite of emitted code.

### 6. The four mandatory effects must have unspecified cross-process ordering

`Console.write`, `Time.now`, `Time.monotonic` and `Random.seedFromEntropy`
(P1) are the only effects in `core`. Their *within-process* ordering is
sequential and specified. Their ordering *across* processes must be documented
as unspecified from the start, or the first multi-threaded run breaks a
guarantee nobody meant to make.

## N8 · What is genuinely open

Left open on purpose, because none of it has to be answered to keep the door
open:

- Whether the scheduler is work-stealing, and its process-to-thread policy.
- Whether actors and CSP are one package or two, and whether the mailbox or the
  channel is primitive.
- ~~Structured concurrency.~~ **Decided — see §N9.**
- Whether the BEAM runtime's `Process` and the `os` runtime's `Process` are the
  same API. They should be if the semantics can be made to agree; §N2's
  message-cost divergence is the main thing arguing they cannot.
- Distribution. SEED.md wants distributed programs, and on the BEAM that is
  OTP's, reachable through the FFI. Whether native ever grows an equivalent is a
  much later question and probably a different answer.

---

## N9 · Structured concurrency — **DECIDED**

This is the one decided part of this document, and it is decided now because it
is the part that cannot be decided later: **once `spawn` is in the tutorials it
is unremovable**, while adding it later is purely additive. Same asymmetry D10
uses for typeclasses.

> **All concurrency is structured. There is no unstructured `spawn` in the
> portable API.**

### N9.1 · The argument is Geng-specific, not borrowed

Gren already has both mechanisms, on opposite sides of the line:

```gren
concurrent : Array (Task x a) -> Task x (Array a)   -- Task.gren:222
spawn      : Task x a -> Task y Id                  -- Process.gren:81
```

`concurrent` *is* a nursery with a fixed child set — `_Scheduler_concurrent`
spawns one process per task, propagates the first failure and kills the
siblings. It is structured concurrency, already shipping, already the default
way Gren programs do two things at once.

`spawn` discards both `a` **and** `x`. That is the argument. Elm and Gren
deleted exceptions so that errors would be values you cannot ignore, and `spawn`
is the single construct in the language that ignores one: it takes a task that
can fail and returns a handle that cannot tell you it did. `portable-core.md`
P3 made this sharper rather than softer — with effect managers gone and
`main : Task Never {}` on every runtime, `Task` is now *the* effect vehicle
everywhere, so every effect that can fail can be thrown into the void by one
function.

Note what does **not** carry over from the general case. Nathaniel Smith's
argument for nurseries is substantially about resource lifetime and about
reasoning locally over shared mutable state. Purity gives Geng the second half
for free — no mutable state escapes a scope because there is none. What
structured concurrency buys *here* is lifetime and **error propagation**, and
the second is the one that matters, because it is the language's identity.

### N9.2 · The API

In `core`, per §N9.4:

```gren
Task.bracket : Task x r -> (r -> Task Never {}) -> (r -> Task x a) -> Task x a
Task.finally : Task Never {} -> Task x a -> Task x a
```

In the concurrency package (`runtime` = `os`, `beam`, `node`, `browser`):

```gren
type Nursery x
type Fiber x a
type ScopeClosed = ScopeClosed

scope  : (Nursery x -> Task x a) -> Task x a
spawn  : Nursery x -> Task x a -> Task ScopeClosed (Fiber x a)
await  : Fiber x a -> Task x a
cancel : Fiber x a -> Task Never {}

```

*Amended in review.* `concurrent` and `race` are **in `core`'s `Task`**, not in
this package — `portable-core.md` P2 and P7 already had them there, and M3's
single-process interpreter runs them (sequentially, order unspecified). They are
specified as *equivalent to* a `scope` with a fixed child set, so a program
written with them behaves identically once the package exists:

> **The "sequentially" is wrong for `race`, and `open-items.md` now says so.**
> Running `concurrent`'s children in some order still produces all their
> results and differs only in the interleaving of effects, which §N7.3 keeps
> unspecified. Running `race`'s children in order makes the first one *started*
> the first to settle — so `race` returns element 0 always, a timeout never
> fires, and P7's unspecified order becomes the specified answer. §N7.2's
> "scheduler with one process, not an evaluator" is what fixes it, and this is
> the first thing that makes that obligation load-bearing.
> Found 2026-09-07, while `Task.race` was still unbuilt.

```gren
Task.concurrent : Array (Task x a) -> Task x (Array a)   -- core; ≡ scope + spawn + await
Task.race       : Array (Task x a) -> Task x a           -- core; ≡ scope + first result
```

> **D373 adds `Task.parallel`** (`m2-beam.md` §BM14), with `concurrent`'s
> contract and a different promise about cost: on the BEAM its children are
> processes that may use other cores and copy what they capture, while
> `concurrent`'s children share one process (§BM13, D375). Everywhere else
> it is `concurrent`. 2026-09-19. §N9.6's "`scope` maps onto `spawn_link`" is
> therefore true of `parallel`'s children only.

> **`race` is built, and both halves of that line moved** (D109, D110,
> `m1b-bracket.md` §E14, §E15). "First result" means the first to **settle**,
> succeeding or failing — a deadline is what `race` is for and a deadline
> fails, so a `race` that waited for a success could never time out. And the
> signature is `Task x a -> Array (Task x a) -> Task x a`: a race between no
> tasks has no result to return and no error to fail with, and the caller is
> who knows what an empty set of tasks means.

Also in `core`, and the thing every event-driven program reads from:
`Source msg` (D71, `ffi.md` F4) — a single-reader mailbox. A `Channel` in §N6
is a `Source` with several writers and a capacity; whether it is a separate
type or `Source` grown a `send` is one of the §N8 questions.

**`Nursery` is indexed by the error type**, so every child of a scope shares the
scope's error type. That is what makes propagation typed rather than erased; a
child with a different error type is fitted with `Task.mapError`, visibly. It is
a real constraint and it is the point.

**`scope` does not complete until every fiber has finished.** `await` is for
collecting results, not for handling errors — an unawaited failure cannot vanish,
because §N9.3 propagates it regardless.

`Process.Id` and `Process.kill` disappear; `Fiber` and `cancel` replace them.

### N9.3 · Error and cancellation policy

**First failure cancels the siblings and fails the scope.** This is Trio's
default and it is what Gren's `concurrent` already does, so it is not a new
behaviour to learn.

Cancellation cascades: cancelling a fiber cancels its own scopes and their
fibers, and every `bracket` release handler in between runs. A variant that
collects outcomes rather than failing fast (`settled`-shaped) is a package-level
addition, deliberately not the default.

### N9.4 · `Task.bracket` lands in `core` at M1b — **and this is scheduled work**

> **Built, 2026-09-07.** `docs/m1b-bracket.md` is the record: what the four
> clauses are (§E2), why `bracket` had to be a scheduler primitive rather than
> a combinator (§E3, D103), and what cancellation waits for (§E11, §E12, D107
> and D108, which amend the same day's D106). The two corpus cases §N9.8 asks
> for below are written, and a third holds `Task.concurrent`.
>
> §N9.3's *"`scope` does not complete until every fiber has finished"* turned
> out to be a claim about `Task.concurrent` **today**, not only about the
> package's `scope`: P2 specifies `concurrent` as a scope with a fixed child
> set, so the guarantee was already owed and the scheduler was not keeping it.
> It does now, and `Process.kill` — which is what §N9.2's `cancel` becomes —
> answers only once the killed process's release handlers have run.

Gren's `Task` has no resource-safety combinator at all: no `bracket`, no
`finally`, nothing. This was found while answering the concurrency question and
**it is not a concurrency problem**. `portable-core.md` P7's `os` file API
opens files at M3 with no way to close them on the failure path, in a
single-threaded runtime with no concurrency anywhere.

So `bracket` and `finally` join `core`'s `Task` at **M1b**, with the rest of the
`core` rewrite, and `portable-core.md` P2's module table is amended
accordingly. Release runs on success, on failure, and on cancellation — the
third case being unreachable at M3 and a constraint on every later scheduler
(§N7.4).

Structured concurrency's resource guarantee — *children cannot outlive the scope
that owns the open file* — is worth nothing without it, which is why the two are
decided together even though only one of them is scheduled.

### N9.5 · The wrinkle: a nursery can escape, and rank-2 would have stopped it

`Task.scope (\n -> Task.succeed n)` hands back a nursery whose scope has closed.
Haskell stops this with the `runST` rank-2 trick, and **we cannot**: `DESIGN.md`
§3.3 names the absence of higher-rank types as one of the three properties that
make monomorphization decidable under D9. This is the second time that absence
has bitten — `core.md` C7 records the first, where it closed off `ST`-style
scoped mutation.

The resolution keeps it off the crash path and on the value path:

```gren
spawn : Nursery x -> Task x a -> Task ScopeClosed (Fiber x a)
```

Spawning into a closed scope is an ordinary typed failure, not a runtime abort.
On-brand, and the only option available.

### N9.6 · This does not fight the BEAM

OTP supervision trees **are** structured concurrency — a supervisor owns its
children's lifetimes — expressed at runtime through child specs rather than
lexically through scopes. So `Task.scope` maps onto `spawn_link` plus monitors
plus a wait, and a Geng program written with scopes runs on the BEAM unchanged.

The relationship is one-way: scopes are *more* restrictive than OTP, so
everything expressible in scopes is expressible in OTP. Genuine OTP supervision —
restart strategies, `gen_server`, `application` — stays where D17 and P3 put it,
in the BEAM FFI package, reachable when wanted and not part of the portable API.

### N9.7 · The accepted cost

A real constraint that will annoy people arriving from Go and Erlang, on a
pattern they consider basic. A long-lived daemon — a connection pool, a metrics
flusher, a logger — hoists its nursery up to `main` rather than being spawned
wherever it is first needed. Trio considers that the point: the lifetime becomes
visible in the program's structure instead of hidden in whichever function
happened to start it.

If that turns out to be wrong, adding an unstructured `spawn` is additive and
breaks nothing.

### N9.8 · Corpus obligations

At M1b, for `bracket`:

- ~~`corpus/accept/bracket-release-on-failure`~~ — the release handler runs when
  the body fails, and the original error survives. **Written**, and it holds the
  acquisition-failed boundary and `finally` as well.
- ~~`corpus/accept/bracket-nested`~~ — nested brackets release innermost-first.
  **Written**, on the failure path, the success path, and with a handler caught
  between two brackets.
- ~~`corpus/reject/no-file-leak`~~ — an `os` program whose body fails closes its
  file, on every backend. Needs `os` and a file API, so M3. **Written** at M3
  as `accept/os-no-file-leak`, since it is a program that runs: a thousand
  failing bodies under a limit of 64 open files (`m3-os.md` §OS19).

With the concurrency package:

- `corpus/accept/scope-waits` — `scope` does not complete before its fibers do.
- `corpus/accept/scope-first-failure` — one child failing cancels its siblings
  and fails the scope with that child's error.
- `corpus/accept/scope-cancel-runs-release` — cancellation runs every `bracket`
  release handler between the fiber and the scope.
- `corpus/accept/scope-closed` — spawning into an escaped nursery yields
  `ScopeClosed` rather than crashing.
