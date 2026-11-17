# `Source`, `main : Task Never {}`, and `core`'s shrink

Status: **survey §SO1–§SO9, written 2026-09-15; §SO8 decided 2026-09-16 as
D244–D253 (§SO10). Steps 1 to 5 are built: `Source` (§SO11), `main : Task Never
{}` (§SO12), `Console` (§SO13), application-only capabilities with `Init`'s
removal (§SO14, D258), the six subscription managers as listeners over a
`Source` (§SO15, D260–D263), and the command managers as tasks (§SO16,
D264–D267), all but `Task`'s own, which goes in step 6. Step 6 is surveyed in
§SO17: three checkpoints, 6a to 6c, and seven questions, one of which reopens
P8. 6a is built (§SO18, D268–D270): every program the fork builds is a task
`main`, the CLI included. §SO17.4 was answered as its leanings, and 6b is built (§SO19,
D271–D278): `Platform`, `Cmd` and `Sub` are gone, and so are effect managers,
ports and every `main` but a task. 6c is built (§SO20, D279–D280): the `port module` and
`effect module` syntax is gone from both parsers and the formatter, and `port`
is an ordinary name. Step 7 is built (§SO21, D281): `Stream`, `Stream.Log` and
`Crypto` are the packages `geng/stream` and `geng/crypto`. Step 8 is surveyed
in §SO22: two checkpoints, 8a and 8b, two scheduler defects and a quadratic
`Task.sequence` found on the way, and six questions, taken as their leanings
(D282–D287). 8a is built (§SO23, D286–D287): a wait is the process's,
and `sequence` splits in halves. 8b is built (§SO24, D288): the scheduler is the
backend's, and `Scheduler.js`, `Platform.js` and `Sqlite` are gone. **Item 4 is
built.** Step 1 was reviewed 2026-09-16 and steps 4 to 8
follow without a further review.**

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
   `accept/source-bracket`, which `ffi.md` F8 already specifies. *Built,
   §SO11.*
2. **`main : Task Never {}`** — the nine harness templates, the CLI's
   `Main.gren`, `Init`'s disappearance, and `reject/main-error-type` and
   `accept/main-exit-status` from `portable-core.md` P9. *Built, §SO12 and
   §SO14; `Init`'s removal needed D258.*
3. **`Console` in `core`**, and `accept/console-write` — P9's "the one effect
   every runtime has". Everything that writes lines moves onto it. *Built,
   §SO13.*
4. **`node`'s six subscription managers become externs over a `Source`**, the
   four emitter-shaped ones first, then `Terminal`, then `Node`'s signals.
   *Built, §SO15. The six are five in `node` and `core`'s `Time`.*
5. **The five command managers lose their routing**, and `Task.perform`,
   `attempt`, `execute` and `executeCmd` are deleted with `Cmd`.
   *`HttpServer.Response`'s manager went in step 4 (D262). The other three
   are built in §SO16, and `Task`'s, with the four functions, moves to step 6
   (D264).*
6. *Surveyed in §SO17, which splits it into 6a, 6b and 6c.*
   **`Platform`, `Platform.Cmd`, `Platform.Sub` and `effect module` are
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
  *Retired by D286 (§SO22.9): a wait and its cancel function are the process's
  since step 8a, and a binding node is safe to share whether or not it parks.
  The rule was never enforced, and a zero-argument task extern broke it
  (§SO22.3).*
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

---

## SO12 · Step 2, first half: `main : Task Never {}` runs

Built 2026-09-16 (D72, D255–D257, with D258 decided; core, compiler and node at the same
checkpoint as §SO13).

A module on the `node` platform may declare `main : Task Never {}`, the
program runs it and ends when it does, and every harness template for a fork
target is one. `Program`, `String` and `Html` mains still work beside it: they
are §SO7's step 6's to remove, with `Platform`. What this half does **not**
do is `Init`'s disappearance, and §SO12.4 says why that turned out to need a
decision the survey did not see.

### SO12.1 · What `main` may be

- **D255** — Core's `Main` gets a fourth kind, **`MainTask`**, carrying
  nothing. The schema appends `MAIN_KIND_TASK = 3` and stays version 5, the
  way `bt_set_bytes` was appended at code 166 (D233); `Geng.Core.V5` is
  regenerated and the Haskell round trip covers it. The JS backend hands the
  binding to `_Scheduler_runMain`, which is **`core`'s**, not `node`'s: a
  program whose `main` is a task need not depend on `node` at all, and
  `accept/console-write` does not. It is only accepted on the `node` platform
  for now, since P8's browser `main` is produced by the browser package and
  that package does not exist.

  The link needed one thing the survey could not have predicted: a task `main`
  reaches no kernel module, so nothing pulled in `_Platform_export`, which
  every entry point is handed to. The first program built failed at load with
  `ReferenceError: _Platform_export is not defined`, and `Generate.runtimeEdges`
  now gives a task `main` edges to both `Scheduler` and `Platform`.
  `_Platform_export` has to find a new home in step 6.

- **D256** — **a `main : Task e a` is accepted when `e` is `Never` or a type
  variable nothing constrains, and `a` is `{}` or such a variable.** P8 wrote
  `Task Never {}` and nothing about variables, and the question is not
  academic: an unannotated `main = Console.write "hi\n"` infers `Task x {}`.
  A task that can fail with *any* error type cannot fail with a particular one,
  so the variable is as safe as `Never`, and refusing it would make an
  annotation compulsory for no guarantee. `accept/main-exit-status` has no
  annotation, which is what holds this. A constrained variable would not be
  safe — `Task.fail 3` — but measured, D157 has already made that one
  `Task Int a` by the time `main` is classified, so the rejection names `Int`.

  Anything else is `BAD MAIN TYPE`, naming what is wrong. For the error type it
  says a failure would have nowhere to go and shows `Task.onError` with
  `Console.writeErr`, which is P9's `reject/main-error-type`; for the answer it
  says to throw it away with `Task.map`. A `main` that is not a task at all is
  the error it always was, with `Task Never {}` added to the list of types the
  platform can run — which moved `reject/main-bad-type`'s recording, so that
  case's wording is now held for `geng-hs` only.

### SO12.2 · How a program ends

- **D257** — **a task `main` ends the process in exactly two ways.**
  *Completion*: standard output and error are written through, then
  `process.exit()`, whose status is `process.exitCode` — 0, unless the program
  chose one with `Node.setExitCode`. *A crash*, anywhere in the task: the
  error on standard error, status 1, and the process ends. Both end it even if
  a host resource the program opened is still open, because nothing can be
  listening to that resource once `main` is done.
  *Amended by D263 (§SO15.2). There was a third way, a `main` that can no
  longer complete, and it now fails with status 1.*

Three measurements decided the details.

| probe | before | after |
|---|---|---|
| 8 MiB through an awaited web-stream write, then `process.exit`, into a pipe read a second late | 8,388,608 bytes | — |
| 8 MiB through unawaited `process.stdout.write`, then `process.exit`, into a pipe | **65,536 bytes** | 8,388,608 with a `write("", callback)` first |
| a `main` that opens a `setInterval` and completes | would never exit | exits 0 |
| stack exhaustion in the first slice of `main` | printed, **exit 0** | printed, exit 1 |
| stack exhaustion after a `Process.sleep` | a source line first, exit 1 | the error first, exit 1 |
| `main = Node.setExitCode 3` | — | exit 3 |

The second row is why completion flushes: a write to a pipe is asynchronous on
POSIX, and `process.exit` drops what is queued. `Stream` happens to be safe,
because its write resolves in the host's callback, but nothing obliges every
extern to be. The fourth row is `compiler#385` — the output file's `try` catches
a crash in the synchronous part of `init` and exits 0 — and the fifth is node's
own report of an uncaught exception, which starts with a file path. So
`_Scheduler_runMain` catches both itself, a `try` around the first slice and an
`uncaughtException` listener for the rest, and reports them identically; a
crash's first line of standard error is the error, wherever in `main` it
happened. The output file's `catch` also sets `process.exitCode = 1` now, which
fixes `compiler#385` in the fork for the three older kinds of `main` too.

That moved nine corpus runs and nothing else: `accept/ffi-arity-mismatch`
(a load-time crash, on five targets) now specifies status 1, and
`accept/json-deep` and `accept/array-eq-large` record status 1 for
`geng-hs-nopasses` and `geng-hs-spec` where they recorded 0. `json-deep`'s
record covers stock as well, which still exits 0, so a divergence record's
`exit` header may now give a status per target
(`# exit: stock-gren=0, geng-hs-nopasses=1, geng-hs-spec=1`).

### SO12.3 · The harness

A target with the new **`task-main`** feature gets `RUNNERS`, whose `main` is a
task; `stock-gren` keeps `STOCK_RUNNERS`, the `Node.defineSimpleProgram` ones,
and `Target.runner` chooses. After §SO13 the fork's `pure` and `task` runners are
`Console.write` and import nothing from `node`. A new case shape, **`main`**, is
a case whose subject is `main` and which declares its own, compiled from its
`root-module` with no runner; `core-golden.py`, `wire.py` and `cache.py` stage it
the same way. `spike.py`'s JS cross-check, `proto.py`'s compile check and
`cache.py`'s three fixed programs are task mains on `Console`.

New cases: **`accept/main-exit-status`** (completes, with an interval timer
still open, unannotated), **`accept/main-crash-exit-status`** (a crash after a
write: the line arrives, status 1, the error first) and
**`reject/main-error-type`**. `reject/main-bad-flags` stays until `Platform`
goes; D251 replaces it then, since until then it still tests something.

### SO12.4 · What stopped `Init`'s removal: P8's capability premise

`portable-core.md` P8 says `Init` disappears and that "the guarantee it provided
(only `main` can mint capabilities) is preserved by the tokens being opaque and
their constructors unexported". **That is not so.** What `Init.Task` guarantees
is that a permission is minted only where the *application* decides: an
`Init.Task` can be run only by `defineProgram`'s `init`, so a dependency cannot
reach the filesystem unless the application hands it a `Permission`. If
`FileSystem.initialize` becomes an ordinary `Task` — as `state-of-geng.md` §5.2
writes it — any dependency's `Task x {}` can mint its own, opaque constructor or
not, and its type says nothing. P4's "the strongest static claim the language
can make about what a dependency can do" is lost. An unexported constructor stops
a dependency *forging* a token; it does not stop one *asking* for one.

The fix has to tell the application from its dependencies, and a type cannot,
once `main` takes no argument. It was put to Gilbert with three options —
application-only minting checked by the compiler, minting anywhere with P4
reduced to a convention, or reopening D72 to hand `main` a capabilities value —
and he chose the first.

- **D258** — **minting a capability is the application's.** The `initialize`
  functions become ordinary tasks, and the compiler refuses a reference to a
  capability-minting declaration from any module of a package dependency,
  outside the package that declares it. What `Init.Task` gated is what is
  gated: the six permissions, `Terminal.initialize`, and the `Environment`
  `init` was handed, which a task `main` gets from `Node.getEnvironment`. This
  is §SO7's step 2, second half, built in §SO14 with `Init`'s disappearance.

## SO13 · Step 3: `Console`

Built 2026-09-16 (D34, D259; core).

- **D259** — `core` exposes **`Console`**, `write` and `writeErr`, each
  `String -> Task x {}`, as P1 wrote them, and they are `@extern`s in `core`'s
  own `Ext/Console.js`, which is what `ffi.md` F7's amendment names `core`'s
  externs as being for. Three things P1 did not say are decided:
  **no newline is added** — `state-of-geng.md` §5.2 already writes
  `Console.write (… ++ "\n")`; **the task completes in the host's write
  callback**, so writes arrive in order and none is outstanding when `main`
  completes; and **a failed write is ignored**, since the type says it cannot
  fail and a write nobody can see is nothing a program could act on. Without
  `process` — a browser — it writes to the console and drops one trailing
  newline, because the console adds its own.

**`accept/console-write`** holds it: writes with no newline of their own
joining into one line, an empty write, text outside ASCII and outside the
BMP, two lines in one write, `writeErr` between them not reaching standard
output, and a 70,000-character write followed at once by the end of `main`.
It is a `main`-shaped case with no `node` import, so it is also the case that
holds D255's claim that a task `main` needs no `node`.

**What moved onto it** is every program the harness generates for a fork
target — the `pure` and `task` runners, the spike's cross-check and
`cache.py`'s three — and the three `main` cases. The CLI's reports,
`gren-format-lib`'s test runner and `harness/wire-codec` still write through
`Stream`, and they move with §SO12.4's half, since each of them is also an
`Init` user.

## SO14 · Step 2, second half: capabilities are the application's, and `Init` is gone

Built 2026-09-16 (D258; compiler, compiler-common, gren-format-lib and node).

### SO14.1 · `@capability`

A value that mints a capability is declared under a bare attribute:

```gren
{-| Initialize the `FileSystem` subsystem, which gains you the permission to perform
file system operations.
-}
@capability
initialize : Task x Permission
initialize =
    Task.succeed Permission
```

**The rule** is `Nitpick.Capability`'s, run right after canonicalization: a
reference to a `@capability` declared in package *p* is allowed from a module of
*p* and from a module of the application being built, and refused from a module
of any other package — `CAPABILITY IN A DEPENDENCY`, at the reference, naming
the value, the package that wrote it and the package that declared it. The
application is told apart by the project type the build already has, threaded
into `Compile.compile` as one `Bool`, rather than by `author/project`, the name
an application's modules happen to carry: a local dependency could be named
that.

What the build had to carry, measured by what it touched:

| where | what |
|---|---|
| both parsers | the attribute, bare, followed by a fresh line and an **annotated** value — `@capability` without a type is a parse error in each (`CAPABILITY WITHOUT A TYPE`; "Expected a type annotation on the value under '@capability'") |
| `Src.Module`, `Can.Module` | the names, as a fourteenth and a thirteenth field |
| `Gren.Interface` | the exposed ones, as an eighth field in the binary interface, so an importer in another package can be refused without seeing the declaration |
| `Nitpick.Capability` | the walk: every `VarForeign`, operator and binop target in the module's definitions and instance methods, with its region |
| the formatter | the attribute row above the annotation, laid out as an extern with a Geng body is (`StExternSignature`), so `VerticalSpace` and the comment passes needed nothing new; `--check` passes on its own output and a stray space after the attribute is normalized |

