// §FD3: what the Geng `log` costs on JavaScript, against the host's, what a word
// primitive would save (BenchWords.lib.js, see words.py), and what the same
// `e_log.c` costs written by hand -- the floor, which separates fdlibm's cost
// from what the compiled Geng adds. Run build.sh, which builds all of them.
const Built = require("./Bench.lib.js");
const Words = require("./BenchWords.lib.js");
const Hand = require("./handjs.js");
const Typed = require("./handtyped.js");
const N = 1000000, xs = [];
for (let i = 1; i <= N; i++) xs.push(i / 7 + 0.001);
function bench(name, f) {
  let best = Infinity;
  for (let r = 0; r < 7; r++) {
    const t = process.hrtime.bigint();
    let acc = 0;
    for (let i = 0; i < N; i++) acc += f(xs[i]);
    const ns = Number(process.hrtime.bigint() - t) / N;
    if (ns < best) best = ns;
    if (acc === 42) console.log("unreachable");
  }
  console.log(name.padEnd(44), best.toFixed(1).padStart(7), "ns");
  return best;
}
console.log(`node ${process.version}\n`);
const host = bench("host Math.log", Math.log);
const built = bench("Geng log, as compiled (Math.toBits, BigInt)", Built.log);
const words = bench("Geng log, words through a DataView", Words.log);
const core = bench("core's Math.Fdlibm.log, D391's words", Built.coreLog);
const hand = bench("e_log.c by hand in JavaScript, DataView", Hand.log);
const typed = bench("e_log.c by hand, typed-array words", Typed.log);
const bits = bench("  Math.toBits alone", x => Number(Built.toBits(x) & 1n));
console.log(`\nas compiled: ${(built / host).toFixed(1)}x the host; with a word primitive: ${(words / host).toFixed(1)}x; core: ${(core / host).toFixed(1)}x; by hand: ${(hand / host).toFixed(1)}x; typed arrays: ${(typed / host).toFixed(1)}x`);
