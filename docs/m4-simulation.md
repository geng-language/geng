# Survey: deterministic simulation of `Task` programs

Status: **surveyed 2026-12-09 on gmktec7; nothing decided.** Gilbert asked
for it after `m4-model-check.md` §MK21. There, a TLA+ model found three
faults in the Story Point Saloon's server that `Geng.Explore` could not
reach, because the server does its effects inside `Task`s, and nothing ties
the model to the code. This survey asks whether Geng can run the real
program on a simulated world instead: a clock, timers, network and disk
under a seed's control, so that a failing run replays exactly. Section
numbers are §SM*n*. §SM7 has the questions for Gilbert.

---

## SM1 · The idea, and who does it

**Deterministic simulation testing** runs a program with every source of
nondeterminism replaced by a simulation driven by a seed: which ready event
comes next, how late a timer fires, whether a write fails, when a
connection drops. Time is virtual, so a 30-minute timeout passes at once.
A seed that finds a failure replays it exactly, every time.

- **FoundationDB** built its database inside such a simulator from the
  start, and runs it as its main test.
- **TigerBeetle's VOPR** runs a whole cluster in one process under a seed,
  with faults in the network and storage.
- **Madsim** (Rust) replaces the tokio runtime, its timers and its network
  with a simulated one, so an async Rust program runs deterministically
  unchanged. Geng's position is closest to this: a `Task` is a value that a
  runtime interprets, and the runtime is the backend's.
- **Concuerror** (Erlang) is different in kind. It explores the
  interleavings of a real Erlang program's processes systematically, with
  partial-order reduction, by instrumenting its modules. It applies to
  Geng's BEAM output directly, if the output can be instrumented (§SM4).

## SM2 · Where nondeterminism enters a Geng program, measured

A pure function is deterministic. A `Task` program's nondeterminism comes
in at two places only: an effect, which is always an `@extern`, and the
scheduler's order of work.

**The externs.** Every effect is an `@extern` whose implementation is
called with `succeed` and `fail` and calls one of them once, at once or
later (`m1b-extern.md` §H, F1). The effectful ones in the standard library,
counted by function:

| package | effectful externs | targets |
|---|---|---|
| `core` | 12 | js, erlang, c |
| `node` | 75 | js |
| `os` | 71 | c |
| `beam` | 30 | erlang |
| `crypto` | 30 | js |
| `browser` | 18 | js |
| `stream` | 14 | js |
| `test-runner-beam` | 4 | erlang |
| `log` | 3 | js, erlang, c |
| **all** | **257** | |

`core`'s 12 are the ones every program can reach:
`Console.write`/`writeErr`, `Process.sleep`/`workWith`,
`Random.entropyWith`, `Time.nowWith`/`monotonicWith`/`hereWith`/
`everyWith`/`cancelWith`/`getZoneNameWith`, and `Bytes.hostEndianness`.
They are the clock, timers, entropy, a work counter and the console. A
program's own externs (the Saloon's `saloon_web`, for one) are effects
too.

**The scheduler, on JavaScript.** `Generate/CoreJS/Prim.hs` emits it
(`taskHelpers`, D246). It keeps one FIFO queue of processes and steps each
until it waits on an extern (tag 2), whose callback puts it back on the
queue. Nothing else in it is ordered by the host: `concurrent`, `race`,
`spawn` and `Source` are all primitives that it orders itself. **So on
JavaScript the only nondeterminism is when each extern calls back, and
with what.** A simulator that owns those callbacks, and a clock, owns the
whole run.

**On the BEAM**, `concurrent`'s fibers share one Erlang process (D375), so
within a process the order is the Geng runtime's again. Between processes
it is the VM's: message order, `send_after` timers, monitors, a crash and
its supervisor's restart. `Beam.Process`, `Beam.Registry` and
`Beam.Supervisor` are externs, so the same boundary holds, but what lies
behind it is OTP, whose behaviour a simulation would have to copy.

**Native** (`os`, 71 externs) has its own scheduler in C. It was not read
for this survey.

## SM3 · A prototype on node, measured

`harness/simulation/` holds it: `sim.js`, two programs, and `run.sh`,
which builds them and runs them over many seeds. It needs no change to the
compiler. `sim.js` rewrites a built bundle's `sleep` and `write` externs,
so that instead of calling node's `setTimeout` and `stream.write` they
hand their completion to an engine. The engine keeps a virtual clock and a
list of pending events. When the program has nothing left to do, it fires
the earliest event, choosing by the seed among those due at the same time.
A timer may also fire late by a seeded amount up to a bound (`jitter`), as
a loaded machine's do.

**Order.** Three workers sleep 20, 10 and 10 ms and print their names.
Over 100 seeds, 43 print `b` before `c` and 57 `c` before `b`. Each seed
gives the same order every time. A run takes 20 ms of virtual time and no
real waiting.

**A lost update.** A server process holds a counter. A worker reads it,
spends 5 ms, and writes back the value plus one. A second worker starts
6 ms later. With timers that fire exactly when due, the second read comes
after the first write, so the count is always 2. The results, 100 seeds
each, from `run.sh`:

| run | count 1 (lost) | count 2 |
|---|---|---|
| real node, 20 runs | 20 | 0 |
| simulated, exact timers | 0 | 100 |
| simulated, timers up to 2 ms late | 55 | 45 |
| simulated, timers up to 4 ms late | 75 | 25 |

