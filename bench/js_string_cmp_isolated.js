// The JavaScript backend's string comparison, one candidate per process
// (open-items.md, "The JavaScript backend's string comparison tests for
// surrogates at each call", measured 2026-11-26): run each of
//
//   node bench/js_string_cmp_isolated.js guarded
//   node bench/js_string_cmp_isolated.js scan
//   node bench/js_string_cmp_isolated.js hybrid
//
// in its own process, so no candidate's JIT state is another's
// (bench/js_string_cmp.js runs them all in one). `guarded` is `_Str_cmp` as
// Generate/CoreJS/Prim.hs emits it. `hybrid` is also fuzzed against code
// point order.
const which = process.argv[2];
const SURROGATE = /[\uD800-\uDFFF]/;
function scan(a, b) {
  if (a === b) return 0;
  var n = a.length < b.length ? a.length : b.length, i = 0;
  while (i < n && a.charCodeAt(i) === b.charCodeAt(i)) i++;
  if (i === n) return a.length < b.length ? -1 : 1;
  return a.codePointAt(i) < b.codePointAt(i) ? -1 : 1;
}
function guarded(a, b) {
  if (a === b) return 0;
  if (!SURROGATE.test(a) && !SURROGATE.test(b)) return a < b ? -1 : 1;
  return scan(a, b);
}
function hybrid(a, b) {
  if (a === b) return 0;
  var n = a.length < b.length ? a.length : b.length, k = n < 16 ? n : 16, i = 0;
  while (i < k && a.charCodeAt(i) === b.charCodeAt(i)) i++;
  if (i < k) return a.codePointAt(i) < b.codePointAt(i) ? -1 : 1;
  if (i === n) return a.length < b.length ? -1 : 1;
  if (!SURROGATE.test(a) && !SURROGATE.test(b)) return a < b ? -1 : 1;
  return scan(a, b);
}
const f = { guarded, scan, hybrid }[which];
function rnd(seed) { let x = seed; return () => (x = (x * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff; }
const r = rnd(7);
const word = () => Array.from({ length: 3 + Math.floor(r() * 8) }, () => String.fromCharCode(97 + Math.floor(r() * 26))).join("");
const sets = {
  "identifier keys, long shared prefix": Array.from({ length: 900 }, () => "Geng.Refine.Check.Walk.Case." + word()),
  "word_count keys": Array.from({ length: 900 }, word),
  "atom-like keys": Array.from({ length: 900 }, () => "n@" + word() + "^Int#" + Math.floor(r() * 1000)),
};
for (const [name, keys] of Object.entries(sets)) {
  let best = Infinity, sink = 0;
  for (let rep = 0; rep < 7; rep++) {
    const t0 = process.hrtime.bigint();
    for (let i = 0; i < keys.length; i++) for (let j = 0; j < keys.length; j++) sink += f(keys[i], keys[j]);
    const ms = Number(process.hrtime.bigint() - t0) / 1e6;
    if (ms < best) best = ms;
  }
  console.log(which.padEnd(8), name.padEnd(36), (best * 1e6 / (keys.length * keys.length)).toFixed(1), "ns/cmp", sink === 12345 ? "" : "");
}
// correctness: hybrid against Array.from order on random strings with astral and E000+ characters
if (which === "hybrid") {
  const cps = [0x61, 0x62, 0xe9, 0xffff, 0xe000, 0xd7ff, 0x1f642, 0x10000, 0x10ffff];
  const s = () => Array.from({ length: Math.floor(r() * 24) }, () => String.fromCodePoint(cps[Math.floor(r() * cps.length)])).join("");
  const ref = (a, b) => { const x = Array.from(a, (c) => c.codePointAt(0)), y = Array.from(b, (c) => c.codePointAt(0)); for (let i = 0; i < Math.min(x.length, y.length); i++) if (x[i] !== y[i]) return x[i] < y[i] ? -1 : 1; return x.length === y.length ? 0 : x.length < y.length ? -1 : 1; };
  let bad = 0;
  for (let k = 0; k < 400000; k++) { const a = s(), b = r() < 0.3 ? a + s() : s(); if (hybrid(a, b) !== ref(a, b)) bad++; }
  console.log("hybrid fuzz: 400000 pairs,", bad, "disagree");
}
