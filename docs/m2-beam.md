# M2 · The BEAM survey

Status: **survey, written 2026-09-19, before any backend code; §BM12's
decisions taken the same day (§BM14), the process mapping replaced by §BM13's
(D375).** The
questions come from `open-items.md` ("M2 — the BEAM survey") and
`state-of-geng.md` §5.6. The answers were measured on OTP 27 (erts 15.2, 16
schedulers), with the programs in `bench/beam-survey/`, against `main` at
18d4eef. As with `m1b-int.md` §I1–§I9, these sections stay as written when the
work lands below them.

*Checked against the tree on 2026-09-22, with the backend and M2's interop
half built (`c99c794`). The survey stays as written and §BM19 onward stays the
record of each commit as it landed, so what a re-check moves is only a number a
reader would take as current rather than as measured on its day; each one is
marked where it stands. **§BM33 is where the backend is now.** The second half
of M2 — Erlang calling Geng, the `geng/beam` package, and what crosses the
boundary — is `m2-interop.md`, which carries this backend's story from D399 on.*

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

*All five are built: step 1 in `m2-seam.md` §DS6.1–§DS6.9, step 2 as D377
(§BM16), and steps 3 to 5 as §BM19's six commits with §BM20.3's list after
them.*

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
atom for a nullary one. *Amended by D443 (`m2-beam-toptier.md` §TT15.5): a
constructor whose one field is a closed record is one flat tuple, the atom and
the record's fields in alphabetical order.* The shape is the same in every build. A declaration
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

## BM17 · The backend, measured before it is written

Status: **written 2026-09-20, before any backend code.** §BM12 listed five
steps and three have moved under it. Step 1, X20's driver seam, is built
(`m2-seam.md` §DS6.1–§DS6.9): the build is four processes and one of them is a
Geng program reading `Geng.Core`. Step 2, the lost event, is done, and not as
§BM12 expected — D377 is a scheduler rule rather than a primitive, and
`accept/source-race-give-back` pins it. Step 3 named `geng_rt`, which is the
mapping D375 rejected, so the runtime to grow is `geng_gt`. What is left is
that runtime, the `erlang` extern rows, and the backend. This section measures
all three against the tree as it stands, so that the work can be cut into
commits that each leave the ten gates green.

The measurements are of the fork at `0787aebb` and geng-lang at `365edc7`.

