# `Int` is 32-bit, and three more integer types arrive

Status: **D2 is done. All six of §I8's steps (§I10–§I20; D143–D154, and D63).**
The four types exist with every instance and every conversion in A10's table; a
literal takes its width from its type and can say so with a suffix; a literal
that its type cannot hold is a compile error; `Int` is 32-bit and wrapping on
every backend, and `Core.AST.LIntLegacy` — the transitional constructor M1a
carried a pre-D2 `Int` in — is deleted. `Time.Posix` is `Int64` milliseconds,
`Random.Seed` is a `UInt32`, and a file's size is an `Int64`.

The steps, in the order they landed: `@prim` (§I10), `Num`'s methods (§I11), the
three other closed classes (§I12), the four types and A10's conversions
(§I13–§I15), both parsers carrying a literal exactly (§I16), the suffix
(§I17–§I18), the API migration (§I19), and the flag day (§I20). The brief
was written the same day and the questions that blocked it were answered in
review: `core` writes the instances, the four types get four new modules, and
the flag day converts every legacy literal with a range check. §I1–§I9 are the
survey as written and are left as written — including §I1's table, which said
`@prim` was unknown to the frontend and was true when it was written; the
answers are recorded in §I3, §I8 and §I8's own table. What happens when the code
lands goes below them, the way `m1b-ryu.md` §Y10 and `m1a-wire.md` §B14 do.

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

## I3 · The crux: one JavaScript `+` cannot serve two types — **DECIDED**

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

**Answered 2026-09-09: shape 1. `core` writes the instances.** So D2's frontend
work is almost entirely work the class milestone already built:

- `class Num a where add : a -> a -> a; …` is an ordinary class declaration
  with methods (§G15 parses one, §G20 canonicalizes one);
- `instance Num Int where add = addInt` is an ordinary instance (§G22), whose
  body is a `@prim` call;
- the elaborator picks it the way it picks `Eq Int` (§G26), and
  `Core.Pass.Specialize` erases the witness at every monomorphic site (§G27) —
  which is every site, because a numeric literal's type is closed by §0's
  defaulting rule before it reaches Core.

**What "closed" then means, precisely, and it needs writing into §1.2.** Three
separate rules, and only the first is new:

1. **`core` may write an instance for a closed class and no one else may.**
   §8.3's first-party restriction already refuses a third-party `instance`
   outright, so what is new is the `INSTANCE FOR A CLOSED CLASS` refusal for a
   *first-party* package that is not `core` — and the exemption for `core`
   itself.
2. **Membership stays a table.** `Type.Class.admitsAtom` is what a `Num a =>`
   constraint is checked against during inference, and it stays: §1.2's
   "closed classes pay no superclass cost" depends on it, and so does §0's
   defaulting rule, which asks what a variable's classes admit before any
   instance exists.
3. **So the table and the instances must agree**, and nothing checks that they
   do. `Type.Resolve.isStructural` and `Canonicalize.Derive` came apart for a
   whole checkpoint for exactly this reason (§G43.3). A check that every member
   of `admitsAtom` has an instance in `core`, run once at the end of
   canonicalizing `Basics`, is cheap and is the lesson §G43.3 paid for.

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

## I8 · What was decided, and the order the work goes in

Answered in review on 2026-09-09, the day the survey was written:

| | question | answer |
|---|---|---|
| **§I3** | what a closed class's instances are | **`core` writes them.** Ordinary `class`/`instance` declarations; §8.3 plus a new refusal for a first-party package that is not `core` is what closes them |
| **§I8.2** | four modules or four types in `Basics` | **four new modules** — `Int64`, `UInt32`, `UInt64`, `Float32`; and the *instances* turned out to be `Basics`'s and `Bitwise`'s, D148 |
| **§I8.3** | `LIntLegacy`'s users at the flag day | **convert with a range check**, rather than rejecting the source first |
| **§I8.4** | D2 before Ryu | **stands**; §Y5's limbs are not written |

**§I8.2, four modules.** A10 makes conversions per-module functions with three
names for every lossy pair — plain, `*Wrap`, `*Checked` — so `Int64` alone
carries `fromInt`, `fromUInt32`, and the `Int` module carries `fromInt64`,
`fromInt64Wrap`, `fromInt64Checked`. As types in `Basics` that surface would
have to be prefixed by hand and `Basics` is already the module every other one
imports unqualified. Four modules also gives each width somewhere to put its
`minValue`/`maxValue` and its `@prim` declarations, and it matches `Bitwise`
and `Math` — a module per concern rather than a bag.

The **type** still lives in `Basics`, the way `Int` and `Float` do, because
`Num a` and the literal defaulting rule name them and `Basics` is beneath
everything. ~~`Int64` the module re-exposes `Int64` the type, which is what
`String` does for `String`.~~ **Neither half of that sentence is true** (§I13.1):
`String` *declares* its own type, nothing in `core` re-exports an imported one,
and none of this is needed — `Basics` is a default import, so `Int64` is in
scope unqualified everywhere without `import Int64`. The real reason the type is
`Basics`'s is D148: a closed class's instances must live in the module that
declares the class, and `Basics` cannot import a module that imports `Basics`.

**§I8.3, convert with a range check.** So the flag day is: `Core.Lower.Literal`
stops emitting `LIntLegacy` and emits `LInt` with D63's range check, every one
of the 36 sites becomes a compile error until it is dealt with, and a source
literal outside `Int`'s range is `corpus/reject/literal-out-of-range` rather
than a silent wrap. Rejecting the source *first* was the alternative and it is
worse for a reason worth writing down: it would put the range check in the
parser, where D63's "the check folds a directly enclosing `Negate`" cannot be
expressed — `-2147483648` is two tokens there and one value only after
canonicalization.

**The order:**

1. **`@prim`** (§I4) — the attribute in both parsers, the type check against
   `Core.Prim`'s table, `EPrim` produced by the lowering and consumed by both
   backends. Closes `m1a-lowering.md` L4. `corpus/reject/prim-outside-core` and
   the type-mismatch case land with it. **Done 2026-09-09, §I10, D143.**
2. **`Num` grows methods, and `Int` and `Float` get instances** over `@prim`
   bodies — before any new type exists, so the mechanism is proven on the two
   members that are already there and `int-wrapping` is the only thing that
   moves. **Done 2026-09-10, §I11, D144** — and `int-wrapping` was not quite
   the only thing that moved: a closed constraint costs a witness now, so an
   unannotated *value* carrying one takes §0's default, which is one corpus row
   and every REPL session.
3. **`Integral`, `Fractional`, `Bits`**, and A3/A6/A7's answers with them.
   Three of the four corpus cases turn green here. **Done 2026-09-10, §I12,
   D145–D147.**
4. **The four modules**, their `@prim` declarations, their instances, and A10's
   conversion families. **Done 2026-09-10 and 2026-09-11, §I13, §I14 and
   §I15, D148–D152** — the types, every instance, the conversions to and from
   `Int` (§I13), the six sized-to-sized pairs (§I14) and A10's float-to-integer
   family at all four widths (§I15).
5. **Suffixed literals** (§I5), in both parsers, and
   `corpus/accept/suffixed-literals`.
6. **The flag day**: `LIntLegacy` deleted, the range check on, `Time.Posix` and
   `Random.Seed` and `node`'s four signatures migrated (§I6).

Steps 1–3 are the ones that change what `Int` *means*; 4–6 are what D2's
register row describes. Doing them in that order means the four corpus cases
turn green before any new type exists, which keeps the hard part and the broad
part apart.

**One thing to check rather than decide, and it is §G43.3's lesson**: nothing
makes `Type.Class.admitsAtom` and `core`'s instances agree. They are two lists
of the same fact and they came apart once already. A check at the end of
canonicalizing `Basics` is cheap; put it in at step 2, while there are only two
members and it is obviously right.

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

---

## I10 · `@prim` is built — **DONE, 2026-09-09 (D143)**

§I8's step 1, and it closes `m1a-lowering.md` L4's `EPrim` half. What landed:

| | |
|---|---|
| the attribute, in both parsers | `Parse.Declaration` and `Compiler.Parse.Declaration` (D86) |
| the `core`-only rule | `corpus/reject/prim-outside-core` |
| the type check | inference against `Canonicalize.Prim`'s table (**D143**) |
| `EPrim` produced | `Core.Lower.Expression.primValue`, eta-expanded |
| `EPrim` consumed | `Generate.CoreJS.Prim` |
| a first customer | `Bitwise.and`, `.or`, `.xor`, `.complement`, and the kernel JavaScript for all four deleted |
| the formatter | `Formatter.Logical.MakeLogical.processPrimDecl`, `StPrim` |

**D143: a `@prim` declaration's type is checked by *inferring* its body against
the compiler's table, and the table is partial by group.** The check is the one
a use of any published signature already gets, so what a disagreement produces
is an ordinary `TYPE MISMATCH` pointing at the `@prim` line and saying where
the two types differ. A group whose Gren-facing types C13 does not settle —
`str_`, `bytes_`, `arr_`, `tr_`, `bt_`, `task_` — has no entry at all, and a
`@prim` naming one is `PRIMITIVE NOT AVAILABLE YET`; the alternative was
inventing return types nothing checks. Rejected: a hand-written type comparison
in `Canonicalize` (a type equality the compiler already has, reporting less);
and a complete table filled in by guessing (`core.md` C13's table says what
`str_cmp` *does*, not what it returns).

The rule and the report are written up in `core.md` C13, which is where a
reader looking for it will go. What belongs here is what building it measured.

### I10.1 · `@derive` was a smaller precedent than it looked

§I4 called `@derive` the precedent and it was — but only for the *attribute*.
`chompDerive` was one attribute name with the argument syntax inlined into it,
so the first change was to make it `chompAttribute` returning a two-constructor
`Attribute`, and the second parser needed the same split. That is thirty lines
in each and it is the whole of the "attribute" half.

The *declaration* half had no precedent at all, because `@prim` is the first
declaration in the language that is **an annotation with no equation**. `port`
is the only other annotation-shaped declaration, and it has a keyword rather
than an attribute, so the two parsers took `portDecl` for the signature and
`chompDerive` for the attribute row and joined them.

### I10.2 · A primitive is a value, and that decided the Haskell AST

`Can.Decls` has one shape for a definition and everything downstream walks it:
duplicate detection, the export list, the dependency graph, the local
environment. A primitive declaration participates in all of that — it is
exposed, it is referred to, it can collide with another name — so it is an
ordinary `Src.Value` whose *body* is a new `Src.Prim` node, rather than a
declaration kind of its own. The frontend then needed no new namespace
machinery, and the two new `Expr_` constructors (`Src.Prim`, `Can.VarPrim`) put
`-Wall` on every walker that had to learn about it: six of them, and the
compiler named all six.

`compiler-common` went the other way — `Prim` is its own `DeclarationValue`,
beside `Port` — because the formatter has to print the declaration back and a
value with an invisible body is not a thing it can print.

### I10.3 · The eta-expanded wrapper costs nothing, and the measurement says so

`Core.Lower.Expression.primValue` turns `@prim("i32_and") and : Int -> Int ->
Int` into `\a b -> EPrim (IntOp I32 IAnd) [a, b]`, which is `ctorValue`'s trick
and for the same reason: `EPrim` is saturated everywhere it appears. §I3 worried
that this is slower than shape 3's "emit `EPrim` in place at a saturated call",
and it is not. The generated JavaScript for `corpus/accept/bitwise-primitives`,
in a **dev** build:

```js
{ name: 'and', value: $gren_lang$core$String$fromInt(12 & 10) }
```

The wrapper survives only where the function is used as a value —
`Array.foldl Bitwise.or 0 [1, 2, 4, 8]` compiles to `A3(…$Bitwise$or, 0, …)`
over an `F2` — which is exactly the split §I3 predicted specialization would
produce. So shape 1 and shape 3 emit the same code, and shape 1 is the one that
needed no new machinery.

### I10.4 · The type check is one line, because it is the check that already existed

The plan was a table of `Can.Type` and a comparison against the declaration.
What it became is a table of `Can.Annotation` and `CForeign` — the same
constraint a use of any published signature gets. §I3's "shape 1 reuses every
mechanism the class milestone built" turned out to be true one level lower than
it was written about: the *check* is a mechanism too.

The cost is that a declared type may **instantiate** the table's rather than
equal it, which C13 records as sound and unexercised.

### I10.5 · The table has holes on purpose, and that is a rule for later steps

`Canonicalize.Prim.primType` covers the integer, float and conversion groups —
about 100 of the 158 primitives — and nothing else. C13 says why. What matters
for §I8's remaining steps is the working rule it implies:

> **A primitive's entry lands with the Geng type it names, and its JavaScript
> lands with its entry.**

`Generate.CoreJS.Prim` covers `i32_*`, `f64_*` and the conversions between
`Int`, `Float` and `Char` — that is, exactly the primitives whose types exist,
so every line of it is reachable and the corpus can run it. The other three
widths have table entries and no JavaScript, which is safe only because their
Gren types do not exist: `@prim("i64_add")` fails to canonicalize its own
annotation long before a backend sees it. Step 4 lands `Int64` the type, its
table entry's reachability, and its JavaScript together, or it lands a crash.

### I10.6 · What the gates said

Eight gates, and one of them moved:

- `run.py` — **275 case-runs**, 38 known divergences, 207 pass (was 265/38/197).
  The ten new runs are `accept/bitwise-primitives` and
  `reject/prim-outside-core` across the five targets each.
- `core-golden.py` — 41 items. `gren-lang-core.Bitwise` changed hash, and
  **one kernel name left the `missing` list** of `inspect-core-types` and
  `inspect-format`: `gren-lang/kernel:Bitwise.and`. That is `ffi.md` F7's
  `Bitwise.js` row starting to come true, and it is what a `@prim` declaration
  looks like from the linker. `_Bitwise_and`, `_or`, `_xor` and `_complement`
  are deleted from the kernel file; the three shifts and `countLeadingZeros`
  are what is left of it.
- `fmt.py` — 82 sources parse (was 81), `--check` agrees, idempotent, no Core
  moved. The 82nd is `reject/prim-outside-core`, which is how D86's second
  parser is held to `@prim`.
- `wire.py` — 98 modules, and its coverage report lost a line. `prim` had been
  one of the seven nodes marked *"nothing in the compiler can emit it yet, and
  why is said"* (`m1a-wire.md` §B14), with the reason *"D81 keeps `@prim` out
  of M1a; `Core.Lower.Expression` emits no `EPrim`"*. It now reads `prim 4`,
  and `Expr.node` is 16 of 21 encoded rather than 15. Six nodes are left, and
  none of them is D2's.
- `cache.py` 40, `spike.py` 7 programs, `repl.py` 4/20 — all unmoved.
- The fork's own suite: **326 examples** (was 299), 0 failures.
  `tests/Parse/PrimSpec.hs` holds the syntax and
  `tests/Canonicalize/PrimSpec.hs` holds the table, both of them because
  §8.3 keeps every corpus case third-party and a corpus source therefore
  cannot contain a `@prim` that is *accepted*.

### I10.7 · §I9 asked for a corpus case that cannot exist

§I9 lists "`corpus/reject/prim-outside-core` and a `@prim` type-mismatch case"
together. The first is written; **the second cannot be a corpus case at all**,
and the reason is one the class milestone already paid for: `classes.md` §8.3
keeps every corpus case third-party, so the only `@prim` a corpus source may
contain is one that is refused for who wrote it. §G41.2 hit the same wall for
`instance` and answered it with `tests/Parse/InstanceSpec.hs`; this answers it
with `tests/Parse/PrimSpec.hs` for the syntax and
`tests/Canonicalize/PrimSpec.hs` for the table, and `core.md` C13 records the
mismatch report itself so the wording is written down somewhere.

The general shape, worth carrying: **a corpus obligation for a `core`-only
feature is a category error.** `@extern` will have the same problem.

### I10.8 · Next

§I8 step 2 is unchanged: `class Num a` grows methods, `Int` and `Float` get
instances over `@prim` bodies, and the `admitsAtom`-versus-instances check goes
in while there are two members and it is obviously right. `i32_add`, `i32_sub`,
`i32_mul`, `f64_add` and the rest of what step 2 needs are already in the table
and already have JavaScript.

---

## I11 · `Num` grows methods — **DONE, 2026-09-10 (D144)**

§I8's step 2, and the step that makes `Int` wrap. What landed:

