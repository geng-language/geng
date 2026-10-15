# M3 · An `Array` a loop only appends to, made a `Builder` by the compiler: a survey (D696)

Status: **landed 2026-10-13 as `Array` as a slice, natively and on JavaScript (§PL15, D703, D709–D711), with D697's pass for the BEAM (§PL16) and rule C and D699 built (§PL17, D712, D713); the step-4 warning surveyed and §PL8.2 revisited, for Gilbert (§PL18); the whole line of inquiry summarized for Gilbert, with what could do a warning's job instead (§PL19, 2026-10-14); a growable `Array` on the BEAM surveyed and prototyped, D714 (§PL20, 2026-10-14), and landed with Gilbert's answers, D715–D721 (§PL21, the same day); `Builder` as the tree with a focus, D605's rest and the library fix, D722–D724 (§PL22, the same day); the survey, written 2026-10-12, before anything is built; §PL11 (Elm's
`List`) and §PL12 (`Array` as a slice) added 2026-10-13; §PL13, the slice
built natively and the three choices compared (D702), the same day, with
Gilbert's answers D703–D708; §PL14, the slice in the JavaScript backend (D704),
the same day; §PL16, D697's pass built for the BEAM, the same day.** §SW41.7's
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

## PL11 · Elm's `List`, for comparison

*Added 2026-10-13. Read from `elm/core` 1.0.5's `List.elm` and `Array.elm`;
nothing in Elm was run.*

Gren replaced Elm's `List` with an `Array` over a JavaScript array. The
question is whether Elm authors fell into the same quadratic, and they could,
but in one shape and not in all of them:

| growth in Elm | per step | a loop of n |
|---|---|---|
| `x :: acc`, then one `List.reverse` | O(1) | linear |
| `List.map`, `foldr`, `range`, a recursion `f x :: go xs` | O(1) | linear |
| `acc ++ [ x ]` (`append xs ys = foldr cons ys xs` copies `xs`) | O(length acc) | **quadratic** |
| `List.length acc`, or an index into the list, in the loop | O(n) | **quadratic** |
| `Array.push x acc` (a 32-way trie with a tail of at most 32, copied) | about O(1) | linear |

So `acc ++ [ x ]` is Elm's `Array.pushLast`. It is a rarer mistake there for
three reasons. The cheap growth, `::`, is syntax and is how every list pattern
is written, so prepend-then-reverse is the idiom taught first. Most lists are
made by `map`, `filter`, `foldr` or `range`, never grown one element at a
time. And an Elm author who wants to append at the end and uses `Array` gets
the linear push.

Gren has neither cheap growth. `pushLast`, `pushFirst` and `++` all copy, so
no shape is linear to teach, which is §PL2's result: all 13 series quadratic.
Gren gave up both of Elm's cheap growths together, `List`'s prepend and the
trie's push.

Elm's own trap is a crash, not a slowdown. A recursion `f x :: go xs` over a
long list overflows the stack. `List.foldr` guards against it: after 500
levels of four elements (`ctr > 500`) it finishes with `foldl` over the
reversed rest, and `List.map` is that `foldr`. A user's own recursion has no
such guard. A flat `Array` walked by folds does not have this problem, which
matters to any proposal that answers §PL10 with a cons list.

What §PL10 takes from this: the cheap growth has to be the one an author
writes without thinking. If the pass (D697) makes `pushLast` cheap only in
the shapes it reaches, the shapes it misses are Elm's `acc ++ [ x ]`,
quadratic with nothing in the source to say so.

## PL12 · `Array` as a slice: a view over a buffer, as Go has it

*Added 2026-10-13, at Gilbert's request: §PL6 again, worked through instead of
listed. Nothing in the compiler or the runtimes was changed. The figures are
two stand-alone programs, `bench/pushlast/slice/slice.js` and `slice.c`, run
under a 4 GB cap on node v22.23.2 and clang 21.1.8 `-O2`. Where a claim comes
from reading code, it says so.*

### PL12.1 · Go's slice, and the rule Geng would add

A Go slice is a header of three words, `{ptr, len, cap}`, over a backing
array. `s[i:j]` makes a new header over the same array. `append(s, x)`
writes `x` at `ptr[len]` when `len < cap` and answers a header one longer;
otherwise it allocates a backing array about twice as large, copies, and
writes there. A loop `s = append(s, x)` is amortized O(1) per element.

Go's `append` is unsafe for a value that is shared. Two appends to the same
`s` both write `ptr[len]`, and the second overwrites what the first slice
already holds. Go programmers learn this as a bug. In a language whose values
do not change, it would be a wrong answer.

Geng's native `String` already has a solution (D607, §SW16): the buffer
records how far it has been written (`used`, and `front` at the other end). An
append writes in place only when the left operand **ends where the written
part ends**, so the first append from a version claims the room and a second
append from the same version finds `used` moved and copies. Every version made
before still sees only its own length, so none of them changes. **A Geng slice
is Go's slice plus that high-water mark:**

```
Array a  =  { data, length, buffer }        -- a header, as geng_bytes is
buffer   =  { front, used, capacity, items… }
```

- `pushLast x a`: if `a.data + a.length == buffer.items + buffer.used` and
  there is room, write `x` there, `used += 1`, and answer `{data, length + 1,
  buffer}`. Otherwise copy into a buffer with room, as `str_append` does.
- `pushFirst`: the same at `front`, which is D607's other half.
- `slice`, `dropFirst`, `takeFirst`: a new header over the same buffer, O(1)
  where today's `arr_slice` copies on both native and JavaScript (read from
  `geng_prim.h` and `Prim.hs`). A loop that walks an `Array` with `dropFirst`,
  the nearest thing to Elm's `x :: xs`, is quadratic today and would be linear.
- `set`: still a copy. A slot inside the written part may be read by another
  version, so a slice changes nothing for `set` or for C7's transient.

