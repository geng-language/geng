# M3 · An array transient the compiler inserts: a survey (D578)

Status: **survey, written 2026-10-05, before anything is built; decided the
same day (§AR10, D585–D589), why native is slower than node on a long
array looked into (§AR11), and the floor that answers it built (§AR12, D590);
quadratic loops in the formatter and the parser fixed, and the nursery's
part in what they cost natively, the same day (§AR13, D591–D594).** D578
registered a compiler-inserted array transient and held its survey until
D575's fold pass existed, since every large array site sat behind a fold or in
a record or `Result` accumulator (`m3-inplace.md` §IP6, §IP9). The fold pass
and the `Dict` and `Set` transients are built now (`m3-fold.md` §FL10,
§FL11). This survey asks where the large programs' array bytes are made today,
which of those sites such a pass could reach and what it would have to follow
to reach them, and what reaching them would save, measured with the pass
written out by hand. Every figure was measured on Linux 6.8.0, on an AMD Ryzen
7 8845HS (16 threads), natively under clang 21.1.8 at `-O2` with the nursery
(D561–D566), and on node v22.23.2. The fork was at `c193c41f` and `core` at
`859392b`; neither was changed. The prototypes are patches to two packages'
sources, `bench/memory/array/builder.patch` and `library.patch`, built by
`bench/memory/array/build.py` into copies; the packages are as they were. As
with the other surveys, these sections stay as written when work lands below
them.

Governing decisions: **D578** (this survey), **D518** (updating in place where
a backend can mutate: never on the BEAM, never a complexity contract),
**D579**–**D583** (the fold pass and the `Dict` transient), **D584** (`Set`'s),
**D585**–**D590** (§AR10, §AR12), **D591**–**D594** (§AR13),
and C7 (`m1b-arr-prim.md`: the `tr_` transient `Array.Builder` is).

---

## AR1 · What was asked, and what was found

| asked | found | § |
|---|---|---|
| Where the array bytes are | **As §IP6 found: 762 MB of the self-compile's 2,913 (26%) and 2,039 of `geng fmt`'s 6,493 (31%)**, in a few sites each. The self-compile's largest, 39% of its array bytes, is `core-wire`'s `Wire.at` pushing a path segment once per node visited | AR2 |
| Which a pass could reach | **Five sites a pass could reach, 167 MB in the self-compile and 456 MB in `geng fmt`**, if it followed an array through a `Result`'s `Ok` and a record's field, into a lambda `Result.map` applies, and through a library's own fold. Two more in `geng fmt` (316 MB) also need a transient `popLast`. **The largest sites no pass reaches**: a path its siblings share, a field behind closures, a `Box` rebuilt by `++`, a `popFirst` recursion, and a parser that may backtrack | AR3 |
| What reaching them saves | **Almost nothing.** The five written by hand with `Array.Builder` take 151 MB from the self-compile and 432 MB from `geng fmt`, and the time from 0.84 to 0.82 s and 1.23 to 1.23 natively, and on node 2.57 to 2.57 and 4.36 to 4.35. The arrays are tens to hundreds of elements long, and copying one costs nanoseconds (§AR6) | AR4 |
| (the sites no pass reaches) | **A change in the library saves more than the pass would**: `Wire.at`'s path as a chain built into an array only on failure takes 264 MB and 0.84 → 0.80 s from the self-compile, and 2.57 → 2.45 on node; `compareArrayItems` by index takes 141 MB from `geng fmt`, and no time | AR5 |
| (one long array) | **A persistent push in a fold is quadratic, and a long array shows it**: at 1,000 elements `Array.pushLast` is 6× `Array.Builder` natively and 16× on node, at 10,000 it is 210× and 130×. At 10,000, native (59 s) is slower than node (41 s). On node a persistent push costs 3× a `Builder`'s even at 10 elements | AR6 |
| What a pass would be | **A push-only transient needs no proof that a version is dead to be correct**: C7's `tr_` primitives copy before writing through a header that has been written through, so a pass that turns pushes into `tr_push` and reads into `tr_get` answers right whatever it gets wrong, and a wrong guess costs only copies. Unlike D583's rule, the analysis would be about cost, not safety | AR7 |

---

## AR2 · Where the array bytes are

§IP2's census again (`bench/memory/transient/census/`): the census runtime,
with `mem2.c` charging an allocation made inside `geng.c`'s array helpers to
the frame above them, and a new script, `arraysites.py`, naming each
allocation's Geng line as the first frame of `addr2line`'s chain of inlined
frames that is outside `core`. The two programs are those of
`bench/memory/run.py build`, built with the compiler's defaults (the fold pass
and the transient on). The self-compile reads the stage the build wrote. Its
totals, 2,913 MB in 66.06 M allocations, are larger than §IP9.1's 2,791 because
the stage the compiler writes has grown since; `geng fmt`'s are 6,493 MB in
225.75 M.

