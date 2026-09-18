# Shortest round-trip floats

Status: **survey written 2026-09-09; all five of §Y8's steps are built**
(§Y10, §Y11, §Y12, §Y14). `String.fromFloat` is Geng's own shortest round-trip
digits laid out by R5, `Number::toString` is not called for a float anywhere in
`core`, and **no row of `corpus/accept/inspect-floats` moved when the digits
changed hands** — which is what the ordering was for. `Float32` has the same
digits at 24 bits of mantissa and R5's scalar table is complete (D156), checked
over **every one of the 2^32 bit patterns**. **Erlang's half of §Y2 is measured
as of 2026-09-12** (§Y15) — there was an `erl` in the checkout the whole time —
and it found a wrong digit in the port: §Y13's defect had made Ryu's
tie-to-even rule unreachable, so every exact tie rounded up. 750 of 3,401,741
doubles and 0.19% of all singles. Fixed, and the digits now agree with both
runtimes over every value either of them has been asked. The three questions
that blocked the work were
answered the day it was surveyed: match JavaScript's lower exponent threshold
at −6, keep `String.fromFloat`'s contract separate from `inspect`'s, and write
the arithmetic over 32-bit limbs rather than waiting on D2 — of which the third
was spent the same day, because D2 went first and `mulShift` is a native
`UInt64`. **What it costs on JavaScript is measured and decided as of
2026-09-17** (§Y16): the digits come from a primitive and the port stays as its
portable implementation (D328), which is 7.0× and changes no rendering, and
`bench/ryu` is where every number in it can be re-run. §Y1–§Y9 are the survey
as written and are left as written; the
answers are recorded in §Y3, §Y4 and §Y5 and gathered in §Y8. What happens when
the code lands goes below them, the way `m1b-classes.md` §G13 and `m1a-wire.md`
§B14 do.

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

*(It was, on 2026-09-12, and the premise was false: there is an `erl`. The claim
holds and the layout half is larger than this section guesses — §Y15.)*

The claim that survives regardless is the third one: **C has no
shortest-round-trip formatter in its standard library**, so the native backend
needs one written whatever the other two do.

## Y3 · R5's exponent threshold does not match itself — **DECIDED: −6**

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

**Answered 2026-09-09: −6, matching JavaScript.** R5 now says "below −6 or
above 20" and carries the reasoning. The argument for it is that where to
switch is arbitrary in a way the digits are not, so the tie goes to the rule
every Gren has had and to the expectations already written.

**What that buys, and it is the whole reason this was the first question**:
§Y6 and §Y7 now provably produce the same bytes on JavaScript. The cheap path
is not an approximation of the real one, it is the same answer reached by
delegation — which means `corpus/accept/inspect-floats` can be written in full
now and must not move when the port lands. If it moves, the port is wrong.

## Y4 · `String.fromFloat` and `inspect` disagree on four values — **DECIDED: deliberately**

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

**Answered 2026-09-09: shape 2.** The four values stay different and the
difference is now specified rather than incidental. R5 carries the sentence;
`String.gren`'s docstrings for `fromFloat` and `toFloat` are the other half and
are the implementation's to write.

The consequence for the port is that **`String.fromFloat` is not simply
`inspect` without the quotes**: the shared code is the digit generator plus the
finite-value layout, and each function wraps it with its own answer for NaN,
the infinities and negative zero. Two thin wrappers over one core, not one
function with a flag.

**Whichever is chosen, `String.fromFloat` has an upstream bug underneath it**:
it renders a NaN as `"NaN"` and `String.toFloat "NaN"` is `Nothing`, so the
pair does not compose on the one value where nothing else in the language rules
it out. Written up as `docs/upstream/core-fromfloat-nan-does-not-round-trip.md`,
not filed, found while writing this brief. It is not blocking — the fix is
three lines in `toFloat` and independent of everything here — but shape 1 would
make it *worse* before it makes it better, because `String.toFloat` would then
have to learn `"nan"` and `"infinity"` as well.

## Y5 · The arithmetic Ryu needs does not exist yet — **DECIDED: 32-bit limbs**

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

**Answered 2026-09-09: limbs — and then spent the same day.** D2 goes first
(`docs/m1b-int.md`, and §I8 confirms the ordering), so Ryu's `mulShift` is a
native `UInt64` and the limb multiply below is **never written**. What survives
is the measurement: it is the answer if the ordering ever changes back, and it
is why `f64_bits` was worth building early either way. So the
first piece of code is `f64_bits` — a kernel primitive returning a double's 64
bits as two `Int`s, high half first —
and it is worth writing it in the shape C13 names rather than in whatever shape
the algorithm happens to want, because C13 is what the other backends will
implement. `f64_from_bits` is its pair and the round trip through them is the
first thing to test, before any of Ryu exists.

**The limbs are 24 bits, not 32, and that is measured.** `Int` is exact to 2^53
and `Bitwise` offers `and`, `or`, `xor`, `complement`, `countLeadingZeros` and
the three shifts — **no `imul`** — so a 32×32 product has nothing to compute it
with: it is up to 64 bits and `*` on two `Int`s is a double multiply. The
reference implementation's 32-bit path assumes a 32×32→64 instruction, so this
is the one place the transcription is not mechanical.

24 bits is the width that works. A 64-bit value is three limbs (24 + 24 + 16);
a 64×64 product is six. The worst intermediate is three partial products of
`(2^24 − 1)^2` plus a carry — **844,424,846,245,890**, against 2^53 =
9,007,199,254,740,992, an order of magnitude of headroom. Checked against
`BigInt`: **200,000 random 64×64 products, zero mismatches.** The sketch is:

```js
for (let i = 0; i < 3; i++)
  for (let j = 0; j < 3; j++)
    out[i + j] += a[i] * b[j];       // exact: <= 2^48, at most 3 terms
// then normalise each limb mod 2^24, carrying up
```

Wider limbs run out fast — at 26 bits a single product is 2^52 and only two may
be summed before the accumulator is inexact — so 24 is the comfortable choice
rather than the maximal one.

**The expectations are already pinned by §Y6**, so a limb bug shows up as a
corpus failure rather than as a subtly wrong digit nobody notices. That is the
ordering's whole value and is the reason §Y6 comes first.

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

## Y8 · What was decided, and the order the work goes in

The three questions were answered in review on 2026-09-09, the day the survey
was written:

| | question | answer |
|---|---|---|
| **§Y3** | R5's lower exponent threshold, −6 or −5 | **−6**, matching JavaScript. R5 is amended |
| **§Y4** | does `String.fromFloat` adopt R5's non-finite spellings | **no** — the two keep separate contracts, and "shared" narrows to the digits |
| **§Y5** | 32-bit limbs now, or wait for D2's `Int64` | **limbs**, and §Y5 measures them at 24 bits wide |

§Y3's answer is the one that shapes the rest: with the threshold matching
JavaScript, §Y6's normalizer and §Y7's port produce identical bytes on the only
backend that exists. That makes the ordering below safe rather than merely
convenient.

**The order:**

1. **`f64_bits` and `f64_from_bits`**, as C13 names them, with the round trip
   through them as the first test. Needed by §Y7 and by A9 later, and cheap.
2. **§Y6's renderer**, and with it `corpus/accept/inspect-floats` in full — the
   subnormal and round-trip vectors R6 asks for, plus the `1.0e21` and `1.0e-7`
   rows `inspect-format` currently avoids. Register it as delegation in the
   case's own comment, because that is the thing a reader will otherwise
   mistake for the finished work.
3. **§Y7's port**, which must move **no expectation from step 2**. If it moves
   one, the port is wrong — that is what step 2 exists to buy.
4. `String.fromFloat` stops calling `Number::toString`, and the JS backend has
   no float formatting of its own left.
5. **`instance Inspect Float32`**, and with it R5's `1.5f32` row — added
   2026-09-11 by `m1b-int.md` §I18.5 (Q4). It is here rather than with D2's
   suffixed literals because R5's `1.5f32` means the shortest digits that
   round-trip **as a single**, which is Ryu's single-precision variant and
   nothing `core` has: rendered through `String.fromFloat` a `Float32` holding
   `0.1` comes out as `0.10000000149011612`, and writing that into an instance
   would have pinned a wrong rendering into a corpus case. `Int64`, `UInt32`
   and `UInt64` have their instances; this is the fourth, and
   `accept/inspect-format` has the three and not the four.

*(§Y5's "`Int64`, `UInt32`, `UInt64` and `Float32` do not exist in `core`" is
stale as of §I13 and should be read as history when this work starts. All four
exist, with every instance and every conversion, and three of the four are
suffixed literals a program can write.)*

**One thing still to run rather than decide**: Erlang's
`float_to_list(F, [short])` against the same vectors, to confirm its digits
agree with JavaScript's and only its rendering differs. R5 asserts it and
nothing here has checked it — there is no `erl` in this checkout. It does not
block steps 1–3; it decides how much step 3 is worth, and it wants doing before
anyone concludes from §Y2 that the runtimes agree on digits in general.

*(Run on 2026-09-12 — §Y15. There was an `erl` in the checkout when this was
written. It confirmed what this paragraph expected of the runtimes and found
that Geng itself was the one disagreeing, which is not an outcome the survey
allowed for.)*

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

---

## Y10 · The layout is built; the digits are still JavaScript's

