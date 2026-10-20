# The `core` class hierarchy

Status: **draft spec, for review.** This is the M0 blocker identified in
`DESIGN.md` §10: D10 says `core` is written against constrained signatures now
even though instance *resolution* is implemented later, so the classes have to
be pinned before a line of `core` is written.

Governing decisions: **D2** (sized integers), **D9** (monomorphization
terminates), **D10** (typeclasses are the direction; derivation-only in the
interim), **D11** (tractable subset), **D12** (constraint provenance), **D13**
(`comparable` → `Ord`, `appendable` dropped — *amended by D138*: the appendable
*magic* is dropped and `++` is kept, as an open-class method), **D16** (`inspect` available
everywhere).

---

## 0. A correction to D11 before anything else

D11 says numeric literals sit on "a closed mechanism (**no defaulting**)."
**That is not achievable, and the reason is D2.**

In Elm and Gren, `number` needs no defaulting because `Int` and `Float` are
*the same JS value* — codegen emits `1` and it is correct either way. Under D2
they are not: `Int` is a 32-bit machine word and `Float` is a float64, with
different representations and different machine instructions. So an
unresolved numeric type variable has no representation to compile to, and
something must close it.

What closedness actually buys is that the rule is **fixed, tiny, and
compiler-known**, rather than Haskell's user-configurable `default (Integer,
Double)` declarations and the ambiguity machinery around them:

> An unresolved `Num a` defaults to `Int`. An unresolved `Fractional a`
> defaults to `Float`. There is no user-facing defaulting declaration.

*Completed in review.* The rule as first written covered two of the four
closed classes. In full:

- A type variable is **defaultable** when it is unresolved after solving and
  every constraint on it is either a closed numeric class (`Num`, `Integral`,
  `Fractional`, `Bits`) or an open class that `Int` and `Float` both derive
  (`Eq`, `Ord`, `Inspect`).
- A defaultable variable becomes `Float` if `Fractional` is among its
  constraints, and `Int` otherwise — so `inspect (7 // 2)` and
  `inspect (and 1 2)` land on `Int`.
- A variable constrained by both `Fractional` and `Integral` or `Bits` is a
  **type error**, not a defaulting case: no type is in both.
- A variable that is unresolved and *not* defaultable — `inspect []`, or a
  user class alone once D10 opens — is an **ambiguity error** naming the
  variable and the constraint that could not be discharged (D12).

*And `syntax.md` S5's "a suffixed literal is exempt from defaulting" needed no
code at all* (`m1b-int.md` §I18.3, 2026-09-11). Defaulting acts on a
**variable** carrying classes; `42i64` constrains against a concrete type and
makes no variable, so there is nothing for `Type.Solve.defaultAmbiguous` to
reach. S5's sentence describes what being monomorphic already means rather than
imposing a second rule.
- A suffixed literal (`syntax.md` S5) is monomorphic and never defaults.

**Amended: the first draft of this section said "this is rare in practice" and
gave the wrong two examples. Both claims are wrong.**

It is not rare. A numeric type variable is ambiguous whenever it does not reach
the result type, and that happens in utterly ordinary expressions:

| expression | why ambiguous |
|---|---|
| `inspect (1 + 2)` | `Num a, Inspect a`; result is `String` |
| `Array.length [ 1, 2, 3 ]` | `Num a`; result is `Int` |
| `1 < 2` | `Num a, Ord a`; result is `Bool` |

Whole-program monomorphization does not help, because it runs *after* type
checking — the solver has to close `a` before any of it happens.

The two examples originally given were both wrong. **Exported polymorphic
numeric constants are not an ambiguity case at all**: `zero : Num a => a` is
legitimately polymorphic and resolved at each use site. And **there is no REPL**
— one is not planned and not wanted, so it cannot justify anything.

Geng does still avoid Haskell's *worst* ambiguities, because it has no
`read`-shaped function: `String.toInt : String -> Maybe Int` is monomorphic. But
the defaulting rule is load-bearing on everyday code, not a corner case, which
makes §0.1's rejection of "ambiguity is a hard error" firmer rather than
weaker — that option would demand an annotation on `inspect (1 + 2)`.

**D11 should be amended to "a closed mechanism with one fixed defaulting rule."**

*Written, 2026-09-08 — `m1b-classes.md` §G28, D128, D129.* The rule is in
`Type/Class.defaultsTo` and `Type/Solve.hs`. Three amendments this section
should carry, all of them found by building it:

- **The four clauses above are one line.** `defaultsTo` is the ordered candidate
  list `[Int, Float]` filtered by the membership table the unifier already
  reads, so the `Fractional` clause falls out rather than being written, and
  which open classes block is read off that table rather than listed here (D129).
- **The "type error" clause was already somewhere better.** A variable
  constrained by both `Fractional` and `Integral` is refused where it is
  *created*, by the inhabitance check `m1b-classes.md` §G18 added. §0 was right
  that it is a type error and wrong that it is this rule's job to say so.
- **Defaulting is not a generalization-time decision.** It has two moments
  (D128), because an annotated definition whose type has no variables never
  generalizes anything, and that is where the literals are.

Still open from §0 and now registered rather than assumed: the **ambiguity
error** for a variable that is unresolved and not defaultable. Nothing produces
one until a declared class's constraint reaches the unifier, which is `core`'s
rewrite.

*Amended again, 2026-09-08 — `m1b-classes.md` §G33, D137.* The rule has a third
place to fire, and it is the one that makes it a rule about **open** classes as
well as closed ones.

An unannotated definition may need an instance nobody wrote a context for. When
it takes arguments, the context is inferred and it stays polymorphic (D136);
when it takes none, it is **this rule that closes its variable**, because a
witness is a value that has to be passed and a definition that takes no
arguments would have to become a function to receive one:

> `Set.fromArray [3, 1, 2]` is a `Set Int`. `Ord a => Set a` is the other
> answer, and it is a recipe for a set rather than a set — recomputed at every
> use, and shown as `<function>`.

Three consequences worth stating here rather than leaving to the section that
built it:

- **The closed half is exempt, and not as a special case.** `zero = 0` keeps
  `Num a => a` because a closed constraint passes no witness, so nothing about
  the value's shape would change. What decides is whether the context costs a
  parameter, not which class it names. *Reversed 2026-09-12 — **D157**, §0.3:
  the closed half is not exempt either. A closed constraint passes no witness
  and it does pick a **representation**, which D149 reads off the solved type
  and a generalized variable does not have, so the value's shape changes in the
  emitted bytes. `zero = 0` is an `Int`.*
- **A written context is never touched.** `empty : Ord a => Set.Set a` is the
  author asking for the function-of-a-witness this rule declines to invent, and
  it compiles.
- **The ambiguity error is still owed, and now reachable.** `empty =
  Set.fromArray []` has `Ord a` and no closed class, so no candidate admits it —
  which is exactly the case above that this section calls an ambiguity error.
  What it reports is `UNCONSTRAINED TYPE VARIABLE`, which is true and whose
  suggested fix works, but it is not the message §0 asks for.

### 0.1 Alternatives considered

**Reject ambiguity as a hard error.** `inspect (1 + 2)` would demand an
annotation. Honest, and a stricter language could defend it — but it fires on
utterly ordinary expressions, constantly, in a language that prizes
approachability. Rejected on ergonomics.

**Monomorphic literals** — `1` is always `Int`, and anything else needs a suffix
or an explicit conversion. Removes the problem at the source, at the cost of
`1.0` and `Float32.fromFloat` scattered through numeric code. Rejected as a poor
trade for the same reason.

**Elm's non-answer** — never close the variable at all — is not available to us.
It works today only because `Int` and `Float` share a representation, which is
exactly what D2 removes.

**Precedent.** Rust faced this precisely: sized integer types, no shared
representation, and integer literals that must land somewhere. Its answer is a
fixed fallback — `let x = 1;` is `i32`. A language as explicitness-obsessed as
Rust arriving at a fixed default is reasonable evidence this is the right shape.

### 0.2 What D11's intent still buys

The claim that does not survive is "no defaulting." The *intent* survives whole:
none of Haskell's defaulting **machinery**.

| Haskell | Geng |
|---|---|
| per-module configurable (`default (Integer, Double)`) | one fixed rule, no knobs |
| applies under a spec of conditions about which classes are involved | applies to unresolved `Num` / `Fractional`, full stop |
| interacts with an open instance set | closed candidate set, fixed by the compiler |
| a third-party numeric type can be selected | impossible — users cannot add numeric instances |

No configurability, no search, no surprise.

### 0.3 D157 · The closed half stops being exempt

**D157: an unannotated definition that takes no arguments does not generalize a
type variable that a class constraint qualifies — the closed numeric classes
included. The use site fixes it, and a variable no use site fixes is the one
this section already defaults.**

*Decided 2026-09-12. It amends D137's one exemption and nothing else.*

**What it amends.** D137 (`m1b-classes.md` §G33.2) drew its line on what a
context *costs*: an open constraint costs a witness parameter, which turns a
value into a function nobody asked for, and a closed one passes no witness
(§G32.3), so §0's first consequence above says

> `zero = 0` keeps `Num a => a` because a closed constraint passes no witness,
> so nothing about the value's shape would change.

That sentence was true when it was written, and **D2 spent it.** A closed
constraint passes no witness and it does decide a **representation**: since D149
(`m1b-int.md` §I13.2) `Core.Lower.Literal` reads a literal's width off the
node's solved type, and a generalized variable has no width for it to read, so
the lowering takes the `Int` case — a JavaScript number — at every member of
`Num`. The value's shape does change. It changes in the emitted bytes rather
than in the type, which is why the line D137 drew could not see it.

**What the exemption cost, in the two places it was measured.** `let one = 1` in
an ordinary monomorphic function, used at a `UInt64`, compiles to `var one = 1`
and throws `TypeError: Cannot mix BigInt and other types` on the first line that
runs (`m1b-ryu.md` §Y13). That is the lucky half. The unlucky half is
`base = { …, lastRemoved = 0, … }` in Ryu's scaling functions, where the field
reached a `UInt64` and the comparison against it became `0 === 0n` — `False`
rather than fatal, so a flag that should have stayed set was cleared, the
round-half-to-even rule in the shortest-round-trip printer became unreachable,
and 750 of 3,401,741 doubles and 8.4 million of the 2^32 singles rendered with a
wrong last digit, through two gates that could not see it (§Y15.3, §Y15.5). The
port carries six annotations whose only job is to stop a binding generalizing.

**The rule, in four clauses.**

- It applies to a definition with **no argument patterns and no annotation**. A
  function still generalizes and still infers its context (D136), and an
  annotated value still gets exactly the type it says.
- It applies to the **variables the constraints qualify**, not to the binding.
  `holder = { tag = [], size = 0 }` keeps `tag`'s element type polymorphic and
  makes only `size`'s variable monomorphic: an unconstrained variable has no
  representation to lose, so refusing to generalize it would be a language loss
  bought for nothing.
- **Both halves of the constraint vocabulary are in it**, an open class by D137
  because a witness costs a parameter and a closed numeric one by D157 because a
  width is carried by nothing. The rule stops having to ask which kind of class
  it is looking at, so it is one clause shorter than it was rather than one
  longer.
- A variable no use site fixes is then **unresolved rather than generic**, and
  the rule at the top of this section closes it: `Int`, or `Float` where
  `Fractional` is among its constraints. That is not a third moment for
  defaulting — it is `defaultStuck`'s, which D128 already built.

**What it costs.** A binding used at two widths becomes an error, which is
`corpus/reject/binding-used-at-two-widths`. An unannotated top-level `zero = 0`
is an `Int`, so a `zero + 1.5` below it stops compiling and a module that
exported a polymorphic numeric constant by inference now exports an `Int` —
where §0's own amendment says an exported polymorphic numeric constant is
legitimate, it is talking about `zero : Num a => a`, written down, which this
rule does not touch. The trade is Haskell's monomorphism restriction and so is
the price. What makes it the right one *here* is that `Num` has no `fromInt`
method: the alternative on offer is not a polymorphic literal, it is a literal
whose representation is a guess.

**What it does not fix.** The rigid half of D149's hole — the body of an
`f : Num a => a -> a`, and `core`'s one instance of it, `Math.abs` — is
untouched, and still wants one of that item's two candidates (`fromInt` as a
`Num` method, or refusing the literal). What D157 buys there is not the fix but
the diagnosis: after it, **a widthless literal can only arise under an
annotation its author wrote.** No line anyone writes without thinking produces
one, which is the difference between a hole and a trap.

