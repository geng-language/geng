# `Int8`, `UInt8`, `Int16`, `UInt16`

Status: **built. §NI7 steps 1 and 2 are D348 (§NI8), step 3 is D349 (§NI9).** §NI1–§NI7 are the survey
as written, against `main` at 9129537 and the fork at eea0636a, and they are
left as written when the work lands below them, as `m1b-int.md` §I1–§I9 were.

Governing decisions: **D342** (`arithmetic.md` A12, the rule this brief is for),
**D2** (`Int` is 32-bit and wraps), **A4** (shifts at and past the width),
**A6** (arithmetic wraps; `negate` and `abs` at the minimum), **A10**
(conversions saturate, with `*Wrap` and `*Checked` siblings), **A11**
(`divFloor`, `modBy`), **C13** (the primitive table, append-only, and `@prim`),
**D63**/`syntax.md` **S5** (suffixed literals, range-checked), **D86** (two
parsers, and `harness/fmt.py` holds them to one language), **D148** (every
numeric type is declared in `Basics`), **D150**/**D151** (a conversion lives in
the module of the type it produces), **F3** (inbound normalization at an
extern), **R5** (`inspect` suffixes the non-default types).

**What the deliverable is.** A value from a binary protocol or a foreign
function that is eight or sixteen bits wide has a Geng type that says so, and
the encoder that writes one cannot be handed a number it will silently cut
down. That is the whole of what D342 is for, in Gilbert's words: binary
protocols and the FFI.

---

## NI1 · What is true today, measured

**Every place the compiler knows the numeric types by name**, which is the list
a fifth, sixth, seventh and eighth integer type has to join:

| where | what it holds | narrow types need |
|---|---|---|
| `Gren/Number.hs` `Suffix` | `I64 U32 U64 F32`, and `typeName` | four constructors |
| `Parse/Number.hs` `chompSuffix` | reads exactly three bytes | a two-byte arm (§NI2.5) |
| `compiler-common` `Compiler/Parse/Number.geng` | `Suffix`, `suffixParser` | the same four, and a guard fix (§NI2.5) |
| `gren-format-lib` `LiteralFormat.suffixText` | reads `suffixToString` | nothing: it follows `compiler-common` |
| `Data/Name.hs` | `int64`, `uint32`, `uint64`, `float32` | four names |
| `Type/Class.hs` `members` | `Num` 6, `Integral` 4, `Bits` 4 | four rows in each of the three |
| `Compile.hs` `range` | D63's bounds at five types | four rows (§NI2.2) |
| `Core/Lower/Literal.hs` `int`, `converted` | the literal constructor per width | a wrap at the four (§NI2.2) |
| `Canonicalize/Prim.hs` | the type of every primitive | four `Can.Type`s and eight rows |
| `Core/Prim.hs` | `ConvPrim` and `allPrims` | eight constructors, appended (§NI3) |
| `Generate/CoreJS/Prim.hs` | each primitive's JavaScript | eight rows |
| `Core/Extern.hs` `scalar`, `Generate/CoreJS/Extern.hs` | F3's rows on JS | four scalars and four helpers (§NI2.4) |
| `Reporting/Error/Type.hs` `isNumeric` | the six names | four more |
| `core` `Basics.geng`, `Bitwise.geng`, `Inspect.geng` | the closed classes' instances | six instances at each of four types |

`Core.Low` (the C spike) and both wire codecs name no numeric type: a narrow
literal is an `LInt`, and a primitive is a code. The Geng wire codec in
`packages/core-wire` pins the table's length, as it did at D345.

**The `Bytes` surface a narrow type would change** (`core` at 3872f7b):

| function | today | D342 item 6 |
|---|---|---|
| `Bytes.Decode.signedInt8` | `Decoder Int`, sign-extended in Geng by `shr (shl b 24) 24` | `Decoder Int8` |
| `Bytes.Decode.signedInt16` | `Endianness -> Decoder Int`, the same at 16 | `Decoder Int16` |
| `Bytes.Decode.unsignedInt8` | `Decoder Int` | `Decoder UInt8` |
| `Bytes.Decode.unsignedInt16` | `Endianness -> Decoder Int` | `Decoder UInt16` |
| `Bytes.Encode.signedInt8` | `Int -> Encoder`, **cuts to the low 8 bits silently** | `Int8 -> Encoder` |
| `Bytes.Encode.signedInt16` | `Endianness -> Int -> Encoder`, the same at 16 | `Int16 -> Encoder` |
| `Bytes.Encode.unsignedInt8` | `Int -> Encoder`, the same | `UInt8 -> Encoder` |
| `Bytes.Encode.unsignedInt16` | `Endianness -> Int -> Encoder`, the same | `UInt16 -> Encoder` |

## NI2 · A12's premises, checked

Four of A12's claims do not hold as written, and a fifth thing turned up that
is not about narrow types at all. None of them reverses D342. Two change its
size, one changes a word, one shrinks its cascade, and the fifth is a defect in
what is already built.

### NI2.1 · Four primitives are not enough: it is eight

A12 item 3: "the only new primitives are four wraps", and item 2: arithmetic is
"`Int`'s primitive followed by one wrap, written in Geng over `i32_*`".

The second sentence needs a primitive the first does not count. `@prim` checks
the declared type **exactly** against `Canonicalize.Prim.primType`: `i32_add` is
`Int -> Int -> Int` and cannot be declared at `Int8 -> Int8 -> Int8`. So an
instance body `add a b = wrap (i32_add a b)` does not typecheck: `a` is an
`Int8`, and nothing turns it into the `Int` it already is. Geng has no
coercion, which is on purpose.

**What it takes is `Char`'s shape.** `Char` is stored as its code point in an
`i32` (C8), and `Core.Prim` crosses in both directions with `char_to_i32` and
`i32_to_char`, each the identity on every backend. A narrow type is the same
arrangement: stored as a canonical `i32`, so widening to `Int` is the identity,
and narrowing from `Int` is the wrap. **Four widenings and four wraps**, which
is still the whole difference that A12's rejection of a 68-code group turned
on. The rejected alternative is unaffected by the count.

### NI2.2 · Item 4 holds by reading, with two riders

A12 asks the brief to verify, against `Core/Lower/Literal.hs`, that a narrow
literal is `LInt` at the narrow type. It is: `numericType` answers any `Basics`
name, and `int` falls through to `Core.LInt (fromInteger n)` for a name it does
not list. No new literal constructor and no new wire tag.

Two things next to it would be wrong silently:

- **`Compile.range` answers `Nothing` for a type it does not list, and
  `outOfRange` accepts everything then.** Without four rows, `200 : Int8` would
  compile and lower to `LInt 200`, a value no `Int8` expression can produce.
  D63's check is not in place for a new type until the row is added.
- **`Literal.converted` is the other producer of a literal at a type**:
  `fromInt n` after specialization (D170). It calls `int`, which does not wrap,
  so `fromInt 200` at `Int8` would lower to `LInt 200` where the instance's
  `fromInt`, the wrap, says `-56`. `int` wraps at `UInt32` only because
  `fromIntegral` into a `Word32` does. The narrow arms have to wrap
  explicitly. The corpus row for it is `fromInt` under a type variable at each
  width, since a literal at a known type never reaches `converted` out of range.

### NI2.3 · `Bytes.get` does not exist, and the cascade is small

A12's "where the gap shows" says "`Bytes.get` and `Bytes.toArray` hand out bytes
as `Int`", and item 6 retypes both. **Neither is public.** `Bytes` exposes
`empty`, `isEmpty`, `length`, `Endianness`, `getHostEndianness`, `fromString`,
`toString` and `flatten`. `toArray` is a private helper that `instance Inspect
Bytes` uses to print `Bytes [106, 97, 122, 122]` (R5), and there is no `get` at
all. A byte leaves a `Bytes` only through `Bytes.Decode`.

The decoders' hand-written sign extension is `core`'s, and it is correct: a
program calling `signedInt8` gets an `Int` from `-128` to `127`. **The D2 bug
class is on the encoder side.** `Bytes.Encode.unsignedInt8 300` writes `44`,
and nothing says so. That is `unsignedInt32`'s pre-§Q13 defect at the two
narrower widths, and it is what a narrow type fixes.

A12 expected the cascade to reach "`crypto`, `stream`, `node`'s bodies and the
protobuf runtime's `bytes` fields". Measured over `vendor/`, `packages/` and
the compiler's own Geng sources, it is:

| where | uses | what moves |
|---|---|---|
| `packages/protobuf/src/Protobuf/Wire.geng` | varint decode (426), varint encode (578, 581, 605) | `UInt8.toInt` after a read; `UInt8.fromIntWrap` before a write, where a mask to `0x7F` is already there |
| `packages/protobuf/src/Protobuf/Decode.geng` | `toInts` (237) | the same read |
| `packages/core-wire/src/Geng/Core/Wire.geng` | 254 | the same read |
| `vendor/gilramir/gren-toml/src/Toml.geng` | 320–322 | three reads into a code point |
| `compiler/src/Proto/Lexer.geng` | 353 | one encode from an `Array Int` |
| `crypto`, `stream`, `node` | **none** | `Bytes` crosses an extern as a `Uint8Array`, never as integers |

`Crypto`'s one byte array is RSA's public exponent, `[ 1, 0, 1 ]` handed to
`generateKeyPairWith` as an `Array Int`. It never reaches a user, so there is
nothing to retype. Protobuf has no 8- or 16-bit field type, as A12 says, so the
generated code does not move.

In the corpus, fourteen cases call one of the eight functions. Nine already
require `sized-numeric-types` or a `geng-*` feature. **Five run on stock
today**: `bytes-decode-fail`, `bytes-decode-slice-bounds`,
`bytes-flatten-slices`, `bytes-tostring-bom` and `core-crypto`. Each builds its
input with `Array.map Encode.unsignedInt8 [ … ]` or reads a length byte with
`Decode.unsignedInt8`, so under item 6 none of them compiles on stock, and
**five cases lose their stock oracle**. Their expectations are recorded, and
the kernel replacement they were oracled for (D229–D235) is finished. The loss
is to future re-verification, and it is the price of the retyping.

The second cost is ergonomic. The idiom for a length-prefixed field is
`Decode.unsignedInt8 |> Decode.andThen Decode.bytes`, and `Decode.bytes` takes an
`Int`. Under a `UInt8` decoder that becomes `Decode.map UInt8.toInt
Decode.unsignedInt8 |> …`, and it is written at four of the fourteen cases.

### NI2.4 · F3 masks, and A12 item 8 says "range check"

Item 8: "F3's check on each backend is a range check on the host's number".
F3's table does not check the integer rows. It **masks**: `Int` "masked to 32
bits, per D2's wrapping rule", `UInt32` "masked to width", and
`_Extern_Int(extern, v)` is `_Extern_number(extern, 'Int', v) | 0`. A range check
would make the narrow rows the only integer rows that crash on a host's
out-of-range answer, while `Int` wraps the same answer.

The proposal is F3's rule at the new rows: a `number` is required (the crash
`Int` already has for a non-number), then it is wrapped to width, `(v << 24) >>
24` for `Int8` and `v & 255` for `UInt8`. On C, WASM and the JVM the host's own
`uint8_t`, `load8_u` or `byte` is already in range, so the row is nothing there.

### NI2.5 · The second parser reads `42i640` as `42i64 0`

A12 notes that `chompSuffix` "reads exactly three bytes". Reading both parsers
to see what two-byte suffixes would need turned up a defect in what is already
built.

The Haskell parser ends every number through `endOfNumber`, which asks
`isDirtyEnd` whether a letter, digit or `_` follows the suffix, and refuses
`42i640` as `WEIRD NUMBER`. The `compiler-common` parser's guard, in `parser`, is
`Parser.chompIf Char.isAlpha`: **a letter only**. So after `42i64` the `0` passes
the guard, and the literal is followed by a second one. Measured with `geng fmt`
on the fork's current build:

```
x = f 42i640 1.5f320 0xFFu320        -- the compiler: WEIRD NUMBER
x =
    f 42i64 0 1.5f32 0 0xFFu32 0     -- geng fmt, which "reformatted" it
```

**The formatter turns a program the compiler refuses into one that compiles.**
That breaks D86, and `harness/fmt.py` cannot see it: check 1 formats only what
the compiler accepts, and a reject case gets checks 1–3 only if it parses.
`m1b-int.md` §I17.1 fixed the Haskell side of the same seam (`1.5e10f32`) and
did not look at digits on the Geng side. A bare number cannot be followed by a
digit, so before D63's suffixes the guard's hole was unreachable. It has been
reachable since §I17. `_` is refused by both parsers, differently worded, so
only digits are at issue.

Narrow suffixes widen the hole (`5u80` would read as `5u8 0`). The fix is that
the guard refuses what `isDirtyEnd` refuses, and it lands with the suffixes.
The case that pins it is `reject/number-suffix-then-digit` with `"parses":
false`: `run.py` holds the compiler's report, and `fmt.py` fails the day the
formatter parses it.

**Lexing the new suffixes is otherwise easy.** No suffix is a prefix of another
(`i8` `i16` `i64`, `u8` `u16` `u32` `u64`, `f32`), so a three-byte arm tried
before a two-byte one needs no ordering, and `Parser.token` alternatives in the
Geng parser need none either. `i` and `u` are not hex digits, so all four are
hex suffixes, as `u32` is and `f32` is not (`isHexSuffix`). `0xFFi8` is out of
range by D63's value rule, as `0xFFFFFFFF` is at `Int` today (measured:
`NUMBER OUT OF RANGE`, "It is 4294967295"), and the spelling is `-1i8`.

## NI3 · The eight primitives

Appended to `allPrims` after `i32_clz`, under C13's rule, as codes 171–178.
Named on the existing conversions' pattern: `_to_` is a change of width, and
narrowing keeps the low bits, as `i64_to_i32` does.

| code | name | type | meaning | JavaScript |
|---|---|---|---|---|
| 171 | `i8_to_i32` | `Int8 -> Int` | the identity: an `Int8` is its sign-extended value | `a` |
| 172 | `u8_to_i32` | `UInt8 -> Int` | the identity | `a` |
| 173 | `i16_to_i32` | `Int16 -> Int` | the identity | `a` |
| 174 | `u16_to_i32` | `UInt16 -> Int` | the identity | `a` |
| 175 | `i32_to_i8` | `Int -> Int8` | the low 8 bits, sign-extended | `a << 24 >> 24` |
| 176 | `i32_to_u8` | `Int -> UInt8` | the low 8 bits | `a & 255` |
| 177 | `i32_to_i16` | `Int -> Int16` | the low 16 bits, sign-extended | `a << 16 >> 16` |
| 178 | `i32_to_u16` | `Int -> UInt16` | the low 16 bits | `a & 65535` |

They are `ConvPrim` constructors, not a new `IntType`: an `IntType` carries
fifteen operations, and these widths carry none. Per backend, A12's paragraph
stands. The widenings are nothing anywhere, and the wraps are a BEAM mask with
a sign fix, a C cast, WASM's `extend8_s`/`extend16_s` or an `and`, and a JVM
`(byte)`/`(short)` or an `and`.

What moves with the table's length, as D345 found: `tests/Core/PrimSpec.hs`
(179 entries, the last code 178), `Geng.Core.Wire.primCount` (179), and
`harness/wire.py`'s `malformed/no-such-prim` (op 179, and its expected line).
`prim-coverage` gains eight rows, and the C spike's finding is regenerated.

## NI4 · The instances, as Geng

Each is written once, in `Basics.geng` and `Bitwise.geng`, over `Int`'s
primitives and §NI3's eight, with `w` for the widening and `n` for the wrap.
The instances work on canonical values, so every operation whose result cannot
leave the type's range needs no wrap.

| operation | at `Int8` / `Int16` | at `UInt8` / `UInt16` |
|---|---|---|
| `add`, `sub`, `mul`, `negate` | `n (i32_op (w a) (w b))` | the same |
| `pow` | `powIntegral` over the type's div and rem, as the sized types | the same |
| `fromInt` | `n` | `n`, which wraps a negative, as `UInt32`'s does (D170) |
| `idiv` | A3's zero test, then `n (i32_div …)`, since `-128 // -1` is `128` | no wrap: an unsigned quotient cannot grow |
| `remainderBy`, `modBy`, `divFloor` | A3 and A11 as at `Int`, wrapping only the quotient | A11's coincidence: `divFloor` is `idiv`, `modBy` is `remainderBy` |
| `eq`, `compare` | `i32_eq` and `i32_lt` on `w a`, `w b` | the same: zero-extended values order as they do unsigned |
| `and`, `or`, `xor` | no wrap: two sign-extended values combine to one | no wrap |
| `complement` | no wrap: the complement of a sign-extended value is one | `xor` with `255` or `65535` |
| `shiftLeftBy` | A4's clamp at 8 or 16, then `n (i32_shl …)` | the same |
| `shiftRightBy` | A4's clamp, `i32_shr`; no wrap | `i32_ushr`; no wrap |
| `shiftRightZfBy` | the pattern first (`and 255`), `i32_ushr`, then `n` | as `shiftRightBy` |
| `inspect` | `String.fromInt (w a) ++ "i8"` | `++ "u8"`, and so on (R5) |

A6 at the minimum holds without saying so: `negate -128i8` is `n 128`, which is
`-128`. So does `abs`, a generic function over `negate`.

**Each type's module** is `UInt32.geng`'s pattern at A12's size: `minValue`,
`maxValue`, `toInt` (exact; one name), `fromInt`, `fromIntWrap`,
`fromIntChecked`, and `toFloat` through `Int`. There is no rounding family.
A10 defines float-to-integer from `Float` into four types, and item 5 keeps the
narrow ones to the one crossing through `Int`, so `Math.round` and then
`Int8.fromInt` is the spelling. That is a proposal. A12 does not say, and the
alternative is four more names in each of four modules.

## NI5 · What the survey does not measure

- **Memory density**, per A12: on JavaScript a `UInt8` in an `Array` is a
  number, and only `Bytes` is packed.
- **Speed.** `add` at `Int8` is one wrap more than at `Int`, and a JavaScript
  engine does not notice two shifts next to an `|0`. These types exist for a
  protocol's field, not a loop's counter.
- **`String.toInt8` and friends.** Not in A12 and not proposed: `String.toInt`
  then `Int8.fromIntChecked` is two calls, the way item 5's conversions are.

## NI6 · Questions, each with a leaning

1. **Decoders as well as encoders?** The bug class is the encoders' (§NI2.3),
   and a decoder answering `Int` loses nothing. *Leaning: both, as D342 says.*
   A protocol read and written by one module is `Decode.map` and `Encode` over
   one type, and an asymmetric pair breaks that. The decoder's type also
   states its range, which is what `unsignedInt32` at `UInt32` already does.
   Five stock oracles and a `UInt8.toInt` at every length prefix are the cost,
   stated here so that the choice is made knowing them.
2. **`bytes_get_u8` and `bt_set_u8` stay at `Int`?** They are `core`-private.
   `word16` and `word32` assemble from them in `Int`, and retyping them would
   put a widening in each byte of every wider read. *Leaning: they stay*, and
   the four 8-bit functions wrap or widen at their own boundary.
3. **F3's narrow rows mask rather than crash** (§NI2.4). *Leaning: mask*,
   which is F3's rule and not a new one. A12 item 8's "range check" is reworded
   in the record when it is built.
4. **One `requires` word or two?** `sized-numeric-types` means "a type stock
   does not have", and every `geng-*` target will have all eight types before
   the BEAM writes its table. *Leaning: widen `sized-numeric-types` to cover
   D342's four*, and amend its row in `harness/README.md`, rather than a word
   every target declares alongside it.
5. **No rounding family at the narrow types** (§NI4). *Leaning: none*, per
   A12 item 5's "through `Int` only".

## NI7 · The steps

Each is a checkpoint with its gates and its section below this one.

1. **The suffixes, in both parsers, and the guard.** `Gren.Number` and
   `chompSuffix` gain `i8`, `u8`, `i16` and `u16`. `compiler-common` gains the
   same, and its end-of-number guard refuses a digit. `reject/number-suffix-
   then-digit` pins the guard. Until step 2 the new suffixes parse and name
   types that do not exist yet, so the step lands together with step 2 rather
   than being committed alone.
2. **The four types, the eight primitives, the instances and modules.**
   `Basics` declares the types. The compiler's lists in §NI1 gain their rows,
   with `range` and `converted` in the same commit, since each is silent
   without the other (§NI2.2). F3's four rows and helpers, and `inspect`. The
   corpus: `accept/narrow-integer-widths`, `reject/narrow-literal-out-of-range`,
   `prim-coverage`'s eight rows and `inspect-format`'s four.
3. **`Bytes` retyped, and the cascade.** The eight functions of §NI1's second
   table. Protobuf's runtime, `core-wire`, `gren-toml`, `Proto/Lexer.geng`, the
   fourteen corpus cases (the five of §NI2.3 gaining `sized-numeric-types`), and
   `accept/bytes-narrow-widths`.

A12 estimated two to four days after the brief, "most of it the `Bytes`
cascade and the second parser". Measured, the cascade is about a dozen lines
in four packages and fourteen corpus cases, and the second parser is four
tokens and a guard. Step 2 is the bulk of it, and step 3 is smaller than A12
expected.

---

## NI8 · The types, the primitives and the suffixes — **DONE, 2026-09-18 (D348)**

Gilbert took §NI6's five leanings as they stand, and §NI7's first two steps
landed together as one checkpoint.

**D348 · D342 is built as eight conversion primitives, a canonical `Int`, and
Geng.** `Core.Prim.ConvPrim` gains `I8ToI32 U8ToI32 I16ToI32 U16ToI32`, the
identity on every backend, and `I32ToI8 I32ToU8 I32ToI16 I32ToU16`, the wrap,
**appended** as codes 171–178 after `i32_clz`, so no earlier code moved. They
are the whole of what the four types add to C13's table, and everything else
is Geng. A12 said four, and §NI2.1 explains why it is eight.

What landed, by where it lives:

| where | what |
|---|---|
| `Gren.Number`, `Parse.Number` | *(the suffixes are retired by D359, `expr-annotation.md` §EA12; the parsers now recognize them only to refuse them)* four `Suffix` constructors. `chompSuffix` tries a three-byte suffix and then a two-byte one, and no suffix is a prefix of another, so the order decides nothing |
| `compiler-common` `Compiler/Parse/Number.geng` | the same four tokens, and the end-of-number guard refuses a letter, a digit or `_`, which is `isDirtyEnd`'s set |
| `Type.Class.members` | the four in `Num`, `Integral` and `Bits` |
| `Compile.range` | D63's four ranges |
| `Core.Lower.Literal.int` | an `LInt` at the narrow type, **narrowed** through `Int8`, `Word8`, `Int16` or `Word16`, so `converted`'s `fromInt 200` at `Int8` is `-56` |
| `Canonicalize.Prim`, `Generate.CoreJS.Prim` | the eight types, and `a`, `a << 24 >> 24`, `a & 255`, `a << 16 >> 16`, `a & 65535` |
| `Core.Extern`, `Generate.CoreJS.Extern` | four scalars, each `_Extern_number` then the wrap (§NI2.4) |
| `Reporting.Error.Literal` | at a narrow type, the note says how to write a bit pattern (`255u8`, `-1i8`) where the wider types' note says to use a wider type |
| `core` `Basics.geng` | the four types, and `Num`, `Integral`, `Eq` and `Ord` at each |
| `core` `Bitwise.geng`, `Inspect.geng` | `Bits` and `Inspect` at each |
| `core` `Int8.geng`, `UInt8.geng`, `Int16.geng`, `UInt16.geng` | `minValue`, `maxValue`, `toInt`, `fromInt`, `fromIntWrap`, `fromIntChecked`, `toFloat` |

### NI8.1 · Every result wraps, and §NI4's "no wrap" rows were about values

§NI4's table marks `and`, `or`, `xor`, `complement` at a signed type, a
remainder, an unsigned quotient and both right shifts as needing no wrap. That
is true of the **value** and not of the **type**. The instance's result has to
be an `Int8`, and the wrap primitive is the only way into one. So every
operation ends in the wrap, and on JavaScript an `and` at `UInt8` is `a & b &
255`. What §NI4 describes is what a backend may fold away, and nothing here
depends on one doing so. These types exist for fields, not for loops (§NI5).

### NI8.2 · The guard moved, and patterns had none

The end-of-number guard was in `Number.parser`, and `Compiler/Parse/Pattern.geng`
reads a pattern's number through `Number.zeroOrHigher`, which `parser` wraps.
**A number in a pattern had no guard at all**, so `when x is 42i640 ->` had the
same hole as an expression. The guard is now in `zeroOrHigher`, so both paths
pass through it.

### NI8.3 · The corpus

| case | what it holds |
|---|---|
| `accept/narrow-integer-widths` | 28 rows. Bounds and literals at each width, including hex. Wrapping, `negate`, `abs` and `//` at the minimum, and `^`. A3 and A11 at a signed and an unsigned pair. Shifts at 1, 7, 8, 15 and 16 and at `-1`. The logical operations. A10's three names from `Int` at each type. `toInt` and `toFloat`. `fromInt 200` under a type variable at each type, which is the row for `converted`. `compare` and `Array.sort`. A `UInt8` literal pattern |
| `reject/narrow-literal-out-of-range` | `200i8`, `70000u16` and `-1u8` (A12's three), an unsuffixed `32768` at `Int16`, `0x80i8`, and `256` as a `UInt8` pattern. Six reports |
| `reject/number-suffix-then-digit` | `42i640`, with `"parses": false`, so `fmt.py` fails if the formatter ever reads it again |
| `accept/prim-coverage` | four rows, one per type, reaching all eight primitives |
| `accept/inspect-format` | four rows, at each type's bound |
| `accept/ffi-normalization` | six rows: a wrap at each of the four, a non-number crashing at `UInt8`, and `Array UInt8` wrapping elementwise |

`sized-numeric-types` covers the four (§NI6 question 4), in `run.py`'s comment
and `harness/README.md`'s vocabulary. `Geng.Core.Wire.primCount` is 179,
`wire.py`'s `malformed/no-such-prim` is op 179, and `tests/Core/PrimSpec.hs`
pins 179 entries with codes 171 and 178 at the ends of the new run.
`tests/Type/ClassSpec.hs`'s membership lists gain the four. `cabal test` 393/0.

### NI8.4 · What the gates said

10 of 10 in 1,340 s. `run` 1,044 case-runs: 900 pass, 37 diverge (all known)
and 107 skip. `core-golden` checks 126 items. The three new cases' goldens are
new. `prim-coverage`, `inspect-format` and `ffi-normalization` moved with their
rows. The post-pass goldens of `float-to-integer`, `sized-integer-widths` and
`sized-to-sized-conversions` moved by one name each, `Basics.lt$s3` becoming
`$s4`: `powIntegral` specializes `lt` at the four new types too, so the copies
declared in `Basics` are numbered one later. The wire census counts 213
pre-pass modules and 429 post-pass where it counted 208 and 409, which is the
four modules and the new case. The C spike's finding did not move. `cabal test`
393/0.

## NI9 · `Bytes` at its own widths — **DONE, 2026-09-18 (D349)**

**D349 · The 8- and 16-bit decoders answer, and the encoders take, the type of
their width.** `Bytes.Decode.signedInt8 : Decoder Int8`,
`unsignedInt8 : Decoder UInt8`, `signedInt16 : Endianness -> Decoder Int16`,
`unsignedInt16 : Endianness -> Decoder UInt16`, and the four encoders take the
same types. That is D342 item 6 and §NI6 question 1's leaning, taken.
`bytes_get_u8` and `bt_set_u8` stay at `Int` (question 2): an encoder widens at
its entry, a decoder wraps at its exit, and `word16` and `word32` assemble in
`Int` as before. The signed decoders' `shr (shl b 24) 24` is gone, and the type's
wrap is the sign extension now.

**The cascade, as §NI2.3 measured it**:

| where | change |
|---|---|
| `packages/protobuf` `Protobuf/Wire.geng` | the varint reader maps `UInt8.toInt`. The three varint writers call `UInt8.fromIntWrap` on a value already masked to seven bits and a flag |
| `packages/protobuf` `Protobuf/Decode.geng` | `toInts` maps `UInt8.toInt` |
| `packages/core-wire` `Geng/Core/Wire.geng` | the varint reader maps `UInt8.toInt` |
| the fork's `src/Proto/Lexer.geng` | a string literal's escape bytes, each already checked to be at most 255, go through `UInt8.fromIntWrap` |
| `gren-toml` | **nothing**: `startsWithBom` compares each byte with a literal, and the literal takes the byte's type |
| `core`'s `tests/src/Test/Bytes.geng` | the fuzzer's `Int` in `-128..127` goes through `Int8.fromIntWrap` |

`core`'s `integration_tests/` is upstream's stock `gren.json` application, which
no gate builds and which cannot read `core`'s `.geng` sources. It still says
`Decoder Int` and is left as upstream wrote it.

**Fourteen corpus cases** moved as §NI2.3 listed them. An input helper takes
`Array UInt8` where its arguments are literal lists, as in
`bytes-decode-fail`, `bytes-decode-reason`, `bytes-tostring-bom`,
`bytes-eq-inspect` and `bytes-unsigned-int32`. The protobuf cases pass `Array
Int` byte lists in a dozen places, so their one helper converts with
`UInt8.fromIntWrap`. A byte that is a count or is printed goes through
`UInt8.toInt`, which is the idiom §NI2.3 priced, at the four length prefixes it
counted.

Two expectations moved, and each is the new type showing through `inspect`:

- `bytes-decode-reason`'s `a success` is `Ok 7u16` where it was `Ok 7`.
- `bytes-widths`' nine out-of-range encoder rows (`signedInt8 128`,
  `unsignedInt16 BE 70000` and the rest) cannot be written at the new types.
  They are `Encode.signedInt8 (Int8.fromIntWrap 128)` and so on, with the same
  bytes. The row names say `fromIntWrap`, because the wrap is now the
  program's.

`bytes-unsigned-int32` shows its bytes as `Int`s again through `UInt8.toInt`,
since what it pins is the `UInt32` and not the bytes' type.

**Five cases no longer run on stock**: `bytes-decode-fail`,
`bytes-decode-slice-bounds`, `bytes-flatten-slices`, `bytes-tostring-bom` and
`core-crypto`. Each now requires `sized-numeric-types`. The first four are the
evidence for `core#152`, `core#154`, `core#137` and `core#155`. Their
`divergence.txt` records stay, each with a dated line saying it is the last
measurement against stock and that the upstream report is where the defect is
followed. `run.py` does not call a skipped target's record stale, which was
checked.

`accept/bytes-narrow-widths` is new, with nine rows. `bytes-widths` already
round-trips every width in both byte orders, so this case covers what it
does not. Each type comes through `inspect` with its suffix. A value decoded
at a width is written back by that width's encoder with nothing in between.
The signed reads get their sign from the wrap. Every bound is encoded, and a
length byte goes through `UInt8.toInt` into `Decode.string`.

**What the gates said.** 10 of 10 in 1,352 s. `run` 1,050 case-runs: 904
pass, 33 diverge and 113 skip, where §NI8 had 37 and 107. The four stock
divergences above are skips now, and so are `core-crypto` on stock and the
new case's stock run. `core-golden` checks 127 items, and only the fourteen
cases and the dependency hashes that `Bytes` implies moved. `suites` holds
`core` at 731 passed, so the retyped fuzz test in `Test/Bytes.geng` passes.