§Y8's step 2. `String.fromFloat` lays out `representation.md` R5 — shortest
round-trip digits, always a digit either side of the point, `1.0e21` past the
thresholds — and `corpus/accept/inspect-floats` is R6's obligation, written in
full. **The digits are still `Number::toString`'s**, which is the whole design
of the ordering: §Y2 measured them to be the ones Ryu will produce, so the
expectations below are the port's target rather than a stopgap it will have to
move.

### Y10.1 · What it is

`String.floatLayout` reads `Number::toString`'s output apart into a sign, the
significant digits, and the exponent of the first of them — the same three
things Ryu's digit loop produces — and `place` lays them out again. About sixty
lines in `String.gren`, no new module and no new public name, because §Y4's
answer made one unnecessary: `Inspect Float` handles its four values and calls
`String.fromFloat` for everything else, which is the shape it already had.

`Inspect.withDecimalPoint` is gone with it. It existed to patch a `.0` onto a
whole number and to leave anything containing `e` alone, which is exactly where
R5's exponent form used to escape.

### Y10.2 · What it cost, measured

**Validated at a scale the corpus cannot reach.** The Gren is transcribed into
JavaScript and the transcription run over **3,001,680** doubles — three million
random bit patterns plus a dense sweep of every decade from 10^-330 to 10^310:

| property | failures |
|---|---|
| the rendering reads back as the same double | **0** |
| the rendering matches R5's grammar | **0** |
| the digit set is unchanged from `Number::toString`'s | **0** |

The third is the one that matters for §Y7: this renderer *rearranges* digits
and never invents or drops one, so when Ryu supplies the digits instead, the
layout around them is already right.

**The Gren and the transcription agree**, on 205 boundary vectors — every
decade from 10^-12 to 10^24 at five mantissas, plus the extremes — which is
what licenses the three-million-double measurement as evidence about the Gren.

**Two corpus expectations moved, and both are whole-valued floats gaining
`.0`**: `accept/closed-class-constraint` (`3` → `3.0`, `4` → `4.0`) and
`accept/float-nan-dict-key` (`Dict.keys` reading `1,2,3` → `1.0,2.0,3.0`). That
is the public consequence of R5's "always at least one digit each side of the
point" reaching `String.fromFloat`, and it is the change a user would notice:
**`String.fromFloat 123` is `"123.0"`, not `"123"`,** and its docstring said the
latter. A `Float` never looks like an `Int` now, which is the point.

`float-nan-dict-key`'s `divergence.txt` gained a paragraph saying so, because
stock's transcript now differs on two grounds and only one of them is the NaN
defect it was written for.

**Every program that calls `String.fromFloat` grew, by about a quarter.** It
used to be a bare alias for a kernel function, so a program linked one binding
for it; it is sixty lines of Gren over `firstIndexOf`, `replace`, `toInt`,
`repeat` and `Array.popFirst` now, and the linker pulls all of that in:

| linked program | bindings before | after | |
|---|---|---|---|
| `accept/closed-class-constraint` | 94 | 126 | +34% |
| `accept/float-nan-dict-key` | 100 | 131 | +31% |
| `accept/defaulting` | 103 | 132 | +28% |
| `accept/inferred-constraint` | 109 | 135 | +24% |
| `accept/inspect-format` | 149 | 167 | +12% |

This is the opposite shape from §G42.2, where a derived instance cost module
Core and no program anything. A derived instance nothing uses is dead and gets
dropped; `String.fromFloat` is *called*, so its body is live in every program
that calls it, and `inspect-format` grows least because it already linked most
of `String` for other reasons.

Worth carrying into §Y7: **Ryu's powers-of-five table is a few hundred 128-bit
entries and will link the same way.** A program that prints one float would pay
for the whole table. Whether that wants a size measurement, a smaller table
variant, or nothing at all is registered rather than guessed — it is not a
question this step could answer, because this step has no table.

**The Core → C spike needed the same layout**, which is the first time anything
in this project has watched the two backends disagree about a float. Its C
kernel printed `%.17g`, so `4.0` came out `4` while `geng-hs` had started
saying `4.0`. `geng_print_float` appends `.0` when there is no point and no
exponent — the *layout* half of R5, four lines — and the comment now says
explicitly that the *digit* half is still Ryu's and that `%.17g` renders `0.1`
as `0.10000000000000001`. No spike program has such a value. §Y2's split
between digits and rendering stopped being an argument and became a diff.

### Y10.3 · `inspect 0.0` had been `-0.0` since §G43

Writing the case found it, which is the fourth time a corpus case has corrected
the thing it was written against (§G43.4 counted three in R5 alone).

```gren
isNegativeZero f =
    f == 0.0 && isInfinite (1.0 / f)
```

`1.0 / 0.0` is `infinity` and `1.0 / -0.0` is `-infinity`. **Both are infinite**,
so the predicate answered `True` for both zeros and `inspect 0.0` rendered
`-0.0` for a milestone. It asks for the sign now.

`corpus/accept/inspect-format` is where this should have been caught and is why
it was not: it had a `Float, negative zero` row and no plain zero row, so the
only value that could have failed was the one that was right. It has both now.
A case that pins the *exceptional* value and not the ordinary one beside it
pins nothing — the ordinary one is the control.

### Y10.4 · What is left

- **§Y7, the port.** ***Done 2026-09-11, §Y12***: the powers-of-five table,
  `mulShift`, the shortest-digit loop, and not one row of
  `corpus/accept/inspect-floats` moved — which is what §Y10.2's third
  measurement was for. `f64_bits` was the other half of this line and is
  §Y11's; the 24-bit limbs §Y5 measured were never written, because D2 landed
  first and `mulShift` had a native `UInt64` to multiply in.
- **The table's link cost** (§Y10.2). ***Measured, §Y12.4***: 27,147 bytes of
  powers of five in a 170,291-byte program that prints one float, which is 16%
  of it and a little over half of what the port cost. Per program and constant,
  not per call.
- **Erlang's `float_to_list(F, [short])`** against the same vectors, still
  unrun and still the thing that decides how much §Y7 is worth (§Y8).
- **`String.fromFloat`'s docstring said `String.fromFloat 123 == "123"`** and
  now says `"123.0"`. If that is the wrong trade it is cheap to reverse — it is
  the last branch of `place` — but it is R5's rule and reversing it would mean
  `fromFloat` and `inspect` disagreeing about finite values too, which §Y4
  decided against.

---

## Y11 · The bits: C13's last hole — **DONE, 2026-09-11 (D155)**

§Y8's step 1. `f64_bits`, `f64_from_bits`, `f32_bits` and `f32_from_bits` are
the four primitives `docs/core.md` C13 named and nothing implemented; they have
their JavaScript now, and `Math.toBits`, `Math.fromBits`, `Float32.toBits` and
`Float32.fromBits` are what a Gren program calls them by. `corpus/accept/float-bits`
is the round trip §Y8 asked for as the first test, and 31 authored rows more.

### Y11.1 · D155 · A reinterpretation is one operation, so both halves live together

D151's rule is that **a conversion lives in the module of the type it
produces**, which would put `toBits` in `UInt64` and `fromBits` in neither
module a `Float` has. **D155 is that the rule does not reach these four**: a
conversion changes a value from one type's idea of it to another's, and a
reinterpretation changes nothing at all — the bits are the same bits, read
twice. So the pair is one operation with two directions and stays together, in
the module of the float, which is where A9 put it when it asked for them.

Where "the module of the float" is has an answer already. `Float` has no module
of its own, for D152's reason — `Math` is where a `Float`'s operations live, and
§I19.5 put `maxSafeInteger` there when it stopped being an `Int` — so the
64-bit pair is `Math.toBits` and `Math.fromBits`, and the 32-bit pair is
`Float32.toBits` and `Float32.fromBits` beside `Float32.fromFloat`.

**A9's sketch is amended in one more place than the module.** It wrote
`Float.toBits : Float -> Int64`; the type is `UInt64`, which is what
`Canonicalize.Prim` had already committed to and which is the width Ryu's
reference implementation reads a double through. A sign bit read as a sign is
the one thing a bit pattern is not.

### Y11.2 · Two typed arrays over one buffer

JavaScript has no operator that reads a double's bit pattern, so the generated
code is the host's own reinterpretation:

```js
new BigUint64Array(new Float64Array([a]).buffer)[0]
```

and the same four lines with the pairs reversed and at 32 bits. Both views are
native-endian, so the pair agrees with itself on a big-endian machine as well:
the bytes move and the bits do not.

**It allocates, once per call, and that is a choice with a reason.** The
alternative is a scratch buffer that lives somewhere, and "somewhere" is a
kernel module — which a primitive cannot make the linker include, because C13's
primitives are expressions and not dependencies. `Generate.CoreJS.Prim` emits
one expression per primitive and has no way to say "and also link this file".
So the allocation stands until a backend measures it as the cost of something,
and Ryu calls `f64_bits` once per rendered float rather than once per digit.

*Measured and replaced 2026-09-15 (`m1b-bytes-prim.md` §BY3, §BY10, D235).* A
Geng `Bytes.Decode.float64` calls `f64_from_bits` once per value, and the
allocation made it 6.9 times the kernel's read. D206 had meanwhile given
primitives helpers emitted once per program, which is the "somewhere" this
section said was missing, so the four primitives now call helpers over one
shared buffer. `String.fromFloat` of 200,000 floats went from 13,299 to 12,267
ms.

`Generate.JavaScript.Builder` grew a `New` node for it, which is the first time
the JavaScript backend has needed `new` for anything but a kernel's own code.

### Y11.3 · What the corpus case pins

