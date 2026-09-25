# The `bytes_` and `bt_` primitives, and `Bytes.js`'s deletion

Status: **survey §BY1–§BY8, written 2026-09-15; §BY6 decided the same day as
D229–D235 (§BY9); §BY7 is complete, steps 1–5 built (§BY10–§BY14).**

This is **`m1b-extern.md` §H8 step 7's third group**, after `str_`
(`m1b-str-prim.md`) and `Json` (`m1b-json.md`). D195 put `bytes_` and `bt_`
next, because `geng/protobuf` stands on them and M2's backend is a Geng program
reading Core through `geng/core-wire`. As with the groups before it, it starts as
a measured survey, and the measurements are a working prototype: `Bytes`,
`Bytes.Decode` and `Bytes.Encode` written as Geng over the primitives C13 names,
built into a worktree of `core`, and run against the corpus and against
`harness/wire-codec` beside the kernel.

It found three things the table does not say:

- **A decode cannot throw in Geng**, and the kernel's failures are all throws.
  Answering a failure as a value costs 3 to 8% of a Core decode, and a failing
  decode becomes **65 times faster**, because the kernel's read past the end is
  a `RangeError` with a stack trace (§BY2).
- **The float bits primitives allocate a buffer and two typed arrays on every
  call** on JavaScript. Over them, `float32` and `float64` decode 5.7 and 6.9
  times slower than the kernel. With one shared scratch buffer they are 1.3 and
  1.9 to 2.4 times (§BY3). That is a fix to `Generate.CoreJS.Prim`, and it is
  also what `Math.toBits` and `Float32.toBits` pay today.
- **A decoder nested too deep for the stack crashes the program**, where the
  kernel answers `Err` with `"the stack was exhausted"` (D187). The depth is the
  same, about 2,000 (§BY2.3).

Governing decisions: **C13 / D73** (a primitive exists for an operation on a
type whose representation the backend owns, and everything else in `core` is
Geng), **D143** (a primitive with no table entry is refused), **D144** (a
saturated call to a primitive binding is the primitive), **D179** and **D187**
(`Bytes.Decode.fail` and `failWith`, and `decodeWithReason`'s offsets and
reasons), **D184** (`unsignedInt32` answers a `UInt32`), **D202** (an extern
sees `Bytes` as a `Uint8Array`), **D211** (`fromString` and `toString` are
`str_to_utf8`, `str_from_utf8` and `str_utf8_valid`), **D221** (an internal
module of `core` that is not exposed), **D222** (an extern with a Geng body).

---

## BY1 · What is true today, measured

**`Bytes.js` is 234 lines and Gren calls 28 names from it**, all from the
three `Bytes` modules. No other kernel file calls a `_Bytes_` function.

| module | kernel names | what they are |
|---|---|---|
| `Bytes` | `empty`, `length`, `eq`, `toArray`, `flatten`, `getHostEndianness` | `byteLength`; a byte loop; a byte loop for `Inspect`; one `Uint8Array.set` per piece; a `Task` answering from a `Uint32Array` |
| `Bytes.Encode` | `encode`, `write_i8` … `write_f64` (8), `write_bytes`, and `length` again | `encode` allocates `getLength encoder` bytes, then `write` walks the tree calling `DataView.set*`, each returning the next offset |
| `Bytes.Decode` | `decode`, `decodeWithReason`, `read_i8` … `read_f64` (8), `read_bytes`, `decodeFailure` | a `Decoder` is `Bytes -> Int -> { offset, value }`; `read_*` are `DataView.get*`; a read past the end is `DataView`'s `RangeError`; `failWith` throws a `_Bytes_DecodeFailure`; `decode` and `decodeWithReason` catch both, and `decodeWithReason` tells a stack overflow apart by its message |

**`Bytes` is a `DataView` on JavaScript**, which five other places build or
read: `Platform.js`'s ports and flags, `Debug.js`'s `toString`, and `node`'s
three kernel files left for item 4 (`HttpClient`, `HttpServer`,
`WebSocketServer`). `Ext/Stream.js`, `Ext/Crypto.js` and every `node` extern
see a `Uint8Array`, through D202's wrapper. Nothing in this group changes the
representation, so none of them moves.

**In the compiler, `bytes_` has constructors and nothing else.** `Core.Prim`
has C13's eleven, `BLength` … `BtToBytes`. `Canonicalize.Prim` has no type for
any of them and `Generate.CoreJS.Prim` emits none. The C spike has no `Bytes`.

**The float bits primitives are built.** `f64_bits`, `f64_from_bits`,
`f32_bits` and `f32_from_bits` have types and JavaScript since the Ryu port, and
`Math.toBits` and `Float32.toBits` are them. On JavaScript each is
`new Float64Array(new BigUint64Array([x]).buffer)[0]`.

**What the corpus holds of `Bytes`.** Seven `bytes-*` cases and three
`protobuf-*` cases, with `geng/protobuf` between them and most of the widths.
No source in the corpus or in `packages/` calls `signedInt8` or `signedInt16`
in either direction, `Encode.unsignedInt16`, `Encode.float32`, `map5` or
`getHostEndianness`. `Decode.unsignedInt16`, `Decode.float64` and
`Encode.float64` are in one source each, and no case reads the same bytes
through every width in both byte orders.

## BY2 · A decoder cannot throw

Geng has no exceptions, and C13's `bytes_get_u8` has an in-range index as its
precondition. So a Geng decoder checks its bounds and answers its failure. The
prototype's `Decoder` is

