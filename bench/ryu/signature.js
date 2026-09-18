// §Y16.7 step 1 -- the three signatures D328 left open, each wired to the
// compiled `core`'s own `place`, checked against `String.fromFloat` and timed.
// Build PrintFloat and Signature and run `export.sh` first (README).
const L = require("./PrintFloatRyu.lib.js");
const S = require("./Signature.lib.js");

// (a) one primitive answering { digits, exponent }: a host object, as the
// record a backend would build.
function recordShape(x) {
  if (x === 0) return "0.0";
  const s = Math.abs(x).toExponential();
  const e = s.indexOf("e");
  const r = { digits: s.slice(0, e).replace(".", ""), exponent: parseInt(s.slice(e + 1), 10) };
  return L.place(x < 0 ? "-" : "")(r.digits)(r.exponent);
}

// (b) two primitives, each computing the shortest digits for itself.
function digitsPrim(x) {
  const s = Math.abs(x).toExponential();
  return s.slice(0, s.indexOf("e")).replace(".", "");
}
function exponentPrim(x) {
  const s = Math.abs(x).toExponential();
  return parseInt(s.slice(s.indexOf("e") + 1), 10);
}
function twoPrims(x) {
  if (x === 0) return "0.0";
  return L.place(x < 0 ? "-" : "")(digitsPrim(x))(exponentPrim(x));
}

// (c) one primitive answering `15e-7`, which Geng splits: the split is the
// compiled `Signature.viaNormalized`, handed the compiled `place`.
function normalizedPrim(x) {
  return Math.abs(x).toExponential().replace(".", "");
}
function stringShape(x) {
  if (x === 0) return "0.0";
  return S.viaNormalized(L.place)(x < 0 ? "-" : "")(normalizedPrim(x));
}

const N = 400000, xs = [];
for (let i = 1; i <= N; i++) xs.push(i / 7);
for (let i = 1; i <= 2000; i++) xs[i * 7] = (i % 2 ? -1 : 1) * Math.pow(10, (i % 600) - 300) * (1 + i / 997);
const shapes = [["(a) record", recordShape], ["(b) two primitives", twoPrims], ["(c) normalized string", stringShape]];
for (const [name, f] of shapes)
  for (let i = 0; i < N; i++)
    if (f(xs[i]) !== L.fromFloat(xs[i])) { console.log("MISMATCH", name, xs[i], f(xs[i]), L.fromFloat(xs[i])); process.exit(1); }
console.log(`all three agree with String.fromFloat on ${N} values\n`);

function bench(name, f) {
  let best = Infinity;
  for (let r = 0; r < 7; r++) {
    const t = process.hrtime.bigint();
    let acc = 0;
    for (let i = 0; i < N; i++) acc += f(xs[i]).length;
    const ns = Number(process.hrtime.bigint() - t) / N;
    if (ns < best) best = ns;
    if (acc < 0) console.log("unreachable");
  }
  console.log(name.padEnd(36), best.toFixed(0).padStart(6), "ns");
  return best;
}
console.log(`node ${process.version}\n`);
const today = bench("today: String.fromFloat (Ryu)", L.fromFloat);
for (const [name, f] of shapes) { const t = bench(name, f); console.log("".padEnd(36), (today / t).toFixed(1).padStart(6), "x"); }
