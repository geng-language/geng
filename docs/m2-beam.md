# M2 · The BEAM survey

Status: **survey, written 2026-09-19, before any backend code; §BM12's
decisions taken the same day (§BM14), the process mapping replaced by §BM13's
(D375).** The
questions come from `open-items.md` ("M2 — the BEAM survey") and
`state-of-geng.md` §5.6. The answers were measured on OTP 27 (erts 15.2, 16
schedulers), with the programs in `bench/beam-survey/`, against `main` at
18d4eef. As with `m1b-int.md` §I1–§I9, these sections stay as written when the
work lands below them.

Governing decisions: **D1** (the BEAM backend is Geng reading serialized Core),
**D17** (no target-specific syntax), **D55** and `concurrency-native.md` §N9
(all portable concurrency is structured), **D71** and `ffi.md` F4 (`Source`),
**D192** (only a host's own types cross an extern on JS), **D263** (a stalled
`main` exits 1), **D350** and `m1b-bracket.md` §E18 (the scheduler's
specification), **D173** and `jvm.md` §V5 (every decision from M2 on is held
to the JVM), **P3** (OTP is an Erlang package behind the FFI).

**What the deliverable is.** Answers, each with a measurement behind it, to
the eight questions the survey was registered with. It also answers the one
they all rest on and nobody asked: whether a Geng process is an Erlang
process at all. And it ends with what only Gilbert can decide.

**How to reproduce.** OTP comes from `~/prj/gren-beam`'s devbox:

```sh
cd ~/prj/gren-beam && devbox run -- bash -c \
  'cd ~/prj/geng-lang/bench/beam-survey && erlc *.erl && erl -noshell -s msg_cost main'
```

`probes`, `survey_demo`, `gt_demo` and `compare` run the same way. `dist` needs two named nodes, and
its header says how. The numbers below are from one run each. The timings are
steady to within about 10% across the reruns done while writing this.

---

## BM1 · The premise: a Geng process is an Erlang process

`state-of-geng.md` §5.6 and §N9.6 say that on the BEAM "a fiber is a process",
with real preemption and parallelism. The questions below all assume it, but
nothing had tested it. The alternative is the JavaScript model moved across:
§E18's green-thread scheduler running inside one Erlang process, with Erlang
processes only at the FFI. Before any question could be answered, one of the
two had to be shown to meet §E18.

**`bench/beam-survey/geng_rt.erl` is §E18 with one Erlang process per Geng
process.** It is about 200 lines. The task tree is §E18.1's six node kinds as
tuples. A wait is a `receive` on the process's own wait token. A kill is a
message. The killed process runs its own release handlers, innermost first,
and then answers the killer, which waits for it. `concurrent` and `race` are a
coordinator process that owns the children. `survey_demo.erl` holds it to the
rules the corpus pins:

| rule | corpus case | on the prototype |
|---|---|---|
| release runs on failure, the body's error survives | `bracket-release-on-failure` | `{error, body_failed}` after `{released, r}` |
| a failing child cancels its siblings, whose releases finish before the scope answers | `concurrent-cancel-waits` | `released a`, `released b`, then the scope's handler |
| the first to settle wins, a failure included | `task-race` | `{error, fast}` |
| a cancelled scope's children release before the outer scope answers, innermost first | `bracket-nested` | `inner 1`, `outer 1`, `inner 2`, `outer 2`, then the race |
| `Source`: fan-in in arrival order, parked reader woken, `Nothing` after close and drain, close idempotent, emit after close dropped | `source-fan-in` | all five rows as `expected.txt` has them |
| a `Source` read inside a `race` child | `prim-coverage` | `{just, "y0"}` (§BM5) |

**It meets them, and the BEAM makes two of them simpler than JavaScript
does.** A process runs its own release handlers, so §E18.5's "cancellation
hands back a task for the caller to run" becomes "the killer waits for the
victim's answer". The kill also cannot run twice, because the victim exits
after it.

**What it costs**, against the JavaScript scheduler's own numbers:

| | BEAM prototype | JavaScript (`warts.md` §1.8) |
|---|---|---|
| `andThen` step | 0.25 µs | — |
| `Task.map2` of two `succeed`s | **4.7–5.3 µs** (a coordinator and two children) | 1.87 µs (300,000 in 561 ms) |
| a child of a 10,000-child `concurrent` | 3.1–3.2 µs | — |
| a `Source` emit and then a `next` | 0.9 µs | — |
| spawning an empty process | 0.9 µs | — |

So `map2` is 2.5–2.8× the JavaScript scheduler, and the whole of that is
starting three processes to combine two values that were already there. The
backend has an easy fix, which is its own business and not the survey's: step
each child in the parent until it first waits, and spawn only the children
that do. Nothing in §E18 forbids it, since P7 leaves the interleaving
unspecified. §BM2 is why it matters beyond the constant factor.

**Leaning: keep it.** A Geng process is an Erlang process. The alternative
gives up the parallelism that is the BEAM's reason to be a target. It also
makes §BM4's callback answer impossible: an Erlang process cannot run a Geng
`Task` itself if every Geng step has to happen in one scheduler process.

## BM2 · Q5 · What a message costs, and it is not only messages

`msg_cost.erl` sends Geng-shaped terms between two processes. core's `Dict`
is a red-black tree of tagged tuples, not an Erlang map. µs per operation:

