# `Source`, `main : Task Never {}`, and `core`'s shrink

Status: **survey §SO1–§SO9, written 2026-09-15; §SO8 decided 2026-09-16 as
D244–D253 (§SO10). §SO7's steps 1 to 3 are the scope of the first checkpoint,
and steps 4 to 8 wait for a review of them.**

This is the **fourth item of the M1b close-out** (`open-items.md`, "M1b
close-out — before M2"), and the largest. It is the item that takes `Cmd`, `Sub`,
`Platform.worker` and the `effect module` construct out of the language, puts
D71's pull-based `Source` in their place, makes `main` a `Task Never {}`, and
shrinks `core` to the four mandatory effects.

It is also the item `m1b-extern.md` §H18 handed the rest of the kernel splicer
to: `Platform.js` (739 lines), `Scheduler.js` (430) and `Time.js` (19) are here,
and so are all eleven effect managers.

Governing decisions, all taken and none reopened here: **D35** (`effect module`
leaves the language), **D71** (`Source` is a pull-based mailbox — `new`, `next`,
`close`; `ffi.md` F4), **D72** (`main : Task Never {}`, `portable-core.md` P8),
**D34** (`Crypto`, `Stream`, `Process` leave `core`; `Console` arrives),
**P1–P4** (the four mandatory effects, the module table, capability tokens),
**D55** (no erased errors), **D56** (structured concurrency is the concurrency
package's, not `core`'s).

---

## SO1 · What is true today, measured

Counted 2026-09-15 across `core`, `node`, `compiler-common`, `compiler-node`,
the `geng` CLI, `gren-format-lib`, `packages/`, `corpus/` and `harness/`.

### SO1.1 · The eleven effect managers, and how much of each is real

`portable-core.md` P3 says "eleven `effect module` declarations … every one is
rewritten", and the count is exact: **five commands and six subscriptions.**

| module | lines | kind | machinery | what the effect actually is |
|---|---|---|---|---|
| `Random` | 917 | command | 41 | pure — steps a `Seed` and `sendToApp`s |
| `Task` | 553 | command | ~62 | `Scheduler.spawn` |
| `ChildProcess` | 484 | command | 39 | `childProcess.spawn` + `on("exit")` |
| `HttpClient` | 940 | command | 124 | `http(s).request` and its events |
| `HttpServer.Response` | 174 | command | 63 | writes status, headers, body, then ends |
| `Time` | 762 | **subscription** | 107 | **a timer** — `setInterval` |
| `FileSystem` | 1,051 | **subscription** | 205 | **an event emitter** — `fs.watch` |
| `HttpServer` | 392 | **subscription** | 57 | **an event emitter** — `server.on("request")` |
| `Node` | 661 | **subscription** | 193 | **signals and lifecycle** — `beforeExit`, `SIGINT`, `SIGTERM` |
| `Terminal` | 224 | **subscription** | 97 | **an event emitter** — `stdout.on("resize")` |
| `WebSocketServer` | 259 | **subscription** | 83 | **an event emitter** — `ws`'s connection and message events |

**≈1,071 lines of manager machinery**, 210 of it in `core` and 861 in `node`,
plus `Node.gren`'s 155-line `Platform.worker` wrapper and `Platform` +
`Platform.Cmd` + `Platform.Sub`, 312 lines between them. About **1,540 lines**
exist to serve a construct that is leaving.

**"Eleven managers rewritten" overstates the work, and the census says by how
much.** Six of the eleven have a `Never` or trivial `onSelfMsg` — they never
route an event back to themselves at all, and a *command* manager is already
nothing but a `Task` with a `sendToApp` on the end. **Only four have a genuinely
stateful subscription loop**: `Time`, `FileSystem`, `Node` and `Terminal`, each
diffing a set of subscriptions against a set of spawned listener processes.

**And the six event sources are three shapes, not six.** One timer, one
signal-and-lifecycle source, and **four node `EventEmitter`s** — `fs.watch`,
`server.on("request")`, `stdout.on("resize")` and `ws`'s events. Four of the six
are the same problem, which is exactly the problem `Source` was designed for.

### SO1.2 · `Cmd` and `Sub` are concentrated, not spread

Only **7 of `core`'s 36 exposed modules** mention `Cmd`, `Sub` or `Platform` at
all, and one of those (`Process`) only through a type alias:

| where | sites | what |
|---|---|---|
| `core/src` | 37 `Cmd`, 22 `Sub` | `Platform`, `Platform.Cmd`, `Platform.Sub`, `Task`, `Random`, `Time` — and nothing else |
| `node/src` | 29 `Cmd`, 15 `Sub` | 28 of them in `Node.gren`, the rest one or two per manager |
| the `geng` CLI | 21 `Cmd`, 1 `Sub` | **two files**, `Main.gren` and `Terminal/Run.gren` |
| `compiler-node/src` | 7 `Cmd`, 0 `Sub` | **two of nine files**, `FileSystem/Lock.gren` and `Compiler/Backend.gren` |
| `compiler-common/src` | 4 lines | **the AST of `effect module`**, not runtime use |
| `gren-format-lib/src` | 10 lines | the same — formatting an effect-module header |
| **`packages/`** | **0** | `geng/protobuf` and `geng/core-wire`, 7,656 lines, entirely unaffected |
| `corpus/` | 10 `Cmd`, 1 `Sub` | five sites: four `init`-shape cases and one reject case |

**`Stream` is clean.** The module that does `core`'s actual I/O — 604 lines plus
`Stream.Log`'s 53 — mentions neither `Cmd` nor `Sub`. That matters more than it
looks; see §SO5.

### SO1.3 · The corpus is insulated, and that was not free

**None of the 98 `accept` cases declares a `main`.** They expose `Case.results`
or `Case.run`, and `harness/run.py` generates the wrapper — three templates,
chosen by `case.json`'s `shape`:

| shape | cases | what the case exposes |
|---|---|---|
| `pure` | 81 | `results : Array { name : String, value : String }` |
| `task` | 13 | `run : (String -> Task Never {}) -> Task Never {}` |
| `init` | 4 | `run : … -> (Task Never {} -> Init.Task (Cmd a)) -> Init.Task (Cmd a)` |

So the language change reaches the corpus through **three templates in
`run.py`**, three more in `cache.py`, one each in `proto.py` and `spike.py`, and
`harness/wire-codec/Main.gren` — nine places, not 98. Of the 38 `reject` cases,
**29 declare `main : String`** and the rest a `Bool`, an `Int` or a function:
they are rejected before a program shape matters. Exactly one case,
`reject/main-bad-flags`, is about `Platform.worker`, and it loses its subject
when `Platform` does.

**The four `init`-shape cases are the only corpus code that names `Cmd`**, and
they name it once each, in a signature.

### SO1.4 · The front end is a `Task` program wearing a costume

The `geng` CLI is 11,699 lines of Geng and a full `Node.defineProgram` TEA
program, and its own source already says what it is:

```gren
main = Node.defineProgram
    { init = init, update = update, subscriptions = \_model -> Sub.none }
...
    | RunCmd (Cmd Msg) -- TODO: remove
```

Its `subscriptions` is `Sub.none`. Twelve of its 21 `Cmd` occurrences are
`Cmd.none`. The shape that carries real work is `Task Error (Cmd msg)` in
`Terminal/Run.gren` — a `Task` whose answer is a command to post to itself.
`compiler-node`'s `FileSystem/Lock.gren` is the same: its `aquire` and `release`
are `Task.succeed x |> Task.perform identity`, **a `Cmd` used purely to send a
message to yourself**, which is precisely what a mailbox subsumes.

`Init` is in the same condition. `node/src/Init.gren` is 63 lines, `Init.Task` is
a newtype over `Task Never a`, and its only `Cmd` use is two `commands =
Cmd.none` literals. P8 says `Init` disappears; the census says there is almost
nothing there to remove.

### SO1.5 · `Task` is still entirely kernel, and `Source` does not exist

`Task.gren` has **zero `@prim` declarations and twelve `Gren.Kernel.Scheduler`
calls**. `Core.Prim` has the `task_` group — `succeed`, `fail`, `and_then`,
`on_error`, `concurrent`, `race`, `bracket`, `finally` — and the `source_`
group — `new`, `next`, `close` — with their arities, and **`Canonicalize.Prim`
has a type for none of them**, on purpose:

> `Transient` and `Source` are types `core` does not have yet. An entry invented
> for one of those would be speculation compiled into the compiler and checked
> by nothing.

`Transient` has since arrived twice (D233, D240). `Source` has not arrived at
all: there is no `Source` module, no `Source` type, and nothing in `core` that
could be one. **This item contains a fifth primitive group**, of the same shape
as §H8 step 7's four, and it is the only one whose type does not exist yet.

Of `Task.gren`'s 553 lines, **about 62 are the `Cmd` surface** — `perform`,
`attempt`, `execute`, `executeCmd`, `cmdMap` and the manager. Everything else —
`succeed`, `fail`, `map`, `andThen`, `sequence`, `onError`, `mapError`,
`bracket`, `finally` — is `Cmd`-free and survives verbatim.

`Process` is 4 exposed names in 46 non-comment lines, and its **only tie to
`Platform` is `type alias Id = Platform.ProcessId`**, a bare one-constructor type
that could move into `Process` in a line.

---

## SO2 · The item is four independent changes, and only one ordering is forced

This is the survey's main structural finding. `open-items.md` registers item 4
as one thing; it is four, and measuring them apart is what makes it schedulable:

| | change | depends on |
|---|---|---|
| **A** | `main : Task Never {}`; `Init` disappears | nothing |
| **B** | `Source` exists, over the `source_` primitives | nothing (but see §SO4) |
| **C** | `Cmd`, `Sub`, `Platform.worker`, `effect module` leave; eleven managers rewritten | **B** |
| **D** | `core`'s shrink: `Crypto`, `Stream`, `Process` out; `Console` in | nothing |

**Only C depends on B.** A is nearly free and touches the nine harness templates
and the CLI's `Main.gren`. D is independent of all of it, because §SO1.2 found
`Stream` free of `Cmd` and `Sub` — the two halves of this item that looked
entangled are not.

That matters because C is the expensive half (≈1,540 lines and eleven modules)
and D is the risky half (every program in the tree writes its output through
`Stream`, including the harness and all 98 accept cases). Doing them in one
step would make a failure impossible to attribute.

---

## SO3 · What replaces each manager

The replacement is `ffi.md` F4's, and it is the same for every one: an extern
takes a `Source msg` argument, the runtime hands its implementation an `emit`
and a `close`, and the program reads with `Source.next` in an ordinary `Task`
loop.

**The five command managers do not need `Source` at all.** A command manager is
a `Task` the runtime was asked to run and post the answer of; with `main` a
`Task` and `Cmd` gone, the caller runs it and has the answer. `Random.generate`
becomes `Random.generate : Generator a -> Task x a` over the same pure stepping;
`ChildProcess.spawn` and `HttpClient`'s four commands are already `Task`s under
their manager; `HttpServer.Response`'s manager is four writes and an end, in a
`let`. What is deleted is the routing, not the effect.

**The four event-emitter subscriptions are one shape**, and if it is written
once the other three are a call to it:

```gren
-- node, in each package that owns an emitter
@extern(js, "FileSystem", "watch")
watch : Permission -> Source WatchEvent -> Path -> WatchOptions -> Task x Watcher
```

**`Time` is the one that is genuinely different.** Its manager spawns one
`setInterval` process per distinct interval and diffs the set on every change;
`Time.every` becomes a function that takes a `Source Posix` and an interval, and
the diffing disappears because the program owns the source.

**`Node`'s signals are different again**, and they are the reason `main`'s shape
matters: `beforeExit` is the event loop going idle, which under a `Task Never {}`
main is the program ending. That is a question, not a rewrite (§SO8.6).

---

## SO4 · `Source` on JavaScript

`ffi.md` F4 says what it is per runtime — on JS, "a queue owned by
`Scheduler.js`, read with its existing `RECEIVE` node; `emit` enqueues and wakes
the reader". `Scheduler.js` has that node today: `_Scheduler_receive` is what
`onSelfMsg` is delivered through, and the eleven managers are its only users.

So the JS implementation of `source_new`, `source_next` and `source_close` is
**the mailbox `Scheduler.js` already has**, with the effect-manager protocol
peeled off it. That is the cheapest part of this item and the one with the most
leverage: it is what lets the other 429 lines of `Scheduler.js` become, in P3's
words, "the JS runtime's private business".

What the survey cannot settle by measuring is **the type**, and that is §SO8.2:
`Source msg` is a mailbox with one reader, and nothing in the type says so.

---

## SO5 · `core`'s shrink, and the knot in it

P2's table says `Crypto` → `geng/crypto`, `Stream` and `Stream.Log` →
`geng/stream`, `Process` → the concurrency package, `Platform.*` → the TEA
package. `String.Regex` already left (D165, `m1b-str.md` §T23). That removes
**3,516 lines** from `core` — `Crypto` 2,859, `Stream` 604 and `Stream.Log` 53 —
and `Console` arrives in their place, `String`-only and best-effort:

```gren
Console.write    : String -> Task x {}
Console.writeErr : String -> Task x {}
```

**The knot: everything that prints, prints through `Stream`.** The harness's
three runner templates write with `Stream.writeLineAsBytes`; so do the four
`init`-shape cases, the CLI's every report, and `gren-format-lib`'s test runner.
If `Stream` leaves `core` before something replaces it, every program in the
tree needs a package that does not exist yet.

`Console` is that something, and the census says it is enough: the harness
writes **lines of text** and nothing else. So the order is forced — `Console`
arrives, everything that only writes lines moves to it, and `Stream` leaves
afterwards, as a package extraction rather than a rewrite. That is §SO7's step 6
and 7, and it is the one place in this item where doing it in the registered
order would not work.

`Process` is the other half, and §SO8.5 asks about it: P2 says `Process.Id`,
`spawn` and `kill` "do not survive", but four managers spawn a listener process
and kill it, and the concurrency package that is supposed to replace them is not
M1b work.

---

## SO6 · What the splicer is still waiting for

`m1b-extern.md` §H18 measured this and it does not change here: **item 4 does not
delete the kernel splicer either.** It takes `Platform.js` (739), `Scheduler.js`
(430) and `Time.js` (19), which is 1,188 of the 1,710 lines left — and leaves
`Debug.js`, `Utils.js`, `Math.js`, `Basics.js` and `Bitwise.js`, which wait on
A9 and on §H18.3's four unowned names.

---

## SO7 · The steps, once §SO8 is settled

1. **`Source` in `core`**, over the three `source_` primitives: types in
   `Canonicalize.Prim`, JavaScript in `Generate.CoreJS.Prim` over the mailbox
   `Scheduler.js` already has, and the module. With `accept/source-fan-in` and
   `accept/source-bracket`, which `ffi.md` F8 already specifies.
2. **`main : Task Never {}`** — the nine harness templates, the CLI's
   `Main.gren`, `Init`'s disappearance, and `reject/main-error-type` and
   `accept/main-exit-status` from `portable-core.md` P9.
3. **`Console` in `core`**, and `accept/console-write` — P9's "the one effect
   every runtime has". Everything that writes lines moves onto it.
4. **`node`'s six subscription managers become externs over a `Source`**, the
   four emitter-shaped ones first, then `Terminal`, then `Node`'s signals.
5. **The five command managers lose their routing**, and `Task.perform`,
   `attempt`, `execute` and `executeCmd` are deleted with `Cmd`.
6. **`Platform`, `Platform.Cmd`, `Platform.Sub` and `effect module` are
   deleted** — the modules, the syntax in `compiler-common`'s parser, the
   formatter's handling and its 33 header fixtures, and `Platform.js`.
7. **`core`'s shrink**: `Crypto`, `Stream` and `Stream.Log` to packages,
   `Process` per §SO8.5.
8. **The `task_` group**, if §SO8.3 says it is in this item: `Task` over
   primitives, and `Scheduler.js` deleted.

Steps 1 to 3 are independent of 4 to 6 and can be checkpointed separately. Step
7 is the only one that can break every program in the tree at once, which is why
it is last and why step 3 comes before it.

---

## SO8 · The questions

1. **Is the item split into the four changes of §SO2, and taken in §SO7's
   order?** *Leaning: yes.* They are independent but for C on B, and the
   registered order — which reads as one change — would put `Stream`'s removal
   before `Console` exists.
2. **What is `Source`'s type, and what enforces the single reader?**
   `Source msg` with `new`/`next`/`close` is D71's, and nothing in that type says
   only one process may read it. *Leaning: nothing enforces it and the
   documentation says so*, as `Bytes.Transient`'s and the array builder's linear
   use are unchecked (D233, D240) — but a second reader silently stealing events
   is a worse failure than a copied transient, so this is worth a decision rather
   than an assumption.
3. **Does the `task_` group land in this item?** `Task` is the last big kernel
   user, and `Scheduler.js` cannot go while `Task.gren` names twelve of its
   functions. *Leaning: yes*, as step 8, because §H18 handed `Scheduler.js` here
   and leaving it means the hand-over was not one.
4. **Do `node`'s managers stay in `gren-lang/node`?** They become ordinary
   functions taking a `Source`, and nothing forces a package split. *Leaning:
   yes, no split* — `node` keeps its modules and loses its managers.
5. **Does `Process.spawn`/`kill` survive M1b?** P2 says they do not, but the
   structured replacement is the concurrency package's (D56) and that is not M1b
   work; four managers spawn and kill a listener today. *Leaning: they survive
   this item*, because removing them is D56's decision and not this one, and
   `Process` leaving `core` can wait for the package that replaces it.
6. **What does `Node`'s `beforeExit` subscription mean under a `Task Never {}`
   main?** Today it is "the event loop went idle"; under D72 a program ends when
   `main` completes. *Leaning: it is deleted rather than ported* — it exists to
   let a `Platform.worker` program notice it had nothing left to do, which a
   `Task` main answers by finishing.
7. **Is `effect module` removed from the syntax in this item, or only from the
   libraries?** *Leaning: from the syntax* — D35 says the construct leaves the
   language, and a parser that still accepts it keeps 33 formatter fixtures and
   four AST constructors alive for something nothing can write.
8. **`reject/main-bad-flags` loses its subject.** It tests `Platform.worker`'s
   flags decoding. *Leaning: it is replaced by `reject/main-error-type`*, P9's
   case that a `main : Task String {}` is refused with an error naming `Never`.

---

## SO9 · Corpus obligations

From `portable-core.md` P9 and `ffi.md` F8, all of them this item's:

| case | what it holds |
|---|---|
| `accept/source-fan-in` | two externs emit into one `Source`, one reader receives every event, `next` after `close` is `Nothing` (D71) |
| `accept/source-bracket` | a `Source` opened under `Task.bracket` is closed when the body fails |
| `accept/console-write` | the one effect every runtime has, on every target |
| `accept/main-exit-status` | a completing `main` exits 0; a crashing one does not |
| `reject/main-error-type` | `main : Task String {}` is refused, naming `Never` and suggesting `Task.onError` |
| `accept/task-concurrent-order` | `Task.concurrent` gives the same *results* on every backend — results, never interleaving (P7) |

---

## SO10 · The decisions, taken 2026-09-16

§SO8's eight leanings stand. Four were confirmed explicitly — §SO8.1 (the split
and the order), §SO8.3 (`task_` lands here), §SO8.5 (`Process` survives) and
§SO8.7 (`effect module` leaves the syntax) — and the other four are taken on the
leanings as written, so they are the ones to object to.

