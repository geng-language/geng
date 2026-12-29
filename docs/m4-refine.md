# M4 · Refinement types: a survey (D798)

Status: **started 2026-10-20. §RF1–§RF5 answer the first question, whether
Core as lowered carries what a refinement checker written in Geng needs: it
does. §RF7 is the census, §RF6's first item, the same day; it found a crash in
`core` on every target and the other defects §RF7.4 lists. §RF8 is §RF6's
second item, `Int`'s 32 bits, measured with two solvers on the census's cases,
and Gilbert's answers are D799–D801. §RF9 is the third, the solver, with a
prototype decision procedure written in Geng (D802–D804). §RF10 is the
fourth, loops, measured by inferring invariants over the lowered Core
(D805, D806). §RF11 is the fifth, refinements in a published interface
(D807–D810). §RF12 is the sixth, the errors, with counterexamples from the
Geng procedure (D811–D813). §RF13 is the seventh and last, the syntax
(D814–D816), and §RF14 the order the work would be built in. §RF15 fixes
the census's defects (D817, D818). §RF16 builds §RF14's first step, the
syntax (D819, D820), and §RF17 the second, names and types (D821, D822);
Gilbert's answer to its question lets a `let`'s predicate read the names the
signatures around it give (§RF17.5, D823). §RF18 builds the third, into Core
(D824, D825). §RF19 plans the fourth, the checker, in five pieces
(D826–D829), §RF20 builds the first, the solver, §RF21 the second,
the conditions, §RF22 the third, D799's obligations (D830), §RF23
the fourth, loop invariants (D831, D832), and §RF24 the fifth, the refusal
on every target (D833–D835): step 4 is built. §RF25 builds the fifth step,
the oracle gate that puts every question the checker asks its solver to Z3
(D836–D838), and §RF26 the sixth, the errors (D839–D844). §RF27 builds
the seventh's first piece, `core`'s primitives refined and every goal
`core` owes proved (D845–D852), and §RF28 its second, `core`'s API, with
`Array.getProven` and `Bytes.getProven` (D853): step 7 is built. §RF29 builds the
eighth and last, semver (D854–D856): every step of §RF14 is built. §RF30
surveys a package's own goals, which nothing but an application's build
checked (D857). Gilbert's answers are D858–D861: correctness first, so
§RF31 has `geng make` in a package and `validate` check them, and an
application keep checking every dependency. §RF32 proves every write into
a bytes transient (D863) and has a size past 2^31 − 1 end the program
naming the limit, a checked form answering `Nothing` (D864). §RF33
compares a callback's result knowing its arguments' facts (D865), and finds
that an operator's refinement cannot arise. §RF34 surveys refined type
aliases (D866), and §RF35 builds them, with `core`'s `Nat` (D867–D872). §RF36 surveys what a
refined build costs and who pays it (D873), and §RF37 cuts it to a stage of
what the checker reads, a walk of the definitions that owe and one held run
(D874–D877). §RF38 has an error name a value a `let` binds by the binding,
as it names an argument (D886), and §RF39 makes a held build's `Success!`
wait for the thread that writes it (D887).** D797 kept the Haskell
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

The register's API is `getProven` behind a test the caller writes anyway. The probe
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

Item 1 is §RF7, item 2 §RF8, item 3 §RF9, item 4 §RF10, item 5 §RF11,
item 6 §RF12 and item 7 §RF13. No unchecked form for programs is
open to the survey: the register rules it out.

## RF7 · The census

**748 sites in 178,227 lines of Geng, 350 of them branches their authors
treat as impossible. A first design removes 68 of those outright and 54 more
with a refinement the author writes, 122 in all, about a third. What the census
found that matters more is wraparound: of the defects it turned up, the worst,
a crash in `core` on every target, and four others are 32-bit sums in a bounds
or size check, which is §RF6's second question and which a checker that models
the wrap would have refused.**

### RF7.1 · Method

The code is cut into six slices, each read by an agent against one brief
(`bench/refine/census/BRIEF.md`) and written to one TSV in that directory;
`bench/refine/census/tally.py` counts them. A slice is everything under the
named `src/` directories, tests excluded:

| slice | what | rows |
|---|---|---|
| `core-platform` | `core`, `node`, and `os`, `url`, `protobuf`, `crypto`, `stream`, `log` and the test runners in `packages/` | 105 |
| `compiler` | the compiler's Geng half: the CLI, `compiler-common`, `compiler-node` | 148 |
| `c-backend` | `packages/c-backend` | 84 |
| `beam-wire` | `packages/beam-backend`, `core-wire`, `beam` | 78 |
| `format-lib` | `gren-format-lib` | 187 |
| `libraries` | `gren-toml`, `gren-argparse`, `gren-diff`, `gren-format`, `gren-coverage-node`, `gren-unit-node`, `gren-bignum`, `gren-civil-time`, `gren-effectful-tests`, `test` | 146 |

A site is a call answering `Maybe` that is used as known to be `Just`
(`Array.get`, `first`, `last`, `popFirst`, `popLast`, `Dict.get`, `Bytes.get`,
`String`'s), a `Maybe.withDefault`, a `Debug.todo` or other crash, a comment
calling a branch impossible, or a clamp; identical idioms in one function are
one row. Each is classed by the fact that removes its failing branch: `size`
(linear arithmetic over measures), `membership` (a key in a `Dict`), `pairing`
(two collections agreeing), `structural` (a shape established elsewhere), or
`real` (the branch is a case the code has to handle). **RT1**, the first
design the rows are judged against, is refinements on arguments, results and
`let`-bound functions, linear integer arithmetic with `Array.length`,
`Bytes.length`, `String.length`, `Dict.count` and `Set.size` as measures,
path-sensitive, with no sets and no abstract refinements.

The agents read; they built nothing. Every finding §RF7.4 calls *run* was then
reproduced by hand; the rest are *read*, an argument from the code that this
survey checked by reading it again.

### RF7.2 · The counts

| class | rows | RT1 removes | with a written invariant | out of reach |
|---|---|---|---|---|
| real, handled as it should be | 398 | — | — | — |
| size | 161 | 67 | 52 | 42 |
| structural | 136 | 1 | 1 | 134 |
| membership | 45 | 0 | 0 | 45 |
| pairing | 8 | 0 | 1 | 7 |
| **impossible, all** | **350** | **68** | **54** | **228** |

Of the 350, 217 answer a placeholder, 55 pass a failure upward, 48 crash
(chiefly the formatter's `Err "unreachable"` and the backends' reported
failures) and 30 default or clamp. 55 of the 228 out of reach are marked as
better answered by a type: a non-empty array as a record, a constructor that
makes the state unbuildable.

By slice, RT1's share of the impossible branches is highest where the code
does arithmetic on buffers and lowest where it walks a compiler's IR:

| slice | impossible | RT1 | with invariant |
|---|---|---|---|
| `core-platform` | 52 | 17 | 15 |
| `format-lib` | 82 | 17 | 14 |
| `libraries` | 65 | 8 | 16 |
| `compiler` | 58 | 15 | 3 |
| `beam-wire` | 47 | 9 | 1 |
| `c-backend` | 46 | 2 | 5 |

**The structural branches are facts established elsewhere.** A
constructor has its declared arity, a record pattern has its type's fields, a
name in Core is in scope, `Task` has two type arguments. The 136 structural
rows are in every slice, most in `format-lib` (40), `compiler` (26) and
`beam-wire` (24); they rest on what a parser, the front end or an earlier walk
established about an AST or Core, and no refinement over `Int`s can state
them. Most answer a reported failure, `XCannot` in the C backend,
which refuses to print a program that has one, so a miss is loud.

### RF7.3 · What RT1 misses among the size facts

The 42 size facts out of reach group by the extension that would reach them:

| would need | rows | e.g. |
|---|---|---|
| `//` and `modBy` by a constant | ~8 | `Unicode/Lookup.geng`'s `run * 3 + 2` under `length // 3`; parity in the C backend's Boehm pairs |
| a measure RT1 does not list: `Builder`'s length, `BigInt`'s sign | ~10 | `gren-format-lib`'s `Builder.toArray (Builder.pushLast …)`; `gren-bignum`'s non-zero divisors |
| a refinement inside a `Task`, `Generator` or `Fuzzer` result | ~6 | `Git.fetchVersions` fails on an empty list, so its callers' empty branches are dead |
| an index known to be an element of `Array.range` | ~4 | `gren-diff`'s LCS table; `indexedMap` would make them `yes` |
| a predicate on every element (abstract refinements) | ~4 | a table whose every row has length `n + 1` |
| bitwise facts | 3 | an 11-bit exponent field indexing 2,048 entries |
| non-linear indices | 3 | `mid * stride` with `stride` a parameter |

Division and remainder by constants are inside Presburger arithmetic, so the
first row costs a solver nothing in principle; the next three are a question
of what the checker's measures and its reach into type arguments are. These go
to §RF6's third and fourth questions.

### RF7.4 · What the census found

Every row below is a branch treated as impossible, or a check, that an input
reaches with a wrong answer. *Run* means reproduced by hand; *read* means
argued from the code and checked by reading.

| where | what | how found |
|---|---|---|
| `core` `Bytes/Decode.geng:396` `bytes`, and `sized` | **A crash on every target.** `bytes n` tests `length < offset + n`; after one byte, `bytes 2147483647` wraps the sum to −2³¹, the test passes, and the decoder goes on at offset −2³¹. On node a `RangeError` from `DataView`, on the BEAM `binary:part … out of range`, under UBSan a signed overflow in `geng_bytes_view`, and natively without it **a segfault** (exit 139). Stock Gren answers `Nothing`: its `Int` does not wrap. `bench/refine/decode-wrap/` is the case. The fix is to test `n` against `length - offset`, which cannot wrap since `0 <= offset <= length` | run |
| `gren-format-lib` `Compiler/Ast/Compare.geng:752` | **`geng fmt` exponential in right-nested parentheses.** `compareBinopLevels` counts down until `Array.get` answers `Nothing`, but `Array.get -1` is the last element, so every level is compared twice and each parenthesised right operand doubles: `geng fmt --check` on `x24 + (x23 + (… (x0)))` takes 0.35, 0.61, 1.67 and 6.20 s at depths 18, 20, 22 and 24. The comparison runs on every format (`Terminal/Format.geng:310`) and in the `gren-format` CLI. The fix is to stop at `level < 0` | run |
| `compiler-common` `SemanticVersion.geng:74` | `fromString "1.2.3.x"`, `"1.x.2.3"`, `"1.2.3."`, `"1.-1.2.3"` and `"x.1.2.3"` all answer `1.2.3`: parts that are not numbers are dropped before three are asked for. Stock code, unchanged upstream: `docs/upstream/compiler-common-semver-fromstring-drops-parts.md`, not filed | run, on stock 0.6.6 |
| `protobuf` `Decode.geng:955`, `:859`, `Wire.geng:284` | the same wrap in `lengthEnd + length`: `<0A FF FF FF FF 07>` is refused with `PackedOverrunLength` or `FieldsOverrunLength` where the answer is `InputEnded`; an unknown field skips to a negative cursor and is then refused for the right reason by luck | read |
| compiler `Proto/Lexer.geng:455` | `\U`'s eight hex digits are summed in 32 bits, so `\U80000070` wraps negative, passes the `> 0x10FFFF` test and lexes as `p`; protoc refuses it | read |
| `test` `Fuzz.geng:1212` | `Fuzz.frequency`'s weight sum wraps: weights `2147483647, 2147483647, 3` sum to 1 and about half the rolls are rejected as "elm-test bug". Geng's alone, since stock's `Int` does not wrap | read |
| compiler `Terminal/PackageInstall.geng:277`, `:305`, `:1574`, `PackageUninstall.geng:161`, `Git.geng:728`, `Terminal/Beam.geng:872` | **`Maybe.withDefault "" (Bytes.toString …)`**: a file or a git listing that is not UTF-8 reads as empty. A Latin-1 comment in `~/.config/geng/config.toml` drops every `[sources]` override silently; one tag name with a byte ≥ 0x80 hides every tag; a manifest rewritten after the confirm prompt is written back empty. The register's "keep error reasons" rule, not a refinement | read |
| compiler `Terminal/Init.geng:247`, `PackageInstall.geng:1481` | `upToNextBreaking` at major or minor 2,147,483,647 wraps and falls back to an exact range. Defensible as it stands | read |
| `gren-toml` `Toml/Literal.geng:91`, `Toml/Edit.geng:2506` | `Toml.Literal.key []` answers the key `""`, and `Toml.Edit.set [] v doc` writes a top-level `"" = …`: exposed functions that need a non-empty path and do not refuse an empty one. An RT1 refinement on the argument is the fix as the census imagines it | read |
| `gren-diff` `UnifiedDiff.geng:463`, `:468` | an empty side's hunk header says `-1,0` or `+1,0` where GNU diff writes `-0,0` and `+0,0` | read |
| `node` `HttpServer.geng:200` | a request whose `Host` is an IPv6 literal gets `path = ""`, because `Url.fromString` refuses IPv6 hosts and the request falls back to an empty URL. Known upstream as `url#7`, so no report; stock `node` 6.2.1 has the same fallback | read |

Two more are latent, and need no input a program can build: `test`'s
internal `Queue.updateFront` can break the queue's front-empty-means-empty
invariant, though nothing calls it, and `argparse`'s `oneOfArgs []` rejects
every input, which is a sensible answer to a call RT1 would refuse.

Twelve rows are marked *unsure* in the TSVs, each with the reading it needs.
The two worth a look first: the BEAM backend's `taskArg` (`Emit.geng:1785`)
reads an impure extern's `Task` through one level of function type while
`Inbound.flatten`'s comment says Core may nest them, and the C backend's
`fieldTypes` (`Low.geng:5220`) reads a record pattern's type without
unwrapping a `TForall` that `recordLayout` beside it does unwrap.

### RF7.5 · What this says for the design

- **The wrap is the finding.** Five of the defects are a sum of an offset and
  a length, or of weights, that overflows 32 bits, two of them in code that
  reads untrusted bytes. Liquid Haskell's unbounded `Int` would have *proved
  every one of them safe*. A Geng checker has to give each `+` and `-` in a
  checked fact its overflow obligation, or reason in bit vectors; the census
  is the evidence for §RF6's second question, and its answer is not optional.
- **A third of the impossible branches is what RT1 reaches, and it is the
  third that matters.** The size facts are the ones in code that reads
  buffers, decodes and indexes: `core`, the protobuf runtime, the formatter's
  loops, the libraries. The structural facts are a parser's or a type
  checker's, about an AST or Core, and in the backends they fail loudly where
  they would fail.
- **Membership is the next class by size, 45 rows**, all lookups into tables
  a previous walk filled. Set reasoning in the solver is what reaches them,
  and §RF6's third question should weigh it against the cost.
- **Several defects are not refinement problems.** The `withDefault ""`
  idiom and `SemanticVersion`'s dropped parts are errors thrown away; the
  formatter's double walk is `Array.get`'s negative index, which a refined
  `getProven` requiring `0 <= i` would have refused at the call.

## RF8 · `Int`'s 32 bits

**A checker that treats `Int` as unbounded, as Liquid Haskell does, proves
every one of the census's five wrap defects safe. Holding `Int` to 32 bits and
giving each `+` and `-` a fact depends on an obligation to stay inside them
refuses all five, stays in linear integer arithmetic, and costs a fifth of a
millisecond a condition; what it also refuses is the cursor and midpoint
arithmetic of correct code, which a cap on lengths at 2³⁰ − 1 makes
provable again. Leaning: obligations, with the cap, which is a question for
Gilbert (§RF8.5).**

Measured with Z3 5.1.0 and cvc5 1.4.0 from nixpkgs, fetched for the
measurement and not a dependency of anything. `bench/refine/wrap/models.py`
writes the cases and runs them; `bench/refine/wrap/compares.py` counts the
comparisons in a Core dump.

### RF8.1 · What the code tests

`compares.py` over the lowered Core of 214 modules, the compiler's front end
and its dependencies with `os`, `crypto` and `gren-diff` beside them, built
cold with `GENG_DUMP_CORE`: 1,994 comparisons at `Int`, `core`'s
one-primitive wrappers counted as the primitive. Of the 943 that are an
order rather than an equality, **52 have arithmetic in an operand**: 32 a
sum, 18 a difference, 2 a product. 14 of those compare against a measure:
10 sums, `primLength bites < offset + n` and `at + width > Bytes.length data`
among them, and 4 differences, `index < Array.length items - 1`. The
census's TSVs mark 18 rows whose proof needs a sum not to wrap.

So tests with arithmetic in them are rare, a twentieth of the orderings, and
they are where the defects were. What is not counted here is arithmetic in an
index, `get (at + 1)`, which the cases below hold.

### RF8.2 · The four models

| model | `Int` is | a `+` or `-` | logic |
|---|---|---|---|
| M0 | an unbounded integer | exact | linear integer arithmetic |
| M1 | an integer held to [−2³¹, 2³¹ − 1] | must be shown in range from the facts where it is done, then exact | linear integer arithmetic |
| M2 | a 32-bit two's-complement value | wraps | bit vectors |
| M3 | as M1, and every length is at most 2³⁰ − 1 | as M1 | linear integer arithmetic |

Each of 14 cases is a call site: what the refinements in scope say, the
path's tests, and what it must show, a read in bounds, a recursive call's
invariant, a slice's `start <= end <= length`. A case is proved under a model
when no counterexample exists for any of its conditions. The two solvers
agree on all 168 conditions.

### RF8.3 · The verdicts

| case | from | M0 | M1 | M2 | M3 |
|---|---|---|---|---|---|
| `at <= length - 4`, read `at` to `at + 3` | `bench/refine/lowered` | proved | proved | proved | proved |
| `at + 4 <= length`, the same reads | as people write it | proved | refused | refused | refused |
| a cursor in the input, `not (at + 8 > length)` | `Protobuf/Wire.geng:264` | proved | refused | refused | proved |
| test, read, recurse `at + 1` under `0 <= at <= length` | the probe's `sumFrom` | proved | proved | proved | proved |
| `index + 1 < count` under `index < count` | `core` `Bytes.geng:423` | proved | proved | proved | proved |
| `(lo + hi) // 2` | `gren-format-lib` `RenderTree.geng:387` | proved | refused | refused | proved |
| `lo + (hi - lo) // 2` | | proved | proved | proved | proved |
| a read of `a ++ b` below `length a + length b` | | proved | refused | proved | proved |
| **`not (length < offset + n)`**, then the slice | **`Bytes/Decode.geng:396`, the crash** | **proved** | refused | refused | refused |
| `not (length - offset < n)`, the slice | the fix | proved | proved | proved | proved |
| **`lengthEnd + length` against the input** | **`Protobuf/Decode.geng:955`** | **proved** | refused | refused | refused |
| **three weights of at least 1 sum to at least the first** | **`Fuzz.geng:1212`** | **proved** | refused | refused | refused |
| **a `\U` code under `0x10FFFF` is not negative** | **`Proto/Lexer.geng:455`** | **proved** | refused | refused | refused |
| **`count + length piece` against a limit** | **`Os/Process.geng`** | **proved** | refused | refused | refused |

The last is a fifth wrap the census did not list: the captured-output limit
in `os` is passed by one piece of about 2 GiB, which a pipe does not deliver,
so it is latent. The cursor and midpoint rows are the same kind: they wrap
only on a buffer within a few bytes of 2³¹, so M1 is right to refuse them and
M3 right to prove them once no buffer can be that long.

**What the rows say:**

- **M0 is unsound for Geng, by measurement.** It proves all five defects,
  among them the one that segfaults.
- **M1 and M2 refuse the same things except one**: a read of an append below
  a length that is a sum of two lengths. M2 proves it because the wrapped
  sum is negative and no index is below it, which is vacuous: it proves the
  read by accepting a length that has already gone wrong. M1 refuses it, at
  the sum, which is where the fault is.
- **The common sum-form test is refused by every sound model**, `at + 4 <=
  length` with nothing known about `at`. What the checker can say is
  "cannot show `at + 4` stays within `Int`", with `at >= 0` as the only fact,
  and the rewrite, `at <= length - 4`, is proved by all four. The census's
  probe used that form, and so do `Wire.geng`'s varint loops (`end - at >
  5`); its fixed-width reads use the sum (`at + 8 > Bytes.length data`,
  `at + 4 > …`, lines 264 and 299), which M3 proves and M1 refuses.
- **A cap on lengths turns the cursor and midpoint idioms back into proofs**
  and lets two lengths be added, and still refuses all five defects, since
  each adds a value read from input or built by the caller to a cursor, which
  no cap bounds. A cap of 2³¹ − 2¹⁶ instead proves the cursor row (small
  constants) but not the midpoint or the append, which need two lengths to
  fit in one `Int`.

### RF8.4 · What it costs

- **Per condition**: 168 conditions run one solver process each take 14.1 ms
  (Z3) and 8.1 ms (cvc5) on average, nearly all start-up (an empty Z3 run
  takes 10 ms). In one session with `push` and `pop`, the 146 linear ones
  take 25 ms in Z3 and 53 ms in cvc5, **0.17 and 0.36 ms a condition**; the
  22 bit-vector ones take 113 and 211 ms, **5 and 10 ms a condition, about 30
  times more**, on conditions a few terms long.
- **How many**: the 214 modules hold 1,364 additions and subtractions at
  `Int` (849 `$add`, 413 `$sub`, 102 through `core`'s wrappers). An
  obligation is needed only where a refined fact depends on the value; at
  0.2 ms a condition, all of them would be under a third of a second.
- **The logic matters beyond speed.** M1 and M3 stay in linear integer
  arithmetic, with division and remainder by a constant (§RF7.3's first
  row), which a decision procedure written in Geng can decide; §RF6's third
  question is whether to write one. M2 needs bit vectors, which means
  bit-blasting to SAT, and a counterexample in wrapped values to explain.

### RF8.5 · Questions for Gilbert

1. **Obligations (M1) rather than unbounded integers (M0) or bit vectors
   (M2)?** Leaning: yes. M0 is unsound by the census's own defects; M2 costs
   30 times as much a condition, proves the append read vacuously, and needs
   a solver this survey would not write in Geng.
2. **A cap on every length, enforced where an `Array`, `Bytes`, `String` or
   `Dict` is built, and its value?** At 2³⁰ − 1 the cursor, midpoint and
   append idioms are proved; at 2³¹ − 2¹⁶ only the cursor. The cost is that
   a program can no longer hold one value of 1 to 2 GiB, which `Int`'s
   32-bit lengths allow today; reading a larger file would have to stream or split. Leaning:
   2³⁰ − 1, with the runtime refusing a longer value as it refuses
   allocation today. Not measured: how each target's own limits compare, to
   be checked on node and the BEAM before deciding.
3. **Obligations only where a refinement depends on the value?** Arithmetic
   that feeds no refined fact, a hash or a checksum, keeps wrapping and is
   checked for nothing. Leaning: yes; it is what makes M1 a cost on the code
   that asks for proofs and on no other.

*Answered 2026-10-20 (Gilbert), questions 1 and 3:*

- **D799 · The checker holds `Int` to 32 bits and gives each `+` and `-` an
  obligation to stay inside them (M1).** Not unbounded integers, which the
  census's defects show unsound, and not bit vectors.
- **D800 · An obligation is raised only where a refinement depends on the
  value.** Arithmetic that feeds no refined fact wraps as it does today and
  is checked for nothing.

- **D801 · No cap on lengths, for now.** A length can be anything `Int`
  holds, so the checker refuses a sum of two positions or two lengths it
  cannot bound, `(lo + hi) // 2`, `at + 8 <= length` with only `at <=
  length` known, `length a + length b`, and its error names the sum and
  offers the form that cannot wrap: `lo + (hi - lo) // 2`, `at <= length -
  8`. The reason (Gilbert asked why a bound at all): the cap buys room in
  `Int` for two in-range values to be added, at the price of a new limit on
  every value and a runtime check to keep the checker's premise true; the
  rewrites it saves are few in the code measured (§RF8.1), and a cap can be
  added once a program shows they are common, where removing one that
  programs rely on could not. To look at again after the native
  application, with its count of refused sums.

## RF9 · The solver

**A decision procedure for linear integer arithmetic written in Geng is
practical: a prototype of Pugh's Omega test, 1,078 lines, answers every one of
§RF8's 146 conditions as Z3 does, at 0.1 ms a condition natively and 0.38 ms
on node, against Z3's 0.17 ms in one session and 14 ms as a process. On 2,000
random problems built to reach the test's hard cases it agrees with Z3 on all
1,981 it decides and leaves 19 undecided, which a checker refuses as "could
not decide". Z3 as a dependency is a 40 MB binary per platform, more than
the compiler. Leaning: write the procedure in Geng, and keep Z3 as the
oracle a gate holds it to, not as something a user installs.**

The prototype is `bench/refine/lia/`: `src/Omega.geng` is the test,
`src/Smt.geng` reads the SMT-LIB subset `models.py` writes and splits its
`or`s, `src/Main.geng` runs a file, and `fuzz.py` is the random comparison.
It is built natively with `geng make` and needs `os` and `gren-bignum`.

### RF9.1 · What a dependency costs

| | size | what it brings |
|---|---|---|
| Z3 5.1.0, nixpkgs | 39.8 MB binary; 89 MB with what it links (`libstdc++`, glibc) | MIT |
| cvc5 1.4.0, nixpkgs | 0.5 MB binary and 36 MB of libraries; 92 MB with GMP and libpoly | BSD |
| `z3-solver` 5.3.1 on npm, Z3 as WebAssembly | 35.5 MB unpacked | MIT |
| for comparison: the fork's `geng` and `app` | 35.8 MB and 4.9 MB | |

Each would also be a second thing to keep in step across platforms and
versions: a process to find and start (10 ms for an empty Z3 run), or a
library to load through an FFI the CLI does not have, on node or natively.

### RF9.2 · The prototype

Pugh's Omega test (1991), as published: equalities first, each solved for a
variable with coefficient ±1 or given one by the "mod hat" step; a pair of
opposite inequalities taken as an equality; then the inequalities lose one
variable at a time, exactly by Fourier–Motzkin when every lower or every
upper bound has coefficient 1, otherwise through the real shadow (no
solution there, none at all), the dark shadow (one there, one in the
integers) and the grey shadow's splinters. Coefficients are `gren-bignum`'s
exact `BigInt`s. `div` by a constant becomes a fresh variable with two
inequalities; `or` is split one branch at a time. A grey shadow of more than
4,096 splinters answers `unknown` rather than run on.

Two faults were found and fixed while it was measured, both worth knowing for
the real one: a `div`'s side conditions have to go out of scope with the
assertion that made them, or every earlier problem's constraints accumulate on
the next and Fourier–Motzkin runs out of memory (4 GB in 49 s); and an
equality has to stay one, since as two inequalities its non-unit
coefficients send it through the shadows, which branch three ways a
variable.

### RF9.3 · Is it right

- **§RF8's 146 linear conditions**: the same answer as Z3 on every one, 21
  satisfiable and 125 not.
- **2,000 random problems** (`fuzz.py`, seeds 1 and 2): two to four bounded
  variables, one to five assertions of comparisons and equalities between
  sums with coefficients up to 40, a sixth with a `div`, some with `or` and
  `not`. Z3 decides all 2,000. The prototype decides 1,981, **all as Z3
  does**, and leaves 19: 5 `unknown` at the splinter budget and 14 past a
  5 s limit. Every one of the 19 has a coefficient between 28 and 40 and at
  least one `div`; 14 have an equality and 14 an `or` or `not`. The census's facts have coefficients of 1, with a
  2 from a midpoint and a 2²⁸ from the hex escape.

An undecided condition is a refused call, with the reason "could not
decide", so it is safe; whether real facts ever reach it is for a checker
over real Core to measure, not this prototype.

### RF9.4 · How fast

| | per condition |
|---|---|
| the prototype, natively | **0.10 ms** (146 conditions solved 201 times in 2.83 s, 0.02 s once) |
| the prototype on node | **0.38 ms** (11.2 s and 0.15 s) |
| Z3, one session with `push` and `pop` | 0.17 ms |
| cvc5, one session | 0.36 ms |
| Z3, a process a condition | 14.1 ms |

On node it is twice Z3 in one session, and since the CLI is node, that is the
number for a checker today: §RF8.4's 1,364 additions and subtractions, every
one an obligation, would be half a second. Nothing in the prototype is
tuned; its arithmetic is `BigInt` throughout where `Int64` would hold
almost every coefficient.

### RF9.5 · What it does not do

- **Sets.** The census's 45 membership facts need a theory of sets or
  arrays, which Z3 has and an Omega test does not. A first design leaves
  them out (§RF7.2); reaching them later is a second decision procedure, or
  the question this section answers asked again.
- **Counterexamples.** An error is better for showing the values that break
  it, "`at = 2147483645` makes `at + 4` wrap". Z3 gives a model; the Omega
  test can give one by solving back through its eliminations, which the
  prototype does not do.
- **A worst case.** The test is exponential in the worst case, and so is
  every complete procedure for the logic; the budget turns that into a
  refusal.

### RF9.6 · Questions for Gilbert

1. **The procedure written in Geng, rather than Z3 as a dependency?**
   Leaning: yes. It is fast enough, it is a thousand lines rather than
   40 MB, it answers alike on every target and every machine, and it moves to
   the self-hosted compiler with the rest of the checker.
2. **Z3 as the oracle a gate holds it to?** A `harness/` gate that writes the
   checker's conditions as SMT-LIB and demands Z3's answer for every one it
   decides, as `wire.py` holds the Core codec to a second one, with Z3 from
   nixpkgs as a development dependency only. Leaning: yes.
3. **Sets after RT1?** Leaning: yes, as §RF7.5 said, since 45 rows is the
   next class by size but none of the census's defects was one.

*Answered 2026-10-20 (Gilbert): all three as leaned.*

- **D802 · The checker's decision procedure is written in Geng**, a
  linear-integer-arithmetic procedure on §RF9.2's lines, not a Z3 or cvc5
  dependency.
- **D803 · Z3 is the oracle a gate holds it to**, from nixpkgs as a
  development dependency only: every condition the checker decides is also
  put to Z3, and a disagreement fails the gate.
- **D804 · Set reasoning comes after the first design.** The census's
  membership facts stay as they are until RT1 is built and measured.

## RF10 · Loops

**Over the lowered Core of 214 modules, liquid inference with nine kinds of
candidate fact finds the invariant for most of `core`'s loops by itself:
of the 34 reads `core` makes without a bounds check, 23 are proved, 2 by the
path's own tests and 21 once the loop's inferred invariant is added, with no
annotation written. Of the 11 left, 3 are helpers whose caller makes the
check, so their argument needs a refinement an author writes; the other 8
are one callback and two loops whose bound is a `min` the inference does not
follow. In the rest of the code, a read in a loop is mostly `Array.get`
used as the loop's own test: 38 of 72 end the loop on `Nothing`, which is
right and needs no refinement. The whole run, 6,813 solver calls, takes 2.3
seconds.**

`bench/refine/loops/loops.py` is the measurement; it reads a
`GENG_DUMP_CORE` directory and asks Z3 (D803's oracle; the procedure itself
would be §RF9's). It is a model of a checker, not one: §RF10.4 says what it
does not see.

### RF10.1 · What is measured

A **read** is `Array.get i a` or `Bytes.get i b`, which answer `Maybe`, or
`core`'s unchecked `arr_get`, `bytes_get_u8` and `tr_get`, directly or
through a one-primitive wrapper such as `Array.unsafeGet`. Its goal is
`0 <= i < length c`, what a refined `getProven` would ask.

**Facts** are read as a checker would read them from Core:

- the path: each `case` on a `Bool` above the read, its test as linear
  arithmetic where it is one, `&&`, `||` and `not` included, through `core`'s
  wrappers; each `let` that binds an `Int` to a linear term or to a `min` or
  `max` of two; containers named through `let`s and record fields;
- a loop's **inferred invariant**, by Houdini's method: for a function that
  calls itself, every candidate fact over its parameters from a fixed set,
  kept only while every call that enters the loop establishes it and every
  recursive call keeps it, until nothing changes. An entry that is itself
  inside a loop has that loop's invariant too. The candidates, for `Int`
  parameters `x`, `y` and container parameters `c`, `d`: `0 <= x`, `0 < x`,
  `x <= length c`, `x < length c`, `x == length c`, `x <= y`, `x < y`,
  `x == y`, `length c == length d`. `0 < x` was added after the first run,
  for `Array.runEnd`'s read at `at - 1`.

Each read is `path`, `loop` or open, and an open read is classed by why.

### RF10.2 · The unchecked reads

These are the reads a refined primitive would have to see proved, since
nothing checks them at run time.

| | reads |
|---|---|
| proved by the path's own tests | 2 |
| proved with the loop's inferred invariant | **21** |
| open: the function is a helper whose caller checks (`Bytes.Decode.byte`, `Bytes.byteAt`, `Array.Builder.get`) | 3 |
| open: the read is in an `Array.initialize` callback (`Bytes.toArray`) | 1 |
| open: the loop's bound is a `min` of three lengths (`Array.map3Help`) | 3 |
| open: the bound comes through an inline `min` at an entry inside another loop (`Array.mergeRuns`) | 4 |
| **all** | **34** |

The 27 reads the invariant proves, unchecked and `Maybe` together, are in
`Array`'s `foldlHelp`, `foldrHelp`, `indexedFoldlHelp`, `indexedFoldrHelp`,
`mapHelp`, `indexedMapHelp`, `map2Help`, `keepIfHelp`, `indexedKeepIfHelp`,
`partitionHelp`, `findFirstHelp`, `findLastHelp`, `reverseHelp`,
`flattenHelp`, `mapAndFlattenHelp`, `pushAll`, `runEnd` and
`Builder.appendHelp`, `Bytes.flattenFrom`, `Json.Decode`'s `arrayHelp`,
`oneOfHelp` and `pairsHelp`, `Json.Value`'s `hasDuplicate` and `seenBefore`,
and `Os.Path.lastDot`; the inferred invariant is what an author
would write, `0 <= index`, `index <= len`, `len == length array`.

The 3 helpers are the census's "the caller checked" case (§RF7.2), and an
argument refinement is the design's answer for them, not inference. The 8
others are within reach of a richer reader: `min` of three as two `min`s,
and a `min` in an argument as in a `let`; and a callback's index refined
from `Array.initialize`'s signature.

### RF10.3 · The reads that answer `Maybe`

| | reads |
|---|---|
| proved by the path | 5 |
| proved with the loop's invariant | 6 |
| in a loop, and its `Nothing` ends the loop | 38 |
| in a loop, open for another reason | 28 |
| index or container not linear (a call, a `String` position) | 28 |
| not in a loop | 131 |
| **all** | **236** |

**The Gren idiom is to let `get` be the loop's test**: `when Array.get i a
is Nothing -> done`. A refined `getProven` does not apply to those and is not
wanted; the program stays as it is. Of the 28 open for another reason, most
are the same idiom with two reads matched at once (`{ a = get i xs, b = get
i ys }`), which the measurement does not recognise; the rest look ahead
(`get (index + 1)`, where `Nothing` is truncated input, a real case) or read
fixed positions of an argument array, a structural fact.

**One of them is the census's formatter defect.** For
`compareBinopLevels` the inference keeps `level < length levelsA` and cannot
keep `0 <= level`, because the loop counts below 0, which is why
`Array.get -1` let it run on (§RF7.4). A refined read there would have been
refused, at that call, with that fact missing.

The 131 outside loops are reads whose index comes from the function's
arguments or from another function's result: what makes them safe, when they
are, is an argument refinement or a result refinement, the census's subject.

### RF10.4 · What the measurement does not see

- **Facts across functions** other than a loop's entries in the same module:
  a result's refinement, a caller's argument, a measure of a result
  (`Array.pushLast` adding one to a length).
- **Qualifiers from the program**: Liquid Haskell also draws candidates from
  the comparisons the code makes; this uses a fixed set. That would reach
  `mergeRuns`' `hi <= length src`.
- **Overflow obligations** (D799): the arithmetic here is exact within
  `Int`'s range, which §RF8 measured separately.
- Mutual recursion, and loops written with `Array.foldl` or `Array.range`
  rather than recursion, which have no index to infer for.

### RF10.5 · Questions for Gilbert

1. **Infer loop invariants, and ask authors only for argument and result
   refinements?** The measurement says inference over a fixed set of
   qualifiers finds what `core`'s loops need, with an entry that starts the
   loop in the same module. Leaning: yes, for a function that calls itself
   and is not exposed; an exposed function's arguments are its contract, so
   the author writes them.
2. **Candidates from the program's own comparisons as well as the fixed
   set?** Leaning: yes, as Liquid Haskell does, measured when the checker
   exists; it costs solver calls, which are 0.1 ms each in-session.

*Answered 2026-10-20 (Gilbert): both as leaned.*

- **D805 · Loop invariants are inferred; authors write argument and result
  refinements.** A function that calls itself and is not exposed has its
  parameters' facts inferred by §RF10's method; an exposed function's
  arguments and results are its contract and are written.
- **D806 · Candidate facts come from the program's own comparisons as well
  as a fixed set**, as Liquid Haskell's qualifiers do, measured when the
  checker exists.

## RF11 · Refinements in a published interface

**Few refinements reach a package's interface: of the 119 census sites the
first design reaches, 14 are inside an exposed function and the other 105 in
private functions, unexposed modules or applications. Those that do are a
contract other packages are checked against, so a release that changes one
has a semver magnitude, and the solver decides it by entailment: an argument
refinement that asks no more, or a result refinement that promises no less,
is compatible. Nine before-and-after cases come out as the rules intend.
Today's check calls any changed signature MAJOR and would see none of
this, since the erased types are the same.**

### RF11.1 · How the interface is compared today

`geng package diff`, `bump` and `validate` compare two versions'
documentation (`builder/src/Deps/Diff.hs`): each exposed value's type,
union, alias and operator, matched by name. A value whose type changed at all
is MAJOR, an added one MINOR, and a type variable renamed is not a change.
There is no ordering between two types, so no change to a signature is
compatible: it is equal or it is MAJOR. A refinement is erased before the
types this compares (§RF3), so a refinement could tighten and the check
would say PATCH.

### RF11.2 · How much of the surface is published

For each census site (§RF7) that RT1 reaches, the function it is in, and
whether that function is part of a package's interface:

| where | sites |
|---|---|
| a module the package does not expose | 61 |
| a private function of an exposed module | 36 |
| an exposed function | 14 |
| application code | 8 |
| **all** | **119** |

The 14 are a ceiling. In some the fact is about the function's own
argument, which makes it a published refinement: `Toml.Literal.key` and
`Toml.Edit.set` need a non-empty path, `oneOfArgs` a non-empty array. In
others it is internal to the body: `PackageName.fromString`'s comes from its
own `String.split`. Add to them the new APIs refinements exist for, such as
`Bytes.getProven` (§RF1). The measures the 119 use are all `core`'s:
`Array.length`, `Bytes.length`, `String.length`, `Dict.count`.

### RF11.3 · What a published refinement is

- **It lives in the package's Core**, as every refinement does (§RF3), and
  a caller in another package is checked against the callee's Core, which
  the shared cache holds for every version (D101). `.greni` is unchanged.
- **The package's own build proves its body** against it, as the checker
  proves any function; a dependency is compiled from source by the user's
  compiler, so nothing published is taken on trust.
- **It may name only the function's arguments, literals and `core`'s
  measures** in the first design. A predicate naming a private function
  could not be checked by a caller who cannot see it, and one naming a
  package's own function as a measure would need that function's meaning
  frozen across releases, which semver has no way to say.
- **Its arithmetic is exact.** A refinement is erased and never run, so its
  `+` cannot wrap; D799's obligations are on the program's arithmetic, which
  the checker proves meets the refinement. So `at + 4 <= length b` and
  `at <= length b - 4` are the same refinement, and an author writes the
  one that reads best.
- **The documentation shows it**, as written in the signature, since it is
  the call's precondition.

### RF11.4 · The semver rule, by entailment

| change | compatible when | magnitude |
|---|---|---|
| an argument refinement | old implies new: it asks no more of a caller | MINOR, or PATCH when each implies the other; otherwise MAJOR |
| a result refinement | new implies old: it promises no less | MINOR, or PATCH both ways; otherwise MAJOR |
| an argument refinement added | never (`true` implies nothing) | MAJOR |
| an argument refinement removed | always | MINOR |
| a result refinement added | always | MINOR |
| a result refinement removed | never | MAJOR |
| the solver cannot decide | | MAJOR |

`bench/refine/semver/cases.py` decides nine cases with Z3 (which D802's
procedure would replace):

| case | old ⇒ new | new ⇒ old | magnitude |
|---|---|---|---|
| `getProven`'s `0 <= i && i < len` written `0 <= i && i <= len - 1` | yes | yes | PATCH |
| `getProven` allowing a negative index from the end, `-len <= i` | yes | no | MINOR |
| `getProven` keeping back the last four bytes, `i < len - 4` | no | yes | MAJOR |
| an argument refinement added | no | yes | MAJOR |
| an argument refinement removed | yes | no | MINOR |
| `fixed32`'s `at <= len - 4` written `at + 4 <= len` | yes | yes | PATCH |
| a result `1 <= r` strengthened to `1 <= r <= n` | no | yes | MINOR |
| a result `1 <= r <= n` weakened to `0 <= r` | yes | no | MAJOR |
| `i < len` replaced by `0 <= i` | no | no | MAJOR |

**Where it runs.** The type diff stays in Haskell, where the
documentation is; the refinement comparison runs in the Geng CLI, over both
versions' Core, with the checker's own procedure, and raises the magnitude
the Haskell diff reports. A value whose erased type changed is MAJOR
already, so only values whose types are equal need comparing.

### RF11.5 · Questions for Gilbert

1. **The semver rule by entailment (§RF11.4), and MAJOR when it cannot be
   decided?** Leaning: yes.
2. **A published refinement names only arguments, literals and `core`'s
   measures, in the first design?** Leaning: yes; the census needs nothing
   more, and a package's own measures can come with a rule for their
   stability later.
3. **A refinement's arithmetic is exact, not wrapping?** Leaning: yes; it
   follows from erasure, and it lets the form that reads best be written.
4. **The refinement half of the diff in the Geng CLI, over Core, and the
   documentation printing the refinement as written?** Leaning: yes.

*Answered 2026-10-20 (Gilbert): all four as leaned.*

- **D807 · A published refinement's change has the magnitude entailment
  gives it (§RF11.4)**, and MAJOR when the procedure cannot decide.
- **D808 · A published refinement names only the function's arguments,
  literals and `core`'s measures**, in the first design.
- **D809 · A refinement's arithmetic is exact.** It is erased and never run;
  D799's obligations are on the program's arithmetic.
- **D810 · The refinement half of the semver check runs in the Geng CLI over
  both versions' Core**, raising the Haskell diff's magnitude, and the
  documentation prints a refinement as written.

## RF12 · The errors

**The register's bar is an error that names the call and the fact, with the
facts the checker had there. Everything such an error needs is at hand: the
call's span and each fact's origin are in Core (§RF1), and the Geng
procedure, given models, supplies the values that break the fact. It now
returns one for every satisfiable condition, and Z3 confirms all 1,513
returned over two seeds of the random comparison; each value is the one
nearest 0 its bounds allow, so a message says `level = -1` and not the
bottom of `Int`. Four drafts on the census's own sites follow.**

### RF12.1 · What an error is made of

| part | where it comes from |
|---|---|
| what is required, as written | the callee's refinement, carried in Core with its source text |
| the call, with its line and a caret under the expression | the `app`'s span, or for an obligation the `+`'s (§RF2) |
| what is known there, each with its origin | each path test's span ("from the test on line 393"), an argument refinement ("from the refinement on `offset`"), an inferred invariant ("inferred for the loop `compareBinopLevels`", D805) |
| values that break it | the procedure's model (§RF12.2), its variables named back as the program wrote them: `len(data)` as `Bytes.length data` |
| what to write instead | only when a rewrite from a fixed list applies: a sum tested against a length as a difference, `(lo + hi) // 2` as `lo + (hi - lo) // 2` |

### RF12.2 · Counterexamples from the Geng procedure

The prototype (`bench/refine/lia`) now builds a model as it answers: an
equality's substituted variable takes its definition's value, a variable
eliminated by Fourier–Motzkin's exact case, the dark shadow or as bounded on
one side takes a value between its bounds, and a splinter's equality is part
of the problem it solves. `lia FILE 1 --model` prints `sat ((x 3) (y -1))`.

- **Right**: `fuzz.py` puts every model back into its problem and asks Z3.
  Seed 3: 749 models, all satisfy their problem; seed 4: 764, all satisfy.
  Answers are as before: no disagreement on any decided problem.
- **Readable**: between a variable's bounds the value nearest 0 is taken.
  `compareBinopLevels`' condition gave `level = -2147483648` before that and
  `level = -1` after.
- **The census's cases** (§RF8's M1 conditions): `at + 4` wraps with `at =
  2147483644`; `Bytes.Decode.bytes` breaks with `offset = 1`, `n =
  2147483647` and a one-byte input, its crash's reproduction exactly
  (§RF7.4); `lo + hi` wraps with `lo = 2`, `hi = 2147483646`; the fuzz
  weights with `w1 = 2147483647`, `w2 = 1`.

