# Geng's warts

Written 2026-09-17, at the end of M1b's close-out, as the companion to
`state-of-geng.md`. That document says what Geng is; this one says what it costs
and what is not right yet:

- **§1–§3:** where Geng on JavaScript is slower, larger or worse-behaved than
  Gren was.
- **§4–§5:** what the next backends — the BEAM at M2, native C at M3, WasmGC at
  M5, the JVM at M6 — inherit from the way M1b was built.
- **§6:** where the documents describe something other than the tree.

Nothing here is new work. Almost every item is already registered in
`open-items.md` or accepted by a numbered decision, and each entry cites the
record. What this document adds is all of them in one place, ranked. The
exceptions are marked **new**: things found while checking this document against
the tree at `93feddf`.

**How to read the numbers.** Every number is copied from the document it cites,
with the later measurement given where one was re-measured. "Measured" and
"estimated" are kept apart, and an estimate says so. Three baselines appear, and
they are not interchangeable:

- **stock**: stock Gren 0.6.6 with published `core` 7.4.2.
- **the old kernel**: the fork's own `Gren/Kernel/*.js` at the commit before a
  port replaced it with Geng. For `Array.js` and `Json.js` this is byte-identical
  to stock. For `String.js` and `Bytes.js` it already carried fork changes, so it
  is not stock.
- **the host**: a native JS API (`JSON.parse`, `str.trim()`, `Number::toString`)
  with nothing around it.

All JavaScript numbers are node 22 with `--optimize` unless noted.

---

## 1 · JavaScript: what runs slower than it did on Gren

The ranked list first; the detail follows.

| # | what | latest measurement | against | record | status |
|---|---|---|---|---|---|
| 1 | `String.fromFloat`, and everything that prints a float (`inspect`, `Json.Encode.float`) | about **35×** on node 22, **86×** on node 18: 2.63 µs a float, against 73 ns | host `Number::toString` | `m1b-ryu.md` §Y16, `m1b-json.md` §O4, D328 | **decided, not built** |
| 2 | `Int64` and `UInt64` arithmetic, as `BigInt` | **2.2×** on timestamp-shaped code; **22–33×** in tight loops | stock's float64, which is wrong past 2^53 | `representation.md` R2.1, D74, D329 | accepted, on new grounds |
| 3 | sorting already-sorted input; `sortBy` | was **5.85×**; **6.48×** — now **0.54×**; **4.55×** | old kernel (TimSort) | `m1b-arr-prim.md` §AR17, D238, D330 | **fixed in part** (D330) |
| 4 | every `Int` comparison is a kernel call | bypassing it took a JSON parse from 1,058 to 700 ms | `i32_lt` written directly | `m1b-json.md` §O12.6 | open, no decision |
| 5 | Unicode string functions: `trim`, `words`, `toUpper` | **10–20×** | host | `m1b-str.md` §T16.2–§T19.3, U2 | accepted |
| 6 | JSON parse on the fast path; the Geng parser | **1.9–2.7×**; 3.9–6.1× `JSON.parse` | old kernel | `m1b-json.md` §O21, §O15 | accepted |
| 7 | float `Bytes` reads and writes | **2.29×** decoding `f64` | old kernel (`DataView`) | `m1b-bytes-prim.md` §BY14, D232 | accepted |
| 8 | `String.split`, `indices`, `toInt` | **about 2×**, 2×, 3× | old kernel | `m1b-str-prim.md` §Z10 | accepted |
| 9 | building an `Array` in a loop (`initialize`, `reverse`, `map`) | **1.1–1.6×** | old kernel | `m1b-arr-prim.md` §AR16.2 | accepted |
| 10 | a `Task.map2` fold | **+24%**: 451 → 561 ms | the kernel scheduler | `m1b-source.md` §SO24.5 | open, cause not found |

Whole programs move much less than the micro-rows. `geng fmt --check` over
`core`, the most `Array`-heavy program in the tree, is 1.6% slower for the whole
`Array` port. A Core decode through `geng/core-wire` is 6% slower for the whole
`Bytes` port. The programs that notice are the ones dominated by one of the rows
above: printing floats, 64-bit arithmetic, sorting, JSON.

### 1.1 · Float printing — the largest

`String.fromFloat` is Geng's own Ryu port, so a float prints the same on every
backend (R5). On JavaScript it takes about 35 times as long as
`Number::toString` on node 22, and 86 times on node 18:

- **Timings.** 4,000,000 floats took 12,783 ms (§O4), then 12,267 ms after
  D235 shared the float-bits scratch buffer (§BY10). Re-measured 2026-09-17
  against the compiled `core` (`bench/ryu/cost.js`): **2,633 ns a float on node
  22**, against 73 ns for `String(x)`, and **7,631 ns on node 18** against 89
  — V8 made `BigInt`
  about six times faster between the two LTS lines, so the ratio is the
  engine's as much as ours (`m1b-ryu.md` §Y16.1).
- **Profile.** Ryu does 64-bit arithmetic, and a `UInt64` is a `BigInt` on JS
  (D74). The top of the profile is `UInt64.shiftRightZfBy` at 12.5%,
  `String.fromUInt64` 8.2%, `Ryu.decimal` 7.2%, `UInt64.and` 5.1% and the
  collector 13%. **The multiply is only a quarter of it**: a `umul128` is
  78 ns and Ryu does six, so 470 ns of `decimal`'s 1,804 — the rest is the `BigInt`
  traffic around it, and the lowering has nothing left to shave (§Y16.1).
