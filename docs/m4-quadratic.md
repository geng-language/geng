# M4 · Quadratic shapes a report could name (survey, 2026-11-04)

Status: **survey, D1060, answered 2026-11-04 (§QD10, D1068–D1071): all four leanings taken.** Nothing in the compiler
or the runtimes is changed. The prototype report is a patch against the
fork, `bench/quadratic/quad-report.patch`, with the scripts that ran it. The
probes are `bench/sweep/probes/quadratic/`, and their results are
`bench/sweep/results/2026-11-04-d1060b.tsv`.

Governing decisions: **D917** (a pass's reports are on request, in the drops'
format), **D719** (no compiler warnings about performance; see the memory
note on warnings: an opt-in report, a library fix or a measured test
instead), **D708** (a version extended twice stays quadratic under the
slice), **D577** (`Set.union acc x` in a fold is quadratic, and the canary
that holds it), **D1056** (`GENG_APPEND_REPORT`).

D1060 asked for two shapes: *a recursion that walks again what it is
walking*, and *an append onto a growing left side*. It asked what each check
misses and wrongly flags on real code, whether the report belongs beside
`GENG_APPEND_REPORT`, and whether it has to wait for the compiler written in
Geng before the compiler's own code benefits.

## QD1 · What was asked, and what was found

| question | answer | where |
|---|---|---|
| Is an append onto a growing left side quadratic in Geng? | **No, on every Geng target, in every form measured.** A fold's accumulator on the left, a recursion's own result on the left, and a left-leaning tree flattened are all linear natively, on node and on the BEAM, for `Array` and `String`. Stock Gren is quadratic on them for `Array` (slope 2.0). | QD2 |
| What append is quadratic? | **One version appended to twice** (D708): node slope 1.97, stock 2.00, native 0.10 s at 8,000 and steepening; linear on the BEAM. | QD2 |
| Is a recursion that walks again what it walks quadratic? | Yes, on every target, when the structure is a list or an array walked by slicing (slope 1.9–2.1). On a balanced tree it is n log n and does not show. | QD2 |
| What does a prototype of the checks flag on real code? | 275 distinct sites over the corpus, 37 suite builds, the self-compile and puritty. 170 are appends, which QD2 says are linear in Geng. | QD4 |
| How much of the rest is quadratic? | Of the 105 other sites, read one by one: 29 quadratic, 17 of them corpus fixtures written to be. **The other 12 are 8 functions in real code**, 6 of them in the toolchain's own Geng code. The biggest group is D577's `union acc x` again, in the refinement checker. There are 2 more n·depth; the rest are bounded (35), false (29), once (7) or n log n (3). | QD5 |
| What do the checks miss? | A loop over an index, a walk handed in as a function, anything in Haskell, and costs that differ by target. Both of D1059's defects were in Haskell. | QD6 |
| Its own report, or beside `GENG_APPEND_REPORT`? | Its own. It reads the front end's Core before any pass, on every target, and asks about cost, not about memory. | QD7 |
| Does it wait for the Geng compiler? | For the Haskell front end and passes, yes. For the C backend, `core-wire`, the formatter and the refinement checker, which are Geng today, no: it already finds things there. | QD7 |

**What the survey changes in the item.** Shape 2, as registered, names
something that is not quadratic in Geng. The slice (D608–D610) and the
BEAM's tree (D715) took it away, and core's own documentation already says
so (`Array.prepend`, `String.prepend`). What a report could name is what is
still quadratic: a version extended twice, an `Array.set` on an accumulator,
and the accumulator walked every round. That last one turned out to be the
largest group of real findings (QD5). The first is D708's.

## QD2 · What each shape costs, by target

`bench/sweep/probes/quadratic/`, two probes, run on 2026-11-04 by
`./sweep.py run --family quadratic` (native, node, the BEAM and stock Gren).
The time is above the empty probe's on each target. The slope is that of
log time against log size over the last step whose points are both past 30
ms; a dash means the series never reached 30 ms, which is linear at these
sizes. Each step appends a chunk of 16. The sizes are depths, kept under
node's stack (about ten thousand frames).

