# M3 · Placing comments without copying (a survey, D769)

Status: **built, 2026-10-17 (§CM7); ported to `main` 2026-10-18 (§CM8,
D771).** A survey the same day, D769, answered
then (§CM6): build the open path (§CM4) on `gren-format-lib`'s `geng` branch
alone. The register
item is "Placing a comment copies its parent's children" (`open-items.md`,
§SW34.3, §SW35.3), and Gilbert asked for the fix when he approved D766
(`m3-remset.md` §RS11).

How it was measured. The program is `bench/native-fmt`'s formatter driver,
natively and on node, built from this repository's `bench/native-fmt/src`
over the vendored `compiler-common` and `gren-format-lib`, as
`bench/sweep`'s `build_fmt` builds it. Natively, every run is under
`perf stat -e instructions:u` in a scope capped at 4 GB, with GNU `time`'s
peak resident set. The inputs come from `bench/fmt-comments/shapes.py`: one
module per shape and size, with one comment on each item. The commits are
this repository at `50bac897`, the fork at `23fb3a6e`, `gren-format-lib` at
`63a4a89` and `compiler-common` at `88842bf`. The tools are clang 21.1.8 and
node v22.23.2.

| shape | what each item carries |
|---|---|
| `body` | a `--` on a row of its own in one function body: the sweep's `comments` `line`, and the scaling gate's row |
| `lst` | a `--` after each item of a list literal |
| `lstb` | a `{- c -}` after each item of a list literal (rule C2's `LeadsNext`) |
| `rec` | a `--` after each field of a record literal |
| `let` | a `--` above each `let` binding |
| `decls` | a `--` above and one beside each top-level declaration |
| `lstrec` | a list of records, a `--` inside each record |

## CM1 · What it costs

| shape | 4,000 instructions | 16,000 instructions | native 16,000 | node 16,000 |
|---|---:|---:|---:|---:|
| `body` | 0.97 G | 13.6 G | 1.05 s, 90 MB | 1.87 s, 174 MB |
| `lst` | 5.41 G | 103 G | 8.56 s, **3.39 GB** | 19.8 s, 355 MB |
| `lstb` | 6.43 G | 103 G | 7.36 s, 167 MB | |
| `rec` | 7.09 G | 104 G | 9.52 s, **3.86 GB** | 20.8 s, 533 MB |
| `let` | 3.72 G | 39.9 G | 2.98 s, 220 MB | 8.62 s, 580 MB |
| `decls` | 3.68 G | 15.5 G | 1.25 s, 237 MB | |
| `lstrec` | 3.00 G | 27.7 G | 2.08 s, 207 MB | 4.07 s, 493 MB |

Every shape but `decls` grows with a slope near 2. `decls` is linear because
the top level already keeps a cursor (`CommentState`, below).

At 16,000, `lst` and `rec` come within 0.6 GB of the 4 GB cap. The cause is
the native heap, not the live data. `GENG_NURSERY_STATS` on `lst` counts
29.6 GB of large objects allocated, 69 full collections and a heap of
3.96 GB. `body` allocates 4.05 GB of large objects, collects 202 times, and
its heap stays at 54 MB. In `lst` each comment's copies are about 2 MB, eight
copies of a list of about 32,000 children. Each copy is one slot longer than
the last, so a freed block is never large enough to be used again, and Boehm
grows the heap instead. Fragmentation under growing large allocations is the
likely reading, but it was not looked into further: removing the copies
removes the trigger. A crash is worse than a leak, and this is how a
document of 20,000 commented list items would fail natively.

## CM2 · Where it goes

`perf record -g` at 16,000, by inclusive share:

| shape | `insertCommentIntoLevel` | of it, `insertAmongChildren` | `geng_prim_arr_append` | in the collector |
|---|---:|---:|---:|---:|
| `body` | 91% | 89% | 85% | 55% full, 21% minor |
| `lst` | 97% | 33% | 77% | most of it |
| `let` | 80% | 63% | 61% | |
| `lstrec` | 60% | under 1% | | |

There are two kinds of copy, and a fix has to remove both:

- **Landing among a container's children** (`body`, `lst`, `lstb`, `rec`,
  `let`). `insertAmongChildren` splits the children at the insertion point
  and builds `before ++ [comment] ++ after`, which is one append into each
  half. Skipping synthesized nodes adds another (`before ++ takeFirst
  skipped after`). In a bracket container, `repairTornGapRun` copies the
  whole array again: two slices, an `indexedMap` of the window, and two
  appends. With `Array` as a slice natively (D703), a slice is a view, and
  an append writes in place only onto the end of a buffer. Every one of
  these appends copies, because `before` ends in the middle of the old
  buffer.
