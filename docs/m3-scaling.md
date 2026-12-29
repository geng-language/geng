# M3 · A scaling gate counted in work: a survey (D725)

Status: **decided 2026-10-15 as the leanings, D726–D731 (§SG9.1), and built
the same day (§SG10): `harness/scaling.py` is the twelfth gate; the survey,
written before anything was built. §SG11 surveys a fix for what the gate
found in §SG10.3, D732, decided as its leanings, D733–D736, and built
(§SG11.7, D737).** §SW41.7's third step: "a scaling gate counted in work rather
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

## SG10 · Built, 2026-10-15

D726–D731 are built, with the runtime, the fork, `core` and the sweep's
probes as at §SG9.1 but for what this section names, measured on the same
machine.

### SG10.1 · The counter, the canaries, the keys

**D727.** `alloc-count.patch` is in `packages/c-backend/runtime/geng.c` as the
survey measured it, embedded into `Geng.C.Runtime`: `GENG_NURSERY_STATS`
writes `young_bytes`, `old_bytes` and their sum with the large and `any`
allocations, `allocated_bytes`. `bench/scaling/alloc-count.patch` is gone.
`bench/sweep/canaries/d592.patch` is made again over the counter: its hunks
are D592's alone, and `nursery-record`'s native build takes it out of `geng.c`
again.

**D730.** `canary/pushlast` expects linear growth and must not be flagged
`growth-time`, holding D703's slice and D715's tree; `member-scan` and
`set-union` `acc-first` are the quadratics the scaling gate must flag, on
every target, by instructions (and `set-union` natively by bytes too).

**D731.** `dict-build`, `dict-class-key`, `dict-ops` and `set-ops` take their
keys from `shuffle`, a permutation of 0 … n − 1 at every size n: an LCG and an
xorshift mixer masked to the next power of two, cycle-walked until the value
falls below n. Geng's `Int` multiplication wraps at 32 bits on every target
(`Math.imul` on JavaScript), so the keys are the same everywhere. The sweep
ran the four probes again
(`bench/sweep/results/2026-10-15-shuffled-keys.tsv`, `./sweep.py run --probe
dict-build,dict-class-key,dict-ops,set-ops`): 30 flags, of which 3 are
failures, all on stock Gren, which times out at 256,000 on `dict-ops` `keys`
and `values` and `set-ops` `toArray`, where the fork runs all three in 4.1–5.4
s natively at 4,096,000. The other 27 are `growth-time` past n log n: natively
on 17 series at slopes 1.40–1.51 from 1,024,000 to 4,096,000, on the BEAM on
`dict-build` `string,random` and `dict-ops` `remove-asc`, and on stock on
eight, the three that time out among them. Against the old keys, which above 132,107 still came in 31 rising
runs, `set-random` natively takes 4.05 s at 4,096,000 where it took 0.645:

| `set-ops` `set-random` | 1,024,000 | 4,096,000 | instructions, 4,096,000 ÷ 1,024,000 |
|---|---|---|---|
| native | 0.58 s (old keys 0.200) | 4.05 s (old 0.645) | ×4.19 |
| node | 1.36 s (old 0.835) | 7.99 s (old 2.99) | |
| stock | 3.52 s (old 2.20) | 22.0 s (old 7.89) | |

The instructions natively grow ×4.19 a step where the time grows ×6.0, so the
work is n log n and the rest is the memory a random walk of a tree that size
misses in: the slopes the sweep flags are of time, and the scaling gate, which
counts instructions, passes every one of these series. The old keys measured
the trees on input the caches favoured; these are what a user's unsorted keys
cost.

### SG10.2 · What D703 spent

The program a canary runs has to show its defect, and D703 (`Array.pushLast` a
slice, no copy) took the copy out from under three of them.

- `pushlast` (§SG8.1), now the control D730 made it.
- `nursery-record`: with `d592.patch` taken out its native memory is 7.7–7.8
  MB at 1,000 to 16,000, against node's 54–58, so `native-larger` is not
  flagged. Its records were large because the fold copied the array into each,
  and the copies were what D592's old-allocation budget collected. A version
  copying with `Array.reverse (Array.pushLast …)` was tried and flagged
  nothing either: the probe and its control both take 0.52 s and 22 MB at
  16,000. The canary is `open_question` until a program that shows D592 is
  found.
- `fmt-wide`: the formatter's packages from before D591 and D594, quadratic on
  both drivers while `pushLast` copied, are linear on both since D703. The
  formatter's quadratic that is still open, §SW35.3's comment placement, is
  held by the scaling gate's known-open list instead. The canary is
  `open_question` too.

`./sweep.py canaries` passes, with these two reported as open.

### SG10.3 · Every minor collection scans the whole stack

