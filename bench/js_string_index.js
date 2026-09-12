// Step 3 of `docs/m1b-str.md` §T10 · What does a codepoint index cost on JS?
//
// D8 says an index into a `String` is a codepoint index. `firstIndexOf`,
// `lastIndexOf` and `indices` are `str.indexOf`, `str.lastIndexOf` and a loop
// over `str.indexOf`, so all three answer in UTF-16 code units — which is
// `corpus/accept/string-index-units`, red on all five targets, and upstream's
// `core#148`. The search itself stays native; what step 3 adds is a conversion
// from the unit offset JavaScript hands back to the codepoint offset the
// caller was promised, and this measures what that conversion costs.
//
// The conversion is a subtraction: a codepoint offset is the unit offset minus
// the number of surrogate *pairs* that start before it, because a pair is the
// only thing that spends two units on one codepoint. A lone surrogate is one
// codepoint of one unit and must not be counted, which is why nothing here
// tests for a lead surrogate alone.
//
// One unit offset has no codepoint offset at all: the one between the two halves
// of a pair. `str.indexOf` can land there — a needle that begins with a trail
// surrogate matches the back half of an astral character — and a `String` can
// hold a lone surrogate today, both from a `\u{D800}` escape (§T12.4) and from
// `sliceUnits` cutting a pair. That question is settled separately and for
// free: whether an offset splits a pair is two `charCodeAt`s and no scan
// (`splitsPair` below), so the candidates here all answer the question that is
// left — the codepoint offset of an offset that does not split one.
//
// The candidates, all of which answer the codepoint offset for a unit offset:
//
//   units       no conversion. The answer we have, and the ceiling.
//   scan        charCodeAt over the prefix, counting pairs. One interpreted
//               loop per unit of the prefix, which is the thing to beat.
//   guarded     a regex test for any surrogate in the whole string; the unit
//               offset unchanged when there is none, `scan` when there is.
//               §T13.3's shape, which is what step 2 shipped.
//   pairScan    a /[\uD800-\uDBFF][\uDC00-\uDFFF]/g exec loop, counting matches
//               that start before the offset and stopping at the first one that
//               does not. Native scanning, no allocation, and it stops early.
//   arrayFrom   Array.from(str.slice(0, i)).length — the obvious correct one,
//               and the one that allocates twice.
//
// The shape that separates them is how far into the string the match is, which
// is the opposite of §T13.2's: there the cost was the *shared prefix* of two
// keys, here it is the prefix of the haystack that the match sits behind. A
// parser calling `findSubString` on a 30 KB module is the realistic bad case,
// and it is the one `geng fmt` runs on every corpus source.
//
// Run: node bench/js_string_index.js

const REPS = 5;

// ---------- the candidates ----------

function toCodepointUnits(str, i) {
  return i;
}

// Whether a unit offset falls between the halves of a surrogate pair. Two units
// decide it, so no candidate below has to carry the question.
function splitsPair(str, i) {
  if (i <= 0 || i >= str.length) return false;
  const c = str.charCodeAt(i - 1);
  if (c < 0xd800 || c > 0xdbff) return false;
  const d = str.charCodeAt(i);
  return d >= 0xdc00 && d <= 0xdfff;
}

function toCodepointScan(str, i) {
  let pairs = 0;
  for (let k = 0; k < i; k++) {
    const c = str.charCodeAt(k);
    if (c >= 0xd800 && c <= 0xdbff) {
      const d = str.charCodeAt(k + 1);
      if (d >= 0xdc00 && d <= 0xdfff) {
        pairs++;
        k++;
      }
    }
  }
  return i - pairs;
}

const SURROGATE = /[\uD800-\uDFFF]/;

function toCodepointGuarded(str, i) {
  if (!SURROGATE.test(str)) return i;
  return toCodepointScan(str, i);
}

const PAIR = /[\uD800-\uDBFF][\uDC00-\uDFFF]/g;

function toCodepointPairScan(str, i) {
  PAIR.lastIndex = 0;
  let pairs = 0;
  let m;
  while ((m = PAIR.exec(str)) !== null && m.index + 2 <= i) pairs++;
  return i - pairs;
}

function toCodepointArrayFrom(str, i) {
  return Array.from(str.slice(0, i)).length;
}