- **Descending through a wide container** (`lstrec`). Each comment lands in a
  record, and `Array.set` copies the list's 16,000 children to replace that
  record.

The rest of a placement was already logarithmic or local: §SW35's bisection,
the bounds updated from the child that changed (D670), and
`classifyCommentKind`'s searches, which stop at the run's end (§SW34).

## CM3 · What a placement reads

The design rests on what each step reads from the children. Each read below
was traced through `Comments.geng` at `63a4a89`.

- **The owner walk** (`insertCommentIntoLevel`). It bisects the children by
  `lpnFirstPos`, or searches them from the end where they are not in source
  order (`OriginalRows`). It asks each candidate it reaches for its record
  fields only: shape, bounds, bracket start and end, elasticity. From the
  candidate's children it reads only whether there are any (`childHasBody`),
  and from its neighbour only the shape (`nextSiblingIsBoundary`). The binop
  arm reads the last `OpAndRhs`'s row range.
- **The bounds** (`lpnReplaceChildrenGrown`, `lpnNode`,
  `lpnReplaceChildren`). These read the children's record fields and never
  a grandchild. The first and last positions come from searches that stop at
  the first child that has one, and `hasComment` from an `any` that stops at
  the first true.
- **The insertion** (`insertAmongChildren`). The insertion index comes from
  bisection by `lpnLastPos`. After that it works on `before` and `after`
  alone: a short forward skip, a step back over a `->`, and
  `classifyCommentKind`.
- **The role** (`classifyCommentKind`, `gapRunCrossesTogether`). From
  `before` it reads the last element, searches from the end, an `all` that
  stops at the first non-comment, and `refRow`'s fold. That fold is O(n),
  but only the binop and `OriginalRows` branches compute it, and those
  containers are short or are walked as chains. From `after` it reads the
  first element and searches from the start. It does walk a subtree,
  `nextItemBlocksFrontGlue`'s `subtreeHasMultilineString`, but only on the
  first real item after the comment.
- **The repair** (`repairTornGapRun`). It reclassifies the `LeadsNext`
  comments in a window around the insertion, each against everything
  before it and everything after it. It writes a role back only when the
  role changes. That rewrite is the one write that is not a push.
- **The top level** (`tryLeadingGluedAttach`, `applyCommentToOrigRow`).
  These read the target declaration's own direct children: `firstTokenPos`,
  `hasCol1CommentChild` and `importModuleNamePos`. They rebuild it with
  `lpnNode` to widen `OriginalRows.last`.

So below the level where a comment lands, nothing reads a child's
children, apart from the one emptiness test. A decision at a level needs its
children's record fields, and needs real subtrees only at the level the
comment lands on.

## CM4 · The design: the open path

`CommentState` already keeps the top level open. Its `settled` holds what
no later comment can reach, its `target` the declaration still receiving
comments, and `rest` is untouched. The same cursor, kept at every level from
`target` down to where the last comment went, removes both kinds of copy:

    type Open =
        Open
            { node : LPNode            -- shape and bounds current, children stale
            , before : Array LPNode    -- children before the gap, grown by appends
            , child : Maybe Open       -- the open child, in the gap
            , after : Array LPNode     -- children after it, a view
            }

- **What a parent sees of an open child.** It sees the open child's `node`,
  whose record fields are kept as the current code would have them. Its
  children are stale but never empty when the real ones are not, which is
  all a parent reads (§CM3).
- **Descending.** When the comment goes into the open child, the walk
  recurses into it. Nothing is copied, and the node's bounds are updated
  from the child's old and new record fields, as D670 does.
- **When a comment leaves the open child**, that child is closed: its
  children are materialized, `before ++ [child] ++ after`, once. Then:
  - if the comment's owner is another child, the gap moves to it and that
    child is opened;
  - if the comment lands at this level, the gap moves to the insertion
    point.

  Moving the gap forward by k children is `before ++ takeFirst k after`. That
  append writes in place, since `before` ends where its buffer is used to
  (D703), and `after` stays a view. Moving it back costs O(n). It happens
  when a comment's owner is the child just behind the gap, which is what a
  redirect into a body leaves behind. It is counted in §CM5.