`corpus/accept/float-bits`, 31 rows, in four groups. The anatomy — `1.0` is the
exponent bias and nothing else, `-0.0` is the sign bit and nothing else, which
is **the one place a Gren program can see the difference between the two zeros
that `==` calls equal** (A2). The edges of the exponent field: all ones is an
infinity, all zeros is a subnormal, and the smallest subnormal is the bit
pattern `1` — the strongest row in the case, because a backend that stores a
double any other way cannot produce it. The round trip, at both zeros, at a
subnormal, at an infinity and at a `NaN`. And single precision, where the same
three fields are 1, 8 and 23 bits wide.

**`NaN` is pinned by its shape and not by its payload.** A1 gives Gren one
`NaN`, so which quiet-`NaN` bit pattern a host hands back is the host's
business; what every backend must agree on is that the exponent field is full,
the mantissa is not empty, and the value survives the round trip as a `NaN`.
Pinning `9221120237041090560` would have been pinning V8.

**Every row was authored from IEEE 754 and every row passed on the first run**,
which is the answer D68's rule is for: the case says what a double *is*, so a
backend agreeing with it is evidence rather than a tautology.

---

## Y12 · The port — **DONE, 2026-09-11**

§Y8's step 3, and step 4 with it. `String.fromFloat`'s digits are Geng's now:
`String.Ryu` is the shortest-digit algorithm, `String.Ryu.Tables` is the two
tables of powers of five it multiplies by, and **`String.fromFloat` no longer
calls `Number::toString` at all** — the three non-finite spellings §Y4 kept are
written out as the strings they are, so the JavaScript backend has no float
formatting of its own left in `core`.

**No row of `corpus/accept/inspect-floats` moved.** That is the whole of what
the ordering was for: the case was written in §Y10 against digits that were
JavaScript's, §Y2 had measured those to be the digits Ryu produces, and the
port had to arrive at the same 33 lines by a different route. It did.

### Y12.1 · What it is

`String.Ryu.decimal` takes a finite non-zero `Float` and answers
`{ mantissa : UInt64, exponent : Int }` — the shortest digits as a number, and
the power of ten the last of them stands for. `String.fromFloat` turns that into
the exponent `place` wants (the one the *first* digit stands for) by adding the
digit count less one, and `place` is untouched. So the split R5 asked for is
real in the code: **the digits are one module and the layout is another**, and
§Y10's layout was written first precisely so that this step could not quietly
change it.

About 420 lines of Gren, transcribed from `d2s.c` in Ulf Adams's reference
implementation with its names kept — `m2`, `e2`, `mv`, `vr`, `vp`, `vm` — so
that the two can be read side by side. The transcription is mechanical except
in one place, and it is not the place §Y5 predicted.

### Y12.2 · §Y5's decision was spent, and the cheap path was never needed

§Y5 decided 32-bit limbs and measured them at 24 bits wide, because
`Bitwise` has no `imul` and `Int` is a double. **None of that is in the code.**
D2 landed first, so `UInt64` is a type the language has, and `mulShift` is the
reference's own 64-bit path: `umul128` over four 32-bit partial products, each
exact because each is under 2^64, and `shiftRight128` as two shifts and an
`or`. The 24-bit limbs stay in §Y5 as the answer to a question nobody has to
ask now.

What is not mechanical is the **table**, and that is §Y12.3.

### Y12.3 · The tables are generated, from two formulas

`scripts/ryu-tables.py` writes `String.Ryu.Tables`, 618 entries of 128 bits
each as four `Array UInt64`:

```
POW5_SPLIT[i]      = floor(5^i * 2^(125 - pow5bits(i)))         i in 0..325
POW5_INV_SPLIT[q]  = floor(2^(pow5bits(q) - 1 + 125) / 5^q) + 1  q in 0..291
```

The roundings go opposite ways because `mulShift` uses the first to bound an
interval from inside and the second from outside. `pow5bits(e)` is the number of
bits in `5^e`, which the script computes exactly and the Gren approximates as
`(e * 1217359) >> 19 + 1` — **checked over the whole range the tables cover,
0 to 3528, with zero disagreements**, and the same for `log10Pow2` and
`log10Pow5`, which are exact to 1650 and 2620 respectively.

§Y7 said to generate the table rather than transcribe it and to check the
script's output against the reference implementation's own tables. The first
half is done and the second is replaced by something stronger, because there is
no copy of the reference here to check against: **the tables are checked by the
algorithm running over three million doubles**, where an entry wrong in its last
bit is a digit that disagrees with `Number::toString`.

### Y12.4 · What it cost, measured

**Validated against the compiled Gren itself, not a transcription of it.** The
generated JavaScript is a module wrapped in one function, so replacing its
`_Platform_export` line with an assignment of `String.fromFloat` onto the
wrapper's own parameter makes the real compiled function callable from node.
Over **3,401,688 doubles** — three million from a 64-bit xorshift, every decade
from 10^-330 to 10^310 at five mantissas, and 200,000 bit patterns at each end
of the range, which is where the subnormals and the shortening loop live:

| property | failures |
|---|---|
| the rendering reads back as the same double | **0** |
| the rendering matches R5's grammar | **0** |
| **the digits are `Number::toString`'s digits** | **0** |

***The third row was wrong, and §Y15 is where that is worked out.*** Run again
over the same families against `Number::toString` itself, 750 of 3,401,741
renderings differ — every one an exact tie, where §Y13's defect had made Ryu's
round-half-to-even unreachable and the port rounded half up instead. What that
row measured cannot be recovered, because the script was not kept; what
replaces it is `scripts/ryu-erl-sweep.py`, which is in the repository and which
compares three renderers rather than two. The two rows above stand: neither a
round trip nor the grammar can see a last digit that is one out and still
reads back.

The third is the one the port exists to be held to, and it is the same
measurement §Y10.2 made of the layout, now made of the whole thing. It is a
stronger measurement than §Y10.2's in one way that matters: §Y10.2 measured a
JavaScript transcription of the Gren and argued from 205 boundary vectors that
the two agreed. This measures the Gren.

***The link cost, which §Y10.4 registered and said to measure when the table
existed.*** The same do-nothing program that prints one float:

| | bytes | |
|---|---|---|
| before the port | 120,484 | digits from `Number::toString` |
| after | 170,490 | **+42%** |
| of which the four tables | 27,147 | 16% of the program |

And in bindings, which is what the link reports count: a corpus case that prints
a float went from 139 to 192, **+53 bindings**, on top of the +34 §Y10.2's
layout had already added. So a program that prints one float carries 27KB of
powers of five, and the tables are a little over half of what the port costs.

**No decision is taken about that here.** The two things that could be done —
Ryu's own `RYU_OPTIMIZE_SIZE` variant, which computes most entries from a
13-entry table at run time, and the dead-code question of whether a table that
is indexed can be pruned at all — are registered in `docs/open-items.md` and
neither is worth doing before a backend exists that cares. What is worth saying
is the shape of the cost: it is **per program, not per call**, and it is a
constant, so it does not grow with anything.

### Y12.5 · What is left of §Y8

*(Step 5 was done the same day, in §Y14, and the first bullet's guess about the
tables was wrong: they are not a different pair.)*

- **Step 5, `instance Inspect Float32`** and R5's `1.5f32` row, which needs
  Ryu's single-precision variant. The tables for it are a different pair and
  smaller; the algorithm is the same one at 24 bits of mantissa.
- **Erlang's `float_to_list(F, [short])`**, still unrun and still the thing that
  decides how much of §Y2's argument survives. There is no `erl` in this
  checkout. *(There was. §Y15.)*
- The C spike still prints `%.17g` with R5's layout patched on (§Y10.2). It
  could call this now, in the sense that the algorithm is portable Gren with no
  kernel under it but `f64_bits` — which is the point of having written it —
  but `Generate.LowC` has no conversion primitives at all yet.

## Y13 · What the port found: a literal with no annotation is an `Int`

Writing §Y12 turned up a defect in the fork that has nothing to do with floats,
and it is registered rather than fixed here (`docs/open-items.md`, under D149's
hole). It cost the port one type annotation and it could have cost a user a day.

```gren
plain : UInt64 -> UInt64
plain x =
    let
        one =
            1
    in
    x - one
```

This **compiles**, and the JavaScript it compiles to is `var one = 1;` followed
by a `UInt64` subtraction, which throws `TypeError: Cannot mix BigInt and other
types` the first time it runs. A top-level `shared = 1` used the same way does
the same thing. The version with `one : UInt64` written above it is correct.

**The mechanism is generalization, not the rigid variable D149 registered.**
`one` has no annotation, so it is generalized to `Num a => a`; `Core.Lower.Literal`
sees a type variable and takes the `Int` case, which is the hole D149 left; and
the use site then instantiates `a` at `UInt64` without anything going back to
fix the literal. Nothing defaults it, because defaulting closes an *ambiguous*
variable and this one is not ambiguous — it is used, at `UInt64`.

So the registered hole is **larger than it was written**. D149's item describes
the body of an `f : Num a => a -> a`, which is a function a user writes on
purpose; this is `let n = 1`, which is a line a user writes without thinking,
and at four of the six numeric types it is a runtime crash rather than a wrong
answer.

