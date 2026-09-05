# The `core` class hierarchy

Status: **draft spec, for review.** This is the M0 blocker identified in
`DESIGN.md` §10: D10 says `core` is written against constrained signatures now
even though instance *resolution* is implemented later, so the classes have to
be pinned before a line of `core` is written.

Governing decisions: **D2** (sized integers), **D9** (monomorphization
terminates), **D10** (typeclasses are the direction; derivation-only in the
interim), **D11** (tractable subset), **D12** (constraint provenance), **D13**
(`comparable` → `Ord`, `appendable` dropped), **D16** (`inspect` available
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

This is rare in practice — whole-program monomorphization from `main` resolves
almost everything concretely, and Geng has no `read`-shaped function to generate
Haskell's classic ambiguities (`String.toInt : String -> Maybe Int` is
monomorphic). It is needed for exported polymorphic numeric constants and for
REPL expressions.

**D11 should be amended to "a closed mechanism with one fixed defaulting rule."**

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

---

## 1. The classes

Six, in two groups.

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
```

`==` and `/=` desugar to `eq`; `<`, `>`, `<=`, `>=`, `max`, `min`, `clamp`
desugar to `compare`.

**`Inspect` is permanently derivation-only**, unlike `Eq` and `Ord`. Its output
format is documented as unstable (D16), and a user-overridable instance would
undercut that. Users wanting controlled output write an ordinary function; a
separate `Display` class is a later decision, not this one.

### 1.2 Closed classes — compiler-known membership

```gren
class Num a          -- Int, Int64, UInt32, UInt64, Float, Float32
    (+), (-), (*), negate, abs, (^)