| value | words | send + ack | spawn a child that captures it | send it to a child and back |
|---|---:|---:|---:|---:|
| `Dict Int Int`, 10 | 70 | 0.75 | 1.14 | 1.38 |
| `Dict Int Int`, 1,000 | 7,000 | 13.4 | 12.9 | 35.6 |
| `Dict Int Int`, 100,000 | 700,000 | **1,230** | **1,240** | 2,860 |
| `Array Int`, 100,000 | 100,001 | 42.2 | 46.9 | 202 |
| record, 100 fields | 366 | 1.63 | 1.84 | 3.83 |
| `String`, 64 bytes | 10 | 0.53 | 1.00 | 1.05 |
| `String`, 65 bytes | 8 | 0.56 | 0.96 | 1.07 |
| `String`, 100,000 bytes | 8 | 0.65 | 0.99 | 1.24 |

A local call passing the same value costs 0.01–0.03 µs at every size.

**§N2's statement is right, and its scope is too narrow.** §N2 and
`state-of-geng.md` §5.6 put the O(n) cost on explicit sends, a
`beam`-package concern. The second column says **a spawned process copies
everything its closure captures**. Under §BM1 that includes every child of
`Task.concurrent`, `race`, `map2`, `map3` and `andMap`. The last column is a
child's result travelling back to its scope. So **portable code pays it**:

```gren
Task.map2 Tuple.pair (lookup bigDict a) (lookup bigDict b)
```

On JavaScript this costs two lookups. On the BEAM it also costs two copies of
`bigDict`, 1.2 ms each at 100,000 entries, and nothing in the source shows it.
§BM1's fix, stepping a child in its parent until it first waits, takes the
cost away from children that never wait, because they are never spawned. A
child that waits still pays: a `map2` over two HTTP requests that both close
over a large value copies that value twice.

**Strings are the exception.** At 65 bytes or more a binary is refcounted
and shared, so it costs the same at 100,000 bytes as at 65. core's `Bytes`
is a binary as well (R2), so the same holds for it.

**What is published** (the C7-style table the question asks for):

| operation | `js`, `os` | `beam` |
|---|---|---|
| a send between processes | O(1) | O(size), except `String` and `Bytes` of 65 bytes or more |
| a child of `concurrent`/`race`/`map2`, per captured value | O(1) | O(size), once for each child that waits |
| a child's result reaching its scope | O(1) | O(size) |

## BM3 · Q1 · Exit signals

`probes.erl` measured what OTP does, and `survey_demo.erl` measured what the
prototype makes of it:

| situation | OTP answers |
|---|---|
| a process not trapping exits, linked to a foreign process that exits abnormally | it dies with the foreign reason (`boom`) |
| the same, the foreign process exits `normal` | it survives |
| a process trapping exits, parked in a `receive` for its own messages | the `{'EXIT', Pid, boom}` waits in its mailbox, unread |
| a monitor instead of a link | `{'DOWN', …, boom}` arrives as an ordinary message, and nothing propagates |
| `exit(Pid, kill)` on a process trapping exits | it dies `killed`, and nothing in it runs |
| a trapping child whose linked parent exits `shutdown` | the child reads `{'EXIT', Parent, shutdown}` |

**The rule the prototype runs, and the one this survey leans to:**

1. **A Geng process traps exits.** Otherwise a supervisor's `shutdown` kills
   it without running a single release handler. `Task.bracket`'s promise
   (D57) would then hold everywhere except under OTP, where Geng code on the
   BEAM would mostly run.
2. **An exit signal from the process's parent is a cancellation.** The
   prototype's fiber, owned by a process that exited `shutdown`, ran its
   release (`released held`). That is §N9.6's "scopes map onto links" made
   precise.
3. **An abnormal exit signal from any other linked process ends this process
   with the same reason.** That covers a child fiber that crashed and a
   foreign process that an extern linked in. This is Erlang's own default,
   kept on purpose: a crash is not a failure (P8, P9), and turning it into a
   failed `Task` would need an error value of the task's type `x`, which the
   runtime does not have.
4. **A `normal` exit from a foreign link is ignored**, as Erlang ignores it.
5. **A package that wants to watch a foreign process monitors it, and
   delivers the `'DOWN'` into a `Source` as a typed event.** The package
   types the event, so a foreign death becomes a value the program can
   handle. That is the whole answer to "what a fiber sees" for anyone who
   wants to see anything.

So the answer to Q1 is **its own process dying, unless the package chose a
monitor**. It is not a failed `Task`, and it is not a cancellation, except
when the process that exits is the fiber's own parent.

**One consequence changes behaviour from JavaScript.** In the prototype, a
foreign crash in one child of a `concurrent` spread up the tree: child, then
coordinator, then `main`, which exited with status 1. On the way, the
**sibling's release handler ran** (`released sibling`), because the sibling
saw its parent exit, and a parent's exit is a cancellation. On JavaScript a
crash ends the program through `uncaughtException` at the step that crashed
(§E18.7), so no release handler runs after it. No corpus case pins either behaviour. A crash is a crash on
both backends and the exit status agrees, so this can be recorded rather than
fixed. It is also the right behaviour for the case that matters on the BEAM:
**a crash ends whatever owns the fiber tree, not the VM.** Under `main`, that
is the program, with status 1 (§E18.7). Under a `gen_server` (§BM4), it is
that server, and its supervisor restarts it. Halting the VM on any Geng
crash, which is the only way to copy JavaScript exactly, would make Geng
useless under OTP.

**What `exit(Pid, kill)` means is OTP's, and it is not answerable.** A
supervisor with `brutal_kill`, or one whose shutdown timeout runs out, ends a
Geng process with no release handlers run. Nothing can change that, and the
BEAM backend's documentation says so.

## BM4 · Q3 · Erlang running a Geng function that returns a `Task`

