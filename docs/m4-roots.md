# The stack's roots: a survey (D915, 2026-11-11)

*Gilbert, 2026-11-11:* tabs first, then this. D915 registered a precise
collector, "not now" (`m4-unique-questions.md` Q4). PR17.1
(`m4-proof-report.md`) then found a 12% instruction cost in puritty's
long-line resizes. It came from one stale word on the stack, pinning a
32-byte array whose contents the nursery then promoted: 18 MB, from a
change that moved a `let`. Q4 names the remedy, precise stack roots by a
shadow stack, "a store per pointer per call", and says that cost "would
have to be measured". This survey measures it. It also measures what the
conservative stack costs today, how much of that cost a change of frame
layout can move, and whether clearing dead stack words is a cheaper
answer.

Everything here was measured on nene (Ryzen 9 9950X) with
`bench/memory/roots/roots.py`. The programs are `bench/memory`'s eight
(Q0's) and four cases of puritty's `core-bench` (`harness/perf.py`'s long-line
resize, which is PR17.1's case, and `ls`, `gitlog` and `vte-dense_cells`).
Each variant is the program's own C compiled again. Every variant's answer
equals the unchanged build's, in all 288 runs (three each).

## RT1 · What the nursery does with the stack today

`minor_scan` (`packages/c-backend/runtime/geng.c`, D561, §MM12) reads
every word between its own frame and the program thread's stack top. Any
word that falls in a nursery chunk in use pins the object it falls in. The
object stays where it is, and the minor scans it as a root, so everything
young it reaches is promoted into Boehm. The program's statics are read
the same way, but since D767 a top-level value's slot is a precise root,
and `ANY` objects are read word by word (D565).

A word that a frame has not written in this call, left by an earlier call
at the same depth, is read like any other (§RS13 and PR17.1 each traced
one). D766 bounded what such a word can cost to the object it pins and
what that object still reaches. PR17.1 shows that this can still be
megabytes.

## RT2 · What the stack's pins reach

The `attr` variant pins the stack's candidates on their own, scans those
objects first, and drains every copy they reach before any other root.
Bytes promoted in that window are bytes the stack reached first. The
order of roots changes nothing a minor keeps; the instructions are within
1% of `base`, and every answer is the same.

| program | minors | promoted | stack pins | pins a minor | promoted from the stack's pins | kept chunks a minor |
|---|---:|---:|---:|---:|---:|---:|
| `map_sum` | 38 | 92.3 MB | 1,190 | 31 | 92.3 MB (100%) | 12.3 |
| `word_count` | 94 | 139.3 MB | 664 | 7 | 3.6 MB (3%) | 3.1 |
| `cache` | 58 | 25.0 MB | 830 | 14 | 16.6 MB (67%) | 12.2 |
| `seen` | 40 | 68.0 MB | 106 | 3 | 4.0 MB (6%) | 1.6 |
| `undo` | 312 | 529.3 MB | 5,617 | 18 | 529.3 MB (100%) | 4.4 |
| `records` | 59 | 95.7 MB | 138 | 2 | 0.0 MB (0%) | 1.7 |
| `self` | 605 | 109.9 MB | 79,601 | 132 | 93.9 MB (85%) | 20.2 |
| `fmt` | 2,393 | 245.7 MB | 203,249 | 85 | 233.8 MB (95%) | 17.5 |
| puritty resize, long lines | 42 | 27.2 MB | 1,537 | 37 | 24.7 MB (91%) | 8.8 |
| puritty `ls` | 22 | 2.4 MB | 325 | 15 | 0.6 MB (24%) | 5.0 |
| puritty `gitlog` | 69 | 5.3 MB | 1,010 | 15 | 0.4 MB (8%) | 5.2 |
| puritty `dense_cells` | 23 | 0.05 MB | 315 | 14 | 0.04 MB | 4.7 |

The statics pin nothing on any of them (0 objects); D767 took the
top-level values out.

**This column is an upper bound on what precise roots could save, and a
loose one.** Most of what the stack reaches is live: `map_sum`'s and
`undo`'s `Dict`, `fmt`'s tree, the screen a resize rewrites. A local
that holds the structure being built is a root under any collector, and
the bytes it reaches are copied once whether its word is read
conservatively or precisely. What precise roots would remove is only what
a *stale* word reaches, and this column cannot tell the two apart. RT3
estimates that part.

**What pinning itself costs** is the last column. A chunk with a pinned
object is kept, the rest of it a filler, and is not allocated from until
the pin goes. That is 50 to 650 KB of the 4 MB budget a minor. A
collector whose roots move (RT5's model A) would free those chunks; one
whose roots stay put (model B) would keep them.

## RT3 · How much a change of frames moves

If what the stack reaches were all live, changing only the frames' layout
would change nothing. A stale word, though, is an accident of layout. The
same C compiled at `-O1`, at `-O3`, without inlining
(`-fno-inline-functions`) and with frame pointers is the same program with
other frames. The shadow variant's C (RT5) gives a sixth layout, since its
frames are rewritten, though its root stack is never read.

| program | promoted, least–most of six layouts | spread |
|---|---|---:|
| `map_sum`, `word_count`, `seen`, `undo`, `records` | the same in every layout | 0 |
| `cache` | 24.9–25.0 MB | 0.4% |
| `self` | 109.2–113.7 MB | 4% |
| `fmt` | 226.6–264.4 MB | 17% |
| puritty resize, long lines | 27.2–**45.4** MB | **67%** |
| puritty `ls`, `gitlog`, `dense_cells` | within 0.1 MB | — |

The 45.4 MB is the shadow variant's: its frames put a stale word where
PR17.1's version A did (45.3 MB there), with the same 18 MB promoted. So
stale words matter on three programs of twelve, with the size PR17.1 found
in the worst case. On seven, no layout moved a byte.

**What the 18 MB costs in time.** PR17.1 measured it: 28 M instructions on
the resize's 237 M, all in the minor's copying and Boehm's large blocks.
That is 12% of a case that runs in 54 ms here: some 6 ms.

## RT4 · Clearing the dead stack does not help

The `clear` variant zeroes the stack below the stack pointer, down past
the deepest point seen, each time the nursery takes a chunk (every 32 KB
allocated). A frame laid over that memory later finds zeros in the slots
it has not written. This is §RS9's option D, which §RS13 found would have
ended that leak.

| program | stack pins | promoted | instructions |
|---|---|---|---:|
| `cache` | 830 → 550 | 25.0 → 24.9 MB | −0.2% |
| `self` | 79,601 → 77,743 | 109.9 → 109.7 MB | −0.1% |
| `fmt` | 203,249 → 202,616 | 245.7 → 245.7 MB | +1.1% |
| every other | within 7 pins | the same | −0.6% to +1.4% |

It removes some pins and nothing they reached. But these programs ran in
their usual layout, where puritty's resize has no stale word at all
(27.2 MB, RT3). *Gilbert asked, 2026-11-11, how zeroing old stack data
could fail to remove it.* The fair test is clearing on a layout that has
the word: `shadowclear` is `shadow`'s frames (45.4 MB, RT3) with `clear`'s
runtime, and it promotes **44.3 MB**. The 18 MB stays.

Why: zeroing works only in a window. The word must be zeroed after
`writeRows` returns, when it lies in free stack below the stack pointer,
and before `recut`'s frame is pushed over it. After that it is inside a
live frame, above the stack pointer, and nothing can tell it from a
live spill, so nothing may zero it. `clear` zeroes only when the nursery
takes a chunk, at whatever depth that happens, and that seldom falls in
the window. Zeroing that never missed it would mean zeroing every frame as
it is pushed, which is close to a shadow stack's cost again. The words that matter are
not in dead stack when a minor runs. They are in live frames, in slots
written by an earlier call at that depth after the last clearing, as
PR17.1's was (written by `writeRows`, read by `recut` a few calls later).
Clearing more often would cost more than the pins do. Option D stays set
aside, now measured.

## RT5 · What a shadow stack costs

A precise stack root is a pointer the collector can find without reading
the stack. Geng emits C, so stack maps from the compiler are out of reach
(LLVM's statepoints need the IR, not C). The way that is left is a shadow
stack (Henderson, ISMM 2002, used by Mercury, which also compiles to C):
each function keeps its pointer variables where the collector can walk
them. There are two models:

- **A, roots that move.** The collector updates the variables, so the
  nursery copies what the stack holds and pins nothing. Every pointer
  variable lives in memory: a store when it is written, a load when it is
  read after a call that can collect.
- **B, roots that stay.** The collector reads the variables and pins what
  they hold, as now, but reads no stale word. Cheaper per variable only
  if the emitter stores just the variables live across a call that can
  collect.

**The model measured** is A's frame cost, built mechanically on the
emitted C (`shadow`). At entry, each function takes a slot on a root stack
for every pointer parameter and every `void *` local. It writes each
variable's address into its slot where the variable is declared, and gives
the slots back before every `return`. Nothing reads the root stack; the
cost of writing it is the measurement. Taking the addresses keeps the
variables in memory, which is A's real cost.

It overstates a real shadow stack in one way: it registers every pointer
variable, not just those live across a call that can collect. It
understates it in two: temporaries inside an expression are not
registered, and nothing reloads after a collection moves an object.
In `self`'s C, 3,832 functions take 19,349 slots.

| program | instructions | wall |
|---|---:|---:|
| `map_sum` | +56% | +42% |
| `word_count` | +44% | +31% |
| `cache` | +65% | +28% |
| `seen` | +57% | +25% |
| `undo` | +16% | +9% |
| `records` | +30% | +28% |
| `self` | +32% | +33% |
| `fmt` | +50% | +48% |
| puritty resize, long lines | +25% | −6% (its stale word moved the other way, RT3) |
| puritty `ls` | +50% | +43% |
| puritty `gitlog` | +50% | +40% |
| puritty `dense_cells` | +42% | +5% |

**One constraint the model found.** Geng's tail calls are `musttail`
(guaranteed), and clang refuses a `cleanup` on a function that makes one.
So the frame cannot be given back by a cleanup. It must be given back
before each `return`, which is sound: nothing of a function's is live after
a `return f(...)`, tail call or not. The model does that. A real emitter
would too.

**Others' numbers agree on the direction.** Shahriyar, Blackburn and
McKinley ("Fast Conservative Garbage Collection", OOPSLA 2014) measured
conservative stack roots on Java benchmarks: under 0.01% of objects falsely
retained and 0.03% pinned, with their conservative collectors within 2–3% of
the exact ones. The follow-up to Henderson's design ("Accurate Garbage
Collection in Uncooperative Environments Revisited", 2009) reports 17% more
code; no run-time figure for the original was found.

## RT6 · What it comes to

- **The cost of precise roots is large and certain:** a quarter to two
  thirds more instructions in the model, on every program, puritty's
  three ordinary inputs among them. A liveness-precise emitter would store
  fewer variables, but each store it keeps also keeps a variable out of a
  register; halving the model would still leave 10–30%.
- **What they would save is small and rare:** stale words moved what is
  promoted on three programs of twelve, by 0.4%, 4% and 17%. The one large
  case is puritty's resize, where 18 MB comes and goes with the layout, a
  matter of milliseconds.
- **Pinning's memory cost,** up to 650 KB of 4 MB held per minor, is
  real. Only model A, the expensive one, removes it.
- **Clearing dead stack words is not an answer** (RT4), tried on a layout
  that has the word, too.
- The finding Q4 rested on, "none of the defects it would prevent is
  open", still holds. PR17.1 is a performance accident of a few
  milliseconds, not a defect: nothing is wrong, and nothing is kept for
  longer than the minors that see the word.

## RT7 · Questions for Gilbert

1. **Precise stack roots now?** *Leaning: no; D915 stands, now with its
   price measured* (RT5 against RT3). The C backend would pay 16–65% to
   remove a variance of a few percent on three programs. **Answered,
   Gilbert 2026-11-11: no.** "We'll leave it at that, a known behavior of
   our GC": D915 stands, and a stale word's cost is diagnosed with
   `perf.py --layouts` (question 2), not removed.
2. **What to do about the variance it leaves?** A count that a stale word
   can move by 12% (PR17.1) will trip `perf.py`'s 3% tolerance again.
   **Answered, Gilbert 2026-11-11: add the layout check (Dnene47).**
   puritty's `perf.py --layouts -f CASE` (its `vt-core.md` §VC60) builds
   core-bench at five layouts and compares what the nursery promotes on the
   same allocation. It names PR17.1's version A in one command (45.3 MB at
   two layouts, 27.2 MB at three), and found a word in today's code at
   `-O1` (`long-100000`, 31.3 MB against 23.9). Instructions are not
   compared, since the flags change the code's own.
3. **If precise roots are ever taken up** (a Geng collector of its own,
   Q4's larger form, or an embedding that needs to move objects): the
   design is model A, liveness-precise, frames given back before each
   `return` because of `musttail`, with `roots.py shadow` as the first
   bound to beat. Nothing to build now.

## RT8 · How it was measured

`bench/memory/roots/roots.py` (its docstring has the commands). `build`
compiles each program once, as `geng make` does, recording the C
compiler's command; puritty's `core-bench` is built as its
`harness/bench/build.sh` builds it, into `.harness-work/roots/`, so that
`perf.py`'s own is untouched. `variants` compiles the C again for each
variant: a patched `geng.c` (`attr`, `clear`), other clang flags (`O1`,
`O3`, `noinline`, `fp`, each with `attr`'s counters), or rewritten
program C (`shadow`). `run` runs each three times under
`perf stat -e instructions:u` with `GENG_NURSERY_STATS`, and checks every
answer against `base`'s. The instruments are counters only: no young
pointer is kept in a static or on the stack (§RS13's warning), and the
statics pinned nothing in any run. The first shadow model put its 32 MB
root stack in the program's statics, which every minor reads, and that
grew the nursery's budget (5 minors where `base` had 38). The model
measured keeps it in `malloc`'s memory.
