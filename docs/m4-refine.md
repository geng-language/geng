# M4 · Refinement types: a survey (D798)

Status: **started 2026-10-20; §RF1–§RF5 answer the first question, whether
Core as lowered carries what a refinement checker written in Geng needs. The
rest of the survey is §RF6's list, not yet started.** D797 kept the Haskell
front end through refinement types on one condition: that the checker can be a
Geng program reading Core, as the BEAM and C backends are, with the refinements
erased after it. If Core could not carry what the checker reads, the checker
would belong in the Haskell type pass and D797 would be reopened. This section
is that check. It reads the lowering, and lowers one probe program written in
the shape the register's API asks for (`open-items.md` "M4").

Measured on Linux 6.8.0, AMD Ryzen 7 8845HS, node v22.23.2, with the fork at
`3bf31e01`, `core` at `6c663ad` and this repository at `ae6873a9`. The probe is
`bench/refine/lowered/src/Case.geng` and its Core is
`bench/refine/lowered/Case.core`, which `bench/refine/lowered.sh` rewrites
(`--check` fails if it would change). As with the other surveys, these sections
stay as written when work lands below them.

Governing decisions: **D798** (this survey), **D797** (the Haskell front end
stays; the checker is Geng, over Core as lowered, refinements erased after
it), **D761** (the Haskell front end's costs are recorded, not fixed), **D86**
(Geng parses its syntax twice), **C10** (the wire format), **C11** (the golden
compares pre-pass Core), and `m2-seam.md` §DS6 (the stage cut and its cost).

## RF1 · The answer

**Yes. What the checker reads from a function body is all in Core as
lowered, in a shape it can read without a symbolic evaluator of its own.**
What Core lacks is the refinements themselves, which no Core can have before
someone writes them. Carrying them is a front-end change of a known size
(§RF3), and the checker should not cut the build to read them (§RF4).

| the checker needs | in lowered Core | evidence |
|---|---|---|
| where a call is, to name it in an error | every node and binder has a span: start and end row and column, and the module as an index into the file table (C5) | `Core.Lower.Expression.span`: the canonical expression's own region |
| the names the programmer wrote | local binders keep their names; invented ones (`$el`, `$er`, `$w0`, `$0`, `$c0`) come only from derived instances, witnesses and partial application | §RF2 |
| the tests on a path | `if` is a `case` on `Bool`; `&&` and `||` are a `case` too (D344), so `a && b` is `case (case a of True -> b; False -> False) of …` | §RF2 |
| comparison and arithmetic on `Int` | a small fixed set of names at a known instance: `witapp Basics.lt Basics.$i$Ord$Int`, `Basics.$i$Num$Int$add`, `$sub`, `$mul`, `$i$Eq$Int$eq`, `$negate` | §RF2 |
| a measure, `Bytes.length b` | an ordinary `app` of a global to a local | §RF2 |
| a literal's width | `LInt` is an `Int32`; `Int64`, `UInt32`, `UInt64` have their own literals (`-1i32`) | `Core.AST.Literal` |
| calls not yet opened | no pass has run: `Bytes.get` is still a call, so the checker reasons from the callee's signature, modularly | C11 |
| a loop | a self call is an `app` of the global (or a `letrec` binder), before the tail-call pass | §RF2 |
| a dependency's signatures | a project module's lowered Core is in `.grenc`, a dependency's in the shared package cache (D98, D101), so a cached module still has Core to read | `m1a-cache.md` D98 |

## RF2 · The probe

The register's API is `getAt` behind a test the caller writes anyway. The probe
writes the three shapes that need it with today's `Maybe` (`byteAt` stands in
for the refined read):

```elm
fixed32 b at =
    if at >= 0 && at <= Bytes.length b - 4 then
        byteAt b at + byteAt b (at + 1) * 256
    else
        -1

sumFrom b at acc =
    if at < Bytes.length b then
        sumFrom b (at + 1) (acc + byteAt b at)
    else
        acc
```

`fixed32`'s guard uses the subtraction rather than `at + 4 <= Bytes.length b`,
which the register notes can wrap. Its lowered Core, as `GENG_DUMP_CORE` writes it:

```
fixed32 : (Bytes.Bytes, Basics.Int -> Basics.Int)
fixed32 =
  \b, at ->
    case
      case
        app (witapp Basics.ge Basics.$i$Ord$Int) at 0i32
      of
        Basics.True#0 ->
          app (witapp Basics.le Basics.$i$Ord$Int)
            at
            (app Basics.$i$Num$Int$sub (app Bytes.length b) 4i32)
        Basics.False#1 ->
          Basics.False#1
    of
      Basics.True#0 ->
        app Basics.$i$Num$Int$add
          (app Case.byteAt b at)
          (app Basics.$i$Num$Int$mul
            (app Case.byteAt b (app Basics.$i$Num$Int$add at 1i32))
            256i32)
      Basics.False#1 ->
        -1i32
```

