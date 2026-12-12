# Geng's warts

Written 2026-09-17, at the end of M1b's close-out, as the companion to
`state-of-geng.md`. That document says what Geng is; this one says what it costs
and what is not right yet:

- **§1–§3:** where Geng on JavaScript is slower, larger or worse-behaved than
  Gren was.
- **§4–§5:** what the next backends inherit from the way M1b was built. The
  BEAM and native C are no longer among them: M2 and M3 built them, so §5.1
  and §5.2 are records of what was inherited and what it turned out to cost,
  and WasmGC at M5 and the JVM at M6 are what is left.
- **§6:** where the documents describe something other than the tree.
- **§9:** a ledger, per platform, of the number operations that cost
  considerably more than the host's (opened 2026-09-21).

Nothing in §1–§6 is new work. Almost every item is already registered in
`open-items.md` or accepted by a numbered decision, and each entry cites the
record. What this document adds is all of them in one place, ranked. The
exceptions are marked **new**: things found while checking this document against
the tree at `93feddf`.

*Checked against the tree again on 2026-09-22, with M2's BEAM backend and its
interop half built (`c99c794`). Every count in §4 and §5 was re-measured, and
what the BEAM answered is written where the question was asked. An entry whose
italics say "built" or "closed" is kept rather than deleted, because what was
inherited is the thing a later backend will inherit too.*

*And on 2026-10-20, with M3's native backend built (`m3-closeout.md` §CL31):
§4's X1, X6–X8, X16 and X18 say what native answered, §5.2 is rewritten as
§5.1 was, and §6 has a third pass. What a user of the native target must know
is `docs/user/native.md`.*

**§7 is the decision** taken over the whole document on 2026-09-17: what is
fixed before M2 (D332), what is deliberately left, and the rule on what has to
be the same on every platform (D331). A reader who is here to do the work
starts at §7.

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
| 1 | `String.fromFloat`, and everything that prints a float (`inspect`, `Json.Encode.float`) | was about **35×** on node 22, **86×** on node 18: 2.63 µs a float, against 73 ns — now **4.5×**, 319 ns; the JSON encoder, which D340 missed, 31× `Json.js` on numbers and now 7.2× | host `Number::toString` | `m1b-ryu.md` §Y16, §Y16.8, §Y16.9, `m1b-json.md` §O4, D328, D340, D341 | **built** (D340; the encoder D341) |
| 2 | `Int64` and `UInt64` arithmetic, as `BigInt` | **2.2×** on timestamp-shaped code; **22–33×** in tight loops | stock's float64, which is wrong past 2^53 | `representation.md` R2.1, D74, D329 | accepted, on new grounds |
| 3 | sorting already-sorted input; `sortBy` | was **5.85×**; **6.48×** — now **0.54×**; **4.55×** | old kernel (TimSort) | `m1b-arr-prim.md` §AR17, D238, D330 | **fixed in part** (D330) |
| 4 | every `Int` comparison is a kernel call | was: bypassing it took a JSON parse from 1,058 to 700 ms; now a `<` loop is 0.55× what it was and below stock | `i32_lt` written directly | `m1b-json.md` §O12.6, `m1b-classes.md` §G51, D333 | **fixed** (D333) |
| 5 | Unicode string functions: `trim`, `words`, `toUpper` | was **10–20×** — now **4.8×**, **15×**, **6.9×** | host | `m1b-str.md` §T16.2–§T19.3, U2, §7 "After the seven, measured" | accepted |
| 6 | JSON parse on the fast path; the Geng parser | **1.9–2.7×**; 3.8–5.6× `JSON.parse`, re-measured and unmoved | old kernel | `m1b-json.md` §O21, §O15, §7 "After the seven, measured" | accepted |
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
  on a float-heavy input (§BY10). *D340 did not reach the encoder:
  `Json.Value.number` called `Ryu.decimal` itself, and was 9,034 ms on that
  input after the seven (§7, "After the seven, measured"). D341 moved it onto
  the same row: 2,092 ms, 7.2× (`m1b-ryu.md` §Y16.9).*
- **The fix is decided: D328** (`m1b-ryu.md` §Y16.6). A shortest-digits
  primitive, cut at digits-and-exponent so R5's layout stays in Geng, with the
  Ryu port kept as the portable implementation for backends with no host
  shortest printer. **7.0× measured** — 2,713 ns to 385 — and it takes 27 KB of
  powers of five out of every program that prints a `Float`. Not built.
  §Y5's 24-bit limbs are 9.7× the `BigInt` multiply and still lose to it;
  `Float32` keeps Ryu, because the host search disagrees on 0.196% of singles
  and every one is a tie (§Y16.4).
- **Built 2026-09-18 as D340** (§Y16.8). The digits come from
  `String.shortestDigits`, an `@externPure` whose JavaScript row is
  `toExponential()` and whose Geng body is Ryu, so every other backend gets the
  portable path with nothing to wire. **319 ns a float**: 7.2× the Ryu path and
  4.5× the host. A program printing a `Float` is 67,374 bytes with no Ryu
  table, and `accept/float-shortest-digits` holds the host to Ryu over 2,955
  values.

The same `BigInt` cost will land on fdlibm when it is ported (A9). fdlibm reads
a float's high bits on most calls through `Math.toBits`, which answers a
`UInt64`. A9 **estimates** 2–5× for fdlibm against libm; nothing has measured
what `BigInt` adds on JS.
*Measured 2026-09-20 (`m2-fdlibm.md` §FD3): half. A Geng `log` is 61.8 ns
through `Math.toBits` and 28.0 ns with its words through a `DataView`, against
the host's 4.9 ns.*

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
- **Every `Int` comparison was a kernel call; D333 fixed it** (`m1b-classes.md`
  §G51, 2026-09-17). `Ord` and `Eq` at `Int`, `Float`, `Bool` and `Char` are
  written over `i32_lt`, `f64_lt`, `i32_eq` and `f64_eq`, and `Utils.js` is
  gone. A `<` loop went from 0.132 ms a round to 0.072, below stock's 0.10;
  sorting `Int`s from 3.42 to 2.55, stock's 2.40 within noise;
  `String.fromFloat` 0.83× and the Unicode functions 0.75–0.79× as a side
  effect. JSON parse did not move, because `Json.Value` had already bypassed
  it, and its four helpers are deleted. What follows is the record as it was.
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
collector and `Ord Int` (§1.3). *D333 took `trim`, `toUpper` and `words` to
0.79×, 0.75× and 0.77× of what they were, as whole runs (`m1b-classes.md`
§G51.2).* `graphemeLength` goes the other way: 60 µs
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
- **Encode was float printing** (§1.1), and after D340 it still was, because the
  encoder called Ryu itself; D341 took it onto `shortestDigits`, and numbers
  encode at 7.2× `Json.js` where they were 31× (`m1b-ryu.md` §Y16.9). The text input has no floats and still encodes at
  about 3× `Json.js`; half of that is V8 flattening the rope the encoder builds
  and the rest a codepoint-at-a-time scan (§7, "After the seven, measured").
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
  the four because it multiplies by the high halves only.* *Since D340
  (§Y16.8): a program printing a `Float` is **67,374 bytes** and links no table,
  so printing a float costs 18,655 bytes; `Float32` still links two.*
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
  *2026-09-22: eleven gates, 2,592 s together — `beam.py` (1,164 s) and
  `fmt-fuzz.py` (1,852 s) are the two M2 added, and `suites.py` runs alone
  first, at 63 s, because some suites measure wall-clock time. The `-O0`
  question is still unasked.*

## 3 · JavaScript: behaviour worse than Gren's

These are not speed. Each is a place where a program that worked on Gren
fails, or fails differently, on Geng.

- **Derived `==` on deeply nested data overflows the stack — new, measured
  2026-09-17; fixed the same day by D334** (`m1b-classes.md` §G52). *The
  "why" below was wrong: the record's fields were already compared inline, and
  the recursion was under an `if` because `rest` sorts before `value`. A
  derived `eq` now compares the component that mentions its own type last, and
  `accept/eq-deep-chain` passes at 100,000 on `geng-hs` and on stock. A derived
  `compare` keeps §2.2's order and is a loop only when the recursive field is
  compared last (`accept/ord-deep-chain`).* The record as found:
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
- **`Debug.todo` does not crash** — *fixed 2026-09-17 by D335
  (`m1a-lowering.md` §L4); `accept/debug-todo` holds it.* It answered a
  JavaScript closure at any type, where stock 0.6.6 crashes. It was a fork
  regression (`m1b-extern.md` §H18.4).
- ~~**The REPL prints a `Char` as a number**~~ (`120 : Char`), because it
  printed through `Debug.js`'s untyped walker rather than `inspect` (§H18.3).
  *Gone with the REPL on 2026-09-21 (D410): `inspect` is the one printer, and
  the walker it disagreed with is deleted.*
- **Self tail recursion depends on the tail-call pass.** A build without the
  passes crashes at 200,000 levels where the pass makes a loop. Only the
  `geng-hs-nopasses` harness target runs that way, so no user build is exposed
  (D169). Mutual tail recursion has no pass on V8, the same as stock. *Measured
  2026-09-21: a local pair overflows node 22 between 5,000 and 10,000 deep,
  while the BEAM is unbounded since D397; tabled to `open-items.md`'s pre-M3
  gate with a candidate pass.* *A local group whose calls to one another are
  all tail calls is a loop on every backend since D479 (`pre-m3-tail.md` §MT5),
  held a million deep by `accept/mutual-tail-deep` (D481). A top-level group,
  or one with a call that is not a tail call, still has no pass on V8, and
  nothing in 679 modules goes deep through one (§MT2).*

## 4 · What every next backend inherits

M1b was built and measured on JavaScript only. Every corpus case-run, every
gate and every ported suite runs on node. These are the pieces of M1b that a
second backend will meet first.

**X1 · Every extern in the tree is `js`.** *`core`'s are not, since
2026-09-20: D387 (`m2-beam.md` §BM19.2) gave its ten an `erlang` row each.*
- **The count.** `core` has 10 `@extern`s and 4 `@externPure`s (the count said
  2, then 3 at D340, and it is 4: `Json.Value` declares `shortestDigits` of its
  own); `node` has 83,
  `crypto` 30, `stream` 16 and `url` 2. None but `core`'s ten has an `erlang`
  or `c` row. *Re-counted 2026-09-22: `core`'s ten are unchanged and its pure
  ones are **six**, since `Inbound.check` (D422) and `Outbound.out` (D428) are
  `@externPure`s with a `js` row and an `erlang` row each, both of which a
  backend replaces with what it generates rather than calls. The `beam`
  package is the first with `erlang` rows and no `js` row at all: 15 of them
  and one pure. `node`, `crypto`, `stream` and `url` are still `js` only.*