```gren
type Decoder a =
    Decoder (Bytes -> Int -> Res a)

type Res a
    = Good { offset : Int, value : a }
    | Bad { offset : Int, reason : String }
```

and `map2` … `map5`, `andThen` and `loop` test each step's `Res`. `Res` is not
exposed, so the public API does not change, and `geng/protobuf` and
`geng/core-wire` build against it untouched.

### BY2.1 · It gives the kernel's answers

- **`harness/wire-codec`'s `check`**, which prints each file's plain decode,
  `canonical` verdict and Core-layer `read`, with every refusal's offset and
  rule, printed **the same 6,729 lines** for the prototype as for the kernel:
  every `.corepb` file `harness/wire.py` wrote for the corpus, and its 44
  malformed ones.
- **All 132 corpus cases pass on `geng-hs`** built against the prototype,
  `bytes-decode-reason`'s 21 rows of offsets and reasons among them.

The offsets agree because the prototype keeps D187's answer for running out of
input, the input's length. D187 chose that "so that a decode that succeeds pays
for no bounds check", and that reason is gone: every Geng read checks. §BY6.2
asks whether the answer stays.

### BY2.2 · What it costs

**On Core**, the thing M2 reads: `harness/wire-codec`'s `time` over the corpus's
176 distinct `.corepb` files, 1,627,504 bytes, five passes, medians of five runs,
node 22.23.2, `--optimize`. "Prototype" is the tuned one of §BY4, with §BY3's
scratch buffer.

| | kernel | prototype | |
|---|---|---|---|
| `decode` | 2,846 ms | 3,076 ms | +8% |
| `canonical` | 6,682 ms | 7,022 ms | +5% |
| `read`: header, `canonical`, the Core layer | 7,692 ms | 7,951 ms | +3% |

Before tuning, and with the float primitives as they are, the same was +14%,
+8% and +8%. A profile does not single anything out: the largest share of
self time, 38% of the kernel's and 43% of the prototype's, is in anonymous
functions, which is what a decoder built from lambdas is made of, and 26% is
the garbage collector in each. One function moved the other way:
`Bytes.Encode.write` was 1,627 ms of the kernel's profile and 612 of the
prototype's, since `canonical` encodes and a Geng `write` makes no kernel call
per field.

**A failing decode is 65 times faster.** `decodeWithReason (unsignedInt32 BE)`
of three bytes, 100,000 times: 4,428 ms on the kernel, 68 on the prototype. The
kernel's read past the end is `DataView`'s `RangeError`, and constructing one
captures a stack trace. A `failWith` is cheaper on the kernel, since
`_Bytes_DecodeFailure` is not an `Error`, but it still unwinds.

**The cost is two allocations a step.** Gren variants take one parameter, so
`Good { offset, value }` is a constructor holding a record, where the kernel's
step was the record alone. That is a representation question for the backend,
not this group: a one-record constructor could be one object.

### BY2.3 · The stack

`Bytes.Decode` is recursive in the kernel and in Geng, so both run out of stack
at about the same depth. A decoder that reads a byte and, on `1`, `andThen`s
into itself, cold, on node 22:

| nesting | kernel | prototype |
|---|---|---|
| 1,800 | `Ok 1800` | `Ok 1800` |
| 2,200 | `Err 0 "the stack was exhausted"` | **the program crashes**: `RangeError: Maximum call stack size exceeded` |
| 100,000 | `Err 0 "the stack was exhausted"` | crashes |

