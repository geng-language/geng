# Shortest round-trip floats

Status: **brief, written 2026-09-09. Nothing is built.** §Y1–§Y9 are what the
work is and what has to be decided before it starts; what happens then goes
below them, the way `m1b-classes.md` §G13 and `m1a-wire.md` §B14 do.

`representation.md` R5 asks for one portable **Ryu** shared by `inspect` and
`String.fromFloat`, and registers it as the last unbuilt row of the `inspect`
format. This document is the survey that ran before the work, because two of
R5's own sentences turn out not to survive contact with a measurement, and one
of them is a specification change rather than a coding decision.

Governing decisions: **D16** and **D33** (`inspect` exists, its format is
written out and pinned per version), **R5** (the format itself), **R6** (the
corpus obligations, of which `inspect-floats` is this one's), **A9** (the
precedent: a numeric routine every backend disagrees on is ported into Geng
once, bit-identically — `sin` and friends, from fdlibm), **A1** and **A2**
(non-finite floats exist everywhere; `-0.0` compares equal to `0.0` and is
still a distinct value), **D2** (the sized numeric types, which this needs and
which are not built), **D68** (an expectation is authored, never captured),
**C13** (the primitive table, which already names the bit accessors).

**What the deliverable is.** Not "a faster float printer" — nothing here is
about speed. It is **one rendering of a `Float` that is the same bytes on every
backend**, so that a corpus program printing a float is a test of the language
rather than a test of whichever runtime it landed on. Everything below is
scoped by that sentence.

---

## Y1 · What is true today, measured

`String.fromFloat` and `String.fromInt` are the same kernel function:

```js
function _String_fromNumber(number) {
  return number + "";
}
```

`Inspect Float` sits on top of it and patches three things R5 asks for that
JavaScript does not give: the names `nan` / `infinity` / `-infinity`, the sign
of negative zero, and a trailing `.0` where JavaScript prints an integer. Its
`withDecimalPoint` helper leaves any string containing `e` alone, which is
where R5's exponent form leaks through unfixed.

Measured on both compilers, identically (stock 0.6.6 and the fork):

| expression | result |
|---|---|
| `String.fromFloat (0.0 / 0.0)` | `NaN` |
| `String.fromFloat (1.0 / 0.0)` | `Infinity` |
| `String.fromFloat -0.0` | `0` |
| `String.fromFloat 1.0e21` | `1e+21` |
| `String.fromFloat 1.0e-7` | `1e-7` |
| `String.fromFloat 1.0e-6` | `0.000001` |

## Y2 · JavaScript's digits are already shortest round-trip

R5's argument for writing Ryu names three things, and the first has to be split
in two before it can be acted on: **digit generation** and **rendering** are
separate questions, and the runtimes disagree on only one of them.

ECMAScript specifies `Number::toString` as the shortest decimal that reads back
as the same double. Measured rather than trusted: over **299,876** random
finite non-zero doubles, drawing the 64 bits uniformly and rendering each,
**zero** renderings could be shortened by one significant digit and still
round-trip.

So on JavaScript the *digits* Ryu would produce are the digits already being
produced, and a Ryu port would not move a single expectation on the one backend
that exists. What differs is how those digits are laid out.

R5's own wording says as much — "they disagree on exponent rendering (`1e+21`
versus `1.0e21`)" — and it is worth making the distinction load-bearing,
because it changes what is urgent. **Erlang's half of that claim is unverified
here**: there is no `erl` in this checkout, so `float_to_list/2` with `short`
has not been run. It should be before §Y6's decision is taken.

The claim that survives regardless is the third one: **C has no
shortest-round-trip formatter in its standard library**, so the native backend
needs one written whatever the other two do.

## Y3 · R5's exponent threshold does not match itself

R5 says:

> scientific notation as `1.0e21` / `1.0e-7`, chosen when the decimal exponent
> is below −5 or above 20.

JavaScript switches to exponential at decimal exponent **≥ 21** or **≤ −7**,
measured. Reading "decimal exponent" as the exponent in `d.ddd × 10^e`, which
is the reading R5's own examples use:

| rule | `1e20` | `1e21` | `1e-5` | `1e-6` | `1e-7` |
|---|---|---|---|---|---|
| JavaScript | fixed | scientific | fixed | **fixed** | scientific |
| R5 as written | fixed | scientific | fixed | **scientific** | scientific |

The upper threshold agrees. The lower one is **one decade early**: R5 as
written renders `1e-6` as `1.0e-6` where JavaScript renders `0.000001`. Under
the other plausible reading — `0.ddd × 10^e` — the disagreement moves to the
upper end instead and `1e20` becomes scientific. There is no reading under
which R5's stated thresholds match what the language does today.

R5's example `1.0e-7` is the value JavaScript switches at, which suggests the
intent was to describe JavaScript's rule and the arithmetic slipped. That is a
guess about intent and is why this is a question rather than a correction:

**Y3's question.** Does R5 mean "below −6", matching JavaScript and therefore
matching every expectation already written, or does it mean −5 and accept that
one decade of values renders differently from every other Gren? Answering it is
a prerequisite, because it decides whether §Y6's cheap path produces the same
bytes as §Y7's expensive one.

## Y4 · `String.fromFloat` and `inspect` disagree on four values, and R5 says they share an implementation

R5 pins `inspect` at `nan`, `infinity`, `-infinity` and `-0.0`. `String.fromFloat`
gives `NaN`, `Infinity`, `-Infinity` and `0`. Both are in `core` today and R5
says one implementation is shared between them, which cannot be true of a
shared implementation that renders four values two ways.

Three shapes, and this is a decision:

1. **`String.fromFloat` adopts R5's spellings.** One renderer, one format,
   nothing to explain. It is a breaking change to a `core` function, and it
   changes what `String.toFloat` has to accept.
2. **They differ deliberately.** `inspect` is a debug rendering and
   `String.fromFloat` is a data conversion whose inverse is `String.toFloat`,
   so each answers to a different contract. Then R5's "shared" means the digit
   generator, not the whole function, and R5 should say so.
3. **`String.fromFloat` keeps JavaScript's spellings and Ryu produces them.**
   The worst of the three: the spellings are then JavaScript's on every
   backend, chosen by nobody.

Shape 2 is the recommendation, on the grounds that the two functions already
have different contracts and R5 only ever needed the digits to be shared. It
needs one sentence in R5 and one in `String.gren`.

**Whichever is chosen, `String.fromFloat` has an upstream bug underneath it**:
it renders a NaN as `"NaN"` and `String.toFloat "NaN"` is `Nothing`, so the
pair does not compose on the one value where nothing else in the language rules
it out. Written up as `docs/upstream/core-fromfloat-nan-does-not-round-trip.md`,
not filed, found while writing this brief. It is not blocking — the fix is
three lines in `toFloat` and independent of everything here — but shape 1 would
make it *worse* before it makes it better, because `String.toFloat` would then
have to learn `"nan"` and `"infinity"` as well.

## Y5 · The arithmetic Ryu needs does not exist yet

Ryu decodes a double into a 53-bit mantissa and an 11-bit exponent — both of
which fit exactly in Gren's `Int`, which is a JavaScript double — and then does
a `mulShift` against a table of 128-bit powers of five. That step is
64×64→128 unsigned multiplication, and it is the whole of the algorithm's
difficulty.

**`Int64`, `UInt32`, `UInt64` and `Float32` do not exist in `core`.** The IR has
them designed — `Core.Prim.IntType` is `I32 | I64 | U32 | U64`, with the
conversion and bit primitives enumerated, and C13 already lists
`f64_bits f64_from_bits f32_bits f32_from_bits` under "A9's requirement" — but
no Gren module declares any of them, and nothing produces those primitives.
A9's `Float.toBits : Float -> Int64` is a signature in a document.

So there are three ways to get the bits and the multiply, and picking one is
§Y5's decision:

| route | what it needs | cost |
|---|---|---|
| **wait for D2** | `Int64` / `UInt64` in `core`, and the primitives wired | sequences Ryu behind the integer rewrite, which is the largest thing left in M1b |
| **32-bit limbs** | a kernel `f64_bits` returning two `Int`s; the multiply written over 32-bit halves in Gren | the reference implementation has this path (`RYU_32_BIT_PLATFORM`), so it is transcription rather than invention. Slower, and the table is the same |
| **a bignum fallback** | `Array Int` limbs, Dragon4-style | simplest to get right, far slower, and no shared code with anything else |