The self-compile, 761.8 MB of arrays:

| site | MB | bytes a push | what holds the array |
|---|---:|---:|---|
| `core-wire` `Wire.at` | 295.0 | 117 | `{ ctx \| path = Array.pushLast segment ctx.path }`, once a node visited; every child of a node pushes onto the same parent path |
| `protobuf` `Decode.geng` 976 | 165.9 | 494 | `set (Array.pushLast v (get acc)) acc`: a repeated field, behind the message's `get` and `set` closures |
| `Wire.each` | 138.2 | 406 | `Ok built` in a fold, pushed in a lambda handed to `Result.map` |
| `Wire.typeKeys` | 43.5 | 589, 583 | a `{ heights, keys }` accumulator, both pushed; `heights` read by `Array.get` in the next step |
| `Wire.typeTable` | 28.6 | 1,158 | `Ok built`, and handed each step to `typeEntry` as `ctx.types` before the push |
| `core`'s own transients (`map`, `keepIf`, `range`) | 21.0 | 51 | already a `tr_` buffer |
| the rest, none above 10.2 | 69.6 | | |

`geng fmt`, 2,038.8 MB of arrays:

| site | MB | bytes a push | what holds the array |
|---|---:|---:|---|
| `gren-format-lib` `Box.stackPrime` 143, 148, 158 | 432.1 | 1,219–2,489 | `d1.rest ++ [ d2.first ] ++ d2.rest`, then `popFirst`: a `Box`'s lines made again each time two are stacked, in a fold whose accumulator is the `Box` |
| `RenderTree.lowerChildren` | 176.6 | 355 | a `{ prev, out }` accumulator |
| `RenderTree.splitAtArrows` | 176.4 | 329 | `popLast`, then `Array.pushLast (Array.pushLast node seg) front`: an array of arrays, its last element taken out, pushed onto and put back |
| `InsertExpressions.folderInsertExprAsItem` | 139.8 | 1,416 | pushed in a lambda handed to `Result.map`, the step of the library's own `resultFoldl`, whose accumulator is a `Result` |
| `Compare.compareArrayItems` | 139.6 | 2,628 | no push: `popFirst` on both arrays each step, so each step copies the rest |
| `Box.allBy` | 139.4 | 1,859 | `Ok ls` in a fold |
| `CommentBox.pairInlineComments` | 139.2 | 2,194 | a record of three fields in `Ok`, through lambdas handed to `Result.andThen` and `Result.map`; one path `popLast`s and pushes again |
| `compiler-common` `Expression.innerArrayParser` | 138.5 | 3,386 | `Parser.Loop (Array.pushLast expr array)`; a backtracking `oneOf` holds `Done array` |
| `core`'s own transients (`Builder`, `map`, `pushAll`) | 133.7 | 37 | already a `tr_` buffer |
| `core`'s slices (`popLast`, `intersperse`, `slice`) | 132.4 | 27 | inside `core`, from many callers |
| the rest, none above 24.1 | 191.1 | | |

A push allocates twice: `pushLast` is `primAppend array [ value ]`, so the
singleton too (the 8-byte rows under `Array.geng:777`). The bytes a push are
the array's own: the arrays at these sites are tens to a few hundred elements
long, not the 2.5–6.8 KB §IP6 gave, which was charged to the helper's caller
rather than the Geng line.

## AR3 · What a pass would have to follow

D583's rule follows a `Dict` only as itself, in a top-level loop or a fold the
fold pass copied. An array pass built the same way reaches none of the sites
above. Each needs something more:

