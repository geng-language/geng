// O5 · Is D2 actually "cheap on JS"?
//
// DESIGN.md §3.1 claims 32-bit Int is cheap on JS via `|0` and `Math.imul`.
// The checklist asks for that to be measured rather than assumed. Baseline is
// what Gren emits today: plain float64 arithmetic with no coercion.

const N = 200_000_000;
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
  console.log(
    `${name.padEnd(18)} ${best.toFixed(1).padStart(8)} ms   ${nsPerOp.toFixed(3).padStart(6)} ns/iter   (result ${res})`
  );
  return nsPerOp;
}

// -- additive loop: `|0` is pure overhead, values stay small
function addPlain() { let s = 0; for (let i = 0; i < N; i++) s = s + i; return s; }
function addOr0()   { let s = 0; for (let i = 0; i < N; i++) s = (s + i) | 0; return s; }

// -- multiplicative loop (LCG). Float64 silently loses precision past 2^53,
//    which is the drift DESIGN.md §3.1 says the contract and implementation
//    already have. imul is the correct 32-bit answer.
function mulPlain() { let s = 1; for (let i = 0; i < N; i++) s = s * 1103515245 + 12345; return s; }
function mulImul()  { let s = 1; for (let i = 0; i < N; i++) s = (Math.imul(s, 1103515245) + 12345) | 0; return s; }

// -- realistic mix: object built and read, three arithmetic ops
function mixPlain() {
  let s = 0;
  for (let i = 0; i < N; i++) { const p = { x: s + i, y: s - i }; s = p.x + p.y; }
  return s;
}
function mixOr0() {
  let s = 0;
  for (let i = 0; i < N; i++) { const p = { x: (s + i) | 0, y: (s - i) | 0 }; s = (p.x + p.y) | 0; }
  return s;
}

console.log(`node ${process.version}, ${N} iterations, best of ${REPS}\n`);

console.log("-- additive loop (|0 is pure overhead) --");
const a0 = timeIt("add plain", addPlain);
const a1 = timeIt("add |0", addOr0);

console.log("\n-- multiplicative loop (LCG) --");
const m0 = timeIt("mul float64", mulPlain);
const m1 = timeIt("mul imul+|0", mulImul);

console.log("\n-- realistic mix: object build + read + 3 arithmetic ops --");
const x0 = timeIt("mix plain", mixPlain);
const x1 = timeIt("mix |0", mixOr0);

console.log("\n-- ratios --");
console.log(`add: |0 / plain       = ${(a1 / a0).toFixed(2)}x`);
console.log(`mul: imul / float64   = ${(m1 / m0).toFixed(2)}x`);
console.log(`mix: |0 / plain       = ${(x1 / x0).toFixed(2)}x`);
