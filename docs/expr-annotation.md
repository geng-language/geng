# `(e : T)`: an expression annotation, and the literal suffix it could replace

Status: **decided (§EA8: D358, D359, D360), being built.** §EA1–§EA7 are the
survey, written against `main` at d96cda3, the fork at 282ab620 and
`compiler-common` at d125933, and left as written when work lands below them,
as `m1b-int.md` §I1–§I9 were. Nothing in them is decided; §EA6 lists the
questions with the leanings the survey had, and §EA8 records what Gilbert
decided.

Governing decisions: `syntax.md` **S5** (suffixed literals, range-checked,
"`inspect (parse s) == s` for every numeric literal"), **D154** (a suffix is a
type ascription written on the literal, `m1b-int.md` §I18.1), **D63** (a literal
out of its type's range is a compile error), **D348** (the four narrow
suffixes), **R5** (`inspect` suffixes the non-default types), **D156** (a
non-finite `Float32` prints no suffix), **D86** (two parsers, one language),
`classes.md` **§0** (a numeric variable nothing constrains defaults to `Int` or
`Float`), and **D170** (an unsuffixed literal at a type variable is `fromInt` or
`fromFloat`).

**Where this came from.** On 2026-09-19 Gilbert compared S5 with Go, where a
numeric literal carries no width, context decides it, and a conversion is
written only where the compiler cannot tell. The answer to "how would Geng
write that conversion" was `(e : T)`, an annotation on any parenthesized
expression, as Haskell writes one. He liked it for two reasons: it reads
cleanly, and it annotates any expression, not only a literal. He asked for this
survey before deciding whether to add it and whether it replaces the suffix.

---

## EA1 · What is true today, measured

### EA1.1 · Geng already types literals the way Go does

The premise was that the suffix is how a literal gets its width. **It is not,
except in one position.** Four rules already give an unsuffixed literal its
width from context:

- `Type.Constrain.Expression` gives a bare `Can.Int` a fresh `Num` variable and
  a bare `Can.Float` a fresh `Fractional` one (fork
  `compiler/src/Type/Constrain/Expression.hs:142-153`). So `n + 42` at
  `n : Int64` is an `Int64` literal, and `42` under a `: UInt8` signature is a
  `UInt8`.
- D170: where the solved type is still a variable, the literal is
  `fromInt 42` resolved like any method use (`m1b-classes.md` §G49.2).
- D63's range check reads the **solved** type after defaulting
  (`Type/Solve.hs:38-56`, `Compile.hs:352-400`). So `300` where a `UInt8` is
  expected is `NUMBER OUT OF RANGE`, which is what Go does to a constant
  conversion that overflows.
- A literal pattern takes its width from the scrutinee (§I18.2).

The literal falls back to `Int` or `Float` only where nothing constrains it,
which is `classes.md` §0's default. Go does the same with `x := 42`. **So the
suffix does the job Go gives to a conversion**, `int64(42)`, and D154 already
says it is an annotation. The open question is how that annotation is spelled.

### EA1.2 · Where suffixes are written

`census.py` (below) reads every `.geng` and `.gren` file in the corpus,
`packages/` and each vendored Geng package, skips comments and string literals,
and counts the literals that carry one of the eight suffixes:

| tree | literals | files |
|---|---:|---:|
| `corpus/accept` | 198 | 8 |
| `corpus/reject` | 6 | 3 |
| `vendor/gren-lang/core` — `tests/` only | 11 | 2 |
| every other package: `core/src`, `node`, `test`, `test-runner-node`, `compiler-common`, `compiler-node`, `packages/*`, `vendor/gilramir/*`, `vendor/blaix/*` | 0 | 0 |
| **total** | **215** | 13 |

By suffix: `f32` 45, `i64` 35, `u64` 29, `i8` 25, `u8` 23, `u32` 23, `i16` 18,
`u16` 17.

**No library code writes a suffix.** Every one of the 215 is in a program that
exists to test numbers. That includes `core`'s own `Int64`, `UInt32`,
`Float32` and narrow-width modules, `Time`'s `Int64` milliseconds, `Random`'s
`UInt32` state, and `protobuf`'s 64-bit fields: all of them get their widths
from signatures.

Suffixes also appear outside `.geng` source in three places. Two are not
source syntax. The **Core pretty-printer** has its own suffixes (`1i32`,
`1.5f64`; `Core/Pretty.hs:386-395`), written for humans and not read back.
`i32` and `f64` are spellings source code does not have, so Core text does not
depend on S5. **`inspect` output** is §EA5. The third place is **strings in
the parsers' own tests**: `compiler-common`'s `Test.Compiler.Parse.Number` has
16 tests in its `Suffixes` group.

### EA1.3 · Which suffixes a bare literal would type the same way

`strip.py` removes one suffix at a time from a corpus accept case, replacing
it with spaces so every column stays where it was. It compiles the result with
the fork under `GENG_DUMP_CORE` and compares the case's Core byte for byte with
the unmodified program's. That is 198 compiles, 42 s on 8 workers.
`core`'s 11 were checked the same way against a scratch copy of its test
suite, comparing the built program.

| outcome | corpus | `core` tests | what it means |
|---|---:|---:|---|
| identical Core | 126 | 9 | the suffix repeats what context already said |
| **Core differs, no error** | **67** | 0 | the literal silently became an `Int` or `Float` |
| `NUMBER OUT OF RANGE` | 5 | 2 | the literal defaulted to `Int` and does not fit in one |