The gate found five series of the `source` family whose native formatter
grows in instructions past the bound while its bytes grow linearly: `nesting`
`array`, `lambda` and `parens`, `type-depth`, and `comments` `nested`. All five
nest, and the formatter recurses as deep as the nesting. A minor collection
scans the C stack for roots, all of it, so a recursion of depth d that
allocates in proportion to d runs d / (nursery size) minors over a stack of
depth d, d² in all, however little each frame holds. With a nursery of 64 MB
(`GENG_NURSERY=67108864`) on `nesting` `parens`, the bytes are the same to the
byte and the instructions fall to a fifth:

| `nesting` `parens`, native formatter | instructions | bytes | minors |
|---|---|---|---|
| 1,024, default nursery | 773,186,569 | 128,459,912 | 30 |
| 1,024, 64 MB | 163,952,165 | 128,459,944 | 1 |
| 4,096, default nursery | 9,738,097,175 | 911,031,376 | 217 |
| 4,096, 64 MB | 1,721,282,450 | 911,031,320 | 13 |

The step from 1,024 to 4,096 is ×12.6 in instructions with the default
nursery and ×10.5 with 64 MB, so the stack scan is most of the cost but not
all of it; the rest was not looked into, nor were the other four series run
with the large nursery. Their steps past the bound, as the gate judges them:
`array` [7.21, 8.44], `lambda` [6.6, 6.96], `parens` [8.62, 7.03],
`type-depth` [8.21, 7.77], `comments` `nested` [17.53, 7.94] (bytes [3.99,
4.0]). A fix is the runtime's: a scan that stops at the stack it scanned last
time, as a generational stack barrier does, or roots kept off the C stack.
It is registered, and the five are on the gate's known-open list until then.

### SG10.4 · The gate

`harness/scaling.py` (`harness/README.md`, "How work grows") is the twelfth
gate. It builds every program probe as the sweep does, and its three empty
baselines, and runs each series once at the three sizes `harness/scaling/
sizes.tsv` records, n, 4n and 16n, under `perf stat -e instructions:u`. The
count it judges is a point's work above the baseline (the empty probe; for
the `source` family the build of size 2; for a `fmt` probe its size-1 input).
A step's ratio is scaled to a step of 4, and the series is flagged when both
steps break 6, 7 or 24 for linear, n log n and quadratic. Natively it judges
bytes allocated as well as instructions. The `source` family is built as the
sweep's `compile` kind builds it, the front end with `GENG_STAGE_WRITE` and
the passes reading that stage back, each counted by the Haskell binary's own
bytes (`GHCRTS=-t` through a `GENG_BIN` wrapper), and the formatter's native
and node drivers counted on the generated tree, natively by instructions and
bytes, on node by instructions.

`harness/scaling/expected.tsv` lists the flags the gate must raise, each with
its reason: the two canaries' seven rows (D730), D692's three, §SW35.3's two,
and §SG10.3's five. A flag not on the list fails the gate as too steep; a
listed flag not raised fails it too, asking for the row to come down; so does
a series with no recorded sizes, and any failed point or build.

`./harness/scaling.py measure` runs every series at every declared size until
a point passes `--stop` seconds, and `choose` picks the sizes from that run
into `sizes.tsv`: the largest three declared sizes in a row whose largest
point takes 0.5 s (2 s for the front end and the passes), where for the
front end and the passes the smallest point's bytes also stand 1% above the
baseline's. A series with no such three sizes is recorded `-` and is not
judged. 30 are: 24 of the `source` family's front-end and passes series,
which do not have three sizes inside both conditions, four of its formatter
drivers' (`comments` `nested` and `nesting` `lambda` on node, `let`
`sequence` on both), and `array-forked`'s two `node` series.

Run alone with `-j 4` it took 411 s, judging 1,377 counts over 936 series and
raising the 17 expected flags. The first run failed on one series,
`nursery-record` natively, which had no recorded sizes: the run that chose
them had built it before `d592.patch` was made again. Measured and recorded,
it passes. Beside the other eleven gates (`./harness/gates.py`, 2,896 s in
all, `run` the longest at 2,841 s) it took 1,279 s and judged the same counts
to the same verdicts but one: `type-depth`'s front end at 4,096 was killed by
the probe's 4G memory cap. Its `GHCRTS=-t` line says 4,039 MB in use, a
copying collector over 2.0 GB of residency, so it had passed alone by a few
megabytes; the probe's cap is 8G now. And `member-scan` on node, which must
be flagged, stepped [7.63, 8.49] alone and [6.53, 8.67] in a later run from
1,000: node's instructions there still carry the JIT's constant (×7.4 from
1,000, ×8.4 from 4,000, ×12.4 from 16,000). Its sizes start at 4,000 now,
where the chooser takes 4,000 to 64,000 on node (64,000 takes 2.5 s, past
the 0.5 s point, so it is the smallest three) and the steps are [8.42,
12.42]. The closest a judged series came to its bound without being on the list
were two linear ones with one step past 6, which is not a flag: `arity`
`annotated` on the native formatter [5.29, 6.47] and `nesting` `record` on the
native formatter [5.25, 7.73]. They are where a noisier machine would first
fail. No other linear or n log n series has both steps above 5.17 but
`set-union` `acc-second` natively, [6.23, 5.33] against 7.

