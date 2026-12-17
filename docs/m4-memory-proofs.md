# M4 · Fewer collections by proof: frees, owned types and regions (survey, 2026-11-03)

*The ownership mark is written `taken` here; it was `moved` until 2026-11-07
(Dnene18, `open-items.md`), and commit messages before then use that word.*

Status: **survey, answered 2026-11-03 (§MP9, D1051–D1055): all five leanings taken.** Nothing in the compiler or
the runtime is changed. The measurements are `bench/old-census/`: a census
build of the runtime that follows everything that enters Boehm to its death,
and an experiment build whose frees stand in for proofs, as
`bench/owned-free/` stood in for D1026's (`m4-free.md` §FR3).

Governing decisions: **D1028** (the collector stays; owned values are freed
where the checker sees them dropped), **D1026**/**D1031** (a builder's
buffer and an owned value's block freed at a drop), **D976** (a builder
write is a store: the checker refuses every program that could read an
older handle), **D926** (D913's analysis is held for builders and moves to
the persistent types "as a speed"), **D928**–**D930** (borrows are
second-class; escapes and borrowed results are inferred), **D914**/**D915**
(no reference counting; a precise collector registered).

Gilbert decided on 2026-11-03 that the perf gates keep counting the
collector's instructions, and that the way to fewer collections is more of
what ownership proves freed. He took three suggestions, each to start as a
measured survey:

1. **Frees from uniqueness**: a free at last use for any value proven
   unique (arrays, strings, records), not only builders, with no syntax and
   the collector as fallback.
2. **More owned types** in `core` like `Bytes.Owned`, such as an owned
   read-only array freed at its drop.
3. **Scoped regions**: allocations that cannot escape a block, freed at
   its end, as a type-system addition, last.

The three share one question: what dies old, where is it made, and which of
the three could free it. So this is one survey with one census (§MP2,
§MP3), then a part for each (§MP4–§MP6).

## MP1 · What was asked, and what was found

| found | § |
|---|---|
| **Only what dies old costs a collection.** The nursery reclaims young garbage for nothing, so a free can only win on an object that is promoted, or born old because it is over a chunk (32 KB), and then dies. The census follows exactly those | MP2 |
| **Four workloads, one shape on top.** On puritty's resize, its frame loop and the C backend compiling itself, the largest thing dying old is **a buffer outgrown by an accumulator**: a persistent `Array` or `String` appended to in a loop (`joinLines`' line, 60% of the resize; `View.evict`'s worklist, 26% of the frames; `String.join` and the printer's output in the self-compile), or a builder outgrowing its buffer | MP3 |
| **A builder's outgrown buffer is never given back**, though D976 already proves no older handle reads it. Freeing it on D1026's tests needs no new proof. Alone it gives back 303 MB over gitlog's feed and 20 resizes, halves that run's page faults and takes its heap at exit from 127 MB to 85 | MP4.1, MP4.4 |
| **A persistent accumulator is rarely unique as written, because an append adopts its operand.** `[] ++ b` is `b`, and an append writes into an operand's spare room, so an accumulator that starts empty or from a caller's value shares that value's buffer. `joinLines`' line starts as an alias of a live row, and `String.join`'s accumulator starts as the first string of an array the caller still holds. A proof must know where an accumulator's buffer came from, and the runtime needs an append that never adopts | MP4.2 |
| **Freeing what the accumulators outgrow**, at the four sites where reading the code shows the accumulator threaded once, with the frees above: the 10,000-row line's 20 resizes 22 → 18 ms and 14 → 8 full collections, its 100 resizes 84 → 75 ms and 61 → 32, the 100,000-row line 50 → 44 ms and 11 → 6, the self-compile 410 → 391 ms. The frame loop runs 26 → 20 full collections at the same time. Every dump, display list and C file is the same byte for byte | MP4.4 |
| **"Any value proven unique" reaches little more than the accumulators.** What else dies old is trees of small objects (decoded rows, decoded Core) or rows held in an array until they are copied. A free of one small object saves nothing a collection would not, and freeing a tree is a walk of it | MP4.5 |
| **After those frees, the frame loop's largest remainder is one puritty intermediate**: scrollback rows decoded for a view into arrays of per-cell records and then copied into the view's screen, about 165 MB over 399 views. Decoding straight into the screen removes it with no language feature. The resize's remainder is the rows `m4-free.md` §FR5 already registered (D1030) | MP3, MP5 |
| **An owned array type has two candidates, and both are intermediates a program change removes.** No site needs one that a builder or a rewrite does not already serve | MP5 |
| **A region is OxCaml's locality, and Geng has its escape half**: D928's second-class borrows and D929's inferred escapes are the rule a region's values would obey. What a region would hold after §MP4's frees is small on puritty (the last worklist buffer of a frame, display-list builders, a resize's finished lines), and the self-compile's mid-lived Core escapes any phase it could be scoped to through shared names (read from the code, not measured) | MP6 |

## MP2 · The census

`bench/old-census/`, applied to a build's kept C (`geng make
--debug-info`, D1002) and compiled again with `-DGENG_OLD_CENSUS
-fno-omit-frame-pointer`:

- **`apply.py`** makes `geng_alloc` out of line, so that the six return
  addresses above it, read by the frame-pointer chain, name the allocating
  code. A young object's site goes in a shadow of the nursery, a 32-bit
  number for each 8 bytes of the reservation, and is carried over when a
  minor collection promotes the object.
- **Every object entering Boehm is counted** by site and by how it entered:
  promoted, born large, `ANY`, or `geng_alloc_old`'s.
- **Every one of 256 bytes or more, and one in 16 of the smaller** (weighed
  16), is followed by a disappearing link to the full collection that finds
  it dead. A drop (D1026, D1031) that gives it back first is noted as one.
- **`report.py`** resolves each site with `addr2line` to the innermost
  inlined frame that is Geng code, since the C carries `#line`s. When the
  allocation is in a runtime helper, the caller is named and the helpers are
  listed after `via`.

What to know when reading it:

- **The census build collects more often than the program does.** Its own
  tables and links are in Boehm's heap, so the frame loop runs 65 full
  collections in it and 26 as built. Counts of collections come from
  §MP4.4's builds, which have no census. The census's bytes are the
  program's.
- `entered` is exact. `died`, `dropped` and `alive` are the followed
  objects, and add up to `entered` within the sampling.
- A frame without a line number is reported by its function, so two
  functions are never merged into one `file:?` row.

The workloads, on the 9950X:

| name | what |
|---|---|
| resize | `core-bench long-10000 resizes 20 80 50 2000000000` less `resizes 0`: puritty's 10,000-row line, `vt-core.md` §VC32's method |
| feed | `core-bench gitlog.txt`: 25.8 MB of `git log` fed at 160 by 50 |
| frames | `core-view 160 50 gitlog.txt 16384 "" focused "" BACKS`: the core and `Vt.View` fed 16 KB a read with a frame after each (1,575 frames), then 399 frames scrolled back 37, 74, … rows (`harness/view/core-view`, puritty `renderer.md` §R8) |
| self | `bench/native-self`: the C backend compiling itself, 77 files to 15 MB of C |

## MP3 · What dies old

Per workload, MB: what entered Boehm, and of it what died old, what a drop
gave back first, and what was alive at exit. The rows are the largest
sources of what died old, with `gcs` the mean number of full collections
one lived through.

**resize** (entered 224, died 109, dropped 103, alive 13):

| died | dropped | gcs | where |
|---:|---:|---:|---|
| 64.9 | 0 | 1.3 | `Vt/Resize.geng` `joinLines`: `line = j.line ++ kept ++ …`, a line of up to 1.6 M cells grown by doubling |
| 19.8 | 0 | 1.4 | `Builder.slice` in `ringRowOf`: rows copied out of the old ring |
| 10.5 | 0 | 1.6 | `Array.slice` in `splitAt`: rows cut out of a joined line |
| 6.6 | 29.3 | 1.0 | `Vt.Recut.sliceIn`: page builders' outgrown buffers (the dropped ones are D1031's) |

**feed** (entered 95, died 1.7–8, dropped 49, alive 45): four full
collections, and what dies old is `Vt.Pages.packCells`' builders'
outgrown buffers. `m4-free.md` §FR5 said output costs the collector
little, and that still holds.

**frames** (entered 857, died 481, dropped 18, alive 358):

| died | gcs | where |
|---:|---:|---|
| 122.8 | 1.2 | `Vt/View.geng:1050` `evict`: `work = Array.pushLast n w.work`, a frame's worklist, over 32 KB so born old |
| 70.9 | 1.2 | `Vt.Pages.unpackText`: scrollback rows decoded for a view, a record and an `Array` of code points a cell |
| 57.8 | 1.0 | `Bytes.toHexString`: the harness printing each display list |
| 47.0, 24.8, 2.0 | 1.2 | `Vt.Pages.unpackRows`: the same decode, the rows and their style runs |
| 35.8 | 1.0 | `String.join`'s fold: the harness joining each frame's hex |
| 25.6 | 1.1 | `Vt.Term.newScreen`: the view's own screen builder, filled |
| 19.8 | 1.2 | `Vt/Pages.geng:501`: the decoded rows converted to the screen's cells |
| 10.2 | 1.0 | `Vt.lineFeed` → `pageOut`: pages made as the history fills (they die when `dropOver` drops them) |
| 9.8, 9.4 | 1.0 | `View.push16`, `push24`, `writeRun`: display-list builders' outgrown buffers |

**self** (entered 265, died 136, dropped 0, alive 129):

| died | gcs | where |
|---:|---:|---|
| 35.0 | 1.1 | `String.join`'s fold: `acc ++ sep ++ s`, 15 MB of C grown by doubling |
| 11.2, 8.4 | 1.0 | `Geng.C.Print.lineDirectives`: `{ acc \| out = acc.out ++ … }` over 90,000 lines |
| 5.7, 2.2, 2.0, 1.7, … | 1.5 | `Geng.Core.V7.decode*`: the decoded Core, about 30 MB in all |
| 4.6, 3.7, 2.9 | 4.2 | `Geng.Core.Wire.spanOf`, `expr`, `each`: spans and nodes kept across four collections |
| 4.0 | 1.5 | `Protobuf.Decode.repeated` |

Most of what dies old falls into four shapes:

- **A. A persistent accumulator outgrowing its buffer**: `joinLines`,
  `evict`, `String.join`, `lineDirectives`.
- **B. A builder outgrowing its buffer**: `sliceIn`, `packCells`,
  `push16`/`push24`, `newScreen`.
- **C. A tree of small objects that lives a little while**: decoded
  scrollback rows, decoded Core, wire spans.
- **D. Rows held in an array until they are copied**: the resize's slices.

## MP4 · Proof 1: frees at last use

### MP4.1 · A builder's outgrown buffer (B)

`geng_transient_copy` replaces a builder's buffer when a write outgrows it,
and leaves the old buffer for the collector. When the handle was `MINE`,
nothing else can read that buffer. `toArray` and `fromArray` are the only
ways a buffer is shared, and both leave the handle `FROZEN`. D976's checker
refuses every program that could read an older handle. These are the
conditions D1026's drop already rests on, so the old buffer can be given
back on D1026's tests: it holds no pointers, it is old, and it starts its
block. No primitive in `os` takes a builder, and the runtime hands out no
builder's buffer. FFI should be checked when this is built.

