// Review · How should Int64 be represented on JS?
//
// D30 measured `Int` and left `Int64` unmeasured, and F2 said only "BigInt /
// number per width". Every `Time.Posix` is an Int64, so this is the most
// common wide value on the heritage platform. Candidates:
//
//   float64   -- what Gren does today; wrong past 2^53, kept as the baseline
//   BigInt    -- exact, wrapped with BigInt.asIntN(64, ...)
//   lo/hi     -- two int32 fields in an object, hand-rolled carry
//
// Workloads: a timestamp-shaped mix (add a duration, compare, subtract), an
// additive loop, and an LCG with 64-bit wraparound where float64 is simply
// wrong.

const N = 20_000_000;
const REPS = 5;

function timeIt(name, f) {
  let best = Infinity, res;
  for (let r = 0; r < REPS; r++) {
    const t0 = process.hrtime.bigint();
    res = f();
    const t1 = process.hrtime.bigint();
    const ms = Number(t1 - t0) / 1e6;
    if (ms < best) best = ms;
  }
  const nsPerOp = (best * 1e6) / N;
  console.log(`${name.padEnd(22)} ${best.toFixed(1).padStart(8)} ms   ${nsPerOp.toFixed(2).padStart(7)} ns/iter   (result ${res})`);
  return nsPerOp;
}

// ---------- lo/hi pair helpers ----------
function pair(lo, hi) { return { lo: lo | 0, hi: hi | 0 }; }
function pairAdd(a, b) {
  const lo = (a.lo >>> 0) + (b.lo >>> 0);
  const carry = lo > 0xFFFFFFFF ? 1 : 0;
  return pair(lo | 0, (a.hi + b.hi + carry) | 0);
}
function pairSub(a, b) {
  const lo = (a.lo >>> 0) - (b.lo >>> 0);
  const borrow = lo < 0 ? 1 : 0;
  return pair(lo | 0, (a.hi - b.hi - borrow) | 0);
}
function pairLt(a, b) { return a.hi < b.hi || (a.hi === b.hi && (a.lo >>> 0) < (b.lo >>> 0)); }
function pairMul(a, b) {
  // 64x64 -> low 64, schoolbook on 16-bit limbs
  const a48 = a.hi >>> 16, a32 = a.hi & 0xFFFF, a16 = a.lo >>> 16, a00 = a.lo & 0xFFFF;
  const b48 = b.hi >>> 16, b32 = b.hi & 0xFFFF, b16 = b.lo >>> 16, b00 = b.lo & 0xFFFF;
  let c00 = a00 * b00;
  let c16 = c00 >>> 16; c00 &= 0xFFFF;
  c16 += a16 * b00; let c32 = c16 >>> 16; c16 &= 0xFFFF;
  c16 += a00 * b16; c32 += c16 >>> 16; c16 &= 0xFFFF;
  c32 += a32 * b00; let c48 = c32 >>> 16; c32 &= 0xFFFF;
  c32 += a16 * b16; c48 += c32 >>> 16; c32 &= 0xFFFF;
  c32 += a00 * b32; c48 += c32 >>> 16; c32 &= 0xFFFF;
  c48 += a48 * b00 + a32 * b16 + a16 * b32 + a00 * b48; c48 &= 0xFFFF;
  return pair((c16 << 16) | c00, (c48 << 16) | c32);
}

// ---------- timestamp mix: t = t + dur; if t > deadline then diff ----------
const T0 = 1_757_000_000_000;           // a 2025 epoch-millis value, > 2^40
function tsFloat() {
  let t = T0, acc = 0;
  for (let i = 0; i < N; i++) { t = t + 1000; if (t > T0 + 500_000_000) acc = acc + (t - T0); }
  return acc;
}
function tsBig() {
  let t = BigInt(T0), acc = 0n; const dl = BigInt(T0) + 500_000_000n, base = BigInt(T0);
  for (let i = 0; i < N; i++) { t = BigInt.asIntN(64, t + 1000n); if (t > dl) acc = BigInt.asIntN(64, acc + (t - base)); }
  return acc;
}
function tsPair() {
  const base = pair(T0 % 0x100000000, Math.floor(T0 / 0x100000000));
  const dl = pairAdd(base, pair(500_000_000, 0));
  const step = pair(1000, 0);
  let t = base, acc = pair(0, 0);
  for (let i = 0; i < N; i++) { t = pairAdd(t, step); if (pairLt(dl, t)) acc = pairAdd(acc, pairSub(t, base)); }
  return `${acc.hi}:${acc.lo}`;
}

// ---------- additive loop ----------
function addFloat() { let s = 0; for (let i = 0; i < N; i++) s = s + i; return s; }
function addBig()   { let s = 0n; for (let i = 0; i < N; i++) s = BigInt.asIntN(64, s + BigInt(i)); return s; }
function addBigNoConv() { let s = 0n, i = 0n; const n = BigInt(N); for (; i < n; i++) s = BigInt.asIntN(64, s + i); return s; }
function addPair()  { let s = pair(0, 0); for (let i = 0; i < N; i++) s = pairAdd(s, pair(i, 0)); return `${s.hi}:${s.lo}`; }

// ---------- 64-bit LCG (float64 is wrong here) ----------
const A = 6364136223846793005n, C = 1442695040888963407n;
function lcgFloat() { let s = 1; for (let i = 0; i < N; i++) s = s * 6364136223846793005 + 1442695040888963407; return s; }
function lcgBig()   { let s = 1n; for (let i = 0; i < N; i++) s = BigInt.asIntN(64, s * A + C); return s; }
function lcgPair() {
  const a = pair(Number(A & 0xFFFFFFFFn), Number(A >> 32n)), c = pair(Number(C & 0xFFFFFFFFn), Number(C >> 32n));
  let s = pair(1, 0);
  for (let i = 0; i < N; i++) s = pairAdd(pairMul(s, a), c);
  return `${s.hi}:${s.lo}`;
}

console.log(`node ${process.version}, ${N} iterations, best of ${REPS}\n`);
console.log("-- timestamp mix: add duration, compare, subtract --");
const t0 = timeIt("ts float64 (wrong>2^53)", tsFloat);
const t1 = timeIt("ts BigInt", tsBig);
const t2 = timeIt("ts lo/hi pair", tsPair);
console.log("\n-- additive loop --");
const a0 = timeIt("add float64", addFloat);
const a1 = timeIt("add BigInt (+conv)", addBig);
const a2 = timeIt("add BigInt (pure)", addBigNoConv);
const a3 = timeIt("add lo/hi pair", addPair);
console.log("\n-- 64-bit LCG --");
const l0 = timeIt("lcg float64 (wrong)", lcgFloat);
const l1 = timeIt("lcg BigInt", lcgBig);
const l2 = timeIt("lcg lo/hi pair", lcgPair);
console.log("\n-- ratios vs float64 --");
console.log(`ts : BigInt ${(t1 / t0).toFixed(1)}x   pair ${(t2 / t0).toFixed(1)}x`);
console.log(`add: BigInt ${(a2 / a0).toFixed(1)}x   pair ${(a3 / a0).toFixed(1)}x`);
console.log(`lcg: BigInt ${(l1 / l0).toFixed(1)}x   pair ${(l2 / l0).toFixed(1)}x`);