The annotation requirement is the one choice the survey did not ask for. A
`@capability` is a package's published way to obtain one, so its type is what a
reader learns *what* from, and the formatter lays the attribute out on the
annotation's row group — an unannotated one would have been a second layout for
a declaration nobody should write.

**What is marked**: everything an `Init.Task` gated, and one thing it handed
out. `FileSystem.initialize`, `ChildProcess.initialize`,
`HttpClient.initialize` and `initializeForHost`, `HttpServer.initialize`,
`WebSocketServer.initialize` and `Terminal.initialize` were `Init.Task`s;
`Node.getEnvironment` is the `Environment` `init` was given and nobody else was.
`Node.getEnvironmentVariables`, `getPlatform` and `getCpuArchitecture` were
ordinary tasks in stock and stay so.

### SO14.2 · `Init` is gone

`Init` and `Internal.Init` are deleted from `node`. `defineProgram`'s and
`defineSimpleProgram`'s `init` is an ordinary `Task Never`, and `startProgram`,
`endSimpleProgram` and `endSimpleProgramWithCmd` are ordinary tasks, so a
`Program` main still runs — it is step 6's to remove. Every `Init` user in the
tree moved:

| user | what it is now |
|---|---|
| the CLI's `init` | an `Init.await`-shaped chain over ordinary tasks, with a three-line `await` |
| `harness/wire-codec`, `scripts/protobuf-survey/walk` | the same |
| four benchmarks | an unused `import Init` removed |
| the four `init`-shaped cases | `run : (String -> Task Never {}) -> Permission -> Task Never {}`, with `case.json`'s `permission` naming the module; the runner mints it, since the runner is the application. Stock's runner mints it in an `Init.Task`, so the case source is the same on both and `Cmd` no longer appears in the corpus outside `reject/main-bad-flags` |

`gren-format-lib`'s test runner and the standalone `gren-format` build against
the published `node`, not the fork's, and are untouched.

### SO14.3 · What checked it

- **`reject/capability-in-a-dependency`**: an application with no permission of
  its own and a local package, `geng-corpus/sneaky`, whose `listHome :
  Task FileSystem.Error {}` mints one. It needed a harness feature: a case may
  hold **packages** beside its source, and `run.py` gives it a project of its own
  with them as `local:` dependencies and `GENG_DEP_ERRORS` set, since a
  dependency's compile error is exactly what the case expects to see.
- the four `init` cases on all five fork targets, which mint in an application,
  and `node` itself, which refers to its own capabilities from `Node`'s
  programs — the two things the rule allows.
- **The goldens moved uniformly.** In all 99 linked programs the Task effect
  manager leaves (`managers 1` to `0`), `main program json` becomes `main task`,
  bindings fall by 29 to 38 (29,969 to 26,363 over the corpus, 12%), node's
  externs leave the pure programs (three fewer in 95), and 7 to 10 missing
  kernel rows go with `Platform.worker`'s and `Task`'s manager machinery. The
  only `Case.core` goldens that moved are the four `init` cases', whose source
  changed; no probe moved. Three cases and their links are new.

## SO15 · Step 4: subscriptions are listeners over a `Source`

Built 2026-09-16 (D71, D249, D260–D263; core and node).

All six subscription managers are gone: `node`'s five and `core`'s `Time`.
`FileSystem`, `HttpServer`, `Node`, `Terminal`, `WebSocketServer` and `Time`
are ordinary modules. Each subscription is now a task that installs a listener,
and the listener's events go into a `Source` the caller owns. Four kernel files
in `node` are deleted (`FileSystem.js`, `HttpServer.js`, `Terminal.js` and
`WebSocketServer.js`), and so is `core`'s `Time.js`. `Node.js` keeps only
`log`. `node`'s kernel goes from 9 files and 964 lines to 5 and 636, and
`core`'s from 8 files and 1,772 lines to 7 and 1,767. `Scheduler.js` grew by
D263. This step also took `HttpServer.Response`'s command manager from step 5
(D262), so four `effect module`s remain: `Random`, `Task`, `ChildProcess` and
`HttpClient`.

### SO15.1 · The shape

- **D260** — **a subscription becomes a listener.**
  `f : … -> (event -> msg) -> Sub msg` becomes
  `f : … -> Source msg -> (event -> msg) -> Task x Listener`, with the source
  immediately before the function that makes a `msg`. Each module has a handle
  type and one way to stop it, and stopping twice is not an error:

  | old | new | stop |
  |---|---|---|
  | `FileSystem.watch`, `watchRecursive` | `… -> Source msg -> (WatchEvent -> msg) -> Path -> Task Error Watcher` | `unwatch` |
  | `HttpServer.onRequest` | `Server -> Source msg -> (Request -> Response -> msg) -> Task x Listener` | `removeListener` |
  | `Terminal.onResize` | `Permission -> Source msg -> (Size -> msg) -> Task x Listener` | `removeListener` |
  | `WebSocketServer.onConnection`, `onClose` | `Server -> Source msg -> (Connection … -> msg) -> Task x Listener` | `removeListener` |
  | `Node.onSignalInterrupt`, `onSignalTerminate` | `Source msg -> msg -> Task x Listener` | `removeListener` |
  | `Node.onEmptyEventLoop` | deleted (D249) | |
  | `Time.every` | `Float -> Source msg -> (Posix -> msg) -> Task x Timer` | `cancel` |

  This is `ffi.md` F4's `onEvent`/`removeListener` sketch applied six times.
  Three things in it were decided in the building:

  - **A listener never closes the source.** The source belongs to the caller,
    and with fan-in another listener may still be delivering into it. §SO11.2's
    example closed the source when the watcher closed. No implementation does
    that now, and `Source`'s own module example, which called a `watch` with no
    `msg` function, now uses `Time.every` and cancels its timer.
  - **The `msg` function is a Geng function the implementation calls**, and the
    event reaches it as scalars and handles that Geng then builds into the
    event: a `WatchEvent` from a `Bool` and an array of zero or one names, a
    `Request` from five values, a `Posix` from an `Int64`. D254's rule applies
    to implementation files for the same reason it applies to emitted helpers:
    a file that names `Changed` or `TextMessage` is naming a constructor it has
    no way to reach. The kernel files named them through imports.
  - **The managers' diffing is gone**, not ported. A manager kept a set of
    subscriptions and a set of listener processes, and reconciled the two
    whenever `subscriptions` was called again. Once the program holds the
    listener handle, it removes the listener itself, so there is nothing left to
    reconcile. So `Process.spawn` and `Process.kill` no longer have a caller in
    `node` or in `Time`. D248 keeps them anyway.

- **D261** — **`FileSystem.watch` fails when there is nothing to watch.** The
  kernel caught `fs.watch`'s exception and ignored it, so a watch on a missing
  path delivered nothing and said nothing. The task now fails with the
  `FileSystem.Error` every other `FileSystem` task gives: the path and node's
  code. An error from a watcher that is already running closes it, because
  there is no longer a task that could fail. Before, that error was unhandled
  and crashed the program.

- **D262** — **`HttpServer.Response.send : Response -> Task x {}`, in this
  step rather than step 5.** A program with a task `main` that received a
  request would have had no way to answer it, since `send` was a `Cmd`. The
  task completes when node reports the response finished or unable to finish
  (`stream.finished`), so a client that has gone away does not leave it
  pending. `Response`'s type lives in an unexposed `Internal.Response`, because
  `HttpServer` has to build one from the node response its listener is given,
  and `HttpServer.Response` has it as an alias. `WebSocketServer`'s `Connection`
  got the same treatment. It had been `type Connection = Connection`, a
  constructor that never was the value, with the kernel's object crossing at a
  type variable. It is now `Connection Handle` in `Internal.Connection`, which
  §H16 had said would happen when the listener became a `Source`.
  `WebSocketServer.createServer` is handed `Message`'s two constructors,
  because a connection's stream of messages is created when the connection
  arrives, whether or not anything is listening yet.

### SO15.2 · What a listener does not do: keep the program alive

Node does not keep its event loop running for a signal listener. A program
whose only pending work is waiting for `SIGINT` does not receive it: the loop
empties, `beforeExit` fires and the process exits. Measured with a plain script
that installs a listener and signals itself: the handler never ran, and the
status was 0.

That exposed a hole in D257. A task `main` parked on `Source.next` with nothing
left that could wake it also ended with status 0, the same status a completed
`main` ends with. So D257's "exactly two ways" was three.

- **D263** — **a task `main` that can no longer complete is a failure.** When
  node's event loop empties while `main` is still running, `_Scheduler_runMain`
  writes
  `main cannot complete: it is waiting for an event that nothing still running can deliver`
  to standard error and ends the process with status 1, after output has been
  written through, just as a crash does. This is `ffi.md` F4's rule for the
  `os` runtime ("no event source can deliver", reported rather than hung),
  applied on JavaScript, where the symptom was a silent exit instead of a hang.
  A completed `main` never reaches it, because `process.exit` does not emit
  `beforeExit`. `accept/main-stalled-exit-status` holds it.

Nothing else needed to change. A timer, a watcher and a listening server each
keep the loop alive.

### SO15.3 · What checked it

- **`accept/time-every`**: three ticks in order and no earlier than the start;
  no tick later than the moment `cancel` completed, over 40 ms; two timers
  tagging into one reader; `cancel` twice.
- **`accept/node-filesystem-watch`** (`init`, `FileSystem`): a write delivered;
  a recursive watch seeing a file two directories down; nothing about a file
  written after `unwatch`; two watchers fanning in; `unwatch` twice; a missing
  path failing `ENOENT` at its name. No row prints an event's kind or count,
  since those belong to the operating system.
- **`accept/node-http-server`** (`init`, `HttpServer`): a `POST` delivered
  with its path, query, body and a header, then answered with a status, a
  header and a string body, which the client receives; a bytes body; and after
  `removeListener`, twice, a request that is never delivered while the client
  times out. The server takes the first free port from 39100, because the
  harness runs one case on five targets at once.
- **`accept/node-signals`**: each signal delivered, both fanning in, and
  `removeListener` removing exactly the listener it is given, counted with
  node's `listenerCount`. The case's `raise` keeps a timer open until the
  signal has been handled (§SO15.2).
- **`accept/main-stalled-exit-status`**: a line, then a wait on a source
  nothing emits into; status 1, with the message as the first line of standard
  error.
- **By hand**, because the harness has neither a terminal nor the `ws`
  package, as §H16.2 found: `Terminal.onResize` under `script`, with the size
  changed by `stty` after a second, delivered `101x41`; `removeListener` twice
  was fine; and on a pipe `initialize` answered `Nothing`. `WebSocketServer`, with node 22's
  `WebSocket` as the client, went through a connection and its id, a text
  message and a binary one read from the connection's stream, a close with a
  code, a send after the close failing through the Geng builder, the close
  event, and a second server failing with `EADDRINUSE`. Both programs gave the
  same output in a development build and under `--optimize`.
- **`geng-hs-spec` found the registered specializer gap in `node`.**
  `HttpServer.dictFromPairs` has an unannotated local `mapper` that calls
  `Dict.set`. It generalizes over `Dict.set`'s constraint and keeps its witness
  lambda, which `GENG_SPECIALIZE_STRICT` refuses. A pure program with the same
  eleven lines fails the same way. `HttpServer` used to reach it only from
  kernel code, and now reaches it from Geng. The local function has a
  monomorphic annotation. The specializer is untouched, and the open-items
  entry has the measurement.
- **The gates**, 8 of 8. `run.py` ran 888 case-runs: 769 pass, 33 diverge and
  86 skip. The five new cases pass on all five fork targets and are skipped on
  `stock-gren`. **No golden moved.** Before this step, no corpus program linked
  a subscription manager, and `init` programs that link `Node` did not link its
  manager either. `deps.sha256` moved for exactly the modules this step
  rewrote: `core`'s `Time`, and `node`'s `FileSystem`,
  `HttpServer`, `HttpServer.Response`, `Node`, `Terminal`, `WebSocketServer`
  and `WebSocketServer.Connection`, plus the two new `Internal` modules.
  `Source`'s hash did not move, since only its documentation changed. The
  five new cases added their own goldens. `wire.py`'s coverage and size reports
  now count 197 modules.

## SO16 · Step 5: command managers are tasks

Built 2026-09-16 (D264–D267; core, node, compiler-node and the CLI).

`Random`, `ChildProcess` and `HttpClient` are ordinary modules, so exactly one
`effect module` is left: `Task`. `node`'s `ChildProcess.js` and `HttpClient.js`
are deleted, leaving 3 kernel files and 295 lines in `node` (`FilePath` for
`Sqlite`, `Node`'s `log`, and `Sqlite`), down from 5 and 636. `core`'s kernel
is unchanged.

- **D264** — **`Task`'s manager, and `perform`, `attempt`, `execute` and
  `executeCmd`, stay until step 6.** §SO7 wrote that they "are deleted with
  `Cmd`", and `Cmd` is step 6's. They are the only way a `Program` main
  runs a task, and 29 source files in the tree still define or belong to a
  `Program`: the CLI's `Main.gren` (with `Terminal/Run.gren`, 37 uses between
  them), `compiler-node`'s integration tests, `harness/wire-codec`, the
  `main-program` probe, `reject/main-bad-flags`,
  `scripts/protobuf-survey/walk`, and 23 benchmark files. `compiler-node`'s
  `FileSystem.Lock` library performs tasks as commands too, with 10 uses. They stop being `Program`s when `Platform` goes, and
  these four functions go with them.

- **D265** — **`Random.generate : Generator a -> Task x a`, over
  `Random.seedFromEntropy : Task x Seed`**, the one `portable-core.md` P1
  names as `core`'s mandatory entropy effect. The manager held one seed, taken
  at start-up from the low 32 bits of the clock, and advanced it with every
  command. No manager is left to hold it, so every run of `generate` takes a
  fresh seed, and two runs are independent draws rather than steps of one
  sequence. A seed from the clock would have given two runs in the same
  millisecond the same value. The seed is two 32-bit words from
  `crypto.getRandomValues`, one for the state and one for the increment that
  selects the PCG sequence, forced odd as `independentSeed` forces it. To take
  many values from one sequence, a program takes one seed and `step`s it,
  which is what `Random.step`'s documentation already said.

