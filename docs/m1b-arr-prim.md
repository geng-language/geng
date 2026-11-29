# The `arr_` and `tr_` primitives, and `Array.js`'s deletion

Status: **complete.** Survey §AR1–§AR10, written 2026-09-15; §AR8 accepted the
same day as D236–D243 (§AR11); all five of §AR9's steps are built
(§AR12–§AR16). `Gren/Kernel/Array.js` is deleted, the formatter and the codec
print the same output as they did over the kernel, and the whole cost is 1.6%
on the array-heaviest program in the tree. **§AR17 (2026-09-17, D330)** revisits
the sort from `warts.md` row 3: an already-ordered array comes back after one
scan, `sortBy` computes its keys once, and run detection stays deferred.

This is **`m1b-extern.md` §H8 step 7's fourth group**, after `str_`
(`m1b-str-prim.md`), `Json` (`m1b-json.md`) and `bytes_`/`bt_`
(`m1b-bytes-prim.md`). D195 put `arr_` and `tr_` last of the four, and they are
the largest: `Array` is the collection every Geng program is written in, and the
census below counts **1,522 calls** of it in the tree's own Geng source, against
174 of `Array.Builder`.

As with the groups before it, the measurement is a working prototype: `Array`,
`Array.Builder` and a new internal `Array.Transient`, written as Geng over the
primitives C13 names, built into a worktree of `core`, and run against the
corpus and against three whole programs beside the kernel.

Governing decisions: **C7** (`Array` is flat and dense, with a published
complexity contract, and construction goes through a transient), **C13 / D73**
(a primitive exists for an operation on a type whose representation the backend
owns), **D143** (a primitive with no table entry is refused), **D144** (a
saturated call to a primitive binding is the primitive), **D192** (a JS array of
scalars crosses an extern boundary as itself), **D206–D211** (`str_`, whose
shape this group follows), **D221** (an internal module of `core` that is not
exposed), **D229–D235** (`bytes_`, and its transient).

---

## AR1 · What is true today, measured

**`Gren/Kernel/Array.js` is 247 lines and declares 33 names**, of which
`Array.gren` calls 26, `Array/Builder.gren` calls 5, `Debug.js` names one and
`Platform.js` none.

| module | kernel names | what they are |
|---|---|---|
| `Array` | `length initialize get set splice0 splice1 spliceN foldl foldr indexedFoldl indexedFoldr map indexedMap filter indexedFilter flat flatMap slice append reverse findFirst findLast map2 map3 sort sortBy sortWith` | a JS array, and mostly the JS method of the same name: `.at`, `.with`, `.toSpliced`, `.map`, `.filter`, `.flat`, `.slice`, `.concat`, `.toReversed`, `.toSorted` |
| `Array.Builder` | `emptyBuilder toBuilder pushToBuilder appendToBuilder fromBuilder` | the transient: a `_Array_Builder` holding a real JS array, a live length and a `finalized` flag |
| `Debug` | `_Array_Builder`, by `instanceof` | so that `Debug.toString` of a builder prints the elements it holds |

**An `Array` is a dense JS array**, which is what C7's contract says on this
backend and what D192 lets cross an extern boundary unchanged. Nothing in this
group changes the representation.

*Amended by D709 (`m3-pushlast.md` §PL14, 2026-10-13).* An `Array` is a dense
JS array or a `_Slice` over a growable one, which an append or a slice
answers; the boundary flattens a slice wherever an extern's type says
`Array` (D711).

**In the compiler, `arr_` and `tr_` have constructors and nothing else.**
`Core.Prim` has C13's seven `arr_` and seven `tr_` names, with their arities; `Canonicalize.Prim` has
no type for any of them and `Generate.CoreJS.Prim` emits none. The C spike has
no `Array`.

### AR1.1 · What the tree's own Geng source calls

Every `.gren` file in `core`, `node`, `compiler-common`, `compiler-node`,
`gren-format-lib`, `packages/`, `corpus/` and `harness/` — 1,522 `Array.*`
calls and 174 `Array.Builder.*` ones:

| rank | name | calls | | rank | name | calls |
|---|---|---|---|---|---|---|
| 1 | `pushLast` | 290 | | 9 | `popLast` | 46 |
| 2 | `map` | 148 | | 10 | `keepIf` | 21 |
| 3 | `foldl` | 155 | | 11 | `dropFirst` | 30 |
| 4 | `length` | 106 | | 12 | `mapAndKeepJust` | 23 |
| 5 | `isEmpty` | 92 | | 13 | `first` | 27 |
| 6 | `popFirst` | 93 | | 14 | `pushFirst` | 23 |
| 7 | `get` | 64 | | 15 | `last` | 21 |
| 8 | `any` | 46 | | 16 | `slice` | 20 |

with `foldr` 18, `indexedMap` 10, `all` 16, `flatten` 10, `intersperse` 11,
`takeFirst` 8, `sort` 8, `map2` 11, `reverse` 5, `sortBy` 3, `mapAndFlatten` 4,
`findFirst` 5, `member` 4, `sortWith` 2, `range` 3, `minimum` 3, `repeat` 2,
`initialize` 1, `map3` 1, `partition` 1 and `append`/`prepend` 3 below them.

Three things fall out of that count:

- **`pushLast` is the most-called name in the language**, 290 sites, and the
  deque shape around it — `pushLast`, `popFirst`, `popLast`, `dropFirst`,
  `first`, `last` — is about **530 sites**, more than `map` and `foldl`
  together. Under C7 each of those is O(n).
- **The whole in-place family is unused**: `set`, `insert`, `remove`, `splice`,
  `setMany`, `insertMany`, `removeMany` and `update` have **zero call sites** in
  the tree. C7 added `set` to the transient precisely because the `Array` one
  is unusable, and nothing uses the `Array` one.
- **Sorting is rare and cold**: 13 sites in all. Two are the formatter's symbol
  ordering, one is `core`'s parser de-duplicating dead ends on a failure, and
  the rest are corpus programs exercising `Ord`.

`Array.Builder`'s surface is smaller still: **only `empty`, `pushLast`,
`toArray` and `append` are ever called** (174 times, in 15 files — `core`'s
`String`, `Dict`, `Json.Value` and `Json.Decode`, `node`'s `Sqlite`,
`compiler-common`'s parser, `geng/protobuf`, and four of the formatter's
modules). `fromArray` is called only by `core`'s own test suite.

## AR2 · The primitives the prototype needed

The prototype is `Array`, `Array.Builder` and `Array.Transient` in Geng over
these, and nothing else. Every name is Geng but where the table says otherwise.

| primitive | type | JavaScript | proposed | in C13 |
|---|---|---|---|---|
| `arr_length` | `Array a -> Int` | `.length` | yes | yes |
| `arr_get` | `Array a -> Int -> a` | `a[i]`; precondition in range | yes | yes |
| `arr_set` | `Array a -> Int -> a -> Array a` | `.with(i, v)`; precondition in range | yes | yes |
| `arr_slice` | `Array a -> Int -> Int -> Array a` | `.slice(i, j)`; precondition `0 ≤ i ≤ j ≤ length` | yes | yes |
| `arr_append` | `Array a -> Array a -> Array a` | `.concat` | yes | yes |
| `arr_insert` | `Array a -> Int -> a -> Array a` | `.toSpliced(i, 0, v)`; precondition `0 ≤ i ≤ length` | yes | yes |
| `arr_remove` | `Array a -> Int -> Array a` | `.toSpliced(i, 1)`; precondition in range | yes | yes |
| `tr_new` | `Int -> Transient a` | a `_Array_Transient` over `new Array(capacity)` | yes | yes |
| `tr_from_array` | `Array a -> Transient a` | the array, marked finalized | yes | yes |
| `tr_push` | `Transient a -> a -> Transient a` | write at the live length, copying first if finalized | yes | yes |
| `tr_set` | `Transient a -> Int -> a -> Transient a` | the same, at an index; precondition in range | yes | yes |
| `tr_get` | `Transient a -> Int -> a` | a read; precondition in range | yes | yes |
| `tr_length` | `Transient a -> Int` | the live length | yes | yes |
| `tr_to_array` | `Transient a -> Array a` | the array, truncated to the live length | yes | yes |

