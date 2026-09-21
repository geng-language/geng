# fdlibm in Geng: A9's port

Status: **survey written 2026-09-20, and its five questions answered the same
day as leaned** (§FD9, D391–D395). §FD1–§FD8 are the survey and are left as
written; what happens when the code lands goes below §FD9.

`arithmetic.md` A9 decided that `sin`, `pow` and the other
transcendentals are written once, in Geng, as a port of fdlibm, so that they
give the same bits on every backend. `m2-beam.md` §BM20.3 puts it fifth on the
BEAM's list, and it is the whole of `warts.md` X4: `float-transcendentals`
and `float32-single-precision` are the only accept cases the BEAM does not
run. This document is the survey that runs before the port. It measured
A9's premises, and one of them does not survive: **the cost is 12× the host on
JavaScript and 40× on the BEAM, not 2–5×** (§FD3).

Governing decisions: **A9** (the port, and no host substitute), **A8** (`Float32`
is a rounding after every operation, so its `pow` is a narrowing of `Float`'s),
**A1** (a `Float` can be non-finite, which on the BEAM is three atoms), **D29**
(fdlibm and Ryu in Geng), **C13** (the primitive table), **D155** (`Math.toBits`
and `Math.fromBits`, which A9 asked for), **D328**/**D340** (the precedent for a
host row beside a Geng body), **D347** (why the transcendentals left
`prim-coverage` for a case of their own).

**What the deliverable is.** Ten functions that give the same bits on every
backend: `Math`'s `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2` and the
`log` and `log10` under `logBase`, and `Float`'s `^`. When the port lands, the
kernel's `Math.js` and `Basics.js`'s `pow` are deleted, and the BEAM runs every
accept case.

`bench/fdlibm` holds every number here and every script that produced it. Its
`README.md` says how to rerun them.

---

## FD1 · What is true today

Nine names are kernel JavaScript in `core/src/Gren/Kernel/Math.js`, all nine
one-line aliases of the host (`var _Math_sin = Math.sin`), and `Basics.js` has
`pow` as `F2(Math.pow)`. `Math.geng` and `Basics.geng` reach them as
`Gren.Kernel.Math.sin` and `Gren.Kernel.Basics.pow`. `Float32`'s `^` is
`narrowToFloat32 (powFloat (widenFloat32 a) (widenFloat32 b))`, so it rides on
the same kernel call.

The BEAM backend refuses all ten by name. `Geng.Beam.Emit.globalCall` errors
on a `kernel` home, and a build that reaches one stops with

```
core:Math.logBase: the kernel module Math, which a BEAM program has none of
(`ffi.md` F7; A9 and `warts.md` X4 are the port)
```

which `bench/fdlibm/beam` ran into on its first build. `float-transcendentals`
asserts values at inputs every libm agrees on (`sin 0`, `atan2 1 1`), as its
docstring says, so a runtime's last bits cannot show up in it.

## FD2 · Every runtime against fdlibm, measured

`bench/fdlibm/runtimes.sh`. The same 20,027 doubles (27 edges, then seeded
draws from six families: `[-1, 1]`, `[-10, 10]`, `[-1e6, 1e6]`, `[0, 2]`,
magnitudes from `1e-300` to `1e300`, and random bit patterns), and 20,729
pairs for the two binary functions. Each value is given as a hex bit pattern.
The same inputs go to fdlibm 5.3 built from netlib's C, to JDK 21's
`StrictMath`, to V8's `Math` on node 22 and to OTP 27's `math`:

| function | inputs | C ≠ StrictMath | V8 ≠ fdlibm | max ulp | Erlang answers | Erlang ≠ fdlibm | max ulp | Erlang raises |
|---|---|---|---|---|---|---|---|---|
| `sin` | 20027 | 0 | 0 (0.00%) | 0 | 20024 | 548 (2.74%) | 1 | 0 |
| `cos` | 20027 | 0 | 0 (0.00%) | 0 | 20024 | 579 (2.89%) | 1 | 0 |
| `tan` | 20027 | 0 | 0 (0.00%) | 0 | 20024 | 618 (3.09%) | 1 | 0 |
| `atan` | 20027 | 0 | 0 (0.00%) | 0 | 20024 | 500 (2.50%) | 1 | 0 |
| `asin` | 20027 | 0 | 0 (0.00%) | 0 | 8828 | 328 (3.72%) | 1 | 11196 |
| `acos` | 20027 | 0 | 0 (0.00%) | 0 | 8828 | 396 (4.49%) | 1 | 11196 |
| `log` | 20027 | 0 | 0 (0.00%) | 0 | 10998 | 439 (3.99%) | 1 | 9026 |
| `log10` | 20027 | 0 | 0 (0.00%) | 0 | 10998 | 230 (2.09%) | 2 | 9026 |
| `pow` | 20729 | 0 | 668 (3.22%) | 1 | 17441 | 1507 (8.64%) | 1 | 3135 |
| `atan2` | 20729 | 0 | 779 (3.76%) | 1 | 20576 | 3270 (15.89%) | 1 | 0 |

A NaN counts as agreeing with a NaN whatever its sign, since the value is the
question and the sign bit is §FD3's. "Erlang answers" leaves out the three
non-finite inputs, which Erlang cannot bind (A1), and the inputs where `math`
raises.

Five things follow.

1. **`StrictMath` is the oracle.** It agrees with the C on all 202,000 answers,
   so a Geng port can be checked against Java without keeping a C build
   around. The C is still the source, as `d2s.c` was Ryu's.
2. **V8 already *is* fdlibm for eight of the ten**, bit for bit, on node 18 and
   on node 22. The two it is not are `pow` (3.22%) and `atan2`, and every one of
   `atan2`'s 779 differences has `x < 0`. The first rows are
   `atan2 1.0 -5e-324`: fdlibm answers `1.5707963267948968` and V8
   `1.5707963267948966`, one ulp nearer π/2. fdlibm is the less accurate of the
   two there. A9 asks for determinism, not accuracy, and the port will
   reproduce fdlibm's answer.
3. **glibc (under Erlang's `math`) is not fdlibm** on 2–16% of inputs, by one
   ulp, except `log10`, which is off by two in places. So A9's premise holds
   where it matters. V8 and the BEAM disagree today, for all ten functions.
4. **Erlang's `math` raises where Geng answers NaN.** `math:log(-1.0)`,
   `math:asin(2.0)` and `math:pow(-2.0, 0.5)` raise `badarith`, and so does any
   overflow. That is 11,196 of 20,027 inputs for `asin`. Substituting `math`
   on the BEAM would therefore crash where JavaScript answers `nan`, not just
   differ in the last bit. §BM20.3's refusal by name was the right call, and a
   port is the only route to these cases.
5. **The oracle's NaN has a sign.** fdlibm's `(x-x)/zero` is x86's default
   NaN, `0xFFF8000000000000`, and `StrictMath` and V8 both keep it. §FD3's BEAM
   row loses it, since `nan` is one atom. `inspect` prints `nan` either way, so
   no corpus case can see this, but `Math.toBits` can (D170).

## FD3 · A prototype, and what it costs

`e_log.c`, 70 lines of C, transcribed into `bench/fdlibm/src/Fdlibm.geng`.
fdlibm's words are read through `Math.toBits`, since that is all `core` has:

```gren
highWord x = UInt64.toIntWrap (Bitwise.shiftRightZfBy 32 (Math.toBits x))
lowWord x = UInt64.toIntWrap (Math.toBits x)
withHighWord hi x = Math.fromBits (Bitwise.or (Bitwise.shiftLeftBy 32 (UInt64.fromIntWrap hi)) (Bitwise.and (Math.toBits x) 0xFFFFFFFF))
```

**It is bit-identical to `StrictMath.log` on all 20,027 inputs**, on JavaScript
and on the BEAM, subnormals and the three special cases included. On the BEAM
9,025 NaNs differ in sign only, which is §FD2's item 5. The transcription
needed nothing `core` lacks: `Int` is fdlibm's 32-bit `int` with its
wrap-around, `shiftRightBy` is C's arithmetic shift on `int`, and the decimal
constants read back as fdlibm's hex.

What it costs. Each row is the best of seven runs of a million calls over
`i / 7 + 0.001`, on node 22 and OTP 27:

| | JavaScript | ratio | BEAM | ratio |
|---|---|---|---|---|
| the host's `log` | 4.9 ns | 1× | 12.7 ns | 1× |
| the Geng `log`, as compiled | 61.8 ns | **12.7×** | 511 ns | **40.4×** |
| the same, words by a word primitive | 28.0 ns | 5.8× | 314 ns | 24.8× |
| `e_log.c` by hand in the host language | 25.9 ns | 5.3× | 95.8 ns | 7.6× |
| the same, typed-array words | 23.9 ns | 4.9× | | |
| `Math.toBits` alone | 12.1 ns | | | |

The "word primitive" rows are the compiled program with `highWord`, `lowWord`
and `withHighWord` patched to what a primitive would compile to: a `DataView`
on JavaScript and binary syntax on the BEAM (`words.py`, `beam/words.py`).
The hand-written rows are the floor, the same algorithm with no compiler in
the way (`handjs.js`, `beam/hand_log.erl`). The table breaks down in three ways:

- **Half of JavaScript's cost is the `BigInt`.** `Math.toBits` answers a
  `UInt64` (D74), and `log` reads a word three times. Words by a primitive
  take it from 61.8 ns to 28.0 ns. That is within 8% of the hand-written
  floor, so **the compiled Geng adds almost nothing on JavaScript**. What is
  left is fdlibm itself, 5× a host whose `Math.log` is the same algorithm
  compiled from C++.
- **On the BEAM the word primitive saves 40%** (511 to 314 ns), and what is
  left is the emitted float arithmetic. The same algorithm by hand is 95.8 ns,
  so the emitted code costs 3.3× the hand-written code with the same word
  access. Every `Float` operation is a remote call into `core@Basics` and
  another into `geng_prim`, which guards with `is_float/1` and wraps the
  operation in a `try` (§BM19.6). `log`'s fast path is about thirty of them.
  §BM19.6 measured A1's representation at the accepted ~2× on arithmetic;
  code as float-dense as fdlibm pays more than that. The cost belongs to the
  BEAM backend, and fdlibm only shows it.
- **A9's "2–5×" was an estimate and it is wrong.** It is 12.7× and 40.4× as
  things stand, and 5.8× and 24.8× with a word primitive. `state-of-geng.md`
  guessed that JavaScript "may well pay more than the estimate", and that was
  right for the reason it gave.

## FD4 · Where the port can live: `Basics` imports nothing

`Basics.geng`'s only import is its own kernel, and every other module in
`core` imports `Basics`. Its `instance Num Float` defines `pow`, so **`Float`'s
`^` has to be written inside `Basics`**: over `Basics`'s own `@prim`
declarations, with no `Bitwise` and no `Math.toBits`, since both of those
modules import `Basics`. That is `e_pow.c` (212 lines of C) with `s_scalbn.c`
and the word accessors. There is precedent for `core` declaring one primitive
in two places (`widenFloat32` in `Basics` and `Float32.toFloat`), and the raw
shift primitives' precondition, a count in `[0, 32)`, holds for every shift
fdlibm writes, since all of them are literals.

The other nine have no such constraint. They can go in `Math`, or in a module
that `Math` imports. That module cannot import `Math` in turn, so it would
declare the word primitives itself, as `Basics` would.

## FD5 · How much there is

Non-comment lines of fdlibm 5.3's C, and how often each file reads a word
(`__HI`/`__LO`) and writes one:

| file | lines | reads | writes | for |
|---|---|---|---|---|
| `e_pow.c` | 212 | 19 | 10 | `pow` |
| `s_scalbn.c` | 41 | 5 | 2 | `pow` |
| `e_log.c` | 70 | 4 | 1 | `log`; **prototyped** (§FD3) |
| `e_log10.c` | 40 | 4 | 1 | `log10` |
| `s_atan.c` | 92 | 2 | 0 | `atan`, `atan2` |
| `e_atan2.c` | 71 | 5 | 0 | `atan2` |
| `e_asin.c` | 65 | 3 | 1 | `asin` |
| `e_acos.c` | 66 | 3 | 1 | `acos` |
| `s_sin.c`, `s_cos.c`, `s_tan.c` | 70 | 3 | 0 | the three entry points |
| `k_sin.c`, `k_cos.c`, `k_tan.c` | 158 | 10 | 6 | their kernels on `[-π/4, π/4]` |
| `e_rem_pio2.c` | 133 | 4 | 2 | reducing an argument by π/2 |
| `k_rem_pio2.c` | 159 | 0 | 0 | the same for `|x| ≥ 2^20·π/2` |
| **total** | **1,177** | | | |

Most of it is straight-line arithmetic on `double` and `int`, like `e_log.c`.
**`k_rem_pio2.c` is different in kind.** It is Payne–Hanek reduction, with
four local arrays of 20, loops that write into them, a 66-entry table of
24-bit chunks of 2/π that `e_rem_pio2.c` hands it, and a `goto recompute`. In Geng it becomes `Array` updates and
recursion. Only arguments past about 1.6 million reach it, but §FD2's
inputs include plenty of those, and A9 covers the whole domain. It is the
piece to write last and test hardest.

## FD6 · What the port changes that is already pinned

Nothing the corpus or a ported suite pins moves on JavaScript, as far as a
reading can tell. `core`'s `Test.Math` checks `sin`, `cos` and `logBase` at
values every libm agrees on, and the rest within `0.01`.
`float-transcendentals` is at agreed inputs by design (§FD1), and
`pow-negative-exponent` is `Int`'s `^`. On JavaScript only `pow` and `atan2`
answers can change at all (§FD2), and none of the pinned inputs is among the
ones that differ. The gates will confirm this rather than this paragraph.

What does move:

- **The BEAM runs `float-transcendentals` and `float32-single-precision`.**
  `beam.py`'s link half stops skipping them, `warts.md` X4 closes, and the BEAM
  has no accept case left that it refuses.
- **`Math.js` is deleted, and so is `Basics.js`'s `pow`.** With them goes
  the reason `open-items.md` gives for the kernel splicer outliving M2
  ("the kernel splicer waits on A9"). `Debug.js` remains, and it is
  `warts.md` X21's.
- **A program calling `sin` on JavaScript gets slower** by §FD3's factor. That
  is A9's accepted cost, at the measured size and not the estimated one.

## FD7 · Questions that block the work, each with a leaning

**Q1 · Three word primitives?** `f64_high_word : Float -> Int`,
`f64_low_word : Float -> Int` and `f64_from_words : Int -> Int -> Float`, as
codes 180–182. fdlibm reads and writes words on nearly every call, and §FD3
measured what that costs: going through `UInt64` is twice the time on
JavaScript and 1.6× on the BEAM. Each backend's row is a few lines: a
`DataView` or typed-array pair on JavaScript, as `f64_bits` already is (D155's
§Y11.2), binary syntax on the BEAM, a union in C. Each non-finite atom needs a
clause on the BEAM, as `f64_bits` has. The cost is C13's table, three rows of
`prim-coverage`, and `wire.py`'s count. `fdlibm.h`'s own `__HI` and
`__LO` are exactly this shape. **Leaning: yes.** Without them the port
is twice as slow on JavaScript for a representation reason alone.

**Q2 · A host row on JavaScript for the eight V8 agrees on?** This is the D340
pattern: `Math.sin` an `@externPure` whose JavaScript row is the host's and
whose Geng body is fdlibm, with a corpus case holding the host to the body.
It would make those eight free on JavaScript, where §FD3 says they cost 12×
(6× with Q1). **Leaning: no.** D340's host row rests on ECMA-262, which *specifies*
`toExponential`'s digits, leaving the tie case open, and the case pins those
ties. ECMA-262 calls `Math.sin` "implementation-approximated" and specifies
nothing about it. V8 matching fdlibm is a measurement of one engine, made here
over 20,000 inputs, and no contract backs it. A JavaScript program runs on
engines this repository has not measured. A corpus case would sample the
agreement, not guarantee it, and a disagreement would be a wrong bit in a
user's program, not a failure the harness sees. This is also the fast-`Math`
beside a strict one that A9 rejected by name. The cost of saying no is real,
and it is the reason this is a question and not a step. It should be decided
with §FD3's numbers in view, not A9's estimate.

**Q3 · Only the ten?** fdlibm has `exp`, `sinh`, `hypot`, `cbrt`, `expm1` and
more, and `Math` exposes none of them today. **Leaning: the ten.** Adding a
function is an API change with its own case. Once the kernels and the
reductions exist, each is a small port on top.

**Q4 · Where the nine go.** In `Math.geng`, which is 550 lines, or in a module
`Math` imports. **Leaning: an unexposed `Math.Fdlibm`**, as `String.Ryu` is to
`String`, with fdlibm's names (`__ieee754_rem_pio2` → `remPio2`,
`__kernel_sin` → `kernelSin`), so the two can be read side by side as §Y7's
Ryu can. It declares its own word primitives (§FD4). `pow` and `scalbn` go
in `Basics`, whatever this answer is.

**Q5 · What pins it.** The 20,000-input sweep is too big to be an
`expected.txt`. **Leaning:** a corpus case, `accept/float-fdlibm`, with a few
hundred inputs per function, chosen by `gcov` over the C so that every branch
of every file is taken at least once, including `k_rem_pio2.c`'s. Each input
is given by its bits and each expected value is printed from `StrictMath` by a
generator kept in `bench/fdlibm`, as `float-shortest-digits`' ties are. The
full sweep stays a bench script that is run when the port changes, not a gate.
`float-transcendentals` keeps its rows and gets a new docstring.

## FD8 · The order, if Q1 and Q4 are answered as leaned

1. **The word primitives**, in C13, both backends and `prim-coverage`, with the
   round trip `f64_from_words (f64_high_word x) (f64_low_word x) == x` as the
   first test, NaN payloads included on JavaScript.
2. **`Math.Fdlibm`'s `log` and `log10`**, from §FD3's prototype, with `Math`
   calling them and `Math.js` losing two lines. That is the pipeline end to end
   on the simplest file, and `logBase` stops being a kernel call.
3. **`atan`, `atan2`, `asin`, `acos`**, which need nothing new.
4. **`sin`, `cos`, `tan`**: the three kernels, `e_rem_pio2.c`, and
   `k_rem_pio2.c` last. `Math.js` is deleted.
5. **`pow` in `Basics`**, with `scalbn`. `Basics.js`'s `pow` is deleted.
6. **Q5's case**, whose inputs cover every branch, and `beam.py`'s link half
   holding the two cases it skips today. Then the costs of §FD3 again, for all
   ten functions and not just `log`, written below this line.

Steps 2–5 each end with `bench/fdlibm/runtimes.sh`'s sweep against the port,
and each is a checkpoint.

---

## FD9 · What was decided

§FD7's five questions were answered in review on 2026-09-20, all five as they
leaned:

| | question | answer |
|---|---|---|
| **D391** | Q1, three word primitives | **yes**: `f64_high_word`, `f64_low_word` and `f64_from_words`, appended to C13 as codes 179–181, which are the next three: the 179 already there are 0–178, so §FD7's "180–182" was off by one |
| **D392** | Q2, a host row on JavaScript for the eight V8 agrees on | **no**. A9's cost is accepted at §FD3's measured size, not the estimate: every backend runs the Geng port |
| **D393** | Q3, which functions | **the ten** `Math` and `Float`'s `^` use today, and no new API |
| **D394** | Q4, where they live | an unexposed **`Math.Fdlibm`** with fdlibm's names, and `pow` with `scalbn` inside **`Basics`** (§FD4) |
| **D395** | Q5, what pins it | **`accept/float-fdlibm`**, with inputs chosen by `gcov` to take every branch of the C and expected values printed from `StrictMath`; the 20,000-input sweep stays in `bench/fdlibm` |

§FD8's order stands.

## FD10 · The words and the logarithms — **DONE, 2026-09-20 (D391)**

§FD8's first two steps, taken together, because a primitive `core` declares
must be reached by `accept/prim-coverage` and the only thing that declares
these three is the port.

**The primitives.** `F64HighWord`, `F64LowWord` and `F64FromWords` are appended
to `Core.Prim.ConvPrim` as codes 179–181, and `f64_from_words` is the one
conversion `primArity` answers 2 for. On JavaScript they are three more helpers
over `bitsHelpers`' shared buffer, read through an `Int32Array`. Which half is
the high word is asked of the machine's byte order once, when the helpers load
(`new Uint8Array(new Uint16Array([1]).buffer)[0]`), not assumed. On the BEAM
they are binary syntax for a float, with `f64_bits` and `f64_from_bits` for
the three sentinels, and five rows in `geng_prim_rules`. `Geng.Core.Prim` and
`Geng.Beam.Prim` list them, and `wire.py`'s one-past-the-end code is 182.
`harness/beam-prim-diff` runs the JavaScript helpers and `geng_prim` over the
same 97 rows: every `F64` edge value taken apart and put back, and seven word
pairs spelling the sentinels, a NaN with a payload, the smallest subnormal and
negative zero. That is 145 primitives and 38,349 rows, with none disagreeing.
`beam.py`'s table check pins 167 names to their codes, where it pinned 164.

**The port.** `core/src/Math/Fdlibm.geng` is `e_log.c` and `e_log10.c` with
fdlibm's names, and it declares the three words itself, since `Math` imports
it. `Math.logBase` calls it, and `Math.js` has lost `log` and `log10`: seven
names are left there. In `e_log10.c`, `((unsigned)k & 0x80000000) >> 31` is
`Bitwise.shiftRightZfBy 31 k`.

**What it measured.** `bench/fdlibm` lifts `core`'s own `log` and `log10` out of
a compiled program, `build.sh` on JavaScript and `beam/build.sh` on the BEAM:

| | JavaScript, node 22 | BEAM, OTP 27 |
|---|---|---|
| `core`'s `log` against `StrictMath`, 20,027 inputs | 0 differ | 0 differ but 9,025 NaNs' sign (§FD2 item 5) |
| `core`'s `log10`, the same | 0 differ | the same |
| `core`'s `log` | 26.4–27.5 ns, **5.3×** the host | 326 ns, **26.8×** |
| §FD3's prediction for words by a primitive | 5.8× | 24.8× |
| the hand-written floor | 5.1× | 7.8× |

JavaScript landed where §FD3 said it would, at the floor. The BEAM is 8% over
the prediction, and what is left there is still §FD3's finding: the emitted
float arithmetic.

**What moved.** `accept/prim-coverage` has a row, "Float words, through
fdlibm's logarithms", whose four answers are `StrictMath`'s, including
`logBase 10` of the smallest subnormal, which takes the scaling branch.
`core-golden` moved in four places, all explained. `float-transcendentals`' link
report is missing 8 kernel names, not 10, since `kernel:Math.log` and
`kernel:Math.log10` are gone, and it links 39 more bindings. `prim-coverage`'s
Core and link count moved by its new row. The `deps.sha256` lines moved for
`core.Math`, which imports the new module, and for `core.Math.Fdlibm`, which is
new. `cabal test -f dev` is 399 examples, 0 failures, one of them the new
`PrimSpec` row pinning codes 179–181.

Eleven gates pass in 2,313 s (`fmt-fuzz` not run, since no syntax changed).
`run` is 1,496 case-runs: 1,304 pass, 35 diverge, 157 skip.

## FD11 · `atan`, `atan2`, `asin` and `acos` — **DONE, 2026-09-21**

§FD8's third step. `s_atan.c`, `e_atan2.c`, `e_asin.c` and `e_acos.c` are in
`Math.Fdlibm`, `Math`'s four call them, and `Math.js` is down to `cos`, `sin`
and `tan`. Nothing new was needed from `core`. Three things the C does that
Geng says differently:

- **`fabs` is fdlibm's own `s_fabs.c`**, which clears the high word's sign bit,
  not `f64_abs`. `core` declares that primitive nowhere a program can reach,
  and `prim-coverage`'s `case.json` lists it so; declaring it here would have
  made it reachable and moved that list for no gain.
- **`0x80000000` is written `-2147483648`**, since an `Int` literal cannot be
  2^31, and `(lx|-lx)>>31` on an `unsigned` is `shiftRightZfBy 31`.
- **`if(huge+x>one) return x;`**, which fdlibm writes to raise the inexact
  flag, is `x`. Geng has no floating-point flags, and the comparison is true
  for every value that reaches it.

**A local function would have passed dictionaries.** The first draft wrote
`atan2`'s `(lx|-lx)>>31` as a `let`-bound `nonZero low`. It generalized to
`Num a, Bits a => a -> a`, and `core-golden` showed it: `float-transcendentals`'
unspecialized link gained `Num Int`'s whole instance as a recursive group, and
16 record fields. As a top-level `Int -> Int` it links nothing extra, and
`atan2` on JavaScript went from 84.6 ns to 76.0 ns. The specializer removes
such a witness in the shipped build. `core`'s own code should not rely on
that, since the unspecialized targets run it as written.

**What it measured.** Every function `core` has ported, over §FD2's inputs
(`bench/fdlibm/build.sh`, `beam/build.sh`):

| | against `StrictMath` | JavaScript, node 22 | BEAM, OTP 27 |
|---|---|---|---|
| `atan` | 0 of 20,027 differ, both | 3.2× | 21.0× |
| `asin` | 0 differ; on the BEAM 11,198 NaNs by sign | 1.2× | 18.0× |
| `acos` | the same as `asin` | 1.0× | 16.7× |
| `atan2` | 0 of 20,729 differ, both | 5.4× | 36.9× |
| `log10` | 0 differ; on the BEAM 9,025 NaNs by sign | 3.2× | 30.6× |
| `log` | the same as `log10` | 5.6× | 25.8× |

`atan2` is the first ported function whose answers changed on JavaScript.
V8's differed from fdlibm on 779 of these inputs (§FD2), all with `x < 0`,
and the port answers fdlibm's. Nothing in the corpus or the ported suites is
at those inputs. `asin` and `acos` cost about what the host's do on
JavaScript: their fast paths are one rational function and a square root,
with one word read.

`core-golden`: `float-transcendentals` links four kernel names, not eight,
and 42 more bindings (41 in the passed program). It has three more record fields
(two in the passed program, where the only new record is `pq`'s `{ p, q }`).
The link report counts fields and does not name them.

Eleven gates pass in 2,356 s, and `run`'s counts did not move: 1,304 pass,
35 diverge, 157 skip.

## FD12 · `sin`, `cos` and `tan`, and `Math.js` is deleted — **DONE, 2026-09-21**

§FD8's fourth step: `s_sin.c`, `s_cos.c`, `s_tan.c`, their three kernels,
`e_rem_pio2.c` and `k_rem_pio2.c`, with `s_scalbn.c` and `s_copysign.c` under
them. `Math` calls no kernel, so **`core/src/Gren/Kernel/Math.js` is
deleted** and `Math.geng` has no kernel import. `float-transcendentals`' link
has one kernel module left, `Basics`, and one kernel name, `Basics.pow`.

**`k_rem_pio2.c` without mutation.** The C keeps five arrays of 20 and a
`goto recompute`. Two of the arrays were never really mutable. Every write
sets `f[i]` to `ipio2[jv-jx+i]`, and the first `q[i]` is the same sum each time
it is computed, so both are functions of `i`. The `goto` is a call, since
everything after `recompute:` depends only on `jz`. `iq`, the rebuilt `q` and
`fq` are `Array`s built in the order the C writes them. Only `prec == 2` is
ported, the one precision `e_rem_pio2.c` asks for. The two tables, 2/π in 66
chunks and 32 high words of `k·π/2`, are `Array Int`s. `Array` imports nothing
that reaches `Math`, so `Math.Fdlibm` can import it. `floor` and C's `(int)` are
`f64_floor` and `f64_to_i32_trunc` declared again here, without `Math`'s
saturation, since every value truncated is finite and under 2^24.

**What reaches the reduction.** §FD2's sweep has 3,474 inputs past
`2^20·π/2`, and `gcov` says it never reached `k_rem_pio2`'s recomputation or
the medium reduction's third iteration. `bench/fdlibm/reduction.py` adds
269,694 inputs aimed there: the doubles nearest `k·π/2` and three ulps either
side for about 5,000 values of `k` up to 2^19, 100,000 random arguments past 2^20,
and `6381956970095103 × 2^797`, the hardest known case for a reduction, each
with both signs. Over them `gcov` counts the third iteration taken 306 times,
the recomputation 122,502 times, both `q0` masks, the chunk split at `2^24`, and
`e_rem_pio2.c`'s exactly-at-π/2 case.

**What it measured.** Both sets, `build.sh` and `beam/build.sh`:

| | against `StrictMath` | JavaScript, node 22 | BEAM, OTP 27 |
|---|---|---|---|
| `sin` | 0 of 20,027 and 0 of 269,694 differ, both backends, bar 2 NaNs' sign on the BEAM | 5.2× | 29.8× |
| `cos` | the same | 5.1× | 28.9× |
| `tan` | the same | 5.4× | 31.1× |

V8 already agreed with fdlibm on all three (§FD2), so no answer on JavaScript
changed.

`core-golden`: `float-transcendentals` links 78 more bindings, 79 in the
passed program. It has 17 more record fields, which are exactly the distinct
field names of the new records: `n`, `y0`, `y1`, `r`, `w`, `iq`, `z`, `n1`,
`iq1`, `ih`, `carry`, `jz`, `q0`, `j`, `fw`, `x` and `y`. It links one kernel
module, not two.

Eleven gates pass in 2,416 s, and `run`'s counts did not move.

## FD13 · `pow`, in `Basics`, and no program links a kernel module — **DONE, 2026-09-21**

§FD8's fifth step. `e_pow.c` with `s_scalbn.c` and `s_copysign.c` is
`Basics.powFloat`, which is `instance Num Float`'s `pow` and so `Float`'s `^`,
and `Float32`'s through it. **`core/src/Gren/Kernel/Basics.js` is deleted**, and
`Basics` imports nothing at all.

**Written in calls, because `Basics` has no operators.** §FD4 said `pow` had to
be written inside `Basics`, over its own primitives. What it did not say is
that `+`, `==` and the rest are `infix` declarations at the top of `Basics`,
naming `add`, `eq` and the other methods, and are not in scope inside the
module that declares them. `powIntegral` already says `eq exponent 0` for that
reason. So `pow` was transcribed with operators, the way `Math.Fdlibm` reads,
and rewritten into calls by a script that knows only the `infix` table's
precedences and associativities: `s * huge * huge` is
`mul (mul s powHuge) powHuge`. The methods resolve at `Float` and `Int`, and
the emitted Erlang calls the instances directly with no dictionary. `&&` and
`||` become `and` and `or`, which do not short-circuit, and every operand
here is pure and cheap. The section declares its own copies of the word
primitives, `f64_sqrt` and the seven `i32` bit operations. The raw shifts take
the value first, and a count-first wrapper keeps the code in `Bitwise`'s order.
`scalbn` and `copysign` are `Math.Fdlibm`'s again, prefixed `pow`, because
neither module can import the other.

**What reaches it.** The sweep's 20,729 pairs reach no overflow near `2^1024`,
no underflow near `2^-1075`, no `|y| > 2^31` against an `x` near one, and no
signaling-NaN pattern. `bench/fdlibm/powedges.py` adds 596,330 pairs aimed at
those. With both, `gcov` says every arm of `e_pow.c` is taken but one, and that
one is `if(ix>=0x3ff00000)` failing after `ix<=0x3fefffff` has already
returned, which no input can reach.

| | against `StrictMath` | JavaScript, node 22 | BEAM, OTP 27 |
|---|---|---|---|
| `pow` | 0 of 20,729 and 0 of 596,330 differ, both backends, bar NaNs' sign on the BEAM | 4.2× | 78.5× |

`pow` is the second port whose answers changed on JavaScript. V8's differed
from fdlibm on 668 of the sweep's pairs (§FD2), and the port answers fdlibm's.
On the BEAM it is the dearest of the ten, because it is the longest: about
three times `log`'s float operations, each a remote call with a `try`
(§FD3).

**A benchmark that measured itself.** The first BEAM run with `pow` in it
showed `log10`, `sin`, `cos` and `tan` twice as slow as at §FD12. The same
functions built from §FD12's `core` and timed alone were not: 546 ns and
534 ns for `log10`. `bench.escript` had begun holding the 596,330 pairs and the
reduction's 269,694 inputs alive in the process that did the timing, so every
collection copied close to a million floats, and the functions that allocate
most paid most. Each timing now runs in a process holding only its inputs.
§FD12's figures were taken before the pairs existed, and they reproduce.

**Every program that links `Num Float`'s dictionary links `pow`.** This was
one kernel name. Now it is the port: `core-golden` moved in 18 cases, each by
46 to 56 more bindings and 9 or 10 more record fields. For 16 of them the move
is in the program **before the passes**, and the program as emitted is
unchanged, since the specializer resolves `pow` away where nothing calls it.
The two that call `^`, `float-transcendentals` and `float32-single-precision`,
link it in both. So the cost falls on the program that runs no passes
(`geng-hs-nopasses`), not on a shipped build. **No corpus
program links a kernel module now.** `Debug.js` is the splicer's last file.

**The gates.** Eleven pass in 2,465 s. `run` is 1,306 pass, 35 diverge,
155 skip: **the BEAM passes `float-transcendentals` and
`float32-single-precision`**, the two cases it had refused by name, so two
skips became passes. `beam.py`'s link half holds 131 of 131 accept cases to
the compiler's own link, with none skipped. That closes §BM20.3's item 5 and
`warts.md` X4. What is left of §FD8 is its sixth step, the case D395 asked for.

## FD14 · `accept/float-fdlibm` — **DONE, 2026-09-21 (D395)**

§FD8's sixth and last step: the case D395 asked for, 449 rows over the ten
functions, each input given by its bits and each answer printed as the decimal
of its bits, or `nan`. A NaN's sign is no part of A9 and the BEAM cannot carry
one (§FD2 item 5). `Math` exposes `logBase` and not `log`, so `log`'s rows are
`logBase 2`, expected as `StrictMath.log(x) / StrictMath.log(2)`. The division
is correctly rounded, so Java computes what Geng does. `bench/fdlibm/gen-case.py`
writes the source and `expected.txt` from `StrictMath`.

**How the inputs were chosen.** D395 said `gcov`. Running `gcov` once per input
over 900,000 inputs is not practical, so `bench/fdlibm/branches.sh` builds
fdlibm a second time with `-fsanitize-coverage=trace-pc`, and
`branches-trace.c` records each input's *edges*: the pair (previous block,
block), which tells an `if` without an `else` taken from one not taken, where
the blocks alone cannot. `choose.py` groups the inputs by the set of edges
they take and picks greedily until every edge any input takes is covered. It
then runs `gcov -b` twice, over every input and over the chosen few, and
requires the same arms taken. The candidate pools are §FD2's sweep, §FD12's
reduction inputs, §FD13's `pow` edges and a list of thresholds:

| function | candidates | distinct edge sets | chosen | `gcov` arms taken, all inputs and chosen |
|---|---|---|---|---|
| `sin` | 289,867 | 681 | 18 | 130 |
| `cos` | 289,867 | 682 | 18 | 129 |
| `tan` | 289,867 | 367 | 17 | 128 |
| `atan` | 20,173 | 15 | 9 | 24 |
| `asin` | 20,173 | 8 | 6 | 13 |
| `acos` | 20,173 | 7 | 7 | 12 |
| `log` | 20,173 | 12 | 10 | 21 |
| `log10` | 20,173 | 12 | 10 | 23 |
| `pow` | 617,959 | 259 | 36 | 118 |
| `atan2` | 21,629 | 62 | 28 | 64 |

Every edge any input reaches takes 161 inputs, not the few hundred per
function D395 guessed. The case adds 25 seeded draws per function from the
sweep for spread. For `atan2` and `^` it also adds 20 inputs where V8's `Math`
differs from fdlibm, because the edge-chosen inputs alone would catch a
JavaScript backend substituting its host on only 3 rows. With them, a
substituted V8 fails 42 rows (21 each). Erlang's `math` substituted would
answer 47 rows differently in the last bit and raise on 66.

What `gcov` says no input takes, across all ten, is fdlibm's inexact-flag
tests (`if(huge+x>one)`, always true), the arms `k_rem_pio2.c`'s `prec` 0 and
3 own (`e_rem_pio2.c` asks only for 2), `s_floor.c` (the port uses
`f64_floor`), `scalbn`'s arms that `pow` and the reduction never hand it, and
one arm of `e_pow.c` that cannot be reached (§FD13).

**The case passes on all seven Geng targets**, the BEAM included, and
`stock-gren` skips it for `sized-numeric-types`. `float-transcendentals`'
docstring now calls it the smoke test and points here, and `prim-coverage`'s
no longer says a program links `Basics.pow` as a kernel name.

**§FD8 is finished.** A9 is built. The ten functions are fdlibm in Geng, held
to `StrictMath` by a corpus case on every target, and `bench/fdlibm` holds
the sweeps that go further than the case can.

Eleven gates pass in 2,471 s. `run` is 1,504 case-runs: 1,313 pass, 35
diverge, 156 skip. That is the new case's seven passes and `stock-gren`'s one
skip, and nothing else moved. `beam.py`'s link half holds 132 of 132.