- **Who pays.** Every `inspect` of a float and every `Json.Encode.float`. The
  JSON encoder is almost entirely this cost: 11,511 ms against `Json.js`'s 305
  on a float-heavy input (§BY10).
- **The fix is decided: D328** (`m1b-ryu.md` §Y16.6). A shortest-digits
  primitive, cut at digits-and-exponent so R5's layout stays in Geng, with the
  Ryu port kept as the portable implementation for backends with no host
  shortest printer. **7.0× measured** — 2,713 ns to 385 — and it takes 27 KB of
  powers of five out of every program that prints a `Float`. Not built.
  §Y5's 24-bit limbs are 9.7× the `BigInt` multiply and still lose to it;
  `Float32` keeps Ryu, because the host search disagrees on 0.196% of singles
  and every one is a tie (§Y16.4).

The same `BigInt` cost will land on fdlibm when it is ported (A9). fdlibm reads
a float's high bits on most calls through `Math.toBits`, which answers a
`UInt64`. A9 **estimates** 2–5× for fdlibm against libm; nothing has measured
what `BigInt` adds on JS.

### 1.2 · `Int64` and `UInt64`

D74 made `Int64` a `BigInt` on JavaScript. `bench/js_int64.js`, 20M iterations,
best of 5, in ns per iteration (`representation.md` R2.1):

| workload | float64 (wrong past 2^53) | `BigInt` | lo/hi pair |
|---|---|---|---|
| timestamp mix | 3.1 | 6.9 (2.2×) | 7.4 (2.4×) |
| bare additive loop | 0.6 | 20.2 (33×) | 3.1 (5×) |
| 64-bit LCG | 1.2, returns `Infinity` | 26.1 (22×) | 7.0 (6×) |

- **Accepted as** "20–30× on arithmetic-dominated `Int64` loops". A later switch
  to a lo/hi pair is allowed.
- **Why it is accepted changed on 2026-09-17 (D329), though the answer did
  not.** R2.1 rejected the pair because it is "an object every FFI call has to
  marshal", over numbers whose loops never let the value escape.
  Measured, neither holds: forced to escape — into an `Array` of a million,
  into a record field, into an equality — the pair is 3.5×, 1.4× and 2.8×
  `BigInt`; the shipped libraries declare **twelve** 64-bit FFI crossings and
  every one is a syscall or a timer; and on F3's common inbound path, a host
  `number`, the pair is *cheaper* than what we do now (9.7 ns against 17.2).
  What holds the decision now is that **nothing measured notices** — protobuf
  varints showed no difference at all, and the loops where the pair wins are
  what `Int` and `UInt32` are for. A profile of a real program with `Int64`
  arithmetic at the top would move it (`bench/int64-escape.js`,
  `open-items.md`).
- **Not everything pays.** Decoding every protobuf varint as a `BigInt` made no
  measurable difference (10,973 against 10,880 ms, `m1b-protobuf.md` §Q4).
- **It spreads** into float printing (§1.1), float `Bytes` (§1.7) and
  `Math.toBits`.
- **`Int` itself got faster.** Doing `|0` after an operation instead of using
  a float64 is a third faster on arithmetic (D30).

### 1.3 · Comparison and ordering

- **`Ord` against stock**, with specialization on (D169; `m1b-classes.md`
  §G47.5): `sort` 1.39×, `sortBy` 1.43×, a `<` loop 1.26×, `Dict` 1.06×. With
  the passes off it is 1.41×, 1.89×, 5.54× and 2.39×, which is what a build
  under `GENG_CORE_PASSES` pays.
- **Every `Int` comparison is a kernel call.** `a >= b` at `Int` becomes
  `Ord Int`'s `compare`, which is `A2(_Utils_compare, a, b)`, and the `Order` it
  answers is then tested.
  - **Measured.** Writing `i32_lt` directly in the JSON parser took a parse
    from 1,058 to 700 ms on numbers, 191 to 121 on text, and 920 to 732 on
    records. It also dropped `stringEnd` from 19% of the profile to 3%
    (`m1b-json.md` §O12.6).
  - **Scope.** Every `Int` comparison in `core`'s Geng pays this.
  - **The fix** wants an `Ord` primitive at the four primitive types, or
    comparison methods on `Ord`. It is registered, with no decision
    (`open-items.md` "Every `Int` comparison is a kernel call").
- **Codepoint-order `String` compare** costs about 2.5× native `<`: 7.2 ms
  against 3.6 to sort 2,000 identifiers 100 times. It is a correctness fix:
  native `<` was wrong on 9.6% of fuzzed pairs (`m1b-str.md` §T13.2, §T14.2).
- **Equality.** A record witness is rebuilt at every use. A record `==` was 10%
  slower at D141 and is 15% less work than stock after D142 (§G38.4,
  `open-items.md`).

### 1.4 · Sorting and arrays

`Array` is Geng over the `arr_` and `tr_` primitives (D236–D243).
`m1b-arr-prim.md` §AR16.2 gives the times against the old kernel, in ms:

| row | kernel → Geng | ratio |
|---|---|---|
| `sortBy String.length`, 100,000 | 31 → 201 | **6.48** — 4.55 since D330 |
| `sort` of 100,000 already sorted | 13 → 76 | **5.85** — 0.54 since D330 |
| `initialize` × 1M | 41 → 65 | 1.59 |
| `findFirst`, matching last, × 1M | 42 → 66 | 1.57 |
| `sortWith` flipped, 100,000 | 76 → 112 | 1.47 |
| `reverse` × 1M | 47 → 68 | 1.45 |
| `sort` of 100,000 ints | 69 → 99 | 1.43 |
| `any`, matching last, × 1M | 56 → 71 | 1.27 |
| `builder append` 1,000 × 1,000 | 90 → 112 | 1.24 |
| `partition` of 10,000 | 45 → 55 | 1.22 |
| `map` × 1M | 74 → 86 | 1.16 |