Only the native formatter shows §SW35.3: `comments` `line` steps [14.01,
17.7] in its instructions and [7.34, 11.19] in its bytes, and [2.6, 1.9] in
node's instructions at the same sizes, 1,000 to 16,000, the largest 2.4 s.
Why node's driver does not grow was not looked into; it is registered.

D729: the suites are not in it.

## SG11 · A fix for the stack scan: a survey, 2026-10-15 (D732)

§SG10.3 registered that the native formatter costs d² on nesting of depth d,
since every minor collection scans the whole C stack, and named two fixes: a
scan that stops where the last one did, as a stack barrier does, or roots kept
off the C stack. Gilbert asked for a fix to be surveyed. This section
measures where a minor collection's instructions go on a deep stack, and four
changes to the runtime that remove the d², each a patch to
`packages/c-backend/runtime/geng.c` in `bench/scaling/stackscan/`, none
applied. `bench/scaling/stackscan/stackscan.py` builds the native formatter
driver once and compiles its C again with each patch, as `sweep.py`'s
`repatch_runtime` does, and runs it under `perf stat -e instructions:u` with
`GENG_NURSERY_STATS`; its runs are `bench/scaling/results/2026-10-15-
stackscan-*.tsv`. Measured on the machine of §SG1, with the fork at
`5b8de21e`, `core` at `b1a8cfc`, `gren-format-lib` at `84173ea` and this
repository at `1f0f630e`. D732 is this survey; nothing in it is decided.

### SG11.1 · What was asked, and what was found

