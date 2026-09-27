# Allocation-heavy Low-shaped C: bump vs Boehm

```bash
bench/native-survey/build-boehm.sh
bench/native-survey/alloc-heavy/run.sh                     # all five workloads
WORKLOADS="list records" bench/native-survey/alloc-heavy/run.sh
```

`alloc_heavy.c` is written in `Generate.LowC`'s shapes (tagged structs, one
`geng_new_*` per constructor, closures as `{code; env[]}`, tail calls as
loops); `alloc_heavy.c`'s header comment describes the five workloads. Each
configuration is the best of three in-program times; `/usr/bin/time` gives
max RSS and CPU for the same run.

| config | `geng_alloc` | pointer-free objects | markers |
|---|---|---|---|
| bump | bump arena (mmap `MAP_NORESERVE`, 6 GiB reserved) | — | — |
| gc | `GC_MALLOC` | `GC_MALLOC` | 1 (Boehm's default for a program that creates no thread) |
| gc-par | `GC_MALLOC` | `GC_MALLOC` | 16 (`GC_start_mark_threads()`) |
| atomic | `GC_MALLOC` | `GC_MALLOC_ATOMIC` | 1 |
| atomic-par | `GC_MALLOC` | `GC_MALLOC_ATOMIC` | 16 |

Only `closures` (a closure whose env is one `int32_t`; `code` points at text)
and `records` (the boxed `{x, y}`) have pointer-free objects, so `atomic` is
`gc` on the other three.

Boehm's heap-sizing knobs were tried by hand on the `gc` binary:

```bash
W=.harness-work/native-survey/alloc-heavy
GC_INITIAL_HEAP_SIZE=1073741824 systemd-run --user --scope -p MemoryMax=8G -q $W/alloc_heavy.GC list
GC_FREE_SPACE_DIVISOR=1        systemd-run --user --scope -p MemoryMax=8G -q $W/alloc_heavy.GC list
```

Numbers are in the survey report. The allocation counter in `alloc_variants.c`
costs every configuration the same one increment per allocation.

## Object size: `layout.sh`

```bash
bench/native-survey/alloc-heavy/layout.sh
```

Builds the `list` and `retain` workloads with Low's `Cons` layout (24 bytes:
tag, 4 bytes of padding, the pointer-aligned payload union) and with
`-DGENG_LAYOUT_PACKED` (16 bytes: the `Int` head in the tag's padding), under
bump and Boehm, and runs the Boehm builds again with `GENG_GC_NO_INTERIOR=1`
(`GC_set_all_interior_pointers(0)` before `GC_INIT`). With interior pointers
on, Boehm's default, every object is padded by one byte, so the 16-byte cell
still takes a 32-byte slot; only the two changes together shrink the heap.
