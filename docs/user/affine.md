# Affine types

*Begun 2026-10-25 before the feature was built, so that the design could be
read the way a user would meet it, and brought up to date as it is built, as
[refinements.md](refinements.md) was. For people writing Geng. Since
2026-10-26 `geng make` checks every build and refuses what this page says is
refused, on every target ([`m4-own.md` §OW27]). The builder underneath is
still the one that stays correct however it is shared; writing it in place
with no record is the next step. What is decided is marked with its decision;
what is proposed and waiting for a decision says so.*

A value of an **affine** type can be used once. Geng's affine types are the
ones it writes in place: `Array.Builder`, and any type that holds one. A
program that writes a builder writes it in place on every path, or it does
not compile:

```gren
squares : Int -> Array Int
squares n =
    Array.foldl (\i acc -> Builder.pushLast (i * i) acc) (Builder.empty n) (Array.range 0 (n - 1))
        |> Builder.toArray
```

Each `pushLast` is given the builder the one before answered, and nothing
else holds it, so each writes into the same buffer. That is how builders are
meant to be used, and how almost all code uses them already. What changes is
the code that does not: today it still gives the right answer and quietly
copies; with affine types it is refused, with where and why.

The short version:

1. `Array.Builder` is affine, and so is a record, custom type or container
   that holds one (D921, D922). A custom type that holds one says so with
   `@affine`; a record is affine when a field is.
2. A value of an affine type is **used once**: written through, stored,
   answered, or handed to a function that takes it, at most once on each
   path through the code. Before that it may be **looked at** (its length,
   an element) as often as you like.
3. A function's affine parameter only looks, unless it is marked `taken`
   (D920). The compiler holds the body of a function written with a
   signature to what the signature says (D965); one without a signature has
   what it does read off its body.
4. Everything else is shared freely, as it always was: `Array`, `Dict`,
   `String`, records of them (D922). Geng still writes those in place when it
   can prove no one else holds them, but that is a speed, never a rule.
5. Generic code that keeps a value twice cannot be given an affine one
   (D924). Nothing about it is written; the compiler reads it off the code
   (D935).
6. Reading a builder inside a closure that a fold runs, and reading an
   element without taking it out, are **borrowing**, and allowed (D928).
   Nothing about borrowing is written; the compiler reads it off the code
   (D929, D930).
7. A refused program gets an `OWNERSHIP` error naming where the value was
   used up and where it was used again, and what to write instead.

## Why

A builder is a mutable buffer behind a pure interface. Two builders made
from one cannot both write the same buffer, so until the checker an older
builder kept a record of what each write replaced, and a write to a builder
that had already been written through copied it ([`m4-puritty.md` D903]).
Every program was correct. But the speed depended on a property no one wrote
down, and a refactor that kept an old builder around made a hot loop copy on
every step without a word. With every program checked, a write is a store
into the buffer and nothing else (`m4-own.md` D976).

Geng's aim is to promise correctness and make fragility an error, and the
promise belongs where the mutation is. Measured on the code Geng builds
([`m4-own.md` §OW4, §OW10]):

- **Most code already uses builders once.** Of 157 writes to a builder
  outside the test suites, 146 are proved used once with no annotation.
  The rest are a handful of shapes, each with a local rewrite (below).
- **The bookkeeping is the cost.** Writing every builder in place with no
  record, which is what an affine builder allows, makes puritty's screen
  1.1 to 2.1 times faster, and `Builder.set` costs 3.8 to 3.9 ns instead of
  4.8 to 5.1 ([`m4-unique.md` §UQ3], [`m4-puritty.md` §VA10]).
- **The parser was the one big exception**, holding a builder in state that
  backtracking shares. It now keeps arrays instead (D927).

## Writing affine code

**A fold, a loop, a pipeline.** Hand each step the builder the step before
answered, and use it nowhere else:

```gren
render : Array Line -> Builder Line -> Builder Line
render lines out =
    Array.foldl Builder.pushLast out lines
```

**Look first, then write.** Reads of a builder are not uses, as long as they
happen before it is written:

```gren
appendIfRoom : Line -> Builder Line -> Builder Line
appendIfRoom line out =
    if Builder.length out < 80 then
        Builder.pushLast line out

    else
        out
```

