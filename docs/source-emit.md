# `Source.emit`: Geng code pushing into a `Source`

Status: **survey §SE1–§SE4, written 2026-11-05; decided the same day as
D1080–D1082 (§SE5); built (§SE6, §SE7).** §SE3 had
four questions for Gilbert, each with a leaning.

Asked for by Gilbert on 2026-11-05, when the browser package's
`Browser.element` needed a command's result to reach its loop and carried a
JavaScript extern to do it (`browser.md` §BR11): "I would rather fix things
properly than add workarounds."

Governing decisions: **D71** (`Source`, pull-based: "the host pushes and Geng
pulls", `ffi.md` F4), **D245** (one reader, unenforced), **D254**
(`source_next` answers an array), **D377** (an answer given back on a kill),
**D430** (a source lasts as long as its tree), and `m3-closeout.md` §CL16
(native's emit is held to its source's element shape).

---

## SE1 · What is true today, measured

**Core's `Source` is `new`, `next` and `close`**, three primitives
(`source_new`, `source_next`, `source_close`). The only way into one is the
handle an extern is handed: `{ emit, close }` on JavaScript, `#{emit, close}`
on the BEAM, `geng_source_emit` natively. Nothing decided against a Geng-side
emit; every user D71 surveyed was a host subscription (`fs.watch`, a server's
`request`, a timer), so "the host pushes" was all there was. `Browser.element`
is the first program in which Geng code has a message for its own loop.

**The workaround it left** (`packages/browser/src/Command/Internal.geng`): an
`@extern(js, "Command", "emit")` whose three lines call the handle's `emit`.
It works on JavaScript and nowhere else, it goes around core's API, and
`Command.map` is not built because of it (a mapped command needs a source of
its own whose events are forwarded, which is emitting from Geng again).

**Each backend already has the emitter**, used by externs:

| backend | emitter | on a closed source | waking a parked reader |
|---|---|---|---|
| JavaScript | `_SourcePrim_emit(source, value)` (`Generate/CoreJS/Prim.hs`) | answers `false`, drops the event | calls the reader's callback, which sets its root and `_TaskPrim_enqueue`s it; while the scheduler is stepping, that only queues it, so calling it from inside a step is safe (read from the scheduler; and the browser cases do it through the workaround, 36 of 36) |
| BEAM | `geng_rt:emit/2` (`beam-backend/runtime/geng_rt.erl`); `source_handle/1,2` wrap it, the second with the extern's inbound check | dropped | a source is an Erlang process holding a `queue`; emit is a message to it |
| native | `geng_source_emit(void *source, geng_slot value)` (`c-backend/runtime/geng_rt.c`) | answers 0, drops | answers the parked wait in place; crashes if the slot's shape is not the source's (§CL16) |

**What a Geng-side emit does not need:** the inbound check. An extern's value
is the host's and is checked where it comes in (`source_handle/2`, D401); a
Geng value at `Source msg -> msg` is a `msg` by its type.

**What it does need, natively:** a shape. `source_new` is already named by
its element's shape (`Geng.C.Low.taskExtras`, D505), and an emit would be too,
so that the slot it hands `geng_source_emit` carries the source's shape.

**Where a new primitive goes:** `Core.Prim`'s `PrimOp` list is append-only,
and a primitive's code is its place in it ("Everything above keeps its
code"), so `source_emit` takes the next code at the end, not a place beside
`SourceClose`. The name is also in `core-wire`'s `Geng.Core.Prim` (held to
the compiler's table by `beam.py`), the BEAM backend's `Geng.Beam.Prim` and
runtime (`geng_prim.erl`, with `geng_prim_rules.erl` and `geng_rt_rules.erl`
for `dialyzer`), the C backend's `Geng.C.Runtime`, `Geng.C.Low.taskExtras`
and `geng_prim.h`, `Generate.CoreJS.Prim`, and `core.md`'s table. The
ownership and refinement checkers name no `source_` primitive.

## SE2 · The shape

```gren
{-| Put an event into a source, for its reader. Emitting into a closed source
does nothing, as it does for an extern. -}
emit : Source msg -> msg -> Task x {}
```

`@prim("source_emit")`, a task like the other three, so it runs in order with
the emitting process's other steps. The emitter does not wait for the reader
and does not yield. One process's emits arrive in the order it made them, on
every backend (one JS queue; one Erlang mailbox; one ring).

With it, `Command.Internal`'s extern goes, and `Command.map` can be built:

```gren
map : (a -> b) -> Command a -> Command b
-- each piece gets a source of its own; a forwarding loop reads it and
-- emits `f event` into the program's, until the piece ends and closes it
```

## SE3 · Questions for Gilbert

1. **The name.** Leaning: **`emit`**, the name every extern's handle already
   has, so a reader of an extern and of Geng code sees one word. `send` is the
   other candidate (Erlang's word, and `Beam.Process.send`'s).
2. **A closed source.** Leaning: **nothing happens and the task succeeds**,
   as for an extern. The alternative, answering `Bool` (the JS and native
   emitters already return whether it was taken), makes every caller handle a
   case almost none can act on.
3. **Where it is decided.** Leaning: **core, `Source.emit`**, on every
   target, amending D71's "the host pushes and Geng pulls" to "the host and
   Geng push, Geng pulls". It is P1 territory (`portable-core.md`, what core
   contains), and small: one primitive over code every backend has.