**Erlang calls `geng_rt:run(Task)` in its own process, and gets back
`{ok, V}` or `{error, E}`.** Under §BM1 every Erlang process can host Geng
steps, because the step is a function and not a separate scheduler process.
So a callback does not need to be sent anywhere to run.
`geng_server.erl` is a `gen_server` whose `handle_call` is a Geng function
`Request -> State -> Task x { reply, state }`, and `survey_demo.erl` drives it:

| call | answer |
|---|---|
| `{add, 3}`, a callback running a `concurrent` of a `sleep` and a `succeed` | `6` |
| `{add, 4}`, with the state carried from the first call | `8` |
| `explode`, a callback whose `Task` fails with `refused` | the caller exits `{geng_failed, refused}`, and the server stops with that reason |

The `concurrent` inside a callback works because the scope's coordinator and
children are linked to the `gen_server` process, as they would be to any Geng
process. A failed callback `Task` becoming the server's stop reason is the
natural mapping, and the supervisor decides what happens next.

**What is left, and it belongs to the `beam` package, not the backend:**

- **Shutdown during a callback.** `run/1` does not know which process is the
  `gen_server`'s parent. If the server traps exits, a `shutdown` that arrives
  while a callback is waiting is taken as an abnormal link exit (§BM3, rule
  3). If it does not, the shutdown kills it outright. Either way the process
  exits without running releases. OTP's `proc_lib` records the parent
  as the first of `'$ancestors'`. The package's `gen_server` wrapper can pass
  that parent to `run`, which then treats its exit as a cancellation, as a
  fiber does. That wrapper is also the one place that sets `trap_exit` (rule
  1), so both belong to it.
- **What crosses.** The callback's request, reply and state cross as Geng
  terms. That is only safe if the BEAM backend promises a stable term shape,
  and it is §BM5.2's B7 question.

## BM5 · Q4 · What a `Source` is on the BEAM, and sending to a process

**F4's `make_ref()` does not work.** `probes.erl`:

| probe | OTP answers |
|---|---|
| a send to a plain `make_ref()` | accepted and silently dropped: a reference that is not an alias is not an address |
| an emit through `alias()` from another process | reaches the alias's creator |
| an emit after `unalias` | **dropped by the VM**, and the reader's mailbox stays empty |
| a process other than the creator waiting on the alias | receives nothing, and the message goes to the creator |
| a `receive` for `{geng, Alias, X}` with 0 / 1,000 / 100,000 unrelated messages queued ahead | 0.15 / 6.6 / 370 µs |

**The survey's first answer was an alias, and the corpus struck it.** An
alias is D71's `Source` exactly. It has one reader, an emit is a send to it,
and `unalias` is a close after which the VM drops every emit, with no
bookkeeping. The first draft of this section adopted it, with the one
restriction it brings: an alias delivers only to the process that created it,
so the draft proposed making "a `Source` is read by its creator" a portable
rule. A grep of every `Source.next` found that the restriction does not hold.
`accept/prim-coverage` line 335 reads a `Source` inside a `race` child:

```gren
Task.bracket Source.new Source.close (\src ->
    Task.race (Task.succeed "nothing arrived") [ Source.next src |> Task.map (\_ -> "an event") ])
```

That is also how a read with a deadline is written, `Task.race (Source.next
events) [ timeout ]`, and under §BM1 a `race` child is another process. So
the rule would forbid the one way to read with a timeout. The other ten
readers in the tree, six corpus cases and four `node` integration tests, read
in the creating process, and `node`'s `HttpServer` and `FileSystem` take a
`Source` without reading one. But one real idiom is enough to rule the
restriction out.

**The answer that stands: a `Source` is a process of its own**, holding
§E18.8's mailbox, which is a queue, at most one parked reader and a closed
flag. `emit` is a send to it. `next` is a request, answered from the queue or
parked. Its cancel unparks. `close` answers a parked reader with `Nothing` and
drops later emits. Any Geng process can read it. `geng_rt.erl` does this.
On the prototype it passes `source-fan-in`'s five mechanism rows and
`prim-coverage`'s row, and a deadline that passes leaves the next event for
the next read (`{deadline, {just, "late0"}}`). The cost is a hop: an emit and
then a `next` take **0.9 µs** a pair, against 0.15 µs for the alias. A `Source`
process that nobody closes outlives its creator. The prototype lets a closed
one exit when its creator does, and keeps an open one, because a fiber the
creator handed it to may still read it. JavaScript collects an unclosed
`Source` as garbage, so on the BEAM `Task.bracket Source.new Source.close` is
more than good style. **F4's BEAM row is corrected to this.**

**A mailbox backlog costs its reader O(n)** per `receive` (370 µs behind
100,000 unrelated messages). Under this design a Geng process receives only
its own wait answers, kills and exit signals, so a backlog can only be
something the runtime left behind. The prototype found one: **an answer to a
wait that is already over** stayed in the mailbox forever, because nothing
matches its token again. JavaScript ignores a late answer (D286). On the BEAM
the runtime has to receive it and drop it, or every later wait pays for it.

### BM5.1 · A `race` can take an event and throw it away, on every backend

`survey_demo.erl` raced a `Source.next` against a deadline 2,000 times, with
the emit spread across the deadline, and counted where the one event went:

| | lost | read in the race | read after it |
|---|---:|---:|---:|
| cancelling a parked `next` sends an unpark | 446–459 | 820–824 | the rest |
| cancelling is a handshake: the source puts back an event it had already handed over | **255–275** | 820–824 | the rest |