**`append-left`**, depths 500 to 8,000:

| series | the shape | native | node | BEAM | stock |
|---|---|---|---|---|---|
| `rec-array` | `go (d - 1) ++ chunk d` | 1 ms, – | 17 ms, – | 11 ms, – | 667 ms, **2.03** |
| `rec-array-right` | `chunk d ++ go (d - 1)` (control) | 0 ms, – | stack at 8,000 | 18 ms, – | 662 ms, **2.02** |
| `rec-string` | the same on `String` | 1 ms, – | 18 ms, – | 1 ms, – | 10 ms, – |
| `rec-string-right` | (control) | 0 ms, – | 25 ms, – | 0 ms, – | 6 ms, – |
| `fold-array` | `Array.foldl (\i acc -> acc ++ chunk i) []` | 0 ms, – | 20 ms, – | 4 ms, – | 617 ms, **1.97** |
| `comb` | `flat l ++ chunk x ++ flat r`, a tree leaning left | 1 ms, – | stack at 8,000 | 9 ms, – | – |
| `balanced` | the same, balanced (control) | 1 ms, – | 27 ms, – | 63 ms, – | 2 ms, – |
| `forked` | `tried = acc ++ [i]`, then `acc ++ chunk i` | 104 ms, 1.30 | 1,650 ms, **1.97** | 3 ms, – | 1,236 ms, **2.00** |

Natively and on node an `Array` or `String` is a view over a buffer with
room at both ends. An append onto the latest version of a buffer writes into
the room, so neither the left operand's length nor which side grows decides
the cost: whether the left operand is the *latest* version does. A
recursion's own result is fresh and latest; so is a fold's accumulator. On
the BEAM an `Array` past a short tuple is a persistent tree (D715), and an
append pushes the shorter side onto the longer one. `forked` is the one
shape that copies, because `tried` took the room, and so `acc` is no longer
the latest version. Natively the copy is a `memcpy`, about 2 GB at 8,000 in
0.10 s, so the slope is still rising from 1.08 to 1.30 over the last two
steps. Stock Gren copies on every `Array` append and keeps V8's rope for a
`String`.

**`rewalk`**, sizes 2,000 to 64,000:

| series | the shape | native | node | BEAM | stock |
|---|---|---|---|---|---|
| `cons-length` | at each cell, the length of the rest of a list of its own | 1,534 ms, **1.97** | 1,882 ms, **1.91** | 2,340 ms, **2.02** | 3,168 ms, **2.00** |
| `cons-carried` | the same answer, the length carried down (control) | 0 ms, – | 21 ms, – | 5 ms, – | 0 ms, – |
| `balanced-size` | the size of each subtree of a balanced tree, n log n | 2 ms, – | 29 ms, – | 4 ms, – | 4 ms, – |
| `slice-fold` | a walk by `popFirst`, summing the rest each step | 99 ms, **2.05** | 2,479 ms, **1.89** | 44,416 ms, **2.08** | 9,533 ms, **2.02** |
| `slice-length` | the same, `Array.length rest`, O(1) (control) | 0 ms, – | 17 ms, – | 7 ms, – | 2,015 ms, **2.14** |

The re-walk is quadratic wherever the structure is a list's, whatever the
target. Natively `slice-fold`'s sum is a vectorized loop over a contiguous
buffer, 40 times node's speed but the same slope. Stock's `slice-length` is
quadratic because its `popFirst` copies the rest. That is a different defect,
which Geng's slice fixed.

## QD3 · The instrument

`Core.Pass.Quad` (the patch) is a report and changes nothing:
`GENG_QUAD_REPORT=<file>` appends one tab-separated line per site, giving the
check, the package, the module, the definition, where it is, and what it saw.
It reads the Core the front end lowered, for every module of the program,
before any pass, so every target sees the same shapes. It is one walk per
definition plus a fixed point (at most eight rounds) over which functions
walk which arguments.

