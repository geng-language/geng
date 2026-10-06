# M3 · Scaling sweeps: a plan for finding performance and memory defects

Status: **plan, written 2026-10-06, before anything is built or measured;
§SW9's questions decided the same day (§SW9.1, D595–D598); step 0, the driver
and its canaries, built the same day (§SW10); step 1's probes written, and
not yet run at full size (§SW11).**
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
