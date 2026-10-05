# M3 · Updating in place: a survey (D518)

Status: **survey, written 2026-10-04, before any pass or `core` change; the
transient built 2026-10-05 over D575's pass (`m3-fold.md` §FL10, §IP10).** This
is §NA33.2's survey (`m3-native.md`) of D518's first case, a `Dict` threaded
through a loop and updated in place through a transient the compiler inserts.
D556 (`m3-memory.md` §MM10) put it after the nursery and asked for the nursery
as its baseline, not Boehm. Every figure was measured on Linux 6.8.0, on an
AMD Ryzen 7 8845HS (16 threads), natively under clang 21.1.8 at `-O2` with
Boehm 8.2.12 and the nursery as D561–D566 left it, and on node v22.23.2. The
fork was at `76187196` and `core` at `3781668`. The prototype is in
`bench/memory/transient/`. As with the other surveys, these sections stay as
written when the work lands below them.

Governing decisions: **D518** (update in place where a backend can mutate),
**D556** (this survey, after the nursery), **D557** (reference counting with
reuse not taken), **D561**–**D563** (the nursery, kept), `core.md` **C7** (no
complexity contract from reuse), **D240** (`Array`'s transient), and
`concurrency-native.md` §N7.1 (a transient carries its owning thread).

---

## IP1 · What was asked, and what was found

§NA33.2 asks five things. What each answer is:

| asked | found | § |
|---|---|---|
| 1. Would the analysis fire where it matters? | **In three loops of the four small programs, and in 0.31% of the self-compile's bytes.** What stops it is mostly not the escape rule: **no fold is ever specialised on its lambda**, so `word_count`'s `Array.foldl` and every `Array.foldl (\x d -> Dict.set …)` in the self-compile is a call through a pointer, invisible to a loop analysis. `geng fmt` makes 5.5 KB of `Dict` in all. And the self-compile's largest `Dict` site, 45% of its `Dict` bytes, is `Set.union` the wrong way round, which a two-line change in `core-wire` takes from 81.6 MB to 0.3 | IP2 |
| 2. A hand-written prototype: the ceiling | **Over the nursery, the transient takes `map_sum` from 1.01–1.06 s to 0.62–0.68, `word_count` from 1.09–1.11 to 0.72–0.73 and `cache` from 2.34 to 0.93**, the last under §MM3's arena that never collects (1.64), since it allocates almost nothing; on node, 1.47 → 1.11, 2.69 → 2.12 and 4.33 → 1.85 | IP3 |
| 3. What the owner costs every other `Dict` | **Nothing measurable where it lives in the colour's spare bits** (natively) or **is a property only a transient's nodes have** (node). As a word of its own it costs `map_sum` 7% and `cache` 10% natively, where a node has no hole to keep it in; as a property on every node, 2–5% on node. Natively the owner has 31 bits and **must not wrap** | IP4 |
| 4. Beside reference counting | D557 closed reference counting; beside the **nursery** instead, the transient moves the same three rows further, and none of the others | IP5 |
| 5. Other patterns D518 admits | **`Array.set` has no live call site** in either large program. Their array bytes (25% of the self-compile's, 31% of `geng fmt`'s) are pushes, 87% and 60% of them, mostly into arrays held in a record or `Result` accumulator of a fold: the same two walls as question 1, plus a record | IP6 |

---

## IP2 · Whether the analysis would fire

Counted on the Core the passes leave (`GENG_DUMP_PASSED`: specialize, mono,
inline, float, mutual, case, tailcall), each loop checked against the emitted
C. The bytes are the census of §MM4 again, with `census/mem2.c` charging an
allocation inside any `core` `Dict` or `Set` function to the first frame
outside them, so that `Dict.balance`'s bytes land on the loop that called
`set`. Its totals equal `run.py census`'s (the self-compile 2,875 MB in 66.59 M
allocations, `geng fmt` 6,591 MB in 228.13 M). The scripts are in
`bench/memory/transient/census/`.

The rule applied, by reading: a loop qualifies when its `Dict` variable is
handed at each back edge only what `set`, `insert`, `update` or `remove` made
of it, and is used nowhere else after the update.

