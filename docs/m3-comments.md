# M3 · Placing comments without copying (a survey, D769)

Status: **a survey, 2026-10-17, D769, answered the same day (§CM6): build the
open path (§CM4) on `gren-format-lib`'s `geng` branch alone.** The register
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
