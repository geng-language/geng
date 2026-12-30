# Refinement types

A refinement is a fact about an argument or a result, written in its type,
that the compiler proves at every call before the program runs.

```geng
getProven : (i : Int where 0 <= i && i < Bytes.length b) -> (b : Bytes) -> UInt8
```

`getProven` needs no `Maybe` and no bounds check, because a call that might
read outside `b` does not compile. This one is `core`'s `Bytes.getProven`.
The facts are checked at compile time and then erased: a refined program
runs the same code as an unrefined one, with no check added at run time.
`geng make` checks refinements on every target, and refuses a program whose
facts it cannot prove.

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
4. Inside `where`, every number is an integer and nothing wraps, a
   measure's answer included. In code, `Int` is 32 bits and wraps, and the
   checker knows it: `at + 8` that feeds a refined fact must be shown not
   to wrap, and a loop's inferred facts hold in 32 bits.
5. An error names the requirement, the call, each fact it had and where
   from, values that break it, and a rewrite when there is a safe one.
6. In a package, changing a refinement is a semver change like changing a
   type, and `geng package diff`, `bump` and `validate` work out its
   magnitude. A package is checked as a program is, by `geng make` and by
   `validate`, and an application checks every package it uses on every
   build.

## Why

Code that indexes into bytes and arrays either checks every index at run
time, answering a `Maybe` the caller cannot do anything with, or trusts a
test the author wrote and hopes it is right. Both go wrong:

- Branches that cannot happen. Many `Nothing` and `Err` branches are
  written only because a read might fail, and never run.
- Tests that are wrong. `Bytes.Decode.bytes` once tested `offset + n`
  against the length. With `offset = 1` and `n = 2147483647`, the sum
  wraps to a negative number, the test passes, and the read crashed on
  every target. A checker that knows `Int` is 32 bits finds that test at
  compile time, with those values.

## Writing a refinement

A name, `(b : Bytes)`, lets other refinements in the signature talk about
the argument. A refinement, `(i : Int where 0 <= i)`, is a name and a
predicate after `where`. A name that no refinement reads is refused: it
would look as if it meant something.

```geng
-- An argument, naming an argument after it: the index stays first, as
-- `Bytes.get`'s does, and its fact names the bytes.
getProven : (i : Int where 0 <= i && i < Array.length a) -> (a : Array x) -> x

-- The result, naming the arguments.
pushLast :
    x
    -> (a : Array x)
    -> (r : Array x where Array.length r == Array.length a + 1)

-- A callback's argument: `initialize` promises its function an index in range.
initialize :
    (n : Int where 0 <= n)
    -> ((i : Int where 0 <= i && i < n) -> x)
    -> Array x

-- An array that is never empty, so its first element always exists.
firstOf : (a : Array x where Array.length a > 0) -> x
```

### What a predicate may hold

- integer literals, and the names of the signature's arguments, or the
  result's own name in the result's predicate, or a callback's arguments
  in the callback's own predicates; never a value in scope;
- a record's fields, `m.index` and `o.move.index`, of a name that is a
  record (below);
- a name or field read directly is an integer, `Int` or any of `Int8`,
  `UInt8`, `Int16`, `UInt16`, `UInt32`, `Int64`, `UInt64` and `BigInt`
  (below), or a `Bool`, which is a condition:
  `(room : Int where not keep || 0 < room)` asks for room only when `keep`
  is `True`, and a caller passing `False` owes nothing;
- a name or field of any other type is read through a measure: `core`'s
  sizes, `Array.length`, `Bytes.length`, `Bytes.Owned.length`,
  `String.count`, `Dict.count`, `Set.count` and `Array.Builder.length`,
  each applied to a name or a field, `Array.length m.items`. A builder is
  read in range with `Array.Builder.getProven`, and its functions say what
  they do to its length: `pushLast` adds one, `set` keeps it, `toArray`'s
  array has it;
- `Maybe.isJust` and `Result.isOk`, measures that answer a `Bool`: which
  constructor a value is, a condition of its own (below);
- a measure of your own, a function declared `@measure`, applied to a name
  or a field of the type it measures: `isEmpty s`, `Shape.corners s`
  (below);
- `+`, `-`, unary `-`, and `*` of four values at most, `2 * n`,
  `rows * cols` or `n * n * (n + 1) * (n + 1)`, but not a product of five
  (below);
- `^` between two literals, `a < 2 ^ 128`, read as the number it makes,
  and of a literal base and an `Int` exponent a value names, `a < 2 ^ k`
  (below);
- `//`, and `modBy`, `divFloor` and `remainderBy` applied to two numbers,
  divisor first: `tail == modBy 8 (head + size)` (below);
- `Bitwise`'s functions, qualified as code writes them, by a constant,
  `wire == Bitwise.and 7 key`, or between two values,
  `r == Bitwise.and a b`, each the value the same call is in code; and
  `Bitwise.popCount` of one operand;
- the `BigInt` module's exact functions, qualified as code writes them:
  `add`, `mul`, `subBy`, `negate`, `abs`, `min`, `max`, `fromInt`,
  `fromInt64`, the tests `isZero`, `isNegative`, `isEven`, `isOdd`,
  `fitsSigned` and `fitsUnsigned`, and the bits `and`, `or`, `xor`,
  `complement`, `shiftLeftBy`, `shiftRightBy`, `maskTo` and `toSigned`:
  `BigInt.fitsUnsigned 64 x`, `r == BigInt.fromInt n`. A test is a
  condition, so `Maybe.isJust r == BigInt.fitsSigned 32 x` compares two.
  `BigInt.toInt` says its `Just` is the value and is there exactly when
  the value fits in an `Int`, so `Maybe.withDefault 0 (BigInt.toInt x)` of
  an `x` from 0 to 31 is from 0 to 31; `BigInt.toIntProven` takes a value
  known to fit and has no `Maybe`. `and`, `or` and `xor` between two
  values keep their operands' signs and a power of two they are both
  below, `x < 2^32`;
- `Array.member`, `Set.member` and `Dict.member` of two names or fields, a
  value and its container: `(x : a where Array.member x items)`, that the
  value was read out of the container (below);
- a `Bytes` or an `Array` of integers compared with another by `==` or
  `/=`, element by element, `r == Array.pushLast x xs`; each side a name or
  field, or `core`'s `Array.pushLast`, `Array.append`, `Array.slice`,
  `Bytes.slice` or `Bytes.fromUInt8s` of one, or `Bytes.flatten [ a, b ]`
  of two, and `Array.getProven i xs` or `Bytes.getProven i b` an element,
  an integer (below); `Array.length` or `Bytes.length` of any of these, or
  of a measure's call that answers a sequence, `Bytes.length (text runs)`,
  is that sequence's length;
- `<`, `<=`, `>`, `>=`, `==` and `/=`, each comparing two numbers, and `==`
  and `/=` comparing two conditions, never a condition and a number;
- `&&`, `||`, `not`, `True`, `False` and parentheses.

Nothing else: no call of a function of your own that is not a measure
(`NOT A MEASURE`), no record built in a predicate and no floats (`BAD
REFINEMENT`), no product of five values (`NONLINEAR REFINEMENT`), no
`^` but those above (`EXPONENT IN A REFINEMENT`), no sequence in
arithmetic or an order (`SEQUENCE IN ARITHMETIC`), and a sequence's
function with its own arguments only (`SEQUENCE FUNCTION'S ARGUMENTS`),
and a length of a sequence only (`NOT A SEQUENCE IN A REFINEMENT`). The compiler refuses
anything outside the list where it stands.

A predicate's arithmetic is exact. It is never run, so
`at + 4 <= Bytes.length b` means what it says over the integers, and is
the same refinement as `at <= Bytes.length b - 4`. It is the program's own
arithmetic that wraps, and the checker that watches it (below).

A measure's answer is an integer too. `total xs`, `size t` and
`Bytes.length (text runs)` are what the measure's arithmetic makes,
exactly, with no `Int` range to stay in, though the measure's type says
`Int`. So `total r <= 2147483647` of a push is not proved, since
`total [2147483647, 1]` is 2147483648, and an error may show a measure
past `Int`'s range, `size r = 2147483649`, and say why. A bound a proof
needs, `total xs <= 10`, is one a refinement must give.

Code's own call of a measure computes in `Int`, and wraps where the
measure's answer would pass `Int`'s range. So a call of one that does
arithmetic, `length xs`, must be shown to stay within `Int` wherever a
goal relies on it, as any of the program's sums must: `counted xs =
length xs` promising `r == length xs` is refused, since on a list of
2147483648 elements code's `length` wraps, and it is proved once the
argument says `length xs <= 100`. A measure that only adds up counts and
sizes, whose every answer is `0`, `1 + length rest`, `size l + size r + 1`
or `Bytes.length piece + total rest`, is known to be at least 0, and so is
a fold that does, so a bound on the top is all it needs.

Code's call of a recursive measure is the measure's only where each value
its body tests, or passes on to a call, stays within `Int` under the body's
own conditions, since code branches on what it computes at every level:
`twice (n - 1)` after `n <= 0` keeps it, and `if size l > 1000`, or
`ascending (head + 1) rest` with no bound on `head`, does not. Each such
value is a goal of the measure in `geng report proofs`. One that is not
proved refuses nothing, and the measure means what it says in a
refinement; but code's call of it is then a value of its type and no more,
and a claim that it is the measure, `r == deep t`, is refused, saying why.

### Where you may write one

On the arguments and the result of a top-level or `let` signature,
callbacks included; as the whole of a type alias; after a record field's
type; as a variant's whole argument; and on the element of an `Array` or
an `Array.Builder` and the payload of a `Maybe` or a `Result`'s `Ok` at
those places. Each is described below. Not on an expression's annotation.

### Your own measures

A function declared `@measure` may be called in a predicate, and the
checker reads what it says of each constructor:

```geng
type Shape
    = Circle Int
    | Square Int
    | Empty


