# M3 · A scaling gate counted in work: a survey (D725)

Status: **decided 2026-10-15 as the leanings, D726–D731 (§SG9.1), not yet
built; the survey, written the same day, before anything is built.** §SW41.7's third step: "a scaling gate counted in work rather
than time: each probe and ported suite at n and 4n, the native runtime's bytes
allocated and copied, failing when the ratio is well past 4." It is also
D595's gate (§SW9.1), which was to hold the fixed defects' probes at N and 16N
to a bound on growth in time and peak RSS once the noise had been measured,
and which has waited since §SW12 for that measurement. D721 (§PL21) made steps
3 and 5 the way a user finds a quadratic. So this survey asks what can be
counted on each target, how steady each count is, whether a bound on its ratio
separates the quadratics we know of from everything else, at what sizes, and
at what cost.

Every figure was measured on Linux 6.8.0, on an AMD Ryzen 7 8845HS (16
threads), natively under clang 21.1.8 at `-O2` with the nursery, on node
v22.23.2 and on OTP 27, with the fork at `5b8de21e`, `core` at `b1a8cfc` and
this repository at `bce70582`. One thing was changed for the measurement and
is not committed to the runtime: `bench/scaling/alloc-count.patch`, a count of
the bytes allocated added to `GENG_NURSERY_STATS` (§SG2), applied to
`packages/c-backend/runtime/geng.c`, embedded with `./harness/native.py
--embed` and built into the fork. `bench/scaling/survey.py` runs the
measurements and `bench/scaling/analyze.py` makes §SG3's tables, from the
results in `bench/scaling/results/` (`2026-10-15-native.tsv`, `-node`,
`-beam`, `-compile`, `-compile-noise`, and `member-scan`'s survey and sweep
runs). As with the other surveys,
these sections stay as written when work lands below them.

Governing decisions: **D725** (this survey), **D595** (the scaling gate, over
fixed defects' probes, by time and RSS), **D721** (steps 3 and 5 are how a user
finds a quadratic; no report on request), **D719** (no compiler warnings about
cost), **D598** (sweep results are committed), §NA32.6 (timing is not a gate).

---

## SG1 · What was asked, and what was found

1. **Time cannot make a gate at sizes a gate can afford.** Above the empty
   run, a point's wall time varies by a median of 3–5% and up to 43–85%
   between three runs of the same build (§SG3.1). A step's ratio of times,
   judged by the sweep's own rule of two steps past the bound in a row,
   flags 47 of 299 native series and 10 of 293 on the BEAM from 4,000 up,
   and 16 and 3 even from 256,000, where neither count flags any (§SG3.2);
   and it needed 256,000, 35 s a point, to flag a quadratic canary natively
   (§SG4). D595's gate, as written, would need sizes whose points take
   seconds each.
2. **Counted work is steady enough to need one run.** The bytes the native
   runtime allocates are the same to the byte on every run, at every size,
   for every series, and do not depend on the nursery's size. User-space
   instructions under `perf stat` vary by a median of 0.13% natively, 2.2% on
   node and 0.27% on the BEAM. Under the two-step rule, neither flags any
   series on any target from 16,000 up, and bytes flag none from 1,000 up.
3. **Both are needed.** Bytes cannot see a quadratic that allocates nothing:
   a new canary, `canary/member-scan` (`Array.member` inside a fold), has a
   bytes ratio of 4.00 and an instruction ratio of 15.8–16.0 natively and on
   the BEAM, 8–12 on node (§SG4). Instructions see everything, but some
   series take a single step of 6–9 in them, back to about 4 on the next,
   that their bytes do not show; that it is the collector's work is
   inferred.
4. **At sizes chosen so that the largest point takes at most 0.5 s, one run
   each, the gate's judgment is right on all of §SG3's series.** No linear or
   n log n series is flagged, and both quadratic canaries are flagged on
   instructions on every target and on bytes natively (§SG5). Run once, every
   program probe takes about 2 minutes natively, 3 on node and 4 on the BEAM;
   running the three at once should leave the counts alone, but was not
   tried.
