# M3 · Memory natively: a survey (D525)

Status: **survey, written 2026-10-01, before any code in the runtime or the
backend.** This is D525's survey (`m3-native.md` §NA38): reference counting
with reuse, D518's transient and a nursery of our own in front of Boehm,
measured over programs that do real data-structure work, beside today's Boehm
and node. Every figure was measured on Linux 6.8.0, on an AMD Ryzen 7 8845HS
(16 threads), natively under clang 21 at `-O2` with Boehm 8.2.12 as D520–D523
left it, and node v22.23.2. The fork was at `76187196` and `core` at
`6f844ba`. The programs are in `bench/memory/`. As with the other surveys,
these sections stay as written when the work lands below them.

Governing decisions: **D488** (Boehm behind `geng_alloc`), **D5** (no
reference counting), **D518** (update in place where a backend can mutate),
**D520**–**D523** (Boehm's divisor, interior pointers off, flat constructors,
packed structs), **D525** (this survey), `core.md` **C7** (no complexity
contract from reuse), and `DESIGN.md` §4.3c (the `geng_alloc()` seam).

---

## MM1 · What was asked, and what was found

| found | § |
|---|---|
| **Memory management is half to five sixths of every native program's time.** The same C with allocation an inline pointer bump into an arena never collected runs `map_sum` in 0.65 s where Boehm takes 1.32, the self-compile in 0.46 s where it takes 2.82, and `geng fmt` in 0.93 where it takes 3.57. The program itself is fast; Boehm is what is slow | MM3 |
| **On six programs of seven native is already ahead of node**, and on the self-compile and `geng fmt` the bump arena would be 5× and 4.5× ahead. The self-compile is 2.81 s natively and 2.33 on node | MM3 |
| **Most objects die young.** With a 4 MB nursery, `geng fmt` would promote 3.5% of what it allocates, `map_sum` 6%, `word_count` 9%, the self-compile 7–12%. A cache of 500,000 entries updated at random promotes 20%; `Records`, whose working set is a 200,000-element pipeline, 61% until the nursery is bigger than it; an undo history that keeps every version, all of it | MM4 |
| **D518's `Dict` transient reaches the `Dict` programs and almost nothing else**: `Dict` makes 85–97% of the bytes of `map_sum`, `word_count`, `Cache` and `Undo`, 6% of the self-compile's, and none of `geng fmt`'s, where arrays are 31% and the parser most of the rest | MM4 |
| Boehm's own generational mode, on dirty bits the program reports rather than page protection, is **twice as slow**: allocation takes Boehm's lock. And it needs the barriers it was not given: the self-compile and `geng fmt` crash without them | MM5 |
| By hand, over core's `Dict` in C: on `map_sum` the **three arms land together**, 0.61–0.83 s against 1.37 persistent. On `Cache` the **transient is fastest** (1.11 s), reference counting 1.7–2.1, the nursery 2.33. On `Undo`, where every version is kept, **the nursery is the slowest** (1.51 s, copying everything once), reference counting 0.69 and Boehm 0.84 | MM6 |
| A copying collector needs every object's layout. A header word on every object costs **19–33% more bytes and 9–22% more time** over the bump arena | MM3, MM7 |

---

## MM2 · The programs

D525 names four and asks for more "each one added for a pattern the others
lack". Three are added, in `bench/memory/src/`:

| program | what | why |
|---|---|---|
| `map_sum` | `bench/js-languages`' `MapSum`: 20 rounds of 200,000 `Int` keys set into an empty `Dict`, then folded | one `Dict` built from nothing in a loop |
| `word_count` | `WordCount`: 200,000 words counted 20 times into a `Dict String Int` | the same with `String` keys and `update` |
| `cache` | **new.** 500,000 entries, then 3,000,000 `update`s at keys spread over them | a long-running process whose live data stays large |
| `undo` | **new.** 1,000,000 `set`s to up to 100,000 keys, every version kept in a list, then every thousandth asked for a key | old versions kept: where reuse cannot fire and everything survives |
| `records` | **new.** 20 rounds of `Array` work over 200,000 records: built, mapped, filtered, sorted, folded | arrays and records, no `Dict` |
| `self` | `bench/native-self`: the C backend over its own 85-file stage | many structures of many shapes, some kept |
| `fmt` | `bench/native-fmt`: `geng fmt --check` over `core`'s and the compiler's 75 files | a parser and a pretty-printer: everything dies young |

D525's two other patterns, a `Dict` shared between closures and `Array`
updates without a transient, are not separate programs: the first is
`undo`'s question (a version used twice), and the second is C7's, whose
answer is the transient a program already writes.

Each program's answer is held to node's before it is timed, and the
self-compile's C to node's byte for byte.

## MM3 · Where native time goes today, and the ceiling

`bench/memory/run.py` builds each program as `geng make` does and compiles the
same C again against `runtime/mem.c`, which stands in front of the runtime's
allocator. `stock` is the program as `geng make` made it, `m4` the same with
`GC_MARKERS=4`, `bump` every allocation an inline pointer bump into one arena
that is never collected, and `bumph` the same with a header word written
before every object. Best of three by wall time; for `self` and `fmt` the time
is the driver's own clock, after it has read its input:

| s | node | stock | `m4` | `bump` | `bumph` | memory's share |
|---|---:|---:|---:|---:|---:|---:|
| `map_sum` | 1.43 | **1.31** | 1.26 | 0.65 | 0.76 | 51% |
| `word_count` | 2.61 | **2.42** | 2.25 | 0.81 | 0.90 | 67% |
| `cache` | 4.13 | **4.06** | 3.20 | 1.65 | 1.84 | 59% |
| `undo` | 3.23 | **1.05** | 1.22 | 0.33 | 0.36 | 68% |
| `records` | 1.24 | **0.86** | 0.84 | 0.27 | 0.33 | 69% |
| `self` | **2.33** | 2.81 | 1.92 | 0.46 | 0.51 | 84% |
| `fmt` | 4.17 | **3.45** | 3.19 | 0.93 | 1.06 | 74% |

"Memory's share" is what `bump` takes off the rebuilt `boehm` control, which
is within 0.03 s of `stock` on every row but `fmt` (3.57). What the programs
allocate, and the CPU and memory each column used:

| | MB allocated | collections | user CPU s, node / stock / `bump` | peak RSS MB, node / stock |
|---|---:|---:|---|---|
| `map_sum` | 2,608 | 71 | 1.80 / 1.25 / 0.52 | 221 / 51 |
| `word_count` | 3,119 | 162 | 2.67 / 2.36 / 0.64 | 187 / 51 |
| `cache` | 3,065 | 90 | 6.28 / 4.00 / 1.48 | 354 / 81 |
| `undo` | 535 | 7 | 3.13 / 0.83 / 0.29 | 1,227 / 563 |
| `records` | 1,408 | 64 | 1.43 / 0.82 / 0.18 | 233 / 42 |
| `self` | 2,820 | 97 | 3.70 / 2.73 / 0.33 | 260 / 237 |
| `fmt` | 6,591 | 439 | 6.87 / 3.38 / 0.63 | 215 / 56 |

What it says:

- **Native is ahead of node on every program but the self-compile**, and
  `undo` by three times: node's scavenger copies a history that never dies
  (below). `map_sum` was 4.5× node at §NA32 and 1.2× at §NA37; it is 0.92×
  now.