@measure
isEmpty : Shape -> Bool
isEmpty s =
    when s is
        Empty ->
            True

        _ ->
            False


@measure
corners : Shape -> Int
corners s =
    when s is
        Square _ ->
            4

        _ ->
            0


side : (s : Shape where not (isEmpty s)) -> Int
```

`side (Circle 3)` is proved, since a `Circle` is not `Empty`; so is
`side s` under a `when s is` that has already taken `Empty`, or under
`if isEmpty s then ... else`, since a measure called in code is read the
same way. `side s` with nothing known of `s` is refused, with `s is not
Empty` as what it asks. A result promised as `r == corners s` is proved
branch by branch.

A measure is held to rules, each refused with the rule it breaks, `NOT A
MEASURE`:

- it names each argument in its definition, and is declared in the module
  of the type it measures, a custom type or a record alias, so what it says
  is known wherever that type is matched; each argument is such a type or
  an `Int`, and there may be several, `sumFrom lo hi`;
- it answers an `Int` or a `Bool`;
- its body is one `when` over one of its arguments, each branch a
  predicate's term over what the pattern binds and the other arguments, or
  such a term over the arguments themselves, an accessor such as `b.used` or
  `Array.length b.items`; a branch may be an `if` of such terms,
  `if head < k then 1 + countBelow k rest else countBelow k rest`, and a
  measure with an `Int` argument may be one `if`, `else if` and all;
- it may call itself (below): a measure of an `Int` on any term,
  `twice (n - 1)`, and one of a custom type on a name its pattern binds,
  `size left`.

Its own module names it bare, `isEmpty s`; another module names it as it
names `Array.length`, `Shape.isEmpty s`, or bare when the import exposes it.
A predicate may give it several arguments, and an `Int`'s any term:
`sumFrom (lo + 1) hi` in its own module, `Ints.sumFrom (lo + 1) hi` in
another, each argument of the type its annotation names.

### A measure that calls itself, and a proof by induction

A measure of an `Int` may call itself. The checker reads each call of it
one level down: `twice n` is `0` where `n <= 0` and `2 + twice (n - 1)`
otherwise, with `twice (n - 1)` a value of its own. Its recursion must end,
as a function's must when its promise is relied on, or the build is
refused, `RECURSION MAY NOT END`.

A measure of a custom type may call itself on a part of the value it
matched, which is how a list's length or a tree's size is written. A value
the program builds, `Cons { head = x, rest = Nil }`, is read through to its
end, so its length is known to be 1. What it answers is an integer, as
every measure's is: a tree's size is not held below the largest `Int`, and
a proof that needs it held there, code's `size t` handed to a refinement
among them, needs a refinement that says so.

A lemma, declared `@lemma`, is then proved by induction. Its recursive
call, `_ = twiceIsDouble (n - 1)`, is the hypothesis: what it promises of
`n - 1` is known after it.

```geng
@measure
twice : Int -> Int
twice n =
    if n <= 0 then
        0

    else
        2 + twice (n - 1)


-- proved: at 0 from the definition, above it from the hypothesis
@lemma
twiceIsDouble :
    (n : Int where 0 <= n && n <= 1000)
    -> ({} where twice n == 2 * n)
twiceIsDouble n =
    if n == 0 then
        {}

    else
        let
            _ =
                twiceIsDouble (n - 1)
        in
        {}
```

A product in the fact is multiplied out where it meets the hypothesis: for
`2 * sumTo n == n * (n + 1)`, with `sumTo` adding `n` to `sumTo (n - 1)`,
the hypothesis at `n - 1` is about `(n - 1) * (n - 1)`, which is
`n * n - 2 * n + 1`, and the base case's `n == 0` makes `n * n` 0, so both
are proved.

Over a custom type the induction follows the value's shape, a hypothesis
for each part:

```geng
type Tree
    = Leaf
    | Node { left : Tree, right : Tree }


@measure
size : Tree -> Int
size t =
    when t is
        Leaf ->
            1

        Node { left, right } ->
            1 + size left + size right


-- proved: for a `Leaf` from the definition, for a `Node` from both
-- hypotheses
@lemma
sizePositive : (t : Tree) -> ({} where 1 <= size t)
sizePositive t =
    when t is
        Leaf ->
            {}

        Node { left, right } ->
            let
                _ =
                    sizePositive left

                _ =
                    sizePositive right
            in
            {}
```

A caller uses the lemma by calling it, `_ = twiceIsDouble k`, and nothing
of it runs: the call is pure and its answer is read by nothing. The checker
applies no lemma unasked.

A lemma is held to rules, each refused with its own error:

- it answers `{}`, `A LEMMA ANSWERS {}`, and refines something, `LEMMA
  PROVES NOTHING`;
- its answer may be written `({} where P)` with no name, and no other
  refined type may, `REFINED TYPE WITH NO NAME`. A named `(r : {} where P)`
  is accepted too;
- a call of it is a fact of its own, `_ = lemma args`, and nothing else: a
  call whose answer is read, or the lemma passed on as a value, is refused,
  `A LEMMA'S ANSWER IS READ`;
- a recursion through it must end, as a function's must when its promise
  is relied on.

`geng report proofs` lists what each lemma proves as `what the lemma
twiceIsDouble proves`. In a standard package, `@lemma` and then `@trusted`
on the next line is an axiom: what it states is assumed, not proved.

### Which constructor a value is

`core`'s functions that answer a `Maybe` say when it is a `Just`:

```geng
Array.first :
    (array : Array a)
    -> (r : Maybe a where Maybe.isJust r == (Array.length array > 0))


Array.get :
    (index : Int)
    -> (array : Array a)
    -> (r : Maybe a where Maybe.isJust r == (index < Array.length array && 0 <= index + Array.length array))
```

and `last`, `popFirst`, `popLast`, `minimum` and `maximum` as `first` does,
and `Bytes.get` as `get` does for an index that is not negative. So a
`Just` from `Array.first a` says `a` is not empty, and the `Nothing` of an
array known not to be empty is never taken:

```geng
headOr : Int -> Array Int -> Int
headOr default a =
    when Array.first a is
        Just _ ->
            Array.getProven 0 a   -- proved: `a` is not empty here

        Nothing ->
            default
```

A function of your own promises the same way,
`(r : Maybe Int where Maybe.isJust r == (0 <= x))`, and is held to it.
`Array.get`'s `Just` does not say its index is not negative, since
`get -1` reads the last item.

What is inside a `Just` is said by refining the payload,
`Maybe (x : Int where 0 <= x && x < 10)`. `String.firstIndexOf`,
`firstIndexOfFrom` and `lastIndexOf` say theirs is from 0 to
`String.count` of the string searched, and `withDefault` of a `Maybe` that
`Maybe.map`'s or `andThen`'s callback made is the default or what the
callback made. A `Result`'s `Ok` is refined the same way,
`Result String (d : Int where 0 <= d && d < 10)`, and read through
`Result.map`, `andThen`, `withDefault`, `withDefaultLazy`, `toMaybe`,
`fromMaybe`, `mapError` and `onError`; its error is not refined. A `Maybe`'s
`withDefaultLazy` is read as its `withDefault` is.

### Refined type aliases

A refined type alias names a refinement to write it once. `core` gives you
`Nat`, an `Int` that is never negative, and you can write your own:

```geng
-- core's, in Basics:
type alias Nat =
    (n : Int where 0 <= n)

-- your own: the body is one named type and its predicate, about that name.
type alias Percent =
    (p : Int where 0 <= p && p <= 100)

half : Nat -> Int

-- Named, so another refinement can read it, and with more asked of it:
-- this is `0 <= i && i < Array.length a`.
getProven : (i : Nat) -> (a : Array x where i < Array.length a) -> x

below : (i : Nat where i < 10) -> Int
```

Where it is written, its predicate is that argument's or result's, said of
its name: an error at a call of `getProven` says `0 <= i`. A bare `Nat` has
the alias's own name, `n`, or `n2` when the signature already has an `n`.
Its predicate reads only its own value, so `Nat` cannot say "an index into
this array": write that one out. An alias with a value as a parameter is
not available.

