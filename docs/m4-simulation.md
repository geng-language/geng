# Survey: deterministic simulation of `Task` programs

Status: **finished 2026-12-10, Gilbert agreeing; what would reopen it is
§SM26.** **Since §SM28 the simulated compiler is the whole of it, and the
recorded backend of §SM22 to §SM24 is gone.** Its history: **surveyed 2026-12-09 on gmktec7; Concuerror measured on the
Saloon the same day (§SM8); Gilbert answered §SM7: JavaScript first
(Dgmk60), and every path as well as seeds (Dgmk61, §SM9). §SM8's two
fixes built (§SM10, Dgmk62). Every path by replay measured (§SM11);
the JavaScript simulator designed (§SM12); Gilbert agreed its names and
directories (Dgmk63), and it is built: the build (§SM13), and
`geng simulate` with `geng/simulation` (§SM14), node's file system
(§SM15), child processes through stand-ins (§SM16, Dgmk64), streams (§SM17)
and node's handles, links, file streams and piped children (§SM18); the
compiler's front end runs under it (§SM19), and a stand-in can be a task
that writes the simulated file system (§SM20, Dgmk65); faults, within a
budget each simulation sets, found that one fault left the front end's
`geng.lock` empty, now fixed (§SM21, Dgmk66); the backend as a stand-in
surveyed (§SM22), and Gilbert's answers built: stand-ins that talk, a
host's files, the worker served in-process, and `geng make` from its command
line with a recording of the real backend (§SM23, Dgmk67), BEAM and native
builds with `erlc`, `escript` and `clang` replayed, and a refused BEAM build
keeping the last good one (§SM24); `geng help simulation` and the
website's guide (§SM25).** Gilbert asked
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
so Concuerror cannot instrument it. Recompiled with `+debug_info`, it
can: §SM8 measures it on the Saloon.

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

## SM7 · Questions for Gilbert — answered (§SM8, §SM9)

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

## SM8 · Concuerror on the Saloon, measured

Gilbert allowed the download (§SM7, Q1). Concuerror (its `main` of
2026-06-24) builds with the Saloon's `rebar3` and runs on OTP 27.
`harness/simulation/concuerror/` holds the test and how to run it.

**The test.** It starts the registry `rooms-by-code` and the dynamic
supervisor `rooms`, runs `Socket.openRoom` from two processes at once
with `SALOON_MAX_ROOMS=1`, and fails if more than one room is alive at the
end. The Saloon's generated Erlang and its externs are recompiled with
`+debug_info`. Two test-only changes to `saloon_web` keep a run
deterministic and inside what Concuerror supports. A room's code comes
from the calling process instead of `crypto:strong_rand_bytes`. A setting
is parsed by hand, because on OTP 27 `string:to_integer` and
`list_to_integer` call `erts_internal:list_to_integer/2`, which Concuerror
refuses.

**It instruments Geng's output unchanged.** `geng_rt`, `geng_prim`, the
generated `app@Saloon@Server@Socket`, `geng_registry`, `geng_supervisor`
and OTP's `gen_server` and `supervisor` were all instrumented
automatically.

| code | delay bound | interleavings | errors | time |
|---|---|---|---|---|
| before Saloon 469d4be | 2 | 1 | the room-limit race, on the first | under 1 s |
| Saloon 469d4be | 2 | 207 | 0 | 4 s |
| Saloon 469d4be | 3 | 1,464 | 0 | |
| Saloon 469d4be | 4 | 7,096 | 0 | 22 s |
| Saloon 469d4be | none | stopped at 50 min, 7.3 GB, none found | | |

A delay bound of *k* explores every interleaving within *k* departures
from Concuerror's default schedule. The race takes one. The code before
the fix also opened two rooms on 5 runs of 5 outside Concuerror, so on a
real VM the race is not rare.

**What else it found:**
- **`Beam.Registry.count` counts processes that have ended.** It reads the
  ETS table's size, and a row goes only when the registry handles the
  process's `DOWN`. `whereis` checks `is_process_alive`; `count` does not.
  In interleaving 12,810 of an earlier run, both rooms had ended and the
  table still held two rows. Both pages were refused as `saloon-full`
  with no room open. The fault is safe for a limit, which it can only
  over-count, but it is a fault in `packages/beam` (registered).
- **Concuerror does not model time.** A `send_after` may fire at any point,
  so the room's 30-minute idle timer fired at once in some interleavings,
  and rooms ended right after they started. Such runs are possible only in
  the sense that any delay is. A property that depends on a timeout not
  having passed yet cannot be checked this way.
- **The test's own exits need saying.** Unless told, Concuerror counts as
  errors a process left waiting when the test returns (the registry and
  the supervisor), and an exit `killed` or `shutdown`, which is how a room
  over the limit is stopped.
- **The unbounded search does not finish.** Two creates through a
  supervisor, a registry, `gen_server` and the Geng runtime is already
  past what exhaustive search covers in 50 minutes. Bounded search is the
  practical form, and it gave its answer in seconds.

## SM9 · Decisions

**Dgmk60 · Geng's own simulator targets JavaScript first, and the BEAM
uses Concuerror.** Gilbert left the target to this survey. On JavaScript
the scheduler is already deterministic (§SM2), the prototype works
(§SM3), and no tool exists. On the BEAM, Concuerror works on Geng's
output today (§SM8). What it needs from Geng is a build with debug info:
a `geng make` flag, as the comment on `erlc` in `Terminal/Beam.geng`
anticipated, and a way to run a Geng `Task` from a Concuerror test. A
simulator of OTP is not started.

**Dgmk61 · Seeds, and every path as well (Gilbert, 2026-12-09).** The
simulator offers a seeded random run and an exhaustive search over the
same choices (which event next, how late, fail or not), the second by
re-running the program on each prefix of choices (§SM5.1). §SM8 says the
exhaustive search needs a bound to be practical. Concuerror's delay bound
is the model: every path within *k* departures from the default
schedule, *k* growing until the time runs out.