That is C13's list exactly: **seven `arr_` and seven `tr_`, with nothing added
and nothing retired**, unlike `str_` (which changed shape) and `bytes_` (which
gained one and retired four). The `tr_` group needed all six: `get`, `set` and
`length` are what C7 added to the builder, and the merge sort of §AR6 is the
first caller of all three.

Then the 33 kernel names:

| kernel name | becomes |
|---|---|
| `length`, `get`, `set`, `slice`, `append` | the primitives, with the index rules of §AR3 in Geng around them |
| `initialize` | a Geng loop into a transient |
| `map`, `indexedMap`, `filter`, `indexedFilter`, `map2`, `map3`, `flat`, `flatMap`, `reverse` | Geng loops over `arr_get` into a transient |
| `foldl`, `foldr`, `indexedFoldl`, `indexedFoldr`, `findFirst`, `findLast` | Geng loops over `arr_get`, no transient |
| `splice0`, `splice1`, `spliceN` | Geng: `arr_insert` and `arr_remove` for the single-element cases, two `arr_slice`s and an `arr_append` otherwise; `pushLast` and `pushFirst` become one `arr_append` |
| `sort`, `sortBy`, `sortWith` | a Geng merge sort over two transients (§AR6) |
| `emptyBuilder`, `toBuilder`, `pushToBuilder`, `fromBuilder` | `tr_new`, `tr_from_array`, `tr_push`, `tr_to_array` |
| `appendToBuilder` | a Geng loop of `tr_push` |

## AR3 · The index rules are Geng, and they are not C13's

C13 gives every `arr_` primitive the precondition "in-range index". The public
API does not have one: `Array.get -1` reads the last element, `Array.set 10` of
a three-element array answers the array unchanged, and `splice` clamps an index
past either end and counts a negative one from the end. All of that is
`.at()`, `.with()`, `.toSpliced()` and `.slice()` behaving as JavaScript
specifies, and none of it is written down anywhere but in those methods.

So the prototype writes the rules out in Geng — `spliceStart`, `sliceBound`, and
the bounds checks in `get` and `set` — and the primitives keep C13's
precondition. That is the same move `str_` made when `String.slice`'s
clamping became Geng over `str_slice` (D207), and it is what makes the rules
true on every backend rather than on the one whose methods they were.

**It also means the rules are now testable**, which §AR9's step 2 does with a
corpus case: today nothing in the corpus reads a negative index, sets one out of
range, or splices past either end.

## AR4 · The transient, and where its type lives

C7 says the transient is "today's `Array.Builder` extended with `set`, `get` and
`length`, and renamed accordingly, since it is no longer only a builder". The
prototype does the extension but not the rename, and splits the module in two,
as `bytes_` had to (§BY12.2):