*The argument two paragraphs up has expired, and the rule has not — 2026-09-13,
`m1b-classes.md` §G49.8.* D170 gave `Num` its `fromInt`, so "the alternative on
offer is a literal whose representation is a guess" is no longer true: a
generalized `let one = 1` could be `\$w -> $w.fromInt 1`. D157 stays for the
reason D137 already gave the open half, which is that a value that takes a
witness is a function — recomputed at every use and shown as `<function>`. And
it is still needed: D170 closes the rigid half above, and on the compiler that
has D170 this section's own case still throws `Cannot mix BigInt and other
types`.

**Where it happens, read in the fork rather than planned for it.**

- **Not in `Type.Resolve`, where D137's half lives.** That half is driven by
  `E.NotConstrained` — a method use with no witness to pick — and a closed class
  raises nothing of the kind, because it passes no witness. It could not live
  there anyway: `Resolve` answers with a substitution, and a substitution can
  only *default* a variable, where what is wanted is that the use site **pin**
  it. Only not generalizing allows that.
- `Type.Constrain.Expression.constrainDef` is where a binding's shape is known.
  `Can.Def` is the unannotated case and its `args` say whether it takes any;
  `Can.TypedDef` is the annotated one and wants no change. What the constraint
  it builds has to carry is that this group is restricted.
- `Type.Solve.generalize`'s last block is the act itself:
  `UF.set var $ Descriptor content noRank mark copy`, once per young variable of
  the pool being popped. A restricted group's constrained variable wants instead
  what the branch above it does to a variable that was never young: its rank
  lowered to the enclosing one and itself registered in that pool, which is what
  monomorphic *is* in this solver's vocabulary — still unifiable, by whatever
  comes next. The classes are on the descriptor (`FlexSuper`), which is how
  `defaultAmbiguous`, two functions below, already reads them.
- `Type.Solve.defaultStuck` closes what no use pins, unchanged: its test is
  `rank /= noRank`, and its own comment explains why a generalized `let n = 1`
  is exempt from it — "It was already generalized, so it is somebody's, and it
  is left alone." That is §Y13's defect stated from the solver's side, in a
  comment written three days before anyone knew it described one.
- Nothing in `Core.Lower.Literal` moves. D149 already reads the solved type;
  D157 is what makes the type it reads a concrete one.

**Status: decided, unbuilt, and it wants a review before it is built**, because
it changes what typechecks. Its two corpus cases are written and skipped —
`accept/constrained-binding-monomorphic`, which is the twelve rows a use site
has to pin, and `reject/binding-used-at-two-widths`, which is the cost. Both
name the feature `constrained-binding-monomorphic`, which no target declares, so
both report `skip` everywhere until the fork has it and neither can pass by
accident (`harness/README.md`).

***Built 2026-09-13*** (`m1b-classes.md` §G50). The review asked whether D170's
`fromInt` made it unnecessary, and the answer was no (§G49.8). It went where
this section said: `constrainDef` wraps an argument-less `Can.Def`'s `CLet` in a
new `CRestrict`, and `generalize` gives such a definition's constrained young
variables the enclosing rank rather than `noRank`. The build found one thing
this section did not predict. `defaultStuck` skipped every variable a top-level
type contains, so an unpinned top-level `loose = 1` was left to
`Type.Resolve`, whose substitution is keyed by variable name. That made
`loose` a `Float` because `looseFraction = 0.5` sat beside it. The environment
is swept now. Both cases pass on every fork target, and Ryu's six annotations
are gone.

---

## 1. The classes

Seven, in two groups. *(Six when this was written; `Bits` was added by M0's
amendment in §1.2 and the count was not updated with it.)*

*Amended 2026-09-22 (D419, D422, `m2-interop.md` §EI23).* **There is an
eighth, `Inbound`, and it is neither group's.** Its one method is `inbound :
String -> Handle -> a`, and what an instance does is `ffi.md` F3's check at
its type: a term only Erlang could have supplied, taken as the type the
caller asked for, or a boundary crash naming that caller. Every type has one
and nobody writes one, as with §1.1's three, but it is not derived
structurally: the witness is built where it is used, out of the check the
backend generates for the type, the way §G38's record witness is built. It is
in `core`'s `Inbound` module, which is not default-imported, and a class the
calling module cannot name is why the lowering builds that witness's type
itself.

*Amended 2026-09-22 (D428, `m2-interop.md` §EI25).* **There is a ninth,
`Outbound`, and it is the eighth read backwards.** Its one method is
`outbound : a -> Handle`, and what an instance does is hand a value to Erlang
in the shape every `beam` package is promised, which for a `Dict` or a `Set`
means an Erlang map. It is needed where `Inbound` is: at a row that takes
anything at all, whose declared type says nothing about what crosses. Like
`Inbound`, every type has one, nobody writes one, and the witness is built
where it is used out of the conversion the backend generates. The two are one
idea — a type that can cross the boundary — said once in each direction, and
they are kept apart because a name that meant both would be true of neither.

### 1.1 Open classes — derived structurally

Per D10 these are *derivation-only* in v1: the compiler derives every instance,
and user-written instances are rejected. Opening them later is additive.

```gren
class Eq a where
    eq : a -> a -> Bool