The handshake fixes what belongs to the runtime: an event the source has
handed to a reader that is being killed before it steps. What is left
belongs to `race`. **The reader child takes the event and finishes. The
deadline has already settled the `race`. A loser's result is discarded, and
this loser's result is the event.**

It is not the BEAM's. On the fork's JavaScript backend, all five targets, a
case whose extern settles the deadline and then emits, in one host callback:

```gren
Task.race (Source.next source |> Task.map describe) [ failThenEmit source "e0" ]
    |> Task.onError (\e -> Task.succeed ("race failed: " ++ e))
    ...                                   -- then close the source and read it
```

```
race = race failed: deadline
the event after the race = Nothing        -- e0 was taken by the loser
```

On JavaScript the window is one batch of §E18.3: the deadline's fiber queued
ahead of the reader that the emit woke. On the BEAM it is the time until the
coordinator's kill reaches the reader, with both running in parallel. **So the
defect is portable, and no scheduler can fix it without changing what `race`
means.** Go's `select` does not have it, because choosing a case and
receiving are one step. The fix has the same shape: a read with a deadline
that the source decides, something like `Source.nextWithin : Float -> Source
msg -> Task x (Maybe msg)`, so there is only one reader and nothing to
discard. That is a portable API, and a question for Gilbert (§BM12). Until it
exists, `Source.next` inside a `race` is documented as able to lose an event.

### BM5.2 · Q4 itself: Geng cannot emit

`Source` exports `new`, `next` and `close`. Only an extern's implementation can
emit. So no Geng process can send to another on *any* backend, and Q4 is a
portable gap more than a BEAM one. Two different things were being asked:

- **Geng to Geng.** The natural answer is an emit Geng can call. That is
  `concurrency-native.md` §N8's open question, whether the channel is a
  `Source` that has grown a `send`, and it is registered for Gilbert
  (§BM12), not decided here. On the BEAM it is a send to the `Source`'s
  process, at §BM2's cost. A `gen_server` with Geng callbacks does not need
  it, because its messages arrive as `handle_call` arguments (§BM4).
- **Geng to a foreign pid.** A `beam` package extern,
  `send : Pid -> msg -> Task x {}`, with the message crossing as a Geng term.
  That is safe only if the **term shape is stable**, which is `warts.md` B7.
  On JavaScript, D192 found that `--optimize` renames record fields and
  numbers constructor tags, so no record or custom type may cross. The BEAM
  backend has no reason to rename anything. Code size is not what it is
  optimizing, and atoms are interned. So it can promise that a record is a map
  keyed by its field names as atoms, and a constructor is a tuple headed by
  its name as an atom, in every build. **Leaning: it promises that**, and the
  promise is for `beam`-only packages. A declaration with both a `js` and an
  `erlang` row keeps D192's builder shape, because its JavaScript row still
  needs it. F3's custom-type row, "the tag must be a declared constructor",
  comes back for the Erlang row, because an Erlang implementation can now hand
  one in.

## BM6 · Q2 · Raw `spawn` in a `beam` package

The question conflated two kinds of process:

- **A foreign process**, running Erlang code. A `beam` package may start one
  however it likes: `spawn`, `spawn_link`, or a child under a supervisor. None
  of them runs a Geng `Task`, so D55's argument, that `spawn` throws away a
  task's error type, has nothing to act on. §BM3 is what a Geng fiber linked
  to one sees.
- **A Geng `Task` given a life of its own.** Here the survey leans to D55
  holding on the BEAM as everywhere else: **no unscoped spawn of a Geng
  task**. There is one structured way to do it, and OTP is what makes it
  structured: an OTP child whose body is `geng_rt:run` over a
  **`Task Never {}`**, started under a supervisor the program names. `Never`
  means the task has handled its own errors before it leaves Geng, which is
  what `main : Task Never {}` already asks of a program (P1). So no error
  type is thrown away, and a crash is the supervisor's to restart. That is
  `state-of-geng.md` §5.6's "a worker under an OTP supervisor is structured,
  just by OTP", with the one condition that makes it true.

`core`'s own `Process.spawn` (D248, `warts.md` X14) is outside this question.
It is a primitive every backend implements until the concurrency package
retires it. On the prototype it is `spawn_fiber`.

## BM7 · Q6 · Distribution and hot code loading

**Hot code loading, from `probes.erl`:**

| probe | OTP answers |
|---|---|
| after one reload, a process still looping in the old code is sent a closure the old code made | it runs, answering the old value (`1`) |
| the new module's closure | the new value (`2`) |
| purging the old version while a process still runs it | the process is killed (`killed`) |
| calling a closure made by the purged version | `badfun` |

OTP keeps two versions of a module, and loading a third purges the oldest,
killing every process still in it. R1 makes that a problem for Geng. A
specialized copy of a polymorphic function is compiled into its **caller's**
module, so a `Dict` change lives in every module that uses `Dict` at a type it
was specialized at. Reloading `Dict` alone would leave the callers' copies on
the old representation, so values built by two versions of the code meet in
one process. **Leaning: a module is not reloaded on its own. A running Geng
program is upgraded by replacing the whole build**, as an OTP release upgrade
replaces an application. This is stated as "not supported", which the
question asked to have written down.

**Distribution, from `dist.erl`**, with two named nodes on one host:

| probe | answer |
|---|---|
| a Geng `Dict` sent to the other node and back | equal |
| a closure run on the other node, which has the same build | `11` |
| the same, with a different build loaded and the old one still there as old code | `11`, since the old code serves it |
| the same, with only the different build left | `badfun` |

