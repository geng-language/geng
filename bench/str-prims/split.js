// What `String.split` costs on JavaScript if it is Geng source over C13's
// codepoint-indexed `str_index_of` and `str_slice`, against the kernel's native
// `split` (docs/m1b-str-prim.md §Z3). The two primitives are written the way a
// JS backend has to write them: a codepoint index is converted to a code unit
// offset by counting the surrogate pairs before it, with §T15's regex, which
// V8 answers without reading a one-byte string.
//
//   node bench/str-prims/split.js
"use strict";

const pair = /[\uD800-\uDBFF][\uDC00-\uDFFF]/g;
const anyPair = /[\uD800-\uDBFF][\uDC00-\uDFFF]/;

// codepoint index -> unit offset
function unitOffset(s, cp) {
  if (!anyPair.test(s)) return cp;
  let u = 0, c = 0;
  while (c < cp && u < s.length) {
    const x = s.charCodeAt(u);
    u += x >= 0xd800 && x <= 0xdbff && u + 1 < s.length ? 2 : 1;
    c++;
  }
  return u;
}
// unit offset -> codepoint index
function cpIndex(s, u) {
  if (!anyPair.test(s)) return u;
  pair.lastIndex = 0;
  let pairs = 0, m;
  while ((m = pair.exec(s)) !== null && m.index + 2 <= u) pairs++;
  return u - pairs;
}
function str_length(s) { return cpIndex(s, s.length); }
function str_slice(s, i, j) { return s.slice(unitOffset(s, i), unitOffset(s, j)); }
function str_index_of(s, needle, from) {
  const u = s.indexOf(needle, unitOffset(s, from));
  return u < 0 ? -1 : cpIndex(s, u);
}

// `split` as Geng would write it over the three.
function gengSplit(sep, s) {
  const out = [];
  const n = str_length(sep);
  let i = 0;
  for (;;) {
    const k = str_index_of(s, sep, i);
    if (k < 0) { out.push(str_slice(s, i, str_length(s))); return out; }
    out.push(str_slice(s, i, k));
    i = k + n;
  }
}

// The same loop over primitives that take and give an opaque offset, which on
// JavaScript is a code unit offset and on a UTF-8 backend a byte offset: no
// conversion inside the loop, and one only where a public function answers a
// codepoint index.
function str_offset_end(s) { return s.length; }
function str_slice_at(s, a, b) { return s.slice(a, b); }
function str_find_at(s, needle, from) { return s.indexOf(needle, from); }
function str_offset_size(s) { return s.length; }
function offsetSplit(sep, s) {
  const out = [];
  const n = str_offset_size(sep);
  let i = 0;
  for (;;) {
    const k = str_find_at(s, sep, i);
    if (k < 0) { out.push(str_slice_at(s, i, str_offset_end(s))); return out; }
    out.push(str_slice_at(s, i, k));
    i = k + n;
  }
}

function time(f, reps) {
  f();
  const t0 = process.hrtime.bigint();
  for (let r = 0; r < reps; r++) f();
  return Number(process.hrtime.bigint() - t0) / 1e6 / reps;
}

const kinds = {
  "one-byte (ASCII)": "abcdefghi",
  "two-byte, no pairs (λ)": "abcdλfghi",
  "astral (😀)": "abcd😀fghi",
};
console.log("kind".padEnd(26), "size".padStart(8), "native ms".padStart(10), "index ms".padStart(10), "ratio".padStart(8), "offset ms".padStart(10), "ratio".padStart(6));
for (const [kind, word] of Object.entries(kinds)) {
  for (const words of [1000, 10000, 50000]) {
    const s = Array(words).fill(word).join(",");
    const want = JSON.stringify(s.split(","));
    const same = want === JSON.stringify(gengSplit(",", s)) && want === JSON.stringify(offsetSplit(",", s));
    const reps = words > 10000 ? 1 : 5;
    const a = time(() => s.split(","), reps);
    const b = time(() => gengSplit(",", s), reps);
    const c = time(() => offsetSplit(",", s), reps);
    console.log(kind.padEnd(26), String(s.length).padStart(8), a.toFixed(3).padStart(10), b.toFixed(1).padStart(10), (b / a).toFixed(0).padStart(8), c.toFixed(3).padStart(10), (c / a).toFixed(1).padStart(6), same ? "" : "DIFFERENT");
  }
}