- **D244** — §SO8.1. Item 4 is the four changes of §SO2, taken in §SO7's order,
  each checkpointed on its own. `Console` arrives before `Stream` leaves.
- **D245** — §SO8.2. `Source msg` has one reader and **nothing enforces it**.
  A second reader takes events from the first, as a non-linear transient copies
  (D233, D240); the documentation says so and no check does. A cheap check is
  possible later — the primitive could refuse a second `next` from a different
  process — and is not taken now, because it would be the only primitive in the
  table that knows what a process is.
- **D246** — §SO8.3. The `task_` group lands in this item, as §SO7's step 8,
  because `Scheduler.js` was handed here (§H18) and it cannot leave while
  `Task.gren` names twelve of its functions.
- **D247** — §SO8.4. `node` keeps its modules and loses its managers. No package
  split: a manager becomes ordinary functions that take a `Source`.
- **D248** — §SO8.5. `Process.spawn` and `Process.kill` survive this item and
  stay in `core`. `portable-core.md` P2's "do not survive" is D56's structured
  concurrency, which is the concurrency package's work and not M1b's; four
  subscription managers spawn and kill a listener today, and `Process` leaves
  `core` when the package that replaces it exists.
- **D249** — §SO8.6. `Node`'s `beforeExit` subscription is deleted rather than
  ported. It exists so that a `Platform.worker` program can notice it has
  nothing left to do; a `main : Task Never {}` answers that by finishing.
  `SIGINT` and `SIGTERM` are real events and become a `Source`.
