// The JavaScript the JS backend emits for each primitive, run over a list of
// edge values (`harness/beam-prim-diff/README.md`, `docs/m2-beam.md` §BM19.5).
//
//     node gen.js PRIM-JS.tsv
//
// The numeric groups (integers at the four widths, `BigInt`, both floats and
// the conversions) are not transcribed: `PRIM-JS.tsv` is what the compiler
// writes under `GENG_DUMP_PRIM_JS`, each primitive's expression exactly as
// `Generate/CoreJS/Prim.hs` emits it and the helpers those call, and each row
// evaluates it (geng-lang review-2026-11-21 §8.4). The other groups' rows
// state the answer the primitive's specification gives.
//
// Output: one row per line, `name <TAB> arg[|arg…] <TAB> result`, values
// tagged by the README's table.

const fs = require("fs");

// `P.name(args…)`: the compiler's expression for the primitive `name`, its
// arguments `a0`, `a1` and on, with the helpers it calls in scope.
const P = (() => {
  if (process.argv.length < 3) {
    process.stderr.write("usage: node gen.js PRIM-JS.tsv (GENG_DUMP_PRIM_JS's file)\n");
    process.exit(2);
  }
  const [table, helpers] = fs.readFileSync(process.argv[2], "utf8").split("== helpers\n");
  const entries = table
    .split("\n")
    .filter((line) => line !== "")
    .map((line) => {
      const [name, arity, expr] = line.split("\t");
      const params = Array.from({ length: Number(arity) }, (_, k) => "a" + k);
      return `${JSON.stringify(name)}: function (${params.join(", ")}) { return ${expr}; }`;
    });
  return new Function(`${helpers}\nreturn {\n${entries.join(",\n")}\n};`)();
})();

// A row naming a primitive the compiler did not write is a disagreement too.
const asked = new Set();
const PP = new Proxy(P, {
  get(target, name) {
    asked.add(name);
    if (!(name in target)) throw new Error("no JavaScript for " + String(name) + " in " + process.argv[2]);
    return target[name];
  },
});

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

// An `Array` travels as its elements, already tagged, between braces. On the
// BEAM it is a flat tuple (C7).
function A(elems) {
  return "A" + elems.join(";");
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
  row("i32_neg", [i(a)], i(PP.i32_neg(a)));
  row("i32_not", [i(a)], i(PP.i32_not(a)));
  row("i32_clz", [i(a)], i(PP.i32_clz(a)));
  row("i32_popcnt", [i(a)], i(PP.i32_popcnt(a)));
  for (const s of SH32) {
    row("i32_shl", [i(a), i(s)], i(PP.i32_shl(a, s)));
    row("i32_shr", [i(a), i(s)], i(PP.i32_shr(a, s)));
    row("i32_ushr", [i(a), i(s)], i(PP.i32_ushr(a, s)));
  }
  for (const c of I32) {
    row("i32_add", [i(a), i(c)], i(PP.i32_add(a, c)));
    row("i32_sub", [i(a), i(c)], i(PP.i32_sub(a, c)));
    row("i32_mul", [i(a), i(c)], i(PP.i32_mul(a, c)));
    row("i32_eq", [i(a), i(c)], b(PP.i32_eq(a, c)));
    row("i32_lt", [i(a), i(c)], b(PP.i32_lt(a, c)));
    row("i32_and", [i(a), i(c)], i(PP.i32_and(a, c)));
    row("i32_or", [i(a), i(c)], i(PP.i32_or(a, c)));
    row("i32_xor", [i(a), i(c)], i(PP.i32_xor(a, c)));
    // A3 keeps a zero divisor out of the primitive, so neither side has an
    // answer for it and neither is asked.
    if (c !== 0) {
      row("i32_div", [i(a), i(c)], i(PP.i32_div(a, c)));
      row("i32_rem", [i(a), i(c)], i(PP.i32_rem(a, c)));
    }
  }
}

for (const a of U32) {
  row("u32_neg", [i(a)], i(PP.u32_neg(a)));
  row("u32_not", [i(a)], i(PP.u32_not(a)));
  row("u32_popcnt", [i(a)], i(PP.u32_popcnt(a)));
  for (const s of SH32) {
    row("u32_shl", [i(a), i(s)], i(PP.u32_shl(a, s)));
    row("u32_ushr", [i(a), i(s)], i(PP.u32_ushr(a, s)));
  }
  for (const c of U32) {
    row("u32_add", [i(a), i(c)], i(PP.u32_add(a, c)));
    row("u32_sub", [i(a), i(c)], i(PP.u32_sub(a, c)));
    row("u32_mul", [i(a), i(c)], i(PP.u32_mul(a, c)));
    row("u32_eq", [i(a), i(c)], b(PP.u32_eq(a, c)));
    row("u32_lt", [i(a), i(c)], b(PP.u32_lt(a, c)));
    row("u32_and", [i(a), i(c)], i(PP.u32_and(a, c)));
    row("u32_or", [i(a), i(c)], i(PP.u32_or(a, c)));
    row("u32_xor", [i(a), i(c)], i(PP.u32_xor(a, c)));
    if (c !== 0) {
      row("u32_div", [i(a), i(c)], i(PP.u32_div(a, c)));
      row("u32_rem", [i(a), i(c)], i(PP.u32_rem(a, c)));
    }
  }
}