| site | MB | what the pass would have to do |
|---|---:|---|
| `Wire.each` | 138.2 | follow the array into `Ok`, and into a lambda `Result.map` applies once and drops (the register's "version read in a lambda a known function applies", §FL11.4); read `Array.length built` as the transient's length |
| `Wire.typeKeys` | 29.1 of 43.5 | follow `keys` as a field of a record the step rebuilds |
| `lowerChildren` | 176.6 | the same |
| `Box.allBy` | 139.4 | follow it into `Ok` |
| `folderInsertExprAsItem` | 139.8 | the above, through `resultFoldl`, a library function that takes the step as an argument: the fold pass copies `core`'s six folds, not a library's, and copying every loop for its function was 23–29% more C (§FL4) |
| the rest of `Wire.typeKeys` | 14.4 | `heights` is read by `Array.get` in the next step: `tr_get` |
| `pairInlineComments`, `splitAtArrows` | 315.6 | a transient `popLast`, and for `splitAtArrows` an inner array owned because the outer one is |
| `Wire.typeTable` | 28.6 | the array goes to `typeEntry` every step, so every step would copy anyway |

And the sites no pass reaches: `Wire.at`'s path is shared, by design, by every
child of a node; `Decode.geng` 976's array is behind two closures the message
was built with; `stackPrime`'s `++` makes a new array from two others each
time; `compareArrayItems` slices; and `innerArrayParser`'s array is still held
by the `oneOf` that may backtrack to it. Together they are 461 MB of the
self-compile's 762 and 710 MB of `geng fmt`'s 2,039.

## AR4 · What reaching them saves, by hand

`bench/memory/array/builder.patch` writes the five sites of §AR3's first five
rows with `Array.Builder`, which is C7's `tr_` transient: what a pass would
insert, less the header a push allocates, which a pass might avoid. `each`
counts its index with `indexedFoldl` rather than read the builder's length,
which `Array.Builder` does not expose; `typeKeys` keeps `heights` persistent.
`./array/build.py --variant builder` builds both programs over patched copies
of `core-wire` and `gren-format-lib`; the self-compile's output is the stock
one's byte for byte, and `run.py time` holds every answer to node's.

| | self-compile | `geng fmt` |
|---|---:|---:|
| bytes, stock | 2,913.4 MB | 6,493.1 MB |
| bytes, `builder` | 2,762.4 (−151.0) | 6,061.2 (−431.9) |
| array bytes, `builder` | 599.7 of 761.8 | 1,589.2 of 2,038.8 |

`./run.py time --runs 10 --only self,fmt`, best of ten by wall time:

| s | node | node, `builder` | stock | `builder` |
|---|---:|---:|---:|---:|
| self-compile | 2.57 | 2.57 | 0.84 | 0.82 |
| `geng fmt` | 4.36 | 4.35 | 1.23 | 1.23 |

**The ceiling of the pass over the two large programs is 2% of the
self-compile natively, and nothing on node or in `geng fmt`.** The five sites
make 0.5 M pushes or fewer each, and §AR6's table puts a persistent push of an
array of a hundred elements at 15 ns natively against a `Builder`'s 7.5.

## AR5 · The sites no pass reaches, in the library

`bench/memory/array/library.patch` changes the two largest of those sites
whose change is small:

- **`Wire.at`**: `Ctx.path` is a chain, `PathAt { segment, parent }`, and
  `fail` makes the failure's `Array String` from it. A path is only read when
  a check fails, which in the self-compile it never does. The failure is the
  same value.
- **`compareArrayItems`** walks both arrays by index with `Array.get` rather
  than `popFirst`, which copied the rest of each array at each step: quadratic
  in the array's length.

| | self-compile | `geng fmt` |
|---|---:|---:|
| bytes, `library` | 2,649.4 (−264.0) | 6,351.8 (−141.3) |
| bytes, `both` patches | 2,498.3 (−415.1) | 5,920.0 (−573.1) |

| s | node | node, `library` | node, `both` | stock | `library` | `both` |
|---|---:|---:|---:|---:|---:|---:|
| self-compile | 2.57 | 2.45 | 2.41 | 0.84 | 0.80 | 0.79 |
| `geng fmt` | 4.36 | 4.33 | 4.33 | 1.23 | 1.24 | 1.21 |

`Wire.at`'s change alone takes 5% from the self-compile natively and on node,
more than the pass's ceiling; it is a dozen lines in `core-wire`, one of
Geng's own packages. `compareArrayItems`' takes its bytes and no time, as the
arrays it compares are short.

## AR6 · One long array

The sites above build short arrays. A program that builds a long one by a
fold that pushes pays for the whole array at every push.
`bench/memory/array/push/run.py` builds 20,000,000 elements in all, in arrays
of each length, by `Array.foldl` over `Array.range 1 len` with
`Array.pushLast` and with `Array.Builder.pushLast`, best of three:

| elements an array | native, `pushLast` | native, `Builder` | node, `pushLast` | node, `Builder` |
|---:|---:|---:|---:|---:|
| 10 | 0.27 s | 0.21 | 1.65 | 0.53 |
| 100 | 0.30 | 0.15 | 1.94 | 0.35 |
| 1,000 | 0.78 | 0.13 | 4.77 | 0.30 |
| 10,000 | **59.02** | 0.28 | **41.02** | 0.31 |

- **The persistent push is quadratic**, as it must be, and from about a
  thousand elements it is what the program costs: 6× natively and 16× on node
  at 1,000, 210× and 130× at 10,000. `Array.Builder` is linear on both.
- **At 10,000 elements native is slower than node.** Each array is 40 KB
  (`Int` is 32-bit), larger than the nursery's 32 KB chunk, so each push
  allocates it old, in Boehm; at 1,000 it is 4 KB and young. Not looked into
  further here.
- **On node, a persistent push costs 3× a `Builder`'s at 10 elements** (82 ns
  against 26) and 5.5× at 100. `pushLast` is `primAppend` of a singleton, so
  on node a `concat` with a new one-element array; natively the same shape
  costs 1.3× and 2×.