Natively there is only ever one thread running Geng code at a time (D495's
scheduler; D20's lock for an embedding host), so the claim needs no atomic
instruction, as `str_append` uses none today. A runtime with several Geng
threads would need the check and the `used += 1` to be one compare-and-swap.

### PL12.2 · What it would make linear

Every shape in which **no two versions are extended from the same version**
becomes amortized O(1) per push, whatever holds the array and wherever it
goes. The rule does not need to see the loop. That is the difference from the
pass (§PL5): the pass decides statically and refuses whatever it cannot prove,
while a slice checks each push at run time.

| | the pass, D697's A and B | a slice |
|---|---|---|
| `array-build`'s 13 series (§PL2) | `rec`, `fold`, `concat`, `concat2`, `indexed`, `read`, `record`; then `result` and `dict` with C | all 13, `front` because of the room at the front, and `escape` because a reader does not claim |
| §PL3's 22 arrays grown and also handed on | refused | linear, unless the function they are handed to extends them itself |
| §PL4's 89 loops fixed by hand | 18 (26 with C) | **80** by their shape; 6 not; 3 not read |

The 80, by the shape of each fix: all 30 of A–D; the 20 `resultFoldl` folders,
since the folder's push in `Result.map` is the only push on the version it
gets; 22 of the 23 `Parser.loop`s; the four `pushFirst` and prepend loops; the
two `Protobuf.Decode` repeated fields; `insertAmongChildren`'s local loop; and
`String.graphemes`' helper. This is from reading what each push is applied to,
not from running anything.

The 6 that stay quadratic:

- **The five that pop and push again** (§PL4's "other shapes"). `popLast`
  answers a header one shorter, which does not end where `used` does, so the
  push after it copies. Letting it write would overwrite a slot that the
  version before the pop still reads. This is the same reason D699 puts a
  transient `popLast` under D583's safety rule.
- **`Pattern.recordInnerLoop`**: the only one of the 23 parser loops in which a
  `oneOf` pushes onto the same `acc` eagerly in two alternatives (compiler-common
  `841f6e8`'s removed lines; every other loop pushes inside the lambda
  `succeed` applies to the parsed item, once per step). The first push claims
  the room and the second copies. Which version survives depends on the order
  of the alternatives in the source: in the first pair `Done` comes first, so
  `Loop`'s copy is the one kept, and the loop is quadratic. In the second pair
  `Loop` comes first and claims. That dependence on source order is the cost
  of deciding at run time. Measured with `slice.js slice-two`, two pushes from
  one version each step with the second one kept: **0.59 s at 16,000 and 19.7
  s at 64,000**, quadratic, and slower than today's `concat` (7.9 s at
  64,000), because each step's copy now also allocates the room it never
  uses.

The 3 not read are the two records the recursion returns (`flattenPipeline`,
`flattenBinop`) and `Box.andThen`'s `++` of two halves. A `++` whose left
operand ends at `used` writes the right one in place, as `str_append` does.

One further case still copies: a push on a path a parser then backtracks from,
followed by another alternative pushing onto the same version. The cost is
paid only on a failed path, so it is quadratic only if a path fails on every
step. It was not looked for.

### PL12.3 · What was measured

| run | today | slice |
|---|---:|---:|
| JS, push loop, 64,000 | 7.92 s (`concat`) | 0.0044 s |
| JS, push loop, 256,000 / 1,024,000 | §PL2: timeout / — | 0.0088 s / 0.032 s |
| JS, two pushes per step, 16,000 / 64,000 | — | 0.59 s / 19.7 s |
| JS, element 2 of 1,000,000 arrays of 4, random order, 20× | 2.57–2.58 s | 2.79–2.81 s (**+8–9%**) |
| JS, one array of 1,000,000 summed 100× | 0.068–0.072 s | 0.072–0.075 s (+0–10%, within noise) |
| C, element 2 of 1,000,000 arrays of 4, random order, 20× | 0.197–0.198 s | 0.273–0.276 s (**+39%**) |
| C, push loop, 256,000 / 1,024,000 | — | 0.008 s / 0.030 s |

The JS slice is an object `{buf, off, len}` over a JS array, with `buf.length`
as `used`, so a push is `buf.push(x)` and V8 grows the buffer itself. It
also avoids the large-object page faults of §PL2: no array is copied, so none
is freshly `mmap`ed. The C slice keeps a fresh array's items in the same block
as its header, as `geng_bytes` keeps a short string's bytes. The C push times
use `malloc`, so they are not Geng's. The sweep's own native `rec` is 0.53 s
at 64,000 and 7.64 s at 256,000 (§PL2).

The read rows are worst cases on purpose: many tiny arrays, read once each in
an order the cache cannot predict. In C the header grows from 8 bytes to 24,
so four `Int`s take 56 bytes instead of 40, and a read loads `data` before the
element. Summing one long array, which is what a loop over an array does, is
within noise on JS. Natively clang hoists `data` out of such a loop, so it was
not timed in C. **What the self-compile or `geng fmt` would pay was not
measured**, and that number decides the question.

### PL12.4 · What it would cost, per target

**Native** (read from `packages/c-backend`):

- **The representation.** `geng_array` becomes a header like `geng_bytes`
  (`length`, `data`, `buffer`, `block`), and a growable buffer gets D607's
  `front`, `used` and `capacity`. 14 primitives in `geng_prim.h` take or
  answer arrays (`arr_length`, `arr_slice`, `arr_append`, `arr_remove`,
  `arr_set_`, `arr_insert_`, the `tr_` family); `Geng.C.Print` touches the
  layout in three places (an element read, a length, a literal's fill), and
  `geng.c` and `geng_rt.c` about 40 lines between them, the collector's scan
  and the scheduler's slot arrays among them (grep counts).
- **The collector.** It already handles the hard part for bytes: the nursery
  moves `data` with whichever block it points into (D561), and interior
  pointers past 4 KB are handled by `block` (D521). What is new is that the
  buffer holds pointers: it is scanned up to `used`, so an element written by
  a version that is now dead is still reachable while any version of the
  buffer is live. An in-place push into an old buffer storing a young pointer
  is a remembered slot (D600), as a transient's push already is.
- **Retention.** A three-element `slice` of a million-element array keeps the
  million alive. This is Go's best-known slice leak, and it is a leak, the
  lesser failure, not a crash. Copying when a view would be less than a
  quarter of its buffer bounds the waste to four times and keeps a `dropFirst`
  loop amortized linear (the copies shrink geometrically). That threshold is
  a guess, not measured.
- **Literals** become a static header over a static block with `buffer` NULL,
  which cannot be extended, as a string literal is now.
- **The embedding ABI does not change.** §PL6 listed it as a cost, but `Array`
  is opaque to a host (`m3-embed.md`, the end of §EM18: "An `Array`, a `Dict`,
  `Bytes` and a `Set` stay opaque").
- **`Builder` and the transient.** A `Builder` would be a slice the code knows
  it alone holds, and `Builder.toArray` would hand over the header with no
  `geng_array_shrink`. The transient remains for `set`.

**JavaScript** (read from `Generate/CoreJS/Prim.hs` and the `Ext/*.js`
externs). §PL6 said the idea "is not open at all" on JavaScript, because a
Geng `Array` is a JavaScript array whose length is its own. That holds for
today's representation, not for a wrapper. A JS array cannot be the slice:
pushing onto a value someone else holds lengthens theirs. So a Geng `Array`
becomes either:

- **always a wrapper** `{buf, off, len}`. Measured above: +8–9% on scattered
  reads of tiny arrays, noise on a long loop, and one more object for every
  array (its size not measured). Every one of `Prim.hs`'s array primitives is
  rewritten (9 `_ArrayPrim_` helpers, used 22 times, and the inline `slice`, `concat`,
  `length` and index forms). The emitted code changes for array literals and
  array patterns. Every extern that takes or answers an array converts at the
  boundary: `Ext/Json.js` most of all (10 array sites), and 7 of node's 8
  extern files (about 30 sites, grep counts).
- **a JS array or a wrapper**, where a plain JS array is a slice of all of its
  buffer that may never be extended in place. Its first push copies it into a
  wrapper with room. Externs that build arrays keep handing out plain ones,
  but every read checks which it has, so read sites V8 sees as one shape
  become two. Not measured.

**The BEAM: not possible.** A tuple is written once (D518), and there is no
buffer to claim room in. The BEAM keeps its tuple and the pass, or would need
a different representation altogether (Erlang's `array`, which is what its
transient already is). §PL6 and C7's warning both stand: native and JS would
be linear on shapes where the BEAM is quadratic. D697's pass would still be
the BEAM's only cover, and natively and on JS it would save the check and a
header per push but no longer the copy.

### PL12.5 · What it leaves for Gilbert

Nothing here is decided. The questions this raises, as a draft:

1. **Does §PL12 change D698?** D698 withdrew D655 because it was not D607's
   size (§PL6). It is not, but by its shape it reaches 80 of the 89 fixed
   loops on the targets it covers, where the pass reaches 18 to 26. It would
   be most of §PL8.2's answer on native and JS, though not on the BEAM.
   *Leaning: the next step is a measurement, not a decision. Build the native
   representation as a prototype branch and time the self-compile and
   `geng fmt` against `a99105d8`. That number, and not the +39% micro case,
   says whether native can afford it.*
2. **JS's two forms.** Always a wrapper is simpler and measured at single
   digits on reads. The mixed form keeps externs free but makes every read
   check which form it has. *No leaning before the native number.*
3. **Retention.** Is a quarter-full copy rule acceptable as the answer to
   Go's slice leak, given that a leak is the lesser failure?
4. **The BEAM's asymmetry.** If native and JS become linear on every push
   that does not fork a version, the BEAM differs on more shapes than it does
   today. Does D656's "a speedup, not a promise" still describe it, or does
   the BEAM need its own survey (an `array`-backed `Array`)?

## PL13 · The slice built natively, and the three choices compared (D702)

*Added 2026-10-13, at Gilbert's request: §PL12.5's first leaning, a native
prototype timed on the self-compile and `geng fmt`, and then a comparison of
keeping Gren's `Array`, going back to Elm's `List`, and an `Array` as a
slice. Nothing in the fork or in `packages/c-backend` was committed; the
prototype is `bench/pushlast/slice/native/slice.patch`, and
`bench/pushlast/slice/native/run.py` builds and times it.*

### PL13.1 · What was built

**A runtime-only change.** §PL12.4 listed three places where `Geng.C.Print`
touches the layout, but it touches it through `geng_array_items`,
`geng_array_length` and `geng_array_alloc`, and so do the externs in `os` and
`log`. The emitted C is the same bytes under both runtimes, so `run.py`
compiles each program's C twice, as `bench/memory` compiles its variants:
`control`, the runtime at this commit, and `slice`, the same files with
`slice.patch` (276 lines over `geng.h`, `geng_prim.h`, `geng.c` and
`geng_rt.c`). Both keep the nursery and Boehm as `geng make` builds them.

`geng_array` gains a `form` byte and a `data` word, 16 bytes where it was 8:

| form | what it is | its items |
|---|---|---|
| exact | every array made by `geng_array_alloc` (a literal, `map`, a `Builder`'s `toArray`, `set`) | inline after the header, `data` pointing at them |
| view | `{header, block}`, 24 bytes: what an append or a slice answers | `length` of its block's, from `data` |
| buffer | a growable block, never a Geng value: `{header, front, used}` then `length` items of room | written from `front` up to `used` |

- **`arr_append`** (and so `pushLast`, `pushFirst`, `++`, `prepend`) is
  `str_append` for an array: `b` is written in place past `a`'s end when `a`'s
  block is a buffer and `a` ends where its `used` is, or `a` before `b` when
  `b` starts at its buffer's `front`; otherwise both are copied into a new
  buffer of twice the length, with room on the longer operand's side, as D607
  places it. A young pointer written into an old buffer goes through the
  write barrier, as a transient's push does.
- **`arr_slice`** (`slice`, `dropFirst`, `dropLast`, `takeFirst`,
  `takeLast`, `popFirst`, `popLast`) answers a view, O(1), unless the result
  is 16 bytes or less of items or under a quarter of its block's length; then
  it copies, as before. The quarter is §PL12.4's retention bound, and it keeps
  a `dropFirst` walk linear, the copies shrinking geometrically.
- **The nursery** sizes an object by its form, moves an exact array's or a
  buffer's `data` with it, moves a view's `data` with its block when the block
  moves, and scans a buffer only from `front` to `used`, so its room is never
  read and need not be zeroed. A view of 64 bytes of items or fewer over a
  young block is promoted as an exact array of its own, as D612 promotes a
  short string, and leaves the block behind. A buffer is promoted whole, room
  and all, so that a long push loop keeps writing in place across minor
  collections.
- **Unchanged:** `set`, `insert`, `remove` and the transient still copy into
  an exact array; `tr_from_array` of a view copies, as it copied an escaped
  buffer. The embedding boundary, the scheduler's own arrays and the `os` and
  `log` externs needed nothing.

### PL13.2 · The self-compile and `geng fmt`

`run.py time --runs 10`, run twice, best of ten by wall time each; the inner
time is each driver's own clock (`bench/native-self`, `bench/native-fmt`);
the fork at `a99105d8`, this repository at `c4cec430`:

| | control | slice | |
|---|---:|---:|---|
| self-compile, inner | 0.81, 0.82 s | 0.81, 0.81 s | **no change** |
| self-compile, peak RSS | 181 MB | 188 MB | +4% |
| self-compile, minor collections / promoted | 585 / 101 MB | 570 / 104 MB | |
| `geng fmt`, inner | 1.44, 1.45 s | 1.46, 1.46 s | **+1–2%** |
| `geng fmt`, peak RSS | 61–62 MB | 62 MB | no change |
| `geng fmt`, minor collections / promoted | 1,789 / 189 MB | 1,833 / 205 MB | +2.5% allocated, +8% promoted |

Every answer is the control's: the self-compile's C byte for byte, and
`geng fmt`'s output. **This is the number §PL12.5 said decides whether native
can afford it, and it can**: the extra load in every element read, which
cost 39% in `slice.c`'s worst case, is lost in what these programs do. The
self-compile's arrays are tens to hundreds of elements (§AR4), read in loops
where the compiler keeps `data` in a register. `geng fmt` allocates 2.5%
more: each append makes a view and a buffer of twice the length where it made
one exact array, and it appends more than the self-compile does.

### PL13.3 · The shapes

`run.py probe`: `array-build`'s series (§PL2) and `Shapes.geng`'s, under both
runtimes, one run each, seconds and peak MB; a variant stops after a run past
5 s. `—` is not run.

| series | control 64,000 | control 256,000 | slice 64,000 | slice 256,000 | slice 1,024,000 | slice 4,096,000 | MB at 256,000, control / slice | MB at 4,096,000, slice |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `builder` | 0.023 | 0.025 | 0.025 | 0.029 | 0.034 | 0.090 | 12 / 12 | 56 |
| `rec` | 0.516 | 7.975 | 0.037 | 0.028 | 0.050 | 0.132 | 26 / 13 | 69 |
| `fold` | 0.549 | 7.998 | 0.023 | 0.041 | 0.050 | 0.134 | 25 / 13 | 74 |
| `concat` | 0.552 | 7.642 | 0.030 | 0.037 | 0.044 | 0.129 | 26 / 13 | 69 |
| `concat2` | 0.292 | 3.903 | 0.030 | 0.032 | 0.056 | 0.115 | 20 / 13 | 80 |
| `indexed` | 0.527 | 7.707 | 0.029 | 0.031 | 0.049 | 0.132 | 26 / 13 | 72 |
| `read` | 0.568 | 7.709 | 0.024 | 0.033 | 0.050 | 0.126 | 26 / 13 | 66 |
| `record` | 0.733 | 10.298 | 0.020 | 0.030 | 0.050 | 0.137 | 41 / 13 | 66 |
| `result` | 0.755 | 9.521 | 0.027 | 0.040 | 0.048 | 0.130 | 40 / 13 | 69 |
| `local` | 0.518 | 7.882 | 0.025 | 0.039 | 0.055 | 0.122 | 26 / 13 | 69 |
| `dict` | 1.060 | 20.515 | 0.036 | 0.081 | 0.242 | 0.979 | 59 / 22 | 210 |
| `string` | 0.527 | 7.622 | 0.027 | 0.031 | 0.048 | 0.126 | 26 / 14 | 74 |
| `front` | 0.528 | 7.306 | 0.024 | 0.043 | 0.048 | 0.114 | 26 / 13 | 69 |
| `escape` | 0.536 | 7.591 | 0.022 | 0.025 | 0.045 | 0.117 | 26 / 13 | 74 |
| `walk` | 0.528 | 7.109 | 0.033 | 0.029 | 0.043 | 0.094 | 24 / 11 | 45 |
| `drop` | 0.504 | 7.281 | 0.027 | 0.026 | 0.038 | 0.088 | 24 / 12 | 45 |
| `poppush` | 1.453 | 21.194 | 0.994 | 11.907 | — | — | 21 / 43 | — |
| `two` | 0.986 | 14.286 | 0.994 | 11.902 | — | — | 21 / 46 | — |
| `twoLate` | 0.980 | 14.487 | 0.977 | 12.007 | — | — | 21 / 46 | — |
| `small` | 0.036 | 0.124 | 0.034 | 0.125 | 0.579 | 2.388 | 24 / 24 | 224 |
| `sum` | 0.046 | 0.104 | 0.048 | 0.109 | 0.350 | 1.320 | 11 / 11 | 40 |
| `list` | 0.027 | 0.046 | 0.029 | 0.034 | 0.074 | 0.227 | 14 / 14 | 142 |
| `listsum` | 0.042 | 0.113 | 0.041 | 0.118 | 0.432 | 1.815 | 15 / 14 | 142 |

Control at 4,096,000, for the series that are linear under it: `builder`
0.092, `small` 2.363, `sum` 1.330, `list` 0.243, `listsum` 1.829. Every answer
is the same under both runtimes, and `list`'s is `rec`'s.

`Shapes.geng`'s series:

| series | what |
|---|---|
| `walk` | `popFirst` to the end of an array of n, summing: Elm's `x :: xs` walk |
| `drop` | the same by `first` and `dropFirst 1` |
| `poppush` | two pushes and a `dropLast 1` each step, as §PL4's five comment-glue loops |
| `two`, `twoLate` | two pushes onto one version each step, one kept: `recordInnerLoop`'s shape |
| `small` | n arrays of four, element 2 of each read in a scattered order 20 times: the read's worst case |
| `sum` | one array of n summed 100 times |
| `list`, `listsum` | Elm's `List` as a custom type, `Cons { head, tail }`: n consed and reversed, and summed 100 times |

What the table says:

- **All 13 of `array-build`'s growth series are linear**, the BEAM aside:
  4,096,000 pushes in 0.11–0.14 s, where today's runtime takes 7.3–10.3 s
  for 256,000, and the hand-written `Builder` 0.09 s. `dict` is the `Dict`'s
  own cost (0.98 s), as it was `Builder`'s in §PL2. At 4,096,000 a pushed
  loop holds 66–80 MB where `builder` holds 56: the buffer's room, up to
  twice the length.
- **A `popFirst` or `dropFirst` walk is linear** (`walk`, `drop`): 0.09 s at
  4,096,000 where today's is 7.1 s at 256,000. The quarter rule copies about
  log₄ n times.
- **What forks a version stays quadratic**, as §PL12.2 said: `poppush`,
  `two` and `twoLate`. Natively it is not slower than today, as `slice.js`
  found on node (§PL12.3): 11.9 s at 256,000 where control takes 14.3 and
  21.2. It holds twice the memory (43–46 MB against 21), each step's copy
  being a buffer with room it never uses.
- **Reads cost nothing measurable** in either shape: `small`, the scattered
  worst case that cost 39% in `slice.c`, is 2.388 s against 2.363 (+1%), and
  `sum` 1.320 against 1.330. `slice.c` kept a separate header; the
  prototype's exact array has its items in the same block, 16 bytes past the
  start, so the extra load is to a line already being read. It costs memory:
  `small`'s million arrays of four `Int`s promote 32.8 MB where control
  promotes 24.6 (+33%), 32 bytes each against 24. The peak RSS is the same,
  Boehm's heap being sized by the nursery's budget (D590).
- **Elm's `List`**, a `Cons { head, tail }` custom type: consing 4,096,000
  and reversing them is 0.23 s, against the slice's push loop at 0.13 and
  the `Builder` at 0.09, and the list holds 142 MB where an array of them
  holds 40, a cell being `{tag, head, tail}`, 24 bytes with its header, for
  a 4-byte `Int`. Summing it 100 times is 1.82 s against the array's 1.32
  (+38%), a pointer chased per element.

### PL13.4 · What the prototype found that §PL12 did not

1. **The emitted C did not change.** §PL12.4 counted three places in
   `Geng.C.Print` and the externs as costs; all of them go through the
   runtime's accessors. A slice is a change to four runtime files, not to
   the backend, and the prototype is 276 lines of diff.
2. **Which of two pushes claims the room is decided by the binding's name.**
   `twoLate` was written with the kept push first, to show that source order
   picks the winner (§PL12.2), and it is as quadratic as `two`. C14 orders a
   `let`'s bindings by dependency and then by **name** (`Core.Order`), so
   `dropped` is evaluated before `kept` in both, claims the room, and `kept`
   copies. In a `let`, renaming a binding changes the complexity of the loop.
   In `oneOf`'s list of alternatives it is still source order, as §PL12.2
   said of `recordInnerLoop`.
3. **The read cost is not the obstacle.** §PL12.3's +39% was a layout the
   prototype does not have. What an exact array pays is 8 bytes more per
   array, which is about a third more for an array of four `Int`s and nothing
   for a long one.
4. **The forked shapes are no worse natively, and use twice the memory.** On
   node, `slice-two` was 2.5 times slower than `concat` (§PL12.3). Natively
   each copy is one `memcpy` into a buffer of twice the length, and it
   measured faster than control's exact copy; why was not looked into.
5. **Correctness.** With the patch applied to `packages/c-backend/runtime`,
   embedded (`./harness/native.py --embed`) and the fork rebuilt, the
   corpus passes on `geng-c` under UBSan (237 pass, 34 skip) and on
   `geng-c-gc` with the nursery collected every 250 allocations (236 pass,
   35 skip), `native.py` passes its 11 programs, and `embed.py` passes 128 of
   its 135 cases with 7 skipped, from C and Go hosts, threads, `fork` and
   `GENG_GC_STRESS`. The tree was then put back and the fork rebuilt; no
   gate was run on it as a change, since none is one.

### PL13.5 · The three choices

A. **Gren's `Array`, as today, with D697's pass** (and D699's transient
   `popLast`): a flat block, every growth a copy, a Core pass rewriting the
   loops it can prove into a `Builder`.
B. **Elm's `List`**: a cons list as the sequence type, `::` to grow and
   match, `Array` beside it for indexing.
C. **`Array` as a slice**, natively and on JavaScript, as built here; the
   BEAM keeps its tuple and A's pass.

| | A: `Array` + pass | B: Elm's `List` | C: slice |
|---|---|---|---|
| grow at the end in a loop | linear only where the pass proves it: 18–26 of §PL4's 89 fixed loops, 7–9 of the 13 series | linear by `::` and one `reverse`; `acc ++ [ x ]` is quadratic (§PL11) | **linear wherever no version is extended twice: 80 of 89 by shape, all 13 series** (§PL13.3) |
| grow at the front | quadratic | O(1) | linear (`front`) |
| walk by `popFirst` | quadratic | O(1) a step, a pattern | linear (`walk`, `drop`) |
| pop, then push | quadratic; D699's transient later | O(1) | quadratic |
| two pushes from one version | quadratic | O(1), the tail shared | quadratic, and which one is decided by a binding's name |
| `get`, `length` | O(1) | O(n) | O(1) |
| `set` | a copy | O(n) | a copy |
| reads in a loop | the baseline | +38% summing (`listsum`) | +0–1% (`small`, `sum`) |
| memory per `Int` | 4 bytes, 8 per array | 24 bytes a cell (`list`: 142 MB against 40) | 4 bytes, 16 per array, up to twice the length in a grown buffer |
| self-compile, `geng fmt` natively | the baseline | not measured: every port rewritten first | 0%, +1–2% (§PL13.2) |
| the BEAM | a tuple, the pass | a BEAM list, its native sequence | **cannot**: a tuple and the pass, as A |
| JavaScript | a JS array, the pass | linked objects, as Elm's; every extern converts | a wrapper: +8–9% on scattered reads by hand (§PL12.3), every extern converts; not built in the backend |
| the targets alike | yes, by D698's reasoning | yes | no: native and JS linear on more shapes than the BEAM |
| source a user writes | unchanged | `::`, list patterns, a `List` module beside `Array`, conversions between them; Gren took `List` out | **unchanged**: the same API, the same answers |
| what the toolchain changes | one Core pass | every port: about 2,900 qualified `Array.` calls and 2,600 lines of literals and patterns over the 125,000 lines of `core`, `compiler-common`, `compiler-node`, `node`, `gren-format-lib` and this repository's packages, plus syntax in the fork | four runtime files natively (276 lines); `Prim.hs`'s array primitives, the emitted literal and pattern code and about 40 extern sites on JS (§PL12.4) |
| the cost a reader can see | a growth is a copy unless the pass took it; the pass's reach is not visible either | Elm's, well known | a growth is cheap unless something else extended the same version; not visible in the source |
| what crashes or leaks | nothing new | a non-tail recursion over a long list overflows the stack (`List.foldr`'s guard, §PL11) | a view keeps its block: at most four times what it holds (the quarter rule), and a buffer's room; a leak, not a crash |

**Reading the table.** B is the only choice that makes every shape cheap,
pops and forks included, and it does so by giving up O(1) `get` and
`length` and three to six times the memory per element, after a rewrite of
every port and a syntax Gren removed. Its quadratic trap, `acc ++ [ x ]`,
is the one Gren's users already write. A keeps the targets alike and costs
nothing to read, and reaches a fifth to a third of the mistakes actually
made. C reaches nine in ten of them with no change to any source, at a cost
on the self-compile and `geng fmt` within noise, but not on the BEAM, and
the shapes it misses look exactly like the ones it takes.

C and A are not exclusive. On native and JS the pass would save a slice's
per-push view and buffer check, not the copy; on the BEAM it is still the
only cover. D698 withdrew D655 because spare capacity was not D607's size.
§PL13.1 shows it is close to that size natively: four runtime files, with the
emitted code unchanged. On JavaScript it is not, and that is now the larger
piece of work.

### PL13.6 · For Gilbert

Nothing here is decided. §PL12.5's four questions, with what the
prototype changes in each:

1. **Does §PL13 reverse D698 natively?** The number §PL12.5 asked for is in:
   0% on the self-compile, +1–2% on `geng fmt`, every growth series linear.
   *Leaning: yes. Take the slice natively, with the correctness gates run on
   the real build (§PL13.4) and the probe's series as its sweep probes, and
   keep D697's pass for the BEAM and for the shapes a pass can prove.*
2. **JavaScript.** Native without JS would make native faster than node on
   every push loop. Gilbert's bar is that native beats node, so that is
   allowed, but the targets would then differ on 80 of 89 shapes rather than
   on none. *Leaning: build the wrapper form in `Prim.hs` as a prototype next
   and time the self-compile and `geng fmt` on node, as here, before deciding
   the JS half.*
3. **Retention.** The prototype's rule is a quarter, and a short view over a
   young block is compacted when it is promoted. No measured program kept a
   large block through a small view. *Leaning: keep the quarter, and add a
   sweep probe that slices a little off a large array and holds it.*
4. **The BEAM.** Under C it differs on more shapes than it does today.
   *Leaning: D656's "a speedup, not a promise" still describes it, with the
   pass. Survey an `array`-backed `Array` only if a BEAM program is found
   quadratic in a shape C makes linear elsewhere.*
5. **Elm's `List`.** *Leaning: no.* It fixes the forked shapes C leaves.
   It costs indexing, memory, a rewrite of every port and a divergence from
   Gren's language, and its own quadratic, `acc ++ [ x ]`, is the shape
   Gren's users already write.
6. **The forked shapes under C** (`poppush`, two pushes from one version).
   They are no slower natively, but which push wins depends on a `let`
   binding's name. *Leaning: D699's transient `popLast` covers the five
   pop-then-push loops. §SW41.7's step-4 warning would name a version
   extended twice, which a compiler can see in a `let` and a runtime
   cannot.*

### PL13.7 · Gilbert's answers

Given 2026-10-13: §PL13.6's six leanings, all taken.

- **D703** (§PL13.6.1): natively, `Array` becomes a slice, reversing D698 for
  native. It lands with the correctness gates run on the real build and
  `Shapes.geng`'s series as sweep probes. D697's pass is still built, for the
  BEAM and for the shapes a pass can prove.
- **D704** (§PL13.6.2): JavaScript's half is prototyped next, in the backend,
  and timed on the self-compile and `geng fmt` on node as native's was,
  before it is decided (§PL14).
- **D705** (§PL13.6.3): a view that would hold less than a quarter of its
  block copies, and a sweep probe slices a little off a large array and
  holds it.
- **D706** (§PL13.6.4): on the BEAM, D656's "a speedup, not a promise"
  stands, with the pass; an `array`-backed `Array` is surveyed only if a BEAM
  program is found quadratic in a shape the slice makes linear elsewhere.
- **D707** (§PL13.6.5): Geng does not go back to Elm's `List`.
- **D708** (§PL13.6.6): the forked shapes stay quadratic under the slice:
  D699's transient `popLast` covers the pop-then-push loops, and §SW41.7's
  step-4 warning names a version a `let` extends twice.
  *Amended by D719 (§PL21, 2026-10-14): no warning names one.*

## PL14 · The slice on JavaScript, built in the backend (D704)

*Added 2026-10-13, after D704: §PL12.4's JavaScript half, prototyped in the
fork's backend and timed as §PL13 timed native's. The fork was patched,
built, measured and put back; the patch is
`bench/pushlast/slice/js/slice-js.patch` against `a99105d8`, and
`bench/pushlast/slice/js/run.py` builds and times both variants. Node
v22.23.2, the sweep's.*

### PL14.1 · What was built

§PL12.4 offered two forms. This prototype is the second: **a JS array, or a
wrapper.** A JS array stays a valid `Array`: an exact one, never written
after it is made. Only an append or a slice answers a `_Slice {buf, off,
len}` over a growable JS array. The growable array carries `f`, its first
written index, and its `length` is D607's `used`. The rules are native's
(§PL13.1): an append writes in place at `buf.length` or before `buf.f`, and
otherwise copies into a new growable array with room at the front when the
right operand is the longer. A slice is a view unless it holds four elements
or fewer, or less than a quarter of its block.

This form was chosen because it leaves every producer of arrays alone:
literals, the transient's `toArray`, every extern's result, every helper
that answers an array. What changes is every **reader**. The patch is 200
lines over four modules of the fork:

- **`Prim.hs`**: the seven `arr_` primitives become helpers (`_Arr_len`,
  `_Arr_get`, `_Arr_set`, `_Arr_slice`, `_Arr_append`; `insert` and `remove`
  are `toSpliced` of `_Arr_flat`). `tr_from_array`, `str_from_codepoints`,
  `task_concurrent`, `task_parallel` and `task_race` take `_Arr_flat` of
  their array.
- **`Expression.hs`**: an array pattern tests `_Arr_len` and reads `_Arr_get`.
- **`Extern.hs`**: an array going out to an extern is `_Arr_flat`, element
  by element where it holds arrays or `Bytes`. Arrays coming in are already
  copied by `_Extern_Array`, so they arrive as JS arrays. No extern file
  changed.
- **`CoreJS.hs`**: the array helpers are emitted in every program, since
  patterns, externs and the task and string helpers call them.

The two forms are told apart by `Array.isArray`. The first build used
`instanceof _Slice`, which §PL14.3 measured.

**Correctness.** With the fork built with the patch (the `instanceof` form,
which answers the same), the corpus passes on `geng-hs` (259 pass, 12 skip,
the `os` cases) and all 31 of `harness/suites.py`'s suites hold their counts
and give-up lists. The fork's own front end, `app`, is built by the patched
backend in `devbox run build`, and it compiled every program here. The
probe's answers are native's on every series checked. The fork was then put
back and rebuilt.

### PL14.2 · The self-compile and `geng fmt` on node

`run.py time --runs 10`, best of ten by wall time, inner time by each
driver's own clock:

| | control | slice, `instanceof` | slice, `Array.isArray` |
|---|---:|---:|---:|
| self-compile, three runs of ten | 2.71, 2.60, 2.57 s | 2.60, 2.67, 2.63 s | 2.63 s |
| `geng fmt`, three runs of ten | 4.71, 4.76, 4.75 s | 5.10, 5.13, 5.05 s (**+7%**) | 4.87 s (**+2.5%**) |
| peak RSS, self / `fmt` | 319–368 / 197–208 MB | 332–335 / 201–212 MB | 335 / 204 MB |

The self-compile is unchanged within the noise. `geng fmt` pays 2.5% with
`Array.isArray`. A CPU profile of the `instanceof` build put only 0.07 s of
its 0.3 s in the helpers' own frames: the rest is spread over the callers
they are inlined into.

### PL14.3 · The shapes on node

`run.py probe`, one run each, seconds and peak MB. `isarray` is the
`Array.isArray` form, measured on the four series it could change:

| series | control 16,000 | control 64,000 | slice 64,000 | slice 256,000 | slice 1,024,000 | slice 4,096,000 | MB at 4,096,000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `builder` | 0.058 | 0.062 | 0.063 | 0.074 | 0.121 | 0.243 | 211 |
| `rec` | 0.120 | 8.034 | 0.065 | 0.077 | 0.122 | 0.270 | 215 |
| `fold` | 0.113 | 7.914 | 0.063 | 0.087 | 0.136 | 0.271 | 214 |
| `concat` | 0.116 | 7.994 | 0.059 | 0.073 | 0.126 | 0.264 | 214 |
| `concat2` | 0.085 | 3.971 | 0.066 | 0.078 | 0.112 | 0.268 | 234 |
| `indexed` | 0.116 | 7.796 | 0.069 | 0.082 | 0.126 | 0.273 | 214 |
| `read` | 0.119 | 7.811 | 0.059 | 0.072 | 0.128 | 0.288 | 214 |
| `record` | 0.119 | 7.939 | 0.070 | 0.072 | 0.134 | 0.287 | 214 |
| `result` | 0.113 | 7.952 | 0.069 | 0.070 | 0.127 | 0.283 | 214 |
| `local` | 0.118 | 7.878 | 0.068 | 0.083 | 0.123 | 0.257 | 214 |
| `dict` | 0.137 | 8.128 | 0.097 | 0.189 | 0.569 | 2.028 | 758 |
| `string` | 0.109 | 7.790 | 0.060 | 0.080 | 0.138 | 0.292 | 220 |
| `front` | 0.119 | 7.885 | 0.073 | 0.110 | 0.223 | 0.664 | 299 |
| `escape` | 0.120 | 7.917 | 0.061 | 0.072 | 0.122 | 0.255 | 214 |
| `walk` | 0.116 | 7.397 | 0.064 | 0.074 | 0.116 | 0.256 | 144 |
| `drop` | 0.112 | 7.418 | 0.063 | 0.076 | 0.107 | 0.255 | 145 |
| `poppush` | 0.213 | 23.223 | 24.385 | — | — | — | — |
| `two` | 0.167 | 15.983 | 24.408 | — | — | — | — |
| `twoLate` | 0.172 | 15.824 | 24.477 | — | — | — | — |
| `list` | 0.059 | 0.063 | 0.066 | 0.095 | 0.233 | 0.593 | 458 |
| `listsum` | 0.062 | 0.096 | 0.109 | 0.239 | 0.798 | 2.806 | 468 |

`concat2` under control is 60.8 s at 256,000; the rest of control stopped at
64,000. The answers agree wherever both ran. The reads:

| series | control 256,000 / 1,024,000 / 4,096,000 | `instanceof` | `Array.isArray` |
|---|---|---|---|
| `small` | 0.457 / 2.491 / 8.502 | 0.811 / 4.628 / 18.665 (+77–120%) | 0.636 / 3.185 / 11.605 (**+28–39%**) |
| `sum` | 0.155 / 0.488 / 1.490 | 0.200 / 0.642 / 2.469 (+29–66%) | 0.175 / 0.505 / 1.928 (**+3–29%**) |
| `rec` | 129.2 / — / — | 0.081 / 0.130 / 0.289 | 0.078 / 0.145 / 0.267 |
| `walk` | 121.9 / — / — | 0.077 / 0.123 / 0.276 | 0.088 / 0.121 / 0.265 |

What the tables say:

- **Every growth series, and both walks, are linear on node**, as natively:
  4,096,000 pushes in 0.26–0.29 s, where control takes 8 s for 64,000 and
  times out past it. It is 2× native's slice (0.11–0.14 s), where control
  was 15× native's (§PL2); no large array is copied, so §PL2's
  large-object faults have nothing to fault on, as `slice.js` found
  (§PL12.3). A pushed loop is within 20% of the hand-written `Builder`
  (0.243 s). `front` is slower, 0.66 s; why was not looked into.
- **The forked shapes are slower on node than control**, as `slice.js` found
  (§PL12.3) and native did not: 24.4 s at 64,000 against 16.0 for `two` and
  23.2 for `poppush`, and 3× control at 16,000. Each step's copy is a loop of
  `push`es into a new growable array, where control's `concat` is one
  native copy. Copying with `slice` and `concat` instead was not tried.
- **Reads cost on node, and did not natively.** The arrays `small` and `sum`
  read are JS arrays, never wrapped, so what they pay is the test in every
  `_Arr_get` and `_Arr_len`: a site V8 compiled for one shape now has two.
  `Array.isArray` halves it, and the self-compile and `geng fmt` show 0% and
  2.5%. The micro cases are the worst: one array read millions of times in a
  loop of nothing else.
- **Elm's `List` on node**: building 4,096,000 by cons and reverse is 0.59 s
  against the slice's 0.27, and it holds 458 MB against 214. Summing it is
  2.8 s against the array's 1.4–1.9.

### PL14.4 · What it leaves

1. **Native and JS can both be linear.** With both, the slice's targets
   differ from each other only by a constant: native is about twice as fast
   on a pushed loop, and node's reads cost a few percent more than native's.
   The BEAM is the target that differs (D706).
2. **The cost on node is the reads**, 0% to 2.5% on the two programs and up
   to 39% in the worst micro case, where native's was 0–1%. The other form,
   "always a wrapper", would make every read monomorphic again (`a.buf[a.off
   + i]`), at the price of a wrapper on every literal and every extern's
   result, and converting every array an extern returns. §PL12.3's
   hand-written measure of that form was +8–9% on scattered reads. It was
   not built.
3. **The forked shapes get slower on node**: 1.5× at 64,000, and 3× at
   16,000. D708 already registers them; the copy could use native `slice`
   and `concat`.
4. **What this prototype did not touch**: an extern whose type is a type
   variable (`Extern.Var`, passed unchanged by D200) is handed a `_Slice` as
   an object, not an array. Nothing in the corpus, the suites or `core`'s
   own externs reads one that way: `Debug.toString` is gone (D16's
   `inspect` is Geng), and `Json.js` inspects only the arrays it parsed.
   A user's extern could.

### PL14.5 · For Gilbert

1. **Take the JS slice?** D704 asked for this number before deciding. The
   self-compile is unchanged and `geng fmt` 2.5% slower, every growth series
   and walk is linear, and the gates pass. *Leaning: yes, in this form, a JS
   array or a wrapper told apart by `Array.isArray`, landing with native's
   (D703) so that the two are linear on the same shapes.*
2. **The forked shapes' copy on node.** *Leaning: copy with native `slice`
   and `concat` when it lands, and measure `two` and `poppush` against
   control again.*
3. **Values through a type variable** (§PL14.4.4). *Leaning: document in
   `ffi.md` that an `Array` reaches an extern as a JS array only where its
   type says `Array`, as D200 already says a type variable is passed as it
   is.*

### PL14.6 · Gilbert's answers

Given 2026-10-13: §PL14.5's three leanings, all taken, and the slice to land
on native and JavaScript together.

- **D709** (§PL14.5.1): JavaScript's `Array` is a JS array or a `_Slice`,
  told apart by `Array.isArray`, and lands with D703's native slice.
- **D710** (§PL14.5.2): an append that cannot write in place copies with
  JavaScript's own `slice` and `concat`, not element by element.
- **D711** (§PL14.5.3): `ffi.md` says that an `Array` reaches an extern as a
  JS array only where the extern's type says `Array`; through a type
  variable it is passed as it is (D200).

## PL15 · Landed: `Array` as a slice, natively and on JavaScript (D703, D709–D711)

*2026-10-13.* The two prototypes are now the tree's: §PL13's runtime in
`packages/c-backend/runtime` (and `Geng.C.Runtime`, embedded from it), and
§PL14's backend in the fork's `Generate.CoreJS`. The BEAM is unchanged
(D706).

### PL15.1 · What changed from the prototypes

- **Comments and documents.** `geng.h` describes the three forms where it
  described the flat block. `m1b-arr-prim.md` (C7's JS row), `core.md`'s
  per-backend table and `m3-native.md` §NA22 carry amendments, and `ffi.md`
  carries D711's.
- **D710, the copy on node.** A new growable array copies the longer operand
  once, by JavaScript's own `slice` (appending) or `concat` (prepending), and
  the shorter by `push`. A first version took `concat` of both operands
  flattened. That copied a slice twice, once to flatten it and once to
  concatenate, and the forked shapes took 27 s at 64,000 on node against the
  prototype's 24.4. Now they take 20.7 s, where control takes 24.9 (`poppush`)
  and 16.9 (`two`). Below V8's large-object threshold the forked shapes are
  still about 3× control on node (0.68 s against 0.18–0.24 at 16,000): each
  step's copy has exactly its length, so the push after it grows the
  backing store, a second copy. D708 leaves these shapes quadratic, and
  natively they are faster than control (§PL13.3).
- **Three sweep probes**, as D703 and D705 asked:
  - `library/array-slice` (`walk`, `drop`; `expect = "1"`, native and node).
    The BEAM copies a tuple (D706) and is not a target.
  - `library/array-forked` (`poppush`, `two`; `expect = "2"`, every target).
    Its sizes start at 20,000, past where V8 moves an array to its
    large-object space, since control's step from 16,000 to 64,000 is slope
    3.4 there.
  - `library/array-retain` (`eighth`, `half`; every target). An eighth is
    under D705's quarter and copied; a half is a view holding its block. A
    change in the rule is a constant factor, which no slope shows, so
    `sweep.py compare` of committed results is what sees one.

### PL15.2 · Measured on the landed code

`./sweep.py run --probe array-build,array-slice,array-forked,array-retain
--targets native,node`
(`bench/sweep/results/2026-10-13-20941099b3.tsv`):

| | native | node |
|---|---:|---:|
| `array-build`, 13 growth series at 1,024,000 | 0.058–0.067 s (`dict` 0.27) | 0.13–0.15 s (`dict` 0.58) |
| `array-build`'s `builder` at 1,024,000 | 0.059 s | 0.125 s |
| `array-slice` at 4,096,000 | 0.107–0.111 s | 0.243–0.272 s |
| `array-forked` 20,000 / 40,000 / 80,000 | 0.16 / 0.48 / 1.60 s | 1.49 / 7.96 / 31.9 s |
| `array-retain` at 1,024,000, `eighth` / `half`, peak RSS | 45 / 90 MB | 199 / 299 MB |

Against §PL2's 7.1–19.8 s natively and timeouts on node at 256,000, every
growth series is now within 10% of the hand-written `Builder` natively and
20% on node. The run's two flags are `array-forked` on node: slope 2.46 from
20,000 to 40,000, then 2.0 to 80,000. That is the shape D708 accepts, with
V8 changing regime in its first step; natively it is 1.6 and 1.7.

The self-compile and `geng fmt` on node, the landed backend against
`a99105d8`'s, best of ten, two runs: self-compile 2.61, 2.69 s against 2.66,
2.55 (level); `geng fmt` 4.94, 4.96 against 4.70, 4.71 (**+5%**). The
prototype's `Array.isArray` build, timed again in the same session, is 4.92
against 4.74, so §PL14.2's +2.5% was the low end of what `geng fmt` pays on
node: **+2.5–5%**. Natively the runtime is §PL13's, comments aside:
self-compile 0%, `geng fmt` +1–2%.

**The gates.** All eleven pass on the landed tree (fmt-fuzz not run: no
syntax changed). `run` has 2,981 case-runs, 2,553 pass, 45 diverge as
recorded, and 383 skip. `suites` passes 31 of 31, with the specializer
give-up lists unmoved; `core-golden` checks 181 items with the Core
unchanged; `embed` passes 128 of 135, 7 skipped. `fmt` first failed on
`bench/pushlast/slice/native/src`, which §PL13 committed unformatted; those
files are formatted now. D710's copy took its final form after that run, so `suites`, `cache`
and `run -t geng-hs` were run again on it: 31 of 31, 181 checked, and 259
pass with 12 skipped.

## PL16 · D697's pass, built for the BEAM

*2026-10-13, at Gilbert's request after §PL15.* `Core.Pass.ArrayTransient`
in the fork, pass name `arraytr`, in the BEAM's defaults alone (D703): a loop
that only appends to an `Array`, or to a record's `Array` field, threads C7's
transient in its place. Natively and on JavaScript an `Array` is a slice now,
on which a push already writes in place. On the BEAM a push copies a tuple,
and this pass is its only cover (D706).

### PL16.1 · What it does

**Which loops**: D583's. A top-level function that calls itself, every use of
its name a saturated call outside any lambda, so a fold the fold pass has
copied for its lambda is one. Its *version* is a parameter that is an
`Array a` (rule A), or a closed record with an `Array a` field (rule B), and
the loop answers that same type.

**The rule**: the version, and each name a `let` binds it to or binds a growth
of it to, is used only

- grown, as `Array.pushLast`'s array, or the left side of `++`,
  `Array.append` or `Array.prepend` whose other side is an array literal;
- read by `Array.length`, anywhere;
- handed back to the loop in the parameter's place, or answered;
- under rule B, as the record whose field it is: its other fields read, and a
  record built or updated with a growth of the field in its place.

Anything else refuses the loop: handed to another function, captured by a
lambda, put in a constructor, or a self call whose answer is used as a value.

**What it writes**: the loop keeps its name as the entry, which calls a copy,
`…$at`, with `tr_from_array` of the array and answers `tr_to_array` of the
copy's answer (field by field under rule B). In the copy the version is a
`Transient`: a push is `tr_push`, a length `tr_length`, and a self call is the
copy's. A self call handed no version, `loop (i + 1) []`, is the copy's too,
with `tr_from_array []`. Made the entry's, it would not have been a tail
call. No primitive is new.

**A cost rule, not a safety rule** (§PL5). Nothing checks that a version is
used once. On JavaScript and natively a write through a transient that has
been written through copies first, and on the BEAM the transient is Erlang's
persistent `array`, where a second push from one version is `array:set` again.
`corpus/accept/array-transient` holds the case: two pushes onto one version,
the first kept and then the second, and the old version's length read after
a push through it.

### PL16.2 · What it takes

On `array-build` (§PL2) the pass takes `rec`, `fold`, `concat`, `concat2`,
`indexed`, `read` and `record`, D697's A and B, and `dict`. `Dict.foldl`'s
copy grows its own recursive answer, which a self call's answer handed on as
the version reaches. It refuses `result` (rule C, not built), `local` (a `let`
loop), `string` (a primitive's fold, not copied), `front` (a growth at the
front) and `escape` (handed to `peek` each step), as §PL5 said it would. Of
`array-forked`'s two, it takes `two` and refuses `poppush`: a `dropLast` is
not a growth.

`./sweep.py run --probe array-build,array-forked,array-retain --targets beam`
(`bench/sweep/results/2026-10-13-717e732508.tsv`), seconds:

| series | before, 64,000 (§PL2) | 64,000 | 256,000 | 1,024,000 |
|---|---:|---:|---:|---:|
| `builder` | 0.16 | 0.19 | 0.27 | 0.58 |
| `rec`, `fold`, `concat`, `concat2`, `indexed`, `read`, `record` | 12.8–13.2 | 0.17–0.21 | 0.24–0.29 | 0.51–0.64 |
| `dict` | 12.9 | 0.19 | 0.34 | 1.02 |
| `result`, `local`, `string`, `front`, `escape` | 12.0–13.1 | 11.8–13.3 | timeout | — |
| `array-forked` `two`, 20,000 / 40,000 / 80,000 | — | 0.15 / 0.16 / 0.17 | | |
| `array-forked` `poppush`, 20,000 / 40,000 / 80,000 | — | 4.8 / 18.3 / 80.5 | | |

Seven growth series and `dict`, which timed out at 256,000, now grow as the
hand-written `Builder` does (0.51–0.64 s at 1,024,000 against 0.58), on the
target whose push copies a tuple. `two` is linear on the BEAM alone, its
second push not being a copy there; natively and on node it stays quadratic
(D708), the pass not being among their defaults. The run's 11 flags are the
five refused series, each a timeout and a slope, and `array-retain`'s `half`
on the BEAM at slope 1.56. That last is the BEAM's `Array.slice`, which copies
a tuple, holding sixteen copied halves, with no rule there to guard, so
`array-retain` is native's and node's from now on.

**The BEAM's own programs**: the five ported suites that run on the BEAM
(D459), timed by `suites.py` with the pass and with the BEAM's former list in
`GENG_CORE_PASSES`, pass the same counts in 55 s either way. As §AR4 found
for the self-compile, a program's arrays are tens to hundreds of elements,
and the pass is a guard against the shape at size, not a speedup of programs
that do not have it.

### PL16.3 · How it is held

- **`corpus/accept/array-transient`**, on every target, stock Gren's among
  them. Each row runs a loop the pass takes beside the same work in one it
  refuses, and the digests must agree. The rows are a push; a fold's lambda; a
  literal of two; a push of the length; a record's field built and updated;
  two forks of one version; an old version's length; restarts from a literal,
  once and 150,000 times; `Dict.foldl`; and one array handed to two loops.
  The restart row is 300,000 self calls deep, which `geng-hs-nopasses` and
  `geng-hs-spec`, with no tail-call pass, cannot run; `divergence.txt` says
  so, as `mutual-tail-deep`'s does.
- **`geng-hs-arraytr`**, a new `run.py` target: JavaScript's passes with
  `arraytr`, on node. The BEAM's persistent transient would answer the same
  after any rewrite. JavaScript's mutable one is where a rewrite the rule
  should not have made would show.
- **Natively, once by hand**: the whole corpus on `geng-c` with `arraytr`
  added to native's list passes (238 pass, 34 skip), the pass taking every
  loop of `array-transient` it should.
- `core-golden` pins the new case. `passed/` is the JavaScript compile's,
  so no other golden moves.

Built and measured in the course of it: the first version left a self call
that is handed no version calling the entry. It answered the same and was
taken, and a loop that started again from a literal every time round would
have kept a frame each time. The restart-often row is there for it.

## PL17 · Rule C and D699, built

*2026-10-13, at Gilbert's request after §PL16.* Two more steps of
`Core.Pass.ArrayTransient`: rule C, the version inside `Ok` or `Just`, which
D697 put after A and B; and D699, a pop that is pushed back, which §PL9
registered under D583's safety rule rather than the cost rule. Rule C is the
BEAM's, with A and B. D699 is every target's (D713): the slice leaves the
shape quadratic natively and on JavaScript (D708).

### PL17.1 · Rule C

The version may be an `Array`, or a closed record with an `Array` field,
inside `Result e` or `Maybe`, when the loop answers the same type. It may be
used, besides A's and B's ways:

- matched by a `when` whose `Ok` or `Just` binds the array (or record)
  inside, which A's or B's rule then follows; `Err`, `Nothing`, a wildcard,
  or a name for the whole version in the other branches;
- built as `Ok` of a growth, or entered as `Ok` of a literal, as rule A
  enters a literal;
- handed to `Result.map` or `Result.andThen` (or `Maybe`'s) with a lambda,
  whose parameter is then the array or record inside; `Result.map
  (Array.pushLast x) acc` too, the partial application read as a lambda with
  `x` bound first, where it was evaluated;
- grown inside a lambda handed to `Result.map` or `andThen` over some other
  `Result`, which may name what a `when` bound: `check item |> Result.map
  (\value -> Array.pushLast value built)`, `Wire.each`'s shape before D647.
  The lambda is applied once, there and then, so it is the `let` it would
  be in a loop without the `Result`.

The entry enters and leaves the copy through a `when` that rebuilds `Ok` and
passes `Err` or `Nothing` through, so the copy's type is
`Result e (Transient a)` and nothing new is called. On `array-build` it takes
`result` (§PL2), the one series rule C was for.

What it does not take: a step written in a function of its own that the loop
calls each time round (a folder of `resultFoldl`'s kind, §PL10.2), which
needs a summary of that function, and `Result.mapError`, `Maybe.withDefault`
or anything else that would hand the version to a function the rule does not
know.

### PL17.2 · D699: a pop pushed back

All five pop-then-push loops §PL4 found glue a comment onto the last
element: take it off, change it, push it back. That is a write of the last
slot, which C7's `tr_set` already is on every backend, so D699 needs no new
primitive (D712). The pass rewrites

```
when Array.popLast s is
    Just { last, initial } -> b1
    Nothing -> b2
```

where `s` is the version's array, to

```
let n = tr_length s in
case n of
    0 -> b2
    _ -> let last = tr_get s (n - 1) in b1
```

and in `b1` a push onto `initial` is `tr_set s (n - 1) x` (more than one
element: the rest pushed after it), and `Array.length initial` is `n - 1`.
Anything else done with `initial` refuses the loop.

**A safety rule.** The write lands in a slot `s` itself still reads, so this
is §PL5's `tr_set` case and not the push's. A version made from `s` by a push
has written through `s`, so the write through `s` copies first (natively
`geng_transient_writable`, on JavaScript `_ArrayPrim_trOwn`); a version made
before `s` is shorter and never reads the slot; on the BEAM the transient is
persistent. What must not happen is a read of `s`, or of a name that may be
`s`, after the write. So on a path through `b1` that pushes onto `initial`,
and in whatever a `let` evaluates after the `when`, the version may be named
only under `Array.length`, whose answer the write does not change, and under
rule B as the record whose other fields are read, or which is updated with
the popped field replaced. A branch of `b1` that does not push onto `initial`
writes nothing and may use the version as A, B and C allow: the glue loop
that tests inside `Just`, and pushes onto the version itself in its `else`,
is taken. A record update whose base pops is refused, since its fields are
evaluated after it.

### PL17.3 · Every target's, for popping loops alone (D713)

Natively and on JavaScript the slice already makes A's, B's and C's loops
linear (D703), and the pass would save only a view and a check per push
(§PL13.5). A pop pushed back it leaves quadratic (D708). So `Core.Pass`
runs the same pass there as `arraypop`, which takes a loop only if its copy
writes a popped slot; the BEAM keeps `arraytr`, which takes every loop the
rules pass. `GENG_CORE_PASSES=arraytr` still runs the whole pass anywhere,
which is `geng-hs-arraytr`'s list.

### PL17.4 · Measured

`./sweep.py run --probe array-build,array-forked --targets native,node,beam`
(`bench/sweep/results/2026-10-13-pl17.tsv`), with `array-build` gaining
`glue`: §PL4's comment glue in a fold, every other step popping the last
element and pushing it back changed, `size` elements at the end. Seconds:

| series | native 1,024,000 | node 1,024,000 | BEAM 64,000 | BEAM 256,000 | BEAM 1,024,000 |
|---|---:|---:|---:|---:|---:|
| `builder` | 0.059 | 0.125 | 0.166 | 0.234 | 0.497 |
| `result` | 0.059 | 0.143 | 0.172 | 0.234 | 0.501 |
| `glue` | 0.066 | 0.176 | 0.195 | 0.334 | 1.050 |

`result` on the BEAM, 13.0 s at 64,000 and a timeout at 256,000 before
(§PL2, §PL16), now grows as the hand-written `Builder` does. `glue` is linear
on all three; on the BEAM a glue step is an `array:get` and an `array:set`
where a push is one `array:set`, which is its 1.05 s against 0.50.
The rest of `array-build` is as §PL16 measured it. The run's ten flags are
the four series no rule takes on the BEAM (`local`, `string`, `front`,
`escape`), each a timeout at 256,000 and a slope, and `array-forked` on node,
slope 2.45 and 2.48 from 20,000 to 40,000, as §PL15 found.

`array-forked`'s `poppush` is not D699's shape and stays quadratic on every
target (natively 1.49 s at 80,000, node 29.5 s, the BEAM 81.3 s): it pushes
twice and then `dropLast 1`s, and the next step pushes onto what the drop
left. No `when` binds the pop's `initial`, so the push that refills the slot
is a step later, in another call. Taking it needs a transient that shrinks,
`tr_pop`, a new primitive on three backends, and the safety rule across the
loop's call rather than inside one `when`. None of the 89 fixed loops has
that shape; it is registered.

### PL17.5 · How it is held

`corpus/accept/array-transient` gains 17 rows, each beside a loop the pass
refuses doing the same work. Rule C's: `Result.map` over the version in a
fold; a `when` whose `Ok` branch maps another `Result`, once to the end and
once stopping at an `Err` part way; `Result.andThen` growing by a literal of
two; a loop that matches and builds `Ok` itself, restarting from a literal;
`Maybe.map` over a record's field; two `Result.map`s of one version, the
first kept and then the second; and a `when` that names the whole version in
a branch of its own. D699's: the glue shape bare, as a record's field, and
under `Ok` through `andThen`; two pushed onto what the pop left; a pop of what
a push just made, with the old version's length read after; a push onto the
old version on the branch that does not write; and three the pass must
refuse and does, where the old version is read after the write (its first
element, the rest of a `let`, its length and a push onto it on the path that
wrote).
Every target passes it, stock Gren's included, and natively it passes with
the whole `arraytr` named as well as with the defaults.

**The gates.** All eleven pass (`fmt-fuzz` not run: no syntax changed).
`run` has 3,264 case-runs, 2,822 pass, 47 diverge as recorded and 395 skip;
`suites` 31 of 31 with the give-up lists unmoved; `embed` 129 pass and 7
skip; `cache` 182. `core-golden` moves `array-transient` alone: with
`arraypop` in JavaScript's and native's defaults, no other case and no
dependency of any case has a loop it takes, so every other digest is
unchanged, and the BEAM's link golden for the case follows its new rows.
`core-golden`, `fmt` and `beam` first failed on that golden, recorded before
the rows were added, and pass with it re-recorded.

## PL18 · The step-4 warning, surveyed, and §PL8.2 after the slice

*2026-10-13, at Gilbert's request after §PL17. Nothing here is decided. The
census is `Core.Pass.ArrayTransient`'s own, switched on by
`GENG_ARRAYTR_CENSUS` and read by `bench/pushlast/warn.py`, which builds
§PL3's 28 programs (the self-compile, `geng fmt` and every ported suite; 26
suites built, all passing) with the BEAM's whole pass named, so that it sees
what the BEAM would. It writes the Core it was handed unchanged.*

### PL18.1 · What a warning could look for

D708 and §SW41.7's step 4 name two warnings, and §PL10 a third:

| warning | the shape | where it is quadratic |
|---|---|---|
| **a fork** (D708) | a `let` whose bindings, or an array literal whose elements, grow one array twice: two pushes from one version, or a `Parser.oneOf` pushing eagerly in two alternatives | every target: the slice claims the room for one of them (§PL13.4) and the BEAM's pass takes it only on the BEAM |
| **a refused loop** (step 4) | a loop D583 sees, one of whose parameters holds an `Array` that something in the loop grows, which the pass did not take | the BEAM; natively and on JavaScript the slice makes most of them linear |
| **a growing step** (§PL10.1.3, §PL10.2.2) | a function that does not call itself and grows its own `Array` parameter: a `Parser.loop` step, a fold's named step, a library helper's folder | the BEAM, and every target when two such pushes fork |

The census follows the array itself, not what is computed from it: the
parameter, a `let` bound to it or its field, what a `when` on it binds, and
the parameter of a lambda handed it as `Result.map`'s is. Its first version
followed anything computed from the array, its elements among them, and
counted 175 steps, most of them a function reading its input; that is the
first false-positive lesson. Checked on `corpus/accept/array-transient`,
whose twins it classes right but for one: `Result.map (Array.pushLast x)
acc`, a partial application, is not seen as a growth.

### PL18.2 · What it found in today's code

| | count | what they are |
|---|---:|---|
| loops whose `Array` the pass takes | 76 | 57 bare, 15 a record's field, 4 inside `Result` |
| loops that only read their `Array` | 668 | a fold's input, mostly |
| **refused loops that grow it** | **40** | 30 bare, 7 a field, 3 inside `Result` |
| **growing steps** | **49** | in 27 modules |
| **forks** | **0** | |

**Forks: none.** Every fork the sweeps found has been fixed by hand, and
nothing in the 28 programs extends one array twice in a `let` or a literal.
The corpus's `forkFirst` and `forkSecond`, and the `two` shape, are found;
`forkMapped`'s partial applications are not.

**Refused loops: some real, some bounded.** By reading a sample:
`Geng.Core.Link.walkFinish` grows its output by `pushFirst` and its explicit
stack by a pop, a push and a prepend, all as long as the program's
definitions (§PL7 registered it); `BigInt.chunks` grows its digits by
`pushFirst`, as long as the number. But `Toml.Table`'s `seen` and `path` are
as deep as a table's nesting, `Json.Decode.oneOfHelp`'s errors as many as a
`oneOf`'s alternatives, `Test.Runner`'s labels as deep as a test tree: a
quadratic in a number a compiler cannot see is small. The pass does not say
why it refused, so the census cannot either; a warning would have to (the
register's "keep error reasons").

**Steps: mostly noise.** Of the 49, the `Parser.loop` steps are the real
ones: `Toml.Parse`'s five `…Step`/`…Tail` functions and
`Compiler.Parse.Variable`'s two, the shape of §PL10.1. The rest push once in
a function nothing calls in a loop: `Array.append` itself,
`FileSystem.Path.prepend`, `Log.logWith`'s fields, a CLI's arguments. A
function cannot tell whether its caller loops.

### PL18.3 · What a warning needs that the compiler does not have

- **A channel.** The front end has a `Warning` type (unused imports and
  variables, missing annotations), but nothing prints it; a Core pass runs at
  generation, over every package's Core, after the front end has reported.
  A warning from a pass needs a place in `geng make`'s output, a rule for
  whose code it covers (the project's modules, not its dependencies'), a way
  to silence one, and to stay out of the corpus's expected output.
- **A source place.** Core keeps spans (D514), so a loop or a `let` can
  be pointed at; a fold copy's span is its call's.
- **A reason**, for the refused loop: which use of the array the rule
  refused. `attempt` answers `Nothing`; it would carry the first refusal.

### PL18.4 · §PL8.2 again, after the slice, rule C and D699

§PL8.2 asked what covers the 43 loops no Core pass sees (23 `Parser.loop`
steps, 20 `resultFoldl` folders) and §PL4's group D (4 in `String.foldl`).
Since then:

- **Natively and on JavaScript**, by their shape (§PL12.2, not run, the code
  being fixed), the slice makes 22 of the 23 parser loops, all 20 folders and
  all of D linear, and D699 (§PL17) the 5 glue loops. Left: one parser loop,
  `Pattern.recordInnerLoop`'s eager push in two `oneOf` alternatives, a fork,
  which the fork warning would name.
- **On the BEAM** all 47 stay quadratic. Rule C does not reach them: a
  `Parser.loop` step's array is in a closure `core`'s `loopHelp` applies, and
  a folder is a function of its own (§PL10.1, §PL10.2).

So §PL8.2 is now a question about the BEAM, plus one shape everywhere. The
approaches of §PL10, re-read:

1. **The library.** `String.Parser.loop`'s documentation shows the push in
   `succeed` (§PL7); it would show a `Builder` behind the token, as
   `docs/user/performance.md` §1 does. A `core` helper that collects a
   step's results into a `Builder` (D679's `traverseResult`) means a library
   has no reason to write its own `resultFoldl`. Cheap, all targets, and
   stock Gren has the same documentation.
2. **The fork warning**, every target. Zero hits today, so it costs no one
   noise, and it names the one shape the slice leaves.
3. **The refused-loop warning**, the BEAM's. 40 hits in our own code, an
   unknown share of them small; useful only with a reason and only for the
   project's own modules, perhaps opt-in.
4. **The step warning.** Noise without knowing the caller; it would be
   right only for `Parser.loop` steps, which approach 1 addresses.
5. **A compiler route** (summaries of a step's parameter, a float-in and an
   inliner for `Parser.loop`, §PL10.1.4, §PL10.2.3). The most work, for the
   BEAM alone.
6. **D706's clause**, an `Array` on the BEAM backed by Erlang's `array`,
   surveyed if a BEAM program is found quadratic in a shape the slice makes
   linear elsewhere. These are those shapes, but in our own history, found on
   node and natively; no BEAM program has been found so.

### PL18.5 · For Gilbert

1. **§PL8.2.** *Leaning: the library (1) and the fork warning (2); no
   compiler route; D706's clause left as it stands.*
2. **The fork warning.** *Leaning: build it, every target, the project's own
   modules, with the partial application followed, and with the channel of
   §PL18.3 designed first as its own short section.*
3. **The refused-loop warning.** *Leaning: not by default. If wanted, opt-in
   for BEAM builds, once `attempt` carries its reason.*
4. **The step warning.** *Leaning: no.*

## PL19 · The line of inquiry, summarized, for Gilbert

*2026-10-14, at Gilbert's request after §PL18. He is not happy with warnings
from the compiler, since warnings are usually ignored and this is not an
error, and he is not satisfied with native and JavaScript doing so much better
than the BEAM on the same code. This section gathers §PL1–§PL18 and the
sweeps behind them in one place, says plainly what each warning would have
looked for, and sets out what else could do a warning's job. Nothing here is
newly measured or decided; every figure is from the section it cites, and
what is not measured says so. `docs/user/performance.md` §1 was brought up
to date the same day.*

### PL19.1 · How it got here

1. **The mistake.** Nine sweeps found the same shape, an
   `Array` grown one element at a time in a loop, quadratic, in Geng's own
   code, and fixed it by hand each time: about 89 loops in four
   repositories (§PL4). Gilbert asked what would stop it happening so easily,
   and set an order (`m3-sweep.md` §SW41.7): a pass that rewrites such a
   loop into an `Array.Builder` (D656), a scaling gate counted in work, a
   `let` float-in **and a warning where an accumulator grows in a loop the
   pass did not rewrite** (step 4), and a cost audit of `core` with a scaling
   assertion for users in `gren-unit-node` (step 5).
2. **The survey (D696, §PL1–§PL10).** Every growth shape was quadratic on
   every target, stock Gren's too. A pass could reach 8 of the 89 fixed loops
   with rule A, 18 with B and 26 with C. 43 were in loops no Core pass sees:
   23 `Parser.loop` steps and 20 folders of `gren-format-lib`'s
   `resultFoldl`. That half is §PL8.2, still open.
3. **The slice (§PL11–§PL15, D703–D711).** Instead of proving loops, make the
   push itself cheap: natively and on JavaScript an `Array` became a view over
   a buffer with room past its end, and a push writes in place when the array
   it is given ends where the buffer's written part ends. It reaches 80 of the
   89 by their shape, with no change to any source, at 0% on the self-compile
   and +1–5% on `geng fmt`. It cannot be built on the BEAM, where a tuple is
   written once (D518).
4. **The pass, for the BEAM (§PL16, §PL17).** D697's rules A and B, then rule
   C and D699, built as `arraytr`, in the BEAM's defaults. The loops it takes
   grow 1,024,000 elements in 0.5 s, as a hand-written `Builder` does. Its
   popping half, `arraypop`, runs on every target, since the slice leaves a
   pop pushed back quadratic.
5. **The warning, surveyed (§PL18).** A census of three kinds of warning over
   28 programs, below.

### PL19.2 · Where each target stands

Of the 89 loops fixed by hand, by the shape of each before its fix (§PL4,
§PL12.2, §PL17; read, not re-run, since the code is fixed):

| | native and JavaScript | the BEAM |
|---|---|---|
| what makes a growth cheap | the runtime, at each push, whatever the loop looks like | the compiler, when it can prove a whole loop |
| fixed loops it would have kept linear | 85: the slice's 80 and D699's 5 glue loops | about 31: rules A–C's 26 and the 5 glue loops |
| what is left | 1 fork (`recordInnerLoop`'s eager push in two `oneOf` alternatives), 3 not read | the 23 `Parser.loop` steps, the 20 folders, front pushes, `popFirst` walks, loops in a `let`, arrays handed to a function each step, `String.foldl` |
| `array-build`'s growth series at 1,024,000 | all linear: 0.06–0.07 s natively (`dict` 0.27), 0.13–0.18 s on node (`dict` 0.58) | 10 of 14 linear (0.5–1.05 s); `local`, `string`, `front`, `escape` time out at 256,000 |

**Why the BEAM is behind.** The slice is a runtime trick: whether a push may
write in place is decided when it happens, by looking at the buffer, and it
needs memory that can be written after it is made. The BEAM has neither: a
tuple is immutable, so the only cover is what the compiler can see in
advance, and the compiler sees one top-level function's loop at a time. A
loop whose push is in a closure (`Parser.loop`), in another function (a
folder), at the front, or behind a function call it cannot see into, is out
of its reach. That is not a gap in the pass that more work on the pass closes;
§PL10's compiler routes (summaries of a function's parameters, a float-in and
an inliner for `Parser.loop`) would reach some of it, at the most cost of
anything here, for the BEAM alone.

### PL19.3 · The warnings that were considered, plainly

Three, each a different question about the code. The counts are §PL18.2's,
over the self-compile, `geng fmt` and 26 ported suites.

**1. A fork: one array extended twice.**

```gren
let
    withX = Array.pushLast x acc
    withMarker = Array.pushLast marker acc
in
if isMarked x then withMarker else withX
```

or, in a parser, `succeed (Loop (Array.pushLast item acc))` in two `oneOf`
alternatives, both built before either runs. Only one of the two pushes can
write in place; the other copies all of `acc`. In a loop that is quadratic on
every target, and which push wins depends on the order the compiler puts the
bindings in, by name. A warning would say: *`acc` is extended at line a and at
line b; one of them copies it.* **Found today: none.** Every fork the sweeps
found had already been fixed. Even this one is not always a problem: a fork
outside a loop, or over a short array, costs one copy.

**2. A refused loop: the BEAM's pass could not take it.** A loop that grows an
array parameter in a way `arraytr` refuses: it is handed to a function each
step (`Array.pushLast (f acc) acc`), grown at the front, popped first, or the
loop is in a `let`. A warning would say: *on the BEAM this loop copies `acc`
at every step, because line n hands it to `f`.* **Found today: 40.** Some are
as long as their input (`Geng.Core.Link.walkFinish`, as long as the program's
definitions; `BigInt.chunks`, as long as the number); others are bounded by
something small that the compiler cannot see is small (`Toml.Table`'s path,
as deep as a table's nesting; `Json.Decode.oneOfHelp`'s errors, as many as a
`oneOf`'s alternatives). The pass does not yet say why it refused, so neither
could the warning.

**3. A growing step: a function that grows its own array parameter.** The
`Parser.loop` step and the folder of §PL10, which are not loops themselves
and are called by one. **Found today: 49,** of which the `Parser.loop` steps
in `Toml.Parse` and `Compiler.Parse.Variable` are real and the rest push once
in a function nothing calls in a loop (`FileSystem.Path.prepend`, a log's
fields). A function cannot know whether its caller loops.

And a warning needs machinery the compiler lacks (§PL18.3): the front end's
`Warning` type is never printed, a Core pass runs after the front end has
reported, and someone would have to decide whose modules a warning covers and
how to silence one.

So the only warning with no noise today is the fork, and it has nothing to
find; the one that would matter on the BEAM is noisy and cannot tell a
bounded loop from an unbounded one. That agrees with Gilbert's objection from
the other side: what a compiler can see statically is either rare or vague.

### PL19.4 · What could do a warning's job instead

Four kinds of answer, which are not exclusive. None is built.

**A. Make the shape not matter on the BEAM: a different `Array` there.**
D706 decided to survey an `Array` backed by something growable on the BEAM
only if a BEAM program were found quadratic in a shape the slice makes linear
elsewhere. Gilbert's dissatisfaction is a reason to look at it now. There is
a precedent: on 2026-10-07 the BEAM was the one target where a `String` grown
at the front was quadratic, and D608 gave it a second form, two parts with the
front reversed, beside the plain binary; the front-building series went from a
timeout to 1.7–2.0 s at 4,096,000, within five times of node
(`m3-sweep.md` §SW17, §SW18). The same move for `Array` would be a mixed
form, as JavaScript's already is (§PL14): a tuple for an array made whole, so
that `get` stays `element/2`, and a persistent tree once an array is grown,
either Erlang's `array` (a 10-way tree; what `arraytr`'s transient already is)
or a 32-way trie with a tail, as Elm's `Array` and Clojure's vector are.

- **What it would cover**, read and not measured: every push at the end,
  in any loop shape, the closure and the folder included, since nothing has
  to prove the loop; and the fork and the pop, since a persistent tree shares
  its old versions, where the slice cannot. Front pushes and `popFirst` walks
  would need an offset in the form as well.
- **What is known**: a push into Erlang's `array` costs what a `Builder`
  push costs on the BEAM (`result` 0.501 s at 1,024,000 against `builder`'s
  0.497, §PL17.4), since that is what the pass's transient is.
- **What is not known**: what reads cost on a grown array (a tree walk of
  three to six levels at a million, against `element/2`), what every reader's
  test for the form costs (D608's cost 20% on one string decoder's reads), the
  memory, and the self-compile on the BEAM. The emitted `-spec`s and the
  boundary with Erlang code would need what D610 did for strings: an array
  leaving Geng is flattened to a tuple.
- **What it changes about the targets**: the BEAM would be linear on the
  fork, which native and JavaScript are not. The `arraytr` pass would become
  a constant-factor speedup there, as it is elsewhere, or be retired.

**B. Make the right code the easy code: the library.** Most of §PL8.2's 43
were written that way because the documentation and the library made it the
obvious way. `String.Parser.loop`'s own documentation shows the push in
`succeed`; it would show a `Builder` with the push behind the token. `core`
could gain a collecting parser (`many`, or a `loop` whose step answers the
item to add) and a fold that collects what a failing step answers (D679's
`traverseResult`), so that no library writes its own `resultFoldl`. Cheap,
every target, and offered upstream, since stock Gren has the same
documentation and the same quadratics.

**C. Answer when asked: a report, not a warning.** The census already exists
inside the pass (`GENG_ARRAYTR_CENSUS`). Made a command or a flag that a
person runs when they are looking at performance, it would list, for the
project's own modules, each loop the pass refused with the reason, and each
fork, per target. Nobody is told who did not ask, so there is nothing to
ignore; it is a profiler's kind of tool rather than a compiler's. It needs the
pass to carry its refusal's reason (`attempt` answers `Nothing` today), and
nothing from §PL18.3's channel.

**D. Catch it where it happens: measure.** §SW41.7's steps 3 and 5 are
already in the order: a scaling gate counted in work (each probe and ported
suite at n and 4n, natively, failing when allocation and copying grow well
past four times), and a scaling assertion users can write in a
`gren-unit-node` test. Run on the BEAM, either finds a refused loop that
matters and passes over one bounded by a small number, which is the
distinction §PL19.3's second warning could not make. It catches every
quadratic, not only arrays, and its failure is a test the user chose to write.
A runtime counter is a cheaper relative (natively, or on the BEAM, report the
call sites that copied a large array many times, under an environment
variable); it is an idea, not surveyed.

### PL19.5 · What is left to decide

Nothing has been taken from §PL18.5. If warnings are out, these are the
questions instead; each leaning is a suggestion, not a decision.

1. **Withdraw the warnings**, all three, and amend D708 (which said the step-4
   warning would name a fork) and §SW41.7's step 4 (which keeps its float-in).
   *Leaning: yes.*
2. **Reopen D706: survey an `Array` for the BEAM that grows**, a mixed form
   after D608, measured on reads, the BEAM's suites and the self-compile
   before anything is decided. It is the only answer here to the BEAM being
   behind, rather than to finding where it is. *Leaning: survey it next.*
3. **The library (B)**: `String.Parser.loop`'s documentation, a collecting
   parser and a collecting `Result` fold in `core`, offered upstream.
   *Leaning: yes, whatever is decided about the BEAM.*
4. **A report on request (C)** or **measurement (D)**, as the way a user
   finds a quadratic. D is already in the order; C would wait for a refusal's
   reason. *Leaning: D as ordered; C only if 2 is not taken.*

## PL20 · An `Array` that grows on the BEAM: a survey (D714)

*2026-10-14. Gilbert's answer to §PL19.5's second question, given as "survey
the growable BEAM Array next", is **D714**: D706's clause is reopened, and an
`Array` on the BEAM that grows is surveyed now, before any BEAM program has
been found quadratic in a shape the slice makes linear elsewhere. §PL19.5's
other three questions are not answered yet. Nothing here is landed: the
prototype is `bench/pushlast/beam-tree/beam-tree.patch` against `c6876cd2`,
applied, built, measured and taken out again, as §PL13's native slice was
before D703. Every figure was measured on the machine §PL1 names, on OTP
27.3.4.17 (erts 15.2.7.13); sweep times are net of the BEAM's start, best of
the sweep's runs.*

### PL20.1 · What was asked, and what was found

| asked | found | § |
|---|---|---|
| Which form | **A persistent 32-way vector with a tail and a start offset**, Clojure's and Elm's vector with room at the front. In plain Erlang at 1,024,000 a push takes 0.042 s against 0.110 for stdlib's `array` (what `Builder` is today) and a tuple's quadratic 2.9 s at 64,000; a front push 0.14 s; a `popFirst` walk 0.054 s; 1.065 words an element against a tuple's 1.0 | PL20.2 |
| What it touches | **About 40 sites, none of them in emitted code but the array pattern.** No array primitive is inlined; `==` and `compare` are `core`'s, by content. The pattern is kept off a tree by D609's rule for strings: an array shorter than the longest array pattern stays a tuple | PL20.3 |
| What it buys | **Every growth shape linear on the BEAM**, where `array-build`'s four refused series, `poppush` and a `popFirst` walk were quadratic. The refused series, 11–13 s at 64,000 and a timeout at 256,000, take 0.30–0.47 s at 1,024,000; `array-forked`'s `poppush` goes from 81 s to 0.018 s at 80,000; a `popFirst` walk from 17.8 s at 64,000 to 0.49 s at 1,024,000. Without `arraytr` the loops it takes are as fast as with it | PL20.4 |
| What it costs | **Little that a probe sees.** Reads of a grown array cost what reads of a tuple do in Geng code (within 3%); 20 of `array-bulk`'s 22 series are within 3% at 4,096,000. A one-off slice that drops a few elements of a long tuple converts it, +37% for `slice 1 (n − 1)` and +27–32% for `intersperse`. `dialyzer` loses one dead branch it saw through `tuple_size` | PL20.5 |
| What it leaves | The BEAM ahead of native and JavaScript on forks, drop-then-push and `set` loops; `arraytr` with nothing left to do on the BEAM; `Builder` still stdlib's `array`; D605's arrays past 2^24 within reach | PL20.6 |

### PL20.2 · The forms, measured in plain Erlang

`bench/beam-array/vec.erl` measures a flat tuple (today), stdlib's `array`
(`ea`, a 10-way tree, what C7's transient is on the BEAM, §PL16.1) and a
32-way persistent vector (`v32`). `bench/beam-array/dq.erl` is `v32` with a
start offset (`dq`), so that it grows and shrinks at both ends. Each holds
itself to a list before it measures, `dq` by 126,000 random pushes, pops,
sets and reads at both ends. 1,024,000 elements, best of five, seconds:

| | tuple | `ea` | `v32` | `dq` |
|---|---:|---:|---:|---:|
| push at the end, n times | 2.92 at 64,000 | 0.110 | 0.044 | 0.042 |
| push at the front, n times | — | — | — | 0.143 |
| `popFirst` walk | — | — | — | 0.054 |
| two pushes onto one version, one kept | — | — | 0.069 | — |
| pop and push back, every other step | — | — | 0.051 | — |
| n reads in order | 0.0107 | 0.049 | 0.026 | 0.027 |
| n reads in order, through a test of the form | 0.0110 | — | — | — |
| n reads at random | 0.042 | 0.118 | 0.070 | 0.063 |
| one fold | 0.0073 | 0.0133 | 0.0072 | 0.0076 |
| n sets at random | 2.00 at 64,000 | — | 0.63 | — |
| made from a tuple / made into one | — | — | 0.041 / 0.014 | — |
| words an element | 1.00 | 1.23 | 1.065 | 1.065 |

**How it works.** The last up to 32 elements are a tuple of their own, the
tail, and a push copies it (at most 32 words) or, when it is full, moves it
into the tree, copying one path of 32-wide tuples. The tree is a tuple of up
to 32 children at each level, each sized to what it holds, so a million
elements are four levels. A read walks the path; a set copies it. The start
offset makes a `popFirst` an addition, and a push at the front writes slot
`Start − 1`; when `Start` is 0, the tree gains a root with the old root as its
last child and 31 empty ones before it, so there is room at the front again,
and the copy that costs is paid once per factor of 32. Every old version is
left as it was, which is why two pushes onto one version cost no more than
one: the property the slice lacks (§PL13.4).

**Why not the others.** `ea` is a 10-way tree with no tail: every push walks
and copies its whole path, 2.5 times `v32`'s, and every element costs 23% more.
A tuple with a short list beside it for what was pushed would make a push
O(1) but a read of a recent element O(the list), and flattening the list
whenever it grows past a constant is O(n) each time. A form that is a tree at
every length would make every small array slower to read and every literal a
tree.

**Telling the forms apart.** Any tuple is an `Array`, so the tree must not be
one: it is `[{Cnt, Start, Shift, Root, Tail}]`, a list of one, which
`is_tuple` tells from a tuple in a guard. The read through that test costs 3%
over `element/2` alone (0.0110 s against 0.0107). An improper list,
`[Cnt | {…}]`, is a word shorter, and was the first version; `dialyzer` warns at
every cons of one, in 33 of the gate's interop cases.

### PL20.3 · What it touches

A census of the BEAM backend, its runtime and every package with Erlang
externs found about 40 sites that assume an `Array` is a tuple:

- **The runtime's array primitives** (`geng_prim.erl`, 7 `arr_`, and
  `tr_from_array`), and five places that turn an array into a list:
  `str_from_codepoints`, `task_concurrent`, `task_race`, `task_parallel`. Each
  dispatches on the form.
- **The array pattern.** `Emit` writes `when xs is [ a, b ] ->` as the tuple
  pattern `{A, B}`, nested anywhere in a pattern. A tree never matches one.
  D609 met the same thing for strings and answered it with a length: a string
  is one binary until it is longer than the longest string literal in a
  pattern. So here: `geng_limits:arr_tree_from()` is 64, or one more than the
  most items any array pattern in the program has (`Emit.treeFrom`, beside
  `partsFrom`), and an array shorter than it is always a tuple. Every
  operation that can shrink a tree below it answers a tuple.
- **Leaving Geng.** `Inbound.convertedOut` gains `Array`, so every array that
  goes to Erlang code (an extern's argument, a root's answer, a server's
  reply) is flattened to a tuple by the walk D610 made for strings; the four
  externs that read an array (`geng_log`, `geng_supervisor`, `geng_statem`,
  `geng_upgrade`) need nothing of their own. Arrays coming in are tuples.
  `geng_in`'s two checks accept a tree, which only Geng's own state can hold,
  on an upgrade's migration (D458).
- **`-spec`s.** An `Array` is `geng_prim:arr()`, the union of the two forms,
  as a `String` is `geng_prim:str()` (D608).
- **Nothing else.** No primitive is inlined (`Prim.geng` inlines integer
  arithmetic, `str_eq` and five task nodes). `==` and `compare` on arrays are
  `core`'s `Eq` and `Ord` instances, element by element through the
  primitives, and `Dict` and `Set` order through `Ord`, never Erlang term
  order. `Debug.toString` is Geng code. The runtime's generic walkers
  (`geng_rt`'s `sources_in` and `mark`, `geng_in`'s `touches`) walk lists as
  well as tuples.

**When an array becomes a tree.** A push, an append or a set onto a tuple at
least `arr_tree_from()` long makes it a tree; so does a slice of one that
drops at most 32 elements, the step of a `popFirst` or `popLast` walk. Any
other slice of a tuple copies its range, and two tuples neither of which is
short are joined as one tuple, as they always were, so that a one-off
operation on an array made whole costs what it did. An array made whole
(a literal, `Array.map`, `Builder.toArray`) is a tuple. The rules are in the
patch's comments; a first version made a tree of any slice keeping a quarter
and of any append, and `array-bulk`'s `append` was 66% slower and `takeFirst`
51% (§PL20.5).

**Held** by `bench/pushlast/beam-tree/arrmodel.erl`, which holds the
primitives to a list by 62,200 random operations, every old version checked
unchanged after what was made from it and every array under 64 checked a
tuple; and by the gates below.

### PL20.4 · What it buys

`./sweep.py run --probe array-build,array-forked,array-read,array-slice,array-bulk
--targets beam` on the prototype
(`bench/sweep/results/2026-10-14-pl20-after2.tsv`), against HEAD built and
swept the same day (`2026-10-14-pl20-before-*.tsv`) and §PL17's run for
`array-build` and `array-forked` (`2026-10-13-pl17.tsv`). `array-slice` and
`array-retain` were run on the BEAM for this, whose `probe.toml`s name only
native and node. A new probe, `library/array-read`, grows an array by pushes in
a `let` loop, which `arraytr` does not take, or makes it whole by
`Array.initialize`, and reads it five times over. Net seconds:

| series | before, 64,000 | before, 256,000 | after, 1,024,000 |
|---|---:|---:|---:|
| `array-build`'s `escape`, `front`, `local`, `string` | 11.2–12.8 | timeout | 0.30–0.47 |
| `array-build`'s eleven others (`builder` among them) | — | — | 0.34–0.89, before 0.35–0.91 |
| `array-forked` `poppush`, 80,000 | 81.2 | | 0.018 |
| `array-forked` `two`, 80,000 | 0.024 | | 0.022 |
| `array-read` `pushed`, `get`, `scatter`, `fold` | 13.0–13.3 | timeout | 0.28–0.34 |
| `array-read` `whole`, the same three | — | — | 0.28–0.32, before 0.27–0.32 |
| `array-slice` `walk`, `drop` | 17.8 | timeout | 0.49 (3.5 at 4,096,000) |

Every growth shape the BEAM had quadratic is linear, and the shapes the slice
leaves quadratic natively and on JavaScript (`poppush`, D708) are linear on
the BEAM. With `GENG_CORE_PASSES` naming the BEAM's passes without `arraytr`
(`2026-10-14-pl20-after-noarraytr.tsv`, the first version of the patch), all
fifteen `array-build` series take 0.32–0.96 s at 1,024,000, as with it: the
loops `arraytr` takes are as fast without it.

Natively and on node, `array-read` takes 0.022–0.046 s and 0.034–0.123 s at
1,024,000 (`2026-10-14-pl20-array-read-native-node.tsv`). The BEAM stays
three to thirteen times slower on the same work, a constant factor, as on
every other probe.

The `array-slice` step from 1,024,000 to 4,096,000 is slope 1.4. The heap is
past a gigabyte there, where the BEAM spends as long in the kernel as in the
program (register M7's BEAM heap item, D599); it was not looked into further.

### PL20.5 · What it costs

- **Reads.** In Geng code a read is a call into `geng_prim`, and the test of
  the form and the walk of a four-level tree are lost in it: `array-read`
  reads a grown array within 3% of a tuple, and a tuple as fast as before
  (0.276–0.317 s against 0.274–0.320). `array-bulk`'s 22 series, every one
  reading through the primitives, are within 3% of before at 4,096,000 but
  two.
- **A one-off slice of a long tuple that drops a few elements** makes it a
  tree, which costs a conversion and leaves the reads after it on the tree:
  `slice 1 (n − 1)` takes 1.34 s at 4,096,000 against 0.98 (+37%), and
  `intersperse`, which drops the first element and then pushes it onto the
  front of what it built, 5.71 s against 4.34 (+32%; +26% at 1,024,000). A
  third form, a view over a tuple, would make these O(1) and leave reads on
  the tuple; it is not built.
- **The first version, measured more widely** (`2026-10-14-pl20-after-reads.tsv`
  against `before-reads`): `array-sort`, `dict-build` and `json`, 36 series,
  within the noise at 1,024,000 and 4,096,000; `array-builder-hint`'s `int`
  series 5–15% slower (0.234–0.254 s at 1,024,000 against 0.207–0.222), its
  `string` series level. `array-builder-hint` was not run on the second.
- **Memory.** 1.065 words an element in a tree against 1.0 in a tuple;
  `array-retain`, sixteen arrays each sliced to an eighth or a half, peaks at
  388 and 664 MB against 390 and 636. A view keeps a dropped front alive up
  to four times what it holds, D705's quarter rule, as natively.
- **`dialyzer`** knew an array's length was never negative from
  `tuple_size`; with two forms it does not, and `interop/process-remote`'s
  recorded dead branch (§TT18) is no longer seen. Its `case.json` would drop
  the line.

**The gates on the prototype**: `beam` holds its 270 runtime rules, the
link on 179 of 191 programs, and `dialyzer` over `prim-coverage` with its 10
dead clauses, and fails only on `process-remote`'s line above; `run -t
geng-beam` passes 224, diverges on the 3 recorded, skips 45; `suites` passes
the seven BEAM suites with their counts, in 56 s against 64 s on HEAD. The
other gates were not run: nothing native or JavaScript changed.

### PL20.6 · What it leaves

- **The targets, after it.** On the BEAM every row of
  `docs/user/performance.md` §1's table would be linear but `insert` and
  `remove` in the middle, which copy on every target, and `set`, which is
  O(log n) here and a copy natively and on JavaScript. Natively and on
  JavaScript forks and drop-then-push stay quadratic (D708). The BEAM would be
  the target with fewest quadratic shapes, still several times slower than
  native and node on what all three do in linear time.
- **`arraytr`.** Rules A, B and C buy nothing the tree does not (§PL20.4);
  `arraypop` still buys the glue loop natively and on JavaScript. Either the
  BEAM's defaults drop `arraytr` or keep it as a constant factor; its corpus
  case and `geng-hs-arraytr` hold it on node either way.
- **`Builder`** is still stdlib's `array`, a push 2.5 times the tree's in
  plain Erlang. Making C7's transient the tree is a second step; its
  `tr_set` past the live length (`Array.sort`'s merge) is the one thing the
  tree does not do.
- **D605.** An `Array` past 2^24 − 1 elements cannot be a tuple, and D605
  decided it would be held in chunks past that and stay a tuple below. The
  tree is that form. With this patch a grown array of any length is a tree;
  what is still a tuple at any length is what is made whole
  (`tr_to_array`, the externs' `list_to_tuple`), which would answer a tree
  past the limit.
- **The warnings.** §PL19's question narrows again: with the BEAM linear on
  every shape, the fork is the one shape left quadratic anywhere, natively and
  on JavaScript, with nothing in today's code that has it (§PL18.2).

### PL20.7 · For Gilbert

1. **Land the tree on the BEAM?** *Leaning: yes, as the patch has it, with
   `array-slice` and `array-retain` gaining the BEAM as a target,
   `array-read` and `array-forked`'s expectation on the BEAM held, and
   `process-remote`'s dead branch dropped.*
2. **`arraytr` on the BEAM.** *Leaning: take it out of the BEAM's defaults
   when the tree lands, so one mechanism covers the BEAM, and keep the pass
   and its target for `arraypop`.*
3. **`Builder` as the tree, and D605 with it.** *Leaning: a second step
   after 1, measured on `array-builder-hint` and `array-sort`, whose
   transients are `Builder`s.*
4. **A view over a tuple**, for the one-off slice. *Leaning: no, until a
   program is found paying for it; register it with the two figures above.*

## PL21 · Landed: the tree on the BEAM, and Gilbert's answers (D715–D721)

*2026-10-14. Gilbert took every leaning of §PL19.5 and §PL20.7 ("I accept
your leanings"). §PL20's patch landed as it was measured, with `arraytr` out
of the BEAM's defaults. Figures are from the machine §PL1 names, with the
fork at the commit this section lands with.*

### PL21.1 · The decisions

- **D715** (§PL20.7.1): on the BEAM an `Array` is a tuple, or, once it is at
  least `geng_limits:arr_tree_from()` long (64, or one more than the longest
  array pattern in the program) and has been grown, sliced or set, the
  persistent 32-way tree of §PL20.2. `beam-tree.patch` landed unchanged;
  `array-slice` gains the BEAM as a target (`array-retain` does not, §PL21.2),
  and `interop/process-remote` drops its `dialyzer` line (§PL20.5). D706's
  clause is spent.
- **D716** (§PL20.7.2): `arraytr` leaves the BEAM's defaults, which now run no
  `Array` pass; `Core.Pass` keeps it, `GENG_CORE_PASSES` names it, and
  `corpus/accept/array-transient` and `geng-hs-arraytr` hold it on node.
  Natively and on JavaScript `arraypop` stays (D713).
- **D717** (§PL20.7.3): `Builder`, C7's transient, becomes the tree on the
  BEAM next, with D605's item, measured on `array-builder-hint` and
  `array-sort` (register).
- **D718** (§PL20.7.4): no view over a tuple until a program is found paying
  for the one-off slice; registered with §PL20.5's two figures.
- **D719** (§PL19.5.1): no warnings, of the three §PL18 surveyed or any
  other kind about cost. D708 is amended: the forked shapes stay quadratic
  natively and on JavaScript, D699 (D712) covers the pop-then-push in one
  `when`, and nothing names a fork. §SW41.7's step 4 keeps the `let`
  float-in and drops its warning. The census `GENG_ARRAYTR_CENSUS` stays in
  the pass as a report a developer of Geng runs.
- **D720** (§PL19.5.3): the library fix, B of §PL19.4: `String.Parser.loop`'s
  documentation, a collecting parser and a collecting `Result` fold in
  `core`, offered upstream (register).
- **D721** (§PL19.5.4): a user finds a quadratic by measuring, as §SW41.7's
  steps 3 (a scaling gate counted in work) and 5 (each `core` function's
  cost in its documentation, a scaling assertion in `gren-unit-node`) have
  it; no report on request, C of §PL19.4.

### PL21.2 · What the landed build measures

`./sweep.py run --probe array-build,array-forked,array-slice,array-retain,array-read,array-builder-hint
--targets beam` on the landed build (`bench/sweep/results/2026-10-14-pl21.tsv`),
against §PL17's (`2026-10-13-pl17.tsv`, `arraytr` in the defaults) and
§PL20's runs. Net seconds:

| series | before the tree | landed, 1,024,000 |
|---|---:|---:|
| `array-build`'s `escape`, `front`, `local`, `string`, which `arraytr` refused | timeout at 256,000 | 0.28–0.47 |
| `array-build`'s nine others `arraytr` took, now without it | 0.35–0.84 | 0.31–0.79 |
| `array-build` `builder` | 0.35 | 0.37 |
| `array-build` `glue` (D712's shape) | 0.91–1.05 | 0.87 |
| `array-forked` `poppush`, `two`, 80,000 | 81.2, 0.024 | 0.024, 0.031 |
| `array-slice` `walk`, `drop` | 17.8 at 64,000 | 0.48 (2.19–2.24 at 4,096,000) |
| `array-read` `pushed`, `whole` | 13.0–13.3 at 64,000, 0.27–0.32 | 0.28–0.35, 0.28–0.31 |
| `array-builder-hint` `int` | 0.207–0.222 | 0.217–0.229 |
| `array-builder-hint` `string` (not `repeat`) | 1.86 | 1.86–1.90 |

With `arraytr` out of the BEAM's defaults every growth shape is linear on
the tree alone, as §PL20.4 found with the pass named away. `array-slice`'s
step to 4,096,000 is slope 1.1 here, where §PL20.4's run was 1.4.
`array-builder-hint`'s `int` series are within 5% of HEAD's, where the first
version of the patch was 5–15% slower; nothing in `Builder` changed (D717 is
next). Its four `string` series other than `repeat` reach the sweep's 4 GB
cap at 16,384,000 on the BEAM, as they did at HEAD before the tree
(`2026-10-14-pl20-before-reads.tsv`).

**`array-retain` stays native and node's.** On the BEAM `eighth` is linear,
but `half` grows at slope 1.52 to 1,024,000 (9.2 s, 658 MB), as it did on
tuples (9.1 s): the collector copying a heap that holds sixteen halves
(register M7's BEAM heap item, D599), not the slice. Taking the BEAM as a
target, as §PL20.7.1 leaned, would flag it on every run, so its `probe.toml`
says why it does not.

**Past D605's limit.** A copy of `array-read` run at 17,000,000, past the
BEAM's largest tuple (2^24 − 1), pushes them in a `let` loop and folds them:
10.8 s net and 685 MB, beside the gates, where a tuple would have raised
`badarg`. Not kept as a probe: its point is one size.

**The model.** `bench/pushlast/beam-tree/arrmodel.erl` holds the landed
`geng_prim` to a list, as it held the patch.

### PL21.3 · The gates

All eleven a non-syntax change needs pass, in 2,948 s: `suites` 31 of 31;
`run`'s 3,264 case-runs have 47 diverges, every one recorded, 2,822 pass and
395 skip; `core-golden` checks 182 items with no Core moved, since its
goldens are not the BEAM's passes; `cache` 182; `fmt` changes no Core;
`wire`; `native` 11 programs; `embed` 129 pass and 7 skip; `proto` 31;
`resolve` 10; and `beam` holds its runtime rules and the link, with
`interop/process-remote`'s `dialyzer` line dropped (§PL20.5). `fmt-fuzz`
did not run: the syntax Geng takes is unchanged.

## PL22 · `Builder` as the tree, D605's rest, and the library (D722–D724)

*2026-10-14. D717 and D720 built, as §PL21 registered them. Figures are from
the machine §PL1 names, with the fork at the commit this section lands with,
on the BEAM the sweep pins; sweep times are net of the BEAM's start.*

### PL22.1 · What was done, and what was found

| asked | found | § |
|---|---|---|
| D717: `Builder`, C7's transient, as the tree | **Built, with a focus.** The plain tree made every `Builder` and whole-array function 10–50% faster and `Array.sort` 35–66% slower at its largest sizes; holding the leaf being written apart (the *focus*) makes a merge pass copy one path per 32 writes, and the sort half as long as on stdlib's `array` | PL22.2 |
| D605's rest: what is made whole past 2^24 − 1 | **A tree.** `tr_to_array`, the task primitives, `geng_table`'s rows and an upgrade's arrays answer a tree past the largest tuple, and an append of two long tuples or an insert at the limit makes one; below it, what is made whole is a tuple as before | PL22.3 |
| D720: the library | **`String.Parser.many`, `Result.sequenceMap`, and `loop`'s documentation**, in `core`, with 12 tests; on stock Gren the documented loop takes 12.9 s for 80,000 statements, and the report offering all three upstream waits for review | PL22.4 |

### PL22.2 · The transient (D722)

**D722: on the BEAM C7's transient is the `Array`'s own tree (D715),
`{geng_tr, Live, Tree, Focus}`, where it was stdlib's `array`.** `Tree` is
`empty` or a tree of at least `Live` slots (`tr_set` past `Live` pads with
`undefined`, as JavaScript's `trSet` may write past its length), and `Focus`
is `none` or `{Base, Leaf}`, a leaf of the root being written. `tr_from_array`
of a tree is the tree, of a tuple one pass over it; `tr_to_array` answers a
tuple below the largest tuple (§PL22.3). Nothing in `core` writes past
`Live`: §PL20.6 named `Array.sort`'s merge as doing so, but both its
transients are the whole array.

**The plain tree, measured first** (`bench/sweep/results/2026-10-14-pl22-after.tsv`
against `2026-10-14-pl22-before.tsv`, HEAD the same day): `array-bulk`'s 22
series 5–43% faster at 4,096,000, `flatten` most; `array-builder-hint`'s int
series 26–27% at 16,384,000 and `repeat` 51%. `array-sort` was level at
1,024,000 and 35–66% slower at 4,096,000 (`sort` random 65.7 s against 40.4),
`sortBy` from 1,024,000 (13.3 s against 8.2). In plain Erlang
(`bench/pushlast/beam-tree/sortb.erl`, `Array.sort`'s merge passes over the
primitives), 4,096,000 random elements took 67.8 s on the tree, 31.2 s user
and 40.9 s system, against 43.6 s on `array`, 23.1 and 24.0. A set copies a
path of 32-wide tuples, about 165 words, where `array`'s 10-wide path is
about 66, and the merge's n log n sets make the heap §SW12.2 item 5 (D599)
found faulting its pages again.

**The focus.** A write to a leaf of the root is a `setelement` of the leaf,
kept beside the tree; the leaf goes back, one path copied, only when a write
lands in another leaf or the transient is read whole, and `tr_get` reads the
focus first. A merge pass writes its slots in order, so 32 writes cost one
path and 32 leaf copies, about 40 words each. Every version keeps its own
leaf, so the transient stays persistent. The sort above takes 22.8 s,
15.0 user and 10.6 system. `trmodel.erl` holds the transient to a model by
random pushes, sets, writes past the end and runs of consecutive writes, from
`tr_new`, a tuple and a tree, every old version checked after what was made
from it; `arrmodel.erl` holds the array primitives as before.

**Measured with the focus** (`2026-10-14-pl22-focus.tsv`):

| series | before | D722 |
|---|---:|---:|
| `array-sort` `sort`, `sortWith`, four orders that do work, 4,096,000 | 37.5–40.4 | 20.1–22.2 |
| `array-sort` `sortBy`, the same orders, 1,024,000 / 4,096,000 | 8.1–9.3 / 42.1–45.0 | 3.5–3.9 / 22.2–24.2 |
| `array-sort`, already in order or all equal, 4,096,000 | 0.99–4.0 | 0.95–2.8 |
| `array-bulk`, 22 series, 4,096,000 | | 1–40% faster, `flatten` 5.72 → 3.41 |
| `array-builder-hint` int, 16,384,000 | 3.97–5.88 | 3.16–3.22 |
| `array-builder-hint` string, 4,096,000 | 7.99–8.20 | 6.94–7.03 |
| `array-build`'s fifteen series, 1,024,000 (against §PL21) | 0.31–0.87 | 0.26–0.82 |

`array-bulk` and `array-builder-hint` are a few points short of the plain
tree's gain, the focus test on every push. The sorts still flag their growth
at slope 1.6–1.7 to 4,096,000, as they did on `array` (1.5–1.7): user time
grows as n log n and system time with the heap, D599's item. `array-bulk`'s
`intersperse` now flags at 1.26: its 4,096,000 point is unchanged (4.03 s
against 4.06, D718's one-off slice), and its 1,024,000 point is 15% faster.
Memory is within a few percent but for the int series at 16,384,000, 2.18 GB
against 1.58: the tree's 1.065 words an element, and its interior tuples
freed later than `array`'s.

### PL22.3 · Past the largest tuple (D723)

**D723: an array the runtime makes whole is a tuple if a tuple can hold it,
and a tree past 2^24 − 1 elements (`?TUPLE_MAX`).** `geng_prim:arr_from_list`
is the one place that decides, used by `tr_to_array`, the results of
`task_concurrent` and `task_parallel`, `geng_table`'s rows, and `geng_in`'s
check of a tree an upgrade migrates, which flattened it to a tuple; where the
elements are believed (`geng_in:tuple`) the tree is kept as it is. An append of two long tuples whose sum is past the limit
pushes onto a tree, an insert into a tuple at the limit makes it one, and
`ga_from_list` builds a tree from a list in one pass, where it built a tuple
first. `trmodel.erl`'s last case pushes 16,777,255 elements onto a transient
and holds the answer to a tree, appends two tuples past the limit, inserts
into one at it, and makes a list past it an array. D605's item is closed:
what an Erlang extern hands in is a tuple, which cannot be past the limit,
and what leaves Geng for Erlang is flattened to a tuple (F2), which past the
limit raises `badarg`, as Erlang code could not hold it either.

### PL22.4 · The library (D724)

**D724: `core` gains `String.Parser.many` (and `String.Parser.Advanced.many`)
and `Result.sequenceMap`, and `String.Parser.loop`'s documentation says what
a push costs.**

- **`many : Parser a -> Parser (Array a)`**: zero or more items, collected in
  a `Builder`. It stops at the first item that fails without chomping, as
  `oneOf` moves on, and at one that succeeds without chomping, whose answer is
  not kept, so `many (succeed 1)` answers `[]` rather than looping; an item
  that fails after chomping fails it. Written on `Advanced`'s `PStep`
  directly, one call of the item per element.
- **`Result.sequenceMap : (a -> Result err ok) -> Array a -> Result err (Array ok)`**,
  beside `sequence`: D679's `traverseResult`, which stops at the first `Err`.
  For a step that adds several elements, answer an `Array` and flatten it;
  `resultConcatMap` is not added.
- **`loop`'s documentation** keeps its example, whose push runs in the
  function `keep` applies and is linear on every Geng target, and says why:
  a push written into `succeed` runs when `oneOf` builds its alternatives,
  so two such alternatives fork the array each step. It points at `many`,
  `sequence` and `Array.Builder`.

The names are this section's; nothing upstream has them. `core`'s suite
gains 12 tests (`Test.Result`, `Test.String.ParserCombinators`), 863 in all.
The performance guide's fold and parser sections name both.

**Upstream.** Stock Gren's `Array.pushLast` copies, so the documented example
itself is quadratic there: 192 ms for 10,000 statements and 12.9 s for 80,000,
against 157 ms and 1.3 s with a `Builder`; a `resultFoldl` that pushes, 21 ms
and 11.9 s, against 1 ms into a `Builder`
(`~/prj/gren-bug-reports/2026-10-14-parser-loop-example-quadratic`, `gren`
0.6.6, `core` 7.6.0). `docs/upstream/core-parser-loop-example-quadratic.md`
proposes the documentation, `many` and `sequenceMap` together, and waits for
review; nothing like it is open on `gren-lang/core`.

### PL22.5 · The gates

All eleven a non-syntax change needs pass. `suites` 31 of 31, `core` at its
new 863; `run`'s 3,264 case-runs have 47 diverges, every one recorded, 2,822
pass and 395 skip; `beam` holds its runtime rules and the link; `embed` 129
pass and 7 skip; `native` 11 programs; `cache` 182; `proto` 31; `resolve` 10;
`wire`, whose coverage and size reports count the new `core` code.
`core-golden` and `fmt` moved only the dependency digests of the three
`core` modules D724 changes, `Result`, `String.Parser` and
`String.Parser.Advanced` (16, 8 and 124 per-case rows of
`passed/deps.sha256` and `mono/deps.sha256`), re-recorded; no case's Core
moved. `fmt-fuzz` did not run: the syntax Geng takes is unchanged.