- **The insertion** works on the gap's two halves. The comment is pushed onto
  `before`, or the redirected body is. `classifyCommentKind` and
  `gapRunCrossesTogether` take each side as a sequence of arrays, so the
  repair can read across the gap without joining the halves. The repair
  writes back only a role that changed.
- **The top level.** `target` becomes an `Open`, and it is closed when it is
  settled. `tryLeadingGluedAttach` builds the target's direct children with
  its open child's `node` standing in, which costs as many children as a
  declaration has. It closes the target only when the comment glues to it.
  `applyCommentToOrigRow` widens `last` with `lpnNode` over those same
  direct children.
- **Bounds without the array.** A new function in `LogicalPrintingTree`,
  `lpnReplaceChildrenGrownParts`, is `lpnReplaceChildrenGrown` over a
  sequence of arrays, and it keeps the stale children. The old function
  becomes a call to it.

The point is that every decision is made exactly as now. The views
are the current arrays element for element, with an open child replaced by
a node whose fields are equal, and whose children nothing below the landing
level reads beyond their emptiness. The output therefore has to be byte for
byte what it is. The 391 tests and `gen-random.py --diff-against` the CLI
built from `63a4a89` over 20,000 modules hold it to that.

Set aside:

- **Placing a container's comments in one batch.** The owner, role and
  repair decisions read bounds and roles that earlier comments change: the
  growing `subtreeEndsBefore`, an elastic `)` moving down, a torn `LeadsNext`
  run. A batch could not promise the same output, and the formatter's
  idempotency work is all in those decisions.
- **Changing `LPNode`'s children to a sequence type.** The renderer and
  every logical pass read them as an `Array`, so the change would be far
  wider than the comment pass.
- **A `Builder` for `before`.** It has an in-place `set`, which the repair
  would use, but its `toArray` hands over the buffer and the next push copies
  it. `classifyCommentKind` needs `before` as an array, so each comment would
  copy once. Appends onto a buffer's end give the same push without that
  copy.

**Stock Gren.** `main`'s `Array.Builder` has no `get` or `set`, and stock
arrays are not slices on JavaScript, so on `main` every gap move would copy.
The fix is for `geng` alone. `main` keeps the per-comment copy, and the
register records that (§CM6).
§CM8 corrects this: what the built code needs of the runtime is an append in
place and a view, not `Builder.get` and `set`, and both can be had in plain
Gren on `main` (D771).

## CM5 · What to measure when it is built

- The table in §CM1, again: every shape linear in instructions, natively and
  on node, and `lst` and `rec` back from 3–4 GB.
- How often the gap moves back, and how often the repair writes a role, over
  the shapes and over the real sources (`bench/native-fmt`'s default
  directories).
- The formatter over the real sources: no slower than at `63a4a89`.
- The scaling gate's two `comments` `line` rows (`expected.tsv`), which
  should stop flagging and come out of the list.

## CM6 · Gilbert's answers, 2026-10-17

- **D769 · Build the open path (§CM4).** Gilbert: "yes".
- **D770 · On `gren-format-lib`'s `geng` branch alone.** `main` keeps the
  copy. This differs from §SW35's fixes, which went to both branches, because
  stock core has neither `Builder.get` and `set` nor a slice `Array`. A
  register row records that `main` is still quadratic here.

## CM7 · Built, 2026-10-17

It was built as §CM4 describes. All of it is in `gren-format-lib`:

- **`Formatter.Logical.Comments`.**
  - `CommentState.target` is an `Open`, and so is every level below it.
  - `insertCommentIntoLevel` reads its children through `kidsGet`.
    - When the comment goes into the open child, it recurses into that child
      and updates the node's bounds from the child's summary.
    - Otherwise it closes that child. Then either `descendInto` moves the gap
      to the owner and opens it, or the comment is inserted at this level.
  - `insertAmongChildren` moves the gap to the insertion point (`moveGap`)
    and answers the two halves. `repairTornGapRun` reads across the gap and
    writes back only a role that changed.
  - `classifyCommentKind` and `gapRunCrossesTogether` take each side as a
    `Seq`.
  - `lastIndexAtOrBefore` and `lastLinkMaxRow` read through a `get`.
  - `tryLeadingGluedAttach` asks about the target through its direct
    children and closes it only to glue a comment to it. `restoreState` is
    gone, and `attachAt` does the rest.