The 74 that mattered all have **one shape: the literal is the only thing that
fixes a type variable.** In all 72 of the corpus's it is the argument of a
function generic in that position: `inspect 42i64`, `double 41u32`,
`Math.abs 0u32`, `arithmetic -7i8 2`. `core`'s 2 are
`0xFFFFFFFFu32 |> Expect.equal 4294967295`, where both sides are literals.
Where anything else constrained the literal, the suffix changed nothing,
including all 3 suffixed literal patterns (`0xFFu8 ->`, `7i64 ->`, `0u64 ->`).

**Two findings for the plan:**

- **Deleting a suffix by hand is unsafe.** 67 of the 74 that mattered still
  compile after deletion, and compile to a different program. Any migration
  has to be a mechanical rewrite, `42i64` to `(42 : Int64)`, never a deletion.
  After the rewrite the Core must be identical except for source spans, which
  move because the text is longer.
- **A `Float32` literal narrows at compile time from context, not only from
  its suffix.** `Float32.toFloat 0.1f32` and `String.fromFloat32 0.1f32` give
  identical Core with the bare `0.1`, so the single-precision rounding
  `Core/Lower/Literal.hs` does reads the solved type. An annotation gets it
  for free.

*Corrected 2026-09-19, while writing §EA8's rewrite.* The first count was
216 and 199, with `f32` at 46 and 68 literals in the silent row. The census
read `0xFFf32` in `accept/suffixed-literals` as `0xFF` with an `f32` suffix, and
it is not one: `f`, `3` and `2` are hex digits, so the literal is the number
`0xFFF32` (D154), and removing its "suffix" had changed the number. With the
census's pattern taking only integer suffixes after a hex literal, both scripts
were run again and give the numbers above.

### EA1.4 · The language has no expression annotation

`m1b-test.md` §TS7.2 records that 17 `AMBIGUOUS TYPE` sites in `core`'s ported
tests were each fixed with a signature on a `let` or top-level value: "None
needed an expression annotation, which the language does not have." In the Haskell
parser `(x : T)` is a committed syntax error today: `Symbol.operator` answers
the single `:` with `cerr … BadHasType` (`Parse/Symbol.hs:43`), a failure the
enclosing `oneOfWithFallback` cannot back out of.

---

## EA2 · What the grammar needs

**Both parsers already call a type parser from expression code, for `let`
signatures.** The Haskell one uses `Type.annotation` (`Parse/Expression.hs:522`,
importing `Parse.Type` at `:20`). `compiler-common` imports
`Compiler.Parse.Type` into `Compiler.Parse.Expression` (`:25`), and its `Error`
already has a `TypeError` case (`:39`). No import cycle is added and neither
parser learns anything about types it does not already parse. D154's worry
about a grammar with type knowledge in it was about deciding *whether
`1.5i64` means anything*, and the annotation leaves that to the type checker
as the suffix does.

**Parentheses give the annotation a closing bracket, and nothing else competes
for it.** Gren has no tuples and no operator sections except a bare `(+)`.
`:` appears in expression grammar only after a `let` definition's name
(Haskell `Parse/Expression.hs:520`, `compiler-common` `Expression.geng:358`).
Records use `=`, and `::` is not an operator anywhere.

What each parser needs:

- **Haskell** (`parenthesizedExpr`, `Parse/Expression.hs:65-101`): an optional
  `: type` before **both** of the places a parenthesized expression closes.
  The general one is at `:99`. The other is `:91`, because `(-1 …)` goes
  through the `-` operator branch and never reaches the general branch, so
  `(-1 : Int64)` needs the hook there too.
  Inside parentheses, `:` has to end the expression instead of committing to
  `BadHasType`. That means the `":"` case of `Symbol.operator` becomes a
  backtracking `eerr` there, or `chompExprEnd` checks for it before the
  operator branch.
  Outside parentheses `x : T` stays an error, and its message is the place to
  say "an annotation on an expression is written `(x : T)`". Today's hints
  say "Maybe you want `(::)` instead?" (`Reporting/Error/Syntax.hs:1159`) and
  suggest `Array.pushFront` (`:4849`), both left over from Elm's cons, and
  both need rewriting either way.
- **`compiler-common`** (`term`, `Expression.geng:630-662`): the same optional
  `: type` between `:659` and `:660`. Whether its operator parser refuses `:`
  the way the Haskell one does has not been checked.
- **Greedy operator lexing.** `chompOps` (`Parse/Symbol.hs:49-53`) reads a run
  of operator characters as one operator. So `(x :-1)` lexes `:-`, and
  `(a:>b)` lexes `:>`: you need a space after the colon. The formatter always
  prints spaces, so this only matters for hand-written source.

**Which type parser: `Type.expression`, not `Type.annotation`.** The second one
also reads an `Eq a =>` context, and a context on an expression annotation has
nothing to bind to (Q3).

**Precedence falls out of where the colon is read.** Lambda, `when`, `if` and
`let` bodies are parsed greedily, so `(\x -> x + 1 : Int64 -> Int64)`
annotates the whole lambda, as in Haskell. `(e : T).field` works because
`accessible` runs after the closing parenthesis (`Parse/Expression.hs:36`).