| program | loops threading a `Dict` | qualify as compiled | why the others do not |
|---|---|---|---|
| `map_sum` | 1 | 1 (`fill`) | |
| `word_count` | 1 | 0 | `Array.foldl`'s lambda is not inlined: the loop is `core`'s shared `foldlHelp$kPP`, which `String.join` also uses, calling the lambda through a pointer, its accumulator typed `P` |
| `cache` | 2 | 2 (`build`, `churn`) | (`churn`'s dict comes from `build`; the owner is what makes that safe) |
| `undo` | 1 | 0 | `changed` goes into the `Version` record as well as to the next iteration |
| `self` | 6 tail loops with a `Dict` or `Set` parameter; 46 updates in `Array.foldl`-family lambdas; 39 in bodies with no loop | 2 (`diagnoseFields`, `walkComponent`) | below |
| `fmt` | none that run | | `opCharSet` is 15 `Set.set`s in a row in a constant; `reservedWords` one `Set.fromArray` |

The self-compile's `Dict` bytes, 180.1 MB or 6.3% of all it allocates, by
what stands in the way:

| | MB | of `Dict` bytes | of all bytes |
|---|---:|---:|---:|
| qualifies as compiled | 8.98 | 5.0% | 0.31% |
| a fold's lambda with the dict bare: qualifies if the fold were specialised on its lambda | 11.04 | 6.1% | 0.38% |
| the update is itself `Set.union`, `fromArray` or `diff`: a second fold through a pointer | 12.59 | 7.0% | 0.44% |
| the dict in a record accumulator, as well as a fold through a pointer | 58.14 | 32.3% | 2.02% |
| the old version used after the update, captured by a closure, or no loop | 6.58 | 3.7% | 0.23% |
| `Link.collectComponents`' `Set.union` | 81.56 | 45.3% | 2.84% |
| reads (`keys`, `values`) | 1.17 | 0.6% | 0.04% |

What this says:

- **The escape rule is the smaller wall.** Of the self-compile's `Dict` bytes,
  3.7% are a version really kept. What hides the rest is that a fold's
  lambda is never specialised: `Array.foldl`, `indexedFoldl`, `foldr` and
  `Dict.foldl` are copied by representation only (`foldlHelp$kPP`,
  `Dict.foldl$kPPU`), and all 163 `foldlHelp` calls in the self-compile go
  through a function pointer. The idiom `Array.foldl (\x d -> Dict.set k x d)
  Dict.empty xs`, and `word_count` itself, are loops no analysis of loops can
  see until a fold is cloned for its lambda. A third of the bytes then also
  need the analysis to follow a dict through a record accumulator (`Ctx`'s
  `locals`, `Print.collect`'s eleven-field `Found`, `Link.bothRefs`'
  `{ globals, ctors, fields }`).
- **`union` is one of those folds.** `core`'s `union t1 t2 = foldl set t2 t1`
  walks its first argument and sets each key into its second.
  `Link.collectComponents` (`core-wire` `Link.geng`, the `Set.union seen
  (Set.fromArray reachedFrom)` once per component) so re-inserts the whole of
  `seen`, which grows, into a set of one component: quadratic in the program's
  size. A transient on `seen` would not touch it. With the two arguments
  swapped there and at `walk` (`Set.union`, unlike `Dict.union`, does not care
  which side wins), in a scratch copy of `core-wire`, the first site goes from
  81.56 MB to 0.28 and the second from 2.73 to 0.29; the self-compile's `Dict`
  bytes from 180.1 MB to 96.4, its total from 2,874.7 to 2,791.0, its output
  the same, and its time from 0.81–0.84 s to 0.79–0.81 (three interleaved runs
  each). `Link.bothRefs`, the next 28%, unions into the constant `noRefs`
  through a fold, a record and `union`'s own fold.
- **`update` reads the old dict again** on its `Unchanged` path (it answers
  it) and its `Removed` path (`removeHelp` on it). The prototype's `update`
  keeps both: an owned path is untouched until `alter` has answered.

The six tail loops in the self-compile:

| loop | MB | qualifies | |
|---|---:|---|---|
| `Link.collectComponents` | 81.56 | no | `seen` goes to `walkComponent` before the update, and the bytes are `union`'s inserts into the new set, not writes to `seen` |
| `Link.walk` | 2.73 (+0.52) | no | `seen` is captured by a `Set.keepIf` lambda before the update; `union` the same way round |
| `Link.walkFinish` | 0.33 | no | `seen` is captured by an `Array.keepIf` lambda before `Set.set` |
| `Link.walkComponent` | 0.26 | yes | |
| `protobuf` `Decode.diagnoseFields` | 8.72 | yes | starts from `Dict.empty`; read only by `placement`, whose result cannot hold it |
| `Print.closeApplies` | 0.02 | no | `Dict.count applies` after the update |

Which loops qualify, and that `walkComponent`'s and `placement`'s results
cannot hold the dict, were decided by reading; every byte was measured.

## IP3 · The prototype: a transient by hand, over the emitted code

`bench/memory/transient/` takes each `Dict` program's own emitted code, C
and JavaScript, and replaces its loop's `Dict.set` or `Dict.update` with an
in-place twin, which is what a pass and `core` together would emit. Nothing
in the compiler changed. `dict_t.h` and `dict_t.js` are `core`'s `setHelp`,
`balance`, `set`, `updateHelp` and `update` case for case, each
`node c k v l r` replaced by a reuse of the node the case took apart:

- **An owner per loop.** The loop's function is wrapped in an entry that takes
  a fresh owner from a counter and an exit that puts back the one before it,
  so an owner is never handed out twice (natively until the counter wraps,
  §IP4). The persistent result leaves the loop as it is; nothing is done to
  its nodes at the exit.
- **First touch copies, then writes.** A node whose owner is the running
  loop's is written in place. Any other, a persistent node's owner being 0,
  is copied once, the copy stamped with the loop's owner. That is §NA33.1's
  second way, Clojure's editable nodes.
- **Each reused node keeps its own key and value.** `balance`'s rotations
  rebuild three nodes from the three they took apart, and every one of them
  can be the node it was, with its colour and children rewritten. So only
  colours, children and, at an equal key, the value are ever written.
- **A child that comes back as the same pointer is not written**, and a node
  whose children did not move is answered as it is. A `set` into a path the
  loop already owns walks it and writes only at the bottom.
- **`update` answers the node or one of two sentinels** where `core` answers
  `Updated`, which allocates `Changed n` on every level of the path. The
  closure `alter` is called as before, with the `Just` it is called with.
- **Natively, the owner is in the colour field's spare bits** (colour | owner
  << 1); the backend gives `NColor` a 32-bit field of which one bit is used.
  On JavaScript it is a property `o`.