- **D250** — §SO8.7. `effect module` leaves the syntax, not only the libraries:
  the four AST constructors in `compiler-common`, the parser's handling,
  `gren-format-lib`'s formatting of a manager header, and the 33 formatter
  fixtures that hold it.
- **D251** — §SO8.8. `reject/main-bad-flags` is replaced by P9's
  `reject/main-error-type`, since `Platform.worker`'s flags are what it tests
  and `Platform` is going.

### SO10.1 · What the survey could not measure: `source_new`'s argument

`Core.Prim` has given `source_new` an arity of **1** since C13's table was
transcribed, and **nothing anywhere says of what**. D71 writes
`Source.new : Task x (Source msg)`, which takes no argument at all.

- **D252** — `source_new` is the table's **first zero-arity primitive**:
  `source_new : Task x (Source a)`, and `Core.Prim`'s arity for it becomes 0.
  The arity was transcription rather than a decision — the same kind of
  correction D236's numeral took at §AR14 — and no wire code moves, since a
  primitive's code is its position in the table and not its arity.

  **A `{}` argument would not have bought what it looks like it buys**, and
  working out why found an invariant of the scheduler worth writing down.
  `Source.new : Task x (Source a)` is a *value*, so `core` holds one of it
  however the primitive is spelled: `new = newPrim {}` is as much a CAF as
  `new = <the prim>` is. A `{}` would give a fresh node per *call site
  evaluation*, which for a top-level binding is once either way. So the
  question is not the arity but whether **one `_Scheduler_binding` node may be
  shared between processes**, and the answer is in `Scheduler.js`: a binding
  node carries `__kill`, the live cancel function of the process running it,
  which `_Scheduler_rawKill` reads back off `proc.__root`. Two processes parked
  on one node would share one cancel function.

  `source_new` is safe because **its callback completes synchronously**: it
  allocates a mailbox and calls back before returning, so no process is ever
  parked on the node, `__kill` is `undefined` both times it is written, and each
  *run* allocates its own mailbox because allocation is what running does.
  `source_next`, which does park, takes the source and so builds a fresh node
  per call. The rule this leaves for whoever adds the next `task_` primitive:
  **a shared binding node is safe only when it never parks.**
