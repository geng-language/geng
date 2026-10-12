# Keeping Geng programs linear

*First draft, 2026-10-11. For people writing Geng. The examples are real ones,
from `geng fmt`'s formatter (`gilramir/gren-format-lib`) and from the Geng
compiler, and every number in this document was measured; the design documents
named in brackets say how.*

A program is **linear** when twice the input costs about twice the time. One
that is **super-linear** — quadratic, or worse — hides well: at a hundred items
nobody notices, at a thousand it is a second, and at ten thousand it is a
minute. `geng fmt` had a dozen such places. Each was a few lines that looked
harmless, and most of them were the same few mistakes. This page is those
mistakes, what they cost, and what to write instead.

The short version:

1. Do not grow an `Array` one element at a time. Build it whole, or use
   `Array.Builder`.
2. Every binding in a `let` is computed, whether it is used or not.
3. Do not look at everything before an item, for every item.
4. Do not recompute a summary of a whole collection after changing one part
   of it.
5. Do not make data, or recursion, as deep as the input is long.

## How to tell

Time the program at one size and at four times that size. Linear code takes
about four times as long; quadratic code takes about sixteen. Use sizes large
enough that the run takes a second or more, or start-up will hide the
difference.

Then profile it. On the JavaScript target, `node --cpu-prof` writes a profile
any Chromium-based browser's dev tools can open. The signature of the first
mistake below is unmistakable: `Array.pushLast`, `Array.pushFirst` or
`Array.append` near the top, called from a function named like `foldlHelp`, and
a large share of the time in the garbage collector.

## 1. Growing an array one element at a time

`Array` is immutable, so `Array.pushLast x array` makes a new array: it copies
every element of the old one and adds `x`. In a fold, that copy happens once
per element, and building an array of `n` elements copies about `n * n / 2`
of them.

```gren
squares : Array Int -> Array Int
squares numbers =
    Array.foldl (\n acc -> Array.pushLast (n * n) acc) [] numbers
```

Building 20,000,000 elements in arrays of 10,000, each array built by a fold
like this one ([`m3-array.md` §AR6]):

| | `Array.pushLast` | `Array.Builder` |
|---|---:|---:|
| native | 59.0 s | 0.28 s |
| node | 41.0 s | 0.31 s |

At ten elements a push costs three times a builder's on node; at a thousand it
costs sixteen times; at ten thousand, 130 times.

**What to write instead.** If each element depends only on the input element,
the result is a whole-array operation, and those are linear:

```gren
squares numbers =
    Array.map (\n -> n * n) numbers
```

`Array.map`, `Array.indexedMap`, `Array.map2`, `Array.keepIf`,
`Array.mapAndKeepJust` (map and drop the `Nothing`s), `Array.flatten`,
`Array.slice`, `Array.takeFirst` and `Array.dropFirst` each go over the array
once.

If the loop really is sequential — each step depends on what came before —
build into an `Array.Builder` and turn it into an `Array` once, at the end:

```gren
import Array.Builder as Builder

runningTotals : Array Int -> Array Int
runningTotals numbers =
    let
        step n acc =
            { total = acc.total + n
            , built = Builder.pushLast (acc.total + n) acc.built
            }
    in
    Array.foldl step { total = 0, built = Builder.empty (Array.length numbers) } numbers
        |> .built
        |> Builder.toArray
```

A `Builder` is fast because it is changed in place, so **use each one once**:
pass it on to the next step and do not read the old one again. Code that keeps
an old builder and pushes onto it a second time still gives the right answer,
but that push copies, and nothing warns you. `Builder.empty`'s `Int` is a hint
of the final length; it is not a limit.

The same mistake comes in other spellings, and all of them were in `geng fmt`:

- `acc ++ [ x ]`, or `acc ++ more`, in a fold. Same cost as `pushLast`;
  `Builder.append more acc` is the builder's version.
- `Array.pushFirst x acc` in an `Array.foldr`. The trailing-comment pass split
  a node's children this way, and with 64,000 children it was a quarter of the
  run. A search and two slices replaced it:

  ```gren
  trailingStart =
      when Array.findLast (\c -> not (isCommentNode c)) children is
          Just found ->
              found.index + 1

          Nothing ->
              0

  front =
      Array.takeFirst trailingStart children

  trailing =
      Array.dropFirst trailingStart children
  ```

