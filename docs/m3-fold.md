# M3 · A loop copied for the function it is handed: a survey (D575)

Status: **survey, written 2026-10-04, before any pass is built.** This is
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
  the inliner runs, which on JavaScript it never does.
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