- **A walk** is a core function whose documentation gives a cost in an
  argument's length. The table is written from core's "It costs" lines, about
  110 entries. A user function walks an argument if it recurses on a part of
  it, or hands it, or a part of it, to a walk. There are three kinds. **Full**:
  two recursive calls on one path each take a part, or the recursion goes
  through a function handed the elements. **Path**: one part a step, which is
  a lookup in a tree and costs the depth. **Along**: a walk along a collection
  that goes no deeper into the elements than the function it is handed, as
  core's table functions do.
- **A part** is a pattern variable inside a constructor, record or array
  pattern matched on a parameter, a field of one, an element a fold or `map`
  hands its function, or the result of a function that answers a piece of its
  argument (`popFirst`, `slice`, `dropFirst`, `get`).
- **`rewalk`**: the function recurses on a part of parameter i, and, on a
  path that also recurses, walks parameter i or a part of it. The walked
  value's type must hold parameter i's type. An *along* walk counts only when
  the recursion is itself over that collection (an `Array` or `String` walked
  by slicing).
- **`rewalk-fold`**: inside a fold's function, a walk of the collection the
  fold is over (`canary/member-scan`).
- **`accwalk`**: a loop's accumulator walked on a path that also recurses. The
  accumulator is a fold's accumulator, or a parameter that the recursive call
  hands back built from itself.
- **`append-acc`**, **`append-rec`**: an append whose left operand is the
  accumulator, or the function's own recursive result. These are D1060's
  shape 2 as registered.
- **`forked`**: the same place (a name and its fields) grown twice on one
  path through a round.

On the two probes it flags `lengths`, `sizes` and `sliceFold`, the three
`rec`/`comb` appends, `fold-array` and `forked`. It leaves the four controls
alone. `sizes` is the balanced tree: the report cannot know a tree is
balanced, and says "tree, every part" rather than "list".

**What it costs to compile.** On the self-compile driver's JavaScript build
(the C backend and `core-wire`, 1.77 s), three runs each, interleaved: 1.75,
1.79, 1.76 s without the report and 1.87, 1.88, 1.83 s with it, about 0.09 s
(5%), and nothing when it is not asked for.

Each refinement came from a false positive on core or the C backend, and is
kept in the order it was found:

1. a lookup in a tree (`Dict.set`, `Dict.get`) is a *path*, not a walk;
2. a walk of a node's own field of another type (a derived `inspect` of a
   `String` field) is not a re-walk: type containment;
3. an `Array.map` whose function makes the recursive call is the descent
   itself, and so is a call whose witness is the function (a derived
   instance recursing through `Array`'s);
4. an `Array.map` over a node's children by a shallow function costs the
   number of children, not the subtree: the *along* kind;
5. a local function that calls the enclosing one (`sub i e = (shallow (step
   i path) e).expr`) is a step of its recursion;
6. a walk in the arm that ends the recursion runs once;
7. two fields of one record are two places, not one fork.
8. *Added 2026-11-18 (`m4-refine-wrap.md` §WR41, Dgmk34):* a set or
   update of the accumulator in a loop's own body, which the transient pass
   writes in place, is not a walk; the report asks the pass which sets it
   takes (`ArrayTransient.writtenAt`).

Before 4 and 5 the C backend alone had 101 `rewalk` sites; after them, 13.

## QD4 · What it flags

Run over the corpus's accept cases (`run.py -t geng-hs -k accept`, 221
builds), the 37 node builds of the ported suites and their prebuilt apps,
the native self-compile driver (`bench/native-self`, which is the C backend
and `core-wire`), and puritty. Puritty's C link needs its own devbox's
`pkg-config`; the report is written before that point and covers `Vt` and
its packages. Sites seen in several builds count once.