- **D253** — the type is `Source.Source`, parameterized, in a module `core`
  **does** expose, unlike the two transients: `portable-core.md` P2 lists
  `Source` among the modules that stay in `core`, and its whole purpose is to be
  named in the signature of every extern that emits events.

| primitive | type |
|---|---|
| `source_new` | `Task x (Source a)` |
| `source_next` | `Source a -> Task x (Maybe a)` |
| `source_close` | `Source a -> Task x {}` |

---

## SO11 · Step 1: `Source` exists

Built 2026-09-16 (D245, D252, D253, D254; core 43ba917, compiler 9f5d264e).

`core` has a `Source` module over the three `source_` primitives, an extern may
take a `Source` and emit into it, and `accept/source-fan-in` holds the
mechanism. This is the first of §SO7's steps and the only one the other three
depend on.

### SO11.1 · What the step had to decide on the way

Three things the survey had not measured turned up in the building, and each is
a decision rather than a detail.

**`Task`'s type lived in the module this item deletes.** `Platform` declares
`type Task err ok`, and `Task.Task` is an alias of it — so the primitive table
would have had to name `Platform.Task`, a module that is going. It cannot simply
move into `Task`: `Platform.sendToApp` and `sendToSelf` answer a `Task`, and
`Task`'s own effect manager names `Platform.Router`, so the two would import each
other. It went to an **unexposed `Task.Internal`**, which is the answer
`Bytes.Transient` (D233) and `Array.Transient` (D240) gave to the same problem,
and it is where the type stays when `Platform` goes. `Platform.Task` and
`Task.Task` are both aliases of it now, so no source anywhere changed.