### RF12.3 · Four drafts

As the errors would read if these sites called refined reads; `getProven`'s
signature is for illustration, its syntax being §RF6's item 7.

The cursor's sum, `Protobuf/Wire.geng:264`:

```
-- ARITHMETIC MAY WRAP ------------------------------- src/Protobuf/Wire.geng

The test on line 264 decides whether `word64` may read eight bytes at `at`:

264|             if at + 8 > Bytes.length data then
                    ^^^^^^
and I cannot show that `at + 8` stays inside `Int`. What I know here:

    0 <= at                    from the refinement on `at`
    at <= Bytes.length data    from the refinement on `at`

With `Bytes.length data = 2147483640` and `at = 2147483640`, `at + 8` wraps
to -2147483648, the test is False, and `word64` reads past the end.

`at > Bytes.length data - 8` tests the same thing and cannot wrap.
```

The decoder's crash, `Bytes/Decode.geng:396`:

```
-- ARITHMETIC MAY WRAP -------------------------------- src/Bytes/Decode.geng

The test on line 396 decides whether `primSlice` may take `n` bytes from
`offset`:

396|       else if lt (primLength bites) (add offset n) then
                                         ^^^^^^^^^^^^^^
and I cannot show that `add offset n` stays inside `Int`. What I know here:

    0 <= n                       from the test on line 393
    0 <= offset                  from the refinement on `offset`
    offset <= primLength bites   from the refinement on `offset`

With `primLength bites = 1`, `offset = 1` and `n = 2147483647`, `add offset
n` wraps to -2147483648, the test is False, and `primSlice` is asked for the
bytes from 1 to -2147483648.

`lt (subtract (primLength bites) offset) n` tests the same thing and cannot
wrap.
```

The formatter's loop, `Compiler/Ast/Compare.geng:752`:

```
-- CANNOT SHOW A REFINEMENT ----------------- src/Compiler/Ast/Compare.geng

`getProven` reads inside the array it is given:

    getProven : (i : Int) -> (a : Array x where 0 <= i && i < Array.length a) -> x

and here I cannot show `0 <= level`:

752|     when { fst = Array.getProven level levelsA, snd = Array.getProven level levelsB } is
                                  ^^^^^
What I know here:

    level < Array.length levelsA   inferred for the loop `compareBinopLevels`
    level < Array.length levelsB   inferred for the loop `compareBinopLevels`

and nothing about `level` from below: the loop calls itself with `level - 1`,
and with `Array.length levelsA = 0` and `level = -1` it reads before the
start.
```

A condition the procedure gives up on:

```
-- CANNOT DECIDE A REFINEMENT --------------------------------- src/Main.geng

`getProven` reads inside the array it is given, and here I could not decide
whether `i < Array.length rows` holds:

41|         Array.getProven i rows
                        ^
The facts here need more cases than I try for one call. A test of `i`
against `Array.length rows` just before the call, or a function of its own
with the fact as a refinement, makes it one I can decide.
```

### RF12.4 · What is not measured

- **Whether people read them as meant.** The drafts are the census's own
  sites; the native application (D797) is where the first real ones will be
  read.
- **How many facts a real site has.** These have two or three; a site deep in
  a loop with many tests may have a dozen, and the message may need to show
  only those the counterexample breaks, which the model says.

### RF12.5 · Questions for Gilbert

1. **The five parts of §RF12.1**, and the counterexample nearest 0? Leaning:
   yes.
2. **Core carries each refinement's source text**, for errors and for the
   documentation (D810), rather than the checker printing Core back into
   Geng? Leaning: yes; printing Core loses the author's spelling, `at <=
   length b - 4` against `at + 4 <= length b` (D809).
3. **A rewrite is suggested only from a fixed list**, each one an
   equivalence the checker can prove (the difference for the sum, the safe
   midpoint), and otherwise none? Leaning: yes.

*Answered 2026-10-20 (Gilbert): all three as leaned.*

- **D811 · A refinement error has §RF12.1's five parts**, the requirement as
  written, the call, the facts known with their origins, a counterexample
  with each value the nearest 0 its bounds allow, and a rewrite when one
  applies.
- **D812 · Core carries each refinement's source text**, which errors and
  the documentation print.
- **D813 · A rewrite is suggested only from a fixed list** of equivalences
  the checker proves; otherwise the error suggests none.

## RF13 · The syntax

**A refinement is written on a named argument or result, `(i : Int where 0
<= i && i < Bytes.length b)`, and may name any argument of the same
signature, so Gren's data-last order costs nothing: `getProven`'s index comes
first and its fact names the bytes after it. The form is free today: both
parsers refuse `(b : Bytes)` in a type at the colon, so no program that
compiles now changes meaning. A predicate cannot be parsed by the expression
parser from inside the type parser, since in both parsers the expression
parser imports the type parser; a small predicate grammar in the type
parser avoids the cycle and is D808's content exactly.**

### RF13.1 · What both parsers do today

A module with `getProven : (b : Bytes) -> (i : Int where 0
<= i && i < Bytes.length b) -> Int`:

- `geng make`, the Haskell parser (`compiler/src/Parse/Type.hs`):
  "UNFINISHED PARENTHESES … I was expecting to see a closing parenthesis
  next", at the colon after `b`.
- `geng fmt`, the Geng parser (`compiler-common/src/Compiler/Parse/Type.geng`):
  "Expected ')'", at the same colon.

A parenthesised type is `(` type `)` in both, and a type that starts with a
lowercase name is a type variable, which a colon never follows. Gren has no
tuples, and a record type is written in braces, so `(name : Type ...)` reads
one way. `where` is reserved in both (§RF3) and appears only in `class` and
`instance` declarations.

### RF13.2 · The form

- **An argument**: `(name : Type)` names it; `(name : Type where predicate)`
  refines it.
- **The result**: the last arrow's target may be named and refined the same
  way, `-> (r : Array x where Array.length r == Array.length a + 1)`.
- **Scope**: a predicate may name any argument of the signature it is in,
  before or after it, and the result only in the result's own predicate. A
  call is checked when it is saturated, which Core makes explicit: a partial
  application is a lambda (C3), and the check is made at the call inside it.
- **Callbacks**: an argument of function type may name and refine its own
  arguments, which is §RF10's `Array.initialize` case.
- **Content**: arguments, integer literals, `core`'s measures applied to
  arguments, `+`, `-`, `*` by a literal, `<`, `<=`, `>`, `>=`, `==`, `/=`,
  `&&`, `||`, `not` and parentheses (D808); its arithmetic is exact (D809).
  (Widened 2026-11-08: `*` of two values, read as an atom of its own;
  `m4-refine-t1.md` TO19, Dnene21.)
- **Where**: a top-level signature or a `let`'s. A `let` loop's facts are
  inferred (D805), so its author writes one only to state more.
- **Not in the first design**: a refined type alias (§RF3: aliases are
  expanded before Core), a refined record field (the census's `Queue`
  invariant, §RF7.4), and a refinement on an expression's annotation (D358
  drops it).

### RF13.3 · The census's signatures, written

| function | signature |
|---|---|
| `core`'s read, index first as `Bytes.get` is | `getProven : (i : Int where 0 <= i && i < Bytes.length b) -> (b : Bytes) -> UInt8` |
| `Array`'s | `getProven : (i : Int where 0 <= i && i < Array.length a) -> (a : Array x) -> x` |
| a non-empty array's first | `firstOf : (a : Array x where Array.length a > 0) -> x` |
| `protobuf`'s fixed read (§RF7.4) | `fixed32 : (b : Bytes) -> (at : Int where 0 <= at && at + 4 <= Bytes.length b) -> Int` |
| `gren-toml`'s key (§RF7.4) | `key : (parts : Array String where Array.length parts > 0) -> String` |
| `gren-argparse`'s choice | `oneOfArgs : (parsers : Array (Parser a) where Array.length parsers > 0) -> Parser a` |
| a result refinement | `pushLast : x -> (a : Array x) -> (r : Array x where Array.length r == Array.length a + 1)` |
| a callback's index | `initialize : (n : Int where 0 <= n) -> ((i : Int where 0 <= i && i < n) -> x) -> Array x` |
| `core`'s helper whose caller checks (§RF10.2) | `byte : (bites : Bytes) -> (offset : Int where 0 <= offset && offset < Bytes.length bites) -> Int` |

`fixed32` writes the sum, which D809 makes the same refinement as the
difference, since a refinement's arithmetic does not wrap. They run from 53
to 96 columns; four fit in 80. `geng fmt` leaves a signature on one line
whatever its length (a 160-column one stays as written), so whether a
refined argument's predicate goes on a line of its own is the formatter's
question to settle when it learns the syntax.

### RF13.4 · The predicate grammar

```
predicate  = or
or         = and ( "||" and )*
and        = not ( "&&" not )*
not        = "not" not | compare | "(" predicate ")" | "True" | "False"
compare    = sum ( "<" | "<=" | ">" | ">=" | "==" | "/=" ) sum
sum        = product ( ( "+" | "-" ) product )*
product    = factor ( "*" factor )*        -- one side a literal, checked later
factor     = integer | name | measure name | "(" sum ")" | "-" factor
measure    = a qualified name: Array.length, Bytes.length, String.length,
             Dict.count, Set.size
