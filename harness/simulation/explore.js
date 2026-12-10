// Every path of a simulated run, by replay (geng-lang docs/m4-simulation.md
// §SM11): the prototype of Dgmk61's exhaustive search. Each run evaluates the
// bundle afresh, so it has its own scheduler, takes its choices from a prefix,
// and then the first option at each later point; the next prefix moves the
// last choice that has another option on to it. A delay bound k keeps only
// runs with at most k choices other than the first (Concuerror's bound).
// Usage: node explore.js BUNDLE JITTER [BOUND]
const fs = require("fs");
const [bundle, jitterArg, boundArg] = process.argv.slice(2);
const jitter = Number(jitterArg || 0); // a timer may fire up to this many ms late
const bound = boundArg === undefined ? Infinity : Number(boundArg);
let src = fs.readFileSync(bundle, "utf8");
const swap = (re, by) => { const n = src.replace(re, by); if (n === src) throw new Error("not found: " + re); src = n; };
swap(/function sleep\(time, succeed, fail\) \{[\s\S]*?\n\}\n/, "function sleep(time, succeed, fail) { return __sim.at(time + __sim.choose(__sim.jitter + 1), function () { succeed(); }); }\n");
swap(/function write\(text, succeed, fail\) \{[\s\S]*?\n\}\n/, "function write(text, succeed, fail) { __sim.out.push(text); return __sim.at(0, function () { succeed({}); }); }\n");
const load = new Function("module", "exports", "process", "__sim", src);
const quiet = { on() {}, once() {}, stdout: null, stderr: null, exit() {} };

// One run under a prefix of choices: what it chose at each point, out of how
// many options, and what it printed.
function run(prefix) {
  const taken = [];
  const sim = { now: 0, pending: [], out: [], jitter };
  sim.choose = function (of) {
    const option = taken.length < prefix.length ? prefix[taken.length] : 0;
    taken.push({ option, of });
    return option;
  };
  sim.at = function (delay, fire) {
    const ev = { at: sim.now + Math.max(0, delay), fire, live: true };
    sim.pending.push(ev);
    return function () { ev.live = false; };
  };
  const m = { exports: {} };
  load.call(m.exports, m, m.exports, quiet, sim);
  m.exports.Gren.Main.init({});
  for (;;) {
    sim.pending = sim.pending.filter((e) => e.live);
    if (sim.pending.length === 0) break;
    const t = Math.min(...sim.pending.map((e) => e.at));
    const due = sim.pending.filter((e) => e.at === t);
    const ev = due.length > 1 ? due[sim.choose(due.length)] : due[0];
    ev.live = false;
    sim.now = t;
    ev.fire();
  }
  return { taken, out: sim.out.join("").trim() };
}

const outcomes = new Map();
let prefix = [];
let runs = 0;
const start = process.hrtime.bigint();
for (;;) {
  const r = run(prefix);
  runs++;
  const seen = outcomes.get(r.out) || { runs: 0, first: r.taken.map((c) => c.option).join(",") };
  seen.runs++;
  outcomes.set(r.out, seen);
  let next = null;
  for (let i = r.taken.length - 1; i >= 0 && next === null; i--) {
    const departures = r.taken.slice(0, i).filter((c) => c.option > 0).length;
    if (r.taken[i].option + 1 < r.taken[i].of && departures + 1 <= bound) {
      next = r.taken.slice(0, i).map((c) => c.option).concat([r.taken[i].option + 1]);
    }
  }
  if (next === null) break;
  prefix = next;
}
const ms = Number(process.hrtime.bigint() - start) / 1e6;
console.log(`jitter ${jitter}, bound ${bound}: ${runs} runs in ${ms.toFixed(0)} ms (${(ms / runs).toFixed(2)} ms a run)`);
for (const [out, s] of outcomes) console.log(`  ${s.runs} runs: ${out}   (first by the choices [${s.first}])`);
