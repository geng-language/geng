# Postmortem: puritty's core, from 6× over budget to under it

*2026-10-29. A summary of the performance work in `m4-puritty.md` §VA14 to
§VA44, from 2026-10-25 to 2026-10-29: where it started, each change and what
it measured, and what the measuring taught. Every number here is one the
sections recorded; the section is named beside it, so each can be checked
and read in full.*

*puritty was called visiterm until 2026-11-07; commit messages and older
references use that name, and `git log --follow` finds this file under its
old name, `docs/m4-visiterm-postmortem.md`.*

## The story in one table

puritty is a terminal emulator whose core is written in Geng. D902 (§VA8)
set its bar: on each of thirteen recorded inputs, the core must be at least
as fast as Alacritty's core, the fastest terminal measured. The two hardest
inputs are scrolls: `vte-scrolling` is 2,666,667 lines of `y\r\n` on a full
screen, which must take 42 ms or less, and `bottom_region` is the same
lines in a scroll region of 49 rows, 37 ms or less.

| | `vte-scrolling` | instructions a line | `bottom_region` | inputs under budget |
|---|---:|---:|---:|---:|
| **start** (§VA14) | 264–266 ms | 2,085 (§VA15) | 206–211 ms | 1 of 13 |
| **end** (§VA43) | **39–42 ms** | **459** | **28–29 ms** | **13 of 13** |
| budget | 42 ms | | 37 ms | |
| Alacritty, for reference | | 431 (§VA21) | | |

`vte-scrolling` is **6.5 times faster** and runs **4.5 times fewer
instructions**; `bottom_region` is **7 times faster**. Every number from
§VA14 on was measured on the same machine, a Ryzen 9 9950X (Zen 5), against
budgets measured on that machine (§VA8).

Nothing in this was one big idea. It was about thirty changes, each found
by measuring, each measured again after, across the probe program, the
compiler, the runtime and the core library. The rest of this document is
those changes in order, and then what they teach.

## Where it started

The probe's first form (§VA9) kept the screen as immutable arrays: writing
one cell copied its 160-cell row and the 50-row screen. That met the budget
on one input in thirteen and was up to 15 times over on the others. So the
screen became `Array.Builder`s, arrays a program writes in place (D903,
§VA10), and the probe was rewritten on them (§VA14):

| input | §VA14 | budget |
|---|---:|---:|
| `vte-scrolling` | 264–266 ms | 42 |
| `bottom_region` | 206–211 ms | 37 |
| `top_small_region` | 333–343 ms | 125 |
| `ls` | 155–157 ms | 124 |

One input met the budget, one was level, and eleven were 1.3 to 6.3 times
over. A line of `vte-scrolling`, three bytes, cost 2,085 instructions
(§VA15), where the budget left room for about 400.

## The changes, in order

Each row is a change that was built, and the measurement taken after it.
`ms` is the least and most of five runs; instructions are a line's, from
the hardware counter unless marked callgrind.

| § | the change | where | `vte-scrolling` ms | instructions a line | `bottom_region` ms | under budget |
|---|---|---|---:|---:|---:|---:|
| VA14 | the probe on builders | probe | 264–266 | | 206–211 | 1 |
| VA15 | a builder's write is a store, once the ownership checker proves no one else holds it (D976) | compiler, runtime | 220–223 | 2,085 | 172–178 | 4 |
| VA16 | the screen's ring holds recent scrollback, so a scroll moves `base` instead of rows (D978); a partial application folded into a direct call (D982) | probe, compiler | 143–145 | 1,339 (callgrind) | 160–163 | 6 |
| VA17 | records of builders updated in place (`Core.Pass.InPlace`, D984) | compiler | 109–110 | | 114–117 | 8 |
| VA18 | tail calls between functions as `musttail` jumps, not a trampoline (D989) | C backend | 100–102 | 1,145 | 105–106 | 10 |
| VA20 | a row cleared only to its extent (F1), the dropped row reused (F2), and `Builder.rotate` for a region (D990, D991) | probe, core, runtime | 90–91 | 1,098 | 90–92 | 11 |
| VA22 | a pointer written over itself not written (D993); a call inside a partial application bound and folded (D994) | runtime, compiler | 79–81 | 956 | 85–89 | 11 |
| VA24 | scrollback paged by physical slot, a row appended to its page in one call (D995, D996) | probe, core | 68–70 | 835 | 84–87 | 11 |
| VA26 | `Builder.get` inlined, a `case` of a bound name folded, the ownership test one compare (D998–D1000) | core, compiler, runtime | 61–64 | 739 | 76–79 | 11 |
| VA28 | the probe's own logic trimmed, read with the new profiler: a row's extent kept in the row, no record for its room, cells past the extent never read (P1–P7) | probe | 51–53 | 556 | 47–49 | 11 |
| VA30 | a printed run's first byte read once (P8d) | probe | 50–52 | 535 | 46–47 | 11 |
| VA33 | `rotate` skips the `modBy` when the turn is in range (D1013) | core | | | 43–45 | 11 |
| VA35 | a builder's handle keeps its items pointer, and its owner as a number, in 32 bytes (D1014) | runtime | 46–49 | 530 | 43–44 | 11 |
| VA37 | `tr_rotate` holds one 8-byte item in a register (D1015) | runtime | 46–49 | 530 | 42–43 | 11 |
| VA41 | the kind of a line feed decided when the region changes, not at every line (H2) | probe | 42–44 | 464 | 36–38 | 11 |
| VA42 | a scroll region keeps its own turn, as the screen keeps `base` (H1) | probe | 42–45 | 477 | 30–32 | 12 |
| VA43–44 | the screen's cells in one builder, a row at an offset (H4); a hole in the ownership checker closed (D1016) | probe, checker | **39–42** | **459** | **28–29** | **13** |