**And it suggests a third candidate the item does not list.** D149's two are
`fromInt` as a `Num` method, and refusing the literal. Neither is needed for the
inferred case: **do not generalize a value binding whose type carries a class
constraint** — Haskell's monomorphism restriction, learned there for this exact
reason. Then `one` stays monomorphic, the use site fixes it at `UInt64`, and a
binding nothing fixes is *ambiguous*, which §0's defaulting already closes at
`Int`. What it costs is that a binding used at two widths becomes an error, which
is the honest answer while `Num` has no `fromInt`. The rigid case — `Math.abs`,
and D149's own example — is untouched by it and still wants one of the two
candidates already written down.

It is **not fixed**, because it is a change to what typechecks and that is a
decision with its own number, its own corpus case and its own review. What the
port did instead is annotate the one binding that tripped it, with a comment
saying the annotation is load-bearing.

*It has the number now: **D157**, `classes.md` §0.3, written 2026-09-12 with
`accept/constrained-binding-monomorphic` and `reject/binding-used-at-two-widths`
beside it. Still unbuilt, and the review is what it is waiting on.*

---

## Y14 · Single precision: §Y8's step 5 — **DONE, 2026-09-11 (D156)**

The last of §Y8's five steps. `instance Inspect Float32` exists, R5's `1.5f32`
row is built, and what makes it R5's row rather than a widening is
`String.Ryu.decimal32`: Ryu at 24 bits of mantissa, whose digits are the
shortest that read back **as a single**.

Two rows of `corpus/accept/inspect-float32` are the whole of why this waited:

```
a tenth            0.1f32
a tenth, widened   0.10000000149011612
```

Both name the same `Float32`; widening is exact, so the second is a true
statement about the value. It is also the string an instance written over
`String.fromFloat` would have pinned into a corpus case, which is what
`m1b-int.md` §I17.4 Q4 refused to do a day before this existed.

### Y14.1 · What it is, and the three places it is not the double

`String.Ryu.decimal32` answers the record `decimal` answers, and
`String.fromFloat32` lays it out with `place` — the same `place`, so R5's
thresholds and R5's "a digit either side of the point" are one implementation
and not two. 247 lines with their comments, transcribed from `f2d` in
`ryu/f2s.c` the way §Y12.1's was from `d2d`, and **step 4 is not transcribed at
all**: the removal loops are the double's, called with a narrower interval.

Three things differ.

- ***The tables are the double's***, which is §Y14.2 and the finding of this
  step.
- ***`q` is not backed off by one.*** `scaleUp` and `scaleDown` take one
  decimal digit fewer than the exponent allows, so that the removal loop always
  runs and the digit it rounds on is always a digit it removed. `f2d` does not,
  and its reason is arithmetic this port does not have: one more digit would
  need 33 bits, where the reference deliberately keeps to 32 because 32-bit
  arithmetic is faster even on a 64-bit machine. The transcription follows it
  regardless — a port that departs from the original is a port that has to be
  argued about rather than read beside it — and what that costs is the third
  difference.
- ***So the digit to round on can be missing***, and when the loop will not run
  — which `(vp - 1) / 10 <= vm / 10` is the test for — step 3 computes it: one
  more `mulShift32`, one power of five lower, whose last digit is the one about
  to be dropped. `Scaled` gained a `lastRemoved` field to carry it into step 4,
  where it is always zero at double precision. That field is the only edit the
  double's path took, and it is what makes step 4 shareable rather than a
  fourth loop.

`mulShift32` is the other thing that is genuinely smaller rather than merely
narrower: a 26-bit mantissa times a 64-bit factor is two products that each fit
in a `UInt64`, so there is no `umul128` and no carry to chase, and the low 32
bits of the lower product are dropped without being computed.

### Y14.2 · The tables cost nothing, because they are the double's

§Y12.5 said "the tables for it are a different pair and smaller". They are not a
different pair: they are **the top halves of the same two**. A 64-bit factor is
a 128-bit one with its low half dropped, so both of Ryu's bitcounts come down by
64 — 125 becomes 61 — and `pow5Hi` and `pow5InvHi` are read as they stand, at
indices no larger than 47 and 30 where the double reaches 325 and 291.

This is the reference implementation's own default build. `f2s_full_table.h`,
the 78 dedicated 64-bit entries, is a compile-time option (`RYU_FLOAT_FULL_TABLE`)
and not what ships; the shipped path indexes `DOUBLE_POW5_SPLIT[i][1]`. The
survey's guess was the option, not the default.

**One of the two takes a `+ 1`** — `DOUBLE_POW5_INV_SPLIT[q][1] + 1` — and
leaving it out is a bug that costs 1,375,209 renderings their last digit. §Y14.5
is how it was found and §Y12.3's opposite roundings are why it is there.

What it means here is that **the single-precision half of R5 adds no table
bytes at all**, and one better thing besides: a program that prints a `Float32`
and never a `Float` links *half* the powers of five, because the low halves are
reachable from nothing it calls. §Y14.4 is that measured.

### Y14.3 · D156 · a non-finite `Float32` carries no suffix

R5's suffix rule is that `inspect` at a sized numeric type produces a string the
parser reads back as a literal of that width — `inspect 42i64` is `"42i64"` and
that is a program. **D156 is that the rule stops where the literals stop.**
`nan`, `infinity` and `-infinity` are what `inspect` writes at `Float32` as
well as at `Float`, with no `f32` on them, because there is no literal for a
non-finite value at any width: `nanf32` is not a spelling of anything, and A1
gives every backend the same three values, at both widths, with no way to write
one down.

`-0.0f32` does carry the suffix. It is a literal, and a narrow zero against a
wide one is the case the suffix was invented for — the rendering is the only
place the width shows.

The alternative was to suffix all four for consistency of the *type*, and what
that buys is the one thing a suffix is for — telling a `Float32` from a `Float`
in debug output — at the price of writing three strings no parser accepts. The
rule that survives is R5's own: the suffix is the literal read back, so where
there is no literal there is no suffix.

### Y14.4 · What it cost, measured

The same shape of measurement §Y12.4 made: one do-nothing program, printing one
number, compiled by the fork.

| the program prints | bytes | |
|---|---|---|
| an `Int` | 111,046 | no float formatting at all |
| a `Float` | 171,171 | of which 26,965 is the four tables |
| a `Float32` | **158,488** | of which **13,600** is *two* of them |
| both | 184,406 | |

The table bytes are the four array literals in the emitted JavaScript, which is
26,965; with the `var` and the name around each, 27,163. §Y12.4's 27,147 is
these same four tables counted a third way, and nothing below turns on which.

Three things in that table.

**A program that prints only a single is 12,683 bytes smaller than one that
prints only a double**, which is §Y14.2 made visible: `pow5Lo` and `pow5InvLo`
are reachable from `decimal` and from nothing `decimal32` calls, and the linker
drops them.

**Adding the second width to a program that already prints a double costs
13,235 bytes**, and none of it is tables — it is the code, which is the only
thing there was left to pay for.

**And a program that prints a double and no single grew by 124 bytes**:
171,047 before this step and 171,171 after. That is `Scaled`'s extra field and
the seeded rounding digit threaded through step 4, which is the price of
sharing the removal loops rather than writing them twice.

### Y14.5 · Every `Float32` there is, and the two things that found

§Y12.4 measured the double's digits over 3,401,688 values because there is no
measuring all of them. At this width there is. `scripts/ryu-f32-sweep.py` runs
the **compiled Gren** — the emitted module's export line replaced by an
assignment, as §Y12.4 did, so what is called is `core` and not a transcription
— over every one of the 2^32 bit patterns, sixteen shards wide, in about an
hour:

| property | failures |
|---|---|
| the rendering reads back as the same single | **0** |
| it matches R5's grammar, and its form matches its own exponent | **0** |
| nothing shorter reads back | **0** |
| the digits are the nearest decimal of that length that reads back | **0** |

over **4,278,190,080** values, which is 2^32 less the 2^24 patterns that are a
`NaN` or an infinity and never reach Ryu.

***Those four zeroes were true and one number beside them was not.*** This
section first printed **66,052** ties, and that count — not the table — was the
visible symptom of §Y15.3's defect: the port was rounding a tie up, which is
`toPrecision`'s answer, so the sweep's fourth property never reached the branch
that checks the tie-break and 8.3 million ties were silently counted as
agreement. The count above is the rerun, on the fixed `core` and with an exact
equidistance test. §Y15.5 is the whole of it, and the reason a gate over every
value in the type still could not see the thing it was guarding.

Two counts beside the zeroes, neither of them a failure and both explained in
`scripts/ryu-f32-sweep.js`'s header. **8,388,608 exact ties** — 2^23 — where two
decimals of the same length are equally near and Ryu takes the even one while
`toPrecision` takes the larger, which is the same rule `Number::toString`
follows. And **6 boundary cases**, where the nearest decimal of the answer's own length is
outside the interval altogether and the answer is its neighbour: the three
magnitudes `1.2621775e-29`, `1.5474251e26` and `1.2379401e27`, at both signs.
Asking the same question of the 508 power-of-two patterns alone finds the same
six, which is what says a power of two is the whole of that class — the interval
below one is half as wide, which is what `mmShift` is.

That is the second run. **The first found a bug in the port, and it is one the
corpus could not have found.**

***The reciprocal table needed a `+ 1` and did not have one.*** §Y14.2's finding
is that the single-precision tables are the double's top halves, and that is
true — but not *quite* as they stand. The reference's default build reads
`DOUBLE_POW5_INV_SPLIT[q][1] + 1`, and the `+ 1` is not a fudge: §Y12.3's two
formulas round opposite ways, the reciprocal **up**, because `mulShift` uses it
to bound the interval from outside. Dropping the low half of an entry that was
rounded up truncates it again and throws that rounding away, so the one has to
be put back. The power table is truncated by design and wants nothing.

