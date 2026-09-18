// §Y16.1 -- where `String.fromFloat`'s microseconds go, measured on the
// compiled `core` rather than on a transcription of it. Run `export.sh` first.
const L = require("./PrintFloatRyu.lib.js");

const N = 400000, xs = [];
for (let i = 1; i <= N; i++) xs.push(i / 7);
const decimals = xs.map(L.decimal);

function bench(name, f, arr) {
  let best = Infinity;
  for (let r = 0; r < 5; r++) {
    const t = process.hrtime.bigint();
    let acc = 0;
    for (let i = 0; i < N; i++) { const v = f(arr[i]); acc += typeof v === "string" ? v.length : 1; }
    const ns = Number(process.hrtime.bigint() - t) / N;
    if (ns < best) best = ns;
    if (acc < 0) console.log("unreachable");
  }
  console.log(name.padEnd(40), best.toFixed(0).padStart(6), "ns");
  return best;
}

console.log(`node ${process.version}\n`);
const whole = bench("String.fromFloat, whole", L.fromFloat, xs);
const dec = bench("  String.Ryu.decimal", L.decimal, xs);
// `decimal` answers a record; the compiled field names are mangled, so take
// the one holding a BigInt rather than spelling `mantissa`.
const mantissa = Object.keys(decimals[0]).find(k => typeof decimals[0][k] === "bigint");
const digits = bench("  String.fromUInt64", d => L.fromUInt64(d[mantissa]), decimals);
const host = bench("host String(x)", String, xs);
console.log(`\nlayout (sign, place, the concatenations) is the rest: ${(whole - dec - digits).toFixed(0)} ns`);
console.log(`the wart: ${(whole / host).toFixed(0)}x the host`);
