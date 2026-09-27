// Step 2 of `docs/m1b-str.md` §T10 · What does codepoint order cost on JS?
//
// D8 says `compare` at a `String` is codepoint order. On JavaScript a string is
// UTF-16, and `<` reads code units, so every astral character sorts below every
// character in U+E000–U+FFFF — which is `corpus/accept/string-compare-codepoint-order`,
// red on all five targets, and upstream's `core#143`. The fix is one instance
// body; what it should call is what this measures.
//
// The four candidates, all of which answer -1/0/1:
//
//   native      a < b, the answer we have. Wrong, and the speed ceiling.
//   scan        walk code units to the first difference, then compare the
//               codepoints at that index. `codePointAt` is what makes it right:
//               at the first differing unit, a lead surrogate reads as the whole
//               astral codepoint and a BMP unit as itself.
//   guarded     a regex test for any surrogate in either string; `<` when there
//               is none, `scan` when there is. Native scan, two of them, against
//               one interpreted loop.
//   codepoints  Array.from both and compare pairwise — the obvious correct one,
//               and the one that allocates.
//
// Workloads matter more than usual here, because the answer depends on how long
// the common prefix is: `scan`'s loop pays for the prefix and `native` does not.
// Identifier-shaped keys with a shared namespace are the realistic bad case, and
// they are also what a `Dict String v` in this compiler holds.
//
// Run: node bench/js_string_cmp.js
//
// `guarded` is what shipped, 2026-09-12: `_String_compare` in
// `Gren/Kernel/String.js` is this body with `Basics.LT`/`EQ`/`GT` in place of
// -1/0/1 (§T14). The fuzz below is why the transcription is trusted.

const REPS = 5;

// ---------- the candidates ----------

function cmpNative(a, b) {
  return a === b ? 0 : a < b ? -1 : 1;
}

function cmpScan(a, b) {
  if (a === b) return 0;
  const n = a.length < b.length ? a.length : b.length;
  let i = 0;
  while (i < n && a.charCodeAt(i) === b.charCodeAt(i)) i++;
  if (i === n) return a.length < b.length ? -1 : 1;
  return a.codePointAt(i) < b.codePointAt(i) ? -1 : 1;
}

const SURROGATE = /[\uD800-\uDFFF]/;

function cmpGuarded(a, b) {
  if (a === b) return 0;
  if (!SURROGATE.test(a) && !SURROGATE.test(b)) return a < b ? -1 : 1;
  return cmpScan(a, b);
}

function cmpCodepoints(a, b) {
  if (a === b) return 0;
  const xs = Array.from(a);
  const ys = Array.from(b);
  const n = xs.length < ys.length ? xs.length : ys.length;
  for (let i = 0; i < n; i++) {
    if (xs[i] !== ys[i]) {
      return xs[i].codePointAt(0) < ys[i].codePointAt(0) ? -1 : 1;
    }
  }
  return xs.length === ys.length ? 0 : xs.length < ys.length ? -1 : 1;
}

// Added 2026-09-26 for `docs/pre-m3-js.md` §JS3, where `guarded`'s two regex
// tests are a tenth of `bench/js-languages`' word count:
//
//   lift        `scan` with `charCodeAt` at the difference, a surrogate lifted
//               above U+FFFF. Two well-formed strings that agree up to i agree
//               on whether i is inside a pair, so that is codepoint order.
//   bounded     `lift` over the first 16 units; `guarded` when they are all
//               equal, so a long shared prefix costs what it costs `guarded`.

function lifted(u) {
  return u >= 0xd800 && u <= 0xdfff ? u + 0x10000 : u;
}

function cmpLift(a, b) {
  if (a === b) return 0;
  const n = a.length < b.length ? a.length : b.length;
  let i = 0;
  while (i < n && a.charCodeAt(i) === b.charCodeAt(i)) i++;
  if (i === n) return a.length < b.length ? -1 : 1;
  return lifted(a.charCodeAt(i)) < lifted(b.charCodeAt(i)) ? -1 : 1;
}

function cmpBounded(a, b) {
  if (a === b) return 0;
  const n = a.length < b.length ? a.length : b.length;
  const k = n < 16 ? n : 16;
  let i = 0;
  while (i < k && a.charCodeAt(i) === b.charCodeAt(i)) i++;
  if (i < k) return lifted(a.charCodeAt(i)) < lifted(b.charCodeAt(i)) ? -1 : 1;
  if (i === n) return a.length < b.length ? -1 : 1;
  return cmpGuarded(a, b);
}