A refined alias goes only where a signature names a value, in a field of a
record there, in a field of a type alias's record, as the whole argument
of a variant, or as the element of an array, a builder or a `Set`, the
payload of a `Maybe`, or the key or value of a `Dict` at a signature's
position: `Array Nat`, `Maybe Nat`, `Maybe { count : Nat }`,
`Dict String Nat`. A refined record alias, which is a type invariant
(below), goes anywhere a type does. `Maybe { count : Nat }` in a type
alias's field and `(x : Nat)` in an expression are refused, `MISPLACED
REFINEMENT`, since nothing there is a value its predicate is about, and
dropping it there would promise you what nothing checks. An alias whose
whole body is a refined alias, `type alias Here = Term`, is that alias.

### A record's invariant

A record's invariant is a refined alias over the record, its predicate
reading the fields:

```geng
type alias Move =
    (m : { items : Array Item, index : Int } where 0 <= m.index && m.index < Array.length m.items)

-- every `Move` keeps it, so the read needs no test
apply : Move -> Item
apply move =
    Array.getProven move.index move.items

-- asked of each `Move` built here
next : Move -> Move
next move =
    if move.index + 1 < Array.length move.items then
        { move | index = move.index + 1 }

    else
        move
```

A field's predicate may be written on the field, after its type, naming
the record's other fields bare:

```geng
type alias Move =
    { items : Array Item
    , index : Int where 0 <= index && index < Array.length items
    }

type alias Span =
    { start : Int where 0 <= start
    , end : Int where start <= end
    }
```

It means just what the whole-record form means: this `Move` is the one
above, its predicate `0 <= move.index && move.index < Array.length
move.items`, and a bare `Move` in a signature is named `move`, from the
alias. Each field's predicate is joined to the others' with `&&`. Put a
fact on the field it bounds; one that ties two fields, `start <= end`, may
go on either.

A field's name hides any other name in its predicate, and the predicate may
name only the record's fields, so one that reads an argument of the
signature, `index < n`, is refused with `UNKNOWN NAME IN REFINEMENT`; write
it on the whole record instead, `(r : { ... } where r.index < n)`. The two
forms combine: `(m : { items : Array Int, index : Int where index <
Array.length items } where m.index >= 0)` is both predicates. A record
written in a signature may carry field predicates as well, named or bare (a
bare one is named `record`).

A record with a refined field is a refined type, so it goes where a refined
alias goes: a type alias's body, an argument or a result, a variant's whole
argument, a field of a type alias's record, or a `Maybe`'s payload at a
signature's position, `Maybe { index : Int where index >= 0 }`. An
extensible record, `{ r | index : Int where ... }`, is refused with
`MISPLACED REFINEMENT`.

### A refined record alias is a type of its own

Its predicate is an invariant: it holds of every value of the alias. A
record becomes one only where it is built as one, a literal or an update
whose type is the alias, and the compiler asks the predicate there; it
then knows it wherever one turns up, through a `Maybe`, a fold's
accumulator, a `Task` or another record's field. Where the alias is
written it is just its type, so a function taking a `Keys` asks nothing of
its caller and can be passed around like any other. An alias with no
refinement is a name for its record, as in Gren.

```geng
type alias Keys =
    { stack : Array Int
    , at : Int where 0 <= at && at < Array.length stack
    }

type alias Term =
    { keys : Keys
    , depth : Int
    }

flags : Term -> Int
flags t =
    -- proved: every `Keys` keeps its invariant
    Array.getProven t.keys.at t.keys.stack

later : Task Never Term -> Task Never Int
later task =
    Task.map (\t -> Array.getProven t.keys.at t.keys.stack) task
```

An application's `Model` may hold `Array Move` and `Maybe Move`, and every
`Move` read out of them keeps its rule.

A record type written out, `{ stack : Array Int, at : Int }` in a
signature, a library's or `core`'s, is not a `Keys`, even with its fields,
and giving one where a `Keys` is wanted is a type error:

```
-- REFINED TYPE NEEDED ------------------------------------- src/Main.geng

`width` needs a `Span`, but this argument is a record of the same shape:

23|     width (Refined.spanOf 3)
              ^^^^^^^^^^^^^^^^^^
`spanOf` answers:

    { end : Int, start : Int }

A `Span` is more than its shape: every one must keep

    0 <= span.start && span.start <= span.end

and a record becomes a `Span` only where it is built as one, so that this can be
checked there.

Hint: Build a `Span` from it, and the check happens where you build it:

    { end = r.end, start = r.start }

where `r` is what `spanOf` answers.
```

A function of your own that makes one says so in its type,
`spanOf : Int -> Span`, and its record is asked where it is built, inside
it. Two refined aliases of one shape are two types. A function generic in
its record (`{ r | at : Int } -> { r | at : Int }`) can be given a `Keys`,
and since it may write a field the invariant reads, what it answers is
asked where the call's type is a `Keys`.

A record literal passed where a `Move` is asked is held to the predicate
with the values it was written with; an update is held with the fields it
wrote and the rest of its base. The checker reads a record's fields
wherever they are read, so a field tested and then used is the same value,
with or without an alias: `if 0 <= m.index && m.index < Array.length
m.items then Array.getProven m.index m.items` is proved of any record. A
record chosen by an `if`, `m = if reset then { move | index = 0 } else
move`, is either branch's, field by field, so its other fields keep what
was known of them.

A record at a signature's position may have a refined alias for a field:
the predicate is asked of that field, and known of it, as it would be of
the alias alone.

```geng
split : Move -> { move : Move, rest : Int }
split move =
    { move = next move, rest = Array.length move.items - move.index }

-- the result's `move` is a `Move`: `apply` needs no test
fromSplit : Move -> Int
fromSplit move =
    let
        parts =
            split move
    in
    apply parts.move + parts.rest
```

### Refined elements

An array's elements may be refined: `Array (x : Int where 0 <= x && x <
256)`, and the same of an `Array.Builder` and of a `Maybe`'s payload, at a
signature's arguments and result and at a record alias's field. What each
element is, is known wherever one is read and asked wherever an array is
given, a table saying what `core`'s array functions do with elements
(`set`, `pushLast`, a literal, `flatten`, what the callback of `map`,
`initialize`, `update`, `mapAndKeepJust` or `mapAndFlatten` makes, and the
payloads of `first`, `minimum`, `maximum`, `popFirst` and `popLast`). An
empty array, `Set` or `Dict` meets any refinement of its elements. What `reverse`,
`keepIf`, `slice` and the other functions that keep some of an array's
elements return is known to hold only the original's, so an element read
out of it is `Array.member` of the original. A lambda given to `core`'s
`map`, `indexedMap`, `keepIf`, `any`, `all`, `findFirst`, `update`,
`sortBy`, `sortWith` or `Maybe.map` knows each element it is handed as one
of the array's, so `Array.map (\n -> needs n) sizes` is proved when
`sizes`' elements are what `needs` asks. A `let`'s constant with a
signature, `sizes : Array (n : Int where ...)`, is known by its signature
where it is read, as a top-level one is.

A record's field may name its elements where the record is a signature's
argument or result, as a record alias's field does:

```geng
firstCell :
    { width : Int, cells : Array (c : Int where 0 <= c && c < 256) }
    -> (r : Int where 0 <= r && r < 256)
```

There it is a contract of the call, asked of the record a caller gives and
known by the function, where on a record alias it is the alias's
invariant, asked wherever one is built. A variant's record may name them
too, `type Screen = Screen { cells : Array (c : Int where 0 <= c && c <
256) }`: they are asked where `Screen` is applied and known where a
pattern matches it. A field of a field, a `Dict`'s value and a record
whose other fields are refined are read the same way. A record alias's
field's element may also be written as a refined alias, `cells : Array
Byte` for `type alias Byte = (b : Int where 0 <= b && b < 256)`, and means
what `cells : Array (b : Int where 0 <= b && b < 256)` does.

An element that is a record may be refined by its fields, `Array (r : Point
where 0 <= r.x)`: a record read out is known to meet it, and an array given
where it is asked, written out or not, is asked to.

An element that is itself a container may be refined by its own measure,
`Array (q : Array Int where Array.length q == 64)`: a table of 64 read out
of the array is known to be 64 long, and an element given (in a literal,
by `pushLast` or `set`, a `Dict`'s by `Dict.set`) is asked to be. Elements
a callback made (`map`, `initialize`) are not followed for such an
element, and are refused. A record alias's field may name a `Dict`'s
values so too, `quant : Dict Int Quant`.

A `Set`'s elements are refined as an array's,
`Set (d : Int where 0 <= d && d < 16)`, and a `Dict`'s keys and values
each, `Dict (k : Int where 0 <= k && k < 16) (v : Int where v > 0)`. What
they are is known where `get`, `first`, `keys`, `values`, a fold or a
lambda given to `map`, `keepIf`, `any`, `all`, `findFirst` or `partition`
reads one, and asked of what `set`, `singleton`, `union`, `remove`,
`update` and `map` make. A key or a value names each in turn, so only its
own predicate reads it, and neither is `taken`: its `Dict` is.

A function of your own may promise its callback only elements of one of
its containers, by refining the callback's argument with `member`:

```geng
anyOf :
    ((x : a where Array.member x items) -> Bool)
    -> (items : Array a)
    -> Bool
anyOf keep items =
    Array.any (\x -> keep x) items
