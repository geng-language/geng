# Classes in the Haskell frontend

Status: **the class work is built.** The brief is §G1–§G12, written 2026-09-07
and left as written; the work is §G13–§G46, D111–D142 and D158. Constraints
parse, witnesses elaborate, `Eq`, `Ord` and `Inspect` derive, the `SuperType`
enum is four closed classes, §0's defaulting rule fires in three places, and the
specializer erases witnesses — verbs 1 through 6. **Verb 7 is done**: `core`
is rewritten against the new signatures, against `Int` (D2, `m1b-int.md`) and
against `String` (D8, `m1b-str.md`, finished 2026-09-13 at §T23);
`Debug.toString` is deleted (§G45) and `Debug.log` carries `Inspect a =>`
(§G46). §G47–§G49 are the pre-M2 review's: the register closed out, D169 and
D170 decided, and **D170 built** — a literal at a type variable is `fromInt`
through the witness, a literal pattern at one is refused (D172) — and **D157
built** (§G50), which closes the last of D149's hole and the M1b blocker it was. The rest of what is left is in
`docs/open-items.md` rather than here, including the two the review added,
`Source` (D71) and `geng protobuf` (K5), neither of which is a class.
*(This line said "Nothing is built" until 2026-09-12, which had been false since
§G19. `m1b-int.md`'s status had the same drift and 7a1cf9b fixed it there.)*

This is M1b's spine. `DESIGN.md` §5 names the milestone **"Classes in the
Haskell fork"** and gives it seven verbs — parse `Eq a =>` constraints,
elaborate witnesses, derive instances structurally, replace the `SuperType`
enum with closed `Num`/`Integral`/`Fractional`, implement the defaulting rule,
specialize for JS, and rewrite `core` against the new signatures, `Int` and
`String` — plus two the review added: `Source` on the JS runtime (D71) and
`geng protobuf` with a Geng runtime library (K5). `Task.bracket`, `finally`,
`concurrent` and `race` were a bolt-on that D57 scheduled into M1b and are done
(`m1b-bracket.md`); this is the rest of it.

Governing decisions: **D10** (classes are derivation-only in v1, opening later
is additive), **D11** as amended by `classes.md` §0 (a closed mechanism with
**one fixed defaulting rule**), **D53** (`@derive` and `instance` syntax),
**D54** (M1b implements real instance declarations, restricted to first-party
packages, with recursive resolution and a Paterson termination check), **D70**
(who may declare a class), **D9** and **R1** (full monomorphization, which is
what a class *becomes* on the way out), **D41**/**C11** (Core→Core passes are
Haskell through M1b, and the golden test compares **pre-pass** Core), **D22**
(M1 is split because this is typechecker surgery), **D2** and **D8** (the `Int`
and `String` rewrites that ride along), **D86** (the fork has two frontends and
both parse the language).

**What the deliverable is.** Not "the compiler accepts `Eq a =>`". It is
**`core` written against constrained signatures and published**, which is the
one thing M1a deliberately deferred and the reason `core` has stayed
unpublished. Everything below is scoped by what that sentence needs.

---

## G1 · The IR is finished and the frontend has not started

The two ends of this milestone are in opposite states, and it is worth being
precise about which, because it changes what the work is.

**Core already carries classes, completely.** `Core/AST.hs` has `ClassDecl`
with its methods and an `Openness`, `InstanceDecl` with its head, its methods
and an `Origin` of `Derived` or `Written`, `Constraint = CClass QualName Type`,
and `TForall ![Name] ![Constraint] !Type`. `Core/Pretty.hs` prints them,
`Core/Wire/Encode.hs` and `Core/Wire/Decode.hs` round-trip them, and
`schema/geng/core/v5.proto` has had `ClassDecl`, `InstanceDecl`, `Openness` and
`Constraint` since C10 was written. `Core.Module` has `_moduleClasses` and
`_moduleInstances` fields.

Both fields are `[]`. `Core/Lower/Module.hs:76` sets them so, and
`Core/Lower/Type.hs:70` lowers every annotation to `TForall vars [] …` under a
comment that says why:

> The constraint list is empty and stays empty until M1b: D10's constraints do
> not exist in the language yet, and Gren's `number`, `comparable` and
> `appendable` arrive here as ordinary type variables whose names happen to be
> special. Turning those into `Core.CClass` is M1b's `SuperType` work, not
> something to guess at now.

So the IR, the serializer, the schema, the pretty-printer and the golden test
all have a place for classes already, and nothing downstream of Core has to be
designed. **This milestone fills three empty lists.**

**The frontend has not started, and it fails earlier than expected.** A
one-line probe against the fork:

```gren
same : Eq a => a -> a -> Bool
same x y =
    x == y
```

```
-- EXPECTING DEFINITION ---
4| same : Eq a => a -> a -> Bool
               ^
```

That is the *parser*, not the typechecker. `Parse/Type.hs` (181 lines) parses a
type expression and stops at `=>` because nothing in `Src.Type_` can hold what
follows. The first verb of the milestone is untouched, and the work starts one
layer earlier than `DESIGN.md`'s "typechecker surgery in `Type/Type.hs`,
`Type/Constrain/`, `Type/Solve.hs` and much of `Reporting/`" suggests.

## G2 · What is on disk, measured

| | lines | what it is |
|---|---|---|
| `Parse/Type.hs` | 181 | the type-expression parser; four callers parse annotations through `Type.expression` |
| `Parse/Declaration.hs` | 265 | where a top-level annotation and a `type`/`type alias` are parsed; where `class`, `instance` and `@derive` would go |
| `AST/Source.hs` | — | `Src.Type_` has six constructors and no constraint; `Src.Value` carries `Maybe (Type, comments)` |
| `Canonicalize/Type.hs` | 103 | `Src.Type` → `Can.Type` |
| `AST/Canonical.hs` | — | `Can.Type` has five constructors and no constraint; `Can.Annotation = Forall FreeVars Type` |
| `Type/` | 3,482 | the whole inference engine, ten files |
| `Type/Constrain/Expression.hs` | 658 | where an annotation becomes constraints |
| `Reporting/Error/Type.hs` | 1,814 | 26 lines name `Super`, 25 more name one of the four |
| `Gren/Interface.hs` | 217 | `_values`, `_unions`, `_aliases`, `_binops` — and no instances |
| `Core/Lower/Type.hs` | 98 | emits `TForall vars [] …` |
| `Core/Lower/Module.hs` | 377 | sets `_moduleClasses = []`, `_moduleInstances = []` |

**`SuperType` is 106 references across seven files** — `Type/Type.hs`,
`Type/Unify.hs`, `Type/Solve.hs`, `Type/Occurs.hs`, `Type/Error.hs`,
`Reporting/Error/Type.hs`, and the fork's own `Core/Lower/Type.hs`. That is the
number to hold in mind when reading "replace the `SuperType` enum": it is not a
data-type swap, it is 106 sites.

**`core` is 30 modules and 15,421 lines of Gren, plus 17 kernel JavaScript
files.** The three magic type variables appear **246 times** across **20 of the
30 modules** — `number` 116, `comparable` 126, `appendable` 4, `compappend` 0.
Every one of those is a signature that changes.

**There is no defaulting anywhere.** `grep -ri default Type/` returns nothing.
`classes.md` §0's rule is new machinery with no existing shape to extend, which
is the opposite of the `SuperType` situation and wants a different kind of
care.

**The second frontend is 4,950 lines.** `gren-lang/compiler-common` is the
Gren-language parser `geng fmt` reads with (D86), 21 modules, and its
`Compiler/Parse/Type.gren` is 254 lines against the Haskell's 181. Every syntax
addition here lands twice, and `harness/fmt.py` is the gate that says they
agree. §G9.

## G3 · How the magic works today, and why that is the hard part

Gren has three constrained type variables and they are **name-based magic in
both directions**.

Going in: `Type/Solve.hs:458` reads a type variable's *name* and, if
`Name.isNumberType` says it starts with `number`, makes it a
`FlexSuper Number`. `Data/Name.hs` has `isNumberType`, `isComparableType`,
`isAppendableType` and `isCompappendType`, each a prefix test.

Coming out: `Type/Type.hs:522`'s `getFreshSuperName` invents the names back —
`number`, `number2`, `comparable`, `appendable` — so an error message can talk
about them.

In between, `SuperType` is a four-constructor enum — `Number`, `Comparable`,
`Appendable`, `CompAppend` — living **inside `Content`**, the payload of a
unification variable:

```haskell
data Content
  = FlexVar (Maybe Name.Name)
  | FlexSuper SuperType (Maybe Name.Name)
  | RigidVar Name.Name
  | RigidSuper SuperType Name.Name
  | Structure FlatType
  | Alias ModuleName.Canonical Name.Name [(Name.Name, Variable)] Variable
  | Error
```

That is the crux of the milestone, and it is worth stating plainly rather than
discovering during the work:

> **A constraint is currently a property of a *variable*, resolved by
> unification. A class constraint is a property of a *type*, resolved by a
> solver that runs alongside unification and can fail for reasons unification
> has no vocabulary for.**

`Type/Unify.hs` knows how to unify `FlexSuper Number` with `Int` because
membership is four hardcoded cases. It does not know how to ask "does
`Array (Maybe Int)` have an `Eq` instance", because that question needs the
instance environment, recursion, and a termination argument — D54's three
bullets, none of which is unification.

Two consequences the plan has to absorb. **Constraint solving is a second
phase**, deferred until a variable's structure is known, which means carrying
unsolved constraints through `Type/Solve.hs`'s rank-based generalization —
the part of the engine that is genuinely subtle. And **`CompAppend`
disappears**: it exists only because `comparable` and `appendable` can be
wanted at once, and `(Eq a, Ord a) => …` (§1.3) says that in the language
instead.

## G4 · The seven verbs, priced

Ordered by what each depends on rather than by `DESIGN.md`'s sentence order.

### 1. Parse constraints, and the two new declarations

`Src.Type_` gains nothing; the **annotation** does. A constraint is not part of
a type, it qualifies one, and `Can.Annotation = Forall FreeVars Type` already
has the shape — `FreeVars = Map Name ()`, a set of bound variables whose payload
is unit. **That unit is where the constraints go**: `Map Name [Class]`. 38
references to `FreeVars` across the compiler is the blast radius, and most of
them are `Map.keys`.

Also parsed here: `class`, `instance` and `@derive` (D53), in
`Parse/Declaration.hs`. Nothing in `Parse/` handles `@` today.

*Cost: small, and doubled by §G9.*

### 2. Replace `SuperType` — 106 sites

The enum becomes a class name and membership becomes a lookup. `classes.md`
§1.2 keeps `Num`, `Integral`, `Fractional` and `Bits` **closed**, and that is
the load-bearing simplification: closed membership is a table, not inference,
and needs no superclass entailment even though `Integral a` implies `Num a`.

`Appendable` has no successor and is barely there: `++` is dropped by **D13**,
and the four `appendable` occurrences measured in §G2 are *one signature and its
doc comment* — `Basics.append : appendable -> appendable -> appendable`. A
quarter of the magic deletes rather than migrates, and it is the quarter that
would otherwise have needed a class with two instances and no third.

*Cost: the single largest mechanical change in the milestone, and the one most
likely to be underestimated because "replace an enum" sounds like a type
signature.*

### 3. Elaborate witnesses

New. The instance environment, resolution including the recursive case
(`Eq a => Eq (Array a)`), and D11's Paterson termination check with no escape
hatch (D54).

*Cost: the largest new-code item, and the one with no existing shape to copy.*

*Two of the three turned out to belong elsewhere. The Paterson check has
nothing left to reject once a head is a constructor applied to arguments
(§G22.2), and the recursive case is the witness case rather than a deeper
lookup, so it is verb 6's (§G23.6).*

### 4. Derive instances structurally

`@derive` on a declaration; the structural rule of `classes.md` §2.1; §2.5's
rule that abstract types do **not** implicitly derive, which is a correctness
requirement rather than a convenience. Output is `InstanceDecl` with
`Origin = Derived`, which Core already distinguishes from `Written`.

*Cost: moderate, and it is the part `core` uses most.*

### 5. The defaulting rule

New, `classes.md` §0. An unresolved `Num a` defaults to `Int`, an unresolved
`Fractional a` to `Float`, a variable constrained by both `Fractional` and
`Integral`/`Bits` is a type error, and a variable that is unresolved and not
defaultable is an ambiguity error naming the variable (D12).

§0 is emphatic that this is **not** a corner case — `inspect (1 + 2)`,
`Array.length [1, 2, 3]` and `1 < 2` are all ambiguous, and monomorphization
cannot help because it runs after type checking. It runs at generalization
time, which is `Type/Solve.hs`, which is the file with the ranks in it.

*Cost: small in code, high in placement risk.*

### 6. Specialize for JS

D9 and R1 monomorphize; C11 says the pass is Haskell at M1b and Geng at M2, and
D41 accepts writing it twice. The pass consumes `_moduleClasses` and
`_moduleInstances` and hands the backend monomorphic Core — which is why
`Generate/CoreJS.hs` mentions neither, and why that silence is correct rather
than a gap. The golden test compares **pre-pass** Core (C11), so the classes
are visible to it and invisible to the backend.

*Cost: large, and the one item that could be deferred behind dictionary-passing
if the schedule demands it — at the cost of R1's bundle-size claim, which
§G12 leaves open.*

### 7. Rewrite `core`

246 magic type variables across 20 modules, plus D2's `Int` (four integer types,
wrapping, the `checked*` family), D8's opaque `String`, `Char.fromCode` becoming
`Maybe`, the `Math` split, the module departures of P2, and `Console`. This is
where the corpus turns green.

*Cost: the longest single item by wall-clock, and almost entirely mechanical
once 1–6 exist.*

## G5 · The order, and the one place it is forced

1–2 first and together: the parser has nothing to produce until `Content` has
somewhere to put it, and `SuperType` has nothing to become until the parser can
name a class. 3 and 4 next, in either order, though 4 is easier to test because
`core` is full of derived instances and empty of written ones. 5 after 3,
because defaulting is a decision about *unsolved constraints* and there are
none until there is a solver. 6 after 5, because a specializer needs every type
closed. 7 last, and it is the only item that cannot be partially landed: `core`
does not compile halfway.

**The forced constraint is that 7 cannot be split from 2.** The moment
`SuperType` stops meaning `number`, every one of the 246 sites in `core` is a
compile error, and `core` is what the compiler is built against
(`gren.json` takes it as a `local:` path, `m1a-fmt.md` §F10). So there is a
window in which nothing builds, and it closes only when both ends are done. The
mitigation is to make it short and to know it is coming, not to pretend it is
avoidable.

## G6 · Instances have to cross a module boundary, and nothing carries them

`Gren/Interface.hs` publishes four maps — `_values`, `_unions`, `_aliases`,
`_binops` — keyed by name and restricted by the module's export list. Instances
fit none of that, for a reason worth stating: **an instance is not exported, it
is global.** A module that defines `instance Eq a => Eq (Array a)` makes that
true for every module that transitively depends on it, whether or not anything
is named in an `exposing` list.

So `Interface` grows a fifth field that `restrict` does not restrict, and the
instance environment is assembled from the transitive closure of a module's
dependencies rather than from its direct imports. D11's orphan rule is what
keeps that sound, and D54 defers the orphan rule to D10's opening — which is
safe only because instances outside first-party packages are *rejected* at M1b
(§8.3), so the closure cannot contain a conflict.

**That is a real dependency between two decisions that are written far apart**,
and it is the reason §8.3's restriction is load-bearing rather than
conservative. Worth a sentence in `classes.md` when this lands.

## G7 · What `core` needs from itself

`classes.md` §8.4's argument for real instance declarations at M1b is that
`core` needs `instance Eq a => Eq (Array a)` and a hardcoded privileged list
cannot express a recursive instance. The measurement backs it: `Array`, `Dict`,
`Set`, `Maybe`, `Result`, `Json.Decode` and `Json.Encode` all appear in the
20-module list, and the container types among them are exactly the recursive
cases.

`Dict` and `Set` are the sharp ones. Their keys become `Ord k` (P2's module
table), which means `Dict.insert : Ord k => k -> v -> Dict k v -> Dict k v` —
a constraint on a data structure's every operation, and the first place a
Geng program will *feel* classes rather than merely typecheck against them.

## G8 · Two corpus divergences that are class questions, not arithmetic ones

Nine of the corpus's twenty-one accept cases diverge, and they are the M1b work
list written as tests. Seven are D2/D8/U2. **Two are this document's**:

- `accept/float-eq-total` — `Ord Float` is not antisymmetric on stock, because
  `compare` is JS `<`. A2 makes the derived ordering total.
- `accept/float-nan-dict-key` — a NaN key makes `Dict` lose entries it still
  lists, which is the same defect seen through a container.

Both flip when `Ord` is a real class with a derived instance for `Float` that
`arithmetic.md` A2 specifies, rather than when `Int` changes width. Worth
separating, because they will otherwise look like they are waiting on D2 and
they are not.

`accept/char-fromcode-invalid` is skipped waiting on `char-fromcode-maybe`,
which is one signature in verb 7.

`classes.md` §8.5 names seven more cases, none written:
`accept/derive-abstract`, `reject/derive-transparent`,
`accept/instance-recursive`, `reject/instance-nontermination`,
`reject/instance-third-party`, `reject/class-third-party`, and
`reject/higher-kinded-class` — the last of which must fail as a **kind** error
and stay failing after D10 opens, which is a different assertion from the other
two rejections and is why it is listed separately.

## G9 · Everything syntactic lands twice

D86 gave the fork a second frontend: `gren-lang/compiler-common`'s Gren-language
parser, 21 modules and 4,950 lines, which `geng fmt` reads with and which
`harness/fmt.py` holds to agreement with the Haskell one. `class`, `instance`,
`@derive` and `=>` are four syntax additions, and each has to be parsed,
represented, formatted and round-tripped in both.

This is a cost and it is also the milestone's best early warning. §F10 recorded
that the two parsers disagreeing is how `core#138` and `core#144` were found;
constraint syntax is the first thing since the fork began that adds *new*
grammar to both, and `harness/fmt.py` will say so the first time they differ.
The formatter's own rule (D62 — where a construct may be flat or expanded the
author's choice is preserved) has to be decided for a constraint list before
any of it is written down.

## G10 · What stops being true when this lands

**Stock Gren stops being an oracle.** `DESIGN.md` §9: D2, D8 and the class
signatures deliberately diverge, and from that point cross-backend agreement is
all the harness proves — four backends agreeing on a wrong answer is a passing
test. The corpus's answer is `docs/arithmetic.md`'s tables, which is why they
were written first.

The harness should say this rather than leave it in a document: `stock-gren`'s
role changes from *oracle* to *record of where the fork went*, and the target's
docstring already anticipates it ("it stops being an oracle at M1b"). The first
D2 commit is when that sentence has to become the truth rather than a plan.

**`core` gets published.** It has been unpublished through all of M1a on
purpose (D22), and this is the milestone that ends that.

## G11 · What this brief is not about

Three things `DESIGN.md` puts in M1b that are independent of classes and want
their own briefs, listed so the boundary is explicit:

- **`Source` on the JS runtime** (D71, `ffi.md` F4) and the TEA rebuild that
  depends on it (P3). The register's named risk: the least-exercised mechanism
  in the design, and every `Sub`-shaped program depends on it.
- **`geng protobuf` and a Geng protobuf runtime** (K5). Needed before M2 starts
  and never scheduled.
- **The Unicode table generator** (U2) and the bundle-size measurement of its
  three tables under R1, which rides with D8 in verb 7.

## G12 · The proposals to take

1. **A constraint is a qualified annotation, not a type.** `Can.Annotation`'s
   `FreeVars` payload becomes the constraint list; `Src.Type_` is untouched.
2. **`CompAppend` is deleted rather than migrated**, and `Appendable` with it.
   `++` is gone (D13) and its one remaining user is `Basics.append`;
   `(Eq a, Ord a) => …` (§1.3) is what replaces the compound super.
3. **Constraint solving is a phase after unification**, carrying unsolved
   constraints through generalization, rather than an extension of
   `Type/Unify.hs`.
4. **`Interface` grows a fifth field that `restrict` does not restrict**, and
   the instance environment is the transitive closure of dependencies (§G6).
5. **Verbs 1 and 2 land together, and 7 lands with 2** (§G5) — the window in
   which `core` does not build is planned rather than discovered.
6. **The formatter's rule for a constraint list is decided before the parser is
   written**, in both frontends, so §G9's gate has something to hold.

One thing was fixed while passing: `classes.md` §1 opened "Six, in two groups"
and then listed seven — `Bits` was added by M0's amendment in §1.2 and the count
had not been updated with it.

---

## G13 · The proposals are taken — D111–D116

2026-09-07, in review, all six as written. §G1–§G12 stay as they are; this is
what follows them. The numbers, in §G12's order, so that the code and the
register can point at one:

- **D111 · A constraint is a qualified annotation, not a type.**
  `Can.Annotation`'s `FreeVars = Map Name ()` becomes `Map Name [Class]` and
  `Src.Type_` gains no constructor. The reason is not economy of code, it is
  that `Eq a =>` says something about the *binder* `a` and not about any type
  written to its right — a constraint constructor inside `Type_` would be
  legal in positions (`Array (Eq a => a)`) the language does not have.
- **D112 · `CompAppend` is deleted rather than migrated**, and `Appendable`
  with it. `++` is gone (D13) and the only remaining user is
  `Basics.append : appendable -> appendable -> appendable`; a quarter of the
  magic deletes, and `(Eq a, Ord a) => …` (§1.3) is what replaces the compound
  super.
- **D113 · Constraint solving is a phase after unification**, carrying unsolved
  constraints through generalization, rather than an extension of
  `Type/Unify.hs`. §G3's sentence is the argument: unification resolves a
  property of a *variable* by structural equality, and `Eq (Array (Maybe Int))`
  is a property of a *type* that needs the instance environment, recursion and
  a termination check — three things unification has no vocabulary for.
- **D114 · `Interface` grows a fifth field that `restrict` does not restrict**,
  and the instance environment is the transitive closure of a module's
  dependencies rather than of its imports (§G6). An instance is not exported,
  it is global.
- **D115 · Verbs 1 and 2 land together, and 7 lands with 2** (§G5). The window
  in which `core` does not build is planned rather than discovered: the moment
  `SuperType` stops meaning `number`, all 246 sites are compile errors and
  `core` is what the compiler is built against.
- **D116 · The constraint list's layout is decided before either parser is
  written**, in both frontends, so §G9's gate has something to hold. The rule
  is §G13.1.

### G13.1 · The rule for a constraint list — D116

D62 (`syntax.md` S4) preserves the author's choice between flat and expanded
and decides everything else. A constraint list has three axes and only one of
them is the author's.

**Parentheses around a single constraint are removed.** `(Eq a) => a -> a`
formats as `Eq a => a -> a`. That is redundant punctuation, not a layout
choice, so the formatter decides it. An empty list is not written at all: no
constraint means no `=>`, and `() =>` is a parse error rather than a thing to
normalize.

**Two or more constraints are always parenthesized** — `(Eq a, Ord b) =>` —
because the grammar requires it to know where the list ends.

**Flat or expanded is the author's, and it is one choice rather than two.** The
constraint list expands only when the annotation does. A flat annotation with a
vertical constraint list is not a shape the formatter will produce, and it is
not one it will preserve either; the annotation's own choice governs both.

Expanded is Gren's existing leading-delimiter shape, with `=>` in the column
`->` already uses:

```gren
merge :
    ( Ord k
    , Eq v
    )
    => (k -> a -> result -> result)
    -> Dict k a
    -> result
```

and with one constraint, no parentheses and no block:

```gren
merge :
    Ord k
    => (k -> a -> result -> result)
    -> Dict k a
    -> result
```

**Why this is settled before the parsers rather than after them.** `harness/`
`fmt.py`'s first check is that *both* parsers accept every corpus source — the
Haskell one `geng make` compiles with and the Gren one the formatter reads with
(D86) — and its fourth is that the formatted source compiles to the same Core
bytes. So the shape the formatter emits has to be a shape the Haskell parser
reads back, and there is no way to discover the disagreement later than the
commit that adds the second parser. §G9 is the same argument said forward.

---

## G14 · Verb 1, part one: a constraint context parses — D117

2026-09-07. The §G1 probe now fails one layer later than it did:

```gren
same : Eq a => a -> a -> Bool
same x y =
    x == y
```

```
-- UNSOLVED CONSTRAINT ---------------------------------------- src/Probe.gren

I can read the `Eq` constraint on this annotation, but I cannot check it yet:

4| same : Eq a => a -> a -> Bool
          ^^^^
```

That error is temporary and is the honest shape of the intermediate state: the
context parses, `Can` still carries `FreeVars = Map Name ()`, and there is no
instance environment for `Eq` to resolve against until verb 3. Rejecting is
what keeps a program from compiling with a promise nothing checks; the
alternative — parsing the context and dropping it — would typecheck
`same : Eq a => a -> a -> Bool` exactly as if the constraint were not written.

**What is on disk.** `Src.Annotation` is a type with a `Maybe Context` beside
the `Type`, and `Src.Value` and `Src.Def.Define` carry it in place of the
`(Type, ValueTypeComments)` pair they carried before — D111 in the shape the
Source AST needed, one level above where `Can.Annotation` will need it.
`Src.Constraint` is a class name, qualified or not, applied to a **type
variable**; an argument that is not a variable is an instance head and has
nowhere to go, since D111 keys the constraint list off the annotation's bound
variables. Ports and type aliases take no context and were not touched.

Ten cases in `tests/Parse/ConstraintSpec.hs`, and half of them are about what
must *not* be read as a context: `Eq a`, `Eq a -> Bool`, `(a -> b) -> a -> b`
and `{ n : Int } -> Int`.

### G14.1 · One backtracking primitive, and why there was no way around it

`Parse.Primitives.lookAhead` runs a parser for its answer, rewinds the input,
and turns any failure into an empty one so the enclosing `oneOf` moves on. It
is the only backtracking in the parser and it exists because **both shapes of a
context are already something else**. `Eq a` is a perfectly good type. `(`
opens a parenthesized type as readily as it opens a constraint list. What
separates them is the `=>` several tokens later, and by then a committing
`oneOf` has chosen. So `annotation` parses the context once under `lookAhead`
to find out whether there is one, and then parses it again for real — a second
pass over at most a handful of tokens, once per annotation.

**The cost, stated rather than discovered:** a *malformed* context is not a
context. `(Eq a, Ord) => …` rewinds and is reported as a bad type. The error
lands in the right place and says the wrong thing, and the fix is a committed
prefix to report from, which verb 3 will have once a class name means
something.

### G14.2 · `class` and `instance` are contextual keywords — D117

`syntax.md` S3 says new keywords are added as needed with a migration tool, and
names `class`, `instance` and `where` as the ones added. It does not say
whether they are **reserved**, and that is a different question with a
measurable answer.

`Parse/Variable.hs`'s `reservedWords` gates every lowercase identifier in the
language, so reserving `class` would take out more than two definitions:

- `Html.Attributes.class` and `Svg.Attributes.class` — top-level values;
- `classList : Array { class : String, enabled : Bool } -> Attribute msg` — a
  **record field**, and with it every `{ class = "notice" }` and `.class` in
  every view function ever written.

`instance` appears nowhere in `core` or in the vendored packages.

So: **a declaration keyword only at the start of a top-level declaration and
followed by an uppercase name.** `class : String -> Attribute msg` stays a
value definition, `{ class = "x" }` stays a record, and `class Eq a where`
starts a class. The precedent is already in the parser — `alias` is a
contextual keyword recognized only after `type` and is not in `reservedWords` —
and §G14.1's `lookAhead` is the same one character of machinery. This shrinks
S3's migration-tool obligation from "rename every `class` in the ecosystem" to
almost nothing.

Rejected: reserving both (the simplest parser and the plain reading of S3, at
the cost of a rename that reaches every view function in every Gren program);
splitting them, contextual `class` and reserved `instance` (pays the lookahead
only where it buys something, and makes the grammar state two rules where one
would do, in both frontends).

### G14.3 · What is left of verb 1

`class`, `instance` and `@derive` declarations in `Parse/Declaration.hs`, and
then all of it again in `compiler-common` with the formatter (§G9) — where
D116's rule becomes code rather than a paragraph.

---

## G15 · Verb 1, part two: `class` declarations, and D117 in code

2026-09-07. `class Eq a where` parses in the Haskell frontend, and — the half
that had to be tested just as hard — so does everything `class` already was:

```gren
class : String -> String            -- still a value
classList : Array { class : String, enabled : Bool } -> Int   -- still a field
isClass r =
    r.class == "x"                  -- still an accessor
```

`Keyword.class_` is a `k5` like every other keyword, so it stops at a word
boundary and does not match `classList` (which is what `core#144` was about),
and `classDecl` reads the whole head — `class`, space, an upper-case name —
under `lookAhead` before committing. `class` followed by anything else falls
through to `valueDecl` and is a definition. Seven cases in
`tests/Parse/ClassSpec.hs`, four of them the identifier half.

**What a class is, in `Src`.** `Class name var methods`, where a method is a
name and an `Annotation` — so a method may itself carry a context, and
`class Sortable a where sortBy : Ord b => (a -> b) -> a -> a` parses. Two
things are deliberately absent and neither is an oversight:

- **No default methods.** `classes.md` does not have them, and a body with an
  `=` in it would be a decision rather than a parse.
- **No superclass context.** §1.3 has no superclasses among the open classes
  and the closed ones need no entailment, because their membership is a table.
  `class Eq a => Ord a` is the thing §1.3 says is deferrable, and when it comes
  it comes with the solver rule, not with the parser.

The body is an aligned block, the same shape `let` uses: `withIndent` at the
first method, `checkAligned` for the rest. `E.DeclClass` is fourteen error
constructors with reports of their own — the "one new declaration form with its
own layout rules" `classes.md` §8.2 accepted the cost of.

**And the canonicalizer rejects it**, as it rejects a constraint (§G14), and
for the same reason said one level up: `Can.Module` has no field for a class,
there is no class environment and no instance environment, so a class that
parsed and was forgotten would be a class nothing could ever be an instance of.
`Src.Module` grows `_classes` and carries them as far as `Canonicalize.Module`,
which is exactly as far as they can honestly go until verb 3.

### G15.1 · What is left of verb 1

`instance` declarations and `@derive`, and then all four syntactic additions
again in `compiler-common` with the formatter (§G9), where D116's rule becomes
code.

---

## G16 · Verb 1, part three: `instance` and `@derive`

2026-09-07. The Haskell frontend's half of verb 1 is complete: all four
syntactic additions parse.

```gren
instance Eq a => Eq (Array a) where
    eq p q =
        ...

@derive(Eq, Ord, Inspect)
type UserId
    = UserId Int
```

**The instance head is parsed by `Type.annotation`, and that is not a
shortcut.** An instance head *is* an annotation's shape — an optional context
and then a type — and `Eq (Array a)` is a type expression whether or not `Eq`
turns out to name a class. Splitting it into a class and an argument here would
be asking the parser a question only the environment can answer, and the
resolver would have to ask it again. So `Src.Instance` keeps the head as the
`Type` it was written as.

**Instance methods take no annotation.** The class already gave each method a
type, and a second one is a place for the two to disagree.

**`@derive` is the first attribute.** Nothing in `Parse/` handled `@` before
it; `ffi.md` F1's `@extern` is the other customer and will land beside it. An
attribute follows the doc comment and precedes the declaration. Where it may
*not* go is the part with three tests:

| written on | what happens |
|---|---|
| a custom type | parses, and `Src.Union` carries the class names |
| a type alias | `MISPLACED ATTRIBUTE` — an alias is transparent, so whatever it stands for already derives structurally (§8.1) |
| a value, or anything else | `MISPLACED ATTRIBUTE`, and only when the `type` keyword is absent, so a real error inside the type declaration is still reported as itself |
| `@extern`, `@anything` | `UNKNOWN ATTRIBUTE` |

### G16.1 · Three rejections, and the third one is not like the others

The canonicalizer now refuses all three additions, and the reasons are worth
separating because only two of them are the same reason.

- **A constraint** (§G14) changes what typechecking means, so accepting one
  would compile a promise nothing checks.
- **An instance** replaces the structural answer it was written to replace, so
  a forgotten one leaves a program that still compiles and is still wrong.
- **`@derive` would be a no-op rather than a lie.** Gren's equality is
  structural for everything, so a type asking to derive `Eq` already has it.
  What makes accepting it wrong is `classes.md` §8.1: `@derive` on a
  **transparent** type is a *redundancy error*, and transparent is exactly what
  the compiler cannot yet tell from abstract, because §2.5's abstractness is
  verb 4's. Accepting the attribute now would accept it in the one place the
  spec says must fail.

*Gone as of §G25: telling transparent from abstract is the export list, which
is the one fact this rejection was waiting on.*

### G16.2 · What is left of verb 1

`compiler-common`: `=>`, `class`, `instance` and `@derive` again in the Gren
parser, and D116's rule in the formatter (§G9). `harness/fmt.py`'s first check
is the one that will say whether the two frontends agree.

---

## G17 · Verb 1 is done: the second frontend and the formatter

2026-09-07. `=>`, `class`, `instance` and `@derive` parse in both frontends and
`geng fmt` lays all four out. §G9's cost was real and so was its warning: the
second parser is where the first one's mistakes show up.

**`compiler-common`** gained the same four constructs and needed no `lookAhead`
of its own — `String.Parser.Advanced` is elm/parser-shaped, so `backtrackable`
already says what §G14.1 had to build. `AST.Annotation` is `constraints` beside
`type_`, and an empty array is the only way to say "unqualified", because
`() =>` does not parse. Its AST carries no comments (they live in the parser's
`Context` payload), so the constraint work is smaller here than in the Haskell
AST by exactly the comment slots.

**The formatter** needed four things, and one of them was a latent bug:

- `Compiler.Ast.Compare` learns constraints, `@derive`, classes and instances.
  This is the check that makes "the formatter dropped it" a *failure* rather
  than a silent loss, and it is why nothing here could quietly go missing while
  the rendering was being written.
- `ListParen` becomes `ListParen ParenKind`. Three modules said in comments
  that `ListParen` was *exclusively* an exposing list, and one of them acts on
  it: `SortSymbols` sorts a paren list's contents alphabetically. A constraint
  context rendered through the same constructor would have had its constraints
  silently reordered. The comment is now a constructor.
- `=>` joins `->` as a signature segment boundary, which is what puts it in the
  arrow column when the author expanded the annotation.
- `class` and `instance` render as `type` does — a header and an indented
  block — and `@derive(...)` is peeled off the union's children and stacked
  above it, inside the same `OriginalRows`, so `VerticalSpace` treats attribute
  and declaration as one unit and opens no blank line between them.

### G17.1 · The constraint list's layout is its own — D118

§G13.1's third clause said flat-or-expanded was "one choice rather than two"
and that the annotation's choice governed the constraint list too. **That is
amended.** The list reads its own rows, the way every other bracketed list in
the formatter reads its own:

```gren
f :
    (Eq a, Ord b)
    => a
    -> Bool
```

stays exactly that. The clause as written would have had the formatter *expand*
a list the author wrote flat, which is the formatter deciding a break — the one
thing D62 says it does not do. The other two clauses stand unchanged: a single
constraint's parentheses are still dropped, two or more are still parenthesized,
and a flat annotation still cannot carry a vertical list, because there is only
one line to put it on.

*Amended by D363* (`m1a-fmt.md` §F15, 2026-09-19). The last clause is true at
the top level, where a vertical list expands the annotation. It was not true
where an annotation cannot expand: an instance head, a class method and a
`let` annotation hung a vertical list from where it started. There the list now
drops below the name at +4 and the rest of the annotation stays on its `)` row,
which is where a record type written across rows goes in a `let` annotation.

### G17.2 · A class body packs and an instance body spaces — D119

```gren
class Eq a where
    eq : a -> a -> Bool
    ne : a -> a -> Bool


instance Eq a => Eq (Array a) where
    eq p q =
        ...

    ne p q =
        ...
```

One blank line between an instance's methods, always, written or not; none
between a class's. This is not a new rule, it is an existing one applied: a
class's members are annotations and pack like a union's variants, an instance's
are definitions with bodies and space like `let` bindings, which
`VerticalSpace` already gives exactly one blank whether the author wrote it or
not.

### G17.3 · What the fixtures caught, and what running them found

**A class body swallowed the declaration below it.** The Gren parser's method
loop had no column rule, so a top-level `x : Int` under a class parsed happily
as another method — the class ate it and the module lost a declaration. Both
parsers now end the block where the indentation ends (`checkAligned` in the
Haskell one, a first-member column in the Gren one) and both have a test for
it. It was a fixture that found this, not a probe: the formatted output is
where a swallowed declaration becomes visible.

**`gren-format-lib`'s test suite had never run against the fork's
`compiler-common`.** It pinned the published 3.0.0 while `geng fmt` shipped the
`geng` branch, so the suite was green against a parser the tool does not use.
The AST change forces the issue — 3.0.0 no longer has the types the formatter
needs — and pointing it at the local checkout turns **4 of 419** fixtures red.

Those four are **not** this work's: running the *unmodified* formatter against
each parser in turn is the experiment, and it says 415/415 against registry
3.0.0 and 411/415 against the `geng` branch. They are consequences of the
fork's own earlier parser fixes — `15ea594` "declaration start positions" and
`2b32d95` "a keyword ends where the grammar says it does" — landing in a
formatter whose comment-placement fixtures were written against the behaviour
they corrected. All four are comment placement: three about a comment inside an
`import` and the sort, one about `type {- c -} alias`. They are registered, not
fixed here.

---

## G18 · Verb 2: the enum is a set of classes, and the tables answer

2026-09-07. `SuperType` is gone from the unifier. `Type/Class.hs` is the class
vocabulary and its membership tables, and `Content` carries `Class.Classes` —
a **set** — where it carried one enum constructor.

**Three things fell out of the set that the enum could not have.**

`CompAppend` **deletes now.** It existed only to name the one pair a one-slot
representation could not hold, and the 4×4 meet table existed to compute that
pair. A set makes the pair `{Ord, Appendable}` and the meet an ordinary union.
D112 had it deleting alongside `Appendable`; it turns out to have been a fact
about the *representation* rather than about `++`, and only `Appendable` has to
wait for D13.

**Inhabitance became a question that has to be asked.** The old table answered
"is `number` and `appendable` satisfiable" by having no constructor for it and
reporting the mismatch on the spot. A set can hold the pair, so `unifyFlexSuper`
now asks `Class.inhabited` at the same moment — a variable that can never be
satisfied is wrong where it is created, not wherever it later meets a structure.
Getting this wrong would have been invisible in the corpus and loud in a real
program.

**Entailment is a containment fact, not a superclass rule.** `combineRigidSupers`
said a rigid `number` satisfies a demand for `comparable`. That is not
`classes.md` §1.3's superclass relation — there is none — it is the observation
that `Num`'s members, `Int` and `Float`, are among `Ord`'s. It is written as its
own two-line table beside the membership tables, because it has to be re-derived
when they change, which D2 is about to do.

### G18.1 · The seam that kept every message still

`Type/Error.hs` has a **second** `Super` enum — the error IR — and
`Reporting/Error/Type.hs` renders it. Those two files are 37 of the 106 sites
§G2 counted, and **neither is touched**: `number`, `comparable`, `appendable`
and `compappend` are what a Gren programmer writes and what every message says,
so they go on meaning that until D13 and the `core` rewrite change what a
programmer writes. `Type/Type.hs`'s existing `superToSuper` was already the
boundary; it became `classesToSuper`.

The real reach was **68 sites in four files**, not 106 in seven, and the diff is
137 lines deleted against 104 added. Most of what §G2 counted was rendering.

### G18.2 · Verb 2 lands without verb 7 — D120

§G5 said verb 7 cannot be split from verb 2: "the moment `SuperType` stops
meaning `number`, every one of the 246 sites in `core` is a compile error". The
premise is right and the conclusion does not follow, because `SuperType` did
not have to stop meaning `number`. `Class.fromName` is the bridge — `number`
maps to `{Num}`, `comparable` to `{Ord}` — and `core` compiles untouched while
the representation underneath it changes.

**What forced the amendment was a measurement, not a preference.** D112 deletes
`Appendable` when `++` goes, and `++` is not gone: it is exported from
`Basics`, used ten times in `core`, and used across the conformance corpus and
the benches. So the deletion is downstream of a corpus-wide edit rather than of
the enum, and pairing verb 2 with verb 7 would have put the largest mechanical
change inside the same non-building window as D2, D8, the `++` removal and 246
signature rewrites.

So **D120**: verb 2 lands on its own with the name-based entry kept as an
explicit, deletable bridge; the flag day belongs to verb 7, where `core`'s
signatures actually change, and is one window rather than two. §G5's mitigation
was "make it short and know it is coming" — this is what makes it short.

### G18.3 · What says it still behaves the same

A refactor of the unifier that the corpus cannot see is the dangerous kind: the
corpus has four reject cases and none of them mentions a constrained variable.

- **Seventeen probes over every cell of the old table** — each pairing, both
  rigid directions, arrays of comparable and uncomparable elements, and the
  cases that must still fail — compiled against a build with the change and a
  build stashed without it. All seventeen produce **byte-identical** compiler
  output.
- **Seventeen unit tests** in `tests/Type/ClassSpec.hs` pin the algebra itself,
  which is the part that is now derived rather than written down: reduction,
  inhabitance, entailment in both directions, and the array obligations.
- Eight gates green, including the REPL's fifteen inferred-type comparisons —
  which is where a lost variable name would have shown, and the reason the
  merge keeps whichever side the union turned out to be.

---

## G19 · Verb 3 begins: `Can` carries constraints, and Core receives them

2026-09-07. D111 is real in the canonical AST. `FreeVars` is
`Map Name [Class]`, `Can.Class` is a class resolved to the module that declares
it, and `Core/Lower/Type.hs` carries the payload straight into
`Core.TForall`'s constraint list — the shape Core has had since C10, now
connected at both ends.

**Every list is empty, and that is a fact about the front end rather than about
the lowering.** Two different reasons, and both are worth naming because each
has its own end:

- A constraint an author writes is still rejected in `Canonicalize.Type`, for
  want of a class to resolve `Eq` to. That ends when a class declaration
  creates one.
- The unifier's own class sets have no module to name. `Type.Class.Num` is not
  `Basics.Num` until `core` declares `class Num a where`, so
  `Type/Type.toAnnotation` emits `[]` rather than inventing the reference. The
  name still carries the meaning both ways — `number` comes out as `number`,
  and `Class.fromName` reads it back in — which is D120's bridge seen from the
  other side. That ends with verb 7.

`Solve.srcTypeToVariable` is where a constraint becomes a unification variable
and is marked as such; it reads the name today and will read the payload.

Two new tests in `tests/Core/LowerTypeSpec.hs` exercise the shape ahead of
anything that produces it, one of them the ordering `docs/core.md` C2 requires:
constraints come out by variable and then in the order they were written, since
a `Map` is only ascending if it is asked to be.

### G19.1 · The order the rest of verb 3 has to go in

§G5 put 3 and 4 in either order and did not say what inside 3 depends on what.
Working it out from this end gives one answer, and it is not the obvious one:

**A class declaration is self-contained.** `class Eq a where eq : a -> a -> Bool`
publishes `eq : Eq a => a -> a -> Bool`, and that constraint names *the class
being declared* — there is no environment to consult. So class declarations can
canonicalize before anything can resolve a class name, and resolution can then
be built against the environment they create.

The circular-looking alternative — make annotation constraints work first — has
no way to start: resolving `Eq` needs a class environment, which needs
declarations, which is where the constraint would have to come from.

### G19.2 · What a method *is* was already decided, in the IR

§G4 called verb 3 "the largest new-code item, and the one with no existing
shape to copy". There is a shape to copy, and it is Core's own:

```haskell
data ClassDecl = ClassDecl { …, _classMethods :: ![(Name, Type)] }
data InstanceDecl = InstanceDecl { …, _instMethods :: ![(Name, Expr)] }
```

**A class declares signatures and nothing else; the bodies live in the
instances.** A method is therefore not a top-level binding — it is not in
`_moduleDefs`, it has no `Bind`, and a use of it is an ordinary `EGlobal`
naming something the class table declares rather than something the definition
table defines. C10 wrote that down in `v5.proto` before any of this was built,
and it is the same answer D9 and R1 need: no dictionaries anywhere, because the
specializer resolves the call against the instance.

That settles the shape of the front end's half:

- a method's annotation is its signature with the class param constrained by
  **the class being declared** — self-contained, per §G19.1;
- the method belongs in the interface's `_values`, so an importer can name it
  and typecheck against it, and **not** in `Can.Module._decls`, so nothing ever
  asks it for a body;
- `Gren.Interface` grows a field for classes that `restrict` *does* restrict —
  a class has a name and is exported like a type. D114's unrestricted field is
  for **instances**, which have no name and are global (§G6). The two are
  different fields for that reason, and conflating them would export instances
  by accident or hide classes that should be nameable.

## G20 · A class declaration goes end to end

2026-09-07. `class Sizey a where size : a -> Int` written in `core` now
produces this, and it is the first non-empty constraint list anything in the
pipeline has ever emitted from real source:

```
class Basics.Sizey a
  isEmpty : forall a. (Basics.Sizey a) => (a -> Basics.Bool)
  size : forall a. (Basics.Sizey a) => (a -> Basics.Int)
```

Written in an application, it produces `CLASS DECLARATION NOT ALLOWED HERE`,
which is `classes.md` §8.3's gate rather than a temporary rejection — it lifts
when D10 opens, not when the next verb lands. `Pkg.isFirstParty` is the check,
written beside `Pkg.isKernel` and asking exactly what it asks today: the two
mean different things and part company at K7, where a first-party package is
one whose identifier begins with `github.com/geng-language/` and package names of
that shape do not exist yet.

The pieces, in the order §G19.1 forced:

- `Can.ClassDecl` holds the parameter and a `Map Name Annotation` of methods,
  and `Can.Module._classes` holds the module's. Not `_decls`: §G19.2 settled
  that a method is not a top-level binding, and a map with no `Def` in it is
  what enforces that nothing can ask one for a body.
- `Canonicalize.Environment.Local.addClasses` canonicalizes them, between the
  types and the values because it has to be there — after the types, since a
  method's signature may name one, and before the values, since a method name
  and a top-level name are the same name.
- `Gren.Interface` grows `_classes`, restricted by the export list, with a
  `PublicClass`/`PrivateClass` split that mirrors `Alias`'s and exists for the
  same reason: an exposed value's annotation may be constrained by a class the
  module does not expose.
- `Core.Lower.Type.lowerClass` fills the first of Core's three empty lists.

### G20.1 · A class is exposed by name and its methods travel with it — D121

§G19.2 said a method belongs in the interface's `_values`, "so an importer can
name it and typecheck against it". That is the requirement; `_values` is not
where it is met, and putting it there would have cost two things.

`_values` means one thing today — the names this module *defines* — and
`restrict` cuts it down by the export list. A method has no definition, so it
would be the one entry there that a backend must never look up. And it would
need its own line in `exposing`, which is a second export decision for one
thing: a class whose methods are not exposed cannot be used at all, because
instances are unnameable (D114, §8.6) and a constraint you cannot call a method
under buys nothing.

**D121: a class is exposed like a type, by its upper-case name, and its methods
are exposed with it.** `exposing (Sizey)` publishes `size`; `exposing (size)` is
an error that names the class instead, as importing a variant by name already
names its type. `Sizey(..)` is an error too — the dots are for a custom type's
variants, and there is nothing here they could add.

So the interface carries a class in a map of its own and the methods inside it.
The environment then indexes that map twice, because the two questions come
from opposite ends: a constraint knows the class and wants the declaration, and
an expression knows the method and wants the class. One index cannot answer
both without a scan per variable lookup.

### G20.2 · A class is in the upper-case namespace, with the types

Not a separate namespace, and the reason is a decision already taken: an
instance head is parsed as a **type** (§G16), because `Eq (Array a)` is a type
expression and the parser has no way to know otherwise. So a class name appears
where a type name appears, and `Eq` naming both a class and a custom type would
be one name with two answers in one position.

`Canonicalize.Environment.Local.addTypes` therefore runs one duplicate check
over unions, aliases *and* classes, and stores them apart — a class is not a
type and `findType` will not return one. What that buys is `NAME CLASH` on
`type Order` beside `class Order a where`, from the machinery that already
reports it for two types.

### G20.3 · The fourth temporary rejection: calling a method

A class declares what a method's type is; the **instances** say what it does.
Instance declarations are still rejected (§G16.1), so a method has no possible
resolution, and a call that typechecked would lower to an `EGlobal` naming
something with no `Bind` — which `Core.Program.classify` calls `MissingValue`
and its own comment calls "a lowering bug". A dangling reference in generated
JavaScript is the one outcome worse than an error, so a use of a method is
`UNSUPPORTED CLASS METHOD` until instances land.

This is the same shape of judgement §G16.1 made three times and it lands in the
same place: a rejection whose whole justification is that the alternative
compiles.

*Gone as of §G23: a call resolves, and what it lowers to is a reference to the
instance's method.*

### G20.4 · Two things this found

**A higher-kinded class is refused by the grammar, one level below where §8.3
says it is refused.** §8.3 argues that `class Functor f where map : (a -> b) ->
f a -> f b` "cannot be written no matter who is allowed to declare classes"
because "the non-goal is enforced by the kind system". It is enforced earlier
than that: Gren's type grammar has no application of a lower-case name at all,
so `f a` does not parse and there is nothing for a kind checker to reject. That
is a stronger guarantee and a much worse message — `UNEXPECTED NAME … It is
confusing me a lot!` — and `corpus/reject/higher-kinded-class` pins it so that
improving the message is a visible change rather than a silent one.

That case is the corpus's first source that does not **parse**, and
`harness/fmt.py`'s first check is that every source does. So a case may now say
`"parses": false`, and the day one of them starts parsing the run **fails** —
the case has stopped testing its own rejection. It is `fmt-known.txt`'s
opposite polarity and deliberately a different mechanism: an entry there is a
source the formatter cannot read *yet* and goes stale when it can.

**The REPL crashed on `class` and `instance`.** A verb 1 gap: both became
`Parse.Declaration.Decl` constructors and `Repl.attemptDeclOrExpr`'s case over
them was left non-exhaustive, so typing `class Eq a where` into the REPL was a
`Non-exhaustive patterns` panic rather than an error. It declines them now, the
way it already declines a `port`. Nothing caught this — `-Wincomplete-patterns`
did, in a warning that was reported and not read.

### G20.5 · What is left of verb 3

The environment a constraint resolves against exists now, and nothing reads it
yet. In order:

1. `Canonicalize.Type.checkContext` becomes a resolver: `Eq a =>` looks the
   class up in `Env._classes`, checks that `a` is bound by the annotation, and
   puts a `Can.Class` in the `FreeVars` payload. `Solve.srcTypeToVariable` is
   the marked seam where the constraint becomes a unification variable.
2. The instance environment (§G6): the transitive closure of dependencies,
   sound at M1b only because §8.3 rejects third-party instances.
3. Recursive resolution — `Eq a => Eq (Array a)` at several depths — and D11's
   Paterson termination check.

Then verb 4 (`@derive`) and verb 7's flag day. Two things this checkpoint
leaves open and neither belongs to verb 3: **`gren docs` has nowhere to put a
class**, so a package that declares one cannot generate documentation, and
`classes.md` §2.4 makes that a docs-format question rather than a missing case;
and **every declared class lowers as `Core.Open`**, because §1.2's closed four
are compiler-known, there is no source syntax that says `closed`, and what
marks them when `core` declares them is verb 7's question rather than a default
to guess at here.

## G21 · A constraint resolves onto the variables it is about

2026-09-07. `UNSOLVED CONSTRAINT` is gone. `Eq a =>` now finds the class it
names and lands in `Can.FreeVars`' payload, which is what D111 built the
payload for.

`Canonicalize.Type.toAnnotation` takes the `Maybe Src.Context` beside the type
rather than having it checked separately, because that is what an annotation
is — `Src.Annotation` already pairs them — and because a constraint has no
meaning apart from the variables the type binds. A port passes `Nothing`.

Two checks, and both are about the annotation rather than about the class:

- **The variable has to be one the type binds.** `Eq b => a -> a` has nowhere
  to put the constraint, since D111 keys the list off `FreeVars`, and a promise
  about a variable that does not occur is a promise about nothing.
- **A constraint may not be written twice** on the same variable. The second
  says nothing the first did not.

Four errors, and the third is only possible because §G20.2 put classes in the
upper-case namespace with the types — the compiler can tell you `Order` is a
type rather than merely failing to find a class:

| written | reported |
|---|---|
| `Hashable b => …` | `NAMING ERROR — I cannot find a Hashable class` (suggesting the classes in scope) |
| `Sizey b => Int -> Int` | `CONSTRAINT ON NOTHING` |
| `Order b => b -> Int` | `NOT A CLASS — Order is a type` |
| `(Sizey b, Sizey b) => …` | `DUPLICATE CONSTRAINT` |

### G21.1 · A class body needs two passes, and only two

§G19.1 said a class declaration is self-contained. That is true of the
constraint the class puts on **its own** methods — it names the class being
declared, so nothing has to be resolved to put it on — and it is not true of a
context a method writes for itself. `class Sortable a where sortBy : Ord b =>
(a -> b) -> a -> a` has to find `Ord`, and `Ord` may be another class in the
same module, or the one being declared.

All that resolving a constraint needs is a class's name and its home, so a pass
that puts the names up with no methods is enough, and then the bodies
canonicalize against it. Two passes, and the declarations in a module stay
unordered with respect to each other — which is the property that would have
been lost by canonicalizing them one at a time in source order.

### G21.2 · Core sorts the constraints; `Can` keeps what was written

`(Eq a, Ord a) =>` and `(Ord a, Eq a) =>` are the same type, so Core's
representation of them has to be the same bytes — C2's reason for storing
record fields alphabetically, applied one level out. `lowerAnnotation` sorts by
variable and then by class.

`Can` keeps the order the author wrote, because that is the order an error
message would want to echo, and because the formatter deliberately does not
reorder a constraint list (§G17's `ListParen ParenKind`, where `SortSymbols`
would have). It is exactly the split `Can.TRecord` already makes: a source-order
index that `lowerType` drops.

This amends §G19's second lowering test, which pinned "by variable, then by how
they were written". The variable half stands; the class half was a fact about
the list rather than a decision, and this is the decision.

### G21.3 · Resolved is not enforced, and what that waits on is verb 7

`describe : Sizey a => a -> String` now compiles, and so does a call to it with
an argument that is not a `Sizey`. Nothing checks the promise.

That is not §G16.1's situation restated. **The only thing a constraint buys is
calling a method, and a method call is rejected** (§G20.3), so no program can
depend on the unchecked promise — the constrained function's body cannot use
the constraint either. What is being deferred is a check, not a behaviour.

`Solve.srcTypeToVariable` is still the seam and the reason it is still shut
has moved. It reads the variable's *name* — `Class.fromName`, D120's bridge —
not because the constraint list is empty, which it no longer is, but because
`Type.Class.Class` is a three-constructor enum, `Num`/`Ord`/`Appendable`, and
`Basics.Sizey` is not one of them and cannot be until `core` declares its
classes. **The unifier's class vocabulary has to become the declared one**, and
that is verb 7's change — the same edit that deletes `Class.fromName`. So
enforcement is blocked on the representation rather than on anything else in
the front end, which is a smaller and more specific obligation than "constraint
solving is a phase after unification" (D113) made it sound.

The one corpus-visible outcome is `reject/constraint-unknown-class`: no package
ships a class, so a third-party program can reach the naming error and nothing
else.

## G22 · Instances go end to end, and the environment is the closure

2026-09-07. Written in `core`, these two declarations

```gren
instance Sizey Int where
    size n =
        n


instance Sizey a => Sizey (Array a) where
    size arr =
        length arr
```

now produce this Core:

```
instance Basics.Sizey Basics.Int
  size =
    \n ->
      n

instance forall a. (Basics.Sizey a) => Basics.Sizey (Array.Array a)
  size =
    \arr ->
      app
        Array.length
        arr
```

`UNSUPPORTED INSTANCE DECLARATION` is gone and `checkInstances` with it. In an
application the same declaration is `INSTANCE DECLARATION NOT ALLOWED HERE`,
which is `classes.md` §8.3's gate rather than an interim rejection — and it is
the gate the class declaration already hits, because §8.3 gates the two
together and always will.

The pieces:

- `Can.InstanceHead` holds the declaring module, the class, the head's type
  constructor with its arguments, and the context resolved onto the head's
  variables; `Can.Instance` adds the methods; `Can.Module._instances` is a map
  keyed by `Can.InstanceKey`.
- `Canonicalize.Instance` is a module of its own, because every check an
  instance gets is about the class or the head rather than about a value.
- `Gren.Interface._instances` is D114's unrestricted field, and D122 below says
  what it holds.
- `Canonicalize.NodeId` numbers the method bodies, `Type.Constrain.Module`
  constrains them, and `Core.Lower.Module.lowerInstance` fills the second of
  Core's three empty lists.

### G22.1 · An instance head is an annotation, and its shape is the representation's

`Eq a => Eq (Array a)` parses as an annotation (§G16), and that is worth more
than the parser's convenience. Split off the class — which only the environment
can identify, since `Eq` is not a type — and what is left is a context and a
type, which is exactly what `Canonicalize.Type.toAnnotation` takes. So `Eq a =>`
on an instance and `Eq a =>` on a signature are one piece of code and cannot
drift apart, and §G21's two checks about an annotation are the two checks an
instance context gets.

What is left is the head's own shape, and `Can.InstanceHead` stores it **split**
— a type constructor and its arguments — rather than as a `Type`. The rule is
that an instance head *is* a constructor applied to arguments; storing it that
way is the difference between a rule checked once and remembered and a rule the
representation cannot express a violation of, and it is why `Can.instanceKey`
is total.

Three things the shape rules out, each with its own error:

| written | reported |
|---|---|
| `instance Sizey a` | `BAD INSTANCE HEAD — it does not name a type` |
| `instance Sizey Alias` where `type alias Alias = Int` | `BAD INSTANCE HEAD — Alias is a type alias` |
| `instance Sizey` / `instance Sizey Int Bool` | `BAD INSTANCE HEAD — a class applied to one type` |

*Amended 2026-11-25 (§G56, review-2026-11-21 T5):* the head's arguments were
not checked, and the key ignores them, so `instance Eq (Box Int)` was chosen
for a `Box String` and `instance Eq a => Eq (Pair a a)` for a `Pair Int
String`. Two more rows are refused now:

| written | reported |
|---|---|
| `instance Eq (Box Int)` | `BAD INSTANCE HEAD — Box applied to something other than a type variable` |
| `instance Eq a => Eq (Pair a a)` | `BAD INSTANCE HEAD — names a twice among the arguments of Pair` |

The alias is the one worth a sentence: an alias is another spelling of a type
rather than a type of its own, so an instance for `Alias` and an instance for
`Int` would be two instances for one type and no call could say which it meant.

**The key is the pair (class, head type constructor)**, and that one decision
does three jobs. It is what resolution will look up; it is what makes overlap
something a `Map.Map` rejects rather than something a pass has to hunt for; and
because a module's instances are keyed rather than listed, a second
`instance Sizey Int` has nowhere to go. `DUPLICATE INSTANCE` is what a
collision says, and it does not distinguish this module's from an import's,
because an instance holds everywhere and both are in scope here.

### G22.2 · D11's Paterson check has nothing left to reject

§8.4 lists "D11's Paterson-style termination check, with no escape hatch" among
the three things M1b implements. It is implemented — by the grammar and by
§G22.1's head rule, rather than by a pass.

Paterson's condition on `instance ctx => C h` is that every constraint in `ctx`
is strictly smaller than `h`: no variable occurs more often in it than in the
head, and it has fewer constructors and variables. Given what can be written:

- a constraint's argument is a **variable and only a variable** — `Src.Constraint`
  is a class name and a variable name, which is D111's shape and §G16's parse,
  so `Eq (Array a) =>` does not parse;
- a context variable must be one the head binds, which is §G21's check reused;
- and the head is a constructor applied to arguments.

Every constraint therefore has size 1, every head that binds a variable at all
has size at least 2, and each variable occurs once in the constraint and at
least once in the head. The conditions hold for every instance that can be
written, and a check would be an `if` that is never taken.

That is a stronger guarantee than a check, exactly as §G20.4's grammar-level
refusal of a higher-kinded class is stronger than a kind error — and it has the
same cost. **`corpus/reject/instance-nontermination` has no source to write.**
§8.5 asks for "an instance violating the Paterson conditions ... with an error
naming the offending constraint"; the nearest program is
`instance Sizey a => Sizey a`, and it is refused for its head. The obligation
is not met and cannot be met while these three facts hold. It becomes real the
day one of them is relaxed — a flexible context, a head that is not a
constructor — and that is the day to write the check.

§8.5's other two instance cases are unwritable for a different reason: **a
corpus accept case is a third-party package by construction**, and §8.3 rejects
a third-party instance. `accept/instance-recursive` is a program that uses
`Array` equality at several depths, so it needs `core` to declare the instance
and arrives with verb 7. One case lands at this checkpoint —
`reject/instance-third-party` — and the rest come with `core`'s rewrite.

### G22.3 · The interface publishes the closure — D122

D114 says a module's instance environment is the transitive closure of its
dependencies rather than its direct imports. `Canonicalize.Module` is handed
the direct imports' interfaces and nothing else, and the build graph has no
notion of an instance.

**D122: `Gren.Interface._instances` holds the instances a module *makes
visible* — its own and its imports' — rather than the ones it declares.** The
closure is then a union over direct imports, computed where interfaces are
made, and nothing in `Build.hs` or `Details.hs` has to learn that instances
exist: `I.fromModule` grows one argument, which was already in scope at all
three of its call sites.

**Why an import closure is the instance environment** is worth writing down,
because it is an argument rather than a definition. A module that can *mention*
a type must import, transitively, the module that declares it; an instance for
that type lives with the type; so any module that could use the instance
already reaches the interface carrying it. That argument is the orphan rule
(D11) — which D54 defers to D10 — and §8.3's first-party restriction is what
stands in for it meanwhile. When D10 opens, the orphan rule has to be there,
and D122 is a second thing depending on it rather than the one D114 named.

The gap the argument admits is `I.privatize`, which drops instances along with
everything else for a package that is not a direct dependency. It is
unreachable for the same reason: a module of that package can only be reached
through a direct dependency, whose closure already holds what it declares.

### G22.4 · An instance method is a definition with a type it did not write

The parser gives a method no annotation, because the class already gave it one
and a second would be a place for them to disagree (§G16). Specializing the
class's published signature at the head is a substitution — `a := Array b` —
and from there the method takes the path a top-level annotated definition
takes: `Expr.gatherTypedArgs`, `Pattern.verify`, `Expr.canonicalize`, and a
`Can.TypedDef`. `Type.Constrain.Expression.constrainDef` checks it with no new
case, and a wrong body is an ordinary `TYPE MISMATCH` on the method's name.
Nothing about an instance body is a new kind of thing.

Two details the substitution needed.

**The remaining variables are read back off the substituted type** rather than
carried over by deleting the class parameter, so the constraint list and the
type cannot disagree about which variables there are. Each keeps what
constrained it: the head's variables from the instance's context, the method's
own from the class's declaration.

**The class's variables are renamed out of the way, not the head's.**
`class Pairy a where pairUp : a -> b -> Array b` at `instance Pairy (Array b)`
has two different variables both called `b`, and the substitution would make
them one. The class's is renamed, because the author of the instance wrote the
head and did not write the class body — a message about a collision would be
about a name they cannot see. What checks it is that capture is a bug which
*compiles*: `pairUp arr x = arr` is `Array b` against `Array b1` under the
correct reading and typechecks under capture, so the test is a rejection.

`Type.Constrain.Module` gives every instance method its own `CLet` with `CTrue`
under it, and puts them where `CSaveTheEnvironment` was rather than wrapping
the declarations. Innermost, because a body may call anything the module
defines; `CTrue` under each, because two instances of one class define the same
method name and neither may bind it — which is also why none of them reaches
the saved environment `Gren.Interface._values` comes from.

Core's `_instHead` is a whole `Type`, so a context lowers as the `TForall` the
head is — `lowerAnnotation` on the head read as the annotation it is, the same
function and the same sorted list (§G21.2) an ordinary signature gets.
`Core.Pretty` lifts that quantifier back out in front of the class, because
printing `instance Sizey (forall a. (Sizey a) => Array a)` puts the quantifier
inside the head it quantifies. `_instMethods` is `[(Name, Expr)]`, so the
shared lowering's `Core.Bind` is unwrapped and its binder dropped: an instance
method has no name anything may refer to, which is the same fact that keeps it
out of `_decls` and out of the interface's values.

### G22.5 · The gate runs before the name resolves

`reject/instance-third-party` reports the restriction, and reaching it needed
the gate checked **before** the class name is looked up. No package ships a
class at M1b, so a third-party `instance Sizey Int` would otherwise always be
told there is no `Sizey` — which is true, and is not what is wrong with it.
§G21.3 recorded the same fact from the other side: an unknown class is what a
third-party program *can* reach, and `reject/constraint-unknown-class` is it.

That is the opposite order from the class gate, which resolves nothing because
a `class` declaration names nobody else.

### G22.6 · What is left of verb 3

**Resolution.** The instances exist; what does not exist is the step that picks
one at a call site and puts a witness where the method's `EGlobal` would go, so
calling a method is still `UNSUPPORTED CLASS METHOD` (§G20.3). Two of §G16.1's
rejections are gone — a class declaration and an instance declaration are now
§8.3's gate rather than a shrug — and the two left are that one and `@derive`,
which is verb 4's. That is §G4's third verb proper —
elaboration — and it is where `accept/instance-recursive` becomes writable,
which needs `core` to declare the instance and so needs verb 7 beside it.

Then verb 4 (`@derive`), which is what will ever produce `Core.Origin =
Derived` — every instance is `Written` today — and verb 7's flag day.

## G23 · A call resolves to an instance, and an instance method is a binding

2026-09-07. `UNSUPPORTED CLASS METHOD` is gone. With
`class Sizey a where size : a -> Int` and instances for `Int` and `Float`
written into `core`, a program that calls `size five` compiles to a call of the
`Sizey Int` instance's method, links, runs and prints `5`; `size half` prints
the `Float` instance's answer. That is §G4's third verb proper — elaboration —
and the last of §G16.1's four temporary rejections that verb 3 was ever going
to remove. The one left is `@derive`, which is verb 4's.

What carries a call from its use site to its instance:

| | |
|---|---|
| `Can.VarMethod` | a method use is its own node: a class, its parameter, the method and the class's published signature. It names no binding, because there is none to name |
| `Type.Type.CMethod` | `CForeign` plus one line — the same check against the same published signature, and the class parameter's variable kept |
| `Type.Solve.MethodUse` | what that variable came out as, zonked with the node types |
| `Type/Resolve.hs` | the lookup: a type constructor is an `InstanceKey`, and the answer is a name |
| `Reporting/Error/Instance.hs` | `NO INSTANCE` and `UNRESOLVED CLASS METHOD`, reported as `E.BadInstances` |
| `Can._ih_witness` | what the declaring module called this instance, published so that a resolved call can name its methods |
| `Core.Lower.Module` | the instance's methods, as ordinary `_moduleDefs` bindings (D123) |

### G23.1 · Resolution runs between the solver and the lowering, and neither would do

The canonicalizer cannot resolve, and §G19.1 said why from the other side: the
instance is chosen by the **type at the call site**, and canonicalization has no
types. A method use canonicalizes to a node that names its class and stops.

The lowering cannot resolve either, and the reason is not types — it has one for
every node (`docs/m1a-node-types.md`) — but errors. "There is no instance for
this type" is a message a person reads and fixes, and `Core.Lower` is total: a
missing node type there is an `error` with a doc reference, because it is a
broken invariant rather than a bad program. Putting a real diagnosis behind that
door would make a user's mistake look like a compiler bug.

So it is a phase of its own between them, and `Compile.compile` reads in order:
canonicalize, solve, check the node types, **resolve**, nitpick, lower. The
lowering then reads answers and is total again, exactly as it is with node
types.

**What the solver hands it is not the node's type but the class parameter's.**
`CForeign` instantiates a published signature and unifies it with what the use
site expects; `CMethod` does that and keeps the instantiation's variable for the
class parameter, which is the one the use site's type flows into. The
alternative is to recover it afterwards by matching the node's solved type
against the declared one — a second, weaker way of computing something the
solver had in its hand at the moment it mattered. That is why the class
parameter is carried on `Can.VarMethod` rather than recovered from the
annotation's constraint list: a method's own context may name the class being
declared on a second variable (§G21.1), and then the list has two candidates and
no way to choose.

### G23.2 · An instance method is a Core binding with a compiler-made name — D123

§G19.2 settled the shape of a method from the IR: a class declares signatures,
the instances hold the bodies, a method is not a top-level binding, it has no
`Bind`, and a use of one is an `EGlobal` naming something the class table
declares. The first three clauses stand. The fourth does not survive a resolved
call, because a call has to name the code it calls and that code is in another
module's Core — reachable through the interface as a *declaration*, and not as
anything a reference can point at.

**D123: an instance's methods are ordinary `_moduleDefs` bindings, and
`InstanceDecl._instMethods` names them rather than holding them.** Core's field
is `[(Name, Expr)]` and stays that; the expression is now an `EGlobal`. C10's
wire format, its schema and `harness/wire.py`'s second codec are untouched, and
the Core reads as what it is:

```
instance Basics.Sizey Basics.Int
  size =
    Basics.$i$Sizey$Int$size

$i$Sizey$Int$size : (Basics.Int -> Basics.Int)
$i$Sizey$Int$size =
  \n ->
    n
```

What that buys is that **nothing else has to learn what an instance is**.
`Core.Refs`, `Core.Program`'s reachability and its missing-value classification,
the `Case` and `TailCall` passes, dead-code elimination and `Generate.CoreJS`
all treat an instance method as the definition it now is, and none of them
mentions `_moduleInstances` — which is what §G4's verb 6 predicted of the
backend and is still true of it. Measured, on a program calling only the `Int`
instance: `$i$Sizey$Int$size` is in the generated JavaScript once and
`$i$Sizey$Float$size` is not in it at all, so an instance nothing calls costs
nothing.

The alternative was to leave the bodies in `_moduleInstances` and teach the
backend to emit them. That is the same work once per backend, plus a case in
every pass that walks a module, plus a second notion of what defines a name for
`Core.Program` to check against — to keep a property (§G19.2's "no name anything
may refer to") whose whole justification was that nothing could refer to one.

### G23.3 · The name is published rather than derived, because deriving it is not injective

A resolved call is made in one module and the binding is in another, so both
ends need the same name from the same facts. The facts are the `InstanceKey` —
a class and a head constructor, each of them a module plus a name — and the
method.

Deriving the name from those means flattening four names into one, and there is
no separator that keeps that injective. `$` is the obvious candidate, since it
cannot appear in a Gren identifier; but a module name is itself several
identifiers, so `A$B$C$D$E$size` is `(A.B).C` for `(D).E` and `(A).B` for
`(C.D).E` at the same time. Both are writable, and the collision is silent: two
different instances, one binding.

So the declaring module picks the name and publishes it, on the
`InstanceHead` the interface already carries. It sees all of its own instances,
so it can pick one that is unique among them — `$i$<class>$<constructor>`, with
an index appended in declaration order in the case the two short names are not
enough. One rule in one place, instead of two that have to agree, and the name
stays readable in a Core dump.

### G23.4 · Two errors, because there are two questions

`NO INSTANCE` is a fact about the program: the type at the call is settled,
nothing declares an instance for it, and no later version of this compiler will
change that. `size` on a `String`, and equally on a function or a record, which
no instance head can ever be (§G22.1).

`UNRESOLVED CLASS METHOD` is a fact about this compiler: the class parameter is
still a **type variable** at the call, so there is nothing to look up and the
instance has to be passed in rather than picked. That is witness passing — R1
has it in Core and on no backend's path — or specialization, which is verb 6.
Inside `twice : Sizey a => a -> Int`, both uses of `size` report it, and both
are reported rather than the first: they are independent questions about
independent call sites.

Keeping them apart matters because only one of them is the author's fault. A
single "cannot resolve" would tell someone to change a program that is correct.

### G23.5 · Resolution at a literal needs verb 5, which is more than an ordering

`size 5` does not compile. It reports `UNRESOLVED CLASS METHOD` naming the
variable `number`: a numeric literal's type is an unsolved numeric variable, the
class parameter unifies with it, and a variable is not a lookup key.

§G5 put verb 5 after verb 3 "because defaulting is a decision about *unsolved
constraints* and there are none until there is a solver". That is true and it
undersells the dependency. `classes.md` §0 is what closes a numeric variable,
and until it lands **a method cannot be called on a literal at all** — which is
most of what `Eq`, `Ord`, `Num` and `Inspect` exist for. Verb 5 is not a
refinement that follows verb 3; it is half of what makes verb 3 usable, and
`core`'s rewrite needs both. Registered.

### G23.6 · An instance's context is not discharged, and the recursive case is verb 6's

§G4 put "resolution including the recursive case (`Eq a => Eq (Array a)`)"
inside verb 3. Resolution is the lookup, and the lookup is done; the recursive
case is not, and the two halves of why are worth separating.

**The head resolves and the context is ignored.** `InstanceKey` is (class, head
constructor), so `instance Sizey a => Sizey (Array a)` answers for every
`Array`. Measured: a program calling `size` on an `Array (Int -> Int)` compiles
and runs, and there is no `instance Sizey (Int -> Int)`. Nothing here checks
`_ih_context`, and it is not an oversight to fix in this file — it is §G21.3's
unenforced constraint seen from resolution's side, and it ends when the
unifier's class vocabulary becomes the declared one.

**The body is where the recursion actually is.** `size` inside
`instance Sizey a => Sizey (Array a)` is a call at the instance's own context
variable, which is `UNRESOLVED CLASS METHOD` by §G23.4 — the same answer a
constrained function's body gets, for the same reason. So the recursive case is
not a deeper lookup; it is the witness case, and it needs verb 6 beside it.
§G22.6 already said `accept/instance-recursive` waits for verb 7 because the
instance has to be `core`'s. It waits for verb 6 as well.

### G23.7 · What verb 3 leaves

Verb 3 is done. What a class declares, what an instance provides, what a
constraint says and where a call goes are all real, in that order, and the
things left over belong to other verbs and are registered as such: defaulting is
verb 5 (§G23.5), witnesses and the recursive case are verb 6 (§G23.6),
enforcement and `core`'s 246 signatures are verb 7 (§G21.3), and `@derive` — the
last temporary rejection, and the only producer of `Core.Origin = Derived` — is
verb 4.

## G24 · `core` declares `Eq`, because `@derive` has nothing to derive without it

2026-09-08. Verb 4 is `@derive`, and the first thing measuring it found is that
it has no target. Structural derivation is defined for `Eq`, `Ord` and
`Inspect` **only** (`classes.md` §8.3 — a user class has no structural rule, so
`@derive(Hashable)` means nothing), and `core` declared none of the three. Every
`@derive` would still have been rejected, just with a better sentence.

§G5 put verb 7 last and called it a flag day. It is one, and **declaring `Eq` is
not part of it**, which is the whole of this section.

### G24.1 · D124 · `class Eq` lands ahead of the flag day, because it costs no flag day

`Basics.eq` was the function `infix non 4 (==) = eq` points at, and it is **not
in Basics's exposing list** — it is an internal name for the kernel's
`Utils.equal`. So renaming it to `equal` frees `eq`, and

```gren
class Eq a where
    eq : a -> a -> Bool
```

is an addition rather than a replacement: `(==)` still points at the kernel and
still works on everything, and `eq` is a method with five instances — `Int`,
`Float` and `Bool` in `Basics`, `String` in `String`, `Char` in `Char`, each of
them the kernel call the operator already made.

**D124: `core` declares `Eq` now.** What it buys is that `@derive(Eq)` has
something to derive and that a corpus case can call the result, which is the
difference between verb 4 landing and verb 4 being described.

Measured. The corpus golden moved in exactly one way — `Basics.eq` became
`Basics.equal`, in 25 files — and no program's output changed; all eight gates
are green. One recording moved and is better for it:
`reject/constraint-unknown-class`'s `NAMING ERROR` now offers `Eq` as a near
name, because there is now a class to be near. An application can write
`eq one one` and `one == one` in one expression and both answer `True`.

### G24.2 · `Ord` could not come with it, and that is verb 6's fault rather than verb 7's

`Basics.compare` **is** exposed, and `core` calls it at a **type variable** —
`Dict`, `Set`, sorting, every `comparable`-constrained function there is. The
moment `compare` is a method, each of those is a class-method call at a variable,
which is §G23.4's `UNRESOLVED CLASS METHOD`: the instance has to be passed in,
and no backend can emit a witness.

So `Ord` is not blocked on rewriting 246 signatures. It is blocked on **verb 6**,
and it is the sharpest available statement of why verb 6 comes before verb 7:
the first constrained signature `core` writes for a function with a body is
uncompilable until specialization exists. `Eq` slipped through because the five
instances it needs are all at concrete types and nothing in `core` calls `eq`
polymorphically yet.

### G24.3 · `Inspect` has no module to live in

`inspect : a -> String`, and `Basics` cannot name `String`: `String` imports
`Basics`, so the reverse import is a cycle. The class has to live somewhere that
can see `String` and that every module can see, and the intersection of those
two is `Debug` — whose own module comment says it "is not available for use in
packages or production", and whose `toString` is documented as unavailable under
`--optimize`. That is the wrong home for a class that `classes.md` §1.1 makes
user-implementable and §2.5 makes a correctness requirement.

`classes.md` §1.1 shows the three classes together and does not say what module
declares them. The candidates are a new default-imported `core` module — which
means adding `inspect` to every program's namespace, and D121 makes exposing the
class expose the method — or `String`, or `Debug`. Registered rather than
guessed; `Eq` did not need the answer and `@derive(Eq)` is enough to land verb 4.

### G24.4 · What the interim looks like, and when it ends

Two spellings of equality coexist, and they do not agree about their domain:

| | `==` | `eq` |
|---|---|---|
| defined on | everything, functions included | `Int`, `Float`, `Bool`, `String`, `Char`, and whatever `@derive(Eq)` adds |
| how | the kernel's structural walker | an instance, resolved at the call (§G23) |
| what `classes.md` §2.3 says | comparing functions must become a compile error | this is what makes it one |

Verb 7 ends it by pointing `(==)` at `eq`, which is the same edit as every other
constrained signature in `core` and needs verb 6 for the same reason `Ord` does.
Until then `==` is what every program uses and `eq` is what `@derive` produces,
and the golden shows both.

*Ended 2026-09-09 by **D141** (§G39). What it actually needed was neither of the
two things this section names: verb 6 was done long before, and the blocker was
implicit structural derivation (§G37) and a witness for a record type (§G38),
because `==` works on everything and a class method works on what has an
instance.*

## G25 · Verb 4: `@derive` writes the instance, and it is an ordinary one

2026-09-08. `@derive(Eq)` on an abstract type produces a working instance.
`UNSUPPORTED ATTRIBUTE` is gone — the last of §G16.1's four temporary
rejections — and `corpus/accept/derive-abstract` compares three constructor
shapes and eight pairs of values through generated code.

The whole of it is `Canonicalize/Derive.hs` plus a field: `Can.Instance` gains
an `Origin`, and `Core.Origin = Derived` has a producer for the first time.

### G25.1 · A derived instance is generated as `Can`, not as source and not as Core

Three places it could be built, and the middle one is right.

**Not source.** Generating the Gren an author would have written and running it
through the parser is what GHC does for `deriving`, and it inherits the
canonicalizer's whole vocabulary for free. It also inherits the module's
namespace: a module with its own `eq` would capture the generated call, and the
error would be about code nobody can see.

**Not Core.** It is what the output is, but building it directly means the
generator is unchecked. A structural comparison that is subtly wrong — the wrong
field, the wrong constructor index — becomes JavaScript.

**`Can`, which is what this does.** The generated instance goes into
`Can.Module._instances` beside the written ones, so it is checked by
`Type.Constrain.Module`'s existing `CLet` for instance methods against the
signature `Canonicalize.Instance.specialize` computes for it — the same function
a hand-written method's annotation comes from. A generator bug is a
`TYPE MISMATCH` on generated code rather than a wrong answer at runtime.
References are already resolved, so nothing the author writes can capture one.
And resolution (§G23) and D123's binding treat it as what it is:

```
derived instance Basics.Eq Case.Point
  eq =
    Case.$i$Eq$Point$eq
```

### G25.2 · Transparent from abstract is the export list, and that is the whole of §G16.1's blocker

§G16.1 refused `@derive` for a reason no other rejection had: the attribute
would have been a *no-op* rather than a lie, and what made accepting it wrong
was §8.1 — `@derive` on a **transparent** type is a redundancy error, and
transparent was what the compiler could not tell from abstract.

It is `Can.isAbstract`, and it is eleven lines: a custom type exposed **without**
its constructors is abstract, and everything else is transparent. The case worth
writing down is the third one — **a type the module does not expose at all is
transparent**, because structure is the meaning when structure is public and a
private type's structure is public to everyone who can name it, which is the
module that declares it and nobody else.

That is also why `deriveInstances` had to move *after* `canonicalizeExports`,
which is the only ordering this section changed.

### G25.3 · What the generator knows, and what it refuses

`eq` is built from the type's shape. A constructor with no payload compares by
being the same constructor; one with a payload compares the payloads; two
different constructors are never equal, which is what the generated inner
`case`'s fall-through is for and why a single-constructor type does not get one.

A **component** is compared by its own instance — `Basics.$i$Eq$Int$eq` for an
`Int` field — which is the whole point of §2.5: `Dict`'s structural answer is
*wrong*, so a type with a `Dict` field has to reach `Dict`'s own. The exception
is a **record**, which has no type constructor and so can have no instance; its
fields are compared inline, in the alphabetical order §2.2 fixes for derived
ordering and for the same reason — a Gren record's field declaration order is
not a property of its type.

Four refusals, and they are four different facts:

| | |
|---|---|
| `REDUNDANT DERIVE` | the type is transparent (§8.1) |
| `DUPLICATE DERIVE` | one class named twice |
| `CANNOT DERIVE THIS` | a component is a function — §2.3's headline: comparing functions is a compile error, not a runtime crash |
| `CANNOT DERIVE THIS YET` | the type has a variable in it |

The last one is verb 6's. `@derive(Eq)` on `type Box a = Box a` writes
`instance Eq a => Eq (Box a)`, whose body compares a field at `a` — a method
call at a type variable, which is §G23.4. It is reported here rather than left
to the resolver because the resolver's message is about a call the author did
not write, at a variable they cannot see.

A class that resolves but is not one of the structural three is
`CANNOT DERIVE THIS`, and a class that does not resolve is the ordinary
`NAMING ERROR` — which today is what `@derive(Ord)` gets, because §G24.2 has not
declared `Ord` yet.

### G25.4 · Implicit derivation is not this, and it needs the interface to carry a class set

§2.1 has two halves. **Explicit** — an abstract type asks — is what landed.
**Implicit** — every transparent type derives structurally, with no attribute —
did not, and the difference is not effort but an interface change: deciding
whether `T` derives `Eq` means knowing whether each of its components does, for
components in other modules, so `Gren.Interface` has to publish a class set per
type and the answer is a fixpoint over the import graph. §2.4 makes that class
set semver-relevant, so it is a published property being designed, not a cache.

The consequence to state plainly: **a transparent type has no `Eq` instance
today.** `eq` works on the five primitives, on anything that asked with
`@derive`, and on nothing else, while `==` still works on everything through the
kernel (§G24.4). `corpus/reject/eq-without-derive` pins the abstract half of
that; the transparent half is registered.

`Core.DataDecl._dataTransparency` and `_dataClasses` are still the placeholders
`Core.Lower.Type`'s comment calls them, for the same reason: the transparency is
computable now, but a class set that is exact for an abstract type and a lower
bound for a transparent one is a field a backend reads for layout carrying an
answer that is sometimes a guess. Both land with implicit derivation.

### G25.5 · What verb 4 leaves

`@derive` is done for `Eq`, which is the only class there is to derive
(§G24.2, §G24.3). `Ord` and `Inspect` each add a generator to
`Canonicalize/Derive.hs` — a different combiner over the same traversal — and
each needs its class declared first. Implicit derivation is §G25.4. The
remaining verbs are unchanged: 5 (defaulting, §G23.5), 6 (specialization, which
three separate findings now point at), and 7 (`core`'s rewrite, which needs 6).

## G26 · Verb 6, part one: a witness is a value, and a definition takes one

2026-09-07. `UNRESOLVED CLASS METHOD` is gone. A signature may say
`Eq a =>` and its body may then call `eq` at `a`; there is no instance to pick
at that call, so one is passed in.

```
same : forall a. (Basics.Eq a) => (a, a -> Basics.Bool)
same =
  \wit $w0 ->
    \x, y ->
      app
        access .eq
          $w0
        x
        y
```

R1 says two things and verb 6 is both of them: **every backend monomorphizes
whole-program by default**, and **witness passing exists in Core and in every
backend as the semantics**. The second is not optional to implement and the
first is a code-size knob over it, so the halves land in that order — witnesses
first, because they are what specialization is defined as optimizing away, and
because until they exist `core` cannot declare `Ord` (§G24.2) and `@derive`
cannot write an instance for a parameterized type (§G25.3). This section is the
first half. The specializer is the second, and R1's "nothing is expected to
reach that path at M1b" becomes true again when it lands.

The pieces:

- `Type/Resolve.hs` is now the **elaborator**: a walk of the module that answers,
  at every use of a constrained name, where its instances come from. It was a
  map over the solver's method uses.
- `Reporting/Error/Instance.hs` has three errors instead of two, and the one
  that changed changed meaning rather than wording (§G26.5).
- `Core/Lower/Expression.hs` binds the witness parameters, applies them, and
  projects a method out of one.
- `Core/Lower/Module.hs` emits one more binding per instance — D125.
- `Generate/CoreJS/Expression.hs` gained two lines and no machinery.
- `Type/Type.hs` lost `CMethod`, `Type/Solve.hs` lost `MethodUse`, and
  `AST/Canonical.hs` gained `contextOrder` and `InstanceHead._ih_methods`.

### G26.1 · A witness is a record, and an instance's table is a binding — D125

**D125: every instance gets one Core binding holding its method table, named by
the `_ih_witness` the head already publishes, and a witness value is a reference
to it.**

D123 made an instance's *methods* ordinary bindings, because a resolved call has
to name the code it calls. A witness is the same argument one level up: a call
at a type variable has to name the *table* it is handed, and handing one over
means there is a value to hand. So:

```
$i$Eq$Int : { eq : (Basics.Int, Basics.Int -> Basics.Bool) }
$i$Eq$Int =
  record
    .eq =
      Basics.$i$Eq$Int$eq
```

**A witness for `C t` is a record with one field per method of `C`, at `t`.**
That is the whole representation, and it is chosen because it needs nothing new
anywhere: `EWitLam` and `EWitApp` are a lambda and a call, `EAccess` is the
projection, and `Generate.CoreJS` emits all three with the code it already had.
The two nodes stay separate from `ELam`/`EApp` for the reason C2 gives — R1's
specialization erases exactly those four and nothing else — rather than because
they behave differently.

An instance with a context builds a table from tables, so its binding is an
`EWitLam` over that context and its fields are its own methods applied to the
parameters:

```
$i$Eq$Box : forall a. (Basics.Eq a) => { eq : (Case.Box a, Case.Box a -> Basics.Bool) }
$i$Eq$Box =
  \wit $w0 ->
    record
      .eq =
        witapp
          Case.$i$Eq$Box$eq
          $w0
```

which makes the witness for `Eq (Box (Box String))` that binding applied to
itself applied to `String`'s — the recursive case §G23.6 left open, arrived at
by construction rather than by a deeper lookup.

**What that buys is that nothing else has to learn what a witness is.** It is a
definition, so `Core.Refs`, the linker's reachability, the passes, DCE and the
backend already know what to do with it. Measured: not one `link/` golden moved.
`accept/derive-abstract` gains two witness bindings in its module's Core and its
linked program is the same 88 bindings it was, because every call in it resolves
to an instance directly and nothing needs a table. **An instance nothing needs a
witness for costs nothing**, exactly as D123 measured for an instance nothing
calls.

The alternative was to build the record at each use site. It needs no published
name, and it puts a fresh record at every call — the cost of a class method
would then depend on how many times it is called, which is the one property a
dictionary representation is judged on.

**Three things are still not quantified**, and each is the same simplification
L2 makes for binder types rather than a new one: the `EGlobal` for a
witness-abstracted binding carries the type it has *after* its witnesses are
applied, and so does the use site's `EWitApp`. A definition is quantified in
Core exactly when it is constrained — `lowerAnnotation` for those, `lowerType`
for the rest — and no `ETyLam` binds the variables that `TForall` names, because
type abstraction is specialization's half of verb 6 and a `TForall` with nothing
to bind it is what L2 refused to write.

### G26.2 · The elaborator reads the node's type, because the solver has no one place

§G23 recorded the class parameter's variable in the solver — `CMethod` was
"`CForeign` plus one line" — and wrote down why: recovering it later "would mean
matching the node's solved type back against the declared one, which is a
second, weaker way of computing something the solver already knows."

**That reason does not survive the general case, and `CMethod` is gone.** The
question is no longer asked only of method uses: every use of a name whose
annotation carries a context needs to know what its constrained variables came
out as. There are four ways a name is used and the solver has a different
constraint for each — and one of them, `CLocal`, is a use of a *top-level name
in its own module*, which is most of what a constrained `core` does (`Dict.set`
calls `Dict.setHelp`). `CLocal` copies a generalized variable through
`makeCopy` and never names its parts; recovering the instantiation there means
either giving `Env` more than a `Variable` or giving `Can.VarTopLevel` its
annotation and letting a recursive use typecheck against it, which is what
`reject/polymorphic-recursion` exists to stop.

So the elaborator matches instead: the declared type of the name against the
type the solver recorded for that node. It is first-order and total — §G21
already checks that a constrained variable is one the type binds — it is one
rule for all four use forms, and it is possible only because M1a records a type
per node for an unrelated reason. A `Binop` is the one node whose own type is
not the operator's; its operator's type is rebuilt from the operands', which is
what the lowering already does with it.

`Type.Type.Constraint` is back to the seven constructors it had before §G23,
and `Type.Solve.Solved` to two fields.

### G26.3 · A rigid variable's name is the signature's, so node types may not rename one

Found by the second corpus case, which is what a second one is for. A module
with two `@derive(Eq)` parameterized types reported

```
`eq` is a method of the `Eq` class, and here it is used at the type variable `a1`
```

for a body whose signature says `a`. `Type.Type.addName` renames a duplicate:
two distinct rigid variables both called `a` come out as `a` and `a1`. That is
right for an annotation and for a message showing one type at a time, and wrong
for node types, which are **every node in the module at once**: a rigid variable
is scoped to the definition whose signature names it, no node type mentions two
of them, and two definitions each writing `a` is ordinary rather than a clash.

So `toNodeTypes` collects with `keepVarNames`, which registers a name and never
renames it. `toAnnotation` is unchanged.

This was already wrong before verb 6 and was invisible: a definition's Core type
comes from its annotation and its binders' types come from node types, so a
renamed rigid made the two disagree and nothing read them together. A witness
parameter is looked up by class and variable *name*, which is what made it
visible.

### G26.4 · The solver strips a context, so the interface puts it back

Found by widening the same case to two modules, which is the other thing a
corpus case is for. `same` called from another module returned `True` for
everything.

`Type.Type.toAnnotation` returns every variable unconstrained and has to: the
unifier's classes are its own three-way enum and `Basics.Num` is not declared
anywhere until verb 7, so pointing a `Can.Class` at one would be inventing a
reference (§G21.3). `Gren.Interface._values` is built from those annotations, so
**a constrained function published no constraint** — and an importer that sees
no constraint passes no witness, which compiles and is wrong. The witness
parameter was read as the first argument.

`Compile.withContexts` puts each written context back before the annotation is
published. Only the payloads move; the variables and the type are the solved
annotation's, and the two agree about names because a rigid comes back from the
solver under the name the signature gave it — which is §G26.3 again, from the
other side.

Worth stating as a rule, because verb 7 will delete the reason for it: **what a
module wrote is the authority on its context, and what the solver returns is the
authority on its type.** The two are separate today because the solver has no
vocabulary for a declared class.

### G26.5 · What this closes

Three findings pointed at verb 6 and a fourth was a temporary rejection.

| | |
|---|---|
| §G23.4 · a method call at a type variable is not compiled | closed. `UNRESOLVED CLASS METHOD` is gone |
| §G23.6 · an instance's context is not discharged | closed. `reject/instance-context-not-discharged` |
| §G25.3 · `@derive` refuses a parameterized type | closed. `CANNOT DERIVE THIS YET` is deleted |
| §G24.2 · `core` cannot declare `Ord` | unblocked, not done. Declaring it is verb 7's edit |

**`UNRESOLVED CLASS METHOD` did not move, it changed meaning.** It said "I
cannot do that in this version"; the same program now reports
`UNCONSTRAINED TYPE VARIABLE`, which is a fact about the *signature* — the fix
is `Eq a =>` and the message says so. `reject/method-at-unconstrained-variable`
is that file and `accept/constrained-function` is the same file with the
constraint written.

A method whose own signature names a second class (§G21.1) is
`UNSUPPORTED METHOD SIGNATURE`: one class picks the instance, and there is no
second one to pass. Registered rather than built, because nothing declares such
a method.

The corpus grew four cases:

| | |
|---|---|
| `accept/constrained-function` | two modules, so the constraint crosses one |
| `accept/derive-parameterized` | `Box a` and `Pair a b`, nested two deep |
| `reject/method-at-unconstrained-variable` | the message that names the fix |
| `reject/instance-context-not-discharged` | `Eq (Box (Int -> Int))`, which used to compile |

`tests/Type/ResolveSpec.hs` is ten cases about building one witness, and
`tests/Core/LowerExpressionSpec.hs` two more about lowering one; 285 pass.

Two things the wire format gained without being touched: `wit_lam` and `wit_app`
have producers, and the corpus reaches them — 7 and 22 occurrences across 73
modules, where `harness/wire/COVERAGE.txt` had them marked "specialization is
M1b's; there are no witnesses yet". Fifteen of C2's twenty-one expression nodes
are now round-tripped by real programs rather than only by
`tests/Core/WireSpec.hs`.

### G26.6 · What verb 6 leaves

The specializer. It is a whole-program Core→Core pass, it runs where
`Core.Pass.run` already runs — after every module's Core is in hand and before
`Core.Program.link` — and what it erases is the four nodes C2 marks: `ETyLam`,
`ETyApp`, `EWitLam` and `EWitApp`. Two things have to be decided when it is
written and neither is decided here: whether it monomorphizes every polymorphic
definition or only the ones a constraint rides on, and what `Core.AST.isSpecialized`
should say about a module the pass has not reached. Its gate is the harness's own
shape — the same programs, with and without it, answering the same — which is
what `geng-hs` and `geng-hs-passes` are already for.

Until it lands, the default path carries dictionaries, which R1 says it should
not. That is a schedule statement and not a design one: nothing about the
witnesses above is a fallback the specializer keeps, and R1's own reason for
monomorphizing — that it is a code-size knob rather than a semantic choice — is
what makes landing them first safe.

Verb 5 (defaulting) is unchanged and is what `same 3 3` still needs: both corpus
cases name their integers rather than writing literals, because a literal's type
is an unsolved numeric variable and a variable is not something an instance can
be picked by (§G23.5).

## G27 · Verb 6, part two: the specializer

2026-09-08. A constrained definition is now compiled once per witness it is
ever handed, and the witness is gone from the emitted program. `Core/Pass/Specialize.hs`
is a whole-program Core→Core pass at `Core.Pass.run`, behind
`GENG_CORE_PASSES=specialize`, and `harness/run.py`'s `geng-hs-spec` is the
target that runs the corpus through it.

```
same : Eq a => a -> a -> Bool             same$s0 = \x, y -> Basics.$i$Eq$Int$eq x y
same = \wit $w0 -> \x, y ->        ⟹      same$s1 = \x, y -> String.$i$Eq$String$eq x y
  app (access .eq $w0) x y                same$s2 = \x, y -> Char.$i$Eq$Char$eq x y

same (wit Basics.$i$Eq$Int) 1 2           same$s0 1 2
```

R1's two halves are now both built. §G26 said the second becomes true again
when this lands, and it does: on every corpus program, no reachable binding
carries a witness node, and the check is a flag rather than a claim (§G27.4).

The pieces, and there are fewer than §G26 needed:

- `Core/Pass/Specialize.hs`, the pass. New, and the only new file.
- `Core/Pass.hs` runs it **first**, before the two per-module passes, so a copy
  is a definition those passes see like any other — `Core.Pass.TailCall` in
  particular finds a copy's self call, which is to the copy's own name.
- `Core/Program.hs` gained `unspecialized`, which is where D127 puts the
  question.
- `Core/Dump.hs` gained `GENG_SPECIALIZE_STRICT` and `builder/src/Generate.hs`
  the four lines that read it.

Nothing in the frontend moved, no node was added or deleted, and
`Generate/CoreJS` was not touched at all — the pass's output is Core the backend
already knew how to emit, which is C4's claim about an optional pass holding for
a third one.

### G27.1 · What it erases is witnesses, not types — D126

**D126: the specializer monomorphizes the definitions a witness rides on, and
not every polymorphic definition, because the two type-level nodes C2 marks for
it have no producer.**

§G26.6 left this open as a choice between R1's answer — every backend
monomorphizes whole-program — and the narrower one. It is not a choice, and the
measurement that settles it took one grep: **`ETyLam` and `ETyApp` do not occur
in the compiler outside `tests/Core/WireSpec.hs`.** `Core/Lower/Expression.hs`
says so in its own header and has since M1a, deliberately —

> **No `ETyLam` or `ETyApp`.** Type abstraction pairs with witness abstraction
> and both are the elaborator's, at M1b (D10). Introducing type application
> alone would mean computing an instantiation at every use site for a node
> nothing reads yet.

— and §G26 built the witness half of that pair without building the type half,
because a witness is a *value* and needs no type application to pass. So
"monomorphize every polymorphic definition" would mean *first building* type
abstraction at every generalized definition and type application at every use
site, in order to erase it again in the same pass. That is not the extent knob
R1 describes; it is a new frontend obligation wearing the knob's clothes.

R1 calls the extent a **code-size knob rather than a semantic choice**, which is
exactly the licence to set it where there is something to turn. The knob's other
position stays available and its precondition is now written down: a producer
for those two nodes. Until there is one, `Core.AST.isSpecialized` answers about
four nodes of which two cannot occur, which costs nothing and is honest — the
predicate is about the IR, not about this pass's reach.

This is the second time a decision in this milestone turned out to be a
measurement (§G18's `++`, D120). Both times the option list was the wrong list.

### G27.2 · Erasing a witness has two halves, and the second is the one that pays

Substituting the witness parameter away is the obvious half and on its own it
buys nothing. `same`'s body reads `.eq` out of the record it was handed; replace
the parameter with the table and the body reads `.eq` out of a record whose
identity it now knows — still a record, still a field lookup, and now duplicated
once per instantiation. Measured on `accept/constrained-function` before the
second half was written:

```
$author$project$Helper$same$s1$ = function(x, y) {
	return A2($gren_lang$core$Char$$i$Eq$Char.eq, x, y);
};
```

So the pass also **folds the projection**: `table.method` becomes `method`. The
condition is stated structurally rather than by asking which bindings are
instance tables — a top-level binding whose value is a record *all of whose
fields are names*, which is the shape D125 gives every instance table and,
after the first half, gives every specialized one too. A field that is a name
can replace the projection that reads it without duplicating any work, and that
is the whole of what makes the rewrite safe. The same line afterwards:

```
$author$project$Helper$same$s1$ = function(x, y) {
	return $gren_lang$core$Char$$i$Eq$Char$eq$(x, y);
};
```

A direct call. With nothing left projecting out of them, the tables themselves
become unreachable and `Core.Program.link` drops them — which is why the pass
needs no rule about deleting anything, including the generic bindings it made
copies of.

### G27.3 · The pass is allowed to give up, and that is why witnesses came first

A witness application whose argument is the enclosing definition's *parameter*
cannot be specialized where it stands: the parameter has no value until the
enclosing definition is itself specialized, which happens when one of *its*
callers is. The pass therefore reads a witness expression into a closed tree of
instance names, and **failing to read one is not an error** — the site keeps its
`EWitApp` and runs.

That is not a fallback invented here. It is §G26's path, still correct, still
emitted by `Generate.CoreJS`, and it is the reason the halves landed in this
order. A specializer built before witnesses would have had to be total, because
there would have been nothing to fall back to; built after them it can be a
best-effort pass, which is what lets the depth cap below be a budget rather than
a correctness condition.

The cap is 16 and exists for polymorphic recursion — a constrained definition
that calls itself at a *larger* witness, where the demand set is infinite and no
whole-program pass can enumerate it. `reject/polymorphic-recursion` says the
frontend refuses the shape today, so the cap is defensive rather than load-bearing;
a witness for `Eq (Array (Array Int))` is three deep.

*Amended by §G54 (D353, D355), 2026-09-18:* a free type variable captured by
a callee's substitution grew a built record witness without any polymorphic
recursion in the source, and the cap did not see it, because a built witness
counts as 1 deep. What stops that growth is not the cap: a built witness whose
type has a variable in it is not closed, and so is never a key (§G54.4).

### G27.4 · "Has this been specialized?" is a question about a program — D127

**D127: `Core.AST.isSpecialized` stays an expression predicate, and the
module-level claim moves to `Core.Program.unspecialized`, because a module has
no honest answer.**

§G26.6 left open what `isSpecialized` should say about a module the pass has not
reached. The answer is that the question is malformed at that scale. A module
legitimately holds a witness-abstracted binding whose only instantiations are in
another module — that is what an exported constrained function **is**, and
`Helper` in `accept/constrained-function` is one. Asking a module whether it has
been specialized is asking it about code it does not contain.

A linked program is where the question is well posed: it is where *reachable* is
defined, and it is where every instantiation any of its code asks for is in
hand. So `Core.Program.unspecialized` reads `_progBindings` — the reachable
bindings, in link order — and names the ones still carrying one of C2's four
nodes.

This also settles where the check can live. `Core.Pass.run` has every module but
**not the roots**, so it cannot tell a binding nothing reaches from one the pass
failed to reach; `builder/src/Generate.hs` has both. `GENG_SPECIALIZE_STRICT=1`
makes it refuse to emit such a program, naming the bindings. It is off for an
ordinary build, because §G27.3 makes giving up legitimate, and on for
`geng-hs-spec` — which turns "the pass is complete on every program the corpus
has" from something measured once into something that goes red when it stops
being true.

Checked that the flag is not vacuous: with it on and the pass off,
`accept/constrained-function` fails and names `Helper.same`, `Helper.twice` and
`Case.results`.

### G27.5 · What it costs, measured

Whole-program specialization is usually a code-size *risk*, so the number worth
writing down is the emitted program's size. On every corpus case where the pass
does anything, the output got **smaller**:

| case | plain | specialized | delta | copies | witness tables left |
|---|---|---|---|---|---|
| `accept/constrained-function` | 109,206 | 109,204 | −2 | 5 | 0 (was 3) |
| `accept/derive-parameterized` | 110,260 | 110,066 | **−194** | 4 | 0 (was 3) |
| `accept/derive-abstract` | 109,621 | 109,621 | 0 | 0 | 0 |
| `accept/pattern-shapes` | 112,091 | 112,091 | 0 | 0 | — |
| `accept/task-race` | 108,408 | 108,408 | 0 | 0 | — |

Three things this says. The copies are cheap because a constrained body is small
and the corpus instantiates each at two or three types; the tables and the
generic bindings they replace are not free, so at these counts the trade is a
net loss of bytes. `derive-abstract` makes **no copies at all** — every call in
it is at a known type, which resolves to the instance's method directly (D123)
and never builds a witness, so there is nothing for this pass to do. And a
program with no classes in it is emitted byte-for-byte unchanged, which is the
property that let the five-target corpus run stay green without a single
expectation moving.

The number that is *not* here is the one that matters later: `core` has no
constrained signatures yet beyond `Eq`'s instances, so verb 7's 246 is where
code size becomes a real question and where this table has to be produced again.

### G27.6 · What verb 6 leaves

Nothing, for M1b's purposes. Both halves of R1 are built, the corpus runs
through the specializer with every answer unchanged, and no reachable binding in
any of those programs carries a witness.

Three things registered rather than fixed:

- **~~A local constrained definition is not specialized.~~** *Done by D357
  (§G55), 2026-09-18.* The pass indexes
  top-level bindings, so a `let`-bound annotated definition with a constraint
  keeps its `EWitLam`. Nothing in the corpus or in `core` writes one, and
  `GENG_SPECIALIZE_STRICT` is what will say so when something does.
- **A copy's type still quantifies the variables its instantiation fixed.** The
  constraint list is dropped and the `TForall` is not. This is the same
  looseness §G26.1 already registered about a witness-abstracted binding's type,
  L2's about binder types generally, and it ends the same way — when something
  reads these types, which today nothing does.
- **The copies are not shared across a mutually recursive group's members**
  beyond what `Core.Order` regroups; a module that gains copies has its
  definition order recomputed by `Core.Order.groups`, which is a third caller of
  C14's one rule rather than a second rule.

What is next is not verb 6. It is **verb 5**, defaulting: `same 3 3` still does
not compile, and both class corpus cases still name their integers rather than
writing literals (§G23.5).

## G28 · Verb 5: an ambiguous constrained variable takes the default

2026-09-08. `same 3 3` compiles and runs. `classes.md` §0's rule is in
`Type/Class.hs` and its two moments are in `Type/Solve.hs`.

```
same 3 3          ⟹   witapp Helper.same Basics.$i$Eq$Int
                        3int
                        3int
```

The pieces are small — `Class.defaultsTo`, two calls and about sixty lines in
the solver — and §G4 predicted that: *"cost: small in code, high in placement
risk."* The placement is what this section is about, and the risk was real: the
placement the brief gave is wrong, and the corpus case is the thing that says so.

### G28.1 · D128 · Defaulting has two moments, and the brief named one of them

**D128: a constrained variable takes the default at two points — where a
generalization pops a rank and the header does not mention it, and at the end of
the solve where the module's environment does not mention it and generalization
never made it generic.**

§G4's verb 5 said: *"It runs at generalization time, which is `Type/Solve.hs`,
which is the file with the ranks in it."* Half right. Written that way and
measured, `same 3 3` **still** reported `UNCONSTRAINED TYPE VARIABLE`, and the
reason was visible the moment the young pools were printed: across the whole
module, **not one `FlexSuper` ever reached `generalize`**.

`main : String` is why. `Type.Solve` has four `CLet` cases and only the last of
them pops a rank; a definition whose annotation has no type variables is
`CLet [] [] header headerCon subCon`, which solves its body at the *current*
rank and generalizes nothing. So the most ordinary program in the language —
an annotated definition with a literal in it — never reaches generalization
time at all, and the one moment the brief named is the one that does not fire
for it.

The second moment is the end of `Solve.run`, and it is not a patch on the first.
They are one rule with two witnesses for the same fact, which is that **nothing
can reach the variable**:

| | the candidates | what says nobody owns them |
|---|---|---|
| a rank is popped | what generalization just made generic | the header does not mention it |
| the solve is over | every variable in a recorded node type | the environment does not mention it, **and** it was never generalized |

Both are needed and the corpus says so: with the first moment disabled,
`accept/defaulting`'s `whatever : a -> String` row fails — that definition's
annotation *does* have a variable, so it pops a rank and generalizes the
literal's variable into nothing. With the second disabled, every other row does.

### G28.2 · The `noRank` half is what protects a local polymorphic binding

The end-of-solve test has two clauses and dropping either one breaks something
real.

Without the environment clause, `zero = 0` — unannotated, exported — becomes
`Int`, and `zero + 1.5` becomes a type error. §0 says in as many words that an
exported polymorphic numeric constant is not an ambiguity case; this is that
sentence as a condition. A **rigid** variable needs no clause at all: it is the
annotation's by construction, which is why `zero : Num a => a` keeps its `a`
without a rule about annotations and why `reject/method-at-a-numeric-variable`
still reports the error it did.

Without the "never generalized" clause, a local one breaks instead:

```gren
let n = 1
in String.fromInt (n + 1) ++ "/" ++ String.fromFloat (n + 0.5)
```

`n` generalizes to `number` and each use instantiates its own copy, so the two
uses really are `Int` and `Float`. The generic variable is in no top-level type,
so the environment clause alone would default it — leaving a binding typed `Int`
underneath a use typed `Float`, which is a *lie* in Core where `number` was
merely vague. It was generalized, so it is somebody's, and it is left alone.

Both are rows in `accept/defaulting`, because both are the kind of thing that
passes review and fails a program.

### G28.3 · D129 · The rule is a candidate list, not a case on which class is present

**D129: `Class.defaultsTo` is an ordered candidate list checked against
`admitsAtom`, which is the same membership table the unifier reads.**

§0 states the rule as a case analysis — `Float` if `Fractional` is among the
constraints, `Int` otherwise, with a separate clause making
`{Fractional, Integral}` a type error and another listing which open classes do
not block. Written as `[Int, Float]` filtered by "does this type satisfy every
class on the variable", all four clauses collapse into one line, and three
things follow that the case analysis leaves as prose:

- **The defaulting rule and the unifier read one table.** "Does the default
  satisfy the constraints" stops being a second statement of what is in each
  class. D2 adds four integer types to `admitsAtom`; there is nothing to
  remember to change here.
- **§0's `Fractional` clause falls out rather than being written.** `Int` is
  first and `Fractional` will not admit it, so a `Fractional` variable lands on
  `Float` the day that class exists, with no edit.
- **§0's "type error" clause is already `Class.inhabited`'s** (§G18). A variable
  constrained by both `Fractional` and `Integral` is refused where it is
  *created*, which is earlier than defaulting and names a better place. §0 was
  right that it is a type error rather than an ambiguity; it did not have to be
  this rule's business to say so.

`Appendable` is excluded by the same table — no candidate is appendable — which
is §0's list of defaultable classes read off `admitsAtom` instead of restated.
It leaves with D13.

### G28.4 · Measured: it fires nowhere in `core` and nowhere in the old corpus

`harness/core-golden.py`'s `deps.sha256` did not move. Not one of `core`'s 46
modules emits different Core with the rule on, and neither did any corpus case
that existed before this section — `core` is annotated throughout, so its
numeric variables are rigid or reach a header, and the corpus's class cases were
written around the gap on purpose.

So the rule's own evidence had to be written:

| | |
|---|---|
| `accept/defaulting` | nine rows: both moments, both clauses of the second, and the shapes that need no rule |
| `reject/method-at-a-numeric-variable` | the boundary — a variable a signature binds is not ambiguous, and closing it would silently narrow the function (renamed from `method-at-a-magic-variable` with D135, when `number` stopped being one) |

The second is a rejection on purpose. A naive rule that defaulted rigid
variables turns it *green*, which no acceptance case would notice.

And the payoff §G23.5 promised is spent: `accept/constrained-function` and
`accept/derive-parameterized` now write `same 3 3` and `box 3` where they had
`three` and `four` bound to `Int` beside them. Three golden files moved, all of
them by losing those bindings.

### G28.5 · What verb 5 leaves

- **The ambiguity error of §0 is not built.** A variable that is unresolved and
  *not* defaultable — an ambiguous `appendable`, or a user class alone — is left
  as it is rather than reported. Nothing produces one today: a declared class's
  constraint is not in the unifier's vocabulary at all (§G21.3), so the only
  non-defaultable sets are `Appendable`'s, which D13 deletes. The error becomes
  reachable, and therefore writable, in verb 7.
- **`Eq number =>` is what the error still suggests** when a method is called at
  a rigid magic variable. It is the right shape and the wrong name, and the name
  stops being magic in verb 7.
- **`Fractional`, `Integral` and `Bits` do not exist**, so every default today is
  `Int`. D129 is what makes that a fact about the vocabulary rather than about
  the rule.

Next is **verb 7**, `core`'s rewrite — the last one, and the flag day §G5
described.

## G29 · Verb 7, part one: `core` declares `Ord` and `comparable` stops being magic

2026-09-08. `comparable` is an ordinary type-variable name. `Basics` declares

```gren
class Ord a where
    compare : a -> a -> Order
```

with instances for `Int`, `Float`, `String`, `Char` and `Array a`; `Dict`, `Set`,
`Array` and `Basics` are written against it; and `Type.Class.Class` has lost a
constructor. `Class.fromName` — D120's bridge — is down to two clauses from four.

The window §G5 warned about, the one in which nothing builds, was **zero**.
`Ord a =>` compiled before `comparable` stopped meaning anything, because verb 6
had already built the witnesses, so `core` was rewritten first and the enum edit
was a no-op for it. That is worth stating because §G5's forced constraint —
"7 cannot be split from 2" — was read as *one edit*, and it is only *one order*.

### G29.1 · D130 · An open class leaves the unifier and a closed one stays, so the flag day is two

§G5 counted 246 magic type variables and called their replacement a single
moment. Measured, they are two populations with two mechanisms:

| | occurrences | modules | becomes | checked by |
|---|---|---|---|---|
| `comparable`, `comparable2` | 126, now none | four: `Dict` 23 lines, `Set` 15, `Basics` 11, `Array` 4 | `Ord a =>` | the elaborator, at an instance |
| `number` | 108 left | twenty | `Num a =>` | the unifier, at a table |
| `appendable` | 4 left | `Basics` | deleted with `++` | — |

The `comparable` column is the surprise inside §G2's 246. It is 126
*occurrences* over **four modules**, because `Dict` and `Set` write the word on
every line of themselves and nothing outside those four writes it at all — so
the half of the flag day that sounded largest was the one that touched the
fewest files.

`Ord` is an **open** class: it has a method, instances and witnesses, so "is
this type ordered?" is the instance lookup §G23 and §G26 already built, and the
unifier has nothing left to do. `Class.Ord` therefore **deletes** rather than
being pointed at a declared name, and `admitsAtom Ord`, `arrayObligations Ord`
and the `Num`-entails-`Ord` rule go with it.

`Num` cannot go the same way. `classes.md` §1.2 keeps it **closed** —
membership fixed by the compiler, no user instances — precisely so that `(+)`
stays a kernel primitive rather than a method reached through a witness record.
A closed constraint is a fact about a type, and the place a fact about a type is
checked is unification.

**D130: an open class's constraint is enforced by witness resolution and leaves
the unifier; a closed class's is enforced by unification and stays.** So verb 7
has two flag days rather than one, `Class.fromName` loses two clauses now and
the rest with `Num` and D13, and each half can be measured on its own.

***Amended by D144, 2026-09-10*** (`docs/m1b-int.md` §I11): a closed class's
constraint is *also* enforced by witness resolution, because `Num` has methods
now and a method has to come out of an instance. "Enforced by unification and
stays" is still true and is still what `admitsAtom` does — what is no longer
true is the corollary this section drew from it, that a closed constraint
therefore costs nothing at run time. `Can.witnessOrder` is deleted and
`contextOrder` is the whole list.

### G29.2 · What `core` says now

| before | after |
|---|---|
| `compare : comparable -> comparable -> Order` | a method of `class Ord` |
| `lt, gt, le, ge : comparable -> comparable -> Bool` | `Ord a => a -> a -> Bool`, written in Gren over `compare` |
| `min, max : comparable -> comparable -> comparable` | `Ord a => a -> a -> a` |
| `clamp : number -> number -> number -> number` | `Ord a => a -> a -> a -> a` |
| `Array.sort : Array comparable -> Array comparable` | `Ord a => Array a -> Array a`, `= sortWith compare` |
| `Array.sortBy : (a -> comparable) -> …` | `Ord b => (a -> b) -> Array a -> Array a` |
| `Dict.get : comparable -> Dict comparable v -> Maybe v` | `Ord k => k -> Dict k v -> Maybe v` |
| `Set.member : comparable -> Set comparable -> Bool` | `Ord a => a -> Set a -> Bool` |
| `Math.abs : number -> number` | `Ord number => number -> number` |

Three of those rows are worth a sentence each.

**`lt` and its three siblings stop being kernel calls.** They were
`Gren.Kernel.Utils.lt`, and a kernel comparison cannot read a witness: it would
go on answering structurally for `Int` and `String` and be wrong for every type
with a written instance — `Float` included, which is the next section. So they
are `when compare a b is …` now, and every `<` in every program is a `compare`
and an `Order`. §1.1 always said they "desugar to `compare`"; this is that
sentence costing something.

**`clamp` loses its numeric constraint rather than gaining a second one.** It
compares three values and adds none, so `Ord a => a -> a -> a -> a` is both more
general and more honest. It was the one place `number` and `comparable` met in
`core`, and the meeting was spurious.

**`Math.abs` is the one place they really meet**, and it is written
`Ord number => number -> number`: both mechanisms at once, on one variable, one
of them by name and one of them written down. It reads oddly and it is exactly
what the interim is. Verb 7's second half writes it `(Num a, Ord a) => a -> a`.

`Array`'s instance is the recursive one §G22.2 promised and had no source for:

```gren
instance Ord a => Ord (Array a) where
    compare a b =
        compareFrom 0 a b
```

Lexicographic, written in Gren, because the element's ordering is the witness the
instance is handed and the kernel cannot call one. `_Array_sort` and
`_Array_sortBy` now have no callers.

### G29.3 · A2 lands with it, because half of A2 is the `Ord Float` instance

`arithmetic.md` A2 makes every NaN one equivalence class sorting after
everything, so that `Ord Float` is a total order and a `Dict Float v` cannot
silently lose a key. Writing `instance Ord Float` is the moment to write it, and
`_Utils_eqHelp` gains the other half — `x !== x && y !== y`, four lines, one
comparison on the unequal path, exactly as A2 costed it.

Both corpus cases flip for every `geng-*` target and `stock-gren` is the only one
still excused:

| | before | after |
|---|---|---|
| `accept/float-eq-total` | diverges everywhere | passes on the fork |
| `accept/float-nan-dict-key` | diverges everywhere | passes on the fork |

The kernel half was not optional. `compare` is a method now, so its rows would
have flipped on their own and `==`'s would not, and a corpus case has **one**
`divergence.txt` for all its targets by construction ("one file for all of
them"). Half a flipped case is a second record and new harness machinery; A2 is
decided and its `==` half is four lines of JavaScript.

Note what did *not* land: `(==)` still calls the kernel's structural walker
rather than `Eq`'s method. §G24.4 makes that verb 7's too, and it needs implicit
derivation (§G25.4) first — every `==` on a user type would otherwise be a
missing instance. What is true now is that the kernel's answer and the class's
agree about NaN, which is what makes them the same specification rather than two.

### G29.4 · D131 · A published package cannot compile against the rewritten `core`

`gren-lang/node` 6.1.3 stopped compiling. Not because it is wrong: `HttpServer`
and `FileSystem` each build a `Dict` in a `let` whose key type generalizes, and a
generic `Dict.set` needs an `Ord` witness that a `comparable` never had to
supply.

**D131: from this point a `geng-*` target's `gren-lang/node` is the fork's
checkout, as a `local:` path** — which is D104 for `core`, said again about the
package above it. `harness/run.py` grew a `node()` beside its `core()`, and
`stock-gren` keeps the published 6.1.3 because it is still the pre-fork oracle.

§G10 said stock stops being an oracle at M1b. This is that sentence about the
*package set* rather than about the compiler: a package written against magic
type variables is a package written against a language the fork no longer has,
and there is no version of `core` that is both.

### G29.5 · D132 · Kernel JavaScript cannot call a constrained binding

`Gren/Kernel/Node.js` built the environment-variable dictionary like this:

```js
dict = A3(__Dict_set, key, obj[key], dict);
```

and `HttpClient.js` built two header dictionaries the same way. `Dict.set` takes
an `Ord` witness before its key now, so `A3` on a one-argument function curries
into nonsense: the witness slot gets the key, the dictionary is a partial
application, and every later lookup misses.

**It is a wrong answer at runtime, not a compile error.** The corpus did not
catch it — no case reads an environment variable — and neither did any type. What
caught it was `GENG_SPECIALIZE_STRICT`: the kernel's reference kept the *generic*
`Dict.set` reachable, so `geng-hs-spec` refused to emit the program and named the
two bindings. That gate exists because D127 made "has this been specialized?" a
question about a linked program; it turns out to answer a different question too.

**D132: a binding kernel code calls must be unconstrained.**
`Dict.fromStringPairs : Array { key : String, value : v } -> Dict String v` is
the constructor the three call sites use; `Ord String` is resolved where the type
is known, so the compiled function takes only its argument. It has to be
*exposed*, because a kernel chunk's `import Dict exposing (…)` header is an
exposing list like any other — an unexposed name is a `CrawlCorruption` in the
dependency build, which reports "PROBLEM BUILDING DEPENDENCIES" and no detail at
all.

The rule generalizes past this fix: every constrained signature `core` writes is
a potential arity change under the kernel, and the arity change is silent. The
next class to reach a kernel-called function should be checked against
`GENG_SPECIALIZE_STRICT` before anything else.

### G29.6 · An unannotated definition cannot carry an inferred constraint

This is the gap the flag day opened, and it is bigger than a footnote.
**Closed the same day, in §G33** (D136, D137) — including the last paragraph's
estimate of what closing it would take, which was wrong.

```gren
countDown n =
    if n <= 0 then
        []

    else
        Array.pushLast n (countDown (n - 1))
```

Its type is `(Num a, Ord a) => a -> Array a` — a context nobody wrote. A written
context reaches the elaborator on the annotation; an inferred one has nowhere to
live, because an unannotated definition's type is the solver's and
`Type.Type.toAnnotation` hands it back with the constraint list emptied. So the
`<=` inside the body has no witness to reach for and the definition is refused.
Before classes it compiled, because `number` entailed `comparable` *inside the
unifier* — which is exactly the entailment D130 deleted.

Four sites in `core` and `node` hit it, each fixed by annotating the local or
inlining it — `Random.weighted`'s `normalize`, `HttpServer.dictFromPairs`'s
`mapper`, and `FileSystem.onEffects`'s `taskStopper` and `taskSpawner` — and two
REPL sessions hit it in a form that has nothing to annotate.

It has two shapes and they want different answers:

| | | |
|---|---|---|
| `countDown n = … n <= 0 …` | a **function**, and staying polymorphic is right | infer the context |
| `Set.fromArray [3, 1, 2]` at the REPL | a **value**, and `Set Int` is right | `classes.md` §0's defaulting |

The second is the sharper one. §0's rule exists for it and D128 deliberately does
not apply it to a variable the environment mentions, because that is what keeps
an exported `zero = 0` polymorphic. The rule cannot see the demand either way:
`Ord` is not in the unifier's vocabulary any more, so the solver generalizes a
variable it does not know is constrained. Closing this means the elaborator's
answers reaching the solver — D113's "constraint solving is a phase after
unification, carrying unsolved constraints through generalization", which the
current design simplified away and verb 7 has now outgrown.

Registered, with the evidence written down: `corpus/reject/inferred-constraint`
pins the message, and `harness/repl/declarations` and `harness/repl/effects`
record the two shapes as REPL divergences.

This is not the registered "a local constrained definition is not specialized",
which is about an *annotated* one and is a speed question. This one does not
compile.

### G29.7 · An instance method could not call a constrained definition, and a corpus case is what said so

`classes.md` §8.5 has asked for `accept/instance-recursive` since M0 and it could
not be written: an accept case is a third-party package by construction (§8.3),
so the recursive instance it exercises has to be one `core` declares, and `core`
declared none. `instance Ord a => Ord (Array a)` is the first. The case was
finally writable, and it failed on its second row.

Every array comparison answered `GT` — including two empty arrays, which the
instance's own first branch answers `EQ` for. The Core says why:

```
$i$Ord$Array$compare =
  \wit $w5 ->
    \a, b ->
      app Array.compareFrom 0int a b
```

`compareFrom : Ord a => Int -> Array a -> Array a -> Order` is constrained, and
that call has no `witapp`. At runtime it was handed `0` where its witness goes
and everything after shifted by one: `index` was the first array, `a` the second,
`b` nothing at all.

One line. `Type.Resolve.run` passed `Map.empty` as the top-level annotations when
it walked an instance's methods, so a use of one of the module's own annotated
definitions found no annotation, and a use with no annotation is a use that needs
no witness. §G22.4 said an instance method is an ordinary definition with a type
it did not write; this was the one place it was not being treated as one.

**Nothing else could have caught it.** No type is wrong — the elaborator's whole
job is to notice that a name needs a witness, and this is that job not being
done. `GENG_SPECIALIZE_STRICT` cannot see it either, because there is no witness
application left behind to complain about; the pass has nothing to do and says
so. What caught it is a program that ran and printed the wrong answer.

The reason it survived §G23 through §G28 is worth keeping: **every instance
`core` had before this one is one kernel call deep.** `Eq Int`, `Eq String`,
`Ord Int`, `Ord Char` — each body is `Gren.Kernel.Utils.something a b` and names
nothing else. `Ord (Array a)` is the first instance in the fork whose body calls
a definition of its own module, and it found this on the first run.

### G29.8 · What moved, measured

**The corpus.** 200 case-runs, 0 failures: 38 divergences where there were 46,
144 passes where there were 128. The eight divergences that went are the two
float cases across the four `geng-*` targets. Ten of the case-runs are new and
`stock-gren` skips both cases: `reject/inferred-constraint` is §G29.6's gap and
`accept/instance-recursive` is the obligation §8.5 has carried since M0.

**The REPL gate learned to record a divergence.** It had none — it compares
targets against the pre-fork baseline and had nothing to say when the fork means
to differ — and now four of its five sessions carry one. Two are §G29.6's gap.
The other two are permanent and correct: `compare` is a method, so it is not a
value in `Basics`, so a near-name list that used to offer it offers the next
name instead. That is D121 being visible from outside for the first time.

**The Core → C spike found the specializer's loose types.** `int-arith` and
`deep-self-recursion` stopped compiling, in two stages, and both stages were
findings:

1. `Basics.le` has a Gren body now, so an `Int` comparison reaches `Core.Low` as
   a witness record and a projection out of it, and `Low` has a node for neither.
   The fix is the pass §G27 built: the spike runs with
   `GENG_CORE_PASSES=specialize,case,tailcall`, which is R1's own claim about a
   backend with no closures to spare.
2. With the witness gone, the *copy* was still typed
   `forall a. a -> a -> Bool`, so `Low` gave it boxed parameters where the call
   site passed an `int32_t`. **That is §G26.1's open item, and it is now
   closed**: a copy's type is the generic one with the variables its key fixed
   substituted in, read off the witnesses — an instance's table binding carries
   the concrete type, and matching it against the generic witness parameter is
   where the answer was written down all along. `Core.Pass.Specialize` grew
   `fixed`, `witType`, `matchT` and a `retype` traversal, and `discharged` takes
   a substitution.

   A JS backend never noticed because it does not read a binder's type. This is
   what the spike is for.

302 Haskell tests. `Type.ClassSpec` lost the facts that were about `Ord` —
every entailment case was `Num`-entails-`Ord` and every interesting union was
the old `CompAppend` pair — and gained the two names that mean nothing now;
`Core.PassSpecializeSpec` gained three about a copy's types, which its own
fixture could not have caught, because every witness in it was already concrete.

`Generate.LowC` also emits `Basics.Order`'s three tags beside `Bool`'s, for the
same reason it emits those: `Utils.compare` is the body of `instance Ord Int`
and the hand-written C kernel may not guess which integer `LT` is.

`Deps.Diff` lost two categories with the enum. `compatibleVars` decided whether
renaming a published signature's type variable is a breaking change, and it had
a rule that a `number` may widen into a `comparable`. Both are ordinary variable
names now, so they categorize as `Var` and the widening has nothing to widen
into — a constraint is written in the context today, and a context is part of
the signature this compares.

**The goldens.** `harness/core-golden`'s `deps.sha256` moved for **24** of its
modules — `Basics`, `Dict`, `Set`, `Array` and everything downstream of them,
`gren-lang/url`'s two parsers included — and gained five rows, which are the
modules the fork's `node` has and the published one does not (D131). Five
`Case.core` files and every `link/` file moved with them.  `harness/wire.py`
rewrote its two reports because the Core it reads moved; every check in it, in
`harness/fmt.py` and in `harness/cache.py` is unmoved.

**What it costs at runtime is not measured yet.** Every `<` is a `compare` and an
`Order` allocation, `Array.sort` is `sortWith compare` rather than the kernel's
structural sort, and an `Array` comparison is a Gren loop rather than
`_Utils_cmp`. The specializer removes the witness and folds the projection, so
what is left is the extra call and the `Order`. One of the changes is asymptotic
rather than constant and should be said out loud: `Array.sortBy` computed each
key once in the kernel and computes two per comparison now. The benches are the
place to put numbers on all of it and they have not been run against this.
Registered.

### G29.9 · What is left of verb 7

*Written before §G32; the first item is done and the second is half done.*

- **`number` → `Num a =>`**, the closed half: declare `Num` in `Basics`, point
  the unifier's remaining vocabulary at the declared name, delete
  `Class.fromName`, and with it the last of §G21.3's unenforced promise.
  **Done** (§G32, D135) — and it took `appendable` with it, because leaving one
  magic name behind would have kept `Class.fromName` alive for it.
- **`++` and `Appendable`** (D2, D8, D13, D112). The *class* is declared now;
  what is left is dropping `++` itself in favour of `String.append` and
  `Array.append`, which is a corpus-wide edit rather than a compiler one.
  *Reversed by **D138** (§G34): `++` is kept and `Appendable` is promoted to an
  open class with a method. The corpus-wide edit measured at 852 sites over nine
  trees, `String.append` turned out to be the reversed function, and the only
  claim in D13 that survived was one it never made — the kernel body is a
  runtime `typeof` test. It is a compiler change after all, and no call sites.*
- **`(==)` → `eq`**, which needs implicit structural derivation (§G25.4) first.
- **§0's ambiguity error**, which becomes reachable when a non-defaultable
  constraint can exist, and writable when §G29.6 is closed.
- **`Array` has no `Eq` instance.** `Ord (Array a)` exists and its `Eq` twin does
  not, because nothing needs it yet; `@derive(Eq)` on a type containing an array
  will.

## G30 · The front-end had stopped building, and no gate said so

Verb 7's second half started by trying to change the syntax, and could not
prove it: the formatter that `harness/fmt.py` drives is a Gren program that
had not been rebuildable since the day before, and nothing had noticed.

### G30.1 · D134 · The front-end is built by the fork, because `core` is

`devbox run build` in the fork does two things: `build_dev_bin.sh` compiles the
Haskell backend, and `npm run build` compiles the Gren front-end — `Main.gren`,
the CLI, the package manager and `geng fmt` — with **stock** Gren 0.6.3 pulled
from npm. §F10 made that front-end read the vendored `core`, `compiler-common`
and `gren-format-lib` working trees rather than the registry, precisely so a fix
in one of them reaches the binary.

Those two facts became incompatible on 2026-09-08. D124 had `core` declare
`class Eq`, and stock Gren cannot parse a `class` declaration. Every
`devbox run build` since has failed:

```
-- PROBLEM BUILDING DEPENDENCIES ---------------
    gren-lang/core 1.0.0
```

which is D132's uninformative dependency error, saying nothing about what is
wrong. The `app` on disk was from 2026-09-07 18:29, and `harness/fmt.py` had
been driving it for two days of compiler work.

**D134: the front-end bundle is built by the fork's own backend.** `core` on the
`geng` branch is written in a language only the fork parses, and the front-end
is compiled against `core`, so there is no stock toolchain that can produce it.
`build_front_end.sh` runs `GREN_BIN=$PWD/gren node app make Main`, and
`devbox run build` runs the backend build first because the front-end now needs
it. `gren.json`'s `gren-version` becomes `0.6.6`, which is what the backend
answers.

The cost is a **bootstrap**: `app` builds the next `app`. It is not circular in
practice — a checkout with no `app` makes the first one with stock Gren against
`core` at the last commit before class syntax landed there — but it is a real
step change, and it is the moment the fork stopped being a compiler that stock
Gren can build.

Two things follow that are worth stating separately:

- **Stock 0.6.3's front-end does not honour `GREN_BIN`.** Pointing it at the
  fork's backend and letting it drive was the cheaper fix and it is not
  available: it reports its own bundled version, so the compatibility check in
  `gren.json` refuses. Only the fork's own front-end reads the variable, which
  is what makes self-hosting the only shape.
- **`gren-lang/node` had to become a `local:` path here too.** D131 said that
  about a `geng-*` corpus target; the front-end is an application against `core`
  like any other and needs the same treatment. The published 6.1.3 does not
  compile.

### G30.2 · §G29.6 is not a gap, it is a blocker — three sites in the formatter

With the build wired up, it failed for a second reason, and this one is the
finding: **`gilramir/gren-format-lib` does not compile against the rewritten
`core`.** Three sites, in two modules, all the same shape:

```gren
firstBreak =
    Array.foldl
        (\c acc ->
            if acc.found >= 0 || c.inline then
                { acc | i = acc.i + 1 }
            else
                { i = acc.i + 1, found = acc.i }
        )
        { i = 0, found = -1 }
        lead
```

```
-- UNCONSTRAINED TYPE VARIABLE ------------------
`>=` needs an `instance Ord`, and here it is used at the type variable
`number1`:
```

A fold whose accumulator is a record of counters seeded with integer literals,
compared with `>=`. The literals make the field a `number`; `>=` is `Ord a =>`
now; the definition has no annotation, so there is nowhere for the inferred
context to live. §G29.6 recorded exactly this and called it a gap with two
shapes. It is a blocker: **the fork's own tooling is one of the packages that
stops compiling**, and the reason nothing said so is that the build it broke
was already broken for D134's unrelated reason. A red gate that is red for
another reason carries no information.

Fixed the way §G29.6's four sites in `core` and `node` were, by annotating the
local — `firstBreak : Int` and `anyLaterSiblingStartsAtOrBefore : Int -> Bool`,
each with a comment naming §G29.6 so the annotation is removable when it closes.
Registered, not solved: this is the second package in two days to need edits,
and the first that is a *tool* rather than a library.

*Removed the same day (§G33.5). Both of them, and the four in `core` and
`node`, and the two locals here are the two shapes §G29.6 named — `firstBreak`
is a value that takes §0's default and `anyLaterSiblingStartsAtOrBefore` is a
function whose context is inferred.*

## G31 · D133 · A class may have no body

`classes.md` §1.2 writes the closed classes with no methods:

```gren
class Num a          -- Int, Int64, UInt32, UInt64, Float, Float32
```

and it has to be able to, because the constraint has to be **nameable**. A
closed class's membership is a table in `Type.Class` and its operations are
kernel calls that one implementation serves for every member — `Basics.add` is
`Gren.Kernel.Basics.add` whether the arguments are `Int` or `Float`. There is
nothing for an instance to implement and so nothing for a method to declare.
Yet `Num a =>` cannot be written until something declares `Num`.

**D133: the body of a class declaration is optional, and a class with no
methods is an ordinary declaration.** Both parsers, the formatter and
`Compiler.Ast.Compare` learned it; `Can.ClassDecl` already held a
`Map.Map Name Annotation` that can be empty.

What makes a class closed is *not* the empty body — a user writing
`class Marker a` gets an ordinary open class with no methods, which is inert and
harmless (§8.3 gates it to first-party anyway). What makes a class closed is the
compiler-known table, which is §1.2's own claim that membership is fixed by the
compiler.

Three things it cost, one per layer:

- **The parsers.** `where` is read once without committing — `lookAhead` in the
  Haskell parser, `backtrackable` in the Gren one — which is the same shape both
  already use for a contextual keyword and for an annotation's context. Its
  known cost is the one §G14 already pays: a misindented `where` now reads as
  "no body" rather than as an indentation error.
- **The formatter's logical tree.** `where` is a zero-width leaf anchored to the
  end of the class variable, so that a comment can sit beside it; with no body
  there is nothing for the keyword to introduce and both it and the block are
  left out.
- **The renderer, which is where it went wrong first.**
  `renderHeaderIndentedBody` splits header from body by popping the **last**
  child, so a declaration with no body had its class *variable* popped and
  rendered as the body: `class Num a` came back as `class Num`. The formatter's
  own re-parse caught it — "I formatted this file and then could not read back
  what I had written" — which is the check earning its keep on a syntax change
  rather than on a comment. The test is structural: the body is the only child
  that is not a text leaf, so a last child that is one means there is no body.

## G32 · Verb 7, part two: `number` and `appendable` stop being magic

`core` declares `class Num a` and `class Appendable a`, the unifier's remaining
vocabulary is keyed by those declared names, and **no type-variable name means
anything to the compiler any more.** `Class.fromName` is gone,
`Data.Name.isNumberType` and `isAppendableType` are gone, and with them the last
of §G21.3's unenforced promise.

### G32.1 · Measured first: the flag day was 14 lines, not 108

§G29.9 said "108 occurrences over twenty modules". That number came from
grepping for the word, and the word is mostly not a type variable:
`Bytes.Encode` has a record **field** called `number`, `String.Regex` has
another, `Math.logBase` has a **parameter** called `number`, and `Basics`'
prose says "number" in every third sentence. Filtered to code, outside comments
and strings, the whole of it is:

| where | what |
|---|---|
| `Basics.add`, `sub`, `mul`, `pow` | `number -> number -> number` — 11 occurrences |
| `Basics.negate` | `number -> number` |
| `Basics.append` | `appendable -> appendable -> appendable` — 3 occurrences |
| `Math.abs` | `Ord number => number -> number`, §G29's leftover |
| `Bytes.Encode.WithEndian` | a type **alias parameter** named `number`, used only at `Int` and `Float` |

Fourteen signatures' worth, in four modules. `comparable` was the big one and it
was done in §G29 — 126 occurrences over four modules — because `Dict` and `Set`
mention their key type in every signature, and nothing mentions its *numeric*
type nearly as often. §3 of `classes.md` said as much and the estimate did not
believe it.

*Method worth reusing, again:* a grep for an identifier counts comments, field
names and prose. Ten lines of Python that skips block comments and strings is
the difference between "twenty modules" and "four".

### G32.2 · D133 was the prerequisite, and D135 is the rule

**D135: a closed class is declared in `core` like any other class, and what
makes it closed is the compiler-known table in `Type.Class`.**

Three things follow, and they are the whole change:

1. **`Type.Class.fromDeclared` reads a qualified name.** `(Basics, "Num")` is
   `Class.Num`; anything else is `Nothing`, which means an /open/ class the
   elaborator owns. A package declaring its own `Num` gets an ordinary open
   class, because the table is keyed by module as well as by name.
2. **`Can.witnessOrder` is `Can.contextOrder` without the closed classes.**
   Everything that binds, builds or applies a witness asks it —
   `Type.Resolve`'s four sites and `Core.Lower.Expression`'s one — and they have
   to agree exactly, because the lowering's binders and the elaborator's answers
   are the same list seen twice. So `Basics.add : Num a => a -> a -> a` compiles
   to a function of two arguments with nothing beside them, which is D132's
   silent-arity-break avoided by construction rather than by care.

   ***Deleted by D144, 2026-09-10.*** `Basics.add` is a class method now, so
   there is no such binding and nothing left for the filter to exclude:
   `contextOrder` is the only list. D132 still holds — a binding kernel code
   calls must be unconstrained — and is now enforced by there being no exception
   to the rule rather than by one.
3. **`Type.Type.toAnnotation` publishes what the solver knew.** It returned
   every variable unconstrained until now, because `Class.Class` had no module
   to name; `Class.toDeclared` has one, so an interface carries `Num a =>` and
   an importer's `srcTypeToVariable` demands it again. That is §G21.3 closed for
   the closed half: a constraint is checked at the definition, at every use, and
   across a module boundary.

`Core.ClassDecl` has had an `Openness` field since M1a with no producer for
`Closed`; `lowerClass` fills it from the same table. `classes.md` §1.2's claim
that membership is compiler-known is now a thing the IR says.

### G32.3 · An inferred closed constraint is publishable, and that is half of §G29.6

A consequence worth naming: because a closed class needs no witness, an
*inferred* one costs a caller nothing, so `toAnnotation` may hand it back and
`Compile.withContexts` leaves it alone on an unannotated definition. An
exported `zero = 0` publishes `Num a => a`.

***Spent by D144, 2026-09-10*** (`docs/m1b-int.md` §I11.2). A closed constraint
costs a witness now, so `zero = 0` is a value that would have to become a
function — which §G33.2 refuses — and §0 closes its variable to `Int` instead.
Both halves of §G29.6 now answer the same way at a value, and the REPL prints
`42 : Int` where it printed `42 : number`. The other half of this section, that
`Compile.withContexts` and the elaborator can disagree about an unannotated
definition's context, is the part that broke: see §I11.2, and §G43.3 for the
same shape.

§G29.6's two shapes divide exactly here. The *closed* half now works — an
unannotated definition can carry an inferred `Num`. The *open* half does not,
and it is the one that blocks: `countDown n = if n <= 0 …` still needs an
inferred `Ord`, still has nowhere to put it, and still refuses. §G30.2 is what
that costs.

### G32.4 · What `Deps.Diff` has left, which is nothing

`compatibleVars` decided whether renaming a published signature's type variable
is a breaking change. It had four categories in M1a, lost two in §G29, and loses
the last two here — so it is `const True`. Every type variable in a published
signature is an ordinary name that may be renamed to any other, and what
constrains it is written in the **context**, which is part of the signature this
compares. The question is asked where it can be answered exactly instead of
being guessed from a spelling.

### G32.5 · The escape hatch that should have existed three detours ago

`Gren.Details.compile` discards a dependency's compile error — `Left _ -> return
Nothing` — and what the user sees is `PROBLEM BUILDING DEPENDENCIES`, naming the
package and guessing that "it has package constraints that are too wide". That
guess is wrong every time the package is a vendored working tree, which in this
repository is every time. It cost three separate debugging detours in one day
(§G30 twice, and once more here), and D132 was found *in spite of* it.

`GENG_DEP_ERRORS=1` now prints the dependency's real report to stderr — the
typecheck path and the parse path both, since `crawlFile` is as silent as
`compile` is. Behind a variable rather than always on, because a *published*
package failing to compile really is a packaging problem for someone who is only
trying to build their program, and pages of someone else's type errors would
bury that.

It found the parse bug in D133's own parser on its first use: `class Num a`
consumed no trailing whitespace, because the declaration convention is that a
declaration chomps its own trailing space and hands back the comments in it, and
the `oneOfWithFallback` fallback is a *value* and cannot chomp anything. The fix
is `Space.chomp` in the no-body branch, and the shape is a `lookAhead` that
answers a `Bool` rather than a fallback that supplies a result.

### G32.6 · Two messages moved, one for the better and one not

**`number` is a name a program may bind now, and the error layer invents it.**
An unnamed numeric variable is still displayed as `number` — it is the
friendliest name for it and `Reporting.Error.Type`'s hints are keyed on the
class, not the spelling — but a *user* may now write `isZero : number -> Bool`,
and `Type.Unify` rendered the two sides of a mismatch against two independent
name states. The result was a report that said

```
This argument is a number of type:      number
But `eq` needs the 2nd argument to be:  number
```

`Type.Type.toErrorTypePair` shares one state across the pair, which is the same
fix `toNodeTypes` already makes for the same reason. Reachable before D135 too,
with an ordinary `a` on one side and an invented `a` on the other; what changed
is how easy it is to reach.

**A constraint's class is not in the message where the variable is annotated.**
`double : Num a => a -> a` applied to a `String` reports

```
But `double` needs the 1st argument to be:

    a
```

which is true and less than `number` used to say. The hint below it is still
right — "Try using String.toInt" — because `ET.Super` still classifies the
variable; what is missing is the context, and rendering a context in an error
type is D12's, not a line here. **Registered.** The wording that *is* under
this change moved to the class: `toASuperThing` says "a `Num` value — an `Int`
or a `Float`", and `badRigidSuper` says "The `Num` constraint in your type
annotation", because "the `number` in your type annotation" now points at
nothing.

### G32.7 · What moved, measured

**The corpus.** Two cases changed and two are new.

- `reject/method-at-a-magic-variable` is **`reject/method-at-a-numeric-variable`**.
  Its subject survives — §0's defaulting must not close a variable a signature
  binds — but its source was written in the old language, and the case's own
  comment predicted this: "what `Eq number =>` will look like once `number`
  stops being a magic name is verb 7's question". It looks like `Eq a =>`.
- `reject/constraint-unknown-class` re-recorded: the near-name list for an
  unknown class now offers `Basics.Num` and `Appendable`, which is D135 visible
  from outside.
- **`accept/closed-class-constraint`** is new — `Num` and `Appendable` written by
  a user in one module and used in another at every type in each, including
  `join` at both `String` and `Array`. Two modules, because the constraint has to
  travel on a published signature.
- **`reject/num-constraint-violated`** is new, and it is the one §G21.3 has been
  owed since verb 3: a `String` at a `Num a =>` is refused.

**An instance for a closed class is refused**, and there is no corpus case for
it, because §8.3 makes every corpus case third-party and `checkFirstParty` fires
first. Measured by writing `instance Num Bool` into `core`:

```
-- INSTANCE FOR A CLOSED CLASS ------------- gren-lang/core/Basics
`Num` is a closed class, so nothing may declare an instance of it
```

`@derive(Num)` needed no work: `Canonicalize.Derive` already accepts only
`Basics.Eq`.

**The Haskell tests.** `Type.ClassSpec`'s "magic names" group is now "the
declared names" and asks what replaced them, including the two facts a
qualified-name table has that a spelling did not: `Basics.Eq` is *not* in it, and
a `Num` declared in another module is a different class.

## G33 · An unannotated definition carries the context it needs

2026-09-08. `countDown n = if n <= 0 then [] else Array.pushLast n (countDown (n
- 1))` compiles, at `Int` and at `Float` and across a module boundary, and no
line of it says `(Num a, Ord a) =>`.

```
countDown : forall number. (Basics.Ord number) => (number -> Array.Array number)
countDown =
  \wit $w0 ->
    \n -> …
```

§G29.6 registered this as a gap and §G30.2 said it was a blocker: the fork's own
formatter is one of the packages that stopped compiling without it, and every
third-party package would want the same. It is closed, and the two shapes §G29.6
described get the two different answers it predicted they would want. What it
did **not** predict is that the answer would fit inside the elaborator: §G29.6
said closing it "means the elaborator's answers reaching the solver", which is
D113's phase-after-unification design. It does not. An open class left the
unifier with D130 and never went back; what was missing was that the elaborator
was answering one question per use site when the question is one per *module*.

### G33.1 · D136 · A function's context is inferred, and the elaborator is a fixpoint

**D136: an unannotated definition that takes arguments carries the context the
elaborator infers for it. `Type.Resolve.run` passes over the module until
nothing new is inferred, and a pass that learned nothing is a pass whose errors
are real.**

The elaborator already computes, at every use of a constrained name, which
instance discharges it — and reports `UNCONSTRAINED TYPE VARIABLE` when the
answer is a type variable the definition does not say has one. **That report is
the input.** When the definition it is in wrote no signature, "this constraint
is at a variable nobody constrained" is not a fact about the program; it is the
definition's own context, arriving from the one place that can see it.

So `refuse` attributes rather than reports, and `run` asks again:

- Contexts only grow, and a definition's type has finitely many variables, so it
  terminates. There is no iteration cap and there is nothing to tune.
- A caller sees a definition's context one pass after the definition does, so
  **recursion and mutual recursion need no special case**. `countDown`'s own
  recursive call is a use of the definition being inferred; it resolves on the
  second pass, and that is all the second pass is for.
- Reporting is not a separate mode, because a pass that attributed nothing
  attributed nothing *to anything* — every error it collected is an error.

Three smaller decisions inside it, each of which was wrong at least once first:

**The quantifier is an enclosing definition, chosen outermost-first.** A
variable that is in an inner definition's type and in an outer one's is the
outer one's — the inner is monomorphic in it — so attributing it there gives the
inner definition no witness parameter it does not need, and the inner body finds
the outer's parameter in scope already. Innermost-first also compiles; it just
abstracts `g` over a witness that `f` is standing right there holding.

**An annotated definition is not a quantifier.** A signature says what a
definition's callers supply, so a constraint at one of its own variables that it
does not name is the error it has always been — `f : a -> Bool; f x = x <= x` is
still refused, and unchanged.

**But an enclosing signature does not veto one either**, and this cost a
detour. The first version of `quantifier` refused to attribute anything at a
variable an enclosing annotation had named, so that `f : a -> Bool` with a
`let g y = x <= y` inside it would report at the operator rather than at the
call. It broke `core`: `Random.weighted : { weight : Float, value : a } -> …`
has an unannotated `normalize` in it whose own inferred variable is *also*
called `a`, because a use of `abs : (Num a, Ord a) => a -> a` makes a flexible
variable carrying that signature's name (§G33.3). The veto was consulting a
spelling, and `a` is the commonest spelling there is. What it bought was where
an error is reported, not whether: a constraint attributed to an inner
definition still has to be discharged by whatever calls it, and nothing outside
can. Measured, on `f : a -> Bool` with `let g y = x <= y in g x`:

```
`g` needs an `instance Ord`, and here it is used at the type variable `a`:

10|     g x
```

which names the right signature to fix. **Registered:** if that inner `g` is
never used, the module compiles — a signature promising more than it delivers,
in dead code, with a witness parameter nothing ever supplies. Sound, and looser
than GHC, which rejects it.

*Added 2026-11-21 (review-2026-11-21 T2):* two type variables of one
definition with one name were one to `Type.Resolve`: an unannotated
function's variable, named by `toAnnotation` or carrying the hint `==`'s
scheme lent it, and a `let` signature's rigid `a` inside it. `inner "s"`'s
`Eq String` answered `x == z` on arrays. `toAnnotationAvoiding` keeps an
annotation's invented names, and a flexible variable's hint, clear of the
rigid names the module's `let` signatures use (a top-level annotation's own
are left as written), so `outer` is `a1 -> a1 -> Bool`.
`corpus/accept/let-signature-beside-inferred`. Keying `Bound` by a name
unique per variable, the sturdier fix, is not done.

### G33.2 · D137 · A value's context is not inferred — §0's rule closes it

**D137: an unannotated definition that takes no arguments does not carry an
inferred open constraint. `classes.md` §0's rule closes its variable instead,
and if no candidate admits it the program is refused.**

`Set.fromArray [3, 1, 2]` is the sharp case §G29.6 named, and the reason it is
sharp is not that a context cannot be inferred for it. One can:
`(Num a, Ord a) => Set a` is its principal type, and inferring it compiles.
The reason is what that *is*:

| | with the context | with §0's rule |
|---|---|---|
| what it is | a function of a witness | a `Set Int` |
| when it runs | afresh at every use | once |
| at the REPL | `<function> : Set.Set number` | `Set.fromArray [1,2,3] : Set.Set Int` |

**A witness parameter turns a value into a function, and nothing the author
wrote asked for that.** That is the whole of the rule, and it is also why the
closed half is exempt rather than special-cased: `zero = 0` keeps `Num a => a`
because a closed constraint passes no witness (§G32.3), so nothing about its
shape would change. The line is drawn on what the context *costs*, not on what
kind of class it names.

*The closed half's exemption is reversed, 2026-09-12 — **D157**, `classes.md`
§0.3.* The line this section drew is the right line and it was drawn on the
wrong cost. A closed constraint passes no witness and it picks a
**representation**: D149 reads a literal's width off its solved type, a
generalized variable has none, and `Core.Lower.Literal` takes the `Int` case at
every member of `Num` — so `let one = 1` used at a `UInt64` crashes and a bare
`0` in an unannotated record answers a comparison wrong (`m1b-ryu.md` §Y13,
§Y15.3). The rule is now the same on both halves of the vocabulary, which makes
it shorter than it is here: an unannotated definition that takes no arguments
generalizes no constrained variable at all.

It is Haskell's monomorphism restriction, arrived at from the other end and
milder for it — there is no need to say "a simple pattern binding", because the
thing being avoided is nameable directly.

Three things it is not:

- **Not a restriction on what an author may write.** `empty : Ord a => Set.Set
  a` compiles; a written context on a value is the author asking for exactly
  the function-of-a-witness the rule declines to invent. Measured.
- **Not a loss where a later use pins the variable.** `firstOver` in
  `accept/inferred-constraint` — the fold-with-a-counter shape that stopped the
  formatter (§G30.2) — is an `Int` because §0 says so, and the
  `Array.dropFirst firstOver …` below it agrees. Inferring a context there also
  works; defaulting gets the same answer for less.
- **Not blind to which variable is which.** `Dict.set "a" 1 Dict.empty` at the
  REPL still prints `Dict.Dict String number`: that `number` is the *value*
  type, which nothing constrains, so it generalizes. Only a variable an open
  class is waiting on is closed.

**A value with no default is refused, and the message is the old one.** `empty =
Set.fromArray []` has `Ord a` and no closed class, so no candidate admits it and
§0 calls that an ambiguity error. Nothing produces an ambiguity error yet — that
is still §0's open item — so what it says is `UNCONSTRAINED TYPE VARIABLE`, which
is true, and whose suggested fix works.

**Where it happens is `Compile`, and it took two goes.** The elaborator cannot
default anything: the types are the solver's and it only reads them. So
`Resolve.run` answers one of three things — `Answered`, `Refused`, or
`Defaulted`, which names the variables §0 has to close — and `Compile` applies
the substitution and asks again. Each round replaces at least one variable with
a type that has none, so there are at most as many rounds as the module has
constrained variables. `Type.Solve.Solved` grew a `_defaults` field for it,
because `Type.Class` is the table the rule is read off and the solver is where
that table is already consulted.

### G33.3 · A type variable's name is not an identity, and a substitution has to know it

The first version of the defaulting substitution applied `number := Int` to the
whole module's node types. It monomorphized `countDown`, which had nothing to do
with the value being defaulted.

**Two variables in one module can share a name, and neither of the two reasons
is a defect.** `Type.Type.keepName` says the first one out loud: node types are
every node in the module at once, two definitions each writing `a` in their own
signature is ordinary, and renaming there would make a body's type disagree with
the signature it is checked against — which is exactly what a witness parameter
is looked up by (§G26). The second is that instantiating a signature copies its
variable *names* along with its structure, so every use of `abs : (Num a, Ord
a) => a -> a` puts another variable called `a` into the module.

So a substitution is scoped to the definition that asked for it. That is not a
compromise: the variable an unannotated definition quantifies occurs in that
definition's own nodes and nowhere else — every use of it elsewhere is a copy —
so those nodes are the whole of where the substitution belongs.
`Canonicalize.NodeId.defNodes` already computes them and now exports.

**A second finding, fixed on the way past.** `varNames` marks each variable it
visits with `getVarNamesMark`, which is the constant `Mark 0`, so a variable one
walk has visited is invisible to every later one. That is right for
`toAnnotation`, which is asked about each definition's type once. It is wrong
for `toNodeTypes`, which runs *after* all of them and was therefore collecting
almost nothing — and what it collects is the set of names a freshly invented one
has to avoid. So the module-wide naming pass could invent a name another
variable in the module already had. `toNodeTypes` takes a mark of its own now.
Measured: **no corpus module's Core moved**, which is the honest report — the
bug was latent, this pass did not depend on fixing it, and it is fixed because
the naming does what its own comment says it does.

### G33.4 · What the strict specializer cannot be asked about a REPL

`geng-hs-spec` sets `GENG_SPECIALIZE_STRICT=1`, and D127 puts its question to a
*linked program*: after specialization, does anything reachable still carry a
witness node? For a program the roots are `main`, which is never constrained, so
a witness left behind is the pass giving up.

A REPL session's roots are its declarations, and one of those may now be
constrained on purpose. `countDown` at the REPL keeps its witness parameter
because the call site that would fix it is an entry the user has not typed yet:

```
GENG_SPECIALIZE_STRICT: 2 reachable binding(s) still carry a witness…
  gren-lang/core:Basics.le
  author/project:Gren_Repl.countDown
```

Nothing is wrong. `harness/run.py` grew `Target.repl_env`, and `geng-hs-spec`
drops the flag there — the pass still runs, so the target is still the
specialized one; what it drops is an assertion about a shape a REPL cannot have.
It could not fire before this change, because before it no unannotated
declaration could be constrained.

### G33.5 · What moved, measured

**About 300 lines that are not comments, over seven modules** —
`Type/Resolve.hs` 182 of them, `Compile.hs` 49, `Core/Lower/Expression.hs` 24,
`Type/Type.hs` 28, `Type/Solve.hs` 9, `Core/Lower/Module.hs` 7,
`Canonicalize/NodeId.hs` 1.

**The corpus.** 210 case-runs, 0 failures. `reject/inferred-constraint` is
**`accept/inferred-constraint`**, two modules, nine rows: the function shape at
two types and across a module boundary, the recursive call, an inferred context
reaching a definition nested inside one, both value shapes, and `zero` staying
polymorphic beside them. Nothing else in the corpus moved, with or without
`--optimize`.

**The workarounds came out, which is the evidence that matters.** Five
annotations and one inlining, in three vendored packages:

| | |
|---|---|
| `core` | `Random.weighted`'s `normalize`, un-inlined back to what upstream wrote |
| `node` | `HttpServer.dictFromPairs`'s `mapper`, `FileSystem.onEffects`'s `taskStopper` and `taskSpawner` |
| `gren-format-lib` | `CommentBox`'s `firstBreak` (a value — §0's rule), `Comments`' `anyLaterSiblingStartsAtOrBefore` (a function — an inferred context) |

Three modules' Core moved in `deps.sha256` and they are exactly those three
files. **Every corpus module's Core is byte-identical**, which is the claim that
an unconstrained definition's lowering is untouched.

**The REPL gate's two §G29.6 divergences are gone and two permanent ones
replace them**, both D137: `countDown 5` is `Array Int` where stock is `Array
number`, and `Set.fromArray [3, 1, 2]` is `Set.Set Int` where stock is `Set.Set
number`. Stock needs no rule for either, because `number` entailed `comparable`
inside its unifier. The `countDown` *declaration* on the line above does not
diverge: it is a function, so it stays polymorphic in both.

**The wire gate counted the new nodes**: `wit_lam` 54 → 60, `wit_app` 221 →
239, over 84 modules instead of 82.

**Registered, not fixed.** An inferred *closed* constraint is published but does
not reach Core: `countDown`'s interface entry says `(Num a, Ord a) =>` and its
`Core.TForall` names only `Ord`, because `Core.Lower` reads the elaborator's
answer and the elaborator only ever sees open classes. Unannotated definitions
have always been this way — `zero = 0` lowers as `zero : number` with no
quantifier at all — so nothing regressed; what is new is that half of a context
now reaches Core and half does not, which is worse to explain than either.

## G34 · D138 · `Appendable` is promoted, not dropped

2026-09-08, in review. **This section is a plan, not a report** — nothing below
is built yet. It is written before the work because the work is 852 call sites
across nine trees under D13 as written, and the measurement that priced it is
also the measurement that changed the decision.

D13 has two halves. The first — `comparable` becomes an ordinary `Ord` class —
landed in §G29. The second says the `appendable` overload is **dropped** and
`++` with it, and it is the last piece of D13 outstanding.

### G34.1 · What D13's second half argued, and what is left of it

> `appendable` exists only to overload `++` across `String` and `Array`: a lot
> of typechecker magic for very little, and explicit `String.append` /
> `Array.append` costs users almost nothing. Two of the four `SuperType` cases
> disappear outright, leaving `Num`. — `DESIGN.md` §3.3

Three claims. Two of them are no longer true, and one of them was never true.

**"A lot of typechecker magic" — spent, by our own hand.** `SuperType` is gone
(§G18, D112) and D135 made `Appendable` an ordinary declared class in `Basics`.
What is left is 31 occurrences over seven Haskell files: a constructor in
`Type.Class.Class`, a row in `admitsAtom`, a branch in `getFreshSuperName`, an
`ET.Appendable`. That is a table entry, not magic.

**"Two of four `SuperType` cases disappear" — already banked**, and banked
without dropping `++`.

**"Explicit costs users almost nothing" — measured, and it names the wrong
function.** See §G34.2 and §G34.3.

### G34.2 · The replacement D13 names would silently reverse 852 concatenations

`Gren` reversed `append` for pipelines, and `DESIGN.md` and `classes.md` §4 were
both written as if it had not:

```gren
String.append "butter" "fly"  == "flybutter"
String.prepend "butter" "fly" == "butterfly"
Array.append  [1,2,3] [4,5,6] == [4,5,6,1,2,3]
Array.prepend [1,2,3] [4,5,6] == [1,2,3,4,5,6]
```

`a ++ b` is **`prepend`**. Applying D13's own words literally would reverse every
concatenation in the tree, and *silently*, because both operands have the same
type and nothing a typechecker can see changes. Both documents are corrected
with this section. The kernel primitives are already the `++` order —
`String.prepend = Gren.Kernel.String.append` and
`Array.prepend = Gren.Kernel.Array.append` — so the confusion is entirely in the
Gren-level names.

**And the cost is 852 sites.** `++` appears 852 times in 532 chains across nine
trees:

| tree | `++` | chains |
|---|---|---|
| `corpus` | 50 | 34 |
| `bench` | 9 | 4 |
| `gren-lang/core` | 43 | 27 |
| `gren-lang/node` | 24 | 11 |
| `gren-lang/compiler` (the front end) | 109 | 71 |
| `gren-lang/compiler-common` | 56 | 21 |
| `gren-lang/compiler-node` | 60 | 33 |
| `gilramir/gren-format` | 46 | 25 |
| `gilramir/gren-format-lib` | 455 | 306 |

64% of the chains are two operands, which `prepend` fits. **36% are chains of
three to nine operands, which have no two-argument form at all** — they become
`String.join "" [ … ]` or a nested right-fold of `prepend`. `"{-" ++ text ++
"-}"` is the commonest shape in the set.

### G34.3 · The argument that settles it, which D13 did not make

`++` is the last **runtime type test** in the operator set:

```js
function _Utils_ap(xs, ys) {
  if (typeof xs === "string") { return xs + ys; }
  return xs.concat(ys);
}
```

`Appendable` is closed and has no methods, so `append : Appendable a => a -> a
-> a` passes no witness (D135, `Can.witnessOrder`) — there is nothing to
dispatch on but the value's shape. Under D2, D8 (`String` is UTF-8 on native)
and R2 (no uniform boxed representation), one body cannot serve both: a string
append and an array append are different machine operations on different
representations.

**That kills the implementation, not the operator.** A class with a real method
and two instances has a witness to dispatch on and needs no `typeof` — which is
the same fix `comparable` got in D13's other half, and the asymmetry between the
two halves was never argued on cost. It was argued on payoff: `Ord` unlocked
custom `Dict` keys and `appendable` unlocked nothing.

### G34.4 · D138

**D138: `class Appendable a where append : a -> a -> a` is an open class with
instances for `String` and `Array a`, `++` is its method, and D13's "the
`appendable` overload is dropped" is amended to "the `appendable` *magic* is
dropped".**

The magic is already gone (D135 and this). What survives is an ordinary class
method, spelled with an operator, exactly as `<` is `compare` and `==` will be
`eq`.

Three reasons, in the order they matter:

1. **It removes the `typeof`**, which is the thing that actually has to go.
2. **It costs zero of the 852 call sites.** `++` keeps working everywhere.
3. **It removes the asymmetry** between D13's two halves, which had no argument
   behind it once classes were cheap.

**What it does not do, and this was on the table when the decision was taken:**
nobody can write `instance Appendable MyRope` the day it lands. §8.3 still
refuses a third-party instance until D10 opens
(`corpus/reject/instance-third-party`), exactly as for `Ord`. The extensibility
is banked, not delivered; what is delivered today is the `typeof` and one fewer
special case in the typechecker.

### G34.5 · What it touches, priced before it is built

**The one piece of real compiler work: an infix declaration has to be able to
name a class method.** No infix does today — `<` points at `lt`, an ordinary
constrained function that *does work* (`when compare a b is LT -> …`). For `++`
the operator **is** the method, so a wrapper would be pure indirection. Two
places say no:

- `Gren.Interface.toOp` is `Binop name (types ! name) assoc prec`, and `types`
  is the module's `_values`. D121 keeps a method out of `_values`, so this is a
  crash rather than a lookup failure. (`Basics.append` is not exposed today and
  that works, because `toOp` reads the unrestricted map — so exposure is not the
  problem; membership is.)
- `Type.Resolve`'s `Can.Binop` case calls `constrainedAt`, which is the
  `Applied` path. A method needs the `Projected`/`Instantiated` path
  `Can.VarMethod` gets, and `Core.Lower.Expression`'s `Can.Binop` case — an
  `EGlobal` wrapped in `applied` — needs the matching three-way dispatch.

**This is work we owe anyway**: it is exactly what `(==) → eq` needs, and that
is the next item after this one. Doing it here means doing it once.

**Where the instances go is already settled by precedent.** The class stays in
`Basics`; each instance lives with its type, as `Ord`'s do — `instance Ord
String` is in `String.gren`, `instance Ord Char` in `Char.gren`, `instance Ord a
=> Ord (Array a)` in `Array.gren`. §G24.3's "`Basics` cannot name `String`"
does not bite here: it is about a method *signature* mentioning `String`
(`inspect : a -> String`), and `append : a -> a -> a` mentions nothing.
`instance Appendable (Array a)` needs no context, where `Ord (Array a)` needed
`Ord a`.

**Deletions, the same shape as §G29's** (which measured 137 lines deleted, 104
added): `Type.Class.Class` loses `Appendable` and becomes a single constructor;
`admitsAtom`'s `String` row, `isString`, `arrayObligations`' appendable half,
`classesToSuper`, `getFreshSuperName`'s `_appendables` counter, `ET.Appendable`
and the `appendable` hints in `Reporting.Error.Type` all go.

**The risk that is not there.** D132 — kernel JavaScript cannot call a
constrained binding, and the arity break is silent — does not apply.
`_Utils_append` has exactly one reference in the whole tree, its own definition.
Checked before the decision was taken, because `Dict.set` cost a day.

**Two costs, named:**

- **Golden churn.** Every module using `++` changes its Core: **17 of the 51
  pinned dependency modules** and **13 corpus goldens**. Large, explainable, and
  the same thing `Ord` did.
- **`appendable` leaves the error vocabulary.** A stuck one prints as an
  ordinary `a` with an `Appendable a` instance error instead of as `appendable`.
  Some reject recordings move.

### G34.6 · The plan

In this order, because each step leaves the gates green:

1. **`core` declares the class and its instances.** `class Appendable a where
   append : a -> a -> a` in `Basics`, `instance Appendable String` in
   `String.gren` and `instance Appendable (Array a)` in `Array.gren`, each body
   the kernel primitive that already has the right order. `++` still points at
   the old `Basics.append` at this step, so nothing else has to move yet.
2. **The compiler learns that an infix may name a class method** — `toOp`,
   `Type.Resolve`'s `Can.Binop` case, `Core.Lower.Expression`'s. This is the
   step `(==) → eq` reuses.
3. **`infix right 5 (++) = append` points at the method**, and the old
   `Basics.append` function and `Gren.Kernel.Utils.append` are deleted. The
   `typeof` is gone here, and this is where the Core churn lands.
4. **`Appendable` leaves `Type.Class`** and the closed-class table, taking the
   error vocabulary with it.
5. **Goldens and recordings** regenerate, with the reason in the same commit.
6. **A corpus accept case** for `++` at `String` and at `Array a`, including one
   inside a constrained definition so the witness travels; and **a `bench/`
   note** on whether the direct kernel call beats the `typeof` it replaces —
   written down as measured, either way.

`classes.md` §1.1, §1.2 and §4, `DESIGN.md` D13 and `syntax.md`'s operator table
all say the old thing and are corrected with this section.

### G34.7 · Steps 1 and 3 are one step, and step 2 comes first

Written after the plan was executed. **The order above does not survive
contact**, for a reason the plan could have found and did not.

Step 1 declares `class Appendable a where append : a -> a -> a` in `Basics` and
leaves `infix right 5 (++) = append` pointing at the old `Basics.append`
function "so nothing else has to move yet". Those two cannot coexist:

```
-- NAME CLASH ---------------------------------- src/Basics.gren

This file has multiple `append` declarations.
```

§G20 is the rule — `Canonicalize.Environment.Local.collectVars` runs one
`Dups.detect` over the module's values *and* its methods, because a use of the
name would otherwise have two answers — and it is a rule this work wants, not an
obstacle to it. So the compiler work is not optional-first, it is **required**
first, and what actually landed is:

1. **§G35**: the compiler learns that an infix may name a class method. No user
   of it yet, and the eight gates stay green because nothing about the value
   path changed.
2. **§G36**: `core` declares the method and its instances, `++` points at the
   method, and `Basics.append` and `Gren.Kernel.Utils.append` are deleted — all
   in one step, because the name clash makes it one.
3. Steps 4, 5 and 6 as written, in §G36.

## G35 · An infix may name a class method

2026-09-08. `infix right 5 (++) = append` where `append` is a method and not a
binding. No infix could do that before, and `(==) → eq` needs the same thing
next, which is why §G34.5 priced it here rather than twice.

### G35.1 · What an infix used to be, and what it is now

`Can.Binop` cached the operator's target as a `ModuleName.Canonical` and a
`Name` — "CACHE real name for optimization", in the comment Elm left. A method
has no such name to cache: it has no binding (§G19.2), and what a use of one
compiles to is whatever instance the type *at that use* picks. So the pair
becomes a sum:

```haskell
data OpTarget
  = OpValue ModuleName.Canonical Name
  | OpMethod Class Name Name
```

`OpMethod` carries exactly what `Can.VarMethod` carries — the class, the class's
parameter and the method's name — because a use of the operator *is* a use of
the method and every question the compiler asks about one it must ask about the
other. Making it a sum rather than an extra `Maybe` field was deliberate: it
turns "did you think about the method case here?" into a compile error at each
of the eight sites that read the node.

### G35.2 · Three seams, and only three

The pass structure did most of the work. Constraint generation needed **no**
change at all: `Type.Constrain.Expression` already treats a binop as a
`CForeign` against the operator's published annotation, which is precisely what
it does for a `Can.VarMethod`. What did need changing:

- **`Gren.Interface.toOp`** was `Binop name (types ! name) assoc prec`, and
  `types` is the module's values. D121 keeps a method out of that map, so this
  was a crash and not a lookup failure. It now looks in the values first and the
  class methods second — an order it cannot get wrong, because §G20 says a
  module may not have both. The interface's `Binop` grows a
  `Maybe (className, param)`, which is what lets an importing module rebuild an
  `OpMethod`. Nothing had to be versioned for it: `Directories.artifactKey`
  fingerprints the backend executable, so every rebuild of the fork already
  invalidates every artifact (`docs/m1a-cache.md`).
- **`Type.Resolve`'s `Can.Binop` case** called `constrainedAt`, the `Applied`
  path. It now calls `methodUse` for an `OpMethod`, with the same `actual` type
  it already built — the operator's type at this use, rebuilt from the operands'
  types, because the node's own type is the *result*.
- **`Core.Lower.Expression`'s `Can.Binop` case** emitted one `EGlobal` wrapped
  in `applied`. It now has the three-way dispatch `Can.VarMethod` has:
  `Instantiated` is a direct call to the instance's binding, `Projected` is the
  method taken out of the witness the definition was handed, and neither being
  recorded is the same impossible case §G23 already errors on.

### G35.3 · The operator as a value falls out

`(++)` passed to `Array.foldl` goes through `Src.Op`, which built a
`Can.VarOperator`. For an `OpMethod` it now builds a `Can.VarMethod` directly —
not a new path, the *existing* one — so an operator used as a value resolves
exactly as a written method name does, and `Type.Resolve`, `Core.Lower` and the
error layer needed nothing added for it. `accept/append-class` has the row.

### G35.4 · What an exported infix keeps alive

`Core.Lower.Module.exports` listed an exported infix's target as a root, so that
`Basics.append` survived linking because `Basics` exposes `(++)`. A method is
not a declaration and cannot be a root, so `binopTarget` returns a list and the
method case returns none. What an importer's `++` actually reaches is the
instance binding, which is a root because the instance is (§G26).

### G35.5 · What it cost

15 files, 152 lines added and 78 deleted, and the eight gates green with the
`core` side untouched — which is the whole point of landing it on its own: a
capability with no user cannot have broken the value path, and the corpus says
it did not (210 case-runs, 38 known divergences, exactly as before).

## G36 · `Appendable` is an ordinary class, and the last `typeof` is gone

2026-09-08. D138 is built. `class Appendable a where append : a -> a -> a` is in
`Basics`, `instance Appendable String` is in `String.gren`, `instance Appendable
(Array a)` is in `Array.gren`, `infix right 5 (++) = append` names the method,
and `Gren.Kernel.Utils.append` — the `if (typeof xs === "string")` — is deleted.

The last runtime type test in the operator set is gone, and no call site
changed: all 852 of them still say `++`.

### G36.1 · What `core` says now

```gren
-- Basics.gren
class Appendable a where
    append : a -> a -> a

-- String.gren
instance Appendable String where
    append a b =
        Gren.Kernel.String.append a b

-- Array.gren
instance Appendable (Array a) where
    append a b =
        Gren.Kernel.Array.append a b
```

Two things about those bodies are worth saying out loud, because both were
places to get it silently wrong:

- **The kernel primitives were already the `++` order.**
  `String.prepend = Gren.Kernel.String.append` and
  `Array.prepend = Gren.Kernel.Array.append`, and `a ++ b` is `prepend`. So the
  method's body is the primitive with its arguments as they stand.
  `String.append` and `Array.append`, the Gren-level functions, are the
  *reversed* ones and are untouched — §G34.2's whole point.
- **`instance Appendable (Array a)` has no context**, where `Ord (Array a)`
  needed `Ord a`. Appending two arrays does not look at an element, so there is
  nothing for the instance to be handed. §G24.3's "`Basics` cannot name
  `String`" does not bite either: that is about a method *signature* mentioning
  a type, and `append : a -> a -> a` mentions nothing.

The class's doc comment holds the examples, because a class body takes method
signatures and not doc comments — which is the same hole §G20.5 left when it
noted that `gren docs` has nowhere to put a class.

### G36.2 · What left the compiler

`Type.Class.Class` is **one constructor**. `Appendable` is gone from it, and
with it `admitsAtom`'s `String` row, `isString`, `arrayObligations`' appendable
half, `Class.fromDeclared`'s and `toDeclared`'s rows, `ET.Appendable`,
`classesToSuper`'s only interesting case, `NameState`'s `_appendables` counter
and `getFreshSuperName`'s branch, and four cases in `Reporting.Error.Type`.

`classesToSuper` and `getFreshSuperName` now ignore their argument entirely,
which is honest: with one closed class there is one answer. They stay as
functions rather than being inlined away because D2's `Integral`, `Fractional`
and `Bits` are the next three and each one puts a case back.

### G36.3 · What the error vocabulary lost, measured

§G34.5 predicted that "some reject recordings move". **None did.** All fourteen
`corpus/reject` cases pass with their recorded wording unchanged, including
`constraint-unknown-class`, whose message lists `Appendable` among the classes
in scope — it is still declared and still exposed, so the list is the same.

What actually left is a *hint*: a stuck appendable variable used to print as
`appendable` with "I only know how to append strings and arrays", and now prints
as an ordinary `a` with an instance-resolution error. Nothing in the corpus
produced one, which is why nothing moved and also why this is worth writing
down rather than assuming.

### G36.4 · The Core churn, measured against the estimate

| | §G34.5 said | measured |
|---|---|---|
| pinned dependency modules whose Core moved | 17 of 51 | **19 of 51** |
| corpus goldens whose Core moved | 13 | **13** |
| reject recordings that moved | "some" | **0** |

The nineteen are `Array`, `Basics`, `Json.Decode`, `Stream`, `Stream.Log`,
`String`, `String.Parser`, `String.Parser.Advanced` and `Time` in `core`; seven
modules of `gren-lang/node`; and three of `gren-lang/url`. The two the estimate
missed are the two the estimate was made by counting `++` in — a module that
uses `++` only through a module that does is not visible to that count.

Every link map lost one line and gained two, which is the change stated as
plainly as it can be:

```
-  kernel gren-lang/kernel:Utils.append  <- gren-lang/core:Basics.append
+  kernel gren-lang/kernel:Array.append  <- gren-lang/core:Array.$i$Appendable$Array$append
+  kernel gren-lang/kernel:String.append <- gren-lang/core:String.$i$Appendable$String$append
```

### G36.5 · The corpus

`accept/append-class` is new: `++` applied directly at each instance, inside a
definition constrained on `Appendable` so the witness crosses a module boundary,
inside a definition with one closed constraint and one open one, and as a
**value** passed to `Array.foldl`. Two of its rows exist only to pin §G34.2 —
that `a ++ b` agrees with `String.prepend` and that `String.append` is the
reversed function — because that is the mistake this whole section exists to
have avoided.

`accept/closed-class-constraint` was rewritten. It was written at `Num` **and**
`Appendable` as the two closed classes, and there is only one now; its
`Appendable` half moved into `append-class`, where the same shapes now
demonstrate the *other* side of D130's divide. That is a better pair of cases
than the one it replaced: one case where a constraint costs the call nothing and
one where it costs it a witness, with a definition in each that carries one of
each kind.

### G36.6 · What it costs at run time

`bench/append` has the numbers and the method. The short version:

- The direct kernel call **beats the `typeof`** by about 30% on the operation
  itself — 105 ms to 74 ms for ten million appends with nothing else in the
  loop.
- It **loses about 5%** to a thing the plan did not anticipate.
  `Generate.CoreJS.Expression` flattened a run of `Basics.append` into one
  JavaScript `+` chain whenever a literal appeared in it, and that special case
  was keyed on the name D138 deletes. `"{-" ++ text ++ "-}"` is now two calls
  where it was one `+`.
- In a whole program neither is visible: 322 → 328 ms, 331 → 340 ms, 215 → 215
  ms for two million appends of each shape, wall clock including startup.

**The folding was not restored.** Restoring it means writing an instance
binding's mangled name — `String.$i$Appendable$String$append` — into the
backend, which is a worse thing to own than 2%. It would be *sounder* than what
it replaced, because it would be chosen by the type rather than by asking the
value at run time; if `++` ever shows up in a profile, that is the fix and it is
five lines. It is recorded in `docs/open-items.md` rather than done.

### G36.7 · What is still not delivered

Nobody can write `instance Appendable MyRope`. §8.3 refuses a third-party
instance until D10 opens, exactly as for `Ord`, and
`corpus/reject/instance-third-party` still records that. The extensibility is
banked; what shipped today is the `typeof` and one fewer special case in the
typechecker, which is what §G34.4 said it would be.

## G37 · D139 · A transparent type derives without asking

2026-09-08. §2.1's second half. `class Eq` has had five instances and whatever
`@derive` was asked for since §G24; now every **transparent** type in every
module has one, generated where the type is declared and published from there,
and nobody wrote a word to ask for it.

This is what `(==) → eq` was waiting on (§G29.9), and it is the only thing it
was waiting on.

### G37.1 · D139

**D139: a transparent type's structural instances are generated at
canonicalization, by the same generator `@derive` uses, and the instance
environment is the published class set §2.4 asks for.**

Two halves, and the second is the one that made this small.

### G37.2 · §G25.4 priced an interface change that is already in the interface

§G25.4 said implicit derivation "needs the interface to carry a class set" —
`Gren.Interface` publishing one per type, and "a fixpoint over the import
graph", with §2.4 making that a designed, semver-relevant published property
rather than a cache. **That was one measurement short.**

An instance for `Eq Foo`, published in `Foo`'s module, *is* the statement that
`Foo` derives `Eq`. `Gren.Interface._instances` already carries it; D122 already
makes it the transitive closure of the module's imports; and
`Canonicalize.Module` already has the union of them in hand before it
canonicalizes an expression. The class set is not a property to add — it is
`_instances` read the other way round, and it is already semver-relevant for
exactly the reason §2.4 gives.

What is left of the fixpoint is **the module's own types**: `A` may hold a `B`
that holds an `A`, and neither instance exists while the other is being decided.
That is a local problem over one module's declarations, not a graph one, and it
is `Canonicalize.Implicit.settle` — thirteen lines.

It is the **greatest** fixpoint, which is §2.1's word "coinductively": start by
assuming every candidate derives and strike out the ones whose components say
otherwise. Starting from the empty set and adding would give a recursive type no
instance at all.

### G37.3 · An effect module had never had an instance, and the constraint was dropped

`Time` stopped compiling, with a generated `eq` reporting itself used at the
class's own parameter `a`.

`Type.Constrain.Module.constrain` builds the instance methods' constraint and
threads it in as the innermost one — §G22's decision, so that an instance body
may call anything the module defines. The `NoEffects` and `Ports` branches did
that. **The three `Manager` branches dropped it on the floor** and used
`constrainEffects`' own `CSaveTheEnvironment` instead, so an effect module's
instance methods were never constrained: their nodes had no solved type, and
`Type.Resolve` then matched the method's published signature against a type
variable and asked for an instance at the class parameter itself.

Latent since §G22, because no effect module had an instance to lose until every
transparent type got one. `Time.ZoneName` is the first. `constrainEffects` takes
the final constraint now, as the other two branches always did.

### G37.4 · A record derives in one position and not the other, and §2.1 does not say so

§2.1's table has one row for a record — it derives `C` when every field does —
and one for `Array a`, which derives when `a` does. Compose them and
`Array { start : Int }` derives. **It cannot**, and the reason is not an
implementation limit:

- a record that is a **component** — a constructor's argument, or a field of
  one — is compared **inline**, field by field, by the generated code. That has
  worked since §G25 and needs no instance, which is just as well: an instance is
  keyed by a type constructor (§G22.1) and a record has none.
- a record that is an **argument** of a type constructor — the `{ start : Int }`
  of `Array { start : Int }` — is compared by `Array`'s instance, which is
  handed a **witness** for its element. A witness is a value that an instance
  supplies, and there is no instance to supply one.

So `Canonicalize.Implicit.componentDerives` carries a `Position`, and a type
whose components put a record in argument position simply does not derive.
`Time.Zone` is `core`'s example: it holds an `Array Era` and `Era` is an alias
for a record, so `Zone` has no `Eq` — which costs nothing today, because `Zone`
is abstract anyway.

Closing it means synthesizing a **structural witness** for a record type at the
use site, which is a third kind of `Type.Resolve.Witness` and a per-class
generator in `Core.Lower`. Registered in `docs/open-items.md`, not built, and
the measurement that says how much it matters is §G38's.

### G37.5 · What it does and does not cover

- ~~**`Eq` only.**~~ **`Eq` and `Ord`** as of §G42 (2026-09-09), which is when
  the generator grew a `compare` body and §2.3's headline — custom types and
  records as `Dict` keys — became true. `Inspect` is the third and has nowhere
  to live yet (§G24.3), which is a decision about where a class is declared
  rather than a body to write.
- **A written instance wins.** Implicit derivation runs after the written and
  `@derive`d instances and skips any key they already answer. A module writing
  `instance Eq MyTransparentType` is saying the structural answer is not the one
  it wants, which is §2.5's reason arriving at a type whose structure happens to
  be public.
- **Third-party modules derive.** §8.3 refuses a third-party *declaration* of a
  class or an instance; a structural instance is the language's rule rather than
  a declaration, and it has to work everywhere or `==` would stop working
  outside `core` when §G38 lands. `accept/derive-implicit`'s two modules are a
  third-party package by construction and both of them derive.
- **`@derive` on a transparent type is still an error.** §8.1's redundancy
  rejection is now literally true — it *is* redundant — and
  `reject/derive-transparent` still records it.

### G37.6 · What it cost, measured

| | |
|---|---|
| compiler | `Canonicalize/Implicit.hs`, 200 lines, plus the effect-module fix and the `Bool`/`Eq` lookups `Basics` needed to find in its own declarations |
| `core` | one instance: `instance Eq a => Eq (Array a)`, which §G29.9 had registered and which `Array Shape` needs before anything recursive derives |
| dependency modules whose Core moved | **24 of 51** |
| corpus goldens whose Core moved | 3 |
| **programs whose Core grew** | **none** |

The last row is the one worth stating. Every module now carries an instance for
every transparent type it declares, whether anything uses it or not — that is
what publishing a class set means — and not one link map moved, because
`Core.Program.link` reaches instances through the code that uses them and drops
the rest. The cost is per-module IR, paid at compile time; the program is the
same program.

`accept/derive-implicit` is the case: four shapes over two modules, including
the recursive one that needs its own instance while it is being decided, one
with a context, and one declared in the module doing the comparing.

## G38 · D140 · A record's witness is built, because it can never be declared

2026-09-09. `{ x = 1 } == { x = 1 }` compiles. It could not be made to by
declaring anything.

### G38.1 · The shape of the hole

`classes.md` §2.1 says a record derives `C` when every field does, and §G37
built that for a record in a **component** position: a constructor's argument,
or a field of one, compared inline field by field by the generated code. That
covers `type Point = Point { x : Int }`, and it does not cover:

- a bare record compared with `==`, which is what a user writes;
- a record as an **argument** of a type constructor — the `Era` of
  `Array Era` — because there the comparison is `Array`'s instance and an
  instance is handed a **witness** for its element (§G37.4).

Neither can be closed by declaring an instance. `Can.InstanceKey` is a class and
a **type constructor** (§G22.1), and a record has none. That is not an
implementation limit to lift: a record type is structural, so there is nowhere
for an instance to live and no way to say which record it is for.

`core` has one of these today and it is not hypothetical: `String.Parser`'s
`gatherEqualsBy` groups dead ends by a projection whose result is
`{ row : Int, col : Int, context : String }`.

### G38.2 · D140

**D140: a witness for a record type is built where it is needed, out of its
fields' witnesses, for a class with a structural definition.**

`Type.Resolve.Witness` gains a third shape. The other two name something — a
parameter the definition was handed, an instance's binding — and this one is a
value written out:

```haskell
FromRecord [(Name, Witness)] Can.Type Can.Type
```

`Core.Lower.Expression.recordWitness` turns it into
`{ eq = \$el $er -> … }`, the same nested `case` on `Bool` that
`Canonicalize.Derive` writes for the inline case, in alphabetical field order —
which is §2.2's rule, and it has to be the same order for the same reason.

"For a class with a structural definition" is `Type.Resolve.isStructural`, and
it is `Eq` today for the same reason implicit derivation is (§G37.5). A class
whose meaning is an author's has nothing to build.

### G38.3 · Two IRs saying the same thing, and why that is right

§G25.1 argued against generating a derived instance in Core: build it as `Can`
and the type checker checks it, so a generator bug is a `TYPE MISMATCH` rather
than bad JavaScript. This builds one in **Core**, and the argument does not
transfer.

A derived instance is generated at canonicalization because there is a
*declaration* to hang it on and the types are not known yet. A record witness is
needed at a *use site* and is chosen by the solved type of that use — which does
not exist until after the checker has run. There is no earlier place to put it.
What is lost is the checking, and what replaces it is that the generator has one
shape to handle rather than a user's declaration: a record type, whose fields
each already have a witness.

### G38.4 · A built witness specializes, and that took a fourth `Wit`

`Core.Pass.Specialize` reads a witness expression into a `Wit` that "names its
instances all the way down", and a built witness names nothing. Left alone, the
pass gave up at every site that passes one — which is allowed (§G27.3) and which
the `geng-hs-spec` target's strict mode is entitled to refuse, and did:
six reachable bindings still carrying a witness node in
`accept/eq-at-a-record`.

`Wit` gains `Built`, and two things make it work. A built witness is **closed**
when it mentions no witness parameter, which is `Core.Refs.freeLocals` — the
same question the pass already asks of an `EVar`, asked of a bigger expression.
And it is **keyed by its type**: a witness for `Eq { x : Int }` is the same
witness wherever it is built, so the type determines it and `Core.Type` is
already `Ord`. The expression rides along for writing back.

*Amended by §G53 (D351), 2026-09-18:* the type determines the witness only once
the copy's own type variables are fixed. The pass read a copy's sites before
retyping it, so `{ value : a }` in two generic definitions was one key whatever
each `a` was.

### G38.5 · What it does not do

`Ord` and `Inspect` are the other two structural classes and neither has a
generator, in either IR (§G37.5). An **extensible** record — `{ r | x : Int }` —
does not derive, for the reason `Canonicalize.Derive` already refuses one: the
row variable is a component whose type nothing knows.

`accept/eq-at-a-record` is the case: a record compared directly, through an
alias, inside a `Maybe` and an `Array`, nested in another record, empty, and
passed to a definition constrained on `Eq` in another module — which is the row
that says the built thing is an ordinary witness.

## G39 · D141 · `(==)` is `Eq`'s method

2026-09-09. Verb 7's last piece, and the one §G24.4 wrote the interim table for.

`infix non 4 (==) = eq`. `Gren.Kernel.Utils.notEqual` is deleted and `/=` is
`notEqual : Eq a => a -> a -> Bool`, which is `not (eq a b)`. Two spellings of
equality became one, and the one that is left is the one whose domain is stated
in the type.

### G39.1 · D141

**D141: `(==)` names `Eq`'s method and `(/=)` is its negation, so equality is
defined exactly where an instance says it is.**

The three things §G24.4's table said would change, changed:

| | before | after |
|---|---|---|
| defined on | everything, functions included | whatever has an instance |
| how | the kernel's structural walker | an instance, resolved at the call |
| `==` on a function | `Debug.crash(5)`, at run time | `NO INSTANCE`, at the expression |

`reject/eq-on-a-function` is the last of those, and `classes.md` §2.3 calls it
"the single most visible correctness improvement in the spec". Its message says
why rather than what: an instance is declared for a type constructor and a
function is not one, so this is not an instance somebody forgot to write.

### G39.2 · What it cost in `core`, which is less than the count suggested

370 `==` and `/=` over nine trees, in 65 files — and the flag day touched
**seven of them**, because §G37 had already given every transparent type an
instance and §G38 had given every record one. What is left is the two kinds of
thing that need a person:

- **A comparison at a type variable**, which needs `Eq a =>` on the signature:
  `Maybe.hasValue`, `Result.hasValue`, `Array.member`,
  `String.Parser.Advanced.gatherEqualsBy`. Four signatures, and each of them is
  more honest for it.
- **A comparison at an abstract type**, which needs the module to say what
  equality means: `Compiler.PackageName` and `SemanticVersionRange` in
  `compiler-common`, `Terminal.Permission` in `node`. Three `@derive(Eq)`
  attributes — §2.5's rule doing exactly what it was written for, and verb 4
  earning its keep outside a corpus case for the first time.

One comparison changed rather than gained a constraint. `Dict.removeHelpEQGT`
asked `targetKey == key` inside a function constrained on `Ord k` alone, which
would have needed `Eq k` on `Dict.remove`'s published signature. It asks
`compare targetKey key is EQ` now, which is what the rest of `Dict` asks four
lines earlier: a `Dict` is ordered by `compare` and searched by it, so a second
question was a latent disagreement as well as a constraint.

### G39.3 · An effect module's instances were never constrained

Found by §G37 and fixed there; recorded here because it is the shape of thing a
flag day finds. `Type.Constrain.Module` threaded the instance-methods constraint
in as the innermost one in two of its five branches and dropped it in the three
`Manager` ones. Latent since §G22 because no effect module had an instance.

### G39.4 · §0's defaulting did not reach a use of a polymorphic local

`probe/let-order` stopped compiling, and it is the probe that pins Core's
ordering of `let` bindings rather than anything about classes:

```gren
isEven n = if n == 0 then True else isOdd (n - 1)
isOdd  n = if n == 0 then False else isEven (n - 1)
...
if isEven 4 then 1 else 0
```

`isEven` is inferred `(Eq a, Num a) => a -> Bool` (D136), and `isEven 4`
instantiates a fresh variable that **no definition's type mentions**. §0 says
that variable defaults to `Int`; `Type.Resolve.refuse` only consulted the
defaults when some enclosing *unannotated* definition quantified the variable,
and here the enclosing definition is annotated and quantifies nothing.

Not new with D141 — the same program with `<` instead of `==` fails on the
committed tree, and `Ord` landed in §G29 — but `==` is where a reader meets it.
The scope now carries the innermost definition, annotated or not, so a
substitution has somewhere to be scoped to.

**And the fix needed a second half immediately.** `Env._envDefaults` is keyed by
a variable *name*, and `a` is the commonest name there is: closing every
unquantified `a` turned `reject/method-at-a-numeric-variable` green, which is
the case that exists to say §0 must not reach a variable a signature binds. The
scope carries the rigid variables of every enclosing written signature too, and
the fallback stops at them.

*Added 2026-11-22 (review-2026-11-21 T3):* the other half of the same
spelling problem was in what the map *held*. `toNodeTypes` collected each
name's classes from every variable of that name in the module and united
them, so `isZero : (Num a, Eq a) => a -> Bool` beside an unannotated
`cmp = (==)` gave the name `a` a `Num`, and the value branch of `refuse`,
which consults no scope's rigid set, closed `cmp`'s `a` at `Int`:
`cmp [ 1, 2 ] [ 1, 2 ]` was `False`. Without `isZero`, `cmp` is ambiguous,
as it should be. The map is now built from flexible variables only, since
a rigid one is never defaulted, and a name two flexible variables give
different classes gets no default, so each of them is decided as it would
be alone (`Type.Type`'s `_flexible`). `corpus/reject/ambiguous-beside-a-signature`.
Keying the defaults by the variable rather than its name, which would not
need the agreement rule, is not done.

### G39.5 · The operator table had named nothing for two checkpoints

`Generate.CoreJS.Expression.basicsCall` turns `Basics.add` into `+` and had an
entry turning `Basics.eq` into `===` or a direct kernel call. **D124 renamed
`Basics.eq` to `Basics.equal`** to free the name for the class's method
(§G24.1), and the entry kept the old name — so from that checkpoint until this
one, every `==` compiled to a generic two-argument call and nobody noticed,
because nothing measures the JavaScript.

Renamed, and `bench/equality` measures what it was worth: 10% at `String`.
`"neq"` is gone rather than renamed, because `notEqual` is no longer a kernel
call at all.

### G39.6 · What it costs at run time, measured

`bench/equality`, 2,000,000 equal comparisons of each shape, best of seven:

| | before | after | |
|---|---|---|---|
| `==` at `Int` | 86 ms | 85 ms | unchanged |
| `==` at `String` | 95 ms | 85 ms | 10% faster, and §G39.5 is why |
| `==` at a record | 129 ms | 142 ms | 10% slower |
| `==` at a three-constructor type | 138 ms | **84 ms** | **39% faster** |

The last row is the point. The walker read `typeof`, `Array.isArray` and a
`for…in` over the fields at every comparison; a derived instance is a `case` on
the constructor and one comparison per payload, decided when the module was
compiled. The gap grows with the type.

**`Int` did not move, and that is the open item.** `Eq Int`'s method is
`Basics.equal`, so `a == b` at `Int` still reaches the same structural walker —
the flag day changed which name gets there, not what it does. A structural walk
is the wrong tool for an `Int` and is correct for one only by accident; giving
the primitive instances a reference-equality primitive (`Eq Float` keeping A2's
NaN rule) is what deletes `_Utils_eq` altogether, which is the payoff
`reject/eq-without-derive` has been describing since §G24. Registered, measured
and not done.

A record is 10% slower because a built witness is a real record with a real
lambda in it and the walker allocated nothing. It is also the row with the most
room: §G38.4 made a built witness something the specializer understands, so
hoisting and sharing one is available.

### G39.7 · What is left of verb 7

Nothing. `comparable` became `Ord` (§G29), `number` and `appendable` stopped
being magic (§G32), `appendable` became a real class with `++` as its method
(§G36), and `==` is `eq`. `Type.Class.Class` is one constructor, `Num`, and the
only magic left in the language is the numeric literal — which is §0's subject
and D2's, not a class's.

## G40 · D142 · The structural walker is deleted

2026-09-09. `docs/open-items.md` registered this the day §G39 landed, with
`bench/equality` measuring `==` at `Int` as **unchanged** across the flag day
and saying why: `Eq Int`'s method was `Basics.equal`, which was
`Gren.Kernel.Utils.equal`, which was `_Utils_eq` — a loop with an explicit
stack that read `typeof`, `Array.isArray` and a `for…in` over two values at run
time. D141 changed which name reached the walker and not what the walker did.

It is gone. 95 lines of `Gren/Kernel/Utils.js` deleted and 13 written, plus
14 in `Gren/Kernel/Char.js` for the one instance that is not `===`.

### G40.1 · D142

**D142: `Eq`'s five primitive instances are reference equality, and the kernel
has no structural equality.**

`Gren.Kernel.Utils.identical` is `===`, and it is what `Eq Int`, `Eq Float`,
`Eq Bool` and `Eq String` are. `Gren.Kernel.Char.identical` is the same
comparison at a `Char`, which is a boxed `String` object in a dev build.
`_Utils_eq`, `_Utils_eqHelp`, `_Utils_equal` and `Basics.equal` are deleted,
and so is `Debug.crash(5)`.

Each of the five is one line in `core` and none of them is a walk. A structural
walk is the wrong tool for an `Int` and was correct for one only by accident;
every type that genuinely has structure now carries generated code that knows
its shape, which is what §G37 and §G38 built.

### G40.2 · Three things were registered to settle first, and D141 had already spent two of them

The open item would not commit to the work because three questions were open.
Two of them had been answered a checkpoint earlier and nobody had gone and
looked — the same shape as §G37.2, where the interface change was already in the
interface.

- **`Bytes` is a `DataView` and `Array.Builder` is an object**, both compared by
  the walker and both needing "instances or nothing".
- **`Dict` and `Set` would go from comparing wrongly to not comparing at all**,
  which is §2.5's intent and was still "a change to announce".

Neither is a change. All four are **abstract** types with no written instance,
and §G37's implicit derivation is for transparent ones, so the moment `==`
became `Eq`'s method every one of them stopped compiling under `==`:

```
-- NO INSTANCE
`eq` is a method of the `Eq` class, and here it is used at this type:
    Dict.Dict String Int
There is no `instance Eq` for it, so there is no definition for this call to use.
```

The same for `Set.Set String`, `Bytes.Bytes` and `Array.Builder.Builder a`. So
the walker's hand-written `Dict`/`Set` special case, its `DataView` branch and
its `_Array_Builder` branch had been **unreachable from Gren since D141**, and
deleting them announces nothing. `classes.md` §2.5 wanting a written instance
for `Dict` and `Set` is a real gap and is registered as one — but it is a gap
D141 opened, not one D142 opens.

The third question was real.

### G40.3 · `Char` is the one instance that is not `===`

A `Char` is a one-character string. `_Utils_chr` is the identity in
`Mode.Prod` and `new String(c)` in `Mode.Dev`, so that `Debug.toString` can
tell a `Char` from a `String` — which makes a dev-mode `Char` a boxed object,
and `===` on two boxes reference equality. `'a' == 'a'` would be `False`.

The walker got this right by accident: a boxed `String` is `typeof "object"`,
so it fell through to the `for…in` and compared the characters one at a time.

`Gren.Kernel.Char.identical` is the answer, with a `__PROD` and a `__DEBUG`
body, and the backend writes `a === b` or `a.valueOf() === b.valueOf()`
according to the mode. That is the same unwrapping
`Generate.CoreJS.Expression.scrutinised` already does for a character
**pattern**, for the same reason — `Optimize.DecisionTree` has compared against
the bare string since long before any of this.

`accept/eq-at-a-primitive` is the case, and it is written so that the rows that
would notice actually run: two `Char` literals are two separate `_Utils_chr`
calls, and `Char.fromCode` builds a third box. It passes on `stock-gren` too,
so it pins the behaviour on both sides of the change rather than only after it.

*__Superseded 2026-09-12__ (`m1b-str.md` §T12): a `Char` is a codepoint (C8),
the box is deleted with the rest of `Gren/Kernel/Char.js`, and `Eq Char` is the
same `Gren.Kernel.Utils.identical` as the other four — so there is no instance
here that is not `===`, and `scrutinised` is gone from the backend. The case
still runs on both compilers and still builds a computed `Char` rather than
comparing a literal with itself; it holds the absence of the box now, which is
what says dev and release answer alike. What is above is what the box cost while
it existed.*

### G40.4 · A saturated call to a primitive is an operator, not a call

`Eq Int`'s method used to compile to `_Utils_eq(a, b)`; if
`Gren.Kernel.Utils.identical` were an ordinary kernel value it would compile to
`A2(_Utils_identical, a, b)`, which is a curried dispatch to a wrapper around
one machine comparison. §G39.5 measured exactly that cost at `String` and
called it 10%.

So `Generate.CoreJS.Expression.kernelCall` writes the operator: a saturated
call to one of the two `identical` names becomes `===` in place, and every
other kernel value stays an ordinary global. The kernel `F2` definitions still
exist, because a reference to the name that is not a saturated call has to
compile to something.

The method body is then the whole method:

```js
var $gren_lang$core$Basics$$i$Eq$Int$eq$ = function(a, b) {
	return a === b;
};
```

This is the second row of the table `basicsCall` keeps — the first was
`Basics.equal`, which this deletes. It is also the shape C13's `@prim`
declarations are for: `core` naming a primitive in a declaration rather than the
backend recognising a name.

### G40.5 · What it costs at run time, measured

`bench/equality`, 2,000,000 equal comparisons of each shape, best of seven,
wall clock for the whole process — of which 31 ms is startup, measured the same
way with a loop that compares nothing.

| | before D141 | after D141 | after D142 | net of startup |
|---|---|---|---|---|
| `==` at `Int` | 86 ms | 82 ms | **54 ms** | 51 ms → 23 ms, **55% less** |
| `==` at `String` | 95 ms | 86 ms | **60 ms** | 55 ms → 29 ms, **47% less** |
| `==` at a record | 129 ms | 143 ms | **126 ms** | 112 ms → 95 ms, **15% less** |
| `==` at a three-constructor type | 138 ms | 85 ms | **61 ms** | 54 ms → 30 ms, **44% less** |

The "after D141" column is a re-measurement, not §G39.6's numbers: the fork was
rebuilt at the previous commit in the same session on the same machine so that
the two columns are one experiment. It agrees with §G39.6 to within 3 ms in
every row.

**Every row moved, including the two D142 does not touch.** That is the part
worth reading. A derived instance for `Line Int` compares its payload with
`Eq Int`'s method, and a record witness compares each field with that field's
method, so the primitive instances are the **leaves** of every other instance
in the program. Making a leaf cheap is not a fifth of the work, it is most of
it — a custom type is 44% faster on top of the 39% §G39.6 already measured.

The record row is the one still carrying something: §G38.4's built witness is
rebuilt at every site, which is registered and is where the remaining 95 ms
mostly is.

### G40.6 · A seven-member recursive group left every program

The link goldens moved in a way the benchmark cannot see:

```
-recursive-groups 3
-  gren-lang/core:Array.length, gren-lang/core:Array.pushLast, gren-lang/kernel:Array.$,
-  gren-lang/kernel:Debug.$, gren-lang/core:Dict.keys, gren-lang/core:Set.toArray,
-  gren-lang/kernel:Utils.$
+recursive-groups 2
```

`Gren/Kernel/Utils.js` imported `Dict.foldl`, `Set.toArray`,
`Gren.Kernel.Array.fromBuilder` and `Gren.Kernel.Debug.crash` — all four for the
walker, and nothing else in the file wanted any of them. Those imports made the
kernel `Utils` chunk mutually recursive with `Array`, `Debug`, `Dict` and `Set`
in **every program in the corpus**, which is why `Core.Program.link` reported a
seven-member group in all of them. It is gone, `Utils.js`'s import list is one
line, and the kernel chunks are emitted in dependency order instead.

`bindings` did not change and neither did `kernels`: a kernel is spliced whole,
so nothing was dropped from any program. What changed is that a cycle stopped
being a cycle.

### G40.7 · What is left

`Gren/Kernel/Utils.js` is `_Utils_cmp` and its five wrappers, `_Utils_ap`,
`_Utils_chr` and `_Utils_update` — the comparison walker, the append and the
record update. `docs/ffi.md` prices the whole file as deleted by D10; half of
that has now happened, and the other half is `Ord`, which is the same argument
with `compare` in place of `eq` and is registered rather than done.

`hints/5.md` is deleted with `Debug.crash(5)`. The type checker asks the
question the crash used to answer: a function has no `Eq` instance, so
`reject/eq-on-a-function` is a compile error and there is nothing left to throw
at run time.

---

## G41 · `Dict` and `Set` write the instance §2.5 says they must

`classes.md` §2.5 is the section that argues abstract types derive nothing, and
its evidence is `Dict`: two dictionaries with the same contents inserted in
different orders have different red-black tree shapes, so the structural answer
is not merely private but **wrong**. Stock Gren corrects that inside
`_Utils_eqHelp` by matching constructor tags, a kernel privilege no package
could use. D142 deleted the walker that held the correction (§G40), and §G40.2
recorded what was left behind: `Dict` and `Set` had been comparing *not at all*
since D141, which is §2.5's intent and also a gap, registered as one.

This closes it. `core` writes both instances, `classes.md` §7's own test is in
the corpus, and no decision was needed — §2.5 decided this in M0 and the only
thing missing was the two declarations.

### G41.1 · What `core` says now

```gren
-- Dict.gren
instance (Eq k, Eq v) => Eq (Dict k v) where
    eq a b =
        keys a == keys b && values a == values b

-- Set.gren
instance Eq a => Eq (Set a) where
    eq a b =
        toArray a == toArray b
```

Both reduce a tree to its **in-order traversal**, which is canonical where the
shape is not: the tree is ordered by `Ord k` and D114 makes an instance global,
so there is exactly one `Ord k` for it to be ordered by and exactly one
sequence any dictionary with those contents can produce. `keys` before `values`
because a difference in the keys is the common one and `&&` will not build the
second pair of arrays once the first pair has answered.

Two things about the context are worth stating. It is **`Eq`, not `Ord`** —
ordering built the tree, but comparing two built trees only ever asks whether
two elements are the same — and it is the first instance in the tree with
**more than one constraint**, which is what §G41.2 is about.

`Set`'s is written over `toArray` rather than over the dictionary it wraps.
The shorter version, `eq (Set_gren_builtin a) (Set_gren_builtin b) = a == b`,
asks for `Eq (Dict a {})`, whose second argument is an **empty record** and
whose witness the resolver would have to build out of no fields at all (D140).
That may well work; it is a question this instance does not need to ask.

### G41.2 · The parser could not see a two-constraint instance

`instance (Eq k, Eq v) => Eq (Dict k v) where` did not parse. It failed as an
**unfinished pattern**, which is the giveaway:

```
-- UNFINISHED PARENTHESES
I was partway through parsing a pattern, but I got stuck here:
809| instance (Eq k, Eq v) => Eq (Dict k v) where
                   ^
```

`instance` is a contextual keyword (D117), so `Parse.Declaration.instanceDecl`
is guarded by a `lookAhead` that reads `instance` and then insists on an
upper-case name. Every instance written until now satisfied that whether or not
it had a context, because a one-constraint context starts with its class:
`instance Eq Int` and `instance Eq a => Eq (Array a)` both begin `Eq`. A
context of *two* constraints begins `(`, the guard failed, and the declaration
fell through to being an ordinary definition of a function named `instance`
whose first argument is a parenthesized pattern — which is a real thing to
write, and why `(` cannot simply be added to the guard.

The fix is the one `Type.annotation` already makes for the same ambiguity, four
lines further down its own file: a context and a type are told apart by reading
the whole thing and looking for the `=>`, under a `lookAhead` that throws the
reading away. `instanceDeclAhead` now accepts an upper-case name **or** a
complete `Type.context`, which `Parse.Type` had to export. A pattern has no
`=>`, so `instance (Just x) = …` still parses as the definition it is, and the
cost is parsing the context twice on the declarations that have one.

**Nothing else was needed.** The resolver, the elaborator and `Core` took a
two-constraint instance without a change, which is worth recording as the
non-event it is: §G21 keys a constraint list off the annotation's bound
variables and never cared how long the list was.

`tests/Parse/InstanceSpec.hs` is where this is held, because the corpus cannot
hold it — §8.3's gate makes every corpus case third-party, so no corpus source
may contain an `instance` at all. Two examples: a head with two constraints
parses and **both** survive, which is why the spec now counts a context's
entries rather than asking whether there is one; and `instance (Just x) = x` is
still an ordinary definition of a function named `instance`, which is the case
the guard could not be widened past.

### G41.3 · Writing one instance made a type in another package derive

`harness/core-golden.py`'s `deps.sha256` moved three lines, and the third was
not `Dict` or `Set`:

```
-92378fd…  gren-lang-core.Dict          +9ccfcd4…
-125787b…  gren-lang-core.Set           +76f7152…
-249c6c0…  gren-lang-node.ChildProcess  +91333bd…
```

`ChildProcess` exposes `EnvironmentVariables(..)`, a **transparent** custom type
two of whose constructors carry a `Dict String String`. D139 derives `Eq` for a
transparent type when its components have one (§G37), so that type derived
**nothing** while `Dict` had no instance and derives now. Nine other modules
import `Dict` and none of their hashes moved: they use it inside records and
effect-module state, not in a transparent type's payload.

This is the rule working, and it is the answer to a question §2.5 raises and
does not settle — what a written instance for an abstract type is *worth*
beyond the type itself. It is worth every transparent type that contains one.
`corpus/accept/eq-at-a-dict` holds the finding in the corpus: it declares
`type Env = Inherit | Merge (Dict Int String)` and compares two of them, and
with the two instances stashed that row is `NO INSTANCE` at `Env` rather than
at `Dict`.

### G41.4 · The corpus

`corpus/accept/eq-at-a-dict` is `classes.md` §7's own bullet — "two `Dict`s with
identical contents built by different insertion orders compare equal" — and
twenty-two rows around it. The insertion orders are ascending against
descending, which is what puts a red-black tree in its two most different
shapes; a row that passed by accident on three keys does not on eight. Beside
the headline it pins the answers that must stay `False` (an equality that says
`True` everywhere passes the headline), the same contents reached by `remove`
and by setting a key twice, a `Dict` **inside** a `Dict` — where the instance
discharges its own context against itself — a `Dict` behind `Array` and
`Maybe`, a record value whose witness is built at the use site (D140), and
§G41.3's derived type.

Every expectation is authored rather than captured (D68), and all twenty-three
were right on the first run.

### G41.5 · What is left

`Ord` for both. §2.3's headline — a custom type or a record as a `Dict` key —
is `Ord`'s generator and is the next item; a `Dict` **as** a key is a second
thing again and nothing asks for it, since stock Gren's `comparable` never
admitted one either.

There is also a **gate that does not cover this syntax**. `harness/fmt.py`
formats the corpus, the `core-golden` probes and the benches, and a corpus
source can never contain an `instance` at all — §8.3's gate makes every corpus
case third-party. So the only multi-constraint instance head in the tree is
`core`'s, which `fmt.py` does not read. It was checked by hand today and the
formatter round-trips it unchanged; nothing would catch it if that stopped
being true, and that is registered.

---

## G42 · `Ord` derives, and §2.3's headline arrives with it

`Canonicalize.Derive` wrote an `eq` body and refused every other class, which
§G37.5 recorded as the reason §2.3's headline — **a custom type or a record as
a `Dict` key** — was not yet true. `Ord` had been declared since §G29 and
`Dict.set` had asked for `Ord k` since the same checkpoint; what was missing was
a `compare` body. It is written, and the headline is a corpus case.

No new decision. §2.1 fixes the shape of a structural instance and §2.2 fixes
what a derived ordering *means*, both in M0; this is the second of §2.1's three
classes arriving where the first already was.

### G42.1 · One walk, three differences

`eq` and `compare` look at the same components in the same order and refuse the
same shapes, so the walk is written once and the differences are named. `Verb`
is those differences and there are exactly three:

| | `eq` | `compare` |
|---|---|---|
| what a component reduces to | `Bool` | `Order` |
| how a constructor's components combine | all of them | the first that is not `EQ` |
| two different constructors | `False` | the answer §2.2 fixes |

The third is the one that costs something. `eq` does not care *which* other
constructor it was handed — every one of them is `False` — so its inner `case`
has had two branches since §G25 whatever the type looks like. `compare` does
care, because §2.2 orders a custom type by **constructor declaration order**,
and there is no expression in Canonical AST that reads a constructor's index.
So the `i`th constructor's inner `case` lists the `i` constructors declared
before it explicitly, answers for itself, and lets a wildcard cover the ones
declared after: `i + 2` branches, and quadratically many for the type.

That is the price of deriving an ordering without a primitive to read an index
with, and it is paid by the generator alone. `Gren` custom types are small —
nothing in `core` has more than a handful of constructors — and the alternative
was a second generated definition per type mapping constructors to integers,
which trades the branches for a top-level binding and an `Ord Int` call at
every comparison.

The payload chain is `case c of EQ -> rest; $o -> $o`. The fall-through
**binds** rather than repeating `c`, because `c` is a call and repeating it
would compare the component twice on the unequal path, which is the common one.

### G42.2 · What it cost, measured

Two numbers, and they say opposite things on purpose.

**Every transparent type in every module now carries a second instance.** 23 of
the 51 dependency modules `core-golden` pins changed hash, and the Core of the
corpus's accept cases grew **4.3%** in total — `accept/partial-application` by
36%, `accept/pattern-shapes` by 18%, and `accept/derive-implicit`'s second
module by 89%, which is a two-constructor type in a module that holds little
else.

**No program grew at all.** Every one of `harness/core-golden/link/*.txt` — what
actually reaches the backend after linking — is **byte-identical**, for every
case in the corpus. A derived instance that nothing compares is dead and is
dropped, so what §2.1's rule costs is module Core, interface size and cache
bytes, and what it costs a *program* is nothing until the program uses it.

That is the right shape for a rule that has to fire on every type whether or not
anyone wanted it, and it is worth stating next to §G36.4's Core churn, which was
the same measurement with the opposite answer: `++` becoming a method moved code
that every program links.

### G42.3 · `Bool` is the first written instance at a transparent type

`type Bool = True | False`. §2.2 orders a custom type by constructor declaration
order, so the derived `Ord Bool` is `True < False` — and `classes.md` §7 asks
for **`False < True`**, which is what every earlier Gren answers, what
`_Utils_cmp` answers, and what `false < true` means in the JavaScript a `Bool`
compiles to.

It was measured rather than reasoned about: a probe row in the corpus case
answered `GT` for `compare False True` before `core` was changed.

`core` writes `instance Ord Bool` by hand, over `Gren.Kernel.Utils.compare`,
exactly as `Eq Bool` is written over `identical`. §G37.5 says a written instance
wins over the implicit one, and §2.5 is the section that designed the escape —
"a manual instance in the type's defining module overrides the implicit
derivation". This is the **first time it has been needed at a transparent
type**, and it is worth saying why the need is not a flaw in §2.2: declaration
order is the only rule available to a derivation, and a type whose declaration
order disagrees with its meaning is exactly the case the escape exists for.

`Bool` is the only one in `core`. Every other transparent type there —
`Order` at `LT | EQ | GT`, `Maybe` at `Just | Nothing`, `Result` at
`Ok | Err` — has a declaration order that is the order stock Gren's walker gave
it, because that walker compared constructor indices too.

### G42.4 · The corpus

`corpus/accept/derive-ord`, 24 rows, and the two it exists for are the two rules
§2.2 states:

- **Constructor declaration order beats payload.** `compare Dot (Line { a = -99, b = -99 })` is `LT` because `Dot` is written first, whatever its payload would say.
- **A record's fields are alphabetical, not declared.** `Pair` is declared `{ z : Int, a : Int }` so that the two rules disagree: `Pair { z = 1, a = 2 }` against `Pair { z = 2, a = 1 }` is `GT` alphabetically and `LT` by declaration. One row tells them apart, which no record with alphabetically-ordered fields could.

Both halves of §2.1 are in it — `Shape` and `Pair` ask with `@derive`, `Colour`
is transparent and derives without asking — and the last group is the headline
rather than the rule: a `Dict` keyed by a derived type, inserted out of order,
read back by `get`, emptied by `remove`, and its `keys` coming back in the
derived order; and `Array.sort` over an array of them. None of it compiled
yesterday.

Every expectation authored (D68), and every row right on the first run except
the three `Bool` ones, which is §G42.3 and was the case doing its job.

### G42.5 · What is left

**`Inspect` is the third of §2.1's classes and is not blocked on this
generator.** It is blocked on §G24.3: `inspect : a -> String` cannot be declared
in `Basics`, because `String` imports `Basics`, and the only default-imported
module that can name `String` is `Debug`, whose own comment says it is not for
packages or production. That is a decision about where a class lives rather than
a body to write, and it is registered as one.

**`Ord` for `Dict` and `Set`.** §G41 wrote their `Eq` and §2.5 names `Eq` and
`Ord` together. Nothing asks for it — a `Dict` was never a `Dict` key under
`comparable` either — and the ordering a written instance would have to pick
(keys lexicographically, then values) is a choice rather than a reading of §2.2,
so it is registered rather than guessed.

**A component that is a function still reports for `Eq`.**
`Error.DeriveComponentIsFunction` names the field and now fires for `@derive(Ord)`
too, but §7's bullet — "a record with a function field derives none of the three
classes, and the error names the field" — has no corpus case for either class.

---

## G43 · `Inspect` gets a module, and §2.1's third class arrives

`classes.md` §1.1 shows three open classes and never says what module declares
them, which §G24.3 found out matters: `inspect : a -> String` has to name
`String`, `String` imports `Basics`, and the reverse import is a cycle. The
candidates were a new default-imported `core` module, `String`, or `Debug`.

**A new module, `Inspect`.** `String` is the module about one type and this is a
class about every type; `Debug`'s own comment says it is not for packages or
production, which is the opposite of what D16 makes `inspect`. The cost is the
one §G24.3 named — D121 makes exposing a class expose its method, so `inspect`
is a new name in every program's namespace — and it is the smaller cost.

### G43.1 · What the module is, and what it is not

`Inspect` declares the class, writes the instances for everything beneath it in
the import graph, and holds the **format**. It is a default import for every
module outside `core` (`Gren.Compiler.Imports`), so `inspect` is in scope
without asking, the way `Debug` and `Maybe` are.

It is not where derivation happens. `Canonicalize.Derive` decides which
components a value has and in what order — the same question it answers for
`Eq` and `Ord` — and calls three ordinary functions for the shapes:

```gren
ctor   : String -> Array String -> String
record : Array { name : String, value : String } -> String
arg    : String -> String
```

So `representation.md` R5 is one Gren file that can be read against the
specification rather than a format spread between an IR generator and a runtime.
A hand-written instance uses the same three and comes out looking derived, which
is what `Dict` and `Set` do.

### G43.2 · `inspect` is a rendering, not a relation, and shares no walk

`eq` and `compare` differ only at the leaf, which is why §G42.1 could name three
fields and write one walk. `inspect` is a different shape: one value in, a
string out. Forcing it into the same `Verb` would have made every field a
`Maybe` of something, so it has `inspectBody` beside `body` and the two share
what they should — `Position`'s refusals, which are §2.1's and are the same for
all three classes.

**Nesting had to be decided from the string.** R5 parenthesizes a nested
constructor and §1.1 fixes `inspect : a -> String`, so there is no precedence
parameter to hand an instance and no way to tell it that it is in an argument
position. `Inspect.arg` looks for a **top-level space** — one outside every
bracket, brace, paren and quote — which is exact rather than a heuristic,
because R5's grammar is closed and a constructor application is the only shape
in it that has one. `Just "a b"` is not parenthesized, `Just { x = 1 }` is not,
and `Just (Dict { "a" = 1 })` is.

### G43.3 · A record needed two more witnesses, and `Ord`'s was already missing

`Type.Resolve.isStructural` decided whether a **record** gets a witness built at
the use site (§G38), and it said `Eq` and nothing else — with a comment saying
the list grows where `Canonicalize.Derive` grows and that the two have to grow
together. They had already come apart: §G42 made `Ord` derive without opening
this, so `compare { x = 1 } { x = 2 }` was `NO INSTANCE` and nothing in the
corpus asked. `inspect { x = 1 }` is what found it.

Both are built now. `Resolve.FromRecord` carries the class, because the three
build different bodies — a conjunction, a chain, and a call to `Inspect.record`
— and `Core.Lower.Expression.recordWitness` dispatches on it.
`corpus/accept/derive-ord` gained four bare-record rows, which is the hole that
should not have been open for a checkpoint.

### G43.4 · The corpus, and the one row R5 has that this does not

`corpus/accept/inspect-format`, 48 rows, is `representation.md` R5's two tables
read as a test: every scalar D2 has built, every escape, the three non-finite
floats and negative zero, and every composite — a record with alphabetical
fields, a constructor with and without a payload, a nested one, an array, and
`Dict { "a" = 1 }` and `Set [1, 2]`, which are the instances that replace
`Gren/Kernel/Debug.js`'s tag-matching special case with ordinary Gren.

Four corrections to R5 came out of writing it and are in §R5 now: `Cons 1 Nil`
is not a program, because a Gren constructor takes at most one parameter; the
parenthesization rule above; `'\u{1F600}'` is an example of the escape syntax
rather than a claim that a printable emoji is escaped; and **`Float` is R5's
unfinished row** — the shortest round-trip and the `1.0e21` exponent form are
the Ryu R5 asks for, shared with `String.fromFloat`, and it is not written. The
case keeps to values where JavaScript's formatter and R5 agree, and the gap is
registered rather than hidden behind a `divergence.txt`.

Every expectation authored (D68) and every row right on the first run.

### G43.5 · What it cost, measured

15 of the dependency modules `core-golden` pins changed: `Inspect` itself, `Dict`
and `Set` for their new instances, and **every module of `gren-lang/node` and
`gren-lang/url` with a transparent type** — because those packages get the
default import and therefore derive. `core`'s own modules did **not**, and that
is the design rather than an omission: `Inspect` names `String`, so `Basics`,
`Maybe`, `Result`, `Array` and everything else `String` imports is beneath it
and cannot import back. Their instances are written in `Inspect`, which D11
allows because it is the class's own module.

One `link/*.txt` moved, by two field names, and that was `derive-ord`'s new
rows. §G42.2's measurement holds for a third class: what §2.1's rule costs is
module Core, and what it costs a program is nothing until the program uses it.

The near-name list for an unknown class now offers `Inspect`, which
`corpus/reject/constraint-unknown-class` records and which is the default import
being real.

### G43.6 · What is left

- **Ryu**, which is R5's `Float` row and `String.fromFloat`'s at the same time.
  *Surveyed 2026-09-09 as `docs/m1b-ryu.md`, and the survey moved the work:
  JavaScript's digits are already shortest-round-trip (measured), R5's lower
  exponent threshold disagreed with itself by one decade, and the 64-bit
  arithmetic Ryu needs is designed in `Core.Prim` and declared in no `core`
  module. All three were decided the same day, and __R5's layout is built__
  (§Y10) over JavaScript's digits, with `corpus/accept/inspect-floats` written
  before the port so the port has something to be wrong against. What is left
  is the port.*
- **`core`'s own transparent types above `String`** — `Time.Month`,
  `Json.Decode.Error` and the rest — derive nothing, because their modules do
  not import `Inspect`. Adding the import to each turns derivation on and is
  mechanical; it is registered rather than done in the same commit as the class.
  *Done in §G44, where the list turned out to be eight modules rather than five
  and `Json.Decode.Error` turned out not to derive at all.*
- **`Debug.toString` is still there.** `syntax.md` S8 and D66 say it goes, and
  D16 says `inspect` replaces it. That is a flag day of its own.
- **Sized numeric types.** R5 suffixes `Int64`, `UInt32`, `UInt64` and
  `Float32`; D2 has not built them, so `Inspect` has two numeric instances and
  the suffix rule has nothing to apply to yet.

## G44 · `core`'s own transparent types derive `Inspect` too

§G43 registered this as "one import each; mechanical", and the mechanical part
was true. The list was not.

`Inspect` is a default import for every module **outside** `core`
(`Gren.Compiler.Imports`), so `Canonicalize.Module.structuralClasses` finds the
class in every package that depends on `core` and every transparent type there
derives. Inside `core` the class is found only where the module says
`import Inspect`, and §G43 shipped two such modules — `Dict` and `Set`, which
write instances by hand. So `core` was the one package in which §2.1's third
class did not apply, which is a property of an import graph showing through as
a hole in the language.

### G44.1 · Eight modules, not five

§G43.6 named `Time`, `Json.Decode`, `Bytes`, `Crypto` and `Stream`. Computing
it rather than recalling it gives a different set. Take the transitive closure
of `Inspect`'s own imports — `Array`, `Basics`, `Bitwise`, `Char`, `Math`,
`Maybe`, `Result`, `String`, and nothing else — subtract it and the two modules
that already import `Inspect`, and keep what has a union exposed with `(..)`,
which is what `Canonicalize.Implicit` counts as transparent:

| module | transparent types |
|---|---|
| `Bytes` | `Endianness` |
| `Bytes.Decode` | `Step` |
| `Crypto` | twenty-four |
| `Json.Decode` | `Error` |
| `Stream` | `Error`, `CustomTransformationAction` |
| `String.Parser` | `Trailing`, `Step`, `Nestable`, `Problem` |
| `String.Parser.Advanced` | `Trailing`, `Step`, `Nestable`, `Expected` |
| `Time` | `Month`, `Weekday`, `ZoneName` |

`Bytes.Decode` and the two parser modules were missed because §G43.6 was
written from the modules that had come up while building the class, and the
parsers had not. `Crypto`'s twenty-four are all payload-free enumerations of
error and parameter names — `Sha256`, `AesLength192`, `CanBeExtracted` — which
is the shape a derived `inspect` is most obviously for and the largest single
block of it in `core`.

Two of the types are **parameterized**, so their instances carry a context:
`Bytes.Decode.Step state a` and `Stream.CustomTransformationAction state value`.
Nothing new was needed for that — §G26 built parameterized derivation and §G41
the multi-constraint head — but it is why the corpus case annotates two of its
values: `inspect` at an unresolved variable is `UNCONSTRAINED TYPE VARIABLE`
rather than a default (`classes.md` §0.1), so a `Step` has to be written at a
concrete instantiation to be inspected at all.

### G44.2 · `Json.Decode.Error` is the one that does not derive

Seven of the eight imports turn something on. `Json.Decode`'s turns on nothing,
and the import was removed again rather than left as a line that does nothing.

`Json.Decode.Error` is transparent, and one of its four constructors —
`Failure { message : String, value : Value }` — holds a `Json.Decode.Value`,
which is `Json.Encode.Value` and is **abstract with no instance**. The other
three are recursive in `Error`, so the greatest fixpoint (§G37) assumes the
whole type derives, strikes it out on that one field, and the recursion carries
the refusal to every constructor. Because this is the implicit half of §2.1
there is nobody to report to: no error is produced, the instance simply is not
there, and what says so is `NO INSTANCE` at the first place anyone writes
`inspect` on a decode failure.

That is the rule working, and it is also the most useful type in the group. What
it waits on is a written `instance Inspect Json.Encode.Value`, and that is a
decision rather than an omission, so it is registered:

- the obvious rendering is `Json.Encode.encode 0 value`, the compact JSON text,
  which round-trips and is what a person wants to see;
- and it is exactly the kind of thing R5 exists to stop being decided
  accidentally. A JSON object's **key order** is its backend's — insertion order
  in a JavaScript object, term order in an Erlang map — so `inspect` at a
  `Value` would be the one row of R5 that is not byte-identical across
  backends by construction. Pinning it means pinning a key order in R5 first.

`Json.Decode.errorToString` already exists and is the tool for this today, so
nothing regresses by waiting.

### G44.3 · The corpus, and a negative argument

`corpus/accept/inspect-core-types` is fifteen rows over the seven modules that
gained the import — every module, and one row per shape rather than per type,
since `Crypto`'s twenty-four payload-free enumerations and the three names
`String.Parser.Advanced` re-declares from `String.Parser` are the same row
written again. The renderings are ordinary — R5's `ctor` shape and nothing new — so what
the case is for is the direction it fails in: a module dropping the import, or a
type whose components stop deriving, makes a row stop **compiling** rather than
stop matching.

One row is a finding rather than a repetition. `Time.ZoneName` holds an
`Offset Int` and the case builds it at `-300`, which renders:

```
Offset -300
```

`Inspect.arg` parenthesizes on a top-level space (§G43.2) and `-300` has none,
so a negative number is the one constructor argument whose rendering does not
re-read as the Gren that produced it: `Offset -300` parses as subtraction. R5
does not promise that `inspect` output is a Gren expression — it promises a
pinned, byte-identical, human-readable line — and `Gren/Kernel/Debug.js` makes
the same call for the same reason (its `parenless` test is `indexOf(" ") < 0`),
so this is not a regression against what `inspect` replaces. It is registered
because R5 is pinned and this is the one place the rule was decided by
implication rather than in writing, and because Ryu will add `-infinity` to the
same category.

### G44.4 · What it cost, measured

**Seven modules moved and nothing else did.** `core-golden`'s `deps.sha256` is
52 dependency modules and exactly seven lines changed — one per module edited.
`Dict` and `Set` did not move, and neither did any module of `gren-lang/node` or
`gren-lang/url`. That last one is worth stating, because §G41.3 is the case
where it went the other way: writing `Eq (Dict k v)` made
`ChildProcess.EnvironmentVariables` start deriving in another package. Nothing
outside `core` holds a `Time.Month` or a `Bytes.Endianness` in a transparent
type, so nothing outside `core` noticed.

**Those seven grew 13.6%**, +44,033 bytes of lowered Core, measured by dumping
the dependency Core with and without the imports:

| module | Core before | after | |
|---|---|---|---|
| `Bytes` | 2,274 | 2,850 | +25.3% |
| `Bytes.Decode` | 17,643 | 18,855 | +6.9% |
| `Crypto` | 110,199 | 127,555 | +15.7% |
| `Stream` | 19,370 | 22,744 | +17.4% |
| `String.Parser` | 25,519 | 29,867 | +17.0% |
| `String.Parser.Advanced` | 117,609 | 131,563 | +11.9% |
| `Time` | 31,266 | 34,479 | +10.3% |
| **the seven** | **323,880** | **367,913** | **+13.6%** |

Across all 52 dependency modules that is +5.4%. `Bytes` is the largest
percentage because it is the smallest module — one two-constructor type and
little else — and `Crypto` the largest absolute, 17,356 bytes for
twenty-four instances, about 720 bytes each.

**No program grew.** Every one of `harness/core-golden/link/*.txt` is
byte-identical, for every case in the corpus, which is §G42.2's measurement for
a third time: what §2.1's rule costs is module Core, interface size and cache
bytes, and what it costs a program is nothing until the program uses it. The
only `link/` file this commit adds is the new case's own.

### G44.5 · What is left

- **`instance Inspect Json.Encode.Value`**, and the R5 row that has to be
  written before it can be (§G44.2).
- **Whether `arg` parenthesizes a leading `-`** (§G44.3).
- **`classes.md` §7's `Dict` inspect obligation is writable and unwritten.**
  Its bullet said the `inspect` half waited on `Inspect` having a module; it has
  one, so what is left is two rows saying that two `Dict`s built in different
  orders render alike. §7 now says that rather than the stale reason.
- **`Debug.toString` is still there**, and it is now the only item between
  `inspect` and S8. Everything §G43.6 said it was waiting for exists.

## G45 · `Debug.toString` is deleted, and the walker it called is not

`syntax.md` S8's last bullet — "`Debug` exposes `log` and `todo` only.
`Debug.toString` is gone" — is built. `core/src/Debug.gren` exposes two names,
`corpus/reject/debug-tostring-removed` is the rejection, and D16's replacement
has existed since §G43.

The registered item said the flag day was three things: delete `toString`,
delete `Gren/Kernel/Debug.js`'s tag-matching for `Dict` and `Set` "which
`Inspect`'s instances have already replaced", and find every use. The first and
third were a morning's work. The second is wrong, and it is wrong in the way
that is worth writing down: the tag-matching is not `Debug.toString`'s.

### G45.1 · The walker has three callers and none of them is `inspect`'s to take

`_Debug_toAnsiString` is what `Debug.toString` called, and deleting the binding
leaves it with three callers:

| caller | why `inspect` cannot serve it |
|---|---|
| `Debug.log` | its type is `String -> a -> a`. There is no constraint, so there is no instance to pick and nothing to render with |
| `_Debug_crash` case 9 | `Debug.todoCase` renders the value an incomplete `case` was handed. The compiler generates that call; the type is whatever was scrutinized |
| `Generate.CoreJS.printForRepl` | a REPL entry has whatever type the entry has, functions included |

So the `Dict` and `Set` tag-matching stays, and stays a **duplicate** of the
instances §G41 wrote. Geng has two printers now: one pinned by
`representation.md` R5, written in Gren, typed and total; one untyped,
per-runtime and unpinned. That is not a tidy end state and §G45.5 registers it —
but it is a decision about `Debug.log`'s signature, not a deletion, and guessing
at it inside a flag day would have put an answer in a public type.

The comment at the head of `Gren/Kernel/Debug.js`'s `TO STRING` section now says
all of this, because the next person to read that file will be looking for the
reason it survived.

### G45.2 · What `core.md` C13 makes of that

The reason it is more than untidiness is one line of C13's primitive table:
`debug_log` is a primitive on **every** backend, dev builds only. Handed an
unrendered value it obliges the C runtime and the BEAM runtime each to carry a
tag-walking printer that knows a `Dict` is a red-black tree — which is the exact
debt D142 paid off on the equality side, where §G40 deleted the kernel's
structural walker and measured `==` 15% faster at a record and 44% faster at a
custom type for it. `portable-core.md` P1's whole argument is that a backend
should not need a walker.

**That is a design statement and not yet a measurement**, and it is worth being
exact about which. `Core.Prim.DebugLog` exists, is named `debug_log`, has wire
arity 2 and is in `PrimSpec` — and **nothing produces it**. `Debug.log` lowers
today as an ordinary `EGlobal` to `core`'s binding over the kernel, the way any
other `Debug` reference does (`Core.Lower.Expression`'s `Can.VarDebug` case). So
no backend has had to implement it and none has been asked the question yet.

`Debug.log : Inspect a => String -> a -> a` is what would let it be answered
once: `log tag value` renders in Gren and hands `debug_log` a string to print
and a value to give back, which is still arity 2 and moves nothing in C13's
table. The
cost is the property `Debug.log` exists for: you could no longer sprinkle it on
a `Task`, a `Json.Encode.Value` or a function. That is the same trade
`classes.md` §2.3 makes for `==` and calls the payoff, and it is a different
matter to make it in the one tool whose purpose is being sprinkled anywhere.
Registered, not guessed.

### G45.3 · The REPL rooted the binding, and §J17's reason had already expired

`Generate.replRoots` named `Core.QualName ModuleName.debug "toString"`. Nothing
generated called it; the root existed to drag in the kernel `Debug` module that
`printForRepl` enters through. `m1a-js-on-core.md` §J17 wrote down that this
should be an **edge** under §J13's rule — a root says a thing is reachable and
says nothing about *when*, which is what `compiler#387` cost — and gave one
reason for the root anyway: keeping the same root as the old graph-walking REPL,
so that comparing the two REPLs' output tested the emitter rather than two
different programs.

**§J18 deleted the other REPL.** The reason had been false for a milestone and
nothing said so, because a registered reason is not a registered fact and
nothing re-reads it. `Generate.replBackend` supplies the edge now — one
`Map.insertWith` beside the `port` and static-`main` edges `runtimeEdges`
already builds — and `replRoots` is the printed value alone. This is §G40.2's
lesson one level along: check what an item still claims before acting on it, and
check its *reasons* too — §G40.2 found D142's item naming three blockers of
which D141 had already spent two, and this one found a reason §J18 had spent.

### G45.4 · The corpus, and a session that shows both printers

`corpus/reject/debug-tostring-removed` is an ordinary `NAMING ERROR` — `Debug`
is a module and `toString` is not a name it exposes — and the near-name list is
the half worth pinning. It offers `Debug.log`, `Debug.todo`, `Result.onError`
and `String.contains`, and **not** `inspect`: the list is not confined to the
module that was qualified, so what keeps the replacement out of it is edit
distance and nothing more. Someone who reaches for `Debug.toString` is told it
is gone and is not told what to use, which is what `Debug`'s own module
docstring now says instead. Stock **accepts** `Debug.toString`, so the case
carries `"requires": ["inspect"]` rather than being left to reject
accidentally, which is `reject/eq-on-a-function`'s reason as well.

`harness/repl/effects` is the other half. Its last line was
`Debug.toString (Dict.set "a" 1 Dict.empty)` and is `inspect (…)` now, so the
session prints:

```
> Dict.fromArray [{ key = "a", value = 1 }] : Dict.Dict String number
> "Dict { \"a\" = 1 }" : String
```

Three lines apart: the walker on the entry itself, R5 on the entry that asked
for it. One session showing both formats is the most honest record of §G45.1
that the harness can hold, and it changes colour the day `Debug.log` is
constrained.

### G45.5 · What it cost, measured

**One line of `deps.sha256`**: `gren-lang-core.Debug`, which lost a binding.
Nothing else in the 52 dependency modules moved, every accept case's Core
golden is byte-identical, and so is every `harness/core-golden/link/*.txt`.

That last one is the finding. `Debug.toString` was **already dead in every
program the corpus has** — it is dev-only, no case calls it, and the linker had
been dropping it all along. The only place it was reachable was the REPL, and
there only because `replRoots` named it in order to reach a kernel module
(§G45.3). So the deletion cost nothing and the flag day's whole content was the
two things it was holding up by existing: a name in `Debug`'s interface, and a
root that was standing in for an edge.

`harness/wire/COVERAGE.txt` puts a number on how small the binding was: the
corpus's Core holds **one** `global` node fewer than it did, which is
`toString`'s whole body — `Gren.Kernel.Debug.toString`, a kernel reference and
nothing around it.

The fork's own suite is 299 examples, unchanged: no Haskell test names
`replRoots` or `Debug.toString`.

### G45.6 · What is left

- **`Debug.log : Inspect a => String -> a -> a`**, which is what would let the
  walker go and what C13's `debug_log` wants (§G45.2). The cost is a
  `Debug.log` you cannot put on a function or an instance-less abstract type.
- **The REPL prints with the walker**, so R5 is not what a REPL session shows.
  D69 says there is no REPL, which makes this an inherited surface rather than
  a Geng one, and `harness/repl.py` gates it either way. *Sharper since
  2026-09-12: a `Char` is a codepoint, so the walker cannot tell one from an
  `Int` and `'x'` prints as `120 : Char` (D159, `m1b-str.md` §T12.2). The
  dev-mode `String` box was what made that difference visible and it is not
  coming back, so this bullet is now the fix for a wrong answer and not only for
  an unpinned format.*
- **An incomplete `case` renders its value with the walker.** `ffi.md`'s
  `GENG_CRASH` and `portable-core.md`'s crash path carry a message and not a
  value, so this is a JS-only behaviour that the other backends will have to
  either reproduce or drop.
- S10's `corpus/reject/debug-in-package` and `corpus/accept/debug-log-barrier`
  are still unwritten. Neither is this flag day's — the first is S8's
  package-rejection half and the second is the barrier — but `Debug` now has
  exactly the two names those cases would exercise.

---

## G46 · D158 · `Debug.log` renders in Gren — **DONE, 2026-09-12**

**D158: `Debug.log : Inspect a => String -> a -> a`.** The kernel is handed the
finished line rather than the value:

```gren
log : Inspect a => String -> a -> a
log tag value =
    Gren.Kernel.Debug.log (tag ++ ": " ++ inspect value) value
```

and `_Debug_log__DEBUG` is `console.log(line); return value`, with no call to
anything that walks a value.

§G45.5 registered this as a decision about a signature rather than a cleanup, and
§G45.2 is why it is more than tidiness: `core.md` C13's `debug_log` is a
primitive on **every** backend, and one handed an unrendered value obliges the C
runtime and the BEAM runtime each to carry a tag-walking printer that knows a
`Dict` is a red-black tree. That is the debt D142 paid off on the equality side.
What the logged line says is now `representation.md` R5's, which is the second
half of the same point: the same Gren code produces it everywhere, so it is
pinned rather than per-runtime.

### G46.1 · The constraint compiled, and then misapplied — `Debug` is its own variable form

`core` was the easy half. What the change actually needed was two lines in the
fork, and the way it announced that they were missing is worth recording,
because nothing failed where the mistake was.

With `core` alone changed, a program compiled. It emitted

```js
var d = A2($gren_lang$core$Debug$log, 'a dict', …);
```

against a `Debug$log` that had grown a witness parameter — so the witness slot
took the tag and what came back was a partial application where the `Dict` should
have been. The crash was `TypeError: Cannot read properties of undefined (reading
'left')`, inside `Dict.count`, in the expression that used the logged value
rather than at the log.

**`Can.VarDebug` was the one variable form the elaborator skipped.**
`Type.Resolve.expr` sends `VarLocal`, `VarTopLevel`, `VarForeign` and
`VarOperator` to `constrainedUse`, and its `VarDebug` case was `return ()` —
correct for as long as `Debug` exposed nothing with a context, which was until
this section. `Core.Lower.Expression`'s case was the matching half: a bare
`EGlobal` where `VarForeign` wraps one in `applied`, which is what puts the
witnesses on. Both are now the `VarForeign` shape, one line each.
`Debug.todo : String -> a` reaches the same path and finds no context, which is
the right answer for it and needed no case of its own.

The lesson is the one §G45.3 and D142's item keep teaching from the other
direction: a form that is skipped because it *cannot* be constrained records an
assumption, and nothing re-reads it the day the assumption changes. The
elaborator's other special forms — `VarCtor`, `VarKernel`, `VarPrim` — still skip,
and each for a reason that is true today.

### G46.2 · What it does not delete, and the register said it would

The registered item said constraining `log` "would let `_Debug_toAnsiString` be
deleted". It does not. It removes **one of that function's three callers**; the
other two are `_Debug_crash` case 9, which renders whatever an incomplete `case`
was handed, and the REPL, which prints an entry of any type. Neither has a type
a class could be dispatched on at the point it prints, so both still want the
untyped walker and Geng still has two printers.

What changes is which of them is *specified*. `Debug.log` was the one caller
reachable from ordinary user code in a build that is meant to work; the two left
are a crash path and a development shell. `portable-core.md` P1's "a backend
should need no walker" is now true of everything a backend has to implement:
`debug_log` takes a `String`.

### G46.3 · The evidence is one value printed twice, by both printers

`harness/repl/effects` gained a line, and it is the whole of this section in two
lines of output:

```
> logged: Dict { "a" = 1 }
Dict.fromArray [{ key = "a", value = 1 }] : Dict.Dict String Int
```

The logged half is `inspect`'s, because `Debug.log` renders in Gren now. The echo
below it is the walker's, because that is the REPL printing a value of any type.
One `Dict`, two formats, one of them pinned — and the session's `divergence.txt`
says so, since stock prints its walker's format for both.

### G46.4 · What it costs

`corpus/reject/debug-log-at-a-function`: a function has no `Inspect` instance and
can have none, so the one tool whose purpose is being sprinkled anywhere can no
longer be sprinkled on a function. The other three shapes of the same rejection
are a `Task`, a `Json.Encode.Value` (§G44.2's registered gap) and an abstract
type whose author wrote no instance. Stock accepts all four, which is why the
case is flagged `"requires": ["classes"]` rather than left to reject there.

The message is `NO INSTANCE` and it is the one §G39 wrote for `Eq` at a function,
down to "A function has no structure to compare" — which is true of `Eq` and is
the wrong verb for `inspect`. It is recorded as it is; a class-specific sentence
there is `Reporting/` work and is registered, not smuggled in here.

### G46.5 · `debug_log` the primitive is still unproduced, and that is C13's order

§G45.2 said "nothing produces `DebugLog`", and nothing does. `Debug.log` still
lowers as an `EGlobal` to `core`'s binding over the kernel, and the reason to
leave it there is not this section's convenience:
`Generate.CoreJS.Prim.prim` has cases for the integer, float and conversion
primitives and an `error` for everything else — "no JavaScript for … yet
(docs/m1b-int.md §I8)" — so `str_*`, `arr_*`, `task_*` and `debug_log` are all
still reached through the kernel splicer. Producing `DebugLog` alone would make
`Debug.log` the first non-arithmetic primitive to exist in Core, ahead of the
strings and tasks that outrank it.

So what D158 does for C13 is make the primitive **answerable**: whenever a
backend produces it, its first argument is a `String` and printing it is a
`console.log`. It does not answer it.

### G46.6 · What it cost, what it measured, and one thing the corpus cannot hold

**What it cost is one line of `deps.sha256`** — `gren-lang-core.Debug`, which
grew an import, a constraint and a rendering — and **every `link/*.txt` stayed
byte-identical**. That is the same shape §G45.5 measured when `Debug.toString`
was deleted, and it says the same thing from the other side: `Debug` is dev-only,
so nothing the corpus links reaches it and no program the corpus runs pays for
this. The fork's own suite is 371 examples and none of them moved; `run.py` is
355 case-runs with the new rejection in it; `fmt.py` still changes no Core; and
`repl.py`'s twenty comparisons are twenty known divergences, one of which now has
the log line in it.

`wire.py`'s census is where the change is visible as a number, and it is the
smallest possible one: **one more `wit_lam`** — 161 to 162 — because `core`'s
`Debug` module now has a witness parameter, with the four `var`s, two `global`s,
one `lit`, one `access`, one `lam` and four `app`s that
`(tag ++ ": " ++ inspect value)` compiles to. A constraint on a `core` function
costs one witness lambda in the module that declares it and nothing anywhere the
function is not used.

**The log order in a `let` is C6's, not S8's, and stock differs on purpose.**
Two logs in one `let`:

```gren
zebra = Debug.log "first in source" 1
apple = Debug.log "second in source" 2
```

print in source order on stock and in the order `apple`, `zebra` on the fork.
That is not the missing barrier: `core.md` C6 sorts a binding group by name and
its own paragraph on `Debug.log` says this in advance — "reordering bindings
reorders the logs in them … it forbids a *pass* from moving a `debug_log`, and
the lowering is not a pass". Measured here because it is the first time anyone
ran it, and recorded because the next person to read S8 will wonder.

It does mean S10's `accept/debug-log-barrier` has to be written about a **loop**,
which is what S10 says, and not about two sibling bindings, which would be
testing C6 and failing.

**And that case cannot live in the accept corpus at all.** `run.py --optimize`
compiles every accept case with `--optimize`, and `--optimize` refuses a `Debug`
reference outright — `DEBUG REMNANTS`, before any code is emitted. So an accept
case containing `Debug.log` turns the `--optimize` run red however green the
ordinary one is. The obligation needs either a `case.json` key for a dev-only
case or a gate of its own; registered, because inventing the key inside this
section would be the same mistake as guessing at the signature inside §G45's
flag day.

## G47 · The class register, closed out before the M2 review — **2026-09-13**

An audit of `open-items.md` ahead of the pre-M2 review listed the class-work
items that were small enough to finish rather than carry into the review.
This section is those items. Each one gets a result or a recorded
recommendation; none is left as an open question. The audit also found
entries that were done but never ticked, and those are ticked in the register
with a note, not written up here.

### G47.1 · D166 · §0's ambiguity error exists

> **D166: a constraint at a type variable that no signature names, and that
> §0's rule cannot default, is reported as `AMBIGUOUS TYPE`. The report names the
> variable and the class. A constraint at a rigid variable, which is one an
> annotation wrote, keeps `UNCONSTRAINED TYPE VARIABLE` and its advice to write
> the context.**

Both errors used to be `UNCONSTRAINED TYPE VARIABLE` (§G28.5, §G33.2), whose fix
is "write `Inspect b =>` in the signature of the definition this is in". That
fix works for `rigid : a -> String` and makes no sense for `inspect []`: the
array's element type appears in no signature, so there is nowhere to write it.
`Type.Resolve.refuse` already separated the two cases, rigid and not. The
change is to report the non-rigid one as §0 says:

- **A value with a quantifier and no default** — `empty = Set.fromArray []`.
  D137 says a value's context is not inferred, so the `Ord` it needs belongs to
  nobody.
- **A variable no definition's type mentions**, which is not rigid and has no
  default — `inspect []`, §0's own example.

The message says nothing decides the type, that an instance is picked by type,
that only a numeric variable takes a default and nothing here makes this one
numeric, and that giving the value a type (a signature on the definition or on
a `let`) settles it. `corpus/reject/ambiguous-type` holds both programs, plus
a rigid one that keeps the old error, so the case covers the line between them.

### G47.2 · `NO INSTANCE` at a function says what the class does

§G46.4 registered that the sentence for a function type, "a function has no
structure to compare", was written for `Eq` and was being printed for
`Inspect`. The clause now depends on the class: `Eq` and `Ord` *compare*,
`Inspect` *shows*, and any other class gets "there is no `instance C` for a
function, and there cannot be one", with no verb it doesn't have.
`reject/debug-log-at-a-function`'s recording moves by those words and nothing
else.

### G47.3 · A function inside a record field is named by its field

`classes.md` §7: "A record with a function field derives none of the three
classes, and the error names the field." The error named the constructor
argument (`argument 1`) and stopped there. `Canonicalize.Derive.field` and
`inspectField` now carry the path of record fields they walked, so the report
reads "holds a function in the field `run` of argument 1". A nested record
gives a dotted path. `corpus/reject/derive-function-field` is the §7 case, and
§7's bullet is now written in the corpus.

The other half §G42.5 mentioned stays as §G37 left it. A transparent type with
a function field derives nothing and has nobody to report that to, so what
says so is a missing instance at the point someone uses one. `eq-on-a-function`
already is that case.

### G47.4 · `core`'s instance heads are formatted by a gate

§G41.5: the only `instance (Eq k, Eq v) => …` in the tree is in `core`, and
`harness/fmt.py` did not read `core`. It reads `core/src` now as a fourth tree,
and runs the three source-level checks on it: it parses, `--check` agrees with
formatting, and a second format changes nothing. It has no golden to compare
Core against. All 40 modules pass, most of them change under formatting, and the
multi-constraint head is formatted, idempotently.

### G47.5 · What `Ord` costs at runtime, measured

`bench/ord-cost`, five programs over 20,000 values. The same sources are built
three ways:
- **stock**: against published `core` 7.4.2.
- **plain**: the fork with no passes.
- **spec**: the fork with `specialize,case,tailcall`.

Each row is the cost of one round, read as the difference between a run of 1
round and a run of 1,001 (§T20.2's method). Every checksum is identical across
the three builds.

| per round, 20,000 values | stock | fork, plain | fork, spec |
|---|---|---|---|
| `Array.sort` of `Int`s | 2.40 ms | 3.39 ms (1.41×) | 3.34 ms (1.39×) |
| `Array.sortBy .key` | 2.88 ms | 5.43 ms (1.89×) | 4.11 ms (1.43×) |
| the same, decorated by hand | 5.66 ms | 4.21 ms (0.74×) | 4.25 ms (0.75×) |
| a loop of `<` at `Int` | 0.10 ms | 0.58 ms (5.54×) | 0.13 ms (1.26×) |
| `Dict.set` then `Dict.get`, `Int` keys | 11.8 ms | 28.2 ms (2.39×) | 12.5 ms (1.06×) |

Three readings:

1. **The specializer is most of the answer.** With witnesses erased, `<` costs
   1.26× stock and a `Dict` 1.06×. Without it, 5.5× and 2.4×.
2. **Sorting is the constant that stays.** `sortWith compare` in Gren is 1.4×
   the kernel's structural sort whether or not the witness is gone, because
   the cost is the merge loop, not the dispatch.
3. **`sortBy`'s two keys per comparison cost nothing measurable once
   specialized.** Decorating by hand, one key per element, is 4.25 ms against
   4.11 ms: the allocation per element costs as much as the second key saves
   when the key is a field access. So `Array.sortBy` stays as it is. The
   asymptotic difference §G29.8 named is real and, at this key, too small to
   see. A key function that does real work would change that, and this bench
   can be edited to ask.

### G47.6 · R1's bundle size, measured again with `core` rewritten

§G27.5 measured five cases before `core` had constrained signatures. This is
every accept case the fork runs (60), with each pipeline, in dev and
`--optimize`:

| over 60 programs | no passes | `specialize` | all three passes |
|---|---|---|---|
| bytes, dev | 8,573,553 | 8,554,103 (−0.23%) | 8,644,194 (+0.82%) |
| gzip, dev | 2,030,261 | 2,032,267 (+0.10%) | 2,065,597 (+1.74%) |
| bytes, `--optimize` | 8,429,422 | 8,411,427 (−0.21%) | 8,498,191 (+0.82%) |

- **Specialization:** 49 of the 60 programs got smaller and 11 bigger. The
  range is −2.9% (`append-class`) to +2.3% (`eq-at-a-primitive`).
- **All three passes:** the median program grows 0.9% and the largest growth
  is 4.9%. That growth is decision trees and join points, not copies.

R1's risk, "monomorphizing everywhere is unmeasured until M1b ships", is
measured, and it is small. `open-items.md` ticks it.

### G47.7 · Which pipeline ships: a recommendation, not a decision

The passes are off unless `GENG_CORE_PASSES` asks for them (`Core/Pass.hs`),
so a default `geng make` passes witnesses at runtime. §G47.5 says what that
costs: up to 5.5× on the shapes that dominate real programs. §G47.6 says what
turning specialization on costs in bundle size: nothing measurable. **The
recommendation is that `specialize` is on by default, and `case` and `tailcall`
with it**, since all five `geng-*` targets are green with them on.

It is written down rather than done for two reasons:
- **It changes what the gates test.** `geng-hs` is currently the no-pass
  pipeline, and `core-golden` pins pre-pass Core (D41). If the default flips,
  what `geng-hs` means has to be redefined, and so does which target is the
  "without" half of C12's with-and-without obligation.
- **D41 says the passes become a separate Geng program at M2.** Deciding the
  Haskell pipeline's default is a decision about the thing M2 replaces, and M2
  is the next milestone.

Both belong in the review.

### G47.8 · Two items that are decisions for the review, and one that was already decided

- **`Inspect.arg` and a leading `-`** turned out to be decided already.
  `representation.md` R5's bullet "A negative number as a constructor argument
  is not parenthesized" says it is deliberate and says why. Ryu's `-infinity`
  falls under the same rule: `inspect (Just (-1 / 0))` is `Just -infinity`.
  The register entry is closed against R5.
- **`abs -0.0`** is not a small change. The IEEE answer is `0.0`, but
  `Math.abs` is one generic function over `(Num a, Ord a)`, and without a
  literal zero at `Num a` (the D149 hole) no formula gets `-0.0` right without
  breaking something else: `minInt`, the unsigned types, or `-infinity`. Each
  formula was worked through by hand here; none was built. Answering it means `abs` becomes a method with `f64_abs` at
  `Float` (D145's option), or `Num` gains `fromInt` (D149's). It stays
  registered, with that finding attached.

## G48 · Two decisions from the pre-M2 review's first questions — **2026-09-13**

§G47 left three questions for the reviewer. They were answered the same day.
This section records two; the third, module names, is `m1b-str.md` §T25 (D171).

### G48.1 · D169 · The Core→Core passes are on by default

> **D169: `geng make` runs all three Core→Core passes (`specialize`, `case`,
> `tailcall`) unless `GENG_CORE_PASSES` says otherwise. `GENG_CORE_PASSES=none`
> turns them off, and an explicit list still picks any subset.**

§G47.5 and §G47.6 are the argument. Without specialization a class method is
a witness projection at run time, which makes a `<` loop 5.5× stock and a
`Dict` 2.4×. With it, 1.26× and 1.06×, and total bundle size moves by −0.2%.
C4 still says the passes are optional, and C12 still asks that a program
answer the same with and without them, so the harness keeps both halves:

| target | before D169 | after |
|---|---|---|
| `geng-hs` | no passes | the default: all three |
| `geng-hs-passes` → `geng-hs-nopasses` | all three | `GENG_CORE_PASSES=none` |
| `geng-hs-spec` | `specialize` + strict | unchanged |
| `geng-hs-wire` | no passes, through the wire | all three, through the wire |

§G47.7 gave two reasons it wasn't flipped then. The first, that it redefines
what `geng-hs` tests, is answered by the rename: the pair tests what it
tested before, from the other side. The second, that D41 moves the passes to a
Geng program at M2, is a reason the M2 port inherits a default rather than a
reason against having one.

**The front end is built with the passes too.** `build_front_end.sh` compiles
`app` with the fork's own `gren`, so the default applies to the tool. The
bundle is 1,653,470 B before and 1,671,579 B after (+1.1%), and `geng fmt
--check` on the 244 KB `MakeRenderBox.gren` takes 0.76–0.86 s against
0.86–0.88 s (§T22.4), three runs each.

`harness/core-golden.py` pins **pre-pass** Core (D41's golden) and does not move.

### G48.2 · D170 · D149 is closed by `fromInt`, and `abs` stays one function

> **D170: `Num` gains `fromInt : Int -> a`, and a numeric literal at a type
> variable the solver cannot close is elaborated as `fromInt` applied through
> the witness. `Math.abs` stays a generic function, written against it as
> `if n <= fromInt 0 then fromInt 0 - n else n`, which gives the IEEE
> `abs -0.0 == 0.0`. A negative NaN keeps its sign bit, where IEEE's `fabs`
> clears it, and that is accepted and documented.**

The comparison was between D149's two ways out, together with `abs` as a
method:

| | D149 closed by | `abs` | IEEE `abs` | a user's generic literal |
|---|---|---|---|---|
| **chosen: `fromInt` only** | `fromInt` | one generic body | all but a NaN's sign bit | works |
| `fromInt` + `abs` as a method | `fromInt` | a method with `f64_abs` | exactly | works |
| refuse + `abs` as a method | refusing the literal | a method (forced) | exactly | compile error |

Refusing the literal would make every generic numeric helper a user writes a
compile error, so `fromInt` was needed either way. Making `abs` a method as
well would get the NaN sign bit right. It would also move `abs` from `Math`
into `Basics` and every program's namespace, and turn one body into six.
**The NaN sign bit is visible only through `Float.toBits`/`Float32.toBits`**,
which is not enough to justify that now. If it ever is, making `abs` a method
is an addition and can be done later.

This decides the design, not the implementation. What `fromInt` needs, from
§G47's discussion, and so the order its survey starts in:

1. **Elaboration.** `Type.Resolve` inserts nothing for a literal today. A
   literal at a rigid variable, or at one generalization leaves open, has to
   become `fromInt n` projected from the witness, and the specializer has to
   fold `fromInt` at a known type back into the literal, or unspecialized code
   pays a call per literal.
2. **Range.** `fromInt` takes a 32-bit `Int`, so a literal outside `Int`'s range
   at a type variable (`3000000000` in a `Num a =>` body) is a compile error.
   The function has to work at `Int` too, which makes that a rule and not a
   limitation.
3. **A negative literal at an unsigned type.** At a known type D63 refuses it
   at compile time. Through `fromInt` it happens at run time, and each unsigned
   instance's body decides wrap or crash. Wrapping matches `UInt32.fromIntWrap`
   and A6.
4. **`Fractional`** needs `fromFloat : Float -> a` for `1.5` at a
   `Fractional a` variable, which is the same hole.
5. **D157** made the monomorphism restriction the answer for the inferred case
   *because* `Num` had no `fromInt`. With one, it becomes a choice again, and
   the survey should say whether it stays.

`open-items.md`'s D149 entry is where this lands, and it remains the M1b
blocker until built.

## G49 · D170 is built: a literal at a type variable is `fromInt`, and a literal pattern at one is refused — **DONE, 2026-09-13**

§G48.2 decided the design and listed five things the build had to answer. This
section is the build, in that order, plus what the survey found that the list
did not contain: a literal *pattern* has the same hole, and nothing like
`fromInt` can close it. That is D172, below. Question 5 is answered at the end:
D157 stays, and D157 is now what is left of the M1b blocker.

### G49.1 · What the survey measured before any code

A scratch program against the fork at `f56167bc`, built both ways (passes on,
and `GENG_CORE_PASSES=none`). The two answered identically on every row:

| program | answer before D170 | right answer |
|---|---|---|
| `double : Num a => a -> a`, `x + 1`, at `Int64` | `TypeError: Cannot mix BigInt and other types` | `42i64` |
| `isOne : (Eq a, Num a) => a -> Bool`, `x == 1`, at `Int64` | `False` | `True` |
| `half`, `x * 0.1`, at `Float32`, compared with the single `0.1` | `True`, by accident | `True` |
| `Math.abs -0.0` | `-0.0` | `0.0` (D170) |
| `when x is 1 ->` in `Num a => a -> Bool`, at `Int64` | `False` | — |
| `when x is 0 ->` in the same, at `0 / 0` | `True` | — |
| `when x is 0 ->` in `Float -> Bool` | compiler stops: `Generate.CoreJS: a float pattern — the frontend rejects one` | — |
| `x + -1` in `Num a => a -> a`, at `0u32` | `4294967295u32` | the same |

Three readings:

- **The `Float32` row is right for a reason that has nothing to do with the
  literal.** `Float32`'s `*` is `Math.fround` of the product, so the double
  `0.1` gets rounded one step later. The corpus row for `fromFloat` compares
  with `==` directly for that reason.
- **The pattern rows are the finding.** `when x is 0` lowers to `!x` on
  JavaScript, which is true of `0n` and of `NaN` alike, and `when x is 1` to
  `x === 1`, which is false of `1n`. No literal *expression* is involved, so
  `fromInt` does not reach either. §G49.7 is what does.
- **The float-pattern crash is D154's**, not D149's. §I18.2 let a literal
  pattern take its type from the scrutinee so that `42` at an `Int64` would
  work, and `Float` came through the same door into a backend with no float
  pattern. Nothing had written one.

All of these are the fork's. Stock Gren has no sized types to be wrong at, and
its literal pattern is an `Int`, so `when x is 0` at a `Float` is a type error
there.

### G49.2 · Elaboration: the literal is a method use, like `-x`

> **D170, item 1: `Num` has `fromInt : Int -> a` and `Fractional` has
> `fromFloat : Float -> a`. An unsuffixed literal whose solved type is a
> variable is a use of that method at `Int -> a` (or `Float -> a`), resolved
> by `Type.Resolve` like any method use and lowered as the method applied to
> the literal.**

`Type.Resolve.negation` already did this for a piece of syntax with no name:
`-x` is `Basics.negate` at the operand's type. `Type.Resolve.literal` is the
same function for `Can.Int` and `Can.Float`. It does nothing unless the node's
type is a variable once aliases are gone. When it is one, it looks the method up
in `Basics.Num` (or `Basics.Fractional`) and hands it to `methodUse`, so a
rigid variable finds the witness its signature bound, and an unannotated
function has the class attributed to its inferred context exactly as the `+`
beside the literal would. Nothing new can be refused: the literal already put
the class on the variable, so a rigid one without it failed to unify.

`Core.Lower.Expression.literal` reads the answer. A `Projected` use of `fromInt`
or `fromFloat` becomes `app (access .fromInt $w) 1i32`, with the literal at
`Int`. That is what `Core.Lower.Literal.int` gives a variable anyway, and it is
now the argument's type, not a guess. Anything else is the literal as
before.

**A negative literal is one literal** (§I20), so `x + -1` is `fromInt -1` and
not `negate (fromInt 1)`. `Resolve` records the conversion against the
`Negate` node, which is the node the lowering folds.

**The first build turned every `-1` at `Int` into `negate -1`**, and the front
end found it before any test did. At a *known* type, `Resolve.negation` has
always recorded `negate`'s instance against a `Negate` node, and the lowering
ignored it because it folds `-1` into a literal. The first version of
`literal` took whatever use it found on the node as the conversion, so it
applied `negate` to the folded value. The self-hosted front end then looked
for `gren.json` in `scratchpad/claude-1000`, a path built with an index off by
the sign. `literal` now accepts only a projection of `fromInt` or `fromFloat`,
and the comment says why.

That mistake nearly cost more than a rebuild. `build_front_end.sh` compiles
the next `app` with the current one and replaces it. A miscompiled `app` could
not find a project, so it could not build its own fix. It was recovered by
editing the broken bundle: 756 `$i$Num$Int$negate(-N)` calls replaced with
`-N` by one regex. That was enough to drive the fixed backend to a correct
`app`. §G49.10 is what now stops a bad bundle from replacing a good one.

### G49.3 · The fold: specialization turns `fromInt 1` back into `1`

Without passes, every literal under a variable is a call through the witness
at run time, and that is `geng-hs-nopasses`'s half of C12. With them, the
call has to disappear, or specialization would copy `double` per instance and
keep a function call per literal in every copy.

`Core.Pass.Specialize.project` already rewrites `table.method` to `method` once
a witness is a known instance. It now also folds `EApp` of that result to a
single literal argument when the global is a `Basics` instance's `fromInt` or
`fromFloat`. The instance is read off the binding's name,
`$i$Num$Int64$fromInt`. `Canonicalize.Instance.witnessNameOf` makes that name,
nothing written can contain a `$`, and only `core` may declare an instance of a
closed class. `Core.Lower.Literal.converted` gives the literal at that width: a
negative `Int` at an unsigned type wraps through `fromIntegral`, and a
`Float32` rounds through `realToFrac`, matching the instance bodies in
`Basics`.

What `double` compiles to, measured:

```js
var $author$project$Case$double$s3 = function(x) {
	return $gren_lang$core$Basics$$i$Num$Int64$add$(x, 1n);
};
```

and `half` at `Float32` holds `0.10000000149011612`, which is the single. In
`core` the Int64 copy of `powIntegral` below holds `-1n`, where the version
before §G49.6 computed `negate one` with a call.

### G49.4 · Range and a negative literal at an unsigned type (items 2 and 3)

**Item 2 needed no code.** D63's check in `Compile` already read a literal at
a variable against `Int`'s range, because D149's lowering took the `Int` case.
The reason is different now, and `outOfRange`'s comment says the new one:
`fromInt` takes an `Int`. `3000000000` in a `Num a =>` body is refused, and so
it should be at `Int` too.

**Item 3 is the instance bodies.** `fromInt` at `UInt32` is `i32_as_u32` and at
`UInt64` is `i64_as_u64 (i32_to_i64 n)`. Both wrap, which is A6's rule and
what `UInt32.fromIntWrap` does, rather than saturating as `UInt32.fromInt`
does. At a known unsigned type `-1` is still a compile error. Under a variable
it is `4294967295u32` and `18446744073709551615u64`, and those are corpus rows.
`Float` is `i32_to_f64`, `Float32` is `f64_to_f32` of that, and `Int64` is
`i32_to_i64`. Every primitive already existed, and each is declared again in
`Basics` under a private name, as `f64_to_f32` already was, because `Basics`
cannot import the modules named after the types.

`16777217` is the row that holds the rounding to its word: `fromInt` at
`Float32` rounds it to `16777216.0f32`, and so does the literal `16777217f32`,
which the lowering narrows at compile time.

### G49.5 · `fromFloat` (item 4)

`Fractional` gains `fromFloat : Float -> a`: identity at `Float`, `f64_to_f32`
at `Float32`. A float literal was already typed `Fractional a` (D149), so the
elaboration is the same function asked about the other class. `isTenth :
(Eq a, Fractional a) => a -> Bool` with `x == 0.1` answers `True` at the
single-precision `0.1`. Before D170 it compared a single with a double.

### G49.6 · `Math.abs`, and `powIntegral`'s three arguments

`Math.abs` is now

```gren
abs n =
    if n <= 0 then
        0 - n

    else
        n
```

`<=` catches `-0.0`, and `0 - -0.0` is `0.0` where `negate -0.0` is `-0.0`
again. At every other input the two spellings agree: `abs minInt` is still
`minInt` (A6), `abs -infinity` is `infinity`, and at an unsigned type only `0`
is `<= 0`. A `NaN` fails the comparison and comes back as it went in, sign bit
and all, which is what D170 accepted. The corpus has `isNaN (abs nan)` and not
the sign bit, because A1 leaves a `NaN`'s bit pattern to the host
(`accept/float-bits` says so).

**`powIntegral` took `0`, `1` and `2` as arguments**, and its doc comment said
that was "D149 showing through": a `1` in a body over `a` was the JavaScript
`1` at every member. Each of the four instances passed its own constants. They
are literals in the body now, and the comment says they are `fromInt`. The
specialized copies hold the same constants the instances used to pass. This is
the only D149 workaround in `core`: the other five places that cite D149
(`Int64`'s and `UInt32`'s bounds, `Inspect.isNegativeZero32`) are literals at
a known type, which is D149 working as designed.

### G49.7 · D172 · A number in a pattern needs an integer type

> **D172: a literal pattern whose type is a variable, or `Float` or `Float32`,
> is a compile error. Its type has to be `Int`, `Int64`, `UInt32` or `UInt64`
> once the solve is finished.**

`fromInt` cannot reach a pattern. A pattern is matched by the backend's own
comparison against a constant, and the constant's width was picked when it was
lowered. Matching through the witness would need `Eq a` (`Num` does not entail
it, D146) and a `when` that becomes a chain of `==` at a variable type. Core
has no guard to express that, and neither does Gren.

So there were two choices for an unannotated function whose pattern is
generic, like `gren-format-lib`'s

```gren
hexDigit d =
    when d is
        0 ->
            "0"
```

- **Refuse it**, and ask for the annotation. This is what was built.
- **Pin it**: do not generalize a variable a literal pattern constrains, so
  the use site fixes it and §0 defaults what nothing fixes. That is D157's
  rule applied to functions as well as values, and it would compile
  `hexDigit` unchanged.

Refusing was chosen because it can be undone and pinning cannot. A program
the refusal rejects compiles unchanged if pinning is added later. A program
that pinning accepts would break if the rule were later reversed. And
pinning would use `Type.Solve.generalize`'s hook, which D157 still has to
build.

**What it costs, measured.** Everything the fork builds (`core`, `node`, the
front end, `compiler-common`, `compiler-node` and `gren-format-lib`) plus the
corpus has **one** such pattern, `hexDigit` above. It is inside
`LiteralFormat.intToHex`, and it now carries `hexDigit : Int -> String` and a
comment. A rigid variable is refused with the same message. At a float type
the message says `==`, `round` or `truncate`. That replaces a crash, and it is
what stock does with a type error.

**Where it is checked.** `Type.CLiteral` gained a `LiteralSite`, `InPattern`
or `InExpression`, and `Compile.checkLiteral` reads it beside D63's range
check. That is the only place a pattern literal's resolved type exists, since
a pattern has no node id (§N9). One case the check can misjudge: a
value binding whose pattern variable `Type.Resolve` closes later under D137
(`f = \x -> when x is 0 -> …`, unannotated). The solver still reports a
variable there, and the check refuses it. D157 makes the solver close that
variable itself, so the case goes away with it. *It did (§G50.3).*

`corpus/reject/literal-pattern-at-a-type-variable` has both shapes, annotated
and inferred. `corpus/reject/literal-pattern-at-a-float` has `Float` and
`Float32`.

### G49.8 · Question 5: D157 stays

§G48.2 asked whether D157 is still wanted once `Num` has `fromInt`. Its reason
had been "`Num` has no `fromInt` method: the alternative on offer is not a
polymorphic literal, it is a literal whose representation is a guess"
(`classes.md` §0.3). That sentence has expired, and the rule stays for the
reason D137 gave the open half: **a value that takes a witness is a
function.** `let one = 1` generalized to `Num a => a` would have to become `\$w
-> $w.fromInt 1`, recomputed at every use and shown as `<function>`. That is the
recipe-instead-of-a-set that §0 refuses for `Set.fromArray [3, 1, 2]`.

And D170 does not make D157 unnecessary. Measured on the new compiler:

- `accept/constrained-binding-monomorphic` still throws `TypeError: Cannot
  mix BigInt and other types` on both pipelines. `let one = 1` generalizes,
  the literal's variable belongs to a value, `Resolve.refuse` closes it at
  `Int` under D137, and the use at `UInt64` gets the JavaScript `1`.
- `plusOne : Num a => a -> a` written as `let one = 1 in x + one` throws the
  same error at `Int64`. The rigid variable is fine, but `one` generalizes
  over a variable of its own, so it never uses the witness.

So **the M1b blocker is D157 now**. The literal written directly under a
signature is closed, and the literal that reaches a use through an
unannotated value is not. D157's two cases are written and skipped, and
`classes.md` §0.3 says where it goes in the solver.

### G49.9 · A local constrained definition is reachable now

*Specialized since D357 (§G55), 2026-09-18, and `accept/literal-at-a-type-variable`
has the local-function row this section says it left out.*

`open-items.md` registered in §G27.6 that `Specialize` indexes only top-level
bindings, so a `let`-bound constrained function keeps its witness lambda, and
added "nothing in the corpus or in `core` writes one". D170 makes one easier to
write without meaning to. A local helper that says `0` in an otherwise
unconstrained body used to be lowered at `Int` and take no witness. Now its
context is inferred and it takes one. In the front end, `node`'s
`FileSystem.accessPermissionsToInt` has
`numberFor num a = if … then num else 0`, which now takes `$w2` and calls
`$w2.fromInt(0)` at run time. That is the one new witness lambda in a 1.67 MB
bundle. The only other unfolded `fromInt` calls, six of them, are in
`gren-format-lib`'s `anyLaterSiblingStartsAtOrBefore`, a local function that
already took a witness for its `+` and `>=`. Every one is correct.

This is also why `accept/literal-at-a-type-variable` has no row for a local
function. `geng-hs-spec` runs with `GENG_SPECIALIZE_STRICT=1`, and a local
witness lambda fails it: the same program with the literal replaced by `y + y`
and an annotation fails in the same way, so the failure is §G27.6's and not
D170's. The register entry now carries the measurement.

### G49.10 · The front end refuses to replace itself with a bundle that cannot build it

§G49.2's lesson, made mechanical: `build_front_end.sh` now builds the new `app`,
has **the new one** build `Main` again from the same cache, and replaces the
old bundle only if the two outputs are byte-identical. The rebuild is a
driver running over cached artifacts, so it is fast, and it is the check that
would have failed: the broken bundle could not find `gren.json`. The replaced
bundle is kept as `app.prev`. Measured: the whole script, with the check, takes
6.3 s when the backend has not changed. Handed the broken bundle from §G49.2,
the check's build exits 1 and `app` is left alone.

### G49.11 · What it cost and what the gates say

- **Size.** The front-end bundle is 1,672,526 B, against §G48.1's 1,671,579 B
  (+947 B, +0.06%). That covers `fromInt` and `fromFloat` in every `Num` and
  `Fractional` table, the conversion primitives, the one new witness lambda,
  and `hexDigit`'s annotation. A program's linked set grows by one to three
  bindings and one table field: `closed-class-constraint` went from 206
  bindings to 209.
- `harness/run.py`: **445 case-runs, 15 known divergences, no failures, 61
  skips**. That is §T25.1's 430 plus the three new cases on five targets, all
  skipped on stock. Every accept case answers the same with and without the
  passes.
- `harness/core-golden.py`: 65 items after `--update`. Eight moved and one is
  new. `inferred-constraint`'s own Core now has `app (access .fromInt $w)
  1i32`, because its helper is unannotated and generic. Six others moved only
  in the linked set's counts, and `deps.sha256` moved for `Basics`, `Math`,
  `Crypto` and `node`'s `FileSystem`, the four modules whose Core D170 changes.
  `accept/literal-at-a-type-variable` is new.
- `harness/fmt.py`: 174 sources, and formatting changed no Core.
- `harness/repl.py`: twenty known divergences, unmoved.
- `harness/wire.py`: nothing refused, 131 distinct modules. `COVERAGE.txt`
  and `SIZES.txt` move by the new case's module and by the `app`, `access` and
  `lit` nodes that a `fromInt` is.
- `harness/cache.py`: 64 checked, 0 failed. `harness/spike.py`: 7 of 7.
- `devbox run test` in the fork: 371 examples, 0 failures.

**The expected output was checked, not just copied.** Each of
`accept/literal-at-a-type-variable`'s thirty rows is what A6, A10 and IEEE say.
The file was written from the run only after every row matched that: the
wraps at `UInt32` and `UInt64`, `16777217` rounding to the even `16777216` at
`Float32`, and `abs -0.0` at both widths. The same shapes on the compiler before
D170 are §G49.1's table: a `TypeError` at the first `Int64` row, and `False`
where this file says `True`.

## G50 · D157 is built: an unannotated value does not generalize a constrained variable — **DONE, 2026-09-13**

§G49.8 answered D170's fifth question: D157 stays. It was also what was left of
the M1b blocker. This is the build. The rule is `classes.md` §0.3's, unchanged,
and so is where it goes. What the build found is §G50.2.

### G50.1 · `CRestrict`, and one branch in `generalize`

`Type.Constrain.Expression.constrainDef` wraps the `CLet` of a `Can.Def` with no
argument patterns in a new constraint, `CRestrict`. `Type.Solve` solves the
`CLet` inside as it always did, through a `solveLet` that now takes a flag, and
passes the flag to `generalize`. In a restricted pop, a young variable whose
content is `FlexSuper` gets `youngRank - 1` and goes into that rank's pool, not
`noRank`. That is the branch just above it, for a variable that was never young,
applied to one more kind of variable. So it stays unifiable, a use site
pins it, and whatever encloses the definition gets it. If that is a function,
the function generalizes it and infers the context, and the literal becomes
`fromInt` through the function's witness (D170). If it is the top level, §G50.2
closes it.

**A new constructor, not a field on `CLet`**, because `CLet` is built at more
than a dozen sites and one of them wants the flag. `Can.TypedDef` is untouched: an
annotation says what it generalizes. So is a recursive group, because Gren
refuses a value that refers to itself and a function has arguments. Only the
closed classes are here. An open class never reaches the unifier (D130), and
its half of the rule has been `Type.Resolve`'s since D137.

*Corrected 2026-11-21 (review-2026-11-21 T1):* "a function has arguments"
is false of a lambda-valued definition, `count = \x -> … count (x - 1) …`,
and a destructuring, `{ a, b } = { a = 1, b = 2 }`, has no argument
patterns either. Both generalized a constrained variable, every use checked
against its own copy, and `Type.Resolve` closed the definition to the
default, so Core applied an `Int -> Int` to a `Float`. `constrainDestruct`'s
`CLet` is now wrapped in `CRestrict`, and so is a recursive group's when any
unannotated member has no argument patterns (`recDefsWith`).
`corpus/reject/recursive-value-at-two-types` and
`destructured-value-at-two-types` are refused.

### G50.2 · The finding: `defaultStuck` skipped every top-level variable

The first build answered eleven of `accept/constrained-binding-monomorphic`'s
twelve rows. The twelfth was `nothing pins it = 1.0`, where the case says `1`.

`defaultStuck` marked every variable the module's environment reaches and
defaulted only the rest. Its reason was that a variable a top-level type
contains belongs to that definition. For a generalized one that is still true,
and the `noRank` test says so by itself. D157 adds a new kind of variable: a
top-level value's, kept monomorphic, which no use pinned. `loose = 1` is one.
Skipped here, it reached `Type.Resolve`'s D137 path, whose `Substitution` is
keyed by variable **name**. `loose`'s variable and `looseFraction`'s are both
called `number`, and the `Float` default for the second closed the first.

`defaultStuck` now sweeps the environment with `sweepVar`. Its comment gives the
reason and the example that failed, and the paragraph that used `let n = 1` as
its example of a generalized local now uses a function.

### G50.3 · What it fixes, measured

On both pipelines:

- `accept/constrained-binding-monomorphic`: all twelve rows, including `let one
  = 1` at `UInt64`, which threw `Cannot mix BigInt and other types` (§G49.8),
  and `isZero (UInt64.fromInt 0)` through a bare record field, which answered
  `False`.
- `plusOne : Num a => a -> a` written as `let one = 1 in x + one`: `42i64` at
  `Int64` and `1.5f32` at `Float32`. It threw at `Int64` after D170. `one` is
  monomorphic in `plusOne`'s `a` now, so its literal is `fromInt` through
  `plusOne`'s witness.
- §G49.7's misjudged shape, `isZero = \x -> when x is 0 -> …` unannotated,
  compiles and answers `True` at `0`. The solver closes its variable at `Int`,
  so D172's check sees a width.

**`reject/binding-used-at-two-widths` is rejected, and the message had to
change.** Elm's `badMath` said "(+) only works with Int and Float values"
whenever an arithmetic operand mismatched, which has been false since D2 for
every pair of numeric types: `UInt64` works with `+`, just not with an `Int`.
`Reporting.Error.Type.badMath` now has a branch for two numeric types that says
the two sides differ. It shows both types, says that a value without an
annotation or arguments has the one type its first use gives it, and names
the conversions. The case records that message for `geng-hs`. It reports
line 31, `atInt`, because the top level is solved in dependency order and
`atUInt64` pinned `one` first.

The feature `constrained-binding-monomorphic` is declared by every `geng-*`
target, so neither case skips on the fork any more.

**`accept/defaulting` asserted the opposite, and it is amended.** Two of its
rows were `zero = 0` and `let n = 1`, unannotated, each used at `Int` and at
`Float` in one expression, under the heading "stays polymorphic". That is the
exemption D157 reverses. §0.3 named this exact cost ("a `zero + 1.5` below it
stops compiling"), and the full corpus run found it on all four fork targets.
The rows are now what §0's sentence about a polymorphic numeric constant was
about: `zero : Num a => a`, written down. After D170 that is one value at both
types, `1/1.5`. Two new rows show D157's answer for the unannotated shapes, one
type each. A third, an annotated local `n : Num a => a` used at both types,
answered `2/1.5` and was dropped. `geng-hs-spec` refuses it, because a local
constrained definition keeps its witness lambda, which is §G27.6's entry again
and not a defaulting question.

### G50.4 · Ryu's six annotations are deleted

`mmShift : UInt64` in both `shortest` functions and `base : Scaled` in all four
scaling functions existed only to stop a binding generalizing, and each had a
comment saying so (§Y13, §Y15.3). All six annotations and their comments are
gone. `base`'s `lastRemoved = 0` is now pinned at `UInt64` by the record's use,
which is the silent `0 === 0n` §Y15.3 measured as a wrong last digit at every
exact tie. What holds it is the two sweeps below, which are what found it.

### G50.5 · What it cost, and what the gates say

**Nothing that builds changed.** The front end rebuilt with D157 is
byte-identical to the one D170 built. No line of `core`, `node`,
`compiler-common`, `compiler-node`, `gren-format-lib` or the front end relied
on a value generalizing a constrained variable. The only code that
mentioned it was Ryu's workaround.

`String.Ryu`'s pre-pass Core did not move either: `core-golden`'s
`deps.sha256`, which hashes every dependency module, is unchanged by deleting
the six annotations. The solver now gives those bindings the types the
annotations used to force.

- `harness/run.py`: **445 case-runs, 15 known divergences, no failures, 53
  skips**. Eight fewer skips than §G49.11, which is D157's two cases on four
  fork targets.
- `harness/core-golden.py`: 66 items after `--update`. The new item is
  `constrained-binding-monomorphic`, pinned for the first time, and
  `defaulting` moved because its source did.
- `harness/fmt.py`: 170 sources parse and format, 4 not parsed as their cases
  say, and formatting changed no Core.
- `harness/repl.py`: twenty known divergences, unmoved.
- `harness/wire.py`: nothing refused, 132 distinct modules.
- `harness/cache.py`: 65 checked, 0 failed. `harness/spike.py`: 7 of 7.
- `devbox run test`: 371 examples, 0 failures.
- `scripts/ryu-erl-sweep.py`: over §Y12.4's 3,401,741 doubles, 0 digit
  differences between Geng, JavaScript and Erlang. That is §Y15's result
  without the annotations.
- `scripts/ryu-f32-sweep.py --shards 16`: 4,278,190,080 singles, 0 failures in
  all five properties, and **8,388,608 ties rounded to even**, which is 2^23
  and §Y15.5's count. That count is the measurement that says `lastRemoved = 0`
  is a `UInt64` without its annotation. §Y15.3's defect showed up as the ties
  going the wrong way.

## G51 · D333: `Eq` and `Ord` at the primitive types are their primitives — **DONE, 2026-09-17**

`warts.md` §7 item 1 (D332). Until now `a < b` at `Int`, with the specializer
on, compiled to `Basics.lt`'s specialization, which called `Ord Int`'s
`compare`, which was `A2(_Utils_compare, a, b)`: a curried call through an `F2`
wrapper to `_Utils_cmp`'s `typeof` dispatch, an `Order` built from its integer
answer, and then that `Order` tested. `m1b-json.md` §O12.6 measured what it
cost a parser and wrote four private helpers around it; `open-items.md`
registered it as "Every `Int` comparison is a kernel call".

**D333.** `Eq` and `Ord` at `Int`, `Float`, `Bool` and `Char` are written over
the primitives, and `Gren/Kernel/Utils.js` is deleted:

| instance | was | is |
|---|---|---|
| `Eq Int` | `Utils.identical` | `i32_eq` |
| `Eq Float` | `Utils.identical`, or both NaN | `f64_eq`, or both NaN (A2 unchanged) |
| `Eq Bool` | `Utils.identical` | a Geng `if` |
| `Eq Char` | `Utils.identical` | `Eq Int` on `toCode` |
| `Ord Int` | `Utils.compare` | `if i32_lt a b then LT else if i32_lt b a then GT else EQ` |
| `Ord Float` | NaN branches, then `Utils.compare` | NaN branches, then the same over `f64_lt` |
| `Ord Bool` | `Utils.compare` | a Geng `if`, `False < True` |
| `Ord Char` | `Utils.compare` | `Ord Int` on `toCode` |
| `Ord Int64`, `UInt32`, `UInt64`, `Float32` | `compareOver lt…` | the same `if` over their `lt`; `compareOver` is deleted |

A `Bool` is a JavaScript boolean here and a constructor tag on every other
backend (the C spike's `REnum`), so it gets an `if` rather than an integer
primitive at a type that is not an integer. `toCode` is `char_to_i32`, the
identity everywhere (C8), so `Char` costs nothing over `Int`.

### G51.1 · The shape D332 named was the wrong one

D332 said to write `Ord Int` as `compareOver ltInt a b`, "the shape `Ord Int64`,
`Ord UInt32` and `Ord UInt64` already have". Built that way, the compiled
instance is `$core$$Basics$compareOver$($core$$Basics$ltInt, a, b)`, and inside
`compareOver` each test is an `A2` through the primitive's `F2` wrapper, because
the primitive is passed as a value and nothing inlines it. Written out, the
instance is two JavaScript `<` and no call. Both were built into worktrees of
`core` and timed against the base in the same rounds (`bench/ord-cost`,
§G47.5's method: one round is the difference between 1 and 1,001 rounds, over
20,000 values; default passes, no `--optimize`; best of five, interleaved;
node 22.23):

| per round | base | `compareOver` | written out |
|---|---|---|---|
| `Array.sort` of `Int`s | 3.41 ms | 4.07 ms | **2.55 ms** |
| `Array.sortBy .key` | 5.48 ms | 6.26 ms | **5.07 ms** |
| the same, decorated by hand | 6.29 ms | 6.57 ms | **5.71 ms** |
| a loop of `<` at `Int` | 0.129 ms | 0.121 ms | **0.072 ms** |
| `Dict.set` then `Dict.get` | 10.84 ms | 10.82 ms | **10.68 ms** |

`compareOver` is *slower* than the kernel call it replaces on every sorting row.
So the four 64-bit and `Float32` instances, which were `compareOver`, are
written out too. That change was not timed at those widths on its own; the one
row below that reaches `Ord UInt64` (Ryu, through `String.fromFloat`) did not
move between the `Int`-only candidate and the final build.

### G51.2 · What it did, measured

The final `core` against the base, the same method, a second session:

| row | base | D333 | |
|---|---|---|---|
| `ord-cost` sort of `Int`s | 3.42 ms | 2.55 ms | 0.75× |
| `ord-cost` `sortBy .key` | 4.94 ms | 4.72 ms | 0.96× |
| `ord-cost` decorated | 5.37 ms | 5.68 ms | 1.06×, noise: the first session had it at 0.91× |
| `ord-cost` `<` loop | 0.132 ms | 0.072 ms | 0.55× |
| `ord-cost` `Dict` | 10.75 ms | 10.57 ms | 0.98× |
| `bench/json/built`, `--optimize`, 20 rounds: `String.fromFloat` of the numbers | 11,508 ms | 9,521 ms | 0.83× |
| the same, encode numbers | 10,898 ms | 8,953 ms | 0.82× |
| the same, encode records | 2,275 ms | 2,091 ms | 0.92× |
| the same, parse numbers / records / text | 309 / 379 / 37 | 311 / 369 / 37 | unmoved |
| `bench/unicode-tables`, whole run: `trim` / `toUpper` / `words` | 71 / 115 / 166 ms | 56 / 86 / 127 ms | 0.79 / 0.75 / 0.77× |

- **The `<` loop is below stock now.** §G47.5 had stock at 0.10 ms a round and
  the fork at 0.13; it is 0.072. That is a stock figure from another session,
  so read it as "no longer behind" rather than as a ratio.
- **Sorting `Int`s is at stock's 2.40** within the noise of two sessions.
- **Float printing got a sixth faster** without anyone touching Ryu: its
  comparisons are `Ord` at `Int` and `UInt64`. It is still D328's problem.
- **JSON parse did not move, as it should not**: `Json.Value` was already
  written over `i32_lt` (§O12.6). With `<` as fast as its helpers, the four
  helpers and `primLt` are deleted and the 93 call sites say `<`, `>`, `<=`
  and `>=`; the parse rows with and without them were 314 / 380 / 36 against
  320 / 387 / 37 on the fast path and within 2% on the Geng parser.
- **The Unicode functions were mostly `Ord Int`**, as `warts.md` §1.5 read
  their profile.

### G51.3 · Step two is not taken

D332's step two — comparison methods on `Ord`, default methods, or a pass
rewriting `lt` at a primitive type, so that no `Order` is built — was to be
taken "only if step one leaves a measured gap". It leaves none: the `<` loop
is below stock, and V8 folds the `Order` the specialized `lt` builds and
immediately tests. A backend that cannot fold it will be the one to measure.

### G51.4 · What left the tree

- `core/src/Gren/Kernel/Utils.js` is deleted, all 64 lines. `_Utils_identical`
  and `_Utils_compare` were its only reachable names (`m1b-extern.md` §H18.4
  listed the rest as dead), and `core` no longer imports it. X3's five kernel
  files are four.
- `Generate.CoreJS.Expression.kernelCall`, which wrote `Utils.identical` as
  `===`, is deleted. The `lt`/`gt`/`le`/`ge` rows and the `_Utils_ap` fold,
  which `warts.md` X6 lists as dead, stay dead; they now name a kernel file that
  does not exist rather than names it does not define.
- The C spike's kernel lost `Utils_identical_i_i`, `_e_e` and `Utils_compare_i_i`
  and gained `geng_prim_i32_eq`, `i32_lt`, `f64_eq` and `f64_lt`. Its finding
  moves two rows from "Core's missing list" to "`EPrim`, which names the
  operation and its width".

Gates: `run.py` 966 case-runs, 835 pass, 33 known divergences, 98 skips, no
failures; `core-golden` updated, and the whole move is `Utils` leaving all 106
links with its `compare` and `identical` rows from `missing`; `fmt` changed no
Core; `spike` 7 of 7; `repl`, `wire`, `cache`, `proto`, `resolve` and `suites`
unmoved.

## G52 · D334: a derived `==` walks its recursive component last — **DONE, 2026-09-17**

`warts.md` §7 item 2 (D332). `type Chain = End | Link { rest : Chain, value :
Int }`, built 10,000 deep and compared with `==` against a copy, raised
`RangeError: Maximum call stack size exceeded` on the fork, where stock 0.6.6
answers at 100,000 because its `_Utils_eq` keeps a stack of its own
(`warts.md` §3). `Link Chain`, with the child as a direct argument, compared
at 100,000.

### G52.1 · The cause D332 gave was not the cause

D332 said the recursion was mutual: "the constructor's derived instance calls
the anonymous record's structural instance, which calls the constructor's", so
the fix was to compare the record's fields inline. They already were.
`Canonicalize.Derive.field` has walked a record component field by field since
§G42, because a record has no type constructor and so no instance to call
(the module's header says so). There is no record witness on this path, so
D332's "measure the witness change too" has nothing to measure; §G38.4's
rebuilt witnesses are `==` at a record *type*, not a derived instance's field.

The cause is the order. The fields are taken alphabetically, `rest` before
`value`, and `conjunction` makes every component but the last a test:

```
eq (Link l) (Link r) = if eq l.rest r.rest then eq l.value r.value else False
```

The recursive call is under an `if`, so it is not a tail call, and
`Core.Pass.TailCall` leaves it a call. `Link Chain` has one component, which
is the answer rather than a test, and that is why it compared at 100,000.

### G52.2 · D334

**A derived `eq` compares the components whose type mentions the type being
derived last**, keeping the order of the rest, at both levels it walks: a
constructor's arguments, and a record argument's fields. `recursiveLast` in
`Canonicalize/Derive.hs` is the whole change. `eq` is a conjunction of pure
tests, so the order they run in cannot be observed, and the recursive one in
tail position is a self tail call that the pass turns into a loop:

```
eq (Link l) (Link r) = if eq l.value r.value then eq l.rest r.rest else False
```

**`compare` keeps §2.2's order**, because the order is the answer: moving
`rest` ahead of `value` would change which component decides. So a derived
`compare` is a loop when the recursive component is the last one §2.2
compares — `{ key : Int, rest : Chain }` — and recurses per level when it is
not. D332 asked for "the same treatment" for `Ord`; it cannot have it without
changing what `compare` answers, and the floor is written to say so.

Three shapes the change does not reach, registered in `classes.md` §2.3.
Recursion through two named types, which is one instance calling another.
Recursion through another type's instance — `Maybe Chain`, `Array Chain` —
which `recursiveLast` moves last too but which is a call to `Maybe`'s or
`Array`'s `eq`, not the instance's own; a generated protobuf message's optional
submessage is this shape, so `open-items.md`'s protobuf depth item stays open
for `==` and is answered by D331's rule rather than by this change. And
a type with two recursive components (`Node Tree Tree`), where one of them is
last and the other is a call — the depth of a balanced tree is its log.

### G52.3 · The floor

D331 made depth a resource the platform owns above a corpus floor. This is the
first floor, written into `classes.md` §2.3: **100,000 deep** for a derived
comparison recursing through one component of the type's own constructor, for
`==` always and for `compare` when that component is §2.2's last.

- `corpus/accept/eq-deep-chain`: `==` and `/=` on the `{ rest, value }` chain
  at 100,000, equal, differing only at the innermost link, and one shorter. It
  has no `requires`, so stock runs it too, and passes.
- `corpus/accept/ord-deep-chain`: `compare` on a `{ key, rest }` chain at
  100,000. It requires `classes`, since stock has no derived `Ord`.
- Both diverge on `geng-hs-nopasses` and `geng-hs-spec`, which leave out the
  tail-call pass, exactly as `array-eq-large` and `json-deep` do.

The emitted `$i$Eq$Chain$eq$` and `$i$Ord$Chain$compare$` are each a
`while (true)` with a `continue` on `rest`.

Gates: `run.py` 978 case-runs, 842 pass, 37 known divergences (the new four
among them), 99 skips, no failures. `core-golden` moved where a derived `eq`
has a component mentioning its own type: `Json.Value`, `Json.Decode`,
`String.Parser.Advanced` among the dependencies, and the two protobuf cases,
whose `Shape` now compares `children : Array Shape` last. `fmt` changed no Core;
`spike`, `repl`, `wire`, `cache`, `proto`, `resolve` and `suites` unmoved.


## G53 · D351: a record's witness is keyed after the copy's types are fixed — **DONE, 2026-09-18**

`compiler-common`'s own suite, ported the same day (`m1b-test.md` §TS8), threw
two exceptions in the full run and none when either module ran alone:
`TypeError: s is not iterable` from `Parse.Pattern`'s tests, and "cannot read
properties of undefined (reading 'col')" from `Parse.Type`'s. The stacks said
what: Pattern's `inspect err` ran `Compiler.Parse.Declaration`'s
`Inspect Error`, and Type's `expectLocatedExpression$s0` compared two `Type_`
values with `Expression_`'s `Eq`.

### G53.1 · The cause

§G38.4 keys a built witness by its type, which determines it, and
`Core.Pass.Specialize` read a copy's body for the keys it asks for with
`substituted`: the witness parameters replaced by the key's witnesses, and the
body's **types left as the generic definition wrote them**. `retype` ran only
in `copy`, after `rewrite` had already renamed the sites. So inside

```
expectLocatedExpression : (Eq a, Inspect a, Inspect e) => Located a -> Result (Array (DeadEnd e)) (Located a) -> Expectation
```

the call to `Expect.equal` at `Located a` built a witness of type
`{ end : Position, start : Position, value : a }` in every copy, and every copy
asked for the same key. One copy of `Expect.equal` was made, the first in key
order, and every caller used it. Two helpers in two test modules, each
constrained at `Located a` with the variable named `a`, were enough. So was
`Run.DeadEnd e` in Pattern's and Declaration's.

It is a wrong answer, not a crash, wherever the instances happen to agree on
representation: `accept/record-witness-per-copy` on the unfixed pass prints
`{ v = 0 }` for `boxed "one"`, `{ v = 99 }` for `boxed 'c'`, and `False` for two
equal `Pair`s compared through `sameBoxed`. That is `geng-hs-spec`, the one
target the unfixed pass was run on.

### G53.2 · D351

**A copy's body is read after its types are fixed.** `instantiated` is
`substituted` followed by `retype` with what the key fixed, and it is both what
`demand` reads for the keys a copy asks for and what `copy` rewrites and emits,
so the two agree by construction. A built witness inside a copy is then keyed
by its concrete type, `{ value : Type_ }` in one and `{ value : Expression_ }`
in the other. Nothing else in the pass changed; `fixed` already computed the
substitution, and `copy` already applied it, one step too late.

### G53.3 · What holds it

- `corpus/accept/record-witness-per-copy`: `boxed` and `boxedTwice` call a
  constrained `shown` at `{ v = x }` for `Int`, `String`, `Char` and a custom
  type, and `sameBoxed` calls `same` at `{ v = x }`. It fails on the unfixed
  compiler on `geng-hs-spec` as quoted above and passes on all five fork
  targets.
- `compiler-common`'s suite, now a gate (`harness/suites.py`), is the program
  that found it.

Gates: in `m1b-test.md` §TS8.6, with the rest of that checkpoint.


## G54 · D353: an applied instance's witness fixes its caller's variables — **DONE, 2026-09-18**

A build of `github.com/blaix/gren-effectful-tests`' example, in the
`vendor/blaix/gren-effectful-tests` fork (`m1b-test.md` §TS10.7), passed type checking and then grew until the kernel
killed it at 52.7 GB resident. It was a loop in `Core.Pass.Specialize`, which
D351 (§G53) opened, and it reached through nothing but the test package:

| Call | Compiler at D351 |
|---|---|
| `Test.fuzz2 int int` | builds, 1.5 s |
| `Test.fuzz2 int (Fuzz.array int)` | builds, 1.5 s |
| `Test.fuzz2 (Fuzz.array int) int` | past a 4 GB cap in 11 s |
| `Test.fuzz2 (Fuzz.maybe int) int` | past a 4 GB cap in 11 s |
| `Test.fuzz (Fuzz.pair (Fuzz.maybe int) int)` | builds, 1.5 s |

The same `fuzz2 (Fuzz.maybe int) int` builds in 7.5 s with `Specialize.hs` as it
was before D351 (fork `2396721e`), and in 3.8 s with D353.

### G54.1 · The cause

`fixed` learns what a key fixes by matching each witness parameter's type
against the type of the witness it was handed. For an instance applied to its
context, `witType` substitutes the context into the instance table's declared
type, and that type is quantified: `$i$Inspect$Maybe` is
`forall a. { inspect : Maybe a -> String }`. `substituteT` respects binding, so
the substitution never reached `a`, `witType` answered
`forall a. { inspect : Maybe a -> String }`, and `matchT` of
`{ inspect : a -> String }` against a `forall` fixes nothing. A copy keyed at
`Inspect (Maybe Int)` kept its variable free.

Before D351 nothing read a copy's types before emitting it, and a free variable
in a copy's type cost only what §G26.1 already registered:
`accept/derive-parameterized`'s copy of `Eq (Box (Box String))` was typed
`forall a. (Box a, Box a -> Bool)`, which is §G29.8's boxed-parameter finding
by another route. D351 made the copy's types the key of every record witness
built in it. So `fuzz2`, keyed at `Inspect (Maybe Int)` and `Inspect Int`,
built `fuzz`'s witness at `{ first : a, second : Int }` with `a` free. `fuzz`'s
own variable is also `a`: its copy fixed `a := { first : a, second : Int }`,
and `instantiated` retypes the whole substituted body, the witness it was
handed included, so the free `a` in that witness was captured and replaced by
the record it stood inside. The trace of the demand set:

```
fuzz              { inspect : { first : a, second : Int } -> String }
fuzzTest          { inspect : { first : { first : a, … }, … } -> String }
validatedFuzzTest   … four levels
fuzzLoop            … eight
runNTimes           … sixteen, then one more per self-call, without end
```

The second parameter never looped because no callee names its variable `b`;
`Fuzz.pair` called directly builds the record in `Main`, where it is concrete.
`depthCap` did not stop it: `depth` counted a built witness as 1 whatever its
type, so the cap §G27.3 keeps for polymorphic recursion never saw the growth.

### G54.2 · D353

**An applied instance's witness type is its declared type with the quantifier
taken off, and a built witness is as deep as its type.** `witType` substitutes
into `unquantified declared`, which is what `discharged` already did for a
copy's own type, so `Inspect (Maybe Int)` is
`{ inspect : Maybe Int -> String }` and a copy keyed at it has `a := Maybe Int`.
`depth (Built t _)` is `typeDepth t`, so a record witness that does grow is left
to the witness path at 16, as §G27.3 promises of any witness. The first half is
the fix; the second holds the next shape like it to a slower program rather
than a machine out of memory. *The second half is replaced by D355 (§G54.4): it
also cut off records that are deep and concrete.*

### G54.3 · What holds it

- `corpus/accept/record-witness-applied-instance`: `paired` and `samePaired` are
  constrained twice and hand a recursive constrained helper a record built from
  both parameters, called at `Maybe Int`, `Array Int` and `Maybe (Array Char)`.
  On the D351 compiler it passed a 4 GB cap in 12 s on `geng-hs-spec`; it
  passes on all five fork targets.
- `core-golden`: `derive-parameterized`'s `$i$Eq$Box$eq$s1` is typed
  `(Box (Box String), Box (Box String) -> Bool)` now, and `deps.sha256`'s rows
  for `core.Array`, `core.Dict` and `core.String.Parser.Advanced` move with the
  copies of their definitions at applied instances, which are typed as
  concretely.
- The example builds and its seven tests pass.

Gates: 10 of 10 in 1,465 s on 2026-09-18, the whole run under a 40 GB memory
cap: run 914 pass, 33 diverge, 115 skip (the new case's five fork targets and
`stock-gren`'s skip), suites 20 of 20, core-golden 129 items with the moves
above, and `harness/wire`'s reports counting the new case's two modules. The
fork's `cabal test` passes.

### G54.4 · D355: a built witness is closed when its type is

D353's depth rule was measured afterwards against every program `suites.py`
builds, 27 of them, with `GENG_SPECIALIZE_STRICT=1`, which only `run.py`'s
`geng-hs-spec` target sets and so only the corpus had been held to.
`compiler-common`'s suite, whose parser tests compare syntax trees nested more
than 16 records deep, gave up on four sites it had specialized before D353
(`Test.Compiler.Parse.Module.expect$s0`, `Expect.equal`, `Expect.equateWith`,
`Expect.testWith`). The program was still right, on the witness path, and no
gate moved, because no corpus case had a record that deep.

**D355: a built witness is closed only if its type has no type variable in it,
and it counts as 1 deep again.** What grew in the D353 loop was a key whose
type held a variable nothing had fixed, which a callee's substitution then
captured. A key with no variable in its type cannot be captured, and it cannot
grow without polymorphic recursion, which `reject/polymorphic-recursion` has the
frontend refuse. A record witness with a variable in its type now waits for its
caller, as one built from a witness parameter always did.

Measured, 2026-09-18:

- The guard alone, `witType` as it was before D353, builds
  `Test.fuzz2 (Fuzz.maybe int) int` in 6.0 s, and the test passes: D355 would
  have stopped the 52.7 GB build by itself.
- `compiler-common` gives up on 5 sites, as on the compiler before D351; every
  other program of the 27 gives up on the same sites as under D353.
- `corpus/accept/record-witness-deep` compares and inspects a record 18 deep. On
  the D353 compiler it fails `geng-hs-spec`, `Case.same` and `Case.results`
  keeping their witnesses; with D355 it passes on all five fork targets.

Gates: 10 of 10 in 1,745 s on 2026-09-18, under a 40 GB cap: run 919 pass, 33
diverge, 116 skip (the new case's five fork targets and `stock-gren`'s skip),
suites 21 of 21, core-golden 130 items with the new case's goldens and nothing
else moved, `harness/wire`'s reports counting its module. `cabal test` passes.

### G54.5 · The same family, looked for

D353 was three faults together: a substitution that stopped at a quantifier, a
type variable captured by a substitution applied to code from elsewhere, and a
bound that did not measure what grew. Each was looked for again.

- **Peak memory and time.** The 27 programs peak at 586 MB (`compiler-common`)
  and none takes a minute to build. None is near a runaway.
- **A quantifier in the way.** `witType`'s other branch, a witness with no
  context, reads the table's type as it is declared; `Appendable (Array a)`,
  the one instance with a parameter and no context, still fixes `t := Array a`.
  What remains is looseness: the copy is typed `Array a -> Array a` with `a`
  free and no `forall` over it. JavaScript does not read it; a typed backend
  would, and it is registered with §G26.1's looseness.
- **Capture.** `instantiated` still retypes the witness expressions it
  substitutes. Since D355 no key holds a type variable, so nothing substituted
  has one to capture.
- **Giving up.** Fourteen of the 27 programs fail strict mode, all through the
  registered gap that a local constrained definition is not specialized
  (§G27.6): `test`'s `escapeUnicodeChars` and `Random.weighted`'s local
  `normalize`, reached by everything that uses `test`, and in suites' own code a
  local `go` or helper. Correct on the witness path. The count per program is in
  `open-items.md`.

### G54.6 · D356: the suites are held to what the specializer gives up on

D353's cost to `compiler-common` passed all ten gates: `GENG_SPECIALIZE_STRICT`
is set only for `geng-hs-spec`, so the corpus was the only thing held to the
pass being complete, and nothing in the corpus was deep enough. The suites are
where the large programs are, and strict mode cannot simply be turned on for
them, since fourteen of their programs give up for the registered reason above
and still have to run.

**D356: the fork writes the reachable bindings that still carry a witness or
type-abstraction node to the file `GENG_SPECIALIZE_REPORT` names, one per line
and sorted, and builds as usual; `harness/suites.py` records each program's
list beside its count and fails on any difference.** A binding the pass newly
gives up on fails, and so does one it no longer gives up on, as a suite that
gains tests does, so the record stays exact. The programs a suite builds first
to run as child processes must have none. The lists are written as the three
local definitions they come from (`TEST_REPORTER`, `TEST_FUZZ`,
`TOML_BETTER`) plus each suite's own. The report is the question
`Generate.checked` asks for strict mode, answered in the same place, after
linking; it is not a second rule.

Measured, 2026-09-18:

- All 21 suites pass with the lists recorded, 66 s.
- Taking a name off `url`'s record fails it ("newly gives up on
  `core:Array.member`"); adding one fails it ("no longer gives up on …");
  a compiler without the switch fails it, since no report is written.
- The D353 compiler with the switch added fails `compiler-common` with
  exactly the four bindings §G54.4 names.

Gates: 10 of 10 in 1,546 s on 2026-09-18, suites 21 of 21 with every list
matching, run 919 pass, 33 diverge, 116 skip, nothing else moved. `cabal test`
passes.

## G55 · D357: a local constrained definition is specialized where it is bound — **DONE, 2026-09-18**

§G27.6 registered that `Core.Pass.Specialize` indexes only top-level bindings,
so a constrained definition bound in a `let` keeps its `EWitLam` and every call
to it its `EWitApp`. §G54.5 measured what that cost: 14 of the 27 programs
`suites.py` builds gave up on 1 to 10 bindings each, every one through a local.
`test`'s reporter has one (`escapeUnicodeChars`'s `isAsciiChar`), `core`'s
`Random.weighted` has one (`normalize`), and so does anything written for stock
Gren with an unannotated helper that generalizes, which §G49.9 said is what
would reach the gap next.

### G55.1 · D357

**A local constrained definition gets one copy per closed witness row, bound in
its own `let` or `letrec` group; each closed application becomes the copy's
name; and the local is dropped once nothing refers to it.** It is the top-level
pass again at the size of one scope, `localize` in `Specialize.hs`:

- **Where the copies go.** Beside the local, in the same group, so whatever the
  local captured is in scope for its copies and nothing is lifted. In a `let`
  the copies take the local's place in the sequence; in a `letrec` they join
  the group, which is how a local that calls itself or a sibling works.
- **Which rows.** A row is closed by the same test as a top-level key
  (`closedRow`: no witness parameter, no type variable in a built witness,
  within `depthCap`), and the rows are read to a fixed point from the scope's
  body and ordinary bindings and then from each copy.
- **When a row is closed.** Inside a generic definition a local's row is often
  the definition's own witness, so `localize` runs twice: over every module's
  expressions before `demand`, and inside `instantiated`, after a copy's
  witnesses and types are fixed. `instantiated` is what both `demand` and
  `copy` read, so they still agree by construction, and what a local's copy
  calls at the top level, `Basics.le` at `Ord Int` for `isAsciiChar`, is a site
  `demand` sees like any other.
- **Names.** `go$s0`, `go$s1`: the local's name, `$s` and a position in the
  sorted rows, as `assign` names top-level copies. No source name has a `$`,
  and Gren refuses shadowing, so a local's name is unique in its scope; the
  walk that finds and rewrites applications (`scopedChildren`) still takes a
  name out of scope where a binder the lowering invents binds it again.
- **Dropping.** A local is kept while its scope's body, an ordinary binding, a
  copy or another kept local refers to it, read to a fixed point; a row that
  is not closed keeps it, and it runs on the witness path as before.

- **The fold.** `run` returned before folding `table.method` into the method
  when nothing at the top level was generic, which no real program is, since
  `core` has generics. A local's copy reads its method out of a known table
  too, so the fold now runs either way; a unit test with no top-level generic
  found it.

`Specialize.hs` grows from 690 lines to 874. `tests/Core/PassSpecializeSpec.hs`
has five cases for it: two rows, two copies and the local dropped; the
application rewritten and the method folded; a local whose row is a parameter
kept; the same local specialized in its enclosing definition's copy; a
recursive local's one copy calling itself. `cabal test`: 398 examples, 0
failures.

### G55.2 · Measured, 2026-09-18

- **`corpus/accept/local-constrained`** holds the shapes: an annotated local
  used at three types, an unannotated one that generalizes over `Num`, one that
  captures, a recursive one, two siblings where one calls the other, one inside
  a generic definition, two sibling `let`s binding the same name, and one that
  builds a record's witness. On the compiler before D357 its output was right
  on the four targets that allow giving up and `geng-hs-spec` refused it,
  naming 13 bindings; with D357 it passes on all five fork targets. Its
  post-pass Core has `repeatShown$s0` and `$s1` in one `letrec`, each calling
  itself, and `generic$s0` binding `matches$s0` over `Eq Int`'s method.
- **`accept/literal-at-a-type-variable`** gains the local-function row §G49.9
  left out: `node`'s `numberFor` shape at `Int64`.
- **Every suite program is specialized completely.** `suites.py`'s recorded
  lists (§G54.6) all went to empty: the gate failed every program that had
  names, asking for each record to come down, and every count was unchanged.
  The lists are empty in the script now, so a local the pass newly leaves
  behind fails the gate.
- **`core-golden`**: `deps.sha256` moves for `core.Random` (`weighted`'s local)
  and `node`'s `FileSystem` (`accessPermissionsToInt`'s `numberFor`, §G49.9),
  the two library locals the corpus reaches; no case's own Core moves but the
  two above.
- **`geng-hs-spec`** over the whole corpus: 175 pass, 4 recorded divergences.

Gates: 10 of 10 in 1,681 s on 2026-09-18: run 924 pass, 33 diverge, 117 skip
(`local-constrained`'s five fork targets and `stock-gren`'s skip), suites 21 of
21 with every list empty, core-golden 131 items with the moves above, and
`harness/wire`'s reports counting the new case's module. `cabal test`: 398
examples, 0 failures.

## G56 · An instance head's arguments are distinct type variables (review T5, 2026-11-25)

review-2026-11-21 T5: an instance is keyed by its class and its head's type
constructor (§G22.1), and resolution (`Type.Resolve`) picks it by that key
alone, so the head's arguments were never read. `instance Eq (Box Int)` was
taken for `Box String`, its `eq` handed two strings as integers, and
`instance Eq a => Eq (Pair a a)` for `Pair Int String`. Instances are
first-party only (§8.3), so no user program could write one, and none of the
95 in `core`, the vendored packages, `packages/` and puritty does: each
argument of each of them is a distinct variable.

`Canonicalize.Instance.headVariables` now requires that, after the head's
type resolves, with two errors: an argument that is not a variable, and a
variable that appears twice. Measured on a first-party package
(`github.com/geng-language/boxes`) declaring each: the compiler before
built both without a word, and now refuses each with its error.

The review also asked that an instance's context be bounded. It is already:
a context constrains variables only (§G22.2), `Type.toAnnotation` refuses one
the head does not mention (CONSTRAINT ON NOTHING, measured on
`instance Eq b => Eq (Box a)`), and with the head's arguments distinct
variables, each constraint an instance leaves to resolve is on a strict part
of the type being resolved, so resolution ends. A check of its own would have
been an `if` never taken, so there is none.

`tests/Canonicalize/InstanceSpec.hs` holds the rule: distinct variables are
accepted, a concrete argument and a repeated variable refused, no arguments
nothing to check. `cabal test`: 545 examples, 0 failures.

## G57 · The review's T6 to T9: a row constraint refused, three reports made true (2026-11-26)

review-2026-11-21 listed these four as low. Each was measured on the compiler
before the fix, and each now has a reject case.

**T6 · A constraint on a record's rest is refused.** `Eq r => { r | x : Int }
-> Bool` was accepted. `r` stands for fields, not a type, so no instance is
about it. `Type.Resolve.match` reads an annotation's variables off a use
site's type and does not look at a record's extension, so a use never bound
`r`, and the witness passed was whatever the caller had of the same name.
`Canonicalize.Type.addContext` now refuses a variable the type uses only as an
extension, looking through aliases (`Named q` where `type alias Named r = { r
| name : String }`), as CONSTRAINT ON A RECORD'S REST.
`reject/constraint-on-record-rest` has both, and the compiler before built it.

**T7 · A value's open-class constraint is reported as the value's.**
`same = \a b -> a == b` used at `Int` and `String` was AMBIGUOUS TYPE, which
said "Nothing in the program says what type `a` is". The uses do say. The
true reason is D137: a definition without arguments gets no inferred context,
so `Eq a` has no witness to come from, whatever its uses. When the variable is
a value's own (`Type.Resolve.refuse`, a quantifier that is not a function),
the error is now VALUE WITH A CONTEXT. It names the value and gives the two
ways out, its arguments on the left or a signature with `Eq a =>`. Both were
measured to build. AMBIGUOUS TYPE stays for a variable no definition
quantifies. `reject/value-with-a-context`, and `ambiguous-type` and
`ambiguous-beside-a-signature` re-recorded, since both of theirs are values.

**T8 · The hints name the classes written.** `Type.Error.Super` was one
constructor, `Number`, for every class set (`Type.Type.classesToSuper`). So
`twice : Integral a => a -> a` with `n + n` was told "The `Num` constraint in
your type annotation", and that "(+) only works with Int and Float". It
carries the classes now:
- the annotation's constraint is named as written;
- "only Int and Float values work as numbers" is now "`Int64` is not a type
  in `Fractional`", or "only a type in `Num` and `Integral` works here";
- (+) "only works with a type in `Num`, such as Int, Float or UInt64";
- at a rigid variable, when the classes wanted are not among those written,
  D146's hint: one class does not bring another at a type variable, so write
  `(Num a, Integral a) =>`.

`isSuper` asks `Class.admitsAtom` of every class in place of "Int or Float".
`reject/integral-without-num`, with `expression-annotation-mismatch`,
`destructured-value-at-two-types` and `refinement-remainder-type`
re-recorded. Each of the three old texts was false.

**T9 · A string or character pattern is its text.**
`Nitpick.PatternMatches` compared literals by their source spelling, so `"A"`
then `"\u{0041}"`, or `'\u{0027}'` then `'\''`, was not REDUNDANT. `Literal`'s
`Eq` and `Ord` now compare `Core.Lower.Literal.decode`'s text, which is what
Core compares at run time. The spelling stays for the report.
`reject/redundant-escape-spelling`; the compiler before built it.

`cabal test`: 557 examples, 0 failures. Reject cases on geng-hs: all pass,
with the five re-recorded above.

## G58 · `>`, `<=` and `>=` are `<` flipped (review §6, 2026-11-26)

review-2026-11-21 §6: `gt`, `le` and `ge` were written through `compare`, so at
`Int` each was a call doing two tests, `a < b` and then `b < a`, since
`compare`'s `GT` is its second branch (§G51). Every `Ord` instance's `compare`
is antisymmetric: `compare a b` is `GT` exactly when `compare b a` is `LT`.
That holds at `Float` and `Float32` too, whose NaNs are one class after every
other value (A2), and for every derived instance, which compares field by
field. So in `core`'s `Basics`, `gt a b` is `lt b a`, `le a b` is `not (lt b
a)` and `ge a b` is `not (lt a b)`, the same answers.

Measured on node, a loop of 2×10⁹ comparisons, half `>` and half `<=`,
three runs each: 1.33 s before, 1.08 to 1.12 s after. `i > limit` is now
`limit < i` written in place with no call, and `<=` is a call to `!(b < a)`.

The review's other half, `n // 3` and `modBy 7 n` by a literal still
calling the guarded instance method, was measured and left. 3×10⁸ rounds of
`//` and two `modBy`s took 0.90 to 0.91 s. The same `out.js` with the three
calls inlined by hand took 0.90 to 0.93 s: V8 inlines the small methods
itself.

The Core of 141 of `core-golden`'s 253 items changed, about 5,400 lines
shorter in all. `dialyzer`'s dead clauses in `accept/prim-coverage` went
from 14 to 13 (`harness/beam.py`'s `DEAD_CLAUSES`): the one it found under
the second of a comparison's two tests in `String.isDecimal` is gone. The fork's `core-proved` names the new `core`, which
`refine.py` proved.
