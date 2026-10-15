# Counting work: step 3's survey

`docs/m3-scaling.md` (D725): what a scaling gate counted in work rather than
time would measure, and how steady each count is. Nothing here is a gate.

    ./survey.py run [--family F,...] [--probe P,...] [--targets native,node,beam] [--reps 3] [--stop 4.0] [--out F.tsv]
    ./survey.py compile [--probe P,...] [--reps 3] [--stop 8.0] [--out F.tsv]
    ./survey.py report F.tsv
    ./analyze.py native.tsv node.tsv beam.tsv

`run` builds a `kind = "program"` sweep probe the way `bench/sweep/sweep.py`
does and runs each series at each declared size `--reps` times, in a capped
scope under `perf stat -e instructions:u`, natively with `GENG_NURSERY_STATS`
set, until a point is slower than `--stop` seconds. `compile` builds a
`source` probe's generated program at size 2 (the baseline) and at each size,
the front end and the passes as the sweep's stages, a native `geng make`, and
the formatter's two drivers, counting the Haskell binary's bytes allocated
through a `GENG_BIN` wrapper that runs it with `GHCRTS=-t`. Each repetition
builds from nothing: the project's `.gren` is removed first. Results go to
`.harness-work/scaling/` by default.

The native bytes count is the runtime's own since D727 (§SG10):
`GENG_NURSERY_STATS` writes `allocated_bytes`, and `alloc-count.patch`, which
the survey applied and took out, is gone. The gate built from this survey is
`harness/scaling.py`.

`results/` holds the survey's own runs, which §SG3–§SG6 are read from.

`stackscan/` is §SG11's survey of a fix for §SG10.3, the native minor
collection's cost on a deep stack: six patches to the runtime's `geng.c`,
none applied, and `stackscan.py`, which builds the native formatter driver
and a variant of it for each patch and runs §SG10.3's five series, two deeper
points and `bench/native-fmt`'s sources through them
(`results/2026-10-15-stackscan-*.tsv`). The patches are to `geng.c` as it
was at `1f0f630e`; `statics-pinned` landed as D733–D735 (§SG11.6.1, with
`GC_arrays`' bounds from `geng_gc.c` in place of `-DGENG_GC_ARRAYS_SIZE`),
so they no longer apply, and `stackscan.py build` fails on them by design.
