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
| `growth-time`, `growth-rss` | the slope of log(time) or log(memory) against log(size) is more than 0.25 above the probe's `expect` on two steps in a row |
| `native-larger` | native's memory above its empty run is more than node's above its own, past 16 MB (D596) |
| `native-slower` | native's time above its empty run is more than node's, where either is past 50 ms (D596) |
| `regression` | 1.5× slower than the last results file at the same size |

Time and memory are measured above an empty probe's on the same target (for
`fmt`, a one-declaration input, and the driver's own clock), so starting node
or the BEAM does not hide a slope. A point under 30 ms, or 16 MB, is not used
for a slope. A series stops growing after a point that fails or takes more than
60 s. Each point is the best of three, or one run past 10 s, each in a systemd
scope with the probe's memory cap.

## A probe

`probes/<family>/<name>/` holds `probe.toml` and, for `kind = "program"`,
`Probe.geng` (and `Probe.gren` for stock): a module exposing `run : {} ->
String`, whose answer every target must agree on. `SIZE` in the source is the
size, and each key of `variants` is replaced by its value.

| key | |
|---|---|
| `expect` | `"1"`, `"nlogn"` or `"2"`: the growth the probe is allowed |
| `sizes` | `[first, ceiling]`, or `[first, second, ceiling]` for another factor |
| `targets` | of `native`, `node`, `beam`, `stock`; default the first three |
| `kind` | `program` (default) or `fmt`: `bench/native-fmt`'s two drivers over a generated file |
| `generator` | for `fmt`, the function in `sweep.py` that writes the input: `wide`, `list_items` |
| `packages` | for `fmt`, `compiler-common` or `gren-format-lib` at a commit |
| `variants` | `{ KEY = ["a", "b"] }`: one series for each combination |
| `cap` | the memory cap, default `4G` |
| `runtime_patch` | a patch in this directory that natively is taken back out of `geng.c` |
| `must_flag`, `must_not_flag` | a canary's: `{ flag, series, target }`, any key left out matching anything |
| `open_question` | a canary whose answer is not known: reported, not required |

## The canaries

`canaries` must say `caught` for every one before a sweep's flags count (§SW3).

| canary | holds |
|---|---|
| `pushlast` | §AR6's fold of `Array.pushLast`: quadratic on every target |
| `set-union` | D577: `Set.union acc x` in a fold is quadratic, `Set.union x acc` is not |
| `nursery-record` | `canaries/d592.patch` taken out of the runtime: native larger than node |
| `nursery-record-control` | the runtime as it is: native not larger |
| `fmt-wide` | the formatter's packages from before D591 and D594: quadratic on both drivers |
| `fmt-wide-control` | the formatter as it is: linear, native not slower |
| `partition` | open: the register says `Array.partition` is quadratic, and nobody has measured it |

Nothing here is a gate: timing is not a pass or a fail (§NA32.6). D595's gate
over the fixed defects' probes comes once step 1 has measured the noise.
