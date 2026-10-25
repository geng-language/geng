# M4 · A builder the compiler proves unique, and Geng's memory management (survey, 2026-10-25)

Status: **survey, answered 2026-10-25 (§UQ12, D913–D916)**, except B, which
is widened and asked again in `m4-unique-questions.md` Q2. Nothing here is
built; the prototype it measures with is unsound and is kept only as a patch
(`bench/unique/`). Questions for Gilbert in §UQ11.

Governing decisions: **D5**/**D47** (Boehm is the native collector, revisitable
for performance), **D554**–**D566** (the nursery in front of it,
`m3-memory.md` §MM10–§MM14), **D557** (reference counting with reuse not taken),
**D903** (a builder is a persistent array: the older handle becomes the record
of what a write replaced, `m4-visiterm.md` §VA10), **D904** (a run in one call,
§VA11), **D907** (the builder probe measured again, §VA14).

§VA14.1's first item asked for this: the handle a builder write allocates is
39% of visiterm's `ls`, and §VA9.2's option C — the compiler proving the older
handle dead, so that a write is a store — is the only change that reaches it
and every element-at-a-time builder loop in `core`. Gilbert asked for the
survey and widened it: the work "makes me start to rethink Geng's entire memory
management approach". So the survey measures C's ceiling, asks whether a proof
would fire on the code there is, and then sets C beside the other ways Geng
could manage memory.

## UQ1 · What was asked, and what was found

| found | § |
|---|---|
| **With no handle and no record, visiterm's builder screen is 1.1–2.1× faster** and meets D902's budget on 4 inputs of 13 (`ls`, `light_cells`, `fullscreen`, `top_region`) where D907 met it on 1. It is still 1.2–5.3× over on the other nine: what is left is not the handle | UQ3 |
| **On `bench/memory`'s ten programs it changes nothing** (within 0.04 s each): none of them spends its time in builder writes | UQ3 |
| **Memory management is no longer where native time goes.** The nursery and Boehm come within 0.1 s of an arena that never frees on six of eight programs and beat it on two; `seen` pays 0.23 s, and `undo`, which keeps every version, 0.52 of its 0.77. §MM3 had it at 51–84% before the nursery. Whatever replaces the collector can win at most that column | UQ4 |
| **In place under a generational collector is not free.** A pointer written into an old buffer is a remembered slot, and the barrier does not merge them: writing in place with no copy rule took `bottom_small_region` from 247 ms to 7.4 s. A buffer over 32 KB is born old, and a rule that copies it before each write took `word_count` from 0.55 s to 247 s. What works is D903's own rule, a copy once a collection. A proof does not remove the barrier's question; it moves it | UQ5 |
| **Assuming uniqueness instead of proving it breaks `geng fmt`**: the parser's comment builder is really shared under backtracking (`Space.geng` 107, 144), and the unsound build reads `Bitwise.geng` as having one import where it has two. Today's runtime is right there; a proof must be | UQ5 |
| **A proof would fire on most of `core` with three things a plain linearity check lacks**: reads (`length`, `get`) that borrow without consuming, a fact that a fold threads its accumulator once, and closures known to run at most once (`oneOf`, `loop`). Of 226 write sites, 97 are linear to a local rule, 16 need records and helpers tracked, 54 need the fold and one-shot facts, 50 are really shared (48 of them corpus tests of persistence, 2 the parser's backtracking) and 9 — every row write in visiterm — are a builder inside a builder, which no rule proves without a change to the API | UQ6 |
| **The nested builder is the case to design for first**, as Lean 4, Swift and Hylo found: a row taken out of the screen while the screen still holds it. An exchange (`swap`, or `update i f`) turns those 9 into linear sites | UQ7 |
| **The literature's nearest precedent is OCaml's modes** (ICFP 2024): uniqueness and once-ness inferred, the collector kept. Koka's lambda-lifting answers D557's objection that RC cannot free a recursive group of closures | UQ8 |
| **The options for the rethink** are (A) a Core-level uniqueness analysis for builders and transients, no syntax, the collector kept; (B) uniqueness as a mode a programmer can write; (C) Perceus reference counting with reuse in place of the collector; (D) a precise collector of our own in place of Boehm. They are not exclusive | UQ9 |

## UQ2 · Where memory management stands

**Natively** (D5, D554–D566): a 4 MB copying nursery in 32 KB chunks in front
of Boehm as the old generation. Every object has a header word (D559); the
stack is scanned conservatively and what it points at is pinned; a barrier on
writes through transients remembers each old slot a young pointer is written
into, with no merging (D561, D600). A builder (D903) is Baker's persistent
array: a write in place allocates a 48-byte handle and turns the older handle
into the record of what it replaced, so a non-linear use is correct without
anything checking linearity. `core`'s `Dict` transient (D582) and array
transient (D578) are inserted by the compiler where a fold threads a value it
made (D579). On every program `bench/memory` has, native is ahead of node.

**On JavaScript** V8's collector does it; a builder is the same persistent
array, so the handle is allocated there too and a proof would remove it on
node as well.

**On the BEAM** a term cannot be written in place, so a builder is a
persistent tree, sound by construction and untouched by any of this. A
process's heap is its own and freed with it; D910's finding was the
allocators', not Geng's.

**What the native design has cost**, one fix each, every one found by a
measurement rather than a crash:

| | what | found as |
|---|---|---|
| D565 | an `ANY` cycle the conservative scan could not see dead | 777 MB kept |
| D592 | Boehm's heap grown by what the nursery promoted | 3.6 GB |
| D600 | an old array remembered whole | the barrier's scan |
| D760 | remembered slots keeping dead copies alive | 2.8–9.5 GB (`m3-remset.md`) |
| D898 | a chunk's leftover words | pinned chunks kept |
| D903 | a builder's records promoting the whole nursery | 808 MB, the epoch rule |

Four of the six are the generational barrier's or the conservative scan's, the
two things a precise, non-moving or counted design would not have. That is
the case for asking the larger question at all.

## UQ3 · The ceiling

**How it is measured.** `bench/unique/unique.patch` gives the runtime a mode,
`-DGENG_TR_UNIQUE`, in which every builder write is taken to be through the
only handle: it writes into the buffer the handle owns, grows or copies it only
when it has no room or is not the handle's, and answers the same handle — no
new handle, no record, no depth. It is what a compiler that had proved every
older handle dead would emit, and it is wrong wherever one is not (UQ5). The
copy rule it needs is UQ5's. The visiterm probe was built before the rule's
last form (a copy once a collection); its buffers are all under a chunk, where
the two forms do the same.

**visiterm's builder screen** (`probes/geng/core`, `Hot.geng` as D907 left it),
the same build with and without the mode, ms, least–most of five runs, every
checksum the same:

| input | D903 (sound) | unique | D902's budget |
|---|---:|---:|---:|
| `cup` | 132–138 | 97–100 | 56 |
| `gitlog` | 204–208 | 152–153 | 132 |
| `ls` | 157–160 | **99–104** | 124 |
| `cursor_motion` | 64–67 | 48–52 | 28 |
| `dense_cells` | 60–62 | 55–56 | 28 |
| `light_cells` | 37–40 | **18** | 24 |
| `scrolling` | 264–270 | 220–224 | 42 |
| `bottom_region` | 205–211 | 167–170 | 37 |
| `bottom_small_region` | 246–257 | 173–175 | 132 |
| `fullscreen` | 45–48 | **28–30** | 45 |
| `top_region` | 201–207 | **165–168** | 223 |
| `top_small_region` | 339–347 | 217–218 | 125 |
| `unicode` | 59–62 | 49–52 | 25 |

`ls` with joined pages (`PACK=points`) is 307–326 ms in the mode against 102
without: what joined pages add is `attrRuns` (22% of the run), `textPoint`,
`join` and `Bytes.Encode`, the program's own code, as §VA14 said. The builder
writes in that profile are the screen's (`regionUp`, `printAscii`), the same
in both runs.

**`bench/memory`'s programs**, best of three, s (`stock` is the program as
`geng make` makes it, `unique` the same C with the mode):

| | stock | unique |
|---|---:|---:|
| `map_sum` | 0.42 | 0.42 |
| `word_count` | 0.55 | 0.55 |
| `cache` | 0.54 | 0.54 |
| `seen` | 1.17 | 1.16 |
| `undo` | 0.77 | 0.77 |
| `records` | 0.41 | 0.37 |
| `cycle-kept` | 0.05 | 0.05 |
| `cycle-free` | 0.05 | 0.06 |
| `self` | 0.42 | 0.41 |
| `fmt` | 0.83 | wrong (UQ5) |

What it says: **the handle is visiterm's cost, and not the corpus's.** The ten
programs build `Dict`s, records and arrays through `core`'s whole-array calls
and the D579 transients, which already write in place; a builder loop an
element at a time is rare in them. Where a program does write a builder a
cell at a time, removing the handle takes a quarter to a half off. It does not
reach D902 alone.

## UQ4 · What memory management costs today

Gilbert's wider question needs this number first: how much of a native
program's time is memory management now. §MM3 measured it at 51–84% before
the nursery. `bench/memory`'s variants compile each program's C again in front
of the runtime as it was before the nursery (`-DGENG_NO_NURSERY`): `boehm` is
Boehm alone, `bump` every allocation an inline bump into one arena never
collected, `bumph` the same with the header word a copying or counting design
needs. `bumph` is the floor for any collector or counting scheme that frees
nothing late and costs nothing to free. Best of three, wall s (`self` and `fmt`
by their own clock, after reading input), on the 9950X:

| | node | stock | `boehm` | `bump` | `bumph` | stock over `bumph` |
|---|---:|---:|---:|---:|---:|---:|
| `map_sum` | 0.74 | 0.43 | 0.41 | 0.42 | 0.40 | 0.03 |
| `word_count` | 1.54 | 0.55 | 0.53 | 0.43 | 0.45 | 0.10 |
| `cache` | 1.11 | 0.55 | 0.61 | 0.52 | 0.56 | −0.01 |
| `seen` | 2.26 | 1.18 | 1.04 | 0.91 | 0.95 | 0.23 |
| `undo` | 2.04 | 0.77 | 0.78 | 0.23 | 0.25 | **0.52** |
| `records` | 0.99 | 0.40 | 0.59 | 0.27 | 0.30 | 0.10 |
| `self` | 1.58 | 0.41 | 1.59 | 0.35 | 0.40 | 0.01 |
| `fmt` | 2.97 | 0.81 | 1.86 | 0.75 | 0.85 | −0.04 |

Peak resident MB, stock against `bumph`: 35/158, 91/666, 35/240, 38/194,
565/644, 86/2568, 189/2598, 38/8030.

What it says:

- **Memory management is no longer where native time goes.** On six programs
  of eight the nursery and Boehm come within 0.1 s of an arena that never
  collects, and on `cache` and `fmt` they beat it, since a 4 MB nursery stays
  in cache and the arena streams through gigabytes of fresh pages. On `seen`
  it is 0.23 s (24%). The 51–84% of §MM3 was Boehm's allocation path, and the
  nursery took it away: `self` is 1.59 s on Boehm alone and 0.41 stock.
- **`undo` is the exception, and it is the generational worst case**: every
  version is kept, so the nursery copies everything once and Boehm then marks
  it; 0.52 s of 0.77 is that. §MM6 measured reference counting at its best
  there.
- **Native is 1.7–3.9× ahead of node on all eight.**
- So **the ceiling of replacing the collector** — with counting, a precise
  collector, or anything else — is the right-hand column on these programs:
  0.1–0.2 s on three, nothing on four, half a second on `undo`. A design that
  adds work on every share, as counting does, starts behind on the four.

## UQ5 · In place under the collector, and in place unproved

**The barrier.** The first form of the mode wrote every pointer in place. On
`bottom_small_region` it ran 7,417–7,604 ms where the sound build takes 247:
`perf` put 71% in the nursery's `forward` and 24% in `minor_scan`. A row
written into the screen's buffer once that buffer is old is a young pointer in
an old object; the barrier pushes the slot to the remembered set every time,
with no merging (`geng_remember`), and every minor collection scans and
forwards all of them. The sound build never met this: D903's epoch rule copies
an owner a collection has seen, under 1 MiB, so the buffer it writes into is
young again.

So the mode copies too, and the second form had a bug worth keeping: it copied
a pointer buffer whenever the buffer was not young. A buffer over 32 KB (a
chunk) is allocated old, so it was copied before **every** write — `word_count`
0.55 → 247 s, `self` 0.42 → 24 s, `geng fmt` killed at 20 GB, `perf` all
`memset` and Boehm marking. D903's rule, a copy at most once a collection, put
all three back (UQ3's table).

What it means for any design that writes in place — a proof, an annotation,
reference counting's reuse feeding a generational heap — is that **the barrier
has to merge**: a card table, or a remembered set that dedupes, or the copy
rule. D903's copy is the cheap answer and it costs a copy of up to 1 MiB a
collection per buffer; a card table would let a large old screen be written in
place with one mark a card. Neither is needed by a design without a moving
young generation (UQ9 C, D).

**The proof.** The mode is unsound by construction, and `geng fmt` is where it
shows. Run over a directory holding `core`'s `Bitwise.geng`, the stock build
answers that one file is unformatted; the mode answers `Different number of
imports: 1 vs 2`, its round-trip check failing on a module it parsed wrongly.
The parser keeps comments in a builder in its payload (`Space.geng` 107, 144,
`{ payload | comments = pushLast v payload.comments }`). When a
`backtrackable` alternative chomps comments and fails, `oneOfHelp` resumes
from the state before it, whose payload holds the older builder, and pushes
onto it again. D903 makes that right today; written in place, the second
alternative sees the first's comments. Any rule the compiler uses must refuse
this site, and the census (UQ6) says it is the only real sharing outside the
corpus's tests of persistence.

## UQ6 · Would a proof fire

A census of every write to an array transient or a builder in the trees there
are (`T.push`, `set`, `fill`, `copyWithin`, `generate`, `Builder.pushLast`,
`append`, `set`, `setMany`, `fill`, `copyWithin`; `Bytes.Transient` is the same
pattern and all A or B), each site put in the first class that proves it:

- **A** — linear by a local rule: the handle is used once on every path.
- **B** — linear once the rule follows it through a record field, a helper or
  mutual recursion.
- **C** — a builder inside a builder: an element taken out while the outer one
  still holds it.
- **D** — really shared: an older handle is used after a newer one is made.
- **E** — linear once the rule knows a higher-order function calls its
  argument a known number of times: a fold threads its accumulator once,
  `oneOf` runs at most one alternative's continuation, `loop` calls its
  callback once a state.

| | sites | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|---:|
| `core` | 52 | 35 | 5 | 0 | 0 | 12 |
| `packages/*` | 18 | 7 | 1 | 0 | 0 | 10 |
| `compiler-common`'s parser | 41 | 13 | 1 | 0 | 2 | 25 |
| `corpus/accept` | 97 | 42 | 1 | 0 | 48 | 6 |
| visiterm's `Hot.geng` | 18 | 0 | 8 | 9 | 0 | 1 |
| **all** | **226** | **97** | **16** | **9** | **50** | **54** |

What the classes need of a rule:

- **Reads must borrow.** Nearly every write reads the same handle first:
  `Builder.set` calls `actualIndex`, which calls `T.length`; `fill`,
  `copyWithin` and `setMany` read the length; `mergeRuns` reads one transient
  while it writes another. A rule that counts a read as a use proves almost
  nothing. Perceus, Lean and OCaml all have this: a borrowed parameter.
- **E is a fact about `core`'s higher-order functions.** `Dict.foldl`,
  `String.foldl`, `Array.foldl` and `foldlGraphemes` thread the accumulator
  once; `oneOf` and `loop` call one continuation. Either the specializer
  inlines them first (D579 already opens `Array.foldl` where it is called), or
  the functions carry the fact in their types, as OCaml's `once` closures do.
  25 of the parser's 41 sites are `\x -> Loop (pushLast x acc)` beside a
  sibling alternative that captures the same `acc`.
- **Shared constants are a static trap.** `Json.Value`'s `noElements` and
  `noPairs` and about a dozen parser seeds are one `Builder.empty 0` evaluated
  at top level, so every use shares one handle. At run time they are never
  written (a tag says so) or copy nothing; a rule cannot see that. A fresh
  `empty` at each use removes it.
- **`core` never hands a transient to user code**, so everything `core` does
  could be proved inside `core` with no surface change. `String.Parser.loop`
  passes the user's own state back, which may be a builder; that is the user's.
- **D is right as it is.** The corpus's 48 are `builder-runs` and
  `builder-stale` asserting persistence, which D903 exists to keep; the
  parser's 2 are UQ5's. A rule falls back to D903 there.

## UQ7 · The nested builder

visiterm's screen is a builder of row builders. Every row write takes the row
out (`rowAt t.y t.screen`), writes it and puts it back (`setRow`), and while
it is out the screen still holds it, so the row has two owners and no rule
proves it unique. `copyRows` leaves one row in two slots for a moment, dead
only because a later `setRow` overwrites the vacated slot; proving that is
index arithmetic over the ring.

Everyone who has done this met it first:

- **Lean 4** ("Counting Immutable Beans"): `Array.modify` swaps the element
  out for a placeholder (`box 0`), so the outer array drops its reference
  before the function runs, and puts the result back.
- **Swift**: `_modify` accessors move the element out, yield it, and move it
  back.
- **Hylo**: mutable value semantics, where a projection is the only access
  while it lives.
- **Clean**: `replace`, an exchange of an element for a new one.

So the shapes that turn Hot.geng's nine C sites into linear ones are API, not
analysis: `Builder.swap i x b` answering the old element and the builder,
`Builder.update i f b` running `f` on an element the builder has given up, and
for `copyRows` a `moveWithin` that leaves the vacated slots a value the caller
names. On BEAM and JS these are ordinary functions. They are worth having
whatever the rest decides, since they make D903's sound build write a row in
place too.

## UQ8 · The literature

| system | what it does | what it says for Geng |
|---|---|---|
| **Koka / Perceus** (PLDI 2021) | precise RC inserted by the compiler, reuse of a cell whose count is 1, borrowed parameters | reuse is in-place update with no annotation; **every local function is lambda-lifted**, so a closure never closes over itself and RC never meets a cycle — D557's objection answered |
| Koka `fip` (ICFP 2023), frame-limited reuse (ICFP 2022) | a checked promise that a function allocates nothing | an annotation that fails the build, not a warning |
| **Lean 4** ("Counting Immutable Beans") | RC with borrow inference; destructive update when the count is 1 | the nested-container problem and `Array.modify`'s swap (UQ7) |
| Roc | RC; Morphic alias analysis; lambda sets defunctionalized (PLDI 2023) | alias analysis over the whole program, which needs it whole |
| Clean | uniqueness types, `*` on a type | the oldest; `replace` for nested |
| Futhark | `*` consumes a parameter; higher-order use banned | the restriction that keeps it decidable |
| Linear Haskell, Rust, Austral | linear or affine types in the surface | a programmer's annotation, which Geng's audience has not asked for |
| Hylo | mutable value semantics | no aliasing at all, so no question to answer |
| Swift | COW, `isKnownUniquelyReferenced`, `_modify` | runtime uniqueness by count, which RC gives for free |
| **OCaml modes** (ICFP 2024, "Oxidizing OCaml") | uniqueness, affinity (`once` closures) and locality as modes, inferred except at module interfaces; **the collector kept** | the nearest model: the fold and one-shot facts of UQ6 are its `once`. Its ocamldep case allocated over 90% less, and alone was not faster |
| Brandon et al. (OOPSLA 2026) | borrows with lifetimes inferred fully | 1.48× geomean over Perceus |
| BEAM | no mutation of terms but a binary's append | nothing to do there |

What defeats inference, in every paper: higher-order functions, closures,
values stored in structures, separate compilation, and fragility (a refactor
that keeps meaning moves a site out of what the rule proves). UQ6's classes
are those, by count.

## UQ9 · The options

**A · A uniqueness analysis over Core, for builders and transients.** No
syntax. A pass after the specializer (D575) and the transient pass (D582)
marks a write whose older handle is dead on every path — reads borrowing,
folds and `oneOf`/`loop` known by their definitions in `core` — and the
backends emit the store for it; every other write stays D903's. `core` is
almost all of the payoff (UQ6) and never exposes a transient. Natively it
needs UQ5's copy rule kept, or a card table. JS gains the same; the BEAM is
untouched. *Cost*: a pass and its corpus cases, the fall-back already built.
*What it buys*: UQ3's column, on the programs that write a builder an element
at a time; nothing on the ten.

**B · Uniqueness as a mode a programmer writes.** OCaml's model: inferred
inside a module, written at its interface, so that a package can say a
function consumes its builder and a caller's use is checked. Fixes A's
separate-compilation hole and makes the fold and one-shot facts checked
promises instead of known definitions. *Cost*: a type-system change, the
error messages, and Gren compatibility (D23 ended it at the fork, so allowed).
Worth it only if A's fragility shows in real code.

**C · Reference counting with reuse in place of the collector** (Perceus).
D557 measured it by hand: level on `map_sum`, behind the transient on `cache`
(1.7–2.1 s against 1.11), ahead on `undo` (0.69 against the nursery's 1.51),
and refused it for its counts everywhere, recursive closures, and reopening
D5. Since then: Koka's lambda-lifting removes the closure cycle (Geng is pure;
its other cycle source is the scheduler's own `ANY` structures, D565, which
would stay traced or be freed by hand). What it would remove is UQ2's table:
no barrier, no remembered set, no pinning, no conservative scan, no promotion,
memory returned when last used, and in-place update wherever a count is 1 —
the uniqueness of this survey, at run time, with no proof. What it would cost:
an increment and decrement on every share, on programs where UQ4 leaves
the collector little to lose, drop cascades that pause in proportion to
what dies, atomic counts for anything shared between threads (D897's posts),
the runtime and `Low` rewritten, and nothing on JS or the BEAM. *Cost*: the
largest. Answering D557 needs §MM6's model run again over today's nursery.

**D · A precise collector of our own in place of Boehm.** Keeps generational
collection, removes the conservative scan and pinning (D565, D898), and lets
the old generation's barrier be a card table. Orthogonal to A; a large runtime
change with no language change. Not surveyed here beyond naming it.

**E · Nothing in memory management now.** §VA14.1's items 2 and 3: `core`'s
`map`, `keepIf` and `mapAndFlatten` as runs, and visiterm's core started on
D903 with D902 as its exit bar.

## UQ10 · What was not measured

- A proof. The ceiling is an unsound mode; a real analysis fires on fewer
  sites (UQ6) and its fallback costs what D903 costs.
- The mode on node, where the handle is a JS object and V8's scavenger is the
  barrier.
- A card table or a deduplicating remembered set.
- Reference counting on today's programs: §MM6's numbers are by hand over
  `Dict` in C, against Boehm before the nursery.
- UQ7's `swap` and `update`, and what Hot.geng's rows cost written through
  them.

## UQ11 · For Gilbert

`m4-unique-questions.md` explains each question with its background,
measurements and examples.

1. **A, the Core-level analysis, as the next piece, with UQ7's exchange in
   `core` first.** *Leaning: yes, but after the exchange*: `swap`/`update`
   make visiterm's rows linear and D903 cheaper whatever the analysis
   becomes, and the analysis is worth building only on the shape the rows
   will have.
2. **B, uniqueness in the surface.** *Leaning: not now*; revisit if A's
   fallback fires where a programmer would not expect it.
3. **C, reference counting.** *Leaning: no; D557 stands, on a new reason.*
   Its old objections were partly answered (Koka's lambda-lifting), but UQ4
   takes its ground away: the collector is within 0.1 s of an arena that
   never frees on six programs, so counting's increments and decrements are
   a cost with nothing left to win there, and it gives nothing on JS or the
   BEAM. Its one clear win is `undo`'s shape, a long history kept; register
   that shape, and revisit if a real program has it.
4. **D, a precise collector.** *Leaning: registered, not now.* UQ4 leaves
   it little time to win; its case is the defects of UQ2's table (the
   conservative scan, pinning), and none of those is open.
5. **The barrier merges** (UQ5) — a card table or a deduplicating remembered
   set before anything writes old objects in place more than D903 does.
   *Leaning: register it as the condition on A's native half, measured on
   visiterm's screen once the rows are linear.*

## UQ12 · Gilbert's answers (2026-10-25)

`m4-unique-questions.md` explains each question; its Q1 now says how the
proof would be built and Q7 answers a question Gilbert asked beside them.

- **D913 · A, the analysis over Core, is built, with UQ7's exchange first.**
  Its plan is `m4-unique-questions.md` Q1, "How it would be built": `_u`
  twins of the builder's writing primitives that, when the handle's `depth`
  says older handles may read the buffer or a collection has seen it, copy
  once into a new handle and leave the old one frozen, and otherwise store
  and answer the same handle; `Core.Pass.Unique`,
  D583's rule widened to owned, borrowed and shared names, signatures
  inferred over the call graph and `$u` copies of the callees at a last use;
  `GENG_UNIQUE_CENSUS`, held per suite by `suites.py`. Gilbert asked for an
  example of a refactor that silently loses the proof; Q1 has one (a `when`
  rewritten as `Maybe.map` and `withDefault`, which under strict evaluation
  really does use the handle twice).
- **B is widened, not answered.** Gilbert is open to a change in the type
  system, usable by a programmer or put on Core by the compiler, and to
  reference counting, with speed the aim: Geng is unpublished and anything
  may change. Q2 now sets out OxCaml's modes as shipped (in-place
  overwriting not yet implemented there), counting combined with types
  (Perceus, `fip`, Lean 4, Roc, Swift, Rust), monad, Idris 2's
  multiplicities and Linear Haskell, against Q0's measurements, and leans
  to a design survey once A's pass and census exist.
- **D914 · C, reference counting in place of the collector: no.** D557
  stands, on UQ4's reason: the collector is within 0.1 s of an arena that
  never frees on six programs of eight. `undo`'s shape stays registered.
- **D915 · D, a precise collector: registered, not now.**
- **D916 · The barrier merges** (a card table or a deduplicating remembered
  set) before anything writes old buffers in place more than D903's copy
  once a collection allows. A's twins keep that copy, so A does not wait on
  it; the first measurement is a pointer buffer over 1 MiB, which D903
  already writes in place with an entry a write.

## UQ13 · Gilbert's second answers (2026-10-25)

- **D917 · A report on request, never a warning** (amends D721, which had
  "no report on request"). A user who asks gets a report of writes in
  place, double uses and copies in a loop; nothing reaches the compiler's
  stdout or stderr otherwise. `m4-unique-questions.md` Q1, "The report",
  leans on its form: versioned, byte-stable JSON keyed by source spans, with
  Core as a secondary field, a plain-text reading of the same data, and a
  flag on a build. The form is settled when D913's pass is built, since
  that is the first thing to fill it.
- **D918 · B is surveyed: Geng's types may say who owns a value.** The point
  is the guarantee: a promise the programmer writes is checked, and
  fragility becomes an error rather than a silent slowdown, since Geng
  should promise correctness. Syntax comes after the design. The BEAM gains
  nothing, and native and JavaScript gaining is worth that. The survey is
  `m4-unique-questions.md` Q2's "If yes" list, in a document of its own.
- **D919 · The order.** D913's steps 1–3 (the exchange in `core`, the
  shared constants made fresh, the `_u` twins), which any design needs,
  come first; then D918's survey; then D913's pass (steps 4–6), written as
  the inference half of whatever the survey chooses, so that it is not
  written twice. The survey's item 2, Q1's census on real code, is then
  taken from a census-only prototype of the pass, as `m3-pushlast.md` took
  its census from a patch.
  *Amended by §UQ14: step 2 is dropped and step 3 goes with the pass, so
  the survey follows step 1.*

## UQ14 · D913's first step: the exchange in `core`, measured (2026-10-25)

`core` gains three functions in `Array.Builder`, written in Geng over the
transient's existing primitives, so they are the same on every target:

- `update i f b`: the element at `i` replaced by `f` of it (a `get`, `f` and
  a `set`). Out of bounds, the builder as it was and `f` not called.
- `swap i x b`: `x` put at `i`, answering `{ old : Maybe a, builder }`.
- `moveWithin at from to vacated b`: `copyWithin`, then a `fill` of the
  source slots it did not copy over with `vacated`, so each moved element is
  in one place.

`core`'s suite is 961 (948): thirteen tests, and the three joined to the
fuzz that checks every older builder of a chain of writes against the same
writes on an `Array`. It passes on node, natively and on the BEAM.

**visiterm's builder probe rewritten on them** (visiterm `probes/geng/core`).
A row is written through `update`; `decodeRun`, which answers more than the
row, takes it out with `swap` and puts it back with `set`; a run of rows
moves with `moveWithin`, a one-row move with `swap` and `set`, and the row a
scroll turns to the bottom is taken with `swap`. The placeholder is one
top-level empty row that nothing writes. All thirteen inputs leave the
screen, pages and checksum as they were. On the 9950X, five runs, least and
most, ms, the same `core` and fork (`4afee030`) for both:

| input | before | on the exchange | runs of rows by `copyWithin` |
|---|---:|---:|---:|
| `cup` | 131–152 | 129–132 | |
| `gitlog` | 204–208 | 203–206 | |
| `ls` | 154–160 | 155–158 | |
| vte-cursor_motion | 63–64 | 62–66 | |
| vte-dense_cells | 60–62 | 61–63 | |
| vte-light_cells | 37–39 | 37–40 | |
| vte-scrolling | 263–267 | 264–270 | |
| vte-scrolling_bottom_region | 204–217 | 221–226 | 219–222 |
| vte-scrolling_bottom_small_region | 245–251 | 264–269 | 246–251 |
| vte-scrolling_fullscreen | 47–49 | 45–48 | |
| vte-scrolling_top_region | 198–209 | 231–236 | 229–231 |
| vte-scrolling_top_small_region | 333–337 | 389–391 | 364–369 |
| vte-unicode | 59–61 | 59–60 | |

What it says:

- **On the text inputs the exchange is level.** `update` is the `get` and
  `set` the old shape made, so under D903 it costs the same.
- **On the four region scrolls it is 7–16% slower**, and `top_region`, which
  met D902's budget (223), is now just over it at 231–236. The last column puts
  `copyWithin` back for runs of rows and keeps the rest: `moveWithin`'s fill
  is all of `bottom_small_region`'s loss and a third of
  `top_small_region`'s; the rest is a one-row move made with `swap` and
  `set`, two D903 writes where `get` and `set` were one.
- So UQ7's statement that the exchange makes D903's sound build cheaper
  whatever the rest decides is wrong; `m4-unique-questions.md` says so where
  it repeated it. **The exchange pays only with the proof**, which makes
  both of its writes stores. visiterm's probe stays on it, since it is the
  shape the proof is built for, and these numbers are its cost until then.

**Steps 2 and 3, looked at again before they were done:**

- **Step 2, the shared empty builders, is dropped.** Under the call-site
  copies of Q1's plan, a shared seed costs its first write only, and the
  first write onto an empty builder allocates a buffer whatever proves it.
  Making `Json.Value`'s `noElements` and `noPairs` fresh at each use would
  add an allocation at each reset in its `run`, which hands them on at steps
  that never write them. Read from the code, not measured.
- **Step 3, the `_u` twins, moves to go with the pass.** Nothing can call
  them until the pass exists, so built now they could not be tested. D919's
  order becomes: this step; D918's survey; then D913's twins, pass, census
  and measurement together.

**The gates** (fifteen, fmt-fuzz not run: no syntax change). `refine`'s
`corpus/refine/core` report has twenty new goals, every one proved, and the
rest of `Array/Builder.geng`'s lines moved; `core-golden` (and `fmt`, which
compares against it) moved `Array.Builder`'s digests alone; the wire report
counts the new Core; `suites` holds `core` at 961. `scaling` flagged
`library/dict-ops` on the BEAM (`any` at 4,000: inf, 7.43 against 7), which
this change does not touch. Run again, the series fails on most runs whichever
`core` is built (with this change: `build` once in three; with `core` at
HEAD: `update`, `build`, then `build` and `update`), each time an operation
whose first step is "inf", a count at 1,000 at or below the empty program's.
Registered. The other eleven pass, `run` with 57 recorded diverges.