**What the prototype found:**
- **A simulated clock is a model, and an exact one hides real timing.**
  Real node lost the update on every run (50 of 50 in a longer run),
  because `setTimeout` makes a 0 ms sleep take about 1 ms, which moves the
  first write past the second read. The exact simulation never lost it.
  Lateness has to be one of the simulation's choices. With it, the
  simulation reached the failure on more than half its seeds, and replays
  each one exactly.
- **The seed must be mixed before use.** A xorshift generator started from
  a small seed gives small first values, so the first prototype chose the
  first due event on every one of seeds 1 to 5, and found one order.
- **Cost:** 26 ms a run, of which 23 ms is node starting. Seeds run inside
  one process would cost a few milliseconds each.

**What it does not show.** The prototype simulates two externs. A program
that also reached a real one, a file or a socket, would mix real and
simulated time and stop being deterministic. A simulation build has to
simulate every effectful extern the program reaches, or refuse to build.

## SM4 · The BEAM

The Saloon's faults are BEAM faults: two sockets' processes interleaving
on `Registry.count` and `Supervisor.startChild`, a room's `send_after`
timer, a crash and a `Transient` restart. There are two ways to reach
them.

**Concuerror on the generated Erlang.** The BEAM backend writes plain
Erlang and compiles it with `erlc` without `+debug_info`. That was
measured in `Terminal/Beam.geng`: debug info doubles a `.beam` file "for
something no one reads yet", with a flag promised when there is
something. Concuerror reads the abstract code that `+debug_info` keeps. A
Saloon `.beam` today has `{debug_info_v1, erl_abstract_code, {none, …}}`,
so Concuerror cannot instrument it. **Not measured:** building Concuerror
here was refused by the session's permission check, since it runs a
third-party build that fetches `rebar3`. Whether it works on Geng's
output, and how far it gets through the Saloon's supervisor tree before
the interleavings explode, is the first thing to measure (§SM7, Q1).

**A simulated OTP at the extern boundary.** `Beam.Process`, `Registry`
and `Supervisor` are externs. A simulation could run every process of the
program as fibers of one Erlang process, delivering messages and firing
timers in a seeded order, as `sim.js` does for timers. Then it is the same
design on both backends. The cost is copying OTP: a simulated supervisor
must keep a `Transient` child's spec after it ends normally, as
`m4-model-check.md` §MK21 found the real one does, or the simulation
passes code that fails in production.

## SM5 · The design space

1. **Seeds, or every path.** A seed is one random path through the
   choices: which event next, how late, fail or not. Because a run is
   determined by its choices, the choices can also be enumerated, the
   program re-run from the start on each prefix of choices. This is
   stateless model checking (Concuerror and CHESS work this way). It needs
   no copy of the program's state, which a JavaScript heap cannot give.
   `Geng.Explore` could drive it, its node being the list of choices made.
2. **Faults.** Each simulated extern may fail where the real one can: a
   write refused, a connection reset, a process killed. This generalizes
   puritty's fault injection (`tla.md` TL14) from one hand-written machine
   to any program, with a bound on how many faults a run may have.
3. **What is simulated.** `core`'s 12 externs are the floor. A server
   needs its network (`node`'s HTTP and sockets, `beam`'s processes); a
   tool needs its file system. Each simulated package is a model of the
   platform, and a fault in the platform's real behaviour is found only if
   the model copies it.
4. **Where it lives.** The prototype rewrites a built bundle. A real one
   would be a build switch that links simulated extern modules in place of
   the real ones, refusing a program that reaches an extern with no
   simulation, plus a test API that runs a `Task` under a seed and
   reports the choices of a failing run. On JavaScript the scheduler is
   one per program, so a simulated run cannot share a process with the
   real test runner. Each seed runs its own simulated build, or the whole
   test program is built simulated.
5. **Time.** Virtual time is the cheapest gain. The Saloon's 30-minute idle
   timeout, which §MK21's manual check had to shorten to 3 seconds by
   editing a constant, would pass at once, untouched.

## SM6 · What it would have found in the Saloon

- **A room nobody joins never ends.** A simulation of the server's sockets
  and timers, with "a page closes" as a choice, would reach it directly:
  a page closes after `startChild` and before the join, and virtual time
  runs past the idle timeout. The check is that no room process is left at
  the end.
- **Two creates pass the room limit.** It needs two sockets' steps
  interleaved between `Registry.count` and `startChild`. On the BEAM that
  is message order between processes: Concuerror's ground, or a simulated
  OTP's.
- **Every ended room stays in its supervisor.** This one a simulation
  finds only if its simulated supervisor keeps specs as OTP does. It is a
  fact about OTP, not about the program, and it was found by writing a
  model and checking it against the real OTP (§MK21).

## SM7 · Questions for Gilbert

1. **May Concuerror be built and tried on the Saloon?** It needs a
   third-party build (Concuerror's `make`, which fetches `rebar3`) and a
   `+debug_info` build of the Saloon. That build is a flag the compiler's
   comment on `erlc` already anticipates. The measurement: does it
   instrument Geng's Erlang, and does it find the room-limit race in the
   code before Saloon 469d4be, and how long does it take?
2. **Is JavaScript the first target for a simulator?** The scheduler there
   is already deterministic (§SM2), and the prototype works without a
   compiler change. A first version would simulate `core`'s 12 externs,
   take the build switch and the test API of §SM5.4, and offer seeds and
   lateness. Faults and `node`'s network and file system would come after.
3. **Seeds, or every path?** Seeds are simple and cheap. Every path,
   driven by `Geng.Explore` over the choices (§SM5.1), finds the shortest
   failing run and proves a small case clean, at the cost of re-running
   the program once per path.