Without it, **1,375,209 renderings of the 2^32 have a wrong last digit**, and
600,742 of those do not read back at all. With it, none do. It is 0.03% of the
range, on the `e2 >= 0` branch, at the values where the truncated product lands
on a boundary — and every row of `corpus/accept/inspect-float32` passes either
way, including the four that take that branch. A case cannot be written for
this. A sample could have found it: three million random patterns would have
turned up a thousand. What exhaustiveness buys is not the finding but what
comes after it: the table above is a statement about every value, where §Y12.4's
is a statement about 0.08% of them.

***And the run found something that is not a bug at all***, which is §Y14.6.

### Y14.6 · "Reads back" depends on what is reading, and JavaScript rounds twice

R5 says the shortest decimal that **reads back as the same value**. Reads back
through *what* turns out to be a question with two answers at this width, and
the sweep asked it the wrong way first.

At `0x15AE43FD` Geng renders `7.038531e-26`. The reference implementation
renders the same digits, and they are right: the exact decimal lies strictly
inside the interval of reals that round to that single, so a decimal → binary32
conversion that rounds **once** — C's `strtof`, and what Ryu is written against
— gives the value back. JavaScript cannot do that conversion. `Number(s)` rounds
the decimal to a double and `Math.fround` rounds the double to a single, and
twice is not once: the first rounding moves the value across the midpoint that
the second one then rounds away from. `Math.fround(Number("7.038531e-26"))` is
the *next* single up.

So there are **two** bit patterns in the whole 2^32 — one magnitude,
`0x15AE43FD`, at either sign — whose correct rendering this runtime cannot read
back through the two functions it has. The sweep counts them rather than failing
them, and decides "reads back" itself, by comparing the decimal with the
interval's two midpoints as integers.

**Nothing here changes the digits.** R5's contract is about decimal and binary,
not about a particular parser, and a rendering chosen to survive JavaScript's
double rounding would be a different string from every other backend's — which
is the one thing R5 exists to prevent. What it changes is a sentence that was
about to be written down: `String.fromFloat32`'s docstring says the round trip
is `String.toFloat` and then `Float32.fromFloat`, and that pair is exactly the
double rounding. It is wrong at those two and the docstring now says so.

What it wants is `String.toFloat32`, a primitive that rounds once, and that is
registered in `docs/open-items.md` rather than built here: it is a kernel
function on every backend, C and the BEAM have one already (`strtof`,
`binary_to_float/1` at 32 bits), and JavaScript needs the correction step that
`Number` does not do. It is also the only way `inspect (parse s) == s` — S5's
property, which R5's suffix exists for — can hold at `Float32` on this backend.

### Y14.7 · What is left of §Y8

§Y8 is done. What the survey left open and this did not close:

- **Erlang's `float_to_list(F, [short])`**, unrun since §Y2 and still the thing
  that decides how much of §Y2's argument survives. There is no `erl` in this
  checkout. *(There was, and running it found the defect the next bullet says
  this step did not touch. §Y15.)*
- The C spike still prints `%.17g` with R5's layout patched on (§Y10.2), for
  §Y12.5's reason: `Generate.LowC` has no conversion primitives yet.
- **D149's hole**, which §Y13 found and which this step did not touch. It cost
  `decimal32` the same one annotation it cost `decimal` — `mmShift : UInt64`,
  written out at both widths with the same comment.

## Y15 · Erlang's half of §Y2 — **DONE, 2026-09-12**, and it found a wrong digit

§Y2 split R5's first argument in two — digit generation and rendering — and
measured the JavaScript half over 299,876 doubles. The Erlang half was left as
an assertion in a document, here and in `representation.md` and twice in
`open-items.md`, on the grounds that there was no `erl` in this checkout.

**There was.** `devbox.json` has pinned `erlang 27` since `int64-migration.md`
needed a BEAM to run `bench:beam` against, so `escript` sits in
`.devbox/nix/profile/default/bin` beside `node` and `gren`, and the whole of
what blocked this for three days was a sentence nobody checked. Nothing was
installed to run what follows.

`scripts/ryu-erl-sweep.py` is the measurement. Three renderers over one set of
values — Geng's `String.fromFloat`, called out of the compiled `core` the way
§Y12.4 and §Y14.5 call it, JavaScript's `Number.prototype.toString`, and
Erlang's `float_to_binary(F, [short])` — with **every rendering reduced to
`(sign, significant digits, exponent of the first digit)` by one function**, so
that digits and layout are counted apart and a disagreement cannot be an
artefact of three parsers. The values are the rows of the two `inspect` cases,
which is what `open-items.md` asked for, and then §Y12.4's families again.

### Y15.1 · R5's claim about digits holds

`corpus/accept/inspect-floats` has 26 `inspect` rows. **Three of them have no
BEAM float at all** — `nan`, `infinity` and `-infinity`, which is A1's whole
subject and `arithmetic.md`'s: an Erlang float is finite or it is an exception.
Of the 23 that remain, **23 agree on digits** and 20 on layout.

Then §Y12.4's families, which is what "the same vectors" has to mean once the
corpus is exhausted — three million from a 64-bit xorshift, every decade from
10^-330 to 10^310 at five mantissas, and 200,000 bit patterns at each end of the
range, less the patterns that are not finite non-zero doubles:

| over 3,401,741 doubles | differ |
|---|---|
| Geng's digits vs Erlang's | **0** |
| JavaScript's digits vs Erlang's | **0** |
| Geng's digits vs JavaScript's | **0** |

So R5's sentence survives, and §Y2's distinction with it: the runtimes agree on
digits and disagree on layout, and it is now a measurement rather than a claim.

**The table above is what the run says today, and not what it said first.** The
three zeroes are the *fixed* port. The first pass had Geng disagreeing with both
of the others — §Y15.3 — and the three-way shape is what made that finding cheap
to read: two independent implementations agreeing with each other and not with
us is a much narrower accusation than one oracle disagreeing.

### Y15.2 · The layout disagreement is bigger than R5's example, and a different shape

R5 says the two "disagree on exponent rendering (`1e+21` versus `1.0e21`)",
which reads as a disagreement about how to spell an exponent. It is not. **The
two runtimes disagree about when to write one at all, and by different kinds of
rule.**

JavaScript's rule is a threshold on the decimal exponent: scientific at ≥ 21 or
≤ −7, which is §Y3's measurement and which R5 now matches exactly. Erlang has no
threshold. `float_to_binary(F, [short])` writes **whichever of the two forms is
shorter**, and a tie goes to the fixed one:

| value | Geng / JavaScript | Erlang | why |
|---|---|---|---|
| `1.0e-4` | `0.0001` | `0.0001` | six characters each; the tie goes to fixed |
| `1.5e-4` | `0.00015` | `1.5e-4` | seven against six |
| `1.0e-6` | `0.000001` | `1.0e-6` | eight against six |
| `1.0e14` | `100000000000000.0` | `1.0e14` | seventeen against six |
| `1.2345678901234567e14` | `123456789012345.67` | `123456789012345.67` | eighteen against twenty-one |
| `1.0e20` | `100000000000000000000.0` | `1.0e20` | R5's threshold has not fired yet |

Over the same 3,401,741 doubles the two forms differ **39,361 times, 1.2%**, and
the census says where: at first-digit exponents −6 to −4 and 15 to 20, four to
five thousand in each decade, with a scattering of one or two per decade in
between where a value with very few digits sits in the middle of the fixed
range. The boundaries are not R5's, because Erlang is not answering R5's
question.

None of this changes a decision. It sharpens the argument: **delegating the
*layout* to a runtime would diverge on more than one double in a hundred**,
which is a stronger sentence than R5's example carries, and it is exactly the
kind of divergence the differential harness exists to catch. The digits could
have been delegated on the two backends that have them, and C is why they are
not.

### Y15.3 · The same run found a wrong digit in Geng, and §Y13's defect is the cause

The first 20,000 values of the sweep turned up six where **Geng disagreed with
both** JavaScript and Erlang, which are the two that agreed with each other.
Over the whole set it is **750 of 3,401,741**, and every one of them is an exact
tie:

| the double, exactly | JavaScript and Erlang | Geng |
|---|---|---|
| `1394865425023536.25` | `1394865425023536.2` | `1394865425023536.3` |
| `-167581363823776.125` | `-167581363823776.12` | `-167581363823776.13` |
| `1712200237658961.25` | `1712200237658961.2` | `1712200237658961.3` |

Two decimals of seventeen digits are equally near, both read back, and which one
is *the* answer is a convention — **round half to even**, which is what
ECMAScript specifies, what Erlang does, and what Ryu's reference implementation
does. Geng was rounding half up.

`removeExactly` has the rule, transcribed correctly from `d2s.c`:

```gren
lastRemoved =
    if
        afterZeros.vrIsTrailingZeros
            && afterZeros.lastRemoved == 5
            && remainderBy 2 afterZeros.vr == 0
    then
        4
```

**It was dead code.** The chain:

1. `scaleUp` and `scaleDown` build their result as an unannotated `let` binding,
   `base = { …, lastRemoved = 0, … }`. `lastRemoved` is the only field a bare
   literal reaches, so `base`'s inferred type generalizes over it, and §Y13's
   defect lowers a generalized numeric literal at `Int`. The emitted JavaScript
   is `lastRemoved: 0` where every other `UInt64` in the record is `0n`.
