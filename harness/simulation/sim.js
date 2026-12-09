// A deterministic simulation of core's sleep and console externs, for a
// survey (geng-lang docs/m4-simulation.md). Usage: node sim.js BUNDLE SEED
const fs = require("fs");
const [bundle, seedArg, jitterArg] = process.argv.slice(2);
const jitter = Number(jitterArg || 0); // a timer may fire up to this many ms late
let seed = Math.imul((Number(seedArg) >>> 0) ^ 0x9e3779b9, 0x85ebca6b) >>> 0 || 1; // scrambled: xorshift's first values from a small seed are small
function rand() { // xorshift32
  seed ^= seed << 13; seed >>>= 0; seed ^= seed >>> 17; seed ^= seed << 5; seed >>>= 0;
  return seed / 4294967296;
}
const sim = { now: 0, pending: [], out: [], fired: 0 };
sim.at = function (delay, fire) {
  const ev = { at: sim.now + Math.max(0, delay), fire, live: true };
  sim.pending.push(ev);
  return function () { ev.live = false; };
};
sim.late = function () { return Math.floor(rand() * (jitter + 1)); };
global.__sim = sim;
let src = fs.readFileSync(bundle, "utf8");
const swap = (re, by) => { const n = src.replace(re, by); if (n === src) throw new Error("not found: " + re); src = n; };
swap(/function sleep\(time, succeed, fail\) \{[\s\S]*?\n\}\n/, "function sleep(time, succeed, fail) { return __sim.at(time + __sim.late(), function () { succeed(); }); }\n");
swap(/function write\(text, succeed, fail\) \{[\s\S]*?\n\}\n/, "function write(text, succeed, fail) { __sim.out.push(text); return __sim.at(0, function () { succeed({}); }); }\n");
const m = { exports: {} };
new Function("module", "exports", "process", src).call(m.exports, m, m.exports, { on() {}, once() {}, stdout: null, stderr: null, exit() {} });
m.exports.Gren.Main.init({});
while (sim.pending.some((e) => e.live)) {
  const live = sim.pending.filter((e) => e.live);
  const t = Math.min(...live.map((e) => e.at));
  const due = live.filter((e) => e.at === t);
  const ev = due[Math.floor(rand() * due.length)]; // the seed orders what is due at once
  ev.live = false;
  sim.pending = sim.pending.filter((e) => e.live);
  sim.now = t; sim.fired++;
  ev.fire();
}
process.stdout.write(sim.out.join("").replace(/\n/g, " | ") + " (virtual " + sim.now + " ms, " + sim.fired + " events)\n");