```

Parsed in the type parser, of either compiler, it builds the AST's own
expression nodes (`Src.Expr`), so canonicalization, type checking and the
lowering treat a predicate as the expression it is, and Core carries it as
a `Bool` expression with its source text (D812). Writing it in the type
parser rather than threading the expression parser in is what keeps the two
modules acyclic; that it can say nothing D808 forbids is the other reason.
`fmt.py`'s gate holds the two parsers to the same reading (D86), and
`gren-format-lib` prints it.

### RF13.5 · Questions for Gilbert

1. **The form of §RF13.2**: a named argument or result with `where` inside
   its parentheses, naming any argument of the signature, callbacks
   included? Leaning: yes.
2. **The predicate grammar of §RF13.4, in the type parser of both
   compilers?** Leaning: yes.
3. **Refined type aliases, record fields and expression annotations after
   the first design?** Leaning: yes, after the native application has shown
   whether they are wanted.

*Answered 2026-10-20 (Gilbert): all three as leaned.*

- **D814 · A refinement is written on a named argument or result**,
  `(name : Type where predicate)`, and its predicate may name any argument
  of the same signature, before or after it; a callback's arguments and
  result may be refined the same way.
- **D815 · A predicate is read by its own grammar in the type parser** of
  both compilers, D808's content exactly, building ordinary expression
  nodes, so that the expression parser's import of the type parser is not
  turned into a cycle.
- **D816 · Refined type aliases, record fields and expression annotations
  wait** until the native application has shown whether they are wanted;
  the first design refines only a signature's arguments and result.

## RF14 · The order of the work

What building D797–D816 would take, in the order each step needs the one
before it, so that the decisions can be weighed as one piece. Each step is
held to the gates as the rest of the compiler is; none is started.

| step | what | where |
|---|---|---|
| 1 | the syntax: §RF13's form and predicate grammar | both parsers, `gren-format-lib`; `fmt.py`, `fmt-fuzz.py` |
| 2 | names and types: a predicate's names resolved, the predicate checked as a `Bool` | canonicalize, the type checker |
| 3 | into Core: a refinement field on `Binder` with its expression and source text; schema v8 | the lowering, `Core.Wire`, `core-wire`, `wire.py`, `core-golden.py` |
| 4 | the checker: conditions from lowered Core (§RF2's table), the Omega procedure (D802) with models, loop inference (D805, D806), D799's obligations | a Geng package the CLI runs after the Haskell process, over `.grenc` (§RF4) |
| 5 | the oracle gate: every condition the checker decides put to Z3 (D803) | `harness/`, Z3 from nixpkgs |
| 6 | the errors: D811's five parts, D813's rewrites | the checker |
| 7 | `core`'s refined API: `getProven` for `Bytes` and `Array` and the rest, its primitives' refinements trusted | `core` |
| 8 | semver: D807's rule in the CLI over two versions' Core (D810), and the documentation printing refinements | `geng package diff`, `bump`, `validate` |

The census's defects (§RF7.4) are not in this list: each is fixed or left on
its own, and the `Bytes.Decode` crash first. §RF15 does that.

Step 1 is built (§RF16, D819, D820), step 2 (§RF17, D821–D823), and step 3 (§RF18, D824, D825). Step 4 is built in five pieces (§RF19, D826–D829): the solver, the conditions, the obligations, loop invariants and the refusal (§RF20–§RF24, D830–D835). Step 5, the oracle gate, is built (§RF25, D836–D838), and step 6, the errors (§RF26, D839–D844). Step 7 is built in two pieces: `core`'s primitives refined and every goal `core` owes proved (§RF27, D845–D852), and the API (§RF28, D853). Step 8, semver, is built (§RF29, D854–D856): every step is. A package's own goals are checked by `geng make` in it and by `validate` (§RF31, D858–D861).

## RF15 · The census's defects, fixed

Built 2026-10-20, at Gilbert's word ("fix the census bugs"), before any of
§RF14. Each row of §RF7.4 is fixed, or settled as no defect, here; nothing
waits on a refinement. Where a fix reads the length that is left rather than
forming a sum, it is the rewrite §RF8.3 proves under every model,
`n <= length - offset` for `offset + n <= length`.

| census row | fix | held by |
|---|---|---|
| `core` `Bytes.Decode.bytes`, `sized` | test `length - offset < n` over `i32_sub`; `0 <= offset <= length`, so it cannot wrap | `accept/bytes-decode-length-wrap`, new: five rows, `bytes`, `string` and a read after them at 2³¹ − 1. Without the fix it exits 1 on node and the BEAM and 127 natively |
| `gren-format-lib` `compareBinopLevels` | stop at `level < 0`; on `geng` and on the library's `main`, whose stock `Array.get` is `array.at(index)` and so reads `-1` as the last element too | `geng fmt --check` on `x24 + (x23 + (… (x0)))`: 6.04 s before, 0.23 s after; at depth 200, 0.36 s. `main`'s 415 tests pass |
| `protobuf` `lengthEnd + length` | `Wire.delimitedEnd`: the end, or one past the input when the payload runs past it, so the body refuses it as `InputEnded` exactly as an overrun that does not wrap; the unknown-field skip tests `length > Bytes.length data - lengthEnd` | `accept/protobuf-edges`, four rows: a packed field, a submessage, a string and an unknown field of length 2³¹ − 1 are each `InputEnded` |
| compiler `Proto/Lexer.geng` `\U` | refuse `code < 0` beside `> 0x10FFFF`: eight digits past `7FFFFFFF` are negative in an `Int` | `corpus/proto/reject/unicode-escape-wrap` |
| `test` `Fuzz.frequency` | the roll is an index, so `rollDice` is bounded by the last index rather than the weights' sum less one; a whole weight past 2³¹ − 1 takes the `Float` path, which `Math.round` could not answer | `test`'s suite, three new tests |
| the CLI's `Maybe.withDefault "" (Bytes.toString …)` | D817 | — |
| `gren-toml` `Toml.Edit.set []`, `Toml.Literal.key []` | D818 | `gren-toml`'s suite, two new tests, on `geng` and on the library's `main` |
| `gren-diff` empty-side hunk header | an empty side starts at 0. With three lines of context a side has no line in a hunk only when the file has none, and GNU diff writes `-0,0` and `+0,0` there | `gren-diff`'s suite, two new tests, against GNU diff's output, on `geng` and on the library's `main`, whose tests now build with Gren 0.6.6 |
| `compiler-common` `SemanticVersion.fromString` | carried in the fork: each part is read and refused on its own. Stock's report stays as it is, not filed | `compiler-common`'s suite, one new test |
| `os` `Os.Process` captured-output limit (§RF8.3's fifth wrap) | `Bytes.length piece > limit - count`, since `count <= limit` | latent: a pipe does not deliver a 2 GiB piece. Read, not run |
| C backend `fieldTypes` (*unsure*) | `recordFieldTypes` unwraps a `TForall` as `recordLayout` beside it does, so a record pattern's fields are never typed `{}` under one | read; the corpus and the native suites unchanged |
| BEAM backend `taskArg` (*unsure*) | **no defect.** Core's function types are collapsed maximally, aliases included (`Core/Lower/Type.hs`, C3), so an impure extern's `Task` is its one `TFun`'s result. `Inbound.flatten`'s nesting comes from a type variable substituted with a function, which cannot sit where an extern's `Task` is | — |
| compiler `upToNextBreaking` at 2³¹ − 1 | left, as §RF7.4 says: it falls back to an exact range | — |
| `node` `HttpServer` IPv6 `Host` | left: upstream `url#7` | — |

- **D817 · The CLI refuses a TOML file that is not UTF-8 and reads git's
  output lossily.** The user's `config.toml`, `geng.lock` and the manifest
  that `geng package install` and `uninstall` rewrite are TOML, which is
  UTF-8 by definition, so each is refused with the path and "The file is not
  UTF-8, which TOML requires" where it read as empty: one Latin-1 comment
  dropped every `[sources]` override, and a manifest was written back empty.
  `config.toml` that cannot be read for any reason but its absence is now
  refused as well, as `geng.lock` already was. An extern module under
  `src/Ext` that is not UTF-8 stops a BEAM build with its path where it gave
  no rows. Git's output, `ls-remote --tags` above all, is read with
  `Bytes.toStringLossy`: a tag name that is not UTF-8 is not a version tag
  either way, and reading it strictly hid every other tag. git's `stderr` in
  a failure report is read the same way, where it was dropped.
- **D818 · An empty path names no key in `gren-toml`.** `Toml.Edit.set []`
  and `respell []` answer the document unchanged, where they wrote a
  top-level `"" = …`; the key `""` is the path `[ "" ]`. `Toml.Literal.key`
  keeps its type and answers `""` for `[]`, now documented: a non-empty
  argument is what an RT1 refinement would ask for, and changing the type
  is a major version for a package that is Gilbert's to bump.

**Gates.** All thirteen, beside each other, in 3,367 s: `run`'s 3,468
case-runs with the same 55 diverges, twelve more than `m3-js-inline.md`'s 3,456 for the
one new case; `optimize`'s 624 with 4; suites 38 of 38, with `test` at 397,
`compiler-common` at 470, `gren-toml` at 268 and `gren-diff` at 12; embed
138 of 145 with 7 skipped; proto 32; scaling with its 87 expected flags and
no failures. Three failed the first time and pass on their own afterwards:
`core-golden` and `beam`'s link check, whose goldens moved only in
`core.Bytes.Decode`, `Protobuf.Wire` and `Protobuf.Decode` (one binding
more, `sub` and `delimitedEnd`) and in `protobuf-edges`' new rows, and were
re-recorded; `fmt`, on `Os/Process.geng` and the two `bench/refine/lia`
sources the survey's commits had left unformatted, layout only. `beam`'s
two timing rows that failed beside the other gates, a `sys` call during a
sleep and a parent's shutdown, held when it ran alone. `gren-format-lib`'s
own suite is 391 on `geng`.

## RF16 · Step 1 built: the syntax

