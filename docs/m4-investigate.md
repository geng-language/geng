# Investigating where the time goes: what the toolchain lacks (survey, 2026-11-09)

Gilbert, 2026-11-09: two investigations of one day, why the refinement
checker was slow on puritty and which of puritty's changes made it slower,
were done with scripts written for the day; "you and others will need to do
this again on other code bases, so let's make it easy; if we need to add to
the geng toolchain, let's do it."

This survey lists what each step of those investigations needed, what the
toolchain already had for it, and what was done by hand, and proposes what
to add. Governing documents: `m4-profile.md` (T1 `bench/compare`, T2 `geng
profile`, T3 the compiler's accounts, T4 checks joined with costs), and
`m4-refine-t1.md` TO19.3 (the checker's replay).

## IV1 · What the two investigations did

**Why the checker was slow** (`m4-refine-t1.md` TO19.3, TO19.6, TO19.8):

| step | done with | in the toolchain? |
|---|---|---|
| time a build of `vt` | `time` around `geng make` | yes |
| which definitions cost the time | `GENG_REFINE_QUERIES` to record every question, then `bench/refine/replay/replay.py`, a Python port of the solver, to time each | half: the recording is, the port is a bench script |
| which questions are slowest, and why | the replay's `--top`, counting Omega tests and rows | bench script |
| what the errors are, grouped | a script grouping `geng make`'s output by kind, callee and argument | no |
| why a fact was not known | small programs reproducing it, then reading `leaveBranch` | no |
| what a checker change costs | building four variants of the front end and timing each | no |

**Why puritty got slower** (puritty `docs/vt-core.md` §VC51, §VC52):

| step | done with | in the toolchain? |
|---|---|---|
| count each input's instructions | puritty's `perf.py` | puritty's |
| compare two builds | copying binaries aside and running `perf stat` on each by hand; later `perf.py --against` | puritty's, since today |
| which functions grew | `perf record`, then `perf report --sort srcline` on a `--debug-info` build | `geng profile` does this with callgrind (T2), unused today |
| which decisions changed | `GENG_INPLACE_REPORT` and `GENG_INLINE_REPORT` on both builds, diffed with `awk` | the reports are (T3); the diff is not |
| what made a result not fresh | reading the in-place report's lines until "a call of resizeTo, whose result is not fresh" | the reason is in the report; the chain is not |
| which edit cost what | reverting one file at a time, building with `GENG_UNCHECKED_REFINEMENTS` | no |
| the C clang compiled | `--debug-info`'s kept directory, and `compile.sh` to compile it again changed | yes (D1002) |
| time, not instructions | inputs repeated ten times, the least of seven | no |

## IV2 · What was learned about the tools themselves

- **Instructions are not time.** A SIMD step reads 16 bytes in an
  instruction or two, and code compiled without wrapping counted 7% more
  instructions and ran 4% faster. Cycles follow time, and move by a few
  percent from run to run (3% to 10% on a loaded machine, and up to ±10% for
  a resize's difference of two runs).
- **The checker's cost is deterministic in its work.** The replay's counts
  (Omega tests, rows, leaves) repeat exactly; its seconds do not. A count of
  work is the number to keep, as `perf.py` keeps instructions.
- **A decision diff finds a regression faster than a profile.** The
  scrolling regression (+117%) was one changed in-place decision
  (`resizeTo`'s result not fresh), visible at once in the diff of the two
  reports and invisible in a profile, where everything was inlined into one
  function.

## IV3 · Proposed

**I1 · The checker's own account (`GENG_REFINE_PROFILE=FILE`).** For each
definition the checker walks: its goals, its questions, the Omega tests and
rows they took, and whether each was proved, refuted or undecided; and the
ten questions that took the most tests, with the definition and the goal.
Counts, not seconds, so that two builds and two machines compare exactly.
The replay stays for trying a change to the solver in seconds; this says
where to look. In `packages/refine`, which already counts its tests against
the budget.

**I2 · A summary of the refinement errors (`geng checks --summary`, or
`GENG_REFINE_SUMMARY=1` on `geng make`).** The errors counted by kind,
by what was asked (`rowOffset`'s `y`, the invariant of `Term`, a sum that may
wrap) and by file, most first, each with its places: the view that told
puritty's 90 errors apart into five causes. In `packages/refine`, beside the
errors it already writes.

**I3 · `geng profile --diff OLD NEW`.** Two builds' T3 accounts, the inline
and in-place decisions, compared by function: each call that stopped being
inlined and why, each update that went from in place to a copy and why,
and for a copy the chain behind it, followed through "whose result is not
fresh" to the definition where it starts. With `--costs`, each line priced
from a T2 run of the new build, so the diff is ranked by what it costs. In
`Terminal.Profile`, which already reads both accounts' files.

**I4 · Cycles beside instructions in `geng profile`, and a word when they
disagree.** `bench/compare` already measures `cycles:u` and the task's clock
beside the instructions, least and most of its runs; it does not say when
they move in opposite directions. `geng profile` counts instructions alone,
since callgrind simulates the machine; it would run the program a few times
under `perf stat` as well and give the median cycles in its header. puritty's
`perf.py --cycles` and `--against` do this for puritty now. (This survey's
first text said `bench/compare` counted instructions only; it was wrong.)

**I5 · Which fact was not known, and where it was lost.** An error's "What I
know" lists what reached the goal; the facts that did not (a branch's,
dropped at its `case`; a field's invariant not assumed) are what an
investigation needs. Under `GENG_REFINE_EXPLAIN`, an error names the
atoms of its goal that no fact mentions and, for each, the last place a
fact about it was dropped. Larger than the rest; after them.

## IV4 · For Gilbert

1. I1, I2 and I3 first, in that order: each replaces a script written
   today, and I1 and I2 are in the checker, where the next adoption of
   refinements (another program, or more of puritty) will need them. I4 is
   small and can go with I3. I5 waits for a case that needs it.
2. Counts of work, not seconds, wherever the work is deterministic (I1);
   cycles beside instructions wherever it is not (I4).

## IV5 · I1, I2 and I3 built (2026-11-09)

| where | what |
|---|---|
| `packages/refine`, `Formula` | `validCounted`, the verdict and the Omega tests it took (`branchBudget` less what was left); `valid` is its verdict |
| `packages/refine`, `Check` | each `Query` carries its `tests`, every try of it added (the first, the one with products' bounds, the one with products pinned, TO19.4); `renderProfile` and `renderSummary` |
| fork, `Terminal/Refine.geng` | `GENG_REFINE_PROFILE` and `GENG_REFINE_SUMMARY` name files for the two; the profile records the questions as `GENG_REFINE_QUERIES` does |
| fork, `Terminal/Decisions.geng`, `Parser`, `Main` | `geng decisions OLD NEW [--top N]`: two `--debug-info` builds' `inline.tsv` and `inplace.tsv` compared, names without their specializations' suffixes, a copy counted as `geng profile` counts one |

**On puritty.** `GENG_REFINE_PROFILE` over `vt` lists `Vt.View.hashRows`'
loop first, 462 tests over 72 questions, and `Vt.new`'s one question of
202 tests the costliest; `GENG_REFINE_SUMMARY` over
`corpus/refine/bool-refinements` gives its two errors in two groups,
`onlyOn's flag` and `push's room`. `geng decisions` over puritty's last
commit and the cell reads with `getProven` (§VC52) says no function copies
more and that `Vt.Cursor.rowWrapped` is left a call in three places (30
nodes, the limit 24), the change in layout that cost 15%; and over a report
given the morning's line "a call of resizeTo, whose result is not fresh",
it names `resizeTo` first.

`refine`, `oracle`, `suites`, `own` and `quad` pass; the queries file the
oracle reads is as it was.

### Dnene30 · Tools for finding where the time goes

The checker's work is reported in Omega tests, not seconds, by definition
and by question (`GENG_REFINE_PROFILE`); its errors grouped by what was
asked (`GENG_REFINE_SUMMARY`); and two builds' inline and in-place
decisions compared (`geng decisions`). Gilbert asked, 2026-11-09, that what
was done by hand that day be made easy for the next code base. I4 and I5
are not built.

## IV6 · I4 and I5 built (2026-11-09)

**I4.** `geng profile`'s report begins with the program run natively five
times under `perf stat` (`GENG_PERF`, `perf` by default): the median
instructions, cycles and instructions a cycle, and that the report charges
the instructions while the cycles are the time. `bench/compare` gains a
column for the cycles' change beside the instructions', and a `!` where the
two move opposite ways, each by more than the base's own spread between
runs: over the morning's unwrapped arithmetic it would print `+7.0%` and
`-4.6% !`.

**I5.** With `GENG_REFINE_EXPLAIN`, the checker keeps what it lets go of:
each fact a branch learned that `leaveBranch` does not carry out of its
`case` (which now answers what it drops beside what it keeps), and each
record whose type's invariant is not assumed because it came from a module
that cannot see the invariant (TO18.3). A goal not proved then gets a note
for each atom of it that nothing given to the solver mentions: where a fact
about it was let go of, the latest, or that none was.
`corpus/refine/explain` holds both: `lost`'s `0 < n`, learned in a branch
and dropped at the merge, and `never`'s `n`, of which nothing was learned;
`refine.py` sets the variable for a case with an `explain` file.

**What it found at once.** puritty's `hiddenHist`, without its clamp, is
refused with `other.Just.0.hist = -1`, and its explanation says the
invariant of `Screen` was not assumed of the screen out of the `Maybe`
because it came from a module that cannot see the invariant: a `Just`
bound out of `core`'s `Maybe`, in a dependency package. The small
programs that tried to reproduce it were proved because they never crossed
a package; the register's entry now says so.

`refine` (32 cases), `oracle`, `suites`, `own`, `quad` and `native` pass.
