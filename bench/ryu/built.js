// §Y16.8 -- D328 as built: `String.fromFloat` over `String.shortestDigits`, an
// `@externPure` whose JavaScript row is `toExponential()`, against the same
// program compiled with its Geng body (Ryu), which is what every backend
// without a `js` row runs. Build both and run `export.sh` first (README).
const host = require("./PrintFloat.lib.js");
const ryu = require("./PrintFloatRyu.lib.js");

const N = 400000, xs = [];
for (let i = 1; i <= N; i++) xs.push(i / 7);
for (let i = 1; i <= 2000; i++) xs[i * 7] = (i % 2 ? -1 : 1) * Math.pow(10, (i % 600) - 300) * (1 + i / 997);
for (const x of xs)
  if (host.fromFloat(x) !== ryu.fromFloat(x)) { console.log("MISMATCH", x, host.fromFloat(x), ryu.fromFloat(x)); process.exit(1); }
console.log(`the two builds agree on ${N} values\n`);

function bench(name, f) {
  let best = Infinity;
  for (let r = 0; r < 7; r++) {
    const t = process.hrtime.bigint();
    let acc = 0;
    for (let i = 0; i < N; i++) acc += f(xs[i]).length;
    const ns = Number(process.hrtime.bigint() - t) / N;
    if (ns < best) best = ns;
  }
  console.log(name.padEnd(40), best.toFixed(0).padStart(6), "ns");
  return best;
}
console.log(`node ${process.version}\n`);
const r = bench("the Geng body: Ryu", ryu.fromFloat);
const h = bench("D328: the host's digits", host.fromFloat);
const s = bench("host String(x)", String);
console.log(`\nD328 is ${(r / h).toFixed(1)}x the portable path, and ${(h / s).toFixed(1)}x the host`);
