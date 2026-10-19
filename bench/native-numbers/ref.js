// The host's side on node (m3-closeout.md §CL18): ref.c's loops over V8's
// `Math`, `Number.prototype.toString` and `parseInt`, in nanoseconds a call.
//
//     node ref.js N
const n = Number(process.argv[2] || 16384000);
const input = (k) => (k % 10000) * 0.001;

function loop(name, f) {
  let best = Infinity, acc = 0;
  for (let r = 0; r < 3; r++) {
    const t0 = process.hrtime.bigint();
    acc = 0;
    for (let k = n; k > 0; k--) acc += f(input(k));
    const t = Number(process.hrtime.bigint() - t0);
    if (t < best) best = t;
  }
  console.log(`${name.padEnd(8)} ${(best / n).toFixed(2).padStart(8)} ns  ${Math.floor(acc * 1000)}`);
}

loop("sqrt", (x) => Math.sqrt(x));
loop("log", (x) => Math.log(x + 0.001) / Math.log(Math.E));
loop("log10", (x) => Math.log10(x + 0.001));
loop("sin", (x) => Math.sin(x));
loop("cos", (x) => Math.cos(x));
loop("tan", (x) => Math.tan(x));
loop("asin", (x) => Math.asin(x * 0.2 - 1));
loop("acos", (x) => Math.acos(x * 0.2 - 1));
loop("atan", (x) => Math.atan(x));
loop("atan2", (x) => Math.atan2(x, 10 - x));
loop("pow", (x) => Math.pow(x + 1, 1.5));

function strings(name, f) {
  const m = Math.floor(n / 4);
  let best = Infinity, total = 0;
  for (let r = 0; r < 3; r++) {
    const t0 = process.hrtime.bigint();
    total = 0;
    for (let k = 0; k < m; k++) total += f(k);
    const t = Number(process.hrtime.bigint() - t0);
    if (t < best) best = t;
  }
  console.log(`${name.padEnd(8)} ${(best / m).toFixed(2).padStart(8)} ns  ${total}`);
}

strings("fromFloat", (k) => String(k / 7).length);
strings("fromInt", (k) => String(k * 487).length);
strings("toInt", (k) => parseInt(String(k), 10));
