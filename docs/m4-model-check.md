# M4 · Checking state machines in every order: a survey

Status: **surveyed 2026-12-03; nothing built.** The register's item "A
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
written, not before.**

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
  are small.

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