**D86's gate already covers this.** `harness/fmt.py` check 1 fails any source
that one parser accepts and the other refuses, over the corpus, `core` and
every package. So the corpus cases for this feature hold both parsers to the
same grammar with no new gate.

---

## EA3 · What the type checker needs

**Canonicalization throws `Src.Parens` away** (`Canonicalize/Expression.hs:132-133`),
so the annotation needs somewhere of its own to live. There are two choices:

1. **A `Can.Annotated expr type` node** (leaning). It would be constrained as
   "`expr` at the annotated type, and that type equal to the expected one",
   which is what `Can.Int value (Just suffix)` does today
   (`Constrain/Expression.hs:142-146`). Lowering would drop the node, so Core
   never sees it. Seven modules walk every `Can.Expr_` and would each need a
   case: `Canonicalize/NodeId`, `Type/Constrain/Expression`, `Type/Resolve`,
   `Nitpick/PatternMatches`, `Nitpick/Capability`, `Core/Lower/Expression`,
   and the `LetDestruct` use in `Canonicalize/Expression`.
2. **Desugar to a `let` with a `TypedDef`.** This needs no new node, but it
   puts a binding into Core. That moves `core-golden` for every rewritten
   literal, and specialization and the passes would see a binding that nobody
   wrote.

**The negative-literal folds are a trap for choice 1.** `foldNegation`
(`Constrain/Expression.hs:88-94`), `Core/Lower/Expression.hs:483` and
`Type/Resolve.hs:867` each match `Negate` applied directly to `Can.Int`. So
`-(128 : Int8)` would stop being one literal, and would fail the range check
as `128` at `Int8`. `(-128 : Int8)` is still folded. Either the three folds
look through the annotation, or `-(128 : Int8)` becomes a corpus reject case
that says why. Leaning: look through it, since S5's negative-literals row
already says "a parenthesis is not a reason for a number to be a different
number".

**A type variable in the annotation has an existing rule to follow.** A local
signature's variables are **shared with the enclosing definition's** through
the constrainer's rigid-type-variable map (`rtv`). A name already there reuses
the same rigid variable, and a name that is not gets a fresh rigid quantified
by that `let` (`Constrain/Expression.hs:536-551`, and the comment at `:25-30`).
`(x : a)` inside `f : a -> …` should mean that same `a`. A variable nothing
encloses gets the `let` rule's fresh rigid, and then
`(x : a)` is a type mismatch unless `x` really is polymorphic, which is what
the same text in a `let` means today. One trap: `Instantiate.fromSrcType`
does `freeVars ! name` (`Type/Instantiate.hs:30-31, 49-50`), so every variable
in the annotation must be in the map it is given, or the compiler crashes
rather than reporting an error. `Canonicalize.Type.toAnnotation` collects them,
and the new node has to use it the same way.

**The range check needs nothing.** It reads the solved type, so
`(5000000000 : UInt32)` is the same `NUMBER OUT OF RANGE` that
`5000000000u32` is. The 5 corpus and 2 `core` literals in §EA1.3 that went out
of range are the same check reaching the same literal through defaulting.

---

## EA4 · Everything that knows about the suffix

This list only matters if the suffix goes (Q6). Adding the annotation touches
the first two groups only for the new node.

| where | what | on removal |
|---|---|---|
| Haskell parser | `Parse/Number.hs:47-111` (`endOfNumber`, `chompSuffix3`, `chompSuffix2`, `isHexSuffix`), `Gren/Number.hs` (`Suffix`, `typeName`) | deleted. A letter after a number is already refused by the dirty-end guard (§NI2.5), so `42i64` becomes a syntax error with no new rule |
| Haskell AST | `Src.Int`/`Float`/`PInt` and `Can.Int`/`Float`/`PInt` each carry `Maybe Suffix` (`AST/Source.hs:73-74,166`, `AST/Canonical.hs:183-184,246`) | field deleted |
| Haskell checker | `Type.suffixed` (`Type/Type.hs:231`), the suffixed arms in `Constrain/Expression.hs:142-153` and `Constrain/Pattern.hs:91-105` | deleted. Lowering, `Resolve`, `Nitpick` and `NodeId` read the solved type already |
| `compiler-common` | `Number.Outcome`'s `suffix` fields, `Suffix`, `suffixParser`, `suffixToString` (`Parse/Number.geng:46-230`); `PInt`'s `suffix` (`Ast/Source.geng:195-198`) | deleted; 16 `Suffixes` tests replaced by refusals |
| `gren-format-lib` | `LiteralFormat.suffixText` and its users in `InsertExpressions`, `InsertPatterns`, `Compare`; `Json.encSuffix` | deleted |
| `gren-coverage-node` | `Coverage/Index.geng` `written` appends `suffixToString` (`:539-543`) | deleted |
| error hints | `Reporting/Error/Literal.hs:64-74`: "a literal can say so with a suffix: 42i64, 42u32, 42u64" and "255u8 is the byte 0xFF, and -1i8 is …" | rewritten to `(42 : Int64)` whichever way Q6 goes |
| corpus | 215 literals (§EA1.2); `accept/suffixed-literals` (28 rows) and `reject/number-suffix-then-digit` are about the suffix itself | rewritten mechanically; the two suffix cases retired or turned into annotation cases |
| documents | S5's row, D154, D348's suffix clause, R5's scalar table, D156 | amended |

