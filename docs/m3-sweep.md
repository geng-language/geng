# M3 · Scaling sweeps: a plan for finding performance and memory defects

Status: **plan, written 2026-10-06, before anything is built or measured;
§SW9's questions decided the same day (§SW9.1, D595–D598); step 0, the driver
and its canaries, built the same day (§SW10); step 1, Family A over `core`,
run the same day (§SW12) and its findings worked through §SW13–§SW29; step 2,
Family B, run 2026-10-10 (§SW30), its fourteen findings registered, and nine
of them fixed the same day (§SW31, D645–D653).**
Nothing in it has run yet, so it has no figures except the ones it quotes from
earlier sections. It proposes a driver, `bench/sweep/`, and six families of
probes for it to run, in the order given in §SW8. Each family ends with a
findings section here, as the other surveys do, and each defect it finds gets
its own decision and, if it is stock Gren's too, a report in `docs/upstream/`.

Related sections: `m3-array.md` §AR6, §AR11, §AR13 (the defects that prompted
this); `m3-memory.md` §MM12 (the nursery), §MM15–§MM18 (the BEAM's leaks);
`m1b-str-prim.md` §Z (the codepoint-indexed `split`); `m1b-source.md` §SO22
(`Task.sequence`); `m3-inplace.md` §IP9 (`Set.union` the wrong way round);
`m3-native.md` §NA32.6 (timing is not a gate).

---

## SW1 · Why the last ones went unnoticed

The defects of §AR13 were large: `geng fmt` of 20,000 declarations took 31.9 s
and 14 GB natively, and 0.68 s and 147 MB after the fix. They were not found
earlier because no input was ever large in the dimension that mattered:

- **Every benchmark input is a fixed size, and a realistic one.**
  `bench/native-fmt`'s `real` is 1.3 MB of `core`'s and the compiler's sources,
  but it is spread across many modules of a few hundred declarations each. A
  loop that is quadratic in the length of one module's declaration list costs
  almost nothing there: `real` was 1.17 s and 54 MB before the fix and 1.13 s
  and 60 MB after it.
- **Two defects had to occur together.** The quadratic folds made node 12×
  slower on `Wide20000` (32.0 s against 2.71), which nobody saw because no
  input was that wide. Natively the nursery kept
  every copy alive until a minor collection (D592), and that is what took
  memory from megabytes to gigabytes. Neither defect looks bad at realistic
  sizes, and the second did not appear until the first produced a long array.
- **Timing and memory are not gates.** Only four corpus cases bound peak
  memory (`peak-resident-mb`, D566), all of them about `Source`, and none
  bounds time.
- **Native and node were compared only on programs picked for a survey.**
  Gilbert's goal is for native to be faster than node in general. Nothing
  checks that on a program nobody picked.

The registered history follows the same pattern. `String.toArray` took 6.6 s
on a 61 KB string (D163). `split` was quadratic, but only on text above U+00FF
(63 s on 500 KB of Greek). `Task.sequence` was quadratic (D287). `Set.union`
was called with its arguments the wrong way round (81.6 MB, D577). An array
just above 32 KB made Boehm collect every 470 KB (D590). Each was found when
someone happened to give some code an input larger than usual, or of a
different kind. **In each case the program's shape was ordinary and only one
dimension of its input was unusual.**

## SW2 · The method: vary the size, judge by the growth

Each probe is one program shape with a size parameter N. The driver runs it
at sizes that grow by a factor of 4, on every target, and judges it in four
ways. None of them needs an absolute time to mean anything:

1. **Growth.** The slope of log(time) against log(N), and of log(peak RSS
   minus an empty program's) against log(N), over the last two steps. Each
   probe declares what it expects: `1` (linear), `nlogn` (judged as 1.15), or
   `2` for a probe whose quadratic cost is intended. If the slope exceeds
   the expectation by more than 0.25 on two steps in a row, the probe is
   flagged. Points under 30 ms are not used for the slope, since timer and
   startup noise dominate them.
2. **Targets against each other.** If native is slower than node at a size,
   it is flagged. Native using more peak memory than node is flagged too
   (§AR13's case was 14 GB against 300 MB). The BEAM's figures are recorded
   beside the others, and the BEAM is flagged only on its own growth.
3. **Failures.** A crash, a stack overflow, a memory cap reached or a timeout
   at a size where another target succeeded is the most serious finding,
   since crashes are the worst failure. A failure on every target is still
   recorded: it shows the size at which the shape stops working.
4. **History.** Each run writes `bench/sweep/results/<date>-<commit>.tsv`,
   which is committed. A probe that becomes 1.5× slower than the previous
   recorded run at the same size is flagged as a regression.

Every point also checks that all targets print the same output, an FNV hash
of the result that the program computes itself, so a sweep doubles as a
differential test at sizes the corpus never reaches. **A mismatch is a
correctness bug, and it outranks every performance flag.**

Sizes stop growing at a per-probe ceiling, or as soon as one point takes more
than 60 s or reaches the 4 GB memory cap. Every build and every run is wrapped
in `systemd-run --scope -p MemoryMax=…`, as `bench/memory/run.py`'s `capped`
already does, since an uncapped run has OOM-killed the session before. Each
run goes through `harness/peak-resident.py` for its peak RSS. Timing is best
of 3, except for points over 10 s, which are timed once.

## SW3 · The driver, `bench/sweep/`

    bench/sweep/
      sweep.py            # the driver
      probes/<family>/    # one directory per probe: probe.toml and a template
      results/            # one TSV per run, committed
      .harness-work/sweep/ # generated programs and builds (ignored by git)

A probe is a `.geng` template with `SIZE` (and any other parameters)
substituted, as `bench/memory/array/push/Push.template` already does, plus a
`probe.toml`:

```toml
expect = "1"            # or "nlogn", "2"
sizes = [1000, 256000]  # first and ceiling; steps of 4x between them
targets = ["native", "node", "beam"]
cap = "4G"
kind = "program"        # or "compile", "fmt": see SW5
```

The size is substituted into the source, not read at run time, because `os`
is native only and a portable way to read a number would add I/O to every
probe. One build per size is the cost of that. The driver caches builds by a
hash of the generated source and the fork's commit.

    ./sweep.py run [--family F] [--probe P] [--targets T,...] [--quick]
    ./sweep.py report [RESULTS.tsv]      # flags only, or every point with -v
    ./sweep.py compare OLD.tsv NEW.tsv

`--quick` runs the first three sizes of every probe, to check the probes
themselves after a change. The driver builds through `bench/memory/run.py`'s
helpers (`capped`, `native_env`) and `harness/run.py`'s `TARGETS`, so there is
one way of building per target. Native builds use clang at `-O2` and the
nursery, as `geng make` builds a program. gcc is a `--targets` option and not
part of the default run.

**Canaries.** Before any probe's results count, the driver has to flag shapes
that are known to be bad, or it cannot be trusted to find new ones:

| canary | must be flagged as |
|---|---|
| a fold of `Array.pushLast` (§AR6) | quadratic, on every target |
| `Array.partition` of a long array (registered, never measured) | quadratic, or the register entry is closed as wrong |
| the fork's parser with D594 reverted, as a patch | quadratic in declarations |
| the runtime with D592 reverted, on `Wide10000` | native memory above node's |
| `Set.union` in a fold, small set first and large set first (D577) | quadratic in one order only |

The reverted versions are patches under `bench/sweep/canaries/`, applied to a
copy, as `bench/memory/array/build.py` does. They are run once to check the
detector and again whenever the detector's rules change.

## SW4 · Family A: the library at scale

Every `core` function that takes a collection or a string, called on
inputs at the sizes the driver chooses, in the ways a program calls it:

- **once on a large input**, such as `Dict.union big big`;
- **in a fold that threads the result**, such as `Dict.insert` N times. This
  is the shape behind `pushLast` and `Set.union`;
- **in both argument orders**, wherever there are two collections: `union`,
  `diff`, `intersect`, `append`, `++`. `core-wire`'s `Set.union` problem was
  an argument order;
- **with different input orders**: ascending, descending, random, all equal,
  and runs of equal values. A sort or a balanced tree that is linear on random
  input can be quadratic on sorted input or on many equal keys.

The modules, and the operations that have never been run at scale:

| module | first probes |
|---|---|
| `Array` | `partition`, `filter`, `filterMap`, `slice` in a loop, `insertAt`/`removeAt` folds, `append` in a fold from each side, `sortBy`/`sortWith` with each input order, `indexedMap`, `foldr` on a long array (stack) |
| `Array.Builder`, `Array.Transient` | the linear controls for the above |
| `Dict`, `Set` | `insert`/`remove`/`update` folds; `union`/`diff`/`intersect` with sizes 1:1 and 1:1000 in each order; `fromArray` sorted and reversed; `keys`/`values`/`toArray`; `filter`, `partition`, `merge` |
| `String` | `++` in a fold from each side, `join`, `split`/`words`/`lines`/`replace`/`indexes`/`slice` loops on ASCII, Greek, CJK, emoji with ZWJ sequences, and combining marks; `graphemes`; `padLeft`; `repeat`; `reverse`; `fromInt`/`fromFloat` en masse; one string of 100 MB |
| `String.Parser.Advanced` | long inputs, deep `oneOf` backtracking, `loop` collecting results, the lazy-argument shape that D594 found |
| `Bytes`, `Bytes.Encode`/`Decode`, `Bytes.Transient` | a sequence of N encoders, a decode loop of N, `Bytes` slices in a loop |
| `Json.Encode`/`Decode` | arrays and objects N wide, nesting N deep, long strings needing escapes, `oneOf` over many fields |
| `Task`, `Process` | `sequence`, `concurrent`, `map2` folds, `andThen` chains N long, N spawned processes, N messages to one process |
| `Source` | N readers, N emits, readers abandoned at scale (§MM15's leaks, on every target) |
| `Int64`, `UInt64`, `Float32`, `Math` | arithmetic loops: boxing natively and on the BEAM, and `fromFloat` printing |
| `Dict` keyed by a class | a `Dict` with a key whose `Ord` instance comes from a class, so that a dictionary is passed at run time when the specializer gives up (D356). The same probe with an `Int` key is the control |

Packages too: `core-wire` (a path that is deep and one that is wide; `Wire.at`
was 39% of the self-compile's array bytes), `protobuf` (wide messages, deep
nesting, long repeated fields), `url`, `crypto` (hashing 1 GB), `log`,
`stream`, and `gren-toml`.

**Stock Gren beside the fork.** Each probe that compiles under stock Gren also
runs as `stock-gren` on node. A flag that stock shares is a candidate upstream
report: the parser loops were stock's too, and nobody had reported them.

## SW5 · Family B: the compiler and the formatter on unusual source

§AR13 found its defects by giving the formatter one unusual module. This
family generalises that. A generator writes **legal source whose shape is
ordinary but which is large in one dimension**, and the driver runs each
through:

- `geng fmt --check`, on node and natively (`bench/native-fmt`'s drivers);
- `geng make` on each target. Each front-end phase is timed separately where
  the compiler can report it: parse, canonicalise, type-check, each Core pass
  (`Mono`, `Inline`, the specializer, the fold pass, the transients), wire
  encoding, and each backend;
- the C compiler on the emitted C, under clang and gcc. One function with
  10,000 cases may be a C compiler's quadratic and not Geng's, but it is still
  Geng's problem if `geng make` takes a minute;
- stock Gren's compiler beside the fork's, for upstream reports.

The dimensions, each with N growing as §SW2 says:

| dimension | shape |
|---|---|
| declarations | `WideN`, done in §AR13; the control |
| list and array literals | `ListN`, done in §AR13; also arrays of records and of strings |
| record literal, record type, record update | N fields |
| custom type | N variants; a `when` over all of them; `deriving` on it |
| `when` | N branches over `Int`, over `String`, over nested patterns |
| `if`/`else if` chain | N branches |
| `let` | N definitions in one block; N blocks nested |
| nesting | parentheses, lambdas, records, `when`s, each N deep |
| operators | `a + b + …` N long; `|>` pipelines N long; mixed precedence |
| strings | one literal of N bytes; a multiline string of N lines; N escapes |
| comments | N line comments; doc comments N long; block comments nested N deep |
| function arity | N parameters; a call with N arguments |
| type annotations | a function type N arrows long; a type N applications deep |
| modules | N modules importing each other in a chain, as a star, and as a full mesh; N imports in one module; one module exposing N names |
| classes | N instances of one class; a class with N members; constraint chains N long |
| long lines | everything above on one line |

Type inference has inputs with known exponential behaviour, such as nested
`let`s that double a type's size. Those probes are written with `expect = "2"`
or are left out, and the doc says which. The point is to find shapes that are
expensive by accident, not to measure ones that are expensive by design.

**The self-compile, scaled.** `bench/native-self` compiles the compiler once.
It is the largest program that runs natively. The family also runs it on 2,
4 and 8 copies of a large module under new names, to show whether the
compiler's own work is linear in its input.

**The cache.** `harness/cache.py` checks that a cache gives the same bytes.
The sweep times a rebuild after touching one module of N. A rebuild that
grows with N, not with the module's dependents, is flagged.

## SW6 · Family C: the native runtime's memory

D590 and D592 were the runtime's own defects, and both came from how object
lifetimes meet the nursery and Boehm. These probes vary lifetimes, not
library calls. Each is a short program parameterised by an object's size and
lifetime, run natively under `GC_PRINT_STATS` and `GENG_NURSERY`, with the
same program on node and the BEAM as the bar:

| probe | what it varies |
|---|---|
| chunk boundary | arrays, strings and `Bytes` of sizes just under, at and just over 32 KB, all dying young (the D590 case, for every kind of object) |
| young points at old | a young record holding the only reference to a large old block, then dropped (the D592 case), with each kind of large block |
| surviving one minor collection | objects that live for 1, 2 and 10 minor collections and then die: promotion that Boehm then has to free |
| growing live set | a structure that keeps growing, with small garbage beside it, to see whether a full collection's cost grows with the live heap |
| steady state | a cache of fixed size with churn, run 10× longer than usual: **peak RSS must level off**. Its slope over time is the leak detector |
| retention through sharing | a small slice of a 100 MB string, of a large `Bytes`, and of a large array, kept while the original is dropped. Does the slice keep its parent alive natively, and on each other target? |
| retention through closures | a closure that captures a record and uses one field of it, kept while the record's other fields are large |
| `ANY` objects | the scheduler's objects (§MM13, §MM14) at scale: many tasks, each holding a large value |

The two ideas still registered from §AR12 (a larger fixed heap or floor, and
young large objects) have no case to revisit them yet. This family is where
such a case would appear, and the register entry is updated with what the
family finds.

## SW7 · Family D: depth, and the other targets' runtimes

**Depth.** Crashes are the worst failure, and the BEAM has no stack limit
(the reason runs are memory-capped). For each target, find the N at which
each of these fails, if any:

- non-tail recursion over a list of N;
- `foldr` over N elements;
- a value nested N deep (a list in a list, a record in a record, a JSON
  document, a custom type) passed through `==`, `compare`, `Debug.toString`,
  `Json.Encode`/`Decode`, `Wire` and `protobuf`;
- `++` nested N deep to the left;
- a `Task.andThen` chain N long;
- source nested N deep, through the parser (38 of upstream's `.gren` files
  already overflow the stack under stock and the fork, §AR13).

The family records how each target fails: a crash with a signal, a clean
error, or no failure at all. A target that crashes with a signal where
another reports an error is a finding even if the size is unrealistic.
`bench/deep-tail-recursion` already covers tail calls, and its programs are
reused.

**The BEAM.** It has never been swept. It copies a message between processes
in time proportional to the term's size (registered under the BEAM survey's
message cost), and the passes of §MM15 to §MM24 free sources and count
`Process.Id`s at the node's edge, which nothing has run at scale. Its probes
are Family A's `Task`, `Process` and `Source` rows with large messages,
together with a server process that runs for 10× the usual duration and
whose memory must level off, as in Family C's steady state.

**`os`, natively.** Reading one file of 1 GB; reading a file line by line;
`Os.Directory.list` over a tree of 100,000 entries; spawning N processes in
turn and N at once; writing 100 MB to the console a line at a time, which
checks whether output is flushed on every line. node is the bar wherever
`node`'s package offers the same operation.

## SW8 · The order of the work, and what each step delivers

| step | work | delivers |
|---|---|---|
| 0 | `bench/sweep/sweep.py` and §SW3's canaries | the driver, flagging every canary; a `README.md` |
| 1 | Family A, `core` only | the first findings; the largest number of probes for the least work |
| 2 | Family B | the source generator, findings, and stock Gren's results beside the fork's |
| 3 | Family C | the runtime's findings; the register entry from §AR12 updated |
| 4 | Family D, and Family A's packages | depth limits by target, the BEAM's findings, `os` |
| 5 | §SW9's lighter gate, if Gilbert wants it | a gate |

Each step is a commit: the probes, their results TSV, and a findings section
appended to this doc (§SW10 onward), one row per flag with what was measured.
A flag is either explained here as expected or registered in
`open-items.md` with a decision number. A defect is fixed in its own
checkpoint, as D591 to D594 were, and not as part of a sweep commit. A fixed
defect leaves behind a corpus case or a canary, so that the sweep, or the
gate below, detects the same defect if it returns.

## SW9 · For Gilbert

1. **Should the sweep become a gate?** Timing is not a gate (§NA32.6), and a
   full sweep is too slow for one. A ratio is more stable than a time,
   though. A gate could run each fixed defect's probe at N and 16N and fail
   if the time grows by more than 64× (a quadratic would grow by 256×), or if
   peak RSS grows by more than a stated factor. That would be
   `harness/scaling.py`, a twelfth gate, kept to minutes. Leaning: yes,
   once step 1 has shown how noisy the ratios are, and only for the probes of
   defects that have been fixed.
2. **Is native slower than node always a flag, or only at large N?** On small
   inputs node's startup dominates in native's favour, and some library
   operations may legitimately be faster in V8. Leaning: always flag, and
   explain each case in the findings.
3. **Does stock Gren run in every family?** It doubles Family A's and Family
   B's node runs. Leaning: yes. Every quadratic found so far was either stock's
   too or came from Gren's libraries, and an upstream report is cheap to
   write.
4. **Should results be committed?** One TSV per run, perhaps 100 KB. Leaning:
   yes. Without them §SW2's history check has nothing to compare against.

## SW9.1 · The decisions, 2026-10-06

Gilbert took all four leanings.

- **D595**: once step 1 has measured how noisy the ratios are,
  `harness/scaling.py` becomes a gate. It holds only the probes of defects
  that have been fixed, each at N and 16N, to a bound on growth in time and
  in peak RSS.
- **D596**: native slower than node, or larger than node, is always a flag.
  Each case is explained in the findings.
- **D597**: stock Gren runs beside the fork in Families A and B.
- **D598**: each run's results TSV is committed under `bench/sweep/results/`.

## SW10 · Step 0: the driver and its canaries, 2026-10-06

`bench/sweep/sweep.py` is built as §SW3 says, with `bench/sweep/README.md`
beside it. The fork was at `40edd0b3`, `core` at `cf7429a`. Every figure
below is the best of three on Linux 6.8.0, on an AMD Ryzen 7 8845HS, natively
under clang at `-O2` with the nursery, on node v22.23.2, and on OTP 27.

**Two of §SW2's rules changed once they had met real points:**

- **Memory is measured inside the scope.** A rusage taken from outside
  `systemd-run --scope` counts `systemd-run`'s own peak. That was 22 MB for
  an empty native program, and 44 MB for every small probe, where the
  program itself peaks at 3–5 MB. Each run now goes through
  `harness/peak-resident.py` inside the scope. The empty probe is 7.7 MB
  natively, 46 MB on node and 77 MB on the BEAM, the interpreter that
  reports it included. `bench/native-fmt`'s RSS column has the same floor,
  but every figure it has reported was well above it.
- **One step can be enough.** Requiring two steep steps in a row missed
  native's `pushLast` fold, whose only two points above 30 ms were the last
  two: 0.32 s at 64,000 and 4.21 s at 256,000. A single step is now enough
  when both of its points are at least 0.25 s, or 64 MB, above the empty
  run.

**Every canary is caught:**

| canary | what the sweep said |
|---|---|
| `pushlast` | slope 1.93 natively (4.21 s at 256,000), 1.98 on node (119.9 s), 2.09 on the BEAM (13.4 s at 64,000, a timeout at 256,000) |
| `set-union`, `acc-first` | slope 2.1–2.2 on all three; 12.0 s natively, 26.2 on node and 25.7 on the BEAM at 16,000, a timeout at 64,000 |
| `set-union`, `acc-second` | no flag: 0.17 s natively, 0.38 on node and 0.51 on the BEAM at 256,000 |
| `nursery-record` | D592 taken back out: 379 MB natively at 16,000 against node's 40 |
| `nursery-record-control` | the runtime as it is: 29 MB natively against node's 86, total |
| `fmt-wide` | the packages from before D591 and D594: slope 2.4 on both drivers, 18.2 s natively and 20.1 on node at 16,000 declarations, a timeout at 64,000 |
| `fmt-wide-control` | as they are: 2.23 s and 478 MB natively, 7.75 s and 893 MB on node, at 64,000 |

**The open canary is answered: `Array.partition` is quadratic**, as the
register guessed without measuring. On node it takes 3.46 s at 64,000
elements and 61.8 s at 256,000, a slope of 2.1. On the BEAM it takes 5.83 s
at 64,000 and times out at 256,000. Natively it takes 0.28 s and 3.18 s, a
slope of 1.76, below the flag only because 0.28 s is just under the
one-step rule's 0.25 s above the empty run. It is a `pushLast` fold, and
native copies an array with `memcpy`, which keeps native 20× ahead of node.
The register entry has the figures. The fix is its own checkpoint.

**Two more things the canaries showed, both about code that has since been
fixed:** with the formatter's old packages at 4,000 declarations, native was
slower than node (1.10 s against 0.72), and so was the `nursery-record`
canary with D592 removed (0.20 s against 0.06). Neither is current code, so
neither is a finding.

Next is step 1, Family A.

## SW11 · Step 1's probes, written and not yet run, 2026-10-06

Family A's probes for `core` are in `bench/sweep/probes/library/`: 18 probes
and 253 series, from `array-bulk`'s 22 operations to `string-scan`'s 19
operations over five scripts. All of them build on native, node and the
BEAM, and those that stock can compile build there too (`dict-class-key`,
`string-graphemes`, `string-parser` and `int64` are the fork's only). A
run of each probe's first three sizes passes cleanly. The full run was
started and stopped after a few minutes so the machine could be used for
other work. It is the next session's first job, and nothing from it is
recorded here.

**§SW3's templates became arguments.** A native build takes about 20 s, and
a build for every size and series would have made Family A hours of
compiling. A probe is now `run : Array String -> Int -> String` (or a `Task
Never String` with `shape = "task"`). The driver passes the series' values
and the size as the program's arguments after `@sweep`, and writes a `Main`
for each platform's `getEnvironment`. So one build serves a probe on a
target, and no pass can fold the size away. `SIZE` and variant
substitution are gone.

**Stock.** Where a probe has no `Probe.gren`, stock gets `Probe.geng` with
`modBy` and `remainderBy` rewritten to `Math.modBy` and `Math.remainderBy`,
since stock keeps them in `Math` and the fork's are `Basics`' class methods.
Stock's answers are not held to the others', because its `String` counts
UTF-16 units and its `Int` is not 32 bits (D8, D2).

**Two smaller changes.** A point past 2 s is timed once, not best of three,
to keep the run to hours. A first run of the canaries in the old form also
caught the driver's own bug: node's arguments start with node's and the
script's paths, and the mismatch rule flagged it.

**Already visible at the quick sizes:** on the BEAM, `String.Parser`'s
`sequence` and a loop of `backtrackable` items grow with slopes of about 2
by 16,000 items. These are two points, not a finding, and the full run
will say more.

The canaries are converted to the new `run` too, but only `set-union`
has run in that form, at the quick sizes. `./sweep.py canaries` comes
before the full run.

Both have since run: §SW12.

## SW12 · Step 1's run: Family A over `core`, 2026-10-06

`./sweep.py canaries` came first. It missed one canary, and the driver's
rule changed because of it (below). Then `./sweep.py run --family library`
ran the 18 probes and 253 series at sizes from 1,000 to 4,096,000 on native,
node, the BEAM and stock: 6,957 points in 2 h 25 min, in
`bench/sweep/results/2026-10-06-2a1bd6da08.tsv`. The empty probe was 0.036 s
and 7.7 MB natively, 0.063 s and 48 MB on node, 0.149 s and 77 MB on the
BEAM, and 0.067 s and 49 MB for stock. Toolchain as in §SW10: the fork at
`40edd0b3`, `core` at `cf7429a`.

**Not a gate, and not meant to become one.** The run takes hours and some of
its points take two minutes each. It is run on demand: `bench/sweep/sweep.py
run --family library` for all of it, `--probe NAME` for one probe, `--quick`
for the first three sizes. D595's gate is a different and smaller thing: it
holds the probes of defects already fixed at two sizes. Its noise bound still
needs a second full run to compare against, so it is not built here.

**No mismatch.** At every size where native, node and the BEAM all finished,
they gave the same answer, on all 253 series. Of the 6,957 points, 6,932
finished. 15 timed out at the 120 s limit, 7 hit the 4 GB cap, and 3 hit
node's own heap limit.

### SW12.1 · The driver: two rules met real points

- **A timeout bounds the slope.** `pushlast` on node took 8.25 s at 64,000
  and then timed out at 256,000. When §SW10 checked it, the same point
  finished in 119.9 s, just under the limit. With no finished point after
  64,000, neither the two-step rule nor the one-step rule had anything to
  measure. A timeout means the time was at least the limit, so the step into
  it has at least the slope that the limit gives. Counted that way, this
  step's slope is at least 1.94. Every canary is caught again; re-judging
  the saved canary results was enough, with no re-run.
- **The BEAM at the cap reports signal 15.** The kernel's memory-cgroup OOM
  killer kills `beam.smp`, and systemd then stops the rest of the scope with
  SIGTERM, which is what the runner sees. The journal has an OOM kill for each
  of these scopes. The driver now counts SIGTERM as `cap`, and the seven
  points in the results file are relabelled to match. Node at its heap limit
  aborts with signal 6. That is V8's default ceiling of about 2 GB, not a
  defect, and it is left as reported.

### SW12.2 · What the run found

The causes were traced by four investigations run in parallel. They read the
code and, where it was cheap, patched copies of the runtime under the cap.
Nothing was fixed in the tree. Each fix below is its own checkpoint, and the
register has an entry for each. *Verified* means measured, with a profile or a
patched build. *Inferred* means read from the code, with the arithmetic
agreeing.

**1. Native: the nursery rescans large old objects whole (verified).** This is
the biggest native finding, and it accounts for most of the `native-slower`
flags. A pointer array too large for a nursery chunk (over 32 KB) is
allocated in Boehm and goes onto the remembered list whole (`geng.c:329`).
Every minor collection rescans every slot (`geng.c:567-571`, `700-706`). It
stays on the list for as long as any of its elements is still young after the
scan, and a pinned element keeps that true. So each minor costs O(n) calls to
`forward` on pointers that are already old, about n²/budget in total. Two
young objects are pinned for good:

- `empty_context`, which a static holds (`geng_rt.c:1033`), and which every
  process points at (`geng_rt.c:391`).
- The scope that `scope_run` keeps in a C local through its spawn loop
  (`geng_rt.c:645`).

With 4,096,000 elements:

| series | native | native, patched | node |
|---|---|---|---|
| `task` `concurrent` | 73.8 s | 3.02 s | 2.42 s |
| `task` `map2-fold` | timeout | 7.65 s (at the cap) | heap limit |
| `task` `sequence` | 2.58 s | 1.38 s | 1.80 s |
| `task` `andThen-chain` | 1.98 s | 0.71 s | 0.49 s |
| `equality` `array-custom` | 1.13 s | 0.54 s with a 64 MB nursery | 0.61 s |
| `bytes` `encode` | 0.66 s | 0.34 s with a 64 MB nursery | 0.50 s |

"Patched" is two changes together: `empty_context` and scope objects
allocated old, and only the slots of a large array that are still young
kept, rather than the whole object. At 1,024,000, `map2-fold` goes from
18.6 s to 1.73 s, where node takes 7.08 s. perf puts 73–88% of the time in
`scan` and `forward`. Boehm is under 2%.

The fix has three parts:

- A transient's writes already go through the barrier (`geng_prim.h:702`), so
  its buffer need not be remembered whole.
- Promote a pinned object in place, so nothing has to remember it.
- Keep a large old array's young slots rather than the whole array.

**2. Native: building a `String` from the front is quadratic (verified).**
`geng_prim_str_append` (`geng_prim.h:336-368`) writes in place only past the
end of its left operand. If it cannot, it copies into a buffer of twice the
size, with the spare room at the back. `piece ++ acc` and `String.pushFirst`
(which is `primAppend (fromCodepoints [c]) s`, `String.geng:1402`) therefore
copy the accumulator every time.

| size | native | node | BEAM |
|---|---|---|---|
| 256,000 | 2.0 s | 0.04 s | 0.6 s |
| 1,024,000 | 25.7 s | 0.10 s | 9.8 s |
| 4,096,000 | timeout | 0.34 s | timeout |

Node is linear because V8 builds the string as a rope. `acc ++ piece` is
linear natively, at 0.066 s for 4,096,000. The cheapest fix is spare room at
the front as well: a `front` offset in `geng_buffer`, so a prepend can write
in place before `y->data`, and a copy that puts the spare room on the side of
the shorter operand. A rope would need every primitive that reads `->data` to
flatten it first. The BEAM's binaries extend only at the back, so the BEAM
has the same shape, and a fix for it is separate.

**3. `String.Parser.sequence` is quadratic on every target (verified by
reading).** `sequenceEnd` (`String/Parser/Advanced.geng:1161`) loops on an
`Array` and adds each item with `Array.pushLast` (lines 1188, 1203 and 1213).
That is D594's shape again, this time in `core`.

| size | native | node | BEAM |
|---|---|---|---|
| 16,000 | | 0.10 s | 4.4 s |
| 64,000 | 0.61 s | 7.98 s | timeout |
| 256,000 | 19.9 s | timeout | |

The fix is `Array.Builder` in the loop's state, as compiler-common's
`841f6e8` did. Line 1380 has the same shape, and nobody has measured it yet.

**4. The BEAM: `Array.slice` converts the whole array (verified).**
`arr_slice` (`geng_prim.erl:979-980`) is
`list_to_tuple(lists:sublist(tuple_to_list(A), ...))`, which is O(length of
the array) for every slice. The parser slices its `Array Char` once for every
`P.int`. `loop` and `backtrack` are linear natively and on node (1.6 s and
2.2 s natively at 4,096,000), and quadratic on the BEAM: `loop` takes 0.22 s
at 4,000, 3.5 s at 16,000, and times out at 64,000. In isolation, a 5-element
slice costs 53 µs at 16,000 and 9.8 ms at 1,024,000. Built from `element/2`
it costs 0.1–2.9 µs. The fix belongs in the runtime's source, the string in
`Geng/Beam/Runtime.geng`, not in `core`.

**5. The BEAM's large heaps fault every page again (verified on two
probes).** `array-sort` `sort` over random input on the BEAM takes 4.35 s at
1,024,000 and 45.1 s at 4,096,000. User time grows 4.5× (n log n), but system
time grows 33× and minor page faults 68× (193k to 13.2M). `msacc` puts
garbage collection at 6.6 s of the 45. The cause is inferred: a large process
heap is a single-block carrier that the mseg cache does not keep, so each
resize maps fresh pages and faults every one of them again. With
`+MMscs 3000`, a pre-reserved super carrier, the same point takes 18.9 s with
1.26 s of system time (a 4.4× step from 1,024,000), and `dict-ops`
`remove-asc` takes 25.4 s instead of 53.5. The cost is peak RSS, 1.9 GB
instead of 1.0. The other BEAM slopes of 1.3–1.7 on their last step
(`equality`, `set-ops` `member`, `dict-setops` `diff`, `array-bulk`
`flatten`, `string-numbers` `toInt`) all build large heaps, and none was
re-run. Whether built programs should pass a carrier flag trades memory for
time. D599 (§SW12.4) leaves it to the user.

**6. `Task.map2` builds a scope and two processes on every target
(verified).** `_TaskPrim_map2` (`Generate/CoreJS/Prim.hs:944-948`) is a
two-task `concurrent`, as stock's `_Scheduler_map2` is. A left fold of `map2`
therefore keeps N scopes and 2N processes alive, about 2 KB per level. On node
the fold is super-linear only because V8 runs near its heap limit: at
1,024,000 it takes 7.21 s, and 3.45 s with `--max-old-space-size=3500`. The
fork's scope and process objects are about 15% heavier than stock's, which is
why the fork reaches the limit first (stock takes 2.78 s at 1,024,000). The
fix on every target: when either argument is already a `succeed` or `fail`,
`map2` is a `map` with no scope. More generally, run one task in the parent
and spawn only the other.

**7. Native memory: small objects are wide (inferred).** These flags are about
memory, not time:

- **Task nodes.** Every task node is one `struct geng_task` of 128 bytes plus
  a header (`geng_rt.c:106-119`), even a `succeed`. That makes `task`
  `concurrent` 3,080 MB against node's 1,876. The fix is a layout per tag.
- **Short strings.** `String.fromInt` appends digit by digit
  (`String.geng:931-943`), into a buffer of at least 32 bytes, plus a 32-byte
  struct. That is about 88 bytes per short string, and 2 × 4,096,000 × 88 ≈
  720 MB, against `equality` `array-string`'s measured 757 MB (node 388).
  `dict-build` over string keys copies again for `"k" ++`, 558 MB against
  480.
- **Promotion.** It copies a buffer at its full capacity (`geng.c:516-525`).
  Trimming the buffer to `used` when it is promoted is safe, since no view
  reaches past `used`.
- **JSON.** `json` `decode-string` (0.129 s and 101 MB against 0.043 s and
  33 MB) appends a slice for every run between escapes
  (`Json/Value.geng:800-878`), and its result has twice its size in spare
  room.

### SW12.3 · Stock Gren

Three defects, each of them a copy inside a fold:

- **`Dict.keys`, `Dict.values` and `Set.toArray`** fold with `pushLast`
  (`Dict.gren:690-702` in 7.4.2, unchanged in 7.5.0 and on `main` at
  `2bd7c75`). They take 7.6 s at 64,000 and time out at 256,000. The fork
  converted them in `m1b-str.md` §T24.4. Nobody had reported it, and it is
  written up as `docs/upstream/core-dict-keys-is-quadratic.md` (not filed).
- **`Task.sequence`** takes 7.56 s at 64,000 and 119.9 s at 256,000. This is
  core#166, fixed upstream in `b0e2a0b` and released in 7.5.0. The sweep's
  stock pins 7.4.2.
- **`String.join "" [acc, piece]` in a fold** takes 12.8 s at 256,000. It is
  `strs.join(sep)`, which flattens V8's rope every time, while `acc ++ piece`
  stays a rope. The fork's `String.join` is a fold of `primAppend`. This one
  is not written up: it depends on how the function is used, and on V8.

Stock's `set-ops` `member` slope of 1.75 is the probe's, not stock's.
Above about 1,000,000, the `random` keys (taken mod 1,000,003) repeat, and the
fork's targets bend at the same place. The probe needs a wider modulus before
the next run.

**A regression in core 7.5.0, found on the way.** Moved to 7.5.0, the
`Dict.keys` reproduction stopped after its first row and exited 0. The cause
is `a2eeb37`, the fix for core#136: it marks a binding task `__running` on the
task itself and never clears the mark. `Time.now` is one shared value, so the
second time any process reaches it, `_Scheduler_step` returns and the process
waits on nothing. Core 7.4.2 with node 6.2.0 runs to the end, and core 7.5.0
with node 6.1.3 stops. Keeping the mark on the process, and clearing it when
the binding answers, makes the program run to the end. It is written up as
`docs/upstream/core-binding-task-runs-once.md`, filed 2026-10-07 as
core#174. The fork has not
taken `a2eeb37`, and `scripts/upstream-seen.tsv` now says why.

### SW12.4 · D599: the BEAM's carrier reservation is the user's to set

**D599 (Gilbert, 2026-10-06): a built BEAM program does not reserve a super
carrier. The person running it can, with `ERL_FLAGS`, and the BEAM's release
notes say when that pays.** The escript's emulator line stays
`-escript main geng_main` (`geng_escript.erl` in `Geng/Beam/Runtime.geng`).
A fixed reservation would add memory to every program for a gain only very
large heaps see. The VM reads `ERL_FLAGS` when a built escript starts: an
unknown flag passed through it is rejected by the program's own VM.

Measured on `array-sort` `sort` over random input, with the program the sweep
built, each run once under the 4 GB cap (wall time; peak RSS):

| `+MMscs` | 1,000 | 1,024,000 | 4,096,000 |
|---|---|---|---|
| none | 0.11 s, 80 MB | 4.39 s, 428 MB | 43.4 s (22.3 s system), 996 MB |
| 256 | | | 45.8 s, 674 MB |
| 512 | | | 35.4 s, 934 MB |
| 1024 | 0.11 s, 79 MB | 4.28 s, 643 MB | 20.1 s (2.7 s system), 1,344 MB |
| 2048 | | | 18.5 s, 1,935 MB |
| 3000 | 0.11 s, 81 MB | 4.32 s, 646 MB | 18.4 s, 1,939 MB |

So the reservation pays only when a process heap grows past about a gigabyte,
and it has to be at least that large. Below that it gains nothing: at
1,024,000 it gives the same time and 215 MB more memory. A small program is
unaffected, since reserved address space costs nothing until it is used. The
other large-heap slopes in §SW12.2 item 5 were not re-measured with it.

## SW13 · D600: the nursery remembers a large array's young slots, 2026-10-06

§SW12.2 item 1, built. The register proposed three parts. One is built as
proposed, one is built only for the two objects that need it, and one is
folded into the first.

**D600: once an old array has been scanned, it is remembered by its young
slots, not as a whole. The runtime allocates in the old generation the
objects it holds while the program allocates past a minor collection.**

- **An old array's young slots.** `scan` in `geng.c` takes a flag saying the
  object is old. For an old array, each slot still young after the scan, at a
  pinned object, goes on the slot list, the same list the barrier writes. A
  slot of `geng_slot`s is tagged as the barrier tags one. The array itself is
  not remembered again. A large array is still scanned whole once, at the
  collection after it was allocated, since it is built with plain stores.
  After that, each collection costs one `forward` per young slot, not one
  per slot. Other objects are still remembered whole. They are at most a few
  words, except `ANY` objects, which are scanned at every collection anyway.
  The entry holds the array as well as the slot, and Boehm sees the lists as
  roots, so the array is not freed under it.
- **A transient's buffer is not left unremembered**, as the register had
  proposed. `geng_transient_writable` grows a buffer by copying the old one's
  pointers with `memcpy`, past the barrier, so the new buffer has to be
  scanned once. After that scan it is an old array like any other, and only
  its young slots are kept.
- **`geng_alloc_old`** (`geng.h`) allocates in Boehm whatever the size, and
  puts the object on the remembered list to be scanned once, as a large
  object is. `empty_context` is allocated old: a static holds it, and every
  process points at it. So is `scope_run`'s scope, which its frame holds
  while it spawns a process for each task, each child pointing at the scope.
  Neither is pinned now, so nothing has to be remembered because it points
  at one.
- **A pinned object promoted in place is not built.** A chunk kept for its
  pinned objects for good would have no way to learn when they die, since
  Boehm cannot report on memory that is not its own. The chunk, and whatever
  its filler words point at, would leak. An object a Geng frame holds while
  the program allocates past several collections still has every promoted
  object that points at it remembered and rescanned. None of the probes
  measured that case. It stays in the register.

**Measured** with the sweep's probes, natively and on node, at 4,096,000
unless marked (§SW12.2's table is the before):

| series | native before | native after | node |
|---|---|---|---|
| `task` `concurrent` | 73.8 s | 2.90 s | 2.52 s |
| `task` `map2-fold`, 1,024,000 | 17.8 s | 1.48 s | 7.77 s |
| `task` `sequence` | 2.58 s | 1.29 s | 1.83 s |
| `task` `andThen-chain` | 1.98 s | 0.70 s | 0.55 s |
| `equality` `array-custom` | 1.13 s | 0.37 s | 0.64 s |
| `equality` `array-record` | 1.21 s | 0.38 s | 0.67 s |
| `bytes` `encode` | 0.66 s | 0.25 s | 0.55 s |
| `string-build` `join` | 0.89 s | 0.34 s | 0.48 s |

No native growth flag is left on `task`, `equality`, `bytes` or
`string-build`'s `join`. The `equality`, `bytes` and `join` series had been
slower than node for the same reason: a large array, rescanned whole while
one element was young. `task` `map2-fold` at 4,096,000 now reaches the cap,
where it had timed out. That is item 6's two processes and a scope per
level, and item 7's wide task nodes. Natively `andThen-chain` and
`await-chain` are 0.66 s against node's 0.48, and `concurrent` 2.87 s against
2.45. These are slower in proportion, not in growth, and they are larger
(590 MB against 266, 2,706 against 1,877): item 7. What is left of
§SW12.2's native flags is item 2, building a `String` from the front, and
item 7's memory and `json` `decode-string`.

**The probes' keys.** `set-ops`, `dict-ops`, `dict-build` and
`dict-class-key` now draw their random keys as `modBy 16777213 (i * 127)`, in
place of `modBy 1000003 (i * 487)`. The modulus is prime, and larger than
`set-ops` `toggle`'s largest argument (3 × 4,096,000), so no key repeats.
The product stays below 2^31 on every target. A quick run of the four
probes on native, node, the BEAM and stock gives no flag. The next full run
measures them at the sizes that had bent. `sweep.py run --out` now takes a
path relative to where it is run, or one outside the repository.

**Gates.** All ten gates other than `fmt-fuzz` pass. `run`, under UBSan
and `-Werror`, caught a tagged `geng_slot` address stored without its cast,
which `geng make` had compiled. `fmt` found `string-graphemes` and
`string-scan` from §SW11 unformatted. That was the formatter writing their
`\u{...}` combining marks and U+FE0F as the characters, which hid them. D601
(`m1a-fmt.md` §F20) keeps the escapes, and the two probes are as they were
written.

## SW14 · Findings 3 and 4, and `Array.partition`, 2026-10-07

§SW12.2 items 3 and 4 and §SW10's `partition` canary, built together as one
checkpoint, since each is a few lines.

- **`String.Parser.sequence` builds into an `Array.Builder`** (`core`,
  `String/Parser/Advanced.geng`). The three `sequenceEnd` loops carry a
  `Builder` and push each item onto it, and the loop's state is turned into an
  `Array` once, in the `map` after the token that ends it. It is never an
  argument to `succeed`, which would evaluate it on every pass. That is
  compiler-common `841f6e8`'s shape. A transient copies only when it has
  already been finalized (`m1b-arr-prim.md` D240), and `chompRest` makes a
  fresh one each time it runs, so a `oneOf` that backtracks over a
  `sequence` and runs it again starts from nothing. A new test in `core`'s
  suite holds that.
- **`gatherEqualsBy` (line 1380) is left as it is.** It runs one
  `Array.partition` and one `Array.popFirst` per group, each linear in what
  is left, so its `pushLast` costs no more than the rest of it. It runs only
  when dead ends are rendered.
- **`Array.partition` loops into two transients**, as `keepIf` loops into
  one. The register thought `Array` could not build through
  `Array.Builder`, which imports it. That is true, but `Array` has
  imported `Array.Transient` itself since §BY12.2, and every other loop in
  the module already builds into one. Neither side's size is known in
  advance, so both start at capacity 0 and grow.
- **The BEAM's `arr_slice` reads the slice with `element/2`**
  (`packages/beam-backend/runtime/geng_prim.erl`, and
  `Geng/Beam/Runtime.geng` regenerated from it by `beam.py --embed`). It
  had converted the whole tuple to a list. Two rows in
  `geng_prim_rules.erl` hold a slice that ends at the last element.

**Measured** with the sweep's probes (`./sweep.py run --probe
partition,string-parser,array-bulk`, wall time; before is §SW10 and §SW12.2):

| series | target | before | after |
|---|---|---|---|
| `partition` canary, 256,000 | native | 3.18 s | 0.046 s |
| | node | 61.8 s | 0.080 s |
| | BEAM | timeout (5.83 s at 64,000) | 0.221 s |
| `string-parser` `sequence` | native | 19.9 s at 256,000, timeout at 1,024,000 | 1.51 s at 4,096,000 |
| | node | 7.98 s at 64,000, timeout at 256,000 | 4.28 s at 4,096,000 |
| | BEAM | 4.4 s at 16,000, timeout at 64,000 | 0.52 s at 64,000, 11.3 s at 1,024,000 |
| `string-parser` `loop` | BEAM | 3.5 s at 16,000, timeout at 64,000 | 0.44 s at 64,000, 10.9 s at 1,024,000 |
| `array-bulk` `slice`, 4,096,000 | BEAM | 1.40 s | 1.19 s |

`partition` is linear on every target, and the open canary has its answer.
Natively and on node, `sequence` grows as `loop` does.

**What is left on the BEAM.** The run flags three things there, and none
comes from these changes:

- **The parser's slope from 64,000 to 1,024,000 is 1.3 to 1.5,** and the
  `array-bulk` series at 4,096,000 are about 1.7× the last committed run
  (`map` 2.9 s against 1.6 s). That is system time. Timed directly, `map` at
  4,096,000 takes 2.97 s with 1.66 s of it system time, and 1.70 s (0.56 s
  system) with `ERL_FLAGS="+MMscs 1024"`. `loop` at 1,024,000 takes 10.7 s
  (2.8 s system), and 8.7 s (1.0 s system) with `+MMscs 4000`. This is
  §SW12.2 item 5, which D599 leaves to the user. The swap was full during this
  run and was not during the last one, which is a plausible reason the
  same faults cost more. Neither `map` nor `range` calls `arr_slice`, and
  `tr_to_array` does not slice.
- **At 4,096,000 the parser fails** (`loop`, `sequence` and `backtrack`):
  `String.Parser.run` calls `String.toArray` on the input, which is more
  than 16,777,215 characters, and `list_to_tuple` raises `badarg`. That is
  the largest tuple the BEAM makes (`erlang:make_tuple(16#1000000, 0)`
  raises `badarg` too), and an `Array` is a flat tuple there (§BM17.3).
  **So on the BEAM, no `Array` can hold more than 2^24 − 1 elements**, and a
  program that builds a longer one crashes, where native and node go on.
  Under the sweep's 4 GB cap the probe is killed first, and the sweep reports
  the cap. Given 8 GB or more, it gets as far as this crash, at 6.7 to
  8.4 GB. It is new, and it is in the register. D605 below decides it.

**Upstream drift.** `scripts/upstream-drift.sh` over `src/Array`,
`src/String/Parser` and their tests lists seven `core` commits from 2026-10-01
to 10-05, all to files the fork has rewritten. Five are recorded as not taken
in `scripts/upstream-seen.tsv`. `b0e2a0b` is `Task.sequence`, which D287
fixed. `d797fda`, `3004fc2`, `d90f90d` and `f2d09f9` fix code-unit counting
in upstream's parser, two of them from reports the fork filed while it
rewrote the parser onto an `Array Char`. `3004fc2`'s two tests are carried
into `core`'s suite, and the fork passes them. Two are left undecided:

- **`d4b1995` adds `Array.maxLength`, 2^32 − 1**, and clamps
  `initialize`, `repeat` and `Builder.empty` to it. A Geng `Int` cannot hold
  that number, and the BEAM's limit is 2^24 − 1, so the port depends on the
  register entry above.
- **`4250172` is upstream's fix for core#144**, `keyword`'s ASCII boundary.
  It tests the next character against `\p{L}` or `_`, and has lost the
  digits: on core 7.5.0, `keyword "let"` succeeds on `let1` and `let9x`,
  where 7.4.2 refused them. Run, not read:
  `~/prj/gren-bug-reports/2026-10-07-keyword-before-digit`, written up as
  `docs/upstream/core-keyword-matches-before-a-digit.md` and not filed. The
  fork's own `keyword` still has core#144's bug. The port wants
  `[\p{L}\p{N}_]`, and the fork's `core` has no table to test that with.
  It is in the register.

`core`'s suite moves from 806 to 810: `partition` over interleaved
sides, a `sequence` run again after `oneOf` backtracks over it, and
`3004fc2`'s two.

**Gates.** All ten gates other than `fmt-fuzz` pass. `core-golden`, `fmt` and
`beam`'s link check first failed on 53 cases, and were regenerated with
`core-golden.py --update`. Apart from the two changed modules' hashes, the
change is fresh names renumbered (`foldlHelp$q77` is `$q61`), since
`partition` no longer folds through a lambda in `Array`, and `prim-coverage`'s
`partition`, now `Array.partitionHelp` over `prim tr_new`.

### SW14.1 · D605: the BEAM's `Array` is chunked past the tuple limit, 2026-10-07

**D605 (Gilbert, 2026-10-07): on the BEAM, an `Array` longer than the largest
tuple is held in chunks, so that every length native and node allow works on
the BEAM too.** Of the three options, an error that names the limit and an
accepted hole in the BEAM's release notes both leave a program that runs on
two targets and not the third. An `Array` up to 16,777,215 elements stays the
flat tuple it is now (§BM17.3), so nothing below the limit changes. How the
chunks are laid out, which `arr_` and `tr_` primitives learn them, and what
they cost, is a survey before it is code. It is not scheduled: (c), `Task.map2`,
is next.

Upstream's `Array.maxLength` (`d4b1995`) follows from it. With chunks the
BEAM has no limit below native's and node's, so the port is a question of what
a 32-bit `Int` can say, not of the BEAM. `d4b1995` stays undecided until then.

The other findings of §SW14, as Gilbert decided them the same day:
`core-keyword-matches-before-a-digit.md` is reviewed, and he files it. The
general-category table that the fork's `keyword` port needs is written later,
as its own piece of work. `core-binding-task-runs-once.md` is filed as
core#174.

## SW15 · D606: `Task.map2` with a settled argument, 2026-10-07

§SW12.2 item 6, built: (c) of the order Gilbert set on 2026-10-06.

**D606: `map2` with an argument that is already settled builds no scope, on
every target.** What the scope does in each case was run first, on the fork's
JavaScript, the BEAM and native before the change and on stock. The shortcut
keeps every answer and every effect that run showed:

| arguments | the scope did | now |
|---|---|---|
| `succeed a`, `t` | ran `t` in a child, then the function | `map` of `t`, run in this process |
| `t`, `succeed b` | ran `t` in a child, then the function | `map` of `t`, run in this process |
| `fail e`, `t` | `fail e`; the second is cancelled before it ever runs | `fail e` |
| `t`, `fail e` | `t` runs until it first waits, then is cancelled; `fail e` | unchanged: the scope |

The last row keeps the scope, because what `t` does before its first wait,
such as writing a line, is observable, and a shortcut to `fail e` would drop
it. A context reaches the other side either way, since it is the process's,
and a kill of the `map2`'s process stops it either way.

What changes is the interleaving. The other side now runs in the `map2`'s own
process, so it can come before a sibling that the scope would have queued it
behind. In `concurrent [ map2 f (succeed x) (write "inner"), write "sibling" ]`,
`inner` came second and now comes first, on all three targets alike. P7 leaves
that order unspecified, and §E18.3's FIFO rule is about processes, of which
there are now fewer. No corpus case or suite asserted it.

- **JavaScript:** `_TaskPrim_map2` (`Generate/CoreJS/Prim.hs`) tests the tags
  and builds a `_TaskPrim_map`.
- **Native:** `geng_task_map2` (`geng_rt.c`) builds one `T_AND_THEN` node, and
  its continuation holds the function and the settled value as a slot of its
  own shape. It calls the closure with the two slots in argument order, as the
  scope's `all_done` did.
- **BEAM:** `geng_rt:task_map2` matches `{succeed, _}` and `{fail, _}` and
  builds a `{map, F, T}` node (D477). Three new rows in `geng_prim_rules.erl`
  hold the second shortcut, the first failure and a failure second.

`Geng.C.Runtime` and `Geng.Beam.Runtime` are regenerated with `--embed`.

`accept/task-map2-settled` holds each row of the table with `String`, `Int`
and `Float` values, since natively a settled value is a slot of its own shape.
It also holds left and right folds, `andMap`, a `concurrent` of two shortcuts,
and a kill. It asserts no interleaving. Stock passes it unchanged, which is
the evidence the answers are the scope's. One row waits a turn before
reporting a failure. Stock's write holds the stream into the next turn, and a
second write in the same turn is lost (core#114,
`docs/upstream/core-concurrent-stream-writes-are-lost.md`). That cost the
case its `caught: second` line on stock until the row waited.

The more general fix the register named, running one argument in the parent
and spawning only the other when neither is settled, is not built. A fold or
`andMap` chain always has a settled side, and that is the shape the sweep
found.

**Measured** with `./sweep.py run --probe task`, wall time. The before is the
last committed run, `results/2026-10-06-2a1bd6da08.tsv`, with native from
§SW13:

| `task` `map2-fold` | before | after |
|---|---|---|
| native, 1,024,000 | 1.48 s | 0.50 s, 359 MB |
| native, 4,096,000 | cap | 2.04 s, 1,666 MB |
| node, 1,024,000 | 7.15 s, 2,184 MB | 0.63 s, 675 MB |
| node, 4,096,000 | signal 6 | signal 6 |
| BEAM, 1,024,000 | 12.4 s, 3,993 MB | 0.87 s, 558 MB |
| BEAM, 4,096,000 | cap | 3.54 s, 1,811 MB |
| stock, 1,024,000, unchanged code | 2.84 s, 1,847 MB | 3.33 s, 1,806 MB |

`map2-fold` is linear on the three targets and no longer flagged. Node still
aborts at 4,096,000. The fold now builds 4,096,000 nested `map` nodes before
it runs, the shape a fold of `Task.map` has. The abort is V8's, near its
default heap limit. That is inferred from the trace, not measured with a
larger limit. The other `task` series are as §SW13 left them: native is
wider than node on every series, which is item 7, and the BEAM's `concurrent`
still reaches the cap at 4,096,000, as it did before.

**Upstream drift.** `scripts/upstream-drift.sh` over
`compiler/src/Generate/CoreJS/Prim`, `core`'s `src/Task` and the scheduler
kernel lists no upstream commit past any merge base.

## SW16 · D607: a `String` grows at either end natively, 2026-10-07

§SW12.2 item 2, built: (d) of the order Gilbert set on 2026-10-06.

**D607: natively, a string's buffer has room at the front as well as the back,
and `++` writes in place at either end.** `geng_buffer` (`geng.h`) gains
`front`, so the bytes written are those from `front` to `used`.
`geng_prim_str_append` (`geng_prim.h`) has three cases:

- **Past the end of the left operand**, when it ends where the written bytes
  end and there is room. This is the rule it already had.
- **Before the start of the right operand**, when it starts where the
  written bytes start and there is room before them. This is the same rule
  at the other end. Every string already made views only written bytes, so
  neither write changes one. A second prepend to the same string finds
  `front` moved and copies.
- **Otherwise a copy**, into a buffer twice the result's size as before.
  Three quarters of the room goes on the side of the shorter operand, which is
  the side a fold adds to, and a quarter on the other side. Since each side
  keeps a constant share, a string grown at both ends, `"(" ++ s ++ ")"`, is
  amortized O(1) per byte as well. Room on one side only would leave it
  quadratic.

The collector needs nothing new. It moves a string's `data` by its offset from
the block, and the front room is inside the block. Two guards against
`int32_t` overflow came with it, since the old doubling wrapped past 2^30
bytes. A result longer than 2^31 − 1 bytes is a crash that names the limit,
where it had been undefined behaviour. A buffer past 2^30 bytes is not doubled.

`accept/string-append-shared` holds the sharing rule from both ends. It makes
two strings from one at the same end and shows the one they came from after
both. It also appends a string to itself, and takes a slice of a buffer and
adds to both its ends. It holds folds from the front, from both ends and with
`pushFirst`, over two- and four-byte characters. Stock passes it.

**Measured** with `./sweep.py run --probe string-build`, wall time. The
before is `results/2026-10-06-2a1bd6da08.tsv`. `wrap` is a new series,
`digit i ++ acc ++ digit i` folded `size // 2` times:

| `string-build`, native | before, 1,024,000 | before, 4,096,000 | after, 4,096,000 | node, 4,096,000 |
|---|---|---|---|---|
| `append-acc-last` (`piece ++ acc`) | 25.7 s | timeout | 0.115 s, 35 MB | 0.406 s |
| `pushFirst` | 27.9 s | timeout | 0.111 s, 35 MB | 0.384 s |
| `wrap` | — | — | 0.110 s, 41 MB | 0.434 s |
| `append-acc-first` (`acc ++ piece`) | 0.056 s | 0.102 s, 31 MB | 0.104 s, 34 MB | 0.389 s |
| `pushLast` | 0.053 s | 0.106 s, 31 MB | 0.110 s, 34 MB | 0.369 s |

Native has no flag left on `string-build`. The series that already appended
at the back are within noise. Their 3 MB more is the buffer's eight bytes
more of header, and the quarter of room now kept at the front. `join` went
from 0.92 s to 0.34 s between the two files, but that is D600 (§SW13), which
the before predates.

**The BEAM is unchanged:** `append-acc-last`, `pushFirst` and `wrap` are
quadratic there, at 5.3 s for `wrap` at 1,024,000 and 81.9 s at 4,096,000.
A binary extends only at the back. The register keeps that as its own entry.

## SW17 · Survey: building a `String` from the front on the BEAM, 2026-10-07

The register entry §SW16 left, surveyed before any code, as Gilbert asked.
Nothing is built. The two Erlang modules measured here are
`bench/beam-string/rope.erl` and `two_part.erl`, each run as
`erl -noshell -run <module> main <size>` under an 8 GB cap.

### SW17.1 · What it costs, and why

From `results/2026-10-06-2a1bd6da08.tsv` and §SW16, net of the BEAM's start:

| `string-build`, BEAM | 256,000 | 1,024,000 | 4,096,000 |
|---|---|---|---|
| `append-acc-first` (`acc ++ piece`) | 0.060 s | 0.30 s | 1.32 s |
| `pushLast` | 0.058 s | 0.31 s | 1.47 s |
| `append-acc-last` (`piece ++ acc`) | 0.61 s | 9.8 s | timeout |
| `pushFirst` | 0.60 s | 9.5 s | timeout |
| `wrap` (§SW16) | — | 5.3 s | 81.9 s |

Native takes 0.11 s for each of the last three at 4,096,000, and node 0.38 to
0.43 s.

`str_append` is `<<A/binary, B/binary>>` (`geng_prim.erl`). When `A` is the
latest result of an append, OTP writes `B` into the spare room after it rather
than copying `A`, which is why `acc ++ piece` is linear: 0.14 s at 4,096,000
in plain Erlang. A binary has no room before it, so `piece ++ acc` copies
`acc` every time. That is the same shape native had before D607, and the
BEAM's own append rule has no other end to grow at.

### SW17.2 · Three shapes

**A. Leave it**, and say so in the BEAM's release notes (register M7). The
cost is a program that takes a second on two targets and minutes on the
third, which is what D605 decided against for `Array`. The idiom is not rare.
About a dozen folds in the repository and the vendored packages build a
string from the front or at both ends, eight of them in the BEAM backend's
own `Emit.geng` and `Spec.geng` (`"fun(" ++ h ++ ") -> " ++ acc ++ " end"`)
and one in the formatter's `InsertExpressions`, and there are four calls of
`String.pushFirst`.

**B. A rope**, as V8 has: an append makes a node, and whatever reads the
string flattens it. Building is linear (0.28 s from the front at 1,024,000).
Two numbers rule it out:

| `rope.erl`, size | 256,000 | 1,024,000 | 4,096,000 |
|---|---|---|---|
| a 1-byte-piece rope, words | 2,047,504 | 8,191,504 | 32,767,504 |
| the rope read 1,000 times | 3.8 s | 34.2 s | 134 s |
| the flat binary read 1,000 times | 11 µs | 11 µs | 11 µs |

The memory could be cut by coalescing small leaves. The second cannot be
cut. V8 replaces a cons string with its flat form in place, so it flattens
once. A BEAM term cannot change, so a rope is flattened again at every read.
Any loop that reads a built string by position would turn quadratic:
`String.Parser`, `split`, `indexes`, `Dict` lookups with such a key. That
moves the hole from the writer who builds from the front to every reader,
which is worse.

**C. Two parts.** A string is either a binary or `{gs, Rev, Back}`, where
`Back` is the bytes from some split onwards and `Rev` is the bytes before it,
reversed. A prepend appends its piece, reversed, to `Rev`, and so gets the
same reuse of spare room as an append to `Back`. It is D607's rule on the
BEAM's terms: written in place when this value is the latest, copied when it
is not. Nothing flattens. A reader at a position in `Rev` reads its bytes
backwards from the mirrored offset, so a string read many times costs each
read what it costs on a binary.

| `two_part.erl`, 4,096,000 | time |
|---|---|
| fold of `piece ++ acc` | 0.35 s |
| `wrap` | 0.24 s |
| fold of `acc ++ piece` through the same append | 0.149 s |
| the same, as a plain binary today | 0.142 s |
| a walk by `next` over every character, two parts | 0.089 s |
| the same walk over the flat binary | 0.103 s |

The walk's two-part step is written for ASCII and falls back to reading
byte by byte for a longer character. It shows that a reader across the split
need not be slower; the real one decodes all four widths in place.

### SW17.3 · What C touches

1. **The 18 string primitives.** `str_from_codepoints` and `str_from_utf8`
   make binaries and do not change. `str_end` adds two sizes. `str_foldl`,
   `str_foldr`, `str_length` and `str_to_utf8` are linear today, and may
   flatten first without changing their order. Every other one reads in
   place: `str_slice`, `str_next`, `str_prev`, `str_char_at` and
   `str_offset_to_index` by position, `str_find` and `str_find_last` by
   searching each part and the bytes across the split, and `str_eq` and
   `str_cmp` by comparing a part at a time. `str_eq` of two strings of
   different sizes answers at once today, and `str_cmp` stops at the first
   difference. A flattening version of either would make every `Dict` key
   built from the front cost its whole length at each comparison. Each
   primitive gets rows in `geng_prim_rules.erl` with the split at every
   offset of a short string.
2. **A string shorter than T bytes is always a binary.** `str_append` makes
   two parts only when the result is at least T bytes, and `str_slice` always
   makes a binary. A string literal in a pattern is emitted as a binary
   pattern (`Emit.geng`, `patternLiteral`), and a two-part value never
   matches one. Under the invariant that is the right answer when the
   literal is shorter than T, since a two-part value is longer than the
   literal and so not equal to it. The longest string literal in a pattern in
   the repository, the vendored packages and the published ones is 39 bytes,
   over 420 of them. T is 64, or one more than the program's longest literal
   pattern when that is longer. The emitter knows that number.
3. **`str_eq` is inlined as `=:=`** (`Prim.geng`). It stays inlined when both
   operands are binaries and calls `str_eq` otherwise.
4. **Leaving Geng.** Every place a value leaves Geng converts it (D428,
   `ffi.md` F3): an extern's arguments, a root's answer, a server's reply, a
   message to another process. Today only a `Dict` and a `Set` have a shape of
   their own going out (`Inbound.outward`); a `String` would join them, as
   a call that answers a binary. A type that holds a `String` would then be
   walked where it is kept as it is today, and 22 of the 54 Erlang externs of
   `core` and `node` mention `String` in their type. What that walk costs is
   §EI22's measurement, made again. Coming in is unchanged: Erlang hands
   Geng binaries.
5. **The `-spec`s.** `Spec.geng` writes `binary()` for `String`. It becomes
   a named type for both forms, and the dialyzer half of the `beam` gate
   holds it.
6. **The runtime's own readers.** `geng_rt:crashed` matches a `Debug.todo`
   message with `is_binary`. Every place `geng_rt` and the `core` and `node`
   Erlang modules are handed a `String` not through an extern's conversion is
   found and flattened there.

### SW17.4 · For Gilbert

1. **Build C, or leave the hole?** Leaning: build C. It is native's D607 on
   the BEAM's terms, and B fails the test that matters.
2. **T = 64, raised per program past its longest literal pattern?** Leaning:
   yes. A fixed T with a refused pattern would make the program's text decide
   whether it compiles on one target.
3. **Does a `String` leaving Geng flatten in `Outbound`'s walk (4), or at
   each extern in its Erlang?** Leaning: the walk, since D428 already says no
   value crosses in Geng's own representation, and a two-part string is one.

### SW17.5 · The steps, in order

1. An accept case first, run on every target: folds from the front, the back
   and both ends; each reading primitive at offsets around the split; a long
   built string matched against literal patterns and compared with a flat
   one; a built string passed to an extern and sent to another process.
   Stock has to pass it.
2. `geng_prim.erl`: the form, the 18 primitives and their rules rows.
3. The emitter: `str_eq`'s inline, T, `String` in `Outbound`, the `-spec`
   type.
4. The runtime's own readers (§SW17.3, item 6).
5. Measure: `string-build` on the BEAM, then the other string probes,
   `string-scan`, `string-parser` and `json`, against
   `results/2026-10-06-2a1bd6da08.tsv`, since every reader gains a test of
   its argument's form.
6. The gates, with `beam` the one that moves.

### SW17.6 · D608, D609, D610: the decisions, 2026-10-07

Gilbert took all three leanings.

- **D608: on the BEAM a `String` is a binary or two parts, `{gs, Rev, Back}`,
  the front held reversed**, and every reader reads the parts where they are.
  It is built in §SW17.5's order.
- **D609: a string shorter than T bytes is always a binary.** T is 64, or one
  more than the program's longest string literal in a pattern when that is
  longer, so that no program is refused for the length of its literals.
- **D610: a two-part `String` is flattened in `Outbound`'s walk** (D428), as
  a `Dict` and a `Set` are converted there, and not in each extern's Erlang.

## SW18 · D608, D609, D610 built: a `String` in two parts on the BEAM, 2026-10-07

§SW17.5's steps, in its order.

**The form.** `geng_prim.erl`'s string section holds a `String` as one
binary or as `{gs, Rev, Back}`. `str_append` has five cases:

- Two binaries make two parts only when the first is at most a quarter of
  the second, and the result is at least `geng_limits:str_parts_from()`
  bytes (D609). A fold from the front passes the quarter after its first few
  pieces. Before that, each copy costs at most five times its piece, so the
  fold is linear either way. A join of two halves, as `String.repeat`
  doubles, stays one binary.
- A binary before two parts is reversed onto the end of `Rev`, and a binary
  after them is appended to `Back`. The BEAM writes each in place when that
  part is the latest result of an append, and copies it when it is not.
- Two parts appended to a longer binary, or a binary longer than the two
  parts it is put before, make one binary. No fold does this, and the copy
  costs what reversing would. The first version reversed the whole string
  into `Rev` instead, and left `String.repeat`'s result read from its slow
  side (below).
- Two two-part strings keep the longer one's parts and copy the other into
  them.

`rev/1` reads a binary as one integer, little-endian, and writes it
big-endian, 32 KB at a time. That was the fastest of four ways measured: 0.08
µs at 64 bytes and 32 µs at 64 KB, against 0.29 and 640 for a list reversal.

**The readers read in place.** `str_length` counts lead bytes, which does not
depend on their order. `str_next`, `str_prev` and `str_offset_to_index` read
the byte at the mirrored offset. `str_char_at` decodes a character in `Rev`
from its bytes there. A split always falls between two characters, since
every append joins whole strings. `str_slice` reads a range in `Rev` as one
integer, and always answers one binary. `str_find`, `str_find_last`,
`str_eq` and `str_cmp` take windows of 16 bytes, doubling at each miss, so a
match or a difference costs about its distance. `str_eq` of two sizes still
answers at once. `str_foldl`, `str_foldr`, `str_to_utf8` and
`f64_from_decimal` flatten first, since they read the whole string anyway.

**The emitter.**

- Every build, a library as well as a program, emits `geng_limits.erl`.
  `partsFrom` walks every binding's patterns with a `children` function that
  `primsIn` now shares, and answers 64, or one more than the longest string
  literal in a pattern. The fork's build reserves the name `geng_limits`
  (compiler, `Terminal/Beam.geng`).
- `str_eq` stays `=:=` when both operands are binaries, and calls `str_eq`
  otherwise.
- A `String` goes out through `geng_prim:str_flat/1` in `Outbound`'s walk
  (D610). `convertedOut` decides the walk, and `holdsCollection`, still
  `Dict` and `Set` only, decides the `-spec`, since a flattened string is the
  `binary()` the spec already says.
- `Debug.todo`'s message is flattened where it is raised.
- The `-spec` type of a `String` is `geng_prim:str()`. The four interop
  cases whose expected `dialyzer` warnings print a `Dict String` node now
  print the union.

**Held.** `accept/string-front-built-reads` reads strings built from the
front, at both ends, and from the front then the back. Each is read through
every kind of reader, against a copy made from its characters. It compares
them, puts them in a `Dict` and matches them against an 80-byte literal.
That makes its own T 81, and a 90-byte string still does not match. It
passes on all eleven targets, before the change as after, and stock passes
it. Stock's indices are UTF-16 units and its floats print differently, so
those rows compare with the copy rather than print a number.
`geng_prim_rules` gains 17 rows, 270 in all. Each reader is held to its
answer on the one binary, with the split at every character boundary of a
73-byte text of all four widths. Every append of every form to every form is
held to its bytes and to staying one binary below 64. `beam.py` compiles a
`geng_limits` of 64 beside the rules.

**Measured**, with `./sweep.py run --targets beam`. Before is
`results/2026-10-07-47087d40-beam-strings-before.tsv`, HEAD without the
change, built and swept for this; `string-build`'s before is
`2026-10-06-2a1bd6da08.tsv` and §SW16. After is
`2026-10-07-47087d40-beam-strings-after.tsv`. Net times:

| BEAM | before, 1,024,000 | before, 4,096,000 | after, 1,024,000 | after, 4,096,000 |
|---|---|---|---|---|
| `append-acc-last` (`piece ++ acc`) | 9.79 s | timeout | 0.37 s | 1.72 s |
| `pushFirst` | 9.53 s | timeout | 0.37 s | 2.00 s |
| `wrap` | 5.3 s | 81.9 s | 0.38 s | 2.01 s |
| `append-acc-first` (`acc ++ piece`) | 0.30 s | 1.32 s | 0.32 s | 1.35 s |
| `pushLast` | 0.31 s | 1.47 s | 0.31 s | 1.40 s |
| `json` `encode-string` | 0.18 s | 0.71 s | 0.17 s | 0.76 s |
| `json` `decode-string` | 0.19 s | 0.75 s | 0.23 s | 0.93 s |
| `string-parser` `chompWhile` | 0.65 s | 3.72 s | 0.63 s | 3.68 s |
| `string-parser` `loop` | 10.8 s | cap | 10.6 s | cap |

The three front-building series are linear. Node takes 0.38 to 0.43 s at
4,096,000, so the BEAM is now within five times of node there, as it is on
the series that build from the back.

**What it costs.** `decode-string` is 20% slower. Its input is `"\"" ++
String.repeat …`, two parts with a one-byte front, and every character the
decoder reads pays the test for the form. Reading one character at a time
(`bench/beam-string/` beside a binary of 1,200,001 bytes):

| per character | one binary | two parts, read in `Back` | two parts, read in `Rev` |
|---|---|---|---|
| `str_next` | 13.8 ms | 18.1 ms | 17.3 ms |
| `str_char_at` | 29.4 ms | 36.7 ms | 32.0 ms |
| a one-character `str_slice` | 32.4 ms | 46.1 ms | 55.2 ms |
| `str_find` of the next quote | 43.4 ms | 47.7 ms | 70.0 ms |

The first versions of `str_char_at` and of `str_append`'s fourth case cost
more than this. `str_char_at` built a binary to decode from, at 97 ms in
`Rev`. `str_append` reversed `String.repeat`'s doubling into `Rev`, and that
showed as `encode-string` and `decode-string` at twice their time. The
first sweep found both, and the table is after both fixes. Appending to a
binary costs about 5 ns more per call for the extra clauses: 19.6 ms for a
million appends, against 14.8. `string-scan` and the other `json` series did
not move.

Nothing native or JavaScript changed.

## SW19 · Survey: native memory, §SW12's finding 7, 2026-10-07

The register entry "Native: small objects are wide", surveyed before any
code. Its fix had three parts: a layout per task tag, one primitive for
`String.fromInt`, and buffers trimmed when they are promoted. Each part was
built as a patch to a copy of the runtime and measured against the runtime
as it is (10f053a2), on the probes that §SW12 flagged. Nothing is built in
the tree.

The patches and the driver are `bench/native-memory/`. `proto.py` takes a
probe the sweep has built, keeps its C and compiles it again with a patch.
Every run is capped at 8 GB through the sweep's own `measure`. Each patched
program printed what the base printed, on every series of `task`,
`equality`, `dict-build` and `json` at 64,000. Nothing else was run against
them: not the corpus, not `GENG_GC_STRESS`.

### SW19.1 · Where the bytes are

**Task nodes.** `struct geng_task` (`geng_rt.c:106`) holds every tag's
fields: 128 bytes, plus the header in the nursery. A `succeed` uses the tag
and a 16-byte slot, an `andThen` a continuation and the inner task, and a
binding two words. Only a reader's answer (D377) uses `give_back` and
`given`. The probe's `tasks` is `Array.map Task.succeed` over the range,
built strictly in every series. So `andThen-chain` and `await-chain`, which
never read it, spend most of their 597 MB holding 4,096,000 `succeed` nodes.

**Short strings.** A string made by `++` is a 32-byte `geng_bytes` and a
buffer: a 16-byte `geng_buffer`, and at least 32 bytes of room, since D607
gives a result under 16 bytes a capacity of 32. Promotion copies both
whole. Boehm keeps no header (D560), so a promoted 7-digit `fromInt` is
32 + 48 = 80 bytes, where it could be one 48-byte object with its bytes in
itself, as `geng_bytes_new` already makes one. §SW12's 88 bytes counted the
nursery's headers.

**`fromInt`'s appends** cost time, not memory. They are garbage in the
nursery, and the survivor is the 80 bytes above whatever made it. Natively,
`string-numbers` `fromInt` takes 0.297 s at 4,096,000 against node's 0.648.

### SW19.2 · The patches

- **`tag`**: `geng_task` is the tag and a flag, and each tag has its own
  struct and header. `succeed` and `fail` are 24 bytes, a binding 24, an
  `andThen`, `onError` or `map` 48, a bracket 32, `withContext` 24 and
  `context` 8. A reader's answer is a `succeed` with the flag set and
  `give_back` and `given` after the value, 48 bytes. The inner task is at
  the same offset in every node that has one, so `step_in` reads it in one
  place.
- **`inl32`**: in `forward`, a string of at most 32 bytes whose buffer is
  still young is promoted as one object with its bytes in itself, and its
  buffer is left behind. `inl64` is the same at 64 bytes.
- **`inlv32`**: `inl32`, and a view of at most 32 bytes into a young block
  as well.
- **`trim`**: a string's buffer is promoted with its bytes up to `used`,
  and `capacity` set to `used`. The front's room is kept, so every offset
  into the buffer still holds. A buffer that a view reaches first is copied
  whole, as now.
- **`both`**: `inl32` and `trim`.

### SW19.3 · What they measure

Peak RSS and wall time at 4,096,000. "Node" is the same run's node row in
the baseline sweep. `map2-fold`'s node row is at 1,024,000, because node aborts
at its heap limit at 4,096,000.

| series | base | `tag` | node |
|---|---|---|---|
| `task` `concurrent` | 2,714 MB, 2.87 s | 1,218 MB, 1.64 s | 1,926 MB, 2.51 s |
| `task` `sequence` | 1,044 MB, 1.30 s | 501 MB, 0.79 s | 694 MB, 1.88 s |
| `task` `map2-fold` | 1,666 MB, 1.95 s | 923 MB, 1.03 s | 674 MB, 0.62 s (at 1,024,000) |
| `task` `andThen-chain` | 597 MB, 0.71 s | 193 MB, 0.32 s | 313 MB, 0.54 s |
| `task` `await-chain` | 597 MB, 0.69 s | 192 MB, 0.31 s | 311 MB, 0.55 s |

`tag` moves no other series. It halves the task series' memory, and it is
faster as well, by as much as 2.3×. That is the nursery copying a quarter of
the bytes at each minor collection. `concurrent`, `andThen-chain` and
`await-chain` were flagged native-slower, and native is now faster than node
on every task series.

| series | base | `inl32` | `inl64` | `inlv32` | `trim` | `both` | node |
|---|---|---|---|---|---|---|---|
| `equality` `array-string` | 765 MB, 1.22 s | 509, 0.92 | 509, 0.90 | 509, 0.89 | 628, 1.07 | 509, 0.90 | 438, 1.41 |
| `dict-build` string, asc | 566, 1.83 | 431, 1.75 | 431, 1.71 | 431, 1.72 | 498, 1.72 | 431, 1.72 | 528, 4.65 |
| `dict-build` string, random | 567, 3.45 | 431, 2.79 | 432, 2.86 | 431, 2.80 | 498, 3.19 | 431, 2.83 | 540, 7.27 |
| `json` `decode-array` | 1,401, 2.34 | 1,333, 2.22 | 1,348, 2.24 | 1,333, 2.24 | 1,401, 2.29 | 1,333, 2.20 | 1,511, 5.07 |
| `json` `decode-object` | 1,077, 2.94 | 941, 2.79 | 941, 2.81 | 941, 2.79 | 1,077, 2.96 | 941, 2.81 | 1,569, 5.82 |
| `json` `decode-dict` | 1,265, 4.02 | 1,129, 3.88 | 1,129, 3.87 | 1,129, 3.87 | 1,264, 4.02 | 1,129, 3.85 | 1,562, 10.1 |
| `json` `decode-string` | 105, 0.165 | 104, 0.168 | 90, 0.163 | 93, 0.158 | 93, 0.164 | 94, 0.164 | 81, 0.105 |
| `json` `encode-string` | 99, 0.168 | 98, 0.178 | 98, 0.170 | 81, 0.159 | 97, 0.169 | 80, 0.157 | — |

Times in a row are single runs, and differences under about 5% are noise.
The integer-keyed `dict-build`, `equality` over records, custom types,
`Dict` and `String`, and `string-numbers` did not move under any patch.

Read together:

- **Inlining is the string fix.** It takes a third off `array-string` and a
  quarter off `dict-build` over string keys, which is now below node. It is
  faster as well, by up to 20% on random keys, since a promoted key is one
  object and not two.
- **32 bytes is enough.** `inl64` matches `inl32` everywhere but
  `decode-string`, where it saves another 14 MB.
- **Views add little.** `inlv32` differs from `inl32` only on
  `encode-string` (−17 MB) and `decode-string` (−11 MB). It does one thing
  the others do not. A short slice of a large young string no longer keeps
  the large one alive once promoted.
- **Trimming is mostly subsumed.** Alone it takes a sixth off
  `array-string`. On top of inlining it gains only on strings over 32 bytes,
  and of the probes only `decode-string` has those: 104 to 94 MB. No probe
  builds medium strings that live, so its general case is unmeasured.
- **`json` `decode-string` stays slower and larger than node** (0.164 s and
  94 MB against 0.105 s and 81 MB) under every patch. Its time is the
  slice-per-run appends of §SW12's JSON point, which none of these touch.

### SW19.4 · What the first plan had wrong

- **The `fromInt` primitive has no case left.** Native `fromInt` is already
  more than twice node's speed, and the memory §SW12 laid on it was the
  promoted buffer, which inlining removes for every short string, whatever
  made it. A primitive would be a new row in `Geng.Core.Prim`, the JavaScript
  kernel, the BEAM runtime and C, to save nursery garbage that no probe
  shows. It also would not have helped `"k" ++ String.fromInt k`, which is an
  append afterwards.
- **Trimming was meant as the string fix, and inlining is.** At 32 bytes and
  under, which covers numbers, keys and identifiers, a trimmed buffer is
  still a second object.

### SW19.5 · What a build has to hold

- **`tag`.** Only `geng_rt.c` reads a task's fields. `geng.h` declares the
  struct incomplete (`geng.h:362`), and the emitted C and the C externs of
  `core` and `os` reach a task only through its functions. Two layout tables
  (`succeed` and a reader's answer, which hold a slot) and four word maps
  replace `task_layout`.
- **Inlining.** A promoted short string loses its spare room. An
  accumulator of at most 32 bytes that is promoted part-way through a fold
  copies once more on its next append, and then has room again. A buffer
  shared by k short strings becomes k copies, each at most 32 bytes past the
  struct each string has anyway. A bytes transient has its bytes in itself,
  with no buffer or block, so no patch touches one, and a view of it exists
  only after `bt_to_bytes`. The `geng_bytes` keeps its `buffer` and `block`
  words, NULL, so an inlined 7-digit string is 48 bytes and not 32. A layout
  without them would change every reader of `->buffer` and is not proposed.
- **Both** move objects and change what promotion copies. That is `native`
  and the GC-stress run of `run.py` (`geng-c-gc`), and then the ten gates.

### SW19.6 · For Gilbert

1. **Build `tag`, a layout per task tag?** Leaning: yes. It halves the task
   series' memory, and native is then faster than node on all five.
2. **Inline strings of at most 32 bytes when they are promoted, views
   included?** Leaning: yes, at 32 and with views. Views cost nothing
   measurable and stop a short slice from keeping a large young block.
3. **Trim a buffer to `used` when it is promoted, with inlining?** Leaning:
   yes. It is the same rule for strings over 32 bytes, about 20 lines in the
   same function, and costs nothing measured, though no probe shows its
   general case.
4. **Drop the `fromInt` primitive from the register entry?** Leaning: yes,
   for §SW19.4's reasons.

### SW19.7 · The steps, in order

1. `tag`, with the `native` and `geng-c-gc` runs, then the `task` probe and
   the ten gates; its own checkpoint.
2. Inlining and trimming together, with an accept case: short strings built
   by `++`, by slices of a long young string and by `fromInt`, kept across
   collections in an `Array` and a `Dict`, then appended to again from either
   end, then compared and sliced. Stock passes it. Then `equality`,
   `dict-build`, `json` and `string-build` in the sweep, and the ten gates;
   its own checkpoint.
3. The register entry closed, with `json` `decode-string`'s gap left in its
   own entry.

### SW19.8 · D611, D612, D613, D614: the decisions, 2026-10-07

Gilbert took all four leanings.

- **D611: natively each task tag has its own layout**, as `tag.patch` has it:
  a `succeed` or `fail` 24 bytes, an `andThen`, `onError` or `map` 48, and a
  reader's answer a `succeed` with a flag and the two fields D377 needs.
- **D612: a `String` of at most 32 bytes whose buffer or block is still
  young is promoted as one object with its bytes in itself**, views
  included.
- **D613: a `String`'s buffer is promoted with its bytes up to `used`**, its
  front's room kept so that every offset into it still holds.
- **D614: there is no `fromInt` primitive.** `String.fromInt` stays in Geng.

Gilbert added a thought for later. When native JSON decoding is taken up,
look at whether simdjson's techniques help: SIMD instructions that find the
quotes, backslashes and structural characters many bytes at a time. It is
in the register, beside `decode-string`'s gap.

## SW20 · D611 built: a layout per task tag, 2026-10-07

§SW19.7's first step. `geng_rt.c` has `bench/native-memory/tag.patch`, with
the structs named and commented in the file's way. A source's answer makes
its event before its node, as it did before. The emitted C, the other
runtime files and the C externs did not change, since none of them reads a
task's fields.

Both native targets pass the corpus: `geng-c` and `geng-c-gc`, 445 runs and
63 skips. The `task` probe through the sweep, built by the compiler with the
runtime embedded, at 4,096,000:

| series | before | after | node |
|---|---|---|---|
| `sequence` | 1,044 MB, 1.30 s | 502 MB, 0.78 s | 694 MB, 1.88 s |
| `concurrent` | 2,714 MB, 2.87 s | 1,218 MB, 1.63 s | 1,926 MB, 2.51 s |
| `map2-fold` | 1,666 MB, 1.95 s | 923 MB, 1.02 s | aborts at its heap limit |
| `andThen-chain` | 597 MB, 0.71 s | 192 MB, 0.31 s | 313 MB, 0.54 s |
| `await-chain` | 597 MB, 0.69 s | 192 MB, 0.30 s | 311 MB, 0.55 s |

These are the prototype's numbers to within 1%. The sweep's native-larger
and native-slower flags on the task series are gone.

All ten gates other than `fmt-fuzz` pass. `run` was run again alone, since
step 2's accept case, not yet finished, had been in the corpus when the ten
ran first and stopped it. Every failure in `core-golden` and `fmt` on that
first run named that case and nothing else.

## SW21 · D612 and D613 built: a short string promoted as one object, 2026-10-07

§SW19.7's second step. `geng.c`'s `forward` promotes a `geng_bytes` of at
most `GENG_INLINE_STRING` (32) bytes, over a young buffer or a view into a
young block, as one object with its bytes in itself. `forward_buffer`
promotes a string's buffer with its bytes up to `used`, keeping the front's
room, and the `BYTES` case of `scan` takes a string's buffer through it. An
inlined string holds no pointers, so it is not queued to be scanned. The
emitted C did not change; the runtime is re-embedded.

### SW21.1 · The accept case

`accept/string-promoted` keeps strings across collections and then reads,
compares and appends to them: `fromInt` results in an `Array`, `"k" ++` keys
in a `Dict`, 1,000 ten-byte slices of a 12,000-byte string, strings of 1 to
100 characters in one, two and four bytes either side of 32, two strings
sharing one buffer, a string built from the front, and accumulators
promoted part-way through a fold. Each is handed to `churn`, which
allocates about 5 MB that dies at once, more than the nursery's 4 MB
budget. Natively, a run promotes 152 KB over 33 minor collections. Stock
passes it, and so do the other ten targets.

Three things in the case were found by running it:

- **The long string has to be young when its slices are promoted.** As a
  binding of its own it was built before `numbers`, since the bindings are
  made in dependency order, and promoted by that `churn`. A counter in a
  scratch build of `forward` showed 1,000 views reaching promotion with
  their block already old. It is now built and sliced in the expression
  that `churn` is handed. At 100,000 bytes it would have been allocated old
  in any case, past a nursery chunk.
- **No long range and no long tail call.** Without the passes
  (`geng-hs-nopasses`, `geng-hs-spec`), `Array.range 1 200000` and a self
  tail call each overflow node's stack. `churn` folds over two ranges of
  400.
- **Little live data in `churn`.** `geng-c-gc` collects the whole heap every
  thousand allocations. A `churn` that held 200,000-element arrays timed
  out there, and so did one called at every step of a fold. It is called
  16 times, and `geng-c-gc` takes about two minutes on the case.

The case was checked against a broken runtime, built and then reverted.
Inlining copied one byte short and wrote a `Z` in its place, and trimming
dropped the front's room. The `numbers`, `keys`, `slices` and `size` rows
failed for the first, and the `shared`, `built from the front`, `grown` and
`long` rows for the second.

### SW21.2 · What it measures

The sweep, native, at 4,096,000, against the same morning's baseline:

| series | before | after | node |
|---|---|---|---|
| `equality` `array-string` | 765 MB, 1.23 s | 509 MB, 0.85 s | 438 MB, 1.41 s |
| `dict-build` string, asc | 566 MB, 1.85 s | 431 MB, 1.70 s | 528 MB, 4.65 s |
| `dict-build` string, random | 566 MB, 3.43 s | 432 MB, 2.83 s | 540 MB, 7.27 s |
| `json` `decode-object` | 1,077 MB, 3.08 s | 941 MB, 2.76 s | 1,569 MB, 5.82 s |
| `json` `decode-dict` | 1,264 MB, 4.22 s | 1,129 MB, 3.82 s | 1,562 MB, 10.1 s |
| `json` `decode-array` | 1,401 MB, 2.36 s | 1,333 MB, 2.21 s | 1,511 MB, 5.07 s |
| `json` `decode-oneOf` | 1,402 MB, 2.75 s | 1,333 MB, 2.59 s | 1,530 MB, 5.42 s |
| `json` `encode-object` | 1,578 MB, 3.32 s | 1,265 MB, 2.88 s | 1,592 MB, 6.71 s |

Nothing else in `equality`, `dict-build`, `json` or `string-numbers` moved
by more than noise. `string-build`'s nine series are 0.075 to 0.34 s, as
after D607. The sweep raises no flag on these five probes, where the
baseline had `dict-build` over string keys and `array-string` larger than
node.

**Two of §SW19.3's numbers were noise.** `json` `encode-string` and
`decode-string` each have two peaks from run to run, with or without these
changes: 80 or 98 MB for the first, 89 to 105 MB for the second, measured
four times each on D611's runtime and on this one. So the gains §SW19.3 gave
to views on `encode-string` (−17 MB), to `inl64` on `decode-string` (−14) and
to trimming on top of inlining (−10) are inside that spread, and nothing in
the sweep measures views or trimming apart from inlining. Views are kept for
the reason D612 gives, that a short slice no longer keeps a long young
string. Trimming is kept as D613 decided. Alone it took `array-string` from
765 to 628 MB, which is real, and it is the same rule for the strings past
32 bytes that no probe keeps. 32 stays, since 64 measured no better.
`decode-string` stays 0.16 s against node's 0.105, in the register.

All ten gates other than `fmt-fuzz` pass. `core-golden` and `fmt` were run
again after the new case's goldens were recorded. `beam` was run again alone
after `probe-app-stop`'s driver exited early under all ten, as the register
has recorded before.

## SW22 · core 7.5.0: the upstream drift, 2026-10-08

`scripts/upstream-drift.sh` over every checkout lists nothing new in
`compiler`, `compiler-common`, `compiler-node`, `node`, `test`,
`test-runner-node` or `gren-effectful-tests`, and 27 `core` commits, 2026-07-31
to 10-05: the 7.5.0 release and the fixes before it, most of them for reports
filed from here. Every one touches a file the fork has rewritten, so each was
read against the fork's code rather than merged.

**Already in the fork (17).** The fix is the fork's own, made when the report
was written or when the code was ported, and the corpus entry or core test
named in `scripts/upstream-seen.tsv` holds it:

| commit | fixes | the fork's |
|---|---|---|
| `3525e69` | `closeWritable` succeeding before the close | `packages/stream` waits on `writer.close()` |
| `43c356b` | `String.toInt` rounding near 2^53 | `toInt` is Geng over a 32-bit `Int` (D2); past 2^31 it is `Nothing` |
| `4c8503f` | `Crypto`'s missing `break`s | `packages/crypto` reads length and curve in Geng (§H17) |
| `e9a7a0e` | `Array.initialize -1` crashing (core#167) | D242, `accept/array-empty-build` |
| `7be0d24` | `Char.fromCode` throwing (core#149) | `fromCode : Int -> Maybe Char` (C8) |
| `a1d8c5b` | `Bytes.flatten` ignoring a view's offset (core#137) | D179, `accept/bytes-flatten-slices` |
| `ab7cda9` | `Bytes.toString` dropping a BOM (core#155) | §Q14, `accept/bytes-tostring-bom` |
| `b7ee79d` | `getHostEndianness` always LE (core#164) | §BY13.2, the same fix |
| `14c08ab` | `Decode.fail` crashing (core#152), `Decode.bytes` reading past a slice (core#154) | D179, `accept/bytes-decode-fail`, `accept/bytes-decode-slice-bounds` |
| `eeec655` | port `Bytes` carrying the whole buffer (core#153) | `Platform.js` is gone with P3; `@extern`'s view keeps the window |
| `ff800df` | `errorToString`'s path reversed (core#161) | §O12, `accept/json-kernel-edges` |
| `969cde6` | `split ""` cutting a code point (core#163) | D484, `accept/string-split-astral` |
| `7c95136` | stream exceptions caught by the kernel (core#142) | `packages/stream`'s `then(ok, err)`; upstream's fix is a new bug, below |
| `0a30784`, `04e2eb1`, `98c3594` | the UTF-16 unit family, and code-point `lastIndexOf` and `indices` (core#148) | D164 deleted the unit family; the fork's are code points already (§T15) |
| `6636098` | code-point `firstIndexOf` (core#148) | §T15; its `firstIndexOfFrom` is D637 |

`14c08ab` also makes `Decode.bytes` copy. The fork's stays an O(1) view, which
cannot reach past its window because every read goes through the view's own
offset and length; its doc comment, which said "copy", now says so. The other
seven are tooling: devbox and `gren.json` versions, the changelog, the release,
stale `.pkg.gz` files, and `118f006`, which removes a test of `d4b1995`'s.

**Held (2).** `d4b1995`, `Array.maxLength`, waits on D605 as §SW14 left it.
Its constant cannot be ported as written: `(2^32) - 1` is −1 in a 32-bit `Int`,
which would clamp every count to empty. `4250172`, `keyword`'s boundary, waits
on a letter table as §SW14 left it; upstream has since opened core#171, a
`keyword` that takes the boundary as an argument, which is the digit report's
suggestion.

**D637 (2026-10-08): the fork carries three of 7.5.0's additions.**
`Result.sequence` (`585ddf8`), `String.firstIndexOfFrom` (`6636098`) and
`Char.replacementChar` (`7be0d24`) are new API with no target work, and a Gren program that uses them compiles
unchanged. `Result.sequence` is upstream's, over `Array.Builder`, which imports
nothing that imports `Result`. `firstIndexOfFrom` walks to the start index
with `offsetAfter`, or uses it as the offset when every code point is one
offset wide, as `slice` does, and then `primFind`s. It keeps the fork's
empty-needle answer: `firstIndexOfFrom n "" s` is `Just n` for `n` up to
`count s`, where 7.5.0 answers `Nothing` at the end. `replacementChar` is
U+FFFD. Upstream added it as `fromCode`'s fallback, which the fork's `Maybe`
does not need, but `Maybe.withDefault Char.replacementChar` is its use here.
`accept/core-7-5-additions` holds all three on every fork target, under a new
`core-7-5-additions` feature that stock's 7.4.2 lacks.

**Two upstream regressions, both run on stock.**

- `7c95136` moves each stream operation's `.catch` in front of its `.then`.
  A `.catch` that returns resolves the chain, so on a rejection the binding
  calls back twice, and the second call replaces whatever the process waits
  on next. After a failed `write`, a `Process.sleep 200` in `onError` is
  skipped, and a line printed after it comes out before a line another
  process prints at 100 ms. After a failed `read`, the `.then` destructures
  `undefined`, and node exits 1 with a `TypeError`. 7.4.2 does neither.
  `docs/upstream/core-stream-rejection-runs-both-callbacks.md`, with
  `~/prj/gren-bug-reports/2026-10-08-stream-rejection-runs-both-callbacks`.
  core#169 asks for the same change in `Crypto`, so the report says so.
- `6636098` and `98c3594` make `indices` test every code point, so it counts
  overlapping matches (`indices "aa" "aaaa"` is `[0,1,2]`, where 7.4.2 and
  `unitIndices` give `[0,2]`), and never test the end, so
  `firstIndexOf "" ""` and `lastIndexOf "" "abc"` are `Nothing` where 7.4.2
  gives `Just 0` and `Just 3`. The fork keeps 7.4.2's answers, which
  `accept/string-kernel-edges` holds.
  `docs/upstream/core-string-indices-ascii-answers-changed.md`, with
  `~/prj/gren-bug-reports/2026-10-08-string-indices-ascii-answers-changed`.

Neither is filed; both wait for Gilbert's review.

**Found on the way, and registered.** On native, `Array.Builder.empty n`
followed by a single `pushLast` allocates all `n` elements at once: the first
write sizes the buffer from the capacity hint (`geng_transient_writable`). A
hint of 2^31 − 1 asks for about 16 GB. On node, `new Array(n)` is sparse and
costs nothing, so the same program runs there. This was read from the code,
not run.

`core`'s suite moves from 810 to 838 with upstream's tests the fork passes:
five for `Bytes` (flatten, the BOM and a round trip, `Decode.bytes` and
`Decode.fail`), six for `initialize` and `repeat`, three for `Result`
(`sequence`'s two and `firstOk` with the `Ok` last), the astral `split`,
`startsWith`'s two, and four for the index functions. Seven are the fork's
own: four more for `firstIndexOfFrom` (an astral start, a start below 0, an
empty needle at the end and past it), a capacity below 0 in `Array.Builder`,
since upstream's test compares two `Builder`s, which have no `Eq` here, and
`fromCode -1` and `replacementChar` in `Char`.

The gates other than `fmt-fuzz`, since no syntax changed: all eleven pass.
`run` takes `accept/core-7-5-additions` on all ten Geng targets and skips it on
stock, whose core is 7.4.2; `core-golden` gains the case's dumps and moves no
other case's Core, only the deps hashes; `embed` has 126 pure cases, 120
passing; `wire`'s reports grow by the one module, 265 against 264, and its
encoded bytes by 0.2%; `suites` holds core at 838. `beam` passed after a rerun
alone for `otp-state-machine`'s named timeout, timing under the parallel run.

## SW23 · A Builder's capacity hint is capped, 2026-10-09

§SW22 registered, from the code, that a native `Array.Builder.empty n`
allocates all `n` elements at its first push. `bench/sweep`'s new
`library/array-builder-hint` probe runs it: an array built by pushes under an
exact hint, no hint and 2^31 − 1, and `initialize` and `repeat`, which pass an
exact count, each of `Int`s and of `String`s, from 1,000 to 16,384,000.

**What it found.** Natively, the `String` series under 2^31 − 1 failed at
1,000 on its 4 GB cap: the first push allocated 2^31 − 1 pointer-sized slots
and cleared every one, 16 GB of writes, and run alone under 8 GB it was killed
after 3.6 s. The `Int` series passed, because its buffer is atomic and
uncleared and Linux lends the pages without touching them; it still took
20 MB at 1,000 against 8 MB. Node did not crash, but the hint cost it too:
`new Array(2^31 − 1)` is a dictionary, and filling it took 7.42 s and
1,402 MB for 16,384,000 `Int`s, against 0.60 s and 446 MB with no hint, and
16.7 s for `String`s against 3.16. The BEAM ignores the hint
(`tr_new(_Capacity)`).

**D638 (2026-10-09): `Array.Builder.empty` takes a hint above 65,536 as
65,536, and `core`'s own loops, which know their count, call `T.new`
directly.** A hint is a guess, and may come from a program's input; a count
`core` computes from an array or dictionary it holds is not. So the cap is in
`Builder.empty`, the one door through which a guess comes in, on every target,
and not in the runtime, which cannot tell a guess from a count: capping what
a native first write allocates, as the register proposed, would also have
capped `initialize`, `map` and every other loop over `T.new len`.
`Result.sequence`, `Json.Decode`'s `array` and key-value pairs, and
`Json.Value`'s three builders used `Builder.empty` with a count they held, and
now use `Array.Transient.new`. `packages/os`'s `Os.Internal` passes a
`Bytes` length to `Builder.empty`, from outside `core`, and is capped like any
caller. 65,536 is 512 KB of pointers natively: what a lying hint can cost a
single push.

Also in `geng_transient_writable`: growth doubled `capacity` as an
`int32_t`, which overflows past 2^30 elements; it doubles in 64 bits and stops
at 2^31 − 1.

**Measured** at 16,384,000 (`results/2026-10-09-a7b46f72-builder-hint-after.tsv`;
the before numbers were taken from the same probe on `a7b46f72` and are written
here, since the two runs shared a results file name):

| series | native before | native after | node before | node after |
|---|---|---|---|---|
| `Int`, hint 2^31 − 1 | 0.193 s, 86 MB | 0.205 s, 134 MB | 7.42 s, 1,402 MB | 0.555 s, 396 MB |
| `String`, hint 2^31 − 1 | out of memory at 1,000 | 1.84 s, 1,017 MB | 16.7 s, 1,553 MB | 3.11 s, 753 MB |
| `Int`, exact hint | 0.172 s, 69 MB | 0.211 s, 133 MB | 0.299 s, 185 MB | 0.562 s, 395 MB |
| `String`, exact hint | 1.74 s, 949 MB | 1.84 s, 1,017 MB | 2.69 s, 594 MB | 3.29 s, 839 MB |
| `Int`, no hint | 0.206 s, 134 MB | 0.201 s, 134 MB | 0.601 s, 446 MB | 0.596 s, 446 MB |
| `Int`, `initialize` | 0.167 s, 69 MB | 0.177 s, 69 MB | 0.298 s, 185 MB | 0.295 s, 185 MB |
| `Int`, `repeat` | 0.156 s, 70 MB | 0.162 s, 70 MB | 0.262 s, 185 MB | 0.272 s, 184 MB |
| `String`, `initialize` | 1.73 s, 949 MB | 1.74 s, 948 MB | 2.64 s, 594 MB | 2.70 s, 594 MB |

`initialize` and `repeat` cost what they did. A huge hint now costs what no
hint costs, on both targets. The price is the exact hint above the cap, which
now also costs what no hint does: 0.17 to 0.21 s natively and 0.30 to 0.56 s
on node for 16 million `Int`s. A program that builds an array that large
from a count it trusts is the one that pays; `Array.initialize` is how it
avoids paying.

Upstream's `d4b1995`, still held on D605 (§SW22), clamps the same hint to
`Array.maxLength`, 2^32 − 1. That is a bound on what an `Array` can hold, not
on what a guess may reserve, and would not have helped here: 2^31 − 1 is
under it. The two compose if D605 takes it.

`accept/array-builder-huge-hint` holds the rows on every target: 2^31 − 1
before one push, nine, `Int`s, a record and an `append`, `fromArray`, a hint
of 65,537 and a negative one. Natively without the cap it fails with Boehm's
"out of memory". Its sizes are small, since `geng-hs-nopasses` has no tail
calls and `Array.range 1 70000` overflowed node's stack there; the sizes are
the probe's.

The probe also flags `native-larger` on the `String` series, 941 MB against
node's 546 at 16,384,000 under `initialize`, before and after: the Strings
themselves, which D612 and D613 narrowed and did not close. Not changed here.

**The gates.** Core's own sizing calls (`Result.sequence`, two in
`Json.Decode`, three in `Json.Value`), which knew their count exactly, now
call `Array.Transient.new` as `initialize` does, so the cap never reaches
them. `core-golden` moves for that: 60 cases' link reports gain one binding
before the passes, `maxHint`; `core-7-5-additions`, whose `Result.sequence`
no longer goes through `Array.Builder.empty`, loses two before the passes and
one as emitted, and its mono and passed Core move with it; the deps hashes
move. `beam`'s dialyzer finds 10 dead clauses where it found 11: the one it
dropped was `clamp`'s in `Json.Decode`'s array decoder, which now calls
`Array.Transient.new`, and `harness/beam.py` says so. `wire`'s reports count
266 distinct pre-pass modules where they counted 265, the new case, and 848
post-pass ones where they counted 828. The other eight gates pass unmoved. The run's `beam` also failed `interop/server-release`, the third
case of the timing kind fixed beside this (`open-items.md`); it passed on
the rerun with the fix.

## SW24 · `Debug.log` on every target, 2026-10-09

`Debug.log` reached `core`'s kernel binding, `Gren.Kernel.Debug.log`, which only
JavaScript has. Natively `Low` refused it ("kernel:Debug.log is referred to and
not defined") and the BEAM refuses every kernel module, so a dev build that
logged ran on node alone. `core.md` C13 had the primitive for it since M1a,
`debug_log`, and S8's barrier is written against it, but nothing produced it:
`Core.Pass.Inline` already refused to copy a body holding one, and that was all.

### D640 · `Debug.log` is `debug_log`, on standard error everywhere

`core`'s `Debug.log` renders its line with `inspect` as before (D158) and hands
it to `@prim("debug_log") debugLog : String -> a -> a`, a binding of its own,
whose type `Canonicalize.Prim` now carries. Each backend writes the line and a
newline on **standard error** and answers the value:

| backend | `debug_log` |
|---|---|
| JavaScript | `_Debug_log`, beside `_Crash_todo` in the helpers every program carries: `console.error` |
| BEAM | `geng_prim:debug_log/2`: `io:put_chars(standard_error, …)`, which is synchronous |
| native | `geng_prim_debug_log_<shape>`, one per shape (D505), over the runtime's `geng_debug_log`, which flushes standard output first; `Print` already computed a `debug_log` into a temporary, so logs keep their arguments' order (D506) |

Standard error was Gilbert's choice, made for every target at once. Stock
Gren's `console.log` writes on standard output, so on JavaScript this departs
from stock, and the release notes say so (`open-items.md`). A log on standard
output is mixed into the program's own: a program whose output is read by
another loses that output's shape the moment it logs. `Gren/Kernel/Debug.js`,
which held only the old binding, is deleted from the fork's `core`.

`--optimize` still refuses `Debug` before anything is emitted, by its module
(`Nitpick.Debug`), so a release build never reaches the primitive; nothing
there changed.

### S10's case

`accept/debug-log-barrier` is S10's obligation. It had nowhere to live while
`run.py --optimize` compiled every accept case (§G46.6), but the key it needed
was already there: `"debug": true`, which `run.py --optimize` has honoured
since D346, and no other gate compiles with `--optimize`. A new `stderr` key in
`case.json` holds what every target writes on standard error, line for line,
beside D441's `stderr-js`, which holds `Log`'s lines on JavaScript and natively
only.

The case logs a constant inside a loop, which a hoisting pass would write once;
two equal logs added together, which a pass sharing them would write once; a
log in a `let` binding that is never read; and a value of each native shape.
It passes on the ten Geng targets the first time, `geng-c-gc` among them;
stock skips it for `classes` and `inspect`. With one of its lines changed the
`stderr` check fails, so the check can fail.

**The gates.** All eleven other than fmt-fuzz pass. core-golden adds the case
and moves `core.Debug`'s hash, before the passes and specialized, and nothing
else: no other case's link or Core moves, `debug-todo`'s included, since its
`Debug.todo` is untouched. `accept/prim-coverage` (D337) failed at first,
`debug_log` being live and unreached, and lists it in `prims-unreachable` now:
a program that reaches it is one `--optimize` refuses, and the case would lose
its `--optimize` runs to reach it. `debug-log-barrier` reaches it instead, and
`core-golden.py`'s check says so. fmt failed for the same goldens and passes
with them. beam's prim table holds at 175 names, since `debug_log` was in the
compiler's table already and is unreached by the case on both sides; wire's
reports grow by one pre-pass module and three post-pass ones. The case passes
in `cache` and as a library in `embed`, where only its output is compared.

## SW25 · The two held core commits, 2026-10-09

§SW22 left two of `core` 7.5.0's commits undecided, each waiting on something
§SW14 named: `4250172` on a letter table, `d4b1995` on D605. Read again, the
table was most of the way built and `d4b1995` waits on nothing. Both are
decided, and `scripts/upstream-drift.sh` lists no undecided commit in any
checkout.

### D641 · `keyword` ends a word at a letter or number in any script

**`String.Parser.keyword` takes a character of general category `L*` or `N*`,
or `_`, as carrying the word on, from `core`'s pinned Unicode table.** That is
core#144's fix with the digits kept, which is what
`docs/upstream/core-keyword-matches-before-a-digit.md` proposes to upstream.
`keyword "let"` refuses `letés`, `let１`, `let١`, `letⅠ` and `let²`, as it
refused `letters` and `let1`, and matches the front of `let!`, `let😀` and
`let` followed by U+00A0.

The table §SW14 said was missing is one more output of
`scripts/unicode-tables.py`, which already wrote `Unicode.Tables` from the
pinned UCD (`unicode.md` U2): `wordRanges`, the letters and numbers above ASCII,
775 ranges and 147,534 codepoints of Unicode 17.0.0. `Unicode.Lookup` reads it
as `isLetterOrNumber`, which answers below 128 with `Char.isAlphaNum`; the
generator refuses a database in which the ASCII letters and digits are anything
other than `0`–`9`, `A`–`Z` and `a`–`z`, as it does for `Compiler.Parse.Letters`.
`String.Parser.Advanced.keyword` asks it, or `_`, through `isKeywordInner`,
upstream's name.

It is not upstream's code: `\p{L}` is a regex, and a regex asks the host's
Unicode version, which U2 forbids. Upstream's four tests are carried into
`core`'s suite, with four of the fork's: an ASCII digit, an Arabic-Indic digit,
a Roman numeral and `_` after the keyword, and a no-break space that does not
carry it on. Against the old `keyword`, five of the nine fail, the ASCII ones
having passed before. The suite moves from 838 to 847.

`accept/parser-keyword-boundary` holds the eighteen rows on every Geng target,
under a new feature, `keyword-unicode-boundary`, since stock is held at 7.4.2.
Each row runs `keyword "let"`, and then `keyword "let"` followed by `end`, and
says which refused it.

**Combining marks are not word characters.** `let` followed by U+0301 matches
the keyword and leaves the accent, splitting a grapheme. Neither core#144, nor
upstream's fix, nor the report asked for `M*`, and `Compiler.Parse.Letters`,
which is the language's rule for a name, has none either. Nothing pins it: the
fork's suite has no row for it, so a later decision to add `M*` moves no test.

`compiler-common` keeps its own `keyword`. A Gren name continues with a
letter (`Compiler.Parse.Letters`) and takes no digit above ASCII, so the
language's boundary is still not `core`'s; its comment, which said `core`'s was
ASCII, now says so.

**The cost.** `wordRanges` is 1,550 `Int`s, absent from a program that never
calls `keyword`. `gren-toml` calls it for `true` and `false`, so the front end
carries it: `app` grows from 4,857,791 to 4,868,645 bytes, 10,854 bytes or
0.22%.

### D642 · `Array.maxLength` is not taken

**Upstream's `d4b1995` is recorded as not taken.** It adds `Array.maxLength`,
2^32 − 1, and clamps `initialize`, `repeat` and `Builder.empty` to it. In Geng
an `Int` is 32-bit (D2), so no count reaches 2^32 − 1 and the clamp would
never fire, and the constant as written, `(2^32) - 1`, is −1, which would clamp
every count to empty (§SW22). `Builder.empty`'s hint is capped at 65,536 by
D638, which is the case that ran out of memory. The BEAM's lower limit,
16,777,215 elements, is D605's to remove and is unchanged by any clamp: a
constant naming 2^31 − 1 would be false there until it is.

§SW14.1 said the commit "follows from" D605. It does not: what it would add to
Geng is a name for a limit no `Int` can pass on JavaScript and natively, and a
wrong one on the BEAM. A program written against 7.5.0 that names
`Array.maxLength` does not compile against the fork; none in the corpus or the
ported suites does.

**The gates.** All eleven other than fmt-fuzz pass. core-golden adds
`parser-keyword-boundary` and moves `core.String.Parser.Advanced`,
`core.Unicode.Lookup` and `core.Unicode.Tables` and nothing else, in every
case that links them; fmt failed on the same goldens and passes with them.

## SW26 · The allocating-recursion cliff, analysed, 2026-10-09

The register's entry from `m3-embed.md` §EM6: natively, `deepAlloc` reached
8,000,000 frames in 1.45 s and had not reached 16,000,000 after 588 s. The
cause was inferred there and not verified. This section verifies it, measures
a prototype fix, and finds a second problem behind the first. Nothing is
built; the runtime is unchanged.

### The probe

`bench/sweep/probes/depth/alloc-recursion` is the sweep's first `depth`
probe, native only, since node's stack ends near ten thousand frames. It
recurses `size` frames deep, keeping on each frame nothing (`none`, the
control), a young `String` (`string`, `deepAlloc`'s shape: `s ++ "x"`), or a
young one-element `Array` (`array`). The first version of `string` added
`String.count s` on every frame, which is linear, and took 89.8 s at 1,000,000
for that reason alone; it reads `String.isEmpty` now.

On a quiet machine, before any change:

| frames | `none` | `string` | `array` |
|---:|---:|---:|---:|
| 1,000,000 | 0.050 s, 18 MB | 0.185 s, 85 MB | 0.187 s, 73 MB |
| 4,000,000 | 0.088 s, 64 MB | 0.938 s, 365 MB | 0.461 s, 252 MB |
| 8,000,000 | 0.144 s, 125 MB | 1.718 s, 683 MB | 1.019 s, 511 MB |
| 16,000,000 | 0.257 s, 247 MB | timeout (60 s) | 2.326 s, 1,045 MB |
| 32,000,000 | | | more than 120 s |

Outside the sweep, `string` takes 4.24 s at 12,000,000 frames and more than
120 s at 14,000,000, and a run deep enough to exhaust the 1 GiB stack, at
100,000,000, had not crashed after 300 s.

### The cause, verified

The inference in §EM6 holds, and the code says why every allocation pays.
Each frame's young object is pinned, since only the stack points at it, and a
pinned object is never moved. At 12,000,000 `string` frames the nursery has used
15,693 of its 16,384 chunks (`GENG_NURSERY_STATS`), and somewhere before
14,000,000 the pinned objects fill the whole 512 MiB reservation. From then on,
`alloc_slow` finds no chunk, runs `minor()`, still finds none, and allocates
old. It leaves the bump pointer unset, so the next allocation takes the same
path: a minor collection for every allocation, each scanning the whole stack
and sorting every word in it that points into the nursery.

`perf` over a run at 14,000,000 frames confirms it: all the time is in
`minor_scan` (31%), the candidates' `qsort` (`msort_with_tmp` 27%,
`by_address` 9%) and its `memmove` (14%), called from `geng_alloc_slow` under
`geng_prim_str_append` while the recursion is still going down. `gdb` cannot
attach here (Yama's `ptrace_scope`); `perf record` of a child can.

### A prototype: once the reservation is full, collect by budget

When pinned objects fill the reservation, the prototype marks the nursery
full, and every allocation goes old through the path a large object takes. That
path counts old bytes and runs a minor collection after a budget's worth, as
D592 does. The flag is cleared by the first collection that frees a chunk.
About ten lines of `geng.c`; `bench/sweep/probes/depth/alloc-recursion/full.patch`
holds them, in the form `runtime_patch` takes.

Nothing new is reachable. With the reservation full no young object is made,
so every young object left is one the last collection pinned. That is the
state the runtime's existing fallback already allocated old in. The prototype
only stops it from collecting again at every allocation.

| frames | `string` before | `string` prototype | `array` before | `array` prototype |
|---:|---:|---:|---:|---:|
| 8,000,000 | 1.718 s | 1.716 s | 1.019 s | 1.008 s |
| 16,000,000 | timeout | 4.285 s, 1,390 MB | 2.326 s | 2.323 s |
| 32,000,000 | | 8.86 s, 6,179 MB | more than 120 s | 4.72 s, 2,041 MB |
| 100,000,000 | no crash in 300 s | crash in 8.86 s, 6,737 MB | | |

Below the cliff nothing moves; `none` is unchanged at every size. At
100,000,000 frames the stack-exhausted crash, D19's, arrives in 8.86 s with its
message ("stack exhausted: the program recursed deeper than its 1 GiB stack")
and exit 1. The prototype has not been through the gates.

### What it uncovers: Boehm's mark stack overflows behind a deep `String` recursion

Past the cliff, `string` grows a second problem. At 24,000,000 frames
Boehm's full collections print "Mark stack overflow; current size: 4096
entries" 5,643 times, and its heap reaches 20.7 GB of address space; at
32,000,000, 5,707 times and 42.4 GB, with 6.2 GB resident. At 16,000,000 there
is no overflow and the heap is 144 MB. `array` at 32,000,000 has no overflow
and a 160 MB heap, and `none` has none at 64,000,000. So it is the deep
`String` recursion's, behind the nursery: Boehm's mark stack stays at 4,096
entries while it reports overflowing. Why is not known: neither what pushes
that many entries, nor why the stack does not grow. Under the current runtime
nothing reaches that depth in a time anyone waits for, which is why it was
never seen.

### What the fix would be

1. **The prototype, built** as a decision: a full reservation collects by
   D592's budget. A `native.py` program with a small reservation
   (`-DGENG_RESERVE`) would hold it: quadratic before, linear after, in a
   second rather than at 14,000,000 frames. With the gates, and `geng-c-gc`'s
   stress, since the full state allocates old with young objects still
   pinned.
2. **The mark stack overflow**, surveyed before it is fixed: what Boehm is
   marking, whether `GC_set_mark_stack_size`-style tuning or the roots this
   runtime pushes (the nursery's chunks, `N.remembered`, which grows by one
   entry for every object allocated old while full) are the cause.
3. **Not now: a larger reservation.** Address space is cheap, and 8 GiB would
   push the cliff past where a 1 GiB stack ends for these shapes. But a frame
   can pin any number of bytes, so the full state is still reachable, and 1
   is needed either way.

The register entry stays open with this section's findings.

## SW27 · D643 built: a full reservation collects by budget, 2026-10-09

### D643 · A nursery full of pinned objects allocates old and collects by D592's budget

**When pinned objects fill the whole reservation, the nursery is full: every
allocation is old, through the path a large object takes, and a minor
collection runs after a budget's worth of old bytes, as D592's does. The
first collection that frees a chunk ends it.** It is §SW26's prototype
unchanged, ten lines of `geng.c`: a flag `N.full`, set where `alloc_slow` found
no chunk after collecting, cleared or set again by `take_stock` after every
collection. The nursery's comment in `geng.c` says so. Before it, the full
state collected again at every allocation, each time over the whole stack.

The reservation is `GENG_RESERVE`, 512 MiB unless a compile says otherwise, so
that a test can fill it in a second. Nothing ships with another value.

**`harness/native/full-reservation`** holds it in `native.py`: a recursion a
million frames deep that keeps a young `String` on every frame, compiled with
`-DGENG_RESERVE=(4<<20)`, so its pinned objects fill the reservation about
a hundred thousand frames down. A program's directory may now give `cflags`,
compile flags of its own, and `timeout`, how long one run may take; this one
gives 30 seconds. Every program's run is now in `capped`'s 4 GB scope. With
D643 each of the three compiles answers in 0.13 to 0.16 s and 117 to 135 MB,
using all 128 chunks, with three minor collections, two of them by the old
budget. With `full.patch` taken back out the `clang -O2` binary had not
finished after 600 s, and the gate says it took more than 30. It cannot run on
`geng-hs`, whose stack ends near ten thousand frames, and its `divergence`
says so.

Under `-DGENG_GC_STRESS=1000` and UBSan, with a 1 MiB reservation, the same
program gives the right answer in 50.1 s after 4,000 minor collections and
1,001 full ones: the full state allocates old with young objects still
pinned, and nothing it left behind was freed or moved under a reader.

**The sweep.** `alloc-recursion` after D643, with the front end rebuilt so
that `geng make` carries the new runtime
(`results/2026-10-09-2ce1ef4a89-alloc-recursion-d643.tsv`):

| frames | `none` | `string` | `array` |
|---:|---:|---:|---:|
| 1,000,000 | 0.052 s, 18 MB | 0.194 s, 85 MB | 0.197 s, 73 MB |
| 4,000,000 | 0.094 s, 64 MB | 0.993 s, 365 MB | 0.489 s, 252 MB |
| 8,000,000 | 0.162 s, 125 MB | 1.791 s, 683 MB | 1.068 s, 511 MB |
| 16,000,000 | 0.283 s, 247 MB | 4.548 s, 1,390 MB | 2.441 s, 1,045 MB |

`string` at 16,000,000, a timeout before, takes 4.55 s; below the cliff nothing
moved. The sweep still flags `string`'s time from 2,000,000 to 4,000,000,
slope 1.63, which §SW26's run before any change flagged too (0.336 s to
0.938 s); it is below the reservation and not D643's.

`full.patch` is now D643 in the form `runtime_patch` takes, so naming it puts
the cliff back. `canaries/d592.patch` is written again against the new
`geng.c`, with D643 left in, since both touch `alloc_slow`.

**The gates.** All eleven other than fmt-fuzz pass, `native` with eleven
programs. `sweep.py canaries` catches every canary with the new
`d592.patch`, `partition` staying the open question it was.

## SW28 · Survey: why the heap reaches 42 GB behind a deep `String` recursion, 2026-10-09

§SW26 found that past about 20,000,000 frames `string` printed "Mark stack
overflow" thousands of times and Boehm's heap reached tens of GB of address
space. Nothing is built here; the runtime and the build are unchanged.

**The overflow is not the cause.** The heap grows because every page of new
memory looks black-listed to Boehm, and that is because the stack's false
references fill Boehm's black list, a table of 2^18 bits indexed by page
number modulo 2^18. A stack and nursery that together span a GiB of address
space set nearly every bit.

### What happens, at 24,000,000 frames

Built from the sweep's own C, with `GC_PRINT_STATS`: 6.50 s, 3.7 GB resident,
and Boehm's heap at 19.7 GB after three collections in the whole run. All
5,643 overflows are inside the third, which then grows the mark stack to 8,192
entries; it grows only by doubling at the end of a collection, which is why it
is near 4,096 whenever it is seen. After that collection Boehm grows its heap
2,472 times, 8 MiB at a time, from 165 MB to 20 GB, while about 280 MB is
allocated.

What is allocated is ordinary. A count in `old_alloc`: 10,583,763 objects of
32 to 63 bytes, 339 MB, the `String`s each frame keeps once the reservation
is full, and the shared buffer `s ++ "x"` writes into, reallocated seven times
from 1.3 MB to 38 MB. At exit Boehm counts 21.7 GB of heap and 28 MB of it
free: the heap is not full of objects, it is full of blocks it will not use.
`GC_dump` says why: every heap section from the third on is entirely
black-listed (`2048/2048 blacklisted`).

### Where the black list comes from

Boehm black-lists a page that a word it scans points into without pointing
at an object, so that it will not later put an object there for the false
pointer to keep alive. For a pointer-holding object it refuses a black-listed
page, and grows the heap instead. The table is `PHT_HASH`, the page number's
low `LOG_PHT_ENTRIES` bits. nixpkgs builds `libgc` without
`--enable-large-config`, so `LOG_PHT_ENTRIES` is 18, and the table covers
exactly 1 GiB of address space before it wraps.

A Boehm built from the same 8.2.12 source with a recorder in
`GC_add_to_black_list_stack` and `_normal`: the third collection records
63,408,944 false references to 258,207 distinct pages, all but 89 of them from
the stack. 258,187 of them are one contiguous run, the program stack's used
part, about 496 MiB of saved frame pointers and pointers into it, and the
whole nursery reservation, 131,056 of its 131,072 pages, each pinned `String`'s
address on its frame. Neither is ever Boehm's heap, and black-listing them
would cost nothing in a large table. In this one a contiguous run of 1,008 MiB
sets 258,187 of 262,144 bits, so the next page asked for anywhere is
black-listed with a probability of 98.5%.

The collection comes at depth because the shared buffer's growth to 38 MB
starts it. `array` keeps its objects the same way, but no full collection
starts while its stack is deep: at 32,000,000 frames the recorder sees 22
pages, and its heap is 160 MB. So any program that has a full collection while
its stack and the nursery span about a GiB is exposed. D19's stack is 1 GiB,
which alone is the table's span.

### The table's size, measured

The same source, built threaded as the program needs it, linked in place of
`-lgc`, `string`:

| frames | `LOG_PHT_ENTRIES` 18 | 24 |
|---:|---:|---:|
| 16,000,000 | 4.52 s, 1,424 MB, heap 176 MB | 3.49 s, 1,430 MB, heap 137 MB |
| 24,000,000 | 6.26 s, 3,560 MB, heap 18.3 GB | 4.44 s, 2,102 MB, heap 435 MB |
| 32,000,000 | 8.67 s, 5,690 MB, heap 36.5 GB | 6.14 s, 2,756 MB, heap 687 MB |

The overflows are the same in both (5,543 to 5,781). With the mark stack
started 1,024 times larger, there are none, the third collection's marking
takes 239 ms instead of 414, and the run 4.24 s instead of 4.39. The overflow
costs about 4% here and is not worth a change of its own.

### What the fix would be

1. **Programs link a Boehm built here, with a larger table.** `packages/c-backend/boehm`
   already carries 8.2.12's source for libraries (D616, D627), single-threaded
   and without the nine thread files; a program needs `GC_THREADS`, so it
   would need those files too, and its build would compile Boehm, or cache
   it. `LOG_PHT_ENTRIES` 22 covers 16 GiB, which a 1 GiB stack and the 512 MiB
   reservation fill to about 9%; its four tables are 512 KiB each. It would also stop a program's memory behaviour depending on how the
   machine's `libgc` was configured, which today it does: another
   distribution's `libgc`, built `LARGE_CONFIG` (2^21, 8 GiB), would show
   much less of it.
2. **A library's Boehm** is the carried one and takes the same flag at no
   other cost. Its host's stack is not D19's, but the nursery is the same
   512 MiB, half the table.
3. **Not a fix: keeping the stack and the nursery out of Boehm's plausible
   range.** Boehm black-lists only between its lowest and highest heap
   section, and its sections are mapped around the nursery and the stack;
   this runtime does not choose where they go.

The register entry is §SW28's; which of these to build waits on Gilbert.

## SW29 · D644 built: every native build carries its Boehm, 2026-10-09

### D644 · An executable compiles the carried Boehm, with a black list of 2^22 pages

**Every native build compiles Boehm from the source the compiler carries and
links the object: an executable's threaded, built as the release's configure
builds it on Linux, a library's single-threaded as before (D616). Both have
`LOG_PHT_ENTRIES` 22, a black list of 2^22 pages, 16 GiB of address space,
where the release's default is 2^18, 1 GiB.** Gilbert chose §SW28's first
fix, and with it its second. An executable linked the machine's shared Boehm
until now (D488), so how it behaved depended on how that Boehm was configured.

- `packages/c-backend/boehm` carries the six thread files the library left
  out, `pthread_support.c`, `pthread_stop_world.c`, `pthread_start.c`,
  `specific.c`, `thread_local_alloc.c` and `gc_dlopen.c`, and four more
  headers, all unmodified from the release; they match nixpkgs' source byte
  for byte. 28 source files and 22 headers in all. `geng_gc.c` includes the
  thread files under `GC_THREADS`, in `extra/gc.c`'s order, where it
  refused `GC_THREADS` before, and under it defines what the release's
  `./configure --enable-cplusplus --with-libatomic-ops=none --enable-mmap`,
  nixpkgs' command, writes into `config.h`: `PARALLEL_MARK`,
  `THREAD_LOCAL_ALLOC`, `HANDLE_FORK`, `USE_MUNMAP` and the rest. Without
  `GC_THREADS` it exports the same 234 functions it did.
- `Terminal.Native` writes Boehm's source beside every native build, not only
  a library's, compiles it with `-DGC_THREADS` for an executable, puts its
  headers ahead of `GENG_CFLAGS`'s and links `gc.o` where it linked `-lgc`.
  A program built by `geng make` loads no `libgc` (`ldd`). The C compiler's
  error no longer tells a person to point `GENG_CFLAGS` at a Boehm.
- The harness's own C compiles (`native.py`'s programs, the primitives, the
  loop) link the same object through `run.c_boehm()`, which builds it once for
  each state of the source into `.harness-work/boehm/`. The benches stop
  passing Boehm's paths in `GENG_CFLAGS`, and give it empty, so that
  `geng-c`'s UBSan flags do not reach a build that was not asked for them;
  `geng-c`'s own builds do pass them, and they reach Boehm's compile, which is
  clean under `-Wall -Wextra -Werror` and UBSan.

**What it measures.** `alloc-recursion` with the compiler's own build
(`results/2026-10-09-58afc21efe-alloc-recursion-d644.tsv`), and the depths
§SW28 measured, outside the sweep:

| frames | `string` D643 | `string` D644 | `array` D644 |
|---:|---:|---:|---:|
| 8,000,000 | 1.791 s, 683 MB | 1.235 s, 650 MB | 1.132 s, 530 MB |
| 16,000,000 | 4.548 s, 1,390 MB | 3.465 s, 1,390 MB | 2.611 s, 1,087 MB |
| 24,000,000 | 6.50 s, heap 19.7 GB | 4.32 s, 2,096 MB, heap 434 MB | 4.67 s, 1,694 MB |
| 32,000,000 | heap 42.4 GB | 5.90 s, 2,750 MB, heap 687 MB | 4.98 s, 2,043 MB |

The heap at 24,000,000 and 32,000,000 frames is what §SW28's 2^24 build
gave. `string` is faster below the depth where the list filled, too, from
1.79 to 1.24 s at 8,000,000. Why is not measured: a call into Boehm no longer
goes through the PLT, and the black list fills less at any depth.

**The cost.** Boehm's compile is 1.40 s with clang at `-O2`, of a small
program's 9.1 s `geng make`; 0.22 s at `geng run`'s `-O0`; 2.47 s with gcc;
2.22 s under the harness's UBSan flags. A library paid it already. Not
cached; the register has the cache's design.

**The sweep.** All 27 probes natively
(`results/2026-10-09-58afc21efe-native-d644.tsv`), against the last full run,
2026-10-06's: over the 185 points above 0.2 s the median time is the same and
the median memory 2% more. Twelve points are flagged as regressions, every
one `library/dict-ops` or `library/set-ops` at 4,096,000, 1.5 to 2.5 times
slower and with more than twice the memory (`set-ops` `remove`: 1.03 s and
118 MB, now 2.59 s and 289 MB). They are not D644's: the same program linked
against the machine's `libgc` takes 2.56 s and 287 MB, and built with
`LOG_PHT_ENTRIES` 18, 2.55 s.

**Nor a regression at all.** §SW13 changed these probes' random keys from
`modBy 1000003 (i * 487)` to `modBy 16777213 (i * 127)`, so that no key
repeats: at 4,096,000 the old keys made a `Set` of at most about a million,
the new ones one of four million. The two runs measured different programs.
Built today with the old keys, on a quiet machine, they take what 2026-10-06
recorded:

| probe | 2026-10-06 | today, old keys | today, new keys |
|---|---:|---:|---:|
| `set-ops` `remove` | 1.06 s, 115 MB | 1.07 s, 117 MB | 2.67 s, 282 MB |
| `set-ops` `toArray` | 0.98 s, 113 MB | 0.98 s, 114 MB | 2.27 s, 331 MB |
| `set-ops` `map` | 0.90 s, 109 MB | 0.91 s, 111 MB | 1.90 s, 317 MB |
| `dict-ops` `remove-random` | 1.09 s, 100 MB | 1.03 s, 102 MB | 2.44 s, 310 MB |
| `dict-ops` `build` | 0.71 s, 60 MB | 0.65 s, 62 MB | 0.85 s, 166 MB |
| `dict-ops` `partition` | 0.96 s, 97 MB | 0.90 s, 99 MB | 1.85 s, 308 MB |

`sweep.py compare` matches points by probe, variant and size, and a probe's
source changing under the same name is invisible to it. The new keys' first
full run is this one, `results/2026-10-09-58afc21efe-native-d644.tsv`, which
later runs compare against.

**The gates.** All eleven other than fmt-fuzz pass. `run` takes 6,254 s,
where it took 5,975 before: its 300-odd native builds each compile Boehm, at
2.2 s under its UBSan flags. `native` holds its eleven programs, the
primitives and the loop to the carried Boehm, and no program it builds loads
`libgc`.

## SW30 · Step 2's run: Family B, the compiler and the formatter on unusual source, 2026-10-10

§SW8's step 2. `./sweep.py run --family source` built 20 generated programs
in 42 series, from size 2 up to each probe's ceiling, for every target §SW5
names: 1,990 points in 5 h 36 min, in
`bench/sweep/results/2026-10-10-5bd9238cc9.tsv`. Of those, 1,837 finished,
58 timed out at 120 s, 19 hit the 4 GB cap, 50 builds and 25 runs exited
non-zero, and node's formatter aborted once at V8's heap limit. Toolchain:
the fork at `82eff65d`, this repository at `5bd9238c` with the sweep's own
changes, `core` at `d375786`.

291 flags: 153 `failure`, 98 `growth-time`, 27 `growth-rss`, 7
`native-larger` and 6 `native-slower`, all of the last 13 the formatter's.
**No mismatch and no regression.** Wherever two of JS, native and the BEAM
ran a program, they gave the same answer, and the formatter's two drivers
wrote the same output.

Every target has a fixed cost that a point's own time is measured above.
These are the times for `nesting` `parens`, which stays flat at every size:

| target | time |
|---|---|
| `front` | 2.8 s |
| `passes` | 4.2 s |
| `js` | 2.0 s |
| `native` | 8.5 s (`native.bin` 4.6 s, clang 2.6 s, the Geng backend 1.3 s) |
| `beam` | 6.3 s (`beam.bin` 4.0 s, `erlc` 0.8 s, the Geng backend 1.6 s) |
| `stock` | 0.3 s |

The times quoted below are whole, not net.

### SW30.1 · The probes and the driver

**The generators** are in `bench/sweep/source.py`, one function per
dimension of §SW5's table. Each takes the size and the series and writes a
`Probe` exposing `run`, as Family A's do, so that the built program is run
and answered.

| probe | series | sizes |
|---|---|---|
| `declarations` | `independent`, `chain` | 1,000–64,000 |
| `literal-items` | `int`, `string`, `record` | 1,000–64,000 |
| `long-lines` | `array`, `record`, `sum`, `call` | 1,000–64,000 |
| `records` | `literal`, `update`, `pattern` | 250–16,000 |
| `custom-type` | N variants, a `when` over them | 1,000–64,000 |
| `derive` | the same type, sorted (derives `Ord`) | 1,000–64,000 |
| `derive-types` | N types, each compared | 250–16,000 |
| `constraint-chain` | an `Ord a =>` function calling the next, N long | 250–16,000 |
| `when` | `int`, `string`, `nested` | 1,000–64,000 |
| `if-chain` | N `else if`s | 1,000–64,000 |
| `let` | `wide` (one `let` of N definitions, each the last plus one), `sequence` (N `let`s, one after another) | 1,000–64,000 |
| `nesting` | `parens`, `lambda`, `record`, `array` | 16–4,096 |
| `operators` | `plus`, `pipe`, `mixed` | 1,000–64,000 |
| `strings` | `long`, `multiline`, `escapes` | 1,000–4,096,000 |
| `comments` | `line`, `doc`, `nested` | 1,000–64,000 |
| `arity` | `annotated`, `unannotated` | 16–4,096 |
| `type-depth` | a `Maybe` N deep, compared | 16–4,096 |
| `modules` | `chain`, `star` | 16–4,096 |
| `module-mesh` | each importing every one before it (`expect = "2"`) | 16–1,024 |
| `exposing` | one module exposing N names | 1,000–64,000 |

Every program is written in the subset stock also reads, except `derive`,
`derive-types` and `constraint-chain`, which stock cannot express.

**The driver** gains `kind = "compile"` (`bench/sweep/README.md`). A point
builds the program for every target and times each build:

- the JS build in its three stages (`front`, `passes`, `js`), by
  `GENG_STAGE_WRITE` and `GENG_STAGE_READ`;
- native and the BEAM, each split into the compiler binary, `clang` or
  `erlc`, and what is left, which is the Geng backend on node. Wrappers on
  `GENG_BIN`, `GENG_CC` and `GENG_ERLC` log each phase;
- gcc on the same C, as clang's wrapper reruns it;
- stock;
- the two formatter drivers;
- for four probes, a JS `geng make` with nothing changed and one after
  `Probe` changes.

Floors for a slope are 0.25 s, and 1 s for a steady step, because a build's
time varies more than a run's.

Two driver bugs came out of the run and are fixed. The results file is left
as measured, with two rows explained here:

- **A stage that stopped did not stop the stage that reads it.** At
  `when` `nested` 16,000, `passes` had stopped at 4,000, so `js` ran against
  a passed stage that did not exist. `front` already stopped `passes` and
  `js`; now `passes` stops `js` too.
- **gcc's failure was counted as native's.** The wrapper exited non-zero
  when gcc refused C that clang had compiled, which failed the native build
  (`modules` `chain` 1,024). Now gcc's exit status is a row of its own, with
  what gcc printed, and `native` keeps its result. Rerun that way,
  `native` is ok and `gcc` fails (item 10).

**What §SW5 asked for that this does not do:**

- Time each front-end phase separately. The compiler cannot report its
  phases inside `front`, and that is the main gap behind items 5 and 6.
- Classes with N instances or N members.
- `let` and `when` nested N deep.
- The self-compile, scaled.
- A cache rebuild on more than four probes.

### SW30.2 · What the run found

*Verified* means measured, with a profile, a patched copy or a changed
program. *Read* means found in the code, with the measurements agreeing.
Nothing is fixed in the tree; each item is a register entry.

**1. Native and the BEAM refuse any Core term about 1,000 deep (verified).**
`geng make` stops after the compiler has succeeded, with
`app.Probe.corepb: byte 10: StackExhausted`:

| probe | refused at |
|---|---|
| `if-chain` | 1,000 |
| `operators` `plus`, `pipe`, `mixed` | 1,000 |
| `let` `wide` and `sequence` | 1,000 |
| `long-lines` `sum` | 1,000 |
| `nesting` `lambda` | 1,024 |
| `modules` `star` (a 1,024-term sum) | 1,024 |

The backends read the passed Core through `protobuf`'s decoder, which runs on
node's default stack and recurses once for each level of a nested message.
`Protobuf.Decode.run` turns the stack overflow into `StackExhausted`
(`m1b-protobuf.md` §Q14.2). `let` `wide` is a single `let` of 1,000
definitions, so a function with 1,000 local definitions cannot be built
natively.

Once, at `modules` `star` 1,024 on the BEAM, the build ended with node's
uncaught stack trace, inside `Geng.Core.Wire.oneof`. That is the conversion
from the decoded message to Core, which runs outside the decoder's guard.
Four reruns, three of them under the sweep's own wrappers, each gave
`StackExhausted`. JS and stock build every one of these programs, and run
them up to V8's own limit (item 2).

**2. Long chains reach V8's parser limit (verified).** Node refuses to load
the program, with `RangeError: Maximum call stack size exceeded` from
`compileFunctionForCJSLoader`:

- `if-chain`, `operators` and `long-lines` `sum` at 4,000;
- `nesting` `lambda` and `arity` at 1,024;
- `long-lines` `call` at 1,000.

The same programs fail on stock (§SW30.3), which emits:

- an `else if` chain as nested ternaries;
- a `+` chain with every left operand in its own parentheses;
- a `|>` chain as nested calls.

V8 also recurses on `else if` statements. A flat `+`, a `switch`, sequential
assignments and `if (c) { return x; }` statements all load at 20,000.

One case is the fork's alone. Its JS writes a `when` over `Int` literals as
an `if` nested inside the last one's `else` block, one level per branch, so
`when` `int` and `string` fail at 4,000. Stock emits a `switch` and runs the
same program.

**3. Derived `Ord` is quadratic in a type's constructors, and every private
type derives it (verified).** `Canonicalize/Derive.hs`'s `branch` lists, for
the i-th constructor, every constructor declared before it, so `compare`
has n²/2 branches; the comment there says "Gren custom types are small". A
type the module does not expose is transparent (`m1b-classes.md` §G25.2) and
derives `Eq` and `Ord` whether or not anything compares it. So `custom-type`
and `derive` reach the 4 GB cap in the front end at 1,000 variants, on every
target. The same 1,000-variant type, exposed without its constructors (so
abstract, deriving nothing), builds in 3.4 s and 146 MB. A linear `compare`
needs no primitive: a derived `index : T -> Int` of one branch per
constructor, with the outer `when` comparing the payloads where the
constructors agree and the indices where they differ.

**4. Natively, `==` on a type nested more than 16 deep is refused
(verified).** `type-depth` at 64, and by bisection from 17 up:
`the C backend cannot lower … a witness abstraction, which specialization
should have erased`. It is `Specialize.hs`'s `depthCap = 16`, whose comment
gives polymorphic recursion as the reason. The type checker refuses
polymorphic recursion (`m2-beam-toptier.md` §TT43.5), so the demand set is
finite without the cap. JS and the BEAM build the program, since a
dictionary left at run time works there.

**5. The fork's front end is super-linear in depth and width where stock is
flat (measured; cause not located).**

| probe | front | stock |
|---|---|---|
| `records` `update`, 1,000 fields | 14.9 s, 1,971 MB; 4,000: cap | 0.3 s; 4,000: 0.4 s |
| `type-depth` 256 | 20.9 s; 1,024: timeout | 0.3 s at every size |
| `nesting` `array` and `record` 256 | 6.5 s, 7.7 s; 1,024: timeout | 0.3 s |
| `if-chain` 4,000 | 21.2 s | builds in 0.3 s |
| `operators` `plus` 16,000 | 82.9 s | builds at 4,000 in 0.3 s |
| `long-lines` `sum` 16,000 | 82.6 s | builds at 4,000 in 0.3 s |
| `module-mesh` 256 | 12.1 s; 1,024: timeout | 0.6 s; 1,024: 5.2 s |
| `derive-types` 4,000 | 46.6 s | (not stock's) |
| `constraint-chain` 16,000 | 26.2 s | (not stock's) |

The Core the front end writes is small: `records` `update`'s `Probe` is
88 KB at 1,000 fields, and `nesting` `array`'s is 6.4 KB at 256. So the time
is spent before Core is written, in canonicalisation, type checking, class
resolution or lowering. The binary takes `+RTS -s` and nothing more, so a
profiled build of the compiler is the next step.

Some of the front end's growth is stock's too, and is reported (§SW30.3):

| probe | front | stock |
|---|---|---|
| `declarations` 64,000 | 95.7 s | 70.5 s |
| `exposing` 64,000 | 102.9 s | 63.9 s |
| `let` 64,000 | timeout | 52–81 s |

**6. The Core passes are super-linear on branches and chains (measured;
cause not located).**

| probe | passes |
|---|---|
| `when` `int` | 4,000: 13.1 s; 16,000: timeout |
| `when` `nested` | 1,000: 11.8 s; 4,000: timeout |
| `if-chain` 4,000 | 16.2 s |
| `operators` `plus` 16,000 | 44.0 s |
| `long-lines` `sum` 16,000 | 43.8 s |
| `derive-types` 4,000 | 36.8 s |
| `constraint-chain` | 4,000: 13.8 s; 16,000: timeout |

The same rows show in `native.bin` and `beam.bin`, which run the passes too.

**7. Both Geng backends are quadratic in a string literal's length (read;
the phase split agrees).**

- Natively, `Print.utf8` builds the literal's bytes as
  `String.foldl (\c acc -> acc ++ encode …)`, which copies the array once
  for every character. `native.backend` takes 8.8 s for a 64,000-character
  ASCII string (1.4 s at 16,000) and 49.5 s for a 16,000-line one, and
  times out at 256,000. clang takes 2.6 s throughout.
- On the BEAM, `Erl.binaryChar` does `Array.pushLast` for every character
  outside printable ASCII. `beam.backend` is flat on `long`, and takes
  77.7 s on 256,000 escapes and 32.6 s on 64,000 lines.

**8. The Core reader is quadratic in a repeated field's length
(verified).** A CPU profile of the native backend at `literal-items` `int`
64,000 puts 14.3 s of its 38 s in `Array.pushLast`, about half from each of
two places:

- `Protobuf.Decode`, which appends each element of a repeated delimited
  field to the message under construction (`Decode.geng:969`, `976`);
- `Geng.Core.Wire.each` (`Wire.geng:457`, and `794` has the same shape).

`native.backend` takes 1.6 s at 16,000 and 18.1 s at 64,000;
`beam.backend` 2.0 s and 26.3 s (41.8 s for strings, 43.8 s for records).
`Wire.each` can use an `Array.Builder` as it is. The decoder needs a
builder in its per-field state, because a repeated field's elements can be
interleaved with other fields.

**9. clang is super-linear on a large array of record literals (measured).**
At `literal-items` `record`:

| | 1,000 | 4,000 | 16,000 |
|---|---|---|---|
| `native.cc` | 3.1 s | 6.4 s | 52.2 s |
| gcc | | | slope 1.52 on its last step, memory slope 1.69 |

The program's C initialises every record in one function. Emitting a
literal of constants as static data would avoid the C compiler's cost. Not
investigated further.

**10. gcc cannot compile a program of about 1,000 modules (verified).** The
native build passes one `-ffile-prefix-map=app/M.geng=<path>` for every
module. At 1,024 modules that is 135 KB of options. gcc hands all of its
options to `cc1` in one environment string, `COLLECT_GCC_OPTIONS`, and Linux
refuses any single string over 128 KB: `cannot execute 'cc1': posix_spawn:
Argument list too long`. clang compiles the same command. One map per
source directory, not per file, would fix it.

**11. Natively, remembered slots at pinned objects pile up, and the
formatter is 30 times slower than on node (verified).** `fmt-native` against
`fmt-node`:

| probe at 4,000 | native | node |
|---|---|---|
| `custom-type` | 37.7 s, 1,146 MB | 1.2 s, 161 MB |
| `derive` | 37.4 s, 1,143 MB | 1.2 s, 160 MB |
| `let` `wide` | 52.5 s, 1,187 MB | 3.9 s, 128 MB |
| `when` `int` | 8.0 s, 573 MB | 0.5 s, 106 MB |

perf puts 76% of the time in `forward` and 21% in `minor_scan`. A copy of
the runtime that counts slots (scratch, not kept) gives, for `custom-type`:

| | 1,000 | 4,000 |
|---|---|---|
| minor collections | 142 | 944 |
| slots visited, all collections | 31,744 | 6,680,406,367 |
| most slots at once | 2,903 | 23,627,218 |
| large objects allocated | 3.3 MB | 400 MB |
| heap | 20 MB | 448 MB |

`let` `wide` visits 9.4 billion slots and `when` `int` 1.2 billion.

The formatter rebuilds large arrays by copying them, which costs it a slope
of 1.4 to 1.9 on node as well. Each copy is a large object, which D600
remembers by its young slots. A slot stays on the list for as long as its
target is still young after `forward`, which for a target that does not move
means a pinned one. §SW13 left exactly this case open: "An object a Geng
frame holds while the program allocates past several collections still has
every promoted object that points at it remembered and rescanned. None of
the probes measured that case." This is the first measurement of it. The
slot list also holds its arrays, and Boehm treats the list as roots, so every
dead copy whose slot points at a pinned object stays alive, which accounts
for the 448 MB heap.

**12. The formatter has a cubic, several quadratics, and a recursion node's
stack cannot hold (measured; one profiled).**

- **The cubic.** `comments` `line`, consecutive line comments in one
  function body:

  | comments | node | native |
  |---|---|---|
  | 125 | 0.12 s | 0.012 s |
  | 250 | 0.57 s | 0.065 s |
  | 500 | 3.99 s | 0.48 s |
  | 1,000 | 28.9 s | 3.75 s |

  The profile is all `Formatter.Logical.Comments`: `insertCommentIntoSubtree`
  and a fold of record updates under `applyCommentToOrigRow`. Each comment's
  insertion costs more the more comments are already there.
- **The quadratics.** On node:

  | probe | time |
  |---|---|
  | `when` `int` 64,000 | 85.6 s |
  | `long-lines` `call` 16,000 | 25.2 s |
  | `module-mesh` 1,024 | 64.0 s |
  | `let` `wide` 16,000 | 63.2 s |
  | `if-chain` 4,000 | 7.9 s |

- **The stack.** On node, the formatter overflows the stack at:
  - `let` `sequence` and `comments` `nested` at 1,000;
  - every `nesting` series and `type-depth` at 1,024;
  - `operators` and `long-lines` `sum` at 4,000;
  - `modules` `star`, and `arity` `annotated`, at 4,096.

  `fmt-native` formats all of them, on its 1 GiB stack.
- **The heap.** `fmt-node` aborts at V8's heap limit on a 4,096,000-line
  string.

This is `gilramir/gren-format-lib`, which `geng fmt` is built from.

**13. Rebuilding a module that imports many modules takes the fork's binary
1.1 GB (measured).** In `modules` `star`, `Probe` imports N modules. With
nothing changed, `geng make` takes 207 MB at N = 1,024. After `Probe`
changes, it takes 984 MB, and the binary alone 1.1 GB; at N = 4,096 it
reaches the 4 GB cap. The same build from scratch, staged, peaks at 231 MB
at 1,024 and 395 MB at 4,096. Stock rebuilds 4,096 in 0.8 s and 356 MB.
Cause not located.

**14. A message says something false.** `@derive` on a type the module does
not expose is refused as `REDUNDANT DERIVE`, which is §G25.2's rule. But
the message says "This type exposes its constructors", and `classes.md`
§2.5 defines abstract as "one whose constructors are not exposed", which a
private type also meets. §G25.2's three cases belong in §2.5, and the message
should name the case it is in.

**Not findings:**

- A line longer than 65,535 columns does not parse, on the fork or on stock;
  the error points back near the line's start. Stock's column is a `Word16`:
  `compiler#147`, "parsing long single-line array literals fails", open. The
  generator crossed it in `long-lines` `array` at 64,000, `record` and
  `call` at 16,000, `records` `pattern` at 16,000 and `nesting` `lambda` at
  4,096 (96,096 columns).
- Other growth is in `erlc` on `records` `update` (15.0 s at 1,000 fields)
  and in clang on `derive-types` (8.5 s at 1,000 types). Both are external
  compilers given one large function, as in item 9, and the register does
  not take them up separately.

### SW30.3 · Stock Gren

Two reports, both written and not filed:

- **`docs/upstream/compiler-long-chains-overflow-node.md`** (item 2). A
  2,000-branch `else if` chain, a 2,000-step `|>` chain or a 4,000-term `+`
  chain compiles to JavaScript that node cannot load. The reproduction,
  `gren-bug-reports/2026-10-10-deep-expression-js`, prints the table by
  shape and depth.
- **`docs/upstream/compiler-compile-time-quadratic.md`** (item 5's
  shared rows, and stock's `custom-type` and `when` growth). Its
  reproduction, `gren-bug-reports/2026-10-10-compile-time-quadratic`, times
  each shape alone. `gren make` takes:
  - 122 s for a `when` of 16,000 `Int` branches;
  - 183 s for a `when` over a 16,000-variant type, where the type alone
    takes 0.3 s at every size;
  - 74 s for 64,000 declarations;
  - 61 s for a `let` of 64,000.

  `gren make` on the module alone, which has no `main` and is only checked,
  takes the same time, so code generation is not where the time goes. The
  sweep's stock rows agree: `custom-type`, a type and a `when` over it, took
  11.5 s at 4,000 and more than 120 s at 16,000.

`compiler#147` is the long-line limit, and is noted rather than reported.

### SW30.4 · For Gilbert

The register has an entry for each item above. Measured by what a user
meets first, the order I would take them in:

1. **Item 1, the Core reader's depth.** It refuses ordinary programs
   natively and on the BEAM: a function with 1,000 local definitions, a
   1,000-term sum. Running the backend in a `Worker` with
   `resourceLimits.stackSizeMb` raises the limit without risking the
   process. A reader that keeps its own stack removes the limit. Either
   change also has to cover `Geng.Core.Wire`'s conversion, which runs
   outside the decoder's guard.
2. **Items 3 and 4.** Each is a short change in the compiler, and each is a
   legal program refused.
3. **Items 7, 8 and 10.** Each is a few lines in the backends.
4. **Item 2's `when` on `Int`.** It is the fork's own, and a `switch`
   fixes it.
5. **Item 11,** which is §SW13's open case and needs a design. Then
   **item 12**, in `gren-format-lib`.
6. **Items 5, 6 and 13,** after a profiled build of the compiler says where
   the time goes.

**Gilbert, on reading this: "It's too easy for a user of Geng to write a
program that turns out to be too slow. Can the compiler search for
optimizations and use the faster approach automatically?"** Items 7, 8 and
11 are the same mistake, made in five places in the toolchain's own code:
a loop that builds an array with `Array.pushLast` or `++`. Their authors
knew about `Array.Builder`. D585 left an array pass out because over the
self-compile and `geng fmt` it could save about 2%, and it documented
`Builder` instead. This run shows that the documentation does not prevent
the mistake.

The register now carries a survey:

- **The pass.** Extend D583's transient pass to an `Array` that a loop only
  appends to, and rewrite the accumulator to an `Array.Builder`, which is
  linear on every target, the BEAM included. For appending, a wrong guess
  costs a copy and never a wrong answer (`m3-array.md` §AR7).
- **Native spare capacity,** as D607 gives `String`, which needs no
  analysis. It is natively only, and is measured as a second question.
- **The promise.** Whether C7's "no complexity contract from reuse" still
  holds for this case is Gilbert's to decide.

## SW31 · §SW30's findings, nine of them fixed, 2026-10-10

Gilbert asked for §SW30.4's work in the order I chose. It is §SW30.4's
order with the cheap items brought forward: item 1, then 10, 8, 7, 4, 3, the
fork's half of 2, and 14. Nine decisions, D645–D653. Items 11 and 12 need a
design each and 5, 6 and 13 a profiled compiler, and are left (§SW31.10).
Two findings came out of the work: polymorphic recursion through a nested
type, which is legal and which the specializer could not finish, and clang's
limit of 2,048 brackets, which item 1's fix reached next.

### D645 · The backends run on a worker thread with a 1 GiB stack

**A native or BEAM build hands the backend's part, the stage read, linked and
written as C or Erlang, to a worker thread on the front end's own bundle,
started with `resourceLimits.stackSizeMb` of 1,024.** Item 1: the decoder
recursed once for each level of a nested message on node's default stack,
about 1 MB, and refused any Core term about 1,000 deep, a function of 1,000
local definitions among them.

Raising the decoder's limit alone would have moved the refusal to the next
recursion. With node run as `--stack-size=7000` on the 8 MiB main-thread
stack, `if-chain` at 1,000 built and ran natively, so nothing after the
reader (the conversion to Core, `Low`, `Print`, clang) refused that depth; at
4,000, in a worker with 1 GiB, every phase passed until clang (D652).

Why a worker and not the process: node takes a larger main-thread stack only
with a flag and an operating-system stack to match, and a whole CLI in a
worker loses its terminal (`isTTY`, raw mode, colour) and its signals. So only
the pure part moves:

- `src/Ext/BackendWorker.js`, an extern of the front end: `run` starts a
  `Worker` on `module.filename` with the request as `workerData`, and succeeds
  with the worker's one message or fails with why it ended without one;
  `request` and `answer` are the worker's side.
- `Main.main` asks `request` first; a worker serves it
  (`Terminal.Native.serve`, `Terminal.Beam.serve`) and answers.
- The request is the output's path in JSON, from which the worker makes the
  same `Plan`; the BEAM's also carries the direct rows. The answer is small
  JSON: the backend's refusal, a file it could not read or write, or what is
  left to do (native: an executable, a library's header, or no `main`; the
  BEAM: how many `main`s and the Erlang calls to check). The program itself is
  written by the worker, to `program.c` or `src/`, and never crosses.
- `harness/core-pass`, the Geng pass of `geng-hs-staged`, reads Core with the
  same decoder and is run the same way, through `harness/core-pass/worker.js`;
  so are `harness/beam.py`'s Geng linker, `harness/wire.py`'s generated codec
  and its Geng model, and `wire.py`'s own
  Python decoder runs on a thread with a 1 GiB stack, since all three met
  `accept/deep-else-if-chain` as the backends did.
- Reports stay on the main thread, so `--report=json` and colour are as they
  were. A worker that ends without an answer, from a crash or a stack
  overflow at 1 GiB, is `THE BACKEND STOPPED`, after what it wrote on standard
  error, and the scratch directory is removed: measured with a bundle edited to
  recurse forever in the worker.

**What it costs**, on a two-line program, two runs each: `geng make` 9.54 and
9.67 s before, 9.81 and 9.87 s after, peak 240 MB before and 288 MB after; the
worker loads the 5 MB bundle a second time.

**What it reaches.** §SW30's refused points, re-run from the sweep's own
sources:

| probe | native | BEAM |
|---|---|---|
| `let` `wide` 1,000 | 9.2 s, answers | 8.5 s, answers |
| `let` `wide` 4,000 / 16,000 | 10.3 s / 48.8 s, answer | |
| `let` `sequence` 1,000 / 4,000 | 9.2 s / 10.3 s | 8.4 s (1,000) |
| `operators` `plus` 1,000 / 4,000 | 9.7 s / 12.5 s | 9.0 s (1,000) |
| `operators` `pipe`, `mixed` 1,000 | 9.8 s, 9.4 s | 8.6 s, 7.8 s |
| `long-lines` `sum` 1,000 | 9.7 s | 9.0 s |
| `nesting` `lambda` 1,024 | 17.0 s | 15.8 s |
| `modules` `star` 1,024 / 4,096 | 15.3 s / 34.4 s | 12.9 s (1,024) |

Every answer is the one the program gives on JavaScript. The time at 16,000 is
the front end's (item 5).

### D646 · One `-ffile-prefix-map` for the project's source directory

**The project's modules are mapped by the directory most of them are in, with
one `-ffile-prefix-map=app/=<dir>/`, and only a module elsewhere has a map of
its own, after it.** Item 10: D513 gave every module its own map, and at 1,024
modules gcc's `COLLECT_GCC_OPTIONS` passed Linux's 128 KB. Both compilers take
the last map that matches (measured on clang 21.1.8 and gcc 15.3.0 with two
overlapping maps in each order), which is what puts a module outside the
directory after the directory's map. `modules` `chain` at 1,024 now builds
with gcc in 13.4 s and 297 MB and answers 1023. `native.py`'s line-table check
holds D513's names.

### D647 · The Core reader reads a repeated field by runs

**`Protobuf.Decode` reads a run of one repeated field's elements, each after
the same minimal tag, into one `Array.Builder`, and adds the run to the
message once; `Geng.Core.Wire.each` builds into a `Builder`.** Item 8: both
pushed each element onto an array, which copied it. A `Field`'s `read` is
given its `Occurrence`: wire type, tag, where the tag starts and where the
message ends. A run stops at the message's end and at any other tag, which the
message's loop reads as before, so an interleaved field is read run by run, a
non-minimal tag is still reported by the loop, and an element that runs past
the message's end is `FieldsOverrunLength` at its own tag's start, as it was.
`proto.py` and `wire.py`, whose second codec judges 14,716 inputs alike,
pass. `Wire.typeTable` has the same shape and stays: each entry is read
against the entries before it, as an `Array`.

### D648 · The backends build a string literal's bytes in a builder

**`Print.utf8` folds a string's UTF-8 bytes into an `Array.Builder`, and
`Erl.binary` its segments.** Item 7: `acc ++ encode c` natively and
`Array.pushLast` per character outside printable ASCII on the BEAM.

### D649 · The specializer gives up where a binding grows, not past a depth

**A key is given up when a binding on the chain of copies that reached it was
asked for at a smaller witness row; `depthCap` is gone.** Item 4: the cap of
16 gave up on `==` at a type 17 deep, and natively, which has no
dictionaries, the program was refused.

The register leaned to dropping the cap, on §TT43.5's ground that the type
checker refuses polymorphic recursion. It does in a function, annotated or
not, and it does not in an instance: a nested type's derived `Eq`,

```elm
type Nest a
    = Leaf a
    | Deeper (Nest (Array a))
```

compares `Deeper`'s payload with `Nest (Array a)`'s `eq`, at a larger witness
every level down. Without a rule the demand never ends. The rule is exact: a
copy's body asks for the same keys under its substitution, so a binding that
reaches itself at a larger row does so forever, and a demand with no such chain
is finite. Sizes count a record's witness by its type, which has no instance to
name: `Inside (Record { x : a })` grows only its type, and **counted as one it
never grew, so this compiler, before and after the cap, ran out of memory on
it on every target** (4 GB in 26 s). Now JavaScript and the BEAM build both
shapes and answer with a dictionary, and natively the program is refused with
the backend's "a witness abstraction, which specialization should have erased",
as the `Array` shape was before. That refusal is registered (§SW31.10).

The local fixed point in `localize` takes the same rule, though the type
checker refuses a local that calls itself at a larger type. `accept/deep-type-eq`
is `==` and `<` on a `Maybe` twenty deep, on every target;
`accept/nested-type-eq` is both nested shapes, which require a corpus feature,
`polymorphic-recursion`, that neither `geng-c` nor `geng-hs-spec` has.

### D650 · Derived `compare` past sixteen constructors compares indices

**A derived `compare` on a type of more than sixteen constructors is a `let`
of `$index : T a -> Int`, one branch per constructor, around the same outer
`case`; each inner `case` has the matching constructor and one wildcard,
`compare ($index $0) ($index $1)`.** Item 3: for the i-th constructor the
listing named every constructor declared before it, n²/2 branches, and every
private type derives `Ord` (§G25.2), so 1,000 variants took the front end past
4 GB. Up to sixteen constructors the listing stays, at most 152 branches, and
decides a mismatch without a call, so no type `core` or the corpus had below
seventeen changes. `$index` is annotated because an `Int` literal alone is any
number. `accept/derive-ord-many-ctors` is a type of twenty, two with payloads,
beside one of three, sorted.

### D651 · The fork's JavaScript writes an alternative that ends without nesting the next

**`Generate.CoreJS`'s case chain writes `if (test) { … }` followed by the next
alternative when the branch ends (a `return`, a `throw`, a labelled jump, or an
`if` whose arms both end), and nests it in `else` only otherwise.** Item 2's
case that is the fork's own: a `when` over `Int` or `String` literals was one
`if` inside the last one's `else` per branch, and V8's parser refused it at
4,000. An `else if` chain is the same chain of `Bool` cases, so it is flat too,
which stock's nested ternaries are not. `conditional` reads the flat form as
the same `?:` it read the nested one as, so a `case` in expression position
emits what it did. The `+` and `|>` chains are expressions, nested in stock as
here, and stay with the upstream report.

### D652 · The C printer writes a returning switch's last arm after it

**Where the destination is `return`, a `switch` is written as the scrutinee
bound once, `if (v != last) { switch (v) { the other arms; default } }`, and
then the last arm's body at the same depth.** Every arm and the default return
there (`geng_crash` is `_Noreturn`, and a jump is a `goto`), so control reaches
the last arm's body only when the scrutinee is its label. Found behind D645:
`if-chain` at 4,000 got through the backend and clang refused the C, "bracket
nesting level exceeded maximum of 2048", since an `else if` is a `Bool` switch
whose `False` arm, the last, held the next one. The nesting also indented each
level four columns more, so the file grew with the square of the chain. A
switch whose arms assign to a variable is written as it was. Measured
against compiler 60285498 from the sweep's source, `if-chain` at 4,000 builds
natively in 57.3 s and answers 8,010,000, as on JavaScript. The first try
wrote the *default* after the switch, which this shape never reaches; the
corpus case caught it. `accept/deep-else-if-chain` is 1,200 branches, past the
reader's old limit and clang's; stock fails it at run time, its nested
conditionals overflowing node's stack, recorded as a divergence on the
upstream report.

### D653 · `REDUNDANT DERIVE` names which transparent case a type is in

Item 14. The message said "This type exposes its constructors" of a type the
module does not expose at all, which §G25.2 makes transparent too. It now
names the case it is in, and `classes.md` §2.5 has §G25.2's three cases as a
table. `reject/derive-private` is the second case.

### SW31.10 · What is left

- **Item 11**, remembered slots at pinned objects (§SW13's open case), and
  **item 12**, the formatter's cubic and its recursion on node: each needs a
  design.
- **Items 5, 6 and 13**, the front end, the passes and a rebuild: a profiled
  build of the compiler first.
- **Item 9**, clang on a large array of record literals: not investigated.
- **Item 2's expression chains**, `+` and `|>`, which nest in stock as here.
- **Gilbert's survey** of the `pushLast` pass (§SW30.4).
- **New: native has no dictionary for polymorphic recursion.** A nested type's
  derived `Eq` or `Ord` is refused natively with a message about the
  specializer, though the program is legal and runs on the other two targets.

### SW31.11 · The gates

All eleven gates other than `fmt-fuzz` pass; no syntax changed. `run` takes
6,203 s where it took 6,254, over 2,937 case-runs with the four new accept
cases and `reject/derive-private`. What moved, and why:

- `core-golden` and `fmt`: the four new cases are recorded;
  `accept/erlang-reserved-words`'s `Word`, of more than sixteen constructors,
  derives `compare` through `$index` (D650); `Protobuf.Decode`'s hash moves
  with D647, and the dependency lists gain the new cases. Nothing else.
- `beam`: `protobuf-edges` and `protobuf-messages` link one more binding and
  three more fields, D647's run reader and its occurrence record.
- `wire`, `beam`: their readers met `accept/deep-else-if-chain` on node's
  stack, and Python's, and run on 1 GiB now (D645).

## SW32 · D647's and D648's points again, and Gilbert's decisions, 2026-10-10

### SW32.1 · The run

`strings` and `literal-items` again, against compiler 60285498 and this
repository at 5067357c, for `front`, `passes`, `js`, `native` and `beam`
(`results/2026-10-10-5067357c-d647-d648.tsv`, 24 min). No mismatch. Every
`regression` flag is a point below 0.25 s. Net times, each phase against its
row in §SW30's run:

| point | §SW30 | now |
|---|---|---|
| `strings` `long` 64,000, `native.backend` | 7.49 s | 0.00 s |
| `strings` `long` 4,096,000, `native.backend` | (256,000 timed out) | 0.61 s |
| `strings` `multiline` 16,000, `native.backend` | 48.2 s | 0.00 s |
| `strings` `multiline` 1,024,000, `native.backend` | (64,000 timed out) | 2.16 s |
| `strings` `escapes` 256,000, `beam.backend` | 76.1 s | 0.16 s |
| `strings` `escapes` 4,096,000, `native.backend` | (256,000 timed out) | 2.63 s |
| `literal-items` `int` 64,000, `native.backend` | 16.7 s | 0.65 s |
| `literal-items` `int` 64,000, `beam.backend` | 24.7 s | 8.11 s |
| `literal-items` `string` 64,000, `beam.backend` | 40.2 s | 8.10 s |
| `literal-items` `record` 64,000, `beam.backend` | 42.1 s | 9.47 s |

**D648 is done: both backends are linear in a string literal.** Every
`strings` series' backend phase is flat to its ceiling, where §SW30 timed out
at 256,000 natively and took 77.7 s on the BEAM.

**D647 took the Core reader's quadratic out, and something else is left.**
`literal-items` `int` is linear natively. The other three rows are not:

- **`beam.backend` at 64,000 elements**, of any kind: 0.16–0.47 s net at
  16,000, 8.1–9.5 s at 64,000. The reader is the same one native uses, so it
  is in the BEAM backend's own part. Not profiled.
- **`native.backend` on `literal-items` `string`**: 0.40 s at 16,000 and
  8.97 s at 64,000, where `int` is 0.65 s. A difference in strings alone,
  natively. Not profiled.
- **`native.cc` on `string`**: clang takes 22.2 s and 2.27 GB at 64,000,
  §SW30's item 9 for strings as well as records.

**The BEAM's limit is now erlc.** With its backend linear, `strings` reaches
sizes it never did, and the BEAM stops at the 4 GB cap on `multiline` at
1,024,000 and `escapes` at 4,096,000. `beam.erlc` takes 1.73 GB at 256,000
lines and 2.26 GB at 1,024,000 escapes: `Erl.binary` writes every character
outside printable ASCII as a segment of its own (`16#A/utf8`), one for each of
256,000 newlines, and erlc spends about 7 KB on each of them (1.73 GB over
256,000). Writing them inside
the quoted segment, as `\n` and octal escapes of the UTF-8 bytes, would make a
literal one segment.

The other flags are §SW30's: `front` at 4,096,000 lines past the cap and its
memory slope on `multiline` (items 5 and 6, as in §SW30's run, 2.15 GB at
1,024,000 then and now), `passes` memory on records, and clang on records
(item 9).

### SW32.2 · Gilbert's decisions on what §SW31 left

Asked in the session that ran this, all 2026-10-10:

- **D654 · Natively, a call site that polymorphic recursion keeps
  unspecialized gets a dictionary path.** §SW31's new item: a nested type's
  derived `Eq` or `Ord` is legal and runs on JavaScript and the BEAM, and native
  must run it too, not refuse it with a better message. *Built 2026-10-17 as
  D763 (`m3-closeout.md` §CL12).*
- **D655 · Native gets spare capacity for `Array`, as D607 gave `String`.**
  §SW30.4's second question, measured as part of the `pushLast` survey.
- **D656 · C7 stands: the `pushLast` pass is a speedup, not a promise.**
  `Array.pushLast` stays O(n) in the published contract and `Array.Builder` the
  way to a cost that can be relied on. The pass, built for every target,
  rewrites an accumulator a loop only appends to into a `Builder`; the shapes it
  must catch are held by sweep probes, so it cannot stop firing unseen. D655's
  spare capacity makes the loop linear natively where the pass does not fire,
  the asymmetry C7 warned of, and the probes are what keep JavaScript and the
  BEAM in view.
- **D657 · D366 is reversed for the lambda: a lambda as a call's argument
  needs no parentheses, in both parsers.** Upstream answered
  `compiler-common#39` on 2026-10-05: it is intended, for a lambda as the last
  argument, and the next `gren make` will parse with `compiler-common`. Gilbert
  agrees. The applied block stays refused (`m1a-fmt.md` §F19).
- **D658 · D362 is reversed: a declaration's head may put a type or alias
  variable, `=`, a class variable or `where` in column 1, in both parsers.**
  Reviewed as an intended improvement on 2026-09-24; it becomes Gren's grammar
  with the same `gren make`. The formatter's head is then a layout choice.
- **D659 · `--optimize` is a gate.** D485 broke four cases under it and only a
  hand run found it (`pre-m3-js.md` §JS9). The corpus runs under
  `--optimize` as part of the gates.

- **D660 · §BA4's `Maybe` a byte on node is taken by a narrow inliner on
  JavaScript, surveyed first; an unchecked read in `core` is not taken.**
  `m3-bytes-access.md` §BA4: with D487's inliner off, `Bytes.get` answers a
  `Just` a byte on node, 99.6 ms against 7.1 for the read over 16 MiB, and the
  Geng backends read their stage through it on node. The survey re-measures,
  then tries an inliner narrowed to a function answering a constructor its
  caller matches, with §JS7's second way for the guard it leaves, held to
  `geng fmt` on node not slowing (D487's 12%), the stage read and
  `bench/js-languages`. A read without the `Maybe` for `core` alone was set
  aside as a special case no other package could use. Gilbert asked whether
  refinement types would give it generally: they would, and that is M4's.
  `Bytes.getAt : (b : Bytes) -> (i : Int where 0 <= i && i < Bytes.length b)
  -> UInt8` answers no `Maybe` even while its check is kept, which is all of
  §BA4's cost on node; `Protobuf.Wire.byte`, which answers 0 for "the offset
  the caller has checked", is the case it makes checked, and is added to
  M4's census. A `Bytes.getOr` default and a `getAt` that crashes are the
  general ways before M4, and neither is taken: one turns a broken
  precondition into a wrong byte, the other is a partial function.

Item 3's investigations, which Gilbert asked for in full: items 5, 6 and 13
on a profiled compiler, 9, 11 and 12, and §SW32.1's three remainders and
erlc's segments.

## SW33 · Item 3's investigations: §SW32.1's remainders, item 9 and item 12, 2026-10-10

Each remainder §SW32.1 registered was located by a CPU profile of the backend's
worker (`node --cpu-prof`, which profiles a `Worker` into a file of its own)
and fixed where the profile pointed. Items 9 and 12 were measured the same way.
Every fix keeps its output: the `.erl` and the C are byte for byte the old
compiler's where the form did not change, and the formatter's output is the
old library's on every module tried.

### SW33.1 · The fixes

- **D661 · The BEAM backend's `collect` builds into a `Builder`.**
  `Geng.Beam.Emit.collect` and `Geng.Beam.Build.collect`, which turn an array
  of `Result`s into a `Result` of an array, did an `Array.pushLast` for each
  element: quadratic, in every literal's elements and every module's
  definitions. A `Builder` of the input's length: the backend worker at
  `literal-items` `int` 64,000 takes 1.33 s where it took 9.46. The `.erl` is
  the old compiler's.
- **D662 · The C printer's string-literal table and extern list build into a
  `Builder`.** `Geng.C.Print` folded `Dict` of a program's string literals into
  an array with `Array.pushLast`, so 64,000 distinct literals were quadratic
  where 64,000 `Int`s were not: the backend worker at `literal-items` `string`
  64,000 takes 2.30 s where it took 10.50. The C is the old compiler's.
- **D663 · `Erl.binary` writes a literal as one quoted segment.** Every byte
  outside printable ASCII is a three-digit octal escape of its UTF-8, `"` and
  `\` are escaped, and a segment with no type is bytes, so a NUL, U+FFFE and
  U+10FFFF all go through, where `\x{…}` did not (the scanner refuses a
  noncharacter's) and per-character `16#A/utf8` segments cost erlc a node
  each. At 256,000 newlines erlc took 1.37 GB and 2.36 s; it takes 295 MB and
  0.56 s. One segment is linear in erlc, about 400 bytes for each source
  character, erlc's own: 64,000 characters 0.22 s and 122 MB, 1,024,000
  2.75 s and 829 MB, 4,096,000 10.05 s and 3.22 GB. That is the BEAM's limit
  now. `./harness/run.py -t geng-beam -f string`: 17 case-runs, all pass.
- **D664 · An array literal of constants is a table and a loop in C** (item 9).
  An array literal of at least sixteen items, each a constant or a record or
  constructor of constants and all of one form, is written as a block-scope
  `static … const` table of the constants and a loop that makes each item from
  its row, where it was one store a line. The items are still allocated at run
  time, so the collector and the in-place passes see what they did; only the
  C's size changes. For the 16,000-record probe's C, clang at `-O2` took
  55.2 s and 693 MB; the table form takes 0.60 s and 176 MB, and the whole
  native build 14.2 s and 519 MB. The program answers 128,020,800, the
  answer worked out independently. Fewer than sixteen items, or any item
  that is not a constant, is written as it was.
- **D665 · The formatter inserts a comment in time linear in its siblings**
  (item 12, `gilramir/gren-format-lib`). In
  `Formatter.Logical.Comments.insertCommentIntoSubtree`, each child the walk
  passed asked whether any later sibling started at or before the comment,
  a fold over all of them: quadratic in the children for one comment, and
  cubic in the comments of one body, since each is a child by the time the
  next comes. The last sibling starting at or before the comment is now found
  once, and a later sibling claims a child exactly when its index is past it.
  The walk also rebuilt the children with an `Array.pushLast` each, and
  `splitAt` did the same; the walk now replaces the one child that owns the
  comment with `Array.set`, and `splitAt` is two slices. The CLI, which
  formats twice to check its output:

  | line comments | before | after |
  |---|---|---|
  | 1,000 | 65.3 s | 0.53 s |
  | 2,000 | | 1.47 s |
  | 4,000 | | 5.42 s |
  | 8,000 | | 23.1 s |

  (Both columns were measured with gates running, the 65.3 s worst; §SW30
  measured 28.9 s through `bench/native-fmt`'s driver, which formats once, on
  a quiet machine.) What is left is quadratic: each comment's insertion still
  visits every sibling once, and going below that needs the insertion to find
  its place by position, a restructuring rather than a fix. The library's 392
  tests pass, and `gen-random.py --diff-against` with the old library's CLI
  found no difference in 20,000 modules, run once on each step (its 18
  `break-ignored` findings are the same seeds in both runs, and the old CLI's,
  since every module came out the same).

  `bench/sweep`'s toolchain fingerprint now names `compiler-common` and
  `gren-format-lib` too: the formatter it builds keyed only on their paths,
  and would have stayed the old library's after this.

### SW33.2 · What is left of item 3

- **Item 12's other half**, node's stack: `geng fmt` overflows at about 1,000
  deep on node. Leaning: the whole command on D645's worker, its file I/O,
  output and exit status with it.
- **The formatter's comments, quadratic** (above).
- **Items 5, 6 and 13** on a profiled build of the compiler, and **item 11**'s
  design.

### SW33.3 · The gates

All twelve pass. The eleven a non-syntax change needs ran over D661–D663
(6,555 s; `run` 2,937 case-runs, 44 diverges, as in §SW31.11). `run`,
`native`, `cache` and `embed` ran again over D664: all pass but one `run`
point, `accept/string-promoted` under `geng-c-gc`, which timed out with the
machine loaded by the formatter's fuzzing and passed run alone (200 s with its
build, against a 180 s limit on the program). None of its array literals
reaches sixteen items and D662's C is byte for byte the old, so its C is
unchanged; it is near its limit under GC stress, which is worth knowing.
`fmt` and `fmt-fuzz` ran over D665 with the fork rebuilt on the library.
Nothing moved: no case's Core changed, and core-golden passed over D661–D663.

### SW33.4 · The sweep

`strings` and `literal-items` for `front`, `passes`, `js`, `native` and
`beam`, and `comments` for `fmt-node` and `fmt-native`, against this
repository at 9ac0b784 (`results/2026-10-10-9ac0b784-sw33.tsv`,
`…-sw33-comments.tsv`). No mismatch. Every `regression` flag is a point
below 0.25 s. Against §SW32.1's run:

| point | §SW32.1 | now |
|---|---|---|
| `literal-items` `int` 64,000, `beam.backend` | 8.11 s | 0.43 s |
| `literal-items` `string` 64,000, `beam.backend` | 8.10 s | 0.52 s |
| `literal-items` `record` 64,000, `beam.backend` | 9.47 s | 1.61 s |
| `literal-items` `string` 64,000, `native.backend` | 8.97 s | 1.03 s |
| `literal-items` `string` 64,000, `native.cc` | 22.2 s, 2.21 GB | 1.67 s, 341 MB |
| `literal-items` `int` 64,000, `native.cc` | 6.14 s, 728 MB | 0.03 s, 138 MB |
| `literal-items` `record` 16,000, `native.cc` | 51.0 s, 675 MB | 0.47 s, 174 MB |
| `literal-items` `record` 64,000, `native.cc` | (not reached) | 1.98 s, 366 MB |
| `strings` `escapes` 1,024,000, `beam.erlc` | 4.74 s, 2.21 GB | 3.57 s, 896 MB |
| `strings` `escapes` 4,096,000, `beam` | cap | 30.3 s, 3.11 GB |
| `strings` `multiline` 256,000, `beam.erlc` | 3.88 s, 1.69 GB | 6.75 s, 1.08 GB |
| `strings` `multiline` 1,024,000, `beam` | cap | 35.4 s, 3.90 GB |
| `comments` `line` 1,000, `fmt-node` | 28.9 s (§SW30) | 0.37 s |
| `comments` `line` 1,000, `fmt-native` | 3.75 s (§SW30) | 0.055 s |
| `comments` `line` 16,000, `fmt-node` / `fmt-native` | (not reached) | 81.1 s / 20.5 s |

**D663 traded erlc's time for its memory on `multiline`.** `escapes` is
better on both, but at 256,000 lines erlc takes 1.08 GB where it took 1.69
and 6.75 s where it took 3.88. One quoted segment of about 3 million source characters
costs erlc more time a character than many short segments of a few each
cost it, and less memory; `long`, one line of 4,096,000 characters with
nothing to escape, takes 5.4 s in both runs. Memory is what stopped the
BEAM: `multiline` at 1,024,000 and `escapes` at 4,096,000 now build under the
4 GB cap, where both reached it. Not pursued further: a literal of
millions of characters is the sweep's, and splitting one into segments of a
few kilobytes would be the way to win back the time if one turns up.

**`comments` `line` is quadratic now**, slope 1.86 then 2.07 on node, 81 s
at 16,000; natively 20.5 s at 16,000 and a timeout at 64,000. `nested`
still overflows node's stack at 1,000, the remainder §SW33.2 names. The
rest of the flags are §SW32.1's: `front` past the cap at 4,096,000 lines,
the memory slopes on `multiline` and on records in `passes` (items 5 and 6).

## SW34 · What D665 left: the formatter's comments, 2026-10-11

D665 left `comments` `line` quadratic, and this section finishes it. Seven
shapes were timed through the CLI (`gren-format --show`, which formats twice)
on node: line comments in one body (`body`, the sweep's `comments` `line`); a
`--` on every item of a list (`lst`) or record (`rec`); a single-line `{- c -}`
on every item of a list (`lstb`); a `--` before every `let` binding (`let`);
before every term of an operator chain (`binop`); and a `--` above and beside
every declaration of a module (`decls`). Each was profiled with
`node --cpu-prof` and fixed where the profile pointed.

`lstb` turned up a second cubic, worse than D665's: 500 items took 21.8 s and
1,000 did not finish in 120 s. A single-line `{- c -}` after an item crosses
the `,` (rule C2), so it holds `LeadsNext`, and `repairTornGapRun` re-classified
every `LeadsNext` comment of the container on each insertion. Each
re-classification sliced and folded over all its siblings.

The rest was one cause in several places. Gren computes every `let` binding,
so `insertCommentIntoSubtree` computed about a dozen tests for every sibling it
passed, and `classifyCommentKind` folded over every sibling before the comment
(`refRow`, `chainedRefRow`, `inOpenerRun`) and walked the next item's whole
subtree (`nextItemBlocksFrontGlue`). That happened whichever branch read them.
In an operator chain the next item is the rest of the chain.

### SW34.1 · The fixes

All are in `gilramir/gren-format-lib` (`geng` 46fb8f0). The same change, with
D665's, is on its `main` for stock Gren (a46674a, with a CHANGELOG entry).

- **D666 · A comment is placed by looking only at the siblings near it.** In
  `Formatter.Logical.Comments`:
  - The owner search starts at the last sibling that starts at or before the
    comment; no earlier one can own it. It stops at the owner, and first
    refuses three kinds of sibling: one with no body, one a later sibling
    claims, and one that starts after the comment. That last one cannot own
    the comment either: `commentAfterBracketOpen` needs a recorded opening
    bracket at or before the comment, and `lpnWithBracketStart`, the only
    thing that records one, pulls the node's first position back to it.
  - The insertion point is searched from the end.
  - `repairTornGapRun` asks only a bracket container, since
    `classifyCommentKind` answers `LeadsNext` only for one. It asks only the
    comment run ending at the insertion, the run after it, the item after that
    and that item's run. A `LeadsNext` comment's role is read from its gap run,
    the items bounding it and whether anything but comments comes before it,
    and an item between it and the insertion keeps all of those.
  - The folds above are functions, read by the branch that needs them, and
    `gapRunCrossesTogether` searches from each end of the run.
  - At the top level, `findOrCreateOrigRow`, `tryLeadingGluedAttach` and
    `coveredByOtherDecl` stop at the first declaration past the comment. The
    root's children are in source order (`sortOriginalRows`, and a fresh
    comment row is inserted in order). `findOrCreateOrigRow` slices where it
    built `after` through the rest of the module, and `findIndexed` stops where
    it finds.
- **D667 · `lpnNode` computes a node's cached bounds without a record per
  child.** The first and last positions and the last bracket are early-exit
  searches, and the rows are two numeric folds. Each insertion rebuilds its
  parent, so this cost was paid once for every sibling of every comment.
- **D668 · `FlowAssembly.pairLeadingComments` finds each comment run once.**
  Each index's run end and run leader come from one pass in each direction.
  An item's leading run is walked back over that run alone, where it was a
  slice and a fold over every item before the item. This was half of `body`'s
  time at 4,000.

Through the CLI, on a quiet machine (load 1.3):

| shape | size | D665's library | now |
|---|---|---|---|
| `body` | 1,000 | 0.47 s | 0.20 s |
| `body` | 4,000 | 4.65 s | 0.50 s |
| `body` | 16,000 | | 3.92 s |
| `lstb` | 500 | 21.75 s | 0.22 s |
| `lstb` | 16,000 | | 50.3 s |
| `lst` | 4,000 | 12.22 s | 1.89 s |
| `lst` | 16,000 | | 50.8 s |
| `rec` | 4,000 | 14.11 s | 2.11 s |
| `let` | 4,000 | 13.36 s | 2.25 s |
| `decls` | 4,000 | 7.50 s | 1.51 s |
| `decls` | 16,000 | | 8.83 s |
| `binop` | 4,000 | 25.2 s | 11.6 s |

The library's 392 tests pass on `geng` and 415 on `main`. `gen-random.py
--diff-against` the D665 CLI found no module formatted differently in 20,000.
Its 18 `break-ignored` findings are as many as D665's run had, and are the old
CLI's too, since none came out differently.

On stock Gren (`main` built with `gren` 0.6.6 against core 7.4.2, D665 not on
it before), 1,000 comments in a body take 0.27 s where they took 29.3, and
`lstb` at 500 0.37 s where it took 49.7. `decls` at 4,000 is 6.4 s there, 2.4 s
without its comments, and 22.9 s at 8,000. That part is core 7.4.2's
`String.Parser.Advanced.findSubString`: it slices off the rest of the file and
lists every newline in it for each line comment. Upstream fixed it in d90f90d,
released in core 7.5.0, so no report is needed.

### SW34.2 · The sweep and the gates

`comments` for `fmt-node` and `fmt-native` against this repository at
57adc90c with the library at 46fb8f0
(`results/2026-10-11-57adc90c-sw34-comments.tsv`). `bench/native-fmt`'s
driver formats once:

| `line` | §SW33.4 node | now node | §SW33.4 native | now native |
|---|---|---|---|---|
| 1,000 | 0.37 s | 0.108 s | 0.055 s | 0.013 s |
| 4,000 | 4.63 s | 0.395 s | 0.838 s | 0.122 s |
| 16,000 | 81.1 s | 3.27 s | 20.5 s | 5.84 s |
| 64,000 | | timeout | timeout | 4 GB cap at 6.3 s |

On node `line` grows by 8.3 times from 4,000 to 16,000. Natively it grows by
48 times, and at 16,000 native is slower than node (5.84 s against 3.27) and
larger (138 MB against 98). At 64,000 it reaches the memory cap in 6.3 s. The
copies each insertion makes of a long children array are what native pays
for; that looks like §SW30.2 item 11's remembered slots, which are registered,
and is not pursued here. `doc` and `nested` are as §SW33.4 had them, `nested`
still past node's stack at 1,000.

`fmt` (1,362 s, formatting changed no Core) and `fmt-fuzz` (949 s, 4 of 4
fuzzers) pass with the fork rebuilt on the library. These are the gates a
formatter change moves, as for D665; nothing else reads the library.

### SW34.3 · What is left

- **Each insertion still rebuilds its parent's bounds over all its children,
  and copies the array.** Both are tight loops now, so the slope is about 1.9:
  `lst` 1.89 s at 4,000 and 50.8 s at 16,000. Going lower needs bounds updated
  by the insertion instead of recomputed. `lpnReplaceChildren`'s adjustments
  (`lpnBracketNode`, `lpnWithBracketStart`, the elastic close) would have to
  be reproduced exactly, so that is a design change, not a fix. Registered.
- **An operator chain nests**: `OpAndRhs` holds the next `OpAndRhs`, so the
  kth comment descends k levels and each level is rebuilt. That is 11.6 s at
  4,000, and node runs out of its 2 GB heap at 16,000. It is the same nesting
  behind §SW30's stack overflow on `operators`. A flat chain in the logical
  tree is the fix, and it touches the renderer. Registered.
- `let` without comments is still quadratic (3.84 s at 4,000), §SW30's `let`
  `wide`, registered there.

## SW35 · §SW34.3's remainders, 2026-10-11

§SW34.3 left three things: each comment rebuilt its parent's bounds, an
operator chain nests, and `let` without comments was quadratic. This section
fixes the first and the third. The second is a design change in the logical
tree and the renderer, and stays registered.

All timings are through the CLI (`gren-format --show`, which formats twice) on
node, against the CLI built from 46fb8f0, §SW34's library. Every output below is
byte-identical to that CLI's. The shapes are §SW34's, plus `letplain`: one
`let` of N definitions, each the last plus one, with no comments, as §SW30's
`let` `wide`.

### SW35.1 · The fixes

All are in `gilramir/gren-format-lib` (`geng` ee0edf4). The same change is on
its `main` for stock Gren (bc7c9d6, with a CHANGELOG entry).

- **D669 · `MakeRenderBox.assembleFlowImpl` keeps its finished rows in a
  `Builder`.** Each row was pushed onto an `Array`, which copies it, so a flow
  of many rows was quadratic: 41% of `letplain` at 16,000. The last row is held
  apart, since a glue replaces it, and the height of the rows before it is
  kept as a sum, which only a measuring pass asks for.

  §SW34.3 gave `letplain` 3.84 s at 4,000. 46fb8f0 takes 1.13 s on it. The
  3.84 s could not be reproduced and should not be compared against.
- **D670 · A comment's container updates its bounds from the child that
  changed.** `LogicalPrintingTree.lpnReplaceChildrenGrown` takes the old node,
  the children removed, the children added and the new children:
  - The row range is the old one widened by what was added. This holds only
    when every removed child's range lies inside the added range. A comment
    placed into a child only makes that child grow, so this is the usual case.
  - The bracket end stays the old one. This holds when the node had a bracket
    end, or when neither the node nor anything added or removed has one.
  - The first and last positions come from the same early-exit searches
    `lpnNode` uses. `pullBackToBracketStart` is `lpnWithBracketStart`'s rule,
    shared by both.

  In every other case it calls `lpnReplaceChildren`, and its doc comment
  argues that both give the same node. A node of 16 children or fewer is
  always rebuilt by `lpnReplaceChildren`. On an operator chain, which nests
  one two-child node in the next, the record update and the tests made `binop`
  60% slower than the rebuild (21.6 s against 13.2 at 4,000).
- **D671 · The owner and the insertion point are found by bisection.** The
  owner is the last child starting at or before the comment. The insertion
  point is the last child ending at or before it. Both were searches from the
  end, and once D670 had made the bounds cheap they were 55% of `lst`.
  `Comments.lastIndexAtOrBefore` bisects the children, walking back over a
  child with no position. Below 17 children, or when the children are not in
  source order, it searches from the end as before.

  Every container's children are in source order but one. An elided token
  takes its neighbour's position (`mkZeroWidthText`), but an `import`'s `as`
  and alias take the end of the whole import (`MakeLogical`), past its
  `exposing` list. `childrenInSourceOrder` therefore answers false for an
  `OriginalRows`, the shape of every declaration header.

  This was found by a build that ran both the bisection and the old search and
  marked every comment where they disagreed. It disagreed in one place:
  `TrickyComments`'s `import Dict as D exposing {- … -} (Dict)`, a container of
  6 children. That build found no disagreement in the other 1,403 sources under
  `vendor/`. In 20,000 `gen-random.py` modules it formatted no module
  differently from 46fb8f0.

| shape | size | 46fb8f0 | now |
|---|---|---|---|
| `body` | 4,000 | 0.51 s | 0.37 s |
| `body` | 16,000 | 4.01 s | 1.32 s |
| `lst` | 4,000 | 2.08 s | 0.77 s |
| `lst` | 16,000 | 52.6 s | 18.4 s |
| `lstb` | 4,000 | 2.19 s | 0.80 s |
| `lstb` | 16,000 | 55.8 s | 20.6 s |
| `rec` | 4,000 | 2.34 s | 1.02 s |
| `rec` | 16,000 | 61.1 s | 19.6 s |
| `let` | 4,000 | 2.40 s | 1.12 s |
| `let` | 16,000 | 42.6 s | 6.91 s |
| `letplain` | 4,000 | 1.13 s | 1.09 s |
| `letplain` | 16,000 | 7.53 s | 3.80 s |
| `decls` | 4,000 | 1.10 s | 1.17 s |
| `decls` | 16,000 | 3.73 s | 3.76 s |
| `binop` | 4,000 | 13.2 s | 13.6 s |

With node's default stack, `binop` overflows it at 2,000 on both CLIs; its row
was run with `--stack-size=30000`. §SW34 gave it 11.6 s at 4,000 without
naming a stack size. `decls` puts its comments in the module root, which
D666 already searched only near the comment, so it does not move.

### SW35.2 · The gates, and stock Gren

The library's 392 tests pass on `geng`. `gen-random.py --diff-against` the
46fb8f0 CLI found no module formatted differently in 20,000. Its 18
`break-ignored` findings are §SW34's seeds, and the old CLI formats each of
their pairs the same way. `fmt` passes with the fork rebuilt on the library:
formatting changed no Core. `fmt-fuzz` was not run, since no syntax changed.

The same change is on the library's `main` for stock Gren. There the tests
pass 415, and so do the `gren-format` CLI's 93, built on it with `gren` 0.6.6
and core 7.4.2. Outputs are identical to a46674a, §SW34's `main`:

| shape | size | a46674a | now |
|---|---|---|---|
| `body` | 4,000 | 1.32 s | 0.91 s |
| `lst` | 4,000 | 4.15 s | 1.98 s |
| `lstb` | 4,000 | 4.71 s | 2.45 s |
| `rec` | 4,000 | 6.78 s | 3.11 s |
| `let` | 4,000 | 6.17 s | 3.75 s |
| `letplain` | 4,000 | 2.52 s | 2.55 s |
| `letplain` | 16,000 | 13.1 s | 9.56 s |

The stock CLI cannot simply move to the core release that fixes
`findSubString` (§SW34.1). On 7.5.0 the CLI and its test runner exit 0 and
print nothing, even formatting a three-line module. On 7.6.0, released today
and fixing the scheduler, 15 of the CLI's 93 tests fail, the same with
a46674a's library: `--remove-unused-imports` keeps an unused import that has
a comment above it. 7.5.0 changed the parser's columns, `chompIf` and
`chompWhile` to code points, and the scheduler; which of these the CLI trips
on has not been looked for. Registered.

### SW35.3 · What is left

- **Placing a comment copies its container's children.** The bounds no
  longer cost the siblings, but each insertion still appends and slices a
  children array holding every item and every comment already placed. That
  is 69% of `lst` at 16,000, where the slope from 4,000 is still about 2.3.
  Placing a container's comments in one pass would remove it. Registered,
  replacing §SW34.3's entry for the bounds.
- **An operator chain nests**, as §SW34.3 had it. Unchanged, and still
  registered.
- **The stock CLI on core 7.6.0**, above.

## SW36 · The operator chain, 2026-10-11

§SW34.3 and §SW35.3 left an operator chain nested: each `OpAndRhs` held the
next as its last child, so a chain of n operators was a tree n deep. The kth
comment of a chain went down k levels and rebuilt each, and every walk over
the tree — comments, `RenderTree.lower`, rendering — recursed once per
operator. On node's default stack `geng fmt --show` failed at 2,000 operators,
with comments or without. §SW30's `operators` and `long-lines` `sum` probes
overflowed at 4,000.

`InsertExpressions` had rebuilt the nesting on purpose, from a flattened chain,
"so comment insertion and the comment-bearing fill renderer stay
byte-identical". So the question was what reads it:

- **Comment placement.** A comment past operator k landed inside the kth
  `OpAndRhs`, among `[op, operand…, the next OpAndRhs]`. Classification in a
  chain is `row > chainedRefRow before`, which reads only the siblings before the
  comment, and those are the same in a flat link. Ownership is the walk down:
  `childOwnsComment` cannot refuse an `OpAndRhs` that starts at or before the
  comment except by its rows, and every nested link's rows reached the end of the
  chain. Insertion redirects a comment only into an `IndentedBlock`,
  `PipelineStep` or `BodyBlock`, never into an `OpAndRhs`. One fact did depend
  on the nesting: a non-final link's last child always had a following sibling,
  the next link, and `blockTailKeepsCommentOutside` reads that.
- **`RenderTree.lower`'s `sharesRowWithPrevItem`.** For link k+1 it compared
  with the previous non-comment sibling, which was link k's last operand.
- **The renderer.** The comment-free layouts and the vertical layout already
  flattened the chain (`flattenBinopNodes`). Only `binopChainFlow`, a chain with
  comments that do not break it, composes each level's box around the next.
  The flags it reads are cached (`subtreeHasComment` is `rnHasComment`).

### SW36.1 · The fixes

All are in `gilramir/gren-format-lib` (`geng` 12aa52e). The same change is on
its `main` for stock Gren (4a4301b, with a CHANGELOG entry), where 4,000
commented terms take the CLI 2.2 s where they took 16.5 s on a raised stack.

- **D672 · A `Binop` holds its chain flat:** the first operand's nodes, then one
  `OpAndRhs [op, operand…]` per operator (`InsertExpressions.buildOpAndRhsChain`).
  What read the nesting is given its value:
  - `Comments.insertCommentIntoSubtree`, at a `Binop`, hands a comment past an
    operator to the link whose operator precedes it when the comment's row is at
    or before the chain's last row, which is the old walk's answer: each link's
    rows end before the next link's operator, so every nested link reached the
    last link's last row. A comment past that stays at the `Binop`, as it did.
    `insertCommentIntoLevel` carries whether a later link follows, for
    `hasNoFollowingSibling`.
  - `RenderTree.lowerChildren` compares a link's row with the previous link's
    last non-comment child.
  - `RenderTree.rnNestBinopChain` rebuilds the nested children, from the right
    with `rnReplaceChildren`, for `binopChainFlow` alone. Each link keeps its
    flags, and `hasComment` comes out as the nested node's.
  - `BinopLayout.flattenBinopNodes` reads a flat chain as it stands, and
    anything else through the nesting as before.
- **D673 · The parser's left-nested chains are walked in loops.**
  `InsertExpressions.flattenBinop` and `flattenPipeline` collect the left spine
  into builders, where they recursed down it and appended each operand to the
  ones below, and `Compiler.Ast.Compare.compareBinops` compares two chains level
  by level in a loop. Its first version recursed inside `Result.andThen` and
  still overflowed; the loop matches the `Result` and calls itself in a branch.
  The recursion had built its context string at every level, `binop.left`
  repeated once per level; a context names its depth now, `binop.left*k`.
  `geng fmt` runs this comparison (`Terminal/Format.geng`).
- **D674 · Seven folds that grew an array are linear:**
  - `binopChainIndentedLines`, the lines of a broken chain;
  - `FlowAssembly.groupBinopByPrecedence` and `binopForceVertical`, the
    precedence groups;
  - `BinopLayout.assembleBinopBox`'s segments, and `inlineBinopBox`, which only
    checked that each group is one line;
  - `Comments.peelOwnLineTrailingRun`, which split off a node's trailing comments
    by an `Array.foldr` of `pushFirst`, and takes a search and two slices;
  - `insertBinops`' operands and a pipeline's steps, by `traverseResult`;
  - `Comments.movePipelineStepTrailers`' output, into a `Builder`.

  Each showed up once the stack no longer stopped the chain: a 64,000-operator
  chain spent three quarters of its time in the first three, and a 32,000-step
  pipeline 55% in the last two.

What is left of the nesting is `binopChainFlow`: a chain on one row with inline
comments composes a box per level, and overflows at 1,000 terms as it did
(`Box.renderLineState`, `binopChainFlowItems`).

### SW36.2 · Measured

Through the CLI on node. "Before" is §SW35's library (ee0edf4), and where it
needed more stack, `--stack-size=30000`; every output is byte-identical to it.
`plain` is `x` and N terms, `+ k` a line; `binop` puts a `-- ck` above each;
`sum` is N terms on one row; `pipe` is N `|> add k` steps.

| shape | size | before | now |
|---|---|---|---|
| `plain`, `--show` | 2,000 | stack overflow (0.45 s raised) | 0.35 s |
| `plain`, `--show` | 16,000 | aborts, raised | 1.67 s |
| `binop`, `--show` | 4,000 | 13.7 s, raised | 0.88 s |
| `binop`, `--show` | 16,000 | aborts, raised | 5.17 s |
| `plain`, one pass | 64,000 | | 2.40 s |
| `sum`, one pass | 32,000 | | 1.29 s |
| `pipe`, one pass | 16,000 | stack overflow | 0.96 s |
| `pipe`, one pass | 64,000 | | 3.30 s |

On the way, before D674, `plain` at 64,000 took 28.0 s for one pass, `sum` at
32,000 4.91 s and `pipe` at 32,000 5.41 s. `lst` and `body` at 16,000 are as §SW35 had them.

`geng fmt --check`, built by the fork, takes 2.5 s on `binop` at 4,000 and 13.2 s
at 16,000, and says `NOT FORMATTED` of a 4,000-term chain written badly.

The sweep's `operators` and `long-lines` probes for `fmt-node` and `fmt-native`
against this repository at 4194eb84 with the library at ee0edf4 and this
section's changes (`results/2026-10-11-4194eb84-sw36-chains.tsv`), at 64,000.
"Flat" is the first run of this section, with the chain flat and the walks in
loops but before D674; §SW30 overflowed node's stack at 4,000 on `plus`, `mixed`
and `sum`, and at 16,000 on `pipe` before D673:

| probe | flat, node | now, node | flat, native | now, native |
|---|---|---|---|---|
| `operators` `plus` | 53.1 s | 4.50 s | 49.3 s | 1.47 s |
| `operators` `mixed` | 34.8 s | 4.32 s | 31.9 s | 1.46 s |
| `operators` `pipe` | stack overflow at 16,000 | 6.20 s | 69.6 s | 2.07 s |
| `long-lines` `sum` | 70.7 s | 4.35 s | 66.2 s | 1.43 s |

All four are linear now, and native is faster than node on each. `long-lines`
`record` (22.4 s on node at 64,000) and `call` (69.3 s) are as they were; they
are not chains, and are registered below.

One sweep was wrong on the way, and the reason is fixed. The fmt drivers are
cached under the toolchain's fingerprint, which marked a dirty checkout with a
bare `+`, so a run after a further edit to the library found the driver of the
run before and measured that: `pipe` at 64,000 came out at 39.9 s after D674's
pipeline folds. `sweep.py`'s `git_dirty` now adds a hash of the checkout's
diff (`ee0edf4486+4bf44939`), and the numbers above are from a driver built
from the library as this section leaves it.

### SW36.3 · The gates

The library's 392 tests pass. `gen-random.py --diff-against` ee0edf4's CLI finds
no difference in 20,000 modules; its 18 `break-ignored` findings are §SW34's.
Since few random modules have long commented chains, a generator of its own
(chains of 2 to 9 operators of every precedence, operands of every shape, nested
chains in parentheses, and a `{- -}`, `--` or multi-line comment in any gap, in
a body, a list, a call argument or a `let`) compared the two CLIs' first pass on
60,000 modules, 20,000 on each of three builds of this section, the last the
final one: no difference. `fmt` passes with the fork rebuilt on the library:
formatting changed no Core.

### SW36.4 · What is left

- **A chain on one row with inline comments still nests when rendered**
  (`binopChainFlow`): it overflows node's stack at 1,000 terms, as it did.
  Rendering it flat needs the nested composition of boxes said another way.
  Registered.
- **A long call or record on one row is quadratic**: `long-lines` `call` 69.3 s
  and `record` 22.4 s on node at 64,000. In `call` the profile at 32,000 puts
  the time in two pushes: the flow's current row in
  `MakeRenderBox.assembleFlowImpl`, and `compiler-common`'s
  `Expression.pushStateArg`, which the fork's front end shares. Registered.
- **Placing a comment copies its container's children**, as §SW35.3 had it. A
  chain is now one container, so its comments pay it too: 16,000 commented terms
  spend about half of their time in the collector, on what the copies leave.

`docs/user/performance.md` is a first draft of documentation for people writing
Geng, drawn from §SW33–§SW36: what made `geng fmt` super-linear, what it cost,
and what to write instead.

## SW37 · A long call or record on one row, 2026-10-11

§SW36.4 left `long-lines` `call` at 69.3 s and `record` at 22.4 s on node at
64,000, quadratic. The first question was whether the fork's front end shared
it, since the profile of `call` named `compiler-common`'s
`Expression.pushStateArg`, and the sweep's `front` target stops at 4,000:
at 16,000 it exits 1. That is not a quadratic. The Haskell parser's column is a
`Word16`, so a line past 65,535 columns does not parse (`compiler#147`, which
§SW30.2 noted among its "Not findings"), and `call` at 16,000 is a line of
about 100,000. Rows are `Word16` too; nothing tested that limit.

### SW37.1 · The fixes

The CLI's times on node, `--show`, at 64,000, each line adding one fix to the
line above it:

| | `call` | `record` |
|---|---|---|
| §SW36 | 72.4 s | 24.0 s |
| D675, the flow's current row | 37.8 s | 23.2 s |
| D678, the parser's arguments | 20.7 s | |
| D679, the folds | 3.74 s | 6.61 s |

- **D675 · `MakeRenderBox.assembleFlowImpl` keeps the current row in a
  `Builder`, and the measures too.** A row was an `Array` that each item
  was pushed onto, interspersed with spaces when it was flushed; it is
  `{ items : Builder, count }`, the spaces pushed with the items, and `noRow`'s
  builder is never pushed to. At 32,000, `call` spent 54% of its time in
  `Array.pushLast` and 18% in `Array.append`, here and in the parser's
  arguments (D678).
- **D678 · `compiler-common`'s `pushStateArg` collects a call's arguments in a
  `Builder`**, converted at the two places the call is made. It was 18% of
  `call` at 32,000. It is the pattern
  `docs/upstream/compiler-common-parser-loops-are-quadratic.md` reports, and
  the report now names it.
- **D679 · Fifteen of the formatter's folds answer what they add.** Each was a
  `resultFoldl` whose step pushed onto the array it was handed; none read it.
  `Formatter.Results` collects them: `traverseResult` for a step that adds one
  node, and a new `resultConcatMap` for one that adds an array, which
  `Builder.append`s it. Record fields in a literal and an update, `let`
  definitions, `when` branches, a lambda's and a definition's arguments
  (`InsertPatterns.insertArgPattern`, which `call`'s 64,000 parameters went
  through), record and array pattern items, a signature's arrows, a record
  type's fields, a custom type's variants, and a class's and an instance's
  methods. `folderInsertElseIfBranch` reads the last body before it, so it
  keeps its fold, over `{ nodes : Builder, lastBody }`. At 64,000, 44% of
  `record` was the record-field fold.

  The first `traverseResult` here was the two-pass one already in
  `Results`: `Array.map` of the step, `Array.findFirst` for an `Err`, and
  `Array.mapAndKeepJust`. Linear, and slower than the quadratic it replaced,
  at the sizes the sweep runs: `when` `int` at 16,000 took 5.0 s and 960 MB
  where the quadratic fold took 3.95 s and 397 MB, and `custom-type` 13.4 s and
  1.6 GB where it took 9.3 s and 850 MB, the collector 45% of the run. The
  sweep showed it; a CLI built from the library with each change backed out in
  turn put it on `insertWhen`'s fold, and `traverseResult` as one `Array.foldl`
  into a `Builder` sized to the input takes 3.84 s and 383 MB and 9.0 s and
  590 MB. That is the `traverseResult` committed, and the renderer's own
  uses of it, which were there before, take it too.

The library changes are on `gilramir/gren-format-lib`'s `geng` (24c6cd3)
and, for stock Gren, its `main` (b3bfa43, with a CHANGELOG entry); D678 is
`compiler-common`'s ad031aa, and D676 and D677 the fork's db550b9e.

### SW37.2 · The native driver crashed: D676 and D677

With D675 built, the sweep's native formatter crashed on the first line of every
input: `Box.renderLineState` read a NULL `Line`. Backing `MakeRenderBox` out
cured it; the code was right, and the C was not. Two programs of a dozen lines
reproduced it, one through the specializer and one through the fold
specializer, both ending in `Core.Pass.Mono`, and in both the C pushed onto
the Builder with `tr_push_U`, the unit shape, where the value was a pointer.
The runtime starts a new buffer when the element size changes, keeping nothing,
so the elements already pushed came back NULL.

- **D676 · `Mono.isGeneric` reads a local's type unquantified,** as `local`
  beside it already did. The specializer binds a local's copy at
  `forall a. …`: `rowOf l = { items = Builder.pushLast l …, count = 1 }` takes
  a `Num` witness from its `count`, so it is copied for `Int` and keeps its own
  `a`. `freeVars` does not count a quantified variable, so `Mono` took the copy
  for closed, walked it once where it stood, and D493 made `a` `{}`, though
  values of it are built. `docs/m3-native.md`'s D493 is amended.
- **D677 · `FoldSpec.classify` takes a `let`-bound function at the use's
  type** (`Specialize.matchT` of its unquantified type against the use's,
  and `retype`). One that generalized was copied as written, in its own
  variables, with its captures passed at them, and `Mono` made those `{}`
  for the same reason. `docs/m3-fold.md`'s "An argument is known" is amended.

`corpus/accept/local-generic-copied` holds both routes, and a record pushed
through them, and passes on every target. Without either fix it fails on
`geng-c`: without both, UBSan reports a call through a pointer to the wrong
function type; with D676 alone, it exits on signal 11. No golden moved:
`core-golden` adds the case's own files, and in `deps.sha256` only its name,
beside hashes already listed.

Neither the corpus nor the gates had a let-bound function that generalized,
took a witness or was handed to a fold, and pushed its argument onto a
`Builder`. The formatter's driver, built natively by the sweep, is the largest
Geng program built natively, and found it.

### SW37.3 · Measured

The sweep against this repository at 3772961d with this section's changes
(`results/2026-10-11-3772961d-sw37-folds.tsv`); "before" is §SW30
(`2026-10-10-5bd9238cc9.tsv`) and, for `long-lines`, §SW36
(`2026-10-11-4194eb84-sw36-chains.tsv`).

At the largest size each target finished, or where it stopped. §SW33–§SW36
changed the formatter between §SW30 and this section, so the rows after
`long-lines` are not this section's alone; the CLI
built from 3772961d against this section's, on the same compiler, takes 3.95 s
against 3.84 on `when` `int` at 16,000, and 9.3 s against 9.0 on
`custom-type`.

| probe | size | before, node | now, node | before, native | now, native |
|---|---|---|---|---|---|
| `long-lines` `call` | 64,000 | 69.3 s | 3.43 s | 63.4 s | 1.18 s |
| `long-lines` `record` | 64,000 | 22.4 s | 6.13 s | 18.4 s | 1.95 s |
| `records` `literal` | 16,000 | 3.26 s | 3.14 s | 2.92 s | 1.06 s |
| `records` `update` | 16,000 | 6.43 s | 7.02 s | 4.81 s | 1.99 s |
| `records` `pattern` | 16,000 | 3.78 s | 3.60 s | 3.99 s | 1.18 s |
| `let` `wide` | 64,000 | 63.2 s at 16,000 | 14.7 s | cap at 16,000 | 13.7 s |
| `if-chain` | 64,000 | timeout at 16,000 | 16.8 s | timeout at 4,000 | 18.5 s |
| `when` `int` | 64,000 | 85.6 s | 55.7 s | cap at 16,000 | cap at 16,000 |
| `when` `nested` | 16,000 | 24.7 s | 18.4 s | timeout at 4,000 | 113 s at 4,000 |
| `custom-type` | 16,000 | 9.02 s | 8.45 s | cap at 16,000 | cap at 16,000 |
| `arity` `annotated` | 4,096 | stack overflow | stack overflow | 3.77 s | 2.11 s |

`long-lines` `call` and `record` are linear on both targets, and native is
faster than node on each. `records` `update` on node is within what two runs of
this section gave (6.53 s and 7.02 s). The first run of this section, with the
two-pass `traverseResult`, is kept out of `results/`; it had `when` `int` at
64,000 at 64.8 s and 1.9 GB.

### SW37.4 · The gates, and stock Gren

All eleven gates pass, without `fmt-fuzz`, as no syntax changed. The library's
392 tests pass. `gen-random.py --diff-against` the 3772961d CLI finds no
difference in 20,000 modules; its 18 `break-ignored` findings are §SW34's. On
`main`, with stock Gren, the library's 415 tests pass, the stock CLI's 105
pass against it, and the 796 fixtures format as before. Through that CLI, `call`
at 64,000 takes 36.1 s where it took 85.4, and `record` 23.4 s where it took
39.6; the rest is stock `compiler-common` 3.0.0's parser, which collects both
an element at a time, as the upstream report has it.

`scripts/upstream-drift.sh` listed six new commits on `compiler-common`. Five
are not taken: the fork has three of them in its own form (a name's letters in
any script, a hex literal's digit added before it touches the accumulator, a
record update as an accessible term) and two touch only dependencies and
`devbox.lock`. The sixth, 4d2d37f, holds a top-level declaration to column 1.
The fork already refuses a later declaration off column 1, but takes a first
one indented, and `geng fmt` writes it at column 1, a module the compiler
refuses; registered, to carry by hand.

### SW37.5 · What is left

- **A `when` and a custom type are still quadratic on node:** `when` `int`
  and `string` take about 56 s at 64,000, with a slope near 1.97, and
  `custom-type` reaches the 120 s timeout at 64,000. The profile of `when`
  `int` at 64,000 names two more folds that grow an array, both in the
  renderer: `BoxOps.stackWithBlanks`, which joins the branches with
  `acc ++ [ B.blankLine, b ]`, 45% of the run, and `renderWhenBranchesBox`'s
  `boxes`, 24%. `custom-type` at 16,000 spends 32% in the first. Registered.
- **Natively, `when` and `custom-type` are §SW30.2's item 11**, the
  remembered slots: 6.7 s at 4,000 against node's 0.6 s, and the 4 GB cap at
  16,000. Unchanged, and registered there.
- **A chain on one row with inline comments still nests when rendered**, and
  **placing a comment copies its container's children**, as §SW36.4 had them.
- **A line past 65,535 columns does not parse** in the fork's front end, as on
  stock (`compiler#147`); `geng fmt` formats it.

## SW38 · A `when` and a custom type of many branches, and column 1, 2026-10-12

§SW37.5 left `when` `int` and `string` at about 56 s on node at 64,000, and
`custom-type` past the 120 s timeout, both quadratic, with two folds named.
§SW37.4 registered upstream's 4d2d37f, a top-level declaration held to column
1, to carry by hand.

### SW38.1 · The folds: D680

**D680 · Three of the renderer's folds build into a `Builder`.** Each pushed
the box it made onto the array of the ones before it, which copies that array:

- `BoxOps.stackWithBlanks`, which joins a `when`'s branches with a blank line
  between each, appended `[ B.blankLine, b ]` to what it had. It pushes both
  into a `Builder` sized to `2n - 1`.
- `renderWhenBranchesBox` pushed each branch onto `boxes`, and a comment that
  glues onto the branch before it popped that branch and pushed it back
  glued. The branches go into a `Builder`, and the last is held beside it, so
  that a comment glues onto the one it holds; the else-if fold of D679 is the
  same shape.
- `makeUnionBodyVerticalBox`, a custom type's variants one a line, the same
  way, with the same fix. The profile of `custom-type` at 64,000 named it once
  the first two were fixed: 35% of the run, in `Array.pushLast`.

The CLI's times on node, `--show`, against the CLI built from cc1dea91 on the
same compiler, with the same output at each size:

| | size | before | after |
|---|---|---|---|
| `when` `int` | 16,000 | 3.90 s | 1.89 s |
| `when` `int` | 64,000 | 55.7 s (§SW37.3) | 7.14 s |
| `when` `string` | 64,000 | 56 s (§SW37.3) | 8.33 s |
| `custom-type` | 16,000 | 8.61 s | 5.13 s |
| `custom-type` | 64,000 | 138.4 s | 21.1 s |

From 16,000 to 64,000 `when` `int` grows 3.8 times and `custom-type` 4.1
times. In the profile of `custom-type` at 64,000 after the change, the
collector is 29% and nothing else is above 7%.

The same change is on `gren-format-lib`'s `main`, for stock Gren, where the
rest of the time is elsewhere: through the stock CLI at 16,000, `when` `int`
takes 14.0 s where it took 17.1, and `custom-type` 34.6 s where 41.9.

The library change is on `gilramir/gren-format-lib`'s `geng` (ef6e823) and,
for stock Gren, its `main` (a4b4f49, with a CHANGELOG entry).

### SW38.2 · Column 1: D681

**D681 · A top-level declaration, and an attribute above one, start at column
1, as upstream's 4d2d37f has it.** `Space.checkStartOfLine` and
`Declaration.ExpectedColumnOne` are upstream's, and `Declaration.parser` checks
the column after the documentation comment, as upstream does. The fork's
parser also has attributes, which upstream's has not, and `geng make` refuses
both an indented attribute ("UNFINISHED IMPORT", after the imports) and a
declaration indented under one ("I was expecting the declaration this
attribute is attached to next"). The first is the check above, since an
attribute comes after the documentation comment; for the second, both
attribute parsers, `bareAttributeEndParser` and `attributeArgsParser`, check
the column after the fresh line they already required, and answer
`AttributeNeedsFreshLine`. `compiler-common`'s suite gains four of 4d2d37f's
tests and two for the attributes: 443 pass, where `suites.py` held it to 437.
The fifth of upstream's tests pins a refusal that is not this check's. It is
`compiler-common`'s a3c44f8.

`geng fmt` on §SW37.4's module, whose first declaration is indented, now says
"Expected to find a declaration here", where it wrote the declaration at
column 1, a module the compiler refuses.

One of the library's fixtures had relied on what the check refuses.
`ImportStatements/LeadingGluedComment` ended in a block comment glued in front
of a top-level function, `{- … -} myFunc x =`, which `geng make` refuses: after
the imports as an unfinished import, and after another declaration as part of
it. That half is dropped on `geng` and the test's description says so; the
glued imports stay. On `main`, stock `compiler-common` 3.0.0 does not have
4d2d37f, and the fixture is unchanged.

Not covered, and registered: a block comment glued in front of an import
(`{- c -} import Os`, which `geng make` refuses as "TOO MUCH INDENTATION"), or
in front of a definition under its signature (`foo : Int` ⏎
`{- c -} foo =`, "EXPECTING DEFINITION"), still parses in the fork's
front end. 4d2d37f holds only a declaration's head to column 1, so stock is
likely the same; that is the next step's to show.

### SW38.3 · Measured

The sweep of `when` and `custom-type` on `fmt-node` and `fmt-native` against
this repository at cc1dea91 with this section's changes
(`results/2026-10-12-cc1dea91-sw38-branches.tsv`); "before" is §SW37.3.

| probe | size | before, node | now, node | before, native | now, native |
|---|---|---|---|---|---|
| `when` `int` | 64,000 | 55.7 s | 6.44 s | cap at 16,000 | 3.55 s |
| `when` `string` | 64,000 | about 56 s | 7.25 s | cap at 16,000 | 4.20 s |
| `when` `nested` | 16,000 | 18.4 s | 6.73 s | 113 s at 4,000 | 2.28 s |
| `when` `nested` | 64,000 | | 29.0 s | | 19.3 s |
| `custom-type` | 16,000 | 8.45 s | 4.41 s | cap at 16,000 | 1.73 s |
| `custom-type` | 64,000 | timeout | 19.8 s | | 12.3 s |

Natively, `when` and `custom-type` were §SW30.2's item 11: a remembered slot
at a pinned object kept every dead copy of an array alive, and these folds
made a copy per branch, so they reached the 4 GB cap at 16,000. With the copies
gone they take 440 MB at 64,000 for `when` `int` and 1.06 GB for
`custom-type`, and native is faster than node on every row. Item 11 itself is
not fixed: any other program that copies an array per step still reaches it.

The sweep flags two native slopes: `custom-type` 1.41 to 64,000 (1.73 s at
16,000, 12.3 s at 64,000) and `when` `nested` 1.54 (2.28 s, 19.3 s). On node,
`custom-type` grows 4.5 times from 16,000 to 64,000, and `when` `nested` 4.3
times. Not looked into; registered.

### SW38.4 · The gates, and stock Gren

The library's 392 tests pass. `gen-random.py --diff-against` the cc1dea91 CLI
finds no difference in 20,000 modules; its 18 `break-ignored` findings are
§SW34's, at the same seeds. On `main`, with stock Gren, the library's 415
tests pass, the stock CLI's 93 pass against it, and its 796 fixtures format as
before.

`scripts/upstream-drift.sh` lists nothing new for `compiler-common`; 4d2d37f's
row in `upstream-seen.tsv` now says it is carried. The seven `core` commits
of 7.6.0 are still undecided, and this step does not touch `core`.

### SW38.5 · What is left

- **Natively, `custom-type` and `when` `nested` grow faster than linearly**,
  slopes 1.41 and 1.54 to 64,000 (§SW38.3).
- **A block comment glued in front of an import, or of a definition under its
  signature, still parses** in the fork's front end, where `geng make`
  refuses it (§SW38.2).
- §SW37.5's other items stand: a chain on one row with inline comments still
  nests, placing a comment copies its container's children, and a line past
  65,535 columns does not parse.

## SW39 · core 7.6.0: the upstream drift, 2026-10-12

`scripts/upstream-drift.sh` lists seven `core` commits nobody has decided on,
all of 2026-10-11 and the 7.6.0 release, and nothing new elsewhere. Each
touches a file the fork has rewritten, so each was read against the fork's
code. Three are tooling: `9fa1034` (devbox), `82c72b6` (the changelog) and
`7b3c150` (the release).

**Already in the fork.** `e7ac919` fixes core#174
(`docs/upstream/core-binding-task-runs-once.md`): a binding node carried a
`__running` flag, so a node shared between runs, as `Time.now` is, ran once
and never again, and upstream moves the flag onto the process as `__parked`.
The fork's scheduler has kept a wait on the process since D286, a fresh token
for each, and the node holds only what to run, so the shared node was never
the problem. In `1f44add`, `indices` stops counting matches that overlap; the
fork's `indicesHelp` already starts again past each match, and
`indices "aa" "aaaa"`, upstream's new test, is now a test of the fork's too.
`047b54a`'s `Stream` half is `packages/stream`'s `then(ok, err)` (§SW22).

**D682 (2026-10-12): `Bytes.toHexString` is carried, in Geng.** `b5a5bc9`
adds `toHexString : { padding : Bool } -> Bytes -> String`, two lower-case
digits a byte, with a space between bytes when `padding` is `True`. Upstream's
is kernel JavaScript. The fork's writes the digits into a `Bytes.Transient`
sized for them and reads it back as UTF-8, which the hex digits and the space
are, so the three backends run the same code and need no extern. Upstream's
three tests are in `core`'s tests, which `suites.py` holds at 851 on node and
on the BEAM, where it held 847, the fourth new test being `indices`'s. 
`accept/core-7-6-additions` holds every byte from 0 to 255, padded and not,
the empty and one-byte edges and a slice that starts part-way into its parent,
on every fork target, under a new `core-7-6-additions` feature that stock's
7.4.2 lacks.

**D683 (2026-10-12): a crash in the task that continues a promise is that
crash, in `Crypto` and in `HttpClient`.** `047b54a` turns `Crypto`'s
`.then(answer).catch(failure)` into `.then(answer, failure)`. The answer
steps the process there and then, so the continuation runs inside the
`.then`, and a crash there reached the `.catch` as a failed operation.
`packages/crypto` had the same shape at nine sites and takes the same change.
Measured on `geng-hs`, with a `Debug.todo` after a digest: before it the
program exited 1 on "There was an unforseen error that occured when attempting
to digest some bytes", the `.catch`'s own throw, and after it on the
`Debug.todo`'s `TODO in module`. `node`'s `HttpClient.js`, which upstream did
not touch, has the shape too, ending a `fetch` chain in a `.catch` that turns
an error into a failed request. There the second answer reached an extern
already answered, and the program exited 1 on "extern
HttpClient.requestText: the implementation completed more than once" in place
of the crash. Its steps now answer how to settle rather than settling, and one
`.then` past the `.catch` settles; the `JSON` case still parses inside the
chain, so a body that is not JSON still fails the request.
`accept/crypto-crash-in-continuation` and
`accept/httpclient-crash-in-continuation` hold the crash's first line on every
fork target. On stock the `HttpClient` case exits 0 with nothing on stderr,
since stock's binding ignores the second answer, and the crash is lost;
`docs/upstream/node-httpclient-crash-after-response-is-lost.md`, with
`~/prj/gren-bug-reports/2026-10-12-httpclient-crash-after-response`, waits for
review. That divergence is the first in a case whose spec is a crash, and
`run.py` called it stale because stock's output matched `expected.txt`; a
target recorded as diverging now matches such a spec only with the case's exit
status and crash message as well.

**D684 (2026-10-12): `lastIndexOf ""` stays at the end.** `1f44add` also
makes `lastIndexOf "" s` answer `Just (count s - 1)`, and `Just 0` for `""`,
"to match the behaviour of `firstIndexOf`". The fork answers `Just (count s)`,
as 7.4.2 did, as 7.6.0's own `unitLastIndexOf` does, and as `firstIndexOfFrom
n "" s == Just n` for `n` up to `count s` (D637) says an empty needle is found
at every position, the end included. Stock-gren, the oracle, runs 7.4.2. Run
on 7.6.0, the report's program gives:

| call | 7.4.2 | 7.5.0 | 7.6.0 | `unit…` form | the fork |
|---|---|---|---|---|---|
| `indices "aa" "aaaa"` | `[0,2]` | `[0,1,2]` | `[0,2]` | `[0,2]` | `[0,2]` |
| `firstIndexOf "" ""` | `Just 0` | `Nothing` | `Nothing` | `Just 0` | `Just 0` |
| `lastIndexOf "" "abc"` | `Just 3` | `Nothing` | `Just 2` | `Just 3` | `Just 3` |

`docs/upstream/core-string-indices-ascii-answers-changed.md`, not yet filed,
now says what 7.6.0 left. Its stream companion,
`core-stream-rejection-runs-both-callbacks.md`, is not to be filed: run on
7.6.0, both of its programs answer as on 7.4.2.

**D685 (2026-10-12): an import starts at column 1, and a definition in the
column of its annotation's name, as `gren make` has them.** §SW38.5 left a
block comment glued in front of an import, or in front of a definition under
its annotation, parsing in the fork. Run on stock `compiler-common` at
`e4d61ec`, with the module parser over each module, the comment turned out to be
only one way off the column: stock takes an import at any column, after the
module line or after another import, and a definition at any column under its
annotation, at the top level or in a `let`, all of which `gren make` refuses
("TOO MUCH INDENTATION", "UNFINISHED IMPORT", "EXPECTING DEFINITION",
"PROBLEM IN DEFINITION"). §SW38.2's own example of the second, `foo : Int` ⏎
`{- c -} foo =`, is refused on stock and in the fork, but not for its column:
the type parser reads `Int foo` as one type. A type that ends in a type
variable or an arrow stops, and then the definition is taken from anywhere.
`docs/upstream/compiler-common-import-and-definition-off-column.md`, with
`~/prj/gren-bug-reports/2026-10-12-import-and-definition-off-column`, waits for
review.

In the fork, the import loop reads the `import` keyword and then checks the
column it started at, answering `ImportNotAtColumnOne`; checked before the
keyword, the failure would end the imports without consuming anything and
leave `import` to the declaration parser, which would refuse it as a
declaration. `letDefNamedParser`, which compares the name under an annotation
with the annotation's, compares their columns too, and answers
`DefinitionNotUnderAnnotation`. `compiler-common`'s suite gains nine tests,
seven refusals, upstream's fifth from 4d2d37f among them, and two comments on
a row of their own that still parse, and `suites.py` holds it to 452. The two
that glue a definition under `a` fail without the column check.

`gren-format-lib` on `geng` loses what relied on the old reading.
`LeadingGluedComment`'s glued imports are refused, the last of the fixture,
so it is gone, and `SortingCommentZoo`'s two, "legal" in their own words and
refused by `gren make` too, are on their own rows; formatting it changes those
two rows and nothing else, the sort included. The library's tests are 391, the
fixture fewer. Divergence #31's fixture becomes the form a program has to
take, the comment on its own row, and the catalogue says why; on `main` both
are unchanged. `gen-random.py` no longer draws a comment glued in front of an
import, and that tenth of its imports has none.

The `gren-format` CLI on `geng` is the same. Two of its `--remove-unused-imports`
fixtures, `GluedLeadSpansRows` and `GluedLeadWithRunAbove`, glue a comment in
front of the import they remove. The CLI now refuses both with "Expected this
import to start at column 1", as `geng make` refuses them, so they are gone. `TrailingCommentChain` glued
its kept comment to `import Dict`; that comment now sits on its own row and
still follows `Dict` to its sorted place. The README's two glued rows go too.
`gluedLeadStartRow` stays, as `main` has it for stock Gren. On Geng it cannot
be reached, and `docs/internals.md` says so. The CLI's suite is 90, and
`suites.py` holds it there.

### SW39.1 · The gates

All eleven a non-syntax change needs pass. Seven passed in a first run of all
eleven together (6,378 s). `run`'s 2,981 case-runs include the three new
cases; 45 diverge, where §SW33.3 had 44, the 45th being
`httpclient-crash-in-continuation` on stock Gren, which loses the crash and
exits 0, as its `divergence.txt` says. No STALE was reported, and
`time-every-closed-source` and `main-stalled-exit-status` still pass under
the stricter match above. The other four moved, and each move is explained:

- `core-golden` and `fmt` had no goldens for the three new cases. They also
  had changed hashes for `core.Bytes` (`toHexString`), for `bytes-widths`'
  monomorphized `core.Bytes`, and for the new cases' rows in
  `mono/deps.sha256`. The goldens were rewritten with `--update`, and nothing
  else moved. Both then pass over 181 items.
- `suites` failed on `format-cli`. D685 refuses three of its fixtures, which
  glue a comment in front of an import, as above. With them handled it
  passes at 90.
- `beam` had one row fail: "a source sent to a process on this node, which
  drops it, is freed" counted two sources left where it wants one. That row
  measures when a spawned process has dropped its message, and the machine
  was running ten other gates. Nothing here touches the BEAM runtime. Run
  alone, twice, all 111 rows hold. With the new link goldens, the link
  covers 178 of 190 programs, where it covered 175.

The library's tests are 391; `gen-random.py --diff-against` the CLI built
before this step finds no difference in 20,000 modules, its 15 `break-ignored` findings all
reproduced by that base CLI, the generator having moved the seeds §SW38.4's
18 stood at. `fmt-fuzz` did not run; the syntax Geng takes is narrower, not
new, and gen-random covers what the formatter reads. `scripts/upstream-drift.sh`
lists nothing undecided.

## SW40 · Item 5: the front end, on a profiled build, 2026-10-12

§SW30.2's item 5 left the fork's front end super-linear where stock's is flat,
on nine probes, with the cause not located, "The binary takes `+RTS -s` and
nothing more, so a profiled build of the compiler is the next step." This
section is that step, and the fixes it led to, D686–D690.

### SW40.1 · How it was measured

The fork at `db550b9e` was built three ways, outside its checkout
(`cabal build --builddir`):

- **dev**, `-f dev`, which is what `devbox run build` makes and what every
  gate, the sweep and a user's `geng` run. Its `-O0` is the flag's own
  ("Turn off optimization"), as upstream's `build_dev_bin.sh` has it;
- **`-O2`**, the flag off, as a release would be;
- **profiled**, `-O2 --enable-profiling --profiling-detail=late -rtsopts`.
  Late cost centres are put in after optimization, so the profile is of the
  `-O2` program and not of one the cost centres changed.

A scratch driver builds the sweep's own generated programs
(`bench/sweep/source.py`) with `geng make` staged at `front`, as the sweep
does, with `GENG_BIN` a wrapper that runs the binary under `/usr/bin/time`, so
that a row is the Haskell binary alone, without node's start and the
backend's work. Stock is `gren make` on the same program. Every run is in a
systemd scope with a memory cap.

The `-O0` build costs a factor, not a slope, and does not explain item 5:
before the fixes `records` `update` grew about 4 times from 500 fields to
1,000 at both levels. The factor is large all the same. With this section's
fixes, on an idle machine:

| | dev (`-O0`) | `-O2` |
|---|---|---|
| `nesting` `parens` 16, the fixed cost | 2.14 s | 0.30 s |
| `records` `update` 1,000 | 4.65 s | 0.85 s |
| `if-chain` 64,000 | 20.1 s | 3.83 s |

Every `geng make` pays it, the gates' and a user's alike (§SW40.6).

### SW40.2 · Where the time went

The guess before the profile was the solver's node types
(`m1a-node-types.md`), since `Type.toNodeTypes` converts every expression's
type to a `Can.Type` of its own and a 1,000-field record at 4,000 nodes is
4 million fields. That was not the first cause, and no row's time was in
the type checker or the solver. Five causes in four places took it:

| probe | size | where (share of the profile) |
|---|---|---|
| `records` `update` | 1,000 | `Core.Wire.Encode`, 60%: its collecting pass reports every type inside every occurrence, 4.1 million, and the `Set` of them compares each |
| `if-chain` | 4,000 | `Core.Wire.Encode`'s `Piece` `<>`, 97% |
| `operators` `plus` | 8,000 | the same, 97% |
| `module-mesh` | 256 | the same, 44% |
| `type-depth`, `nesting` `array`, `record` | 256 | the derived `Ord` on Core types, 34–55%, and `<>`, 19–21%, both in the encoder |
| `constraint-chain` | 16,000 | `Core.Order.groups`, 69%; `Canonicalize.Environment.addLocals`, 15% |
| `derive-types` | 2,000 | `Core.Order.groups`, 47%; `Canonicalize.Instance.witnessNameOf`, 8% |

Each probe's module is encoded twice, once for the artifact cache
(`Build.compile`) and once for the stage (`Core.Stage.write`), and every
dependency's once more when the project is first built, so the encoder's cost
is also in the fixed cost.

- **The encoder's `Piece` joined lists.** D92–D94's collecting pass reports
  the strings, qualified names and types an expression needs as three lists
  in a `Piece`, joined by `++`. A `Piece`'s list holds everything under it, so
  an expression n deep copies its child's lists once for each level: an `else
  if` chain, an operator chain, the mesh's sum of every module before.
- **The encoder walked every type at every occurrence.** `withType`, when
  collecting, ran `typeEnc` on the type it was handed, which reports every
  type inside it, and the type table was built from a `Set` of all of them.
  A module's expressions name the same few types thousands of times, so the
  pass cost the sum of their sizes, n² for an update of an n-field record,
  and every one of them was compared on its way into the set.
- **`Core.Order.groups`'s Kahn loop** (C14) took the next group and then
  ran `Map.map (Set.delete i)` and `Map.partition` over every group still
  waiting: n² over a chain of n bindings, which is what `constraint-chain`
  and `derive-types`' derived instances are.
- **`witnessNameOf`** listed every instance made so far each time it named
  one, to find a name not yet taken: n² in a module's instances.
- **`addLocals`** is stock's, unchanged in the fork. It merges a definition's
  arguments into the environment with `Map.mergeA`, and keeps the names the
  arguments do not shadow with `mapMissing (\_ homes -> homes)`, which
  `Data.Map` cannot tell from any other function, so it rebuilds every name in
  scope for every definition.

### SW40.3 · The fixes: D686–D690

**D686 · The encoder's collecting pass reports sets, and a type alone.** A
`Piece` holds a `Set` of strings, of qualified names and of types, joined by
`Set.union`. `withType` reports the type it is handed and not what is inside
it, and `run` closes the set afterwards (`closeTypes`): it runs `typeEnc`
collecting on each type once, which reports that type's children, strings and
names, and walks a child only the first time it is seen. Every table was
already built from a set, so the tables, and the bytes, are the same; the
stage files of all nine probes, built before and after, are byte for byte
the same, and `core-golden` and `wire` hold them.

**D687 · `Core.Order`'s Kahn loop counts.** Each group waits on a count of
the groups it depends on, and an emitted group counts down its dependents'.
The ready set is the same at every step, so the order is C14's as before.

**D688 · `witnessNameOf` takes the set of names already taken**, which the
three folds that name instances (`Canonicalize.Instance.canonicalizeInto`, the
`@derive` fold in `Canonicalize.Module`, and `Canonicalize.Implicit.add`)
keep beside their instances. Each starts it from the instances it is given.

**D689 · `addLocals` keeps the names it does not shadow with
`Map.preserveMissing`**, which `Data.Map` keeps a subtree at a time. The
answer is the same map. Stock has the same line, and the same fix measured on
stock 0.6.6 is §SW40.5's.

**D690 · The encoder keeps types in order of height, then of the type.**
With D686–D689 in, `type-depth` and the two deep `nesting` series still spent
83% of the profile in the derived `Ord` on Core types, all of it in the
encoder's sets and table. Two types of one module are most often one and a
type a level shorter that agree all the way down to where it ends,
`Maybe (Maybe Int)` and `Maybe Int`, and the derived order walks that whole
prefix: n per comparison in a type n deep. The sets and the table hold
`Tall`, a type and its height, so those differ at the first field. Types of
different heights are never equal, and `buildTypes` orders the table by its
own key, so the bytes are the same; the six probes it moves, built with and
without it, are byte for byte the same. `type-depth` 1,024 takes 1.56 s where
D686 left it at 4.60 s, `nesting` `record` 1.34 s where 2.91 and `array`
0.64 s where 1.44; `records` `update`, whose types are equal and not
merely alike, does not move.

### SW40.4 · Measured

`-O2`, the binary alone, on an idle machine, with a 120 s limit and a 6 GB
cap: "before" is `db550b9e`, "after" is the same with D686–D690. Stock is
`gren make` on the same program, the node CLI included, so its rows carry
about 0.2 s that the fork's do not.

| probe | size | before | after | stock |
|---|---|---|---|---|
| fixed cost (`nesting` `parens` 16) | | 0.62 s | 0.30 s | 0.22 s |
| `records` `update` | 1,000 | 5.97 s, 1.67 GB | 0.92 s, 498 MB | 0.24 s |
| `records` `update` | 4,000 | cap | 9.12 s, 5.76 GB | 0.35 s |
| `type-depth` | 256 | 6.57 s | 0.38 s | 0.22 s |
| `type-depth` | 1,024 | timeout | 1.58 s | 0.22 s |
| `type-depth` | 4,096 | cap | 23.6 s, 3.88 GB | 0.30 s |
| `nesting` `array` | 1,024 | 70.8 s | 0.61 s | 0.25 s |
| `nesting` `array` | 4,096 | cap | 6.07 s, 1.27 GB | 0.26 s |
| `nesting` `record` | 1,024 | timeout | 1.16 s | 0.24 s |
| `if-chain` | 4,000 | 19.5 s | 0.48 s | 0.29 s |
| `if-chain` | 16,000 | timeout | 1.09 s | 0.45 s |
| `operators` `plus` | 16,000 | 90.3 s | 0.66 s | 0.37 s |
| `operators` `plus` | 64,000 | timeout | 1.98 s | 0.83 s |
| `long-lines` `sum` | 16,000 | 89.9 s | 0.67 s | 0.35 s |
| `module-mesh` | 256 | 4.30 s | 1.32 s | 0.58 s |
| `module-mesh` | 1,024 | timeout | 15.0 s | 4.75 s |
| `derive-types` | 4,000 | 23.7 s | 4.93 s | |
| `derive-types` | 16,000 | timeout | 19.9 s | |
| `constraint-chain` | 16,000 | 15.8 s | 2.09 s | |
| `constraint-chain` | 64,000 | timeout | 8.10 s | |
| `declarations` `independent` | 64,000 | 68.6 s | 3.37 s | 78.6 s |
| `exposing` | 64,000 | 86.3 s | 3.43 s | 69.2 s |
| `let` `wide` | 64,000 | timeout | 4.50 s | 51.3 s |

`if-chain`, `operators`, `long-lines`, `derive-types`, `constraint-chain`,
`declarations`, `exposing` and `let` are linear now, and the last three are
faster than stock, which is §SW40.5's. `module-mesh`'s source grows as n², and
from 256 modules to 1,024, 16 times the source, the fork's time grows 11
times and stock's 8; what it spends beyond stock is a constant for each
import, the union of each import's closure of instances (D122) and the
interface's own, 15% between them at 512. `records`, `type-depth` and the deep
`nesting` series still grow as the square of their size, in time and memory:
§SW40.6.

The fixed cost halves, 0.62 s to 0.30, because a first build encodes every
dependency's modules too, through the same encoder.

### SW40.5 · Stock Gren

`addLocals` is stock's (D689), and it is what makes stock's `declarations`,
`exposing` and `let` rows quadratic, which §SW30.3's report had left
unlocated. The 0.6.6 tag built with the one word changed, run through stock's
own `gren` with `GREN_BIN`, checks 64,000 declarations in 1.2 s where the
released 0.6.6 takes 72.1 s, 64,000 one-argument functions in 2.7 s where 80.1,
and a `let` of 64,000 in 1.5 s where 51.4. That is
`docs/upstream/compiler-addlocals-rebuilds-the-environment.md`, with its
reproduction, `gren-bug-reports/2026-10-12-addlocals-quadratic`, not filed.
`compiler-compile-time-quadratic.md` keeps the `when` shapes, whose cause is
still not located, and drops the two this one explains; its reproduction
drops them too. The tracker has nothing for the symptom ("slow compile",
"compile time", "quadratic", "performance large", `addLocals`).

The encoder, `Core.Order`, `witnessNameOf` and node types are the fork's, and
stock has nothing like them.

### SW40.6 · What is left

- **Every node's type is a copy of its own.** `records` `update` at 4,000
  fields takes 9.12 s and 5.76 GB, `type-depth` at 4,096 23.6 s and 3.88 GB,
  and `nesting` `record` reaches the cap at 4,096. A type of size s at n
  nodes is n·s everywhere it is held: `Type.toNodeTypes` builds a `Can.Type`
  for each node by walking its variable, the lowering a Core type from each,
  and the encoder hashes each occurrence back into its table. The profile of
  `records` `update` at 4,000 after D686 has the derived `Ord` on Core types at
  39% (equal types, which D690 does not shorten), the lowering of types at 13%
  and `toNodeTypes` about 20%, and a residency of 2.9 GB. What would make it
  linear is to share them: a node type built once for each union-find
  variable, a Core type once for each node type, and the encoder keyed on
  that sharing. That is `m1a-node-types.md`'s representation, not a loop, and
  is registered as a design question. Leaning: intern Core types into a
  table at the lowering, which the wire format already has (D94), and carry
  indices.
- **The dev binary is `-O0`**, 5 to 7 times the `-O2` one throughout
  (§SW40.1), 1.8 s of every build's fixed cost. Whether `devbox run build`, or
  what the gates and a user run, should build at `-O2` is Gilbert's to
  decide; the cost is the build's time.
- **Item 6**, the Core passes on branches and chains, and **item 13**, the
  rebuild that imports 1,024 modules, are not touched here. The profiled build
  is in place for them.
- **Stock's `when`** is still quadratic and unlocated
  (`compiler-compile-time-quadratic.md`).

### SW40.7 · The gates

All eleven a non-syntax change needs pass, over D686–D689 (5,758 s) and again
over D690 with the fork rebuilt (5,788 s), with nothing moved: `core-golden`
checks 181 items with no Core changed, `fmt` changes no Core, `cache` 181 and
`wire` decode and re-encode every module, and `run`'s 2,981 case-runs have the
45 diverges of §SW39. In the second run `beam` failed the one row §SW39 saw
fail under the same load, "a source sent to a process on this node, which
drops it, is freed" counting two where it wants one; nothing here touches the
BEAM runtime, and run alone all its rows hold. `suites` passes 31 of 31.
`fmt-fuzz` did not run: the syntax Geng takes is unchanged.
`scripts/upstream-drift.sh` lists nothing undecided.

## SW41 · Item 6: a `when` in the passes and the front end, and `-O2`, 2026-10-12

§SW40.6 left two decisions with Gilbert and §SW30.2's item 6, the Core passes
super-linear on branches and chains, not touched. Gilbert took both leanings
on 2026-10-12, D691 and D692, and set the order for the work that keeps Geng
programs linear (§SW41.7), item 6 first. This section is item 6 and the
fixes it led to, D693–D695, which reach past the passes into the front end
and into stock Gren.

### SW41.1 · Two decisions: D691, D692

**D691 · `devbox run build` builds the backend `-O2`, as a release is built,
and `devbox run build-dev` builds the `-O0` one.** `build_bin.sh` is
`cabal build` without `-f dev`, so the cabal file's own `-O2 -Wall -Werror`.
The gates and a user's `geng make` run it. §SW40.1 measured the `-O0` binary
at 5 to 7 times the `-O2` one.

The non-dev build had not compiled since §I20's flag day (`940411b8`):
`Core.Wire.Encode`'s `legacyMin`, `legacyMax` and `legacyProblem` lost their
last use there, and `-f dev` drops `-Werror`. They are deleted, and three
shadowed names in `Canonicalize.Module` and `Core.Lower.Expression` are
renamed. Those were the build's only warnings. A clean build of the package
is 89 s at `-O2` and 33 s at `-O0`. A one-line change to `Core.Pass.Case`
rebuilds in 3.4 s against 2.8.

The eleven gates on the `-O2` binary take 2,778 s together, where §SW40.7's
run on the `-O0` one took 5,788 s. `suites` alone is 67 s where it was 104.

**D692 · Core types are interned into a table at the lowering and carried as
indices.** That is §SW40.6's leaning for the per-node type copies, the wire
format's table (D94) moved forward. Not built; it starts as a design section.

### SW41.2 · What was left of item 6

§SW30.2's rows for item 6 were taken on the `-O0` binary, before §SW40. On
the profiled `-O2` build of `e54a68b9`, the passes stage (`GENG_STAGE_READ`
of the front's Core, `GENG_STAGE_WRITE=passed:`) is linear on `if-chain`,
`operators` `plus`, `long-lines` `sum`, `constraint-chain` and
`derive-types`: the passes stage decodes and encodes Core too, through
D686's encoder. What grew was `when`:

| probe | size | front | passes |
|---|---|---|---|
| `when` `int` | 1,000 | 1.65 s | 1.74 s |
| `when` `int` | 4,000 | 0.94 s | 10.2 s |
| `when` `nested` | 1,000 | 1.01 s | 5.16 s |
| `when` `nested` | 2,000 | 1.65 s | 17.3 s |

and, once the passes were fixed, the front end on `when` at 16,000 and past,
and on `custom-type`.

### SW41.3 · Where the time went

The passes, `when` `int` at 4,000: 84% of the time in `Core.Pass.Case`, the
decision trees (`docs/core.md` C4):

- **`pickPath` weighs one path for each branch that tests one**, so for a
  `when` of n branches the same `Root` n times, and each weight walks every
  branch: `smallDefaults` filters them, and `smallBranchingFactor` calls
  `gatherEdges`, whose `testsAtPath` inserts every test into a `Set`. That is
  the `Set` insert at 44% of the time and 60% of the allocation.
- **`gatherEdges` filters every branch for every test** with
  `toRelevantBranch`: 23%.
- **`toCore`'s leaf reads its branch with `allAlts !! goal`.** With the first
  two fixed, it was 77% of `when` `nested` at 16,000 and 92% of `when` `int`
  at 64,000.

The front end, `when` `nested` at 4,000: 64% in `Nitpick.PatternMatches`,
which is stock's. The redundancy check asks `isUseful` for each branch
against every branch before it. With that fixed, `custom-type` at 32,000 put
46% in `isExhaustive`, which specializes the whole matrix once for each
constructor of a `when` that names them all, and 10.5% in
`Canonicalize.Derive.branch`, whose list of the constructors before this one
walked all n before testing whether the type is ordered by index (D650) at
all.

### SW41.4 · The fixes: D693–D695

**D693 · The Case pass sorts the branches once.** `relevantBranches` splits
them by what each tests at the path, in one pass: a branch that tests it
goes to its test's edge alone, one that does not goes to every edge, merged
back in the branches' order. `pickPath` weighs each path once, at its first
appearance; `bests` answers ties in the order given, and the first copy of a
path is where it first stood, so the choice is the same. The leaf reads its
branch from a `Map`. The passed Core is byte for byte the same on every
probe built before and after, and `core-golden` holds it.

**D694 · The pattern checks walk the matrix once.** `usefulRows` finds every
useful row in one walk, the way rustc's usefulness check does: the first
column's rows are split by constructor, literal or array length, a row that
tests nothing going to every group, and the first row left when the columns
run out is the one some value reaches first. Values a column names no test
for reach only the rows that test nothing, the default group, which a union
whose every constructor is named has none of. A row no value reaches first is
redundant, and the first such is the one the old check reported, at the same
index. Only the constructors the rows name are visited, not the type's.
`isExhaustive` splits the rows by constructor once, and checks the rest of
the row before listing the constructors no row names, which cost n for a
`when` of two branches over a type of n.

`tests/Nitpick/PatternUsefulnessSpec.hs` holds `checkPatterns` to brute force
on 4,000 random `when`s over `Bool`, `Maybe`, `Int` literals, arrays and
records of them: every value of the type is enumerated, one for each class
the patterns can tell apart, and a branch is redundant when every value it
matches matches a branch before it. It fails with either of two bugs planted
in `usefulRows`, the literal default group dropped or the merge's order
reversed. `cabal test -f dev` is 423 examples, 0 failures.

**D695 · `Derive.branch` tests whether it lists the earlier constructors
before it walks them.** An indexed type, or `eq`, never lists them.

### SW41.5 · Measured

`-O2`, the binary alone, on an idle machine, 120 s limit, 6 GB cap: "before"
is `e54a68b9`, "after" is the same with D691–D695.

| probe | size | front, before | front, after | passes, before | passes, after |
|---|---|---|---|---|---|
| `when` `int` | 4,000 | 0.72 s | 0.63 s | 4.36 s | 0.57 s |
| `when` `int` | 16,000 | 1.51 s | 0.51 s | 105.2 s | 0.68 s |
| `when` `int` | 64,000 | 25.2 s | 1.17 s | timeout | 1.20 s |
| `when` `string` | 16,000 | 1.77 s | 0.51 s | timeout | 0.72 s |
| `when` `string` | 64,000 | 39.9 s | 1.31 s | timeout | 1.39 s |
| `when` `nested` | 1,000 | 0.45 s | 0.34 s | 2.10 s | 0.56 s |
| `when` `nested` | 4,000 | 1.92 s | 0.49 s | 26.8 s | 0.64 s |
| `when` `nested` | 16,000 | 66.1 s | 1.24 s | timeout | 1.06 s |
| `when` `nested` | 64,000 | timeout | 4.32 s, 1.1 GB | timeout | 2.84 s |
| `custom-type` | 16,000 | 7.87 s | 4.29 s | timeout | 3.54 s |
| `custom-type` | 64,000 | timeout | 16.7 s, 3.4 GB | timeout | 13.7 s, 2.3 GB |

Every row is linear now. Where both binaries finished a stage its output is
the same byte for byte: the front stage of every row "before" finished, and
the passes of `int` at 4,000 and 16,000 and `nested` at 4,000.

### SW41.6 · Stock Gren

Stock's `Optimize.DecisionTree` has the Case pass's first two: the same
`edgesFor` filter for each test and the same `pickPath` over every branch's
copy of the path. Its
`Nitpick.PatternMatches` is the fork's as it was. So
`compiler-compile-time-quadratic.md`'s `when` shapes, left unlocated by
§SW40.5, are these three. The 0.6.6 tag with the decision tree and the
pattern checks fixed as here, through stock's `gren` with `GREN_BIN`,
checks a `when` of 16,000 `Int` branches in 0.4 s where the release takes
119.3, a `when` over 16,000 variants in 0.5 s where 182.2, and 64,000 of
each in 0.9 s and 1.4 s. Each alone, at 16,000: the decision tree fix takes
them to 1.36 s and 2.53 s, the redundancy fix alone to 113.9 s and 188.9 s;
with the tree fixed the pattern checks are still n², 25.0 s and 92.5 s at
64,000. The JavaScript stock writes for both shapes at 1,000 is byte for byte
the release's, and stock's test suite passes with the brute-force spec
added, 53 examples. The report is rewritten with the cause and the fix, and
its reproduction carries the patch (`fix.patch`); not filed. The tracker has
nothing for it ("DecisionTree", "exhaustive slow", "pattern match slow",
"many branches", "large case").

### SW41.7 · Keeping programs linear: the order

Gilbert asked what would stop Geng programs being super-linear so easily.
Most of what §SW33–§SW40 fixed in Geng code was one shape, an `Array` grown
in a loop, and the rest was in the Haskell compiler, which scaling tests
would have caught and no language change would have. The order he set,
registered as one entry:

1. Item 6: this section.
2. The survey for D656's pass, an `Array` a loop only appends to rewritten to
   an `Array.Builder`, with D655's native spare capacity.
3. A scaling gate counted in work rather than time: each probe and ported
   suite at n and 4n, the native runtime's bytes allocated and copied, failing
   when the ratio is well past 4.
4. A `let` binding that one branch reads moved into that branch, which
   purity allows but for where a crash happens, and a warning where an
   `Array` accumulator grows in a loop the pass did not rewrite.
5. An audit of `core` for operations dearer than they look, each function's
   cost written in its documentation, and a scaling assertion for users in
   `gren-unit-node`.

### SW41.8 · What is left

- **Memory, from the per-node types.** `custom-type` at 64,000 is linear now
  and takes 3.5 GB in the front end and 2.4 GB in the passes; `derive-types`
  at 16,000 2.6 GB. That is §SW40.6's copies, and D692.
- **Item 13**, the rebuild that imports 1,024 modules, is next of §SW30.2's.
- One intermediate binary, with D694's `isExhaustive` but before D695, timed
  `custom-type` at 64,000 at 230 s and once past 300, where the binary before
  it took 85 s; at 32,000 the two agree (16.6 to 24.0 s). Not explained; the
  final binary takes 17.3 s.

### SW41.9 · The gates

All eleven a non-syntax change needs pass on the `-O2` binary, in 2,778 s,
with nothing moved: `core-golden` checks 181 items with no Core changed,
`fmt` changes no Core, `cache` 181, `wire` decodes and re-encodes every
module, `run`'s 2,981 case-runs have §SW39's 45 diverges, `suites` 31 of 31,
`embed` 128 pass and 7 skip, and `beam`'s every row holds. `fmt-fuzz` did not
run: the syntax Geng takes is unchanged. `scripts/upstream-drift.sh` lists
nothing undecided.


## SW42 · compiler-common's parser fixes: the upstream drift, 2026-10-16

`scripts/upstream-drift.sh` lists six `compiler-common` commits nobody has
decided on, all to the parser, of 2026-10-09 to 10-15. Each fixes an issue
filed upstream, five of them Gilbert's. Each touches files the fork has
rewritten, so each was read against the fork's code, and each issue's
reproduction and each commit's new tests were run on the fork's parser in a
scratch copy of its suite, 13 failing of 27. Every disagreement was put to
stock `gren` 0.6.6 and `geng make`, which agree on all of them.

**What the fork had.** `d8dedc6` (#31, `Just y as whole` in a branch) and the
`as_` half of `8548e21` (#30) were in the fork already, `withAlias` and
`Variable.keyword "as"`, each with a test. `37df278`'s half that accepts an
argument at its function's column (#14) is D352 (`m1b-test.md` §TS8.4).

**What it did not, and what `geng fmt` did with it.** Measured with the
binary before this change:

| source | `geng make` | the fork's parser, and `geng fmt` |
|---|---|---|
| `10 -` ⏎ `␣␣␣␣␣␣␣␣3` (#35) | compiles, 7 | `10 (-3)`; **`geng fmt` writes `10 -3`**, which is TOO MANY ARGS |
| `type Person = Person String Int` (#32) | TOO MANY PARAMETERS | parses; left as it is |
| a let's body left of its name | UNFINISHED DEFINITION | parses; indented to make it compile |
| a branch's body at the branches' column | UNFINISHED WHEN | parses; indented |
| `f x as y =` | RESERVED WORD | parses; written `f (x as y) =`, which compiles |
| a let's end (#13) | — | the position after the space past its body |

The first is the one a user meets: `geng fmt` turned a module that compiles
into one that does not. `fmt.py`'s fixtures had no `-` ending a row, and
gren-format-lib's fuzzers had labelled 38 findings `[known:
compiler-common#35]` (`m1a-fmt.md` §F19) and left them.

**D738 (2026-10-16): the five are carried, and two past upstream.** In
`compiler-common`'s parser:

- `c0dc2ea`: a `-` with its term tight against it is a negation only on the
  same row. `geng fmt` now writes the example as `10` ⏎ `- 3`.
- `0b478c7`: a let ends at its body's end.
- `e149122`: a variant's argument is one `Type.term`, which keeps a
  parenthesized argument as its `TParens` where upstream's drops the
  parentheses. **Past upstream**, `typeArgsParser` reads each argument as a
  term too, as `chompArgs` in the Haskell `Parse/Type.hs` does: read as a whole
  type, `Dict String Int -> Int` was `Dict (String (Int -> Int))`, an annotation
  with no arrow at its top, and `Maybe Maybe Int` was `Maybe (Maybe Int)`.
  Upstream's commit fixed the variant and left the cause, so it is reported
  (`docs/upstream/compiler-common-type-arguments-are-whole-types.md`).
- `37df278`'s refusals: a definition's body begins to the right of the
  definition's name, and a branch's body to the right of the branches'
  column. Upstream checks a definition's body against the start of its row,
  which lets `let a =` ⏎ `1` put the `1` at or left of the `a`, and does not
  check a destructuring's body; the fork checks against the name's column and
  the pattern's, a new `rightOf`, and `gren make` refuses all four. Its
  argument rule is not taken: it scopes a body to its own column, and refuses
  an argument on a later row left of its function and right of the
  definition, at the top level, in a let and in a branch, all of which `gren
  make` compiles and the fork's D352 parser reads. Both halves are reported
  (`docs/upstream/compiler-common-indentation-fix-incomplete.md`).
- `8548e21`'s other half: a function's arguments, a lambda's first among
  them, take no unparenthesized `as`, `Pattern.parserNoAlias`, now exposed.

The suite gains 17 tests, upstream's for each commit and the cases past
it, and passes 469 where `suites.py` held 452. Upstream's `main` at `d8dedc6`,
built with stock `gren`, fails 10 of the 26 probes the reports came from; it
refused the three argument layouts before `37df278` too, so that is #14
unfinished, not a regression.

**Seven fixtures held invalid programs.** `gren-format-lib`'s
`TrickyComments`, `UnionLayoutByAuthor`, `TypeUnion`, `MultilineBlockComments`,
`PageWidth`, `TypeComments` and `UnionVariantTrailingComment` each had a variant
of two or more arguments, which no Gren has taken since 24w and which only
parsed through #32. Each now has one parenthesized argument, `Rectangle (Pair
Float Float)`, and a comment that sat between two arguments sits between the
same two inside the parentheses, so what each fixture was written for is still
there. `fmt.py` holds all 384 pairs, and the library's 391 tests pass. Its
`knownLimitations.md` says the #35 and #32 sections no longer hold on the `geng`
branch. The library's `main` has the same fixtures; it is built on
`compiler-common` 3.0.0, and Gilbert takes it up when upstream releases the
fixes.

**D739 (2026-10-16): `type-depth`'s formatter steps are an expected flag.**
Beside the other gates `scaling` flagged `source/type-depth` `fmt-native`
instructions at 6.13 and 6.79 against 6, where it stepped 6.75 and 5.47
before (§SG11.7's table). The parser is not slower. The driver built on
`compiler-common` with and without D738 (stashed and built again, the
build's key taking each package's head and dirty state), on the gate's
inputs:

| size | 64 | 256 | 1,024 | 4,096 |
|---|---|---|---|---|
| instructions, before D738 | 40.9 M | 253.7 M | 1,369.0 M | 13,544 M |
| instructions, D738 | 37.8 M | 212.2 M | 1,510.8 M | 12,958 M |
| minors, before / D738 | 4 / 4 | 18 / 17 | 82 / 81 | 453 / 436 |
| bytes allocated, before / D738 | 19.98 / 19.50 MB | 76.8 / 75.0 MB | 340.9 / 333.7 MB | 1,987 / 1,958 MB |
| instructions with a 4 GB nursery, before / D738 | 26.2 / 25.5 M | 100.8 / 98.5 M | 496.3 / 487.0 M | 5,106 / 4,646 M |

D738 allocates 2% less, pins less and runs fewer minors at every size, and with
no minor it is 2–3% cheaper at every size, stepping 4.40 and 5.12. At 1,024
alone it takes 10% more instructions with one minor fewer: the minors fall at
other depths of the formatter's recursion, and each walks every pinned frame
under it. That is the saw §SG11.7 registered, which "a later change could still
line up two peaks" foresaw. The row is on `expected.tsv`, citing D739, rather
than the series moved to sizes that step past it; it comes off when the
registered fix, a minor that skips pinned objects with no young pointer, lands
and the gate says the flag is gone.

**The gates.** All thirteen beside each other, `fmt-fuzz` with them since
the syntax Geng takes narrows: eleven pass in 3,465 s, `run`'s 3,264
case-runs with 47 recorded diverges, `suites` 31 of 31 with
`compiler-common` at 469, `core-golden`'s 182 items unmoved, `fmt` changing
no Core, `embed` 129 pass and 7 skip, `native` 11 programs, and `beam`,
`cache`, `wire`, `proto` and `resolve`. `scaling` failed on D739's series and
on `type-depth`'s `passes` at 1,024, a timeout under load, as at §SG11.7; alone,
with D739's row, the probe passes and raises 13 expected flags. `fmt-fuzz`
failed on one finding of `fuzz-idempotency`'s, and the formatter built on
`compiler-common` without D738 makes the same: a multi-line block comment
spliced after `@extern(` in `ExternDeclaration.dirty.geng` is written on the
row before the attribute, `{- ¤` ⏎ `second row -} @extern(js, …)`, which does
not parse, since a declaration starts at column 1. The gate last passed on
2026-10-11 (`0f6a4635`), before D685 made that rule (§SW39), which is the
likely cause; it is registered and not fixed here. Its other three fuzzers
pass.

## SW43 · The formatter's two registered findings, 2026-10-16

Gilbert: "Fix the two formatter findings", the two §SW42 and §SG11.1 left in
the register: `fmt-fuzz`'s comment written before `@extern(`, and
`exprAlwaysBreaks`'s d² on nesting.

**The comment before `@extern(`.** `./repro.py ExternDeclaration.dirty.geng
multi 143` splices a block comment of two rows after `@extern(`, before the
language. A comment of one row, of either kind, is placed `LeadsLine` and
rendered on its own row above the attribute, as `AttributeComments` has it.
The comment of two rows was placed `LeadsInline`, the role of a comment glued
to the front of a declaration's first token, and written `{- ¤` ⏎ `second row
-} @extern(js, …)`. `MakeLogical.processExternDecl` put each row's leaf at
`{ row = impl.language.start.row, col = 1 }`, the language's row, since
`ExternImpl` held no position for its `@`. The comment ended on that row, so
`tryLeadingGluedAttach` read it as glued in front of the declaration's first
token. The leaf was always there; since D685 a declaration starts at column 1
(§SW39), so the glued output no longer parses, which is why the gate last
passed on 2026-10-11.

**D740 (2026-10-16): an `@extern` row carries where its `@` is.** In
`compiler-common`, `ExternImpl` has `at : Position`, the `@`'s, which both
places that read an `@extern` or `@externPure` row set from the column before
the attribute's name. `processExternDecl` puts each row's leaf there, and
`gren-format`'s `ShiftPositions` and the library's AST dump carry the field.
The first row's `@` is the declaration's start, as `@prim` and `@derive` use;
a later row's is known only to the parser. `ExternImpl` is Geng's syntax, not
upstream's, so nothing is reported. The `AttributeComments` fixture gains a
comment of two rows inside `@prim(`, inside a first `@extern(` and before a
second row's language. With the leaf put back at the language's row the
fixture fails as the finding did, `two rows -} @extern(js, "C", "multi")`.

**`exprAlwaysBreaks`.** It says whether an expression breaks whatever rows
its author wrote: an `if`, `when` or `let` anywhere under parentheses,
annotations, negations, operators, calls, accesses, lambdas, arrays, records
and updates. An array, a record and an update ask it of their items, a
parenthesis and an annotation of their content, a lambda of its body and a
record field of its lambda's body, each by walking the whole subtree, so it
ran again at every level of a nesting. The native driver on the `nesting`
probe, through the scaling gate's `count`, before and after, instructions in
millions:

| series | 1,024 before | 4,096 before | step | 1,024 after | 4,096 after | step |
|---|---|---|---|---|---|---|
| `array` | 516.7 | 3,939.6 | 7.62 | 547.3 | 2,632.7 | 4.81 |
| `record` | 1,369.1 | 12,281.1 | 8.97 | 1,247.8 | 9,879.8 | 7.92 |
| `parens` | 313.2 | 2,225.8 | 7.11 | 266.8 | 1,651.2 | 6.19 |
| `array`, 4 GB nursery | 233.4 | 1,877.5 | 8.05 | 154.4 | 605.3 | 3.92 |
| `record`, 4 GB nursery | 442.7 | 3,119.2 | 7.05 | 357.6 | 1,775.3 | 4.96 |
| `parens`, 4 GB nursery | 141.1 | 960.5 | 6.81 | 118.0 | 461.9 | 3.91 |

**D741 (2026-10-16): the insertion answers whether an expression always
breaks.** `InsertExpressions.insertExpressionWith` answers an expression's
nodes with `breaks`, its `exprAlwaysBreaks`, each construct's from its
children's: false at a leaf, true at an `if`, `when` and `let`, and otherwise
whether any child's is. Each case already inserted the children the walk
visited, so `breaks` costs nothing more. The binop chain and the pipeline
flatten the same tree the walk descended, so their operands' bits cover
it. A lambda's body is inserted before its shape is chosen, which needs the
bit. `insertExpression` keeps its type for its 26 callers. `exprAlwaysBreaks`
stays as the definition, and an update's base is the one thing it is still
asked of: the base is a name or an access `simpleExprText` writes as one
token, inserted as no expression, and each base is walked once.
`itemsAlwaysBreak` and `fieldValuesAlwaysBreak` are gone. The library's 391
tests pass, and the output is unchanged for every fixture.

With no minor collection, `array` and `parens` now step ×3.9, which is
linear. With the default nursery `parens` still steps 6.19 and `array` 4.81:
that is §SG11.7's saw, the minors falling at other depths of the recursion and
each walking every pinned frame under it, registered. `record` steps ×4.96
even with no minor. A profile at 4,096 puts a fifth of its samples in
`insertAccess`, which maps `.a` onto the base's last leaf at every link of the
probe's `x.a.a.…`, so the chain's text is copied once for each link, d² in
characters. Collecting the chain and writing it once would change the `Glue`
nesting a bracketed base gets, which comment placement reads, so it is
registered, not fixed.

**D742 (2026-10-16): D739's row is off `expected.tsv`.** Beside the other
gates, `scaling` no longer raised D739's flag on `source/type-depth`'s
`fmt-native` instructions. The probe's value nests as its type does, `Just (Just
(…))`, a parenthesis at every level, so D741 took the same walk out from
under it. The native driver on the gate's
inputs, instructions in millions, against §SW42's D738 row:

| size | 64 | 256 | 1,024 | 4,096 |
|---|---|---|---|---|
| D738 | 37.8 | 212.2 | 1,510.8 | 12,958 |
| D741 | 38.2 | 227.0 | 1,237.5 | 9,885 |
| D738, 4 GB nursery | 25.5 | 98.5 | 487.0 | 4,646 |
| D741, 4 GB nursery | 25.1 | 90.1 | 350.5 | 1,790 |

With no minor it now steps 3.59, 3.89 and 5.11, and with the default nursery
5.94 and 5.45 over the gate's sizes. The saw is still there, so a later
change can line up two peaks again; the registered fix is still what ends it.

**The output is unchanged.** `gen-random.py --diff-against`, the library's
differential oracle, formatted seeds 1–20,000 with the CLI and with one
built from the same trees but with `InsertExpressions` as it was before D741:
every module came out byte for byte the same. The run's 15 other findings are
all `break-ignored`, and both binaries format each one's two inputs the same;
the same seeds gave 18 on 2026-10-11.

**The gates.** All thirteen beside each other, `fmt-fuzz` among them for D740:
twelve pass in 3,427 s, `fmt-fuzz`'s four fuzzers with them, `run`'s 3,264
case-runs with 47 recorded diverges, `suites` 31 of 31, `core-golden`'s 182
items unmoved, `fmt` changing no Core, `embed` 129 pass and 7 skip, `native`
11 programs, and `beam`, `cache`, `wire`, `proto` and `resolve`. `scaling`
failed on D739's flag not raised, D742 above, and on `type-depth`'s `passes`
at 1,024, the timeout under load of §SG11.7 and §SW42. Alone, with D739's row
gone, it passes: 937 series, 1,379 counts judged, its 12 expected flags, in
434 s.

**Upstream drift.** `compiler-common`'s `fbb5972`, "Use Array.Builder in
loops", landed upstream the same day: the parser's loops accumulate into an
`Array.Builder` instead of an `Array`. It is not taken. It is a speed change
with no measurement behind it, in five files the fork has rewritten, so a
hand port; Geng's `Builder` is D240's transient and would take it, but no
probe of the sweep points at the parser's loops. It is in
`upstream-seen.tsv` saying so.

## SW44 · D692's design: a type built once, compared once, 2026-10-16

Gilbert: "Do it", of D692 (§SW41.1): Core types interned into a table at the
lowering and carried as indices, which starts as a design section. This is
that section. It measures where the copies cost now, after §SW40's encoder
fixes and §SW41, and proposes how to share them. Nothing is built.

### SW44.1 · Where it costs now

The fork's `-O2` binary, `geng make` staged as the scaling gate stages it
(`front` writes the front end's Core, `passes` reads it and writes the
passed Core), on an otherwise idle machine. Seconds, bytes allocated and
the largest residency, from `GHCRTS=-t`:

| probe | size | `front` | `passes` |
|---|---|---|---|
| `type-depth` | 256 | 0.65 s | 1.65 s, 3.0 GB |
| `type-depth` | 1,024 | 1.86 s, 2.3 GB, 158 MB | 60.4 s, 34.5 GB, 188 MB |
| `type-depth` | 4,096 | 25.4 s, 23.4 GB, 2.0 GB | (not run) |
| `records` `update` | 1,000 | 1.20 s, 1.7 GB, 141 MB | 1.00 s |
| `records` `update` | 4,000 | 10.5 s, 10.7 GB, 2.8 GB | 2.10 s |
| `records` `update` | 16,000 | past the 12 GB cap | |
| `nesting` `record` | 1,024 | 1.38 s, 1.9 GB, 165 MB | 1.04 s |
| `nesting` `record` | 4,096 | 19.6 s, 16.0 GB, 2.7 GB | 3.18 s |

Stock takes 0.30 s on `type-depth` at 4,096 and 0.35 s on `records`
`update` at 4,000 (§SW40.6). The front end costs n·s, and so do
`type-depth`'s passes, about ×17.6 in bytes for ×4 in depth.

Profiled as §SW40.1 did (`-O2`, late cost centres, built outside the
checkout), with one profile kept per run of the binary:

- **`records` `update` at 2,000, `front`:** the derived `Ord` on Core types
  26.4% and `typeHeight` 7.9%, the encoder's type set comparing and
  measuring equal types at every occurrence; `toNodeTypes` about 17%
  (`variableToCanType`, `varNames`, `UF.get`); the lowering of types about
  11%. Three-fifths of the run's 4.75 s is collection, since 0.9 GB is
  live.
- **`type-depth` at 512, `passes`:** `Specialize`'s `Ord Wit` 73.1%, and the
  derived `Ord` on qualified names and types under it another 7.7%. The
  probe's `x == x` asks for the derived `Eq` of `Maybe` 512 deep, so
  `Specialize` makes a copy for each depth, keyed by a witness tree as deep
  as the type, and every lookup in its maps compares two such trees.

So the copies cost in four places: `toNodeTypes` builds a `Can.Type` for
each node by walking its variable; `Core.Lower.Type` lowers each one; the
encoder measures and compares each occurrence; and `Specialize` compares
witnesses, which are types under another name. The last is not a node type
at all, and D692 as written would not reach it.

### SW44.2 · What a design has to keep

- **The bytes.** D94's table order is by height and then content, every
  module's Core is pinned by `core-golden`, and `cache` builds every case
  twice and demands the same bytes. A sharing that changes no output is
  checked by three gates as it lands.
- **Determinism under `-N`.** The binary builds modules on several threads.
  Any number handed out in the order types are first met depends on
  scheduling, so it may decide equality and look-ups but never an order that
  reaches output: a `Map` or `Set` iterated into Core, a sort, a copy's name.
- **What reads a type.** Twenty modules match on Core's type constructors:
  the lowering's three, eight passes, the encoder and decoder,
  `Core.Extern`, `Core.Pretty`, the JS generator's three, `builder`'s
  `Generate` and one error report in `Reporting.Error.Canonicalize`. The native and
  BEAM backends are Geng programs that read the wire, where the table
  already exists.

### SW44.3 · Two ways to intern

**A: indices in the AST, as D692 says.** `Expr`'s and `Binder`'s type
becomes a `TypeId` into a table the module carries, and every site that
reads a type looks it up. Every pass that makes a type (`Specialize`'s
`substituteT`, `Mono`, `FoldSpec`, `ArrayTransient`, the inliner) threads the
table to intern what it makes. The ids can be D94's order, so they are
deterministic. It touches every one of the twenty modules at every site,
and a type stops being a value that can be read without its table.

**B: interned in place.** `Core.Type` stays the type every module matches
on, but becomes a node carrying its id and height:

    data Type = Type { _typeId :: !Int, _typeHeight :: !Int, _typeNode :: !TypeNode }
    data TypeNode = TVar_ !Name | TCon_ !QualName ![Type] | ...

`TVar`, `TCon`, `TFun`, `TRecord` and `TForall` become bidirectional pattern
synonyms with a `COMPLETE` pragma: matching reads `_typeNode`, and
building interns the node in one process-wide table keyed on the node with
its children's ids, so two equal types are the same value and building one
costs its arity, not its size. Then:

- `==` is the ids'. `compare` is the derived order it is now, the same
  order in every run, but answering `EQ` at once when two subtrees' ids
  agree. `Show` writes what it writes now.
- The encoder's set and table key on the id, and `typeHeight` is a field;
  D94's sort key is unchanged, so the bytes are.
- The decoder builds through the same constructors, so a type read from a
  stage or the cache is interned once per table entry.
- `toNodeTypes` keeps a result per union-find variable, and the result is
  the lowered Core type: `Core.Lower.Type`'s three rules (n-ary arrows,
  aliases expanded, fields alphabetical) applied once per variable, so the
  lowering's `typeOf` is a look-up. Sharing `Can.Type`s alone would not do,
  since lowering each node's would walk it whole again. It walks variables,
  so its cost is the solver's graph and not the n·s of its copies.
  Collecting the names is already linear: `varNames` marks what it visited.
- `Specialize`'s `Wit` is interned the same way, and its look-up tables key
  on the id; where a set of keys is iterated into output it keeps today's
  order.

The table is never emptied; a build's distinct types are its modules'
types, which is the size of what the wire format writes. It is a
`HashMap` behind an `IORef` updated with `atomicModifyIORef'`, built under
`unsafePerformIO`, the one place in the compiler a pure constructor has an
effect. The `hashable` and `unordered-containers` packages would be new
dependencies of the cabal file, or the table is a `Data.Map` on the
children's ids, a log factor slower.

**The lean is B.** It gives what A gives: each type built once and compared
by id, with the encoder's table falling out of it. Its change is `Core.AST`,
`toNodeTypes` and the lowering's `typeOf`, and the keys of `Specialize` and
the encoder, where A's is every site that reads a type. It
keeps a type readable without a table. What it costs is a global table and
an `unsafePerformIO`, which A does not need, and ids that differ between
runs, which the rule above keeps out of every order. It is D692's interning
at the lowering, with the index carried inside the value rather than beside
it, so it would amend D692 and not reverse it.

### SW44.4 · What it would be measured against

The rows above at the same sizes, before and after, and the scaling gate:
`type-depth`'s `front` and `passes` allocated are on `expected.tsv` as D692's
(§SW40.6). They come off when the gate says the flag is gone. The gates
that hold the bytes, `core-golden`, `cache` and `wire`, are the check that
nothing moved.

### SW44.5 · Questions for Gilbert

1. **B, interned in place, rather than A, indices in the AST?** The lean is
   B, as an amendment to D692.
2. **A global table under `unsafePerformIO`**, never emptied, for the life
   of a `geng make`? The alternative is a table threaded through the
   lowering, the decoder and every pass that makes a type, which is most of
   A's cost again.
3. **`hashable` and `unordered-containers` as new dependencies**, or a
   `Data.Map` on the children's ids at a log factor?
4. **`Specialize`'s witnesses in the same change?** They are where
   `type-depth`'s passes spend 80%, and without them the passes stay n·s
   however the node types are shared.

### SW44.6 · Gilbert's answers: D743–D746

Gilbert, 2026-10-16: "I agree with 1, 2, and 4. I don't know about 3, so
I'll let you decide."

- **D743 · Core types are interned in place.** `Core.Type` carries its id,
  its height and whether it has a variable in it, behind five pattern
  synonyms with the constructors' names; equal types are one value, `==` is
  the ids', and `compare` is the derived order it was. It amends D692: the
  interning is at the lowering, and the index is inside the value.
- **D744 · One table for the life of the process**, under `unsafePerformIO`
  and never emptied, for the types and, the same way, for `Specialize`'s
  witnesses.
- **D745 · The table is a `Data.Map`**, keyed on a node with its children's
  ids, the ids first. `hashable` is already in the build's plan as a
  dependency's dependency, and `unordered-containers` is not, so no new
  dependency. A look-up compares integers before a name. On the deepest
  probes the look-ups are up to a third of what is left (§SW44.7), the log
  factor a hash table would take away; that is where to start if it is
  ever worth a dependency.
- **D746 · `Specialize`'s witnesses are in the same change.** A witness has an
  id the same way, and the sets and maps the pass only asks have their keys
  by ids; the ones whose order names a copy keep the structural order.

### SW44.7 · What was built

The design held, but the first build of it was slower than what it
replaced, and each profile after that found a cost the design had not
counted. In the order they were found:

- **The memo's key.** Kept per union-find class by a `StableName` of the
  class's descriptor, `type-depth`'s front end at 1,024 went from 1.86 s to
  6.21 s, 6.8 s of it collection: the runtime scans its table of stable
  names at every collection, minor ones too, and the memo made one per
  variable. A point now carries a number from an atomic counter, and the
  memo is an `IntMap` on its representative's.
- **The `<<loop>>`.** `atomicModifyIORef'` leaves the update's thunk in the
  reference while it runs, and a node whose children were still thunks
  interned them against it. The key, and every child with it, is forced
  before the table is touched.
- **The records' rows.** `x.f` on an n-field record leaves a row of the other
  n-1 fields, a variable of its own for each access, and a node of type
  `{ row | f : a }` for each. Building a Core type per variable built and
  interned n rows of n-1 fields, which the table keeps. A variable now keeps
  its record's fields as a list beside its Core type, a record on a row
  merges the row's list, and the Core type is a thunk interned only if a node
  has it. The `Can.Type`s are thunks too, since `Type.Resolve` reads only
  the nodes it elaborates.
- **The arrows.** An unannotated definition of n arguments has a variable for
  each suffix of its arrow, and the lowering's `lowerType` built each suffix
  as its own type. Each costs its arity once interned: `arity`
  `unannotated`'s front end stepped ×10 and ×15.7 in bytes above its
  baseline, failing the scaling gate. A function keeps its arguments as a
  list sharing its result's tail, and `lowerType` gathers an arrow chain and
  builds it once.
- **The witness tree.** `Core.Lower.Expression.witness` lowered each
  table's type in the tree, and a witness for `Eq` at a type n deep holds
  one at each depth: 16.8 million `lowerType` calls at 4,096. A tree is
  lowered through `sharedLowering`, which lowers a `Can.Type` it has seen,
  the same heap value, once. Its memo is keyed by stable names, which is
  cheap here: it lives for one tree.
- **`Specialize`.** Ids on witnesses took equal keys to one comparison and
  left unequal ones descending. `demand`'s set of keys seen is asked by
  the witnesses' ids; a site reports its key, and a key's nested keys come
  after it when it is taken, at the chain it came with, so each is taken
  once (a repeat takes them again only once `grows` has stopped one, which
  is polymorphic recursion). `rewrite` looks a copy's name up by ids;
  `witType` keeps its answers per witness id for the run; `substituteT`
  answers a type with no variable, or an empty substitution, at once.

### SW44.8 · What it measures, and the gates

§SW44.1's rows again, on the finished `-O2` binary, alone on the machine:

| probe | size | `front`, before | `front`, D743–D746 | `passes`, before | `passes`, D743–D746 |
|---|---|---|---|---|---|
| `type-depth` | 256 | 0.65 s | 0.53 s | 1.65 s | 1.08 s |
| `type-depth` | 1,024 | 1.86 s, 158 MB | 0.55 s, 38 MB | 60.4 s, 34.5 GB | 9.11 s, 15.5 GB |
| `type-depth` | 4,096 | 25.4 s, 2.0 GB | 0.75 s, 54 MB | (not run) | 169 s, 230 GB |
| `records` `update` | 1,000 | 1.20 s, 141 MB | 0.79 s, 111 MB | 1.00 s | 0.79 s |
| `records` `update` | 4,000 | 10.5 s, 2.8 GB | 5.02 s, 1.28 GB | 2.10 s | 0.91 s |
| `nesting` `record` | 1,024 | 1.38 s, 165 MB | 0.52 s, 37 MB | 1.04 s | 0.79 s |
| `nesting` `record` | 4,096 | 19.6 s, 2.7 GB | 0.65 s, 48 MB | 3.18 s | 0.83 s |
| `arity` `unannotated` | 4,096 | | 0.69 s, 45 MB | | |

The front ends of `type-depth` and `nesting` are linear; `type-depth` at
4,096 takes 0.75 s where stock takes 0.30 s. `records` `update` halves, and what is left is the rows
§SW44.7 found: the solver's, kept alive by the node types, registered.
`type-depth`'s passes are 6.6 times cheaper at 1,024 and still n², in
`Specialize`'s copies (the witness each copy writes out whole, and the
fingerprint that names it), registered; in the last profile, at 1,024,
interning the copies' retyped bodies is a third of the time.

**The scaling gate's rows.** `nesting` `array`'s and `type-depth`'s front-end
rows, D692's, no longer flag and are off `expected.tsv`; `type-depth`'s
passes row stays, its reason now D746's. Ten expected flags.

**The gates.** The compiler's unit tests pass, 423 of them, with
`LowerExpressionSpec`'s environment given its new field. The twelve gates a
non-syntax change needs, beside each other on the final code, all pass in
3,111 s: `core-golden`'s 182 items, `cache`'s 182 built twice to the same
bytes and `wire`'s reports say no Core byte moved; `run`'s 3,264 case-runs
with its 47 recorded diverges, `suites` 31 of 31, `embed` 129 pass and 7
skip, `native` 11 programs, `fmt`, `beam`, `proto`, `resolve`, and
`scaling`, 937 series and its ten expected flags. A run of all twelve on an
earlier build, before the arrows and the witness tree, failed `scaling` on
`arity` `unannotated`, which is how that cost was found.

## SW45 · The two costs §SW44 left: an access's row and a copy's witness, 2026-10-16

Gilbert: "let's continue", of the two items §SW44.8 registered: a record's
access keeps its row alive, and `Specialize` writes each copy's witness out
whole. Both are built here, D747–D749.

### SW45.1 · An access's subject: D747

`x.f` is constrained by checking `x` against `{ ext | f : a }`, and the
subject's node recorded that expected type. The solver turns each mention of
a structure into a variable of its own, so the variable the node recorded was
never unified with anything: it stayed `{ ext | f : a }`, and `ext` became
the other n-1 fields once `x`'s own type was unified with a second copy of
the same structure. A function that reads every field of an n-field record
kept n rows of n-1 fields alive until the lowering, which §SW44.7 made
cheaper to read and could not make cheaper to keep.

- **D747 · An access's subject is checked against a variable of its own.**
  The variable is made the record type first, by a constraint that cannot
  fail (a fresh variable against a structure), and the subject is checked
  against the variable, as `constrainUpdate` already did for an update's
  base. The node records that variable, so it ends as the class the
  subject's type was unified into, the whole record, one type for every
  access to it.

The register said this could show in an error message. It does not, as far
as seven programs can say: a missing field, a field of a non-record, a
field at the wrong type, a nested access, an inferred argument read at two
fields, an access on an `if` whose branches disagree, and an inferred
function that reads a field, called with an `Int`, each compiled by the binary before and
after, print the same bytes. The checked constraint is the one it was,
against a variable whose content is the structure it was checked against
before, so the solver's `Unify.Err` reads the same two types. No corpus case
pins a record-access error, so the gates do not say this.

### SW45.2 · A copy's witness: D748, D749

Three walks of a copy's whole witness were left after D746, each n per copy
on `type-depth`, so n² over its n copies:

- **The body.** `canonical` replaced a copy's witness parameter by the whole
  witness written out, an `EWitApp` for each table down to the leaves, each
  node typed with the parameter's generic type; `retype` substituted and
  interned each node's type, and every site read the chain back into a `Wit`.
  But a witness applied to witnesses is itself a key, which `demand` takes
  through `nested`, and `rewrite` replaces it by its copy's name whole, so
  none of the chain under it ever reached the output.
- **The order.** `demand`'s answer was a `Set` by the structural order, and
  `assign`'s names a `Map` by it, so each insertion and each `nameOf`
  compared witnesses down to where they differ. Nothing reads that order:
  a copy is named by a fingerprint since D456, and placed by its name, since
  `reorder` hands `Core.Order` its module's names sorted.
- **The name.** `keyPrint` fed the whole witness into the FNV stream, every
  table's package, module and name encoded to UTF-8 at every depth.

On a profiled build, at 2,048 with the first two fixed, naming the copies
was 75% of the passes and the structural order the rest of what grew.

- **D748 · A witness applied to witnesses is one node in a copy's body, and
  the top-level keys are held by their witnesses' ids.** `pending` writes it
  as an `EGlobal` whose name carries the witness's id, which no source name
  can be (`$` cannot appear in one); the witness table now answers an id
  with its witness, `witOf` reads the node back, and `rewrite` replaces it
  by its copy's name, or writes it out one level where nothing copied it
  (`grows` gave up). A witness with a built record witness anywhere in it is
  written out as far down as that, as before, since a built witness carries
  the expression it was read from, at its own span, and the table keeps the
  first. The ids differ from run to run and none survives the pass. A
  witness carries its size, so `grows` does not walk it either. `demand`
  returns a map by `keyIds`, and `assign`'s names are keyed the same way;
  local copies keep the structural order, since their names are positions
  in it.
- **D749 · A witness applied to witnesses is fingerprinted as the key it
  is.** In `keyPrint` it is fed as that key's own fingerprint, kept per
  witness id for the run, rather than as every table down to the leaves. A
  key whose witnesses are all tables or built witnesses feeds the bytes it
  fed and keeps its name; a key with a nested witness is renamed. D456's
  property holds, since the name is still a function of the key alone, so
  the same instantiation has the same name in every build; it is a
  different name from the one before this build, which no user has.

The first build of D748 left 14 `$pending$` names in the front end's own
bundle, which `build_front_end.sh`'s self-check caught: `pendingWit` read the
table as a constant, which GHC floated out of the function and read once,
and `witOf` then read a name it could not find as a table of no arguments.
The read is inside the look-up of the id now, and a `$pending$` name with no
witness is an `error`, not a table.

### SW45.3 · What it measures, and the gates

§SW44.8's rows on the `-O2` binary, alone on the machine, `geng make`
staged as before:

| probe | size | before, compiler `cb6f583a` | D747–D749 |
|---|---|---|---|
| `records` `update`, `front` | 1,000 | 1.10 s, 104 MB | 0.84 s, 40 MB |
| `records` `update`, `front` | 4,000 | 5.07 s, 11.2 GB allocated, 1.28 GB | 0.79 s, 1.6 GB, 70 MB |
| `records` `update`, `front` | 16,000 | past the 12 GB cap | 1.85 s, 3.5 GB, 150 MB |
| `type-depth`, `passes` | 1,024 | 9.11 s, 15.5 GB | 0.91 s, 2.4 GB |
| `type-depth`, `passes` | 2,048 | | 1.16 s, 2.8 GB |
| `type-depth`, `passes` | 4,096 | 169 s, 230 GB | 1.56 s, 3.8 GB |

The `records` rows before are measured again this session, and
`type-depth`'s are §SW44.8's. The `records` rows after are D747's alone,
measured before D748, which does not touch the front end; the `type-depth`
rows are the three together, and D748 without D749 took 15.96
s at 4,096. Both series are linear. `type-depth` at 8,192 does not parse,
before or after: its annotation is one line past 65,535 columns, which
`Parse.Primitives` counts in a `Word16`, registered with upstream's open
issue.

**The scaling gate's rows.** `type-depth`'s passes step ×4.17 and ×4.12
and no longer flag, so D746's row is off `expected.tsv`, nine expected flags
left. `records` `update`'s front end and passes had no sizes, since no three
sizes ran under the cap; `choose` gives both 250 now, and they step ×4.13
and ×4.07.

**The gates.** The compiler's unit tests pass, 423 of them. The twelve
gates a non-syntax change needs ran beside each other in 3,103 s: eleven
pass, `cache`'s 182 built twice to the same bytes, `wire`'s reports, `run`'s
3,264 case-runs with its 47 recorded diverges, `suites` 31 of 31, `embed`
129 pass and 7 skip, `native` 11 programs, `fmt`, `proto`, `resolve`, and
`scaling`, 937 series and its nine expected flags. `core-golden` passes on
its 182 items re-recorded for D749: 17 cases' Core after the passes and
after `mono` and the two digests moved, and with each `$s` suffix blotted
out every one is the same lines in the same order but
`record-witness-applied-instance`'s `Helper`, whose copies `reorder` placed
again by their new names. Before D748 and D749, with D747 alone, its 182
items had not moved. `beam` failed beside the others on two of
`geng_rt_rules`' rows, a `sys` call during a declared sleep and a parent's
shutdown answering `{ok,done}` where it should be unreported, and passes
alone, 111 rows of 111; the rows time the runtime itself, which this change
does not touch, and are registered.

## SW46 · A nested array literal is a table too, 2026-12-21 (for 0.1.1)

**Found on `main`** (`m4-unicode.md` UN16, Dgmk112): `std/unicode`'s
compatibility decompositions, held as `Array (Array Char)`, were one C
function of 43,044 lines, which clang with D490's UBSan flags took 126 s and
6 GB over. D664's table takes a literal of constants only: an array literal
whose items are array literals was written item by item, an allocation for
each inner literal and a store a line for each of its items. Gilbert wants
the fix in 0.1.1, so it is made on `0.1_fixes` (`releasing.md` §RL23,
Dgmk113).

**Dgmk114 · An array literal of array literals of one item shape, whose items
together are D664's table, is that table, the index each inner literal starts
at, and a loop.** `Geng.C.Print.nestedTable` asks `constantTable` about the
inner literals' items all together: at least sixteen, each a constant or one
record or constructor of constants, of one form. Then the outer literal is
written as

    static T const geng_lit_ID[total] = { ... };
    static int32_t const geng_lo_ID[n + 1] = { 0, ... };
    for (geng_li_ID = 0; geng_li_ID < n; geng_li_ID++) {
        from = geng_lo_ID[geng_li_ID]; count = geng_lo_ID[geng_li_ID + 1] - from;
        made = geng_array_alloc(count, sizeof(T), atomic);
        for (j = 0; j < count; j++) { made[j] = item(geng_lit_ID[from + j]); barrier }
        outer[geng_li_ID] = made; barrier
    }

so the C no longer grows by a statement per item. As with D664, every array
is still allocated at run time, so the collector and the in-place passes see
what they did; only the C's size changes. An inner array of pointers is
filled under the write barrier, as the outer one is, since a record's maker
can start a collection in the middle of the fill. While it is filled, the
inner array is held only by a C local, which the collector's scan of the
stack pins. A literal three deep is written item by item at the top, and
each of its middle literals is a table if it qualifies. Anything else is
written as it was.

**Measured** with `harness/native/nested-literal-tables`, the native gate's
three compiles (clang `-O2`, gcc `-O2`, clang with UBSan) and runs, under
`-DGENG_GC_STRESS=1000` (the program's `cflags`, `geng-c-gc`'s collection
schedule), on gmktec7:

| printer | C lines | the gate's program, wall | peak |
|---|---|---|---|
| `v0.1.0`'s | 46,932 | 195.6 s | 6.1 GB |
| Dgmk114's | 20,372 | 14.3 s | 469 MB |

What is left of the C is mostly the tables, a constant a line. Both
printers' programs answer 765197658, which the Python below worked out
independently, and so does `geng-hs`. The program's `max-c-lines` is 30,000,
a new file of `harness/native.py`'s: with `v0.1.0`'s printer the gate fails,
"the C is 46932 lines, and max-c-lines allows 30000".

The program holds, in 24 nested tables: 3,000 inner arrays of 0 to 5
characters, ASCII and CJK, some empty; 200 of records of constants, made by
the record's maker and stored under the barrier; 40 of strings, pointers to
static strings; 60 of Floats; and a literal three deep, `Array (Array (Array
Int))`, whose 20 middle literals of 4 × 5 are each a table. It was written by

```python
"""Writes harness/native/nested-literal-tables: its module and its expected answer."""
import sys, pathlib
out = pathlib.Path(sys.argv[1])
(out / "src").mkdir(parents=True, exist_ok=True)

ROWS = 3000
chars = [[chr(0x61 + (i * 7 + j) % 26) if (i + j) % 3 else chr(0x4E00 + (i * 31 + j) % 500) for j in range(i % 6)] for i in range(ROWS)]
points = [[(i * 3 + j, i - j) for j in range(1 + i % 4)] for i in range(200)]
words = [["w%d" % (i * 10 + j) for j in range(i % 3)] for i in range(40)]
floats = [[(i * 4 + j) / 4 for j in range(2 + i % 3)] for i in range(60)]
cube = [[[i * 100 + j * 10 + k for k in range(5)] for j in range(4)] for i in range(20)]

answer = 0
for i, row in enumerate(chars):
    for j, c in enumerate(row):
        answer += (i % 10 + 1) * (j + 1) * ord(c)
answer += sum(x * y for row in points for x, y in row)
answer += sum(len(w) for row in words for w in row) * 1000
answer += round(sum(f for row in floats for f in row) * 4)
answer += sum(v for a in cube for b in a for v in b)

def char(c):
    return "'%s'" % c

def arr(items, ind="    "):
    return "[ " + ", ".join(items) + " ]" if items else "[]"

def block(rows):
    return "\n    [ " + "\n    , ".join(rows) + "\n    ]\n"

src = '''module NestedLiteralTables exposing (answer)

{-| Array literals of array literals, which the C backend writes as one table
of every inner literal's constants and a loop that makes each inner array
(`docs/m3-sweep.md` §SW46). `max-c-lines` holds the C to that shape: written
item by item, `chars` alone was a statement for each of its 3,000 inner
arrays. Written by the Python in §SW46; `expected` is that Python's own sum.

-}

import Math


{-| 3,000 inner arrays of 0 to 5 characters, ASCII and CJK. -}
chars : Array (Array Char)
chars =''' + block([arr([char(c) for c in row]) for row in chars]) + '''

{-| Records of constants: each item is made by the record's maker, and stored
under the write barrier into its inner array.
-}
points : Array (Array { x : Int, y : Int })
points =''' + block([arr(["{ x = %d, y = %d }" % p for p in row]) for row in points]) + '''

{-| Strings, which are pointers to static strings. -}
words : Array (Array String)
words =''' + block([arr(['"%s"' % w for w in row]) for row in words]) + '''

floats : Array (Array Float)
floats =''' + block([arr([repr(f) for f in row]) for row in floats]) + '''

{-| Three levels: the inner two are each a table. -}
cube : Array (Array (Array Int))
cube =''' + block([arr([arr([str(v) for v in b]) for b in a]) for a in cube]) + '''

answer : Int
answer =
    let
        charSum =
            Array.indexedFoldl (\\i row sum -> Array.indexedFoldl (\\j c inner -> inner + (modBy 10 i + 1) * (j + 1) * Char.toCode c) sum row) 0 chars

        pointSum =
            Array.foldl (\\row sum -> Array.foldl (\\p inner -> inner + p.x * p.y) sum row) 0 points

        wordSum =
            Array.foldl (\\row sum -> Array.foldl (\\w inner -> inner + String.count w) sum row) 0 words

        floatSum =
            Array.foldl (\\row sum -> Array.foldl (\\f inner -> inner + f) sum row) 0 floats

        cubeSum =
            Array.foldl (\\a sum -> Array.foldl (\\b mid -> Array.foldl (\\v inner -> inner + v) mid b) sum a) 0 cube
    in
    charSum + pointSum + wordSum * 1000 + Math.round (floatSum * 4) + cubeSum
'''
(out / "src" / "NestedLiteralTables.geng").write_text(src)
(out / "expected").write_text("%d\n" % answer)
print(answer, len(src.splitlines()))
```

## SW47 · A generalized let, evaluated once per copy, 2026-12-24

**Found on the `terminal` branch** (`m4-terminal.md` §TU28 there). A
property test draws random views into puritty's `vt` and passed on node and
the BEAM. Natively, case 87 failed at its eighth step: the screen had the
right text and none of its background runs. The renderer's bytes were the
same on both, and so was `vt`'s dump read where the step made it. It was
wrong only when read through the record the step built:

    next =
        { term = Vt.feed (Bytes.fromString bytes) run.term
        , ...
        , wrong = Nothing
        }
    ...
    { next | wrong = check c next }

`next`'s `wrong` is `Maybe a`, so the `let` generalizes. `Core.Pass.Mono`
gives a generalized local a copy for each key its uses ask for (§NA19).
`check c next` asks for `Maybe String`, its `P`. `next.term` and `next.step`
leave `a` open, and a variable nothing determines is `{}` (D493), so they
asked for the `U` copy. The C had two records, `next$kU` and `next$kP`, each
built by its own `Vt.feed`. The term is written in place, so the frame was fed
twice, and `check` read the term the second feed left.

The same bug, cut down to a `Builder`, is the first row of
`accept/generalized-let-written-in-place`:
`next = { items = Builder.pushLast value run.items, count = run.count + 1, wrong = Nothing }`,
folded over three values, answers `3 pushes, 6 items` natively. 0.1.0's
compiler gives the same (the `0.1_fixes` branch's backend, built at
`a30e79ca0`). JavaScript and the BEAM have no copies and answer
`3 pushes, 3 items`.

§NA19 registered this as a cost: "it is pure, so only the time is the
program's". m3-closeout.md §CL3.1 kept it because "only `Debug` sees it". A
write in place sees it too, and an ordinary program made one.

**Dgmk123 · A field read of a generalized local takes a copy another use
asked for, and asks for none of its own, when the field's type has none of the
variables the read leaves open.** A variable is open when the use's type
matches it to a type variable, or does not reach it. `walk` records such a
read's key with each open variable marked. After the group's determined
copies are built, `settle` sends each read to the first copy whose shapes
agree with it where it has some. When no determined use fits, it joins the
open reads that agree into as few keys as fit them all. `{}` is still what
fills a variable no use determines. The local then has one copy. The reads
are renamed in the body, in the group's bindings and in its copies, and each
read gets the copy's type. A read of a field whose type has none of the open
variables is the same code whatever their shapes, so the shapes it takes
cannot matter.

Every other use keeps the copy it asks for: a use of the whole value, or of a
field whose type has the open variable. A first build also let a whole use
take another copy when no arrow in the local's type had the variable. The
gates found what that missed. `task-combinators`' `blocked`, a `Task` open
in its error type, went to the `$P` copy. A `Task` hides its closures from
the type, and natively `{}` is `geng_unit`, a byte, where `$P` is `void *`.
So code built for `{}` would have called the `$P` copy's closures with an
argument of the wrong C type. The case passed on x86-64, where the two share
a register, which is no reason to keep it. A field read is the only use
whose shape provably does not matter.

**Measured.** The fix was built with a census written from `settle`: every
value local left with two copies or more. It covered the 319 accept cases on
`geng-hs-mono` (native's passes, then node), with every standard module they
reach. Three are left:
- `let-generalized-log`'s `none`, used at `Int` and at `String`, which is
  D640's recorded divergence and is unchanged;
- the new case's own `pair`, which is that shape kept on purpose and is pure;
- `task-combinators`' `blocked`, the whole use above, a `Task`, which is pure,
  since building one runs nothing.

No standard module has one. The census was not committed.

**What is left** is §CL3.1's item, with its premise corrected. A value used
at two determined shapes is still built once for each. So is one used whole,
or by a field that has the variable, while a variable is open. If its right
side writes in place, each copy writes. The census found neither in the
corpus or in a standard module, beyond the two above.

The case's rows:
- the record read a field at a time and then updated whole;
- the same with a closure over the second variable beside it, called at
  `Int`, whose uses are all open in one variable and are joined into one
  key;
- a record only ever read by its fields, which has one copy, at `{}`;
- a pure record at two types, which keeps its two copies.

A build of the fix before the join answered `6 items` on the second row.

**The gates.** First, nine gates ran beside each other on the first build:
`suites`, `run`, `optimize`, `core-golden`, `native`, `cache`, `embed`,
`scaling` and `simulation`. The results:
- `run`: 11,247 case-runs, with 66 recorded diverges;
- `optimize`: 957 case-runs;
- `suites`: 54 of 54;
- `native`: 12 of 12;
- `cache`: 275;
- `embed`: 200 pass and 8 skip;
- `scaling`: failed on two timeouts at the largest size, under load. They
  are `source/declarations` native-make at 64,000 and `source/module-mesh`'s
  front end at 1,024, and both series pass alone (0 failures);
- `core-golden`: showed `task-combinators`' whole use above, which the
  narrowed rule no longer moves;
- `simulation`: fails the same ten checks with this change and without it.
  Five are the backend recordings, and five are the front-end builds that
  replay them. This is registered below.

The narrowed rule then ran again:
- `suites`: 54 of 54;
- `core-golden`: all 273 items. The new case's goldens are new, and so is
  `record-nothing-fields`' monomorphized `Case`, where `defaults$kI4U` and
  `defaults$kUP` are now one `defaults$kI4P`, since its two reads are each
  open in the other field. The two digest files gain only the new case's
  name;
- `native`: 12 of 12;
- `embed`: 200 and 8 skip;
- `run` on `geng-hs-mono`, `geng-c`, `geng-c-gc`, `geng-c-gcc` and
  `geng-c-windows`: 489 case-runs each, with only recorded diverges.
  `c-post-stall` failed once on `geng-c-windows` beside the rest, exiting
  0 for 1, and passes alone three times of three;
- `optimize` on `geng-c`: 273 pass and 46 skip.

**Registered: `simulation`'s recordings are stale on `main`.** At HEAD
before this change, the gate fails the same ten checks:
- the five recordings of `harness/simulation/backend/recordings/` differ
  from what the backend makes now;
- the five front-end builds that replay them fail too.

The recordings were made at `9a6e683dd`. A recording made now adds
`core.Command` and `core.Command.Internal`, which d47465af3 moved into
`core`. It also adds every module's `.corepb` at the top of `stage/`, where
the old recordings hold only `stage/ownership/`. No commit since
`9a6e683dd` touches the backend's staging or the front end's `Terminal`
modules, so where the second change comes from is not yet known. The
recordings are not re-made here, since that would hide it.

## SW48 · The effect restriction: a value that writes or logs has one type, 2026-12-24

§SW47 left one case open: a value used at two determined shapes is built
natively once for each, so a write in place or a `Debug.log` in its right
side happens twice. `accept/let-generalized-log` was that case, recorded as
a divergence on the five native targets since §CL10. JavaScript and the BEAM
have no copies and build it once.

**Where this comes from.** ML's let-polymorphism with side effects is
unsound for references, and SML's answer is the value restriction: only a
syntactic value (a variable, a constructor, a lambda) generalizes. OCaml
relaxed it (Garrigue's relaxed value restriction) to generalize variables
that appear only covariantly. Both answer whether a polymorphic value is
sound. OCaml builds a polymorphic value once and shares it, so a log in it
prints once whatever its uses. MLton is the closer comparison: it
monomorphizes, as `Core.Pass.Mono` does, and relies on SML's strict
restriction so that a copy of a non-value is never made. Geng's problem is
MLton's, since a native build copies by type.

**A strict value restriction was tried first, and rejected by Gilbert on the
measurements.** A prototype held every argument-less definition that was not
a variable, constructor, lambda or record of them to one type. It broke
`Test.Tree` (`within = withDeadline ctx.deadline`, 48 suites) and
`argparse`'s `testApp`. Counting partial applications as values, as Gilbert
first chose, still refused more than ten definitions in `core` and the
standard packages: `work : Task x Int64 = Task.map ...`,
`spaces : Parser c x {} = chompWhile ...`, and the like. A call that builds a
task or a parser does nothing a second build could repeat, so refusing it
costs a program its polymorphism for nothing.

**Dgmk124 · A definition without arguments has one type when its right side
may write in place a value from outside it, or call `Debug.log`.**
Gilbert chose the effect-based rule over the strict one. "May" is anywhere in
the right side, lambdas included, and through what it calls:

- `Debug.log` is an effect of its own. `Debug.todo` is not, since it stops
  the program and so cannot happen twice.
- A write is a value bound outside the right side handed to a position its
  function's signature marks `taken`. The ownership checker already holds a
  function to writing only those (`ownership.md`), so the taken positions
  are the written ones, and nothing is inferred.
- A call of a function the compiler cannot see, a parameter or a closure read
  from a record, may do either, and is held.
- A primitive, an extern and a method call only their arguments of function
  type, as the annotation gives them. A kernel value calls every argument.

The rule is computed by `Type.Effect`, beside the constraint generator. Each
top-level definition gets a summary: whether a call of it has an effect of
its own, which of its parameters it writes, which it calls, and whether it
answers a function that writes what it is handed, and how many arguments it
takes before it runs. Summaries are found to a
fixed point within a module and published in the module's interface, every
top-level definition's, exposed or not, since an operator's target, `<|`'s
`apL`, need not be exposed. A `let`'s functions get summaries the same way,
and so does a name bound to a partial call of a known function, past the
arguments it was given. A partial call runs nothing, so it is charged only
the writes of what it captured at a written position; what the function
will call of what it captured is the partial call's own effect when it is
called, or handed on. A call of a name a `when` branch, a `let` or a
destructuring bound is a call of what its scrutinee or right side holds.

`Type.Solve` takes the set of held definitions by the region of the name a
`let` header gives them. A held definition keeps every variable, as D157
already keeps a class-constrained one in an argument-less definition. Its
errors say why:

- a type mismatch beside a held definition gets a hint naming it;
- an annotation that claims a variable a held definition cannot have is
  reported as `ANNOTATION TOO GENERAL`, with the reason;
- an exposed top-level value that is held, and whose annotation leaves a
  variable free, is `UNDECIDED TYPE`, since an importer would read it as
  polymorphic.

Each points at `geng help hint effect-restriction`, a new page. The site's
reference has the same rule under types, and `ownership.md` and
`language.md` in `geng help` name it.

**Measured on the standard library.** With the rule, no definition in `core`
is held, and its Core is unchanged: `core-golden`'s two dependency manifests
keep every hash and gain only the new case's name. The front end, compiled
by the new compiler, is the same bytes as `app`. Getting there took six
corrections to the first build, each found by a module it refused:

- `Array.map` was effectful because a call of `T.push acc ...` mentioned
  `unsafeGet` and the other functions it was handed. A call of a known
  function answers what it was handed at its taken positions, and nothing of
  the callee itself;
- `Bytes.toStringLossy` wrote the bytes it was handed, for the same reason:
  `pushLast (slice bytes ...) found` answered `bytes` too;
- a name from another module with no summary, a kernel's, was a writer;
- `Debug.todo` in `Test`'s helpers counted as a log;
- `HttpClient.send` called its `permission`, because a call of `url`, bound
  by a `when` branch, was a call of something unknown, and so a call of
  every parameter;
- the front end's `endWithErrorReport = endWithErrorReportIn context` was
  charged the call of `context.pathToString` that only its later calls
  make. The full gate run found it, in `simulation`, the one gate that
  compiles the front end from source.

**The cases.**
- `accept/let-generalized-log` is rewritten to the shape that is still
  polymorphic, a pure `none` used at `Int` twice, and its `divergence.txt` is
  gone.
- `accept/effect-restriction` holds what is not held: a computed record at
  two types, a partial application and a record of a call of it, a builder
  made in the right side, the split fix the hint page gives, and a partial
  application over a record of closures at two types. It also has a held
  value used at one type, which pushes once.
- `reject/effect-restriction-two-types`, `-annotation`, `-exposed` and
  `-debug-log` hold the three reports. `-indirect` holds the write through a
  lambda handed to a fold, through a partial call of a function of the
  module, through a named partial `Builder.pushLast 1`, through a call that
  completes a partial call over closures it was handed, and the log through
  a function.

Five mutations each fail a case:
- holding nothing: five rejects compile or change;
- counting `Debug.todo` as a log: the `test` suite;
- giving a named partial call no summary: `-indirect`;
- charging a partial call as a full one: `accept/effect-restriction`;
- forgetting what a partial call captured: `-indirect`.

**What the scaling gate found.** Run alone, `scaling` timed out two series
at their largest sizes: `source/local-functions` on `front` at 32 and
`source/nesting KIND=lambda` on `native-bin` at 64. The pass walked a
nested shape twice or more at each level, so its time doubled per level.
At `local-functions` depths 18, 20 and 22 the front end took 1.49 s,
3.62 s and 12.29 s, where HEAD's took 2.67 s at 20. There were two
causes:
- a `let`'s definition was walked by the fixed point among its functions,
  twice when its summary was not the starting one, and once more for what
  evaluating it does;
- a call asked whether each lambda it was handed writes a parameter by a
  walk of the lambda's body, besides the walk of the argument itself, and so
  did an operator for its operands.

Now a `Can.Let`, which is never recursive (a recursive one is a
`Can.LetRec`), is walked once, outside its own scope. A `LetRec` keeps
the walks of the step that found its fixed point. The writer flag comes
from the same walk as the effect (`walkExpr`). After the change,
`local-functions` at 32 takes 0.79 s, and `nesting KIND=lambda` takes
0.76 s at 64 and 0.81 s at 256, against HEAD's 2.63 s and 2.68 s.

A side effect of the one walk: a `let` body's writer flag is now read
with the `let`'s own functions known. Before, it was read without them,
so a body that answered a local writer was not counted as one. One more
mutation fails a case: a lambda that never counts as a writer fails one
of the five rejects.

**The gates.** Every gate but `fmt-fuzz` (the syntax is unchanged) was run
on the final build, with `suites` and `scaling` each run alone:
- `suites` 54/54;
- `run` 11385 case-runs: 9670 pass, 1654 skip and 61 diverges, all known.
  That is §SW47's 66 less `let-generalized-log`'s five native targets, which
  now agree;
- `optimize` 960 case-runs: 766 pass, 190 skip and the 4 known diverges;
- `core-golden` 274 items. The new case's Core is recorded, the rewritten
  case's is re-recorded, and `generalized-let-written-in-place`'s Mono Core
  names its one copy `next` and `next$kU`, where it had `next$kP` and
  `next$kUI4`;
- `fmt` changes no Core; `docs` 64, with `help-hint-list` re-recorded for
  the new hint page;
- `native` 12/12, `browser` 280, `cache` 276, `own` 35, `oracle` 121/121,
  `refine` 137/137, `resolve` 36, `quad` 12/12, `proto` 32, `embed` 201
  pass and 8 skip, `beam` and `wire` hold;
- `wire`'s reports count two more distinct modules (390 pre-pass, 1000
  post-pass), from the corpus's new and rewritten cases;
- `refine` rewrote `compiler/core-proved`. Its fingerprint is of `core`'s
  sources, and the one recorded predated Dgmk122's move of `Command` into
  `core`, which did not re-record it;
- `scaling` 1036 series with no failures, after the fix above;
- `simulation`, run alone, fails the same ten as at HEAD, its stale
  recordings (§SW47). Run alongside the other gates it failed an eleventh
  too: "each way a run ends" fell back from every path to a bounded search
  and seeds. Alone it passes. Before partial calls ran nothing, it also
  failed "a recording of another project is refused".

## SW49 · `simulation`'s recordings made again, 2026-12-25

§SW47 registered that `simulation`'s five recordings of
`harness/simulation/backend/recordings/` were stale on `main`. The five
front-end builds that replay them failed with them. It also left two
changes to explain. Both are now explained, and the recordings are made
again with `backend/record.sh`.

- **`core.Command` and `core.Command.Internal`** are in a recording's
  `stage/ownership/` and in its `command`, since d47465af3 moved them into
  `core` (Dgmk122).
- **Every module's `.corepb` at the top of `stage/`** came from the same
  commit by another path. A build whose `core` fingerprint is not the one in
  `compiler/core-proved` stages every module and marks `core-unproved`, so
  that `core`'s goals are checked (`Generate.hs`'s `cutAt`, §WR94).
  d47465af3 changed `core`'s sources without recording its fingerprint
  again. `refine` recorded it in 4681f1ca7 (§SW48), and a recording made
  now has no such files. A binary copied away from `compiler/` shows them
  again, because it has no `core-proved` beside it.

The rest of what moved is the effect restriction's (§SW48):
- `Main.greni` and `d.dat` carry the interface's new `_effects` field;
- `core.String.Parser.Advanced`'s ownership Core differs because
  `loopHelp`'s `(Parser parse) = callback state` destructures a call of a
  parameter and is now held. Its type names only the signature's
  variables, so nothing could have been generalized, and what changes is
  the name of a type variable, `state1` for `state`. A recording made with
  the binary from before the restriction keeps the old bytes;
- the manifest follows the stage.

Nothing else differs: no `.beam`, escript or native file. `simulation`,
run alone, passes 74 of 74, where it failed ten.

## SW50 · An accessor of a function field, on `main`, 2026-12-25

0.1_fixes fixed this in a30e79ca0 (`releasing.md` RL23 item 5 on that
branch, which Gilbert does not merge into `main`). The same fix is made
here. nene's work on the `compiler` branch found it as `|> .gen` on a record
whose `gen` is a function. The program typechecks, and then `geng make`
stops with "an accessor is not a one-argument function".

Core's arrows are n-ary and flatten a curried one. So `.f` at
`{ f : Int -> Int } -> Int -> Int` has the type `TFun [record, Int] Int`,
and `Core.Lower.Expression.accessor` took only a `TFun` of one argument. It
is now eta-expanded over the field's arguments, as `ctorValue` is over a
constructor's: `\$r $0 … -> ($r.f) $0 …`. The read is typed as the field's
own function and applied to the rest. A one-argument accessor lowers as
before.

`accept/accessor-of-a-function-field`, the branch's case, covers:
- the report's `apply = .f`;
- a field of two arguments;
- `|> .gen`;
- `Array.map .f`, where the accessor's result is a function;
- an extensible record.

With `main`'s binary from before the fix it crashes in the lowering, with
that message. With the fix it passes on `geng-hs`, `geng-beam` and `geng-c`.

Gates: `run` 11408 case-runs, 9692 pass, 1655 skip and the same 61 known
diverges; `optimize` 963, 769 pass, 190 skip and the 4 known diverges;
`core-golden` 275, with the new case's Core recorded; `fmt` changes no
Core; `cache` 277; `embed` 201 pass and 8 skip. `wire`'s reports count one
more distinct module on each side, this case's.

## SW51 · `erlc`'s warning about an update of a literal, on `main`, 2026-12-25

0.1_fixes fixed this in 9a070b0cb (`releasing.md` RL23 item 4 there). The
`terminal` branch fixed it first (`m4-terminal.md` §TU20.3 there), when
puritty's `vt` was first built for the BEAM. The same fix is made here.

A record updated from what a small function answers,
`{ (plainEntry s) | mods = ctrl }`, becomes
`(#{mods => 0, …})#{mods := 2}` in the Erlang once Core's passes inline
`plainEntry`. That is right, and `erlc` warns "expression updates a
literal", which `suites.py` fails a BEAM build for. The emitter's preamble
now turns that warning off as well (`nowarn_update_literal`). `run.py`'s
`geng-beam` now fails a build that `erlc` warns about. A case lists the
warnings it is known to give in `case.json`'s `erlc-warnings`, each without
its line, and `geng-beam` fails one not listed and one listed that no longer
comes (`harness/README.md`). `accept/let-signature-beside-inferred` and
`accept/case-of-known-constructor-field` list the "this clause cannot match"
warnings that `erlc` gives on them. Both are right code that `erlc` sees
through, and OTP 27 has no switch for them. The branch's account of both
says why.

**OTP 28.** `main` and 0.1_fixes have OTP 27, and `terminal` has OTP 28.
On `terminal`, OTP 28's `erlc` still gives the warning: the new case's
`app@Main.erl`, with `nowarn_update_literal` taken out, warns "expression
updates a literal" twice at `Main.geng:24`, and with it gives none. The two
recorded cases pass on `terminal`'s `geng-beam`, which fails one whose
warnings differ from the list, so OTP 28 gives just those warnings too.

The emitter is in the front end's bundle, so `compiler/app` is built again
(`build_front_end.sh`). The new case, `accept/record-update-of-an-inlined-literal`,
fails on `geng-beam` with the bundle from before the fix, "erlc warns about
the emitted code: expression updates a literal", and passes with it. So do
the two recorded cases.

**Gates.** Suites pass 54 of 54. Cache checks 278 cases where it checked 277,
and core-golden checks 276 items where it checked 275: one more for the new
case. Optimize runs 966 cases where it ran 963, with 772 passing, three more:
the new case on its three targets. Run runs 11431 where it ran 11408, with
9714 passing and 1656 skipped, 22 and one more: the new case on each target.
The 61 diverges and optimize's 4 are the same. Wire covers 392 pre-pass and
1002 post-pass modules where it covered 391 and 1001: the new case's `Main`,
and its counts move with it. Embed (201 pass, 8 skip), beam, fmt and resolve
(36) are the same.

## SW52 · `erlc`'s warning about an ignored field read, 2026-12-28

The P1 prototype found this on its first run (`m4-test-gaps.md` §TG6.12): 2
of 200 generated programs failed on `geng-beam`, both with `erlc`'s warning
"the result of calling map_get/2 is ignored". Both rows shrink to a field read
for an argument that a function ignores, of a record that holds a function:

```geng
(\p -> "ignored") (.n ((\q -> { n = 15, s = "bc", f = \r -> 36 }) "a"))
```

Core keeps the argument, since Geng is strict, and the emitter binds it to a
variable nothing reads: `V = maps:get(n, R)`. With no function in the record,
`R` is a literal map and `erlc` folds the read away. A `fun` in it keeps the
map from being a literal, and the read stays, unused. The program is right:
the read cannot fail. But the warning fails a build where warnings are errors,
as `run.py`'s `geng-beam` does.

The emitter's preamble now also turns that warning off (`nowarn_ignored`), as
§SW51 turned off the one about an update of a literal. OTP 28 and OTP 27 both
give the warning, and both take the option without complaint; a 0.1.x BEAM
build has the same fault.

The new case, `accept/ignored-read-of-a-record-holding-a-function`, fails on
`geng-beam` with the bundle from before the fix and passes with it.