A pass would turn the first column into the second for a program that pushes
in a fold it can follow. `core` has had the second column since C7, as
`Array.Builder`, and `Array.pushLast`'s documentation does not say what it
costs.

## AR7 · What a pass would be

A pass is not built and nothing here is measured; this is what reading
`geng_prim.h`'s `tr_` primitives says about one.

- **Correct without the analysis.** `geng_transient_writable` marks the
  header it writes through as escaped, and `tr_push` answers a new header over
  the same buffer. A push through an old header copies its live elements
  first; a read through it sees only its own length, below anything a later
  header wrote. So a loop whose array is made a transient, pushed with
  `tr_push`, read with `tr_get` and `tr_length`, and made an array again with
  `tr_to_array` wherever it leaves, answers the same whether or not each
  version was really dead. `tr_set` is not so: it writes inside a length an
  old header may still read. **D583's rule for `Dict` is a safety rule; a
  push-only array rule would be a cost rule.**
- **What it costs when wrong**: `tr_to_array` at every exit marks the buffer
  escaped, so an array handed out every step (`typeTable`) copies at every push,
  as today, plus a header.
- **What it must still do**: change the accumulator's type in the copy of the
  loop it rewrites, through `Result` and record types, and every read of it;
  and reach the steps of §AR3 (lambdas `Result.map` applies, a library's own
  fold), which are the same walls the `Dict` transient's registered items name.
- **Never on the BEAM** (D518): a BEAM tuple is not written in place.

## AR8 · What was not measured

- **A pass.** §AR4 is the ceiling of one over these two programs, written by
  hand; nothing in the compiler was built.
- **The header a push allocates.** `Array.Builder` makes a 24-byte header each
  push; a pass's own transient might not, which would make §AR4's `builder`
  columns a little faster. A little faster than no change is still under 2%.
- **`protobuf`'s repeated fields** (`Decode.geng` 976, 166 MB of the
  self-compile): a change in `protobuf` that keeps a repeated field's values in
  a builder while the message is read, not tried.
- **`Box.stackPrime`** (432 MB of `geng fmt`): a `Box` that keeps its lines
  as a tree rather than an array is a change to `gren-format-lib`'s renderer,
  not tried.
- **Why native is slower than node at 10,000 elements** (§AR6).
- **The BEAM.** `bench/memory` does not run there.

## AR9 · For Gilbert

1. **Build the pass?** Its ceiling over the self-compile and `geng fmt` is 2%
   of one natively and nothing elsewhere (§AR4), and it would need most of
   what the `Dict` transient's registered items need before it reached even
   that (§AR3). What it would change is §AR6's first column, for a program
   that builds a long array by pushes in a fold it can follow; `Array.Builder`
   already does that for a program that asks. *Leaning: not now. Register it
   with these numbers, and say in `Array.pushLast`'s documentation that each
   push copies the array and that `Array.Builder` is the way to build a long
   one, as D577 had `union` say what it costs.*
2. **`Wire.at`'s path as a chain** (§AR5): 264 MB and 5% of the self-compile
   natively and on node, a dozen lines in `core-wire`, the same failures.
   *Leaning: take it now, as `library.patch` has it, with the gates.*