Data crosses nodes as it crosses processes, so §BM2's cost holds and nothing
else is new. A closure crosses as a reference to the code that made it, so it
**works only if both nodes run the same build**. A `Task` is mostly
closures. So a program sending tasks, or records with functions in them,
between nodes has to run one build on every node. **Leaning: distribution
stays OTP's, through the FFI, as §N8 says, with one rule of Geng's own:
every node runs the same build.** Checking the rule at connect time, for
example with a build hash compared when nodes meet, is a `beam` package's job.
It is not scheduled.

## BM8 · X23 · A stalled `main` on the BEAM

D263 exits 1 when `main` is waiting and nothing still running can answer it.
On node that is `beforeExit`: the event loop knows its handles and timers.
On the BEAM a `main` that nothing will wake is a process in a `receive`, and
the VM cannot tell that apart from one about to be woken:

- a `Source` is a process, and any process that holds its pid can emit.
  Nothing tracks who holds a term;
- a wait's answer can be called by whoever holds the answer function, which
  is a closure a foreign process may keep;
- `erlang:send_after` timers can be read by reference but not listed. We found
  no BIF in OTP 27 that enumerates a node's timers.

An approximation is possible: `main` is waiting, every Geng process is
waiting, and no foreign process, port or timer was ever started. But it would
be wrong exactly where it would be used, with a foreign process that holds a
`Source`. **Leaning: `accept/main-stalled-exit-status` is a BEAM divergence,
recorded with this reason.** On the BEAM a stall is a hang, and OTP's answer
to a stuck process is a timeout in whatever calls it. `ffi.md` F4's `os` row
answers the same question in the other direction: M3 can detect it, because
no host thread can emit.

## BM9 · Cancelling a fiber that is computing

§E18.5 takes a kill at once on JavaScript. That is only possible because the
victim is never running while someone kills it: there is one thread. On the
BEAM the victim may be in the middle of pure code on another scheduler. The
prototype takes a kill at the victim's next wait, which is the first point at
which anything it does can be observed, since every effect is a wait. So
nothing observable goes wrong. But a scope waits for its victims (D107), so it
waits for that computation to reach a wait:

| `race` of a 5 ms timeout against a fiber in a pure loop of 40,000,000 steps | answer |
|---|---|
| time until the `race` answered `{error, timeout}` | **43–49 ms** |

On JavaScript the same program answers no sooner, because the busy fiber holds
the only thread, and the timer cannot fire until it stops. So this is not a
regression. It is a place where the BEAM could do better and does not. The
backend can do better when it knows the victim has no release frame:
`exit(Pid, kill)` is then safe, and it is immediate. It has to know that
without asking the victim, which is busy. That is an optimization for the
backend to take or leave. It is recorded so that the latency is not mistaken
for a bug.

## BM10 · Q8 · What survives of `gren-beam/prototype.md`

`warts.md` X24 measured the prototype section by section on 2026-09-18, and
this survey reads it with that table and adds nothing to the verdicts. The
parts it stood on: §3.3's tuples for `Array` (here the `Array Int` rows of
§BM2), §5.2–§5.4's records as maps, constructors as tagged tuples and lambdas
as `fun`s (the terms `msg_cost.erl` and `dist.erl` send), and §8's
verification plan, whose layer 3 is `harness/run.py`. Two things this survey
adds to it, not strikes from it:

- The prototype's `Task` design is Gren's kernel scheduler. It is struck with
  §6.5's kernel scope, and §E18 is what replaces it.
- It leaves the term shape to the backend. §BM5's leaning, a stable shape
  promised to `beam` packages, is a new obligation on its §5.2–§5.4, which
  had nothing to promise because nothing crossed.

## BM11 · Held to the JVM (D173)

Each leaning that is portable, and not the BEAM backend's business, is held to
`jvm.md` §V5:

| leaning | portable? | JVM |
|---|---|---|
| a Geng process is an Erlang process (§BM1) | no, a BEAM mechanism | — |
| a crash ends whatever owns the fiber tree, with sibling releases (§BM3) | the exit status is. Which releases run is left unspecified | a virtual thread per fiber gets the same shape: a failure propagating to the scope's owner |
| a `Source` is §E18.8's mailbox as an object of its own, readable from any fiber (§BM5) | it is the specification already | a synchronized queue. Holds |
| a read with a deadline that the source decides (§BM5.1) | **yes**, if taken | the queue's own timed poll. Holds |
| a `send` Geng can call (§BM5.2) | **yes**, if taken | an offer to that queue. Holds |
| a stable term shape for `beam` packages (§BM5.2) | no, the BEAM's FFI | — |
| no unscoped Geng spawn in a `beam` package (§BM6) | D55 restated | — |
| upgrade the whole build, same build on every node (§BM7) | no, the BEAM's | — |

None fails the check.

## BM12 · What blocks the work, and the steps

**For Gilbert.** These are decisions, each with the survey's leaning:

1. **The mapping** (§BM1). A Geng process is an Erlang process, with the
   in-parent fast path left to the backend. *Leaning: yes.* Everything below
   assumes it.
2. **The exit-signal rule** (§BM3). Fibers trap exits. A parent's exit is a
   cancellation. Any other abnormal link exit ends the fiber with that
   reason. Foreign deaths are watched with monitors into a `Source`. A crash
   ends whatever owns the fiber tree, not the VM. *Leaning: take it as
   written.*
3. **A read with a deadline that cannot lose an event** (§BM5.1). `race`
   around `Source.next` loses an event on every backend today, and JavaScript
   loses it too. The fix is a primitive that makes the source decide, such as
   `Source.nextWithin`, or else a documented warning. *Leaning: the
   primitive, portable, built before the BEAM backend.* On the BEAM the window
   is wide, and the handshake of §BM5.1 is only half the fix.