for (const a of I64) {
  row("i64_neg", [i(a)], i(PP.i64_neg(a)));
  row("i64_not", [i(a)], i(PP.i64_not(a)));
  row("i64_popcnt", [i(a)], i(PP.i64_popcnt(a)));
  for (const s of SH64) {
    row("i64_shl", [i(a), i(s)], i(PP.i64_shl(a, s)));
    row("i64_shr", [i(a), i(s)], i(PP.i64_shr(a, s)));
    row("i64_ushr", [i(a), i(s)], i(PP.i64_ushr(a, s)));
  }
  for (const c of I64) {
    row("i64_add", [i(a), i(c)], i(PP.i64_add(a, c)));
    row("i64_sub", [i(a), i(c)], i(PP.i64_sub(a, c)));
    row("i64_mul", [i(a), i(c)], i(PP.i64_mul(a, c)));
    row("i64_eq", [i(a), i(c)], b(PP.i64_eq(a, c)));
    row("i64_lt", [i(a), i(c)], b(PP.i64_lt(a, c)));
    row("i64_and", [i(a), i(c)], i(PP.i64_and(a, c)));
    row("i64_or", [i(a), i(c)], i(PP.i64_or(a, c)));
    row("i64_xor", [i(a), i(c)], i(PP.i64_xor(a, c)));
    if (c !== 0n) {
      row("i64_div", [i(a), i(c)], i(PP.i64_div(a, c)));
      row("i64_rem", [i(a), i(c)], i(PP.i64_rem(a, c)));
    }
  }
}

for (const a of U64) {
  row("u64_neg", [i(a)], i(PP.u64_neg(a)));
  row("u64_not", [i(a)], i(PP.u64_not(a)));
  row("u64_popcnt", [i(a)], i(PP.u64_popcnt(a)));
  for (const s of SH64) {
    row("u64_shl", [i(a), i(s)], i(PP.u64_shl(a, s)));
    row("u64_ushr", [i(a), i(s)], i(PP.u64_ushr(a, s)));
  }
  for (const c of U64) {
    row("u64_add", [i(a), i(c)], i(PP.u64_add(a, c)));
    row("u64_sub", [i(a), i(c)], i(PP.u64_sub(a, c)));
    row("u64_mul", [i(a), i(c)], i(PP.u64_mul(a, c)));
    row("u64_eq", [i(a), i(c)], b(PP.u64_eq(a, c)));
    row("u64_lt", [i(a), i(c)], b(PP.u64_lt(a, c)));
    row("u64_and", [i(a), i(c)], i(PP.u64_and(a, c)));
    row("u64_or", [i(a), i(c)], i(PP.u64_or(a, c)));
    row("u64_xor", [i(a), i(c)], i(PP.u64_xor(a, c)));
    if (c !== 0n) {
      row("u64_div", [i(a), i(c)], i(PP.u64_div(a, c)));
      row("u64_rem", [i(a), i(c)], i(PP.u64_rem(a, c)));
    }
  }
}

// ---------------------------------------------------------------------------
// BigOp — geng-lang m4-refine-wrap.md Dgmk30. A `BigInt` is JavaScript's own,
// so each row is the operator with no wrap: the 64-bit values and their
// neighbours past either end, limb and word boundaries, and values of two to
// seven words on both sides of zero.

const BIG = I64.concat([
  18446744073709551616n, -18446744073709551616n, 18446744073709551615n,
  (1n << 96n) + 12345n, -(1n << 128n) + 1n, (1n << 200n) - 1n,
  3n ** 50n, -(7n ** 40n), (1n << 64n) * 3n + 1n,
]);
const SHBIG = [0, 1, 31, 32, 33, 63, 64, 65, 100, 200];