- **D266** — **`ChildProcess.spawn : Permission -> String -> Array String ->
  SpawnOptions -> Task SpawnError Child`.** The command sent two messages, one
  when the process started and one when it exited. Each is a task now:
  `spawn` completes when node reports that the process started, and
  `waitForExit : Child -> Task x Int` answers the exit code, at once if the
  process has already exited, and the same code if asked twice. `streams :
  Child -> Maybe StreamIO` gives the streams of an `External` process, and
  `kill : Child -> Task x {}` replaces the `Process.Id` the old message
  handed out, whose kill function ended the child. `Connection` and
  `SpawnOptions` lose their `msg` parameter. Three behaviours changed:

  | | the kernel | now |
  |---|---|---|
  | a program that cannot start, with no shell (`ENOENT`, `EACCES`) | node's unhandled `error` event **crashed the program** | the task fails with `{ program, arguments, errorCode }` |
  | a spawn that throws synchronously | `onExit` with the `errno`, and no start message | the task fails the same way |
  | `NoShell` with arguments | joined into one program name, which is never found | passed separately, as `run` already passes them |

  The first and third are upstream defects. Neither was on `gren-lang/node`'s
  tracker, and they are written up in `docs/upstream/` for review
  (`node-childprocess-spawn-noshell-joins-arguments.md`,
  `node-childprocess-spawn-error-crashes.md`). The join came with upstream's
  6833e85, which silenced node 24's warning about passing arguments with
  `shell: true` by joining in every case, including no shell.

- **D267** — **`HttpClient`'s streaming API is deleted, not ported**: `stream`,
  `sendChunk`, `startReceive`, `abort`, `StreamRequest` and `StreamEvent`. The
  module's own documentation marked it deprecated ("will be removed in the next
  major version, prefer using the newer `withStreamBody` and `expectStream`"),
  and the replacement is `send`, which is already a task and already an
  extern. Nothing in the tree used it. D249 made the same call for
  `beforeExit`.

### SO16.1 · The CLI

The CLI starts its backend with `spawn`, so it had to follow, although it stays
a `Program` until step 6. `Compiler.Backend.run` in `compiler-node` is now a
task that answers the `Child`. The CLI's `startBackend` performs it and turns
the child into the two messages the old command sent: the streams to
`CompilerInitialized`, and `waitForExit` to `CompilerRan`. `Terminal.Run`
does the same for `geng run`, whose `RunStarted` message is gone. A backend
that cannot be started, which used to crash the front end with node's
unhandled `error`, is now a report:

```
-- CANNOT START THE COMPILER BACKEND -------------------------------------------

I could not start /…/notexec: EACCES
```

That was checked by hand with a `GENG_BIN` that is not executable, for
`geng make` and for `geng run` (`CANNOT START A PROCESS`), both ending with
status 1. So was `geng run` of a task `main` that sets its exit code to 7,
which the CLI now passes through as 7.

### SO16.2 · What checked it

- **`accept/node-childprocess-spawn`** (`init`, `ChildProcess`): writing to
  `cat` through its streams and reading it back, with exit 0; an `Ignored`
  exit code and its absent streams; waiting twice; `kill`, and killing again
  after the exit; a run duration ending a `sleep` with -1; a missing program
  without a shell failing `ENOENT`; and `echo` with two arguments without a
  shell. It passed on all five fork targets on its first run.
- **`accept/random-generate`**: 600 rolls of `generate`, all in range and all
  six faces present; two draws from two seeds differing; one seed from
  `seedFromEntropy` stepping the same way twice. The two independence rows
  are wrong by chance with a probability below 2^-30.
- A new harness feature, **`commands-as-tasks`**, gates both. Stock's
  `generate` and `spawn` are `Cmd`s, so no case source compiles on both.
- Every gate compiles through the CLI, and so through the new `spawn` and
  `Compiler.Backend.run`.
- **The gates**, 8 of 8. `run.py` ran 900 case-runs: 779 pass, 33 diverge and
  88 skip. **No golden moved**, `accept/random-is-the-documented-pcg`'s
  included, since no program in the corpus linked a command manager other than
  `Task`'s. `deps.sha256` moved for exactly `Random`, `ChildProcess` and
  `HttpClient`, and the two new cases added their own goldens.

## SO17 · Survey of step 6: `Platform`, `Cmd`, `Sub` and `effect module` leave

Surveyed 2026-09-16, against the tree at §SO16's checkpoint, before any of it is
built. §SO7 wrote step 6 in one line: "the modules, the syntax in
`compiler-common`'s parser, the formatter's handling and its 33 header fixtures,
and `Platform.js`". The survey found that line understates it in five ways, and
that it cannot be built in one checkpoint.

### SO17.1 · What is true today, measured

**The libraries.** `Platform` (131 lines), `Platform.Cmd` (91) and
`Platform.Sub` (92) are imported by exactly three modules: `Task`,
`Process` (only for `type alias Id = Platform.ProcessId`) and `Node`. `Task` is
the last `effect module`. Its lines 408–554 are the manager and the four
`Cmd` functions, and lines 1–406 survive unchanged. `Node.gren`'s programs are
lines 260–408 (`SimpleProgram`, `Program`, `defineProgram`, `startProgram`,
`defineSimpleProgram`, `endSimpleProgram`, `endSimpleProgramWithCmd`). **`Node.exit`
and `Node.exitWithCode` are `Cmd`s too** (421, 435), and they are how the CLI
ends in 10 places. The only exit a task has is `setExitCode`, which does not end
the program.

**`Platform.js` is not only the manager runtime** (739 lines):

| lines | what | fate |
|---|---|---|
| 12–116 | JSON at the host boundary, `jsonFromHost`/`jsonToHost` | **`Sqlite.js` uses them** (D204 left `Sqlite` unported) |
| 118–198 | `worker`, `initialize` (flags, task ports), `preload` | leaves |
| 200–433 | managers, routing, bags, dispatch | leaves |
| 435–697 | ports: outgoing, incoming, task | leaves if ports do |
| 699–739 | **`_Platform_export`**, which merges a program's exports into `scope.Gren` | **every emitted program calls it**, a task `main` included (§SO12.1) |

`Scheduler.js` loses `_Scheduler_receive`, its `RECEIVE` step, the `__mailbox`
field and `rawSend`/`send`, which exist only for managers. `Source` never used
them: its primitives are emitted over `binding` and `succeed`.

**The compiler, which §SO7 did not mention at all.** The pipeline is Src → Can →
Core → link → `Generate/CoreJS`:

| concern | where | about |
|---|---|---|
| managers | `Parse/Module` 331–404, `Canonicalize/Effects`, `Type/Constrain/Module` 110–204, `Core/AST` 327–359, `Core/Lower/Module` 512–612, `Core/Program` 385–422, wire codec, `CoreJS` 274–307, error text | ~700 lines, 100 of them tests |
| ports | `Parse/Declaration` 741–755, `Canonicalize/Effects` 66–132, `Core/Lower/Port.hs` (320), `Core/Refs`, `Core/Program`, `Pass/Case`, `Pass/Specialize`, wire codec, `CoreJS` 237–272, `Reporting/Error/Syntax` ~350 lines of error text, REPL's refusal | ~1,500 lines |
| mains | `Core/Lower/Module` 286–377, `Nitpick/Main`, `Reporting/Error/Main` (BAD FLAGS 92–138), `CoreJS` 329–344, `builder/Generate` 213–238 | `MainProgram` and its flags `Converter`, shared with ports |
| **default imports** | `Gren/Compiler/Imports.hs` 28–30 imports `Platform (Program)`, `Platform.Cmd as Cmd` and `Platform.Sub as Sub` into **every module**, the REPL's included | must leave with the modules |
| names | `ModuleName.platform`, `cmd`, `sub`; `Name.router`, `cmd`, `sub`, `program`; `Exit.hs` 2108, 2135 point the NO MAIN hint at `Platform#worker` | |
| schema | `v5.proto`: `Module.manager = 12`, `Module.ports = 13`, `Manager`, `ManagerKind`, `Port`, `PortFlow`, `PortTask`, `Converter` (shared with `Main.flags = 2`), `MAIN_KIND_PROGRAM = 2`; `packages/core-wire`'s generated `V5.gren` mirrors it | |
| tests | `ProgramSpec`: 5 manager, 6 port, 5 main examples, 2 port load-order; `WireSpec`: 3; three pass specs set the fields in record literals | |

**Ports are the same construct as managers** (`portable-core.md` P3:
`_Platform_outgoingPort` synthesizes an entry in `_Platform_effectManagers`), and
a port's type *is* a `Cmd` or a `Sub`. They cannot outlive `Cmd` and `Sub`
except as task ports.

**Task ports have been broken since step 1, and nothing noticed.**
`Canonicalize/Effects.hs` 105 still requires the port's dealiased type to be
`Platform.Task`, and §SO11.1 moved it to `Task.Internal`. Measured: `port askHost
: Json.Encode.Value -> Task Json.Decode.Value Json.Decode.Value` is refused as
BAD PORT, "Ports need to produce a command (Cmd), a subscription (Sub) or a
task". No corpus case has a port, and `bench/ports` builds against the published
`core`. It is moot if ports leave. If they stay, it is a one-line fix.

**The syntax.** `compiler-common`: the `Effects`, `Manager` and `Port` AST types
(~25 lines), `Parse/Module` ~100 lines, `Parse/Declaration`'s `portParser`,
`port` reserved (keep `where`, which classes use), and 34 matching lines in its
parser tests. `gren-format-lib`: `buildWhereBlock` (~97 lines),
`processPorts`/`processPortDecl` (~63), `StPort` in five passes, effect-header
special cases in six files, `Compare` and `Source/Json`. **Its fixtures are not
33 but 69 files: 48 with `effect module` (24 pairs) and 23 with ports**, all
listed by hand in `tests/src/Test/Formatter/Format.gren`, and one of them is in
the `Divergence` catalogue that `check-divergence-index.py` holds 1:1.

**The programs.** Eight kinds, and one order matters:

| program | shape today | size of the change |
|---|---|---|
| the CLI, `Main.gren` (1,035 lines) and `Terminal/Run.gren` | `defineProgram`; 9 `Msg`s; 20 `Task.perform RunCmd`; 3 self-rearming `RedirectTerminalIO` stream pumps | ~250 lines touched, ~100 fewer, and ~70 of those are a download path that is dead since D174 (`remotePath` is always `Nothing`) |
| `harness/wire-codec/Main.gren`, `scripts/protobuf-survey/walk` | `defineProgram` with `Cmd.none` | small |
| `harness/core-golden/probe/main-program` | `Platform.worker`; pins C19's flags decoder | its subject leaves |
| `reject/main-bad-flags` | `Platform.worker`'s flags | D251 already replaced it with `reject/main-error-type` |
| `reject/main-bad-type` | the recorded list says "String, Program, Task Never {}" | recording moves |
| 11 `bench/` projects on the vendored `core` | `defineSimpleProgram` through `Shapes.run` and alike | mechanical |
| `bench/effect-managers`, `flags`, `ports`, `deep-tail-recursion` | published `core` 7.4.2, already unbuildable by the fork (open-items) | the first three measure what leaves |
| `compiler-node`'s `FileSystem.Lock` and its integration tests | a TEA sub-component: `Cmd`s used for sequencing, retries and a 1 s heartbeat that keeps a lock under its 5 s staleness | the one library API that has to be redesigned (§SO17.3) |

`run.py`'s `RUNNERS`, `cache.py`, `spike.py` and `proto.py` already generate
task mains. `STOCK_RUNNERS` are compiled only by stock and stay.

**The CLI builds itself.** `build_front_end.sh` has the old `app` build the new
`Main`, and then the new `app` must build itself byte-identically (§G49.10). So
the CLI must be a task `main` **while `Platform` still exists**. Otherwise the
first build after `Platform` is deleted is an old `Program`-shaped front end
compiling a tree it cannot link against.

**What is not built against the fork, and already does not build.**
`core/tests`, `core/integration_tests`, `node/tests`, `node/integration-tests/*`
(9 programs), `compiler-common/tests`, `compiler-node/tests` and
`compiler-node/integration-tests` are upstream's own runners. Several are on
published `test-runner-node`, which is a `Program`, and no gate runs any of
them. `compiler-node/integration-tests` builds with stock against published
`node` 6.1.0, whose `spawn` step 5 already made incompatible with
`Compiler.Backend`.

### SO17.2 · Step 6 is three checkpoints, and the order is forced

| | checkpoint | depends on |
|---|---|---|
| **6a** | **Every program in the tree is a task `main`** while `Platform` exists: `Node.exit` and `exitWithCode` as tasks; the CLI; `wire-codec`; `walk`; the vendored-`core` benchmarks; `FileSystem.Lock` as tasks | nothing |
| **6b** | **The mechanism leaves.** `Platform`, `Cmd`, `Sub`; `Task`'s manager and `perform`/`attempt`/`execute`/`executeCmd`; `Node`'s program API; the default imports; `MainProgram` and its flags; managers and ports through the compiler, the Core AST, the passes, the wire codec and `CoreJS`; `Platform.js` down to `export` and the JSON pair; `Scheduler.js`'s mailbox; the schema and `V5.gren`; `ProgramSpec` and `WireSpec`; `wire.py`'s three malformed cases about programs and managers; `reject/main-bad-flags` (D251); the probe | 6a, because of the bootstrap |
| **6c** | **The syntax leaves.** `effect module` and `port module` in both parsers, `compiler-common`'s AST and tests, `gren-format-lib` and its 69 fixtures, the reserved word | 6b, since a parser that refuses the header has nothing left to hand it |

6a is the one that changes behaviour a user sees. 6b is the one that moves
goldens: `Platform` leaves every link, and bindings will fall again. 6c is the
widest, three repositories, and moves no golden.

### SO17.3 · How 6a's two hard programs come out

