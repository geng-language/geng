// The JavaScript the JS backend emits for each primitive, run over a list of
// edge values (`harness/beam-prim-diff/README.md`, `docs/m2-beam.md` §BM19.5).
//
// Each expression here is transcribed from
// `compiler/src/Generate/CoreJS/Prim.hs` — the `int32`, `uint32`, `bigint` and
// `float` tables — with the argument names the primitive's arity gives it. A
// transcription that drifts is the defect this is here to find, so the
// transcription is one line per primitive and nothing is shared between two of
// them.
//
// Output: one row per line, `name <TAB> arg[|arg…] <TAB> result`, values
// tagged by the README's table.

const rows = [];

const i = (n) => "i" + (typeof n === "bigint" ? n.toString() : String(n));
const b = (x) => (x ? "b1" : "b0");

// A `Float` travels as its double's bit pattern, because a float printed by
// two languages is two spellings of one number and this differential is about
// the number. A NaN is canonicalized to the quiet pattern: A1 gives Geng one
// NaN and the BEAM has no way to carry a payload through `nan` anyway.
const fbuf = new DataView(new ArrayBuffer(8));
function f(x) {
  if (Number.isNaN(x)) return "f" + "7ff8000000000000";
  fbuf.setFloat64(0, x);
  return "f" + (fbuf.getBigUint64(0) + 0x10000000000000000n).toString(16).slice(1);
}

// A `String` travels as the hex of its UTF-8 bytes, which is what it is on
// the BEAM (§Z2) and what `TextEncoder` makes of it in JavaScript.
const utf8 = new TextEncoder();
function s(x) {
  return "s" + Array.from(utf8.encode(x), (c) => c.toString(16).padStart(2, "0")).join("");
}

function row(name, args, value) {
  rows.push(name + "\t" + args.join("|") + "\t" + value);
}

// ---------------------------------------------------------------------------
// IntOp — the four widths.
//
// The value lists are the boundaries A6 is about (each width's minimum and
// maximum, and the neighbours of each), the values that make a product pass
// 2^53, and a few ordinary numbers so that a primitive which is *only* right
// at the edges fails too.

const I32 = [
  0, 1, -1, 2, -2, 7, -7, 255, -255, 65535, -65536,
  2147483647, -2147483648, 2147483646, -2147483647,
  123456789, -123456789, 1073741824, -1073741823,
];
const U32 = I32.map((x) => x >>> 0);
const SH32 = [0, 1, 7, 15, 16, 30, 31];

const I64 = I32.map(BigInt).concat([
  9223372036854775807n, -9223372036854775808n,
  9223372036854775806n, -9223372036854775807n,
  4294967295n, 4294967296n, -4294967296n, 1234567890123456789n,
]);
const U64 = I64.map((x) => BigInt.asUintN(64, x));
const SH64 = [0, 1, 7, 31, 32, 33, 62, 63];

const asIntN = (x) => BigInt.asIntN(64, x);
const asUintN = (x) => BigInt.asUintN(64, x);

for (const a of I32) {
  row("i32_neg", [i(a)], i((-a) | 0));
  row("i32_not", [i(a)], i(~a));
  row("i32_clz", [i(a)], i(Math.clz32(a)));
  for (const s of SH32) {
    row("i32_shl", [i(a), i(s)], i(a << s));
    row("i32_shr", [i(a), i(s)], i(a >> s));
    row("i32_ushr", [i(a), i(s)], i((a >>> s) | 0));
  }
  for (const c of I32) {
    row("i32_add", [i(a), i(c)], i((a + c) | 0));
    row("i32_sub", [i(a), i(c)], i((a - c) | 0));
    row("i32_mul", [i(a), i(c)], i(Math.imul(a, c)));
    row("i32_eq", [i(a), i(c)], b(a === c));
    row("i32_lt", [i(a), i(c)], b(a < c));
    row("i32_and", [i(a), i(c)], i(a & c));
    row("i32_or", [i(a), i(c)], i(a | c));
    row("i32_xor", [i(a), i(c)], i(a ^ c));
    // A3 keeps a zero divisor out of the primitive, so neither side has an
    // answer for it and neither is asked.
    if (c !== 0) {
      row("i32_div", [i(a), i(c)], i((a / c) | 0));
      row("i32_rem", [i(a), i(c)], i((a % c) | 0));
    }
  }
}