- **Why building is slower.** A Geng loop that builds pays a transient push per
  element, where the kernel called a native copy (`.map`, `.toReversed`,
  `new Array(n)`).
- **Why sorting is slower.** The sort is a bottom-up merge sort with no run
  detection. V8's TimSort finds natural runs, which is why already-sorted input
  is the worst row. D238: "run detection is a change to `Array.gren` alone if a
  profile ever asks for it".
- **D330 fixed the two worst rows in part** (`m1b-arr-prim.md` §AR17,
  2026-09-17). An ordered array comes back after one scan — 74 ms to 7, now
  faster than TimSort — and `sortBy` computes each key once instead of twice
  per comparison, 196 ms to 141. Nothing else moved. It is **not** run
  detection, which stays deferred. And the benchmark turned out to flatter
  TimSort: `pseudo` is an arithmetic progression, so every "unsorted" row is
  792 ordered runs of about 126, and that shape is the whole of `sortBy`'s
  remaining 4.55×. No sort here has been timed on truly random input.
- **What got faster.** 17 of the 31 rows are at or below the kernel:
  `intersperse` 0.50, `keepIf` 0.71, `map2` 0.79, `==` 0.82.
- **A quadratic trap remains.** `Array.partition` folds with `pushLast` into two
  arrays, because `Array` cannot import `Array.Builder`. Stock's Gren code has
  the same shape. It is registered and not measured (§T24.4).

### 1.5 · Strings

`String` is Geng over the `str_` primitives (D206–D211). `m1b-str-prim.md` §Z10
times 10,000 nine-character words, in ms, against the old kernel:

| function | ASCII | BMP | astral |
|---|---|---|---|
| `split` | 11 → 20 | 9 → 16 | 9 → 18 |
| `indices` | 5 → 11 | 5 → 9 | 10 → 14 |
| `foldl` | 15 → 23 | 16 → 21 | 15 → 21 |
| `toInt` | 4 → 13 | 2 → 10 | 3 → 10 |
| `fromInt` | 10 → 13 | 8 → 11 | 8 → 11 |
| `compare` (sort) | 4 → 9 | 4 → 5 | 4 → 5 |

The document's conclusion: "Nothing is quadratic, and no row is bad enough to
ask for an intrinsic" (D208). The port was much *faster* at `slice`, `count`,
`join`, `repeat` and the `Bytes` round trip: `slice` of 100 KB fell from 336 ms
to 0 on ASCII.

**Codepoint indices.** The index functions (`firstIndexOf`, `indices`) answer
codepoints, so the offset is converted at the API (D164). The conversion costs
0.016 µs at the end of a 30 KB ASCII string, and 18.9 µs on a two-byte string.
Code units were 0.005 µs (`m1b-str.md` §T15.2).

**Geng's own Unicode tables** (U2, D161), per call against the host:

| call | Geng | host |
|---|---|---|
| `trim` of a short padded line | 0.33 µs | 0.034 µs |
| `words` of a 1 KB paragraph | 85 µs | 4.2 µs |
| `toUpper` of a short word | 0.55 µs | 0.044 µs |

The table lookup is 1.1% of `words`' profile; the rest is `A2` calls, the
collector and `Ord Int` (§1.3). `graphemeLength` goes the other way: 60 µs
against `Intl.Segmenter`'s 280. These costs are accepted, because the host's
tables differ between engines and versions, which is the divergence U2 exists
to remove.

### 1.6 · JSON

`Json` is Geng (D212–D228), with a JavaScript fast path: an extern with a Geng
body (D222) that walks `JSON.parse`'s answer into Geng values. `m1b-json.md`
§O21 has ms for 20 rounds; the encode rows come from the later §BY10:

| input | row | `Json.js` (old kernel) | fast path | Geng parser only |
|---|---|---|---|---|
| records 2.1 MB | parse | 148 | 397 (2.7×) | 670 |
| | decode | 316 | 616 (1.9×) | 956 |
| | encode | 174 | 2,866 | 3,146 |
| numbers 3.3 MB | parse | 179 | 340 (1.9×) | 703 |
| | encode | 305 | 11,511 | 12,944 |
| text 0.73 MB | parse | 19 | 40 (2.1×) | 115 |
| | encode | 62 | 184 | 187 |

- **Parse.** The fast path is within 3–7% of `JSON.parse` plus building a tree
  on numbers and records.
- **Encode is float printing** (§1.1). The text input has no floats and still
  encodes at about 3× `JSON.stringify`, and nothing has been done about that
  (§O12.6).
- **The fast path gives up** on:
  - an object whose first key is an array index;
  - keys that collide once made well formed (D228);
  - nesting past somewhere between 1,000 and 10,000 levels;
  - any parse failure.

  It then falls back to the Geng parser. Over a generated differential it gave
  back 21,301 of 200,000 documents (§O22.4). A refused document pays both
  parsers, which is not measured.
- **Unexplained.** `==` on a tree the Geng parser built is 255 ms, against 117
  on one the fast path built (§O21.3).

### 1.7 · `Bytes`

`Bytes` is Geng over `bytes_` and `bt_` (D229–D235). Against the old kernel
(`m1b-bytes-prim.md` §BY14):