4. **Geng-to-Geng send** (§BM5.2). Give Geng an emit it can call, which is
   §N8's channel question, or leave Geng unable to send until the concurrency
   package. *Leaning: not before the backend needs it.* A `gen_server` with
   Geng callbacks does not need it, because its messages arrive as
   `handle_call` arguments.
5. **A stable term shape on the BEAM** (§BM5, `warts.md` B7), promised to
   `beam`-only packages. *Leaning: yes.*
6. **Supervised Geng tasks are `Task Never {}`** (§BM6). *Leaning: yes.*
7. **"Not supported"**: reloading a single module, and nodes running
   different builds (§BM7). *Leaning: write it down as that.*
8. **`main-stalled-exit-status` is a BEAM divergence** (§BM8). *Leaning: yes,
   recorded with the reason.*

*Answered 2026-09-19: items 3–8 are D367–D372 (§BM14). Items 1 and 2 were
replaced after §BM13's measurements by D375 and D376.*

**The steps, in order**, of which only the first is independent of the
answers:

1. **X20's driver seam.** Haskell frontend, then the wire, then the pass
   program, then the wire, then the backend. The harness gets a two-stage
   build. This was registered as M2's first code, and nothing above changes
   it.
2. **§BM5.1's lost event, portable.** A corpus case that pins it: the
   `failThenEmit` shape above, expecting the event to survive, and failing
   today on all five fork targets. Then item 3's primitive, if it is taken.
   F4's BEAM row is corrected in the same step, from `make_ref()` to a process
   holding the mailbox.
3. **The BEAM runtime module**: `geng_rt` grown into §E18 in full. That means
   `task_spawn`/`task_kill`, `main`'s three endings, D286's late-answer rule
   with stale answers dropped from the mailbox (§BM5), and the unpark
   handshake (§BM5.1). It is written as an ordinary Erlang module (F7), with the
   `survey_demo` rows as its first tests.
4. **`erlang` rows for `core`'s ten externs** (`warts.md` X1), and the Erlang
   extern shape: a `Task` extern is a BINDING's start function, as in the
   prototype, so its arity is the arguments plus one answer function (the
   count `ffi.md` F1 leaves to each language).
5. **The backend proper**, from the post-pass Core X19 put on the wire.

## BM13 · Q5 again: the second mapping, measured

Gilbert accepted §BM12's eight on 2026-09-19 and asked, of Q5, whether the
cost can be made smaller. It cannot be made smaller while children are
processes. The BEAM copies anything that reaches another process's heap, and
nothing in OTP 27 lets two processes share a term, apart from refcounted
binaries (§BM2). So the lever is how many children are processes at all.

**`bench/beam-survey/geng_gt.erl` is §E18 as JavaScript runs it, once per
Erlang process.** The Geng processes of one tree are green threads inside the
Erlang process that runs the tree. It keeps a run queue, drains it in
batches, parks a wait on a token, and answers a kill with the task the
cancellation leaves (§E18.3–§E18.6), with the state in the process
dictionary. An Erlang process is started only for:

- a child of **`Task.parallel`** (§BM14, D373), which is a scheduler of its
  own;
- a helper that answers a wait, such as a timer;
- a `Source` (§BM5).

`gt_demo.erl` is `survey_demo.erl` with the module renamed, so both mappings
answer the same rows. `compare.erl` runs the same trees through both.

**The corpus's rules hold** on the second mapping as on the first:
`bracket-release-on-failure`, `concurrent-cancel-waits`, `task-race`,
`bracket-nested`, `source-fan-in`'s five rows, `prim-coverage`'s `race` child
and the `gen_server` rows all come out the same. Two rows differ, and in both
the second mapping behaves as JavaScript does:

| row | one process per fiber | green threads |
|---|---|---|
| a foreign crash in one child of a `concurrent` | status 1, **and the sibling's release ran** | status 1, no release ran |
| a `race` of a 5 ms timeout against a fiber computing for 40 ms | the timeout wins, at 43–49 ms | the busy fiber holds the tree, and its result wins at 49 ms |

**The costs**, in µs unless marked. Each row ran in a fresh process after a
warm-up, and each figure is the range over two runs:

| | one process per fiber | green threads | JavaScript |
|---|---:|---:|---:|
| `map2` of two `succeed`s | 4.7–5.3 | **1.8–2.0** | 1.87 |
| a child of a 10,000-child `concurrent` | 3.1–3.2 | 1.5–1.6 | — |
| an `andThen` step | 0.25 | 0.37 | — |
| `map2` of two lookups into a captured 10-entry `Dict` | 6.8–7.4 | 2.2 | — |
| `map2` of two lookups into a captured 100,000-entry `Dict` | **5,570–5,700** | **4.4–4.6** | — |
| the same, each child waiting before its lookup | 5,610 | 5.9–7.1 | — |
| `Task.parallel` of the two lookups | — | 2,730–2,930 | — |
| eight children computing 50,000,000 steps each, `concurrent` | 73–86 ms | 435–441 ms | — |
| the same eight, `Task.parallel` | — | 86–88 ms | — |

**The captured `Dict` is the row that answers the question: 1,200 times
cheaper**, because nothing leaves the process. The copy has not gone away.
`Task.parallel` pays it, 2.7–2.9 ms, and eight CPU-bound children gain five
times over `concurrent` on sixteen schedulers. The difference is that the
program asked for it at that call. The `andThen` step is slower because the
prototype keeps its state in the process dictionary. A backend can pass that
state as arguments instead; this survey does not measure it.