for (const a of U32) {
  row("u32_neg", [i(a)], i((-a) >>> 0));
  row("u32_not", [i(a)], i(~a >>> 0));
  for (const s of SH32) {
    row("u32_shl", [i(a), i(s)], i((a << s) >>> 0));
    row("u32_ushr", [i(a), i(s)], i(a >>> s));
  }
  for (const c of U32) {
    row("u32_add", [i(a), i(c)], i((a + c) >>> 0));
    row("u32_sub", [i(a), i(c)], i((a - c) >>> 0));
    row("u32_mul", [i(a), i(c)], i(Math.imul(a, c) >>> 0));
    row("u32_eq", [i(a), i(c)], b(a === c));
    row("u32_lt", [i(a), i(c)], b(a < c));
    row("u32_and", [i(a), i(c)], i((a & c) >>> 0));
    row("u32_or", [i(a), i(c)], i((a | c) >>> 0));
    row("u32_xor", [i(a), i(c)], i((a ^ c) >>> 0));
    if (c !== 0) {
      row("u32_div", [i(a), i(c)], i((a / c) >>> 0));
      row("u32_rem", [i(a), i(c)], i(a % c));
    }
  }
}

for (const a of I64) {
  row("i64_neg", [i(a)], i(asIntN(-a)));
  row("i64_not", [i(a)], i(~a));
  for (const s of SH64) {
    row("i64_shl", [i(a), i(s)], i(asIntN(a << BigInt(s))));
    row("i64_shr", [i(a), i(s)], i(a >> BigInt(s)));
    row("i64_ushr", [i(a), i(s)], i(asIntN(asUintN(a) >> BigInt(s))));
  }
  for (const c of I64) {
    row("i64_add", [i(a), i(c)], i(asIntN(a + c)));
    row("i64_sub", [i(a), i(c)], i(asIntN(a - c)));
    row("i64_mul", [i(a), i(c)], i(asIntN(a * c)));
    row("i64_eq", [i(a), i(c)], b(a === c));
    row("i64_lt", [i(a), i(c)], b(a < c));
    row("i64_and", [i(a), i(c)], i(a & c));
    row("i64_or", [i(a), i(c)], i(a | c));
    row("i64_xor", [i(a), i(c)], i(a ^ c));
    if (c !== 0n) {
      row("i64_div", [i(a), i(c)], i(asIntN(a / c)));
      row("i64_rem", [i(a), i(c)], i(a % c));
    }
  }
}

for (const a of U64) {
  row("u64_neg", [i(a)], i(asUintN(-a)));
  row("u64_not", [i(a)], i(asUintN(~a)));
  for (const s of SH64) {
    row("u64_shl", [i(a), i(s)], i(asUintN(a << BigInt(s))));
    row("u64_ushr", [i(a), i(s)], i(a >> BigInt(s)));
  }
  for (const c of U64) {
    row("u64_add", [i(a), i(c)], i(asUintN(a + c)));
    row("u64_sub", [i(a), i(c)], i(asUintN(a - c)));
    row("u64_mul", [i(a), i(c)], i(asUintN(a * c)));
    row("u64_eq", [i(a), i(c)], b(a === c));
    row("u64_lt", [i(a), i(c)], b(a < c));
    row("u64_and", [i(a), i(c)], i(a & c));
    row("u64_or", [i(a), i(c)], i(a | c));
    row("u64_xor", [i(a), i(c)], i(a ^ c));
    if (c !== 0n) {
      row("u64_div", [i(a), i(c)], i(asUintN(a / c)));
      row("u64_rem", [i(a), i(c)], i(a % c));
    }
  }
}