- **`Formatter.Logical.LogicalPrintingTree`.**
  - `lpnReplaceChildrenGrownParts` is the bounds update over parts, and
    `lpnReplaceChildrenGrown` is now a call to it.
  - `lpnWithChildren` sets the children, once they are joined.

### CM7.1 · The output is the same

- The library's 391 tests pass.
- `gen-random.py -n 20000 --diff-against` the CLI built from `63a4a89`
  finds no `layout-drift`: every one of the 20,000 modules comes out byte for
  byte as before.
- It reports 15 `break-ignored` findings, a layout oracle's. For each, its
  input, its shrunk input and its unbroken form were formatted by both CLIs
  with `--show`, and the 45 outputs are the same. They are the old
  formatter's findings, as §SW35.2's 18 were.
- Over core's and the compiler's sources, the native driver lists the same 59
  files as not formatted as the old one does.

### CM7.2 · What it costs

Native instructions, and native and node at 16,000 on a quiet machine (wall
time, peak resident set). The 64,000 column was measured while the
differential run used 12 CPUs, which moves wall time but not the
instructions.

| shape | 4,000 | 16,000 | 64,000 | native 16,000 | node 16,000 | before, native and node |
|---|---:|---:|---:|---:|---:|---|
| `body` | 0.39 G | 1.67 G | 7.25 G | 0.18 s, 57 MB | 0.73 s, 164 MB | 13.6 G; 1.05 s, 90 MB; 1.87 s |
| `lst` | 1.17 G | 4.62 G | 18.4 G | 0.37 s, 84 MB | 1.68 s, 266 MB | 103 G; 8.56 s, 3.39 GB; 19.8 s |
| `lstb` | 1.24 G | 4.81 G | 19.3 G | 0.39 s, 95 MB | 1.77 s, 253 MB | 103 G; 7.36 s, 167 MB |
| `rec` | 1.81 G | 7.36 G | 29.6 G | 0.59 s, 132 MB | 2.55 s, 308 MB | 104 G; 9.52 s, 3.86 GB; 20.8 s |
| `let` | 2.12 G | 8.42 G | 33.6 G | 0.67 s, 137 MB | 2.84 s, 343 MB | 39.9 G; 2.98 s, 220 MB; 8.62 s |
| `decls` | 3.71 G | 14.9 G | 63.2 G | 1.17 s, 230 MB | 5.63 s, 764 MB | 15.5 G; 1.25 s, 237 MB |
| `lstrec` | 2.96 G | 12.0 G | 47.7 G | 0.92 s, 187 MB | 3.80 s, 360 MB | 27.7 G; 2.08 s, 207 MB; 4.07 s |

Every step is ×3.9 to ×4.3, which is linear. `decls` was already linear, and
it does not move.

§CM5's two counts come from a build that wrote a `Debug.log` line at each.
That build was used for counting only and was never committed.

- **Backward gap moves.** The shapes at 4,000 make 2 backward moves in
  `body`, each copying nothing, and none anywhere else. Over the real sources
  there are 206, which copy 438 children in all, 26 at most at once. They are
  what §CM4 expected: the comment after a redirect into a body lands inside
  that body.
- **Repair writes.** None, in the shapes or in the real sources.

Over the real sources the formatter takes 13.73–13.82 G instructions and
2.18–2.25 s, three runs each, against 13.78–13.80 G and 2.18–2.24 s at
`63a4a89`. That is the same.

### CM7.3 · What is left

- **`main` still copies (D770).** It is registered. D771 reverses this
  (§CM8).
- **The scaling gate.** Its two `comments` `line` rows on `fmt-native`,
  `allocated` and `instructions`, are out of `harness/scaling/expected.tsv`,
  since they no longer flag.

## CM8 · The port to `main`, 2026-10-18

- **D771 · Port the open path to `gren-format-lib`'s `main` too.** Gilbert:
  "Yes, record it, and then proceed with the fix". This reverses D770.

