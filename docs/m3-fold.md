# M3 · A loop copied for the function it is handed: a survey (D575)

Status: **survey, written 2026-10-04, before any pass is built; the pass and
the `Dict` transient built 2026-10-05 (§FL10), and the transient for a `Set`
the same day (§FL11).** This is
§IP8.1's second step (`m3-inplace.md`): D575 asks for a pass that specialises
`Array.foldl`, `indexedFoldl`, `foldr` and `Dict.foldl` on a lambda or known
function at the call, measured on its own on `bench/memory`'s seven programs
before anything is updated in place. This survey asks which call sites such a
pass reaches, what the code grows by, and what it saves alone. Every figure was
measured on Linux 6.8.0, on an AMD Ryzen 7 8845HS (16 threads), natively under
clang 21.1.8 at `-O2` with the nursery (D561–D566), and on node v22.23.2. The
fork was at `76187196` and `core` at `2e4b313`. The prototype pass is
`bench/memory/fold/foldspec.patch`, applied to the fork and never committed to
it; the fork is as it was. As with the other surveys, these sections stay as
written when the work lands below them.

Governing decisions: **D575** (this survey), **D518** and **D576** (the
transient it is for), **D442** (the inliner, which never looks into a
recursive group), **D487** (no inliner on JavaScript), **D491** (`mono`,
native's), and `core.md` **C4** (a pass is optional: the program answers the
same without it).

---

## FL1 · What was asked, and what was found

| asked | found | § |
|---|---|---|
| Which call sites it reaches | **All of them, for the four folds**: 78 call sites in the self-compile's reached code and 114 in `geng fmt`'s, every one handed a lambda, a `let`-bound lambda or a global, so every one copied; `word_count`'s `Array.foldl` among them, which §IP2 found hidden. **The same rule for every loop that takes a function** reaches 402 of 420 sites in the self-compile and 443 of 501 in `geng fmt`, `Array.map` most of all | FL3 |
| What the code grows by | **The four folds: the emitted C by 3.0% and 6.1%, the binary's text by −2.3% and +0.9%, the JavaScript by 8.8% and 10.5%** (self-compile, `geng fmt`); the small programs shrink. Every loop: the C by 23.0% and 28.5%, the text by 9.5% and 13.8%, the JavaScript by 47% and 42%, and the native build 7 s and 22 s longer | FL4 |
| What it saves alone | **Nothing measurable from the four folds**, on any of the seven programs, native or node. Every loop: `records` 0.53 → 0.49 s natively and 1.25 → 1.08 on node, from `Array.map`, `keepIf` and `sortWith`, and nothing elsewhere. A call through a pointer costs little beside what a loop body does, and V8 already inlines the closure. **The pass is worth what it lets the transient reach, not what it saves** | FL5 |
| (found on the way) | **The JavaScript backend gives every closure made in a self-tail-recursive loop the same variable**: the loop's `let`s and parameters are `var`s of the function, so a closure built on each pass sees the last pass's value. Geng does it today without the pass (`30,30,30` where `10,20,30` is right), and stock Gren 0.6.6 does too: **gren-lang/compiler#90**, open since 2022. The pass makes the shape common: seven corpus cases fail on node with it, all this bug, none natively | FL6 |

---

## FL2 · The prototype

The four folds are the instance of one shape. `core`'s `foldl` is
`foldlHelp fn acc array 0 (length array)`, and `foldlHelp` is a loop that
hands `fn` back to itself unchanged and calls it once per element. `map`,
`indexedMap`, `keepIf`, `findFirst`, `any`, `sortWith`, `Dict.foldl`,
`Dict.update`'s `updateHelp` and the parser's `loop` are the same shape. So the
prototype (`Core.Pass.FoldSpec`, in `foldspec.patch`) states the rule for the
shape, and `GENG_FOLDSPEC_ONLY` narrows it to named loops, which is how D575's
four were measured:

- **A parameter is copied for** when it is of function type and *static*
  (every self call passes it back as it got it), in a top-level function that
  calls itself and is in no larger cycle, and the body calls it; or, in a
  function that does not call itself, when the body hands it to such a
  parameter of another function (`foldl` to `foldlHelp`), or calls it inside a
  local `let rec`. Found to a fixed point.
- **An argument is known** when it is a lambda written at the call, a variable
  a `let` in scope binds to a lambda, or a global. A call that is not
  saturated counts: `xs |> Array.foldl f d` is `apR xs (Array.foldl f d)` until
  the inliner runs, which on JavaScript it never does. *Amended by D677
  (`m3-sweep.md` §SW37): a `let`-bound function is taken at the use's type.
  One that generalized was copied in its own variables, so its captures were
  passed at them, and natively `Mono` made them `{}`.*
- **The copy** is the callee's body with the parameter replaced by the
  function, its binders renamed at each use, every self call pointed at the
  copy, and a lambda applied at once turned into `let`s, a `let` left as an
  argument bound before the call so that "Core.Pass.Float" can flatten it.
  What the function captures becomes the copy's first parameters, passed at
  the call before the others, so that a partial application of the copy is
  still one. Its type is the callee's with the variables the function fixes
  substituted (`Specialize.matchT`).
- **One copy per caller module and function**, the function compared with its
  binders renamed and spans taken out, so that two `\x d -> Dict.set x 1 d` in
  one module share one. A copy lives in the caller's module, as the
  inliner's copies do, so it names nothing the caller could not.
- **It runs after `specialize` and before `mono`**, so that what it copies is
  still polymorphic where the callee was and `mono` copies it by shape like
  any other definition, and before `inline`, which then opens `foldl`'s copy
  and leaves the call to `foldlHelp`'s.