The kernel catches the `RangeError` and tells it from running out of input by
V8's wording (D187, `m1b-protobuf.md` §Q14.2). Geng cannot catch anything. No
corpus row holds the difference, because where the stack ends is the JIT's
business, but `decodeWithReason`'s documentation promises the answer. `encode`
and a derived `==` already crash at similar depths (§Q14.2's table).

## BY3 · Floats go through `*_bits`, and `*_bits` allocates

C13 says multi-byte and float accessors are "Geng over `get_u8` and
`*_from_bits`". The prototype does that: `float32` assembles four bytes into an
`Int`, reinterprets it with `i32_as_u32`, and calls `f32_from_bits` and
`f32_to_f64`; `float64` makes a `UInt64` from two words and calls
`f64_from_bits`. The encoders go the other way.

On JavaScript those four primitives are emitted as
`new Float32Array(new Uint32Array([x]).buffer)[0]`: an `ArrayBuffer` and two
views for every float. With one shared buffer instead,

```js
var _S32 = new Float32Array(1), _S32u = new Uint32Array(_S32.buffer);
function _f32FromBits(x) { _S32u[0] = x; return _S32[0]; }
```

and the same for 64 bits, patched into the generated program by hand
(`bench/bytes/scratchify.py`), medians of five runs:

| row | kernel | as C13 | shared buffer |
|---|---|---|---|
| decode `float32` LE × 250,000 | 166 ms | 947 | 207 |
| decode `float64` BE × 125,000 | 81 | 562 | 153 |
| decode `map5` of five widths × 50,000 | 51 | 263 | 91 |
| encode `float32` LE × 125,000 | 118 | 476 | 129 |
| encode `float64` BE × 125,000 | 71 | 503 | 143 |
| encode `map5` × 50,000 | 250 | 413 | 270 |

What is left of `float64` is `BigInt`: a `UInt64` is one on JavaScript, and
building it from two words is two conversions, a shift and an `or`. Writing the
two words straight into the scratch buffer's `Uint32Array` halves took the
decode from 158 to 124 ms, in one run of each. That would be a primitive C13 does not have, and
§BY6.4 does not ask for one.

**This is not only `Bytes`'s.** `Math.toBits`, `Math.fromBits`, `Float32.toBits`
and `Float32.fromBits` are the same four primitives, and `String.Ryu` takes a
float apart with `Math.toBits` on every `String.fromFloat`. Whether the
allocation is a measurable part of D219's 3.3 µs a float is not measured here.

## BY4 · What each kernel name becomes

The prototype, and the primitives it needed. Every name is Geng but where the
second column says otherwise.

| primitive | type | JavaScript | proposed | in C13 |
|---|---|---|---|---|
| `bytes_length` | `Bytes -> Int` | `byteLength` | yes | yes |
| `bytes_get_u8` | `Bytes -> Int -> Int` | `getUint8`; precondition in range | yes | yes |
| `bytes_slice` | `Bytes -> Int -> Int -> Bytes` | a `DataView` onto the same buffer, O(1) | yes | yes |
| `bytes_eq` | `Bytes -> Bytes -> Bool` | a byte loop | yes | yes |
| `bt_new` | `Int -> Transient` | a zeroed `DataView` of that length | yes | yes |
| `bt_set_u8` | `Transient -> Int -> Int -> Transient` | `setUint8`, answering the transient; precondition in range | yes | yes |
| `bt_set_bytes` | `Transient -> Int -> Bytes -> Transient` | one `Uint8Array.set` | **new** | no |
| `bt_to_bytes` | `Transient -> Bytes` | the identity | yes | yes |
| `bytes_append`, `bytes_cmp`, `bytes_to_array`, `bytes_from_array` | | | **not needed** | yes |

- **`bt_set_bytes` is new.** `Bytes.Encode.bytes` and `Bytes.flatten` copy one
  `Bytes` into another. As a Geng loop over `bt_set_u8`, flattening 1,000
  chunks, a megabyte, took 29 ms in one run, where the primitive's median is 6
  and the kernel's 6. Every backend has the copy (`memcpy`, a binary append), and it is the
  only bulk operation the group needs.
- **Four of C13's are not needed.** `flatten` is one `bt_new` and a
  `bt_set_bytes` per piece, so there is no `append`. Nothing calls `cmp`, since
  `Bytes` has no `Ord`. `toArray` is only `Inspect`'s, and is a Geng loop over
  `bytes_get_u8`. Nothing builds `Bytes` from an `Array Int`. They would keep
  their constructors and wire codes and have no type, as D206 retired
  `str_to_codepoints`.

Then the 28 names:

| kernel name | becomes |
|---|---|
| `length`, `eq` | the primitives |
| `empty` | `bt_to_bytes (bt_new 0)` |
| `toArray` | a Geng loop over `bytes_get_u8` into the array builder |
| `flatten` | Geng over `bt_new` and `bt_set_bytes` |
| `getHostEndianness` | an extern (§BY6.6) |
| `encode` | `bt_to_bytes` of `write` over `bt_new (getLength encoder)` |
| `write_i8` … `write_u32` | Geng: `bt_set_u8` per byte, the byte order in Geng |
| `write_f32`, `write_f64` | Geng over `f64_to_f32`, `f32_bits` and `f64_bits` |
| `write_bytes` | `bt_set_bytes` |
| `decode`, `decodeWithReason` | Geng over `Res` (§BY2), and §BY6.3's guard |
| `read_i8` … `read_u32` | Geng: a bounds check, then `bytes_get_u8` per byte |
| `read_f32`, `read_f64` | Geng over `f32_from_bits` and `f64_from_bits` |
| `read_bytes` | Geng over `bytes_slice`, with D187's negative-length refusal |
| `decodeFailure` | `Bad` |

**The `Transient` type needs a home that both `Bytes` and `Bytes.Encode` can
import and nobody else can.** A type declared in `Bytes` and not exposed cannot
be imported by `Bytes.Encode`. The precedent is D221's `Json.Value`: a module
of `core` that its `gren.json` does not expose, here `Bytes.Transient`, holding
the type and the `bt_` bindings.

**What tuning the prototype took.** As first written, `decode u8` over a
megabyte was 1.6 times the kernel. Two changes brought it to 1.23, both the
ones `Json.Value` needed (§O12.6): bounds checks over `i32_lt` and `i32_add`
rather than `<=` and `+`, which compile to `Ord Int`'s kernel `compare` (the
open item on `Int` comparisons), and `unsignedInt8` written out rather than
through the width-generic `sized`. Medians of five runs, the kernel and the
tuned prototype one after another, both with §BY3's buffer:

| row | kernel | prototype | ratio |
|---|---|---|---|
| decode `u8` × 1,000,000 | 338 ms | 416 | 1.23 |
| decode varint × 200,000 | 499 | 580 | 1.16 |
| decode `u32` BE × 250,000 | 150 | 206 | 1.37 |
| decode `i32` LE × 250,000 | 131 | 189 | 1.44 |
| decode `i16` BE × 500,000 | 254 | 340 | 1.34 |
| decode `f32` LE × 250,000 | 164 | 209 | 1.27 |
| decode `f64` BE × 125,000 | 78 | 190 | 2.44 |
| decode `map5` × 50,000 | 51 | 96 | 1.88 |
| decode `string` of 12 bytes × 50,000 | 193 | 198 | 1.03 |
| decode `bytes 16` × 62,500 | 69 | 69 | 1.00 |
| decode that fails at the end × 100,000 | 4,428 | 68 | 0.02 |
| encode `u8` × 1,000,000 | 759 | 945 | 1.25 |
| encode `u32` LE × 250,000 | 144 | 136 | 0.94 |
| encode `f32` LE × 125,000 | 118 | 132 | 1.12 |
| encode `f64` BE × 125,000 | 70 | 133 | 1.90 |
| encode `bytes` of 12 × 50,000 | 39 | 50 | 1.28 |
| encode `map5` × 50,000 | 256 | 258 | 1.01 |
| `flatten` of 1,000 chunks, 1 MB | 5 | 6 | |
| `==` of two equal megabytes | 8 | 8 | |

Every row printed the same check value in both builds on every run. The `f64`
decode row was 153 ms in the untuned run with the same buffer, and 190 here,
so it is the noisiest row; the rest of the untuned and tuned runs agree within
a few percent where tuning did not touch them. `encode u8` is mostly building
the million-element `Encoder` tree, which is the same Geng in both.

## BY5 · The byte order is Geng, and so is every width

C13 puts one byte in the table and leaves the widths to Geng, with "the
intrinsics rule covering `DataView`". Nothing implements the intrinsics rule
(`m1b-str-prim.md` §Z6.3), and D222's extern with a Geng body is now how `core`
gives JavaScript a faster path. The measured cost of the widths in Geng is
1.2 to 1.4 times the kernel for integers and 1.3 to 2.4 for floats once §BY3's
fix is in, and 3 to 8% of a Core decode. So the table stays as C13 wrote it,
and §BY6.4 says so.

## BY6 · The questions

1. **A `Decoder` answers its failure as a value** (§BY2), a private `Res` with a
   success and a failure constructor, each holding a record. *Leaning: yes.* It
   is the only shape Geng has, it gives the kernel's answers on every file and
   case, it costs 3 to 8% of a Core decode, and a failing decode is 65 times
   cheaper. Collapsing the constructor and its record into one object is left to
   the backend.
2. **Running out of input answers the input's length** (D187), though the
   premise for that is gone. *Leaning: keep the answer, and restate the reason.*
   The Haskell reader, `Geng.Core.Wire` and the corpus's offsets all agree with
   it, and "the input ended here" is a true statement about where. The
   alternative, the offset at which the read that ran off began, would say which
   read failed. It would move `bytes-decode-reason`'s rows, `protobuf-edges`'
   `InputEnded` offsets and `wire.py`'s expectations, and the Haskell reader
   would have to follow.
3. **A stack overflow inside `decodeWithReason` still answers
   `"the stack was exhausted"` on JavaScript** (§BY2.3). *Leaning: yes, by an
   extern with a Geng body* (D222): `guard : (x -> r) -> x -> r -> r`, whose body
   is `run input`, and whose JavaScript runs it inside a `try` that answers the
   third argument for a stack overflow and rethrows anything else. It costs one
   extern call per decode, not per read. A backend without a row runs the body
   and has its own stack story, which on the BEAM is a process heap rather than a
   fixed stack. The alternative is to let the program crash, as `encode` and
   `==` already do at similar depths, and to drop the sentence from
   `decodeWithReason`'s documentation. That loses a reason the caller has today.
4. **Widths and byte order are Geng over one byte** (§BY5), as C13 says.
   *Leaning: yes*, with no width primitives and no intrinsic. If a profile of
   M2's backend finds `Bytes.Decode` in its top rows, `bytes_get_u32` and
   friends are one table row each and the question reopens with that number.
