#!/usr/bin/env node
// D226's differential run (docs/m1b-json.md §O22): generated documents through
// `decodeString` with JavaScript's fast path (diff-fast) and without it
// (diff-geng, built with GENG_EXTERN_BODIES=1), compared line by line. Run by
// hand whenever core's src/Ext/Json.js changes. It is not a gate: a document that
// disagrees has to become a corpus row.
//
//   node differential.js [--seed N] [--count N] [--show N] [--keep FILE]
//
// It also loads core's src/Ext/Json.js itself and says, for each kind of
// document, how many the fast path took and how many it gave back, so a run that
// agrees can be seen to have gone through both paths.

"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { execFileSync } = require("child_process");

const here = __dirname;
const args = { seed: 1, count: 20000, show: 5, keep: null };
for (let i = 2; i < process.argv.length; i += 2) {
  const name = process.argv[i].replace(/^--/, "");
  if (!(name in args)) throw new Error("unknown option " + process.argv[i]);
  args[name] = name === "keep" ? process.argv[i + 1] : Number(process.argv[i + 1]);
}

// mulberry32
let state = args.seed >>> 0;
function random() {
  state = (state + 0x6d2b79f5) >>> 0;
  let t = state;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
const below = (n) => Math.floor(random() * n);
const pick = (xs) => xs[below(xs.length)];
const chance = (p) => random() < p;

// Keys, as they are written between the quotes. Index keys and near misses,
// names on Object.prototype, the same key by two spellings, and lone surrogates,
// which D209 makes U+FFFD, so that two different keys can become one.
const KEYS = [
  "a", "b", "\\u0061", "", "0", "1", "7", "4294967294", "4294967295", "00",
  "01", "-1", "1.5", " 1", "__proto__", "constructor", "hasOwnProperty",
  "\\ud800", "\\udc00", "\\ud800\\udc00", "\\udc00\\ud800", "\\ud83d", "\\ufffd",
  "\ufffd", "\u00e9", "\\u00e9", "\u{1f600}", "\\ud83d\\ude00", "\\u0000",
  "\\n", "\\\"", "\\\\", "\\/", "/",
];

// D214's edges, and the spellings around them.
const NUMBERS = [
  "0", "-0", "0e0", "-0.0", "0E-0", "1", "-1", "0.1", "1e308",
  "1.7976931348623157e308", "1.7976931348623158e308", "1.7976931348623159e308",
  "1e309", "1e400", "-1e400", "5e-324", "2.4703282292062328e-324",
  "2.4703282292062327e-324", "1e-400", "-1e-400", "9007199254740992",
  "9007199254740993", "-9007199254740993", "123456789012345678901234567890",
  "2147483647", "2147483648", "-2147483649", "4294967296", "1E+2", "1e-2",
  "0.30000000000000004", "100000000000000000000000", "1.00000000000000011102230246251565404236316680908203125",
];

function number() {
  if (chance(0.5)) return pick(NUMBERS);
  let s = chance(0.3) ? "-" : "";
  if (chance(0.3)) s += "0";
  else {
    s += String(1 + below(9));
    for (let n = below(chance(0.1) ? 30 : 6); n > 0; n--) s += String(below(10));
  }
  if (chance(0.4)) {
    s += ".";
    for (let n = 1 + below(chance(0.1) ? 30 : 5); n > 0; n--) s += String(below(10));
  }
  if (chance(0.3)) {
    s += pick(["e", "E"]) + pick(["", "+", "-"]);
    for (let n = 1 + below(3); n > 0; n--) s += String(below(10));
  }
  return s;
}

function hex4(c) {
  return c.toString(16).padStart(4, "0");
}

// A codepoint that may stand raw in a string: not a control, not a surrogate,
// and not U+0000, the separator.
function rawChar() {
  const r = random();
  if (r < 0.5) return String.fromCharCode(0x20 + below(0x5f)).replace(/["\\]/, "x");
  if (r < 0.6) return pick(["\u007f", "\u0080", "\u00a0", "\u2028", "\u2029", "\ufeff", "\uffff", "\ufffe"]);
  if (r < 0.85) {
    let c = 0xa0 + below(0xfff0 - 0xa0);
    if (c >= 0xd800 && c < 0xe000) c -= 0x800;
    return String.fromCharCode(c);
  }
  return String.fromCodePoint(0x10000 + below(0x100000));
}

function escape() {
  const r = random();
  if (r < 0.4) return pick(["\\\"", "\\\\", "\\/", "\\b", "\\f", "\\n", "\\r", "\\t"]);
  if (r < 0.6) return "\\u" + hex4(below(0x10000));
  if (r < 0.8) return "\\u" + hex4(0xd800 + below(0x800)); // a lone half, or half of a pair
  const cp = 0x10000 + below(0x100000) - 0x10000;
  const pair = "\\u" + hex4(0xd800 + (cp >> 10)) + "\\u" + hex4(0xdc00 + (cp & 0x3ff));
  return chance(0.2) ? pair.slice(6) + pair.slice(0, 6) : pair; // reversed, or not
}

function stringBody() {
  let s = "";
  for (let n = below(chance(0.1) ? 40 : 8); n > 0; n--) s += chance(0.35) ? escape() : rawChar();
  return s;
}

function ws() {
  if (!chance(0.25)) return "";
  let s = "";
  for (let n = 1 + below(3); n > 0; n--) s += pick([" ", "\t", "\n", "\r"]);
  return s;
}

function value(depth, keyed) {
  const r = random();
  const leaf = depth <= 0 || r < 0.35;
  if (leaf) {
    const l = random();
    if (l < 0.1) return pick(["null", "true", "false"]);
    if (l < 0.55) return number();
    return '"' + stringBody() + '"';
  }
  if (r < 0.6 && !keyed) {
    const items = [];
    for (let n = below(5); n > 0; n--) items.push(ws() + value(depth - 1, keyed) + ws());
    return "[" + (items.length ? items.join(",") : ws()) + "]";
  }
  const members = [];
  for (let n = below(keyed ? 6 : 4); n > 0; n--) {
    const key = keyed || chance(0.5) ? pick(KEYS) : stringBody();
    members.push(ws() + '"' + key + '"' + ws() + ":" + ws() + value(depth - 1, keyed && chance(0.7)) + ws());
  }
  return "{" + (members.length ? members.join(",") : ws()) + "}";
}

const INSERTS = [
  "{", "}", "[", "]", ":", ",", '"', "\\", " ", "0", "1", "9", "-", "+", ".", "e",
  "E", "t", "true", "false", "null", "nul", "x", "'", "\t", "\n", "\r", "\f", "\u000b",
  "\u0001", "\u001f", "\u00a0", "\ufeff", "\u2028", "\\u", "\\ud800", "\\x", "/*", "NaN",
  "Infinity", "0x1",
];

function mutate(doc) {
  for (let n = 1 + below(3); n > 0; n--) {
    const at = below(doc.length + 1);
    const r = random();
    if (r < 0.35) doc = doc.slice(0, at) + pick(INSERTS) + doc.slice(at);
    else if (r < 0.65) doc = doc.slice(0, at) + doc.slice(at + 1 + below(3));
    else if (r < 0.8) doc = doc.slice(0, at);
    else {
      const from = below(doc.length + 1);
      doc = doc.slice(0, at) + doc.slice(from, from + 1 + below(8)) + doc.slice(at);
    }
  }
  return doc;
}

function deep() {
  const depth = pick([500, 990 + below(30), 1500, 2000, 5000, 10000, 50000]);
  const opens = [];
  let s = ws();
  for (let i = 0; i < depth; i++) {
    const r = random();
    if (r < 0.5) { s += "["; opens.push("]"); }
    else { s += '{"' + (chance(0.02) ? pick(KEYS) : "k") + '":'; opens.push("}"); }
  }
  s += chance(0.9) ? value(2, false) : pick(['{"0":1}', '{"\\ud800":1,"\\udc00":2}', "01", "\u000b"]);
  s += opens.reverse().join("");
  return s;
}

const KINDS = [
  { name: "values", weight: 35, make: () => ws() + value(1 + below(5), false) + ws() },
  { name: "keys", weight: 15, make: () => value(2 + below(3), true) },
  { name: "numbers", weight: 10, make: () => "[" + Array.from({ length: 1 + below(6) }, number).join(",") + "]" },
  { name: "strings", weight: 10, make: () => "[" + Array.from({ length: 1 + below(6) }, () => '"' + stringBody() + '"').join(",") + "]" },
  { name: "bad space", weight: 5, make: () => { const d = value(2, false); const at = below(d.length + 1); return d.slice(0, at) + pick(["\f", "\u000b", "\u00a0", "\ufeff", "\u2028", "\u0085"]) + d.slice(at); } },
  { name: "mutated", weight: 23, make: () => mutate(pick(KINDS.slice(0, 4)).make()) },
  { name: "deep", weight: 2, make: deep },
];
const total = KINDS.reduce((n, k) => n + k.weight, 0);

const docs = [];
const kinds = [];
for (let i = 0; i < args.count; i++) {
  let r = below(total);
  const kind = KINDS.find((k) => (r -= k.weight) < 0);
  docs.push(kind.make());
  kinds.push(kind.name);
}
const input = docs.join("\u0000");
if (args.keep) fs.writeFileSync(args.keep, input);

// Which path each document takes, asked of core's own implementation.
const core = path.join(here, "../../../vendor/gren-lang/core/src/Ext/Json.js");
const parseWith = vm.runInThisContext("(function () {" + fs.readFileSync(core, "utf8") + "; return parseWith; })")();
const FOUND = {};
const NOT_FOUND = {};
const ident = (x) => x;
const counts = {};
for (let i = 0; i < docs.length; i++) {
  const c = (counts[kinds[i]] ||= { documents: 0, taken: 0, "JSON.parse refused": 0, "gave back": 0 });
  c.documents++;
  const answer = parseWith(null, ident, ident, ident, ident, ident, () => FOUND, NOT_FOUND, docs[i]);
  if (answer === FOUND) c.taken++;
  else {
    let parsed = true;
    try { JSON.parse(docs[i]); } catch (e) { parsed = false; }
    c[parsed ? "gave back" : "JSON.parse refused"]++;
  }
}

function run(program) {
  const out = execFileSync("node", [path.join(here, program)], {
    input, maxBuffer: 1 << 30, encoding: "utf8",
  });
  const lines = out.split("\n");
  lines.pop();
  if (lines.length !== docs.length) throw new Error(program + " wrote " + lines.length + " lines for " + docs.length + " documents");
  return lines;
}
const started = Date.now();
const fast = run("diff-fast");
const geng = run("diff-geng");

console.log(`seed ${args.seed}, ${docs.length} documents, ${input.length} UTF-16 units, both programs in ${Date.now() - started} ms`);
console.log("kind          documents   taken  JSON.parse refused  gave back  differ");
const differ = {};
const shown = [];
for (let i = 0; i < docs.length; i++) {
  if (fast[i] === geng[i]) continue;
  differ[kinds[i]] = (differ[kinds[i]] || 0) + 1;
  if (shown.length < args.show) shown.push(i);
}
for (const k of KINDS) {
  const c = counts[k.name];
  if (!c) continue;
  console.log(`${k.name.padEnd(13)} ${String(c.documents).padStart(9)} ${String(c.taken).padStart(7)} ${String(c["JSON.parse refused"]).padStart(19)} ${String(c["gave back"]).padStart(10)} ${String(differ[k.name] || 0).padStart(7)}`);
}
for (const i of shown) {
  console.log(`\ndocument ${i} (${kinds[i]}): ${JSON.stringify(docs[i].length > 300 ? docs[i].slice(0, 300) + "…" : docs[i])}`);
  console.log(`  fast path:   ${fast[i].slice(0, 300)}`);
  console.log(`  Geng parser: ${geng[i].slice(0, 300)}`);
}
const n = Object.values(differ).reduce((a, b) => a + b, 0);
console.log(n === 0 ? "\nevery document agrees" : `\n${n} documents differ`);
process.exitCode = n === 0 ? 0 : 1;