```

Where `anyOf` calls `keep`, its argument must have been read out of
`items`: by a lambda `core`'s functions hand it to, a fold, or the `Just`
of `get`, `first`, `last` or `findFirst`. A caller's lambda,
`anyOf (\x -> needs x > 4) sizes`, then knows `x` is one of `sizes`', and
so whatever `sizes`' elements are known to be. `Set.member x s` says the
same of a set, and `Dict.member k d` of a dictionary's keys. `member`
takes two names, never an expression, and asks no `Eq` or `Ord` of the
type, since it says where the value came from rather than comparing it.

### A loop over a builder

A loop that steps a large array writes it as an owned builder: written in
place on every target, 7 to 21 ns a step natively and on node at any size,
where `Array.set` copies the whole array each step. The checker answers the
same goals of either, and the ownership checker promises the builder is
never copied (`geng help ownership`):

```geng
type alias Machine =
    { memory : Builder (x : Int where 0 <= x && x < 256)
    , pc : Int where 0 <= pc && pc < Builder.length memory && Builder.length memory <= 1048576
    , acc : Int where 0 <= acc && acc < 256
    }

step : (taken s : Machine) -> Machine
step s =
    let
        n =
            Builder.length s.memory

        -- proved: the invariant puts `pc` inside the memory
        x =
            Builder.getProven s.pc s.memory

        acc =
            modBy 256 (s.acc + x * 3 + 1)
    in
    -- asked: `acc` is a byte, and the new `pc` is inside the memory
    { memory = Builder.set (modBy n (s.pc * 7 + acc)) acc s.memory
    , pc = modBy n (s.pc + 1 + acc)
    , acc = acc
    }

run : Int -> (taken s : Machine) -> Machine
run k s =
    if k <= 0 then
        s

    else
        run (k - 1) (step s)
```

The bound on the memory's length is what keeps `s.pc + 1 + acc` within
`Int`: with only `pc < Builder.length memory`, a memory of 2^31 - 1
elements would let it wrap.

### A constructor's contract

When a variant's argument is a refined alias, or a record with refined
fields, every `Decoder b` is asked to show it, and every match knows it of
what it binds:

```geng
type alias Lead =
    (lead : Int where lead == 0 || (0x81 <= lead && lead <= 0xFE))

type Decoder
    = Decoder Lead

type Path
    = Path { bytes : Bytes, sep : Int where 0 <= sep && sep <= Bytes.length bytes }

-- asked where the constructor is applied, in any module
afterLead : Int -> Decoder
afterLead b =
    if 0x81 <= b && b <= 0xFE then
        Decoder b

    else
        Decoder 0

-- known where it is matched: the read needs no test of its own
rowOf : (rows : Array Int where Array.length rows == 126) -> Decoder -> Int
rowOf rows d =
    when d is
        Decoder lead ->
            if lead == 0 then
                -1

            else
                Array.getProven (lead - 0x81) rows
```

A wrong one is refused where it is built, as a wrong argument is at a call:
`Decoder b` under `0x80 <= b` is `CANNOT SHOW A REFINEMENT`, with
`b = 128`. A refined constructor passed as a function,
`Array.map Decoder bytes`, is refused too, since nothing is known of the
argument it will get; write the lambda and test there. The refinement is
written through an alias or on a record's fields: a name or predicate
written on the argument itself, `Decoder (lead : Int where ...)`, is
`MISPLACED REFINEMENT`.

### Inside a `let`

A `let`'s predicate may also name an argument of the signatures around
it: the name the signature gives, not the name the body's pattern gives.
Name the argument in the outer signature for the `let` to read; a name
only a `let` reads is not unused.

```geng
sum : (a : Array Int) -> Int
sum arr =
    let
        go : (i : Int where 0 <= i && i <= Array.length a) -> Int -> Int
        go i acc =
            if i < Array.length arr then
                go (i + 1) (acc + getProven i arr)

            else
                acc
    in
    go 0 0
```

The outer result and a callback's arguments are out of reach, as they are
for the outer signature's own arguments, and a `let`'s signature may not
give a name a signature around it already gives.

### Layout

`geng fmt` keeps a refined type on one line, as it keeps every signature,
with one space around each operator. A signature broken before each `->`
stays broken, one argument a line:

```geng
fixed32 :
    (b : Bytes)
    -> (at : Int where 0 <= at && at + 4 <= Bytes.length b)
    -> Int
```

## What the checker proves

At a call, every argument refinement must follow from what is known at
that point:

- the tests on the path to the call, `if i < Array.length a then …`;
- the refinements on the calling function's own arguments;
- the result refinements of the functions it called;
- for a loop, the facts the checker infers about it.

```geng
sum : Array Int -> Int
sum a =
    let
        go i acc =
            if i < Array.length a then
                go (i + 1) (acc + getProven i a)

            else
                acc
    in
    go 0 0
```

`getProven i a` needs `0 <= i` and `i < Array.length a`. The test gives the
second. The first comes from the loop: `go` starts at 0 and only adds 1,
and the checker finds that for itself, so nothing in `sum` is written for
it.

Inside a function, its argument refinements are facts, and its result
refinement is something it must show at each place it returns.

### Which facts you write

An exposed function's arguments and results are its contract, and you
write them. A function that is not exposed and calls itself, a loop, has
its facts inferred; in `core`, 105 loops' invariants are inferred with
nothing written. What inference does not reach is a helper whose caller
tests the index, functions that call each other, and a loop whose facts
relate three values, such as a merge's output index. For those, you write
a refinement on the loop or test the index before the read.

A `let`'s function with no signature is walked at each call, with that
call's arguments, when every use of it is a call with all its arguments: a
helper of a line, `next k = at k`, proves at `next 1` what `at 1` would.
Its goals are reported once, at the helper, holding only if they held at
every call. A helper passed as a value (`Array.map next xs`) or given part
of its arguments is walked once, knowing nothing of them; give it a
refined signature to say what it needs. So is a helper that would walk
more than 32 bodies at one call, its own and those of the helpers it
calls: helpers each calling the last twice double that count with each
level, so the sixth of them is walked once, and the count starts again
after it.

A fold of `core`'s is a loop: `Array.foldl`, `foldr`, `indexedFoldl` and
`indexedFoldr`, and the folds of `String`, `Set` and `Dict`, walk their
function as a loop's body, so the accumulator's invariant is inferred from
the start value and the step. A step that calls `step : Int -> (n : Int
where 0 <= n && n <= 100) -> (r : Int where 0 <= r && r <= 100)` keeps
`0 <= acc && acc <= 100`, and the fold's result is known to as well. What
the step asks of the accumulator is among the facts tried, as a loop's own
comparisons are.

A fold also counts its turns, the elements it has taken so far, and ends
when they reach the folded value's length or count. So an invariant may
compare the accumulator with the turns, and what it says holds of the
result against the length. `Array.foldl (\_ n -> n + 1) 0 xs` keeps `n ==
the turns`, so it answers `Array.length xs`. A step that pushes at most
one element keeps `Array.length acc <= the turns`, so its result is no
longer than `xs`. A record's arrays are counted field by field, and
together: `Array.length acc.runs + Array.length acc.text <= the turns`. A
`let`'s step with no signature is walked at the fold, as a call of it is.

A measure of an `Array` is a fold of it, from a term, by a lambda whose body
is a term over the element and what the fold has made, or an `if` of such:

```geng
@measure
total : Array Int -> Int
total xs =
    Array.foldl (\x n -> n + x) 0 xs


-- proved: `pushLast` is `foldl`'s step
pushed : (xs : Array Int) -> (r : Array Int where total r == total xs + 5)
pushed xs =
    Array.pushLast 5 xs
```

An empty array's measure is what the fold starts from, and an element put
at an end makes the step's value of it and the array before: `pushLast`
for `foldl`, `pushFirst` for `foldr`, and either when the step adds a term
of the element alone, as `total`'s does. A fold that builds an array is
proved by the measure against its turns: `Array.foldl (\_ acc ->
Array.pushLast 1 acc) [] xs` keeps `total acc == the turns`, so its
`total` is `Array.length xs`. Of an array the checker does not see built,
`Array.map`'s or a `filter`'s, nothing is known.

An array written out has the measure of its elements, `total [ x, 3 ] ==
x + 3`, up to 64 of them.

`Bytes.totalLength` is `core`'s own such measure: how many bytes an `Array
Bytes` holds. `Bytes.flatten` promises an answer that long, and
`Bytes.slice from to b` one of `to - from` bytes where
`0 <= from <= to <= Bytes.length b`, and never one longer than `b`, nor than
a `to` of 0 or more:

```geng
import Bytes exposing (Bytes)


-- proved: no byte is lost
halves :
    (n : Int where 0 <= n)
    -> (b : Bytes where n <= Bytes.length b)
    -> (r : Array Bytes where Bytes.totalLength r == Bytes.length b)
halves n b =
    [ Bytes.slice 0 n b, Bytes.slice n (Bytes.length b) b ]