- **What that means for a BEAM build.** D320's target gate runs before any
  backend, so a BEAM build of any program that uses `Console`, `Time`,
  `Random`, `Process` or `Bytes` was refused at once. *Answered 2026-09-20:
  the ten rows exist and their implementations are five Erlang modules in
  `core`'s `src/Ext/`, so such a build now reaches `NO BACKEND FOR THE
  TARGET`. `node`, `crypto`, `stream` and `url` are still `js` only, and a
  BEAM program that imports one is refused — which is right, since their
  implementations are the host's.*
  *Re-counted 2026-10-20, with M3 built: `core` has 11 `@extern`s, each with a
  `js`, an `erlang` and a `c` row, and 9 `@externPure`s, 5 of them with a `c`
  row; `os` has 34 `c` rows and no other, `log` 3 in each language, and
  `gren-lang/test` one. A `c` row's C is the package's `src/Ext/*.c`
  (`m3-native.md` §NA31). `node`, `crypto` and `stream` are still `js` only,
  and a native program that imports one is refused at D320's gate; `url`'s two
  have Geng bodies since §CL10, so it builds natively.*
- **The two pure ones have Geng bodies, which is weaker than it sounds**
  (D222).
  - `Json.Value.parseWith`'s body sends every other backend to the Geng parser,
    which is 1.7–2.9× the fast path.
  - `Bytes.Decode.guard`'s body just runs the decoder, so off JavaScript a deep
    decode crashes where JS answers `Err "the stack was exhausted"`. No corpus
    case holds that promise at depth. *Still so natively, where the crash is
    D489's stack message after 1 GiB of stack: a note in
    `docs/user/native.md`.*

**X2 · What a new backend owes `core`, in total.**
- **The primitive table.** 162 typed primitives: numeric and conversion 109,
  `str_` 18, `bytes_`/`bt_` 8, `arr_` 7, `tr_` 7, `task_`/`source_` 13. All 170
  codes must decode, including the 7 retired ones. *Now **175 live of 183
  codes** (`core.md` C13 keeps the running count): `i32_clz` at D345, D342's
  eight narrow conversions at D348, fdlibm's three word primitives at D391 and
  `task_parallel` at D398. `Geng.Beam.Prim` answers 168 of them by name, which
  `harness/beam.py` holds to the table the compiler gave it.*
- **The rest.** `core`'s 12 externs, a scheduler, record update, and the 26
  names that are still kernel JavaScript (X3). *16 extern declarations and
  **one** kernel name as of 2026-09-22 (X3, X21).*
- **The shape rules.**
  - Codes are append-only.
  - A primitive answers a sentinel, never a Geng constructor (D254).
  - A helper the backend emits may not name a Geng value.

**X3 · Five kernel files survive, and three have no owner.** *One survives, as
of 2026-09-21, and it has an owner: `Debug.js` is 37 lines and holds `log`
alone (X21, D344, D345, D410, A9's port).*
- **`Math.js` and `Basics.pow`** wait on fdlibm (A9), which is allowed to run
  *beside* M2. So the kernel splicer cannot be deleted before A9 lands.
  `Math.sqrt` still goes through the kernel too, although `f64_sqrt` exists and
  is correctly rounded. *`sqrt` is `f64_sqrt` and the five constants are
  literals since D344 (`m1b-extern.md` §H18.6).*
- **`Utils.js`** — *deleted by D333* (`m1b-classes.md` §G51). It backed `Ord`
  and `Eq` at `Int`, `Float`, `Bool` and `Char`, which are the primitives now,
  so four kernel files survive, and two of X2's 26 names are gone.
- **`Bitwise.js`.** `countLeadingZeros` has no `i32_clz`. *D345 appended it and
  deleted the file.*
- **`Basics.js`.** `not`, `and`, `or`, `xor` and `toFloat` are reached only as
  unsaturated values. *Geng since D344, and the short circuit of `&&` and `||`
  moved from the JavaScript backend into the lowering (X21).*
- **`Debug.js`.** `log`, and a value walker of about 130 lines in a 229-line
  file, which only the REPL uses.
  *`todo` left with D335; it is `ECrash Todo`, which each backend emits itself.
  The value walker left with the REPL (D410), and `Math.js` and `Basics.js`
  were deleted by A9's port (D391–D395), so `Debug.js` is the only kernel file
  in the tree and `Debug.log` the only live kernel name.*

Until these become primitives or Geng, every backend hand-writes all 26 names (24
since D333) in
its own kernel. The C spike already had to (`Utils.compare`, `Basics.and`). This
is registered as "Four kernel names that no step owns" (`m1b-extern.md`
§H18.1–§H18.5).

*What the BEAM actually owed, 2026-09-22: one name. `Geng.Beam.Emit.globalCall`
refuses a `kernel` home by name, so the backend never had to hand-write a
kernel at all — the two accept cases that reach one are skipped and say why
(X4), and `Debug.log` is `core.md` C13's `debug_log` primitive rather than a
kernel reference on that side. A second backend inherits one name, not 26,
which is the whole of what X3 asked for.*

**X4 · Transcendental math is still the host's.** ***Closed 2026-09-21*** (`m2-fdlibm.md`
§FD13): all ten are fdlibm in Geng, the same bits on both backends, and the BEAM
runs every accept case. A9 requires `sin`, `pow` and
the rest to be Geng, and forbids a backend from substituting libm or Erlang's
`math`. Until the port lands, the BEAM, C and the JVM will differ from JS in the
last bits, which is a hole in the differential harness the moment a second
backend exists. The cost is estimated at 2–5× and never measured (§1.1).

*Measured 2026-09-20 (`m2-beam.md` §BM19.10).* The second backend exists, and
the hole is **two accept cases**: `float-transcendentals` and
`float32-single-precision`, which want `Basics.pow` and `Math`'s nine. The BEAM
backend refuses them by name rather than substituting Erlang's `math` —
`Geng.Beam.Emit.globalCall` errors on a `kernel` home, which is the rule
`Geng.Beam.Prim` already applies to a primitive `geng_prim` has not got — so
the harness reports a skip that says what is missing rather than a divergence
in the last bits. They are the same two `harness/beam.py`'s link half skips
(their emitted link names a kernel module), and they are the only two cases in
the whole accept corpus the BEAM does not run. A9 is now a named,
two-case debt rather than an unbounded one.

*Surveyed 2026-09-20 (`m2-fdlibm.md`).* The cost is measured on one function,
`log`: 12.7× the host on JavaScript and 40.4× on the BEAM, not 2–5× (§FD3).
*Started the same day (§FD10).* `log` and `log10` are ported, over D391's word
primitives, at 5.3× the host on JavaScript and 26.8× on the BEAM, so
`Math.logBase` is no longer the host's. `atan`, `atan2`, `asin` and `acos`
followed (§FD11), and `sin`, `cos` and `tan` (§FD12), which deleted `Math.js`.
`pow` is what is left.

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

*Answered 2026-09-18 by D350:* `m1b-bracket.md` §E18 is the mechanism as a
specification, written from the emitted helpers in terms a backend without
JavaScript can implement, with the corpus case that pins each rule and a list
of what is JavaScript's own.

**X6 · Record update is a JS helper, and two dead kernel rows remain.**
- **Record update.** `_Record_update` is emitted in every program (D288). It
  used to reach `_Utils_update` only through an accidental import chain. Native
  needs a struct copy-and-overwrite, which the C spike never had: `Low` crashes
  on `EUpdate`. *Built at M3: `Geng.C.Low` lowers `EUpdate` to `XUpdate`, a
  copy of the struct at its layout with the named fields overwritten, and no
  helper is emitted (`m3-native.md` §NA21).*
- **The dead rows.** `Generate.CoreJS.Expression` still writes `_Utils_cmp` and
  `_Utils_ap` rows with no link edge. `_Utils_ap` is no longer defined, so
  reaching that row would crash. *Deleted 2026-09-18, along with the `lt`, `gt`,
  `le`, `ge` and `append` rows that wrote them. The rows matched a call to
  `Basics` with two arguments. `<` and `++` are class methods, so a call to one
  carries a witness: before the passes it has three arguments, and after them
  it is a specialized copy under another name. None of the post-pass goldens
  calls one of those names, and `(<) 3`, `(>=) 3` and `(++) "a"` behave
  correctly on all five fork targets.*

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

*Native answered it the BEAM's way, by shape rather than identity, and
checked less (`m3-native.md` §NA31, `ffi.md` F3). A value crosses a `c` row
as its shape's C type, a type variable as a slot tagged with its shape (D515),
a Geng value the row holds as a `Handle` opened at its shape (D516), and a
function as itself with an adapter for the shapes its use calls it at (D757).
A task row takes its arguments and a wait, answers through `geng_succeed` or
`geng_fail` and returns a cancel function, which is D193 in C. Below the
shape nothing is checked: a record where a `String` is declared is trusted
(D773), a note in `docs/user/native.md`. Discovery is `src/Ext/*.c`, as for
the other two.*

**X8 · Stack depth is JavaScript's wherever a guard exists** (§3). The protobuf
depth item in `open-items.md` asks for a decision before M4's compiler reads Core
through Geng: "a runtime that does not recurse per message, or a fixed depth
limit". The derived-`==` regression in §3 belongs to the same decision. *D331 answered
it with a floor per shape; D334 set the first one, 100,000 for a derived
comparison through the type's own constructor (`classes.md` §2.3).* The
`json-deep` (100,000 levels) and `array-eq-large` cases pass only because of
the tail-call pass (D216, D241). *Natively the stack is D489's: a thread with
a 1 GiB stack and a guard, whose exhaustion is a crash with a message and
exit 1, and `accept/recursion-ten-million` is its floor (`m3-closeout.md`
§CL10).*

**X9 · Performance debts written into `core`'s Geng, which every backend
inherits.** These are not JavaScript costs. They are Geng code that is slow on
any backend until a primitive or a rewrite fixes it:
- ~~every `Int` comparison through `compare` (§1.3)~~ — fixed by D333;
- the merge sort with no run detection (D238; D330 only hands back an already ordered array and keys `sortBy` once);
- every `Bytes` width built from single bytes (D232);
- two allocations a decoding step (D229);
- `Array.partition`'s quadratic copying;
- record witnesses rebuilt at each use;
- `++` no longer folding a literal chain;
- `String.fromFloat`'s fix **is** a shortest-digits primitive — *built as
  D340, an `@externPure` with Ryu as its body, so a backend with no `js`
  row answers it by compiling the body* — and every backend
  now has to answer it — with its host's shortest printer where that agrees with
  Ryu, and with `String.Ryu.decimal` where there is none, which is C at M3 and
  WasmGC at M5 (D328, `m1b-ryu.md` §Y16.6). The port is kept for exactly that,
  and `String.fromFloat32` still calls it on every backend (§Y16.4).

**X10 · Specialization is written twice, and moves to Geng at M4.** *It did
not move at M2: D382's seam lets the BEAM backend read the Core the Haskell
passes produced, so the port waits for self-hosting.* The Haskell
`Specialize.hs` is 874 lines, the budget for the port (648 before D351, D353,
D355 and D357). D169 made all three passes default-on, so the port inherits
that default. One gap travels with it, registered:
- a witness-abstracted binding's use-site type omits its witnesses (§G27.6,
  §G49.9).

A local constrained definition is specialized since D357 (`m1b-classes.md`
§G55), so the port has that to carry too.

**X11 · Two parsers until M4** (D86). `harness/fmt.py` holds them together:
- **~~Open disagreement.~~** `geng fmt` refused a `when` whose branches sit at
  the `when`'s column (`compiler-common#11`), and an argument at its function's
  (`#14`). *Fixed 2026-09-18 as D352 (`m1a-fmt.md` §F13); `fmt.py` now parses
  every package the fork builds, which is where it would have been caught.*
- **Older Unicode.** The formatter's "printable" tables are hand-written at
  Unicode 15.0, against `core`'s generated 17.0.0.
- **Not using the pinned database.** `Build.hs` still asks Haskell's
  `Data.Char`. *The REPL did too, until D410 deleted it.*

**X12 · The wire schema is still version 5 with reserved fields.** *Closed
2026-09-17 by D336 (`m1a-wire.md` §B24): version 6 stamps it, and every
reader refuses version 5 by name.*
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
survives at 229 lines since D335, and the emitted scheduler keeps numeric `$` tags for its
rendering. A second backend with a REPL would need an `inspect`-based printer.
Undecided since the first review (`state-of-geng.md` §6). *Decided
2026-09-21, D410: `geng repl` is deleted (`m2-interop.md` §EI18.5). Done the
same day (§EI19), and `Debug.js`'s walker went with it: 37 lines are left.*

**X14 · `Process.spawn` and `kill` are in `core` until the concurrency package
exists** (D248). P2 says they do not survive. They are `task_spawn` and
`task_kill`, codes 168 and 169, so every backend implements unstructured spawn
and kill now, and will retire them later with their codes kept.

**X15 · `Source`'s single reader is not enforced** (D245). A check would need
the only primitive that knows what a process is. Emitting into a closed source
does nothing.

**X16 · Corpus cases written for new backends do not exist yet.**
- **Written into the documents, not the corpus:**
  - ~~`accept/prim-coverage`~~ ("so a new backend that has not implemented a group
    fails here first") — *written, D337; eight live primitives turned out to be
    unreachable from outside `core` (`m1b-int.md` §I21.2)*;
  - `intrinsic-agreement`, `array-transient-set`, `array-aliasing`,
    `ffi-int64-boundary`, `source-bracket` and `task-concurrent-order`;
  - ~~`reject/row-polymorphic-recursion`~~ — *written, D337; rejected*;
  - ~~any case for `Debug.todo`~~ — `accept/debug-todo` since D335.
- **Run on one backend only.** `inspect-format`'s byte-identity claim has run
  on JavaScript and nowhere else (`core.md` C12, `representation.md` R6,
  `ffi.md` F8). *Not so since 2026-09-20: `geng-beam` is a `run.py` target and
  runs the whole accept corpus, so every case that is not skipped is held to
  the same expected output on both backends. The two exceptions are named
  (X4), and the 35 divergences each carry a `divergence.txt`. What is still
  one-backend-only is the reject corpus's wording and the suites (X17).*
- *Cases written for the second backend do exist now: `corpus/interop/`, 20 of
  them, each an Erlang driver calling into a Geng build, which is the shape
  the list above was asking for.*
- *And for the third, 2026-10-20: `geng-c` and `geng-c-gc` (the second under
  `GENG_GC_STRESS`) run the whole corpus, 256 of 288 cases passing, 31 skipped
  for `stream`, `crypto`, `node` or a `js` extern, and one recorded
  divergence, `let-generalized-log`. `harness/native.py` holds the kernel's
  primitives to JavaScript's, and `harness/embed.py` builds every pure accept
  case as a library and calls it from C and Go. The five named cases above
  were never written under those names; what they asked for is held by
  `prim-coverage`, `array-transient`, `ffi-roundtrip` and `task-combinators`.*

**X17 · The ported test suites run on node only.** `gren-lang/test`'s
`runThunk` is a `js`-only `@externPure` with no Geng body, so the test framework
itself does not build for another backend (`m1b-test.md` §TS2.3). `core`'s 731
tests — 805 since §TS10 — will not run on the BEAM until it has one.
*Still true on 2026-09-22:
`runThunkWith` has one `js` row, and `harness/suites.py`'s 23 suites are all
node. What the BEAM has instead is the accept corpus and
`corpus/interop`, which is a weaker claim about `core` than its own suite.*
*Closed for the BEAM on 2026-09-25 (D459) and natively on 2026-10-17 (D759,
`m3-closeout.md` §CL13): `runThunkWith` has `erlang` and `c` rows, and
`core`, `test`, `compiler-common`, `url` and `diff` run on all three at the
same counts.*

**X18 · Packaging reaches no further than node.**
- **No browser.** There is no browser package, and a task `main` builds for
  node only. TEA as a library is registered, not scheduled (D271).
- **Unchecked axes.** `runtime` is not checked against `target`, so a
  `browser` application built for `beam` reaches the extern gate before
  anything says it is odd (§MF9.5). `geng init` never writes `target`.
  *Fixed by D405 (`m2-interop.md` §EI11): `Compiler.Outline.runtimesFor` is
  the table of which runtimes a target admits, `runtime = "beam"` exists and
  is the node platform, and two reject cases hold the pairs it refuses.*
- **Nothing published.** Nothing first-party is published, and the resolver is
  gated over `git://` only.
- **No host dependencies.** There is no design for npm, hex or Maven
  dependencies. It is to be decided per extern language (`jvm.md` §V4.5).
  *The BEAM took the first half of it as D418 (`m2-interop.md` §EI21.8): a
  `beam` application's `[application] erlang-libraries` names directories of
  OTP applications, which reach `erlc`, D413's check and `geng run`. Nothing
  fetches them — `rebar3` does that beside `geng make` in the grid port — so
  what is designed is the code path, not the dependency.*
- *Native, 2026-10-20: an application builds for `runtime = "os"` with
  `target = "native"` (D500), and a library for `runtime = "host"` (D619).
  An executable links the C library of the machine that built it, the Nix
  store's under `devbox`, and a library for others needs an old glibc
  (`m3-embed.md` §EM9); both are notes in `docs/user/native.md`, and making
  one for another machine is M7's.*

## 5 · Platform by platform

### 5.1 · BEAM (M2) — **built; this is the record of what it cost**

M2 built the backend (`m2-beam.md`) and its interop half (`m2-interop.md`).
Each item below is kept with what the answer turned out to be, because the
question is the one M3, M5 and M6 will be asked in their turn.

- **The survey's six open questions** (`state-of-geng.md` §5.6) are answered:
  1. *what a fiber sees when a linked foreign process dies* — a tree runs in
     one process with one scheduler (D375), a link's abnormal exit stops it
     with that reason, and a `Beam.Server` traps its parent's so a supervisor's
     `shutdown` cancels the callback and runs its releases (§EI16);
  2. *a raw `spawn` in a `beam` package* — refused: D368 gives a task a life of
     its own only as an OTP child or a `Task.parallel` child, so its errors are
     handled before OTP sees them;
  3. *how Erlang runs a Geng function that returns a `Task`* — `geng_rt:run/2`,
     and every root is an entry point Erlang calls with its arguments checked
     (D399, D401);
  4. *typed `send` to a pid* — `Beam.Process.send`, with `Beam.Client.call` and
     `cast` beside it (D416), and what arrives at a server checked against the
     callback's declared type;
  5. *publishing the O(n) message cost* — published, and it is worse than the
     question assumed: every child of `Task.concurrent`, `race` and `map2`
     copies what it captures, not only a message (§BM2), which is why D375
     made a tree's fibers green threads in one process;
  6. *distribution and hot code loading* — `Beam.Process` reaches across two
     nodes (§EI20) and nothing else is designed. Hot code loading is still
     untouched, and R1 still makes it awkward.
- **B2 · No `erlang` rows anywhere** (X1). *Answered: `core`'s ten have one
  each (D387), `src/Ext/*.erl` is the discovery rule, D387 is the task-extern
  shape — a row takes its arguments, then `Succeed` and `Fail`, and answers a
  cancel fun — and `packages/beam` is the platform package. What still has no
  `erlang` row is `node`, `crypto`, `stream` and `url`, which is right: their
  implementations are the host's.*
- **B3 · The passes become a Geng program** shared by the JS and BEAM backends
  (D41, C11): 648 lines of `Specialize.hs`, plus `Case` and `TailCall` (X10).
  *Not done, and M2 did not need it: the BEAM backend reads the Core the
  Haskell passes already produced, across the wire (D382). It is M4's.*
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
  - *Measured, 2026-09-21: the estimates held, and the float one has a second
    part nobody had costed. Every float operation is a remote call into
    `core@Basics` and another into `geng_prim`, with a guard and a `try`, so
    float-dense code pays about 2× on top of the algorithm — which is most of
    why the fdlibm transcendentals are 16–78× the host's on the BEAM against
    1–5× on JavaScript (§9.2, `m2-fdlibm.md` §FD3). The first lever, if one is
    wanted, is inlining the guarded float operations in the emitter.*
- **B5 · `Source` is `make_ref()` plus a selective receive** (F4). No arbitrary
  mailbox patterns in v1. P8's `main` inside a `gen_server` under a supervisor
  is design only. *The BEAM survey measured it (`m2-beam.md` §BM5): a `make_ref()` cannot
  be sent to, and an alias reaches only its creator, so a `Source` is a
  process holding the mailbox. P8 is built too: a Geng module is a
  `gen_server`'s callback module (D406), and a build with no `main` is a
  library OTP starts (D399).*
- **B6 · `Json.Value` has no host-value boundary.** The only JavaScript-value
  walk was `Platform.js` (D220), deleted with ports. Nothing designs how an
  Erlang term becomes a `Json.Value`. *Still nothing does, and nothing has
  asked: `core`'s JSON parser is pure Geng on the BEAM and needs no term walk
  (the grid port ran every message through it). What a term becomes instead is
  D401's check at a declared type, which answers the general question — a
  term is checked into the type the program named — without giving
  `Json.Value` a host boundary.*
- **B7 · Record marshalling** (X7): F2 promises identity, and the JS backend
  found identity does not survive optimization. The BEAM backend has to
  choose. *It chose neither. D367 promises a shape — a record is a map keyed
  by its fields' names as atoms — and D401 **checks** what arrives against the
  declared type rather than believing it, so a wrong term is a boundary crash
  naming where it came in. D425 and D428 finished the thought in both
  directions: a `Dict` or a `Set` crosses as an Erlang map, out as well as in,
  and `Inbound` and `Outbound` carry the conversion where a row's declared type
  cannot. D200's "a type variable is believed" now holds on JavaScript only.*

### 5.2 · Native C (M3) — **built; this is the record of what it cost**

M3 built the backend (`m3-native.md`), its platform package (`m3-os.md`) and
its embedding (`m3-embed.md`), measured it against node across a sweep
(`m3-sweep.md`, `m3-scaling.md`), and closed out what had to be fixed before
it counted as done (`m3-closeout.md`). Each item is kept with what the answer
turned out to be, as §5.1's are. What a user meets is
`docs/user/native.md`.

- **N1 · The specializer does not copy plain polymorphic functions.**
  - **What.** It copies only witness-carrying definitions (D126).
    `Array.map` per element type needs `ETyLam` and `ETyApp`, which are in the
    grammar and the wire format but produced by nothing.
  - **Why native needs it.** Native requires monomorphization (R2).
  - **What has been checked.** The C spike checked monomorphic programs only.
  - *Built 2026-09-27 as `Core.Pass.Mono` (D491–D493, D498, §NA19), without
    the two nodes, since every Core node carries its type. It copies per
    **shape**, not per type (D492), so `Array.map` at two record types is one
    copy, and the front end comes out 1.06× its code. And the premise R2
    rested on moved: D649 (`m3-sweep.md`) found that a derived instance of a
    nested type, `Deeper (Nest (Array a))`, is polymorphic recursion the type
    checker accepts, so not every program has finitely many instantiations.
    Natively a kept witness is now a parameter (D763, §CL12), the one
    dictionary path native has.*
- **N2 · `Low` cannot run without the specialize pass.** It marks the witness
  and type-application nodes absent, while R1 says witness passing is the
  semantics every backend must be able to emit (`m1a-c-spike.md` §X7).
  *Answered by D763: `Low` lowers `EWitLam` and `EWitApp` as one C function
  taking its witnesses first. `specialize` and `mono` still run first on every
  native build, and no `geng-c` target runs without them.*
- **N3 · The C spike is not a backend.**
  - **What it lacks.** It has no harness target, no scheduler, no `Task`, no
    `main`, no `String`, `Array`, `Dict` or `Bytes`.
  - **How it runs.** It reads in-process Core rather than the wire format, and
    allocates from a bump allocator that never frees. `EUpdate` and `EArray`
    crash.
  - **What it had to do by hand.** It needed the kernel names in X3, and
    constructor tags emitted into a header, since a hard-coded `True = 1`
    silently inverted comparisons.
  - *Answered: `packages/c-backend` (D491, D501–D504, §NA21), written in Geng
    and reading the passed stage over the wire as the BEAM's does, 9,357
    lines, with a runtime of 5,004 lines of C. The spike and its kernel are
    deleted (D504). `geng-c` runs 256 of the corpus's 288 cases, the rest
    skipped for a package with no `c` row, and one recorded divergence.*
- **N4 · Tail calls.** Mutual tail calls need D14's trampoline, proven only at
  10⁷ depth. Self tail calls depend on the tail-call pass (X8). *A local group
  of mutual tail calls reaches C as one function since D479, a loop that never
  touches the trampoline; top-level groups and calls to a function value in
  tail position still do (`pre-m3-tail.md` §MT4).* *Built: `Low` trampolines
  a top-level group whose members are functions with one result shape, and
  `mutual-recursion` runs ten million deep on it. A group whose members
  answer different shapes is not trampolined.*
- **N5 · D19's guard page and handler for stack exhaustion are not built.** The
  spike segfaults on deep non-tail recursion, which on JS is a `RangeError`.
  *Built as D489: the program runs on a thread with a 1 GiB stack and a
  guard, and running out is a crash with a message and exit 1, held at ten
  million frames. Two things it does not reach are release notes: clang
  makes a runaway `1 + f (n + 1)` a loop that never ends (§CL13), and
  `Bytes.Decode.guard` does not catch it (X1).*
- **N6 · Boehm's costs are accepted** (D5): no moving, possible false retention,
  stop-the-world pauses, no growable stacks, and a handle table because it
  cannot see foreign pointers (`state-of-geng.md` §3). *What they cost,
  measured: Boehm alone made the backend compiling itself 1.6× node's time,
  75–80% of it collecting (§NA32). Tuned (D488, D520–D523) and with a
  copying nursery of Geng's own in front of it (D561–D566, `m3-memory.md`),
  native is ahead of node on all seven memory programs, the self-compile
  0.79 s against 2.32. The nursery pins what a stack word points at, and
  that is where what is left lives: a stale word keeps what it reaches
  (`m3-remset.md` §RS13), a minor collection walks a deep pinned stack
  (D737), and a large array copy costs more than node's (option H), all
  registered. Growable stacks were not needed, with one thread. The handle
  table is built, for the embedding (D628).*
- **N7 · Registered M3 constraints, all unbuilt.**
  - The D18 interpreter must be a one-process scheduler, not an evaluator.
  - The transient must carry its owning thread; the JS helper has no check.
  - `concurrent`'s order stays unspecified.
  - **A sequential `race` is not a race.** Run in order it always answers its
    first element, and a timeout never fires; only a real scheduler (§N7.2)
    fixes it.
  - *All four answered. The runtime is §E18's scheduler on one thread, waiting
    in `ppoll` on its descriptors and its earliest timer (D495, D527, §NA7);
    `race` is a race, and `geng-c` runs `task-race`. The transient carries
    its owner (`runtime/geng.h`). `concurrent`'s order is unspecified and now
    says so in `Task` (D790).*
- **N8 · `os` and the embedding ABI are design only.**
  - **`os`.** P5's file API, Linux first.
  - **Embedding.** A handle table, D20's global lock, D21's status returns, and
    `.so` exports that are monomorphic and task-free (D7, D15). A Go host under
    `GOGC=1` "should be proved early".
  - *Both built. `os` is `packages/os`, `Os.Path`, `Env`, `File`, `Directory`,
    `Process` and `Error`, with an `…AsBytes` form for every operating-system
    string (`m3-os.md`, D526–D536, D546–D548). A `runtime = "host"` build is a
    library and a header (`m3-embed.md`, D615–D636, D639), each call on the
    library's own stack on the caller's thread; `embed.py` calls every pure
    accept case from C and from Go under `GOGC=1`.*
- **N9 · Row-polymorphic recursion.** *Checked 2026-09-17 (D337): the
  typechecker rejects it, on stock and the fork alike.* Nobody had checked that the typechecker
  rejects it: "if it does not, monomorphization diverges" (R3). The reject case
  does not exist. *The other door was open: N1's nested type.*
- **N10 · A UTF-8 `String` pays for codepoint indexes.** Every index at the
  public API is an O(n) conversion on non-ASCII text, and `str_length` is O(n)
  on both encodings (D206). *Half answered by D778 (§CL18): a string keeps its
  count once counted, so an ASCII string's indexes are O(1) and five ASCII
  index loops went from 11–75 s to 0.012–0.025 s, ahead of node. On other
  text an index still counts from the start, and an index loop is quadratic
  on node too.*

What M3 found that nobody had asked, for the next backend: the C compiler is
a dependency with limits of its own, a parser that crashes on a deep
expression and a pass quadratic in a long `if` chain, which the backend now
cuts round (D783, D784); and the record of where a native program is slower
than node is a list of explained costs (D758, §CL18), not a bar.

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
  none (§6). *D338 amended D73 to "none without a Geng body"; D340 made it
  three.* `jvm.md` §V2's "~150 primitives" is now 170 codes, 162 live.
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
| D73, `jvm.md` §V5.1 and `open-items.md`'s JVM constraints: "`core` stays at zero `@externPure`" | two, `Json.Value.parseWith` and `Bytes.Decode.guard`, both with Geng bodies (D222, D231). They keep D73's intent — every backend can compile them — but D73 is not amended | **new**; *answered by D338: D73 amended, a `core` `@externPure` must carry a Geng body* |
| P1 and C13: four mandatory effects, including a monotonic clock (`Time.monotonic`, `time_monotonic`) | no monotonic clock anywhere in `core`. `core`'s host effects are instead `Time`'s now, here, every, cancel and zone name, `Process.sleep`, `Random`'s entropy, `Bytes.hostEndianness` and `Console` | **new**; *answered by D339: P1 and C13 amended to that list, `Time.monotonic` registered* |
| `concurrency-native.md` §N7.1, §N7.2 and the M3 constraints point at `Gren/Kernel/Scheduler.js` and `Array.js:207`; `ffi.md` F4 says JS's `Source` belongs to `Scheduler.js` | both files are deleted; the scheduler is emitted by the backend (§SO24) | *fixed 2026-09-18* |
| `m1a-c-spike.md` §X13: 17 derived, 2 assumed, 1 absent | `harness/spike/FINDING.txt`: 25, 2, 0 | *fixed 2026-09-18* |
| `m1b-json.md` §O12.7 and `m1b-arr-prim.md` §AR16.4: eight kernel files, `Platform.js`, `Scheduler.js` and `Time.js` among them | five, four since D333 | *fixed 2026-09-18; §O12.7 had already been amended* |
| `core.md` C13 and `jvm.md` §V2: "about 150 primitives" | 170 codes, 162 live | *fixed 2026-09-18* |
| `open-items.md` "Named risks": `Source`, `geng generate protobuf`, the `@prim` type table and `geng.lock` unchecked | all built | *ticked 2026-09-18* |
| `open-items.md`: "the three package ports (D23)" may run beside M2 | ported, except `gren-argparse`'s examples and suite | *fixed 2026-09-18* |
| `packaging.md` K10 step 3: the formatter's fixtures keep `.gren` | `.geng` since D325 | *fixed 2026-09-18* |
| `docs/upstream/README.md`: 45 reports, 21 waiting | 46, 22 waiting | *not so: the README carries no count, and `state-of-geng.md`'s is 46 and 22 already* |
| `CLAUDE.md`: `gates.py` runs them all "in about 7.5 minutes" | that was seven gates; nine took 989 s (§MF10.4) | *fixed 2026-09-18: ten gates, 1,038 s* |
| `open-items.md`: a program writing `hello` is 176 KB, and a shortest-digits primitive would take Ryu "out of every JavaScript bundle" | `hello` is **48,632 bytes** and links no Ryu symbol and no table; Ryu is only in a program that prints a float (`m1b-ryu.md` §Y16.5) | **measured 2026-09-17**, `open-items.md` amended |

The two **new** rows need a decision rather than an edit. Either D73 and P1 are
amended to say what `core` does, or `core` changes to match them. Both are
registered in `open-items.md`. The stale rows are edits to make when their
documents are next touched.

*2026-09-18, §7 item 6: both decisions are taken, as amendments to the
documents rather than changes to `core` — D338 (`core.md` C13) and D339
(`portable-core.md` P1) — and every stale row is edited, so no row's "tree has"
column is contradicted by its document any more.*

*2026-09-22, a second pass, with M2 built. What this document itself had wrong
is edited above and listed here, since a reader who took §4 and §5 on trust
would have taken four wrong numbers with them:*

| this document said | the tree has | where |
|---|---|---|
| §4 X2: "162 typed primitives … all 170 codes" | 175 live of 183 codes, and `Geng.Beam.Prim` answers 168 by name | X2 |
| §4 X2 and X3: "`core`'s 12 externs" and "all 26 names that are still kernel JavaScript" | 10 `@extern` and 6 `@externPure` declarations, and **one** kernel name, `Debug.log` | X1, X3, X21 |
| §4 X3: "five kernel files survive, and three have no owner" | one file, 37 lines, `log` alone | X3 |
| §5.1: the BEAM's six questions, B2, B5, B6 and B7 as open | all answered, and B7 by a third answer nobody had proposed: a promised shape that is **checked** (D367, D401) | §5.1 |
| §7's "left alone": the REPL's fate "is decided with M4's Geng front end" | decided at D410 and deleted, with its gate and its walker | §7, X13 |

*And one thing outside this document: `open-items.md`'s "Four kernel names
that no step owns" was still open with every name in it gone, and is closed.*

*2026-10-20, a third pass, with M3 built (`m3-closeout.md` §CL31). Read
against the tree and the native backend:*

| document says | the tree has | where |
|---|---|---|
| `state-of-geng.md`: "Geng with M2's BEAM backend built", M3 "under way… §NA16's first step built" | M3 built and closed out, D488–D790 | *rewritten 2026-10-20* |
| this document's §5.2: native's plan from before M3 | every N item answered or measured | *rewritten as a record, §5.2* |
| `state-of-geng.md` §3, `classes.md` §2.1, `DESIGN.md`'s D9 row: Gren has no polymorphic recursion, so the set of types a program uses is finite | a nested type's derived instance is polymorphic recursion the type checker accepts (D649); natively its witness is a parameter (D763) | *amended in all three* |
| `portable-core.md` P7: "Interleaving of effects differs from JS and BEAM" | all three run §E18's scheduler; what `core` promises about order was in no doc comment | *amended, D790; the sentences are in `Task` and `Console`* |
| P9: `accept/task-concurrent-order` | never written; `task-combinators` holds the results' order | *amended* |
| `m1b-bracket.md` §E18.3: `task-combinators` "pins the order answers arrive in" | it pins that answers go by position, whatever order they arrive in | *fixed* |
| `accept/log-lines`: two concurrent children's lines in a set order | an order P7 leaves unspecified | *one child writes both, in sequence (D790)* |
| `Task.parallel`'s doc comment: JavaScript and the BEAM | natively `parallel` is `concurrent` (`geng_prim.h`) | *fixed in `core`* |
| `m3-native.md` §NA6: `Console` "built as `fwrite`" | `write(2)` since D532 | *fixed* |
| `open-items.md`: "A nursery in front of Boehm", "The embedding ABI", "Scaling sweeps", "A sequential `race`", "The C kernel has no primitive at the three new widths" open | all built (D563, §EM15–§EM21, D726–D731, D495, D505) | *ticked* |
| `open-items.md` M7: a `String`'s 48 bytes cited as D779 | D779 is the shared one-character strings; the 48 bytes are §CL18.2's, with no decision | *fixed* |

---

## 7 · What is done before M2, and what is not — **DECIDED** (D331, D332)

Decided 2026-09-17 after the wart-by-wart pass over §1 rows 1–3 (D328, D329,
D330) and a review of everything from row 4 on. Two decisions. D331 is a rule
about the language; D332 is the list of work. The list is written so that
someone who has not read the rest of this document can pick an item up: each
one says what is wrong, where the record is, what to change, how to measure it,
and what "done" means. **Do them in the order given**; items 1 and 2 change the
numbers that the later items are measured against.

### D331 · Values are the same on every platform; resource limits are not

**The rule.** A Geng program's *values* are the same on every backend:
arithmetic (A1–A8, A10), the digits and layout of a printed float (R5), the
Unicode tables (U2), string ordering (D164), the order `compare` answers, and
`inspect`'s rendering (R6). Where a host disagrees with Geng — a libm's last
bit, an engine's Unicode version, a `float_to_list` layout — Geng carries its
own implementation and pays for it. This is what `DESIGN.md` §8's differential
harness rests on, and it is not reopened for floats.

**What the rule does not cover.** *Resource limits* are the platform's:
recursion depth, memory, time, and the order in which `concurrent`'s children
run. The corpus holds every backend to a **floor** for each — a depth every
backend must reach, an order every backend must not depend on — and above the
floor a backend may fail where another succeeds, and that is not a divergence.
X8's open question is answered by this: there is no fixed depth limit and no
non-recursive runtime for every message; there is a floor, and item 2 below
sets the first one. `Bytes.Decode.guard`'s and `geng/protobuf`'s "stack
exhausted" answers stay what they are: a backend that has no stack to exhaust
simply never answers them.

**Why floats stay uniform, in one paragraph.** The 35× on `String.fromFloat`
was never the price of uniformity. JavaScript, Erlang and Geng's Ryu agree on
the shortest digits of every one of 3,401,741 doubles (§Y15); they disagree only
on layout, and D328 keeps the layout in Geng at 385 ns instead of 2,713. What
uniformity actually costs is A9's transcendentals, estimated and unmeasured,
and U2's tables at 10–20× on functions no measured program is dominated by.
What giving it up would cost is the harness's ability to catch a float bug
without a tolerance, and every `Dict` keyed by a float, every simulation, every
protobuf-encoded float and every cached Core that assumes a value means one
thing. The one place the rule is expensive at M2 is `Float32` on the BEAM,
which has no single-precision type and rounds every operation through a 32-bit
binary (B4). That cost is accepted.

### D332 · The pre-M2 list

Seven items. Each is small enough to land as one checkpoint, with its
documents, in the order below. **Nothing else in this document is done before
M2**; the "left alone" list after the seven says why.

**Item 1 · `Ord` and `Eq` at the primitive types go over their primitives.**
*Done 2026-09-17 as D333 (`m1b-classes.md` §G51). Step one was built, but
written out as an `if` over the primitive rather than as `compareOver ltInt`,
which measured slower than the kernel call on every sort row (§G51.1). Step two
was not needed (§G51.3).*
- *What is wrong.* `a < b` at `Int` compiles to `Basics.lt`'s specialization,
  which calls `Ord Int`'s `compare`, which is `A2(_Utils_compare, a, b)`: a
  curried call through an `F2` wrapper, a `typeof` dispatch in `_Utils_cmp`,
  an `Order` constructor built, then tested. Compiling `bench/ord-cost`'s
  `LessThan` with `--optimize` shows exactly this (`$core$$Basics$$i$Ord$Int$compare$`
  is `return A2(_Utils_compare, a, b)`). Writing `Json.Value`'s comparisons
  over `i32_lt` directly took a parse from 1,058 to 700 ms (`m1b-json.md`
  §O12.6). Every `Int` comparison in `core` and in every program pays this,
  on every backend, because it is `core`'s Geng (X9).
- *Where.* `open-items.md` "Every `Int` comparison is a kernel call";
  `m1b-json.md` §O12.6; `m1b-classes.md` §G47.5 (`bench/ord-cost`);
  `m1b-extern.md` §H18.1 for the kernel names.
- *What to change, step one (no compiler change).* In
  `vendor/gren-lang/core/src/Basics.geng`, `instance Ord Int` becomes
  `compareOver ltInt a b` with `@prim("i32_lt") ltInt`, the shape `Ord Int64`,
  `Ord UInt32` and `Ord UInt64` already have. `Ord Float`'s final branch and
  `Ord Bool` the same way over `f64_lt` and a Geng `if`; `Ord Char` in
  `Char.geng` over `i32_lt` (a `Char` is a code point, C8). `Eq Int`, `Eq Bool`
  and `Eq Float`'s first test go over `i32_eq` / `f64_eq`; `Eq Char` over
  `i32_eq`. `Core.Prim` has `ILt`, `IEq`, `FLt`, `FEq` at every width
  (`compiler/src/Core/Prim.hs`), and `Bytes/Decode.geng`, `Array.geng` and
  `Json/Value.geng` already declare `i32_lt` privately. **`Ord Float`'s NaN
  branches stay** (A2). `Json.Value`'s four private helpers are deleted once
  `<` is as fast as they are.
- *What to change, step two (a design decision, take it only if step one
  leaves a measured gap).* Comparison methods on `Ord` (`lt`, `le`, `gt`,
  `ge`) so a specialized `<` at `Int` is the primitive with no `Order` built.
  `classes.md` has **no default methods** (`m1b-classes.md` "No default
  methods"), so this means either every instance writes four more methods, or
  default methods are added to the class system, or a pass rewrites
  `lt`-at-a-primitive-type. That is a numbered decision in `classes.md`, not a
  tuning; write the measurement from step one into it.
- *How to measure.* `bench/ord-cost` (the `LessThan`, `SortInts`, `DictInts`
  rows, read as a difference per §G47.5) before and after, on a quiet machine,
  base and candidate interleaved. `bench/json`'s numbers and text parse rows.
  `bench/unicode-tables`' `words` row, since its profile was `Ord Int` (§1.5).
- *Done when.* The `<` loop row of §G47.5 moves toward stock or below it, the
  JSON parse rows move toward §O12.6's 700 ms, `_Utils_compare` and
  `_Utils_identical` are no longer reachable from `core` (X3 loses two names;
  `Utils.js` shrinks), every gate passes, and §1.3, §1.5, §1.6 and X3 of this
  document carry the new numbers. `core-golden` will move; say so.

**Item 2 · A derived `==` on a constructor holding a record runs in constant
stack.**
*Done 2026-09-17 as D334 (`m1b-classes.md` §G52). The diagnosis below was
wrong — there is no record witness on the path, the fields were inline and
merely in the wrong order — so the fix is only the reordering, for `eq`.
Derived `Ord` cannot be reordered without changing its answer, so its floor
holds when the recursive component is the one §2.2 compares last.*
- *What is wrong.* `type Chain = End | Link { rest : Chain, value : Int }`
  compared with `==` throws `RangeError` at depth 10,000 on the fork; stock
  0.6.6 answers equal at 100,000 (§3). It is the fork's regression.
- *Why D241's fix did not reach it.* The recursion is **mutual**: the
  constructor's derived instance calls the anonymous record's structural
  instance, which calls the constructor's. The tail-call pass loops
  self-recursion only. `Link Chain`, where the child is a direct field,
  compares equal at 100,000 because that call is self-recursion in tail
  position.
- *Where.* `open-items.md` "A derived `==` on deeply nested data overflows the
  stack"; `m1b-classes.md` §G38.4 (record witnesses rebuilt at every use);
  D241 in `m1b-arr-prim.md`.
- *What to change.* The derived `Eq` for a constructor whose field is an
  anonymous record compares that record's fields **inline** — no call to a
  record witness — with the fields ordered so that the one whose type is the
  type being derived is compared **last**, as the right operand of a nested
  `if`, so it is in tail position and the pass makes it a loop. Derived `Ord`
  gets the same treatment. Inlining the record also stops rebuilding the record
  witness at each use, which is §1.3's other `Eq` item; measure that too.
  Mutual recursion between two *named* types (`type A = A B`, `type B = B A`)
  is not fixed by this and is the case the floor below is for.
- *How to measure.* A corpus case, `accept/eq-deep-chain`, building the
  `Chain` above at 100,000 and comparing it, plus the same shape for derived
  `Ord`, run on every target. `bench/equality` for the witness change.
- *Done when.* The case passes at 100,000 on `geng-hs`, and `core.md` C12 or
  `classes.md` §2 records **the floor**: every backend compares a derived
  structure at least 100,000 deep when the recursion is through a
  constructor's own record, and D331 says what happens above it. The
  `open-items.md` entry for protobuf depth is amended to cite D331 instead of
  asking for a runtime that does not recurse.

**Item 3 · `Debug.todo` crashes.**
*Done 2026-09-17 as D335 (`m1a-lowering.md` §L4). The message is carried as an
expression, which amends C5: `Todo Text` could not hold a computed message, and
the choice was to amend Core rather than refuse or drop one.*
- *What is wrong.* `v : String ; v = Debug.todo "boom"` compiles and runs,
  printing the source of a JavaScript function. Stock crashes with
  ``TODO in module `Main` on line 19``. The fork's `todo` is a point-free alias
  of a two-argument kernel closure, and the lowering passes the message as the
  first argument (`m1b-extern.md` §H18.4).
- *What to change.* Lower `Debug.todo` to `ECrash Todo`, which C5 and
  `m1a-lowering.md` §L4 already name as the one open case. The message, module
  and region come from the call site. Then delete `_Debug_todo` and what only
  it reached (`_Debug_crash`, `_Debug_todoCase`, `_Debug_regionToString`; 108
  lines).
- *How to measure.* A corpus case `accept/debug-todo` in the shape of
  `accept/main-crash-exit-status`: `case.json` pins `"exit": 1` and
  `"stderr-first-line"` to the stock message's first line, and `expected.txt`
  holds what was printed before the crash.
- *Done when.* The case passes, `Debug.js` has lost the four names, and §3 and
  X3 here say so.

**Item 4 · The wire schema version is bumped.**
*Done 2026-09-17 as D336 (`m1a-wire.md` §B24). Nothing renumbered; the
reserved tags are listed in one place there.*
- *What is wrong.* The schema is still version 5 after `Module.externs` (15)
  and `MAIN_KIND_TASK` (3) were added and five tags reserved (X12). It is safe
  only because every reader is in one binary.
- *What to change.* Bump the schema version to 6 in the `.proto`, the Haskell
  codec, `harness/wire.py`'s second codec, and `geng/core-wire`. Reject a
  version-5 file with a message that names the version. `m1a-wire.md` gets the
  amendment and the reserved-tag list in one place.
- *Done when.* `wire.py`, `cache.py` and `core-golden.py` pass, the goldens
  are regenerated with the version explained in the commit, and X12 here is
  closed.

**Item 5 · Two corpus cases the documents promise are written.**
*Done 2026-09-17 as D337 (`m1b-int.md` §I21). `prim-coverage` reaches 154 of
162 live primitives, held there by a new `GENG_DUMP_PRIMS` check; the other
eight cannot be reached from outside `core`, which is registered. The row case
is rejected, so the stop-and-ask branch below was not needed.*
- `accept/prim-coverage`: one call of every one of the 162 live primitives,
  with an expected output, so a backend that has not implemented a group fails
  here first (X16). Generate the list from `Core.Prim`, not by hand, and check
  the count in the case against the table so a new primitive fails the case
  until it is added.
- `reject/row-polymorphic-recursion`: R3 says "if the typechecker does not
  reject it, monomorphization diverges", and nobody has checked (N9). Write the
  program; **if it is accepted, do not fix the typechecker in this item** —
  record the finding in `open-items.md` under M3 and stop, because the answer
  changes M3's plan and is Gilbert's to weigh.
- *Done when.* Both cases are in the corpus and `run.py` runs them; X16 and N9
  here say so.

**Item 6 · The documents say what the tree does.**
*Done 2026-09-18: D338 amends D73, D339 amends P1 and C13, and §6's table
says how each row was closed.*
- *Two decisions, both amendments rather than code:*
  - D73 is amended to: an `@externPure` in `core` **must carry a Geng body**
    that every backend compiles; `core` has two (`Json.Value.parseWith`,
    `Bytes.Decode.guard`) and that is the rule they keep. `jvm.md` §V5.1 and
    `open-items.md`'s JVM constraint cite the amendment.
  - P1 and `core.md` C13 are amended to the host effects `core` has (`Time`'s
    now, here, every, cancel and zone name; `Process.sleep`; `Random`'s
    entropy; `Bytes.hostEndianness`; `Console`). `Time.monotonic` is
    **registered as work**, not built here: one `@extern` on JS
    (`process.hrtime.bigint`) and an `erlang` row at M2, when a program needs
    it.
- *The stale rows of §6*, every one, in a single commit: the
  `Scheduler.js`/`Array.js:207` pointers, §X13's counts, the eight-kernel-files
  count, "about 150 primitives", the four named risks, "the three package
  ports", K10 step 3, `docs/upstream/README.md`'s counts, and `CLAUDE.md`'s
  "about 7.5 minutes" (nine gates took 989 s, and `suites.py` adds 55).
- *Done when.* §6's table has no row whose "tree has" column is still true.

**Item 7 · D328 is built.**
*Done 2026-09-18 (`m1b-ryu.md` §Y16.8). The signature is one normalized string,
measured against a record and two primitives, and the "primitive" is an
`@externPure` with Ryu as its body (D340), which is how the portable path is
said without a backend naming a Geng function. 319 ns a float; no table in a
program printing only a `Float`; `inspect-floats` unchanged.*
- *What.* The shortest-digits primitive, cut at digits-and-exponent, with
  `String.Ryu.decimal` as the portable implementation and `String.place`
  untouched. `m1b-ryu.md` §Y16.6 is the decision and §Y16.7 is the step list;
  its first step is settling the primitive's signature, which the BEAM has to
  answer, so this lands before M2's survey and not beside it.
- *Done when.* §Y16.7's steps are done, `bench/ryu/cost.js` shows about 385 ns
  a float on node 22, `corpus/accept/inspect-floats` is unchanged, a program
  printing only a `Float` links no Ryu table (`bench/ryu/size.sh`), and §1.1
  and §2 here carry the numbers.

**After the seven,** re-measure §1 rows 5 and 6 (they were mostly `Ord Int`),
and profile the float-free JSON encode once, since it has never been profiled
and both item 1 and item 7 feed it. Record the numbers here; take no action
from them without a decision. *Done 2026-09-18; the next
section is the record.*

### After the seven, measured

2026-09-18, the tree at `ee04314` (`core` at `51235d7`), node 22.23, a quiet
machine (load 0.3). Nothing was changed in `core` on the strength of these
numbers; the one finding that asks for work is registered, not done.

**§1 row 5, the Unicode functions.** `bench/unicode-tables`, built with the
default passes and with `--optimize`, each program run seven times interleaved
with a bare `node -e 0` (21.3 ms at best), the best run less that startup,
divided by the rounds. The host half is `bench/js_unicode.js` as it stands, one
warm run timed in process.

| call | §T17.2 (specialized) | now, default passes | now, `--optimize` | host | ratio |
|---|---|---|---|---|---|
| `trim` of a short padded line | 0.33 µs | 0.17 µs | **0.15 µs** | 0.032 µs | 4.8× |
| `words` of a 1 KB paragraph | 85 µs | 53 µs | **50 µs** | 3.4 µs | 15× |
| `toUpper` of a short word | 0.55 µs | 0.32 µs | **0.29 µs** | 0.042 µs | 6.9× |
| `graphemeLength` of the paragraph | — | 43 µs | **40 µs** | 265 µs | 0.15× |
| `graphemes` of a short clustered string | — | 0.92 µs | **0.82 µs** | 3.5 µs | 0.23× |
| `graphemes` of the paragraph | — | — | 50 µs | — | — |

Row 5 was "10–20×" and is 5–15×. Every program printed the host's check value.
Most of the move is D333 (§G51.2 had the whole runs at 0.75–0.79×); the rest is
between sessions and between the no-`--optimize` build §T17.2 measured and this
one. What is left in `words` is no longer the table or `Ord Int`: a profile of
the `--optimize` build puts 31% in `_Record_update`, 20% in `words`' `step`
closure and 17% in `A2`, against 1% in `Unicode.Lookup`. That is `foldl`
calling a curried `step` that rebuilds `{ done, current }` once per character
(`String.words`, `core/src/String.geng`), which is a shape of `String`'s code
and not the price of U2. It is recorded, not acted on; D161 stands.

**§1 row 6, JSON parse.** `bench/json/built/run.sh`, medians of five, ms for 20
rounds; the kernel column is `bench/json/opt`, `Json.js` at `997af27`.

| input | row | `Json.js` | fast path | § O21 had | Geng parser only | `JSON.parse` |
|---|---|---|---|---|---|---|
| records 2.1 MB | parse | 142 | 378 (2.66×) | 397 | 684 (4.6×) | 148 |
| | decode | 289 | 584 (2.02×) | 616 | 836 | — |
| numbers 3.3 MB | parse | 172 | 319 (1.85×) | 340 | 661 (3.8×) | 175 |
| | decode | 404 | 415 (1.03×) | — | 740 | — |
| text 0.73 MB | parse | 18 | 36 (2.0×) | 40 | 107 (5.6×) | 19 |
| | decode | 28 | 49 (1.75×) | — | 123 | — |

Row 6 stands at 1.9–2.7×, and the Geng parser at 3.8–5.6× `JSON.parse`. That
is what §G51.2 predicted, since `Json.Value` was already written over `i32_lt`
before D333; the 5–10% against §O21 is between sessions. D222 stands.

**The encode, and a hole in D340.** The same run:

| row | `Json.js` | built | ratio | before D333 | after D333 |
|---|---|---|---|---|---|
| `String.fromFloat` of the 200,000 numbers | 12,649 | **1,899** | 0.15× | 11,508 | 9,521 |
| encode numbers | 290 | **9,034** | 31× | 11,511 (§BY10) | 8,953 |
| encode records | 164 | **2,076** | 12.7× | 2,866 (§BY10) | 2,091 |
| encode text, no floats | 60 | **185** | 3.1× | 184 (§BY10) | — |

`String.fromFloat` fell to a fifth, and **the encoder did not move with it**:
`Json.Value.number`, which is what `Json.Encode.float` writes through, calls
`String.Ryu.decimal` itself and lays out `JSON.stringify`'s form from Ryu's
mantissa and exponent, so it never reaches `String.shortestDigits`. D340 routed
`String.fromFloat` and nothing else; outside `String`, whose
`shortestDigits` body is Ryu, `Json.Value.number` is the only caller of
`Ryu.decimal`. Row 1 of §1 and §1.1's "who pays" said the encoder
was covered; they now say it is not. A program that encodes a float still links
the Ryu tables. `open-items.md` registers it. *Decided and built the same day
as D341 (`m1b-ryu.md` §Y16.9): `Json.Value` declares the same extern row
privately, and encode numbers is 2,092 ms, records 1,143.*

**The float-free encode, profiled for the first time.** The text input has no
floats and is 3.1× `Json.js`. The benchmark row is `String.count (E.encode 0
v)`, and two rows added to `bench/json/built/src/Bench.geng` split it (20
rounds, three runs):

| row | ms |
|---|---|
| `encode text`: encode, then count | 175–192 |
| `encode text unflattened`: encode, then `String.isEmpty` | 71–77 |
| `count text`: count the input, a flat string | 18–19 |
| `Json.js`'s `encode text`, the same count included | 60 |

- **Half the gap is the rope.** `encodeLoop` appends one piece at a time, so
  its answer is a V8 cons string of every piece, and whatever reads it first
  flattens it: here `String.count`, in a program the write to a stream.
  Encode-then-count less encode-alone less the count is about **88 ms**, the
  flattening; `JSON.stringify` hands back a flat string and pays none.
- **The encoder alone is 1.8×.** `Json.js` less the same count is about 42 ms;
  the unflattened encode is 71–77.
- **Inside the encoder**, a profile of the unflattened row with V8's inlining
  left on puts 71% of the time in `encodeLoop`, into which `escapeRun`'s
  per-codepoint scan (`codeAt`, `primNext`, the three comparisons) is inlined,
  18% in `encode`, and 9% in the `Array.foldr` that queues an array's items as
  `Work`. The collector is not attributed to a row and was 0.9 s of a 3.3 s
  run whose setup builds all three inputs.
- **What this does not say.** The profile with inlining off is four times
  slower and puts half its time in `Eq Int`, `Ord Int` and `Basics.lt`'s
  specialization; those are what inlining removes, not what the optimized
  encoder pays, so it is not the profile to read.

Two directions follow, neither taken: collect the pieces and join them once, so
the answer is flat when it leaves; and scan a string's clean run with a
primitive rather than a codepoint at a time. Both are `Json.Value`'s own code.
The decision is whether either is worth it before a program is seen to pay.

### Left alone, and why

| what | why it waits |
|---|---|
| §1 row 5, Unicode functions | accepted (U2, D161); re-measured after the seven at 5–15×, and what is left of `words` is `String`'s fold, not the table |
| §1 row 6, JSON parse | accepted (D222); re-measured after the seven, unmoved. The encode's float printing missed D340 and is D341 |
| §1 row 7, float `Bytes` | D232's condition, a profile of M2's backend, still stands; the fix if it comes is width primitives for the two float widths only |
| §1 rows 8, 9 | accepted (D208, D236–D243); no row asks for an intrinsic |
| §1 row 10, `Task.map2` | collector-shaped; no program in the tree has the shape |
| `Array.partition` | not measured; measure before anything |
| §2 build time, the backend at `-O0` | try an optimized build of the gates binary once; a one-line experiment, not a decision |
| §3 REPL prints a `Char` as a number; X13 against D69 | ~~the REPL's fate is decided with M4's Geng front end, not here~~ *decided sooner: D410 deleted `geng repl`, its gate and its walker on 2026-09-21, so the row and X13 are closed* |
| X3's other names (`i32_clz`, `Basics.not` and friends as values, `Math.js`) | `Math.js` waits on A9; the rest are small and go when a backend needs them. *Brought forward by the gap review as X21; `Basics.not` and friends went at D344* |
| A9, fdlibm | allowed beside M2 (registered); on the day a second backend exists, the transcendental cases go into `divergence.txt` rather than passing by accident |
| X10, the specializer in Geng; X7, an Erlang FFI shape; X17, `runThunk`; X18 | ~~M2's own work, and M2's survey decides their order~~ *X7 is answered (D367, D387, D401: a promised shape, checked); X18's `runtime`/`target` axis is D405; X10 waits for M4 and X17 for a `runThunk` that is not JavaScript* |
| N1–N10, W1–W4, J1–J2 | M3, M5 and M6's |

---

## 8 · The gap review, 2026-09-18

Gilbert asked, with §7's seven items built and D341 landed, whether M1 had
left anything that M2 would meet by surprise. This section is the answer,
checked against the tree at `0580aec` with all ten gates green (1,131 s) and
with an audit of the fork for knowledge a second backend needs that Core does
not carry. §4 and §5 already hold most of it; these are the items they do not.
The work is registered in `open-items.md`, "Pre-M2 gap review".

**X19 · Post-pass Core has never crossed the wire, and nothing pins it.**
C11's M2 plan is that the three passes become a Geng program that consumes
and produces serialized Core, shared by the JS and BEAM backends, and C11 says
the byte-identical-Core gate covers the port. It does not. The passes run
*after* the wire roundtrip — `builder/src/Generate.hs` builds with
`Pass.run <$> programCore`, and `throughWire` sits inside `programCore` — so
`geng-hs-wire`, `harness/wire.py`, `harness/cache.py` and `harness/core-golden.py`
all see pre-pass Core only. `wire.py`'s own census says so: `join` and `jump`
are listed under `NOT_IN_A_PRE_PASS_DUMP`, and `ty_lam` and `ty_app` have no
producer at all. The C spike consumes post-pass Core, but in-process. So the
nodes the Geng pass program must emit — join points, jumps, decision-tree
cases, specialized copies — have never been encoded by any gate, and the port
would be held to the corpus's observable output alone. The fix is small: a
roundtrip switch after `Pass.run`, so the wire target covers post-pass Core,
and a post-pass golden beside the pre-pass one. *Built as D343 (`m1a-wire.md`
§B25): `GENG_WIRE=1` round-trips after the passes as well, `GENG_DUMP_PASSED`
writes them, `wire.py` checks and counts them, and `core-golden.py` pins them
under `passed/`.*

**X20 · The driver has no backend seam.** Target selection is validation, not
dispatch: `Generate.dev` and `prod` check the target and then call
`CoreJS.generate` unconditionally, their result type is
`CoreJS.GeneratedResult`, the extern language is the literal `Core.ExternJs`
at three call sites (`Generate.hs:237`, `:320`, `:436`), and
`terminal/Make.hs` hardcodes the output wrappers. The pipeline these have to
open onto is decided: D1 (`DESIGN.md` §5) has M2's BEAM backend written in
Geng and consuming serialized Core, and C11 has the passes as a Geng program
between the wire and both backends, the Haskell JS backend included. So the
driver refactor is a seam at the wire — Haskell frontend, wire, pass program,
wire, backend — and the harness needs a two-stage build to run it; X19 is its
first piece. *Surveyed 2026-09-19 in `m2-seam.md`.*

*Corrected 2026-09-18.* This entry first said the BEAM backend's language was
undecided and put the choice to Gilbert. It was decided in D1, repeated where
M1b took on `geng generate protobuf` because the backend is a Geng program, and built
on by `packages/core-wire` and D336. Gilbert confirmed D1 stands.

**X21 · Twenty-three kernel names are live in `core`, not X3's four.** A
kernel reference has no Core node: it is an `EGlobal` in a pseudo-package
named `kernel` (`Core/Lower/Expression.hs:440`), the linker classifies it as
`MissingKernel`, and the JS backend resolves it by string mangling. A BEAM
backend receives those link items with nothing to resolve them against. What
`core`'s Geng still reaches:

| file | live names |
|---|---|
| `Math.js` | `pi`, `e`, `maxSafeInteger`, `minSafeInteger`, `maxFloat`, `sqrt`, `log`, `log10`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2` (four more are dead: `round`, `floor`, `ceiling`, `truncate`) — *file deleted by A9's port* |
| `Basics.js` | `pow`, `toFloat`, `not`, `and`, `or`, `xor` — *file deleted: the booleans and `toFloat` at D344, `pow` by A9* |
| `Bitwise.js` | `countLeadingZeros` — *file deleted at D345, which appended `i32_clz`* |
| `Debug.js` | `log`; the file also imports `Dict` and `Set`, which are JS-only link edges — *the walker went with the REPL (D410) and the file is 37 lines; `log` is the one kernel name left* |

Most can leave now without waiting for fdlibm: the five constants are Geng
literals, `sqrt` is `f64_sqrt`, `toFloat` is `i32_to_f64`, the four booleans are
Geng over `when`, and `countLeadingZeros` is one new primitive. What remains
after that is A9's set, `pow`, `log`, `log10` and `Debug.log`, which is the
honest size of what a backend owes the kernel.

*Built as D344 (`m1b-extern.md` §H18.6), and `countLeadingZeros` as D345
(§H18.7), which appended `i32_clz` and deleted `Bitwise.js`. Taking the booleans out
found something this entry did not say: **the short circuit of `&&` and `||`
was not in Core.** `a && b` lowered to a call to `Basics.and`, and only the
JavaScript backend's `basicsCall`, which printed that call as JavaScript's `&&`,
kept `b` from being evaluated. A BEAM backend written from Core would have
evaluated both, and no corpus case would have noticed. D344 lowers the two
operators to a `when` on the left operand, and `accept/bool-short-circuit`
holds it on every target, stock Gren included.*

**X22 · The corpus pins JavaScript in places a second backend meets on day
one.**
- `accept/prim-coverage`, the case built to catch a missing primitive group,
  has rows for `^`, `countLeadingZeros` and the `Math` functions that reach
  kernel names. On the BEAM the whole case goes to a divergence record, and
  then it catches nothing. The kernel rows go into a case of their own.
- `accept/main-crash-exit-status` crashes by unbounded non-tail recursion and
  pins V8's `RangeError: Maximum call stack size exceeded` as the first line
  of stderr. D331 says the BEAM has no stack to exhaust, so that program grows
  the heap until the VM dies. The only other portable crash is `Debug.todo`;
  the case is rebased on it.
- `accept/ffi-arity-mismatch` pins `src/Ext/Arity.js` in its stderr line, and
  `stderr-first-line` has no per-target form while `exit` has one.
- Seven cases import `node`, `crypto` or `stream` with no `requires` marker
  (`core-crypto`, `core-stream`, `node-filepath`, `node-process`,
  `node-childprocess`, `node-filesystem`, `node-httpclient`). A BEAM target
  fails them at D320's gate rather than skipping them. The feature vocabulary
  needs a platform entry.

*Built as D347, 2026-09-18, and two of the four differently from the above.*
- *`prim-coverage`'s `Float ^` and transcendental rows are
  `accept/float-transcendentals`, whose inputs are ones every libm agrees on.
  `prim-coverage` calls primitives and Geng only; its "Float math" row is
  `abs` and `sqrt`. It still links `Basics.pow` without calling it, as 16
  cases do: `pow` is `Num`'s method, so `Num Float`'s instance record names
  `powFloat`. A backend owes `pow` to any program doing `Float` arithmetic
  until A9 makes it Geng.*
- *`main-crash-exit-status` is **not** rebased on `Debug.todo`. Rebased, it
  would be `accept/debug-todo` over again: the same write and the same crash
  inside `Task.map`, ending with status 1. What it pins that nothing else does
  is a host exception ending `main` with status 1, and D331 makes a stack limit
  the platform's. So it requires `node`, and `debug-todo` takes the portable
  claim (P8, P9).*
- *`ffi-arity-mismatch` needs no per-target `stderr-first-line`. Its subject is
  a JavaScript implementation's arity, checked when `src/Ext/Arity.js` loads,
  and a backend with another extern language cannot run it at all; the same case
  for Erlang would be a case with an `.erl` file. The fault was the vocabulary:
  `extern` said "compiled for JavaScript" and was all eleven accept cases
  shipping `src/Ext/*.js` asked for. They, and five rejects about the `js`
  row's own rules, require `extern-js` now, and `extern` is the attribute every
  backend has.*
- *The platform entries are `node`, `stream` and `crypto`, one per package whose
  externs are JavaScript only, declared by both JavaScript targets. Fifteen
  cases require one, not seven: seven had no `requires` at all, and eight more
  had other features and no platform.*

*A BEAM target declaring none of the four skips 30 cases and reports them as
skips, where it would have failed them.*

*Gates: 10 of 10 in 1,276 s. `run.py` 1,026 case-runs, 884 pass, 37 known
divergences, 105 skips: the new case's six runs, stock skipping it for
`inspect`; no other result moved, since every target here declares the new
features. `core-golden` adds the case and moves `prim-coverage` and
`debug-todo`, whose pinned line is now 37.*

**X23 · D263 is node's event loop.** A stalled `main` exits 1 because node
fires `beforeExit`, and `accept/main-stalled-exit-status` pins it. `ffi.md` F4
defines the rule for the `os` runtime as a one-process scheduler whose queue
is empty. On the BEAM a process parked in a `receive` with nothing left to
send is a hang, and detecting it means the runtime counts what can still
emit: timers, externs holding a cancel, foreign processes. It is not among the
M2 survey's six questions and belongs beside the exit-signals one. *Answered by the survey (`m2-beam.md` §BM8): it cannot be counted, since
nothing tracks who holds a `Source` or an answer function and OTP 27 lists no
timers, so the leaning is a divergence record with that reason.*

**X24 · The BEAM prototype's premises have drifted.** `DESIGN.md` §4.2 says
most of `gren-beam/prototype.md` survives. Its calling convention, naming,
`-spec` emission, ordinary-`.erl` kernel and verification plan do. Its §3.2
through §3.5 do not: `Int` as an arbitrary-precision integer (D2), `*Units`
emulated over UTF-8 (D8 removed the family), an accepted string-order
divergence (D164 made order uniform), `Err` renamed to `{error, _}` (D254 says
a primitive never answers a Geng constructor, and D192 found the term-shape
promise is the survey's B7 question), and an operator table built on kernel
calls (now Geng over `@prim`). The survey strikes those sections first rather
than inheriting them. The document lives outside this tree, in
`~/prj/gren-beam`.

*Measured section by section, 2026-09-18, against `gren-beam` at 58888e8, and
X24 understated it.* The paragraph above strikes §3.2–§3.5, gives no reason for
§3.3, and says nothing about the sections that choose the pipeline. The
prototype's first decision is Q0.1, "Fork the Haskell backend", and Q0.2,
"`AST.Optimized`, plus interfaces", and its option (c), a serialized IR read
by a code generator written in the language, is what D1 and C11 chose and what
`m1a-wire.md` built. That was not a detail of §3. Everything read off `Opt.*`,
`I.Interface` or `FnArgLookup` is built on the pipeline the project did not
take. The survey reads the document with this table beside it:

| section | verdict | why |
|---|---|---|
| §0 Q0.1, Q0.2 | **struck** | D1, C11: the backend is Geng reading serialized Core, which carries types, so "inside the Haskell backend we have both for free" argues for the road not taken. Its "second deliverable", `irRequirements.md`, is `m1a-wire.md` and `core.md` |
| §0 Q0.3, §1 | **struck** | a Gren fork's distribution question. Geng is its own language and repository |
| §3.1 names | stands | as X24 says |
| §3.2 representation | **struck as a table** | `Int` (D2), `Result` renamed (D254, D192), `Debug.toString` (R5). Its rows for `Char`, `String`, `Bytes`, records as maps and constructors as tagged tuples agree with `representation.md` R2 and C8, which are the record |
| §3.3 `Array` → tuples | **stands** | C7 and `ffi.md` F2 say a tuple, and X24 gave no reason to strike it. Its one cost, `Debug.toString` confusing an array with a constructor, is gone: `inspect` is an instance per type (R5), so nothing inspects a term's shape |
| §3.4 `*Units` and string order | **struck** | D8 removed the family, and D164 makes order uniform |
| §3.5 operator table | **struck** | C13's primitives and `core`'s Geng over them. Division by zero, `modBy`, `toFloat`, `==` and ordering are A3, A11, A10, A2 and D333 now, and are not a backend's decisions |
| §3.6 calling convention | stands | the `f/N` and `f/0` pair, with call sites decided from Core's arities rather than `FnArgLookup` |
| §3.7 top-level tiers | stands in substance | Core's recursive bindings take `Opt.Cycle`'s place. Literal, memoized and diagnosed-cycle tiers are the backend's call |
| §3.8 crashes and spans | **half** | the crash payload and `-file` spans stand, since Core carries spans. `Debug.toString` being "honestly imperfect" is struck by R5 |
| §4 compiler changes | **struck** | a Haskell file list for the pipeline D1 did not take. The platform plumbing is X20's driver seam |
| §5.1 driver | **struck** | the linked set of Core modules (C11) replaces walking `Opt.GlobalGraph` |
| §5.2–§5.4 | stands | records as maps, constructors as tuples, a lambda as a chain of `fun/1` |
| §5.5 `case` | **struck, conclusion kept** | Core's `case` and C15's join points replace `Opt.Chain`, `FanOut` and `Jump`. The finding that a jump target is a closure bound before the decider is what C15's `join` asks for anyway |
| §5.6 renaming, §5.7 tail calls | stand | backend obligations on any input |
| §5.8 `-spec` | stands | the types come off the wire rather than `I.Interface` |
| §6.1 `.erl` kernel | **half** | ordinary Erlang modules stand. `-gren_deps` is struck by D254 and the rule that an emitted helper names no Geng value. What a backend owes is F7's three-module kernel plus `@extern(beam, …)` files, not `Gren.Kernel.*` |
| §6.2, §6.3 arity and adaptation | **struck, principle kept** | `@extern` (F1) declares the arity, `Core.Extern` checks it, and D194 passes a function as a plain n-ary `fun`. "The kernel author writes ordinary Erlang" is F1 |
| §6.4 unions at the boundary | **struck** | D192: no custom type crosses. The Geng side builds it with functions it passes in |
| §6.5 kernel scope | **struck** | D345 leaves `Basics.js`, `Debug.js` and `Math.js`, and everything else is Geng or an extern |
| §7 build and escript | stands in shape | an escript, content-hash builds and a warm `erlc`, now fed by the Geng backend |
| §8 verification | stands | its layer 3 is `harness/run.py`. Its list of known divergences (bignums, string order, `//` by zero) is empty now, each by D2, D164 or A3 |

**Smaller, found on the way.**
- The scheduler's contracts are specified (`m1b-bracket.md` §E2, D103–D110),
  but §E6's "implementation" is written against `_Scheduler_` and
  `__1_RELEASE` names that D246 deleted; the queue's drain-and-swap batching,
  the wait-token identity and `runMain`'s exit protocol exist only as the
  emitted JavaScript (X5). *§E18, D350, 2026-09-18.*
- `Core.Extern.arity` bakes the JavaScript calling convention — the arguments
  plus `succeed` and `fail` — into the classifier the frontend and backend
  share. *Moved to `Generate.CoreJS.Extern.implementationArity` 2026-09-18.
  Its one caller was the JavaScript wrapper. `ffi.md` F1 says the count is
  each language's own.*
- `Generate/CoreJS/Expression.hs` still writes `_Utils_ap` and `_Utils_cmp`
  rows (X6); `_Utils_ap` is undefined since D333 deleted the file. *Deleted
  2026-09-18 (X6).*
- Upstream drift on 2026-09-18: 7 unseen `node` commits, all `Sqlite` (removed
  under D284) and a `gren.json` bump; each wants a row in
  `scripts/upstream-seen.tsv`. `vendor/gren-lang/test` has an untracked
  `tests/gren_packages/`. *Both done 2026-09-18.*

**And one decision that came out of it: D342**, narrow integer types
(`arithmetic.md` A12). The kernel discussion reminded Gilbert that D2 gave
Geng 32- and 64-bit integers and nothing narrower, and the record had never
asked. `Int8`, `UInt8`, `Int16` and `UInt16` are Geng over `Int`'s primitives
plus four wraps, for binary protocols and the FFI, built before the BEAM
backend writes its primitive table.

## 9 · Numbers that cost more than the host, per platform

Opened 2026-09-21, at Gilbert's request, as a ledger: every number-related
operation where Geng is **considerably slower than the platform it runs on**,
kept per platform, so that the question at the end of this section can be
answered with the list in hand rather than from memory. It is a ledger and not
a decision. §1 compares against Gren; this compares against the host, and a
row belongs here when the host has the operation and Geng does not use it —
usually because A9, R5 or D331 require the same bits on every backend.

The rule for a row: a measured ratio against the host with its record, or
**unmeasured** said in that word. Two JavaScript rows were measured against
the old kernel instead, which is JavaScript calling the host, and say so. Rows are added as backends arrive; WasmGC (M5)
and the JVM (M6) have no rows yet.

### 9.1 · JavaScript (node 22)

| operation | cost against the host | the host | why | record |
|---|---|---|---|---|
| `Math.log` | 5.3–5.6× | `Math.log` | fdlibm in Geng (A9) | `m2-fdlibm.md` §FD10, §FD11 |
| `logBase 10` (`log10`) | 3.2× | `Math.log10` | the same | §FD11 |
| `atan`, `atan2` | 3.2×, 5.4× | `Math.atan`, `Math.atan2` | the same | §FD11 |
| `asin`, `acos` | 1.2×, 1.0× | `Math.asin`, `Math.acos` | the same; at parity | §FD11 |
| `sin`, `cos`, `tan` | 5.2×, 5.1×, 5.4× | `Math.sin` … | the same | §FD12 |
| `Float`'s `^` | 4.2× | `Math.pow` | the same | §FD13 |
| `String.fromFloat`, `inspect`, `Json.Encode.float` | 4.5× (319 ns against 73) | `Number::toString` | D340: `toExponential()` for the digits, R5's layout in Geng | §1.1, `m1b-ryu.md` §Y16.8 |
| `String.fromFloat32` | **unmeasured**; it is Ryu over `BigInt`, which was 35× for `Float` before D340 | none that agrees | the host search disagrees on 0.196% of singles | `m1b-ryu.md` §Y16.4 |
| `Int64`/`UInt64` arithmetic | 2.2× on timestamp-shaped code, 22–33× in tight loops | a float64, which is wrong past 2^53 | `BigInt` (D74, D329) | §1.2 |
| float `Bytes` reads and writes | 2.29× decoding `f64` | the old kernel's `DataView` | bytes assembled in Geng (D232) | §1.7 |
| `String.toInt` | about 3× | the old kernel's JavaScript parser, not a host API | Geng over the string primitives | §1 row 8, `m1b-str-prim.md` §Z10 |

What the JavaScript rows share: **the gap is small, and most of it is the
algorithm, not the compiler.** §FD3 found the compiled Geng `log` within 8% of
the same algorithm written by hand in JavaScript; V8's `Math.log` is fdlibm's
algorithm compiled from C++, so what is left is JavaScript against C++. The
64-bit rows are the exception, and are `BigInt`'s.

### 9.2 · BEAM (OTP 27)

| operation | cost against the host | the host | why | record |
|---|---|---|---|---|
| `Math.log` | 25.8–26.8× | `math:log` | fdlibm in Geng (A9); `math` also raises where Geng answers `nan` | §FD10, §FD11, §FD2 |
| `logBase 10` | 30.6× | `math:log10` | the same | §FD11 |
| `atan`, `atan2` | 21.0×, 36.9× | `math:atan`, `math:atan2` | the same | §FD11 |
| `asin`, `acos` | 18.0×, 16.7× | `math:asin`, `math:acos` | the same | §FD11 |
| `sin`, `cos`, `tan` | 29.8×, 28.9×, 31.1× | `math:sin` … | the same | §FD12 |
| `Float`'s `^` | **78.5×** | `math:pow` | the same; the longest of the ten | §FD13 |
| `Float` arithmetic generally | about 2× (A1's representation); more on float-dense code, which is where the rows above come from | native `float()` arithmetic | every operation is a remote call into `core@Basics` and another into `geng_prim`, with a guard and a `try` | `m2-beam.md` §BM19.6, §FD3 |
| `Int` arithmetic | about 1.5× on arithmetic-dominated code, 1.1× where 32-bit semantics are wanted | Erlang's bignum integers | the mask after each operation (D30) | D30, §5.1 B4 |
| `String.fromFloat` | **unmeasured** | `float_to_list(F, [short])` | the program compiles Ryu, since `String.shortestDigits` has no `erlang` row | `m2-beam.md` §BM19.3, `m1b-ryu.md` §Y15 |

What the BEAM rows share: **most of the gap is the backend, and it is not
fdlibm's.** §FD3's hand-written `log` in Erlang is 7.6× `math:log`; the
compiled Geng is 25–27×. The 3.3× between them is the emitted float arithmetic,
which every float-dense Geng program pays and not only `Math`. So on the BEAM
the first lever is the emitter — inlining the float operations `geng_prim`
guards, where the guard can be proved — and it would move every row above at
once; the second is the 7.6× that is left.

### 9.3 · What could be done about it — not decided

Gilbert's sketch, 2026-09-21, recorded as a question and not a plan:

1. **The pure-Geng implementation stays the definition.** It is what every
   backend runs by default and what the corpus holds the others to
   (`accept/float-fdlibm`, 449 rows; the 20,000-input sweep in
   `bench/fdlibm`). Nothing below changes an answer.
2. **An optional native library, for the platforms that can load one**,
   carrying the same routines compiled from fdlibm's C: a Node-API addon on
   node on a host (not in a browser), and a NIF (Erlang's *native implemented
   function*) on the BEAM. A user would opt in; a program would print the same
   bits with it and without it.

What the record already says about it, and what would have to be measured
first:

- **The bits are the easy half.** fdlibm is C, and `StrictMath` is that C; the
  sweep already compares against a C build (`bench/fdlibm/fdlibm-driver.c`).
  An accelerated build would need `-ffp-contract=off` and no `-ffast-math`, and
  it would be held to the same case and sweep as a target of its own.
- **On JavaScript it may not pay.** The gaps are 1.0–5.6×, a few tens of ns,
  and a call across Node-API is **unmeasured** here; if it costs what the gap
  does, the addon buys nothing for scalar calls. The 64-bit rows are the
  JavaScript rows with room in them, and those are `BigInt`'s, not a library's.
- **On the BEAM it very likely pays**, with 17–78× to recover and `math`'s
  own functions (BIFs written in C) at 12.7 ns for `log`. A NIF call's
  own cost is **unmeasured** here. The emitter lever in §9.2 comes first either
  way, since it is the only one that also speeds up user code.
- **It crosses D331 and A9 only if the bits differ**, and A9's rule is about
  substituting the host's libm, not about compiling fdlibm natively. It does
  meet X1 and X7: an extern with a C implementation is a shape the FFI does not
  have on either backend yet.
- **The future backends change the picture.** Native C (M3) compiles the Geng
  port to C and lands within 1 to 4 times glibc's libm with no library at all
  (§9.4, measured 2026-10-18);
  WasmGC (M5) and the JVM (M6) — whose `StrictMath` *is* fdlibm — are to be
  measured when they exist, and the browser, where no addon loads, is where a
  WebAssembly build of the same C would be the only native option.

When a backend is measured, its rows go into §9.1 or §9.2's successors, and the
question is taken up again with all of them (`open-items.md`, "Numbers that
cost more than the host").

### 9.4 · Native C (M3)

Measured 2026-10-18 (`m3-closeout.md` §CL18): `bench/sweep`'s `math-fns` and
`string-numbers` natively, net of the empty run and divided by the calls, and
the same loops over glibc and V8 in `bench/native-numbers`. Nanoseconds a
call, at 16,384,000 calls for `Math` and 4,096,000 for the strings. Each
Geng loop calls its function through a closure, which `sqrt`, the host's own
on every target, shows: about 2 ns of each native row is the loop's.

| operation | native | libm | native against libm | node (Geng) | V8 | why | record |
|---|---|---|---|---|---|---|---|
| `sqrt` (the control) | 2.9 | 0.85 | 3.4× | 5.6 | 1.95 | the host's on both; the loop's 2 ns | §CL18 |
| `Math.log` (`logBase e`) | 11.1 | 3.51 | 3.2× | 65.3 | 14.53 | fdlibm in Geng (A9) against glibc's table-driven `log` | §CL18 |
| `logBase 10` | 11.7 | 6.24 | 1.9× | 52.2 | 18.35 | the same | §CL18 |
| `sin`, `cos`, `tan` | 10.3, 10.1, 15.1 | 7.59, 7.29, 8.11 | 1.4×, 1.4×, 1.9× | 46.8, 44.5, 73.7 | 15.6, 15.5, 19.3 | the same | §CL18 |
| `asin`, `acos` | 8.7, 8.1 | 5.43, 5.38 | 1.6×, 1.5× | 44.1, 23.6 | 12.5, 12.2 | the same | §CL18 |
| `atan`, `atan2` | 6.3, 9.2 | 7.02, 9.93 | 0.9×, 0.9× | 40.7, 89.9 | 12.3, 15.7 | the same; at parity | §CL18 |
| `Float`'s `^` | 39.7 | 9.38 | **4.2×** | 236.8 | 42.2 | the same; fdlibm's `pow` against glibc's | §CL18 |
| `String.fromFloat` | 334 | 501–541 | 0.6× | 717 | 73 | Ryu compiled from Geng, against `snprintf`'s shortest of `%.15g`–`%.17g` | §CL18 |
| `String.fromInt` | 71 | 26–27 | 2.6× | 151 | — | the digits a character at a time, against `snprintf("%ld")` | §CL18 |
| `String.toInt` of `fromInt` | 64 | 32 | 2.0× | 175 | — | Geng over the string primitives, against `snprintf` and `strtol` | §CL18 |

What the native rows share: **native is 4 to 9 times node on every row, and
within 1 to 4 times of the C library**, with `atan` and `atan2` at parity
and `String.fromFloat` ahead of `snprintf`. §9.3's prediction, "near fdlibm's
own speed", holds as far as fdlibm goes: glibc's `log`, `pow` and `exp` are
not fdlibm but table-driven rewrites, which is what `log` at 3.2× and `^` at
4.2× are against. No row is a native-slower point (D758): V8's `Math` is
behind native on all of them and its `toString` ahead only on `fromFloat`,
where Geng's own Ryu on node is 717 ns.
