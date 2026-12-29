# M3 · Remembered slots at pinned objects (a survey, D760)

Status: **a survey, 2026-10-17, D765. The runtime is changed only by the
include in §RS8.1; the fixes are prototypes in `bench/memory/remset/`,
patches never applied to `geng.c`. Questions for Gilbert in §RS10.** D760
(`m3-closeout.md` §CL8) asked for it inside the close-out. §CL3.3 had the
item as "a remembered slot at a pinned object keeps every dead copy of an
array alive", met by the formatter's `comments` `line` and by any program
that copies a large array a step, with two candidate designs named and none
measured.

How it was done. `bench/memory/remset/remset.py` builds the native
formatter driver once with `--debug-info`, as `bench/scaling/stackscan` does,
and compiles its C again for each variant: a patch to `geng.c`, `-D` flags,
or both. Every run is in a capped scope under `perf stat -e instructions:u`
with `GENG_NURSERY_STATS` set and its peak resident memory from
`harness/peak-resident.py`. `count.patch` adds the counters below;
`cafs.patch`, `weak.patch`, `inline.patch` and `zero.patch` are the
prototypes. The input is the sweep's `comments` `line` generator, the
scaling gate's row (`expected.tsv`), at 1,000 to 64,000 comments. Node is
the same formatter as `bench/native-fmt/node`'s driver, built as the sweep
builds it. This repository is at `e98ecea5`, the fork at `23fb3a6e`; clang
21.1.8, node v22.23.2. Every run was capped, at 4 GB or 16 GB, and none ran
beside another.

## RS1 · What was found

**The item's mechanism is right, and it is worse than registered.** At HEAD
the native formatter on 16,000 line comments peaks at 2.82 GB, not §CL3.3's
138 MB (measured on 2026-10-11 at `57adc90c`, before D733–D735). At 24,000 and
32,000 it peaks at 8.9 and 9.5 GB, past the gate's 4 GB cap. Boehm alone
(`-DGENG_NO_NURSERY`) formats the same inputs in 49, 75 and 92 MB, so all of
it is the nursery's.

**Three lists keep the dead copies, not one.** D600's old-array slots root
the arrays they name, as registered. The write barrier's slots root them too,
and they are most of the entries: 395,086 barrier entries against 28,991
from scans at 16,000. And an old *record* that still points at a pinned
object goes back on `remembered` whole at every minor, as a root, and holds
the copy it points at. Weakening only the slots took 16,000 from 2.82 GB to
324 MB. The rest went only when the remembered records were weak too.

**Two kinds of pin keep the targets young for the whole run.** Of the 25
objects the slots point at, 17 are top-level values of `compiler-common`'s
parser (`Parse.Expression.term`, `Parse.Type.app` and fifteen more), each
computed young on first use and stored in a `static void *geng_slot_…`
that every minor scans conservatively, so each is pinned until the program
ends. The other 8 are held by live locals of the comment fold, such as
`lptAddComments`'s `root`, which is read again after the fold. None of them
is a stale word. *Wrong for the one that matters (§RS13): the pin that holds
5,383 of 5,409 slots at 16,000 is a stale spill slot.*

**A prototype of three changes puts native ahead of node at every size from
4,000.** These are weak lists (`weak.patch` with `-DGENG_WEAK_REMEMBERED`),
top-level values as precise roots (`cafs.patch`), and an old item skipped
when an old array is scanned (`inline.patch`). With all three, 16,000 takes
1.15 s and 65 MB against node's 2.29 s and 165 MB, 32,000 takes 4.26 s and
121 MB against 12.6 s and 325 MB, and 64,000 takes 17.5 s and 379 MB against
49.9 s and 514 MB. Under `GENG_GC_STRESS` it gives the runtime's answers. On
ordinary work (`core`'s and the compiler's sources) it costs nothing and
saves memory: 38 MB where the runtime as it is takes 63 MB, the top-level
values alone accounting for the difference.

**A copy too large for the nursery costs natively even with nothing
pinned.** The reproduction's control, with nothing pinned, takes 4.53 s at
32,000 against node's 3.44 s and Boehm alone's 1.38 s (§RS7). A third of that
is the old-array scan calling `forward` on every item. `inline.patch` halves
it (2.89 s).

## RS2 · What pins, and for how long

`count.patch` ages each pinned object across minors, finds the pinned objects
a remembered slot still points at after a minor (the targets), and looks for
the word that pins each: on the program thread's stack, in the statics, or in
an `ANY` object.

| comments | minors | slot targets, most at a minor | a minor's targets pinned by a static, mean | by the stack, mean | longest pin |
|---|---|---|---|---|---|
| 1,000 | 15 | 25 | 14.9 | 3.0 | 15 of 15 |
| 4,000 | 101 | 24 | 16.0 | 3.9 | 101 of 101 |
| 16,000 | 1,091 | 25 | 16.7 | 5.9 | 1,089 of 1,091 |
| 32,000 | 4,014 | 25 | 16.8 | 6.2 | 4,008 of 4,014 |

Every target is a small `WORDS` object: the static ones two words, the
stack ones nine words (six of them pointers) or three. A dump of the 16,000
run at every 256th minor (`GENG_REMSET_WHERE`) finds the same 17 static words
each time, and in two of the four, 8 stack words pinning 7 objects.

**The statics.** `Print.geng`'s `defineCaf` keeps a top-level value that is
not a function in `static void *geng_slot_NAME`, computed on first use.
`minor_scan` scans the program's writable statics conservatively, word by
word (D734), so a value computed young is pinned at the next minor and every
one after it: nothing ever writes the slot again, and the minor cannot update
a word it only suspects. All 17 are parsers of `compiler-common`
(`Compiler.Parse.Expression.term`, `…ifParser`, `…whenParser`,
`…letParser`, `…lambdaParser`, `…recordParser`, `…letDefDestructParser`,
`Compiler.Parse.Pattern.term`, `…record`, `…array`, `…parenthesized`,
`…lowerCaseVariable`, `Compiler.Parse.Type.app`, `…term`,
`Compiler.Parse.Number.zeroOrHigher`,
`Compiler.Parse.Declaration.classParser`, `…instanceParser`), found by their
addresses against `nm`. The formatter's copies hold them through the tree
it builds, so each copy is remembered at them.

**The stack.** gdb at the 768th minor of the 16,000 run puts five of the
eight pinning words in `makeLogicalPrintingTree`'s frame (into which
`lptAddComments` and its fold are inlined) and three in an outer
`insertCommentIntoLevel`. `lptAddComments ctx root` reads `root` again after
the fold (`lpnReplaceChildren root …`), so it is live for the whole fold, and
pinned for it. These pins are what a conservative stack gives, and no amount
of clearing dead words (the prep's option D) would end them. *The pin
most slots point at is in that outer `insertCommentIntoLevel`, and it is a
stale word, not a live local (§RS13).*

## RS3 · What the lists hold, and what they keep

| comments | slot entries at a minor, most | arrays they name | bytes of those arrays | slot visits, all minors | barrier entries | scan entries |
|---|---|---|---|---|---|---|
| 1,000 | 363 | 24 | 49 KB | 1,288 | | |
| 4,000 | 5,835 | 1,953 | 93 MB | 56,981 | 31,952 | 2,072 |
| 16,000 | 32,304 | 13,986 | 2.02 GB | 8,692,495 | 395,086 | 28,991 |
| 24,000 | 57,955 | 24,123 | 4.58 GB | 31,457,690 | 586,949 | 48,300 |
| 32,000 | 58,627 | 29,987 | 8.16 GB | 72,992,444 | | |
| 64,000 | 53,470 | 26 | 1.5 MB | 1,760,534 | | |

No slot was named twice at one minor (the barrier does not duplicate in this
program). An entry's array is a children array, one copy per insertion.
The barrier entries come from D607's append in place: `geng_array_written`
passes the barrier for each young item written into a buffer that is old.

**What retains.** Boehm's own log (`GC_PRINT_STATS`) after each full
collection says how much is still reachable. With only the slots made weak
(`weak.patch` alone), 47 to 93 MB of pointer-bearing objects are reachable
after each collection at 16,000, where Boehm alone has about 3 MB. A log of
the nursery's lists at each collection (`GENG_REMSET_GCLOG`) shows
`remembered` growing to 16,458 small objects, about 4 MB of records. Each is
an old record that still points at a pinned object and so goes back on the
list at every minor (`scan` reports a young pointer), as a root. Each holds a
children array. With the remembered records weak too, what is reachable
after a collection stays between 5 and 10 MB for the whole run.

`zero.patch`, which zeroes the dead objects in a kept chunk, moved nothing
(320 MB against 312 at 16,000, over `weak`), so the prep notes' second path (a filler's
words) keeps nothing measurable here.

**At 64,000 the list does not pile up.** At 64,000 a minor's slots name 26
arrays, not 30,000, and Boehm collects 763 times instead of 8 to 10. The
peak is 326 MB, under the cap, which §CL3.3's "the 4 GB cap at 64,000" no
longer is. Why the larger copies change the regime was not found here; it is
not the size but one stale stack word, cleared or not by a minor (§RS13). 24,000 and
32,000 are the sizes past the cap now.

## RS4 · The prototypes

Each is a patch to `geng.c` in `bench/memory/remset/`, applied by
`remset.py build --variants`.

- **`cafs` (option K, new).** `defineCaf`'s slot of a pointer shape goes in
  a section of its own (the harness rewrites the emitted C:
  `__attribute__((section("geng_cafs"), used))`). The minor forwards every
  slot in `[__start_geng_cafs, __stop_geng_cafs)` precisely and leaves those
  words out of the statics it scans for candidates, so a top-level value
  computed young is promoted at the next minor and never pinned. The symbols
  are weak, for a program with no top-level value. Boehm still scans the
  section with the rest of the data.
