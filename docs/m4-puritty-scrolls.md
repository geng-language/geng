# Where a scrolled line goes: a report for stepping back (§VA40)

*puritty was called visiterm until 2026-11-07; commit messages and older
references use that name, and `git log --follow` finds this file under its
old name, `docs/m4-visiterm-scrolls.md`.*

*2026-10-29. For Gilbert, after §VA39 closed §VA32.4. Every figure was
measured on the probe as it is (puritty 1fbe568; fork, core and runtime
with D1013–D1015), clang `-O2`, the Ryzen 9 9950X (Zen 5, about 5.3 GHz on
this load).*

## The short of it

- **Both scrolls are 7–10% over budget.** `vte-scrolling` takes 44–45 ms
  against 42, and `bottom_region` takes 39–40 against 37. In cycles a line
  that is 89 against about 83, and 81 against about 73.
- **The machine is not waiting on much any more.** 66–74% of its issue
  slots retire work. It runs 6.0–6.5 instructions a cycle, and frontend
  stalls and bad speculation are under 3%. At this point time follows
  instruction count, and instruction count follows what the program
  decides to do.
- **The line feed is two thirds of the time on both inputs.** A line is
  `y\r\n`. Reading the three bytes is 8 cycles and printing `y` is 21. The
  line feed is 60 cycles on `vte-scrolling` and 52 on `bottom_region`.
- **Inside the line feed, three pieces dominate, and each is a design
  choice rather than a low-level cost:**
  - keeping the scrollback as packed pages: 30 cycles a line on
    `vte-scrolling`;
  - turning a region by moving its 49 rows: 24 cycles a line on
    `bottom_region`;
  - deciding, line by line, what kind of scroll this is: 18–19 cycles
    a line on both.
- **Sampling profiles mislead on these inputs, and this report does not
  use them for time.** A cycle sample on `bottom_region` puts 60% of the
  time in `memmove`. Removing the whole region turn, `memmove` included,
  saves 30% (24 cycles of 81). Even an *instruction* sample puts 61% of
  the instructions in `memmove`, where the exact count is about 10%. The
  sample interrupt lands where the core stalls, not where the work is.
  The time in this report comes from taking work out of the program and
  timing what is left.

## 1. How it was measured

**Instructions** come from two sources. `geng profile` (D1004) runs the
program under callgrind and charges every instruction to a Geng function,
and to a Geng line where clang's line table names one. **The hardware
counter** gives the native total. They agree on `vte-scrolling` (531
against 529 a line). On `bottom_region` callgrind says 561 and the hardware
524, because valgrind runs glibc's AVX2 `memmove` where the machine runs the
AVX-512 one (§VA31).

**Time** comes from *ablation*. Each variant takes one piece of a line's
work out of `Hot.geng`, is built the same way, and has its cycles and
instructions counted by `perf stat` (five runs; least of three for ms). A
variant's output is wrong by design. Only its cost is read. A run on an
empty file is subtracted from each variant, so start-up is not charged to
the lines. `bench/compare/va40/ablate.sh` builds and measures all seven; two
complete runs of it agreed to within a cycle a line.

| variant | what it takes out |
|---|---|
| `base` | nothing: the probe |
| `bare` | printing and the line feed: only reading the bytes and choosing what each is |
| `nofeed` | the line feed (`\n` does nothing; `y` is printed to the same row) |
| `noprint` | printing (`y` is skipped) |
| `nokeep` | keeping scrollback (`keep = False`): the ring turns and rows are dropped, not paged |
| `noclear` | blanking the new bottom row (`clearRowAt`) |
| `noturn` | turning the region (`turnRegion`): only `bottom_region` takes that path |

Per line, net of start-up:

| variant | `vte-scrolling` cycles | instructions | `bottom_region` cycles | instructions |
|---|---:|---:|---:|---:|
| `base` | **88.9** | **529.4** | **80.7** | **523.2** |
| `bare` | 8.2 | 59.2 | 7.8 | 59.2 |
| `nofeed` | 29.1 | 221.2 | 29.2 | 221.2 |
| `noprint` | 48.0 | 313.2 | 59.4 | 374.2 |
| `nokeep` | 58.7 | 377.2 | 79.0 | 511.2 |
| `noclear` | 78.3 | 455.4 | 71.2 | 447.2 |
| `noturn` | 88.0 | 529.4 | 56.7 | 395.2 |

## 2. A line of `vte-scrolling`, 89 cycles, 529 instructions

The full screen scrolls. The top row joins the scrollback in the ring
(`base` moves), and every 256 lines the oldest 256 rows are packed into a
page (D901).

| work | cycles | instructions | Geng code |
|---|---:|---:|---|
| **Reading the bytes, choosing what each is** | 8.2 | 59 | `ground` (`Hot.geng:800`), `byteAt` (745) |
| **Printing `y`** | 20.9 | 162 | `printAscii` (890), `asciiEnd` (757), `asciiRow` (874), `reach` (271), `Builder.update`/`set` |
| **The line feed** | 59.8 | 308 | |
| · keeping the scrollback: rows packed into pages, the pages collected | 30.2 | 152 | `regionUp`'s `keep` and `pageOut` (1405, 541), `physRows` (573), `Builder.appendSlice`, Boehm |
| · the new bottom row blanked | 10.6 | 74 | `clearRowAt` (420), `cleared` (263), `phys` (213) |
| · deciding what the feed does, and turning the ring | 19.0 | 82 | `lineFeed` (1379), `regionUp` (1405), `screenUp` (319), `phys` |

`noprint` is 41 cycles under `base`, where printing alone (`nofeed` −
`bare`) is 21. A row that was never printed has extent 0, so packing it
copies nothing. About 20 of the 30 cycles of paging are the cost of the
cell that was printed: its `appendSlice`, its `memcpy`, and its bytes in a
page that the collector marks.

**What the scrollback costs, by function** (callgrind, a line):

| | instructions |
|---|---:|
| `physRows`: per row, a `get`, the extent, `appendSlice` (a call: 55 nodes, its ownership test and barrier), `pushLast` of the extent | 84 |
| the collector: `GC_mark_from` 10, allocating page blocks 6, the minor collection 5, the rest of Boehm 4 | 25 |
| `memcpy` of the row's cells into its page, `memset` of new buffers | about 20 |

This is about 130 instructions to pack a row that holds *one cell*. The
loop pays its cost per row, not per byte.

## 3. A line of `bottom_region`, 81 cycles, 523 instructions

A region of rows 0–48 on the alternate screen scrolls. No scrollback is
kept. The region's 49 row pointers are turned by one (`Builder.rotate`, a
384-byte `memmove`), and the row that left is blanked at the bottom.

| work | cycles | instructions | Geng code |
|---|---:|---:|---|
| **Reading the bytes, choosing what each is** | 7.8 | 59 | `ground`, `byteAt` |
| **Printing `y`** | 21.4 | 162 | as above |
| **The line feed** | 51.5 | 302 | |
| · the region turned | 24.0 | 128 | `turnRegion` (406) → `Builder.rotate` (core `Array/Builder.geng:452`) → `tr_rotate` → `memmove` |
| · the new bottom row blanked | 9.5 | 76 | `clearRowAt`, `cleared`, `phys` |
| · deciding what the feed does | 18.0 | 98 | `lineFeed`, `regionUp`, `screenUp` (its chain of `if`s, 319–400), `phys` |

Of the deciding, 12 instructions and 1.7 cycles are `regionUp`'s `keep`
test (`nokeep`). The region's turn runs at 5.3 instructions a cycle, so its
`memmove` stalls a little, but nowhere near the 60% the samples give it.

## 4. What the samples said, beside what was measured

Cycle samples at eight prime periods, summed (as `va38/stli.py` does for
its event), against the ablations:

| input | function | share of cycle samples | measured by taking it out |
|---|---|---:|---:|
| `bottom_region` | `memmove` (in the region's turn) | 60% (48 cycles) | the whole turn: 30% (24 cycles) |
| `bottom_region` | `clearRowAt` | 1.3% (1 cycle) | 12% (9.5 cycles) |
| `vte-scrolling` | `clearRowAt` | 18% (16 cycles) | 12% (10.6 cycles) |
| `vte-scrolling` | `ground` (reading and printing) | 32% (28 cycles) | 33% (29 cycles) |

An instruction-count sample on `bottom_region` gave `memmove` 61% of the
instructions, with a total of 196 a line against the counter's 523. Both
events are drawn to the instruction where the core is waiting. Such a
profile is useful for finding *where* something stalls (§VA38 used it for
that). It cannot say how the time divides.

## 5. Instructions on Geng lines

`geng profile` puts 58.7% of `vte-scrolling`'s instructions on a Geng line,
and all but a few on a Geng function. The rest have a function but no
line; clang's table drops them. The costliest lines, a line of input each:

| instructions | line | what |
|---:|---|---|
| 35 | `Hot.geng:422` `{ s \| rows = Builder.update (phys s y) cleared s.rows }` | blanking the new row: the row's slot, its `get`, the extent set, the row put back |
| 28 (33 on `bottom_region`) | `Hot.geng:219` `if p >= s.size then` | `phys`, a *call* (31 nodes against the inliner's 24), reached from print, `screenUp` and `clearRowAt` |
| 26 | `Hot.geng:747` `when Bytes.get i bytes is` | the three bytes read, 7 each, and the scan's read |
| 23 | `Hot.geng:1407` `if count <= 0 then` | `regionUp`'s entry: a recursive call per line feed, its saved registers |
| 20 | `Hot.geng:321` `let` | `screenUp`'s entry and exit |
| 18 | `Hot.geng:915` `screen = { s \| rows = Builder.update p (asciiRow …` | the cursor's row taken and put back for the print |
| 14 | `Hot.geng:579` `when Builder.get p s.rows is` | `physRows`: the row to be paged |
| 12 | `Hot.geng:816` `else if b == 0x1B then` | `\r` and `\n` walked down `ground`'s `if` chain |
| 10 | `Hot.geng:1413` `top == 0 && t.back.limit > 0 && not (isAlt t)` | `keep`, tested at every line feed |

By function, a line of `vte-scrolling` (callgrind): `ground` 166 (its own
146 and inlined library 20), `physRows` 84, `regionUp` 67, `clearRowAt` 60,
`phys` 33, `screenUp` 32, `printAscii` 16, `asciiEnd` 16, the collector 25,
the C library 20. On `bottom_region` `rotate` takes `physRows`'s place, at
92 plus the C library's 66 under valgrind.

The full reports are not committed. They come from `geng profile Hot
--ops 2666667 --top 60 --html F -- INPUT` over each input. The page that
`--html` writes shows `Hot.geng` with each line's cost in the margin.

## 6. Higher-level changes, and what each could buy at most

Each bound below is a variant above, which does *none* of the work it
removes. The change itself would do some of it, so the bound is a ceiling,
not an estimate.

### H1 · A region keeps its own turn (`bottom_region`)

The full screen already scrolls in O(1): it moves `base`. A region instead
moves its 49 row pointers on every line. If the screen kept a turn for its
region, as it keeps `base` for the ring, a region scroll would be one
counter and the blanking of one row. `phys` would map a row inside the
region through the region's turn. Setting a new region (DECSTBM), or
leaving the alternate screen, would turn the rows into place once.

- **Bound:** `noturn` is 56.7 cycles a line, about 28 ms against the
  budget of 37.
- **Cost:** every `phys` of a row inside the region gets a second offset
  and test, and `phys` is already reached several times a line. A region
  scroll in the other direction (`regionDown`) needs the same treatment.
- **Not tried before.** §VA36's variants turned the *ring* and moved the
  rows *outside* the region back (P11, KH, KR). This keeps the ring still
  and turns only the region's view of it.

### H2 · Decide the kind of scroll once, not at every line feed (both)

A line feed goes `lineFeed` → `regionUp` (recursive, with a count of 1) →
`screenUp` (a chain of `if`s: `keep`? `whole`? one stretch?
`hist > 0`?) → `clearRowAt`. `phys` is a call at each step. Four of these
are calls, each saving and restoring registers. The probe recomputes
`keep` (region at top, scrollback on, not the alternate screen) and
`whole` on every line, though they change only when the region, the
screen or the scrollback limit changes.

- **Bound:** the remainder in §2 and §3, 18–19 cycles and 82–98
  instructions a line.
- **What it needs:** a scroll mode kept in `Term`, set where the region,
  the screen and the limit are set, and one straight path for the common
  modes. `phys` under the inliner's limit would be a smaller part of the
  same change.
- **Enough by itself?** The two inputs need 6 and 8 cycles. If this
  removes a third to a half of the 18–19, it brings both to their budget.
  That is a guess, not a measurement.

### H3 · Scrollback kept another way (`vte-scrolling`)

Packing rows into pages costs 30 cycles of the 89. This is the price of
D902's 100,000 lines a pane, kept packed. The reference terminal keeps
10,000 lines and discards the older ones (D902). Possible changes:

- **A page packed by one primitive** over a stretch of the ring, instead
  of four `Builder` calls a row. It removes the per-row checks and calls,
  about 85 instructions a row, and keeps the copy and the collector.
- **Packing off the line's path**, when input pauses or on another
  thread. The total work is unchanged, but it moves out of the time a
  burst of output takes. The ring would need room for the rows waiting.
- **Rows kept unpacked.** 161 cells of 4 bytes is 644 bytes a row, about
  64 MB a pane for 100,000 lines. That trades D902's memory promise.
- **Bound:** `nokeep` is 58.7 cycles, about 29 ms against 42. All of
  these options keep some of the cost.

### H4 · A cell written through one builder, not two (both, and every printing input)

Printing one byte is 162 instructions and 21 cycles. The row is a builder
inside the screen's builder, so a print does all of this:

1. gets the row (an index check);
2. writes the cell (an index check and an ownership test);
3. writes the extent (both again);
4. puts the row back (an ownership test).

On top of that, it scans for the run's end. Two shapes avoid the nesting:

- **The cursor's row held open in `Term`.** It is put back only when the
  cursor leaves the row. A print is then one builder's write. The cost is
  that every line feed and cursor move puts a row back and takes another,
  and a `swap` today is about 90 instructions (§VA36).
- **A flat screen**: one builder of cells, with a table of row slots so
  that a scroll still moves slots, not cells. This is H1's indirection,
  applied to every row.

No bound was measured for either. This is the change that reaches every
input, not only the scrolls.

### H5 · The bar itself

Eleven inputs of thirteen meet D902. These two are 7–10% over, on a line
of one character, which is the case where per-line overhead is largest
relative to the work. Nothing here argues for changing the bar. The
question for the next step is which of the overheads above Geng should be
able to remove, as a language and library, so that a program written the
natural way does not pay them. H2 and H4 are about that. H1 and H3 are the
probe's data structures.

## 7. What I would do next

1. **H2 first.** It is a probe change, applies to both inputs, has an
   18-cycle ceiling against a 6–8 cycle need, and says whether
   decide-once is a pattern Geng code needs help with (`phys` and the
   inliner's limit).
2. **H1 for `bottom_region`** if H2 does not bring it under. It is the
   largest single ceiling there, 24 cycles.
3. **H3 and H4 are design questions for you**, not probe tweaks. H3
   trades against D902's memory promise. H4 changes how a terminal's
   screen is written in Geng, and its answer reaches every input.