The compiler named `Platform.Task` in **four** places — `Canonicalize.Module`'s
`endsInTask`, two rows of `Core.Extern`'s classifier and
`Type.Constrain.Module`'s effect-manager shape — and every one had to move with
it. That is worth knowing before step 6: the type's home is compiler-visible,
not just `core`'s business.

**A fifth place was an error message, and fixing it was an improvement.**
`reject/extern-function-returns-task` started printing
`Task.Internal.Task Basics.Never {}` — naming a module nobody can import.
`Reporting.Error.Canonicalize.coreType` now prints a `Task` under the module a
reader would write, so the recording says `Task.Task Basics.Never {}`. That is
**better than what was there before**: it used to say `Platform.Task`, which was
not what the source wrote either — the case writes `Task Never {}` — and was
only tolerable because `Platform` happened to be exposed. An error names a
module the reader can import.

**`source_new` takes nothing, and that broke an assumption** (D252). The
lowering eta-expands a primitive used as a value, and said so:

> Unreachable: every primitive takes at least one argument

which is now false, and was reached as a `thread blocked indefinitely in an MVar
operation` — the `error` killing a worker thread rather than a message.
`Core.Lower.Expression.primValue` answers `EPrim op []` for a nullary primitive,
because a primitive that takes nothing is already a value, and `Core.PrimSpec`'s
"gives every primitive an arity of at least one" is now "gives every primitive
but `source_new`".