- **The nursery's barrier** follows each pointer written into a node
  (`geng_write_barrier`), since a node the loop owns may have been promoted
  while the loop ran, and is then written with a young child. It is what
  keeps a node owned across minor collections: the first touch copies it
  once for the loop, not once per collection.

A removal falls back to a crash in the prototype; none of the three programs
removes. `word_count`'s owner is held over the whole of `wordCount`, since its
fold's closure is a call through a pointer (§IP2) and the patch can put an
owner only around a function.

**Sound as written.** `bench/memory/transient/check.js` builds a `Dict` of
2,000 keys in one loop, then runs two more loops from it (3,000 `set`s of new
and old keys, 3,000 `update`s), and checks that the first is unchanged, that
all three keep the red-black invariants, and that the `set`s' result equals a
model's. It passes. `run.py time` holds every answer below to node's.

### What it wins

`bench/memory/run.py time --runs 5` (best of five by wall time), after
`transient/patch.py`. `stock` is the program as `geng make` builds it, with the
nursery; `transient` is the same with the loop patched. `boehm` and
`transient-nn` are each of those built with `-DGENG_NO_NURSERY`, Boehm alone.

| s | node | node, transient | stock | transient | minors, stock → transient | promoted MB | boehm | transient-nn | `bump` (§MM3) |
|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| `map_sum` | 1.47 | **1.11** | 1.03 | **0.62** | 775 → 62 | 143 → 141 | 1.41 | 0.66 | 0.67 |
| `word_count` | 2.69 | **2.12** | 1.11 | **0.72** | 944 → 139 | 304 → 146 | 2.53 | 0.82 | 0.82 |
| `cache` | 4.33 | **1.85** | 2.34 | **0.93** | 973 → 58 | 626 → 25 | 4.17 | 1.15 | 1.64 |