2. `exactLoop`'s first iteration asks `state.lastRemoved == 0`, which is
   `Eq UInt64`'s method, which is `===`. **`0 === 0n` is `false`.**
3. So `vrIsTrailingZeros` is cleared on the first iteration of the loop,
   whatever it was, and the tie rule above can never fire.
4. Every exact tie rounded up instead of to even.

Nothing crashed. `open-items.md` says of this defect that "the failure is a
runtime crash", and that is the *lucky* case: here the same `1n === 1` is
`False` produced a wrong answer silently, in the one function the whole port
exists to make identical across backends.

**The fix here is an annotation** — `base : Scaled` in all four scaling
functions, which stops the binding generalizing and pins the literal at
`UInt64` — and it is the same workaround §Y13 applied to `mmShift`, with the
same comment saying the annotation is load-bearing. The defect is still
registered and still unfixed, and its item in `open-items.md` now says what it
costs rather than only that it crashes. **The recommended answer has not
changed and this is the second argument for it**: do not generalize a value
binding whose type carries a class constraint. *That is **D157** as of
2026-09-12 (`classes.md` §0.3), and this section is the argument its write-up
leads with — a crash is a bug report and a wrong digit is a silent one.*

### Y15.4 · Erlang cannot answer R5's `Float32` row at all

`open-items.md` named `corpus/accept/inspect-float32` as one of the two vector
sets to run this against. It cannot be run: **the BEAM has no single-precision
float.** `<<F:32/float>>` is a storage format, not a type — what comes back out
of one is an ordinary double that happens to be a single's value — and
`float_to_binary(F, [short])` of that double is the *double's* shortest digits.
Those are not the single's, and that is the whole point of `decimal32` existing
(§Y14):

| row | Geng / R5 | Erlang, of the widened double |
|---|---|---|
| a tenth | `0.1f32` | `0.10000000149011612` |
| a third | `0.33333334f32` | `0.3333333432674408` |
| largest | `3.4028235e38f32` | `3.4028234663852886e38` |
| 24 bits of mantissa | `16777216.0f32` | `16777216.0` |

**7 of the 20 finite rows agree**, and they are the seven the two widths spell
the same because the value is a small dyadic — `1.0`, `-42.0`, `1.5`, `-2.25`,
both zeros and `16777216.0`. The other thirteen are the digits of a *different*
number.

So Erlang is an oracle for the double and not for the single, and R5's
`Float32` row keeps the oracle §Y14.5 gave it: every one of the 2^32 patterns,
checked against the interval arithmetic rather than against a runtime. The
BEAM's own 32-bit facility is a parse (`binary_to_float/1` at 32 bits, which
`open-items.md` already names as a candidate kernel for `String.toFloat32`) and
not a render.

### Y15.5 · The single-precision gate could not see the rule it was guarding

`decimal32` shares `removeExactly` with `decimal`, so §Y15.3's defect was in
the single-precision path too — and §Y14.5 ran **every one of the 2^32 bit
patterns** through it and reported no digit failure at all. That is worth
understanding, because that sweep is the strongest gate in this document.

Its fourth property asks whether the digits are "the nearest decimal of that
length that reads back", with `toPrecision` as the reference, **and it is only
asked when the two disagree**. `toPrecision` is correctly rounded and rounds a
half **away from zero**; Ryu rounds a half **to even**; so on a tie the two are
meant to differ, and the sweep has a branch that accepts our answer when it is
the even one. Under the defect Geng rounded half up — which is `toPrecision`'s
answer — so the two agreed, the branch was never reached, and the case the
branch exists to check never arose. **A property that only fires on
disagreement cannot see a rule whose breakage causes agreement.**

Measured, by rendering every 997th pattern through the compiled `core` before
and after the fix: **8,347 of 4,291,064 sampled renderings move, 0.19%**, every
one of them a last digit going from odd to even. Over the whole range that is
the tie count the sweep now reports — **8,388,608, which is 2^23 exactly** —
and the two arrive at the same number by different routes, because under the
defect every tie matched `toPrecision` and so every tie is a rendering that
moved.

***And the rerun found two failures that were the gate's own.*** At
`0x39800000` and its negation — the single `2^-12`, which is exactly
`0.000244140625` — `0.00024414062` and `0.00024414063` are equidistant, so it is
a tie and the even answer is right. The sweep decided equidistance by
subtracting in **doubles**, where each decimal's own parse has already been
rounded, and the two distances come out unequal in the last ulp. It is exact
now — `ourD + theirD == 2v / 10^p`, compared as integers — which is the
exactness the rest of that file already had for the interval, and it is the
third thing in this document that a double could not be trusted to decide.

Rerun whole, on the fixed `core` and with the exact test, all four properties
are zero again over all 4,278,190,080 values, and the counts beside them are
2^23 ties, the same 6 boundary cases and the same 2 that JavaScript's double
rounding cannot read back. **The table in §Y14.5 stands as printed; the number
under it did not.**

### Y15.6 · What it leaves

- **R5's sentence is a measurement now** at `Float`, in both halves: the digits
  agree over 3,401,741 doubles and the layouts differ on 1.2% of them. The
  `Float32` row keeps the oracle §Y14.5 gave it, because the BEAM has no single.
- **§Y13's defect is twice as expensive as its item said** and still unfixed.
  The port now carries six load-bearing annotations rather than two.
  *Fixed 2026-09-13 by D157 (`m1b-classes.md` §G50), and all six annotations
  are deleted. The sweeps that measured their absence are in §G50.*
- The C spike still prints `%.17g` with R5's layout patched on (§Y10.2), for
  §Y12.5's reason: `Generate.LowC` has no conversion primitives yet.
- Nothing here needed a decision number. The tie-break was never a choice —
  `d2s.c` has it, ECMAScript specifies it and Erlang does it — it was a
  transcription that a defect made unreachable.

## Y16 · What it costs on JavaScript — **DECIDED: a shortest-digits primitive (D328)**

This document's opening says the deliverable is not a faster float printer, and
that stands: **nothing decided here changes a digit or a byte of any
rendering.** But D219 registered `String.fromFloat`'s cost on JavaScript as its
own item, to be "decided with its own short measurement" (`m1b-json.md` §O7.8),
and this is that measurement. Written 2026-09-17, against `core` at `1158ef1`
and the fork at `95304cb3`.

Method throughout: **the compiled `core` itself**, by §Y12.4's export trick —
a one-module application built with `--optimize`, its `_Program_export` line
replaced by an assignment of the symbols wanted onto the wrapper's parameter, so
`String.fromFloat`, `String.Ryu.decimal`, `String.fromUInt64` and `String.place`
are callable from node. 400,000 floats, best of five, node 22.19.0 unless a row
says otherwise.

### Y16.1 · Where the 2.6 µs goes, and the multiply is not most of it

| | ns/float | share |
|---|---|---|
| **`String.fromFloat`, whole** | **2,633** | |
| `String.Ryu.decimal` — the algorithm | 1,804 | 69% |
| `String.fromUInt64` — the mantissa's digits | 393 | 15% |
| sign, `place`, the concatenations — R5's layout | 436 | 17% |
| *host `String(x)`, for reference* | *73* | *the wart, **36×*** |

Medians of three runs of `bench/ryu/cost.js`; the whole row moves between 2,600
and 2,700 ns and the host row between 71 and 80, so the ratio is 33–37× and
"about 35" is what it should be called. §O4's 43× was 3.2 µs against 75 ns, on
a `core` two ports ago.

The obvious suspect is `mulShift`, and it is not the answer. A 64×64→128
`umul128` as the fork emits it — four `BigInt` products, the middle column, no
`asUintN` on `&`, `|` or `>>` because `Prim.hs` wraps only where an operation
can leave the range — costs **78 ns**, and Ryu does six per float. That is
470 ns of `decimal`'s 1,804, so **the multiply is a quarter of the algorithm
and the other three quarters are the `BigInt` traffic around it**: every
`Bitwise.and`, `shiftRightZfBy` and `shiftLeftBy` is a heap-allocating
operation that V8 shows
as its own frame, which is what §O4's profile was saying when it put
`shiftRightZfBy` at 12.5% and `umul128` at 3.9%. There is nothing left to shave
in the lowering; the cost is the representation.

**The engine matters more than anything else in this section.** The same
compiled function:

| | `String.fromFloat` | `String(x)` | ratio |
|---|---|---|---|
| node 18.19.1 | 7,631 ns | 89 ns | **86×** |
| node 22.19.0 | 2,633 ns | 73 ns | **36×** |

V8 made `BigInt` about six times faster between the two LTS lines — the same
`umul128` is 496 ns on node 18 and 78 on node 22 — so any ratio quoted for this
wart is a statement about an engine version as much as about `core`. The floor
is node 20 already (`open-items.md`, the extern `String` check), and this is a
second reason the version is not incidental.

### Y16.2 · The host has the digits, and the digit the specification leaves open is not in dispute

`Number.prototype.toExponential()` with no argument is ECMA-262's *shortest
digits that round-trip*: the spec asks for integers `n`, `e`, `f` with
`10^f ≤ n < 10^(f+1)`, `𝔽(n × 10^(e−f))` equal to the value, and **`f` as small
as possible**. §O4 measured its digits against `Number::toString`'s over
1,999,031 doubles. Re-measured here against the **compiled Geng**, which is the
stronger comparison and the one §Y12.4 said to prefer:

**0 disagreements over 503,040 values** — the `i/7` family §O4 timed, every
decade from 10⁻³³⁰ to 10³¹⁰ at five mantissas, and 300,000 random bit patterns
(`bench/ryu/agree.js`).