- **Core decode:** a whole-file decode of 178 `.corepb` files is +6%, the
  canonical check +5% and a read +3%.
- **Micro-rows:** decode `f64` BE 2.29×, encode `f64` BE 1.91×, `map5` 1.88×,
  decode `i32` LE 1.39×, `u32` BE 1.30×, `u8` 1.21×, varint 1.14×.
- **Causes:**
  - two allocations a decoding step, a `Good` constructor holding a record,
    which a backend may collapse (D229);
  - every width and byte order written in Geng over one byte (D232);
  - `float64`'s bits as a `BigInt` `UInt64`.
- **Status.** Accepted "until a profile of M2's backend says otherwise".
- **One row got much faster.** A failing decode is 56× faster, 4,219 → 75 ms,
  because a failure is now a value rather than a caught `RangeError`.

### 1.8 · Tasks

- **A `Task.map2` fold is about a fifth slower** since the scheduler moved from
  kernel JavaScript into helpers the backend emits: 300,000 steps took 451 ms
  before and 561 ms after (`m1b-source.md` §SO24.5). With a larger young
  generation (`--max-semi-space-size=64`) both take 873–990 ms and the gap
  closes, and the profile shows more closures. The cause is not found; it is
  registered as "worth another look if a real program does".
- **`Task.sequence` is not a regression.** Stock's is quadratic (80,000 tasks
  take 11–14 s). D287 takes 100,000 from about 20 s to 38 ms.

## 2 · JavaScript: what is larger, and what builds slower

- **Float printing adds 42% to a small program.** A do-nothing program that
  prints one float went from 120,484 to 170,490 bytes when Ryu replaced the host
  digits, 27,147 of them tables (`m1b-ryu.md` §Y12.4, §Y14.4). Printing a
  `Float32` links 158,488 bytes; printing both kinds, 184,406.
  `RYU_OPTIMIZE_SIZE`'s smaller tables were not taken. *Re-measured 2026-09-17
  against this tree (§Y16.5, `bench/ryu/size.sh`): `hello` is 48,632 bytes, a
  program printing a `Float` 114,591 and one printing a `Float32` 101,662 — so
  printing a float costs **65,959 bytes**, 26,965 of them tables, and `decimal32` links two of
  the four because it multiplies by the high halves only.*
- **The Unicode tables** are 34,166 bytes when all three are linked, 20.1% of a
  169,828-byte program. The grapheme table alone is 14,682 bytes. A fix in §T24.3
  stopped every node program linking `lowerRuns`, taking one from 139,079 to
  123,593 bytes.
- **The JSON port's size was not re-measured, and the 176 KB figure was
  stale.** When `Json` became Geng, a program writing `hello` grew from 105,883
  to 176,166 bytes, because `Platform.js` imported `Json.Decode` and that pulled
  in Ryu (§O12.7). Since then `Json.Decode` left every program's link: reachable
  bindings over the link goldens fell 46.8% (§SO19.3), and `Platform.js` was
  deleted. *Measured 2026-09-17 (§Y16.5): **`hello` is 48,632 bytes and links no
  Ryu symbol and no table at all** — below the 105,883 the port started from,
  not above the 176,166 it was blamed for. The claim in `open-items.md` that a
  shortest-digits primitive "would take them out of every JavaScript bundle" is
  wrong: they are only in bundles that print a float.*
- **Name escaping.** D303's `$$` escape of URL package identifiers costs 0.9%
  on `bench/json` and 1% on the front end. It is 7% smaller than the old
  author/project names were (`m1b-manifest.md` §MF7.2).
- **Build time.** A cold build is 175 ms slower than the pre-cache fork was,
  most of it encoding dependency Core to C10's canonical form, and paid once per
  machine since §A10 (`m1a-cache.md` §A6). Recording node types made a 40-module
  `-O0` compile 38% slower (`m1a-node-types.md` §N8). Shipping the formatter in
  the CLI added 8 ms to every command's startup (`m1a-fmt.md`, D62).
- **The gates.** Nine gates took 989 s run together (§MF10.4), and
  `suites.py` runs for 55 s beside them. 96% of a cold compile is the Haskell
  backend, built at `-O0`. Whether to build it optimized has not been asked.

## 3 · JavaScript: behaviour worse than Gren's

These are not speed. Each is a place where a program that worked on Gren
fails, or fails differently, on Geng.

- **Derived `==` on deeply nested data overflows the stack — new, measured
  2026-09-17.**
  - **The program.** `type Chain = End | Link { rest : Chain, value : Int }`,
    built n deep and compared with `==` against a copy, `--optimize`, the
    devbox's node:

    | depth | stock 0.6.6 | fork |
    |---|---|---|
    | 100 | equal | equal |
    | 1,000 | equal | equal |
    | 10,000 | equal | `RangeError: Maximum call stack size exceeded` |
    | 100,000 | equal | (not reached) |

  - **Why stock survives.** Its `_Utils_eq` is a loop that moves pending
    comparisons onto an explicit stack past depth 100.
  - **Why the fork does not.** A derived instance recurses per level, with the
    record's comparisons under `&&`.
  - **When it does not crash.** A chain whose constructor holds the child
    directly (`Link Chain`) compared equal at 100,000, because that comparison
    is a tail call.
  - **Who meets it.** Any deep tree, linked structure or deeply nested decoded
    message.
  - **Related but not the same.** `Eq (Array a)` had this bug for long arrays
    and D241 fixed it by moving the recursion to tail position. That fix does
    not generalize to a record with a recursive field. The protobuf depth item
    in `open-items.md` saw the same crash at 1,600 levels, but it was not
    compared against stock.