for (const a of I32) row("i32_to_big", [i(a)], i(PP.i32_to_big(a)));
for (const a of I64) row("i64_to_big", [i(a)], i(PP.i64_to_big(a)));
for (const a of BIG) {
  row("big_neg", [i(a)], i(PP.big_neg(a)));
  row("big_to_i64", [i(a)], i(PP.big_to_i64(a)));
  for (const s of SHBIG) {
    row("big_shl", [i(a), i(s)], i(PP.big_shl(a, s)));
    row("big_shr", [i(a), i(s)], i(PP.big_shr(a, s)));
  }
  for (const c of BIG) {
    row("big_add", [i(a), i(c)], i(PP.big_add(a, c)));
    row("big_sub", [i(a), i(c)], i(PP.big_sub(a, c)));
    row("big_mul", [i(a), i(c)], i(PP.big_mul(a, c)));
    row("big_eq", [i(a), i(c)], b(PP.big_eq(a, c)));
    row("big_lt", [i(a), i(c)], b(PP.big_lt(a, c)));
    row("big_and", [i(a), i(c)], i(PP.big_and(a, c)));
    row("big_or", [i(a), i(c)], i(PP.big_or(a, c)));
    row("big_xor", [i(a), i(c)], i(PP.big_xor(a, c)));
    if (c !== 0n) {
      row("big_quot", [i(a), i(c)], i(PP.big_quot(a, c)));
      row("big_rem", [i(a), i(c)], i(PP.big_rem(a, c)));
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
  row("f64_neg", [f(a)], f(PP.f64_neg(a)));
  row("f64_abs", [f(a)], f(PP.f64_abs(a)));
  row("f64_sqrt", [f(a)], f(PP.f64_sqrt(a)));
  row("f64_floor", [f(a)], f(PP.f64_floor(a)));
  row("f64_ceil", [f(a)], f(PP.f64_ceil(a)));
  row("f64_trunc", [f(a)], f(PP.f64_trunc(a)));
  row("f64_isnan", [f(a)], b(PP.f64_isnan(a)));
  row("f64_isinf", [f(a)], b(PP.f64_isinf(a)));
  for (const c of F64) {
    row("f64_add", [f(a), f(c)], f(PP.f64_add(a, c)));
    row("f64_sub", [f(a), f(c)], f(PP.f64_sub(a, c)));
    row("f64_mul", [f(a), f(c)], f(PP.f64_mul(a, c)));
    row("f64_div", [f(a), f(c)], f(PP.f64_div(a, c)));
    row("f64_eq", [f(a), f(c)], b(PP.f64_eq(a, c)));
    row("f64_lt", [f(a), f(c)], b(PP.f64_lt(a, c)));
  }
}

for (const a of F32) {
  row("f32_neg", [f(a)], f(PP.f32_neg(a)));
  row("f32_abs", [f(a)], f(PP.f32_abs(a)));
  row("f32_sqrt", [f(a)], f(PP.f32_sqrt(a)));
  row("f32_floor", [f(a)], f(PP.f32_floor(a)));
  row("f32_ceil", [f(a)], f(PP.f32_ceil(a)));
  row("f32_trunc", [f(a)], f(PP.f32_trunc(a)));
  row("f32_isnan", [f(a)], b(PP.f32_isnan(a)));
  row("f32_isinf", [f(a)], b(PP.f32_isinf(a)));
  for (const c of F32) {
    row("f32_add", [f(a), f(c)], f(PP.f32_add(a, c)));
    row("f32_sub", [f(a), f(c)], f(PP.f32_sub(a, c)));
    row("f32_mul", [f(a), f(c)], f(PP.f32_mul(a, c)));
    row("f32_div", [f(a), f(c)], f(PP.f32_div(a, c)));
    row("f32_eq", [f(a), f(c)], b(PP.f32_eq(a, c)));
    row("f32_lt", [f(a), f(c)], b(PP.f32_lt(a, c)));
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
  row("i32_to_i64", [i(a)], i(PP.i32_to_i64(a)));
  row("i32_as_u32", [i(a)], i(PP.i32_as_u32(a)));
  row("i32_to_f64", [i(a)], f(PP.i32_to_f64(a)));
  row("char_to_i32", [i(Math.abs(a) % 1114112)], i(PP.char_to_i32(Math.abs(a) % 1114112)));
  row("i32_to_char", [i(Math.abs(a) % 1114112)], i(PP.i32_to_char(Math.abs(a) % 1114112)));
}
for (const a of NARROW) {
  row("i32_to_i8", [i(a)], i(PP.i32_to_i8(a)));
  row("i32_to_u8", [i(a)], i(PP.i32_to_u8(a)));
  row("i32_to_i16", [i(a)], i(PP.i32_to_i16(a)));
  row("i32_to_u16", [i(a)], i(PP.i32_to_u16(a)));
}
// The four widenings take a value that is already in their width, which is
// what a `Int8`/`UInt8`/`Int16`/`UInt16` is on both backends.
for (const a of NARROW) {
  row("i8_to_i32", [i((a << 24) >> 24)], i(PP.i8_to_i32((a << 24) >> 24)));
  row("u8_to_i32", [i(a & 255)], i(PP.u8_to_i32(a & 255)));
  row("i16_to_i32", [i((a << 16) >> 16)], i(PP.i16_to_i32((a << 16) >> 16)));
  row("u16_to_i32", [i(a & 65535)], i(PP.u16_to_i32(a & 65535)));
}
for (const a of U32) {
  row("u32_to_i64", [i(a)], i(PP.u32_to_i64(a)));
  row("u32_to_u64", [i(a)], i(PP.u32_to_u64(a)));
  row("u32_as_i32", [i(a)], i(PP.u32_as_i32(a)));
}
for (const a of I64) {
  row("i64_to_i32", [i(a)], i(PP.i64_to_i32(a)));
  row("i64_as_u64", [i(a)], i(PP.i64_as_u64(a)));
  row("i64_to_f64", [i(a)], f(PP.i64_to_f64(a)));
}
for (const a of U64) {
  row("u64_to_u32", [i(a)], i(PP.u64_to_u32(a)));
  row("u64_as_i64", [i(a)], i(PP.u64_as_i64(a)));
  row("u64_to_f64", [i(a)], f(PP.u64_to_f64(a)));
}

// A9's bit reinterpretations, and the two truncations. The truncations have
// `finite and in range` as their precondition, so the values are the ones a
// program can actually hand them.
const TRUNC32 = [0, -0, 1.9, -1.9, 0.5, -0.5, 2147483647.0, -2147483648.0, 1e9, -1e9];
const TRUNC64 = TRUNC32.concat([9.007199254740992e15, -9.007199254740992e15, 1e18, -1e18]);
for (const a of TRUNC32) row("f64_to_i32_trunc", [f(a)], i(PP.f64_to_i32_trunc(a)));
for (const a of TRUNC64) row("f64_to_i64_trunc", [f(a)], i(PP.f64_to_i64_trunc(a)));

const fbits = new DataView(new ArrayBuffer(8));
for (const a of F64) {
  fbits.setFloat64(0, a);
  row("f64_bits", [f(a)], i(PP.f64_bits(a)));
  row("f64_from_bits", [i(fbits.getBigUint64(0))], f(PP.f64_from_bits(fbits.getBigUint64(0))));
}
for (const a of F32) {
  fbits.setFloat32(0, a);
  row("f32_bits", [f(a)], i(PP.f32_bits(a)));
  row("f32_from_bits", [i(fbits.getUint32(0))], f(PP.f32_from_bits(fbits.getUint32(0))));
  row("f32_to_f64", [f(a)], f(PP.f32_to_f64(a)));
}
for (const a of F64) row("f64_to_f32", [f(a)], f(PP.f64_to_f32(a)));

// D391's words: `bitsHelpers`' `_Float_highWord`, `_Float_lowWord` and
// `_Float_fromWords`, over an `Int32Array` on the shared buffer and the high
// word's index asked of the byte order. The pairs read back include the three
// sentinels' patterns and a NaN with a payload, which the BEAM answers `nan`.
const wf64 = new Float64Array(1);
const wi32 = new Int32Array(wf64.buffer);
const whi = new Uint8Array(new Uint16Array([1]).buffer)[0];
for (const a of F64) {
  wf64[0] = a;
  row("f64_high_word", [f(a)], i(PP.f64_high_word(a)));
  row("f64_low_word", [f(a)], i(PP.f64_low_word(a)));
  const [h, l] = [wi32[whi], wi32[1 - whi]];
  wi32[whi] = h; wi32[1 - whi] = l;
  row("f64_from_words", [i(h), i(l)], f(PP.f64_from_words(h, l)));
}
for (const [h, l] of [[0x7ff00000, 0], [-1048576, 0], [0x7ff80000, 0], [0x7ff00000, 1], [-1, -1], [0, 1], [-2147483648, 0]]) {
  wi32[whi] = h; wi32[1 - whi] = l;
  row("f64_from_words", [i(h), i(l)], f(PP.f64_from_words(h, l)));
}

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
for (const d of DECIMALS) row("f64_from_decimal", [s(d)], f(PP.f64_from_decimal(d)));

// ---------------------------------------------------------------------------
// StrOp — the ten whose answer is not an offset.
//
// **Eight of the eighteen are not here, and cannot be.** §Z3 makes a
// `str_` offset *opaque*: a UTF-16 code unit offset on JavaScript and a UTF-8
// byte offset on the BEAM, so `str_end`, `str_slice`, `str_find`,
// `str_find_last`, `str_offset_to_index`, `str_next`, `str_prev` and
// `str_char_at` answer, or take, a different number on the two backends by
// design. Comparing them here would mean writing the conversion, which is
// writing the primitive a second time.
//
// What pins those eight is `geng_prim_rules`, which states each one's byte
// offsets, and the corpus — `string-index-units`,
// `string-index-surrogate-half`, `string-kernel-edges` and
// `string-compare-codepoint-order` — which compares the *composition* a
// program can observe, and which is backend-independent for exactly the reason
// the offsets are not.

const STRINGS = [
  "", "a", "abc", "ABC", "abcabc", "aaa", "aa",
  "caf\u00e9", "e\u0301", "\u00e9",
  "\u65e5\u672c\u8a9e", "\ud83d\ude42", "\ud83d\ude42\ud83d\ude43",
  "a\ud83d\ude42b", "\ufeffbom", "\u0000", "a\u0000b",
  "\uffff", "\u10ff", "\u07ff", "\u0800",
  "z", "\u00ff", "\u0100",
];

// Past `geng_limits:str_parts_from()` (64 bytes under the gate's limits), a
// string may be two parts on the BEAM (D609). `check.erl` runs each `str_`
// row whose argument is this long twice, once as the binary and once as two
// parts (review-2026-11-21 E6).
STRINGS.push("abc".repeat(30), "\u00e9\u65e5\ud83d\ude42z".repeat(12));

// Two strings differing only past a surrogate boundary: `<` on JavaScript is
// code unit order and disagrees with codepoint order here, which is what
// §T13's guarded scan exists for and what UTF-8 gets for nothing.
STRINGS.push("\ud83d\ude42", "\ufb00", "\uffff\uffff");

const CODEPOINTS = [
  [], [97], [97, 98, 99], [0], [0x7f], [0x80], [0x7ff], [0x800], [0xffff],
  [0x10000], [0x10ffff], [0x1f642, 97], [0xfeff, 98],
];

for (const a of STRINGS) {
  row("str_length", [s(a)], i([...a].length));
  row("str_to_utf8", [s(a)], s(a));
  row("str_from_utf8", [s(a)], s(a));
  row("str_utf8_valid", [s(a)], b(true));
  for (const c of STRINGS) {
    row("str_append", [s(a), s(c)], s(a + c));
    row("str_eq", [s(a), s(c)], b(a === c));
    row("str_cmp", [s(a), s(c)], i(strCmp(a, c)));
  }
}

for (const cs of CODEPOINTS) {
  row("str_from_codepoints", [A(cs.map(i))], s(cs.map((c) => String.fromCodePoint(c)).join("")));
}

// D1052's `str_join`: an array of strings, the separator between each two.
const JOINS = [[], [""], ["a"], ["", ""], ["a", "b"], ["abc", "", "\u00e9"], ["\ud83d\ude42", "\u65e5\u672c", "z", ""]];
for (const sep of ["", ", ", "\u00e9", "\ud83d\ude42"]) {
  for (const parts of JOINS) row("str_join", [s(sep), A(parts.map(s))], s(parts.join(sep)));
}

// The two folds answer a value and not an offset, so they are comparable. The
// function is fixed here — the differential passes no closures — so what is
// compared is the order the characters arrive in and the codepoint each one
// is, which is the whole of what the primitive decides.
for (const a of STRINGS) {
  row("str_foldl", [s(a)], i(foldlSum(a)));
  row("str_foldr", [s(a)], i(foldrSum(a)));
}

// `_Str_cmp` from `Generate/CoreJS/Prim.hs`, transcribed.
function strCmp(a, c) {
  if (a === c) return 0;
  if (!/[\uD800-\uDFFF]/.test(a) && !/[\uD800-\uDFFF]/.test(c)) return a < c ? -1 : 1;
  var n = a.length < c.length ? a.length : c.length, j = 0;
  while (j < n && a.charCodeAt(j) === c.charCodeAt(j)) j++;
  if (j === n) return a.length < c.length ? -1 : 1;
  return a.codePointAt(j) < c.codePointAt(j) ? -1 : 1;
}

// `_Str_foldl`/`_Str_foldr`'s loops with `f` fixed to a fold that cannot be
// confused by reordering: `acc * 1000003 + codepoint`, in `Int` arithmetic.
function foldlSum(str) {
  var acc = 0;
  for (var c of str) acc = (Math.imul(acc, 1000003) + c.codePointAt(0)) | 0;
  return acc;
}
function foldrSum(str) {
  var acc = 0, j = str.length;
  while (j > 0) {
    var u = str.charCodeAt(j - 1);
    var cp = u >= 0xdc00 && u <= 0xdfff && j > 1 && (str.charCodeAt(j - 2) & 0xfc00) === 0xd800
      ? str.codePointAt(j - 2) : u;
    j -= cp > 0xffff ? 2 : 1;
    acc = (Math.imul(acc, 1000003) + cp) | 0;
  }
  return acc;
}

// Bytes that are not valid UTF-8, which `TextDecoder`'s `fatal` mode refuses
// and D209 keeps out of a `String`: an overlong form, a surrogate encoded as
// three bytes, a value past U+10FFFF, a lone continuation and a truncated
// sequence.
const INVALID = ["c080", "eda080", "f5808080", "80", "e28c", "c3", "fe", "ff", "f0288cbc"];
for (const h of INVALID) row("str_utf8_valid", ["s" + h], b(false));

// ---------------------------------------------------------------------------
// ArrOp and BytesOp's readers, then the two transients as compositions.
//
// A transient is a `DataView` on one backend and a tagged tuple on the other,
// and neither can travel as a row. What *can* is the pipeline each exists for:
// `Bytes.Encode.encode` is `bt_new`, a run of writes and `bt_to_bytes`, and
// `Array.map` is `tr_new`, a run of pushes and `tr_to_array`. So the last two
// names below are compositions and say so, and the JavaScript beside them is
// `arrayHelpers` and `bytesHelpers` transcribed.

const ARRAYS = [[], [1], [1, 2], [1, 2, 3], [1, 2, 3, 4, 5], [7, 7, 7]];

for (const a of ARRAYS) {
  const ia = A(a.map(i));
  row("arr_length", [ia], i(a.length));
  for (let j = 0; j < a.length; j++) {
    row("arr_get", [ia, i(j)], i(a[j]));
    row("arr_set", [ia, i(j), i(99)], A(a.with(j, 99).map(i)));
    row("arr_insert", [ia, i(j), i(99)], A(a.toSpliced(j, 0, 99).map(i)));
    row("arr_remove", [ia, i(j)], A(a.toSpliced(j, 1).map(i)));
  }
  row("arr_insert", [ia, i(a.length), i(99)], A(a.toSpliced(a.length, 0, 99).map(i)));
  for (let j = 0; j <= a.length; j++) {
    for (let k = j; k <= a.length; k++) row("arr_slice", [ia, i(j), i(k)], A(a.slice(j, k).map(i)));
  }
  for (const c of ARRAYS) row("arr_append", [ia, A(c.map(i))], A(a.concat(c).map(i)));
}

// Past `geng_limits:arr_tree_from()` (64 under the gate's limits), an array
// may be a tree on the BEAM (m3-pushlast.md §PL20), and a slice of one a view
// of it. `check.erl` runs each `arr_` row whose argument is this long twice,
// once as a tuple and once as a tree (review-2026-11-21 E6). Its indices are
// sampled at the ends and at the tree's 32-wide boundaries, since every pair
// of 130 would be 8,500 slices.
const LONG = [Array.from({ length: 70 }, (_, k) => k * 3), Array.from({ length: 130 }, (_, k) => 1000 - k)];
for (const a of LONG) {
  const ia = A(a.map(i));
  const n = a.length;
  const at = [...new Set([0, 1, 31, 32, 33, 63, 64, 65, n - 2, n - 1].filter((k) => k >= 0 && k < n))];
  row("arr_length", [ia], i(n));
  for (const j of at) {
    row("arr_get", [ia, i(j)], i(a[j]));
    row("arr_set", [ia, i(j), i(99)], A(a.with(j, 99).map(i)));
    row("arr_insert", [ia, i(j), i(99)], A(a.toSpliced(j, 0, 99).map(i)));
    row("arr_remove", [ia, i(j)], A(a.toSpliced(j, 1).map(i)));
  }
  row("arr_insert", [ia, i(n), i(99)], A(a.toSpliced(n, 0, 99).map(i)));
  const ends = [...at, n];
  for (const j of ends) {
    for (const k of ends) if (j <= k) row("arr_slice", [ia, i(j), i(k)], A(a.slice(j, k).map(i)));
  }
  for (const c of [...ARRAYS, ...LONG]) {
    row("arr_append", [ia, A(c.map(i))], A(a.concat(c).map(i)));
    row("arr_append", [A(c.map(i)), ia], A(c.concat(a).map(i)));
  }
}

const BYTES = ["", "00", "0102030405", "ff00ff", "deadbeef", "00000000000000ff"];
const hexBytes = (h) => h.match(/../g) || [];
for (const h of BYTES) {
  const n = hexBytes(h).length;
  row("bytes_length", ["s" + h], i(n));
  for (let j = 0; j < n; j++) row("bytes_get_u8", ["s" + h, i(j)], i(parseInt(h.slice(j * 2, j * 2 + 2), 16)));
  for (let j = 0; j <= n; j++) {
    for (let k = j; k <= n; k++) row("bytes_slice", ["s" + h, i(j), i(k)], "s" + h.slice(j * 2, k * 2));
  }
  for (const g of BYTES) row("bytes_eq", ["s" + h, "s" + g], b(h === g));
}

// D1031's `Bytes.Owned`, each row's owned value made by `bo_from_builder`
// from a builder of the bytes pushed from empty, and read back through
// `bo_to_bytes`: its length and bytes, its first `k`, a range of it pushed
// onto a builder holding 09 08, and one made from a builder that is an array's.
for (const h of BYTES) {
  const n = hexBytes(h).length;
  row("bo_length_run", ["s" + h], i(n));
  for (let j = 0; j < n; j++) row("bo_get_u8_run", ["s" + h, i(j)], i(parseInt(h.slice(j * 2, j * 2 + 2), 16)));
  for (let k = 0; k <= n; k++) row("bo_take_first_run", ["s" + h, i(k)], "s" + h.slice(0, k * 2));
  for (let j = 0; j <= n; j++) {
    for (let k = j; k <= n; k++) row("bo_append_to_run", ["s" + h, i(j), i(k)], "s0908" + h.slice(j * 2, k * 2));
  }
  row("bo_from_builder_frozen", ["s" + h], "s" + h);
}

// D1018's `bytes_from_array`: an `Array UInt8`'s bytes, the values at the
// ends of the range and one long enough to be a tree on the BEAM.
const BYTE_ARRAYS = [[], [0], [255], [1, 2, 3], [0xde, 0xad, 0xbe, 0xef], [255, 0, 255, 0], Array.from({ length: 70 }, (_, k) => (k * 37) & 255)];
for (const a of BYTE_ARRAYS) {
  row("bytes_from_array", [A(a.map(i))], "s" + a.map((v) => v.toString(16).padStart(2, "0")).join(""));
}

// `bt_new(size)`, a run of `{offset, bytes}` writes, `bt_to_bytes`. The write
// plans are the one `core` makes — ascending and contiguous from 0 — and the
// three it does not: a gap, an overwrite, and a write that ends past what has
// been written. Only the first is reachable from `Bytes.Encode`; the others
// are here because a transient is a value and nothing checks how it is used.
const PLANS = [
  { size: 0, writes: [] },
  { size: 4, writes: [[0, "01"], [1, "02"], [2, "03"], [3, "04"]] },
  { size: 6, writes: [[0, "0102"], [2, "0304"], [4, "0506"]] },
  { size: 4, writes: [[0, "01"]] },
  { size: 4, writes: [[2, "ff"]] },
  { size: 4, writes: [[0, "01020304"], [1, "ff"]] },
  { size: 4, writes: [[0, "01020304"], [3, "ffff".slice(0, 2)]] },
  { size: 6, writes: [[0, "0102"], [1, "aabbcc"]] },
  { size: 8, writes: [[4, "01"], [5, "02"]] },
];
for (const plan of PLANS) {
  row("bt_build", [i(plan.size), ...plan.writes.map((w) => A([i(w[0]), "s" + w[1]]))], "s" + btBuild(plan));
  // The same plan a byte at a time through `bt_set_u8`, and the length
  // `bt_new` was given, which `bt_length` answers whatever was written.
  const bytes = plan.writes.flatMap(([at, hex]) => hexBytes(hex).map((x, j) => [at + j, parseInt(x, 16)]));
  row("bt_build_u8", [i(plan.size), ...bytes.map(([at, v]) => A([i(at), i(v)]))], "s" + btBuild(plan));
  row("bt_length_run", [i(plan.size), ...plan.writes.map((w) => A([i(w[0]), "s" + w[1]]))], i(plan.size));
}

// `_ArrayPrim_trNew` then a run of `_ArrayPrim_trPush` then
// `_ArrayPrim_trToArray`, which is every loop in `Array`.
for (const a of ARRAYS) row("tr_build", [A(a.map(i))], A(a.map(i)));

// `_ArrayPrim_trFromArray`, then `trSet` of the array's own element from the
// other end, then `trToArray`: a reversal in place, linear as every program's
// use of a transient is since geng-lang D963 and D976, which is the shape `Array.sort`'s merge
// passes have and the one that made a flat tuple the wrong structure.
for (const a of ARRAYS) row("tr_reverse", [A(a.map(i))], A([...a].reverse().map(i)));

// D904's and D905's four (geng-lang m4-puritty.md §VA11), each on a
// transient built by pushes, so that it owns its buffer and writes in place,
// and each answering the array written. Until geng-lang D976 each answered
// what the transient it was given still read after it too, D903's record of
// the run; nothing may read it now (D963). A
// copy within runs to the end, as `copyWithin(to, from)` does, and a
// generated push calls `x * 3 + 1`.
const RUN = [1, 2, 3, 4, 5];
for (let j = 0; j <= RUN.length; j++) {
  for (let n = 0; n <= RUN.length + 2 - j; n++) {
    const filled = RUN.slice();
    for (let k = 0; k < n; k++) filled[j + k] = 99;
    row("tr_fill_run", [A(RUN.map(i)), i(j), i(n)], A(filled.map(i)));
  }
  for (const c of ARRAYS) {
    const written = RUN.slice();
    for (let k = 0; k < c.length; k++) written[j + k] = c[k];
    row("tr_set_array_run", [A(RUN.map(i)), i(j), A(c.map(i))], A(written.map(i)));
  }
  for (let f = 0; f <= RUN.length; f++) {
    row("tr_copy_within_run", [A(RUN.map(i)), i(j), i(f)], A(RUN.slice().copyWithin(j, f).map(i)));
  }
  // §VA16's `tr_slice`, a read: items `j` up to `hi`, on a transient pushed
  // from empty and on one made from the array, which still shares it.
  for (let hi = j; hi <= RUN.length; hi++) {
    row("tr_slice_run", [A(RUN.map(i)), i(j), i(hi)], A(RUN.slice(j, hi).map(i)));
    row("tr_slice_frozen", [A(RUN.map(i)), i(j), i(hi)], A(RUN.slice(j, hi).map(i)));
    // §VA24's `tr_append_slice`: the same items pushed onto a transient of
    // the array, pushed from empty with the source made from the array, and
    // the other way about.
    const appended = RUN.concat(RUN.slice(j, hi));
    row("tr_append_slice_run", [A(RUN.map(i)), i(j), i(hi)], A(appended.map(i)));
    row("tr_append_slice_frozen", [A(RUN.map(i)), i(j), i(hi)], A(appended.map(i)));
  }
  // §VA20's `tr_rotate`: the items from `j` to the end turned by every `by`
  // the precondition allows.
  for (let by = 1; by < RUN.length - j; by++) {
    const turned = RUN.slice(0, j).concat(RUN.slice(j + by), RUN.slice(j, j + by));
    row("tr_rotate_run", [A(RUN.map(i)), i(j), i(by)], A(turned.map(i)));
  }
}
// A run long enough that the C turns it each of its three ways: the front
// held on the stack, the back held, and three reversals when neither side
// fits in 64 bytes (D991).
{
  const LONG = Array.from({ length: 40 }, (_, k) => k + 1);
  for (const by of [1, 7, 16, 17, 19, 20, 21, 22, 37]) {
    const turned = LONG.slice(0, 2).concat(LONG.slice(2 + by), LONG.slice(2, 2 + by));
    row("tr_rotate_run", [A(LONG.map(i)), i(2), i(by)], A(turned.map(i)));
  }
}
for (const a of ARRAYS) {
  for (const [first, n] of [[0, 0], [0, 3], [-2, 4], [2147483646, 3]]) {
    const pushed = a.slice();
    for (let k = 0; k < n; k++) pushed.push(Math.imul((first + k) | 0, 3) + 1 | 0);
    row("tr_generate_run", [A(a.map(i)), i(first), i(n)], A(pushed.map(i)));
  }
}

// geng-lang review-2026-11-21 §8.4: the rest of the pure primitives that are
// live, each stated from its specification. Those a transient takes are run
// on one pushed from empty, as `tr_fill_run` is.

// Dnene27's `bytes_span_within`: the first index from `from`, below `stop`
// and the length, whose byte is outside `lo..hi`; `from` itself when there is
// nothing to look at.
function spanFrom(n, from, stop, outside) {
  const end = Math.min(stop, n);
  let j = Math.max(from, 0);
  if (j >= end) return from;
  while (j < end && !outside(j)) j++;
  return j;
}
const SPAN_BYTES = ["", "41", "414243", "41425a61c3", "c3a9", "7f80ff00"];
for (const h of SPAN_BYTES) {
  const bs = hexBytes(h).map((x) => parseInt(x, 16));
  for (const [lo, hi] of [[0x41, 0x5a], [0, 0x7f], [0x80, 0xff], [0x42, 0x41]]) {
    for (let from = -1; from <= bs.length + 1; from++) {
      for (const stop of [0, 1, 3, bs.length, bs.length + 2]) {
        row("bytes_span_within", ["s" + h, i(lo), i(hi), i(from), i(stop)],
          i(spanFrom(bs.length, from, stop, (j) => bs[j] < lo || bs[j] > hi)));
      }
    }
  }
}

// Dnene32's `tr_span_masked`: the same over a transient's words, the first
// whose word masked is not `want`.
const WORDS = [0x41, 0x42, 0xc3, 0x80, 0x41, -1];
for (const [mask, want] of [[0x80, 0], [0xc0, 0x80], [0xff, 0x41], [0, 0]]) {
  for (let from = -1; from <= WORDS.length + 1; from++) {
    for (const stop of [0, 2, 4, WORDS.length, WORDS.length + 3]) {
      row("tr_span_masked_run", [A(WORDS.map(i)), i(mask), i(want), i(from), i(stop)],
        i(spanFrom(WORDS.length, from, stop, (j) => (WORDS[j] & mask) !== want)));
    }
  }
}

// Dnene32's `tr_push_utf8`: a code point's UTF-8 pushed, U+FFFD's for a
// value that is not a scalar value.
function utf8Of(cp) {
  if (cp < 0 || cp > 0x10ffff || (cp >= 0xd800 && cp <= 0xdfff)) return [0xef, 0xbf, 0xbd];
  return [...utf8.encode(String.fromCodePoint(cp))];
}
for (const cp of [0, 0x41, 0x7f, 0x80, 0x7ff, 0x800, 0xd7ff, 0xd800, 0xdfff, 0xe000, 0xfffd, 0xffff, 0x10000, 0x10ffff, 0x110000, -1, -2147483648, 2147483647]) {
  for (const a of [[], [9, 8]]) row("tr_push_utf8_run", [A(a.map(i)), i(cp)], A(a.concat(utf8Of(cp)).map(i)));
}

// Dnene32's `tr_append_narrowed`: a source's words `from` up to `stop`,
// clamped to it, pushed as their low bytes.
const WIDE = [0x1ff, -1, 256, 65, 0x7fffffff, -2147483648];
for (let from = -1; from <= WIDE.length + 1; from++) {
  for (let stop = -1; stop <= WIDE.length + 1; stop++) {
    const lo = Math.max(from, 0), hi = Math.min(stop, WIDE.length);
    const run = hi <= lo ? [] : WIDE.slice(lo, hi).map((w) => w & 0xff);
    row("tr_append_narrowed_run", [A([9, 8].map(i)), A(WIDE.map(i)), i(from), i(stop)], A([9, 8].concat(run).map(i)));
  }
}

// A transient's reads, on one pushed from empty and on one made from the
// array; `tr_new_or_crash` at a count it accepts, then pushes, as `tr_build`;
// and the two drops, which answer their second argument (D1026).
for (const a of ARRAYS) {
  row("tr_length_run", [A(a.map(i))], i(a.length));
  row("tr_length_frozen", [A(a.map(i))], i(a.length));
  for (let j = 0; j < a.length; j++) {
    row("tr_get_run", [A(a.map(i)), i(j)], i(a[j]));
    row("tr_get_frozen", [A(a.map(i)), i(j)], i(a[j]));
  }
  row("tr_build_or_crash", [A(a.map(i))], A(a.map(i)));
  row("tr_drop_run", [A(a.map(i)), i(7)], i(7));
}
for (const h of BYTES) row("bo_drop_run", ["s" + h, i(7)], i(7));

// D1056's appends to an accumulator and D1059's copy of one: the plain
// append's answer and the value itself, whatever a backend does in place.
for (const a of STRINGS.slice(0, 12)) {
  row("str_fresh", [s(a)], s(a));
  for (const c of STRINGS.slice(0, 12)) {
    row("str_append_u", [s(a), s(c)], s(a + c));
    row("str_append_uu", [s(a), s(c)], s(a + c));
  }
}
for (const a of ARRAYS) {
  row("arr_fresh", [A(a.map(i))], A(a.map(i)));
  for (const c of ARRAYS) {
    row("arr_append_u", [A(a.map(i)), A(c.map(i))], A(a.concat(c).map(i)));
    row("arr_append_uu", [A(a.map(i)), A(c.map(i))], A(a.concat(c).map(i)));
  }
}

// D443's `Dict` node primitives, read back as color, key, value, left and
// right: a node made, its color and children edited, its value edited. The
// owner is opaque (no row can say what it is), so each row is made with the
// owner `dict_owner` answers.
for (const [c, k, v, l, r] of [[0, 1, 10, 0, 0], [1, 5, -3, 7, 8]]) {
  row("dict_node_fields", [i(c), i(k), i(v), i(l), i(r)], A([c, k, v, l, r].map(i)));
  row("dict_edit_fields", [i(c), i(k), i(v), i(l), i(r), i(1 - c), i(40), i(41)], A([1 - c, k, v, 40, 41].map(i)));
  row("dict_edit_value_fields", [i(c), i(k), i(v), i(l), i(r), i(99)], A([c, k, 99, l, r].map(i)));
}

function btBuild(plan) {
  var view = new DataView(new ArrayBuffer(plan.size));
  for (const [at, hex] of plan.writes) {
    const bs = hexBytes(hex);
    for (let j = 0; j < bs.length; j++) view.setUint8(at + j, parseInt(bs[j], 16));
  }
  var out = "";
  for (let j = 0; j < plan.size; j++) out += view.getUint8(j).toString(16).padStart(2, "0");
  return out;
}

process.stdout.write(rows.join("\n") + "\n");

// The numeric primitives the compiler wrote that no row asks, for the README's
// count; on stderr, so the table is the rows alone.
const unasked = Object.keys(P).filter((name) => !asked.has(name));
process.stderr.write(`${unasked.length} numeric primitives with no row: ${unasked.join(" ")}\n`);