1. **The stack scan is not the cost.** On `nesting` `parens` at 4,096, with
   the default nursery, `consider_range`, the scan of the stack and of every
   live `ANY` object, is 2.5% of the run's instructions. A minor's stack is at
   most 2.66 MB there, and D561's nursery already makes its budget at least as
   large as the roots it scanned last (§MM12, "the budget is at least as large
   as the stack it scanned last"), so the scan alone is bounded by what the
   program allocates. The register's two fixes are aimed at the 2.5%.
2. **The cost is the pinned objects, done again at every minor.** A frame's
   pointer pins the young object it falls in; its chunk is kept with every
   other object in it made a filler, one filler for each; and the next minor
   walks every kept chunk from its start, header by header, twice (pinning,
   then `neutralize`), with a binary search for each object in the second
   walk, and sorts every candidate word with `qsort`. A recursion d deep holds
   pointers into d's worth of chunks, so each minor walks more of them, and
   the minors grow with what is allocated: d², which the budget's rule does
   not bound, since it counts only the words scanned. At 4,096 a minor walks 760,000 headers over 367 kept chunks and
   sorts 31,500 candidates to pin 8,400 objects; `minor_scan` is 60.8% of the
   instructions and the sort 25.4%.
3. **Two changes take most of it** (§SG11.3). `merge.patch` makes a run of
   unpinned objects and fillers one filler, so a kept chunk walks in as many
   steps as it has pinned objects: 9.74 billion instructions become 5.77.
   `bitmap.patch` replaces the sort with a bit per word of the reservation, a
   chunk walked only to its last marked word, and `neutralize` taking the
   pinned list in order instead of searching it: 2.63 billion, a quarter of
   today's, at 16,384 29.5 billion where today's runtime takes 159.5 (3.3 s
   where 13.5). The GC's instructions per byte allocated grow by ×1.4–3.2
   over each series' last 4× step today, and by ×1.1–1.8 with it.
4. **A minor scans 1.17 MB of Boehm's own tables.** The program's statics
   are every writable segment of the executable, and Boehm is linked into it:
   `GC_arrays` is 1,165,824 of the 1,356,336 bytes, scanned at every minor
   for pointers into the nursery it never holds. `statics.patch` cuts it out.
   On ordinary work this is the largest of the changes (§SG11.4).
5. **What is left of the growth past the gate's sizes is the formatter's
   own.** With a 400 MB nursery, at most four minors, `nesting` `array`
   steps ×8.8 from 1,024 to 4,096 and `type-depth` ×8.2: `exprAlwaysBreaks`
   (`gren-format-lib`'s `InsertExpressions`, a full-tree recursion called at
   every level) goes from 51 to 799 million instructions and
   `Array.findFirst`'s helper from 28 to 469. It is the library's d², not the
   runtime's, and is registered.
6. **A budget that counts the pinned objects makes the bound the runtime
   promises true.** With Boehm's tables cut out, a minor's fixed cost falls,
   and `comments` `nested` flags again on the gate's steps (18.82, 6.14): its
   minors pin 247,000 objects each on average at 64,000, scanned at every
   minor, and the budget's rule does not count them. `statics-pinned.patch`
   counts the bytes of the pinned objects with the roots in the budget, and
   the five series pass, `nesting` `array` closest to the bound at 5.91 and
   5.98.

### SG11.2 · Where a minor's instructions go

`nesting` `parens`, the native formatter with today's runtime. The counts
per minor are from a build of it with counters added to `GENG_NURSERY_STATS`
for the survey (walked headers, candidates, kept chunks, the stack's depth),
which are in none of the patches; the shares from `perf record` of
user-space instructions.

| | 1,024 | 4,096 |
|---|---|---|
| instructions | 773 million | 9,736 million |
| minors | 30 | 217 |
| largest stack scanned | 0.67 MB | 2.66 MB |
| statics scanned at each minor | 1.36 MB | 1.36 MB |
| headers walked, per minor | 302,000 | 760,000 |
| candidates sorted, per minor | 12,700 | 31,500 |
| objects pinned, per minor | 3,300 | 8,400 |
| kept chunks, per minor | 143 | 367 |

At 4,096: `minor_scan` 60.8% (the chunk walks inlined in it), the sort
25.4% (`by_address` 11.8%, glibc's merge sort 8.2%, its `memmove` 5.4%),
`consider_range` 2.5%, the formatter's own code the rest. Inside
`minor_scan` the hottest lines are `body_of` in the pinning walk (16% of it)
and in `neutralize` (15%), and the binary search `neutralize` makes for each
object (10%). Every object pinned is also scanned again, though its
children were promoted at the minor that first pinned it, since a write
into a young object is not remembered and a pinned object is young.

### SG11.3 · The patches

Each patch holds the one above it: `merge`, then `bitmap` (merge and the
bit set), then `statics` (`bitmap` and Boehm's tables cut out, their size
given by `-DGENG_GC_ARRAYS_SIZE`, which `stackscan.py` reads from `nm`), and
`statics-pinned` (`statics`, with the pinned objects' bytes counted with the
roots in the budget). `budget4` (`bitmap`, budget four times the roots) and
`statics-budget4` were measured as the blunt form of the last. The
formatter's report is the same from every variant at every point, and the
bytes allocated differ by at most 31,258 of 854 million (`budget4`,
`lambda` at 1,024).

The gate's steps, at the sizes `harness/scaling/sizes.tsv` records (n, 4n,
16n; work above size 2), with the bound 6 that both must break:

| series (sizes) | today | `merge` | `bitmap` | `statics` | `statics-pinned` |
|---|---|---|---|---|---|
| `nesting` `array` (64) | 7.21, 8.45 | 6.40, 6.47 | 5.51, 5.62 | 5.91, 5.98 | 5.91, 5.98 |
| `nesting` `lambda` (16) | 6.61, 6.96 | 6.23, 5.58 | 5.49, 4.99 | 5.73, 5.14 | 5.75, 5.15 |
| `nesting` `parens` (64) | 8.52, 7.05 | 8.00, 5.77 | 6.43, 4.92 | 6.52, 4.91 | 6.51, 4.92 |
| `type-depth` (64) | 8.21, 7.78 | 7.62, 5.95 | 6.35, 5.34 | 6.74, 5.44 | 6.75, 5.47 |
| `comments` `nested` (1,000) | 17.50, 7.96 | 17.52, 7.50 | 17.26, 5.70 | 18.82, 6.14 | 18.79, 3.78 |

`budget4` flags `comments` `nested` (11.00, 7.12) and `statics-budget4` does
not (19.51, 4.34). `comments` `nested`'s first step is a minor collection
starting: one at 1,000, five at 4,000; with a 400 MB nursery the series is
4.00 a step.

The instructions at the largest size measured, one 4× past the gate's:

| series, size | today | `merge` | `bitmap` | `statics` | `statics-pinned` |
|---|---|---|---|---|---|
| `nesting` `array`, 4,096 | 15,442 M | 7,877 M | 4,114 M | 3,887 M | 3,928 M |
| `nesting` `lambda`, 1,024 | 10,633 M | 5,627 M | 3,514 M | 3,144 M | 3,131 M |
| `nesting` `parens`, 4,096 | 9,736 M | 5,772 M | 2,630 M | 2,215 M | 2,248 M |
| `type-depth`, 4,096 | 44,696 M | 25,746 M | 14,535 M | 13,555 M | 13,362 M |
| `comments` `nested`, 64,000 | 16,643 M | 15,369 M | 7,960 M | 8,522 M | 5,685 M |
| `nesting` `parens`, 16,384 | 159,470 M | 82,570 M | 29,450 M | 25,710 M | 25,250 M |

The GC's instructions per byte allocated, the run less the same run with a
400 MB nursery, from the smallest of each series' four sizes to the largest:
today 0.73 → 9.75 (`parens`) to 2.29 → 48.98 (`comments` `nested`); with
`bitmap` 0.56 → 1.95 and 1.49 → 22.68; with `statics-pinned` 0.31 → 1.53 and
1.21 → 15.79. Over the last 4× step alone it grows ×1.4–3.2 today, ×1.1–1.8
with `bitmap` and ×1.2–1.8 with `statics-pinned`; the first steps grow
everywhere, since at the smallest sizes there are one or two minors. What
still grows is the roots scanned while the stack is smaller than
the budget, and Boehm's major collections over a heap that grows with the
input (`type-depth` keeps 300 MB at 4,096).

Not built: a stack barrier or roots off the C stack, since after `bitmap`
`consider_range`, the scan of the stack and of `ANY` objects, is 5.5–7.8% of
the instructions at the largest sizes; and leaving out a pinned object whose children are all
old, which needs the barrier to remember writes into a pinned chunk, since
a pinned object is young and a write into it is not remembered.

### SG11.4 · On ordinary work

`bench/native-fmt`'s input, `core`'s and the compiler's sources (76 files,
1.43 MB), five runs of each, median:

| runtime | instructions | seconds | minors |
|---|---|---|---|
| today | 21.11 billion | 1.50 | 1,836 |
| `merge` | 18.98 billion | 1.33 | 1,836 |
| `bitmap` | 17.87 billion | 1.30 | 1,836 |
| `statics` | 14.41 billion | 1.13 | 1,836 |
| `statics-pinned` | 14.41 billion | 1.13 | 1,836 |
| `budget4` | 16.60 billion | 1.24 | 1,399 |
| `statics-budget4` | 14.39 billion | 1.13 | 1,836 |

Every variant prints the same report, and Boehm's heap ends at 50 or 59 MB in
every one of them, from run to run. The stack is shallow here, so the budget
rules change nothing once Boehm's tables are out of the roots (`budget4`
alone is four times roots that are mostly those tables). So the formatter
over real sources runs 32% fewer instructions and 25% less time with the
three changes, and cutting Boehm's tables out is half of that.