// ---------------------------------------------------------------------------
// FloatOp — both widths.
//
// A `Float` is a JavaScript number and needs nothing, which is the whole
// reason this half is worth running: on the BEAM it is A1's tagged union and
// every one of these is a `try` and a table of sentinels. The value list is
// IEEE's own boundaries — both zeros, both infinities, NaN, the largest and
// smallest finite doubles, the smallest subnormal, the single-precision
// boundary, and 2^53 where a double stops counting by ones.

const F64 = [
  0, -0, 1, -1, 2, -2, 0.5, -0.5, 3.5, -3.5, 0.1, 1 / 3,
  1e308, -1e308, 1.7976931348623157e308, -1.7976931348623157e308,
  5e-324, -5e-324, 1e-300, 2.2250738585072014e-308,
  9007199254740992, 9007199254740994, -9007199254740992,
  3.4028234663852886e38, 1e39, -3.4028234663852886e38, 1.401298464324817e-45,
  NaN, Infinity, -Infinity,
];

// A `Float32` is a number that has been through `Math.fround` (A8), so the
// value list for that half is this one rounded — a Geng program cannot hold a
// `Float32` that is not.
const F32 = F64.map(Math.fround);

const fround = Math.fround;

for (const a of F64) {
  row("f64_neg", [f(a)], f(-a));
  row("f64_abs", [f(a)], f(Math.abs(a)));
  row("f64_sqrt", [f(a)], f(Math.sqrt(a)));
  row("f64_floor", [f(a)], f(Math.floor(a)));
  row("f64_ceil", [f(a)], f(Math.ceil(a)));
  row("f64_trunc", [f(a)], f(Math.trunc(a)));
  row("f64_isnan", [f(a)], b(a !== a));
  row("f64_isinf", [f(a)], b(a === Infinity || a === -Infinity));
  for (const c of F64) {
    row("f64_add", [f(a), f(c)], f(a + c));
    row("f64_sub", [f(a), f(c)], f(a - c));
    row("f64_mul", [f(a), f(c)], f(a * c));
    row("f64_div", [f(a), f(c)], f(a / c));
    row("f64_eq", [f(a), f(c)], b(a === c));
    row("f64_lt", [f(a), f(c)], b(a < c));
  }
}

for (const a of F32) {
  row("f32_neg", [f(a)], f(-a));
  row("f32_abs", [f(a)], f(Math.abs(a)));
  row("f32_sqrt", [f(a)], f(fround(Math.sqrt(a))));
  row("f32_floor", [f(a)], f(Math.floor(a)));
  row("f32_ceil", [f(a)], f(Math.ceil(a)));
  row("f32_trunc", [f(a)], f(Math.trunc(a)));
  row("f32_isnan", [f(a)], b(a !== a));
  row("f32_isinf", [f(a)], b(a === Infinity || a === -Infinity));
  for (const c of F32) {
    row("f32_add", [f(a), f(c)], f(fround(a + c)));
    row("f32_sub", [f(a), f(c)], f(fround(a - c)));
    row("f32_mul", [f(a), f(c)], f(fround(a * c)));
    row("f32_div", [f(a), f(c)], f(fround(a / c)));
    row("f32_eq", [f(a), f(c)], b(a === c));
    row("f32_lt", [f(a), f(c)], b(a < c));
  }
}

// ---------------------------------------------------------------------------
// ConvOp — A10's raw conversions, A9's bits, D348's narrow widths, D210's
// decimal.
//
// Most of these are nothing at all on the BEAM and a `BigInt` call in
// JavaScript, so the values that matter are the ones where a 64-bit integer
// stops fitting in a double and the ones on a width's boundary.

const NARROW = [0, 1, -1, 127, -128, 128, 255, 256, 32767, -32768, 32768, 65535, 65536,
  -1, 2147483647, -2147483648, 1000000, -1000000];