- **Other stack limits are V8's.**
  - `geng/protobuf`'s `encode` crashes past about 1,000 levels cold and 2,000
    warm.
  - `decode` answers `Err StackExhausted` (D187).
  - `Bytes.Decode`'s guard answers "the stack was exhausted" past about 2,000
    levels, as the kernel did (D231).
  - Telling a stack overflow apart from other failures reads V8's *message
    text*, so another engine's wording would silently change the answer
    (§BY13.1, §Q16.4).
  - The derived `Ord Json.Value` recurses with no stack of its own (D293), and
    its depth is not measured.
- **`Debug.todo` does not crash.** It answers a JavaScript closure at any type,
  where stock 0.6.6 crashes. It is a fork regression, registered, with no
  corpus case (`m1b-extern.md` §H18.4).
- **The REPL prints a `Char` as a number** (`120 : Char`), because it prints
  through `Debug.js`'s untyped walker rather than `inspect` (§H18.3).
- **Self tail recursion depends on the tail-call pass.** A build without the
  passes crashes at 200,000 levels where the pass makes a loop. Only the
  `geng-hs-nopasses` harness target runs that way, so no user build is exposed
  (D169). Mutual tail recursion has no pass on V8, the same as stock.

## 4 · What every next backend inherits

M1b was built and measured on JavaScript only. Every corpus case-run, every
gate and every ported suite runs on node. These are the pieces of M1b that a
second backend will meet first.

**X1 · Every extern in the tree is `js`.**
- **The count.** `core` has 10 `@extern`s and 2 `@externPure`s; `node` has 83,
  `crypto` 30, `stream` 16 and `url` 2. None has an `erlang` or `c` row.
- **What that means for a BEAM build.** D320's target gate runs before any
  backend, so today a BEAM build of any program that uses `Console`, `Time`,
  `Random`, `Process` or `Bytes` is refused at once. The BEAM backend owes an
  `erlang` row for each of `core`'s ten.
- **The two pure ones have Geng bodies, which is weaker than it sounds**
  (D222).
  - `Json.Value.parseWith`'s body sends every other backend to the Geng parser,
    which is 1.7–2.9× the fast path.
  - `Bytes.Decode.guard`'s body just runs the decoder, so off JavaScript a deep
    decode crashes where JS answers `Err "the stack was exhausted"`. No corpus
    case holds that promise at depth.

**X2 · What a new backend owes `core`, in total.**
- **The primitive table.** 162 typed primitives: numeric and conversion 109,
  `str_` 18, `bytes_`/`bt_` 8, `arr_` 7, `tr_` 7, `task_`/`source_` 13. All 170
  codes must decode, including the 7 retired ones.
- **The rest.** `core`'s 12 externs, a scheduler, record update, and the 26
  names that are still kernel JavaScript (X3).
- **The shape rules.**
  - Codes are append-only.
  - A primitive answers a sentinel, never a Geng constructor (D254).
  - A helper the backend emits may not name a Geng value.

**X3 · Five kernel files survive, and three have no owner.**
- **`Math.js` and `Basics.pow`** wait on fdlibm (A9), which is allowed to run
  *beside* M2. So the kernel splicer cannot be deleted before A9 lands.
  `Math.sqrt` still goes through the kernel too, although `f64_sqrt` exists and
  is correctly rounded.
- **`Utils.js`.** `_Utils_compare` backs `Ord` at `Int`, `Float`, `Bool` and
  `Char`, and needs an `Ord` primitive. `_Utils_identical` backs `Eq` at five
  types, although `i32_eq` and `f64_eq` exist and `core` never declares them.
- **`Bitwise.js`.** `countLeadingZeros` has no `i32_clz`.
- **`Basics.js`.** `not`, `and`, `or`, `xor` and `toFloat` are reached only as
  unsaturated values.
- **`Debug.js`.** `log`, `todo`, and a 173-line value walker that only the
  REPL uses.

Until these become primitives or Geng, every backend hand-writes all 26 names in
its own kernel. The C spike already had to (`Utils.compare`, `Basics.and`). This
is registered as "Four kernel names that no step owns" (`m1b-extern.md`
§H18.1–§H18.5).

**X4 · Transcendental math is still the host's.** A9 requires `sin`, `pow` and
the rest to be Geng, and forbids a backend from substituting libm or Erlang's
`math`. Until the port lands, the BEAM, C and the JVM will differ from JS in the
last bits, which is a hole in the differential harness the moment a second
backend exists. The cost is estimated at 2–5× and never measured (§1.1).

**X5 · The scheduler is emitted JavaScript, and its guarantees are the
specification.** `Task` and `Process` are Geng over `task_`. The scheduler,
`runMain`, the program export and `_Record_update` are about 500 lines that
`Generate.CoreJS` emits. What every backend must reproduce:
- a wait belongs to the process, so a cancelled task stops (D286);
- `concurrent` and `race` wait for cancelled children's releases (D107, D108);
- `race` settles on the first settle (D109, D110);
- `sequence` splits in halves (D287);
- program end: flush, then exit status, and a stalled `main` exits 1 (D257,
  D263).

Two behaviours are open. A kill racing a settle in the same `concurrent` is not
waited for, and there is the unexplained `map2` slowdown (§1.8).

**X6 · Record update is a JS helper, and two dead kernel rows remain.**
- **Record update.** `_Record_update` is emitted in every program (D288). It
  used to reach `_Utils_update` only through an accidental import chain. Native
  needs a struct copy-and-overwrite, which the C spike never had: `Low` crashes
  on `EUpdate`.