3. **`compareArrayItems` by index** (§AR5): 141 MB of `geng fmt`, no time, but
   quadratic in the length of the arrays it compares. *Leaning: take it in
   the `gren-format-lib` fork; whether it goes upstream is yours.*
4. **Native slower than node on long arrays** (§AR6): 59 s against 41 at
   10,000 elements. *Leaning: register it, to be looked into with the
   allocator's large-block path.*
5. **`pushLast` on node** (§AR6): 3× a `Builder` push at 10 elements, from
   `concat` with a new singleton. *Leaning: register a `pushLast` that copies
   once without the singleton on every target, measured first.*

## AR10 · The decisions, 2026-10-05

Gilbert took the leanings of §AR9, and for the fourth asked for more than a
register line:

- **D585 · No array transient pass now.** It stays registered with §AR4's
  ceiling. `core`'s `Array.pushLast` says that each push copies the array and
  that `Array.Builder` is the way to build a long one (`core`, as D577 had
  `union` say what it costs).
- **D586 · `core-wire`'s `Wire.at` keeps its path as a chain**,
  `PathAt { segment, parent }`, made into the failure's `Array String` only
  when a check fails, as `library.patch` has it.
- **D587 · `compareArrayItems` walks both arrays by index**, in the
  `gren-format-lib` fork's `geng` branch and upstream on its `main`, with a
  CHANGELOG entry under `[Unreleased]`. `main`'s suite passes, 415 tests.
- **D588 · Native slower than node on a long array is looked into, with ideas
  for a fix** (§AR11), not only registered.
- **D589 · A `pushLast` that copies once, without the singleton, is
  registered** on every target, to be measured first.

## AR11 · Why native is slower than node on a long array (D588)

`persistent-10000` of §AR6 under `perf`: **65% of the time is Boehm's
`GC_mark_from`, in full collections started by `GC_alloc_large`; the copying
itself, `memmove`, is 11%.** A 10,000-element array is 40 KB, too large for a
32 KB chunk, so every push allocates it old (`old_object_alloc`), and almost
none of it survives. `GC_PRINT_STATS` shows why that costs so much:

- **Boehm's heap stays at 1.5 MB, and it collects every ~470 KB of
  allocation**: 20,739 full collections in the first five seconds, about
  850,000 over the run. The free-space divisor of 1 (§NA32.7) does not set
  this: Boehm's trigger is `min_bytes_allocd()`, its estimate of what a
  collection must scan, in which pointer-free data counts a quarter. Every
  collection here frees everything, so the heap never grows to raise it.
- **Each collection scans the nursery as a root.** `push_nursery` pushes
  every chunk in use, up to the 4 MB budget, word by word: 45–170 µs a
  collection, to free 470 KB. A collection scans about eight times what it
  frees.

V8 has the same garbage and collects it far less often, so node, though it
copies more slowly, came out ahead.

**What was tried**, on a fifth of the run (200 arrays of 10,000) and then the
whole of it, each a copy of the program's own C with one line added to
`geng.c` (the fixed heaps and floors by hand; the floor at the budget is
`bench/memory/array/floor.py`, whose `programs` and `push` make the two tables
after this one):

| `geng.c` | fifth of the run | RSS |
|---|---:|---:|
| as built | 5.56 s | 8.5 MB |
| `GC_INITIAL_HEAP_SIZE=64M` | 1.64 | 73 MB |
| `GC_INITIAL_HEAP_SIZE=256M` | 1.69 | 272 MB |
| `GC_set_min_bytes_allocd`, 1 MB | 3.19 | 10 MB |
| the same, 2 MB | 2.08 | 10 MB |
| **the same, the nursery's budget (4 MB)** | **1.49** | **13 MB** |
| the same, 16 MB | 1.56 | 28 MB |
| the same, 64 MB | 1.60 | 86 MB |
| node | 4.24 | 115 MB |

The floor at the nursery's budget, set where `nursery_start` sets the budget
and again where a minor collection sets it, makes a full collection free at
least what it scans of the nursery. Over the whole run, best of one each:

| elements an array | as built | floor at the budget | node |
|---:|---:|---:|---:|
| 1,000 | 0.79 s | 0.80 | 4.84 |
| 10,000 | 60.15 | **15.51** | 41.40 |
| 100,000 (2,000,000 elements in all) | 85.14 | **26.06** | 386.32 |

