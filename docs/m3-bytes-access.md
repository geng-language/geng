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