D770's reason was that stock core has neither `Builder.get` and `set` nor a
slice `Array`. The first half does not describe what was built: §CM4 set the
`Builder` aside, and 8c2088c uses none. Everything in it compiles on stock
Gren: the `Open` levels, closing a level when a comment leaves it, the
`Seq`-taking classifiers, the repair across the gap and
`lpnReplaceChildrenGrownParts`. What it takes from Geng's runtime is a cost,
in two places:

- `before ++ Array.takeFirst k after` is an append in place on Geng, since
  `before` ends where its buffer is used to (D703). On stock JavaScript it
  copies `before`.
- `Array.dropFirst k after` is a view on Geng. On stock it copies the rest.

So the same code on `main` would give the same output and stay quadratic.
The decision planned to put each half behind a type of its own, `after` a view
and `before` a stack of power-of-two arrays. What was built is one type for
both (§CM8.1).

### CM8.1 · Built, 2026-10-18

It is `gren-format-lib` 5f3036b on `main`: the open path, 8c2088c applied to
`main`, with its conflicts resolved
against `main`'s effect-module code (`moduleWhereCloseRow`, which reads the
declaration's children and now reads them through `openDirectChildren`).
Then:

- **`Formatter.Logical.Seq`, new.** A `Seq a` is an array of windows, each an
  array with a start and an end, one after another, none empty. Taking the
  front or the back of one narrows or drops windows and copies nothing, and so
  does appending two. `push` adds a window of one element and joins the last
  two windows while the one before the last is less than twice as long as the
  last. A join grows every element's window by half at least, so an element is
  copied O(log n) times, and there are O(log n) windows for `get` to walk.
  `set` copies the one window it writes into.
- **Both halves of an `Open` and of a `Split` are `Seq`s.** Moving the gap
  forward by k pushes the k windows `takeFirst` gives. Moving it back is a
  `takeFirst` of `before` and an append onto `after`, which copies nothing,
  where §CM4 expected it to cost O(n). The repair's sides, the classifiers'
  sides and `lpnReplaceChildrenGrownParts`'s parts are `Seq`s too, which on
  Geng were arrays of arrays.
- **An open node's summary** has its first child alone as its children, which
  is empty exactly when its children are. On Geng it has the whole of
  `before`, or of `after`.

Three copies on `main` that Geng's runtime had made cheap came out of the
profile, and are fixed the same way:

- **`commentKeepsRowAtTypeArrow`** did an `Array.popLast` of everything before
  the comment, for each comment. It takes the `Seq`.
- **The top level's `rest`**, the declarations not yet reached, was resliced
  with `Array.dropFirst` at each declaration that took a comment, copying
  every declaration after it. It is a `Seq`, and so is what
  `tryLeadingGluedAttach` searches, where `[ target ] ++ rest` copied it for
  each block comment. `attachAt` shares the rest of it, where `Array.set`
  copied it. This was all of `decls`' growth in placement.
- **`pastSynthesizedExposing`**, which only `main` has, scanned every sibling
  before the comment for each comment, being a value of `classifyCommentKind`'s
  `let`. It is a function, asked only in a module header's branch.

### CM8.2 · The output is the same

- The library's 415 tests pass, and the `gren-format` CLI's 93 pass on it.
- `gen-random.py -n 20000 --diff-against` the stock CLI built from `main` at
  `a4b4f49` finds every module byte for byte the same. Its first run reported
  11 findings on seeds 230 to 242. The CLI's own tests had rebuilt the app
  under it, and the new build printed nothing for those seeds. All 13 seeds
  re-run clean.
- Over core 7.4.2's, `compiler-common` 3.0.0's, `node` 6.1.0's and
  `gren-format-lib` 1.1.1's sources, 96 files and 51,113 lines,
  `gren-format --diff -r` gives the same output under both CLIs.

### CM8.3 · What it costs

The CLI on node 22, `--show` (which formats twice), stock `gren` 0.6.6 and
core 7.4.2. Placement is `lptAddComments`' time in a `--cpu-prof` profile.

| shape | placement 4,000, before → after | placement 16,000, before → after | whole run 16,000, before → after |
|---|---|---|---|
| `body` | 0.23 → 0.13 s | 2.92 → 0.32 s | 7.69 → 5.07 s |
| `lst` | 0.49 → 0.16 s | 24.4 → 0.58 s | 34.7 → 8.49 s |
| `lstb` | 0.89 → 0.29 s | 30.5 → 1.03 s | 40.6 → 6.36 s |
| `rec` | 0.93 → 0.18 s | 25.9 → 0.59 s | 41.5 → 10.3 s |
| `let` | 0.34 → 0.14 s | 4.07 → 0.47 s | 38.0 → 31.4 s |
| `decls` | 0.17 → 0.22 s | 3.08 → 0.66 s | 86.1 → 81.9 s |
| `lstrec` | 0.13 → 0.18 s | 0.49 → 0.52 s | 20.5 → 20.6 s |