### SG11.5 · What is not known

- **Correctness beyond the formatter.** The variants print the formatter's
  report on every input here, and `statics` built with
  `-DGENG_GC_STRESS=1000` formats `core`'s 50 files to the same report as
  today's runtime built the same way, exit 0, in 1,233 s against 1,216; with
  `nesting` `parens` at 64, `type-depth` at 64 and `nesting` `lambda` at 16
  too. None has been through `./harness/native.py`, `./harness/embed.py` or
  `run.py`'s `geng-c-gc`. Leaving `GC_arrays` out rests on Boehm holding no
  pointer into the nursery in it: its free lists and heap tables point into
  Boehm's heap, its root table at address ranges, and the nursery's chunks
  reach Boehm only through `push_nursery`, onto the mark stack, which is not
  in `GC_arrays`. The objects pinned with and without it are the same in
  number on every input below 4,096 where the minors are; at 4,096 they
  differ by 110 of 2.26 million (`array`) and 1 of 1.83 million (`parens`),
  as two builds of `bitmap` itself differ, 2,260,261 against 2,260,371, from
  what the stack holds.
- **The size of `GC_arrays` in a build.** The prototype takes it from `nm`.
  The runtime would take it from Boehm's own header: a line compiled with
  `private/gc_priv.h` beside `gc.o`, `size_t geng_gc_arrays_size = sizeof
  GC_arrays`, in the executable's runtime and in a library's (§EM16), whose
  statics are its `.so`'s.
- **Any other program.** Only the formatter was measured. The sweep's
  program probes and the self-compile were not.

### SG11.6 · For Gilbert

1. **Land `merge` and `bitmap`?** They are the defect's fix: the five series
   pass the gate's bound and come off `expected.tsv`, the GC's instructions
   per byte stop growing with the depth, and ordinary work loses 15% of its
   instructions. Leaning: yes, through every gate.