const CANDIDATES = [
  ["units (wrong)", toCodepointUnits],
  ["scan", toCodepointScan],
  ["guarded", toCodepointGuarded],
  ["pairScan", toCodepointPairScan],
  ["arrayFrom", toCodepointArrayFrom],
];

// ---------- correctness, before speed ----------
//
// `Array.from(str.slice(0, i)).length` is the definition; every row states the
// string, the unit offset, and the codepoint offset it must produce. The rows
// with a lone surrogate are the ones a pair-counter gets wrong if it counts
// lead surrogates instead of pairs.

const CLEF = "\u{1D11E}"; // U+1D11E, two units
const LONE_LEAD = "\uD834";
const LONE_TRAIL = "\uDD1E";

const CASES = [
  ["abc", 0, 0],
  ["abc", 3, 3],
  [CLEF + "ab", 0, 0],
  [CLEF + "ab", 2, 1], // just past the clef: unit 2 is codepoint 1
  [CLEF + "ab", 3, 2],
  [CLEF + "ab", 4, 3],
  ["a" + CLEF + "b", 3, 2],
  [CLEF + CLEF, 4, 2],
  [LONE_LEAD + "ab", 1, 1], // a lone lead surrogate is one codepoint of one unit
  [LONE_LEAD + "ab", 3, 3],
  [LONE_TRAIL + "ab", 2, 2],
  [LONE_LEAD + LONE_LEAD + "a", 2, 2], // two leads in a row are not a pair
  [LONE_TRAIL + CLEF, 3, 2],
  ["", 0, 0],
];

// `splitsPair` is its own question and its own rows: the offsets below are the
// ones no candidate above is asked about.
const SPLIT_CASES = [
  ["abc", 1, false],
  [CLEF, 0, false],
  [CLEF, 1, true],
  [CLEF, 2, false],
  [CLEF + "ab", 1, true],
  ["a" + CLEF + "b", 2, true],
  ["a" + CLEF + "b", 3, false],
  [CLEF + CLEF, 3, true],
  [LONE_LEAD + LONE_TRAIL, 1, true], // adjacency makes a pair, not origin
  [LONE_LEAD + LONE_LEAD, 1, false],
  [LONE_TRAIL + LONE_TRAIL, 1, false],
  ["", 0, false],
];

function reference(str, i) {
  return Array.from(str.slice(0, i)).length;
}

function checkSplits() {
  const wrong = SPLIT_CASES.filter(([s, i, want]) => splitsPair(s, i) !== want);
  console.log(
    `${"splitsPair".padEnd(16)} ${
      wrong.length === 0 ? `all ${SPLIT_CASES.length} rows` : `${wrong.length} WRONG`
    }`,
  );
  return wrong.length;
}

function check() {
  let bad = 0;
  for (const [name, f] of CANDIDATES) {
    const wrong = CASES.filter(([s, i, want]) => f(s, i) !== want);
    const label = wrong.length === 0 ? `all ${CASES.length} rows` : `${wrong.length} WRONG`;
    console.log(`${name.padEnd(16)} ${label}`);
    if (name !== "units (wrong)") bad += wrong.length;
  }
  return bad;
}

// ---------- correctness, past the rows a human thought of ----------

const ALPHABET = ["a", "b", "\u{D7FF}", "\u{E000}", CLEF, "\u{10FFFF}", LONE_LEAD, LONE_TRAIL];

function randomString(maxParts) {
  let s = "";
  const k = Math.floor(Math.random() * (maxParts + 1));
  for (let i = 0; i < k; i++) s += ALPHABET[Math.floor(Math.random() * ALPHABET.length)];
  return s;
}

const FUZZ_ROUNDS = 200000;

function fuzz() {
  let bad = 0;
  let n = 0;
  const counts = new Map(CANDIDATES.map(([name]) => [name, 0]));
  for (let t = 0; t < FUZZ_ROUNDS; t++) {
    const s = randomString(8);
    let i = Math.floor(Math.random() * (s.length + 1));
    if (splitsPair(s, i)) i--; // not a question these candidates are asked
    const want = reference(s, i);
    n++;
    for (const [name, f] of CANDIDATES) {
      if (f(s, i) !== want) counts.set(name, counts.get(name) + 1);
    }
  }
  for (const [name] of CANDIDATES) {
    const wrong = counts.get(name);
    console.log(`${name.padEnd(16)} ${wrong === 0 ? "agrees" : `${wrong} WRONG`}`);
    if (name !== "units (wrong)") bad += wrong;
  }
  console.log(`(${n.toLocaleString()} offsets, none of them splitting a pair)`);
  return bad;
}

