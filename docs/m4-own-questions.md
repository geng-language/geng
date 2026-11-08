# M4 · Ownership's open rules: §OW14's five questions, explained (2026-10-25)

*The ownership mark is written `taken` here; it was `moved` until 2026-11-07
(Dnene18, `open-items.md`), and commit messages before then use that word.*

Status: **answered 2026-10-25** (`m4-own.md` §OW15): Gilbert took every
leaning, as D933 (Q1's A), D934 (Q2's A), D935 (Q3's A), D936 (Q4) and D937
(Q5's A), and expects that Q5's B will be needed sometime, to be weighed
before the public release if nothing has asked for it by then (register,
M7). The rest of this document is as it was asked. The survey is `m4-own.md`; its §OW14
measures §OW8's two open rules and §OW14.3 asks five questions in a few lines
each. This document gives the background, the measurements and examples
behind each one, so that each can be answered without reading the survey
first, as `m4-unique-questions.md` does for `m4-unique.md`. Nothing here is
built: every error message below is a draft, and "accepted" and "refused"
mean what a checker built to the proposal would do.

## Contents

- Q0 · Where ownership stands, and the words used here
- Q1 · May a plain field be read after its record was moved?
- Q2 · In what order are a record's fields evaluated?
- Q3 · Is "this function duplicates its type parameter" written, or inferred?
- Q4 · What is a callback given: the value, or a borrow of it?
- Q5 · What becomes of functions that split a container into parts?
- Q6 · How the answers fit together

## Q0 · Where ownership stands, and the words used here

### What is decided

Geng's values are immutable. `Array.Builder` is the one value a program
writes in place: a buffer behind a pure interface. Today every older builder
still reads what it held, through a record of what each write replaced, and a
write to an older builder copies it (D903); so a program is always correct,
but its speed depends on using each builder once, which nothing checks.
D918 asked whether the types should check it, and the answers so far are:

| decision | what it says |
|---|---|
| D922 | The types written in place (`Builder`, the transients) are **affine**: a value of one is used at most once. Everything else (`Array`, `Dict`, `String`, records of them) stays freely shared, as it is today. |
| D921 | A type is affine when it is declared `@affine`, or holds an affine value: a record is affine when a field is, a custom type that holds one must say `@affine`, and a container of one (`Array (Builder Int)`) is affine. |
| D920 | A function's affine parameter **only looks** at it, unless the signature marks it `taken`. The checker holds the body to that. |
| D924 | Ownership is a kind: a type parameter has a bound on whether generic code may duplicate it; callbacks may be `once`; a field moved out is put back by an update. |
| D928 | **Borrows** are second-class: an affine value a function only looks at, an element read out of a container that still holds it, or a closure that only reads. A borrow may be read and handed to what only looks; never moved, stored, or captured by a closure that escapes. |
| D929, D930 | Whether a function keeps a callback (it "escapes") and whether it answers a borrow of a parameter are **inferred, never written**: read off the body, recorded in the package's interface, printed by `geng docs`, and compared by `geng package diff`. |
| D931 | `Builder.slice` and `Builder.copy` only look, and copy. Built. |
| D932 | `Array.sortWith` is refused at an affine element type: its merge sort keeps an element in two places. |

### The words

- **Moved** (or **consumed**): handed to something that takes it: written
  through (`Builder.pushLast x b` moves `b`), stored in a record, array or
  constructor, answered as the result, or passed to a `taken` parameter.
  After a move the name may not be used again.
- **Looked at** (or **read**, **borrowed**): its length taken, an element
  read, handed to a function that only looks. Any number of times, but only
  before it is moved.
- **Place**: a name and a path of fields, `t.screen.rows`. The census treats
  each affine field of a record as a place of its own (as Rust's "move
  paths" do), so one field can be moved while another is read.
- **Duplicates a type parameter**: a generic function that may keep a value
  of type `a` in two places at once, so that if `a` were a builder, two
  owners would write one buffer.

### The census, and what it can and cannot say

`bench/own/census.py` is a report built into a patched compiler
(`bench/own/census.patch`): it walks every program Geng builds (the
self-compile, the formatter, every ported test suite, puritty's probe) and
writes where an affine rule would refuse something. It is not a checker:
it reads Core as lowered, it has known limits (each is named where it
matters below), and `bench/own/known/` holds it to a program of shapes with
known answers. `--open` is §OW14's addition: it reports a plain field read
after a move (`plain-after`), and names every generic function it finds
duplicating a type parameter (a `G` line).

## Q1 · May a plain field be read after its record was moved?

### The question

A record holding a builder is affine (D921), so it can be moved. Its other
fields are ordinary shared values. Once the record is moved, may those other
fields still be read through the old name?

```gren
type alias Report =
    { lines : Builder Line
    , title : String
    }


render : (taken r : Report) -> Report
render r =
    { r | lines = Builder.pushLast footer r.lines }


publish : Report -> { report : Report, heading : String }
publish report =
    let
        written =
            render report        -- report is moved here
    in
    { report = written
    , heading = report.title     -- and its title read here
    }
```

`report.lines` may not be used after `render`: `render` wrote that buffer in
place, and the old name would see the write. `report.title` is a `String`
that no one writes. The question is whether the checker refuses the second
use too.

### What other languages do

**Rust** refuses it. After a whole value is moved, every use of it is error
E0382, a field included:

```rust
let written = render(report);      // report moved
let heading = report.title;        // error[E0382]: use of moved value
```

But Rust allows the other fields after **one field** is moved out:

```rust
let lines = report.lines;          // only report.lines is moved
let heading = report.title;        // fine
```

**Swift** refuses any use after a `consume`, and since SE-0429 (Swift 6)
allows a field of a noncopyable struct to be consumed with the rest still
usable, the same line Rust draws.

### Why Rust draws the line there, and why Geng need not

In Rust a moved value's memory belongs to its new owner, which may free it,
or write over it, at any time. Reading `report.title` afterwards could read
freed memory. The rule protects memory, not meaning.

In Geng neither can happen:

- **Nothing frees memory early.** The collector keeps the record alive as
  long as anything reads a field of it.
- **Nothing writes a plain field.** Only builders are written in place. A
  record update makes a new record; the old one still holds the same title.
- **Reusing the record's memory for an update is a speed, not a rule.** D922
  leaves writing persistent values in place to the compiler, decided by
  liveness: if the old record is read later, it is live, and the compiler
  does not reuse it. A rule that refuses the read gives the compiler nothing
  it cannot already see.

So the only thing a move needs to forbid is touching the affine fields
again, and D921 already says a record is affine *through* its fields. The
proposal: **moving a record moves its affine fields; its plain fields stay
readable.** The same for a custom type declared `@affine`: a pattern that
binds only its plain fields reads them.

```gren
@affine
type Document
    = Document { title : String, body : Builder Line }


titleOf : Document -> String
titleOf (Document { title }) =
    title                         -- binds only the plain field: a read
```

### The measurement

Across everything the census builds, **two** sites read a plain field after
moving its record, both in puritty's probe (`probes/geng/core/src/Hot.geng`):

```gren
-- Hot:564, in feed: the update moves t, then three plain fields are read
csi bytes n 0 { t | ps = 0, params = [] } t.params t.cur t.priv
```

```gren
-- Hot:1179–1185, in eraseDisplay: eraseLine moves t, then t.y is read
let
    line =
        eraseLine how t
in
...
else if how == 1 then
    { line | screen = blankRows 0 t.y line.screen }
```

Both read an `Int` or an `Array`. Under Rust's rule each needs a rewrite:
`feed` binds the three fields first, and `eraseDisplay` reads `line.y`
(which is the same value, since `eraseLine` does not move the cursor).
`eraseDisplay` has a second problem the rule refuses either way: it uses `t`
whole in the `how == 2` branch after `eraseLine` took it (§OW4.2's shape 6).

### The options

| | `feed` and `eraseDisplay` | the rule to explain | what it protects |
|---|---|---|---|
| **A. Allow** (proposed) | `feed`'s reads accepted; `eraseDisplay` still refused for its other use | "a move takes the builders out of a record" | everything that can go wrong |
| **B. Refuse, as Rust** | both need a rewrite | "a moved value is gone" | nothing more at run time |

B's one argument is simplicity: "moved means gone" is easier to say than "moved
means its builders are gone". A's is that every refusal under B is one where
the program would have worked, and the error would have to say so ("this
would be fine, but…").

### If A is taken

§OW8's draft error, which reads `report.title` after the move, would be
accepted, so the guide's example changes to an affine field:

```
-- OWNERSHIP ------------------------------------------------ src/Report.geng

`report.lines` was moved here:

46|             render report
                       ^^^^^^
and is used again here:

48|     Builder.length report.lines
                       ^^^^^^^^^^^^
Use `written.lines`, which is the builder `render` answered.
```

## Q2 · In what order are a record's fields evaluated?

### The finding

Geng evaluates the fields of a record literal **in alphabetical order of
their names**, not in the order they are written:

```gren
pick : Int -> { zebra : Int, apple : Int }
pick n =
    { zebra = Debug.log "zebra" (n + 1), apple = Debug.log "apple" (n + 2) }
```

prints, natively and on node:

```
apple: 3
zebra: 2
```

The reason is the compiler's representation. The canonical AST, which is
upstream Gren's, keeps a record's fields in a `Map` keyed by name
(`AST/Canonical.hs`: `Record (Map.Map (A.Located Name) Expr)`), so they come
out sorted, and Core keeps that order (`core-golden`'s
`probe/record-field-order` pins it). Today it is invisible: in a pure
program, only `Debug.log`'s order and which of two crashing fields crashes
first can tell.

### Why ownership makes it matter

Under an affine checker, a read and a move of the same builder in two fields
of one record are judged in the order they run. A read before the write in
place is fine; a read after it would see the write, and is refused. And the
order they run in depends on the fields' names:

```gren
-- accepted: `a` sorts first, so the length is read before the push
{ a = Builder.length b, z = Builder.pushLast 1 b }

-- refused: the same record with its fields named the other way round;
-- `a` (the push) runs first, then `z` reads a builder already moved
{ z = Builder.length b, a = Builder.pushLast 1 b }
```

A program could start or stop compiling because a field was renamed. And the
shape is a natural one. The user's guide's own example of `Builder.copy` is
it:

```gren
variants : Builder Int -> { a : Builder Int, b : Builder Int }
variants b =
    { a = Builder.pushLast 1 (Builder.copy b), b = Builder.pushLast 2 b }
```

`a` copies `b` (a read) and `b` pushes onto it (a move). It is accepted only
because `a` sorts before `b`. Named `{ first = …, alt = … }`, the move would
come first and it would be refused.

### The options

**A. Evaluate fields in the order they are written** (proposed). The
canonical AST already keeps each field's source region in its key, so
lowering can order the fields by where they were written and bind each
value in that order before building the record. The checker follows the
same order. `variants` is accepted as written, under any names; the rule
never mentions names. Costs: a change to the compiler, not measured, and a
difference from upstream Gren in `Debug.log`'s order and which crash comes
first, both of which only a program that logs or crashes in two fields of
one record can see.

**B. Refuse a read and a move of one builder in two fields of one record**,
whichever is first. The language stays as it is. `variants` is refused and
needs a `let`:

```gren
variants b =
    let
        a =
            Builder.pushLast 1 (Builder.copy b)
    in
    { a = a, b = Builder.pushLast 2 b }
```

and the error says why:

```
-- OWNERSHIP ------------------------------------------------ src/Main.geng

`b` is read in one field of this record and moved in another:

4|     { a = Builder.pushLast 1 (Builder.copy b), b = Builder.pushLast 2 b }
                                              ^                         ^
A record's fields are not evaluated in the order they are written, so
the read may come after the move. Bind the read with a `let` first.
```

**C. Do nothing: the checker follows name order.** No compiler change, no
extra refusals, and errors that depend on field names. Listed for
completeness.

| | `variants` | depends on field names | compiler change | language as upstream |
|---|---|---|---|---|
| A | accepted | no | yes | `Debug.log` order differs |
| B | needs a `let` | no | no | yes |
| C | accepted, until renamed | yes | no | yes |

### Not measured

How often code reads and moves one builder in two fields of one record. The
census follows the order Core has, so it reports only a move followed by a
read, and there is none outside the tests; it cannot see the reads that
come first by luck of their names.

## Q3 · Is "this function duplicates its type parameter" written, or inferred?

### The question

A generic function knows nothing about `a`. If it keeps a value of type `a`
in two places, then at `a = Builder Int` two owners would write one buffer.
D924 decided that a type parameter carries a bound saying whether generic
code may do that, and that a use at an affine type is refused when it may.
§OW8 asked how the bound is said. The simplest example:

```gren
pair : a -> { x : a, y : a }
pair v =
    { x = v, y = v }


twoRows : Builder Int -> { x : Builder Int, y : Builder Int }
twoRows row =
    pair row          -- refused: pair keeps its argument twice
```

### What other languages do

- **Rust**: generic code may not copy a value of a type parameter at all,
  unless the signature says the type can be copied: `fn pair<T: Clone>(v:
  T) -> (T, T)`, with the copy written (`v.clone()`). The default is "may
  not duplicate", and duplicating is written.
- **Swift**: the opposite default. A generic parameter is assumed copyable;
  to accept a noncopyable type a function writes `<T: ~Copyable>`, and the
  compiler then holds its body to never copying. The standard library is
  being annotated function by function.
- **OCaml with modes** (OxCaml, `m4-unique-questions.md` Q2): a mode on the
  type variable says whether its values may be used many times, written in
  the signature where it matters.

All three write it. Geng can choose not to, for the same reason D929 chose
not to write which callbacks escape: a function's body is always there to
read.

### The measurement

`census.py --open` writes, for each polymorphic definition, the type
parameters it found it may keep a value of twice. Outside the test
programs: **269 of 952** polymorphic definitions, `core` **104 of 394**.
And **no program instantiates any of them at an affine type**: after the
parser change (D927) there is no `generic-many` violation anywhere.

That count is not the bound's true size. Read one by one, `core`'s 104 are:

| | n | examples | duplicates? |
|---|---:|---|---|
| keeps a value in something that runs again | 55 | `Parser.succeed x`, `Decode.succeed x`, `Random.constant x` (each run answers the same `x`); `Parser.oneOf`, `loop` (backtracking keeps the state); `Array.intersperse sep` (`sep` between every pair); `Json.Value.foldHost` (its `null` answered at every null); `sortWith` (D932) | yes |
| copies elements out of a container it only looks at | 8 | `Array.keepIf`, `partition`, `indexedKeepIf`; `Json.Value.dedupe` | yes: the caller still holds the input |
| hands an element to a callback and keeps it | 17 | `Array.findFirst`, `any`, `all`; `Set`'s and `Dict`'s; `Maybe.keepIf` | depends on Q4 |
| splits a container it takes into disjoint parts | 7 | `Array.remove`, `splice`, `setMany`, `popLast` | not really, but unprovable: Q5 |
| a callback that runs once | 3 | `Task.finally`, `Random.generate` | no, once D924's `once` exists |
| the census's own limit | 14 | `Dict`'s rebalancing, `getMin` | no: the census reads a `when` as taking its scrutinee in every arm |

And five the census misses, each a real second owner: `Array.repeat` and
`Builder.fill` store one value n times through the `tr_fill` primitive,
which the census reads as using it once; `Builder.copy`, `slice` and their
loop push an element read out of a builder that still holds it. So
`Builder.copy` on a builder of builders would share its rows, and D931's
functions are refused there, as `sortWith` is.

Outside `core` the 165 are the same kinds: decoders, parsers, fuzzers and
generators (`Toml.Decode`, `Protobuf.Decode`, `Fuzz`, `Argparse.Parser`,
`Url.Parser`), and `Task`-shaped APIs (`FileSystem.FileHandle`, `HttpClient`,
`Stream`) whose callbacks run once.

So about three fifths of what the census counts in `core` are real
duplication (63 of 104), most of it in decoders and parsers, which no one
gives a builder; and none of it is reached.

### The options

**A. Inferred, never written** (proposed). The checker reads each
function's body and records, for each type parameter, whether it may keep a
value of it twice, to a fixed point (a function that calls `pair` with its
own `a` duplicates `a` too). It goes where D929's and D930's facts go: the
package's interface, `geng docs`, and `geng package diff`, where a parameter
that starts being duplicated is a MAJOR change and one that stops is MINOR.
Nothing in any signature changes. The refusal is at the use, and points into
the callee:

```
-- OWNERSHIP ------------------------------------------------ src/Main.geng

`row` is a Builder, and `pair` keeps its argument twice:

12|     pair row
             ^^^
in Pair.geng:

 4|     { x = v, y = v }
              ^      ^
Two owners of one builder would both write it. Build two rows, or copy one
with `Builder.copy`.
```

**B. Written, "may duplicate" marked** (Rust's default). Every generic
function is assumed not to duplicate; the ~270 that do say so on a type
parameter, and the checker holds the rest to it. Each mark is a promise to
callers, visible in the signature.

**C. Written, "may hold an affine value" marked** (Swift's default). Every
generic function is assumed to duplicate; the ~680 that do not are marked to
accept builders. Until a function is marked, it cannot be given one.

| | marks written | a library author must | a reader learns it from |
|---|---:|---|---|
| A | 0 | nothing; `diff` catches a change | `geng docs`, or the error |
| B | ~270 | mark a parser's state, a decoder's value… | the signature |
| C | ~680 | mark every generic function that might meet a builder | the signature |

A follows D929 and D930: the only caller who learns anything from the mark is
one that passes a builder, and the error tells that caller. B and C put a
word about builders into decoders, parsers and fuzzers that never see one.

## Q4 · What is a callback given: the value, or a borrow of it?

### The question

Many generic functions hand an element to a callback the caller wrote.
Whether that counts as a second owner depends on what the callback is
allowed to do with it.

```gren
findFirstHelp : (a -> Bool) -> Array a -> Int -> Int -> Maybe { index : Int, value : a }
findFirstHelp fn array index len =
    if lt index len then
        let
            value =
                unsafeGet array index
        in
        if fn value then                                  -- handed to the callback
            Just { index = index, value = value }         -- and answered too

        else
            findFirstHelp fn array (add index 1) len

    else
        Nothing
```

If `fn` could take `value` (write it, store it), then answering `value` as
well would make two owners. If `fn` may only look at it, nothing is
duplicated. The census assumed the worst: a call of a function it does not
know takes its arguments. That is where the 17 in Q3 come from.

### The proposal

**The callback is given a borrow when the function keeps the value or uses it
again; it is given the value when the function hands it over and never
touches it again.** Like D929 and D930, this is read off the generic
function's body, never written. The lambda the caller writes is then checked
against it:

```gren
-- rows : Array (Builder Int)

-- accepted: the callback only looks at each row
Array.findFirst (\row -> Builder.length row > 80) rows


-- refused: findFirst keeps the row it hands over, and this callback writes it
Array.findFirst (\row -> Builder.length (Builder.pushLast 0 row) > 80) rows
```

```
-- OWNERSHIP ------------------------------------------------ src/Main.geng

`row` is borrowed: `Array.findFirst` answers the element it gives this
function, so the function may only look at it.

7|     Array.findFirst (\row -> Builder.length (Builder.pushLast 0 row) > 80) rows
                                                           ^^^
`Builder.pushLast` takes it. To test a row with a push, copy it first:
`Builder.pushLast 0 (Builder.copy row)`.
```

And where the generic function hands the value over for good, the callback
may take it:

```gren
-- maybeRow : Maybe (Builder Int)
-- accepted: Maybe.map hands its contents to the function and keeps nothing
Maybe.map Builder.toArray maybeRow
```

`gren-format-lib` does exactly this (`Result.map Builder.toArray`, in
`Formatter.Results`).

### Why this and not something else

- **Always a borrow.** Simpler to say, but then `Maybe.map Builder.toArray`
  is refused, and a `Maybe` or `Result` of a builder could never be
  consumed through `map`. The code there is does it.
- **Always the value.** Then `findFirst`, `any`, `all`, `Dict.map`'s key and
  the rest duplicate, and are refused at an affine type, though each only
  ever wants its callback to look.
- **Written on the callback's type** (`((taken a) -> b)`). Precise, and a
  word on every higher-order signature in `core` for a case that only arises
  with builders, against D929's reasoning.

The proposal is D928's borrow rule, applied to a lambda's own parameter:
D928 already decided that a borrow may be handed to what only looks, and
that a closure that only reads may be given to a parameter that does not
escape.

## Q5 · What becomes of functions that split a container into parts?

### The question

Some functions take a container and answer pieces of it, each element in
exactly one piece. `Array.remove` (through `removeMany`) is

```gren
removeMany index toRemove array =
    ...
    primAppend
        (primSlice array 0 start)
        (primSlice array (add start count) len)
```

It uses `array` twice, once for each slice. For an `Array Int` that is
nothing: slices share the immutable array. For an `Array (Builder Int)`
the two slices hold different builders, so no builder has two owners, but
the rule sees `array` taken twice and cannot know the ranges do not overlap.
The census finds seven such in `core`: `Array.remove`, `removeMany`,
`insertMany`, `setMany`, `splice`, `popLast`, and `Task.sequence` (which
halves an array of tasks).

### Who wants them today

Nobody. The code there is keeps builders in `Builder`s, not `Array`s:
puritty's screen is a `Builder (Builder Int)`, written with
`Builder.update`, `swap` and `moveWithin` (D913), which `core` writes below
the rule and its tests hold (D928). No program outside `core`'s tests puts
builders in an `Array`.

### The options

**A. Refuse them at an affine element type until a program wants one, then
write them below the rule** (proposed). As D932 did for `sortWith`. The error
points at the builder-shaped alternative:

```
-- OWNERSHIP ------------------------------------------------ src/Main.geng

`Array.remove` cannot be given an Array of builders: it splits the array
into parts, which the checker cannot prove do not overlap.

9|     Array.remove 2 rows
                      ^^^^
Keep the rows in a Builder, and move them with `Builder.moveWithin`.
```

**B. Write them below the rule now**, as `Builder.update` is: each is
declared to take its array and hand each element on once, the checker trusts
that, and their tests hold it. Seven functions trusted for no program.

**C. Rewrite them to move elements one at a time**, provably: a loop that
pops each element off the front and pushes it onto one of the parts. The rule
then accepts them with no trust, and they cost a pass over the whole array
where a slice is a view (`Array.slice`'s documentation: on JavaScript and
natively it answers a view of a long array, and copies nothing). Slower for every program, to serve one that
does not exist.

### Not in question

Functions that **copy** elements out of a container the caller keeps
(`keepIf`, `partition`, `repeat`, `Builder.copy`) are not splitters: after
`Array.keepIf p rows`, the caller still holds `rows` and the result holds
the same builders. Those are real second owners, refused by D924's bound,
with nothing to decide. The way to keep some builders and drop others is to
take the container (a `taken` parameter of a function written for builders),
which no generic `Array` function can say.

## Q6 · How the answers fit together

- **Q1 and Q2 are about records, and independent of the rest.** Q1 decides
  what a move takes; Q2 decides in what order the checker sees the parts of
  one record expression. Either can be answered either way without touching
  the other.
- **Q3 is the bound's form; Q4 and Q5 are what it counts.** If Q3 is "inferred",
  Q4 and Q5 decide which functions the inference marks: Q4 removes the 17
  callback cases, Q5's A keeps the 7 splitters marked until a program needs
  them. If Q3 is "written", the same two answers decide which signatures
  carry the mark.
- **None of them is reached by a program today.** After D927, no program
  passes a builder to a generic function that keeps it twice, and two
  puritty sites read a plain field after a move. The answers shape the
  rules the checker will hold future code to, and what its errors say; they
  change no program that builds now.
- **What comes after.** With these five answered, the rules §OW8 left open
  are decided; F4's `once` is still to be designed in detail. The next step
  is the checker's own design: where in the compiler it runs, how it reads
  Core, and the first piece to build.
