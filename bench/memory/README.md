# The native memory survey

`docs/m3-memory.md`, D525's survey: the same programs natively under several
ways of managing memory, and on node, to say what reference counting with
reuse, D518's transient and a nursery in front of Boehm would each move.

| where | what |
|---|---|
| `run.py` | builds the programs, compiles their C again against each variant, times them, and runs the census |
| `runtime/mem.c`, `runtime/bump.h` | the variants that stand in front of the runtime's allocator |
| `src/` | four programs of the survey's own, `Cache`, `Seen` (a `Set`'s, `m3-fold.md` §FL11), `Undo`, `Records`, and §MM13's two, `CycleKept` and `CycleFree`: readers abandoned on a `Source`, with and without a cycle through what were the scheduler's `ANY` objects until D565 (§MM14) |
| `model/dict.c` | core's `Dict` by hand in C under all three arms, over `map_sum`, `cache` and `undo` |
| `beam/` | §MM15's probes on the BEAM: `Parked.geng` (the case `accept/source-abandoned-readers`, then a sleep) and `Closed.geng` (sources made and closed), built by `beam/run.sh`, which runs `beam_parked.erl`'s `split`, `trace`, `procs`, `refc` and `closed` in a memory-capped `erl`; they ran against the runtime before D567 (§MM16), and `trace` reads that runtime's shapes |
| `transient/` | `docs/m3-inplace.md`, D518's survey: `patch.py` patches `dict_t.h` and `dict_t.js`, a `Dict` transient by hand, into `map_sum`'s, `word_count`'s and `cache`'s emitted C and JavaScript (variants `transient`, `transient-nn`, `node-transient`), and builds the owner's costs alone (`owner-bits`, `owner-word`, `node-owner`, `node-transient-poly`); `check.js` holds `dict_t.js` to leaving a shared `Dict` alone; `census/` is §IP2's census by caller and its scripts, which write their output beside themselves |
| `fold/` | `docs/m3-fold.md`, D575's survey: `foldspec.patch` is the prototype pass, applied to the fork and never committed there; `build.py` builds the programs with it (`fold`, `node-fold`, or `--variant fold4` for the four folds alone) where `run.py time` reads a variant, and prints what the code grew by; `census.py` summarises the pass's census of call sites, which `build.py --census` writes into `fold/census/` |
| `array/` | `docs/m3-array.md`, D578's survey: `builder.patch` writes the array sites a pass could reach with `Array.Builder`, `library.patch` changes `core-wire`'s `Wire.at` and `gren-format-lib`'s `compareArrayItems`; `build.py --variant builder\|library\|both [--census]` builds the self-compile and `geng fmt` over patched copies where `run.py time` reads a variant, and the census binaries into `transient/census/census2-<variant>/`; `push/run.py` times one long array built by pushes, persistently and with a `Builder`; `floor.py` builds §AR11's floor on Boehm's bytes between collections, over the programs (`variants/floor`) or over one long array |
| `roots/` | `docs/m4-roots.md`, D915's survey: `roots.py` builds the programs and puritty's `core-bench` once, compiles their C again as variants (`attr`, the stack's pins and what they reach; `clear`, the dead stack zeroed; `O1`, `O3`, `noinline`, `fp`, other frames; `shadow`, a shadow stack's cost), and runs each under `perf stat` with `GENG_NURSERY_STATS` |
| `remset/` | `docs/m3-remset.md`, D760's survey (D765): `remset.py` builds the native formatter driver, or a sweep probe (the reproduction without the formatter is `canary/remembered-pinned`), once, and its C again for each variant, a patch to `geng.c` (`count`, `cafs`, `weak`, `inline`, `zero`, against the runtime before D766 built them) and `-D` flags joined by `+`, and runs `comments` `line` or the probe under `perf stat` with `GENG_NURSERY_STATS` |
| `beam/` (§MM17) | `beam_remote.erl`, two nodes: a source whose `emit` only another node holds (Example A), and a reader on another node of a source the pass ends (Example B); `KilledLater.geng`, a bracketed reader whose `Process.Id` is kept only in an ETS table, killed after a pass. Built and run by hand, as §MM17 says |

The programs are `bench/js-languages`' `MapSum` and `WordCount`,
`bench/native-self`'s self-compile, `bench/native-fmt`'s formatter, and the
four in `src/`. Each is built as `geng make` builds it, through a `GENG_CC`
that records the compiler's command; `run.py` then compiles the same C again
with `runtime/mem.c` beside a copy of `geng.c` whose `geng_alloc` it renames,
once per variant:

| variant | what |
|---|---|
| `boehm` | the runtime as it was before the nursery (`-DGENG_NO_NURSERY`, D561), rebuilt this way: the control, beside `stock`, the program `geng make` made, which has the nursery |
| `gen` | Boehm's generational mode on dirty bits the program reports (manual VDB), not page protection; nothing reports any |
| `bump` | one arena, never collected, allocation inline: the ceiling of any collector |
| `bumph` | the same with a header word on every object, as a copying collector needs |
| `census` | Boehm, a collection forced every `--every` bytes, about one allocation in 1,024 followed to its death, and every allocation counted by the function that made it |

    ./run.py build                         # every program, natively and on node
    ./run.py variants --variants bump      # the variants again, after a change to runtime/
    ./run.py time [--runs N] [--only P,...] [--columns C,...]
    ./run.py census [--only P,...] [--every BYTES]

`time` holds every column's answer to node's before it prints a row, and runs
everything in a 20 GB memory scope, since `bump` keeps all it allocates. Its
columns are the variants and `m4` (`boehm` with `GC_MARKERS=4`), `nogc`
(`GC_DONT_GC=1`), `bump-pre` (the arena faulted in before the program
starts), and `node-<v>` (the JavaScript `transient/patch.py` wrote as `<v>`), and
`stock` again with the nursery's budget at 1, 16 or 64 MB
(`n1m`, `n16m`, `n64m`; `GENG_NURSERY`), for which `minors` and `prom MB`
are the nursery's collections and what they copied into Boehm. Every
variant is built with `-DGENG_NO_NURSERY`, so stands in front of Boehm as
the runtime did before the nursery (`docs/m3-memory.md` §MM12). `inner` is the time a driver reports by its own clock after reading
its input, for the two that report one.

`model/dict.c` is built by hand, with Boehm's paths from the devbox profile:

    clang -O2 -I<boehm>/include -L<boehm>/lib -Wl,-rpath,<boehm>/lib -o dict model/dict.c -lgc -lpthread
    ./dict map_sum|cache|undo persistent|bump|transient|rc|nursery

Nothing here is a gate: timing is not a pass or a fail (§NA32.6).
