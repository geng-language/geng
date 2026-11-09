# M3 · Reading a byte: a survey

Status: **survey, written 2026-09-30, before any code in `core`.** It comes
from Gilbert's review of D533 (`m3-os.md` §OS17): a `Path` is bytes, and its
`Text` variant, a UTF-8 path held as a `String`, exists only because `core`
gives no cheap way to read a byte. The proposal is one representation, bytes,
with what `Bytes` lacks added to `core` first, and this survey measures what
that is and what it costs. Figures are from the machine of `m3-os.md`: Linux
6.8.0, an AMD Ryzen 7 8845HS, native code under clang 21 at `-O2` with Boehm
as D520–D523 left it, node v22.23.2, OTP 27. The programs are in
`bench/bytes-access/`.

Governing decisions: **D528** (`Path` and operating-system strings are bytes),
**D533** (what a `Path` is), **D232** and **D233** (`m1b-bytes-prim.md`: widths as
Geng over `bytes_get_u8`, and the eight `Bytes` primitives), **D342**
(`m1b-narrow-int.md`: an 8-bit decoder answers `UInt8`), **D487** (no inliner
on JavaScript), and `core.md` §615 (`@prim` only in `core`).

---

## BA1 · What was asked, and what was found

| found | § |
|---|---|
| **the primitives exist.** `bytes_get_u8` and `bytes_slice` are on every backend, and `Bytes.Decode` is written over them. `core` does not expose them, and no document decided it should not: nothing needed them (`m1b-narrow-int.md` §NI2.3) | BA2 |
| reading a MiB through `Bytes.Decode` takes **70 ms natively, 37 on node and 401 on the BEAM**. Through `get` it takes **under 1 ms, 10 and 14** | BA3 |
| splitting 100,000 paths at `/`, as `Os.Path`'s `Raw` does it today, takes 576 ms natively. With `get` and `slice` it takes **26 ms, level with `String.split`'s 29**, which is what a `Text` path does | BA3 |
| on node, `get`'s `Maybe` is the cost: **a `Just` a byte is 14× the read**. The native inliner removes it, and D487 took the inliner off JavaScript | BA4 |
| **45% of the native self-compile is decoding its stage** through `Bytes.Decode` (`Protobuf.Decode.canonical`, inclusive), 29% in `Decode`'s own `loop`, `map` and `andThen` | BA5 |

---

## BA2 · What exists, and who reads bytes

`core`'s `Bytes` exposes `empty`, `isEmpty`, `length`, `Endianness`,
`getHostEndianness`, `fromString`, `toString` and `flatten`. Its primitives
are D233's eight: `bytes_length`, `bytes_get_u8`, `bytes_slice`, `bytes_eq`,
`bt_new`, `bt_set_u8`, `bt_set_bytes` and `bt_to_bytes`, each with a `js`,
an `erlang` and a C body (`geng_prim.h`). `bytes_get_u8` is `getUint8` on a
`DataView`, `binary:at` and an array index; `bytes_slice` is a `DataView` on
the same buffer, `binary:part` and a view on the same block, all O(1).
`toArray`, a Geng loop over `bytes_get_u8`, is private to `Inspect`. So a
program, and every package but `core`, reads a byte only through a decoder.

Who reads bytes one at a time today, outside `core` and the corpus's own
`Bytes` cases:

| where | what | how |
|---|---|---|
| `packages/core-wire`, `Geng.Core.Wire` | the varints of the Core wire format, which every compile and the self-compile read | `Decode.unsignedInt8` in a `Decode.loop` |
| `packages/protobuf`, `Protobuf.Wire` and `Protobuf.Decode` | varints, and `toInts` | the same |
| `packages/os`, `Os.Internal` | `octets` (every byte into an `Array Int`) and `slice` (two `Decode.bytes`), for `Os.Path`'s `Raw` and `repair` | the same |
| `gren-toml` | whether a file starts with a byte-order mark | `Decode.map3` of three bytes |
| `accept/os-env`, `accept/os-non-utf8-name` | a hex dump | a `Decode.loop` |

And the other direction, `Bytes` from bytes a program computed, is
`Encode.sequence` of `Encode.unsignedInt8`s (the compiler's `Proto.Lexer`,
`accept/os-non-utf8-name`).

## BA3 · What a byte costs

`bench/bytes-access/src/Access.geng`, one source built for all three
backends. `get` and `slice` are a prototype applied to a worktree of `core`
(`bench/bytes-access/prototype.patch`, `.harness-work/core-bytes-access`):

```gren
get : Int -> Bytes -> Maybe Int         -- Nothing outside the bytes
slice : Int -> Int -> Bytes -> Bytes    -- each end clamped to the bytes
indexOf : Int -> Int -> Bytes -> Maybe Int   -- a byte, from an offset: Geng over bytes_get_u8
```

Each workload is run seven times inside the program and the best is printed
with a check value, which every backend agrees on. `./run.py`, milliseconds:

| | native | node | BEAM |
|---|---:|---:|---:|
| the sum of 1 MiB, `Decode.loop` | 70 | 37 | 401 |
| the sum of 1 MiB, `get` | <1 | 10 | 14 |
| the sum of 16 MiB, `get` | 4 | 161 | 231 |
| 200,000 varints, as `core-wire` reads them, `Decode` | 66 | 47 | 381 |
| 200,000 varints, `get` | 3 | 11 | 34 |
| 100,000 paths split at `/`, as `Raw` does it: `octets` and `slice` through `Decode` | 576 | 511 | 4,106 |
| the same, `get` and `slice` | 26 | 116 | 210 |
| the same, `indexOf` and `slice` | 30 | 80 | 204 |
| the same walk as `get`'s, counting runs and slicing nothing | 5 | 50 | 70 |
| the same text, `String.split "/"` (a `Text` path) | 29 | 16 | 85 |

- **`Decode` a byte at a time is 20× to 100× `get` on every backend.** A
  decoder is a function called for every step, answering a `Good` record of
  the offset and the value (`m1b-bytes-prim.md` §BY2), and a `Decode.loop`
  adds the step's `Loop` and its state; which of those each backend manages
  to remove was not looked at.
- **Natively, bytes are as fast as text.** `get` and `slice` split a path in
  the time `String.split` takes, so a `Path` of bytes alone costs a native
  program nothing that `Text` saves it. That is the case `os` is built for at
  M3 (D526: `c` rows only).
- **On node and the BEAM, `String.split` is still ahead**, 7× and 2.5×, and
  those are the backends an `os` with `js` and `erlang` rows would add. On the
  BEAM the walk is 70 of the 210 ms and `binary:part` the rest. node's gap is
  BA4.
- **`indexOf` written in Geng** does not change the native or BEAM rows, and
  takes 116 to 80 on node, since it answers one `Maybe` a search rather than
  one a byte. As a primitive it would be `memchr`, `Uint8Array.indexOf` and
  `binary:match`; that is a new primitive on three backends and was not built.

## BA4 · node pays for the `Maybe`

The emitted JavaScript for the sum is what one would write: a `while (true)`
loop around `$core$$Bytes$get$(index, bytes)`, which answers
`{ $: 'Just', a: bytes.getUint8(index) }`. A plain JavaScript loop over 16 MiB
(`node`, best of seven) separates the costs:

| | ms per 16 MiB |
|---|---:|
| a function answering `{ $: 'Just', a: dv.getUint8(i) }`, matched by the loop | 99.6 |
| `dv.getUint8(i)` directly | 7.1 |
| `u8[i]` on a `Uint8Array` | 7.8 |
| 419,000 slices as `new DataView` | 20.9 |
| the same as `Uint8Array.subarray` | 8.7 |

So `DataView` is not the cost: the `Just` is, and V8 does not remove it
across the call. With the inliner turned back on for this program
(`GENG_CORE_PASSES` naming it), `get` is opened in the loop and the match on
its `Just` goes; the sum of 16 MiB takes 93 ms rather than 161, and the
varints 6 rather than 11. What is left is `index >= 0 && index < length`,
which the JavaScript backend emits as a function called in place
(`function () { … }()`) on every byte: `pre-m3-js.md` §JS7's second way to
remove such blocks, not built.

Natively neither happens: the inliner opens `get` and the constructor never
exists.