- **The dead rows.** `Generate.CoreJS.Expression` still writes `_Utils_cmp` and
  `_Utils_ap` rows with no link edge. `_Utils_ap` is no longer defined, so
  reaching that row would crash.

**X7 · The extern calling convention is JavaScript's, and no other language has
one.** D192–D203 are decisions about JavaScript:
- only JS's own types cross, with records built by Geng functions passed in,
  because `--optimize` renames fields;
- a task extern is `function(…args, succeed, fail)`;
- functions cross n-ary, curried past nine arguments;
- an implementation is a plain script discovered as `src/Ext/*.js`;
- type variables cross unchecked;
- `Bytes` crosses as a view, and "mutates neither" is not enforced;
- `{}` is refused as an argument.

There is no Erlang, C or Java form of any of these, no file discovery for
them, and no arity check. `ffi.md` F1's own `@extern(erlang, …)` example cannot
be written as it stands. And `state-of-geng.md` §5.6's OTP example still relies
on F2's "no marshalling" of a record, which D192 found false for JS
records. Whether an Erlang record crosses as a map or through builders is the
first FFI question M2 meets.

**X8 · Stack depth is JavaScript's wherever a guard exists** (§3). The protobuf
depth item in `open-items.md` asks for a decision before M4's compiler reads Core
through Geng: "a runtime that does not recurse per message, or a fixed depth
limit". The derived-`==` regression in §3 belongs to the same decision. The
`json-deep` (100,000 levels) and `array-eq-large` cases pass only because of
the tail-call pass (D216, D241).

**X9 · Performance debts written into `core`'s Geng, which every backend
inherits.** These are not JavaScript costs. They are Geng code that is slow on
any backend until a primitive or a rewrite fixes it:
- every `Int` comparison through `compare` (§1.3);
- the merge sort with no run detection (D238; D330 only hands back an already ordered array and keys `sortBy` once);
- every `Bytes` width built from single bytes (D232);
- two allocations a decoding step (D229);
- `Array.partition`'s quadratic copying;
- record witnesses rebuilt at each use;
- `++` no longer folding a literal chain;
- `String.fromFloat`'s fix **is** a shortest-digits primitive, and every backend
  now has to answer it — with its host's shortest printer where that agrees with
  Ryu, and with `String.Ryu.decimal` where there is none, which is C at M3 and
  WasmGC at M5 (D328, `m1b-ryu.md` §Y16.6). The port is kept for exactly that,
  and `String.fromFloat32` still calls it on every backend (§Y16.4).

**X10 · Specialization is written twice, and moves to Geng at M2.** The Haskell
`Specialize.hs` is 648 lines, the budget for the port. D169 made all three
passes default-on, so the port inherits that default. Two gaps travel with it,
both registered:
- a local constrained definition is not specialized;
- a witness-abstracted binding's use-site type omits its witnesses (§G27.6,
  §G49.9).

**X11 · Two parsers until M4** (D86). `harness/fmt.py` holds them together:
- **Open disagreement.** `geng fmt` refuses a `when` whose branches sit at the
  `when`'s column (`compiler-common#11`).
- **Older Unicode.** The formatter's "printable" tables are hand-written at
  Unicode 15.0, against `core`'s generated 17.0.0.
- **Not using the pinned database.** `Build.hs` and the REPL still ask
  Haskell's `Data.Char`.

**X12 · The wire schema is still version 5 with reserved fields.**
- **Removed and reserved:** `Module.manager` (12), `Module.ports` (13),
  `Main.flags` (2), and two main kinds.
- **Added without a bump:** `Module.externs` (15) and `MAIN_KIND_TASK` (3)
  (D196, D274).

This is safe today because the artifact cache fingerprints the backend binary
and every reader is in this tree. A Geng BEAM backend reading Core is the first
reader outside the Haskell binary, and it must honour the reserved tags; no
version number marks the break. The schema has no closed target or language
enumeration, which is what the JVM needs (`jvm.md` §V5).

**X13 · The REPL against D69.** D69 says "No REPL", yet `geng repl` is built and
gated. It prints through `Debug.js`'s untyped walker, which is why `Debug.js`
survives at 322 lines, and the emitted scheduler keeps numeric `$` tags for its
rendering. A second backend with a REPL would need an `inspect`-based printer.
Undecided since the first review (`state-of-geng.md` §6).

**X14 · `Process.spawn` and `kill` are in `core` until the concurrency package
exists** (D248). P2 says they do not survive. They are `task_spawn` and
`task_kill`, codes 168 and 169, so every backend implements unstructured spawn
and kill now, and will retire them later with their codes kept.

**X15 · `Source`'s single reader is not enforced** (D245). A check would need
the only primitive that knows what a process is. Emitting into a closed source
does nothing.