| | `accwalk` | `append-acc` | `append-rec` | `forked` | `rewalk` | `rewalk-fold` |
|---|---:|---:|---:|---:|---:|---:|
| corpus programs, suites' tests, puritty's app | 23 | 39 | 25 | 0 | 3 | 3 |
| `c-backend` | 4 | 46 | 7 | 1 | 13 | 0 |
| `refine` | 13 | 5 | 2 | 0 | 3 | 1 |
| `gren-format-lib` | 3 | 7 | 4 | 0 | 8 | 0 |
| `puritty-vt` | 9 | 9 | 0 | 0 | 0 | 0 |
| `core` | 6 | 2 | 4 | 0 | 0 | 0 |
| `gren-toml` | 0 | 9 | 2 | 0 | 0 | 1 |
| `gren-bignum` | 4 | 0 | 1 | 0 | 2 | 0 |
| `compiler-node` | 0 | 4 | 0 | 0 | 2 | 0 |
| `test` | 2 | 0 | 1 | 0 | 0 | 0 |
| `gren-argparse` | 0 | 1 | 0 | 0 | 2 | 0 |
| `gren-civil-time` | 1 | 0 | 0 | 0 | 1 | 0 |
| `compiler-common` | 0 | 1 | 1 | 0 | 0 | 0 |
| **total, 275** | **65** | **123** | **47** | **1** | **34** | **5** |

`forked` had 14 sites before refinement 7. Thirteen grew two fields of one
record, which is not a fork.

## QD5 · How much is a real quadratic

The appends are settled by QD2. On Geng they are linear unless the version is
forked, which `forked` names on its own. So the 123 `append-acc` sites (34
on `Array`, 89 on `String`) and the 47 `append-rec` sites are all wrong
flags in Geng. On stock Gren the `Array` ones are quadratic. The other 105
were each read at the source (`bench/quadratic/verdicts.tsv`), with the costs
core documents. Each got one of these verdicts: **quadratic** (each round's
work grows with an input that is unbounded in practice), **n·depth**,
**n log n**, **bounded** (the shape is real but its n is small by
construction), **once** (the walk is not in every round), or **false** (the
check misread).

| check | sites | quadratic | n·depth | n log n | bounded | once | false |
|---|---:|---:|---:|---:|---:|---:|---:|
| `rewalk`, `rewalk-fold` | 39 | 7 | 2 | 1 | 6 | 3 | 20 |
| `accwalk` | 65 | 22 | 0 | 2 | 28 | 4 | 9 |
| `forked` | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| `append-acc`, `append-rec` | 170 | 0 | 0 | 0 | 0 | 0 | 170 (linear in Geng) |

Of `accwalk`'s 22 quadratic sites, 17 are corpus fixtures that are
quadratic on purpose: `array-transient`'s fifteen `*Kept` controls fold the
whole array every round so that the transient pass refuses them, and
`set-transient`'s `grow` counts its set. **What is left, 12 sites in 8
functions:**

| function | where | the shape | its n |
|---|---|---|---|
| `gather`'s `grow` (2 sites), `cone`'s `grow` | `refine`: `Check.geng:3265`, `:3266`, `Formula.geng:365` | `Array.foldl (\h acc -> Dict.union acc h.atoms)`: `union` sets each pair of its *first* argument into the second, so each fact walks everything reached so far. This is D577's `Set.union` canary in `Dict`'s form, written three times | the atoms in a goal's cone |
| `removeTable` | `gren-toml`, `Toml/Edit.geng:2230` | for each expression, `leadsAnOwnedBlock` folds over all of `owned`, with no early exit (`found \|\| …` still runs to the end) | the document's lines, per call |
| the arms of a `when` | `c-backend`, `Low.geng:4996` | a label `labelKey` cannot key (`Int64`, `UInt32`, `UInt64`, `Float`, `Float32`, unit) is checked by `Array.any` against every arm so far. D780 keyed only `Int`, `Char` and `String` | a `when`'s arms |
| `dedupeExposed` | `gren-format`, `RemoveUnusedImports.geng:846` | `Array.member identity acc.seenIdentities`, then `pushLast` | one import's `exposing` list |
| `splitByLengthHelper` (2 copies) | `compiler-node`, `Cli/PrettyPrinter.geng:314`; `gren-argparse`, `Argparse/PrettyPrinter.geng:622` | `takeFirst`/`dropFirst size` on the rest, O(rest) each on text that is not ASCII | a help segment wider than the line |
| `opposite` | `refine`, `Omega.geng:284` | `Array.any` over every inequality, for each | inequalities in one conjunction, tens |

