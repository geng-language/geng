# The M1a spike under Boehm

```bash
bench/native-survey/build-boehm.sh && ./harness/spike.py
bench/native-survey/spike-boehm/run.sh          # OPT=-O1 for the gate's own level
```

`run.sh` compiles each `.spike-work/out/<program>/spike.c` against the spike
kernel with its MEMORY section cut out (an `awk` range, nothing else changed)
and `alloc_variants.c` supplying `geng_heap_init`/`geng_alloc`, at `-O2`, as

- `BUMP` — the kernel's own arena, bumped and never freed (X8);
- `GC` — `GC_INIT()` and `GC_MALLOC`.

It checks each answer against `harness/spike/<program>/expected` and prints the
best of five wall times, max RSS and the allocation count.

`alloc_variants.c` also has `GENG_ALLOC_ATOMIC` (`geng_alloc_atomic` is
`GC_MALLOC_ATOMIC`), used by `../alloc-heavy/`. Setting `GENG_GC_PAR=1` makes
`geng_heap_init` call `GC_start_mark_threads()`.

Result, 2026-09-27: all seven answer correctly under both. The spike allocates
almost nothing — 2, 3, 0, 0, 0, 0 and 2 objects, 16 to 36 bytes — so the only
difference is Boehm's fixed cost: max RSS 1.5 MiB → 1.9–2.0 MiB, one
collection at init, wall time unchanged (≤ 0.03 s, `deep-self-recursion`
the longest). The spike cannot say anything about collection;
`../alloc-heavy/` does.