// ---------- workloads ----------
//
// A haystack, a unit offset, and the question of how much of the haystack sits
// in front of it. "source" is module-shaped: 30 KB of identifier-ish text, which
// is what `String.Parser.Advanced.findSubString` is handed by `geng fmt`.
//
// **Every shape is a set of distinct haystacks, cycled**, so that a repeated
// (string, offset) pair cannot be answered from a cache. That was worth doing
// and it is not where the surprising number came from: a surrogate search over
// a 30 KB string really does take about 50 nanoseconds, and the reason is the
// representation. V8 stores a string whose every character is at or below 0xFF
// in one byte per character, and no such string can contain a surrogate — so
// `/[\uD800-\uDFFF]/.test` and `indexOf` of a surrogate are decided from the
// string's kind and never read it. Measured on 1000 distinct 30 KB strings:
//
//   one-byte (Latin-1)          test 0.049 us   PAIR.exec 0.061 us
//   two-byte, no surrogates     test 19.5 us    PAIR.exec 19.6 us
//
// Four hundred times, and the line it falls on is "does this string contain a
// character above U+00FF", not "does it contain a surrogate". So the shapes
// below include a two-byte source with no surrogates in it, which is the one
// where a guard pays full price and gets nothing — and which is what a Gren
// module with one CJK string literal in it is.

const VARIANTS = 64;

function asciiSource(bytes, seed) {
  let s = "";
  while (s.length < bytes) {
    s += `gren_lang_core_Basics_compare${seed} x y =\n    Utils.compare x y\n\n`;
  }
  return s.slice(0, bytes);
}

function sprinkleAstral(s, everyNChars) {
  let out = "";
  for (let i = 0; i < s.length; i++) {
    out += s[i];
    if (i % everyNChars === everyNChars - 1) out += CLEF;
  }
  return out;
}

function variants(build) {
  const out = [];
  for (let v = 0; v < VARIANTS; v++) out.push(build(v));
  return out;
}

const SOURCES = variants((v) => asciiSource(30000, v));
const SOURCES_ASTRAL = variants((v) => sprinkleAstral(asciiSource(30000, v), 500));
const SOURCES_TWO_BYTE = variants((v) => asciiSource(30000, v).slice(0, 29999) + "\u4E2D");
const LINES = variants((v) => `module String${v} exposing (String)`);

const SHAPES = [
  ["ascii 30 KB, offset near the start", SOURCES, (s) => 40],
  ["ascii 30 KB, offset near the end", SOURCES, (s) => s.length - 40],
  ["two-byte 30 KB, no surrogates, offset near the end", SOURCES_TWO_BYTE, (s) => s.length - 40],
  ["astral every 500, offset near the end", SOURCES_ASTRAL, (s) => s.length - 40],
  ["short ascii line, offset at the end", LINES, (s) => s.length],
];

function timeIt(f) {
  let best = Infinity;
  let res;
  for (let r = 0; r < REPS; r++) {
    const t0 = process.hrtime.bigint();
    res = f();
    const t1 = process.hrtime.bigint();
    const ms = Number(t1 - t0) / 1e6;
    if (ms < best) best = ms;
  }
  return { best, res };
}

const CONVERSIONS = 2000;

function repeatedly(strings, offsetOf, f) {
  const offsets = strings.map(offsetOf);
  return () => {
    let acc = 0;
    for (let r = 0; r < CONVERSIONS; r++) {
      const k = r % strings.length;
      acc += f(strings[k], offsets[k]);
    }
    return acc;
  };
}

console.log(`node ${process.version}, best of ${REPS}\n`);
console.log(`-- correctness: ${CASES.length} stated rows, and ${SPLIT_CASES.length} for the split test --`);
const bad = check() + checkSplits();

console.log("\n-- correctness: random strings and offsets against `Array.from` --");
const badFuzz = fuzz();