`GENG_CORE_PASSES` runs it only where it is named, and
`GENG_FOLDSPEC_CENSUS=<file>` writes every call site it looked at, what it was
handed and what it did, and every copy it made with its size; `census.py`
reads that back for the code `main` reaches.

**Sound on the corpus natively.** With the pass on, all 143 accept cases that
run on `geng-c` pass. On `geng-hs` (node), 149 pass and 7 fail, every one of
them §FL6's bug: each failing case prints its last row once per row.

One defect the prototype has and a pass must not: a copy's spans keep the
callee's rows but name the caller's file (`#line 1130 "app/Work.geng"`), where
the inliner adds the callee's module to the caller's file table.

## FL3 · Which call sites it reaches

`fold/build.py --census`, the code `main` reaches. A site in source is a call
in the program's own code or `core`'s, at depth 0; a site in a copy is one a
copy made when it handed its function on (`foldl`'s copy to `foldlHelp`).

**D575's four folds** (`--variant fold4`):

| program | sites in source | copied | left | copies reached | nodes |
|---|---:|---:|---:|---:|---:|
| `map_sum` | 2 | 2 | 0 | 3 | 59 |
| `word_count` | 2 | 2 | 0 | 4 | 85 |
| `cache` | 1 | 1 | 0 | 1 | 22 |
| `undo` | 0 | | | | |
| `records` | 1 | 1 | 0 | 2 | 39 |
| `self` | 78 | 78 | 0 | 145 | 3,825 |
| `fmt` | 114 | 114 (6 shared) | 0 | 215 | 7,058 |

Of the self-compile's 78, 73 are handed a lambda, 4 a global and 1 a
`let`-bound lambda; of `geng fmt`'s 114, 94, 14 and 6. **No fold site in
either program is handed a function the pass cannot see.** `word_count`'s
fold, which §IP2 found was `core`'s shared `foldlHelp$kPP` calling its lambda
through a pointer, is now `Work.foldlHelp$q…`, a loop whose body is
`Dict.update` on its accumulator, with no call through a pointer in it.

**Every loop that takes a function**:

| program | sites in source | copied or shared | left | copies reached | nodes |
|---|---:|---:|---:|---:|---:|
| `map_sum` | 4 | 4 | 0 | 6 | 142 |
| `word_count` | 5 | 5 | 0 | 9 | 255 |
| `cache` | 3 | 1 | 2 | 1 | 22 |
| `undo` | 0 | | | | |
| `records` | 7 | 7 | 0 | 17 | 543 |
| `self` | 420 | 402 | 18 | 780 | 20,213 |
| `fmt` | 501 | 443 | 56 (2 nullary) | 873 | 23,131 |

By callee, copied of all: the self-compile's `Array.map` 192/204,
`Array.foldl` 56/56, `indexedMap` 51/51, `keepIf` 27/28, `mapAndFlatten`
17/17, `findFirst` 13/14, `map2` 12/12, `Dict.foldl` 11/11, `indexedFoldl` 9/9,
`any` 7/7; `geng fmt`'s `Array.foldl` 100/100, `Array.map` 74/87, the
parser's `mapError` 57/57, `any` 51/52, `Compare.compareArray` 25/37,
`traverseResult` 30/35, the parser's `loop` 24/32, `keepIf` 24/24. What is
left is mostly handed a partial application, `Array.map (shapeOf t) args` in
the C backend's `Low.ctorAt`, or a composition, `findFirst (not << fn)` in
`Array.all` (14 in the self-compile, 41 in `geng fmt`); then a function's own
parameter in a function nothing copied (3 and 13), a variable (1) and a field
(2). A partial application of a global is a known function, and a built pass
would take it: its arguments are what the copy captures.

Where the size goes, every loop: in the self-compile, `map` and `mapHelp`
9,090 of the 20,213 nodes, `indexedMap` 3,046, `foldl` 3,068; in `geng fmt`,
`foldl` 6,767, `map` 3,981, the parser's `mapBagProblem` and `mapError` 2,917.
A copy carries the loop and the lambda's body, which leaves the call site;
the growth is the loop, once per site.

## FL4 · What the code grows by

`fold/build.py` against `run.py build`'s stock programs: `program.c`, the
binary's `.text`, the JavaScript.

| | C KB | | text KB | | JS KB | |
|---|---:|---:|---:|---:|---:|---:|
| | four folds | every loop | four folds | every loop | four folds | every loop |
| `map_sum` (81 / 54 / 49) | −11.8% | −15.9% | −1.9% | −2.2% | +0.2% | +0.4% |
| `word_count` (168 / 60 / 65) | −0.6% | −6.3% | −1.1% | −2.1% | +1.1% | +1.8% |
| `cache` (144 / 57 / 58) | −3.9% | −3.9% | −1.3% | −1.3% | 0.0% | 0.0% |
| `undo` (55 / 52 / 44) | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| `records` (84 / 55 / 48) | −3.1% | −1.8% | −0.1% | −2.1% | +0.1% | +3.0% |
| `self` (10,818 / 790 / 853) | **+3.0%** | +23.0% | **−2.3%** | +9.5% | **+8.8%** | +46.9% |
| `fmt` (16,796 / 1,220 / 1,270) | **+6.1%** | +28.5% | **+0.9%** | +13.8% | **+10.5%** | +41.8% |

- **The small programs shrink natively**: a copied loop has no closure to
  build, call and unpack, and the generic copy it replaces is no longer
  reached.
- **JavaScript grows more than C**, and from the wrappers: with no inliner on
  node (D487), `foldl`'s copy stays a function of its own beside
  `foldlHelp`'s, each with its `F2` wrapper, where natively the inliner opens
  it. A pass could open its own wrapper copies.
- **`geng make`, best of two**, every loop: the self-compile 33.8 → 40.8 s
  natively and 3.0 → 4.0 s on node, `geng fmt` 122.4 → 144.0 s and 3.9 → 5.0 s.
  The native time is mostly clang on the larger C; the four folds were not
  timed separately.

## FL5 · What it saves alone

`./run.py time --runs 5 --columns node,node-fold,node-fold4,stock,fold,fold4`,
best of five by wall time, every answer held to node's. `fold` is every loop,
`fold4` the four folds.

| s | node | node, every loop | node, four folds | stock | every loop | four folds |
|---|---:|---:|---:|---:|---:|---:|
| `map_sum` | 1.48 | 1.47 | 1.47 | 1.00 | 0.97 | 0.97 |
| `word_count` | 2.65 | 2.68 | 2.56 | 1.04 | 1.02 | 1.07 |
| `cache` | 4.20 | 4.25 | 4.11 | 2.22 | 2.24 | 2.22 |
| `undo` | 3.21 | 3.25 | 3.22 | 1.47 | 1.46 | 1.46 |
| `records` | 1.25 | **1.08** | 1.19 | 0.53 | **0.49** | 0.54 |
| `self` | 2.37 | 2.37 | 2.31 | 0.80 | 0.79 | 0.78 |
| `fmt` | 4.19 | 4.27 | 4.08 | 1.23 | 1.21 | 1.23 |

An earlier run of `node`, `node-fold`, `stock` and `fold` alone gave the same
picture: `records` 1.30 → 1.11 and 0.56 → 0.50, the rest within 0.05 s.

- **The four folds save nothing measurable.** Every difference is within
  what the machine drifts between runs (±4%). `word_count`'s loop no longer
  calls through a pointer and is no faster: its time is `Dict.update`'s.
- **Every loop moves `records` alone**, by 8% natively and 14% on node, and
  through `Array.map`, `keepIf` and `sortWith`'s comparison, whose bodies are
  a field read or two: there the call was the work.
- **`map_sum` peaks lower natively** (56 MB resident against 91, with either
  variant), with the same nursery counts; why was not looked into. Nothing
  else moves in the nursery's counts but `word_count`'s minors, 944 → 914
  with every loop.

## FL6 · A closure made in a loop, on JavaScript

The pass's copies are loops that build closures each time round: a lambda
handed to `foldl` that itself makes a `Task` or a lambda, as
`accept/prim-coverage` does once per row. On node, every such closure sees
the last time round's values. The reason is in the code the backend writes
for a self tail call (`Generate.CoreJS`, as `elm/compiler` and `gren` write
it): a `while (true)` loop in which the body's `let`s are `var`s and the
parameters are reassigned, so a closure captures the one variable, not that
time round's value.

It is not the pass's. Without it, natively right and on node wrong:

```gren
go : Int -> Int -> Array ({} -> Int) -> Array ({} -> Int)
go i n acc =
    if i < n then
        let
            y =
                i * 10
        in
        go (i + 1) n (Array.pushLast (\_ -> y) acc)

    else
        acc
```

| `String.join "," (Array.map (\f -> String.fromInt (f {})) (go 1 4 []))` | answer |
|---|---|
| `geng-c` | `10,20,30` |
| `geng-hs` (node), today | `30,30,30` |
| stock `gren` 0.6.6 (node) | `30,30,30` |
| `\_ -> y + i`, capturing the parameter too, `geng-hs` | `34,34,34` (right: `11,22,33`) |

**It is upstream's, and known**: gren-lang/compiler#90 ("tail call
optimization → bad closures", open since 2022-08, from elm/compiler#2268),
whose example captures a parameter. No report is written (`CLAUDE.md`'s
rule); the register carries it with the issue's number. Nothing in the corpus
held it until the pass made the shape common. The fix is the backend's: a
loop whose body makes a closure binds that time round's values per iteration
(`let` declarations in the loop's block, and the parameters copied into
block-scoped names before a closure can see them), and what that costs a
loop on V8 is unmeasured.

## FL7 · What was not measured

- **The transient over the pass.** §IP8.1's fourth step: §IP2 counted again
  over it. By reading, `word_count`'s loop now qualifies (its accumulator goes
  to `Dict.update` and nowhere else), as do the self-compile's fold sites with
  the dict bare (§IP2's 11.04 MB); the record accumulators (§IP2's 58.14 MB)
  do not, by the pass alone.