An earlier run of the same, with another build loading one core, gave
`stock` 1.06, 1.10 and 2.52 and `transient` 0.68, 0.73 and 1.23.

- **Natively the transient beats the arena that never collects** on all three
  (0.62 against 0.67, 0.72 against 0.82, 0.93 against 1.64), because it
  allocates a node only for a new key or a first touch, where the arena
  allocates a path for every `set`.
- **`map_sum` still promotes what it builds**: 200,000 nodes a round survive
  to the round's end. What the transient removes is the 94% of its
  allocation that was dead paths.
- **Over Boehm alone, the transient lands where it does over the nursery**,
  0.04–0.22 s slower: with almost nothing allocated, the collector does not
  matter. So the transient does not depend on the nursery, and the nursery
  does not take away what the transient wins.
- **`cache` peaks at 34 MB** where `stock` takes 60, and node 360.
- **On node it is a third to a half of the time on `cache`**, and a quarter
  off the two programs that build from nothing. V8's young generation already
  takes dead paths cheaply, so there is less to win; `cache`, whose tree is
  old, wins most.

This is §MM6's model again, now on the programs themselves and over the
nursery: §MM6 put the transient at 0.66 s on `map_sum` and 1.11 on `cache`
over Boehm, where the programs take 0.66 and 1.15 here.

### IP3.1 · What a pass would have to emit

From the prototype, a pass's output at a qualifying loop is: an owner taken
at the loop's entry and put back at its exit; the loop's `Dict.set`,
`Dict.insert`, `Dict.update` and `Dict.remove` replaced by `core`'s `…T`
twins; nothing else. The persistent `Dict` is what leaves the loop.

The twins need, beyond what `core` can say today: a test that a node is the
running loop's; a way to copy a node with the loop's owner; and writes to a
node's colour, children and value. `Array.Transient` is the precedent: its
`tr_` primitives (D240) are written per backend, and `core` is written over
them. Each `Dict` twin would be Geng over three or four such primitives per
backend, or a primitive itself.

### IP3.2 · Where the owner lives

| | where | bits | costs persistent code |
|---|---|---|---|
| native, prototype | the colour field's spare bits | 31 | a mask on each colour read (§IP4) |
| native, a field of its own | a 32-bit field | 32 | a word where the node has no hole (§IP4) |
| node, prototype | a property `o` on every node | 53 | an eighth property on every node (§IP4) |
| node, only a transient's | a property on a transient's nodes | 53 | a second shape for a `Dict` node |

## IP4 · What the owner costs every other `Dict`

`patch.py` builds, beside the transient, the persistent program with each
way of carrying an owner and no transient at all: what every program that
never runs a transient would pay.

| s | stock | colour masked (`owner-bits`) | a field (`owner-word`) | node | `o` on every node (`node-owner`) | `o` only on a transient's (`node-transient-poly`, transient) |
|---|---:|---:|---:|---:|---:|---:|
| `map_sum` | 1.01–1.03 | 0.99 | 1.10 | 1.47–1.48 | 1.53 | 1.07 |
| `word_count` | 1.09–1.11 | 1.10 | 1.10 | 2.67–2.69 | 2.71 | 2.08 |
| `cache` | 2.34 | 2.42 | 2.58 | 4.29–4.33 | 4.55 | 1.84 |

- **Masking the colour costs nothing measurable.** Every persistent read of a
  `Dict` node's colour gets `& 1` (6 reads in `map_sum`'s C, 26 in
  `word_count`'s, 28 in `cache`'s); `cache`'s 3% is within its spread.