And over `bench/memory`'s eight programs, best of five (`run.py time`, the
floor a variant of each program's own C):

| s | as built | floor |
|---|---:|---:|
| `map_sum` | 0.62 | 0.62 |
| `word_count` | 0.76 | 0.78 |
| `cache` | 0.94 | 0.95 |
| `seen` | 1.92 | 1.91 |
| `undo` | **1.51** | **1.22** |
| `records` | 0.56 | 0.56 |
| self-compile | 0.87 | 0.86 |
| `geng fmt` | 1.24 | 1.25 |

- **The floor takes native from slower than node to 2.7× quicker at 10,000
  elements and 15× at 100,000**, for 4.6 MB more resident; nothing else moves
  but `undo`, 19% quicker with two fewer full collections, whose live data
  is small beside what it allocates. `geng fmt`'s resident set went from 52 MB
  to 58, `seen`'s from 61 to 54.
- **What is left is the copying.** Under the floor, `memmove` is 45% of the
  profile and marking 32%; a 16 MB floor brings marking to 10% but the time
  does not move (15.71 s; 64 MB, 15.83), the copies being slower over a heap
  that large. 400 GB copied in 15 s is near what this machine copies; only
  not copying goes further, which is `Array.Builder` (D585).

**Ideas for a fix, and the leaning:**

1. **The floor at the nursery's budget** (measured above): two lines in
   `geng.c`, `GC_set_min_bytes_allocd(N.budget * CHUNK)` wherever the budget
   is set. *Leaning: build it, with the gates, and a line in §MM12 saying
   why the nursery's budget is the floor.*
2. **A larger fixed heap or floor** (measured): no quicker than the budget,
   and it costs its size on every program, `hello` included. *Not this.*
3. **A minor collection before a full one**, so that the nursery is empty and
   not a root: not measured, and under the floor the marking left is not what
   the time is. *Not now.*
4. **Large young objects**, a list of blocks too large for a chunk that a
   minor collection frees when unreached, as V8's young large-object space
   does: not measured; it would spare Boehm the garbage altogether, but the
   copies would still be what the program costs. *Not now; registered with
   the nursery's items if a program shows large short-lived blocks beside a
   large live heap, where the floor would not help.*

## AR12 · The floor, built (D590)

Gilbert took §AR11's first idea, and asked for the other three to be kept as
things to revisit:

- **D590 · Boehm's bytes between collections are floored at the nursery's
  budget.** `geng.c`'s `set_budget` sets `N.budget` and
  `GC_set_min_bytes_allocd(N.budget * CHUNK)` together, where `nursery_start`
  sets the budget and where a minor collection sets it again; a build with
  `GENG_NO_NURSERY` has no budget and no floor. §MM12 says so beside the
  nursery's other rules.

Over `bench/memory`'s eight programs rebuilt with it, best of five, `stock`
is now §AR11's `floor` column: `undo` 1.22 s, the others where they were;
the self-compile 0.81 s, with D586's `Wire.at` as well.
§AR6's 10,000-element array, built by the compiler with D590: 15.40 s natively,
41.28 on node. The ten gates other than `fmt-fuzz` pass (5,036 s).
`bench/memory/array/floor.py` measures the floor against a runtime without it
and so stops at D590's `geng.c`, which no longer has the lines it patches.

**Kept to revisit** (registered in `open-items.md`):

- **A larger fixed heap or floor** (§AR11 idea 2): no quicker on the long
  array than the budget's floor, at its size in resident memory on every
  program. Worth measuring again if a program's full collections, rather
  than its copies, are its cost under the floor.
- **A minor collection before a full one** (idea 3), so the nursery is empty
  and not a root: not measured. Under the floor, marking is 32% of the long
  array's profile, but a 16 MB floor that brings it to 10% does not move the
  time.
- **Young large objects** (idea 4), freed by a minor collection when
  unreached, as V8's young large-object space is: not measured. The case is a
  program with large short-lived blocks beside a large live heap, where each
  full collection marks the live heap and the floor at 4 MB does not space
  them far enough apart.

## AR13 · Quadratic loops in the formatter and the parser, and the nursery that kept their copies (D591–D594)