**32-bit limbs is the recommendation**, and the reason is not performance: it
does not make Ryu wait on D2, and the kernel `f64_bits` it needs is a primitive
C13 already names, so building it early costs nothing that will have to be
undone. The 64-bit path can replace the limbs later without moving a single
expectation, which is the property to preserve.

## Y6 · There is a cheap first half, and it is not a hack

Because §Y2 measured that the digits are already right on JavaScript, R5's
*format* can be closed before R5's *algorithm* is written:

- render `nan` / `infinity` / `-infinity` / `-0.0` per §Y4's chosen shape;
- normalize the exponent form — `1e+21` → `1.0e21`, `1e-7` → `1.0e-7`;
- apply §Y3's threshold once it is decided;
- fold `Inspect`'s `withDecimalPoint` into it.

That is a string transformation over `Number::toString`'s output, perhaps forty
lines of Gren, and on JavaScript it produces **exactly** what a correct Ryu
would. It closes R5's `Float` row, lets `corpus/accept/inspect-floats` be
written in full — including the `1.0e21` and `1.0e-7` rows R5 names and the
subnormal and round-trip vectors R6 asks for — and makes §Y7 a change with no
expectation movement, which is the safest shape a rewrite can have.

**It must be registered as delegation, not mistaken for the answer.** The whole
of R5's argument is that this stops being right the moment a second backend
exists, and it will stop being right silently. The corpus case is what catches
that, and it only catches it if the case is written now and the second backend
is run against it later.

## Y7 · The real thing

The port itself: `f64_bits` as a primitive, the powers-of-five table, `mulShift`
over 32-bit limbs, the shortest-digit loop, and the same renderer §Y6 already
wrote sitting on top of it. Then `String.fromFloat` stops calling
`Number::toString` and the JS backend has no float formatting of its own left.

Where it lives: `String` already imports `Array`, `Basics`, `Bitwise`, `Math`,
`Char`, `Maybe` and `Result`, so everything the algorithm needs is in scope at
`String`'s level, and `Inspect` imports `String` and gets it for free. An
internal module — not listed in `gren.json`'s `exposed-modules`, the way no
module currently is — keeps a thousand lines of table out of `String.gren`.

The table is the bulk of it: Ryu carries two arrays of 128-bit powers of five,
a few hundred entries each, and as `Int` limbs that is a large generated
literal. Generate it from a script that is checked in rather than transcribing
it, and check the script's output against the reference implementation's own
tables. The exact sizes are not recorded here because they have not been
counted against a specific version of the reference — do that first.

## Y8 · What has to be decided before any code

Three questions, in the order they block:

1. **§Y3** — R5's lower exponent threshold: −6 (JavaScript's, and every
   expectation already written) or −5 (as R5 says)? This decides whether §Y6
   and §Y7 produce the same bytes.
2. **§Y4** — does `String.fromFloat` adopt R5's spellings for the four
   non-finite values, or do the two functions keep different contracts and R5
   narrow "shared" to the digits?
3. **§Y5** — 32-bit limbs now, or wait for D2's `Int64`?

And one thing to run before §Y2's argument is relied on: **Erlang's
`float_to_list(F, [short])` against the same vectors**, to confirm that its
digits agree with JavaScript's and only its rendering differs. R5 asserts this
and nothing here has checked it. If the digits *also* differ, §Y6 stops being
equivalent to §Y7 and the cheap path is worth much less.

## Y9 · Corpus obligations

- `corpus/accept/inspect-floats` — R6's, and the one this work exists for:
  shortest round-trip over a vector set including subnormals, `1e21`, `1e-7`,
  `nan`, both infinities and `-0.0`. The non-finite half is **already written**,
  in `corpus/accept/inspect-format`; the round-trip vectors are what wait.
- A `String.fromFloat` case, which the corpus has none of today. §Y4 decides
  what it pins.
- `corpus/accept/inspect-format` gains the exponent rows it currently avoids:
  it "keeps to values where JavaScript's formatter and R5 agree" (§G43.4), and
  after §Y6 there is no such restriction.