The work falls into five stretches, each of which ran out of what it could
find before the next began.

### 1. Stop copying and allocating (§VA14–§VA18): 264 → 100 ms

The first profiles said the time was instructions, not memory (§VA15):
"cutting a scroll's allocation by a third moved its time 2%". The
instructions were the language's machinery: builders copied where no one
else could see them, records copied on every update, a trampoline between
every tail call, a closure built for every printed run. Each was taken away
in the compiler or runtime, not by rewriting the program:

- D976 let the ownership checker's proof make a write a store.
- D984's pass made 80 of the probe's 84 record updates in place.
- D989 made tail calls jumps.

The biggest single step was in the program, though. The screen's ring
learned to hold recent scrollback (D978, §VA16), so a full-screen scroll
became a change of one index instead of a move of 50 rows: 214 → 144 ms.

### 2. The scroll's own work (§VA19–§VA26): 100 → 61 ms

With the machinery gone, the scrolls were the only inputs over budget
(eleven of thirteen met it after §VA20), and their profiles were the
program's work: clearing whole rows, moving rows one at a time, paging
scrollback out a cell at a time, and around every builder call a ring of
checks. Each got a measured variant before anything was built (F1, F2, V1–V3,
U3, U4, E1–E4), and only the variants that paid were taken. Some of what was
built was library and runtime: `Builder.rotate` (D991) and
`Builder.appendSlice` (D996) exist because the probe needed one call where
it was making many.

### 3. The program's own logic, with real tools (§VA27–§VA30): 61 → 50 ms

By §VA26 the surveys were costing more in hand-run measurements than in
thinking, and their numbers were fragile (§PF2). So the tools came first
(`m4-profile.md`):

- `bench/compare` builds variants and holds each one's output to the base's.
- `geng profile` charges every instruction to a Geng line and a kind of
  work (D1004).
- The compiler reports what it did not inline or write in place, and why.

The first survey with them (§VA27) found 180 instructions a line in the
probe's own logic:

- a row's extent kept in a separate builder;
- a record built per row for its room;
- cells past a row's end read and cleared for nothing.

### 4. The hardware (§VA31–§VA38): 50 → 46 ms

At 535 instructions a line the probe was near Alacritty's 431, but the
instruction count had stopped predicting time. Removing every index check,
68 instructions a line, changed the time not at all (§VA31): a Zen 5 core
issues eight instructions a cycle, and the checks ran in slots that would
otherwise go unused. So the survey turned to cycles (§VA32): a chain of
eight dependent loads to reach a cell, and a 384-byte `memmove` at an
8-byte offset. What paid was layout:

- a builder's handle that reaches its items in one load and stays in
  Boehm's 32-byte size class (D1014, 9% fewer cycles; 8 bytes more cost
  6–15%);
- `rotate`'s held item kept in a register (D1015).

This stretch ended in a measurement that found nothing worth changing:
store-to-load conflicts at under 1% of the time (§VA38).

### 5. Step back (§VA40–§VA44): 46 → 39 ms

Both scrolls were still about 10% over, and the low-level surveys had run
dry. So the next question was not "what is slow" but "what does a line
*do*", answered by taking work out of the program and timing what was left
(§VA40, `m4-puritty-scrolls.md`). It showed:

- **The line feed was two thirds of the line.**
- Inside it, three pieces were design choices, not costs of the language:
  - deciding the kind of scroll again at every line;
  - turning a region by moving its 49 rows;
  - keeping scrollback as packed pages.