2. **Cut Boehm's tables out of the statics?** 1.17 MB scanned at every
   minor for nothing, 32% of ordinary work's instructions with the others.
   Leaning: yes, the size from Boehm's header, with `GENG_GC_STRESS`, the
   embed gate and `geng-c-gc` as its test.
3. **Count the pinned objects in the budget?** It is what makes the
   promise in §MM12's comment, that a collection scans no more than the
   program allocates before the next, hold for pinned objects too; without
   it the third change flags `comments` `nested` again. A larger multiplier
   (`budget4`) trades the nursery's memory for fewer minors and is not
   needed for the bound. Leaning: yes, at one times; no multiplier.
4. **`exprAlwaysBreaks`'s d²** is `gren-format-lib`'s, registered on its
   own; nothing here waits on it.

The steps, if all four are taken: land the three patches as one runtime
change, embedded with `./harness/native.py --embed` and built into the fork;
take §SG10.3's five rows off `expected.tsv` and choose their sizes again;
all twelve gates but `fmt-fuzz`.

## SG11.6.1 · The decisions, 2026-10-15

Gilbert took all four leanings.

- **D733**: `merge` and `bitmap` land: a run of unpinned objects and
  fillers in a kept chunk is one filler, and the candidates are a bit per
  word of the reservation, each chunk with one walked once, to its last
  marked word, in address order, which `neutralize` takes in order.
- **D734**: Boehm's tables are cut out of the statics a minor scans, their
  bounds exported by `geng_gc.c`, Boehm's own translation unit, as
  `geng_gc_tables_low` and `geng_gc_tables_high` (`&GC_arrays` and its
  `sizeof`), in an executable's Boehm and a library's alike.
- **D735**: the budget counts the bytes of the objects a minor pinned with
  the roots it scanned, at one times; no multiplier.
- **D736**: `exprAlwaysBreaks`'s d² is `gren-format-lib`'s and is registered
  on its own.

## SG11.7 · Built, 2026-10-15

D733–D735 are one change to `geng.c`, with `geng_gc.c`'s two bounds,
embedded by `./harness/native.py --embed` and built into the fork. The
formatter's driver built fresh counts what `statics-pinned` counted:
`nesting` `parens` at 4,096 2,247,927,710 instructions, `comments` `nested`
at 16,000 1,071,336,464. The patches in `bench/scaling/stackscan/` are to
`geng.c` as at `1f0f630e` and no longer apply; `stackscan.py build` fails on
them.

§SG10.3's five rows are off `expected.tsv`. `choose` moved two sizes, both
the formatter's: `nesting` `parens` from 64 to 256 and `record` from 16 to
64. At the gate's sizes the five steps are now:

| series | sizes | steps |
|---|---|---|
| `nesting` `array` | 64, 256, 1,024 | 5.92, 5.98 |
| `nesting` `lambda` | 16, 64, 256 | 5.75, 5.15 |
| `nesting` `parens` | 256, 1,024, 4,096 | 4.93, 7.30 |
| `type-depth` | 64, 256, 1,024 | 6.75, 5.47 |
| `comments` `nested` | 1,000, 4,000, 16,000 | 18.81, 3.78 |

**One new flag, D737.** `depth/alloc-recursion` `array` flagged at 7.76 and
7.78 against 6. That probe keeps a young array alive on every frame, so every
one of them is pinned. Under D735 the budget grows with the pinned bytes, so
the minors fall about ×3 apart in depth, and each walks every pinned frame.
The total is linear, but the instructions per frame saw up and down with
where the last minor fell. They were measured at each size, on the new
runtime and on `1f0f630e`'s:

| frames | 1M | 1.25M | 2M | 3.2M | 4M | 8M | 10M | 12.8M | 16M |
|---|---|---|---|---|---|---|---|---|---|
| instructions a frame, D733–D735 | 208 | 416 | 289 | 210 | 403 | 240 | 208 | 385 | 323 |
| instructions a frame, `1f0f630e` | 835 | 684 | 944 | 1,256 | 1,020 | 1,076 | 877 | 1,382 | 1,121 |

The new runtime is 2.7–4× faster at every size (16M: 5.18 billion
instructions against 17.94). The probe's sizes were 1M, 2M and 16M, so the
gate stepped it by 2×, and its points fell on a trough, a middle and a peak:
×2.78 a doubling, 7.76 scaled to a step of 4. **D737**: the probe steps by
4×, sizes 1M, 4M and 16M, and every series of the probe is chosen again at
1M (`none` was at 4M). It steps 7.77 and 3.22 and passes. A step is then
twice as long as the saw's ×2 swing, but a later change could still line up
two peaks. What would end the saw, a minor that does not walk pinned objects
with no young pointer, is registered.

