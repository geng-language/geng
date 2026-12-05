# Representation policy per backend

Status: **decided.** This is the O6 deliverable from `docs/open-items.md`.
It is the input to the M1a Core → C spike, which is what will actually test it.

Governing decisions: **D3/D4** (C backend via `Low`), **D5** (Boehm), **D7**
(embedding as a `.so` with a handle table), **D9** (monomorphization
terminates), **D10/D11** (typeclasses, witnesses in Core), **D16** (`inspect`
pinned per version).

---

## R1 · The specialization rule — **DECIDED**

> **Every backend monomorphizes whole-program by default. Witness passing
> exists in Core and in every backend as the semantics, and is on no default
> path.**

`DESIGN.md` §3.3 proposed "full monomorphization for native, selective
specialization with witness fallback for JS." **That is amended.** The reason is
that specialization is not a semantic choice: D9 guarantees it terminates, so
every program compiles either way and behaves identically. It is a code-size
knob, and a code-size knob can be revisited in any later version with zero
breakage.

Spending M0 on a specialization heuristic and a code-size budget therefore buys
nothing that measurements at M1b will not buy better, and it means M1a's real
question — *is Core sufficient to rebuild the JS backend?* — is answered through
one mechanism rather than two.

Witness passing is not optional to *implement*. Witnesses are what the
elaborator inserts (D10) and what specialization is defined as optimizing away,
so Core carries them and every backend must be able to emit them. Nothing is
expected to reach that path at M1b.

*Written, 2026-09-07 — `m1b-classes.md` §G26 and D125.* The elaborator inserts
them and the JS backend emits them, and the second cost two lines: a witness is
a **record of the class's methods**, so `EWitLam` is a function, `EWitApp` is a
call and taking a method out of one is `EAccess`. The order was witnesses first
and the specializer second, because this half is the one R1 calls mandatory,
because it is what `core` needs before it can declare `Ord`, and because a
code-size knob is safe to turn late. **Until the specializer lands, the default
path does reach this one** — which is a fact about the schedule and not about
the design, and the sentence above becomes true again when it does.

*Written, 2026-09-08 — `m1b-classes.md` §G27, D126, D127.* The specializer
landed and the sentence is true again: with `GENG_CORE_PASSES=specialize`, no
reachable binding in any corpus program carries a witness, and
`GENG_SPECIALIZE_STRICT=1` is the flag that says so rather than a claim.

**R1's extent turned out to be narrower than R1 says, for a reason R1 allows.**
"Every backend monomorphizes whole-program" is about backends whose IR has type
abstraction; ours does not — `ETyLam` and `ETyApp` are in C2 and in the wire
format and **no frontend builds one**. So the pass monomorphizes the definitions
a *witness* rides on (D126), which is the position of the knob R1 itself calls a
code-size knob rather than a semantic choice. The other position is not
foreclosed; its precondition is a producer for those two nodes.

**The JS bundle-size number, first reading.** On every corpus case where the
pass does anything the emitted program got **smaller** — −194 bytes on
`accept/derive-parameterized`, −2 on `accept/constrained-function` — because the
instance tables and generic bindings the copies replace cost more than two or
three small copies do, and a program with no classes is emitted byte-for-byte
unchanged. This is a first reading and not the answer: `core` has no constrained
signatures yet beyond `Eq`'s instances, so verb 7's 246 is where the question is
actually asked. The risk stays accepted rather than closed.

*Set for native 2026-09-27 by D492 (`m3-native.md` §NA3, §NA17): whole-program
monomorphization keyed by each type argument's **shape** — its size and register
class, pointers apart, row variables by layout — rather than by type. The
front end is 1.06× its code that way, against 2.67× copied per type.* *Built
2026-09-27 as `Core.Pass.Mono` (`m3-native.md` §NA19, D498): a copy's variables
are shape types, `Basics.$I4` and the rest, and the backend lays a concrete type
and its shape out alike.*

## R2 · Value representation per backend — **DECIDED**

| | JS | BEAM | native |
|---|---|---|---|
| record | JS object, named properties | **Erlang map** | monomorphized struct, fields alphabetical |
| custom type | tagged object (`$`) | tagged tuple, `{just, X}` | tagged union, layout computed |
| uniform boxed representation | free — values self-describe | free — terms are tagged | **none; monomorphization is mandatory** |
| `.so` exports (D7) | — | — | monomorphic entry points only |