**X16 · Corpus cases written for new backends do not exist yet.**
- **Written into the documents, not the corpus:**
  - `accept/prim-coverage` ("so a new backend that has not implemented a group
    fails here first");
  - `intrinsic-agreement`, `array-transient-set`, `array-aliasing`,
    `ffi-int64-boundary`, `source-bracket` and `task-concurrent-order`;
  - `reject/row-polymorphic-recursion`;
  - any case for `Debug.todo`.
- **Run on one backend only.** `inspect-format`'s byte-identity claim has run
  on JavaScript and nowhere else (`core.md` C12, `representation.md` R6,
  `ffi.md` F8).

**X17 · The ported test suites run on node only.** `gren-lang/test`'s
`runThunk` is a `js`-only `@externPure` with no Geng body, so the test framework
itself does not build for another backend (`m1b-test.md` §TS2.3). `core`'s 731
tests will not run on the BEAM until it has one.

**X18 · Packaging reaches no further than node.**
- **No browser.** There is no browser package, and a task `main` builds for
  node only. TEA as a library is registered, not scheduled (D271).
- **Unchecked axes.** `runtime` is not checked against `target`, so a
  `browser` application built for `beam` reaches the extern gate before
  anything says it is odd (§MF9.5). `geng init` never writes `target`.
- **Nothing published.** Nothing first-party is published, and the resolver is
  gated over `git://` only.
- **No host dependencies.** There is no design for npm, hex or Maven
  dependencies. It is to be decided per extern language (`jvm.md` §V4.5).

## 5 · Platform by platform

### 5.1 · BEAM (M2)

- **The survey's open questions** (`state-of-geng.md` §5.6, `open-items.md` "M2
  — the BEAM survey"). Questions 1, 3 and 4 decide whether a Geng `gen_server`
  is pleasant to write:
  1. what a fiber sees when a linked foreign process dies;
  2. whether a `beam` package may expose a raw `spawn`;
  3. how Erlang runs a Geng function that returns a `Task`;
  4. typed `send` to a pid;
  5. publishing the O(n) message cost;
  6. distribution and hot code loading, where R1's specialized copies are
     compiled into callers.
- **B2 · No `erlang` rows anywhere** (X1). The BEAM also needs a platform
  package with what `node` provides, extern file discovery (`src/Ext/*.erl`?)
  and an Erlang task-extern shape (X7).
- **B3 · The passes become a Geng program** shared by the JS and BEAM backends
  (D41, C11): 648 lines of `Specialize.hs`, plus `Case` and `TailCall` (X10).
- **B4 · Representation costs, accepted** (R2, D25, D32):
  - records as maps;
  - a mask after `Int` arithmetic, about 1.5×;
  - `Float` as `float()` or an atom, about 2×;
  - an O(log n) `Array` transient.
  - **No single-precision float.** `Float32` rounds through
    `<<X:32/float>>`, and `float_to_list` agrees with Geng's `Float32` layout on
    only 7 of 20 rows. Printing must go through Geng's Ryu, which is built and
    agrees with Erlang's digits over 3,401,741 doubles, though Erlang lays out
    1.2% of them differently (`m1b-ryu.md` §Y15).
- **B5 · `Source` is `make_ref()` plus a selective receive** (F4). No arbitrary
  mailbox patterns in v1. P8's `main` inside a `gen_server` under a supervisor
  is design only.
- **B6 · `Json.Value` has no host-value boundary.** The only JavaScript-value
  walk was `Platform.js` (D220), deleted with ports. Nothing designs how an
  Erlang term becomes a `Json.Value`.
- **B7 · Record marshalling** (X7): F2 promises identity, and the JS backend
  found identity does not survive optimization. The BEAM backend has to
  choose.

### 5.2 · Native C (M3)

- **N1 · The specializer does not copy plain polymorphic functions.**
  - **What.** It copies only witness-carrying definitions (D126).
    `Array.map` per element type needs `ETyLam` and `ETyApp`, which are in the
    grammar and the wire format but produced by nothing.
  - **Why native needs it.** Native requires monomorphization (R2).
  - **What has been checked.** The C spike checked monomorphic programs only.
- **N2 · `Low` cannot run without the specialize pass.** It marks the witness
  and type-application nodes absent, while R1 says witness passing is the
  semantics every backend must be able to emit (`m1a-c-spike.md` §X7).
- **N3 · The C spike is not a backend.**
  - **What it lacks.** It has no harness target, no scheduler, no `Task`, no
    `main`, no `String`, `Array`, `Dict` or `Bytes`.
  - **How it runs.** It reads in-process Core rather than the wire format, and
    allocates from a bump allocator that never frees. `EUpdate` and `EArray`
    crash.
  - **What it had to do by hand.** It needed the kernel names in X3, and
    constructor tags emitted into a header, since a hard-coded `True = 1`
    silently inverted comparisons.
- **N4 · Tail calls.** Mutual tail calls need D14's trampoline, proven only at
  10⁷ depth. Self tail calls depend on the tail-call pass (X8).
- **N5 · D19's guard page and handler for stack exhaustion are not built.** The
  spike segfaults on deep non-tail recursion, which on JS is a `RangeError`.
- **N6 · Boehm's costs are accepted** (D5): no moving, possible false retention,
  stop-the-world pauses, no growable stacks, and a handle table because it
  cannot see foreign pointers (`state-of-geng.md` §3).
- **N7 · Registered M3 constraints, all unbuilt.**
  - The D18 interpreter must be a one-process scheduler, not an evaluator.
  - The transient must carry its owning thread; the JS helper has no check.
  - `concurrent`'s order stays unspecified.
  - **A sequential `race` is not a race.** Run in order it always answers its
    first element, and a timeout never fires; only a real scheduler (§N7.2)
    fixes it.
- **N8 · `os` and the embedding ABI are design only.**
  - **`os`.** P5's file API, Linux first.
  - **Embedding.** A handle table, D20's global lock, D21's status returns, and
    `.so` exports that are monomorphic and task-free (D7, D15). A Go host under
    `GOGC=1` "should be proved early".
- **N9 · Row-polymorphic recursion.** Nobody has checked that the typechecker
  rejects it: "if it does not, monomorphization diverges" (R3). The reject case
  does not exist.
- **N10 · A UTF-8 `String` pays for codepoint indexes.** Every index at the
  public API is an O(n) conversion on non-ASCII text, and `str_length` is O(n)
  on both encodings (D206).

### 5.3 · WasmGC (M5)

- **W1 · A `js` extern serves `wasm` too** (D77), so every package with `js`
  rows is labelled `["js", "wasm"]` (D318). `wasm` is therefore the one other
  target that already passes the extern gate, but nothing has checked that
  `node`'s externs (`Buffer`, `require`, streams) make sense from a WasmGC
  module. A runtime with no JS host cannot run Geng without a new extern
  language.
- **W2 · Representation is unwritten.** R2 has no WasmGC column, and
  `state-of-geng.md` §3's `String` cell for it is "—". Whether `Low` is shared
  with C is to be checked at design time, and `Low` must not become C-shaped
  (`jvm.md` §V5.3).
- **W3 · The browser is unbuilt:** no browser package, no browser `main`
  (D273), TEA only as a registered library, and the deleted `VirtualDom` kernel
  in no package.
- **W4 · W5's corpus obligations are deferred:** `wasm-host-interop`,
  `deep-recursion` with native tail calls, and `wasm-js-extern`.

### 5.4 · JVM (M6)

- **J1 · The standing constraints** (D173, `jvm.md` §V5, `open-items.md`):
  - no semantics rests on tail calls;
  - `Low` is not C-shaped;
  - no pointer identity;
  - open-ended extern language and runtime axes;
  - the transient's thread check on every multi-threaded runtime;
  - no UTF-8 assumption.

  One is already strained: `core` has two `@externPure`s where D73 says
  none (§6). `jvm.md` §V2's "~150 primitives" is now 170 codes, 162 live.
- **J2 · Known backend problems** (`jvm.md` §V3–§V4, §V7):
  - **Method size.** `Unicode.Tables` (8,374 element lines) is at the 64 KB
    method limit, and `String.Ryu.Tables` holds 1,236 `UInt64`s, so tables must
    be emitted as resources.
  - **No tail calls,** so a trampoline.
  - **Record `equals`.** A Java record's `equals` is not Geng's `Eq`, because
    of `-0.0` and NaN.
  - **Strings.** `String.compareTo` is UTF-16 order, and a Java `String` can
    hold a lone surrogate. JS's fixes apply.
  - **Float layout.** `Double.toString` does not lay out floats as R5 does.
  - **Class files.** Module names collide on case-insensitive filesystems.
  - **Undecided:** where `jvm` sits in the runtime hierarchy, and what `java`
    means as an extern language. Today `java` is refused as an unknown
    language.

## 6 · Where the documents and the tree disagree

Found while writing this document and `state-of-geng.md`'s rewrite. M2's survey
will read these documents, so each one is a wrong answer waiting for a reader.

| document says | the tree has | record |
|---|---|---|
| D73, `jvm.md` §V5.1 and `open-items.md`'s JVM constraints: "`core` stays at zero `@externPure`" | two, `Json.Value.parseWith` and `Bytes.Decode.guard`, both with Geng bodies (D222, D231). They keep D73's intent — every backend can compile them — but D73 is not amended | **new** |
| P1 and C13: four mandatory effects, including a monotonic clock (`Time.monotonic`, `time_monotonic`) | no monotonic clock anywhere in `core`. `core`'s host effects are instead `Time`'s now, here, every, cancel and zone name, `Process.sleep`, `Random`'s entropy, `Bytes.hostEndianness` and `Console` | **new** |
| `concurrency-native.md` §N7.1, §N7.2 and the M3 constraints point at `Gren/Kernel/Scheduler.js` and `Array.js:207`; `ffi.md` F4 says JS's `Source` belongs to `Scheduler.js` | both files are deleted; the scheduler is emitted by the backend (§SO24) | stale |
| `m1a-c-spike.md` §X13: 17 derived, 2 assumed, 1 absent | `harness/spike/FINDING.txt`: 25, 2, 0 | stale |
| `m1b-json.md` §O12.7 and `m1b-arr-prim.md` §AR16.4: eight kernel files, `Platform.js`, `Scheduler.js` and `Time.js` among them | five | stale |
| `core.md` C13 and `jvm.md` §V2: "about 150 primitives" | 170 codes, 162 live | stale |
| `open-items.md` "Named risks": `Source`, `geng protobuf`, the `@prim` type table and `geng.lock` unchecked | all built | stale |
| `open-items.md`: "the three package ports (D23)" may run beside M2 | ported, except `gren-argparse`'s examples and suite | stale |
| `packaging.md` K10 step 3: the formatter's fixtures keep `.gren` | `.geng` since D325 | stale |
| `docs/upstream/README.md`: 45 reports, 21 waiting | 46, 22 waiting | stale |
| `CLAUDE.md`: `gates.py` runs them all "in about 7.5 minutes" | that was seven gates; nine took 989 s (§MF10.4) | stale |
| `open-items.md`: a program writing `hello` is 176 KB, and a shortest-digits primitive would take Ryu "out of every JavaScript bundle" | `hello` is **48,632 bytes** and links no Ryu symbol and no table; Ryu is only in a program that prints a float (`m1b-ryu.md` §Y16.5) | **measured 2026-09-17**, `open-items.md` amended |

The two **new** rows need a decision rather than an edit. Either D73 and P1 are
amended to say what `core` does, or `core` changes to match them. Both are
registered in `open-items.md`. The stale rows are edits to make when their
documents are next touched.
