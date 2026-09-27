// Idiomatic JavaScript for geng/src/Work.geng's workloads: the ceiling, not a
// peer, since `Map` is a hash map and D444 keeps `Dict` an ordered tree.
// `node ref.js WORKLOAD` runs it `rounds` times, as geng/src/<WORKLOAD>.geng does.
"use strict";
const rounds = 20;
function text(n) {
  const a = [];
  for (let i = 0; i < n; i++) a.push("w" + (((i * 7919) % 5000) + 1));
  return a.join(" ");
}
function fib(n) { return n < 2 ? n : (fib(n - 1) + fib(n - 2)) | 0; }
const work = {
  Base: (t) => t.length,
  Fib: () => fib(32),
  MapSum: () => {
    const m = new Map();
    for (let i = 1; i <= 200000; i++) m.set(i, i % 1000);
    let s = 0;
    for (const v of m.values()) s += v;
    return s;
  },
  SplitCount: (t) => t.split(" ").length,
  WordCount: (t) => {
    const m = new Map();
    for (const w of t.split(" ")) m.set(w, (m.get(w) || 0) + 1);
    return m.size;
  },
};
const name = process.argv[2];
const t = text(200000);
let acc = 0;
if (name === "Base") acc = work.Base(t);
else for (let r = 0; r < rounds; r++) acc += work[name](t);
console.log(acc);
