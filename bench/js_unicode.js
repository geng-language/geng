// What the Unicode tables cost, the other half — `docs/m1b-str.md` §T16.
//
// The same two loops as `bench/unicode-tables`, over the implementations that
// were in `Gren/Kernel/String.js` until U2 took them out: `str.trim()` and
// `str.trim().split(/\s+/g)`. Neither is Unicode's `White_Space`, which is the
// whole reason they left — ECMAScript trims U+FEFF and does not trim U+0085 —
// but they are the speed the table has to be compared against, because they are
// what a Gren program had before.
//
// The numbers this prints are not the fork's numbers. They are node running
// node's own scanner with no Gren between; the fork's are `time node app-Trims`
// and `time node app-Words` in `bench/unicode-tables`, and the ratio is what
// §T16 records.
//
// Run: node bench/js_unicode.js

const TRIM_ROUNDS = 200000;
const WORD_ROUNDS = 2000;
const CASE_ROUNDS = 200000;

function padded() {
  const out = [];
  for (let i = 0; i < 256; i++) {
    switch (i % 4) {
      case 0:
        out.push("  value" + i + " ");
        break;
      case 1:
        out.push("\t" + i + "\n");
        break;
      case 2:
        out.push("already" + i);
        break;
      default:
        out.push("   spaced out " + i + "   ");
    }
  }
  return out;
}

function paragraph() {
  const out = [];
  for (let i = 0; i < 160; i++) out.push("word" + (i % 97));
  return out.join(" ");
}

// Codepoints, the way `String.count` counts them, so that the loop below does
// the same arithmetic the Gren one does and is not measuring `.length`.
function count(s) {
  let n = 0;
  for (const _ of s) n++;
  return n;
}

// Short mixed-case words, mostly ASCII, with one accented and one Greek so that
// the run table is reached and not only its ASCII end.
function mixed() {
  const out = [];
  for (let i = 0; i < 256; i++) {
    switch (i % 4) {
      case 0:
        out.push("Hello" + i);
        break;
      case 1:
        out.push("world" + i);
        break;
      case 2:
        out.push("caf\u00E9" + i);
        break;
      default:
        out.push("\u03C3\u03BF\u03C2" + i);
    }
  }
  return out;
}

const lines = padded();
const text = paragraph();
const cased = mixed();

function trims() {
  let acc = 0;
  for (let i = TRIM_ROUNDS; i > 0; i--) {
    acc += count(lines[i % 256].trim());
  }
  return acc;
}

function words() {
  let acc = 0;
  for (let i = WORD_ROUNDS; i > 0; i--) {
    acc += text.trim().split(/\s+/g).length;
  }
  return acc;
}

function uppers() {
  let acc = 0;
  for (let i = CASE_ROUNDS; i > 0; i--) {
    acc += count(cased[i % 256].toUpperCase());
  }
  return acc;
}

function bench(name, f) {
  f(); // warm
  const t0 = process.hrtime.bigint();
  const answer = f();
  const t1 = process.hrtime.bigint();
  const ms = Number(t1 - t0) / 1e6;
  console.log(`${name.padEnd(8)} ${ms.toFixed(1).padStart(8)} ms   (${answer})`);
}

bench("trims", trims);
bench("words", words);
bench("uppers", uppers);