Built 2026-10-20, §RF14's first step, at Gilbert's word ("start step 1 with
both leanings"). Both parsers read §RF13's form, the formatter prints it, and
`geng make` refuses it, so nothing that is read is yet checked, and nothing
that compiles changes meaning. `docs/user/refinements.md` is a first draft of
the page a user would read, written from §RF11–§RF13 before the checker
exists, so that the design can be weighed as a user meets it.

- **D819 · `geng make` refuses a named or a refined type until refinements
  are checked.** Each is an error at canonicalization, `REFINEMENTS NOT
  CHECKED YET` or `NAMED ARGUMENTS NOT CHECKED YET`, one a named type, with
  its region, rather than being dropped: a refinement that compiles and is
  not checked would read as a promise kept. A bare name is refused too,
  since a name nothing reads looks as if it meant something. The refusal is
  in every position a type is written; D816's later positions are refused
  for a different reason from step 2 on, and say so then.
- **D820 · The formatter keeps a named or refined type on one line,** as it
  keeps every signature on one, whatever its length; a predicate written
  across rows comes back on one row. How a long one breaks is the
  formatter's to settle when signatures do. A signature broken before each
  `->` stays broken, with each refined argument a segment.

### RF16.1 · What was built

| where | what |
|---|---|
| fork, `Parse/Type.hs` | after a `(`, a lowercase name and a colon, looked at under `lookAhead` and never consumed, mean a named type, so `(a -> b)` is unchanged; then the type, an optional `where` and the predicate (`namedType`, `chain`, `operand`) |
| fork, `AST/Source.hs` | `TNamed (Located Name) Type (Maybe Expr)`; the walkers that look through `TParens` look through it |
| fork, `Reporting/Error/Syntax.hs` | `TParenthesisPredicate`, reported as `BAD REFINEMENT` with what a predicate may hold |
| fork, `Canonicalize/Type.hs` | `RefinementNotChecked`, D819 |
| `compiler-common` | `AST.TNamed { name, type_, refinement }`, `refinement : Maybe { whereAt, predicate }`; the same grammar in `Compiler.Parse.Type` (`parenthesized`, `named`, `predicate`), and `Type.BadRefinement` |
| `gren-format-lib` | `InsertTypes` prints a named type in its parentheses, `name : Type where predicate`, the predicate a flow of leaves; `Compare` and the JSON encoder carry it |
| `gren-format` | `ShiftPositions` moves it; `RemoveUnusedImports` counts a measure's module as used, so `import Bytes` used only in `Bytes.length b` stays |

**The grammar as built.** The content is D808's and the parsers refuse
anything else where it stands: a float, an operator outside the list, a
constructor other than `True` and `False`. The operators are read as a chain,
as each parser's expression parser reads one, flat in the Haskell AST and
nested to the left in Geng's, and given their precedence where every chain
is, rather than by §RF13.4's layers. A predicate is then the expression it
would be anywhere else, which is D815's point. What the layers also said,
that `a < b < c` has no meaning and that a `*` needs a literal side, is for
step 2's type check and the checker, which have to say it with a reason.
Which qualified names are measures is also step 2's question, since only
the imports say what `Bytes.length` is. §RF7, §RF11 and §RF13.4 name two that
`core` does not have: a `String`'s size is `String.count` and a `Set`'s is
`Set.count`, not `String.length` and `Set.size`. A unary `-` is glued to its operand
in both parsers, as in expressions, so `- 1` is refused.

**Two findings while building it.**

1. In the Haskell parser, `Space.chompAndCheckIndent` succeeds as having
   consumed input even when it chomps nothing. Inside the choice that looks
   for the next operator, the `)` ending `i < Bytes.length b)` was then an
   error rather than the end. The space is chomped before the choice, as
   `expression` chomps before its `->`. `reject/refinement-not-checked-yet`
   found it.
2. The `where` keyword had no position in Geng's AST, so the formatter
   anchored it at the end of the type, as it anchors `:` and `->`. A comment
   written between a multi-line record and the `where` then sorted after the
   keyword and moved again on the next pass. Four cells of the comment
   matrix found it (`tyRecord2` in a refined argument, a line or multi-line
   comment, before or after). The AST now carries `whereAt`, and the
   keyword is a real token.

### RF16.2 · What holds it

| check | count |
|---|---|
| `reject/refinement-not-checked-yet` | every form of §RF13.3: index-first `getProven`, a non-empty array, a result refinement, a callback's argument, and a predicate with `not`, unary `-`, `*`, `/=`, `True` and `False`. Both parsers read it; `geng make` gives nine errors, one a named type, six refined and three bare |
| `reject/named-argument-not-checked-yet` | a bare `(s : String)`, `NAMED ARGUMENTS NOT CHECKED YET` |
| `reject/refinement-float-literal`, `reject/refinement-operator-outside-grammar` | `"parses": false`: `BAD REFINEMENT` at the float and at the `\|>`, and `fmt.py` holds the formatter to refusing both |
| `gren-format-lib`'s `Refinements/RefinementLayout` | six signatures, spaced and broken badly, come back in one shape; 392 tests where 391 |
| `fuzz-idempotency.py` over that pair | a comment in each of 148 and 159 gaps, three kinds, and at 13 declaration ends: no finding |
| `matrix-syntax.py --geng` | three constructs, `(n : Int)`, `(n : Int where 0 <= n)` and `(a : Array Int where Array.length a > 0)`, in every type context, and every type inside a refinement: 159 cells, all pass |
| the same with `--comments` | 6,546 cells: 6,509 pass and 37 do not parse, each a comment glued in front of a definition's name at column 1, which every construct has |
| `gen-random.py`, the gate's 300 seeds | 150 named or refined types among the modules, drawn from a stream of their own so each seed makes the module it made before, with some types wrapped; all 300 clean |

**Gates.** All fourteen, `fmt-fuzz` among them since the syntax changed,
beside each other in 4,063 s. `run` has 3,516 case-runs, 48 more than §RF15's
3,468 for the four new reject cases on twelve targets, with the same 55
diverges. `optimize` has 624 with 4, and suites are 38 of 38. `fmt` changed
no Core, and its checks 1 to 3 now cover the four cases, the two `"parses":
false` ones refused by the formatter too. `fmt-fuzz` passes its 4 fuzzers.
`core-golden`, `cache`, `wire`, `embed` and `scaling` did not move, since no
Core changed. Two gates failed beside the others and passed alone. `beam`'s
four timing rows, a `sys` call during a sleep or a call and a parent's
shutdown, are the ones registered as failing under load. `run` had one case,
`reject/extern-erlang-function-name` on `geng-hs`, whose report lost its last
line, the "Detected problems" tally. It passed on every target alone and is
registered (`open-items.md`, M4), since it has nothing to do with this step.

## RF17 · Step 2 built: names and types

Built 2026-10-21, §RF14's second step, at Gilbert's word ("step 2: resolving
the names a predicate uses and checking that it's a Bool"). **A signature's
names are resolved and its predicates type-checked as `Bool`s, by the
compiler's own canonicalizer and type checker, and only then is each named
or refined type refused as D819 refuses it.** Nothing that compiles changes
meaning, and every error a refinement can have before the checker exists is
now reported, with its reason, ahead of the refusal. The predicates carry
their node types, which step 3 needs to lower them.

- **D821 · A name that no refinement reads, and that is not refined itself,
  is refused** (`UNUSED NAME`). D819 refused every bare name, since a name
  nothing reads looks as if it meant something; once names resolve, a bare
  name another argument's predicate reads is what D814 has names for, and
  only one nothing reads is still refused, for D819's reason.
- **D822 · A predicate is about `Int`s.** A name it reads directly must be an
  `Int`, through an alias or not; an argument of any other type is read only
  through a measure. Its operators carry `Int` signatures in place of their
  classes', `+ - *` from two `Int`s to an `Int`, the six comparisons from
  two `Int`s to a `Bool`, `&&` and `||` on `Bool`s; and a comparison compares
  two sums, never two conditions, which is §RF13.4's `compare = sum op sum`.
  The checker reasons about 32-bit `Int`s (D799) and nothing else, so a
  `Float`, an `Int64` or a `Bool` read in a predicate would be a fact it
  cannot use. A consequence: an argument of type `UInt8` or `Bool` cannot be
  refined in the first design. *Superseded for the integer types by Dgmk15
  (`m4-refine-wrap.md` §WR15, 2026-11-15): a name may be any of the eight,
  each read with its own range, and the operators keep their classes'
  signatures, so a predicate is typed at whichever type its names are. A
  `Bool` is a condition since Dnene29; a comparison still compares two sums.*

The refusal moves with this step: D819's errors come after the type checker
rather than at canonicalization (`Compile.refuseRefinements`), one per named
type with the region of all of it, as before.

### RF17.1 · What was built

| where | what |
|---|---|
| fork, `AST/Canonical.hs` | `Refinement { region, path, name, type, predicate }`, the last field of `TypedDef`. The path is where in the signature's type the name is, `[Arg 1]`, `[Result]`, `[Arg 1, Arg 0]` for a callback's first argument, so it does not depend on how many patterns the definition takes; the type is the named type with the name taken off, and the annotation has no names in it, so nothing after canonicalization sees a named signature as different |
| fork, `Canonicalize/Type.hs` | `toSignature`, for a top-level or `let` signature: walks the arrows, each argument and the result a position, a callback's arguments and result positions of its own; checks each name occurs once, canonicalizes each predicate against the names it may see, and checks D821 and D822. Every other type goes through `canonicalize` with the place it is written, which refuses a name there (`MISPLACED REFINEMENT`) |
| fork, `Canonicalize/Binops.hs` | the precedence stepper, moved out of `Canonicalize.Expression` so a predicate's chain is resolved by the same code without an import cycle (D815's reason, one module down) |
| fork, `Type/Constrain/Expression.hs` | `constrainRefinements`: inside the definition's rigid variables, a `CLet` binds every name of the signature at its declared type and checks each predicate against `Bool`; both `TypedDef` cases, the recursive one included |
| fork, `Canonicalize/NodeId.hs` | predicates numbered after the definition's body, so a module that names nothing is numbered as it was, and walked by `nodes`, so `GENG_CHECK_NODE_TYPES` holds them to a recorded type |
| fork, `Compile.hs` | `refuseRefinements`, after the type checker and the node-type check |
| fork, `Reporting/Error/` | ten canonicalization errors (below) and a type-error context, "The refinement of `n` is not a condition" |

**What a predicate may name** (§RF13.2, as built): any argument of its own
arrows and of the arrows around them, before or after it; a result only in
that result's own predicate (`NAME OUT OF REACH`, "the arguments are what a
call is checked against, before there is a result"); a callback's arguments
only in the callback's own predicates (`NAME OUT OF REACH`, "it has a value
only when the callback is called"). A name is never resolved against the
values in scope: a top-level value or a local of the same name is `UNKNOWN
NAME IN REFINEMENT`, which lists the names the predicate can see. Two
positions with one name are a `NAME CLASH`.

**What a predicate may use**: a measure is resolved through the imports, so
`import Array as A` makes `A.length` a measure, and is held to the five of
D808 by the module and name it resolves to (`NOT A MEASURE`, which lists
them; `String.length`, the survey's slip, is one). `not`, `True`, `False`
and each operator must resolve to `core`'s `Basics` (`NOT CORE'S IN A
REFINEMENT`). A `*` needs a literal on one side, a literal's negation
counting (`NONLINEAR REFINEMENT`). These are the two rules §RF16 left to this
step, and `a < b < c` is the ordinary `infix non` error, as in any
expression.

**Where a name may not be written** (`MISPLACED REFINEMENT`, with the place):
a type alias, a record field and an expression annotation, which say D816;
a type's argument, `Array (n : Int)`, which names no value a function takes;
a variant's argument, a class method's signature, an instance head and a
bodiless extern's signature. An alias or a variant is refused while the
module's types are collected, so its error is the only one the module gets.

### RF17.2 · Two findings

1. **The stock message for `==` misled.** `(n < 0) /= (n > 9)` was first a
   type error, and the type checker's message for an `==` or `/=` whose sides
   differ assumes the operator is polymorphic: it said "The left side of
   (/=) is: Int", from the `Int` signature D822 gives the operator, when the
   left side is a `Bool`. The grammar already says a comparison compares
   sums, so that is now checked at canonicalization, `COMPARED CONDITIONS`,
   and a comparison's operands always type as `Int`: the message cannot be
   reached from a predicate.
2. **A `let`'s predicate cannot read the enclosing function's arguments.**
   §RF13.2 scopes a predicate to its own signature, and D808 to arguments,
   literals and measures, so in `sum a = let go : (i : Int where i <=
   Array.length a) -> …` the `a` is `UNKNOWN NAME IN REFINEMENT`
   (`reject/refinement-names`'s `local`). D805 infers a `let` loop's facts,
   so the author writes one only to state more, and §RF10's loops read the
   enclosing function's array in nearly every case. D808's reason, that a
   published refinement must be comparable across versions, does not reach
   a `let`, which is never published. A question for Gilbert below.

### RF17.3 · What holds it

All eight cases are skipped on stock (`refinement-syntax`), recorded for
`geng-hs`, and refused by the other eleven targets. Each was also built with
`GENG_CHECK_NODE_TYPES=1`, which holds every predicate node to a type.

| case | what it holds |
|---|---|
| `reject/refinement-not-checked-yet` | §RF13.3's forms, now resolved and type-checked, with an alias (`Index`) as a refined argument's type and a `let` signature, refused by D819 after the type checker: nine errors, two of them named types. `odd`'s predicate lost its `True /= False` (D822) and its unread `(f : …)` (D821) |
| `reject/named-argument-not-checked-yet` | a bare `(s : String)` read by the next argument's refinement: one named and one refined error |
| `reject/refinement-names` | a top-level value's name, a result read by an argument, a callback's argument read outside it, a name twice, a name nothing reads, and a `let` reading its function's argument: six errors |
| `reject/refinement-content` | a `String` read directly, `String.length` and `Bytes.foo`, `n * m`, and two conditions compared: six errors |
| `reject/refinement-type-errors` | `n + 1` as a predicate, `n && True`, and `Array.length` of `Bytes`: three type errors |
| `reject/refinement-misplaced` | a type's argument, a record field and an expression annotation |
| `reject/refinement-misplaced-alias`, `-variant` | a type alias, a variant's argument |

`fmt.py` reads all eight with both parsers and the formatter changes none.

The thirteen gates a non-syntax change needs pass, `run` at 3,588 case-runs,
§RF16's 3,516 and the six new cases on twelve targets, and the fork's 423
unit tests pass. `scaling` failed once beside the others, the BEAM's
`firstIndexOf-loop` on ASCII missing D750's expected flag; run alone three
times it raised that flag each time, and the second run instead flagged
`toArray` on emoji at 7.00 against a bound of 6, so it is those rows' BEAM
counts moving, not this change, which emits no new code. `fmt-fuzz` was not
run: the syntax did not change.

### RF17.4 · Questions for Gilbert

1. **May a `let` signature's predicate read names from outside its
   signature?** As built, it may not (finding 2). Two ways it could: (a) the
   names the enclosing signatures give, `sum : (a : Array Int) -> Int`,
   which is §RF13.2's scope rule extended outward and needs nothing from the
   checker; or (b) the enclosing function's argument variables, `a` in `sum
   a =`, which is how §RF10's loops are written and needs the checker to
   treat a pattern variable as the argument it binds. Leaning: (a), since it
   is the rule as it stands and costs one line, and (b) only if the native
   application writes many `let` refinements and finds naming the argument
   twice a burden.

   *Answered 2026-10-21: (a) ("Proceed with a."), built in §RF17.5 as D823.*

### RF17.5 · A `let`'s refinement reads the signatures around it

Built 2026-10-21, Gilbert's answer to §RF17.4.

- **D823 · A `let` signature's predicate may read an argument named by a
  signature around it, and no other name of one.** The enclosing
  signature names the argument, `sum : (a : Array Int) -> Int`, and the
  `let`'s predicate reads `a`, whatever the body's pattern calls it. Only an
  argument of the enclosing signature's own arrows: its result has no value
  until the body is done, and a callback's arguments none until it is
  called, so each is `NAME OUT OF REACH` with the message §RF17 gives it. A
  pattern variable is still never read (§RF17.4's (b)), so `sum : Array Int
  -> Int` with `Array.length arr` in the `let` is `UNKNOWN NAME IN
  REFINEMENT`. No signature gives a name a signature around it gives
  (`NAME CLASH`, "and so does a signature around it"), as no `let` may
  shadow a name in Gren: what a predicate read would otherwise depend on
  which was nearer, and the checker can map every name read to one argument
  of one definition. D821 counts a read from a `let` at any depth, so an
  argument named only for the `let`s to read is not unread.

§RF17.4 put (a) at one line. The lookup was about that; what cost more is
D821, which could no longer be checked when the signature was read, since a
`let` in the body may be the only reader, and so waits for the body.

| where | what |
|---|---|
| fork, `AST/Canonical.hs` | `Enclosing { def, name, path, type }`, a name a signature around a `let` gives; `Refinement` gains `_ref_enclosing`, the enclosing names its predicate reads, which step 3 lowers with the definition each belongs to |
| fork, `Canonicalize/Environment.hs` | `Env._signatures`, the names of the signatures around the point being canonicalized, outermost first, empty at the top level |
| fork, `Canonicalize/Type.hs` | `toSignature` takes the definition's name and returns a `Signature`: the annotation, the refinements, the environment for the body with this signature's names added, and the arguments no predicate of its own reads; `checkBody` refuses those that no `let` in the canonical body reads either. A name is looked up in its own signature first, then in the enclosing ones; a name that clashes with an enclosing one is refused before its predicate is read |
| fork, `Canonicalize/Expression.hs`, `Canonicalize/Module.hs` | a typed `let` and a top-level value canonicalize their body in the signature's environment and call `checkBody` after it |
| fork, `Type/Constrain/Expression.hs` | `constrainRefinements` binds the enclosing names a predicate reads beside the signature's own, at their declared types: an enclosing definition's type variables are already rigid in the inner one's scope, so `(xs : Array x)` is the outer `x` |

Measured with the scratch project's `GENG_CHECK_NODE_TYPES=1` build: a `let`
two deep reading an `Array x` and an `Int` from two levels out resolves,
types and is refused by D819 with every node typed, and `Bytes.length` of an
enclosing `Array x` is a type mismatch at the name.

| case | what it holds |
|---|---|
| `reject/refinement-enclosing` (new) | an inner signature giving an outer name again, an outer result read, an outer callback's argument read, and an outer argument no `let` reads: four errors |
| `reject/refinement-not-checked-yet` | `total`, whose `(a : Array Int)` only its `let`'s predicate reads: eleven errors where nine |
| `reject/refinement-type-errors` | `Bytes.length` of an enclosing `Array x`: four type errors where three |
| `reject/refinement-names` | `local`, a pattern variable read, is still refused; `UNKNOWN NAME IN REFINEMENT`'s text names the signatures around a `let` |

All thirteen gates a non-syntax change needs pass, `run` at 3,600 case-runs,
§RF17's 3,588 and the new case on twelve targets, and the fork's 423 unit
tests pass. `fmt-fuzz` was not run: the syntax did not change.

## RF18 · Step 3 built: into Core

Built 2026-10-21, §RF14's third step, at Gilbert's word ("Continue with step
3"). **Every signature that names an argument or its result is in the
module's Core: its definition's binder, and each name's place, type and
predicate, lowered as a body's expression is, with the predicate's source
text.** It is on the wire, read by all three codecs, dumped, and pinned by a
probe. D819 still refuses every refinement in a build, so the table reaches
Core only under a development switch until the checker exists.

- **D824 · The signatures are a table on `Module`, field 18, and the schema
  stays version 7.** §RF3 put the refinement on `Binder`, with a version 8,
  since an unknown field is a hard error. Two things say otherwise. The
  schema's own rule bumps the version only for "any change that is not a
  pure addition at an unused tag", and `Module.inline` (tag 16, D545) and
  `Module.aliases` (tag 17, D630) were both added under it at version 7; a
  reader older than the writer is not a case this tree has, since every
  reader is built with it and the cache's key fingerprints the compiler. And
  a field on `Binder` or `Bind` is in every binder: the fork builds one in
  over a hundred places across the lowering, the passes and the JavaScript
  generator, and the C and BEAM backends build `Geng.Core`'s `Bind` record in
  more, every one of which would have to carry or drop a field nothing after
  the checker reads. A table beside `defs` touches none of them, no pass sees
  it, and a backend drops it with the module, which is D797's erasure for
  free. A signature names its definition by the binder its `Bind` has, which
  is unique in a module because a binder's span is where its name is
  written; a `let`'s local function, a loop, is found the same way as a
  top-level one, which was §RF3's reason for `Binder`.
- **D825 · `GENG_UNCHECKED_REFINEMENTS=1` builds a module whose
  refinements nothing checks, rather than refuse it (D819).** A development
  switch, as `GENG_CHECK_NODE_TYPES` is: step 3's output has to be pinned
  before the checker that reads it exists, and a program built with it has
  promises nothing kept, which is D819's reason for refusing one. No corpus
  case can hold a refinement while every target refuses it, so the Core is
  pinned by a `core-golden` probe, `probe/refined-signatures`, which both
  `core-golden.py` and `wire.py` build with the switch. Step 4 retires it:
  the checker replaces the refusal.

### RF18.1 · What was built

| where | what |
|---|---|
| fork, `Parse/Type.hs`, `AST/Source.hs` | `withText` around a predicate's chain: the bytes from its first token to the end of its region, copied while the parse holds the source, comments included, whitespace as written (D812). `Src.TNamed`'s predicate carries them |
| fork, `AST/Canonical.hs`, `Canonicalize/Type.hs` | `Refinement._ref_source`. A predicate's operators keep their own annotations now: D822's `Int` signatures moved from the canonicalizer into the type checker (`Type.Constrain.Expression.atInt`), so the messages step 2 recorded are unchanged and the elaborator sees an operator as a body's |
| fork, `Type/Resolve.hs` | each predicate walked as a body's expression is, with no locals in scope, so every operator gets the witness it takes anywhere else |
| fork, `Core/AST.hs` | `Signature { binder, named }`, `Named { path, binder, predicate, source }`, `Step = StepArg Int \| StepResult`, and `Module._moduleSignatures` |
| fork, `Core/Lower/Expression.hs`, `Core/Lower/Module.hs` | `signatures`: every `TypedDef` with names among the module's values and the `let`s inside them, at any depth, sorted by where its binder starts. The binder is `definitionBinder`'s, shared with `quantified`, so a constrained definition's is quantified as its `Bind`'s is; each predicate is lowered by `expr` |
| fork, `Core/Pretty.hs` | a `signature` block between the externs and the bindings: the binder's name, where it starts and its type, then each name's path, type and quoted source, and its predicate as Core |
| fork, `Core/Wire/Encode.hs`, `Decode.hs` | tag 18, every span absolute (nothing in a signature is inside an `Expr`); the reader refuses signatures out of order or starting together, one naming nothing, names out of order, a name with no path, and source text without a predicate or the reverse |
| fork, `Compile.hs` | `GENG_UNCHECKED_REFINEMENTS` (D825) |
| fork, `tests/Core/WireSpec.hs` | a round trip of two signatures with every kind of step, and the seven refusals |
| `schema/geng/core/v7.proto` | `Module.signatures = 18`, `Signature`, `Named`; `V7.geng` regenerated |
| `packages/core-wire` | `Geng.Core.Signature`, `Named`, `Step`; `Geng.Core.Wire` reads, walks and writes them, with the Haskell reader's refusals as four new rules |
| `harness/wire.py` | five authored refusals and two valid files; the unknown-field case moves from field 18 to 19; and `core-golden`'s probes are built and go through checks 1, 2 and 6 to 9 and the Haskell reader, outside the reports |
| `harness/core-golden.py` | a probe is built with D825's switch; `probe/refined-signatures` |

**No list of enclosing names is on the wire.** Step 2's `_ref_enclosing`
says which of a `let`'s names are an enclosing signature's; Core does not
need it, since no two levels give one name (D823) and a predicate's `EVar`
names it. The checker resolves a name by looking outward from the `let`.

**What the predicates lower to** is §RF2's table exactly: `0 <= i` is `app
(witapp Basics.le Basics.$i$Ord$Int) 0i32 i`, `==` is
`Basics.$i$Eq$Int$eq`, `-` is `Basics.$i$Num$Int$sub`, `-n` is
`$i$Num$Int$negate`, `-1` one literal, a measure an `app` of the global to
the name, and `&&` and `||` cases on `Bool` (D344). The checker reads a
predicate with the table it reads a body with, as §RF3 wanted.

### RF18.2 · What holds it

`probe/refined-signatures` (`harness/core-golden/probe/`) is the only
program with a signature table, built unchecked: a predicate reading a later
argument through a measure (`getProven`), a callback's argument reading the
argument before it and a refined result (`initialize`), a constrained
definition (`largest`, `Ord x =>`), a `let` two deep reading the arguments
around it (`sum`'s `go` and `step`), a recursive `let`, and a predicate
with a comment in it, its source text kept exactly (`within`).
Its golden pins the table; `wire.py` reads its module with the schema-driven
reader, the generated codec, the Geng model, which writes it back byte for
byte, and the Haskell reader.

All thirteen gates a non-syntax change needs pass, and the fork's 425 unit
tests, two new: a round trip and seven refusals. `run` is at 3,600 case-runs
as at §RF17.5, since no corpus case changed. `core-golden` checks 195 items,
the probe among them. `wire` decodes and re-encodes 4 of core-golden's probes
and refuses 55 malformed files, five more than before, all of them rules the
schema cannot state, so the Haskell reader alone holds them. `fmt` failed once,
on the probe: the formatter puts a predicate on one line (D820), which changed
the text the probe's Core recorded and the line its signature starts on. The
probe's source is held to `geng fmt --check` like every tracked `.geng` file
outside `corpus/`, so it is now formatted, `within`'s predicate is on one line
and its golden is re-recorded. A predicate split across lines keeps its newline
in the source text, as was checked by hand, but no formatted file can hold one.
`fmt` then passed alone. `fmt-fuzz` was not run, since the syntax did not change.

## RF19 · Step 4's plan: the checker

Started 2026-10-21, §RF14's fourth step, at Gilbert's word ("Next is step 4,
the checker"). The checker is the largest step, so it is built in five
pieces, each a checkpoint held to the gates. **Nothing refuses or accepts a
program on the checker's word until the last piece**: until then D819 refuses
every refinement as it does now, and the pieces before it are held by their
own tests and by a report of every condition they raise.

| piece | what | held by |
|---|---|---|
| 4a | the solver: §RF9's Omega test with §RF12.2's models, and a formula layer over it that splits `or`s and `/=` and answers *proved*, *refuted with a model* or *undecided* | the package's own suite in `suites.py`, against a brute-force oracle over small boxes; Z3 is step 5's |
| 4b | conditions: each definition walked as §RF2's table reads Core. The facts are a `case` on a `Bool`'s test in each branch, an `Int` literal pattern, a definition's own argument refinements, and a callee's result refinement. The goals are a callee's argument refinements at a saturated call, a definition's result refinement at each tail, and a callback's both ways | a gate over `corpus/refine/`, each case's report of every goal and its verdict pinned |
| 4c | D799's obligations, raised as D827 says | the same gate |
| 4d | loop invariants, D805 and D806 | the same gate |
| 4e | the CLI runs the checker after the Haskell process on every target and refuses on its word, which retires D819 and D825; the record of what was checked (D828); dependencies' signatures | `run.py`'s accept and reject cases on every target |

The errors stay plain until step 6 (D811's five parts): a refusal names the
call, the requirement as written, and why.

- **D826 · The checker is a package, `packages/refine`
  (`github.com/geng-language/refine`), its modules `Geng.Refine.*`, reading
  `core-wire`'s `Geng.Core`.** The CLI depends on it as it does on the two
  backends. The solver is the prototype ported as it was measured, its
  coefficients `gren-bignum`'s `BigInt`; `Int64` coefficients wait for a
  measurement that says the `BigInt`s cost something (§RF9.4).
- **D827 · An obligation is raised for an addition, subtraction, product or
  negation whose value reaches a goal (D800's "depends").** A goal's problem
  holds the goal and those hypotheses that share an atom with it, followed
  transitively; the arithmetic in any of them owes its obligation, proved
  under the facts where the arithmetic is done. A hypothesis that shares
  nothing with the goal is left out of its problem, so a hash's `+` beside a
  read raises nothing. A refinement's own arithmetic is exact (D809) and owes
  nothing; an argument passed into one brings the obligations of its own.
- **D828 · The checker keeps its own record of what it checked**, for each
  module: the hash of its `.grenc` and of the signature tables of the modules
  it imports, and it checks a module again when either changed. The premise
  of §RF4, that the checker reads the modules the build recompiled, does not
  hold: a refinement is not in `.greni` (§RF3), D99 recompiles a module only
  when an import's *interface* changed, so a callee whose refinement is
  tightened would leave its callers unchecked against it. Built in 4e.
- **D829 · A refined function is used only in a saturated call, or as an
  argument whose parameter's callback refinements entail its own.** Its
  promises are kept at the calls the checker sees, so a refined function
  handed to code that calls it unseen (a record field, `Array.map`'s
  unrefined callback) is refused, with the reason, as an unchecked call
  would be. A partial application is refused the same way: C3 says it is a
  lambda, whose call inside would be checked, but in lowered Core it is an
  `EApp` with too few arguments (§RF21), and its later call is not seen.

## RF20 · Piece 4a built: the solver

Built 2026-10-21. **`packages/refine` holds the decision procedure the
checker will call, and its own suite holds it on node, the BEAM and
natively.** Nothing calls it yet.

| module | what |
|---|---|
| `Geng.Refine.Lin` | a linear form over named variables with exact `BigInt` coefficients, none zero, and its arithmetic, substitution, value in a model and printing |
| `Geng.Refine.Omega` | §RF9.2's Omega test with §RF12.2's models, the prototype's code on `Lin`, its budget of 4,096 splinters a lower bound unchanged |
| `Geng.Refine.Formula` | comparisons joined by `and`, `or` and `not`; negation pushed to the comparisons, where it is exact over the integers; each `or`, and each `/=` as `<` or `>`, split one branch at a time with a budget of 1,024 leaves, past which the answer is *undecided*; `valid` answers *proved*, *refuted* with the model, or *undecided*; and `cone`, D827's cone of influence over a goal's hypotheses |

**One thing the prototype did differently.** Its `or` gave up at the first
branch that answered *unknown*, so a later branch with a solution was never
tried; the formula layer goes on, and answers *unknown* only when no branch
is satisfiable and one was unknown. For the checker both answers refuse the
call, but a solution is the counterexample an error shows (D811).

**What holds it.** `packages/refine/tests`, a new suite in `suites.py` as
`refine`, `refine-beam` and `refine-native`, 17 tests on each: eight
problems with known answers, Pugh's own grey-shadow example (`27 <= 11x +
13y <= 45, -10 <= 7x - 9y <= 4`, no integer solution) among them; four
validities from §RF8's cases; the formatter's loop refuted with `level =
-1`, the value nearest 0 (§RF12.2); an `or` whose second branch is the
solution; two cones; and 2,000 random problems over three variables, each
bounded to [−4, 4], one to five comparisons with coefficients from −7 to 7,
joined in four shapes, every answer held to a search of all 729 points of the
box and every solution put back into its problem. The bounds make the search
exact, so the suite needs no second solver; Z3 stays step 5's oracle
(D803), over the conditions real Core raises. By the same generator in
Python, about 18% of the problems have no solution.

`suites` passes, 41 of 41, the three new ones among them, and the new
files are held to `geng fmt --check` as every tracked `.geng` outside
`corpus/` is. No other gate was run: nothing the compiler, the CLI or any
corpus case reads changed, since nothing depends on the package yet.

## RF21 · Piece 4b built: the conditions

Built 2026-10-21. **The checker walks a module's lowered Core and raises a
goal at every refined call and every tail under a result refinement; each is
decided by §RF20's solver; and a `make` asked for it writes one line a goal.
`harness/refine.py` pins those reports for five cases, 43 goals.** Nothing is
refused or accepted on them yet: D819 still refuses every refinement, and
the cases are built with D825's switch.

### RF21.1 · What was built

| where | what |
|---|---|
| `packages/refine`, `Geng.Refine.Check` | the walk. A value is an `Int`'s linear form, a `Bool`'s formula, a container (a measure's argument), a refined function, or unknown. Its facts are a `case` on a `Bool`'s test in each branch (so `&&` and `||`, D344), an `Int` literal pattern's equality and the inequalities of those before a wildcard, the definition's own argument refinements and those of each definition around it, and a callee's result refinement about the fresh value its call gives. Its goals are a callee's argument refinements at each call, the definition's result refinement at each tail (a crash owes nothing), and a callback's both ways. An `Int` atom is held to 32 bits in every problem it is in and a measure to at least 0; a goal's problem holds only its cone (D827). `//` by a positive literal gives a fresh quotient with what truncation says of it. Arithmetic is exact, the obligations being 4c's |
| fork, `src/Terminal/Refine.geng`, `src/Main.geng` | after a `make` that succeeded, with `GENG_REFINE_REPORT` naming a file and `GENG_DUMP_WIRE` a directory, the CLI reads every module of the program from that directory, checks the application's own (package `app`), and writes the report |
| `harness/refine.py`, `corpus/refine/` | a gate over five cases, each report authored by hand from what each goal should come to, checked line by line before it was written, and compared byte for byte |

**The Core the checker reads comes from `GENG_DUMP_WIRE`**: every module of
the program, the dependencies' among them, as pre-pass Core, because the
Haskell process writes it where the program's Core is assembled
(`Generate.programCore`). That answers §RF4's question of how a Geng checker
reads a dependency's Core without the package cache's `Binary` wrapper: the
build hands it over. For a program that needs only `core` it is 72 modules,
1.1 MB. Whether reading all of them on every build is affordable is 4e's to
measure; D828's record is what would let a build read less.

### RF21.2 · What the cases hold

| case | goals | what |
|---|---|---|
| `path-tests` | 12 | `&&`, `||`, `not`, `/=`, an `else`, a `let`-bound test, `//`, the difference form `at <= length - 4`, a literal pattern's wildcard, an array literal's length; refuted with `i = -1` where only the upper bound is tested, with `i = 0` and length 1 for `i + 1`, and the literal's fourth element |
| `results` | 10 | `clamp`'s three tails proved, `badClamp`'s second refuted with `lo = hi = -1`, `x = 0` (`lo = hi = 0`, `x = 1` since §RF25.2); `clamp`'s result known at its call, so the read through it is proved, and its precondition refuted where the array may be empty; a `Debug.todo` tail owes nothing |
| `callbacks` | 13 | a refined callback called inside the function that takes it, proved and refuted; a lambda passed for it walked knowing `0 <= i < n`; a callback's result owed by the lambda; and three refused (D829): a named function passed for a refined callback, a partial application, and a refined function bound to a name |
| `local-functions` | 6 | a `let`'s loop with its own refinement: its recursive call proved from the path and the refinement, its entry proved and, from `-1`, refuted; its predicate reads `a`, the signature around it, which the body calls `arr` (D823) |
| `modules` | 2 | a refined function of another module of the program, called with and without its test |

### RF21.3 · Two findings

- **A partial application is not a lambda in lowered Core.** C3 says it is
  one, and D829 leaned on that; `Array.map (getProven 0) rows` is `app getProven 0i32`,
  one argument of two. The checker refuses it as not checked, which is D829's
  outcome for a call it cannot see, and D829 and C3 now say so.
- **The definitions come in the order Core has them**, alphabetical, not the
  order of the source, and a `let`'s function is reported under its parent,
  `sum.go`. The report is ordered; step 6's errors will be sorted by place.

### RF21.4 · What 4b does not do

D799's obligations (4c), so a sum here is exact and the probe's `at + 4 <=
length` form is proved where 4c will refuse it; loop inference (4d), so a
loop without a written refinement proves nothing about its argument; a named
function passed for a refined callback, which D829 allows when the callback's
refinements entail the function's and which is refused for now; facts from a
record's fields, an `Int`-valued `case`'s branches, a primitive or a `Maybe`
pattern; and any module but an application's own.

## RF22 · Piece 4c built: the obligations

Built 2026-10-21. **Each addition, subtraction, product and negation at `Int`
that a goal reaches now owes that it stays within `Int`, decided under the
facts where it is done (D799, D827); arithmetic no goal reaches owes nothing.
On the rows of §RF8.3 it covers, the checker answers as Z3 did under M1: the
sum form `at + 4 <= length` and the midpoint `(lo + hi) // 2` are refused at
the sum, with the values that wrap, and `lo + (hi - lo) // 2`, `at <= length
- 4` and a step `i + 1` under `i < length` are proved.** `corpus/refine/`
holds six cases, 75 goals; the five of §RF21 gained nine obligations, all
proved, and changed no other line.

- **D830 · A sum is an atom of its own, defined as the exact value of its
  operands, and a goal's cone follows it to its operands and never back.**
  D827 says an obligation is owed by arithmetic "whose value reaches a goal".
  Written as linear forms, `i + 1` would just be `i + 1` wherever it went,
  and there would be no telling which `+` a goal had read. As an atom `s`
  with `s = i + 1` beside the facts, it reaches a goal when the goal or a
  fact in the goal's cone reads `s`. The cone takes in `s`'s definition then,
  and with it `i`. It does not do the reverse: a goal on `i` does not pull
  in `s` because `s` reads `i`, so `h = i * 31 + 7` beside `getProven i a` owes
  nothing. That is D827's hash, and the case `hashed` holds it. Each sum
  owes once, the first time a problem reaches it, before that problem's
  own line. It is decided under the facts on the path where it was done and
  the known facts there were then, which are all its operands can be read
  under. Every other problem, including those of sums built on it, assumes
  its range, as M1 does once the obligation holds. Its own problem cannot
  assume that range, since nothing there reads its atom. A product of two
  values has no linear definition. One a goal reaches is not checked, which
  refuses it, and the cone stops at it.

### RF22.1 · What the case holds

`obligations`, 23 goals:

| definition | what | outcome |
|---|---|---|
| `sumForm` | `0 <= at && at + 4 <= Array.length a`, then `getProven (at + 3)` | `at + 4` refuted with `at = 2147483644`. `at + 3` is proved, since the test's `at + 4 <= length` holds once its sum's range is assumed, and so is the read |
| `window` | the same test as a refinement, `(at : Int where 0 <= at && at + 4 <= Array.length a)` | the refinement's own sum owes nothing (D809), and `at + 3` and the read are proved |
| `midpoint` | `getProven ((lo + hi) // 2)` under `0 <= lo <= hi < length` | `lo + hi` refuted with `lo = hi = 2^30` |
| `safeMidpoint` | `getProven (lo + (hi - lo) // 2)` | the difference, the sum and the read proved; the quotient carries what `//` says of it |
| `nextTest` | `if i + 1 < Array.length a then getProven i a` under `0 <= i` | the test's `i + 1` is in the read's cone, since the read needs the test, and is refuted with `i = 2147483647`: the sum wraps, the test passes and the read is out of bounds |
| `magnitude` | `if x < 0 then negate x else x` against `r >= 0` | `-x` refuted with `x = -2147483648`; both tails proved |
| `three` | `a + b + c`, `a` and `b` below 100, `c` at least 0 | `a + b` proved, `(a + b) + c` refuted with `c = 2147483647` |
| `double` | `2 * i` under `i < 1000` against `r < 2000` | both proved |
| `area` | `w * h` against `r >= 0` | the product not checked, and the result refuted: nothing says what the product is |
| `hashed` | `i * 31 + 7` computed beside `getProven i a` | the read proved, no obligation |

Each obligation's line is `the sum at + 4 stays within Int`, its operation
written from its operands by name, so a step 6 error can show the operation as
written. The span is where the operation starts.

### RF22.2 · What 4c does not do

- **Arithmetic inside a primitive, a record field or a `Maybe`** is not
  followed, as §RF21.4 says of their facts: those values are fresh atoms,
  which owe nothing and are known only to be in `Int`'s range.
- **No measurement of the cost yet.** Each obligation is one more call to
  the solver, and the problems are a few atoms each. §RF9.4's numbers stand
  until 4e runs the checker on real programs.
- **The not-checked product refuses a program** whose product a goal reads,
  however small its factors are known to be. A bound on a product from bounds
  on its factors is not linear arithmetic, and none of §RF7's census rows
  needed one.


## RF23 · Piece 4d built: loop invariants

Built 2026-10-21. **A loop's parameters now have their facts inferred, as
§RF10 measured and D805 decided. A loop is a function that calls itself and
is not exposed, either a `let` or a top-level helper. Every read in the case's
loops that §RF10's method can reach is proved with no refinement written,
the binary search's among them. Where the invariant cannot be had, the read
is refused with the value that breaks it: the census's formatter loop
(§RF10.3) gets `level = -1`, and a step of two that reads one past its test
gets `i = 0` with a length of 1. D806's program comparisons are built, but
on these cases they add nothing the nine fixed kinds do not already find.**
`corpus/refine/` holds seven cases and 121 lines. `loops` has 44 of them, 11
of which are invariants. `local-functions` gained its two loops' invariant
lines and changed no other.

- **D831 · A loop's invariant is inferred over a probe walk, then checked as
  a goal at every call.** The definitions that hold loops are walked once
  with every goal silent: all of a module's definitions when it has a
  top-level loop, or the `let`'s group and body for a `let` loop. That walk
  records each call of each loop with the facts where it is made and its
  arguments, each loop's parameters as the atoms it bound them to, each use
  of a loop as a value, and each comparison made inside a loop. Houdini's
  method then keeps the candidates every entry establishes. It then drops
  those some recursive call does not keep, under that call's facts and the
  candidates still kept, until nothing more goes. A call made inside the
  loop's own body is recursive; any other is an entry, including a call from
  another loop. The walk proper binds each loop's parameters to the same
  atoms and adds the invariant to its body's facts. At every call it raises
  the invariant, with the arguments in place of the parameters, as a goal
  whose line is written only when it is not proved, while the sums it reads
  owe their obligations as any goal's do. Inference is not trusted to have
  been right; each call is checked. A loop used as a value, or called with
  fewer arguments than it takes, has some call not seen, and nothing is
  inferred for it.
- **D832 · Each loop gets one line in the report: its invariant, with each
  candidate the others imply left out.** `go's invariant "0 <= i && i <=
  Array.length arr": inferred` is what an author would have written. When
  nothing is inferred, the line says why: `"True": inferred, since it is used
  as a value, so not every call is seen`. A step 6 error will name it as
  the origin of the facts it gives (§RF12.1). The pruning tries each
  candidate in order, so `0 <= j` goes where `0 < j` stays, and it says no
  less than the full set.

The candidates are §RF10.1's nine kinds, over the loop's parameters and the
`Int`s and containers its body reads from around it, each candidate naming at
least one parameter. To them are added the comparisons made inside the loop
whose atoms are all of those and at least one is a parameter (D806).
Candidates with the same text are one candidate. An invariant never mentions
a sum, since a sum's atom is not a parameter, so it owes no obligation of its
own.

### RF23.1 · What the case holds

`loops`, 44 lines:

| definition | the loop | invariant | outcome |
|---|---|---|---|
| `total` | a `let`'s `go i acc` from 0 under `i < length` | `0 <= i && i <= Array.length arr` | the read and the step proved |
| `sumFrom` | the same as a top-level helper, not exposed | the same | the same |
| `backwards` | from `length - 1` down under `i >= 0` | `i < Array.length a` | proved; `0 <= i` is not invariant, since the entry may be -1, and the test gives it |
| `compareLevels` | the census's formatter loop, counting down with no lower test | `level < Array.length levels` | the read refuted, `level = -1`, as §RF10.3 found, and `level - 1` refuted at the minimum `Int` |
| `pairs` | `go i j acc` with `go : (i : Int where 0 <= i) -> …` written, stepping `go j (j + 1)` | `0 <= i && i <= Array.length a && i < j` | the read at `i` proved from `i < j` and the test on `j`; the written refinement proved at both calls |
| `escapes` | `Array.map go arr` | none, since not every call is seen | the read refuted, `i = -1` |
| `search` | binary search, `go lo hi` stepping `mid + 1` and `mid - 1` | `0 <= lo && lo <= Array.length a && hi < Array.length a` | the midpoint's three sums, the read and both steps proved |
| `grid` | a loop over columns inside a loop over rows | each its own, `0 <= r && r <= …` and `0 <= c && c <= …` | both reads proved |
| `byTwos` | reads `i` and `i + 1` under `i < length`, steps by 2 | `0 <= i` | the read at `i + 1` refuted with `length = 1, i = 0`, a bug in the program; `i + 2` refuted at the top of `Int` |
| `pingPong` | `ping` and `pong` calling each other, `pong` also itself | `pong`: `j <= Array.length a`; `ping` is not a loop | both reads refuted at -1: see §RF23.2 |

**D806 measured.** With the program's comparisons taken out of the
candidates, every line of all seven cases is the same. The comparisons these
loops make are their tests, `i < length`, which hold on entry to the body
but are not invariant, or they repeat one of the nine kinds. §RF10.4 expected
them to matter for `mergeRuns`' bound, which comes through a `min`, a call whose
result the checker knows only to be in `Int`'s range, as it knows a
primitive's (§RF21.4). They stay, since they cost only
solver calls, and step 5's run over `core` is where they will be measured
again.

### RF23.2 · What 4d does not do

- **Mutual recursion is not a loop.** A function is a loop when it calls
  itself, so `ping`, which reaches itself only through `pong`, has no
  invariant. `pong`'s call from `ping` is an entry, made under facts that
  say nothing of `ping`'s own parameter. Both are sound and weaker than an
  invariant over the pair would be. `core`'s loops (§RF10.2) have no mutual
  recursion.
- **A `let` loop inside another loop is inferred only in the walk proper,**
  not while the outer probe runs. The outer loop's probe therefore sees the
  inner one's calls with no invariant, which can only lose candidates, never
  keep a wrong one. `grid` needs nothing more.
- **The probe's facts are the probe's.** An entry's facts are those of its
  path in the probe walk, which are the walk proper's, since both walk the
  same Core in the same order with the same atoms. The quiet goal at each
  call is what says so: had any been unproved, its line would be in the
  report, and none is.
- **No measurement of cost.** Each candidate costs a solver call per entry
  and per round of recursion. `loops`, eleven loops, builds and is
  checked in 1.1 seconds; §RF10's whole-`core` count, 6,813 calls in 2.3 seconds, is the
  figure until 4e runs the checker on real programs.

## RF24 · Piece 4e built: the refusal

Built 2026-10-21. **`geng make` now checks refinements on every target and
refuses a program whose goals it cannot prove. D819's refusal of every
refinement is gone, and so are the two reject cases that recorded it.
`accept/refinements-checked` builds and runs on all eleven of `run.py`'s Geng
targets. It covers a refined read, two loops with inferred invariants, a
binary search, a result refinement its caller relies on and a refined
callback. `reject/refinement-not-proved` is refused on all eleven, five goals
on five lines. A program with no refinement in it is built in one run of the
compiler as before; a refined one is built in two, with the check between
them, and a warm build of the accept case took 1.11 seconds against 0.44
for the same program with its refinements taken out.** Step 4 is done.

- **D833 · A program with a refinement is built in two runs of the compiler
  binary, and the checker runs between them in the CLI.** The CLI's first
  run sets `GENG_REFINE_STAGE` to a temporary directory. Once the modules are
  built, and before the output is chosen, the binary looks at every
  module's signature table, the dependencies' included. If any is non-empty
  it writes every module's Core there, as `GENG_DUMP_WIRE` would, and stops
  with nothing written. If all are empty, the build goes on in that run as it
  always did. When it stopped, the CLI checks the Core. A goal that is not
  proved refuses the program, with each such goal's report line under
  `REFINEMENTS NOT PROVED`. Otherwise the CLI runs the binary again with
  `GENG_REFINE_CHECKED`, and that run is the build. The cut is in `Make.hs`
  rather than in `Generate.make` because a build with no `main`, an
  `--output=/dev/null` one and a `beam` library reach no backend, and would
  otherwise build unchecked. Every build the CLI makes goes through
  it: `make`, `release`, `run`, `test`, and the BEAM and native backends'
  stages. The binary run by itself, with neither variable set, refuses a
  program with a refinement, as `REFINEMENTS NOT CHECKED`, since nothing will
  check it.
  `GENG_UNCHECKED_REFINEMENTS` (D825) changes meaning to match. In the CLI it
  still checks and writes `GENG_REFINE_REPORT`, but refuses nothing, which is
  how `refine.py` reports on cases written to be refused. In the binary it
  builds regardless.
- **D834 · D828's record is not built.** D828 was decided because §RF4's
  premise failed: a checker that read only the modules a build recompiled
  would miss a caller whose callee's refinement had tightened. Under D833 the
  checker reads every module's Core on every build and checks each module that
  has a signature or calls a function that has one. Nothing can be stale, so
  the record would only be a cache. Strace puts about a third of the 0.67
  seconds above in the CLI between the two runs. Most of that is decoding
  every module of the program, `core`'s 78 among them, and the rest is a
  second start of the binary. That is a sub-second cost on a refined build
  only. It is registered, with the cheaper fix of writing only the modules
  the checker reads, rather than built before a real program measures it.
- **D835 · A top-level value is one value wherever a definition mentions
  it, and a literal one brings what it is.** `getProven (clamp -5 sorted)
  sorted` read `sorted` twice, and each read was a fresh atom. That made
  clamp's result unrelated to the second `sorted`'s length, and the report
  named two different `Array.length sorted`s. A global is immutable, so one
  value per walk is exact. A top-level `Int` literal is its value. A
  top-level array literal's length is known, as a local one's already was.

### RF24.1 · What was built

| where | what |
|---|---|
| fork, `Generate.hs` | `refinementCut` (D833), and the `GENG_UNCHECKED_REFINEMENTS` switch moved here from `Compile.hs` |
| fork, `Make.hs` | the cut after the modules are built, before the output is chosen |
| fork, `Compile.hs`, `Reporting/Error/Canonicalize.hs` | D819's per-module refusal and its `RefinementNotChecked` removed |
| fork, `Reporting/Exit.hs` | `REFINEMENTS NOT CHECKED`, the binary run by itself |
| fork, `src/Terminal/Refine.geng` | the two runs, the check, the refusal, the report |
| fork, `src/Main.geng` | every build's run through `checkedBackend`. The first run does not copy our input, because a copy that loses its race leaves the input locked for the second ("Locked", the first try's failure) |
| `packages/refine` | `refused`; a module checked only when it has a signature or calls a refined function; D835 |
| `corpus/accept/refinements-checked` | new, every target, with its goldens under `core-golden/` |
| `corpus/reject/refinement-not-proved` | new, every target, its wording recorded on `geng-hs` |
| `corpus/reject/refinement-not-checked-yet`, `named-argument-not-checked-yet` | removed with D819. Their `main : String` had been hidden behind D819's refusal, and once that was gone they failed as `BAD MAIN TYPE` |
| `harness/refine.py` | no `GENG_DUMP_WIRE`; the CLI reads its own directory |

The seven `corpus/refine/` cases did not change, under the new module filter
and with every package's modules offered to the checker. The fork's 425 unit
tests pass.

### RF24.2 · What 4e does not do

- **A package built alone** (`geng make` with no module named) goes through
  `Build.fromExposed`, which hands back no Core, so it is not cut. Its
  refinements are checked in every application that builds it, since a
  dependency's modules are offered to the checker like the application's.
  No case yet has a refined dependency. §RF31 checks it (D859).
- **`geng docs`, `package validate` and the REPL** compile without
  generating a program and are not checked. Publishing waits for step 8's
  semver comparison anyway.
- **The errors are plain**, a report line per goal, until step 6 (D811). The
  first run's `Success!` is printed before the refusal, since the binary
  reports the modules it built before it stops for the check.
- **A dependency's refused goal refuses the application**, with the
  dependency's module named, and the application's author cannot fix it.
  Who checks a package before it is published is step 8's question.

## RF25 · Step 5 built: the oracle gate

Built 2026-10-21, §RF14's fifth step, at Gilbert's word ("Start step 5, the
Z3 gate"). **Every question the checker puts to its solver is now also put to
Z3, by `harness/oracle.py`, the sixteenth gate. Over the seven `corpus/refine/`
cases, the accept and reject cases and every module of `core`, the checker asks
2,651 questions and Z3 agrees with every one: each *proved* is `unsat`, each
*refuted* is `sat`, and each refutation's model breaks its goal when Z3 is
held to it.** The first run found the one thing it changed. Repeated
hypotheses doubled the `or` branches the formula layer splits. Two of
`core`'s questions were left undecided at the branch budget because of them,
and they are now decided (§RF25.2).

- **D836 · Every call of the solver is a question the gate asks Z3, not only
  the goals.** That means the four places `Formula.valid` is called: a goal,
  an obligation, a loop's invariant candidate at a call (Houdini's checks,
  which outnumber the rest), and the pruning of an invariant's line. A
  wrong *proved* on a candidate would put a fact in a loop's body that does
  not hold. The quiet goal at every call (D831) would refuse it, but only if
  the solver were right there. Each question goes as asked, cone and atom
  ranges included, so Z3 judges the procedure, not the conditions;
  `refine.py` holds the conditions. A refutation's model is checked too, with
  every atom fixed to its value, 0 for one the model does not name (as
  `Lin.valueIn` reads it), since that model is what step 6's errors will show
  (D811). An undecided question refuses the call, which is safe. It owes Z3
  nothing, and the gate counts what Z3 says of it. Z3 is 5.1.0, the version
  §RF8 and §RF9 measured with, from nixpkgs `7fd4004d` in `devbox.json` as
  `#z3.out`, its binary output (the bare attribute installs only `-dev`). It
  is a development dependency only, as D803 says.
- **D837 · The gate's programs include `core`, every module walked.** The
  cases are written to reach particular conditions, and real code reaches
  others. A program with no refinement is never checked (D833), and a module
  is checked only when it has a signature or calls a refined function (D834).
  So `GENG_REFINE_EVERY_MODULE` has the CLI walk every module of the program.
  The gate builds `accept/refinements-checked` with it, and 15 of `core`'s
  modules ask 1,971 questions, nearly all of them their loops' candidates.
- **D838 · A question's hypotheses are distinct.** `solve` drops each
  hypothesis whose text an earlier one has before the solver is asked
  (§RF25.2).

### RF25.1 · What was built

| where | what |
|---|---|
| `packages/refine`, `Geng.Refine.Lin`, `Geng.Refine.Formula` | `toSmtLib`: a form as an `Int` term, each atom a quoted symbol since a measure's name has a space; a formula over `and`, `or` and `not` |
| `packages/refine`, `Geng.Refine.Check` | `checkWith { recording, everyModule }`, which gives the goals and, when recording, every `Query`: its module, definition, kind, hypotheses, goal and verdict. The state carries them through the walk, and a `Loop` carries the questions its inference asked. `check` is `checkWith` with both off. `renderQueries` writes them; `distinct` is D838 |
| fork, `src/Terminal/Refine.geng` | `GENG_REFINE_QUERIES` names the file the questions go to; `GENG_REFINE_EVERY_MODULE` is D837 |
| `harness/oracle.py`, `gates.py` | the gate: each program built on node with `--output=/dev/null`, which D833 cuts and checks like any build. All of its questions go to one Z3 process, each in its own `push`/`pop` and a refutation's model in one inside it, every answer after an `echo` naming it |
| `devbox.json` | Z3 |

The gate was made to fail before it was trusted. A *proved* turned into
*refuted*, a *refuted* into *proved*, and a model with one value changed
each failed it, naming the question.

### RF25.2 · What it measured

| program | questions | goal | obligation | invariant | pruning | refuted |
|---|---|---|---|---|---|---|
| `refine/callbacks` | 12 | 10 | 2 | | | 3 |
| `refine/local-functions` | 63 | 12 | 2 | 46 | 3 | 31 |
| `refine/loops` | 342 | 54 | 18 | 246 | 24 | 169 |
| `refine/modules` | 2 | 2 | | | | 1 |
| `refine/obligations` | 22 | 11 | 11 | | | 6 |
| `refine/path-tests` | 15 | 12 | 3 | | | 3 |
| `refine/results` | 12 | 10 | 2 | | | 2 |
| `accept/refinements-checked` | 96 | 26 | 7 | 57 | 6 | 39 |
| `reject/refinement-not-proved` | 20 | 7 | 4 | 7 | 2 | 9 |
| `core`, every module | 2,067 | 133 | 42 | 1,811 | 81 | 1,433 |
| **all** | **2,651** | **277** | **91** | **2,167** | **116** | **1,696** |

`core`'s row is the accept case built with every module walked, so its
first 96 are the case's own; the other 1,971 come from 15 of `core`'s
modules, `Array` (435), `Json.Value` (361) and `Bytes` (259) the most.
None of the 2,651 is undecided. Z3 answers all of them, and checks the models
of the 1,696 refutations, in 1.80 s over the ten processes run beside the fourteen other gates, `core`'s 2,067 in 0.90 s of it; run alone, `core`'s take 0.26 s. The questions are small: a median of
2 atoms and 5 assertions, at most 8 atoms and 31 assertions, the largest
coefficient 24, and 182 of them with an `or`. §RF9.3's random problems
had coefficients up to 40 and were harder than anything real Core asked.

**Repeated hypotheses.** On the first run, 373 of `core`'s questions and some
in seven of the nine other programs had a hypothesis twice. There were two
sources. An `if` is a `case` on a `Bool`, its `True` branch first, and the
`False` branch's facts were the `True` branch's leftover `not test` and its
own `not test` again (`patternFacts`). And a loop's candidate, assumed while
the recursive calls are checked, can be a test on their path. A repeat says
nothing new, but each repeated `or` doubles the leaves the formula layer
visits. Two of `String.toIntHelp`'s candidates, where the overflow-guarded
`acc * 10 + digit` has `or`s in its path, ran out of the 1,024 leaves and
were undecided. Z3 found both satisfiable, so the refusal was right but came
from the budget. With D838 every question in all ten programs is decided.
One report line moved: `results`' `badClamp` is refuted with `hi = 0, lo = 0,
x = 1` where it was `hi = -1, lo = -1, x = 0`. Both break `r <= hi`. The
Omega test's model depends on the order of its constraints, and the order
changed when the repeats went.

**D806 over `core`** (§RF23 left this measurement for this step). With every
module walked, `core`'s report has 126 loop lines among its 181. With the
program's comparisons taken out of the candidates it is the same, line for
line, and asks 2,014 questions where it asked 2,067. The comparisons cost
2.6% of `core`'s questions and add no invariant. They stay, as §RF23
decided, since that is what they cost.

### RF25.3 · What the gate does not do

- **It holds the procedure, not the conditions.** Z3 is asked the question
  the checker built: the cone D827 chose, the facts the walk gathered. A
  fact the walk should have known and did not would make the same mistake
  in both. `refine.py`'s hand-written reports are what hold the conditions.
- **A product of two values** is not checked (D830) and is never put to the
  solver, so it is not asked here either.
- **Sets** (D804) are not in the procedure, so they are not in the gate.
- **Only programs the corpus has.** A question no case or `core` module
  raises is not asked. A fuzzer over the checker's own problems is
  4a's suite, over small boxes.

## RF26 · Step 6 built: the errors

Built 2026-10-21, §RF14's sixth step, at Gilbert's word ("Proceed to step
6"). **A program the checker refuses is now refused with one error a goal,
each in §RF12.1's five parts (D811):**

- the requirement as its author wrote it;
- the call, or the arithmetic, under a caret in the source;
- the requirement as it reads there, with the call's values for its names;
- what the checker knew there, each fact with where it came from;
- the values that break it, and for arithmetic the value they reach;
- and, when D813's list has one the solver proves, the rewrite.

The one-line report stays, held by `refine.py` as before. The errors are a
second file beside it, which `refine.py` now pins too, 33 of them over eight
cases. A build stopped for the checker no longer prints `Success!` before
its refusal, and a checked build prints it once instead of twice. Both were
§RF24.2's.

The new case's first error, `corpus/refine/errors`, as `geng make` prints it:

```
-- ARITHMETIC MAY WRAP ------------------------------------------- src/Main.geng

I cannot show that `offset + n` stays inside `Int` here:

34|     if Array.length a < add offset n || n <= 0 then
                            ^^^^^^^^^^^^

What I know here:

    0 <= offset && offset <= Array.length a    from the refinement on `offset`

With `Array.length a = 1`, `n = 2147483647` and `offset = 1`, `offset + n` is
2147483648, past the largest `Int`, 2147483647.

`Array.length a - offset < n` tests the same thing and cannot wrap.
```

It has the shape of §RF12.3's second draft, the decoder's crash.

- **D839 · An error is made in two places.** The checker gives each goal what
  an error needs. `Goal` has an `About` where it had a phrase, so the report's
  words come from it (`aboutText`) and are unchanged. It also carries the
  requirement as it reads at the goal, the facts in its cone and, for
  arithmetic refuted, its exact value under the model. A new module,
  `Geng.Refine.Error`, turns a goal and its module's source into a title and
  blocks of prose and code. The CLI lays these out as the compiler's own
  reports are laid out. A refusal is still one `Report`. The first error is
  the report, and each after it goes under a bar of its own, drawn as
  `Cli.Report` draws one, so that `--report=json` stays one object.
- **D840 · The excerpt is from the source the CLI sent the binary.** Every
  checked build has a package resolution, which holds the application's
  modules with their paths and each dependency's sources by module. Core
  keeps no paths, by design (C10's byte-identical Core), so none were added
  to it. Neither the binary nor the wire changed for the excerpt. An
  application's path is printed relative to the project, as the compiler's
  errors print it. A dependency's is its root's `src/` and the module's path.
  No case has a refined dependency yet, so that path is not exercised.
- **D841 · The facts shown are the goal's cone.** That is what the solver
  was given (D827), less the range every atom has and the fact `//` makes
  about its quotient. Each fact is written as a comparison with its terms on
  the side where they are positive. `i < Array.length a` is shown, not
  `Array.length a - i - 1 >= 0`, and a one-sided one keeps its constant
  apart (`-1 <= Array.length arr`). A `Bool` case's merged branches are
  tidied before they are shown. Nested `and`s and `or`s are flattened,
  `True` and `False` are left out, and repeats are dropped. A comparison of
  constants is folded. In an `or`, a part's conjunct that says an earlier
  part is false is left out: D344 lowers `a || b` to `a || (not a && b)`.
  None of this changes what a fact says, and it brought `corpus/refine/errors`'
  `if`, with twelve `&&`s and eleven `||`s, back to the test as written. A
  fact too long for the line is broken before each `&&` or `||` at its top.
  Each fact's origin is the whole phrase: "from the test on line 32",
  "from the refinement on `at`", "inferred for the loop `levels`", "from the
  result refinement of `clamp`".
- **D842 · The requirement is shown twice when it reads differently at the
  goal.** The model names the caller's atoms, and the requirement names the
  callee's. `getProven (i + 1) a` refuted "with `Array.length a = 1` and `i = 0`"
  reads as a wrong answer until the requirement is shown as it is at the
  call, `0 <= i + 1 && i + 1 < Array.length a`. When that folds to `False`,
  as `f n` does for `i < n`, the error says it can never hold with the
  call's values and shows no facts. Facts cannot help then.
- **D843 · D813's list has two rewrites, each offered only when the solver
  proves it.** The proof is made under the facts where the sum was done.
  - A sum compared with a value, `p + q <= t`, is `p <= t - q`. It is the
    same test over the integers, and safe when `t - q` stays within `Int`.
    The right operand is moved across if that is proved, and otherwise the
    left.
  - A midpoint, `(p + q) // 2`, is `p + (q - p) // 2`. It is the same value
    when `p <= q` and `0 <= p + q`, so that both truncate as a floor does,
    and safe when `q - p` stays within `Int`. The operands are also tried the
    other way round.

  A sum is noted only when it is itself the operand, its span the operand's.
  Its value then goes nowhere else, and the rewrite replaces the whole of its
  use. Each question is a `rewrite` query, which the oracle gate puts to Z3
  with the rest.
- **D844 · A build run for the checker holds its `Success!`.** The first
  run stops after the modules are built, so the build's message was printed
  before the CLI knew whether it would refuse. With `GENG_REFINE_STAGE` set,
  `Reporting`'s terminal style keeps the message in a slot and clears the
  progress line. `Make.hs` prints the message when the cut says the build
  goes on in that run, which is the program with no refinement. A failed
  build's message is printed as before. The released message is flushed
  right away. A build that goes on can still be refused later in the same
  run, as `reject/extern-target-gating-beam` is by its backend's gate.
  In the first gate run, before the flush, that case's stdout came back
  without the line once in 3,600 case-runs, under the full gate's load. Run
  alone, it passed 8 runs out of 8. The likely cause is the line waiting in
  the buffer for the exit, but that was not shown. It was not the buffer:
  §RF39 found a reporter thread that had not started (D887).

### RF26.1 · What was built

| where | what |
|---|---|
| `packages/refine`, `Geng.Refine.Check` | `About` and `aboutText`; `Goal` gains `package`, `here`, `facts`, `exact`, `rewrite`; `gather` returns the facts it chose; `solve` returns the model; `renderFormula`, `tidy`, `pushNot`; each sum's operands and its use (`SumUse`), and `rewriteFor` (D843); the origins' wording |
| `packages/refine`, `Geng.Refine.Error` | new: an error's title and blocks from a goal and its source, `excerpt` as `Reporting.Render.Code` draws one |
| fork, `src/Terminal/Refine.geng` | `Sources` and `sourcesOf`; the refusal from `Geng.Refine.Error`, later errors under bars of their own; `GENG_REFINE_ERRORS` |
| fork, `src/Main.geng` | each of the five checked builds passes its resolution's sources |
| fork, `builder/src/Reporting.hs`, `terminal/Make.hs` | D844: `Terminal`'s slot, `heldTerminal`, `releaseHeld` |
| `harness/refine.py` | `errors.txt` beside `expected.txt`, `--show-errors`; the case's `src/` copied so a header says `src/Main.geng` |
| `corpus/refine/*/errors.txt` | recorded from the CLI and read through, each against the report line it explains |
| `corpus/refine/errors` | new: an undecided goal, a sum tested in the function form, one whose rewrite is not proved, a midpoint the other way round, a call whose requirement reads differently |
| `corpus/reject/refinement-not-proved` | its recording is the five errors, and no `Success!` |

The fork's 425 unit tests pass.

### RF26.2 · What it measured

| case | goals | errors | wrap | not shown | undecided | not checked | rewrites |
|---|---|---|---|---|---|---|---|
| `callbacks` | 15 | 6 | | 3 | | 3 | |
| `errors` | 9 | 6 | 3 | 2 | 1 | | 2 |
| `local-functions` | 10 | 1 | | 1 | | | |
| `loops` | 44 | 7 | 2 | 5 | | | |
| `modules` | 2 | 1 | | 1 | | | |
| `obligations` | 23 | 7 | 5 | 1 | | 1 | 3 |
| `path-tests` | 15 | 3 | | 3 | | | |
| `results` | 12 | 2 | | 2 | | | |
| **all** | **130** | **33** | **10** | **18** | **1** | **4** | **5** |

A rewrite is offered on five of the ten wraps. Of the other five, three are
not in either shape: `loops`' `i + 2` goes to a call, `three`'s
`(a + b) + c` is a result, and a negation has no rewrite. `loops`'
`level - 1` is a difference, and only sums are in the list. `noRewrite`'s
`i + j < Array.length a` is in the first shape, but either operand moved
across can wrap, so none is offered. In the reject case, `at + 4 <= Array.length a`
is offered `at <= Array.length a - 4`, §RF12.3's first draft.

The oracle gate asks 2,672 questions where it asked 2,651. Twelve are
rewrites, 6 proved and 6 refuted. `core` asks two, both refuted, and is
offered none. The other nine are the new case's goals
and obligations. Z3 agrees on every decided one. The one undecided,
`manyCases`' read, is one Z3 finds `unsat`: the goal holds, and the error
says the checker could not decide it, which is the case's point.

A warm build of `accept/refinements-checked` took 0.95 s, five runs within
0.02 s, against §RF24's 1.11 s for the same build. The error code does not
run on a build that is not refused, so the difference is not this step's to
claim. A warm build of the reject case, refused with five errors, took
0.72 s.

### RF26.3 · What step 6 does not do

- **Facts are printed from their formulas, not as written.** `a < 100`
  reads `a <= 99`. A refinement's fact names the definition's binders, so
  `window`'s `a` is `arr` there, as the excerpt has it. Printing the source
  instead was built and taken out, once tidying made the merged tests
  readable. It would have printed what the author wrote, but only for a
  test, and a fact can come from a refinement.
- **An atom with no name in the program** is named after its position, as
  the report names it: `Array.length the array at 118:35`.
- **The caret is under the whole call**, not the argument the requirement is
  about, and the report's columns are the call's.
- **The counterexample can name the caller's `i` beside the callee's**, as
  `noRewrite`'s second error does. The requirement's reading at the call is
  what tells them apart.
- **`--report=json`** carries every error in the first one's message.
- **A dependency's error and an invariant broken at a call** have their
  wording, but no case reaches them.
- **Rewrites are two shapes, for sums.** A difference compared with a value
  (`level - 1`) would be the same rewrite the other way, and is not in
  D813's list.

## RF27 · Step 7's first piece: `core`'s primitives

Built 2026-10-21, §RF14's seventh step, at Gilbert's word ("do step 7,
core's refined API"). Step 7 is built in two pieces. This one refines
`core`'s primitives and proves every call `core` makes of them; the second
is the API that programs call (§RF28). **Each index primitive of `Array`,
the array transient and `Bytes` now carries `Core.Prim`'s precondition as a
refinement on its `@prim` declaration, and what it promises of its result's
length. They are trusted, since a primitive has no body to prove them by.
The 271 goals `core` then owes are all proved, with 67 loops' invariants
inferred, in 3.3 seconds. Getting there found three defects in the checker,
fixed, and four sums in `core`'s merge sort that wrap past 2^30 elements and
send it outside its buffers, fixed. No program is built differently:
`core`'s goals are held by `refine.py`, and a build stops for the checker
only for a module outside `core`.**

`Core/Prim.hs` says what the refinements replace: "Preconditions are the
frontend's problem... `core`'s wrappers guard every one. A backend may
treat a violation as unreachable." Natively `arr_get`, `tr_get`, `tr_set`
and `bytes_get_u8` index without a check (`geng_prim.h`), so a wrong index
in `core` reads or writes outside the object. That promise is now checked.

- **D845 · `core`'s goals are checked by the gate, not in a build.** `core`
  is the compiler's: it ships beside the binary, at a version no manifest may
  ask for (D297, D307), so its goals are the same in every program. Checking
  them in each build would cut every build, since every program has `core`
  and `core` now has signatures. The cut (`Generate.owesCheck`) is made
  when a module outside `core` has a signature or calls a function that has
  one. The checker reads `core`'s signatures and walks none of its modules,
  unless `GENG_REFINE_CORE` is set (and `GENG_REFINE_EVERY_MODULE`, which
  implies it). `corpus/refine/core` is built with it, and `refine.py` holds
  its 338 report lines and refuses it any error at all. A dependency other
  than `core` is checked in every application as before (D834).
- **D846 · A measure's own module names it by its own name.** `Array`
  cannot import `Array`, so `Array.length arr` resolved nowhere inside it.
  Canonicalization takes a measure qualified by the module's own name when
  the module defines it, as a foreign reference typed from its argument,
  whose type must be the module's own. A reference to the top-level would
  need the measure solved first, and a predicate is no dependency of its
  definition: `unsafeGet` was solved before `length`, and the compiler
  crashed (`Map.!`). The predicate then reads the same in `core` as
  everywhere else, which step 8's documentation will print. The parser is
  unchanged: it already read the qualified form.
- **D847 · A primitive's refinements are trusted, and a call of a
  one-primitive wrapper is read as the primitive.** A definition that is
  one `EPrim` applied to its arguments in order is how `@prim` lowers. Its
  refinements are not walked, since there is no body. A call of one is read
  by the primitive's name: `i32_lt` and `i32_eq` as comparisons, `i32_add`,
  `i32_sub`, `i32_mul` and `i32_neg` as arithmetic, and `arr_length`,
  `bytes_length` and `tr_length` as measures. That is how `core` writes
  `lt`, `add` and `unsafeLength`, which the checker had read as unknown
  calls. The transient is a container, its measure
  `Array.Transient.length`, which only `core` can name since the module is
  not exposed. The measure table also named `String.length` and `Set.size`,
  which `core` does not have; it now has `String.count` and `Set.count`,
  as the front end always had. A refinement over a `String` or a `Set` had
  been read as a fresh value at each mention.
- **D848 · An inferred candidate is kept at a call only when the sums it
  reads there stay within `Int`.** Houdini's question assumed every sum's
  range, so `0 <= index` was kept by `index + 1` in a loop that `Array.get`
  ends, and the walk then owed the sum's obligation and refused it. That
  is Gren's own idiom, so any user module with a refined call and such a
  loop would have been refused. In 32 bits `0 <= index` is not kept there,
  so it is dropped. The report's invariant line and the error of a goal in
  that loop name the sum that dropped it ("`0 <= i` is not inferred for the
  loop `go`, since `i + 2` can wrap past the end of `Int`"), so the error
  still says why.
- **D849 · `min`, `max` and `clamp` at `Int` are read as what their bodies
  are.** Each is a new atom equal to one of its arguments, under the test
  `Basics` makes: `min x y` is `x` when `x < y`, and `y` otherwise.
  `map2`'s and `map3`'s bound is a `min` of the lengths (§RF10.2), and
  `removeMany`'s count a `clamp`.
- **D850 · An `Int`-valued `if` is a value equal to one branch's or the
  other's, and a definition in the cone.** `mid = if lt width (subtract len
  lo) then add lo width else len` was an unknown value. It is now an atom
  defined by the two branches under their tests. That definition, and
  `min`'s, `max`'s and `clamp`'s, joins a goal's problem only when the goal
  reaches the atom it defines, and is followed from it to its operands and
  never back, as a sum's is (D830). As an ordinary fact, `size`'s definition
  in `Bytes.toHexString` joined every goal that read `width`, and charged
  its product's obligations to them. Only an `if`'s two branches are merged:
  a `when` over many literals, as `core`'s tables are, would be a
  disjunction of hundreds. The probe walk merges none, since inference asks
  a question for each candidate at each call: over `core`, merging there
  took 25 seconds against 3.3, and proved nothing more. (On `proofs`,
  Dbee24 merges at a loop's own call's arguments, with no cost measured
  over `core`: `m4-lemmas.md` §LM42.)
- **D851 · `core`'s merge sort compares before it adds.** `sortPasses`
  doubled `width` while `width < len`, `mergePass` took `min (lo + width)
  len` and `min (mid + width) len` and moved on to `lo + (width + width)`.
  Past 2^30 elements each sum can pass 2^31 − 1 and wrap negative. The merge
  then reads and writes the transients at negative indices, which natively
  is outside them. Each is now a test of what is left first: `width <
  len - width`, `if width < len - lo then lo + width else len`, and the next
  `lo` is `hi`, which is the same value. `mergeRuns` is refined with
  `out == i + j - mid` and its bounds, which no candidate in D805's set
  states.
- **D852 · A `Bytes.Decode` step tests that its offset is not negative.**
  A step is a closure the runner calls, so nothing the checker sees says
  its offset is at least 0, though every decoder in the module is built so.
  `sized`, `unsignedInt8` and `bytes` each test it, one comparison, and
  `sized` refines its callback's offset with `0 <= o && o + width <=
  Bytes.length b`, which `byte`, `word16`, `word32` and `float64At` ask
  for.

### RF27.1 · What was built

| where | what |
|---|---|
| fork, `Canonicalize/Type.hs` | D846; `Array.Transient.length` in the measure table |
| fork, `Generate.hs` | `owesCheck`, D845's cut |
| fork, `src/Terminal/Refine.geng` | `core`'s modules left out of the walk, `GENG_REFINE_CORE` |
| `packages/refine`, `Geng.Refine.Check` | `primWrapper` and `primOperation` (D847), the transient as a container and the measure names; D848 in `infer`, with `Loop.wrapped` and `Goal.notes`; `OChoose` (D849); the merged `if` and `State.defined`, which `gather` opens as it opens a sum (D850) |
| `packages/refine`, `Geng.Refine.Error` | a goal's notes after its counterexample |
| `core`, `Array`, `Array.Transient`, `Array.Builder`, `Bytes`, `Bytes.Decode` | the primitives' refinements, below |
| `core`, the same | the helpers' refinements and the reshapes of §RF27.2 |
| `corpus/refine/core` | new, `checks-core`: every goal `core` owes |
| `harness/refine.py` | `checks-core`, and such a case refused any error |
| `corpus/refine/loops` | re-recorded for D848, below |

The primitives, as refined:

| primitive | requires | promises |
|---|---|---|
| `arr_get` | `0 <= i && i < Array.length arr` | |
| `arr_set` | `0 <= i && i < Array.length arr` | the same length |
| `arr_slice` | `0 <= from && from <= to && to <= Array.length arr` | length `to - from` |
| `arr_append` | | the sum of the lengths |
| `arr_insert` | `0 <= i && i <= Array.length arr` | one more |
| `arr_remove` | `0 <= i && i < Array.length arr` | one fewer |
| `tr_new` | | length 0 |
| `tr_push` | | one more |
| `tr_get`, `tr_set` | `0 <= i && i < Array.Transient.length t` | `tr_set`: the same length |
| `tr_from_array`, `tr_to_array` | | the same length |
| `bytes_get_u8` | `0 <= i && i < Bytes.length b` | |
| `bytes_slice` | `0 <= from && from <= to && to <= Bytes.length b` | length `to - from` |

`Array.Builder`'s `fromArray` and `toArray` are the transient's two
primitives too, but exposed, and a published refinement may name only
`core`'s published measures (D808). They are left unrefined.

### RF27.2 · What `core` needed

How the goals came out as each part went in, over the same `core`:

| what was in | goals | proved |
|---|---|---|
| `arr_get` refined alone | 59 | 47 |
| every primitive above | 116 | 65 |
| D848 and D849 | 107 | 71 |
| `core`'s helpers refined and reshaped, and D851 and D852 | 264 | 257 |
| D850, and two sums bound once | 271 | 271 |

The goals that were left after the checker's fixes were `core`'s own:

- **Helpers whose result is a clamped index:** `Array.spliceStart` and
  `sliceBound`, and `Bytes.sliceBound`, refined with `0 <= r && r <= len`.
  `slice`, `splice`, `insert` and `removeMany` are proved from them.
- **A helper that answered `Maybe Int`:** `Array.Builder.actualIndex`. A
  refinement cannot reach inside a `Maybe`, so it answers `-1` for an index
  outside the builder, and its result is refined as `r == -1 || (0 <= r &&
  r < T.length builder)`.
- **Helpers whose caller checks (§RF10.2):** `Bytes.byteAt` and
  `Bytes.Decode.byte`, and the reads over them, `word16`, `word32` and
  `float64At`; the UTF-8 repair, `lossyFrom`, `replaced` and
  `continuations`, which call each other, so inference does not follow
  them (D831), and which are refined with what each keeps of `start`,
  `index` and `taken`.
- **A read in a callback nothing refines:** `Bytes.toArray` read in
  `Array.initialize`'s callback. `initialize`'s index is its offset plus a
  count, which can wrap, so its callback is not refined (§RF27.4) and
  `toArray` is a loop of its own.
- **A sum written twice:** `spliceStart`'s and `sliceBound`'s `add len
  index`, tested and then answered, were two values, since a goal's cone
  follows a sum to its operands and never back (D830). Each is bound once in
  a `let`. `removeMany`'s `add start 1 < len` is `start < len - 1`.
- **The merge sort's wraps (D851) and `Bytes.Decode`'s offsets (D852).**

### RF27.3 · What it measured

`corpus/refine/core`'s report is 338 lines: 271 goals proved and 67 loops'
invariants. Two of the invariant lines name a sum that dropped a candidate.
One of them is a defect D851 did not fix:
`Bytes.flattenFrom`'s `offset`, the running sum of the pieces' lengths, can
wrap (§RF27.4). The check of `core` took 3.3 seconds, the build's two runs
of the binary included.

D845 keeps that cost out of builds. `corpus/refine/core`'s program, built
warm with no checker variables set, took 1.00 to 1.01 s over five runs
with its one refined signature. With the refinement taken out, it took
0.44 to 0.45 s, the one-run build D833 measured before `core` had a
signature.

`corpus/refine/loops` changed on D848's account, and on no other. `byTwos`'
`0 <= i` is not kept by `i + 2` in 32 bits, and `compareLevels`' bound is
not kept by `level - 1`. Both programs were refused and still are. Their
obligation lines are gone, since nothing assumes the invariant that owed
them. Each error now ends with the note that says which sum it was.
`reject/refinement-not-proved`'s `levels` is the same loop, and its five
errors are now four. The `level = -1` read is refused as before, with two
notes for the two dropped candidates. Its `level - 1` error is gone: only
the invariant read that sum, and D830 owes a sum's range only to a goal
that reads it.

The gates moved in four places, each re-recorded and read:

- `oracle` builds a `checks-core` case with `GENG_REFINE_CORE`, as
  `refine` does. `refine/core` puts 2,767 questions to Z3, and Z3 agrees on
  every one. The gate now asks 7,088 questions over 12 programs.
- `core-golden` pins 12 changed items. The six programs that call
  `Array.sort` lose one binding, `Basics.min`, which the reshaped
  `mergePass` no longer calls.
  `signedInt32` and `float64` are no longer inlined at their calls, since
  D852's lambda makes their bodies larger. That costs one call each time a
  decoder is built, not one per byte. `prim-coverage` and the protobuf case
  gain those bindings. The three dependency hashes changed with `core`.
- `fmt` and `beam` compare against those goldens and moved with them.
- `run` has the reject case above.

### RF27.4 · What the first piece does not do

- **`Bytes.Transient` has no length, so its writes are not refined.**
  `bt_set_u8` and `bt_set_bytes` index without a check natively, and two
  sizes in `Bytes` that can wrap reach them. `flatten` sums its pieces'
  lengths with `+`, which past 2^31 − 1 bytes in all wraps negative, and
  `toHexString` sizes its output as `count * width - (width - 2)`, which
  wraps past about 715 million bytes. A buffer made from either is then
  smaller than what is copied into it. Each needs `Bytes.Transient` to
  carry its size as a measure, and a decision on what a `flatten` past
  `Int`'s range answers. Both are registered.
- **A trusted length assumes the runtime makes no array or `Bytes` longer
  than `Int` allows.** `arr_append`'s promise, the sum of the lengths, is
  what every measure's range already assumes (D801's lengths are not
  capped, but are `Int`s). Natively the sum is formed in 32 bits and would
  wrap first. Registered with the two above.
- **String offsets are not refined.** `str_slice`, `str_char_at`,
  `str_next` and `str_prev` take offsets in code units, which are not
  `String.count`, and need them on codepoint boundaries, which is not
  linear arithmetic.
- **The other preconditions `Core.Prim` lists**, a divisor that is not 0
  and a shift count in range, are guarded in Geng and not refined.
- **`Array.initialize`'s callback is not refined.** Its argument is
  `offset + index`, which wraps for an offset near the largest `Int`, so
  `offset <= i && i < offset + len` would not hold of what it is given.
- **A sum written twice is two values**, and the second knows nothing of
  the first's tests. `core` binds each once. Merging them is sound only if
  each site's obligation is still owed under its own facts, and is not
  built.
- **A `when` over more than two branches is not merged**, nor is an `if`
  in the probe walk (D850). *Since `m4-refine-wrap.md` §WR103 (Dgmk68), up
  to 32 branches are, each under its condition, and past 32 an `Int` or a
  container's measure and elements is one of the branches' with no
  condition.*

## RF28 · Step 7's second piece: `core`'s API

Built 2026-10-21, after §RF27 in the same session. **`Array.getProven` and
`Bytes.getProven` are exposed, each with its index refined and no test of it.
Nine more of `Array`'s functions say the length they answer, and its three
indexed functions refine the index they give their callback. A refinement
that gives the caller a fact asks nothing of it, so a module that calls
only those owes no check, and the build's cut and D829's refusal now look
only at what a signature asks (D853). A function passed for a refined
callback is read as the lambda that calls it, so a named function is
checked against the callback's facts as a lambda is.**

- **D853 · A predicate is a requirement or a fact by its path, and only a
  requirement owes anything outside its own definition.** A predicate on an
  argument, or on a callback's result, is asked of the caller; one on the
  result, or on a callback's argument, is given to it. Each argument step
  in the path turns it over, so a requirement has an odd number. Three
  places read it:
  - The build's cut (`owesCheck`): a module outside `core` owes a check
    when it has a signature of its own or names a function with a
    requirement. A program that calls `Array.map` and `Array.pushLast` and
    has no refinement builds in one run, as it did before §RF28.
  - D829's refusal of a refined function used as a value, which now
    refuses only one with a requirement. `Array.foldl Array.pushLast` is an
    ordinary value; its fact is not known at the calls it is not seen
    making, and nothing depends on it there.
  - A partial application, which is refused only when the function has a
    requirement. `Array.map (Array.pushLast 0) rows` owes nothing.

  A function passed for a refined callback that is not a lambda is read as
  `\i x -> f i x`, by its type's arity, and walked as a lambda passed there
  is. A function with requirements has them asked of the callback's facts,
  and one with none owes nothing. Before, either was "not checked", which a
  build refuses. The lambda's arguments take the callback's own names
  when the function passed is a name, so that the error reads `i`, not a
  made-up name. `$eta` and the argument's place are used otherwise, since
  a binder could capture a name inside an expression.

  **The body of each `getProven` is the primitive, with no test.** D833 builds
  a program that calls one only after the checker has proved every call,
  so no unchecked call reaches a backend. A call the checker cannot see,
  where the function is used as a value or partly applied, is refused
  (D829). A test in the body would be dead code. A crash would be one more
  primitive, and the one place it could fire is a program the checker has
  already refused. `GENG_UNCHECKED_REFINEMENTS`, D825's development
  switch, is the one way to build a program whose reads are not shown in
  range, and its builds promise nothing.

### RF28.1 · What was built

| where | what |
|---|---|
| `Array` | `getProven : (i : Int where 0 <= i && i < Array.length array) -> (array : Array a) -> a`, `@inline`, its body `unsafeGet array i` |
| `Bytes` | `getProven : (index : Int where 0 <= index && index < Bytes.length bytes) -> (bytes : Bytes) -> UInt8`, its body `primGetU8 bytes index` |
| `Array`, result lengths | `map`, `indexedMap`, `reverse` and `set` the same length; `pushFirst` and `pushLast` one more; `prepend` and `append` the sum |
| `Array`, callbacks | `indexedMap`, `indexedFoldl` and `indexedFoldr` give `0 <= i && i < Array.length array` |
| `Array`'s helpers | `mapHelp`, `indexedMapHelp`, `reverseHelp`, `indexedFoldlHelp` and `indexedFoldrHelp` carry the bounds and the transient's length that the results need |
| the checker | `requires` (D853) in `usedAsValue` and the partial-call refusal; `etaExpand` for a function passed for a refined callback |
| the fork | `owesCheck` counts a function only when a predicate of it is a requirement |
| `corpus/refine/callbacks` | `small` passed for `build`'s callback is proved at 3 and refuted at 4; `named` passed for `positive`'s refuted, since it promises no result; `notALambda` now owes nothing |
| `accept/refinements-checked` | uses `Array.getProven` and `Bytes.getProven` and no `getProven` of its own, and gains `mirrored` (`reverse`'s length read through `indexedMap`'s index), `lastDoubled` (`map`'s length) and `byteSum` |

All 320 goals `core` owes are proved, with 105 loops' invariants inferred.
More of `core`'s modules call a refined function now, so more are walked.

### RF28.2 · What it measured

Warm builds of three small programs with no checker variables set:

| program | warm build | |
|---|---|---|
| calls `Array.map` and `Array.pushLast`, no refinement | 0.43–0.44 s | one run, as before |
| calls `Array.getProven 0 a` under `0 < Array.length a` | 0.99–1.02 s | checked, built |
| calls `Array.getProven 1 a` with no test | 0.72 s | refused: `2 <= Array.length a` cannot be shown |

The oracle asks 7,764 questions over its 12 programs, where it asked 7,088,
`refine/core` 3,315 of them where 2,767, and Z3 agrees on every one.
core-golden moves by `core.Array`'s and `core.Bytes`' hashes and by
`accept/refinements-checked`, whose own `getProven` is gone and whose three new
functions and `core`'s helpers they reach take its link from 48 bindings
to 61 before the passes and from 11 to 19 as emitted, which `beam`'s link
check holds the Geng linker to; no other case's
Core moves, `getProven` being called by none of them. `fmt` asked for
`etaExpand`'s two `if`s to be laid out. Of the fifteen gates, these three
failed on the first run and passed after those recordings, and `scaling`
failed once on the BEAM's `inspect-nested` (7.58, 6.35 against 6, the series
registered in §CO10 as stepping ×10 at its last size) beside the others and
passed alone; `getProven` is the only body in `core` that changed.

### RF28.3 · What the second piece does not do

- **`Array.initialize`'s callback is still not refined** (§RF27.4).
- **`slice`, `takeFirst`, `dropFirst` and the rest that clamp do not say
  their length.** Each is a `min` and a `max` over a negative index's
  rule, which the checker reads (D849), but nothing in the corpus needed
  them, and each one owes its own proof.
- **`Bytes` has no length results.** `slice`'s length is `Array.slice`'s
  rule over the bytes, and `flatten`'s sum waits on §RF27.4's
  `Bytes.Transient`.
- **`keepIf`, `mapAndKeepJust` and `partition` say nothing of their
  length**, which is at most what they are given.
- **A function passed for a callback loses the callback's facts about its
  result.** The lambda's body is `f i x`, whose value is fresh unless `f`'s
  own result is refined. `positive 3 named` is refuted although `named`
  answers `i + 1`, because `named` does not say so.

## RF29 · Step 8 built: semver

Built 2026-10-22, §RF14's eighth and last step, at Gilbert's word ("Continue
the refinements work, step 8, semver"). **`geng package diff`, `bump` and
`validate` now give a changed refinement the magnitude D807's entailment
gives it, and print each exposed value's signature with its names and
predicates as written. Before, a refinement was erased before the
comparison, and `at`'s `i < Array.length array` tightened to
`i < Array.length array - 4` was "No API changes detected, so this is a
PATCH change", and `bump` wrote 1.0.1.** The type comparison stays in
Haskell; a value whose erased type is the same in both versions and whose
refinements are not is decided by the checker in the CLI, over both
versions' Core, between two runs of the binary, as a refined build is
(D810, D833).

What the premises said and what was found. D807–D810 held as written: D808
is already enforced (a predicate calling anything but `core`'s measures is
NOT A MEASURE, §RF17), and the comparison's procedure is the checker's own.
Two things needed deciding. §RF11.4's table is by argument and result, and
D853 has since made the line between them a predicate's path, so the rule is
restated by path (D856). And all three commands build both versions and
print in one Haskell process, `bump` asking its question there too, so the
checker's verdicts have to reach that process before it prints (D855).

- **D854 · The documentation carries each exposed value's names.**
  `Docs.Value` keeps, beside the erased type, every name its signature
  gives: the path, the name and the predicate as written (D812), empty when
  the name has none. `docs.json` writes them as a `named` field, only when
  there are any, each path a list of steps, `"arg 1"` or `"result"`, so a
  reader of the old shape reads it unchanged. The diff prints a value as its
  signature is written: `at : (i : Int where 0 <= i && i < Array.length
  array) -> (array : Array Int) -> Int`, a callback's names inside its
  parentheses.

- **D855 · Two runs, as a refined build is.** `Build.fromExposed` keeps each
  module's Core beside its docs (`KeepDocsAndCore`). The CLI's first run of
  `diff`, `bump` or `validate` is asked with `GENG_REFINE_STAGE`: when a
  value is exposed in both versions with equivalent erased types and
  different names or predicates, the binary writes each version's Core of
  those modules to `old/` and `new/`, the values to `values`, and stops with
  nothing printed. `Terminal.Refine.compareVersions` decides each and runs
  the binary again with `GENG_REFINE_VERDICTS` naming a file of
  `Module value MAGNITUDE` lines, each followed by its reasons, and that run
  is the command. With no such value the first run is the command, except
  `bump`'s, which always stops: its question reads our input, and the first
  run is not given it (§RF24's reason). A value whose verdict is PATCH is no
  change; one whose verdict is MINOR is listed as changed with its reasons,
  and its module is MINOR, where before any changed value made a module
  MAJOR. The binary run alone, with neither variable, leaves each such value
  MAJOR, with a line saying the checker did not compare it.

- **D856 · Each place is compared by its path, knowing the requirements on
  the arguments.** A signature's names are matched by path, so a renamed
  argument is the same atom in both versions. At each path where either
  version has a predicate, a missing one being `True`: a requirement (an
  odd count of argument steps, D853) is compatible when the old one implies
  the new, a fact when the new one implies the old. Each implication is
  asked knowing what every call of the version it starts from meets, its
  requirements on its arguments, since a caller's program met the old ones
  and a fact is had only after such a call. Both ways is PATCH, only the
  compatible way MINOR, and otherwise MAJOR, as is a predicate the checker
  cannot read or an implication it cannot decide. The value's magnitude is
  the largest. A MAJOR from a refutation says which values break it, from
  the solver's model: `` `i = 0, Array.length array = 1` met the old one
  and does not meet the new one``. The requirements known make a predicate
  moved from one argument to another a PATCH, and keep a counterexample to
  values a call can have: `count`'s result `1 <= r && r <= n` weakened to
  `0 <= r` is shown with `n = 1`, not with an `n` its own `1 <= n` rules
  out, which is what the first version, comparing each place knowing
  nothing, showed. The questions are the oracle gate's too.

§RF11.4's rows, restated by path:

| path | changed | added | removed |
|---|---|---|---|
| a requirement: an argument, or a callback's result | MINOR when it asks no more, PATCH both ways | MAJOR | MINOR |
| a fact: the result, or a callback's argument | MINOR when it promises no less, PATCH both ways | MINOR | MAJOR |

### RF29.1 · What was built

| where | what |
|---|---|
| `Gren.Docs` | `Value`'s `[Named]`, from `TypedDef`'s refinements; `named` in `docs.json` |
| `Build` | `KeepDocsAndCore` |
| `Deps.Diff` | `Verdict`, `refinementCandidates`; `diff` takes the verdicts, and a changed value's magnitude is its verdict's |
| `Deps.Refinements` | the stage and the verdicts, shared by the three commands |
| `terminal/Package/Diff.hs` | a value printed with its names, a changed one with its reasons |
| `Geng.Refine.Semver` | the comparison; `Check` exposes `predicateOver`, `atomBounds` and `requires` |
| `Terminal.Refine.compareVersions` | the CLI's half, used by `diff`, `bump` and `validate` |
| `corpus/refine/semver/` | three cases, `patch`, `minor` and `major`, each two versions of a module |
| `harness/refine.py` | runs each semver case's `diff`, `bump` and `validate`; `oracle.py` puts their questions to Z3 |

The three cases hold §RF11.4's nine before-and-after pairs and what D853
adds: a callback's argument fact strengthened and weakened, a callback's
result requirement added and removed, a result refinement added, a renamed
argument, and a predicate moved between arguments. `refine.py` builds each as
a package tagged `v1.0.0`, fetched by git from a bare clone, holds `diff
1.0.0`'s output to `expected.txt`, and then `bump`'s and, committed as 1.0.1,
`validate`'s to `versions.txt`: 1.0.1 is good for `patch`, and refused as
MINOR and MAJOR for the others.

### RF29.2 · What it measured

On the probe package of one module, two functions, warm: `geng package diff`
took 0.36 s with no refinement changed, one run, and 0.60 s with one changed,
two runs and the check. The three semver cases ask 48 questions, 14 for
`patch`, 16 for `minor` and 18 for `major`, and Z3 agrees on all of them. The
first version compared each place knowing nothing else. On `minor` and
`major` it gave the same magnitudes, but `count`'s counterexample had
`n = 0`; and by its rule the moved predicate is MAJOR, `lo <= hi` being a new
requirement on `lo` with nothing known of `hi`. That is why D856 knows the
requirements; `patch` was written after.

The oracle asks 7,812 questions over 15 programs, the 7,764 of §RF28.2 and
the 48. All fifteen gates pass on the first run; fmt-fuzz was not run, the
syntax being unchanged.

### RF29.3 · What step 8 does not do

- **A package's own goals are not checked by `validate`.** `validate`,
  `bump` and `diff` build docs, not a program, and the checker is not run
  over the package's bodies; a package that refines a function it cannot
  prove would publish. §RF24.2's "a package built alone" is this; §RF30
  surveys it, and §RF31 builds the check (D858–D861).
- **An exposed operator's function is compared by its type only.** A
  `Binop` in the docs carries no names, so a refinement on the function an
  operator names is not seen. §RF33.2 finds it cannot arise today, and
  registers it.
- **A callback's result requirement is compared without the facts the
  callback's own arguments are given**, which is sound and can call MAJOR a
  change that is not one. §RF33 closes it (D865).
- **A path through a type alias** is not printed with its names, since the
  docs' type has the alias, not its arrows; the comparison, over Core, is
  not affected.
- **The diff prints qualified type names** (`Basics.Int`), as it did before
  for every type, and `validate`'s refusal names `geng diff`, not
  `geng package diff`; both are inherited.

## RF30 · Survey: a package's own goals

Surveyed 2026-10-22; nothing is built. **A package's author has no command
that checks the package's own goals other than its tests. `geng make` with
no module, `geng docs` and `geng package validate` all accept a package
whose goals are not proved, and `validate` passes it for publishing. The
goals are checked instead in every application that lists the package in
its manifest, whether or not it imports it. Such an application is refused
for goals its author cannot fix, and every build of it runs the binary
twice: 0.87 s where the same application without the dependency takes
0.29 s.** This is §RF24.2's "a package built alone" and §RF29.3's first
item. D857 records the survey; §RF30.6 has Gilbert's answers, D858–D861,
and §RF31 builds them.

- **D857 · A package's goals are checked only where an application builds
  it, and §RF30 measures what that does.** Only `core` has refinements
  today, and D845 keeps its goals out of builds, so no package has been
  affected yet. The first other package that refines a function meets all
  of what follows.

### RF30.1 · What each command does with the goals

The probe is a package, `example.com/refined`, with one module and two
exposed functions, each owing a goal that cannot be proved:

- `third` requires `1 <= Array.length arr` and reads `Array.getProven 2 arr`.
- `size` promises `1 <= n` of `Array.length arr`.

An application lists the package by path in `[sources]`.

| command | what it did |
|---|---|
| `geng make` in the package, no module named | `Success! Compiled 1 module.` |
| `geng docs` in the package | `Success!` |
| `geng package validate`, 1.0.1 over 1.0.0 (only `third`'s body changed) | `Everything looks good!` |
| `geng make Main` in the application, which imports `Refined` and calls nothing | refused, both goals, each error naming the file under the package's `src/` |
| the same, with the import taken out | refused, the same two errors |

`geng make` with no module and `validate` build through `Build.fromExposed`,
which D833's cut never sees. `validate` with no previous version, a first
release, makes the same build and does not reach D855's stage at all. A
package's tests are an application listing the package by path
(`packages/refine/tests/geng.toml`), so `geng test` is refused as the
application above is; that is read from the manifest, not run.

`Generate.owesCheck` cuts a build when any module outside `core` has a
signature or calls a refined function. "Any module" is every module of
every dependency the manifest lists, which is why an application that
imports nothing from the package is checked and refused.

### RF30.2 · What it costs an application

Warm, five runs each, with the probe made provable (`third` requiring
`4 <= Array.length arr`, `size` promising `0 <= n`):

| application | seconds |
|---|---|
| without the dependency | 0.29–0.30 |
| lists the refined package, imports nothing | 0.86–0.88 |
| imports it | 0.86–0.88 |

`validate` on the package took 0.39–0.44 s, with no check. The 0.58 s
difference is D834's registered cost, two runs of the binary and the
check between them. Until now it was paid only by a program that refines
something itself. With a refined dependency, every application that lists
it pays it on every build, by its dependency's choice. `core` avoided this
through D845, which is open to `core` alone because it is the only package
whose version is fixed by the compiler.

### RF30.3 · What a check in `validate` needs

- **The Core.** `validate` already builds the new version with
  `KeepDocsAndCore` (D855), which gives the package's own modules' Core.
  The checker also needs every dependency's signatures, `core`'s measures
  among them, which `Generate.programCore` reads from the package cache
  for `make`.
- **The stage.** The first run writes that Core beside D855's two versions
  when any of the package's modules has a signature or calls a refined
  function: D833's rule, applied to the package's own modules. A first
  release, with no previous version, would stage it too.
- **The walk.** `Terminal.Refine.checked` is what `make` uses. It would walk
  the package's own modules and read the dependencies' signatures, as it
  already reads `core`'s.
- **The refusal.** `REFINEMENTS NOT PROVED` with D811's errors, located in
  the package's `src/` as an application's are in its own.
- **The cost.** A refined package's `validate` would take the second run
  and the check, expected near `make`'s 0.58 s. That is not measured until
  it is built, and a package with no refinement keeps one run.

`geng make` with no module named would take the same path, through
`fromExposed`. It is the build a package's author runs most, so it is
where an unproved goal would be found first.

### RF30.4 · What an application does with a dependency's goals

Checking `validate` does not by itself change what an application does,
and there are three positions:

- **(a) As now: every dependency is checked on every build.** This is
  sound, and §RF11.3 says nothing published is taken on trust. It costs
  0.58 s per build, and it refuses an application for goals in someone
  else's package.
- **(b) A dependency's version is checked once and recorded.** A tagged
  version in the package cache does not change (D101). Its goals depend on
  its source, on its own dependencies' signatures as resolved, and on the
  checker. A record keyed by all three would be exact, which D828's record
  was not (D834). A path source changes under the cache and would always
  be checked. This is a cache, and D834's register entry already gives the
  cheaper fix of writing only the modules the checker reads.
- **(c) A validated package is trusted.** This is not sound. Nothing makes
  a tag pass `validate` before it is published, and a newer checker can
  refuse what an older one proved.

D834 and "measure before optimizing" both say (a) until a real package
measures more than a sub-second cost.

### RF30.5 · Questions

1. **`validate` checks the package's own goals and refuses one not proved,
   for a first release too?** Leaning: yes. It is the gap, and the
   machinery is D855's stage plus `checked`.
2. **`geng make` with no module named checks the same way?** Leaning: yes.
   It is a package author's everyday build. `geng docs` does not; it builds
   documentation, and `validate` covers publishing.
3. **An application goes on checking its dependencies on every build,
   (a), with (b) registered under the key above?** Leaning: yes, by D834.
4. **A dependency's refused goal says whose it is?** Today the error names
   the file under the dependency's `src/` and nothing more. Leaning: add a
   line naming the package and its version, saying the application's
   author cannot fix it there and can choose another version.

### RF30.6 · Gilbert's answers

Yes to all four, 2026-10-22, with the rule they come from: **Geng prefers
correctness over everything else by default, and gives a strong guarantee
of it.** A check is not traded for speed by default; its cost is measured
and registered.

- **D858 · `validate` checks the version's own goals and refuses one not
  proved, a first release too.** The previous version is not checked; it is
  already published.
- **D859 · `geng make` with no module named checks a package as a program
  is.** `geng docs` does not.
- **D860 · An application checks every dependency on every build**, §RF30.4's
  (a), at 0.58 s a build with a refined dependency. (b), a record per
  dependency version keyed by its source, its dependencies' resolved
  versions and the checker, is registered, not built. (c) is not taken.
- **D861 · A dependency's refused goal says whose it is**: a line naming
  the package and its version, saying the project cannot fix it and that the
  package's author or another version can.

## RF31 · A package's own goals built

Built 2026-10-22. **`geng make` in a package and `geng package validate`
check the package's own goals and refuse one not proved, with D811's errors
located in the package's `src/`. A package with no refinement is built and
validated in one run, as before. An application refused for a dependency's
goal is told whose it is, and the dependency's file is shown from the
project, `../repo/src/Refined.geng`, where that is shorter than its path from
the root.**

### RF31.1 · What was built

| where | what |
|---|---|
| fork, `builder/src/Build.hs` | `KeepCore`, a docs goal that keeps each module's Core and makes no docs; `toCore` takes a cached module's Core too |
| fork, `builder/src/Generate.hs` | `packageCut`: D833's cut over a package's modules and its dependencies', writing to a subdirectory of `GENG_REFINE_STAGE`; `refinementCut` shares it |
| fork, `terminal/Make.hs` | `geng make` with no module builds with `KeepCore` and cuts there (D859) |
| fork, `terminal/Package/Validate.hs` | the version being validated is built and cut to `own` (D858); a first run that stopped there stops for the comparison too, so both are done between the same two runs |
| fork, `builder/src/Reporting/Exit.hs` | `ValidateBadGenerate`; `REFINEMENTS NOT CHECKED` says "project" and "run the command through geng", since a package meets it now |
| fork, `src/Terminal/Refine.geng` | `checkGoals`, the check without the second run; `compareVersions` checks `own` first and gives the second run `GENG_REFINE_CHECKED` beside `GENG_REFINE_VERDICTS`; a dependency's error gains D861's line, and its path is the shorter one |
| fork, `src/Main.geng` | `validate` gives the checker the version's sources, so its errors show the source |
| `corpus/refine/package/` | `unproved` and `proved`: a package, and an application listing it by path |
| `harness/refine.py` | runs each package case's `geng make`, its `validate` as a first release, and the application's build, held to `expected.txt` |
| `harness/oracle.py` | puts each package case's questions to Z3 |

The binary run alone, with neither variable set, refuses a package that owes
a check, as it refuses such a program.

### RF31.2 · What it measured

Warm, five runs each, on §RF30.1's probe made provable:

| command | seconds |
|---|---|
| `geng make` in the package, its refinements taken out | 0.29–0.32 |
| `geng make` in the package | 0.88–0.96 |
| `geng package validate`, 2.0.0 over 1.0.0, own goals and comparison | 1.10–1.21 |

`unproved` is refused by all three commands, two errors each, the
application's with D861's line; `proved` passes all three. The oracle asks
7,818 questions over 17 programs, the package cases' six among them, and Z3
agrees on all. `cabal test` passes its 425 examples.

Of the fifteen gates, thirteen passed on the first run: refine at 14 cases,
the oracle at 7,818 questions, the rest unmoved. fmt failed on
`packages/refine/src/Geng/Refine/Semver.geng`, six one-line `if`s from
§RF29: the gate checks only tracked files, and the file was not yet tracked
when §RF29's gates ran. It is formatted now. beam failed on two of the
runtime's 111 rows, a `sys` call during a declared sleep and a parent's
shutdown, each a task finishing before the message reached it under the
full run's load; nothing here touches the runtime. Rerun together, fmt and
beam both pass.

### RF31.3 · What this does not do

- **`geng package bump` and `diff` do not check the package's own goals.**
  Neither publishes; `validate` is the gate.
- **D860's (b) is registered**, not built.
- **A dependency fetched into the cache is shown by its path from the
  root**, which is the cache's, long and wrapped by the report's bar at 80
  columns, as any long path is.

### RF31.4 · Upstream's module names, not taken

The drift run at §RF31's close-out found `compiler-common` 7e7211b:
`ModuleName.fromString` reads a section's first letter with
`Variable.isUpperCaseLetter` and the rest with `Variable.isInner`, where it
asked `Char.isUpper` and `Char.isAlphaNum`, so `Slug_`, `Åberg` and `ǅa`
become module names and `Hey🫵` does not.

**D862.** It is not taken. `fromString`'s ASCII rule is D171's
(`m1b-str.md` §T25): a module name is a file name, and the formatter's parser
refuses a non-ASCII or `_` name by asking `fromString`. A first hand port took
the commit, and the fmt gate caught it: `reject/module-name-not-ascii`'s
alias `Dictionary_Of_Things` parsed. The port is reverted. Upstream's five
inputs are kept as tests of D171 instead, each expecting `Nothing`, so
`compiler-common`'s suite counts 475 where it counted 470, on node, the BEAM
and native.

## RF32 · `Bytes`' sizes, checked

§RF27.4 registered that two sizes in `Bytes` can wrap and reach writes that
are unchecked natively. This section measures it, records what Gilbert decided
on 2026-10-22, and builds it.

### RF32.1 · What every target did

Four probes, each a corpus case built on `geng-hs`, `geng-beam`, `geng-c` and
stock Gren. The pieces are one megabyte shared, so a probe of four gigabytes
needs one megabyte:

| probe | the sum | node | BEAM | native | stock |
|---|---|---|---|---|---|
| `flatten` of 2048 MB | -2^31 | `RangeError` at `new ArrayBuffer` | `binary:part` out of range | the allocation of 2^64 − 2^31 bytes fails, "out of memory" | 2147483648 |
| `flatten` of 4097 MB | wraps to 1 MB | `RangeError` at `Uint8Array` | `binary:part` out of range | **writes past a 1 MB buffer** until it faults in the stack's guard, reported as "stack exhausted" | 4296015872 |
| `toHexString` of 683 MB, padded | negative | `RangeError` | `binary:part` out of range | "out of memory" | did not compile (core 7.4.2 has no `toHexString`) |
| `Encode.sequence` of 4097 MB | wraps to 1 MB | `RangeError` | `binary:part` out of range | **writes past the buffer**, as `flatten` | 4296015872 |

The native nursery lives on the program thread's stack (§SW, `geng.c`), so a
copy past a young buffer runs over the nursery and the stack before it reaches
the guard; the "stack exhausted" message names where it faulted, not why. A
smaller overrun would not fault at all. `Encode.sequence` was a third site
§RF27.4 had not named. Its `arr_append` row was out of date: native
`Array.append` and `String.append` already crash naming the limit past
2^31 − 1 (`m3-sweep.md`, the string-append fix).

### RF32.2 · What was asked, and answered

Gilbert first asked for `Maybe` results and refined variants, and questioned
`Int` as the unit of size. Two answers followed from the discussion, and the
third is what was built:

- **`Int` stays the size unit.** D2 rejected a 64-bit `Int` for JavaScript's
  sake (`DESIGN.md` §3.1: `Int64` there is `BigInt`, 20–30× on arithmetic
  loops, D74), and M1 kept every length an `Int` so that an index needs no
  conversion. Gilbert accepts it on that basis; if JavaScript is dropped as a
  platform some day, sizes may move to `Int64`. A 64-bit `Int` would cost the
  BEAM too, past its small integers at about ±2^59, which is not measured.
- **Running out of memory stays a crash**, in pure code as everywhere: no
  functional language types it (GHC's `HeapOverflow` is an `IO` exception,
  OCaml's `Out_of_memory` usually aborts, Erlang kills the process at a
  `max_heap_size`, Rust aborts unless `try_reserve` is called), and under
  Linux's overcommit `malloc` rarely fails at all; the OOM killer ends the
  process later. A `Maybe` could not report it.
- A size past 2^31 − 1 is not running out of memory: it is deterministic and
  known before anything is allocated. `Maybe` everywhere was built first and
  measured in the ripple: `protobuf`, `os`'s path text, `url`, the compiler's
  Core writer and its `Git` module, about 45 call sites, nearly all of which
  could only `withDefault` a wrong value for a case that needs two gigabytes.

**D863 · Every write into a bytes transient is proved within it.**
`Bytes.Transient` gains `length`, the primitive `bt_length` (wire code 190,
appended) and the checker's measure `Bytes.Transient.length`, accepted by the
front end's measure list and the checker's. `new` requires `0 <= n` and gives
`length r == n`; `setU8` requires `0 <= i < length t`, `bt_set_bytes` that the
piece fits, and each keeps the length. `Bytes`' and `Bytes.Encode`' loops
test each write against the length, which the sizes they make the transient
with always pass, and the sums are tested as subtractions, which cannot wrap.
`refine/core` holds 457 goals proved where there were 320.

**D864 · A result past 2^31 − 1 bytes ends the program, naming the limit;
a checked form answers `Nothing`.** Gilbert's choice of the three put to him:
the plain functions keep their types and end the program as running out of
memory would, with `Error: Bytes: the result is longer than 2^31 - 1 bytes`
on every backend, the words `Array.append`'s are in; beside them, after
D147's `*Checked`, a form that answers `Nothing`; and for `toHexString`, a
refined form the checker proves cannot reach it.

| plain | checked | refined |
|---|---|---|
| `Bytes.flatten` | `Bytes.flattenChecked` | — (a sum over an array cannot be stated) |
| `Bytes.Encode.encode` | `Bytes.Encode.encodeChecked` | — |
| `Bytes.toHexString` | `Bytes.toHexStringChecked` | `Bytes.toHexStringProven`, `Bytes.length bytes <= 715827882` |
| `Bytes.toStringLossy` | `Bytes.toStringLossyChecked` | — |
| `Protobuf.Encode.encode` | `Protobuf.Encode.encodeChecked` | — |

The crash is the primitive's: `bt_new` given a length below 0, which stands
for one past the limit, throws on JavaScript, raises `geng_limit` on the BEAM,
which the runtime reports in node's words, and calls `geng_crash` natively.
`Bytes` and `Bytes.Encode` declare `bt_new` a second time without the
requirement for it; the checked and refined forms call `Bytes.Transient.new`,
whose requirement the checker proves. `Geng.Core.Wire.write`, which answers a
`Result` already, uses the checked forms, so the compiler reports a module
whose Core is too long rather than ending. A sequence whose width would pass
the limit holds -1, which `encode` and `encodeChecked` find.

### RF32.3 · What holds it, and what it costs

`accept/bytes-size-limit-checked` holds the checked forms at a sum of exactly
2^31, at one wrapped to a megabyte, and across nested sequences, and
`toHexStringProven` under a caller's test; `accept/bytes-size-limit-crash` holds
the message and status 1 after a written line. Both pass on all eleven Geng
targets; stock lacks the checked forms (`bytes-checked`) and skips them. A
call of `toHexStringProven` with no test is refused at build, as the case's first
draft was.

Warm, the median of seven runs, `--optimize`, built against `core` before and
after:

| row | node before | after | native before | after |
|---|---|---|---|---|
| encode u8 ×1M | 86.5 ms | 89.4 (1.03×) | 31.4 | 30.3 (0.96×) |
| encode u32 LE ×250k | 12.7 | 14.4 (1.13×) | 9.1 | 7.5 (0.82×) |
| encode f64 BE ×125k | 11.2 | 11.8 (1.05×) | 5.2 | 3.7 (0.71×) |
| encode bytes ×1000 | 0.46 | 0.52 (1.13×) | 0.12 | 0.12 |
| flatten 1000 chunks | 0.38 | 0.32 (0.84×) | 0.06 | 0.06 |
| toHexString 1 MB | 5.7 | 6.2 (1.09×) | 1.8 | 1.6 (0.89×) |

`flatten` and `toHexString` read the length once and carry it as a refined
argument, `size == Bytes.Transient.length transient`; a first build that
read it at every write cost 1.79× and 1.40× on node. `Bytes.Encode`'s
writer reads it once an encoder, since its sequence threads the transient
through `Array.foldl`'s record, where the checker does not follow a length.

Of the fifteen gates, ten passed on the first run. Five moved for reasons this
work explains, and passed once those were recorded:

- refine: `refine/core`'s recording predated the refined `size` argument, and
  gains its goals, every one proved.
- core-golden: 69 cases move by the specializer's fresh names, which count
  core's new bindings, and the Bytes cases by the new writers. fmt checks the
  same recordings over formatted sources, and beam's link check follows them.
- wire: `malformed/no-such-prim` named code 190, which is `bt_length` now, and
  names 191.

The oracle asks 9,076 questions, and Z3 agrees on all. fmt-fuzz was not run,
since the syntax is unchanged.

### RF32.4 · What this does not do

- **Every other growth past 2^31 − 1 still ends the program**, as it did:
  `++` on `String` and `Array`, `String.repeat`, `Array.pushLast` and the
  rest, natively with a message, on node far sooner for a string (536,870,888
  UTF-16 units). They have no checked forms.
- **`os`'s text** of a path, an argument or a variable is
  `Bytes.toStringLossy`'s, and ends the program past the limit with it.
- **A `Bytes` built natively by other primitives** is not refined:
  `str_to_utf8` and the externs answer what they answer.

## RF33 · The semver gaps: a callback's result, and operators

Taken 2026-10-22 at Gilbert's word, the second of the four items he put
before the native application: §RF29.3's two gaps in the comparison, a
callback's result requirement compared without its arguments' facts, and an
exposed operator compared by its type only. **The first is closed (D865).
The second cannot arise today, and is not built: only `core` declares an
operator, and none of `core`'s nineteen operators names a function a
refinement can be written on.**

- **D865 · A callback's result is compared knowing what both versions give
  that callback's arguments.** At a place that is the result of a callback,
  each way of the implication is asked knowing, besides D856's requirements
  on the arguments, each predicate either version puts on the callback's
  own arguments. A caller's callback was written against the old version:
  it answers what the old version asked for an argument the old version
  promised. The new version calls it with an argument the new version
  promises, and relies on the answer only for those. So the old version's
  facts and the new version's are both had. Where the new version promises
  less of an argument than the old one, that argument's own place is MAJOR,
  and the value with it. A result that is not a callback's is D856's, and a
  callback's argument is compared as before.

  Before, `bounded`'s `r <= x` rewritten as `r <= x && r <= x + x`, the
  same for every `x` with `0 <= x`, the only `x` either version gives the
  callback, was MAJOR, `` `r = -1, x = -1` met the old one and does not
  meet the new one``: an `x` no call can have. It is a PATCH now, and
  `stretch`'s `r <= x` loosened to `r <= x + x` is a MINOR, where it was
  MAJOR too.

### RF33.1 · What was built

| where | what |
|---|---|
| `Geng.Refine.Semver` | `callbackArguments`, the predicates both versions put on a callback's arguments, and `comparePlace` asking each way knowing them |
| `corpus/refine/semver/patch` | `bounded`, a callback's result requirement rewritten, the same given its argument's fact: PATCH |
| `corpus/refine/semver/minor` | `stretch`, a callback's result requirement loosened given its argument's fact: MINOR |

### RF33.2 · Operators

§RF29.3 registered that a `Binop` in the docs carries no names, so a
refinement on the function an operator names would not be compared, and a
change to it would be a PATCH. Before building that, whether it can happen:

- **Only `core` declares an operator.** `Parse.Module` reads `infix`
  declarations only when `Pkg.isKernel`, and that is `core` alone. A
  package `geng package diff` compares is any package, but an operator in
  one is always `core`'s.
- **None of `core`'s operators can carry a refinement.** `core` declares
  nineteen, all in `Basics`. Eight name class methods, which have no
  signature of their own to refine: `+`, `-`, `*` and `^` `Num`'s, `//`
  `Integral`'s, `/` `Fractional`'s, `++` `Appendable`'s and `==` `Eq`'s.
  `&&` and `||` take `Bool`s, and `/=`, `<`, `>`, `<=`, `>=`, `<|`, `|>`,
  `<<` and `>>` take type variables. D822 lets a predicate read
  a name only when it is an `Int` or through a measure, and neither
  `Bool` nor a type variable has one, so no name on those arguments can be
  read, and D821 refuses a name that is not read.

So the gap needs an operator in `core` whose function takes an `Int` or a
type with a measure and is refined, which is a change to `core` and to the
language's operators. What closing it would take, measured from §RF29's
code: `Docs.Binop` carrying the function's name and its names as
`Docs.Value` does (D854), a `named` and a `function` field in `docs.json`;
`refinementCandidates` and the stage naming each version's function for an
operator, whose name may differ between them; and the binops' changes
taking verdicts as the values' do. Its test needs a package that is `core`,
since no other can declare an operator. Not built; registered, with the
condition that makes it matter.

### RF33.3 · What it measured

The three semver cases ask 56 questions where they asked 48, four for each
new value, its result's place and its argument's, each both ways; Z3 agrees
on all. `bounded` and `stretch` were MAJOR on §RF32's binary and are PATCH
and MINOR now; the other cases' output is unchanged. The oracle asks 9,084
questions over 17 programs.

Of the fifteen gates, thirteen passed on the first run. fmt refused
`Semver.geng`'s new `isArgument`, a line layout only, and passes formatted;
beam failed two runtime rows, `sys` during a declared sleep and a parent's
shutdown, timing rows under the load of the other gates, untouched by this
work, and passes alone. fmt-fuzz was not run, the syntax being unchanged.

### RF33.4 · What this does not do

- **A fact moved between a callback's arguments is MAJOR.** A callback's
  argument is compared knowing only D856's requirements, not its sibling
  arguments' facts. A probe, `((x : Int where 0 <= x) -> (y : Int where
  x <= y) -> Int) -> Int` rewritten with `x <= y` on `x`, the conjunction
  unchanged, is MAJOR: `` `y`'s refinement `x <= y` is gone ``, with
  `x = 1, y = 0`. Sound, and the callback's facts compared as a
  conjunction would make it a PATCH.
- **A callback signature that does not fit on a line is printed with its
  parentheses on lines of their own**, `(` and `)` alone around the
  callback's arrows, by D854's printer; the same probe shows it.
- **An operator** (§RF33.2), registered.

## RF34 · Survey: refined type aliases

Taken 2026-10-22, the third of Gilbert's four items before the native
application. D816 left refined type aliases until the native application
showed whether they are wanted; Gilbert has put them before it, so this
survey measures what there is to go on now and what building them takes.
Nothing is built. **The form parses and formats today, and only
canonicalization refuses it. Expanded where it is used, a refined alias
needs no change to the checker, but its predicate has to be in the
interface of the module that defines it, which no refinement is today. A
predicate reading only its own value covers 21 of `core`'s 132 refined
places, 16 of them `0 <= n`. The 111 others read another argument, which
an alias whose parameters are types cannot name.**

### RF34.1 · What the code does now

- **Both parsers read it.** `type alias Nat = (n : Int where 0 <= n)` is
  D814's form as an alias's body. The parser builds `Src.TNamed` for it as
  it does in a signature, and `geng fmt --check` passes the probe as
  written.
- **Canonicalization refuses it.** `canonicalizeAlias` canonicalizes the
  body as `Error.InAlias`, which answers `MISPLACED REFINEMENT`, "it is in a
  type alias", citing D816. That is the only thing standing in the way of
  the form.
- **The checker reads refinements by path from Core's signature table**
  (D824), each one a name, a path and a predicate, whatever wrote it. A
  signature's names come from `toSignature`'s walk of the arrows
  (`spine`, `position`), where each position's type is canonical and an
  alias is still a `Can.TAlias` with its body. So a refined alias expanded
  at the position where it is used, its name given the position's, is a
  `Can.Refinement` like any other, and `Geng.Refine.Check`, the errors and
  semver over Core read it unchanged.
- **A refinement is not in the interface** (§RF3, D828), and
  `Can.Expr` has no `Binary` instance. Signatures do not need one: each
  module's own Core carries its own, and the checker reads every module's
  Core on every build (D834). An alias is different. A module that uses
  another module's `Nat` canonicalizes `Nat`'s predicate into *its own*
  signature table, from `Nat`'s `Can.Alias` in the interface. If the
  interface did not carry the predicate, the user's Core would be built
  without it. If it carried it but D99 did not see it change, a tightened
  `Nat` would leave its users' Core stale, since D99 recompiles a module
  only when an import's interface changed. So the predicate goes in the
  interface, and a changed predicate is a changed interface.

### RF34.2 · What there is to refine

Every package in the repository and the vendored ports: **405 type
aliases, 362 of them records, none an `Int` and none a function type**, and
none of the compiler's own 86 in its Geng source either.
The rest are names for another type (`Value = Json.Value.Value`, `Parser =
A.Parser {} Problem a`). No existing alias would become refined.

The refined places, every `(name : T where p)`, are in `core`: 132 there,
14 in `gren-format-lib`'s formatter tests, none elsewhere, since nothing
else has refinements yet. By what `core`'s predicates read:

| shape | places |
|---|---|
| its own value only: `0 <= ·` 16, `0 < ·` 2, `-1 <= ·`, a `Bytes` length bound, an empty transient | 21 |
| an index into another argument, `0 <= · && · < Array.length a` and its `Bytes` and transient forms | 20 |
| a bound by another argument, `0 <= · && · <= n`, `· <= n` | 15 |
| an equality with another argument or its measure, a length equal to another's, to it plus one, or to a sum | 55 |
| the rest, 18 shapes, mostly a bound by another argument's measure or offset, `0 <= · && · + 4 <= Bytes.length b` | 21 |

An alias whose parameters are types names a predicate over its own value,
so 21 of the 132 places, and `Nat` would be most of them. The index
shape, 20 places, needs the container as a parameter, `Index a` meaning
`0 <= · && · < Array.length a` for an argument `a` of the same signature:
a type that takes a value, which Gren's aliases do not, and which would
change the type parser and the kind of every alias. Liquid Haskell has
both: `{-@ type Nat = {v:Int | 0 <= v} @-}`, and value parameters
written in capitals, `{-@ type Btwn Lo Hi = {v:Int | Lo <= v && v < Hi} @-}`.

### RF34.3 · What D814's form makes of an alias

- **The name.** `Nat`'s `n` is the predicate's own name. Used as `(i : Nat)`
  the position is named `i` and the predicate reads `i`; used as a bare
  `Nat` the position has no name a predicate can read, and the refinement
  is kept under the alias's `n`. A refinement at a position is keyed by its
  path (D853), so a bare `Nat` beside an argument already named `n` is two
  places, but the errors print names, and would need the alias's name kept
  apart from the signature's.
- **More than one.** `(i : Nat where i < 10)` is `Nat`'s predicate and the
  written one, both of them asked. An alias of a refined alias,
  `type alias Small = (s : Nat where s < 10)`, the same.
- **A function type.** `type alias Visit = (i : Int where 0 <= i) -> Int`
  is a callback alias. Its positions are paths under the position it is
  used at, as a callback written out is. §RF29.3 already notes the docs do
  not print a path through an alias.
- **Anywhere else.** `Array Nat`, `{ count : Nat }`, a variant's argument
  or `Maybe Nat` are places with no value a signature names (D816's record
  fields among them). Erasing the predicate there would type-check and
  promise a reader something nothing checks; refusing it is D816's rule as
  it stands for a name, `MISPLACED REFINEMENT` saying the alias is refined.
- **The errors** (D811) excerpt the predicate from the module that wrote it.
  An expanded alias's predicate is written in the alias's module, possibly
  another package's, which D840's source table holds only for the modules
  the build read; a dependency's is there, by D861.

### RF34.4 · What building it would take

| where | what |
|---|---|
| `Canonicalize/Environment/Local.hs` | `canonicalizeAlias` walks the body as `toSignature` does, a name and predicate at the top and at each callback position, canonicalized against the alias's own names; anywhere else stays refused |
| `AST/Canonical.hs` | `Can.Alias` carries its refinements by path |
| the interface | the predicate in `.greni`: D808's content only (integers, names, `core`'s measures, `+ - *`, the comparisons, `&& || not`), so a small encoding of its own, not `Can.Expr`'s; every alias's interface entry changes shape, and D99 then recompiles a refined alias's users when it changes |
| `Canonicalize/Type.hs` | `position` and `positionType` expand a refined `TAlias` at a signature position into a `Named` under the use's name, renaming the predicate's; refuse one anywhere `canonicalize` is used |
| `Gren.Docs`, `Deps.Diff` | an alias printed with its refinement, and an alias whose refinement changed compared by D856 as its users' values already are over Core |
| the checker, semver, Core | nothing |
| `corpus/refine/` | an alias in a signature, named and bare, a callback alias, one over another, and one across modules and packages; `reject/` the misplaced uses |

### RF34.5 · Questions for Gilbert

1. **The form: `type alias Nat = (n : Int where 0 <= n)`, D814's
   parenthesised name as the whole body?** It parses and formats today, and
   says which name the predicate reads. Leaning: yes.
2. **No value parameters in the first design?** They are what `core`'s
   index shape needs, 20 places, and they make a type take a value: a
   change to the type parser, to every alias's kind and to the type
   checker. Leaning: no, an alias refines its own value only, and value
   parameters wait for a program that wants them.
3. **A refined alias only where a signature names a value, refused in a
   type argument, a record field or a variant?** Leaning: yes, refused
   (D816's rule for a name, and correctness over a silent erasure).
4. **`core` gains `Nat`?** It would rewrite 16 signatures, a choice of
   name `core`'s API makes once. Leaning: not with this work; what `core`
   exports is a separate decision.

*Answered 2026-10-22 (Gilbert): the first three as leaned; the fourth the
other way, `core` gains `Nat` now. §RF35 builds them (D867–D872).*

- **D866 · Refined type aliases surveyed.** The form is free; the checker
  needs nothing; the interface carries a refined alias's predicate in an
  encoding of D808's content; an alias refines its own value only, which is
  21 of `core`'s 132 places; and the four questions above wait on Gilbert.

## RF35 · Refined type aliases built

Built 2026-10-22, after Gilbert answered §RF34.5: the first three as
leaned, and the fourth the other way, `core` gaining `Nat` now ("it seems
like a perfect place to put it"). **`type alias Nat = (n : Int where 0 <=
n)` is accepted, and wherever a signature names a value it is written as
(`Nat`, `(i : Nat)`, `(i : Nat where i < 10)`), it is that value's
refinement, asked of every call and known in the body. `core`'s `Basics`
exposes `Nat`, and its 16 `(x : Int where 0 <= x)` places are written
`(x : Nat)`, the goals `refine/core` holds unchanged.**

- **D867 · A type alias is refined as the whole of its body**, D814's
  `(name : Type where predicate)`, its predicate reading only that name.
  A name anywhere else in an alias, on a function type's argument for one,
  stays `MISPLACED REFINEMENT`.
- **D868 · No value parameters.** An alias's parameters are types; an
  alias whose predicate needs another argument, `core`'s index shape, waits
  for a program that wants it.
- **D869 · A refined alias goes only where a signature names a value**: an
  argument or the result of a top-level or `let` signature, a callback's
  included. In a type's argument (`Array Nat`, `Maybe Nat`), a record's
  field, a variant, another alias's body, an expression's annotation, a
  method's or an extern's signature, it is refused, `` `Nat` is a refined
  type alias, and it is an argument of a type``, since nothing there is a
  value its predicate is about, and erasing it would promise a reader what
  nothing checks.
- **D870 · `core`'s `Basics` exposes `Nat`**, beside `Int`, so every
  module has it by the default imports. A module declaring a `Nat` of its
  own, a custom type or an alias, gets its own, as with any name the
  default imports give. `Basics` could not write a refinement before: the
  operators it declares were in its importers' scope and not its own, and a
  predicate is made of them. A module's own `infix` declarations are now in
  its scope too, each with its target's written signature or method
  annotation, which is what an importer reads from the interface. Only
  `Basics` declares any.
- **D871 · A refined alias's predicate is in its module's interface.**
  `Can.Alias` carries the name, the canonical predicate and its source. The
  predicate is written in a small encoding of D808's nodes only (literals,
  names, measures, `True` and `False`, the operators), unnumbered, since
  the module that reads it numbers its own; two aliases are the same when
  their name and source are, so a changed predicate is a changed interface
  and D99 recompiles the alias's users.
- **D872 · An alias is expanded where it is written.** In `toSignature`'s
  walk a position written as a refined alias is a name with the alias's
  predicate, renamed to the position's name, node and source alike (`0 <= i`
  for `(i : Nat)`), with a predicate written there conjoined after it. A
  bare alias is named as the alias names its value, unless its signature or
  one around it gives that name, when a number is added (`n2`). The checker,
  the errors and semver read the result as any refinement: nothing in
  `packages/refine` changed. In the docs and the diff, an alias prints its
  refinement, and one whose name or predicate is written differently is a
  changed alias, MAJOR, since its users' callers and their own proofs both
  read it; each value using it is compared by D856 as before.

The aliases of a module are put in scope before its classes, values and
operators, which a predicate reads, so they are read twice: once to say
which are refined, so that a refined one is refused inside another alias,
and once, when the module's scope is complete, for the predicates.

### RF35.1 · What was built

| where | what |
|---|---|
| `AST/Canonical.hs` | `Alias` carries `Maybe AliasRefinement`; its binary encoding, and the predicate's (D871) |
| `Canonicalize/Type.hs` | `canonicalizeAliasBody` (D867); `refuseRefined` (D869); `refinedAliasAt`, `withAlias`, `renamePredicate`, `renameSource` and `distinctAliasNames` in the signature walk (D872) |
| `Canonicalize/Environment/Local.hs` | `addOwnBinops` (D870) and `refineAliases`, the second read |
| `Canonicalize/Environment.hs`, `Foreign.hs` | `Env.Alias` carries the refinement from the interface |
| `Reporting/Error/Canonicalize.hs` | `RefinedAliasMisplaced`; `InAlias`'s hint names D867 |
| `Gren/Docs.hs`, `Deps/Diff.hs`, `terminal/Package/Diff.hs` | an alias's `named` in `docs.json`, compared and printed |
| `core` | `Basics.Nat`; 16 signatures in `Array`, `Bytes`, `Bytes.Decode`, `Bytes.Encode` and `Bytes.Transient` |
| `corpus/refine/aliases` | `Nat` and a module's own `Small` across two modules: named, bare, with a written predicate, a clashing bare name, a callback's, a `let` signature's; 20 goals, 6 errors |
| `corpus/refine/semver/major` | `Count`'s predicate changed, MAJOR, and `total` promising more by it, MINOR |
| `corpus/reject/refinement-alias-misplaced` | `Array Nat`, `{ total : Nat }`, `Maybe Nat` and `(x : Nat)`, four errors |
| `corpus/reject/refinement-misplaced-alias` | was a refined alias refused by D816; now a name on a function type inside an alias (D867) |

### RF35.2 · What it measured


Of the fifteen gates, fourteen passed on the first run. beam failed on
four runtime rows, three `sys` messages during a sleep or a call and a
parent's shutdown, the timing rows f615991f's run failed under the same
load; it passes alone. fmt-fuzz was not run, the syntax being unchanged:
D867's form parsed and formatted before (§RF34).

- `refine` holds 15 cases, `refine/aliases` new at 20 goals proved and 6
  errors; `refine/core`'s report is unchanged, the 16 places rewritten to
  `Nat` asking the goals they asked written out.
- `oracle` asks 9,106 questions over 18 programs, where it asked 9,084 over
  17, and Z3 agrees on all.
- `core-golden`, `cache`, `suites` and `run` hold unchanged: an alias
  leaves the Core of what uses it as it was, but for its predicate's
  regions.
- `wire`'s `SIZES.txt` falls 70 bytes, all in `Expr`: an expanded alias's
  predicate takes the region of the `Nat` written at the position for each
  of its nodes (`renamePredicate`), where `0 <= x` written out carried its
  own, and the census counts `core`'s 16.

### RF35.3 · What this does not do

Each is registered in `open-items.md`, "What refined aliases leave".

- **An alias with value parameters** (D868), the 111 `core` places that
  read another argument among them, the index shape's 20.
- **A name inside an alias that is not its whole body**, on a function
  type's argument (`type alias Visit = (i : Int where 0 <= i) -> Int`),
  is still `MISPLACED REFINEMENT` (D867). Writing it would need the alias
  expanded into a function type's positions, its names joining the
  signature's.
- **An alias of a refined alias**, `type alias Small = (s : Nat where s <
  10)`, is refused (D869, another alias's body); `Small` writes `0 <= s &&
  s < 10` out instead.
- **An alias compared by its source.** A predicate rewritten to say the
  same (`0 <= n` as `n >= 0`), or its name changed, is a changed alias and
  MAJOR, where D856 would find the values using it unchanged. Comparing the
  two predicates by the solver, as values' are, is the fix.
- **An unused name's wording.** An alias whose predicate does not read its
  name is refused as a signature's is, "This signature names `n`", where
  it is a type alias.

*Amended 2026-11-26 (review-2026-11-21 R23):* a refined alias's predicate
is typed where the alias is declared, as a record invariant's is (TO17), and
not only where a signature expands it. `type alias NonEmpty = (b : Bytes
where Array.length b > 0)` compiled while nothing named it; it is now a
`TYPE MISMATCH` at its declaration (`reject/refinement-alias-unused-mistyped`).
The predicate is numbered after everything else in the module, so no other
node's number moves. A module that also uses a mistyped alias gets a second
error at the signature, as it got the one before. A predicate's name is typed
under `$refined$` and the name (an element's under `$element$`), and an error
shows the name written, where contracts and invariants printed `$refined`.

## RF36 · Survey: what a refined build costs, and who pays it

Surveyed 2026-10-22, the fourth of Gilbert's items before the native
application (#6, "refined-build speed", §RF24's D834 and §RF30.4's (b)).
**Today a refined build is paid by almost no program, and by those that pay,
in proportion to the whole program rather than to what is refined: the
compiler's own CLI with one `Array.getProven` call added takes 6.65–6.73 s where
it takes 2.81–2.86 s without it.** Three parts of that grow with the
program, and each has a fix that leaves every goal checked; the record D834
and D860 registered is not one of them and is not needed for this. Nothing
is built. The probe is `bench/refine-build/`.

- **D873 · A refined build's cost is surveyed before any of it is
  changed**, with the program it costs most named: §RF36.1 counts who pays,
  §RF36.2 times the parts, §RF36.3 gives a fix for each, and §RF36.5 asks
  Gilbert which to build.

### RF36.1 · Who pays

A build takes D833's two runs when a module outside `core` has a signature
or calls a function that asks something of an argument (D845, D853). A
wrapper in place of the binary logged every start, on warm caches:

| programs | built | two runs |
|---|---|---|
| `corpus/accept`, without a package of their own | 196 | 2: `refinements-checked` and `bytes-size-limit-checked` |
| the ported packages' suites, `suites.py -j 1` | 50 builds of 41 suites | 0 |
| the compiler's own CLI, `node app make Main` | 1 | 0 |

The 15 `os` cases are not counted; they need a package the probe's
workspace does not list. Of `core`'s exposed functions, 7 ask something of
an argument, and a call to any of them puts a program on the two-run path:
`Array.getProven`, `Bytes.getProven`, `Bytes.toHexStringProven`,
`Bytes.Transient.new`, `Bytes.Transient.setU8`, `Array.Transient.get` and
`Array.Transient.set`. Twelve more promise a result or a callback's
argument only (`Array.map`, `Array.pushLast` and the rest), which owes the
caller nothing (D853), so a program calling only those does not pay. The
other ways onto the path are writing a refinement, a refined alias's
included, and listing a refined dependency (§RF30.2).

### RF36.2 · Where the time goes

Warm, `--output=/dev/null` for the case, which has no `main`; each row is
the range over its runs, and the profile is one run under `node
--cpu-prof`:

| | `refinements-checked` | the CLI with `probeFirst` |
|---|---|---|
| the build without a refinement | 0.56 s (the census's median) | 2.81–2.86 s (3 runs) |
| refined, the whole build | 1.20–1.23 s (5 runs) | 6.65–6.73 s (3 runs) |
| first run, to D833's cut | 0.26–0.28 s | 1.19–1.22 s |
| second run, the build | 0.12–0.13 s | 2.52–2.59 s |
| CLI: decoding the staged Core (`Wire.read`) | 0.37 s | 1.34 s |
| CLI: the check (`checkWith`) | 0.21 s | 1.02 s |
| modules staged, of them the program's own | 79, 1 | 210, 27 |
| bytes staged, of them the owing modules' | 1,191,717, 5,778 | 6,511,060, 63,255 |

Three costs grow with the program, not with what is refined:

- **The first run is the front end done twice.** It loads every
  artifact, builds the program's Core and writes it, then stops; the second
  run does all of that again and goes on to the backend. For the CLI that
  is 1.2 s of 2.5.
- **Every module is staged and decoded.** The cut writes the program's
  whole Core, `core`'s modules and every dependency's, and the CLI decodes
  it all, though the checker walks only the modules that owe a goal and
  reads three tables from the rest: top-level signatures, `Int` and array
  literal constants (D835), and wrappers around primitives. `Main`, the
  only module that owes, is 1% of the CLI's stage.
- **An owing module is walked whole.** `checkModule` walks every definition
  of a module that owes anything. Of the 1.02 s, 0.95 s is the walk of
  `Main`'s definitions, the solver 0.50 s of it and loop inference 0.31 s,
  for one goal in `probeFirst`.

D834's measure, 1.11 s against 0.44 s on `refinements-checked`, was the
first of these on a program small enough to hide the other two.

### RF36.3 · A fix for each

None of these skips a goal; each is held to what the refine and oracle
gates already hold.

- **(A) Stage only what the checker reads.** The binary already computes
  which modules owe (`owesCheck`). It would write those in full and, of
  every other module, only the top-level definitions the owing modules
  name, with their signatures and the names those signatures' predicates
  read (a measure, `Array.length`, reads its primitive's wrapper). An
  unread signature cannot matter: the checker reads a global only at a
  reference. The gate modes that walk every module (`GENG_REFINE_CORE`,
  `GENG_REFINE_EVERY_MODULE`) and `validate`'s own stage keep writing it
  all. Decoding is in proportion to bytes, and the owing modules are 1% of
  the CLI's stage.
- **(B) Walk only the definitions that owe.** In an owing module, a
  definition owes when it has a signature, a `let` signature inside it, or
  a reference to a function that asks something. It is not a definition at
  a time, though: D831 infers an unexported top-level loop's invariant from
  every call to it in the module, and checks it at each one. So the walk
  is the owing definitions, the loops they reach, and every definition that
  calls one of those loops, closed over again. The report changes: a loop
  in a definition that owes nothing is no longer walked, so its inferred
  invariant line is gone (D832), and `corpus/refine`'s reports would lose
  those lines.
- **(C) One run, held at the cut.** The first run writes the stage and,
  instead of stopping, waits for the CLI's verdict on its standard input,
  where the CLI already writes the command before anything else and copies
  the user's input only after. Proved, it goes on to the backend; refused,
  or the CLI gone, it stops with nothing written. The second run is gone,
  and with it the front end done twice. Every build the CLI makes goes
  through this path (§RF24), the `beam` and native backends' stages among
  them, so each is to be held to the gates that build every target.
- **(D) D828's record, per dependency version (D860's (b)).** It would skip
  the check of a dependency's goals, which is the one cost (A)–(C) leave in
  proportion to code a program did not write. It is a cache, keyed by the
  version, its dependencies' resolved versions and the checker, and no
  refined dependency other than `core` exists yet.

### RF36.4 · What it would come to

Not measured, since nothing is built; from the parts above: with (A), (B)
and (C), the CLI's build would be its unrefined 2.8 s, plus decoding
`Main` and its references, plus the check of `probeFirst`; the small case's
would be near its 0.56 s. Each piece is to be built and timed on these two
programs before the next.

### RF36.5 · Questions for Gilbert

1. **Build (A), the stage cut to what the checker reads?** Leaning: yes. It
   changes no goal, and the decode is the largest of the three on the CLI.
2. **Build (B), the walk cut to the owing definitions and the loops they
   share, with inferred invariants reported only for those?** Leaning: yes.
   The lines it drops are reports of loops nothing asked about; a gate
   wanting them has `GENG_REFINE_EVERY_MODULE`.
3. **Build (C), one run held at the cut?** Leaning: yes, last of the three,
   since it changes how the CLI and the binary talk, and the gates that
   build every target hold it.
4. **Leave (D) registered?** Leaning: yes. After (A)–(C), what is left is the
   check of code someone refined, and no published package but `core` is
   refined.

### RF36.6 · Gilbert's answers

Yes to all four, 2026-10-23. Built in §RF37, (B) before (A), since the
stage has to hold what the walk reads.

- **D874 · The stage holds what the checker reads**, (A).
- **D875 · The walk takes the definitions that owe and the loops they
  share**, (B), the inferred invariants of other loops no longer reported.
- **D876 · A build runs the binary once, held at the cut**, (C).
- **D877 · D828's record stays registered**, (D).

## RF37 · A refined build's cost, cut

Built 2026-10-23, as §RF36.6 decided. **The compiler's CLI with one
`Array.getProven` call builds in 3.04–3.09 s, where it took 6.65–6.73 s and takes
2.81–2.86 s with no refinement, and `refinements-checked` in 0.51–0.52 s,
where it took 1.20–1.23 s. A small program calling `getProven` builds in
0.30–0.33 s against 0.26–0.29 s for one calling `Array.map`, and an
application listing a refined package in 0.30–0.33 s against 0.26–0.29 s
without it. No goal that could refuse a program is dropped: `core`'s report
loses 86 lines, 78 invariants inferred for loops no owing definition calls
and the 8 sums those invariants reach at their calls, which D848 makes hold
by construction.**

- **D875 · The walk takes the definitions that owe.** `checkModule` walks
  `owingDefs`: each top-level definition with a signature, a `let` inside it
  with one, or a reference to a function that asks something of its caller,
  closed over D831's loops, every unexported top-level loop one of them
  calls and every definition calling one of those. The module rule changes
  to match the binary's `owesCheck`: a module is walked when it has a
  signature or calls a function that asks something (D853), where it was
  walked for calling any function with a signature, `Array.map`'s among
  them. `GENG_REFINE_EVERY_MODULE` still walks every definition of every
  module. A loop in a definition that owes nothing has no goal, and an
  invariant's own obligations hold by construction (D848), so what is no
  longer walked could not refuse a program.
- **D874 · The stage holds what the checker reads.** `Generate.checkerReads`
  writes the modules `owing` finds in full and, of every other module, the
  top-level definitions they name, with their signatures, closed over the
  names those signatures' predicates read; a module none of whose
  definitions is named is not written. A cut module keeps its `exports`,
  `inline` and `externs` entries for the definitions kept, which the wire
  reader requires (`InlineNotABinding`, `BodyWithoutBinding`).
  `GENG_REFINE_CORE` and `GENG_REFINE_EVERY_MODULE` stage every module, as
  before. The checker reads another module only at a reference (a
  signature, a constant, a primitive's wrapper), so the oracle asks the same
  questions of every program with the stage cut as without it.
- **D876 · A build runs the binary once.** The CLI's build asks its first
  run with `GENG_REFINE_HOLD` beside `GENG_REFINE_STAGE`. At the cut the
  binary writes the stage, flushes its output, writes `stagedLine`
  (`\0geng-refine-staged\0\n`) and reads one line from its input: `go` and
  the build goes on in that run, anything else or the input closed and it
  stops with nothing written. `Main.talkHeld` watches the binary's output
  for the line, leaves it out of what it shows, runs the check, and writes
  the verdict; a refusal stops the binary and is the build's failure once
  the binary has exited. `GENG_REFINE_CHECKED` is no longer asked by a
  build. `validate`, `bump` and `diff` still run twice, as D855's
  comparison does, and do not hold.
- **D877 · D828's record stays registered** (`open-items.md`, "A refined
  build decodes every module").

### RF37.1 · What was built

| where | what |
|---|---|
| `packages/refine`, `Check.geng` | `owingDefs` and `asksOf` (D875); `callsRefined` by `asksOf`; `refs` records a `let`'s binders |
| fork, `Generate.hs` | `owing`, `checkerReads` (D874); `stagedLine`, `awaitVerdict` and `GENG_REFINE_HOLD` in `cutAt` (D876) |
| fork, `Terminal/Refine.geng` | `build` takes the held run and hands it the check; `checked`, the second run, removed |
| fork, `Main.geng` | `talkHeld`, `watchFor`, `findBytes`, `drain` |
| `corpus/refine/core` | 78 inferred invariants and 8 sums inside those loops no longer reported; 449 goals proved where 457 |

### RF37.2 · What it measured

Warm, five runs after one, under devbox's `node`, with nothing else
running. The CLI is §RF36's large program, the fork's own `src/` with one
`Array.getProven` call appended to `Main`:

| build | §RF36 | (B) | (A) and (B) | (A), (B) and (C) | no refinement |
|---|---|---|---|---|---|
| the CLI, `geng make Main` | 6.65–6.73 s | 5.76–5.82 s | 3.55–3.62 s | 3.04–3.09 s | 2.81–2.86 s |
| `accept/refinements-checked`, `--output=/dev/null` | 1.20–1.23 s | 1.18–1.20 s | 0.64–0.66 s | 0.51–0.52 s | — |

(A) cuts the CLI's stage from 210 modules and 6,511,060 bytes to 40 modules
and 311,633 bytes. Its first run takes 0.54 s where it took 1.2 s, and the
CLI then decodes the stage in 0.122 s and checks it in 0.016 s. (C) leaves one
start of the binary: 2.78–2.84 s for the CLI's binary run and 0.33–0.35 s
for the small case's, `stagedLine` shown nowhere in the output.

The commands `docs/user/refinements.md` quotes, timed together the same way
(`refine.py`'s `package/proved` for the package and the application):

| command | seconds | before |
|---|---|---|
| small program, `Array.map` and `pushLast` | 0.26–0.29 | 0.43–0.44 (§RF28.2) |
| small program, `Array.getProven 0 a` under `0 < Array.length a` | 0.30–0.33 | 0.99–1.02 (§RF28.2) |
| application, no dependency | 0.26–0.29 | 0.29–0.30 (§RF30.2) |
| application listing and importing the refined package | 0.30–0.33 | 0.86–0.88 (§RF30.2) |
| `geng make` in the package, its refinements taken out | 0.27–0.28 | 0.29–0.32 (§RF31.2) |
| `geng make` in the package | 0.30–0.31 | 0.88–0.96 (§RF31.2) |
| `geng package validate` in the package, a first release | 0.43–0.46 | — |

The "before" column was measured on other days, and an unrefined build
moved by up to 0.17 s between them, so only the same day's rows compare.
`validate` still takes two runs; here it is a first release, where §RF31.2
timed 2.0.0 over 1.0.0. With `Array.getProven 1 a` under the same test, the
small program is refused through the held run, the error showing
`2 <= Array.length arr` false at `Array.length arr = 1`.

Of the fifteen gates, fourteen passed on the first run. refine failed on
`package/proved` alone: `geng make` in the package and in the application
print "Success! Compiled 1 module." where they printed "Success!". The
binary prints the bare line when it compiled nothing, which the second run
did, its module already built by the first. The one held run compiles it
once and prints what an unrefined build prints. Re-recorded, refine passes
its 15 cases. `refine/core` is re-recorded for D875's 86 lines above;
`errors.txt` is unchanged.

The oracle asks 7,902 questions over its 18 programs, where it asked 9,106,
and Z3 agrees on all. With (A) alone the count was unchanged, so the 1,204
belong to definitions (B) no longer walks; the per-program split before was
not recorded. `core`, built with `GENG_REFINE_EVERY_MODULE`, still walks
every definition (4,366 questions). core-golden, wire, cache, fmt, native,
beam, embed, scaling, suites, proto, resolve, `run` and `optimize` did not
move, the Core a build emits being the same. `cabal test` passes its 426
examples. fmt-fuzz was not run, the syntax being unchanged.


## RF38 · A `let`'s value named by the binding

Built 2026-10-23, from a report Gilbert passed on: an LLM writing the
website's home-page example met `CANNOT SHOW A REFINEMENT` naming an array
`map's result at 10:13`, four times over, where the program called it
`temps`. With `temps` an argument the same error said `Array.length temps`.