- **The bump arena is not a collector and is not quite a ceiling.** It never
  reuses memory, so it streams through 2.6–6.6 GB of fresh lines and pages
  (its `sys` time, 0.1–0.3 s, is the kernel's, mostly on huge pages). A
  nursery that reuses a few cache-sized megabytes can beat it, and on
  `map_sum` the model does (MM6). With the arena faulted in before the program
  starts, the self-compile's own clock reads 0.38 s and `geng fmt`'s 0.68
  (one run each). What it bounds is everything a collector does beyond
  handing out memory.
- **Boehm's cost is not only collecting.** `GC_DONT_GC=1` (`nogc`), Boehm
  allocating with no collection at all, takes 3.07 s of user CPU on `fmt`
  against 3.49 for Boehm as built and 0.63 for the arena: Boehm's allocation
  path, a call through the PLT, the thread-local lookup and the free lists it
  builds by walking new blocks, is most of the cost on a program whose
  objects all die. `perf` agreed in §OS21 (allocating 37%, marking 20%,
  sweeping 13%).
- **Four markers** take 0.3–0.9 s off `cache`, `self` and `fmt` at more CPU
  (the register's item, §NA38.1), and make `undo` slower (1.05 → 1.22).
- **A header word** on every object, which a copying nursery needs to find an
  object's size and pointers, adds 19% (`self`) to 33% (`cache`, `records`)
  to what is allocated, and 0.03–0.19 s over the arena.

node's own collector, by `--trace-gc`:

| | scavenges | ms | mark-compacts | ms |
|---|---:|---:|---:|---:|
| `map_sum` | 375 | 328 | 3 | 28 |
| `word_count` | 388 | 327 | 2 | 11 |
| `cache` | 564 | 950 | 5 | 56 |
| `undo` | 152 | **2,331** | 3 | 376 |
| `records` | 207 | 423 | 8 | 41 |
| `self` | 500 | 366 | 3 | 34 |
| `fmt` | 1,269 | 704 | 6 | 19 |

`undo` is the generational collector's worst case at scale: everything young
survives, and copying it out of the nursery is 2.3 s of a 3.2 s run.

## MM4 · How long objects live, and who makes them

The `census` variant is Boehm with a collection forced every 128 KB to 1 MB
of allocation, about one allocation in 1,024 followed by a disappearing link,
and every allocation counted by the function it returned to. An object
survives a nursery of size S if it is still reachable at the first multiple
of S after its birth; its death is known only to within the census's
interval, and is taken as spread evenly over it. Reachability is Boehm's,
with the stacks scanned conservatively, as a mostly-copying nursery would
scan them too. Share of allocated bytes that a nursery of each size would
promote:

| | interval | 1 MB | 4 MB | 16 MB | 64 MB | alive at exit |
|---|---:|---:|---:|---:|---:|---:|
| `map_sum` | 128 KB | 8.2% | 6.1% | 5.3% | 4.3% | 0.2% |
| `word_count` | 128 KB | 16.2% | 9.4% | 5.8% | 4.9% | 0.2% |
| `cache` | 256 KB | 26.7% | 19.5% | 13.4% | 8.2% | 0.7% |
| `undo` | 1 MB | 99.1% | 99.1% | 99.1% | 99.1% | 99.1% |
| `records` | 256 KB | 62.1% | 60.6% | 59.9% | 2.0% | 0.1% |
| `self` | 512 KB | 13.1–17.9% | 6.5–11.8% | 3.9–4.6% | 2.7–2.8% | 1.6% |
| `fmt` | 256 KB | 7.3% | 3.5% | 1.8% | 0.8% | 0.0% |

`self` is given as the range of two censuses of the same program, whose
binaries differed only in `mem.c`: a stale pointer on the stack keeps
something alive in one and not the other, which is what conservative stack
scanning does, and which a real nursery would see too.

- **`map_sum`'s floor is its tree.** Each round's final tree, 6.4 MB, lives
  for the whole round, and 20 of them are 4.9% of what is allocated.
- **`cache` promotes the leaves.** An update at a random key copies a path;
  the nodes near the root die at the next update and the ones near the leaf
  live until another update reaches them, which at 3,000,000 updates over
  500,000 keys is long.
- **`records` is a working set**: a stage of the pipeline holds the whole
  array, 200,000 records of 24 bytes and the 1.6 MB array, until the next
  stage has built its own. Anything under that size promotes all of it.
  Large arrays are the obvious objects to allocate old.
- **`undo` promotes everything** and is where a nursery only adds a copy.

**Sizes.** `fmt` is 39% 16-byte and 32% 24-byte objects by count; `map_sum`
99% 32-byte nodes; the self-compile has the most pointer-free bytes (36%,
strings and the bytes it reads).

**Who allocates, by bytes:**

| | |
|---|---|
| `map_sum` | `Dict.balance` 92%, `Dict.setHelp` 5% |
| `word_count` | `Dict.balance` 55%, `Dict.updateHelp` 30%, the program's own closure 8% |
| `cache` | `Dict.balance` 64%, `Dict.updateHelp` 32% |
| `undo` | `Dict` 96% |
| `records` | the program's records 68%, `Array.map` 14%, arrays 11% |
| `self` | arrays 26%, `Print.stmt`'s steps 12%, the rest of `Print` 11%, `String` 10%, `V7` 9%, **`Dict` 6%**, `Wire` 6%, `Protobuf.Decode` 5% |
| `fmt` | **arrays 31%**, `String.Parser.Advanced` 28%, `Parse.Space` 15%, the formatter's trees 5%, `Array.Builder` 3%; **`Dict` none** |

So D518's first case, a `Dict` threaded through a loop, can reach at most
6% of the self-compile's bytes and none of `geng fmt`'s; §NA33.2's first
question, whether the analysis fires where it matters, has its upper bound
before any loop is counted. Arrays are a quarter to a third of both large
programs' bytes, which is §NA33.2's fifth item (`Array.set` and pushes on a
dead array) and a question of its own: `geng_array_alloc` is not attributed
to its callers here.

## MM5 · Boehm's own generational mode

§NA38.1 measured Boehm's generational mode on page protection as 2.3× slower.
Its manual mode (`GC_set_manual_vdb_allowed`) takes the program's word for
which objects were written, which is nearly free in Geng: an object is
written only while it is built, so nothing old points at anything young
except through the few writes MM7 lists. `gen` is that mode with nothing
reported at all:

| s | `map_sum` | `word_count` | `cache` | `undo` | `records` | `self` | `fmt` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Boehm | 1.32 | 2.45 | 4.03 | 1.04 | 0.87 | 2.82 | 3.57 |
| `gen` | 2.59 | 3.95 | 5.49 | 1.84 | 1.74 | crashed | crashed |

It marks less (a collection on `map_sum` marks from about ten dirty pages),
but incremental mode sends every allocation through Boehm's locked path:
`perf` puts 15% in `pthread_mutex_trylock` and the unlock and 17% in
`GC_generic_malloc_many` and `GC_generic_malloc`, where Boehm as built
allocates from thread-local free lists. And the self-compile (one run in two)
and `geng fmt` (every run) crash, since writes through a transient and the
scheduler's structures are not reported. It is not one of the arms.

## MM6 · The three arms on one structure, by hand

`bench/memory/model/dict.c` is core's `Dict`, `setHelp`, `balance` and `set`
node for node, laid out as the C backend lays it out (a 32-byte node: tag,
key, value and colour, then the children), under five ways of managing it.
`persistent` is what the emitted C does, and on `map_sum` it takes 1.37 s
where the program takes 1.31, of which building the text and starting
(`Base`) are 0.06. `transient` is
D518 with an owner stamped in the tag word's unused bits: a node with the
loop's owner is written in place, any other copied once and stamped. `rc` is
Perceus: a count in the same unused bits, a cell whose count is one reused
for the node built from it, any other's children counted up and the node
down, freed nodes on a free list. `nursery` is §NA38.2's: a 4 MB nursery,
Cheney's copy into Boehm, minor collections between two updates, where the
roots are exactly the program's. Best of three, ms, with what each allocated:

| | `persistent` | `bump` | `transient` | `rc` | `nursery` |
|---|---:|---:|---:|---:|---:|
| `map_sum` | 1,373 | 749 | 659 (122 MB) | 613–829 (122 MB) | **628** (120 MB promoted) |
| `cache` | 3,247 | 1,715 | **1,109** (23 MB) | 1,711–2,129 (15 MB) | 2,330 (502 MB promoted) |
| `undo` | 841 | 288 | does not fire | **692** | 1,510 (478 MB promoted) |

`rc` is given as a range over two placements of the same cells, from
`malloc` and from huge pages, and the range is real: on `cache` it executes
the same instructions as `transient` (7.1 G and 7.2 G) at 3.7× the cache
misses. The transient's first touch of a node copies it, so the nodes on a
path that `cache` keeps walking end up next to each other; reference
counting reuses each cell where the build left it. Copying collectors get
that locality for free and so does the transient, by accident.

What it says, for the programs MM4 says it can reach:

- **On a `Dict` built from nothing, the arms tie**, at about half of today's
  time, and the nursery, the one arm that changes nothing in the program,
  ties with the two that remove 95% of the allocation.
- **On a large live `Dict` updated in place, the transient wins** by 1.1 s
  over the nursery: the nursery promotes the leaves (MM4) and Boehm still
  marks the tree to free the ones it replaced.
- **When versions are kept, the nursery is the worst**, as node is on the
  same program (MM3): everything is copied once. Reference counting pays a
  count up and down per node copied and still beats Boehm, which marks the
  history only five times.
- **The transient and reference counting need the same thing from the
  layout**: the constructor's 32-bit tag has 30 bits nobody uses, and either
  the owner or the count fits in them, so neither costs a word a node
  natively. On JavaScript, an owner is a property added to every node
  object.

## MM7 · What each arm would cost to build

**A nursery** (§NA38.2), in front of Boehm, mostly copying:

- **Layouts.** A copy needs the size and the pointers of every object.
  Arrays and `geng_bytes` say theirs; a constructor has a tag but tags are
  per type, and a record and a closure's environment say nothing. A header
  word is the simple answer and costs MM3's 19–33% of bytes; a layout number
  in a constructor's spare tag bits, with headers only where there is no tag,
  is the cheaper one. `Low` knows every layout either way.
- **The writes that need a barrier**, counted in the emitted C of the two
  large programs and in the runtime: pointer writes through an `Array`
  transient (25 call sites in the self-compile, 73 in `geng fmt`, one in
  `map_sum`); a recursive group's closures tied after they are allocated
  (none in either program as emitted, since the passes lift them); and the
  scheduler's own structures in `geng_rt.c` (about 120 stores), which could
  instead be allocated old. Strings' appends write pointer-free bytes and
  need none. MM5's crashes are what a missed one does.
- **Views** (D521): a `String` or `Bytes` view carries its block; copying a
  block means rewriting `data` from `block` and an offset. Large buffers and
  large arrays (`records`' 1.6 MB) should be allocated old.
- **Rows** holding a young pointer across an allocation are safe on the C
  stack, which is scanned and pins, and nowhere else: `ffi.md` would need the
  rule.
- **Threads**: a value sent to another thread is promoted first (§N7).
- **The stack** is scanned conservatively and a young object it points at is
  pinned where it is; MM4's census sees what that keeps alive.
- **`geng-c-gc`** gains a mode that forces a minor collection every N
  allocations, as D521's holds the corpus to a full one.

**D518's transient**: §NA33.2's analysis (a value that does not escape the
loop), `core` functions with an in-place twin (`setT`), and the owner in the
tag. It also serves JavaScript. MM4 bounds what it reaches.

**Reference counting with reuse** reopens D5 and changes every emitted
function: a count up wherever a pointer is copied and down wherever one dies,
a free list instead of a bump, and a drop that walks what it frees. A
recursive group of closures is a cycle, which counting never frees. On the
programs that do not reuse (`fmt`, most of `self`) it would pay all of that
for nothing a nursery does not do better, and the one row where it leads,
`undo`, is a row where Boehm already beats node by three times.

## MM8 · What was not measured

- **No arm was built in the runtime.** The nursery's cost on `self` and `fmt`
  is arithmetic from the census and the arena, not a run. The model's `undo`
  promotes 478 MB in 1.2 s more than the arena takes, about 0.4 GB a second
  with each copy a Boehm allocation and Boehm's old collections included. At
  that rate a 4 MB nursery's 229 MB (`fmt`) and 180–330 MB (`self`) are
  0.6 s and 0.45–0.8 s on top of the arena's 0.93 and 0.46: about 1.5 s for
  `fmt` (Boehm 3.57, node 4.17) and 0.9–1.3 s for `self` (2.81, node 2.33),
  with Boehm collecting a tenth as often or less.
- **Reference counting on `self` and `fmt`**, which needs the counts in
  every emitted function, and so a backend of its own.
- **Whether D518's analysis fires** on the loops MM4 says it could reach
  (§NA33.2's first question); only the bound is measured.
- **`word_count` and `records` in the model**: the model has `Int` keys only.
- **The BEAM**, whose processes each have a generational heap already (D518).

## MM9 · For Gilbert

1. **The nursery first.** It is the only arm that moves `geng fmt` and the
   self-compile, where memory management is 74% and 84% of the time, and it
   ties the other two on a `Dict` built from nothing without the program
   changing. *Leaning: build it as a prototype in the runtime and `Low`, with
   Boehm as the old generation, and measure it on these seven programs before
   anything is decided about keeping it; `undo` is the row to watch.*
2. **How an object says its layout.** *Leaning: a header word in the
   prototype, since it is the simplest thing that is correct, with MM3's
   header cost as the price to beat; a layout number in the tag's spare bits
   as the refinement once the prototype measures.*
3. **D518's transient second.** It wins `cache` by a second over the nursery
   and helps node too, and MM4 says it reaches `Dict` programs only.
   *Leaning: §NA33.2's survey after the nursery, with the nursery as its
   baseline rather than today's Boehm.*
4. **Reference counting with reuse not taken.** *Leaning: the register's item
   is closed as measured: it ties on `map_sum`, loses to the transient on
   `cache`, would pay its counts on every other program, cannot free a
   recursive group of closures, and reopens D5.*
5. **Parallel marking now?** `GC_MARKERS=4` takes the self-compile from 2.81 s
   to 1.92, under node's 2.33, at more CPU, and costs `undo` 0.17 s.
   *Leaning: not now. A nursery takes most marking away, and what is left
   decides whether more markers pay; it stays in the register beside these
   numbers.*

### MM9.1 · The order, if the leanings are taken

1. `Low` writes a header word before every object it allocates, and the
   runtime before its own; nothing reads it yet. Measured alone: MM3's
   `bumph` column says what to expect.
2. A nursery in `geng.c` behind `geng_alloc`, inline in the emitted C, Boehm
   as the old generation, the stack scanned conservatively and pinning, the
   barrier at MM7's writes, large objects allocated old.
   `geng-c-gc` forces minor collections.
3. The seven programs again, beside this survey's numbers.
4. D518's survey (§NA33.2), over the nursery.

## MM10 · The decisions, 2026-10-01

Gilbert took every leaning of §MM9:

- **D554 · A nursery prototype first**, in the runtime and `Low`, with Boehm
  as the old generation, measured on the seven programs before anything is
  decided about keeping it. `undo`, where everything survives, is the row to
  watch. §MM9.1 is the order.
- **D555 · An object says its layout in a header word**, in the prototype.
  §MM3's `bumph` cost, 19–33% more bytes, is the price a layout number in a
  constructor's spare tag bits has to beat once the prototype measures.
- **D556 · D518's transient second**: §NA33.2's survey after the nursery, with
  the nursery as its baseline rather than today's Boehm.
- **D557 · Reference counting with reuse is not taken.** It ties on
  `map_sum`, loses to the transient on `cache`, would pay its counts on every
  other program, cannot free a recursive group of closures, and would reopen
  D5. The register's item is closed as measured.
- **D558 · Parallel marking not now.** A nursery takes most marking away, and
  what is left decides whether more markers pay; the register's item stays
  open beside §MM3's numbers.

## MM11 · The header word (D559), and why Boehm's objects do not keep it (D560)

§MM9.1's first step: every allocation says what it is. **D559** is the
format. One 64-bit word whose low three bits are the kind:

| kind | what | the rest of the word |
|---|---|---|
| `WORDS` | a record, a constructor, a closure, a partial application, a row's environment | bits 3–15 the size in words; bit 16 + i set when word i is a pointer (48 words) |
| `RAW` | no pointer: a string's buffer, a C string, a handle | the size in bytes |
| `ARRAY` | a `geng_array` | nothing: its own header says its size and whether its items are pointers |
| `BYTES` | a `geng_bytes`, with any bytes it holds inline | the size in bytes; `data`, `buffer` and `block` are the pointers, and `data` may point into the object itself |
| `LAYOUT` | a struct too wide for `WORDS`' map | the address of a static table: the size, the number of pointers, their offsets |
| `ANY` | the scheduler's structures and a row's own | the size in bytes; any word may be a pointer, and §MM7 allocates these old |

**Where it is written.** `Print` gives each of its six allocation sites (a
record's and a constructor's maker, a closure's, a partial application's, a
row's environment, and a record update) a header built in C from `sizeof` and
`offsetof`, so the layout stays the C compiler's and `Print` works none of it
out: `GENG_HEADER_WORDS(struct T) | GENG_HEADER_POINTER(struct T, f2) | …`,
a constant. The pointers are the members whose shape is `P`. A struct of more
than 45 members (three words may come before them) gets a `LAYOUT` table
instead, and one holding a slot, whose shape only the slot knows, is `ANY`.
The runtime passes one at its 47 sites (`geng_bytes` `BYTES`, a string's
buffer `RAW`, a transient `WORDS`, the scheduler's structures `ANY`), as do
`os`'s 20 rows and `core`'s two in `geng_core_time.c`, whose clock text is
`BYTES` and whose ticker is `ANY`.

**How it is held.** Nothing reads a header yet, so `geng-c-gc` (D521) now
allocates each object by its header: Boehm's typed allocation, with the
header's map as the descriptor, so the collector scans only the words the
header says are pointers. A header that leaves a pointer out has what it
points at freed under the corpus's collection every thousand allocations.
It bites:

- with every constructor's header naming no pointer, 21 corpus cases fail
  under `geng-c-gc` and pass under `geng-c`;
- with every `LAYOUT` table listing no pointer, **`accept/gc-wide-layouts`**,
  new, segfaults under `geng-c-gc`. It keeps a 50-field record (25 of them
  strings), a constructor laid out flat over it (D522), a closure capturing
  50 strings and an update of the record in arrays while the heap is
  collected, and reads them afterwards; its C has a table for each of the
  three, at four sites. It passes on all eleven targets.

A header naming a word that is not a pointer would mislead a copier, not
Boehm, and cannot be caught this way; it is ruled out by construction, since
only a `P` member is named.

**What storing it cost.** First built as §MM9.1 wrote it: the header stored
in the word before every object, Boehm's object a word longer. Over the
seven programs (`bench/memory`, `stock`, best of three, seconds; the
self-compile and `geng fmt` by their own clocks; before is HEAD, run the same
day, node within 4% across the two runs):

| | before | header stored | | MB allocated | peak RSS MB |
|---|---:|---:|---:|---|---|
| `map_sum` | 1.36 | 1.58 | +16% | 2,608 → 3,258 | 51 → 60 |
| `word_count` | 2.62 | 2.50 | −5% | 3,119 → 4,049 | 51 → 60 |
| `cache` | 4.34 | 5.57 | +28% | 3,065 → 4,082 | 73 → 124 |
| `undo` | 1.12 | 1.79 | +60% | 535 → 671 | 563 → 829 |
| `records` | 0.89 | 1.03 | +16% | 1,408 → 1,872 | 42 → 51 |
| `self` | 3.14 | 3.55 | +13% | 2,893 → 3,407 | 239 → 289 |
| `fmt` | 3.73 | 4.09 | +10% | 6,608 → 8,416 | 56 → 73 |

The bytes are §MM3's 18–33%; the time is not `bumph`'s 5–15% over the arena,
which §MM9.1 said to expect. Boehm rounds an object to 16 bytes, so a
32-byte `Dict` node becomes 40 and is allocated 48, and the programs with a
large live heap (`cache`, `undo`) mark the larger objects at every
collection. (`word_count`'s −5% was not looked into; the run was otherwise
level with node.)

**D560 · Boehm's objects do not store the header.** Every site computes and
passes it, a constant, and `geng-c-gc` allocates by it, but `geng_alloc`
gives Boehm the bytes asked for and nothing more. Only a copying nursery
needs a stored header, and only for its own objects: Boehm moves nothing, so
an object the nursery promotes into Boehm can be copied there without one.
Step 2 stores it in the nursery, and the price is `bumph`'s, there. Taken by
Gilbert, 2026-10-01, over storing it everywhere until the nursery exists.

As built, the seven programs are where they were: `stock` over node, best of
three, at HEAD and with D560 (the second run's machine 6–8% quicker on node,
so the ratio is the comparison):

| `stock` ÷ node | HEAD | D560 |
|---|---:|---:|
| `map_sum` | 0.88 | 0.91 |
| `word_count` | 0.95 | 0.94 |
| `cache` | 0.98 | 0.98 |
| `undo` | 0.31 | 0.32 |
| `records` | 0.65 | 0.66 |
| `self` | 1.28 | 1.25 |
| `fmt` | 0.83 | 0.81 |

Peak memory is the same but for the self-compile's, 239 MB to 247.
`bench/memory`'s `bumph` now stores the header the program passes, as a
nursery would, where it stored only a size.

## MM12 · The nursery (D561, D562)

§MM9.1's second step: a nursery in front of Boehm, Boehm its old generation,
in `geng.c` behind `geng_alloc`, the allocation inline in `geng.h`. Nothing in
`Low` or `Print` changed: every site already hands `geng_alloc` its header
(D559), which is all a copy needs.

### D561 · How it is built

- **Allocation** is a bump through the current chunk, the header word stored
  before the object, inline at every site. A chunk is 32 KB (D562) of a 512 MB
  reservation; a cycle takes free chunks one at a time until it has taken its
  budget, 4 MB unless `GENG_NURSERY` says otherwise, and then collects. Objects
  never cross into the next chunk, so a chunk is walkable from its start.
- **What is old from the start**: anything larger than a chunk, and every
  `ANY` object (the scheduler's, and a row's), whose words no header
  describes. An old object that may hold pointers is scanned at the next
  collection, by which time it is built; *that was false (review-2026-11-21
  N1, corrected 2026-11-21): a fill that allocates, an array literal of
  records or `Os.Directory.list`'s names, can start the next collection in
  the middle, and every young pointer stored after it was in an old object
  nothing remembered. Each pointer store into an array being filled is now
  followed by `geng_write_barrier`, in the C backend's array literals and in
  `os`' C; `corpus/accept/large-pointer-literal` holds 4,200 records, built
  from Python's `",\n".join('    { a = %d, b = "s%d" }' % (i, i) for i in
  range(4200))`; and the review's 6,000-row program, which corrupted the
  heap, answers right on every run.* An `ANY` object is kept in a list of
  disappearing links Boehm clears when it frees one, and every collection
  scans each live one.
- **Boehm collects no more often than the budget** (D590, `m3-array.md`
  §AR11, added 2026-10-05): a full collection scans every chunk in use as a
  root, so wherever the budget is set, `GC_set_min_bytes_allocd` is set to it.
  Without it, a program whose blocks too large for a chunk all die kept
  Boehm's heap at 1.5 MB and collected every ~470 KB of them.
- **What is allocated old counts toward the budget** (D592, `m3-array.md`
  §AR13, added 2026-10-05): when the bytes allocated in Boehm since the last
  minor collection, blocks too large for a chunk and `ANY` objects, pass the
  budget, `geng_alloc_slow` runs a minor collection before it allocates the
  next one. The chunks in use are Boehm's roots until a minor collection, so
  an old block a dead young object points at lives until then. A fold that
  grows an array with `pushLast` allocates a record a step in the nursery and
  a copy a step in Boehm: 10,000 steps fill a tenth of the budget, so no minor
  collection ran, every copy stayed reachable from a dead record, and Boehm,
  sizing its heap by what it found live, grew it to 3.6 GB on `geng fmt` of a
  module of 10,000 declarations, where node needed 300 MB.
  `GENG_NURSERY_STATS` counts these collections as `old_minors`.
- **The roots are conservative and pin.** Every word of the program thread's
  stack and registers, of the program's own static data and of every live
  `ANY` object that falls in a chunk in use pins the object it falls in (a
  walk of the chunk's headers finds it). A pinned object stays where it is,
  and its chunk is kept for the next cycle with everything else in it made a
  filler. Pinning is what makes conservative stack scanning safe without a
  shadow stack, and what lets an object under construction stay young: a
  row, the scheduler or a primitive holding it in a local pins it.
- **The rest is copied** into Boehm without its header (D560), by its header,
  in Cheney's order, from the pinned objects, the slots the barrier
  remembered and the old objects remembered; a `String` or `Bytes` struct's
  `data` moves with whichever of itself, its `buffer` or its `block` it is in,
  so `block` is now always the start of its block and every struct sets all
  three. Copies of up to 256 bytes that may hold pointers come from lists
  `GC_malloc_many` fills a block at a time.
- **The barrier** is at one place: a pointer written through an `Array`
  transient (`tr_push`, `tr_set`), whose buffer may have been promoted while
  the loop ran. It remembers the slot when it put a young pointer in an old
  object. A recursive group's closures, which §MM7 also counted, are tied
  while a local holds them, so they are pinned and young. The scheduler's
  writes need none: its objects are `ANY`, scanned every collection.
- **An old array is remembered by its young slots** (D600, `m3-sweep.md`
  §SW13, added 2026-10-06): after the scan that follows its allocation or
  its promotion, each slot still young goes on the barrier's slot list, and
  the array is not remembered again. One young element had kept a large
  array to be scanned whole at every collection. The runtime allocates
  `empty_context` and `scope_run`'s scope old (`geng_alloc_old`), since a
  static or a C frame holds each while the program allocates.
- **What Boehm sees**: the objects in the chunks in use and the remembered
  lists, pushed as roots (`GC_set_push_other_roots`), so an old object only a
  young one points at is kept. Not a chunk's fillers, nor what is past the
  bump pointer in the chunk being allocated in, whose words are no object's
  (Dnene149, `m3-remset.md` §RS14, §RS15), and of each object only its
  pointers: not a string's bytes, a number array's items or a buffer's
  room (Dnene150, §RS17). An empty array's `data` points at no next
  object, since D521 adds no end byte (Dnene150).
- **A full collection runs after a minor**: Boehm is disabled inside a
  minor, collects when one ends if what remains of its room is less than
  that minor promoted, and an old allocation that makes one due runs a
  minor first when the nursery holds an eighth of Boehm's heap in use; so
  dead young objects and the nursery's lists are not a full collection's
  roots (Dnene151, `m3-remset.md` §RS18, §RS19).
- **The page of stack below the marking frame is zeroed** when Boehm starts
  marking, so the frames it builds to push the stacks hold no stale words
  from deeper calls that had returned (Dnene152, §RS20).
- **The budget follows the roots**: a collection scans the whole stack, so
  the next budget is at least the bytes of roots the last one scanned, which
  keeps a deep recursion from making every collection the depth of its
  stack.
- **The nursery's memory is not zeroed**, where Boehm's was: `str_append` no
  longer leaves `block` unset, a transient's buffer of pointers is zeroed past
  what it holds, and `geng_array_alloc` zeroes a pointer array's items for the
  `os` rows that fill one while allocating (`geng_array_alloc_unset` is the
  primitives', which write every item first). `str_append` makes its struct
  after its buffer, so that a collection in the buffer's allocation never sees
  it half built.
- **`-DGENG_NO_NURSERY`** builds the runtime as it was, every allocation
  Boehm's; `bench/memory` builds its variants that way.

### How it is held

`geng-c-gc` now collects the nursery before every 250th allocation and the
whole heap after every fourth of those. Free chunks are filled with a pointer
into the nursery that is to no object, and in that build every pointer a
collection follows is checked to be to an object's start, so a pointer field
left unset is a crash naming the object's header. It bites:

| broken on purpose | `geng-c-gc` | `geng-c` |
|---|---:|---:|
| none | pass | pass |
| `geng_array_alloc` not zeroing a pointer array (as first built) | 11 cases fail | pass |
| the barrier remembering nothing | 16 cases fail | pass |
| `ANY` objects not scanned | 11 cases fail (the scheduler's and `os`'s) | pass |

The headers are held as §MM11 held them, and now by the copy itself as well:
a header that leaves a pointer out leaves what it points at behind, to be
overwritten.

### D562 · A chunk is 32 KB

First built with 8 KB chunks, `geng fmt` sent 1.06 GB of its 6.6 GB straight
to Boehm as objects too large for a chunk (its parser's arrays and the
strings it builds), Boehm's heap grew to 176 MB where it had been 56, and
the free-space divisor did not bring it back (105 MB at 4, and slower).
Over the chunk's size, with each program's own C (best of three; the
self-compile and `geng fmt` by their own clocks):

| | 8 KB | 16 KB | **32 KB** | 64 KB |
|---|---:|---:|---:|---:|
| `map_sum` | 0.97 s | 0.97 | 0.97 | 0.98 |
| `word_count` | 1.04 | 1.00 | 1.06 | 1.08 |
| `cache` | 2.22 | 2.19 | 2.21 | 2.23 |
| `undo` | 1.44 | 1.44 | 1.43 | 1.45 |
| `records` | 0.57 | 0.55 | 0.53 | 0.61 |
| `self` | 892 ms, 213 MB | 790, 202 | 785, 184 | 849, 178 |
| `fmt` | 1,700 ms, 182 MB | 1,289, 101 | 1,272, 56 | 1,459, 56 |

At 32 KB `geng fmt` sends 32 MB to Boehm directly. A larger chunk pins more
with each pinned object and makes the walk that finds one longer; at 256 KB
`geng fmt` took 2.45 s.

### What it does to the seven programs

§MM9.1's third step. `bench/memory`, best of three by wall time, the
self-compile and `geng fmt` by their own clocks; `before` is the runtime
before the nursery (`-DGENG_NO_NURSERY`, the `boehm` column), run the same
day:

| s | node | before | nursery | ÷ node | `bump` (§MM3) | minors | promoted MB | Boehm's collections, before → nursery |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `map_sum` | 1.44 | 1.34 | **0.99** | 0.69 | 0.67 | 775 | 143 | 71 → 7 |
| `word_count` | 2.59 | 2.43 | **1.07** | 0.41 | 0.82 | 944 | 304 | 162 → 13 |
| `cache` | 4.13 | 4.02 | **2.21** | 0.54 | 1.64 | 973 | 626 | 90 → 22 |
| `undo` | 3.32 | **1.06** | 1.48 | 0.45 | 0.33 | 160 | 530 | 7 → 7 |
| `records` | 1.24 | 0.86 | **0.54** | 0.44 | 0.28 | 408 | 96 | 74 → 10 |
| `self` | 2.32 | 2.80 | **0.79** | 0.34 | 0.48 | 804 | 104 | 96 → 9 |
| `fmt` | 4.19 | 3.56 | **1.30** | 0.31 | 1.07 | 2,083 | 177 | 432 → 15 |

- **Native is ahead of node on all seven**, the self-compile by 2.9× and
  `geng fmt` by 3.2×, where before the self-compile was 1.2× slower than node.
- **The census was right about what survives**: `geng fmt` promotes 2.7% of
  its bytes (§MM4: 3.5% for a 4 MB nursery), `map_sum` 5.5% (6.1%), the
  self-compile 3.6%, below the census's 6.5–11.8%, since a copy is made only
  of what is reachable, where the census's stack kept some of what was not.
- **§MM8's arithmetic was pessimistic** for the two large programs (it
  expected 1.5 s for `geng fmt` and 0.9–1.3 for the self-compile) and right
  for `cache` (the model, §MM6: 2.33) and `undo` (1.51).
- **`undo` is the row to watch, and it is slower**, 1.06 to 1.48, as §MM6
  said: every version is kept, so all of it is copied once. It is still 2.2×
  faster than node, whose scavenger copies it too.
- **Peak memory** is lower for the self-compile (258 → 185 MB) and `cache`
  (72 → 60), level for `undo` and `geng fmt` (55 → 62), and higher for
  `map_sum` (51 → 91), `word_count` (51 → 83) and `records` (51 → 83), not
  looked into.
- **The budget**: 16 MB is faster than 4 on the two large programs (0.72 s,
  1.12 s, `geng fmt` then level with the arena) and slower on `cache` and
  `undo`; 1 MB is far slower on both (2.07 s, 2.86 s), its collections each
  paying for the stack and the static data. 4 MB stays the default.

### What it does not do yet

- **An `ANY` object and a young object that point at each other are never
  freed.** The `ANY` object pins the young one, whose chunk Boehm sees as a
  root, which keeps the `ANY` object. A scheduler node captured by a closure
  it holds is the shape. Whether anything in the corpus or the seven
  programs leaks by it was not measured; precise layouts for the scheduler's structs, so that
  they can be young and copied, would remove it.
- **A `c` row may keep a Geng pointer only on the C stack, in its own static
  data or in an `ANY` object** (`ffi.md` F4): memory from `malloc`, or a root
  registered with Boehm, is not scanned by a minor collection.
- **Threads**: one program thread allocates. A value sent to another thread
  will be promoted first (§N7), not built.
- **The header in a constructor's spare tag bits** (D555's refinement): the
  nursery stores a header word before every object, and `geng fmt` at a
  16 MB budget is level with the arena, which stores none, so there is not
  much left for the refinement to win.

### MM12.1 · For Gilbert

1. **Keep the nursery?** D554 said measure before deciding. *Leaning: keep
   it as the runtime's allocator, `-DGENG_NO_NURSERY` as `bench/memory`'s
   control; `undo`'s 0.4 s is the price, and it is still 2.2× node.*
2. **`undo`.** A program that keeps every version pays a copy of each.
   *Leaning: nothing now; a register item for promoting a site's objects old
   from the start once most of what it makes survives (pretenuring), with
   `undo` as its measure.*
3. **The `ANY` cycle.** *Leaning: a register item for precise layouts for the
   scheduler's structs, which would make them young and copied like
   everything else; not before it shows in a program.*
4. **Next.** *Leaning: D518's survey (§NA33.2) over the nursery, as D556
   ordered; parallel marking (D558) stays not now, Boehm now collecting 7–22
   times a program.*

### MM12.2 · The decisions, 2026-10-02

Gilbert took §MM12.1's first two leanings, and asked for the third to be
looked at now (§MM13):

- **D563 · The nursery is kept** as the runtime's allocator;
  `-DGENG_NO_NURSERY` stays as `bench/memory`'s control.
- **D564 · Nothing now for `undo`**: a program that keeps every version pays
  a copy of each; pretenuring stays in the register with `undo` as its
  measure.

## MM13 · The `ANY` cycle, measured (2026-10-02)

Gilbert asked, after §MM12, whether a program can produce §MM12's `ANY`
cycle. It can, and it is the worst thing the nursery does.

**The cycle.** An `ANY` object is old and never moved, so what it points at in
the nursery is pinned (§MM12, step 1), and a chunk holding a pinned object is
pushed to Boehm as a root, so what that object points at in Boehm is kept. If
the young object reaches the `ANY` object back, directly or through old
objects, each collector keeps it for the other, and neither ever frees it.

**What can form it.** A Geng value cannot contain itself, so the back edge
needs one of the scheduler's objects with an identity that is written after
it is made: a `Source` (its waiting reader, its queue) or a process (its
root, its frames, its wait). The shapes:

1. **A reader parked on a `Source` nothing will emit into, abandoned, whose
   frames reach the source**: source → `waiting` → wait → process → frame
   (all `ANY`) → the continuation's closure (young, pinned) → source. A
   server handing each connection a source and dropping it when the client
   goes, without closing it, is this shape once per connection.
2. **A `Source` dropped with events still queued, one of which reaches the
   source**: source → queue (`ANY`) → event (young) → source.
3. **A process parked on a wait nothing will answer, whose frames reach its
   own `Process.Id`**.

None forms where something cancels the wait: a race's loser is killed, and a
kill cancels its reader, which clears `waiting`. A timer or a descriptor is
reachable from the scheduler's statics, so is kept on node as here.

**Measured.** `bench/memory`'s `CycleKept` is shape 1, 200,000 times, each
iteration also making a 64-element array; `CycleFree` is the same with a
continuation that does not hold its source, so no cycle (best of three):

| | node | before the nursery | nursery | nursery, 16 MB |
|---|---:|---:|---:|---:|
| `CycleKept` | 0.17 s, 58 MB | 0.29 s, 11 MB | **2.05 s, 777 MB** | 2.00 s, 779 MB |
| `CycleFree` | 0.16 s, 59 MB | 0.29 s, 12 MB | 0.45 s, 12 MB | 1.11 s, 22 MB |

`CycleKept` keeps every reader, about 4 KB each with its process, frames and
source, and slows as it grows, since every minor collection scans every
`ANY` object Boehm has not freed. `CycleFree` shows a second cost of the same
design that §MM12 did not measure: a program heavy in tasks allocates every
scheduler object in Boehm with a disappearing link, out of the nursery's
reach, and scans all of them at each minor collection; at a 16 MB budget
fewer collections each scan far more of them.

**What would remove it.**

- **The scheduler's and the rows' objects precise** (§MM12's register
  item). Each struct gets a `LAYOUT` table whose entries may mark a slot (a
  pointer when its shape is `P`); an array of slots is an `ARRAY` whose
  `pointers` says slots; `Print`'s row environments with a slot member get
  the same table; the six `ANY` sites in `os` and `core` get theirs. Then
  they are allocated young and copied like everything else, a pin comes only
  from the stack and the statics, which are real roots, and no cycle spans
  the two collectors. The price is the barrier: of `geng_rt.c`'s 109 stores
  through a pointer, those into an object that may be old by then (a
  process's root and stack, a source's queue and reader, a scope's results,
  the run queue, the timer heap, the descriptor list) pass
  `geng_write_barrier`, and `geng-c-gc`'s barrier mutation holds them as it
  holds the transient's. It also gives task-heavy programs the nursery
  (`CycleFree`).
- **Boehm told which `ANY` objects it marks** (a kind of Boehm's own whose
  mark procedure pushes the young objects an `ANY` object pins). Not enough:
  a promoted object pointing at a pinned one also keeps it, and Boehm has no
  hook for an ordinary object being marked, so the young object's referents
  could be freed under it.
- **Leaving it**: every program that abandons a parked reader leaks it.

### MM13.1 · For Gilbert

1. **Make the scheduler's and rows' structs precise and young**, with the
   barrier on their stores, and retire `ANY` (a row outside the tree that
   still hands one in is old and conservative, with this section as its
   caveat). *Leaning: yes, next, before D518's survey.*
2. **A gate for it.** *Leaning: `CycleKept` as a corpus case whose
   `case.json` bounds its peak memory, a key `run.py` does not have yet, so
   that a leak through the two collectors fails the corpus on `geng-c`.*

### MM13.2 · The decisions, 2026-10-02

Gilbert took both of §MM13.1's leanings; nothing is built yet:

- **D565 · The scheduler's and the rows' structs are made precise and
  young**, and `ANY` retired: each struct's `LAYOUT` table may mark a slot (a
  pointer when its shape is `P`), an array of slots is an `ARRAY` whose
  `pointers` says slots, `Print`'s row environments with a slot member get
  the same table, and `os`'s and `core`'s `ANY` sites get theirs. Every
  store into one of them that may be old by then passes
  `geng_write_barrier`, held by `geng-c-gc`'s barrier mutation. A row
  outside the tree that still hands in `ANY` is allocated old and scanned
  conservatively, with §MM13 as its caveat. Next, before D518's survey
  (D556).
- **D566 · `CycleKept` becomes a corpus case bounded in memory**: a new
  `case.json` key for the peak resident memory a run may reach, which
  `run.py` enforces, so that a leak through the two collectors fails the
  corpus on `geng-c`. Built with D565, and it fails before D565 is built.

## MM14 · The scheduler's objects precise and young (D565), and a bound on memory (D566)

Built 2026-10-02, as §MM13.2 decided. Nothing in the tree allocates `ANY`
now.

### D565 · How it is built

- **The headers.** Each of the scheduler's structs (`geng_rt.c`) says its
  pointers: a process, a frame, a wait, a scope and its definition, a child,
  a source, a timer, a descriptor's wait and the small environments are
  `WORDS`; a task node and a bracket hold slots (a task's value and the event
  a source's answer may give back, a bracket's resource), so theirs is a
  `LAYOUT` table, whose entries may now mark a slot: an offset with its low
  bit set (`GENG_LAYOUT_SLOT`), read as a pointer while the slot's shape is
  `GENG_P`. A continuation's, a thunk's and a cancel's code pointers are left
  out; an adapter, the program's static data, is named, so that nothing
  depends on where the program puts one.
- **The lists** are `geng_array`s, whose length is their capacity: the run
  queue, the timer heap, the descriptor list and `io_poll`'s, a scope's
  processes and the steps a cancellation leaves are arrays of pointers; a
  scope's results and a source's queue are arrays of slots, `pointers = 2`
  (`geng_slots_alloc`), which no Geng value is. Before, `concurrent` handed
  the scope a pointer into the middle of its `Array`, which a copier cannot
  follow; the scope now holds the array. The steps were thunks laid in an
  array; each is now a small object of its own.
- **The barrier.** Unlike a Geng value, an object here is written for as long
  as it lives. Every write of a pointer into one that may have been promoted
  since it was made goes through `SET`, `SET_SLOT` or `SET_ITEM`, which pass
  `geng_write_barrier` or the new `geng_write_barrier_slot`. The file does
  not reason about which objects a C local still pins: the barrier asks. A
  slot is remembered with its address's low bit set, and a minor collection
  forwards it only if its shape is still `GENG_P` when it runs, since the
  place may hold an `Int` by then.
- **`Print`** gives a row environment with a slot member the same table
  (`GENG_LAYOUT_SLOT` entries) where it gave `ANY`; that was the only one of
  its structs a slot could be in.
- **The rows.** `os`'s pending read or write and its wait for a child's exit,
  and `core`'s ticker, are `WORDS`; each stores the `geng_io` or the timer it
  makes after it is made, through the barrier. `os`'s `argv` and environment
  for `posix_spawn` are a `geng_array`'s items, the array pinned by the
  pointer into it on the stack. `ffi.md` F4 says what a row now does.
- **`ANY` stays** in `geng.c` for a row outside the tree: old, scanned whole
  at every minor collection, and §MM13's cycle its caveat.

### How it is held

- **`accept/source-abandoned-readers`** (D566) is `CycleKept` at 100,000
  readers, and its `case.json` says `"peak-resident-mb": 150`. `run.py` runs
  a case with that key under `harness/peak-resident.py`, which writes the
  largest resident set of any process of the run (`RUSAGE_CHILDREN`'s
  `ru_maxrss` once it has ended), and fails the case over the bound. Before
  D565 it failed on `geng-c` at 403 MB, and `geng-c-gc` timed out, every minor
  collection scanning every reader still kept; after, `geng-c` peaks at 13 MB
  and `geng-c-gc` at 27. The JavaScript targets peak at 57–59 MB.
- **The BEAM keeps every reader too**, 583 MB: a Geng process is an entry in
  its scheduler's process dictionary and a `Source` an Erlang process waiting
  for its creator to go, and nothing on the BEAM frees either while nothing
  reaches it. A `divergence.txt` may now give `peak-resident-mb` for its
  targets, a bound of their own that `run.py` holds them to (800 MB here),
  and calls stale once they are back under the case's.
  *Since D910 (`m4-puritty.md` §VA12) such a case runs on `geng-beam`
  with 16 schedulers, since the BEAM's peak grows with its scheduler
  count, one a hardware thread.*
- **The barrier, broken on purpose**, over `geng-c` and `geng-c-gc`:

| broken on purpose | `geng-c-gc` | `geng-c` |
|---|---:|---:|
| none | pass | pass |
| the scheduler's barrier (`SET`, `SET_SLOT`, `SET_ITEM`) writing without it | 2 cases fail (`task-parallel`, a misaligned closure; `os-env`) | pass |
| slots never forwarded (a `LAYOUT` slot entry, an array of slots) | 2 cases fail (`task-combinators`, `os-env`) | pass |

  Two each, where the transient's barrier off fails 16 (§MM12): the
  scheduler's objects are mostly written while a C local still pins them,
  and the corpus's task programs are short. Both bite.

### What it does

`bench/memory`, best of three by wall time, the self-compile and `geng fmt`
by their own clocks, run the same day as §MM12 and §MM13 but on a machine
about 10% slower on node, so the ratio to node is the comparison:

| s | node | `boehm` | nursery | n16m | nursery ÷ node | §MM12/§MM13's ÷ node |
|---|---:|---:|---:|---:|---:|---:|
| `CycleKept` | 0.16, 59 MB | 0.30, 12 MB | **0.10, 11 MB** | 0.10, 21 MB | 0.63 | 12.1 (2.05 s, 777 MB) |
| `CycleFree` | 0.17, 59 MB | 0.31, 12 MB | **0.08, 11 MB** | 0.09, 19 MB | 0.47 | 2.8 (0.45 s) |
| `map_sum` | 1.60 | 1.52 | 1.08 | 1.06 | 0.68 | 0.69 |
| `word_count` | 3.04 | 2.90 | 1.15 | 1.35 | 0.38 | 0.41 |
| `cache` | 4.66 | 4.83 | 2.70 | 3.05 | 0.58 | 0.54 |
| `undo` | 3.86 | 1.22 | 1.75 | 2.11 | 0.45 | 0.45 |
| `records` | 1.41 | 0.96 | 0.59 | 0.74 | 0.42 | 0.44 |
| `self` | 2.59 | 3.56 | 0.83 | 0.83 | 0.32 | 0.34 |
| `fmt` | 4.79 | 4.29 | 1.29 | 1.32 | 0.27 | 0.31 |

- **The cycle is gone**: `CycleKept` keeps nothing, 777 MB to 11, and runs in
  0.10 s where it took 2.05; it promotes nothing at all, every reader dying
  in the nursery.
- **Task-heavy programs now have the nursery**: `CycleFree`, 0.45 s to 0.08,
  ahead of node (0.17) where it was 2.8 times behind, and at a 16 MB budget
  0.09 where it was 1.11, since no collection scans a list of old scheduler
  objects any more.
- **The seven programs are where they were**: every ratio is within 0.04 of
  §MM12's, `cache`'s the furthest (0.54 to 0.58); none of them is heavy in
  tasks, and a Geng value's allocation is unchanged.

### What it does not do

- **The BEAM** keeps an abandoned reader, as above, and always will; the
  record says so. *(It does not since D567: a pass of the scheduler's own
  frees it, §MM16.)*
- **A row outside the tree** that hands in `ANY` still forms the cycle.

**Gates.** The ten other than `fmt-fuzz` pass (4,848 s), but for three on the
first run: `core-golden` and `fmt` wanted the new case's goldens (its Core,
its link, and its name on three lines of `mono/deps.sha256`), and `beam`
failed `interop/otp-state-machine`'s timer line, the flake under load the
register already holds; with the goldens recorded the three pass again
(1,802 s), the BEAM's link check now holding 153 programs. `wire`'s `SIZES`
and `COVERAGE` count the new case's module.

## MM15 · What the BEAM keeps, and a pass that would free it (survey, 2026-10-02)

§MM14's record says the BEAM keeps an abandoned reader "always", `resolved-by:
never, by what a BEAM process is`. Gilbert asked whether anything remedies
it, and to survey the strongest answer, a pass of the scheduler's own, after
measuring where the memory goes. The record overstates it: the BEAM's own
collector will never free the reader, but the scheduler can, and a second,
more ordinary leak turned up on the way. Nothing in the runtime is changed.

Measured on OTP 27.3.4.17 (devbox), the runtime as §MM14 left it (core
`7747ad7`), by `bench/memory/beam/run.sh`: it builds `Parked.geng` (the case at
100,000 readers, then a sleep, so every reader is still parked when looked at)
and `Closed.geng`, and runs `beam_parked.erl`'s probes in a memory-capped
`erl`. The case itself takes 1.4 s as an escript.

### Where an abandoned reader is

A tree's Geng processes are entries `{gp, Gid}` in its root's process
dictionary (D375), and a `Source` is an Erlang process of its own that ends
with the root (D430). A parked reader's frames hold `{geng_source, Pid}`, and
the source holds the reader's `Answer`, which names the root and the `Gid`.
The dictionary and every live process are roots, so the BEAM's collector never
asks whether the pair is reachable.

| 100,000 readers parked | MB | a reader |
|---|---:|---:|
| RSS, idle `erl` | 81.1 | |
| RSS, parked | 623.5–629.6 | **5.4 KB** above idle |
| `erlang:memory`, idle → parked | 50.7 → 388.1–399.4 | 3.4–3.5 KB |
| the sources (`process_info` `memory`; 2,824 B by `erlang:memory` over 100,000 plain processes) | 269.6 | **2,696 B** |
| the root as running | 64.7–75.9 | 646–759 B |
| the root after a GC | 58.0 | 580 B |
| the dictionary copied out, flat, with keys | 65.6 | 655 B |
| allocators' carriers around their blocks, parked (idle: 92.2 around 46.4) | 501.6 around 383.5 | |

- **Half of it is the source's process**: a 233-word heap, 8 words of stack
  and the process structure. A process that waits in `erlang:hibernate`
  shrinks to a 4-word heap and **1,016–1,048 B** (864 by `process_info`).
- **An eighth is the reader**: its map of eight keys, its three frames and
  the closures in them.
- **The rest, about 2 KB a reader, is outside what `erlang:memory` counts**:
  the allocators' carriers around their blocks (501.6 MB around 383.5), and
  pages outside them. How much of it a pass that freed the readers would hand
  back to the OS was not measured.

### A second leak: a closed source is kept too

`source_loop` ends only on its root's `'DOWN'` (`geng_rt.erl`, D430): after
`close` it goes on looping, and nothing else ends it. **`Closed.geng`, 100,000
sources each made and closed with no reader, leaves 100,001 processes and
+279.6 MB.** A program that makes a source per request in a long-lived tree
(`main`'s, or a root that never returns) leaks one process a request even
when it closes every one. Node and native free a closed source like any
value.

A closed source whose queue is empty and which has no reader parked could
end. D430 already answers a source that has ended as a closed and drained one
(`next_from` answers `[]`), and `emit` into it answers `closed` rather than
`ok`, which `Time.every`'s ticker reads as "stop", the right thing for a closed
source. The window to look at is the unpark handshake: a reader answered with
the last event and killed before it steps sends the event back
(`{push_front, V}`, D377), and if the source has ended by then the event is
lost where today another reader could get it. Holding the source open while
its last answer may still come back (its `Last` is set) closes the window.

### The pass

Only tracing frees a cycle, and the scheduler can trace: Erlang terms can be
walked, closures through `erlang:fun_info(F, env)`. A prototype over a copy
of the root's dictionary (`beam_parked:trace/0`):

- **Roots**: every dictionary entry except a reader parked on a source,
  and the root's mailbox (an answer already sent to a parked reader names its
  `Gid`).
- **Edges**: a source the walk reaches makes the readers parked on it roots;
  a `Gid` it reaches (a plain `make_ref()`, `new_proc`) makes that process's
  entry a root. Repeated to a fixpoint.
- **Garbage**: a reader parked on a source never reached. Its entry is erased
  and its source told to end.

On `Parked`, classifying the 100,000 entries took 205 ms, but only because the
prototype finds a reader's source by inspecting its cancel closure
(`next_parked`'s); the scheduler would record the source in the entry when the
reader parks. The mark walked 32 words and found all 100,000 readers garbage.

**What a mark costs is the live state, walked flat.** Every entry walked as
if live took 14.8 ns a word (38.4 in a first run on the same data);
`term_to_binary`, C's own walk, took about the same (68 ms against 98). An
Erlang walk cannot see sharing: 1,000 references to one 10,000-element tuple
are 12,001 words on the heap and 10,003,000 walked. A program whose live
Geng processes hold a large, shared persistent structure (an undo history)
could make one pass walk far more than the heap holds. So the pass needs a
budget: a mark that passes it stops and keeps everything, and that program
leaks as it does today. `erts_debug:size/1`, the sharing-aware measure, is no
help: over this dictionary it ran for minutes.

**When it runs.** When the sources made since the last pass outnumber those
it left live, with a floor of about a thousand, so its cost per source is
bounded by a constant times the live state. A program that makes no sources
never runs it. The pass runs in the root between two batches, so no Geng
process moves under it.

### What the pass cannot see, and how it stays sound

The tree's own heap is not the whole program. A source's pid may also be held
by a `Task.parallel` child (another Erlang process, D373), by an `erlang`
extern through `source_handle`'s closures (`Time.every`'s ticker), by
another source's queue, by a message in flight, by ETS. Any one of those may
emit into the source and wake its reader.

**The BEAM counts those holders for us**, given a refc binary to count. A
binary over 64 bytes lives off any heap, and its count is the number of heaps,
queues and tables that hold it, not the number of copies on one heap
(`beam_parked:refc/0`: 1 on one heap; 2 once sent to a process that leaves it
in its queue; still 2 after storing it twice more in the dictionary, or
sending it to itself and receiving it; 1 again once that process is killed).
So a source made as `{geng_source, Pid, Tag}`, with `Tag` a fresh 65-byte
binary held by the root and by the source process, has escaped exactly when
`Tag`'s count is above 2, and the pass treats an escaped source as reached.
The count comes from `process_info(Source, binary)`, measured at 1.9–6.5 µs a
source (188–646 ms over 100,000 over five runs), and only sources the mark
did not reach are asked; or from the root's own `process_info(self(),
binary)`, 9.6–12.5 ms over 100,000 binaries, if the source answers its tag's
id when it starts. An
ambiguous answer (another 65-byte binary on the source's heap) takes the
larger count, which can only keep more. The shape is matched only in
`geng_rt.erl` and its rules.

Two holders are not counted:

- **Another node.** A pid sent off the node holds no reference here. If the
  pass ends that source, an `emit` from there answers `ok` and is lost, and a
  read from there answers `[]`, as D430 already answers a source that has
  ended. A source handed on in a message is something nothing promises (D370).
- **A `Gid` that left the heap and comes back.** A `Process.Id` is a plain
  reference, which no count follows. If a reader's `Gid` sits in a queue and
  a later `Process.kill` names it, the kill finds nothing and runs no release
  handler. So the pass leaves alone any reader with a `{release, _}` frame or
  an `on_done`. That keeps a reader node would also leak (node never runs an
  abandoned reader's release handlers either), and makes every reader it does
  take one whose loss nothing can observe.

What it costs a program that abandons readers: an iteration of the case
takes 14 µs today (1.4 s over 100,000). The pass adds, per reader it frees,
the escape test (1.9–6.5 µs measured), the erase, and ending the source,
which was not measured.

### What else was looked at

- **Reference counting on the source's handle** (a NIF resource whose
  destructor ends the source): the parked reader's frames hold the handle, so
  the count never reaches zero. It is the same cycle, and no counting breaks
  it.
- **Moving the parked continuation into the source's state**: a process is a
  root too.
- **Hibernating an idle source**: 2,824 B → 1,016–1,048, a third of a reader's
  5.4 KB. What waking from hibernation costs per event was not measured. It
  shrinks every leak here, and once a closed source ends and the pass frees
  abandoned ones, it would only shrink the sources a program really holds.

### MM15.1 · For Gilbert

1. **A closed, drained source ends**, keeping its `Last` handshake open, with
   a corpus case of 100,000 sources made and closed under a `peak-resident-mb`
   that fails on `geng-beam` today. *Leaning: yes, first; it is small, and it
   is the leak a correct program hits.*
2. **The scheduler's pass**, as above: readers recorded with their source
   when they park, sources tagged, a doubling trigger with a floor, a budget
   on the mark, readers with release frames or a waiter left alone. That makes
   `source-abandoned-readers` pass on `geng-beam` under the case's own bound,
   so its `divergence.txt` goes. *Leaning: yes, after 1. Until then the
   record's `resolved-by` should say §MM15 rather than "never".*
3. **Hibernation.** *Leaning: no, not now; registered with its number.*

### MM15.2 · The decisions, 2026-10-02

Gilbert took the three leanings. The first one's premise failed when it was
checked before building, and with his agreement it folded into the second:

- **A closed, drained source cannot end by itself.** A read may already be on
  its way: the reader asks `is_process_alive` and then sends `{next, ...}`, and
  a source that ends between the two drops the message, so the reader waits
  forever. It happens in one Erlang process too, in the ordinary order: emit,
  close, then read until `Nothing`, with the `close` still in the source's
  mailbox when the next read checks. Before this a source ended only with its
  root, and every reader with it. Closing the gap means every read watching
  its source with a monitor, which costs 0.28 µs on a bare 0.35 µs round trip
  (`monitor` and `demonitor`, measured), on every read of every program. And
  `Last` cannot tell when it has been consumed: every source that ever
  delivered an event has it set, so keeping a source open while it is set
  keeps nearly all of them.
- **D567 · A pass of the scheduler's own frees the sources nothing reaches,
  and the readers parked on them**, closed or not: a source nobody holds
  cannot be sent a `next`, and a reader holding an event it has not stepped
  reaches its source, so neither gap arises. As §MM15 laid it out: readers
  recorded with their source when they park, sources tagged, a doubling
  trigger with a floor, a budget on the mark, readers with release frames or
  a waiter left alone. With it, a corpus case of 100,000 sources made and
  closed under a `peak-resident-mb` that fails on `geng-beam` before it; and
  `source-abandoned-readers` passes on `geng-beam` under its own bound, so its
  `divergence.txt` goes.
- **D568 · Hibernating an idle source: not now**, registered with §MM15's
  number (2,824 B to 1,016–1,048 a source).

## MM16 · The pass that frees unreachable sources (D567), 2026-10-02

Built as §MM15.2 decided, in `geng_rt.erl`; nothing outside the BEAM's
runtime changes.

### How it is built

- **A source is `{geng_source, Pid, Tag}`**, `Tag` a fresh 65-byte binary
  (`binary:copy`), which the source process keeps in its dictionary for as long
  as it runs. The scheduler that made it registers it, `{geng_src, Pid} =>
  Tag` in its own dictionary, with a count. `source_handle`'s `close` holds the
  whole source now, where it held the pid, so a handle kept elsewhere counts.
- **A read is a node of its own**, `{source_next, S}`, a binding whose process
  is entered with `root => {reading, Pid}` where any other wait has `waiting`.
  The pass tells a parked reader by that, and §MM15's prototype's 205 ms of
  classifying closures goes.
- **When it runs.** `source_new` answers `{source_pass, S}` instead of
  `{succeed, S}` once the sources registered reach the next due count; the step
  that takes it runs the pass and then goes on with `S`, in a tree of one
  (`one/5`) or in the scheduler (`step/4`), so it always runs at the top of a
  step, with what that step has in hand as roots. Due is twice what the last
  pass left, or that and 100 more. A program that makes no sources never runs
  it.
- **The mark** is §MM15's: roots are every dictionary entry but the registry
  and the readers parked on a registered source (none with a `release` frame,
  none with an `on_done`, none killed), the mailbox, and the step's own
  values; a registered source's pid reached makes its readers roots, a
  reader's `Gid` reached makes its entry one. Every source still unreached is
  then asked for its tag's count (`process_info(Pid, binary)`); one above 2 has
  escaped, is reached, and its readers are marked from too.
- **The budget** is 256 words a source made since the last pass that finished
  (at least the floor's), less four words for each dictionary entry read. A
  mark over it keeps everything, and the next pass comes at twice the sources,
  with the budget that many make.
- **What it frees**: a reader's entry is erased; a source's registration is,
  and the process is sent `{geng_source_end, Root}`, which it takes as it
  takes its root's `'DOWN'`: a reader parked from outside the tree is answered
  `Nothing` (D430), and it ends. A kill, as first built, left such a reader
  waiting forever (§MM17, Example B). A reader in the root's own tree is not
  answered: the pass has erased it. Answering it too, in a first version of
  the fix, put an answer in the root's mailbox for every reader freed, and
  `source-abandoned-readers`, whose `main` never waits and so never reads its
  mailbox, peaked at 278–294 MB, every pass copying a mailbox that grew and
  going over its budget. So a reader's `next` now says which Erlang process it
  waits in, and the source answers only one that is not the root.

### The floor

§MM15 proposed a thousand; measured over `source-abandoned-readers` on this
machine (16 schedulers), the floor decides the peak, not because the garbage
is large (a hundred readers are 540 KB) but because the more sources are alive
at once, the more of them run on other schedulers, each with allocator
instances of its own:

| floor | peak RSS, MB | wall, ms |
|---:|---:|---:|
| 100 | 116–118 | 1,198–1,216 |
| 250 | 159–164 | 1,202–1,219 |
| 500 | 139–150 | 1,310–1,311 |
| 1,000 | 162–168 | 1,401–1,446 |

At a floor of 1,000 the same program peaks at 87 MB under `+S 1`, 111 under
`+S 4` and 182 under the default 16, with `erlang:memory` never above 69 MB.
An idle `erl` is 79–84 MB. **The floor is 100.** The per-source bound on the
pass's cost is the budget's, which the floor does not change.

**The peak no longer grows with the readers**: at a floor of 1,000 it was
155–158 MB at 30,000 readers, 173–182 at 100,000 and 172 at 300,000, where
before it grew by 5.4 KB a reader.

### How it is held

| | before (core `7747ad7`'s runtime) | after |
|---|---|---|
| `accept/source-closed-freed`, new: 100,000 sources made, closed, read to `Nothing` | `geng-beam` fails, 350–360 MB, 0.56–0.58 s | 81–86 MB, 0.64–0.66 s |
| `accept/source-abandoned-readers` | 572–583 MB, 1.34–1.35 s, under its `divergence.txt`'s 800 | 114–121 MB, 1.18–1.24 s, under the case's 150; the record is gone |

Both under a bound of 150 MB; `geng-c` peaks at 13 MB on both, node at 56 and
58. The closed case costs about 0.9 µs a source more: its tag, its
registration and, once a hundred sources, the escape test of each.

`geng_rt_rules` has seven rows more (98): a thousand sources made and dropped
in a tree of one, and beside a sleeping process, leave one alive; a pass over
its budget keeps everything (a process slept beside each source, so the last
pass's hundred sources cannot walk them); a source another process holds is
kept; a thousand abandoned readers are erased and their sources ended; readers
parked on sources another process holds are kept; an abandoned reader with a
release frame is kept, and its source. Broken on purpose, each against the
rules:

| broken | rows that fail |
|---|---|
| the escape test answers "not escaped" | a source another process holds |
| a release frame does not keep a reader | the reader with a release frame |
| a reached source does not reach its readers | readers on sources another process holds |
| the pass never runs | the four that free something |

### What it does not do

- **Another node.** A source's pid sent to another node holds no count of its
  tag here. If the pass ends it, an `emit` from there answers `ok` and is
  lost and a read from there answers `Nothing`, as D430 already answers for a
  source that has ended. A source handed on in a message is something nothing
  promises (D370).
- **A reader with a release frame or a waiter**, abandoned, is kept as before:
  its `Gid` may have left the heap, and a kill naming it must still find its
  release handler. Node keeps such a reader too, and never runs its handler.
- **A source made by a `Task.parallel` child** is registered in the child's
  scheduler, and only that scheduler's passes free it; once the child has
  answered, the source is its parent's to hold, and is kept until the root
  ends, as before. So is every source any tree made once the tree ends, a
  `Beam.Server` callback's included. *(Since D569 a tree's end frees them,
  and a child hands its parent those it keeps, §MM18.)*
- **A shared structure a pass walks many times** goes over the budget, and
  the program leaks as before until the doubling gives a pass enough.

## MM17 · What D567 leaves: a source held on another node, and a reader with a release handler (report, 2026-10-02)

Gilbert asked for these two explained with examples before deciding anything
about them. Both come from the same fact: **the pass can only see what is on
this node's heaps.** It decides that a source or a reader is garbage when
nothing it can see holds it, and two kinds of holder are invisible to it. For
the first kind, D567 as built can free something a program still uses. For the
second, it already declines, at the price of a leak.

Both programs below were run; `bench/memory/beam` keeps them
(`beam_remote.erl`, `KilledLater.geng`).

### How the pass decides, in one paragraph

A source is garbage when (1) the mark does not reach it from anything in the
tree — the Geng processes that are not parked readers, the scopes, the
mailbox — and (2) its tag's count says nobody else holds it. The tag is a
65-byte binary, which the BEAM keeps off any heap and counts: one for every
process heap, message queue or ETS table on **this node** that holds it. The
tree's own heap is one, the source's process is another, so a count above 2
means a third holder: a `Task.parallel` child, an extern's process, a message
in flight, a table. A reader parked on a garbage source is garbage too, unless
it has a `release` frame (or is the tree's main process, the only one with an
`on_done`).

### 1 · A source held on another node

**Why the count misses it.** When a term holding the tag is sent to another
node, the binary is copied into that node's memory. The copy there has a count
of its own; the count here does not change. So a source whose only holder
outside the tree is on another node has a count of 2 and looks unreached.

**The hole is D567's, not the BEAM's.** That a node sees only its own holders
is true for every BEAM language, and the BEAM has no distributed collector, by
design. But Erlang, Elixir, Gleam and LFE never end a process because nothing
holds its pid: a process lives until it exits or is killed, so a holder on
another node is never left with one the runtime ended under it. What those
languages get is the opposite, the leak §MM15 measured: a process waiting on a
`receive` nothing will answer lives forever, and OTP's answer is lifetimes the
program gives (links, monitors, supervisors). Geng answered that leak instead
with reachability, which is sound only where the pass sees every holder, and on
a distributed node it does not. Part of Example A below is ordinary Erlang: a
send to a pid that has ended is silent, and a relay that cared would monitor
it. The difference is that here the runtime ended it, not the program.

**How a source gets to another node.** Two ways, both ordinary:

- **An extern is handed it.** An `erlang` row never receives the source
  itself; it receives F4's handle, a map of `emit` and `close` functions, each
  holding the whole source (`geng_rt:source_handle`). What the implementation
  does with the handle is its own business, including giving `emit` to a
  process on another node: a cluster-wide publish/subscribe, a registry, a
  remote feed.
- **Geng code sends it.** Every Geng type has an `Outbound` instance, so a
  record holding a `Source` can go out with `Beam.Process.send`,
  `Beam.Client.call` or `cast`, to a pid on any node. A `Source` crosses
  `Outbound` as the term it is, `{geng_source, Pid, Tag}`; a function or a
  `Task` crosses with whatever its closure holds, a source included.

**Example A: a listener fed from another node (measured).** The program, in
the shape an application would have it, with a hypothetical extern
`Cluster.subscribe` whose implementation gives the handle's `emit` to a relay
on another node:

```
main : Task Never {}
main =
    Source.new
        |> Task.andThen
            (\prices ->
                Cluster.subscribe "prices" prices
                    |> Task.andThen (\_ -> Process.spawn (printEach prices))
            )
        |> Task.andThen (\_ -> serveRequests)


printEach : Source Price -> Task Never {}
printEach prices =
    Source.next prices
        |> Task.andThen
            (\next ->
                when next is
                    Just price ->
                        Console.write (show price) |> Task.andThen (\_ -> printEach prices)

                    Nothing ->
                        Task.succeed {}
            )
```

`main` drops the `Process.Id` of `printEach` and the source once both are
started, which is the normal way to write a background listener. From then on
only `printEach`'s own frames hold `prices`, and `printEach` is parked on it.
On the node itself, then, the pair is exactly an abandoned reader:
`printEach`'s `Id` is held by nobody, its source is reached only through it,
and the tag's count is 2. The only holder is the relay on the other node,
which the pass cannot see. When `serveRequests` has made enough sources for a
pass to run, the pass erases `printEach` and kills the source. The relay's
`emit` goes on answering `ok` (a pid on another node is never "ended" to it,
D430), and the events vanish. **The listener stops, silently.**

`beam_remote.erl` is that program written directly against `geng_rt`: node b
keeps the `emit` function and calls it every 20 ms, and node a's tree counts
the events its reader receives in the 300 ms before 300 sources are made and
the 300 ms after:

| runtime | holder of `emit` | events before the pass | events after |
|---|---|---:|---:|
| before D567 | node b only | 12 | 15 |
| D567 | node b only | 12 | **0** |
| D567 | node b, and a process on node a | 13 | 15 |
| D570 (§MM19) | node b only | 12 | 15 |

The third row is why the first way is not always broken: an implementation
that keeps a local process holding the handle (as `pg` needs a local pid to
join a group) gives the tag a third count, and the source is kept.

On node and natively there is no other node, so neither has this case.

**Example B: a reader on another node (measured, and fixed).** Node a sends a
source to node b (with `Beam.Process.send` in a program; `beam_remote:a_reader`
sends it directly); node b's reader reads it, parked on node a's source
process. Node a's tree no longer holds the source, makes 300 sources, and its
root ends three seconds later. The pass on node a sees a count of 2 and ends
the source. Node b's reader asked with a `{next, ...}` message and waits for
the answer:

| runtime | what node b's reader gets |
|---|---|
| before D567 | `Nothing`, when node a's root ends (3.26 s) |
| D567 as first built, the source killed | nothing: still waiting at 5 s, and forever |
| D567, the source told to end | `Nothing`, when the pass runs (0.27 s) |

A kill skipped the clause in which a source answers a parked reader `Nothing`
before it ends, which D430 runs when the root goes. The source is now sent
`{geng_source_end, Root}` and runs that clause for a reader outside the root
(§MM16, "What it frees"). Nothing on node a can tell the
difference, since a parked reader there is an erased entry by then and its
answer is dropped. This one was a defect in D567, and it is fixed in the same
commit. The reader's events are still lost if node a meant to emit into the
source from somewhere the pass cannot see, which is Example A.

**What could be done.**

- **Turn the pass off on a distributed node** (`erlang:is_alive()`). It is
  sound and costs one call. But every Geng release starts with `-sname <app>`
  (`geng_release.erl`), so it turns the pass off in every deployed program,
  which is where a server that makes a source per request runs. Not this.
- **Doors.** A source can only get to another node through a door the
  runtime can see: the handle (`source_handle`), or a value going out through
  `Outbound`. A source that passes a door is marked escaped in its registry
  entry for good, and the pass treats it as reached. The handle's door costs
  nothing to watch, since `source_handle` is the runtime's own function. The
  `Outbound` door is generated per type: a type that can hold a source (a
  record or custom type with a `Source` in it) walks the value as it converts
  it, and every other type, the large majority, costs nothing. **The hole is
  a function or a `Task` going out**, whose closure may hold a source that no
  type shows; walking every function sent anywhere is the cost D567 avoided.
  Marking every registered source escaped when any function or `Task` goes
  out through `Outbound` is sound, and cheap where nothing like that is sent.
- **Leave it, documented.** D370 already says a source handed on in a message
  is something nothing promises. But Example A goes through no message the
  program wrote: it is an extern doing what F4 lets it do.

*Leaning: doors, the handle's first (it is Example A, and costs nothing),
then `Outbound`'s, with any function or `Task` going out marking every source
escaped.*

### 2 · An abandoned reader with a release handler

**What a `Process.Id` is on the BEAM.** A `make_ref()`, the key of the Geng
process's entry in its tree's dictionary. *Since D574 (§MM24) it is
`{geng_id, Gid, Tag}`, the tag counted as a source's is.* A reference is not counted the way
a large binary is: copies of it on other heaps, in queues or in tables leave
no trace here. And like any value it can leave the heap: `Beam.Table.set`
puts it in an ETS table, `Beam.Process.send` in another process's mailbox, an
extern anywhere.

**Why only a release handler matters.** The one thing a `Process.Id` lets
anyone do is `Process.kill` it. Killing a parked reader with no release frame
cancels its wait and does nothing else: if the pass has already erased it,
the kill finds nothing and answers `{}`, and nobody can tell. Killing one with
a release frame runs its release handler, which can be seen (a file closed, a
line written). So a reader with a release frame is never taken by the pass:
its `Id` may be somewhere the pass cannot see, waiting to be killed. (The
tree's main process is never taken either: it is the only process with an
`on_done`, someone waiting for its result.)

**Example (measured).** `KilledLater.geng`, which runs on the BEAM only,
since it uses `Beam.Table`:

```
worker : Source Int -> Task Never {}
worker source =
    Task.bracket (Task.succeed {})
        (\_ -> Console.write "released\n")
        (\_ -> Source.next source |> Task.map (\_ -> {}))


main : Task Never {}
main =
    Table.new { access = Table.Protected, readConcurrency = False, writeConcurrency = False }
        |> Task.andThen
            (\table ->
                Source.new
                    |> Task.andThen (\source -> Process.spawn (worker source))
                    |> Task.andThen (\id -> Table.set "worker" id table)
                    |> Task.andThen (\_ -> churn 300)
                    |> Task.andThen (\_ -> Table.get "worker" table)
                    |> Task.andThen
                        (\found ->
                            when found is
                                Just id ->
                                    Console.write "killing\n" |> Task.andThen (\_ -> Process.kill id)

                                Nothing ->
                                    Console.write "no id\n"
                        )
                    |> Task.andThen (\_ -> Console.write "done\n")
            )
```

`churn 300` makes and drops 300 sources, so the pass runs while `worker` is
parked. At that moment the Geng heap holds neither `worker`'s `Id` (it is in
the table) nor its source (only `worker`'s frames hold it), so without the rule
`worker` is an abandoned reader like any other:

| runtime | output |
|---|---|
| before D567 | `killing`, `released`, `done` |
| D567 | `killing`, `released`, `done` |
| D567 with the release-frame rule removed | `killing`, `done`: the kill found nothing, and the handler never ran |

**What the rule costs.** A reader inside a `bracket` that a program abandons
is kept, 5.4 KB of it (§MM15), as every reader was before D567. Node and
native free it, and never run its handler: their collectors see every holder,
the table's included, so a reader whose `Id` sits in a table is kept there
too, and one that nothing holds is freed without its handler. Nothing in the
corpus or in `bench/` abandons a reader inside a bracket.

**What could be done.**

- **Leave it.** It is sound, and the leak is only bracketed abandoned
  readers, which no program we have makes.
- **Doors for `Process.Id`**, as for sources: an `Id` that leaves through
  `Outbound` or an extern is marked escaped for good, and a bracketed reader
  whose `Id` never left can be freed without running its handler, as node
  does. It has the same hole as sources: an `Id` inside a closure that goes
  out.
- **Run the handlers when freeing.** Rejected: it runs handlers that node
  never runs, at a time nothing chose, possibly while the resource is still
  shared.

*Leaning: leave it, registered. If the doors are built for sources, the same
doors would serve `Id`s, and this can be taken up then.*

### MM17.1 · For Gilbert

1. **The source's doors** (Example A): the handle's now, `Outbound`'s after,
   with any function or `Task` going out marking every source escaped.
   *Leaning: yes.* (The end-of-tree pass, §MM16's third limit, came first, as
   Gilbert asked: §MM18.)
2. **Readers with release handlers**: kept, registered. *Leaning: leave.*

Gilbert's answer to the first, 2026-10-03: doors, the handle's first, since
the aim is to collect sources as well as the other targets do, not to stop
collecting them. That is D570, built in §MM19; `Outbound`'s door is next. The
second is still open; what its doors would cost is measured in §MM23, and
Gilbert took the counted `Id` there, built as D574 in §MM24.

Ending a source by message, which this report first put as a question, is not
one: it was a defect in D567, fixed before D567 was committed (Example B).

## MM18 · The pass at a tree's end (D569), 2026-10-02

§MM16's third limit, which Gilbert took when it was put to him with §MM17:
**every tree that ended dropped its registry**, and every source it had made
then lived until its root ended, held or not. That is a `Task.parallel` child
(its root is its parent's), and also every `Beam.Server` callback, each of
which is a tree of its own (`geng_server.erl` runs one per call): a server
that makes a source per request kept one Erlang process per request.

- **D569 · A tree that ends frees the sources it made that nothing holds**,
  and a `Task.parallel` child hands those it keeps to its parent, whose
  scheduler registers them as its own.

### How it is built

- **`tree_end/1`**, in `run_tree` before `forget/0`, whether the tree
  answered, crashed or was killed. Its roots are what the tree answers (the
  outcome, or the reason), the process's own dictionary entries (the
  scheduler's go with the tree) and its mailbox. Every registered source it
  does not reach and that has not escaped is sent `{geng_source_end, Root}`.
  Its Geng processes go with the tree as they always did, so there are no
  readers to find. A mark over the budget keeps everything.
- **A child hands on what it keeps.** A `Task.parallel` child's answer is
  `{remote_answer, Pid, Outcome, Kept}`, `Kept` the sources its end kept;
  the parent registers them (`adopt/2`). A parent that makes no source of its
  own would never run a pass, so an adoption that brings the registry to the
  due count runs one first, as a new source does. `{source_pass, S}` became
  `{source_pass, T}`, the pass and then the task `T`: a new source's
  `{succeed, S}`, or the child's answer.
- **Any other tree's** kept sources are left unregistered: what it answers
  goes where no pass looks, a server's state or an Erlang caller's variables.
  They live until the root ends, as before.

### The escape test was wrong, in the safe direction

§MM15 measured a tag's count as one for each heap that holds it ("still 2
after storing it twice more in the dictionary, or sending it to itself and
receiving it"). It is one for each **reference**. A `put` does not copy, so
storing it twice adds nothing; a message copy adds one for every place the
term holds the tag. Measured: a tuple holding the tag twice, sent to this
process and kept, gives a count of 5 while the sender still has its copy and
3 after it has gone, all three references on this heap. A heap also keeps a
reference it no longer uses until it is next collected.

D567's "above 2 has escaped" was therefore only ever too many, which keeps a
source, and is sound. But a child's answer holds each kept tag twice (the
source, and the list of kept ones), so the parent judged every adopted source
escaped until its own heap was collected, and every pass asked again: over
`source-parallel-children-freed`, `escaped` was called 934,000 times for
200,000 sources, and the case took 2.8–3.6 s and peaked at 152–170 MB. The
test now compares an **adopted** source's count with the references this
process's heap has to the tag and the source's own, both of which
`process_info(_, binary)` lists one by one; the registry marks an adopted
source `{adopted, Tag}`. A reference in a message not yet received is on no
heap, and counts as someone else's.

Only adopted sources, because `process_info(self(), binary)` lists every
reference on the heap, the old heap's included, and the tags of sources long
ended stay there until a major collection: asked at every pass, it took
`source-closed-freed` from 0.66 s to 1.08–1.12 and its peak from 85–90 MB to
114–115, the cost of a pass growing with every source ever made. A source the
tree made itself keeps D567's "above 2", which a stale reference only makes
keep a source until the heap is collected.

### What it costs

`tree_end` over the 100,000 children of `source-parallel-children-freed`,
timed inside it: 1.2 µs reading the dictionary, 0.1 µs the mailbox, 1.0 µs
the mark, a child. A tree that registered no source pays one `get`.

### How it is held

| | before (D567) | after |
|---|---|---|
| `interop/server-sources-freed`, new: 10,000 `Beam.Server` calls each making a source and dropping it, then three kept in the state and 1,000 more dropped | 10,000 sources left, then 11,003 | 0, then 3, and the three kept still open |
| `accept/source-parallel-children-freed`, new: 1,000 rounds of `Task.parallel` over 100 children that each make two sources, drop one and answer the other, which the parent closes and drops | `geng-beam` fails, 670–675 MB, 0.99–1.04 s | 117–123 MB, 1.48–1.63 s, under the case's 150 |
| `accept/source-closed-freed` | 85–91 MB, 0.66 s | 85–87 MB, 0.66 s |
| `accept/source-abandoned-readers` | 116–119 MB, 1.21–1.25 s | 117–119 MB, 1.23 s |

Times are `erl` running the built program, three runs; peaks by
`peak-resident.py`. The parallel case's half-second more is the end of
100,000 child trees (2.3 µs each, above) and the parent's passes over what it
adopts. Node peaks at 62 MB and native at 15 on the same case.

**Gates.** The ten other than `fmt-fuzz` pass (4,615 s), with the new case's
goldens recorded and `wire`'s `SIZES` and `COVERAGE` counting its module.

`geng_rt_rules` has three rows more (101): a tree that ends frees the sources
its answer does not hold, and keeps those it does; a parallel child's two
sources, the one it answers alive in the parent and freed by the parent's
pass once dropped, the other ended with the child. The rows that count what a
tree left now count while the tree is running. Broken on purpose:

| broken | what fails |
|---|---|
| no pass at a tree's end | the three new rows |
| a child's kept sources not adopted | the parallel row |
| every source judged by "above 2", adopted ones included | no row; `source-parallel-children-freed`, at 152–170 MB and 2.8–3.6 s |

## MM19 · The handle's door (D570), 2026-10-03

§MM17.1's first question, answered: **D570 · A source a handle is made for has
escaped, for as long as it runs.** The handle (`source_handle`, F4) is what an
`erlang` extern is handed in place of a source, and what it does with it is
its own business, another node included, where no count on this node sees it
(§MM17). So making one is the door: from then on the pass treats the source as
reached, and it lives until it is ended some other way (its root's end, or its
tree's, does not count either, since the tag is still held). `Outbound`'s door,
a source going out in a value Geng sends, is the second half of D570, and not
built yet. *Built 2026-10-04 at the node's edge, D572, §MM22.*

### How it is built

*The table and its owner below were replaced by a mark the source keeps
itself, D571, §MM20.*

- **A table of the node's**, `geng_source_escaped`, named, public, a row
  `{Pid, Tag}` for each escaped source. A row in a table is a holder the BEAM
  counts in the tag's count and that no heap the pass compares with lists, so
  `escaped/3` sees it as it sees any other holder, in both its tests (above 2
  for a source the tree made, above the root's and the source's own
  references for an adopted one). The pass itself does not change.
- **The row is written by `source_handle`**, in the caller's process, before
  the handle is handed on, so no pass can run between the two. A source on
  another node (one handed on in a message, D370) is sent its tag instead and
  writes its row on its own node; while that message is on its way, the
  source's node does not count it. That path has no row and no program here
  exercises it.
- **The source deletes its row when it ends**, by its root's `'DOWN'` or by
  `{geng_source_end, _}`, in `source_end`.
- **The table's owner** is a process of its own, spawned the first time a
  handle is made, so the table outlives whichever tree made it. Two trees
  racing to make it each spawn one; the second's `ets:new` fails and its
  process ends.

A table per source, the first version, cost 2,560 bytes a source, nearly as
much as the source's process (2,784); a row in one table costs 128.

### What it costs, and what it changes

| | |
|---|---|
| a handle made, the row included | 0.37–0.62 µs (10,000, three runs) |
| what an escaped source keeps besides its process | 128 bytes, its row |
| rows left once the sources end | 0 of 10,000 |

Every extern in core and the packages that is handed a handle already keeps
it in a process of its own (`Time.every`'s ticker, `Beam.Process.monitor`'s
watcher, the test runner's mailbox), so their sources were already escaped by
the count and D570 changes nothing for them. What it does change is an extern
that uses the handle only while it is called and drops it: the source was
freed by the next pass, and is now kept until its root ends.
`interop/normalize`'s `boundary_ext:emit` is one; no corpus case makes enough
of them to be measured by it.

`beam_remote.erl`, Example A, on the runtime as built: 12 events before the
pass and 15 after, three runs, where D567 gave 0 after; and 0 again with the
row's insert taken out. Example B is unchanged: the reader on node b gets
`[]` when the pass ends the source it read.

`geng_rt_rules` has two rows more (103): a source a handle was made for, the
handle dropped at once, is kept by the pass (1,000 kept of 1,000), and by its
tree's end (10 of 10). With the row's insert taken out, both fail (1 and 0)
and nothing else does.

**The owner is outside every tree, and the gate saw it.** `interop/probe-server-stop`
counts the processes a server's start makes and prints those alive after it
stops; with D570 the first start made five, and the fifth, alive after every
stop, was the table's owner (its current function `-escaped_table/0-fun-0-`,
and `ets:info(geng_source_escaped, owner)` naming it). The driver kills what
is left after each stop, so each start made it again. It is the node's, not
the server's, and the driver now leaves it out of what a start made; the
expected output does not change. Two things follow that are not fixed here:
the owner is a bare `spawn` under no supervisor, so an OTP application sees a
process no tree of its own accounts for; and whoever kills it takes the table
and every row with it, after which the next pass frees an escaped source
whose handle is still held, and an emit through that handle is the no-op
emitting into a closed source is. Both are in the register.

**Gates.** The ten gates other than `fmt-fuzz` pass. The first run found
`Geng.Beam.Runtime` not regenerated (`./harness/beam.py --embed`), so its
`geng-beam` runs were of the old runtime; with it regenerated, `run`, `wire`,
`cache`, `suites` and `beam` ran again (3,933 s; `run` 2,651 case-runs, 2,251
pass, 41 diverge, 359 skip, as before), `beam` failing only on the owner above,
and `beam` once more after the driver's change (688 s). `core-golden`, `fmt`,
`native`, `proto` and `resolve` read nothing the embedded runtime changes and
passed in the first run (4,844 s).

## MM20 · The escape is the source's own mark (D571), 2026-10-03

§MM19 left two things in the register about the table's owner: a bare `spawn`
no OTP tree accounts for, and a kill of it dropping every row, after which the
next pass frees escaped sources whose handles are held and their emits are
lost without a word. Either fix the register named keeps an owner (an
application's child, which an escript has none of, since only a release
starts `geng_app`; or rows rewritten on the owner's `'DOWN'`, which leaves a
pass between the two free to end them). The table is not needed at all: what
it gave the pass was one more count of the tag, and the source can say for
itself that it has escaped.

**D571 · A source a handle is made for is sent a copy of its tag, and marks
itself escaped when it takes it; the pass asks for the mark.** `escape/1`
sends `{geng_escaped, Tag}` to the source before the handle is handed on; the
source puts `geng_source_escaped` in its dictionary; `escaped/3` asks
`process_info(Pid, [{dictionary, geng_source_escaped}, binary])` and answers
yes for a marked source before it looks at counts. While the message is on its
way it is a reference in a queue, counted in the tag's count from the send
(measured: 2 before, 3 in flight), so a pass between the send and the mark sees
the source escaped by its count. A source on another node is sent the same
message, and is not counted on its own node while it travels, as before. The
mark ends with the source, so there is nothing to delete when it ends, no
process of the node's, and nothing outside the source whose loss frees it.

| | §MM19's table | D571's mark |
|---|---|---|
| a handle made (10,000, three runs) | 0.37–0.62 µs | 0.22–0.38 µs |
| what an escaped source keeps besides its process | 128 B, its row | nothing measured: 2,784 B a source marked or not (1,000, three runs) |
| processes of the node's | the table's owner | none |

`beam_remote.erl`, Example A: 12 events before the pass and 15 after, three
runs, as with the table. With the send taken out, 0 after; with the send kept
and the mark taken out, also 0 after, since the copy the source received is
garbage on its heap and its count goes when the heap is collected.

`geng_rt_rules` has one row more (104): a `Task.parallel` child makes a
source, makes a handle for it and drops the handle, and answers the source;
its parent drops it and makes 200 sources, and the pass keeps all ten. An
adopted source is judged by its count against the references its own heap and
its parent's have (§MM18), and the copy is on the source's own heap, so only
the mark keeps it: with the mark taken out this row fails and §MM19's two do
not (their sources still had the copy on their heaps); with the send taken
out all three fail.

`interop/probe-server-stop`'s driver no longer leaves the owner out; its
expected output is unchanged, four processes a start made, the helper alive
after each stop.

The run that first failed that case had the old runtime in it: `geng make`
builds the BEAM backend from `packages/beam-backend` as a path source of the
fork's (`geng.toml`), so a regenerated `Geng.Beam.Runtime` reaches a corpus
build only once the fork is rebuilt (`devbox run build`), and `beam.py`'s
"the carried runtime" row compares the file with the runtime, not with what
the built compiler carries.


**Gates.** The ten gates other than `fmt-fuzz` pass, with the fork rebuilt
over the regenerated runtime (4,652 s; `run` 2,651 case-runs, 2,251 pass, 41
diverge, 359 skip, as before).

## MM21 · `Outbound`'s door: where a source leaves the node (survey, 2026-10-03)

D570's second half, as §MM17 sketched it: a source going out in a value Geng
sends is marked escaped, a type that can hold one walking the value, and any
function or `Task` going out marking every registered source. Before building
it, what the door is for and what it would cost. Nothing in the runtime or the
backend changes in this section. *Gilbert chose the edge, built as D572, §MM22.*

### What a value going out already gets

**A source that goes to a process or table on this node is already counted.**
The copy on another heap, in a mailbox or in an ETS row is a reference to the
tag, and the pass keeps the source for as long as it is held (§MM16;
`geng_rt_rules`' "a source another process holds is kept, its tag counted
there"), and frees it once it is dropped, as node and the native runtime do.
**The count is lost only when the value leaves the node**: a message to a pid on
another node is a copy whose tag is another binary there. That is Example B
(§MM17), measured: the reader on node b gets `Nothing` once node a's pass runs.

### The ways a Geng value leaves for Erlang

| where | what crosses | who sees the destination |
|---|---|---|
| `Beam.Process.send`, `sendAfter` | the message, through `Outbound` | `geng_process`, which has the pid |
| `Beam.Client.call`, `cast` | the request, through `Outbound` | `geng_client`, which has the pid |
| `Beam.Server`'s and `Beam.StateMachine`'s reply | the reply, through `Outbound` (D427) | `geng_server`/`geng_statem`, which has the caller's `From` |
| `Beam.Table` | keys and values, through `Outbound` | nobody needs to: an ETS row is on this node |
| an `erlang` row handed a value through `Outbound.out` (ffi.md's `Handle`) | the value | the row's implementation only |
| a root answering Erlang (`outward` in `Emit`: a value, a function's result, a `Task`'s outcome) | the answer | the Erlang caller only |

No corpus case and no package sends a value holding a `Source` through any of
them: the cases that make sources (`interop/process`, `process-remote`,
`probe-app-stop`) send `Down`s, notes and replies with none in them.

### What a walk costs

A generic walk of an Erlang term for `{geng_source, Pid, Tag}`, through
tuples, lists, maps and a closure's captured terms (`erlang:fun_info(F, env)`,
so a function or a `Task` going out need not mark every source: its closure
can be walked), `bench/memory/beam/beam_walk.erl`:

| term | walk |
|---|---|
| a record of four fields, one a source | 0.16–0.27 µs |
| 10,000 small maps, 230,000 words | 0.53–1.07 ms, 2.3–4.7 ns a word |
| a closure holding a source | found |

and each source found is one `escape/1`, 0.22–0.38 µs (§MM20). A generated walk
at a type that cannot hold a source, a function or a type variable costs
nothing, which is every crossing the corpus makes.

### The choice

1. **At every `Outbound` crossing** (§MM17's sketch). A walk generated per
   type; at a function, a `Task` or a type variable, the runtime walk of that
   subterm. Sound against Erlang code that relays what it was handed to
   another node. But the mark is for good, so **a source sent to a process on
   this node is kept until its root ends**, where today it is freed once
   dropped: a server that sends each request's source to a local worker would
   keep them all, which neither node nor the native runtime does.
2. **At the node's edge.** `geng_process:send`/`send_after`,
   `geng_client:call`/`cast` and the server's and state machine's reply walk the
   term only when the pid is on another node, and mark what they find. Exact:
   local traffic is counted as now and costs nothing more; a remote send pays
   the walk, beside a network send that costs more. It leaves out a row's
   implementation or an Erlang caller that relays to another node a value it
   was handed. For a source, that is a term D370 already says nothing promises
   and the representation note (`Inbound` believes a `Source`) says only Geng
   can use. The handle, which is what a row is meant to keep, has its door.

*Leaning: 2.* It is the one that keeps collecting where the other targets
collect, the aim Gilbert gave in §MM17.1, and its hole is a relay of a value
nobody is meant to relay; a corpus case (`interop/process-remote` grows a
source sent to the peer and read there) would hold it.

## MM22 · `Outbound`'s door is the node's edge (D572), 2026-10-04

§MM21's choice, answered: Gilbert took the node's edge, the second way, with
the reasons `m3-outbound-door-choice.md` gives by example. **D572 · A value
Geng sends to a pid on another node is walked before it goes, and every source
in it, a closure's captured ones included, escapes (D571's mark). A value sent
to a pid on this node is not walked: its copy is counted there, and the source
is freed once it is dropped, as on node and natively.**

### How it is built

- **`geng_rt:leaving/2`**, given the pid and the term: when `node(Pid)` is
  this node, nothing; otherwise `sources_in/2` walks tuples, lists, maps and
  each fun's `env` for `{geng_source, Pid, Tag}` with a 65-byte tag, by pid,
  and `escape/1` is sent to each before the send. The escape's message counts
  in the tag's count from the moment it is sent (§MM20), so a pass between
  the walk and the send already sees the source held.
- **Called from `geng_process:send/4` and `geng_client`'s `call/5`,
  `call_direct/3` and `cast/4`**, with the pid the value goes to. The `beam`
  package's `Beam.Process` and `Beam.Client` say what a source in a message
  or a request does now.

Three things in §MM21's list and the companion's §10 did not survive a look at
the code:

- **`sendAfter` needs no door, and is broken for another node.**
  `erlang:send_after/3` answers `badarg` for a pid of another node (OTP
  27.3.4.17, a peer started from this host), so nothing leaves through it, and
  `Beam.Process.sendAfter` to such a pid crashes its tree where `send`
  works. That is in the register. *Fixed the same day as D573
  (`m2-interop.md` §EI29): a timer to another node is a process here, which
  calls this door when it sends.*
- **A server's or a state machine's reply needs no door.** Each callback is a
  tree of its own, and D569's `tree_end` hands its kept sources on only to a
  `Task.parallel` parent; any other tree's are left unregistered, so no pass
  ever looks at the reply's source, sent anywhere. Example E of the companion
  is kept today. If a server's sources are ever registered across callbacks,
  the reply is where the door goes, with the caller's pid in `From`.
- **The walk has no budget, and no fallback.** §MM21's fallback marked every
  source the tree registered, which a reply's tree no longer has; and a send
  to another node encodes every word of the term, sharing flattened, so a walk
  of every word is the same order as the send itself
  (`bench/memory/beam/beam_edge.erl`, three runs):

| | walk | `term_to_iovec`, the encoding a send to another node makes |
|---|---|---|
| a record of four fields, one a source, in a tuple | 0.22–0.40 µs | 1.7–2.3 µs |
| 10,000 small maps, 230,000 words | 0.94–1.0 ms | 0.65–0.68 ms (one run 14 ms) |

A send to a pid on this node pays one `node/1` comparison, which a million
of did not separate from a loop without it (−0.00 to 0.10 ns a send).

### How it is held

`interop/process-remote` grows two lines: a source sent to a process on the
peer node, by `send` and by `cast`, a reader on this node handing each event
to a collector, 300 sources made and dropped so the pass runs, then the peer
told to emit three events with `geng_rt:emit/2` (not a handle, whose own door
would keep the source). Before D572 both printed "nothing arrived", the pass
having ended the source and erased its reader; now both get `[1,2,3]`.

`geng_rt_rules` has two rows more (106): a source sent to a process on this
node that drops it is freed (1 of 1,000 left, the one the last pass ran for),
and a source inside a closure inside a map inside a list sent to a pid of
another node, made from its external form, is kept (1,000 of 1,000). With the
node comparison taken out the first fails; with the escape taken out, or
closures not walked, the second; nothing else does.

### What it leaves

Erlang code on this node that is sent a source and relays it to another node
(the companion's Example C): the send it was given was local, so nothing is
marked, and once it drops its copy the pass frees the source. The raw term is
nothing Erlang code is promised (D370; `Inbound` believes a `Source`,
§EI23); the handle, which is how Erlang is meant to get a source, has its own
door (D570). It is documented in `Beam.Process`, and it is the first entry of
the register's item for each target's release notes, which Gilbert asked for
on the same day.

**Gates.** The ten gates other than `fmt-fuzz` pass, with the runtime
regenerated and the fork rebuilt over it (4,749 s; `run` 2,651 case-runs,
2,251 pass, 41 diverge, 359 skip, as before).

## MM23 · Doors for a `Process.Id`: what they cost (survey, 2026-10-04)

§MM17.1's second question. Today a reader with a `release` frame is never
taken by the pass, since its `Process.Id` is a reference no count sees and a
kill naming it must still run its handler (§MM17, part 2). §MM17 leaned
towards leaving that alone, and said the doors built for sources might serve
`Id`s too. Gilbert asked what doors for an `Id` would really cost. They do
not serve as they are: a door for a source needs only the node's edge, and
one for an `Id` needs every exit. Two ways to build them were measured end to
end, each as a patch to a built program's copy of the runtime
(`bench/memory/beam/id_doors.sh`, `id_doors_patch.py`, `beam_id_doors.erl`).
Nothing in `packages/` changes in this section. *Gilbert chose B, the counted
`Id`, built as D574, §MM24; `id_doors.sh` patches the runtime as it was before
it.*

### What a door for an `Id` has to watch

**A `Process.Id` matters only in its own tree.** `task_kill/1` looks the
`Gid` up in the calling process's dictionary (`rawkill/1`), so a kill from
any other tree, or from a `Task.parallel` child, finds nothing and answers
`{}`. A freed reader can be told apart only by an `Id` that leaves the tree
and comes back to be killed. Every place an `Id` can wait outside the tree's
heap is therefore a door. D572 needed only the node's edge, since a source's
tag is counted on every heap of this node (§MM21). A reference is counted
nowhere, so for an `Id` every exit from the tree's process is a door, the
local ones included:

| door | how a value crosses |
|---|---|
| `Beam.Process.send`, `sendAfter`, `monitorMessage`; `Beam.Client.call`, `callWithin`, `cast`; a server's and a state machine's reply | `Outbound` |
| `Beam.Table.set`, `setIfAbsent` | `Outbound`; the row is kept |
| `Log.log`, `Beam.Supervisor.startChild` | `Outbound` |
| an `erlang` row handed a function or a type variable | 7 of core's and the packages' 54 `erlang` rows take a function (`Time.everyWith`'s message function is kept by its ticker), 5 more a type variable |
| `Task.parallel` | the child's task, closure and all, is copied to another process |
| a root answering Erlang | `outward` in `Emit` |

What is not a door: `Process.spawn` and the scopes (`concurrent`, `race`,
`map2`), which stay in the tree's process; a `Source`, which Geng code cannot
emit into (it exposes `new`, `next` and `close`), so that only an extern puts
values in its queue; and the keys `Table.get`, `member` and `remove` look up,
which are copied for the lookup and not kept.

### A · A walk at every door

Every value crossing a door is walked for references, closures included, as
D572's walk looks for sources, and each reference naming a Geng process of
the tree marks that process escaped for good. A local send is walked too,
where D572 pays one node comparison.

| `beam_id_doors.erl`, three runs | walk | what the door already does |
|---|---|---|
| a record of four fields, one an `Id` | 0.13–0.15 µs | send 0.16–0.21 µs, ETS insert 0.08–0.10 µs |
| the same with no `Id` in it | 0.08–0.11 µs | |
| the record inside a closure | 0.14–0.16 µs | |
| 10,000 small maps, 230,000 words | 650–830 µs | send 430–660 µs, ETS insert 480–550 µs |

**The walk costs as much as the copy the door already makes.** Measured end to
end, `Sets.geng`'s 5,000,000 `Table.set`s of a four-field record take
1.20–1.23 s and 1.96–2.06 s with the walk in `geng_table:set/5`: 0.16 µs
more a set, +75% of the run after start-up (about 0.16 s). Every program that
sends or stores pays it at every crossing, whether or not it ever spawns.

What the walk would still miss: an extern taking a function or a type variable
must be walked too, or it is a hole, and every new extern is another. The
mark is for good, so an `Id` that was ever sent anywhere keeps its reader for
the rest of the tree's life, as today's rule keeps every bracketed reader.

### B · A counted `Id`

**`Process.spawn` answers `{geng_id, Gid, Tag}`**, where `Tag` is a 66-byte
binary of its own (a size no source's tag has) that the process's entry also
keeps. The BEAM then counts every reference to it on this node, on any heap,
in any queue, in any table, as it counts a source's tag (§MM16). A bracketed
reader parked on a garbage source, and not reached by the mark, is a
candidate. It is kept only if its tag has a reference that is not on this
heap. `process_info(_, binary)` lists binaries by address and not by
content, so a helper process holding nothing else is sent each candidate's
tag, to learn its address and count, and this heap's references to those
addresses are counted once a pass. An escaped candidate is marked for good
and is a root from then on. Any other candidate is freed with its source, its
handler not run, as on node and natively. D572's walk at the node's edge finds
`{geng_id, ...}` as it finds sources, and marks it. Scope children and the
tree's main process are as before; only `Process.spawn`'s `Id`s carry a tag.

The count sees every holder on this node (the tag alone 1, in a table 2, in
another process's queue 2, once that process has gone 1).

| `beam_id_doors.erl`, three runs | as built | counted |
|---|---|---|
| making the `Id` | 0.008–0.010 µs (`make_ref`) | 0.125–0.128 µs |
| making the entry and the `Id` | 0.057–0.065 µs | 0.177–0.190 µs |
| a live spawned process's entry and `Id` | 36 words | 58 words, and 128 B off the heap |
| the pass, a pass with candidates | — | the heap's list once: 7 µs, 39 µs, 11.8 ms with 0, 1,000, 100,000 other `Id`s on the heap |
| the pass, a candidate | — | 0.66–0.99 µs, once, since the verdict is kept |

End to end, three runs each, wall time of `erl` running the built program and
its peak resident set:

| program | as built | B | A |
|---|---|---|---|
| `Spawns.geng`: 2,000,000 `Process.spawn`s of a task that does nothing | 0.91–0.93 s | 1.29–1.35 s | |
| `Sets.geng`: 5,000,000 `Table.set`s | 1.20–1.23 s | 1.18–1.21 s | 1.96–2.06 s |
| `Bracketed.geng`: 100,000 bracketed readers abandoned | 7.36–7.49 s, 688–765 MB | 1.45–1.46 s, 118–130 MB, no handler runs | |
| `KilledLater.geng` (§MM17): the `Id` kept in a table, killed | `killing`, `released`, `done` | the same | |
| `Kept.geng`: 10,000 of those workers, 30,000 sources made, all killed | 0.91–0.97 s, 215–230 MB, 10,000 `released` | 1.10–1.15 s, 10,000 `released` | |

**B costs a spawn about 0.2 µs**: 0.38 µs a spawn after start-up as built,
0.58 counted, more than the 0.12 µs the tag costs alone, since the binaries
off the heap also make the scheduler's process collect sooner. A program pays
nothing more at any door. `Kept.geng` is the worst case found: every worker is
a candidate at the pass after it starts, asked about once (about 17 µs a
worker, the heap's list included) and kept.

What B leaves: the hole D572 leaves for a source. Erlang code on this node
that is sent an `Id` and relays it to another node holds no count once it
drops its copy (`m3-outbound-door-choice.md` Example C), and neither does an
`Id` that Erlang code turns into bytes and back. `Inbound` believes a
`Process.Id`, as it believes a `Source`, and Erlang code is promised nothing
about either. A copy that is garbage on another heap keeps a reader until that
heap is collected, which is the safe direction.

### What leaving it costs

`Bracketed.geng` is `accept/source-abandoned-readers` with the reader inside
a `bracket`. As built it keeps all 100,000 readers: 5.7–6.5 KB each
(§MM15 had 5.4 KB without the bracket), and about 60 µs each in time, because
every kept reader is a root that every later pass walks. With B it runs as
the case without the bracket does (1.21–1.25 s, 116–119 MB, §MM18). No corpus
case, bench or package abandons a reader inside a bracket.

### MM23.1 · For Gilbert

| | every spawn | every door | an abandoned bracketed reader | a reader whose `Id` is somewhere no count sees |
|---|---|---|---|---|
| leave it | — | — | kept: 5.7–6.5 KB, 60 µs of passes | kept |
| A, a walk at every door | — | about the copy again, +75% on a table loop | freed if its `Id` never crossed | kept, if every door and extern is walked |
| B, a counted `Id` | +0.2 µs, 22 words and 128 B while it runs | — | freed | freed; a later kill finds nothing and its handler does not run |

A pays at the place every program goes through, more than the copy it sits
beside, to free only readers whose `Id` never crossed a door. It is ruled
out. That leaves leaving the reader alone against B.

*Leaning: B.* It frees what node and native free, at the one place `Id`s are
made, and costs nothing at any door. Its hole is D572's: a value relayed by
Erlang code, which is promised nothing about it. Two things weigh against it.
In that hole the failure is a release handler that never runs, where leaving
the rule as it is fails only by a leak. And the leak B fixes is in no program
we have, while its 0.2 µs lands on every `Process.spawn`.

## MM24 · A counted `Process.Id` (D574), 2026-10-04

§MM23.1 answered: Gilbert took B. **D574 · A `Process.Id` on the BEAM is
`{geng_id, Gid, Tag}`, where `Tag` is a binary of the process's own that the
BEAM counts. A reader inside a `bracket`, parked on a source the pass frees
and not reached by the mark, is freed with it unless something other than its
tree's heap holds its `Id`. Its handler does not run, as on node and
natively.**

### How it is built

- **`task_spawn/1`** makes the `Gid` and a 66-byte tag (`?ID_TAG`, a size no
  source's 65-byte tag has), puts the tag in the entry as `id_tag`
  (`new_proc/4`), and answers the triple. `task_kill/1` takes the triple.
  Scope children and the tree's main process have no tag, and are as before.
- **`parked/5`** treats a reader with a `release` frame as parked when its
  entry has a tag and no `id_escaped` mark. After the first mark,
  **`ids_escaped/1`** is asked about the bracketed parked readers the mark did
  not reach. A helper that monitors the tree is handed each tag in turn, and
  answers its binary's address and count from its own `process_info(_,
  binary)`, collecting between questions so that it holds one tag at a time.
  This heap's references to those addresses are then counted once. A count
  above them and the helper's own one has escaped. The reader is marked
  `id_escaped`, goes into the second mark with the escaped sources, and is a
  root at every later pass. Any other is erased with the readers the pass
  frees.
- **The node's edge** (`leaving/2`, D572) finds `{geng_id, ...}` in the term
  as it finds sources, and marks each `Id` of this tree escaped.
  `geng_process:send_after/5` to another node's pid marks the message's `Id`s
  when the timer is set (`ids_leaving/2`), since the timer sends later from a
  process of its own (D573), where the tree's entries are not. A timer
  cancelled after that keeps those readers, which errs towards a leak.
- `Geng.Beam.Inbound` already believed a `Process.Id`, and `Geng.Beam.Spec`
  gives it `any()`, so the backend does not change.

### What it costs

The built runtime, three runs each, the programs of §MM23 (wall time of `erl`
running the built program, and its peak resident set):

| program | before | D574 |
|---|---|---|
| `Spawns.geng`, 2,000,000 spawns | 0.91–0.93 s | 1.23–1.32 s |
| `Sets.geng`, 5,000,000 `Table.set`s | 1.20–1.23 s | 1.21–1.23 s |
| `Bracketed.geng`, 100,000 bracketed readers abandoned | 7.36–7.49 s, 688–765 MB | 1.45–1.48 s, 111–124 MB, no handler run |
| `KilledLater.geng` | `killing`, `released`, `done` | the same |
| `Kept.geng`, 10,000 workers' `Id`s in a table | 0.91–0.97 s, 10,000 `released` | 1.13–1.14 s, 10,000 `released` |

That is 0.17–0.2 µs more for a spawn, and 22 words and 128 bytes off the
heap for each spawned process while it runs (`beam_id_doors.erl`, §MM23). A
door costs nothing more.

### How it is held

`accept/source-bracketed-readers-freed` is `Bracketed.geng` under a 150 MB
bound on peak memory, as `source-abandoned-readers` is: before D574 the BEAM
peaked at 688–765 MB on it. It passes on every target. Node and native free
the readers without their handlers, so the expected output is the total
alone.

`geng_rt_rules` has 111 rows. The row that kept every abandoned reader with a
release frame gives way to six:

| row | what it holds | fails when |
|---|---|---|
| 1,000 bracketed readers abandoned, their `Id`s dropped: freed, no handler run | the rule | readers with a tag are not parked |
| … whose `Id`s another process holds are kept, and their sources | the count, another heap | the verdict is always "not escaped" |
| … whose `Id`s are in a table are kept | the count, a table | the same |
| … whose `Id`s in a closure went to another node are kept | the edge | `leaving/2` does not mark `Id`s |
| … whose `Id`s a timer will send to another node are kept | `ids_leaving/2` | it marks nothing |
| a bracketed reader killed by an `Id` read back from a table runs its handler | `KilledLater` | the verdict is always "not escaped" |

Each part taken out fails its rows and no others. One old row moves: "a pass
over its budget keeps every source" leaves 199 sources where it left 99. Each
sleeping process's entry keeps its tag, a few words more for the mark, and
the pass before the last is now over its budget too. With the tag left out
of the entry, the row gives 99 again.

### What it leaves

An `Id` that leaves the node without passing Geng's own sends is not counted
there. That is the case when Erlang code it was handed relays it to another
node, as for a source (§MM22), or when a `Task.parallel` child sends its
parent's `Id` there, since the child's dictionary has no entry to mark. Once
nothing on this node holds such an `Id`, a bracketed reader it names is freed
and a later kill finds nothing. Both are in the register's release-notes
item. An `Id` turned into bytes by Erlang code is nothing Erlang is promised.

**Gates.** The ten gates other than `fmt-fuzz` pass, with the runtime
regenerated and the fork rebuilt over it (4,719 s; `run` 2,662 case-runs,
2,261 pass, 41 diverge, 360 skip, the new case's eleven runs ten passes and a
skip). `core-golden` and `fmt` first failed only on the new case's missing
goldens; with them recorded, and `wire`'s `SIZES` and `COVERAGE` counting its
module, both pass (1,686 s).

## MM25 · A record update's copy allocated before its base was made (Dnene92, 2026-12-04)

**Found** by puritty's app tests built for Windows. They crashed on
beelink1 with an access violation, in `TmuxMode`'s suite and only with
`-v` off. The crash came after puritty's drift check (`docs/tmux.md`
TM173) was added, and the build before it passed. Under Wine the crash
was the same: `geng_string_equal` in an `Array.member`, reading through
`0x5778`. The crash depended on the collection schedule only. With
`GENG_NURSERY` at 4 MiB (the default) and 3.75 MiB it crashed; at 64 KiB,
1, 2, 4.125, 8, 16 and 256 MiB it passed. Linux passed at every size. The
tests built for Linux with `-DGENG_GC_STRESS=4000` failed on Linux too,
both with the drift check and without it:

```
geng-c-gc: a pointer into the nursery that is not to an object, in a pinned object whose header is 0x1f0028
```

One test was enough to set it off: puritty's "a stream naming more panes
than a session keeps", which reads output for 1,100 panes. gdb put the
collection inside `TmuxMode.endRun`, called from
`{ (endRun acc0) | run = … }`. The backend printed that update as:

```c
struct R *geng_u = geng_alloc(sizeof *geng_u, ...);   /* every field unset */
*geng_u = *(struct R *) g_app__TmuxMode__endRun(NULL, v_acc0);
```

The copy was allocated, and then the call that makes the record it copies
was made. A collection that call started found the copy's pointer on the
stack, pinned it, and scanned its five pointer fields, which were still
unset. In a stress build, a freed chunk is filled with a pointer to no
object, and the check catches it. In a plain build the fields hold what the
chunk held before. A pointer there that leads to a chunk freed since is
forwarded as if it were live. Puritty's tests read a string through one,
on Windows' schedule.

**Dnene92: a record update's base is made before its copy is
allocated.** `Print.geng`'s `XUpdate`, when not in place, now binds the
base to `geng_u_<id>_b` first, then the fields' temporaries, then
allocates and copies. The fields' values are still stored after the copy,
when every field is set, so a collection one of them starts sees a whole
record. The in-place update was right already: it allocates nothing, and
makes every value before it writes a field. Arrays were right too:
`geng_array_alloc` zero-fills, and a collection in the middle of a fill
was answered by review-2026-11-21 N1. The order the effects run in moves
the way D506 asks: the base's call now runs before the fields' calls
where it ran after them.

**Held** by `accept/record-update-of-a-call`, which updates the record a
function that allocates answers, 1,000 times in 3,000 steps. Before the
fix it fails on `geng-c-gc` with the message above (header `0x70020`).
With it, it passes on every target. Puritty's app tests on Windows pass
again (TM173). The whole of puritty's app suite, built for Linux with
`-DGENG_GC_STRESS=4000` and this fix alone, passes 928 of 928 in 5,633 s.

**The rest of the C, reviewed for the same fault, 2026-12-04.** Four
reviewers read the C side by side:
- the C backend's printer;
- the runtime;
- the C in geng-lang's packages (`core`, `os` and the rest);
- puritty's C, which is in its own repository.

Each looked for:
- an object whose pointer words are still unset when something can
  allocate;
- a young pointer stored after an allocation without the barrier;
- headers that do not match their structs;
- pointers kept where the collector does not look.

They found these, and each is now fixed:

| where | what | how it can fail | held by |
|---|---|---|---|
| `core` `geng_core_time.c`, `Time.every` | the ticker's `timer` field written only after `geng_timer_start`, which allocates; then no barrier | a collection in the call scans the ticker, its environment, with the field unset | `accept/time-every-many`: before, `geng-c-gc` reports header `0x160030`; after, passes |
| runtime `geng_rt.c`, `scope_run` | the scope is allocated old, and `procs` was stored into it without the barrier (`results`, the next line, had it) | a collection inside `pointers_alloc` scans the scope once while `procs` is empty and forgets it; the array is then unremembered and moves | read, not reproduced: `accept/task-scope-many` passed before the fix too, so it holds the scopes' cancelling, not this |
| printer, the record update (again) | the field values were made after the copy was allocated, and stored without the barrier | a copy that came back old (the nursery full of pinned objects, `N.full`) is scanned at the collection a field's call starts and forgotten; the young value stored after is unremembered | read; the shape was seen in the C. Every value is now made before the allocation, as the in-place update does |
| printer, `let rec` closures | a sibling stored into a closure made before it without the barrier | the same: the first closure old under `N.full` | read; the barrier added |
| printer, `hasPointer` | a struct whose only pointer is a slot (`S`) would be atomic | not reachable today: no record, constructor or capture has a slot | a slot now counts as a pointer |
| printer, `constantTable` | a BigInt literal admitted to a static table, where it is a call | not the collector's: the program did not compile ("initializer element is not a compile-time constant") | `accept/bigint-literal-table` |
| `os` (Windows) `geng_os_directory.c` | an empty directory's one name stored without the barrier | none found: the array is old only when the name is too | the barrier added, as every other store in the package has |
| puritty `ssh_crypto.c`, `open` and `aesCtr` | a pointer into a bytes value's data kept across the copy's allocation | if the data is more than 4 KB into an old block nothing else holds, a whole collection in the allocation frees it (D521) | read; the copy now reads the data through the value after allocating |

Their other notes, not changed:
- `geng_array_like` and `geng_array_alloc_unset` set `pointers` to 1, so
  copying an array of slots would lose its slot form. Only the scheduler
  has such arrays, and none of them reaches those primitives.
- A transient's key epoch wraps at 65,536 collections. That costs speed
  only.
- `core`'s time-zone bytes are allocated with `geng_alloc` and not
  `geng_alloc_atomic`, so a zone file larger than a chunk is scanned
  conservatively. That can keep memory alive longer, but cannot crash.
