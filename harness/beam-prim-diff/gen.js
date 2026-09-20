// The JavaScript the JS backend emits for each primitive, run over a list of
// edge values (`harness/beam-prim-diff/README.md`, `docs/m2-beam.md` §BM19.5).
//
// Each expression here is transcribed from
// `compiler/src/Generate/CoreJS/Prim.hs` — the `int32`, `uint32` and `bigint`
// tables — with the argument names the primitive's arity gives it. A
// transcription that drifts is the defect this is here to find, so the
// transcription is one line per primitive and nothing is shared between two of
// them.
//
// Output: one row per line, `name <TAB> arg[|arg…] <TAB> result`, values
// tagged by the README's table.

const rows = [];

const i = (n) => "i" + (typeof n === "bigint" ? n.toString() : String(n));
const b = (x) => (x ? "b1" : "b0");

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

process.stdout.write(rows.join("\n") + "\n");