**Each branch uses it once.** A `when` or an `if` may use a builder in every
branch, once each:

```gren
step : Maybe Int -> Builder Int -> Builder Int
step m acc =
    when m is
        Just x ->
            Builder.pushLast x acc

        Nothing ->
            Builder.pushLast 0 acc
```

The same step written as `m |> Maybe.map (\x -> Builder.pushLast x acc) |>
Maybe.withDefault (Builder.pushLast 0 acc)` is refused: `withDefault`'s
argument is computed before it is called, so both pushes happen, from the
same builder (the error is below).

**A function that takes the builder says `taken`** (D920). An affine
parameter is looked at by default; one the function writes, stores or
answers is marked, so its caller knows it cannot use the builder after the
call:

```gren
addLines : Array Line -> (taken b : Builder Line) -> Builder Line
addLines lines b =
    Array.foldl Builder.pushLast b lines


lineCount : Report -> Int
lineCount report =
    Builder.length report.lines
```

`taken` goes in the place a refinement's name goes, and a refinement may
still talk about the parameter after it is taken, since refinements are
checked and erased:

```gren
setLine : (i : Int where 0 <= i && i < Builder.length b) -> Line -> (taken b : Builder Line) -> (r : Builder Line where Builder.length r == Builder.length b)
```

(`Builder.length` is not yet a measure a refinement outside `core` may read,
so this signature is the design's, not one that compiles today.)

`taken` is written on an argument of a function's own signature, top-level
or in a `let`, and nowhere else: not on the result, which is the function's
to give, and not on a callback's argument, which is worked out from the
function that calls it (D943). It is only a word before a name, so
`(taken : Int where 0 <= taken)` still names an argument `taken` (D942).
The mark was written `moved` until 2026-11-07 (Dnene18), and `moved` before
a name is now an error that says to write `taken`.

`taken` on a type that is not affine is an error: sharing an `Array` changes
nothing for the caller, so the mark would say nothing. There is no word for
"only looks", and nothing is written at the call: the error says where a
value was taken, the first time it matters. Note that this is the other way
round from Rust, where an unmarked argument is moved and a borrow is `&`.

The marks are a signature's, so a function written without one is held to
nothing: what it does with each parameter is worked out from its body, as a
lambda's is. A function with a signature is held to it (D965): an affine
parameter it takes and does not mark, one it marks and only looks at, and
`taken` on a type that is not affine are each an error at the function, not at
its callers. A type parameter is not affine, so `taken` on one is an error
too; what generic code may do with a builder it is given is worked out from
its body (D935).

**A type that holds a builder.** A record holding one is affine with no
declaration, field by field: one affine field may be written and another
read, and the plain fields read freely. Taking a record, or one of its affine
fields, takes the builders and nothing else, so a plain field may still be
read afterwards (D933): `r.title` below is read after `r.lines` was
taken.

```gren
finish : Array Line -> (taken r : Report) -> { title : String, lines : Array Line }
finish more r =
    let
        lines =
            Builder.toArray (addLines more r.lines)
    in
    { title = r.title ++ "!", lines = lines }
```

A record's fields are evaluated in the order they are written, whatever
they are called (D934), so a field that reads a builder and a later field
that takes it are judged in the order you read them. The bindings of a
`let` are the same: one that does not use another runs in the order it is
written (D941), so a binding that reads a builder may come before one that
pushes to it, whatever either is called.

```gren
type alias Screen =
    { rows : Builder (Builder Int)
    , extent : Builder Int
    , base : Int
    }


setExtent : Int -> Int -> (taken s : Screen) -> Screen
setExtent y n s =
    { s | extent = Builder.set (s.base + y) n s.extent }
```

A custom type that holds one is declared so, as `@prim` and `@extern` are
declared (D921):

```gren
@affine
type Document
    = Document { title : String, body : Builder Line }
```

`@affine` goes on a custom type only: a record type alias is affine by its
fields already, so `@affine` on one is an error (D944). A type takes one
attribute, so an `@affine` type cannot also `@derive(…)` today.

**Matching one.** A pattern's names are parts of what it matched, as a
record's fields are (D967): reading through them only looks at the value,
taking one takes that part, and a constructor's fields are parts each of its
own. So a function that reads a `Document` through its constructor needs no
`taken`, one that builds a new `Document` from the parts takes it, and taking
`d.body` and then `d` itself is the value used twice:

```gren
title : Document -> String
title (Document d) =
    d.title


retitle : String -> (taken doc : Document) -> Document
retitle t (Document d) =
    Document { d | title = t }
```

An `as` name is the whole of what the pattern matched, so `({ lines } as
report)` taking `lines` and then `report` uses the builder twice.

**A helper in a `let`.** A function a `let` binds is held to the same facts
as a top-level one (D961): a local that only looks at a record holding a
builder does not take it. One limit: a local without a signature is generic,
and `\r -> r.count == 0` makes `count` a `number`, which `==` is handed
through an instance the checker cannot see, so the local is taken to take the
whole record. A signature, `isEmpty : { r | count : Int } -> Bool`, says
what it is.

**A builder of builders.** Take a row out to write it with `Builder.update`,
which hands the row to your function and puts back what it answers; do not
`get` a row and `set` it:

```gren
blankCell : Int -> Int -> Screen -> Screen
blankCell y x s =
    { s | rows = Builder.update y (Builder.set x 0) s.rows }
```

`Builder.swap` takes an element out and puts another in its place, and
answers both, for when the element must travel further than a function.

To move rows within the builder, turn them with `Builder.rotate`: each row
stays in one place, and the one that leaves one end of the run comes in at
the other, so a region of a screen scrolls with nothing left behind
(D991). `Builder.moveWithin` moves a run too, but needs a value to put
where the rows were.

```gren
scrollUp : Int -> Int -> Screen -> Screen
scrollUp top bottom s =
    { s | rows = Builder.rotate top (bottom + 1) 1 s.rows }
        |> clearRow bottom
```

## What is refused, and what to write instead

Each of these is a shape the census found in real code
([`m4-own.md` §OW4.2]):

| refused | why | instead |
|---|---|---|
| `{ a = Builder.pushLast 1 b, c = Builder.pushLast 2 b }` | two builders written from one | build one, then the other; or copy first with `Builder.copy` (D931) |
| `Maybe.withDefault (Builder.pushLast 0 acc)` beside `Maybe.map (\x -> … acc)` | the default is computed whichever is used | a `when` with one use in each branch |
| a parser whose payload holds a builder | backtracking keeps the state it may go back to | keep an `Array` in the payload (D927) |
| `let line = eraseLine t in if … then line else use t` | the `let` runs whichever branch is taken | move the `let` into the branch that uses it |
| `let sh = m.session in if … then pass m else { m \| session = { sh \| term = … } }` | a name bound to a part of a record takes that part when the `let` runs, on the path that hands `m` on whole too | write the part where it is used: `{ m \| session = { m.session \| term = poke m.session.term } }`, which takes only the fields it keeps ([`m4-own.md` §OW46]) |
| `putBack x (update p f t.screen.rows) t` | `t` is passed on with its `rows` taken out | put the field back with a record update first |
| `holeRow = Builder.empty 0` used from many places | a top-level builder is shared by every use | make it at each use: `holeRow {}` |
| `pair b` where `pair v = { x = v, y = v }` | generic code keeps the value twice | a function that keeps it once |
| `Array.sortWith compare rows` on an `Array (Builder Int)` | the sort keeps an element in two places while it merges (D932) | sort the indexes instead, comparing the rows they point at, and read the rows in that order |
| `Array.remove 2 rows` on an `Array (Builder Int)` | it takes the array once for each part it keeps, and the compiler cannot prove the parts do not overlap (D937); so are `splice`, `popLast` and the other splitters | keep the rows in a `Builder`, and move them with `Builder.rotate` or `Builder.swap` |
| `Builder.fill 0 50 (blankRow {}) rows`, `Array.repeat 50 (blankRow {})` | one row stored in every slot: a write through one would be read back from all of them (D1016); so are `Builder.copyWithin`, which leaves what it copied where it was, and `Builder.moveWithin`, which fills the slots it leaves | make each row: `Array.initialize 50 0 (\_ -> blankRow {})`; move rows with `Builder.rotate` or `Builder.swap`; or keep a grid's cells in one builder, a row at an offset, where `fill` and `copyWithin` of `Int`s are what they look like ([`m4-puritty.md` §VA43]) |

## Borrowing

*Decided (D928–D930, [`m4-own.md` §OW11, §OW12]) and checked
([`m4-own.md` §OW22, §OW27]).*

Two things that look like a second use are only looks: reading a builder
inside a closure that a fold runs many times, and reading an element of a
builder of builders without taking it out. They are **borrows**, and
allowed:

```gren
checksum : Screen -> Int
checksum s =
    Array.foldl (\y sum -> sum * 31 + Builder.length (rowAt y s)) 0 (Array.range 0 23)


rowAt : Int -> Screen -> Builder Int
rowAt y s =
    when Builder.get (phys s y) s.rows is
        Just r ->
            r

        Nothing ->
            blankRow {}
```

A borrow may be read, and handed to a function that only looks at it, as
often as you like. It may not be written, stored or answered beyond the
function it came from, and the builder it came from may not be written while
the borrow is still used. `rowAt` answers a borrow of `s`, so its caller
holds the same promise. The closure in `checksum` only reads `s`, and
`Array.foldl` runs it and does not keep it, so it may run once a row.

**A task's next step runs once** (D952, D960). A function handed to
`Task.andThen`, `Task.onError` or `Task.map` may take a builder it captures,
since the task runs it at most once:

```gren
-- accepted: the step takes `b`, once
Task.succeed 1
    |> Task.andThen (\n -> Task.succeed (Builder.length (Builder.pushLast n b)))
```

The task holds the step, though, and a task can be run twice, so a task
built from one is used once too: `Task.map2 (+) step step` is refused, and so
is a record of functions holding a builder called twice. A function you
write that calls its callback at most once, and does not store it, is read
off its body the same way.

**Nothing about this is written** (D929, D930). Whether a function keeps the
function you give it, and whether it answers a borrow of an argument, are
read off its body. `geng package docs` writes both into the documentation, and
`geng package diff` compares
them between versions: a callback that starts being kept, or a result that
becomes a borrow, is a MAJOR change. So `rowAt`'s signature above is all
you write, and the first time you try to write the row it answers, the
error says it is a borrow of `s`.

**A callback's argument** (D936). A function you give to `Array.findFirst`,
`any` or `all` is given a borrow of each element, since `findFirst` answers
the element it handed over and the others keep theirs: it may look, and not
write. A function given to `Maybe.map` or `Result.map` is given the value
itself, since `map` hands it over and keeps nothing, so it may take it:

```gren
-- accepted: the callback only looks at each row
Array.findFirst (\row -> Builder.length row > 80) rows


-- accepted: Maybe.map gives its contents away
Maybe.map Builder.toArray maybeRow


-- refused: findFirst keeps the row it hands over, and this writes it
Array.findFirst (\row -> Builder.length (Builder.pushLast 0 row) > 80) rows
```

Which a function does is read off its body, like the rest, and written into
the documentation by `geng package docs`.

`Array.map` and `Array.foldl` lend each element too, since the array they read
still holds it, so `Array.map Builder.toArray rows` on an `Array (Builder Int)`
is refused, and so is a fold step that stores an element it was handed. Rows
that are taken one by one are kept in a `Builder` and taken with
`Builder.update` or `swap` ([`m4-own.md` §OW24] asks whether `map` should
hand each element on instead).

`Array.get`, `Array.first`, `Array.findFirst` and `Builder.get` answer a
borrow the same way when their elements are affine, so they work on an
`Array (Builder Int)`, and `Array.get` on an `Array Int` is what it always
was.

**A borrow handed through `Maybe.map`** (D1034). `Maybe.map` takes its
`Maybe` only to hand what is in it to your function, so when what you give
it is a borrow, your function is lent the borrow instead, and may look:

```gren
-- accepted: the row is only looked at, and an Int comes back
Maybe.map Builder.length (Array.get 0 rows)


-- refused: the function answers the row, so the result would hold it
Maybe.map identity (Array.get 0 rows)


-- refused: the function writes the row it is lent
Maybe.map (\row -> Builder.pushLast 0 row) (Array.get 0 rows)
```

It holds for any function that takes a value only to hand it to a callback,
once, as `Maybe.map`, `andThen`, `map2` and `map3` do, and `|>` and `<|`,
yours among them; not `Result.map`, which keeps the error it is handed;
its documentation says "takes `x` only to hand it to its 1st argument". Your
function must take exactly the arguments it is handed, so that it does not
answer a function still waiting for more, and must answer a value that can
hold nothing written in place and no function: an `Int`, a `Bool`, a
`Bytes`. A value of your own handed to `Maybe.map` is still taken, as before.

**Getting a copy out** (D931). `Builder.toArray` takes the builder and
answers its own buffer as an array, with no copy, so it cannot be given a
borrow. Two functions only look, and copy:

```gren
-- the first `extent` cells of a row that stays in the screen
scrolledOff : Int -> Screen -> Array Int
scrolledOff extent s =
    Builder.slice 0 extent (rowAt 0 s)


-- two builders from one starting point, each written its own way
variants : Builder Int -> { a : Builder Int, b : Builder Int }
variants b =
    { a = Builder.pushLast 1 (Builder.copy b), b = Builder.pushLast 2 b }
```

`Builder.slice from to b` answers a fresh array of the elements from `from`
up to `to`, with `Array.slice`'s arguments, so a negative index counts from
the end. `Builder.copy b` answers a second builder with its own buffer.
Each costs O(n) in what it copies, and leaves `b` as it was.
Neither copies an element itself, so on a builder of builders a copy would
share its rows, and both are refused there, as `Array.sortWith` is (D932,
[`m4-own.md` §OW14]).

`Builder.appendSlice from to source b` is `Builder.append (Builder.slice from
to source) b` with no array made between them (D996, [`m4-puritty.md`
§VA24]): `source` is only looked at, and `b` is written. It is how a row that
stays in the screen is copied onto a page:

```gren
page : Builder Int -> Screen -> Builder Int
page cells s =
    Builder.appendSlice 0 (extentAt 0 s) (rowAt 0 s) cells
```

It copies as `slice` does, so it is refused on a builder of builders too.

## Errors

*Built (D962, [`m4-own.md` §OW27]), in the form the refinement errors take.
`corpus/own/` in the repository holds one case for each kind, with the errors
it is refused with.*

```
-- OWNERSHIP ----------------------------------------------------- src/Main.geng

`acc` is a Builder, which is written in place, so it can be used once. Here a
function captures it, and it is used again:

20|         |> Maybe.map (\x -> Builder.pushLast x acc)
                         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

21|         |> Maybe.withDefault (Builder.pushLast 0 acc)
                                                     ^^^

A function takes what it captures when it is made, whether or not it is ever
called.

Hint: hand it to the function as an argument where the function is called.
```

```
-- OWNERSHIP ----------------------------------------------------- src/Main.geng

`b` is a Builder, which is written in place, so it can be used once. It is used
here:

16|             Builder.pushLast 1 b
                                   ^

and read again after that, here:

18|     Builder.length written + Builder.length b
                                                ^

It may be looked at only before it is used. Read it first, or read what the use
answered.
```

A value of a record that holds several builders, used twice, is one error
naming each. A function that uses its builder twice is refused where it does,
and not again at each of its callers, nor where a caller hands it a record
that holds a function ([`m4-own.md` §OW46]). An error whose use is a `let`
binding a part of a value, `sh = m.session`, says so, and says to write
`m.session` where `sh` is used.

## In a package

How a function treats what it is handed is part of its interface, whether
you wrote it (`taken`, `@affine`) or the checker read it off the body. Each
exposed function's facts go into its documentation, and changing one is a
semver change, worked out by `geng package diff`, `bump` and `validate` as a
refinement's is ([`m4-own.md` §OW33]). Every fact limits what a caller may
do, so a version that gains one is MAJOR and one that loses it is MINOR:

| fact | in the documentation |
|---|---|
| a parameter that is a value, of an affine type or a type variable, is taken (`taken`, or read off a generic body) | ``takes `acc` `` |
| a callback is kept after the call returns (D929) | ``keeps `fn` after it returns`` |
| the result is a borrow of an argument (D930) | ``answers a borrow of `array` `` |
| a value of a type parameter may be kept twice (D935) | `may keep a value of type a twice` |
| a callback is lent an argument it may only look at (D936) | ``lends `fn` its 1st argument to look at`` |
| a callback may run more than once | ``may call `fn` more than once`` |
| a type is `@affine` | the type, printed `@affine type Token` |

`geng package docs` writes them into `docs.json`, beside each value's signature, as an
`ownership` list naming each parameter by its index and its name; a function
none of them holds of has no list. `geng package diff` prints them under each
signature it shows, and says why a change has its magnitude:

```
      - apply : (Basics.Int -> Basics.Int) -> Basics.Int
      + apply : (Basics.Int -> Basics.Int) -> Basics.Int
        -- may call `fn` more than once
        It may now call `fn` more than once, which asks more of a caller.
```

Since the checker reads the facts off the bodies, a new body can change one
with no change to a signature, and a new compiler whose rules are sharper can
too; `diff` checks both versions with the compiler you run, so a change it
reports is one the code made. A fact is matched by its parameter's place, so
renaming a parameter changes nothing.

A type that becomes affine, because a field became a builder, makes every
function taking it look by default, and each body that takes it refuses to
compile until its signature says `taken`.

## On each target

Natively and on JavaScript, an affine builder is a buffer written in place
with no record of what each write replaced and no copy. On the BEAM a
builder stays the persistent tree it is today, which is correct whatever the
checker says, so the checker gains nothing there and costs nothing. The
rules are the language's, not a target's: a program refused natively is
refused on the BEAM too.

## Where it stands

| piece | what | state |
|---|---|---|
| the survey | what ownership in the types would buy, measured over the code Geng builds | done ([`m4-own.md` §OW1–§OW7]) |
| the words | `taken` (D920), `@affine` (D921) | built: read by both parsers, in Core and `geng package docs` (D942–D946, [`m4-own.md` §OW21]), and held to the body of every definition written with a signature (D964, D965, [`m4-own.md` §OW28]); `core`'s functions marked where they take a builder or a transient (D953, [`m4-own.md` §OW23]) |
| the framing | affine builders, everything else shared (D922); an ownership kind (D924) | decided |
| the parser | no builder where backtracking shares state (D923, D927) | built |
| borrowing | borrowed elements and closures, escape and borrowed results inferred and not written | decided (D928–D930, [`m4-own.md` §OW11, §OW12]), checked ([`m4-own.md` §OW22, §OW27]) |
| copying reads | `Builder.slice`, `Builder.copy`, `Builder.appendSlice` | built in `core` (D931, [`m4-own.md` §OW13]; D996, [`m4-puritty.md` §VA24]) |
| a borrow handed through | a function that only hands its argument to a callback (`Maybe.map`) lends a borrow it is given to the callback | built (D1034, [`m4-owned-pages.md` §OP12]) |
| sorting builders | `Array.sortWith` refused at an affine element type | decided (D932) |
| filling with a builder | `Array.repeat`, `Builder.fill`, `copyWithin` and `moveWithin` refused at an affine element type | built (D1016, [`m4-own.md` §OW37]) |
| patterns | a pattern's names are paths into what it matched, a constructor's fields parts of their own (D966–D968) | built ([`m4-own.md` §OW29, §OW30]) |
| open rules | a plain field readable after a move (D933); fields evaluated as written (D934), a `let`'s bindings too (D941); duplication inferred and not written (D935); a callback given a borrow when the function keeps the value (D936); splitters refused at affine elements (D937) | decided ([`m4-own.md` §OW14, §OW15]); the evaluation order built (D934, D941, §OW20), the rest with the checker |
| `once` callbacks | a callback a function runs at most once may capture a builder (`Task.andThen`) | built (D952, D960, [`m4-own.md` §OW27]): the task primitives' callbacks run once, and a task or record holding a builder's closure is used once |
| the checker | the rules over Core, the errors, the semver comparison | designed (D938–D940, [`m4-own.md` §OW16]); built as a report (D948–D951, [`m4-own.md` §OW22]), each module's check kept so that a build checks only what changed (D957, D958, [`m4-own.md` §OW26]); refusing on every build, with its errors (D959–D963, [`m4-own.md` §OW27]), a signature held to its `taken` marks (D964, D965, [`m4-own.md` §OW28]); each exposed function's facts in its documentation and compared by `geng package diff` (D970–D974, [`m4-own.md` §OW33]) |

A change to the rules is measured over the code Geng builds before it is
decided: `bench/own/measure.py` in the repository runs the checker over every
build of 39 programs and says which of its findings the change moves
([`m4-own.md` §OW31]).

[`m4-own.md`]: ../m4-own.md
[`m4-own.md` §OW31]: ../m4-own.md#ow31--the-census-goes-2026-10-26
[`m4-own.md` §OW33]: ../m4-own.md#ow33--the-facts-in-the-docs-and-the-diff-built-2026-10-26
[`m4-own.md` §OW37]: ../m4-own.md#ow37--a-primitive-that-stores-a-value-many-times-d1016-2026-10-29
[`m4-own.md` §OW46]: ../m4-own.md#ow46--ownership-errors-said-better-a-let-binding-a-part-no-echo-one-arms-places-2026-11-28
[`m4-owned-pages.md` §OP12]: ../m4-owned-pages.md
[`m4-own.md` §OW1–§OW7]: ../m4-own.md#ow1--what-is-asked
[`m4-own.md` §OW4, §OW10]: ../m4-own.md#ow4--the-census-an-affine-rule-over-the-code-there-is-2026-10-25
[`m4-own.md` §OW4.2]: ../m4-own.md#ow42--what-it-found
[`m4-own.md` §OW6.3, §OW8]: ../m4-own.md#ow8--the-words-and-the-marks-with-gilbert-2026-10-25
[`m4-own.md` §OW8]: ../m4-own.md#ow8--the-words-and-the-marks-with-gilbert-2026-10-25
[`m4-own.md` §OW11, §OW12]: ../m4-own.md#ow12--gilberts-answers-to-ow11-2026-10-25
[`m4-own.md` §OW13]: ../m4-own.md#ow13--d931-built-copying-reads-of-a-builder-2026-10-25
[`m4-own.md` §OW14]: ../m4-own.md#ow14--ow8s-two-open-rules-measured-2026-10-25
[`m4-own.md` §OW14, §OW15]: ../m4-own.md#ow15--gilberts-answers-to-ow14-2026-10-25
[`m4-own.md` §OW16]: ../m4-own.md#ow16--the-checkers-design-where-it-runs-what-it-reads-what-it-costs-2026-10-25
[`m4-own.md` §OW21]: ../m4-own.md#ow21--the-marks-built-2026-10-25
[`m4-own.md` §OW22]: ../m4-own.md#ow22--the-checker-as-a-report-2026-10-25
[`m4-own.md` §OW23]: ../m4-own.md#ow23--gilberts-answer-to-ow225-and-cores-marks-2026-10-26
[`m4-own.md` §OW24]: ../m4-own.md#ow24--d936-built-a-callback-lent-what-the-function-uses-again-2026-10-26
[`m4-own.md` §OW26]: ../m4-own.md#ow26--the-cache-2026-10-26
[`m4-own.md` §OW27]: ../m4-own.md#ow27--the-refusal-2026-10-26
[`m4-own.md` §OW28]: ../m4-own.md#ow28--the-marks-held-2026-10-26
[`m4-own.md` §OW29, §OW30]: ../m4-own.md#ow30--paths-taken-and-built-2026-10-26
[`m4-own.md` §OW27.7]: ../m4-own.md#ow277--what-it-leaves
[`m4-own.md` §OW22, §OW27]: ../m4-own.md#ow27--the-refusal-2026-10-26
[`m4-unique.md` §UQ3]: ../m4-unique.md
[`m4-puritty.md` D903]: ../m4-puritty.md
[`m4-puritty.md` §VA10]: ../m4-puritty.md
[`m4-puritty.md` §VA24]: ../m4-puritty.md
[`m4-puritty.md` §VA43]: ../m4-puritty.md