**What the second mapping costs:**

- **No parallelism without `parallel`.** `concurrent`, `race` and `map2`
  interleave on one scheduler, as they do on JavaScript. No portable program
  can rely on anything else today, since JavaScript has no parallelism.
- **A blocking extern blocks its tree.** An Erlang `Task` extern must answer
  through its answer function, not block: a `gen_server:call` inside one would
  stop every fiber in the tree. The runtime gives extern authors a helper that
  runs a blocking call in a helper process, at one copy of its arguments and
  result. That is F1's "a call that blocks its process" answered as "not in
  the scheduler's process".
- **§BM3's exit rule changes unit.** The Erlang process that traps exits is
  the one hosting a tree, not each fiber. Its parent's exit cancels the whole
  tree, and an abnormal exit from anything else linked to it ends the whole
  tree. A foreign crash therefore takes the crashing fiber's siblings with it
  unreleased, as a crash does on JavaScript (the first row above).
  `Task.parallel`'s children are linked to their owner, as §BM3's fibers were.

What stays the same: `geng_rt:run`/`geng_gt:run` in a `gen_server` (§BM4),
supervised `Task Never {}` (§BM6), the `Source` process (§BM5), and every
answer in §BM7 and §BM8.

**The lost event of §BM5.1 is unchanged in kind.** `survey_demo`'s stress row
now spreads the deadline independently of the emit, so that both orders
happen on both schedulers. Before, only the emit was spread, and the first
mapping's slower setup decided most outcomes. On that spread the first mapping
loses 69 events in 2,000, and the second 109–113, because an answer that
arrives while the scheduler is busy joins the batch that settles the `race`.
The count measures the spread, not a rate. D369's primitive is still the fix.

**Recommendation: the second mapping replaces §BM12 item 1**, with `Task.parallel`
as the one place fibers become processes, and §BM3's rule restated for the
hosting process as above. Portable code then costs on the BEAM what it costs
on JavaScript, and the O(n) copy is paid only where a program asked for
cores. Gilbert accepted item 1 before these numbers existed, so this is his to
confirm (§BM14). *He did: D375.*

## BM14 · The decisions, 2026-09-19

Gilbert's answers to §BM12, and the two that came out of §BM13's discussion:

**§BM12 items 1 and 2**, the process mapping and the exit rule, were accepted
as written. §BM13 then measured the alternative, and Gilbert chose it the same
day. So items 1 and 2 are D375 and D376 below, and §BM1's "keep it" and §BM3's
per-fiber rule are superseded. Both sections are left as written.

**D375 · On the BEAM, the Geng processes of one tree are green threads in the
Erlang process that runs it** (§BM13). That process runs §E18's scheduler as
JavaScript does: run queue, batches, wait tokens, and cancellation that
answers a task. `concurrent`, `race` and `map2` copy nothing. An Erlang
process is started only for a child of `Task.parallel` (D373), which runs a
scheduler of its own; for a helper that answers a wait; and for a `Source`
(§BM5). An Erlang `Task` extern answers through its answer function and does
not block. A blocking call goes through the runtime's helper, which runs it
in a helper process.

**D376 · Exit signals, per hosting process** (§BM3 restated for D375). The
Erlang process that hosts a tree traps exits. An exit signal from its parent
cancels the whole tree, and release handlers run. An abnormal exit signal
from any other linked process, whether a `parallel` child that crashed or a
foreign process an extern linked, ends the hosting process with that reason
and takes its tree with it unreleased, as a crash does on JavaScript. A
`normal` exit is ignored. A package that wants to watch a foreign process
monitors it and delivers the `'DOWN'` into a `Source`. A crash ends whatever
owns the tree: under `main` the program, with status 1; under a `gen_server`
that server. `exit(Pid, kill)` runs no release handlers, and nothing can
change that.

**D367 · The BEAM backend promises a stable term shape to `beam`-only
packages** (§BM5.2, `warts.md` B7). A record is a map keyed by its field names
as atoms. A constructor is a tuple headed by its name as an atom, or the bare
atom for a nullary one. The shape is the same in every build. A declaration
with a `js` row keeps D192's builder shape. F3's custom-type row applies to
the `erlang` row.

**D368 · A Geng task supervised by OTP is a `Task Never {}`** (§BM6). A
`beam` package starts foreign processes as it likes. It starts a Geng task
outside a scope only as an OTP child whose body runs a `Task Never {}`, so no
error type is thrown away. D55 is otherwise unchanged.