**Records are Erlang maps on the BEAM.** Gren records are *structural*, and an
Erlang map is a structural record — update, field access and row polymorphism
need no computed layout, and `Eq`, `Ord` and `inspect` follow the map directly.
Decisively, maps are what OTP libraries and Elixir structs speak, and OTP
interop is the whole reason SEED.md wants the BEAM: a record crossing the FFI
crosses with no marshalling.

Cost, accepted: a map is larger in memory than a tuple (keys stored per value)
and field access is slower than `element/2` at a constant index. The BEAM is not
where anyone goes for that kind of speed.

Rejected: tagged tuples with an alphabetical computed layout (faster and more
compact, but every FFI record needs hand-marshalling to whatever the Erlang side
expects, and `inspect` needs the type threaded to it); a hybrid using tuples
where the layout is known and maps elsewhere (two representations for one type,
which every primitive, FFI signature and derived instance would then have to
handle — `prototype.md` §3.3's ambiguity reintroduced on purpose).

Custom-type constructors are tagged tuples on the BEAM regardless. That is
idiomatic Erlang and only records were ever in question.

### R2.1 · Scalars, and `Int64` on JS — **DECIDED (D74)**, amended (D329)

| | JS | BEAM | native |
|---|---|---|---|
| `Int` | `number`, kept an int32 via `\|0` / `Math.imul` (D30) | masked integer | `int32_t` |
| `UInt32` | `number`, kept unsigned via `>>> 0` | masked integer | `uint32_t` |
| **`Int64`, `UInt64`** | **`BigInt`**, wrapped with `BigInt.asIntN(64, …)` / `asUintN(64, …)` | masked integer | `int64_t`, `uint64_t` |
| `BigInt` (geng-lang Dgmk30) | `BigInt`, never wrapped | integer | a pointer to a RAW object: a sign and 32-bit limbs, least significant first, made once and never written |
| `Float` | `number` | A1's tagged union | `double` |
| `Float32` | `number`, always the image of `Math.fround` (A8) | A1, rounded through `<<X:32/float>>` | `float` |
| `Char` | `number` (C8) | integer | `int32_t` |

D30 measured `Int` and left `Int64` unmeasured, while `ffi.md` F2 said only
"`BigInt` / `number` per width". Every `Time.Posix` is an `Int64`, so it is
the most common wide value on the heritage platform and the question could
not stay open. Three candidates, measured in `bench/js_int64.js` (node 22,
20M iterations, best of 5):

| workload | float64 (today; wrong past 2^53) | `BigInt` | lo/hi pair of int32 |
|---|---|---|---|
| timestamp mix: add a duration, compare, subtract | 3.1 ns/iter | 6.9 — **2.2×** | 7.4 — 2.4× |
| bare additive loop | 0.6 | 20.2 — 33× | 3.1 — 5× |
| 64-bit LCG | 1.2 (returns `Infinity`) | 26.1 — 22× | 7.0 — 6× |

**`BigInt`.** The timestamp-shaped workload — which is what `Int64` is *for* on
JS — pays about 2× either way, and the pair is no better there. Where the pair
wins, on arithmetic-dominated 64-bit loops, it wins by being a Geng-private
representation: an object every FFI call has to marshal, that no JS API
produces or consumes, and that R2 refuses everywhere else. `BigInt` is the
engine's own exact 64-bit integer; `asIntN` gives D2's wrapping with engine
guarantees; `BigInt64Array`, `DataView.getBigInt64` and WebCrypto speak it
directly, so F2's identity marshalling holds.

Cost, accepted: **20–30× on arithmetic-dominated `Int64` loops on JS.** Two
things bound it. First, the code that wants dense 64-bit arithmetic —
hashing, LCGs, protobuf varints — is exactly the code D2 gave `Int` and
`UInt32` for, at a *third faster* than today (D30); `Int64` is for values
whose bound is set by the outside world (`int64-migration.md` §M1). Second,
this is a per-backend representation choice that D9 makes unobservable from
Geng code, so the JS backend may switch a hot path to a pair in a later
version with zero breakage. What is pinned is the FFI boundary: an `Int64`
crossing to JS is a `BigInt` (F2), and a `number` safe integer coming *back*
is accepted and converted, because `Date.now()` returns one (F3).

Rejected: float64 (D30 already showed it returning wrong answers, and above
2^53 an `Int64` is wrong by construction); the lo/hi pair (above); `number`
below 2^53 with `BigInt` above (two representations for one type, and
whichever one a value has becomes observable at every FFI crossing).

**Amended 2026-09-17 by D329: the decision stands and the argument above does
not.** Asked whether the internal representation could be a pair with `BigInt`
only at the boundary — which is the escape hatch two paragraphs up, not a
reopening — the two claims the pair was rejected on were measured, and neither
survived. `bench/int64-escape.js`, 1,000,000 iterations, best of seven, node
22.19.0.

*First, a gap in the measurement rather than a claim R2.1 made.*
`js_int64.js`'s loops keep the 64-bit value in a local that never escapes, so
V8's escape analysis may delete the pair's allocation and the numbers R2.1 chose
from would flatter it — and a Geng `Int64` escapes constantly, into record
fields, into an `Array Int64`, through any call the specializer did not inline.
Made to exist:

| the value | `BigInt` | lo/hi pair | |
|---|---|---|---|
| accumulated into an `Array` and folded back, a million live | 53.6 ns | **15.1** | 3.5× |
| in a record field rebuilt each step | 11.7 | **8.3** | 1.4× |
| compared, over values built before the clock starts | 6.0 | **2.2** | 2.8× |

The pair wins where it was thought to lose. (A first cut of that table said the
opposite, with `BigInt(i)` conversions inside the timed loops; the file says so,
because the answer turned on it.)

*Second: "an object every FFI call has to marshal".* Both halves are smaller
than the sentence. **The shipped libraries declare twelve 64-bit crossings**,
counted over all 1,306 `.geng` files in the tree — `FileSystem`'s stat, lstat
and fstat, utimes, lutimes and futimes, truncate and ftruncate, read- and
write-from-offset, and `core`'s `Time.nowWith` and `Time.everyWith` — and every
one is a syscall or a timer. (Thirteen more are in `corpus/`, which is a cost
rather than a comfort: `accept/ffi-roundtrip`, `ffi-normalization`,
`ffi-constructed` and `ffi-task-shapes` are the cases that pin F2 and F3, and
every one of their recordings would move.) And the marshalling costs:

| | ns |
|---|---|
| pair → `BigInt`, outbound | 4.2 |
| `BigInt` → pair, inbound | 34.2 |
| host `number` → `BigInt`, **which is what happens today** | 17.2 |
| host `number` → pair | **9.7** |

The last two rows are the ones that matter, because F3 says the inbound value
*is* a `number` — "that is what `Date.now()` and every other JS API hands
back". On the common path the pair is cheaper than the representation we have.
The 34 ns is for a host that really hands back a `BigInt`, next to an
`fs.stat`.

**What survives of the rejection**, and it is not nothing:

- **F2's headline stops being true.** "On JS and the BEAM the representation is
  shared, so marshalling is the identity" is the load-bearing sentence of the
  FFI design; it would become "identity except `Int64` and `UInt64` on JS", with
  a conversion row added to F3's inbound table. D9 permits it. It is still an
  amendment to a decided section and not merely an implementation change.
- **User FFI, not the libraries' twelve, is the real surface**: `BigInt64Array`,
  `DataView.getBigInt64`, `process.hrtime.bigint()`, WebCrypto, a database
  driver. All cold, all now paying 34 ns they did not.
- **The compiler bill.** `Generate/CoreJS/Prim.hs`'s `bigint` is about
  twenty-five one-line cases mapping onto JS operators. A pair needs
  multi-statement sequences with temporaries, so emitted runtime helpers — the
  shape `m1b-source.md` §SO24 already uses, under D254's rule that an emitted
  helper may not name a Geng value — and then literals, `inspect`, `Eq`, `Ord`,
  `Bytes`' codecs, `Json` and protobuf all touch a 64-bit value.

**So what the decision is held on has changed.** It was held on the FFI
boundary. It is held now on **nothing measured noticing**: the one real program
that was tried — decoding every protobuf varint as a `BigInt` — showed no
difference at all (10,973 ms against 10,880, `m1b-protobuf.md` §Q4); `Time`
arithmetic is cold; and the workloads where the pair wins by 3–6× are LCGs and
hashing, which is exactly the code D2 gave `Int` and `UInt32` for. **What would
move it is a profile of a real Geng program with `Int64` arithmetic at the top
of it**, and that program does not exist here yet. It is registered in
`open-items.md`.

It is also **not the answer to float printing**, which is the question that led
here: §Y16 measured this same pair at 18.0 ns against `BigInt`'s 78.4 for
Ryu's `umul128`, which would be perhaps 3–4× on `String.fromFloat`, where D328's
primitive is 7× and is decided (`m1b-ryu.md` §Y16.3).

## R3 · Extensible records under specialization — **DECIDED**

Row polymorphism works on every backend, and there is no choice left in it once
R1 and R2 are fixed:

- **JS and BEAM** have a uniform representation for free, so `{ r | x : Int }`
  needs nothing special.
- **native** monomorphizes, so each instantiation of the row variable gets a
  concrete struct and `.x` compiles to a fixed offset.

A row-polymorphic function that cannot be monomorphized is a **native-only
compile error**. Under whole-program monomorphization from a monomorphic root it
is unreachable — `.so` entry points are monomorphic by D7 — but the error must
exist and say which row variable escaped.

**Corpus obligation.** D9's evidence is about *term-level* polymorphic recursion.
Nobody has checked that Gren's typechecker rejects the row-level analogue, and
if it does not, monomorphization diverges. A `corpus/reject/` entry alongside
`polymorphic-recursion` establishes it. *Established 2026-09-17
(`m1b-int.md` §I21.3, D337): stock and the fork both reject it, with the same
`TYPE MISMATCH`, because an annotation's row variable is rigid in its own body.
`corpus/reject/row-polymorphic-recursion` holds it.*

## R4 · Precompiled polymorphic libraries — **DECIDED**

**Specialization happens at final link.** `DESIGN.md` §7 already commits the
package artifact to carrying serialized Core per module, so "witnesses retained
in the artifact" versus "specialization at final link" was not a real fork: the
artifact *is* Core. Witness retention would matter only at a `.so` boundary,
which D7 restricts to monomorphic entry points.

Cost, accepted: link time scales with program size, and there is no
separately-compiled binary artifact for a Geng library consumed by Geng. Both
are already true of Gren's whole-program JS path.

## R5 · The pinned `inspect` format — **DECIDED**

D16 makes the format unstable *across* versions and pinned *within* one, so
`DESIGN.md` §8 item 11 can compare it byte-for-byte across backends. That
requires writing it down. Version 1:

### Layout

**Single-line, always.** One value, one line; `, ` between elements. This is
what `Debug.toString` does today, it is trivially byte-identical across
backends, and it greps, diffs and fits in a log line. A deeply nested value
produces one long line; that is the accepted cost, and an indenting
`inspectPretty` can be added later without disturbing this format.

Rejected: width-triggered indentation — the wrapping algorithm would become part
of the pinned format and would have to be reimplemented identically four times,
and multi-line values are worse in exactly the places `inspect` output lands.

### Scalars

| type | rendering | notes |
|---|---|---|
| `Int` | `42`, `-42` | bare |
| `Int64` | `(42 : Int64)` | D360; was `42i64` |
| `UInt32` | `(42 : UInt32)` | D360 |
| `UInt64` | `(42 : UInt64)` | D360 |
| `Int8`, `UInt8`, `Int16`, `UInt16` | `(-128 : Int8)`, `(255 : UInt8)`, … | D342, D348, D360 |
| `Float` | `1.5`, `1.0`, `-0.0` | bare; always a decimal point |
| `Float32` | `(1.5 : Float32)` | the shortest digits that round-trip as a *single*, which are not the double's: `inspect (0.1 : Float32)` is `(0.1 : Float32)`, where the same value widened and printed as a `Float` is `0.10000000149011612`. Built 2026-09-11 (`m1b-ryu.md` §Y14) |
| `Bool` | `True` / `False` | |
| `Char` | `'a'`, `'\n'`, `'\u{1F600}'` | single quotes, same escapes as `String` |
| `String` | `"hi\nthere"` | double quotes; escapes `\\`, `\"`, `\n`, `\r`, `\t`, and any other non-printable as `\u{XXXX}` with uppercase hex and no leading zeros |

**Annotations on the non-default numeric types only.** `Int` and `Float` print
bare; the others are written as the annotation that would type them (D360,
`expr-annotation.md` §EA8, which replaced the suffixes D359 retired). An array
of them is annotated once, at the outermost array whose type has a width,
`([[], [1, 2]] : Array (Array UInt8))`; in a record, a custom type or a `Maybe`
each number is annotated where it sits, since a type's name does not say its
fields' widths. Debug output stays readable in the common
case, and a widened value is never mistaken for a narrow one — which matters
most during the D2 migration itself, the single most likely early debugging
session in the language.

Rejected: no suffixes anywhere (the tool built for debugging would give no help
with the width bugs D2 introduces); suffixes on every numeric type (three extra
characters on the overwhelming majority of numbers, whose type was never in
doubt).

### Non-finite floats

Per A1 these exist on every backend, so they must render identically:
`nan`, `infinity`, `-infinity`. `-0.0` renders as `-0.0`, distinct from `0.0`,
even though A2 makes them compare equal.

**At `Float32` the three are not annotated** — `nan`, not `(nan : Float32)`,
and inside an annotated array they are written as they are — while
`(-0.0 : Float32)` is. (D156 was written about suffixes; D360 keeps its rule for
annotations, for the same reason.) **D156**, 2026-09-11: the suffix rule above is this
section's rendering read back as a literal, and there is no literal for a
non-finite value at any width, so a suffix on one would be three characters
that no parser accepts and that name a width A1 gives the same value at
anyway. A zero is the opposite case — it *is* a literal, and telling a narrow
zero from a wide one is the whole of what the suffix is for.

### Float formatting — **shortest round-trip, implemented in Geng**

`inspect` and `String.fromFloat` share one portable **Ryu** implementation, for
the same reason A9 ports fdlibm. This is required, not preferred:

- Fixed precision is not an option — `%.17g` renders `0.1` as
  `0.10000000000000001`.
- C has no shortest-round-trip formatter in its standard library.
- JS (`Number.prototype.toString`) and Erlang (`float_to_list/2` with `short`,
  OTP 24+) both have one, but they disagree on **when to write an exponent at
  all**, so delegating guarantees divergence in exactly the edge cases the
  differential harness exists to catch. Measured, 2026-09-12: the two choose
  different forms for **1.2% of doubles**, because JavaScript switches on a
  threshold and Erlang writes whichever form is shorter (`m1b-ryu.md` §Y15.2).

Pinned form: shortest decimal that round-trips; always at least one digit each
side of the point; scientific notation as `1.0e21` / `1.0e-7`, chosen when the
decimal exponent is **below −6 or above 20**.

***Narrowed by D328, 2026-09-17*** (`m1b-ryu.md` §Y16). The three bullets above
are an argument about the **layout**, and only about it — the hosts that have a
shortest printer agree on the digits and disagree on when to write an exponent,
which §Y15.2 measured at 1.2% of doubles. So D328 takes the digits from a
primitive on backends whose host has them, and leaves every line of the layout
in Geng: `String.place` and the thresholds above are untouched, and
`corpus/accept/inspect-floats` is the gate that they are. The Ryu port is kept,
not retired — it is what a backend with no host shortest printer answers the
primitive with, which is C and WasmGC, and it is what `String.fromFloat32`
calls on **every** backend, because no host has a *single's* shortest digits
(§Y16.4). One rendering on every backend, which is what this section asks for,
is unchanged; what changed is that on JavaScript it costs 385 ns instead of
2,713.

**The threshold was −5 and is −6 as of 2026-09-09**, which is a specification
change and not a typo fix, taken after `docs/m1b-ryu.md` §Y3 measured what the
old number meant. JavaScript switches to exponential at decimal exponent ≥ 21
and ≤ −7. "Above 20" already agreed; "below −5" was one decade early, so this
section as written rendered `1e-6` as `1.0e-6` where every Gren there has been
renders `0.000001`. There is no reading of "decimal exponent" under which both
ends agreed — under the `0.ddd × 10^e` reading the mismatch moves to the upper
end instead — and the example `1.0e-7` above is the value JavaScript switches
at, so the intent was JavaScript's rule and the arithmetic had slipped.

**Decided: match it.** The threshold is now JavaScript's exactly, on the
grounds that it is the rule every Gren has had, that no expectation already
written moves, and that nothing was gained by the decade of difference — the
choice of where to switch is arbitrary in a way the choice of *digits* is not.

**"Shared" means the digit generator, not the whole function.** `inspect` and
`String.fromFloat` render the four non-finite values differently and
**deliberately** — `nan` / `infinity` / `-infinity` / `-0.0` against `NaN` /
`Infinity` / `-Infinity` / `0` — because they answer to different contracts.
`inspect` is a debug rendering pinned by this section; `String.fromFloat` is a
data conversion whose inverse is `String.toFloat`, and what it writes has to be
what that reads. What the two share is the shortest-round-trip digits and the
layout of a finite value. Decided 2026-09-09; `m1b-ryu.md` §Y4 has the
alternatives.

**Built in two steps, and the second moved nothing** (`m1b-ryu.md` §Y10 and
§Y12). The layout landed first, on 2026-09-09, over digits that were still
`Number::toString`'s — deliberately, because §Y2 measured those to be the digits
Ryu would produce, so `corpus/accept/inspect-floats` could be written before the
algorithm existed and the port would have something to be wrong against. **The
port landed 2026-09-11 and not one of those 33 rows moved.** `String.Ryu` is the
digits, `String.Ryu.Tables` is the 618 powers of five it multiplies by, and
`String.fromFloat` does not call `Number::toString` at all any more. Validated
over 3,401,741 doubles, against the compiled Gren itself: no rendering fails to
read back, none violates the grammar above, and **none gains or loses a
digit**.

*That last clause was true as written and hid a fourth question it did not ask:
a digit can be neither gained nor lost and still be the wrong one. At an exact
tie two decimals of the same length both read back, and until 2026-09-12 the
port took the larger where every other implementation takes the even one —
750 of those doubles, and 0.19% of all `Float32`s. `m1b-ryu.md` §Y15.3 is the
cause, which is §Y13's defect, and §Y15.5 is why two exhaustive sweeps had not
seen it.*

What a user notices is that **`String.fromFloat 123` is `"123.0"`**. A `Float`
never looks like an `Int` any more, which is what "always at least one digit
each side of the point" means once it reaches the conversion as well as the
debug rendering.

**"Delegating cannot work" is true of the rendering and not of the digits.**
`Number::toString` is shortest-round-trip by specification, and measured over
299,876 random finite doubles not one rendering could lose a digit and still
round-trip (§Y2). What JavaScript and Erlang disagree about is layout. The
argument that survives unchanged is C: it has no shortest-round-trip formatter
at all, so one has to be written whatever the other two do.

**Erlang's half is measured as of 2026-09-12** (`m1b-ryu.md` §Y15), and it holds:
over the 23 rows of `corpus/accept/inspect-floats` that a BEAM float can hold —
the other three are `nan` and the infinities, which it cannot — and over the
same 3,401,741 doubles §Y12.4 used, **Geng, JavaScript and Erlang produce the
same digits every time**, and the layouts differ as above. The run also found
that Geng did not: §Y13's defect had made Ryu's round-half-to-even rule
unreachable, and 750 of those doubles rendered a last digit one too high until
it was fixed. `scripts/ryu-erl-sweep.py` is the measurement.

At `Float32` there is nothing to delegate to on the BEAM: it has no
single-precision float, so `float_to_list` of a widened single is the double's
digits and not the single's. That row's oracle is exhaustiveness (§Y14.5).

### Composites

| shape | rendering |
|---|---|
| record | `{ x = 1, y = "hi" }` — fields **alphabetical by name**, matching §2.2's derived `Ord`, because Gren records are structural and declaration order is not a property of the type |
| constructor, no payload | `Nothing` |
| constructor, with payload | `Just 1` |
| nested constructor | parenthesized: `Just (Just 1)` |
| `Array` | `[1, 2, 3]`, `[]`; of a sized type, `([1, 2] : Array UInt8)`, and `[]` whatever its type (D360) |
| abstract type | whatever its module's instance produces (`classes.md` §2.5); `Dict` renders `Dict { "a" = 1 }` and `Set` renders `Set [1, 2]`, replacing the `Gren/Kernel/Debug.js:90-107` special case with an ordinary instance; `Json.Encode.Value` renders its compact JSON text, `{"a":[1,null]}` (D218, `m1b-json.md` §O13); a builder (`Array.Builder`, `Array.Transient`) renders its elements as an array does after `Builder`, `Builder [1, 2]`, `Builder ([1, 2] : Array UInt8)`, and `Bytes.Owned` the `Bytes` it holds after `Owned`, `Owned (Bytes [104, 105])` (Dnene91, `m4-model-check.md` §MK18) |
| function | **no instance** — `inspect` on a function is a compile error |

**Built 2026-09-09** (`m1b-classes.md` §G43), and `corpus/accept/inspect-format`
is 48 rows of the two tables above. Four corrections the building made:

- **`Cons 1 Nil` was not a program.** A Gren constructor takes **at most one**
  parameter, so a constructor's argument list is never longer than one and the
  row above has been shortened to `Just 1`. Nothing else in this section
  depended on it.
- **A nested constructor is parenthesized from the rendered string.** §1.1 fixes
  `inspect : a -> String`, so an instance cannot be told it is in an argument
  position and there is no precedence parameter to pass it. `Inspect.arg` makes
  the decision by looking for a **top-level space** — one outside every `[]`,
  `{}`, `()` and quote — which is exact rather than approximate, because the
  grammar above is closed and a constructor application is the only shape that
  has one. `Just "a b"` and `Just { x = 1 }` are therefore not parenthesized and
  `Just (Dict { "a" = 1 })` is.
- **A negative number as a constructor argument is not parenthesized.**
  `-300` has no top-level space, so `inspect (Time.Offset -300)` is
  `Offset -300`, which re-reads as subtraction. That is deliberate rather than
  overlooked: this section pins a byte-identical, readable line and does not
  promise a Gren expression, and `Gren/Kernel/Debug.js` makes the same call for
  the same reason. `corpus/accept/inspect-core-types` pins it and
  `m1b-classes.md` §G44.3 registers the question, which Ryu reopens with
  `-infinity`.
- **"Non-printable" is the rule and the `'\u{1F600}'` above is an example of the
  escape syntax, not of an emoji being escaped.** U+1F600 is printable, so
  `inspect '😀'` is `'😀'`; what is escaped is C0, DEL, and the five named ones.
- **Float was R5's unfinished row and is finished** (`m1b-ryu.md` §Y10, §Y12).
  `nan`, `infinity`, `-infinity`, the sign of `-0.0` and a decimal point where
  JavaScript omits one are `inspect`'s, on top of a `String.fromFloat` that is
  Geng's own shortest-round-trip digits laid out by this section's rules.
  `Float32` finished the row the day after and has a case of its own
  (`m1b-ryu.md` §Y14, `corpus/accept/inspect-float32`).
  `corpus/accept/inspect-format` kept to values where JavaScript and this
  section agreed; `corpus/accept/inspect-floats` is the case that does not have
  to.

## R6 · Corpus obligations

- `corpus/reject/row-polymorphic-recursion` — the row-level analogue of D9's
  evidence (§R3). **Written 2026-09-17**, and rejected by both frontends.
- `corpus/accept/inspect-all-shapes` — one value of every shape in §R5,
  byte-identical on all four backends. **Written 2026-09-09** as
  `corpus/accept/inspect-format` (§G43.4), 48 rows; one backend so far, because
  there is one. `corpus/accept/inspect-core-types` is its companion and is
  about `core` rather than about the format: sixteen transparent types that
  `core` itself declares, which derived nothing until §G44 gave their modules
  the import, and the sixteenth, `Json.Decode.Error`, until `m1b-json.md` §O13
  gave `Json.Encode.Value` its instances.
- `corpus/accept/inspect-floats` — shortest round-trip over a vector set
  including subnormals, `1e21`, `1e-7`, `nan`, both infinities and `-0.0`.
  **Written 2026-09-09** (§Y10), 33 rows: the exponent thresholds either side
  of the decade §Y3 moved, the layout, the shortest-round-trip vectors
  (`0.1 + 0.2` among them), the extremes down to the smallest subnormal, the
  non-finite four, and the values `String.fromFloat` renders differently. It is
  written *before* the Ryu port on purpose, so the port has something to be
  wrong against.
- `corpus/accept/record-field-order` — the same structural record written with
  fields in two different orders inspects and compares identically. **The
  compare half is `corpus/accept/derive-ord`** (§2.2), and the inspect half is
  the `record, alphabetical` row of `inspect-format`, which builds the record
  with its fields written out of order.
- `corpus/accept/dict-insertion-order` — two `Dict`s with equal contents built
  in different orders inspect identically (`classes.md` §7). **The compare half
  is `corpus/accept/eq-at-a-dict`** (§G41); the inspect half is not written,
  and follows from `Dict`'s instance rendering `keys` in order.
- `corpus/accept/int64-wrap` — `Int64` and `UInt64` arithmetic at and across
  the 64-bit boundary, and across 2^53, is bit-identical on all four backends
  (R2.1).