5. **The primitive list is §BY4's**: `bytes_length`, `bytes_get_u8`,
   `bytes_slice`, `bytes_eq`, `bt_new`, `bt_set_u8`, `bt_set_bytes` and
   `bt_to_bytes`. *Leaning: yes*, which amends C13 by one primitive added and
   four retired, with the transient's type in an internal module
   `Bytes.Transient` (D221's precedent). The transient's linear use is not
   checked, as it is not for the array builder today; C7's rule for `tr_` is
   where a check would come from, and only `core` can reach `bt_`.
6. **`getHostEndianness` is an extern**, `Task x Endianness`, in `Ext/Bytes.js`,
   with no Geng body. *Leaning: yes.* It is the one name here that asks the host
   something, and no Geng body could answer it truthfully on every host.
7. **The float bits primitives use a shared scratch buffer** (§BY3). *Leaning:
   yes, as the first step*, since it is an emission fix that the rest of the
   group's numbers assume, and it touches `Math` and `Float32` too. Measured
   before and after on `String.fromFloat` and `accept/float-bits`.

## BY7 · The steps, once §BY6 is settled

1. **The float bits emission** (§BY6.7) in `Generate.CoreJS.Prim`, with
   `bench/json/built`'s `fromFloat` row and §BY3's rows before and after.
2. **A corpus case recorded against the kernel first**, as `Json`'s step 1
   was: `accept/bytes-widths`, every width in both byte orders at its edges
   (`-128`, `-32768`, `-2^31`, `0xFFFF`, `0xFFFFFFFF`), `float32` and `float64`
   bit patterns (`-0`, the infinities, the largest subnormal, a quiet `NaN`),
   encode and decode of the same values, `map5`, `getHostEndianness`, and each
   read one byte short, with its offset and reason. §BY1 found no case that does.
3. **The table and the types**: `Canonicalize.Prim` types for §BY6.5's eight,
   `Generate.CoreJS.Prim`'s JavaScript, `BtSetBytes` appended after every other
   primitive so no wire code moves, the four retired, and C13 amended.
4. **`Bytes`, `Bytes.Decode` and `Bytes.Encode` in Geng**, from
   `bench/bytes/prototype.patch` with the kernel calls replaced by the
   primitives, the guard of §BY6.3, `getHostEndianness` as an extern, and
   `Bytes.js` deleted. `accept/bytes-widths` and every other case must not move.
5. **`bench/bytes/run.sh` re-run** against the built group, and `wire.py`'s
   `check` compared line for line with the kernel's, as §BY2.1 did.

## BY8 · Corpus and benchmarks

| | holds |
|---|---|
| `accept/bytes-widths` (new, step 2) | §BY7.2's rows, recorded against the kernel before it is deleted |
| the seven `bytes-*` and three `protobuf-*` cases | unchanged |
| `harness/wire-codec` `check` | the same output before and after, over every corpus `.corepb` and every malformed one |
| `bench/bytes/run.sh` | §BY2.2's and §BY4's tables, re-run against the built primitives |

`bench/bytes/` holds this survey's measurements: `prototype.patch` is the
prototype as a diff against `core` at `73cb621`, `src/Bench.gren` the rows of
§BY3 and §BY4, `depth/src/Depth.gren` §BY2.3's probe, `scratchify.py` §BY3's
hand patch, and `run.sh` builds and times all of it.

---

## BY9 · The decisions, taken 2026-09-15

§BY6's seven leanings were accepted by Gilbert as written.

- **D229** — §BY6.1. A `Bytes.Decode.Decoder` answers its failure as a value, a
  private type with a success and a failure constructor, each holding a record.
  Nothing in `Bytes.Decode` throws.
- **D230** — §BY6.2. Running out of input answers the input's length, as D187
  said. The reason is restated: it is where the input ended, which the Haskell
  reader, `Geng.Core.Wire` and the corpus all say. D187's "so that a decode that
  succeeds pays for no bounds check" no longer holds, since every read checks.
- **D231** — §BY6.3. `decodeWithReason` still answers `"the stack was
  exhausted"` at offset 0 on JavaScript, through an extern with a Geng body
  (D222) that runs the decode and catches a stack overflow once per call. A
  backend with no row runs the body.
- **D232** — §BY6.4. Widths and byte order are Geng over `bytes_get_u8` and
  `bt_set_u8`, with no width primitive and no intrinsic, until a profile of M2's
  backend says otherwise.
- **D233** — §BY6.5. The group is eight primitives: `bytes_length`,
  `bytes_get_u8`, `bytes_slice`, `bytes_eq`, `bt_new`, `bt_set_u8`,
  `bt_set_bytes` and `bt_to_bytes`. `bt_set_bytes` is added to C13, and
  `bytes_append`, `bytes_cmp`, `bytes_to_array` and `bytes_from_array` are
  retired, keeping their codes. The transient's type lives in an internal module,
  `Bytes.Transient`, and its linear use is not checked.
- **D234** — §BY6.6. `Bytes.getHostEndianness` is an extern with no Geng body.
- **D235** — §BY6.7. On JavaScript the float bits primitives share one scratch
  buffer, emitted once per program that reaches any of them. It is §BY7's first
  step.

---

## BY10 · Step 1: the float bits primitives share a buffer

Built 2026-09-15 (D235).

`Generate.CoreJS.Prim` emits `f64_bits`, `f64_from_bits`, `f32_bits` and
`f32_from_bits` as calls to `_Float_bits64`, `_Float_fromBits64`,
`_Float_bits32` and `_Float_fromBits32`. `Generate.CoreJS` emits the four
helpers, over one `Float64Array` and one `Float32Array` each viewed as an
integer array, once in a program whose reachable bindings hold any of the four,
beside `str_`'s helpers. Each helper writes the buffer and reads it back within
the call. `m1b-ryu.md` §Y11.2 said a scratch buffer had nowhere to live, and
D206's helpers are that place.

**Measured**, medians of five runs, node 22.23.2, `--optimize`, each program
rebuilt by the compiler before and after the change and run one after another.
`bench/json/built` is `core` as it is; the `Bytes` rows are §BY4's tuned
prototype, which is where the primitives are called per value.

| row | before | after | |
|---|---|---|---|
| `String.fromFloat` of 200,000 floats, 20 rounds | 13,299 ms | 12,267 | −8% |
| `Json.Encode.encode` of the numbers input, 20 rounds | 12,878 | 11,511 | −11% |
| `Json.Encode.encode` of the records input, 20 rounds | 3,050 | 2,866 | −6% |
| prototype decode `float32` LE × 250,000 | 958 | 204 | −79% |
| prototype decode `float64` BE × 125,000 | 581 | 185 | −68% |
| prototype decode `map5` × 50,000 | 258 | 94 | −64% |
| prototype encode `float32` LE × 125,000 | 452 | 136 | −70% |
| prototype encode `float64` BE × 125,000 | 491 | 137 | −72% |
| prototype encode `map5` × 50,000 | 398 | 256 | −36% |

The prototype's rows land where §BY3's hand patch put them. `String.fromFloat`
calls `f64_bits` once per float, so its 8% is about 0.26 µs of D219's 3.3 µs a float.

**What holds it.** `accept/float-bits` and every other case that takes a float
apart. All eight gates pass, in 905 s, with no golden moved: the change is in the
JavaScript, not in Core. `run.py` has 792 case-runs, 689 pass, 30 diverge as
recorded, 73 skip. `cabal test` has 381 examples and no failures.

---

## BY11 · Step 2: `accept/bytes-widths`, recorded against the kernel

Built 2026-09-15.

**`accept/bytes-widths`** is a `task` case of 147 lines, requiring
`sized-numeric-types` and `bytes-decode-reason`, so `stock-gren` skips it. It is
the case §BY1 found missing:

- **Every width decoded in both byte orders** at the values where its sign, its
  top bit or its float class changes: 5 inputs for the 8-bit widths, 6 for the
  16- and 32-bit ones, and 10 bit patterns for each float width (1.5, both
  zeros, both infinities, the smallest and largest subnormal, the quiet `NaN`,
  the nearest `float32` to 0.3 and the nearest `float64` to 0.1, and the
  largest finite value). A float is
  shown as the bits of the `Float` it decoded to, so `-0` and the subnormals are
  told apart. Each value is **written back** and shown as hex.
- **Integers outside a width's range**, which the kernel writes as the width's
  low bits (`DataView`'s `ToInt8` and its siblings), and `float32` of 0.1,
  which rounds, and of values that overflow to an infinity and underflow to a
  signed zero.
- **A sequence of every width** encoded, and **`map5`** of five widths decoded.
- **Every width one byte short** in both orders, answering the input's length
  and `"the input ended"` (D230), after an earlier read, and inside a slice of a
  longer buffer, where the offset counts from the slice's start.
- **`getHostEndianness`**, as the last line.

**The expected output was not captured from a run** (D68). A Python script over
`struct` and `ctypes.c_float` computed every line from the bytes, and the kernel
matched all 147 on its first run, on all five fork targets. Changing the last
line to `BE` failed the case, so the comparison is live. **The prototype of
§BY2 passes it too**, run with the corpus pointed at its worktree, so step 4 has
a case that already agrees with it.

`NaN` payloads are left out: a `float32` or `float64` `NaN` whose payload is not
the quiet default does not keep its bits through a JavaScript `Float` on every
host (the signalling-`NaN` open item, §Q16.4), so a row for one would pin V8.

`harness/core-golden.py` pins the new case's Core and link. No other golden
moved. All eight gates pass, in 920 s: `run.py` has 798 case-runs, 694 pass, 30
diverge as recorded and 74 skip, and `wire.py`'s reports count the new module.

---

## BY12 · Step 3: the table and the types

Built 2026-09-15 (D233).

**`Core.Prim`** has `BtSetBytes` appended after `f64_from_decimal`, at code
166, so the table is 167 primitives and still version 5. `bytes_append`,
`bytes_cmp`, `bytes_to_array` and `bytes_from_array` keep codes 124 and 126 to
128 and have no type, as D206 retired `str_to_codepoints`.

**`Canonicalize.Prim`** has D233's eight types:

| primitive | type |
|---|---|
| `bytes_length` | `Bytes -> Int` |
| `bytes_get_u8` | `Bytes -> Int -> Int` |
| `bytes_slice` | `Bytes -> Int -> Int -> Bytes` |
| `bytes_eq` | `Bytes -> Bytes -> Bool` |
| `bt_new` | `Int -> Transient` |
| `bt_set_u8` | `Transient -> Int -> Int -> Transient` |
| `bt_to_bytes` | `Transient -> Bytes` |
| `bt_set_bytes` | `Transient -> Int -> Bytes -> Transient` |

where `Transient` is `Bytes.Transient.Transient` (`ModuleName.bytesTransient`).

**`Generate.CoreJS.Prim`** writes `bytes_length` as `.byteLength`,
`bytes_get_u8` as `.getUint8(i)`, `bt_new` as
`new DataView(new ArrayBuffer(n))` and `bt_to_bytes` as its argument. The four
that would name an argument twice, `bytes_slice`, `bytes_eq`, `bt_set_u8` and
`bt_set_bytes`, call helpers emitted once in a program that reaches any
primitive of the group, beside `str_`'s and the float bits helpers.

**Nothing in `core` declares any of them yet**, so no program's Core or
JavaScript moved: the helpers are emitted only where one is reached.

### BY12.1 · What checked it

- **`cabal test`**: 386 examples, no failures. `Core.PrimSpec` pins
  `bt_set_bytes` at 166 and the retired and neighbouring codes where they were;
  `Canonicalize.PrimSpec` pins the transient's type, `bt_set_bytes`'s and
  `bytes_slice`'s, and that the retired four have none.
- **The prototype over the table.** A copy of §BY2's worktree
  (`.harness-work/core-bytes-prim`, not committed) with every kernel call the
  eight primitives replace turned into an `@prim` declaration passes **all 133
  corpus case-runs on `geng-hs`**, `bytes-widths` and the three `protobuf-*`
  cases among them. `empty`, `toArray` and `getHostEndianness` were still the
  kernel's there; they are step 4's.
- **The gates**, over the tree as committed. The first run failed `wire`, as
  its `no-such-prim` file is written to: code 166 was one past the table and is
  now `bt_set_bytes`, so the Haskell reader accepted it. The file now names 167,
  and `Geng.Core.Wire`'s `primCount` is 167 with it. With that, all eight pass:
  `run.py` has 798 case-runs, 694 pass, 30 diverge as recorded and 74 skip;
  `core-golden` checks 99 items with none moved; `wire.py`'s reports did not
  change.

### BY12.2 · Two things step 4 inherits

**The helpers are not `_Bytes_`.** The first run of the prototype over the
table crashed on every row: the kernel `Bytes.js`, still in that worktree,
declares `var _Bytes_slice = F3(…)`, which replaced a helper of the same name,
so a slice came back as a curried function. Step 4 deletes `Bytes.js`, but a
program holding both is exactly the state between one change and the next, so
the helpers are `_BytesPrim_slice`, `_BytesPrim_eq`, `_BytesPrim_setU8` and
`_BytesPrim_setBytes`.

**`Bytes.Transient` cannot hold all four `bt_` bindings.** D233 put the type
and the `bt_` bindings there. But `bt_to_bytes` and `bt_set_bytes` mention
`Bytes`, which `Bytes` declares, and `Bytes.flatten` imports the transient's
module, so declaring them in `Bytes.Transient` is an import cycle. As built in
the prototype copy, `Bytes.Transient` holds the type, `bt_new` and `bt_set_u8`,
and `Bytes` and `Bytes.Encode` each declare `bt_to_bytes` and `bt_set_bytes`
privately where they use them. A primitive declared in two modules is already
what `str_slice` is, in `String` and `Json.Value`. The other way out, moving
the `Bytes` type into the internal module and re-exporting it, changes where a
public type is defined for the sake of two private declarations, and step 4
does not take it.

---

## BY13 · Step 4: `Bytes`, `Bytes.Decode` and `Bytes.Encode` in Geng

Built 2026-09-15 (D229–D234).

**`Bytes.js` is deleted**, 234 lines, and `core`'s kernel is 9 files and
1,964 lines. What replaced it:

- **`Bytes.Decode`** is §BY2's prototype: a private `Res` with `Good` and `Bad`
  constructors (D229), every read a bounds check over `i32_lt` and `i32_add`
  and then `bytes_get_u8` per byte, the byte order and the float widths in
  Geng (D232), running out of input answering the input's length (D230). The
  documentation of `decodeWithReason` gives D230's reason in place of D187's.
- **`Bytes.Encode`** writes into a transient, threaded linearly, with each
  offset worked out from the widths before it.
- **`Bytes`**: `length` and `==` are `bytes_length` and `bytes_eq`; `empty` is
  `bt_to_bytes (bt_new 0)`; `flatten` is one `bt_new` and a `bt_set_bytes` a
  piece; `toArray`, which only `Inspect` uses, is `Array.initialize` over
  `bytes_get_u8`, so it does not recurse.
- **`Bytes.Transient`**, a module `core` does not expose, holds the type,
  `bt_new` and `bt_set_u8`; `bt_to_bytes` and `bt_set_bytes` are declared in
  `Bytes` and `Bytes.Encode`, as §BY12.2 found they have to be.
- **`src/Ext/Bytes.js`** holds the two externs. `Bytes.getHostEndianness` is
  `hostEndianness LE BE`, an extern with no Geng body (D234) that is handed the
  two answers, since a constructor does not cross (D192). `guard`, in
  `Bytes.Decode`, is an `@externPure` with a Geng body (D231, D222).

### BY13.1 · The guard, and `decode` too

`decodeWithReason` and `decode` both run their decoder through
`guard : (x -> r) -> x -> r -> r`, whose body is `run input`. On JavaScript it
runs the decode inside a `try`, answers its third argument for a `RangeError`
whose message says the call stack, and rethrows anything else. D231 named
`decodeWithReason`; `decode` is guarded as well, because the kernel's `decode`
caught the same `RangeError` and answered `Nothing`, and step 4 is held to the
kernel's answers.

§BY2.3's probe, `bench/bytes/depth`, built against the port with `--optimize`:

| nesting | kernel (§BY2.3) | the port | the port, `GENG_EXTERN_BODIES=1` |
|---|---|---|---|
| 1,800 | `Ok 1800` | `Ok 1800` | |
| 2,200 | `Err 0 "the stack was exhausted"` | `Err 0 "the stack was exhausted"` | crashes: `RangeError` |
| 100,000 | `Err 0 "the stack was exhausted"` | `Err 0 "the stack was exhausted"` | |

The last column is a backend with no row, which runs the body, as D231 says it
does. No corpus case holds a depth, for §BY2.3's reason, so `geng-hs-bodies`
passes.

### BY13.2 · The kernel's `getHostEndianness` could not answer `BE`

It computed `new Uint8Array(new Uint32Array([1]))[0] === 1`. A `Uint8Array`
built from another typed array copies elements, not bytes, so the one element 1
became the byte 1 on any host, and the answer was `LE` on a big-endian one too.
`Ext/Bytes.js` reads the buffer: `new Uint8Array(new Uint32Array([1]).buffer)`.
No little-endian host can tell the two apart, so no case moved, and none can
hold it. It is stock Gren's too, and `elm/bytes`'s; no issue is open on either,
and `docs/upstream/core-get-host-endianness-always-le.md` is filed as
`core#164`.

### BY13.3 · What holds it

- **`run.py`, every target:** 798 case-runs, 694 pass, 30 diverge as recorded,
  74 skip, the same counts as before the port. `accept/bytes-widths`, recorded
  against the kernel in step 2, passes on all five fork targets.
- **`core-golden`:** 18 items moved, and only in what is linked: the eight
  `bytes-*` cases, the three `protobuf-*`, `core-crypto`,
  `core-crypto-unreleased`, `core-stream`, `ffi-normalization`, `ffi-roundtrip`
  and `node-httpclient`, each of which reaches `Bytes`, and `deps.sha256`. No
  case's own Core moved. In each link the `Bytes` kernel leaves, its names leave
  `missing` (23 of them in `bytes-widths`, 55 to 32), and `Bytes.Decode.guard`
  and `Bytes.hostEndianness` join the externs. `fmt` compares against the same
  goldens and moved with them.
- **`wire.py`:** passes, and its reports count 178 modules, one more, which is
  `Bytes.Transient`.
- The other gates pass unchanged.

`harness/wire-codec`'s `check` compared with the kernel's, and `bench/bytes`
re-run, are step 5. With `Bytes.js` gone, the kernel's column of either needs
`core` at `73cb621`.

---

## BY14 · Step 5: the built group against the kernel

Built 2026-09-15.

`bench/bytes/run.sh` now builds `src/Bench.gren` and `harness/wire-codec`
against `core` as it is and against a worktree of `core` at `73cb621`, the last
commit with `Bytes.js`, at `.harness-work/core-kernel`. Both halves are built by
today's compiler, so both have the float bits primitives' shared buffer of step 1
and `scratchify.py`'s hand patch is not applied to either; the prototype and its
patch stay in `bench/bytes/` as the survey's record, and the survey's version of
`run.sh` is the one in geng-lang `3817d17`. Medians of five runs, node 22.23.2,
`--optimize`, the two builds run one after the other in each round.

**The codec's `check` is identical.** `harness/wire-codec`'s `check` over every
`.corepb` file `harness/wire.py` left for the corpus and its 44 malformed ones —
**6,895 lines**, each a file's plain decode, `canonical` verdict and Core-layer
`read` with every refusal's offset and rule — is byte for byte the same from the
kernel's build and the built one, with nothing on stderr. That is §BY2.1's check
re-run against `core` rather than against the prototype, and it is now part of
`run.sh` rather than a hand comparison.

**On Core**, the 178 distinct `.corepb` files, 1,658,422 bytes, five passes:

| | kernel | built | |
|---|---|---|---|
| `decode` | 2,700 ms | 2,856 ms | +6% |
| `canonical` | 6,209 | 6,512 | +5% |
| `read`: header, `canonical`, the Core layer | 7,102 | 7,347 | +3% |

which is §BY2.2's +8%, +5% and +3% within noise, the decode row a little better
than the prototype's. All three accepted the same 890 files in both builds.

**Row by row**, `bench/bytes/src/Bench.gren`, with §BY4's prototype ratios beside
the built ones:

| row | kernel | built | ratio | prototype (§BY4) |
|---|---|---|---|---|
| decode `u8` × 1,000,000 | 310 ms | 376 | 1.21 | 1.23 |
| decode varint × 200,000 | 475 | 540 | 1.14 | 1.16 |
| decode `u32` BE × 250,000 | 143 | 186 | 1.30 | 1.37 |
| decode `i32` LE × 250,000 | 124 | 172 | 1.39 | 1.44 |
| decode `i16` BE × 500,000 | 247 | 303 | 1.23 | 1.34 |
| decode `f32` LE × 250,000 | 155 | 196 | 1.26 | 1.27 |
| decode `f64` BE × 125,000 | 78 | 179 | 2.29 | 2.44 |
| decode `map5` × 50,000 | 49 | 92 | 1.88 | 1.88 |
| decode `string` of 12 bytes × 50,000 | 185 | 188 | 1.02 | 1.03 |
| decode `bytes 16` × 62,500 | 66 | 63 | 0.95 | 1.00 |
| decode that fails at the end × 100,000 | 4,219 | 75 | **0.02** | 0.02 |
| encode `u8` × 1,000,000 | 826 | 898 | 1.09 | 1.25 |
| encode `u32` LE × 250,000 | 135 | 128 | 0.95 | 0.94 |
| encode `f32` LE × 125,000 | 107 | 115 | 1.07 | 1.12 |
| encode `f64` BE × 125,000 | 68 | 130 | 1.91 | 1.90 |
| encode `bytes` of 12 × 50,000 | 33 | 44 | 1.33 | 1.28 |
| encode `map5` × 50,000 | 231 | 239 | 1.03 | 1.01 |
| `flatten` of 1,000 chunks, 1 MB | 4 | 6 | | |
| `==` of two equal megabytes | 7 | 8 | | |

Every row printed the same check value in both builds on every run, as the
prototype's did. The built group is the prototype's numbers or a little better on
every row: nothing the port added — the primitives in place of kernel calls, the
guard once per `decode`, `Bytes.Transient` — costs anything a row can see. What
is left is what §BY2.2 and §BY3 said it would be: two allocations a decoding
step, and `float64`, whose `UInt64` is a `BigInt` on JavaScript. The failing
decode is 56 times faster here, where the prototype measured 65; both are the
kernel's `RangeError` and its stack trace.

The kernel's own absolute numbers moved a little from §BY2.2's and §BY4's — the
Core rows are faster on more input — so the ratios, measured within one run of
`run.sh`, are what the two tables share.

With this, **§BY7 is complete**: `Bytes.js` is gone, `bytes_` and `bt_` are
D233's eight primitives, and the group gives the kernel's answers everywhere the
corpus, the codec and the benchmarks can see.