- Every piece was given a ceiling, the most removing it could buy.

| change | its ceiling (§VA40) | what it bought |
|---|---|---|
| H2: decide the scroll's kind once (§VA41) | 18–19 cycles a line | 66 instructions a line, 10% of the cycles; both scrolls at the budget |
| H1: a region keeps its own turn (§VA42) | about 28 ms | `bottom_region` 30–32 ms, under budget |
| H4: one builder of cells for the screen (§VA43) | not measured | `vte-scrolling` 39–42 ms, under budget |

H4 had been the hard idea: the screen as a builder of row builders was how
the probe was written from the start, and every print paid for it with a
row taken out and put back, three ownership tests and two index checks.
Written as one builder with each row at an offset, a print is a store, and
H1 had already made the one thing that suffered, moving rows, rare.

## What the measuring taught

1. **Measure the thing the budget is in.** The budget is milliseconds.
   Instructions are a proxy that held until the core ran six instructions a
   cycle, and then a change of 68 instructions a line was worth nothing
   (§VA31). Every change from §VA31 on was timed, not only counted.

2. **A sampling profiler can lie about where the time goes.** On these
   inputs, regular and deterministic, a sample lands where the core waits,
   not where the work is (§VA40):
   - cycle samples put 60% of `bottom_region` in `memmove`, where taking
     out the whole region turn saved 30%;
   - instruction samples put 61% of the *instructions* in `memmove`, where
     callgrind's exact count was about 10%;
   - a fixed sample period aliased with the input, and moved the top
     function from 64% to 20% with the period (§VA38).

   Samples are for finding a stall. To split time, take the work out and
   time what is left.

3. **Count exactly, then time.** callgrind's counts are exact and
   repeatable, and `geng profile` maps them to Geng lines, which made every
   variant comparable to the instruction. But they are not the machine:
   valgrind runs AVX2 where the machine runs AVX-512, so a `memmove`'s cost
   differed by 33 instructions a line (§VA31).

4. **Noise has sources, and they can be removed.**
   - The length of an input's path moved a count by 1.3%, the size of a
     change being measured (`m4-profile.md` §PF7), so `bench/compare` runs
     every program from the same place in a fixed environment.
   - Where the code lands moved the hottest loop by up to 30% (§VA21), so
     `bench/compare` also builds each variant with loops aligned.
   - The same binary read 220–223 ms earlier in a day and 237–240 later
     (§VA16). Only columns measured together are compared.

5. **Build the variant before the change.** Nearly every change was first
   a patch measured beside the program, held to the same output. Many lost:
   - the kept hole and the turned ring (§VA36);
   - the `physRow` inline (§VA41);
   - the one-counter loop (§VA44).

   They cost an hour each and nothing in the code base.

6. **Give each idea a ceiling.** §VA40's ablations said, before any of H1
   to H4 was written, the most each could buy. H2's ceiling was 18 cycles
   against a need of 6 to 8, so it was tried first. H3's was large, but it
   traded against a promise to users (100,000 lines of scrollback), so it
   was left.

7. **Fix the language, not only the program.** About half the changes were
   in the compiler, runtime or core library: in-place records, `musttail`,
   the handle's layout, `rotate`, `appendSlice`. Each made every Geng
   program faster, not just this one. The ones left in the program (H1, H2,
   H4) are now lessons in the user guide: a grid written in place is one
   builder with offsets, not a builder of builders.

8. **A tight differential harness finds bugs that tests do not.**
   Measuring with every output held to the base's caught, along the way:
   - an unsound in-place prototype (§VA15);
   - a page appended the wrong way round (§VA23);
   - a reused row cleared through a hole, which changed two checksums (§VA19);
   - a crash when the collector did not know an interior pointer (§VA34).

   The last fuzz run (§VA43) found the biggest: a hole in the ownership
   checker. `Builder.fill` and `Array.repeat` stored one builder in many
   slots, and natively and on JavaScript a write through one wrote them all
   (D1016 closed it). It also found a hole row in the probe's own logic. An
   earlier fuzz had missed both, because it compared two builds that
   shared them.

## What is left

- Long printed runs paid 6 instructions a byte in the flat screen, from how
  clang compiled `Builder.set`'s index check (§VA44). Built the same day in
  `core` (D1017, §VA45): the index's sign is tested first, and
  `vte-scrolling` is 36–38 ms.
- Packing scrollback is still about a third of a scroll line's time (H3,
  §VA40), the price of keeping 100,000 lines a pane in little memory.
  Registered with its options.
- Moving rows by inserting and deleting lines costs 0.2 µs an edit in the
  flat screen, twice what it did, and invisible at the speed anyone types
  (§VA43).