| | |
|---|---|
| the class | `class Num a where add, sub, mul, negate`, in `Basics` |
| the instances | `instance Num Int` over the `i32` primitives, `instance Num Float` over the `f64` ones |
| unary minus | `Can.Negate` resolves at its own node, as an operator does |
| the closed-class rule | an instance for one is `core`'s alone (§I3's rule 1) |
| the agreement check | `Type.Class.members` is one list, and `Canonicalize.Module` holds `core` to it (§I3's rule 3) |
| the kernel deleted | `_Basics_add`, `_Basics_sub`, `_Basics_mul` |
| the corpus | **`accept/int-wrapping` is green on all four fork targets** |

`accept/int-wrapping` was written to change colour on the day `Int` became
32-bit, and it has: `2147483647 + 1` is `-2147483648`, `2147483647 * 2` is `-2`,
`negate minInt` and `Math.abs minInt` are both `minInt`. `Math.abs` needed no
edit — it is `-n` at a negative `n`, so it wraps because `negate` does, which is
A6's "one rule and no carve-out" being cheaper than it sounds.

### I11.1 · D144 · A closed class with methods is passed a witness

**D144: a closed class costs a witness exactly like an open one. What "closed"
means is the membership table in `Type.Class`, and that only `core` may write an
instance.**

D130 divided classes by *how a constraint is discharged*: an open one by finding
an instance and handing it over, a closed one by unification. §G32.2 built that
divide into `Can.witnessOrder` — `contextOrder` minus the closed classes — so a
`Num a =>` definition bound no witness parameter and a call site passed no
argument.

That was never a fact about closedness. It was a fact about `Num` having **no
methods**: with nothing to project out of a witness, there was nothing for one
to carry. §I3 chose shape 1 — `core` writes the instances — and the moment
`add` became a method, `double : Num a => a -> a` needed to know *which* `add`,
at a rigid variable, with no other way to find out. So `witnessOrder` is gone
and `contextOrder` is the only list; `Type.Resolve` and `Core.Lower.Expression`
read it, and their answers agree because there is nothing left to disagree with.

The unifier keeps its half. A `Num a` constraint is still checked by
`admitsAtom` while types are being worked out — which is what refuses
`accept`-shaped nonsense early, with a good message, and what §0's defaulting
rule asks — and *then* an instance is found for it. Two mechanisms, one
membership table, and the second one is what has the methods.

**What it costs, measured.** `x + 1` at an `Int` is
`$i$Num$Int$add$(x, 1)` — one direct call to
`function (a, b) { return (a + b) | 0 }`. That is the same shape `a == b` has
compiled to since D142, so `+` is now exactly as expensive as `==` and no more.
Getting there took the second half of §I11.3.

### I11.2 · Two things D144 spends, and both were §G32.3's

D130's divide had two consequences that this step ends. Neither is a
regression to fix; both are the open half's rule reaching the half that was
exempt.

**An unannotated *value* may no longer publish a numeric constraint.** §G32.3
recorded that an inferred closed constraint costs a caller nothing, so
`toAnnotation` could hand it back and `zero = 0` stayed `Num a => a`, usable at
both members. A witness parameter would make a value a function — computed
afresh at every use and printed as `<function>` — which §G33.2 refuses, so
`classes.md` §0 closes the variable instead. `zero` is an `Int`.

That is one line in `accept/inferred-constraint` and one in each of three REPL
sessions, and it is the same rule in both places. **`harness/repl.py` went from
4/20 agreeing with stock to 0/20**, because every bare numeric entry now prints
`42 : Int` where stock prints `42 : number`. A *function* still keeps its
inferred context and still prints `number -> number`, which is §G33's line and
is visible three lines apart in `harness/repl/declarations`.

**The elaborator had to be told what the solver knew.** This is the part that
broke first and is worth writing down. `Type.Resolve` builds its own picture of
each unannotated definition's context out of the constraints its *body* asks
for; the solver's closed half went straight onto the published annotation
through `Compile.withContexts` and never passed through the elaborator at all.
While that half bound nothing, the two could not disagree. With D144 they did,
and in the silent direction: `Helper.countDown` published `(Num a, Ord a) =>`
and bound one witness parameter, so every caller passed two arguments to a
function of one. It compiled and produced an empty program.

The fix is `Resolve.Env._envSolved` plus `solverConstraint`: the solver's
context for a top-level definition is attributed to a function or defaults a
value, using the machinery §G33 already had for the open half. **The lesson is
§G43.3's again** — two lists of the same fact, in different mechanisms, agreeing
only because one of them was empty.

### I11.3 · Unary minus is a method use, and the backend had to stop knowing about `+`

Two consequences in the pipeline, both of the same kind: something that named
`Basics.add` or `Basics.negate` by name.

**`Can.Negate`.** `-x` is syntax, not a name, so nothing about it went through
the environment; `Core.Lower.Expression` emitted `EGlobal Basics.negate` and
that was that. `negate` is a method now and a method is not a binding (§G19.2),
so the node resolves the way `Can.Binop`'s `OpMethod` does: `Type.Resolve` asks
`methodUse` at the negation's own node id, reading the class declaration out of
`_envClasses` rather than assuming the parameter is called `a`, and the lowering
reads the answer back with `useOf`. Unary minus is the only piece of *syntax*
that names a class method, which is why it needed its own two cases rather than
falling out of the general one.

**`Generate.CoreJS.Expression.basicsCall`.** `add`, `sub`, `mul` and `negate`
were entries in the backend's operator table, so `x + 1` was `x + 1` in
JavaScript. They are `@prim` bodies now, and the table would have been a second
statement of what the primitive already says — the duplication step 1 left
behind for `Bitwise`. So the entries are deleted and something general replaced
them:

> **A saturated call to a binding whose whole body is one primitive applied to
> its own parameters emits the primitive.**

That is `Generate.CoreJS._prims`, built by recognizing the shape rather than the
attribute, with `Prim.inlines` refusing the two that would evaluate an argument
twice (`f64_isnan` is `a !== a`, `f64_isinf` compares `a` to both infinities).
It pays for itself twice: `bitwiseCall`'s `and`/`or`/`xor`/`complement` entries
are deleted too, and what is left of that table is the three shifts, which are
still kernel functions until A4's clamped count is written.

**Without it the arithmetic would have cost two calls.** An instance method is a
Core binding whose body is `addInt a b`, so `x + 1` was
`$i$Num$Int$add$(x, 1)` calling `addInt$(a, b)` calling `(a + b) | 0`. With it
the instance body *is* the operator and the outer call is the only one. This is
the one place D144 could have quietly made every program slower, and it is the
reason the instance bodies are written `add a b = addInt a b` rather than
point-free: a point-free body is not an `ELam`, so it has no arity, and the call
site goes through `A2` instead of a direct call.

*Amended 2026-11-25 — review-2026-11-21 P11.* The rule follows one more step:
a binding whose whole body hands its own parameters, in order, to a binding
the rule recognizes is that primitive too (`Generate.CoreJS.forwardBody`).
`String`'s `Appendable` method is `append a b = primAppend a b`, and with no
passes nothing inlined it, so a chain of 4,000 `++` was 4,000 nested calls,
which node's parser ran out of stack on. A chain of string appends, reached
either way, is then emitted with its operands in order as one `+` that groups
to the left (`Expression.appendChain`), and the printer leaves out the
parentheses JavaScript's own grouping gives a `+` on the left of a `+`:
`'0' + '1' + '2'`, not `'0' + ('1' + '2')`. `accept/append-chain-4000`.

### I11.4 · The C spike gained arithmetic and lost a derivation

`Core.Low` answered `EPrim` with `XCrash "EPrim is not in the spike"`, which was
true at M1a and stopped being true here: `+` at an `Int` reaches C through
`Basics.addInt` now. It lowers to `geng_prim_i32_add`, a name in §X5's kernel
budget, and the spike's `geng_kernel.c` supplies the eight — the same
`uint32_t` round trip its `Basics_add_i_i` did, moved and renamed.

**The interesting half is the name.** `repTag` exists because `core` declared
`add : number -> number -> number`, so one Core name meant several C functions
and `Low` had to work out which from the call site's solved types — a `Derived`
note, and one of the spike's headline findings (X9). A primitive names its own
width: `i32_add` and `f64_add` are *different names in Core*. So for these eight
operations the derivation is gone, and `harness/spike/FINDING.txt` says so —
the "monomorphized by representation" note is still there, but it is `Utils.le`
and `Basics.fdiv` holding it up now, not `Basics.add`.

**And `spike/int-arith`'s divergence is deleted.** It answered `-2147483490` in
C and `2147483806` on `geng-hs`, for the same reason `accept/int-wrapping`
diverged; both sides wrap now. It is the second registered divergence this step
resolved and the only one outside the corpus.

### I11.5 · Three rules, and only one of them is new code

§I3 wrote down what "closed" would have to mean once `core` wrote the
instances. All three are in:

1. **`core` may write an instance for a closed class and no one else may.**
   `Canonicalize.Instance.checkNotClosed` took a package argument;
   `INSTANCE FOR A CLOSED CLASS` now says "only `gren/core` may declare an
   instance of it". **This is the one rule the gates do not check**, and §I10.7
   is why: a corpus source is third party, so `checkFirstParty` refuses it one
   line earlier and the closed-class rule is never reached. Refusing a
   *first-party* package that is not `core` would need a first-party package to
   write it in, and the only two are `core` and `node`.
2. **Membership stays a table**, which it does, and `Type.Class.members` is now
   that table written once — `admitsAtom` is a lookup in it.
3. **The table and the instances must agree.** `Canonicalize.Module` checks it
   at the end of canonicalizing any module that declares a closed class: every
   member needs an instance there, or `CLOSED CLASS WITHOUT AN INSTANCE`.
   Verified by deleting `instance Num Float` and watching `core` refuse to
   compile. The direction not checked is a member's absence — an instance
   whose head is not a member would have to be written in `core`, by someone
   reading the same list.

### I11.6 · What the gates said

- `run.py` — 275 case-runs, **34 known divergences** (was 38), 211 pass (was
  207). The four that resolved are `accept/int-wrapping` on the four fork
  targets; its `divergence.txt` is `stock-gren` alone now.
  `accept/inferred-constraint` and `accept/closed-class-constraint` were both
  rewritten — the first loses a row, the second loses a claim about what a
  closed constraint costs at run time.
- `core-golden.py` — 41 items, all regenerated. `Basics.add`, `.sub` and `.mul`
  left the linked programs' `missing` list, which is `ffi.md` F7's `Basics.js`
  row moving the way F7's `Bitwise.js` row moved at step 1. Binding counts rise
  by about eight per program: four `@prim` declarations and four instance
  methods per member.
- `fmt.py` — 82 sources parse, `--check` agrees, idempotent, and formatting
  changed no Core.
- `wire.py` — 98 modules, and `prim` went from **4 to 12** in the coverage
  report. `Expr.node` stays 16 of 21.
- `spike.py` — **7 programs, 7 pass**, up from 7 pass with one registered
  divergence; see §I11.4.
- `cache.py` 40, unmoved.
- `repl.py` — **0/20 agree, 20 known divergences** (was 4/20 and 8). Three
  session divergences were written or rewritten; see §I11.2.
- The fork's own suite: **330 examples** (was 326), 0 failures.
  `Type.ClassSpec` gained the membership list, `Core.LowerExpressionSpec`'s
  negate test now asks what the elaborator resolved.

### I11.7 · Next

§I8's step 3: `Integral`, `Fractional` and `Bits`, with A3's total division,
A6's `checked*` family and A7's negative exponent. `pow` is the loose end step 2
left — `classes.md` §1.2 puts `^` on `Num`, and it is the one operation there
with no primitive behind it, so it is still a top-level `Num a =>` function over
`Math.pow` and an `Int` result outside the 32-bit range still does not wrap.
`accept/pow-negative-exponent`, `accept/int-remainder-by-zero` and
`accept/int-mod-by-zero` are the three cases step 3 turns green.

Two things step 3 should carry from here:

- **`Type.Class.members` is where a new member goes**, and adding one without
  the instance is now a compile error in `Basics` rather than a puzzle later.
  Step 4 adds four.
- **A new class's methods want primitives that already have JavaScript**, and
  `Integral`'s do (`i32_div`, `i32_rem`) while `Bits`' shifts do not — A4's
  clamped count is written Geng over `i32_shl`, and `bitwiseCall`'s three
  remaining entries come out when it is.

---

## I12 · `Integral`, `Fractional` and `Bits` — **DONE, 2026-09-10 (D145, D146, D147)**

§I8's step 3, and the three corpus cases it promised are green:
`accept/int-remainder-by-zero`, `accept/int-mod-by-zero` and
`accept/pow-negative-exponent`. Two more were written because the work turned
them up — `accept/shift-count-saturates` and
`accept/random-is-the-documented-pcg` — and the second of those is the step's
real finding.

What landed:

| | |
|---|---|
| `class Integral` — `idiv` (`//`), `divFloor`, `remainderBy`, `modBy` | `Basics`, with `instance Integral Int` over `i32_div`/`i32_rem` |
| `class Fractional` — `fdiv` (`/`), `isNaN`, `isInfinite` | `Basics`, with `instance Fractional Float` over `f64_div`/`f64_isnan`/`f64_isinf` |
| `class Bits` — `and`, `or`, `xor`, `complement`, the three shifts | **`Bitwise`**, with `instance Bits Int`; D145 says why not `Basics` |
| `^` joins `Num` | `powInt` is A7; `powFloat` is one `Math.pow`, which A9 destines for fdlibm |
| A3's total division | the zero guard is Geng in `Basics`, once, in front of primitives whose precondition is a non-zero divisor |
| A4's clamped shift count | Geng in `Bitwise`, once, over `i32_shl`/`i32_shr`/`i32_ushr` |
| A11's `divFloor` and `modBy` | one `signsDisagree` helper, used by both |
| three tables deleted | `bitwiseCall` and `mathCall` entirely, `basicsCall`'s `fdiv`/`idiv` |
| `Type.Class` grows three constructors | and loses `reduce` and `entails` — D146 |

**What did *not* land, and it is A6's:** the `checked*` family. §I12.3.

### I12.1 · D145 · A closed class lives where its operators are, except `Bits`

`Num` is `Basics`'s because `+` is. So is `Integral`, because `//` is, and
`Fractional`, because `/` is: an infix declaration and the method it names have
to be in one module, and moving `//` out of `Basics` would move it out of every
program's namespace.

`Bits` has no operators at all — `arithmetic.md` A5 put the bitwise operations
in a class precisely so they would not need four copies, not so they would get
syntax — so the rule above says nothing about it, and the blunt fact decides:
**its methods are spelled `and`, `or` and `xor`, which are `Basics`'s names for
the `Bool` operations.** §G20 refuses a method and a top-level value of one name
in one module, so `Bits` is `Bitwise`'s. That is not a consolation prize: every
spelling users already write (`Bitwise.and`, `Bitwise.shiftLeftBy`) is unchanged,
and `Type.Class.fromDeclared` reading two homes instead of one cost four lines.

Three consequences worth having written down:

- **A shift count is an `Int`, not an `a`.** `shiftLeftBy : Int -> a -> a`. A
  count is not a quantity of the same kind as the value being shifted, and
  `Int64.shiftLeftBy` taking an `Int64` would make every call site convert a
  number that cannot exceed 64.
- **`remainderBy` and `modBy` left `Math` for `Basics`**, because a method lives
  in its class's module. That is where Elm has them and it puts each remainder
  beside the division it is the remainder of, which is A11's whole argument.
  `Math` keeps `round`, `floor`, `abs`, the constants and the trigonometry.
- **`abs` did not move, and is not a method.** §1.2 lists it on `Num`; it is
  already `(Num a, Ord a) => a -> a` in `Math` and already correct at every
  member, including A6's `abs minInt == minInt`. One body serving six types is
  better than six identical bodies, which is §I11's "a table that duplicates a
  rule should be the rule" read the other way. The one thing a method would buy
  is `f64_abs` at a `Float`, and that changes `abs -0.0` from `-0` to `0` — the
  IEEE answer, an improvement, and nobody's decision yet. Registered.

### I12.2 · D146 · A closed class does not entail another, and `reduce` was the cost of believing it did

`classes.md` §1.2 promised this for free:

> **Closed classes pay no superclass cost.** `Integral a` implies `Num a` and
> `Fractional a` implies `Num a`, but because membership is known by
> construction the solver needs no entailment rule for it — it is a table
> lookup, not inference.

**Half of that is right and the half that is wrong is the half D144 spent.** At a
*concrete* type it is exactly right: `7 // 2 + 1` discharges `Integral Int` and
`Num Int` by two lookups in `Type.Class.members`, with no entailment and no
inference. At a *rigid* variable there is no type to look up, and since D144 a
closed-class constraint binds a **witness** — so a `Num a` demand under
`f : Integral a => a -> a` needs a `Num` witness that nothing passed in.

So `Integral a` does not satisfy a demand for `Num a`, and a function wanting
both writes `(Num a, Integral a) =>`, exactly as §1.3 has `(Eq a, Ord a) =>` for
the open classes. This is §I11's lesson one turn further on: the no-witness
property was a fact about `Num` having no methods, and so was the no-superclass
property.

**What it deletes.** `Type.Class.reduce` dropped any class another one in the set
implied, and `entails` was the relation it asked. `entails` has been equality
since `Ord` left (§G29), and the comment above `union` said it was kept *because
D2's `Integral` and `Fractional` would need it* — a promise that comes due here
and is refused. Both are gone; `union` is `Set.union` and `entailedBy` is
`Set.isSubsetOf`. **A reduction that fired would have been a bug**, not a
simplification: dropping `Num` from `{Num, Integral}` drops the witness `+`
projects its method out of, which is §G43.3's and §I11.2's failure shape for a
third time.

### I12.3 · D147 · The `checked*` family cannot be on `Num`, and §G24.3 is why

`arithmetic.md` A6 puts twelve `Maybe`-returning siblings on `Num`, `Integral`
and `Bits`:

```
addChecked, subChecked, mulChecked, negateChecked, absChecked, powChecked,
divChecked, remainderByChecked, modByChecked,
shiftLeftByChecked, shiftRightByChecked, shiftRightZfByChecked
```

**Nine of them cannot be where A6 says.** `Num` and `Integral` are `Basics`'s by
D145, and **`Basics` cannot name `Maybe`**: `Maybe` imports `Basics`, so the
reverse import is a cycle. That is §G24.3 exactly — the rule that sent `inspect`
out of `Basics` into a module of its own because `inspect : a -> String` names
`String`. A6 was written before D121 and §G43 made that concrete, and it is a
premise this step spends rather than a gap to paper over. (`Bits`' three *could*
stay: `Bitwise` may import `Maybe`. Nine in one place and three in another is
worse than twelve in one.)

So the family is **deferred with its home as the open question**, and the
question is not only where but what:

- A class of its own, above `Maybe`, which means three more closed classes.
- `Maybe`'s type declaration moves into `Basics`, the way `Bool` and `Order`
  already live there, and A6 stands as written. Costs a migration — `Maybe` the
  module stops exposing its own type, the default-import list changes, and
  `Result` will want the same.
- **Plain generic functions, over `(Integral a, Ord a)` and `Bits a` rather than
  `Num`** — one implementation for all six widths instead of one body per
  member. `addChecked` is
  `(b > 0 && r < a) || (b < 0 && r > a)` and that predicate is correct for a
  signed *and* an unsigned two's-complement type, which is the shape A5 rejected
  per-module functions for not having. `Float` drops out of the family
  altogether on this reading, and should: a float does not wrap, it reaches
  `Infinity`, so `addChecked` at a `Float` is always `Just`.

Two facts for whoever takes it: four of the twelve (`negateChecked`,
`absChecked`, and the two right shifts) cannot be *tested* until step 4's
unsigned widths exist, and `mulChecked` needs **both** divisions checked —
`idiv r a /= b` alone answers `Just` for `minInt * -1`, where `idiv r b /= a`
catches it.

### I12.4 · A4's clamp and A10's unsigned result are one decision, and `core` was built on the wrong half

A4 says the shift count saturates. It says nothing about the *result*, and
`bitwise-primitives`' docstring had noticed: the three shifts stayed kernel calls
at step 1 because "A4's shift-count clamp and A10's unsigned result are decisions
D2 has not made yet".

The result is forced, and D2 forces it: `Bits Int`'s `shiftRightZfBy` returns an
`Int`, so a logical right shift yields the low 32 bits read as **signed**. For
every count from 1 up that is the same number as the unsigned reading — the top
bit is zero — so the whole of the change is at a count of `0`, where
`shiftRightZfBy 0` is the identity. The unsigned reading belongs to `UInt32`,
where A11 already says the two right shifts coincide, and that type is step 4's.

**`core`'s own `Random` was built on the other answer.** `Bitwise.shiftRightZfBy 0 x`
is stock Gren's conversion to an unsigned reading: `>>>` produces an unsigned
32-bit value and nothing stopped an `Int` from holding it. `Random` used it in
five places. Four were sign-agnostic — `xor`, `or` and a positive mask read the
same 32 bits either way — and two were not: `Random.int`'s remainder, and
`Random.float`'s `n0 > n1`, which swaps `nHi` and `nLo` for half of all pairs.
Both are written out in `Random` now, with a `Float` path for the unsigned
remainder that is exact below 2^53, and both go when `Random.Seed` becomes a
`UInt32` at `int64-migration.md` M5.

`Random.int 0 0xFFFFFFFF`, in `independentSeed`, is a second thing: a literal
outside `Int`'s range, waiting for the same day. D63's range check refuses it at
step 6.

**Reading that line is what found the second upstream report.** The bound is
fine in stock Gren, where an `Int` is a float64; what is not fine is that
`Random.int`'s power-of-two test is `Bitwise.and (range - 1) range == 0` and
`Bitwise.and` truncates both operands to int32, so at a `range` of 2^32 the test
and the mask it picks are answers about the truncation. `Random.int 0 0x100000000`
returns its lower bound on **every** draw, and `independentSeed`'s own call works
only because `-1 & 0` is `0` and a mask of `-1` is the identity.
`docs/upstream/core-random-int-truncates-above-2-32.md`, filed 2026-09-11 as
[core#147](https://github.com/gren-lang/core/issues/147). It is the first report in that directory with **no corpus
entry and no possibility of one**: its subject is a literal Geng refuses.

### I12.5 · The finding: stock Gren's `Random` is not the PCG it documents

The corpus case written to say "D2 did not move `Random`'s stream" **failed**,
and chasing it found a defect on the other side.

`peel` is PCG's RXS-M-XS and multiplies a 32-bit word by `277803737` modulo 2^32.
In stock Gren that `*` is a float64 multiply: the product reaches 2^59, the low
bits are gone before `>>> 22` reads them, and every product past 2^53 — all but
about one draw in 66 — comes out wrong. A6's wrapping `*` is `Math.imul`, which
keeps exactly those bits.

```
2000000001 * 277803737, low 32 bits
  exact                     3672205017
  stock Gren / float64      3672204992
```

So the fork's stream is the algorithm and stock's is an approximation of it. The
expected rows in `accept/random-is-the-documented-pcg` were computed from an
independent `BigInt` implementation of the same generator rather than from either
compiler, and three of them agree with the fork digit for digit.
`docs/upstream/core-random-multiply-loses-low-bits.md` is the report, filed
2026-09-11 as [core#146](https://github.com/gren-lang/core/issues/146).

Two lessons, and the first is about the corpus:

- **A case written to say "nothing changed" earns its keep even when nothing is
  expected to change**, because the answer to "why did it change" is sometimes a
  defect on the other side.
- `accept/int-wrapping` had held the fact since step 2 — `2147483647 * 2`
  diverging — and **nothing had asked what in `core` depended on the wrong
  answer.** A divergence is a question about the other side's callers, not only a
  row in a table.

### I12.6 · Two corpus costs, and which kind of case pays them

`int-remainder-by-zero` and `int-mod-by-zero` **lost their `stock-gren` column**
and are `requires: ["classes"]` now. `remainderBy` moved module, so stock cannot
compile the source at all, and a skipped target is not a divergence: the `NaN`
and the crash those cases recorded live in `docs/upstream/` and nothing in the
corpus exercises them any more.

`pow-negative-exponent` kept its column, and the difference is the whole lesson:
**it is written with an operator.** `^` is spelled the same in both languages
however its method moves; `Math.remainderBy` named a module that A11 emptied. So
for steps 4–6, which are the broad API migration: *write a case against an
operator where one exists*, and expect a module-qualified case to go dark the day
its function moves.

### I12.7 · What the gates said

- `run.py` — **285 case-runs, 231 pass, 22 known divergences, 32 skip** (was 275,
  211, 34, 30). Two cases arrived; the three A3/A7 ones turned green; two went
  from diverging-on-five-targets to skipped-on-one.
- `spike.py` — **7 programs, 7 pass.** `float-arith` forced `geng_prim_f64_div`
  and deleted `geng_kernel_Basics_fdiv_d_d`, which was the **last suffixed
  arithmetic name in the C kernel** — X5's budget is what makes that automatic
  rather than optional. `int-arith` grew A3's division terms and answers `322`,
  a number authored from the spec; it pulled in `i32_div`, `i32_rem` and
  `Bool`'s three at the `REnum` representation, which `signsDisagree` reaches.
- The fork's own suite: **342 examples** (was 330), 0 failures. `Type.ClassSpec`
  gained D146's two directions, the three membership tables and §0's
  `Fractional` default falling out of `admitsAtom` rather than being written.
- `core-golden.py` — **43 items** (was 41), all regenerated. **Twelve dependency
  modules changed digest out of 52**, and every one is explicable by a line of
  source: the six edited here, plus `Inspect`, `String` and
  `String.Parser.Advanced` for `Bitwise`/`isNaN`, and `FileSystem`,
  `FileSystem.FileHandle` and `Sqlite.Encode` for a single
  `Time.posixToMillis // 1000` each. Twelve is fewer than "`//` is everywhere"
  would predict, and the three `node` ones are the §G41.3 lesson working as
  intended: chase the line you did not predict rather than update the golden.
- `fmt.py` — **85 sources** (was 82), `--check` agrees, idempotent, and
  formatting changed no Core.
- `wire.py` — **101 modules** (was 98), 22 malformed files refused. `prim` in the
  coverage report went from **12 to 33**, which is the number worth watching
  rather than the node count: `EPrim` has been covered since step 1 and what
  grows now is how much of `Core.Prim`'s table a corpus program reaches.
- `cache.py` — **42 checks** (was 40), 0 failed.
- `repl.py` — 0/20 agree, 20 known divergences, unmoved from §I11.6. The session
  that prints `Random.initialSeed 7` prints the same seed it did: `initialSeed`'s
  state is positive, so dropping its `shiftRightZfBy 0` left the number alone.
- `spike.py` — see §I12.7's first bullet above.

**One harness lesson, learned the annoying way.** `cache.py` and `fmt.py` were
run at the same time and `cache.py` reported `derive-abstract` rebuilding five
modules it should have cached. Run alone it is green. The two share the
machine-wide package cache `$GREN_HOME` points at (D101), so concurrent gates can
invalidate each other's artifacts and the failure looks exactly like a cache bug.
**Run `cache.py` alone**, or give it a `GREN_HOME` of its own the way
`core-golden.py`'s `Runner` already does.

### I12.8 · Next

***Done 2026-09-10, §I13 (D148, D149, D150)*** — in half: the types, every
instance, and the conversions to and from `Int`. What the three bullets below
said to carry all came true, and one of them came true the other way round; see
§I13.1.

§I8's step 4: the four modules, their `@prim` declarations, their instances and
A10's conversion families. `Type.Class.members` is where each width goes and
`Canonicalize.Module` makes a width without an instance a compile error in
`Basics`, so the order inside the step is forced: the type, then the instance,
then the table.

Three things step 4 should carry:

- **`Generate.CoreJS.Prim` and the C kernel both refuse a width that has no
  Gren type**, by design (§I10.5), and that is now the only thing standing
  between `i64_add` and working code. The JavaScript is `BigInt.asIntN(64, …)`
  and the C is `int64_t`; neither is interesting, and the corpus cannot run
  either until `Int64` is a type.
- **`Bits`' and `Integral`'s widths arrive together or not at all.** A11 says
  the two pairings coincide on an unsigned type and both are exposed anyway, so
  `instance Integral UInt32` binds `divFloor` to `idiv`'s body and `modBy` to
  `remainderBy`'s. That redundancy is accepted; writing it is four lines.
- **A4's clamp is per-width.** `Bitwise`'s `32` is `Int`'s width and nothing in
  the class says so. `instance Bits Int64` needs `64`, which is the first time
  `minValue`/`maxValue`-shaped per-width constants matter, and §I8.2 already
  puts those in the four modules.

---

## I13 · The four types arrive — **DONE, 2026-09-10 (D148, D149, D150)**

§I8's step 4: `Int64`, `UInt32`, `UInt64` and `Float32` are Gren types, every
class instance §1.2 promises is written, and each width has a module holding its
bounds and its conversions to and from `Int`. `corpus/accept/sized-integer-widths`
is 56 rows of the three integer widths and `corpus/accept/float32-single-precision`
is 19 of the fourth.

What is *not* here is the rest of A10's table — the conversions between two
sized types, and the float-to-integer family — and §I13.8 says why that is the
line.

Three decisions, and the middle one is the one that was not in the plan.

### I13.1 · D148 · A closed class's instances live where the class does, and that is why four types are declared in `Basics`

**D148: the four types are declared in `Basics`, all six `Num` instances and all
four `Integral` ones are written there, `Bits`' four are written in `Bitwise`,
and the four modules named after the types hold no instance at all.**

§I8.2 decided four modules and said the *types* stay in `Basics` "because
`Num a` and the literal defaulting rule name them". That reason turns out to be
weaker than it looks — `Type.Class.members` holds a qualified name and would
just as happily hold `Int64.Int64` — and a stronger one was already in the
compiler:

> `Canonicalize.Module.checkClosedClassesCovered` checks that every member of a
> closed class **declared in this module** has an instance **in this module**.

That is `classes.md` §1.2's third rule as built at D144, and it is §G43.3's
lesson made mechanical: the membership table and `core`'s instances are two
statements of one fact, and the check is what stops them coming apart. It also
decides where the instances go, because `Basics` cannot import a module that
imports `Basics`. So `instance Num Int64` is `Basics`'s, its body needs
`i64_add`, and the `@prim` declarations follow it there.

The four modules are not empty and are not a fiction: they hold `minValue`,
`maxValue` and A10's conversion families, which is what §I8.2 said they were
for. What moved is only the instances.

**§I8.2's supporting example was wrong and is worth correcting.** It said
"`Int64` the module re-exposes `Int64` the type, which is what `String` does for
`String`". `String` does not do that — `String.gren` *declares* `type String`,
and so does `Char.gren`. There is no re-export of an imported type anywhere in
`core`, and the four modules do not need one: `Basics` is a default import
outside `core`, so `Int64` is in scope unqualified in every program without
`import Int64` being written at all. A width that had to be imported before it
could appear in a type annotation would be a width nobody used.

### I13.2 · D149 · A numeric literal takes its width from its type

**D149: `Core.Lower.Literal` is given the node's solved type, and a float
literal is `Fractional a => a` rather than `Float`.**

This was not in §I8's six steps and it is not optional. Until step 4 there were
two numeric types and both were JavaScript numbers, so a literal could be
lowered without asking what it was: `Core.Lower.Literal.int` took an `Int` and
returned `LIntLegacy`, full stop. The moment `Int64` is a member of `Num`, the
`1` in

```gren
count : Int64
count =
    1
```

has to be the JavaScript `1n`, and the old lowering emits `1`. On JavaScript
that is a `TypeError` at the first arithmetic — `Cannot mix BigInt and other
types` — which is loud. At `Float32` it would have been silent: the double `0.1`
sitting in a `Float32` is a different number from the binary32 nearest a tenth,
and nothing would have said so.

So both literal lowerings take the type. `Core.AST` already had the
constructors — `LInt64`, `LUInt32`, `LUInt64`, `LFloat32`, with wire codes, from
M1a — and this is what finally produces them; `harness/wire/COVERAGE.txt` went
from "4 of 9 encoded, 5 the corpus cannot reach" to "8 of 9". The one still at
zero is `LInt`, which is the flag day's (step 6).

**A `Float32` literal is rounded at compile time.** `realToFrac` from the
exactly-read `Double` to a `Float` is the round-to-nearest that
`Math.fround` would do, done once in the frontend. `0.1 : Float32` is the
binary32, and the corpus row that says so is `literal 0.1 = 0.10000000149011612`.

**The float literal's type is the other half, and it is a type-checker change.**
`Can.Float` was constrained to `Type.float` outright, which is what Elm does and
was right while there was one fractional type. `1.5 : Float32` has to be
writable, so a float literal is now a fresh variable constrained by
`Fractional` — and `classes.md` §0 already says what an unresolved one becomes:
"a defaultable variable becomes `Float` if `Fractional` is among its
constraints" is a sentence about exactly this variable, written a milestone
before the variable existed. `Fractional` alone rather than `{Num, Fractional}`,
because any arithmetic the literal takes part in unions `Num` in at the
operator, and D146 says the entailment may not be assumed anywhere else either.

Nothing in the REPL gate or the corpus moved for it: `1.5` was a `Float` and
still is, by defaulting rather than by fiat.

### I13.3 · The hole D149 leaves, and why it is registered rather than closed

**A literal whose type is still a *variable* has no width to read.** The body of

```gren
double : Num a => a -> a
double x =
    x + 1
```

is legal Gren, and the `1` in it is a JavaScript number at every member. There
is no honest answer available here: `classes.md` §0 closes an **ambiguous**
numeric variable and a rigid one is not ambiguous, and `Num` has no `fromInt`
method for a witness to carry the way Haskell's `fromInteger` does. So the `Int`
case is what such a literal gets, which is what it got before D149 and is wrong
at three of the six members.

**`core` has exactly one such function and it survives by an accident worth
naming.** `Math.abs : (Num a, Ord a) => a -> a` is `if n < 0 then -n else n`.
The `0` is a JavaScript number and the value may be a `BigInt`, and it works —
because JavaScript's `<` compares a BigInt to a number *numerically*, and `<`
is the only thing `abs` asks. `==` would not: `1n === 1` is `False`, and
`Eq Int64`'s method is `===`. The rule is that a polymorphic literal is
numerically right and representationally wrong, and JavaScript's `===` is where
that shows.

Registered in `docs/open-items.md`. The candidates are a `fromInt` method on
`Num` (correct, and it makes a literal at a rigid variable a witness projection
the elaborator has to be taught to insert), or refusing such a literal outright
(which costs `Math.abs` and every generic numeric helper a user might write).
Neither is step 4's, and step 5's suffixed literals do not touch it: a suffix
*pins* a width and this is about a literal that has none.

*The hole turned out to have a second half, and that half is decided:
**D157**, `classes.md` §0.3, 2026-09-12.* Ryu's port found that this is not only
the body of a function a user writes on purpose — an unannotated `let one = 1`
generalizes to `Num a => a` and lands in the same lowering, which is a line a
user writes without thinking and is a crash at four of the six widths
(`m1b-ryu.md` §Y13, §Y15.3). D157 stops a value binding generalizing a
constrained variable, so the use site fixes the width. It leaves the rigid case
above exactly as it is, and buys one thing for it: after D157 a widthless
literal can only come from an annotation somebody wrote.

*The rigid half is closed, 2026-09-13 — **D170**, built in `m1b-classes.md`
§G49.* The first candidate won: `Num` has `fromInt`, `Fractional` has
`fromFloat`, a literal at a variable is a method use `Type.Resolve` inserts, and
specialization folds it back into the literal. `Math.abs` stopped working by
accident and now gives IEEE's `abs -0.0`. The survey found that the rule above,
"a polymorphic literal is numerically right and representationally wrong", was
also true of a literal **pattern**, which `fromInt` cannot reach; that is D172,
a compile error. D157 is still unbuilt, and is what remains.

### I13.4 · D150 · A conversion lives in the sized type's module

**D150: every conversion is named for the direction it goes and lives in the
module of the non-default type — `Int64.fromInt` and `Int64.toInt`, not
`Int64.fromInt` and `Int.fromInt64`.**

A10 wrote the second spelling: "`Int64` alone carries `fromInt`, `fromUInt32`,
and the `Int` module carries `fromInt64`, `fromInt64Wrap`, `fromInt64Checked`".
There is no `Int` module and there is no `Float` module — those two types are
`Basics`'s, and `Basics` is imported unqualified by every program, so
`Basics.fromInt64` would put a bare `fromInt64` in everyone's namespace. The
choices were to invent two more modules or to name the direction, and naming the
direction is also *fewer names*: `Int64.toInt` and `Int.fromInt64` would have
been one function with two spellings.

A10's substance is unchanged and is what the modules implement:

| | | |
|---|---|---|
| lossless widening | `Int64.fromInt` | total and exact; one name |
| lossy narrowing | `Int64.toInt`, `.toIntWrap`, `.toIntChecked` | saturate, low bits, `Maybe` |
| lossy but total | `Int64.toFloat`, `UInt64.toFloat` | rounds to nearest, ties to even; no `*Wrap` sibling, because there is nothing for it to saturate at |

**The saturating name is the plain one and that is the whole point.** A
conversion that silently turns a large positive into a negative is the `Time` bug
class D2 exists to end, so a caller who wants the low bits says `Wrap` and reads
it in review.

`UInt32.toFloat` is the one composed conversion: `Core.Prim` has no `u32_to_f64`,
so it widens to `Int64` first. That is exact at 32 bits of magnitude by any
path, and the path through the widest integer is the one every backend already
has.

### I13.5 · The five representations, and what the generic `pow` cost

`Generate.CoreJS.Prim` is where the widths become JavaScript, and the table is
the whole of what that module knows that the rest of the compiler does not:

| type | JavaScript value | the wrap |
|---|---|---|
| `Int` | number | `x \| 0` |
| `UInt32` | number | `x >>> 0` |
| `Int64` | BigInt | `BigInt.asIntN(64, x)` |
| `UInt64` | BigInt | `BigInt.asUintN(64, x)` |
| `Float32` | number | `Math.fround(x)` |

The wrap is applied where the operation can leave the range and nowhere else:
`&`, `|`, `^`, `%` and `>>` on a BigInt cannot, and neither can `~` on a signed
one. A 64-bit shift widens its count with `BigInt(n)`, because A5 makes a shift
count an `Int` at every width and JavaScript refuses to mix the two in one
operator. `i64_ushr` is the one operation with no host instruction — BigInt has
no `>>>`, an arbitrary-precision integer having no top bit to shift into — so it
is the unsigned reinterpretation, a shift, and back.

**The measurement, and it changed the code.** A7's square-and-multiply is
written once for all four integer widths, as
`powIntegral : (Num a, Eq a, Ord a) => …`. The first version of it took no
division argument and used `//` and `remainderBy`, which are total and needed
none — and that put **`Integral Int` in the linked set of every program that
says `+`**, because a witness is one binding and `pow` is a field of it.
Measured on the smallest program in the corpus: **+8 bindings and +5 record
fields**, to reach a guard against a divisor of `2`.

Handing the raw `i32_div` and `i32_rem` in instead — their precondition is a
non-zero divisor and `two` is the only divisor they ever see — costs this:

| case | bindings | fields |
|---|---|---|
| `append-class` | 113 → 114 | 53 → 54 |
| `int-wrapping` | 105 → 106 | 50 → 51 |
| `closed-class-constraint` | 150 → 151 | 56 → 57 |
| `inferred-constraint` | 160 → 161 | 56 → 57 |
| `pow-negative-exponent` | 99 → **104** | 45 → **51** |

Every program pays one binding and one field: `$i$Num$Int$pow` splits out of the
witness record it is a field of, because its body takes a `Num a` witness and at
`Int` that witness is the record — a new recursive group,
`Basics.$i$Num$Int, Basics.$i$Num$Int$pow`. Only the program that actually uses
`^` pays the other four, and those are the `Eq Int` and `Ord Int` witness
*records* having to exist: a monomorphic `powInt` let the elaborator resolve
`eq` and `lt` to direct calls, and a generic one projects them out of a witness.

**The general rule, stated because it will come up again:** replacing a
monomorphic helper with a generic one converts resolved method calls into
witness projections, so the witness records it needs stop being droppable. That
is the price of one implementation instead of four, it is paid per class the
helper names, and it is worth checking which classes a helper *needs* before
reaching for the convenient one.

### I13.6 · The two corpus cases, and what they had to work around

`accept/sized-integer-widths` and `accept/float32-single-precision` are
`requires: ["classes", "sized-numeric-types"]` — a new feature name, because
stock Gren has no such types and cannot compile the source at all. That is a
**skip**, not a divergence: there is nothing for a divergence record to record.
It is the second time steps 4–6's shape has shown up in the corpus (§I12.6 was
the first), and it is the expected one: the API migration goes dark on stock by
construction.

**A rendering had to be written inside the case.** R5 pins `42i64` and `42u32`
and `inspect` does not have those rows yet — they land with the suffixed
literals at step 5, which is where §I9 already put them. So the case produces
decimal digits by repeated division at the width itself. That is not a
workaround so much as a second test: a wrong quotient shows up as a wrong digit
rather than as a hidden one, and `Int64.minValue` forced the recursion to run
over *non-positive* values, because `negate Int64.minValue` is
`Int64.minValue` again (A6) and a routine that starts by taking an absolute
value cannot print the one value most worth printing.

**`Float32`'s case is the same arithmetic twice.** `0.1 + 0.2` is
`0.30000000000000004` at 53 bits of significand and `0.30000001192092896` at 24.
A backend that stored a `Float32` as a double and never rounded would pass every
row with the `Float` answer, so the case is written to make that failure loud.

**Two bounds are written as expressions, and that is a frontend limit worth
recording.** `Int64.minValue` is `Bitwise.complement maxValue` and
`UInt64.maxValue` is `Bitwise.complement 0`, because `Can.Int` holds a machine
`Int`: `9223372036854775808` — one past `maxBound` — cannot be written down even
though its negation is a perfectly good `Int64`, and every `UInt64` above
`2^63 - 1` is out of reach the same way. D63's range check at step 6 has to
widen that field before a suffixed `18446744073709551615u64` can exist.
Registered.

### I13.7 · What the gates said

Eight gates, all green.

| gate | before | after |
|---|---|---|
| `run.py` | 285 case-runs, 22 divergences | **295**, 22 |
| `core-golden.py` | 43 items | **45** |
| `cache.py` | 42 checks | **44** |
| `fmt.py` | 85 sources | **86** |
| `wire.py` | 101 modules | **106** |
| `spike.py` | 7 of 7 | 7 of 7 |
| `repl.py` | 0/20 agree, 20 known | unchanged |
| the fork's suite | 342 examples | **345** |

Five `core-golden` link reports moved, and §I13.5 is the whole of why.
`deps.sha256` gained four modules and `Basics` and `Bitwise` changed hash.
`harness/wire/COVERAGE.txt` gained four literal constructors, and three stale
"no producer" reasons were deleted with them — `prim`, `wit_lam` and `wit_app`
have had producers since §I10 and §G26 and the report was still explaining their
absence.

`spike.py` did not move and could not have: §X10 keeps `core` off the C
backend, and no spike program names a width. The C kernel still has no
`geng_prim_i64_add`, **by design** — §X5 makes the kernel budget "only names the
linker reports as missing", so writing one before a spike program needs it would
fail the gate rather than pass it.

### I13.8 · Next

**Step 4 is not finished; A10's third shape and the sized-to-sized pairs are
left.** The line drawn here is that a width can be *entered and left from
`Int`*, which is a complete idea and is what `int64-migration.md` M5's table
actually needs — every signature in it crosses between `Int` and one sized type.
What is left is the twelve ordered pairs among the four integer types that do
not involve `Int`, and `truncate`/`round`/`floor`/`ceiling` at each of the four,
which are A10's float-to-integer family and want saturation and `NaN -> 0`
written once. Both are mechanical and both want a corpus case of their own.

Then step 5 (suffixed literals) and step 6 (the flag day). Three things to
carry:

- **R5's suffix rows are `Inspect`'s and they are step 5's**, with
  `accept/suffixed-literals`. They need a decimal rendering of a 64-bit value in
  `core`, which is also `String.fromInt64`'s, and the corpus case written here
  has a working one to read.
- **`Can.Int` holds a machine `Int`.** D63's range check has to widen it, or
  `18446744073709551615u64` cannot be parsed. §I13.6.
- **The C kernel and a spike program go together.** `i64_add` is `int64_t` and
  is not interesting; what makes it testable is a spike program that needs it,
  and §X5's budget makes writing the kernel function first a failure.

---

## I14 · Every conversion between two widths — **DONE, 2026-09-10 (D151)**

The rest of A10's sized-to-sized shape: the ordered pairs among `Int64`,
`UInt32` and `UInt64` that do not go through `Int`, and
`corpus/accept/sized-to-sized-conversions` is 42 rows of them. One decision,
one measurement, and no compiler change at all — every crossing these functions
need was already in `Core.Prim`'s table and already generated by
`Generate.CoreJS.Prim`, because C13 sized that table from the six types rather
than from what `core` had got round to using.

**§I13.8 said "the twelve ordered pairs" and there are six.** Four integer
types make twelve ordered pairs and six of them have `Int` on one end, which is
what §I13 built. The number that is right about twelve is a different one: the
six remaining pairs are **fourteen functions**, because two of them widen and
are exact and carry one name, and the other four lose something and carry A10's
three.

| pair | what is lost | names |
|---|---|---|
| `UInt32 → Int64` | nothing — 32 unsigned bits inside 63 signed | `Int64.fromUInt32` |
| `UInt32 → UInt64` | nothing | `UInt64.fromUInt32` |
| `Int64 → UInt32` | the sign *and* the top 32 bits | `UInt32.fromInt64`, `…Wrap`, `…Checked` |
| `UInt64 → UInt32` | the top 32 bits | `UInt32.fromUInt64`, `…Wrap`, `…Checked` |
| `Int64 → UInt64` | the sign | `UInt64.fromInt64`, `…Wrap`, `…Checked` |
| `UInt64 → Int64` | everything above `2^63 - 1` | `Int64.fromUInt64`, `…Wrap`, `…Checked` |

The last two are the same 64 bits read two ways, and neither type contains the
other: the top half of a `UInt64` has no signed reading and a negative `Int64`
has no unsigned one. So both are the lossy shape, and `*Wrap` at either of them
is a reinterpretation that moves no bit.

### I14.1 · D151 · A conversion lives in the module of the type it produces

**D151: a conversion lives in the module of its *target* and is named
`from<Source>` — unless the target is `Int` or `Float`, which have no module,
in which case it lives in the source's and is named `to<Target>`.**

D150 said "the module of the non-default type", which decides every pair with
`Int` or `Float` on one end and is silent about a pair with neither. Both ends
of `Int64 → UInt32` are non-default, and the choice was `UInt32.fromInt64`
against `Int64.toUInt32`. Three things decided it, and the first is that the
question had already been answered:

- **A10's own table spells it `UInt64.fromUInt32`** — written a milestone
  before any of these types existed, and D150 amended only the rows where the
  other end was `Int` or `Float`.
- **A saturating conversion saturates at the *target's* bounds, and those live
  in the target's module.** `UInt32.fromInt64` clamps at `UInt32.maxValue` from
  four lines away; `Int64.toUInt32` would have had to reach across a module for
  the two numbers that tell it where to stop. `Int64.toInt` is the same
  argument seen from the other side — it clamps at `2147483647` written as
  digits, because `Int` has no module to keep a bound in, which is exactly the
  condition the exception names.
- **It makes `from` the rule and `to` the exception**, and the exception has a
  one-clause reason rather than a convention to memorise: there is no module to
  put a `from` in. Every one of the fourteen functions here is a `from`.

**What it costs is discoverability, and each module pays it in prose.** A reader
holding a `UInt32` looks in `UInt32`, finds `toInt` and `toFloat`, and there is
no `toInt64` for them to find. So all three modules gained a `## From another
width` section that says which module the outbound conversions are in. That is
a worse outcome than having both spellings and a better one than having two
names for one function, which is the trade D150 already made.

### I14.2 · The finding: `core` gained fourteen functions and no primitive

**90 `@prim` declarations in `core` before this step and 90 after.** Not a
coincidence and not tuning — most of these six pairs were already built,
privately, because §I13's `Int` conversions at 64 bits *are* compositions of
them:

| was | is |
|---|---|
| `UInt32.widen`, `@prim("u32_to_i64")` | `Int64.fromUInt32` |
| `UInt64.reinterpretInt64`, `@prim("i64_as_u64")` | `UInt64.fromInt64Wrap` |
| `UInt64.narrowToUInt32`, `@prim("u64_to_u32")` | `UInt32.fromUInt64Wrap` |
| `UInt64.widenInt`, `@prim("i32_to_i64")` | deleted; it is `Int64.fromInt` |
| `UInt64.reinterpretUInt32`, `@prim("u32_as_i32")` | deleted; it is `UInt32.toIntWrap` |

Five private declarations become three public ones and two uses of functions
that already existed, and two primitives get their first use in `core` —
`u64_as_i64` and `u32_to_u64`, which are `Int64.fromUInt64Wrap` and
`UInt64.fromUInt32`. `UInt64.fromIntWrap` and `UInt64.toIntWrap` are the same
two lines they were with the private helper names replaced by table entries.

**The general shape, and it is the second time §I13.5's lesson has turned up
pointing the other way:** a table whose entries are the raw machine crossings
composes, so the surface that looks like a combinatorial explosion is mostly
naming. Only one of the fourteen is a composition that was not already written:
`UInt32.fromInt64Wrap` is `fromIntWrap (Int64.toIntWrap n)`, because
`Core.Prim` has no `i64_to_u32` — dropping to 32 bits and then reading them
unsigned is what "the low 32 bits, unsigned" means, and the two primitives that
say so exist.

### I14.3 · The corpus case, and the two values it cannot write down

`corpus/accept/sized-to-sized-conversions` puts all three names at the same
input wherever there are three, so that saturating and wrapping differ on the
page rather than in the documentation: `UInt32.fromInt64 Int64.maxValue` is
`4294967295` and `UInt32.fromInt64Wrap Int64.maxValue` is also `4294967295`,
while at `Int64.minValue` they are `0` and `0` — and at `-1` they are `0` and
`4294967295`, which is the row that shows what the two names are for.

**Neither boundary constant is written as digits, and the two reasons are
different limits.** `2^63 - 1` and `2^63` are what the `UInt64 → Int64` rows
turn on: one is the largest `UInt64` that is also an `Int64` and the other is
the smallest that is not. `9223372036854775808` is one past the machine `Int` a
literal is carried in and so has never been writable — §I13.6's limit.
`9223372036854775807` *is* writable, the Haskell parser reads it exactly, and
writing it would still have been a mistake, which is §I14.5 and is what the
`fmt` gate found. Both are `Bitwise` expressions at the width itself:
`UInt64.maxValue` shifted right once, and the complement of that.

The rows around them are then free to call the functions rather than the
constants, and two of them do the crossing twice:
`Int64.fromUInt64Wrap (UInt64.fromInt64Wrap Int64.minValue)` is
`Int64.minValue` again — a reinterpretation moves no bit in either direction —
while `Int64.fromUInt64` at the same input saturates to `9223372036854775807`
instead. D63's range check at step 6 still has to widen the field on both
sides.

### I14.4 · What the gates said

Eight gates. **No compiler changed**, so the fork's own suite is not in the
table: this step is `core` source, a corpus case and the documents.

| gate | before | after |
|---|---|---|
| `run.py` | 295 case-runs, 22 divergences | **300**, 22 |
| `core-golden.py` | 45 items | **46** |
| `cache.py` | 44 checks | **45** |
| `fmt.py` | 86 sources | **87** |
| `wire.py` | 106 modules | **107** |
| `spike.py` | 7 of 7 | 7 of 7 |
| `repl.py` | 0/20 agree, 20 known | unchanged |

**One link report moved and it moved the right way.** `sized-integer-widths`
went from **256 bindings to 254**: `UInt64.widenInt` and
`UInt64.reinterpretUInt32` were eta-expanded wrappers around primitives that
`Int64.fromInt` and `UInt32.toIntWrap` already wrapped, and both of those were
already in the program. Two bindings that were duplicates stopped existing.
`deps.sha256` changed for `Int64`, `UInt32` and `UInt64` and for nothing else.

`spike.py` did not move, for §I13.7's reason: §X10 keeps `core` off the C
backend and no spike program names a width.

### I14.5 · The gate found something, and it is D86's

**`fmt.py` failed on the first run of the new case, and the failure was real.**
The case had `9223372036854775807` written as digits, which is exactly
`maxBound :: Int` and which the Haskell parser reads exactly. `geng fmt` wrote
back **`9223372036854778000`**.

The chain is short. `Compiler.Parse.Number` — the second parser, which is Gren
source compiled to JavaScript — reads a decimal literal by chomping digits and
calling **`String.toInt`**, whose result is the *host* `Int`. That is a double
today, so the kernel's `total = 10 * total + (code - 0x30)` loses the low bits
once the running total passes `2^53`, and those roundings compound over the
digits that follow: the value it lands on is not even the nearest double to the
input, which is `2^63`. Then the formatter prints what it was given.

**So D86's two parsers disagree, above `2^53`, and the disagreement rewrites
the program.** That is worse than either half of it sounds. D86 says both
parsers must accept every source; they both accept this one and they mean
different numbers by it, and the one that is wrong is the one whose job is to
write the file back out. Nothing reports anything.

**It is not `gren-lang/core#134`**, which was checked before anything was
written down. That issue was the 24 exactly-representable values just below
`2^53`, was a missing pair of parentheses, is fixed, and said in its own text
that above `2^53 - 1` is out of scope because no correct `Int` answer exists
there. This is that out-of-scope range, and the fix is not in `String.toInt`:
while `Int` is the host's, there is nothing for it to return. **It is §I13.6's
`Can.Int` limit, in the second parser**, and it is lower — `2^53` rather than
`2^63 - 1` — and silent rather than impossible. Registered in
`docs/open-items.md` beside its Haskell-side twin.

**Step 5 cannot land without it.** A suffixed literal exists so that
`9223372036854775807i64` can be written down, and it has to mean one number in
both parsers. D63's range check at step 6 is already the step that rewrites this
code path on the Haskell side; the Gren side needs the same widening, and
`String.toInt` is not the thing to widen — the literal parser needs to carry the
digits, not a host number, the way `Can.Int` will have to.

**What the case does meanwhile.** It builds both boundary constants from
`Bitwise` at the width itself — `2^63 - 1` is `UInt64.maxValue` shifted right
once, which `accept/sized-integer-widths` already pins, and `2^63` is its
complement. That is the same move `Int64.minValue` and `UInt64.maxValue` make in
`core` for the Haskell-side limit, and it keeps the corpus from resting on a
number the two parsers disagree about. `core`'s own `Int64.maxValue` is still
the digits, and `fmt.py` does not format `core` — a `geng fmt` run over `core`
would mangle it today.

### I14.6 · Next

**A10's float-to-integer family is all that is left of step 4**: `truncate`,
`round`, `floor` and `ceiling` at each of the four integer widths, from `Float`
only, because A10 has a `Float32` widen first rather than doubling the surface.
Each saturates — `NaN -> 0`, `+Infinity -> maxValue`, `-Infinity -> minValue`,
and a finite value out of range at the nearer bound — and every primitive it
needs is in `Core.Prim` already: `FFloor`, `FCeil`, `FTrunc`, and
`F64ToI32Trunc`/`F64ToI64Trunc`, whose "finite and in range" precondition is
exactly what this family is the guard for. `round` is Geng over `floor`.

**It has a naming question D151 does not answer, and it should be answered
before the code is written.** D151 names the target's module, and at three of
the four widths that gives `Int64.round`, `UInt32.truncate` and so on. At `Int`
it gives nothing, because `Int` has no module — and the four already exist, as
`Math.round`, `Math.floor`, `Math.ceiling` and `Math.truncate`. So either the
family is `Math`'s at `Int` and the sized modules' at the other three, which is
a split with a reason (`Int` has no module) and an ugly look, or `Math`'s four
move and `Math` stops being where a Gren programmer looks for `round`. Neither
is obvious and both are cheap; what is not cheap is choosing in the middle of
writing sixteen functions.

Then step 5 (suffixed literals) and step 6 (the flag day), with §I14.5's
finding now sitting in front of step 5 rather than behind it.

---

## I15 · The float-to-integer family, and where `Int`'s four live — **DONE, 2026-09-11 (D152)**

The last of A10's table and the last of §I8's step 4: `round`, `floor`,
`ceiling` and `truncate` at each of the four integer widths, from `Float` only,
each **saturating** — above the target's maximum it is that maximum, below the
minimum it is that minimum, and a `NaN` is `0`.
`corpus/accept/float-to-integer` is 59 rows of it.

**Sixteen functions, one decision, and two things that had to be got right
before any of them were written.** The decision is where `Int`'s four live,
which §I14.6 registered and D152 answers. The two are that A2's `Ord Float` is
a *total* order, which decides what order the guards go in, and that
`floor (x + 0.5)` is the wrong `round`, which every language that has written
this function has found out the same way.

### I15.1 · D152 · `Int`'s four stay in `Math`, and the split is D151's exception rather than a new one

**D152: the float-to-integer family lives in the module of the integer type it
produces — `Int64.round`, `UInt32.floor`, `UInt64.truncate` — and at `Int` it
stays where Gren has always kept it, as `Math.round`, `Math.floor`,
`Math.ceiling` and `Math.truncate`.**

§I14.6 put it as a choice between a split with an ugly look and moving `Math`'s
four somewhere else, and the second option is the one that reads as uniform.
It is not, and the reason is that **the asymmetry has already been paid for.**
D150 puts a conversion in the module of the non-default type and D151 puts it
in the module of the type it produces; the *only* reason a `to<Target>` name
exists at all — `Int64.toInt`, `UInt32.toFloat` — is that `Int` and `Float`
have no module for a `from` to live in. `Math` is where the no-module side of
that rule already keeps things. Nothing about this family is a new exception;
it is the standing one, seen at a family whose names happen to be older than
the rule.

What the other option costs is concrete and the uniformity it buys is not.
`round` is in every program that has ever drawn a pixel or formatted a
percentage, `Math.round` is where it has been in every version of Gren and of
Elm before it, and moving it to a module named after a type would be the one
breaking change in D2's migration that buys a reader nothing —
`int64-migration.md`'s table is about values that should have been wider, and
this is not one of them.

**The shape of the answer is worth keeping, because it is the third time this
milestone has produced it.** A name lives where the type it is about lives;
`Int` has no module; so `Int`'s copy of anything lands wherever that thing
already was. §I13.4 got `Int64.toInt` this way and §I14.1 got `UInt32.fromInt64`
this way, and both times the alternative was a module that does not exist.

### I15.2 · Four functions, three implementations, and the band no signed width covers

Sixteen public functions, and three bodies:

| width | how | why |
|---|---|---|
| `Int` (`Math`) | the rounding primitive, then saturate, then `f64_to_i32_trunc` | the common case, and the reason `Core.Prim` carries that entry beside the 64-bit one |
| `Int64` | the rounding primitive, then saturate, then `f64_to_i64_trunc` | the widest signed type; nothing else to borrow from |
| `UInt32` | `UInt32.fromInt64` of `Int64`'s answer | every `UInt32` is an `Int64`, so the composition saturates twice and lands right both times |
| `UInt64` | `Int64`'s answer below `2^63`; above it, subtract `2^64` and reinterpret | the one range no signed width covers |

**`UInt64` is the interesting row and it needed no new primitive.** A10's family
at an unsigned 64-bit type has to reach values `f64_to_i64_trunc` cannot
produce, and `Core.Prim` has no `f64_to_u64_trunc` — C13 sized the table from
the machine crossings, and that is not one of them. It does not need to be:
**every double at or above `2^63` is already an integer**, because the spacing
up there is 2048, so all four roundings are the identity in that band and the
only thing left is the conversion. Subtracting `2^64` is exact for the same
reason — both are multiples of 2048 and the difference lands in `[-2^63, 0)` —
and reading those 64 bits back as unsigned is `UInt64.fromInt64Wrap`, which
§I14 already wrote. That is what wrapping means at this width.

It is §I14.2's lesson a third time. **A surface that looks combinatorial is
mostly naming, and the thing under it is a small table of machine crossings
that composes.** Sixteen functions, **nine `@prim` declarations naming five
table entries that already existed**, no new entry in `Core.Prim` and no
compiler change. `f64_floor`, `f64_ceil` and `f64_trunc` are declared twice —
once in `Math` and once in `Int64` — which is the same shape `f64_to_f32`
already had in `Float32` and `Basics`: a declaration names a table entry, and
two modules that need one both name it.

*The count itself: `grep -o '@prim(' core/src` gives **87 before this step and
96 after**. §I14.2 recorded 90 for the same moment and the recount says 87. The
claim it was making — that the sized-to-sized table added no primitive — does
not move, but the number is one to recompute rather than to carry, which is the
register's own rule about a measured list.*

**Where the duplication actually is:** `Math` and `Int64` each write the
rounding step out, because the step is width-independent and the narrowing
under it is not, and the only way to share it between two modules would be a
public `Float -> Float` rounding that A10 does not ask for and Gren has never
had. Two copies of six lines, each with a comment pointing at the other. The
other two widths borrow, which is what §I15.3's second half is about.

### I15.3 · The two things that had to be right first

**The `NaN` test has to come before the bounds tests, and A2 is why.**
`docs/arithmetic.md` A2 makes `Ord Float` a *total* order so that a `Float` can
be a `Dict` key, and the total order it picks puts a `NaN` **above** every
number. So `x >= 2147483648.0` is `True` for a `NaN`, and a conversion that
tests its bounds first answers `maxValue` for one — silently, at every width,
and on every backend, because the order is Geng source rather than the
machine's. A10 says a `NaN` is `0`. The guards are written `NaN` first and the
corpus case has the row at all four widths.

**This is the total order's first bill.** §G29.3 wrote it so that a
`Dict Float v` could not silently lose a key, and A2 costed it at four lines in
the kernel's equality. What it also does — and what nothing had had to notice
until something branched on a `Float`'s magnitude — is make every comparison
against a `NaN` *answer* rather than be false, which is the opposite of the
IEEE behaviour anyone writing a bounds check has in mind. The rule: **code that
branches on a `Float` says what it does with a `NaN` before it says anything
else.**

**`round` is not `floor (x + 0.5)`.** That spelling is wrong at exactly one
input, `0.49999999999999994`, the largest `Float` below a half: adding `0.5` to
it rounds *up* to exactly `1.0` in double precision, so the function answers `1`
where the nearest integer is `0`. `core` takes the difference *after* the floor
instead —

```gren
roundFloat x =
    let
        down =
            floorFloat x
    in
    if x - down < 0.5 then
        down

    else
        down + 1
```

— and that subtraction cannot round, because the fraction bits of
`x - floorFloat x` are a subset of the ones `x` already had. The non-finite
values fall through it unchanged by both branches: the difference is a `NaN`,
`NaN < 0.5` is `False` by the total order above, and adding one to a `NaN` or an
infinity is that value again. The corpus case has the `0.49999999999999994` row
at all four widths, which is the only way this stays fixed.

### I15.4 · The finding: `Math`'s four were a kernel call, and that was a hole in D2

`Math.round`, `Math.floor`, `Math.ceiling` and `Math.truncate` were one
`Gren.Kernel.Math` call each — `Math.round`, `Math.floor`, `Math.ceil` and
`Math.trunc` in JavaScript, unwrapped. **Which means that after §I13 made `Int`
32-bit, `Math.round 1.0e30` was a value typed `Int` holding `1e30`**, and
`Math.round (0 / 0)` was a value typed `Int` holding a `NaN`.

That is not a gap in this family's surface. It is a hole in D2's deliverable,
which §I8 states as *an `Int`-typed expression always holds an integer*, in the
four functions most likely to produce one from a measurement. No corpus case
caught it, because `int-wrapping` and the rest test arithmetic and these four
are conversions, and `stock-gren` cannot catch it either: on stock Gren an `Int`
is a double and `Math.round 1.0e30` is `1e30` there too, correctly.

**A hole the differential harness cannot see is a hole a decision has to name.**
D2's own text is what catches this one, not a target disagreeing with another
target, and it was found by reading the module this family had to be written
into rather than by any gate. The same reading turned up a second one and it is
registered rather than fixed: **`Math.maxSafeInteger` and `Math.minSafeInteger`
are `Int`** and are `±(2^53 - 1)`, which no 32-bit integer holds. They are about
a `Float`'s exact-integer range and have been mistyped since before D2; what
they should be is a decision (a `Float`? a `Float64` constants module, with
`m1b-ryu.md`'s other float constants?) and it belongs with step 6's flag day.

### I15.5 · The corpus case

`corpus/accept/float-to-integer`, 59 rows, in seven groups that are seven
questions. The sign (`round -1.5` is `-1`, not `-2`); the halfway input at all
four widths; `Int`'s two exact bounds, where `round 2147483647.5` and
`truncate 2147483647.5` part company and then meet again at the same number;
`Int64`, where **the upper bound is not a `Float`** — the nearest double to
`2^63 - 1` is `2^63`, so the last value that converts is `2^63 - 1024` and the
guard is `>=` against the power of two rather than `>` against `maxValue`;
`UInt32`, whose whole range is inside an `Int64`'s; `UInt64`'s band between
`2^63` and `2^64`; the three non-finite values at every width; and two rows
where a `Float32` widens first, one of which has already lost the value
(`16777217` is not a `Float32`) before any rounding happens.

**Every expectation was computed twice.** D68 asks for an authored expectation,
and the way to author one for a table this size is a second implementation:
the rows and `expected.txt` were generated from a small Python model of A10 —
`math.floor`/`ceil`/`trunc`, the tie rule written out, then the saturation —
and the case passed on its first run against the fork. Two implementations
written from the same paragraph agreeing on 59 boundary values is a different
kind of evidence from one implementation printing what it prints.

### I15.6 · What the gates said

Eight gates. **No compiler changed** — this step is `core` source, a corpus
case and the documents, so the fork's own suite is not in the table.

| gate | before | after |
|---|---|---|
| `run.py` | 300 case-runs, 22 divergences | **305**, 22 |
| `core-golden.py` | 46 items | **47** |
| `cache.py` | 45 checks | **46** |
| `fmt.py` | 87 sources | **88** |
| `wire.py` | 107 modules | **108** |
| `spike.py` | 7 of 7 | 7 of 7 |
| `repl.py` | 0/20 agree, 20 known | unchanged |

`deps.sha256` moved for `Math`, `Int64`, `UInt32` and `UInt64` and for nothing
else.

**And one link report moved, which is the measurement worth keeping.**
`accept/random-is-the-documented-pcg` is the only program in the corpus that
calls `Math.floor`, and it lost a kernel:

| | before | after |
|---|---|---|
| bindings | 167 | **170** |
| kernels | 15 | **14** |
| `missing` | 58 | **57** |

The new case's own report says the same thing from the other side: it calls
`Math.round`, `Math.floor`, `Math.ceiling` and `Math.truncate` twenty-six times
between them and links **14 kernels with no `Math` among them**.

`Math` left the PCG program's kernel list altogether and
`kernel gren-lang/kernel:Math.floor <- gren-lang/core:Math.floor` left its
`missing` list. **That is `ffi.md` F7's row again** — the same shape §I10
recorded when `Bitwise.and` became a `@prim` — and the price is three bindings.
They are exactly what `Math.floor` now reaches: `fromIntegralFloat`, and the
eta-expansions of `f64_floor` and `f64_to_i32_trunc`. Three bindings for a
kernel dependency, in the direction `portable-core.md` wants, at the function
that had been quietly holding a `Float` in an `Int`.

### I15.7 · Next

**Step 4 is done and step 5 is suffixed literals**, with §I14.5's finding still
in front of it rather than behind it: `Can.Int` holds a machine `Int` and
`Compiler.Parse.Number` silently stops at `2^53`, and `9223372036854775807i64`
has to mean one number in both parsers before a suffix is worth having. D63's
range check at step 6 is the same widening seen from the other end.

This family needed neither ceiling, and that is worth noticing rather than
being pleased about: **a float literal is carried as its text by both parsers**,
so `9223372036854775808.0` and `18446744073709551616.0` are written as digits
here where the integers at those magnitudes cannot be. The limit is in how a
*digit* literal is accumulated, not in what the frontend can represent.

Two things this step leaves behind:

- **`Math.maxSafeInteger` and `Math.minSafeInteger` are typed `Int`** and hold
  `±(2^53 - 1)` (§I15.4). Registered, not fixed: what they should be is a
  decision, and step 6 reads every `Int` literal in `core` anyway.
- **`Math.sqrt` and the trigonometry are still kernel calls** while `FSqrt` sits
  in `Core.Prim` unused. That is A9's fdlibm port and not this step's, but the
  four functions above it are no longer keeping the `Math` kernel alive on
  their own — after this, `Gren.Kernel.Math` is loaded for `sqrt`, the two
  logarithms, the seven trigonometric functions and the five constants:
  fifteen calls, of which the only two that answer an `Int` are the two
  mistyped ones above.

---

## I16 · Both parsers carry a literal exactly — **DONE, 2026-09-11 (D153)**

Step 5 is suffixed literals and **this is the thing standing in front of it**:
`9223372036854775807i64` has to mean one number in both of D86's frontends
before a suffix is worth writing, and until this section neither frontend could
be trusted with the digits. Two ceilings, one on each side:

- **`Can.Int` held a machine `Int`** (§I13.6), so `9223372036854775808` — one
  past `maxBound :: Int` — could not survive canonicalization even though its
  negation is an ordinary `Int64`, and no `UInt64` above `2^63 - 1` could be
  written at all.
- **`Compiler.Parse.Number` read a decimal literal with `String.toInt`**
  (§I14.5, `m1a-fmt.md` §F12), whose result is the host `Int` — a double — so
  the second parser was wrong above `2^53` and *silent* about it, and the
  formatter wrote the wrong number back into the file.

Both are gone. `18446744073709551615` is a `UInt64` written as digits,
`0xFFFFFFFFFFFFFFFF` is the same number written as a mask, and `geng fmt`
returns either of them unchanged.

### I16.1 · D153 · A parser does not decide what number a literal is

**D153: a numeric literal is carried at unbounded precision — an `Integer`
where the host has one and the source text where it does not — and the
narrowing to a width happens at the lowering, from the type.**

It is D149 read backwards. D149 says a literal takes its width from its solved
type; the corollary nobody had written down is that **nothing before the solver
may have picked a width already**, and both parsers had. The Haskell one picked
64 signed bits by accumulating into an `Int`; the Gren one picked 53 by
accumulating into a double.

The two halves carry different things and the reason is not symmetry for its
own sake:

- **Haskell has `Integer`**, so "as written" and "as a number" are the same
  thing there, and `Src.Int`, `Can.Int` and their pattern twins hold one. It is
  eighteen lines across nine files and fifteen of them are a type: the value was
  only ever *carried* between the parser and `Core.Lower.Literal`, which already
  narrowed with `fromIntegral` at the width the type gave, so widening the
  carrier is the whole change and GHC found every place it reached.
- **Gren has no bignum, and cannot get one from D2.** This is the part worth
  keeping: the four types D2 adds do not help, because **no single Gren type
  spans the literals Gren admits** — `Int64.minValue` is below every `UInt64`
  and `UInt64.maxValue` is above every `Int64`. There is no value for that
  parser to carry, so it carries the text, which is what its `FloatingPoint`
  case has always done and what `Gren.Float` does on the Haskell side.

So the rule reads the same on both sides even though the carriers differ: the
parser reports what was written, and the frontend that knows the type decides
what number it is.

### I16.2 · The formatter stopped doing arithmetic, and the comparison had to learn a distinction

`geng fmt` rendered an integer literal with `String.fromInt` and a hex literal
by reading its digits into a number and printing that number back in hex. Both
are now string operations:

| literal | was | is |
|---|---|---|
| `42` | `String.fromInt` of the parsed value | the text, as written |
| `0x001f` | `intToHex` of the parsed value | the written digits, upper-cased and unpadded |

**The hex case is the one with something in it.** Upper-casing and unpadding is
a *normalisation the formatter means to do* — it predates all of this — so
"print the text" was not available; what replaced the arithmetic is the same
normalisation done to the characters, which is exact at every width.
`intToHex`, the digit table it used to go through, is still there and is no
longer on the path a literal takes.

**And it broke the formatter's own check, which was the useful part.**
`Compiler.Ast.Compare` reparses the output and compares it to the input, and it
compared hex literals by their text the moment the text became what was
carried — so `0x001f` in and `0x1F` out was reported as a bug in the formatter,
by the formatter, on its own correct output. The fix says the distinction out
loud: **two literals are the same literal when their normalised forms agree**,
which for a decimal is the text and for a hex is `hexLiteral` of it. A
comparison that asks "is this the same number" without arithmetic is exactly
what was wanted, and the gate would not have found this — a corpus source is
already formatted, so no corpus source contains a `0x001f` for the formatter to
change. It was found by running `geng fmt` over a file written to have one.

### I16.3 · What it cost, in five checkouts

The widest change of the milestone so far, and the smallest per checkout:

| checkout | what moved |
|---|---|
| `gren-lang/compiler` | `Integer` in `Parse.Number`, `AST.Source`, `AST.Canonical`, `Optimize.DecisionTree`, `Nitpick.PatternMatches`, `Core.Lower.Literal` and two error reports; nine files, eighteen lines |
| `gren-lang/compiler-common` | `Number.Outcome` carries text; `AST.PInt` carries text; an operator's precedence reads its own back with `String.toInt` |
| `gilramir/gren-format-lib` | four renderers, `hexLiteral` rewritten over characters, and §I16.2's comparison |
| `gren-lang/core` | `UInt64.maxValue` is `18446744073709551615` and no longer `Bitwise.complement 0` |
| `geng-lang` | two corpus cases stop working around the ceilings |

**`gren-format-lib`'s own fixture suite could not check any of this, and that
is not this step's doing.** `tests/run-tests.sh` builds its test application
against *published* `gren-lang/core` with the *stock* compiler, and
`compiler-common` has been on the `geng` branch with class syntax in it since
§I10 — so the suite has failed to build since well before today, with the same
"PROBLEM BUILDING DEPENDENCIES" whether this step's changes are applied or
stashed. It was checked both ways rather than assumed. `harness/fmt.py` is what
covered the four renderers instead, which is the gate that matters here anyway:
it formats real corpus sources with the fork's own `app`. Registered in
`docs/open-items.md` — **and the fix is bigger than it first looked**: the test
application has six published dependencies besides `core`, and D131
(`m1b-classes.md` §G29.4) says a published package does not compile against the
rewritten `core`, so pointing it at the fork's is the start of a package-set
port and not a `gren.json` edit. The register carries the corrected estimate.

**`Parse.String` is the one place the narrowing had to be written by hand.** A
`\u{...}` escape reads its digits with the same `chompHex` a hex literal does,
and a code point is an `Int` everywhere downstream — so that call site converts,
and it is total because the bounds check above it has already rejected anything
above `0x10FFFF`.

### I16.4 · The negative boundary is still two wraps

`Int64.minValue` stays `Bitwise.complement maxValue` and the reason it stays
has changed. `9223372036854775808` reaches the lowering now, so
`-9223372036854775808` compiles — but it compiles to
`negate(-9223372036854775808n)`: the literal is one past the signed width's
top, `fromIntegral` wraps it to the bottom, and `negate` wraps it back. The
answer is right and the route is not, and `syntax.md` S5 already says what the
route should be — **the range check folds a directly enclosing `Negate` before
it decides** — which is D63's check at §I8 step 6. Until it is written, the
complement says what it means and the digits would be right by accident.

### I16.5 · What the gates said

Eight gates, and the one with something to say is `fmt.py`.

| gate | before | after |
|---|---|---|
| `run.py` | 305 case-runs, 22 divergences | 305, 22 |
| `core-golden.py` | 47 items | 47 |
| `cache.py` | 46 checks | 46 |
| `fmt.py` | 88 sources, **§F12 open** | 88 sources, **§F12 closed** |
| `wire.py` | 108 modules | 108 |
| `spike.py` | 7 of 7 | 7 of 7 |
| `repl.py` | 0/20 agree, 20 known | unchanged |
| the fork's suite | 345 examples | **358** |

Nothing observable moved, which is the point: no corpus program computes a
different answer, and the two corpus cases that were *working around* the
ceilings stopped working around them. `accept/sized-to-sized-conversions` writes
`9223372036854775807` and `9223372036854775808` as digits where it built them
out of `Bitwise` before, and `accept/sized-integer-widths` gained six rows —
two decimal literals at the magnitudes that were unwritable, and four hex ones
including `0xFFFFFFFFFFFFFFFF`, which are there for `fmt.py` rather than for
the arithmetic.

**Thirteen new examples in the fork's suite, in a new `Parse.NumberSpec`.** A
parser-level fact has nowhere else to live: §8.3 keeps every corpus case
third-party and a literal's *value* is observable only once it has a type and a
backend, so `9223372036854775808` being read exactly is tested where it is read.
The same argument `Parse.InstanceSpec` makes (§G41.2).

**And three link reports shrank, for a reason worth keeping.**

| case | bindings |
|---|---|
| `sized-to-sized-conversions` | 192 → **187** |
| `float-to-integer` | 224 → **222** |
| `sized-integer-widths` | 254 → **253** |

`UInt64.maxValue` stopped being `Bitwise.complement 0` and became the number,
so `complement` — and the `Bits` witness reaching it — left three programs that
were only ever calling it to name a constant. **A constant that has to be
computed is a dependency**: the workaround for a frontend limit had been
linking a method into every program that mentioned a `UInt64` bound.

### I16.6 · Next

**The suffix itself, which is the rest of step 5.** `42i64`, `42u32`, `42u64`
and `1.5f32`, in both parsers, typed monomorphically and exempt from
`classes.md` §0's defaulting, with R5's suffixed forms in `Inspect` and
`corpus/accept/suffixed-literals`. Nothing stands in front of it now: a suffix
is a width written on a literal, and the literal underneath it can hold every
value the four widths admit.

Two things to carry into it:

- **The suffix has to survive canonicalization**, the way §I5 says: `Src.Int`
  and `Can.Int` carry a value and a format today, and the width is a third
  thing they will have to carry, because `Core.Lower.Literal` is where it is
  spent and the solver is between the two.
- **Defaulting is the part with a decision in it.** `classes.md` §0 closes an
  ambiguous numeric variable at `Int`; a suffixed literal is not ambiguous and
  must not be closed, so the exemption is a property of the literal rather than
  of the type — which is the same shape as D149's registered hole, seen from
  the side where the answer is easy.

Then step 6, the flag day, which is where D63's range check lands — and with it
`syntax.md` S5's rule about a directly enclosing `Negate`, which §I16.4 is
waiting for.

---

## I17 · The suffix, surveyed — **PREPARATION, 2026-09-11**

The rest of §I8's step 5, written before the code the way `m1b-ryu.md` was, so
that the session doing it starts on code rather than on decisions. §I5 is the
one-paragraph version and was written before any of D2 existed; this is the
same subject measured against the compiler as it now stands.

**What has to exist when this is done**: `42i64`, `42u32`, `42u64` and `1.5f32`
are literals, in both of D86's parsers, typed monomorphically and untouched by
`classes.md` §0's defaulting (`syntax.md` S5); `inspect` renders R5's suffixed
forms; `corpus/accept/suffixed-literals` holds it; and `geng fmt` returns a
suffixed literal unchanged.

### I17.1 · What the four spellings do today, measured

One missing feature, four different errors, and the fourth is not an error
about numbers at all:

| source | today |
|---|---|
| `42i64` | `WEIRD NUMBER` — `chompInt`'s `isDirtyEnd` |
| `1.5f32` | `WEIRD NUMBER` — `chompFractionHelp`'s |
| `0xFFu32` | `WEIRD HEXIDECIMAL` — `stepHex` answering `-2` |
| `1.5e10f32` | **`NAMING ERROR: I cannot find a f32 variable`** |

**The last row is a live D86 disagreement and is worth the survey on its own.**
`chompExponentHelp` is the one exit from `Parse.Number` with **no**
`isDirtyEnd` check — it stops at the first non-digit and hands back what it
has — so the Haskell parser reads `1.5e10f32` as `1.5e10` applied to `f32` and
fails, if it fails at all, in the type checker: with an `f32 : Float` in scope
the error is `TOO MANY ARGS`. The second parser applies its "no letter may
follow a number" guard to every number uniformly, so it **refuses to parse the
file**: `geng fmt --check` on the same source says `FAILED TO PARSE — Not a
valid number`.

So one frontend accepts a source the other rejects. D86 says both must accept
every source; §F10 said they agree, §F12 found that they could mean different
numbers by the same one, and this is a third shape — they disagree about
whether a file *is* a program. It is latent only because nothing writes
`1.5e10f32`, and `fmt.py` sees corpus sources alone. **The suffix closes it by
making that source one token in both**, which also means this step changes what
that spelling means: today it is an application, afterwards it is a `Float32`.
Nothing in `core`, the corpus or the vendored packages writes it — checked.

### I17.2 · What has to carry a width, and where it is spent

The suffix is parsed at one end and spent at the other, and everything between
is carriage:

| stage | today | needs |
|---|---|---|
| `Parse.Number.Number` | `Int Integer IntFormat` / `Float EF.Float` | a suffix, at the four exits above |
| `AST.Source.Int` / `.PInt` / `.Float` | value + format | + the suffix |
| `AST.Canonical.Int` / `.PInt` / `.Float` | value | + the suffix |
| `Type.Constrain.Expression` | `mkFlexNumber`, a `Num` variable | the **concrete** type when suffixed |
| `Core.Lower.Literal.int` / `.float` | switches on `numericType tipe` | **nothing** |

**The lowering is already done and that is the shape of the whole change.**
`Core.Lower.Literal` reads the width from the type the solver gave the node
(D149, §I13), so a suffix that is spent as a *type constraint* arrives at the
lowering as an ordinary `Int64`-typed literal and the last stage needs no edit.
The suffix never has to reach Core; it has to reach the solver.

**`classes.md` §0's exemption is free, for the same reason.** `Type.Solve`'s
`defaultAmbiguous` acts on a `FlexSuper` variable — one carrying classes — and
a suffixed literal has no variable at all, only a `CEqual` against a concrete
type. So "exempt from defaulting" is not a rule to write; it is what being
monomorphic already means. S5's sentence describes the consequence rather than
imposing anything.

### I17.3 · Two holes the survey found, and neither is the suffix's

**No literal pattern matches any of D2's four types, measured.**
`Type.Constrain.Pattern` constrains `Can.PInt` to `T.int` outright, where the
expression case makes a `Num` variable. So

```gren
classify : Int64 -> String
classify n =
    when n is
        42 -> "forty-two"
        _ -> "other"
```

is `TYPE MISMATCH — The first pattern is trying to match integers: Int. But the
expression between when and is is: Int64`. That is a hole §I13 left and nothing
registered; it is not caused by the suffix and it is not fixed by one unless
the suffix is the *only* way to write such a pattern, which is question **Q1**.

**`Inspect` has no instance for `Int64`, `UInt32`, `UInt64` or `Float32`.**
§G43 wrote `Inspect` and §G44 gave `core`'s own transparent types instances;
§I13 added four types after both, and nothing went back. So `inspect` at any of
D2's four widths is `NO INSTANCE` today, and **R5's four suffixed rows have
nothing to attach to** — the rendering half of step 5 is *writing the four
instances*, not adding a suffix to four existing ones.

Three of them want a decimal rendering of a 64-bit value in `core`, which is
`String.fromInt64`'s job too and which `corpus/accept/sized-integer-widths`
already has a working copy of to read (§I13.8 said so).

**The fourth cannot be written correctly yet.** `core` has
`String.fromFloat : Float -> String` and nothing for a `Float32`, and R5's
`1.5f32` means the shortest digits that round-trip *as a single* — which is
not what the double's shortest digits give: a `Float32` holding `0.1` renders
as `0.10000000149011612` through the only function there is. That is Ryu's
single-precision variant, and `m1b-ryu.md` does not cover it either. Question
**Q4**.

*(`m1b-ryu.md` §Y5's "`Int64`, `UInt32`, `UInt64` and `Float32` do not exist in
`core`" is stale as of §I13 and should be read as history when that work
starts.)*

### I17.4 · The questions to answer before the code

**Q1 — does a suffix belong in a pattern, and what happens to a bare one
there?** §I17.3's hole has to be answered either way, and the two answers are a
different language. *Recommendation: a literal pattern takes its width from the
scrutinee the way a literal expression takes it from its type, and a suffix
pins it where a reader wants it said.* The argument is consistency — `42` means
an `Int64` on the right of a `when` and should not mean something else on the
left — and the cost is small because a `when` has one scrutinee type, so the
width is known without inference. The alternative, suffix-only patterns, makes
`42i64 ->` the only spelling and leaves `42 ->` meaning `Int` beside it, which
is the sort of rule nobody remembers.

**Q2 — does the range check for suffixed literals land now or at step 6?** S5
says `3000000000u32` is an error and D63's check is step 6's.
*Recommendation: step 6, whole, and not a suffixed-literal special case now.*
Splitting it gives a state where `3000000000u32` is an error and
`3000000000 : UInt32` silently wraps, which is worse than either end: the
suffix would look like the thing that causes the check rather than a thing the
check also covers. The lowering already knows the width for both.

**Q3 — is `0xFFu32` legal?** *Recommendation: yes.* A hex literal is how a bit
pattern is written and the sized types are the types for bit patterns, so the
combination is the one people actually want; the suffix attaches to the
literal, not to the base. It costs one more exit in `stepHex`.

**Q4 — does `Inspect Float32` land with step 5 or with Ryu?**
*Recommendation: with Ryu, registered.* Three integer instances and
`accept/suffixed-literals` can land now; a `Float32` instance written over
`String.fromFloat` would pin a **wrong** rendering into a corpus case, and R5's
whole point is that the format is pinned. Ryu is the next task after D2 and
its port is where a single-precision shortest-digit routine belongs.

**Q5 — are `i32` and `f64` accepted as redundant suffixes?** *No, and this is
S5 rather than a decision*: "`Int` and `Float` literals stay bare". Recorded
here only because it is the first question anyone asks.

### I17.5 · The obligations

- **`corpus/accept/suffixed-literals`** — the four suffixes, at a value each
  width can hold and at one it cannot once Q2's check exists; a suffixed
  literal in an annotated and an unannotated position; and the `1.5e10f32` row,
  which is §I17.1's disagreement written down.
- **`fmt.py`** is the gate for the second parser, and it needs a corpus source
  with each suffix in it, already formatted.
- **The fork's own suite** takes the parser-level half, as `Parse.NumberSpec`
  now does for §I16: which spellings are one token and which are two.
- **`accept/inspect-format`** grows R5's four rows when the instances exist —
  three of them, per Q4.
- **No Core change is expected**, so `wire.py` and `core-golden.py` should move
  only by the corpus case. If Core moves, something has been misunderstood.

---

## I18 · The suffix — **DONE, 2026-09-11 (D154)**

§I8's step 5 is finished. `42i64`, `42u32`, `42u64` and `1.5f32` are literals in
both of D86's parsers, typed monomorphically, untouched by `classes.md` §0's
defaulting; a literal **pattern** takes its width from the scrutinee and a
suffix pins it there too; `inspect` renders R5's suffixed forms at three of the
four widths (the fourth a day later, `m1b-ryu.md` §Y14);
`corpus/accept/suffixed-literals` holds 28 rows of it and
`geng fmt` returns every one of them unchanged.

§I17 surveyed this before it was written and was right about the shape: the
suffix reaches the **solver** and never reaches Core, and `classes.md` §0's
exemption needed no code. It was wrong about one thing, and the thing it was
wrong about is the section below that cost the most — §I17.5 ended "if Core
moves, something has been misunderstood", and Core moved in seven recorded
cases and four `core` modules that have nothing to do with the suffix.

### I18.1 · D154 · A suffix is a type ascription written on the literal

> **A numeric literal's suffix names the type the literal has. It is accepted
> wherever the corresponding annotation would be, on whatever the literal is
> written as, and the type checker rather than the grammar decides whether the
> combination means anything.**

Three things fall out of it, and none of them is a separate rule:

- **`42f32` is a `Float32`**, because `42 : Float` has typed since Gren had
  floats. A float literal is not required to have a decimal point in it and a
  suffix does not add that requirement.
- **`1.5i64` parses**, and is then the ordinary `TYPE MISMATCH` that
  `1.5 : Int64` is. This is the part that earns the decision: D86 asks that two
  independently written parsers accept the same set of sources, and the cheapest
  way to keep that true is to give them a grammar with **no type knowledge in
  it at all**. A parse-level rejection of `1.5i64` would have been one more
  place the two could drift, and four such places have been found already.
- **`0xFFu32` is legal** (§I17.4's Q3) and **`0xFFf32` is not a `Float32`** —
  it is the hex number `0xFFF32`, because `f`, `3` and `2` are hex digits and
  the digits are eaten before any suffix could be looked for. Both parsers
  arrive there independently: the Haskell one because `stepHex` is asked
  whether a suffix starts here and `f32` is excluded from the answer, the Gren
  one because `hexDigits` chomps greedily and there is nothing left. A
  `Float32` from a bit pattern is C13's `f32_from_bits`, which is what it is
  for.

`i32` and `f64` do not exist, and that is `syntax.md` S5 rather than a decision
here: "`Int` and `Float` literals stay bare".

### I18.2 · Q1 · A literal pattern takes its width from the scrutinee — and the backend was wrong underneath it

The answer is the recommended one: `42` on the left of a `when` means what `42`
on the right of it means, and a suffix pins it where a reader wants it said.
The type-checking half is one `mkFlexNumber`: `Type.Constrain.Pattern`
constrains a bare literal pattern against a fresh `Num` variable where it used
to write `T.int` outright, which is exactly what `Type.Constrain.Expression`
has always done for `Can.Int`.

**Underneath it was a second bug, and the first one had been hiding it.**
`Generate.CoreJS.Expression.patternLiteral` turned every integer literal into a
JavaScript number:

```haskell
Core.LInt64 n -> JS.Int (fromIntegral n)
Core.LUInt64 n -> JS.Int (fromIntegral n)
```

D74 makes an `Int64` a `BigInt` at run time and `42n === 42` is `false`, so the
first version of `corpus/accept/suffixed-literals` compiled cleanly and matched
nothing: `classify 42i64` answered `"other"`, and so did `classify 7i64`.
`mask 18446744073709551615u64` compared against `-1`, which is what
`fromIntegral` at an `Int32` makes of that number.

That is worth keeping as a shape rather than as a fix. **A frontend restriction
can be load-bearing for a backend defect**: no program could write an `Int64`
literal pattern, so nothing had ever asked the backend to emit one, so the
wrong answer sat in a five-line function that reads correctly until you know
what `LInt64` is. §I17.3 found the restriction and called it "a hole §I13 left
and nothing registered"; the hole was two deep. When a constraint is lifted,
the thing to look for is not what the constraint was protecting against — it is
what the constraint was **preventing anyone from testing**.

The lowering needed nothing: `Core.Lower.Expression` already passes the
scrutinee's type to `Literal.int`, so a pattern's width has been read from the
type since §I13. Only the JavaScript at the very end had its own opinion.

### I18.3 · What had to carry a width, measured against §I17.2's table

| stage | what it took |
|---|---|
| `Parse.Number` | a `Maybe Gren.Number.Suffix` at every exit, and one `endOfNumber` where four different end-of-literal checks used to be |
| `AST.Source.Int` / `.PInt` / `.Float` | one more field |
| `AST.Canonical.Int` / `.PInt` / `.Float` | one more field |
| `Type.Constrain.Expression` | `CEqual` against the concrete type instead of a `Num` variable |
| `Type.Constrain.Pattern` | §I18.2 |
| `Core.Lower.Literal` | **nothing**, as predicted |
| `Type.Solve.defaultAmbiguous` | **nothing**, as predicted |

The two "nothing"s are the survey's payoff and both held exactly. A suffixed
literal has no type variable, so there is nothing for defaulting to act on;
`classes.md` §0's "exempt from defaulting" is a description of monomorphism and
not a rule anybody has to implement.

`Gren.Number` is a new module beside `Gren.Int` and `Gren.Float` holding the
four-constructor `Suffix` and the `Basics` name each one denotes. `core` gains
`String.fromInt64`, `String.fromUInt32` and `String.fromUInt64`, which are the
decimal digits by repeated division at the width itself — `String.fromInt` is
JavaScript's `String(x)` and none of the three fits in an `Int`.

### I18.4 · The finding: an integer literal at a float type was a legacy `Int` in the IR

`Core.Lower.Literal.int` switched on the literal's solved type and named three
of the six numeric types:

```haskell
Just name
  | name == Name.int64 -> Core.LInt64 ...
  | name == Name.uint32 -> Core.LUInt32 ...
  | name == Name.uint64 -> Core.LUInt64 ...
_ -> Core.LIntLegacy (toInteger n)
```

`Float` and `Float32` fell through the bottom. So

```gren
one : Float32
one =
    1
```

lowered to `1int` — a pre-D2 `Int` sitting in a `Float32`-typed binding — and
`corpus/accept/float32-single-precision`'s golden had said so since §I13
without anyone reading it that way. **It is invisible on JavaScript**, where
both are a double, which is why every observable gate was green over it; C13's
backend has an `f64` and an `i32` and they are not the same machine value.

Adding the two rows moved **seven recorded cases** and **four `core` module
hashes** (`inspect-format` and `core`'s `String` and `Inspect` moved too, for
§I18.5's reason rather than this one):

| what moved | why |
|---|---|
| `float32-single-precision`, `float-eq-total`, `float-nan-dict-key`, `float-to-integer` | `0`, `1`, `3`, `10` written at a float type |
| `concurrent-cancel-waits`, `task-race` | `5000 : Float` — a millisecond delay |
| `random-is-the-documented-pcg` | `Random.float 0 1` — the two bounds of a range |
| `inspect-format` | §I18.5's rows, not this |
| `core`'s `Int64`, `Math`, `Random`, `Time` | `Int64.roundFloat`'s `down + 1`, `Math.degrees`'s `/ 180`, `Random.unsignedToFloat`'s `+ 4294967296`, and every `Time.flooredDiv` call site — `1000`, `60000`, `60 * 24` — whose second argument is a `Float` |
| `core`'s `String`, `Inspect` | §I18.5's new functions |

This is what §I17.5's last obligation was for, and it is the reason to write
one. The obligation said Core should not move and that if it did, something had
been misunderstood; Core moved, and what had been misunderstood was not the
suffix but a two-row gap in the table beneath it that had been there since step
4. **A golden is worth most when it moves for a reason the person who wrote the
prediction did not have.**

`42f32` is what made it visible. There was no reason to lower an integer
literal at `Float32` correctly until a spelling existed that made the
combination ordinary rather than accidental.

### I18.5 · Three `Inspect` instances, and the fourth that is not written

Q4's answer is the recommended one: `Inspect Float32` lands with Ryu.

`Inspect Int64`, `Inspect UInt32` and `Inspect UInt64` are three one-liners over
§I18.3's `String` functions with R5's suffix appended, and
`corpus/accept/inspect-format` grows the three rows R5's scalar table asks for.
`inspect 42i64` is `"42i64"` and that string is a program, which is what S5 and
R5 agreeing buys: `inspect (parse s) == s` now holds for every numeric literal
and not only for floats.

`Float32` has none, and writing one would have been the mistake. R5's `1.5f32`
means the shortest digits that round-trip **as a single**, `core` has no
function that produces them, and `String.fromFloat` produces the double's:
`0.1 : Float32` would have rendered as `0.10000000149011612f32` and a corpus
case would have pinned it. The `f32` rows of `accept/suffixed-literals` go
through `Float32.toFloat` and say so.

*(Written the next day, in `m1b-ryu.md` §Y14: `String.fromFloat32` is Ryu at 24
bits of mantissa, the instance is over it, and those `f32` rows read back
through `inspect` now. One of them still goes through `Float32.toFloat`, because
the narrowing is what that row is for and `inspect 0.1f32` is `0.1f32`.)*

**The three instances are not free the way a derived one is.** §G42.2 measured
that a derived instance costs module Core and not a program, because a dead
instance is dropped before the backend. These are *called*:
`link/inspect-format.txt` went from **178 bindings to 226**, 27% more, because
three `inspect` calls pull in three digit loops, three `toInt` conversions and
their closure. Every other case's link report is byte-identical. That is §Y10's
lesson at a different class — `String.fromFloat` grew its callers by a quarter
the same way — and the rule that covers both is: *a dead instance is free, a
called one is a dependency.*

### I18.6 · D86's third shape is closed, and one spelling changed meaning

§I17.1 measured a live disagreement: `chompExponentHelp` was the one exit in
`Parse.Number` with no end-of-number check, so the Haskell parser read
`1.5e10f32` as `1.5e10` applied to a variable named `f32` while the second
parser refused the file. Every exit now goes through one `endOfNumber`, which
reads an optional suffix and then asks `isDirtyEnd` the question the other
three exits were already asking. `1.5e10f32` is one token in both.

**It also makes `1.5e10x` a syntax error**, where it used to be an application
of `1.5e10` to `x`. Nothing in `core`, the corpus or the vendored packages
writes that shape — checked — and the second parser has rejected it all along,
so this is the two grammars converging rather than one of them narrowing. It is
recorded because it is the one thing in this step that takes a program away.

`accept/suffixed-literals` carries the `1.5e10f32` row, and `fmt.py` runs the
whole case through the second parser, so the agreement is now held by a gate
rather than by a measurement in a document.

### I18.7 · S5's own example of the range rule is inside the range

`syntax.md` S5 says, of suffixed literals: "The suffix does not change the
range rule: `3000000000u32` is an error."

`3000000000` is less than `4294967295`. It is a perfectly good `UInt32` and
nothing about it is an error. The rule is right and the example is not; the
example has been corrected to `5000000000u32` in `syntax.md`, with a note
saying what happened.

It is worth a subsection because of *when* it was caught: not when S5 was
written, not when §I17 surveyed the suffix and quoted the sentence, but when
`corpus/accept/suffixed-literals` needed a row for the value a width cannot
hold and the obvious candidate turned out to fit. **A specification sentence is
checked by trying to write the test for it**, and nothing else in this project
checks one.

The range check itself is Q2's answer and stays whole at step 6: today
`5000000000u32` wraps to `705032704` rather than failing, exactly as
`3000000000 : Int` does, and splitting D63 so that the suffixed spelling alone
were checked would make the suffix look like the thing that causes the check.
The accept case therefore holds only values its widths admit, and the
out-of-range spellings are registered for step 6 as a reject case.

### I18.8 · What the gates said

All eight green. Counts recomputed rather than quoted, because they move with
every corpus case:

| gate | |
|---|---|
| `harness/run.py` | **310 case-runs** — 251 pass, 22 known divergences, 37 skips. No new divergence: `accept/suffixed-literals` is a `sized-numeric-types` skip on `stock-gren` and green on all four fork targets |
| `harness/core-golden.py` | **48 items**, ten of them rewritten — seven for §I18.4, `inspect-format` for §I18.5's rows, `suffixed-literals` as a new item, and `deps.sha256` |
| `harness/fmt.py` | **89 sources**, "formatting changed no Core". The new case is a corpus source, so the second parser reads every suffix on every gate run |
| `harness/cache.py` | 47 checks |
| `harness/wire.py` | **109 distinct modules**, one more than before |
| `harness/spike.py` | 7 of 7 |
| `harness/repl.py` | 20 comparisons, all 20 the known `classes.md` §0 divergence — unchanged |
| the fork's own suite | **370 examples**, 25 of them `Parse.NumberSpec`'s, which was 13 |

Two of the reports moved in a way worth reading rather than accepting:

- **`harness/wire/COVERAGE.txt`'s literal census.** `int_legacy` fell by 39,
  from 1077 to 1038, and `f64` rose by 39 and `f32` by 10. The three numbers do
  not decompose cleanly — the new corpus case contributes float literals of its
  own — but the fall is §I18.4 and nothing else touches `int_legacy`. The exact
  count of literals that changed kind *in the corpus's own modules* is in the
  golden diff: **26**. The `?` row is unchanged: `i32` is still 0 and still
  waits for step 6.
- **`harness/spike/FINDING.txt` lost a witness.** Its one *absent* entry —
  "the width of an integer literal", the thing `Core` cannot say and D2's flag
  day removes — was found by seven spike programs and is now found by six:
  `float-arith` is gone from the list, because its literals were at a `Float`
  and are `f64` now, so `Core.Low` no longer has to take a width from the type
  for them. The finding is the same finding with one fewer witness, which is
  what a partial fix looks like from a report that counts rather than
  asserts.

### I18.9 · Next

**Step 6, the flag day**, and D2's last step:

- `Core.AST.LIntLegacy` deleted, with a compiler error at each of its sites —
  which is what it was made a separate constructor for (§I1);
- **D63's range check** on, at every width, folding a directly enclosing
  `Negate` first (`syntax.md` S5), which is what `-9223372036854775808` is
  waiting for (§I16.4) and what makes `Int64.minValue` stop being spelled with
  `Bitwise.complement`;
- `Time.Posix`, `Random.Seed` and `node`'s four signatures migrated to `Int64`.

And two things this step leaves for whoever does it:

- **`corpus/reject/literal-out-of-range` is step 6's**, one row per width, plus
  the `-9223372036854775808` row that has to *pass*. §I18.7 is why it is not
  here.
- **`Inspect Float32` is Ryu's**, registered rather than written (§I18.5).

---

## I19 · The migration — **DONE, 2026-09-11**

The first half of §I8's step 6: the dozen signatures `int64-migration.md` M5
moves, done before the range check goes on, because the range check would
otherwise fail on `core`'s own timestamps.

| what | was | is |
|---|---|---|
| `Time.Posix` and its two conversions | `Int` | **`Int64`** milliseconds (M3) |
| `Time.Duration` and eleven functions | — | **new** (M3) |
| `Random.Seed`, `peel`, `initialSeed` | `Int` | **`UInt32`** (M4) |
| `FileSystem.Metadata.byteSize`, `.blocks` | `Int` | **`Int64`** |
| `FileSystem.truncateFile`, `FileHandle.truncate` | `Int` | **`Int64`** |
| `FileHandle.readFromOffset`'s offset, `writeFromOffset`'s | `Int` | **`Int64`** |
| `Sqlite.ExecutionSummary.lastInsertRowid` | `Int` | **`Int64`** |
| `Math.maxSafeInteger`, `.minSafeInteger` | `Int` | **`Float`** |

Three corpus cases land with it — `accept/time-past-2-to-the-31`,
`accept/duration-arithmetic` and a seventh row on
`accept/random-is-the-documented-pcg` — and they are M6's obligations minus
`accept/file-size-past-2^31`, which wants a file larger than 2 GB and is an
effectful case the corpus has no shape for.

### I19.1 · `Random` lost three functions and gained nothing

M4 predicted this and the prediction held exactly. The module had
`unsignedToFloat`, `unsignedGreaterThan` and `unsignedRemainderBy` — three
private functions whose only job was to read a signed 32-bit `Int` as unsigned,
because `peel` produces 32 bits and D2 had made `Int` signed (§I12). At a
`UInt32` the ordinary `<`, `remainderBy` and `UInt32.toFloat` **are** the
unsigned ones, so all three are deleted and the call sites are the operators.
`Bitwise.shiftRightZfBy 0` after every step went with them: it existed to bring
a JavaScript number back into `[0, 2^32)`, and a `UInt32` never leaves it.

**Not one row of `accept/random-is-the-documented-pcg` moved.** That is what
the case was written for — §I12.5 says so in its own comment — and it is the
whole argument that the port is the same generator: the expectations were
computed from an independent BigInt implementation, and the same numbers came
back out of arithmetic that is now unsigned by type rather than unsigned by
three helper functions.

**`Random.int`'s range had to become a `UInt32` too**, which M5 names and which
is not cosmetic: `Random.int minInt maxInt` asks for 2^32 values and `hi - lo +
1` at `Int` wraps to 0, so the generator would answer `lo` forever. Read as a
`UInt32` it wraps to 0 as well — and 0 is exactly what the power-of-two test
wants for that case, because 2^32 *is* a power of two. The seventh row of the
case is that call, eight draws, checked against the same independent
implementation.

**`independentSeed` stopped going the long way round.** It drew three whole
32-bit values as `int 0 0xFFFFFFFF` three times — an `Int` literal one past
`Int`'s range, which §I12's comment had already flagged as waiting for this day
— and that generator went round the power-of-two fast path to arrive at `peel`.
`peel` is what a whole draw *is*, now that the type says so, so it calls `peel`.

### I19.2 · `Time` and the division that had to move

`Posix` holding `Int64` milliseconds is one line; what it costs is the calendar
arithmetic underneath, and one of the three places is the bug D2 exists to end,
reintroduced in the module that motivated D2.

```gren
toSecond _ time =
  Int64.toInt (modBy 60 (divFloor 1000 (posixToMillis time)))
```

**The `modBy` happens at `Int64` and the narrowing after it.** Dividing first
and narrowing the quotient would put *seconds since 1970* through an `Int`,
which stops working in 2038 — and it would have compiled, and every test before
2038 would have passed. `toAdjustedMinutes` narrows on purpose and says why:
minutes since 1970 is the quantity the rest of the module is written in, a
`Zone`'s eras are minutes too, and 2^31 minutes is 4083 years.

**`Duration` is new and is a type rather than a convention.** M3 added it here
because D23 already breaks `core`'s signatures, so this is the one free moment;
the substance is that `Posix` is a point and `Duration` is a distance, which
bare millisecond arithmetic could not say. Every accessor but `inMilliseconds`
truncates toward zero, which is `//`'s rule (A11) and which
`accept/duration-arithmetic` pins at a negative duration.

`Posix` and `Duration` both derive **nothing**, which is not an oversight:
`classes.md` §2.5 says structure is the meaning only when structure is public,
and `Time` exposes neither constructor. `inspect` at either is `NO INSTANCE`,
as it always was for `Posix`.

### I19.3 · The kernel is where a `BigInt` becomes one

D74 makes an `Int64` a `BigInt` on JavaScript, and five kernel sites had to say
so — `Date.now()`, `stat`'s `size` and `blocks`, its four timestamps, and
SQLite's `lastInsertRowid` are all JavaScript **Numbers** and had to be wrapped.
Three more had to go the other way: `fs.truncate`, `fs.utimes` and `fs.write`'s
position take Numbers, so the `BigInt` is converted at the boundary.

That asymmetry is the shape of every FFI D2 touches, and it is worth stating as
a rule rather than as six edits: **a width is a property of the Gren type and
the runtime's own API is where it stops being one.** A conversion at the
boundary is not a defect; a conversion the boundary forgot is.

### I19.4 · The finding: `writeFromOffset` never used its offset

Reading `FileSystem` to widen the file-shaped signatures turned up a defect in
`gren-lang/node` that has nothing to do with D2:

```js
var _FileSystem_writeFromOffset = F3(function (fh, options, bytes) {
  return __Scheduler_binding(function (callback) {
    _FileSystem_writeHelper(fh, bytes, 0, bytes.byteLength, options.__$offset, callback);
```

`writeFromOffset`'s second argument is an `Int`, not a record, so
`options.__$offset` is `undefined` — which `fs.write` reads as "wherever the
file currently is". Every `writeFromOffset` writes where `write` would have.
Confirmed against stock: ten `A`s, two `Z`s at offset 5, and the file comes back
`ZZAAAAAAAA`.

`readFromOffset` beside it does take a record and is correct; the write's kernel
function looks like a copy of the read's that kept the record access after the
signature stopped passing one. `write` is defined as `writeFromOffset fh 0
bytes`, so the common path is the one case where the two readings agree — which
is why it survived.

The fork's copy is fixed, because the same commit changes the signature above
it. `docs/upstream/node-writefromoffset-ignores-its-offset.md` is the report, filed
2026-09-11 as [node#63](https://github.com/gren-lang/node/issues/63); it is the
first one against `gren-lang/node`.

### I19.5 · `Math.maxSafeInteger` was a lie the flag day made loud

It was `maxSafeInteger : Int` returning 9007199254740991 — a value of type `Int`
that, once an `Int` is 32 bits, is not one. §I15.4 registered it and this is
where it comes due: the constant describes the largest integer a **`Float`**
holds exactly, which is `docs/representation.md` R2's territory and not `Int`'s,
so it is a `Float` now and says so.

**Four call sites had to move with it**, and each of them was using it as
"`Int`'s maximum" under another name: `String.Regex`'s three unbounded counts,
`gren-format-lib`'s empty-range sentinel, and `compiler-node`'s
`maxColumns`. All four are `2147483647` now, each behind a named constant that
says what it is for.

***And it forced a packaging change.*** `gren-lang/compiler-node` was the one
vendored tree the fork still took from the published registry, so a change to a
`core` signature it uses could not be made at all. It is a `local:` path now,
like `core`, `node`, `compiler-common` and `gren-format-lib` — the same move
D131 made for `node` and for the same reason. **A vendored checkout that is not
wired in is not vendored**; it is a copy nobody reads, and the first change that
needs it is when you find out.

---

## I20 · The flag day — **DONE, 2026-09-11 (D63 lands)**

`Core.AST.LIntLegacy` is deleted, D63's range check is on at every width, and
**D2 is finished**. `Int` is 32-bit and wrapping on every backend, an
`Int`-typed expression always holds an `Int`, and a literal that is not one is a
compile error with a snippet under it.

### I20.1 · Where the range check went, and why not where §I8.3 said

§I8.3 said "`Core.Lower.Literal` stops emitting `LIntLegacy` and emits `LInt`
with D63's range check". The lowering is the wrong place and the reason is
structural rather than a matter of taste: **it has no way to report an error**
— it is a pure function returning a `Core.Module` — and **its result is lazy**,
because a build that generates no code never forces it. A check there would be
a `error` call or a check that sometimes did not run.

It went where `nitpick` and `checkMain` are: a phase of `Compile`, after the
solve and after the elaborator, with `E.BadLiterals` beside `E.BadPatterns`.
What the *solver* contributes is a new constraint:

```haskell
  | -- | Record a numeric literal's value and the type it was constrained
    -- against, for D63's range check.
    CLiteral A.Region Integer Type
```

modelled on `CNode` and carrying no obligation for the same reason — the solver
reads it and unifies nothing, so adding one cannot change what typechecks. It
exists because the pairing of a literal's **region** with the type the solver
gave it is the one thing a later phase cannot reconstruct: §N9 says a pattern
literal has no node id and no recorded type, and a pattern literal is exactly
half of what D63 has to check.

The check runs **after defaulting**, which is what closes a bare literal's
variable at `Int`, and a literal whose type is *still* a variable is checked
against `Int`'s range — not because a variable is an `Int` but because
`Core.Lower.Literal` gives such a literal the `Int` case (D149's registered
hole). The check and the lowering answer the same question and must not answer
it differently.

### I20.2 · S5's parenthesised half is not implementable, and is better gone

`syntax.md` S5 said: "The out-of-range check is applied to a literal **after
folding a directly enclosing `Negate`**, so `-2147483648 : Int` compiles and
`-(2147483648)` does not."

The first half is implemented and is one function. The second half **cannot be**
where the check has to live: `Canonicalize.Expression` discards `Src.Parens`
(`Can.exprValue <$> canonicalize env expr`), so by the time a type exists — and
a type is what decides *which* range to check — `-2147483648` and
`-(2147483648)` are the same tree. Putting the check before canonicalization was
§I8.3's rejected alternative and is rejected for this reason as well as its own.

So both compile, and S5 is amended. It is the better rule anyway: a parenthesis
is not a reason for a number to be a different number.

**The fold itself is a negated copy of the node.** `Type.Constrain.Expression`'s
`Negate` case constrains `foldNegation expr` instead of `expr`, where
`foldNegation` rewrites `Can.Int n` to `Can.Int (negate n)` and leaves everything
else alone. That is safe because a `Can.Int`'s value is read by exactly two
passes and the other one reads the real tree — and because §I20.3 then makes the
other one fold the same way.

### I20.3 · The negative boundary is one literal now, and nine programs shrank

§I16.4 registered that `-9223372036854775808` compiled and arrived by two
wraps: the literal is one past the signed width's top, `fromIntegral` wraps it
to the bottom, and `negate` wraps it back. "The answer is right and the route is
not."

`Core.Lower.Expression` folds a directly enclosing `Negate` into an integer
literal now, exactly as the constraint pass does, so a negative literal is one
`ELit` and no call. `Int64.minValue` is `-9223372036854775808` written out, for
the first time in two milestones — it was `Bitwise.complement maxValue` first
because no parser could carry the digits (§I16) and then because the digits were
right by accident.

**What it measured**: nine of the corpus's link reports lost bindings —
`bitwise-primitives`, `derive-ord`, `eq-at-a-primitive`, `float-to-integer`,
`inspect-core-types`, `int-division-by-zero`, `int-mod-by-zero`,
`int-remainder-by-zero` and `sized-to-sized-conversions`, two bindings each and
four for `float-to-integer`. The Core diffs say what left:
`app Basics.$i$Num$Int$negate` and `app Basics.$i$Num$Int64$negate`, replaced
by the number. **Writing a negative number used to link `negate` into your
program.**

It also composes with §I18.4: `app Basics.$i$Num$Float$negate 1.0f64` became
`-1.0f64`, because `-1` at a `Float` is now a float literal *and* a folded one.

### I20.4 · What `LIntLegacy` was holding up, measured

The constructor was made separate rather than a widened `LInt64` so that
deleting it would be "a visible event with a compiler error at every site"
(§I1). It was 39 occurrences across 18 files, most of them prose. What the
deletion actually bought is in three reports:

- **`harness/spike/FINDING.txt` has no `absent` section.** The Core → C spike's
  one finding — "the width of an integer literal: `LIntLegacy` carries an
  unbounded Integer, so the literal does not say it is 32 bits" — was found by
  six of the seven spike programs and is gone. `absent — 0`. That is the
  measurement D2 was for: **Core can say everything the C backend needs about a
  literal.**
- **`harness/wire/COVERAGE.txt` reads `Literal.literal: 8 of 8 encoded, 0 the
  corpus cannot reach`**, where it read 8 of 9 with `i32` at zero and a note
  saying an `Int` literal was still `int_legacy`. `i32` is 1006 and
  `int_legacy` is not a field any more.
- **`Core.Wire.encode`'s failure list is now only ever an internal invariant.**
  D91 existed because an unbounded `LIntLegacy` might not fit the wire format's
  `sint64`; nothing a user writes can fail to encode now, and the two remaining
  producers are a name or a type missing from its table. The `Either` stays,
  because those are worth reporting, and so does the cache's policy of writing
  no `.grenc` rather than failing a build.

Tag 9 of `Literal.literal` is **`reserved`** in `v5.proto` rather than reused —
§B10's rule, applied to the case §B10 was written for. *And the plan in the
schema comment was half wrong*: it said D2's `LInt` would take tag 10. It did
not need to. `i32` was already tag 1 and always had been, so nothing moved and
nothing was renumbered; the transitional constructor was the only thing that had
to go. `harness/wire.py` learned to read a `reserved` line, which is the only
change the second codec needed.

Every recorded Core file moved by one token — `8int` became `8i32` — because
`Core.Pretty` had been printing `LIntLegacy` as `int` and `LInt` as `i32` since
C11 and every `Int` literal changed constructor.

### I20.5 · A fifth D86 disagreement, found by survey

`Compiler.Parse.Pattern.topLevelParser` read a pattern's number with
`Number.parser`, which accepts a leading `-`. The Haskell parser refuses one
outright, with a message of its own: "It is not possible to pattern match on
negative numbers at this time." So `geng fmt` said a file containing `-42 ->`
was already formatted while `geng make` refused it.

Latent, like §I17.1's: nothing writes that spelling, because the compiler
rejects it. It reads `Number.zeroOrHigher` now, and
`corpus/reject/negative-literal-pattern` holds both halves —
`"parses": false` in its `case.json` is an assertion about the *second* parser,
which is what makes `fmt.py` the gate for this rather than a paragraph.

*Since Dnene139 (2026-12-09, `syntax.md` S11) both parsers read `-42 ->`,
and the reject case holds `- 42 ->`, a minus sign with a space after it.*

That is the fourth D86 disagreement found by reading rather than by a gate
(§F10's two were found by the gate; §F12's, §I17.1's and this one were not), and
all four have been in the same place: **the number parsers**. Numbers are where
the two grammars are written most differently, and that is where to look next
time.

### I20.6 · What the gates said

All eight green. Counts recomputed, not quoted:

| gate | |
|---|---|
| `harness/run.py` | **330 case-runs** — 268 pass, the same 22 known divergences, 40 skips. Two new reject cases and three new accept ones |
| `harness/core-golden.py` | **50 items**, and every recorded Core file moved: `8int` became `8i32` at every `Int` literal, and nine link reports lost bindings (§I20.3) |
| `harness/fmt.py` | **92 sources**, "formatting changed no Core". Two are *not parsed* on purpose now — `reject/higher-kinded-class` and `reject/negative-literal-pattern` — and the second is §I20.5's assertion about the other parser |
| `harness/cache.py` | 49 checks |
| `harness/wire.py` | **111 modules**, and `Literal.literal` is **8 of 8 encoded, 0 the corpus cannot reach** |
| `harness/spike.py` | 7 of 7, and `FINDING.txt` says `absent — 0` |
| `harness/repl.py` | 20 comparisons, all 20 the known `classes.md` §0 divergence. It was 16 for one build, because the REPL's untyped printer said `Posix <internals>`: the kernel walker had no `bigint` case, so `Debug.log` at any 64-bit value said nothing. It has one now |
| the fork's own suite | **371 examples**, one more, for the fold |

***The last row was not true when it was written.*** The flag day deleted
`Core.AST.LIntLegacy` and `tests/Core/PassSpecializeSpec.hs` still built its
`one` with it, so `cabal test` did not **compile** against the tree that was
committed; the 371 must have been read off a run from before the constructor
went. Found 2026-09-11 by running the suite while building `m1b-ryu.md` §Y11,
and the fix is the one line every other test file already had — `Core.LInt 1`.
The 371 are real now.

**Nothing runs that suite but a person.** It is the one gate that is not in
`harness/`, so a change that breaks it is invisible to `./harness/run.py` and to
everything beside it, and this is the first time that has cost anything.
`devbox run test` in the fork checkout is the command.

### I20.7 · What D2 leaves behind

D2 is done. Three things it did not close, each registered rather than
forgotten:

- **D149's hole at a rigid variable.** `f : Num a => a -> a` saying `x + 1`
  gives the literal the `Int` case, because `classes.md` §0 closes an
  *ambiguous* numeric variable and a rigid one is not ambiguous, and `Num` has
  no `fromInt` for a witness to carry. The range check makes the same assumption
  and the two agree; what would fix both is a `fromInt` method or a witness
  projection, and neither is D2's.
- **A float literal is not range-checked.** S5's rule is about integers, and
  "too large for a `Float`" is a rounding to an infinity rather than a value the
  type cannot hold. `1e400 : Float` is `infinity` and compiles.
- **`Core.Lower.Expression` folds `Negate` into an integer literal and not into
  a float one**, because a float carries its digits as text and folding one
  means negating the `Double` after reading it. `negate` at a float is exact, so
  this is a size question rather than a correctness one.


## I21 · `accept/prim-coverage` — **D337, 2026-09-17**

`warts.md` §7 item 5 (D332), X16, and `core.md` C13's corpus obligation: one
program that reaches every primitive, so a backend that has not implemented a
group fails there first rather than in whichever case happens to reach one.

### I21.1 · What it is held to, and by what

A corpus case cannot declare a primitive (`reject/prim-outside-core`), so it
reaches them the only way a program can, through `core`'s own functions. What
D332 asked for — "generate the list from `Core.Prim`, and check the count in
the case against the table so a new primitive fails the case" — is therefore a
check on the *linked program*, not on the case's source:

- **`GENG_DUMP_PRIMS`** (new) makes the backend write, beside
  `GENG_DUMP_LINK`'s summary, every **live** primitive in its own table — one
  with a type in `Canonicalize.Prim`, so not the eight retired codes — as
  reached or unreached by the linked program's bindings
  (`Core.Program.renderPrims`, `Core.Refs.primsIn`).
- **`core-golden`** sets it for a case whose `case.json` has
  `prims-unreachable`, and fails the case when a live primitive is unreached
  and not on that list, or on the list and reached. The table is read from the
  compiler at gate time, so a primitive appended to `Core.Prim` fails the case
  the day it is added. Both directions were tried by editing the list.
- **The case** (`corpus/accept/prim-coverage`) is 84 rows grouped by width and
  group — `Int`, `Int64`, `UInt32`, `UInt64`, `Float`, `Float32`, `Char`,
  `String`, `Array` and its builder, `Bytes` both ways, `Json`, then the task
  group run as tasks: `map2`, `sequence`, `concurrent`, `race`, `fail`,
  `spawn`/`sleep`/`kill`, and a `Source` opened, raced for its next event and
  closed. Every row prints `inspect` of an answer that is the same on every
  backend (D331), and each was checked by hand before it was pinned; one draft
  row caught a decoder asking for more bytes than it was given.

Reached is a link-level fact. A primitive reached only down a branch the rows
do not take is linked and not run, which is enough for "has this backend
implemented it" and is not a test of its answer.

### I21.2 · The finding: eight live primitives no program can reach

**154 of the 162 live primitives are reached. The other eight cannot be, by any
program outside `core`:** *156 of 163 since `m1b-extern.md` §H18.6 and §H18.7:
D344 made `Math.sqrt` reach `f64_sqrt`, and D345's `i32_clz` is reached by
`countLeadingZeros`.*

| primitive | why |
|---|---|
| `f64_abs`, `f64_sqrt` | typed in the table, declared nowhere in `core`. `Math.abs` is Geng and `Math.sqrt` is still `Math.js` (X3), although `f64_sqrt` is correctly rounded and is not A9's business. *`Math.sqrt` is `f64_sqrt` since D344, which left the case's list* |
| `f32_abs`, `f32_ceil`, `f32_floor`, `f32_sqrt`, `f32_trunc` | typed, declared nowhere; `Float32` has no rounding or square root of its own |
| `tr_length` | declared in `Array.Transient`, which `core` does not expose, and called by nothing in `core` |

So "one call of every one of the 162" was not possible as D332 wrote it, and
the case lists the eight in `prims-unreachable` rather than pretending. Each
is a primitive a backend must still implement (X2's table counts it), for
nothing: `open-items.md` registers the eight, to be declared where `core`
would use them or retired.

### I21.3 · `reject/row-polymorphic-recursion`

R3: "Nobody has checked that Gren's typechecker rejects the row-level
analogue [of polymorphic recursion], and if it does not, monomorphization
diverges." It does reject it. `wrap : Int -> { r | x : Int } -> Int`, calling
itself on `{ x = record.x + 1, inner = record }`, is a `TYPE MISMATCH` on both
stock 0.6.6 and the fork, with the same text: an annotation's row variable is
rigid inside its own body, as a type variable is in `reject/polymorphic-recursion`.
R3's native-only error for an escaping row variable stays unreachable from a
monomorphic root, and nothing changes for M3.

Gates: `run.py` runs `prim-coverage` on five fork targets and skips it on
stock (no classes, sized types, `inspect` or `Source` there);
`row-polymorphic-recursion` is rejected with the recorded text on all six.