- **The BEAM.** `bench/memory` does not run there. The BEAM's inliner (D442)
  is the one the pass would feed most, and a fun call on the BEAM is dearer
  than a local call; unmeasured.
- **The four folds' compile time**, and the wrappers opened by the pass on
  JavaScript.
- **Mutual recursion**: a loop in a cycle of two or more top-level functions
  is left alone (the parser's `loopHelp` is self-recursive and is copied).

## FL8 · For Gilbert

1. **Build the pass, and how wide?** The four folds reach every fold site in
   both large programs for 3–6% of C and 9–11% of JavaScript, and save
   nothing alone; every loop costs 23–29% of C and 42–47% of JavaScript and
   saves 8–14% on one program of seven. *Leaning: build it for D575's four
   folds, plus `Dict.foldr` and `Array.indexedFoldr` for symmetry, as the
   ground the `Dict` transient stands on, and build it with that transient
   rather than alone, since alone it changes no time. Every loop is not
   worth its size until a program shows it.*
2. **gren-lang/compiler#90 on JavaScript.** Geng has it today; the pass makes
   it common; seven corpus cases fail on node with the pass on. *Leaning: fix
   it in `Generate.CoreJS` before the pass lands, as its own piece of work,
   with a corpus case that fails without the fix on `geng-hs`, and measure
   what per-iteration bindings cost a loop on V8 first. Not filed upstream
   again: #90 is open.*
3. **JavaScript's wrapper copies.** *Leaning: the pass opens its own
   wrappers (`foldl` into `foldlHelp`'s copy) on every target, since the
   inliner does not run on node, which takes most of the JavaScript's growth
   away.*

## FL9 · The decisions, 2026-10-04

Gilbert took every leaning of §FL8, #90 first:

- **D579 · The pass is built for the folds**: `Array.foldl`, `indexedFoldl`,
  `foldr`, `indexedFoldr`, `Dict.foldl` and `Dict.foldr`, and the wrappers
  that hand them a function. It is built with the `Dict` transient (D518,
  D576), not alone, since alone it saves nothing measurable (§FL5). Every
  loop that takes a function is not taken until a program shows it pays for
  its size.
- **D580 · gren-lang/compiler#90 is fixed in `Generate.CoreJS` first**, as its
  own piece of work, before D579's pass: a closure made in a
  self-tail-recursive loop sees that time round's values. A corpus case that
  fails on `geng-hs` without the fix comes with it, and what per-iteration
  bindings cost a loop on V8 is measured before the way is chosen. Not filed
  upstream again: #90 is open.
- **D581 · The pass opens its own wrapper copies** (`foldl`'s into
  `foldlHelp`'s) on every target, since the inliner does not run on
  JavaScript (D487) and the wrappers are most of the JavaScript's growth
  (§FL4).

### FL9.1 · #90 fixed (D580)

`Generate.CoreJS` makes a closure in a self-tail-recursive loop by a function
of what it captures. Before the loop's `while (true)` it declares one maker
per lambda in the loop's body that names a variable the loop binds (its
parameters, or a name a `let`, a `when` or a join binds in it),
`var $t0$mk0 = function (i, y) { return function (_) { … }; };`, and the
lambda becomes a plain call, `$t0$mk0(i, y)`, so the closure has variables
of its own. A recursive group bound in the loop gets one maker per member,
each binding the whole group and answering that member. Nothing inside a
lambda is looked at, and a loop that makes no such closure is written as it
was. A lambda applied on the spot, `(\x -> …) a` or `a |> \x -> …`, runs
that time round and nothing keeps it, so it stays where it is and only its
body is looked at.

**A maker's call is exactly its captures.** The first build lifted a lambda
that `|>` applied, and `apply` writes `x |> f a` as the call `f a x`; with
`f a` a maker's call, the closure's argument was handed to the maker
(`$t0$mk2(c, found)`), which answered the closure instead of its result. The
compiler's own BEAM backend, which runs as JavaScript, met it in
`Geng.Beam.Range.branch` and the BEAM gates failed on it. A call to a maker now
takes as many arguments as the lambda captures and applies what it answers to
the rest, and a lambda applied on the spot is no longer lifted at all.

**A maker takes what the lambda names and does not bind, exactly.** The
second build passed every name `Refs.freeLocals` gave, and that function
counts a name a `let` binds as free when a later binding of the same `let`
names it, which its own comment says it does not. A lambda whose body is the
inliner's run of `$nK` bindings got a maker that took `$n24` at a call where
no `$n24` was in scope: `ReferenceError` in seven cases on `geng-hs-mono`,
the one JavaScript target that runs the inliner. The backend now counts free
names itself, `let` by `let`; `Refs.freeLocals` is left as it is, since its
other callers ask only whether something is closed, and the register carries
it.

**Why a maker.** On a loop that does nothing but make closures and call them
afterwards (5,000,000 of them, best of seven, three runs), against the wrong
code at 347–374 ms: the maker 468–489 ms (+32%), a function made and called on
the spot for each closure 510–531 (+44%), `let` bindings and the parameters
copied each time round 591–621 (+68%). The maker allocates what a correct
closure must, one context each time round, and no function besides.

**What it costs the programs.** In `bench/memory`'s seven, 7 loops make such
a closure (5 in the self-compile, 2 in `geng fmt`); the other five programs'
JavaScript is byte for byte the same. Best of five on node, with the fix as
committed: the self-compile 2.41 → 2.42 s, `geng fmt` 4.39 → 4.38, within what
the machine drifts.

**Held by `accept/closure-in-tail-loop`**: a closure over a `let`, over the
loop's parameters, over a name a `when` binds, over a recursive function
bound in the loop, over an outer loop's parameter from an inner loop, two
over one `let`, one made inside a lambda `|>` applies, and one over nothing
the loop binds. Without the fix seven of
its eight rows fail on `geng-hs` (`30,30,30` and the like); with it every
target passes, and `stock-gren` has a `divergence.txt` naming #90.

**Found while writing it, natively**: `when Array.get k items is Just (Just v)`
does not compile on `geng-c` (clang: a `switch` on a `void *`, an `int32_t`
answered from a pointer), nor does the same through `Array.first`, while the
same `when` on a `Maybe (Maybe Int)` parameter does, and all three compile
and answer right without the inliner. The inliner's opening of `Array.get`'s
body under a nested pattern gives the inner `Maybe Int` the wrong shape. The
case binds its `when` row from an `Array Int` instead, and the register
carries the bug.


## FL10 · The fold pass and the `Dict` transient, built (D579, D581–D583)

Built 2026-10-05, together, as D579 asked: `Core.Pass.FoldSpec` for the six
folds, opening the wrappers it can (D581); four `dict_` primitives (D582);
`core`'s twins of `Dict.set`, `update`, `updateWithDefault` and `remove` over
them; and `Core.Pass.Transient`, which calls the twins where a loop keeps no
old version of the `Dict` it threads (D583). Both passes are in the defaults
natively and on JavaScript; on the BEAM the fold pass is and the transient is
not (D518). Measured on the machine of §FL1, natively under clang 21.1.8 at
`-O2` with the nursery, and on node v22.23.2. Two decisions were taken in
building it:

- **D582 · A `Dict` node's owner gets four primitives** (§FL10.2), and
  `core.md` C13's membership rule says so: the tree's algorithms stay Geng,
  and each primitive answers the node it made or wrote, so where nothing is
  written in place they are the persistent code.
- **D583 · The transient's rule is linearity of the version** (§FL10.4),
  checked on a top-level loop: consumed once on every path, read only before
  that, and named nowhere else; the twins are found by the specializer's own
  names.


**A join's lambda is not a closure (Dnene44, 2026-11-11).** A join bound in
the loop's body, as the native `drop` pass binds one to drop each element of
a builder held by each element of another (D1032), has a lambda as its
binding's value. The walk took it for a closure made in the loop, since it
names the loop's element, and wrote its body in a maker, where the join's
own jumps are out of scope: `Generate.CoreJS: jump to a join that is not in
scope: $drop0_0loop`. Only a JavaScript build under the native passes makes
the shape, `geng-hs-mono` and puritty's core tests, which met it with
`Vt.compose`'s builder of terminals. The walk now steps into a join's lambda
as into one applied on the spot: it stays where it is, and the closures its
body makes are looked at. `accept/drop-nested-loop` is the shape, and fails
without the change.

A lambda applied on the spot stays where it is only when it is given all
its parameters (review-2026-11-21 P2, 2026-11-22). `(\a b -> a + b + i)
1000` in the loop answers a closure over `i`, and left in place it kept the
one `i`: three such closures gave `1004,1004,1004` for `1001,1002,1003`. A
lambda given fewer arguments, and under `|>` or `<|` one of more than one
parameter, is made by a maker as any closure is; a witness lambda
(`EWitLam`) is a lambda in all of this, where it had been walked into and
never lifted. `accept/closure-in-tail-loop-partial` holds the partial call,
both pipes, and a saturated call beside them, and fails without the change.

### FL10.1 · The fold pass

The prototype's pass (§FL2), with five changes:

- **The loops are D579's six**, by name, in `core`: `Array`'s `foldlHelp`,
  `foldrHelp`, `indexedFoldlHelp` and `indexedFoldrHelp`, and `Dict.foldl`
  and `Dict.foldr`. A function that hands its own parameter on to one of
  them, to a fixed point, is a wrapper of it, `Array.foldl` among them. Every other loop that takes a function is left alone.
- **A wrapper of 24 nodes or fewer is opened where it is called** (D581):
  its body is written at the call with its parameters bound as a call binds
  them, a value written where the parameter was used once, everything else
  bound by a `let` in order, and the loop it calls is copied from there. No
  copy of `Array.foldl` is made, natively or on JavaScript; a larger wrapper
  is copied as the loop is.
- **`x |> f a` and `f a <| x`** are the call `f a x` when `f` is a fold or a
  wrapper, with `x` bound first when it would otherwise move after `a`, as
  the JavaScript backend writes a pipe.
- **A copy's root has the span of the call that made it**, as an inlined
  body's has (D514). The prototype's copies named the caller's file with the
  callee's rows; natively, a copy's `#line`s now say where it was called, and
  the nodes under it, from `Array.geng`, stand where their parent does.
- **What a lambda captures is counted exactly**, `let` by `let`, as D580's
  makers count it, not by `Refs.freeLocals` (§FL9.1).

`GENG_FOLDSPEC_CENSUS` still writes the census; a site the pass opened says
`opened`.

### FL10.2 · Four primitives (D582)

`core.md` C13's membership rule gains a `Dict` node's owner, which the backend
keeps where it chooses (D576): `dict_owner {}`, a number never handed out
before; `dict_node o c k v l r`, a node carrying `o`; `dict_edit o n c l r`,
`n` with its colour and children replaced; and `dict_edit_value o n v`, its
value. An edit writes `n` when `n` carries `o` and `o` is not 0, answers `n`
when nothing would change, and otherwise answers a new node carrying `o` with
`n`'s key and value. **Each answers the node it made or wrote, and only that
answer is used**, so where nothing is written in place they are what `core`
did before: a node built anew. Owner 0 is no loop's.

- **Natively** the owner is the colour field's 31 spare bits (D576), and every
  read of a `Dict` node's colour is masked to its low bit: `Geng.C.Low` marks
  the payload read of `core:Dict.RBNode_gren_builtin`'s first field, which is
  where every pattern on a colour reads it. The printer writes the three node
  primitives once per layout a program has, beside the constructor's maker,
  each pointer written through the nursery's barrier, a subtree that comes
  back the same pointer not written. `dict_owner` is an atomic 64-bit count
  answered while it is under 2^31, and 0 after: the owner cannot wrap and the
  count cannot either (§IP4's first way).
- **On JavaScript** the owner is a property `$o` that only a transient's
  nodes carry, which no field `--optimize` renames can be; the helpers are
  written with the program's own spelling of a node, its tag and its fields,
  which `--optimize` changes. Owners count from 1.
- **On the BEAM** they are their plain meaning: `dict_owner` answers 0 and
  every edit builds a node anew, `geng_prim_rules` holding three rows of it.
  The pass is not among the BEAM's defaults (D518), but a stage another
  target's passes wrote may hold the twins: the first gate run found it,
  `beam.py`'s `-file` check handing the BEAM backend a stage written with
  JavaScript's passes, which it refused for want of the four.

### FL10.3 · The twins

`setT`, `updateT`, `updateWithDefaultT` and `removeT` are `set`, `update`,
`updateWithDefault` and `remove` case for case, each taking the owner first,
with `node c k v l r` replaced by an edit of the node the case took apart and
a new node by `dict_node`. Two rules make them safe whatever order a backend
evaluates arguments in: **every argument handed to an edit is a name bound
where a node was matched**, never a field read after a write, and an edit's
nested edits are of different nodes. `balance`'s colour is read where `set`
matched the node and handed in, since case 2 writes the node it was read from.

- **`update` answers no `Updated`**: its twin's help answers the empty
  dictionary where `updateHelp` answers `Unchanged` or `Removed`, and
  `member` tells them apart at the top, since `alter` has been called and must
  not be again. Nothing is written before that answer.
- **A removal that takes a key from the right** makes the node that carries
  it with `dict_node`, since an edit keeps a node's key, and balances that.

`Core.Pass.Specialize` copies each twin whenever it copies its original, for
the same witnesses, and names the copy by the original's: `set$s1a2b3c4d`'s
twin is `setT$s1a2b3c4d` (`Specialize.twins`). A twin's copy nothing calls is
one the linker drops.

### FL10.4 · The pass (D583)

`Core.Pass.Transient` runs after the fold pass and before `mono`. It takes a
top-level function that calls itself, every use of its own name a saturated
call outside any lambda, with a parameter of type `Dict k v`: the *version*.
The rule, checked over the body, is that the version, and each name a `let`
binds it or what is made of it to, is

- **consumed once on every path**: handed to an update as its dictionary,
  handed back to the loop in the parameter's place, or the result; an update
  of it, or the loop's own answer, is the version in turn, which is how the
  copy of `Dict.foldl`, `set k v (foldl acc left)`, reads;
- **read only before it is consumed**: as the dictionary of `get`, `member`,
  `count`, `isEmpty`, `first`, `last`, `keys` or `values`, whose answers hold
  no node of it, in a `let` or a `when`'s subject before what consumes it, or
  in an update's other arguments when the dictionary it is handed is the
  version itself and so nothing else is evaluated with them;
- **never anywhere else**: not in a lambda, a record, a constructor, a field,
  a pattern, or a call to any other function.

A loop that passes keeps its name as its entry, `fill i n d = fill$tr
(dict_owner {}) i n d`, and its body moves to `fill$tr`, which hands the owner
to each of its own calls and to each twin it calls. An owner is never handed
out twice, so a finished loop's nodes are any later loop's foreign nodes, an
entry from inside the loop is a loop of its own, and a `Dict` handed to two
loops is copied by each where it changes. `GENG_TRANSIENT_CENSUS` writes each
function that calls itself and takes a `Dict`, and whether it was taken.

**What it does not take**, by this rule: a `Set` (`Set.set` wraps
`Dict.set`, and is not a twin; taken since §FL11), a loop that is a `let` in another function,
a `Dict` in a record or `Result` accumulator (§IP2's 32%), and an update
through a function of the program's own. Each is registered.

### FL10.5 · How it is held

- **`accept/dict-transient`**, on every target: nine rows, each a loop the
  pass takes beside the same work where every version also goes to a
  function `keep`, which the rule refuses; a row prints both digests (the
  count, a fold over every pair, and whether every key comes back in order and
  is found again) and whether they agree. `set` over scrambled keys, `update`
  removing some keys, `updateWithDefault`, `remove` of half and `set` again,
  all three in one time round, reads before the update, `Array.foldl` handed
  a lambda that sets, `Dict.union`, and one `Dict` handed to two loops, which
  must come back unchanged. Its loops are shallow enough for
  `geng-hs-nopasses`, which has no tail calls; it passes on all eleven
  targets, `geng-c-gc`'s collection every 250 allocations among them, which
  is what holds the barrier on a write into an old node.
- **`bench/memory/transient/shape.py`**, on node, node for node: the
  transient's trees and the persistent ones for the same work have the same
  colours, keys, values and shape, every one is a red-black tree, every node
  a transient made carries `$o` and no persistent one does, and a `Dict`
  handed to two loops is the same objects with the same fields afterwards.
- `accept/prim-coverage`'s `prims-unreachable` list (D337) gains the four
  `dict_` primitives: no function `core` exposes calls them, only the pass,
  and the goldens' passes are the BEAM's, which do not include it.
- The corpus passes on every target with both passes on (2,684 case-runs:
  2,273 pass, 42 known divergences, 360 skips; the nine failures of the first
  run were this case's, whose expected file was being rewritten).

### FL10.6 · What it reaches

`fold/build.py --variant all --census` and `fold/census.py`, the code `main`
reaches for the fold pass and every module for the transient:

| program | fold sites | opened | copied | copies reached | loops the transient takes |
|---|---:|---:|---:|---:|---|
| `map_sum` | 2 | 1 | 1 | 2 | `fill` |
| `word_count` | 2 | 2 | 0 | 2 | `Work`'s copy of `foldlHelp`, the fold that counts |
| `cache` | 1 | 0 | 1 | 1 | `build`, `churn` |
| `undo` | 0 | | | | none of its own: `edit`'s `Dict` goes into the history |
| `records` | 1 | 1 | 0 | 1 | none of its own |
| `self` | 78 | 65 | 13 | 80 | 38, among them 13 copies in `Geng.C.Low` and 9 in `Geng.Core.Link` |
| `fmt` | 114 | 112 | 2 | 109 | 9, two of its own in `Compiler.Dependencies` |

Every program's count includes `core`'s own copies its packages make (`Dict`'s
union, `Json.Decode`, `Log`, `Os.Env`, `Task.Context`), whether `main` reaches
them or not. Of the self-compile's sites, the ones the prototype copied are
opened where the wrapper is small, which is all of `Array.foldl`'s.

### FL10.7 · What the code grows by

Against the same compiler with neither pass (`--variant base`):

| | C KB | | | text KB | | | JS KB | | |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| | base | fold | both | base | fold | both | base | fold | both |
| `map_sum` | 81 | 72 | 69 | 54 | 53 | 52 | 49 | 49 | 50 |
| `word_count` | 168 | 167 | 159 | 60 | 60 | 58 | 65 | 66 | 65 |
| `cache` | 144 | 139 | 129 | 57 | 56 | 55 | 58 | 58 | 58 |
| `self` | 10,988 | 11,186 | 11,264 | 799 | 773 | 775 | 866 | 923 | 951 |
| `fmt` | 16,796 | 17,456 | 17,456 | 1,221 | 1,168 | 1,168 | 1,270 | 1,384 | 1,384 |

- **The JavaScript grows 9.8% and 9.0%** in the two large programs, as the
  prototype's four folds did (8.8% and 10.5%, §FL4): opening the wrappers
  (D581) took `foldl`'s copies away, and what is left is the loops copied
  once per lambda, which is the pass. The transient adds 3% to the
  self-compile's (the twins and the loops' entries) and nothing to `geng
  fmt`'s.
- **Natively the binary's text shrinks** 3.0% and 4.3%: a copied loop opens
  its lambda and the inliner opens what is left of it. The emitted C grows
  2.5% and 3.9%.

### FL10.8 · What it saves

`./run.py time --runs 5`, best of five by wall time, every answer held to
node's. `base` is the compiler with neither pass, `fold` with the fold pass
alone, `both` the defaults; `old` is the programs as the compiler before this
work built them.

| s | node, old | node, base | node, fold | node, both | old | base | fold | both |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `map_sum` | 1.47 | 1.48 | 1.47 | **1.20** | 0.99 | 0.95 | 0.93 | **0.61** |
| `word_count` | 2.59 | 2.56 | 2.58 | **2.15** | 1.07 | 1.08 | 1.12 | **0.76** |
| `cache` | 4.24 | 4.24 | 4.19 | **1.91** | 2.25 | 2.34 | 2.22 | **0.88** |
| `undo` | 3.27 | 3.24 | 3.24 | 3.27 | 1.47 | 1.47 | 1.47 | 1.47 |
| `records` | 1.23 | 1.25 | 1.18 | 1.17 | 0.54 | 0.54 | 0.55 | 0.53 |
| `self` | | 2.46 | 2.44 | 2.49 | | 0.84 | 0.84 | 0.83 |
| `fmt` | 4.27 | 4.26 | 4.21 | 4.18 | 1.24 | 1.25 | 1.20 | 1.21 |

- **The three `Dict` programs land where the hand-written transient did**
  (§IP3: 0.62, 0.72, 0.93 natively; 1.11, 2.12, 1.85 on node). `cache` peaks
  at 34 MB natively where it took 60, and 146 MB on node where it took 355;
  `map_sum`'s nursery collects 62 times where it collected 775.
- **The self-compile and `geng fmt` do not move.** The self-compile's `Dict`
  and `Set` bytes are 50 MB of its 2,911, 1.7%, where §IP9.1 counted 3% (its
  input is the C backend, which this work grew, so the totals are not the
  same program's); 25 MB of the 50 are the twins', first touches of trees
  the loops were handed. `geng fmt` makes no `Dict` worth counting. What they
  allocate is arrays and strings (§IP6).
- **The colour mask costs persistent `Dict` code about 3% natively** where it
  is most of the work: `cache` with neither pass is 2.32–2.34 s against
  2.26–2.27 for `old`, in two interleaved runs of seven, and `map_sum` 0.97
  against 0.98. §IP4 called its 3% within the spread; measured again it is
  not, and it is what a loop the pass does not take pays.
- `self`'s `old` columns are missing: its input is the stage the current
  build writes, which the old program cannot read. The `cycle-` programs are
  not among the seven and were not built in every variant.

### FL10.9 · Two shapes on node (D576's condition)

`bench/memory/transient/mixed.py`: persistent `Dict.get` of every key and
`Dict.foldl` over 200,000 keys, ten times each, best of seven, on a tree
whose every node a persistent loop made, one whose every node the transient
made, and a persistent tree half of whose paths a transient then copied.

| ms | `get`, together | `foldl`, together | `get`, alone | `foldl`, alone |
|---|---:|---:|---:|---:|
| persistent | 377.5 | 61.3 | 387.2 | 65.0 |
| transient | 144.7 | 33.3 | 237.9 | 40.3 |
| mixed | 193.9 | 58.8 | 283.1 | 58.6 |

"Together" is one process timing all three, so the code that reads them sees
both shapes; "alone" is a process per tree. **The second shape costs nothing
measurable**: persistent code reading persistent nodes is no slower beside the
other shape (377 against 387 ms). The transient's own trees read faster
still, which is where their nodes are rather than their shape: a loop that
writes in place leaves a tree allocated together, where a persistent one is
spread among the paths it copied away. D576 put `$o` on a transient's nodes
only once this was measured; it is.

### FL10.10 · What is left

- **`Set`**, a `let`-bound loop and a `Dict` in a record accumulator are not
  taken (§FL10.4); each is registered.
- **The colour mask's 3%** on persistent native code, registered with the
  loops the pass does not take as what would win it back.
- **The BEAM** runs the fold pass and not the transient, and was not measured
  here (`bench/memory` does not run there).


## FL11 · A `Set` the same way (D584)

Built 2026-10-05, the register's first item after §FL10.10: a loop that
threads a `Set` and keeps no old version of it now writes the `Set`'s tree in
place, as one that threads a `Dict` does. Measured on the machine of §FL1, as
§FL10 was.

- **D584 · `Set`'s twins are made by the pass, from `Set`'s own copies, by
  the rule** (§FL11.1). `core` gains nothing new: `Dict`'s twins stay
  unexposed, since an owner a program could name is one it could forge, and
  `Set` cannot call them from its source. A `Set` is a version as a `Dict` is.

### FL11.1 · The twins

A `Set` is `Set_gren_builtin (Dict a {})`, and `Set.set$s…`, as the
specializer copies it, is

    \key, $1 -> case $1 of Set_gren_builtin dict -> Set_gren_builtin (Dict.set$s… key {} dict)

where the specializer has also copied `Dict.setT$s…` beside the `Dict.set$s…`
it calls (§FL10.3). `Core.Pass.Transient` takes each copy of `Set`'s `set`,
`remove` and `toggle` and runs D583's rule over its body with the `Set`
parameter as the version, with two steps the rule did not have:

- **taking a `Set` apart**: `case v of Set_gren_builtin d -> b`, with `v` a
  version and `b` naming none of its names, makes `d` the version in `b`;
- **wrapping one**: `Set_gren_builtin x` is a version when `x` is.

Where the rule passes and an update was made a twin, the body is the twin,
`setT$s…`, `removeT$s…` or `toggleT$s…`, which takes the owner first; it is
added to `Set` before the loops are looked at, and a twin nothing calls is one
the linker drops. A loop's rule then treats `Set`'s three as updates with
those twins, and `member`, `count`, `isEmpty`, `first`, `last` and `toArray`
as readers, as it treats `Dict`'s. `Set`'s two steps are only reachable from
`Set`'s own code, which is the only place its constructor can be named.

`Set.toggle` was `Set_gren_builtin <| Dict.remove key dict`, which reaches
Core as `Basics.apL` handed a lambda, a use the rule refuses. It is written
`Set_gren_builtin (Dict.remove key dict)` now (`core`), the same function
without the closure.

### FL11.2 · How it is held

- **`accept/set-transient`**, on every target: seven rows in
  `accept/dict-transient`'s shape, each a loop the pass takes beside the same
  work where every version also goes to `keep`. `set` over scrambled values,
  `remove` of half and `set` again, `toggle`, reads by `member` and `count`
  before the update, `Array.foldl` handed a lambda that sets, a `Set String`,
  and one `Set` handed to two loops, which must come back unchanged. The
  expected output is stock Gren's. It passes on all eleven targets.
- **`bench/memory/transient/shape.py`** gains four `Set` rows and a shared
  `Set`, walked on node through the `Set`'s `Dict`: the transient's trees are
  the persistent ones node for node, every node of them carries `$o`, no
  persistent one does, and the shared base is the same objects afterwards.
- `GENG_TRANSIENT_CENSUS` lists a loop over a `Set` as it does one over a
  `Dict`. A line still says whether the loop was taken, not the parameter.

### FL11.3 · What it reaches

`fold/build.py --variant all --census`, against §FL10.6's census:

| program | newly taken |
|---|---|
| `self` | `Link.walkComponent`, `Set.fromArray`'s copy of `foldlHelp`, a fold in `Geng.C.Print` |
| `fmt` | `Set.fromArray`'s copy of `foldlHelp` |
| the other five | none |

`Set.fromArray` is `Array.foldl set empty`, which the fold pass copies for
`set` (§FL10.1) and which is now a loop the transient takes; it is why
`accept/eq-at-a-dict`, `inferred-constraint`, `inspect-annotated-arrays`,
`inspect-format` and `outbound-round-trip` moved in `core-golden`'s `mono`
goldens, which run native's passes. The self-compile's other `Set` loops are
refused (§FL11.4).

### FL11.4 · What it saves

`./run.py time --runs 5`, best of five by wall time, every answer held to
node's. `prev` is each program as §FL10's compiler built it (its
self-compile reading this one's stage, whose format did not change), `stock`
and `node` as this one does; `fold` is this compiler with the fold pass and
no transient. `seen` is new in `bench/memory/src`: 500,000 values set into a
`Set` and 3,000,000 toggles, as a graph walk's `seen` is.

| s | node, prev | node | prev | stock |
|---|---:|---:|---:|---:|
| `map_sum` | 1.18 | 1.18 | 0.61 | 0.61 |
| `word_count` | 2.15 | 2.15 | 0.75 | 0.74 |
| `cache` | 1.91 | 1.91 | 0.88 | 0.88 |
| `self` | 2.53 | 2.51 | 0.84 | 0.84 |
| `fmt` | 4.24 | 4.19 | 1.22 | 1.19 |
| `undo` | 3.25 | 3.31 | 1.49 | 1.48 |
| `records` | 1.19 | 1.22 | 0.56 | 0.54 |

| s | node, fold | node | fold | stock |
|---|---:|---:|---:|---:|
| `seen` | 6.31 | **4.29** | 3.08 | **1.90** |

- **A `Set` loop gains what a `Dict` loop did**: `seen` 3.08 to 1.90 s
  natively, its nursery promoting 69 MB where it promoted 993, and 6.31 to
  4.29 on node. The twins add 13 KB of C to it, 2 KB of text.
- **The seven programs do not move.** None has `Set` work worth counting:
  the self-compile's `Dict` and `Set` bytes were 1.7% of what it allocates
  (§FL10.8), and the loops taken here are a part of that.
- The self-compile's `Set` loops that are refused say what is next, and both
  are registered: `Link.walkFinish` reads `seen` in a lambda handed to
  `Array.keepIf` before it sets into it, and the rule refuses a lambda that
  names the version, since it cannot know the lambda is dropped; and
  `Link.walk` and `collectComponents` add to `seen` with `Set.union`, which is
  not an update, so its fold takes an owner of its own each time and copies
  `seen`'s paths again.