Built 2026-10-05, the same day as §AR12. Gilbert's sessions on his own
`gren-format` and `gren-format-lib` found more of §AR6's shape there, and in
stock `compiler-common`'s parser, and one of them built the CLI with
`--optimize`. He asked which of it Geng needs. All of the quadratic work
was needed, the `--optimize` change was not, and measuring the formatter
natively found two defects of Geng's own: the nursery kept every copy such a
loop makes, and the inliner left a shape type where a constructor was
matched.

The inputs are generated: `WideN`, a module of N one-line declarations
(`xK =\n    K`), and `ListN`, one declaration whose body is a list of N
integers, one per line, as Gilbert's sessions measured them. `real` is
`core`'s and the compiler's sources, `bench/native-fmt`'s default.

### D591 · `gren-format-lib`'s sibling arrays built whole

`gren-format-lib`'s `87bbdd3` rewrites six folds that grew an array with
`Array.pushLast` (`RenderTree.lowerChildren` and `segmentsBrokenAtArrow`,
`Box.stack1`/`andThen`/`allBy`, the list-item and call-argument folds in
`InsertExpressions`, `CommentBox.pairInlineComments`) with whole-array
operations. It is merged from GitHub into the vendored `main` (beside D587's
`3b640db`, unpushed until then) and from there into `geng`. One conflict: the
fork splits a signature's segments at `=>` as at `->` (D116), so the one-pass
`segmentsBrokenAtArrow` closes a segment at `isSegmentArrow`.

### D594 · Every collecting loop in the fork's parser keeps an `Array.Builder`

*Reversed 2026-10-25 by D927 (`m4-own.md` §OW10): since D703 a push onto the
newest array writes in place, so the loops and the comments are `Array`s
again, which a backtracking parser may share under D922; the second rule
below still holds for an array.*

Each `Parser.loop` in `Compiler.Parse.*` that collects its results keeps an
`Array.Builder` and makes it an `Array` once, when the loop ends: the
declarations, imports, operators and exposing list of a module; list and
record literals and record updates, `when` and `if` branches, `let`
definitions and arguments; type parameters, variants, type arguments, record
type fields and the fork's constraints; record and array patterns; and the
fork's own derive list, extern names and impls, and class and instance
members. Left as they were: the segments of one qualified name
(`Variable`), and the arguments of one call, which `argOrOperatorLoop` keeps
in a record it reads before the loop ends.

Two rules make it linear and not merely correct. **A conversion runs only
when its branch has matched**: `Parser.succeed (Parser.Done (Builder.toArray
b))` evaluates its argument when the `oneOf` is built, on every pass, and the
next push then copies the builder; stock's patch measured written that way
took 9.7 s at 40,000 declarations, against 3.8 for stock and 0.9 lazily.
**A push runs only behind the token that selects it**: `Pattern.recordInnerLoop`
pushed in every alternative's `Parser.succeed`, so each moved behind its `,`
or `}`.

The trees parse as before: `gren-format --pre-ast` built by the fork, before
and after, gives the same AST on all 1,851 `.geng` files in this repository
and its vendored trees, and the same error on the 19 that do not parse.