5. **The compiler counts its own work.** The Haskell binary reports the bytes
   it allocated under `GHCRTS=-t`, the one statistics option it takes linked
   without `-rtsopts` (§SG6). Instructions in a build are drowned by a 5–50
   billion instruction constant until the input is large; GHC's bytes are
   not. Counted that way, the `source` family shows the register's two open
   front-end defects at the smallest sizes it builds: D692's per-node types
   (`type-depth` ×25.9 in the front end and ×30.9 in the passes at 256 →
   1,024, `nesting` `array` and `record`, `records` `update`), and, in the
   native formatter's bytes, §SW35.3's comment placement (`comments` `line`
   ×7.3 then ×11.2, 4.8 GB at 16,000). Two native builds grow where their
   front end and passes do not, and are not explained: `if-chain` and
   `nesting` `lambda`.
6. **The ported suites do not fit a ratio.** They take no size, and a fuzz
   test's input does not grow with its run count, so four times the runs is
   four times as many cases of the same size (§SG7).
7. **Three things the survey found besides** (§SG8): the `pushlast` canary is
   no longer quadratic on any target, so `./sweep.py canaries` fails on it; the
   `random` of four `Dict` and `Set` probes is ascending below 132,107
   elements, so those probes measure sorted input at their small sizes and a
   different input above; and the counter's patch collides with the
   `nursery-record` canary's.

## SG2 · What can be counted, on each target

| target | count | how | cost |
|---|---|---|---|
| native | bytes allocated | `alloc-count.patch`: the nursery's bytes, added up as each chunk closes, and what is allocated old (`N.large`, `N.any_bytes`, and `geng_alloc_old`'s, which nothing counted before), written as `allocated_bytes` by `GENG_NURSERY_STATS` | one addition per 32 KB chunk and per old allocation; the inline bump is untouched |
| native | bytes copied by the collector | `promoted_bytes`, already written | none |
| every target | user-space instructions | `perf stat -x, -e instructions:u`; `perf_event_paranoid` is 1 here, so it needs no privilege | 0.03 s a run with the scope, measured |
| the Haskell binary | bytes allocated | `GHCRTS=-t` on a wrapper around `GENG_BIN`, which takes the `<<ghc: N bytes …>>` line out of standard error | none |
| node | bytes allocated | not looked for | — |
| the BEAM | reductions | not tried: `erlang:statistics(reductions)` would need `geng_main` to print it at exit | — |

The bytes count is the program's, not the collector's: `dict-ops`
`remove-asc` allocates 1,859,960, 7,427,960 and 179,204,112 bytes at 16,000,
64,000 and 256,000 with the default 4 MB nursery (§SG3's run) and with
nurseries of 32 KB, 64 KB and 1 MB. "Bytes copied", as the step reads, is either what the collector
promotes, which the runtime already counts, or what a copy allocates; a
quadratic copy is a quadratic in bytes allocated, so the copy needs no count
of its own.

## SG3 · The program probes, on three targets

`survey.py run` built every `kind = "program"` probe of the `canary`,
`depth` and `library` families as the sweep does, and ran every series at
every size the probe declares, three times each, in a capped scope under
`perf stat`, stopping a series after a point past 4 s: 6,187 runs over 299
series natively in 16 minutes, 6,069 over 297 on node in 23, and 5,849 over
293 on the BEAM in 47. Each metric is taken above the empty probe's.

### SG3.1 · The noise

The spread is (max − min) / min over a point's three runs, for points whose
work above the empty run is at least a tenth of the empty run's (30 ms for
time).

| target | metric | points | median | 90th | max |
|---|---|---|---|---|---|
| native | seconds | 401 | 3.69% | 13.23% | 43.41% |
| native | instructions | 1,747 | 0.13% | 2.17% | 12.38% |
| native | bytes allocated | 2,061 | 0.00% | 0.00% | 0.00% |
| node | seconds | 560 | 5.46% | 15.30% | 85.54% |
| node | instructions | 1,374 | 2.19% | 6.38% | 149.71% |
| the BEAM | seconds | 601 | 3.19% | 7.89% | 28.23% |
| the BEAM | instructions | 942 | 0.27% | 0.76% | 9.66% |