const CANDIDATES = [
  ["native (wrong)", cmpNative],
  ["scan", cmpScan],
  ["guarded", cmpGuarded],
  ["codepoints", cmpCodepoints],
  ["lift", cmpLift],
  ["bounded", cmpBounded],
];

// ---------- correctness, before speed ----------
//
// Every row is a pair whose codepoint order is stated. The three with an astral
// character on one side are the rows `native` gets wrong; the rest are there so
// that a candidate cannot pass by answering the hard cases and breaking the easy
// ones.

const CASES = [
  ["a", "b", -1],
  ["b", "a", 1],
  ["a", "a", 0],
  ["", "a", -1],
  ["ab", "abc", -1],
  ["abc", "ab", 1],
  ["\u{FFFE}", "\u{10000}", -1], // U+FFFE < U+10000; unit order says otherwise
  ["\u{10000}", "\u{FFFE}", 1],
  ["\u{10FFFF}", "\u{FFFE}", 1],
  ["A", "\u{FFFE}", -1],
  ["\u{1F600}", "\u{1F601}", -1], // same lead surrogate, trails differ
  ["\u{1F600}", "\u{1F600}", 0],
  ["x\u{10000}", "x\u{FFFE}", 1], // the difference is not at index 0
  ["\u{E000}", "\u{1F600}", -1],
  ["caf\u{E9}", "cafe", 1], // é is U+00E9, after 'e'
];

function check() {
  let bad = 0;
  for (const [name, f] of CANDIDATES) {
    const wrong = CASES.filter(([a, b, want]) => f(a, b) !== want);
    const label = wrong.length === 0 ? "all 15 rows" : `${wrong.length} WRONG`;
    console.log(`${name.padEnd(16)} ${label}`);
    if (name !== "native (wrong)") bad += wrong.length;
  }
  return bad;
}

// ---------- correctness, past the rows a human thought of ----------
//
// Fifteen stated pairs say a candidate handles the cases this file had in mind.
// They cannot say it handles the ones it did not. So: random strings over an
// alphabet that straddles every boundary that matters — the last BMP unit before
// the surrogate block, the first after it, the non-characters, the ends of the
// astral range — checked against `Array.from`, which is codepoint order by
// construction. Three in ten pairs are built so that one string extends the
// other, because a shared prefix running out is the branch the stated rows reach
// exactly once.

const ALPHABET = [
  "",
  "a",
  "b",
  "A",
  "\u{D7FF}", // last unit below the surrogate block
  "\u{E000}", // first above it
  "\u{FFFD}",
  "\u{FFFE}",
  "\u{FFFF}",
  "\u{10000}", // first astral
  "\u{10001}",
  "\u{1F600}",
  "\u{10FFFF}", // last
  "\u{E9}",
  "\u{4E2D}",
];

function reference(a, b) {
  const xs = Array.from(a);
  const ys = Array.from(b);
  const n = xs.length < ys.length ? xs.length : ys.length;
  for (let i = 0; i < n; i++) {
    const p = xs[i].codePointAt(0);
    const q = ys[i].codePointAt(0);
    if (p !== q) return p < q ? -1 : 1;
  }
  return xs.length === ys.length ? 0 : xs.length < ys.length ? -1 : 1;
}

function randomString(maxChars) {
  let s = "";
  const k = Math.floor(Math.random() * (maxChars + 1));
  for (let i = 0; i < k; i++) {
    s += ALPHABET[Math.floor(Math.random() * ALPHABET.length)];
  }
  return s;
}

const FUZZ_ROUNDS = 400000;