**Upstream** (`docs/upstream/compiler-common-parser-loops-are-quadratic.md`,
not filed, for Gilbert's review): stock 3.0.0 parses 80,000 declarations in
14.5 s and a list of 80,000 in 13.8 s; with the same change as a patch,
`builder.patch` in the reproduction, 1.7 and 1.3 s, and `--pre-ast` matches
3.0.0's on 5,383 `.gren` files (38 overflow the stack under both). Nobody has
reported it: no `compiler-common` issue mentions it, and upstream `main` is
the fork's base, `11ef95a`.

### `--optimize` is not needed

Stock Gren's debug build boxes every `Char` as a `String` and compares one with
structural equality, so Gilbert's `gren-format` went 2.5-6× faster with
`--optimize`. Geng's JavaScript is emitted from Core and does neither: the
front end's bundle has no `_Utils_chr` and no `_Utils_eq`. The fork's
`gren-format` with `--optimize` formats `MakeRenderBox.geng` in 0.73 s
against 0.77, with the same output. Neither it nor the front end changes.

### D592 · What is allocated old counts toward the nursery's budget

Natively, before D591 and D594, `geng fmt` of `Wide10000` peaked at 3.6-6.6 GB
where node needed 300 MB. The cause is the nursery's, not the formatter's: a
fold that grows an array with `pushLast` makes, each step, a small record in
the nursery and a copy of the array, once it is past 4,000 elements, in
Boehm. The chunks in use are Boehm's roots until a minor collection
(§MM12), so every copy a dead record points at is live to a full collection,
and a minor collection ran only once 4 MB of *young* objects had been
allocated, which 10,000 such records are a tenth of. Boehm then sized its
heap by what it had found live: at its 47th collection, 2.36 GB of a 7.2 GB
heap, 550 MB once that collection had run. A probe, one fold of 10,000 pushes,
shows it alone: with a `{ n, out }` accumulator it peaks at 76 MB, every byte
of the 66 MB of copies, and no full collection frees anything; with the bare
array, 6 MB; without the nursery (`-DGENG_NO_NURSERY`), 3.8 MB.

`geng_alloc_slow` now counts the bytes it allocates in Boehm, blocks too large
for a chunk and `ANY` objects, and runs a minor collection before the next one
once they pass the budget. This is §AR11's third idea, "a minor collection
before a full one", in the form the case asked for; it is a rule of §MM12's
now. The same C linked against each runtime, best wall time of one run, 16 GB
and 600 s allowed:

| input | old trees, old runtime | old trees, D592 | D591 and D594, old runtime | D591, D594 and D592 |
|---|--:|--:|--:|--:|
| `Wide10000` | 8.50 s, 3,514 MB | 7.35 s, 199 MB | 0.33 s, 87 MB | 0.34 s, 87 MB |
| `Wide20000` | 31.89 s, 14,180 MB | 28.06 s, 408 MB | 0.68 s, 147 MB | 0.68 s, 147 MB |
| `List20000` | 14.58 s, 6,517 MB | 12.83 s, 180 MB | 0.29 s, 62 MB | 0.28 s, 62 MB |
| `List40000` | not done in 600 s | 51.90 s, 270 MB | 0.57 s, 103 MB | 0.56 s, 103 MB |
| `real` | 1.17 s, 54 MB | 1.18 s, 60 MB | 1.20 s, 52 MB | 1.13 s, 60 MB |

`bench/memory`'s ten programs, each one's C linked against both runtimes,
best of five, move by no more than their noise (the self-compile 0.77 s and
0.79, 18 more minor collections; `undo` 1.19 and 1.20; `fmt` 1.14 and 1.15,
58 MB both). §AR6's 10,000-element array, a bare fold, goes from 15.40 s to
10.87 natively (node 41.10), since its copies are made between minor
collections that now run.

### D593 · The inliner types an inlined body's tails by the call

Built natively, the merged `CommentBox` did not compile: the C backend
switched on a pointer, `case ((void *) INT32_C(0))`, for

```geng
when Array.get at pieces is
    Just (ItemBox b) -> b
    _ -> B.blankLine
```

`Core.Pass.Mono` makes one `Array.get` for every pointer, answering
`Maybe $P`, and `Core.Pass.Inline` opens it at a call typed `Maybe
PairedPiece`. `bindAll` refined the inlined body's own type by the call's
(D498, D503) but not its tails, so when a later pass floated the body's
`let`s out of the `when`, the `case` left was bound as a `Maybe $P`, the case
pass typed `Just`'s field `$P` from it, and `Geng.C.Low`, finding no data
type, switched on the value. `refineTails` refines the type of each tail of
the body too: a `let`'s and a join's body, a `case`'s alternatives and
fallback. The fork compiled the same twenty lines wrongly before today's
changes; nothing in the corpus or the self-compile had matched a constructor
through an inlined shape copy. `accept/case-through-shape-copy` holds it on
every target, for a custom type, an enum and a `Result` through `Array.get`.

### Where `geng fmt` stands

`bench/native-fmt` over the two large inputs, best of three, with everything
above built (`run.py` now reads the front end's "1 file already formatted.",
which it had only ever seen plural):

| input | clang | gcc | node | `geng fmt` |
|---|--:|--:|--:|--:|
| `Wide20000`, whole | 0.71 s, 147 MB | 0.74 s, 129 MB | 2.71 s, 354 MB | 2.75 s, 492 MB |
| `List40000`, whole | 0.59 s, 102 MB | 0.66 s, 96 MB | 2.09 s, 293 MB | 2.07 s, 274 MB |

Before, the node driver took 32.0 s on `Wide20000` and 63.5 s on
`List40000`; natively `Wide20000` did not finish in 900 s under 16 GB, and
`List40000` did not with clang and took 353 s and 16.6 GB with gcc.