- **A field of its own costs where the node has no hole.** An `Int`-keyed node
  is 32 bytes exactly (tag, colour, key, value, two children) and goes to 40:
  `map_sum` 7% slower, `cache` 10%, with 22% and 28% more promoted. A
  `String`-keyed node has a 4-byte hole before its key pointer and the field
  fills it: `word_count` is unchanged.
- **On node, `o` on every node costs 2–5%**: 1.53 against 1.47 on `map_sum`,
  4.55 against 4.33 on `cache`.
- **On node, `o` only on a transient's nodes costs nothing in these
  programs**: the transient runs as fast with two shapes as with one. These
  programs barely read a persistent node after the loop; a program that
  mixes both in the same `Dict` code is the case to measure before choosing
  this.

**The owner must not wrap natively.** With 31 bits, an owner is handed out
for each loop entry, 2,147,483,647 of them. A loop that took a recycled
owner would write in place into a `Dict` that a loop long before stamped and
that is still alive, and change it. A program that enters a `Dict` loop a
million times a second would get there in 36 minutes. On node the counter is
a double, good for 2^53. Three ways to keep it from wrapping:

1. **Take an owner only at a loop's first copy**, and stop making transients
   when they run out: the loop then copies, as today. Sound, and nothing
   wraps; a long-running program loses the optimisation after 2^31 loops that
   touched a `Dict`.
2. **A field of 64 bits**: on the node with no hole, §IP4's 7–10%.
3. **Reclaiming owners at a collection.** The nursery copies by header and
   does not know which word of a node is a `Dict`'s colour (D559), and Boehm's
   objects have no header (D560), so a collection cannot clear the bits.
   Not available without a header that says the type.

**Knowing which nodes are fresh without an owner is not sound.** §NA33.2's
third question asks about the alternatives. The obvious one is the
nursery's: a node allocated since the loop's entry is fresh. But a node
allocated since the entry can be shared: inside the loop,
`small = Dict.singleton k v` kept in a list, then `d = Dict.union small d`
when `d` is empty answers `small` itself, and a `set` in place into it changes
the `small` in the list. An owner is stamped only by the loop's own copies,
so no other value has it. The freshness the analysis proves is of the
variable, not of the nodes (§NA33.1).

## IP5 · Beside the nursery, which replaces reference counting

§NA33.2's fourth question compared the transient with reference counting,
which D557 has since closed. D556 asked for the nursery as the baseline
instead, and §MM12 says which rows the nursery moved. Side by side, with
§MM12's figures for the nursery (same machine, 2026-10-02):

| s | Boehm alone | nursery | nursery + transient |
|---|---:|---:|---:|
| `map_sum` | 1.34 | 0.99 | 0.62 |
| `word_count` | 2.43 | 1.07 | 0.72 |
| `cache` | 4.02 | 2.21 | 0.93 |
| `undo`, `records`, `self`, `fmt` | §MM12 | §MM12 | the same: no loop qualifies (`undo`, `records`), or 0.31% of the bytes (`self`, `fmt`) |

- **The two compose.** The nursery made dead paths cheap to collect, and the
  transient stops making them; on these three rows the second takes as much
  again as the first did.
- **`undo`** keeps every version, so its `d` escapes into the history on every
  iteration and the analysis must not fire (§IP2). That row is the nursery's
  and pretenuring's (D564), as §MM6 said it would be.

## IP6 · Other patterns D518 admits

Listed from the same programs, not built.