- **`Array.Transient`**, which `core` does not expose (D221's precedent), holds
  the type and the five `tr_` operations that do not mention `Array`: `new`,
  `push`, `set`, `get`, `length`. `Array` and `Array.Builder` both import it.
- **`Array`** declares `tr_from_array` and `tr_to_array` privately, because they
  mention `Array`, which `Array` itself declares. So does `Array.Builder`.
- **`Array.Builder`** keeps its five exposed names and its documentation, and
  its `Builder a` is a `type alias` for the transient rather than an opaque type
  of its own.

The copy-on-non-linear-use rule stays **inside the primitive**, where the kernel
had it: `tr_push` and `tr_set` copy when the transient they are handed has
already been finalized. Nothing in Geng checks linear use, exactly as nothing
checks it for `Bytes.Transient` (D233) or for today's builder.

**`Debug.js` loses its branch.** `_Debug_toAnsiString` tests
`value instanceof _Array_Builder` to print a builder's elements; after the port
the class is the primitive's, under whatever name the backend gives it. Nothing
in the corpus inspects a builder, and the branch is guarded by a `typeof`, so
the prototype simply drops it — but a `Inspect (Builder a)` that answers
something is a question (§AR8.5).


## AR5 · What the prototype found before it was timed

### AR5.1 · It gives the kernel's answers

**All 133 corpus case-runs pass on `geng-hs`** built against the prototype, on
the first run, with no case's output moved. That is the same check the `bytes_`
prototype passed (§BY2.1), and it covers every `Array` operation the corpus
reaches — which, per §AR1.1, is most of the module but none of the in-place
family.

### AR5.2 · `==` on an array of 9,000 elements is a stack overflow

Not the prototype's: **the fork's `core` as it ships**. `Eq (Array a)`'s
`eqFrom` is

```gren
eq x y && eqFrom (index + 1) a b
```

and `&&` is an expression, so the call under it is not in tail position and the
backend's tail-call pass does not see it. The emitted JavaScript is
`eq(x, y) && eqFrom$(index + 1, a, b)`, one JS frame per element. Two equal
arrays, `--optimize`, node 22:

| elements | `==` | `compare` |
|---|---|---|
| 5,000 | `True` | `EQ` |
| 9,000 | **`RangeError: Maximum call stack size exceeded`** | `EQ` |
| 1,000,000 | crashes | `EQ` |

`Ord (Array a)`'s `compareFrom` is fine to a million, because its recursive
calls sit in `when` branches, which *are* tail positions. Writing `eqFrom`'s
body the same way —

```gren
if eq x y then
    eqFrom (index + 1) a b

else
    False
```

— makes `==` work on a million elements, and it is the only change needed. The
prototype carries it.

**This is a fork regression, not an upstream bug.** In stock Gren `==` on an
array is `_Utils_cmp`, a loop in `Utils.js`; D2's instances replaced it with the
Geng `eqFrom` (`m1b-classes.md`), and nothing since has compared two arrays that
long. Nothing in the corpus does either, which is why no gate caught it. §AR9's
step 2 adds the case.

### AR5.3 · The crash arrived as the wrong error

The first run of the benchmark did not report a `RangeError`. It reported

```
Error: extern Stream.writeWith: the implementation completed more than once
```

`Ext/Stream.js`'s `write` is

```js
writer.ready
  .then(() => { … })
  .then(() => { succeed(stream); })
  .catch((err) => { fail(cancelled(…)); });
```

so anything the program throws *after* `succeed` — which is where the rest of
the program runs, since `succeed` resumes the task — is caught by that `.catch`
and turned into a second completion. D193's guard then reports the second
completion, and the original error is gone. `closeWritable` has the same shape.

The fix is to let `succeed` run outside the chain the `.catch` covers (a
`.then(onFulfilled, onRejected)` pair, or a `.catch` before the success step).
It is `core`'s, it is the fork's own (§H17 ported this file), and it is
registered as an open item; a decode of what the program actually did wrong is
worth more than a tidy rethrow.

### AR5.4 · `Array.repeat -1` crashes, and that is upstream's

`Array.initialize n offset fn` is `_Array_initialize`, whose first line is
`new Array(size)`. With a negative `size` that throws
`RangeError: Invalid array length`, so `Array.repeat -1 x` and
`Array.initialize -1 0 fn` crash the program. `Array.gren` documents
`initialize` as "an array of `n` elements" and puts no floor under `n`, and
`repeat` passes its argument through untouched.

The prototype answers `[]`, because its loop is `if lt len 1 then []`. Nothing
in the corpus builds an array of negative length, which is why nothing caught it.

**`Gren/Kernel/Array.js` is byte-identical to upstream's** — `git diff
origin/main...geng` over that file is empty — so this is stock Gren's too.
No issue is open on it (`gh issue list` over `gren-lang/core`, searched for
`initialize`, `repeat` and the message), and
`docs/upstream/core-array-initialize-negative-count-crashes.md` is filed as
`core#167`. §AR9's step 2 puts the rows in the corpus, where `stock-gren` runs them
too.

## AR6 · Sorting is where Geng loses

`sort`, `sortBy` and `sortWith` are `.toSorted(comparator)` on the kernel, which
is V8's TimSort: a merge sort that finds existing runs, switches to insertion
sort on short ones, and does its comparisons in C++ with one JS call per
comparison. The prototype's `sortWith` is a **stable bottom-up merge sort** over
two transients — `tr_from_array` twice, then passes of width 1, 2, 4, … merging
from one into the other with `tr_get` and `tr_set`. It is the first and only
caller of `tr_get`, `tr_set` and `tr_length`, which is the reason C7 put them
there.

| row | kernel | prototype | |
|---|---|---|---|
| `sort` of 100,000 shuffled `Int` | 69 ms | 125 | 1.8× |
| `sortWith` (flipped `compare`) of the same | 76 | 132 | 1.7× |
| `sort` of 100,000 **already sorted** `Int` | 13 | 101 | **7.8×** |
| `sortBy String.count` of 100,000 strings | 30 | 187 | **6.2×** |

Two of those four are the same story: **TimSort sees order and the merge sort
does not**. An already-sorted array is one linear scan for TimSort and the full
log n passes for the prototype. `sortBy` is the same effect — the keys are
string lengths, so long runs of equal keys are already in order — plus one extra
closure per comparison, since `sortBy` is `sortWith (\x y -> compare (toKey x)
(toKey y))` in both.

A **natural merge sort** — start each pass by extending the run that is already
there — would take the sorted row back to about one pass, at the cost of more
Geng in `Array`. It is a change to `Array.gren`, not to the table, so it can
happen whenever a profile asks for it. §AR8.3 asks whether to do it now.

What makes this affordable is §AR1.1: **13 sort sites in the whole tree**, none
of them in a loop. The formatter's two are per-module symbol ordering, and
`core`'s one runs only when a parse has already failed.

## AR7 · What the port costs, row by row and whole program

`bench/arrays/run.sh`, medians of five runs, node 22.23.2, `--optimize`, the two
builds run one after the other in each round. Every row printed the same check
value in both builds on every run.

| row | kernel | prototype | |
|---|---|---|---|
| `foldl` over 1,000,000 | 28 ms | 26 | **0.93** |
| `get` in a loop × 1,000,000 | 100 | 96 | 0.96 |
| `mapAndKeepJust` × 1,000,000 | 113 | 107 | 0.95 |
| `flatten` of 1,000 × 1,000 | 123 | 109 | 0.89 |
| `mapAndFlatten` × 100,000 | 26 | 25 | 0.96 |
| `intersperse` of 100,000 | 56 | 28 | **0.50** |
| `pushLast` in a loop × 10,000 | 103 | 96 | 0.93 |
| `pushFirst` in a loop × 10,000 | 102 | 97 | 0.95 |
| `popFirst` in a loop × 10,000 | 105 | 104 | 0.99 |
| `Builder.pushLast` × 1,000,000 | 128 | 107 | **0.84** |
| `set` in a loop × 20,000 | 40 | 39 | 0.97 |
| `removeMany` × 5,000 | 28 | 29 | 1.04 |
| `slice`, `prepend` of 1,000,000 | 16, 36 | 16, 36 | 1.00 |
| `compare` of two equal 100,000 | 15 | 14 | 0.93 |
| `==` of two equal 5,000 × 100 | 34 | 18 | **0.53** |
| `keepIf` × 1,000,000 | 70 | 79 | 1.13 |
| `indexedFoldl` × 1,000,000 | 29 | 33 | 1.14 |
| `Builder.append`, 1,000 × 1,000 | 94 | 113 | 1.20 |
| `partition` of 10,000 | 45 | 55 | 1.22 |
| `map2` × 100,000 | 14 | 18 | 1.29 |
| `any`, matching last, × 1,000,000 | 56 | 82 | 1.46 |
| `indexedMap` × 1,000,000 | 86 | 136 | 1.58 |
| `map` × 1,000,000 | 74 | 119 | 1.61 |
| `initialize` × 1,000,000 | 42 | 70 | 1.67 |
| `foldr` × 1,000,000 | 27 | 50 | 1.85 |
| `findFirst`, matching last, × 1,000,000 | 42 | 87 | 2.07 |
| `reverse` × 1,000,000 | 46 | 110 | 2.39 |
| the four sort rows | | | 1.7–7.8× (§AR6) |

The shape of it: **a Geng loop that only reads is as fast as the kernel or
faster** — `foldl`, `get`, `popFirst`, `compare` — because the kernel's version
calls the element function through `A2` and the Geng one calls it directly, and
because `arr_get` is `a[i]`. **A Geng loop that builds pays 1.1 to 2.4×**, since
`.map`, `.toReversed`, `.filter` and `new Array(n)` are a native copy and a
transient push is a call. The transient itself is *faster* than the kernel's
builder (0.84), and `intersperse` and `==` are faster for a reason of their own:
`pushFirst` is one `concat` where the kernel spliced, and `eqFrom` is the
tail-call shape of §AR5.2.

### AR7.1 · Three whole programs

The rows above are `Array` with nothing else in the program. These three are
real ones, and they are where the answer is:

| program | kernel | prototype | |
|---|---|---|---|
| `geng fmt --check` over `core`'s 43 modules | 2,374 ms | 2,448 | **+3%** |
| `wire-codec` `read` of 178 `.corepb` files, 5 passes | 7,314 | 7,539 | +3% |
| `wire-codec` `canonical` of the same | 6,474 | 6,498 | +0.4% |
| `wire-codec` `decode` of the same | 2,839 | 2,837 | 0% |

**The formatter is the array-heaviest program in the tree** — 937 `Array.*`
call sites, more than everything else put together (§AR1.1) — and it costs 3%.
It also printed **the same 43 lines** in both builds, so this is a differential
as well as a timing.

## AR8 · The questions

1. **The table is C13's fourteen, unchanged**: `arr_length`, `arr_get`,
   `arr_set`, `arr_slice`, `arr_append`, `arr_insert`, `arr_remove`, and
   `tr_new`, `tr_from_array`, `tr_push`, `tr_set`, `tr_get`, `tr_to_array` with
   `tr_length` (§AR2). *Leaning: yes*, with nothing added and nothing retired.
   The prototype needed every one, which neither `str_` nor `bytes_` could say.
2. **Every traversal and every constructor is a Geng loop** over `arr_get` into
   a transient — no `map`, `fold` or `filter` primitive, and no intrinsic
   (§AR7). *Leaning: yes.* A reading loop is at or below the kernel's time, a
   building one is 1.1 to 2.4×, and the three whole programs are 0 to 3%.
3. **Sorting is a Geng stable merge sort**, with no `arr_sort_with` primitive
   (§AR6). *Leaning: yes*, and **without** natural-run detection for now: 1.7 to
   1.8× on unsorted input is the honest number, 7.8× on sorted input is the
   worst, and there are 13 cold sort sites in the tree. If a profile of the
   formatter or of M2's backend puts a sort in its top rows, run detection is a
   change to `Array.gren` alone.
4. **The public index rules move into Geng** — negative indices, clamping,
   crossed slice bounds — and the primitives keep C13's in-range precondition
   (§AR3). *Leaning: yes*, pinned by a corpus case of the 321 lines the
   prototype and the kernel already agree on.
5. **The transient's home**: an internal `Array.Transient` (D221's precedent)
   holding the type and the five operations that do not mention `Array`, with
   `tr_from_array` and `tr_to_array` declared privately in `Array` and
   `Array.Builder`, and `Array.Builder` keeping its name, its five exposed
   functions and its documentation, with `Builder a` a `type alias` for the
   transient. *Leaning: yes.* C7 also wants the public type renamed and given
   `set`, `get` and `length`; that is a published API change, and the leaning is
   to leave it to item 4's package shape rather than do it here.
