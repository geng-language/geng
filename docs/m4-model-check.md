# M4 · Checking state machines in every order: a survey

Status: **surveyed 2026-12-03; steps 1–4 built (§MK9–§MK12);
eventually-properties and symbolic checking surveyed 2026-12-04 (§MK13–§MK15),
and §MK15's recommendations built the same day (§MK16); puritty's pause
checked as a loop on a key made of the state (§MK17, §MK18, Dnene91); tools
for writing and keeping TLA+ models surveyed 2026-12-09 (§MK19), its first three
recommendations built and a machine report tried on LLMs the same day (§MK20,
Dgmk59); the Saloon's server modelled in TLA+, three faults found and fixed
(§MK21).** The register's item "A
model checker for pure state machines" (`open-items.md`), after puritty's
explorer (puritty `docs/tmux-checks.md` TK10) and its TLA+ trial (puritty
`docs/tla.md`). Section numbers are §MK*n*.

The question, Gilbert's of 2026-12-03 as it came down: should Geng check
state machines itself, and how? The trial's answer was "run the real step
function, as the explorer does, and add what TLA+ showed was worth having:
eventually-properties and a step that fails between any two effects". This
survey measures that answer, and one of its two halves does not survive
(§MK5).

---

## MK1 · What exists

**The explorer** (puritty `app/tests/src/Explorer.geng`, 1,432 lines, and
`FakeTmux.geng`, 2,493): a breadth-first search over the orders of four
kinds of choice (tmux runs a line, puritty reads, a world event, a user
action), the real `TmuxMode` on puritty's side and a model of each tmux
era on the other. It keeps a set of states seen, by a key projected from
the node, prunes orders that cannot differ (TK10.7), and reports the
shortest path to a broken invariant. It found three faults when built
(TK10.4), two of 2.7's later (TV10), and none in TK17's scenarios.

**The TLA+ model** of the restore files (puritty `harness/tla/Restore.tla`,
520 lines; TLC 2.19): three faults, one confirmed on the real program, and
one fault it could not see because the spec and the code differed (TL5).

**Measured here** (puritty at `cb386f8`, node, this machine): the explorer
holds 24 scenarios on 3 eras' rules, 72 runs, **13,314 states**, and its
test takes **236 s** of the app suite's 332 s on node (`harness/units.py`'s
`app node`): 71% of it.

## MK2 · Where the explorer's time goes

`explore` cannot keep a node and step it twice: `TmuxMode.State` is taken,
written in place (§MK3), so each node is rebuilt by replaying its choices
from the start (`replay`). Counted with a scratch build of the explorer that
adds up, for every replay, the choices replayed, the steps run, and the
steps of the scenario's settling (attaching and reading every answer before
the exploring starts, `begin` with `settled`):

| | steps | share |
|---|---|---|
| settling, once a replay | 1,373,222 | 67.4% |
| the choices before the new one, replayed | 560,993 | 27.5% |
| the new choice, and the run to the end when none is left | 102,785 | 5.0% |
| **all** | **2,037,000** | 20,025 replays, 101.7 steps each |

Settling takes 68 to 86 steps in the scenarios that settle (49 of 72).
**95% of the explorer's steps redo work a search that could keep a node
would do once.** If keeping a node cost nothing, the 236 s would be about
12 s; what it does cost is the copy of §MK3, not measured yet.

## MK3 · Why a node cannot be kept

A node holds `TmuxMode.State`, whose `panes : Builder Vt.Term` and
`canvas : Vt.Term` are written in place, and a `Vt.Term` holds two
screens, the scrollback's pages, a style cache and tab stops, each a
`Builder` or holding them. Stepping a node consumes it (`taken`). To step
it twice is to copy it first, deeply.

`Array.Builder.copy` (D931) copies one level, and is refused on a builder
of builders, since its rows would be shared (`m4-own-questions.md`). So
there is no deep copy to call. Three ways to have one:

- **A. `Builder.copyWith : (a -> a) -> Builder a -> Builder a`** in `core`,
  each element copied by the function given (read, not taken), and a
  hand-written `copy` for each owned type: `Vt.Term` and what it holds
  (`Vt.Screen`, `Vt.Pages`, the style cache, the tabs), then
  `TmuxMode.State`. The ownership checker holds each one: a copy that
  shared a row would be refused like `Builder.copy`'s.
- **B. A copy the compiler derives** for any type whose owned parts are
  builders, the same walk as A written once. Worth it only past a few
  types.
- **C. Keep only the settled node**, copied once a scenario: removes the
  settling's 67%, still needs A or B, and leaves the 28%.

How much a copy costs against a step is the number that decides it: a
terminal of 80 × 24 with a small scrollback, as the scenarios have, is
some kilobytes, and a step reads a few lines and writes a few cells.
Measured with A's first copy, before anything else (§MK8 step 1).

## MK4 · Would a library be used twice?

The explorer's search (the frontier, the seen keys, the shortest trace,
the pruning hook) is about 200 of its lines; the rest is the tmux model and
the scenarios. A package is worth having when a second machine needs the
search. puritty's candidates, by what they are now:

| machine | shape now | explorable as it is |
|---|---|---|
| `TmuxMode` | `event -> State -> { state, commands }` | yes (the explorer) |
| `Ssh.Transfer` | a pure state machine over `Ssh.Sftp` (`sftp.md`) | yes |
| `Saving` | pure: what to save and when | yes, but one process |
| `Restore` | Task chains over `Os.File`, in several processes | no (§MK6) |
| `SettingsFile`, `RecentFile` | Task chains with a file lock | no (§MK6) |