**`source_next` cannot answer a `Maybe`** (D254). It was written that way first.
The helper that would build the `Just` is *emitted JavaScript*, and the
constructor it named would be a name the linker had no reason to keep: a type
that mentions `Maybe` creates no dependency on its constructors, and a `when`
tests a tag rather than calling one. No other helper in
`Generate.CoreJS.Prim` references a Geng value at all, so this would have been
the first, and it would have been a latent dead-code-elimination bug rather than
a compile error. The primitive answers an `Array` — empty once the source is
closed and drained — and `Source.next` builds the `Maybe` in Geng. That is the
shape `arr_get` (D239) and `str_find` (D206) already have, **except that here it
is forced rather than chosen**, which is the general rule this leaves behind: an
emitted helper may not name a Geng constructor.

### SO11.2 · What an implementation is handed

`ffi.md` F4 says the runtime hands an implementation "a mailbox handle and two
functions". As built it is one object with the two functions on it, so the only
two things an implementation can do to a source are the two the design gives it:

```js
function watch(events, path, succeed, fail) {
  const w = fs.watch(path, (kind, name) => events.emit({ kind, name }));
  w.on("close", () => events.close());
  succeed(w);
}
```

`Core.Extern` gains a `SourceOf` value for it. A `Source` is an **argument
only** — the implementation never answers one, because the mailbox is the
caller's and what it is given is the two ends of it. `emit` puts its value
through the same inbound check a returned value gets, so

