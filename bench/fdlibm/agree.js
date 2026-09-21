// §FD3: a compiled `log` against StrictMath's bits over runtimes.sh's inputs,
// counting disagreements; a NaN is compared by its bits too, and reported apart.
// The fourth argument names the export, `log` unless given (§FD10, §FD11: the
// `core*` exports are `core`'s own). A line of two inputs is a call with two.
const fs = require("fs");
const [lib, inputs, oracle, fn = "log"] = process.argv.slice(2);
const L = require(lib);
const dv = new DataView(new ArrayBuffer(8));
const d = h => { dv.setBigUint64(0, BigInt("0x" + h)); return dv.getFloat64(0); };
const h = x => { dv.setFloat64(0, x); return dv.getBigUint64(0).toString(16).padStart(16, "0"); };
const xs = fs.readFileSync(inputs, "utf8").trim().split("\n");
const want = fs.readFileSync(oracle, "utf8").trim().split("\n");
let bits = 0, value = 0;
xs.forEach((x, i) => { const got = h(L[fn](...x.split(" ").map(d))); if (got !== want[i]) { bits++; const a = d(got), b = d(want[i]); if (!(Number.isNaN(a) && Number.isNaN(b))) { value++; if (value < 5) console.log(x, got, want[i]); } } });
console.log(`${xs.length} inputs: ${bits} differ in bits, ${value} differ beyond a NaN's sign`);
