// §Y16.3 -- the one multiply Ryu's difficulty is, three ways: the BigInt the
// fork emits today, §Y5's 24-bit limbs over doubles, and R2.1's rejected
// lo/hi pair of int32. Each is checked against BigInt before it is timed.
const M32 = 0xffffffffn;

// As `Generate/CoreJS/Prim.hs` emits it: `&`, `|` and `>>` carry no wrap
// because they cannot leave the range; `+` and `*` carry `BigInt.asUintN`.
function umul128Big(a, b) {
  const aLo = a & M32, aHi = a >> 32n, bLo = b & M32, bHi = b >> 32n;
  const p00 = BigInt.asUintN(64, aLo * bLo), p01 = BigInt.asUintN(64, aLo * bHi);
  const p10 = BigInt.asUintN(64, aHi * bLo), p11 = BigInt.asUintN(64, aHi * bHi);
  const mid = BigInt.asUintN(64, BigInt.asUintN(64, (p00 >> 32n) + (p01 & M32)) + (p10 & M32));
  return {
    lo: BigInt.asUintN(64, (mid << 32n) | (p00 & M32)),
    hi: BigInt.asUintN(64, BigInt.asUintN(64, BigInt.asUintN(64, p11 + (p01 >> 32n)) + (p10 >> 32n)) + (mid >> 32n)),
  };
}

// §Y5: a 64-bit value is three limbs of 24, 24 and 16 bits; the product is
// six. The worst intermediate is 844,424,846,245,890, against 2^53.
const B = 16777216, BM = 16777215;
const toLimbs = x => [Number(x & 0xffffffn), Number((x >> 24n) & 0xffffffn), Number(x >> 48n)];
function umul128Limb(a, b, out) {
  let c0 = a[0] * b[0];
  let c1 = a[0] * b[1] + a[1] * b[0];
  let c2 = a[0] * b[2] + a[1] * b[1] + a[2] * b[0];
  let c3 = a[1] * b[2] + a[2] * b[1];
  let c4 = a[2] * b[2];
  out[0] = c0 & BM; c1 += Math.floor(c0 / B);
  out[1] = c1 & BM; c2 += Math.floor(c1 / B);
  out[2] = c2 & BM; c3 += Math.floor(c2 / B);
  out[3] = c3 & BM; c4 += Math.floor(c3 / B);
  out[4] = c4 & BM; out[5] = Math.floor(c4 / B);
  return out;
}

// R2.1's pair: sixteen-bit pieces, because `Math.imul` gives 32 bits of a
// product and this needs all 64.
function umul128Pair(alo, ahi, blo, bhi, out) {
  const a0 = alo & 0xffff, a1 = alo >>> 16, a2 = ahi & 0xffff, a3 = ahi >>> 16;
  const b0 = blo & 0xffff, b1 = blo >>> 16, b2 = bhi & 0xffff, b3 = bhi >>> 16;
  let c0 = a0 * b0;
  let c1 = a0 * b1 + a1 * b0 + (c0 >>> 16); c0 &= 0xffff;
  let c2 = a0 * b2 + a1 * b1 + a2 * b0 + Math.floor(c1 / 65536); c1 &= 0xffff;
  let c3 = a0 * b3 + a1 * b2 + a2 * b1 + a3 * b0 + Math.floor(c2 / 65536); c2 &= 0xffff;
  let c4 = a1 * b3 + a2 * b2 + a3 * b1 + Math.floor(c3 / 65536); c3 &= 0xffff;
  let c5 = a2 * b3 + a3 * b2 + Math.floor(c4 / 65536); c4 &= 0xffff;
  let c6 = a3 * b3 + Math.floor(c5 / 65536); c5 &= 0xffff;
  const c7 = Math.floor(c6 / 65536); c6 &= 0xffff;
  out[0] = (c0 | (c1 << 16)) | 0; out[1] = (c2 | (c3 << 16)) | 0;
  out[2] = (c4 | (c5 << 16)) | 0; out[3] = (c6 | (c7 << 16)) | 0;
  return out;
}

let seed = 0x2545f491n;
function rnd64() {
  seed ^= seed << 13n; seed &= 0xffffffffffffffffn;
  seed ^= seed >> 7n; seed ^= seed << 17n; seed &= 0xffffffffffffffffn;
  return seed;
}

const o6 = new Array(6), o4 = new Array(4);
let bad = 0;
for (let i = 0; i < 200000; i++) {
  const a = rnd64(), b = rnd64(), want = a * b;
  const r = umul128Big(a, b);
  if (((r.hi << 64n) | r.lo) !== want) bad++;
  umul128Limb(toLimbs(a), toLimbs(b), o6);
  let got = 0n; for (let k = 5; k >= 0; k--) got = (got << 24n) | BigInt(o6[k]);
  if (got !== want) bad++;
  umul128Pair(Number(a & M32) | 0, Number(a >> 32n) | 0, Number(b & M32) | 0, Number(b >> 32n) | 0, o4);
  let got2 = 0n; for (let k = 3; k >= 0; k--) got2 = (got2 << 32n) | BigInt(o4[k] >>> 0);
  if (got2 !== want) bad++;
}
console.log(`node ${process.version}`);
console.log(`${bad} mismatches over 200,000 random 64x64 products\n`);

const A = [], Bb = [];
for (let i = 0; i < 1000; i++) { A.push(rnd64()); Bb.push(rnd64()); }
const AL = A.map(toLimbs), BL = Bb.map(toLimbs);
const APlo = A.map(x => Number(x & M32) | 0), APhi = A.map(x => Number(x >> 32n) | 0);
const BPlo = Bb.map(x => Number(x & M32) | 0), BPhi = Bb.map(x => Number(x >> 32n) | 0);
const N = 1000000;
let sink = 0;
function bench(name, f) {
  let best = Infinity;
  for (let r = 0; r < 5; r++) {
    const t = process.hrtime.bigint();
    f();
    const ns = Number(process.hrtime.bigint() - t) / N;
    if (ns < best) best = ns;
  }
  console.log(name.padEnd(36), best.toFixed(1).padStart(6), "ns/multiply");
}
bench("BigInt, as the fork emits it", () => { for (let i = 0; i < N; i++) { const r = umul128Big(A[i % 1000], Bb[i % 1000]); sink += Number(r.hi & 1n); } });
bench("24-bit limbs over doubles (Y5)", () => { for (let i = 0; i < N; i++) { umul128Limb(AL[i % 1000], BL[i % 1000], o6); sink += o6[5]; } });
bench("lo/hi pair of int32 (R2.1)", () => { for (let i = 0; i < N; i++) { umul128Pair(APlo[i % 1000], APhi[i % 1000], BPlo[i % 1000], BPhi[i % 1000], o4); sink += o4[3]; } });
if (sink === -1) console.log("unreachable");