*Decided 2026-10-10 as D660 (`m3-sweep.md` §SW32.2): a narrow inliner on
JavaScript, surveyed first; the general answer is a refinement-typed `getAt`
at M4.*

*Built 2026-10-20 as D792 and D793 (`m3-js-inline.md`): the `Just` and the
function called in place are both gone from a `get` loop on node.*

## BA5 · The self-compile is half decoding

`perf` over `bench/native-self`'s clang build, compiling its own 85-file
stage (children included):

| | share |
|---|---:|
| `Protobuf.Decode.canonical`, reading the stage | 45% |
| `Bytes.Decode`'s `loopHelp`, `map` and `andThen` | 29% |
| `Geng.Core.Wire`'s `expr`, `node`, `bind` and `binds`, building Core from what was read | about 8% |

So `§NA32.2`'s "compile" time, which starts after the files are read, is
nearly half turning 3.9 MB of wire format into Core, and most of that is
`Decode` stepping a byte at a time. `get` is not a drop-in for a decoder:
`Protobuf.Decode` composes decoders, and a message's structure is what
`Decode` is for. Two ways, not exclusive:

1. **The byte-level loops in `core-wire` and `protobuf` move to `get`**: the
   varint, and a length-delimited field as `slice`. BA3's varint row says 22×
   natively for that step. How much of the 45% it is was not measured.
2. **`Bytes.Decode` stops allocating a step**: the register's other way out
   (`open-items.md`, "`core` has no way to read a byte but `Bytes.Decode`"),
   a decoder the native backend lowers without a closure per step. That is a
   compiler question, and it helps every decoder rather than the loops
   rewritten.

Neither is `Path`'s, and neither is proposed here beyond the register.

## BA6 · For Gilbert

1. **Expose `get` and `slice` in `core`'s `Bytes`**, over `bytes_get_u8` and
   `bytes_slice`, with no new primitive? *Leaning: yes.* Nothing decided
   against it, every backend has the primitives, and BA3 is 20× to 100× on
   every backend.
2. **What `get` answers: `Maybe Int` or `Maybe UInt8`?** D342 made
   `Decode.unsignedInt8` a `Decoder UInt8`, so that a byte's type says its
   range. `Maybe UInt8` agrees with it, and costs a `UInt8.toInt` wherever a
   byte is added or shifted, as every varint loop does now. *Leaning:
   `UInt8`, for D342's reason.*
3. **A negative index.** `Array.get` and `Array.slice`, and `String.slice`,
   count a negative index from the end (`get -1` is the last). The prototype answers
   `Nothing` and clamps to 0. *Leaning: `Array`'s rule*, so that one rule holds
   for the three sequences, though it surprised this project once
   (`Array.get` with a computed index that went below 0).
4. **`indexOf`, and building `Bytes` from an `Array Int`.** `indexOf` in Geng
   buys little (BA3), and as a primitive it is a new one on three backends.
   `fromArray` has two sites in the tree. *Leaning: neither now*; each is
   registered, to come with a program that shows the need.
5. **Then `Path` becomes bytes alone** (D533's review): `Os.Path` holds its
   `Bytes`, `Text` and `Raw` go, `fromString` and `toString` are the only
   places UTF-8 is, and `Os.Internal`'s `octets` and `slice` go with `Decode`.
   `bench/os-survey/path.py` measures the rewrite natively against today's
   `Text` before it lands, as Gilbert asked. BA3's split row predicts parity.
   *Leaning: yes, as the step after 1.*
6. **The JavaScript and decoder findings go to the register**, not built here:
   a `Maybe` a byte on node without the inliner and the `&&` emitted as a
   function (BA4), and the self-compile's decoding (BA5).

## BA7 · The order, once answered

1. `core`: `Bytes.get` and `Bytes.slice` as questions 2 and 3 settle, with a
   corpus case over every backend (the ends, a negative index, an empty
   `Bytes`, a slice of a slice), and `prim-coverage` and the suites unmoved.
2. `Os.Internal` and `Os.Path` on them: bytes alone, `accept/os-path`
   unmoved, `path.py` against today's numbers.
3. `Os.Internal.repair` over `get`, and `Os.Env`'s arguments and variables
   through it, `accept/os-env` unmoved.

## BA8 · The decisions, 2026-09-30

Gilbert took every leaning of §BA6, and asked that question 6's findings be
come back to rather than left in the register.

- **D537 · `core`'s `Bytes` exposes `get` and `slice`**, over `bytes_get_u8`
  and `bytes_slice`, with no new primitive.
- **D538 · `Bytes.get : Int -> Bytes -> Maybe UInt8`**, for D342's reason: a
  byte's type says its range.
- **D539 · `get` and `slice` take `Array`'s rule for a negative index**: it
  counts from the end, so `get -1` is the last byte and `slice 0 -1` drops it,
  and an impossible slice is empty.
- **D540 · No `indexOf` and no `fromArray` now.** Each is registered, to come
  with a program that shows the need.
- **D541 · `Os.Path` becomes bytes alone** once D537 is built: `Text` and
  `Raw` go, and `fromString` and `toString` are the only places UTF-8 is.
  `bench/os-survey/path.py` measures it against §OS17's `Text` numbers
  before it lands. This settles D533's point on the two representations.
- **Question 6's findings are to be revisited**, not only registered: a
  `Maybe` a byte on node and `&&` emitted as a function (§BA4), and the
  self-compile's 45% in decoding (§BA5).

## BA9 · D537–D541 built

Built 2026-09-30, §BA7's three steps together (`core` c728f5b). All ten gates
pass (5,354 s); `beam` failed under the full load on two timing rows, the
register's `otp-state-machine` flake and `probe-app-stop`, and passed alone
(844 s).

**`core`** (`src/Bytes.geng`): `get : Int -> Bytes -> Maybe UInt8` and
`slice : Int -> Int -> Bytes -> Bytes`, over `bytes_get_u8`, `bytes_slice`
and `i32_to_u8`, with `Array`'s `sliceBound` for a negative index. No
primitive and no backend moved. `accept/bytes-get-slice` holds them on every
Geng target (stock Gren skips it by `sized-numeric-types`): a byte above 127,
both ends from either side, the empty `Bytes`, impossible and empty slices,
and a slice bounded to itself for `get`, a second `slice`, a decoder, `length`
and `==`. The only goldens that moved are `core.Bytes`'s hashes in the three
`deps.sha256`, and a new `Bytes.Decode` copy for the new case in
`mono/deps.sha256`; no other case's Core changed.

**`os`**: `Os.Path` is one constructor, `Path { absolute, names : Array Bytes,
bytes }`. `fromString` is `fromBytes` of the text's UTF-8; `toString`,
`filename` and `extension` repair on the way out; `Ord` compares components a
byte at a time through `get`, since `Bytes` has no `Ord` (D233). The
module is 433 lines where it was 565. `Os.Internal` loses `slice` for `Bytes.slice`, and `octets`, and
so `repair`, read through `get`; no `os` module imports `Bytes.Decode` now.
`Process.run`'s output limit slices with `Bytes.slice`. All ten `os-*` cases
pass on `geng-c` and `geng-c-gc`, and with `fromBytes` repairing its input
`accept/os-path` fails the same three rows §OS17's mutation did.

**Measured** with `bench/os-survey/path.py`, best of seven, ms per 100,000,
against §OS17's `Text` row:

| | strings | `fromString` | `filename`, `extension` | `parent` | `append` |
|---|---:|---:|---:|---:|---:|
| `Text` and `Raw` (§OS17) | 18 | 74 | 64 | 90 | 75 |
| **bytes alone** | 17 | 84 | 71 | 118 | 89 |
| node, `FileSystem.Path` | 16 | 72 | 71 | 95 | 59 |

Parsing and asking are 10–14% slower than `Text` and level with node.
Writing a path back out, which `parent` and `append` do, is 19–31% slower.
`perf` puts the difference in allocation: `Bytes.flatten` folds with a
`{ t, offset }` record a piece, which natively is a Boehm allocation each,
where `Text` joined with `String.join`, one primitive. Building the pieces
with one `Array.initialize` instead of two `pushLast`s a component moved
nothing measurable (120 → 118, 97 → 89 is within a run's noise on `append`).
A `flatten` that threads its offset without a record is a `core` change of its
own, registered.

*Gilbert, 2026-09-30: land the byte `Path` as it is, and fix `flatten` next.*

## BA10 · `flatten` without a record, and what it moved

Built 2026-09-30, at Gilbert's word after §BA9 (`core` 36aea6b; all ten gates pass,
4,824 s). `Bytes.flatten` copies each
piece in with a loop, `flattenFrom`, whose transient and offset are two
arguments, where its fold built a `{ t, offset }` record a piece. The piece is
read with `arr_get`, declared in `Bytes` as `Array.Builder` declares it. The
goldens that moved are `core.Bytes`'s hashes and the link counts of the three
cases that reach `flatten` (`bytes-flatten-slices`, `core-stream`,
`prim-coverage`): two bindings more, two fields fewer.

A second profile of `path.py` then put 43% of the whole run, inclusive, under
`fromBytes`, which every row pays, `parent` and `append` included, since each
parses first. Its `split` grew the component array with `Array.pushLast`, a
copy a component; it gathers them in an `Array.Builder` now. ms per 100,000,
best of seven:

| | `fromString` | `filename`, `extension` | `parent` | `append` |
|---|---:|---:|---:|---:|
| `Text` and `Raw` (§OS17) | 74 | 64 | 90 | 75 |
| bytes alone, as §BA9 landed it | 84 | 71 | 118 | 89 |
| with `flatten` as a loop | 87 | 74 | 112 | 83 |
| and `split` into a builder | **83** | **72** | **109** | **85** |
| node | 80 | 78 | 106 | 64 |

So the two together take `parent` from 118 to 109, and move the other rows no
more than a run's noise. **§BA9's diagnosis was wrong**: the record was not
most of the difference. What is left, 10–20% on every row against `Text`, is
still allocation by `perf`, about 16 ns a byte where `bench/bytes-access`'s
sum reads one in 0.2; which allocation `Text`'s `String.split` did not make was
not found. A byte path is level with node on every row but `append`.

## BA11 · `get` has to inline: `bytes_get_u8` answers `UInt8` (D542), and `get` has no negative index (D543)

Found 2026-09-30 while cutting `prototype.patch` down after §BA10: with
`core`'s `get` in place of the prototype's, the native sum of 16 MiB took
118 ms where the prototype's took 4. The native inliner opens a body of at
most 24 Core nodes (`Core.Pass.Inline.sizeLimit`), and `get` as D538 and D539
built it was over: it is not inlined, and every byte read in a loop is a call
answering a `Just` Boehm allocates. The prototype, with no negative index and
no conversion to `UInt8`, was under. That was also §BA10's allocation that
"was not found".

Two things were over the limit, and the post-pass Core of each form says how:

- **The conversion.** `bytes_get_u8` answered `Int`, as `m1b-narrow-int.md`'s
  question 2 had kept it, so `get` wrapped it in `i32_to_u8`.
- **The negative index.** Turning a negative index into one from the end is
  a `let` and a `case`, about eight nodes. **`Array.get` has the same rule and
  is not inlined natively either**: `bench/bytes-access`'s `runs` loop calls
  `g_core__Array__get_dkI` for every element, so every native `Array.get` in a
  loop allocates a `Just`. (An earlier search for that call used a pattern that
  missed it, and said the opposite; it was wrong.)

Folding the two range checks into one unsigned comparison (`u32_lt` over
`i32_as_u32`) did not bring the negative rule under the limit.

- **D542 · `bytes_get_u8` answers `UInt8`**, the type its name says, in the
  compiler's primitive table (`Canonicalize.Prim`), `geng_prim.h` (`int8_t`,
  the native shape of a `UInt8`) and `c-prim-diff`. `Bytes.Decode` widens
  each byte with `u8_to_i32` where `word16` and `word32` assemble, and
  `unsignedInt8` takes it as it is. This reverses `m1b-narrow-int.md`'s
  question 2. It is the first of a family of sized reads, `u16`, `u32`, `f32`
  and `f64` with a byte order, one table row each as D232 said, whose wider
  members wait for a profile that shows fixed-width reads hot; §BA5's
  decoding is varints, which are read a byte at a time whatever the table has.
  Gilbert's decision, 2026-09-30.
