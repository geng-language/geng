# M4 · The memory survey's five questions, explained (2026-10-25)

Status: **questions for Gilbert**. The survey itself is `m4-unique.md`
(geng-lang 8c2223ad); its §UQ11 asks these five questions in a few lines
each. This document gives the background, the measurements and examples
behind each one, so that each can be answered without reading the survey
first. Nothing here is decided, and no decision number is taken.

## Contents

- Q0 · The finding the questions rest on
- Q1 · Should the compiler prove a builder's older handle dead?
- Q2 · Should a programmer be able to write uniqueness?
- Q3 · Should reference counting replace the collector?
- Q4 · Should Geng have a precise collector of its own?
- Q5 · Must the barrier merge before more is written in place?
- Q6 · How the answers fit together

## Q0 · The finding the questions rest on

**Geng's native collector is no longer where native time goes.** That changes
what "rethinking memory management" can buy, so it comes first.

### How memory is managed today

Geng's values are immutable, so memory management is two jobs: getting
garbage back cheaply, and writing in place where nobody can see the
difference.

- **Native** (D5, D554–D566): allocation is a pointer bump into a 4 MB
  nursery of 32 KB chunks, each object with a header word (D559). A minor
  collection copies what is live into Boehm, the old generation; most objects
  are dead by then and are never copied. The stack is scanned conservatively,
  and what it may point at is pinned. An object over 32 KB does not fit a
  chunk and is allocated in Boehm directly.
- **The write barrier**: a young pointer written into an old object puts the
  old slot on a remembered list, so the next minor collection treats it as a
  root. The list does not remove duplicates.
- **Writing in place**: the compiler turns a fold that builds a `Dict` or an
  `Array` into a transient, a private mutable copy (D579, D582). The
  programmer's version is `Array.Builder`, which since D903 is a persistent
  array: a write stores in place, allocates a new 48-byte handle and turns the
  old handle into a record of what was overwritten. Q1 says more.
- **JavaScript**: V8 collects. A builder is the same handle-and-record design.
- **BEAM**: a term cannot be written in place, so a builder is a persistent
  tree. Nothing in these questions changes the BEAM.

### What the native design has cost

Six fixes, each found by a measurement rather than a crash:

| fix | problem | size |
|---|---|---|
| D565 | a cycle among the scheduler's objects that the conservative scan kept alive | 777 MB kept |
| D592 | Boehm's heap grown by what the nursery promoted | 3.6 GB |
| D600 | an old array remembered whole instead of one slot | the barrier's scan |
| D760 | remembered slots keeping dead copies alive | 2.8–9.5 GB |
| D898 | a chunk's leftover words keeping pinned chunks | memory kept |
| D903 | builder records promoting the whole nursery | 808 MB |

Four of the six belong to the generational barrier or the conservative scan,
the two parts a counting or precise design would not have. That is the case
for asking the larger question at all.

### The measurement: the collector against an allocator that never frees

`bench/memory` compiles each program's C again with the allocator replaced.
`bumph` is a pointer bump into one arena that is never collected, with the
header word every object has today. It is the floor for any collector or
counting scheme: it frees nothing and pays nothing to free. Best of three,
wall-clock seconds, on the 9950X:

| program | node | stock (nursery + Boehm) | Boehm alone | `bumph` | stock minus `bumph` |
|---|---:|---:|---:|---:|---:|
| `map_sum` | 0.74 | 0.43 | 0.41 | 0.40 | 0.03 |
| `word_count` | 1.54 | 0.55 | 0.53 | 0.45 | 0.10 |
| `cache` | 1.11 | 0.55 | 0.61 | 0.56 | −0.01 |
| `seen` | 2.26 | 1.18 | 1.04 | 0.95 | 0.23 |
| `undo` | 2.04 | 0.77 | 0.78 | 0.25 | **0.52** |
| `records` | 0.99 | 0.40 | 0.59 | 0.30 | 0.10 |
| `self` (the C backend compiling itself) | 1.58 | 0.41 | 1.59 | 0.40 | 0.01 |
| `fmt` (`geng fmt --check` over 75 files) | 2.97 | 0.81 | 1.86 | 0.85 | −0.04 |

What it says:

- On six programs of eight the collector is within 0.1 s of the arena. On
  `cache` and `fmt` it is faster, because a 4 MB nursery stays in cache while
  the arena streams through gigabytes of fresh memory (`fmt`'s arena peaks at
  8 GB resident against 38 MB stock).
- §MM3 measured memory management at 51–84% of these programs before the
  nursery. The nursery took most of that away: `self` is 1.59 s on Boehm alone
  and 0.41 s stock.
- `undo` keeps every version of a `Dict` it updates a million times. That is
  the generational collector's worst case: everything young survives, so the
  nursery copies all of it once and Boehm then marks it. 0.52 s of its 0.77 is
  that.
- Native is 1.7–3.9× ahead of node on all eight.

So **the most that replacing the collector can win on these programs is the
right-hand column**: 0.1–0.2 s on three, nothing on four, half a second on
`undo`. Questions 3 and 4 are judged against that column.

### The other measurement: what removing the builder's handle buys

`bench/unique/unique.patch` gives the runtime an unsound mode in which every
builder write is assumed to be through the only handle: no new handle, no
record. It is what the compiler could emit if it had proved every older
handle dead (Q1). visiterm's builder screen, ms, least–most of five runs,
every checksum the same:

| input | today (D903) | handle removed | D902's budget |
|---|---:|---:|---:|
| `ls` | 157–160 | **99–104** | 124 |
| `light_cells` | 37–40 | **18** | 24 |
| `fullscreen` | 45–48 | **28–30** | 45 |
| `top_region` | 201–207 | **165–168** | 223 |
| `cup` | 132–138 | 97–100 | 56 |
| `gitlog` | 204–208 | 152–153 | 132 |
| `scrolling` | 264–270 | 220–224 | 42 |
| `bottom_small_region` | 246–257 | 173–175 | 132 |
| (five more in `m4-unique.md` §UQ3) | | | |

The budget is met on 4 inputs of 13, where today it is met on 1. On
`bench/memory`'s programs the mode changes nothing (within 0.04 s each):
they build their arrays through whole-array calls and the transients, which
already write in place.

**So the handle is visiterm's cost and not the benchmark programs'.** It is
a quarter to a half of a program that writes a builder one cell at a time,
and does not reach D902's budget alone.

## Q1 · Should the compiler prove a builder's older handle dead?

**The question.** Should the compiler find writes whose older handle is never
used again and emit a plain store for them, with no new handle and no record?
Every other write would stay D903's, which is always correct.

**Leaning: yes, but add an exchange to `Array.Builder` first** (`swap` or
`update`, below). The exchange makes visiterm's rows provable, and it makes
today's D903 builds cheaper whatever the analysis turns out to be.

### What the analysis does