These need a case for the new node either way. `compiler-common`: `term`, and
`Ast/Source.geng`'s `Expression_` (`:56-108`). `gren-format-lib`:
`InsertExpressions.insertExpression` and `Json.encExpression_` (both
exhaustive), plus five matches that end in a wildcard in `InsertExpressions`
and `Compare`. **`Compare.compareExpr_` would silently call two equal
annotations different**, because it ends in a mismatch wildcard, and
`fmt.py`'s "formatting does not change the program" check relies on it.
`gren-coverage-node`: `walkExpr` and `renderExpr` (both exhaustive).
`vendor/gilramir/gren-format` is built against published
`compiler-common` 3.0.0 and is not part of any gate, so it is not affected.

The Haskell side has no formatter. The REPL, `Gren/Docs.hs` and `Build.hs`
never match on an expression. The only full `case` over `Src.Expr_` outside
the parser is `Canonicalize/Expression.hs:49-142`.

---

## EA5 · `inspect`, and what the suffix is for there

R5 prints `Int` and `Float` bare and the other eight types suffixed. It gives
its own reason: "the tool built for debugging would give no help with the width
bugs D2 introduces". It was not rendering to be read back. The read-back is
S5's addition: the suffix syntax was chosen to *be* `inspect`'s rendering, so
that `inspect (parse s) == s`.

**How much of the harness's output this is**, over `corpus/accept/*/expected.txt`:

- 433 suffixed numbers on 224 lines.
- 118 lines whose whole value is one number (`Int64 max = 9223372036854775807i64`).
- 106 lines with the numbers inside a structure.
- Error values in `wire.py`'s table print through `inspect` too
  (`PastTheTable { index = 1u32, table = Strings }`).

The same 224 lines are 9,636 characters with suffixes, 8,440 bare and 12,967
written as `(n : T)`, which is 1.35 times the suffixed length.

The densest line in the corpus, three ways:

```
suffix     [128u8, 0u8, 0u8, 0u8, 0u8, 96u8, 0u8, 0u8, 96u8, 0u8, 192u8]
annotated  [(128 : UInt8), (0 : UInt8), (0 : UInt8), (0 : UInt8), (0 : UInt8), (96 : UInt8), …]
bare       [128, 0, 0, 0, 0, 96, 0, 0, 96, 0, 192]
```

And a structure:

```
suffix     Field { number = 100, value = Varint 5u64 }
annotated  Field { number = 100, value = Varint (5 : UInt64) }
bare       Field { number = 100, value = Varint 5 }
```

**The REPL already writes `value : Type`**, for a whole entry and not for each
number (`harness/repl/values`). It gets there with its own walker, not through
`inspect` (§G45).

The options are in Q7.

---

## EA6 · Questions

**Q1. Add `(e : T)`?** *Leaning: yes.* Nothing else in the language can say
`(Array.empty : Array Int64)` or pin a generic call's type without a `let`.
§EA2 and §EA3 found no conflict in either parser and an existing rule for
every typing question. The cost is one AST node in each parser, one `Can`
node through seven modules, and the formatter's cases.

**Q2. What does a type variable in it mean?** *Leaning: exactly what it means in
a `let` signature,* shared with the enclosing signature's rigid variable,
otherwise fresh and quantified (§EA3). A second rule for the same text would be
worse than either rule.

**Q3. A class context, `(e : Num a => a)`?** *Leaning: no.* Parse with
`Type.expression`. The context would have no definition to attach a witness to,
and `m1b-classes.md` §G33.2 is why a value with a constraint is a problem at
all.

**Q4. A `Can` node or a desugaring?** *Leaning: the node,* dropped at lowering,
with the three negative-literal folds looking through it (§EA3). Core then does
not move, and the rewrite in Q6 can be checked by `core-golden` differing only
in spans.

**Q5. Annotations in patterns?** *Leaning: no.* All three suffixed patterns in
the corpus are typed by their scrutinee (§EA1.3), and `when (x : Int64) is`
covers a scrutinee that is not.

**Q6. Retire the suffix?** *Leaning: yes, depending on Q7.* The measurement
takes away every reason except `inspect`. No library writes one. 135 of the
209 measured repeat what context said. The other 74 are one shape that `(e : T)`
covers, and it covers more besides. Keeping both leaves two spellings of one
annotation, one of which only works on a literal. What retiring costs is §EA4's
table, and a mechanical rewrite of 215 literals held to Core that is identical
except for spans. Once the suffix code is deleted, `42i64` is a syntax error
through the existing dirty-end guard. It could be given a message that names
`(42 : Int64)`, since that is the only error a Geng user of today will meet.

**Q7. How does `inspect` render a non-default number?** *Gilbert's decision.*
What each option costs:

- **(a) Keep `42i64` in `inspect` output only.** R5's reason survives whole
  and `expected.txt` does not move. S5's round trip becomes true only of `Int`
  and `Float`, and debug output uses a spelling the source language does not
  have, as Core text already does.
- **(b) `(42 : Int64)`.** Reads back as source, so S5's round trip survives.
  The affected lines are 1.35 times as long, and a structure full of numbers
  is the worst case (§EA5). All 224 affected lines of `expected.txt` move,
  along with `wire.py`'s table and D156's non-finite row.