The checker names a value when it makes one: an argument by its binder, a
call's result by the callee and the call's place, a `case`'s by its place
(`freshFor`, `freshKey`). A `let` only bound the value made by its
right-hand side to the name, and the display stayed the place.

- **D886 · A value a `let` binds is shown by the binding's name** when it is
  an atom the right-hand side made: a container, or an `Int` that is exactly
  one atom. One the right-hand side did not make keeps the name it has
  (`b = a` shows `a`), and a name the compiler made, one with a `$`, is not
  used. Gren has no shadowing, so a name stands for one binding. A sum a
  `let` names (`mid = lo + (hi - lo) // 2`) is shown by the name and without
  the parentheses its text would take inside another sum.

`corpus/refine/let-names` holds the report's program, which now prints the
report's expected error word for word, the same with `temps` an argument,
`b = a`, an `Int` a `let` binds to a measure (`n = Array.length xs`, shown
as the measure, as before), and an array no `let` binds, which keeps
`map's result at 50:19`. Seven goals and five errors.

Every goal is asked as before and every verdict is the same; only names move. `refine/loops`'s
`search` shows `mid + 1` and `mid - 1` where it showed
`(lo + (hi - lo) // 2) + 1`, and `refine/core`'s eight lines show `mid`,
`start`, `count`, `piece` and `needed`, each checked against its binding in
`core`'s source, where they showed `the case at 1573:17`,
`spliceStart's result at 695:13`, `the clamp at 698:13`,
`primArrGet's result at 775:9` and `the call at 592:11`. No `errors.txt`
other than the new case's moves.

