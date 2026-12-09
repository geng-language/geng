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

It rewrites the bundle's text, so a change to how core's `Process` or
`Console` extern is written can break it; it says which pattern it did not
find.