**The CLI** becomes a task chain with no model. `init` is already one.
`parseUserArgs` answers `Task Never {}` instead of `Cmd Msg`, and each branch's
closing `Task.perform RunCmd` goes. Talking to the backend is the one part with
concurrency in it. The old program ran three stream pumps as re-arming commands
and exited the moment `CompilerRan` arrived, **which already raced the pumps**:
the backend's last output could still be unread when the exit landed. As tasks,
the two output pumps and `waitForExit` run under `Task.concurrent`, since each
of them ends, and then the code is the exit status. The stdin pump never ends,
so it is raced against that group with `Task.race`, whose loser is cancelled
(D109). The race was a latent bug in the old front end, and this shape removes
it.

**`FileSystem.Lock`** becomes `withLock : Permission -> Path -> Task e a ->
Task (LockError e) a`. The heartbeat is the reason it was a TEA component, and
it is exactly what `Task.race` is for: the body races a loop that touches the
lock every second and never ends, the body's answer wins, the loop is
cancelled, and `Task.finally` removes the lock however the body ended. That is
the structured shape D56 asks for, and it closes a hole in the old one: its
integration test binds `LockAquired`'s heartbeat command and never runs it.

### SO17.4 · The questions

1. **Does TEA survive on `node` as a library?** `portable-core.md` P8's table
   says node's TEA is "available via the node package's `defineProgram`", and
   P3 says TEA "is demoted from language to library". **The census does not
   support the premise.** The one TEA program in the tree is the CLI, which
   §SO1.4 found is a task program in costume. Nothing else uses
   `defineProgram` for its architecture, and without `Cmd` a library TEA needs
   a command type of its own, which is a design with no customer to check it
   against. *Leaning: delete `Node.defineProgram` and `defineSimpleProgram` in
   6b, and register TEA-as-a-library with the browser package, where the
   architecture is the point* (`state-of-geng.md` §5.3's `Browser.sandbox`
   sketch). This is the one question the survey cannot answer by measuring.
2. **Do ports leave with managers?** A port's type is a `Cmd` or a `Sub`, and
   the runtime is the manager runtime. *Leaning: yes, all three flows, in 6b
   (semantics) and 6c (syntax).* `@extern` plus `Source` is the replacement, as
   `state-of-geng.md` §2.6 already lists ports among what leaves. Task ports
   are the only flow that could survive as types, and they have been unusable
   since step 1 without anyone noticing.
3. **Do `main : String` and `main : Html` leave too?** D72 says a `main` is
   `Task Never {}` on every executing runtime. `MainString` needs only
   `_Node_log`, and `MainHtml` needs a `VirtualDom` kernel that no package in the
   tree has. *Leaning: both leave in 6b.* No accept case or runner uses either.
   The 29 reject cases that declare `main : String` are refused for something
   else first, so their recordings should not move, and 6b measures that.
   `reject/main-bad-type`'s list becomes "Task Never {}".
4. **Does the schema bump to version 6?** Removing `Module.manager`,
   `Module.ports`, `Main.flags` and three `MainKind` values is not
   append-only. *Leaning: no.* Delete them and mark the tags and enum values
   `reserved`, as `m1a-wire.md` §B10 says of a deleted tag, and stay at
   version 5. The only readers and writers are this tree's. The one place a
   `.corepb` might outlive a compiler build is the artifact cache, and whether
   its key covers the schema is not measured here: 6b checks it before it
   relies on it.
5. **Where do `_Platform_export` and the JSON pair go?** *Leaning: `Platform.js`
   is pruned to them and keeps its name until the splicer goes (§H18).* A
   rename would move every golden's kernel row, and the compiler's name for
   `export`, for nothing a reader gains.
6. **What happens to upstream's own test runners?** *Leaning: nothing in step 6.*
   They are not gated and several already cannot build. Register them as one
   open item, to be answered when the packages are extracted (D174 step 2).
7. **Which benchmarks go?** *Leaning: delete `bench/effect-managers`,
   `bench/flags` and `bench/ports`,* whose subjects (C18, C19 and the manager
   lowering) leave. Port the 11 vendored-`core` projects to task mains in 6a.
   Leave `deep-tail-recursion` as registered.

Questions 2 to 7 follow from decisions already taken, and are written as
leanings to be objected to. Question 1 reopens a line of P8's table.

### SO17.5 · Corpus obligations for step 6

- No new accept case is needed to prove a deletion. `reject/main-bad-type` and
  `reject/main-error-type` hold what `main` may be.
- **`reject/effect-module-header` and `reject/port-module-header`**, in 6c:
  what the parser says to a Gren program that still declares one. The message
  should name what replaces it (`@extern` with `Source`), as `BAD MAIN TYPE`
  names `Task.onError`.
- **`reject/platform-worker`**, in 6b: `import Platform` fails as an unknown
  module. The default imports are the change a user sees first, and nothing
  holds it.

## SO18 · Step 6a: every program is a task `main`

Built 2026-09-16 (D268–D270; node, compiler-node, the CLI, the harness, a
survey script and the benchmarks).

§SO17.4's questions were still unanswered, and 6a does not need their answers.
Q1 asks whether `defineProgram` is deleted, which is 6b's work; 6a only stops
using it. Q2 to Q5 are about what 6b and 6c delete. Q7's leaning, to port the
vendored-`core` benchmarks in 6a, is what was done. Q6's leaning, to leave
upstream's test runners alone, holds with one exception, `compiler-node`'s
integration tests, which exist to test `FileSystem.Lock`. D270 changes `Lock`'s
API, and they come with it.

`Platform`, `Cmd` and `Sub` are untouched, and so are `Task`'s manager and
`perform`, `attempt`, `execute` and `executeCmd`. Nothing in the tree that the
fork builds calls them any more.

- **D268** — **`Node.exit : Task x a` and `Node.exitWithCode : Int -> Task x
  a`.** They were `Cmd`s, and the CLI ended through them in ten places. The
  task never completes. Like a `main` that completes (§SO12, D257), it writes
  standard output and standard error through before the process ends, because
  `process.exit` drops what is still queued for a pipe. Anything else still
  running is abandoned, as it was. The documentation now points a program that
  has only a status to set to `setExitCode`, followed by letting `main`
  complete, and that is what every program in this step does. Nothing in the
  tree calls `exit` or `exitWithCode` now.

- **D269** — **The CLI is `main = Node.getEnvironment |> Task.andThen start
  |> Task.andThen Node.setExitCode`.** Each command is a task that answers the
  exit status, and a failure is reported and answers 1. There is no model and
  no message. `Main.gren` falls from 1,035 lines to 842. Three things went with
  the `Program`:

  - **Its nine messages.** Five only carried the next command (`RunCmd`,
    `CompilerInitialized`, `CompilerRan`, `CompiledForRun`, `RunExited`). One
    re-armed a stream copy per chunk (`RedirectTerminalIO`). Three belonged to
    the download path. `Terminal.Run`'s `make` answers a `Compiling` record
    (the started backend, its command and the output path), and `run` answers
    the program's exit status, so their callbacks are gone.
  - **The download path**, about 70 lines, dead since D174: the backend path
    always came with `remotePath = Nothing`. The CLI no longer takes an
    `HttpClient` permission. `Compiler.Backend.download` and `downloadUrl`
    stay in `compiler-node`, unused, for D174 step 2 to delete with the rest of
    stock's release handling.
  - **The race §SO17.3 described.** Talking to the backend is
    `talkToBackend`. It copies the backend's standard output and error to
    ours, and runs those two copies concurrently with `waitForExit`, since
    each of the three ends. Our standard input is copied to the backend's for
    as long as the backend runs. That copy ends only when our input closes,
    which at a terminal it never does, so it races the backend's exit, and the
    loser is cancelled (D109). The status is answered once all three have
    ended. The old program exited on the exit message, whatever the copies
    had still to deliver. **This was not measured to lose output:** piping
    `geng make Main --output=/dev/stdout` (2,106,711 bytes) through the old
    front end and the new one, 8 times each, five of them straight into `wc`
    and three into a reader that sleeps 2 s first, gave every byte every
    time. So the new shape
    does not depend on an ordering the old one got right by luck, but no
    output that used to be lost now arrives.

- **D270** — **`FileSystem.Lock.withLock : FileSystem.Permission -> Maybe
  RetryOptions -> Path -> Task e a -> Task (Error e) a`**, and `Model`, `Msg`,
  `UpdateResult`, `init`, `update`, `aquire`, `release` and `getLocks` are
  deleted. `Error e` is `AlreadyLocked Path`, `UnexpectedError { path, error }`
  or `TaskFailed e`. `withLock` is a `bracket`. Taking the lock is the acquire,
  removing it is the release, and the body races the task against a heartbeat
  that touches the lock every second and never completes, so the heartbeat is
  cancelled when the task ends, and a heartbeat that fails ends the task. The
  heartbeat was why `Lock` was a TEA component, and the old integration test
  bound `LockAquired`'s heartbeat command and never ran it. The module falls
  from 225 lines to 157.

  One handler was wrong in stock, and `withLock` does not copy it. When the
  lock directory exists, `Lock` reads its metadata to see whether it is stale.
  If the holder removes it in between, `metadata` fails with `ENOENT`, and the
  handler that meant to retry tested for `EEXIST` instead, so the attempt ended
  as `UnexpectedError`. Against stock, with another process creating and
  removing the lock in a loop, that was 929 and 1,235 of 2,000 attempts on two
  runs, and none with the test corrected. It is written up as
  `docs/upstream/compiler-node-lock-released-during-metadata-is-an-error.md`,
  filed as `compiler-node#14`.

  `compiler-node/integration-tests` is a task `main` now, and its `gren.json`
  takes `core`, `node` and `compiler-common` as `local:` paths into `vendor/`,
  where it took published `core` 7.4.0 and `node` 6.1.0, which no longer build
  with `compiler-node`. The `Makefile` builds it with `geng`.

### SO18.1 · The other programs

| program | change |
|---|---|
| `harness/wire-codec` | `main` is a task, and its usage error and read failures are written to stderr as before, which `wire.py` fails on |
| `scripts/protobuf-survey/walk` | `main` is a task. Built and run over three dumped modules. `app` and `app-fixed`, the bundles §Q4 measured, are not rebuilt |
| 32 benchmark programs in 12 projects on the vendored `core` | `Node.defineSimpleProgram` and `endSimpleProgram` become `Node.getEnvironment \|> Task.andThen`, by a script that moved no other line. `append` and `equality`, 7 of the 32, **had not built since D145** (`m1b-classes.md` §I12) moved `modBy` from `Math` into `Integral`. They call `modBy` now |

These are still `Program`s, and 6a leaves them:

| program | why |
|---|---|
| `reject/main-bad-flags`, `harness/core-golden/probe/main-program` | what they hold leaves in 6b (D251) |
| `bench/effect-managers`, `flags`, `ports`, `deep-tail-recursion` | published `core` 7.4.2, which the fork cannot build. §SO17.4 Q7 |
| `bench/json`, `json/depth`, `json/suite` | `core` worktrees at 997af27 (`bench/json/README.md`), from before `Node.getEnvironment`. They measure that `core`, and after 6b the fork cannot build them either |
| `core/integration_tests`, `node/integration-tests/*` | upstream's runners, on published packages. §SO17.4 Q6 |
| `gilramir/gren-format`, its tests, `gren-format-lib/tests` | built by stock Gren against published `core` 7.4.2, like upstream's runners |

`WebSocketServer`'s documentation still shows `Task.attempt` in two examples,
among the stale documents §SO17 left to 6b.

### SO18.2 · What checked it

- **The bootstrap.** The old `app` built the new `Main`, and the new `app`
  built itself byte for byte (`build_front_end.sh`).
- **The CLI by hand.** A missing backend, an unknown command and `--version`
  exit 1, 1 and 0. `geng run` of a task `main` that writes a line and sets
  status 7 prints the line and exits 7, and a compile error exits 1. `geng
  repl` answers `1 + 1` and `"a" ++ "b"` under a pty, with colour. `:exit`
  ends it after about 1.4 s, through a pipe and under a pty, while its
  standard input is held open for 8 s. The old front end also took about
  1.4 s.
- **`FileSystem.Lock`.** The integration tests, built by the fork and run with
  `node --test`, pass 10 of 10. That includes a new test that holds a lock for
  7 s and has a second process try it at 6 s. Past the 5 s staleness limit
  that test needs the heartbeat, and with the heartbeat disabled it fails.
- **All 32 benchmark programs** build: `protobuf-decode` with the round
  counts `run.sh` substitutes, and `Edges` in a project set up as
  `bench/arrays/README.md` sets one up. Eight of them were run.
- **The gates**, 8 of 8. `run.py` ran 900 case-runs, 779 pass, 33 diverge and
  88 skip, the same as §SO16. `deps.sha256` moved for exactly
  `gren-lang-node.Node`, and no golden moved. `harness/wire/SIZES.txt` fell
  by 110 encoded bytes and `COVERAGE.txt` by two `global` nodes and one `app`,
  which is `Node`'s two exits. The first run caught
  `wire-codec` shadowing a name after its conversion.

## SO19 · Step 6b: `Platform`, `Cmd` and `Sub` leave

Built 2026-09-16 (D271–D278; `core`, `node`, the compiler, the schema, the Geng
reader and the harness).

Gilbert answered §SO17.4 in session the same day, and took all seven leanings,
the first included. They are D271 to D277. D278 was taken in the building.

### SO19.1 · The decisions

- **D271** (Q1) — **Node keeps no TEA.** `Node.defineProgram`,
  `defineSimpleProgram`, `startProgram`, `endSimpleProgram`,
  `endSimpleProgramWithCmd` and the `Program`, `SimpleProgram` and
  `ProgramConfiguration` types are deleted. `portable-core.md` P3 and P8's
  table are amended to say so. TEA as a library is registered with the browser
  package (`open-items.md`), where the architecture is the point and a command
  type of its own can be checked against real programs.