- **D543 · `Bytes.get` answers `Nothing` for a negative index**, amending
  D539 for `get`; `slice` keeps `Array`'s rule, since it is not called a
  byte at a time. Gilbert's decision, 2026-09-30, of three ways: this, the
  inliner taught to open such a `get` (and so `Array.get`), or both. Both:
  this now, and the inliner is the next task, surveyed first.

With both, `get` inlines in every loop of `bench/bytes-access` and of
`Os.Path`. Best of seven, ms:

| `bench/bytes-access` | native | node | BEAM |
|---|---:|---:|---:|
| the sum of 16 MiB, `get` | 4 | 164 | 270 |
| 200,000 varints, `get` | 3 | 10 | 34 |
| 100,000 paths split, `get` and `slice` | 27 | 126 | 201 |

| `bench/os-survey/path.py`, per 100,000 | `fromString` | `filename`, `extension` | `parent` | `append` |
|---|---:|---:|---:|---:|
| `Text` and `Raw` (§OS17) | 74 | 64 | 90 | 75 |
| bytes, `get` as D539 had it (§BA10) | 83 | 72 | 109 | 85 |
| **bytes, `get` as D542 and D543 have it** | **52** | **40** | **76** | **74** |
| node, `FileSystem.Path` | 75 | 72 | 98 | 60 |

**A byte `Path` is now faster than `Text` was on every row**, and than node
on every row but `append`.

### BA11.1 · The next task: the inliner and a guard that counts from the end

For the next session, surveyed before anything is built, as Gilbert asked:

- **The question.** `Array.get`, and any small function with a cold branch
  in front of a hot one, is over `sizeLimit` and is not inlined natively or on
  the BEAM (JavaScript has no inliner, D487). How much does that cost real
  programs, and what is the cheapest way for the inliner to open it?
- **What to measure first.** How many native call sites of `Array.get` there
  are in the corpus and the benchmarks, and how many sit in loops;
  `map_sum`, `word_count`, the self-compile and `geng fmt` natively with
  `Array.get` inlined by hand against today (§NA32, §OS21), and the BEAM's
  `bench/languages` the same way.
- **The ways to compare.** A larger `sizeLimit` (every program's code size
  and compile time move, and the goldens with them); not counting a branch
  whose body is a call or a constant; inlining only the hot branch and
  leaving the cold one a call (a split `Array.get` as §BA11 split nothing);
  or `Array.get` rewritten in `core` as `Bytes.get` was, which D543 declined
  for `Array`.
- **Where it is.** `Core.Pass.Inline` (`sizeLimit` 24, `copyLimit` 8, and
  `size`), D442 (the inliner, measured for the BEAM), D487 (off on
  JavaScript), and `harness/core-golden`'s `passed/` and `mono/`, which pin
  what it makes.

## BA12 · `Array.get` and the inliner, surveyed

Surveyed 2026-09-30 as §BA11.1 asked, nothing built. The programs are
`bench/array-get/`: `src/Get.geng`, and `inline-knobs.patch`, four environment
variables the survey added to the fork's `Core.Pass.Inline` and did not
commit (`README.md` there lists them). `count-calls.c` counts calls per
function in a native program.

### BA12.1 · Inlining `Array.get` alone buys nothing natively

`Array.get` is 28 nodes. With it opened by force at every call, the native loop
that sums a million `Int`s through it is exactly as slow as before, and the C
says why: the body is inlined, and the `Just` is still built, stored in a
variable and then matched. The `when` is a `case` of the call; once the call
is inlined it is a `case` of `let len = …; actual = … in case …`, and
case-of-case (§TT11.1) fires only on a scrutinee that is itself a `case`. The
leaves under the `let`s, `Nothing` and `Just (arr_get …)`, are known, and
nothing reaches them. `Bytes.get` inlined *and* lost its `Just` in §BA11
because D543 left its body with no `let` in front.

One more fold reaches them: **a `case` of a `let` is the `let` of the `case`**
(`case (let bs in e) of alts` ⟹ `let bs in case e of alts`, when no name the
`let` binds is free in the branches). The `let`'s bindings were evaluated
before the branch was chosen either way, so nothing moves in time. It is
`GENG_INLINE_FLOAT` in the patch. With both, `bench/array-get`, best of seven, ms:

| | native sum ×16 | native search | BEAM sum ×16 | BEAM search |
|---|---:|---:|---:|---:|
| today | 98 | 156 | 237 | 555 |
| `Array.get` opened | 99 | 151 | 160 | 368 |
| the fold alone | 97 | 155 | 237 | 555 |
| **opened, and the fold** | **6** | **20** | 159 | 360 |
| `Array.foldl`, the floor | 17 | | 278 | |

Natively the two together are 16× on the sum and 8× on the search, and the
sum through `get` beats `foldl`; either alone is nothing. On the BEAM, opening
`Array.get` is a third off both, the remote call's cost, and the fold adds
nothing: a tuple is cheap there. node has no inliner (D487) and does not move
(55 ms and about 100–160 on the search, which varied from run to run by more
than any change here).

### BA12.2 · Who calls `Array.get`

The four programs of §BA11.1 barely do. `map_sum`, `word_count` and
`split_count` (`bench/native-languages`) call it only inside `String.join`, once a join;
the BEAM's `bench/languages` never calls it. Counted with `count-calls.c`
over one run each:

| program | calls, all functions | `Array.get` | the `Just`s it builds, of all allocations |
|---|---:|---:|---:|
| self-compile (`bench/native-self`) | 1,123 M | 1.1 M | under 1% |
| `geng fmt --check` (`bench/native-fmt`) | 1,162 M | **19.2 M** (10.5 M at `Int`) | 19 M of 213 M, 9% |

At the micro's (98 − 6) / 16 M ≈ 5.8 ns a call, `geng fmt` spends about
110 ms of its 3.7 s in `Array.get`'s calls and `Just`s, and the self-compile
about 6 ms. Measured, interleaved and against one input (the self-compile's
stage made by today's compiler for every column, since a stage the
changed inliner makes is itself 3–15% bigger), best and median of 15, ms:

| | today | `Array.get` opened | opened, and the fold | node |
|---|---:|---:|---:|---:|
| `geng fmt`, best | 3,709 | 3,737 | **3,591** | 4,305 |
| `geng fmt`, median | 3,802 | 3,854 | **3,673** | 4,388 |
| self-compile, best | 5,428 | 5,514 | 5,400 | 5,216 |
| self-compile, median | 5,618 | 5,626 | 5,615 | 5,322 |

`geng fmt` is 3.2–3.4% faster, 118 ms, what the count predicted (a
second run of 15, beside §BA12.3's limit of 28: 3,727 against 3,575 best,
3,812 against 3,648 median); the
self-compile does not move. In `perf` `Array.get` does not appear at all:
clang inlines the `static` C function into its callers, and what is left is
the `Just`, charged to Boehm.

### BA12.3 · The ways §BA11.1 named

- **A larger `sizeLimit`.** The candidates called somewhere and over 24
  (`GENG_INLINE_REPORT`) cluster just above it: `Array.map2` and
  `Bytes.sliceBound` at 25, `Char.isDigit`, `isLower`, `isUpper` and
  `String.startsWith` at 27, `Array.get` and `Array.set` at 28, then a
  scatter from 30 up. `Char.isLower` alone is called 0.75–0.9 M times in each
  of the two programs. At 28, with the fold, `Array.get` is opened
  everywhere (`count-calls.c` finds no call left in `geng fmt`, and 8 M fewer
  allocations), and yet `geng fmt` is not faster: 3,721 ms best of 15 against
  3,727 today, where opening `Array.get` alone is 3,575 in the same run. What
  the limit opens beside it gives the gain back: `Char.isLower` inlined into
  `Char.isAlphaNum` makes that one a call it was not (11 K calls to 726 K),
  and the executables are 2–4% bigger. The self-compile is level either way.
  Past 28 nothing measured gains: at 40 the self-compile's executable grows
  7% (1.96 to 2.11 MB) and neither program is faster.
- **Not counting a cold branch.** `Array.get` has none to discount: its
  negative-index arm is `add len index`, a primitive, and its `Nothing` arms are one node
  each. Discounting both still leaves 26.
- **Inlining only the hot branch, or `Array.get` split in `core`** (the
  negative index moved to a `getFromEnd` called from the cold arm, in a
  worktree at `.harness-work/core-array-get-split`). Either way one leaf of
  the inlined body is a call, whose answer is not known, and case-of-case
  refuses a scrutinee with an unknown leaf, so the `Just` stays in the hot arm
  too. It would need case-of-case to leave the outer `case` around that one
  leaf (copying the branches, or a join point for them), which is a larger
  change than either fold here.
- **`Array.get` without the negative index**, as D543 did for `Bytes.get`:
  declined by D543 for `Array`, and not needed if the first way is taken.

**The fold is what every way needs.** Without it, opening `Array.get` by any
means is the BEAM's third and nothing natively; with it, opening is the
16×. It is general: any inlined body that starts with a `let` and ends in
known constructors had the same wall, and 48 of `core-golden`'s 153 items
move under it alone, each a `let $m0 = case …` and a `case $m0` becoming one
`case`. With `Array.get` also opened 134 move, since `core`'s own modules call
it and every case's dependency digest changes.

### BA12.4 · For Gilbert

1. **Add the fold to `Core.Pass.Inline`**: a `case` of a `let` is the `let`
   of the `case`, when the branches name nothing the `let` binds. *Leaning:
   yes.* It moves no measured program on its own, and it is what lets any
   inlined `Maybe`-answering function lose its `Just`.
2. **How `Array.get` gets opened**: `sizeLimit` 28, which takes `Array.set`,
   `Char.isDigit`/`isLower`/`isUpper` and `String.startsWith` with it; or
   something that names `Array.get` alone. *Leaning: name it.* §BA12.3 says
   the limit at 28 is no gain on `geng fmt` where naming `Array.get` alone is
   4%. The way to name one is `core`'s, as `@prim` is (`core.md` §615): an
   annotation accepted only in `core` that makes a binding a candidate
   whatever its size, put on `Array.get` and on nothing else until a count
   like §BA12.2's shows another.