- **(c) Bare `42`.** R5 already rejected this: the width bugs it was written
  for are invisible, and in the 106 lines where the numbers are inside a
  structure, nothing else on the line says the width.
- **(d) Annotate the whole value, the REPL's way:
  `[128, 0, 96] : Array UInt8`.** One suffix per line instead of one per
  number, and it reads back if wrapped in parentheses. It needs `Inspect` to
  render type names, including aliases and type variables. `inspect x` inside
  a larger string would also carry a trailing type. This is new work, not a
  change of spelling.
- **(e) (b) and (d) together** *(added 2026-09-19, after the survey)*. An
  `Array` whose element type has a width is annotated once, at the outermost
  array whose type has a width. Its numbers, and any arrays inside it, are
  printed bare. Every other non-default number is annotated where it sits, as
  in (b):
  ```
  ([-128, 127, -128, 127, 127] : Array Int8)
  ([[], [1, 2], [3]] : Array (Array UInt8))
  Field { number = 100, value = Varint (5 : UInt64) }
  [Just (1 : UInt8), Nothing]
  ```
  (d) annotates records and custom types with their type's name, and that name
  does not say a field's width, so (e) uses (d) only where every element shares
  one type. The output reads back as source, because an array literal's
  elements take their type from the annotation. On the same 224 lines it is
  11,334 characters, 1.18 times the suffixed length. 53 arrays of one sized type
  are annotated once each.

  **The width comes from the type, not from a value.** Asking the first
  element would fail on `[[], [1u8]]`, where the first inner array has no
  element to ask. So `Inspect` gains a method that takes a phantom
  `Witness a` and no value, which the eight sized types answer and `Array`
  answers by asking its element type. A second method renders a value bare,
  and it passes down the tree unchanged, so any depth works. There are no
  default methods (`m1b-classes.md` §G15), so every instance and the derive
  generator supply both methods. For everything except the numeric types and
  `Array`, that is `Nothing` and `inspect`.

## EA7 · Steps, if Q1 is yes

1. **The annotation in both parsers and the formatter.** Hooks in
   `parenthesizedExpr` at both places a parenthesized expression closes, and
   in `compiler-common`'s `term`. `BadHasType` outside parentheses gets a
   message naming `(x : T)`. New cases in `gren-format-lib`,
   `gren-coverage-node` and `Compare`. Parser tests in `compiler-common`.
   `fmt.py` holds the two parsers together.
2. **`Can.Annotated`** through the seven modules, with the folds looking
   through it. Corpus: `accept/expression-annotation` (a literal at each
   width, a generic call pinned, an empty collection, an annotated lambda,
   `(e : T).field`, a variable shared with the signature, `(-128 : Int8)` and
   `-(128 : Int8)`), plus rejects for a mismatch, an out-of-range literal, an
   unbound variable (not a crash), a context, and `x : T` outside
   parentheses.
3. **The hints** in `Reporting/Error/Literal.hs` and `Syntax.hs` name the
   annotation.
4. **If Q6 is yes:** rewrite the 215 literals with a script, never by hand
   (§EA1.3). Check that `core-golden` differs only in spans and that `run.py`
   is unmoved. Then delete the suffix from both parsers, both ASTs, the
   checker, the formatter and coverage.
5. **Q7's rendering**, with `expected.txt` regenerated only if Q7 moves it.
   The documents in §EA4's last row are amended at the step that makes each
   one untrue.

### The scripts

`census.py` and `strip.py` were run from the session's scratch directory and
are described above rather than kept. `strip.py` imports `harness/run.py` for
the `geng-hs` target and a `GENG_HOME` of its own, as `core-golden.py` does.
It compiles each variant cold (project cache only) under `GENG_DUMP_CORE`.

---

## EA8 · Decided, 2026-09-19

Gilbert, having read §EA1–§EA7 and option (e): *"I like this: the switch to
this syntax, this change to the inspect output, the nicer Array and nested
Array syntax. I want to make this change to Geng."*

> **D358. `(e : T)` annotates any parenthesized expression.** Q1–Q5 as they
> lean: a type variable in the annotation is scoped like one in a `let`
> signature, no class context, a `Can` node that lowering drops (the
> negative-literal folds look through it), and no annotation in patterns.

> **D359. The numeric literal suffix is retired.** A literal takes its type
> from context and, where nothing gives one, from `(e : T)`. `42i64` becomes a
> syntax error that names `(42 : Int64)`. This supersedes S5's
> suffixed-literals row and D154, and the suffix half of D348.

> **D360. `inspect` renders a non-default number as option (e).** An array of
> numbers with a width is annotated once, at the outermost array whose type
> has a width. Every other such number is written `(n : T)`. `Int` and
> `Float` stay bare. This amends R5's scalar table and D156, and it keeps S5's
> round trip, since every rendering is source again.

**The order of the work** is §EA7's with one change: the literals are
rewritten before `inspect` changes. Each step is a checkpoint that passes the
gates on its own:

1. `(e : T)`: both parsers, the formatter, coverage, `Can.Annotated`, the hints.
2. The 215 literals rewritten by script. The Core must be identical except for
   spans, and `run.py` must not move.
3. `inspect` as D360. `expected.txt` moves here and only here.
4. The suffix deleted, with a reject case for its error.

---

## EA9 · `(e : T)` is built — D358, 2026-09-19