Node's 149.71% is `task` `map2-fold` at 1,024,000, the fold §SW12.2's sixth
finding has V8 running near its heap limit on.

### SG3.2 · The bound

A step is n → 4n; `array-forked`'s 2× steps are scaled to 4×. The bound a
step is held to is 6 for a probe that expects linear growth, 7 for n log n
and 24 for quadratic (a quadratic step is 16, n log n about 4.6). The sweep's
rule flags a series when two steps in a row break it. Series flagged, by the
smaller size of the first step, apart from `set-union`'s quadratic canary:

| target | metric | ≥1k | ≥4k | ≥16k | ≥64k | ≥256k |
|---|---|---|---|---|---|---|
| native | seconds | 53 | 47 | 31 | 22 | 16 |
| native | instructions | 1 | 1 | 0 | 0 | 0 |
| native | bytes allocated | 0 | 0 | 0 | 0 | 0 |
| node | seconds | 3 | 3 | 3 | 1 | 0 |
| node | instructions | 0 | 0 | 0 | 0 | 0 |
| the BEAM | seconds | 25 | 10 | 6 | 4 | 3 |
| the BEAM | instructions | 0 | 0 | 0 | 0 | 0 |

The native instruction flag is `task` `concurrent` at 4,000 and 16,000
(14.2, then 6.3, then 4.2), with its bytes at 4.00 on every step; where the
extra instructions go was not looked into. The single steps past the bound,
which the two-step rule absorbs:

- natively in instructions, every one of `string-scan`'s 95 series at
  256,000 → 1,024,000, at 6.4–6.7, and about 4.35 on the next step, while the
  bytes stay at 4.00. The bytes say the program does no more; that the
  difference is the collector's is inferred, not measured;
- natively in bytes, one step in all: `dict-ops` `remove-asc` at 64,000 →
  256,000, ×24.1 and then ×4.37 (§SG8.2);
- on the BEAM in instructions, `dict-ops` `remove-asc` at the same step
  (15.6, then 4.6); `json` `decode-array` at 16,000 (6.2, then 4.4); `bytes`
  `encode`, `encode-nested` and `decode-loop` and `string-parser` `loop` and
  `backtrack` at 64,000 (6.0–8.4, then 4.3–4.8); `string-parser`
  `chompWhile` at 256,000 (7.7, then 4.6); and `array-build` `string` at
  256,000 (6.2, the series' last step);
- on node in instructions, three steps at 1,024,000 → 4,096,000 (`json`
  `encode-array` 9.3, `task` `concurrent` 9.3, `task` `map2-fold` 31.2), each
  the series' last; `map2-fold` is the fold §SW12.2 has V8 near its heap
  limit on, and the other two were not looked into.

## SG4 · What bytes cannot see

`canary/member-scan` asks, for each of n elements, whether it is in the
array, by `Array.member`: quadratic, and allocating nothing past the array.

| step from | native s | native instructions | native bytes | node instructions | BEAM instructions |
|---|---|---|---|---|---|
| 1,000 | 2.31 | 15.80 | 3.99 | 8.17 | 14.93 |
| 4,000 | 5.46 | 15.96 | 4.00 | 8.58 | 15.90 |
| 16,000 | 13.81 | 15.99 | 4.00 | 12.42 | 15.99 |

On node the ratio climbs to 16 only as the JIT's work is outgrown; it is past
6 from the first step all the same.

It is added to the sweep as a canary that must be flagged by `growth-time` on
all three targets, and to its README's table. Time needed far larger sizes
to see it. Swept to 64,000 as first written, the sweep flagged it on the BEAM
alone: natively its points above the empty run were 0.024 s, 0.142 s and
2.22 s, so only the last step was clear of the 30 ms floor, and the one-step
rule wants both points past 0.25 s. Swept to 256,000, it is flagged on all
three, at 35.1 s natively, 35.7 s on node and a timeout on the BEAM. The
counts flag it from 1,000 to 16,000, where the largest point takes 0.18 s
natively.

## SG5 · A gate at affordable sizes

For each series, the sizes taken are the largest three in a row (n, 4n, 16n)
whose largest point took at most 0.5 s in §SG3; a series whose smallest three
take longer keeps its smallest. Each is run once (the first of §SG3's runs,
not the best), judged by instructions on every target and bytes natively,
and flagged when both steps break the bound.

- **Wrongly flagged:** none, of 299, 297 and 293 series, on either count.
- **Flagged as they must be:** `set-union` `acc-first` at 1,000 → 16,000:
  instructions 19.3 and 19.1 natively, 17.7 and 18.7 on node, 17.7 and 18.1
  on the BEAM; bytes 15.9 and 16.0. `member-scan` at the same sizes:
  instructions 15.8 and 16.0 natively, 7.1 and 8.6 on node, 14.9 and 15.9 on
  the BEAM; bytes 3.99 and 4.00, not flagged, as §SG4 says.
- **Cost:** the points' own time plus 0.03 s each comes to 2.0 minutes
  natively, 2.9 on node and 3.8 on the BEAM; with the cap at 0.25 s, 1.6, 2.5
  and 3.3. Builds come on top: the sweep caches each probe's build by its
  source and the toolchain's commits, so after a compiler change every probe
  is built again on each target. Instructions and bytes do not count time
  spent waiting, so the targets, and the series within one, could run at
  once; that was not tried, and every figure here was taken one run at a
  time.

What a gate at these sizes cannot see is a cliff past them, such as V8's heap
limit behind §SG3.2's node steps at 4,096,000, or the tuple limit at
16,777,215 elements that D605 was. Those stay the sweep's, as do memory (bytes allocated is not
residency) and native-against-node.

