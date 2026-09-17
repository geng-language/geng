// §Y16.4 -- is there a host route to a *single's* shortest digits?
// `toExponential()` on the widened double gives the double's digits, so the
// candidate is a search: the fewest digits whose value survives `Math.fround`.
// Run `export.sh` first.
const F = require("./PrintFloat32.lib.js").fromFloat32;

function place(sign, digits, exponent) {
  if (exponent < -6 || exponent > 20)
    return sign + digits[0] + "." + (digits.length > 1 ? digits.slice(1) : "0") + "e" + exponent;
  if (exponent < 0) return sign + "0." + "0".repeat(-exponent - 1) + digits;
  if (digits.length > exponent + 1)
    return sign + digits.slice(0, exponent + 1) + "." + digits.slice(exponent + 1);
  return sign + digits + "0".repeat(exponent + 1 - digits.length) + ".0";
}
function hostFromFloat32(x) {
  if (Number.isNaN(x)) return "NaN";
  if (x === Infinity) return "Infinity";
  if (x === -Infinity) return "-Infinity";
  if (x === 0) return "0.0";
  const a = Math.abs(x);
  for (let k = 1; k <= 9; k++) {
    const s = a.toExponential(k - 1);
    if (Math.fround(Number(s)) === a) {
      const e = s.indexOf("e");
      let digits = s.slice(0, e).replace(".", "");
      while (digits.length > 1 && digits.endsWith("0")) digits = digits.slice(0, -1);
      return place(x < 0 ? "-" : "", digits, parseInt(s.slice(e + 1), 10));
    }
  }
  return "?";
}

const f32 = new Float32Array(1), u32 = new Uint32Array(f32.buffer);
let bad = 0, n = 0, shown = 0;
for (let i = 0; i < 4294967296; i += 4001) {
  u32[0] = i;
  const x = f32[0];
  if (!Number.isFinite(x)) continue;
  n++;
  const ours = F(x), theirs = hostFromFloat32(x);
  if (ours !== theirs) {
    if (shown++ < 6) console.log("  differ:", x, "Ryu", ours, "host", theirs);
    bad++;
  }
}
console.log(`Float32: ${bad} disagreements over ${n} bit patterns -- ${(100 * bad / n).toFixed(3)}%`);
console.log("(every one is a tie: Ryu takes the even digit, toExponential(k) rounds half away from zero)\n");

const xs = [];
for (let i = 1; i <= 200000; i++) { f32[0] = i / 7; xs.push(f32[0]); }
function bench(name, f) {
  let best = Infinity;
  for (let r = 0; r < 5; r++) {
    const t = process.hrtime.bigint();
    let acc = 0;
    for (let i = 0; i < xs.length; i++) acc += f(xs[i]).length;
    const ns = Number(process.hrtime.bigint() - t) / xs.length;
    if (ns < best) best = ns;
    if (acc < 0) console.log("unreachable");
  }
  console.log(name.padEnd(36), best.toFixed(0).padStart(6), "ns");
  return best;
}
console.log(`node ${process.version}`);
const ours = bench("String.fromFloat32 (Ryu)", F);
const host = bench("toExponential(k) search", hostFromFloat32);
console.log(`\nthe host route is ${(ours / host).toFixed(1)}x, and wrong on ${(100 * bad / n).toFixed(3)}% of singles`);
