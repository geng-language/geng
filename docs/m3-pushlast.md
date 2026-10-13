# M3 · An `Array` a loop only appends to, made a `Builder` by the compiler: a survey (D696)

Status: **survey, written 2026-10-12, before anything is built.** §SW41.7's
second step: D656 decided that a pass rewrites an accumulator a loop only
appends to into an `Array.Builder`, on every target, as a speedup held by sweep
probes and not a promise; D655 decided that native gets spare capacity for
`Array`, as D607 gave `String`, measured as part of this survey. `m3-array.md`
(D578) surveyed the same pass on 2026-10-05 and found its ceiling over the
self-compile and `geng fmt` to be 2%, and D585 left it out. Nine sweeps since
have found the shape in Geng's own code, quadratic, and it was fixed by hand
each time. So this survey asks a different question from §AR4's: not what the
pass saves on two programs, but **which of the mistakes people have actually
made it would have caught**, what it would have to follow to catch the rest,
and what D655 costs.

Every figure was measured on Linux 6.8.0, on an AMD Ryzen 7 8845HS (16
threads), natively under clang 21.1.8 at `-O2` with the nursery, on node
v22.23.2 and on the BEAM the sweep pins, with the fork at `a99105d8`, `core` at
`db87fb5` and this repository at `d19479b6`. Nothing in the fork or the
packages was changed. The census is a report the compiler writes,
`Core.Pass.ArrayCensus`, kept as `bench/pushlast/census.patch` against
`a99105d8` and never committed to the fork; `bench/pushlast/census.py` builds
with it and reads what it writes. As with the other surveys, these sections
stay as written when work lands below them.