The gates, all but `fmt-fuzz` (no syntax changed), beside each other before
D737: eleven of twelve pass in 3,136 s, `run`'s 3,264 case-runs with 47
recorded diverges, `suites` 31 of 31, `core-golden`'s 182 items unmoved,
`fmt` changing no Core, `embed` 129 pass and 7 skip, `native` 11 programs
under clang, gcc and UBSan, and `beam`, `cache`, `wire`, `proto` and
`resolve`. `scaling` failed on `alloc-recursion` and on `type-depth`'s
`passes` at 1,024, a timeout. That point takes 61 s alone against the
120 s limit and passes alone. After D737, `scaling` alone passes: 937 series,
1,379 counts judged, its 12 expected flags, in 521 s.

The saw lined up two peaks on 2026-10-16, on `type-depth`'s `fmt-native`
instructions after compiler-common's parser fixes: D739 puts that series on
`expected.tsv` (`m3-sweep.md` §SW42), the gate's thirteenth expected flag. D742
took it off the same day, once D741 took `exprAlwaysBreaks`'s d² out from under
it (§SW43).

On 2026-10-24 D903, under which an older builder keeps the handles written
after it alive, moved where `comments` `nested`'s collections fall on
`fmt-native`: 23.65 and 6.97 at 1,000, seven of Boehm's collections at
16,000 where there were five, and the same seven at 64,000, where it takes
fewer instructions than before. The first step is the one above, minor
collections starting, so the series now starts at 4,000 (`sizes.tsv`), and
passes at 6.95 and 2.88 (`m4-puritty.md` §VA10). `canaries/d592.patch`'s
last hunk is written again over D903's `minor_scan`.

## SG12 · The BEAM counted on one scheduler (2026-10-25, D947)

From `open-items.md`: run alone over one build, `array-builder-hint`'s
`ELEM=string` `exact` and `huge` series flagged or not from run to run on the
BEAM, a first step of `inf` among them, and `core-loops`' `array-remove-front`
and `inspect-nested` once each (`m4-own.md` §OW21). A count is meant to repeat
(§SG3.1).

**What moved was the baseline.** In the failing gate the empty program
counted 1,082.0M instructions and `string` `huge` at its smallest size, 4,000,
counted 1,018.1M, less than the empty program: no work above the baseline at
the smallest size, so `ratio` answers `inf`. The gate ran the escript with no
`ERL_FLAGS`, so the VM started a scheduler for each of the host's 32 hardware
threads, and a scheduler with nothing to do spins before it sleeps, in user
space, which `instructions:u` counts. How long it spins depends on what else
the host is running. Eight runs each, the empty program and the 4,000 point:

| flags | host | empty program | `string` `huge` 4,000 | work |
|---|---|---|---|---|
| none (32 schedulers) | idle | 1,079.9–1,103.0M | 1,105.8–1,150.5M | 2.9–70.6M |
| none (32 schedulers) | 24 busy loops | 959.7–975.1M | 1,006.7–1,046.8M | 31.6–87.1M |
| `+sbwt none +sbwtdcpu none +sbwtdio none` | idle | 811.6–813.6M | 849.0–853.0M | 35.4–41.4M |
| the same | 24 busy loops | 811.9–854.2M | 849.6–861.1M | −4.6–49.2M |
| `+S 1` and the same | idle | 775.6–775.8M | 812.4–812.6M | 36.6–37.0M |
| `+S 1` and the same | 24 busy loops | 776.0–779.0M | 812.4–824.4M | 33.5–48.4M |
| `+S 1` and the same | 31 busy loops | 776.3–779.2M | 813.4–815.8M | 34.2–39.5M |

The probe's work at 4,000 is 37M instructions, and the default VM's own count
moves by 140M with the load. One dirty CPU and one dirty I/O scheduler
(`+SDcpu 1 +SDio 1`), one async thread (`+A 1`) and `+swt very_low` on top of
`+S 1` were measured the same way and narrowed nothing.

**D947 · A BEAM program whose instructions are counted runs on one scheduler
that does not spin**: `ERL_FLAGS="+S 1 +sbwt none +sbwtdcpu none +sbwtdio
none"`, `sweep.BEAM_COUNT_ENV`, set by `harness/scaling.py`'s `count` for the
`beam` target and by `bench/scaling/survey.py`. It changes what is counted and
not the program: the probes' work runs on one scheduler as it did on one of
32, and what is left out is idle schedulers' spinning. Timing (`bench/sweep`)
is unchanged.

**After.** The empty program is 775.6M. `string` `huge` is 36.8M, 145.3M and
659.0M above it at 4,000, 16,000 and 64,000, steps of 3.95 and 4.54. The gate
passes: 989 series, 1,523 counts judged, its 87 expected flags, no failure,
in 516 s where it took 1,301 s, the BEAM's points no longer spinning on 32
threads each beside the others. `array-builder-hint` and `core-loops` on the
BEAM alone, three times at `-j 8`: no failure in any. `sizes.tsv` is unchanged.

