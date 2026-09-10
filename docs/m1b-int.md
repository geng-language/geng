# `Int` is 32-bit, and three more integer types arrive

Status: **brief, written 2026-09-09. Nothing is built.** §I1–§I9 are the survey
that ran before the work and what has to be decided before it starts; what
happens then goes below them, the way `m1b-ryu.md` §Y10 and `m1a-wire.md` §B14
do.

D2 is final — `int64-migration.md` says so, with both benchmarks run — and its
migration *table* is written. What is not written is anything else. This
document is the measurement of that gap, because the gap is a different shape
from the one D2's row suggests: the API list is a dozen signatures and a
morning's work, and the thing under it is that **one JavaScript `+` currently
serves both `Int` and `Float`, and after D2 it cannot.**

Governing decisions: **D2** as made final by **D30** (`Int` is 32-bit wrapping;
`Int64`, `UInt32`, `UInt64`, `Float32` are added), **D74** (`Int64` on JS is
`BigInt`, measured), **A3** (division and remainder by zero are total, with the
Lean/Coq convention), **A6** (arithmetic wraps; `negate`/`abs` at the minimum),
**A7** (`^` with a negative integer exponent), **A10** (arithmetic wraps,
conversions saturate), **A11** (`remainderBy`, `modBy` and `divFloor`),
**C13** (the primitive table, and `@prim` as the only way to name one),
**D63**/`syntax.md` **S5** (suffixed literals, monomorphic), `classes.md`
**§1.2** (`Num`, `Integral`, `Fractional`, `Bits` are closed), **D23** (breaking
`core` signatures costs nothing extra), **D68** (an expectation is authored),
**D86** (two parsers, and both must accept every source).

**What the deliverable is.** Not "`Int` wraps". It is that **an `Int`-typed
expression always holds an integer**, on every backend — which is what
`corpus/accept/int-wrapping`, `int-mod-by-zero`, `int-remainder-by-zero` and
`pow-negative-exponent` have been asserting against every target since the
corpus was written — and that the four widths exist so that the values which
need 64 bits can say so instead of hoping.

---

## I1 · What is true today, measured

**The IR is finished and the language has none of it**, which is §G1's shape at
a different layer.

Finished, in `Core`:

- `Prim.IntType` is `I32 | I64 | U32 | U64`, and `IntPrim` is fifteen
  operations — `IAdd ISub IMul INeg IDiv IRem IEq ILt IAnd IOr IXor INot IShl
  IShr IUshr` — so `i32_add` and `u64_shr` are already names with wire codes.
- The conversions are enumerated: `i32_to_i64`, `u64_to_u32`, `i32_as_u32`,
  `f64_to_i32_trunc`, `f64_bits` and the rest.
- `AST.Literal` has `LInt Int32`, `LInt64`, `LUInt32`, `LUInt64`, `LFloat`,
  `LFloat32` — every width, round-tripping through the wire codec.

Not built, anywhere:

| | state |
|---|---|
| `Int64`, `UInt32`, `UInt64`, `Float32` as Gren types | **declared in no `core` module** |
| suffixed literals `42i64`, `1.5f32` (D63) | **not parsed** — `42i64` is `WEIRD NUMBER`, measured |
| `@prim` | **unknown to the frontend**; no parser, no check |
| `EPrim` | **no producer**, and both backends error on one (`Generate.CoreJS` and `Core.Low`) |
| `Integral`, `Fractional`, `Bits` | **not declared**; `Type.Class.Class` is one constructor, `Num` |

And the transitional piece is already in place and already labelled:
`Core.AST.LIntLegacy` holds a pre-D2 `Int` as an unbounded `Integer`, with a
comment saying it is removed at M1b and *why* it is its own constructor —
"deleting it is then a visible event with a compiler error at every site, which
is what M1b wants; a widened `LInt64` would have compiled silently and left D2
half-applied." **36 occurrences across 18 files**, six of them tests. That is
the flag day, pre-wired.

## I2 · The four corpus cases are the specification

They have diverged on **every** target since the corpus was written — stock and
the fork alike — because none of this is built. They are the acceptance test:

| case | what stock and the fork do | what A3/A6/A7 specify |
|---|---|---|
| `int-wrapping` | nothing wraps; `Int` is a double, exact to 2^53 | wraps at the 32-bit boundary (A6) |
| `int-remainder-by-zero` | `7 % 0` is `NaN`, in an `Int`-typed expression | `remainderBy 0 n == n` (A3) |
| `int-mod-by-zero` | `_Debug_crash` — the program dies | `modBy 0 n == n` (A3) |
| `pow-negative-exponent` | `0.5` and `Infinity`, in an `Int` | truncate toward zero (A7) |

Three of the four are *not* "a different answer": they are an `Int` holding
something that is not an integer, or a program dying on ordinary arithmetic.
Two are filed upstream (`core#140`, `core#141`) and are stock defects as well as
Geng divergences.

## I3 · The crux: one JavaScript `+` cannot serve two types

This is the thing that makes D2 more than a signature migration, and it is one
line of `core`:

```gren
class Num a          -- no methods

add : Num a => a -> a -> a
add =
    Gren.Kernel.Basics.add       -- `function (a, b) { return a + b; }`
```

`Num` is a **marker**: §G32 declared it with no methods and no instances so the
constraint could be *named*, and `Type.Class` is what it means. One kernel
function serves both members because in JavaScript an `Int` and a `Float` are
both doubles and `+` is the same machine operation.

**After D2 they are not.** `add` at `Int` must be `(a + b) | 0` and at `Float`
must be `a + b`; at `Int64` it must be `BigInt.asIntN(64, a + b)`. The single
body has to become six, chosen by the type — which is exactly what C13 means by

> The class instances in `Basics` are then ordinary Geng: `instance Num Int`
> binds `+` to `addInt`.

and exactly what §1.2 means by listing methods on `class Num a` that §G32 did
not build. **So `Num` grows methods, and the six members grow instances.** That
is the shape of the work, and it is the same shape verb 7 already ran for `==`
and `++` (§G35–§G39): an operator becomes a class method, and each type binds
its own body.

The question §I8 has to answer is what a *closed* class's instances are, given
that "closed" means users cannot write one:

1. **`core` writes them and the closure is §8.3's.** `instance Num Int where
   add = addInt`, ordinary Geng, and what stops a third party adding one is the
   first-party restriction already in place. Simplest, and reuses every
   mechanism the class milestone built.
2. **The compiler synthesizes them from the membership table.** `Type.Class`
   already knows who is in `Num`; the elaborator could emit the primitive
   directly. No `core` source, but a second table to keep in step — the thing
   `m1a-lowering.md` L4 refused for `EPrim`.
3. **`Core.Lower` emits `EPrim` at a saturated `+` whose operand type is
   known**, the way §G40.4 writes `===` in place for a saturated kernel call.
   Fastest code, but it is a special case in the lowering for one class.

**Shape 1 is the recommendation.** It is the one that makes `Num` look like
every other class in the language, it needs no machinery that does not exist,
and §G40.4's operator rewriting still applies to the *instance body* — so the
generated code is the same as shape 3's once specialization has run. The
"closed" in §1.2 then means what §8.3 already enforces plus the
`INSTANCE FOR A CLOSED CLASS` refusal `core` itself must be exempt from, which
is a rule that needs writing down either way.

## I4 · `@prim` has to exist before any of it

C13's rule is that only `core` names a primitive, through `@prim`, and the
frontend has never heard of the annotation. `@derive` is the precedent and the
shape is the same — an attribute on the line before a declaration,
`Parse.Declaration.chompDerive` is thirty-six lines — with one difference C13 calls
out: unlike `@extern`, **both sides are compiler-known**, so the compiler checks
the declared type against its own table and rejects a mismatch. `Core.Prim`
already has the table and already has a comment saying this is what makes
`@prim` unlike `@extern`.

`corpus/reject/prim-outside-core` and a `@prim` type-mismatch case are C13's own
corpus obligations and neither is written.

Until `@prim` exists, `EPrim` has no producer and both backends error on one.
So this is the first thing to build, and `m1a-lowering.md` L4 is the item it
closes.

## I5 · Suffixed literals, in both parsers

`42i64` is `WEIRD NUMBER` today, measured. D63 and `syntax.md` S5 say the four
suffixes exist and are **monomorphic** — `42i64` is an `Int64` and not a
`Num a => a` — which is what makes them useful for pinning a width without a
conversion.

`Gren.Float` and the integer literal path both hold *source text* today
(`Core.Lower.Literal` decodes them), so the suffix has to survive canonicalization
to reach `Core.Lower.Literal`, which is where `LInt64` and friends get made.
And it lands **twice**, because D86 makes `compiler-common`'s parser a second
frontend that `harness/fmt.py` holds to agreement.

## I6 · The API migration is small; the semantics are not

`int64-migration.md` M5 is the full table and it is short. Under M1's rule — "an
index into something in memory is `Int`; the size, offset or position of
something outside the process is `Int64`" — almost everything stays `Int`:

**Changes**: `Time.Posix` and its conversions to `Int64` (and `Duration` is
new); `Random.Seed` to `UInt32`; `FileSystem.Metadata.byteSize`, `.blocks` and
`truncateFile` to `Int64`; `Sqlite.lastInsertRowid` to `Int64`.

**Stays `Int`**: every `length` and index in `Array`, `String`, `Bytes` and
`Stream`; `Crypto`'s bit lengths; `HttpClient`'s timeout and status code;
`Node.exitWithCode`; `Terminal`'s dimensions.

There are 339 occurrences of `Int` in `core` and 61 in `node`, and the table
above moves about a dozen of them. **The migration is not the work.** The work
is that all 339 of the ones that stay change *meaning*.

## I7 · `Int64` on JS is `BigInt`, and that is why `Int` matters

D74, measured in `bench/js_int64.js`: **~2.2× on timestamp-shaped code** against
a float64 that is wrong past 2^53, and **20–30× on arithmetic-dominated 64-bit
loops**. `representation.md` R2.1 records it.

That number is the argument for M1's rule rather than a problem with it: the
20–30× code is loop counters and indices, and those are `Int` and `UInt32`,
which are SMIs. `int64-migration.md` M2 measured the other side — `|0` is
**a third faster** than float64 on a bare additive loop, because V8 keeps a
coerced value as a SMI rather than a double — so the common case gets faster
and more correct at once, and the 64-bit tax lands only where a value genuinely
needs 64 bits.

Worth carrying: the float64 baseline in that benchmark **returned wrong
answers** while being slower — `19999999867108864` for a sum whose true value is
`19999999900000000`, and `Infinity` for an LCG.

## I8 · What has to be decided before any code

1. **§I3 — what a closed class's instances are.** Does `core` write
   `instance Num Int` and rely on §8.3 to close it, does the compiler
   synthesize from the membership table, or does the lowering special-case a
   saturated operator? The brief recommends the first. This decides the shape
   of `Basics` and of `Type.Class` both.
2. **Does `core` get four new modules or four new types in `Basics`?** A10's
   conversions are per-module functions — `Int64.fromInt`, `Int.fromInt64`,
   `UInt32.fromInt` — with three names each for every lossy pair, which is a
   lot of surface. `Int64`, `UInt32`, `UInt64` and `Float32` as modules is the
   obvious reading of A10 and is not written down anywhere.
3. **What is `Int`'s literal range at the boundary?** D63 already says an
   out-of-range literal is a compile error and that `-2147483648 : Int`
   compiles because the range check folds an enclosing `Negate`. That is
   decided; what is *not* is what happens to `LIntLegacy`'s existing users —
   whether the flag day converts every legacy literal to `LInt` with a range
   check, or whether the frontend rejects the source first.
4. **Ordering against Ryu.** §Y5 chose 24-bit limbs so Ryu would not wait on
   this; if D2 lands first, `mulShift` is native `UInt64` and the limbs are
   never written. That was the reason for doing D2 first and it should survive
   contact with §I3's answer.

## I9 · Corpus obligations

Already written and diverging, and they turn green as the work lands:
`accept/int-wrapping`, `accept/int-remainder-by-zero`, `accept/int-mod-by-zero`,
`accept/pow-negative-exponent`.

Not written:

- `corpus/reject/prim-outside-core` and a `@prim` type-mismatch case — C13's,
  and §I4's.
- `corpus/accept/suffixed-literals` — S10 names it: each suffix parses, is typed
  monomorphically, and round-trips through `inspect`. The `inspect` half needs
  R5's suffix rows, which have had nothing to apply to until now.
- `corpus/accept/time-past-2^31` — `int64-migration.md` M6's, and the case that
  §M3 says forced D2 in the first place.
- `corpus/reject/literal-out-of-range` and `corpus/accept/negative-literal-min`
  — D63's, and neither is written.
- A `checked*` case: A3 and A6 give every wrapping operation a `Maybe`-returning
  sibling and nothing exercises one.