- A loop that takes `Array.popFirst` of what is left, or `Array.dropFirst 1`,
  at every step. Each step copies the rest. Walk by index with `Array.get`
  instead; that took 141 MB of allocation out of `geng fmt`
  ([`m3-array.md` §AR5]).

**Examples from `geng fmt`.** A chain of 64,000 `+` operators, one a line, took
28.0 s to format once. Three folds pushed onto an array: the precedence groups
of the chain, once while reading it and once while laying it out, and the
trailing-comment split above. With a `Builder` in the first two and slices in
the third it takes 2.4 s. A chain of 32,000 terms on one line took 4.9 s, from
two more such folds in laying it out on one row; it takes 1.3 s. A `let` of
16,000 definitions took 7.5 s, 41% of it in pushing each finished output row
onto an array; with a `Builder` it takes 3.8 s ([`m3-sweep.md` §SW35, §SW36]).

**A step that only adds to the end.** Many folds take each input item and push
what it becomes, and nothing else: the step never reads the accumulator. Then
the step does not need the accumulator at all. Write a function from one item
to what it adds, and let one function do the collecting, once:

```gren
-- Before: each step is handed every node so far, and copies it.
folderInsertField : Field -> Array Node -> Result String (Array Node)
folderInsertField field acc =
    insertField field
        |> Result.map (\node -> Array.pushLast node acc)

-- After: each step answers what it adds.
insertField : Field -> Result String Node
```

`geng fmt` has two such collectors, for steps that can fail: one for a step that
adds one node, and one for a step that adds an array of them, which goes into a
`Builder` with `Builder.append`. Moving fifteen of the formatter's folds onto
them took a call of 64,000 arguments on one line from 72 s to 3.7 s, and a
record of 64,000 fields from 24 s to 6.6 s ([`m3-sweep.md` §SW37]).

**Linear is not the end of it.** The first version of the one-node collector
made three passes: `Array.map` of the step over the input, `Array.findFirst` for
an `Err`, and `Array.mapAndKeepJust` for the values. Each pass is linear, but
together they made a `when` of 16,000 branches take 5.0 s and 960 MB where the
quadratic fold had taken 3.9 s and 400 MB. One `Array.foldl` into a `Builder`
sized to the input takes 3.8 s and 383 MB. Measure a rewrite against what it
replaces, at the sizes that matter, and not only for its growth.

**A parser that builds an array.** The same rules hold inside a
`Parser.loop`, with one more catch: the parser's combinators are values,
built before they run. `Parser.succeed (Parser.Done (Builder.toArray b))`
converts the builder when the `oneOf` holding it is *built*, on every pass of
the loop, not when that branch matches, and the next push then has to copy the
builder. Measured on 40,000 declarations: 9.7 s written that way, 0.9 s with
the conversion behind the token that ends the loop ([`m3-array.md` D594]).

## 2. A `let` computes every binding

Geng is strict: everything in a `let` is computed before the body runs,
including what only one branch of the body reads.

```gren
classify comment before =
    let
        -- A fold over every sibling before the comment.
        lastCodeRow =
            Array.foldl (\n acc -> max acc (lastRow n)) -1 before
    in
    if isBracketContainer then
        bracketRole comment

    else if row comment > lastCodeRow then
        LeadsLine

    else
        TrailsPrevious
```

Here the fold runs for the bracket case too, which never reads it. The
formatter's comment classifier had about a dozen such bindings, three of them
folds over every earlier sibling and one a walk over the next item's whole
subtree. It ran once for every sibling of every comment, so each of those folds
made the comments of one body quadratic.

**What to write instead.** Make the binding a function, and call it where it is
needed. A `{}` argument is the usual way to say "this takes nothing; it is only
delayed":

```gren
    let
        lastCodeRow {} =
            Array.foldl (\n acc -> max acc (lastRow n)) -1 before
    in
    ...
    else if row comment > lastCodeRow {} then
```

That, together with the next two fixes, took 4,000 line comments in one function
body from 4.65 s to 0.50 s ([`m3-sweep.md` §SW34]).

The same applies to arguments: `f (expensive x)` computes `expensive x` before
`f` starts, whether `f` looks at it or not.

## 3. Looking at everything before an item, for every item

A loop that, for each item, folds or searches over all the items before it (or
after it) is quadratic even when every operation in it is linear.

Three ways the formatter did it, and what replaced each:

- **Asking each item about all its later siblings.** Inserting a comment
  asked every child whether any later child started before the comment, a fold
  over the rest for every child. The answer is the same for all of them — the
  index of the last child that starts at or before the comment — so it is now
  computed once. 1,000 comments in a body went from 65.3 s to 0.53 s
  ([`m3-sweep.md` §SW33], D665).
- **Slicing off everything before an item and folding over it.** Pairing each
  item with the comments leading it took a slice and a fold over every earlier
  item, for each item. One pass in each direction now records, for every index,
  where its comment run ends and which comment leads it; that had been half of
  the formatter's time on 4,000 comments ([`m3-sweep.md` §SW34], D668).
- **Searching from one end, every time.** Comments arrive in source order, so
  finding where each goes by searching from the end costs the items after it,
  and a list's comments are quadratic. The children are in source order, so a
  binary search finds the place in a logarithm. With the next fix it took
  16,000 commented list items from 52.6 s to 18.4 s ([`m3-sweep.md` §SW35]).

The standard library had one of these too. In `gren-lang/core` 7.4.2,
`String.Parser.Advanced.findSubString` sliced off the rest of the input and
listed every newline in it, each time it was called; a parser that calls it for
each line comment is quadratic in the file. 4,000 declarations each with a
comment took 6.4 s to format against 2.4 s without the comments. It is fixed
upstream in core 7.5.0 ([`m3-sweep.md` §SW34]).

## 4. Recomputing a summary after every change

The formatter's tree caches, on every node, a summary of its subtree: its first
and last positions, its range of rows, whether it holds a comment. Placing a
comment rebuilt the node it landed in, and the rebuild recomputed that summary
over all the node's children. One node with many comments is then quadratic,
however fast each recomputation is.

The fix is to update the summary from what changed: the new range of rows is the
old one widened by the child that grew. It needs care, because the update has to
give exactly what the recomputation would. The formatter's version
(`lpnReplaceChildrenGrown`) checks the conditions under which the shortcut is
exact — the removed child's rows lie inside the added one's, and no bracket was
added or removed — and recomputes when they do not hold. Each of its doc
comment's three conditions says why it is enough.

Two things learned doing it:

- **Small cases do not need the shortcut, and pay for it.** On a node of two
  or three children, the tests and the record update cost more than recomputing.
  The formatter recomputes at 16 children or fewer; without that cutoff an
  operator chain, whose nodes have two children each, took 60% longer.
- **Check that it gives the same answer.** Run the old and the new code side by
  side on the same inputs and compare. Doing that for the binary search above
  found one container whose children are *not* in source order — an `import`'s
  `as` and alias are placed after its `exposing` list — and it is now searched
  the old way.

What the formatter still does is copy: placing a comment copies the array of the
node it lands in, which holds every item and every comment placed so far. That
is now 69% of the time for 16,000 commented list items. Placing all of one
node's comments in a single pass would remove it.

## 5. As deep as the input is long

Recursion that goes one level deeper for each element of the input is linear in
time, but it is limited by the stack, and the stack differs by target:

| target | how deep recursion can go |
|---|---|
| JavaScript, on node | about 1 MB of stack by default: a few thousand frames, fewer for large functions |
| native | the program runs on a thread with a 1 GiB stack |
| BEAM | the stack grows on the heap, until memory runs out |

On node, `geng fmt` failed with `RangeError: Maximum call stack size exceeded`
on an expression of 2,000 `+` operators. Two kinds of depth were behind it.

**Data as deep as the input.** The parser stores `a + b + c` as `(a + b) + c`,
one level per operator, and the formatter's own tree kept the chain nested the
other way: each `op operand` step held the rest of the chain. Every function that
walked the tree — comments, conversion, rendering, comparison — recursed once
per operator, and the kth comment of a chain went down k levels to reach its
place. The tree now holds a chain flat: the first operand, then one `op operand`
node for each operator, side by side. A chain of 4,000 commented terms took
13.7 s on a raised stack and now takes 0.9 s on the default one; at 16,000 it ran
out of memory and now takes 5.2 s ([`m3-sweep.md` §SW36]).

When you design a type, ask how deep a value of it gets as the input grows. A
list of steps is better as an `Array` of steps than as a step holding the next
one.