The reason to look harder is the note attached to that spec step: the least
significant digit of `n` **is not necessarily uniquely determined** by those
criteria. Ryu's rule is tie-to-even, `d2s.c` has it and §Y15.3 is the defect
that made it unreachable — so if an engine resolved the same freedom another
way, the agreement above would be luck. Measured:

- **22% of random doubles have more than one shortest spelling that reads
  back** — 2,000 of 8,857, found by taking `toExponential()`'s digits and
  asking whether the last digit ± 1 also parses back to the same double. The
  freedom the note describes is not a rare corner; it is a fifth of all values.
- **V8 and SpiderMonkey choose the same spelling on all 2,000**, and so does
  Geng's Ryu: 0 disagreements either way. The Gecko half was run headless
  through Firefox 155.0 over the same 2,000 bit patterns.

So the freedom is real in the specification and empty in practice: both engines
pick the nearest decimal and break an exact tie to even, which is what Ryu
does. **It is a specification gap, not an observed divergence** — but it is the
reason the primitive below is defined as "the same digits Ryu computes" and
pinned by a differential, rather than as "whatever the host prints".

### Y16.3 · What each road is worth

Three roads were registered. All three, measured:

| road | ns/float | vs today | what it costs |
|---|---|---|---|
| today: Ryu over `UInt64` | 2,713 | 1× | — |
| **primitive answers digits + exponent; Geng `place` stays** | **385** | **7.0×** | the digits leave Geng on JS |
| primitive answers the finished R5 string | 189 | 14.3× | R5's layout leaves Geng too |
| Ryu rewritten over §Y5's 24-bit limbs | *est. 250–650* | *est. 4–10×* | a 400-line rewrite; the tables stay |
| `UInt64` as a lo/hi pair on JS | *est. 400–900* | *est. 3–6×* | R2.1's rejection: FFI |

Medians of four runs of `bench/ryu/primitive.js`, whose ratio moves between 6.8
and 7.7 — call it **seven**. The first row is the same measurement the table
above splits, taken again in this program's company.

The two primitive rows are measured end to end, including R5's layout, and both
were checked to give `String.fromFloat`'s exact answer. The two estimates are
estimates and say so; what is measured under them is the arithmetic alone, at
the same 64×64→128 multiply:

| `umul128` | ns |
|---|---|
| `BigInt`, as emitted today | 78.4 |
| **§Y5's 24-bit limbs over doubles** | **8.1** |
| lo/hi pair of int32, with `Math.imul` | 18.0 |

All three checked against `BigInt` over 200,000 random products before they were
timed — 0 mismatches, which is §Y5's own check re-run (`bench/ryu/umul128.js`).

§Y5's limbs were decided, measured at 24 bits and then spent unused when D2
landed first. They are genuinely **9.7×** the `BigInt` multiply, and they still
lose: **even a tenfold `decimal` lands at best where the primitive
already is**, while keeping 27 KB of powers of five in the program. The lo/hi
pair is R2.1's rejected representation and its rejection was never about speed.

**So the primitive dominates both arithmetic roads, and the middle row is the
one to take.** It keeps `place` — R5's layout, the module split §Y10 exists to
protect — in one portable place, and the 196 ns the row below it would buy on
top is not worth four backends each spelling `1.0e21` for themselves.

### Y16.4 · `Float32` has no host route, and the reason is §Y15.5's

`toExponential()` on a widened single gives **the double's** shortest digits,
which §Y14 is the whole argument against: `0.1f32` must render `0.1`, not
`0.10000000149011612`. The candidate is a search — `toExponential(k)` for
`k` = 1…9, taking the first whose value survives `Math.fround` — and it is
measured here for the first time:

| | |
|---|---|
| agreement with `String.fromFloat32` | **2,094 disagreements over 1,069,281 bit patterns — 0.196%** |
| speed | 846 ns against Ryu's 1,023: **1.2×** |

Every disagreement is a tie, and every one is Ryu's even digit against the
search's odd one — `267.14062` against `267.14063`. That is §Y15.5's rule and
§Y15.5's number: the tie rate over all singles is 2^23 of 2^32, **0.195%**, and
this sample reproduces it. `toExponential(k)` with an explicit `k` is correctly
rounded and rounds a half *away from zero*; `toExponential()` with no argument
runs the engine's shortest-digits path, which breaks a tie to even. **They are
different algorithms in the same method**, and only the second one is the one
Ryu agrees with.

So: **`String.fromFloat32` keeps Ryu**, on both counts — the host route is
wrong 0.196% of the time and 1.2× is not worth a differential to police. D328
is about `Float` alone.

### Y16.5 · The size argument is smaller than the item says, and now it is measured

`open-items.md` says a shortest-digits primitive "would take them out of every
JavaScript bundle", on §O12.7's finding that `Platform.js` reached the encoder
so every program linked Ryu. **That has not been true since `Platform.js` was
deleted** (§SO19.3), which `warts.md` §2 suspected and nobody had measured.
Measured, three one-module applications built with `--optimize` against this
`core`:

| program | bytes | gzipped | Ryu tables linked |
|---|---|---|---|
| `Hello`, writes `"hello"` | **48,632** | 12,606 | **none** |
| `PrintFloat`, writes `String.fromFloat 1.5` | 114,591 | 34,332 | all four — 26,965 bytes |
| `PrintFloat32`, writes `String.fromFloat32 1.5f32` | 101,662 | 27,292 | `pow5Hi`, `pow5InvHi` |

The 176 KB figure in the item is stale by more than half, and the shape of the
cost is different from the one it describes: printing a float adds **65,959
bytes** to a program, 27 KB of it tables, and a program that prints no float
pays nothing at all. `decimal32` multiplies by the high halves only, which is
why the `Float32` row links two tables and not four — §Y14.2 said the tables
were shared and this is what sharing them looks like at the link.

**This weakens the size half of the argument and does not touch the speed
half.** Most real programs print a float somewhere; `hello` does not.

### Y16.6 · D328

**D328: `String.fromFloat`'s digits come from a primitive, and the Ryu port
stays as its portable implementation.** The primitive answers the shortest
round-trip digits and the decimal exponent of a finite non-zero `Float`;
`String.place` and every other line of R5's layout stay in Geng and are not
touched. On JavaScript it is `toExponential()`; on a backend with no host
shortest printer — C at M3, WasmGC at M5 — it is `String.Ryu.decimal`, which is
why the port is not deleted and why §Y12's tables stay generated and checked in.
Measured at **7.0×** on the compiled `core` — 2,713 ns a float to 385 — and it
takes 27 KB of powers of five out of every JavaScript program that prints a
`Float` and no `Float32`.

What D328 does **not** do:

- **It does not make a rendering per-backend.** The digits are defined as the
  ones Ryu computes, not as the ones a host prints, and a backend whose host
  disagrees must use the port. §Y16.2's two engines agree over 503,040 values
  and over the 2,000 the specification leaves open, which is what makes the
  substitution legal under U5 and R5 — *where hosts agree*, and the corpus is
  how "agree" is checked from here.
- **It does not touch `Float32`** (§Y16.4), `inspect`'s format, `place`, R5's
  thresholds or any expectation. `corpus/accept/inspect-floats` must not move,
  and that it does not move is the gate, exactly as it was in §Y12.
- **It does not settle the primitive's signature.** A C13 primitive answering a
  record is new, and the three shapes — one primitive answering
  `{ digits : String, exponent : Int }`, two primitives computing twice, or one
  answering a normalized `1.5e-7` string that Geng splits — have not been
  measured against each other. The third is the most C13-shaped and the only
  one with an unmeasured Geng-side cost. This is what the implementation step
  settles first.

**Rejected: rewriting Ryu over §Y5's 24-bit limbs** (§Y16.3). 9.7× the
multiply, a 400-line rewrite of the one module in `core` that is transcribed
from a reference, and it lands no better than the primitive while keeping the
tables. §Y5's measurement stays what it was: the answer if a backend ever needs
64-bit arithmetic without a 64-bit type.

**Rejected here, not on its merits: `UInt64` as a lo/hi pair on JavaScript.**
It would help this *and* `Int64`'s 22–33× (`warts.md` §1.2), but R2.1 rejected
it on the FFI boundary F2 pins, not on speed, and nothing in this section
disturbs that. It belongs to `warts.md` row 2, not to row 1.

### Y16.7 · The steps

1. **Settle the signature** — the three shapes above, measured on a built
   `core`, since the Geng-side split is the only unmeasured part of the 7.0×.
2. **`f64_shortest_digits` in C13's table**, with the JavaScript lowering and
   the rule that a backend without a host shortest printer calls
   `String.Ryu.decimal`. `docs/core.md` C13 carries the row.
3. **`String.fromFloat` over it**, with `String.Ryu` kept and still reached by
   `fromFloat32`.
4. **The differential**, which is what replaces the argument: the primitive's
   answer against `String.Ryu.decimal`'s over the families §Y16.2 used, run as
   part of the gates, so a host that stops agreeing is a failure and not a
   silently different digit. §Y6's warning — that the substitution "stops being
   right the moment a second backend exists, and it will stop being right
   silently" — is the same warning at a smaller scale, and the same answer.
5. **Re-measure the three programs of §Y16.5**, which is what closes the size
   half of the item.

