// Review · Does the lo/hi pair still win when the value has to exist?
//
// `js_int64.js` measured the three candidate representations and R2.1 chose
// `BigInt` (D74). Its loops keep the 64-bit value in a local that never
// escapes, so V8's escape analysis may delete the pair's allocation — and a
// Geng `Int64` escapes all the time: into a record field, into an `Array
// Int64`, through a function the specializer did not inline. This asks the
// question that one could not, and measures the marshalling R2.1 rejected the
// pair *for*: "an object every FFI call has to marshal".
//
// Every conversion is hoisted out of every timed region and nothing is
// loop-invariant, because a first cut of this with `BigInt(i)` inside the
// loops reported the opposite answer.
//
// docs/representation.md R2.1, D329.

const N = 1_000_000;
const REPS = 7;

function pair(lo, hi) { return { lo: lo | 0, hi: hi | 0 }; }
function pairAdd(a, b) {
  const lo = (a.lo >>> 0) + (b.lo >>> 0);
  return pair(lo | 0, (a.hi + b.hi + (lo > 0xFFFFFFFF ? 1 : 0)) | 0);
}
const pairEq = (a, b) => a.lo === b.lo && a.hi === b.hi;

// ---------- inputs, built once ----------
const raw = [];
let seed = 0x2545f491n;
for (let i = 0; i < N; i++) {
  seed ^= seed << 13n; seed &= 0xffffffffffffffffn;
  seed ^= seed >> 7n; seed ^= seed << 17n; seed &= 0xffffffffffffffffn;
  raw.push(BigInt.asIntN(64, seed));
}
const asBig = raw.slice();
const asPair = raw.map(b => pair(Number(BigInt.asIntN(32, b)), Number(b >> 32n)));
// epoch-millis-shaped host numbers: what `Date.now()` hands back (F3)
const nums = [];
for (let i = 0; i < N; i++) nums.push(1_757_000_000_000 + (i * 7919) % 1_000_000);

function timeIt(name, f) {
  let best = Infinity, res;
  for (let r = 0; r < REPS; r++) {
    const t0 = process.hrtime.bigint();
    res = f();
    const ms = Number(process.hrtime.bigint() - t0) / 1e6;
    if (ms < best) best = ms;
  }
  const nsPerOp = (best * 1e6) / N;
  console.log(`${name.padEnd(32)} ${nsPerOp.toFixed(2).padStart(7)} ns/iter   (result ${String(res).slice(0, 20)})`);
  return nsPerOp;
}

// ---------- 1 · the value escapes into an Array and is folded back ----------
function arrBig() {
  const a = new Array(N);
  let s = 0n;
  for (let i = 0; i < N; i++) { s = BigInt.asIntN(64, s + asBig[i]); a[i] = s; }
  let t = 0n;
  for (let i = 0; i < N; i++) t = BigInt.asIntN(64, t + a[i]);
  return t;
}
function arrPair() {
  const a = new Array(N);
  let s = pair(0, 0);
  for (let i = 0; i < N; i++) { s = pairAdd(s, asPair[i]); a[i] = s; }
  let t = pair(0, 0);
  for (let i = 0; i < N; i++) t = pairAdd(t, a[i]);
  return `${t.hi}:${t.lo}`;
}

// ---------- 2 · the value lives in a record field rebuilt each step ----------
function recBig() {
  let r = { tag: 0, at: 0n, name: "x" };
  for (let i = 0; i < N; i++) r = { tag: r.tag, at: BigInt.asIntN(64, r.at + asBig[i]), name: r.name };
  return r.at;
}
function recPair() {
  let r = { tag: 0, at: pair(0, 0), name: "x" };
  for (let i = 0; i < N; i++) r = { tag: r.tag, at: pairAdd(r.at, asPair[i]), name: r.name };
  return `${r.at.hi}:${r.at.lo}`;
}

// ---------- 3 · equality, which `==` at Int64 reaches ----------
function eqBig() { let c = 0; for (let i = 1; i < N; i++) if (asBig[i] === asBig[i - 1]) c++; return c; }
function eqPair() { let c = 0; for (let i = 1; i < N; i++) if (pairEq(asPair[i], asPair[i - 1])) c++; return c; }

// ---------- 4 · the marshalling the pair would add at an FFI crossing ----------
const toBig = p => BigInt.asIntN(64, (BigInt(p.hi) << 32n) | BigInt(p.lo >>> 0));
const fromBig = b => pair(Number(BigInt.asIntN(32, b)), Number(b >> 32n));
function out() { let s = 0n; for (let i = 0; i < N; i++) s = toBig(asPair[i]); return s; }
function inbound() { let p = null; for (let i = 0; i < N; i++) p = fromBig(asBig[i]); return `${p.hi}:${p.lo}`; }
function numToBig() { let b = 0n; for (let i = 0; i < N; i++) b = BigInt(nums[i]); return b; }
function numToPair() {
  let p = null;
  for (let i = 0; i < N; i++) { const n = nums[i]; p = pair(n % 4294967296, Math.floor(n / 4294967296)); }
  return `${p.hi}:${p.lo}`;
}

console.log(`node ${process.version}, ${N} iterations, best of ${REPS}\n`);
console.log("-- escapes into an Array, then is folded back --");
const b1 = timeIt("array  BigInt", arrBig);
const p1 = timeIt("array  lo/hi pair", arrPair);
console.log("\n-- lives in a record field rebuilt each step --");
const b2 = timeIt("record BigInt", recBig);
const p2 = timeIt("record lo/hi pair", recPair);
console.log("\n-- equality, over values built before the clock starts --");
const b3 = timeIt("eq     BigInt", eqBig);
const p3 = timeIt("eq     lo/hi pair", eqPair);
console.log("\n-- the marshalling R2.1 rejected the pair for --");
timeIt("pair -> BigInt, outbound", out);
timeIt("BigInt -> pair, inbound", inbound);
timeIt("host number -> BigInt (today)", numToBig);
timeIt("host number -> pair", numToPair);
console.log("\n-- pair against BigInt --");
console.log(`array ${(b1 / p1).toFixed(2)}x   record ${(b2 / p2).toFixed(2)}x   eq ${(b3 / p3).toFixed(2)}x`);