(The dump writes one child per line; the parentheses here are that layout
folded.) Three things follow for a checker:

1. **The path condition is read off the case tree.** The inner `case` is the
   `&&`; a `Bool` scrutinee that is itself a case on `Bool` is the formula
   `if c1 then c2 else false`, which is `c1 ∧ c2`. Inside the outer `True`
   branch the checker knows `at ≥ 0 ∧ at ≤ len(b) − 4`, which proves both
   reads: `at < len(b)` and `at + 1 < len(b)`. The second needs `at + 1` not to
   wrap, which holds because `at ≤ len(b) − 4` and `len(b) ≤ 2³¹ − 1`.
2. **The atoms are a table, not a type-class problem.** At `Int` every
   comparison is `witapp Basics.<op> Basics.$i$Ord$Int` (or `$i$Eq$Int$eq`) and
   every operator is an instance global. The lowering resolved the instance
   when the type was known (§G23), so the checker never meets a witness at a
   monomorphic call. In polymorphic code it meets a witness parameter (`app
   (access .eq $w2) …`, as `probe/let-order`'s golden has) and has no
   arithmetic to reason with, which is right, since the type is not `Int`
   there.
3. **`sumFrom` needs no invariant, because it tests before it reads.** Its
   read is under `at < len(b)` in the same branch, and `at + 1` cannot wrap
   there. A loop that reads before it tests, carrying the fact from the call
   that entered it, needs `at` refined on its parameter, which is the
   register's loop-invariant question (§RF6).

What a checker has to recognise beyond the arithmetic table:

- **`Basics.apR` and `apL`.** `x |> f` is `app Basics.apR x f`, not `app f x`;
  it is the most frequent plain `Basics` function in the accept goldens'
  lowered Core, 1,057 references where `ge`, the next, has 97. The checker
  treats it as the call it stands for. The composition operators are rarer (`composeR` 8 times).
- **Let-bound values.** `let n = Bytes.length b in …` binds a name the facts
  can mention; the checker substitutes or names it. Nothing is lost: the
  binding is in Core as written, ordered by C14.

## RF3 · What Core does not carry, and what the front end adds

**The refinements.** Every one has to be written into the source, checked in
the Haskell front end and carried to Core. That is the Haskell work D797
accepted:

| piece | where | size today |
|---|---|---|
| the syntax: a named argument and a predicate, `(i : Int where 0 <= i && i < Bytes.length b)` | both parsers (D86): `compiler/src/Parse/Type.hs` and `compiler-common/src/Compiler/Parse/Type.geng`; `gren-format-lib` to print it; `harness/fmt.py` holds the two parsers to each other | 273 and 349 lines. `where` is already reserved in both and is used only by `class` and `instance` declarations, so it is free in a type |
| scope: a later argument's predicate names an earlier argument | canonicalize, where an annotation's names are resolved | new; Gren's types have never bound value names |
| the predicate is a `Bool` expression | the type checker, with each named argument at its annotated type | the predicate is an ordinary expression, so it reuses inference; HM sees the type with the predicate erased |
| into Core | the predicate lowered as any expression is, a `Core.Expr` of type `Bool` over the argument binders | the lowering is reused, so the checker reads a predicate with the same table as a body |
| on the wire | a new field, on `Binder` so that it covers a `let`'s local function (a loop) as well as a top-level one; schema `v8`, since an unknown field is a hard error (C10 rule 6), with `Core.Wire`, `core-wire`'s Geng reader and `harness/wire.py`'s second codec | a program with no refinements writes no field (rule 5), so every existing golden is byte-identical |

The checker needs nothing in `.greni`: HM in a calling module needs only the
erased type, and the checker reads the callee's refinement from the callee's
Core. That keeps refinements out of the Haskell interface format entirely.

**What lowering drops that a design might want**, recorded now so that the
syntax is not designed around something Core does not keep:

- **An expression's own annotation** (`(e : T)`, D358) is dropped by the
  lowering: "the annotation has done its work in the type checker". A
  refinement written there would need a node of its own. The register's API
  needs refinements only on bound names, so the survey can rule out the
  expression form, or decide to carry it.
- **Type aliases are expanded** in every Core type, and only closed-record
  aliases are kept, for the native header (D630). A refined alias (`type
  alias Index = Int where …`) would be expanded by the front end before Core,
  or Core would keep it. That is a design question for §RF6.
- **The difference between `if` and `when` on a `Bool`.** Both are cases;
  only an error message would care, and the span says which was written.

## RF4 · Where the checker runs, and what it costs

**Not at a stage cut.** `GENG_STAGE_WRITE=front:dir` exists, but a build
resumed from it redoes the front end, because the kernel chunks, the extern
files and the target gate are not on the wire (`m2-seam.md` §DS6.6). Cutting
every build there would run the Haskell front end twice for every program
that has no refinement at all.

**After the Haskell process, from the Core it already writes.** A project
module's lowered Core is written to `.grenc` on every build that recompiles
it, at no measured cost (`m1a-cache.md`, "Writing `.grenc` is free"), and only
for the modules that changed. So the CLI can run the checker after the Haskell
process exits, over the modules the build recompiled, reading their callees'
refinements from the Core the cache already holds. A dependency's modules are
checked once, when the package version is built into the shared cache.

**The read is the cost.** `m2-seam.md` §DS6.8 measured reading Core in Geng on
node at 5,323 ms for five rounds of 74 `.corepb` files, about **14 ms a
module**; a round trip, read and write, is 27 ms. A ten-module edit then costs
about 140 ms of reading before any solving. Reading only a module that
mentions a refined name, which its qualified-name table (D93) says without
decoding its expressions, would make a program without refinements pay almost
nothing.
That is for the design to measure, not this section.

**Where the targets differ.** On native and the BEAM the CLI already holds
the build between the Haskell process and the backend, which is written in
Geng (`Terminal.Native`, D382), so the checker runs before the backend and a
refused program writes nothing. On JavaScript the Haskell process writes the
output itself, so a refused program's output must be removed, or not written
until the checker passes. Leaning: remove it, the smallest change, and record
it as one of the things the self-hosted compiler makes go away.

**Where the dependencies' Core is.** Each package version is one file in the
shared cache (D101), holding its interfaces, its kernel chunks and its Core,
the Core as C10 bytes inside a `Data.Binary` encoding. A Geng checker reads the C10 bytes but not the `Binary` wrapper. Either
the Haskell process writes a dependency's refined signatures beside it, or the
wrapper is read in Geng (it is a length-prefixed map). For the design to
choose; neither touches Core.

## RF5 · What this means for D797

**D797 holds.** Its condition was that lowered Core carries what a Geng
checker needs, or can be made to with a wire change. It carries the body's
facts as they are, and the refinements need a new field and a front-end path
through code that is already there: parse, canonicalize, check as a `Bool`
expression, lower as an expression. The solver, the path conditions, the
32-bit wrap and the error messages, the parts that carry over to a self-hosted
compiler, are all on the Geng side. Since erased Core is unchanged, the
Haskell compiler stays the self-hosting port's oracle.

## RF6 · The rest of the survey

The questions the register set (`open-items.md` "M4"), in the order this
survey takes them:

1. **The census.** The crashes, clamps and "impossible" `when` branches in
   Geng's own code (`core`, the packages, the compiler's Geng half), each
   classed as a size, membership, structural or pairing fact, and whether a
   first design would remove it. Look hardest for the reachable ones, as
   `gren-lrucache`'s `put` was. This says what refinements are worth before
   anything is built.
2. **`Int`'s 32 bits.** Which tests a checker that models the wrap accepts, and
   what it costs: bit vectors, or linear integer arithmetic with an overflow
   obligation on each `+` and `-`. The probe's `at <= Bytes.length b - 4` is
   the form that cannot wrap; `at + 4 <= Bytes.length b` is the form people
   write.
3. **The solver.** Z3 as a dependency, or a decision procedure for linear
   integer arithmetic written in Geng, measured on the census's facts.
4. **Loops.** How many of Geng's own loops liquid inference (predicates
   inferred from a set of qualifiers) reaches, and how many need a written
   invariant, as `sumFrom` would if it read before it tested.
5. **Interfaces.** A refinement is part of what a package publishes: carried
   in its Core, and a tightened one breaks callers, which the semver check
   must see.
6. **Errors.** "cannot show `at < Bytes.length b`" at the call, with the facts
   the checker had there.
7. **The syntax**, once the above say what it must express: named arguments,
   refined aliases or not, refined record fields or not (§RF3's list).

None of these is started. No unchecked form for programs is open to the
survey: the register rules it out.
