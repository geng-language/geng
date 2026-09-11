# Shortest round-trip floats

Status: **survey written 2026-09-09; §Y8's steps 1 and 2 are built.** R5's
layout is `String.fromFloat`'s (§Y10) and the four `*_bits` primitives exist
(§Y11, D155). **What is left is step 3, the port itself** — the digits are
still `Number::toString`'s. The three questions that blocked the work were
answered the day it was surveyed: match JavaScript's lower exponent threshold
at −6, keep `String.fromFloat`'s contract separate from `inspect`'s, and write
the arithmetic over 32-bit limbs rather than waiting on D2 — of which the third
was spent the same day, because D2 went first and `mulShift` is a native
`UInt64`. §Y1–§Y9 are the survey as written and are left as written; the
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

- **§Y7, the port.** The powers-of-five table, `mulShift`, the shortest-digit
  loop. `place` and the wrappers do not move, and **no row of
  `corpus/accept/inspect-floats` may move** — that is what §Y10.2's third
  measurement is for. `f64_bits` was the other half of this line and is built
  (§Y11); the 24-bit limbs §Y5 measured are not needed, because D2 landed first
  and `mulShift` has a native `UInt64` to multiply in.
- **The table's link cost** (§Y10.2). Ryu's powers of five are a few hundred
  128-bit entries and every program that prints a float will link them, on top
  of the quarter this step already added. Measure it when the table exists;
  do not design around it before then.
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