The two n·depth sites are `refine`'s `eval` at an `ELetRec`, where `refs`
walks each recursive binding's value before `eval` walks it again, and the
formatter's `insertAccess` on a chain of field accesses. The bounded sites
are each bounded by construction: leading zeros, a ring of 8 keys, a row's
width (`Vt.Pages.unpackText`'s `Array.set` per combining mark), `Fdlibm`'s
table of about 20, an indent string (`forked`'s one site), Omega's
variables, an error's nesting depth.

**Precision.** Counting every site, 31 of 275 (11%) are quadratic or
n·depth. Leaving out the two append checks, QD2 says that report should not
make, it is 31 of 105 (30%), and 14 of 88 (16%) outside the fixtures. Most
of the rest is a true shape with a small n: 35 bounded. A reader has to
judge the n, and the report cannot.

**Not flagged, found by reading** (the readers' notes): `formatter`'s
`makeOpAndRhsBox` renders a multi-line right-hand side twice, which
compounds with each nesting of comment-bearing operator chains. That is
exponential in depth, a shape neither check has. Two queues copied by
`rest ++ more` (`Low.geng:2556`, `Formula.geng:268`) are linear in Geng,
since `rest` is the queue's latest version.

## QD6 · What each check misses

From a program of six shapes, each quadratic, run through the report
(QD3's instrument, nothing else):

| shape | found |
|---|---|
| mutual recursion, the walk in the other function of the group | yes, `rewalk` |
| the accumulator walked by a fold nested in the round | yes, `accwalk` |
| `Dict.count` of a `Dict` accumulator | yes, `accwalk` |
| `String.contains` over a `String` accumulator | yes, `accwalk` |
| a loop over an index, `Array.member` over the whole array each round | **no** |
| the walk handed in as a function (`viaFunction (Array.foldl (+) 0)`) | **no** |

What else it cannot see, by construction:

- **Haskell.** D1059's two quadratics, `callSites` (`jumpsIn` again at
  every join) and its first fix (a binding's calls gathered again at each
  level), were in `Core.Pass.InPlace`. So was `mono`'s `closeT` (D780),
  and so were the `inline` pass's `freeLocals` at every case and
  `Core.Wire.Encode`'s `Piece` `<>` (`m3-sweep.md`). The report reads Geng.
  The only place it can name the compiler's own defects is the code that is
  Geng today.
- **A cost that depends on the target.** `String.count` and `dropFirst`
  cost what they cost on text that is not ASCII; `Array.set` is O(log n) on
  the BEAM. The report says what core's documentation says, for all targets
  at once.
- **Sizes.** It cannot tell a balanced tree from a chain, or a help line
  from a log. Most of its true shapes are bounded (QD5).
- **The index loop.** It is the loop core's own folds are written as
  (`foldlHelp fn acc array i n`). A loop whose index counts up to an array's
  length would need the report to know that the index walks the array. The
  refinement checker already proves `0 <= i < Array.length a` for a `get`
  (`m4-refine.md`), and D1061's bounds are the general form.

## QD7 · Where the report belongs, and whom it serves

**Its own report, not `GENG_APPEND_REPORT`'s.** The appends' report is
written by the appends pass, natively, after every other pass, about which
appends free what they outgrow. Its lines name post-pass Core: joins,
specialized copies, inlined bodies. This report is about source shapes. It
runs before the passes, on every target, and its lines should name what the
author wrote. The only thing the two share is the word "append", and QD2
says that word is not what makes a quadratic in Geng.

**Whom it serves today.** The Geng code the toolchain runs is the C backend
(`Geng.C.Low`, `Geng.C.Print`), `core-wire`, `refine`, the formatter, and
`compiler-common`'s parser. The report reads all of it, and of the real
findings in QD5, 6 of the 8 functions are in the toolchain's own Geng code (`refine` three times, the C backend, `gren-format`, `compiler-node`). What it cannot
reach is the front end and the passes until D797's port. Those have had the
quadratics that cost the most so far, every one found by the scaling gate,
after the fact.

**Measured against the scaling gate.** The backend's re-walk candidates in
`tails` and `firstOf` (`shapeOfExpr` is evaluated as `Maybe.withDefault`'s
default at every join, and walks a chain of lets) were timed on the
self-compile driver over `source/let`'s chains: 687, 840, 1,098 and 3,163 ms
at 2,000, 4,000, 8,000 and 32,000 lets (`wide`; `sequence` 3,076 ms at
32,000). That is linear. The sweep's growth on those probes, `native.backend`
×14.9 for ×4, is node collecting over a deep stack, as D785 measured, not the
backend's walks. So the report's backend candidates there have no cost at the
sizes the gate reaches. Reading agrees: `firstOf` reaches `shapeOfExpr` only
on a switch or a join, where it reads a field, and `tails`' `freeOf` runs
once on a switch past 128 arms, not again on its chunks.

## QD8 · What was not measured

- The real findings of QD5 were read, not timed, except where a sweep probe
  already holds the shape (`set-union`'s canary is `Dict.union`'s twin).
- Puritty's own app module and `Vt` were read through the report only;
  no resize or frame was timed.
- The BEAM's and stock's costs for the real findings.
- What the report says after the passes. It was not run there, on purpose
  (QD7).

## QD9 · For Gilbert

Leanings, each with its reason. Nothing is built until you say.

1. **Shape 2 as registered: drop it.** An append onto a growing left side is
   linear on every Geng target in every form measured (QD2), and core's docs
   already say so. A report naming it would be wrong 170 times out of 170.
   What stays quadratic is a version extended twice. `forked` names that
   with one site, and that one is bounded. *Leaning: keep `forked`, and drop
   `append-acc` and `append-rec`.* They are right only for code that stock
   Gren will compile, which is not what a Geng report is for.
2. **Shape 1 holds, and its loop form is the one that pays.** The real
   quadratics are an accumulator walked every round (`union acc x`,
   `member … acc`), more than a recursion re-walking its argument. *Leaning:
   if the report is built, build `accwalk`, `rewalk`, `rewalk-fold` and
   `forked` as here*, with refinements 1–7, as a report of its own,
   `GENG_QUAD_REPORT`. It reads the front end's Core before the passes,
   every target, on request, never a warning. Its precision is 30%, and most
   of the rest is bounded: it is a reading list, not a verdict.
3. **Or no report, and the eight fixes instead.** The eight functions are
   each a short fix: swap `union`'s arguments (the values are `{}` in all
   three, so which side wins a collision does not matter); a `Set` for
   `seenIdentities`; keys for the remaining literal kinds in `labelKey`;
   `popFirst` or a slice in `splitByLengthHelper`; one pass in
   `removeTable`; and so on. Of the eight, `compiler-node`, `gren-argparse`,
   `gren-format` and `gren-toml` are other people's packages (the fixes are
   theirs; `gren-argparse`, `gren-format` and `gren-toml` are yours). Plus a
   `Dict.union` canary beside `set-union`'s, since the shape came back three
   times after D577. *Leaning: the fixes and the canary first, since they are
   measured wins whatever is decided about the report.* Then the report, if
   you want it, since nothing else would have found five of these.
4. **What it misses is D1061's.** The index loop and the walk handed in as a
   function (QD6) need a cost per function, which is D1061's inferred bound.
   The Haskell compiler's quadratics are found only by the scaling gate until
   D797's port. *Leaning: leave both where they are registered.*

Steps, in order, if you take the leanings: the eight fixes, one checkpoint
each where the package is ours, and a `Dict.union` canary; then
`GENG_QUAD_REPORT` from the patch, with a corpus case for each check and
each refinement's false positive, and a user-guide page; D1061 as
registered.

## QD10 · Gilbert's answers (2026-11-04)

All four leanings taken.

- **D1068**: the report has no `append-acc` or `append-rec`. An append onto a
  growing left side is linear in Geng (§QD2); `forked` stays, for D708's
  shape.
- **D1069**: first, the eight functions of §QD5 fixed, one checkpoint each
  where the package is ours, and a `Dict.union` canary beside
  `canary/set-union`.
- **D1070**: then `GENG_QUAD_REPORT`, built from the patch as a report of its
  own: the front end's Core before the passes, every target, on request,
  never a warning; `accwalk`, `rewalk`, `rewalk-fold` and `forked` with
  §QD3's seven refinements, a corpus case for each check and each
  refinement's false positive, and a user-guide page.
- **D1071**: what the checks miss (§QD6: index loops, walks handed in as
  functions, the Haskell compiler) is left to D1061's inferred bounds and to
  the scaling gate until D797's port.

**Puritty**, asked the same day: its 20 sites (`Vt`, its packages and the
app's `Main`) hold no quadratic. Nine are appends, linear. The `Array.set`s
in `Vt.Pages.unpackText` are bounded by a row's width, `Vt.Resize.splitCell`'s
mark walks by a line's few pins, and `Vt.Term.popKeys` by a ring of 8. One is
bounded only while the pty reads: `Main.handle`'s `pointer` appends to the
queued output with `Bytes.flatten [ m.out, bytes ]`, which copies everything
queued since the last flush on every pointer event. If the child stops
reading while the mouse moves, that is quadratic in what is queued.

**A report for stock Gren**, asked the same day: `compiler-common`'s source
AST has the patterns, calls and operators the checks follow, but no types,
which three of §QD3's refinements and the `Array`-or-`String` question of
the append checks rest on. On Gren those checks would name real quadratics
(§QD2's stock column). Gilbert: not pursued.

## QD11 · D1069 built: the eight fixed, and a `Dict.union` canary

Each of §QD5's eight, with what was measured before and after. Where a
function was timed alone, the old body and the new one were built side by side
in one program; elsewhere, the program was timed against the package at its
last commit.

| function | the fix | before | after |
|---|---|---|---|
| `refine`'s `gather` `grow` (2), `cone` `grow` | `Dict.union h.atoms acc`, the small set first. The values are `{}`, so which side wins a collision does not matter | not timed: a goal's cone is small in the corpus; `canary/dict-union` holds the shape | – |
| `refine`'s `Omega.opposite` | each form's key, a string of its constant and its coefficients, which hold no zero, so a form is another's negation exactly when the keys are each other's negated; one `Set` of keys | not timed: tens of forms | – |
| the C backend's `labelKey` | keys for `Int64`, `UInt32`, `UInt64` and unit. Floats stay out, as D780 said, since `==` holds `0.0` and `-0.0` equal | `when` over N `Int64` literals, a native `geng make`: 7.20, 8.31, 11.53 s at 8,000, 16,000, 32,000 | 7.03, 7.55, 8.70 s |
| `gren-format`'s `dedupeExposed` | a `Set` of the identities seen | not timed | – |
| `gren-toml`'s `removeTable` | `ownedBlockLeads`, one pass from the end: an expression leads a removed block when it is a comment line and the next one starts a block or leads one, which is the set `firstOwned`'s walk back marks | `removeTable [ "t1" ]` over N tables of a comment, a header and a key, node, above parsing: 0.12, 0.44, 1.59 s at 2,000, 4,000, 8,000 | 0.01, 0.01, 0.01 s |
| `splitByLengthHelper`, `gren-argparse` and `compiler-node` | `String.toArray` once, each piece a slice of the characters | 80-character pieces of N `é`, natively: 0.31, 1.21 s at 100,000, 200,000; node 0.02 s either way (it counts text below U+0100 at once) | natively 0.00, 0.01 s |

The vendored fixes are `gren-toml` 4146699, `gren-argparse` 4ee1cd9,
`gren-format` 54b4e95 and `compiler-node` 4de32a1, each on `geng`.

Every answer is unchanged: the same output at every size above, and the
packages' own suites in the `suites` gate. `canary/dict-union` flags
`acc-first` on native, node and the BEAM (slope 2.23, 2.10, 2.12 to 16,000;
the next size times out) and not `acc-second`
(`results/2026-11-04-d1069-dict-union.tsv`).

Formatting: the touched files are as `geng fmt` leaves them, except
`Argparse/PrettyPrinter.geng` and `Cli/PrettyPrinter.geng`, which were not
formatted before either and are left as they were.

**The gates.** The scaling gate covers every sweep probe, so the three new
ones (`canary/dict-union`, `quadratic/append-left`, `quadratic/rewalk`) have
sizes chosen by `scaling.py measure` and `choose`, and their twelve flags
are on `expected.tsv`: `dict-union`'s `acc-first` on the three targets
(instructions 17.4–19.3 times a step against a bound of 7, and natively the
bytes too), `forked` natively (instructions and bytes, about 15 times),
`cons-length` and `slice-fold` on all three. `forked` on node was chosen at
500, where node's start-up hides most of it: it passed three runs and then
flagged on one (6.49, 9.82), so it runs from 2,000 now, where it flags at
about 12 and 17 every time, and is the thirteenth expected flag. On the
BEAM it is linear.
No control series flags. The sixteen gates pass, but the first run failed
`fmt` on `bench/quadratic/Misses.geng`, since formatted, and `scaling` on the
new probes' missing sizes.

## QD12 · D1070 built: `GENG_QUAD_REPORT`

`Core.Pass.Quad` in the fork (a8cbdba3) is the patch of §QD3 with D1068 taken: no
`append-acc` or `append-rec`, and nothing kept that only they used (the
`Append` event, the names bound to a recursive result). One change for a
reader: a finding inside a fold's function names the definition the fold is
in, where the survey's prototype left the column empty.
`GENG_QUAD_REPORT=<file>` appends, in one write, the lines of a build that
generates a program; nothing else runs when the variable is not set. The
patch in `bench/quadratic/` stays as the survey ran it.

**`corpus/quad/`**, eleven cases, and **`harness/quad.py`**, the eighteenth
gate. A case's `expected.txt` is the report's lines for its own modules:
`rewalk` names `lengths`, `sizes` and `sliceFold` and not `carried` or
`sliceLength`; `rewalk-fold` names `common` and not `against`; `accwalk`
names `unionFirst`, `distinct`, `counted` and `setEach` and not `unionSecond`
or `pushed`; `forked` names `twice` and not `eitherArm` or `twoFields`. The
seven refinements' cases, one each, name nothing. The gate also builds the
first case without the variable and requires that no report is written. It
was checked to fail: with refinement 7 taken out (two fields counted as one
place), `forked` and `refine-fields` fail and the rest pass.

**What it says now** on the self-compile driver (the C backend and
`core-wire`): 24 lines, 6 of them `core`'s: `Json.Decode`'s
`errorToStringHelp` three times, which §QD5 read as once, `Json.Value`'s
`foldLoop` twice, false, and `Fdlibm`'s `chunks`, bounded. The C backend's
`Low.geng` arms line is still there, for the float labels `labelKey` leaves
out on purpose.

**The user guide** is `docs/user/quadratic.md`, linked from
`performance.md`'s "How to tell".
