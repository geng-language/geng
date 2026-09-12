// One shard of `scripts/ryu-f32-sweep.py`: the properties, checked over a range
// of bit patterns. `docs/m1b-ryu.md` §Y14.5.
//
//   node ryu-f32-sweep.js <lib> <startBits> <endBits>   (end exclusive)
//
// `lib` is the compiled Gren with `render : UInt32 -> String` exported, which
// the driver builds.
//
// **"Reads back" is decided here, not by the runtime.** A decimal reads back as
// a `Float32` when *one* correct rounding of it lands on that value, which is
// what C's `strtof` does and what Ryu is written against. JavaScript cannot
// answer that question: `Number(s)` rounds to a double and `Math.fround` rounds
// again, and the second rounding can cross a boundary the first one moved the
// value over. So the test here is exact -- the decimal is compared with the two
// midpoints as integers -- and the double rounding is *counted*, as a fact
// about the runtime rather than about the digits (§Y14.6).
//
// The properties, which are §Y12.4's at the other width:
//
//   1. the rendering reads back as the same single;
//   2. it matches R5's grammar, and its form matches its own exponent;
//   3. nothing shorter reads back;
//   4. the digits are the nearest decimal of that length that reads back.
//
// `toPrecision` is the reference for the fourth: it is correctly rounded, so it
// names the nearest decimal of a given length. It is not the answer, and two
// things separate the two. An exact tie goes to the larger in ECMAScript and to
// the even one in Ryu, which is what `Number::toString` does too. And at a
// **power of two** the nearest decimal can be outside the interval altogether,
// because the interval below a power of two is half as wide; there the answer is
// the nearest one that is inside. Both are counted rather than failed.
const lib = process.argv[2];
const start = Number(process.argv[3]);
const end = Number(process.argv[4]);
const { render } = require(lib);

const buf = new ArrayBuffer(4);
const u32 = new Uint32Array(buf);
const f32 = new Float32Array(buf);
const dbuf = new ArrayBuffer(8);
const du32 = new Uint32Array(dbuf);
const df64 = new Float64Array(dbuf);

const LAYOUT = /^(-?)(\d+)\.(\d+)(?:e(-?\d+))?$/;

// R5's layout as a decimal integer and the power of ten it is multiplied by,
// plus the exponent of its first digit and whether it was written scientific.
function parts(s) {
  const m = LAYOUT.exec(s);
  if (m === null) return null;
  const [, , int, frac, exp] = m;
  let digits = int + frac;
  let lead = 0;
  while (lead < digits.length - 1 && digits[lead] === "0") lead++;
  const first = int.length - 1 - lead + (exp === undefined ? 0 : Number(exp));
  digits = digits.slice(lead);
  const trimmed = digits.replace(/0+$/, "") || "0";
  return { digits: trimmed, exp: first, sci: exp !== undefined };
}

// The same, out of whatever `toPrecision` wrote -- `1.5e+21`, `120`, `0.00012`
// -- keeping trailing zeros, because they are what fixes the decimal's grid.
function toPair(s) {
  let str = s;
  let exp = 0;
  const e = str.indexOf("e");
  if (e >= 0) {
    exp = Number(str.slice(e + 1));
    str = str.slice(0, e);
  }
  if (str[0] === "-") str = str.slice(1);
  const point = str.indexOf(".");
  const intLen = point < 0 ? str.length : point;
  let digits = point < 0 ? str : str.slice(0, point) + str.slice(point + 1);
  const fracLen = digits.length - intLen;
  let lead = 0;
  while (lead < digits.length - 1 && digits[lead] === "0") lead++;
  digits = digits.slice(lead);
  return { d: BigInt(digits), p: exp - fracLen, digits };
}

// A double as an exact `m * 2^e`.
function dyadic(x) {
  df64[0] = x;
  const lo = du32[0] >>> 0;
  const hi = du32[1] >>> 0;
  const exp = (hi >>> 20) & 0x7ff;
  let m = (BigInt(hi & 0xfffff) << 32n) | BigInt(lo);
  if (exp === 0) return { m, e: -1074 };
  return { m: m | (1n << 52n), e: exp - 1075 };
}

// Whether `v` is exactly halfway between `ourD * 10^p` and `theirD * 10^p`,
// which is the case the tie-break rule decides. It reduces to
// `ourD + theirD == 2v / 10^p`, and it is done exactly for the reason §Y15.5
// records: in doubles the two distances come out unequal in the last ulp at
// values where they are exactly equal -- `0x39800000`, which is 2^-12 -- because
// each decimal's own parse is rounded before the subtraction.
function isTie(ourD, theirD, p, v) {
  const d = dyadic(Math.abs(v));
  return cmpDecDyadic(ourD + theirD, p, d.m, d.e + 1) === 0;
}

// `d * 10^p` against `m * 2^e`, exactly.
function cmpDecDyadic(d, p, m, e) {
  let a = d;
  let b = m;
  if (p >= 0) a *= 10n ** BigInt(p);
  else b *= 10n ** BigInt(-p);
  if (e >= 0) b *= 2n ** BigInt(e);
  else a *= 2n ** BigInt(-e);
  return a < b ? -1 : a > b ? 1 : 0;
}