class Ord a where
    compare : a -> a -> Order      -- Order = LT | EQ | GT, unchanged

class Inspect a where
    inspect : a -> String

class Appendable a where
    append : a -> a -> a
```

`==` and `/=` desugar to `eq`; `<`, `>`, `<=`, `>=`, `max`, `min`, `clamp`
desugar to `compare`; `++` desugars to `append`.

**`Appendable` is here as of D138** (`m1b-classes.md` §G34), and it was in §1.2
until then. D13 meant to delete it with `++`; what deletes instead is the
*magic*, because a closed class with no methods has no witness to dispatch on
and `Gren.Kernel.Utils.append` is therefore a runtime `typeof` test — which D2,
D8 and R2 leave nowhere to live. Its instances are `String` and `Array a`, and
it is the one open class whose members are all built in. **Built** (§G35, §G36).

**`Eq` is real as of 2026-09-08** (D124, `m1b-classes.md` §G24), declared in
`Basics` with instances for `Int`, `Float`, `Bool`, `String` and `Char`, ahead
of the rest — `Basics.eq` was an unexposed internal name, so the class could
take it without `(==)` changing. The desugaring above is **not** done yet: `==`
still calls the kernel, and pointing it at `eq` is verb 7's.

**`Ord` is real as of 2026-09-08 too** (D130, `m1b-classes.md` §G29), declared
in `Basics` with instances for `Int`, `Float`, `String`, `Char` and
`Array a` — the last of them recursive, which is what `comparable` was
hardcoding. `<`, `>`, `<=`, `>=`, `max`, `min` and `clamp` are `compare` in
Gren rather than kernel comparisons, `Dict` and `Set` are keyed by `Ord k`, and
`comparable` is an ordinary variable name. `Ord Float` is `arithmetic.md` A2's
total order.

**`Inspect` is real as of 2026-09-09** (`m1b-classes.md` §G43), declared in a
module of its own called `Inspect`, which is **default-imported** so that the
method is in scope everywhere. It could not go in `Basics`: `inspect` names
`String` and `String` imports `Basics`, which §G24.3 registered and which the
new module answers. The same module holds the primitive instances, the
instances for everything beneath it in the import graph — `Order`, `Maybe`,
`Result`, `Array` — and the three functions a derived body calls, so that
`representation.md` R5's format is one Gren file.

**`Inspect` is user-implementable, exactly like `Eq` and `Ord`.** Its output
format is still documented as unstable (D16) — those two properties are
independent, as Rust demonstrates: `Debug` is derivable, manually
implementable, *and* explicitly unstable, and manual impls exist precisely so
`HashMap` does not print its buckets. See §2.5 for why this is a correctness
requirement rather than a convenience.

### 1.2 Closed classes — compiler-known membership

```gren
class Num a          -- Int, Int64, UInt32, UInt64, Float, Float32
    (+), (-), (*), negate, abs, (^),
    addChecked, subChecked, mulChecked, negateChecked, absChecked, powChecked