So a second user exists (`Ssh.Transfer`, whose stream breaking at any
point the code review's ST24 found by reading), and the cross-process
ones, which most need it, are not step functions.

## MK5 · Eventually-properties: the first answer does not hold

The trial counted TLC's `EventuallyAllRestored` as what TLA+ had and the
explorer lacks. In that model every behavior ends: the waits block rather
than poll, time passes a bounded number of times, and the scenario's
windows end once. In a graph with no cycle, "eventually P" is "P in every
end state" plus "nothing stops before the end", which is what the
explorer's "nothing owed when all is said" already checks at each end
(TK10.3). Every one of the explorer's scenarios ends too: their events and
actions are used up. So far neither has needed more.

Eventually-properties need cycles: a retry that polls (`Restore.ending`'s
20 ms tries, `SettingsFile.lockWithin`'s), a timer that fires for ever
(the status poll), a reconnect loop. There, "the lock is taken eventually"
fails only on a cycle in which it never is, and only under fairness (a
process that keeps getting turns). Checking that needs the edges between
states, not only the set seen, and a search for such cycles; at 13,314
states both are small. **Leaning: build it when a scenario with a loop is
written, not before.** (2026-12-04: `Restore`'s wait is one; §MK13.)

## MK6 · A step that fails between any two effects

For a step function, an effect is a value it returns (`commands`), and a
failure between two is an event the explorer already has: TK13's client
killed and connection dropped. That half is there.

For Task chains (`Restore`, `SettingsFile`), the effects happen inside the
chain, and a test cannot stop a chain between two of them: a `Task` is
opaque, run by the runtime, and `Os.File`'s calls go to the platform. Two
ways to explore such code in every order:

- **D. A simulation runtime**: `os`'s externs answered by a simulated
  file system, and the scheduler's choice of which ready process runs
  next taken from the checker, a kill being a process dropped. This is
  FoundationDB's simulation, and Loom and Shuttle in Rust. It checks the
  real code, Task chains included, and it is a runtime mode of its own:
  the native scheduler (`concurrency-native.md`) and every `os` extern.
- **E. The protocol written as a step function** with a thin Task driver,
  as `TmuxMode` is: `Restore`'s 398 lines as `event -> State -> { state,
  effects }`, where an effect is "open this", "lock that", and the answer
  comes back as the next event. Then the explorer runs the real decisions,
  a kill is an event, and only the driver (each effect to its `Os.File`
  call) is unchecked.

TL5's fault was in the driver's ground: a file name the listing matched.
E would not have caught it either, unless the step function did the
listing's matching itself, which is where it belongs. **Leaning: E for
puritty's three cross-process modules, when each next changes; D only if
the collaboration server on the BEAM (D1066) brings many such protocols.**

## MK7 · Left out

- **TLA+ from Core.** A spec generated from the code is as big as the code
  and explodes; the abstraction TLC needs is written by hand either way.
  The trial's spec stays where it is useful: a design checked before code.
- **Symbolic checking** (the register's "later"): Core to SAT or SMT,
  every path at once, on the solver `packages/sat` and the refinement
  checker share. Nothing here needs it yet; the explorer's state counts
  are small. Surveyed in §MK14.

## MK8 · Questions, leanings and steps

1. **How is a node kept?** Leaning: A, measured first. `Builder.copyWith`
   in `core`; a `copy` for `Vt.Term` and what it holds; time one against a
   step on a scenario's settled terminal.
2. **Is the search a package?** Leaning: yes, once the copy makes it
   cheap, with `Ssh.Transfer` as its second user; the tmux model stays
   puritty's.
3. **Eventually-properties?** Leaning: not until a scenario with a loop
   (§MK5).
4. **Task-chained protocols?** Leaning: E, module by module; D left to the
   server work.

Steps, in order: (1) the copy prototype and its number; (2) if it is
small, the explorer keeps nodes (expected: 236 s down toward the 5% of
§MK2 plus the copies); (3) the search as a package, the explorer and an
`Ssh.Transfer` explorer on it; (4) `Restore` as a step machine, explored
with kills, and the TLA+ model kept as its design.

## MK9 · Built: a deep copy of `Vt.Term`, and an explorer that keeps nodes

Steps 1 and 2 of §MK8. Choice A, without `copyWith`: each owned type
copies its own builders by hand, so no `core` function copies a builder of
builders.

- **`Vt.copy`** (puritty `vt/src/Vt.geng`): both screens' cells, the
  scrollback's pages (`Vt.Pages.copyBack`, each page's rows), the style
  cache, the tab stops and the string being read. `TmuxMode.copy`: every
  pane's `Vt.copy`, and the canvas's. The ownership checker holds both: a
  copy that shared a builder is refused.
- **A test that they are written apart:** `vt/tests` "a copy is written
  apart": a terminal with scrollback, the other screen shown and left and
  an OSC half read is copied, and the copy written into everywhere (the
  title finished, the other screen, 30 more rows, `ESC[3J`); the first
  is as it was. 253 tests.
- **The explorer keeps nodes** (`app/tests/src/Explorer.geng`): each
  node is stepped each way open from it on a copy, and `replay` is gone.

**What a copy costs.** The first copy, with `Builder.copy` as it was (a
`get` and a `pushLast` an element), made the explorer 83.5 s; a
profile put `Vt.copy` at 44% of it, `tr_new` 15% more and the collector
18%. A screen's ring is its rows and a scrollback page of 1,024 rows of 81
cells, so a copy moves tens of thousands of cells to step a few. `copy`
now slices the array whole (`stdlib-refinements.md` §SR13), and:

| the app suite on node | before (replays) | after (keeps nodes) |
|---|---|---|
| the explorer's search | 236 s | 25.7 s |
| the whole suite, wall | 254 s | 52.7 s, 906 tests |

The search is a top-level value, evaluated when the suite loads, so a run
of any one test pays it: 25.7 s, measured with only `Chord`'s tests
chosen. The whole suite's 52.7 s holds §MK12's 6.4 s too.

The 72 scenarios count the same states as the replaying explorer did,
13,314 in all, each one's the same, and none breaks a rule.

## MK10 · Built: the search as a package, `Geng.Explore`

Step 3. `packages/explore` (`github.com/geng-language/explore` 0.1.0, no
dependencies) exposes `breadthFirst : Machine node choice -> Stepped node
-> Found`, where a machine is `split`, `open`, `step`, `key`, `ended`,
`steps` and a `limit`. Breadth first, so the first rule broken comes with
the fewest steps to it; a node is counted when its key is new; a node
`ended` is checked and not stepped; passing the limit is reported as
broken, so that a test cannot pass on a search that did not end.

**`split`, not `copy`, because of the ownership checker.** The obvious
search lends a node to `copy` once for each choice and hands it on to
itself. With `node` a type parameter, the checker reports that as keeping
`node` twice (`G n`), so a node holding builders is refused. Probes, each
a small function over `(n -> n)` and `n`:

| probe | shape | keeps `n` twice |
|---|---|---|
| a1, a8 | lent to the callback, then answered or lent again | no |
| a3, a4 | lent to two callbacks, or a record field's lent, then stored | no |
| a7 | handed only to itself | no |
| a2, a5, a6 | lent to the callback, then handed to itself (any order, bound first) | **yes** |
| a9 | lent to the callback inside `Array.map`'s lambda | **yes** |
| a10 | `split` it, step the copy, hand the kept half to itself | no |
| a11 | entries taken out of a `Builder (Maybe n)` with `swap` | no |

A function parameter is lent its argument (D954), but the self-call (or
the lambda's capture) is taken to keep it beside what the callback made.
The package is written as a10 and a11: `split : node -> { kept, copy }`,
each half handed on once, and the frontier a builder of entries taken out
one by one. A machine whose node is a value gives `\n -> { kept = n, copy
= n }`. The imprecision is in the register.

- **Tests** (`packages/explore/tests`, 4, on node, BEAM and native):
  two processes' read-then-write found losing an update, in 4 steps and
  17 states; with a lock, 11 states and none broken; a node holding a
  builder explored to the same counts as its value twin; and the limit.
  The counts were checked against a breadth-first search written apart,
  in Python.
- **puritty's explorer on it** counts the same 13,314 states, each
  scenario's the same, in the same time as its own loop, measured side
  by side under the same load.

## MK11 · Built: `Ssh.Transfer` explored

The second user (§MK4), puritty `docs/sftp.md` FT66: the transfer engine
against a host and a disk the test keeps, the host answering in order, the
disk doing what the engine asks, with a conflict's answers, a cancel and
one fault (a request failed, or a local action) at any point. Five
scenarios, 3,022 states, 0.2 s. **It found two faults no test had:** a job
whose first request was in flight (a keep-both name looked for, a folder
made) went uncounted on a cancel, and an upload whose rename, or a
download whose move, was already asked was told skipped while the file
arrived, over the user's file when replacing. The engine before the fixes
breaks a rule in every scenario.

What it took beyond the package: a fake host of 375 lines (of the test's
1,152), written from the SFTP v3 draft and OpenSSH's behavior, and two
`describe` functions, since a package may not declare an `Inspect`
instance and the key needs the engine's whole state.

## MK12 · Built: `Restore` as a step machine, explored with kills

Step 4, puritty `docs/tla.md` TL11. The restore protocol was `Task` chains
over `Os.File` (§MK6's "no"). It is now `RestoreMachine`, a pure machine
that asks for one file operation at a time and is handed its answer,
with where it is as data; `Restore` runs it one `Task` an operation, and
the app's tests run it in several processes against a file system kept by
the test, with `flock` on open files and kills at any step. This is §MK6's
E: the module rewritten as a step function, not a model of it.

- **The TLA+ model is kept as the design.** The eight scenarios and the
  properties are `Restore.tla`'s, checked against the code: 86,214 states,
  6.4 s on node, all hold; with the protocol broken two ways TLC found
  (the turn not waited for, a look that makes a lock file) the same
  scenarios fail.
- **The program pays nothing measured.** At start and at close the new
  build makes the same 37 calls on the state directory, in the same
  order, as the old; their time from first to last is 15.42 ms against
  15.34 ms at start and 0.22 ms against 0.21 ms at close, medians of 20,
  inside each other's ranges. The machine adds a value built and matched
  per operation, against a system call each.
- **The tests pay 6.4 s** on node, in an app suite of 52.7 s.
- **What the model could not see, the explorer does.** TL5 was a name
  the listing took for a window's: the turn named `ending.lock`. The
  model had the turn as a variable of its own; the explorer's file system
  lists names as the real one does. With the turn renamed `ending.lock`,
  `close2` and `close3` keep nothing, as `closeall.py` found on the real
  program.
- **What it needed of Geng:** a machine generic in its handle and failure
  types, so it can run without the `os` package; `Inspect` of its state
  for the key (derived, the types being transparent); and handle numbers
  the explorer reuses as a descriptor table does, so that states repeat.
  Handles that only grew made every state new, and the first search did
  not end in 400,000 states.

## MK13 · Survey: eventually-properties, measured on `Restore`'s wait (2026-12-04)

§MK5 left them until a scenario with a loop was written. `Restore` has
one: a window ending tries `ending.turn` every 20 ms, 250 times, then
decides without it (puritty `docs/tla.md` TL4). The explorer, like
`Restore.tla`, has that window wait without a limit. Its `TryLock` is not
open while another holds the turn, so the five seconds are never reached.
This section models the wait as the code has it, and then as a loop.

**The probe.** A scratch build of puritty's app tests (puritty at
`4c5eba1`, node, this machine): `RestoreExplorer` with the wait's model
as an option, and a copy of `Geng.Explore` that counts edges and can
keep the graph. Nothing of it is committed.

### MK13.1 · The give-up, explored: TL3's first fault comes back

The wait polls as the code does: `TryLock` is always open, and a window
gives up after *n* tries. States by scenario, "broken" where a property
fails:

| scenario | waits (as now) | 1 try | 2 tries | 3 tries | 5 tries |
|---|---|---|---|---|---|
| `close2` | 3,001 | broken | broken | broken | broken |
| `close3` | 4,008 | broken | broken | broken | broken |
| `crash` | 41,033 | 126,413 | 132,469 | 138,525 | 150,637 |
| `stray` | 23,388 | 99,524 | 106,952 | 114,380 | 129,236 |
| the other four | 14,784 | the same | the same | the same | the same |
| wall, all eight | 6.2 s | 23.1 s | 25.7 s | 28.3 s | 34.0 s |

**`close2` and `close3` break `LastCloseKeeps` at every bound:** two
windows closed by their buttons keep nothing. The trace, 28 steps with 2
tries:
1. p0 holds the turn, finds b's lock held, and forgets a's tabs.
2. p1 tries twice and gives up.
3. p1 then lists while p0 still holds a's lock, finds it held, and
   forgets b's tabs.

This is TL3's first fault, the one the turn was built to close. TL4 says
a window that gives up "decides without it, as before". The explorer
shows what "as before" costs: whenever a turn is held past five seconds,
windows closed at once lose every tab. A disk that stops answering, a
suspend or a stopped process can hold it that long. No scenario but
these two changes, and none of them breaks.

**An alternative, probed:** a window that gives up keeps its tabs,
instead of asking whether others run. With 1 and 3 tries, `close2` and
`close3` then break only the strict half of the property: 2 kept, not 1.
With the property relaxed to "at least one kept", none breaks (`close2`
6,315 and 7,947 states, `close3` 45,849 and 71,529). An extra window
brought back is a better failure than every tab lost. Whether to make
the change is puritty's decision: puritty `docs/review.md` RV7.

**The counter grows the search by a fixed amount a try:** about 6,000
states in `crash` and 7,400 in `stray`. So the real 250 tries would be
about 1.6 and 1.9 million states. That's extrapolated, not run.
Exploring the bound as written is the wrong model. A small bound is
enough to reach the give-up, and the count of tries belongs out of the
key (MK13.2).

### MK13.2 · The wait as a loop, with a search for fair cycles

**The model.** The scratch build makes the wait's tries a loop. At each
sleep the explorer offers two choices:
- the window tries again with its tries as they were: a scratch
  `RestoreMachine.stayTrying`, choice `R`;
- or it goes on toward giving up: its ordinary step, `G`.

The key then repeats, and the graph has cycles. A second option lets a
window holding the turn hang (its steps are no longer open): the disk
that does not answer.

**The property:** every window that ends exits. For each process owed
an exit, the search takes the states where it is owed and finds their
strongly connected components (Tarjan). A component counts when it is
fair:
- **Weak fairness:** every process that can move in all its states moves
  in it.
- **Strong fairness, when assumed:** the give-up, a `G` out of a state
  that also offers `R`, is taken in the component wherever it is open
  (Emerson-Lei: drop the states where it is open and is not taken, then
  look again).

The graph was exported and searched in Python
(a scratch script of about 100 lines, not committed). The states counted here are
graph nodes, end states included; `Found.states` leaves end states out
(MK13.4).

| scenario | no hang: states, edges | bad cycles | a holder may hang: states, edges | bad cycles, give-up not assumed fair | give-up fair |
|---|---|---|---|---|---|
| `close2` | 8,845, 17,339 | 0 | 14,996, 29,837 | **318** | 0 |
| `close3` | 87,715, 241,120 | 0 | 145,297, 405,134 | **1,140** | 0 |
| `crash` | 137,320, 541,342 | 0 | 197,191, 754,823 | **400** | 0 |
| `stray` | 107,389, 274,706 | 0 | 163,969, 427,791 | **288** | 0 |

Each search took at most 1.1 s in Python (`close3`, 145,297 states).

**What it says:**
- **With no hang, every window that ends exits.** Weak fairness alone is
  enough: the holder keeps moving and lets go.
- **With a hang, it holds only if giving up is assumed fair.** That is,
  only because the five seconds end. Each bad component is two states,
  a window trying the lock (`G0`) and sleeping to try again (`R0`)
  forever, while the holder hangs.

**The give-up has two sides.** The give-up is what makes the liveness
property true, and MK13.1 is what it costs in safety. Neither shows in
today's explorer: the wait that blocks hides the give-up entirely.

**What blocking hides.** Blocking turns a liveness failure into a
deadlock, which the explorer already reports ("nothing can move"). That
is why TLA+ and the explorer agreed. But only a wait that can be written
as a condition on a step can be modeled that way. A poll that does work
between its tries, a timer that fires forever, or a retry that gives up
needs the loop and the cycle search.

### MK13.3 · What keeping the graph costs

The copy of `Geng.Explore` gives each new key an id and records
`N id facts` and `E from to label` lines. On the eight scenarios as
they are now:

| | time | max RSS | states |
|---|---|---|---|
| the search as committed | 6.19 s | 289 MB | 86,214 |
| keeping the graph, as strings | 7.01 s | 344 MB | 86,214 |

That's 13% more time, with the counts the same. The first version took
42.5 s, because it numbered states with `Dict.count`, which walks the
whole tree (`core` `Dict.geng:192`, as in Elm), once per new state. A
counter fixed it. Kept as ints, not strings, the graph would cost less
than that.

### MK13.4 · How it would be built

- **`Geng.Explore` keeps the graph only when asked.** A machine that
  names obligations gets ids from a counter, and edges as two `Int`s and
  a choice. One that does not pays nothing. `Found.states` should count
  end states too: today it counts only the nodes it goes on stepping,
  so the loop's `close2` counts 8,791 where its graph holds 8,845.
- **Two new fields for the machine:**
  - `owed : node -> Array String`: what is owed at a node, such as "p1
    exits" or "pane %1 is continued". This is "P leads to Q", written as
    the obligation that P starts and Q meets.
  - `fairness : choice -> Fairness`: `Unfair` (the world's choices: a
    window ends, a kill, a hang), `Weak actor` (a process's own step), or
    `Strong actor` (a give-up, a timeout).
- **The search:** after the breadth-first search, for each obligation,
  Tarjan over the states that owe it, with Emerson-Lei for strong
  fairness. It is linear in the graph for weak fairness.
- **The report is a lasso:** the shortest steps to the component
  (breadth first, as the steps are now), then a cycle through it, both
  named as `steps` names them.
- **The modeling rule:** a counter or a clock stays out of the key. A
  retry becomes two choices, again or give up, and how long it takes
  becomes fairness. This is the same lesson as §MK12's handle numbers.

**Its users in puritty:**
- **`Restore`'s wait:** as probed, with `Hang` as a world choice.
- **`SettingsFile.lockWithin`:** the same loop, but still a `Task` chain,
  so it needs §MK6's E first.
- **`TmuxMode`:**
  - the status poll, which fires forever before 3.2 (`tick`, TM72);
  - the "ask again" of TM31;
  - `%pause` and its continue.

  The explorer's poll scenarios bound the timer to two firings.
  `FakeTmux` keeps no paused state at all, so "a paused pane is
  continued" is checked nowhere. In today's scenarios, which all end,
  that property is an end-state check and needs no cycles. It is the
  class of the `-CC` frozen panes still waiting for their log, and the cheapest next check of the lot.

## MK14 · Survey: symbolic checking, where it stands (2026-12-04)

Explicit search enumerates data: every value of a field is its own
state. A symbolic checker treats data as unknowns and asks a solver. Our
solver decides linear integer arithmetic with uninterpreted functions
(the Omega test and congruence closure, `m4-refine.md` §RF9,
`m4-refine-next.md` §RX4). Three uses of it, cheapest first.

**1. A machine's own invariant, as refinements on its constructors.**
Measured on the same scratch build: `RestoreMachine`'s three waiting
constructors written as
`EndingTrying { handle : h, tries : Int where 1 <= tries }` (TO13's
refined payloads), and `ending`'s argument as `(tries : Int where 1 <=
tries)`.
- **It builds:** the checker proves that `next` keeps the invariant,
  for every handle, every answer and every count, with no states.
- **It can fail:** with the give-up's test moved from `tries <= 1` to
  `tries <= 0`, it refuses. Its counterexample: `tries = 1`, the lock
  answered `False`, so `Sleep` is asked with 0 tries left.
- **The caller is held too:** the explorer's `M.ending n.tries` had to
  become `M.ending (max 1 n.tries)`.

This is unbounded and free at run time, and it is in the language today.
It reaches what one machine keeps by itself. TO18's type invariants
would hold a whole state record, but not `Machine h e`, since an alias
with parameters is refused.

**2. The system's properties, proved for every state.** `OneWindowEach`
and `LastCloseKeeps` are about the file system and every process
together: dictionaries of names, inodes and locks, and *n* machines. To
prove them takes three things:
- sets and maps in the logic, which is T2 and not built;
- the step of the whole system as a formula;
- an inductive invariant, strengthened by hand.

The last is what TLAPS asks of a TLA+ user. It is out of reach now, and
the explorer covers it for the scenarios' sizes.

**3. Bounded model checking, or symbolic data on explicit orders.**
Unrolling `next` *k* times needs Core's recursion unrolled, and
`Dict`, `String` and `Bytes` encoded. Our solver has no theory of arrays
or strings. The hybrid, with explicit orders and a few fields symbolic
(a size, a count), fits where puritty's faults have been: an order of
messages meeting a limit in the data. But it needs the same encoding.

**Where explicit search actually ran out here**, it was a counter: 250
tries, 1.6 to 1.9 million states by extrapolation (MK13.1). The answer to that was to
abstract the counter (MK13.2), not to bring in a solver. Nothing
measured yet needs 2 or 3.

## MK15 · Recommendations (2026-12-04)

1. **Build eventually-properties into `Geng.Explore` now**, as MK13.4
   says. §MK5's condition is met: a scenario with a loop exists, and
   modeling it found a real trade-off in shipped code. Measured cost:
   13% on the search, nothing for a machine with no obligations. Its
   first user is `RestoreExplorer`'s wait, as a loop, with hangs. Keep a
   small-bound scenario too (1 to 3 tries), as a safety check of the
   give-up.
2. **puritty RV7: a window that gives up its turn keeps its tabs.**
   Explored, it trades "nothing kept" for "one too many kept". Recommended;
   the decision is Gilbert's.
3. **`FakeTmux` keeps paused panes**, with an end check that none is
   left paused. It is cheap, needs no cycles, and is aimed at the
   frozen-pane class. Then the poll timer as a loop, on item 1.
4. **Symbolic: use what exists.** A state machine's own invariants go on
   its constructors as refinements. They are proved for every value, and
   a broken one comes back with its counterexample. Leave whole-system
   proofs and bounded model checking until T2 exists and a measured
   search needs them.

## MK16 · Built: `eventually`, the wait explored, RV7, paused panes (2026-12-04)

Gilbert took §MK15's four recommendations on 2026-12-04.

**1. `Geng.Explore.eventually`** (`packages/explore` 0.2.0, an addition:
`Fairness`, `Live`, `eventually`, `unfair`).
- **The machine says more:** what is owed at each node
  (`owed : node -> Array String`), and each choice's fairness
  (`{ weak : Maybe String, strong : Maybe String }`, named by actor).
- **The search keeps the graph:** each node's id from a counter, what it
  owes, the actors with a weak or strong choice open at it, the edge that
  first reached it and its depth; each edge's ends, actor and step name.
  The graph is append-only arrays, which a push writes in place.
- **The check, after a breadth-first search in which no rule broke,**
  goes obligation by obligation:
  - a node that owes it and has no edge is broken ("owed where the steps
    end");
  - otherwise, Tarjan's algorithm runs over the nodes that owe it. Its
    state is builders stamped by run, so no run clears them.
  - **Each component with an edge inside it is tested for fairness:** every
    actor weakly enabled at all its nodes moves inside it, and every strong
    event open in it is taken inside it. Where one is open and not taken,
    its nodes are dropped and what is left is searched again (Emerson-Lei).
- **The report is a lasso:** the steps to the component's node nearest the
  start, `(then, round and round:)`, and the shortest way round inside it.
- **`breadthFirst` is unchanged:** it keeps no graph, and its counts are
  the same.
- **Tests (11, on node, BEAM and native):** a spin lock where a try on a
  held lock leaves the state as it was. With weak fairness, each process
  finishes. With none, one spins for ever. With a holder hung, the other
  spins for ever. With a strongly fair give-up, each finishes; with one
  only weakly fair, the spin is still a move, so it may never come. With
  a wait that blocks, the hang leaves a node owing with nothing to
  choose. Each count and report was checked against a search written
  apart, in Python.

**What the ownership checker made of it.** The first build refused the
package's test of a node of builders (`G node`, keeps-twice). A node was
read five times on its way to being kept: `key`, `ended`, `steps`,
`owed`, then `open`. Any four pass, and so does `ended` twice beside
three others. A parameter's use list keeps four spans (`Check/Module.geng`,
`handOf`), and a full one gives no hand. The search now reads a node once,
through a top-level function that answers all four (`looker`), so a node
is used three times on its way. The same function called through a
partial application was refused. Both are in the register beside §MK10's.

**2. puritty's `Restore` explored as it waits** (puritty `docs/tla.md`
TL12):

| scenario | wait | states | holds |
|---|---|---|---|
| the model's eight | blocks, as before | 86,214, as before | as before |
| `close2`, giving up | 2 tries, then the give-up | 7,131 | `LastCloseKeeps` |
| `close3`, giving up | 2 tries | 57,825 | `LastCloseKeeps` |
| `close2`, a holder hung | a loop, the give-up strongly fair | 11,940 | every window that ends exits |

- **Each can fail:** without the change, both "giving up" scenarios keep
  none. With the give-up not taken to come at last, a window is found
  trying for ever behind the hung holder; that has a test of its own.
- **`crash` with a holder hung holds too.** It takes 15.3 s, of which
  14.2 s is the breadth-first search alone. So keeping the graph and
  searching it cost 8% here. It is left out of the suite.
- **"Restore explored" takes 14.3 s on node,** against 6.4 s.
- **`RestoreMachine`'s tries are refined** (§MK14), the seven `Fresh…`
  constructors' too.

**3. RV7: a window that gives up its turn keeps its tabs**
(`Saving.atEnd` takes whether the turn was had). On the real program,
`bench/tabs/closeall.py --held 8` holds `ending.turn` itself while the
windows close:

| build | 2 windows: kept per trial | 3 windows: kept per trial |
|---|---|---|
| before | 0, 1, 1; 1, 1, 0, 1, 0 | 0, 1, 1, 1, 1 |
| after | 2, 2, 2, 2, 2 | 3, 3, 3, 3, 3 |

Every window gave up its turn, so every one kept its tabs; none kept is
gone. Without the turn held, 3 windows closed at once keep 1 in 5 trials
of 5, as TL4 had it.

**4. `FakeTmux` keeps paused panes** (puritty `docs/tmux-checks.md` TK18),
and the explorer's end check asks that none is left paused.
- Two scenarios more, on 3.2's and 3.8's rules; puritty passes them.
- With the continue taken out of `TmuxMode`, "a pane paused" and "both
  panes paused" break on both tmuxes.
- **The status timer as a loop is not built.** The tmux explorer's key
  counts the bytes read and the events left, so no state repeats and
  there is no cycle to find. A key made of `TmuxMode`'s state and the
  fake's world comes first.

## MK17 · Survey: a state key for the tmux explorer (2026-12-04)

Gilbert asked what checking puritty's `%pause` as a loop would take
(puritty `docs/tmux-checks.md` TK19). The explorer's key is a history:
the bytes puritty has read, what is in flight, the events and actions
left (TK10). It is sound, since puritty is a function of what it read and
did, but no state comes twice, so `eventually` has no cycle to find. A
loop needs a key made of the state: puritty's `TmuxMode.State` and the
fake's `World`. Measured with a probe of the explorer's key, then taken
out:

- **`inspect` cannot write the state.** `Vt.Term` holds builders
  (`Array.Builder` is `Array.Transient`) and `Bytes.Owned`, and core has
  no `Inspect` instance for either. With one for each added to core (a
  builder written as its elements, through `Array.Builder.slice`; an
  `Owned` through `toBytes`), every type in `State` and `World` has one,
  and the explorer compiled.
- **The method takes its argument.** `inspect node.tmux` was refused, as
  `node` is not `taken`: a class method's parameter is not lent, so an
  affine value cannot be inspected where it is only looked at. The probe
  inspected a copy (`TmuxMode.copy`).
- **A whole state is too big.** Its rendering was 0.52 to 2.33 MB, median
  1.08 MB (13,044 states), at about 24 a second. Almost all of it is the
  terminals: a blank 80×25 `Vt.Term`'s screen alone is 504,311 characters,
  its pages written cell by cell.
- **The terminals as `Vt.dump`** (what puritty's terminal shows, the form
  the Ghostty oracle prints; `vt-core.md` §VC3) are about 600 characters
  for a state, at most 821. The rest of `State`, the terminals swapped for
  a 1×1 one and the counters (`clock`, `serial`, `linesSent`) zeroed, is
  about 51 KB, at most 61 KB: 19 KB of it the key table, 2 KB each the
  capabilities and the two status lines, set when the client attaches.
  The `World` is 7 to 19 KB, most of it the logs of every command heard
  and answered, which grow and must stay out of the key.
- **What it costs:** with both renderings, the explorer made 16,018 keys
  in 60 s, about 3.7 ms a key with its step, against 1.9 ms a state today
  (13,314 states in 25.7 s, TK10.3). So the explorer, about 50 s of the app's
  tests on node, would take two or three times as long, less what states
  merging saves.

**The key this points to:** `inspect` of the state with each terminal
swapped for a blank and given as its `Vt.dump`, the counters zeroed, the
fake's logs left out, and the rendering hashed to 64 bits; a 32-bit digest
(the explorer's `digest 7`) collides at this many states. A field added
to `State` later is in the key without anyone remembering it; a counter
added later makes states that never repeat, so the search reaches its
limit and says so, rather than merging two states that differ. What is
left out of the key must not be read by a check: the explorer's checks
reading the fake's logs (TK10's "a reply waited for each command") would
see the first path's.

**What it needs first:** the two `Inspect` instances in core, and an
answer to the method taking its argument, which a copy only works
around; both are language questions, in the register.

**Found on the way, in puritty** (TK19.1): a pane paused partway through
a passthrough envelope has its escape sequences printed as text after
the continue, until it writes an `ESC \`. puritty's own code, on every
tmux that pauses; 0.3.0 too.

## MK18 · Built: the tmux explorer's loop, on a key made of the state (2026-12-04)

Gilbert took puritty TK19.3's step 3 on 2026-12-04, after the fix the
survey found (puritty TK19.1) and the panes' writing (TK19.4).

**Dnene91: a builder and owned bytes have `Inspect` instances.** §MK17's
probe, kept: in `Inspect`, `Inspect (Transient a)`, a builder written as
its elements are, through `Array.Builder.slice`, after `Builder`; in
`Bytes.Owned` (which `Inspect` cannot import: `Bytes.Owned` imports
`Bytes`, which imports `Inspect`), `Inspect Owned`, the `Bytes` it holds
after `Owned`; each argument through `Inspect.arg`, so `Owned (Bytes
[104, 105])` is parenthesized as R5 asks. Their forms are in R5's table.
The method still takes its argument (the register's entry stays open),
so a builder in use is inspected through a copy. The corpus case
`accept/inspect-builder` holds the forms on all 21 targets. `core-golden`
moved where it should: the new case; `ownership-marks`, whose `Lines`
holds a builder and now derives an instance; the hashes of `Inspect`,
`Bytes.Owned`, and of what imports `Inspect` and is specialized with it.

**The key** (puritty `Explorer.stateKey`), for loop scenarios only; the
rest keep the history key. `inspect` of `TmuxMode.State` with each
terminal swapped for a 1×1 one and given as its `Vt.dump`; the fake's
`World` without its logs of commands heard and answered; what is in
flight; what is left. Counters that only grow are zeroed (`clock`,
`serial`, `linesSent`) or, where a check compares them, given against
what they are compared with: the reader's highest reply closed against
the number tmux gives next, each reply waited for against the lines sent,
and the numbers of the blocks in flight against tmux's next. The first
key had only the first kind; a loop of one pane passed 5,000 states, and
the key strings of a short run showed `closedUpTo` and `line` counting
up. Two digests of the whole make a key of 62 bits.

**The loop:** a scenario's program writes its pieces round and round,
and its events (tmux pausing a pane it holds output of) come any number
of times. So that the states are finite, a program waits with two pieces
of its pane queued, as on a full pipe, and tmux writes at most three
things ahead of puritty's reading, as on a full socket. The reductions of
TK10.7 are off in a loop, which may hide a cycle. `Explore.eventually`
holds two things owed: a paused pane is continued; and a pane continued
is drawn as tmux had it at the continue (the fake keeps that screen; it
is paid when puritty's rows match it). tmux running its lines, tmux
writing its output and puritty reading are weakly fair; a program's
writes and tmux's pauses are not fair at all.

| loop, on 3.2's and 3.8's rules | states | holds |
|---|---|---|
| a pane writes for ever and falls behind, again and again | 260 | yes |
| both panes do | 14,422 | yes, in about 19 minutes on each tmux's rules: not in the suite |

**Checked that it can fail:** with puritty not continuing a paused pane,
"pane %1 continued" is owed for ever (82 states; the lasso: it reads
`%pause`, recaptures, sends no continue, and the pane stays paused); with
puritty continuing but not capturing again, "pane %1 drawn as at its
continue" is owed for ever (280 states; tmux had `B` at the continue, and
puritty kept `A`, since the pause dropped the `%output` of `B`).

**What it costs:** the one-pane loop, on both tmuxes' rules, adds about
14 s to the app's tests on node (the explorer's run 2:06 against 1:52,
build included). The two-pane loop's 14,422 states took 19 minutes each,
about 80 ms a state against 1.9 ms on the history key: each successor's
key copies puritty's state, renders 60 to 80 KB and digests it twice, the
reductions are off, and the graph is kept. Faster keys (rendering only
what changes after attach, which is most of the 50 KB) are the step
before more loops; they are not built.

**Gates:** `run`, `optimize`, `cache` pass, but `os-signal-windows` on
`geng-c-windows`, which passes alone (Wine under the gate's load, as
`m3-os.md` notes for it); `core-golden` recorded again as above.

## MK19 · Survey: tools for writing and keeping TLA+ models (2026-12-09)

Gilbert's question of 2026-12-09: Geng's aim is programs that are easier
to get right, so can it give people and LLMs something that helps them
write and maintain TLA+ models? Would the AST in a format a program can
read help, or a report of every state and function? The candidates as
they were put: (1) check a hand-written spec against the code's own
behaviours, so the two cannot drift apart unseen; (2) a report of a step
machine's places and transitions, written to suit TLA+; (3) a report of
the `Task` chains an explorer cannot reach; (4) the AST, readable by
programs. Measured on puritty's `RestoreMachine` against
`harness/tla/Restore.tla`, and tried on ohnotype and the Story Point
Saloon. Every program here is a scratch build, kept outside the
repositories, and nothing in puritty or the Saloon changed.

### MK19.1 · Drift, measured first

`Restore.tla` last changed at puritty `cb386f8` (2026-12-03).
`RestoreMachine` has changed twice since: `ff585af` (the step machine,
with the same operations in the same order) and `002360e` (RV7: a window
that gives up its turn keeps its tabs). TL11 says a change to the
protocol "is made there first"; RV7 went into the code only. The spec
still has a window wait for the turn without limit, so it describes no
give-up at all. It is not wrong about what it describes. It has simply
stopped describing all of what the code does, a day after it was
written, and nothing said so.

### MK19.2 · Trace validation: the spec checked against the code's walks

**What was built (scratch):**
- **A Geng walker** over `RestoreExplorer`: random walks through the
  real `RestoreMachine` against the explorer's file system, 1,000 a
  scenario.
- **An observation function** that writes each state as what the spec
  can see of the files. Per id, it records whether `ID.toml` is there,
  whether `ID.lock` is there, and which process holds the lock at that
  path. It is about 50 lines, and it reads the explorer's file system,
  not the machine.
- **A Python generator** (about 130 lines) that writes each distinct walk
  as a TLA+ sequence and a wrapper module, `TV`, over the scenario's
  `MC_` module with `Fixed = TRUE`. `TVNext` is the spec's `Next`, either
  keeping the observation or moving to the next one. The spec's hidden
  variables (`pc`, `todo`, `cur` and the rest) are left for TLC to find.
  TLC accepts a walk when `k = Len(Trace)` is reachable.

The 10 scenarios without a hang gave 556 distinct observed walks. TLC
takes 2.2 to 4.5 s a walk, nearly all of it starting the JVM and
parsing. All 556 run in 56 s on 16 cores. One TLC run per scenario, with
the walk as a constant, would cut that by about 50 times; this wasn't
built.

**The first run rejected walks in five of the model's eight scenarios.**
A script that bisects on `k` found where each rejected walk leaves the
spec, and every one had the same cause. In the spec, `GLock` (`waiting`
looking whether another saved window waits) takes the lock and lets it
go in one step, and its comment says so: "one step: nothing between".
The code asks `TryLock`, then `Close`, two operations, and between them
another process finds the lock held. In a copy of the spec, that step
was split into two, `GLock` and `GLet`:

| | |
|---|---|
| walks of the 8 model scenarios accepted | 211 of 211 |
| the split spec, as TLC checks it (fixed) | every property holds in all 8; `crash` 82,855 states, against TL2's 82,605 |

So the atomic step hid nothing this time. But it was an assumption the
spec made and the code didn't, and no test said so.

**RV7's drift is found and located.** In "close2, giving up" 8 walks of
10 are rejected, and in "close3, giving up" 323 of 335. The first step
the spec can't explain is the same in each: a window lets go of its own
lock while another holds the turn. That is the give-up, which the spec
does not have.

**Mutants.** Each was built into the walker and also explored, to tell
apart "the code breaks a property" from "the code does what the spec
does not":

| build | the explorer (the spec's properties, on the code) | TLC: walks rejected, 8 model scenarios |
|---|---|---|
| as built | all hold | 0 of 211 |
| TL5's fault, the turn named `ending.lock` | close2, close3: none kept; stray: a lock file left | close2 2 of 2, mixed 15 of 28, crash 1 of 37, stray 18 of 137 |
| `forget` closes the lock before it removes the state | `OneWindowEach` broken in mixed, mixedcrash, crash, stray | close2 2 of 2, close3 12 of 12, mixed 21 of 34, mixedcrash 3 of 9, crash 13 of 32, stray 145 of 173 |

The reordering of `forget` was meant to be a harmless change the spec
didn't describe. It turned out to be a real fault: the order the spec
gives matters. In both mutants, trace validation rejects walks in
scenarios where every property holds (mixed for TL5; close2 and close3
for `forget`). It sees a difference in behaviour before that difference
breaks anything.

**What it needs.** It needs an observation of the environment: here, the
explorer's file system. That means it rides on an explorer that has
already modelled the environment, as `RestoreExplorer`'s file system and `perform` do
(about 190 lines). Without an explorer, the walks would have to come from
the real program's log of its file operations. That is TL6's "trace
validation from the diagnostic log", and it wasn't tried.

### MK19.3 · A machine report: places and transitions

**From the walks.** The walker recorded each step as
`place -op-> place`, using the `inspect` of the machine's `Pc`. 3,000
walks a scenario took 52 distinct transitions, in 31 s.

**From Core, without running anything.** A Python script of 85 lines
reads `next` in `GENG_DUMP_IR`'s dump. It takes each branch of
`case m.pc`, and collects the `Pc` and `Outcome` constructors the branch
can build, through the module's own helpers (a closure over calls). The
result is 28 places and 72 transitions, of which 41 go from a place to a
place. Compared with the walks:

| | |
|---|---|
| places never reached | `FreshUnmaking`, `FreshRemoving` |
| transitions from a place to a place never taken | 14 of 41 |
| of those, not possible | 8: the closure loses the constant `Took` that `probed` dispatches on (`probed p.back Held` cannot read a state) |
| of those, real and unexplored | 6: `fresh` trying another id (an id taken, a lock refused, a move failed) and a probe's close failing and being retried |

All six real ones lie behind an `Err` from the file system or an id
collision, and each is marked `meant Reason.Refused` in the code. The
explorer's file system never fails an operation, and TL2 leaves the
collision out of the spec. So the report names what neither checker
covers. It finds the spec's stated omission, and one omission that
neither the spec nor the explorer states (a close that fails).

A real report would be a Geng program over Core, as the refinement and
ownership checkers are (`packages/core-wire` decodes Core). It would
follow constant arguments into helpers, which removes the eight that are
not possible. It would give places, operations, answers and outcomes as
a table or as JSON for an LLM, and mark the `meant` branches. Its
strongest use is as a diff against an explorer's coverage.

### MK19.4 · A TLA+ vocabulary from the types: little

`Restore.tla` is 520 lines. Its variables are the environment's: names,
inodes, `flock` holders, ages, and one `pc` per process with 24 labels.
The code's types give the `Pc` (28 places), `Op` and `Answer`. They do
not map one to one onto the spec's: the code takes eight places for a
fresh window where the spec takes three, because the spec leaves
collisions and failures out. They would generate the labels and the
action names, a few dozen lines. Everything the spec checks against is
the environment's meaning (an `flock` belongs to an inode, an unlinked
inode keeps its lock). That is written once in TLA+ and once in Geng, in
the explorer's `perform`. Generating the vocabulary saves the part that
was never hard.

The same holds for candidate (4). Core is already readable by programs
(the wire format and its schema, with a decoder in Geng). An LLM reads
Geng source as easily as Core. What helps is a summary computed from
Core, which is MK19.3, not the tree itself.

### MK19.5 · The other code bases

**ohnotype.** `Game.tick` and `Game.press` are pure and answer
`{ game, cues }` with the cues as data. They are explorable as
`TmuxMode` is. There is no protocol between processes. The order
questions are in `Main.update`'s commands, which are opaque `Command`
values, not data: for example, `Started` starts a round whatever screen
is showing by then. Neither a TLA+ model nor an explorer is worth
building here yet.

**The Saloon's `Room` (`shared/src/Saloon/Room.geng`), explored.** A
scratch explorer of 290 lines uses `Geng.Explore`, which the Saloon
didn't use before. It models five pages: the PM; Ann from two tabs; Bo;
and a fourth engineer named "ANN", for the name rule. Each page can
join, with or without taking over, close, or act (Start, Reveal, Revote,
Accept, SetLimit 30; Vote 3, Vote 5, Withdraw). The room's clock moves
by 3 s and 30 s, and the time limit can expire. A page that joins as a
member already connected replaces the old page, as the server does. The
module doc's six rules are checked after every step: one person, one
member; names unique, letter case aside; only the room's PM is PM; the
votes revealed once every connected engineer has voted; no card shown
before the reveal; and pages agreeing with members.

**It found a fault in 2.8 s (21,312 states).** The trace is 9 steps:
1. The PM says go.
2. Ann votes.
3. Ann's page closes, then Bo's. When the last engineer leaves, `settle`
   finds no connected engineer and reveals nothing, which is correct.
4. Ann comes back.

Now every connected engineer has voted, and the round still waits.
`Room.join` never settles, and it has no `now` to settle with. The room
stays stuck until the PM reveals or someone votes again.
- **Every other rule holds:** with that rule left out, 189,585 states,
  46 s.
- **The diagnosis is checked:** with the scratch model settling after
  each join, all six rules hold, 177,489 states, 44 s.

The change is the Saloon's to make, and so Gilbert's. It is not made
here.

**The Saloon's server is where a protocol model would pay.** The room
gen_server's handlers do their effects inside `Task`s (broadcasts,
`sendAfter`, monitors). So a socket, a room, the registry and the
supervisor are separate processes, and nothing explores how their steps
interleave. Two faults of that kind were found by reading and confirmed
in the code (not run):
- **A room can be left with no idle stop.** `idleCheck` is called only
  from the `Gone` handler (`server/src/Saloon/Server/Room.geng`). A room
  whose creator's socket dies between `Supervisor.startChild` and the
  join, or whose join times out (1011), never had a member. It never
  stops, and it counts against `SALOON_MAX_ROOMS`.
- **The room limit can be passed.** `openRoom` reads `Registry.count`
  and then starts the room, so creates racing on different sockets can
  each pass the check.

That is §MK6's case again: rewrite the handlers as a step machine with
effects as data (option E), or write a TLA+ model of the processes. It
has not been tried.

### MK19.6 · What is worth building

1. **Trace validation, where a spec and an explorer both exist.** It is
   useful and cheap: the observation function, the generator, and one
   run per scenario. It is the only one of the four that keeps a
   hand-written spec honest. On the first try it found drift that is
   already shipped (RV7), and an atomicity assumption the code doesn't
   make. Today only `Restore` has both a spec and an explorer, and
   `ConfigFile.tla` has no explorer. Worth it as a step in puritty's
   `harness/tla/run.sh`, with the walks exported by `RestoreExplorer`. A
   general form in `Geng.Explore` (a `walks` export, given an observation
   function) waits for a second spec.
2. **A machine report over Core.** It is useful and can be done (the
   Core reader exists), at moderate cost. On the first machine it named
   the failure paths that neither checker covers. Its value is greatest
   as a diff against an explorer's coverage, and that suggests a cheaper
   first step: count the explorer's transitions against the place
   constructors (MK19.3's walk count, 20 lines). A report for LLMs comes
   free with it as JSON.
3. **Faults injected into an explorer's environment.** This was not
   asked about, but it follows from item 2. The six unexplored
   transitions are I/O failures, and `RestoreExplorer`'s file system
   could fail an operation as one more choice. That is puritty's
   decision.
4. **Not worth building:** a TLA+ vocabulary generated from types
   (MK19.4), and the AST as JSON beyond the Core wire format that
   already exists.
5. **The Saloon:** the `join` fault is Gilbert's to decide. Its explorer
   is worth keeping as a test (it takes 3 s to the fault, 46 s for the
   full search, so a smaller bound would belong in the suite). The server
   layer is the next protocol to model, by TLA+ first if its design is
   to be checked before code, or as a step machine if the code is to be
   explored (§MK6).

## MK20 · Built from §MK19, and does a machine report help an LLM? (2026-12-09)

### MK20.1 · What §MK19.6 led to

Each of these is committed in its own repository, unpushed:

- **The Saloon's `join` fault (Saloon 4796f07).** `Room.join` takes `now`
  and settles. An engineer who voted came back to a room whose engineers
  had all left, and the room stayed unrevealed. Now the votes are
  revealed. The room explorer is in the Saloon's suite
  (`RoomExplored`). Its bound is shrunk to 5.5 s, and it still finds
  the fault in 9 steps when the settle is taken out.
- **Trace validation (puritty 64d55ea, `docs/tla.md` TL13).**
  `Restore.tla` gained the give-up (RV7) and a two-step `GLock`.
  `harness/tla/run.sh` checks 1,000 walks a scenario from
  `RestoreWalks`. All 542 distinct walks are the spec's. The spec as it
  was refuses 8/10 and 163/335 walks of the two give-up scenarios.
- **Faults in the explorer's file system (puritty 0640eb2, TL14).** A
  busy process's next operation may fail, as one more choice. One fault
  found a race that none of the earlier checks could reach:
  - `forget` went on after its state could not be removed.
  - A starting puritty could then claim the window while it was still
    being forgotten.
  - The window then removed the claimer's lock file.

  It is fixed. A read that fails is left out until it is decided what a
  claim does with it: today it forgets the state, which loses a gone
  window's tabs.

### MK20.2 · The report, second version

`harness/machine-report/machine_report.py`, about 300 lines, reads
`GENG_DUMP_IR`'s dump of one module. It is given an entry function and
the types that play place, effect and outcome. It follows every path
through `next`, through the module's own helpers and `let`s, and keeps
what each expression can return. So a case on a value known to be one
constructor takes only its branch. §MK19.3 lost 8 transitions to this,
which a constant argument (`probed p.back Held`) decides; that loss is
gone.

Functions passed on (to `Array.keepIf`) are not followed. The output
groups the paths into transitions `from --effect--> to`, each with the
conditions the analysis could not decide. It lists the `meant`
branches by source line, from the dump's header. With an explorer's
edge list it marks the transitions never taken.

On `RestoreMachine` as of 0640eb2:
- 126 paths in 66 transitions, read from the dump in under a second.
- It names the fault fix's new place `ForgetChecking` and its three
  transitions.
- With §MK19.3's walks (no faults) it marks 10 transitions as never
  taken:
  - Three are the forget fix's own (`ForgetState` to `ForgetChecking`,
    and `ForgetChecking`'s two).
  - Seven are failure paths: §MK19.3's six, and `FreshUnmaking` to
    `FreshRemoving`.

  All ten lie behind an operation failing, which TL14's faults now
  offer. Whether the explorer's walks take them was not measured.

What is still rough:
- `answer is _` doubles many paths. That is an answer of the wrong
  kind, which `Restore` never gives.
- A condition is shown as the Core expression (`le t.tries 1 is True`),
  not as the source.

### MK20.3 · The experiment

The question was whether an LLM given the report alongside the source
does modeling work better than one given the source alone.

**The subject.** `RestoreMachine.geng`, 744 lines, as of 0640eb2. The
report is 217 lines.

**The two tasks, each with written ground truth** (in
`harness/machine-report/experiment/`):
- **Twelve questions on behaviour:**
  - where `DrawId` can be asked;
  - what a fault leads to (Q3–Q9);
  - which places end the machine;
  - how many branches are `meant`.
- **A TLA+ task:** write `Init` and `Next` for `fresh`'s eight places,
  with the file system's answers chosen nondeterministically, and the
  transition table. Ground truth is 20 transitions.

**The runs.** Each agent read only its condition's directory. Sonnet
did both tasks in each condition, twice. Haiku did the questions in
each condition, twice. Sixteen runs in all.

| model, task | source only | source and report |
|---|---|---|
| Sonnet, questions (of 12) | 11, 11 | 11.5, 12 |
| Haiku, questions (of 12) | 12, 12 | 12, 12 |
| Sonnet, TLA+ (of 20 transitions) | 20, 20 | 20, 20 |
| tokens a run (mean) | 49k Sonnet Q, 55k Haiku Q, 54k TLA+ | 55k Sonnet Q, 61k Haiku Q, 57k TLA+ |
| time a run (mean) | 16 s Sonnet Q, 37 s Haiku Q, 41 s TLA+ | 27 s Sonnet Q, 39 s Haiku Q, 29 s TLA+ |

**Where the scores differed.**
- The source-only Sonnet runs each missed one question:
  - Q6, how many `Close`s follow a `TryLock` error: "two", where its
    own reasoning gave one.
  - Q12, the `meant` count: 27, where it is 22.
- With the report, Q12 was exact and cited by line in all four runs.
  One Sonnet run left the failed `Move` out of Q3 (half a point).
- No TLA+ run had a spurious transition. Every one bounded `tries` as
  the code does.

**What the experiment shows.**
- **On one machine of this size, the report adds nothing that counts.**
  Sonnet and Haiku both read the whole module and get the transitions
  right. The report costs about 6–11% more tokens.
- **What it did help with is a count over the whole module** (Q12): the
  kind of question a reader answers by grep and gets wrong by hand.
- **Two findings came from the runs in both conditions, not from the
  report:**
  - All four TLA+ runs saw that `fresh` leaves the `.lock.new` open and
    on disk when its `TryLock` errors, the only failure after it is
    made that does not clean up. That is a real leak in puritty, small
    (one file and one descriptor, on a lock call that errors).
  - Four of the eight question runs saw that `notForgotten` answers
    `Done Forgotten` for a window whose state is still there: today's
    TL14 fix. What it does is intended (the window keeps its lock and
    its tabs come back), but the name of the outcome says otherwise. A
    `NotForgotten` outcome, or `Forgotten Bool`, would say it.

  Both are puritty's to decide.

### MK20.4 · Dgmk59 · The report stays a prototype

**The decision: the machine report is not built into `geng` now.** It
stays in `harness/machine-report/`, a prototype over the dump.

Where it would earn a place is where this experiment did not reach. It
should be tried there before it is built:
- **Information that is not in the source.** The explorer's coverage
  ("never taken") is the clearest. No reader of the source can know it,
  and §MK19.3 and TL14 show it pointing at real gaps. It needs the
  explorer's walks, which `Geng.Explore` could export (§MK19.6 item 1).
- **A machine bigger than a reader takes in at once, or spread over
  modules.** `RestoreMachine` is one module whose `next` is 230 lines.
  The Saloon server and puritty's `Main` are not like that, but neither
  is a step machine yet.
- **Keeping a model, rather than writing one.** A diff of two reports
  says what a change did to the transitions, as TL14's `ForgetChecking`
  shows. That is a test with a spec, a change, and the question "what
  in the spec must change".

The experiment to run before building is the third: a change to
`RestoreMachine` and its `Restore.tla`, with and without the report's
diff, scored on the spec's edits. It is worth a model weaker than the
author's. On this machine Haiku was already at the ceiling.

### MK20.5 · The test still to run, run: keeping a spec through a change

Gilbert asked the same day for the experiment §MK20.4 named: whether the
report helps detect a change that leaves `Restore.tla` behind. puritty
had moved on by then (TL15, 8f94018: a state not read is passed over;
`NotForgotten`). Spec and code agree there: all 550 distinct walks are
the spec's.

**The changes.** Five changes to `RestoreMachine`, each on its own
against 8f94018, are in `harness/machine-report/drift/mutate.py`. They
were given to the agents in a shuffled order.

| # | change | trace check (TL13) | explorer (TL11) | truth |
|---|---|---|---|---|
| 1 | three places renamed | all accepted | holds | holds |
| 2 | forget removes the lock file before it closes the lock | refused in every scenario with a forget (close2 2/2, close3 12/12, ...) | holds | drifts; the change is safe, so the spec should follow (`FClose`, `FUnlink`) |
| 3 | `fresh` closes and removes after a `TryLock` error (§MK20.3's leak) | all accepted | holds | holds: failures are left out |
| 4 | `others` lets go of a free lock without looking at its state | **1 of 329 walks** refused (close3g) | `NoStrayLock` breaks (stray) | drifts; a bug in the code (`OLook`) |
| 5 | `ending.turn` renamed `ending.lock` (TL5) | refused (close2 2/2, mixed 15/28, crash 1/37) | `LastCloseKeeps` breaks | drifts; a bug in the code: `*.lock` lists the turn as a window |

**The report diff for each change.** These are made with `--no-lines`,
and with condition sets now sorted by text: their order had followed
Python's string hashing, so two runs of the same code differed. The
diffs are 136 lines for change 1 (the renames), 34 lines for 2, 32 for
3, 11 for 4, and **empty for 5**: a file's name is not a transition.

**The runs.** Each agent read `task.md`, `Restore.tla`, the code and the
five diffs. Condition B added the report and the five report diffs.
Sonnet and Haiku each ran twice per condition, eight runs in all. Each
change scored 1 for the verdict, and for each change that drifts, 1 more
for naming the spec's actions and saying which side should change. The
total is out of 8.

| model | source only | source and report |
|---|---|---|
| Sonnet | 8, 6 | 8, 8 |
| Haiku | 8, 8 | 8, 8 |
| tokens a run (mean) | Sonnet 62k, Haiku 81k | Sonnet 61k, Haiku 92k |
| time a run (mean) | Sonnet 35 s, Haiku 90 s | Sonnet 38 s, Haiku 86 s |

**What it shows.**
- **The report did not change the scores, again.** The one miss was a
  source-only Sonnet run that judged change 5 as holding: it took the
  turn file's name as something the spec abstracts.
- **All four runs with the report saw that its diff for change 5 was
  empty, and none was misled by it.** Each said the report cannot see a
  string, and found the listing by `.lock` in the source.
- **The agents read change 4 better than the trace check did.** The
  trace check refused 1 walk in 329. All eight runs named `OLook` and
  the stray lock file left behind, which the explorer confirms.
- **Change 2 was judged the same way by all eight runs.** The spec
  drifts, and the spec should follow if the new order is meant; most
  runs judged it safe or safer. That
  matches the trace check (refused) and the explorer (every rule
  holds). Four runs also saw that the change leaves two orders of
  forget, since `ForgetChecking` still closes first.
- **Cost:** Haiku spent about 14% more tokens with the report, and
  Sonnet the same either way.

**Dgmk59 stands, on firmer ground.** On a machine whose spec and code
both fit in a reader's view, an LLM reads them directly and neither
gains from the report nor is misled by it. What did catch every change
here, mechanically, was the pair already built: trace validation for
drift, and the explorer for whether the drift matters. Trace validation
alone would have missed change 4 in all but one walk.

The report's remaining claim is on machines too large for that, which
neither experiment had. It is not worth building to find out until such
a machine exists.

## MK21 · The Saloon's server, modelled in TLA+ (2026-12-09)

§MK19.5 named the Saloon's server as the protocol worth modelling, and
two faults found there by reading. This is that model: Saloon
`server/tla/Rooms.tla` (223 lines), with its `README.md` and `run.sh`
(Saloon 469d4be, 21c2433).

**What it holds.** Pages make and join rooms in `Socket.hello`'s steps:
count the rooms, start one under a free code, join it. Each page's steps
interleave with the others', as they do on the BEAM. A room has
members, an idle timer and a count of how often it became empty. A room
may crash and be started again empty (`Transient`), and a page may close
at any step. `MC.cfg` has three pages, three codes, a limit of one room
and one crash. A `Fixed` switch selects the code as it was or as
changed. Four properties: `RoomsBounded`, `InARoom`, `EmptyRoomsEnd`
(eventually always, every room that runs has a member) and `SpecsEnd`
(every room that ended has left its supervisor).

**What it found, as built:**

| property | trace | the fault |
|---|---|---|
| `RoomsBounded` | 7 states | two creates both count before either starts (§MK19.5's second) |
| `EmptyRoomsEnd` | 9 states | a room whose PM's page closes before the join never sets its idle timer (§MK19.5's first); the crash gives a second path, a restarted room |
| `SpecsEnd` | 11 states | OTP keeps a `Transient` child's spec after a normal end, so every room ever opened stays in `rooms` |

The third was not in §MK19.5. Writing the model found it: `Open` had to
say which codes are free, which raised what the supervisor keeps of a
room that ended. A two-line OTP run (`which_children` lists the child
as `undefined`, and `start_child` with its id answers
`already_present`) confirmed it before the model had a variable for it.

**The fixes, in the Saloon:**
- `init` ends with `idleCheck`.
- `openRoom` counts again after the start and stops a room over the
  limit (`withinLimit`, `Supervisor.terminateChild`).
- A room that idles out calls `saloon_web:forget`. An unlinked process
  waits for the room to go down and deletes its spec.

With `Fixed`, all four properties hold over 433,297 states. `run.sh`
checks each property alone, as built and fixed, against the README's
table: 8 runs, 32 s.

**What the model had to be told.** The first fixed run still broke
`RoomsBounded`. A page that closes between the start and the second
count leaves a room over the limit, until its idle timer ends it. The
second count cannot close that gap, since nothing counts for a page
that is gone. The invariant now counts only rooms whose maker's
second count let them be. That is a weaker property than "never more
than the limit", and the README says so. The other trap: TLC calls
the state where every page is done a deadlock, so every run needs
`-deadlock`.

**Checked outside the model:** the Saloon's `bin/check` (54 unit tests,
20 end-to-end, among them the room limit refusing). One run with a
3-second timeout saw two rooms close and `which_children` come back
empty. In that run both pages had joined. The case of a room nobody
joined, which needs a page to close between the start and the join, is
covered only by the model.

**For §MK19's question.** Reading found two faults in this server, and
the model found a third in under a day. It also showed that one of the
fixes was weaker than it looked. The model is not tied to the code:
nothing checks that `Rooms.tla` follows `Socket.geng` as it changes.
§MK20's trace validation would need the server's steps as data, which
they are not (§MK6, option E). Until then the model is a design
document that can be run, and the README says which code it describes.