Step 1 of §EA8. The suffix is untouched, and `inspect` prints what it did.

**The Haskell parser** (`Parse/Expression.hs`). A lone `:` now **ends** an
expression instead of committing to an error. `Symbol.hasTypeEnds` fails
without consuming anything in front of one, and `chompExprEnd`'s operator
branch asks it first. Two entry points then decide what the colon means:

- `expressionOpen` leaves it for whatever encloses the expression. A lambda's
  body, an `else` branch, a `when` branch and a `let`'s `in` use it, since they
  run to the end of what holds them.
- `expression` refuses it with `BadHasType`, the error Gren always gave.
  Everything delimited uses it: a definition's body, a record field, an array
  element, an `if` condition and its `then`, a `when`'s scrutinee.

So the error outside parentheses is the same error, reported at the same
place, in the same definition's context. It now carries one more note, naming
`(x : Int64)`. `parenthesizedExpr` reads the expression open and then
`closeParenthesized`, which takes `)` or `: type )`. Both places a
parenthesized expression can end go through it, so `(-1 : Int64)` works
through the branch that reads a leading `-`. The node is `Src.Annotated`
inside `Src.Parens`.

**`compiler-common`** needed less, because its `operatorParser` already
backtracks on a lone `:`, so its expressions already ended there. `term`'s
parenthesized branch hands the expression to `parenthesizedEnd`, which is
`closeParenthesized`'s twin. `AST.Annotated { expression, annotation }` sits
inside `AST.Parens`, as on the Haskell side. Six tests in
`Test.Compiler.Parse.Expression` take its suite from 403 to 409: a literal with
every position checked, a negative literal, a lambda, a call across rows, a
field access after the parenthesis, and a class context refused.

**The type checker.** `Can.Annotated expr annotation`. Its canonicalization is
`Canonicalize.Type.toAnnotation` with no context, so the variables are
collected the way a `let` signature's are and the `freeVars !` crash §EA3
worried about cannot happen. `constrainAnnotated` shares a variable the
enclosing signatures bound, through `rtv`. With no variable of its own, the
node is two equalities. With some, the expression is checked against them
rigidly in a `CLet` with an empty header, and the expected type is equated
with a fresh flexible instance of the annotation. That is a `let`'s
generalize-then-instantiate without a binding: no synthetic name for an error
message to show.

**`-(128 : Int8)`.** The canonicalizer rewrites `Negate (Annotated e)` to
`Annotated (Negate e)` (`negateInto`), so none of the three folds had to learn
the node, where §EA3 had expected all three to. `Type.Resolve`,
`Nitpick.PatternMatches`, `Nitpick.Capability`, `Canonicalize.NodeId` and the
Core lowering each look straight through it. Nothing reaches Core.

**Errors.** A mismatch is `TYPE MISMATCH` with a context of its own: "This
expression does not match the type annotation on it", in the shape a
signature's mismatch has. A bad type inside the parentheses is reported as a
problem in "the type annotation on this expression". The two out-of-range
hints in `Reporting/Error/Literal.hs` now write `(42 : Int64)` and
`(255 : UInt8)` instead of suffixes.

**The formatter** (`gren-format-lib`). `insertAnnotated` flows the expression,
a colon anchored where the expression ends, and the type across, as a
signature flows `name : Type`. The author's rows decide the layout, as they do
for a lambda's body: a type written on a later row than the expression drops
to an indented line of its own, colon first. The first version put the whole
annotation on one row and left the `)` alone below it. `Compare` compares the
node, where its mismatch wildcard would have called two equal annotations
different, and `Json` encodes it. `exprAlwaysBreaks` and `valueAlwaysBreaks`
look through it. `gren-coverage-node`'s two walkers do too.

*Amended by D361* (`m1a-fmt.md` §F14, 2026-09-19): the colon stays on the
expression's row only when all of `e : T` was written on one row. A type or
an expression written across rows, and an `if`, `when` or `let`, drop the type
too, because the inline layout did not survive its own reparse.
*And by D364* (`m1a-fmt.md` §F16): a dropped annotation's type that starts
with a record is glued to the colon, `: { x : Int`, not dropped below it.
*And by D365* (§F17): after an `if`, `when` or `let`, the colon goes in the
keyword's column, not at +4.

**The corpus.** `accept/expression-annotation` has 18 rows:

- a literal at six widths, including three that `Int` cannot hold;
- both placements of a negative literal's sign;
- a generic call pinned by an annotation on the call, and one on the argument;
- an empty array, a lambda, and a field of an annotated record;
- a variable the signature binds, and one of the annotation's own;
- an annotation across rows.

Three reject cases:

- `reject/expression-annotation-mismatch`: a float at `Int64`, and `(1 : a)`,
  which is rigid.
- `reject/expression-annotation-context`, which neither parser reads.
- `reject/expression-annotation-outside-parentheses`, whose error is the old
  one plus the new note.

`reject/literal-out-of-range` gains an annotated row, and its recording and
`narrow-literal-out-of-range`'s move with the hints. The new `run.py` feature
is `expression-annotation`, which stock does not have.

**One rough edge.** `(1 : Num a => a)` is refused by both parsers, but the
Haskell one says only that it expected a `)`. It does not say that a context
cannot go there.

