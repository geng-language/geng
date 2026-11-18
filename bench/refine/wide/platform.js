// The wide type survey's workloads (docs/m4-refine-wrap.md §WR34) written
// in JavaScript over its own BigInt: what a `core` integer type whose
// JavaScript representation is a BigInt would cost on node, the floor for
// `src/Main.geng`'s `node big` column. The values and the check values are
// `src/Main.geng`'s.
//
//     node platform.js

const rounds = 5, count = 1000, ops = 100000;
const widths = [64, 128, 256, 512];

function bytesOf(width, i) {
  const out = [];
  for (let j = 0; j < width / 8; j++) {
    const v = (Math.imul(i, 7919) + Math.imul(j, 104729) + Math.imul(Math.imul(i, j), 31) + Math.imul(Math.trunc(i / 7), 13)) | 0;
    out.push(((v % 256) + 256) % 256);
  }
  return out;
}

function fromBytes(bytes) {
  let acc = 0n;
  for (const b of bytes) acc = (acc << 8n) | BigInt(b);
  return acc;
}

const check = (a) => Number(a & 0xffffffn);

function time(width, name, work) {
  let best = { ms: 1e9, check: 0 };
  for (let r = 0; r < rounds; r++) {
    const before = performance.now();
    const c = work();
    const ms = performance.now() - before;
    if (ms < best.ms) best = { ms, check: c };
  }
  const ns = (best.ms * 1e6) / ops;
  console.log(`${name}\t${width}\t${ns.toFixed(0)}\t${((best.check % 16777216) + 16777216) % 16777216}`);
}

for (const width of widths) {
  const W = BigInt(width), half = BigInt(width / 2);
  const mask = (1n << W) - 1n, halfMask = (1n << half) - 1n;
  const values = [], copies = [];
  for (let i = 0; i < count; i++) values.push(fromBytes(bytesOf(width, i)));
  for (let i = 0; i < count; i++) copies.push(fromBytes(bytesOf(width, i)));
  const highs = values.map((v) => v >> half), lows = values.map((v) => v & halfMask);
  const at = (i, a) => a[i % count];
  const each = (f) => { let acc = 0; for (let i = 0; i < ops; i++) acc = f(i, acc); return acc; };
  time(width, "compare", () => each((i, acc) => (at(i, values) < at(i + 1, values) ? acc + 1 : acc)));
  time(width, "equal", () => each((i, acc) => (at(i, values) === at(i, copies) ? acc + 1 : acc)));
  time(width, "add", () => { let s = 0n; for (let k = 0; k < ops / count; k++) for (const v of values) s = (v + s) & mask; return check(s); });
  time(width, "sub", () => { let s = 0n; for (let k = 0; k < ops / count; k++) for (const v of values) s = (s - v) & mask; return check(s); });
  time(width, "low half", () => each((i, acc) => acc + check(at(i, values) & halfMask)) | 0);
  time(width, "high half", () => each((i, acc) => acc + check(at(i, values) >> half)) | 0);
  time(width, "shift 13", () => each((i, acc) => acc + check(at(i, values) >> 13n)) | 0);
  const lo = half - 5n;
  time(width, "field 16", () => each((i, acc) => acc + Number((at(i, values) >> lo) & 0xffffn)) | 0);
  time(width, "join", () => each((i, acc) => acc + check((at(i, highs) << half) | at(i + 1, lows))) | 0);
  time(width, "xor", () => each((i, acc) => acc + check(at(i, values) ^ at(i + 1, values))) | 0);
}
