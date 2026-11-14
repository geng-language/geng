# Beyond the first refinements: what stronger predicates would reach

*The ownership mark is written `taken` here; it was `moved` until 2026-11-07
(Dnene18, `open-items.md`), and commit messages before then use that word.*

A survey, 2026-11-06. Gilbert asked whether research has a stronger predicate
language than the refinements Geng built (`m4-refine.md`, `docs/user/refinements.md`),
useful at compile time, and asked for a survey of what it would reach in
Geng's own code before anything is designed. Nothing here is decided. Section
numbers are `RX`.

## RX1 · The answer

**Today's checker reaches 75 of the 563 impossible branches and stated
properties this survey found, 13%. The next rung, a package's own measures and
refinements that reach into records, type arguments and `when`, reaches 182
more and brings it to 46%. Sets and element predicates add 82 (60%). Reflecting
a program's own functions into the logic, with proofs the author writes,
reaches 140 more (85%), and is where most of a compiler's facts are. Full
dependent types reach nothing T4 does not, though they would make some of T4's
proofs free. 50 are better answered by an ordinary type, and 34 by nothing.**

So the order the literature suggests is also the order the code asks for:
Liquid Haskell's measures first, then abstract refinements, then refinement
reflection as an opt-in proof layer. Three things the ladder does not describe
turned out to matter as much as any rung: arithmetic that is not linear
(puritty's whole screen is `row * stride + x`), resources that must be used
(linear, not affine), and facts established by another program (the compiler's
front end) that the Geng side trusts without checking (RX5).

The survey also found three defects in Geng's own code, each run by hand
(RX6): `Array.range 0 2147483647` answers `[]`, a `Bytes.Builder` with a forged
count answers bytes never written, and puritty's EUC-KR decoder, given a forged
state, answers a Hangul syllable where U+FFFD belongs.

## RX2 · Method

`bench/refine/beyond/BRIEF.md` is the brief, and `bench/refine/beyond/tally.py`
counts the four TSVs beside it. The ladder, each rung including those below:

| rung | adds | research |
|---|---|---|
| T0 | what is built: linear `Int` arithmetic with wrap obligations, `core`'s measures, refinements on arguments, results and aliases, inferred two-value loop invariants | Liquid Types (Rondon, Kawaguchi, Jhala, PLDI 2008) |
| T1 | a package's own measures, a constructor as a fact; refinements on record fields and inside type arguments (`Maybe`, `Task`, an array's elements' `Int`s); `when` followed; `//` and `modBy` and bitwise operations by a constant | Liquid Haskell's measures |
| T2 | sets and maps: a key is in a `Dict`, two dicts have the same keys | SMT set theory |
| T3 | a predicate over every element, naming other values: every row has length `n + 1`, an array is sorted, `foldl` keeps a fact | abstract refinements (Vazou, Rondon, Jhala, ESOP 2013) |
| T4 | a program's own function in the logic, with a proof written as code or found by unfolding: well-scoped Core, `decode (encode x) == x` | refinement reflection (Vazou et al., POPL 2018); Stainless |
| T5 | indexed types, full dependent types | Idris 2, Agda, Lean, F\* |
| type | an ordinary type answers it: a non-empty record, a custom type that makes the state unbuildable | |
| none | real, or no rung reaches it | |

Each site was also marked *inferable* (could invariant inference, as Liquid
Haskell's or Horn-clause solving, find a refinement the rung needs written) and
*ownership* (would an affine fact help).

Four parts, read by agents, every `reachable` claim then checked by hand:

| part | what | rows |
|---|---|---|
| census re-judged | §RF7's rows that T0 does not remove, from `core`, the packages, the libraries and the formatter | 157 |
| census re-judged | the same from the compiler and the two backends | 125 |
| puritty | a new census of `vt/`, `app/` and `packages/` (about 29,000 lines), plus the invariants its code relies on | 214 |
| properties | what `core` and `os` state or rely on beyond a `Maybe`: invariants, laws, postconditions, termination, protocol order | 120 |

## RX3 · The counts

Of the 616 rows, 53 are real branches handled as they should be; the 563
others are at stake.

| | rows | T0 | T1 | T2 | T3 | T4 | type | none |
|---|---|---|---|---|---|---|---|---|
| census, `core` to the formatter | 157 | 17 | 58 | 6 | 14 | 31 | 26 | 5 |
| census, compiler and backends | 125 | 2 | 22 | 4 | 14 | 57 | 17 | 9 |
| puritty | 214 | 34 | 62 | 0 | 28 | 32 | 4 | 54 |
| properties, `core` and `os` | 120 | 22 | 40 | 4 | 12 | 20 | 3 | 19 |
| **at stake, all four** | **563** | **75** | **182** | **14** | **68** | **140** | **50** | **34** |

By class, among the rows at stake:

| class | rows | T0 | T1 | T2 | T3 | T4 | type | none |
|---|---|---|---|---|---|---|---|---|
| size | 189 | 52 | 88 | | 18 | 25 | 5 | 1 |
| membership | 44 | | | 10 | 9 | 24 | | 1 |
| pairing | 14 | | 4 | | 6 | 4 | | |
| structural | 145 | | 25 | | 11 | 59 | 39 | 11 |
| property | 171 | 23 | 65 | 4 | 24 | 28 | 6 | 21 |

T5 has no row: the compiler's agent found every Core fact (kinding, scope,
arity, a node's type) statable as a T4 predicate, though scope and typing
would need a weakening or preservation lemma at every binder, which a Core
indexed by its scope or type would give for free. No rung of the ladder made a
row T5 rather than T4.

**Invariants.** 126 rows need a refinement written on a loop or a recursive
function; inference would find 69 of them and not 57. **Ownership** helps 20
rows, 17 of them `os` protocols and `core`'s transients, which are already
`taken`; it discharges no bound.

## RX4 · Each rung, what it reaches and what it costs

**T1 is the step.** 182 rows, a third of what is at stake, and it stays inside
what our own solver decides: linear arithmetic with uninterpreted functions,
which adds congruence closure beside the Omega test (§RF9). What it reaches:

- the cursor invariant puritty keeps by hand at five `min (cols - 1)` sites
  (`Term.geng:264`), its key stack's `modBy 8`, its style cache's `Bitwise.and`;
- `Dict`'s red-black balance through its own `blackHeight` and `isRed`
  measures (`Dict.geng:111`, `:527`);
- a `Builder`'s length, which `core`'s own refinements use but user code may
  not name; exposing it moves many puritty rows down to T0;
- a refinement inside a `Task` (`Git.fetchVersions` answers a non-empty
  array) and inside `Maybe` (`Toml/Edit.geng:438`);
- a constructor known in each `when` branch;
- the prims' own contracts: `UInt8.toInt` in 0..255, `remInt`'s sign. Many T0
  rows are T0 only once a prim carries its contract as a result refinement.

What it costs: measures are a function per type the checker must know is total
and cheap, the grammar grows by user names (D808 forbids them today), and
refinements inside type arguments need variance, which §RF11's published
interfaces then carry.

**T2, sets, is small here.** 14 rows. Membership is 44 rows, but most need more
than "a key is in a dict": a key is in a dict *because* a walk over another
structure put it there (T4), or every key's value names its key (T3). Set
reasoning on its own would not be worth its solver cost.

**T3, element predicates, is 68 rows** and the natural next step after T1:
puritty's style and cluster ids below their tables' lengths, every page the
screen's width (`vt-core.md` V20), the diff's table rows of length `n + 1`, the
sorted Unicode tables a generator script checks today. Abstract refinements
are decidable for the same solver as T1. Several rows are T3 only because the
code is a fold where an indexed loop would be T0 or T1.

**T4, reflection, is 140 rows, and the compiler's.** 57 of the compiler's and
backends' 125: Core's kinding, scope, primitive arity, two walks agreeing.
Elsewhere it is functional correctness: `decode (encode x) == x` for JSON and
puritty's UTF-8 pages, `Os.Path`'s names kept equal to its split bytes. The
cost is that the author writes proofs, and the checker's run time becomes the
proofs' run time. Liquid Haskell's PLE keeps most proofs short; Stainless shows
a pure functional language can do it with unfolding alone for many.

**type is 50 rows**, chiefly the compiler's and the formatter's: a non-empty
array as a record, a `findFirst` then a second `when` that a `findMap` removes,
an IR whose patterns cannot nest after the case pass. puritty keeps its parser
state, key actions and mouse formats as `Int`s for speed (§VC7); a custom type
is the fix there only if a record update stops costing per field.

## RX5 · What the ladder does not describe

From the four reports, kept where at least two found it or one found it
decisive:

1. **Arithmetic that is not linear.** puritty's screen is a ring of
   `size * stride` cells, and every read is `p * stride + x`; its view's
   frames are `rows * cols`; it divides and takes `modBy` by `cols`. `core`'s
   binary searches compute `mid * stride`. No rung's linear arithmetic proves
   these; 32 puritty rows were filed T4 because a lemma is the only way, and
   one `rowOffset` lemma would bring most of them down to T1. A rung for
   multiplication by a value known positive and bounded, or lemmas `core`
   ships about multiplication, would reach more of puritty than T2 and T3
   together.
2. **Resources that must be used.** A `Handle` must be closed, a `Child`
   waited on, a `Listener` stopped, and `bracket` releases exactly once.
   Geng's affine values may be dropped, which is the leak. Linear types, or a
   typestate on the handle, state it; refinements do not.
3. **Facts another program established.** The backends' T4 rows rest on what
   the Haskell front end proved about Core and Wire does not check again; the
   C backend's evidence comes back from a worker process as JSON. A predicate
   needs something on the Geng side that establishes it: a Core checker after
   Wire, which the self-hosted compiler would make a front end's own fact.
4. **Other integer widths and floats.** UInt32, UInt64 and their conversions
   to `Int`, Ryu's "finite and not zero", `Random.int`'s deliberate UInt32
   wrap. The ladder proves wraps absent; it does not reason about wrapping
   arithmetic or floats.
5. **Failures that are not a `Maybe`.** `core`'s `Array.Builder` `set`,
   `copyWithin` and `fill` do nothing out of range; puritty's `byteAt`
   answers -1, `u16At` -257. A count of `Maybe` sites misses them, and a
   refinement on the call is the only check.
6. **`Array.get`'s negative index counts from the end.** A bounds refinement
   must be two-sided, and a one-sided test reads the wrong element instead of
   failing: the puritty defect below, and §RF7.4's formatter defect, are
   this.
7. **Validate, then build.** Many compiler rows are a check walk followed by a
   build walk that trusts it, or two walks that must agree. One walk answering
   a `Result` removes them with no predicate.
8. **Termination.** 13 property rows; size-change termination or ranking
   functions over T0 and T1 facts would check all but four: `accountForBias`
   ends only with probability 1, `Bytes.Decode.loop` and `Parser.loop` may run
   forever by design, and `powIntegralLoop` halves through a class's method.
9. **Extern contracts.** About ten rows are facts about what a C or Erlang row
   answers (a listing sorted, `writeSome`'s bound). They can be trusted, not
   proved; the corpus's differential runs are their check.

## RX6 · What the survey found

Every row an agent marked reachable was checked; what holds:

| where | what | how found |
|---|---|---|
| `core` `Array.geng:145` `range` | **`Array.range 0 2147483647` answers `[]`.** `to - from + 1` wraps to −2³¹ and `initialize` answers empty; any span past 2³¹ − 1 is silently empty where it should crash as running out of memory does. T0's wrap check would refuse the sum | run: `geng-hs`, `geng-c`, `geng-beam` |
| `core` `Bytes/Builder.geng:43` | **`Bytes.Builder` is an exposed record alias**, so a caller can build one with any `count`. `toBytes { b \| count = -2 }` answers 14 bytes never written, since the slice counts back from the end. `Array.Builder` is opaque; this one should be too. *Opaque since `m4-refine.md` §RF42* | run: the same three |
| puritty `Vt/Charset.geng:99` | **`Decoder` is an exposed record alias.** `decode { lead = 0x41 }` reads index −12,160, which `Array.get` takes from the end of the 23,940-entry table, entry 11,780: a Hangul syllable where U+FFFD belongs. puritty only passes back the decoder `decode` answered. *Opaque since `m4-refine.md` §RF42* | read |
| `test` `Queue.geng:136`, `:153` | §RF7.4's latent `updateFront` case, still as it was: internal, and nothing calls it | read |

Overturned: an agent read `test`'s "This should never happen!" in
`Format.geng:161` as reached by `equalArrays [0/0] [0/0]`, since NaN is not
equal to itself. Geng's `==` on `Float` is total: `0/0 == 0/0` is `True` on all
three targets, so the branch is not reached that way.

Two census findings are gone since §RF7: `Bytes`' flatten wrap (D863) and
`Fuzz.frequency`'s weight sum, now `Float` weights. The compiler's
non-UTF-8 manifest wipe now refuses the bytes.

## RX7 · What it suggests

For Gilbert to decide; nothing is taken.

1. **T1 first**: a package's own measures, refinements on record fields and
   inside type arguments, `when` followed, division by constants, the prims'
   contracts. A third of what is at stake, the same solver plus congruence
   closure, and the grammar change D808 deferred.
2. **A multiplication rung, or `core` lemmas for it**, measured against
   puritty, whose screen it is.
3. **T3, abstract refinements**, for the element facts, and inference for the
   57 invariants that need writing today.
4. **T4 as an opt-in proof layer**, once a Core checker on the Geng side makes
   the compiler's facts the Geng side's own.
5. **Linear resources** as their own item, beside affine values, not as a
   refinement.
6. **The three defects** fixed apart from any of this: `range` crashing past
   2³¹ − 1 elements as an out-of-memory does, `Bytes.Builder` opaque, and
   puritty's `Decoder` opaque. *All three done: `m4-refine.md` §RF41
   (Dnene5) and §RF42 (Dnene7).*

## RX8 · Proposed syntax, not decided

Written 2026-11-06 with Gilbert, as a starting point for when RX7's order is
chosen. Every form follows what is built: `(name : Type where predicate)`,
refined aliases (D867), and `@` annotations as `@prim` and `@affine` are
written. Gilbert agrees some of it needs improving; nothing here is a
decision. `moved` is written as it is today, though Gilbert may rename it
`taken` (`open-items.md`); he did (Dnene18), and it is `taken` below.

### RX8.1 · T1: a package's own measures, refinements inside values

A **measure** is an ordinary function the checker may use in a predicate,
total and recursing only on smaller pieces:

```gren
@measure
size : Tree a -> Int
size tree =
    when tree is
        Leaf -> 0
        Node left _ right -> size left + 1 + size right

insert : comparable -> (t : Tree comparable) -> (r : Tree comparable where size r <= size t + 1)
```

**A constructor as a fact**, and `when` followed, need no syntax: matching
`Node left _ right` tells the checker `size tree == size left + 1 + size
right`.

**A refined record field**: the field's name is the refinement's, and its
predicate may name the record's other fields.

```gren
type alias Move =
    { items : Array Item
    , index : Int where 0 <= index && index < Array.length items
    }

apply : Move -> Item
apply move =
    Array.getProven move.index move.items
```

**Refinements inside type arguments**, lifting D869's refusal, so `Maybe
Nat` and `Array Percent` are allowed, and an inline form:

```gren
findIndex : (x -> Bool) -> (a : Array x) -> Maybe (i : Int where 0 <= i && i < Array.length a)

decodeMove : (items : Array Item) -> Json.Decoder (i : Int where 0 <= i && i < Array.length items)
```

`decodeMove` is the shape that brings refinements to data a program reads
(RX5 item 3): one test at run time, in a decoder the checker holds to its
result type, and every use after it proved.

### RX8.2 · T2: sets and maps

```gren
Dict.getProven : (k : comparable where Dict.member k d) -> (d : Dict comparable v) -> v

merge : (a : Dict k v) -> (b : Dict k v where Dict.keySet b == Dict.keySet a) -> Dict k (v, v)
```

### RX8.3 · T3: a predicate over every element

An element's fact naming another value is T1's inline form:

```gren
type alias Grid =
    { width : Nat
    , rows : Array (r : Array Cell where Array.length r == width)
    }
```

A relation between elements is a measure `core` gives, with lemmas about it:

```gren
search : comparable -> (a : Array comparable where Array.isSorted a) -> Maybe Int
```

A fold that keeps a fact takes a predicate at compile time only, in braces,
usually inferred:

```gren
foldl : {keeps : b -> Bool}
    -> (x -> (acc : b where keeps acc) -> (r : b where keeps r))
    -> (init : b where keeps init)
    -> Array x
    -> (r : b where keeps r)
```

The braces are the least settled form here; Liquid Haskell's abstract
refinements are hard to read, and this needs its own design.

### RX8.4 · T4: reflection, proofs as code

`@reflect` puts a function's definition in the logic. A proof is a function
answering `{}` with a refinement, checked at compile time and removed:

```gren
@reflect
encode : Core -> Bytes

@reflect
decode : Bytes -> Maybe Core

@lemma
roundTrip : (x : Core) -> (r : {} where decode (encode x) == Just x)
roundTrip x =
    when x is
        Leaf -> {}
        Node l r -> roundTrip l |> always (roundTrip r)
```

The recursion is the induction; a termination check holds it to ending.

### RX8.5 · Lemmas for multiplication (RX5 item 1)

The same `@lemma`, with `@trusted` where the body is not checked, as a
primitive's refined signature is trusted today (`tr_new_or_crash`'s, §RF41):

```gren
@lemma @trusted
rowOffsetFits : (p : Nat where p < size) -> (x : Nat where x < stride) -> (size : Int) -> (stride : Int)
    -> (r : {} where p * stride + x < size * stride)

cellAt : Int -> Int -> Screen -> Cell
cellAt p x screen =
    let
        _ = rowOffsetFits p x screen.size screen.stride
    in
    Array.getProven (p * screen.stride + x) screen.cells
```

The checker treats `p * stride` as one term, so the use is linear. Without
`@trusted` the body proves it by induction, multiplication defined by `0 * s
== 0` and `(p + 1) * s == p * s + s`, which needs T4. A few trusted `core`
lemmas first, proved ones when T4 comes.

### RX8.6 · Must-use resources (RX5 item 2)

`@linear` beside `@affine`: used exactly once, so dropping it is an error.

```gren
@linear
type Handle = ...

open : Path -> Task Error Handle
close : (taken h : Handle) -> Task Never {}
```

Or typestate, the state in the type, where only some states may be dropped:

```gren
@linear
type Handle state = ...

open : Path -> Task Error (Handle Open)
read : Handle Open -> Task Error Bytes
close : (taken h : Handle Open) -> Task Never (Handle Closed)
```

`@linear` alone is simpler; typestate also refuses a protocol's order
broken (a read after the close, a write before the connect), for more
ceremony. Either makes `Task.bracket` the easy way to close rather than the
only guard.

### RX8.7 · Facts another program established (RX5 item 3)

No syntax of its own: T1's refined results, and a T4 measure.

```gren
checkCore : Core.Raw -> Result CoreError (c : Core where Core.wellScoped c)
```


## RX9 · Two asks from puritty's checks report: what a `Just` holds, and a fallback meant (survey, 2026-11-13)

After puritty's eighth round (`vt-core.md` §VC63, TO21) Gilbert asked for
two things: `Array.findFirst` promising its index, and a way to say in the
source that a fallback is meant, so the report shows it as such. Nothing
here is decided.

### RX9.1 · What a `Just` holds

**Today.** A refinement inside a type's argument is refused (`MISPLACED
REFINEMENT`, `m4-refine.md` §RF17.1), and a predicate may say which
constructor a `Maybe` is (`Maybe.isJust`, TO12) but not what a `Just` holds
(`refinements.md`). So `findFirst` answers `Maybe { index : Int, value : a
}` and its index is any `Int` to the checker.

**Measured in puritty.** 109 `findFirst` calls; 16 use the index, 11 of
them as `findFirst … |> Maybe.map .index |> Maybe.withDefault 0` (the
shown tab's place, a menu's or a list's row, a choice's position), 3 by
matching `Just found`. In §VC63 two of them had to be clamped where they
were written for a type invariant to hold.

**A, in the compiler.** A refined field in a result's type argument whose
predicate reads only the signature's arguments:

```gren
findFirst : (a -> Bool) -> (array : Array a) -> Maybe { index : Int where 0 <= index && index < Array.length array, value : a }
```

asked where a `Just` is answered, known where one is matched, as a
constructor's contract is (Dnene17), the call's arguments put for the
signature's names. A match (`Just found -> Array.getProven found.index
array`) would be proved. The 11 that go through `Maybe.map .index` would
not, unless `Maybe.map`'s callback is given the payload's facts and
`withDefault`'s result the union of the payload's and the default's;
`Maybe.map` cannot say that in its own signature, so it would be the
checker's special knowledge of two `core` functions. Cost: the
canonicalizer's refusal lifted for a result's argument; the checker's
fact for a matched `Just` taken from the callee's signature as well as
from a constructor; the two `Maybe` functions; `refinements.md` and cases.

**B, in `core`, with no compiler change.**

```gren
findIndex : (a -> Bool) -> (array : Array a) -> (r : Int where -1 <= r && r < Array.length array)
```

-1 for none, proved from its loop as `keepIf`'s length was (TO21).
`max 0 (Array.findIndex p xs)` is an index of a nonempty `xs`, which is
what the 11 sites mean by `withDefault 0`; `findIndex p xs >= 0` reads
like the test it is. It answers less than A (no value, and -1 is a
sentinel, which the project otherwise avoids), but all of it is
expressible today.

**Suggested:** B now for puritty's 11, A when a second `core` function
needs a payload contract (`Dict.get`'s value, `Array.popFirst`'s rest).

### RX9.2 · A fallback meant

**Measured.** puritty's list (`corpus/checks/baseline.tsv`) holds 1,114
fallbacks that can run, in 556 functions: 325 functions hold one, 114
two, 57 three, 22 four, 38 five or more. 625 are `Nothing` branches, 421
`Maybe.withDefault`'s default, 43 `Err` branches, 21 `_` branches. Read
by kind (§VC59, §VC63), nearly all are input that may be missing: tmux's
replies, files, an input method's arrays, keys typed. The list says
which, but not why, and lives apart from the code it is about.

**1. On the function**, a decorator as `@measure` and `@capability` are:

```gren
@fallbacks 3 "tmux may not answer, or answer with fewer words"
replied : ...
```

The report shows the function's fallbacks that can run as `meant`, with
the reason, and the count is the guard: more or fewer than 3 that can run
fail `geng checks`, so an accidental fallback added to a function with
meant ones is still caught, and one that a refinement later proves away
asks for the count to come down. The baseline then holds only what no
function explains, and ought to empty. One parser change each in the
compiler and the formatter's parser, a field in the report, the check.

**2. At the site**, a `core` function that says it, `Maybe.withDefault`
beside a `Maybe.orMeant "why" default`: reads where the fallback is, but
covers only the 422 defaults, not the 689 branches, and changes code to
change a report.

**3. On the branch**, `Nothing -> @meant "why" …`: the most precise, and
syntax inside an expression, which Geng has none of (decorators are on
definitions); both parsers, the formatter and its fuzzers.

**Suggested:** 1, with the count. It needs no change to expressions,
states the reason once beside the code, and keeps the baseline as the
list of what nobody has explained.


## RX10 · A fallback meant, at the fallback: proposals (2026-11-13)

Gilbert turned down RX9.2's `@fallbacks N "why"` on the function ("we
need a better design"), and asked for proposals, per branch perhaps, to
read later. Nothing here is decided; each proposal is shown on the same
two fallbacks from puritty, a `Nothing` branch and a default:

```gren
replied lines =
    when Array.first lines is
        Just line ->
            parse line

        Nothing ->
            noAnswer

width =
    String.toInt word |> Maybe.withDefault 80
```

**What any design has to cover** (puritty's list, RX9.2): 625 `Nothing`
branches, 421 `Maybe.withDefault` defaults, 43 `Err` branches, 21 `_`
branches. A design that marks only branches leaves 38% (the defaults)
unmarked unless each is rewritten as a `when`.

**What any design should keep.** The guard: a fallback that can run and is
not marked fails `geng checks`, so a new one is still caught, now without
a baseline file; the list empties as marks are written. And the other
direction: a marked fallback the checker shows never runs is said in the
report (it is not a compiler warning, D-rule "no compiler warnings"; it is
a line of the report, as "never runs" is), so a mark outlives nothing.

### A · A decorator on the branch

```gren
        @meant "tmux may not answer"
        Nothing ->
            noAnswer
```

Geng's decorators (`@measure`, `@capability`, `@extern`) sit before a
definition; this puts one before a branch. Reads well, sits on the
fallback, and the reason is beside it. Costs: syntax inside an
expression, Geng's first, in both parsers, the formatter and its fuzzers
(the `fmt-fuzz` gate); and it does not reach `Maybe.withDefault`, whose
default is an argument, not a branch, so A comes with a second form for
defaults (C's function, or a rewrite to `when`).

### B · A decorator with a named reason

As A, but the reason is declared once in the module and named at each
branch:

```gren
@reason input "what tmux, a file or the network sent may be short or missing"

        @meant input
        Nothing ->
            noAnswer
```

The report groups by reason (`meant, input: 412`), and a reason's text is
written once, not 400 times. puritty's list read by kind suggests about
six reasons cover nearly all of it: input, an empty model field while no
menu, search or dialog is open, a setting's default, a system error, a
platform's lack, a loop's end. Costs: A's, and names to keep.

### C · No syntax: a function the checker knows

```gren
        Nothing ->
            Fallback.meant input noAnswer

width =
    String.toInt word |> Maybe.withDefault (Fallback.meant input 80)

input : Fallback.Reason
input =
    Fallback.reason "what tmux, a file or the network sent may be short or missing"
```

`Fallback.meant : Reason -> a -> a` is the identity, inlined away; the
checker classes a fallback whose value is a `meant` call as meant, with
that reason. The same form covers all four kinds, the default included;
no parser, formatter or fuzzer changes; reasons are ordinary values a
module can export and share. Costs: it reads as code and is code (a call
in the source, gone in the output); a `meant` outside a fallback means
nothing and should be refused, which is the checker's to say.

### D · Classified by where the value came from, with no mark

The checker already gives each fallback that can run the values that make
it run (`when Array.length lines = 0`). It could also say whether those
values come from outside the program: an extern's result, a `Task`'s
answer from a file, a socket, a process or the window, a decoder's input.
Such a fallback is reported as **input** without anything written; what
is left, a fallback the program's own state reaches, is the list worth
reading, and the guard. Nothing to write for the commonest reason, and
nothing to fall out of date. Costs: the most compiler work (tracing a
value's origin through records, arrays and folds, across modules), and it
says "input", never why a given default is the right answer for it.

### E · D for input, then C (or B) for the rest

D takes the largest class with nothing written; the program's own
defaults that are meant (an empty field while no menu is open, a
setting's default) are marked with C's function, or B's decorator if the
syntax is wanted. The guard is then every can-run fallback that is
neither input nor marked.

**Suggested to measure first:** how much of puritty's 1,114 D would class
as input, by tracing each entry's witness values to their origin; if most,
E; if few, C (or B, for the decorator's look).


## RX11 · A mark is a claim, checked: Dnene55, and the syntax again (2026-11-13)

**Dnene55: a mark that a fallback is meant never turns checking off, and
a mark the checker finds false always fails.** Gilbert, 2026-11-13: "our
tooling needs to be strict." A mark claims three things, each checked:

| the mark says | found false when | fails |
|---|---|---|
| this is a fallback | it is on a value or branch that is not one | `geng make`, an error: it is wrong in the code as written, whatever else changes |
| it can run | the checker shows it never runs, now or after a change elsewhere (a callee's new contract) | `geng checks`' guard, always; no way to keep a stale mark |
| it runs for this reason | with RX10's D, the reason is `input` and the values that reach it come only from the program's own state | the guard |

The second and third are the guard's and not `geng make`'s, since they
can become false through a change in another package, which should not
break a build its user cannot fix. Everything else in a marked branch is
checked as before (sums, a callee's conditions, a type's invariant), and
a fallback the checker cannot decide stays reported as undecided, marked
or not; a mark changes one word of one line of the report, `can run` to
`meant`. Nothing here is a compiler warning (there are none): an error,
or a line of the report that fails the guard.

### RX11.1 · Strictness argues for syntax over a function

RX10's C, an identity function the checker knows, covers every kind of
fallback with no parser change, but a function can be named again,
passed, partly applied or wrapped (`let m = Fallback.meant input`), and
the checker would have to follow each of those or refuse them one by
one. A keyword is one form, refused everywhere but where it means
something.

### RX11.2 · Suggested: a keyword expression, in fallback position only

```gren
        Nothing ->
            meant Input noAnswer

width =
    String.toInt word |> Maybe.withDefault (meant Input 80)
```

`meant REASON EXPRESSION` is an expression, as `if` is, whose value is the
expression's. It is accepted only as the whole body of a fallback branch
(`Nothing`, `Err`, a `_` after `Just` or `Ok`) or as the whole default of
`Maybe.withDefault`, `withDefaultLazy` or `Result.withDefault`; anywhere
else `geng make` refuses it. One form covers all four kinds, the 38%
that are defaults included, and the reason sits on the fallback.
`meant` becomes a reserved word, which Geng, unreleased, can take.

### RX11.3 · Suggested: reasons are constructors

```gren
{-| Why a fallback in this program runs. -}
type Reason
    = -- what tmux, a file or the network sent was short or missing
      Input
    | -- a field of the model that is empty while no menu, search or dialog is open
      Closed
    | -- a setting not in the file, which has its default
      Unset
```

A reason is a constructor of a type of the program's own, so a misspelled
one is a name error, the type checker sees every use, and the report
names it (`meant Input: 412`). (Corrected at TO23: Gren has no doc comment
on a constructor, so a reason's words are an ordinary comment beside it,
and the report shows its name.) A type whose
constructor is never used in a `meant` is reported, so reasons do not
outlive their uses. No new declaration form. puritty's list read by kind
suggests about six.

### RX11.4 · One reason the checker can verify

With RX10's D, `Input` could be the language's own, from `core`, with a
claim the checker tests: the values that reach the fallback come from
outside the program. A program's own reasons are documentation the
checker holds to the first two rows of Dnene55 but cannot verify; this
one it can, and that is the only reason that grows strictness rather than
only recording intent. Without D, `Input` is a program's own like the
rest.

### RX11.5 · Left out on purpose

No mark on a function, a module or a pattern of several branches:
nothing that marks a fallback it does not sit on, so a new fallback
beside marked ones is never covered by them. No mark without a reason.
