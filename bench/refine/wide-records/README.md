# bench/refine/wide-records — how the checker's time grows with a record's fields

`docs/m4-refine-wrap.md` §WR16, §WR18, §WR19. A program whose state is a record of
N refined fields and whose step binds names for each, or one whose `let`
chains N names, checked at several N.

- `gen.py SHAPE N DIR` writes one: `queues` (N/2 bounded queues, a count and
  a mark held under it, four bindings a queue), `stages` (N bytes passed
  down a line, one binding a field), `chains` (no record: N names, each
  the one before it unless the line is held, all in the one goal's
  question; §WR18) or `layers` (N bytes, each through ten bindings of its
  own, so a few hundred fields bind thousands of names; §WR19).
- `driver/` is the checker built natively (`check [--decode] FILE.corepb…`):
  every module outside `core` checked as the CLI checks it, with one line of
  counts, the goals by verdict, the questions, their Omega tests and their
  size in hypotheses and atoms. `--decode` reads the files and stops.
- `run.py [--sizes 10,100,300,1000] [--shapes queues,stages,chains,layers]` builds each
  program through the CLI on node with its stage kept
  (`bench/refine-build/wrap.sh`), then runs `driver/check` on the stage
  three times, less the time reading it takes, and prints a row each.
  It builds `driver/check` first if it is missing, so delete it after a
  change to the checker; it works in `.harness-work/wide-records/`.

A `stack` in `node_s` is the CLI unable to read the staged Core on its
stack. Before the checker ran on the CLI's worker (§WR17, Dgmk17) that was
every size from 300; a CLI from before still gives it, and the native
checker still reads the stage.