### MP4.2 · Why a persistent accumulator is not unique as written (A)

A persistent `Array` or `String` natively is a view into a buffer with room
(`geng_prim_arr_append`, `geng_prim_str_append`). An append that fits
writes into the room and answers a new view of the same buffer. One that
does not fit copies both into a new buffer twice the size, and the old one
dies once its views are dead. Under D903's rule this is persistent: an
older version still reads its own length.

Freeing the outgrown buffer needs every view of it to be dead. A linear
thread of the accumulator gives that for the views the thread made, but the
append also **adopts its operands**:

- `[] ++ b` answers `b`, and `"" ++ b` answers `b`;
- an append whose right operand has room at its front writes the left one
  there and answers a view of the right one's buffer.

So an accumulator's buffer may be a value someone else still holds. In
`joinLines`, `line` is reset to `[]` at each line's end, and the next row's
`kept`, a view of `row.cells` while `flow.rows` still holds the row, becomes
the line. `String.join` starts its fold from `first`, an element of the
caller's array. `lineDirectives` starts `out` at `""` and appends `line ++
"\n"`, which may have been written into the room of the text `String.split`
cut `line` from. In each case the first buffer the accumulator outgrows is
not the accumulator's.

What makes a proof possible is an **append for an owned accumulator** (`_u`,
as D913's twins were to be): it never adopts, so an empty left side copies
the right one into a new buffer, and it frees the buffer it outgrows. Then
an accumulator started from `[]`, `""` or a value it made owns every buffer
it ever holds, and the proof is D913's: the accumulator threaded once, with
reads borrowing. A static `[]` or `""` is never freed (Boehm does not own
it). Not adopting costs one copy of the first right operand, which the
first growth copies anyway.

### MP4.3 · Would the proof fire

| site | what the inference needs | fires |
|---|---|---|
| `View.evict`, `collectRow` (`w.work`) | `w` is `taken`, and `Work` is affine since it holds a builder, so the checker already says `w` is held once. `work` starts as `[]`, and is read only by `Array.last`, `dropLast` and `pushLast` threaded through `w` | yes, from D1026's walk of an affine record's places, widened to its persistent fields |
| `joinLines` (`j.line`) | `j : Joined` is a plain record threaded through a recursion. That every caller hands `j` over is inferred over the call graph, as D913's plan inferred signatures. `j.line` is read by `Array.length` and `endColumn` (borrows) before the append, and reset to `[]` when the line is pushed into `lines` | yes, with parameter facts inferred, and only with the `_u` append, since the line adopts `kept` |
| `lineDirectives` (`acc.out`) | `Array.foldl` threads its accumulator once (`m4-unique.md` §UQ6 E). The record is rebuilt each step and `out` is not read again | yes, with the fold fact |
| `String.join` (`acc`) | starts from `first`, which is the caller's | no as written. `core` can start from a copy, or size the result first and copy each piece once, which needs no proof and makes no garbage |

Every site was checked in the C: nothing reads the accumulator after the
append that may free its old buffer (`exp.py`'s list says so per site).
`lineDirectives`' "reads after" are the other branches of one `when`.

### MP4.4 · The experiment

`bench/old-census/exp.py` puts two frees into a build, chosen by
`GENG_EXP`:

- **1**: §MP4.1's free in `geng_transient_copy`.
- **2**: at the four sites of §MP4.3, `_u` appends that free a buffer they
  outgrow, but only if an append at that site made it. A side set holds the
  buffers made old at each site, `String.join`'s by the call that made them,
  and is emptied at every full collection. So a buffer an accumulator
  started from is never freed. This is the stand-in for the proof, the role
  `bench/owned-free`'s set played.

**It stays right** (`check.sh`): in all four modes, the dump after 20 drags
of the five resize inputs, `core-view`'s display lists over gitlog and 399
views, and the self-compile's C are the same as mode 0's byte for byte.

**What each gives back** (`GENG_EXP_STATS`):

| workload | builder growth | accumulators |
|---|---:|---:|
| 10,000-row line, 20 drags | 10.7 MB | 43.3 MB |
| 100,000-row line, 20 drags | 103 MB | 62 MB |
| 100,000 short lines, 20 drags | 67 MB | 14 MB |
| gitlog, fed and 20 drags | 303 MB | 67 MB |
| frames | 7.5 MB | 203 MB |
| self | 0 | 62 MB |

**What it buys** (`matrix.py`, median of seven, the four modes interleaved;
the resize rows have the feeding's collections and faults taken off; ms is
`core-bench`'s or the compile's own clock, else wall time):

| workload | mode | ms | user | faults | full GCs | heap MB |
|---|---|---:|---:|---:|---:|---:|
| 10,000-row line, 20 resizes | as built | 22 | 15.9 | 8,656 | 14 | 37.7 |
| | builder growth | 22 | 19.1 | 8,751 | 12 | 37.6 |
| | accumulators | 18 | 14.0 | 6,713 | 11 | 29.3 |
| | both | **18** | 13.1 | 7,048 | **8** | 29.2 |
| 10,000-row line, 100 resizes | as built | 84 | 80.0 | 10,324 | 61 | 37.7 |
| | both | **75** | 69.6 | 9,212 | **32** | 37.6 |
| 10,000 short lines, 20 | as built | 17 | 12.1 | 6,010 | 2 | 25.1 |
| | both | 16 | 12.7 | 5,405 | 2 | 25.1 |
| 100,000-row line, 20 | as built | 50 | 44.5 | 10,989 | 11 | 83.3 |
| | builder growth | 45 | 41.1 | 8,809 | 7 | 66.5 |
| | both | **44** | 39.6 | 8,858 | **6** | 66.5 |
| gitlog, 20 resizes | as built | 971 | 963 | 15,765 | 12 | 126.7 |
| | both | 962 | 960 | **7,505** | 10 | **84.7** |
| frames, 399 views | as built | 1,048 | 955 | 92,120 | 26 | 457 |
| | both | 1,046 | 963 | 90,838 | **20** | 460 |
| self-compile | as built | 410 | 387 | 50,585 | 8 | 232 |
| | accumulators | **392** | 370 | 49,074 | 7 | 238 |

What the tables say:

- **The long-line resizes gain most**, and on the case where one more word
  of `Term` moved the count (`open-items.md`, 2026-11-03) the full
  collections fall from 14 to 8. Most of that is `joinLines`' line, which
  only the accumulator frees reach.
- **Builder growth matters where history is large**: on the 100,000-row
  line and gitlog it is the whole gain, and halves gitlog's faults.
- **The frame loop's time does not move** though a quarter of its full
  collections go. Its time is its work, as `m4-free.md` §FR5 found for
  output.
- **The self-compile gains 4.6%**, all of it `String.join` and
  `lineDirectives`.
- One run in the 100-resize row shows the builder-growth mode alone with 63
  collections against 61. The modes are interleaved, but a count that small
  a move apart is within the runs' spread.

### MP4.5 · What "any value proven unique" would add

The suggestion was a free at the last use of any unique array, string or
record. After §MP4.4's frees, the census (`GENG_EXP=3`, both builds in
one) says what still dies old:

- **resize** 109 → 61 MB: each finished line's last buffer, which dies when
  `splitAt` has cut it (28 MB), and the C rows (29 MB).
- **frames** 481 → 328 MB: the decoded scrollback rows (about 165 MB), the
  harness's printing (72 MB), `newScreen` (26 MB), `evict`'s last buffer of
  each frame (13 MB), and the display-list builders (19 MB).
- **self** 136 → 82 MB: decoded Core, spans and protobuf, in small objects
  that live one to four full collections.

A last-use free of a single small object would give back what the next
collection would. The bytes are in **trees** (a row array of cell records
of code-point arrays, a Core expression) and in **arrays of rows**. Freeing
those needs every node unique, which persistent sharing defeats: a decoded
row's clusters are interned in a table the view keeps. It also needs a walk
of the tree at its last use, the drop cascade of D914's counting. Proving
it is the inference §FR6 b called fragile, now over whole trees.

So the part of proof 1 the census supports is **the accumulators and the
builders**, and not a general last-use free.

## MP5 · Proof 2: more owned types

The suggestion was an owned read-only array in `core`, freed at its drop,
for puritty's `viewAt` rows and selection text. On the census:

- **`viewAt`'s decoded rows** are the frame loop's largest remainder (about
  165 MB over 399 views, §MP4.5). They are not kept: `rowsBetween` decodes a
  page into `DumpRow`s (a record and an `Array Int` of code points a cell),
  converts them to the screen's packed cells (`Vt/Pages.geng:501`), and
  `writeRows` copies those into the view's screen. Two intermediates, each
  dropped a moment after it is made. An owned array would free them at that
  drop. Decoding a page straight into the screen's builder would not
  allocate them at all, and the cells would be written once.
- **The resize's rows** (`ringRowOf`, `splitAt`, 29 MB) are the same
  shape, already registered by `m4-free.md` §FR5 and D1030: rows written
  straight from the old ring into the new one would not be made.
- **Selection text** is made once at a button's release. It does not show
  in any census, and at a 10 MB paste it is one large block a collection
  later.
- **The self-compile** has nothing an owned type fits: its garbage is
  shared trees.

An `Array.Owned` would be §OP6 B for arrays: affine, opaque, read by its
own functions, made from a builder at its exact size, and freed at the
drop. It is cheap to add. But both candidates are better served by not
making the intermediate, and a builder already is an owned array where one
is wanted.

## MP6 · Proof 3: scoped regions

**What a region would be.** A block whose allocations cannot outlive it,
freed together at its end. In the literature:

| system | what it does | for Geng |
|---|---|---|
| MLKit (Tofte and Talpin, 1994–97) | regions inferred for a whole ML program, freed at their scope's end; a collector added later (Hallenberg, Elsman and Tofte, PLDI 2002) because inference alone leaked on some programs | inference everywhere was not enough without a collector |
| Cyclone (Grossman et al., PLDI 2002) | lexical regions written by the programmer, region polymorphism, checked | the written form, and its weight in signatures |
| OxCaml locality (Jane Street, "Oxidizing OCaml: Locality"; Lorenzen et al., ICFP 2024) | a `local` value cannot escape its region and may live on a stack; locality is inferred within a module; `exclave_` returns into the caller's region; the collector is kept | the nearest: a mode beside the collector, inferred where it can be |
| Rust | lifetimes are regions for borrows; arenas such as `bumpalo` tie allocations to a lifetime | regions as a borrow's scope |
| Go | arenas shipped as a `GOEXPERIMENT` in Go 1.20 (proposal #51317); their status since was not checked here | a library arena without types to keep values from escaping |
| Haskell `ST` (Launchbury and Peyton Jones, 1994) | a rank-2 type keeps state inside its `runST` | escape by typing, with no new kind of value |

**Geng has the escape half.** D928 makes a borrow second-class: it may be
read and handed to what only looks, but not stored, returned, or captured by
a closure that escapes. D929 and D930 infer which parameters escape and
which results are borrows. A region's values obey exactly that rule. A
`local` allocation in OxCaml's sense would be a value with a borrow's
restrictions, allocated in the block's arena instead of the nursery, with a
way to return one into the caller's (`exclave_`).

**What it would win.** The nursery is already a region for whatever dies
before the next minor collection. A region wins only on what a block makes
that would be promoted or born old and dies at the block's end. After §MP4's
frees, the census puts that at:

- **frames**: `evict`'s last worklist buffer (13 MB), the display-list
  builders (19 MB), and the decoded rows if they are still made (165 MB),
  over 1,974 frames.
- **resize**: the finished lines and the rows (57 MB of the 61 left), all
  dead at the resize's end. This is the best fit: one call, with a clear
  end, that drops everything it built but the new screen and pages.
- **self**: the decoded Core lives from decoding through lowering. A region
  around those phases would have to let the lowered program keep the names
  it shares with the Core, which is the escape the rule forbids. Read from
  the code, not measured.

**What it would cost.** A region's arena holds pointers into the nursery
and Boehm, so a minor collection and a full one must scan it as roots, as
they scan a chunk in use (D590). Nothing outside may point into it, and that
is what the typing ensures. It is a type-system addition, with its error
messages, and `geng docs`, `diff` and the semver rules must say where a
function takes or answers a local value. On JavaScript and the BEAM it does
nothing.

## MP7 · What was not measured

- **A real inference.** §MP4.3 is read from the code, four sites. The
  number of sites a pass would find across `core`, the packages and the
  corpus, and how often one silently stops firing after a refactor, are the
  pass's census, as D913 planned.
- **The `_u` append's cost where it does not adopt**: one copy of the first
  operand. The experiment frees but still adopts, so it does not have that
  copy.
- **Freeing decoded trees** (C) or a region's arena. §MP5 and §MP6 give
  the census's bytes for what they would reach, not a run with them freed.
- **The puritty rewrites** of §MP5 (rows decoded straight into the
  screen, D1030's rows straight between rings).
- **The core-golden, wire and other gates**: nothing in the compiler or
  `core` changed.

## MP8 · For Gilbert

1. **Free a builder's outgrown buffer** (§MP4.1), natively, on D1026's
   tests. *Leaning: yes, first.* It needs no new proof, since D976 already
   gives it, and it is a few lines in `geng_transient_copy`. It is the
   whole gain on large histories and halves gitlog's faults. FFI is checked
   for anything that lends a builder's buffer when it is built.
2. **`String.join` sized first in `core`.** *Leaning: yes, with 1.* The
   result's length is known before any copy. Every target gains, with no
   proof and no garbage, and it is the self-compile's largest source of old
   garbage.
3. **Proof 1 proper: `_u` appends for accumulators the inference proves**
   (§MP4.2, §MP4.3). An append that never adopts and frees what it
   outgrows, emitted where an `Array`, `String` or `Bytes` accumulator is
   threaded once from an empty or fresh start. The inference is D926's held
   analysis, moved to the persistent types as D926 said. *Leaning: yes,
   after 1 and 2, starting with accumulators in affine records (`evict`)
   and fold accumulators (`lineDirectives`), then parameters threaded
   through a recursion (`joinLines`).* It is where the long-line resize's
   gain is. With D917, a report on request would say which accumulators
   were proved, never a warning. A general free at last use of any unique
   value is not pursued (§MP4.5).
4. **Owned types** (§MP5). *Leaning: no new owned array now.* Register
   in puritty instead the decode of scrollback rows straight into the view's
   screen. It is the frame loop's largest remainder, and making nothing beats
   freeing it. Revisit `Array.Owned` if a value must be kept and dropped
   that a builder cannot serve.
5. **Scoped regions** (§MP6). *Leaning: registered, not now.* If they come,
   OxCaml's locality is the model, built on D928's second-class rule, with
   a resize as the first block to scope. Measure again once 1–4 are built
   and Gilbert uses puritty daily, since what is left for a region is what
   1–4 leave.

The order, if all are taken: 1 and 2 together with their corpus cases (a
builder outgrown and read after through a frozen copy, a join of joins), the
census kept in `bench/old-census` to measure each step, then 3's pass and
its census, then puritty's decode.

## MP9 · Gilbert's answers (2026-11-03)

All five leanings of §MP8, as asked.

- **D1051 · A builder's buffer is given back when a write outgrows it**,
  natively, on D1026's tests: the handle was `MINE`, and the buffer holds
  no pointers, is old, and starts its block. It rests on D976, as D1026's
  drop does. FFI is checked for anything that lends a builder's buffer.
  JavaScript and the BEAM do nothing.
- **D1052 · `String.join` sizes its result first** in `core`, so that each
  piece is copied once and nothing is outgrown.
- **D1053 · Accumulators the inference proves get an append that never
  adopts and frees what it outgrows**, after D1051 and D1052: an `Array`,
  `String` or `Bytes` threaded once from an empty or fresh start. The
  inference is D926's held analysis, moved to the persistent types: first
  accumulators in affine records and fold accumulators, then parameters
  threaded through a recursion. What it proves is in a report on request
  (D917), never a warning. A general free at last use is not pursued.
- **D1054 · No owned array type now.** puritty registers decoding
  scrollback rows straight into the view's screen. `Array.Owned` is
  revisited if a value must be kept and dropped that a builder cannot
  serve.
- **D1055 · Scoped regions are registered, not built.** If they come,
  OxCaml's locality is the model, on D928's second-class rule, with a
  resize as the first block. Measured again after D1051–D1054 and
  Gilbert's daily use of puritty.

**D1052's premise, looked at again.** §MP8 said `core` could size
`String.join`'s result first with no new machinery. It cannot: `Bytes`
imports `String`, so `String.join` cannot reach the `Bytes.Transient`
primitives `Bytes.flatten` sizes its result with. And no string primitive
allocates at a known size: `str_append` is the only one that grows. Moving
the `Bytes` type below `String` renames a type every program sees.
Declaring the bytes primitives at `String` types works natively and on the
BEAM, and breaks `geng-hs-bodies`, where JavaScript runs `join`'s body.
Gilbert chose a primitive, `str_join` (2026-11-03).

## MP10 · D1051 built: a builder's outgrown buffer given back

`geng_transient_copy` (`geng_prim.h`) notes whether the handle was `MINE`
before it copies. After the copy, it hands the old buffer to
`geng_tr_outgrown` (`geng.c`), which gives it back under `geng_tr_drop`'s
tests: no pointers, old, and the start of a Boehm block. A buffer `toArray`
shared, or one `fromArray` lent, belongs to a `FROZEN` handle and is never
offered. `GENG_NURSERY_STATS` reports `outgrown_buffers` and
`outgrown_bytes`. No primitive in `os` takes a builder, and no extern
anywhere does, so nothing outside Geng holds a builder's buffer.

**What it gives back** is §MP4.4's builder-growth column to the buffer:
`core-bench gitlog.txt drag 20 80 50 2000000000` gives back 12,736 buffers
and 302.6 MB, and the 100,000-row line 1,688 and 103.1 MB. The dumps'
hashes are the ones every build before gave.

**The corpus.** `accept/builder-outgrown`, six rows. A builder of `Float`s
is grown past 4,096 items, so that a 32 KB buffer is born old and outgrown,
and then more is allocated over what was given back before anything is
read. The rows: one builder; two grown in turns; a builder made from an
array, with the array read after; a builder copied and the copy grown, with
the first read after; a builder of records, whose buffers hold pointers and
are left to the collector; and a builder a fold grows. It answers the same
on every target, `geng-c-gc` among them. Its loops stay under 5,000: on
`geng-hs-nopasses` and `geng-hs-spec`, `core`'s recursive folds are not
loops, and 8,000 overflows node's stack. `core-golden` pins its Core, and
no other case's moved.

**The gates.** Fourteen of the sixteen passed together (3,416 s). The wire
report counts the new case: 316 distinct pre-pass modules and 997
post-pass ones, from 315 and 977. The other two had timing failures that D1051
does not reach, and both are fixed in the cases:

- `accept/os-write-some` on `geng-c-gc` said `writable` won its race against
  a 20 ms timer, in 5 of 9 runs alone. The program gives back no buffer
  (`outgrown_buffers 0`). A terminal a write fills is not full for long: the
  kernel moves what the write left in the terminal's buffer on to the
  program's side after the write answers, and the stress build's collections
  gave it time to make room before the race began. The case now fills until
  a write after a 50 ms pause also takes nothing, and passed 10 of 10.
- `geng_rt_rules`' "a source sent to a process on this node, which drops it,
  is freed" counted 2 sources left where it wants 1, once, under the gates'
  load. It held 3 of 3 alone. The spawned process had not run yet when the
  sources were counted; the row now waits for it to end. The BEAM gate then
held, and `os-write-some`'s edit passes `run`, `optimize`, `cache` and
`wire` again.

## MP11 · D1052 built: String.join sized first

`String.join` is one primitive, `str_join : String -> Array String ->
String`, appended to `Core.Prim.allPrims` at code 206 after D1031's
`bo_drop`, so no other code moved. `core`'s `join` is a call to it, and
JavaScript keeps its `Array.join` extern. `geng-hs-bodies`, which runs the
body, gets a helper, `_Str_join` (`Generate.CoreJS.Prim`). It reads the
array as a JS array or as D709's `_Slice` over a growable one. The first
build called `strings.join(sep)` directly, and ten accept cases failed on
`geng-hs-bodies` with `join is not a function`: an array built by
`pushLast` was a `_Slice`.

- **Natively** (`geng_prim_str_join`, `geng_prim.h`), it sums the pieces'
  lengths and the separators', allocates the result once at that size and
  copies each piece into it. An empty array is an empty string, and one piece
  is that piece, as an append of an empty string answers its other operand.
  The result knows its character count when the separator and every piece
  know theirs (D778). A result past 2³¹ − 1 bytes crashes, as `str_append`
  does.
- **An accumulator keeps room.** A first or last piece that is half the
  result or more may be an accumulator a fold is extending, as
  `join "" [ acc, piece ]` does. When its buffer has room for the rest beside
  it, the join is appends (`str_append`), which write there. When it does
  not, the copy leaves a quarter of the result as room on that piece's side.
  Sized exactly, the first build copied all of `acc` at each step, and
  `scaling`'s `library/string-build` `join-fold-pieces` did not finish at
  4,096,000 pieces natively. A second build made every such join appends.
  That was linear again, but the self-compile lost all its gain (408 ms both
  ways): a join of one large piece and a few small ones copied the large one
  into a buffer twice its size. With a quarter of room it is linear (4.02
  and 4.07 times the instructions at each fourfold step) and the gain is
  back. On the BEAM such a join is appends, since OTP leaves room when an
  append copies (3.54 and 3.79).
- **On the BEAM** (`geng_prim:str_join/2`), it is one `iolist_to_binary` over
  the flattened pieces (D610's `str_flat`), so the answer is one binary,
  under the same rule for an accumulator.
- **The tables.** `Geng.Core.Prim` and `Geng.Beam.Prim` have the name at 206.
  `wire.py`'s "one past the table" is 207. Both prim-diffs compare 28 joins
  against JavaScript's `Array.join`; the C one now reads an array of strings.
  `accept/prim-coverage` lists `str_join` as unreachable. Its table is the
  JavaScript build's, where `String.join` is its extern, and its row
  "String split join" calls the primitive on the other targets.
- **Core.** `core-golden` pins no case's Core moved except the new case's.
  `core.String` moved before the passes; after them, the modules that
  inline `String.join` moved (`String.Parser.Advanced`, `Task.Context`,
  `Url`, `Url.Parser`).

**The bootstrap.** The fork's front end, `app`, is built by the `app` before
it, and its ownership checker reads `core` through `Geng.Core.Wire`. The old
one refused the new `String.corepb` (`NoSuchPrim (206 : UInt32)`), and
`GENG_UNCHECKED_OWNERSHIP` does not help, since the checker still reads the
Core. One `app` was built against `core` without the change, with the new
table compiled in, and that one built the real `app` through
`build_front_end.sh`, whose self-check held. A primitive `core` uses
needs this step each time one is added.

**What it saves,** measured as §MP4.4 did: medians of interleaved runs, the
same compiler and two `core`s, one with `join` as the fold of appends it
was.

| workload | before | after |
|---|---|---|
| the self-compile (`bench/native-self`), 9 runs | 407 ms, 7 full collections | 381 ms, 6 |
| puritty's long line, 100 resizes, 7 runs | 83 ms, 55 | 83 ms, 49 |
| puritty's long line at 100,000 rows, 20 resizes | 46 ms, 11 | 45 ms, 11 |
| `gitlog.txt`, 20 resizes | 953 ms, 14 | 963 ms, 14 |

The self-compile writes the same C both ways. puritty's resizes moved within
their noise: the long line's 100 resizes counted 55 and 77 full collections
in two runs of the same old build, and `gitlog`'s 10 ms is 1%. They do not
use `String.join` where it costs: `joinLines`' accumulator is its own fold,
which is D1053's. The BEAM was not measured.

**The corpus.** `accept/string-join-sized`, eighteen rows: no pieces, one,
empty pieces, an empty separator, multi-byte separators and pieces, a join
inside a join, a join appended to, sliced and split again, pieces pushed
one at a time (a `_Slice` on JavaScript), folds that join onto and in front
of their accumulator (the native build's room paths, one with four-byte
pieces whose count is carried through every join), a grown string joined
twice where neither join may see the other's bytes, and 5,000 pieces with a
one-byte and a four-byte separator. Each shows the
character count, so a count carried wrong shows. It passes on all twelve
targets, stock Gren among them. Seventy-nine other accept cases already
call `String.join`.

## MP12 · D1053: the census again, and how the proof is built

### MP12.1 · What dies old after D1051 and D1052

The census of §MP2, taken again on today's builds (fork compiler 8a19223f,
`core` 1f2d1e9, puritty 01d7a35), MB. `apply.py` gained one hook:
D1051's `geng_tr_outgrown` gives a block back by hand, and the census must
take its link out first, or the next full collection reads a link to a
block handed out again. Without it, the three puritty workloads crashed.

| workload | died, §MP3 | died now | the largest that is left |
|---|---:|---:|---|
| resize | 109 | 96.5 | `joinLines`' line 63.8 (66%), `Builder.slice` rows 18.8, `Array.slice` in `splitAt` 10.5 |
| feed | 1.7–8 | 0.1 | nothing: `pageOut`'s builders are given back (62 MB dropped) |
| frames | 481 | 435 | `evict`'s worklist 122.8 (28%), the decoded rows (`unpackText`, `unpackRows`, `Pages.geng:501`) 160, `Bytes.toHexString` 57.8 |
| self | 136 | 85.3 | decoded Core and spans in small objects; `lineDirectives` 3.1 and its fold's `str_append` 3.6 |

D1052 took the self-compile's 35 MB of `String.join`. D1051 took the
builders' outgrown buffers. The accumulators of §MP4.3 are what is left
for D1053, and on the resize and the frames they are the largest rows.
§MP4.3's table still says which would fire. One more fold accumulator
shows: `Pages.geng:501`, `{ cells = Array.pushLast k.cell b.cells, … }`
over a row's cells from `[]` (19.4 MB), which D1054's decode would not make.

### MP12.2 · D1056 · The proof is a third question to D984's walk

D1053 named the inference "D926's held analysis": D913's plan of a pass of
its own, `Core.Pass.Unique`, with signatures inferred over the call graph.
That analysis has been built since, as `Core.Pass.InPlace`'s walk, for two
other questions. D984's marks ask whether an update's record is read
again. D1026's drops ask whether a builder is read again and held by nothing
else. The walk already has what §MP4.3 asked for: places through records,
mentions in evaluation order, a parameter's exclusiveness as a fixed point
over every call (`_excl`), results that are fresh (`_fresh`), what a result
may hold (`_answers`, D1037), escapes into externs, closures and function
values, joins whose parameters are exclusive when every jump hands one, and
`taken` parameters taken as exclusive (D963). A value's `_x` says that
nothing else holds it and nothing after reads it. That is the uniqueness
half of the proof.

**D1056 · D1053 is built as a third mode of `InPlace`'s walk, `appends`,
not as a pass of its own.** The pass is native, after `drop`. It changes
an append's primitive and nothing else, so no earlier pass's proof moves.
What the mode adds:

- **What it follows**: values whose type can hold an `Array`'s, a
  `String`'s or a `Bytes`' buffer (type variables, functions and `$P`
  included), where the marks follow affine records and the drops
  transients. A read of an element is a part of its container and not its
  own, as for the marks (D1036).
- **The question, at each `arr_append` or `str_append`** whose element type
  has no pointers: each operand's `_x`. When both hold, the primitive becomes
  its `_uu` form. When only the left one does, and it is a place under a
  join's parameter, what a loop carries round (a tail recursion and a fold
  both become one), it becomes `_u` (§MP12.3).
- **A `_u` result holds only its left operand's buffer.** The right one is
  copied, never adopted, so the result is exclusive when the left operand
  was. A `_uu` result, and an ordinary append's, holds both buffers, as
  `primHolds` already says, and is exclusive only if both were. That is
  what makes `[] ++ kept` safe: `kept` is not exclusive, so neither is the
  line it becomes, until a `_u` append copies it.
- **Where the accumulator starts**: `[]`, `""` and an array or string just
  built are their own (`ELit`, `EArray`). A global is not, nor an element
  read from an array, nor a parameter a caller may still hold.
- **Not the drops' `taken` parameters.** D1026's walk takes a parameter
  marked `taken` as its function's own, since the checker holds an affine
  value to one owner (D963). That says nothing of a plain field read out of
  the record before it was moved: an `Array` or a `String` read so may be
  read after (D933), and it shares the field's buffer. The first build took
  the drops' rule, and `accept/append-accumulator`'s row "an affine record's
  field read out before the record is moved" read a buffer it had given
  back. A parameter is exclusive here only when every call hands it a value
  nothing else holds, which is the walk's own fact, as for the marks.

### MP12.3 · The `_u` appends

Four primitives, `str_append_u`, `arr_append_u`, `str_append_uu` and
`arr_append_uu`, codes 207 to 210 after `str_join`, so the wire's one-past
is 211. Only the pass makes them, as only `drop` makes `tr_drop`. Natively
they and the ordinary append are one body (`geng_str_append_mode`,
`geng_arr_append_mode`), inlined with its mode a constant:

- **`_u` never adopts the right operand.** An empty left side copies the
  right one into a new buffer, and the right one's front room is never
  written: the left one goes into its own room, or both are copied.
- **`_uu` adopts as an append does**: the right one is answered when the
  left is empty, and the left is written into the right's front room when
  it fits. Both operands are the result's alone.
- **Each gives back an operand's buffer the result does not keep**: the
  left one's for `_u`, either for `_uu`, under D1051's tests: old and the
  start of a Boehm block, and for an array no pointers. A static `[]` or
  `""`, a literal's bytes and a young buffer are never freed.
- **The room is the ordinary append's**: three quarters on the shorter
  operand's side.

The first build had one form, `_u`, made wherever the left operand was
proved, with all its room behind. Its report showed it made at `" " ++ b`,
where the left operand is a literal. There an append writes `" "` into
`b`'s front room, and a `_u` copies `b`. So a fold that builds at its front
(`piece ++ acc`), or D607's `"(" ++ s ++ ")"`, would copy its whole
accumulator at each step. `_uu` is the ordinary append when both operands
are proved, and `_u` is kept to a parameter's place, where an accumulator
is. The room went back to the ordinary rule for the same reason.

A function's parameter was still too wide. `scaling` failed on
`library/core-loops` `inspect-nested`: natively 13.6 and 15.3 times the
bytes at each fourfold step, where the bound is 6. `Inspect.ctor`'s
`name ++ " " ++ String.join " " args` had become `_u`: `name` is a
parameter and the rendering after it is not proved, and a `_u` copied the
whole rendering at each level of the nest where an append writes the name
into its front room. `_u` is now kept to a join's parameter, the value a
loop carries, which every site of §MP4.3 is once `tailcall` and `foldspec`
have run.

Only pointer-free buffers are freed. An old buffer of pointers may have
remembered slots, which a free would leave pointing at a block handed out
again (D1051 kept to the same rule). Every site of §MP4.3 is pointer-free:
`Array Int64`, `Array Int` and `String`. For a pointer element type the pass
leaves the append as it is.

JavaScript and the BEAM never see the four, since the pass is native, but
`geng-hs-mono` runs native's passes on node. Their tables get the names and
each is the append it is made of, so that every table stays one table.

### MP12.4 · How it is checked

- **The corpus**: an accept case with rows that must not free: an
  accumulator started from a value the caller still reads, one whose slice
  is kept past the append that outgrows it, one appended to twice from the
  same version, a `String.split` piece appended to, and one handed to a
  closure. With them, the rows that must free: a fold from `""`, a
  recursion threading a record's field, and an affine record's field. It
  must answer the same on every target, `geng-c-gc` among them, where a
  wrong free is read after the next allocation.
- **The report** on request (D917), `GENG_APPEND_REPORT`: each append the
  walk follows, `_u` or why not, in the drops' format.
- **The census** of §MP12.1, again, after the pass. Its sites should leave
  the table, and §MP4.4's matrix should time it.

## MP13 · D1056 built: the appends pass, which does not yet reach the census sites

`Core.Pass.InPlace.runAppends`, native and last (after `drop`), and the four
primitives of §MP12.3. `GENG_APPEND_REPORT=<file>` writes each append the
walk follows, with the form it made or why it made none. It also writes the
walk's own reasons a value is not handed on as its own: each jump and call
that hands one shared, and what keeps one.

**The corpus.** `accept/append-accumulator`, twelve rows, passes on all
twelve targets. Stock Gren skips it, as it does every case that needs
builders. The rows where the pass makes a form: folds from `""` and `[]`, a
recursion threading a record's field, an affine record's field (`_uu` for
each), and a record's field grown by slices of rows read after, and a split's
pieces appended (`_u`). The rows where the pass must make none: a start the
caller reads after, an affine record's field read out before the record is
moved, a slice kept past the growth, two appends onto one version, a split's
piece as the start, and a closure. Natively the case gives back 14 buffers
(548 KB). Under `GENG_GC_STRESS` a block an append gives back is filled
with `0xA5` first (`geng_u_outgrown`), so a wrong free reads the pattern
whether or not the allocator hands the block out again. The row for `taken`
was checked to fail that way on a build with the drops' rule put back, and to
pass without it.

Found on the way, each fixed before the gates ran on it:

- A left operand that is a block of its own, not a view, is the block given
  back, and the first build read its size and flag after the free to make
  the result's view. Boehm's free list writes its link into that word, and
  `geng-c-gc` crashed. The view now takes them from the new buffer.
- The `taken` rule and the two forms, §MP12.2 and §MP12.3.
- `_u` at a function's parameter, §MP12.3 (`scaling`'s `inspect-nested`).

**The gates.** Sixteen pass (3,599 s). The wire report counts 318 distinct
pre-pass modules and 1,004 post-pass ones. `core-golden` moved 222 items: in
every pinned module the only change is an append made one of the forms,
2,040 `str_append_uu`, 66 `arr_append_uu` and 2 `str_append_u`, with no
other line different. `accept/prim-coverage` lists the four as unreachable,
since its table is the JavaScript build's.

**What it gives back on the workloads: nothing.** With and without the pass,
interleaved, medians of five:

| workload | ms without | ms with | full GCs | given back |
|---|---:|---:|---:|---:|
| `long-10000`, 20 resizes | 22 | 21 | 18, 18 | 0 MB |
| `gitlog.txt`, 20 resizes | 942 | 961 | 14, 14 | 0 MB |
| frames, 399 views | 1,082 | 1,078 | 25, 25 | 0 MB |
| the self-compile | 380 | 385 | 6, 6 | 0 MB |

The times are within their noise. None of §MP4.3's sites gets a form, and
the report says why. **The walk's exclusiveness is a root's, not a
place's**: a parameter, a join's parameter or a let is its own or not as a
whole. One shared field makes every field of the record shared:

- **`joinLines`**: `reflowCols` starts it with `line = prefix.cells`, which
  its caller still holds, so `j` is not its own at that call and so not at
  any. Refusing the first line is right, since freeing `prefix.cells`'
  buffer would be wrong. After the first line `line` is reset to `[]` and
  is the loop's alone, but one fact per parameter cannot say "after the
  first line".
- **`lineDirectives`**: the fold's record holds `want`, a slice of the text,
  so `acc` is not its own, and `acc.out` is not either.
- **`evict`**: `Work` comes down `collect` and `collectRow`'s joins beside
  values that are shared, and its parameter is not its own.

§MP4.3 read each site as a place threaded once, which is what the walk
would need, field by field. The experiment of §MP4.4 stood in for that
proof with a side set, and the pass is the first time it was asked of the
walk.

**What it costs to compile.** The walk runs over the whole program a third
time. The native self-compile driver's build went from 3.31 to 4.76 s (+1.45
s, 44%) and puritty's core-bench about 0.6 s of 8.4 s. Half of the
backend's samples in that build are GHC's own collector on every core.
Gilbert, 2026-11-03: compile time matters less than the program's, and
the Haskell compiler is to be replaced by one in Geng. So these numbers are
recorded, and nothing is done about them.

## MP14 · D1057: exclusiveness by place

§MP13 ended on the walk's exclusiveness being a root's: one shared field made
the whole record shared, and the accumulator in it with it. Gilbert,
2026-11-03: build exclusiveness by place in the walk.

**D1057 · The appends' walk asks which parts of a value are its own.** The
marks and the drops keep asking it of the whole value, so their facts, their
reports and their results do not move. What changed, in
`Core.Pass.InPlace`:

- **A root's exclusiveness is a set of paths** (`Excl`): `[[]]` is the whole
  value, `[]` none of it, `[[.work]]` the object at `.work` and everything
  under it. So is each parameter's fact (`_excl`), each join parameter's,
  and what a jump or a call hands. Two sets meet by keeping what is under a
  path of both.
- **A value carries its own parts** (`Part`): a path, and the places that may
  hold the object there. A record's or a constructor's part is a field whose
  value shares nothing with the other fields; an update's are the fields it
  keeps and those it writes; a case's and a join's are what every arm has; a
  read of a place under a root whose parts are known has the parts under it.
  A part read by none of its places after it is handed on as its own, as
  `_x` says of a whole value. A value its own whole keeps its finer parts
  too, for when something read after holds one field and not another:
  `scan 0 { seen = seen, work = [] }` with `seen` read after is not its own
  whole, and its `work` is.
- **A call's result has parts** (`_freshParts`): those its function's walk
  gives when each parameter's own parts are what the facts say. Every call
  hands at least that much, since the facts are the meet of every call, so
  the parts are the result's at each. A fixed point over the program, from
  the whole, as `_fresh` is.
- **Three things that named a root whole now spare its own parts.** A taint
  (`Taint`): a value handed on while it is not its alone made every place it
  holds shared, and so a loop that hands its parameter round tainted the
  parameter's `.work` with it. Its parts read by nothing after are not made
  shared, since nothing can see them so. A link (`CoLink`): a let was linked
  whole to everything its value may share, and a fold whose record holds
  `want`, a slice of a line of the array, had its `.out` linked to the array.
  Its parts get links of their own and the root's links spare them, and a
  link back from a place only the rest may share spares them too. A mention
  made from such a link does not read the parts (`_except`, which was the
  fields an update replaces and is now paths).
- **A part is at most three steps deep** (`maxPartDepth`). The first build
  did not finish compiling the corpus case: a loop that nests its parameter
  in what it hands round made the parameter's own part `[a]`, then `[a, a]`,
  each round of the fixed point one step deeper, a descent with no bottom.
  Three is puritty's deepest (`frameOn`'s `.shadow.bytes`). A part not
  named is not its own, which is always right.

**The corpus.** `accept/append-by-field`, five rows, passes on all twelve
targets, stock Gren among them (it spells `modBy` locally, as
`dict-transient` does). Each row has its own copy of the loops, since a
function's facts are every caller's: the negative rows would otherwise meet
the positive one down to nothing. The pass makes `arr_append_uu` in the
worklist's loop (puritty's `collect` and `collectRow`, a worklist beside an
array the caller reads after) and `str_append_u` in the fold (the C backend's
`lineDirectives`, a string beside a piece of the text); it makes none where
the worklist starts from an array the caller reads after, where an update
copies a record whose worklist is read after, or where the worklist is the
caller's on one branch. With the check that a part is read by nothing after
taken out, the pass made `arr_append_uu` in two of the negative rows, and
`geng-c-gc` read the caller's array back as empty (`0 7` where node answers
`12000 902745`); the rows' shared arrays are past 32 KB so that they are
born old, since a young buffer is never given back and a wrong form on one
shows nothing. `core-golden` moved nothing it pinned: the only change is the
new case's goldens.

**The gates.** Sixteen pass (3,752 s). Nothing a gate pins moved but the
new case's: `core-golden` and `cache` check 223 and 222 items, `run` 4,068
case-runs.

**What it gives back.** Without the pass, with D1056's, and with this one,
interleaved, medians of five:

| workload | ms: none, D1056, D1057 | given back, D1057 | heap MB: none, D1057 |
|---|---|---:|---|
| `long-10000`, 20 resizes | 21, 23, 22 | 0 MB | 29.2, 37.6 |
| `gitlog.txt`, 20 resizes | 939, 952, 959 | 0 MB | 84.7, 84.7 |
| frames, 399 views | 1,081, 1,067, 1,071 | 0.3 MB | 317.4, 317.4 |
| the self-compile | 377, 378, 379 | 24.5 MB | 219.2, 163.4 |

- **The self-compile gives back 24.5 MB** and its heap is 56 MB smaller,
  in the same time and six full collections: `lineDirectives`' four
  `acc.out ++ …` are `str_append_u` now.
- **The frames give back 0.3 MB**, from `collectRow`'s worklist, which is
  short and mostly young: a young buffer is never given back. `evict`'s, the frames' 122.8 MB of §MP12.1, is still out of
  reach, and not for exclusiveness: `spreadWork` hands `pullDir` and
  `evictDir` to `Array.foldl` as partial applications, a function used as a
  value has callers the walk does not know, and a parameter whose callers it
  does not know is not its own. `forgetWord` calls `evict` by name, but the
  facts are every caller's.
- **The resizes give back nothing**: `joinLines`' first line is the
  caller's, as §MP13 found, and one fact for a loop's parameter cannot say
  "after the first line". The long resize's full collections and heap move
  between two states from run to run in every build, 15 and 37.6 MB or 20
  and 29.2 MB, with the same bytes allocated: Boehm's heap growth, not the
  pass.

**What it costs to compile.** The native self-compile driver's build is
5.40 s with the pass and 3.53 s without, medians of three: 1.87 s, where
D1056's was 1.45 s. Recorded only, as §MP13's was.

**What is left of D1053's sites**, each its own question:

1. **`evict`'s worklist**: a fold over a known partial application. The
   compiler's side would be `foldspec` making `Array.foldl (pullDir rows
   cols ink j)` a loop that calls `pullDir` by name, so that it is no longer
   a function value; puritty's side would be writing the two folds over
   `dirs` as loops. Leaning: the compiler's, since a fold over a partial
   application is common and the walk loses every fact through one.
2. **`joinLines`' line**: a loop whose first round is handed a value the
   caller holds and whose later rounds are not. Peeling the first round would
   give it a fact of its own. Leaning: register it, and take it up only if
   the census still puts it first once (1) is built.

## MP15 · D1058: a fold over a partial application

§MP14 left `evict`'s worklist, the frames' 122.8 MB, out of reach because
`spreadWork` hands `pullDir` and `evictDir` to `Array.foldl` as partial
applications. Gilbert, 2026-11-04, took both of §MP14's leanings: the
compiler's side for `evict`, and `joinLines` registered.

**D1058 · `foldspec` copies a fold for a partial application of a global, and
a call's own result parts are held by what holds the arguments' own parts.**
Two changes, and the second was found by the first:

- **`Core.Pass.FoldSpec`.** A fold's function argument that is a partial
  application of a global, `pullDir rows cols ink j`, is written as the
  lambda that applies it, `\d w -> pullDir rows cols ink j d w`, and copied
  as a lambda is: what it names becomes the copy's first parameters, and the
  copy calls `pullDir` by name. An argument that is not a value is bound by
  a `let` before the call, as the partial application evaluated it once and
  before the fold's other arguments. The census line says `partial`. Before,
  such an argument was `call`, and the fold was left to call through a
  pointer.
- **`Core.Pass.InPlace`.** With the folds copied, `evict`'s callers were all
  known, and its worklist was still not its own: `frameOn` hands
  `spreadWork` the result of `collect`, whose `.work` the facts say is its
  own, but the call's result parts were held by everything that holds any
  argument the result may hold, `s` among them, and `s` is read after. A
  part the function's walk calls its own holds only what the call made or
  what the arguments' own parts held, since the facts are the meet of every
  call's: an argument's part the facts call its own is this call's own too.
  So the result's parts are now held by what holds the arguments' own
  parts: an argument's whole place when it is its own, its own parts'
  places when it is not.

The second change moved facts elsewhere in puritty: `Main.feedAll` and
`framed` now have their record's `.shadow` buffers as their own, and some of
`Json.Decode`'s functions their results. None of those is an append the
census names, and none changed an answer (below).

**The corpus.** `accept/append-fold-partial`: five rows, each its own copy of
the functions, since a function's facts are every caller's. Three are given
back and `geng-c`'s report says `arr_append_uu` for each: a fold over a
partial application, one whose argument is a call, and a fold inside a fold,
as `spreadWork`'s. Two must stay: a worklist started from an array the
caller reads after, and a partial application a `let` names and two folds use
(a `let`-bound partial application is not a lambda, and is left alone). With
the walk's read-after check taken out, `geng-c-gc` answers the fourth row's
array the caller read after as `5200 -260930` where it is `12000 902745`: the
case catches a wrong free of the shape it guards.

**The gates.** Sixteen pass (3,762 s). Nothing a gate pins moved but the
new case's: `core-golden` checks 224 items, `cache` 223, `run` 4,080
case-runs with the 58 divergences it had.

**What it gives back.** Without the pass, with D1057's, and with this one,
interleaved, medians of five:

| workload | ms: none, D1057, D1058 | full GCs: none, D1058 | given back, D1058 | heap MB: none, D1058 |
|---|---|---|---:|---|
| `long-10000`, 20 resizes | 22, 21, 22 | 18, 18 | 0 MB | 29.2, 29.2 |
| `gitlog.txt`, 20 resizes | 934, 961, 954 | 14, 14 | 0 MB | 84.7, 84.7 |
| frames, 399 views | 1,077, 1,075, 1,056 | 25, 18 | 123.2 MB | 317.4, 317.4 |
| the self-compile | 381, 375, 376 | 6, 6 | 24.5 MB | 219.2, 163.4 |

- **The frames give back 123.2 MB**, the census's 122.8 for `evict` and
  `collectRow`'s 0.3: seven fewer full collections, and 2% of the time. The
  heap's peak is the decoded rows' and does not move.
- The frames' display lists and the self-compile's C, each build's driver
  on one stage, are byte for byte the unoptimised build's. *Corrected by
  §MP16:* this said "under `GENG_GC_STRESS` too", but the variable was set
  when the programs ran, and stress is a build's (`-DGENG_GC_STRESS=1000`
  in `GENG_CFLAGS`), so those runs were plain ones. §MP16 built the frames
  with stress and they are byte for byte the same; `geng-c-gc`'s runs of the
  corpus case were stress builds throughout.
- The resizes give back nothing, as before: `joinLines`.

**`joinLines`, D1059.** Registered in `open-items.md`. §MP14's condition
was to take it up if the census still put it first once `evict` was
reached: the resizes give back nothing with D1058, as with D1057, so it is
still the resize's largest site, and it is next.

**What it costs to compile.** The native self-compile driver's build is
5.35 s with the appends pass and 3.55 s without, medians of three, where
D1057's was 5.40 s and 3.53 s: the copies D1058 adds cost nothing measurable
there.


## MP16 · D1059: a loop's accumulator copied where it is called

D1059 was registered in §MP15: `joinLines`' first round is handed a line the
caller holds and its later rounds are not, and one fact for a loop's
parameter must hold of every round. Gilbert, 2026-11-04: build it, peeling
the first round in the walk.

**What the peel would not have done.** A peeled first round appends to the
caller's line with a plain append, and a plain append whose left operand's
buffer has room at its end writes into that buffer and answers a view of
it (`geng_arr_append_mode`'s first branch): the line after the first round
may still be the caller's buffer, so the rounds after could not take it as
their own either, and the walk rightly would not. Whatever happens at the
entry, the first round's line has to be in a buffer of its own. Gilbert
chose, from the two shapes that do that, **a copy and no peel**: no loop
body written twice, one copy of the line per call.

**D1059 · A loop's accumulator its callers hand it shared is copied where
they call it, when that puts an append in place; and the appends' walk's
taints no longer hold across a jump into the join that binds their place
again, before where they were raised, or in another arm of their case.**

- **Two primitives**, codes 211 and 212: `str_fresh` and `arr_fresh`, the
  value in a buffer of its own with room after it (twice its length, as an
  append's), an empty value answered as it is, since it has no buffer to
  give back. Only the appends pass makes one, natively; the BEAM and
  JavaScript answer the value. The wire's one-past is 213; `prim-coverage`
  lists both as unreachable from source, as it lists D1056's four.
- **The copy.** After the facts settle, a function whose loop, at its top,
  is entered with one of its parameters and appends to a path under it
  (`joinLines`' `j.line ++ …`) is a candidate. It is tried with the
  parameter taken as its own at the path, and kept when the walk with the
  program's facts then makes more appends in place. Every call of the
  function then hands it the part copied (`{ … | line = arr_fresh … }`,
  through the `let`s that name a record literal's fields first; a record
  named, an update), and the facts are worked out again over the program
  with the copies in it, so the rewrite rests on the same fixed point as
  everything else. The copy is the identity as a value: a kept one changes
  no answer. The report says `copied where it is called: argument 4.line,
  appends in place 0 -> 1`, or why not.
- **Only where a copy is one per call.** The first build copied at the
  loop's entry, inside the function, and the scaling gate timed out on
  `library/json`'s `encode-array` at 256,000: `Json.Value.escapeRun` is
  entered once per string from the encoder's loop, with the output so far,
  and the copy made encoding quadratic where a plain append writes into the
  output's room. A function is copied for only when every caller is known,
  none is the function itself, and no call is in a loop: a join that can
  reach itself, or a lambda. `escapeRun`, `String.repeatHelp` and
  puritty's `collectRow` are refused for that; `encode-array` is linear
  again (0.09 s at 256,000).
- **A jump's taints.** What a jump hands on, where it is not the join
  parameter's own, taints the places it holds, and a taint held through the
  whole definition: `joinLines` stores its line in `lines` when the line
  ends, which tainted `j.line` and the let `line` for every round. A jump is
  the last thing its round does, and the join it enters binds every root in
  it again; what the new round owns of what the jump hands it is the jump's
  arguments' own parts, which leave out a part another part holds (the
  update's own check). So a jump's taints leave out the roots the join
  binds.
- **A taint's arm and place.** A taint raised inside a round still held in
  the other arm of the case it was raised in, and before it: `lines =
  Array.pushLast line j.lines` in the arm that ends a line made `line`
  shared where `marked` was built, before the case, and so in the arm that
  carries the line on. For a root its scope binds anew (a join's body, a
  lambda's, the function's lets; not a parameter of the function, not a
  root bound before the scope), a taint now holds in no other arm of a case
  it was raised in, since running another arm runs the case again and
  binds the root again, and only after where it was raised, which the walk's
  root numbering orders: a scope's roots are numbered as it runs them, a
  let's value before its body, a call's arguments in turn, a case's
  scrutinee before its arms. A case reserves a root number, which names it
  uniquely in the walk. A closure's taints hold everywhere, as before.
- **One taint per place.** Tagged so, a place handed on at many points was
  as many taints, each looked at by every read, and the scaling gate's
  `source/custom-type` and `source/derive` timed out building at 16,000.
  The taints of one place, spared parts and scope are one: the arms they
  have in common and the first place one was raised, which holds wherever
  any of them did. Both probes build at 16,000 in 18 and 20 s.
- **A case's arms by key.** The arms a taint was raised in are a map from
  each case, by its reserved number, to the arm, and not a path from the
  outermost case: a place is in one arm of each case around it, so two
  paths part at the one case both are in with different arms, if any, and
  share no case after it. The path grew a case at a time at the cost of
  the nesting's depth; the map is a logarithm.

All of it is the appends' only: the marks and the drops tag no taint and
make no copy, and their facts do not move.

**Where the copies land.** In puritty's resize, `joinLines` (`argument
4.line, appends in place 0 -> 1`) and `Json.Value.scan`'s callers (5 → 12),
whose loop is entered once per string read; the taints alone put
`encodeLoop`'s string appends in place. In the corpus, `append-accumulator`
and `array-transient` copy at calls whose loop starts from what the caller
reads after, and append in place on the copy, and `json-kernel-edges` gains
two string appends in place from the taints: with the dependencies' Core,
the goldens `core-golden` moved, each the same answer on every target.

**The corpus.** `accept/append-loop-entry`, five rows. Two given back:
`joinLines`' shape over numbers and over a string, each begun from the
caller's start, which the caller reads after, a line stored and begun anew
when it ends. Three must stay: a line stored and carried on, a line stored
and appended to in the same round, and a line stored and appended to within
one arm. The caller's start is past 32 KB and in a buffer: with 5,000
numbers, `Int` being 32 bits, it was born young, and a mutation that took
the copy out showed nothing. Three mutations, each on `geng-c-gc`:

- every append under a join's parameter put in place whatever the walk
  proved: the three must-stay rows answer wrongly;
- the copy taken out (`arr_fresh` answering its argument): the first row's
  start read after is `0 7` where it is `12000 902745`;
- every taint dropped in the appends' walk: nothing in the six append cases
  moves. Their must-stay rows are held by liveness and by the update's own
  check that a field another field holds is not its own, not by taints; the
  taint changes rest on the argument above and on the gates.

**Checked beside the gates.** puritty's replay corpus, 325 screens, 106 of
them through resizes, passes on `core-dump` built with D1059, plain and
built with `-DGENG_GC_STRESS=1000`. The frames' display lists, plain (399
views) and built with stress (50), and the self-compile's C are byte for
byte the unoptimised build's; the resizes' row counts are the same.

**What it gives back.** Without the pass, with D1058's, and with this one,
interleaved, medians of five:

| workload | ms: none, D1058, D1059 | full GCs: none, D1059 | given back, D1059 | heap MB: none, D1059 |
|---|---|---|---:|---|
| `long-10000`, 20 resizes | 21, 20, 18 | 20, 8 | 35.9 MB | 29.2, 46.0 |
| `gitlog.txt`, 20 resizes | 935, 956, 960 | 14, 14 | 0 MB | 84.7, 84.7 |
| frames, 399 views | 1,072, 1,060, 1,069 | 25, 18 | 123.2 MB | 317.4, 317.4 |
| the self-compile | 379, 383, 381 | 6, 6 | 24.5 MB | 188.7, 163.4 |

- **The long resize gives back 35.9 MB**, less than half the full
  collections and 2 to 3 ms of 21. **Its heap is larger**: over eight runs
  each, 37.6 MB in seven and 46.0 in one with D1059, where without the pass
  it is 29.2 in six and 37.6 in two (§MP14's two states). Fewer
  collections, a heap a state higher: Boehm's growth, by every sign, and
  not looked into further.
- **`gitlog.txt`'s resizes give back nothing**, though its longest line is
  24,783 cells. Not looked into: whether its lines reach `joinLines`'
  append past 32 KB is the first question.
- The frames and the self-compile are as D1058 left them.

**What it costs to compile.** The native self-compile driver's build is
7.95 s with the appends pass and 3.62 s without, medians of three, where
D1058's was 5.35 s: the pass is 4.3 s, from 1.7. The trials walk a
function once per candidate and the facts are worked out a second time when
a copy is kept. Recorded only (compile time matters less, Gilbert
2026-11-03).

**The scaling gate, and the search made one walk.** The first run of the
gates failed `scaling` on three compile probes, `source/if-chain` and
`source/let`'s two shapes: the Haskell binary's bytes in a native build
grew 6.97 and 10.48 times over the 4× steps from 1,000 to 16,000, past the
bound of 6. None of the three has an append. Measured with each part turned
off in turn: the taints' filter and the case arms moved nothing; without the
search for copies the build was D1058's (10.4 GB at 16,000, from 35.0);
without the second analysis it was still quadratic, and without
`callSites` it was not. The probe's chain, inlined into the fold that calls
it, is a decision tree whose joins nest, a join's binding holding the rest
of the chain, and `callSites` looked again at each join for the jumps under
each binding, and, once that was one walk, gathered the calls under each
binding again at each. It is now one walk that threads the calls through
and is lazy in whether a binding is in a loop, which needs the jumps of its
group, its own among them, and which they do not depend on.
`entryCandidates`, which looked for appends under each join again at each
join around it, is one walk too. The report's copied and refused functions
are the same. In the gates' run after it, the three grow 4.12 and 4.09,
4.18 and 4.13, and 4.18 and 4.13 times; the self-compile driver's build is
8.33 s, the same as before within its noise.

**What is left.** Of D1053's census sites, none: `evict` (D1058),
`lineDirectives` (D1057) and `joinLines` (this) are given back. Open:
`gitlog`'s resizes, and the long resize's larger heap. *Both answered in
§MP17: `gitlog`'s long lines are in the packed scrollback, where D1051's
builders give back instead; the heap is Boehm putting a collection off for
each free.*

## MP17 · What §MP16 left: `gitlog`'s resizes and the long resize's heap

Both looked into on 2026-11-04, on `core-bench` built with D1059 and a copy of
its runtime counting why each buffer the appends outgrew was or was not given
back (young, not a Boehm block's start, an array of pointers), and with
Boehm's own log (`GC_PRINT_STATS`). No code changed.

**`gitlog.txt` has nothing for the appends to give back.** Its 20 resizes
outgrow 2,412,375 buffers through `_u` appends, and every one but 25 is still
young, the nursery's; the 25 old ones are 5,040 bytes, none past 32 KB. Its
542,103 lines are short: 461,293 fit in 80 columns, and 2 are past 8,000
characters (24,783 and 19,850, lines 63,272 and 63,274). Those two alone, or
with 1,000 short lines after them, give back 12.8 MB in 140 buffers over 20
resizes; with 5,000, 20,000 or 100,000 after them, nothing (320 bytes at
100,000). By then they are deep in the scrollback, which is held in packed
pages and which a resize cuts again on its bytes (puritty `Vt/Recut.geng`,
§VC23), writing through `Array.Builder`s and not appending to a line; D1051
gives back those builders' outgrown buffers, 12,350 of them, 302.2 MB, over
the same 20 resizes. `joinLines` runs only on the ring's rows, which in
`gitlog` are short. So the 0 MB is what the input is, not a proof missed;
an input whose long lines are in the ring, as `long-10000`'s one line is,
gives back.

**The long resize's larger heap is Boehm's accounting of a free.** With and
without the pass, what is in use after each collection is the same, 10 to
16 MB. What moves is when Boehm collects: without the pass every 8 to 23 MB
allocated, 21 collections; with it, 8, the last two after 49.8 and 70.5 MB.
Boehm decides on a collection from the bytes allocated since the last one
less those freed explicitly (`GC_adj_bytes_allocd`, `alloc.c`: "Don't count
what was explicitly freed"), so each buffer given back puts the next
collection off. Meanwhile each new buffer of a doubling accumulator is twice
the one it outgrew, so it fits none of the blocks freed before it, and with
no collection due Boehm grows the heap: from 28,520 KiB after 9.7 MB
allocated, to 36,712 KiB, a step past where the run without the pass stops.
Fewer collections and a larger heap are one effect. Left as it is; should
it matter (`G7`, or a memory bound), what moves it is Boehm's side: counting
a give-back toward the next collection, or the heap's growth policy
(`GC_set_free_space_divisor`), each to be measured, none tried here.

## MP18 · D1072: regions become escape analysis, with nothing written (2026-11-04)

Shown a sketch of §MP6's regions in OxCaml's style, a `region` block and an
`exclave` result, with an error when a local value escapes, Gilbert: he does
not like how visible it is, and prefers Go's escape analysis, automatic and
invisible.

**D1072 · If regions come (D1055), they are an escape analysis, not syntax.**
Go's model in place of OxCaml's: the compiler proves a value does not outlive
the call that makes it and allocates it there; where it cannot prove it, the
value is allocated as it is now. Nothing is written in a program, and nothing
is refused or warned about.

- **The facts are the ownership checker's.** D929 and D930 infer, for every
  function, which parameters escape and which results are borrows: the
  interprocedural summary an escape analysis needs.
- **An arena per call, not the machine stack.** Go puts a non-escaping value
  on the stack when its size is known and small; a resize's 57 MB (§MP6) is
  neither. A value proven not to escape goes to an arena of its call, freed
  at its return, which the collectors scan as roots, as they scan a chunk in
  use (D590).
- **Sound or not at all.** A value goes to an arena only where the proof
  holds, since a wrong one is a read after free; the fallback is the nursery
  (correctness first).
- **A report on request** (D917's kind, `GENG_ESCAPE_REPORT`), as Go's
  `-gcflags=-m`: what went to an arena, and for what did not, what made it
  escape. No compiler warning (D719).
- **What invisibility costs:** a change that makes a value escape moves it
  back to the heap with nothing to say so, as in Go; the report, the census
  (§MP2) and the scaling gate are what show it.

D1055's condition stands: measured again after D1051–D1054 and Gilbert's
daily use of puritty, with a resize as the first block. What it would free
depends on what escapes: rows `screenOf` keeps from the layout are part of
the result and stay on the heap.


## MP19 · Survey: an empty left in an `_u` append, and which buffers are given back (2026-11-08)

puritty's `perf.py` found the appends pass making short lines' reflow 35%
dearer (puritty `vt-core.md` §VC47): `Resize.joinLines` starts each line
from `[]`, and an `_u` append onto an empty left copies the right into a
new buffer twice its length, where the plain append answers the right. §VC47
measured four ways out and leaned to D, an exact buffer on an empty left,
with B, the whole answer, to be surveyed first, since B changes what the
runtime frees. Gilbert asked for B to be measured. Nothing is changed by
this section; B is `bench/appends-b/runtime.patch`.

### MP19.1 · Why an `_u` append copies an empty left today

D1056's `_u` form is for a left operand the pass proved nothing else holds
or reads after, and a right one it did not. `geng_arr_append_mode` and
`geng_str_append_mode` give back the left operand's buffer when the result
outgrows it (`geng_u_outgrown`), and the right one's in `_uu`. So an `_u`
append must never make the right operand the result: the accumulator would
then hold a buffer someone else holds, and a later append that outgrew it
would free it under them. That is why, in `_u` mode, an empty left is
copied and the right's front room is not written. The rule is right; its
cost on an accumulator that starts empty each round is §VC47's.

### MP19.2 · B: the mark says whose a buffer is

The give-back's question is "is this buffer the accumulator's", and today
it answers it with the pass's proof about the operand, which an empty left
cannot carry over to the right. B answers it on the buffer:

1. **A buffer an `_u` or `_uu` append makes is marked as an accumulator's**:
   an array buffer's form is `GENG_ARRAY_BUFFER_OWN` (3) where the plain
   append's is `GENG_ARRAY_BUFFER` (2); a string buffer's `pad` word, unused
   and zero in every other buffer the runtime makes, is 1.
2. **Only a marked buffer is given back.** Today any block of a proven
   left operand may be, a plain buffer or an exact array among them.
3. **An `_u` append onto an empty left answers the right, unless the
   right's buffer is marked.** A marked right may be another accumulator's,
   which the pass did not prove this one's, so it is copied as today.

Why nothing is freed that should not be: a marked buffer is made only by an
accumulator's append and is that accumulator's value; it reaches another
`_u` append's left only where the pass proved that operand unshared, as
today. Rule 3 hands an accumulator the right operand only when its buffer
is unmarked, and an unmarked buffer is never given back, so the
accumulator holding a shared right frees nothing. Writing into it in place
is D607's rule for every append: past the buffer's written end only, which
no other view reads. `_uu` answers the right as today, a right the pass
proved. So B frees a subset of what today's rule frees, and never the right
operand rule 3 adopts.

What the mark costs: a fourth array form, so the five places in
`geng.c` and `geng_prim.h` that test for a buffer test `GENG_IS_BUFFER` (form
2 or 3); a string buffer has its spare word. The collector copies a buffer
with its header and `pad`, so the mark survives a minor collection. Only
the native runtime gives back, so the BEAM and JavaScript are untouched.

### MP19.3 · What B measures

Built from the kept C of puritty's `core-bench` (`--debug-info`), counted as
`perf.py` counts, against today's runtime:

| case | today | B | |
|---|---:|---:|---:|
| throughput, 13 inputs | | | within 0.13% each |
| `short-10000`, 20 resizes | 470.5 M | 345.7 M | −26.5% |
| `short-100000` | 1,476.4 M | 1,383.5 M | −6.3% |
| `short-100000`, no limit | 1,920.3 M | 1,809.2 M | −5.8% |
| `long-10000` | 261.7 M | 265.1 M | +1.3% |
| `long-100000` | 301.1 M | 290.4 M | −3.6% |
| `long-100000`, no limit | 706.1 M | 709.2 M | +0.4% |
| `gitlog`, both limits | | | −0.06%, −0.01% |

`short-10000` is at its record (348.9 M) and `short-100000` under it
(1,401.2 M); `long-10000` keeps all but 3.4 M of what the pass gained.

**What is given back** (`GENG_NURSERY_STATS`): the same on puritty, 122
buffers and 35.9 MB on `long-10000` and on `long-100000`, nothing on
`short-10000` either way, whose full collections go from 7 to 3. **The
self-compile** (`bench/native-self`), the workload §MP14 found giving back
24.5 MB, gives back 11 buffers in both, 24.7 MB today and 34.1 MB with B,
writes the same C byte for byte, and counts 7,229.8 M instructions today
and 7,227.0 M with B.

**What holds it.** With the patch applied, embedded and the fork built,
the corpus on `geng-c` and on `geng-c-gc` (`GENG_GC_STRESS`, under which a
given-back block is filled with `0xA5` first, so a free that should not
have been made is read) passes: 732 case-runs, 644 pass, the two
divergences `let-generalized-log`'s recorded one, `accept/append-accumulator`'s
twelve rows among them. The `native` gate passes, 12 programs. The other
gates were not run with B.

Not measured: the frame loop, which §MP14 found giving back 0.3 MB from
`collectRow`'s worklist.

### MP19.4 · Leaning: B, instead of D

| option | `short-10000` | `long-10000` | what is freed |
|---|---:|---:|---|
| A. as built | 470.5 | 261.7 | as today |
| C. `joinLines` makes no form | 346.5 | 285.2 | as today |
| D. an exact buffer on an empty left | 416.9 | 260.8 | as today |
| **B. the mark** | **345.7** | **265.1** | **a subset of today's** |

B is the whole answer on short lines, costs long ones 1.3%, gives back as
much or more where it was measured, and frees nothing today's rule would
not. D is one line but recovers half. If B is taken, it would be a
decision amending D1056's give-back rule, built with this survey's patch,
held by the eighteen gates and puritty's `perf.py` re-recorded.

### Dnene19 · Only a buffer an accumulator's append made is given back, and an `_u` append onto an empty left answers the right

Gilbert, 2026-11-08, after §MP19: "B." It amends D1056's give-back rule.
A buffer an `_u` or `_uu` append makes is marked as an accumulator's; only a
marked buffer is given back; and an `_u` append onto an empty left answers
the right operand as the ordinary append does, unless the right's buffer is
marked, which is copied as before.

## MP20 · Dnene19 built (2026-11-08)

`bench/appends-b/runtime.patch` applied as §MP19 measured it, with its
comments made the runtime's: `GENG_ARRAY_BUFFER_OWN` and `GENG_IS_BUFFER` in
`geng.h`, the string buffer's `pad` documented as the mark, and the comment
over the append modes saying what `_u` now answers. `Geng.C.Runtime` is
embedded again (`native.py --embed`).

**puritty.** `core-bench` built with it counts what §MP19 counted, every
case: `short-10000` 345.7 M, `short-100000` 1,383.5 M, `long-10000`
265.1 M, `long-100000` 290.4 M, the throughput inputs as before, all within
the record, which is written again (puritty `vt-core.md` §VC47). Replay 325 of
325, its unit tests 68, esctest2 392 passing as before, the key, mouse,
paste and charset gates agreeing with libghostty-vt and WHATWG, and every
program builds.

**The gates.** The eighteen a non-syntax change needs pass with nothing
re-recorded: no emitted Core changes, since the change is in the C runtime
alone, and `native`, `embed` (`GENG_GC_STRESS` among its runs), `suites`'
native rows, `run`, `optimize` and `scaling` hold their counts and outputs
as before it.

## MP21 · Dnene169: a constructor built again from its own record, written in its cell (2026-12-17)

**What was found.** `Bytes.Builder.pushLast` made a 24-byte `Builder` cell
for every byte natively, though its builder is `taken` (`open-items.md`,
measured in puritty: `pixelgui.md` PX5 there). `bench/bytes-builder/`
inflates a 1.8 MB frame with puritty's `Vt.Inflate`, a `pushLast` a byte;
100 frames took 17.14 G instructions and 2.54 G cycles, `pushLast` 46% of
the samples. Two causes, each a fix:

1. **The cell.** `Builder` is a constructor of one record,
   `Builder { buffer, count }`, which the C backend lays out flat: one
   cell, its payloads the record's fields. `pushLast` matched `Builder b`
   and built `Builder { buffer = …, count = … }`, a new record and so a new
   cell. Written as an update, `Builder { b | buffer = …, count = … }`,
   `InPlace` marks it in place already: `b` is a place inside the
   parameter, which every caller hands over (`exclusive [True, True]` in
   `GENG_INPLACE_REPORT`). But the C backend lowered an update of a flat
   constructor's record as a new record of its payloads (D522), whatever
   its mark, and the constructor around it as a new cell.
2. **The call.** `pushLast`, with its growing path, was too large for
   clang to inline at `Vt.Inflate`'s three call sites, so every byte paid a
   call and a prologue that saves six registers, for the write barrier's
   call it never makes.

**Dnene169 · A flat constructor built from an `InPlace` update of the
record a value of the same constructor holds is written into that value's
cell, natively.** `Geng.C.Low.Lower.reuse`: `C { b | f = x }`, where `b`
reads every payload of one local of constructor `C`, unmasked and in order,
lowers to an `XUpdate` with `cell = Just C`, which `Print` writes into the
cell as it writes a record in place, field `i` of the layout at payload
`i`, a pointer through the barrier and one the field holds already not
written (D993). It rests on `InPlace`'s proof and adds none: the update is
marked only where nothing reads the record again, nor a value that holds
it, and the value matched holds it. The constructor must be the one
matched, so the tag stands; another constructor of the same record type is
built anew. JavaScript writes the record in place already, and the BEAM
copies, so neither changes.

In `core`, `pushLast` is the update, small, with the growing apart in
`pushLastGrown`, and `@inline` (D545), so that a caller's loop holds it.
Inlined, `InPlace` still proves the update inside `Vt.Inflate.codes`, where
the builder is `st.out`: no `Builder` is made a byte, only when the buffer
grows.

| `bench/bytes-builder`, 100 frames | instructions | cycles | `pushLast` |
|---|---|---|---|
| before | 17.14 G | 2.54 G | 46%, `minor_scan` 4% |
| written in its cell | 14.99 G | 2.20 G | 42%, `minor_scan` gone |
| that, without the barrier (by hand, unsafe) | 14.80 G | 2.14 G | |
| in its cell and inlined | **11.14 G** | **1.61 G** | inlined; `codes` 61%, `adler32` 35% |

A plain tail loop of 100 M pushes took 0.07 s before and after: there clang
inlined `pushLast`, and a cell that dies at once costs little. What a cell
a byte costs is in a loop that cannot inline it.

**In puritty.** PixelGUI's `Full` presenter, inline zlib, as in its
`pixelgui.md` PX4 (`bench/pixelgui/drive.py`, ten seconds animated and two
held): puritty's CPU over the run was 2.32, 2.42 and 2.50 s built before,
and 1.58, 1.65 and 1.56 s built with this, the same puritty (`3c06e70d`)
and machine, run in turn. Profiled after: `Inflate.codes` 46%, `adler32`
14%, drawing 13%, `minor_scan` 7% (23% before, PX5), and no `pushLast`.

**The case.** `corpus/accept/flat-ctor-update-in-place`: a `Log` of four
fields, one or two of them updated 20,000 times by a recursive function
(which the `inline` pass leaves alone, so the update stays one of the value
matched), its builder growing past old cells under `geng-c-gc`; and a
record moved to the other constructor of its type, built anew. Its native
C writes `Log`'s cell for both updates.

**What moved in the gates**, each from `core`'s edit: the refinement
report of `corpus/refine/core` (the same goals, all proved, at
`Bytes.Builder`'s new lines, one of `pushLast`'s two `setU8` goals now
`pushLastGrown`'s), and so `core-proved`'s fingerprint (§WR94); the Core
goldens of `accept/bytes-builder` (`pushLast` inlined into its `Main`,
`pushLastGrown` one more binding linked) and `core.Bytes.Builder`'s hash in
the three `deps.sha256`; the simulation's five backend recordings, which
carry `core`'s sources in their command and its hashes in their stage; and
the wire gate's counts, by the new case. Every gate but fmt-fuzz ran
(syntax unchanged); `browser` (no Playwright) and three `suites`
(`compiler-node-cli` and `node-websocket` without their `node_modules`,
`toml-conformance` without `toml-test`) could not run in this checkout,
which wants them installed (the gap `open-items.md` names for a fresh
clone), and the rest pass.

**Left** (`open-items.md`; both done in §MP22): `pushCodePoint` builds its record anew still,
its four encodings after a growing path it shares with them; and two
updates of one constructor's record in a row, once both are inlined, are
an in-place update of a fresh record and a new cell around it (the case's
first form, `push` then `bump`), where one write into the first cell would
do.

## MP22 · Dnene170: the same under `let`s, and `pushCodePoint` (2026-12-17)

§MP21 left two items. Both turned out to be one gap in the C backend: an
update `InPlace` marks is written into a flat constructor's cell only when
the constructor's argument is that update itself.

**What was found.** Two programs, measured natively with puritty's passes:
a `Log` of three fields stepped 100 M times either by `bump (push x l)`
(two small updates, each inlined) or by `both x l` (one update of two
fields). Both took 2.99 G instructions and 0.58 G cycles, `minor_scan` 8%
of the samples, and both allocated a cell a step. The single update had
the same cost as the two. Once inlined, neither is the shape §MP21 handles:

- `float` moves an update's field values into `let`s ahead of it, so the
  constructor's argument is `let … in let … in { l | … }`, which `reuse`
  did not look through;
- the first of two updates is bound by a `let`, `$n5 = { l | total = … }`,
  and the second, `Log { $n5 | count = … }`, updates that local. D522
  lowers the first as a new record of `l`'s payloads, and `construct` wraps
  the second in a new cell.

**Dnene170 · An update `InPlace` marks, of the record a flat constructor's
value holds, is written into that value's cell natively wherever it is
bound by a `let`, and the local stands for the record read from the
cell.** `Geng.C.Low.Lower.bindLet`: such a binding lowers to the write
(`onCell`, the `XUpdate` with `cell` of Dnene169), and its name is bound
as D522 binds a matched flat constructor's record: an inline read of the
cell's payloads, now the updated ones. An update of that local is then one
of the cell again, and a constructor around it is the cell (`reuse`). And
`reuse` looks through a chain of `let`s to the update, binding them as
`lowerLet` does, before it. The proof is still `InPlace`'s: the record is
written only where nothing reads it again, nor the value that holds it, so
nothing could read the cell's old fields; the local's reads are of the new
ones until another update of it, which the same proof says is its last
use. A local read as a whole record (`relabelled` in the case) is built
from the cell where it is read, one allocation, as D522 built it before;
one moved to another constructor (`swapLet`) is built anew from the cell.

Both programs then allocate nothing in the loop, and clang folds the loop
away: 0.9 M instructions for the whole run, against 2.99 G.

**`pushCodePoint`** built a `room` record and a `Builder` cell for every
code point. It is now `pushLast`'s shape: the room tested, then
`Builder { b | buffer = encodeAt cp at0 buffer0, count = at0 + utf8Width cp }`,
with the growing in `pushCodePointGrown`, and the four encodings in
`encodeAt`, which tests its own room so that its goals are its own, and is
`@inline`. Not inlined, `encodeAt` was a call a code point and the saving
went into it. 30 M code points of each width in turn, pushed by a loop:

| build | instructions | cycles | `minor_scan` |
|---|---|---|---|
| before | 2.18 G | 328 M | 8% |
| written in its cell | 2.11 G | 330 M | 1% (`encodeAt` a call, 33%) |
| and `encodeAt` inlined | **1.39 G** | **254 M** | none |

Its callers in puritty are `Vt.Charset`'s decoders to UTF-8, a code point
at a time from a host in another charset, and the mouse's legacy report;
not measured there.

**The case.** `corpus/accept/flat-ctor-update-in-place` grew the three
shapes: `steps`' `bump (push x l)`, both inlined, whose C writes `l`'s cell
twice and allocates nothing; `relabelled`, a record bound and read as a
record; and `swapLet`, a record updated under a `let` and moved to the
other constructor. `accept/bytes-builder` pushes 4,000 code points, each
width in turn from a hint of 0, so that the buffer grows under each width
(checked by simulating `roomFor`), and compares them with
`Bytes.fromString`.