```

A measure may also fold an array to a sequence, a `Bytes` or an `Array` of
integers, from the empty one, by a step that appends to what the fold has
made: `Array.append`, `Array.pushLast`, `Bytes.fromUInt8s`, or
`Bytes.flatten` of two, since `core` has no `Bytes.append`. A predicate
compares what it answers as any sequence (see "What a sequence holds"
below):

```geng
@measure
text : Array Run -> Bytes
text runs =
    Array.foldl (\r acc -> Bytes.flatten [ acc, r.bytes ]) Bytes.empty runs


-- proved: the run's bytes are the text
textOne : (b : Bytes) -> (r : Array Run where text r == b)
textOne b =
    Array.pushLast { control = False, bytes = b } []


-- proved: a run pushed never makes the text shorter
textLonger :
    (runs : Array Run)
    -> Run
    -> (r : Array Run where Bytes.length (text r) >= Bytes.length (text runs))
textLonger runs run =
    Array.pushLast run runs
```

A push defines the new array's sequence as the step's of the old one's,
and an empty array's is empty. `Bytes.length (text r)` is the length of
that sequence, which its definitions say: a push is as long as the old
text and the run's bytes.

A count kept beside a fold is the measure of what the fold has visited.
Each turn defines the measure of the first `the turns + 1` elements, a
`foldr`'s last, from the element and the first `the turns`, and the checker
offers each `Int` accumulator `n == m (Array.slice 0 (the turns) xs)` as an
invariant, for each fold measure `m` of the elements' type. So a fold that
counts the control runs is proved to be a measure that counts them, from
either end when the measure's step adds a term of the element alone. The
invariant is kept only where the step's sum stays within `Int`:
`Array.foldl (\r n -> n + Bytes.length r.bytes) 0 runs` is not proved to be
`Bytes.length (text runs)`, since two runs may share one `Bytes` as long as
the largest `Int`, and the sum can wrap.

### `Int` is 32 bits

Where the program's `+` or `-` feeds a refined fact, the checker must also
show that it does not wrap. This is the check that finds the `Bytes.Decode`
crash. Arithmetic that feeds no refinement wraps as it always has and is
checked for nothing; `geng report overflow` lists what of it overflows with
values of ordinary size (`geng help overflow`). A sum in what a call
promised, `Array.get (a + b) arr`'s answer, owes only when a goal needs
that promise: a goal that holds without it asks nothing of the sum. Lengths
are not capped, so two positions or two lengths added together can wrap,
and the checker says so. Each of these is refused, since it may wrap, and
the rewrite after it says the same and is accepted:

- `at + 8 <= Bytes.length b`, with only `at <= Bytes.length b` known:
  write `at <= Bytes.length b - 8`;
- `(lo + hi) // 2`: write `lo + (hi - lo) // 2`.

A loop's facts are inferred in 32 bits too. A loop that starts at 0 and
adds 2 while `i < Array.length a` does not keep `0 <= i`: at the largest
`Int`, `i + 2` wraps negative, and the loop goes on below 0. The checker
leaves such a fact out, and an error in the loop says which sum it was.
When nothing in the loop needed the fact, the build takes it, and
`geng report proofs` shows the sum as open, with the values that wrap it and what
the loop lost (`geng help proofs`). A loop whose test is `Array.get`'s
`Nothing` needs no refinement and owes nothing.

### Remainders

`modBy`, `divFloor` and `remainderBy` are read as `Basics` computes them.
By a literal each is exact: `modBy 8 (p + 1)` is in `0..7` and differs from
`p + 1` by a multiple of 8, so a cursor that wraps stays a slot, and
`modBy 16 c` is `c` when `c` is `0..9` already. By any other divisor, only
what holds for each sign of it: `modBy size hash` with `0 < size` known is
in `0..size - 1`, and `divFloor size n` is 0 where `0 <= n < size` and
between 0 and `n` where `n` is at least 0; it is not `n / size`, so
`2 * divFloor 2 n <= n` with a `2` a value names is not shown. None of the
three can wrap, so none owes anything; its operands owe what they always
did. A remainder written in a predicate is read the same way, and the same
remainder of the same sum is one value wherever it is written, so a ring
buffer's `tail == modBy 8 (head + size)` is proved of the ring a put builds
with `modBy 8 (r.tail + 1)`.

### The other integer types

