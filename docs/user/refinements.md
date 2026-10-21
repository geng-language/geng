# Refinement types

*Draft, 2026-10-20, written before the feature was built, so that the design
could be read the way a user would meet it, and brought up to date as it is.
For people writing Geng. Since 2026-10-21 `geng make` checks refinements on
every target and refuses a program whose facts it cannot prove (see [Where it
stands](#where-it-stands)); its errors are still plain, and the error
messages further down are drafts of step 6's, on real code, not output.
Numbers were measured on the code Geng builds.*

A refinement is a fact about an argument or a result, written in its type,
that the compiler proves at every call before the program runs:

```gren
getAt : (i : Int where 0 <= i && i < Bytes.length b) -> (b : Bytes) -> UInt8
```

`getAt` needs no `Maybe` and no bounds check, because a call that might read
outside `b` does not compile. The facts are checked at compile time and then
erased: a refined program runs the same code as an unrefined one, with no
check added at run time.

The short version:

1. Name an argument or the result with `(name : Type)`, and refine it with
   `where` and a predicate. A predicate may name any argument of the same
   signature, before or after it, and a `let`'s may also name the arguments
   of the signatures around it.
2. A predicate is integer arithmetic and comparison over arguments,
   literals and a few measures such as `Bytes.length`: nothing that has to
   run.
3. At a call, the compiler proves the predicate from what it knows there:
   the tests on the way to the call, the caller's own refinements, and the
   invariants of loops it works out for itself.
4. `Int` is 32 bits and wraps, and the checker knows it: `at + 8` that feeds
   a refined fact must be shown not to wrap.
5. An error names the requirement, the call, each fact it had and where
   from, values that break it, and a rewrite when there is a safe one.
6. In a package, changing a refinement is a semver change like changing a
   type, and `geng package bump` works out its magnitude.

## Why

Code that indexes into bytes and arrays either checks every index at run
time, answering a `Maybe` the caller cannot do anything with, or trusts a
test the author wrote and hopes it is right. The census of the code Geng
builds found both ([`m4-refine.md` §RF7]):

- **Branches that cannot happen.** Of about 350 `Nothing` and `Err` branches
  written only because a read might fail, 122 are removed by the first
  design.
- **Tests that are wrong.** `Bytes.Decode.bytes` tested `offset + n` against
  the length. With `offset = 1` and `n = 2147483647`, the sum wraps to a
  negative number, the test passes, and the read crashed on every target. A
  checker that knows `Int` is 32 bits finds that test at compile time, with
  those values. It is fixed now, as are the census's other defects
  ([`m4-refine.md` §RF15]).

## Writing a refinement

**A name**, `(b : Bytes)`, lets other refinements in the signature talk
about the argument. **A refinement**, `(i : Int where 0 <= i)`, is a name
and a predicate after `where`. A name that no refinement reads is refused
(D821): it would look as if it meant something.

```gren
-- An argument, naming an argument after it: the index stays first, as
-- `Bytes.get`'s does, and its fact names the bytes.
getAt : (i : Int where 0 <= i && i < Array.length a) -> (a : Array x) -> x

-- The result, naming the arguments.
pushLast : x -> (a : Array x) -> (r : Array x where Array.length r == Array.length a + 1)

-- A callback's argument: `initialize` promises its function an index in range.
initialize : (n : Int where 0 <= n) -> ((i : Int where 0 <= i && i < n) -> x) -> Array x

-- An array that is never empty, so its first element always exists.
firstOf : (a : Array x where Array.length a > 0) -> x
```

**A predicate holds** ([`m4-refine.md` §RF13.4], D808):

- integer literals, and the names of the signature's arguments, or the
  result's own name in the result's predicate, or a callback's arguments in
  the callback's own predicates; never a value in scope;
- a name read directly is an `Int` (D822); an argument of any other type is
  read through a measure: `core`'s sizes, `Array.length`, `Bytes.length`,
  `String.count`, `Dict.count` and `Set.count`, each applied to a name;
- `+`, `-`, unary `-`, and `*` with a literal on one side;
- `<`, `<=`, `>`, `>=`, `==` and `/=`, each comparing two numbers, never two
  conditions;
- `&&`, `||`, `not`, `True`, `False` and parentheses.

Nothing else: no function calls of your own, no records, no floats. Both
parsers refuse anything outside the list where it stands, with `BAD
REFINEMENT`.

**A predicate's arithmetic is exact** (D809). It is never run, so
`at + 4 <= Bytes.length b` means what it says over the integers, and is the
same refinement as `at <= Bytes.length b - 4`. It is the program's own
arithmetic that wraps, and the checker that watches it (below).

**Where you may write one** (D814, D816): on the arguments and the result of
a top-level or `let` signature, callbacks included. Not yet on a type alias,
a record field or an expression's annotation. Those wait until real
programs show whether they are wanted.

**Inside a `let`** (D823), a predicate may also name an argument of the
signatures around it: the name the signature gives, not the name the body's
pattern gives. Name the argument in the outer signature for the `let` to
read; a name only a `let` reads is not unused.

```gren
sum : (a : Array Int) -> Int
sum arr =
    let
        go : (i : Int where 0 <= i && i <= Array.length a) -> Int -> Int
        go i acc =
            if i < Array.length arr then
                go (i + 1) (acc + getAt i arr)

            else
                acc
    in
    go 0 0
```

The outer result and a callback's arguments are out of reach, as they are
for the outer signature's own arguments, and a `let`'s signature may not
give a name a signature around it already gives.

**Layout.** `geng fmt` keeps a refined type on one line, as it keeps every
signature, with one space around each operator (D820). A signature broken
before each `->` stays broken, one argument a line:

```gren
fixed32 :
    (b : Bytes)
    -> (at : Int where 0 <= at && at + 4 <= Bytes.length b)
    -> Int
```

## What the checker proves

**At a call**, every argument refinement must follow from what is known at
that point:

- the tests on the path to the call, `if i < Array.length a then …`;
- the refinements on the calling function's own arguments;
- the result refinements of the functions it called;
- for a loop, the facts the checker infers about it.

```gren
sum : Array Int -> Int
sum a =
    let
        go i acc =
            if i < Array.length a then
                go (i + 1) (acc + getAt i a)

            else
                acc
    in
    go 0 0
```

`getAt i a` needs `0 <= i` and `i < Array.length a`. The test gives the
second. The first comes from the loop: `go` starts at 0 and only adds 1, and
the checker finds that for itself, so nothing in `sum` is written for it.

**Inside a function**, its argument refinements are facts, and its result
refinement is something it must show at each place it returns.

**Which facts you write** (D805). An exposed function's arguments and
results are its contract, and you write them. A function that is not
exposed and calls itself, a loop, has its facts inferred. Over `core`'s
code, inference proved 23 of the 34 reads that skip a bounds check, with no
fact written ([`m4-refine.md` §RF10]). For the rest, you write a refinement
on the loop or test the index before the read.

**`Int` is 32 bits** (D799, D800, D801). Where the program's `+` or `-` feeds
a refined fact, the checker must also show that it does not wrap. This is
the check that finds the `Bytes.Decode` crash. Arithmetic that feeds no
refinement wraps as it always has and is checked for nothing. Lengths are
not capped, so two positions or two lengths added together can wrap, and
the checker says so:

| refused, may wrap | accepted, says the same |
|---|---|
| `at + 8 <= Bytes.length b` with only `at <= Bytes.length b` known | `at <= Bytes.length b - 8` |
| `(lo + hi) // 2` | `lo + (hi - lo) // 2` |

## Errors

*Drafts, on sites the census found ([`m4-refine.md` §RF12]). They are what
the design asks of a message, not output.*

Each error has five parts (D811):

1. what is required, as written in the source;
2. the call, with a caret under it;
3. what the checker knew there, each fact with where it came from;
4. values that break it, each the one nearest 0 that does;
5. what to write instead, but only when the rewrite is one the checker can
   prove means the same (D813).

The decoder's crash, as the checker would have reported it:

```
-- ARITHMETIC MAY WRAP -------------------------------- src/Bytes/Decode.geng

The test on line 396 decides whether `primSlice` may take `n` bytes from
`offset`:

396|       else if lt (primLength bites) (add offset n) then
                                         ^^^^^^^^^^^^^^
and I cannot show that `add offset n` stays inside `Int`. What I know here:

    0 <= n                       from the test on line 393
    0 <= offset                  from the refinement on `offset`
    offset <= primLength bites   from the refinement on `offset`

With `primLength bites = 1`, `offset = 1` and `n = 2147483647`, `add offset
n` wraps to -2147483648, the test is False, and `primSlice` is asked for the
bytes from 1 to -2147483648.

`lt (subtract (primLength bites) offset) n` tests the same thing and cannot
wrap.
```

A loop that can walk off the front of an array:

```
-- CANNOT SHOW A REFINEMENT ----------------- src/Compiler/Ast/Compare.geng

`getAt` reads inside the array it is given, and here I cannot show
`0 <= level`:

752|     when { fst = Array.getAt level levelsA, snd = Array.getAt level levelsB } is
                                  ^^^^^
What I know here:

    level < Array.length levelsA   inferred for the loop `compareBinopLevels`
    level < Array.length levelsB   inferred for the loop `compareBinopLevels`

and nothing about `level` from below: the loop calls itself with `level - 1`,
and with `Array.length levelsA = 0` and `level = -1` it reads before the
start.
```

When the facts need more cases than the checker tries for one call, it says
that rather than guessing:

```
-- CANNOT DECIDE A REFINEMENT --------------------------------- src/Main.geng

`getAt` reads inside the array it is given, and here I could not decide
whether `i < Array.length rows` holds:

41|         Array.getAt i rows
                        ^
The facts here need more cases than I try for one call. A test of `i`
against `Array.length rows` just before the call, or a function of its own
with the fact as a refinement, makes it one I can decide.
```

## In a package

A refinement on an exposed function is part of its type, so changing one is
a semver change. `geng package bump` and `diff` work out its magnitude by
asking which refinement implies which (D807, [`m4-refine.md` §RF11]):

| change | magnitude |
|---|---|
| an argument asks for the same thing, written another way | PATCH |
| an argument asks for less: every old call still proves it | MINOR |
| an argument asks for more, or a refinement is added to one | MAJOR |
| a result promises the same thing, written another way | PATCH |
| a result promises more, or a refinement is added to one | MINOR |
| a result promises less, or its refinement is removed | MAJOR |
| the checker cannot decide which implies which | MAJOR |

`getAt`'s `0 <= i && i < len` rewritten as `0 <= i && i <= len - 1` is a
PATCH. Keeping back the last four bytes, `i < len - 4`, is MAJOR. A published
refinement names only arguments, literals and `core`'s measures (D808), so
two versions can always be compared. The package documentation prints each
refinement as it was written (D810, D812).

## Where it stands

The work is built in eight steps ([`m4-refine.md` §RF14]):

| step | what | state |
|---|---|---|
| 1 | the syntax, in both parsers and the formatter | built (§RF16) |
| 2 | names and types: a predicate's names resolved, and the predicate checked as a `Bool` | built (§RF17) |
| 3 | refinements carried into Core, with their source text | built (§RF18) |
| 4 | the checker: conditions from Core, the decision procedure, loop inference, `Int`'s wrap | built (§RF20–§RF24) |
| 5 | a gate that puts every condition the checker decides to Z3 as well | not started |
| 6 | the errors above | not started |
| 7 | `core`'s refined functions: `getAt` for `Bytes` and `Array`, and the rest | not started |
| 8 | semver: the comparison above, and documentation that prints refinements | not started |

Today, `geng fmt` reads and lays out every form on this page. `geng make`
resolves each predicate's names and type-checks it, then proves every call,
result and callback on every target, with each loop's invariant inferred and
each sum held to `Int`'s range. A program with a goal it cannot prove is
refused, each goal on a line of its own, until step 6 gives the errors above:

```
-- REFINEMENTS NOT PROVED------------------------------------------------------

I could not prove these 5 refinements, so I stop here:

    Main.levels 51:9 getAt's i "0 <= i && i < Array.length a": refuted, with
    Array.length a = 0, level = -1
    Main.tooWeak 33:9 getAt's i "0 <= i && i < Array.length a": refuted, with
    Array.length a = 0, i = -1
    Main.wraps 41:19 the sum at + 4 stays within Int: refuted, with at =
    2147483644
    ...
```

A program with no refinement in it, or in any package it uses, is built
exactly as before. One that has them is built in two runs of the compiler with
the check between them, which cost a small program 0.7 seconds more than the
same program unrefined.

**Not in the first design:** refinements on type aliases, record fields and
expression annotations (D816); a refinement on an argument that is not an
`Int` and has no measure, such as a `UInt8` or a `Bool` (D822); facts about sets, such as an element being in
a `Dict` (D804); and a cap on lengths, which would let two of them be added
without a check (D801). Each is to be looked at again once a real program
has used the first design.

[`m4-refine.md`]: ../m4-refine.md
[`m4-refine.md` §RF7]: ../m4-refine.md#rf7--the-census
[`m4-refine.md` §RF10]: ../m4-refine.md#rf10--loops
[`m4-refine.md` §RF11]: ../m4-refine.md#rf11--refinements-in-a-published-interface
[`m4-refine.md` §RF12]: ../m4-refine.md#rf12--the-errors
[`m4-refine.md` §RF13.4]: ../m4-refine.md#rf134--the-predicate-grammar
[`m4-refine.md` §RF14]: ../m4-refine.md#rf14--the-order-of-the-work
[`m4-refine.md` §RF15]: ../m4-refine.md#rf15--the-censuss-defects-fixed