```
extern Case.wrongType: the implementation gave 42 where the type says String
```

is what emitting a host number into a `Source String` says, naming the extern
rather than the mailbox.

**Emitting into a closed source is a no-op, not an error.** An event that
arrives while a program is shutting down is the ordinary case, not a mistake.

### SO11.3 · What checked it

- **`accept/source-fan-in`**, seven rows: two implementations emitting into one
  source with one reader seeing `a0,a1,b0,b1` in arrival order; a reader parked
  before its event exists being woken by a later `emit`; `Nothing` after close
  and drain; `close` twice; an event emitted after close being dropped; the
  inbound check on `emit`; and a source closed by `Task.bracket` on the failure
  path, whose still-held reader is answered `Nothing` rather than parking
  forever. It passes on all five fork targets and is skipped on `stock-gren`,
  which has no `Source` at all — a new harness feature, `source`.
- **`accept/source-bracket` is that last row rather than a case of its own.**
  `ffi.md` F8 lists it separately; splitting it would duplicate the
  implementation file for one line of Geng, and the row names what it holds.
- **`cabal test`**: 392 examples, no failures. `Canonicalize.PrimSpec` pins the
  three types, that `source_new`'s is not a function type, that `source_next`
  answers an `Array`, and that the eight `task_` primitives still have none.