let n = 0;
let roundTrip = 0;
let grammar = 0;
let form = 0;
let digitsBad = 0;
let shorter = 0;
let ties = 0;
let boundary = 0;
let twoStep = 0;
const examples = [];
function note(kind, bits, s, extra) {
  if (examples.length < 12) examples.push({ kind, bits, s, extra });
}

for (let bits = start; bits < end; bits++) {
  const mag = bits & 0x7fffffff;
  if (((mag >>> 23) & 0xff) === 0xff) continue; // nan and the infinities
  u32[0] = mag;
  const v = f32[0];
  const s = render(bits);
  n++;
  if (v === 0) {
    // Both zeros: R5 gives the sign to `inspect` and not to this function.
    if (s !== "0.0") {
      grammar++;
      note("zero", bits, s);
    }
    continue;
  }

  // The interval of reals that round to this single, as its two midpoints. Both
  // are exact in a double: the sum of two float32s is, and halving is.
  let up = null;
  let down = null;
  if (mag !== 0x7f7fffff) {
    u32[0] = mag + 1;
    up = f32[0];
  }
  if (mag > 0) {
    u32[0] = mag - 1;
    down = f32[0];
  }
  const midDown = down === null ? 0 : (v + down) / 2;
  const midUp = up === null ? v + (v - down) / 2 : (v + up) / 2;
  const evenMantissa = (mag & 1) === 0;

  // Does `d * 10^p` round to this single under one correct rounding? The
  // comparisons are in doubles where that is decisive, and exact where the
  // parse's own rounding could have moved the value across a midpoint.
  const admissible = (d, p, x) => {
    const nearUp = Math.abs(x - midUp) <= midUp * 1e-15;
    const nearDown = midDown > 0 && Math.abs(x - midDown) <= midDown * 1e-15;
    if (!nearUp && !nearDown) return x > midDown && x < midUp;
    let c = cmpDecDyadic(d, p, ...Object.values(dyadic(midUp)));
    if (c > 0 || (c === 0 && !evenMantissa)) return false;
    if (midDown > 0) {
      c = cmpDecDyadic(d, p, ...Object.values(dyadic(midDown)));
      if (c < 0 || (c === 0 && !evenMantissa)) return false;
    }
    return true;
  };

  const p = parts(s);
  if (p === null) {
    grammar++;
    note("grammar", bits, s);
    continue;
  }
  if (p.sci !== (p.exp < -6 || p.exp > 20)) {
    form++;
    note("form", bits, s);
    continue;
  }
  const k = p.digits.length;
  const ourD = BigInt(p.digits);
  const ourP = p.exp - (k - 1);
  const ourX = Math.abs(Number(s));
  if (!admissible(ourD, ourP, ourX)) {
    roundTrip++;
    note("round-trip", bits, s);
    continue;
  }
  // Correct, and still not what this runtime reads back: `Number` rounds to a
  // double and `Math.fround` rounds that, and twice is not once (§Y14.6).
  if (Math.fround(ourX) !== v) twoStep++;

  const nearest = v < 0 ? Math.abs(v).toPrecision(k) : v.toPrecision(k);
  const ref = toPair(nearest);
  if (ref.d !== ourD || ref.p !== ourP) {
    const theirX = Number(nearest);
    if (!admissible(ref.d, ref.p, theirX)) {
      // The nearest decimal of this length is outside the interval, which
      // happens at a power of two. The answer is the neighbour, one grid step
      // away.
      const step = ourD - ref.d;
      if (ourP === ref.p && (step === 1n || step === -1n)) {
        boundary++;
      } else {
        digitsBad++;
        note("digits", bits, s, nearest);
      }
    } else if (
      ourP === ref.p &&
      isTie(ourD, ref.d, ourP, v) &&
      Number(p.digits[k - 1]) % 2 === 0
    ) {
      ties++;
    } else {
      digitsBad++;
      note("digits", bits, s, nearest);
    }
  }

  if (k > 1) {
    // Nothing shorter may read back. The nearest decimal a digit shorter is not
    // enough to ask about, for the power-of-two reason above: its neighbours can
    // be inside the interval when it is not, so all three are tried.
    const short = toPair(v < 0 ? Math.abs(v).toPrecision(k - 1) : v.toPrecision(k - 1));
    for (const d of [short.d - 1n, short.d, short.d + 1n]) {
      if (d <= 0n) continue;
      const x = Number(`${d}e${short.p}`);
      if (admissible(d, short.p, x)) {
        shorter++;
        note("shorter", bits, s, `${d}e${short.p}`);
        break;
      }
    }
  }
}

console.log(
  JSON.stringify({
    start,
    end,
    n,
    roundTrip,
    grammar,
    form,
    digitsBad,
    shorter,
    ties,
    boundary,
    twoStep,
    examples,
  })
);