class Integral a     -- Int, Int64, UInt32, UInt64
    (//), remainderBy, modBy

class Fractional a   -- Float, Float32
    (/), isNaN, isInfinite
```

Membership is fixed by the compiler; users cannot add instances, now or later.

**Closed classes pay no superclass cost.** `Integral a` implies `Num a` and
`Fractional a` implies `Num a`, but because membership is known by construction
the solver needs no entailment rule for it — it is a table lookup, not
inference. This is the main reason to keep the numeric classes closed even after
D10 opens the others.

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

Derivation is **implicit and structural**: a type derives `C` iff every
component type derives `C`. No `deriving` clause is written.

| Type | Derives `C` when |
|---|---|
| primitive (`Int`, `Float`, `String`, `Char`, `Bool`, sized ints) | compiler-provided instance |
| record | every field type derives `C` |
| custom type | every variant payload derives `C` |
| `Array a` | `a` derives `C` |
| function | **never**, for `Eq`, `Ord`, `Inspect` |
| opaque type from another package | the package publishes the derivation (§2.4) |

Recursive and mutually recursive types are handled coinductively — assume the
group derives `C`, check the components, and the assumption stands if nothing
contradicts it. Termination follows from D9: type structure cannot grow
unboundedly, so structural derivation cannot diverge.

### 2.2 Derived ordering semantics

- **Custom types:** by constructor declaration order first, then payload order.
- **Records:** Gren records are structural, so field *declaration* order is not
  a stable property of the type. Derived `Ord` compares fields in **alphabetical
  order by field name**, which is the only deterministic choice.
- **`String`:** codepoint order. Under D8 (UTF-8) byte order and codepoint order
  coincide, so the primitive instance is a plain byte comparison — a small
  free win from D8 that UTF-16 would not have given.

### 2.3 Consequences worth stating

- **`==` on a function is a compile error**, not a runtime crash. This is the
  §3.3 payoff, and it is the single most visible correctness improvement.
- A record with a function field derives neither `Eq` nor `Ord` nor `Inspect`.
  That is correct, and it will surprise people; the error message needs to say
  *which field* caused it (D12).
- **`Bool` becomes orderable** (`False < True`), since it is an ordinary
  two-variant custom type under structural derivation. Elm's `comparable`
  excluded it. Harmless, and an improvement.
- **Custom types and records become `Dict`/`Set` keys.** The headline win.

### 2.4 Opaque types — the one place derivation is not automatic

A package exposing `type Foo` without its constructors hides the structure, so
downstream code cannot derive anything for it. The package must publish which
classes `Foo` satisfies as part of its interface.

Since derivation is implicit (§2.1), the compiler can *compute* the class set
from the underlying definition — no new syntax is needed at the definition site.
The class set becomes part of the published package interface.

**This makes the derived class set a semver-relevant property**, which is a
feature: adding a function field to a record inside an opaque type silently
removes `Eq` from it, and that is a breaking change to every downstream
`Dict Foo v`. Gren already has the machinery to catch this — `gren diff` /
`gren bump` (`terminal/Package/Diff.hs`, `Bump.hs`) — and it must be taught to
compare class sets.

---

## 3. What changes in `core`

| Today | Under this spec |
|---|---|
| `(==) : a -> a -> Bool` | `Eq a => a -> a -> Bool` |
| `compare : comparable -> comparable -> Order` | `Ord a => a -> a -> Order` |
| `min`, `max : comparable -> …` | `Ord a => …` |
| `clamp : comparable -> …` | `Ord a => …` |
| `(<) (>) (<=) (>=)` on `comparable` | `Ord a => a -> a -> Bool` |
| `Dict.get : comparable -> Dict comparable v -> Maybe v` | `Ord k => k -> Dict k v -> Maybe v` |
| `Set.member : comparable -> Set comparable -> Bool` | `Ord a => a -> Set a -> Bool` |
| `pow : number -> number -> number` | `Num a => a -> a -> a` |
| `fdiv : Float -> Float -> Float` | `Fractional a => a -> a -> a` |
| `idiv : Int -> Int -> Int` | `Integral a => a -> a -> a` |
| `isNaN`, `isInfinite : Float -> Bool` | `Fractional a => a -> Bool` |
| `append : appendable -> appendable -> appendable`, `(++)` | **removed** — `String.append`, `Array.append` |
| `toFloat : Int -> Float` | replaced by an explicit conversion family (§4) |
| `Debug.toString : a -> String`, dev-only | `inspect : Inspect a => a -> String`, available everywhere (D16) |

`Dict` and `Set` are the largest mechanical change — every signature in both
modules mentions `comparable`.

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

---

## 5. Explicit non-goals for v1

Stated so they are refused rather than drifted into. The first is the one that
will be asked for immediately and repeatedly.

- **`Functor`, `Applicative`, `Monad`, and do-notation.** Once typeclasses
  exist, these are the first request. They are a much larger language-identity
  change than `Eq`/`Ord` — Elm refuses them deliberately, and `Maybe.andThen` /
  `Result.andThen` exist *because* of that refusal. Out of scope here, and a
  separate decision with its own design work.
- **User-written instances** (D10 — later, additive).
- **Superclasses** (§1.3 — later, non-breaking).
- **Multi-parameter classes, functional dependencies, associated types** (D11).
- **A `Display` / `Show` class** distinct from `Inspect` (§1.1).
- **Implicit numeric widening** (§4).

---

## 6. Open sub-decisions

1. **Numeric conversions** — per-module functions (`Int64.fromInt`) or a closed
   `Convert` class? §4. Leaning per-module: it keeps D11's closure intact.
2. **Is `^` really `Num`?** `pow` on integers with a negative exponent has no
   good answer. Options: keep it in `Num` and define negative exponents as a
   crash or as `0`; split into `Integral`-safe `powInt` plus `Fractional` `(**)`.
   Gren currently ducks this by having `number` cover both.
3. **`remainderBy` / `modBy` on unsigned types** — the two differ only for
   negative operands, so on `UInt32`/`UInt64` they coincide. Keep both in
   `Integral` for uniformity, or expose one?
4. **Does `Inspect` bottom out on opaque types it cannot see into?** A package
   may want `inspect` on its opaque type to print something meaningful rather
   than `<Foo>`. Since `Inspect` is permanently derivation-only (§1.1), the
   package cannot supply one. This may be the one case that justifies an
   exception — or the argument for a `Display` class after all.

---

## 7. Testing obligations

Per `DESIGN.md` §8, these belong in the conformance corpus from the start:

- `==` on a function is rejected, with an error naming the offending position.
- A record with a function field derives none of the three classes, and the
  error names the field.
- Derived `Ord` on records is alphabetical by field name, not declaration order
  — the same record type written with fields in a different order compares
  identically.
- Derived `Ord` on custom types follows constructor declaration order.
- `Bool` is orderable and `False < True`.
- A custom type works as a `Dict` key, round-tripping insert/get/remove.
- `String` ordering agrees with codepoint order across multi-byte UTF-8.
- The defaulting rule of §0: an exported polymorphic numeric constant with no
  concrete use compiles, and lands on `Int` / `Float` as specified.
- Adding a function field to a record inside an opaque type is reported by
  `geng diff` as a breaking change (§2.4).