The report's third suggestion, leaving out a fact that names nothing the
goal reads (`Array.length readings == Array.length temps`, from `map`'s
result refinement, which is how `temps`' length is known), is not built; it
is registered (`open-items.md`).

The fifteen gates beside each other: thirteen pass. `refine` passes 16 of 16
with `core` and `loops` re-recorded, and the oracle 19 programs, 7,909
questions where 7,902, the 7 being the new case's, Z3 agreeing on all. The
two that failed pass alone and cannot reach the checker: `run`'s
`reject/extern-erlang-not-found`, whose `geng-hs` output lost its last lines
under load, as in the float-in's first run, and `beam`'s "a source sent to a
process on this node, which drops it, is freed", the timing row
`m3-sweep.md` records failing under load. fmt-fuzz was not run, the syntax
being unchanged.


## RF39 · A held `Success!` that was not yet held

`reject/extern-erlang-not-found` failed `run` twice, in the float-in's first
gate run and in §RF38's. Both times `geng-hs`'s standard output came back
empty: the BEAM backend's refusal was there, the front end's `Success!` that
`expected.txt` has after it was not. Run alone it passed, and fifteen runs on
a machine with every CPU kept busy passed too. D844 records the same symptom
once on `reject/extern-target-gating-beam` and guessed that the line was
waiting in the buffer for the exit, which was not shown. It was not the
buffer.

**The cause is in `Reporting.trackBuild`, and stock Gren has it.** The build's
progress is written by a thread `trackBuild` forks. That thread takes the
style's `MVar` when it starts, writes `Compiling (n)` as modules finish, and at
the end writes the final line, or with D844's hold puts it in the slot, and
puts the `MVar` back. Whoever comes after the build waits for it with
`readMVar`: `releaseHeld`, `attemptWithStyle`, `reportGenerate`. A `readMVar`
waits only while the thread holds the `MVar`. A thread that has not started
yet has not taken it, so the wait passes at once. A build whose modules are
all cached is over in milliseconds, and `-threaded` with `-N` lets the thread
sit on a capability whose OS thread is not running. `releaseHeld` then finds
nothing in the slot and prints nothing, and the thread puts `Success!` there
afterwards, where nothing reads it.

**Shown, not guessed.** A `threadDelay` of 0.3 s at the start of the thread
makes the case fail on every run, with the gate's diff: the refusal, then no
`Success!`. With the fix and the delay both in, it passes on every run.

- **D887 · `trackBuild` returns once its thread has finished.** The thread
  fills a second `MVar` after its last write, and `trackBuild` takes it
  after sending the result. Every `readMVar` after it then finds the line
  written or held. A build waits at most for the thread to write one line.
  Nothing else changes: the thread still writes its progress while the
  modules compile.

Stock Gren has the same `trackBuild`, without the slot, and loses the line
the same way. Its `main` at `8da05185` with the same delay prints nothing at
all for a `gren make` that succeeds, exit status 0, and nothing on stdout for
one that fails, its `Detected problems in 1 module.` gone while the report on
stderr stays. With the fix as well, both print what the released 0.6.6
prints. `compiler#304` reported a `gren make` that
ended on `Compiling (2)`, and `compiler#326` closed it by adding the
`readMVar` to `attemptWithStyle`'s success path, which is the wait that
does not wait. `docs/upstream/compiler-build-reporter-wait-can-pass-early.md`
reports it, filed as `compiler#392`, with a reproduction of its own.

The fifteen gates beside each other pass on the first run, `run` with 3,660
case-runs and its 55 recorded diverges, and the oracle's 7,909 questions; no
output moved. fmt-fuzz was not run, the syntax being unchanged.

## RF40 · A proven variant is `…Proven` (Dnene4)

The first refined functions were reads at an index, `Array.getAt` and
`Bytes.getAt`, and `At` became the suffix of a function whose precondition
the caller proves. `Bytes.toHexStringAt` then took it for a length limit,
which reads as "at a position", and a refined `Array.range` would have been
`rangeAt`. Gilbert asked for a better name on 2026-11-06.

### Dnene4 · `…Proven` names a function whose precondition the caller proves

Beside `…Checked`, which answers a `Maybe`, a function whose refinement
the caller must prove at compile time, with no check at run time, is named
`…Proven`: checked at run time against proven at compile time.
`Array.getAt`, `Bytes.getAt`, `Bytes.Owned.getAt` and `Bytes.toHexStringAt`
are `getProven` and `toHexStringProven`, in `core`, `gren-diff`, the corpus,
the goldens and these documents; Geng has no users, so there is no old name
kept beside the new. The internal helpers whose `…At` is a position
(`byteAt`, `float64At`, `codeAt`, `intAt`) keep theirs. The survey data
under `bench/refine/` and the proposals in `m3-bytes-access.md` and
`m3-sweep.md` keep the names they were written with. The roads not taken:
`…Sure`, which does not say who is sure of what, and a module of proven
variants (`Array.Proven.get`), which would move them out of their modules'
documentation.

The corpus's reports moved only by the name and the columns after it, and
`core`'s report by the order its lines sort in: each regenerated report,
with the old names renamed and columns and underlines taken out, equals the
old one.

**Gates.** The seventeen this machine runs (`browser` needs Playwright,
not installed on `nene`). The first run failed three, each the rename's:
`reject/refinement-not-proved`'s recorded error underlines a call four
characters longer now; a filtered `core-golden.py --update` had rewritten
the two variants' `deps.sha256` with only the filtered cases in them, so the
goldens were regenerated whole, which changed the hashes of `core.Array`,
`core.Bytes` and `core.Bytes.Owned` and nothing else; and `fmt`, which reads
the goldens, followed. With those, `core-golden` checks 227 items, `fmt`
changes no Core, and the case passes on every target.

## RF41 · `Array.range` past the limit ends the program (Dnene5)

The survey of stronger refinements (`m4-refine-next.md` RX6) ran
`Array.range 0 2147483647` and got `[]` on JavaScript, the BEAM and natively:
the count `to - from + 1` wrapped to −2³¹, and `initialize` answers empty for
a count below one. Any range of 2³¹ elements or more answered empty, and a
caller had no way to tell a wrong `[]` from a right one. Stock Gren's `Int`
does not wrap there, so stock tries to build the elements and runs out of
memory.

### Dnene5 · A range past 2^31 − 1 elements ends the program; `rangeChecked` answers `Nothing`

Gilbert's choice, after D864's pattern for `Bytes`: `range` keeps its type
and ends the program with `Error: Array: the result is longer than 2^31 - 1
elements`, the same on every backend, and `Array.rangeChecked` answers
`Nothing` instead. The span `to - from` is computed once: with `from < to`
its exact value is from 1 to 2³² − 1, it wraps below 0 exactly when it is
2³¹ or more, and at 2³¹ − 1 the count, one more, is past the limit too.

`Array` had no way to end the program naming a limit, and Gilbert chose a
primitive over `Debug.todo`'s crash, whose report is a TODO rather than a
limit. **`tr_new_or_crash`**, code 215, is `tr_new` where a count below 0
stands for one past the limit and ends the program, as `bt_new` does for
bytes: it throws on JavaScript, raises `geng_limit` on the BEAM, which the
runtime reports in node's words, and calls `geng_crash` natively, per shape
as `tr_new` is. It is appended after D1100's `source_deliver`, and the
transient group's range in `allPrims` now ends at `tr_drop`, so that no
earlier code moved; `PrimSpec` holds both. `core-wire` names it, and the
BEAM's rules hold its two behaviours.

Like prim 214, it was a two-build bootstrap: the front end the previous
compiler built cannot read a `core` whose `Array` uses it, so the front end
was built first with `Array.geng` as it was, and again with it.

`corpus/accept/array-range-limit-checked` holds `rangeChecked` at the edges
of `Int`, and `array-range-limit-crash` the crash, on every target but stock,
which lacks them (feature `array-checked`). Both pass on all twelve targets
that run them. `prim-coverage` reaches the new primitive's path.

**Gates.** The eighteen non-syntax gates pass. Two first failed, and both
are the change's own effect: `refine`'s `core` report moved by line number
only, 651 goals with the same text and verdicts, since `Array.geng` grew;
and `wire`'s malformed `no-such-prim` file named code 215, one past the
table, which is now a primitive, so it names 216. `Geng.Core.Wire`'s
`primCount` follows `Prim.count` and needed nothing. `harness/wire/`'s
coverage and size reports move with `Array`'s new binding. `run`: 4628
case-runs, 3821 pass, 60 diverge, as before plus the two cases.

## RF42 · `Bytes.Builder` and `Vt.Charset.Decoder` are opaque (Dnene7)

The other two defects of `m4-refine-next.md` RX6. Both were record aliases a
caller could forge: `Bytes.toBytes { b | count = -2 }` answered bytes never
written, and puritty's `decode { lead = 0x41 }` read the EUC-KR index from
its end.

- **`Bytes.Builder`** is `type Builder = Builder State`, with `State` the
  record it was, kept to the module; `roomFor` works on the `State`. Nothing
  outside `core` read its fields, so no caller changed.
- **puritty's `Decoder`** is `type Decoder = Decoder Int`. puritty's app
  only passes back what `decode` answered. Its charset harness asked whether a
  lead was kept by reading the field, so `Vt.Charset` gains
  `pending : Decoder -> Bool`; the EUC-KR probe carries a `Decoder` beside
  its own decoders' lead, where it had built one from that lead.

### Dnene7 · A type's only constructor has no tag natively

Wrapped, the builder cost 7% natively: the EUC-KR probe's `charset` mode on
24 MB of Korean text went from 393 to 421 million cycles
(`perf stat -r 15`, interleaved, twice), and its instructions from 1,849.8
to 1,867.1 million. The C was the same but for the struct. A record is its
fields; a constructor's struct began with a tag, written on every push, which
nothing in the probe's C read: a one-constructor match there was already
opened without a test. The generated C with the tag deleted by
hand ran 393 million cycles and 1,849.8 million instructions, the record's
numbers.

So `Geng.C.Low.Ctor` carries `tagged`, false for the only constructor of a
type the runtime does not provide. `Geng.C.Print` declares such a struct
without the tag, its members in a record's order (D523), and writes no tag
when it builds one; `Low.cases` takes the only arm of a switch on such a type
instead of reading a tag. A type of one constructor without fields was
already an enumeration, and the runtime reads no constructor's tag, so
nothing else read it. The host interface passes data as handles and asks
which constructor through a Core function, which this lowers too.

Rebuilt with it, the probe ran 400.2 and 400.5 million cycles and 1,855.5
million instructions, beside 399.9 for the record built by the same compiler.
Its `charset`, `bytewise` and `runs` modes check what they decode against the
UTF-8 and agree, and puritty's charset gate passes its 17 lines. JavaScript and the BEAM do not
change: JavaScript keeps a one-constructor type's tag, and `--optimize` unboxes
a one-field one as it did.

`corpus/accept/one-constructor-untagged` holds the shapes the layout meets:
one field of each width as the struct's first member, a flat record payload
read, updated and compared, a polymorphic box at four shapes, a literal
inside the pattern with a fallback, a function field, and a recursive tree of
111,111 nodes built across collections.
It passes on the twelve targets that run it. It guards the layout, not the
saving: a tagless struct read at the wrong offset, or a pointer the collector
missed, would show in its lines.

**Gates.** The eighteen non-syntax gates pass. Four first failed, each the
change's own effect: `core-golden` and `beam`'s link check, since
`Bytes.Builder`'s Core and the link of `accept/bytes-builder` gain the
`Builder` type (data 2 to 3), re-recorded; `refine`'s `core` report, the
same 651 goals with the same verdicts at new lines; and `fmt`, `Print.geng`
until it was formatted. `harness/wire/`'s coverage and size reports move with
the new case. `run`: 4641 case-runs, 3833 pass, 60 diverge, as before plus
the case.