**Gates**, 1,604 s. Eight passed on the first run: `run` 944 pass, 33
diverge, 121 skip; `suites` 21 of 21, with `compiler-common` recorded at 409;
`cache` 132; `repl`, `wire`, `proto`, `resolve` and `spike` unchanged except
that `wire`'s coverage report counts the new case's module. `core-golden` and
`fmt`'s Core check failed only on the new case having no golden, which was
recorded. No other golden moved, `deps.sha256` among them. `cabal test`: 398
examples, 0 failures. `scripts/upstream-drift.sh compiler compiler-common`
lists nothing.

---

## EA10 · The 215 literals are rewritten — 2026-09-19

Step 2 of §EA8. A script read each file with `census.py`'s blanker (comments
and strings skipped, and `0xFFf32` left alone) and rewrote every suffixed
literal as `(n : T)`. A unary minus directly on the literal moved inside the
annotation, `-42i64` becoming `(-42 : Int64)`, and a literal already alone in
parentheses reused them. The three literal patterns lost their suffix instead,
since a pattern takes no annotation (D358) and §EA1.3 measured all three as
typed by their scrutinee. That is 204 literals in 11 corpus files and 11 in
`core`'s tests, and the census counts none afterwards.

`reject/literal-out-of-range` then had two identical rows, its suffixed one
rewritten and the annotated one §EA9 added, so it keeps one. Its recording,
`narrow-literal-out-of-range`'s and `literal-pattern-at-a-float`'s move only
where their carets point.

**The rewrite moved no Core.** `core-golden` checked 132 items and found every
one byte-identical, which is the whole claim: the rewritten corpus is the same
program. `run.py` gives the same 944 passes, and `suites.py`'s `core` 805.
`harness/wire/SIZES.txt` grows by 287 encoded bytes, because the wire carries
spans and the text is longer. Its span-free text size, 3,590,023 bytes, is
unchanged. 10 of 10 gates in 1,516 s.

The rows' `name` strings and the comments that still say "suffixed" are left
to step 4, when `accept/suffixed-literals` is retired and the names can say
what their rows now test.

---

## EA11 · `inspect` writes annotations — D360, 2026-09-19

Step 3 of §EA8. `inspect` at a sized type writes `(42 : Int64)`, sign inside,
and an array of them `([1, 2, 3] : Array UInt8)`. `Int` and `Float` are
unchanged, and so are `nan` and the infinities at `Float32` (D156).

**`Inspect` gains one method, not the two §EA6's option (e) planned.**

```
class Inspect a where
    inspect : a -> String
    inspectAnnotation : Proxy a -> Maybe String
```

`inspectAnnotation` is the type-only method (e) described, under the name
`Proxy` instead of `Witness`, since "witness" already names a class's method
table everywhere in the fork. The eight sized types answer `Just` their name.
`Array a` answers `Just ("Array " ++ …)` when `a` does, parenthesized by
`Inspect.arg`. Everything else answers `Inspect.none`, the `Nothing` that a
derived instance and a record's witness name instead of building a `Maybe`.
`Array`'s `inspect` asks its own type. With an answer, it writes the array
annotated and each element's `inspect` with that element's annotation taken off
again (`unannotated`). What is left is the digits, the bare inner array, or a
rendering that was never wrapped (`nan`, `[]`). An empty array is `[]` at any
type.

**The planned second method, a bare rendering, cost memory exponential in a
record's depth.** A record has no instance, so its witness is written out at
every use (§G38), and each method in it that renders the fields names each
field's witness. With `inspect` and `inspectBare` both rendering, a field that
is itself a record carried its witness twice, and `accept/record-witness-deep`,
18 levels, grew to 2^18 copies. The compile passed 52 GB and was killed by the
kernel. With one rendering method the witness is linear again: the other field,
`inspectAnnotation`, is `\$el -> Inspect.none` and names nothing. Removing the
annotation textually is safe because the only instances that answer `Just` are
`core`'s nine, and each wraps exactly `(… : t)` with the `t` it answers.

**What moved.** 21 accept cases' `expected.txt`, every one as D360 predicts. A
script applied D360 to each old rendering independently of `core`'s code and
matched each new output line for line. The two exceptions are not `inspect`
output: `ffi-normalization`'s extern-check message and a `prim-coverage` string
the program assembles from `inspect` calls. `accept/inspect-annotated-arrays`
is new, with 16 rows: widths at three depths, empty arrays inside and alone, `Int`
arrays unannotated, arrays inside `Maybe`, records and a custom type, `Set`,
`Dict`, and non-finite `Float32`s in an annotated array. It passes on all five
fork targets. `core-golden` moves in 93 files, and in every `.core` file the
change is only the new method, as a table field, a derived binding
(`$i$Inspect$T$inspectAnnotation`) or a record witness's
`.inspectAnnotation = \$el -> Inspect.none`.
`wire.py`'s eight malformed-file expectations quote the generated codec's
error text, which `inspect` writes, so `NoSuchPrim 179u32` there becomes
`NoSuchPrim (179 : UInt32)`. `harness/wire/SIZES.txt` counts 222 modules, up
one for the new case, and 2,088,110 encoded bytes, up 46,973. 10 of 10 gates:
nine together in 1,604 s, and then `wire` alone, with its expectations
corrected, in 225 s. `run` gives 949 pass, 33 diverge, 122 skip, which is
the new case's five passes and one skip; `suites` is 21 of 21, and `core`'s 805
is unchanged.