3. **Measured again when built**: all ten gates, `bench/languages` on the
   BEAM (D442's numbers were taken at 24), `bench/array-get`, and the two
   programs above; the split in the third way above goes to the register, to
   come with a function that needs it.

## BA13 · The decisions, 2026-09-30

Gilbert took both leanings of §BA12.4:

- **D544 · A `case` of a `let` is the `let` of the `case`** in
  `Core.Pass.Inline`, when no name the `let` binds is free in a branch or the
  fallback. It is what lets case-of-case reach the known leaves of an inlined
  body that starts with `let`s (§BA12.1).
- **D545 · `@inline`, accepted only in `core`**, as `@prim` is (`core.md`
  §615), makes a top-level binding an inlining candidate whatever its size;
  every other rule of a candidate (§TT11.1) still holds. It goes on
  `Array.get` and on nothing else, until a count like §BA12.2's shows another.

## BA14 · D544 and D545 built

**The fold** is `letOfCase` in `Core.Pass.Inline`, tried before case-of-case,
with the capture check of §BA12.1. **`@inline`** is a bare attribute, parsed
as `@capability` is, on an annotated value and nothing else, by both parsers
(the fork's, and `compiler-common`'s, which the formatter reads); an
unannotated one is "MISPLACED ATTRIBUTE", since the formatter lays the
attribute out above the annotation. Canonicalization refuses it outside `core`
("INLINE OUTSIDE CORE", beside `@prim`'s check). Lowering gives Core
`Module.inline`, the marked names sorted, and the wire carries it at tag 16 of
`Module`, a pure addition, so the schema stays version 7; both readers refuse
an entry that is not a binding of the module, and one out of order or named
twice (`WireSpec`, and three authored files in `harness/wire.py`, whose
unknown-field case moved to tag 17). `Geng.Core.V7` is regenerated from the
schema, and `Geng.Core` and its reader and writer carry the field. The
inliner makes a marked binding a candidate whatever its size, and so each copy
`Specialize` and `Mono` make of it (`get$kI4` is a copy of `get`). The
formatter prints `@inline` as it prints `@capability`
(`Attributes/InlineAttribute`), and `fmt-fuzz`'s generator puts it over some
signed values. `core` writes it on `Array.get` alone.

Corpus: `reject/inline-outside-core`, `reject/inline-without-annotation`.
`bench/array-get` natively, best of seven, is what §BA12.1 measured: the sum
6 ms, the search 20; the BEAM 159 and 380. `bench/native-fmt`, best of 15:
3,460 ms natively against node's 4,180 in the same run, 0.83 of node, where
§BA12.2's interleaved runs had today's compiler at 0.86 (3,709 against 4,305)
and `Array.get` opened with the fold at 0.83.

**The goldens that moved** (212 files): in `passed/` and `mono/`, the own
modules of 38 cases, each an `Array.get` opened or a `case` of a `let`
folded, and the dependency digests of most cases, `core.Array`'s first; pre-pass `deps.sha256`, since `core.Array`'s Core now carries
`inline`; and the "as emitted" counts of 129 `link/` cases, 124 of them one
binding fewer (`Array.get` itself, opened at every call) and 15 one data type
fewer (`Maybe` at a shape no longer built). Two cases, `float-fdlibm` and
`float-transcendentals`, reach one binding *more*: `Math.Fdlibm.floatAt` and
`intAt`, two lines each over `Array.get`, were small enough to inline while
`Array.get` was a call inside them, and with it opened they are over 24 and are
calls themselves, one call each where there was one call to `Array.get`, and
no `Just`. The fold alone changes that list by one binding fewer
(`Array.popFirst`, now opened).

**What the fold found on the BEAM.** `accept/record-witness-deep` stopped
compiling there: `erlc` said "illegal var". The BEAM backend names a variable
by its path through the expression (`Geng.Beam.Erl.var`), and an equality
inlined through a record nested eighteen deep, with each inlined `case` now
under its `let`s, made a path past Erlang's 255 characters. A name that long
now has its path replaced by two 28-bit FNV-1a hashes of it after a `Q`, which
no path contains; every name under the limit is as it was. The limit was
always there; nothing before D544 nested deeply enough to reach it.

## BA15 · Protobuf's reader on `get`: sizing it first (D549)

Gilbert answered §BA5 on 2026-10-01: its first way, before D525.

- **D549 · `core-wire`'s and `protobuf`'s byte-level reading moves to
  `Bytes.get` and `Bytes.slice`** (§BA5's first way), ahead of D525's
  survey.

**What it is.** `Bytes.Decode` never says where it is, so nothing inside a
`D.Decoder` can call `get`: `Protobuf.Wire.varintStep` and
`Protobuf.Decode.fields` advance only through `D.unsignedInt8` and `D.bytes`.
D549 is therefore not a change to the two loops but to the reader under them:
`Protobuf.Decode`'s `Decoder` (opaque, so its API stays) reads from a cursor,
the bytes and an offset, and answers the value and the offset after it; the
decoding half of `Protobuf.Wire` with it, and `Geng.Core.Wire`'s header
(`header`, `version`), which uses `Bytes.Decode` directly. `Geng.Core.V7`,
generated over the API, does not change. An `Error`'s offset (D187), now found
as "`back` bytes before where the decoder is", is the cursor itself.

**How big it can be.** `bench/wire-decode` reads `bench/native-self`'s stage
(85 files, 4,015,380 bytes) through five columns, each in a process of its
own, natively under clang and on node, best of seven; every column's answer
agrees across the two targets, and the two walkers agree with each other.

| ms | native | node |
|---|---:|---:|
| `read`: `Geng.Core.Wire.read`, all the C backend does with a file | 2,818 | 4,450 |
| `decode`: `Protobuf.Decode.decode` alone | 1,179 | 1,665 |
| `decode-encode`: and `Protobuf.Encode.encode` of what was read, a file at a time | 2,294 | 3,823 |
| `walk-decode`: every message and field, through `Bytes.Decode`, building nothing | 566 | 573 |
| `walk-get`: the same through `get` and `slice` | 8 | 145 |

The walkers go into a length-delimited field when `v7.proto` says it holds a
message (`gen.py` writes the table as `src/Schema.geng`), read packed numbers
one by one, and slice bytes and strings; what they add up is a count of fields
and each varint's low bits, so that neither is dead code.

What the table says:

1. **Reading is 47% of the self-compile natively**: `read`'s 2.8 s of the 6.05
   s `bench/native-self` gave in the same session (node 5.6 s). By
   difference, `canonical`'s comparison, the header and building Core take
   about 0.5 s of it; decoding 1.2 s; and **the re-encode the profile
   compares against 1.1 s, as much as decoding** (2.2 s on node, more than
   decoding). A `perf` profile of the self-compile gave the re-encode 14% and
   `Bytes.Decode`'s steps 29%, which charged it less than this does; the
   column is the measurement.
2. **What D549 can take out is the stepping, about half of `decode`.**
   `walk-decode` is `Bytes.Decode`'s cost for every byte and field with
   nothing built, 566 ms natively; `walk-get` does the same work in 8. A
   reader on a cursor keeps everything else `decode` does (the field table,
   each `Field`'s `read`, the records `V7` builds, a `String` a name), so the
   saving is at most about 560 ms natively, a tenth of the self-compile, and
   about 430 ms on node, where a `get` still answers a `Just` a byte (§BA4).
3. **The re-encode is untouched by D549**, and is as large. §BA16 will put
   the ways to it to Gilbert; nothing is decided here.

Building the reader is the next step, measured by `bench/wire-decode`'s
`decode` and `read` columns and by `bench/native-self` and `bench/native-fmt`,
with the `proto`, `wire`, `cache`, `suites` and `run` gates.

## BA16 · The re-encode `canonical` compares against

§BA15 found that `canonical`'s re-encode costs as much as decoding. Gilbert
asked for this survey before D549's reader is built (2026-10-01), since what it
decides changes what that reader carries.

**Why it re-encodes.** D175 (`m1b-protobuf.md` §Q2, §Q10) made the generated
codec ordinary proto3 and C10's profile a check beside it: decode in `Strict`
mode (an unknown field or enum number refused), encode what was read, and
compare the bytes. §Q2 measured that this refuses everything the Haskell reader
refuses, and accepted the cost unmeasured: "a canonical read does roughly twice
a plain decode's work … paid only where the profile is wanted". D187 (§Q16)
then gave `Protobuf.Decode` a third mode, `Diagnose`: `Strict`, with each of
C10's rules checked as its field is read, knowing what the field is (tag
order, a field written twice, two members of a `oneof`, a varint longer than
it needs or out of its type's range, a default written, numbers not packed, a
map entry incomplete). It runs only after the comparison has failed, to name
the rule, and the comparison decides; if `Diagnose` finds nothing the answer is
`ReencodingDiffers` at the first byte that differs.

**What each part costs.** `bench/wire-decode` gained four columns: `canonical`
alone, and `strict` and `diagnose`, each mode read alone through a copy of the
package `run.py` makes to expose them (two functions added, nothing else), and
`agree` (below). Best of three, the stage of §BA15:

| ms | native | node |
|---|---:|---:|
| `read` | 2,762 | 4,451 |
| `canonical` | 2,240 | 3,734 |
| `decode` (`Conforming`) | 1,134 | 1,658 |
| `strict` | 1,126 | 1,649 |
| `diagnose` | 1,230 | 1,819 |
| `decode-encode` | 2,287 | 3,754 |

**Checking the rules while reading costs 9% (native) and 10% (node) over
`Strict`; re-encoding and comparing cost 99% and 126%.** `canonical` less
`strict` is 1,114 ms natively and 2,085 on node, and of that the comparison is
about 100 ms; the rest is `Protobuf.Encode`. A `perf` of `decode-encode`
natively puts a third of the encode in building the `Encoder`'s tree
(`message`, `repeated`, `tagged`, a `Sized` a field) and two thirds in
`Bytes.Encode.write` walking it.

**Does `Diagnose` accept what the comparison accepts?** That is the whole
question, since `Diagnose` was written to name a rule, and the comparison to
decide. The evidence:

- **Every comparison that fails in the tree is explained by a rule.** Only
  input that decodes and re-encodes differently reaches `Diagnose`, and there
  are 31 such in the tree, the rows and files whose answer is a `NotCanonical`
  rule: 20 in `accept/protobuf-messages`, 6 in `accept/protobuf-edges`, and 5
  of `wire.py`'s authored files. `Diagnose` names a rule for each, and no
  expected output anywhere is `ReencodingDiffers`.
- **Every valid file is accepted**: the 85 of the stage, on both targets.
- **`agree` mutates each file 48 ways** (a bit flipped, a byte removed, a byte
  inserted, a span repeated, a varint made a byte longer, two spans swapped,
  at positions from a hash) and asks both: of 4,080 mutated files, `canonical`
  accepts 338 (edits inside a string or bytes value, mostly) and **the two
  disagree on none**, natively and on node alike.
- **The one input known to separate them** is §Q16's signalling `float` NaN on
  JavaScript (`open-items.md`): its bits change on the way through a JS number,
  so the comparison refuses it and `Diagnose` would accept it. That is
  `Float32` on JS losing a bit, not a rule of C10's, and Core's schema has no
  implicit-presence `float`.

**The ways.**

1. **`canonical` decides by `Diagnose`, in one pass, and does not re-encode.**
   The refusals keep their offsets and rules, and the profile is what it was.
   The comparison becomes what holds `Diagnose` to the profile, as a test and
   not at run time: the protobuf cases already do it row by row, and `agree`'s
   mutation check would join `harness/proto.py` or `wire.py` over the corpus's
   `.corepb` files, failing on any disagreement. `Strict` then has no reader
   (it was `canonical`'s first pass) and goes; `ReencodingDiffers` goes with
   the comparison. Natively a read goes from about 2.8 s to 1.75 s over the
   stage, a sixth of the self-compile, and on node from 4.5 to 2.5. D549's
   cursor reader then carries two modes, `Conforming` and `Diagnose`.
2. **A trusted read without the profile**: a backend reads its own stage with
   `Strict` alone, since the front end wrote it and the `wire` and `cache`
   gates hold the writer. It is about 100 ms faster than the first way and
   gives up the one check that stands between a backend and a stage some other
   writer made; the first way keeps it for 9%.
3. **A faster `Protobuf.Encode`**: an encoder that writes into a buffer rather
   than building a tree for `Bytes.Encode` to walk. It is what every writer
   of Core pays (the Geng passes, the cache), and once the first way is
   built no reader pays it. It has no program asking for it yet.

### BA16.1 · For Gilbert

1. **`canonical` decides by `Diagnose` and stops re-encoding (way 1)**, with
   the comparison kept as a gate over the corpus and mutated files, `Strict`
   and `ReencodingDiffers` removed? *Leaning: yes.* It halves a read for 9%
   and keeps every refusal and its reason.
2. **No trusted read (way 2).** *Leaning: no*: the first way leaves it 100 ms
   to gain and costs it the profile's check.
3. **A faster encoder (way 3) goes to the register**, to come with a program
   whose writing shows it. *Leaning: yes.*
4. **The order: way 1, then D549's reader on a cursor**, so that the reader is
   written for the two modes that will remain. *Leaning: yes.*

## BA17 · The decisions, 2026-10-01, and D550 built

Gilbert took every leaning of §BA16.1:

- **D550 · `canonical` decides by C10's rules, checked as each field is read**
  (`Protobuf.Decode`'s `Diagnose` mode), and does not re-encode. The
  comparison with the re-encoding becomes a gate, over the corpus and mutated
  files; `Strict` and `ReencodingDiffers` are removed. This amends D175
  (`m1b-protobuf.md` §Q10) in how the profile is checked, not in what it is.
- **D551 · No trusted read**: a backend reads its own stage through
  `canonical` like any other reader.
- **D552 · A faster `Protobuf.Encode` is registered**, to come with a program
  whose writing shows the need.
- **D553 · D550 first, then D549's reader on a cursor**, written for the two
  modes that remain, `Conforming` and `Diagnose`.

**`protobuf`.** `canonical : Decoder a -> Bytes -> Result Error a` reads in
`Diagnose` and answers; the encoder it took for the comparison is gone from its
signature, since nothing reads it. `Mode` is `Conforming | Diagnose Context`,
`fields`' unknown-field branch is `Conforming`'s alone (a `Diagnose` read never
gets there), and `diagnose`, `toInts`, `firstDifference` and the
`ReencodingDiffers` rule went with the comparison, in `Rule` and in `Wire`'s
two translations of it. Callers moved with the signature: `Geng.Core.Wire`'s
`read` and `readProgram`, `harness/wire-codec`, `bench/protobuf-decode`,
`bench/wire-decode`, and the `canonical` helper of `accept/protobuf-messages`
and `accept/protobuf-edges`, whose expected output does not move.

**The gate.** `harness/wire.py`'s check 6 already prints the comparison beside
`canonical` for every distinct module and every authored file (`round-trip |
canonical`, or `re-encoding differs | ` and the rule), computed apart from
`canonical`, so it holds D550 on those files as it stands. **Check 9** is the
mutation half: `wire-codec agree N FILE…` takes each file's body and `N` edits
of it (`MUTATIONS = 12`; §BA16's six kinds of edit), and `canonical` must accept
exactly those that `decode` reads and `Protobuf.Encode` writes back byte for
byte, but for an `UnknownField` or `UnrecognizedEnum` refusal, which `decode`
keeps and writes back. It fails: with `NonMinimalVarint`'s check removed from
`checkVarint`, 40 stage files at 12 edits each gave one `DISAGREE`, with the
bytes.

**What it bought.** `bench/wire-decode`, best of seven, the stage of §BA15:

| ms | before | after |
|---|---:|---:|
| `read`, native | 2,762 | 1,755 |
| `read`, node | 4,451 | 2,228 |
| `canonical`, native | 2,240 | 1,177 |
| `canonical`, node | 3,734 | 1,772 |

`canonical` is now `decode` and 8% natively, 16% on node. The bench's
`strict`, `diagnose` and `agree` columns went with the modes they measured.

`bench/native-self`, best of five, on a quiet machine: the self-compile's
`compile` is **4,418 ms natively under clang** (4,409 under gcc) where §BA15's
run gave 6,053, and **3,118 on node** where it gave 5,619. Node gains more
because reading was a larger share of its run. The stage is 4,007,714 bytes and
the C 10,512,532, both smaller than §BA15's since the stage is the C backend's
own and holds `protobuf` with the comparison gone. Natively, reading is now
about 40% of the compile, and D549 is next.

**The goldens that moved**: the own modules of `accept/protobuf-edges` and
`accept/protobuf-messages`, before and after the passes and monomorphized;
their emitted link counts, 3 bindings and 3 fields fewer for `protobuf-edges`
(`diagnose`, `toInts`, `firstDifference`) and 4 bindings and 1 field fewer for
`protobuf-messages` (those and its `Protobuf.Encode` reached only through the
comparison); and the digests of `Protobuf.Decode`, `Rule` and `Wire` in all
three `deps.sha256`. `mono/deps.sha256` moves on `core.Bytes.Decode` too, for
every case, since each shell's dependencies include `protobuf` and the
comparison's `toInts` was one of the `Decode` loops monomorphized there.
`harness/wire/SIZES.txt` and `COVERAGE.txt` follow the two cases' smaller
modules. The ten gates other than `fmt-fuzz` pass: seven on the first run
(4,650 s), and `core-golden`, `fmt` and `beam`, which had failed only on these
goldens, after the update (1,760 s). Check 9 judged 7,488 inputs alike, 586
files and 12 edits of each, of which `canonical` accepts 1,142.

## BA18 · D549 built: protobuf's reader on a cursor

Built 2026-10-01, as D553 ordered it: after D550, written for `Conforming` and
`Diagnose`.

**What changed.** A read in `geng/protobuf` is a function of the bytes and an
offset, answering `Protobuf.Wire.Res`: the value and the offset after it
(`Good`), or the offset and the `Rule` (`Bad`). `Protobuf.Decode.Decoder` stays
opaque and keeps its API, so `Geng.Core.V7` and every other generated codec is
untouched; inside, a `Scalar`'s `read` is `Mode -> Bytes -> Int -> Res a`, a
`Delimited`'s `body` takes the bytes, its start and its end, and a `Field`'s
`read` the bytes and the offset after its tag. The fields of a message, and the
numbers of a packed field, are a loop that calls itself with the next offset.
`Geng.Core.Wire`'s header reads its magic with `slice` and its two varints with
`get`. Nothing in either package uses `Bytes.Decode` but `Protobuf.Decode.run`
(below).

- **A varint is three walks, not a record.** `Wire.varintEnd` answers where the
  varint ends, or a negative code for the input ending inside it or a varint too
  long; `varintLo` and `varintHi` answer its halves. Each is an `Int`, so a tag
  or a length allocates nothing, and nearly every one is a byte, where the
  three walks are three reads of it. `varintLo` stops at the fifth byte and
  `varintHi` starts there, which is where `Bitwise`'s saturating shifts (A4)
  had put the bits anyway.
- **A failure carries its `Rule`.** `Bytes.Decode.failWith` took a `String`,
  so §Q16 wrote each rule and its distance back into one and parsed it out
  again (`failWith`, `error`, `fromWords`); those are gone, and so is
  `Rule.RuntimeDefect`, the answer for a reason that parse did not know, which
  nothing can now produce. An offset is computed where the rule is broken,
  from the cursor, rather than as "`back` bytes before where the decoder is":
  a `Diagnose` `Context` carries the field's `tagStart` in place of its
  `tagSize`.
- **The stack.** `Bytes.Decode.decodeWithReason` is what answered
  `StackExhausted` for a message nested past JavaScript's stack (§Q14.2), by a
  JavaScript guard `core` does not expose. `Protobuf.Decode.run` runs the whole
  read as the one step of a `Bytes.Decode` decoder, so it runs inside that
  guard; natively the guard is the identity, as it was.

Every offset and rule is the one the old reader gave: `accept/protobuf-edges`,
`protobuf-messages` and `protobuf-wire` pass on every target with their expected
output unchanged, and `wire.py` holds `canonical` to the comparison (check 6)
and on mutated files (check 9).

**What it bought.** `bench/wire-decode`, best of seven, the stage of §BA15
(85 files, 4,014,400 bytes), against §BA17's run:

| ms | before | after |
|---|---:|---:|
| `read`, native | 1,755 | 667 |
| `read`, node | 2,228 | 1,481 |
| `canonical`, native | 1,177 | 275 |
| `canonical`, node | 1,772 | 909 |
| `decode`, native | 1,134 | 218 |
| `decode`, node | 1,658 | 813 |

**It took out much more than §BA15 bounded.** §BA15 put the saving at about
560 ms natively, `walk-decode` less `walk-get`: `Bytes.Decode`'s steps over
every byte and field with nothing built. Decoding fell by 916 ms. The walker
was the cheapest way to step through `Bytes.Decode`, one `andThen` a field; the
reader was not: each field went through `readValue`'s `andThen`, the field's
`map`, a `Sized` record, a `Varint` record, and the closures each of those
builds, all of which were the decoder's and none of which the cursor has. So
the bound was on the wrong thing, and the column that measured the reader
itself, `decode`, is the one to have trusted.

`bench/native-self`, best of five: the self-compile's `compile` is **2,747 ms
natively under clang** (2,746 under gcc) where §BA17 gave 4,418, and **2,267 on
node** where it gave 3,118. The C is 10,491,304 bytes, the same from every
column. Natively, reading is now a quarter of the compile, and of the read,
`canonical` is 275 ms and building Core from what it answers (`moduleFrom`)
about 390. Node is still faster than native by a fifth; D525 is next.
`bench/native-fmt` reads no Core and was not run. Nothing was timed on the
BEAM, where the cases pass.

**The goldens that moved**: the own modules of the three protobuf cases, after
the passes and monomorphized, and their link counts. As emitted,
`protobuf-edges` has 16 bindings fewer, `protobuf-messages` 20 and
`protobuf-wire` 18; `String.split` is no longer an extern, since only the
parse of a rule out of a `String` reached it; and `Wire.decodeUnknown` and
`Wire.group` are a new recursive group, where a group was a closure that
called itself. The digests of `Protobuf.Decode`, `Rule` and `Wire` moved in all
three `deps.sha256`, and `mono/deps.sha256` moved on `core.Array` and
`core.Bytes.Decode` for every case, since each shell's dependencies include
`protobuf`, which now reaches `Array.Builder` and no longer monomorphizes
`Bytes.Decode`'s loops. `harness/wire/SIZES.txt` and `COVERAGE.txt` follow the
smaller modules. The ten gates other than `fmt-fuzz` pass: seven on the first
run (4,616 s), and `core-golden`, `fmt` and `beam`, which had failed only on
these goldens, after the update (1,748 s).

## BA19 · A run of bytes in a range: surveyed for a primitive (2026-11-09)

D232 keeps the byte primitives to D233's eight "until a profile says
otherwise". This is such a profile, from puritty.

**What is hot.** puritty's parser prints a run of printable ASCII at once
(`Vt.Parse.printAscii`), and finds its end with `Vt.Cell.asciiEnd`: the
first index from `i`, below `stop`, whose byte is outside `0x20`–`0x7E`.
Profiled by source line (`--debug-info`, `perf record --sort srcline`), that
loop is the largest single cost of `vte-light_cells`, 19% of its
instructions, and after an unrelated change to puritty's cell reads it was
32% (62 M to 108 M) with the loop's Geng the same: it is compiled inside the
parser's one large function, and clang compiles it differently as the code
around it changes. Each byte is also read through `Bytes.get` with
`Maybe.withDefault`, so the C tests the index against 0 and the length,
through two `switch`es, for every byte.

**Three ways, measured.** The kept C of puritty's `core-bench` (41bef5c)
with `asciiEnd`'s function replaced by hand, compiled again by its
`compile.sh`; instructions (`perf stat`), and the least of seven times
`core-bench` reports over each input repeated ten times:

| input | as built | a C loop, one test a byte | 16 bytes a step (SSE2), then the loop |
|---|---:|---:|---:|
| `vte-light_cells` | 328.5 M, 79 ms | −4.8%, 74 ms | −20.7%, 71 ms |
| `ls` | 2,658.5 M, 727 ms | −1.4%, 728 ms | −7.3%, 681 ms |
| `gitlog` | 3,026.4 M, 948 ms | −1.0%, 923 ms | −5.5%, 921 ms |
| `cup` | 1,633.9 M, 491 ms | +1.0%, 493 ms | +0.2%, 493 ms |
| `vte-unicode` | 574.5 M, 151 ms | 0, 155 ms | +1.2%, 152 ms |

The step of 16 bytes compares each against the two bounds as signed bytes
(a byte from `0x80` up is negative, so outside), and stops at the first
lane that fails (`movemask`, count of trailing zeros). Inputs with short
runs (`cup`, `unicode`) neither gain nor lose more than layout moves them.

**What the primitive would be.** Not puritty's "printable", but what a
scanner asks: how far the bytes stay in a range. C has `strspn` for a set;
a JSON string, a header's token, a run of digits or of letters are each a
range or two. A sketch:

```gren
-- the first index from `from`, below `stop`, whose byte is outside lo..hi
-- (both included); `from` when it is at `stop` or past it
Bytes.spanWithin : Int -> Int -> (from : Int) -> (stop : Int) -> Bytes -> (r : Int where from <= r && (r == from || r <= stop))
```

`bytes_span_within`, one row of the primitive table: C as above (a 16-byte
step on x86-64 and AArch64, the loop elsewhere), JavaScript a loop over
the `DataView`, the BEAM a loop over the binary or a match of bytes in the
range. `stop` and `from` are clamped to the bytes, as `slice`'s ends are,
so it needs no refinement on its arguments. puritty's `asciiEnd` becomes
`Bytes.spanWithin 0x20 0x7E i stop bytes`.

**Without a primitive.** If puritty's parser said `n <= Bytes.length
bytes` (its read's length), `asciiEnd` could read with `Bytes.getProven`
and lose its two tests a byte; that is about the middle column, and only
if clang compiles the loop as well where it is inlined, which this profile
says it may not.

**For Gilbert.**

1. A primitive for a run of bytes in a range, `Bytes.spanWithin`, with the
   16-byte step in C: −10% on `vte-light_cells`, −6% on `ls`, −3% on
   `gitlog` in time; or no primitive, and the parser's refinement instead.
2. A range (two bounds) or a set of bytes (256 bits) as its argument: a
   range is what puritty and most scanners need and has the cheap 16-byte
   step; a set covers whitespace and delimiters (`" \t\r\n"`) too, at a
   table lookup a byte or a shuffle-based step.

### Dnene27 · A run of bytes in a range is a primitive, 16 bytes a step natively

**`Bytes.spanWithin lo hi from stop bytes`**, the first index from `from`,
below `stop`, whose byte is outside `lo..hi` (both included), is a ninth
byte primitive, `bytes_span_within`, code 216: a 16-byte step in C where
the machine has SSE2 or NEON, a loop on JavaScript and the BEAM. Its
argument is a range, not a set of bytes: what puritty and most scanners
need, with the cheap step; a set waits for a profile. Gilbert's decision,
2026-11-09, of §BA19's two questions.

## BA20 · Dnene27 built

| where | what |
|---|---|
| fork, `Core/Prim.hs` | `BSpanWithin`, appended after Dnene5's 215 (the D1031 group's `[BoFromBuilder .. maxBound]` now ends at `BoDrop`, so no code moved); name `bytes_span_within`, arity 5 |
| fork, `Canonicalize/Prim.hs` | its type, `Bytes -> Int -> Int -> Int -> Int -> Int` |
| fork, `Generate/CoreJS/Prim.hs` | `_BytesPrim_spanWithin`, a loop over the `DataView` |
| fork, `tests/Core/PrimSpec.hs` | 217 primitives; code 216 pinned after 215, `bo_drop` still 205 |
| `core`, `Bytes` | `spanWithin`, and `primSpanWithin` with its result refinement, `from <= r && (r == from \|\| (r <= stop && r <= Bytes.length bytes))`, which a caller may read the byte at `r` by |
| `c-backend`, `geng_prim.h` | `geng_prim_bytes_span_within`, a function of its own (not `inline`): a byte's value less `lo`, compared unsigned with `hi - lo` (`_mm_min_epu8`, `vcleq_u8`), 16 a step, then a byte at a time; `lo` and `hi` clamped to 0..255 |
| `beam-backend` | `bytes_span_within/5` over `binary:at`, three rows in `geng_prim_rules` |
| `core-wire`, `wire.py` | the name at 216; the first code past the table is now 217 |
| `corpus/accept/prim-coverage` | a row of seven spans: 4, a run of 40 past the step, bytes from 0x80, `from` below 0 with `stop` below 0 (it answers `from`), `stop` past the end, an empty range, a run of 33 |

`from` below 0 starts at 0 and `stop` past the end stops there, so the
primitive has no precondition; when there is nothing to look at, after
that clamping, it answers `from` itself, so that its refinement holds when
`from` and `stop` are both below 0.

The front end is built by the front end before it, which did not know code
216, so the first build of it was with `core`'s change set aside, and the
second with it.

**puritty.** `Vt.Cell.asciiEnd` is `Bytes.spanWithin 0x20 0x7E i stop bytes`,
and its refinement is the primitive's. Its `perf.py`, with a new
`--against` that counts another build beside this one (puritty
`docs/vt-core.md` §VC52), against 41bef5c, in instructions: `vte-light_cells`
−20.5%, `ls` −7.2%, `vte-scrolling_fullscreen` −7.9%, `gitlog` −5.4%; the
region cases +1.8% and `vte-scrolling`, `vte-unicode` +1.2%, the layout of
the parser moving by what it no longer inlines. In time (the least of nine
runs over each input repeated ten times): `vte-light_cells` 78 to 59 ms,
`ls` 726 to 659, `gitlog` 948 to 896, `vte-scrolling_fullscreen` 212 to
196; `vte-scrolling_top_region` 247 to 257, `vte-scrolling` 369 to 377.

In cycles (`perf.py --against`, the median of five, the machine quiet):
`vte-light_cells` −24.9%, `vte-scrolling_fullscreen` −12.3%, `ls` −8.4%,
`gitlog` −5.6%; the region cases +3.5% to +4.0%, `vte-scrolling` +2.8%,
`cup` +1.8%. The resizes, the same to 0.1 M in instructions, moved from
−9.8% to +6.3% in cycles, which is what a difference of two runs' cycles
moves by. puritty's instruction record was moved to these counts.

With the scan out of the parser, the cell reads with `getProven` that had
cost 15% (puritty §VC52) were counted again on top: still a loss, 59 to 72
ms on `vte-light_cells`, so they were not kept.

## BA21 · Builders of bytes and words: three primitives (2026-11-09)

`geng profile` over puritty (its `docs/vt-core.md` §VC53) put packing rows
into scrollback pages at 46% of its `gitlog` input's instructions: each
cell's code point pushed onto a builder of bytes a byte at a time, each push
testing that the builder is its own and has room (D1000), up to four for a
code point. A probe that pushed nothing for plain cells counted 25.5% fewer.

A primitive for puritty's packing was proposed first (the low byte of each
cell while its masked bits are a style's) and refused by Gilbert,
2026-11-09, as application-specific. These three are the general pieces
under it:

| primitive | code | `core` | what |
|---|---|---|---|
| `tr_push_utf8` | 217 | `Array.Builder.pushUtf8 : Int -> Builder UInt8 -> Builder UInt8` | a code point's UTF-8, one to four bytes in one write; a value that is not a scalar value is U+FFFD's three |
| `tr_span_masked` | 218 | `Array.Builder.spanMasked : Int64 -> Int64 -> Int -> Int -> Builder Int64 -> Int` | the first index from `from`, below `stop`, whose word masked is not `want`; clamped as `Bytes.spanWithin` is |
| `tr_append_narrowed` | 219 | `Array.Builder.appendNarrowed : Int -> Int -> Builder Int64 -> Builder UInt8 -> Builder UInt8` | words' low bytes pushed onto a builder of bytes, in one write; `appendSlice` with a conversion |

An encoder writes UTF-8 (JSON, protobuf strings, a string builder); a
reader of tagged words wants the run that carries one tag or has its flags
clear; and the two words-to-bytes pieces together pack any run of words
whose high bits are known.

**Where.** The fork: `Core.Prim`'s `TransientPrim`, appended after
`bytes_span_within`, with their types (`Transient UInt8`,
`Transient Int64`), JavaScript helpers (BigInt words), and `PrimSpec`'s
pins (220 primitives). `core`: `Array.Builder`, each a function over its
`@prim`, with refinements: `pushUtf8` grows the builder by one to four,
`spanMasked`'s result is `spanWithin`'s, and `appendNarrowed` grows by
`stop - from` when the run is within the source. The C runtime:
`pushUtf8`'s ASCII byte always inlined and the rest out of line (inlined
whole, it made puritty's short rows 4.7% dearer), `spanMasked` a loop,
`appendNarrowed` one `geng_transient_run` and a loop. The BEAM: three
functions over the transient tree, with rows in `geng_prim_rules`. The
ownership checker: `spanMasked` borrows; `appendNarrowed` takes its
builder of bytes and borrows its words; both writes are writes.
`core-wire`'s table and `wire.py`'s first unused code (220) follow.
`prim-coverage` holds each on every target: seven code points, six spans
(words below 0 among them) and three narrowings.

The front end that builds the front end did not know codes 217 to 219, so
it was built first with `core`'s change set aside, as for §BA20.

**puritty.** `Vt.Pages.packCells` takes the run of plain ASCII cells in
the style in hand with `spanMasked` (every bit above the low seven equal
to the style's) and packs it with `appendNarrowed`; a cell that is not one
goes the old way, and its code point is `pushUtf8`'s. Instructions, against
the build before (`perf.py`): `vte-scrolling_fullscreen` −54.7%, `ls`
−43.5%, `gitlog` −33.6%, every other input within 0.3%. Cycles (the least
of seven runs of each input ten times over): `vte-scrolling_fullscreen`
−54.5%, `ls` −45.4%, `gitlog` −25.7%, the rest within run-to-run noise
(puritty §VC55).

### Dnene32 · General builder primitives, not a packing primitive

`Array.Builder.pushUtf8`, `spanMasked` and `appendNarrowed` are primitives
217 to 219. A primitive shaped to one program's loop is not `core`'s: the
same speed comes from pieces each of which another program needs on its
own (Gilbert, 2026-11-09).
