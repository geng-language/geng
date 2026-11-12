# M4 · The memory survey's five questions, explained (2026-10-25)

Status: **four answered, one widened (2026-10-25).** The survey itself is
`m4-unique.md` (geng-lang 8c2223ad); its §UQ11 asks these five questions in a
few lines each. This document gives the background, the measurements and
examples behind each one, so that each can be answered without reading the
survey first. Gilbert's answers, recorded in `m4-unique.md` §UQ12: Q1 yes
(D913), and Q1 now says how the proof would be built; Q3 no (D914); Q4
registered (D915); Q5 yes (D916). Q2 is widened to the type system as a
whole, reference counting with it, and the languages Gilbert named, and asks
again. Q7 answers why the builder is not a mutable buffer kept in C behind an
extern.

## Contents

- Q0 · The finding the questions rest on
- Q1 · Should the compiler prove a builder's older handle dead? (and the report)
- Q2 · Should Geng's types say who owns a value?
- Q3 · Should reference counting replace the collector?
- Q4 · Should Geng have a precise collector of its own?
- Q5 · Must the barrier merge before more is written in place?
- Q6 · How the answers fit together
- Q7 · Why not a mutable buffer in C, behind an extern?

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
handle dead (Q1). puritty's builder screen, ms, least–most of five runs,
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

**So the handle is puritty's cost and not the benchmark programs'.** It is
a quarter to a half of a program that writes a builder one cell at a time,
and does not reach D902's budget alone.

## Q1 · Should the compiler prove a builder's older handle dead?

**The question.** Should the compiler find writes whose older handle is never
used again and emit a plain store for them, with no new handle and no record?
Every other write would stay D903's, which is always correct.