**Next:** the JavaScript simulator's design, as a document before code:
the build switch, the simulated externs (`core`'s 12 first), the test
API, how a failing run is reported and replayed, and the bounded search.

## SM10 · The two fixes §SM8 asked for

**`Beam.Registry.count` counts only live processes.** It had read the
ETS table's size, and a row stays until the registry handles its
process's `DOWN`. No constant-time exact count exists, since the
registry hears of a death only by message, so following correctness
first, `count` now reads the pids with one `ets:select` and checks each
with `is_process_alive`, as `whereis` checks its one. Measured on OTP 27,
per call:

| names | table size (before) | live count, `foldl` | live count, `select` (built) |
|---|---|---|---|
| 200 | 0.1 µs | 26 µs | 6 µs |
| 20,000 | 0.1 µs | 4.4 ms | 1.1 ms |
| 200,000 | 0.3 µs | 97 ms | 38 ms |

`select` rather than `foldl` because `foldl` fixes the table with
`ets:safe_fixtable`, which Concuerror does not support, and it is faster
anyway. The cost is in the function's documentation. `corpus/interop/registry`
gained a line that suspends the registry, ends a named worker and counts:
the old `count` gives 50 there and the new one 49.

**Dgmk62 · `--debug-info` covers the BEAM.** `geng make --debug-info` and
`geng run --debug-info` (fork d2521781) compile a beam program's modules with
`+debug_info`, the flag D512 gave native programs. `geng release` and
`geng test` do not take it. The flag's help no longer says only native
reads it. The default stays without, for the size Terminal/Beam.geng's
`erlc` comment measured (726 KB against 380 KB of `.beam`).

Together: the Saloon at 469d4be built with `--debug-info` has debug info
in all 60 of its modules, and Concuerror runs on them with only the
test's own two files recompiled. 9,114 interleavings within a delay bound
of 4, no errors, 26 s; more than §SM8's 7,096 because `count` now asks
after each room.

## SM11 · Every path by replay, measured

`harness/simulation/explore.js` is the prototype of Dgmk61's exhaustive
search. It evaluates the bundle afresh for each run, which gives the run
its own scheduler, inside one node process. A run takes its choices from a
prefix, and the first option at each point after it. The next prefix moves
the last choice that has another option on to it (depth first, stateless,
as Concuerror does). The choices are the same as `sim.js`'s: which of the
events due at once fires, and how late a timer is. A delay bound *k*
keeps the runs with at most *k* choices other than the first.

| program | timers late by up to | bound | runs | time | outcomes |
|---|---|---|---|---|---|
| race | 0 ms | none | 1 | 1 ms | count 2 |
| race | 1 ms | none | 22 | 3 ms | 14 count 2, 8 count 1 |
| race | 2 ms | none | 102 | 7 ms | 51 count 2, 51 count 1 |
| race | 4 ms | none | 725 | 27 ms | 265 count 2, 460 count 1 |
| race | 4 ms | 1 | 17 | 3 ms | 9 count 2, 8 count 1 |
| race | 4 ms | 2 | 115 | 8 ms | 47 count 2, 68 count 1 |
| order | 0 ms | none | 6 | 1 ms | 3 `b c`, 3 `c b` |
| order | 2 ms | none | 72 | 3 ms | 36 `b c`, 36 `c b` |

**What it shows:**
- **A run in one process costs 0.04 to 0.2 ms** once node has compiled
  the bundle (the first run, 0.9 ms). §SM3's 26 ms a seed was node
  starting. So seeds, too, run in one process.
- **The lost update needs one departure:** the first worker's 5 ms sleep
  firing 1 ms late (the choices `[0,0,1,0,0]`). At bound 1 the search
  finds it in 17 runs. The first failing run found at the lowest bound is
  the shortest explanation, which is what a report should show.
- **Redundant orders are common.** `order` has 2 outcomes over 6 runs at
  0 ms: three writes come due at once, and their callbacks commute. Two
  orders of independent callbacks give the same run. Telling them apart
  needs to know what each callback touches (dynamic partial-order
  reduction). Concuerror does this for Erlang; here it is left out until a
  real program's numbers ask for it.

## SM12 · The JavaScript simulator's design

Proposed, not built. Each part says what it rests on.

**1 · A simulation build.** `geng make --simulate` (and the command in
part 4) builds a program whose effectful externs are simulated. For a
`js` extern whose implementation is `src/Ext/<Module>.js`, a simulation
build takes `src/Ext/Sim/<Module>.js` from the same package, read the same
way, as `Ext.Sim.<Module>` (`builder/src/Generate.hs`, `externFiles`). A
reachable extern whose package has no simulation of it refuses the build,
naming the extern. §SM3 found that a run mixing real and simulated effects
is not deterministic, so there is no fallback to the real one. A program's
own externs are simulated in its own `src/Ext/Sim/`, as the Saloon's
`saloon_web` would be. A pure extern (`String`, `Json`, `Bytes`) is its own
simulation: the rows say which externs are effectful, a table the survey
already counted (§SM2).

**2 · The engine.** A simulation build emits one engine, which every
simulated extern calls, as `sim.js`'s `__sim` is:
- `at(delay, fire)`: an event, fired by the engine when the program has
  nothing else to do, at its virtual time. It answers the cancel function
  an extern returns.
- `choose(n)`: a choice among `n` options, taken from the run's prefix or
  the seed. Every nondeterminism goes through it, so a run is its choices.
- `now()`: virtual milliseconds. `Time.now` is a fixed start (a setting)
  plus `now()`.
- `fault(kind)`: whether this call fails, a choice that is taken only
  while the run's fault budget lasts (0 unless asked for, §SM5.2).
- `entropy(bytes)`: from the seed. Not a choice: enumerating random
  values is not useful, so an every-path search fixes the stream.

The choices are those §SM5.1 named: which due event fires, how late a
timer is (up to a setting, §SM3's lesson that exact timers hide real
timing), and whether a call fails.

**3 · `core`'s simulated externs.** The 12 of §SM2. `sleep` is
`at(time + late)`. `everyWith` is a series of `at`. `write` and
`writeErr` keep the text and complete at once as an event, so a write
interleaves with other work as on node. `nowWith`, `monotonicWith`,
`hereWith` and `getZoneNameWith` read `now()` and settings.
`entropyWith` is `entropy`. `workWith` is `at(0)`. `hostEndianness` is
pure. `node`'s 75 follow by need, the file system and child processes
first, since a tool built on node uses them. `browser`'s are a model of
the DOM's events and come later.

**4 · Running simulations: `geng simulate`.** The scheduler is one per
evaluated bundle (§SM5.4), so a simulated `Task` cannot run inside the
test runner's own. The runner evaluates the bundle once per run instead,
which §SM11 measured at a fraction of a millisecond. A module exposes
simulations:

    simulations : Array Simulation.Simulation
    simulations =
        [ Simulation.task "two workers keep both updates"
            (Counter.twoWorkers |> Task.andThen (expectCount 2))
        ]

`Simulation.task` takes a `Task String {}` and a name: a run fails when
the task fails, or when it stalls (work waiting and no event left to
fire). `geng simulate Module` builds the module with `--simulate`, and for
each simulation runs the bounded search, bound 0, 1, 2 and up, until the
search ends or a time budget is spent; then seeds for the rest of the
budget. Settings (lateness, faults, budget, a fixed seed) are flags with
defaults and can be set per simulation. `Simulation` lives in a new
package, `geng/simulation`, whose `Simulation.task` is pure (it only
wraps the task and its name), so the module builds normally too.

**5 · A failing run.** The report names the simulation, the bound or seed
that found it, and its choices as one string (`0.0.1.0.0`), with the
events of the run in order, each with its virtual time: which extern
was called, which event fired, and which choice was taken there. The
search reaches the lowest bound first, so the first failing run it finds
has the fewest departures. `geng simulate Module --replay=<name>:<choices>`
runs that one run again and prints the same trace, which is the
debugging loop.

**6 · `Geng.Explore`.** Its `step` is pure, and a simulated run is not,
so the search in part 4 is the runner's, written in JavaScript, not an
`Explore` machine. What they share is the shape: a run is a node named by
its choices, and the shortest failing path is what is reported.
`Explore`'s `eventually` (something owed is not owed for ever) has a
simulation counterpart in the stall check, and a stronger one, "this
event happens before the run ends", can come later.

**What is left out:**
- Partial-order reduction (§SM11), until a real program's numbers ask.
- Native. The `os` package's scheduler is C and was not read (§SM2).
  Puritty, the largest Task program, is native, so native is the target
  after JavaScript.
- The BEAM. Concuerror, with `--debug-info` (Dgmk60, Dgmk62).

**Order of building:** the engine and `core`'s 12 with `geng make
--simulate` and the refusal (parts 1–3); then `geng/simulation` and
`geng simulate` with seeds, search and replay (parts 4–5), with a corpus
case for each and `harness/simulation`'s two programs ported to it; then
`node`'s file system and child processes, and a real program under it.

## SM13 · The simulation build, built

**Dgmk63 · `geng simulate`, `geng/simulation` and `src/Ext/Sim/`
(Gilbert, 2026-12-09).** Gilbert agreed §SM12's names and directories: a
command of its own, `geng simulate`, rather than a part of `geng test`; a
package `geng/simulation` for the `Simulation` declarations; and a
package's simulations in `src/Ext/Sim/<Module>.js`.

Parts 1 to 3 of §SM12 are built (compiler 258b827c, core ec6c35c,
compiler-node 50da447):
- **The build.** `geng make --simulate` is the flag, carried through the
  front end's command to `Generate.Request`. A module from which the
  program reaches a `Task` extern is its real file, sealed in a scope of
  its own, followed by its simulation (`Generate.CoreJS.Simulation`,
  `combined`). The pure externs the program reaches are the real ones. A
  `Task` one the simulation does not declare stops the program when it
  loads, naming the file, and nothing falls back to the real one.
- **The refusals.** EXTERN HAS NO SIMULATION, at build time, for a `Task`
  extern whose package has no simulation of its module. ONLY JAVASCRIPT IS
  SIMULATED for another target, which points at Concuerror for the BEAM.
- **The front end** reads `Ext/Sim/<Module>.js` as `Ext.Sim.<Module>`,
  beside `Ext/<Module>.js` (`compiler-node`, `isExternCode`).
- **The engine**, `_GengSim`, comes first in the bundle, as §SM12 part 2
  describes it: `at`, `timer`, `choose`, `now`, `entropy`, `output`, and
  `step` for a runner. Its settings come from `globalThis.__gengSimulation`
  or the environment: `GENG_SIMULATION_SEED` (1), `GENG_SIMULATION_LATE`
  (0 ms) and `GENG_SIMULATION_START`. Choices and entropy are separate
  streams from the seed.
- **`core`'s simulations**, in the `core` fork's `src/Ext/Sim/`:
  `Process`, `Console`, `Time`, `Random` and `Bytes`.

**Two settings the corpus decided.**
- **The clock starts at 2030-01-01.** It is fixed, so a run repeats. It
  started at 2026-01-01 at first, and `accept/core-time`, which checks that
  the clock is past 2026-09-15, failed. A start later than the code was
  written suits programs that compare the clock with a date they know.
- **`Process.work` is the real CPU time**, the one simulated value that
  differs between runs. Its only use is measuring how a function's work
  grows, and the virtual clock does not move while a program computes, so
  a simulated count did not grow and `accept/process-work` failed. It
  answers at once, so it changes the order of nothing.

**Measured.** The `geng-hs-sim` target builds every corpus case with
`--simulate`: 397 case-runs give the output they give on `geng-hs`, none
fail, and 74 skip. 29 of the skips are refusals, for the simulations
not written yet: `node`'s `FileSystem`, `ChildProcess`, `HttpClient`,
`HttpServer`, `Node` and `Signal`, `stream`'s `Stream`, `crypto`, `log`,
and cases' own externs. `harness/simulation/check.sh` holds the rest, eight
checks, all passing:
- a seed repeats;
- exact timers never lose the race's update over 100 seeds;
- timers up to 2 ms late lose it on 54 (the prototype: 55);
- the seed orders `order`'s two due timers 68 to 32;
- a program's own extern takes its own `src/Ext/Sim/`;
- a simulation without a function the program needs stops it at load;
- an extern with no simulation is refused;
- a beam program is refused.

**Next:** §SM12 parts 4 and 5, `geng/simulation` and `geng simulate` with
bounded search, seeds and replay.

## SM14 · `geng simulate`, built

§SM12 parts 4 and 5 (compiler f44d0d94 and daa2c887, core fcaeec9).

**`geng/simulation`** (`packages/simulation`,
`github.com/geng-language/simulation`) is one module, `Simulation`:
`task : String -> Task String {} -> Simulation` names a task, and
`run : Array Simulation -> Task Never {}` is a program's `main`. Its two
externs tell `run` which simulation a run is of and report how it ended.
Built without `--simulate`, as `geng run` builds it, `run` runs each
simulation once, for real, and prints whether it passed. On the counter
below that prints the lost update as a failure too, since real node loses
it (§SM3).

**`geng simulate Module`** builds the module with `--simulate` as
`.geng/simulate`, writes the runner beside it, and starts the runner with
node. The runner is `simulate/geng_simulate.js` in the compiler, carried as
`Terminal.SimulateRunner`, which `simulate/embed.py` generates and
`embed.py --check` holds to it. Its status is 1 when a simulation failed.
Flags:
- `--budget` (seconds, 10): shared equally among the simulations.
- `--late` (ms, 2): how late a timer may fire, each lateness a choice. The
  default is 2 because real node's timers are often a millisecond late,
  which is what lost §SM3's update on every real run.
- `--name`: one simulation.
- `--replay`: one run, from a failure's choices, with its events printed.

**What the runner does.** It evaluates the program once to learn the
names, then once for each run, with the run's settings in
`globalThis.__gengSimulation`. The program gets a `process` with no
streams, so the scheduler adds no hooks and a crash is thrown to the
runner. For each simulation the runner searches depth first within a
delay bound of 0, 1, 2 and up, counting each run once across bounds. It
stops at the first failure, when a bound kept nothing out (every path), or
at half the simulation's budget; then it runs seeds 1, 2, 3 and up for the
rest. A run fails when:
- its task fails;
- it crashes;
- it stalls: the engine has nothing left to fire and the task has not
  reported;
- it does not end: 100,000 events.

**The report** gives the failure, how it was found (the bound and run, or
the seed), the events in order with their virtual times and the extern
that made each, what the program wrote, the choices, and the
`geng simulate` line that replays them. The engine now records a trace,
and `core`'s simulations label their events (`Process.sleep 5 ms ends
(1 ms late)`, one of 2 due).

**Measured**, on `harness/simulation/counter`, §SM3's race as two
simulations:

| simulation | result |
|---|---|
| the counter ends at one or two | passed, every path: 102 runs, under 0.1 s |
| both updates are kept | failed on run 4, at one departure |

The failing run's events say why. The second worker wakes at 6 ms. The
first worker's 5 ms sleep fires 1 ms late, also at 6 ms. The second worker
goes first, reads 0, and both write 1. With `--late=0` both simulations
pass on their only path.

`harness/simulation/check.sh` now holds 19 checks, all passing. The 11 new
ones:
- the compiler carries the runner as its source is;
- the search finds the lost update at one departure;
- a simulation that holds on every path says so;
- the report's replay line;
- status 1 on a failure, 0 with exact timers;
- a replay fails the same way;
- a crash, a stall and a run that never ends each fail
  (`harness/simulation/modes`);
- a simulation with more orders than the search covers goes on to seeds
  and passes.

**Left:** simulations for `node`'s file system and child processes, then a
real program under it (§SM12's order of building); a `geng help` page and
the website's guide; partial-order reduction if a real program's search
asks for it (§SM11).

## SM15 · node's file system, simulated

§SM12's next piece: node's `FileSystem` in a simulation build (node 88b53d6, compiler 1a5868bc). It is
`src/Ext/Sim/FileSystem.js` in the `node` fork.

**What programs use.** The compiler's front end is the largest Geng program
that touches files. Counted by call site, it uses:
- `writeFile` 27, `readFile` 26, `checkAccess` 18;
- `remove` and `listDirectory` 15 each, `makeDirectory` 14;
- `realPath` 9, `makeTempDirectory` 6, `move` 3;
- `metadata`, `homeDirectory` and `currentWorkingDirectory` 2 each;
- `copyFile` and `appendToFile` 1 each.

These, with `truncate` and the directories (home, working, temporary,
`/dev/null`), are what is simulated. File handles, streams, links,
ownership, times and watching are not. A program that reaches one is
refused when it is built.

**The model.** Each run has its own file system in memory:
- It starts with the home directory `/home/simulation`, the working
  directory `/home/simulation/work` under it, `/tmp` and `/dev/null`, all
  empty.
- Each operation is an event at the time it was asked for, and takes
  effect when it fires. So the engine chooses the order of operations under
  way at once: two tasks that read and write one file interleave as they
  could on a disk.
- A failure carries node's code and node's message, so a program's error
  handling sees what it would see for real:
  - the call, and the path or `'old' -> 'new'`;
  - no path for a read of a directory;
  - `lstat` and the absolute path for a `realPath` that does not resolve;
  - `ERR_FS_EISDIR`'s own wording for a directory removed without
    `recursive`.
- Every file can be read and written, and none can be executed; a
  directory can be all three.

**Checked against node.** `harness/simulation/files` runs 46 steps: each
operation succeeding, and each way it fails that its documentation names.
It prints each answer, or the error's code and message, with the working
directory written as `.`. Run for real in an empty directory and run
simulated, the two print the same 46 lines. `check.sh` holds it, at 22
checks now.

**A missing function is refused at build time.** A simulation that never
names a function the program reaches, as a word of its text, is refused by
`geng make --simulate` with the other refusals: "`FileSystem.js` does not
declare `fstat`". Until now that was found only when the program loaded.
One that names the function without declaring it is still found at load.
`run.py` writes both refusals as the reason for a skip.

**The corpus.** It does not move: geng-hs-sim is still 397 pass, 74 skip.
Every corpus case that touches files also reaches something left out:
- `node-filesystem` reaches handles, streams and links;
- `node-filehandle-metadata` reaches `fstat`;
- `node-filesystem-watch` reaches watching.

Those skips now name what they lack, and `harness/simulation/files` is what
holds the simulated operations.

**Left:** `ChildProcess`. Then a real program under `geng simulate`, and
file handles and streams if one needs them.

## SM16 · Child processes: stand-ins (Dgmk64)

**Dgmk64.** Under simulation, `ChildProcess` starts no real program.
Each program is a **stand-in** that the simulation gives: a function from
the arguments to how the program ended and how long it took. Gilbert chose
this over two other options:
- refusing child processes, as before this section;
- running the real program, which loses determinism and with it replay.

A stand-in is pure, so a run repeats. Its end is a timer, which may fire
late as any timer may (§SM3), so the order in which programs end is among
the choices the search explores.

**The API** is in `geng/simulation`:
- `Simulation.program : String -> (Array String -> Ran) -> Program`.
- `Simulation.withPrograms : Array Program -> Simulation -> Simulation`.
- `Ran` is `{ exitCode, output, errors, milliseconds }`.

`Simulation.run` hands the chosen simulation's stand-ins to the engine
before that simulation's task starts, through an extern that passes their
names, one function from an index and arguments to a `Ran`, and four
functions that read a `Ran`, since a record does not cross. A real build
ignores them and starts the real programs.

**The simulation** is `src/Ext/Sim/ChildProcess.js` in `node` (8b36625; the runner's `require`, compiler 35d75b27). The program
is looked up as it was given. Under a shell, the command's first word is
looked up too, and its other words come first among the arguments.

For `run`:
- No stand-in, no shell: `InitError` with `ENOENT`, as for a program that
  is not installed.
- No stand-in, under a shell: exit 127, with `/bin/sh`'s "not found" on
  standard error.
- A NUL in the program or an argument: `InitError` with
  `ERR_INVALID_ARG_VALUE`.
- A stand-in that takes longer than `runDuration`: `TimedOut`, at the
  limit.
- More output than `maximumBytesWrittenToStreams`: `WroteTooMuch`, with
  the output cut at the limit.
- Otherwise the stand-in's exit code: success at 0, `ExitedWith` the code
  if not.

For `spawn`:
- A child starts as an event of its own.
- Its exit is a timer.
- Its output, when the child inherits the program's, is written when it
  ends.
- `kill` stops the timer, and the child ends by `SIGTERM` as an event of
  its own.
- A piped child is not simulated, since streams are not. It stops the run
  with a message saying so.

A run outside `Simulation.run` has no stand-ins at all. It stops with a
message that names `Simulation.withPrograms`, and `run.py`'s `geng-hs-sim`
target counts such a run as a skip ("starts a program, and has no
stand-ins").

**The runner** now gives the bundle `require`. A real extern file, sealed
beside its simulation (§SM13), loads node's modules at its top.
`ChildProcess.js` does, and under the runner it failed for want of
`require`. Loading a module has no effect a run can see.

**Measured** on `harness/simulation/programs`, under `geng simulate` with
the default 2 ms of lateness:

| simulation | result |
|---|---|
| each way a run ends (7 runs of `cc`, `ld`, `slow`, `chatty`) | passed, every path: 729 runs, 0.2 s |
| spawn, wait and kill | passed, every path: 9 runs |
| the first to end is the fast one (10 ms against 11 ms) | failed on run 5, at one departure: `fast` 2 ms late |

The failing run's trace shows only `steady` ending at 11 ms. `fast` was due
at 12 ms, and the race had already cancelled it, so it never fired. Its
lateness is in the choices (`2.0`), not the events. `check.sh` holds all
three, at 26 checks.

**The corpus.**
- `accept/node-childprocess` and `accept/node-childprocess-ending` now
  build under simulation, and skip at run time for want of stand-ins.
- `accept/node-childprocess-spawn` pipes its child, and is still refused
  for `Stream.js`.

**Left:** streams, which a piped child and file handles both wait on. Then
a real program under `geng simulate`, a `geng help` page and the website's
guide.

## SM17 · Streams, simulated

`Stream`'s externs in a simulation build are `packages/stream/src/Ext/Sim/
Stream.js`.

**Why not node's own streams.** A web stream answers in promise callbacks.
`geng simulate`'s runner fires the engine's events itself, synchronously
(§SM14), so a promise's callback would run outside any event. Its order
would then be outside the search's choices, and a run waiting on one would
look stalled. So the streams are the engine's own:
- A readable is a queue a source pushes to.
- A writable is a queue in front of a sink that takes one chunk at a time.
- A transformation joins the two, with back-pressure by capacity, as a web
  stream's high-water marks give it.

Every answer to the program is an event, so reads, writes and pipes under
way at once interleave as the engine chooses.

The objects keep a web stream's shape where the real extern file reads it.
A transformation has `readable` and `writable`, which the pure `readableOf`
and `writableOf` read (a simulation build keeps a module's pure functions
real, §SM13), and a stream has `locked`. node's simulations build their
streams from `_GengSim.streams` (§SM18).

**Behaviours matched to node's:**
- Locking: a read holds the lock until it answers. A write holds it until
  the stream is ready, and holds it forever when the stream fails first, as
  a writer whose `ready` rejects is never released.
- A write to a failed stream fails with the reason.
- A close of a failed or closed stream fails with node's
  `TypeError [ERR_INVALID_STATE]: Invalid state: WritableStream is closed`.
- A custom transformation's `Close` closes the readable. The write that
  closed it succeeds, and the writable fails after it ("TransformStream has
  been terminated").
- `Cancel` fails both sides.
- `cancelReadable` fails the writable side; `cancelWritable` fails the
  readable side.
- A pipe closes, aborts or cancels the other end as `pipeTo` does.
- The text encoder holds a high surrogate that ends a chunk.
- The text decoder decodes in streaming mode.

**Compression** keeps what it is given and sends it all when the writable
closes: node's zlib, synchronously, as one chunk. A real
`CompressionStream` may send it in more chunks, at other times. Read to the
end, the bytes are the same, and the corpus reads to the end.

**Checked against node.**
- `corpus/accept/core-stream` now passes under `geng-hs-sim`, all 13 rows:
  fromArray, custom transformations, cancelling, locks, pipes, text and
  three compressions.
- `harness/simulation/streams` runs 13 more steps: each failure above, a
  capacity of one with three writes, and half a character to the decoder.
  `check.sh` holds them to node's answers on five seeds with 2 ms of
  lateness.

The first comparison found three differences, each now fixed:
- node prints its `TypeError`s with their code.
- `terminate` fails the writable at once, where mine waited, and stalled
  the next write behind a full readable.
- A close of an aborted writable is refused as closed, not with the abort's
  reason.

## SM18 · node's handles, links, file streams and piped children

**The file system** (`node`'s `src/Ext/Sim/FileSystem.js`, e81cfc4) gains:
- **Symbolic links.** A lookup follows each link on the way, at most 40,
  then `ELOOP`. It follows the last name too, except for `lstat`,
  `readlink`, `unlink`, `rm`, `rename` and `lutimes`.
- **Hard links:** one node under two names.
- **File handles:** `open` with FileHandle's six flags; reads and writes at
  an offset, a write past the end filled with zeros; `ftruncate`, `fstat`,
  `fchmod`, `futimes`, and `fsync` with nothing to flush. A handle keeps its
  node when the name is removed, as an open file does.
- **Modes and times:** `chmod`, `utimes`, `lutimes`. A mode is what
  `checkAccess` reads.
- **File streams.** `readFileStream` gives 64 KiB chunks and opens the file
  at the first read; a failure to open fails the stream, as node reports it.
  `writeFileStream` empties, appends or replaces from an offset.

Failures are now real `Error`s, so one that fails a stream prints as node's
does.

**A child's streams** (`ChildProcess.js`). A piped child's output and
errors come out on its readables when it ends, and they close. Its input is
collected. `Simulation.programWithInput` gives a stand-in that reads it:
- such a stand-in is run when the input is closed, with all that was
  written, and ends its time after that;
- a time limit kills a child whose input is still open;
- `kill` ends a child that is still waiting for its input.

A stand-in made with `Simulation.program` ignores its input and ends its
time after it starts.

**Measured.**
- `accept/node-filesystem` passes under `geng-hs-sim`, as does
  `accept/node-filehandle-metadata`. Between them they cover handles,
  links, offsets, truncation, read after close, and a file stream from an
  offset.
- `accept/node-childprocess-spawn` now builds. It needs stand-ins, so it
  skips at run time.
- `harness/simulation/programs` has a fourth simulation, "a child's
  streams": `cat` given "hello" gives it back, `echo` writes its arguments
  to its pipe, and a `cat` whose input stays open past 50 ms ends by
  `SIGTERM`. It passes on every path, 27 runs.

**Left:**
- Watching, ownership, and node's HTTP servers and clients.
- A real program under `geng simulate` (§SM19).
- A `geng help` page and the website's guide (built, §SM25).

## SM19 · A real program: the compiler's front end

The front end is the largest Geng program on node. It reads manifests,
lists source directories, reads every source, starts git, the backend and
the toolchain, and writes the lock and the cache.

**What it lacked.** `geng make Main --simulate` on the front end built
everything else and refused 9 externs: node's `Node` (`init`, the
environment, the platform, the exit status) and `Terminal` (`init`), and
two of the front end's own, its backend worker and its terminal check.
Each now has a simulation:
- **`Node`.** The process is fixed, so that a run repeats: linux on x64,
  `/home/simulation` as home, and a small environment (`HOME`, `LANG`,
  `PATH`, `PWD`, `SHELL`, `USER`). A runner's `environment` and
  `arguments` settings replace them.
  - Its stdout and stderr are the engine's writables, whose text goes where
    the console's does.
  - Its stdin is empty and closed.
  - A signal listener is installed and never called.
  - `exitWithCode` under `geng simulate` fails the run ("it exited with
    status N before the task finished"). Run on its own, it exits as
    node's does.
- **`Terminal`.** Not a terminal: no colors, no size, never resized.
- **The terminal check** (`Terminal.Color`) answers no.
- **The backend worker.** A worker is the program started again, which a
  simulation cannot do. So the thread is always the main one, and a worker
  asked for fails. The front end then reports THE BACKEND STOPPED. The
  C and BEAM backends and the formatter are therefore not simulated.

The whole front end builds simulated (7.8 MB) and runs. With no arguments
it stops where a front end with no backend binary stops, saying the
backend is not found in `/home/simulation/.cache/geng/0.6.6/bin/geng`.

**A directory's order is a choice.** node lists a directory in the file
system's order, which is neither sorted nor the same on every machine. A
program that depends on the order works on one machine and fails on
another. The simulated `listDirectory` gives two or more entries in name
order or its reverse, a choice the search takes. `harness/simulation/listing/`
assumes the first file listed is the first by name, and the search finds
the failure at one departure (run 2).

**The simulations.** `harness/simulation/install/` runs
`Terminal.PackageInstall.run`, the step every build starts with, from the
front end's own sources (its `source-directories` are the fork's `src` and
`cli`).
- **The project.** An application of four modules in two directories asks
  for `a`; `a` asks for `b`. Both come from directories beside it through
  `[sources]`, and `core` from a standard library directory of its own.
- **Its three simulations:**

| simulation | checks | runs |
|---|---|---|
| a project's local packages resolve and are locked | the packages chosen, the project's modules read, `geng.lock` as written | every path, 96 |
| a build that changes nothing leaves the lock alone | the lock's modification time after a second resolution 1 s later | 957 within 3 departures, then 1,330 seeds |
| two resolutions at once write one lock | both resolutions and the lock, two builds of one project started together | 1,337 within 1 departure, then 1,399 seeds |

(the last two at a 20 s budget; `check.sh` gives them 6 s.)

**Measured.**
- All three pass. Their choices are the listing orders and the order in
  which concurrent reads complete. The front end sorts what it lists and
  keys what it reads, so no order changes what it does.
- The front end's simulation build takes 18 s, as its real build does.
  The search runs about 200 runs a second.
- The work was the 9 externs and the simulation module; none of the front
  end's code changed.
- `accept/node-process` now passes under `geng-hs-sim`, which makes 401
  (from 400). It prints the platform and the environment the simulated
  `Node` gives.
- `check.sh` has 38 checks, all of which pass: the listing order, and the
  three simulations. The fork is node 4806721 and compiler 567c320f.

**Left out.**
- Hosted packages: git is a stand-in, and a stand-in cannot write files,
  so a clone cannot be simulated yet (built in §SM20).
- The backend binary, for the same reason; a build past resolution needs
  it.
- `Node.getEnvironment`'s arguments reach `main` but not a simulation's
  task. So `geng make` as a whole, from its command line, is not run;
  its parts are.

## SM20 · Stand-ins that do things (Dgmk65)

**Dgmk65.** A stand-in may be a task, `Simulation.programTask`, which does
to the simulated world what its program would: a stand-in for `git clone`
writes the checkout with `FileSystem`. Gilbert agreed on 2026-12-10, after
§SM19 found that a stand-in that only answers cannot be git or the backend.
It widens Dgmk64 without replacing it: `program` and `programWithInput` are
still pure, and a run still repeats, since the task's effects are the
engine's.

**The API:**
- `Simulation.programTask : String -> (Started -> Task String Ran) -> Program`.
- `Started` is `{ arguments, input, directory }`. The directory is where the
  child runs, absolute, which `git rev-parse HEAD` in a checkout needs.
- The child ends after the task's own virtual time and then its `Ran`'s
  `milliseconds`. A time limit counts both.
- A task that fails fails the simulation, with "the stand-in for "git"
  failed: …". A stand-in that cannot do its part is the simulation's
  mistake, not the program's, so the child does not end.

**How a task runs.** ChildProcess's simulation runs in JavaScript, and a
Geng task is not something it can start. So `Simulation`'s `outcome` makes
a `Source` before the simulation's task, and serves it: each request is a
child's stand-in, run in a process of its own, since children run at once.
The simulation emits a request into the source as an event of its own
("the stand-in for "git" starts"), and the stand-in's end is answered back
by number (`Simulation.answer`). Plain stand-ins answer at once, as before,
and the traces of `programs/` are unchanged: 729, 9 and 27 runs, and the
race lost at run 5.

**The simulations.** `harness/simulation/install/` gains a git stand-in
that serves one repository, `github.com/example/c`, with three tags. It
answers what `Git` runs:
- `ls-remote --tags`;
- a shallow clone at a tag, which writes the files and `.git/HEAD`;
- `rev-parse HEAD`, which reads `.git/HEAD`;
- `status --porcelain`, which lists nothing.

Each clone leaves a mark in `/home/simulation/clones`, so a simulation can
count them. The project now asks for `c` 1.0.0 and up, and `a` asks for
1.1.0 and up. Minimal version selection reads 1.0.0 first and then
chooses 1.1.0, so both are cloned, and the lock records 1.0.0 as
`[[read]]`. My first expectations said one clone; the front end was right.

| simulation | checks | runs at a 20 s budget |
|---|---|---|
| a project's packages resolve and are locked | packages, modules, the lock with `c`'s commit | 610 within 2 departures, then 846 seeds |
| a build that changes nothing leaves the lock alone | the lock's time | 443 within 1, then 498 seeds |
| two resolutions at once write one lock | both, and the lock | 458 within 1, then 505 seeds |
| a hosted package is cloned once | 2 clones after two builds; the cache holds both commits | 457 within 1, then 471 seeds |
| two builds at once leave one checkout | both resolve; the cache holds each commit once, no clone left beside it | 435 within 1, then 490 seeds |

**The race.** Two builds with nothing cached each clone beside the cache
and rename the clone into place (`Git.place`). The second rename is
refused, because the directory is there and not empty. `place` then checks
that the first build's checkout is whole and throws its own clone away.
To check that the search reaches this, `check.sh` builds a copy of the
front end with that recovery removed. The search fails it on its first
run, with node's message:

    ENOTEMPTY: directory not empty, rename '…/.clone-354657288' -> '…/aaaa…'

With the recovery in place, all five simulations pass. No bug was found in
the front end.

**Measured.**
- `check.sh` has 43 checks, all of which pass. It counts the five
  simulations, and the race found against the broken copy, with node's
  message.
- `geng-hs-sim` and `geng-hs` are unchanged at 401 and 423 pass, and
  `docs` at 47 of 47.
- `check.sh`'s first try at the race check passed nothing. It piped
  `geng simulate` into `grep -q` under `pipefail`: `grep` stops at its
  first match, the pipeline then fails, and the check failed although the
  race was found. It now compares the report's line.

The fork is node b6a3bed.

**Left:**
- The backend binary as a task stand-in. It reads the stage the front end
  writes and writes what a build writes, so a stand-in must model it.
- `geng make` from its command line: a simulation's task does not see
  `main`'s arguments.
- A `geng help` page and the website's guide.


## SM21 · Faults (Dgmk66)

§SM5.2 and §SM12 part 2 promised it: a simulated effect may fail where
the real one can, within a budget of faults for each run. This
generalizes puritty's fault injection (puritty `tla.md` TL14) from one
hand-written explorer to any program. Built in compiler 0ff7a37c, node df0e8c6 and
`geng/simulation`.

**Dgmk66 · A fault is a choice of two, within a budget each simulation
sets, and it leaves what the real failure leaves.**
- **The budget.** `Simulation.withFaults n` sets how many faults a run
  of the simulation may have. The default is none. The budget is the
  simulation's own and not a flag, because what a simulation checks
  under a fault is weaker than what it checks without one. TL14 found
  the same: a save that fails can fairly lose the save, but it may not
  lose the one before it.
- **The choice.** While one fault is left, each operation that can fail
  asks the engine's `fault`, which is a choice of two. The second option
  is the fault, so it is a departure. The bounded search therefore tries
  runs with the fewest faults first, and the report's choices replay one.
  When the budget is spent, or was never given, `fault` asks nothing. A
  run's choices are then the same as before this section, which is why
  `geng-hs-sim` and `check.sh`'s counts did not move. A fault shows in
  the events as `a fault: FileSystem.writeFile "…"`.
- **What fails, and how.** Each file system operation fails with node's
  code and message for its call. A read fails with `EIO`, a call that
  takes space with `ENOSPC`, and an open with `EMFILE`. The message has
  node's form: `ENOSPC: no space left on device, write`, which check.sh
  compares with node 22's own failed write to `/dev/full`. Each chunk of
  a file stream may fail, and a child may fail to start (`EAGAIN`).
  Timers, the clock, the console and entropy do not fail.
- **What a fault leaves.** A fault does nothing, except where the real
  failure has already done something:
  - A `writeFile` that fails has emptied the file, and an `appendFile`
    has made it. node opens the file emptied before it writes. Measured
    on node 22 with `prlimit --fsize=1024`: a 4096-byte `writeFile` over
    a file fails with `EFBIG`, and the file holds the first 1024 bytes. A
    real failure can therefore leave a part of the new text. The
    simulation leaves none of it, which a check that the file is whole
    catches the same way. (The system's node 18 answers *ok* for the
    same write and leaves the same 1024 bytes. Geng runs on node 22.)
  - A `close` that fails has still closed the file, since Linux lets go
    of the descriptor whatever close answers. TL14 made the same rule
    for puritty's explorer.

**`harness/simulation/faults`**, seven simulations:

| simulation | result |
|---|---|
| a save in place keeps the last one (one fault) | **fails**, run 3: the second save's write fails, and the file holds `""` |
| a save by rename keeps the last one (one fault) | passes, every path: 6 runs |
| both saves in place land / by rename land (no faults) | pass, 1 run each |
| a failed write says what node's says (one fault) | passes, 2 runs |
| a close that fails has closed the file (one fault) | passes, 5 runs |
| a child that does not start says why (one fault) | passes, 4 runs |

The two fault-free simulations are there because the first version of
the rename save passed without saving anything. It gave `FileSystem.move`
its paths in the wrong order, and its first save failed, so it checked
nothing. **Each partial effect was checked to fail.** With the emptying
removed, the in-place save passes. With the close's release removed,
the close simulation fails: the handle still reads after its close.

### What one fault found in the compiler's front end

`harness/simulation/install` gains a sixth simulation, **a build a fault
broke does not stop the next**, with one fault. A fault in setting up the
project leaves nothing to check. A build that passes must have written
the lock whole. A build that fails must leave nothing that stops the next
build, which has no fault left: that build must resolve and write the
lock the other simulations expect. The git stand-in now answers a clone
it cannot write as git does. It removes the directory and exits 128 with
`fatal: …`, rather than failing the simulation.

**Its first run failed, on run 3.** The fault was in `writeLock`'s
`writeFile` of `geng.lock`, which left the lock empty. The next build
refused it:

    -- PROBLEM WITH geng.lock -------------- /home/simulation/work/project/geng.lock
    I could not use the lock file. The error is:
        at lock-version: no such key

On a real machine, a disk that fills up during a build leaves every later
build failing until the user deletes `geng.lock`. `geng package install`
and `geng package uninstall` write `geng.toml` the same way, so one fault
there empties the user's manifest.

**Fixed: `Terminal.WriteWhole`.** The three writes of a file the user
keeps (the lock, and the manifest in install and in uninstall) now write
a copy beside the file and rename it over the file. The copy is named
`.<file>.<random>.tmp`, so two builds at once do not share one (`two
resolutions at once write one lock` still passes). A copy that cannot be
finished is removed. A copy that cannot be removed is left behind, which
is a leak and not a loss. A link is followed and its target replaced, so
a linked `geng.toml` stays a link. The new copy has the default mode.
`Terminal.Format` already wrote this way (`atomicWrite`).

**After the fix**, at a 120 s budget: 14,822 runs within 2 departures,
then 158,396 seeds, and all pass. The search covers bound 1 completely,
so every placement of the one fault passes. `check.sh` keeps the finding:
it builds a copy of the front end with the lock written in place again,
and the search finds the empty lock on run 3.

**Measured.**
- `check.sh` has 57 checks, all of which pass.
- `geng-hs-sim` and `geng-hs` are unchanged at 401 and 423 pass.
- `resolve` passes 25 of 25, and `docs` 47 of 47.

**Left:**
- Other files written in place, which are all made by the compiler and
  written again by the next run: build outputs and `geng protobuf`'s
  modules. The checkers' `verdicts` and facts files are not among the
  files a user keeps. They hand one run's results to the next inside the
  `geng-semver-*` or ownership temporary directory, which is removed when
  the command ends, and a failed write fails the command
  (`Terminal.Refine.compareVersions`, `Terminal.Own`). Their reports go
  to the paths that `GENG_REFINE_*` names, and each run rewrites them.
- A part of the new text left by a failed write, as a choice of how
  much. An empty file is caught by the same checks.
- Faults on the BEAM, through Concuerror's own process kills, are not
  looked at.

## SM22 · The backend as a stand-in: survey

Surveyed, not built. §SM20 left the backend binary as the next stand-in.
A simulated `geng make` stops where the front end starts it, so a
simulation cannot reach what the front end does after it. That is a large
part of the front end: the refinement and ownership checks, the BEAM and
C backends (`packages/beam-backend`, `packages/c-backend`, run in the
front end), and `erlc`, `escript` and `cc`. §SM21's faults make the
question sharper, since a build that fails halfway is the case where an
empty file stopped every later build.

**How it was measured.** `harness/simulation/record-backend.py` stands
in for the backend binary (`GENG_BIN`). It passes everything on to the
real binary and records each run: its `GENG_*` environment, standard
input, output, exit status, and a copy of the stage directories it was
given. It was run on three programs: §SM3's counter as a JavaScript
application, the same on the BEAM, and `corpus/refine/aliases`, which the
checker refuses. My first recorder, a shell `tee`, hung on all three. The
front end never closes the backend's input, so `tee` waited for an end of
input that never came. The recorder has to end when the backend ends.

**What the backend is given and does, measured:**
- **Every build is a held run** (§RF37, D876), on every target. Its
  environment has `GENG_REFINE_HOLD=1` and `GENG_REFINE_STAGE`, a
  temporary directory; a BEAM build adds `GENG_STAGE_WRITE`
  (`passed:app.otp/geng-build/stage`). The backend writes the stage, then
  `\0geng-refine-staged\0` on its output, and waits for `go` or `stop` on
  its input. The front end reads the stage, checks it on a worker, and
  answers. After `go` the backend builds. After `stop` it exits 0, and
  the front end reports the refusal and exits 1 (the `aliases` case).
- **The command** is one JSON line on its input, 1,192,671 bytes for the
  counter. It carries every module's source, `core`'s included.
- **The stage** is 57 Core files and 1,070,366 bytes for the counter
  (58 for `aliases`). The BEAM stage that `GENG_STAGE_WRITE` names is
  another 56 files and 1,563,008 bytes.
- **Paths.** The stage names one absolute path:
  `ownership/manifest` names the user's cache directory for ownership
  records. Nothing else in the stage, or in the JavaScript output, names
  where it was made. A recording can therefore be replayed elsewhere,
  with that one line rewritten.
- **What it writes in the project:** `out.js` and `.geng/<version>/`'s
  `d.dat`, `Main.greni` and `Main.grenc` for JavaScript. A BEAM build
  leaves 62 files: those, `app.otp`'s Erlang sources, the `.beam` files
  from `erlc` and the `app` escript.

**What a simulation of it needs.** Each of these is new:
1. **A stand-in that talks.** The held run writes a line, waits for an
   answer, and goes on. A stand-in today is given all its input once
   the input is closed (§SM18, §SM20), and the front end never closes
   the backend's input. So a simulated build would stall. The stand-in
   needs its input and output as streams, read and written as it runs.
2. **The environment.** A stand-in is not given the child's environment
   (`Started` has the arguments, input and directory), and the backend
   is told almost everything through it: hold, the stage, the BEAM stage.
3. **Real Core.** The checker and the BEAM and C backends read the stage
   as Core. A stand-in cannot write it unless it is the backend, which is
   Haskell. The faithful source is a recording of the real binary: the
   stage it wrote, its output and the files it wrote, each written by the
   stand-in at the same moment the real binary wrote it. A recording is
   of one project and command. When the backend changes, the recording is
   made again; check.sh can check that it still matches.
4. **A recording in the simulated file system.** A run's file system
   starts empty (§SM15). A recording is about 1 MB of stage and output for
   the smallest program, so writing it from Geng code, as `setUp` writes
   the project (§SM19), does not fit. The simulated file system would need
   to start with a host directory's files, read once before the runs.
   Runs still repeat while that directory does not change.
5. **The worker.** The checker, the ownership check and both backends
   run on `Terminal.BackendWorker`'s thread, which is the program started
   again with a request, and a simulation refuses to start one (§SM19).
   `main` dispatches the request to `serveBackend`. Under simulation, a
   process `main` starts could serve the same requests from a source
   instead, as `Simulation` serves task stand-ins (§SM20), and answer
   them there. The worker exists for its 1 GiB stack (D645). A simulated
   run would have node's default stack, so the runner would start node
   with a larger `--stack-size`.
6. **The toolchain.** `erlc` and `escript` for the BEAM (one `spawn` each,
   `Terminal.Beam`), and `cc`, `pkg-config` and `llvm-profdata` for
   native, are plain stand-ins that write their outputs.

**What it would reach.** The held protocol's ordering: the stage line,
the answer, and the end of the child, against the checker on a worker.
The checker refusing, the binary stopping, and the stage directory
removed, under faults. The BEAM build's stage, its Erlang, `erlc`'s
outputs and the escript, with a fault at any of their writes. And
`Terminal.Beam.abandon` and `forgetProgram`, the recovery code nothing
simulated has run.

### Questions for Gilbert

1. **Recordings of the real backend.** A stand-in replays what the real
   binary wrote for one project and command (part 3). The other choice is
   to stop simulation at the backend. I recommend recordings. The bytes
   are the real ones, and check.sh would make a recording again and
   compare, so a stale recording fails.
2. **A simulated file system that starts with a host directory's files**
   (part 4), as `Simulation.withFiles hostDirectory simulatedDirectory`.
   This would be useful past the backend too: a real project as a
   simulation's input, instead of its files written out in Geng. I
   recommend it.
3. **Stand-ins that talk** (parts 1 and 2), as a third kind beside
   `program` and `programTask`, given the arguments, the environment, the
   directory, and the child's input and output as streams. I recommend it.
4. **The front end serving its worker's requests in its own process
   when it is simulated** (part 5). This is a change to `main` that only
   a simulation build takes, with a larger stack for the runner's node. I
   recommend it.

## SM23 · `geng make` with a recorded backend (Dgmk67)

**Dgmk67.** Gilbert answered §SM22's four questions yes: recordings of the
real backend, a simulated file system seeded from the host, stand-ins that
talk, and the worker's requests served in-process under simulation. All four
are built, and `geng make`, from its command line to its end, runs under
`geng simulate`.

**Stand-ins that talk.** `Simulation.programTalking name answer` is a third
kind of stand-in. `answer` is a task given a `Talking`: the arguments, the
directory, the environment, and the child's input and output as streams.
- **It runs from the moment the child starts.** It reads what the program
  writes to the child as the program writes it. What it writes comes out on
  the child's pipes at once, or on the program's own output for an
  `Integrated` child.
- **Under `ChildProcess.run`, with no streams,** its input is closed and
  empty, and what it wrote is the run's output, before its `Ran`'s.
- **Every stand-in is given the child's environment.** That is the program's
  own, with the variables given, or only those, as node's `env` is
  (`Inherit`, `MergeWith`, `Replace`). A task's `Started` has it too.
- **The process environment now lives in the engine,** so that node's
  `Node` and `ChildProcess` read one: `_GengSim.environment()`.
- `harness/simulation/programs` has the backend's held exchange in small, a
  simulation of its own. The stand-in says `HOME`, says `staged`, and waits
  for `go` or `stop` on an input nobody closes. Told `go`, told `stop`, with
  its environment replaced, and under `run`, it answers as it should, on
  every run within 3 departures (2,730) and then 3,996 seeds. With the answer
  ignored, the search finds it at run 1.

**A host's files.** `Simulation.withFiles host simulated` starts a run's file
system with a host directory's files in a simulated one.
- **Read once, copied each run.** The host tree is read once in the runner's
  process, the first time a run asks. Each run gets a copy of its own, since
  the simulated file system changes bytes in place.
- **What is copied:** files, directories and links, with their permissions.
  Their times are the run's start. A host directory that is itself a link is
  followed.
- `harness/simulation/seeded` checks the files, a directory, a link, the
  listing, and a write that the next run must not see: 2 runs, every path.
  A host directory that is not there fails the simulation with node's
  `ENOENT`.

**A stand-in's own data is not the simulated world's.** The survey put the
recording in the simulated file system (§SM22 part 4). Faults showed why not.
Under `withFaults`, the stand-in's reads of its own recording would fail too,
and a stand-in that fails fails the simulation as the simulation's mistake
(§SM20). The real backend reads no recording, so such a fault stands for
nothing real. `Simulation.hostFiles directory` therefore reads every file
under a host directory outside the simulated world, once per process, and no
fault reaches it. `withFiles` is for what the program under test reads: here
the project and `core`.

**Two more for simulations.**
- `Simulation.withEnvironment` adds variables to the simulated process's
  environment: here `GENG_BIN` and `GENG_STD`.
- `Simulation.noMoreFaults` ends a run's faults part way, so that what a
  fault broke can be checked against what comes after.

**The worker, in-process.** `Terminal.BackendWorker.serveInProcess serve`
serves every request `call` makes on the program's own thread, each in a
process of its own, by the function a worker runs. In a real build it does
nothing. `main` gives it `serveBackend` before it reads its environment.
- **Under simulation,** `BackendWorker.run` emits the request to that
  server as an event and answers when the server does.
- **A simulation that never gave the function** still fails the request
  with why, as before.
- **The stack.** The worker exists for its 1 GiB stack (D645). §SM22
  proposed starting the runner's node with `--stack-size`. A main thread's
  stack cannot grow past what the operating system gave it, so
  `geng_simulate.js` now runs every run on a worker thread of its own, with
  a 1 GiB stack, and its main thread only starts that worker and takes its
  status.
- **What the front end exposes:** `start` and `serveBackend`, so that a
  simulation can run `geng make` from its command line.

**The recordings.** `harness/simulation/backend/record.sh PROJECT OUT` builds
a copy of a project with `geng make Main --output=out.js` through
`record-backend.py` (§SM22), with a cache of its own (`XDG_CACHE_HOME`). It
writes what the stand-in replays:
- the command, and the answer after the stage line;
- the output before and after that line, the errors and the exit status;
- the stage, and the files it wrote in the project (the recorder now copies
  those).

Paths become placeholders: `@PROJECT@`, `@CORE@`, `@CACHE@`, `@STAGE@`. So
does the backend's build hash (`@BACKEND@`), in its cache directory's name
and in the project's `.geng/<build>/`. That hash changes with every build of
the backend, while a change in what it builds changes the stage itself. The
first check.sh run after a backend rebuild found exactly that, with the hash
still in the recording. `.gitignore` ignores `.geng/`, and lets the
recordings' copies through.

Two recordings are committed:
- `hello`, a build;
- `refused`, a call to a refined function the checker refuses, told `stop`.

They come to about 250 files and 6.8 MB on disk. That is 70 distinct files,
1.0 MB compressed, since both stages are mostly `core`'s Core, and the
ownership stage repeats the refinement one. Recording twice gives the same
bytes.

**The stand-in** (`harness/simulation/backend/src/Recorded.geng`) is a stand-in
that talks. Its steps:
1. **The command.** It reads the command, puts the simulation's paths back
   as placeholders, and fails the simulation unless it is the recorded one,
   naming the first character where they part. A recording older than what
   the front end sends would otherwise pass a build nothing checked.
2. **The stage.** Held, it writes the stage where `GENG_REFINE_STAGE` says,
   the placeholders put back in each file that is text. Then it writes its
   output up to the stage line.
3. **The answer.** It reads the answer, which must be the recorded one,
   since what it replays next followed that answer.
4. **The end.** Told `go`, it writes the project's files, the rest of its
   output and its errors, and ends with the recorded status. Told `stop`, it
   ends.

A write that fails under a fault ends it with status 1, with the failure on
its errors. That is a model: what the real binary does on `ENOSPC` is not
recorded.

**The simulations** (`harness/simulation/backend/src/Simulations.geng`) run
`FrontEnd.start` with `make Main --output=out.js` in `/home/simulation/work`.
The project is seeded from `projects/<name>`, `core` from the host's at
`/geng/std/core`, and the backend from an empty `/geng/bin/geng` for the
front end to find:

| simulation | checks | measured |
|---|---|---|
| geng make builds a program | status 0, `out.js` says hello, `geng.lock` written, the stage directory gone | passes |
| geng make refuses a call it cannot show | status 1, no `out.js`, the stage gone; the `stop` is the checker's, run in-process on the recording's stage, since a `go` would not be the recorded answer | passes |

**Measured.**
- **A run costs what the real build does:** about 3.5 s, against 3.7 s of
  wall time for the real `geng make` of `hello`. The refinement and
  ownership checks run in the run, and only the backend's own work is
  replayed. A 60 s budget gives 9 runs a simulation.
- **A run of `hello` has about 1,400 events,** most of them the front end
  reading `core`'s sources, whose completions are choices.
- **check.sh** records both again and compares, runs both simulations, and
  builds a changed `hello`, which the stand-in refuses as not the recorded
  command ("the command is not the one recorded, from character 541").
  check.sh has 65 checks (57 before), all passing. The fork is compiler
  c29e6697 and node 751a20b.
- **Under one fault, measured once, not in check.sh.** "A build a fault
  broke does not stop the next" builds `hello` with `withFaults 1`, then
  calls `noMoreFaults` and builds again, which must end 0. In 1,800 s it
  passed: 116 runs into the bound of one departure, then 233 seeds. That is
  not every fault. Each of the build's file operations is a place one can
  fall, and the depth-first search moves the last choice first, so its 116
  runs put the fault late in the first build: the stand-in's writes,
  `out.js`, the cleanup. A seed's fault, a coin at each operation, lands
  early. The middle of the build is not reached at 3.5 s a run. A faster
  run (a smaller `core`, or reads that are not choices) would reach it. The
  simulation stays in `Simulations.geng` for a longer budget.

**Left.**
- **The BEAM and C builds** (built in §SM24).
- **A recording is of one project and one command.** Another project is a
  new recording, made with `record.sh`.

## SM24 · BEAM and native builds, and the last good build

§SM23 left the BEAM and native builds. Both are now simulated from `geng make`
to their end, with their toolchains as recorded stand-ins.

**What they run, measured** (`strace` over a real build of `hello` for each
target):
- **A BEAM build.** The backend writes the BEAM stage into the project
  (`GENG_STAGE_WRITE`). The front end's BEAM backend, in-process now, writes
  `app.otp`'s Erlang. Then `erlc` compiles twenty modules into `app.otp/ebin`,
  some of them `core`'s `src/Ext/*.erl` by absolute path. Then come three
  `escript`s: `geng_check` asks whether every extern's function is exported,
  `geng_appfile` writes the `.app` file, and `geng_escript` packs the `app`
  escript.
- **A native build.** The backend writes its stage, the front end's C
  backend writes `program.c`, and `clang` runs twice, once for the collector
  and once for the program. The build directory is removed afterwards.

**Recording them.** `record-backend.py` now records any program: run as
`record-erlc`, `record-escript` or `record-cc`, links to it, it runs the
program `REAL_ERLC`, `REAL_ESCRIPT` or `REAL_CC` names, and writes the
arguments too. `record.sh PROJECT OUT [OUTPUT]` sets `GENG_ERLC`,
`GENG_ESCRIPT` and `GENG_CC` to the links, so each tool run lands in
`tools/<n>/`: which program, its arguments, the files it wrote, its output,
errors and status.

Two things kept a recording from repeating, both fixed in `record.sh`:
- **The escript.** It is a header and a zip archive, whose entries carry the
  time they were packed. They are written again with a fixed time.
- **The compiled `.beam` files** carry their source path in their compile
  information. Inside the zip that is compressed, so the placeholders did
  not reach it. They are now applied to each entry too.

With both, every recording repeats byte for byte, but for one file:

**`erlc` is not deterministic on `geng_rt.erl`.** The first check.sh run
found `hello-beam`'s `geng_rt.beam` different from the recording. The
Erlang the front end writes was the same in four builds (one MD5). `erlc`,
run on that one file in one directory, gave one of two binaries:
- 6 of 20 compiles differed;
- with `+deterministic`, 2 of 20;
- the other nine modules of the build compiled the same in 6 of 6.

The `Code` chunk differs by a few bytes, and so the `FunT` chunk and the
module's MD5 follow. That is erlang/otp#11748 ("type annotation of a
register depends on atom creation order"), closed 2026-10-03; this machine's
Erlang is OTP 27.3.4. It is Erlang's, and nothing in Geng to fix. So
check.sh compares a BEAM recording's `.beam` files by name rather than by
content. It does the same for the escript that holds them, and for the `.app`
file and its `.app.src`, whose `geng_build` is an MD5 over the modules'
`beam_lib:md5`. Every
other file is compared byte for byte. The stand-in replays the recorded bytes either way.

**When the backend writes into the project.** The backend writes the
project's `.geng/<build>/` before its stage line, and a build's outputs after
`go`. The recorder now takes a second snapshot when the stage line passes,
before the front end hears it. What was written by then goes to
`written-held/`, and what was written after goes to `written/`. The stand-in
writes the first with the stage and the second after `go`, so a refused build
leaves what the real one leaves.

**The stand-ins.**
- **`Recorded.tools`** gives `erlc`, `escript` and `clang`. Each replays the
  recorded run of its program whose arguments, with the paths as
  placeholders, are the ones given, and fails the simulation when nothing
  recorded matches. A changed `-o` in the recording fails at run 1 with
  "nothing recorded runs erlc -o app.otp/ebin …".
- **Several recordings.** A simulation may give the stand-ins several
  recordings. The backend replays the one whose command matches, and each tool
  replays the matching run in any of them, so that one simulation can run
  two different builds.

**The simulations**, added to §SM23's:

| simulation | checks | measured |
|---|---|---|
| geng make builds a BEAM program | status 0, the `app` escript, `Main`'s Erlang as the front end wrote it, `app.app`, the stage gone | passes, about 4 s a run |
| a refused BEAM build keeps the last good one | a good build, then the source changed to a refused call and built again: status 1, the escript byte for byte the good build's, `app.app` still there (`m2-interop.md` §EI18) | passes; with `Terminal.Beam.abandon` changed to remove the escript as well, it fails at run 1 with `ENOENT … open '/home/simulation/work/app'` |
| geng make builds a native program | status 0, the program written, the build directory removed, the stage gone | passes |

**Measured.**
- **The recordings.** There are now five: `hello`, `refused`, `hello-beam`,
  `refused-beam` and `hello-native`. They come to 773 files and 21 MB on
  disk: 177 distinct files, 3.5 MB compressed. The native program and the
  stages are most of it.
- **check.sh** records all five again and compares, and runs all five
  `geng make` simulations: 71 checks (65 before), all passing.


## SM25 · `geng help simulation` and the website's guide

Built 2026-12-10 on gmktec7.

**The help page.** `help/simulation.md` in the fork is a `geng help` topic,
listed after `testing`. It has five parts:
- a first simulation, a lost update, with the report `geng simulate` prints;
- how the search works, and the flags;
- what is simulated;
- the four kinds of stand-in;
- faults, seeded files and the environment.

Its example is a whole program. Two tasks each read a count from a file,
add one and write it back, and the search finds the lost update at run 1,
0 departures. With `Task.sequence` in place of `Task.concurrent` the run
passes on every path, 1 run.

**The website's guide.** `content/docs/simulation.md` in
`geng-language.github.io` follows the Explore guide, at weight 56, with the
same example. It says how to add the package, how the search works, what the
world is made of, stand-ins, faults (and the `geng.lock` bug that one fault
found, §SM21), and the simulated compiler (§SM23, §SM24). The home page,
the Explore guide and the tooling reference called `geng simulate` "coming
soon", or did not list it; all three now link to the guide. `devbox run
check` passes: 26 pages, no orphan.

**What holds them.**
- **The docs gate** compiles the page's `geng` blocks (`GATED_PAGES`), each
  with the simulation package (`PAGE_PACKAGES`), and `help-list` and
  `help-missing` were recorded again with the new topic's line: 47 of 47.
- **check.sh** runs the page's first example and holds its report to the
  page's printed one, line for line. It then runs the replay that report
  gives, which must fail the same way.

**A recording no longer changes with the front end.** Building the front end
with the new page made all five recordings stale. The ownership records'
keys fold in the fingerprint of the checker, which is the front end's own
script (`GENG_OWN_CHECKER`, `Generate/Owing.hs`). Every key in
`stage/ownership/manifest` moved by the 14 bytes of `'simulation', `.
Every module has its own key, so no placeholder can stand for it.
`record-backend.py` now tells the real backend of a fixed file,
`harness/simulation/recorded-checker`, in its place. The front end finds the
records wherever the manifest says, so a build reads them as before.
Recording `hello` twice gives the same bytes.

**`app.app.src` too.** The new recording's `geng_rt.beam` was the other of
`erlc`'s two binaries (§SM24). `app.app.src` changed with it, since it
carries the same `geng_build` hash as `app.app`. check.sh now compares it by
name as well.

**Measured.** check.sh 73 of 73 (71 before).


## SM26 · The track finished, and what would reopen it

Gilbert agreed on 2026-12-10 that the track is finished. Every piece of
§SM12's plan is built:
- **The simulator:** the clock, files, child processes and streams
  (§SM13–§SM18).
- **The search:** every order within a bound, then seeds, with exact
  replay (§SM11, §SM14).
- **Faults** (§SM21): one fault found the empty `geng.lock`.
- **A real program:** the compiler, from `geng make` to a JavaScript, BEAM
  or native program (§SM19–§SM24).
- **The guides:** `geng help simulation` and the website's (§SM25).
- **On the BEAM:** Concuerror, measured on the Saloon (§SM8), and the TLA+
  model of its server (`m4-model-check.md` §MK21).

What is left is each waiting on a program that needs it. Each is
reopened when:

| left | reopen when |
|---|---|
| Partial-order reduction (§SM11) | a real program's search is held back by orders that commute. One fault over a whole `geng make` reached only the build's early and late parts in 1,800 s, but at about 3.5 s a run, the cost there is the run, not repeated orders. |
| HTTP servers and clients | a node program in Geng serves or fetches over HTTP. The compiler's one use, the backend's download, does not run under simulation, since the backend is a stand-in. This is the likeliest to be needed, and the largest: a request, its connection and its body are each events, and a server needs a stand-in for its clients. **Listening is simulated since §SM27**; requests and clients are still left. |
| File watching | a program has a watch mode. None does. **Simulated since §SM27**, for `geng package preview`'s. |
| File ownership and mode | a program's correctness depends on them. No program uses them. |
| A failed write leaving part of the new text (§SM21) | a reader checks less than "the file is whole". An empty file, which is simulated, is caught by the same checks. |
| Faults on the BEAM through Concuerror's process kills (§SM21) | a BEAM program's crash handling needs checking past what a TLA+ model of it says. |
| A recording is one project and one command (§SM23) | not a gap: a new case is a `record.sh` run. |

## SM27 · Watching and listening, for `geng package preview` (2026-12-18, on nene)

`geng package preview` (`geng-doc.md` §DC26, Dnene177) put both of
§SM26's "reopen when" conditions in the front end at once: it watches a
package's files and serves its pages over HTTP. Neither had a simulation,
so `geng make --simulate` refused the front end ("EXTERN HAS NO
SIMULATION": `FileSystem.watchExtern` and four `HttpServer` externs), and
the simulation gate failed the 6 checks that build it (§SM19, §SM23,
§SM24) from that commit on.

**Watching** (`std/node/src/Ext/Sim/FileSystem.js`) reports what the
simulated file system's own operations change, as node's watch reports the
disk's:
- a name made, removed or renamed is a `rename`, and a file's bytes, mode
  or times changed a `change`; a new file written is both, as on Linux;
- the name is relative to the watched directory, any depth down for
  `watchRecursive` and only its own entries for `watch`; a watched file
  reports its own name;
- each report is an event of the engine's, so when it arrives against the
  program's other work is a choice the search takes;
- a missing path fails with node's `ENOENT ... watch`, a recursive watch of
  a file with `ENOTDIR ... scandir` as the Linux walk does, and a fault
  with Linux's `ENOSPC` "System limit for number of file watchers reached";
- writes through a handle or a stream report under the path they were
  opened with.

A run with no watch has no extra event, so no other simulation's search
moves. Left out: a directory removed whole is one report, its own name,
where Linux reports each name under it too.

**Listening** (`std/node/src/Ext/Sim/HttpServer.js`): a simulation has no
network and no client, so a server listens and is never asked anything.
A second server on an address one already listens on in the run fails as
node's does, `EADDRINUSE` with node's message, and a fault refuses a
listen the same way, as a port another program holds would. Port 0 is
given the next ephemeral port from 32768. Requests, and a stand-in for the
clients that make them, are still §SM26's.

**Checked.**
- `corpus/accept/node-filesystem-watch`, whose expected output is what
  node's own watch delivers, passes on `run.py`'s `geng-hs-sim`: a write, a
  subdirectory, a file replaced twice by renaming and then written, a
  directory made after the watch began, nothing after unwatch, two
  watchers into one source, and a missing path. It was a skip there, and
  is the one case that moved: 405 pass and 78 skip, from 404 and 79.
- `harness/simulation/serve`, a new `check.sh` check: a first server
  listens, and a second on its address prints `EADDRINUSE | listen
  EADDRINUSE: address already in use 127.0.0.1:8000`, the wording node
  gives for real.
- The front end builds with `--simulate` again, and the 6 checks pass.

## SM28 · The compiler itself, with no recorded backend (2026-12-26, on nene)

Dnene228 (`m4-self-host.md` §SH73). The recorded backend stood in for the
Haskell binary. The front end is in Geng now, so `geng make` under simulation
is the compiler whole: it parses, checks and compiles the project and `core`
in the simulated file system, from its command line to its program.

- **What went:** the stand-in for the binary, the three recordings that were
  only its, its parts of the other two, and `record-backend.py`.
- **What stays:** `erlc`, `escript` and `clang`, which are not ours. Each run
  replays the recorded run with the same arguments (`Recorded.tools`).
  `record-tool.py` records them and `record.sh PROJECT OUT` makes a recording,
  through the front end. `check.sh` still records both again and compares.
  The recordings are 1.1 MB, where they were 17 MB.
- **The simulations are the same six.** `check.sh` now compiles them once and
  runs them all, "a build a fault broke does not stop the next" among them,
  which it had left out. A run of `clang` with an argument nobody recorded
  fails, as a stale command did.

**What it found on its first run.** With no `GENG_BIN`, every build ended at
"Compiler backend not found": the command line looked for the binary before
anything else, though nothing would start it. It does not look any more. And
"geng make refuses a call it cannot show" passed through that, since it asked
only for exit status 1. It now corrects the call and builds again, which has to
succeed.

A run costs more than a replay did, since each compiles `core` from nothing.
The search gets through fewer orders in its 20 s: a fault late in a build is
reached by a longer `--budget`, not by this gate.