Governing decisions: **D696** (this survey), **D656** (the pass, a speedup and
not a promise), **D655** (native spare capacity), **D583** (the `Dict`
transient's rule, which this pass would generalise), **D579** and **D581** (the
fold pass, whose copies are the loops a transient pass sees), **D585** (no
array pass, on §AR4's ceiling), **D518** (no writing in place on the BEAM), and
C7 (`m1b-arr-prim.md`: the `tr_` transient `Array.Builder` is, and "no
complexity contract from reuse").

---

## PL1 · What was asked, and what was found

| asked | found | § |
|---|---|---|
| What each shape costs today | **Every shape but the hand-written `Builder` is quadratic on every target, stock Gren's too.** At 256,000 elements a pushed loop takes 7.1–9.4 s natively and about 112 s on stock and Geng's node (where most series time out at 120 s), and the BEAM times out; the `Builder` takes 0.04–0.22 s. Natively `dict`, `record` and `result` cost more per step than a bare accumulator (19.8, 9.4 and 8.8 s against 7.6) | PL2 |
| Which loops in today's code a pass would take | **Of 1,427 loop parameters that hold an `Array`, in 28 programs** (the self-compile, `geng fmt` and every ported suite), 24 are a bare accumulator only grown at the end and threaded back, which D583's rule generalised takes, and 20 are a field of a record accumulator only grown the same way; 22 more bare ones are grown and also handed to something else, 18 thread a `Result` holding an array, and 32 are a local `let` loop the rule does not look at | PL3 |
| Which of the mistakes already fixed it would have caught | **About 8 of the 89 growth loops fixed by hand since §T21, D583's rule generalised; 18 with a record's field; 26 with `Ok` and `Just`.** 43 of the 89 are in a loop no Core pass sees as a loop: 23 `Parser.loop`s, whose state a backtracking `oneOf` may still hold, and 20 steps of a library's own fold, `gren-format-lib`'s `resultFoldl`. Four more were a `String.foldl`, which the fold pass does not copy | PL4 |
| What the pass would be | **A cost rule, not a safety rule**, as §AR7 read: a push through a header that was pushed through before copies first, so a wrong guess costs a copy and never a wrong answer, on every target; the BEAM's transient is persistent. What the rule must refuse is an accumulator handed on every step, where the pass would add a copy to the one it saves. A `popLast` is not a push: a pop and then a push writes a slot an older version still reads, so it needs D583's safety rule | PL5 |
| D655, native spare capacity | **Its premise does not hold.** A `String` was a view over a buffer before D607, so room past its end needed nothing new; a native `Array` is one flat block, its elements inline after an eight-byte header (R2, §NA22), so two versions of different lengths cannot share elements. Spare capacity needs `Array` to become a view: a representation change touching every read, the collector's scan, literals and the embedding ABI. Read from the code; not built or measured | PL6 |

---

## PL2 · What each shape costs today

`bench/sweep/probes/library/array-build`, a new probe: an `Array` of `size`
elements grown one at a time, each series a shape a loop grows one in.
`builder` is the control, `Array.Builder` written by hand, which is what the
pass would emit.

| series | the loop | what holds the array |
|---|---|---|
| `builder` | `Array.foldl` pushing into an `Array.Builder` | a `Builder` |
| `rec` | a top-level loop, `rec (i + 1) n (Array.pushLast (next i) acc)` | a bare parameter |
| `fold` | `Array.foldl (\i acc -> Array.pushLast (next i) acc) []` | a bare accumulator |
| `concat` | the same with `acc ++ [ next i ]` | a bare accumulator |
| `concat2` | `acc ++ [ next i, i ]`, half as many steps | a bare accumulator |
| `indexed` | `Array.indexedFoldl`, pushing | a bare accumulator |
| `read` | `Array.pushLast (next (i + Array.length acc)) acc` | a bare accumulator, read each step |
| `record` | `{ count = acc.count + 1, out = Array.pushLast (next i) acc.out }` | a record's field |
| `result` | `Result.map (\a -> Array.pushLast (next i) a) acc` from `Ok []` | inside `Ok`, pushed in a lambda |
| `local` | a `let`-bound loop, `go (i + 1) (Array.pushLast (next i) acc)` | a local loop's parameter |
| `dict` | `Dict.foldl (\k _ acc -> Array.pushLast (next k) acc) []` | the copy of `Dict.foldl` grows its own answer |
| `string` | `String.foldl (\c acc -> Array.pushLast … acc) []` | a primitive's fold, not copied |
| `front` | `Array.pushFirst (next i) acc` | a bare accumulator, grown at the front |
| `escape` | `rec`'s loop, the array handed to a function each step | a bare parameter that escapes |

`./sweep.py run --probe array-build` at d19479b6, the fork at a99105d8,
each run capped at 120 s
(`bench/sweep/results/2026-10-12-d19479b6-pl-array-build.tsv`), seconds:

| series | native 64,000 | node 64,000 | BEAM 64,000 | stock 64,000 | native 256,000 | node 256,000 | stock 256,000 | native 1,024,000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `builder` | 0.04 | 0.07 | 0.16 | 0.07 | 0.04 | 0.08 | 0.07 | 0.06 |
| `rec` | 0.53 | 7.81 | 13.18 | 7.34 | 7.64 | 119.88 | 111.88 | 115.63 |
| `fold` | 0.54 | 7.83 | 12.82 | 7.35 | 7.52 | timeout | 111.97 | 109.60 |
| `concat` | 0.53 | 7.84 | 12.96 | 7.90 | 7.67 | timeout | 119.73 | 115.49 |
| `concat2` | 0.28 | 3.95 | 6.70 | 3.95 | 3.75 | 59.96 | 60.22 | 53.51 |
| `indexed` | 0.52 | 7.82 | 12.98 | 7.35 | 7.31 | timeout | 111.73 | 105.66 |
| `read` | 0.52 | 7.92 | 12.83 | 7.28 | 7.55 | 119.96 | 111.83 | 105.68 |
| `record` | 0.69 | 7.80 | 12.83 | 7.33 | 9.38 | timeout | 112.29 | timeout |
| `result` | 0.74 | 7.82 | 13.01 | 7.35 | 8.77 | timeout | 112.63 | timeout |
| `local` | 0.53 | 7.91 | 12.91 | 7.33 | 8.02 | timeout | 112.72 | 113.70 |
| `dict` | 1.04 | 8.02 | 12.92 | 7.53 | 19.81 | timeout | timeout | timeout |
| `string` | 0.53 | 7.92 | 13.14 | 7.37 | 7.13 | timeout | 112.03 | 111.32 |
| `front` | 0.52 | 7.88 | 12.03 | 7.36 | 7.46 | timeout | 112.56 | 115.54 |
| `escape` | 0.53 | 7.89 | 12.90 | 7.39 | 7.67 | timeout | 112.21 | 108.51 |

The BEAM times out at 256,000 in every series but `builder` (0.22 s), and
`builder` at 1,024,000 is 0.12 s on node, 0.49 on the BEAM and 0.11 on stock.
Every growth series' slope is 1.9–2.1 from 64,000 on, on every target, and
`./sweep.py report` flags all 13 as `expect = "1"` failures, which is what the
probe is for: the series D697 builds the pass for are to stop being flagged,
and §PL8.6's split (D701) keeps the ones it is known to miss apart.

Natively a pushed loop is a fifteenth of node's time at 64,000, and at 1,024,000 it is about
2,000 times the `Builder`'s. Nothing about today's code is different between
shapes except the constant: `record`, `result` and `dict` allocate a record,
an `Ok` or a closure each step besides the copy.

**Why node is fifteen times native's time: the kernel, not the copy.**
Geng's `Array.pushLast` on JavaScript is `array.concat([ value ])`. V8 puts
an object over 128 KB, an array of more than about 16,380 small integers, in
its large-object space, where each one is a fresh `mmap` returned with
`munmap` when it dies; every 4 KB page of every copy is then a page fault the
kernel zeroes. `rec` at 64,000 on the sweep's node (v22.23.2), run under
`/usr/bin/time`: 8.14 s, of which 6.28 s is system time, and 3,825,267 minor
faults; natively 0.49 s, 0.04 s system, 3,711 faults, Boehm reusing its own
blocks. A plain JavaScript loop of `concat`s measures the same (8.04 s, 6.12
s system, 3,824,579 faults), and so does a hand-written copy loop (9.17 s), so
it is not `concat`'s. The cost per element copied steps at the threshold:
0.46 ns at 16,000 elements and 4.6 ns at 64,000, and `strace -c` counts 3,914
`mmap`s for the 3,616 copies above 16,384 elements in a run to 20,000 and 295
for a run to 16,000. What is left beside the kernel is 1.9 s of user time
against native's 0.45, not looked into.

So on node any persistent copy of an array of more than about 16,000 elements
costs a system call and a fault per 4 KB besides the copy: an `Array.set` or
`pushLast` on a large array as well as a loop. A `Builder` makes no such copy
(`builder` is 0.08 s at 256,000), which is the pass's whole effect here.

---

## PL3 · Which loops in today's code a pass would take

`Core.Pass.ArrayCensus` runs where `Core.Pass.Transient` does, after the fold
pass, so the copies the fold pass makes of `core`'s six folds are loops like
any other. For every top-level function that calls itself, every use of its
own name a saturated call outside a lambda (D583's loop), and every parameter
whose type holds an `Array` — bare, a record's field, inside `Result`, `Maybe`
or another constructor — it writes each place the parameter, or a name a `let`
derives from it, is used, with what holds it out to where its value goes: a
`let`, the loop's own call, the result, a lambda. It also lists every local
`let` loop with such a parameter. `census.py build` builds the self-compile,
`geng fmt` and every ported suite of `harness/suites.py` with it (28 programs;
every suite still passes), and `census.py report` takes each loop once,
however many programs hold it, and sorts each parameter by what the loop does
with the array:

| how it is held | what the loop does with it | parameters |
|---|---|---:|
| bare | never grown: an array the loop reads, the fold's own input among them | 1,171 |
| record | no array field grown | 99 |
| `Dict` holding arrays | (not this pass's) | 48 |
| bare | **grown at the end, threaded back, otherwise only read: D583's rule generalised takes it** | **24** |
| bare | grown, and also handed to something else | 22 |
| record | **an array field grown at the end, field for field, the record otherwise only read and threaded** | **20** |
| `Result` | threaded inside `Result` | 18 |
| record | an array field grown, and also used otherwise | 6 |
| local `let` loop | not classified | 32 |

The counts are of distinct loops after the fold pass's copies, so one source
fold that two programs copy at different types can count twice; by source
site the 24 are 16 loops and the 20 are 18. The census follows a version only
through names: the copy of `Dict.foldl`, which grows its own recursive call's
answer (`set k v (foldl acc left)` in D583's words), is counted as not grown,
though D583's rule takes it.

**What the rule would take today**, by source site: `Compiler.Dependencies`'
`wanted`, `Geng.Core.Link`'s `collectComponents` and `walkComponent`,
`Protobuf.Encode`'s message fold and `Protobuf.Wire.bytes32`, `Geng.C.Low`'s
and `Geng.C.Print`'s folds, `Cli.PrettyPrinter.splitByLengthHelper` (and its
copy in `gren-argparse`), `UnifiedDiff`'s `foldr`, three of
`gren-unit-node`'s folds, and `gren-format-lib`'s `mergeTallies` and one of
`SortSymbols`' folds, and a fold in `core`'s own tests. **With a record's field as
well**: `core`'s `Math.Fdlibm` (in every program), `Test.Runner.String.Format`,
`Geng.C.Low`'s case arms, `Geng.Core.Wire.typeKeys` and `buildTypes`'
`list`, two of `UnifiedDiff`'s, and ten of `gren-format-lib`'s
(`DecisionTrace`'s two, `PredicateAgreement`, `Comments`, `SortSymbols`,
`Box`, `CommentBox`, `FlowAssembly`, two of `MakeRenderBox`), and
`gren-format`'s `RemoveUnusedImports`.

**What it would refuse, and why**:

- **Handed on each step** (22 bare): `Json.Decode.errorToStringHelp`'s path
  to `String.join`, `oneOfHelp`'s errors into a constructor,
  `Math.Fdlibm.distill`'s into a record, `Protobuf.Wire.bytes64`'s to
  `bytes32`, `gren-toml`'s `Table.descendHelp` and `updateHelp` to `join`.
  Each step reads the whole array through a function the rule cannot see
  into, so a transient there would be copied out each step as well as pushed.
- **Popped and pushed again** (`DecisionTrace`, `FlowAssembly`,
  `NodeClassify`): the comment glue of §PL4, `Array.popLast` then a push of
  the changed last element. §PL5 says why that is a different rule.
- **Inside `Result`** (18): folds whose accumulator is a `Result`
  (`Geng.C.Low`, `Geng.C.Build`, `Geng.Core.Wire`, `MakeRenderBox`,
  `gren-toml`'s `Decode` and `Table`). The census does not follow a
  version into `Ok`; where the step grows it through the lambda `Result.map`
  or `andThen` applies, it is §AR3's wall, a version read inside a lambda a
  known function applies once.

None of these was measured at size; §PL7 lists the ones whose length grows
with the input.

## PL4 · Which of the mistakes already fixed it would have caught

The census says what the pass would do with the code as it stands, after
§T21, §T24, §SW14, D591–D594, D647–D648, D661–D662 and D665–D680 rewrote
every growth loop a sweep found. The better test of a pass meant to catch a
mistake is the mistakes. Every one of those fixes, recovered from the
repositories' history with its code before the fix: about 89 loops in four
repositories (`core` 12, `compiler-common` 24 loops in 20 rows, `gren-format-lib`
46, this repository's packages 10), each sorted by what a pass would need to
take it. A rule takes a loop when the loop is one D583's rule sees, a
top-level loop or a copy of one of `core`'s six folds, and the array is grown
at the end and otherwise only read:

| what the pass follows | loops it would have caught | which |
|---|---:|---|
| **A: a bare accumulator** (D583's rule, generalised) | **8** | `Dict.keys`, `values`, `merge`, `Inspect` (D168); `BoxOps.stackWithBlanks` (D680); `Geng.C.Print`'s two `Dict.foldl`s (D662); `Os.Path.split` |
| **B: A, and a record accumulator's field** | **+10 = 18** | `Array.partition` (§SW14); `lowerChildren`, `segmentsBrokenAtArrow` (D591); `insertCommentIntoSubtree`, `splitAt`, `contiguousComments` (D665, D666); `binopForceVertical`, `groupBinopByPrecedence`, `assembleBinopBox` (D674); `movePipelineStepTrailers`, which reads `Array.length` (D674) |
| **C: B, and an array or record inside `Ok` or `Just`, through the lambda `Result.map` or `andThen` applies** | **+8 = 26** | `Box.allBy` (D591); `inlineBinopBox` (D674); `Wire.each`, which reads `Array.length` (D647); `Emit.collect`, `Build.collect` (D661); `assembleFlowImpl`'s `curRow` and `measures` (D675); `binopChainIndentedLines` (D674) |
| D: C, and the fold pass opening `String.foldl` | +4 = 30 | `String.toArray`, `String.words` (D163); `Print.utf8`, `Erl.binary` (D648) |
| **not reachable by a Core pass** | **43** | 23 `Parser.loop`s (D594's 20 rows, §SW14's three `sequenceEnd*`), whose state is a closure's and which a backtracking `oneOf` may still hold; 20 steps of `gren-format-lib`'s `resultFoldl` (D591, D674, D679), a library's own fold the fold pass does not copy |
| other shapes | 16 | a `popLast` then a push (5: `splitAtArrows`, `pairInlineComments`, `assembleFlowImpl`'s `rows`, the two `when` and union renderers); `pushFirst` or a prepend (4: `Task.sequence`, `leadingFor`, `peelOwnLineTrailingRun`, `Box.stack1`); a record the recursion returns (2: `flattenPipeline`, `flattenBinop`); `Box.andThen`'s `++` of two halves; `Protobuf.Decode`'s repeated fields, behind the message's closures (2); a local loop (`insertAmongChildren`'s `helper`); `String.graphemes`' own helper fold |

**A pass of D583's rule would have caught one mistake in eleven.** With a
record's field it is one in five, and with `Ok` and `Just` three in ten. Half
of the mistakes were made in a loop no Core pass sees: a `Parser.loop` step is
a function a combinator calls, and §AR13 found that its push had to move
behind the token that selects it to be linear even by hand. And
`resultFoldl`'s 20 folders are one library helper written once and called 20
times; one fix to the helper (D679's `traverseResult`) fixed them all.

## PL5 · What the pass would be

What reading the code says; nothing is built.

- **Where.** In `Core.Pass.Transient`, beside D583's rule, after the fold
  pass and before `mono`: the same loops, the same "version" walk, with a
  table per collection of which calls grow it and which only read it. For
  `Array`: `Array.pushLast` (the array second), `++` on arrays (the instance's
  `append`, the array first), `Array.append` (second) and `Array.prepend`
  (first) grow it at the end; `length`, `get`, `first`, `last`, `isEmpty`,
  `member` and the folds read it.
- **What it writes.** The loop's copy takes an `Array.Transient` in the
  array's place; a growth is `T.push` or a twin of `Builder.append`, a read is
  `T.length`, `T.get` or a small twin in `core` over them (`get` with its
  bounds, `last`), and every place the array leaves the loop, its result
  among them, is `tr_to_array`. The entry hands the copy `tr_from_array` of
  the array it was given. No primitive is new.
- **Correct whatever it gets wrong.** §AR7, checked again on all three
  backends: natively `geng_transient_writable` and on JavaScript
  `_ArrayPrim_trOwn` copy before writing through a header that has been
  written through or handed out, and `tr_to_array` of such a header copies;
  on the BEAM a transient is `{geng_tr, Live, Array}` over Erlang's
  persistent `array`, so nothing is ever shared. **The rule is about cost,
  not safety**, unlike D583's: a version the rule wrongly takes for dead costs
  a copy.
- **What it must refuse.** An array handed whole to something each step (the
  `escape` series, §PL3's 22) would be made an array each step, a copy, and
  then pushed through an escaped header, another: two copies where there was
  one. D583's rule refuses it already, and the generalised rule keeps that.
- **Not `popLast`.** A pop answers a header with a smaller length over the
  same buffer, and the push after it writes a slot every older version still
  reads: `tr_set`'s case, which §AR7 set apart. A pass that takes the glue
  shape (popLast, change, push back) needs D583's safety rule, linearity of
  the version, not the cost rule. It is 5 of the 89 fixed loops and 4 of
  today's refused ones.
- **The BEAM.** D656 says every target. The transient there is persistent, so
  the pass needs no rule of D518's: a push is `array:set`, O(log n), where
  `Array.pushLast` copies a tuple: 13 s at 64,000 and a timeout at 256,000
  in every growth series, where `builder` takes 0.16 and 0.22 s (§PL2).
- **What B and C add.** B rewrites the type of a record accumulator's field
  in the loop's copy, so every read of the record reads that field through
  `tr_to_array` unless it is the grown field's own growth or read; C is
  §FL11.4's registered item, a version read in a lambda a known function
  applies once, `Result.map` and `andThen` opened where they are called.
  Each is the `Dict` transient's registered wall as well, so building one
  serves both.

## PL6 · D655: spare capacity is a representation change natively

D655 decided that native gets spare capacity for `Array` "as D607 gave
`String`". D607 was small because a native `String` was already a view: a
`geng_bytes` struct with `data`, `length` and the block it lives in, over a
buffer with `used` and room, so `++` could write past the end of the left
operand when it ended where the buffer's written bytes end, and every older
string, a view of fewer bytes, was unchanged.

A native `Array` is not a view. `geng_array` (`geng.h`) is the block itself:
`length`, the element's `size` and `pointers`, then the elements, inline
(R2, C7, §NA22). An array value is a pointer to that block, and its length is
in the block, so an append cannot answer a second value of greater length
over the same elements: there is one header, and the older version is it.
Spare capacity natively needs an `Array` value to become a header pointing
into a buffer, as a `Builder` already is:

- **every read** of an element or the length goes through one more load, in
  every loop `Geng.C.Low` emits over an array;
- **the collector**: the nursery's scan, promotion and D600's remembered
  slots walk an array's elements in place today, and would walk a buffer
  shared by several headers, each live only to its own length;
- **literals**, emitted as static blocks, and **the embedding ABI**
  (`m3-embed.md`), which hands a host an array as the block;
- **memory**: a header of 16 bytes or more for every array, beside the
  block.

None of this was built or measured: the read cost is a question for a
prototype, and on the program shapes §NA22 chose the flat block for. What it
would buy is the shapes no pass reaches (§PL4's 43 and 16), linearly,
natively only: the asymmetry C7 warned of, which D656 accepted on the
understanding that it was D607's size. On JavaScript a Geng `Array` is a
JavaScript array, whose length is its own, and the same idea is not open at
all; on the BEAM a tuple is the same.

## PL7 · What was not measured, and what it leaves

- **A pass.** Nothing in the compiler was built; PL2's `builder` series is
  what the pass would emit, written by hand.
- **D655's representation**, §PL6: neither its read cost nor its memory.
- **The census's loops at size.** It says where the shapes are, not what
  they cost. The ones whose length grows with the input, found while
  recovering §PL4's history and not timed: `Wire.allOk` (43 callers in the
  encoder, `Wire.each`'s old shape), `Wire.typeKeys` and `buildTypes`,
  `Link.walkFinish` and `walkComponent` (whose explicit stack, all n
  definitions at the start, is copied each step), the fork's `.proto` lexer
  and parser, `Geng.Beam.Emit.module_`'s folds, `Geng.C.Low`'s case arms
  (with an `Array.any` over them per arm: a `when` of 64,000 branches, §SW41's
  shape, was never built natively), the generated decoders' push of each
  unknown field, `gren-toml`'s `expressions` loop, and
  `MakeRenderBox.commentBracketListBox` and comment placement in
  `gren-format-lib`.
- **`core`'s `String.Parser.loop` documentation** shows the push in the
  step's `succeed` that §AR13 and §SW14 had to take out of every parser.

## PL8 · For Gilbert

1. **Which rule to build.** A catches one fixed mistake in eleven, B one in
   five, C three in ten (§PL4); today's code has 16 loops for A and 18 more
   for B (§PL3). *Leaning: build A and B together, on every target, held by
   `array-build`'s series; C after, as the `Dict` transient's registered item
   too.*
2. **The half no Core pass reaches.** `Parser.loop` and a library's own fold
   are where most of the mistakes were. *Leaning: no pass; §SW41.7's step 4,
   the warning where an accumulator grows in a loop the pass did not rewrite,
   is the answer there, and `String.Parser.loop`'s documentation is fixed to
   show the push behind its token.*
3. **D655.** Its premise, D607's size, does not hold (§PL6). *Leaning:
   withdraw it. Native keeps the flat array, and the pass, which runs natively
   too, keeps the three targets alike: what it misses is quadratic on each,
   which is what C7 and D656 ask the probes to show.*
4. **`popLast`.** 5 of the fixed loops and 4 of today's glue a changed last
   element back. *Leaning: register a transient `popLast` under D583's safety
   rule, after A and B.*
5. **The sites of §PL7 that grow with input.** *Leaning: register them, each
   to be measured at size before it is changed, as §SW30 measured its own.*
6. **`array-build`** joins the sweep's `library` family with this survey.
   *Leaning: when the pass is built, split it: the series the pass must make
   linear stay in `array-build`, `expect = "1"`, and the ones it is known not
   to (`local`, `string`, `front`, `escape`) move to an `array-build-missed`
   with `expect = "2"`, so a change in either is a flag.*

## PL9 · Gilbert's answers

Given 2026-10-12, to five of §PL8's six; the second is open.

- **D697** (§PL8.1): the pass takes rules A and B — an `Array` parameter only
  appended to and passed back, bare or as a record's field — on every target,
  held by `array-build`'s series. C, an array under `Ok` or `Just`, comes
  after, with the `Dict` transient's registered item.
- **§PL8.2 is open.** Gilbert wants to see what the `Parser.loop` and
  library-fold cases look like, and which approaches could cover them, before
  deciding; §SW41.7's step 4 warning is not yet taken as the answer.
- **D698** (§PL8.3): D655 is withdrawn. Native keeps the flat `Array`; the
  pass is what makes the three targets linear alike.
- **D699** (§PL8.4): a transient `popLast` is registered, under D583's
  safety rule (version linearity) rather than the push-only cost rule, to
  follow A and B.
- **D700** (§PL8.5): §PL7's sites that grow with input are registered, each
  to be measured at size before it is changed.
- **D701** (§PL8.6): when the pass is built, `array-build` is split: the
  series it must make linear stay there with `expect = "1"`, and `local`,
  `string`, `front` and `escape` move to `array-build-missed` with
  `expect = "2"`.

## PL10 · Draft for §PL8.2: what the loops no pass reaches look like, and what could cover them

*A draft for Gilbert's review on 2026-10-13; nothing here is decided, built or
measured beyond what §PL2–§PL4 measured. Where a claim is from reading the
code, it says so.*

§PL4's last rows are 43 fixed loops no Core pass sees (23 `Parser.loop`
steps, 20 `resultFoldl` folders) and 4 more (D) that the fold pass would
reach only if it opened `String.foldl`. They are three shapes.

### PL10.1 · A `Parser.loop` step

D594's `Pattern.recordInnerLoop` (compiler-common before `841f6e8`):

```gren
recordInnerLoop : Array AST.PRecordField -> Parser Context Error (Parser.Step (Array AST.PRecordField) (Array AST.PRecordField))
recordInnerLoop acc =
    Parser.oneOf
        [ Parser.succeed (Parser.Done acc)
            |> Parser.skip (Parser.chompChar '}' (ExpectedChar '}'))
        , ... lowerCaseVariable ...
            |> Parser.andThen
                (\field ->
                    Parser.oneOf
                        [ Parser.succeed (Parser.Done <| Array.pushLast { field = field, pattern = Nothing } acc)
                            |> Parser.skip (Parser.chompChar '}' (ExpectedChar '}'))
                        , Parser.succeed (Parser.Loop <| Array.pushLast { field = field, pattern = Nothing } acc)
                            |> Parser.skip (Parser.chompChar ',' (ExpectedChar ','))
                        , ...
```

and after:

```gren
                        [ Parser.chompChar '}' (ExpectedChar '}')
                            |> Parser.map (\_ -> Parser.Done <| Builder.toArray <| Builder.pushLast { field = field, pattern = Nothing } acc)
                        , Parser.chompChar ',' (ExpectedChar ',')
                            |> Parser.map (\_ -> Parser.Loop <| Builder.pushLast { field = field, pattern = Nothing } acc)
```

What makes it hard for a compiler, read from `core`'s
`String.Parser.Advanced.loop`:

- **The loop is `loopHelp`, in `core`, and the step is a closure it is
  handed.** `loopHelp p state callback s0` calls `callback state`, which
  builds a `Parser` (a closure over `acc`), runs it on `s0`, and recurses on
  the `Loop newState` it answers. The array goes into a closure, through a
  `oneOf` list, out through `PStep`'s `Good` record and a `Step`
  constructor, and back. `loopHelp` is FoldSpec's shape (a loop that hands
  its function parameter back to itself), so it could be copied per step
  function. The array would then still be several closures deep: rule C and
  then some.
- **Two versions from one.** `oneOf`'s list is built eagerly, so
  `succeed (Loop (pushLast x acc))` in two alternatives pushes onto `acc`
  twice, once per alternative, whichever matches. The version is not
  linear, so neither the cost rule nor D583's would take it. §AR13 found
  that even by hand, with a `Builder`, it had to move each push behind the
  token that picks its branch, or the second push copied.
- **Spare capacity (D655, withdrawn by D698) would not have saved it
  either.** By the same reading, the first eager push would claim the room
  past the end and the second would copy. Which alternative the parse took
  decides whether the survivor is the copy. Only the pushes behind a token
  make it linear on any representation.

Approaches, roughly from cheapest:

1. **Fix what teaches it.** `String.Parser.loop`'s documentation shows
   `succeed (\stmt -> Loop (Array.pushLast stmt stmts))` (§PL7). Show a
   `Builder` with each push behind its token. Cheap, and it is the example
   every user copies.
2. **Combinators that collect, so the user does not thread an array.**
   `core` already has `sequence`, whose `sequenceEnd*` loops were three of
   the 23 and keep a `Builder` now. Add something like
   `many : Parser c x a -> Parser c x (Array a)`, and a `loop` variant whose
   step answers an item to add instead of the whole state, with the `Builder`
   inside `core`. That covers the plain collecting loops: most of D594's 20
   rows by eye, not counted. It does not cover a step that reads its
   collection or keeps other state beside it (`argOrOperatorLoop`'s record).
3. **The step 4 warning (§SW41.7), aimed at this shape.** A function whose
   `Array` parameter is grown and handed back inside a `Step`, `Ok` or record
   it returns, and which no pass rewrote. That is syntactic enough to find
   without seeing the loop. Its false-positive rate on today's code is not
   measured, and the census (§PL3) could be extended to count it. The eager
   push in two alternatives is a second, narrower warning: a push inside
   `succeed`'s argument in a `oneOf` alternative.
4. **Float-in, then the pass (step 4's first half, then rule C and more).**
   Moving a pure `succeed` argument behind the token is the move §AR13 made
   by hand, and it changes only when a crash would happen. After it, a copied
   `loopHelp` with the step inlined would leave the array inside a `Parser`
   closure that is built and applied in the same step. Reaching it needs
   closures applied once to be opened, a general inliner's job more than
   Transient's. This is the most work, and its reach is not estimated.

### PL10.2 · A library's own fold

`gren-format-lib`'s `Formatter.Results.resultFoldl`, written once and called
by 20 folders:

```gren
resultFoldl : (i -> a -> Result e a) -> a -> Array i -> Result e a
resultFoldl callback initialAcc items =
    Array.foldl (\item acc -> acc |> Result.andThen (callback item)) (Ok initialAcc) items

folderInsertRecordField : Src.RecordField -> Array LPNode -> Result String (Array LPNode)
folderInsertRecordField field accNodes =
    ... |> Result.map (\valueNodes -> ... Array.pushLast container accNodes)

resultFoldl folderInsertRecordField [] fieldArray
```

D679 fixed all 20 at once: each folder answers only what it adds, and
`traverseResult` / `resultConcatMap` collect it into a `Builder`.

What a compiler would need, read from FoldSpec's header:

- **FoldSpec's wrapper rule does not take `resultFoldl`.** A wrapper hands
  its own function parameter to a fold. `resultFoldl` hands it a lambda
  that closes over `callback`. Widening the rule to "a lambda that calls the
  wrapper's function parameter" would copy `foldlHelp` per folder.
- **The copy's accumulator is a `Result`**, so rule C (D697's later step).
- **The push is in the folder, a separate top-level function**, which gets
  the array as a parameter and returns it pushed under `Result.map`. Either
  FoldSpec inlines it (large bodies: `folderInsertRecordField` is ~60 lines)
  or the pass needs **interprocedural summaries**: "parameter 2 of this
  function is only grown at its end and handed back in `Ok`". Then the
  folder gets a copy that takes a transient. Neither exists, and the summary
  is new machinery.

Approaches:

1. **The library fix, as D679 did.** One helper, written once. The
   performance guide (`docs/user/performance.md`) already gives "a fold whose
   step only adds to the end" its linear rewrite. Make `resultConcatMap` /
   `traverseResult`-style helpers part of `core` (`Result`/`Array`), so a
   library has no reason to write its own `resultFoldl`.
2. **The step 4 warning, as in PL10.1.3.** `folderInsertRecordField`'s
   parameter is grown and handed back in `Ok`, and no pass rewrote it. It is
   the same check, and catches all 20 (by the shape; not run).
3. **Widened FoldSpec + rule C + summaries.** The full compiler route.
   Summaries would also reach §PL3's 22 `push+other` loops that hand the
   array to a helper each step, but not the ones that hand it to one that
   keeps it.

### PL10.3 · `String.foldl` (D, 4 loops)

`String.toArray`, `String.words`, `Print.utf8` and `Erl.binary` grew an
array in a `String.foldl` step. `String.foldl` is a primitive, so FoldSpec
does not copy it. **Approach:** give FoldSpec a template for it, a Geng loop
over the string's UTF-8 offsets with the primitive's step-decoding, or write
`String.foldl` itself in Geng over a code-point primitive. This is ordinary
D697 work and needs no new analysis, so it could ride with rule C.

### PL10.4 · What a decision could look like

A draft of the questions for the review, not a leaning yet:

- Is the cover for these the **library + warning** (PL10.1.1–3, PL10.2.1–2,
  cheap, no compiler analysis beyond a shape check), or should one
  **compiler route** be surveyed further (float-in + inlining for
  `Parser.loop`, or summaries for library folds)?
- If the warning: measure its false positives first, by extending §PL3's
  census to flag the shape across the 28 programs.
- Does `core` gain `many` / an item-answering `loop`, and a
  `traverseResult` / `concatMap`-with-`Result`? That is API for upstream as
  well, since stock Gren has the same quadratics.
- Does D (`String.foldl`) join D697's rule C step?