**Answered: yes (D913), with an exchange added to `Array.Builder` first**
(`swap` or `update`, below). The exchange makes puritty's rows provable, and
it is the shape the proof needs. (This also said the exchange makes today's
D903 builds cheaper. Measured in §UQ14, it does not: level on text, 7–16%
slower on region scrolls until the proof makes its writes stores.)
"How it would be built", below, is the plan.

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
| C | a builder inside a builder (puritty's rows) | 9 |
| D | really shared: an older handle used after a newer one is made | 50 |

By tree: `core` is 35 A, 5 B, 12 E and nothing else. The parser in
`compiler-common` is 13 A, 1 B, 25 E and 2 D. puritty's `Hot.geng` is 8 B,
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

puritty's screen is a builder of row builders. Writing a cell does this:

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
owner and its writes are class A. On JS and the BEAM it is an ordinary
function.

*Corrected 2026-10-25 (`m4-unique.md` §UQ14): this said that under D903 as
it stands `update` would also be faster today. Measured, it is not. Built in
`core` as a `get`, the function and a `set`, it is level with the old shape
on puritty's text inputs, and `swap` and `moveWithin` are 7–16% slower on
the four region scrolls, since each makes two D903 writes where the old
shape made one. The exchange pays only with the proof.*

`copyRows`, which scrolls by moving row handles within the ring, leaves one
row in two slots until a later `setRow` overwrites the vacated slot. Proving
that would need index arithmetic over the ring. A `moveWithin` that fills the
vacated slots with a value the caller names would remove the need.

### What it buys, and what it does not

- It buys the "handle removed" column in Q0 on code that writes a builder an
  element at a time: puritty's screen, `core`'s `map`, `keepIf` and
  `mapAndFlatten` loops, the parser's loops. On `bench/memory`'s programs it
  buys nothing.
- It works the same on JS. The BEAM has no builder writes to change.
- Natively it needs Q5 answered.
- It can be fragile: a refactor that keeps the meaning can move a site out
  of what the rule proves, and the program silently gets D903's speed back.
  Since you reject compiler warnings, the way to see it would be an opt-in
  report (as D356's specializer give-ups are gated in `suites.py`), not a
  warning. Two examples follow.

**Fragility, example 1: a `when` rewritten as a pipeline.** This step of a
fold is proved. `acc` is used once on each branch:

```
step : Cell -> Builder Glyph -> Builder Glyph
step c acc =
    when wideParts c is
        Just { left, right } ->
            acc
                |> Builder.pushLast left
                |> Builder.pushLast right

        Nothing ->
            Builder.pushLast (draw c) acc
```

A tidy-up writes the same step as a pipeline, and the program prints the
same thing:

```
step c acc =
    wideParts c
        |> Maybe.map
            (\{ left, right } ->
                acc
                    |> Builder.pushLast left
                    |> Builder.pushLast right
            )
        |> Maybe.withDefault (Builder.pushLast (draw c) acc)
```

Geng is strict, so `Maybe.withDefault`'s argument is computed before the
call. On a wide cell, `acc` is now pushed onto twice: once for the default,
which is thrown away, and once in the lambda. The older handle really is
used after a newer one is made. That is class D, and the rule must refuse
it. D903 keeps the answer right, since the lambda's push does not see the
default's glyph. Because `step` no longer consumes `acc` in one place, its
signature says the parameter is not owned. Every call from the fold then
goes to the D903 `step`, so **every** cell pays the handle, not only the wide
ones. The output does not change. Only the time does: a program that spends
its time in such a loop, as puritty's `ls` does, goes back from 99–104 ms
to 157 (Q0). The census would report the
site as "shared: `acc`, captured by a lambda, `Render.geng` 14".

Not every refactor is this fragile. Naming the empty builder as a top-level
constant (`noGlyphs = Builder.empty 0`) makes the fold's starting handle
shared, but the first push answers a fresh handle. The loop's own call then
goes to the proved copy, so that refactor costs one unproved write a call,
not one a cell. `Json.Value`'s `noElements` is that shape, and step 2 below
fixes it anyway.

**Fragility, example 2: a fold of the program's own.** This is proved,
because the rule knows `Array.foldl` threads its accumulator once a step:

```
Array.foldl (\line acc -> Builder.pushLast (format line) acc) (Builder.empty 0) lines
```

The same loop, rewritten to stop at the first blank line through a helper
the program defines:

```
foldUntil : (a -> b -> Step b) -> b -> Array a -> b

foldUntil
    (\line acc ->
        if line == "" then
            Stop acc

        else
            Continue (Builder.pushLast (format line) acc)
    )
    (Builder.empty 0)
    lines
```

The lambda still uses `acc` once on each path. Whether `foldUntil` hands
each answer back as the next `acc` and drops the old one is a fact about
`foldUntil`'s body. The first version of the rule knows it only for the folds
the fold pass copies, so here every push falls back to D903. Class E in the
census is this case. It is how the parser's 25 E sites and `gren-format-lib`'s
`resultFoldl` look. Inferring the fact for any top-level self-recursive fold
would take this example back, but there is always a next shape: a fold
through a record field, or one passed as an argument. A type that states the
fact (Q2) is what turns the slowdown into an error.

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

### How it would be built (D913)

There are three pieces: a runtime write that is safe on any handle the
compiler says nobody else holds, a pass that decides which calls get that
write, and the API and source fixes that let the pass prove the sites that
matter. None of it is built. The design reads from `Core.Pass.Transient`
(D583) and D903's handle as they are.

**1. The runtime: a proved write checks one field first.** Each builder
primitive that writes (`tr_push`, `tr_set`, `tr_fill`, `tr_set_array`,
`tr_copy_within`, `tr_generate`, and the rest) gets a twin, appended under new
codes as D908's were: `tr_set_u` and so on. The proof says that nobody holds
*this* handle after the write. It does not say that no *older* handle on the
same buffer is alive. A write the proof could not see may already have passed
an older handle on, for example the first write onto a shared constant, or a
write in a caller's loop. That older handle reads the buffer through its
records, so a write with no record would change what it reads. D903's handle
already counts such writes: `depth` is how many handles have passed the
buffer on since it was made or last copied. So the twin is:

```
tr_set_u h i v:
    if h is frozen, or h.depth > 0, or (natively) a collection has seen h:
        h2 = a new handle owning a copy of h's items    -- depth 0, epoch now
        h becomes frozen on the old buffer              -- older handles read through h
        store v at i in h2's buffer
        answer h2
    else:
        store v at i in h's buffer
        answer h                                        -- the same handle, no record
```

The boundary answers a new handle rather than giving `h` the new buffer,
because an older handle's links end at `h`: it must go on reading the old
buffer, which nothing writes any more. After that first proved write `depth`
is 0 and the epoch is current. Every later proved write in the loop is then
the store alone, until the next minor collection, when the epoch copy
happens once (Q5's rule, with D903's 1 MiB limit). **A proved write is never
wrong after an unproved one. It costs one copy and one handle at the
boundary.** That keeps the analysis local: it must show that the
handle in hand is dead after the write, and nothing about the buffer's
history. On JavaScript the twin is the same in `Generate/CoreJS/Prim.hs`,
without the epoch. On the BEAM the twin is the plain primitive, since a
builder there is a persistent tree.

**2. The pass: D583's rule widened, then turned into copies of the callees.**
`Core.Pass.Transient` already proves linearity over Core for a `Dict`: the
version is consumed once on every path, read only before that, and named
nowhere else (`m3-fold.md` §FL10.4). The new pass, `Core.Pass.Unique`, would
run in the same place: after `Specialize`, `FoldSpec` and `Transient`, before
`mono`. It works at three levels.

- *Each name has one of two states*: **owned** (this is the only reference)
  or **shared**. A builder is owned where it is made (`empty`, `initialize`,
  `fromArray`, which copies), where a write answers it, and where it arrives
  through an owned parameter. Each use is one of three kinds:
  - a **borrow**, whose answer holds nothing of the builder (`length`, `get`).
    It must be finished before the write. Geng is strict, so a `let` whose
    value was computed before the write is finished.
  - a **consumption**: the handle a write writes through, an argument for a
    callee's owned parameter, or the answer. It is in place only when the
    name is owned and no use follows on any path.
  - anything else makes the name **shared**: captured by a lambda, stored in
    a record or constructor (until class B is taken), passed to a parameter
    that is not owned, or a top-level value. `toArray` is a consumption that
    freezes, as today.
- *Each function gets a signature*: for each builder parameter, whether the
  function consumes it (**owned**) or only reads it (**borrowed**). The
  signatures are inferred to a fixed point over the call graph, which is how
  class B's helpers and mutual recursion are taken. This is the borrow
  inference of Lean 4 and Perceus, over Geng's Core.
- *Each call site picks a copy*: where a function with an owned builder
  parameter is called with an owned name at its last use, the call goes to a
  copy of the function, `set$u`, in which the parameter is owned and the
  writes through it are the `_u` twins. Every other call is left as it is.
  This is how the `Dict` transient's twins are named and copied today
  (`setT$s…`, `Specialize.twins`), and the linker drops a copy nothing calls.
  `core`'s `Builder.set` is three lines over `primSet`, so its `$u` copy is
  the same three lines over `tr_set_u`.

Most of class E comes from passes that exist. `FoldSpec` already copies
`Array.foldl`, `indexedFoldl` and `Dict.foldl`/`foldr` into one loop per
lambda. After that, the lambda's `acc` is a loop parameter, which is class A.
`String.foldl` and `foldlGraphemes` would join its list. For `oneOf` and
`loop`, "runs one continuation" is a fact written down beside them in `core`
and read by name, as the fold pass's list of six is.

A census, `GENG_UNIQUE_CENSUS` (as `GENG_TRANSIENT_CENSUS` is), writes every
write site, whether it was proved, and if not, the use that made the handle
shared and its place in the source. That is the opt-in report the fragility
examples need.

**3. The steps.** Each is a checkpoint with the gates passing:

1. `core`: `Builder.update`, `swap` and `moveWithin`. puritty's probe is
   rewritten on them and measured on D903 alone.
2. The shared constants: `Json.Value`'s `noElements` and `noPairs` and the
   parser's seeds are made fresh at each use.
3. The `_u` twins in the three runtimes. Like D582's `dict_` primitives,
   nothing `core` exposes calls them (`prims-unreachable`).
4. The pass for class A, with borrowing reads. Corpus cases where it must
   take a site and where it must refuse: `builder-stale` and `builder-runs`
   unchanged (their 48 D sites), and a new case with the parser's
   backtracking shape, a builder in a payload that `oneOf` resumes from,
   which the unsound mode got wrong.
5. Signatures across functions (class B), then `String.foldl` in `FoldSpec`
   and the `oneOf`/`loop` facts (class E).
6. Measured: puritty's probe against Q0's "handle removed" column, and
   `bench/memory`, natively and on node.

*Amended 2026-10-25 (`m4-unique.md` §UQ14): step 1 is built and measured;
step 2 is dropped, since under the call-site copies a shared empty seed
costs only its first write; step 3 goes with steps 4–6, after D918's
survey.*

The gates that hold it:

- `run.py` on every target, `geng-c-gc` among them, which collects every 250
  allocations and so runs the epoch copy.
- `core-golden`, whose links move with the `$u` copies.
- `suites.py`, which would also record each suite's count of proved and
  unproved sites from the census, as D356 records the specializer's give-ups.
  A change that moves a site out of the proof then fails a gate rather than
  going unseen.

### The report (D917)

Gilbert, 2026-10-25: no warnings from the compiler, but an optional report
that a user asks for is fine. It may show writes in place, double uses and
quadratic behaviour. Nothing reaches the compiler's stdout or stderr unless
the user asked for the report. This amends D721 (`m3-pushlast.md` §PL21.1),
which said a user finds a quadratic by measuring, with no report on
request. Measuring stays; the report is added beside it. Three questions
decide its form.

**Should it be data a machine reads?** Yes. There are three readers, and two
of them are programs:

- `suites.py` holds each suite to its count of proved and unproved sites
  (Q1's gates). Today that would come from `GENG_UNIQUE_CENSUS`, an
  environment variable for Geng's developers. A gate that reads the report a
  user gets tests the report too.
- An editor showing it beside the code, on request, as a language server
  shows hints. A user who wants a CI check ("no new double uses in this
  module") can diff it.
- A person. They should not need the data's shape to read it.

So: **one form, data, and a reading of it for a person**, the way the
compiler's errors are already one `Report` drawn for a terminal or as
`--report=json` (`m4-refine.md` §RF26). The data is a versioned JSON
document. It is **byte-stable**: the same program gives the same bytes, in
source order, with nothing from the machine in it. That is D79's rule for
the compiler's output, and it is what makes a diff or a gate meaningful.

**Should it be keyed to Core?** No, to the source, with Core as a secondary
field. A user never sees Core, and its names are the compiler's own
(`set$u`, `foldlHelp$s1a2b3c4d`, a copy per lambda) and change with any
pass. Each entry's key is a source span, the region the compiler's errors
already carry, and the chain of uses that explains it is spans too. Core
already carries spans as far as the backends (D514's spans on inlined
bodies, `#line`s natively), so this asks nothing new of it. The Core
definition and pass go in a field for Geng's own developers and for
`geng core`'s dump to correlate with.

**What does an entry say?** What the compiler did and why, never a guess at
what it costs at run time:

| kind | says | example |
|---|---|---|
| `in-place` | this write was proved and is a store | `Render.geng:14 pushLast acc` |
| `shared` | this write keeps D903's handle, and the use that made it shared | `acc` captured by the lambda at `Render.geng:15`; the default at `Render.geng:19` is evaluated first |
| `double-use` | an older version is used after a newer one is made (class D), with both spans | the parser's backtracking, `Space.geng:107` and `:144` |
| `copy-in-loop` | a write copies the whole value, inside a loop the compiler can see | a fork of `acc` in a `Parser.loop` step |

`copy-in-loop` is as close as a static report can honestly get to
"quadratic". §PL18 found that the compiler cannot tell a loop bounded by
something small from one as long as its input. So the entry says "copies
`acc` at each step of this loop", and the user confirms with a measurement
(D721's scaling assertion). Each entry also names its target, since the same
`shared` costs a handle on native and on node and nothing on the BEAM.

**How it is asked for.** As a flag on a build, `geng make --report-memory
FILE` (the name is to be settled with the syntax, Q2), so that the report
describes the build the user made with its passes and its target, and
nothing is printed unless the flag is given. A plain-text reading is the
same flag with `-` for the file, or a `geng report` that reads the file
back. Which of the two is a detail for when it is built.

**With Q2's modes** the report changes role. A promise the user wrote is an
error when it fails, so the report covers only code without promises. For
that code, a `shared` entry can also say which promise would have caught it,
which tells the user where writing one is worth it.

## Q2 · Should Geng's types say who owns a value?

**The question, as Gilbert widened it.** Should a better type system
(uniqueness, affine or linear types, modes, multiplicities beside the
refinements Geng already has) make Geng faster? It could be something a
programmer writes, or something the compiler puts on Core for itself. Where
does reference counting fit? Geng is unpublished, so nothing is fixed:
"basically I'm interested in making Geng as fast as possible."

**Answered: yes (D918), a design survey, before Q1's pass is written.** Gilbert: the guarantees and making fragility an error are the point, since Geng should promise correctness; the syntax is fine-tuned once the design is chosen; the BEAM cannot use it, and making native (and JavaScript) better is worth that. The leaning as it was written:
Q1's analysis is the inference half of OCaml's design. Written at a
function's interface, the same states (owned, borrowed, shared, runs once)
become a mode system. The survey would choose between OCaml's modes and
Idris 2's multiplicities, measure what each removes beyond Q1, and settle
where reference counting belongs. Below are OCaml's approach as it ships,
reference counting as other languages combine it with types, the languages
Gilbert named, and what Q0 says each can buy.

### OCaml's approach: modes

Jane Street's OCaml branch, OxCaml, carries the ICFP 2024 paper ("Oxidizing
OCaml with Modal Memory Management", Lorenzen, White, Dolan, Eisenberg,
Lindley). Its documentation, read 2026-10-25 at `oxcaml.org/documentation`,
says what follows.

**A mode describes a use of a value, not its type.** `t @ local unique` is
the type `t` used at two modes. Each mode axis is a small order, and a value
can always be used at a weaker mode (a unique value as aliased, a `many` one
as `once`), never at a stronger one: "if a value is `aliased` there is no way
to get it back to mode `unique`". The axes:

| axis | modes | what it says | what it buys |
|---|---|---|---|
| locality | `global`, `local` | a local value does not escape its region, usually the function's stack frame | stack allocation: the value is never collected, never promoted, and a stack allocation never triggers a collection |
| uniqueness | `unique`, `aliased` | this is the only reference | freeing or overwriting without anyone seeing it |
| affinity | `many`, `once` | a closure is called at most once | lets a closure capture a unique value: "when a `unique` value is consumed in a closure, this closure can be invoked at most once" |
| portability, contention | `portable`, `contended` and others | which values may be shared between threads | data-race freedom (POPL 2025) |

**How a programmer meets it.**

- Modes are inferred inside a file and written in its interface, the `.mli`.
  Inference does not cross files, so a function another module calls with a
  local argument must say so there: `val free : t @ unique -> unit`.
- Values are stack-allocated by default where inference allows. Where a value
  escapes, it silently goes to the heap; `stack_` makes that an error
  instead. This is how OCaml handles Q1's fragility for locality: the silent
  fallback stays, and a programmer who cares writes the promise and gets an
  error.
- **Modes are deep.** A unique record's fields are unique. A field can opt
  out with a modality (`@@ aliased`), and a read of it is then always aliased.
- **Mode crossing.** A type with nothing in it to overwrite, such as `int`,
  is unique and `many` at any mode, so modes cost nothing on plain data.
- **Borrowing.** `borrow_ x` gives an aliased, local use of a unique `x` for
  a region (a `let`'s body, one application, one `match`). Afterwards `x` is
  unique again. These are Q1's borrowing reads, written out. A closure that
  captures `x` is not a borrow: it makes `x` aliased for good, which the
  documentation says will change.

**What it ships, and what it does not.** The uniqueness documentation says
"overwriting hasn't been implemented yet". In OxCaml today, uniqueness is a
checked guarantee used for safe APIs (freeing a resource kept outside the
heap, for example), and **the in-place update Q1 wants is the part OCaml has
not built**. The performance OxCaml ships comes from locality (stack
allocation) and from unboxed types and layouts, which keep a value in
registers or inline in its parent with no header. The collector stays. The
paper's own case study (`m4-unique.md` §UQ8) allocated over 90% less and was
not faster on that alone.

**What it would look like in Geng.** The syntax is only an illustration;
none is proposed:

```
-- a function that consumes its builder, checked at every caller
pushAll : Array a -> Builder a @unique -> Builder a @unique

-- a fold that promises to call its function once a step and thread the
-- accumulator: the fact Q1 reads by name from core, as a checked type
foldl : (a -> b @unique -> b @unique) -> b @unique -> Array a -> b @unique

-- oneOf runs one alternative's continuation
oneOf : Array (Parser c x a @once) -> Parser c x a
```

**What it would add to Q1 for Geng:**

- Q1's known facts become checked promises. `foldl`'s type says it threads
  its accumulator, and the checker holds `core` to it.
- Fragility becomes an error, but only where the programmer wrote the
  promise. Example 1 under Q1 would fail to compile if `step`'s type said
  `Builder Glyph @unique`, and would say which use is the second one.
- A package boundary. Q1 sees inside `core`'s functions, but a package that
  exposes a function taking a builder needs a promise at its interface, or
  callers across the boundary fall back to D903. A mode in a published
  signature is also something semver can check, as refinements in an
  interface are (`m4-refine.md` §RF11, §RF29).
- Locality is a lever Q1 does not have: values that never leave a function,
  allocated on the stack. How many of Geng's allocations never escape their
  function has not been measured. The nursery's bump allocation is already
  cheap, so the gain would be fewer minor collections and a smaller cache
  footprint. Q0's right-hand column bounds it: at most 0.1 s on six programs
  of eight.

### Reference counting, combined with types

Q3 asks whether counting should *replace* the collector, and its answer
stands on Q0's measurement. But every language that is functional and fast
without a tracing collector combines counting with something static, and
that combination is what Gilbert asked about.

- **Koka, Perceus** (PLDI 2021). The compiler inserts precise increments
  (`dup`) and decrements (`drop`). A **borrowed** parameter, inferred, needs
  neither. A `dup` followed by a `drop` of the same value cancels. A
  constructor that is matched with a count of 1 has its memory reused for
  the one the function builds (**reuse**), so `map` over a list the caller no
  longer holds rewrites it in place. The paper reports Koka competitive with
  C++ and ahead of OCaml, Haskell and Java on its allocation-heavy
  benchmarks; that was not measured here.
- **Koka, `fip`** (ICFP 2023, "fully in-place"). A function annotated `fip`
  is checked to allocate nothing: every constructor it builds reuses one it
  took apart. The promise is checked at compile time and fails the build. The
  uniqueness it depends on is a count of 1, checked at run time.
- **Lean 4** ("Counting Immutable Beans"). Lean is dependently typed and runs
  on counts: borrow inference, and an in-place update whenever the count is
  1 (`Array.set` writes in place). Types and proofs are erased before counts
  are inserted, so dependent types cost nothing at run time. **Lean shows
  that a dependently typed functional language can run fast without a
  tracing collector.** Its nested-container problem is Q1's rows, and its
  answer, `Array.modify`, is Q1's `update`.
- **Roc**: counts, with whole-program alias analysis (Morphic) to remove
  counts and prove updates in place.
- **Swift**: counts everywhere, copy-on-write collections, and
  `isKnownUniquelyReferenced`. Swift 5.9 added noncopyable types
  (`~Copyable`) and `consuming` and `borrowing` parameters, so ownership is
  written where it matters and counted everywhere else.
- **Rust**: affine ownership by default, borrows checked through lifetimes,
  no collector, and counting only where a programmer opts in (`Rc`, `Arc`).
  Rust's persistent data structures (the `im` crate) are built on `Rc` and
  `Arc` with `make_mut`, a copy on write when the count is over 1.

**That last point is the one for Geng.** Geng's values are immutable and
shared: a `Dict` update shares most of its tree with the version before it.
Ownership alone cannot free a node that two versions share, so a pure
language needs a tracing collector or counts for its shared part. Types
decide how small that part is. **The combination every one of these
languages reaches is uniqueness where it can be proved or written, and
counts or a collector for what is shared.** A unique value needs no count at
all, and dies at its last use. Q1 with D903 is that combination with the
collector for the shared part. Perceus with borrow inference is the same
combination with counts.

What Q0 says about the choice between them:

- **Throughput.** The collector is within 0.1 s of an arena that never frees
  on six programs of eight, so counting the shared part instead wins little
  there and adds its increments and decrements. With uniqueness exempting
  most values from counting, the added cost would be smaller than D557
  measured. How much smaller is §MM6's model run again with unique values
  uncounted, which has not been done.
- **Pauses.** Counting would trade collection pauses for pauses when a large
  structure dies. G7's measurement no longer argues for that trade: with
  D900 and D901 the longest native pause on puritty's heap is 3.0–3.7 ms at
  four panes, under the 4 ms goal (`m4-puritty.md` §VA7.7).
- **Where counting wins**: `undo`'s shape, every version kept (Q3).

### The languages Gilbert named

- **monad** (`monad-lang.org`, read 2026-10-25): "a purely functional,
  dependently typed systems programming language", alpha, compiled through
  LLVM. Its maturity page says the "affine default is enforced", but that
  the multiplicity syntax "parses everywhere now, and means nothing", that
  "compiled binaries use the Boehm conservative GC, explicitly a stopgap",
  that the compiler "still emits no `monad_retain`/`monad_release` calls
  for ordinary values", and that "deterministic freeing is blocked on linear
  types". So its collector-free goal is planned, not built. Its native
  binaries today manage memory the way Geng did before the nursery, which Q0
  measured at 1.59 s against 0.41 on the self-compile. There is nothing yet
  to measure against.
- **Dependent types, and Idris 2's quantitative type theory.** This is the
  design that joins dependent and linear types. Every binding carries a
  multiplicity: **0** (it exists only for checking and is erased at run
  time), **1** (used exactly once, linear) or **ω** (unrestricted). Dependent
  types need 0, for a length index or a proof, and in-place update needs 1.
  It is one mechanism with one checker. Geng's refinements are already
  checked and erased (`m4-refine.md`: "refinements erased after" the
  checker), so they are multiplicity 0 under another name. If Geng grows
  dependent types, multiplicities would carry erasure and uniqueness
  together, where OCaml's modes would sit beside the refinements as a
  separate system.
- **Affine types and Rust.** Affine means "used at most once", which is what
  a builder handle needs: dropping it is fine, using it twice is not. Rust
  makes affine the default for every type and copying the exception
  (`Copy`). For a pure language the default would be the other way round:
  `Int`, `String` and `Dict` stay freely shareable, and only types that are
  written in place (builders, transients, a future mutable buffer) are
  affine. That is Clean's uniqueness attribute (`*`), Swift's `~Copyable` and
  OCaml's mode crossing, and it is what Q1's analysis infers.
- **Linear Haskell**: linearity on the arrow (`a %1 -> b`) rather than on the
  type, with in-place arrays behind a scoped API. GHC does not use linearity
  to optimise, so its gain is safe APIs, not speed. That is the trap to
  avoid: types that promise uniqueness to a runtime that does not use it.

### What better types could buy Geng, against what was measured

| lever | what it removes | measured ceiling | source |
|---|---|---|---|
| uniqueness, inferred (Q1) or written | the handle and record per builder write | puritty's builder screen 1.1–2.1× faster; `bench/memory` unchanged | Q0 |
| reuse of a matched constructor under uniqueness (Perceus's reuse without counts) | allocating a node rebuilt from one taken apart | not measured; D579's transients already write `Dict` folds in place | |
| locality (stack or region allocation) | nursery allocation of values that never escape | at most Q0's right-hand column; how many values escape is not measured | Q0 |
| no tracing collector (linear plus counts) | the collector | Q0's right-hand column: 0.1–0.2 s on three programs, 0.5 s on `undo` | Q0 |
| erasure (multiplicity 0) | run-time cost of proofs and indices | refinements are already erased | `m4-refine.md` |

**What it says.** The largest measured win that types offer Geng is in-place
writing. Q1 gets most of it with no syntax, and Q0 says the collector has
little left to give. What written types add is guarantees (fragility becomes
an error), promises at interfaces, locality, and a home for dependent types'
erasure. A Rust-like design with no collector would change Geng's memory
profile and pauses more than its speed.

### What it would cost

- A change to the type system, its error messages and its documentation,
  Geng's largest kind of change, beside the refinement checker.
- Programmers must learn it, or meet it in an error from `core`'s
  signatures. OCaml's answer is inference inside a file and modes only at
  interfaces, so most code never writes one.
- Its meaning per backend: on the BEAM a unique type changes nothing, so it
  is a promise only native and JavaScript use.
- Gren compatibility: D23 ended it at the fork, so this is allowed, and it
  moves Geng further from Gren.

### If yes: the survey

Survey first, as every milestone piece starts, after Q1's pass exists so
that its census shows where inference gives up in real code:

1. A locality census over Core: how many allocations, by count and by
   bytes, never escape their function, on `bench/memory`, the self-compile
   and puritty's probe. That is the ceiling of stack allocation.
2. Q1's census after the pass is built: which unproved sites a written mode
   would turn into proved ones, and which into errors.
3. Modes or multiplicities: written beside `m4-refine.md`'s checker, with
   what each would do to Geng's error messages, `core`'s signatures and
   semver.
4. §MM6's counting model run again over today's nursery, with values the
   analysis proves unique left uncounted.

## Q3 · Should reference counting replace the collector?

**The question.** Should Geng's native runtime count references, as Koka's
Perceus does, and drop the nursery and Boehm? D557 said no on 2026-10-01; is
it time to reopen that?

**Answered: no (D914). D557 stands, for a new reason**: Q0's measurement leaves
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
history or an event-sourced log has this shape. puritty's scrollback is
close: rows live long, but they are written in place through builders, not
kept as versions.

### If yes anyway

The first step would be to run §MM6's hand-written model again over today's
nursery, on all eight programs, before writing any of it.

## Q4 · Should Geng have a precise collector of its own?

**The question.** Should Geng replace Boehm, the old generation, with a
precise collector that knows where every pointer is, including on the stack?

**Answered: registered, not now (D915).** Q0 leaves it little time to win, and none
of the defects it would prevent is open. *Measured 2026-11-11 (`m4-roots.md`):
a shadow stack costs 16–65% more instructions on Q0's programs and
puritty's, against stale words that moved what is promoted on three
programs of twelve.*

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

**Answered: yes (D916). It is the condition on Q1's native half**, and
measure on puritty's screen once its rows are linear.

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
puritty's `bottom_small_region` it took **7.4 s where today's build takes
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
puritty keeps 100,000 lines a pane (D902); kept as one builder of row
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
| Q1 no | puritty's core is written on D903 as it is, and §VA14.1's second item (`map`, `keepIf`, `mapAndFlatten` written as runs) is the next lever |
| Q2 yes | a type-system design survey of its own, after Q1 shows where inference gives up |
| Q3 yes | §MM6's model over today's nursery first; a native runtime rewrite after |
| Q4 yes | a collector design survey; it pairs with Q5's card table |
| Q5 yes | measure the >1 MiB case first, then a card table or deduping set, measured on puritty's screen |

The answers together (Q1, Q3, Q4 and Q5 answered, Q2 asked again): **keep
the collector; add the exchange to `Array.Builder`; prove builder writes
unique inside `core`; make the barrier merge before the proof writes old
buffers in place.** That reaches the one place the survey found the cost
(element-at-a-time builder writes) and leaves alone what Q0 shows is already
close to its floor. The order: Q1's steps 1–6, the twins keeping D903's copy
once a collection, so that nothing waits on Q5; Q5's measurement of a buffer
over 1 MiB beside Q1's step 6; then Q2's survey, if Gilbert says yes, with
Q1's census in hand.

What was not measured, and would change a leaning if it came out differently:

- a real proof (the ceiling is an unsound mode, and a proof fires on fewer
  sites);
- the unsound mode on node;
- a card table or deduping remembered set;
- reference counting on today's programs (§MM6's numbers are by hand, against
  Boehm before the nursery);
- `Builder.update`/`swap` and what puritty's rows cost through them;
- how many of Geng's allocations never escape their function (Q2's
  locality).

## Q7 · Why not a mutable buffer in C, behind an extern?

Gilbert asked why the survey never proposed keeping the screen as a mutable
buffer in C, changed through externs. He was not suggesting it, and it is
not proposed here. The short answer is that Geng already has that buffer,
and the handle is exactly what an extern would have to give up.

**The buffer already is C.** A builder's buffer is written by the runtime's
`tr_` primitives: C in `geng_prim.h`, with JavaScript and Erlang beside it.
A write is a store into an array, the same code an extern would run. What
D903 adds on top is the handle, which makes the buffer a value: a write
answers a new version, and the old version still reads as it was. The
handle is the whole cost Q1 is about, and the question is what can remove it
and keep the language pure. An extern can be declared two ways (`ffi.md`
F1), and neither keeps both:

- **`@extern` answers a `Task`.** Every cell write would be a task. The
  screen code would be written in `Task.andThen` instead of being a pure
  function of the bytes it is given, and each write would pay a scheduler
  step instead of a 48-byte handle. A task step has not been measured
  against a handle here.
- **`@externPure` claims the call is pure.** A buffer written in place
  behind it is not pure: two reads through the same value can answer
  different things. F1 says what follows: the optimiser may drop, merge or
  hoist a call it believes pure, "which is a miscompile". Q1's parser shows
  the same failure without any optimiser: an older state still holding the
  buffer sees the newer writes.

**What an extern would lose besides:**

- The compiler cannot see through it. There is no inlining of the store into
  the loop and no specialisation, and every cell is a call through the FFI's
  type mapping. The `tr_` primitives are emitted with the program and
  inlined.
- Three implementations (C, JavaScript, Erlang) written and kept in step by
  hand. `core`'s builder has its three in the runtimes, and the corpus holds
  them on every target.
- The collector. A buffer of rows holds Geng pointers. Kept outside the heap,
  it must be registered as a root and written through the barrier, the class
  of defect D565 and D760 were.

**Where the idea becomes right is Q2.** A pure extern over mutable C state is
sound when its argument is unique: nobody can see the old buffer, so writing
it in place is unobservable. That is how Clean did I/O (`*World`), and it is
what OxCaml's own example uses uniqueness for (`free : t @ unique -> unit`).
So if Geng's types can say "unique", a buffer in C behind an `@externPure`
taking and answering a unique value is safe. That covers a file mapped into
memory, a GPU texture or a terminal's output buffer, where the state lives
outside Geng's heap anyway. For the screen, a unique builder is the same
thing with the compiler's help, and that is Q1.