## SG13 · A zero count once, under the whole gate run (2026-11-12)

In a full run of the gates (`gates.py`, every gate but fmt-fuzz, 44 jobs
over 32 cores), the gate failed one series: `source/exposing -
native-bin allocated at 1000: inf, 8.44 (bound 6)`. An infinite first
ratio is a count of zero at the smallest size, which no compiled program
allocates, so the reading, not the program, was wrong. The same probe run
alone straight after (`scaling.py --probe exposing`) read 4.15 and 4.13,
and every other series of the run passed. The change under test touched
only `Os.File` (§OS35), which the probe's program does not import. Seen
once; not chased. If it comes again, the place to look is how
`native-bin allocated` is read back when the machine is loaded.

## SG14 · A probe's own cap: `canary/remembered-pinned` natively from 16,000 (2026-12-11, Dnene153)

**Dnene153: a probe may give a target its own cap on the largest point's
time (`chosen_seconds` in `probe.toml`), and `canary/remembered-pinned`
gives native 5 s, so its native series start at 16,000 and not 8,000.**

The gate failed `canary/remembered-pinned`'s native instructions after
`m3-remset.md`'s Dnene151 (a full collection after a minor), though no size
got slower. Counted at each size, `ANCHOR=free`:

| n | Dnene150 | Dnene152 |
|---|---|---|
| 8,000 | 1,209 M | 812 M (−33%) |
| 16,000 | 6,534 M | 4,513 M (−31%) |
| 32,000 | 29,853 M | 22,317 M (−25%) |
| 64,000 | 130,060 M | 103,119 M (−21%) |

The smallest size gained the most, so the gate's step from it is steeper:
scaled to a step of 4, 31.6, 27.4 and 17.8 from 8,000 up (`ANCHOR=pinned`
29.5, 28.1, 16.3), where the bound for a quadratic probe is 24. Dnene150
was already at the bound: 20 to 26 from 8,000, flagged in one run of three.
Its full collections, not its copying, grow faster than n² at these sizes
(Dnene152: 142, 691, 2,850 and 7,427 from 8,000 to 64,000, a minor's end
nearly every time), since Boehm's trigger counts the live heap plus fixed
roots and the live heap overtakes the roots only from about 32,000; the
step falls toward 16 past it.

Native's three sizes at the 0.5 s cap were already the fallback, the
smallest three, since 32,000 takes 0.9 s. A start of 16,000 takes 4.2 s at
64,000, so the probe's native cap is 5 s; node keeps the target's own cap
and 8,000, where it is not flagged (9.3 and 70.5, and from 16,000 it would
be: 70.5 and 29.1). Measured (`scaling.py measure`, then `choose --merge`)
and run three times: native steps from 16,000 of 24.5 to 29.9 and then 15.9
to 21.1, not flagged under the two-step rule; node as before. The gate
runs about 10 s more of points. Judging the probe's native series on its
allocated bytes alone would have held the copying and dropped the
collector's instructions, which the gates count; it is not done.

## SG15 · The front end and passes counted in a native driver (2026-12-26, on nene)

`front` and `passes` counted the Haskell binary's bytes (D728), and
`native-bin` the same in a native build. The front end and the passes are in
Geng now, so a native driver of both is counted in their place, and `native-bin`
is `native-passes`: `m4-self-host.md` §SH76, Dnene227, Dnene231.

## SG16 · One `native-make` run three times too dear, once (2026-12-29)

After the Haskell was removed (`m4-self-host.md` §SH94), one full run failed
one series: `source/exposing - native-make instructions at 4000: 6.02, 9.61
(bound 6)`. The build of 64,000 names took 615 G instructions and 38 s, and
the one of 16,000 names 93 G. Every other reading of them is 212 G and 69 G:

| where | readings of 64,000 | instructions |
|---|---|---|
| that run of the gate | 1 | 615 G |
| the gate again, whole | 1 | 212 G |
| the probe alone | 4 | 212 to 213 G |
| beside 28 busy loops, and with 1 or 4 collector threads | 6 | 212 to 224 G |
| eight at a time | 48 | 212 to 213 G |

So neither a loaded processor nor the collector's threads do it, and the cause
is not known. The two builds were in the same run, so a cause of that run's own
is likelier than chance in the build. The gate kept no other count of
`native-make`, since it was written for a compiler on node. It now records
what the build allocates and promotes and its minor collections: 36.4 GB, 2.28
GB and 7,898 for 64,000 names. If it comes again, those say whether the
compiler did more work or the same work at a higher price.
