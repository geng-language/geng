# M4 · Freeing what ownership proves dead (survey, 2026-11-01)

*The ownership mark is written `taken` here; it was `moved` until 2026-11-07
(Dnene18, `open-items.md`), and commit messages before then use that word.*

Status: **survey, answered 2026-11-01 (§FR9, D1026–D1030): all five
leanings taken. D1026 built the same day (§FR11)**; D1027 surveyed in
`m4-owned-pages.md` and answered (D1031–D1035). The
survey's measurements are a hand-patched build of puritty's `core-bench`
(`bench/owned-free/`), whose frees stand in for a proof. §FR10 answers
whether Geng should map memory ahead as Ghostty is thought to.

Governing decisions: **D5**/**D47** (Boehm is the native collector,
revisitable for performance), **D554**–**D566** (the nursery in front of
it), **D590** (a full collection scans the nursery's chunks in use as
roots), **D914** (reference counting in place of the collector: no, on
`m4-unique.md` §UQ4's measurement), **D915** (a precise collector:
registered, not now), **D918**–**D922** (affine builders, `m4-own.md`),
**D963** (every build is checked).

puritty's §VC35 left the core 1.35 times Ghostty's time on one input, a
line of 10,000 rows resized 20 times (`vt-core.md` §VC32's method). Gilbert
asked why. The answer was memory (§FR2), and Gilbert asked two more
questions: whether Geng should give up the collector, and what to think of
memory handling here. Puritty is an exercise of Geng, so Geng's design may
change. This survey measures what freeing the resize's dead buffers would
buy, at the point an ownership proof would free them. It then asks what a
proof needs, and what would be left for giving up the collector to win.

## FR1 · What was asked, and what was found

| found | § |
|---|---|
| **The core's resize is not slower than Ghostty's. Its first resizes are.** After about 20 resizes the core takes 0.31 ms of user time a resize against Ghostty's 0.35, and at 100 resizes the totals are level. The first 20 pay for the collector's small heap: about 10 full collections of 0.5 ms each, where later resizes need one every other resize, and 7,400 page faults as the heap grows from 8 to 33 MB. A heap that starts at 32 MB has the same faults and 4 collections, and takes 3 ms off the 20 (§FR10) | FR2, FR10 |
| **Ghostty does not size its memory ahead.** Its pages come from a pool as the scrollback fills, and its reflow hands each old page straight to the next new one (`recycle_node`), so a resize runs in the memory the history already has | FR2 |
| **A resize leaves 2.1 MB dead on the 10,000-row line, 17 MB on the 100,000-row line and 23 MB on `gitlog`**, none of it shared with what it built: the old ring's buffer and the old pages' text, row headers and style runs | FR3 |
| **Freeing them at the resize** takes the 10,000-row line's 20 resizes from 16 ms to 11 (Ghostty 10.4) and its 100 from 46 to 33 (Ghostty 42). Page faults fall by a third and full collections from 10 to 7. The 100,000-row line goes from 59 ms to 43, with 3 full collections where it had 20. The dump after the drag is the same byte for byte in every mode, on all five inputs | FR4 |
| **The ring alone, the half a proof has today, is the smaller half**: 16 to 13 ms, and nothing on the larger inputs. Three quarters of the bytes are the pages' `Bytes`, which are persistent and not affine | FR4, FR6 |
| **With those frees the collector costs a resize nothing measurable.** Freeing with no collector at all (`GC_DONT_GC`) is 10 ms and 34 against 11 and 33 with it. What is left is the resize's own work | FR4 |
| **`gitlog` does not move** (1,467 ms to 1,448 for 20 resizes of 542,000 rows). Its time is the cutting of lines that are not plain, not memory | FR5 |
| **While output is fed, the collector already costs little**: 3 to 6 full collections over 8 to 26 MB of input, the longest 1.2 ms, and 86 minor ones for `gitlog`. G7's pauses were the marking of live scrollback over many panes, which freeing does not shorten. D900 and D901 answered those | FR5 |
| **The ring's free is provable now.** `Array.Builder` is affine (D921), and the checker knows where one is dropped. The pages' free needs the pages held affinely, an inference over persistent values, or a count on large blocks | FR6 |
| **Giving up the collector would win nothing more here than freeing at an affine drop.** The case against it stands on D914's reason, now measured on puritty too | FR7 |

## FR2 · Why the first resizes are slow, and how Ghostty avoids it

`core-bench FILE resizes N 80 50 2000000000` and Ghostty's `gdrag FILE N 80
50 0 0`, the 10,000-row line, neither with a limit. Times are perf's
`user_time` and `system_time` with the feeding (N = 0) taken off, the mean
of 10 runs:

| | core, user | core, system | Ghostty, user | Ghostty, system |
|---|---:|---:|---:|---:|
| the first 20 resizes | 8.0 ms | 4.2 ms | 7.5 ms | 0.8 ms |
| each of the next 80 | 0.31 ms | 0.02 ms | 0.35 ms | 0.07 ms |

At 100 resizes each takes 41 ms, by its own clock, and at 200 the core takes 77–88 against
Ghostty's 82–86. §VC35's 1.35 is the start of a run.

The split between user and system time is the kernel's tick sampling,
1,000 a second on this machine, so over runs of 10 to 20 ms it is a
sample, averaged over 10 runs. What is not a sample is below: the faults,
the collections and §FR10's heap that starts large.

**The heap grows, and collects often while it is small.** In the first 20
resizes the core faults 7,400 pages, about 29 MB, and in the next 80 about
500 more. The collector's
heap grows from 8 MB after the feeding to 33 MB (`GENG_NURSERY_STATS`'s
`heap_bytes`), while the live data, the pages' text and the ring, is about
5 MB. Over the 20 resizes the core allocates 63 MB of large arrays straight
into Boehm, and the nursery promotes 22 MB more into it. Boehm sizes its
heap to what is allocated between collections (D590 sets its floor to the
nursery's 4 MB budget), so the heap grows until a collection frees enough
for the next resize. Ghostty faults 3,100 pages in its first 20 resizes, and
6,400 while the file is fed against the core's 2,400.

The faults are not most of the gap. While the heap is small, Boehm
collects before it grows, so the first 20 resizes run 10 full collections,
about 0.5 ms each by `GC_PRINT_STATS`. The next 80 run 34, fewer than one a resize.
§FR10's heap, which starts at 32 MB, has the same 7,400 faults, 4
collections, and takes 14 ms to 11.

**Ghostty's pages.** `PageList.zig` preheats its page pool with 4 pages,
which on Linux are address space only. A page is a fixed grid, 215 by 215
cells as `std_capacity`, and the pool hands one out as the scrollback fills.
That is the 6,400 faults of its feeding. A column reflow destroys an old
page for about every new page it makes. It keeps the old one in
`recycle_node` and gives it to the next new page, skipping the pool, since
returning a page to the pool decommits it and taking one back recommits it,
"a significant part of reflow cost". A resize therefore needs about the memory the
history already holds. It does not size anything ahead. It frees each page
at the moment it knows the page is dead.

**The core never says so.** A resize builds a new ring (`newScreen`), new
pages (`recut`) and rows between them, and leaves the old ones for the
collector to find. A full collection follows about every other resize, and
each scans the nursery's chunks in use as roots (D590), about 9.5 M
instructions, more than a resize's own work. With `GC_DONT_GC=1`, 20
resizes take 38 M user cycles where they took 53 M. The collector is about
28% of a resize's user time on this input, early and late alike.

Two more things make the first resize cost more than the later ones. It moves the
ring's 513 rows of history into pages a cell at a time (`packRows`,
`pushUtf8`, 2.7 M instructions), and it decides which pages are plain
(`settlePlain`, 0.56 M). Later resizes begin with the history already in
plain pages. A smaller nursery, `GENG_NURSERY=1048576`, takes the 20 resizes
from about 14 ms to 10.5 and the 100 from 40 to 33.5. It lowers Boehm's floor
with the nursery's budget, so the heap grows less. It is a setting for every
program, and D561 chose 4 MB on other measurements.

## FR3 · The experiment

`core-bench` is built with `--debug-info`, which keeps its C and a
`compile.sh` (D1002), and `bench/owned-free/apply.py` puts one call after
`resizeScreen` calls `rebuild`. That is the point where the old screen and
the old pages have been read for the last time, and the new ones are built.
`GENG_EXP_FREE` says what the call frees:

- **1, the ring.** The old `Screen.cells`, a `Builder Int64`, is a
  transient handle on one exact array in Boehm (a buffer of 563 rows of 161
  or 81 cells, 725 or 365 KB). Its rows were copied out by
  `Builder.slice`, which copies (`geng_prim_tr_slice`). The call frees the
  buffer with `GC_free` when it is old and is not the new ring's.
- **2, and the pages.** For each old page, the blocks its `text`, `heads`
  and `runs` are in: a `Bytes`'s `buffer`, else its `block`, else the
  struct itself when the bytes are inside it. Each block is freed unless a
  new page's `Bytes` names it or holds data inside it, a set built first
  from every new page. The set stands in for the proof. It found no block
  shared on any input, so V22's slices are copied into new pages by
  `Bytes.flatten`, as §VC33 says.

**Freed, over 20 resizes** (`GENG_EXP_STATS=1`):

| input | blocks | bytes | of which the ring |
|---|---:|---:|---:|
| one line, 10,000 rows | 2,298 | 42.7 MB | 10.9 MB |
| 10,000 short lines | 1,500 | 21.8 MB | 10.9 MB |
| one line, 100,000 rows | 23,418 | 337 MB | 10.9 MB |
| 100,000 short lines | 15,580 | 125 MB | 10.9 MB |
| `gitlog.txt` | 129,770 | 451 MB | 10.9 MB |

**It stays right.** After `drag 20 80 50 2000000000` the dump's hash is the
same in modes 0, 1 and 2 on all five inputs, so the screen, every row of
the history and its widths are unchanged.

**A trap on the way.** The first version kept its set in two static arrays
of 8 MB. The nursery scans the program's static data for pointers at every
minor collection (§MM12 step 1). The run got slower, and the set's words pinned young
objects, so fewer were old and only 920 blocks were freed where 2,298
were. The set is now `malloc`ed, which nothing scans. Anything a runtime
keeps in static data costs every collection.

## FR4 · What it buys

`bench/owned-free/matrix.sh`: the median of seven of `core-bench`'s own
times, and user and system time, page faults and full collections with the
feeding taken off. Ghostty is `gdrag`, the median of seven:

| input, resizes | none | the ring | ring and pages | none, no collector | ring and pages, no collector | Ghostty |
|---|---:|---:|---:|---:|---:|---:|
| one line of 10,000 rows, 20 | 16 ms | 13 | 11 | 15 | 10 | 10.4 |
| one line of 10,000 rows, 100 | 46 | 38 | 33 | 60 | 34 | 42.1 |
| 10,000 short lines, 20 | 12 | 13 | 10 | 13 | 10 | 15.9 |
| 10,000 short lines, 100 | 53 | 50 | 48 | 57 | 46 | 75.6 |
| one line of 100,000 rows, 20 | 59 | 57 | 43 | | | 172 |
| 100,000 short lines, 20 | 81 | 82 | 68 | | | 365 |
| `gitlog.txt`, 20 | 1,467 | 1,478 | 1,448 | | | 2,186 |

The 10,000-row line, 20 resizes, in detail:

| mode | user | system | faults | full collections | heap after |
|---|---:|---:|---:|---:|---:|
| none | 10.6 ms | 5.2 ms | 7,345 | 10 | 33.6 MB |
| the ring | 10.3 | 3.7 | 7,029 | 10 | |
| ring and pages | 7.6 | 3.1 | 4,833 | 7 | 25.2 MB |
| none, no collector | 5.1 | 12.8 | 19,859 | 0 | |
| ring and pages, no collector | 6.1 | 5.4 | 9,653 | 0 | |

On the 100,000-row line, full collections fall from 20 to 3 and faults from
18,324 to 6,346. On 10,000 short lines the heap after 20 resizes falls from
17.7 MB to 8.9.

What the tables say:

- **The pages are most of it.** The ring alone moves only the 10,000-row
  line, and not the inputs whose scrollback is large, since it is 545 KB a
  resize however long the history is.
- **The collector has nothing left to cost a resize** once the dead buffers
  are freed: the no-collector columns are level with the freeing ones.
  The collector's cost on a resize was what it was not told.
- **With no collector and no frees, the time is worse**: 60 ms against 46
  for 100 resizes, all of it page faults (82,000) for memory never reused.
  Not collecting is not the same as freeing.
- **The first 20 resizes reach Ghostty's time** (11 ms against 10.4), and
  over 100 the core is 22% under it (33 against 42).

The experiment's build is the harness's with `-g` added. Its mode 0 is
`core-bench`'s time to within the runs' spread, 13–16 ms for the 20.

## FR5 · What freeing does not reach

- **`gitlog`'s resize is work.** Of its 1.45 s for 20 resizes, freeing 451
  MB saves 19 ms. Its lines have colour, so they are cut on their bytes
  (§VC31), not by V22's arithmetic. §VC34 left that open, and it is a
  puritty question.
- **The rows between the old ring and the new.** `flowFrom` makes an array
  a row (`ringRowOf`), `splitLine` makes them again at the new width, and
  `rebuild` copies them into the new ring. They are young, but a resize
  allocates 2.5 MB young and they live across it, so the nursery promotes
  22 MB of them in 20 resizes. That is most of what the heap still grows by in mode 2
  (4,833 faults). Rows written straight from the old ring into the new one
  would not be allocated at all. That too is puritty's code.
- **Output.** While a file is fed the nursery already does the work:
  `gitlog`'s 25.8 MB allocate 345 MB young, promote 6.5% of it, and run 3
  full collections, the longest 1.2 ms. `ls` runs 6, the longest 0.6 ms.
  Little dies old during output, so freeing has little to free there.
- **Pauses (G7).** `m4-puritty.md` §VA7 measured 16 to 62 ms pauses over
  4 to 8 panes, every one a full collection marking live scrollback.
  Freeing makes full collections rarer on resizes. It does not shorten the
  marking of what is live. D901 (cold pages as one `Bytes`, which Boehm does
  not read) and D900 (atomic strings) answered that.

## FR6 · What a proof needs

**The runtime piece is small.** A primitive that gives a block back to
Boehm (`GC_free`), called only on a block that is:

- **old.** A large array or bytes is always old, since it is too large for a
  chunk. A young one is reclaimed by the next minor collection anyway, and
  freeing it is not allowed.
- **the start of its object**, which a transient's `link` and a `Bytes`'s
  `buffer` or `block` are.
- **referenced by nothing**, which is the proof's half.

A word on the stack that still holds the address is harmless. Boehm's
conservative scan only keeps blocks alive, and a freed block is reused
like any other. What would break is a real reference, which is what the
proof rules out.

**The ring: provable now.** `Screen` holds a `Builder`, so it is affine
(D921, D922). `resizeScreen`'s `s` is not marked `taken`, so it only looks
(D920), and its caller `Vt.resize` drops the old screen after the call: it
takes the term `taken` and builds the new one. The checker already knows
every point where an affine value is dropped, used for the last time
without being moved on. At such a point the compiler can emit the free of
each builder buffer the value holds, with one test at run time: the handle
is `OWNER`. A `FROZEN` handle's buffer may be an `Array` that `toArray`
handed out, which is persistent, so it is left to the collector. This is
Rust's drop and OxCaml's region exit, on the types Geng already checks.
JavaScript and the BEAM do nothing at the same point.

**The pages: not provable today.** A `Page` is a record of three `Bytes`
and two `Int`s. `Bytes` is persistent: it may be shared freely, and a slice
is a view into another's block, kept alive by the interior pointer
(D488). The checker says nothing about it. The experiment found no
sharing, but a dump, the alternate screen or a host holding a row could
have kept a view, and nothing in the types forbids one. Three ways to
prove it:

- **a. The pages hold their bytes affinely.** If a cold page's text were an
  affine buffer, a `Bytes` builder or an owned `Bytes` type, then `Back`,
  whose `pages` is already a `Builder Page`, would own them, and `recut`
  consuming the old pages would drop them. The proof is the ring's. Reads
  of a page (the dump, a search, the renderer) borrow. A row handed out as
  a `Bytes` is a copy or a view whose lifetime the checker bounds. This is
  a change to puritty's types and needs an owned bytes type in `core`.
- **b. Inference over persistent values.** D913's analysis (`m4-unique.md`
  §UQ9 A) widened from builders to any value whose only reference dies at
  a known point. It is fragile across modules (§UQ9 B), and views make
  `Bytes` the hard case: a slice shares its block, so the analysis must
  follow every slice to know the block is dead.
- **c. A count on large blocks only.** Count references to a `Bytes` block
  over some size, and leave everything small to the collector, as Swift's
  copy-on-write buffers count. It needs an increment and decrement at
  every copy of a `Bytes` to such a block, which is D557's and D914's cost
  on one type. It needs no proof, and it is the only one of the three that would also free a
  persistent buffer nobody owns.

a is the one whose cost is visible in the program and whose failure is a
compile error, which fits D918's reason ("fragility becomes an error
rather than a silent slowdown").

## FR7 · Giving up the collector

Gilbert's question was whether Geng should abandon the collector. On
puritty's measurements:

- **Freeing what is owned gets what giving up the collector would.** With
  the dead buffers freed, a resize with no collector at all is level with
  one with it (§FR4). During output the collector already costs a few
  milliseconds per 25 MB (§FR5).
- **What the collector does that nothing else would** is the persistent
  sharing: rows, `Dict` nodes, closures, views into `Bytes`. Freeing that
  without it is reference counting everywhere, which D914 turned down
  because the collector is within 0.1 s of an arena that never frees on
  six programs of eight (`m4-unique.md` §UQ4). Puritty adds a seventh: once the owned
  buffers are freed, nothing is left for counting to win.
- **JavaScript and the BEAM keep their collectors.** Geng's semantics stay
  collector-shaped whatever the native runtime does, so giving it up
  natively is a runtime rewrite, not a simpler language.
- **What a terminal needs from memory** is short pauses and a heap that
  does not grow for nothing. Freeing at affine drops serves the second. A
  precise collector (D915), or an old generation of Geng's own
  (`m4-puritty.md` §VA7.6 I), is where the first goes if pauses come back
  in a shape D901 does not answer.

So my reading is a hybrid. Owned values (builders, and whatever holds
them) are freed where the checker sees them dropped, and shared,
persistent values are collected. That is the split D918 already draws for
writing in place, applied to freeing. It turns D918's guarantee into
memory as well: what is written in place is also freed in place.

One more runtime question, unmeasured, whatever is chosen: a full
collection scans the nursery's chunks in use as roots (D590), about 9.5 M
instructions each on these runs. A minor collection run first would leave
the nursery empty for it.

## FR8 · For Gilbert

1. **Free at an affine drop, natively.** The compiler emits the free of an
   `OWNER` builder's buffer at each point the ownership checker sees the
   builder dropped, and does nothing on JavaScript or the BEAM.
   *Leaning: yes.* It is provable today. On its own it moves puritty only
   a little (the ring, §FR4), but every builder in `core` and every program
   gets it. Its corpus cases would be a dropped builder, a frozen one that
   must not be freed, and a builder dropped inside a fold.
2. **Puritty's pages, held affinely (§FR6 a).** *Leaning: yes, after 1,
   as puritty's change with an owned bytes type in `core`.* It is
   three quarters of the bytes and the whole of the win on large histories.
   b is fragile and c is counting. Its survey would start with what reads a
   page and whether each read can borrow.
3. **Giving up the collector.** *Leaning: no, with §FR4's no-collector
   columns as the measurement.* The hybrid of §FR7 is the design to
   pursue, and D915 stays registered for pauses.
4. **How the comparison with Ghostty is made.** §VC32's 20 resizes in a
   fresh process count the core's start-up. *Leaning: report the first 20
   and the cost a resize after them, both, from now on.*
5. **The two puritty costs this found** (§FR5): rows copied through
   arrays between the old ring and the new, and `gitlog`'s cut of coloured
   lines. *Leaning: registered in puritty, after 1 and 2, since what is
   allocated changes once the pages are owned.*

## FR9 · Gilbert's answers (2026-11-01)

All five leanings of §FR8, as asked.

- **D1026 · A builder's buffer is freed where the ownership checker sees
  the builder dropped, natively.** At each point an affine value is used
  for the last time without being moved on, the C backend emits the free
  of every builder buffer it holds, when the handle is `OWNER`; a `FROZEN`
  handle's buffer may be an `Array` and is left to the collector. The
  buffer must be old and the start of its block (§FR6). JavaScript and the
  BEAM emit nothing. Its corpus cases: a dropped builder, a frozen one
  that must not be freed, and a builder dropped inside a fold.
- **D1027 · puritty's pages hold their bytes affinely**, after D1026, with
  an owned bytes type in `core` (§FR6 a), so that `recut` consuming the old
  pages drops them and D1026 frees them. It starts as a survey of what reads
  a page and whether each read can borrow.
- **D1028 · The collector stays.** Owned values are freed where the checker
  sees them dropped; shared, persistent values are collected (§FR7). D914
  stands, with §FR4's no-collector columns as puritty's measurement, and
  D915 stays registered for pauses.
- **D1029 · A comparison of resizes with Ghostty reports the first 20
  resizes and the cost a resize after them, both** (`vt-core.md` §VC32's
  method, amended in §VC36).
- **D1030 · puritty registers the two costs of §FR5**: the rows copied
  through arrays between the old ring and the new, and `gitlog`'s cut of
  coloured lines. Both come after D1026 and D1027, since what a resize
  allocates changes once the pages are owned.

## FR10 · Mapping memory ahead, as Ghostty is thought to

Gilbert asked whether Geng should allocate more memory up front, or map
it, as Ghostty does. §FR2 found Ghostty does neither to any size: its pool
starts with 4 pages of address space, and pages are mapped as the
scrollback fills. What it has is reuse. Still, Boehm can be given a heap
up front (`GC_INITIAL_HEAP_SIZE`, read at start), so it was measured.
`heap.sh` in `bench/owned-free/`, eleven runs interleaved, the median, and
user and system time, faults and full collections over five runs with the
feeding taken off:

| input, resizes | as built | heap 32 MB at start | frees (mode 2) | frees and heap 32 MB | Ghostty |
|---|---:|---:|---:|---:|---:|
| one line of 10,000 rows, 20 | 14 ms | 11 | 11 | 9 | 10.4 |
| full collections | 10 | 4 | 7 | 1 | |
| faults | 7,374 | 7,376 | 5,280 | 7,182 | |
| one line of 10,000 rows, 100 | 42 ms | 34 | 32 | 26 | 42 |
| full collections | 44 | 18 | 17 | 4 | |
| 10,000 short lines, 20 | 12 ms | 13 | 11 | 10 | 15.9 |
| full collections | 2 | 0 | 1 | 0 | |
| faults | 4,729 | 8,341 | 3,053 | 3,396 | |
| 10,000 short lines, 100 | 53 ms | 49 | 47 | 45 | 75.6 |

What it says:

- **A heap given ahead saves collections, not faults.** On the long line
  it has the same faults as the heap that grows, and fewer than half the
  collections, which is the 3 ms of the first 20 resizes (§FR2).
- **It depends on the input.** On the short lines it gains nothing in the
  first 20 and faults 8,341 pages where the heap that grows faults 4,729:
  a larger heap is collected later, so more of it is touched for the first
  time before memory is reused.
- **Freeing does as well on both, and does not guess a size.** With both,
  the long line's 20 resizes are 9 ms and its 100 are 26, under Ghostty's
  10.4 and 42.
- **Mapping ahead, or touching the pages ahead (`MAP_POPULATE`), would
  move the faults to the start and make them resident in every process**,
  whether a pane ever resizes or not. The faults are the smaller part
  here, so that is not worth it.

**So Geng need not map memory ahead.** D1026 and D1027 are the reuse
Ghostty has. A heap given at start is a setting that already exists
(`GC_INITIAL_HEAP_SIZE`), and whether an application should be able to ask
for one, in its `geng.toml`, is registered, to be measured again once
D1026 and D1027 are built, since they change what the heap needs.

Two traps met on the way, both in measuring rather than in the runtime.
`zsh` does not split a variable into words, so `env $v` with two settings
in `$v` set one variable to the rest of the string, and a first run of
this table measured nothing it claimed to. `heap.sh` is `bash`. And the
kernel's user and system times are a sample at the tick (§FR2), so the
faults and the collections are the numbers to read, not the split.

## FR11 · D1026 built: a builder's buffer freed where it is dropped

**Where it runs.** D1026 says "where the ownership checker sees the builder
dropped". The checker is a held run over Core that answers errors and
facts, and hands nothing to the backends, which is why D984 put the marks in
a pass of their own (`Core.Pass.InPlace`) that proves for itself what it
needs. The drops are the same: `drop`, native's last pass, is
`InPlace.runDrops`, the marks' walk run again with another question. It
answers one thing the checker does know, though, and takes it from the
checker: a parameter its written signature marks `taken` is the function's
own (below).

**What it does.** Where a binding's value reads a local for the last time,
and the local is a closed record holding builders through its fields, it
wraps that value in `tr_drop` for each builder: `tr_drop t v` answers `v`
and gives `t`'s buffer back once `v` is made (`core.md` C13). The local must
be a `let`'s or a parameter of the function, loop body or lambda being
walked, and each of its builders must be:

- **its own**: its value was nothing else's when it was bound, or it is a
  parameter every caller hands over, or one marked `taken`;
- **never handed on while still read** (the marks' taint);
- **read by nothing after**, and nothing that may share it either;
- **not held by the binding's value**, and not by anything that may share it.

What may share a builder is the marks' links, with two changes toward
safety. A call's result shares only the arguments whose parameter its result
may hold, which a second fixed point over the program answers (`answers`):
read off each body, any loop's parameters and any closure's captures taken
as holding everything they name, a value whose type holds no transient
holding nothing. And the walk follows every value whose type can hold a
transient (`canHoldTransient`), where the marks follow those that can hold an
affine record, because a borrow of a builder is a bare transient.

**Why `taken` is enough** (D920, D963). Every build is checked, and the checker
refuses a caller that uses an argument after handing it to a `taken`
parameter, or that uses a borrow taken from it after that: tried, it says
"`s.rows` is a Builder … used here … and read again after that". An affine
value is never held twice. So a `taken` affine parameter has no other holder
and no borrow outliving the call, which is what the walk's own facts could
not show in puritty: the term reaches `Vt.resize` through `Task.andThen`'s
closures, which the walk takes as sharing whatever they capture. Without the
marks, no drop in the core fired; with them, `resizeTo` drops each screen it
reflows. A parameter is matched to its mark by name and the signature to the
definition by name and span, so a specialized copy, whose binder differs, is
not given a mark that is not its own.

**What the runtime adds.** `geng_tr_drop` gives the buffer back only when
the handle owns it on this thread (a `FROZEN` one's may be an array
`toArray` handed out), the buffer holds no pointers (no remembered slot can be
in it), it is old (a young one is the nursery's) and it is the start of a
Boehm block. It then freezes the handle on an empty array of its element's
size, so a second drop does nothing and a read through it, which the proof
rules out, finds no items rather than freed memory. The minor collector
reads a handle's `link` without a test, so the empty array is a real object,
not `NULL`. `GENG_NURSERY_STATS` reports `dropped_buffers` and `dropped_bytes`.

**The C backend** runs a `tr_drop` where it is written, as it does a
`debug_log` (`Low.ordered`), so that it is never moved ahead of a read. The
value it wraps is computed into a temporary first.

**`GENG_DROP_REPORT=<file>`** writes each drop, each local of such a type a
binding reads for the last time and why it is not dropped, and each
function's facts.

**What it found in puritty** (`core-bench`, with `drop` in its passes):
four drops in `resizeTo` (`active`, `main`, `alt`), ten in `reset`, whose old
term goes whole, and drops in eleven functions the inliner had already
inlined everywhere, whose parameters are their own because nothing calls
them and whose code the backend leaves out. Over 20 resizes each input gives
back 20 buffers and 10.9 MB, which is §FR3's ring, and the dump after the
drag is the same byte for byte on all five. The pages are D1027's.

| input, resizes | before | with `drop` |
|---|---:|---:|
| one line of 10,000 rows, 20 | 15 ms | 12 |
| one line of 10,000 rows, 100 | 41 | 40 |
| 10,000 short lines, 20 | 12 | 12 |
| 10,000 short lines, 100 | 52 | 49 |
| one line of 100,000 rows, 20 | 57 | 57 |
| 100,000 short lines, 20 | 81 | 82 |

The median of nine (five for the large inputs), the two builds interleaved.
This is §FR4's "the ring" column: the ring is the smaller half.

**What it does not reach yet**:

- **A builder that is a local of its own**, not in a record. The walk
  follows it, but a drop is made only for a record's fields.
- **A buffer of pointers**, such as `Back.pages`, a `Builder Page`: the
  runtime declines it, since the nursery may remember a slot in it.
- **Persistent `Bytes`**: D1027 (`m4-owned-pages.md`).
- **A local the walk cannot show is its own** where the program never wrote
  `taken`: `results`' rows in `accept/drop-builder` that read a record through
  an inlined function are refused as "handed on while still read".

**The corpus.** `accept/drop-builder`, seven rows, each a record holding a
builder that is dropped where it is read last and then more allocated over
it, in a loop, or in a function every caller hands it to last; or that must
not be: a borrow of an element read after, a builder frozen into an array
read after, a record a closure captures, a record handed `taken` on. It
answers the same on every target, `geng-c-gc` among them. `prim-coverage`
lists `tr_drop` with the primitives no program outside `core` reaches.
`core-golden`'s `mono/update-in-place` moves by drops alone, 26 `tr_drop`s
where a record is read last; its `deps` move by the new case's lines.

**After it.** The sixteen gates pass (not `fmt-fuzz`: no syntax changed).
`wire`'s malformed module `no-such-prim` named code 198, one past the table,
which is now `tr_drop`'s; it names 199. `suites` failed once on node's
`geng-test` scaling row ("a quadratic scan passed as linear"), a timed test
the drops cannot reach, and passed alone. The fork's unit tests pass, 436.
In puritty: replay 324 of 324, esctest2 392 (Ghostty 388), the thirteen
throughput counts level and inside their budgets, and the differential
fuzzer 86,018 inputs in 20 minutes with no finding. The self-fuzzer's 20
minutes went to running its 59,905 saved inputs once, which it merged to
7,845 with no crash, timeout or OOM; at 19.2 s for 600 of them, with or
without `drop`, that is the whole run (`vt-core.md` §VC37).