- **`weak` (option A).** A slot D600's scan of an old array finds still young
  is kept as a cell and an offset. The cell is a disappearing link to the
  array, in `malloc`'s memory, which Boehm clears when a full collection
  finds the array dead, so the list roots nothing. A minor reads through a
  cell only while it is set. While it reads, the object is in a static Boehm
  scans (`weak_current`), so a full collection that `forward`'s copy starts
  cannot free it. A cell is given back at the first minor that carries no
  slot of it. `-DGENG_WEAK_REMEMBERED` does the same for an old object that
  goes back on `remembered` whole, and `-DGENG_WEAK_BARRIER` for the
  barrier's slots, one cell per object between minors.
- **`inline`.** `scan`'s two array loops skip an item that is not young,
  where they called `forward` on every item and wrote it back.
- **`zero`.** The dead objects in a kept chunk zeroed (above).

The formatter, `comments` `line`, best of one run each (time, peak resident
memory):

| variant | 4,000 | 16,000 | 24,000 | 32,000 | 64,000 |
|---|---|---|---|---|---|
| runtime as it is | 0.25 s, 192 MB | 3.34 s, 2,821 MB | 9.87 s, 8,939 MB | 14.9 s, 9,542 MB | 30.7 s, 326 MB |
| `cafs` | 0.24 s, 192 MB | 3.14 s, 2,820 MB | 9.50 s, 8,938 MB | 12.4 s, 8,905 MB | 23.6 s, 427 MB |
| `weak` | 0.17 s, 48 MB | 1.90 s, 324 MB | 4.34 s, 818 MB | 8.10 s, 2,004 MB | 30.6 s, 334 MB |
| `weak` + remembered | 0.17 s, 40 MB | 1.64 s, 81 MB | 3.55 s, 113 MB | 7.21 s, 172 MB | 31.8 s, 344 MB |
| `weak` + remembered + barrier | 0.18 s, 47 MB | 1.64 s, 80 MB | 3.63 s, 112 MB | 7.17 s, 179 MB | 32.0 s, 326 MB |
| `weak` + remembered + `inline` | 0.16 s, 47 MB | 1.26 s, 81 MB | | 5.49 s, 164 MB | 25.7 s, 343 MB |
| `weak` + remembered + `cafs` + `inline` | 0.15 s, 39 MB | **1.15 s, 65 MB** | | **4.26 s, 121 MB** | **17.5 s, 379 MB** |
| Boehm alone | 0.20 s, 22 MB | 2.14 s, 49 MB | 5.23 s, 75 MB | 10.1 s, 92 MB | 43.1 s, 245 MB |
| node | 0.43 s, 119 MB | 2.29 s, 165 MB | 6.64 s, 260 MB | 12.6 s, 325 MB | 49.9 s, 514 MB |