class Integral a     -- Int, Int64, UInt32, UInt64
    (//), divFloor, remainderBy, modBy,
    divChecked, remainderByChecked, modByChecked

class Fractional a   -- Float, Float32
    (/), isNaN, isInfinite

class Bits a         -- Int, Int64, UInt32, UInt64
    and, or, xor, complement,
    shiftLeftBy, shiftRightBy, shiftRightZfBy,
    shiftLeftByChecked, shiftRightByChecked, shiftRightZfByChecked
```

Membership is fixed by the compiler; users cannot add instances, now or later.

**`Num` and `Appendable` were declared as of §G32** (D135), in `Basics`, with no
methods and no instances — the declaration existed so that the constraint could
be *named*, and `Type.Class` is what it meant. **`Appendable` __has left__ this
group with D138** (§G34, §G36) for §1.1's: it was the only one of the five whose
single kernel body had to ask what it was handed, and an open class with two
instances is what stopped it asking. `Num` is the only closed class in the
compiler today, and `Type.Class.Class` is one constructor.

**`Num` has methods as of D144** (`m1b-int.md` §I11, 2026-09-10): `add`, `sub`,
`mul` and `negate`, with `instance Num Int` over the `i32` primitives and
`instance Num Float` over the `f64` ones. So a closed class is passed a witness
like an open one — the no-witness property was a fact about having no methods,
not about being closed, and `Can.witnessOrder` is deleted. **`^` joined them with
D145** and the list above is otherwise amended; see below.

**All four classes exist as of D145** (`m1b-int.md` §I12, 2026-09-10), and three
things about the list above turned out to be wrong:

- **`Bits` is declared in `Bitwise`, not in `Basics`.** A closed class lives
  where its operators are declared — `Num` with `+`, `Integral` with `//`,
  `Fractional` with `/` — and `Bits` has no operators, so nothing forced it into
  `Basics` and one thing forced it out: its methods are named `and`, `or` and
  `xor`, which are `Basics`'s `Bool` operations, and §G20 allows one value per
  name per module. A shift count is an `Int` rather than an `a`.
- **`remainderBy` and `modBy` moved from `Math` into `Basics`**, because a
  method lives in its class's module. That is also where Elm has them and it
  puts each remainder beside its division, which is A11's argument.
- **`abs` is not a method and did not move.** It is already
  `(Num a, Ord a) => a -> a` in `Math` and already right at every member — one
  body for six types rather than six copies of it. Still listed above because
  A6's `absChecked` would need a home beside it.
- **The `checked*` family is not in any of them** (D147). `Basics` cannot name
  `Maybe`, which is §G24.3's rule — the one that sent `Inspect` out of `Basics`
  for naming `String` — and nine of the twelve are `Basics`'s classes'. See
  `arithmetic.md` A6 as amended, and `m1b-int.md` §I12.3 for the three
  candidates.

An `instance Num Bool` is refused
with `INSTANCE FOR A CLOSED CLASS`, which is a different refusal from §8.3's
and not one that lifts when D10 opens.

**A closed class's instances are written by `core`** — decided 2026-09-09
(`m1b-int.md` §I3), built 2026-09-10 (§I11). The methods listed above have to
reach six different bodies — `(a + b) | 0` at `Int`, `a + b` at `Float`,
`BigInt.asIntN(64, …)` at `Int64` — where one kernel function used to serve both
members. They are ordinary `class … where` and `instance … where` declarations
whose bodies are `@prim` calls, so D2 reused the machinery §G15–§G27 built
rather than adding any.

***All six members have instances as of 2026-09-10*** (D148, `m1b-int.md` §I13).
`Num` holds `Int`, `Int64`, `UInt32`, `UInt64`, `Float` and `Float32`;
`Integral` and `Bits` hold the same four integer types; `Fractional` holds the
two floats. **Every one of those instances is written in the module that
declares the class** — twelve in `Basics`, four in `Bitwise` — and that is
forced by rule 3 below rather than chosen: the coverage check looks in the
declaring module, and `Basics` cannot import a module that imports `Basics`.
The four modules named after the types hold the bounds and A10's conversions,
which is what §I8.2 wanted them for.

"Closed" then means three separate rules, and all three are in as of D144:

1. **`core` may write one and no one else may.** §8.3 already refuses a
   third-party `instance`; what is new is refusing a *first-party* one outside
   `core`, and exempting `core`.
2. **Membership stays a table.** `Type.Class.members` is that table and
   `admitsAtom` is a lookup in it; it is what a `Num a =>` constraint is checked
   against during inference, and §1.2's "closed classes pay no superclass cost"
   and §0's defaulting rule both depend on it — §0 asks what a variable's
   classes admit before any instance is in hand.
3. **The table and the instances must agree.** They are two lists of one fact,
   which is how `Type.Resolve.isStructural` and `Canonicalize.Derive` came apart
   for a checkpoint (§G43.3). `Canonicalize.Module` checks every member of a
   closed class declared in a module against the instances in it, and a gap is
   `CLOSED CLASS WITHOUT AN INSTANCE`.

**What closedness no longer means: a free constraint.** A `Num a =>` signature
cost a definition no parameter and a call site no argument until D144, because
there was no method to project out of a witness. There is now, so it costs both,
and `Core.Pass.Specialize` takes them back out wherever the type is known — which
is every monomorphic site, and a numeric literal's type is closed by §0 before it
reaches Core. One consequence is user-visible: an unannotated **value** carrying
a numeric constraint takes §0's default rather than generalizing, so `zero = 0`
is an `Int` and the REPL prints `42 : Int`.

**Amended by M0.** `Bits` was added because D2's four integer types left the
bitwise operations with no home (`arithmetic.md` A5); `divFloor` was added so
each remainder has a matching division and the names explain themselves
(A11); the `checked*` family is the safety valve for total-but-wrapping
arithmetic (A3, A6).

**Closed classes pay no superclass cost — at a concrete type.** `Integral a`
implies `Num a` and `Fractional a` implies `Num a`, and where the type is known
that costs nothing: `7 // 2 + 1` discharges `Integral Int` and `Num Int` by two
lookups in `Type.Class.members`, with no entailment rule and no inference. That
remains the main reason to keep the numeric classes closed after D10 opens the
others.

***Amended by D146*** (`m1b-int.md` §I12.2, 2026-09-10): **at a rigid variable
the implication does not hold, and a function needing both writes
`(Num a, Integral a) =>`.** There is no type to look up there, and since D144 a
closed-class constraint binds a witness — so a `Num a` demand under
`f : Integral a => a -> a` needs a `Num` witness nothing passed in, and `x + x`
is refused. This is exactly §1.3's position for the open classes, one mechanism
over. It is the same discovery D144 made about the *calling convention*: the
free-superclass property and the no-witness property were both facts about a
closed class having no methods.

What it deleted: `Type.Class.reduce`, which dropped a class that another in the
set implied, and the `entails` relation it asked. A reduction that fired would
have been a bug — dropping `Num` from `{Num, Integral}` drops the witness `+`
projects out of — and the comment above `union` had kept it on the explicit
promise that `Integral` and `Fractional` would need it.

### 1.3 No superclasses among the open classes

`Ord` does **not** have `Eq` as a superclass in v1. A function needing both
writes `(Eq a, Ord a) => …`.

Rationale: superclass entailment is an extra inference rule in the solver and an
extra failure shape for D12's error reporting, and D11 chose the tractable
subset. The ergonomic cost is small, and `Dict`/`Set` need only `compare`.

Adding `class Eq a => Ord a` later is **non-breaking for derived instances** —
every `Ord` type already derives `Eq` structurally — so this is deferrable
rather than foreclosed. The only churn would be dropping now-redundant `Eq a`
constraints from published signatures.

---

## 2. Derivation

### 2.1 The rule

For **transparent** types, derivation is **implicit and structural**: a type
derives `C` iff every component type derives `C`, and no `deriving` clause is
written. Abstract types are the exception and are covered by §2.5.

| Type | Derives `C` when |
|---|---|
| primitive (`Int`, `Float`, `String`, `Char`, `Bool`, sized ints) | compiler-provided instance |
| record | every field type derives `C` |
| custom type with exposed constructors | every variant payload derives `C` |
| `Array a` | `a` derives `C` |
| function | **never**, for `Eq`, `Ord`, `Inspect` |
| abstract type (constructors not exposed) | **never implicitly** — its module supplies instances (§2.5) |

Recursive and mutually recursive types are handled coinductively — assume the
group derives `C`, check the components, and the assumption stands if nothing
contradicts it. Termination follows from D9: type structure cannot grow
unboundedly, so structural derivation cannot diverge. *Not quite, 2026-10-10
(`m3-sweep.md` D649): deriving terminates, but a nested type's derived
instance, `Deeper (Nest (Array a))`, asks for itself at a larger type every
level down, which is polymorphic recursion the type checker accepts. The
specializer gives up where a binding grows (D649), and natively a kept
witness is a parameter (D763).*

**Built for `Eq` as of D139** (`m1b-classes.md` §G37). Two corrections the
building made, and both belong in the table above:

- **A record derives where it is compared inline, not where a witness is
  needed.** The two rows compose to say `Array { start : Int }` derives, and it
  does not: a record that is a constructor's argument is compared field by field
  by the generated code, but a record that is an *argument of a type
  constructor* is compared by that constructor's instance, which needs a witness
  for its element, and a record can have no instance to supply one (§G37.4). The
  gap is registered, not closed.
- ~~**`Ord` and `Inspect` do not derive yet.**~~ **All three derive as of §G42
  and §G43** (2026-09-09), so §2.3's headline — custom types and records as
  `Dict` keys — is true and `inspect` renders R5's format. This bullet is
  spent.
- **The rule is scoped by what the module can see the class, and inside `core`
  that is not everything.** `Eq` and `Ord` are `Basics`'s and every module
  imports `Basics`; `Inspect` is its own module's and is a default import only
  *outside* `core`, because it names `String` and everything `String` imports
  is beneath it. So `core`'s own transparent types derived `Inspect` only where
  the module wrote `import Inspect` — eight modules had to be given the import,
  and `Json.Decode.Error` did not derive because it holds a
  `Json.Encode.Value` (`m1b-classes.md` §G44), until `Value` got its instances
  (`m1b-json.md` §O13). A package outside `core` is
  unaffected: the class is in scope everywhere and the rule is unconditional.

### 2.2 Derived ordering semantics

- **Custom types:** by constructor declaration order first, then payload order.
- **Records:** Gren records are structural, so field *declaration* order is not
  a stable property of the type. Derived `Ord` compares fields in **alphabetical
  order by field name**, which is the only deterministic choice.
- **`String`:** codepoint order. Under D8 (UTF-8) byte order and codepoint order
  coincide, so the primitive instance is a plain byte comparison — a small
  free win from D8 that UTF-16 would not have given.

**Built as of §G42** (2026-09-09), and `corpus/accept/derive-ord` is where both
of the first two rules are pinned — the second by a record whose declaration
order and alphabetical order disagree, which is the only shape that can tell
them apart.

**`Bool` is the exception, and it is written rather than derived.** It is
declared `True | False`, so the first rule derives `True < False` while §7 asks
for `False < True`. `core` writes `instance Ord Bool` and §2.5's escape — a
manual instance in the defining module overrides the implicit derivation — is
what makes that legal. It is the first time that escape has been needed at a
*transparent* type (`m1b-classes.md` §G42.3), and the need is not a flaw in the
rule: declaration order is the only thing a derivation can read, and a type
whose declaration order disagrees with its meaning is what the escape is for.

### 2.3 Consequences worth stating

- **`==` on a function is a compile error**, not a runtime crash. This is the
  §3.3 payoff, and it is the single most visible correctness improvement.
  **Built** (D141, `m1b-classes.md` §G39); `corpus/reject/eq-on-a-function` is
  the program, and the message says that an instance is declared for a type
  constructor and a function is not one, rather than that one is missing.
- A record with a function field derives neither `Eq` nor `Ord` nor `Inspect`.
  That is correct, and it will surprise people; the error message needs to say
  *which field* caused it (D12).
- **`Bool` becomes orderable** (`False < True`), since it is an ordinary
  two-variant custom type under structural derivation. Elm's `comparable`
  excluded it. Harmless, and an improvement.
- **Custom types and records become `Dict`/`Set` keys.** The headline win.
- **How deep a derived comparison goes is a floor, not a promise of
  unlimited depth** (D331, D334, `m1b-classes.md` §G52). Every backend
  compares a derived structure at least **100,000 deep** when the recursion
  runs through one component of the type's own constructor — directly, as in
  `Link Chain`, or through that constructor's record, as in
  `Link { rest : Chain, value : Int }` — for `==` always, and for `compare`
  when that component is the last one §2.2 compares. Above the floor a backend
  may run out of stack where another does not, and that is not a divergence.
  Two things are below no floor: `compare` recursing into a component that
  §2.2 compares *before* another (moving it would change the order), and
  recursion through another instance — two named types (`type A = A B`,
  `type B = B A`), or `Maybe Chain` and `Array Chain` — which is a call to
  that instance. `corpus/accept/eq-deep-chain` and
  `ord-deep-chain` are the floor.

### 2.4 The class set is part of the published interface

Whatever instances a type ends up with — derived implicitly (§2.1) or supplied
by its module (§2.5) — the resulting **class set is published with the type**.
Downstream code needs it to know whether `Foo` can be a `Dict` key, and for an
abstract type it is the *only* way to know.

**This makes the class set a semver-relevant property**, which is a feature. For
a transparent type, adding a function field removes `Eq` from it, and that is a
breaking change to every downstream `Dict Foo v`. Gren already has the machinery
to catch this — `gren diff` / `gren bump` (`terminal/Package/Diff.hs`,
`Bump.hs`) — and it must be taught to compare class sets.

*Amended by D139* (`m1b-classes.md` §G37.2). **The published class set is the
published instances**, read the other way round: an instance for `Eq Foo` in
`Foo`'s module is the statement that `Foo` derives `Eq`, and
`Gren.Interface._instances` has carried it — transitively, per D122 — since
instances existed. Nothing had to be added to the interface, and what `gren
diff` has to be taught to compare is the instance map it already reads.

### 2.5 Abstract types do not implicitly derive

**Structure is the meaning only when structure is public.** An abstract type — one
whose constructors are not exposed — derives nothing implicitly. Its module
either writes instances or publishes none.

*What abstract is, exactly (`m1b-classes.md` §G25.2, written here by D653).* A
custom type is in one of three cases, by its module's `exposing` list:

| case | example | is it abstract? |
|---|---|---|
| exposed with its constructors | `exposing (UserId(..))` | no: transparent |
| exposed without them | `exposing (UserId)` | **yes** |
| not exposed at all | not in the list | no: transparent |

The third is transparent because the only code that can name a private type is
its own module, where its constructors are in view: its structure is public to
everyone who can see it. So it derives implicitly, as the first does, and
`@derive` on it is the same redundancy error (§8.1), whose message names which
of the two cases the type is in.

#### The evidence: Gren already needs this, and already does it by hand

Two kernel workarounds are load-bearing in Gren today, both for `Dict` and `Set`:

| Site | What it does | Why |
|---|---|---|
| `Gren/Kernel/Debug.js:90-107` | special-cases `Set_gren_builtin`, `RBNode_gren_builtin` so `toString` prints `Set [...]` / `Dict {...}` | the derived rendering would be red-black tree internals |
| `Gren/Kernel/Utils.js:38-48` | special-cases the same tags in `_Utils_eqHelp`, converting both sides to content lists before comparing | **the derived answer is wrong** |

The second is the important one. Two dictionaries with identical contents
inserted in different orders have **different tree shapes**, so structural
equality reports equal dictionaries as unequal. The special case exists to
correct that, not to prettify it.

Note also the `__PROD` variant of the equality hack: it cannot string-match,
because constructor tags become integers under `--optimize`, so it tests
`x.$ < 0`.

Four consequences:

1. This was never an `Inspect` concern — it hits `Eq` and `Ord` identically, on
   the same types.
2. It is a **correctness** requirement, not polish.
3. It is already load-bearing, for the two most-used data structures in the
   language.
4. **The existing mechanism cannot survive our decisions.** It is
   kernel-privileged and unavailable to any user package; §3.3 of `DESIGN.md`
   removes the runtime walker it patches; §3.5 removes the kernel splicer that
   injects it. There is no successor unless one is designed.

#### The rule

- **Transparent types** (records, custom types with exposed constructors) derive
  implicitly, per §2.1. Their structure is public, so structural semantics are
  the right default.
- **Abstract types** derive nothing implicitly. The defining module supplies
  instances, or the type has none and cannot be a `Dict` key, compared, or
  inspected.
- An abstract type whose structural derivation *is* correct
  (`type UserId = UserId Int`) asks for it explicitly — one line, rather than
  every abstract type having to remember to *suppress* a wrong one.
- A manual instance in the type's **defining module** overrides the implicit
  derivation. The orphan rule (D11) prevents anyone else from overriding.

This kills the silently-wrong-instance hazard at the root. The alternative —
implicit derivation everywhere plus an obligation to override — makes
correctness the opt-out, and `Dict` is proof that people will miss it.

~~**Implicit derivation is not implemented** (`m1b-classes.md` §G25.4,
2026-09-08).~~ **Built** (D139, §G37, 2026-09-08). A transparent type derives
`Eq` without asking, and across a module boundary. What §G25.4 priced — each
component type's class set published per type, with a fixpoint over the import
graph — turned out to be already in the interface, which §G37.2 records.

The rule's reach is larger than the type it is applied to, and §G41.3 is the
measurement: writing `Eq (Dict k v)` made `gren-lang-node`'s
`ChildProcess.EnvironmentVariables` — a transparent type with a
`Dict String String` payload — start deriving `Eq`, having derived nothing
while its component had no instance.

#### Interim, under D10

~~Until user-written instances are implemented, `core`'s abstract types
(`Dict`, `Set`, and any others) get **compiler-provided instances from a
privileged list**, exactly as the primitives do.~~ **Never built, and it is not
wanted** (§G41, 2026-09-09). User-written instances arrived first: `Dict` and
`Set` write ordinary ones, in Gren, in their own modules, with nothing
privileged about them. The privileged list this paragraph proposed would have
been a third thing to delete.

#### Syntax

**Settled — see §8.** `@derive(Eq, Ord, Inspect)` on the type declaration says
"this abstract type derives structurally"; `instance Inspect Path where …` says
"here is my `Inspect` for it".

---

## 3. What changes in `core`

| Today | Under this spec |
|---|---|
| `(==) : a -> a -> Bool` | `Eq a => a -> a -> Bool` |
| `compare : comparable -> comparable -> Order` | `Ord a => a -> a -> Order` — **done** (§G29) |
| `min`, `max : comparable -> …` | `Ord a => …` — **done** |
| `clamp : comparable -> …` | `Ord a => a -> a -> a -> a` — **done**, and it never needed `Num` |
| `(<) (>) (<=) (>=)` on `comparable` | `Ord a => a -> a -> Bool` — **done** |
| `Dict.get : comparable -> Dict comparable v -> Maybe v` | `Ord k => k -> Dict k v -> Maybe v` — **done** |
| `Set.member : comparable -> Set comparable -> Bool` | `Ord a => a -> Set a -> Bool` — **done** |
| `pow : number -> number -> number` | `Num a => a -> a -> a` — **done** (§G32), with `add`, `sub`, `mul` and `negate`. `add`, `sub`, `mul` and `negate` are `Num`'s **methods** as of D144 (`m1b-int.md` §I11), one instance body per member; `pow` is still one function over `Math.pow` because A7's rule is written code and not a primitive |
| `fdiv : Float -> Float -> Float` | `Fractional`'s **method** — **done** (D145, `m1b-int.md` §I12), over `f64_div` |
| `idiv : Int -> Int -> Int` | `Integral`'s **method** — **done** (D145), over `i32_div`, with A3's zero guard in Geng in front of it |
| `isNaN`, `isInfinite : Float -> Bool` | `Fractional`'s **methods** — **done** (D145), over `f64_isnan`/`f64_isinf`, which retires two more `Gren/Kernel/Basics.js` entries |
| `Math.remainderBy`, `Math.modBy : Int -> Int -> Int` | `Integral`'s methods **in `Basics`** — **done** (D145). A method lives in its class's module, so these left `Math`; `divFloor` joins them (A11) |
| `Bitwise.and`, `.or`, `.xor`, `.complement`, the three shifts | `Bits`'s methods, **in `Bitwise`** — **done** (D145). The spellings do not change; A4's clamp is Geng in front of the shift primitives |
| `append : appendable -> appendable -> appendable`, `(++)` | **kept, as a class method** — `class Appendable a where append : a -> a -> a`, with instances for `String` and `Array a`, and `++` is the method (**D138** amends D13; `m1b-classes.md` §G34) — **done** (§G35, §G36), `Gren.Kernel.Utils.append` deleted. *This row said "removed — `String.append`, `Array.append`" until D138, and those are the __reversed__ functions: `a ++ b` is `prepend`.* |
| `toFloat : Int -> Float` | replaced by an explicit conversion family (§4) |
| `Debug.toString : a -> String`, dev-only | `inspect : Inspect a => a -> String`, available everywhere (D16) — **done** (§G43), in a default-imported `Inspect` module, and **`Debug.toString` is deleted** (§G45). The kernel walker it called stays, because `Debug.log`, an incomplete `case` and the REPL all print a value of unconstrained type and have no instance to reach |

`Dict` and `Set` were the largest mechanical change — every signature in both
modules mentioned `comparable` — and it is **done** (§G29): 38 lines of `Dict`
and `Set` between them, which is 126 occurrences over four modules and no more.

The numeric half is **done** too (§G32) and is far smaller: eleven `number`s in
`Basics`, three `appendable`s, and one each in `Math` and `Bytes.Encode`.
Nothing mentions its numeric type as often as `Dict` mentions its key, which is
what §1.2's "membership is fixed by the compiler" implies and what an estimate
made by grepping for the word did not see.

**The signature count was the right measure and the wrong one.** D145 moved four
functions between modules and that is a smaller edit than any row above — six call
sites in `core`, one in `gren-format-lib` — but it is the edit that **cost two
corpus cases their `stock-gren` column**, because a case calling
`Math.remainderBy` cannot be compiled by a compiler whose `Math` still has it.
A case written with an operator pays nothing. For the rest of D2's migration:
prefer the operator (`m1b-int.md` §I12.6).

---

## 4. Numeric conversions

D2 introduces six numeric types where Gren had two, and `toFloat : Int -> Float`
no longer spans them.

**Proposal: explicit named conversions, no implicit widening.** This matches
Gren's existing refusal to coerce between `Int` and `Float`, and it keeps the
representation change visible at the call site — which matters more, not less,
once truncation and wrapping are possible.

The open question is where they live: a conversion function per module
(`Int64.fromInt`, `Float32.fromFloat`), which is verbose but explicit and
greppable; or a single closed `Convert` class, which is tidier but reintroduces
inference questions in exactly the place D11 wanted them closed. §6.

***Answered by `arithmetic.md` A10*** — per-module functions, because a
`Convert a b` class is multi-parameter and D11 rules that out. ***Built in half
2026-09-10*** (D150, `m1b-int.md` §I13): the module is the **sized** type's and
the name says the direction, so `Int64.fromInt` and `Int64.toInt` are a pair and
there is no `Int` module to hold the other half. `Int` and `Float` are
`Basics`'s types and `Basics` is imported unqualified by every program, which is
what rules out putting a bare `fromInt64` there.

---

## 5. Explicit non-goals for v1

Stated so they are refused rather than drifted into. The first is the one that
will be asked for immediately and repeatedly.

- **`Functor`, `Applicative`, `Monad`, and do-notation.** Once typeclasses
  exist, these are the first request. They are a much larger language-identity
  change than `Eq`/`Ord` — Elm refuses them deliberately, and `Maybe.andThen` /
  `Result.andThen` exist *because* of that refusal. Out of scope here, and a
  separate decision with its own design work.
- **User-written classes and instances** (D10 — later, additive). *Amended:*
  class and instance **declarations** land at M1b, restricted to first-party
  packages, so `core`'s abstract types get ordinary instances rather than a
  hardcoded list (§8.4). What stays deferred is lifting that restriction, and
  when it lifts it lifts for both (§8.3).

  Note that `Functor` / `Applicative` / `Monad` above are refused by the **kind
  system**, not by that restriction: Gren has no higher-kinded type variables, so
  they are not expressible even once anyone may declare a class.
- **Superclasses** (§1.3 — later, non-breaking).
- **Multi-parameter classes, functional dependencies, associated types** (D11).
- **A `Display` / `Show` class** distinct from `Inspect`. When it arrives it is
  **never derivable** — the Rust `Debug` / `Display` split. User-facing text is a
  deliberate authoring act; debug rendering is not.
- **Implicit numeric widening** (§4).

---

## 6. Sub-decisions — **all closed at M0**

1. ~~**Numeric conversions** — per-module functions or a closed `Convert`
   class?~~ **Per-module.** Forced rather than preferred: `Convert a b` is
   multi-parameter, which D11 rules out, and the single-parameter workaround
   needs one class per source type. `arithmetic.md` A10.
2. ~~**Is `^` really `Num`?**~~ **Yes**, `Num a => a -> a -> a`, covering both
   `2 ^ 3` and `2.0 ^ 0.5`. The integer case with a negative exponent truncates
   toward zero: `0` for every base except `1` and `-1`. `arithmetic.md` A7.
   **Built as a method 2026-09-10** (D145): `powInt` is square-and-multiply over
   the `i32` primitives and `powFloat` is one `Math.pow`. It is the one `Num`
   method with no primitive at either member, which is why it waited for the
   step that writes arithmetic in Geng.
3. ~~**`remainderBy` / `modBy` on unsigned types** — keep both or expose one?~~
   **Both**, and `divFloor` joins them so each pairing has its own division
   identity. They coincide on unsigned types and compile to the same code; a
   class member exists for every member type, so exposing one would mean
   splitting `Integral`. `arithmetic.md` A11. **Built 2026-09-10** (D145), in
   `Basics` rather than `Math`, with one `signsDisagree` helper serving both
   `divFloor` and `modBy`.
4. ~~Does `Inspect` bottom out on opaque types?~~ **Settled — see §2.5.**
   The surface syntax is now §8.

---

## 7. Testing obligations

Per `DESIGN.md` §8, these belong in the conformance corpus from the start:

- `==` on a function is rejected, with an error naming the offending position.
  **Written** as `corpus/reject/eq-on-a-function` (D141, §G39). `inspect` on one
  is rejected for the same reason and has no case of its own.
- A record with a function field derives none of the three classes, and the
  error names the field.
- Derived `Ord` on records is alphabetical by field name, not declaration order
  — the same record type written with fields in a different order compares
  identically. **Written 2026-09-09** in `corpus/accept/derive-ord` (§G42.4),
  as a record whose two orders disagree.
- Derived `Ord` on custom types follows constructor declaration order.
  **Written**, in the same case.
- `Bool` is orderable and `False < True`. **Written**, and it is the one thing
  in this list `core` had to supply by hand rather than derive: §2.2's rule
  applied to `type Bool = True | False` gives the opposite answer (§G42.3).
- A custom type works as a `Dict` key, round-tripping insert/get/remove.
  **Written**, and it is §2.3's headline: it did not compile until `Ord`
  derived.
- `String` ordering agrees with codepoint order across multi-byte UTF-8.
- The defaulting rule of §0: an exported polymorphic numeric constant with no
  concrete use compiles, and lands on `Int` / `Float` as specified.
- Adding a function field to a transparent record is reported by `geng diff` as
  a breaking change to its class set (§2.4).
- **Two `Dict`s with identical contents built by different insertion orders
  compare equal**, and inspect identically. `Dict`'s `Inspect` instance renders
  `keys` in order, so the second half follows from the first (§G43). This is the case Gren corrects by
  hand in `_Utils_eqHelp`; it is the regression test for §2.5. **The `Eq` half
  is written**, 2026-09-09, as `corpus/accept/eq-at-a-dict`
  (`m1b-classes.md` §G41): `core` declares `instance (Eq k, Eq v) =>
  Eq (Dict k v)` and `instance Eq a => Eq (Set a)`, both over the in-order
  traversal, which is canonical where the tree shape is not. The `inspect` half
  no longer waits on anything — `Inspect` has its module and `Dict` writes the
  instance (§G43) — and is **unwritten**: `corpus/accept/inspect-format` pins
  what one `Dict` renders as, and nothing yet pins that two built in different
  orders render alike.
- An abstract type with no declared instances cannot be used as a `Dict` key,
  and the error says so rather than reporting a missing structural component.

---

## 8. Instance and deriving syntax — **DECIDED**

This was the last item in §6, and it acquired three customers during M0:
`Dict`/`Set` (§2.5, where the derived answer is *wrong*), `Path`
(`portable-core.md` P6, where equality is platform-defined), and every other
abstract type in `core`.

Two syntactic jobs, different in kind, and the split is Rust's.

### 8.1 Derivation — an attribute

```gren
@derive(Eq, Ord, Inspect)
type UserId = UserId Int
```

Only meaningful on an **abstract** type. Transparent types derive implicitly
per §2.1, and `@derive` on one is a redundancy error rather than a no-op — the
whole point of §2.5 is that structure is the meaning only when structure is
public, and a transparent type has already said so.

Attributes rather than a `deriving` clause on the declaration, for consistency:
`ffi.md` F1 already establishes `@extern` as how this language annotates a
declaration, and having two unrelated annotation mechanisms would be worse than
the Haskell familiarity is worth.

### 8.2 Hand-written instances — a declaration

```gren
instance Ord Path where
    compare a b =
        ...

instance Inspect Path where
    inspect p =
        ...
```

Instances are **not named** and do not appear in `exposing`. They travel with
the type as its published class set (§2.4), which is what makes the class set a
semver-relevant property rather than an export decision.

A **class** does appear in `exposing`, by its upper-case name and like a type,
and **its methods travel with it** — `exposing (Eq)` publishes `eq`, and
`exposing (eq)` is an error naming the class instead (D121, `m1b-classes.md`
§G20.1). One name in the list, because a class whose methods are not exposed
cannot be used at all: instances are unnameable, so a method call is the only
way to reach one.

The tempting alternative was attributes for both — `@instance(Ord)` on an
ordinary function. It works perfectly *today*, because all three open classes
have exactly one method (`eq`, `compare`, `inspect`), and it falls apart the
moment D10 opens and a user writes a class with four methods that need
grouping. A declaration form is the shape that survives.

Cost, accepted: one new declaration form with its own layout rules, in a
language whose aesthetic is minimal syntax.

### 8.3 Who may declare a class — **DECIDED**

**Class declarations and instance declarations are gated together, always.**

They have to be. A user-declared class with no instances is inert: structural
derivation (§2.1) is defined only for `Eq`, `Ord` and `Inspect`, so a
hypothetical `class Hashable a` would have no instances at all until someone
could write one. Opening one capability without the other buys nothing.

So: **first-party only at M1b** (§8.4), and **open to everyone when D10 opens** —
classes and instances in the same step.

#### Why opening classes is less risky than it looks

§5 refuses `Functor`, `Applicative` and `Monad` as too large an identity change.
That refusal does **not** depend on this gate: **Gren has no higher-kinded type
variables.** `f a` where `f` is a variable is not expressible, so

```gren
class Functor f where
    map : (a -> b) -> f a -> f b
```

cannot be written no matter who is allowed to declare classes. The non-goal is
enforced by the kind system. What user classes actually admit is kind-`*`
abstractions — `Hashable`, `Monoid`, `ToJson`, `Default` — which are bounded and
useful.

The incremental machinery is small too. D11's orphan rule and Paterson
termination are required for user *instances* regardless; user *classes* add the
declaration syntax and an entry in the package interface (`packaging.md` K4) and
little else.

Cost, accepted: the constraint vocabulary becomes unbounded, and that vocabulary
is the main input to D12's error quality. `No instance for (Eq Foo)` is the
archetype of a bad Haskell error, and a fixed seven-class universe was the
cheapest possible mitigation. It is given up deliberately.

Rejected: seven classes forever (keeps the vocabulary tiny and the class system
exactly what it was introduced to be — a fix for `comparable` / `appendable` /
`number` — but gives up user abstraction entirely, so the typeclass investment
buys only derivation and numeric overloading); deferring the question (it is
D55-shaped, so the default drifts — `core` gets written against seven classes and
the path of least resistance later is whatever is already there).

### 8.4 What M1b implements — **DECIDED**

> **`docs/m1b-classes.md` is the execution brief**, written 2026-09-07: what
> this section's decisions cost against the Haskell that is actually on disk,
> measured, and in what order they have to land. The short version is that the
> two ends are in opposite states — Core carries `ClassDecl`, `InstanceDecl`,
> `Constraint` and `TForall vars constraints` already, and the frontend does
> not parse `=>` at all.

**Real instance declarations, restricted to first-party packages.**

§2.5 proposed a hardcoded privileged list for the interim, on the grounds that
the list already exists for `Int`, `String` and `Char`. That is amended, because
`core` needs `instance Eq a => Eq (Array a)` — a **recursive** instance, where
dictionary construction itself recurses. A hardcoded list can only special-case
that.

So M1b implements:

- instance declarations and `@derive`;
- enough resolution to discharge recursive instances like `Eq a => Eq (Array a)`;
- D11's Paterson-style termination check, with no escape hatch. **It is
  implemented by the grammar rather than by a pass** (§G22.2): nothing that
  parses can violate the conditions.

and rejects **class and instance declarations** outside first-party packages
(§8.3). "First-party" is the toolchain-distributed `core` or a package whose
identifier begins with `github.com/geng-language/` (`packaging.md` K7) — the same
shape of check `Pkg.isKernel` was, kept only until D10
opens (`syntax.md` S1.1). When D10 opens, **the restriction simply lifts** —
the orphan rule (D11) is the remaining piece, and it is a check on the
declaration site rather than new machinery.

Cost, accepted: M1b absorbs a real slice of D10 — a resolver and a termination
checker — on top of classes, D2, D8 and the `core` rewrite it already carries.
The alternative was writing the table twice, once hardcoded and again as
declarations, and leaving `core` unable to serve as the example of how instances
are written.

### 8.5 Corpus obligations

- `corpus/accept/derive-abstract` — an abstract type with `@derive(Ord)` works
  as a `Dict` key; one without it does not, and the error says so rather than
  reporting a missing structural component (§7). **Written 2026-09-07 for `Eq`
  rather than `Ord`** (`m1b-classes.md` §G25): `Ord` was not declared yet
  (§G24.2, and it is now — §G29), and a `Dict` key is a second thing again.
  What the case does check is the
  rule — three constructor shapes, a record payload compared field by field in
  alphabetical order, and two different constructors never equal.
  `corpus/reject/eq-without-derive` is the "one without it does not" half, split
  out because it is a rejection and cannot live in an accept case.
- `corpus/reject/derive-transparent` — `@derive` on a transparent type is a
  redundancy error. **Written 2026-09-07.**
- `corpus/accept/instance-recursive` — `Eq a => Eq (Array a)` resolves at
  several depths. **Waits for verb 7**: a corpus accept case is a third-party
  package by construction, so the instance it exercises has to be one `core`
  declares (`docs/m1b-classes.md` §G22.2). **And for verb 6** (§G23.6): the
  head resolves today, but the instance's own body calls the method at its
  context variable, which is the witness case.

  *__Verb 6 is done and the case is written another way__ (§G26, 2026-09-07):
  `corpus/accept/derive-parameterized` is a recursive instance nested two deep,
  because `@derive(Eq)` on `type Box a` writes one and a third-party package may
  write that. What still waits for verb 7 is a __hand-written__ recursive
  instance, and it waits only for `core` to have one.*

  *__Written 2026-09-08__ (§G29.7), against `instance Ord a => Ord (Array a)`,
  which is the first hand-written recursive instance `core` has. It earned its
  keep on the first run: every array comparison answered `GT`, because an
  instance method's body was elaborated without the module's top-level
  annotations and so called a constrained definition with no witness. Nothing
  in the type system can catch that — the elaborator not passing a witness is
  the elaborator's own job undone — and no earlier instance could have shown it,
  because every one of them is a single kernel call.*
- `corpus/accept/constrained-function` — a signature says `Eq a =>`, the body
  calls `eq` at `a`, and the caller passes the instance. **Written 2026-09-07**
  (§G26), in two modules so that the constraint crosses one — which is what
  caught the interface publishing a context-free annotation for a constrained
  function (§G26.4). `corpus/reject/method-at-unconstrained-variable` is the
  same file without the constraint, and its message names the variable and says
  what to write.
- `corpus/reject/instance-context-not-discharged` — an instance holds only where
  its own context does: `eq` on a `Box (Int -> Int)` has no answer even though
  `Box` has an instance. **Written 2026-09-07**, and it is the program §G23.6
  measured compiling and running.
- `corpus/accept/method-call` and `corpus/reject/method-no-instance` — a call
  that resolves, and one whose type has no instance. **Neither has a source to
  write**, for §8.3's reason and not for want of the feature: a corpus case is
  third-party, so no class is in scope for it to call a method of. Both are
  verified today by writing the class into `core` and reading the Core and the
  program's output (`docs/m1b-classes.md` §G23), and both become writable the
  day `core` declares a class of its own, which is verb 7.

  *__Verb 7 landed and both are written, under other names__ (D140, D141,
  §G38–§G40). `corpus/accept/eq-at-a-primitive` is the resolving call — `eq` at
  each of the five primitive instances `core` declares — and
  `corpus/reject/eq-without-derive` is the one whose type has no instance, which
  it reaches by being an abstract type that did not ask (§2.5). Neither is named
  `method-*` because neither is about the mechanism in the abstract any more:
  the class is `Eq`, the instances are the ones `core` ships, and the error names
  the class and the type rather than reporting something structural, which is
  what this line asked for.*
- `corpus/reject/instance-nontermination` — an instance violating the Paterson
  conditions is rejected, with an error naming the offending constraint.
  **Amended 2026-09-07: there is no source to write.** A constraint's argument
  is a variable by grammar and an instance head is a constructor applied to
  arguments, so every constraint an instance can carry is already strictly
  smaller than its head — the conditions hold for everything that parses, and
  the nearest program is refused for its head instead. §G22.2 says what would
  make the check real again.
- `corpus/reject/instance-third-party` — an instance declared outside a
  first-party package is rejected at M1b, with an error that says it is a
  restriction rather than an error in the code. **Written 2026-09-07**, and the
  gate is checked before the class name is resolved: nothing ships a class yet,
  so resolving first would report a missing class every time (§G22.5).
- `corpus/reject/class-third-party` — likewise for a class declaration (§8.3).
  **Written 2026-09-07**, and it is the gate rather than an interim rejection.
- `corpus/reject/higher-kinded-class` — `class Functor f where map : (a -> b) ->
  f a -> f b` stays rejected after D10 opens. **Written 2026-09-07**, and it
  rejects one level below where this section said it would: the type grammar
  has no application of a lower-case name, so `f a` is a **syntax** error and
  there is nothing for a kind checker to see. A stronger guarantee and a worse
  message; `docs/m1b-classes.md` §G20.4.

### 8.6 An instance is global, not exported — **DECIDED** (D114)

`Gren/Interface.hs` publishes four maps — `_values`, `_unions`, `_aliases`,
`_binops` — each keyed by name and each cut down by `restrict` to the module's
export list. **An instance fits none of that**, and the reason is worth stating
next to §8.3 rather than leaving it to be discovered: a module that declares
`instance Eq a => Eq (Array a)` makes that true for every module that
transitively depends on it, whether or not anything is named in an `exposing`
list. There is no such thing as a private instance, and no such thing as
importing one.

So the interface grows a fifth field that `restrict` does not restrict, and a
module's instance environment is assembled from the **transitive closure** of
its dependencies rather than from its direct imports.

**D122 (2026-09-07): that field holds the closure, not the module's own
instances.** What a module publishes is what it makes visible — its own plus
its imports' — so assembling the closure is a union over direct imports at the
one place interfaces are made, and nothing in the build graph has to know that
instances exist. `docs/m1b-classes.md` §G22.3 also says why an *import* closure
is the right closure at all: a module that can mention a type imports the
module declaring it, and an instance lives with its type — which is the orphan
rule again, so D122 is a second thing that depends on D11 arriving with D10.

**That makes §8.3's first-party restriction load-bearing rather than
conservative.** Two packages declaring conflicting instances for the same
class and type is the classic failure, and D11's orphan rule is what rules it
out — but D54 defers the orphan rule to D10's opening. The reason that is safe
in the meantime is precisely §8.3: instances outside first-party packages are
*rejected* at M1b, so the closure cannot contain a conflict in the first place.
When D10 opens, the orphan rule has to be there, because the restriction that
is standing in for it will not be. `docs/m1b-classes.md` §G6 is where this was
found.