A write is safe to do in place, with no record, when the handle written
through is not used afterwards on any path. In the commonest case that is
easy to see (simplified from `core`'s `Array.map`, which writes a transient):

```
mapHelp : (a -> b) -> Array a -> Int -> Builder b -> Builder b
mapHelp f array i acc =
    when Array.get i array is
        Nothing ->
            acc

        Just x ->
            mapHelp f array (i + 1) (Builder.pushLast (f x) acc)
```

`acc` is used once on each path, so after `pushLast` nothing can see the old
`acc`. Today that write allocates a handle anyway. With the proof it is a
store and a length bump.

It would be a pass over Core after the specializer and the transient pass. It
marks each write it proves, and the backends emit the store for those writes.
Where the proof fails, nothing changes: the write is D903's and correct. A
failed proof costs speed, never correctness. That matters because the
unproved mode broke `geng fmt` (below).

### Would it fire? The census

Every write to a transient or builder in the trees there are (226 sites), each
put in the first class that proves it:

| class | what it means | sites |
|---|---|---:|
| A | used once on every path: a local rule proves it | 97 |
| B | linear once the rule follows the handle through a record field, a helper or mutual recursion | 16 |
| E | linear once the rule knows how often a higher-order function calls its argument | 54 |
| C | a builder inside a builder (visiterm's rows) | 9 |
| D | really shared: an older handle used after a newer one is made | 50 |

By tree: `core` is 35 A, 5 B, 12 E and nothing else. The parser in
`compiler-common` is 13 A, 1 B, 25 E and 2 D. visiterm's `Hot.geng` is 8 B,
9 C and 1 E. The corpus holds 48 of the 50 D sites, and they are deliberate:
`builder-runs` and `builder-stale` exist to test that older handles still
read correctly.

For more than A, the rule needs three things that a plain linearity check
does not have.

**1. Reads borrow.** Almost every write reads the same handle first (simplified from
`Array.Builder.set`):

```
set : Int -> a -> Builder a -> Builder a
set index value builder =
    when actualIndex index builder is      -- reads T.length builder
        Just i -> primSet i value builder  -- then writes builder
        Nothing -> builder
```

If reading `builder` counted as a use, the write would see a second use and
prove nothing. A read that finishes before the write must borrow the handle
without consuming it. Perceus, Lean 4 and OCaml all have this rule.

**2. Folds call their function once per element, with the accumulator
threaded through.** The 54 E sites look like this:

```
String.foldl (\c acc -> Builder.pushLast (f c) acc) (Builder.empty 0) text
```

The lambda uses `acc` once, but a rule that looks only at the lambda cannot
know that `String.foldl` passes each result as the next accumulator and
drops the old one. There are two ways to know it:

- the specializer inlines the fold first (D579 already opens `Array.foldl`
  where it is called), or
- the fold's type says so, as OCaml's `once` closures do (that would be Q2).

**3. Closures that run at most once.** The parser's 25 E sites are loops like:

```
Parser.loop acc (\acc ->
    Parser.oneOf
        [ item |> Parser.map (\x -> Loop (Builder.pushLast x acc))
        , Parser.succeed (Done (Builder.toArray acc))
        ])
```

Two closures capture `acc`, but `oneOf` runs only one alternative's
continuation, so at run time `acc` is used once. The rule must know that.
`oneOf` and `loop` are `core`'s, so the fact can be written down there.

**Two static traps**, both easy to fix in the source:

- `Json.Value`'s `noElements` and `noPairs`, and about a dozen parser seeds,
  are one `Builder.empty 0` evaluated at top level. Every use shares one
  handle, so a rule calls them shared even though they are never written. A
  fresh `Builder.empty 0` at each use fixes it.
- `core` never hands a transient to user code, so everything `core` does can
  be proved inside `core`. The one exception is `String.Parser.loop`, which
  passes the user's own state back to the user, and that state may be a
  builder.

### The case that cannot be proved without an API change

visiterm's screen is a builder of row builders. Writing a cell does this:

```
row = rowAt y screen                -- the row is still in the screen
row2 = Builder.set x cell row       -- so this write has two owners
screen2 = setRow y row2 screen      -- put back in the same slot
```

While `row` is out, the screen still holds it, so `row` has two owners and no
rule proves the `set` unique. Every system that does this met the problem
first and solved it with API, not analysis:

- Lean 4's `Array.modify` swaps the element out for a placeholder, so the
  outer array lets go of it before the function runs.
- Swift's `_modify` accessors move the element out, hand it over and move it
  back.
- Clean has `replace`, which exchanges an element for a new one.

The shapes for `Array.Builder` would be:

```
update : Int -> (a -> a) -> Builder a -> Builder a
-- screen2 = Builder.update (phys y) (Builder.set x cell) screen

swap : Int -> a -> Builder a -> { old : a, builder : Builder a }
-- { old = row, builder = screen1 } = Builder.swap (phys y) blankRow screen
```

With `update`, the screen gives up the row while `f` runs, so the row has one
owner and its writes are class A. With D903 as it stands, `update` also saves
the row's put-back from recording anything, so it is faster today whatever
happens to the analysis. On JS and the BEAM it is an ordinary function.

`copyRows`, which scrolls by moving row handles within the ring, leaves one
row in two slots until a later `setRow` overwrites the vacated slot. Proving
that would need index arithmetic over the ring. A `moveWithin` that fills the
vacated slots with a value the caller names would remove the need.

### What it buys, and what it does not

- It buys the "handle removed" column in Q0 on code that writes a builder an
  element at a time: visiterm's screen, `core`'s `map`, `keepIf` and
  `mapAndFlatten` loops, the parser's loops. On `bench/memory`'s programs it
  buys nothing.
- It works the same on JS. The BEAM has no builder writes to change.
- Natively it needs Q5 answered.
- It can be fragile: a refactor that keeps the meaning can move a site out
  of what the rule proves, and the program silently gets D903's speed back.
  Since you reject compiler warnings, the way to see it would be an opt-in
  report (as D356's specializer give-ups are gated in `suites.py`), not a
  warning.

### Why a proof, not an assumption

The unsound mode breaks `geng fmt`. The parser keeps comments in a builder in
its payload:

```
Parser.updatePayload
    (\payload -> { payload | comments = Array.Builder.pushLast value payload.comments })
```

When a `backtrackable` alternative reads some comments and then fails,
`oneOf` resumes from the state before it, whose payload still holds the older
builder, and pushes onto it again. D903 makes that correct today. Written in
place, the second alternative sees the first one's comments. On `core`'s
`Bitwise.geng` the unsound mode reports "Different number of imports: 1 vs
2" where the stock build formats the file correctly. These are two of the
census's 50 D sites, and the only ones outside the corpus's tests.

### If yes

1. Add `Builder.update` (and `swap`, or `moveWithin` for `copyRows`) to
   `core`, rewrite visiterm's probe on it, and measure D903 with it.
2. Fix the shared-constant traps in `Json.Value` and the parser.
3. Write the analysis over Core, starting with A and borrowing reads, then the
   fold and `oneOf`/`loop` facts. Corpus cases for each class, including D
   cases where the analysis must refuse.
4. Measure with the copy rule of Q5 in place.

## Q2 · Should a programmer be able to write uniqueness?

**The question.** Should uniqueness be something a programmer can write in a
type, as in OCaml's modes, rather than only something the compiler infers
inside `core` (Q1)?

**Leaning: not now.** Revisit if Q1's analysis turns out to give up where a
programmer would not expect it to.

### Background

OCaml's modes ("Oxidizing OCaml with Modal Memory Management", ICFP 2024) add
three properties to values: uniqueness, affinity (a `once` closure is called
at most once) and locality. They are inferred inside a module and written
only at its interface. The collector is kept. It is the nearest precedent to
what Geng would do.

A Geng version might let a signature say that a function consumes its
builder. The syntax below is only for illustration; none is proposed:

```
pushAll : Array a -> unique Builder a -> unique Builder a
```

The checker would then refuse a caller that uses the old builder afterwards,
and inside `pushAll` the writes are in place by construction.

### What it would fix

- **Separate compilation.** Q1's analysis sees inside `core` because `core`
  is compiled with the program. A package that exposes a function taking a
  builder needs a promise at its interface, or every caller across the
  boundary falls back to D903.
- **Facts become checked promises.** Q1 knows that `String.foldl` threads its
  accumulator because `core` says so. With modes, `foldl`'s type says the
  function is called once per element, and the checker holds `core` to it.
- **Fragility becomes an error.** A refactor that breaks uniqueness fails to
  compile instead of silently getting slower.

### What it would cost

- A change to the type system, its error messages and its documentation.
  This is Geng's largest kind of change, and the refinement work (`m4-refine.md`)
  is already changing the checker.
- Programmers must learn it. Geng's audience has not asked for it.
- Its meaning per backend: on the BEAM a `unique` type changes nothing, so it
  is a promise that only native and JS use.
- Gren compatibility: D23 ended it at the fork, so this is allowed. It does
  move Geng further from Gren.

### What the literature says

Every paper names the same things that defeat inference: higher-order
functions, closures, values stored in structures, separate compilation, and
fragility. The census's classes B, E and C are exactly those. OCaml's answer
is to write a mode at the interface. Futhark's answer is to ban higher-order
use of unique values. Koka, Lean 4 and Roc answer at run time with reference
counts (Q3). Brandon et al. (OOPSLA 2026) infer borrows fully and measure
1.48× over Perceus, which suggests inference can go further than Q1 needs.

## Q3 · Should reference counting replace the collector?

**The question.** Should Geng's native runtime count references, as Koka's
Perceus does, and drop the nursery and Boehm? D557 said no on 2026-10-01; is
it time to reopen that?

**Leaning: no. D557 stands, for a new reason**: Q0's measurement leaves
counting little to win on most programs. Register `undo`'s shape, the one
where it would win, and revisit if a real program has it.

### Background: what Perceus does

The compiler inserts an increment where a value is shared and a decrement
where a reference dies. When a count reaches zero, the object is freed at
once. When a function takes apart a value whose count is 1 and builds a new
one of the same size, it reuses the memory in place:

```
map f list =
    when list is
        Cons x rest -> Cons (f x) (map f rest)   -- reuses the old cell if its count is 1
        Nil -> Nil
```

That is in-place update with no annotation and no proof: the uniqueness of
Q1, checked at run time by one comparison. Swift's copy-on-write and Lean 4's
destructive updates work the same way.

### D557's four objections, today

| D557 said | today |
|---|---|
| ties on `map_sum` | still true |
| loses to the transient on `cache` (1.7–2.1 s against 1.11, by hand in C) | still true. The transient is built (D582) |
| pays its counts on every other program | still true, and Q0 shows there is little time left to win back: on six of eight programs the collector is within 0.1 s of an arena that never frees |
| cannot free a recursive group of closures | answered: Koka lifts every local function to the top level, so a closure never captures itself and counting never meets a cycle. Geng is pure, so its other source of cycles is the scheduler's own structures (D565), which would stay traced or be freed by hand |

### What counting would remove

Q0's defect table: no write barrier, no remembered set, no pinning, no
conservative scan, no promotion. Memory comes back when a value is last
used, not at the next collection, which matters to an embedder (D7) and to
peak memory. Reuse gives in-place updates everywhere a count is 1, without
Q1's analysis.

### What it would cost

- An increment and a decrement on every share, in every program. On six of
  Q0's programs, that is cost with almost nothing left to win.
- Pauses when a large structure dies: freeing a million-node `Dict` frees a
  million nodes, one after another, unless the frees are deferred.
- Atomic counts for anything shared between threads (D897's posts from C
  threads, and a multi-threaded scheduler, which `concurrency-native.md` §N7 keeps possible), or a rule that
  keeps such values out of counting.
- The runtime and `Low` rewritten, with every primitive taught to count. It
  would be the largest change Geng's native backend has had.
- Nothing on JS or the BEAM, which keep their own collectors.

### Where it would win

`undo`: every version kept. The nursery copies what survives, so a program
whose data all survives pays to copy all of it. §MM6 measured counting at its
best there (0.69 s against the nursery's 1.51 by hand). A text editor's undo
history or an event-sourced log has this shape. visiterm's scrollback is
close: rows live long, but they are written in place through builders, not
kept as versions.

### If yes anyway

The first step would be to run §MM6's hand-written model again over today's
nursery, on all eight programs, before writing any of it.

## Q4 · Should Geng have a precise collector of its own?

**The question.** Should Geng replace Boehm, the old generation, with a
precise collector that knows where every pointer is, including on the stack?

**Leaning: register it, not now.** Q0 leaves it little time to win, and none
of the defects it would prevent is open.

### Background

Boehm is conservative: it treats any word that looks like a pointer as one.
The nursery inherits that for the stack, which is why it pins whatever the
stack may point at. A precise collector would know the stack's pointers
exactly, through a shadow stack (every function saves its pointers in a frame
the collector can walk) or stack maps from the C compiler. Geng emits C, so it
would be a shadow stack, which costs a store per pointer per call.

### What it would remove

- Pinning, and the leftover-word problem behind D898.
- False retention: a dead pointer left in a stack slot keeps nothing alive.
  §MM4 saw this when two censuses of `self` differed by a stale stack word.
- The `ANY` objects that must be scanned conservatively (D565).
- With an old generation of its own, the barrier could be a card table (Q5)
  without working around Boehm.

### What it would cost

- A collector to write and keep: marking, sweeping or compacting, the large
  object space, and threads.
- The shadow stack's cost on every call, which the arena measurement does not
  show and which would have to be measured.
- D7's embedding: a host thread calling into Geng must be found by the
  collector. Boehm does that today.

Q0's column is the most it can win, and for the old generation alone it is
less than that.

## Q5 · Must the barrier merge before more is written in place?

**The question.** Before anything writes pointers into old objects in place
more than D903 does today, should the write barrier first be made to merge
repeated writes to the same place, with a card table or a remembered set
that removes duplicates?

**Leaning: yes. Register it as the condition on Q1's native half**, and
measure on visiterm's screen once its rows are linear.

### Background

A minor collection scans only the nursery, plus the old slots known to point
into it. Those slots are the remembered set. Every write of a young pointer
into an old object adds its slot. Today the set is a list that never merges:
the same slot written 1,000 times between two collections is 1,000 entries,
each scanned and forwarded.

```
screen is old (it has survived a collection)
row is young (just made)
Builder.set y row screen     -- remembered: slot y
Builder.set y row2 screen    -- remembered again: slot y
... one entry per write until the next collection
```

### The measurement

The first form of the unsound mode wrote every pointer in place. On
visiterm's `bottom_small_region` it took **7.4 s where today's build takes
247 ms**, and `perf` put 95% of that in the nursery's `forward` (71%) and
`minor_scan` (24%), the remembered set being processed. Today's build never
meets this, because D903's epoch rule copies a builder buffer the first time
it is written after a collection (if it is under 1 MiB). The copy is young,
so writes into it need no barrier.

The second form of the mode copied whenever the buffer was not young. A
buffer over 32 KB is born old, so it was copied before every write:
`word_count` 0.55 s → 247 s, `self` 0.42 s → 24 s, `geng fmt` killed at
20 GB. The rule that works is D903's: a copy at most once per collection.

### The options

| option | how it works | cost |
|---|---|---|
| D903's copy, as today | the first write after a collection copies the buffer young | a copy of up to 1 MiB per buffer per collection |
| a remembered set that dedupes | a bit per slot, or per object, says "already remembered" | a check per write; a bitmap beside large objects |
| a card table | the heap is divided into cards (say 512 bytes); a write marks its card; a collection scans marked cards | one store per write; the collection scans whole cards |

A card table is what V8, the JVM and .NET use. It would let a large old
screen be written in place with one mark per card, with no copy and no
growing list.

### Why it matters now, not only after Q1

D903's rule writes a buffer **over 1 MiB** in place without copying, so a
pointer buffer that large already pays one remembered entry per write today.
visiterm keeps 100,000 lines a pane (D902); kept as one builder of row
handles, that is 800 KB of pointers, just under the threshold, and a larger
scrollback or a wider cell would cross it. This was not measured. It is the first thing to measure
if the answer is yes.

### What it changes for the other questions

- Q1 natively depends on it: without a merging barrier, Q1 keeps D903's copy,
  which works, at the copy's cost.
- Q3 and Q4 remove the question: counting has no barrier, and a precise
  non-moving old generation would have the card table built in.

## Q6 · How the answers fit together

| if… | then… |
|---|---|
| Q1 yes | `Builder.update`/`swap` in `core` first, then the analysis over Core; Q5 decides its native half |
| Q1 no | visiterm's core is written on D903 as it is, and §VA14.1's second item (`map`, `keepIf`, `mapAndFlatten` written as runs) is the next lever |
| Q2 yes | a type-system design survey of its own, after Q1 shows where inference gives up |
| Q3 yes | §MM6's model over today's nursery first; a native runtime rewrite after |
| Q4 yes | a collector design survey; it pairs with Q5's card table |
| Q5 yes | measure the >1 MiB case first, then a card table or deduping set, measured on visiterm's screen |

The leanings together: **keep the collector; add the exchange to
`Array.Builder`; prove builder writes unique inside `core`; make the barrier
merge before the proof writes old buffers in place.** That reaches the one
place the survey found the cost (element-at-a-time builder writes) and leaves
alone what Q0 shows is already close to its floor.

What was not measured, and would change a leaning if it came out differently:

- a real proof (the ceiling is an unsound mode, and a proof fires on fewer
  sites);
- the unsound mode on node;
- a card table or deduping remembered set;
- reference counting on today's programs (§MM6's numbers are by hand, against
  Boehm before the nursery);
- `Builder.update`/`swap` and what visiterm's rows cost through them.