6. **`Eq (Array a)`'s stack overflow is fixed as part of this group** (§AR5.2),
   by writing the recursion in tail position, with a corpus case that compares
   two 100,000-element arrays. *Leaning: yes.* It is a fork regression against
   stock's kernel loop, and `Array` is where it lives.
7. **A negative count answers `[]`** rather than crashing (§AR5.4), for
   `initialize` and `repeat`. *Leaning: yes*, with the rows in the same corpus
   case and the upstream report left for review.
8. **`Ext/Stream.js`'s `.catch` stops covering `succeed`** (§AR5.3), so that an
   exception raised after a write is reported as itself. *Leaning: yes, in this
   group*, because it cost an hour of this survey and it will cost the next one
   the same. It is the fork's own file, and upstream's version of the same
   defect is already filed as `core#142`.

## AR9 · The steps, once §AR8 is settled

1. **The two bug fixes first**, since neither depends on the table:
   `Eq (Array a)`'s tail call (§AR5.2) and `Ext/Stream.js`'s `.catch`
   (§AR5.3), each with the case that would have caught it.
2. **A corpus case recorded against the kernel**, as every group before it did:
   `accept/array-edges`, the 321 lines of §AR3's probe
   (`bench/arrays/edges/src/Edges.gren`), plus the negative-count rows of
   §AR5.4 and the large-array `==` and `compare` of §AR5.2. Recorded *before*
   `Array.js` is deleted, so the kernel is the oracle.