- **D272** (Q2) — **Ports leave, all three flows.** Until 6c removes the
  syntax, the parser still takes `port module` and `effect module`, and the
  canonicalizer refuses them. A `port` gets a report titled `PORT`, and an
  `effect module` one titled `EFFECT MODULE`, and each names `@extern` and
  `Source` as the replacement. The refusal runs before anything else in the
  module is resolved, so it is the first thing said. Measured once with two
  throwaway cases (6c adds the real ones): a `port` in a user's module gets
  `PORT` as written. An `effect module` outside the `gren-lang` organization
  never reaches the canonicalizer, since the parser already refuses it as
  `INVALID EFFECT MODULE`, so `EFFECT MODULE` is said only to `core` and
  `node`. The task-port breakage §SO17.1 found is moot.
- **D273** (Q3) — **A task is the only `main`.** *(Amended by D1092,
  `browser.md` §BR7: `Task Never {}` is a `main` on `browser` too.)* `Core.Main` has one
  constructor, `MainTask`, and it stays a type rather than a flag, because the
  schema's enum is where a later kind would go. `main : String`,
  `main : Html msg` and `Platform.Program` are `BAD MAIN TYPE` like any other
  type, and the report lists `Task Never {}` alone (none on `browser`).
  `BAD FLAGS` is deleted, and so is `node`'s `Node.js` kernel, whose only
  function was `_Node_log` for `main : String`. `core`'s crash codes 2 to 4
  (bad flags and the two port crashes) and their `hints/` pages go too. The
  NO MAIN reports' examples, which imported `Html` and pointed at
  `Platform#worker`, show a `Console.write` task instead.
- **D274** (Q4) — **The schema stays version 5.** `Module.manager` (12),
  `Module.ports` (13) and `Main.flags` (2) are `reserved`, and so are
  `MAIN_KIND_HTML` and `MAIN_KIND_PROGRAM`. The `Manager`, `ManagerKind`,
  `Port`, `PortFlow`, `PortTask` and `Converter` messages are deleted.
  `MAIN_KIND_STRING` was 0, and proto3 does not allow an enum's zero to be
  reserved, so it is renamed `MAIN_KIND_UNSPECIFIED` and both readers refuse
  it. The Haskell reader names a reserved field when it finds one (`field 12
  (manager) was deleted from the schema and is reserved`). Otherwise the tag,
  which is below `main`'s, would be reported as out of order.
  **The premise was checked before relying on it:** `Directories.artifactKey`
  is a fingerprint of the backend executable's path, size and modification
  time, so every build of the fork has a cache directory of its own. No
  `.corepb` written before this step can be read by a compiler built after it.
- **D275** (Q5) — **`Platform.js` keeps its name and two things:** JSON at the
  host boundary, which `Sqlite.js` uses, and `_Platform_export`. It falls from
  739 lines to 159. **Found in the building:** the builder finds a kernel file
  only through an `import`, and the module that imported `Gren.Kernel.Platform`
  was `Platform.gren`. The first bootstrap therefore produced an `app` that
  failed at load with `_Platform_export is not defined`, and
  `build_front_end.sh`'s self-check refused it, which is what the check is for.
  `Scheduler.js`'s header now imports `Platform`, since `_Scheduler_runMain` is
  the entry every program goes through.
- **D276** (Q6) — **Upstream's own test runners are untouched,** and are one
  open item, to be answered when the packages are extracted (D174 step 2).
- **D277** (Q7) — **`bench/effect-managers`, `bench/flags` and `bench/ports`
  are deleted**, since what they measured is gone. `bench/deep-tail-recursion`
  stays as registered. `harness/core-golden/probe/main-program`, which pinned
  C19's flags decoder, and `reject/main-bad-flags` (D251) go too.
- **D278** — **`import Platform`, `Platform.Cmd` or `Platform.Sub` gets its own
  report, `MODULE REMOVED`.** It says what the three modules were and shows a
  task `main`. The first run of `reject/platform-worker` answered with stock's
  `MODULE NOT FOUND` and a typo list: `Random`, `Warm`, `Extern`, `Float32`.
  `Warm` is the harness workspace's own module, so the recording would have
  depended on the workspace, and none of the four names helps a program ported
  from Gren, which is who meets this first.

### SO19.2 · What left

| where | what | lines |
|---|---|---|
| `core` | `Platform`, `Platform.Cmd`, `Platform.Sub`; `Task`'s manager and `perform`, `attempt`, `execute`, `executeCmd` (`Task` is a plain module); `Scheduler.js`'s mailbox (`_Scheduler_receive`, the `RECEIVE` step, `__mailbox`, `rawSend`, `send`); `Platform.js` from 739 to 159; hints 2 to 4 | 15 files, −1,168 +36; kernel 1,767 → 1,149 |
| `node` | the program API (D271); `Gren/Kernel/Node.js`; stale examples in the README and `WebSocketServer` | 6 files, −236 +26; kernel 295 → 283 |
| compiler | `Can.Effects`, `Port`, `Manager`, `ExportPort`; effect constraints in `Type.Constrain.Module`; `Core.Manager`, `Port`, `PortFlow`, `Converter`; `Core.Lower.Port` (320 lines); managers and ports in the linker, the three passes, `Core.Pretty`, both wire directions and `CoreJS`; `MainString`, `MainHtml`, `MainProgram`; the default imports of `Platform`, `Cmd` and `Sub`; the port and effect errors | 33 files, −2,153 +277 |
| tests | `ProgramSpec`'s manager (5), port (6) and flags (3) examples; `WireSpec`'s manager and port round-trips | 376 examples pass |

`Process.Id` was an alias of `Platform.ProcessId`, and is now an opaque type
declared in `Process` itself. `Task.Internal`'s documentation says why the type
stays where §SO11 put it.

The two load-order examples in `ProgramSpec` were about ports, and they state
`compiler#387` as a property. They are not deleted but moved to an
argument-less `Task` extern, which is the same shape of problem: its wrapper is
built out of the scheduler when it is emitted.

The linker's summary loses its `managers` and `ports` lines. A link golden
lists its program's mains, kernels, externs and missing names, and nothing else
could be in the two lines any more.

### SO19.3 · Programs link less than half of what they did

**Every program was linking `Json.Decode`.** `Platform.js` imported it to
decode a `Program`'s flags, so the decoder and its error printer were reached
from `_Platform_export`, which every program calls, including a task `main`
that has no flags. Over the 109 link goldens, reachable bindings fall from
28,841 to 15,350 (−46.8%). `accept/console-write` falls from 219 to 53, and
loses `Basics`' kernel, a recursive group and 35 record fields. No Core golden
moved, since what a module lowers to did not change. `deps.sha256` moved for
exactly `Platform`, `Platform.Cmd` and `Platform.Sub` (gone), `Process`, `Task`
and `Node`.

### SO19.4 · The corpus and the readers

- **`reject/platform-worker`**, new, is a `Platform.worker` program. It is
  recorded for `geng-hs` and needs a new feature, `no-platform`, which stock does
  not have.
- **`reject/main-bad-type`**'s recording lists `Task Never {}` alone.
- **`reject/extern-no-implementation`** declared `main : String`, and now got
  `BAD MAIN TYPE` in place of the link error it records. §SO17.4 Q3 expected
  the 29 reject cases with `main : String` to be refused for something else
  first. That held for 28. This one is refused at link time, after `main` is
  checked, and its `main` is now `Console.write uses.hash`. Its recording did
  not move.
- **`wire.py`'s `out-of-order` file** held an empty `Main`, which is kind 0 and
  is now refused before the misplaced field is reached. It holds a task `Main`,
  and the Geng reader's offset for it moves from 13 to 15.
- **`wire.py`'s malformed files.** `program-without-flags`,
  `flags-without-program` and `manager-map-for-wrong-kind` tested rules that
  are gone, and four files replace them. `main-kind-reserved` (kind 2) and
  `main-kind-unspecified` (kind 0) test the two ways a kind can be wrong. The
  first was written as a Core-layer refusal on the theory that a protobuf enum
  is open, and the gate said otherwise: C10's profile refuses a value the
  schema does not name (`UnrecognizedEnum 2`), so both schema codecs refuse
  it. Only kind 0, which the schema must name, is the Core layer's alone. `manager-field-reserved` and `main-flags-reserved`
  are refused by both schema codecs as unknown fields, and by the Haskell reader
  by name.
- **`Geng.Core.Wire`**, the Geng reader, loses `ProgramWithoutFlags`,
  `FlagsWithoutProgram` and `MapNotForKind`, and gains `NoSuchMainKind`.
  `Geng.Core.V5` is regenerated by `geng protobuf`, 433 lines shorter.

### SO19.5 · What checked it

- **The Haskell tests**, 376 examples, 0 failures.
- **The bootstrap.** The old `app` built the new `Main` against a `core` with no
  `Platform`, and the second attempt's `app` built itself byte for byte (the
  first is D275's).
- **The upstream drift check** (`scripts/upstream-drift.sh`) listed nothing
  undecided in `core`, `node` or the compiler.