**D369 · A read with a deadline is a primitive, portable, and built before
the BEAM backend** (§BM5.1). *Superseded by D377.* `race` around `Source.next` can lose an event on
every backend, JavaScript included. The source itself decides between an event
and the deadline, so there is one reader and nothing to discard. The name and
signature are the building step's; `Source.nextWithin : Float -> Source msg
-> Task x (Maybe msg)` is the working shape. Until it exists, `Source.next`
inside a `race` is documented as able to lose an event.

*D369 is superseded by D377 below, the same day.*

**D370 · Geng-to-Geng send waits until the backend needs it** (§BM5.2). No
emit Geng can call is added now. §N8's channel question stays open, and a
`gen_server` with Geng callbacks does not need one.

**D371 · Written down as not supported on the BEAM:** reloading a single
module while a program runs, since R1 compiles its specialized copies into
its callers, and nodes that exchange closures or tasks while running
different builds (§BM7). A running program is upgraded by replacing the whole
build.

**D372 · `accept/main-stalled-exit-status` is a BEAM divergence**, recorded
with §BM8's reason. A stalled `main` hangs on the BEAM.

**D373 · `Task.parallel` joins `core`'s `Task`** beside `concurrent`:

```gren
Task.parallel : Array (Task x a) -> Task x (Array a)
```

It has `concurrent`'s contract: results in argument order, the first failure
cancels the siblings, and nothing answers before every child's release
handlers have run. It differs only in where the children run, which is a
promise about cost, not about meaning. On the BEAM each child is a process of
its own, may use another core, and copies what it captures and what it
answers. On JavaScript, and on native at M3, it **is** `concurrent`. Purity
means no program can tell them apart except by timing. So a call site says
whether it wants cores and accepts the copy. That makes a platform switch
unnecessary for this choice. A variant that took an options record on
`concurrent` was rejected: it adds an argument to the common case for the sake
of the rare one, and it is harder to see when reading the code. The pure
`Array.parallelMap : (a -> b) -> Array a -> Array b`, split per scheduler and
not per element, is deferred until a program needs it. It raises a worker's
crash and the splitting policy, which `Task.parallel` does not. Held to the
JVM (`jvm.md` §V5): `parallel` is platform threads there, and it holds.

**D374 · No per-platform source files.** Go's `foo_linux.go` convention, as
`_js.geng` and `_beam.geng`, is not adopted. `ffi.md` F1 rejected a
sibling-file convention for externs: gating becomes a matter of which files
exist, and a misspelled suffix fails late or silently. Go adds a reason of its
own. A file for another platform is not type-checked on this one, so it rots
where CI does not build it, and Geng's premise is one program checked on
every backend. Per-platform code stays where it is: an `@extern` row per
language, with a Geng body where one serves (F1, D222), and a package's
declared `runtime` (D24, D320).

**D377 · The lost event is fixed by a scheduler rule, not a primitive.
Supersedes D369.** *Killing a process that holds an unread `Source` answer
returns the event to the front of that source's queue.* §BM16 has the
measurement. D369 rested on "no scheduler can fix it without changing what
`race` means", which is true only of the mapping D375 rejected. A `Source`
answer is a node the scheduler can recognize, so `Source.next` inside a `race`
loses nothing on a scheduler that steps a whole tree, which is JavaScript's and
D375's. The rule goes into §E18.8 and the JavaScript scheduler, with a corpus
case in `failThenEmit`'s shape (§BM5.1). `Source.nextWithin` may still come as
a convenience, but correctness does not need it. What the rule does not cover
is not a loss: a child that read an event and finished, in a scope that then
fails, had its result discarded with the rest, as the program's failure
discards every result.

## BM15 · `Platform`: registered, not built

Came out of the same discussion. An author may still want a program to choose
by platform where the choice is not about intent, for example a data
structure tuned for one host. D374 rules out files. The shape that fits the
rest of the design is **a constant the compiler folds per build**:

```gren
module Platform exposing (Target, target, isBeam, isJs, Runtime, runtime)

target : Target        -- the build's target, a constant
runtime : Runtime      -- the build's runtime, on D24's axis
```

```gren
when Platform.isBeam is
    True -> beamShaped
    False -> portable
```

Unlike Go's files, **both branches are type-checked on every build**, so
neither rots, and the one not taken is removed before code generation. The
dead branch has to go before D320's extern gate, or an `erlang`-only call in
it would refuse a JavaScript build. That is an ordering constraint on the
passes, which X20's driver seam defines. `Target` is opaque with predicates,
not an exhaustive custom type, so a new target breaks no `when`. That is
`jvm.md` §V5 item 5 applied to a library type.

**What it costs, and why it waits:** D331 says values are the same on every
platform. A program that prints `Platform.target`, or branches to anything
that is not equivalent, differs by platform by construction, and the
differential harness has to be told which cases do. Nothing can enforce "use
it only to choose between equivalent things". It would be a documented rule,
as `concurrent`'s interleaving is. So it is **registered, not built**. The first
library that needs it is the evidence for its shape, and D373 has already
taken the case that prompted it.

## BM16 · The lost event, taken apart

§BM5.1 counted events lost by `race (Source.next s) [deadline]` and put the
rest down to what `race` means. Taken apart, the losses are of two kinds:

1. **Answered, not stepped.** The source hands the event to the parked reader,
   whose wait is answered and who is queued. Before the reader's turn, the
   deadline settles the `race` and kills it. Nobody read the event. This is
   the JavaScript case (`failThenEmit`): the deadline's fiber and the reader
   are woken in one batch, with the deadline first. §BM5.1's handshake covered
   only the part where the answer had not reached the reader yet.
2. **Stepped, and discarded.** The reader completes its `next` and finishes on
   another core while the deadline settles the `race`. The event is in a
   loser's result, and `race` discards that. Only a mapping that steps one
   `race`'s children in parallel has this case, and D375 does not: its
   scheduler kills the reader in the same step that settles the `race`, so
   the reader is never beyond case 1.

Case 1 is fixed by giving the event back. The source answers with a node of
its own, `{source_answer, Source, V}`, which a step reads as `Just V`. A kill
that finds a process whose root is still such a node sends `V` back to the
front of the source's queue. `geng_gt.erl` and `geng_rt.erl` do this, and
`survey_demo`'s stress row, with the deadline spread independently of the
emit:

| | lost | read in the race | read after it |
|---|---:|---:|---:|
| one process per fiber, handshake and give-back | 65–70 | 1,409–1,419 | the rest |
| green threads (D375), handshake and give-back | **0** | 975–990 | the rest |

The first row's losses are all case 2. That mapping was already rejected for
Q5's cost, and this is a second reason. D377 records the rule.
