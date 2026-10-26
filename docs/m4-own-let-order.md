# M4 · In what order do a `let`'s bindings run? (2026-10-25)

Status: **answered 2026-10-25: A** (D941, `m4-own.md` §OW19); built with
D934 the same day (§OW20). Found while starting D934 (`m4-own.md`
§OW15), which makes a record's fields run in the order they are written so
that no ownership rule depends on what a field is called. A `let` run has the
same problem, for a different reason, and D934 as decided does not cover it.
This document gives the examples, each one run today, so the question can be
answered without reading the code. Nothing here is built.

## The question

When two bindings of one `let` do not use each other, which runs first?

```gren
let
    zebra =
        Debug.log "zebra, written first" 1

    apple =
        Debug.log "apple, written second" 2
in
zebra + apple
```

Today Geng runs `apple` first, because "apple" sorts before "zebra". Should it
run `zebra` first, as written?

## What happens today, measured

A temporary corpus case logged from two `let` bindings, two fields of a record
literal and two fields of a record update, each pair written `zebra` then
`apple`. The order the lines came out, on each target:

| | stock Gren 0.6.6 | Geng on node | Geng native | Geng on the BEAM |
|---|---|---|---|---|
| `let` bindings | **zebra, apple** (as written) | apple, zebra | apple, zebra | apple, zebra |
| record literal | apple, zebra | apple, zebra | apple, zebra | apple, zebra |
| record update | apple, zebra | apple, zebra | apple, zebra | apple, zebra |

So:

- **Records run in name order everywhere, stock Gren included.** That is what
  D934 changes.
- **Lets run as written in stock Gren, and in name order in Geng.** Geng made
  that change itself, in C14 (D79, `core.md`), which pins the order of every
  list of bindings so that a front end written in Geng can produce
  byte-identical Core. Its rule: dependencies first; where several bindings
  are ready, **the one with the least name** goes first.

A binding that uses another always runs after it, in every column. Only
bindings that do not depend on each other are affected.

## Why ownership cares

A builder may be looked at before it is moved, and not after (D920). So
whether a read comes before a move decides whether a program is accepted.
When two independent bindings run in name order, the names decide.

These four functions were checked with the census, which judges Core's order
as the checker would (`bench/own/census.patch`, `GENG_OWN_BORROW=1`,
`GENG_OWN_OPEN=1`):

```gren
-- REFUSED by the census: read-after
letRefused : Builder Int -> { n : Int, b : Builder Int }
letRefused b =
    let
        n =
            Builder.length b          -- read, written first

        b2 =
            Builder.pushLast 1 b      -- move, written second
    in
    { n = n, b = b2 }


-- accepted: the same code, with the second binding called `pushed`
letAccepted : Builder Int -> { n : Int, b : Builder Int }
letAccepted b =
    let
        n =
            Builder.length b

        pushed =
            Builder.pushLast 1 b
    in
    { n = n, b = pushed }
```

`b2` sorts before `n`, so the push runs first and the read comes after it:
refused. `pushed` sorts after `n`, so the read runs first: accepted. The
census says exactly that:

```
letRefused    b    read-after    Main:15:32 Main:12:28
```

and nothing for `letAccepted`. Records do the same, which is what D934
already fixes:

```gren
-- REFUSED: `items` sorts before `size`, so the push runs first
recordRefused b =
    { size = Builder.length b, items = Builder.pushLast 1 b }


-- accepted: `count` sorts before `items`
recordAccepted b =
    { count = Builder.length b, items = Builder.pushLast 1 b }
```

**Today every one of these gives the right answer** (the program printed
`3 4` for each), because D903's builder keeps what each write replaced, so a
read after a push still sees the old length. That cover is exactly what the
checker is meant to let us remove (§OW16.5). Once a builder is written in
place, `letRefused` without a checker would answer `n = 4`, the length after
the push, though it was written to read first. So the checker must judge the
order the program really runs in. It cannot use an order of its own, such as
source order, while Core runs name order: that would accept `letRefused` and
then run it wrong.

**Nesting does not help.** Writing the read in one `let` and the push in a
`let` inside it:

```gren
nestedLet b =
    let
        n =
            Builder.length b
    in
    let
        b2 =
            Builder.pushLast 1 b
    in
    { n = n, b = b2 }
```

is merged by lowering into the same run and put in the same order. The census
refuses it the same way (`nestedLet  b  read-after`).

## The options

### A · A `let` run's ready bindings go in written order (proposed)

Change C14's tie-break for `let` runs only: dependencies first, as now; where
several bindings are ready, **the one written first** goes first. Modules'
definitions and a linked program's bindings keep the least name.

- `letRefused`, `letAccepted` and `nestedLet` are all accepted, under any
  names, and run as written. With D934, records do too. No ownership rule
  mentions a name.
- `Debug.log` in a `let` comes out in the order written, as it does in stock
  Gren today.
- It is reproducible in any language, which is what C14 is for: a `let` run
  is all in one file, and since shadowing is forbidden (D63) no two bindings
  share a position. Lowering already keeps each binding's position; it uses
  it today only for a destructuring that binds no name
  (`_ = Debug.log "here" x`), which C14 already orders by where it is
  written.
- C14 itself considered source order and set it aside for one reason: a
  linked program's bindings come from many modules with no common source
  position, so that level needs names, and "one rule at three levels" was
  worth more than the author's order. That reason holds for modules and the
  program. It does not hold for a `let` run. The other reason C14 gives, that
  a backend re-sorts the list anyway, is not what the probe shows for a
  `let`: on node, natively and on the BEAM, its lines came out in Core's
  order.
- Cost: Core moves wherever a `let` has two independent bindings whose names
  are not already in written order. `core-golden` will count it; every
  output stays the same except `Debug.log`'s order. How much moves is not
  measured yet.

### B · Keep name order, and refuse a read and a move of one builder in two independent bindings

The language stays as it is, and the checker refuses the pair whichever way
the names sort, since otherwise the names would decide. `letRefused` and
`letAccepted` are both refused, and nesting is no way out. The program has to
make the push depend on the read, for instance by doing both in one binding:

```gren
letRewritten b =
    let
        n =
            Builder.length b
    in
    { n = n, b = Builder.pushLast 1 b }
```

Draft error:

```
-- OWNERSHIP ------------------------------------------------ src/Main.geng

`b` is read in one binding of this `let` and moved in another:

12|             Builder.length b
                               ^
15|             Builder.pushLast 1 b
                                   ^
Bindings that do not use each other run in the order of their names, not in
the order they are written, so the read may come after the move. Do the
read and the move in one binding, or make the move use the read's result.
```

This refuses the most natural way to write it, and the reason it gives is
one a reader cannot see in the code.

### C · Do nothing

The checker follows name order. `letRefused` is refused and `letAccepted`
accepted, and renaming a variable can make a program stop compiling. Listed
for completeness.

| | `letRefused` | `nestedLet` | depends on names | `Debug.log` in a `let` | Core moves |
|---|---|---|---|---|---|
| A | accepted | accepted | no | as written, as stock Gren | yes |
| B | refused | refused | no | name order | no |
| C | refused | refused | yes | name order | no |

## Leaning

**A, built together with D934.** It is the same reasoning you gave for
records in Q2: judge a program in the order the reader sees. A `let` is where
that order is most visible, and stock Gren already runs it that way. It is one
change to lowering beside D934's, so it costs one gate run, not two.