3. **The table and the types**: `Canonicalize.Prim` types for the fourteen,
   `Generate.CoreJS.Prim`'s JavaScript, and the helpers a primitive that names
   an argument twice needs — as `_ArrayPrim_*`, not `_Array_*`, since the kernel
   file still defines those while both exist (§BY12.2's lesson).
4. **`Array`, `Array.Builder` and `Array.Transient` in Geng**, from
   `bench/arrays/prototype.patch` with the kernel calls replaced by the
   primitives, `Array.js` deleted, and `Debug.js`'s `_Array_Builder` branch
   deleted with it — nothing can reach it, because `Debug.log` needs an
   `Inspect` witness (D158) and `Builder a` has no instance.
5. **`bench/arrays/run.sh` re-run** against the built group, and the formatter's
   and codec's output compared line for line, as §AR7.1 did.

## AR10 · Corpus and benchmarks

| | holds |
|---|---|
| `accept/array-edges` (new, step 2) | §AR3's index-rule lines, §AR5.4's negative counts, §AR5.2's large `==` and `compare` |
| the corpus as it stands | 133 case-runs, all passing against the prototype already |
| `geng fmt --check` over `core` | the same lines from both builds |
| `harness/wire-codec` | the same answers, and §AR7.1's timings |
| `bench/arrays/run.sh` | §AR6's and §AR7's tables, re-run against the built primitives |

*As built (§AR16): `accept/array-edges` is 320 rows and every target passes it;
the corpus is 816 case-runs and unchanged by the port; the formatter's whole
output over `core`'s 44 modules — 34,781 lines, not just `--check`'s verdict —
and the codec's 7,209 `check` lines are identical between the two builds.*

`bench/arrays/` holds the measurements: `prototype.patch` is the survey's
prototype as a diff against `core` at `80a0c04`, `src/Bench.gren` the rows of
§AR7 and §AR16.2, `edges/src/Edges.gren` the probe of §AR3, and `run.sh` builds
and times all of it, including the front-end bundle. `run.sh` now compares
`core` as built against a worktree at `0dc32f7`, the last commit with
`Gren/Kernel/Array.js`; the survey's form of it, kernel against the patch, is
the file as of geng-lang 0890c37.


---

## AR11 · The decisions, taken 2026-09-15

§AR8's eight leanings were accepted by Gilbert as written.

- **D236** — §AR8.1. The group is C13's fourteen primitives, unchanged:
  `arr_length`, `arr_get`, `arr_set`, `arr_slice`, `arr_append`, `arr_insert`,
  `arr_remove`, `tr_new`, `tr_from_array`, `tr_push`, `tr_set`, `tr_get`,
  `tr_length` and `tr_to_array`. Nothing is added and nothing is retired.
- **D237** — §AR8.2. Every traversal and every constructor in `Array` is a Geng
  loop over `arr_get` into a transient. There is no `map`, `fold` or `filter`
  primitive and no intrinsic.
- **D238** — §AR8.3. `sort`, `sortBy` and `sortWith` are a Geng stable bottom-up
  merge sort with no primitive behind them, and without natural-run detection
  until a profile asks for it. *Amended by D330 (§AR17), 2026-09-17: a sort
  hands back an array that is already in order after one scan, and `sortBy`
  computes each key once. Run detection itself is still deferred on the same
  condition.*
- **D239** — §AR8.4. The public index rules — a negative index, an index past
  either end, crossed slice bounds, a splice that removes more than is there —
  are Geng, and every primitive keeps C13's in-range precondition. A corpus case
  pins them.
- **D240** — §AR8.5. The transient's type and the five operations that do not
  mention `Array` live in `Array.Transient`, which `core` does not expose;
  `tr_from_array` and `tr_to_array` are declared privately in `Array` and
  `Array.Builder`. `Array.Builder` keeps its name, its five exposed functions
  and its documentation, and `Builder a` becomes a `type alias` for the
  transient. C7's rename, and the public `set`, `get` and `length` it asks for,
  wait for close-out item 4's package shape.
- **D241** — §AR8.6. `Eq (Array a)`'s walk is written in tail position, so `==`
  on a large array is a loop rather than a frame per element.
- **D242** — §AR8.7. `Array.initialize` and `Array.repeat` answer the empty
  array for a count below one, where the kernel's `new Array(size)` threw.
- **D243** — §AR8.8. In `Ext/Stream.js` a rejection handler covers only the
  operation, never the `succeed` that resumes the program, so an exception
  raised after a write is reported as itself.

---

## AR12 · Step 1: the two fixes, and the third

Built 2026-09-15 (D241, D242, D243).

**`Eq (Array a)` is a loop.** `eqFrom`'s body is now `if eq x y then eqFrom
(index + 1) a b else False`, which `Core.Pass.TailCall` turns into a loop.
`accept/array-eq-large` compares two 100,000-element arrays every way that
matters — equal, differing at the last element, differing in length — and
`compare` beside them; before the fix the first row raised `RangeError` at
9,000. `geng-hs-nopasses` and `geng-hs-spec` still run out of stack, because
they leave the pass out on purpose, and `divergence.txt` says so in the terms
`json-deep` already uses.

**A count below one is the empty array.** `Array.initialize` guards its length
in Geng and calls the kernel otherwise, so `repeat` is guarded with it.
`accept/array-empty-build` holds the negative and zero counts beside the
size-shaped arguments that already answered empty — `range 6 3`, `slice 2 1`,
`dropFirst 5` — and `takeFirst -1`, which answers `[1,2]` rather than `[]`,
since it is `slice 0 -1` and a negative bound counts from the end. **`stock-gren`
diverges**: it still raises `RangeError: Invalid array length` and prints
nothing, which is the upstream report.

**`Ext/Stream.js` has no `.catch` left.** Its four promise chains — `read`,
`write`, `closeWritable` and `pipeTo` — are two-argument `.then`s, so a
rejection of the operation is handled and an exception raised afterwards is not
turned into a second completion. With that, the extern that raises after a write
is reported as its own error rather than as `extern Stream.writeWith: the
implementation completed more than once`.

**It has no corpus case, and the reason is worth writing down.** Both messages
are an uncaught throw, and node prints the offending source line — an absolute
path — as the first line of stderr for either. The harness compares stdout, the
exit code and `stderr-first-line`, and all three are the same before and after
the fix, so a case would pass either way. What the corpus does hold is the
guarantee the fix could have broken: `accept/core-stream`'s "a write after
cancelWritable: fails, Cancelled: stop", its cancelled read and its cancelled
transformation are the rejection paths, and they pass. Upstream's copy of this
defect, `core#142`, has no corpus entry either.


---

## AR13 · Step 2: `accept/array-edges`, recorded against the kernel

Built 2026-09-15 (D239).

**`accept/array-edges` is 320 rows**, generated by `scripts/array-edges.py`
together with its `expected.txt`. It holds what §AR3 says has never been written
down: for each of nine indices from `-5` to `4`, and each of five counts from
`-1` to `5`,

- `get`, `set` and `update` — a negative index from the end, anything else out
  of range answering `Nothing` or the array unchanged;
- `insert`, `remove`, `removeMany`, `splice` with elements and with none,
  `setMany` and `insertMany` — the start clamping at either end, the count
  clamping to what is left;
- `slice` at every pair of the nine bounds, including the crossed ones;
- `takeFirst`, `takeLast`, `dropFirst` and `dropLast` at each count, which is
  where `takeFirst -1` answered `[1,2]` rather than `[]` until Dnene78
  (§AR19);
- and the module's other edges: an empty array's `get`, `first`, `last` and
  `popFirst`, a `findFirst` that matches nothing, `flatten` of empties,
  `intersperse` of one and of none, `map2` and `map3` of unequal lengths,
  `prepend` against `append`, `range` in both directions, and that `sortWith`,
  `sort` and `sortBy` keep the order of equal keys.

**The expectations were not captured** (D68). `scripts/array-edges.py` holds the
rules of §AR3 as Python — `splice_start`, `at`, `with_`, `spliced`, `sliced` —
and computes every line from them, then writes the `.gren` side as calls into
`core` from the same table. The kernel matched all 320 on the first run.

**Every target passes, `stock-gren` among them**, which makes this the oracle
recording the port needs: the rules are stock Gren's, the fork's kernel is
byte-identical to stock's for this file, and both agree with the written rule.
Keeping stock in is why the two sort rows key on `x // 3` rather than
`modBy 3 x` — `modBy` is not a default import in 0.6.6.

`scripts/array-edges.py --check` says whether the case is current without
writing, so a change to the rules has to go through the script.


---

## AR14 · Step 3: the table and the types

Built 2026-09-15 (D236, D240).

**`Core.Prim` needed nothing.** It already had `ArrPrim`'s seven and
`TransientPrim`'s seven, with their wire codes and their arities, from the day
C13's table was transcribed. Fourteen, not the thirteen §AR8.1 said as written:
the list was right and the numeral was wrong, and both are corrected here.

**`Canonicalize.Prim`** has D236's fourteen types. Every one is polymorphic in
the element and none is constrained — an `Array` is flat and dense whatever it
holds (C7), and a primitive never carries a class (C13):

| primitive | type | | primitive | type |
|---|---|---|---|---|
| `arr_length` | `Array a -> Int` | | `tr_new` | `Int -> Transient a` |
| `arr_get` | `Array a -> Int -> a` | | `tr_from_array` | `Array a -> Transient a` |
| `arr_set` | `Array a -> Int -> a -> Array a` | | `tr_push` | `Transient a -> a -> Transient a` |
| `arr_slice` | `Array a -> Int -> Int -> Array a` | | `tr_set` | `Transient a -> Int -> a -> Transient a` |
| `arr_append` | `Array a -> Array a -> Array a` | | `tr_get` | `Transient a -> Int -> a` |
| `arr_insert` | `Array a -> Int -> a -> Array a` | | `tr_length` | `Transient a -> Int` |
| `arr_remove` | `Array a -> Int -> Array a` | | `tr_to_array` | `Transient a -> Array a` |

where `Transient` is `Array.Transient.Transient`
(`ModuleName.arrayTransient`), **parameterized**, which is the one place this
group's transient differs from the bytes one: a bytes transient holds bytes and
needs no parameter, and this one carries its element through every operation.

`arr_get`'s answer is `a` and not `Maybe a`, because the primitive's index is in
range by precondition; `Array.get`'s negative index, its `Nothing` at either
edge and every clamping rule are Geng around it (D239), which is what
`accept/array-edges` now pins.

**`Generate.CoreJS.Prim`** writes the seven `arr_` primitives as the JavaScript
method of the same shape — `.length`, `a[i]`, `.with`, `.slice`, `.concat`,
`.toSpliced(i, 0, v)` and `.toSpliced(i, 1)` — each naming its argument once, so
`inlines` holds. The seven `tr_` primitives are helpers, emitted once in a
program that reaches any primitive of the group, beside `str_`'s, the float
bits' and `bytes_`'s. The transient is C7's: a real JS array, the number of live
elements, and a flag saying whether the array has been handed out, so a first
write mutates in place and a write to an escaped transient copies first.

**The helpers are `_ArrayPrim_`, not `_Array_`**, for the reason §BY12.2 found
the hard way: the kernel's `Array.js` defines `_Array_slice` and its siblings,
and a program holding both would have the kernel's `var` replace the helper.

### AR14.1 · What checked it

- **`cabal test`**: 388 examples, no failures. `Canonicalize.PrimSpec` pins all
  fourteen types, that the array transient is not the bytes one, and — through
  the check that was already there — that every entry's arity agrees with
  `Core.Prim`'s. The spec's old row saying `arr_get` has no type yet is now the
  row saying what it is.
- **The prototype over the table.** A copy of §AR7's worktree
  (`.harness-work/core-arr-prim`, not committed) with every private kernel
  binding turned into a `@prim` declaration and `Gren/Kernel/Array.js` deleted
  compiles and runs: `map`, `foldl`, `range` and `sort` answer what they
  answered before, the emitted program holds 43 `_ArrayPrim_` references and no
  `_Array_` name but `Debug.js`'s dead `typeof _Array_Builder` guard, and the
  corpus passes against it.
- **Nothing in `core` declares any of them yet**, so no program's Core or
  JavaScript moved and no golden with it.

---

## AR15 · Step 4: the port, and the kernel file's deletion

Built 2026-09-15 (D236–D240, D242).

`Array`, `Array.Builder` and `Array.Transient` are Geng over the fourteen
primitives, and `src/Gren/Kernel/Array.js` is deleted. `core`'s kernel is **8
files and 1,710 lines**, down from 9 and 1,964; `Array.gren` is 890 lines of
Geng calling 26 kernel names and is now 1,348 lines of Geng calling seven
primitives.

**What moved, and what did not.** The port is §AR7's prototype with every
private kernel binding replaced by the `@prim` declaration §AR14 gave a type,
so nothing about the algorithms is new here — they were measured, and the
corpus and the 320-row edge case were recorded against the kernel before they
were written. The three files are:

| file | before | after |
|---|---|---|
| `Array.gren` | 890 lines, 26 kernel names | 1,348 lines, `arr_get`, `arr_set`, `arr_slice`, `arr_append`, `arr_insert`, `arr_remove`, `arr_length`, `tr_from_array`, `tr_to_array` |
| `Array/Builder.gren` | 72 lines, 5 kernel names | 76 lines, `Builder a` a `type alias` for the transient |
| `Array/Transient.gren` | — | 50 lines: the type and `new`, `push`, `set`, `get`, `length` |
| `Gren/Kernel/Array.js` | 247 lines | deleted |
| `Gren/Kernel/Debug.js` | the `_Array_Builder` branch | deleted with it (§AR4) |

`Array.Transient` is **not** in `gren.json`'s `exposed-modules`, as D240 says
and as `Bytes.Transient` and `Json.Value` are not.

**`Debug.js`'s branch is gone and nothing replaces it.** `Debug.log` carries
`Inspect a =>` (D158) and `Builder a` has no instance, so no program can reach
it. The branch was already unreachable from Gren before the port — §G40.2 found
the same thing about the walker's `DataView` and `Dict`/`Set` cases — and
deleting it announces nothing.

**Two clamps with the same body, kept apart.** `spliceStart` and `sliceBound`
are term for term identical, because `toSpliced`'s index rule and `slice`'s
bound rule agree. They are two rules that agree rather than one rule used
twice, and a comment now says so, so that the next reader does not collapse
them and make a change to one method a change to both.

### AR15.1 · What checked it

- **The corpus is unchanged, to the number**: 816 case-runs, 709 pass, 33
  diverge, 74 skip — the same three numbers §AR13's run printed with the kernel
  in place. `accept/array-edges` passes on **every** target, `stock-gren`
  included, which is the 320 index rules answering the same on Geng as they did
  on `.at()`, `.with()`, `.toSpliced()` and `.slice()`. `accept/array-eq-large`
  and `accept/array-empty-build` diverge exactly where §AR12 recorded they
  would, and nowhere else.
- **The wire reports moved by one module**: 181 → 182, `Array.Transient` being
  the new one, and 1,706,989 → 1,725,603 encoded bytes — 1.1% more Core in the
  whole corpus for 1,348 lines of Geng where 247 lines of JavaScript had been.
- **99 of 102 golden items moved, and every one moved the same way.** Read as
  one diff, the 99 files contain no added line that is not a count or the new
  module's hash: `kernels` loses `Array` in all 98 programs that had it, the
  `missing` rows naming a `gren-lang/kernel:Array.*` name go with it — 13 in
  almost every program, up to 21 where `initialize`, `sortWith`, `findFirst`,
  `filter`, `flat` or `set` is reached — `bindings` rises by 15 to 34, by how
  much of `Array` the program touches, and `fields` falls by **exactly two in
  every one of the 98**: the builder record's `__$array` and `__$target`, the
  last program-visible trace of the kernel's transient. A link that lost a
  kernel and gained nothing else is the port and only the port.
- **All eight gates pass** once the goldens are regenerated — `core-golden` and
  `fmt` over the new ones, and `cache` among the rest, so the port is
  deterministic: every case builds twice to the same bytes, and formatting the
  sources still changes no Core.

---

## AR16 · Step 5: what the port actually costs

Measured 2026-09-15 (D237, D238). `bench/arrays/run.sh`, medians of five runs,
node 22.23.2, `--optimize`, the two builds run one after the other in each
round. The **kernel** column is a worktree of `core` at `0dc32f7`, the last
commit that had `Gren/Kernel/Array.js`; it already carries §AR12's three fixes,
so the two columns differ by the port and by nothing else. Both use today's
compiler.

### AR16.1 · The two differentials come first

A timing that moves is a cost. A line that moves is a defect.

| differential | result |
|---|---|
| `geng fmt` over `core`'s own 44 modules | **34,781 lines identical** |
| `geng fmt --check` over the same | 44 lines identical |
| the codec's `check` over 7,165 corpus `.corepb` files and 44 malformed ones | **7,209 lines identical**, 734,739 bytes, no stderr |

§AR7.1 compared `--check`'s verdict, which only names the files that would
change. This compares what the formatter *writes*: each build formats its own
copy of `core/src` and the two trees are diffed. 34,781 lines of printed Gren,
produced by the program with 937 `Array` call sites, agree byte for byte.

### AR16.2 · The rows, against the kernel and against the prototype

| row | kernel | built | | prototype (§AR7) |
|---|---|---|---|---|
| `intersperse` of 100,000 | 56 ms | 28 | **0.50** | 0.50 |
| `indexedFoldl` × 1,000,000 | 29 | 17 | **0.59** | 1.14 |
| `keepIf` × 1,000,000 | 68 | 48 | **0.71** | 1.13 |
| `mapAndKeepJust` × 1,000,000 | 113 | 87 | 0.77 | 0.95 |
| `map2` × 100,000 | 14 | 11 | 0.79 | 1.29 |
| `==` of two equal 5,000 × 100 | 22 | 18 | 0.82 | 0.53 |
| `builder pushLast` × 1,000,000 | 126 | 107 | 0.85 | 0.84 |
| `compare` of two equal 100,000 | 15 | 13 | 0.87 | 0.93 |
| `mapAndFlatten` × 100,000 | 26 | 23 | 0.88 | 0.96 |
| `flatten` of 1,000 × 1,000 | 119 | 108 | 0.91 | 0.89 |
| `pushLast` in a loop × 10,000 | 102 | 95 | 0.93 | 0.93 |
| `get` in a loop × 1,000,000 | 101 | 95 | 0.94 | 0.96 |
| `pushFirst` in a loop × 10,000 | 101 | 96 | 0.95 | 0.95 |
| `slice`, `prepend` of 1,000,000 | 16, 36 | 16, 36 | 1.00 | 1.00 |
| `popFirst` in a loop × 10,000 | 104 | 104 | 1.00 | 0.99 |
| `foldr` × 1,000,000 | 27 | 27 | **1.00** | 1.85 |
| `foldl` × 1,000,000 | 28 | 29 | 1.04 | 0.93 |
| `removeMany` × 5,000 | 28 | 29 | 1.04 | 1.04 |
| `set` in a loop × 20,000 | 39 | 42 | 1.08 | 0.97 |
| `indexedMap` × 1,000,000 | 86 | 97 | **1.13** | 1.58 |
| `map` × 1,000,000 | 74 | 86 | **1.16** | 1.61 |
| `partition` of 10,000 | 45 | 55 | 1.22 | 1.22 |
| `builder append`, 1,000 × 1,000 | 90 | 112 | 1.24 | 1.20 |
| `any`, matching last, × 1,000,000 | 56 | 71 | 1.27 | 1.46 |
| `sort` of 100,000 ints | 69 | 99 | 1.43 | 1.7–1.8 |
| `reverse` × 1,000,000 | 47 | 68 | **1.45** | 2.39 |
| `sortWith` flipped, 100,000 | 76 | 112 | 1.47 | — |
| `findFirst`, matching last, × 1,000,000 | 42 | 66 | **1.57** | 2.07 |
| `initialize` × 1,000,000 | 41 | 65 | 1.59 | 1.67 |
| `sort` of 100,000 already sorted | 13 | 76 | **5.85** | 7.8 |
| `sortBy String.length`, 100,000 | 31 | 201 | **6.48** | 6.2 |

**The port is faster than the prototype the survey measured, and that is the
table earning its keep.** The prototype reached the kernel's private bindings as
*functions* — every element read was a call through `A2`. The built group
reaches primitives that `Generate.CoreJS.Prim` writes as `a[i]`, `.length`,
`.with` and the rest, each naming its argument once, so `inlines` holds (§AR14)
and the call disappears. That is worth between nothing and a factor of two
depending on how much of the row is element access: `foldr` went 1.85 → 1.00,
`indexedFoldl` 1.14 → 0.59, `map` 1.61 → 1.16, `reverse` 2.39 → 1.45.
**Seventeen of the thirty-one rows are now at or below the kernel's time.**

Two rows moved the other way and both have the same explanation: the kernel
column got faster. `==` was 0.53 against a kernel whose `eqFrom` recursed under
`&&`; against 0dc32f7's fixed one it is 0.82, which is the honest number. `foldl`
and `set` are within a millisecond either way.

**Sorting is still where Geng loses**, exactly as D238 said it would: 1.43×
unsorted, 5.85× on an already-sorted array and 6.48× on `sortBy`, because V8's
TimSort finds natural runs and a plain bottom-up merge sort does not. D238 took
that deliberately and said run detection is a change to `Array.gren` alone if a
profile ever asks for it. Nothing in §AR16.3 asks. *(§AR17, 2026-09-17: the
already-sorted row is 0.5× the kernel now and `sortBy` 4.5×, by D330, and half
of the `sortBy` row turned out not to be the sort.)*

### AR16.3 · The whole programs, which are the answer

| program | kernel | built | |
|---|---|---|---|
| `geng fmt --check` over `core`'s 44 modules | 2,384 ms | 2,422 | **+1.6%** |
| `wire-codec` `read` of 890 `.corepb`, 5 passes | 7,310 | 7,497 | +2.6% |
| `wire-codec` `canonical` of the same | 6,493 | 6,457 | **−0.6%** |
| `wire-codec` `decode` of the same | 2,871 | 2,881 | +0.3% |

The formatter is the array-heaviest program in the tree and it costs **1.6%**,
where the prototype cost 3%. `canonical` is inside the noise on the fast side
and `decode` on the slow side. Deleting 247 lines of kernel JavaScript in
exchange for 1.6% on the one program that would notice is the whole trade, and
it is smaller than the survey predicted.

### AR16.4 · The group is complete

The `arr_` and `tr_` group is built, and with it the last of the primitive
groups §H8 step 7 set out to fill. `Gren/Kernel/Array.js`, `String.js`,
`Json.js` and `Bytes.js` are all gone; what is left of `core`'s kernel is eight
files and 1,710 lines — `Basics.js`, `Bitwise.js`, `Debug.js`, `Math.js`,
`Platform.js`, `Scheduler.js`, `Time.js` and `Utils.js` — and those belong to
§H8 step 8 and to close-out item 4, not here. *Four files as of 2026-09-18:
`Platform.js`, `Scheduler.js` and `Time.js` went with the scheduler (§SO24)
and `Utils.js` with D333 (`m1b-classes.md` §G51); `Basics.js`, `Bitwise.js`,
`Debug.js` and `Math.js` are left.*

## AR17 · The sort, revisited — **DECIDED: an ordered array is handed back, and `sortBy` keys once (D330)**

Written 2026-09-17, from `warts.md` row 3, where the two sort rows of §AR16.2
were the third-largest thing Geng on JavaScript does slower than Gren did:
5.85× the kernel on an already-sorted array and 6.48× on `sortBy`. D238 had
deferred run detection "until a profile asks for it", and nothing has — the
tree still has 13 cold sort sites. **This decision is not that profile.** It
was taken on the wart list because the change is twenty lines of `Array.geng`,
makes nothing measurably slower, and needs no specification. Run detection
itself stays deferred, on D238's own condition, and §AR17.3 says what it is
now known to be worth.

Measured with `bench/arrays/src/Bench.geng` against `core` at `1158ef1` and
the same `core` with D330, medians of five runs taken alternately, node
22.19.0, nothing else running. (A first run with a Core-golden update beside
it showed rows that never call a sort 1.2–1.4× slower; quiet and interleaved,
every such row is within 4%.)

### AR17.1 · The two rows were two different problems

**The already-sorted row is D238's deferral**, exactly as §AR16.2 said: a
bottom-up merge sort of 100,000 elements always makes 17 passes, and V8's
TimSort sees one run and makes about one.

**About half the `sortBy` row is not sorting.** `sortBy toKey` was
`sortWith (\x y -> compare (toKey x) (toKey y))`, so the key was computed twice
per comparison — about 3.4 million `String.count` calls for 100,000 strings.
Taken apart:

| | ms |
|---|---|
| `sortBy String.count` over 100,000 strings, whole | 196 |
| sorting the same 100,000 keys, computed beforehand | 102 |
| `String.count` × 100,000 | 13 |

`String.count` is about 130 ns a call on JavaScript, because `_Str_length`
runs a regex `exec` loop over the whole string to count surrogate pairs
(`Generate/CoreJS/Prim.hs`) — which belongs to `warts.md` rows 5 and 8. The
kernel paid it too: `String` was Geng before `Array` was ported, and
`_Array_sortBy` also called the key twice per comparison. **It paid it far
fewer times**, and the reason is a finding about the benchmark rather than
about either sort.

**The "unsorted" inputs are not random.** `pseudo i = modBy 1000003 (i * 7919 +
13)` is an arithmetic progression taken modulo a prime, so it climbs by 7,919
until it wraps: `hundredK` is **792 non-descending runs of about 126**, and so
is the key sequence of `strings`, where 89,996 of the 100,000 keys are the same
value, 6. That is close to TimSort's best case: it finds the 792 runs once and
gallops through long stretches of equal keys, so its comparisons — and the
kernel's key calls — are a fraction of a merge sort's 1.7 million. Every
"unsorted" row in §AR16.2 was measured on that shape, and the kernel's 69 ms
for `sort` of 100,000 ints is TimSort on 792 runs, not on noise. A truly random
input has not been timed against either sort; §AR17.3 registers it.

### AR17.2 · Three variants, one taken

Each was built into a worktree of `core` and checked before it was timed by
`bench/arrays/sorts`, a differential of 20 shapes — empty, one, two in each
order, sorted, reversed, all equal, sizes either side of 1,024, 2,000 with
seven keys, a sawtooth, a plateau, one element out of place — through `sort`,
`sortBy` twice, a flipped `sortWith`, first and last, orderedness, and an
explicit stability check of 600 records. **All three variants print the 121
lines today's sort prints.**

| row (ms) | today | natural merge | **D330** |
|---|---|---|---|
| `sort` of 100,000 ints | 100 | 99 | **100** |
| `sort` of 100,000 already sorted | 74 | 7 | **7** |
| `sortBy String.length`, 100,000 | 196 | 135 | **141** |
| `sortWith` flipped, 100,000 | 114 | **162** | **115** |
| the 100,000 keys, seven values | 102 | — | 95 |
| `sortBy identity` — a free key | 122 | — | 119 |
| sorted but 1% out of place | 109 | 97 | 109 |
| 100 sorted chunks of 1,000 | 102 | 71 | 103 |

(The natural-merge column is from a three-run comparison beside the other two;
D330's column is the five-run one.)

- **Natural merge** walks each pass finding non-descending runs and merges them
  pairwise, which is what D238 meant by run detection. It wins where there are
  runs, but by 1.1 to 1.4× on partly ordered input, and it is **1.4× slower on
  `sortWith` flipped**: finding a run costs a comparison per element per pass
  that the fixed width knew arithmetically, and a comparator that is a closure
  makes that comparison dear.
- **D330** does two smaller things. `sortWith` first scans for the first
  descent and hands the array back unchanged if there is none; on unordered
  input the scan stops after an element or two, so it costs nothing to find
  that out. And `sortBy` decorates: it maps each element to `{ key, value }`
  once, sorts on `key`, and maps back — `n` key calls instead of `2 n log n`.
  It takes the whole already-sorted gain and most of the `sortBy` gain, and no
  row is slower, not even `sortBy` with a free key, which pays two maps and a
  record per element and gets them back in comparisons.

Against §AR16.2's kernel column:

| row | kernel | before | **D330** |
|---|---|---|---|
| `sort` of 100,000 already sorted | 13 | 5.85× | **0.54×** |
| `sortBy String.length` | 31 | 6.48× | **4.55×** |
| `sort` of 100,000 ints | 69 | 1.43× | 1.45× |
| `sortWith` flipped | 76 | 1.47× | 1.51× |

The already-sorted row is **faster than V8's TimSort** now, because an ordered
array comes back without being copied. The rest of `sortBy`'s 4.55× is
TimSort's advantage on this particular input — 792 runs, a key that is 6
nine times in ten — which is run detection's and galloping's to win, not
decoration's.

### AR17.3 · D330

**D330: `sortWith`, and so `sort` and `sortBy`, returns its argument unchanged
when one scan finds no element that sorts before its predecessor; and `sortBy`
computes each key once and sorts `{ key, value }` records.** Amends D238. Still
a stable bottom-up merge sort with no primitive behind it, and still the same
order on every backend: the scan only decides *whether* to sort, and an array
the scan passes is one the merge would have left as it was, since a stable
sort of an ordered array is that array.

**This is not run detection**, and it is to be described that way. An array
that is ordered except for one element pays the full sort, as it did. What
run detection is worth is now measured rather than guessed — 1.1 to 1.4× on
partly ordered input — and so is what its simplest form costs: 1.4× on a
closure comparator. The benchmark wants one change before it is weighed again:
its "unsorted" rows are 792 runs (§AR17.1), which flatters TimSort and any run
detector alike, so a row on a truly random input belongs beside them; that is
registered in `open-items.md` with the run-detection item. Done properly it is TimSort's run stack and minimum run
length, which find the runs once rather than per pass; that is a larger change
to `Array.geng` than this one, and D238's condition for it — a profile — still
stands.

What pins it:

- **`corpus/accept/array-edges`** gains four rows from `scripts/array-edges.py`,
  whose expectations are computed in Python (D68): an ordered array with ties,
  one ordered but for its last element, `sortBy` on input already ordered by
  its key — which a scan comparing values rather than keys would reorder — and
  a flipped `sortWith` on a descending array with ties. 324 rows, every
  target, stock 0.6.6 as the oracle.
- **`bench/arrays/sorts`**, the differential above, with `expected.txt` taken
  from the fixed-width sort before D330. It is captured, not authored, and is
  not a specification; it is the picture a later sort has to reproduce line
  for line, at sizes the corpus case is too small to reach.
  `bench/arrays/sorts/run.sh` builds it and diffs.
- **`bench/arrays/src/Bench.geng`** keeps §AR17.1's and §AR17.2's rows.

What moved in the gates: `core-golden`'s link reports gain **two bindings** in
each of the six corpus cases that sort, `core.Array`'s hash in `deps.sha256`
changes, and `array-edges`' own Core gains its four rows; `wire`'s coverage and
size reports grow by 910 encoded bytes over the corpus, 0.05%. Nothing else in
the ten gates moved, and `suites` holds `core` at 731.


---

## AR18 · `takeLast` and `dropLast` past the length (Dnene77, 2026-11-28)

**Dnene77.** `Array.takeLast n` and `Array.dropLast n` with `n` more than
the array's length answer all of it and none of it, as their
documentation says and as `takeFirst` and `dropFirst` already do. Stock
Gren's do not, and D239's rules, which §AR13 wrote down from stock's
`slice`, recorded what stock does.

Stock's `takeLast n` is `slice (len - n) len`, and its `dropLast n`
`slice 0 (len - n)`. For `n > len` the bound `len - n` is negative, and
`slice` counts a negative bound from the end, so it lands inside the
array: `takeLast 5` of `[10, 20, 30]` was `[20, 30]` and `dropLast 5` was
`[10]`. Only `n` from `len + 1` to `2 * len - 1` is wrong; at `2 * len`
and past it the bound clamps to the start again.

It was found by the ownership errors' `let` hint (`m4-own.md` §OW46),
which took the last three words of a line and got one. It had a cost
already: puritty keeps a terminal's waiting desktop notifications with
`Array.takeLast 15` (`Vt.Osc.withNotice`, `Vt.Notice`), "at most 16, the
oldest going first", and of ten sent it kept eight, of twenty eight.

**What changed.** Both functions answer `array` or `[]` for `n > len`
before the `slice`, and each result refinement says so:
`takeLast`'s gains `(n <= Array.length array || Array.length r ==
Array.length array)`, `dropLast`'s `(n <= Array.length array ||
Array.length r == 0)`. Every goal is proved. A negative count is as
before: `takeLast -1` is `[]`, `dropLast -1` the array, and `takeFirst
-1` and `dropFirst -1` still read the `-1` from the end, a separate
question, decided in §AR19 (Dnene78).

**What holds it.**
- `scripts/array-edges.py` has the two rules, and
  `accept/array-edges` two rows changed: `takeLast 5 = 3 [10,20,30]`,
  `dropLast 5 = 0 []`. Its `divergence.txt` holds stock-gren to what it
  prints, until `docs/upstream/core-takelast-past-length.md` is taken.
- `corpus/refine/core` proves the new refinements; `maybe-payloads` and
  `record-elements` show the stronger fact in their errors. The fork's
  `core-proved` is the new `core`'s.
- `core-golden`: `array-edges`, `array-eq-large` and `prim-coverage`
  inline the new branch.
- puritty's vt suite: "ten notifications waiting are all kept, and of
  twenty the last sixteen", which fails on the old `core` with eight and
  eight.

## AR19 · A negative count is none (Dnene78, 2026-11-28)

**Dnene78.** `Array.takeFirst n` and `Array.dropFirst n` with `n` below
zero take none and drop none, as `takeLast`, `dropLast`, `removeMany`,
`splice`, `initialize`, `repeat`, `Bytes.Owned.takeFirst` and all four
of `String`'s already did. They were the module's last two to read a
negative count from the end: `takeFirst n` is `slice 0 n` and
`dropFirst n` is `slice n (length array)`, and `slice`'s rule turned
`takeFirst -1 [10, 20, 30]` into `[10, 20]` and `dropFirst -1` into
`[30]`. §AR18 left it open.

A count is not an index. `get -1` is the last element by D239, and
`slice -1` starts there, since an index names a place and the end is a
place. A count says how many, and a count below zero comes out of
arithmetic: `takeFirst (room - 1)` with `room` 0 kept all but one
element where none was meant. Stock Gren is split the same way —
`String.takeFirst` tests `n < 1` before its `slice` and `Array`'s does
not — so the rows are added to the report §AR18 wrote rather than a new
one (`docs/upstream/core-takelast-past-length.md`).

No caller relied on it. Seventeen calls in geng-lang's packages, the
vendored ones and puritty pass a difference as the count. Read one by
one, fifteen cannot go below zero: a test before them (`Error`'s `n <
5`, puritty's `Dialog` `room` of at least 1, `Vt.Status`'s 256), an
array that is never empty (`BackwardPipeline`'s boxes, `Vt.Recut`'s
pages under `Just`), or a branch or a definition that orders the two
(`Comments`'s `at > lb`, the C backend's `total`, `holes` plus one or
two). `Semver`'s `takeFirst (depth - 1)` goes below zero only on
an empty path, where both readings answer `[]`. The last,
`Vt.Resize.keepPages`'s `count - r.taken`, takes its bound from
`pullPages`, and puritty's suites pass on the new `core`.

**What changed.** Both test `n < 1` first and answer `[]` and the
array. `takeFirst`'s refinement gains `(n < 0 || Array.length array < n
|| Array.length r == n)` and `(0 <= n || Array.length r == 0)`,
`dropFirst`'s `(0 <= n || Array.length r == Array.length array)`. Every
goal is proved.

**What holds it.**
- `scripts/array-edges.py` has the two rules, and `accept/array-edges`
  two rows changed: `takeFirst -1 = 0 []`, `dropFirst -1 = 3
  [10,20,30]`. Its `divergence.txt` says why stock-gren differs, which
  it already did for §AR18's rows. `accept/array-empty-build`'s
  `takeFirst -1` is `0 []`, beside the other empty counts.
- `corpus/refine/core` proves the new refinements, and the fork's
  `core-proved` is the new `core`'s; the other 121 refine cases are as
  they were.
- `core-golden`: `array-edges`, `array-empty-build`, `drop-owned`,
  `drop-through-loop`, `inferred-constraint` and
  `inplace-affine-elements` inline the new branch.
- The ten accept cases that call `takeFirst` or `dropFirst` pass on every
  target, the `own` gate's 35, and `core`'s suite on node, native and
  beam (1,054 tests each).