**Recursion over data you cannot change.** The parser's tree is left-nested
and stays so. Walking down it is a loop if the recursive call is a **tail call**:
the last thing the function does, with nothing left to do after it returns.
The compiler turns a function's calls to itself in tail position into a loop on
the JavaScript and native targets, and the BEAM does the same.

Before — the recursive call is in the middle of building the result:

```gren
flattenBinop expr =
    when expr.value is
        Binops { left, operator, right } ->
            let
                rest =
                    flattenBinop left
            in
            { operands = Array.pushLast right rest.operands
            , ops = Array.pushLast operator rest.ops
            }

        _ ->
            { operands = [ expr ], ops = [] }
```

After — what was built so far is passed along, so the call is the last thing:

```gren
flattenBinop expr =
    flattenBinopHelp expr (Builder.empty 0) (Builder.empty 0)


flattenBinopHelp expr rightOperands rightOps =
    when expr.value is
        Binops { left, operator, right } ->
            flattenBinopHelp left (Builder.pushLast right rightOperands) (Builder.pushLast operator rightOps)

        _ ->
            { operands = Array.pushFirst expr (Array.reverse (Builder.toArray rightOperands))
            , ops = Array.reverse (Builder.toArray rightOps)
            }
```

(It also fixes the first mistake: the old version pushed onto an array at
every level.)

A call is only a tail call if nothing waits for it. A call made inside a
function passed to `Result.andThen`, `Maybe.map` or a fold is not one: it runs
inside that function, and that function's frame waits. The formatter's AST
comparison first became a loop of that kind, and still overflowed:

```gren
-- Still recursion: compareLevels runs inside andThen's callback.
compareThis level
    |> Result.andThen (\{} -> compareLevels (level - 1))
```

It loops when the `Result` is matched directly, and the call is the branch:

```gren
compareLevels level =
    when compareThis level is
        Err e ->
            Err e

        Ok {} ->
            compareLevels (level - 1)
```

**A value that grows with the depth.** The comparison also built a string at
every level, naming where it was — `"binop.left binop.left binop.left …"` — so
each level's string was as long as the depth. It now writes the depth as a
number, `binop.left*3`. When a value like that is only needed to report a
failure, build it when the failure happens. The Geng compiler's Core reader
does this with the path to the field it is reading: it keeps the path as a chain
of `{ segment, parent }` and turns it into an array only to report an error,
which took 264 MB out of the compiler compiling itself ([`m3-array.md` §AR5],
D586).

## The same code on different targets

A quadratic costs differently on each target, and not always in the order you
would guess. Copying a long array is slower natively than on node: an array of
10,000 32-bit `Int`s is 40 KB, too large for the native collector's young
generation, so each copy is allocated old and paid for by full collections —
65% of that run was the collector marking ([`m3-array.md` §AR11]). Measure on
the target you ship.

## A checklist for review

- A fold whose accumulator is an `Array` that grows: `pushLast`, `pushFirst`,
  `++`. Use a whole-array function or an `Array.Builder`, and use the builder
  once.
- A `let` binding that does real work but is read by only some branches. Make
  it a function of `{}`.
- Inside a loop over items, a fold, search or slice over the items before or
  after the current one. Compute it once, in a pass of its own, or search a
  sorted array by bisection.
- A cached summary recomputed over a whole collection after each change.
  Update it from what changed, and fall back to recomputing when you cannot
  show the update is exact.
- A data structure that nests once per input element, or a recursion that
  does. Make the data flat, and make the recursion a tail call — and check that
  the call is really in tail position, not inside a callback.
- A string or array built at every level of a recursion, to describe where it
  is. Build it only on failure.

When you change code like this, compare its output with the old code's on many
inputs before you trust it. Every fix on this page was checked that way, and
one of them was wrong until it was.

[`m3-array.md` §AR5]: ../m3-array.md
[`m3-array.md` §AR6]: ../m3-array.md
[`m3-array.md` §AR11]: ../m3-array.md
[`m3-array.md` D594]: ../m3-array.md
[`m3-sweep.md` §SW33]: ../m3-sweep.md
[`m3-sweep.md` §SW34]: ../m3-sweep.md
[`m3-sweep.md` §SW35]: ../m3-sweep.md
[`m3-sweep.md` §SW35, §SW36]: ../m3-sweep.md
[`m3-sweep.md` §SW36]: ../m3-sweep.md
[`m3-sweep.md` §SW37]: ../m3-sweep.md