`Int8`, `UInt8`, `Int16`, `UInt16`, `UInt32`, `Int64` and `UInt64` are read
as `Int` is, each with its own range: `b + 1` at `UInt8` owes that it stays
within 0 to 255, and is refuted at `b = 255`; `n - 1` at `UInt32` owes
`n >= 1`; a sum of `Int64`s past `Int`'s range is fine. A predicate is
typed as code is: a bare literal is the type of what it is compared with
(`b == 255` at `UInt8`, a literal past `Int`'s range at `Int64`), a literal
outside that type is refused, and comparing two types, `r == b` with `r` an
`Int` and `b` a `UInt8`, is a type mismatch, as in code. A conversion to a
wider type is the same value, so `UInt8.toInt b` indexes a table of 256;
one that may wrap, `UInt8.fromIntWrap n`, is a value of its type that the
checker knows only the range of. `Bitwise` is read at every integer type,
at that type's width, signed or not: `Bitwise.and 15 b` at `UInt8` is below
16; `Bitwise.popCount` is from 0 to its type's width.

### `BigInt`

An integer of any size has no range: `a + b` and `a * b` at `BigInt` owe
nothing, and a width is a refinement,
`type alias U128 = (a : BigInt where 0 <= a && a < 2 ^ 128)`. Wrapping is
written: `BigInt.maskTo 128 (a + 1)` is a `U128`, and `a + 1` is refuted at
the largest one.

The `BigInt` module's arithmetic is read as `Basics`' (`add`, `mul`,
`negate`, `subBy b a` as `a - b`, `abs`, `min`, `max`), `fromInt` and
`fromInt64` are the same value, `isZero`, `isNegative`, `isEven`, `isOdd`,
`fitsSigned` and `fitsUnsigned` are the conditions they test, and `and`,
`or`, `xor`, `complement`, `shiftLeftBy`, `shiftRightBy`, `maskTo` and
`toSigned` by a constant are exact, as `Bitwise`'s are, reading a negative
value as two's complement of unbounded width: `BigInt.shiftRightBy 64 a`
of a `U128` is below 2^64, and
`BigInt.shiftLeftBy 64 (BigInt.shiftRightBy 64 a) + BigInt.maskTo 64 a == a`.

A predicate may call the same functions, each read as in code:
`(x : BigInt where BigInt.fitsUnsigned 64 x)`, and
`r == BigInt.add (BigInt.shiftLeftBy 32 hi) lo` for a join. `abs`, `min`
and `max` choose between two values, and the comparison holding one is
read as each choice under the condition it is made: `BigInt.abs x < 10` is
`(0 <= x && x < 10) || (x < 0 && -x < 10)`. Its divisions, which give a
`Maybe`, and its counts, `bitLength` and `popCount`, are refused in a
predicate; two values' bits are calls. In code, a division's `Maybe` is a
`Just` exactly where the divisor is not 0, and `modBy`'s, `divBy`'s and
`remainderBy`'s payload is known as code's own `modBy` is, so
`Maybe.withDefault 0 (BigInt.modBy 10 n)` is a digit.

### `^` between literals

A predicate's `^` between two literals is the number it makes, so
`a < 2 ^ 128` is `a < 340282366920938463463374607431768211456`, and every
report says it as written. It binds tighter than `*` and to the right, as
in code: `2 * 2 ^ 3` is 16 and `2 ^ 2 ^ 3` is 256; a negative base goes in
parentheses, `(-2) ^ 3`. A base that is not a literal, `b ^ 2`, an exponent
below zero, and one past 4096 are each refused, `EXPONENT IN A
REFINEMENT`. The number is held to its type's range as a literal in digits
is, so `r < 2 ^ 40` at `Int` is `NUMBER OUT OF RANGE`.

### `2 ^ k`, `k` a value

An exponent a value names is an `Int` at every integer type, as a width
is, and `2 ^ k` is what code's `2 ^ BigInt.fromInt k` is: at least 1, in
order with another at the same base, twice `2 ^ (k - 1)`, and within
`2 ^ 64` exactly when `k <= 64`. A width can be an argument:

```geng
masked :
    (k : Int where 1 <= k && k <= 1024)
    -> BigInt
    -> (r : BigInt where 0 <= r && r < 2 ^ k)
masked k a =
    BigInt.maskTo k a
```

A `BigInt`'s `maskTo`, `shiftLeftBy`, `shiftRightBy`, `fitsUnsigned` and
`fitsSigned` by a count a value names are read through it, each where the
count is at least 0 (1 for a mask or a fit); `shiftRightBy k a` is 0 for
`0 <= a < 2 ^ k` and at most `a`, as a quotient by a value is. The base is
a literal of at least 2. At a fixed width `2 ^ k` is code's, which wraps
past the type: say how large `k` is, `k <= 30` at `Int`. Code's own `2 ^ k`
at a fixed width owes it, as a `+` owes its range: where a goal reaches
it, `k` must be at most the largest exponent the type holds, 30 for `2` at
`Int`, 9 for `10`, or it is `ARITHMETIC MAY WRAP`.

### Bit operations

`Bitwise`'s functions at `Int`, with a constant mask or count, are read
exactly, as sums of remainders: `Bitwise.and 255 x` is `modBy 256 x`,
negative `x` too, so it is a byte whatever `x` is;
`Bitwise.shiftRightBy 3 key * 8 + Bitwise.and 7 key == key`;
`Bitwise.or 0x80 (Bitwise.and 0x3F c)` is a UTF-8 continuation byte;
`Bitwise.and 1023 hash` indexes a table of 1,024. `or` and `xor` are exact
for any value. `shiftLeftBy` wraps, as it is defined to, and owes nothing,
so `shiftLeftBy 24 b` is accepted; a refinement that wanted it not to wrap
is refuted at the byte that does, `b = 128`, with the shift shown as the
arithmetic it is read as.

Two values, `Bitwise.and a b`, are read bit by bit: a question the Omega
test does not settle goes to a SAT solver written in Geng, so
`Bitwise.and a b == Bitwise.and b a` is proved, and so is a flag set's
`Bitwise.and flags (Bitwise.complement allowed) == 0` kept by an `or` of
allowed bits.

`Bitwise.popCount` of a constant is its answer, and of a value at `Int` a
value from 0 to 32, the same for the same operand: `Bitwise.popCount x`
indexes a table of 33 slots, and not one of 32. A predicate may name it of
one operand, `Bitwise.popCount flags <= 1` for at most one flag set, read
bit by bit as `Bitwise` between values is.

### Products

`rows * cols` may be written in a refinement and in code, and the checker
reads it as a value of its own, with three things it knows of every
product: two values at least 0 multiply to one at least 0; a row's cells
end before the next row's begin, `y < rows` giving
`y * cols + cols <= rows * cols`; and two products of equal values are
equal, in either order, so that a record a helper gives back with the same
`rows` and `cols` keeps its cells' length `rows * cols`. A product of sums
is multiplied out, `(n - 1) * (n + 2)` being `n * n + n - 2`, in a
predicate and of the sums code computed; and a product one of whose values
is known to be one number is that number times the other, `n * m` being
`3 * m` after `n == 3`. A product of three or four values is one value
however it is grouped, `(n * m) * n` being `n * (n * m)`, and is multiplied
out too, so that `4 * sumCubes n == n * n * (n + 1) * (n + 1)` can be
proved by induction. A product of two is what a grid kept in one flat array
needs:

```geng
cell :
    (rows : Int where 0 < rows)
    -> (cols : Int where 0 < cols)
    -> (a : Array Int where Array.length a == rows * cols)
    -> (y : Int where 0 <= y && y < rows)
    -> (x : Int where 0 <= x && x < cols)
    -> Int
cell rows cols a y x =
    Array.getProven (y * cols + x) a
```

A product in code owes that it stays inside `Int`, like a sum. The layout
settles it here, since `y * cols + x` is below a length. Otherwise the
checker looks for bounds that keep it inside: one value at most 2^j and the
other at most 2^k, with j + k at most 30, as when both are at most 32,768
or one is at most 4,096 and the other 100,000. When the bounds let both
values pass 46,340, it says the product may wrap, with those values. In
between, as with sides up to 50,000 and 40,000, it cannot decide, and says
so: a tighter bound on one side, or a test, settles it. More than two
values (`a * b * c`) is refused in a refinement and not checked in code.

### Records, helpers and equal calls

`==` on records compares field by field, as the compiler's own `==` does:
`{ fg = if selected then a else fg, bold = selected } == { fg = if
selected then b else fg, bold = selected }` is known true when `selected`
is not. A field of another type is compared as that type is; two strings
are equal when they are the same value.

A small helper of the same module is walked at each call, as a `let`'s
function is, when walking it can add no goal at the call: no refinement in
its signature, no call of another function of its module, nothing it owes,
no parameter whose type carries an invariant, and no `Int` arithmetic.
`view expanded summary d1 == view expanded summary d2` is then known true
when `expanded` is not. Any other function is a value the checker does not
see inside.

Equal calls give equal results. A call of a function the checker does not
see inside, one whose result carries no refinement, is still known to give
the same answer to the same question: `mix k == mix k` is proved, and so is
`modBy 64 (mix a) == modBy 64 (mix b)` when `b == a` is known. Geng's
functions are pure, which is what makes it so.

### What a sequence holds

A `Bytes`, or an `Array` of integers, may be compared with another in a
refinement, element by element: `r == xs` says `r` has `xs`'s length and,
at each index, its element. Either side may be what `core` makes of one,
`Array.pushLast x xs`, `Array.append a b`, `Array.slice lo hi xs`,
`Bytes.slice lo hi b` or `Bytes.fromUInt8s us`, or two `Bytes` joined as
code joins them, `Bytes.flatten [ a, b ]`, an array of two written in
place, since `core` has no `Bytes.append`; and an element is
`Array.getProven i xs` or `Bytes.getProven i b`, an integer:

```geng
pushed :
    (x : Int)
    -> (xs : Array Int)
    -> (r : Array Int where r == Array.pushLast x xs)
pushed x xs =
    Array.pushLast x xs


lastOf :
    (x : Int)
    -> (xs : Array Int)
    -> (r : Array Int where Array.getProven (Array.length xs) r == x)
lastOf x xs =
    Array.pushLast x xs
```

The checker knows what `pushLast`, `append`, a slice and `fromUInt8s` hold
where code calls them, and where a predicate names them. It proves an
equality at one index nothing else constrains, so that it holds at every
index, and reads each sequence at the few indices a question reaches. A
known `b == a` carries to what is made of each alike: `Array.pushLast x a`
is then `Array.pushLast x b`. A slice holds its part only in range,
`0 <= lo <= hi <= length`, since `core` clamps one past the ends.

A question that needs more reads than a few, as `Array.append a b` against
`Array.append b a`, is not decided, and the checker says so rather than
guess. A sequence is not a number: `xs < ys` and `xs + 1` are refused
(`SEQUENCE IN ARITHMETIC`).

### What the checker can see

The checker reads what it can see, and each `+` once. `min`, `max` and
`clamp` on `Int` are understood, and so is a value chosen by an `if`:
`let mid = if width < len - lo then lo + width else len` is known to be one
of the two, and a record or an array chosen by one, field by field. A
`when` is read the same way up to 32 branches: `x = when c is Red -> 1;
Green -> 2; Blue -> 3` is known to be 1 when `c` is `Red`, and so on. Past
32, as in a lookup table, an `Int` or an array's length and elements are
known to be one of the branches', but not which branch gives which, and a
record or a custom type chosen by one is not known. A `Bool` is followed too:
`if wrap && x < cols - 1` knows `x < cols - 1` inside, whatever `wrap` is.
`f <| x` and `x |> f` are the call `f x`.

What a call's result refinement says holds where the call was made: after
`if b then below n else need n`, nothing `below` promised is known in the
`else` branch, but after the `if` it is, under `b`, and so is what a call
inside a call promised, `set` of a `set`. A function that names a field of
an argument's field, `(y : Int where 0 - t.screen.hist <= y)`, is given
what `Screen`'s invariant says of `t.screen` at each call, though the
caller never read it.

The same sum written twice is two values, and the second knows nothing of
the tests on the first, so test a sum once and use the name:

```geng
-- refused: the second `len + index` is not known to be the first
if len + index < 0 then 0 else len + index

-- proved
let
    fromEnd =
        len + index
in
if fromEnd < 0 then 0 else fromEnd
```

### Patterns are facts

An array pattern says the array's length, in its alternative and, by its
not having matched, in the ones after; a constructor says which one the
value is, and a value matched twice gives the same payload both times, so
the second match's other alternatives are never taken and owe nothing. A
constructor written in place, or chosen by an `if`, is matched as written.
A record pattern inside a constructor says what it does of the payload:

```geng
second : Array Int -> Int
second xs =
    when xs is
        [] ->
            0

        [ x ] ->
            x

        _ ->
            -- proved: xs is neither empty nor one long
            Array.getProven 1 xs


rest : Array Int -> Int
rest a =
    when Array.popFirst a is
        Nothing ->
            0

        Just { first, rest = [] } ->
            first

        Just { rest = more } ->
            -- proved: more is not the empty array the last pattern matched
            Array.getProven 0 more
```

An error says which constructor it knows a value to be, `m is Just`. A
predicate says when a function answers `Just` with `Maybe.isJust` (above),
and what is inside it by refining the payload: a helper that answers
`Maybe (i : Int where 0 <= i && i < Array.length a)` keeps what it tested
for its caller, known where a match finds `Just`.

### A recursion that relies on its own promise

A call's result refinement is taken as true where the call is, and that is
only so of a call that answers. Two functions that call each other forever
could promise anything, and a promise about an argument, `(r : {} where
0 <= n)`, would hold after the call whether or not the call answered. So
where a call relies on the result refinement of a function in a recursion
with it, top-level or inside a `let`, the checker asks that the recursion
ends, and refuses the call otherwise (`RECURSION MAY NOT END`).

It ends when something goes down at each call on every way round, and
nothing goes down forever:

- an `Int` that the path to the call holds at least 0, as `n` in
  `if n <= 0 then 0 else down (n - 1)`;
- the difference of two `Int` parameters, as `n - i` in a loop counting `i`
  up to `n`, or an array's length less one, `Array.length items - at`; a
  `let` function's loop may count up to a value it reads from outside it,
  which is the same at every call;
- an array's length, as in `drop (Array.dropFirst 1 a)`;
- a part of the value matched, as `left` in `Node { left, right } -> size left`.

A recursion whose functions refine no result owes nothing, and neither does
a call out of the recursion. A call written inside a lambda, or inside a
`let` function used as a value, may run after the function it is written in
has answered, so nothing is known to go down there; nor at a function of the
recursion handed somewhere as a value. A bound written as a number,
`if i < 1000 then up (i + 1)`, is not yet one: give the loop the bound as a
parameter.

## `core`'s refined functions

`core` has two reads with a refined index and no test of it:

```geng
Array.getProven :
    (i : Int where 0 <= i && i < Array.length array)
    -> (array : Array a)
    -> a


Bytes.getProven :
    (index : Int where 0 <= index && index < Bytes.length bytes)
    -> (bytes : Bytes)
    -> UInt8
```

Use them where a test you write anyway keeps the index in range, as a loop
from 0 while `i < Array.length a` does. Elsewhere, `Array.get` and
`Bytes.get` answer `Nothing` outside the array. `Array.getProven` does not
count a negative index from the end, as `Array.get` does.

`Bytes.toHexStringProven` is `toHexString` for bytes the checker knows are
at most 715,827,882 long, so that its `String` is within the largest
`Int`:

```geng
hexOf : Bytes -> String
hexOf bytes =
    if Bytes.length bytes <= 715827882 then
        Bytes.toHexStringProven { padding = False } bytes

    else
        "too long"
```

Without the test, the call is refused when the program is built. The plain
`toHexString`, like `Bytes.flatten` and `Bytes.Encode.encode`, ends the
program with a message naming the limit past 2^31 − 1 bytes, as running
out of memory would, and each has a `Checked` form that answers `Nothing`
instead.

Other functions in `Array` say what they answer, so a read after them is
proved from that:

- `map`, `indexedMap`, `reverse` and `set` answer an array of the same
  length;
- `pushFirst` and `pushLast` answer one more;
- `prepend` and `append` answer the sum of the two lengths;
- `indexedMap`, `indexedFoldl` and `indexedFoldr` give their function an
  index inside the array;
- `repeat n x` answers `n` elements, or none when `n` is below 1.

Elsewhere in `core`:

- `String.split` with a separator that is not empty answers at least one
  piece, so the first and last of `String.split " " line` are there. A
  string literal's length is known, so `" "` is not empty to the checker;
  an empty separator answers a piece per character, and none for `""`.
- `Char.fromCode` answers a `Just` exactly for a code in `0` to `0xD7FF`
  or `0xE000` to `0x10FFFF`, so `Char.fromCode (0x61 + n)` for `n` from 0
  to 25 is a character.
- `Set.set x s` answers a set `x` is a member of, one larger unless `x`
  was a member already, and `Set.remove x s` one without `x`, one smaller
  unless `x` was not a member. `Dict.set` and `Dict.remove` say the same of
  a key. These four are `@trusted` (below): they hold of every `Ord` that
  is a total order, as `Set` and `Dict` need anyway, and a hand-written
  `compare` that is not one makes them false.
- A set with `x` in it has at least one member, and a dictionary with a
  key at least one entry, but only where you say so: `_ =
  Set.memberCounts x s` and `_ = Dict.memberCounts key d` are axioms,
  lemmas the standard library assumes (`@lemma @trusted`, below), and
  after one the checker knows `1 <= Set.count s` or `1 <= Dict.count d`.
- A set or a dictionary with a count of 0 has nothing in it, again where
  you say so: `_ = Set.emptyHasNoMember x s` asks `Set.count s == 0` and
  gives `not (Set.member x s)`, and `Dict.emptyHasNoMember key d` the same
  of a key. `Set.isEmpty s` answers whether `Set.count s == 0`, and
  `Dict.isEmpty d` whether `Dict.count d == 0`, so either branch of an `if`
  on one knows the count. These hold whatever `Ord` the members have.
- A `member` call in code, `Set.member x s`, answers what a refinement says
  of it: after `(s : Set String where Set.member x s)`, `if Set.member x s`
  takes its first branch.
- Two strings, arrays or dictionaries that are equal have one size, and
  two empty ones are equal: `sep == ""` is `String.count sep == 0` to the
  checker.

```geng
-- proved: `Set.set` makes `user` a reader
share :
    (user : String)
    -> Set String
    -> (r : Set String where Set.member user r)
share user readers =
    Set.set user readers
```

```geng
-- proved: `reverse` keeps the length, and `indexedMap` gives `i` inside `a`
mirrored : Array Int -> Array Int
mirrored a =
    let
        back =
            Array.reverse a
    in
    Array.indexedMap (\i x -> x * 100 + Array.getProven i back) a
```

`Array.Builder.get` answers a `Just` exactly when an index of 0 or more is
inside the builder (`index < 0 || Maybe.isJust r == (index <
Array.Builder.length builder)`), as `Array.get` does for an array; a
negative index counts from the end, and nothing is promised of it.

`Maybe.map` answers a `Just` exactly when it is given one
(`Maybe.isJust r == Maybe.isJust maybe`), so what a read says of its index
carries through a field taken from what it read:

```geng
-- the default is never used: `i` is inside `cells`, so the `get` is a
-- `Just`, and so is the `map` of it
valueAt :
    (i : Int where 0 <= i && i < Array.length cells)
    -> (cells : Array { value : Int })
    -> Int
valueAt i cells =
    Maybe.withDefault 0 (Maybe.map .value (Array.get i cells))
```

### Passing refined functions around

A refinement that tells the caller something asks nothing of it. A program
that calls `Array.map` and `Array.pushLast` and has no refinement of its
own builds exactly as if they were not refined, and
`Array.foldl Array.pushLast` or `Array.map (Array.pushLast 0)` can be
passed around like any other function. A function that asks something of
its arguments, as `getProven` does, cannot be used that way: the checker
could not see its calls. Pass a lambda that calls it, so that the call is
seen with what the lambda is told:
`Array.indexedMap (\i _ -> Array.getProven i b) a`, when `b` is as long as
`a`.

Where `core` hands the callback elements, as `Array.map`, `keepIf`, `any`,
`indexedMap`, `Maybe.map` and `Set`'s and `Dict`'s functions do, such a
function may be passed by its name, or with some of its arguments given:
the checker reads `Array.map needs sizes` as
`Array.map (\n -> needs n) sizes` and `Array.map (scaled 2) sizes` as
`Array.map (\n -> scaled 2 n) sizes`, so each call is seen knowing the
element. Handed to a function of your own, or stored, it is still a value
whose calls are not seen.

A function passed for a refined callback is checked as if it were the
lambda that calls it. A function `small : (i : Int where 0 <= i && i < 3)
-> Int` passed for a callback that is promised only `0 <= i && i < 4` is
refused, with `i = 3`. A function that asks nothing is accepted as it is.

## Errors

Each refused goal is an error of its own, all of them in one report:

1. what is required, as its author wrote it;
2. the call, or the arithmetic, with a caret under it;
3. the requirement as it reads there, with the call's values for its
   names, when that reads differently;
4. what the checker knew there, each fact with where it came from;
5. values that break it, and for arithmetic the value they reach; a
   measure's value past `Int`'s range is said to be one, since in a
   refinement it is an integer;
6. what to write instead, but only when the rewrite is one the checker can
   prove means the same and cannot wrap.

A test that wraps:

```
-- ARITHMETIC MAY WRAP ------------------------------------------- src/Main.geng

I cannot show that `offset + n` stays inside `Int` here:

34|     if Array.length a < add offset n || n <= 0 then
                            ^^^^^^^^^^^^

What I know here:

    0 <= offset && offset <= Array.length a    from the refinement on `offset`

With `Array.length a = 1`, `n = 2147483647` and `offset = 1`, `offset + n` is
2147483648, past the largest `Int`, 2147483647.

`Array.length a - offset < n` tests the same thing and cannot wrap.
```

A loop whose step can wrap, so that nothing is known of its index from
below:

```
-- CANNOT SHOW A REFINEMENT -------------------------------------- src/Main.geng

`getProven` requires this of its argument `i`:

    0 <= i && i < Array.length a

and I cannot show it here:

160|                 getProven i a + getProven (i + 1) a + go (i + 2)
                     ^^^^^^^^^

What I know here:

    i < Array.length a    from the test on line 159

With `Array.length a = 0` and `i = -1`, it is False.

`0 <= i` is not inferred for the loop `go`, since `i + 2` can wrap past the end
of `Int`.
```

When the facts need more cases than the checker tries for one goal, it
says that rather than guessing:

```
-- CANNOT DECIDE A REFINEMENT ------------------------------------ src/Main.geng

`getProven` requires this of its argument `i`:

    0 <= i && i < Array.length a

and I could not decide whether it holds here:

26|         getProven i a
            ^^^^^^^^^
...

I cannot decide it: the facts here need more cases than I try for one question
(2048 tests). A test of the values it is about just before it, or a function of
its own with the fact as a refinement, can settle it. Failing those,
`@proofBudget` above the definition gives each of its questions more tests, up
to 65536.
```

The other limits say which they are, after "I cannot decide it:" too. Finding
whole numbers that fit the facts can need more cases than the checker
tries for one bound (4096), or more work than it does for one question: a
mask of bits shifted and masked again can be that. The bits of the values
can take more work than it does for one question. Each says what can
settle it, as above.

A definition that does not name every argument its refinements are on, a
partial application such as `addOne = plus 1`, is not checked, and the
error says so with the names to write:

```
-- REFINEMENT NOT CHECKED ---------------------------------------- src/Main.geng

I cannot check the refinements of `addOne` here:

22| addOne =
    ^^^^^^

The reason: its definition does not name every argument a refinement is on; name
them where it is defined, as in `addOne x = …`.
```

A lambda that names them, `inc = \x -> x + 1`, is checked as `inc x = x +
1` is.

### Asking without requiring: `@candidate`

`@candidate` before an annotated value turns its refinements into
questions: each is checked and reported, and one the checker cannot show
refuses nothing. The report's line ends `(a candidate)`, and the JSON goal
has `"candidate": true`.

```geng
@candidate
halfFull : Ring -> (same : Ring where same.size <= 4)
halfFull r =
    r
```

A candidate must refine something, may not be exposed, and nothing may
name it, so it never runs and no caller relies on what it could not show.

### Assumed without proof: `@trusted`

`@trusted` before an annotated value of a standard package has the checker
assume what its annotation promises of its result, without showing it:
every caller relies on the promise, as on any signature's, and the report's
line for it says `not checked: it is declared @trusted`, which refuses
nothing.

```geng
@trusted
indexOfLargest :
    (xs : Array Int where 1 <= Array.length xs)
    -> (r : Int where 0 <= r && r < Array.length xs)
```

Only the promise is trusted. What the arguments must be is still asked of
each caller, and everything the body asks of what it calls is still
checked. A trusted function is trusted to answer, too, so its recursion is
not followed. A false promise is a hole in every program that relies on
it, so a trusted value must refine something, and only the standard
library may write one.

### More tests for one definition: `@proofBudget`

Each question the checker asks of a definition takes at most 2,048 Omega
tests, one run of the solver each, and one that needs more is undecided.
Facts that split into cases, each `if` or `when` a value went through,
double the tests a question can need, so eight values each made by an `if`
can be past it. `@proofBudget(n)` before an annotated value gives each of
its questions `n` tests instead, from 1 to 65536; before `@candidate` or
`@lemma`, the candidate's or the lemma's:

```geng
@proofBudget(4096)
clampedSum : Int -> Int -> Int -> Int -> Int -> Int -> Int -> Int -> (r : Int where r >= 0)
```

Try the other ways first: a test of the values just before the question,
or a function of its own whose refinement is the fact, makes the question
smaller, where a budget only lets it take longer. `GENG_REFINE_PROFILE`
says what each definition's questions took. A budget covers the whole
definition, its loops' invariants and the functions in its `let` with it.

### The report as JSON, for tools

`GENG_REFINE_JSON=<file>` has `geng make` write every goal it checked,
proved or not, as one JSON document, `{ "version": 1, "goals": [ … ] }`,
for an editor's diagnostics, a CI annotation, or a code generator that
shows an error in its own input's terms. Each goal has its module,
definition, source file and span; what it is about (`about.kind`, with
that kind's fields); the predicate as written and as this place
instantiates it; the facts known there, each with where it came from; the
verdict (`proved`, `refuted`, `undecided`, `not-checked` or `inferred`)
with a refutation's values in order, or the reason; and whether it refuses
the build. `Geng.Refine.Report`'s documentation is the schema. A field is
added with the version unchanged; one removed or changed in meaning raises
it.

### Many errors, or a slow check

When adding refinements to a program brings many errors at once, set
`GENG_REFINE_SUMMARY` to a file name for them grouped by what was asked (a
callee's argument, a type's invariant, a sum that may wrap), the largest
group first, each with its places: ninety errors are often five causes.

When the check is slow, `GENG_REFINE_PROFILE` names a file for its work by
definition, the questions each put to the solver and the Omega tests they
took, most first, and the costliest questions. A test is one run of the
solver; a question may take 2,048 before it is undecided, or what its
definition's `@proofBudget` gives. These are counts, not seconds, so two
builds compare exactly.

When an error says "I know nothing here that bears on it" where you
expected a fact, `GENG_REFINE_EXPLAIN=1` has each error name the values in
its goal nothing given to the solver mentions, and say where a fact about
each was let go of: learned in a branch of an `if` and dropped when its
branches merged, or a record's invariant not assumed because it came from
a module that cannot see it.

## In a package

A refinement on an exposed function is part of its type, so changing one is
a semver change. `geng package diff`, `bump` and `validate` work out its
magnitude by asking which refinement implies which:

| change                                                   | magnitude |
|----------------------------------------------------------|-----------|
| an argument asks for the same thing, written another way | PATCH     |
| an argument asks for less: every old call still proves it | MINOR    |
| an argument asks for more, or a refinement is added to one | MAJOR   |
| a result promises the same thing, written another way    | PATCH     |
| a result promises more, or a refinement is added to one  | MINOR     |
| a result promises less, or its refinement is removed     | MAJOR     |
| the checker cannot decide which implies which            | MAJOR     |

A callback's argument counts as a result, since the function gives it to
your callback, and a callback's result as an argument, since the function
asks it of your callback. Each comparison knows that a call meets the
version's requirements on its arguments, so a predicate moved from one
argument to another is a PATCH. A callback's result is compared knowing
what both versions promise the callback's arguments, so a requirement on it
rewritten to say the same thing for every argument it can be given is a
PATCH too.

`getProven`'s `0 <= i && i < len` rewritten as `0 <= i && i <= len - 1` is
a PATCH. Keeping back the last four bytes, `i < len - 4`, is MAJOR. A
published refinement that names only arguments, literals and `core`'s
measures can always be compared. One that calls the package's own measure
is compared by its text: unchanged is no change, and changed is MAJOR,
"the checker cannot read it". A measure whose body changes changes what
every refinement naming it means, and the comparison does not see that.
The package documentation prints each refinement as it was written, and so
does the diff:

```
$ geng package diff 1.0.0
This is a MAJOR change.

---- Refined - MAJOR ----

    Changed:
      - getProven :
            (i : Basics.Int where 0 <= i && i < Array.length array)
            -> (array : Array.Array Basics.Int)
            -> Basics.Int
      + getProven :
            (i : Basics.Int where 0 <= i && i < Array.length array - 4)
            -> (array : Array.Array Basics.Int)
            -> Basics.Int
        `i`'s requirement asks more of a caller than it did: `i = 0,
        Array.length array = 1` met the old one and does not meet the new one.
```

### A package's own goals

A package is held to its refinements as a program is. `geng make` with no
module named, the build you run in a package, proves every goal its
modules owe, and refuses the package with the errors above when one is not
proved. `geng package validate` does the same before it compares versions,
a first release included, so a package whose goals are not proved cannot
be validated for publishing. `geng generate docs` does not check; it only
writes documentation.

An application checks every package it uses on every build, whether or not
it imports it, rather than trusting that the package was validated: nothing
makes a tag pass `validate` before it is published, a package's goals can
lean on its own dependencies' refinements, which differ between the
versions an application resolves, and a newer checker can decide what an
older one did not. So an application can be refused for a goal in a
package it uses. That error says so, and whose it is:

```
-- CANNOT SHOW A REFINEMENT --------------------------- ../repo/src/Refined.geng

`getProven` requires this of its argument `i`:

    0 <= i && i < Array.length array

and I cannot show it here:

12|     Array.getProven 2 arr
        ^^^^^^^^^^^^^^^^^

Here, with this call's values for its names, that is:

    3 <= Array.length arr

What I know here:

    0 < Array.length arr    from the refinement on `arr`

With `Array.length arr = 1`, it is False.

This is in example.com/refined 1.0.0, a dependency, and this project cannot fix
it. Its author can, or another version of example.com/refined may prove it.
```

## What it costs

A program with no refinement in it, or in any package it uses, is built
exactly as if refinements did not exist, and so is one that calls only
`core` functions whose refinements tell it something, such as `Array.map`.
One that has them, or calls `getProven`, is checked partway through its
build, the compiler waiting for the check: a warm build of a small program
calling `Array.getProven` took 0.30 to 0.33 seconds, against 0.26 to 0.29
for one calling `Array.map`. A small application with a refined package in
its manifest, imported or not, took 0.30 to 0.33 seconds to build warm,
against 0.26 to 0.29 with none.

`core` checks its own reads this way: each primitive that indexes an
`Array`, a `Bytes` or an array being built carries its precondition as a
refinement, and every call `core` makes of one is proved. That is checked
with the compiler, not in your build, since `core` comes with the
compiler.

Not available: a refinement on an expression's annotation, an alias with a
value as a parameter, and a cap on lengths, which would let two of them be
added without a check.
