# Scaling sweeps

`docs/m3-sweep.md`: one program shape at sizes growing by a factor of 4, on
native, node and the BEAM (and stock Gren where a probe asks), judged by how
its time and memory grow, not by what they are.

    ./sweep.py canaries                  # the detector, on defects known to be there
    ./sweep.py run [--family F,...] [--probe P,...] [--targets T,...] [--quick]
    ./sweep.py report [RESULTS.tsv] [-v]
    ./sweep.py compare OLD.tsv NEW.tsv

`run` writes `results/<date>-<commit>.tsv`, which is committed (D598), and
prints its flags; `--quick` runs each probe's first three sizes into
`.harness-work/sweep/quick.tsv`, to check the probes themselves. Builds and
generated sources are under `.harness-work/sweep/`, cached by the generated
source and the fork's, this repository's and `core`'s commits.

## What is flagged (§SW2)

| flag | when |
|---|---|
| `mismatch` | the targets' answers at one size differ: a correctness bug |
| `failure` | a crash, a non-zero exit, the memory cap (`cap`) or the timeout |
| `growth-time`, `growth-rss` | the slope of log(time) or log(memory) against log(size) is more than 0.25 above the probe's `expect` on two steps in a row, or on one whose points are both 0.25 s or 64 MB above the empty run; a timeout counts as the timeout's limit, so a step to one has at least that slope |
| `native-larger` | native's memory above its empty run is more than node's above its own, past 16 MB (D596) |
| `native-slower` | native's time above its empty run is more than node's, where either is past 50 ms (D596) |
| `regression` | 1.5× slower than the last results file at the same size |

Time and memory are measured above an empty probe's on the same target (for
`fmt`, a one-declaration input, and the driver's own clock; for `compile`, the
generator's program at size 2), so starting node or the BEAM does not hide a
slope. A point under 30 ms, or 16 MB, is not used for a slope; for `compile`,
under 0.25 s, and a step is steady past 1 s, since a build's time varies by
more than a run's. A series stops growing after a point that fails or takes more than
60 s. Each point is the best of three, or one run past 2 s, each in a systemd
scope with the probe's memory cap.

## A probe

`probes/<family>/<name>/` holds `probe.toml` and, for `kind = "program"`,
`Probe.geng`: a module exposing `run : (String -> String) -> Int -> String`
(or `Task Never String` with `shape = "task"`), whose answer every target but
stock must agree on. The first argument answers a variant's value by its key,
`given "OP"`, and the empty string for a key the series does not have; the
second is the size (D756: two probes read positional variants out of order,
`docs/m3-cost.md` §CO2). Both reach the program as its
arguments after `@sweep`, so one build serves every series and every size, and
no pass can fold them. The driver writes a `Main` for each platform around it.
Stock reads `Probe.gren` if there is one, and otherwise `Probe.geng` with
`modBy` and `remainderBy` made `Math`'s, where stock keeps them; a probe calls
`Math.floor`, `Math.sqrt` and the like by that name on both. The `library`
and `source` families run stock by default (D597); stock's answers are not
compared, since its `String` counts UTF-16 units and its `Int` is not 32 bits.

| key | |
|---|---|
| `expect` | `"1"`, `"nlogn"` or `"2"`: the growth the probe is allowed |
| `sizes` | `[first, ceiling]`, or `[first, second, ceiling]` for another factor |
| `targets` | of `native`, `node`, `beam`, `stock`; default the first three; for `compile`, of the targets below, default all |
| `kind` | `program` (default); `fmt`: `bench/native-fmt`'s two drivers over a generated file; or `compile`: a generated program built for every target (below) |
| `generator` | for `fmt`, the function in `sweep.py` that writes the input: `wide`, `list_items`; for `compile`, one of `source.py`'s |
| `rebuild` | for `compile`: also time a JS `geng make` with nothing changed (`js-make`) and after `Probe` changes (`js-rebuild`) |
| `packages` | for `fmt`, `compiler-common` or `gren-format-lib` at a commit |
| `variants` | `{ KEY = ["a", "b"] }`: one series for each combination |
| `shape` | `"task"` where `run` answers a `Task Never String` |
| `cap` | the memory cap, default `4G` |
| `runtime_patch` | a patch in this directory that natively is taken back out of `geng.c` |
| `must_flag`, `must_not_flag` | a canary's: `{ flag, series, target }`, any key left out matching anything |
| `open_question` | a canary whose answer is not known: reported, not required |

## Compiling: the `source` family (§SW5, §SW30)

A `compile` probe's generator, in `source.py`, takes the size and the series
and answers the modules of a program, `Probe` among them, which exposes the
same `run`. Each point builds that program for every target and times each
build; every target that runs the program is held to one answer, and so are
the two formatter drivers to one output.

| target | what is timed |
|---|---|
| `front` | the JS build up to the front end's Core (`GENG_STAGE_WRITE=front:`) |
| `passes` | the Core passes, from that stage to the passed one |
| `js` | the JS backend from the passed stage; the program is run |
| `native` | `geng make` natively, whole; also `native.bin` (the compiler binary), `native.cc` (clang, Boehm's and the program's) and `native.backend` (the rest: the Geng backend on node) |
| `gcc` | gcc on the same C, beside clang, by `GENG_CC`'s wrapper; its time is taken out of `native`'s, and its failure is its own row |
| `beam` | `geng make` for the BEAM; also `beam.bin`, `beam.erlc` and `beam.backend` |
| `stock` | stock Gren's `gren make` on the same source; the program is run |
| `fmt-native`, `fmt-node` | `bench/native-fmt`'s drivers over the generated modules |

The phases come from wrappers on `GENG_BIN`, `GENG_CC` and `GENG_ERLC`, each
appending its time and peak RSS to a log. A target stops at its first failure
or at a point past 60 s, and a stage takes the stages that read it with it:
`front` stops `passes` and `js`, and `passes` stops `js`. A build or run that
fails keeps the head and tail of what it printed.

## The canaries

`canaries` must say `caught` for every one before a sweep's flags count (§SW3).

| canary | holds |
|---|---|
| `pushlast` | §AR6's fold of `Array.pushLast`: linear on every target since D703 and D715, a control (D730) |
| `set-union` | D577: `Set.union acc x` in a fold is quadratic, `Set.union x acc` is not |
| `dict-union` | D1069: the same of `Dict.union`, which the refinement checker had written three times after D577 (`m4-quadratic.md` §QD5) |
| `nursery-record` | open: `canaries/d592.patch` taken out of the runtime made native larger than node while `pushLast` copied; since D703 it does not (`m3-scaling.md` §SG10.2) |
| `nursery-record-control` | the runtime as it is: native not larger |
| `fmt-wide` | open: the formatter's packages from before D591 and D594, quadratic on both drivers while `pushLast` copied; linear since D703 (§SG10.2) |
| `fmt-wide-control` | the formatter as it is: linear, native not slower |
| `partition` | open: the register says `Array.partition` is quadratic, and nobody has measured it |
| `member-scan` | `Array.member` inside a fold: quadratic on every target, allocating nothing (`m3-scaling.md` §SG4); with `set-union` `acc-first`, the canary that holds a quadratic everywhere (D730) |

Nothing here is a gate: timing is not a pass or a fail (§NA32.6), and the
library family alone takes about two and a half hours (§SW12), and the
source family five and a half (§SW30). It is run on
demand, a whole family or one `--probe` at a time. D595's gate
over the fixed defects' probes comes once step 1 has measured the noise.