if (bad + badFuzz > 0) {
  console.log("\na candidate is wrong; the timings below are meaningless");
  process.exit(1);
}

for (const [shape, strings, offsetOf] of SHAPES) {
  console.log(
    `\n-- ${shape}: ${CONVERSIONS.toLocaleString()} conversions over ${strings.length} distinct strings --`,
  );
  const rows = CANDIDATES.map(([name, f]) => ({
    name,
    ...timeIt(repeatedly(strings, offsetOf, f)),
  }));
  const base = rows[0].best;
  for (const row of rows) {
    const us = (row.best * 1000) / CONVERSIONS;
    console.log(
      `${row.name.padEnd(16)} ${row.best.toFixed(1).padStart(8)} ms   ${us
        .toFixed(3)
        .padStart(8)} us/conv   ${(row.best / base).toFixed(1)}x units`,
    );
  }
}

// ---------- `indices`, where the choice is per-match or one walk ----------
//
// `indices` answers every match, so converting each one on its own is a prefix
// walk per match and quadratic in the string. The unit offsets come out
// increasing, so one walk with a running count converts all of them.

function indicesPerMatch(sub, str, toCodepoint) {
  const out = [];
  const subLen = sub.length;
  if (subLen < 1) return out;
  let i = 0;
  while ((i = str.indexOf(sub, i)) > -1) {
    out.push(toCodepoint(str, i));
    i += subLen;
  }
  return out;
}

function indicesPairWalk(sub, str) {
  const out = [];
  const subLen = sub.length;
  if (subLen < 1) return out;
  const units = [];
  let i = 0;
  while ((i = str.indexOf(sub, i)) > -1) {
    units.push(i);
    i += subLen;
  }
  PAIR.lastIndex = 0;
  let m = PAIR.exec(str);
  let pairs = 0;
  for (const u of units) {
    while (m !== null && m.index + 2 <= u) {
      pairs++;
      m = PAIR.exec(str);
    }
    out.push(u - pairs);
  }
  return out;
}

function indicesOneWalk(sub, str) {
  const out = [];
  const subLen = sub.length;
  if (subLen < 1) return out;
  let i = 0;
  let at = 0; // unit offset the walk has reached
  let pairs = 0;
  while ((i = str.indexOf(sub, i)) > -1) {
    while (at < i) {
      const c = str.charCodeAt(at);
      if (c >= 0xd800 && c <= 0xdbff) {
        const d = str.charCodeAt(at + 1);
        if (d >= 0xdc00 && d <= 0xdfff) {
          pairs++;
          at++;
        }
      }
      at++;
    }
    out.push(i - pairs);
    i += subLen;
  }
  return out;
}

const INDICES_CALLS = 8;

console.log(
  `\n-- \`indices "\\n"\` over the 30 KB sources, ${INDICES_CALLS} calls over distinct strings --`,
);
{
  for (const [label, strings] of [
    ["ascii", SOURCES],
    ["two-byte, no surrogates", SOURCES_TWO_BYTE],
    ["astral every 500", SOURCES_ASTRAL],
  ]) {
    const want = indicesPerMatch("\n", strings[0], toCodepointArrayFrom);
    const ways = [
      ["units (wrong)", (str) => indicesPerMatch("\n", str, toCodepointUnits)],
      ["per match, scan", (str) => indicesPerMatch("\n", str, toCodepointScan)],
      ["per match, guarded", (str) => indicesPerMatch("\n", str, toCodepointGuarded)],
      ["per match, pairScan", (str) => indicesPerMatch("\n", str, toCodepointPairScan)],
      ["one walk", (str) => indicesOneWalk("\n", str)],
      ["pair walk", (str) => indicesPairWalk("\n", str)],
    ];
    console.log(`  ${label}: ${want.length} matches per call`);
    for (const [name, f] of ways) {
      const got = f(strings[0]);
      const agrees = got.length === want.length && got.every((v, k) => v === want[k]);
      const { best } = timeIt(() => {
        let acc = 0;
        for (let r = 0; r < INDICES_CALLS; r++) acc += f(strings[r % strings.length]).length;
        return acc;
      });
      console.log(
        `  ${name.padEnd(22)} ${best.toFixed(1).padStart(8)} ms   ${
          agrees ? "agrees" : "WRONG"
        }`,
      );
    }
  }
}