4. **The order of the work.** Leaning: the primitive and an accept case on
   every target (`accept/source-emit-from-geng`: a process emits into a source
   another reads, a parked reader is woken, an emit after close is dropped,
   two processes' emits each in order); all the gates; then, in the browser
   package, the extern deleted and `Command.map` built with a case of its own.

## SE4 · Steps, once §SE3 is answered

1. The primitive: `Core.Prim` (appended), the JS backend, `core-wire`, the
   BEAM backend and runtime with its rules, the C backend and runtime with
   the shape suffix, `core.md`, `Source.emit` in `core` with its costs.
2. `accept/source-emit-from-geng` on every target, and the gates.
3. The browser package: `Command.Internal`'s extern deleted, `Command.map`,
   `corpus/browser/element-command-map`, and `browser.md` §BR11 amended.

## SE5 · The decisions

Gilbert, 2026-11-05. Q2 was asked again in session: who closes a source, and
is an emit after close not Go's send on a closed channel, which crashes? A
source is closed by its reader as often as by its host (`Task.bracket
Source.new Source.close`; an extern's `close`; on the BEAM its tree ending,
D430), and many emit into one (D71's fan-in), so an emit after close is
usually a race the emitter cannot see rather than its mistake; Go's own advice
for many senders is not to close at all. Gilbert asked for both: one function
for callers that do not care and one for those that do.

- **D1080** (Q1, Q2) — **Two functions, `emit` and `deliver`:**

  ```gren
  emit : Source msg -> msg -> Task x {}
  -- dropped if the source is closed; never fails

  deliver : Source msg -> msg -> Task Closed {}
  -- fails with Source.Closed if the source is closed
  ```

  A successful `deliver` promises the event is queued, and a closed source
  still delivers what is queued before `next` answers `Nothing`, so a reader
  that reads to the end sees it. They are two primitives, `source_emit` and
  `source_deliver`, because on the BEAM `emit` stays a one-way message to the
  source's process while `deliver` must ask that process and wait for its
  answer, which is exact since the source process decides. On JavaScript and
  natively each emitter already answers whether it took the event.
- **D1081** (Q3) — **They are core's**, on every target, amending D71: the
  host and Geng push, Geng pulls.
- **D1082** (Q4) — **The order of §SE4,** with `deliver` beside `emit`: the
  primitives and `accept/source-emit-from-geng` on every target, the gates,
  then the browser package, where commands use `emit` (a result after the
  program has stopped is a harmless race) and `Command.map`'s forwarder uses
  `deliver` (a closed source there is a lifetime mistake, and fails).

## SE6 · Steps 1 and 2 built

Built 2026-11-05.

- **The compiler:** `SourceEmit` and `SourceDeliver` appended to `TaskPrim`
  and to `Core.Prim`'s code list (213, 214), with names, arities and types
  (`Canonicalize.Prim.sourceType`); the JS backend's `_SourcePrim_emitTask`
  and `_SourcePrim_deliver` over the existing `_SourcePrim_emit`.
- **`core-wire`** names them, which the compiler's own Geng parts (the
  ownership checker among them) read Core through. **Found in the building:**
  that makes a new primitive a two-build bootstrap. The front end the
  previous compiler builds cannot read a `core` that already uses the
  primitive (`NoSuchPrim (214)`), so the table was built first with `core`'s
  `Source` set aside, and `core` with it after.
- **The BEAM:** `geng_rt:source_emit/2` is the extern handle's one-way
  `emit/2` as a task; `source_deliver/2` sends `{deliver, V, Answer}` to the
  source's process, which answers `false` when closed and otherwise takes the
  event as an emit does (`source_take/4`, shared, so arrival order holds) and
  answers `true`; a source that has ended answers `false` at once. Four rows in
  `geng_prim_rules.erl`. `Geng.Beam.Prim.implemented` lists both.
- **Native:** `geng_source_emit_task` and `geng_source_deliver` over
  `geng_source_emit`, their environment laid out for the collector with its
  slots; `geng_prim_source_emit_S` and `geng_prim_source_deliver_S` per shape,
  `deliver` handing in `GENG_TRUE` and `GENG_FALSE` since only the program
  defines `Bool`'s tags; `Geng.C.Low.taskExtras` names both by the event's
  shape.
- **`core`'s `Source`:** `emit`, `deliver` and `Closed`, documented with their
  costs; the module's summary says the host and Geng push.
- **`accept/source-emit-from-geng`** passes on every target that has sources:
  the eight `geng-hs` variants, `geng-beam`, `geng-c` and `geng-c-gc`.
- **What the gates asked for:** `accept/prim-coverage` reaches every live
  primitive, so it gained a row that emits and delivers into one source and
  reads both back (`taken Just "one" Just "two"`). `wire`'s `no-such-prim`
  case named code 213 as one past the table, which is now `source_emit`, so it
  names 215. The fork's `PrimSpec` pins the table at 215, with `source_emit` at
  213 and `source_deliver` at 214, after `arr_fresh`. `core-golden` moved only
  where `core.Source` reaches: its hash, the cases that use a source (their
  specialised copies), `prim-coverage` and the new case.

## SE7 · Step 3: the browser package

Built 2026-11-05 (`browser.md` §BR12): `Command.Internal`'s extern deleted,
commands' results emitted with `Source.emit`, and `Command.map` built, whose
listener forwarder is `deliver`'s first user: `Closed` there means the program
has stopped, and the forwarder ends rather than reading for as long as the
listener lives.
