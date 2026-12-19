# A deterministic simulation, prototyped

`docs/m4-simulation.md` §SM3. `sim.js` runs a built node program with its
`sleep` and `write` externs replaced: their completions go to an engine
with a virtual clock, which fires the earliest pending event and chooses by
a seed among those due at once. A timer may fire up to `jitter` ms late,
also by the seed.

    node sim.js BUNDLE SEED [JITTER]

`run.sh [seeds]` builds `order/` and `race/` and prints what each gives
over that many seeds, and what real runs give. `race/` loses an update
whenever its second worker reads before the first one writes: every real
run on node does, no simulated run with exact timers does, and with
lateness most seeds do, each one replayably.

`explore.js` (§SM11) runs every path instead of seeds: each run
evaluates the bundle afresh in the same process, takes its choices from a
prefix, and the next prefix moves the last choice that has another option.
`BOUND` keeps the runs with at most that many choices other than the first.

    node explore.js BUNDLE JITTER [BOUND]

Both rewrite the bundle's text, so a change to how core's `Process` or
`Console` extern is written can break it; it says which pattern it did not
find.

## The simulation build and geng simulate (§SM13, §SM14)

`check.sh` checks `geng make --simulate` and `geng simulate` (exit status
1 if anything fails). `counter/` is the race as two simulations under
`geng/simulation`, one that holds on every path and one that fails at one
departure; `modes/` has a simulation that crashes, one that stalls, one
that never ends, and one with more orders than the search covers. `own/`
is a program with an extern of its own and its simulation. `files/` runs
node's file system operations, each that succeeds and each way it fails;
`check.sh` runs it for real in an empty directory and simulated, and the two
must print the same (§SM15). `programs/` runs child processes through
stand-ins: each way a run ends, spawn, wait and kill, and a race between two
programs that the search loses (§SM16). `streams/` runs `Stream`'s edge
cases, what fails and when a write waits; `check.sh` holds them to node's
answers on five seeds (§SM17). `listing/` assumes a directory lists in name order,
which the search finds is a choice (§SM19). `install/` is a real program:
the compiler's front end, from its own sources, resolving a project's local
packages and writing its lock, alone, twice, and two at once (§SM19), and
a hosted package through a `git` stand-in that is a task and clones into
the simulated file system (§SM20). `faults/` saves files under faults
(§SM21). `seeded/` starts runs with a host directory's files (§SM23).
`serve/` listens twice on one address, and the second is refused as node
refuses it (§SM27).
`backend/` runs `geng make` from its command line with a recording of the
real backend as its stand-in: `record.sh` makes a recording from one of its
`projects/`, and check.sh records them again and compares (§SM23). BEAM and
native builds replay `erlc`, `escript` and `clang` too, recorded through
`record-erlc`, `record-escript` and `record-cc` (§SM24). The recorder tells
the real backend of `recorded-checker` in place of the front end's own script,
since an ownership record's key folds in the checker's fingerprint, and a
recording would otherwise change with every build of the front end (§SM25).
check.sh also runs `geng help simulation`'s first example and holds its report
to the page's (§SM25).