- **The gates**, 8 of 8. The first run passed 6 and failed `wire` and `run`
  on the three findings in §SO19.4. After the fixes, `run.py` ran 900
  case-runs: 778 pass, 33 diverge and 89 skip. That is one pass fewer and one
  skip more than §SO18, which is `main-bad-flags` (six passing runs) swapped for
  `platform-worker` (five passing runs and stock's skip). `core-golden.py`
  checks 112 items, and every link summary moved as §SO19.3 says, while no
  module's Core moved. `wire.py` reads 196 distinct modules where it read 199
  (the three `Platform` modules), and `SIZES.txt` falls by 9,778 encoded
  bytes. `repl.py`, `fmt.py`, `cache.py` (112 checked), `spike.py` and
  `proto.py` (31 checked, `V5.gren` included) pass unchanged.

What is left to step 6 is 6c, the syntax: `effect module` and `port` in both
parsers, `compiler-common`'s AST, `gren-format-lib` and its 69 fixtures, and
the reserved word. 6c also moves D272's two refusals into the parser.

## SO20 · Step 6c: the effect and port syntax leaves

Built 2026-09-16 (D279, D280): the Haskell parser, `compiler-common`'s parser
and AST, and `gren-format-lib` with its fixtures, documents and test tooling.

### SO20.1 · The decisions

- **D279** — **`port` is not a reserved word.** §SO17.1 listed "the reserved
  word" among what leaves, and `syntax.md` S3 is the reason: Geng keeps no
  reserved word nothing uses, since every one is "a permanent small tax on
  identifiers". This one was being paid: `node`'s `HttpServer` and
  `WebSocketServer` take `{ host, port_ }`. D117 made `class` and `instance`
  contextual for the same reason. `where` stays reserved, because classes use
  it. `port` is now a value, an argument, a `let` binding, a record field and a
  record pattern in both parsers, and `accept/port-is-a-name` holds all five,
  behind a new feature, `port-not-reserved`, which stock lacks. Renaming
  `node`'s `port_` fields is an API change and is registered rather than made
  here.
- **D280** — **`port module` and `effect module` are refused where the header
  begins, by both parsers.** The Haskell parser looks ahead without consuming:
  a first word `port` or `effect`, whitespace, then `module`. Because neither
  word is reserved, a file with no header whose first declaration is a value
  named `port` still parses. The reports are titled `PORT MODULE` and
  `EFFECT MODULE`. They span the two words and say what replaces the construct,
  as D272's canonicalizer refusals did. Those refusals, and
  `Canonicalize.Effects`, are deleted, because nothing after the parser can
  meet either construct any more. `compiler-common`'s parser gives the same
  refusal as `RemovedModuleHeader`. An `effect module` outside the `gren-lang`
  organization had its own refusal in the parser (`INVALID EFFECT MODULE`),
  and that is gone too: the new one is said to every package, `core` included.

### SO20.2 · What left

| where | what | size |
|---|---|---|
| the compiler | `Src.Effects`, `Port`, `Manager` and the five header comment records; the `port module` and `effect module` header parsers and the manager's `where { … }` parser; the `port` declaration parser; `Keyword.port_`, `effect_`, `command_`, `subscription_` and the `k7` they needed; `port` in the reserved words; the syntax errors for all of it (`UNEXPECTED PORTS`, `NO PORTS`, the two package refusals, `INVALID EFFECT MODULE`, the port-declaration errors and their 170-line report, `TC_Port`); `Canonicalize.Effects`; the REPL's port refusal | 17 files, −779 +169 |
| `compiler-common` | the AST's `Port`, `Effects`, `Manager` and `Module.effects`; the header parsers and `port` declarations; `port` in the reserved words. Its tests (which do not build in this checkout) are updated to the refusal | 6 files, −362 +52 |
| `gren-format-lib` | `processPorts`, `buildWhereBlock`, `moduleLineClosesBelow`, `StPort` in five passes; the comment-placement branches that only an effect header reached (`moduleWhereCloseRow`, `hoistedTailRole`, `pastSynthesizedExposing`); `Compare` and the JSON dump; 30 fixture pairs; documents; test tooling | 101 files, −3,340 +191 |

The new Haskell parser examples are `Parse.ModuleHeaderSpec`'s seven: both
headers refused at their first word, including across a line break, and `port`
as an exposed value, a headerless file's first declaration, and a record field,
with `ports` and `effects` not taken for headers. There are 383 examples.

**The formatter's removals were checked as behaviour-preserving before they
were made.** Each branch deleted from the comment placement was reached only
through a node an effect header produced: a position-less
`SynthesizedText "exposing"`, or a `ListCurly` under the module line. With no
such node left, each branch is dead rather than changed, and `fmt.py`, which
formats the whole corpus and `core`, is the gate that says so.

### SO20.3 · The fixtures

§SO17.1 counted 69 fixture files. They are 35 fixtures. 30 existed only for the
removed syntax, and they are deleted with their `Format.gren` entries. One of
them opened its test list, so the next entry takes its `[`. The other five also
test something else, and they lose only their ports:

| fixture | change |
|---|---|
| `TrickyComments` | the effect header becomes `module`, and its "Bug B" note says why the bug is gone |
| `SignatureArrowCommentKeepsRow` | the `port` case of the arrow-comment rule goes. A type alias and a nested arrow still hold it |
| `ForcedDeclBlankLines` | the trailing `port` declaration goes, and so does `port module` in the expected file, which the deleted keyword rule had added |
| `KitchenSink` | two `port` declarations, their exposing entries and their `@docs` line |
| `MultilineBlockComments` | the `port` declaration that held comments 45 and 46 |

**`gren-format-lib`'s suite does not build in this checkout** (`open-items.md`),
so each edited fixture was checked with the rebuilt `geng fmt`. Its `.dirty`
file formats to exactly its `.formatted` file, and formatting that output
changes nothing. For `KitchenSink` and `MultilineBlockComments`, the expected
files are the formatter's output. The only difference from the old ones was the
removed port lines and the dropped `port` keyword. Nothing else in that suite
was run.

**Divergence #8** (a `--` inside an effect module's `where { … }` block) is
retired without renumbering. Its anchor and fixture go, so
`check-divergence-index.py` still finds the catalogue and the fixtures 1:1
(34 of each), and a stub keeps the number from being reused. The documents lose
the "Ports" and effect-header sections of `formatterRules.md` and
`knownLimitations.md`, and every passage describing a deleted branch.

**The test tooling** generates no removed syntax. `gen-random.py` gives every
module a plain `module` header, and its port slice makes a custom type, so a
seed now generates a different program than it did. `matrix-syntax.py` loses
its `portArg` and `portResult` contexts and their 1,094 baseline entries.
`fuzz-idempotency.py` and `fuzz-project.py` stop reading `effects` and the
`port module` spelling. 3,000 generated seeds contain no `port module`,
`effect module`, `where {` or `port` declaration. `comment-review.jsonl`, a log
of past review verdicts, keeps its entries for the removed cells, which no
longer match anything.

`gilramir/gren-format`, the command-line application, still names
`Src.Effects`. It builds against published `compiler-common` 3.0.0, as
upstream's runners build against published packages, so it is D276's.

### SO20.4 · The corpus

- **`reject/port-module-header`** and **`reject/effect-module-header`** are
  §SO17.5's two cases. They are recorded for `geng-hs` and marked `parses:
  false`, so `fmt.py` holds `compiler-common`'s parser to refusing them too.
  Stock compiles the first, so it needs `no-platform`. Stock refuses the second
  for its own reason and passes it.
- **`accept/port-is-a-name`** is D279's. `port` as a top-level value lives in a
  second module, `Server`, because `Case` binds `port` as an argument and in a
  `let`, and a local name may not shadow a top-level one.

### SO20.5 · What checked it

- **The Haskell tests**, 383 examples, 0 failures.
- **The bootstrap.** The old `app` built the new front end, whose parser refuses
  both headers, and the new `app` built itself byte for byte.
- **The upstream drift check** listed nothing undecided in the compiler,
  `compiler-common` or `compiler-node`.
- **`ormolu`** reports nothing in the lines this step wrote. The files it
  touched that `ormolu` rejects were rejected at `HEAD` too.
- **The gates**, 8 of 8, first run. `run.py` ran 918 case-runs: 794 pass, 33
  diverge and 91 skip, which is §SO19's count plus the three new cases on six
  targets (16 passes, and stock's skips of `port-module-header` and
  `port-is-a-name`). `fmt.py` found both new reject cases unparseable by
  `compiler-common`, as their cases say, and formatted `port-is-a-name`
  without moving its Core. `core-golden.py` checks 113 items, one new, and no
  other golden moved. `wire.py` reads 198 distinct modules, the new case's two
  added, and `SIZES.txt` grows by 1,604 encoded bytes.

Step 6 is done. What is left of the item is §SO7's steps 7 and 8: `core`'s
shrink, and the `task_` group.

## SO21 · Step 7: `Stream` and `Crypto` leave `core`

Built 2026-09-16 (D281): `core`, `node`, `compiler-node`, the CLI, two new
packages in `packages/`, the harness and the benchmarks.

§SO5 had already surveyed this step. It is a package extraction rather than a
rewrite, P2 names the packages, and D244's order (`Console` first) was meant to
make it safe. So there was no new survey. A measurement stood in for one, and it
checked the one thing §SO5 had assumed:

### SO21.1 · What was measured first

**A package outside `gren-lang` can hold `Stream`.** Nothing `Stream` or `Crypto`
needs is `core`'s alone. Between them they import only `core`'s exposed modules,
write no `@prim`, no kernel import and no instance, and declare 44 `@extern`s
and 2 `@externPure`s. So the questions were whether a third-party package's
`src/Ext/*.js` files are found and whether `Inspect` is derived for its types. A
probe answered both before anything moved. It copied `Stream` into a package
`geng/stream-probe`, renamed to `StreamProbe`, and built an application that
wrote through an identity transformation, read back, and printed
`inspect (StreamProbe.Cancelled "closed early")`. It printed both lines.
`Generate.externFiles` looks an implementation file up by the extern's package,
with no `gren-lang` gate, and implicit instances are the canonicalizer's, for
every package.

**Module names do not change,** so no program's source does. A `geng-*` target
resolves `import Stream` to `geng/stream` and `stock-gren` resolves it to its
published `core`, as before. The compiler names neither module anywhere.

### SO21.2 · What moved

| | before | after |
|---|---|---|
| `core`'s Geng source | 33,898 lines | 30,382 (−3,516: `Crypto` 2,859, `Stream` 604, `Stream.Log` 53) |
| `core`'s `src/Ext/*.js` | 822 lines | 214 (−608: `Crypto.js` 369, `Stream.js` 239) |
| `packages/stream` | | `geng/stream` 0.1.0: `Stream`, `Stream.Log` and `Ext/Stream.js`, unchanged |
| `packages/crypto` | | `geng/crypto` 0.1.0: `Crypto` and `Ext/Crypto.js`, unchanged |

Both packages are named as `geng/protobuf` was (D183), until D174 step 2 gives
them K7 identifiers. They carry `core`'s licence, since the code is Gren's.
`core`'s `gren.json` loses its `Crypto` and `Streams` groups, and `Console`'s
documentation points at `geng/stream`.

- **D281** — **`node` depends on `geng/stream`, and so does every application
  that depends on `node`.** D247 keeps `node`'s modules, and 13 lines of its
  public signatures name `Stream.Readable`, `Stream.Writable` or `Stream.Error`:
  `Node.Environment`'s three standard streams, `FileSystem`'s, `ChildProcess`'s,
  `HttpClient`'s and `WebSocketServer.Connection.readable`. A package's
  dependency is a range, and the application resolves it, so the dependency
  appears in:
  - `node`'s and `compiler-node`'s `gren.json`, as `0.1.0 <= v < 0.2.0`;
  - the CLI's `gren.json`, as a `local:` path, direct, since 13 of its modules
    import `Stream` or `Stream.Log`;
  - `compiler-node`'s integration tests;
  - `run.py`'s `LOCAL_PACKAGES`, with `geng/crypto` beside it, which puts both
    in every fork shell that `run.py`, `wire.py`, `proto.py`, `repl.py`,
    `cache.py` and `spike.py` build;
  - the 13 benchmark and script projects on the vendored `core`, and the two
    benchmark scripts that write a `gren.json` (`bench/arrays/run.sh`,
    `bench/bytes/run.sh`).

  **The benchmarks' writers are not moved to `Console`.** §SO5 said everything
  that only writes lines would, and in 6a the harness's runners did, and every
  benchmark on `node` but `bench/json/fast`, which reads standard input, only
  writes lines to standard output. But a benchmark
  whose source changes is not the program its recorded timings measured, and
  the dependency line is enough to build it. The three `bench/json` projects on
  a `core` worktree at 997af27 are left alone, like `deep-tail-recursion` on
  published `core`. They measure a `core` that still holds `Stream`.

`accept/inspect-core-types` still prints `Stream.Error` and
`Stream.CustomTransformationAction`, whose home is no longer `core`. The rows
stay, since what they hold, `inspect` over a parameterized type from a
dependency, is unchanged.

### SO21.3 · What checked it

- **The bootstrap.** The old `app` built the CLI with `Stream` from
  `geng/stream`, and the new `app` built itself byte for byte.
- **`compiler-node`'s integration tests**, built by the fork: 10 of 10.
- **Every edited benchmark and script project builds**, 14 modules in 13
  projects. `protobuf-decode` builds only after `run.sh` fills in its
  placeholders, as §SO18.2 found, and its dependencies resolve.
- **The six corpus cases that import `Stream` or `Crypto`**, on every target:
  `core-stream`, `core-crypto`, `inspect-core-types`, `node-filesystem`,
  `node-httpclient` and `node-childprocess-spawn`. Their divergences and skips
  are the ones already recorded.
- **The gates**, 8 of 8, first run, with §SO20's counts: `run.py` 918
  case-runs, 794 pass, 33 diverge, 91 skip. **No module's Core moved.** In
  `deps.sha256`, the rows for `Crypto`, `Stream` and `Stream.Log` change package
  and keep their digests, and no link golden moved. `wire.py` reads the same
  198 modules, 521 encoded bytes larger, which is the new package names in the
  string tables of the modules that name them.

What is left of item 4 is step 8, the `task_` group: `Task` over primitives,
and `Scheduler.js` deleted (D246). It is surveyed in §SO22.

---

## SO22 · Survey of step 8: the `task_` group

Surveyed 2026-09-16, against the tree at §SO21's checkpoint, before any of it is
built. D246 wrote step 8 in one line: `Task` over primitives, and `Scheduler.js`
deleted. The survey found that C13's `task_` row does not cover what `Task` and
`Process` do today, that `Sqlite.js` and `_Platform_export` keep the kernel
files alive, and that the scheduler has two defects in the code a primitive would
carry over. Timing the combinators for a baseline found a third, in Geng.

### SO22.1 · What is true today, measured

**`Scheduler.js` is 488 lines**, and names in it are reached from six places:

| from | how many | what |
|---|---|---|
| `core`'s `Task.gren` | 10 lines | the import, and `succeed`, `fail`, `andThen` (twice, `await` is the second), `onError`, `concurrent`, `race`, `bracket`, `map2` |
| `core`'s `Process.gren` | 3 | the import, `spawn` and `kill` |
| `node`'s `Gren/Kernel/Sqlite.js` | 22 | `binding`, `succeed` and `fail`, through a kernel import, beside `Platform.js`'s `jsonFromHost` and `jsonToHost` |
| `Generate/CoreJS/Prim.hs` | 10 | a comment, and the `source_` helpers are built on `_Scheduler_binding` and `_Scheduler_succeed` |
| `Generate/CoreJS/Extern.hs` | 3 | a task extern's wrapper is a `_Scheduler_binding` that calls back with `succeed` or `fail` |
| `builder/Generate.hs`, `Generate/CoreJS.hs` | 2 | `main` is handed to `_Scheduler_runMain`; `runtimeEdges` makes every `main` depend on the `Scheduler` and `Platform` kernels, and every task extern on `Scheduler` |

`node`'s `Ext/Node.js` names `_Scheduler_mainEnd` in a comment only.

**`Platform.js` is 159 lines**, and holds two things: `jsonFromHost` and
`jsonToHost`, which only `Sqlite.js` uses, and `_Platform_export`, which every
program calls. It is imported by `Scheduler.js` and `Sqlite.js` and nothing else,
and a kernel file is found only through an import (D275). **So when `Task.gren`
stops importing `Gren.Kernel.Scheduler`, no program loads `Platform.js`, and
`_Platform_export` has to go somewhere first.**

**Nothing in the tree imports `Sqlite`** but `node`'s own
`integration-tests/sqlite`, which no gate builds. D204 left it as kernel code
and registered that the kernel splicer's deletion needs it ported or removed.
Deleting `Scheduler.js` brings that choice forward, since `Sqlite.js` imports it.

**Every link golden moves.** All 110 in `harness/core-golden/link` list
`Scheduler` among their kernels, and every task-shaped one lists its missing
`Scheduler.*` names. `deps.sha256`'s rows for `Task` and `Process` will move, and
`Task.Internal`'s need not.

**The REPL shows a task's representation.** `harness/repl/effects` prints
`Task.succeed 5` as `<internals>`, because the walker in `Debug.js` prints any
object whose `$` is a number that way. A runtime whose nodes had string tags
would change that recording.

**Three primitives would change the wire code count.** A primitive's code is
its index in `Core.Prim.allPrims`, so appending one needs no schema change. It
does move three things that pin the count: `tests/Core/PrimSpec.hs`, `wire.py`'s
`no-such-prim` case (code 167 today), and `primCount` in `packages/core-wire`'s
`Geng.Core.Wire`.

**No corpus case calls `Task.map2`, `Task.map3`, `Task.andMap`,
`Process.spawn` or `Process.kill`.** `bracket-nested`,
`bracket-release-on-failure`, `concurrent-cancel-waits`, `task-race` and
`source-fan-in` hold `bracket`, `concurrent`, `race` and `Source`, and 18 lines
across the corpus call `Task.sequence`. Step 8 rewrites the other five, and no
case would notice if one of them broke.

### SO22.2 · What C13's row does not cover

C13 lists eight primitives: `succeed fail and_then on_error concurrent race
bracket finally`. Set beside what `Task` and `Process` reach today:

| today | reaches | primitive |
|---|---|---|
| `succeed`, `fail`, `onError` | the kernel's of the same name | `task_succeed`, `task_fail`, `task_on_error` |
| `andThen`, `await` | `Scheduler.andThen` | `task_and_then` |
| `concurrent` | `Scheduler.concurrent` | `task_concurrent` |
| `race first rest` | `Scheduler.race (Array.pushFirst first rest)` | `task_race` |
| `bracket` | `Scheduler.bracket` | `task_bracket` |
| `finally` | Geng over `bracket` (D103) | `task_finally`, which nothing would bind |
| **`map2`**, and `map3` and `andMap` over it | `Scheduler.map2` | **none** |
| `map`, `mapError`, `sequence` | Geng | none needed |
| **`Process.spawn`, `Process.kill`** | `Scheduler.spawn`, `Scheduler.kill` | **none** |
| `Process.sleep` | an extern (§H17) | none needed |
| a `main` | `_Scheduler_runMain`, named by the backend | none needed |

Three rows do not line up.

**`map2` cannot be written in Geng over `concurrent`.** The row's note says
`map` and friends are Geng. That is true of `map` and `sequence`, and not of
`map2`, whose two tasks have different result types. `concurrent` takes an
`Array (Task x a)`, and the kernel gets away with passing `[taskA, taskB]`
because JavaScript does not check it. In Geng the two results have to share a
type, so each is wrapped in a constructor of a private type, and the answer is
read back by matching the array. That match has cases that cannot happen, such
as two results from the first task, and each needs a `Task x result` to answer.
Geng has no expression that means "this cannot happen" (`ECrash Todo` is
registered, and `Debug.todo` is broken, §H18.4). The only total answer is a
task that never finishes, which turns an impossible branch into a hang. So
`map2` needs a primitive.

**`spawn` and `kill` are not in the group.** D248 keeps them in `core` for this
item, and they are the scheduler's: a spawned task is run by the runtime, and no
extern can run a task it is handed. So they need primitives, or a kernel file
survives for two functions.

**`task_finally` has nothing to bind.** D103 made `bracket` the primitive and
wrote `finally` in Geng on top of it, since `bracket` with nothing to acquire is
`finally`. The row's `finally` predates that. It is retired the way D232 retired
four `bytes_` codes: the code is kept and has no type.

Two smaller shapes follow from the table. `task_race` can take
`Task x a -> Array (Task x a) -> Task x a`, `Task.race`'s own signature (D110),
so a race between no tasks is unrepresentable rather than a precondition. And
`task_concurrent` answers `[]` for no tasks, as the kernel does, so it has no
precondition either.

### SO22.3 · Two scheduler defects in the binding step

The binding step is the code every primitive that waits would be emitted over:

```js
} else if (rootTag === __1_BINDING) {
  proc.__root.__kill = proc.__root.__callback(function (newRoot) {
    proc.__root = newRoot;
    _Scheduler_enqueue(proc);
  });
  return;
}
```

and `_Scheduler_rawKill` cancels by calling `proc.__root.__kill` and setting
`proc.__root` to `null`. Reading it for what a primitive would have to keep
found two defects, and a probe confirmed each.

**A cancelled process runs on once the operation it was waiting on finishes,
if that operation has no cancel function.** The callback does not check whether
the process was killed. It sets `__root` again and puts the process back on the
queue. It is stock's code. On stock 0.6.6, a task waiting on
`FileSystem.readFile` runs on after `Process.kill`, and after a sibling fails in
`Task.concurrent`. Written up as `docs/upstream/core-cancelled-task-runs-on.md`,
filed as `core#165`. `core#136` is a binding re-entered through a
manager's mailbox, and `core#35` is `kill` called twice. **In the fork's tree,
131 functions in extern files take `succeed` and `fail`, and 3 of them return a
cancel function** (`Process.sleep`, `ChildProcess`'s run and `HttpClient`'s
request), so
cancelling a task that waits on any other one does not stop it. `Task.race`'s
losers are cancelled the same way. Reading `FileSystem.Lock.withLock` (D270)
suggests its heartbeat reaches this: if the body finishes while the heartbeat
is in `FileSystem.changeTimes`, the heartbeat runs on and touches the lock again
a second later. That is not measured.

**A binding node shared by two processes shares one cancel function.** `__kill`
is written on the node, not on the process. D252 found this and made it a rule,
that a shared binding node is safe only if it never waits. **Nothing enforces
the rule, and the extern generator breaks it**: a task extern with no arguments
is emitted as one binding node for the whole program
(`var f = (function () { return _Scheduler_binding(...) }())`). There are 9 such
externs in the tree (`Node.getPlatform`, `getCpuArchitecture`, four in
`FileSystem`, two in `Stream`, one in `Crypto`), and all 9 call back
synchronously, so the defect is not reachable in the tree today. It is
reachable for any package that declares one that waits. Measured with an
application extern `tick : Task x Int` that calls back after 50 ms, run in
two spawned processes, with the first one killed:

```
killing A
cancel of run 1
A finished, run 0
```

Killing A cancelled B's timer, left A's running, and A finished after being
killed. B never finished. Stock has no zero-argument binding that waits: the
thirteen top-level `__Scheduler_binding`s in `core` 7.4.2 and `node` 6.1.3 all
call back synchronously. So this one is the fork's, and it is not written up.

**Both have one fix, and it removes D252's rule.** The wait belongs to the
process, not to the node. Each time a process waits it records a fresh token
and the cancel function on itself. The callback does nothing unless the
process is still waiting on that token, and a kill calls the process's cancel
function and clears the token. Patching stock's compiled output with the
narrower check, that the process is still on the same binding, stopped both
cancelled tasks in the stock reproduction. The token also covers a node shared
between processes, which the narrower check does not.

### SO22.4 · `Task.sequence` is quadratic

Timing the combinators on the fork, to have numbers for the scheduler's
replacement to meet (`--optimize`, three runs, each within 10% of the others):

| program | ms |
|---|---|
| a chain of 3,000,000 `andThen`s | 80 |
| `concurrent` over 100,000 `succeed`s | 45 |
| a left fold of 300,000 `map2`s | 450 |
| **`sequence` over 100,000 `succeed`s** | **20,000** |

`sequence` is a right fold that puts each result on the front of the array
built so far, and `Array.pushFirst` copies, so n tasks copy n²/2 elements. It
is stock's code too. On stock, 10,000 tasks take 29 ms and 80,000 take 11 to
14 seconds, while `concurrent` over the same 80,000 takes 25 ms. Running the
first half, then the second, and appending copies each result once per level.
On stock that takes 26 ms for 80,000 tasks, with the same results and the same
first failure. Written up as `docs/upstream/core-task-sequence-is-quadratic.md`,
filed as `core#166`.

### SO22.5 · Where the runtime goes

A primitive's JavaScript is the backend's (`Generate/CoreJS/Prim.hs`), and the
three `source_` primitives already put their helpers there, emitted once in a
program that reaches one. The scheduler is the same kind of code. It is what
C13 calls "the reified `Task` tree the runtime steps", and `ffi.md` F4 says
every runtime that executes a `Task` has one. So the step and process table
becomes emitted helpers too, and so does `runMain`, which the backend already
names. Its prefix would be `_TaskPrim_`, after `_SourcePrim_` and
`_ArrayPrim_`, since §BY12.2 found what a helper sharing a kernel file's
prefix does.

That leaves `_Platform_export` with no file to live in, and **the reason §SO17.4
gave for keeping `Platform.js`'s name is spent.** It was that a rename would
move every golden's kernel row. Step 8 moves every one of those rows anyway,
since `Scheduler` leaves all 110. The export is about 40 lines and one call
site, which `Generate/CoreJS.hs` already writes.

What the emitted runtime keeps from the kernel is its numbered tags, so the
REPL's recording does not move, and the waiting D107 to D109 specify, which the
existing cases hold. What it cannot keep is `_Debug_crash(6)`, which
`_Platform_export` calls when two programs in one bundle export the same
`init`. An emitted helper cannot reach a kernel file it does not import, so it
throws its own message.

### SO22.6 · Step 8 is two checkpoints

| | checkpoint | changes | moves |
|---|---|---|---|
| **8a** | **The behaviour first, in the kernel.** A task parks on a token of its own, so a cancelled task stops and a shared node is safe (§SO22.3); `sequence` by halves (§SO22.4); a corpus case for the combinators no case calls; `bench/tasks` from §SO22.4's four programs | what a cancelled task does | `Task`'s digest; the kernel's JavaScript |
| **8b** | **The mechanism moves, and nothing observable changes.** `Canonicalize.Prim` types for the group; the scheduler, `runMain` and `export` as emitted helpers; `Task` and `Process` on `@prim`; the extern wrapper and the `source_` helpers renamed; `Scheduler.js` and `Platform.js` deleted; `Sqlite` per §SO22.7; the three pinned counts | nothing a program can observe | every link golden; the primitive count |

8a comes first for the reason 6a came before 6b. The cases that check 8b are then
cases that already passed against the kernel, so a difference in 8b is the move
and not the behaviour. 8b's timings are compared against 8a's `bench/tasks`,
so a primitive that is slower than the kernel call it replaced shows up there.

### SO22.7 · The questions

1. **What is `map2`'s primitive?** §SO22.2: it cannot be written in Geng without
   a branch that hangs. *Leaning: append `task_map2 : (a -> b -> c) -> Task x a
   -> Task x b -> Task x c`*, which is the kernel's `map2` as it is, a
   two-task `concurrent` whose helper calls the function. The alternative, a
   `task_both` answering a pair, would need the helper to build a Geng record,
   and an emitted helper may not name a Geng value (D254's rule): a record's
   field names are the backend's to shorten under `--optimize`. This is the
   one question that is a real choice about the table.
2. **Do `spawn` and `kill` become primitives?** *Leaning: yes, append
   `task_spawn : Task x a -> Task y Process.Id` and `task_kill : Process.Id ->
   Task x {}`*, to be retired, keeping their codes, when D56's package replaces
   them. The other way to keep them is a kernel file that survives for two
   functions, which is the thing D246 deletes.
3. **Is `Sqlite` removed from the fork's `node`, or ported?** D204 registered
   the choice for the splicer's deletion, and `Scheduler.js`'s deletion brings
   it forward. Nothing in the tree uses `Sqlite`. Upstream had not released it
   when D204 checked on 2026-09-14, and 10 of the 13 upstream commits past the
   fork's base changed it. Porting it means deciding how a JSON value crosses
   an extern, for an API that is still moving. *Leaning: remove `Sqlite`, `Sqlite.Decode` and `Sqlite.Encode` and
   its integration test in 8b*, and register porting it for when upstream
   releases it. Keeping it means keeping `Scheduler.js`'s three names and
   `Platform.js`'s JSON pair as a kernel file for a module nothing calls.
4. **Does `_Platform_export` become an emitted helper, with `Platform.js`
   deleted?** §SO22.5. *Leaning: yes,* since the golden rows §SO17.4.5 was
   saving move anyway.
5. **Does the fork fix the two scheduler defects, in 8a?** *Leaning: yes.* The
   lines are the ones step 8 moves, the second defect is D252's rule with
   nothing enforcing it, and the fix removes the rule. It makes the fork differ
   from stock whenever a program cancels a task that waits on an operation with
   no cancel function. The case that holds it needs `extern`, which stock
   cannot build, so stock's answer is on file in the upstream report and not in
   a `divergence.txt`.
6. **Does `sequence` take the report's fix?** *Leaning: yes, in 8a.* Its order
   and failure are unchanged, and a linear version would thread an
   `Array.Transient` through a `Task` that can be run twice, which is a
   question of its own for a factor of log n.

Questions 2 and 4 to 6 follow from decisions already taken, and are written as
leanings to be objected to. Questions 1 and 3 are choices.

### SO22.8 · Corpus obligations

- **`accept/task-combinators`**, in 8a: `map2`, `map3` and `andMap` answer in
  argument order and fail with the first failure; `sequence` runs its tasks in
  order and stops at the first failure; `Process.spawn` runs a task, and
  `Process.kill` answers after the killed process's release handlers. The last
  row needs `Task.bracket`, which stock does not have, so the case requires
  `task-bracket` as `concurrent-cancel-waits` does.
- **`accept/task-cancel-stops`**, in 8a: a task waiting on an extern with no
  cancel function, cancelled by `Process.kill`, by a failing sibling in
  `Task.concurrent` and by losing a `Task.race`, does nothing afterwards. A
  second row kills one of two processes waiting on one zero-argument extern,
  and the other still finishes. It needs `extern`, so it is skipped on stock.
- `accept/task-concurrent-order` (§SO9) is still not written. `task-combinators`
  holds the order of results, which is what it asks for.

### SO22.9 · The decisions, taken 2026-09-16

Gilbert took §SO22.7's six leanings as written.

- **D282** — §SO22.7.1. **`map2` is a primitive, `task_map2 : (a -> b -> c) ->
  Task x a -> Task x b -> Task x c`**, appended to `Core.Prim.allPrims` after
  every other code. With it stand the two shapes §SO22.2 read off the table:
  `task_race` takes `Task x a -> Array (Task x a) -> Task x a`, and
  `task_finally` is retired, keeping its code with no type, since `finally` is
  Geng over `bracket` (D103). Built in 8b.
- **D283** — §SO22.7.2. **`task_spawn : Task x a -> Task y Process.Id` and
  `task_kill : Process.Id -> Task x {}`** are appended after `task_map2`, and
  retired, keeping their codes, when D56's package replaces `Process`. Built in
  8b.
- **D284** — §SO22.7.3. **`Sqlite`, `Sqlite.Decode`, `Sqlite.Encode` and their
  integration test leave the fork's `node`** in 8b, and porting `Sqlite` is
  registered for when upstream releases it. This is D204's second option, taken
  because `Scheduler.js`'s deletion needs the choice made and nothing in the
  tree uses the module.
- **D285** — §SO22.7.4. **`_Platform_export` becomes a helper the backend
  emits, and `Platform.js` is deleted**, in 8b. It amends §SO17.4.5, whose
  reason, that a rename would move every golden's kernel row, 8b spends anyway.
- **D286** — §SO22.7.5. **A wait belongs to the process, not to the binding
  node.** Each time a process waits it takes a fresh token and records the
  wait's cancel function on itself. The operation's callback does nothing unless
  that token is still the process's, and a kill clears the token and calls the
  cancel function. A cancelled task therefore stops whether or not what it waited
  on can be cancelled, and a node may be shared by any number of processes.
  **D252's rule, that a shared binding node is safe only if it never waits, is
  retired.** Built in 8a, in the kernel, so that 8b carries it over unchanged.
- **D287** — §SO22.7.6. **`Task.sequence` runs the first half, then the second,
  and appends**, which is O(n log n). Built in 8a.

---

## SO23 · Step 8a: a wait is the process's, and `sequence` splits in halves

Built 2026-09-16 (D286, D287): `core`'s kernel scheduler and `Task`, two corpus
cases, `bench/tasks`, and a comment in the compiler. The scheduler is still
`Scheduler.js`. Moving it is 8b.

### SO23.1 · The cases came first, and found a third symptom

`accept/task-combinators` and `accept/task-cancel-stops` were written against
the kernel as it was, before either change.

**`task-combinators`** holds what §SO22.1 found no case calling: `map2`, `map3`
and `andMap` answering in argument order and failing with the earlier failure,
`sequence` over nothing, over three tasks that write, over 1,001 tasks in order,
and stopping at a failure at index 777 after 770 to 776 have run; a spawned
process running before `main` is woken; and `Process.kill` stopping a process
blocked on a sleep. It uses nothing stock lacks, so stock runs it, and **stock
and the fork printed the same 29 lines** before and after 8a.

**`task-cancel-stops`** has an implementation file whose waits end only when an
extern `wake` calls them back, so no row depends on a timer. Its rows are a task
cancelled by `Process.kill`, by a failing sibling in `Task.concurrent`, and by
losing a `Task.race`, while waiting on an operation with no cancel function; a
process killed while it and another wait on one zero-argument extern; and a
process killed inside a `Task.bracket`. Against the old kernel the first four
rows each printed the line a cancelled task should never write, the fourth
without the other process finishing, and **the fifth crashed the program**:

```
TypeError: frame.e is not a function
    at _Scheduler_releasing
```

The killed process was resumed by its operation's callback, unwound, and
reached the release frame whose handler its kill had already taken and set to
`null`. Stock cannot reach this, since it has no `bracket`, so it is the fork's
alone and went into neither upstream report.

The first version of the case wrote "woke" in the same turn as the processes
`wake` resumed, which asserted on the order two processes were queued in, and
P7 forbids that. Moving the line after a `yield` makes each line from a resumed
process a happens-before edge.

### SO23.2 · The kernel

`_Scheduler_binding` no longer has a `__kill` field. A process has `__wait` and
`__cancel`. The binding step makes a fresh `{}` token, records it, runs the
callback, and keeps the returned cancel function only if the wait is still
current. A callback that answered before returning has already ended the wait.
The resume callback does nothing unless the process's token is still its own.
`_Scheduler_rawKill` clears the token, then calls the cancel function if there
is one, and the rest of it is unchanged: release frames taken as found,
`concurrent`'s pending cancellation sequenced first, `__root` cleared last.

Checked against both directions: `task-cancel-stops` passes on every fork
target with the new kernel, and restoring the old `Scheduler.js` makes it fail
again.

D252's rule is retired, and the comment in `Generate/CoreJS/Prim.hs` that stated
it now says why sharing `_SourcePrim_new`'s node is safe. That comment is the
compiler's only change, and no emitted byte moved.

### SO23.3 · `sequence`

The fold became a split: no tasks, one task, or the first half then the second,
joined with `Array.prepend`. The first version joined with `Array.append`, whose
arguments are the other way round for piping, and `task-combinators` caught it at
once: `answer: 3,2,1` and `out of order`. `Task` imports `(//)` from `Basics`,
since `core`'s modules have no default imports.

### SO23.4 · `bench/tasks`

Four shapes timed inside one program, with each answer printed so that builds
can be compared (`bench/tasks/README.md`). Three runs of each build,
alternating, `--optimize`:

| shape | before 8a, ms | 8a, ms |
|---|---|---|
| `andThen` chain, 3,000,000 | 80, 80, 82 | 79, 79, 80 |
| `concurrent`, 100,000 | 42, 43, 44 | 44, 45, 47 |
| `map2` left fold, 300,000 | 453, 470, 473 | 444, 446, 448 |
| `sequence`, 100,000 | 19,877, 20,329, 20,368 | 36, 38, 39 |

A token per wait costs nothing these shapes can see. These are the numbers 8b's
emitted scheduler is compared with.

### SO23.5 · What checked it

- **The two new cases, on every target.** `task-combinators` passes on all six,
  stock included. `task-cancel-stops` passes on the five fork targets and is
  skipped on stock, which cannot build an extern.
- **The bootstrap.** The old `app` built the CLI on the new kernel, and the new
  `app` built itself byte for byte.
- **The gates**, 8 of 8. `run.py`: 930 case-runs, 805 pass, 33 diverge, 92
  skip, which is §SO21's count with the two new cases, one of them skipped on
  stock. The first run of `core-golden` and `fmt` failed on the goldens 8a
  moves, and both passed after `--update`:
  - `deps.sha256`: `Task`'s row, and no other module's.
  - Eight link goldens whose programs reach `sequence` link `Array.slice`,
    `Array.prepend` and what they call: `console-write` 53 → 62 bindings,
    `node-filesystem-watch` 116 → 122, `node-childprocess-spawn` 119 → 123,
    `source-fan-in` 78 → 81, `node-http-server` 143 → 145, and `node-signals`,
    `random-generate` and `time-every` one each. `console-write`'s list of
    missing kernel names gains `Basics.not` and `Basics.or`, which 98 other
    goldens already list: they are link edges from saturated calls, which the
    backend writes as `!` and `||`.
  - The two new cases' goldens.
  `wire.py`'s reports cover 200 modules instead of 198.

What was left of item 4 was 8b: the `task_` group's types and JavaScript, the
scheduler, `runMain` and `export` as emitted helpers, `Scheduler.js`,
`Platform.js` and `Sqlite` deleted (D282–D285). It is built in §SO24.

---

## SO24 · Step 8b: the scheduler is the backend's

Built 2026-09-16 (D246, D282–D285, D288): the compiler, `core`, `node`,
`packages/core-wire` and the harness. `Task` and `Process` are Geng over the
`task_` primitives, and `Scheduler.js`, `Platform.js`, `Sqlite` and its kernel
files are gone. With them the last item-4 step is built.

### SO24.1 · The table

`Core.Prim` appends `task_map2`, `task_spawn` and `task_kill` after every code
that existed, at 167 to 169. `allPrims` had taken the whole `TaskPrim` type with
`[minBound .. maxBound]`, so it now stops at `SourceClose` and the three new
constructors come last. `task_race` takes two arguments, and `task_finally`
keeps code 153 with no type. `Canonicalize.Prim` gives the other ten the
signatures `Task` and `Process` expose, so `core` declares the exposed function
as the primitive:

| `core` | primitive | type |
|---|---|---|
| `Task.succeed` | `task_succeed` | `a -> Task x a` |
| `Task.fail` | `task_fail` | `x -> Task x a` |
| `Task.andThen` | `task_and_then` | `(a -> Task x b) -> Task x a -> Task x b` |
| `Task.onError` | `task_on_error` | `(x -> Task y a) -> Task x a -> Task y a` |
| `Task.concurrent` | `task_concurrent` | `Array (Task x a) -> Task x (Array a)` |
| `Task.race` | `task_race` | `Task x a -> Array (Task x a) -> Task x a` |
| `Task.bracket` | `task_bracket` | `Task x r -> (r -> Task Never {}) -> (r -> Task x a) -> Task x a` |
| `Task.map2` | `task_map2` | `(a -> b -> c) -> Task x a -> Task x b -> Task x c` |
| `Process.spawn` | `task_spawn` | `Task x a -> Task y Process.Id` |
| `Process.kill` | `task_kill` | `Process.Id -> Task x {}` |

`await`, `map`, `map3`, `andMap`, `mapError`, `sequence` and `finally` were
Geng already, and `await` stops naming the kernel's `andThen`.

### SO24.2 · The runtime

`Generate/CoreJS/Prim.hs` holds the scheduler as `taskHelpers`: `Scheduler.js`
as 8a left it, carried over mechanically and then read through. The prefix is
`_TaskPrim_`, the field names are spelled out, and the tags are fixed numbers
listed at the top of the text. They stay numbers because the REPL's printer
shows an object with a numeric `$` as `<internals>`, and
`harness/repl/effects` records `Task.succeed 5` that way. Its curried
definitions became plain functions, since only the helpers call them. The
curried Geng functions a task carries are still called the way the kernel
called them.

`Generate.CoreJS` emits the scheduler first, ahead of every other helper and
binding, in a program that has a `main`, reaches a `task_` or `source_`
primitive, or links a task extern. The `source_` helpers and a zero-argument
extern build a binding node when the program loads, so the helper has to be
defined before them. The extern wrapper and the `source_` helpers call
`_TaskPrim_binding`, `succeed` and `fail`, and `main` is handed to
`_TaskPrim_runMain`.

- **D285, built.** `_Platform_export` is `_Program_export`, emitted in every
  program. Its duplicate-`init` error was `_Debug_crash(6)`, and the helper
  throws the same message itself, since it cannot reach a kernel file.
  `builder/Generate.hs` loses `runtimeEdges`. A `main` and a task extern needed
  an edge into `Scheduler` and `Platform` only because the runtime was kernel
  code, and the REPL's edge to `Debug` is the one left.

### SO24.3 · What deleting the files found

**Record update was reaching `Utils.js` by accident.** The first corpus run had
two failures, `node-filepath` and `node-filehandle-metadata`, with
`ReferenceError: _Utils_update is not defined`. The backend writes
`_Utils_update(...)` for every `{ r | f = v }`, and no link edge made `Utils.js`
reachable for it. A program got the file because `Scheduler.js` imported
`Platform.js`, which imported `Debug.js`, which imports `Dict` and `Set`, whose
Geng code reaches `Utils` through `Basics`' `Ord` and `Eq` instances. A program
that used no such instance itself had no other way to it.
`m1b-extern.md` §H18.3 had registered that record update needed a home.

- **D288** — **Record update is `_Record_update`, a helper the backend emits in
  every program**, and `Utils.js` loses `_Utils_update`. It is 12 lines.
  (Since Dgmk22, `m4-refine-wrap.md` §WR24, an update is `{ ...r, f: v }`
  where it is written, and the helper is gone.) An edge
  from every binding that updates a record would have needed a walk of Core
  for a function that has nothing to do with the kernel.

The backend emits two other kernel names, `_Utils_cmp` and `_Utils_ap`, and
both sit behind the rows §H18.4 found unreachable. `Utils.js` no longer
defines `_Utils_ap` at all, so either row would fail at run time if reached.
That is registered with §H18.4's dead rows rather than fixed here.

**Programs link less again.** The same import chain put `Dict` and `Set`, which
`Debug.js` imports, into every program. Over the 112 link goldens, linked
bindings fall from 15,593 to 13,620: `bracket-nested` from 56 to 27, with its
kernels from `Scheduler`, `Utils`, `Debug` and `Platform` to `Utils` alone.

**`node` has no kernel code.** D284 removed `Sqlite`, `Sqlite.Decode`,
`Sqlite.Encode`, `Sqlite.js` and the integration test. `FilePath.js`, 90 lines,
went with them, since `Sqlite.js` was the only file that imported it.
`core`'s kernel is now `Basics.js`, `Bitwise.js`, `Debug.js`, `Math.js` and
`Utils.js`, 487 lines, which are §H18's A9 and its four leftovers.

| | removed |
|---|---|
| `core` | `Scheduler.js` 517 lines, `Platform.js` 159, `_Utils_update` 15; `Task.gren`, `Process.gren` and `Task.Internal` lose 29 lines and gain 16 |
| `node` | 974 lines: `Sqlite` 690 lines of Geng, `Sqlite.js` 193, `FilePath.js` 90 |
| compiler | `runtimeEdges`, and `taskHelpers` (501 lines of JavaScript), `exportHelpers` and `recordHelpers` are added |

### SO24.4 · What checked it

- **`cabal test`**: 385 examples, no failures. `Core.PrimSpec` pins 170
  primitives and the three appended codes, 167 to 169, and
  `Canonicalize.PrimSpec` pins the ten types and `task_finally`'s absence.
- **The bootstrap.** The old `app` built the CLI through the new backend, and
  the new `app` built itself byte for byte, twice: once more after `node`'s
  `Ext/Node.js` comment, which still named `_Scheduler_mainEnd`, was
  corrected.
- **`compiler-node`'s integration tests**, built by the fork: 10 of 10. They
  hold `FileSystem.Lock.withLock`, which is `Task.race` inside `Task.bracket`.
- **The gates**, 8 of 8. The first run passed `run.py` (930 case-runs, 805
  pass, 33 diverge, 92 skip, the same as 8a), `repl.py` with its recordings
  unchanged, `cache.py`, `spike.py` and `proto.py`. It failed three for
  reasons 8b expected, and each passed on a re-run once they were dealt with:
  - `wire.py` held the out-of-range primitive at 167 in a second place, the
    generated codec's expected message. `core-wire`'s documentation still said
    166 entries, which had been stale since D233.
  - `core-golden` and `fmt` failed on 113 goldens, which were updated.
    `deps.sha256` moves `Task` and `Process` and loses the three `Sqlite` rows,
    and no other module's Core moved. All 112 link goldens lose `Scheduler`,
    `Platform` and `Debug`, and those whose programs do not use `Dict` or `Set`
    themselves lose the bindings `Debug.js` had imported. `Utils` stays in 105
    of them and `Basics` in 101.
  `wire.py` reads 197 modules, three fewer.
- **Before that, the corpus found D288.** The first build failed two `node`
  cases on `_Utils_update`, as §SO24.3 says, and both pass with the helper.

### SO24.5 · `bench/tasks`

`bench/tasks` built by 8a's compiler and sources and by 8b's, five runs of
each, alternating, `--optimize`. Medians, with the range:

| shape | 8a, ms | 8b, ms |
|---|---|---|
| `andThen` chain, 3,000,000 | 81 (79–84) | 80 (79–85) |
| `concurrent`, 100,000 | 45 (43–50) | 45 (43–48) |
| `map2` left fold, 300,000 | 451 (438–509) | 561 (520–586) |
| `sequence`, 100,000 | 41 (37–43) | 38 (38–41) |

**`map2` is about a fifth slower, and the cause is not found.** The emitted call
site is a direct `_TaskPrim_map2(add, acc, _TaskPrim_succeed(i))`, and the
helper's body is the kernel's. Three things were measured:

- Patching 8b's output back to the kernel's shortened property names (`a`, `b`,
  `c` for `value`, `callback`, `task`) changed nothing: 495–555 ms.
- With a 64 MB young generation (`--max-semi-space-size=64`), both builds took
  873–990 ms and the gap closed.
- Under `--cpu-prof`, the whole program took 798 ms on 8a and 826 on 8b. The
  collector's share was 480 and 364 ms, and anonymous closures' 127 and 246 ms.

So the difference is in how this shape's allocation meets the collector, and not
in the step. The shape builds 300,000 nested two-child scopes, which no program
in the tree does. It is registered rather than chased further.