Governing decisions, all taken before this section: **D1** and `core.md` C11
(the BEAM backend is Geng reading serialized Core), **C3** (n-ary Core, the
dual-entry scheme), **C4** (the BEAM skips the decision-tree pass), **C7** and
`core.md` (`Array` is a flat tuple), **R2** and **R2.1** (records are maps,
constructors tagged tuples, `Int` a masked integer), **A1** (`Float` is
`float() | nan | infinity | neg_infinity`), **A8** (`Float32` rounds through
`<<X:32/float>>`), **D30** (the mask costs ~1.5× on arithmetic-dominated code
and ~1.1× where 32-bit semantics are wanted), **§Z2** (a string is a UTF-8
binary and a codepoint index is O(n)), **D350**/`m1b-bracket.md` §E18 (the
scheduler's specification), **D367** (the stable term shape), **D375**/**D376**
(green threads in the hosting process, exits per hosting process), **D377**
(the give-back rule), **D320** (the target gate), `ffi.md` **F7** (no kernel
splicer).

### BM17.1 · What a backend is, measured

The JavaScript backend, which is the only one, is `compiler/src/Generate/`:

| file | lines | what |
|---|---:|---|
| `CoreJS.hs` | 447 | the fold over `_progLinked`, the helper preamble, the exports trie, `shortenFieldNames` |
| `CoreJS/Expression.hs` | 900 | expressions: literals, records, the three constructor shapes, currying, calls, joins and tail-call loops |
| `CoreJS/Extern.hs` | 381 | `src/Ext/*.js` splicing, the wrapper built from `Core.Extern.Signature`, F3's marshalling, 80 lines of raw JS |
| `CoreJS/Prim.hs` | 1,513 | the prim table **and** the scheduler: `prim` dispatches on the nine groups, and 800 of the 1,513 lines are raw JavaScript, `taskHelpers` alone about 520 |
| | **3,241** | |

and the JavaScript-only support it stands on — `JavaScript/Builder.hs` 740
(the JS AST and its printer), `Name.hs` 306 (`$author$project$Module$name`,
the reserved-word tables), `Functions.hs` 120 (`F2`–`F9`/`A2`–`A9`, 103 lines
of raw JS), `Literal.hs` 72 — and the output shaping, `SourceMap.hs` 200,
`VLQ.hs` 52, `Html.hs` 58, `Node.hs` 36, `Mode.hs` 28. **About 4,850 lines in
all, of which roughly 880 are literal JavaScript text.**

**About 3,400 of those 4,850 are JavaScript's own** and a second backend
reproduces none of it: the JS AST and printer, the `$`-mangling, the curry
runtime, source maps, the HTML and node wrappers, field shortening, and the
880 lines of embedded JS. What is left — **about 1,450 lines** — is the shape
every backend has: the fold over the emission list, the record and constructor
representation, the prim dispatch on the group, the scheduler's *semantics*,
the extern wrapper built from a signature, and joins and tail calls.

That is the size to expect, in Geng rather than Haskell, and it is smaller on
the BEAM for three reasons this section measures: no printer (Erlang source is
text with parentheses), no curry runtime (`fun/1` chains, C3), and no emitted
scheduler (§BM17.4).

### BM17.2 · What the driver does today that the backend must do for itself

`Core/Program.hs` is 557 lines and is **not** in the backend: `link`,
`chooseExterns`, `Core/Refs.hs` (244), `Core/Order.hs` (77) and
`Core/Extern.hs` (200) are the compiler's, and `Generate.hs` calls them before
`CoreJS.generate`. A Geng backend outside the Haskell binary cannot call any
of them. What it actually needs of them is less than the line count suggests:

| what `link` produces | does the BEAM backend need it |
|---|---|
| the reachable set, walked from the roots | **yes** — see the measurement below |
| `_progLinked`, dependency-ordered groups (C14) | **no.** Erlang functions may be defined in any order within a module and modules are loaded independently, so nothing has to be sorted. C14 exists because a JavaScript `var` has to be assigned before it is read |
| `_progFields`, every record field reachable code names | **no.** R2's maps are keyed by the field's own atom and `--optimize` shortens nothing on the BEAM |
| `_progKernels` and the kernel map | **no.** There is no BEAM kernel (F7); what JavaScript reaches through a kernel chunk, the BEAM reaches through a prim, a Geng body or an `erlang` row |
| `_progMissing` | **yes, and more than JavaScript needs it** — §BM17.8 makes it how progress is measured |
| `chooseExterns language` | **yes.** An extern with an `erlang` row is that row; one without is its Geng body (D222), and one with neither never gets past D320's gate |

**The reachable set is not optional, and here is the number.** A stage
directory `Core.Stage.write` leaves for one corpus case holds **75 modules and
1.3 MB** — every module of every package the workspace resolves, `node`,
`crypto`, `stream` and `url` included, reached or not. The program the JS
backend then emits for that same case, `accept/bracket-nested`, is **28
bindings**. Across the corpus's 131 link goldens the emitted program is 3
bindings (`main-exit-status`) to 815 (`prim-coverage`), **median 98**. So a
backend that emitted its input would emit one to two orders of magnitude more
Erlang than the program is, and `erlc` would compile all of it, 131 times over.
The walk is `Core.Program.link`'s, at binding granularity, over `Geng.Core`,
and `Core/Refs.hs` is the thing to port.

### BM17.3 · The emitted Erlang: what is already decided, and what is left

Almost all of it is decided, in five documents, and `gren-beam/prototype.md`'s
standing sections say the rest. Gathered, with what Geng changes:

| | decided by | on the BEAM |
|---|---|---|
| record | R2 | a map keyed by the field's name as an atom, `#{name => …}`; update is `R#{age := V}` because the key provably exists |
| constructor | R2, D367, D443 | a tuple headed by the name as an atom, `{just, X}`; the bare atom for a nullary one; one flat tuple, `{named, By, Label}`, when its one field is a closed record (D443) |
| `Array` | C7, `core.md` | a flat Erlang tuple: `element/2` O(1), `setelement/3` O(n), which is the cost model `core.md` publishes |
| `Int`, `UInt32`, `Int64`, `UInt64` | R2.1, D2, D30 | an integer masked to the width after every operation |
| `Float` | A1 | `float() \| nan \| infinity \| neg_infinity`, every primitive guarding with `is_float/1` and classifying `badarith` |
| `Float32` | A8 | a float rounded through `<<X:32/float>>`, plus A1's sentinels |
| `Char` | C8 | an integer codepoint |
| `String` | §Z2, D608 | a UTF-8 binary, or past T bytes two parts `{gs, Rev, Back}` with the front reversed (`m3-sweep.md` §SW17); a codepoint index costs a scan |
| `Bytes` | R2, F7 | a binary |
| function arity | C3, prototype §3.6 | the dual entry: `f/N` holds the body, `f/0` answers the curried `fun/1` chain. They cannot collide, because Erlang keys on name *and* arity |
| `case` | C4 | real `case … of` clauses; the BEAM does not run the decision-tree pass |
| tail calls | `Core/Pass/TailCall.hs` | the BEAM does not run the tail-call pass either; a self or mutual tail call is a call |
| a join point | C15, prototype §5.5 | a `fun` bound before the `case` that jumps to it |
| crash | `core.md`, prototype §3.8 | `erlang:error/1` with the Core `Crash` as the payload |

**Naming.** The prototype's `author@project@Mod@Sub` needs one change, because
a Geng package name is `core`, `app` or `github.com/geng-language/node` and
not an author-project pair. `Gren.Package.escapedSegments` already maps a
package to a list of segments over `[A-Za-z0-9_]` — `_`→`_u`, `.`→`_d`,
`-`→`_h`, split on `/` — and `Core.Dump.baseName` joins them with dashes to
name a `.corepb`. **Join them with `@` instead, append `@`, and append the
module path with `.`→`@`:**

```
core           + Basics          ->  core@Basics
app            + Harness.Runner  ->  app@Harness@Runner
github.com/geng-language/node + FileSystem.Path
                                 ->  github_dcom@geng_hlanguage@node@FileSystem@Path
```

It is injective because `escapedSegments` is and because neither an escaped
segment nor a module name contains `@`, and it needs no quoting, because an
escaped segment is `[A-Za-z0-9_]*` and a package name starts lowercase.

**Function names are quoted when they have to be, and never mangled.** Core
names include Erlang keywords — `core`'s `Basics.and`, `or`, `xor`, `not` —
and names no atom can spell unquoted, because specialization writes
`String.$i$Appendable$String$append`. An Erlang quoted atom holds any
characters and is the same atom as the unquoted spelling, so the rule is:
emit bare when the name matches `[a-z][A-Za-z0-9_@]*` and is not a keyword,
and quote otherwise. Nothing is renamed, so a `-spec` and an Erlang caller
name what Core names. The one hazard is the 255-byte atom limit, which
specialization can reach; prototype §3.1's truncate-and-hash is the answer and
it wants a measurement before it is written.

**The one thing the prototype decided and this project had not** is §3.7's
three tiers for top-level values: a compile-time constant becomes an Erlang
literal, everything else a memoizing `f/0` over `persistent_term`, and an
`Opt.Cycle` a thunk that raises rather than looping. Geng has
`Module.defsRec` for the third. The second is a real cost — `persistent_term:put`
triggers a global scan — and `core`'s `Unicode.Tables` and `String.Ryu.Tables`
are exactly the values that make it matter. §BM17.7 leaves it open, to be
measured when there is a program to measure.

### BM17.4 · The runtime is a module, not emitted code

`warts.md` X5 says "the scheduler is emitted JavaScript", and about 500 of
`CoreJS/Prim.hs`'s lines are it. **On the BEAM it is an ordinary Erlang module
that every program calls**, because Erlang has modules and a `.beam` file is
loaded once. `bench/beam-survey/geng_gt.erl` is that module at 328 lines: it
is §E18.1–§E18.8 already — the six node kinds, the frame stack, the batching
drain, the wait token and D286's late-answer drop, cancellation that hands
back a task, the two scopes, `Task.parallel`'s remote scheduler, the `Source`,
and D377's give-back. `gt_demo.erl` (232 lines) holds it to the rules the
corpus pins.

What it is not yet: it keeps its state in the process dictionary, which §BM13
measured as the reason its `andThen` step is 0.37 µs against `geng_rt`'s 0.25,
and it has no `main` ending (§E18.7), no `Console`, no timers past `sleep/1`,
and no prims. Growing it is §BM12's step 3 and is a commit of its own, and
D254 still binds it: a helper the runtime provides may not name a Geng value,
which is why §E18.8's `next` answers an array.

D375 puts one more thing on it that JavaScript's does not have: **a blocking
Erlang call runs in a helper process.** An `erlang` `Task` extern answers
through its answer function; a `gen_server:call` inside the scheduler's
process would stop every fiber in the tree. The runtime gives extern authors
that helper, at one copy of the arguments and the result (§BM2).

### BM17.5 · Where the backend lives, and what runs it

**It is a Geng package in this repository, with a program beside it.** D1
makes it Geng; `packages/core-wire` is the precedent for compiler machinery
living here rather than in the fork, and `harness/core-pass/Main.geng` is the
precedent for the program that drives it. The fork already takes
`packages/stream` and `packages/url` as `[sources]` paths, so the day
`geng make` runs the backend itself, the fork adds one more row and imports
the package — nothing moves.

Against putting it in the fork: the fork is a Haskell project with a Geng
front end, and a backend there would be rebuilt through `build_front_end.sh`
on every edit, where a package here is built by the harness in seconds and
gated here, beside the documents that specify it.

**What runs it is already in this repository.** `devbox.json` pins
`erlang@27`, and `.devbox/nix/profile/default/bin` has `erl`, `erlc`,
`escript` and `dialyzer`; `erl` answers `otp=27 erts=15.2`. So a `geng-beam`
harness target needs no checkout outside this one — `bench/beam-survey`'s
`~/prj/gren-beam` incantation was the survey's and is not the backend's.

**How a build is driven, in three steps and later in one.** While the backend
is being written it is the harness's, exactly as `geng-hs-staged` is
(§DS6.7): `geng make` with `GENG_STAGE_WRITE=passed:dir`, then the backend
program over that directory, then `erlc`, then `escript` or `erl -noshell`.
When it compiles the corpus, `backendFor Target.Beam` stops being `Nothing`
and becomes a handoff: the Haskell driver runs the stages, writes the passed
Core where the front end told it to, and stops; the front end, which is Geng
and already spawns `GENG_BIN`, reads the directory and emits. That is one row
in the fork and no change to the seam, which is what the seam was for.

### BM17.6 · The corpus a BEAM target can run: 106 of 131

*Re-measured 2026-09-22, and the shape of the answer held. The corpus is **138**
accept cases now; **25** of them name a JavaScript-only feature, which is the
same six features at the same counts this section lists, so every one of the
seven cases added since runs on the BEAM. Of the 113 left, **111 pass and 2
diverge** — `bytes-widths` (A1, §BM19.9) and `main-stalled-exit-status` (D372,
§BM19.10) — and **none is skipped for the backend**. The 68 reject cases are 62
on this target and 6 skipped for the same JavaScript-only features.*

Of the 131 accept cases, **25 name a JavaScript-only feature** — `extern-js`
(12, which are the 12 that are also `extern`), `node` (11), `stream` (5),
`crypto` (3), `crypto-unreleased` (1) and `filehandle-metadata` (1), with
overlaps — and a `geng-beam` target skips them the way every target skips what
it does not provide. **106 remain**, the three `protobuf-runtime` cases among
them, since `geng/protobuf` is portable Geng. Their emitted programs run from
13 bindings to 815.

The smallest are the useful order to build in:

| case | bindings | shape | wants |
|---|---:|---|---|
| `bracket-release-on-failure`, `concurrent-cancel-waits`, `task-race` | 13 | task | the scheduler, `Console` |
| `debug-todo` | 26 | main | `ECrash Todo` |
| `bracket-nested` | 28 | task | the scheduler |
| `console-write` | 36 | main | the `Console.write` extern, and nothing else |
| `char-predicates-ascii` | 37 | pure | `inspect`, `Char` prims |
| `eq-deep-chain` | 40 | pure | classes, `inspect` |

`console-write` is the tracer bullet: 36 bindings, one extern, one string
literal, and `main`'s first ending.

The 55 reject cases are refusals, and almost all of them happen before
`Generate` is reached, so they are `geng-hs`'s as they are `geng-hs-staged`'s
(§DS6.7). A BEAM target adds one refusal of its own: `reject/extern-target-gating`
holds the gate in the `js` direction, against a module whose only row is
`erlang`, and its mirror — a `beam` build of a module whose only row is `js` —
is a case that does not exist yet.

### BM17.7 · What is not decided — for Gilbert

1. **Where the backend lives** (§BM17.5). *Leaning: a package here,
   `packages/beam-backend`, with a program beside it, moved behind `geng make` when
   it compiles the corpus.*
2. **Top-level values** (§BM17.3, prototype §3.7). Literal / memoized /
   cycle-thunk, or recompute. *Leaning: emit the tiers, and measure the
   memoization against recomputation on `Unicode.Tables` before writing the
   `persistent_term` half — a global scan per constant is a cost the survey
   has not measured.*
3. **The atom limit.** Specialized names can exceed 255 bytes.
   *Leaning: measure the longest name the corpus produces first; truncate and
   hash only if something is over.*
4. **`-spec` emission** (prototype §5.8). Core carries every node's type (C2),
   so the specs are free in a way they were not in the prototype, and
   `dialyzer` is in the devbox. *Leaning: yes, but after the corpus runs —
   it is a verification layer, not a correctness one.*
5. **What the output artifact is.** An `escript`, a directory of `.beam` files
   with a start module, or both. *Leaning: `.beam` files plus an `escript`,
   which is what `gren make` does with `--output` and what the harness can run
   directly.*

*Answered 2026-09-20: all five are the leanings, as D382–D386 (§BM18).*

### BM17.8 · The commits, in order

Each leaves the ten gates green, and the first four add nothing to them.

1. **The runtime module** (§BM12 step 3, §BM17.4). `geng_gt.erl` grown into
   §E18 in full, with `gt_demo`'s rows as its tests and a harness script that
   runs them. *This was written as the second commit and is the first: it is
   the only piece that can be run today, and the extern shape below is
   determined by it — what a `Source` handle is, what a cancel answers, and
   what a timer returns are all the runtime's, and writing the externs first
   would be guessing at them.*
2. **`erlang` rows for `core`'s ten externs, and the Erlang extern shape**
   (§BM12 step 4). `core` has 10 `@extern` — `Console.write`/`writeErr`,
   `Time.now`/`here`/`every`/`cancel`/`getZoneName`, `Random.entropy`,
   `Process.sleep`, `Bytes.hostEndianness` — and 4 `@externPure`
   (`Bytes.Decode.guard`, `String.shortestDigits`, `Json.Value.parseWith` and
   `Json.Value`'s own `shortestDigits`; X1's count of 3 is one out of date),
   every one of which has a Geng body and needs no row (D222). The shape: a `Task` extern is a
   BINDING's start function (§E18.4), so its Erlang arity is its arguments
   plus one answer function, and it returns a cancel fun or `none`; a pure
   extern is its arguments. The evidence is D320's gate: a `beam` build of a
   `Console` program stops saying `TARGET REFUSED` and starts saying there is
   no backend.
3. **The backend reads a stage directory and links.** §BM17.2's walk and
   `chooseExterns`, over `Geng.Core`, answering a report rather than Erlang:
   the roots, the reachable bindings, the externs, and what it cannot emit.
   Held against the 131 link goldens' `== as emitted` counts, which is a free
   differential test of a Geng port against the Haskell original.
4. **`console-write` runs.** Expressions, literals, the dual entry, the
   extern call, `main`'s completion, `erlc` and `escript` — the tracer bullet
   of §BM17.6, as a `geng-beam` target in `run.py` with one case not skipped.
5. **The prims, by group.** 179 of them in nine groups
   (`Core/Prim.hs`, `tests/Core/PrimSpec.hs`): `IntOp` 59, `FloatOp` 28,
   `ConvOp` 31, `StrOp` 20, `BytesOp` 12, `ArrOp` 7, `TransientOp` 7,
   `TaskOp` 14, `DebugLog` 1. A commit per group, with the corpus's pass count
   as the measurement, and the backend's "cannot emit" report from commit 3 as
   the list that shortens.
6. **The rest of §E18**, D372's divergence record, and the gate.
   `geng-beam` joins `gates.py` as the eleventh gate when it passes the 106.

`Task.parallel` (D373) is not in this list. It is `core`'s and portable, it is
`concurrent` on JavaScript, and it is the one place D375 starts an Erlang
process — so it wants the runtime of commit 1 and a target of commit 4, and it
lands between them or after.

*All six landed (§BM19), and `Task.parallel` landed after all of them, as D398
(§BM29). `beam.py` is in `gates.py`, and commit 6's "the eleventh gate" is out
of date rather than wrong: the gates were eleven with `repl.py` among them and
are **ten** since D410 deleted `geng repl` (`m2-interop.md` §EI19), with
`fmt-fuzz` an eleventh that only a syntax change adds.*

## BM18 · The decisions, 2026-09-20

Gilbert's answers to §BM17.7, taken the day it was written. Every one is the
leaning, so §BM17.7 stays as written and these are the record.

**D382 · The BEAM backend is a Geng package in this repository**, with the
program that drives it beside it, and it moves behind `geng make` when it
compiles the corpus (§BM17.5). `packages/core-wire` is the precedent for
compiler machinery living here — Core as a Geng value is no less the
compiler's than a backend is — and `harness/core-pass/Main.geng` is the
precedent for the program. The fork already takes `packages/stream` and
`packages/url` as `[sources]` paths, so the move is one row in the fork's
`geng.toml` and an import, not a relocation. Against it: the end state is
`geng make --target=beam` in one process, and a backend in the fork's Geng
front end would be there from the first day. It costs a `build_front_end.sh`
run per edit, and it puts a path into geng-lang inside the checkout geng-lang
vendors, which is a cycle in the checkouts if not in the build.

**D383 · Top-level values: the literal tier now, the memoizing tier measured
before it is written** (§BM17.3, `gren-beam/prototype.md` §3.7). A Geng
top-level constant is a zero-arity Erlang function. One whose value is a
compile-time constant becomes an Erlang literal, which the literal pool makes
free; everything else is recomputed, until there is a measurement.
`persistent_term:put` triggers a global scan, which the survey never measured,
and `core`'s `Unicode.Tables` and `String.Ryu.Tables` are the values that
decide whether it is worth one. The third tier, a cycle raising rather than
looping, is `Module.defsRec` and is not optional.

**D384 · A BEAM build writes `.beam` files and an escript.** `erlc` writes the
modules into an output directory and the build writes an escript beside them
that starts the program. The escript is what a user runs and what the harness
runs; the directory is what OTP interop, a release and a `gen_server` host
want, and neither is derivable from the other after the fact.

**D385 · The 255-byte atom limit is measured before it is worked around**
(§BM17.3). Specialization writes names like
`String.$i$Appendable$String$append`, and an atom longer than 255 bytes is a
compile error. `gren-beam/prototype.md` §3.1 truncates and hashes the middle
segments; that is the answer if the corpus produces a name over the limit, and
the corpus is asked first.

**D386 · `-spec` emission comes after the corpus runs** (prototype §5.8). Core
carries every node's type (C2), so the specs are nearly free — the arity is the
graph's and never the arrow count, which is the prototype's rule and still
right — and `dialyzer` is in this repository's devbox. It is a verification
layer over a backend that works, not a part of making one work.

## BM19 · As built

§BM17 stays as written. This section records each of §BM17.8's commits as it
lands.

### BM19.1 · The runtime is a module, and a gate holds it to §E18

`packages/beam-backend/runtime/` is §BM17.8's first commit: `geng_rt.erl`, the
scheduler every program the BEAM backend emits will call, and
`geng_rt_rules.erl`, which holds it to `m1b-bracket.md` §E18 rule by rule.
`harness/beam.py` is the gate and it is the twelfth.

**What the module is.** `bench/beam-survey/geng_gt.erl`, the prototype §BM13
measured, moved out of the bench and finished. It keeps that file's scheduler
unchanged, because §BM13 measured *that* scheduler and §BM16 counted its lost
events, and it adds what a prototype did not need:

- the `task_` and `source_` primitives in `Core.Prim`'s own spelling, so that
  the backend's emission for a `TaskOp` is a call with the primitive's name on
  it: `task_succeed/1`, `task_fail/1`, `task_andThen/2`, `task_onError/2`,
  `task_bracket/3`, `task_concurrent/1`, `task_race/2`, `task_map2/3`,
  `task_spawn/1`, `task_kill/1`, `source_new/0`, `source_next/1`,
  `source_close/1`. `task_race` takes the first task apart from the rest, as
  `Task.race` does, so a race can never be given none (D110); `task_map2`
  applies its function one argument at a time, which is what a Geng function
  value is under C3;
- D283's `task_spawn` and `task_kill`, which the survey had only as
  `spawn_fiber` over Erlang processes. A spawn is a fiber of this scheduler,
  answered at once, and a kill answers when the cancellation is *finished*,
  which is what makes a release handler a guarantee;
- §E18.7's endings: `run_main/1` answers an exit status, `set_exit_code/1` is
  `Node.setExitCode`, and a crash is reported on standard error with status 1.
  The third row, a stalled `main`, is D372 — it hangs, and nothing here
  pretends otherwise;
- the `Source` inlined rather than delegated to the survey's other prototype,
  and `source_next` answering `[V]` or `[]` rather than a `Maybe`, which is
  §E18.8's rule and D254's;
- `source_handle/1`, what an `erlang` extern is handed in place of a source:
  the `emit` and `close` it may call and not the source itself (F4);
- D375's `call_blocking/1`, so that a `gen_server:call` inside a `Task` extern
  does not stop every fiber in the tree.

**One thing the prototype had wrong, found by writing the test.** D376 says
the process hosting a tree traps exits, and `run_main` did not set the flag —
the survey's `run_main` spawned a monitored child and read the exit reason off
the `DOWN`. A foreign process linked by an extern then took the whole node's
`main` out from under the scheduler rather than being classified. It is one
line, and the row that found it is the one §BM13 lists as differing between
the two mappings.

**What is not changed, and why.** The scheduler's state is still in the
process dictionary. §BM13 measured the cost — an `andThen` step is 0.37 µs
here against 0.25 for the mapping that kept its state in a loop's arguments,
and this gate measures 0.35 — and moving it needs the scopes to stop being
bindings whose children run side-effecting continuations and become nodes the
scheduler owns. That is a change to make when a program's profile asks for it,
not inside the commit that moves the file. The process dictionary is per
Erlang process by construction, which is exactly one scheduler, and `run/2`
refuses a second in the same process.

**The gate.** `harness/beam.py` is two claims. `erlc +warnings_as_errors` over
three hand-written modules, which is meaningful precisely because nothing here
is generated. And 26 rows, each naming the corpus case that pins the same rule
on JavaScript — `source-fan-in`'s five, `prim-coverage`'s race child,
`source-race-give-back` and D377's 2,000-iteration count of events lost
(**nought**, as §BM16 measured), `bracket-release-on-failure`,
`concurrent-cancel-waits`, `task-race`, `bracket-nested`,
`task-cancel-stops`'s two halves, `main-exit-status`,
`main-crash-exit-status`, D376's two exit rows, §BM9's busy fiber, and §BM4's
`gen_server`. Three more rows measure rather than assert, because they are
cost.

It runs in **8 s** and has no compiler and no corpus in it: the runtime serves
a backend that does not exist yet, so §E18 is the only thing there is to hold
it to. When the backend runs the corpus, this gate keeps the half of the
runtime no corpus program reaches — `Task.parallel`'s remote scheduler, the
`gen_server` callback, and a foreign process crashing inside a scope.

*The rules are **41 rows** as of 2026-09-22, and two of those three have Geng
callers now: `Task.parallel` is `accept/task-parallel` (D398, §BM29) and the
`gen_server` callback is `corpus/interop/otp-server` (D406, `m2-interop.md`
§EI16). What the rules still hold alone is what no Geng program can observe —
the reason a cancelled tree exits with, what a tree drops from its mailbox, and
the `persistent_term` a memo leaves (D404, D409, D412) — which is the job this
paragraph gave them. The gate is one of ten; it was the twelfth when there were
twelve.*

Erlang is this repository's own: `devbox.json` already pinned `erlang@27`, and
`erl`, `erlc`, `escript` and `dialyzer` are in
`.devbox/nix/profile/default/bin` at 27.2 / erts 15.2 (27.3.4.17 / erts
15.2.7.13 since §BM27). Nothing outside the
checkout is needed, and `bench/beam-survey`'s `~/prj/gren-beam` incantation was
the survey's alone.

### BM19.2 · `core`'s ten `erlang` rows, and what an Erlang extern is

§BM17.8's second commit. `core`'s ten `@extern` declarations have an `erlang`
row each, their implementations are five ordinary Erlang modules in the `core`
checkout's `src/Ext/`, and `harness/beam.py` compiles them and holds each to
the convention below.

*Twelve rows over seven modules as of 2026-09-22. The two added are
`@externPure` declarations with an `erlang` row of their own — `Inbound.check`
and `Outbound.out`, in `geng_core_inbound.erl` and `geng_core_outbound.erl`,
which are the boundary check and its mirror and are generated by the backend at
each type rather than written as a Geng body (D419–D428, `m2-interop.md` §EI23
and §EI25). So `core`'s `@externPure` count is six, of which four still have a
Geng body and no row: the D222 sentence below holds for those four and not for
these two. `geng_core_ext_rules` is 13 rows.*

**The evidence is D320's gate.** Before, a `beam` build of

```gren
main : Task Never {}
main = Console.write "hello from the beam\n"
```

answered `EXTERNS DO NOT SERVE THE TARGET`, naming `core`'s `Console: write
(js), writeErr (js)`. After, it answers `NO BACKEND FOR THE TARGET`, which is
the next thing wrong with it and the thing §BM17.8's remaining commits are
about. Nothing on the JavaScript side changes: `chooseExterns` picks the row
for the build's language, and a second row is data the `js` build does not
read.

**D387 · The Erlang extern calling convention.**

- **A `Task` extern's Erlang function takes its Geng arguments, then a
  `Succeed` and a `Fail`, and answers a cancel `fun/0` or the atom `none`.**
  That is D193's JavaScript shape argument for argument, and it is that shape
  on purpose: one `@extern` declaration has to mean the same thing on every
  backend, and an author adding an `erlang` row beside a `js` one should be
  porting a body and not re-shaping a function. An Erlang-native
  `{ok, V} | {error, E}` was the alternative and buys nothing — a Geng extern
  answers *later*, so it cannot answer by returning, and having answered by
  calling, calling one of two functions is no less Erlang than tagging a
  tuple. `Core.Extern`'s `implementationArity` already counts arguments plus
  two, and it is a per-language count (`warts.md` X20), so nothing in the
  front end moves.
- **An `@externPure` takes its arguments and answers the value.** `core` has
  four, every one with a Geng body, so `core` ships no `erlang` row for one
  (D222).
- **`Succeed` and `Fail` may be called from any Erlang process**, once between
  them. The wrapper the backend emits is what refuses a second call, as
  `_Extern_twice` does on JavaScript. *Amended by D447 (2026-09-24,
  `m2-beam-toptier.md` §TT17): the scheduler refuses it, for a second call
  made before the Geng process that took the first has finished its next
  wait, and drops a later one unreported.*
- **A Geng function argument crosses as a plain n-ary `fun`** (D194), so
  `Random.entropy`'s builder is a `fun/2` and not a curried pair. A Geng
  *value* is curried (C3); an argument the wrapper marshals is not.
- **A `Source` argument crosses as F4's handle** — `#{emit := fun/1, close :=
  fun/0}` — and never as the source itself. `Time.every` is the one that has
  one, and it emits without naming `geng_rt`.
- **The row's module string is the Erlang module's own atom**, and names the
  file `src/Ext/<name>.erl` (F1). Erlang's module namespace is flat and global,
  so the name has to be unique across every package in a build: `core`'s are
  `geng_core_console`, `geng_core_time`, `geng_core_process`,
  `geng_core_random` and `geng_core_bytes`. A build whose reached externs name
  one module from two packages is a refusal the backend owes, and §BM17.8's
  commit 3 is where it goes. *It went into the build rather than the backend,
  as D413 (§BM32), because the same check has to ask a node which modules OTP
  already has.*
- **An extern must not block the scheduler's process** (D375). A
  `gen_server:call` inside one would stop every fiber in the tree; it goes
  through `geng_rt:call_blocking/1`, at one copy of the arguments and the
  result.

**An extern never names the runtime.** That is what makes these five files
testable with no compiler and no backend, and `geng_core_ext_rules` is 12 rows
that call each one with a `Succeed`/`Fail` pair of their own and state both
what it answered and whether it handed back a cancel. `Process.sleep` is the
one that exercises the whole of §E18.4 and §E18.5 — it answers later, it
answers a cancel function, a cancelled sleep never answers, and a sleep of
`infinity` never answers either, because A1's `Float` may be a sentinel and a
`receive` with no `after` is exactly a wait that never ends.

**What was measured while writing them.**

- **`io:put_chars` on a `unicode` device writes a UTF-8 binary through byte for
  byte**, a combining mark, an astral-plane character and a NUL included, so
  `Console.write` is that call and nothing else. The device's encoding is not
  a detail: with `{encoding, latin1}`, which is what a `C` locale gives,
  `io:put_chars` decodes the binary and re-encodes it, and `é` becomes one
  byte while U+0301 becomes the seven characters `\x{301}`. `geng_rt:run_main`
  sets the encoding once, and `setup_io/0` is exported for a host that runs a
  tree without it. The gate checks the bytes on the file descriptor rather
  than inside the node, because that is where the claim is.
- **There is nothing to flush** (§E18.7). `io:put_chars` is synchronous: 20 MB
  written and then `halt(0)` arrives whole through a pipe. Node needed a write
  callback for the same sentence, having lost 64 KiB of 8 MiB (§SO12).
- **`crypto:strong_rand_bytes/1` needs no application started**, so
  `Random.entropy` is P1's OS entropy with no startup to arrange.
  `rand:bytes/1` would not do: P1 asks for the host's entropy and not for a
  stream the BEAM seeded itself.
- **The BEAM has no time-zone name to ask for.** OTP's whole time-zone support
  is the `TZ` environment variable, so `Time.getZoneName` answers `TZ` when
  there is one and the offset otherwise, whose sign is the opposite of
  `Time.here`'s because `ZoneName`'s documentation says it is
  `getTimezoneOffset()`'s. `Time.here` is the difference between
  `calendar:local_time()` and `calendar:universal_time()`, to the minute,
  since Erlang has no offset function.

### BM19.3 · The backend reads a stage directory, and links

§BM17.8's third commit. `packages/beam-backend` is a package now, and what is in it is
`Geng.Beam.Link` — `Core/Program.hs`'s `link` and `chooseExterns` ported onto
`Geng.Core`, because a Geng backend outside the Haskell binary cannot call the
compiler's. `harness/beam-backend/Main.geng` is the driver: it reads a stage
directory, resolves the externs for a language, links the roots the program
file names, and writes the summary in `Core/Program.hs`'s own format.

The driver is under `harness/` and not in the package, for the reason
`harness/core-pass/Main.geng` is: a Geng package cannot also be an
application, and this is the harness's way of invoking the backend until
`geng make` does (D382).

**129 of the 131 accept cases link to the same program the compiler linked**,
field for field — roots, bindings, recursive groups and their members, data,
fields, mains, externs, missing. The other two are
`float32-single-precision` and `float-transcendentals`, whose emitted link
names a kernel module, and a BEAM link has no kernel to walk: they are A9's
port and `warts.md` X4's hole, and the BEAM cannot serve them either until it
lands. *It landed: A9's port took the last kernel name out of both
(`m2-fdlibm.md` §FD13), and the gate holds **138 of 138** as of 2026-09-22 —
every accept case the corpus has.* Two orders are sorted away on both sides,
because C14's emission order is a JavaScript `var`'s problem and this linker
computes none.

**What the comparison found, which is why it exists.** The first draft
computed the recursive groups out of `Module.defsRec`, reasoning that a Geng
module's imports are acyclic so a cycle lies inside one module. It is wrong,
and `accept/derive-implicit` says so: R1's specialization writes a copy of
`core`'s `Array.eqFrom` at the *application's* type into `core`, and that copy
calls the application's instance method, so

```
app:Helper.$i$Eq$Shape$eq, core:Array.$i$Eq$Array$eq$s3, core:Array.eqFrom$s3
```

is one cycle across two packages. Specialization makes cross-module cycles,
and a linked program is the only place they are visible. The groups are
Kosaraju's now, over the reachable graph, with both walks iterative because
the stack a recursive one would use is the host's (D14).

**What the BEAM's own link is, which is not JavaScript's.** The comparison
asks the driver for the `js` link, so that what is under test is the linker
and not the extern choice. Asked for the `erlang` link instead, **47 of the
131 differ**, by 1 to 68 more bindings, and every one of them is D222 working:
an `@externPure` with a `js` row and a Geng body is the row on JavaScript and
the body on every backend without one.

| declaration | cases |
|---|---:|
| `String.shortestDigits` | 25 |
| `Bytes.Decode.guard` | 15 |
| `Json.Value.shortestDigits` | 10 |
| `Json.Value.parseWith` | 9 |

So a BEAM program compiles Ryu's `decimal` where JavaScript calls
`toExponential()`, and the Geng JSON parser where JavaScript calls the host's
(`m1b-ryu.md` §Y16.2, `m1b-json.md` §O17). That is the `geng-hs-bodies`
target's program, reached by being a different backend rather than by a
switch. The four `Case.*` externs in the table's tail are
`accept/ffi-extern-body`'s own, which is the case whose subject this is.

**The gate.** `harness/beam.py` grows the check: every accept case compiled
with `GENG_STAGE_WRITE=passed:`, the driver run over the directory, and the
answer diffed against `harness/core-golden/link/<case>.txt`'s `== as emitted`
half. It is **202 s at `-j 4`** on its own and 806 s beside the other ten, which
makes `beam` the sixth longest gate where it was the shortest; the eleven are
2,067 s where the ten were 1,945. `--no-link` is the eight-second half.

Nothing in the compiler changed, and no golden moved: the link goldens are
what this is compared against, and it agrees with them.

**One thing the gate run found about the gate.** `beam.py` drives the corpus
through `run.py`'s own `Workspace`, and the first version borrowed `run.py`'s
work directories with it. Run together by `gates.py`, the two copied one
case's sources over another's mid-compile, and `run` reported 22 failures that
were this gate's doing — `harness/README.md`'s first rule for running the
gates together is a work directory per gate, and it had just been broken.
`Workspace` takes its root as an argument now, and `beam.py` passes
`.harness-work/beam/ws`.

### BM19.4 · `console-write` runs on the BEAM

§BM17.8's fourth commit, and the tracer bullet of §BM17.6: a corpus program
compiled by the fork's front end, linked and turned into Erlang by a Geng
backend, compiled by `erlc`, and run by `erl` — with the same bytes on standard
output, the same bytes on standard error, and the same exit status the
JavaScript target answers.

```
geng make Main                 GENG_STAGE_WRITE=passed:.beam-stage
node beam-backend .beam-stage  --emit=.beam-out
erlc -o .beam-out .beam-out/*.erl
erl -noshell -pa .beam-out -pa <runtime> -s geng_main main
```

`run.py`'s `geng-beam` target is those four lines. It is the first target whose
runtime is not JavaScript, and the first whose backend is not in the Haskell
binary at all. (The last line is how it stood at this commit; §BM22 makes the
build write an escript and runs that instead.)

**The pieces.**

- **`Geng.Beam.Erl`** is the whole of the mangling, and it is 345 lines
  because Erlang's quoted atoms mean almost nothing has to be renamed.
  `String.$i$Appendable$String$append` — which specialization writes and no
  identifier syntax can spell — is `'String.$i$Appendable$String$append'` and
  is still that name to a stack frame and to an Erlang caller. The one name
  that *changes* is a constructor's, whose first letter is lowercased because
  an atom may not start uppercase; that map is injective because a Geng
  constructor must start uppercase and a module may not declare two with one
  name, and it is what makes a Geng `Bool` Erlang's own `true` and `false`
  without a special case anywhere.
- **`Geng.Beam.Emit`** is Core to Erlang, 1,377 lines, one `.erl` per Geng
  module plus `geng_main`. Two choices in it are worth naming. **A local
  variable is named for where it stands in the tree**, not for a counter:
  Erlang variables are single-assignment and function-scoped, so two sibling
  `let`s that chose one name would be a rebinding and the second would be a
  *match* against the first — a path is unique by construction and no state
  has to be threaded through an emitter written in a pure language. And **the
  Erlang is text rather than a syntax tree that is printed**, because almost
  every node is a call or a literal: `begin … end`, `case`, `fun` and a map
  update are the only syntax with any precedence in it, and each carries its
  own delimiters.
- **`geng_prim.erl`** is `Core.Prim` on the BEAM, one exported function per
  primitive under the primitive's own name, so an emitted `EPrim` is a call
  with that name on it and the backend needs no table. **Nothing is inlined**,
  which is the prototype's rule and the reason it gives is the one that
  matters: the inlined fast path and the fallback have to agree or there is no
  fast path, and the way to have them agree is to have one of them.
  `geng_prim_rules.erl` is 35 rows, and what they state is the *edge* — where
  a 32-bit add wraps, that `-7 div 2` is `-3` as `(-7 / 2) | 0` is, that
  `i32_ushr(-1, 0)` is `-1` and `i32_ushr(-1, 1)` is `2147483647`, that
  `arr_get` is 0-based. A corpus program reaches those by accident if at all.
- **`Geng.Core.Prim`** is the 179 names in `allPrims` order, in
  `packages/core-wire`, because the meaning of an `EPrim`'s `op` is the IR's
  and not a backend's. `Geng.Core.Wire`'s `primCount` is that list's length
  now rather than a literal `179`.

**The compiler changed in one place, and it is the seam.** `Generate.make`
looked a backend up for the build's target *before* anything else, so a `beam`
build could not even write a stage directory: it answered `NO BACKEND FOR THE
TARGET` and stopped. A build that stops at a stage never reaches a backend and
has no business asking for one, so `checkTarget` now answers a
`Maybe Backend` and `emit` — the one step that needs one — is where the
refusal is raised. **D320's gate still runs in that process**, against
`target = "beam"`, which is exactly what makes the `geng-beam` target honest:
`accept/node-http-server` is refused by the compiler with the compiler's
wording, and not by a list in the harness.

**Two things writing it found.**

- **`geng_rt` spelled two primitives in camelCase.** §BM19.1 claimed the
  runtime's exports are `Core.Prim`'s own spelling, so that emitting a
  `TaskOp` is a call with the primitive's name on it. They were
  `task_andThen/2` and `task_onError/2`; `Core.Prim.primName` says
  `task_and_then` and `task_on_error`. The claim is true now.
- **The empty record was the empty tuple.** `geng_rt` answered `{}` where a
  Geng value was wanted — `task_kill`, `source_close` — while §BM17.3 says a
  record is a map keyed by its fields' atoms, which makes the empty record
  `#{}`. An empty tuple is also what an empty `Array` is, so the two rules had
  one term meaning two things. A record is a map, with no exception, and the
  runtime says `#{}`. Nothing measured moved: the first program that *builds*
  a Geng record on the BEAM is what made the two rules meet.

**D203 is implemented, and it is the only inbound check.** An extern whose
success type is the empty record succeeds with the empty record, whatever the
implementation handed back — `fun(_) -> Succeed(#{}) end` in the wrapper — so
`geng_core_console:write` calling `Succeed({})` is right by construction and
not by luck. The scalar checks JavaScript makes beside it (`_Extern_Int`'s
`| 0`, `_Extern_String`'s well-formedness test) are about what a host language
can hand back that Geng's types do not allow, and they wait for an extern with
a scalar result to hand one to. The once-only guard is `geng_rt:extern/2`,
which is the same three lines for every extern there will ever be and needs an
`atomics` flag because D387 lets `Succeed` and `Fail` be called from any
process. The scheduler would drop the second answer by itself — a wait carries
a token — so that guard is not what makes a double completion *safe*; it is
what makes it reported, as `_Extern_twice` reports it. *D447 (2026-09-24,
`m2-beam-toptier.md` §TT17) replaced the flag, 118 ns of every call, with the
scheduler's own check: an extern's answer carries its label, and one for the
wait its Geng process last finished ends the tree with `geng_extern_twice`.*

**What the corpus says, which is the measurement this commit is for.**

| | |
|---|---:|
| accept cases | 131 |
| skipped for a JavaScript-only feature (§BM17.6) | **25** |
| `accept/console-write`, passing | **1** |
| skipped because the backend has no Erlang for them yet | **105** |
| distinct primitives those 105 want | **151** |
| binding refusals across them | 2,986 |
| of those refusals that are **not** a missing primitive | **0** |

That last row is the finding. Every one of the 2,986 is *the primitive `x`,
which `geng_prim` does not implement yet* — not one is an expression form, a
pattern, a literal or a name this emitter cannot write. The expression
language is done on the first program; what is left is §BM17.8's fifth commit,
which is 166 more rows of `geng_prim.erl` and 166 more names in
`Geng.Beam.Prim`'s `implemented` list.

**A case the backend cannot build is a skip that says why**, and it is
*measured* rather than listed. `Target.unbuilt` in `run.py` is the hook: a
compile that failed at the backend step with the backend's own refusal is
reported as `skip`, naming the count and the first three primitives, and a
failure of any other kind is still a failure. So the list shortens by itself
as the fifth commit lands groups, and nothing in the harness has to be edited
when it does. The whole accept half is 2 minutes 48 seconds at `-j 4`.

**What is not done, and is written here so it is refused rather than
forgotten.**

- **§3.7's tiering.** A top-level value is an `f/0` that recomputes. Geng is
  pure, so that is a cost and not a wrong answer, and the tier that matters —
  a `persistent_term` memo for `core`'s `Unicode.Tables` and
  `String.Ryu.Tables` — wants a program to measure before it is written.
- **The `-file` attributes.** The prototype's most reliable finding was
  six-for-six: every project threaded spans as far as the printer and none
  shipped the attribute. This has not shipped it either. It is a line per
  top-level form and it belongs with the commit that makes a BEAM stack trace
  readable.
- **A mutually recursive join group**, and an `ELetRec` whose members are not
  functions. Each is refused by name in `cannot` rather than compiled wrongly;
  lambda-lifting the group to module-level functions is what would make the
  first work, and nothing in the corpus has asked. *§BM28: neither was the
  shape a program reaches. Mutually recursive `let` functions were — an
  `ELetRec`, not a join group, refused as "a local that nothing binds" — and
  so was a constrained recursive local, a function under `EWitLam`. Both are
  emitted now (D397); a mutual join group has no producer.*
- **An array pattern with a tail.** The frontend has no syntax for one and the
  JavaScript backend errors on it; this refuses it in `cannot`.

**Two things the gate run found, both about running the gates together.**

- **`run` and `beam` shared a work directory again.** Both build
  `harness/beam-backend`'s driver — the target to compile the corpus, the gate
  to compare the Geng linker with the compiler's — and both built it into
  `.harness-work/beam/backend`, so one deleted the other's `app` between its
  build and its use and `beam` reported two cases as *the backend exited 1*.
  That is `harness/README.md`'s first rule for running the gates together,
  broken the same way as on 2026-09-19 and in the same commit's neighbourhood.
  `build_beam_backend` and `build_beam_runtime` take the directory as an
  argument now.
- **A runtime row waited for a clock rather than for the event.**
  `geng_rt_rules`' log reader gave every row 50 ms, which is generous for a
  release handler in the same process and not generous at all for one in a
  tree whose owner has just exited: with the `geng-beam` target making `run`
  heavier, *the owner of a tree shuts down* read an empty log at a load
  average near 20 and failed. It waits for the count of lines the row expects
  now, and then 50 ms more for a line it does not, so "these lines and no
  others" is still the claim. Nothing about the runtime changed.

**The gates.** Eleven green. `run` is **2,263 s** with the eighth target in it
and **1,488 case-runs** where seven targets were 1,302 — 1,196 pass, 33
diverges, 259 skip, and the 33 diverges are the same 33. The eleven together
are **2,328 s** where §BM19.3 measured 2,067. `beam` grew the prim-table check
and is 871 s.

### BM19.5 · `IntOp`: the four widths, and a second half to the prim gate

§BM17.8's fifth commit is the primitives by group, and this is the first
group: all 59 of `IntOp` — `i32`, `i64`, `u32`, `u64` and D345's `i32_clz` —
where `accept/console-write` had reached six.

**The whole group is the coercion, applied where the operation can leave the
range.** An Erlang integer is arbitrary precision, so `wrap32`, `wrap64`,
`mask32` and `mask64` are `| 0`, `BigInt.asIntN(64, …)`, `>>> 0` and
`BigInt.asUintN(64, …)` written out, and every line is the machine operation
with one of the four around it or with nothing. Three places are worth naming
because they are where a hand-written port goes wrong:

- **`i32_mul` needs no `Math.imul`.** JavaScript does, because a product of two
  32-bit values can pass 2^53 and a double has lost the low bits `| 0` would
  have kept — which is `core`'s own `Random` bug (§I12.5). An Erlang product is
  exact, so `wrap32(A * B)` is the whole of it. The rules row is
  `123456789 * 987654321`, where `Math.imul` answers -67153019 and the naive
  `(a * b) | 0` answers -67153024.
- **The bitwise operations need the mask at the *unsigned* widths and not at
  the signed ones**, which is the mirror image of JavaScript, where only `>>>`
  needed one. Erlang's `band`, `bor`, `bxor` and `bnot` work on an infinite
  sign extension, so two in-range signed operands give an in-range answer;
  `bnot 0` is -1, which is not a `UInt32`.
- **`i64_ushr` is the conversion pair.** BigInt has no `>>>` — an
  arbitrary-precision integer has no top bit to shift into — so the JS backend
  reads the value unsigned, shifts arithmetically and wraps back, and so does
  this. That is the same expression `i64_as_u64` and `u64_as_i64` name.

**The gate grew a second half, and it is the half nobody can read.**
`geng_prim_rules` is 83 rows now where it was 35, and every one of them is an
edge someone should be able to check by eye — that `-7 div 2` is `-3`, that the
minimum negates to itself, that `bnot 0` masks to 4294967295. But 59
primitives have more edges than a reader will sit through, and the interesting
ones are combinations. So `harness/beam-prim-diff` is the exhaustive half:
`gen.js` is the JavaScript `Generate/CoreJS/Prim.hs` emits for each primitive,
transcribed one line per primitive, run over lists of boundary values, printing
`name <TAB> args <TAB> result`; `check.erl` puts the same rows through
`geng_prim` and compares. **23,564 rows over all 59, and none disagreed**, in
0.26 s. Nothing is committed between the two programs, so a change to
`CoreJS/Prim.hs` the transcription has not followed is a disagreement rather
than a golden nobody re-blessed. What it cannot catch is a primitive both
backends get wrong, and `accept/prim-coverage` through `run.py` is what catches
that — which is why this is *beside* the corpus and not instead of it.
`harness/wire-codec` is the same shape of claim.

It found nothing in `geng_prim`. It was written because 53 primitives arriving
at once is exactly where a transposed operand or a missing mask hides, and 0
of 23,564 is the measurement that says one did not.

**What the corpus says.**

| | after §BM19.4 | after this |
|---|---:|---:|
| `accept` cases passing | 1 | 1 |
| skipped for a JavaScript-only feature | 25 | 25 |
| skipped because the backend has no Erlang yet | 105 | **105** |
| distinct primitives those cases want | 151 | **99** |
| binding refusals across them | 2,986 | **1,952** |

A third of the refusals are gone and not one case moved, which is what a first
group looks like: a case wants every primitive it wants. `unicode-version` is
down to `char_to_i32`, `str_char_at` and `str_end`; `time-past-2-to-the-31` to
`f64_div`, `f64_floor` and `f64_isnan`. The two groups behind those are the
next two commits.

**The eight codes with no function.** `Geng.Beam.Prim`'s list is shorter than
`Geng.Core.Prim.names` by the eight `Canonicalize.Prim` gives no type —
`str_to_codepoints`, `str_index_of`, `bytes_append`, `bytes_cmp`,
`bytes_to_array`, `bytes_from_array`, `task_finally` and `debug_log`. No `core`
declares one, so no program can reach one, and `geng_prim` has no function for
a primitive that cannot be called. 179 codes, 171 live, and the list is grown
to 171 by the commits after this one. *Since D640 (`m3-sweep.md` §SW24)
`debug_log` has a type and a function, and seven codes have none.*

### BM19.6 · `FloatOp`: A1's union, and the one group where the two runtimes disagree about what a number is

The second group, all 28 of it, and the one where the BEAM backend is not a
transcription of the JavaScript one. **Erlang cannot hold a non-finite float.**
`1.0/0.0` and `1.0e308*10.0` both raise `badarith`, and the binary syntax will
not decode a NaN bit pattern back into a float term, so A1 makes a Geng `Float`

```erlang
float() | nan | infinity | neg_infinity
```

and every primitive in the group is three things at once: the machine operation
on two finite operands, a `try` that classifies the `badarith` those two can
still raise, and IEEE's own table for the sentinels.

**What raises and what does not** is the measurement the group is built on, and
it is narrower than it looks: only overflow, a zero divisor and a negative
square root do. Underflow answers `0.0` as IEEE asks, `math:floor/1` and
`math:ceil/1` are total on a float, and `erlang:abs/1` is. So one `try` per
arithmetic operation is the whole cost, and A1's accepted ~2× lands where it
said it would.

**Three rules the BEAM makes explicit that JavaScript got for free.**

- **The sign of an overflow and of a division by zero is the sign *bit*.**
  `1.0 / -0.0` is `neg_infinity` and no comparison against zero would have said
  so, so `sgn/1` reads the bit out of `<<X:64/float>>`. `erlang:abs(-0.0)` is
  `0.0`, `math:ceil(-0.5)` is `-0.0` and `math:sqrt(-0.0)` is `-0.0`, all of
  which IEEE asks for and Erlang already does.
- **`f64_eq` is `==` and the sentinel comparison is `=:=`.** `0.0 == -0.0` is
  true and `0.0 =:= -0.0` is false, and IEEE says the two zeroes are equal.
- **Erlang's term order is not IEEE's order.** A number sorts before an atom,
  so a bare `<` would have answered `1.0 < nan` and `1.0 < neg_infinity` — both
  true, both wrong. Every comparison against a sentinel is written out.

**These are IEEE's comparisons and not A2's lawful ones.** `f64_eq(nan, nan)`
is `false` here. `instance Eq Float` answering `True` for two NaNs is Geng
source over this primitive and `f64_isnan` (A2, `m1b-classes.md` §G40), written
once and audited once, which is C13's whole rule — and it means the BEAM
inherits A2 for nothing, because `nan =:= nan` was already true.

**A8's rounding is the one place a non-finite bit pattern is read.**
`<<X:32/float>>` writes `7F800000` for a double past the single range — which
is what `Math.fround` answers too — and then will not read it back, so
`float32/1` takes the pattern apart by hand: an exponent of all ones is an
infinity or a NaN by its mantissa. Five operations round and the rest would be
wrong to, which is the JS backend's list line for line: negation and absolute
value touch the sign bit alone, `floor`/`ceil`/`trunc` of a single-precision
value are single-precision already, and the comparisons answer a `Bool`. Each
of the five rounds the *double* answer, which is a double rounding and is
deliberate: `Math.fround(a + b)` is what the other backend emits, so the two
round the same way at the same moment.

**The differential is what makes this believable.** `beam-prim-diff` grew the
float half — 30 values that are IEEE's own boundaries (both zeroes, both
infinities, NaN, the largest and smallest finite doubles, the smallest
subnormal, the single-precision boundary, 2^53 and 2^53+2), every pair, both
widths — and is **34,844 rows over 87 primitives, none disagreed**. A `Float`
travels between the two programs as its double's bit pattern rather than as a
printed number, because a float printed by two languages is two spellings of
one number and this is about the number; NaN is canonicalized to the quiet
pattern, which costs nothing, because A1 gives Geng one NaN.

It found nothing in `geng_prim`, so the gate was checked against a defect
instead: `f64_trunc` was made to floor in both directions, and the
disagreement named `f64_trunc(-5e-324)` — the JavaScript answers `-0.0`, this
answered `-1.0` — along with the two `f32_trunc` rows behind it. `geng_prim_rules`
is 120 rows now, and the float rows are the three places the table is a
decision rather than a transcription.

**What the corpus says.**

| | §BM19.4 | after `IntOp` | after `FloatOp` |
|---|---:|---:|---:|
| `accept` cases passing | 1 | 1 | 1 |
| skipped for a JavaScript-only feature | 25 | 25 | 25 |
| skipped because the backend has no Erlang yet | 105 | 105 | **105** |
| distinct primitives those cases want | 151 | 99 | **77** |
| binding refusals across them | 2,986 | 1,952 | **1,653** |

28 primitives landed and the wanted list fell by 22, because six of them are
the ones D337 measured as unreachable by any program outside `core` —
`f32_abs`, `f32_ceil`, `f32_floor`, `f32_sqrt`, `f32_trunc` and `f64_abs`
(§I21.2's eight, less the two D344 and D345 have since made reachable). They
are implemented for the same reason X2's table counts them.

**What the corpus wants next, counted.** Over the 105 cases: `tr_push` and
`tr_new` are wanted by 98 apiece, `str_slice` by 87, `char_to_i32` by 59,
`tr_to_array` by 98 and `str_eq` by 53. And the cases nearest to running are
`debug-todo` (`str_slice` alone), `main-stalled-exit-status` (`source_new`,
`source_next`) and four that want only the array transient. So the transient
and `StrOp` are where the case count starts moving, and they are the next two
commits.

### BM19.7 · `ConvOp`: mostly nothing, and one primitive that parses

The third group, all 31: A10's raw conversions, A9's bit reinterpretations,
D348's eight narrow widths and D210's decimal.

**Most of the group is nothing at all on this runtime**, and that is worth
writing down rather than hiding in a diff. An Erlang integer is arbitrary
precision, so `i32_to_i64`, `u32_to_i64` and `u32_to_u64` are the identity
where JavaScript builds a `BigInt`; `i8_to_i32` and its three siblings are the
identity for the same reason JavaScript's are, the value being extended from
its width already; and `char_to_i32` and `i32_to_char` are the identity because
a `Char` *is* its code point (C8). What is left is the four same-width
reinterpretations (`mask32`, `wrap32`, `mask64`, `wrap64` again), the two
narrowings, the three integer-to-float widenings, the two truncations, the four
bit reinterpretations and the decimal.

**Two that are not transcriptions.**

- **`f64_to_i32_trunc` carries a wrap that JavaScript gets from `| 0`.**
  `erlang:trunc/1` of a float past the 32-bit range is an exact big integer,
  and `wrap32` of that is exactly `ToInt32`, so the two backends agree on every
  finite float rather than only inside the precondition. `f64_to_i64_trunc`
  has *no* wrap, for the same reason: `BigInt(Math.trunc(a))` has none either.
- **A9's four `*_bits` primitives are one line each.** Erlang's binary syntax
  is the operator JavaScript has to build two typed arrays over one buffer to
  get (D235). What Erlang does not have is a non-finite float, so A1's three
  sentinels are written out on the way in and an exponent of all ones is taken
  apart on the way back — one quiet NaN, because Geng has one NaN and `nan`
  carries no payload to preserve.

**`f64_from_decimal` is the only primitive in the table that parses, and the
BEAM's `strtod` reads a narrower language than R5's.**
`erlang:binary_to_float/1` is correctly rounded, which is the property the
primitive exists for — but it refuses `1`, `1e5`, `.5`, `5.` and `+1.5`, every
one of which `String.toFloat` accepts and hands to it. So the primitive
normalizes first: a mantissa with a digit on each side of exactly one point,
and an exponent that is always written. Two behaviours were measured rather
than assumed, and the shape of the code follows from them: **`1.0e400` raises
`badarg` and `1.0e-400` answers `0.0`**, so the `catch` is the infinity and
nothing else, which is what `Number("1e400")` answers.

**Writing it hit an `erlc` bug, which turned out to be already fixed
upstream.** Putting the sign back with a helper that answers `<<>>` or `<<"-">>`
crashes the OTP 27.2 compiler:

```
Sub pass ssa_opt_destructive_update
internal error in pass beam_ssa_opt:
exception error: no function clause matching
  beam_ssa_destructive_update:patch_literal_term(<<"-">>,{self,init_writable},10)
```

That is **`erlang/otp#10077`**, reported 2025-08-05 and fixed in `af399381` by
adding exactly the clause the crash names — `patch_literal_term(<<Bits/bits>>,
{self,init_writable}, …)`. The fix is in OTP 27.3.4.3 and later on 27, and
28.1 and later on 28 (28.0 does not have it); `devbox.json` pinned `erlang@27`
and the profile had 27.2, which predates it. So there is nothing to report, the
sign is put back with a `case`, and `geng_prim.erl` names the issue where the
workaround is. *This said 27.3.4.17 until §BM27, which read the clause out of
each tag's source; the pin is past it now, and the `case` stays (D396).* It reduces to
nineteen lines, which is recorded here so the pin can be moved on purpose
rather than by accident: a helper answering a literal binary, appended to a
binary built by another function, in a program where the appended value came
out of a tuple from a `case` on a binary pattern.

**The differential grew a `String` tag and the decimal rows.** A `String`
travels as the hex of its UTF-8 bytes, which is what it is on the BEAM (§Z2)
and what `TextEncoder` makes of it in JavaScript. 41 decimals — every shape R5
allows and `binary_to_float` refuses, both overflow directions, both underflow
directions, `-0.0`, 30 significant digits — and the group's own conversions
over the integer and float value lists. **35,547 rows over 118 primitives, none
disagreed.** `geng_prim_rules` is 154 rows.

**What the corpus says.**

| | §BM19.4 | `IntOp` | `FloatOp` | `ConvOp` |
|---|---:|---:|---:|---:|
| `accept` cases passing | 1 | 1 | 1 | 1 |
| skipped for a JavaScript-only feature | 25 | 25 | 25 | 25 |
| skipped because the backend has no Erlang yet | 105 | 105 | 105 | **105** |
| distinct primitives those cases want | 151 | 99 | 77 | **46** |
| binding refusals across them | 2,986 | 1,952 | 1,653 | **1,128** |

Three groups in, 118 of the 171 live primitives are implemented, the refusals
are down by 62% and **no case has moved.** That is the shape §BM17.8 predicted
and it is about to end: what the 46 remaining names are is `StrOp`,
`BytesOp`, `ArrOp`, `TransientOp` and `TaskOp`, and every one of the 105 cases
is waiting on at least one of them.

### BM19.8 · `StrOp`: what UTF-8 buys, and the first cases that run

The fourth group, all 18 that are live — `str_to_codepoints` and
`str_index_of` keep their codes with no type (D206, §Z9) — and **the first
group that moves the corpus**. Three cases pass where one did.

**Most of the group is cheaper here than on JavaScript, and it is §Z2's
doing.** A `String` is a UTF-8 binary and `Bytes` is a binary:

- **`str_to_utf8` and `str_from_utf8` are the identity**, where JavaScript
  pays a `TextEncoder` and a `TextDecoder`. The whole of the cost is the
  validity test between them, which `core` performs — `str_from_utf8`'s
  precondition is `str_utf8_valid` and `Bytes.toString` asks first.
- **`str_cmp` is `memcmp`.** UTF-8's byte order *is* codepoint order, and
  Erlang's `<` on two binaries is byte order with a prefix sorting first, so
  D8's rule (§T13) is one comparison. JavaScript needs the guarded scan,
  its `<` being code unit order: U+1F642's lead surrogate is D83D, so a naive
  `<` puts it *before* U+FFFF. The differential has that pair.
- **`str_find` needs no boundary check.** D160's rule is that a match
  splitting a character is not a match, and `_Str_splitsPair`'s loop enforces
  it on JavaScript. Here the *types* do: a needle is a `String`, so its first
  byte is a lead byte, and every non-boundary offset holds a continuation
  byte. The rules row that says so is the one that nearly went in wrong — the
  looser claim, *a byte search cannot find a character's bytes inside it*, is
  **false**: `9F 99 82` is found inside U+1F642 at offset 1. Those three bytes
  are not a `String`, and that is the whole of the argument. The rows now
  state both halves.

**The offsets are where the two backends stop agreeing, by design.** §Z3 makes
a `str_` offset *opaque* — a code unit offset on JavaScript, **a byte offset
here** — so `str_end("café")` is 5 and not 4. Eight of the eighteen therefore
cannot be in `beam-prim-diff` at all: comparing them would mean writing the
conversion, which is writing the primitive a second time. What pins them is
`geng_prim_rules`, where every row now states the byte offset this backend
answers, and the corpus, which compares the *composition* a program can
observe (`string-index-units`, `string-index-surrogate-half`,
`string-kernel-edges`) and which is backend-independent for exactly the reason
the offsets are not. `geng_prim_rules` is 190 rows; the differential is
**37,918 rows over 128 primitives, none disagreed**, with the ten whose answer
is not an offset in it and the two folds run against a fixed mixing function so
that a table of text can carry them.

**One real one, in `str_find_last`.** `lastIndexOf` searches **overlapping**
matches — `"aaa".lastIndexOf("aa", 1)` is 1 — and `binary:matches/2` answers
non-overlapping ones, so the obvious call would have lost it. It is a forward
walk that keeps the last match starting at or before the offset and stops as
soon as one starts past it.

**And then two cases ran and failed, which is what a group landing looks
like.**

- **`accept/debug-todo`.** `erlang:error({geng_todo, Place, Message})` reached
  `geng_rt:run_main`'s catch-all, which printed the term with `~p`. §E18.7's
  second row says *the error, on standard error*, and the corpus pins the
  words: `Debug.todo` on the other backend is
  `throw new Error(place + "\n\n" + message)`, which node reports as `Error: `
  and the place. `crashed/1` classifies the payload now and writes those bytes.
  Core produces no other `ECrash` (§L4), so the other three tags still fall to
  `~p`, which names the term rather than inventing a wording nothing pins.
- **`accept/core-time` said `the zone is named: no, an offset`.** §BM19.2's
  `getZoneName` asked `TZ` and nothing else, on the reasoning that OTP exposes
  no tz-database name — which is true of OTP and not of the *host*.
  `Intl.DateTimeFormat().resolvedOptions().timeZone`, which is what the
  JavaScript row calls, reads the same place a Unix host keeps it: it asks
  `/etc/localtime`'s symlink into the zoneinfo tree, then `/etc/timezone`, and
  falls back to the offset when neither says anything. So does this now. **A
  divergence record was the wrong answer and was nearly the one taken**: the
  case passes on the BEAM the moment `TZ` is set, so a record saying *this
  target answers an offset* would have been a lie on any machine with `TZ`
  exported, and `run.py` fails loudly on a stale one. The fallback is not dead
  code — it is what a host with no zoneinfo answers, Windows among them, and
  it is why `ZoneName` has the constructor. `geng_core_ext_rules`' row states
  that each answer is well formed rather than which one arrives, because that
  is the host's to decide.

**What the corpus says.**

| | §BM19.4 | `IntOp` | `FloatOp` | `ConvOp` | `StrOp` |
|---|---:|---:|---:|---:|---:|
| `accept` cases passing | 1 | 1 | 1 | 1 | **3** |
| skipped for a JavaScript-only feature | 25 | 25 | 25 | 25 | 25 |
| skipped because the backend has no Erlang yet | 105 | 105 | 105 | 105 | **103** |
| distinct primitives those cases want | 151 | 99 | 77 | 46 | **29** |
| binding refusals across them | 2,986 | 1,952 | 1,653 | 1,128 | **538** |

The 29 that remain are exactly the four groups left: `ArrOp`'s three,
`BytesOp`'s eight, `TransientOp`'s seven and `TaskOp`'s eleven.

### BM19.9 · `ArrOp`, `BytesOp` and `TransientOp`: 95 of the corpus runs

The fifth commit's fifth group, and the one that turns the target on: **95
accept cases pass, one diverges, and the only ten the backend still refuses
want `TaskOp`.**

**`ArrOp` and `BytesOp`'s readers are one call each.** An `Array` is a flat
tuple, so `arr_set` is `setelement/3` and — the pleasant surprise —
`arr_insert` and `arr_remove` are `erlang:insert_element/3` and
`erlang:delete_element/2`, which the BEAM has as BIFs where JavaScript has
`toSpliced`. A `Bytes` is a binary, so `bytes_slice` is a sub-binary and O(1)
as a `DataView` is, and **`bytes_eq` is `=:=`**: content and not identity, for
nothing, where JavaScript writes the loop over two views at different offsets
(core#137).

**The two transients are the only representations in the table that had to be
designed, and both were measured before they were written down.**

JavaScript's transient is a mutable buffer with an `escaped` flag: it writes in
place when it owns the buffer and copies when it does not, so the *type* is
persistent even though the common use is linear. An immutable structure is that
contract for nothing; the question was which one.

- **The bytes transient is the written prefix**, `{geng_bt, Size, Filled}`, and
  `bt_to_bytes` pads to `Size` — `bt_new`'s zero fill arriving at the end
  rather than at the beginning. A write at `byte_size(Filled)` is
  `<<Filled/binary, Chunk/binary>>`, which the emulator does in place and grows
  geometrically, and that is every write `core` makes: `Bytes.Encode.write`
  works each offset out from the widths before it. **Measured: 0.03 µs a byte,
  flat from 10,000 bytes to 1,000,000** — so the append optimization is engaged
  through the tuple and the thing is linear.
- **The array transient is stdlib's `array`**, `{geng_tr, Live, array()}`, with
  `Live` beside the tree because `tr_set` may write past it and must not move
  it, which is what `Array.sort` does and what JavaScript's `trSet` also leaves
  alone. **Measured: 0.10 to 0.19 µs an element for push-and-convert from
  10,000 to 1,000,000, and 2.2 µs an element for `Array.sort`'s shape at
  100,000** — log n, as the tree says.
- **A flat tuple was the obvious choice and is wrong, which is why it was
  measured rather than argued.** `erlang:append_element/2` and `setelement/3`
  both copy: push-and-convert is **91 µs an element at 100,000, 650× the
  `array`**, and the merge-pass shape is **893 µs an element, 400×**. Both are
  quadratic and both are what `Array.map` and `Array.sort` do.

  *Amended by D717 and D722 (`m3-pushlast.md` §PL22, 2026-10-14).* The array
  transient is now the `Array`'s own persistent 32-way tree (D715),
  `{geng_tr, Live, Tree, Focus}`, with the leaf being written held apart as
  the focus. A push costs 2.5 times less than `array:set`, and the focus
  makes a merge pass copy one path per 32 writes: `Array.sort` of 4,096,000
  random elements takes 21 s where it took 40 on `array`.

The differential grew the containers, and two of its names are **compositions
and say so**: a transient is a `DataView` on one backend and a tagged tuple on
the other, so what travels is the pipeline each exists for — `bt_build` is
`bt_new`, a run of writes and `bt_to_bytes`, and `tr_build`/`tr_reverse` are
the loops in `Array`. The write plans include the three shapes `core` never
makes — a gap, an overwrite, and a write ending past what was written — and all
three agree with the `DataView`. **38,252 rows over 142 primitives, none
disagreed**; `geng_prim_rules` is 217 rows.

**Then 91 cases ran at once, and seven failed. Every one was a real defect.**

- **A string literal did not compile, four times.** `Erl.binary` wrote the
  whole string as one quoted Erlang string with `\x{…}` escapes. Erlang's
  *scanner* refuses a `\x{…}` naming a noncharacter — `\x{FFFE}` is
  `illegal character` — and `\x{0}` runs the string on past its closing quote.
  A literal is a run of segments now: printable ASCII as a quoted run and every
  other character as `16#XXXX/utf8`, which is the binary syntax's own encoder
  and is an integer the scanner never reads as a character. `"café"` is
  `<<"caf", 16#E9/utf8>>`.
- **`core`'s JSON parser indexed inside a character.** `Json.Value`'s
  `stringProblem` scans from `open + 1`, which is right where `open` is a
  string's opening quote — and it is also reached where an object key is *not*
  quoted, `closing` being -1 for that reason rather than for an unterminated
  string. There `open` is whatever character was there, and `open + 1` is
  inside it wherever an offset is a byte. `{🇨🇭}` is
  `n_object_emoji.json` in JSONTestSuite, and `str_char_at` had nothing to
  decode at offset 2. It is `primNext s open` now. **JavaScript hid it**:
  indexing a lone surrogate half is defined there, so the wrong offset produced
  a scan that was discarded anyway. Nothing observable changes on any backend —
  the answer on that path is thrown away and `keyProblem` writes the message —
  and `json-test-suite`'s 268 files and `json-test-suite-messages` pass on the
  BEAM.
- **A kernel call was emitted as a call to a module that does not exist.**
  `ffi.md` F7: there is no BEAM kernel. `Basics.pow` and `Math`'s
  transcendentals are still `Math.js`, which is A9's port and `warts.md` X4's
  hole, and the backend emitted `kernel@Basics:pow(…)` and built a program that
  died with `undef`. `globalCall` refuses a `gren/kernel` home now — which is
  the same rule `Geng.Beam.Prim` applies to a primitive `geng_prim` has not
  got, for the same reason — so the two cases are a measured skip naming *the
  kernel module Basics*. They are the same two `beam.py`'s link half skips.
  `Link.classify` tested `q.home.package == "gren/kernel"` and the package is
  spelled `kernel`, so that branch had never fired; it is right now and the 129
  compared links are unchanged.
- **`accept/bytes-widths` is a divergence, and it is A1's.** Four of its 110
  rows decode a NaN whose payload is not the quiet one and ask for the bits
  back. JavaScript keeps them, because a `Float64Array` and a `BigUint64Array`
  over one buffer move bytes and not values. **Erlang cannot hold a non-finite
  float at all, so A1's `nan` is one value with no payload**, and the round
  trip writes back `7ff8…`. Every other row, the finite floats and the
  infinities included, is the same on both. A2 is why this costs nothing else:
  every NaN is one equivalence class, so no Geng program can tell two apart
  except by their bits, which is this case and nothing in `core`. Recorded in
  `corpus/accept/bytes-widths/divergence.txt` with `resolved-by: nothing`.

**What the corpus says.**

| | §BM19.4 | `IntOp` | `FloatOp` | `ConvOp` | `StrOp` | containers |
|---|---:|---:|---:|---:|---:|---:|
| `accept` cases passing | 1 | 1 | 1 | 1 | 3 | **95** |
| diverging | 0 | 0 | 0 | 0 | 0 | **1** |
| skipped for a JavaScript-only feature | 25 | 25 | 25 | 25 | 25 | 25 |
| skipped because the backend has no Erlang yet | 105 | 105 | 105 | 105 | 103 | **10** |
| distinct primitives those cases want | 151 | 99 | 77 | 46 | 29 | **11** |
| binding refusals across them | 2,986 | 1,952 | 1,653 | 1,128 | 538 | **46** |

The eleven are `TaskOp`'s: `task_fail`, `task_on_error`, `task_concurrent`,
`task_race`, `task_bracket`, `task_map2`, `task_spawn`, `task_kill`,
`source_new`, `source_next` and `source_close`. Every one of them is already
written — they are `geng_rt`'s, and §BM19.1's gate has held them since the
first commit — so the sixth group is the door and not the room. The eight
cases behind it are `bracket-nested`, `bracket-release-on-failure`,
`concurrent-cancel-waits`, `main-stalled-exit-status`, `prim-coverage`,
`task-combinators`, `task-race` and `time-every`, which is where §E18 stops
being a runtime with a gate of its own and starts being what the corpus runs.

### BM19.10 · `TaskOp`: the table is complete, and the corpus runs

The sixth group and the last: `TaskOp`'s thirteen live of fourteen —
`task_finally` is retired by D282 and keeps its code with no type. **All 171
live primitives are implemented**, and the corpus is 151 pass, 2 diverges, 33
skip and nothing failing.

**Every one of these was already written**, because §BM19.1's commit was the
runtime and §E18 is what it implements. So the group is the *seam* and not the
work: a call in `geng_prim` under the primitive's own name, so that an emitted
`EPrim` needs no table — and three conversions the scheduler has no business
knowing about.

**Geng's `Array` is a flat tuple (C7) and the scheduler's lists are lists.**

- `task_concurrent : Array (Task x a) -> Task x (Array a)` converts at both
  ends, and the answer converts **inside** the task: an `and_then` on the
  front, because the conversion has to happen when the scope settles and not
  when the node is built.
- `task_race` takes the first task apart from the rest, as `Task.race` does, so
  a race can never be given none (D110); only its argument converts.
- `source_next` is the one that matters most. §E18.8 makes it answer `[V]` or
  `[]` rather than a `Maybe`, so that nothing the runtime provides names a Geng
  constructor (D254) — and the Geng type is `Array a`, so the list becomes a
  tuple here. **D254 is a rule about the runtime, and a primitive is not the
  runtime**, which is exactly why the conversion belongs in `geng_prim` and not
  in `geng_rt`.

`geng_prim_rules` is 229 rows, with the last twelve on this seam: the two
bracket orders, a scope settling on a failing child, `concurrent` of none
answering `{}` and not `[]`, and a source's event arriving as a one-element
array.

**The last failure was `accept/main-stalled-exit-status`, and it is D372.**
§E18.7's third ending — `main` waiting and nothing still running able to answer
— needs a backend that knows what can still deliver. On JavaScript that moment
is node's `beforeExit`. **A BEAM node with no runnable process is an ordinary
idle node**, and the things that could still answer (a timer, an extern holding
a cancel, a foreign process linked into the tree) are not a set the runtime
enumerates. `warts.md` X23 is the question, §E18.7 leaves the row to whichever
backend can answer it, and D372 decided a year of this project ago that the
BEAM's answer for now is a recorded divergence.

**A hang is a divergence the harness could not see, so `run.py` grew a header
for it.** `# hangs: yes` says the program does not finish: there is no output
to compare and no status to check. The program is given **15 s** to prove it —
not the case's timeout, because a hang costs whatever it is allowed on every
run of the corpus — and the body of the record is what it wrote before it
stopped, which is `before the wait`, so the case's real claim (*what was
written before is not lost*) is still held. Finishing where a `hangs` record
says you do not is a failure, the same loudness a stale output divergence gets;
that path was checked by pointing the record at `geng-hs` and watching it fail.

**What the corpus says, and it is the last row of this table.**

| | §BM19.4 | `IntOp` | `FloatOp` | `ConvOp` | `StrOp` | containers | `TaskOp` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `accept` cases passing | 1 | 1 | 1 | 1 | 3 | 95 | **102** |
| diverging | 0 | 0 | 0 | 0 | 0 | 1 | **2** |
| skipped for a JavaScript-only feature | 25 | 25 | 25 | 25 | 25 | 25 | 25 |
| skipped because the backend has no Erlang yet | 105 | 105 | 105 | 105 | 103 | 10 | **2** |
| distinct primitives those cases want | 151 | 99 | 77 | 46 | 29 | 11 | **0** |
| binding refusals across them | 2,986 | 1,952 | 1,653 | 1,128 | 538 | 46 | **0** |

**`accept/prim-coverage` passes**, which is the case D337 wrote for exactly
this: one program that reaches every live primitive, so that a backend which
has not implemented a group fails there first. It is the whole table run once
and compared with the JavaScript target's output.

The two cases still skipped are `float-transcendentals` and
`float32-single-precision`, which want `Basics.pow` and `Math`'s
transcendentals — a kernel module, which a BEAM program has none of (F7). They
are A9's port and `warts.md` X4's hole, they are the same two `beam.py`'s link
half skips, and they are the only thing left between this backend and the whole
accept corpus.

**The goldens that moved, and one that should have moved a commit earlier.**
`harness/core-golden/deps.sha256` and `passed/deps.sha256` are 23 rows
different and every one of them is `core.Json.Value` — §BM19.9's fix to
`stringProblem` changed that module's Core, and the gate was not re-blessed in
the commit that changed it. `fmt.py` compares the *formatted* sources' Core
against the same golden, so it failed for the same reason and not for a second
one. Nothing else in 134 items moved. `harness/wire/SIZES.txt` and
`COVERAGE.txt` are 137 bytes and a handful of counts different for the same
reason: a `let` in `stringProblem` is a node on the wire.

**The twelve gates.** All green. `run` is **2,639 s** and **1,488 case-runs**
at **1,297 pass, 35 diverges, 156 skip**, where §BM19.4 measured 1,196, 33 and
259 — the 101 that moved are this commit's, and the two new diverges are the
two this commit recorded. The twelve together are **2,712 s**, `fmt-fuzz`
included, which is inside §BM19.4's 2,328 s for eleven plus the fuzzers.

**What §BM17.8's fifth commit cost and what it found.** Six commits, 158
primitives, `geng_prim.erl` from 111 lines to 1,118, `geng_prim_rules` from 35
rows to 229 (175 lines to 945), and a second gate half —
`harness/beam-prim-diff`, 615 lines — that is 38,252 rows against the
JavaScript the other backend emits. It found four
defects that were not in the primitives at all: a string literal Erlang's
scanner would not read, `core`'s JSON parser indexing inside a character, a
kernel call emitted as a call to a module that does not exist, and `TZ` being
the only place the BEAM asked for a time zone. Three of those were latent on
JavaScript and one was a hole in `core` that JavaScript's indexing rules hid.
That is what §BM17.6 wanted a second backend for.

## BM20 · What is left, measured — §BM17.8's sixth commit and after

§BM17.8's six commits are five done and one to define. Items 2 and 3 of the
sixth — D372's divergence record and `geng-beam` joining `gates.py` — landed in
§BM19.10 and §BM19.4, so what "the rest of §E18" means is the only question,
and it is smaller than the list it came from. **This section measures every
piece that is left, so that the next session picks rather than surveys.**

### BM20.1 · D385 is answered: the atom limit is not a problem

D385 said the 255-byte atom limit is **measured before it is worked around**,
and that the corpus is asked first. It has been. Every accept case the backend
can emit was compiled to a stage directory, the backend run over it with
`--emit`, and the `-export` lines of the Erlang it wrote counted:

| | |
|---|---:|
| programs emitted | 107 |
| distinct modules across them | 58 |
| distinct exported atoms | 1,559 |
| **longest function atom** | **48 bytes** — `$i$Inspect$CustomTransformationAction$inspect$s0` |
| **longest module atom** | **52 bytes** — `github_dcom@geng_hlanguage@protobuf@Protobuf@Unknown` |
| atoms over 64 bytes | **0** |

So `gren-beam/prototype.md` §3.1's truncate-and-hash is **not work this project
has**. Specialization's `$s<n>` suffix adds three or four bytes and a class
method's `$i$Class$Type$method` is bounded by the type's own name, so the
length is the *source's* and not the mangling's — a 255-byte atom needs a
200-byte type name. The answer to D385 is: nothing to do, and the rule to keep
is that a name over the limit is a compile error with a clear message rather
than a silent truncation, which is `erlc`'s behaviour already.

One thing the scan showed on the way past: `Erl.atom` writes a non-ASCII
identifier as `\x{…}` inside a quoted atom — `name\x{627}\x{644}\x{627}\x{633}\x{645}`
is in the corpus and compiles. That is the same escape form that was **wrong**
inside a string (§BM19.9), and it is safe here for a reason worth writing down:
the characters Erlang's scanner refuses in `\x{…}` are the noncharacters and
the surrogates, and none of them is a character a Geng identifier may contain.
It is safe by an argument rather than by a test, which is what this paragraph
is for.

### BM20.2 · D383's tiering: the number that decides it

A top-level value is an `f/0` that recomputes (D383's first tier). Counted the
same way, over the same 107 programs, and telling a *value* from a function by
C3's dual entry — a function exports `f/N` and `f/0`, a value only `f/0`:

| | median | max |
|---|---:|---:|
| bindings per program | 102 | 833 (`prim-coverage`) |
| **top-level values per program** | **8** | **82** (`prim-coverage`) |
| emitted Erlang per program | 39 KB | 541 KB (`prim-coverage`) |

**Eight values a program is not a memoization problem**, which is the finding.
D383's second tier — a `persistent_term` memo — is for `core`'s
`Unicode.Tables` and `String.Ryu.Tables`, and what it needs is not this count
but the cost of *rebuilding one of those two* against the cost of the global
scan `persistent_term:put` triggers. That is a measurement of two values, not
a survey, and it wants a program that reaches them in a loop.

### BM20.3 · The rest, in the order it is worth doing

Each of these is a piece the fifth commit left, with what it is and what it
would cost. Nothing here blocks the corpus: 151 of 186 case-runs pass today.

1. ~~**The `-file` attributes**~~ (prototype §5.8). A line per top-level form,
   and the prototype's most reliable finding was six-for-six: every project
   threaded spans as far as the printer and none shipped the attribute. This
   has not shipped it either. It is what makes a BEAM stack trace name a Geng
   line, and it is the cheapest thing on this list. **Done — §BM21**: 28,363
   forms, every one with an attribute, 92.4% of them reporting only rows
   inside the definition they name.
2. ~~**D384's build output.**~~ `erlc` writes `.beam` files and the build writes an
   escript beside them. `run.py` runs `erl -noshell -pa … -s geng_main main`
   today, which is neither. The escript is what a *user* runs; the directory is
   what OTP interop and a release want. **Done — §BM22**: the escript is a zip
   archive carrying the runtime, it is what `run.py` runs on all 186 case-runs,
   and `beam.py` holds the two artifacts to the same bytes.
3. ~~**§BM17.5 and D382's end state**~~: the backend behind
   `geng make --target=beam`, in one process. **Done — §BM23 and §BM24**: the
   compiler binary did not change at all — `backendFor Target.Beam` is still
   `Nothing` — and what was missing was one field in `compiler-node`, two
   `[sources]` rows and `Terminal.Beam` in the fork. §BM24 folded `erlc` and
   the escript in behind it, with the runtime carried in the compiler (D389)
   and the toolchain paths overridable (D390), so the corpus target is one
   step and it runs the command a person runs.
4. ~~**D386's `-spec` emission**, and `dialyzer` over the result.~~ Core carries
   every node's type (C2), so the specs are nearly free, and the arity is the
   graph's and never the arrow count. It is a verification layer over a backend
   that works, which is what makes it *after* and not before. **Done —
   §BM26**: 1,583 specs over `prim-coverage`, and `dialyzer` found two
   primitives that could hand back a value their Geng type forbids.
5. ~~**A9's port, which is two cases.**~~ **Done — `m2-fdlibm.md` §FD13**: the BEAM
   passes both cases, and `beam.py`'s link half holds 131 of 131. `float-transcendentals` and
   `float32-single-precision` are the only accept cases the BEAM refuses, and
   `warts.md` X4 now says so in those words. Until then the refusal is by name
   — `globalCall` errors on a `kernel` home — rather than a substitution of
   Erlang's `math`, so the harness reports what is missing instead of a
   divergence in the last bits. **Surveyed 2026-09-20 — `m2-fdlibm.md`.**
   `math` would not have served even as a stopgap: it raises `badarith` where
   Geng answers `nan` (§FD2). A Geng `log` runs 40.4× `math:log` as
   compiled, and 7.6× written by hand. The difference is the emitted float
   arithmetic, one `try` and two remote calls an operation (§FD3).
   **Started 2026-09-20 — §FD10**: D391's word primitives are in
   `geng_prim`, and `Math.logBase` is Geng, so `float-transcendentals` now
   links eight kernel names, not ten, four since §FD11 ported the
   inverse trigonometry, and one since §FD12, `Basics.pow`. `float32-single-precision` reaches
   only `Basics.pow` and is unchanged.
6. ~~**Move the `erlang` pin past `erlang/otp#10077`** (§BM19.7).~~ A toolchain
   bump every gate runs on, worth doing on purpose with the twelve gates around
   it rather than inside a group. **Done — §BM27**: OTP 27.3.4.17, pinned by
   nixpkgs revision because devbox's search index stops at 27.2.
7. ~~**The four shapes the emitter refuses by name**~~, each in `cannot` rather
   than compiled wrongly, and none of them reached by any corpus case: a
   mutually recursive join group, an `ELetRec` whose members are not functions,
   an array pattern with a tail, and an extern with no `erlang` row. The first
   wants lambda-lifting to module-level functions; the rest want a program that
   asks. **Done — §BM28**: two were reachable from ordinary source and are
   emitted (D397); two are refused by every stage of the compiler.
8. ~~**`Task.parallel`** (D373)~~, which is `core`'s and portable and is the one
   place D375 starts an Erlang process. It wants the runtime of §BM19.1 — which
   exists — and a corpus case holding it to `concurrent`'s contract on every
   target. **Done — §BM29**: the primitive `task_parallel` (D398), and
   `accept/task-parallel` on all seven Geng targets.

**The half of `geng_rt` no corpus case reaches** is what `geng_rt_rules` is
for, and it is still doing that job: `Task.parallel`'s remote scheduler, the
`gen_server` callback (§BM4), `spawn_tree`/`kill_tree` for D368's supervised
`Task Never {}`, and a foreign process crashing inside a scope. Item 8 is the
first of those to get a Geng caller; the rest wait for §BM4's interop work,
which is M2's second half and not this commit's. *Item 8's is done (§BM29): `Task.parallel`
reaches `remote` and `kill_tree` from Geng, and `geng_rt_rules` holds them to
seven rows of their own.* *The interop work starts as a survey,
`m2-interop.md` (2026-09-21).*

*Every item on this list is closed: 1 to 4 in §BM21 to §BM26, 5 in
`m2-fdlibm.md` §FD13, and 6 to 8 in §BM27 to §BM29. The paragraph above is out
of date in its own terms as well — `Task.parallel` has `accept/task-parallel`,
the `gen_server` callback has `corpus/interop/otp-server`, and
`spawn_tree`/`kill_tree` carry D368's supervised `Task Never {}` in
`corpus/interop/otp-worker` (D406, `m2-interop.md` §EI16). What M2's second
half then asked of this backend is §BM33.*

## BM21 · The `-file` attributes: a stack frame names a Geng line

§BM20.3's first item, and the first taken off that list. A BEAM stack frame
named the Erlang the backend wrote — `{core@Basics,apR,2,[{file,"core@Basics.erl"},{line,7}]}`
— which is a file that exists only inside `.beam-out` and a line that means
nothing to anyone. It names the Geng source now.

`gren-beam/prototype.md` §5.8's finding was six-for-six: every project that
compiles to the BEAM threads source spans as far as its printer, and none of
them ships the `-file` attribute that turns them into something the runtime
reports. This project had done the same thing — Core carries every node's span
(C5), `Geng.Beam.Emit` had them in hand at every form, and wrote none of them
down.

### BM21.1 · Where the attribute goes, and the line it carries

`-file(Name, Line)` is a form-level attribute, so there is one before every
emitted form: before the `f/N` that holds a binding's body, before the `f/0`
that answers C3's curried chain, and before both halves of an extern.

**The line is `startRow - 1`, and the off-by-one is measured rather than
assumed.** `erlc` numbers the attribute's *own* line `Line`, so the function
head on the next line is `Line + 1` and the first line of its body is
`Line + 2`. A Geng definition is written

```
foo a b =
    bar a b
```

— the name on one row and the body on the next — and that is the shape this
emitter writes too, so `startRow - 1` puts the head on the row the definition's
name is on and the body's first line on the row after it. Four spot checks
against the sources, from the emitted `core@Basics.erl`:

| attribute | head reports | and that row is |
|---|---:|---|
| `-file("core/Basics.geng", 2092)` | 2093 | `apR x f =` |
| `-file("core/Basics.geng", 348)` | 349 | `divInt : Int -> Int -> Int` |
| `-file("core/Basics.geng", 1490)` | 1491 | `    eq a b =` |
| `-file("app/Main.geng", 22)` | 23 | `main =` |

The second and third are what a top-level binder's span *is*, and both are
right. `Core.Lower.Module` writes one against the located **name** — so a
`@prim` declaration with no body has its annotation's row, which is the only
row it has, and an instance method has the row of the method inside the
`instance` block rather than the block's. `startRow` is all there is: the span
of a top-level binder starts and ends on one row, so there is no end row here
to place anything against.

**The name the attribute carries is a name and not a path**, and that is C5's
rule and not this emitter's shortcut: a `FileEntry` keeps a module name because
a path is where a machine happened to keep the source and byte-identical Core
cannot survive one. So `Erl.sourceName` writes the package and the module path
under it — `core/Basics.geng`, `app/Harness/Runner.geng`,
`github.com/geng-language/protobuf/Protobuf/Wire.geng` — which is enough to
find the file by hand and is the same string on every machine. Nothing in it
needs escaping: an Erlang string literal ends at a `"` or a `\`, and neither a
package name nor a module name may hold one.

The file is the *span's* and not the enclosing module's, because C5 gives a
span a file id for exactly that reason. That needed one thing from the linker:
`Link.Program` carries `files` now, the span table of every module a reached
binding or extern came from, because a span's id indexes the table of the
module it was lowered in and the link had been dropping those tables on the
floor.

### BM21.2 · What a stack frame says now

`core`'s `apR` is `f x`, and handing it something that is not a function is the
shortest way to make emitted Geng code raise a host exception:

```
{error,{badfun,not_a_fun},
       [{core@Basics,apR,2,[{file,"core/Basics.geng"},{line,2094}]},
        ...
```

`vendor/gren-lang/core/src/Basics.geng:2094` is `    f x`. That is the whole of
the finding.

**Where it shows.** `geng_rt:crashed/1` formats a Core `Crash` with the words
the corpus pins and no stack — `accept/debug-todo`'s first line of standard
error is stock's ``Error: TODO in module `Main` on line 37`` on every backend,
and that is unchanged. What falls to its `~p` is an exception *no* `ECrash`
raised: a primitive handed the wrong shape, a `case` with no clause, an
`erlang` extern row that errored. Those are the failures where a line number is
the whole of the debugging, and they are also what an Erlang caller of a Geng
function sees (§BM4's interop work), where the frames are the only thing the
caller gets.

**It changes `erlc`'s diagnostics too, which is the one cost.** A syntax or
scope error in generated Erlang now reads
`core/Basics.geng:2094:5: variable 'Unbound' is unbound` — a Geng file and row
for a defect that is the *backend's*. The emitted `.erl` is still there under
`--emit` and still carries the attribute, so the form is found by searching for
the same two numbers; but a reader who does not know the attribute is there
will look in the wrong file first. That is the trade the attribute is: the
diagnostic points at the code someone wrote rather than at the code a program
generated, and it is right for every reader but the one debugging the emitter.

### BM21.3 · The drift, measured

An attribute is form-level and Erlang has nothing that moves a line *inside* a
form, so an emitted line's number is its offset from the attribute and not the
row of the Geng expression on it. The head is exact; everything after it counts
on. **How far that goes is a measurement, and it is a small one.** All 107
accept cases the backend can emit, every form:

| | |
|---|---:|
| forms emitted, all with an attribute | 28,363 |
| **two lines — a head and one body line** | **22,805 (80.4%)** |
| median form | 2 lines |
| longest form | 259 lines |

A two-line form has almost nowhere to drift to: it reports the definition's
own row and the row after it, which is where the body of a definition that has
one is. For the rest, the
form's rows were checked against the definition's own extent in the Geng source
— the rows up to the next line at or below its indentation, which is the method
of an instance as much as a top-level value:

| | |
|---|---:|
| forms reporting only rows inside their definition | **26,219 (92.4%)** |
| forms that can report a row past it | 2,144 (7.6%) |
| rows past, median / p90 / max | 2 / 15 / **136** |

The worst is `core/Json/Value.geng:1083`, 172 emitted lines against a
definition 36 rows long. **The file is right for every one of the 28,363, and
the head row is exact for every one of them**; what 7.6% of forms can do is
report a row belonging to the next definition down.

Closing that gap is not a line of code — it is the abstract format instead of
text, which is `erl_parse` forms carrying a location per node and
`compile:forms/2` in place of `erlc`. §BM17.3 chose text because almost every
Core node is a call or a literal and four constructs are the only syntax with
any precedence, and that reason still holds against 92.4%. It is a rewrite of
the emitter for the last 7.6% of forms and the last row of a stack frame, and
it is not this commit's.

### BM21.4 · The gate

Two things hold the attribute in place, and neither is a list to keep.

**The emitter cannot write a form without one.** `Emit.Fn` carries `at`
beside `spec` and `text`, so a new kind of emitted function — item 7's
lambda-lifted join group, when it comes — has to say what Geng row it came
from or it does not compile. Glued onto `text` it would have been invisible
to the next author.

**And `beam.py` looks at the emitted Erlang.** The same `accept/prim-coverage`
the prim table is compared on is asked for Erlang instead of a report, and
every form in its 38 modules must carry an attribute whose file exists in this
checkout and whose head row is a line of that file — 1,583 forms over 38 Geng
sources, for one more backend run over a stage directory that is already
there (**1,639 forms over 39 sources** as of 2026-09-22, the same check over a
program that has grown). It is the one check that needs the
checkout: the attribute names a package and a module, and `SOURCE_ROOTS` in
the gate is the other half of that map, which is where a *path* belongs.

Three faults were introduced into a copy of the emitted output to see that it
is not vacuous — a row past the end of the file, a file that is not there, and
a form with its attribute removed — and it named all three.

### BM21.5 · What it costs

Nothing that was measured:

| | before | after |
|---|---:|---:|
| emitted Erlang per program, median | 39 KB | 46 KB |
| emitted Erlang, max (`prim-coverage`) | 541 KB | 594 KB |
| `.beam` for `prim-coverage`, 39 modules | 672,656 B | **669,604 B** |
| `erlc` over those 39 modules | 0.96 s | 0.96 s |

The attributes are 12.7% of the emitted text at the median. They make the
`.beam` 3 KB *smaller*, which was not expected and is not chased here: the line
table was there either way, and what changed is the numbers in it. `erlc` takes the
same time, to three runs each.

## BM22 · D384's build outputs: a directory, and an escript that carries the runtime

§BM20.3's second item. `run.py` ran a BEAM program with

```
erl -noshell -pa .beam-out -pa <the run's ebin> -s geng_main main
```

— an incantation that names two directories on a machine, which is a thing a
harness does and not a thing anyone is handed. D384 says a build writes
`.beam` files into a directory **and** an escript beside them, because neither
is derivable from the other: the directory is what a release, an `erl -pa` and
a `gen_server` host load modules out of, and the escript is one file that runs.
Both exist now, and the escript is what the corpus runs.

### BM22.1 · What the escript is

An escript is a two-line header and then a payload, and the payload may be
Erlang source, one `.beam`, or a **zip archive**. It is the archive here, so
the escript is self-contained: the emitted modules and the runtime are both
inside it, and it runs from a directory holding nothing but itself with no
`-pa` on the command line. That is the property that makes it an artifact
rather than a shorthand for the directory beside it.

```
#!/usr/bin/env escript
%%!-escript main geng_main
PK...
```

`-escript main geng_main` is there because escript enters `Module:main/1` where
`Module` is named after the escript *file*, and the file is named by whoever is
building — `app` under the harness, the program's name under `geng make`. The
emulator argument says which module to enter instead, so the name of the file
carries no meaning. `geng_main` accordingly emits **both** entries now
(`Geng.Beam.Emit.mainFile`):

| entry | who calls it |
|---|---|
| `main/0` | `erl -s geng_main main`, a release's boot, anything holding the directory |
| `main/1` | `escript`, and nothing else |

`main/1` drops its argument, which is the escript's command line. A Geng
program on the BEAM has no way to ask for its arguments — `Node` is a
JavaScript package and the BEAM's answer to it is M2's second half — so that
line is where the arguments will be handed over when there is something to hand
them to, and it is written down rather than left as a silent discard.

*That is where they were handed over, at `m2-interop.md` §EI15 (D406): `main/0`
is `main(init:get_plain_arguments())` now, `main/1` passes its argument to
`geng_rt:run_main/2`, and the runtime keeps it in a `persistent_term` for the
`beam` package's `Beam.getEnvironment` to read. Nothing is discarded.*

**What goes in the archive** is every `.beam` in the directories the build
names, except the `*_rules` modules: `geng_rt_rules`, `geng_prim_rules` and
`geng_core_ext_rules` are the gate's, one `main/0` each over §E18's rules and
D387's calling convention, and no program calls one. `geng_rt_server` does go
in, at 1,540 bytes, although only the rules call it today — it is §BM4's
`gen_server` glue and it becomes runtime the moment interop lands, and a second
exception to unwind is worse than 1.5 KB. *Amended 2026-09-21
(`m2-interop.md` §EI12): interop's decision went the other way. A real
`gen_server` wrapper is `geng/beam`'s (D406), so `geng_rt_server` stays the
rules' glue and is no longer carried into a build. And since §EI16 the rules no
longer use it either: `bench/beam-interop` keeps it for its probes.*

### BM22.2 · Where it is written, and by what

`packages/beam-backend/build/geng_escript.erl`, which is a new directory in the
package: the Erlang the *build* runs, as `runtime/` is the Erlang the program
runs. It is Erlang and not Geng because `escript:create/2` is what writes the
format, and it is in the package and not in the harness because the build that
calls it is the harness's today and `geng make`'s tomorrow (D382) — §BM20.3's
item 3 moves the caller and not this.

A build is four processes now:

```
GENG_STAGE_WRITE=passed:.beam-stage          the front end and the passes
node beam-backend .beam-stage --emit=.beam-out     Core -> Erlang
erlc -o .beam-out .beam-out/*.erl                  Erlang -> .beam
escript geng_escript app .beam-out <ebin>          -> the escript
```

and `run.py` runs `./app`, by its shebang, because `escript` is in the devbox
profile and the target already puts that on `PATH`. Nothing in the run command
names a directory, which is the whole claim.

**It is reproducible.** A zip entry carries a modification time, so the same
modules would otherwise make a different escript every build; each entry is
written with a fixed one and the names are sorted, and two writes of the same
39 modules are byte-identical. A build output that changes when nothing did is
a determinism wart and this one costs nothing to avoid.

### BM22.3 · What it costs, measured

| | |
|---|---:|
| the runtime, 8 modules of `.beam` | 68,904 B |
| the same, in the archive | 56,043 B |
| **a small corpus program** (8 emitted modules, 11,864 B of `.beam`) | **64,070 B** |
| **the largest** (`prim-coverage`, 39 emitted modules) | **230,026 B** |
| writing one, small / largest | 0.114 s / 0.127 s |

Those are two programs and not a census — the corpus was asked about atom
lengths in §BM20.1 and is not asked again here, because the shape of the answer
is already visible in them. The floor is the runtime and it is 56 KB, which is
what a self-contained artifact costs: `geng_prim` and `geng_rt` are 57 KB of
the 69 KB before compression, and every program carries both whether or not it
reaches all of either. Nothing prunes them, and pruning them is a link over the `.beam` import
tables rather than a rule — not this commit's, and worth nothing until a
program is small enough for 56 KB to be the story.

Writing the escript costs about **0.12 s a case**, and that is BEAM startup
rather than work: the largest program in the corpus is 0.013 s more than the
small one above. Over the corpus it is under 20 s on a `geng-beam` run of about
four minutes.

**Running it costs 8 ms a start.** Ten runs of `prim-coverage`, three trials
each, alternating:

| | per run |
|---|---:|
| `erl -noshell -pa .beam-out -pa ebin -s geng_main main` | 0.132 s |
| the escript | **0.140 s** |

That is the archive being opened, it is per process start and not per unit of
work, and the full corpus target came in at the same 151 pass / 2 diverges / 33
skip it had before. The eleven gates a non-syntax change needs are 2,325 s
against §BM21's 2,285 s, `run` 2,265 s against 2,220 s, and the whole corpus is
unchanged at 1,488 case-runs, 1,297 pass, 35 diverges and 156 skip.

### BM22.4 · What it fixes: a crash says something

The `erl -s` path answered an exception `geng_rt:run_main` does not catch — a
primitive handed the wrong shape, a `case` with no clause, a missing module —
by terminating the node *during boot*. Raising one on purpose under each path
is how the difference was measured; under `erl -s` it reads

```
Runtime terminating during boot ({{geng_crash,boom},[{geng_main,main,0,...}]})
Crash dump is being written to: erl_crash.dump...done
```

with exit status 1 and a 2.4 MB `erl_crash.dump` left in the working directory.
Three of them, 6.7 MB in all, were sitting in the harness's `geng-beam`
workspaces from that path. The escript prints a stack trace and exits 127:

```
escript: exception error: undefined function geng_prim:i32_add/2
  in function  app@Case:int/0 (app/Case.geng, line 59)
```

`app/Case.geng, line 59` is §BM21's `-file` attribute arriving where it was
meant to: the two commits compose, and a defect in the backend now reports the
Geng line that provoked it rather than a crash dump. Nothing the corpus pins
changes, because every Geng-level crash goes through `geng_rt:crashed/1` and
keeps the words and the status the corpus records — `accept/debug-todo` still
exits 1 with ``Error: TODO in module `Main` on line 37``.

### BM22.5 · The gate

**The escript is gated 151 times a run**, because it is what `run.py` runs; a
program whose archive is missing a module does not print what the case
specifies. What that leaves unwatched is the *other* artifact: once the escript
is what runs, `geng_main:main/0` and the directory are entered by nothing, and
they would rot.

So `harness/beam.py` runs one program both ways and requires the same bytes and
the same status: `accept/prim-coverage`, whose Erlang §BM21's check has just
emitted, compiled with `erlc`, built into an escript, and then run once from a
directory holding nothing but the escript and once with `erl -pa` over the
directory. 39 modules, a 224 KB escript, and the two agree. It costs about two
and a half seconds on top of a check that was already there — 1.1 s of `erlc`
over the 39 modules, 0.7 s to compile the runtime on its own, and 0.4 s for
the escript and the two runs.

Three faults were introduced to see that it is not vacuous, and each was named:

| fault | what happened |
|---|---|
| the runtime left out of the archive | the escript exited 127 where the directory exited 0 — `undefined function geng_prim:i32_add/2` |
| no `geng_main.beam` in the directories | refused: `no geng_main.beam: this is not a program` |
| the same module in two directories | refused, naming both paths |

The third is the one that is not about this corpus: two `[sources]` paths
offering the same module is exactly the shape §BM20.3's item 3 will make
possible, and a build that silently shipped one of them would be very hard to
see.

## BM23 · `geng make` is the whole build, and the backend is behind it

§BM20.3's third item, and D382's end state: a `beam` build is one command. It
was four processes a person had to know the shape of —

```
GENG_STAGE_WRITE=passed:.beam-stage geng make Main
node beam-backend .beam-stage --emit=.beam-out
erlc -o .beam-out .beam-out/*.erl
escript geng_escript app .beam-out <ebin>
```

— and the first two are now `geng make Main`. The last two are §BM24's.

**The compiler binary did not change.** Not a line of Haskell moved for this,
because §BM19.4's commit had already done that half: `Generate.emit` demands a
backend where a backend is needed rather than before the build, so a `beam`
build stops after the passes and writes its Core wherever `GENG_STAGE_WRITE`
says. `backendFor Target.Beam` is still `Nothing` and stays that way — the
handoff §BM17.5 predicted turns out to need nothing on that side at all. What
was missing was on the Geng side of the seam, and it was three things.

### BM23.1 · The three things, and the third checkout

**One field in `compiler-node`.** `Compiler.Backend.run` spawns the binary with
`MergeWithEnvironmentVariables` over a colour variable it makes up itself, and
`RunOptions` had no way for the caller to add to that. It has `environment`
now, a `Dict String String` that wins over the colour variable on a collision,
and it is the only reason this commit touches a third checkout. The alternative
was a `stage` field on the `Make` command's JSON, which would have put a
developer's switch into the protocol and made the REPL and `geng run` carry it;
`Core.Stage`'s switches are environment variables and stay that way, which is
what §BM17.5 meant by "no change to the seam".

**Two rows in the fork's manifest** — three, with `protobuf` under `core-wire`.
`packages/beam-backend` and `packages/core-wire` are `[sources]` paths beside
`packages/stream` and `packages/url`, which have been there since M1a, so
D382's "cycle in the checkouts if not in the build" is one this file already
had.

**`src/Terminal/Beam.geng` in the fork**, 273 lines, and a dispatch in
`Main.geng`: when the outline says `target = "beam"` and the command names an
entry point, the build runs the binary with `GENG_STAGE_WRITE=passed:<dir>`,
reads that directory back with `Geng.Beam`, and writes the Erlang. Everything
else about `make` is untouched — `resolveProject`, `verifyMakeFlags` and the
JSON command are the same for both paths, so what the two builds disagree about
is only what happens after the binary exits.

### BM23.2 · What a build leaves, and where

**D388 · A BEAM build writes `<output>` and `<output>.ebin/`.** `--output`
names the file a person runs, defaulting to `app` as it does for the Node
platform, and the modules go in a directory named after it beside it. The
directory is named after the output rather than being a fixed `ebin/` because
two programs built into one directory would otherwise share it, and a module
of one would end up in the other's archive — a collision that `--output` exists
to avoid and that a fixed name would reintroduce. It holds the `.erl` as well
as the `.beam` — all it holds today, since `erlc` is still the harness's step:
the generated Erlang is what a person reads when §BM21's `-file` attribute
points a stack frame at a Geng line, and keeping it costs a directory listing.

The passed Core goes in `<output>.ebin/geng-stage/`, **and it is removed once
the Erlang is written and left where it is when the build fails**, so a build
that the backend refused hands back the exact directory
`harness/beam-backend` takes as its argument. It is 75 files and 1.3 MB for a
corpus program against a 230 KB escript, which is the whole reason it does not
stay.

**The output directory is emptied of `.erl` and `.beam` before the build**, for
the reason the harness's driver empties its own: a module left from a different
program is a module that compiles into this one.

*Amended by D433, 2026-09-23 (`m2-otp-app.md` §OA8): the directory is
`<output>.otp/`, an OTP application — `ebin/` with the `.beam` files and
`<name>.app`, `src/` with the Erlang, each package's rows under `src/ext/`, and
a `rebar.config` — still named after the output for this section's reason.*

### BM23.3 · The three refusals

| what | what happens |
|---|---|
| `GENG_STAGE_WRITE` or `GENG_STAGE_READ` already set | refused, naming it |
| `--output=/dev/stdout`, `--output=x.js`, `--output=x.html` | refused, naming what a BEAM program is instead |
| `--output=/dev/null` | the ordinary build: it asks for no output, and the binary serves that by never reaching a backend |

The first is the one worth the code. A `beam` build sets `GENG_STAGE_WRITE`
itself, and silently overriding a value the person set would send a staged run
somewhere it did not ask for. `Core.Stage`'s switch is a developer's as much as
this build's, and the two cannot both have it.

### BM23.4 · What is shared, and what is written twice

`Geng.Beam.Build` is new in the package: `link`, `emit`, and the stage
directory's two file-name rules. It is the whole of what happens between
reading bytes and writing them, and it is in the package because there are two
drivers now — `geng make` and `harness/beam-backend`, which is what
`harness/beam.py` gates against the compiler's own linker. A rule that held in
one and not the other would be a rule the corpus does not state.

What is *not* shared is the file system around it, about 25 lines in each: the
package is `runtime = "any"` and reads and writes nothing, which is the
boundary that keeps a backend from being a build tool. The two callers want
different directories anyway.

**A shape the backend has no Erlang for is written verbatim on standard error**
rather than as one of the compiler's reports. It is not a problem with the
program — it is this backend being unfinished (§BM20.3's item 7) — and the
report machinery reflows text to the terminal width, which would wrap a list of
specialized binding names into something neither a person nor `run.py` can
read.

### BM23.5 · What it found: a reject case that passed for the wrong reason

`reject/extern-target-gating` is a program whose one extern has only an
`erlang` row, and it passed on `geng-beam` before this commit. It should not
have. The extern serves `beam`, so on that target the program is no rejection
at all; what rejected it was the compiler answering `NO BACKEND FOR THE TARGET`,
which it would have answered for any program whatsoever. Every reject case on
that target was being asked a question one step too early, and this is the one
case where the answer differed.

So the case pins `"application": {"target": "js"}` now, which is what its title
always said it was about, and every target asks it the same question.

**And its mirror exists for the first time.** `ffi.md` F8 writes the rule as a
BEAM build importing a `js`-only module, and the corpus could not hold that
direction while every BEAM build was refused for having no backend.
`reject/extern-target-gating-beam` is F8 as F8 writes it, and the refusal is
the one F8 specifies:

```
-- EXTERNS DO NOT SERVE THE TARGET ---------------------------------------------

This program is built for the beam target, and these modules it is made of have
externs with no implementation for it:

    the application
        Clock: now (js)
```

That is the value of moving the backend behind the command: the corpus had a
gate it could only test in one direction, and it was passing in the other for a
reason that had nothing to do with the gate.

### BM23.6 · What it costs

| | |
|---|---:|
| the front-end bundle, before | 2,326,089 B |
| the front-end bundle, after | 2,847,335 B |

**The compiler is 521 KB bigger**, 22%, and that is `packages/beam-backend` and
`packages/core-wire` compiled into it — the backend and the Core reader are the
compiler's now in the literal sense. It is the cost D382 named and took.

`harness/run.py`'s `geng-beam` target is three steps where it was four, and the
step that went was a whole `node` process start per case.

**Twelve gates green in 2,625 s.** `run` is 1,496 case-runs where §BM22 left it
at 1,488: the eight are the new reject case, one per target, seven of which run
it and one of which — `stock-gren` — skips it for having no externs at all.
1,304 pass, 35 diverges and 157 skip, and the 35 are the same 35. `geng-beam`
itself is 187 case-runs at 152 pass, 2 diverges and 33 skip.

### BM23.7 · What is left

`erlc` and the escript, which is §BM24, and with them the toolchain paths: a
build finds `erlc` and `escript` on `PATH` and takes an override, because a
compiler that can only build where those are on the path is a compiler with an
undocumented dependency.

**`geng make --help` still says JS.** Its summary is "compiles Gren code into
JS or HTML" and `--output`'s is "the name of the resulting JS file", which are
stock's words and are now wrong for a project this compiler builds. They wait
for §BM24 rather than being half-corrected here: what `--output` names for a
`beam` build is not finished until it names an escript.

**`geng run` on a `beam` project still answers `NO BACKEND FOR THE TARGET`**,
because it builds through `Terminal.Run` and not through this, and what it
would run is an escript rather than `node`. It waits for §BM24 for the same
reason: there is nothing to run until there is an artifact. The REPL is not
waiting for anything — its assembly is in the binary and calls a backend there
directly, so a `beam` REPL is a different piece of work. *It was never done:
D410 deleted `geng repl` outright on 2026-09-21 (`m2-interop.md` §EI19), so
there is no REPL to give a backend on any target.*

## BM24 · The build finishes the artifact, and Erlang is where a build finds it

§BM23 left `geng make` writing `.erl` and the harness running `erlc` and the
escript after it. Both are inside the build now, so a BEAM build is one
process and one command:

```
geng make Main            ->  app, and app.ebin/ beside it
```

`harness/run.py`'s `geng-beam` target is one step where §BM19.4 made it four,
and what it runs is what a person runs.

### BM24.1 · Where the Erlang comes from, which is two answers

A build needs Erlang the program does not contain: the runtime every emitted
module calls, the escript writer, and each package's `erlang` extern
implementations. They do **not** come from one place, and the split is the one
the JavaScript backend already has.

**D389 · The runtime ships inside the compiler; a package's extern
implementations do not.** `geng_prim.erl`, `geng_rt.erl`, `geng_rt_server.erl`
and `geng_escript.erl` are carried in `Geng.Beam.Runtime`, a generated module
of four string literals (three since `m2-interop.md` §EI12, which left
`geng_rt_server` to the rules, and §EI16 moved it to `bench/beam-interop`), because the runtime is the *backend's* — exactly as
`Generate.CoreJS.Prim`'s 500 lines of scheduler are the JavaScript backend's,
and those are in the binary. A compiler that had to be told where its own
backend keeps its Erlang would need an install step this one does not have, and
`findCore`'s "beside the directory the front end runs from" rule does not fit a
package that lives in `geng-lang/packages` rather than beside the fork.

A package's `src/Ext/<module>.erl` is the package's, where `ffi.md` F1 puts it,
and a build finds it at that package's own source path — `core`'s five by
`corePath`, since no manifest lists `core` (D297), and every dependency's by
the path the resolver already hands the front end. That is the same shape as a
`js` extern's file, which has never been carried by anything.

**The generated module is generated, and gated.** `./harness/beam.py --embed`
writes it and a plain run of that gate holds it to the four files, so the two
cannot drift; the generator and the check are one function, so they cannot
disagree about what being in sync means. It is 82 KB of Geng, one line per
carried file, and nobody reads it.

### BM24.2 · `erlc` and `escript`, and how a build is told where they are

**D390 · The flag beats the environment beats `PATH`.** `--erlc=PATH` and
`--escript=PATH` on `geng make`, under them `GENG_ERLC` and `GENG_ESCRIPT`,
and under those the bare names, which a spawn resolves on `PATH`. There is no
`geng.toml` key: a toolchain is a property of a machine and a manifest is
committed, so one machine's paths do not belong in it — and `GENG_BIN` is the
precedent for the environment layer.

**No shell**, and that is not a detail. The first version spawned through one,
and a `geng make` on a machine with no Erlang reported

```
/bin/sh: 1: erlc: not found
-- THE BEAM TOOLCHAIN REFUSED THIS PROGRAM ---
erlc exited with status 127 ... this is a defect in the backend
```

— the shell's exit status arriving as though `erlc` had run and rejected the
program. Without a shell the spawn fails with `ENOENT` and the build says what
is true:

```
-- I CANNOT RUN THE BEAM TOOLCHAIN ---

A build for the beam target runs erlc, and I could not start it: ENOENT.

Erlang is not part of this compiler. Put it on your PATH, or tell me where it
is with --erlc=PATH or the GENG_ERLC environment variable.
```

Both overrides were exercised against a `PATH` with no Erlang on it at all, and
each of the three layers builds and runs the program.

**`escript` is needed to run the artifact either way**, since the escript's own
shebang is `#!/usr/bin/env escript`, so the build-time dependency adds nothing
a BEAM program did not already have.

### BM24.3 · `+debug_info` is not in a user's build, and that is measured

`erlc` takes `+debug_info` in `harness/beam.py`, where D386's `dialyzer` will
want it. A build does not, and the reason is the size:

| `accept/prim-coverage`, 42 emitted modules | |
|---|---:|
| `.beam` with `+debug_info` | 725,988 B |
| `.beam` without | 379,880 B |

It doubles what a user ships, for something nothing reads yet. The escript is
**196 KB** where §BM22 measured 230 KB for the same program — smaller than
before, because §BM22's archive carried a runtime the harness had compiled
with `+debug_info`. A build that wants it can have a flag when there is
something to point at the result.

### BM24.4 · What it costs

| | |
|---|---:|
| a full `geng make` of a small program (8 emitted modules) | 5.0 s |
| the runtime's `erlc` inside it, 3 modules | 0.30 s |
| the `geng-beam` corpus target, 187 case-runs at `-j 3` | 247 s |

**The runtime is compiled on every build** and nothing caches it. That is
0.30 s a build and about 46 s over the corpus, and the target came in at the
same ~4 minutes §BM22 measured for four processes, because two process starts
a case went away at the same time. Caching it wants a stamp naming the
compiler that wrote it — a stale runtime after an upgrade is worse than
0.30 s — and nothing is asking yet.

**It is not being built**, decided 2026-09-20: 0.30 s does not buy a cache,
and almost all of what one would save is this harness's rather than a person's,
who builds one program at a time and pays 0.30 s of 5.0 s. `open-items.md`
carries the design — where it goes, what the key is, and why the key has to
name the `erlc` that produced the bytes — so that it does not have to be
derived again if something turns up that saves more than this.

**Eleven gates green in 2,295 s**, and `run` reports exactly what §BM23 left
it reporting: 1,496 case-runs, 1,304 pass, 35 diverges, 157 skip. Nothing
about what the corpus sees changed when the last two processes moved inside
the first, which is the claim this commit had to make. `run` is 2,233 s
against §BM23's 2,558 s and `beam` 839 s against 944 s, both of which were
measured with `fmt-fuzz` competing for the machine and are not a like
comparison; `fmt-fuzz` is not in this run, no Geng syntax having changed.

### BM24.5 · The gate

`harness/beam.py`'s D384 check is **the compiler's build now**. It was this
gate assembling an escript out of its own pieces, which was never quite the
claim: what is worth watching is what a user is handed. So it runs
`geng make` over `accept/prim-coverage`, the largest program the corpus has,
and then runs the program both ways — the escript from a directory holding
nothing but itself, and `erl -pa` over the `<output>.ebin` the same build left
— and requires the same bytes and the same status. 47 modules, a 196 KB
escript, and the two agree.

That is what keeps the *directory* honest. The escript is gated 152 times a
run because `run.py` runs it; `geng_main:main/0` and the `.beam` directory are
entered by nothing else, and they are what OTP interop and a release want.

The carried runtime is the second check: 4 files, against the Erlang beside
them in `packages/beam-backend`.

### BM24.6 · What is left

**`geng run` on a `beam` project still answers `NO BACKEND FOR THE TARGET`.**
It builds through `Terminal.Run`, which asks the binary for an `Exe` and then
runs it with `node`; what it should do now is what `geng make` does and then
run the escript. There is an artifact to run at last, so this is the next
thing rather than the blocked thing. **Done — §BM25.**

The REPL is not waiting on that: its assembly is in the binary and calls a
backend there directly, so a `beam` REPL is a different piece of work. *And is
not work at all since D410 deleted the REPL.*

## BM25 · `geng run` is a BEAM build

§BM24.6 left the compiler contradicting itself. On one project, with one
`geng.toml`:

```
$ geng make Main && ./app
hello from the beam

$ geng run Main
-- NO BACKEND FOR THE TARGET ---------------------------------------------------

This application's geng.toml builds it for the beam target, and this compiler
has no backend for it.
```

Two commands reading the same `geng.toml`, and only one of them believing it.
`geng run` is the command a person reaches for first — before there is any
artifact to hand anyone — and it was the one command that still took D382 to
mean there was no backend at all.

### BM25.1 · The build is the same build

`Terminal.Run` had a build of its own: read the outline, install packages,
encode a `Make` command, **start the backend**, and run what came out with
`node`. The `beam` half of `geng make` is `beamMake` in `Main`, and the one
thing that kept `geng run` out of it was that last step — by the time
`Terminal.Run.make` answered, the backend was already running with an empty
environment, and an empty environment is precisely the process that cannot
build for the BEAM. `GENG_STAGE_WRITE` has to be set in it, or the binary
looks for a backend it does not have (§BM23).

So `make` stops starting it. It answers what it resolved — the encoded
command, the output it chose, the package resolution, and whether the
project's target is `beam` — and the caller starts the backend, which is the
one place that knows whether an environment goes into it. The resolution is
answered rather than dropped because `erlc` needs every package's
`src/Ext/*.erl` and those live at the packages' own roots (F1, §BM24.1).
`beamMake` now takes an encoded command and a `headless` flag instead of
`CliParser.MakeFlags`, and both commands go through the same one. `beamTarget`
moved out of `Main` and into `Terminal.Beam.isTarget`, there being two callers
asking it now.

What a `geng run` leaves:

```
geng run Main
  .gren/app.ebin/*.erl, *.beam     the same emit, runtime and erlc as a make
  .gren/app                        the escript, and what this then runs
```

`.gren/` is where `geng run` has always put the program it is about to run,
and the distinction is worth keeping: a `geng make`'s `app` in the project
root is the artifact a person keeps, and a `geng run`'s is scratch. The `ebin`
directory lands beside it under §BM24's rule and not a new one — named after
the file, whatever the file is called.

### BM25.2 · What runs it, which is not the shebang

D384's escript is executable and its shebang is `/usr/bin/env escript`;
`./app` is how a person runs it and how `harness/run.py` runs it 152 times a
run. `geng run` does **not** do that. It runs `escript <path>`, with the
`escript` D390 resolved: `--escript=`, then `GENG_ESCRIPT`, then the bare name
on `PATH`.

The reason is the flags. On a machine whose Erlang is not on `PATH`,
`GENG_ESCRIPT=/opt/otp/bin/escript geng run Main` builds the program and then
`./app` would find nothing — the shebang resolves on `PATH` and knows nothing
about the variable that built the program moments earlier. A command that
builds and runs has to run what it built with the toolchain it built it with,
or the two halves disagree on a machine where it matters. `escript FILE` reads
the same header, `-escript main geng_main` and all, so the program that runs
is the same program; that was checked both ways before it was written down.
And no shell, for §BM24's reason — a missing `escript` should arrive as a
spawn that could not start and name the program, not as a shell's 127.

`geng run` gained `--erlc=` and `--escript=` for the same reason: a machine
that needs the flag for `geng make` needs it for `geng run`, and a build is a
build.

### BM25.3 · The gate

`harness/beam.py`'s D384 check builds `accept/prim-coverage` with `geng make`
and runs it two ways — the escript alone in a directory, and `erl -pa` over
the `.ebin` the same build left. It runs it a third way now: `geng run` over
the same source, which builds its own program under `.gren/` and runs that.
All three must print the same bytes and exit the same.

The third way carries a claim the first two do not. `geng run`'s compile is
headless, so the bytes on its standard output are the **program's** and
nothing else — the `Compiling ...` progress, the package chatter and the
success line all go to a null stream or are never copied. Over
`prim-coverage`: `geng run` writes the program's 4,350 bytes and `geng make`
writes 37, its success line. A build that started reporting progress there
would be caught by this and by nothing in `run.py`, which compiles and runs in
two steps and would never notice.

**It costs one more build of the largest program the corpus has**, which on
that workspace is `geng run` at 6.1 s against `geng make`'s 5.9 s — the 0.2 s
between them is the escript running. Twelve gates green in 2,583 s, `run`
reporting exactly what §BM24 left it reporting: 1,496 case-runs, 1,304 pass,
35 diverges, 157 skip. The per-gate times in this run are not comparable to
§BM24.4's, which were measured with `fmt-fuzz` out of the set.

### BM25.4 · What is left

The REPL, still: its assembly is in the binary and calls a backend there
directly, so a `beam` REPL is a piece of work of its own and not a
continuation of this one. *D410 deleted it instead (`m2-interop.md` §EI19),
which is D69 confirmed rather than a decision about the BEAM.* §BM20.3's list
is what is next, and item 4 — D386's `-spec` emission and `dialyzer` over the
result — is the only one on it that can find a defect rather than add coverage.
**Done — §BM26**, and it found two.

## BM26 · D386: the types go into the Erlang, and `dialyzer` reads them

§BM20.3's item 4, taken because it was the only one on that list that could
find a defect rather than add coverage. It found two, and both are the same
shape: a place where the emitted Erlang can produce a value that no Geng type
allows, silently, and where the failure would have been a wrong answer rather
than a crash.

### BM26.1 · What a spec is for, measured before it was written

`dialyzer` over the emitted Erlang needs no specs at all to say something,
because its whole method is to infer a *success typing* for every function and
look for functions that contradict each other. So the first question was what
it says with none, and the answer is the baseline this section is measured
against: over `accept/prim-coverage` — 47 modules, the largest program the
corpus has — **1.5 seconds and 31 warnings in three places**, every one
explainable.

| | |
|---|---:|
| `geng_main:main/1` has no local return | 1 |
| a clause C4's decision tree emits that nothing reaches, in `Dict.setHelp` | 2 |
| the same, in the specialized copies of `Inspect (Array a)` | 28 |

That is a useful thing to know and it is not what D386 is about. **What a
spec buys is an independent statement.** Without one, `dialyzer` can only
catch the emitted code disagreeing with itself; with one, it catches the
emitted code disagreeing with *the type the front end proved*, which is the
only question a backend's verification layer should be asking. Core carries
every node's type (C2), so the statement costs nothing to make.

The first thing measured after that was which of `dialyzer`'s warnings
actually asks that question, because **its default set does not**. Three
deliberate violations — a body returning a binary where the spec says
`integer()`, a body matching a constructor the spec's type does not have, a
body reading a map key the spec does not declare — produce **no output at
all** under the default flags. The flags, pinned by experiment:

| flag | what it says | wanted |
|---|---|---|
| `-Wmissing_return` | the body can return something the spec forbids | **yes** |
| `-Wextra_return` | the spec allows a return the body never produces | no |
| `-Woverspecs` | the spec is narrower than what the body accepts | no |
| `-Wspecdiffs` | any difference at all | no |

Only the first is a defect. The other three are what a *more precise* type
system looks like from Erlang's side and would fire on almost every form:
`intToFloat` is the example, whose spec allows A1's `nan | infinity |
neg_infinity` because a Geng `Float` may be one and whose body, converting an
integer, never produces one. That is the type being honest, not the code being
wrong.

### BM26.2 · The mapping, and the two rules that are not in §BM17.3's table

`Geng.Beam.Spec` is §BM17.3's representation table written a second time, in
Erlang's type syntax; the two have to agree or one of them is wrong, which is
what the gate is for. `Int` and the six sized widths are `integer()`, a
`Float` is `float() | nan | infinity | neg_infinity`, a `String` and a `Bytes`
are `binary()`, a `Char` is `char()`, an `Array` is `tuple()`, a closed record
is `#{name := T, …}` and an open one is `map()`, and a function *value* is
C3's curried chain of `fun/1`s whatever its arrow says.

A data type is **derived from its declaration**: one `-type` per reached
declaration, the union of its constructors as R2 and D367 represent them, with
`-export_type` beside it because another module names it as
`'core@Dict':dict(K, V)`. A declaration is what lets a spec name a *recursive*
type, and `Dict` is the reason it is not optional:

```erlang
-export_type([dict/2, nColor/0]).
-type dict(T_k, T_v) :: {rBNode_gren_builtin,
                         #{color := core@Dict:nColor(), key := T_k,
                           left := core@Dict:dict(T_k, T_v),
                           right := core@Dict:dict(T_k, T_v), value := T_v}}
                      | rBEmpty_gren_builtin.
-type nColor() :: red | black.
```

Two rules are this section's and not §BM17.3's.

**A type the link kept no declaration for is `any()`, and that is the right
answer rather than a fallback.** `Link.Program.data` holds exactly the
declarations whose constructors the program *reaches*, so a type whose values
are built by primitives instead of by its own constructors is simply absent
from it. `Task` is the case that matters: it is declared
`type Task err ok = Task`, a constructor no Geng code can reach, and its values
are the scheduler's node tuples. Deriving the atom `task` from that declaration
would have been a confident lie, and the link had already answered the question
for free.

**A type whose Erlang name is one of Erlang's predefined type names gets no
declaration**, and every reference to it is `any()`. A Geng type called `Map`,
`Node` or `Integer` would otherwise write `-type map()`, `-type node()` or
`-type integer()`, which `erlc` accepts with a warning and which shadows the
builtin **for the rest of that module** — the same module in which this
backend writes `integer()`, `binary()` and `map()` in other specs. A shadowed
builtin is a spec that quietly means something else, which is worse than a
spec that says less; renaming the type instead would break the rule the whole
backend is built on, that an emitted name is the name Core gave. `Bool` is the
one casualty and it is no loss: `bool` is on the list, so `Basics.Bool` is in
the table by name as `boolean()`, which is what §BM17.3 says a Geng `Bool` is.

**The arity is peeled and never read off** (D386). A binding's `f/N` takes the
parameters its outermost `ELam` has, and the declared type may have a different
number of arrows — a witness lambda specialization did not spend adds
parameters no arrow answers. So the peel walks arguments until it has the
arity, and a peel that falls short emits **no spec**, because a spec that pairs
the first declared argument with a witness is wrong about every one after it.
Over `prim-coverage` the peel never fell short: **1,583 forms, 1,583 specs**,
40 of them (2.5%) saying nothing but `any()`, and 17 `-type` declarations
across 11 modules. The gate counts 1,585, the other two being `geng_main`'s
`main/0` and `main/1`, which are written by hand as `no_return()` — the spec
that clears the baseline's one `no local return`, since both end in
`erlang:halt/1`. *The peel has not fallen short since either: the same program
is **1,671 specs** as of 2026-09-22, every form still carrying one.*

The `-spec` goes between the `-file` attribute and the function head, and the
attribute carries `startRow - 2` instead of §BM21's `startRow - 1` when it is
there. The head lands on exactly the row §BM21 gave it, and the spec takes the
row above — which for an annotated definition is the row the Geng type
annotation is on, so a contract warning points at the annotation it was derived
from.

### BM26.3 · What it found

Two, and `dialyzer` found both of them the first time it was asked.

**`geng_prim:f64_neg/1` and `f32_neg/1` could answer an integer.** Their last
clause was `f64_neg(A) -> -A` with no guard, so a non-float that reached them
would leave as an integer — a Geng `Float` that is an Erlang integer, which
every later float primitive and `Inspect` would then be wrong about. §BM17.3
says every float primitive guards with `is_float/1`, and the binary ones do,
because they need the guard to dispatch the infinities; the unary ones match
the three sentinel atoms and then fall through to a bare variable. Of the six
unary ones only these two answer whatever kind of number they are given —
`math:sqrt/1`, `math:floor/1` and `math:ceil/1` answer a float for any number
— so those two are guarded now and the other four say in a comment why they are
not.

**`geng_prim:str_from_codepoints/1` ignored a documented failure.**

```erlang
str_from_codepoints(A) ->
    unicode:characters_to_binary(erlang:tuple_to_list(A)).
```

`unicode:characters_to_binary/1` answers `{error, Binary, Rest}` rather than a
binary when a codepoint cannot be encoded, and that tuple was leaving here as a
Geng `String`. Measured rather than assumed:
`unicode:characters_to_binary([16#D800])` is `{error,<<>>,[55296]}`, and so is
`[16#110000]`. The convention was already in the file — `str_utf8_valid`, twelve
lines below, tests for exactly that tuple and says so in its comment — so this
was an oversight and not a decision. It raises `{geng_crash, …}` now.

**Neither is reachable from a well-typed program.** `Char.fromCode` refuses the
surrogate range and everything past U+10FFFF, and Geng's types keep an integer
out of a float primitive. That is the point rather than a caveat: both were
*silent* — a wrong-typed value handed onward — and what the specs bought was
finding them before a program did. Both are now the failure a backend defect
should be, which is a crash.

What is left after the two fixes is the baseline's 30 dead clauses, unchanged
by the specs and not about them.

### BM26.4 · The gate

`harness/beam.py` runs `dialyzer` over the program `geng make` built for
§BM24.5's check — the emitted modules and the runtime in `<output>.ebin`, plus
each package's `src/Ext/*.erl`, without which every extern is an unknown
function and `dialyzer` says so instead of checking anything. It is `--src` and
not the `.beam` files, so it needs no `+debug_info` in a user's build (§BM24.3),
and it costs **1.5 s** twice over a PLT that takes ten seconds to build once.

**It asks twice on purpose.** Once with the default warnings and once with
`-Wmissing_return`, and what the second run has that the first does not is
exactly what the specs bought. The gate requires that difference to be
**empty** — no emitted function may return a value its Geng type forbids — and
the difference of two runs needs no reading of `dialyzer`'s English, so an OTP
bump that rewords a message cannot quietly disarm it. §BM20.3's item 6 is such
a bump.

The first run's 30 dead clauses are held to a count. They are not about the
specs, they are the same with them and without them, and each is a clause the
program cannot reach rather than a wrong answer — so a move in that number is a
change in what the emitter writes and belongs in a commit that says so. *The
count is still 30 on 2026-09-22, through everything §BM27 to §BM32 and M2's
interop half changed; a case that leaves one of its own records it in its
`case.json`, as `corpus/interop/server-collections` does for the clause `core`'s
specialized `Dict.set` leaves.*

### BM26.5 · What it cost, and one thing for upstream

A spec per form is 1,583 lines over `prim-coverage` and the `.erl` grows with
them; nothing else about a build changes, because `-spec` and `-type` are
compile-time only and `erlc` emits no code for either. The corpus is where it
was: **187 case-runs on `geng-beam`, 152 pass, 2 diverges, 33 skip**, the same
as §BM24 left it, which is the claim that the two runtime fixes and 1,583 new
specs changed no answer.

`dialyzer --raw` — the machine-readable output a tool would parse instead of
the English — **crashes the emulator during boot on the first warning it has
to print**, in `dialyzer_cl:set_warning_id/2`, and leaves a crash dump. It
reproduces in six lines of Erlang with no Geng involved, on OTP 26, 27, 28 and
29.0-rc1, and it is the flag alone — no `-o`, or `-o` to a file, crashes the
same way. It is not in the OTP tracker.
`docs/upstream/otp-dialyzer-raw-crashes-on-any-warning.md` is the write-up and
`gren-bug-reports/2026-09-20-dialyzer-raw-crash` the runnable reproduction,
waiting for review like the rest. *Filed 2026-09-23 as [otp#11695](https://github.com/erlang/otp/issues/11695).* It blocks nothing here, which is why the gate
above compares two ordinary runs rather than parsing terms.

### BM26.6 · What is left

§BM20.3's items 5 through 8. Item 5 — A9's port, `float-transcendentals` and
`float32-single-precision` — is the next one, and it is the one that moves the
skip count.

Two smaller things this turned up and did not take:

- **The 30 dead clauses are C4's decision tree**, which emits a default arm
  for a `case` whose alternatives already cover the type, and a re-scrutinee
  for a constructor it has already matched. The BEAM's own compiler drops
  them, so they cost nothing at run time and `erlc` does not warn; they are
  noise in a `dialyzer` report and nothing more. Shortening them is an
  emitter change with a measurement attached, not a fix.
- **A spec's type variables are `any()`**, so `dialyzer` learns nothing from a
  polymorphic signature: Erlang's types are not parametric, and a spec that
  wrote `A` for a Geng `a` would be checked no more closely and would read as
  a promise Erlang cannot keep. 2.5% of the specs are `any()` throughout for
  this reason, and that number is the ceiling on what this layer can verify
  about generic code.
- **One gate run failed on a runtime rule this did not touch.** D377's
  "a deadline racing an emit" lost 1 event in 2,000 in the first run of all
  eleven gates, and none in 716,000 iterations afterwards, including an
  instrumented copy run beside a rerun of the same gates, which passed.
  `open-items.md` has the two explanations and what would tell them apart.

## BM27 · The `erlang` pin moves past `erlang/otp#10077` — **DONE, 2026-09-21 (D396)**

§BM20.3's item 6. The toolchain every BEAM gate runs on was OTP 27.2 (erts
15.2), whose `erlc` crashes on §BM19.7's shape. It is now **OTP 27.3.4.17,
erts 15.2.7.13**.

**How it is pinned.** Devbox's search index stops at 27.2 for `erlang@27`, so
the version form cannot name anything later. `devbox.json` names the
`erlang_27` attribute of a nixpkgs revision instead —
`github:NixOS/nixpkgs/c80073788adf…#erlang_27`, `nixpkgs-unstable` of
2026-09-19, whose `27.nix` is 27.3.4.17 — and the lock resolves it to that
commit, so the pin is exact. The toolchain came out of `cache.nixos.org`;
nothing was built.

*Since 2026-12-31 the pin is **27.3.4.21**, `beam27Packages.erlang` of the
nixpkgs revision `main` pins its OTP 28 from, and `geng make` gives `erlc`
`+deterministic`. Without that option, and with it before 27.3.4.19, `erlc` can
write one of two codes for the same `geng_rt.erl` (erlang/otp#11748), which
moves `geng_build`: two nodes built apart from one source could log that they
run different builds (D440). Forty compiles of `geng_rt.erl` each way, on
gmktec7: 27.3.4.17 wrote two codes without the option, 8 and 32 times, and one
with it; 27.3.4.21 two without, 6 and 34 times, and one with it. The oldest OTP
a program needs stays 27.3.4.3.*

**Where the fix is, read and not assumed.** §BM19.7 and `open-items.md` said
the fix shipped from 27.3.4.17. It shipped from **27.3.4.3**: the clause
`patch_literal_term(<<Bits/bits>>, …)` is absent from
`beam_ssa_destructive_update.erl` at `OTP-27.3.4.2` and present at
`OTP-27.3.4.3`, and on the 28 line it is absent at `OTP-28.0` and present at
`OTP-28.1`. Both documents are corrected.

**The fix, checked first.** The reduction is sixteen lines:

```erlang
-module(r).
-export([f/1]).

f(S) ->
    {Sign, Rest} =
        case S of
            <<"-", R/binary>> -> {-1, R};
            _ -> {1, S}
        end,
    Body = <<(g(Rest))/binary, "e0">>,
    <<(sign(Sign))/binary, Body/binary>>.

g(B) -> <<B/binary, ".0">>.

sign(-1) -> <<"-">>;
sign(1) -> <<>>.
```

27.2's `erlc` stops on it with the internal error §BM19.7 quotes; 27.3.4.17
compiles it, and `r:f(<<"-1">>)` answers `<<"-1.0e0">>`. So does `geng_prim.erl`
with its `case` put back into the helper the bug forced out: 27.2 crashes on
the file, 27.3.4.17 compiles it under `+warnings_as_errors` and
`f64_from_decimal` answers `-1`, `+.5`, `5.`, `1e400` and `-1e400` as before.

**D396 · The pin moves; the workaround stays.** The runtime is carried inside
the compiler and compiled at every `geng make` by whatever `erlc` D390 hands
it — a flag, `GENG_ERLC`, or the one on `PATH` — and nothing states an OTP
floor for a user. Put back, the helper would make every BEAM build fail on
27.0 through 27.3.4.2 and on 28.0, for a `case` that costs nothing. The
comment in `geng_prim.erl` now says that rather than naming the old profile.
If a floor is ever written down past those, the helper can come back.

**What the bump found: a PLT is not a cache across toolchains.** `beam.py`'s
comment said `dialyzer` "checks it against the running OTP itself and
rebuilds when it is stale, so this is a cache". The first gate run on
27.3.4.17 failed on exactly that: `dialyzer` noticed the 27.2 PLT was stale
and refreshed it in place, and the refresh printed OTP's own unknown functions
— `stdlib`'s `c.erl`, `escript.erl`, `qlc_pt.erl` calling into `compiler`,
which is not among the PLT's applications — into the analysis the gate asked
for, which fails on any `Unknown` line. A fresh PLT has the same unknowns, but
prints them while it is built, where `beam.py` already ignores them. The PLT
is now named after the OTP that built it as well as its applications
(`otp27.3.4.17-erts-kernel-stdlib-crypto.plt`), so a toolchain bump builds a
new one rather than refreshing an old one.

**What moved: nothing.** The eleven gates other than `fmt-fuzz`: ten together
in 2,562 s, with `run` at 1,313 pass, 35 diverge, 156 skip as at §FD14, and
`beam` alone after the PLT fix — link 132 of 132, 38,349 differential rows over
145 primitives with none disagreeing, 1,616 specs and the same 30 dead
clauses. `bench/fdlibm/beam` built and run on each toolchain back to back
gives the same bits over all three sweeps and timings within 5% of each other:
`core`'s `log` 321 ns on 27.2 and 316 ns on 27.3.4.17, `pow` 1,422 and 1,386,
`math:log` 12.7 and 12.7. `m2-fdlibm.md`'s BEAM figures stand as measured.

The `dialyzer --raw` crash (§BM26.5, since filed as [otp#11695](https://github.com/erlang/otp/issues/11695)) still reproduces on 27.3.4.17,
Dialyzer 5.3.1.1, and its report says so.

## BM28 · The emitter's four refusals: two were reachable — **DONE, 2026-09-21 (D397)**

§BM20.3's item 7. The emitter refused four shapes by name and the record said
none was reached by a corpus case. That was true of the corpus and not of Geng.
Each shape was tried from source before any code was written, and the two
that matter were not quite the two the record named.

| shape, as recorded | what reaches it from source | now |
|---|---|---|
| a mutually recursive join group | nothing: neither producer can build one | refused, and the reason is in `Emit.geng` |
| an `ELetRec` whose members are not functions | **a constrained recursive local**, whenever its witness survives | emitted |
| — (not recorded) | **mutually recursive `let` functions**, refused as "a local that nothing binds" | emitted |
| an array pattern with a tail | nothing: the frontend has no syntax, and `Core.Pass.Case` and the JavaScript backend stop on one | refused |
| an extern with no `erlang` row | nothing that reaches the emitter: D320's check refuses the build first | refused |

### BM28.1 · What a program reached

**Mutually recursive local functions.** The textbook pair,

```gren
parity n =
    let
        isEven k = if k == 0 then True else isOdd (k - 1)
        isOdd k = if k == 0 then False else isEven (k - 1)
    in
    ...
```

built on every JavaScript target and was refused on the BEAM:

```
app:Case.parity: a local `isOdd` that nothing binds
```

The frontend puts both in one `ELetRec`, and `letRec` gave each member a named
`fun`, which reaches itself and nothing else, so `isEven`'s reference to
`isOdd` named a variable bound after it. It was reported as an unbound local,
not as one of the four, which is why the record did not list it. Tail position
or not makes no difference: `TailCall` rewrites only self-recursion into a
join, so a mutual group stays an `ELetRec` either way.

**A constrained recursive local.** A local with a class constraint of its own,

```gren
sumTo : Num a => a -> Int -> a
sumTo step k = if k <= 0 then step - step else step + sumTo step (k - 1)
```

is `ETyLam` over `EWitLam` over `ELam` until the specializer erases the
witness, and `letRec` accepted only a bare `ELam`, so it was "a recursive local
whose value is not a function". **With the passes on it does not reach a
backend today.** D357 (`m1b-classes.md` §G55) specializes a local constrained
definition where it is bound, one copy per closed witness row, and since then
every suite program specializes completely (D356's lists are empty). What
reaches the backend is the unspecialized program: `GENG_CORE_PASSES=none`,
which `geng-hs-nopasses` runs on JavaScript and which is how M1a's corpus was
made to pass with no passes at all, and any row D357 leaves open — a local
whose witness is a parameter of a binding nothing specializes, which it keeps
on the witness path by design. So this one is a fix for a supported build
mode and a guard on a best-effort pass, not a bug a shipped build hit.

**What could not be reached.** A value cycle — `go = apply (\k -> … go …)` —
is `CYCLIC VALUE` in the frontend, so a non-function member really is
unreachable once the type and witness abstractions are looked through.
`Core.Pass.Case` makes a join per branch body its tree reaches from more than
one leaf, and a join's body is that branch body, so its jumps to the tree's
joins are at the leaves and never inside a join; `Core.Pass.TailCall` binds
one join per group. Array tails and extern rows are the rest of the compiler's
refusals, as the table says.

### BM28.2 · D397: a mutual group is one `fun` that dispatches on an index

**D397 · A recursive local group of more than one member is emitted as one
named `fun` of two arguments, a member's index and its first argument; a
member's name is the literal `(fun(Y) -> G(j, Y) end)`. A member is a function
under any number of `ETyLam`s, as an `ELam` or an `EWitLam`.** For `parity`:

```erlang
G = fun GS(0, X) -> (fun(K) -> … (fun(Y) -> GS(1, Y) end)(K - 1) … end)(X);
        GS(1, X) -> (fun(K) -> … (fun(Y) -> GS(0, Y) end)(K - 1) … end)(X)
    end,
... (fun(Y) -> G(0, Y) end)(N) ...
```

- **Why an index and not lambda-lifting.** Lifting the group to module-level
  functions is what the record proposed, and it is the heavier change: a
  free-variable analysis, new top-level forms with names of their own, and a
  `-spec` and a `-file` line for each (§BM21, §BM26). The dispatch needs
  none of that. The members stay closures over what they capture, and the
  group is one expression where the `ELetRec` was.
- **Why it costs nothing.** C3 makes every local a curried chain of `fun/1`s,
  so every member takes exactly one argument at the head and two arguments are
  enough for any group. A member's name is a fun literal, and a call to one is
  that literal applied at once, which `erlc` inlines: in the assembly every
  call between members is `call_only` to the group's own function, a tail
  call, and the one `make_fun` is the group itself. Ten million alternating
  calls run in constant stack, at 2.3 ns a call, where a named fun calling
  itself in a loop doing slightly more is 3.6 ns.
  *That was measured with members of one argument. A member of two returns a
  closure over its first argument and is applied to the second, a closure
  built on every call between members: 26.31 s for a thousand million calls,
  where the same group as one function over an index is 2.58
  (`pre-m3-tail.md` §MT3). D479 takes such groups away from this dispatch when
  their calls are all tail calls, and D480 registers the rest.*
- **Nothing is bound by a member's name**, in the group or in the `let`'s body,
  so a member the body never mentions leaves nothing for `erlc`'s "a term is
  constructed, but never used", which the first draft's
  `IsOdd = fun(Y) -> G(1, Y) end` bindings produced.
- **A group of one is unchanged**: a named `fun`, as §BM19.4 wrote it, so the
  emitted Erlang of every program that passed before is the same.
- **A witness function is a function.** `expr` already emits `EWitLam` as a
  lambda (R1: a witness is a record, and abstracting over one is a function);
  `functionOf` looks through `ETyLam` and accepts it, in groups of one and of
  more.

### BM28.3 · What holds it

**`accept/let-rec-groups`**, fifteen rows with expected values worked out from
the definitions: two members in tail position (to depth 999, which JavaScript's
stack allows, since it has no tail calls between locals), three in a
non-tail cycle, members passed as values from the body and between siblings,
members capturing the enclosing function's parameters with one partially
applied, a group nested inside a member of a group, and constrained locals
alone and in a mutual group, each used at `Int` and at `Float`. It passes on
all seven Geng targets; stock Gren has no classes and skips it.

**`beam.py` builds it with the passes off**, since `run.py`'s `geng-beam` runs
them and they erase every witness in the case. `UNSPECIALIZED` names the
cases this applies to, and a `geng-beam` subclass with `GENG_CORE_PASSES=none`
runs each through `run.py`'s own `run_case`. With the emitter as it was, that
check fails — "no Erlang for 7 bindings" — and `run.py` skips the case; with
D397 both pass. A full `geng-beam-nopasses` corpus target would have held the
same thing at the price of another pass over every case, and nothing else in
the corpus needs it yet.

**Eleven gates in 2,522 s.** `run` is 1,320 pass, 35 diverge, 157 skip: the new
case's seven passes and stock Gren's one skip, and nothing else moved. `beam`'s
link holds 133 of 133, the new case with them, and the passes-off build passes.
`core-golden` and `cache` have 136 items, the new case's; no other golden moved,
since a group of one is emitted as before and the goldens are Core.

## BM29 · `Task.parallel`: a primitive the BEAM can tell apart — **DONE, 2026-09-21 (D398)**

§BM20.3's item 8, and the first Geng caller for the half of `geng_rt` that
only `geng_rt_rules` had reached. D373 fixed the meaning: `Task.parallel :
Array (Task x a) -> Task x (Array a)` has `concurrent`'s contract and differs
only in where the children run. `geng_rt:parallel/1` had existed since
§BM19.1, a scope whose children are each `remote`: a scheduler in an Erlang
process of its own, run with the scope's process as its D376 parent, and
cancelled by `kill_tree`, which waits for that scheduler's release handlers.
What was missing was the way `core` reaches it.

### BM29.1 · D398: the primitive, and why not an extern

**D398 · `Task.parallel` is the primitive `task_parallel`, code 182, appended
after every other primitive. JavaScript emits it as `task_concurrent`, and the
BEAM as `geng_prim:task_parallel`, which is `geng_rt:parallel` with the
`Array`/list conversion `task_concurrent` makes.**

The other shape was a pure extern with a Geng body,

```gren
@externPure(erlang, "…", "parallel")
parallel : Array (Task x a) -> Task x (Array a)
parallel tasks =
    concurrent tasks
```

which the rules allow (`m1b-extern.md` §H11: an `@externPure` may end in
anything, a `Task` included; D222 compiles the body on every backend without
an `erlang` row) and which moves no table. It was not taken:

- **Its row would have to name the runtime.** What it answers is a node of
  `geng_rt`'s scheduler, and a scope in the calling scheduler's process, so the
  implementation is `geng_rt:parallel` or a module calling it. `core`'s extern
  rows are held never to name `geng_rt` (§BM19.2, `geng_core_ext_rules`'s
  header): each is handed an answer pair and nothing else, which is what makes
  them testable without a compiler. A row naming the runtime directly is a
  `core` module name the backend has to keep in step with its own internals.
- **Every scheduler operation is already a primitive.** `concurrent`, `race`,
  `map2`, `spawn` and `kill` are the `task_` group (D246, D282, D283), which is
  what a backend reads to know what it must implement. A backend telling
  `parallel` apart does it by the table every backend has, and M3's native
  backend will get the same row, not a `c` extern row in `core`.
- **The cost is known**: it is D391's, the table in the fork and its copies
  here (`Geng.Core.Prim`, `Geng.Beam.Prim`, `wire.py`'s one-past-the-end code,
  `prim-coverage`), with no type or wire-format change.

### BM29.2 · What changed

In the fork, `TaskParallel` is appended to `Core.Prim` (183 codes, 175 live)
with `concurrent`'s type in `Canonicalize.Prim`, and `Generate.CoreJS.Prim`
emits it as `_TaskPrim_concurrent`; `tests/Core/PrimSpec.hs` pins its code,
name and arity. In `core`, `Task.parallel` is `@prim("task_parallel")` and is
exposed beside `concurrent`, whose docstring had said "Why is there only
`concurrent` and not `parallel`? Because JavaScript is single-threaded" and
now points at `parallel` for CPU bound work. Here, `geng_prim` exports
`task_parallel/1`, `Geng.Core.Prim` and `Geng.Beam.Prim` list it, and the
carried runtime is re-embedded.

`geng_rt:parallel` itself did not change. Its rows did not exist:
`geng_rt_rules` gains seven, `concurrent`'s scope rows with `parallel` in its
place — nothing, argument order against finishing order, one failure
cancelling siblings that release before the scope answers, a race cancelling a
parallel of two brackets innermost first — and three more: every child answers
a distinct `self()` that is not the scheduler's, a child's own `concurrent`
runs whole in the child, and no child process is left alive once the scope has
answered, on success or on failure. `geng_prim_rules` gains
`task_concurrent`'s three conversion rows for `task_parallel`. Every one held
the first time it ran.

### BM29.3 · What holds it

**`accept/task-parallel`**, six sections: the empty array; argument order when
the first child cannot finish before the last; a dictionary, a function and a
record crossing into a child and back; a cancelled sibling whose release
writes two lines before the failure answers; a scope inside a bracket inside a
parallel child; and a race cancelling a whole parallel from outside.
`concurrent-cancel-waits` fences its children with `Process.sleep 0`, the next
turn of one event loop, which is no fence between two processes that really do
run at once. **Every fence here is a `Source` that one child closes and
another waits on**, since `Source.next` on a closed source answers `Nothing`;
nothing in the case is a timing, and only the cancelled child writes. It
passes on all seven Geng targets and needs `task-parallel`, a new feature name
in `run.py`, so stock Gren skips it.

**It holds the part that matters.** With `remote`'s cancel changed from
`kill_tree(Pid)` to `exit(Pid, kill)` — a `parallel` that stops its children
without waiting for them — `geng-beam` fails the case on its three
cancellation sections, every `released` line missing, and passes it again with
the runtime restored.

The first draft summed `Array.range 1 10000`, and `geng-hs-nopasses` and
`geng-hs-spec` overflowed node's stack in `Array.initializeHelp`: with
`Core.Pass.TailCall` off, a self-recursive helper 10,000 deep is past node 22's
limit. That is those two targets as designed and not this case's business, so
the range is 1,000.

`prim-coverage` gains a `Task.parallel` row, so every live primitive is still
reached from one program.

### BM29.4 · What it costs, measured

From `geng_rt_rules`' measured rows on OTP 27.3.4.17, 16 schedulers, on the
machine the gates run on:

| | figure |
|---|---|
| `concurrent` of 10,000 trivial children | 1.75 µs a child |
| `parallel` of 1,000 trivial children | 5.41 µs a child |
| four CPU-bound children (30,000,000 steps each), `concurrent` | 204 ms |
| the same four, `parallel` | 56 ms |

A trivial child costs three times as much in its own process, and four
CPU-bound ones finish 3.6 times sooner. That is D373's trade as it was
written: a call site asks for cores and accepts the copy.

**Eleven gates in 2,561 s.** `run` is 1,327 pass, 35 diverge, 158 skip: the
new case's seven passes and stock Gren's one skip, and nothing else moved.
`beam`'s link holds 134 of 134, `geng_rt_rules` 33 rows and `geng_prim_rules`
237, and `beam-prim-diff` is unchanged, since `task_` is not in it.
`core-golden` and `cache` have 137 items, the new case's; the goldens that moved
are `core.Task`'s hash, which has a binding more, and `prim-coverage`'s row.
`wire`'s coverage and size reports moved with the corpus. `cabal test` is 400
and 0.

## BM30 · An `erlang` row's names are checked by the front end — **DONE, 2026-09-22 (D411)**

`open-items.md`'s item said an `erlang` row was checked for nothing but its two
names, so that a module that is not an atom, or a function that is not a
function name, "is found by `erlc` at the end of a build". Probed before any
code, on a `beam` build of a module with one extern, that was half right:

| the row | what happened |
|---|---|
| `("Probe Ext", "triple it")`, with `src/Ext/Probe Ext.erl` declaring `-module('Probe Ext')` | `erlc`: `syntax error before: Ext`. The emitter wrote the row's module **bare** into the call and its function through `Erl.atom`, quoted |
| `("probe_missing", "triple")`, no such file anywhere | **built**, and failed when it ran: `undefined function probe_missing:triple/1` |

So a module that is not a bare atom was an `erlc` error whose message blamed
either the row or the backend, a function could be any string at all, and a
module no package has was not found by anything before the program ran.

**D411 · Both names of an `erlang` row are bare atoms, checked where a `js`
row's are.** `Canonicalize.Module.checkErlangExtern` runs beside
`checkJsExtern`, on an extern with a Geng body and one without:

- **the module** is a lowercase ASCII letter, then letters, digits and `_`,
  and not one of Erlang's reserved words. It is the Erlang module's own atom
  and the name of `src/Ext/<module>.erl` (D387, F1), which `erlc` holds to the
  `-module` attribute, so it is written as an author writes a module name.
  It may not have the `@` a bare atom allows: every module the backend emits
  is `package@Module`, and without the `@` an extern's module can never be
  one of them.
- **the function** is a bare atom: the same, with `@` allowed.

Quoting would let either be anything, and nothing needs it: every `erlang`
row in `core`, `beam`, the corpus and the benches was already a bare atom. A
refusal is `EXTERN MODULE NAME` or `EXTERN FUNCTION NAME`, the titles a `js`
row's use, with an `erlang` row's rule in the hint.
`reject/extern-erlang-module-name` is `extern-js-module-name`'s mirror, one
declaration whose `GengTime` is refused in the `erlang` row and not the `js`
one; `reject/extern-erlang-function-name` is a good module with the function
`receive`.

The emitter now writes the module through `Erl.atom` as it did the function,
which changes no byte for a name the check lets through and keeps a Core file
that did not come from this front end from reaching `erlc` as a syntax error.
`THE BEAM TOOLCHAIN REFUSED THIS PROGRAM` stops blaming a row: what is left
for `erlc` to refuse is a package's `src/Ext/*.erl` or the backend.

**Found on the way, and fixed: OTP 27 reserves `else`.** Checking the reserved
words against `erlc` found `else` refused as a bare atom, since OTP 27 turned
`maybe` on by default, and `Geng.Beam.Erl.keywords` did not have it. A
constructor's atom is its name with the first letter lowered, so any program
with a constructor `Else` failed in `erlc` on the BEAM; probed with
`type Branch = Then Int | Else Int` before the fix. `accept/erlang-reserved-words`
names a constructor after every one of Erlang's 29 reserved words, and a
function and a record field after each one that is not also a Geng keyword,
and passes on all eight targets.

**What the check does not reach** is the second row of the probe. A module
string that is a good atom but names no package's file is found when the
program calls it, and D387's other refusal — two packages each carrying
`src/Ext/<name>.erl`, where `erlc` writes one `.beam` over the other — is not
built either. Both are one check in the build, which knows every package's
`src/Ext` and every reached extern's home, and it waits on a question: may a
row name an OTP module directly, as `@externPure(erlang, "erlang", "phash2")`
would? D387 says the module names the file, which says no. `open-items.md`
registers it.
*Gilbert answered the same day: a row may. The check is §BM32, D413.*

## BM31 · A top-level value is computed once — **DONE, 2026-09-22 (D412)**

D383 wrote the literal tier and left the memoizing one "measured before it is
written", naming `core`'s `Unicode.Tables` and `String.Ryu.Tables` as the
values that would decide it (§BM17.3, §BM20.2). The measurement was taken, and
it did not come out where D383 expected.

### BM31.1 · The two named values are already free

Every value in both modules is emitted as an Erlang term: `pow5Hi/0` is a
tuple of 326 integers, `upperRuns/0` a tuple of runs, `graphemeClasses/0` a
map of integers. `erlc` puts a constant term in the module's literal pool, so a
reference to one is a pointer and not a rebuild. D383's first tier already
covers the two values its second tier was for.

### BM31.2 · What does recompute, across the corpus

Every accept case the BEAM runs, built and its emitted Erlang kept, 110 cases:
a top-level value is an exported `f/0` with no `f/N` beside it (C3), and a
literal is a body with no call, no `fun`, no binding and no variable.

| | distinct values |
|---|---:|
| top-level values | 490 |
| literals | 244 |
| computed | 246 — 141 in cases, 73 in `core`, 32 in `protobuf` |

The computed ones are of two kinds. Most are a case's own rows, built once.
The rest are values a library builds out of functions: `Json.Decode.int`, a
`{decoder, Fun}`; `Bytes.Decode.unsignedInt8`; a generated `decodeShape`,
which is `Protobuf.Decode.message` applied to a record of funs. A nested
message's decoder is referenced from inside its parent's field function, so it
is built again at every occurrence of the field.

### BM31.3 · The measurement

`bench/protobuf-decode`'s program, on the BEAM: one `Demo.Shape` with 2,000
children, 185,012 bytes encoded, decoded `ROUNDS` times, with the emitted
Erlang then rewritten by hand so that a chosen set of computed values goes
through a `persistent_term` memo. Seconds, `escript` or `erl -s`, three runs
each, OTP 27.3.4.17:

| build | 0 rounds | 20 rounds |
|---|---:|---:|
| as emitted | 0.33 | 4.68–4.84 |
| every computed value memoized (31) | | 1.85–2.21 |
| `Main`'s three only | | 1.70–1.79 |
| `Demo`'s and the libraries' decoders only (28) | | 4.67–5.06 |

**The decoders cost nothing to rebuild; the program's own value costs
everything.** The bench reads `input`, a top-level value that builds `big` and
encodes it, inside its loop. On JavaScript a top-level value is computed once,
when its module is initialized, so `input` is encoded once. On the BEAM it was
encoded at every reference: 0.204 s a round against 0.074 s once it is kept,
where the decode itself is the 0.074. Nothing about the program says so, and
the multiplier is the loop's count — a cost the program pays on one backend
and not the other. D375 and D373 settled that for concurrency: code costs on
the BEAM what it costs on JavaScript, and a cost only one backend has is paid
where a call names it, as `Task.parallel` names its copy. A top-level
reference names nothing.

And the memo's own cost, measured in a loop of ten million on a `{decoder,
Fun}` value: 8.5 ns to rebuild it, 18 ns to read it back from
`persistent_term`; a `put` of a new key with a thousand already present, 1 µs;
a `put` that replaces a key, 22 µs, since that is the one that starts a global
garbage collection.

### BM31.4 · D412

**D412 · A top-level value that is not a constant is computed once, on its
first reference, and kept in `persistent_term`.** `Emit.definition` writes a
value one of two ways:

- **a constant** — a literal, or a constructor, record or array of constants,
  which `expr` writes as a term `erlc` pools; a reference to another top-level
  name, which is a call to a constant, a curried chain or a memo; or a crash,
  which nothing could keep — as its term, as before.
- **anything else** as two forms. `f/0` reads `{Module, f}` from
  `persistent_term` and answers it; if it is not there, it calls
  `geng_rt:memo({Module, f}, fun 'f$value'/0)`, and `'f$value'/0`, not
  exported, holds the body.

`geng_rt:memo/2` computes the value, looks again, and keeps the term another
process stored first rather than replacing it, because a `put` over an
existing key is the one that costs a global collection. The window between
that second look and the `put` is still open; losing it costs one collection
and nothing else, since the two terms are equal.

A value whose computation crashes is never stored and is computed again at the
next reference, as it is now. A value computed during its own computation
loops, as it does now. A value is kept for the life of the node, as a
JavaScript module's value is kept for the life of the program. A decoder like
`Json.Decode.int` pays 10 ns a reference for a memo it did not need; the rule
has no exception for it because a rule that asked what a value costs to build
would need to know, and one that says "a value is computed once" is the rule
JavaScript already has.

The bench, rebuilt by the compiler rather than by hand: **4.33–4.43 s at 20
rounds before, 1.74–1.78 s after**, and 0.29 s with no rounds.

### BM31.5 · What holds it

`corpus/interop/value-once` builds a library whose values call an `erlang`
extern that counts its calls in a table the driver reads, since how often a
value is computed is otherwise invisible to Geng. `table`, three calls a
computation, counts 3 after a thousand calls of a function that reads it and
after `doubled`, another value built from it; fifty processes racing for
`racer`, whose extern sleeps, get one answer; `failing`, which crashes after
its count, counts 2 after two references; the names stored under the module
are `doubled`, `racer` and `table` and not `constant` or `failing`. Run
against the compiler before D412, `table` counted 3,003 and nothing was
stored. The case goes through `dialyzer` with the rest of `corpus/interop`, and
`prim-coverage`'s dialyzer run holds every memoized value's `-spec` beside its
`'f$value'`.

### BM31.6 · The gates, for §BM30 and §BM31 together

Ten gates in 2,499 s. `run` is 1,377 pass, 35 diverge, 164 skip: 22 new passes,
`erlang-reserved-words` on eight targets and the two reject cases on seven,
and stock Gren's two skips of them; nothing else moved. `beam` holds eleven
interop cases, the runtime's 41 rules rows, and `prim-coverage`'s `dialyzer`
at 1,663 specs and 30 dead clauses, as before. `wire` has check 8
(`m2-seam.md` §DS6.10). `core-golden` and `fmt` failed on the one thing they
should have, `erlang-reserved-words` with no golden, which is recorded; no
other golden moved, since D412 is the BEAM backend's and Core does not change.
With it recorded, `core-golden` holds 138 items and `fmt` says formatting
changed no Core. The fork's `cabal test` is 400 of 400.


## BM32 · An `erlang` row calls a function that is there — **DONE, 2026-09-22 (D413)**

§BM30 left a row whose module no package has building cleanly and failing
when it ran, beside D387's refusal of two packages with one `src/Ext` module,
which was never built. Both waited on whether a row may name an Erlang/OTP
module directly, since a check that required the file would forbid it.
**Gilbert's decision: it may.** `@externPure(erlang, "erlang", "phash2")` is a
row, with no file of its own.

That moves the check out of the front end. Only a node knows which modules OTP
has, so the build asks one.

**D413 · A BEAM build holds what each `erlang` row names to the toolchain.**
Three rules, in the order the build meets them:

1. **No two `src/Ext` modules in a build have one name, and none has the name
   of a module of the BEAM runtime** (`geng_rt`, `geng_prim`, `geng_in`,
   `geng_main`). A module name is global in a node: two packages' files would
   compile into one `.beam`, the later over the earlier, and one package's
   externs would call the other's code. `Terminal.Beam.distinctExterns`
   refuses it before `erlc` runs, as `EXTERN MODULES COLLIDE`, naming both
   files, the project's relative to it.
2. **No `src/Ext` module has the name of an Erlang/OTP module**, which would
   replace OTP's for everything in the node, not only this program.
3. **Each row's function is exported, at the arity D387 gives the row, by the
   module a node finds with the build's modules first on its code path** —
   the declared arguments, and a `Succeed` and a `Fail` after them for a
   `Task` extern. The report names the extern, the call, and the arities the
   module does export, so a `Task` extern written against an OTP function's
   own arity says what is missing.

Rules 2 and 3 are `packages/beam-backend/build/geng_check.erl`, carried beside
the escript writer as `Geng.Beam.Runtime.externChecker` and run with the
build's `escript` after `erlc`, with the reached rows from
`Geng.Beam.Build.erlangCalls`. It writes each problem on standard error and the
build ends with `ERLANG EXTERNS DO NOT RESOLVE`. A row that calls a module the
build shadows is not reported again, since the module OTP loads is its own.

**Found on the way:** `Config.packages` names `core`'s root twice, as
`corePath` and among the dependencies, so every build had given `erlc` each of
`core`'s five `src/Ext` files twice. `externSources` lists a file once now; the
first version of rule 1 caught it by refusing `core` against itself.

**What it refuses that a release might want:** a module that is neither the
build's nor OTP's, such as a third-party Erlang library a rebar3 release would
bring. The check runs against the toolchain's code path, which has OTP and
nothing else, and the decision was about OTP. `open-items.md` registers it.

**What it costs:** 0.18 s a build, one `escript` start, of a 4.9 s build of a
one-module program.

**What holds it.** `reject/extern-erlang-not-found` is a module nothing has, an
OTP function at an arity OTP does not export, and a `Task` extern written at
its OTP function's own arity, beside one good row that is not reported.
`reject/extern-erlang-shadows-otp` has `src/Ext/lists.erl`, and
`reject/extern-erlang-module-collides` `src/Ext/geng_rt.erl`. The two-package
case was probed by hand, an application's `src/Ext/geng_core_time.erl` against
`core`'s, and refused naming both files; the corpus has no case with two
packages that each carry `src/Ext`, and `core`'s path in the report is the
machine's. `accept/extern-erlang-otp` calls `erlang:abs/1`, `erlang:max/2`,
`math:sqrt/1` and `erlang:byte_size/1` with no file, each with a Geng body
the JavaScript targets compile, and prints the same on seven targets.

**The gates.** Ten in 2,676 s. `run` is 1,405 pass, 35 diverge, 168 skip: 28
new passes, `extern-erlang-otp` on seven targets and the three reject cases on
seven, and stock Gren's four skips of them. `core-golden` holds 139 items with
the new case's golden; `passed/deps.sha256` moved only to add
`extern-erlang-otp` beside `int-wrapping` as a user of the same specialized
`core.Math`. `beam`, `cache`, `wire` and `fmt` pass. No Haskell changed, so
`cabal test` was not rerun.

## BM33 · Where the backend stands, 2026-09-22

This document was written commit by commit and stops at §BM32. What happened to
this backend after it is in `m2-interop.md`, because M2's second half was about
Erlang calling Geng rather than about emitting Erlang — and it changed the
emitter anyway, in places a reader of §BM19 would not think to look. This
section is the check of the whole document against the tree: what the numbers
are now, what the second half asked of the backend, and what is left.

### BM33.1 · What a `beam` build is

One command, `geng make Main`, in one process (§BM23, §BM24), and
`geng run Main` builds under `.gren/` and runs what it built (§BM25). The
backend is `packages/beam-backend`, written in Geng, compiled into the
compiler's front end as a `[sources]` path (D382) along with the runtime it
carries (D389). A build finds `erlc` and `escript` by flag, environment or
`PATH` (D390), and what it leaves is an escript and an `<output>.ebin/`
directory (D384, D388). A build with no `main` is a library instead: an
`.ebin` an Erlang program calls into, whose roots are the named modules'
exposed values (D399, `m2-interop.md` §EI13).

### BM33.2 · The numbers, re-measured

`harness/beam.py`, one of the ten gates a non-syntax change runs
(`fmt-fuzz` is an eleventh that only a syntax change adds):

| what the gate holds | today | argued in |
|---|---|---|
| the carried runtime against the Erlang beside it | **5 files** | §BM24.1, D389 |
| `erlc +warnings_as_errors` over hand-written Erlang | **13 modules**, no warnings — the runtime's six and `core`'s seven `src/Ext` | §BM19.1, §BM19.2 |
| §E18's rules, rule by rule | **46 rows** (five added for D430, `m2-interop.md` §EI28) | §BM19.1 |
| the primitive table's edges | **237 rows** | §BM19.5–§BM19.10 |
| D387's calling convention over `core`'s rows | **14 rows** (one added for D430) | §BM19.2 |
| the differential against the JavaScript the other backend emits | **38,349 rows over 145 primitives, 0 disagreed** | §BM19.5 |
| the prim table, each name at the code the compiler gave it | **168 names** | §BM19.4 |
| the Geng linker against the compiler's own | **138 of 138 programs** | §BM19.3 |
| every emitted form's `-file` against a real Geng row | **1,639 forms over 39 Geng sources** | §BM21.4 |
| D384's two artifacts and `geng run`, the same bytes three ways | 55 modules, a 216 KB escript | §BM22.5, §BM24.5, §BM25.3 |
| a refused build keeps the last good one | 98 files and the escript unchanged | `m2-interop.md` §EI18 |
| `dialyzer` against the types the front end proved | **1,671 specs**, nothing returning what its type forbids, **30 dead clauses** | §BM26.4 |
| the emitter with the Core passes off | `accept/let-rec-groups` | §BM28.3 |
| Erlang calling Geng, and programs run both ways | **24 `corpus/interop` cases** (four added 2026-09-23, §EI27) | `m2-interop.md` §EI9 |

And the corpus, which is the criterion (`run.py`): of **138** accept cases the
`geng-beam` target passes **111**, diverges on **2** and skips **25**, every
skip a JavaScript-only feature and no skip the backend's; of **68** reject
cases it runs **62**. The whole corpus over eight targets is **1,648 case-runs
— 1,440 pass, 35 diverge, 173 skip**.

**The two divergences are the two this document argued for.**
`accept/bytes-widths` is A1: Erlang cannot hold a non-finite float, so Geng's
`nan` is one value with no payload and four rows of that case ask for a
payload back (§BM19.9). `accept/main-stalled-exit-status` is D372: a BEAM node
cannot tell a `main` nothing will wake from one about to be woken (§BM8), and
its record carries `# hangs: yes` as well (§BM19.10). Each is in the case's own
`divergence.txt`, the first `resolved-by: nothing` and the second by X23, which
is the question rather than a plan.

### BM33.3 · What M2's second half asked of the backend

Each of these is emitter or build work that came out of the interop half and is
written up in `m2-interop.md` rather than here, §BM30 to §BM32 being the three
pieces of it that were this document's:

| | what it is |
|---|---|
| D399, D400 | a build with no `main` is a library; a constrained root is refused by name, the specializer giving it no single copy (§EI13) |
| D401 | F3's normalizer generated from the declared type: a root an Erlang program calls checks each argument before the body, and an `erlang` row's result is checked on the way in (§EI14) |
| D405 | `runtime = "beam"` is a runtime the compiler builds, so a BEAM program no longer claims to run on `node` (§EI11) |
| D411, D413 | an `erlang` row's two names are bare atoms, checked in the front end; and the build holds each row to the toolchain — no module collisions, no shadowing OTP, and the function exported at D387's arity (§BM30, §BM32) |
| D412 | a top-level value that is not a constant is computed once and kept in `persistent_term` (§BM31) |
| D414, D426 | a module OTP calls into is a link root; and a `beam` build compiles every Geng module of the project, since nothing the build can see imports a server an Erlang supervisor starts (§EI21, §EI25) |
| D418 | `erlang-libraries` on `ERL_LIBS`, for a third-party Erlang library a row may name (§EI21.8) |
| D419–D425 | `Inbound`: every type's check supplied where a value only Erlang can hand in crosses, with `Dict` and `Set` built from an Erlang map under a comparison generated from the key's type (§EI23) |
| D427, D428 | the outward direction: a `Beam.Server` callback's reply is an outward site (`f$reply/1`), and `Outbound` carries what goes out through a row that takes anything at all (§EI25) |

The shape of all of it is one sentence: **the emitter now writes the boundary,
not only the program.** §BM17.3's representation table said what a Geng value
is in Erlang; D401 and D419–D428 are that table read in both directions, at
every place a value crosses, generated from the type rather than promised.

### BM33.4 · What is left

Three things in `open-items.md`, none of them blocking:

- **The scheduler's state is in the process dictionary** (§BM19.1). 0.37 µs an
  `andThen` step against 0.25 for state in a loop's arguments, measured at
  §BM13 and 0.35 at the gate. Moving it needs the scopes to become nodes the
  scheduler owns. When a program's profile asks. *Closed 2026-09-26 by D468
  (`m2-beam-toptier.md` §TT43): a tree of one keeps it in arguments (§TT19),
  a tree of several here.*
- **Nothing caches the BEAM runtime's `erlc`** (§BM24.4). *Closed as decided,
  D471 (`m2-beam-toptier.md` §TT43.4).* 0.30 s of a 5.0 s
  build, decided against on 2026-09-20 with the design written down.
- **An outward walk has no holes** (`m2-interop.md` §EI25.3). *Closed as
  decided, D472 (`m2-beam-toptier.md` §TT43.5).* A reference to
  `Outbound.out` at a type that still holds a variable is refused by name
  rather than converted. No corpus case reaches it; the first program that
  does decides the shape.

What this backend does *not* do is written down where it was decided rather
than listed here: no single-module reload and no two builds meeting across
nodes (D371, §BM7), no unscoped Geng spawn (D368, §BM6), and no REPL on any
target (D410).


## BM34 · The primitive differential runs the compiler's JavaScript — **DONE, 2026-11-23**

review-2026-11-21 §8.4 found §BM19.5's `gen.js` a hand transcription of
`Generate/CoreJS/Prim.hs`: a regression there that the transcription did
not follow would pass, since `geng_prim` would still agree with the copy.

The compiler now writes the JavaScript itself. `GENG_DUMP_PRIM_JS=<file>`
has the JavaScript backend write each live numeric primitive (the
integers at four widths, `BigInt`, both floats and the conversions, 141)
as `name <TAB> arity <TAB> expression`, the expression `Prim.prim` builds
for arguments `a0`, `a1` and on, then `bitsHelpers`, the only helpers those
call (`Generate.CoreJS.Prim.dumpTable`, `Generate.dumpPrimJs`). `beam.py`
and `native.py` (for §NA22's C differential, which reads the same table)
each build `accept/prim-coverage` with it set (`run.dump_prim_js`) and hand
the file to `gen.js`,
which makes a function of each expression and evaluates it for each row in
place of the transcribed one; a row naming a primitive the file does not
have fails.

Measured: the table `gen.js` prints is byte for byte the one the
transcription printed, 52,589 rows over 181 primitives, so the copy had
not drifted; every one of the 141 has rows. Dropping `i32_add`'s `| 0` from
the file changes 61 rows, which `check.erl` reports. The string, bytes and
array groups' rows were never transcriptions (each states the answer the
specification gives) and are as they were; the 76 primitives with no row of
their own are in those groups and the task, source and dictionary ones.


## BM35 · Every live, pure primitive in the differential — **DONE, 2026-11-25**

review-2026-11-21 §8.4 and §BM34 left 76 primitives with no row of their
own. Read against `Core.Prim`'s 240 codes, many of them were already
compared, inside the compositions a transient needs (`tr_fill_run`,
`bo_append_to_run`, `bt_build`); what was in no row at all was
`bytes_span_within`, `tr_span_masked`, `tr_push_utf8`,
`tr_append_narrowed`, `tr_get`, `tr_length`, `tr_new_or_crash`, the two
drops, D1056's and D1059's accumulator appends and copies, `bt_set_u8`,
`bt_length`, and the three `Dict` node builders.

Each has rows now, stated from its specification (Dnene27, Dnene32,
D1026, D1056, D1059, D863, D443): a span over every `from` from below 0 to
past the end and stops short of, at and past the length; every code point
class `tr_push_utf8` encodes, the surrogates and those past U+10FFFF among
them; low bytes of words at both ends of `Int`; a node read back as its
color, key, value and children. The table is 54,006 rows over 203 names
(52,589 over 181), and `geng_prim` agrees with every one. Changing three
of the stated answers (a span with nothing to look at answering 0, the
replacement character as `?`, nine bits kept for a byte) gives 87
disagreements, in all four of those groups.

The C differential (`m3-native.md` §NA22) reads the same rows, and
`harness/c-prim-diff/check.c` now runs the new ones through `geng_prim.h`
too, a builder of bytes read back widened and `tr_span_masked` over a
builder of `Int64`, as the kernel types them: 54,000 rows over 200 names
agree under clang, gcc and UBSan. The three `Dict` rows are not in the
kernel, whose node primitives the printer writes for each node's layout
(`Geng.C.Print.dictHelper`), so they stay counted as not there.

The 33 codes with no row are listed in `harness/beam-prim-diff/README.md`
with why: five retired, the eight `str_` offsets §Z3 makes differ by
design, and the `task_`, `source_` and `debug_log` primitives, which are a
scheduler's, a channel's and standard error's and are held by the corpus.

## BM36 · The review's BEAM lows — **DONE, 2026-11-26**

review-2026-11-21 §7 listed five low items for the BEAM backend.

**A top-level named `module_info`.** `erlc` defines `module_info/0` and
`module_info/1` in every module, so a Geng value or function of that name did
not build: "function module_info/0 already defined". `Erl.functionName` writes
it as `geng$module_info`, which no Geng name can be, at its definition (and its
`$value` form), at its checked entry, and in `Emit.globalCall`, the one place a
top-level is referred to. An Erlang caller of an exposed `module_info` calls
`'geng$module_info'`. It is the one top-level name the backend changes.
`accept/module-info-name` (a value, and a function in another module) passes
on every target, and failed on geng-beam before. `interop/library-roots`
exports a `module_info` and calls it from Erlang, beside `erlc`'s own.

**An `Array` going out was copied three times**: `arr_to_list`, the
comprehension's list, and `list_to_tuple`, even when no element is converted.
Now `geng_in:array_out/1` answers a tuple as it is and makes a tree a tuple.
Measured at 10,000 `Int`s: 110 µs before, 0 after. With converted elements
the comprehension stays. A hand loop over `element/2` that skipped
`tuple_to_list` was measured at 196 µs against its 117, so it was not taken.

**`Range` keys a walked binding by its Core name.** A `Compares` fact names
its operands by those keys, so a binder shadowing another in scope would have
the outer's comparison refine the inner. Core has no such binder: Gren has no
shadowing, the inliner renames what it copies, and `Core.Lint` refuses one
after each pass under `GENG_CORE_LINT`. `core-golden` lints with the native
pass list, which runs every BEAM pass but in another sequence. So the accept
corpus was built on geng-beam with `GENG_CORE_LINT=1`, and no build failed
the lint: 221 pass, the 4 known divergences, 67 skipped. `within`'s comment
now says what the key relies on, and the key is unchanged.

**`geng_server` and `geng_statem` read a `Spec` by position** in D443's flat
tuple. A field added and another removed would keep the tuple's size, and the
patterns would read wrong fields. The `beam` gate now holds each module's
layout comment to the Geng type's fields in alphabetical order. It also holds
each pattern's `{spec, …}` size to that count, and each part named after a
field (`Cast`, `_Release`) to that field's place. A swapped comment and a
swapped pattern were both refused when tried.

**`geng_in:tuple/2` and `array/3` took any term shaped like a tree**, a list
of one five-tuple. `tuple/2` passed it in unread, so a malformed one went
wrong wherever Geng first read it. Both now read it with the walk Geng's code
uses (`tree_list`). They refuse it at the boundary ("Array, a tuple or a
well-formed tree") unless the walk gives its count of elements, and hand Geng
an `Array` rebuilt from them. A tree comes in only as Geng's own state across
an upgrade (D458), so the O(n) rebuild is paid there. `geng_prim_rules`'s
boundary rows hold all three of these changes.

## BM37 · The review's E6: the shapes the BEAM's tests did not reach — **DONE, 2026-11-26**

review-2026-11-21 E6 found three gaps, each now closed:
- `beam-prim-diff`'s arrays had at most five elements and its strings were
  short, so no row met a tree, a view of one or a two-part string;
- `Range` had no test;
- the review's `beam/fz.erl` model test was not in the repository.

**The differential grows its long values.** `gen.js` gains two arrays of 70
and 130 elements and two strings of 90 and 120 bytes. Each is past the
gate's thresholds of 64. `check.erl` runs every row that takes one a second
time with it grown: the array made a tree by a short append, the string made
two parts by appending all but its first character to it. Both answers are
held to the JavaScript's: 54,602 rows, 592 of them run again grown, none
disagreeing. With a tree's last element dropped in `arr_to_list` (a mutation
tried once), 129 of the grown rows disagreed.

**`fz.erl` is `geng_prim_model_rules`**, beside the other rules modules
and run by the gate with them. It runs 8,000 random sequences of operations
from a fixed seed, checks each value against a list or a flat binary after
every step, and checks that the value it came from is unchanged. Its
thresholds are now `geng_limits`' and no longer a written 64. It takes
about 30 s. With the same mutation it failed four operations into its
first sequence.

**`Range` has a suite**, `packages/beam-backend/tests` (`Test.Range`, 15
tests), run by `suites`. `Geng.Beam.Range` is exposed for it.
- What a literal, a `let`, a comparison in each branch (in place or bound
  by a `let` first) and a literal pattern let `unwrapped` leave out.
- The seven places where leaving the wrap out would be wrong: a parameter,
  a bound sum that may wrap, `n - 1` under `n < 100`, `n + 1` above it, two
  literal edges, and a product past `Int`.
- With `fits` answering `True`, those seven failed.