function fuzz() {
  // Every ordered pair of the alphabet and of two-character strings over it,
  // which is exhaustive at the sizes where exhaustive is possible.
  const small = ALPHABET.slice();
  for (const x of ALPHABET) {
    for (const y of ALPHABET) small.push(x + y);
  }

  let bad = 0;
  let pairs = 0;
  for (const [name, f] of CANDIDATES) {
    let wrong = 0;
    let asym = 0;
    let n = 0;
    for (const a of small) {
      for (const b of small) {
        n++;
        if (f(a, b) !== reference(a, b)) wrong++;
        if (f(a, b) !== -f(b, a)) asym++;
      }
    }
    for (let t = 0; t < FUZZ_ROUNDS; t++) {
      const a = randomString(6);
      const b = Math.random() < 0.3 ? a + randomString(2) : randomString(6);
      n++;
      if (f(a, b) !== reference(a, b)) wrong++;
      if (f(a, b) !== -f(b, a)) asym++;
    }
    pairs = n;
    const label =
      wrong === 0 && asym === 0
        ? "agrees"
        : `${wrong} WRONG, ${asym} not antisymmetric`;
    console.log(`${name.padEnd(16)} ${label}`);
    if (name !== "native (wrong)") bad += wrong + asym;
  }
  console.log(`(${pairs.toLocaleString()} pairs each)`);
  return bad;
}

// ---------- workloads ----------

function ascii(n, prefix) {
  const out = [];
  for (let i = 0; i < n; i++) {
    out.push(prefix + i.toString(36).padStart(6, "0"));
  }
  return out;
}

function withAstral(strings) {
  return strings.map((s, i) => (i % 8 === 0 ? s + "\u{1F600}" : s));
}

const PAIRS = {
  "short ascii": ascii(2000, "k"),
  "long shared prefix": ascii(2000, "gren_lang_core_Basics_"),
  "one in eight astral": withAstral(ascii(2000, "k")),
  // `bench/js-languages`' word count keys: "w" and 1 to 5000.
  "word_count keys": Array.from({ length: 2000 }, (_, i) => "w" + (((i * 7919) % 5000) + 1)),
};

function timeIt(name, f) {
  let best = Infinity;
  let res;
  for (let r = 0; r < REPS; r++) {
    const t0 = process.hrtime.bigint();
    res = f();
    const t1 = process.hrtime.bigint();
    const ms = Number(t1 - t0) / 1e6;
    if (ms < best) best = ms;
  }
  return { name, best, res };
}

function pairwise(strings, cmp) {
  // Every adjacent pair, both ways round, 200 times over: the comparison
  // itself, with no sort bookkeeping in the number.
  return () => {
    let acc = 0;
    for (let r = 0; r < 200; r++) {
      for (let i = 1; i < strings.length; i++) {
        acc += cmp(strings[i - 1], strings[i]) + cmp(strings[i], strings[i - 1]);
      }
    }
    return acc;
  };
}

function sorting(strings, cmp) {
  return () => {
    let last = "";
    for (let r = 0; r < 100; r++) {
      const copy = strings.slice();
      copy.sort(cmp);
      last = copy[copy.length - 1];
    }
    return last.length;
  };
}

console.log(`node ${process.version}, best of ${REPS}\n`);
console.log("-- correctness: 15 pairs whose codepoint order is stated --");
const bad = check();

console.log(
  "\n-- correctness: random pairs against `Array.from`, and antisymmetry --",
);
const badFuzz = fuzz();

if (bad + badFuzz > 0) {
  console.log("\na candidate is wrong; the timings below are meaningless");
  process.exit(1);
}

for (const [shape, strings] of Object.entries(PAIRS)) {
  const n = (strings.length - 1) * 2 * 200;
  console.log(`\n-- ${shape}: ${n.toLocaleString()} comparisons --`);
  const rows = CANDIDATES.map(([name, f]) => timeIt(name, pairwise(strings, f)));
  const base = rows[0].best;
  for (const row of rows) {
    const ns = (row.best * 1e6) / n;
    console.log(
      `${row.name.padEnd(16)} ${row.best.toFixed(1).padStart(8)} ms   ${ns
        .toFixed(1)
        .padStart(6)} ns/cmp   ${(row.best / base).toFixed(2)}x native`,
    );
  }
}

console.log("\n-- Array.sort, 2000 identifier-shaped keys, 100 sorts --");
{
  const strings = PAIRS["long shared prefix"];
  const rows = CANDIDATES.map(([name, f]) => timeIt(name, sorting(strings, f)));
  const base = rows[0].best;
  for (const row of rows) {
    console.log(
      `${row.name.padEnd(16)} ${row.best.toFixed(1).padStart(8)} ms   ${(
        row.best / base
      ).toFixed(2)}x native`,
    );
  }
}