Placement steps ×2.5 to ×3.6 from 4,000 to 16,000, where it stepped ×12 to
×50 in every shape but `lstrec`. The real sources take 9.79–10.24 s, three
runs, against 9.89–10.37 s before: the same.

### CM8.4 · What is left: the parse

The whole run is still quadratic, and now it is the parse: 72 of `decls`' 82 s
and 27 of `let`'s 31 s. In `decls`, 66% of the parse is core 7.4.2's
`String.Parser.Advanced.findSubString`, which for each line comment slices
off the rest of the file (§SW34.1). It is fixed in core 7.5.0, which the stock
CLI cannot take yet (`open-items.md`). Most of the rest is `compiler-common`
3.0.0's loops, which push onto an `Array`. Robin opened compiler-common#40 for
them from `docs/upstream/compiler-common-parser-loops-are-quadratic.md`'s
reproduction, and `fbb5972` fixes them on `compiler-common`'s `main`, not yet
released: 80,000 declarations parse in 1.6 s where they took 12.9 s, each
doubling ×2. It leaves record patterns quadratic and slower than before,
64,000 fields 19.7 s where 14.4 s, which the report now records as a note for
#40. `fbb5972` needs core 7.5.0, so the stock CLI gets both fixes only once it
runs on a core past 7.4.2. Not to be fixed in the library (Gilbert,
2026-10-18), and registered.

### CM8.5 · Why the stock CLI fails on core 7.5.0 and 7.6.0

§SW34.2 found the stock CLI exiting 0 with no output on core 7.5.0, and
failing 15 of its 93 tests on 7.6.0, and did not look for why. That keeps it
on 7.4.2 and its quadratic `findSubString`. Built with `gren` 0.6.6 against
`main` with this port, on node 22:

- **On 7.5.0 it is core#174.** Even `--version` prints nothing. A probe at the
  scheduler's guard for a binding already running, the guard `e7ac919`
  removes in 7.6.0, fires once and the process ends there: a binding run a
  second time stops the program, which is core#174, filed from here and fixed
  in 7.6.0.
- **On 7.6.0 it is a new core bug.** Any line comment that does not start at
  offset 0 fails to parse: `-- c` above an import, below one, or above a
  declaration. `d90f90d`, 7.5.0's fix for core#158, rewrote `findSubString`
  to search with `String.unitFirstIndexOfFrom offset`, which answers an index
  into the whole string, and then sets `newOffset = offset + idx`. So
  `chompUntil`, `chompUntilEndOr` and `lineComment` stop as far past their
  target as the offset they started at, and `compiler-common`'s whitespace
  parser loses the line after every comment but one at the start of the file.
  Changing that one expression to `newOffset = idx` in the CLI's compiled
  JavaScript makes all 93 tests pass. It is reported as
  `docs/upstream/core-chompuntil-counts-its-offset-twice.md`, with its
  reproduction in `gren-bug-reports/2026-10-18-chompuntil-skips-ahead`;
  the tracker had nothing for it, and Gilbert filed it as core#175. The fork never took `d90f90d`
  (`upstream-seen.tsv`), since its parser counted code points already, so
  Geng does not have the bug.

Fixed, 7.6.0's `findSubString` is linear, since it searches from the offset
and slices only to the match. The patched 7.6.0 CLI against the 7.4.2 one, at
16,000 items, with the output the same:

| shape | core 7.4.2 | core 7.6.0, `findSubString` fixed |
|---|---:|---:|
| `body` | 5.07 s | 1.36 s |
| `lst` | 8.64 s | 4.71 s |
| `let` | 31.6 s | 7.94 s |
| `decls` | 82.3 s | 10.3 s |
| `lstrec` | 20.5 s | 10.6 s |

What is left is mostly `compiler-common` 3.0.0's loops (§CM8.4), whose fix
needs core 7.5.0 or later, so a CLI on a fixed core could take both.