The row labels that still spell a suffix (`FF FF FF FF == 4294967295u32`) are
the programs' own strings, not `inspect` output. They are left to step 4, with
the comments.

---

## EA12 · The suffix is deleted — D359, 2026-09-19

Step 4 of §EA8, and the last. `42i64` is no longer a literal in either parser.

**It is refused by name, not by accident.** A letter after a number was always
refused by the dirty-end guard (§NI2.5), so deleting the suffix alone would have
made `42i64` the generic `WEIRD NUMBER`, which lists `42`, `3.14`, `6.022e23`
and `0x002B` and says nothing about types. Both parsers therefore still
recognize the eight suffixes, and only in order to refuse them:

```
-- NUMBER SUFFIX ------------------------------------------------- src/Main.geng

A number does not say its type with a suffix any more:

12|     Int64.fromInt 1 + 42i64
                            ^
Write the type as an annotation on the number instead:

    (42 : Int64)

In a pattern, leave the suffix off: a literal pattern takes its type from the
value it is matched against.
```

The annotation quotes the digits as written, so `0xFFu8` names `(0xFF : UInt8)`
and `1.5e10f32` names `(1.5e10 : Float32)`. A leading minus is read outside the
number, so `-7i8` names `(7 : Int8)`, and `-(7 : Int8)` is `(-7 : Int8)`
(D358). Anything after the suffix is still `WEIRD NUMBER`, since `42i640` was
never a suffix, so `reject/number-suffix-then-digit`'s recording does not move.
`0xFFf32` is still the hex number `0xFFF32`.

The error is a development aid and is meant to go. Geng has had no users but
Gilbert, so no one else has a `42i64` to migrate, and open-items registers its
deletion.

**What was deleted.** It is §EA4's list:

- **The Haskell side.** `Parse.Number`'s `Number` and `Outcome` lose the
  `Maybe Suffix`, and `endOfNumber` answers a new `Suffixed` outcome that
  `number` turns into `E.NumberSuffix`, since only `number` knows where the
  digits began. `Src.Int`, `Src.Float`, `Src.PInt`, `Can.Int`, `Can.Float` and
  `Can.PInt` lose the field. `Type.suffixed` and the suffixed arms of
  `Constrain.Expression` and `Constrain.Pattern` are gone, and every other match
  site loses an argument. `Gren.Number` keeps the `Suffix` type, now only for the
  error. `Parse.NumberSpec`'s suffix group becomes six refusals. The suite is
  394 examples, down 4.
- **`compiler-common`.** `Number.Suffix`, `suffixToString` and every
  `suffix` field are gone. `Number.Error` gains
  `RetiredSuffix { annotation }`. The check after the suffix reads what follows
  with `chompWhile` rather than a second `oneOf`: that `oneOf`'s failed branch
  was recorded first, so every refusal reported `NotANumber`. The 16 `Suffixes`
  tests become 15 `Retired suffixes` tests, so the suite is 408, down 1.
- **`gren-format-lib`**: `LiteralFormat.suffixText`, its users in
  `InsertExpressions` and `InsertPatterns`, `Compare`'s suffix comparisons and
  `Json.encSuffix`. **`gren-coverage-node`**: `written`'s suffix.
- **`core`**: no code, but 26 lines of doc-comment examples
  (`Int8.fromInt 42 == 42i8`) and eight sentences naming a type's suffix,
  which the step 2 census skipped because they are comments.

**The corpus.** `accept/suffixed-literals` held no suffix after §EA10. It is
renamed `accept/annotated-literals`, with a doc comment and row names that say
what each row now tests. `reject/number-suffix-retired` is new and holds the
error above; on the four other fork targets it is rejected with the wording
unchecked, and `fmt.py` holds `compiler-common` to refusing it.
`bytes-unsigned-int32`'s six labels and `literal-at-a-type-variable`'s
`abs 0u32` spell the number as an annotation. `narrow-literal-out-of-range`'s
two definitions named `suffixed…` are named `inline…`, and comments in seven
corpus files stop describing suffixes as current. One literal outside the corpus had
survived step 2, whose census read only the corpus and `core`'s tests:
`bench/ryu`'s `String.fromFloat32 1.5f32`. `fmt.py` formats `bench/` too and
found it. It is `(1.5 : Float32)` now, and no `.geng` file outside `vendor/`
holds a suffix except in prose.

**No Core moved except for strings.** `core-golden` changes
`bytes-unsigned-int32` and `literal-at-a-type-variable` only in their labels.
`annotated-literals` is definition for definition the old `suffixed-literals`
golden once its labels and `annotatedRows` are mapped back. `deps.sha256`
changes only in the case names beside each hash: no library module's Core
moved.

`syntax.md` S5's suffixed-literals row says it is retired, D154 and D348's
suffix row are marked superseded, and open-items ticks the step. The sections
that record the suffix's history (§I18, §NI2.5, §F12) are left as they were
written.

10 of 10 gates: nine in 1,246 s, and `fmt` again in 411 s once the bench
literal was rewritten. `run` gives 955 pass, 33 diverge, 122 skip, which is the
new reject case's six runs. `suites` is 21 of 21, with `compiler-common` at 408.
`harness/wire/SIZES.txt` moves by the relabelled strings.