## SG6 · The compiler and the formatter: the `source` family

`survey.py compile` built each `source` probe's generated program at size 2
(the series' baseline) and at every declared size until a stage passed 8 s,
three times each: the front end and the passes as the sweep's `front` and
`passes` stages, the whole native `geng make`, and the formatter's two
drivers; 2,637 runs over the family's 42 series. The BEAM's build was not
measured. The Haskell binary's bytes come from `GHCRTS=-t`; the native
formatter's from `GENG_NURSERY_STATS`.

The first run of this survey left the project's `.gren` cache in place
between repetitions, so the second and third of each front-end and native
build reused the first's artifacts (1,303 MB allocated at `when` `int`
16,000 against the first build's 1,527): their spread measured the cache, not
noise. The ratios below are from the first repetition only; the spread is
from a second run over three probes with the cache cleared before each
repetition, §SG6.1.

**In instructions, a build is not measurable at these sizes.** A build is 5.0
billion instructions in the front end, 7.3 billion in the passes and 46
billion in a native `geng make` at size 2, and the size-dependent part is lost
under that: linear series show steps of −2.2, 0.8, 9.6, 44.7, 192 and 396.7.

**In GHC's bytes, each stage's baseline is about 1.0 GB in the front end and
1.9 GB in the passes at size 2, and every step of a linear series is under 6,
but for these** (by the smaller size of the step):

| probe | stage | steps |
|---|---|---|
| `type-depth` | front | 16: 5.3, 64: 6.9, 256: 25.9 |
| `type-depth` | passes | 16: 8.9, 64: 15.6, 256: 30.9 |
| `type-depth` | native make | 16: 7.8, 64: 14.2 |
| `nesting` `array` | front, passes, native make | 256: 19.0, 14.8, 18.1 |
| `nesting` `record` | front | 16: 6.4, 64: 11.1, 256: 16.4 |
| `nesting` `record` | passes, native make | 64: 6.6, 11.5; 256: 12.5 (passes) |
| `records` `update` | front, native make | 250: 10.6, 10.0 (and the 4 GB cap at 4,000) |
| `nesting` `lambda` | native make | 16: 7.5, 64: 11.9 |
| `if-chain` | native make | 1,000: 9.2 |

The first four are the register's open "every expression's type is a copy of
its own" (§SW40.6, D692 decided and not built): a type of size s at n nodes
costs n·s. In GHC's bytes they show at 64 and 256, where the sweep's times
needed 1,024 or a timeout. `nesting` `lambda` and `if-chain` grow in a
native build while their front end and passes stay under 6; the native build
runs the binary with the native target's passes, and which of them grows
was not looked into.

**The formatter's native driver:** bytes repeat exactly and grow at 4.0–4.9
per step on every series but `module-mesh` (expected quadratic: 13.6, 15.2)
and `comments` `line`: ×7.3 then ×11.2 in bytes, ×14.1 then ×17.6 in
instructions, 4.80 GB allocated at 16,000, and the driver killed at the 4 GB
cap at 64,000. That is §SW35.3's registered "placing a comment copies its
container's children".

**The formatter on node:** instructions grow at 1.5–5.7 per step, below 4
while startup and the JIT dominate, as in §SG3; 5.7 is `module-mesh`.

A gate started today would have to start with all of these on a recorded
list, as `suites.py` starts with its give-ups, each to be brought down when
its defect is fixed.

### SG6.1 · The compile noise

`survey.py compile` again over `when`, `let` and `literal-items` (seven
series), with `.gren` and the front's stage removed before every repetition.
At `when` `int` 16,000 the front end's three builds allocate 1,527,220,072,
1,527,229,112 and 1,527,212,224 bytes. Over points above the floor:

| stage | metric | points | median | 90th | max |
|---|---|---|---|---|---|
| front | GHC bytes | 33 | 0.01% | 0.01% | 0.02% |
| front | instructions | 33 | 0.98% | 1.54% | 2.85% |
| front | seconds | 33 | 3.00% | 6.45% | 8.43% |
| passes | GHC bytes | 33 | 0.04% | 0.05% | 0.05% |
| passes | instructions | 33 | 0.63% | 1.45% | 2.20% |
| native make | GHC bytes | 27 | 0.00% | 0.01% | 0.01% |
| native make | instructions | 27 | 0.48% | 1.10% | 1.60% |
| formatter, native | bytes | 27 | 0.00% | 0.00% | 0.00% |
| formatter, native | instructions | 27 | 0.08% | 0.72% | 0.87% |
| formatter, node | instructions | 26 | 1.03% | 3.43% | 4.16% |

The front end runs with `-N` and its bytes are steady all the same.

## SG7 · The ported suites

`suites.py` builds 26 suites and runs them on node, five of them on the BEAM
too (31 runs), never natively. None takes a size. The runner's `runs` (100 by default) is
how many inputs a fuzz test draws, and the fuzzers in `gren-lang/test` draw
each input at the same size whatever the count (`Fuzz.array` is
`arrayOfLengthBetween 0 32` on every run), so a suite at 4× the runs is
4× the cases of the same size: linear by construction, whatever a case
costs. A suite could hold its total work to a recorded count, the way it holds
its test count, but that is a check for regressions of any kind, not for
growth, and node's instructions vary by 2–6% (§SG3.1). What the step meant by
"each ported suite at n and 4n" needs the suites' inputs to have a size, which
they do not.

## SG8 · Found on the way

### SG8.1 · The `pushlast` canary is linear on every target

`canary/pushlast` is §AR6's fold of `Array.pushLast`, declared linear and
required to be flagged by `growth-time` on all three targets. Since D703 (the
slice, natively and on JavaScript) and D715 (the BEAM's tree) it is linear on
all three: instructions 3.9–4.6 per step natively, 1.4–1.7 on node, 1.6–3.9 on
the BEAM, and natively 0.04 s at 256,000. The sweep run of it with §SG4's
canary flagged nothing on any target, so `./sweep.py canaries` cannot pass
with it as it is. Since §SW41.7's second step meant to make it linear, its
flags are the wrong way round: it is now a control, which must not be flagged,
holding the slice and the tree, as `nursery-record-control` holds D592.

### SG8.2 · Four probes' keys are sorted below 132,107

`dict-class-key`, `dict-ops` and `set-ops` take their keys from `random i =
modBy 16777213 (i * 127)`, and `dict-build` its `random` order's, which does not wrap until i passes
16,777,213 / 127 = 132,107. Below that the keys are `i * 127`, in ascending
order; above it they interleave. The probes' points at 1,000 to 64,000 are
over sorted input and their points from 256,000 over a different one, so the
step between is not a step in size alone: `remove-asc` allocates 116 bytes
per element at 64,000 and 700 at 256,000, its ×24.1, and the BEAM's ×15.6 is
the same step. Every finding the sweep made on these probes below 256,000 was
on sorted keys.

### SG8.3 · The counter collides with `nursery-record`'s patch

The canary takes `bench/sweep/canaries/d592.patch` back out of `geng.c`, and
its last hunk overlaps `alloc-count.patch`'s change to `write_stats`: with the
counter in, the canary did not build (`2 out of 6 hunks FAILED`). It comes out
of `geng.c` at HEAD. If the counter lands, the canary's patch is made again
over it.

## SG9 · For Gilbert

1. **Should the gate count work instead of time?** That is
   `harness/scaling.py`, the twelfth gate, as D595 planned it, with D595's
   times and RSS replaced by instructions on every target and bytes natively,
   and D595's "fixed defects' probes" widened to every program probe, since
   one run each costs minutes (§SG5). Each series is held at three sizes
   recorded in a table beside it, chosen from a measured run as §SG5 chose
   them, and fails when both steps break the bound (6, 7, 24). Known-open
   steps (D692's and §SW35.3's today, §SG6) are a recorded list, which a step that
   stops breaking the bound asks to bring down. Leaning: yes.
2. **Should the bytes counter land in the runtime?** It is
   `alloc-count.patch`: `allocated_bytes` written by `GENG_NURSERY_STATS`,
   which only a measurement sets, at one addition per chunk. Leaning: yes,
   with D592's canary patch made again over it (§SG8.3).
3. **Should the gate cover the `source` family?** The compiler's stages
   counted by GHC's bytes, and the formatter's two drivers, at three sizes
   from 1,000; a native `geng make` is mostly clang's constant and would need
   the backend's phase split out first. The BEAM's backend was not measured.
   GHC's bytes repeat to 0.05% and the native driver's exactly (§SG6.1).
   Leaning: front, passes and the two formatter drivers; the backends later,
   with the phase split.
4. **The suites (§SG7):** leaning that they stay out of the gate, and that
   step 3's "each ported suite at n and 4n" is withdrawn as unmeasurable as
   written.
5. **The canaries (§SG8.1, §SG4):** leaning that `pushlast` becomes a control
   (`must_not_flag`) and `member-scan` the canary that holds a quadratic on
   every target, with `set-union` `acc-first`.
6. **The probes' keys (§SG8.2):** leaning that the four probes take keys from
   a permutation that is shuffled at every size, with the sweep's results for
   those probes measured again once it changes.

## SG9.1 · The decisions, 2026-10-15

Gilbert took all six leanings.

- **D726**: the gate counts work. `harness/scaling.py`, the twelfth gate,
  replaces D595's times and RSS with instructions on every target and bytes
  allocated natively, over every program probe, each series at three sizes
  recorded beside it and failing when both steps break the bound (6, 7, 24),
  against a recorded list of known-open steps.
- **D727**: the bytes counter lands in the runtime, as `alloc-count.patch`'s
  `allocated_bytes` in `GENG_NURSERY_STATS`, with `d592.patch` made again over
  it (§SG8.3).
- **D728**: the gate covers the `source` family's front end and passes, by
  GHC's bytes, and the formatter's two drivers; the backends wait for their
  phase to be split from clang's and `erlc`'s.
- **D729**: the suites stay out of the gate; step 3's "each ported suite at n
  and 4n" is withdrawn.
- **D730**: `canary/pushlast` becomes a control (`must_not_flag`), and
  `canary/member-scan` with `set-union` `acc-first` hold a quadratic on every
  target.
- **D731**: the four probes of §SG8.2 take keys from a permutation shuffled at
  every size, and are swept again once they do.
