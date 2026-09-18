// §Y16.3 -- what a shortest-digits primitive is worth, cut in the two places
// it can be cut. Both are checked against `String.fromFloat` before they are
// timed. Run `export.sh` first.
const L = require("./PrintFloatRyu.lib.js");

function hostDigits(x) {
  const s = Math.abs(x).toExponential();
  const e = s.indexOf("e");
  return { digits: s.slice(0, e).replace(".", ""), exponent: parseInt(s.slice(e + 1), 10) };
}

// D328's shape: the primitive answers the digits and the exponent, and R5's
// layout stays in Geng -- this calls `core`'s own compiled `place`.
function viaGengPlace(x) {
  if (x === 0) return "0.0";
  const { digits, exponent } = hostDigits(x);
  return L.place(x < 0 ? "-" : "")(digits)(exponent);
}

// The shape D328 rejects: the layout leaves Geng too, so `1.0e21` is spelled
// once per backend.
function place(sign, digits, exponent) {
  if (exponent < -6 || exponent > 20)
    return sign + digits[0] + "." + (digits.length > 1 ? digits.slice(1) : "0") + "e" + exponent;
  if (exponent < 0) return sign + "0." + "0".repeat(-exponent - 1) + digits;
  if (digits.length > exponent + 1)
    return sign + digits.slice(0, exponent + 1) + "." + digits.slice(exponent + 1);
  return sign + digits + "0".repeat(exponent + 1 - digits.length) + ".0";
}
function allHost(x) {
  if (x === 0) return "0.0";
  const { digits, exponent } = hostDigits(x);
  return place(x < 0 ? "-" : "", digits, exponent);
}

const N = 400000, xs = [];
for (let i = 1; i <= N; i++) xs.push(i / 7);
for (const [name, f] of [["viaGengPlace", viaGengPlace], ["allHost", allHost]])
  for (let i = 0; i < N; i += 997)
    if (f(xs[i]) !== L.fromFloat(xs[i])) { console.log("MISMATCH", name, xs[i], f(xs[i]), L.fromFloat(xs[i])); break; }

function bench(name, f) {
  let best = Infinity;
  for (let r = 0; r < 5; r++) {
    const t = process.hrtime.bigint();
    let acc = 0;
    for (let i = 0; i < N; i++) acc += f(xs[i]).length;
    const ns = Number(process.hrtime.bigint() - t) / N;
    if (ns < best) best = ns;
    if (acc < 0) console.log("unreachable");
  }
  console.log(name.padEnd(44), best.toFixed(0).padStart(6), "ns");
  return best;
}
console.log(`node ${process.version}\n`);
const today = bench("today: Ryu, fromUInt64, Geng place", L.fromFloat);
const cut1 = bench("D328: digits + exponent, Geng place stays", viaGengPlace);
const cut2 = bench("rejected: the finished R5 string", allHost);
console.log(`\nD328 is ${(today / cut1).toFixed(1)}x; giving up the layout as well would be ${(today / cut2).toFixed(1)}x`);