In instructions (user space) the three together take 1.0, 13.1, 51.7 and 211
billion at 4,000, 16,000, 32,000 and 64,000, and node 8.5, 16.6, 34.6 and 102
billion. Natively the formatter is still quadratic in instructions, from its
copying (the register's "Placing a comment copies its parent's children");
node's instructions hide its copies, which are memcpy and page faults
(§SG10.4). The scaling gate's flag on `comments` `line` would stay with the
fix, and is the formatter's to remove.

Weakening the barrier's slots as well changes nothing measurable, and costs
a `GC_base` and a link at each barrier write, so the leaning leaves them
strong. `cafs` alone saves a quarter to a third of the instructions at
32,000 and 64,000, since every minor rescans every pinned object (the
register's "a minor collection walks every pinned object again").

**Ordinary work.** `core`'s and the compiler's sources, as
`bench/native-fmt` formats them, three runs each:

| variant | instructions | time | peak |
|---|---|---|---|
| runtime as it is | 14.29 billion | 1.18–1.20 s | 63 MB |
| `inline` | 14.30 billion | 1.18–1.20 s | 63–67 MB |
| `cafs` | 14.06 billion | 1.09–1.14 s | 38 MB |
| `weak` + remembered + `cafs` + `inline` | 14.08 billion | 1.10–1.11 s | 38 MB |

The top-level values alone account for 25 MB of the formatter's 63. The
seven programs of `bench/memory` were not run.

**Crash checks.** Each variant was built with `-DGENG_GC_STRESS=1000` (a
minor every 250 allocations, a full collection every 1,000) and run over the
4,000-comment input, and the reproduction (§RS6) at 1,000, 4,000 and 16,000
with and without its pin (1,094 minors, 357–360 full collections at 16,000).
The combined prototype also ran over the real sources at
`GENG_GC_STRESS=10000` (97,822 minors, 24,456 full collections). Every answer
is the runtime's. At 1,000 over the real sources the stress build would take
hours and was stopped. No gate ran over a prototype.

## RS5 · The risk in each, crash first

- **`weak`.** A dead array is never read: its link is cleared before its
  memory can be reused, and the minor reads only through a set link, with
  the object made a root for the read. Boehm clears a short link only when
  the object is unreachable from every root, the program's stack included,
  so an object the program still holds is never dropped. The prototype's cell
  table walks every cell at each minor, and a built version would keep the
  free cells as a list. Weak barrier slots would put a link registration in
  the barrier's slow path, which can collect; the leaning does not take them.
  Under the stress build nothing failed. The cost is a link per remembered
  array or record, which Boehm processes at each full collection, and a
  rescan at each minor of every record not yet found dead that still points
  at a pinned object: at most 16,416 cells at 16,000 and 64,028 at 32,000,
  6,742 and 26,940 with `cafs`, most of them records.
- **`cafs`.** A section and the linker's `__start_`/`__stop_` symbols are
  ELF features, which is what `program_statics` already assumes
  (`dl_iterate_phdr`). A library has its own section, the runtime linked into
  the same object. The risk is a top-level value of pointer shape written
  anywhere but its accessor, which the emitter does not do. One of another
  shape is not in the section and stays conservative, as today.
- **`inline`.** None: a pointer that is not young was returned unchanged and
  written back.

## RS6 · The reproduction without the formatter

`bench/sweep/probes/canary/remembered-pinned` (in `bench/memory/remset/`
until D766 made it a control): a fold inserts a record into the middle of an
array at every step, `slice ++ [x] ++ slice`, starting from an array holding
a record that `ANCHOR=pinned` reads after the fold and `free` does not.

| `ANCHOR`, size | runtime as it is | `weak` + remembered | the same + `inline` | Boehm alone | node |
|---|---|---|---|---|---|
| `pinned`, 16,000 | 3.62 s, 3,084 MB | 1.10 s, 103 MB | 0.80 s, 103 MB | 0.34 s, 12 MB | 0.37 s, 89 MB |
| `pinned`, 32,000 | 20.0 s, 12,693 MB | 4.48 s, 89 MB | 3.12 s, 97 MB | 1.38 s, 20 MB | 3.46 s, 141 MB |
| `free`, 16,000 | 1.16 s, 103 MB | 1.09 s, 103 MB | 0.85 s, 103 MB | 0.35 s, 12 MB | 0.38 s, 88 MB |
| `free`, 32,000 | 4.53 s, 82 MB | 4.49 s, 97 MB | 3.22 s, 89 MB | 1.38 s, 20 MB | 3.44 s, 140 MB |

At 16,000 with the pin the counting build has 25,873 arrays (2.97 GB) on the
slot list, every one held by one stack word. Without it the list is empty.

## RS7 · What a large copy costs natively, pinned or not

The `free` rows are slower than node too, and Boehm alone is 2.5 times
faster than either. `perf` over `free` at 16,000: `forward` 33%, `GC_mark_from`
and `GC_push_contents_hdr` 33%, `memset` 16% (Boehm clearing new blocks),
`scan` 9%. A copy over a chunk is old from birth and goes on `remembered`, to
be scanned whole at the next minor, since the program fills it after it is
made (`old_object_alloc`). That scan called `forward` on every item. In all, the
nursery adds about 90 instructions for each element copied over what Boehm
alone takes (46 billion over the 512 million elements of 32,000 steps). `inline` takes the call and the write-back
away for an old item, which most are, and halves it. What is left is
Boehm's marking and clearing, which Boehm alone pays too, and the scan of
every copy, dead ones included, which Boehm alone does not. The prep notes'
option H, young large objects freed by a minor when unreached as V8 frees
them, is what would take the dead copies' scan away. Not prototyped.

## RS8 · Found on the way

1. **`-DGENG_NO_NURSERY` did not compile.** D764's `geng_catch` calls
   `madvise`, whose header was included only in the nursery's part of
   `geng.c`, so `bench/memory`'s `boehm` control and this survey's could not
   be built. The include now comes with the others, and `Geng.C.Runtime` is
   written again (`native.py --embed`).
2. **§CL3.3's numbers for `comments` `line` were a week old.** At HEAD
   natively 16,000 is 3.34 s and 2.82 GB, not 5.84 s and 138 MB, and 64,000
   finishes in 326 MB. Which change moved the memory was not bisected; D735's
   larger budget, which makes minors rarer when many objects are pinned, is
   the first suspect, since a slot is dropped only at a minor.

## RS9 · The options, against what was measured

The prep notes' options (`A` to `I`), and one this survey added (`K`):

- **A, weak slots: needed, and not enough alone.** It must cover the records
  remembered whole (§RS3) as well as D600's slots. The barrier's can stay
  strong.
- **K, top-level values as precise roots: a general win** (25 MB of 63 on
  the real sources), small, in `Print.geng` and `geng.c`.
- **B/E, promote a pinned object in place, or a pinned generation: not
  needed for memory.** With A the live pins cost what points at them: 134,704
  slot visits in all at 16,000 where there were 8.7 million, and a rescan a
  minor of each record still pointing at one until a full collection finds
  it dead (§RS5). D600's leak argument against B stands.
- **C, cards: not needed.** The list is short once dead arrays leave it.
- **D, clearing stale words: would not help here.** The stack pins are live
  (§RS2). *One is not, and it holds most of the slots (§RS13); D766 makes it
  cost one node, so D stays set aside.*
- **F, duplicating a pinned object: not needed**, and still the riskiest.
- **G, slot visits in the budget: not needed** once A bounds the list.
- **H, young large objects: the remaining cost of a large copy** (§RS7),
  not of the pins. A separate piece of work, and D758's to explain.
- **I, the formatter places a container's comments in one pass:** still the
  only fix for the formatter's quadratic instructions, which no runtime change
  touches.

## RS10 · For Gilbert

1. **Build the fix as `weak` + remembered + `cafs` + `inline`, in the
   close-out?** Weak links for D600's old-array slots and for an object
   remembered whole again, the barrier's slots left strong; a top-level value
   of pointer shape in its own section, a precise root; the scan's young
   test. It would land with the reproduction as a sweep probe (a control once
   fixed, `must_not_flag` `native-larger`) and its scaling sizes, the stress
   checks above as corpus or suite runs, and every gate. The leaning is yes.
   It fixes a leak that ends in out of memory, at sizes a formatter or any
   array-copying program reaches, and it makes ordinary programs smaller.
2. **Keep the formatter's own fix (I) registered as it is?** The leaning is
   yes. The gate's `comments` `line` flag stays after the runtime fix, since
   the copying is quadratic.
3. **Leave H (young large objects) registered for D758's explanations?**
   The reproduction's `free` case at 32,000 is 4.53 s natively against node's
   3.44 s, and 2.89 s with `inline`, ahead of node. Boehm alone is 1.38 s, so
   H would buy more, but the leaning is to register it and not build it now.
4. **Chase the 64,000 regime (§RS3) and the bisect of §RS8.2?** The leaning
   is no: the fix removes the pile-up at every size measured, which makes both
   questions about a mechanism that would no longer exist.

## RS11 · Gilbert's answer, 2026-10-17

"Build the fix, and remember that we need to fix the formatter eventually."
So §RS10's first question is yes: the fix is weak lists for D600's slots and
for objects remembered whole again (D766), top-level values of a pointer shape
as precise roots (D767), and the old-array scan's young test (D768), with a
corpus case bounding peak memory and the stress checks. The formatter's own
fix (I) stays registered and is owed: the runtime's fix leaves `comments`
`line` quadratic in instructions, and the scaling gate's flag with it.

## RS12 · The fix built, D766–D768, 2026-10-17

- **D766 · The nursery remembers weakly what it carries past a collection.**
  A slot of an old array that is still young after a collection, and an old
  object that still points at a pinned one, are kept as a cell and an offset
  or a header. The cell is a disappearing link to the object, in `malloc`'s
  memory (`cell_take`), so the lists keep nothing alive and a full collection
  that finds the object dead clears it. A minor reads only through a set cell,
  and holds the object in a static Boehm scans (`reading`) while it reads,
  so a full collection that a copy starts inside the minor cannot free it. The
  same holds for an object it scans off `copied`, which may be reachable only
  from one the lists no longer keep. A cell is kept by every collection that
  carries an entry of it and given back by the first that does not (`held`).
  The barrier's slots stay strong, since weakening them measured nothing
  (§RS4). Under `GENG_GC_STRESS` a full collection now also runs inside a
  minor, at every 4×N-th copy.
- **D767 · A top-level value of a pointer shape is a precise root.**
  `defineCaf` marks its slot `GENG_CAF` (`geng.h`), a section of its own; a
  minor forwards the section's slots in place, and `statics_leave_out`
  takes the section out of the statics it scans for pins, as it takes
  Boehm's tables out (D734, now through the same cut).
- **D768 · The old-array scan leaves an old item alone**, where it called
  `forward` on every item and wrote it back.

Measured as §RS4 measured, the fork rebuilt on the change:

| `comments` `line` | 1,000 | 4,000 | 16,000 | 24,000 | 32,000 | 64,000 |
|---|---|---|---|---|---|---|
| before | 0.09 s, 12 MB | 0.25 s, 192 MB | 3.34 s, 2,821 MB | 9.87 s, 8,939 MB | 14.9 s, 9,542 MB | 30.7 s, 326 MB |
| D766–D768 | 0.07 s, 12 MB | 0.13 s, 39 MB | 0.99 s, 65 MB | 2.12 s, 95 MB | 3.70 s, 154 MB | 14.0 s, 267 MB |
| node | 0.25 s, 91 MB | 0.43 s, 119 MB | 2.29 s, 165 MB | 6.64 s, 260 MB | 12.6 s, 325 MB | 49.9 s, 514 MB |

In instructions the change takes 0.08, 0.95, 13.2, 29.5, 51.6 and 199
billion. Over the real sources the formatter takes 13.80 billion
instructions, 1.02–1.05 s and 38 MB, where it took 14.29 billion, 1.18–1.20 s
and 63 MB. The reproduction at 32,000 takes 2.59 s and 97 MB pinned and 2.58 s
and 82 MB without the pin, where pinned it took 20.0 s and 12.7 GB.

Under `GENG_GC_STRESS=1000` the 4,000-comment input (21,353 minors, 5,526 full
collections) and the reproduction at 16,000 with and without its pin (25,844
dead entries dropped with it), and under `GENG_GC_STRESS=10000` the real
sources (97,822 minors, 24,758 full collections, 23,476 dropped), give the
answers of the build without stress.

**What holds it.** `accept/remembered-pinned-copies` runs both pins, a local
read after the fold and a top-level value, over 12,000 copies, with a bound of
200 MB on peak memory. It peaks at 122 MB natively, 66 MB under the stress
build, 86 MB on node and 102 MB on the BEAM; the same program compiled
against the runtime before D766 peaked at 3,291 MB. The two node targets
without the Core passes overflow the stack in `Array.range`'s helper, as
`array-eq-large` does, and are recorded diverges. The reproduction is now
the sweep's `canary/remembered-pinned`, a control that must not flag native
memory growth. It starts at 8,000, where every copy is past a chunk, and the
scaling gate holds it from there (native steps 19.2 and 19.0 pinned against
a bound of 24). The sweep still calls it natively larger and slower than node
(116 MB against 100 at 64,000, 0.62 s against 0.22 at 16,000), with or
without the pin, which is §RS7's cost of a large copy and stays registered.

## RS13 · The 64,000 regime: one stale word, defused or not, 2026-10-17

§RS3 left open why `comments` `line` at 64,000 did not pile up under the
runtime before D766 while 16,000 to 32,000 did. It is not the size. One stale
stack word pins one node for the whole comment fold, or a minor collection
overwrites the word first, and which of the two happens depends on where
minors fall. Measured on the survey's builds of `207aac69`'s runtime
(`.harness-work/remset/survey/`), with `minorlog.patch` over `count.patch`
for a line a minor and `gdb-pins.py` for the stack (both in
`bench/memory/remset/`).

**At 16,000 nearly every slot is at one node.** At the 700th minor, 5,383 of
the 5,409 remembered slots point at one nine-word `LPNode` (header
`0x1f80048`). A copy of the children array holds it at an eighth of its
length, and it is pinned at every minor from the 591st to the end of the
fold. The word that pins it is 6,992 bytes below the program thread's stack
top. It falls 48 bytes above the rsp of an outer `insertCommentIntoLevel`
frame (Comments.geng:1786), at `-0xa0(%rbp)`. In that function the slot is
a spill slot. Only an LPNode allocation's slow path writes it (`xmm0` saved
across `geng_alloc_slow`), and so does an inlined `String.contains "\n"`, which
writes a static string's address. For the frame the word belongs to, it is
garbage.

**Who wrote it.** A hardware watchpoint on that word, over the whole 16,000
run under gdb, records 64,478 writes. The node's address is written once,
between the 590th and 591st minors, by `Array.length` inlined into
`insertAmongChildren` (Comments.geng:1998) at the start of the second
pass's fold. The driver's `formatSource` formats the file and then formats
its own output, so there are two folds. Nothing writes the word again until
the 1,075th minor, after that fold has ended. The fold's own frames cover
that address and never write it, so the word is stale for 485 minors, and
the node is pinned for all of them, with every copy that holds it.

**What defuses it.** A minor collection run while the program's stack is
shallower than the word reaches the address with its own frames
(`minor_scan` and what it calls) and overwrites it. Each fold starts with
the same write. Then:

| run | the stale write | minors before the fold's frames cover the word | last value before the gap | the fold |
|---|---|---|---|---|
| 16,000, first pass | minor 45 | 2 (to 47) | `0x20010`, from `close_chunk` | 482 minors, no pile-up |
| 16,000, second pass | minor 590 | 0 | the node | 485 minors, piles up |
| 64,000, first pass | minor 182 | 13 (to 195) | a static address, from `minor_scan` | 7,204 minors, no pile-up |
| 64,000, second pass | minor 7,646 | 13 (to 7,659) | the same | 7,204 minors, no pile-up |

At 64,000, thirteen minors run in that window in both passes, and the
collector clears the word each time. At 16,000 the second pass has none, so
the 591st minor, triggered from deep inside the fold, finds the word still
pointing at a young node and pins it.

**The pile-up follows the minors, not the size.** The untouched runtime
(`survey/v-base`), run with an empty environment and a dummy variable of 0 to
64 bytes to move the stack:

- At 16,000, all seventeen runs pile up, 2.05 GB each.
- At 64,000, none of nine piles up: 309 to 491 MB, 26 s each.
- At 64,000 with `GENG_NURSERY` at 1 MB the run takes 655 MB and 38.8 s,
  with no pile-up.
- At 64,000 with `GENG_NURSERY` at 16 MB or 64 MB, the run piles up and is
  killed at a 4 GB cap.
- At 16,000, every nursery size from 1 MB to 16 MB piles up, and 32,000 runs
  out of memory at each.

A larger nursery means fewer minors, and fewer chances to fall in the
window. That the 16 MB run's window has no minor is consistent with this,
but was not traced.

A logging build that kept the word's value in a static piled up at 64,000
itself, because a minor scans the statics conservatively and that static pinned the
node. `minorlog.patch` keeps nothing of the kind. An instrument that holds a
young pointer in a static or on the stack changes what it measures.

**What this corrects.** §RS1 and §RS2 call every stack pin a live local, "none
of them a stale word", and §RS9 sets aside option D (clearing stale words)
on that ground. The `makeLogicalPrintingTree` pins are live (`root` is read
after the fold). The one that held 5,383 of 5,409 slots is stale. Clearing
dead words would have ended this pile-up, though not the static pins'
(§RS2). That does not reopen D. D766 made a pin cost only the pinned object
and what is still reachable from it, so a stale word now costs one node,
whichever way the minors fall. Under the runtime before D766, whether a
program leaked gigabytes depended on whether a collection happened to clear
one dead stack slot in a window of a few minors. That is why no size
threshold for the leak could be found, and why 64,000 sat below sizes that
failed.

## RS14 · Stale words under a filler: a survey, 2026-12-10

**What started it.** The gates after gmktec7's simulation merge failed one
case-run: `accept/remembered-pinned-copies` on geng-c peaked at 210 MB under
the full load, against its 200 MB bound. Alone it passed. Gilbert asked for
the reason rather than a retry.

**The peak is the layout's.** The program's output is the same on every run,
and so is the nursery's work: 2,020 pins, 308 chunks, 356 minors on every
run measured. Yet over 120 runs, six at a time, the peak was:

| | min | median | p90 | p99 | max |
|---|---:|---:|---:|---:|---:|
| peak resident, KB | 131,712 | 140,396 | 173,060 | 189,984 | 198,460 |

With address randomization off (`setarch -R`) it was 164,356 to 165,684 KB
over fifteen runs. Thirty copies at once with randomization off peaked at
165,392 to 165,932 KB each. Load does not move it: Boehm marks on one thread
(`GC_set_markers_count(1)`), so nothing here depends on timing. The 210 MB
was a layout in the distribution's tail.

**Dead copies are kept.** Under `GC_PRINT_STATS`, 40 runs: the most Boehm
found in use after a full collection was 34 to 37 MB in the runs that peaked
near 140 MB, and 45 to 51 MB in those that peaked at 174 to 190 MB. The heap
and the peak follow it. What the program holds is one array of at most
12,000 pointers and 12,000 two-word records, well under 1 MB.

**Who holds them.** `bench/memory/remset/filler-probe.patch` adds a probe at
Boehm's `GC_EVENT_MARK_END`. It keeps every object of 16 KB or more that the
nursery allocates old. After each marking it lists those still marked, and
looks for a word that points into the first 4 KB of each: the runtime
registers displacements 1 to 4,095 (`GENG_DISPLACEMENTS`), so Boehm takes
any such word for a pointer to the object. It searches the program thread's
stack, the data and bss segments, every chunk in use, the nursery's four
lists, the top-level values' section, and the marked large objects
themselves. Run without randomization, at every one of the 63 full
collections nearly every marked large object has a holder in a chunk in
use: at the 46th, 816 of 816 (48,500 KB). The stack held one or two, the
lists none that the chunks did not also hold.

Walking the chunks by their headers says what holds them:

| full collection | chunks in use | words in a filler | in a view | in an array | past the bump pointer |
|---|---:|---:|---:|---:|---:|
| 2nd, first fold | 195 | 86 | 482 | 322 | 1 |
| 34th, second fold | 3 | 163 | 21 | 0 | 149 |
| 46th, second fold | 250 | 660 | 411 | 443 | 0 |

- **A view** (`GENG_ARRAY_VIEW`) is what `Array.slice` and an append answer:
  a small young object whose `block` points at the array it reads. The fold
  leaves several dead ones each step. The chunks allocated since the last
  minor are Boehm's roots whole, so a full collection keeps the arrays the
  dead views point at. This is the nursery's design: what a minor has not
  yet looked at is not known to be dead.
- **A filler** is not. A minor keeps a chunk that holds a pinned object
  (`neutralize`), and makes each run of dead objects around it a filler by
  writing one header (`fill`). The dead objects' words stay under it, and
  Boehm scans the chunk whole. In this case the anchor record is pinned for
  a whole fold, so its chunk is kept for thousands of steps, with a few
  hundred dead views' words under its fillers.
- **Past the bump pointer** is the chunk being allocated in. A chunk taken
  from the free list still holds what its last use left there, and Boehm
  scans it whole.

The stale words never change while their chunk is kept. Each holds whatever
array Boehm later allocates with its first 4 KB at that address. Which
arrays those are depends on where Boehm's heap lies, and that is the spread
over layouts. In the second fold three chunks are in use, and about 300
stale words in them hold about 200 arrays.

This is not §RS13's stale stack word, nor anything D766 bounds. D766 made a
pin cost what the pinned object reaches. A filler's words are no object's,
and they hold what they happen to point at.

**Four ways to stop it**, each built over the same generated C (the kept
`--debug-info` directory's `compile.sh`), 24 runs each:

| | what it does | peak min / median / max, KB | time |
|---|---|---|---:|
| base | the runtime as it is | 139,116 / 140,232 / 182,004 | 1.13 s |
| F | `fill` zeroes what it covers | 74,004 / 82,916 / 107,772 | 1.01 s |
| T | `take_chunk` zeroes a chunk it takes | 106,768 / 115,216 / 115,924 | 1.06 s |
| F+T | both | 74,244 / 90,900 / 107,688 | 1.01 s |
| W | Boehm is given a chunk's objects, not its fillers nor what is past the bump pointer | 74,528 / 83,044 / 99,640 | 0.95 s |

W with randomization off: 82,672 to 83,084 KB over ten runs. Under F+T the
probe finds at most 8,698 KB of large objects held at any full collection,
all by dead views since the last minor and by the arrays allocated old since
then that the nursery holds strongly until it runs. Both are bounded by a
minor's budget.

**What each costs puritty.** `core-bench` built with `harness/bench/build.sh
--debug-info` and compiled again with each variant: perf.py's 23 cases,
counted as perf.py counts them (instructions with randomization off, the
median of five cycle counts, a resize's twenty resizes less the feed alone),
with the least peak of three runs. Instructions, against base:

| | throughput, 13 inputs | resizes, 10 cases |
|---|---|---|
| F | 0.00% to +2.14% (`cup`, `vte-cursor_motion` +2.13, `gitlog` +1.23) | −1.04% to +4.07% (`long-10000`) |
| F with the current chunk pushed only to the bump pointer | the same as F | −1.06% to +3.93% |
| F+T | up to +2.66% | −0.14% to +4.80% |
| W | −0.04% to −0.00% | −0.81% to +5.30% (`long-10000`) |

perf.py holds throughput to 1% over its record and a resize to 3%. F fails
four cases at those tolerances. F zeroes at every minor, which runs often,
to stop what only a full collection reads. W walks the chunks only when
Boehm marks: two full collections in each throughput case. Its cycles were
within −0.84% to +1.79% of base on the thirteen inputs, run-to-run noise.

W's peaks against base, where they moved:

| case | base, KB | W, KB | full collections |
|---|---:|---:|---|
| `resize/default/long-10000` | 42,716 | 30,152 | 9 → 12 |
| `resize/unlimited/long-10000` | 42,460 | 30,172 | 9 → 12 |
| `resize/default/long-100000` | 52,940 | 50,348 | 8 → 8 |
| `resize/default/short-100000` | 33,756 | 31,916 | 7 → 8 |
| `resize/default/gitlog` | 53,164 | 51,372 | 6 → 6 |

Every other case is within 600 KB. `long-10000`'s 5.3% more instructions are
its three more full collections: a heap a third smaller is collected more
often. Its cycles moved −0.33% and +1.39%.

**Safety.** `GENG_GC_STRESS=64` (a minor before every 16th allocation, a
full collection after every fourth minor), W and base: the right output from
both, in 18.2 and 18.5 s. W walks a chunk by its headers from its start, as
the minor's pinning walk already does (§MM12); an array's size is read from
its body as well as its header, so W needs every object's header and size
words written before the next allocation, which the pinning walk needs too.
A full collection can start inside a minor, while chunks hold forwarding
headers, which `body_of` reads. The corpus under geng-c-gc
(`GENG_GC_STRESS=1000`) is the check that matters, and is for the build.

**Not measured.** The whole puritty application over a long session: only
the core, through `core-bench`. A program whose pinned chunks are kept for
long, as this case's are, is where the stale words cost most.

**Recommendation.** W, as `bench/memory/remset/filler-walk.patch` has it
(the `FIX_WALK` branch made the only one), a new Dnene decision, and the
case's bound lowered from 200 MB to 130 MB, which W's worst of 24 runs
(99,640 KB) is well inside, and base's median (140 MB) is not. perf.py's
`long-10000` records would be updated for their three more collections.

## RS15 · The fix built, Dnene149, 2026-12-10

**Dnene149: Boehm is given a chunk's objects, not the chunk.** Gilbert
agreed to §RS14's recommendation. `push_nursery` hands Boehm each chunk in
use by `push_chunk_objects`, which walks it by its headers from its start
and pushes the runs of objects between its fillers. In the chunk being
allocated in, it stops at the bump pointer. A filler's words, and a reused
chunk's words past the bump pointer, are no longer roots. Dead objects
allocated since the last minor still are, as before: a full collection does
not know them dead until a minor has looked. It is §RS14's W with the
`FIX_WALK` branch made the only one.

`accept/remembered-pinned-copies` is held to 130 MB, where it was 200. Under
the harness's geng-c build (UBSan, `-O1`) five runs peaked at 75,740 to
100,316 KB, and the case passes on geng-c, geng-c-gc and geng-c-gcc.

**Gates:** all but fmt-fuzz, 19 of 19 in 4,123 s; `run` 9,308 case-runs pass,
one more than the gates before it, which had failed this case.

**puritty** (its `vt-core.md` §VC86): the thirteen throughput inputs count
within 0.2% of their record, plain and profiled, and every time is within
its budget. Profiled `short-100000` at the default limit, which §RS14 did
not measure, peaks at 32.0 MB where it peaked at 48.1, with nine full
collections where there were five, and 6.6% more instructions against the
old runtime from the same C and profile. Its record and `long-10000`'s are
written again; `long-10000` was already 2.6% over its record before the
change.

## RS16 · What else the collector keeps or misses: an oracle and poison, 2026-12-10

**Why.** Gilbert, on §RS14: a leak found this late means its relatives may be
hidden too. The gates hold every program's answer, and `geng-c-gc` (D521,
D561) holds that the collector never frees what a program still reads.
Nothing held the other direction: that it frees what no program can read.
Six corpus cases bound their peak memory, and §RS14's leak showed only as a
spread of peaks between layouts. He asked for two instruments: a retention
oracle, and poison where dead memory can still be read.

### RS16.1 · The instruments

**Poison, in `geng-c-gc`** (`geng.c`, under `GENG_GC_STRESS`). The stress
build already filled a free chunk with a pointer into the nursery that is to
no object, and `check_object` refused one. Three places it did not cover:

- `fill`, which makes a kept chunk's dead space a filler, writes only the
  header, so a minor that took a live object for dead left its words
  readable until the chunk was next taken. Every filler's body is now
  poisoned as a free chunk is: the space between pinned objects, a closed
  chunk's tail, and the tail of an array shrunk in place.
- `check_object` passed a pointer to the first dead object under a filler,
  whose header is the filler's. It now refuses a pointer whose header is a
  filler's.
- Of the four calls that give a block back to Boehm on an ownership proof,
  only `geng_u_outgrown` filled it first. `geng_tr_drop`, `geng_tr_outgrown`
  and `geng_bo_drop` now fill theirs with `0xA5` too.

**The oracle** (`bench/memory/oracle/geng-oracle.c`, included by
`-DGENG_ORACLE` with the directory on the include path; `geng.c`'s hooks are
`ORACLE(...)`, nothing otherwise). It keeps a table of every old object's
header from `old_alloc` and `copy_alloc`, since Boehm's objects keep none
(D560), and marks a block an ownership call frees. At the end of each full
collection's mark phase it traces the heap again: from the program thread's
stack above the frame marking began in, the statics and the CAFs, read as
Boehm reads a root, and then through each object only by its header's
pointers, young by the header before it, old by the table. Boehm's kind
(`GC_get_kind_and_size`) says which objects it reads at all. It reports:

| report | meaning |
|---|---|
| `under` | an old object the trace reaches and Boehm did not mark: a free of a live object |
| `freed` | a block an ownership call gave back, reached through a pointer field |
| `filler-ptr`, `bad-young` | a pointer field into a filler, past the bump pointer, into a free chunk or into an object's middle |
| `disagree` | a header the table holds for an object Boehm's kind says has no pointers |
| retained | an object Boehm marked that the trace does not reach, charged to the first word outside the retained set that keeps it |

A retained object is charged to one kind of word:

| kind | the word |
|---|---|
| `lists` | the nursery's lists (`slots`, `remembered`, `copied`), roots until the next minor |
| `dead-young` | a young object the trace does not reach: every chunk object is a root until a minor (D592) |
| `young-word` | a reached young object's word that is not a pointer: its bytes, a buffer's room |
| `derived` | an array's or a bytes' `data`, a layout's pointer into the items of the field before it (D1014) |
| `old-word`, `old-slack` | a reached old object's word that is not a pointer, or past its body in Boehm's granule |
| `below-stack` | a stack word below the frame marking began in |
| `unrooted` | none of these |

`GENG_ORACLE=DIR` writes a report per run; `GENG_ORACLE_EVERY=N` forces a
full collection at every Nth slow allocation (a chunk's worth of young
allocation, or a large one). `summarize.py DIR` adds the reports up. A survey
run of the corpus passed `GENG_RUN_CFLAGS="-DGENG_ORACLE -I…/oracle"`, and a
`run.py` edited for the run only named each case in `GENG_ORACLE_CASE`.

**What the oracle got wrong first, and why it is right now.** Three false
reports, each traced to the oracle and fixed in it, not in the runtime:

- `under`, from reading the stack where Boehm's own marking frames were.
  Boehm never read those as roots. The trace now starts above the frame the
  mark phase began in (`GC_EVENT_MARK_START`).
- `under` and `freed`, from stale table entries. A dead object's address
  reused for an object the runtime does not see allocated (a free list's)
  was read by the old header. Entries of what a collection frees now leave
  the table at its end, and the objects Boehm does not read are told by its
  kind, not by the table.
- `unrooted`, 8.1 GB summed over a forced run. The oracle had counted
  `data` as a pointer it followed, but it does not follow it. Finding where
  the 467,050 objects of one collection hung took a probe of every word of
  the process. All 467,050 hung from one 16-byte head, and the words holding
  it were an empty array's `data` and a layout's interior pointer
  (§RS16.3, F1). Charged as `derived`, `unrooted` is 50 MB summed.

### RS16.2 · What was measured

**Faults: none.**

| run | programs | full collections | `under` | `freed` | `filler-ptr`, `bad-young` | `disagree` |
|---|---|---|---|---|---|---|
| corpus `accept`, nursery 128 KB, a full collection every 16th slow allocation | 268 | 17,612 | 0 | 0 | 0 | 0 |
| the same, every 4th | 269 | 40,742 | 0 | 834 collections of `json-deep` | 0 | 0 |
| corpus `accept`, defaults, Boehm's own collections only | 268 | 175 | 0 | 0 | 0 | 0 |
| puritty `core-bench`: 8 resize runs, 13 throughput inputs, defaults | 21 | 53 | 0 | 0 | 0 | 0 |
| puritty resize `long-10000`, every 16th | 1 | 200 | 0 | 0 | 0 | 0 |

The `freed` reports in `json-deep` were a young `geng_bytes` struct whose
`buffer` was a block `geng_u_outgrown` had given back: the accumulator's
version before it outgrew the block, reached from the stack by a word of a
100,000-level recursion. They depend on layout. A second run at the same
cadence checked 3,878 and 6,461 collections without one. The case built
with `-DGENG_GC_STRESS=1000`, which fills the freed block with `0xA5` and
collects every 250 allocations, gives the right answer. (`geng-c-gc` skips
it as too slow; on `geng-c` with the flag and an hour's timeout, it passes.)
A dead struct a stale stack word keeps, then, not a read after a free.

**Poison: nothing found.** `geng-c-gc` over `accept`: 266 pass, 41 skip, and
`let-generalized-log`'s known divergence (§CL3.1), as before. `json-deep`
and `json-deep-order` pass under the flag as above.

**Retention.** At defaults, with only the collections Boehm starts itself,
most corpus programs never collect. The 175 collections that ran kept
933 MB of 1,410 MB marked, summed, that the trace does not reach. The
forced run's figures are larger, since every kind that lasts until the next
minor is met more often:

| kind | defaults: summed | defaults: most at one collection | forced (every 16th): summed | forced: most at one |
|---|---|---|---|---|
| `lists` | 653,565,424 | 9,939,904 | 15,412,930,544 | 16,783,008 |
| `dead-young` | 226,186,320 | 23,922,464 | 20,188,333,728 | 27,687,616 |
| `young-word` | 46,254,688 | 21,530,160 | 14,670,699,088 | 10,461,920 |
| `derived` | 1,925,584 | 661,712 | 2,589,974,496 | 17,893,440 |
| `below-stack` | 128 | 32 | 565,294,640 | 20,483,328 |
| `unrooted` | 5,541,280 | 163,872 | 50,416,144 | 5,600,064 |
| `old-word`, `old-slack`, `forwarded`, `unknown` | 0 | 0 | 0 | 0 |

The programs that kept the most at one collection, at defaults:

| case | kept | of marked | by |
|---|---|---|---|
| `json-deep` | 33.7 MB | 41.4 MB | `young-word` 21.5, `dead-young` 11.5, `derived` 0.7 |
| `remembered-pinned-copies` | 24.9 MB | 25.1 MB | `dead-young` 15.0, `lists` 9.7 |
| `gc-leftover-words` | 24.0 MB | 40.7 MB | `dead-young` 23.9 |
| `c-row-values` | 5.6 MB | 13.1 MB | `dead-young` 5.6 |
| `task-scope-many` | 3.5 MB | 3.6 MB | `dead-young` 3.1 |

**puritty** keeps little. Over its 21 runs at defaults, 2.84% of the bytes
marked were retained, summed, and the most at one collection was 2.5 MB of
7.2 MB (`resize long-10000`, unlimited scrollback), nearly all `dead-young`.
Its throughput inputs keep about 1 KB at a collection.

### RS16.3 · The findings

**F1 · A pointer one past an object's end keeps the next object (new).**
An empty exact array's `data` is its inline items, `GENG_INLINE_ITEMS`,
which for no items is the array's end. D521 turned off Boehm's end byte, so
that address is the start of the next object in the same block, and Boehm
keeps that object. A minor promotes objects into consecutive slots of one
Boehm block (`copy_alloc`'s free lists), so a run of empty arrays keeps a
run of objects, each the next one's holder. A layout's interior pointer to
an empty array's items (D1014) does the same. `json-deep-order` kept
10.5 MB this way at one forced collection; at defaults `json-deep` kept
0.66 MB. D521 recorded the other half: such a pointer no longer keeps the
object it is one past (`m3-native.md` §NA32.4), which only matters if nothing else holds
it. A bytes' `data` at its end and an empty view at its block's end are the
same shape; the oracle charges them as `derived` too, and they did not show
apart from arrays.

**F2 · Boehm reads every word of a young object, pointers or not.**
`push_chunk_objects` pushes runs of objects, so a young string's bytes, a
pointer-free array's items, and a buffer's room outside `front` to `used`
are roots until a minor. The largest single holders were young `RAW`
objects (`gc-leftover-words`, 6.5 MB from one word at a forced collection)
and young buffers' room (`remembered-pinned-copies`). It is D898's
leftover-word leak, which D898 closed for promoted copies, still open in
the nursery. `json-deep` kept 21.5 MB this way at a collection Boehm
started.

**F3 · Dead young objects are roots until a minor** (D592, known). The
largest kind at defaults: `gc-leftover-words` kept 23.9 MB of 40.7 MB
marked, `remembered-pinned-copies` 15.0 MB of 25.1 MB. Boehm sizes its heap
by what it marks, so what this keeps also moves the next collection's
trigger.

**F4 · The nursery's lists are roots until a minor.** `remembered` and
`copied` hold old objects strongly, so a large array allocated old and dead
at once lives to the next minor: 9.7 MB in `remembered-pinned-copies` at
defaults, 16.8 MB in `c-row-values` forced. D766 already made the
remembered *slots* weak.

**F5 · Stale stack below the marking frames.** Boehm reads its own frames,
whose unwritten slots hold what a deeper, returned call left. Only
`json-deep`'s 100,000-level recursion shows it: 20.5 MB at a forced
collection, 32 bytes at defaults.

### RS16.4 · What could be done, not yet decided

| finding | change | cost, as far as measured |
|---|---|---|
| F1 | an empty array's, bytes' or view's `data` set to a static empty item, never its own end; or every empty array the one static empty array | a test where an empty one is made; no extra memory |
| F2 | `push_chunk_objects` skips a young object with no pointers (`RAW`, a pointer-free array, a bytes without `buffer` or `block`, as `forward`'s `atomic` test says) and pushes a buffer's struct and its `front`..`used` alone | Dnene149's walk already reads each header; more `push` calls, only at a full collection |
| F3 | a minor before a full collection Boehm is about to start, where the budget allows | not measured: Boehm decides inside an allocation, where a minor cannot run |
| F4 | `remembered` and `copied` weak, as D766 made the slots | a disappearing link per large old object |
| F5 | clear the stack below a deep return, as Boehm's `GC_clear_stack` does | only `json-deep` shows it |

**Recommended:** F1 and F2 first, since each is a few lines, is measured
here, and closes a leak whose size a program cannot see coming. Then measure
F3 and F4 with the oracle on a program that allocates large old arrays.
None is a crash; per Gilbert's ordering (a crash worst, a leak second),
they come after any fault, and this survey found none.

**What this does not cover.** The oracle reads stacks as Boehm does, so a
stale word on a live frame keeps an object in both and is not reported; the
stack direction of the crash check is as conservative as Boehm. It runs only
where a collection happens on the program thread, and only at the end of
marking: a free between collections (an ownership call's) is checked only
when a pointer to the freed block is next traced. The earlier list's other
items, a layout sweep, long-run plateau tests and the conservative-scan
audit, were not done here; the oracle answers part of the audit (`old-word`
and `old-slack` are zero everywhere: no old object's non-pointer word or
granule slack kept anything).

## RS17 · F1 and F2 built, Dnene150, 2026-12-11

**Dnene150: an empty array points at no next object, and Boehm reads only
a young object's pointers.** Gilbert agreed to §RS16.4's recommendation.

**F1.** A promoted empty exact array's `data`, and an empty bytes view's,
point at `geng_no_items`, a static nothing reads or writes, and not at their
own end, which D521 makes the next object's start. `forward` sets a copy's
(`GENG_EXACT_ITEMS`), and `geng_bytes_view` makes an empty view with no
block, so that it is atomic when promoted. An empty array `old_alloc` makes
(when pinned objects fill the nursery, or there is none) gets a word past its
end instead, so its `data` stays inside its own block. `empty_context`
points at the static too. A young one is left alone: its end is the
nursery's, which Boehm does not read as one of its own objects, and a
layout's interior pointer to its items is taken again from `data` when the
layout is scanned (D1014).

**F2.** `young_read` says what of a young object Boehm is given, and
`push_chunk_objects` pushes that. An object `forward` would copy atomic is
skipped (`RAW`, a pointer-free array, a bytes with neither `buffer` nor
`block`), a view or a bytes struct is pushed without what follows it, and a
buffer of pointers as its struct and its items from `front` up to `used`.
Records, layouts and forwarding headers are pushed whole, as before. The
oracle charges a young object by the same function.

**The first form cost more than it saved.** Setting an empty array's
`data` in `geng_array_alloc_unset`, a select on every allocation, and then
an unlikely test there, each moved puritty's resize counts by 1 to 4%, and
the test raised gitlog's pins from 12,653 to 12,972: what the allocation's
frame left on the stack changed what the minors pinned. The rare old case
moved into `old_alloc`, which is slow already, and `geng_array_alloc_unset`
is as it was. Plain builds from the same C, against the runtime before:

| resize input | before | F2 alone | F1 tested at allocation | final |
|---|---:|---:|---:|---:|
| `gitlog` | 4,264.0 M | 4,266 M | 4,323 M | 4,273.4 M (+0.22%) |
| `short-100000` | 1,408.3 M | 1,410.1 M | 1,434.7 M | 1,410.4 M (+0.15%) |
| `short-10000` | 349.3 M | 354.0 M | 349.7 M | 354.3 M (+1.4%) |

In the final form every input pins as many objects and runs as many full
collections as before.

**The oracle, again** (forced, every 16th slow allocation, nursery 128 KB, the
`accept` cases, the form with the allocation test, which differs from the
final only in where a young empty array points):

| kind | §RS16: summed | §RS16: most at one | now: summed | now: most at one |
|---|---:|---:|---:|---:|
| `derived` | 2,589,974,496 | 17,893,440 | 0 | 0 |
| `young-word` | 14,670,699,088 | 10,461,920 | 5,885,952 | 12,288 |
| `dead-young` | 20,188,333,728 | 27,687,616 | 8,663,847,328 | 21,957,936 |
| `lists` | 15,412,930,544 | 16,783,008 | 15,455,257,264 | 16,783,008 |
| `below-stack` | 565,294,640 | 20,483,328 | 669,262,624 | 9,663,648 |
| `unrooted` | 50,416,144 | 5,600,064 | 42,560,192 | 517,552 |

`dead-young` fell too, since a dead young string or number array no longer
keeps anything. No `under`, `filler-ptr`, `bad-young` or `disagree` report;
`json-deep`'s `freed` reports came back at this cadence (538 collections), the
same field of the same dead accumulator §RS16.2 traced, which depends on
layout. At defaults (196 collections) 899 MB of 1,433 MB marked was
retained, summed, against 933 of 1,410: what is left is `lists` (726 MB) and
`dead-young` (159 MB), F3 and F4. `json-deep` keeps 10.7 MB of 17.1 at one
collection, where it kept 33.7 of 41.4. One `gc-leftover-words` collection
that ran inside a minor charged 7.8 MB to a forwarding header, which names
its copy; what the words F2 dropped had held first is now charged to it.

`geng-c-gc` over `accept`: 266 pass, 41 skip, `let-generalized-log`'s known
divergence, as before.

**puritty.** Its perf records hold, all within: the thirteen throughput
inputs, plain and profiled, and the resizes, of which three count lower than
recorded (`long-10000` plain, 6.6%; profiled default `long-100000`, 3.6%)
and the records are left as they are. The oracle over the eight resize runs,
gitlog's two and the thirteen throughput inputs at defaults: 1.59% of the
bytes marked retained, summed, where §RS16's 21 runs kept 2.84%, nearly all
of it `dead-young`; no fault report.

**Gates:** every gate but fmt-fuzz on the first form, 19 of 19 in 4,137 s;
then `run`, `native`, `embed` and `cache` on the final form, 4 of 4 in
2,365 s, `run` 9,308 case-runs pass, as before.

**Left open:** F3 and F4 (dead young objects and the nursery's lists as
roots until a minor), which are now most of what is retained, and F5.

## RS18 · F3 and F4 measured, 2026-12-11

**Why.** After Dnene150, §RS16's F3 (dead young objects are Boehm's roots
until a minor) and F4 (the nursery's lists are) were most of what a full
collection kept that nothing reads. Gilbert asked for them measured.

### RS18.1 · The prototypes

Both are in `bench/memory/remset/f3-f4.patch`, against Dnene150's runtime,
behind a define each; none is in the runtime.

- **F3, `GENG_PROTO_F3`: a minor before a full collection.** Boehm is
  disabled for the length of a minor (`GC_disable`), so that no full
  collection starts inside one; when the minor ends, and before anything is
  allocated old, Boehm's own test (`GC_should_collect`, which a function
  added to `geng_gc.c` reaches, since it is static in the one unit) says
  whether its next allocation would collect, and if so a minor runs first and
  then `GC_gcollect`. The nursery Boehm then reads holds only what the minor
  pinned.
- **F4, `GENG_PROTO_F4`: the lists not roots.** `slots`, `slots_next` and
  `remembered` are not pushed. At `GC_EVENT_RECLAIM_END`, when the marks are
  final (the runtime registers no finalizer), an entry whose object Boehm did
  not mark is emptied, and the minor passes it by. An entry whose object is
  not Boehm's at all, a static top-level value's slot, is left alone: the
  first version read Boehm's header for one and failed
  `remembered-pinned-copies` under UBSan, which the guard (`GC_is_heap_ptr`)
  fixed. D766's disappearing links, the other way to make an entry weak,
  were not used: a cell taken outside a minor can be held twice and
  released twice.

The oracle now charges the lists apart (`slots`, `remembered`, `copied`),
and not at all under F4. Both prototypes, alone and together, pass `accept`
on `geng-c` and on `geng-c-gc` (266 pass, 41 skip, the known divergence).

### RS18.2 · What they keep

The oracle at defaults (Boehm's own collections) over `accept`'s 268
programs; no `under`, `freed`, `filler-ptr`, `bad-young` or `disagree`
report in any of the four.

| | collections | retained of marked, summed | by kind, summed (most at one) |
|---|---:|---|---|
| Dnene150 | 193 | 839 MB of 1,355 MB, 61.9% | `remembered` 636 MB (9.8 MB), `dead-young` 181 MB (20.8 MB), `slots` 17 MB (2.0 MB), `unrooted` 4.7 MB |
| F4 | 201 | 925 MB of 1,448 MB, 63.9% | `dead-young` 916 MB (18.8 MB), `copied` 4.4 MB, `unrooted` 4.7 MB |
| F3 | 336 | 5.4 MB of 827 MB, 0.65% | `unrooted` 4.9 MB (0.45 MB), `below-stack` 0.4 MB |
| F3 and F4 | 335 | 5.0 MB of 842 MB, 0.59% | `unrooted` 4.7 MB, `below-stack` 0.3 MB |

**F4 alone keeps as much.** What the lists held, dead young objects point
at too, and are charged with once the lists are not roots; the next minor
frees it in both. **F3 takes nearly all of it**, since a minor empties the
lists and leaves no dead young object. With F3, F4 adds nothing measurable.

### RS18.3 · What they cost

The corpus cases that kept most, built as the harness builds them (UBSan,
`-O1`), three runs each; peak resident, instructions, full collections, and
the longest stop, a minor (which in the runtime before may hold a full
collection inside it), a full collection, or a minor and the full one F3 runs
after it:

| case | peak, KB: before → F3 | instructions | full collections | longest stop, ms |
|---|---|---|---|---|
| `gc-leftover-words` | 105,776 → 67,888 | 33,762 M → 32,572 M (−3.5%) | 16 → 28 | 13.3 → 4.5 |
| `remembered-pinned-copies` | 66,188 → 57,528 | 32,929 M → 40,822 M (+24%) | 149 → 287 | 5.3 → 2.3 |
| `c-row-values` | 59,916 → 57,236 | 2,977 M → 2,847 M (−4.4%) | 2 → 3 | 6.5 → 4.3 |
| `json-deep-order` | 106,324 → 128,084 | 8,625 M → 7,393 M (−14%) | 3 → 3 | 25.3 → 12.8 |
| `task-scope-many` | 58,048 → 57,332 | 1,319 M → 1,188 M (−9.9%) | 1 → 2 | 7.5 → 3.5 |
| `source-race-shapes` | 57,856 → 57,864 | 5,269 M → 3,562 M (−32%) | 17 → 6 | 10.3 → 4.5 |
| `os-race-give-back` | 57,664 → 57,600 | 729 M → 554 M (−24%) | 1 → 1 | |
| `append-loop-entry` | 58,048 → 57,744 | 303 M → 328 M (+8.5%) | 0 → 1 | |

A full collection after a minor reads a nursery that is nearly empty, so it
marks less and stops for less; that is where the instructions go. The two
costs are of other kinds:

- **`remembered-pinned-copies`, +24%:** it allocates its arrays old, and
  every one of its 287 full collections was due at an old allocation, each
  with a minor run early for it: 589 minors where there were 356.
- **`json-deep-order`, peak +20%:** with Boehm disabled inside a minor, a
  minor that promotes much grows the heap where it would have collected.

F4 alone moves little but one peak: `remembered-pinned-copies` peaks at
58,112 KB where it peaked at 66,188, its arrays freed one collection sooner.

**puritty** (its core-bench, built from the same C with each define, no
profile): every throughput input counts within 0.3%, F3 or not, with its
peak unchanged. The resizes with F3:

| resize | instructions | peak, KB | longest stop, ms |
|---|---|---|---|
| `short-100000` | 1,419.9 M → 1,361.6 M (−4.1%) | 58,112 → 57,792 | 0.85 → 0.21 |
| `short-10000` | 342.8 M → 318.2 M (−7.2%) | 58,116 → 57,600 | |
| `long-10000` | 231.6 M → 214.7 M (−7.3%) | 57,356 → 58,112 | |
| `long-100000` | 274.0 M → 264.5 M (−3.5%) | 57,280 → 63,644 | |
| `long-100000`, unlimited | 685.6 M → 685.1 M | 75,164 → 75,420 | 0.52 → 0.42 |
| `gitlog`, unlimited | 25,097 M → 25,023 M (−0.3%) | 90,780 → 93,596 | 1.02 → 0.41 |

F4 changed none of puritty's counts by more than 0.1 M.

### RS18.4 · What could be done, not yet decided

| option | for | against |
|---|---|---|
| F3 as prototyped | retention at a full collection from 62% to under 1% of what is marked; the longest stop about halved in every program measured; most programs and puritty's resizes count fewer instructions | `remembered-pinned-copies` +24% from early minors; `json-deep-order` +20% and puritty's `long-100000` +11% peak, from a heap grown inside a minor |
| F3 refined | the same, with an early minor only where the nursery holds enough to be worth one (its bytes since the last minor against what the full collection will mark), and Boehm allowed to collect inside a minor that has promoted past a bound | not measured |
| F4 | nothing F3 does not do; one peak lower alone | a scan of the lists at every full collection; a crash for an entry it empties wrongly |
| neither | no change | the 62% |

**Recommended:** F3, refined for its two costs and measured again before it
is built: it is the one change here that frees what F3 and F4 found, and it
shortens pauses (G7) where it does. F4 not, since F3 leaves it nothing to
do. F5 (stale stack below a deep return) stays open; only `json-deep` shows
it.

## RS19 · A full collection after a minor, Dnene151, 2026-12-11

**Dnene151: Boehm collects after a minor collection, not inside one or
before one.** Gilbert agreed to §RS18.4's recommendation: F3, refined for
its two costs, and not F4.

**What it does** (`geng.c`, "A FULL COLLECTION AFTER A MINOR"):

- Boehm is disabled for the length of a minor, and its free-space divisor
  is 16 meanwhile, so that where it must grow it grows by a sixteenth of the
  heap and not by the whole heap D520's divisor of 1 takes.
- When a minor ends, it collects if `geng_gc_room`, the bytes Boehm may
  still allocate before its own test makes a collection due, is no more
  than that minor promoted. A collection that the next minor would make due
  runs now, one minor early.
- An allocation made old that makes one due runs a minor first, if the
  nursery's chunks hold an eighth of what Boehm holds (its heap less its
  free blocks); otherwise Boehm collects as it allocates, as before.

`geng_gc_room` is new in `geng_gc.c`, the runtime's one unit of Boehm,
since what it reads (`min_bytes_allocd`, `GC_adj_bytes_allocd`) is static
there. The nursery's statistics count `fulls_after_minor` and
`early_minors`.

**Getting there.** §RS18's prototype cost `remembered-pinned-copies` 24%
and `json-deep-order` 20% of its peak. Two versions on the way, measured:

- Only the eighth rule for early minors: `remembered-pinned-copies` 6%
  fewer instructions than before, its 287 early minors down to 16, since
  164 of them had found one 32 KB chunk in use. But `source-race-shapes`
  counted 12.6 G instructions where it had counted 5.3 G: the rule's
  `GC_get_memory_use` walks every heap block, on every old allocation. It
  is the heap less its free bytes now, two counts.
- `json-deep-order` still peaked at 128 MB: a collection due in a minor
  waited for the minor's end, 72 MB allocated past the last where Boehm
  would have collected at 59. Collecting a minor early, by the room, took it
  to 90 MB, under the 106 MB before.

**Measured** (the cases built as the harness builds them, against
Dnene150's runtime; the stop is the longest minor, full collection, or
minor and the full collection after it):

| case | peak, KB | instructions | longest stop, ms |
|---|---|---|---|
| `gc-leftover-words` | 105,776 → 60,976 | 33,762 M → 32,628 M (−3.4%) | 13.0 → 4.4 |
| `remembered-pinned-copies` | 66,188 → 58,112 | 32,929 M → 28,001 M (−15%) | 5.3 → 3.0 |
| `c-row-values` | 59,916 → 58,048 | 2,977 M → 2,833 M (−4.8%) | 6.6 → 4.2 |
| `json-deep-order` | 106,324 → 89,940 | 8,625 M → 7,371 M (−15%) | 27.2 → 11.1 |
| `task-scope-many` | 58,048 → 57,856 | 1,319 M → 1,202 M (−8.9%) | 7.5 → 3.5 |
| `source-race-shapes` | 57,856 → 57,920 | 5,269 M → 3,514 M (−33%) | 8.3 → 4.2 |
| `os-race-give-back` | 57,664 → 57,832 | 729 M → 550 M (−25%) | |
| `append-loop-entry` | 58,048 → 58,048 | 303 M → 373 M (+23%) | |

`append-loop-entry` is the cost: a short program that ended before its
first full collection was due now runs it, a minor early, with two early
minors.

The oracle over `accept` at defaults: 16.1 MB of 866 MB marked retained,
summed over 239 collections (1.85%), where Dnene150 kept 839 MB of 1,355
(61.9%); no fault report. Most of what is left is F5: `json-deep` keeps
7.9 MB below the marking frame at one collection, its 100,000-level
recursion's stale stack, which `dead-young` had been charged with first.
(§RS20 found this charge was the oracle's: it read that stack after
marking. Read as Boehm read it, the same objects are `unrooted`.)
`geng-c-gc` over `accept`: 266 pass, 41 skip, the known divergence.

**puritty** (its core-bench from the same C, no profile): the thirteen
throughput inputs within 0.1%, peaks the same. The resizes:

| resize | instructions | longest stop, ms |
|---|---|---|
| `long-10000` | 231.6 M → 214.6 M (−7.3%) | |
| `long-100000` | 274.0 M → 263.2 M (−3.9%) | |
| `long-100000`, unlimited | 685.6 M → 683.4 M | 0.48 → 0.67 |
| `short-10000` | 342.8 M → 319.1 M (−6.9%) | |
| `short-100000` | 1,419.9 M → 1,361.8 M (−4.1%) | 0.85 → 0.30 |
| `short-100000`, unlimited | 1,831.2 M → 1,836.9 M (+0.3%) | |
| `gitlog` | 4,274.4 M → 4,237.0 M (−0.9%) | |
| `gitlog`, unlimited | 25,097 M → 25,026 M (−0.3%) | 1.03 → 0.45 |

Every resize peaks within 1 MB of before but `gitlog` unlimited, 90,436 KB
→ 93,852 KB (+3.8%).

**Gates:** all but fmt-fuzz, 19 of 19 in 4,128 s; `run` 9,308 case-runs
pass, as before. puritty's perf records hold, and the twelve resize counts
that fell are recorded again (its `vt-core.md` §VC87).

**Left open:** F5, the stale stack below a deep return, now the largest
thing a full collection keeps in the corpus (`json-deep`, 7.9 MB at one).
Built as Dnene152 (§RS20).

## RS20 · The stack below the mark, cleared: F5, Dnene152, 2026-12-11

**Dnene152: when marking starts, the page of stack below the collection
event's frame is zeroed, on the program's thread.** §RS16's F5, the last
retention §RS19 left.

**The oracle first measured the wrong stack.** It charged `below-stack`
from the words between its own frame and the marking frame as they were
at the end of marking: Boehm's own frames, written while it marked, not
what it had read. A 64 KB clear measured that way halved `json-deep`'s
charge at defaults and doubled it with a collection forced every 16th
slow allocation. The oracle now copies that range when Boehm pushes the
stacks (`oracle_stack_read`, called from `push_nursery` before
`GC_push_all_stacks`) and charges the copy. Read so, Dnene151 keeps
nothing below the marking frame: `push_nursery`'s frame is 32 bytes under
it. What the stale words keep turns up as `unrooted` instead, objects no
word the oracle copies reaches, since they sit in the frames
`GC_push_all_stacks` builds below `push_nursery` (its own, and the
callee-saved registers it stores) before it reads from its stack pointer.

**What it does** (`geng.c`, "THE STACK BELOW THE MARK, CLEARED"): at
`GC_EVENT_MARK_START` the runtime zeroes 4 KB below the event's frame,
when the frame is on the program thread's stack and 68 KB above its
floor. Boehm's frames for the push are built there afterward, and their
unwritten slots read zero. A library's host stack has no known floor, and
is not cleared; nor is a build without the nursery.

**Size.** On `json-deep` at defaults, with the oracle corrected:

| clear | retained, summed | `unrooted`, most at one | `young-word`, most at one |
|---|---|---|---|
| none (Dnene151) | 9,993,904 (5.07%) | 3,902,768 | 5,424,720 |
| 1 KB | 432 | 80 | 64 |
| 4 KB | 352 | 80 | 16 |
| 16 KB | 10,334,288 (4.89%) | 80 | 5,424,720 |
| 64 KB | 47,280 (0.02%) | 80 | 46,848 |

Every size removes the `unrooted` retention. The `young-word` one, an
array in the nursery whose word at +16 keeps 5.4 MB, comes and goes with
the size and is not explained: the young array is kept by a minor's scan
of the program's live frames, which a clear below the mark does not
reach, and the program's later frames are built over what was cleared or
not. 4 KB is chosen: one page, and past every unrooted word.

**Measured.** The oracle over `accept` at defaults, both with the
corrected charge: retained 29.5 MB of 865 MB summed (3.41%) before,
6.2 MB of 862 MB (0.72%) after; `unrooted` most at one collection
9,299,024 → 322,272; `json-deep` 18.7 MB kept at one collection → 47 KB.
No fault report. `json-deep`'s peak 152,364 KB → 136,748 KB (−10.2%),
12,602 M instructions → 12,590 M. Seven other cases (§RS19's) count
within 0.03% of Dnene151 and peak within 1 MB. `geng-c-gc` over
`accept`: 266 pass, 41 skip, the known divergence.

What the oracle still finds is `remembered-pinned-copies`' 2.6 MB of its
own remembered set, and `unrooted` words in programs with threads
(`source-race-shapes` 0.32 MB), whose other threads' stacks are not
cleared.

## RS21 · The weak objects read only when a target moves, Dnene197, ported for 0.1.1, 2026-12-22

**Dnene197: a weakly remembered old object is listed under each pinned
object it points at, its targets, and a minor reads it again only when it
does not pin one of them.** Decided and built on nene for 0.2.0
(`m4-self-host.md` §SH29 to §SH31 on the branch `compiler`, commit
`5b8e93606`); the same change to `geng.c` is ported here, at Gilbert's
request, for 0.1.1. The patch applied to `v0.1.0`'s runtime unchanged
except for its comments, which pointed at `m4-self-host.md` and point here.

**Why.** D766 (decided in §RS11, built in §RS12) keeps an old object that still points at
a pinned young object after a minor on a weak list, so that the next minor
updates the pointer if the young object moves. Every minor read every
object on that list whole. A deep walk keeps a few young objects pinned for
a long time (a word of its stack names them), and everything promoted
meanwhile that points at them joins the list. Measured on nene in the
self-hosted compiler's `drop` pass, natively: up to 723,652 entries, read on
each of 11,390 minors, and 99.97% of those reads changed nothing, since a
pinned object does not move.

**What changed** (`geng.c`, all of it):

- `weak_entry` replaces `weak_object`: its own disappearing link, the
  object's header, and the minor that last read it (`read`), in chunks of
  `CELL_CHUNK` that never move, since Boehm holds the links' addresses. The
  cells stay, for the weak slots only.
- `scan` collects the young objects an old object still points at
  (`TARGET`, inside `FORWARD`, a view's block, a string's buffer) into
  `N.found`; `remember_again` lists the new entry under each in
  `N.targets`, through `target_list` and an address index `targets_index`
  makes again each minor.
- `minor_scan`'s weak-objects loop is replaced: a target still pinned is
  kept with its entries untouched; a target not pinned has moved, and each
  entry under it is read once (`weak_read`), then listed again under the
  pinned objects it still points at, or dropped.
- `weak_check`, under `GENG_GC_STRESS` only (the `geng-c-gc` target): last
  in every minor's scan, every entry left unread is read too, and the
  runtime crashes if a byte of it changes. It runs last because an object
  left unread may be one a transient's write put on the barrier's
  whole-object list, which the same minor reads later; nene's first
  placement, straight after the weak-objects step, crashed `embed`'s
  `json-test-suite` for that reason.
- `GENG_NURSERY_STATS` reports `weak_most` (entries at once, at the most)
  and `weak_read` (entries read again, in all).
- In passing: a layout field pointing into a young block through an old
  view (D1014's `at & 4` path) now makes the block a target and answers
  young. Before, `scan` answered neither, so such an object, unless
  something else kept it on the list, was not remembered, and its pointer
  could be left at the block's old place when the block moved. Found on
  nene by reading the code; no case was seen to fail from it.

**Why skipping is safe.** A pinned object does not move, and a store into an
old object since the last minor went through the write barrier, onto a list
the minor reads anyway (the slots, or the whole-object list for
transients). `weak_check` holds that claim on every minor of every
`geng-c-gc` run.

**Measured on nene**, natively, on the front end's Core (0.2.0's
self-hosted passes; 0.1.x's compiler is the Haskell binary and does not run
them):

| | before | Dnene197 | node |
|---|---:|---:|---:|
| `drop` alone | 138.5 s | 5.7 s | 17.2 s |
| `appends` alone | over 30 min | 48.2 s | 155.9 s |
| native's whole pass list | 233 s | 67.6 s | 209 s |

Every output byte for byte the same. For 0.1.1 the gain is for users'
native programs of that shape, a deep walk that allocates while it holds
pinned objects; a program without one has a short weak list and gains
nothing.

**Also in this port.** `bench/memory/roots/roots.py` patches `geng.c` by
the text of its stats line, which Dnene197 changed; its anchor is the new
line. Its `clear` variant's anchor at `alloc_slow` had already stopped
matching before this change, since the oracle's `ORACLE(oracle_tick())`
now comes between the function's first line and the `#ifdef
GENG_GC_STRESS` it named; it names the first line alone (found on nene).
Both variants patch this `geng.c` and compile under `-Wall`.

`resolve` failed three cases from this worktree before any of this, and
not for the runtime: a report header holds the case's work directory,
which `geng-lang-0.1_fixes`'s path makes ten characters longer than
`geng-lang`'s, and the front end breaks a long header where the path's
length puts the break. `harness/resolve.py` compares such a header as one
line now, as on the branch `terminal` (`m4-terminal.md` §TU16.7 there). `harness/simulation`'s `hello-native` recording holds a native
binary, and is recorded again with this runtime.

**Gated here**, every gate but `fmt-fuzz` (no syntax changed), then
`scaling` alone, as nene advised: `run` 8995 pass, 64 diverge (the known
ones), 0 fail, `remembered-pinned-copies` within its memory bound and
every `geng-c-gc` case through `weak_check`; `optimize` the 4 known
divergences; `embed` 195 pass, 0 fail, 8 skip, the stress build in library
mode among them; `native` 13 of 13; `resolve` 36 of 36; `scaling` 0
failures. `simulation`'s "each way a run ends" stopped at 697 of 729 paths
under the full run's load and passed alone, as it has before.
