// §Y16.2 -- does the host have the digits Ryu computes, and is the digit the
// specification leaves open in dispute? Run `export.sh` first.
//
// Writes `ties.js`: the doubles whose shortest spelling is not determined by
// ECMA-262's criteria alone, with V8's choice, for `gecko.html` to re-answer.
// It is a script rather than JSON because a page on file:// may not fetch its
// neighbour but may load it with a <script> tag.
const fs = require("fs");
const L = require("./PrintFloatRyu.lib.js");

function shortest(x) {
  const s = Math.abs(x).toExponential();
  const e = s.indexOf("e");
  return { digits: s.slice(0, e).replace(".", ""), exponent: parseInt(s.slice(e + 1), 10) };
}
const hostFromFloat = x => {
  if (Number.isNaN(x)) return "NaN";
  if (x === Infinity) return "Infinity";
  if (x === -Infinity) return "-Infinity";
  if (x === 0) return "0.0";
  const { digits, exponent } = shortest(x);
  return L.place(x < 0 ? "-" : "")(digits)(exponent);
};

// 1 -- the digits agree, measured against the compiled core, not against
// `Number::toString`.
const buf = Buffer.allocUnsafe(8);
let seed = 0x9e3779b9n;
function rnd64() {
  seed ^= seed << 13n; seed &= 0xffffffffffffffffn;
  seed ^= seed >> 7n; seed ^= seed << 17n; seed &= 0xffffffffffffffffn;
  return seed;
}
const values = [];
for (let i = 1; i <= 200000; i++) values.push(i / 7);
for (let e = -330; e <= 310; e++)
  for (const m of [1, 1.2345678901234567, 3.14159, 9.87654321, 5]) {
    const v = m * Math.pow(10, e);
    if (Number.isFinite(v) && v !== 0) values.push(v);
  }
for (let i = 0; i < 300000; i++) {
  buf.writeBigUInt64LE(rnd64());
  const v = buf.readDoubleLE(0);
  if (Number.isFinite(v) && v !== 0) values.push(v);
}
let bad = 0;
for (const v of values) if (L.fromFloat(v) !== hostFromFloat(v)) {
  if (bad < 6) console.log("  differ:", v, L.fromFloat(v), hostFromFloat(v));
  bad++;
}
console.log(`digits: ${bad} disagreements over ${values.length} values`);

// 2 -- the freedom the specification leaves. ECMA-262 asks for the fewest
// digits that read back and notes that the last one "is not necessarily
// uniquely determined"; Ryu's rule is tie-to-even. How often is there a
// choice, and do two engines and Ryu make the same one?
const readBack = (d, e) => Number(d[0] + "." + (d.slice(1) || "0") + "e" + e);
const ties = [];
let scanned = 0;
while (ties.length < 2000 && scanned < 400000) {
  buf.writeBigUInt64LE(rnd64());
  const x = buf.readDoubleLE(0);
  if (!Number.isFinite(x) || x === 0) continue;
  scanned++;
  const { digits, exponent } = shortest(x);
  const last = digits.charCodeAt(digits.length - 1) - 48;
  for (const delta of [-1, 1]) {
    const next = last + delta;
    if (next < 0 || next > 9) continue;
    if (readBack(digits.slice(0, -1) + String(next), exponent) === x) {
      ties.push({ hex: buf.toString("hex"), v8: Math.abs(x).toExponential() });
      break;
    }
  }
}
console.log(`undetermined: ${ties.length} of ${scanned} random doubles have two shortest spellings`);
let tieBad = 0;
for (const row of ties) {
  buf.write(row.hex, "hex");
  const x = buf.readDoubleLE(0);
  if (L.fromFloat(x) !== hostFromFloat(x)) tieBad++;
}
console.log(`  Ryu against V8 on those: ${tieBad} disagreements`);
fs.writeFileSync(__dirname + "/ties.js", "var TIES = " + JSON.stringify(ties) + ";\n");
console.log("  wrote ties.js -- gecko.html is the other engine's answer");