**Every number above is in the tree**, as `bench/ryu` — three Geng programs to
build, `export.sh` for §Y12.4's trick, and a script per subsection, listed in
its `README.md`. That is not politeness about reproducibility: §Y16.1's split
and §Y16.3's comparison are the whole argument for D328, and the ratio moved by
a factor of three between two node versions while this section was being
written. A decision whose numbers cannot be re-run on the next engine is not
one this repository can keep.

### Y16.8 · D328 built — and D340, its shape

Done 2026-09-18, as `warts.md` §7 item 7 (D332). All five of §Y16.7's steps,
with one change to what step 2 said, which is D340.

**Step 1, the signature.** The three shapes, each wired to the compiled
`core`'s own `place` and checked against `String.fromFloat` on 400,000 values
before it was timed (`bench/ryu/signature.js`; the Geng half of the third is
`bench/ryu/src/Signature.geng`), best of seven, three runs:

| shape | ns a float |
|---|---|
| one primitive answering `{ digits, exponent }` | 281–286 |
| **one answering `15e-7`, which Geng splits** | **308–337** |
| two primitives, each computing the digits | 356–362 |

The record is 10–20% faster, and was not taken. A backend would have to build
a Geng record in its own lowering, and under `--optimize` a record's fields are
renamed, so the backend-built value would name Geng's field names the way D254
forbids a primitive to name a constructor, and the way an emitted helper naming
a Geng value is a latent bug. C13 has no primitive answering a record, and this
is not the case to start one for. The string is `Float -> String`, which every
backend can answer and none can get wrong by renaming.

**D340: the "primitive" is an `@externPure` with a Geng body, not a C13
code.** §Y16.6 said the digits come from a primitive and that a backend with no
host shortest printer uses `String.Ryu.decimal`. A C13 primitive cannot say
that — a primitive has no body, and a backend that wanted Ryu would have to
name a Geng function from its lowering. An `@externPure` with a Geng body says
exactly it, and D338 has just made that the rule for `core`: `String.shortestDigits
: Float -> String` is `@externPure(js, "String", "shortestDigits")`, its
JavaScript is `Math.abs(x).toExponential()` with the point and the plus sign
dropped (`src/Ext/String.js`), and its body is Ryu. So:

- Every backend without a `js` row compiles the body: C at M3 and WasmGC at M5
  get Ryu with nothing to wire, and so does the BEAM until it writes an
  `erlang` row over `float_to_list(X, [short])`, which §Y15 found agrees on
  every digit.
- The `geng-hs-bodies` target compiles the body on JavaScript, so every corpus
  case that prints a float is already a differential between the host and Ryu.
- No `Core.Prim` code, no wire change, and nothing for `accept/prim-coverage`
  to learn.
- The extern boundary costs nothing measurable: the shape estimate was 308–337
  ns, and the built function is 319.

**Step 3.** `String.fromFloat` splits `shortestDigits`' answer at the `e` and
hands the parts to `place`, which is untouched, as is every line of R5's
layout. `String.Ryu` stays, reached by `fromFloat32` on every backend and by
`shortestDigits`' body.

**Step 4, the differential.** `corpus/accept/float-shortest-digits` prints
2,955 values: the 2,000 ties §Y16.2 found, given by their bits; every power of
ten from `1e-323` to `1e308`; `i / 7` for 1 to 300; and the edges. Its
`expected.txt` was printed by `geng-hs-bodies` — Ryu — and `geng-hs`, the host,
prints the same file. A host that stops agreeing fails a gate.
`corpus/accept/inspect-floats` did not move.

**Step 5, re-measured.** `bench/ryu/built.js` and `size.sh`, node 22.23.2:

| | before (§Y16.1, §Y16.5) | D328 built |
|---|---|---|
| `String.fromFloat` | 2,633 ns; 2,210 after D333 | **319 ns** |
| against the portable path (the same program, Geng bodies) | — | **7.2×** faster |
| against the host's `String(x)` | 35× | **4.5×** |
| `hello` | 48,632 bytes | 48,719 |
| a program printing a `Float` | 114,591 bytes | **67,374**, no Ryu table |
| what printing a `Float` costs | 65,959 bytes | **18,655** |
| a program printing a `Float32` | 101,662 bytes | 100,011, two tables |

`hello` grew 87 bytes, which is `_Crash_todo` (D335), emitted into every
program as `_Record_update` is. The JSON encoder of a float-heavy document,
11,511 ms against `Json.js`'s 305 at §BY10, is re-measured with the rest of
`warts.md` §7's "after the seven". It did not move: `Json.Value.number` calls
`Ryu.decimal` itself and never reaches `String.shortestDigits`, which D340 did
not route, so the encoder is 9,034 ms where `String.fromFloat` of the same
floats is 1,899 (`warts.md` §7, "After the seven, measured"; registered in
`open-items.md`). D341 closed it the same day (§Y16.9).

Gates: `run.py` 1,002 case-runs, 863 pass, 37 known divergences, 102 skips, no
failures — `float-shortest-digits` passing on all five fork targets, the
bodies target among them. `core-golden` moved 22 links, each by one extern,
`String.shortestDigits`, and the bindings and fields Ryu took with it; `fmt`
changed no Core; `wire`, `cache`, `repl`, `spike`, `proto`, `resolve` and
`suites` unmoved.

### Y16.9 · D341: the JSON encoder takes the same row

Done 2026-09-18, decided the same day. `warts.md` §7's "after the seven"
found that D340 had reached `String.fromFloat` and not the JSON encoder:
`Json.Value.number`, which `Json.Encode.float` writes through, called
`Ryu.decimal` itself and laid out `JSON.stringify`'s form from its mantissa
and exponent, so encoding 200,000 floats was 9,031 ms where `String.fromFloat`
of the same floats was 1,911, and a program that encoded a float linked the
Ryu tables. Gilbert decided to move it onto `shortestDigits`.

**D341: a module reaches another module's extern row by declaring it again.**
The obvious route was `String` exposing `shortestDigits`, and it would have made
a function answering `15e-7` public API of an exposed module, for every backend,
forever. Moving it into the unexposed `String.Ryu` was not possible either: its
body needs `String.fromUInt64`, and `String` imports `String.Ryu`. But an
extern row is named by its file and its function, not by the module declaring
it — `Json.Value.parseWith` is already `@externPure(js, "Json", …)` — so
`Json.Value` declares `@externPure(js, "String", "shortestDigits")` privately,
with the same Geng body. What that costs and what it does not:

- **One implementation per backend.** The emitted program has one
  `shortestDigits` function in `src/Ext/String.js` and two checked wrappers,
  one per declaration (`_Extern_arity('Json.Value.shortestDigits',
  'src/Ext/String.js', 'shortestDigits', …)`). An `erlang` row at M2 is
  written once and serves both.
- **The Geng body is written twice**, six lines of Ryu over
  `String.fromUInt64`. Both are compiled by `geng-hs-bodies`, and both are
  held to the host by a corpus case each, so the two cannot drift apart
  without one of the cases failing on that target.
- **The layout stays `Json.Value`'s.** `number` splits `15e-7` at the `e`, as
  `fromFloat` does, and lays the parts out as `Number::toString` does: `100`,
  `1e+21`, `1e-7`, zero as `0`, `NaN` and the infinities as `null`. Only where
  the digits come from changed; the integer fast path below 2^31 is untouched.

**The case.** `corpus/accept/json-encode-floats` is `float-shortest-digits`'
2,955 values, with JSON's edges added — both zeros, `NaN`, the infinities, the
integers either side of 2^31, `2^53 + 1`, `12345678901234567890` — 2,967 rows,
each written through `Json.Encode.float`. Its `expected.txt` is node's
`JSON.stringify` of each value, generated in JavaScript from the case's own
source rather than by the fork, so it is also what stock's `Json.js` wrote. It
passes on all five fork targets, `geng-hs-bodies` among them; stock skips it,
since the ties are given by their bits (`sized-numeric-types`).

**What it did**, `bench/json/built`, `--optimize`, ms for 20 rounds, medians of
five, base and candidate interleaved, base being `core` at `51235d7` through
`GENG_CORE`:

| row | `Json.js` | before | D341 |
|---|---|---|---|
| encode numbers | 290 | 9,031 | **2,092** (7.2×) |
| encode records | 164 | 2,203 | **1,143** (7.0×) |
| `String.fromFloat` of the numbers | 12,649 | 1,911 | 1,910 |
| encode text, parse numbers, decode numbers | | 174, 329, 425 | 173, 333, 424 |

A program that writes `String.fromFloat 1.5e-7` and a `Json.Encode.float`
array is 134,639 bytes before and **87,339** after, and its only mentions of
Ryu are the comments in `src/Ext/String.js`. What is left of the encoder's 7×
is the rope and the per-codepoint scan `warts.md` §7 profiled, and the same
`toExponential()` plus a split that `fromFloat` pays.

Gates: `run.py` 1,008 case-runs, 868 pass, 37 known divergences, 103 skips, no
failures — `json-encode-floats` passing on all five fork targets. `core-golden`
moved nine links, each by one extern, `Json.Value.shortestDigits`, and by the
Ryu bindings and fields it no longer reaches (419 bindings to 364 in
`core-crypto`); `prim-coverage` still reaches Ryu through `fromFloat32`, so it
lost ten bindings and gained a field, and its primitive list did not move.
`deps.sha256` moved for `core.Json.Value`, and the new case has its golden.
`fmt` failed on the same link diffs before the update and not otherwise;
`repl`, `spike`, `wire`, `cache`, `proto`, `resolve` and `suites` unmoved.