for (const a of I32) {
  row("i32_to_i64", [i(a)], i(BigInt(a)));
  row("i32_as_u32", [i(a)], i(a >>> 0));
  row("i32_to_f64", [i(a)], f(a));
  row("char_to_i32", [i(Math.abs(a) % 1114112)], i(Math.abs(a) % 1114112));
  row("i32_to_char", [i(Math.abs(a) % 1114112)], i(Math.abs(a) % 1114112));
}
for (const a of NARROW) {
  row("i32_to_i8", [i(a)], i((a << 24) >> 24));
  row("i32_to_u8", [i(a)], i(a & 255));
  row("i32_to_i16", [i(a)], i((a << 16) >> 16));
  row("i32_to_u16", [i(a)], i(a & 65535));
}
// The four widenings take a value that is already in their width, which is
// what a `Int8`/`UInt8`/`Int16`/`UInt16` is on both backends.
for (const a of NARROW) {
  row("i8_to_i32", [i((a << 24) >> 24)], i((a << 24) >> 24));
  row("u8_to_i32", [i(a & 255)], i(a & 255));
  row("i16_to_i32", [i((a << 16) >> 16)], i((a << 16) >> 16));
  row("u16_to_i32", [i(a & 65535)], i(a & 65535));
}
for (const a of U32) {
  row("u32_to_i64", [i(a)], i(BigInt(a)));
  row("u32_to_u64", [i(a)], i(BigInt(a)));
  row("u32_as_i32", [i(a)], i(a | 0));
}
for (const a of I64) {
  row("i64_to_i32", [i(a)], i(Number(BigInt.asIntN(32, a))));
  row("i64_as_u64", [i(a)], i(asUintN(a)));
  row("i64_to_f64", [i(a)], f(Number(a)));
}
for (const a of U64) {
  row("u64_to_u32", [i(a)], i(Number(BigInt.asUintN(32, a))));
  row("u64_as_i64", [i(a)], i(asIntN(a)));
  row("u64_to_f64", [i(a)], f(Number(a)));
}

// A9's bit reinterpretations, and the two truncations. The truncations have
// `finite and in range` as their precondition, so the values are the ones a
// program can actually hand them.
const TRUNC32 = [0, -0, 1.9, -1.9, 0.5, -0.5, 2147483647.0, -2147483648.0, 1e9, -1e9];
const TRUNC64 = TRUNC32.concat([9.007199254740992e15, -9.007199254740992e15, 1e18, -1e18]);
for (const a of TRUNC32) row("f64_to_i32_trunc", [f(a)], i(a | 0));
for (const a of TRUNC64) row("f64_to_i64_trunc", [f(a)], i(BigInt(Math.trunc(a))));

const fbits = new DataView(new ArrayBuffer(8));
for (const a of F64) {
  fbits.setFloat64(0, a);
  row("f64_bits", [f(a)], i(fbits.getBigUint64(0)));
  row("f64_from_bits", [i(fbits.getBigUint64(0))], f(a));
}
for (const a of F32) {
  fbits.setFloat32(0, a);
  row("f32_bits", [f(a)], i(fbits.getUint32(0)));
  row("f32_from_bits", [i(fbits.getUint32(0))], f(a));
  row("f32_to_f64", [f(a)], f(a));
}
for (const a of F64) row("f64_to_f32", [f(a)], f(fround(a)));

// D210's decimal. The precondition is R5's grammar, which `String.toFloat`
// checks in Geng: an optional sign, then `Infinity`, or digits with an
// optional point and fraction — either side may be empty but not both — then
// an optional exponent. Every shape below is one `String.toFloat` accepts and
// `erlang:binary_to_float/1` does not.
const DECIMALS = [
  "0", "1", "-1", "+1", "1.", ".5", "-.5", "+.5", "5.", "-5.",
  "0.0", "-0.0", "1.5", "-1.5", "3.141592653589793",
  "1e5", "1E5", "1e+5", "1e-5", "1.5e10", "-1.5e-10", "1.0e007",
  "0.1", "0.2", "0.30000000000000004",
  "1.7976931348623157e308", "-1.7976931348623157e308",
  "5e-324", "2e-324", "-5e-324",
  "1e400", "-1e400", "1e-400", "-1e-400", "0.0e400",
  "Infinity", "+Infinity", "-Infinity",
  "9007199254740993", "123456789012345678901234567890",
  "0.000000000000000000000000001",
];
for (const d of DECIMALS) row("f64_from_decimal", [s(d)], f(Number(d)));

process.stdout.write(rows.join("\n") + "\n");