**`Array.set` on a dead array has no live call site** in the self-compile or
`geng fmt`; it is in `core`'s own definitions only. What allocates their
arrays (725 MB, 25.2% of the self-compile's bytes; 2,031 MB, 30.8% of `geng
fmt`'s) is appending: `pushLast`, `pushFirst` and `++` make 86.5% and 59.5%
of those bytes, slices 2.3% and 20.9%. The sites that make most of them push
into an array that is dead afterwards, but held where a loop analysis does
not look:

| program | site | MB | where the array is |
|---|---|---:|---|
| `self` | `protobuf` `Decode.geng` 969/976, `set (Array.pushLast v (get acc)) acc` | 156.4 | behind a field's get and set closures and a continuation |
| `self` | `core-wire` `Wire.each` | 128.2 | in an `Ok built` accumulator, captured by `Result.map` |
| `self` | `Wire.typeKeys` | 44.0 | a `{ heights, keys }` accumulator, both pushed |
| `self` | `Wire.typeTable` | 28.8 | also handed to `typeEntry` before the push |
| `fmt` | `RenderTree.lowerChildren` | 175.9 | a `{ prev, out }` accumulator |
| `fmt` | `RenderTree.splitAtArrows` | 175.8 | `popLast`, then two `pushLast`s |
| `fmt` | `Box.stackPrime` | 287.8 + 143.2 of slices | a `Box` accumulator rebuilt three or four times a step |
| `fmt` | `InsertExpressions` 1287, `Box.allBy`, `CommentBox` 801 | 139.0, 138.7, 138.7 | `Result` and record folds |
| `fmt` | `Expression.innerArrayParser` | 138.2 | not dead: a backtracking `oneOf` holds `Done array` |

The `fmt` sites allocate 2.5–6.8 KB a call: long arrays grown one element at
a time, each push a copy. `Wire.at`, the self-compile's largest array site
(283 MB, 9.8% of its bytes), is not a candidate: sibling children share the
parent's path. `Array.Builder.pushLast` (100.7 MB in `geng fmt`) is already
the explicit transient.

**Records updated in a loop** matter here as the place the dead arrays sit,
not for their own bytes: in `lowerChildren`'s lambda the array is 175.9 MB of
188.5 (the rest records, by subtraction). Statically, outside `core`: 412
record updates in the self-compile (19 in fold lambdas, 7 in tail loops) and
235 in `geng fmt` (84 and 0); 206 and 394 appends.

So an array transient inserted by the compiler would meet both of question
1's walls, a fold through a pointer and an accumulator that is a record or a
`Result`, before it met an escape.

## IP7 · What was not measured

- **No pass.** Every loop in §IP3 was patched by hand, and §IP2 counts loops
  by reading the code, not by running an analysis.
- **`Dict.remove`** in a transient, and `Set`, which is a `Dict`.
- **A program that mixes** transient-made and persistent nodes in the same
  `Dict` code on node, the case for §IP4's second shape.
- **The owner masked in `core`** rather than by a regular expression over one
  program's C: the masked reads in `owner-bits` are every colour read in the
  emitted code, which a change to `core` would also produce.
- **Threads.** The running owner is a global; §N7.1 makes it the thread's.
  Pure code does not yield inside a loop, so one global serves one thread.
- **The BEAM** has nothing to gain (D518).

## IP8 · For Gilbert

1. **Is the `Dict` transient worth a pass now?** It is a large win where it
   fires (§IP3: a third to a half of the time natively, more on `cache` on
   node), and it fires on the benchmarks' loops and on 0.31% of the
   self-compile's bytes. *Leaning: not yet as a pass. First a pass that
   specialises a fold on a known lambda (`Array.foldl`, `indexedFoldl`,
   `foldr`, `Dict.foldl` with a lambda or a known function at the call), which
   turns each such fold into a loop and removes a call through a pointer per
   element whether or not anything is then done in place; measured on its
   own, on these seven programs. Then the transient over it, with
   `word_count` and the self-compile's fold sites in reach, and a record
   accumulator as the next question.*
2. **Where the owner lives, if it is built.** *Leaning: natively in the
   colour's spare bits, each colour read in `core`'s `Dict` masked (§IP4: not
   measurable), an owner taken only at a loop's first copy and transients no
   longer made once 2^31 are spent; on node a property only a transient's
   nodes carry, after a program that mixes the two shapes is measured.*
3. **`core-wire`'s `Set.union`s the wrong way round.** Two call sites,
   83 MB of the self-compile's 2,875, its output unchanged. *Leaning: swap
   them now, as their own commit, apart from D518; and say in `Set.union`'s
   documentation which argument it walks, since `Set` has no values to prefer
   and the cost is all in the direction.*
4. **An array transient inserted by the compiler** (question 5). *Leaning:
   registered, not surveyed further until question 1's fold pass exists,
   since every large array site sits behind a fold or in a record or `Result`
   accumulator.*

### IP8.1 · The order, if the leanings are taken

1. `core-wire`'s two `Set.union`s swapped; the self-compile's census again.
2. A survey of specialising a fold on its lambda: which call sites in the
   seven programs it reaches, what the code grows by, what it saves before
   anything is updated in place.
3. That pass, measured.
4. §IP2 counted again over it, and the `Dict` transient decided then.

## IP9 · The decisions, 2026-10-04

Gilbert took every leaning of §IP8:

- **D575 · No `Dict` transient pass yet; a pass that specialises a fold on
  its lambda first.** `Array.foldl`, `indexedFoldl`, `foldr` and `Dict.foldl`
  called with a lambda or a known function become loops of their own, and are
  measured as such on the seven programs before anything is updated in place.
  §IP2 is counted again over that pass, and the transient decided then.
- **D576 · If the transient is built, the owner lives in the colour's spare
  bits natively**, every colour read in `core`'s `Dict` masked, an owner taken
  only at a loop's first copy and no transient made once 2^31 are spent; **on
  node, in a property only a transient's nodes carry**, once a program that
  mixes the two shapes in the same `Dict` code has been measured.
- **D577 · `core-wire`'s two `Set.union`s are swapped now**, apart from D518,
  and `core`'s `Set.union` and `Dict.union` say that they cost the size of
  their first argument.
- **D578 · A compiler-inserted array transient is registered**, not surveyed
  further until D575's pass exists, since every large array site sits behind
  a fold or in a record or `Result` accumulator.

### IP9.1 · The unions swapped (D577)

`Link.collectComponents` now writes `Set.union (Set.fromArray reachedFrom)
seen` and `Link.walk` `Set.union fresh seen`; the third union there,
`Array.foldl (\r acc -> Set.union r.globals acc)`, already walks the small
set into the growing one. `core`'s `Set.union` and `Dict.union` say that each
value of the first is inserted into the second.

`bench/memory/run.py`, the self-compile built again: 2,791 MB in 64.50 M
allocations where §IP2 counted 2,875 MB in 66.59 M; `Dict` 3% of its bytes by
the census, where it was 6%; 0.77 s by its own clock and 0.81 wall, best of
five (§MM12: 0.79), at 181 MB; its C is node's byte for byte.

*§IP8.1's second step, the survey of D575's pass, is `m3-fold.md`: with a
prototype, the four folds reach every fold site in the two large programs,
`word_count`'s among them, for 3–6% more C, and save nothing measurable
alone.*

## IP10 · The transient, built (D579, D582, D583)

§IP8.1's third and fourth steps, together, as D579 asked: `m3-fold.md` §FL10.
The fold pass makes a fold handed a lambda a loop of its own; `core` has twins
of `Dict.set`, `update`, `updateWithDefault` and `remove` over four `dict_`
primitives (D582); and `Core.Pass.Transient` calls them where a loop keeps no
old version of the `Dict` it threads (D583). The owner is where D576 put it:
natively the colour's spare bits, every colour read masked, an owner taken at
each entry and 0 once 2^31 − 1 are spent; on node a property `$o` only a
transient's nodes carry, which §FL10.9 measured to cost the persistent code
nothing.

Over the nursery, `map_sum`, `word_count` and `cache` take 0.61, 0.76 and 0.88
s natively where they took 0.95, 1.08 and 2.34 with neither pass, and 1.20,
2.15 and 1.91 on node where they took 1.48, 2.56 and 4.24: what §IP3's hand
patch reached. §IP2 counted again: the self-compile's `Dict` and `Set` bytes
are 1.7% of what it allocates, and its time and `geng fmt`'s do not move. The
mask is not free after all: 3% on `cache`'s persistent build, natively
(§FL10.8).
