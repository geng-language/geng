# M4 · Ownership in Geng's types: a survey (D918)

Status: **started 2026-10-25.** Nothing is built. §OW1 sets out what is
asked; §OW2 the design question the survey turns on; §OW3 the plan of
measurements; §OW4 is the first, a census of an affine rule over the code
there is (`bench/own/`). Sections are added as each is measured, and stay as
written when work lands below them.

Governing decisions: **D918** (this survey: Geng's types may say who owns a
value, for the guarantee that losing an in-place write is an error, not a
silent slowdown), **D913** (the compiler proves a builder's older handle
dead; `m4-unique-questions.md` Q1 is its plan), **D917** (a report on
request, never a warning), **D919** (the order: D913's first step, this
survey, then the pass, written as the inference half of what this survey
chooses), **D903** (a builder is a persistent array), **D557**/**D914** (the
collector stays), and the refinement work (`m4-refine.md`), whose checker
and erasure any ownership types sit beside. Background, with OxCaml's modes,
reference counting with types, Idris 2's multiplicities and the rest:
`m4-unique-questions.md` Q2.

Gilbert, 2026-10-25: "the idea of adding guarantees and making fragility an
error is good; I want Geng to promise correctness. If we decide this way, we
will fine-tune the syntax. I understand that the BEAM can't use it, but if
we can make native better, then great!" Earlier the same day: Geng is
unpublished, anything may change, and the aim is to make Geng as fast as
possible.

## OW1 · What is asked

1. **What would Geng's ownership types say, and where are they written?**
   Modes on uses (OxCaml), multiplicities on binders (Idris 2), or ownership
   as a property of a type (Clean's `*`, Rust, Swift's `~Copyable`); deep or
   shallow; inferred inside a module and written at its exposed functions,
   or written everywhere.
2. **Which values does it cover?** `Array.Builder` and the other transients
   first. Also the plain `Array`, `Dict` and records, whose updates copy
   today unless a compiler pass (D579, D703) or the slice's runtime check
   takes them in place.
3. **What does it cost a programmer?** Which of today's code would be
   refused, how `core`'s signatures change, what the errors say, and what it
   means on the BEAM, where nothing is written in place.
4. **What does it buy, measured?** Writes proved in place against Q0's
   ceiling (`m4-unique-questions.md`), D903's machinery removed if builders
   need no persistence, and allocations that never escape their function.

## OW2 · The question the survey turns on: a promise, or an affine builder

`m4-unique-questions.md` Q2 framed ownership types as promises over a
builder that stays persistent: code that writes no promise keeps D903's
semantics and Q1's inference, and a promise, where written, is checked.
There is a second design, and it is the stronger guarantee.

**P · Promise.** `Builder` stays a persistent array (D903). Using an older
builder is allowed and correct, and costs a record a write. Ownership is
written where a programmer wants a guarantee (a function's signature, say
that it consumes its builder), checked there, and inferred elsewhere by
D913's pass. Fragility is an error only where a promise was written.

**A · Affine builder.** `Builder`, and any other type written in place, is
affine by its type: a value of it may be used at most once, so using an
older builder after a newer one is made is a compile error. Wanting two
versions is written: `Builder.copy`. Every write is then a store, on every
path, with no handle, no record and no inference: the checker has already
refused the programs that would need them. D903's machinery is no longer
needed natively or on JavaScript. On the BEAM a builder can stay a
persistent tree, since affinity only restricts which programs compile.

What A offers, read from what the project has already decided:

- **It is "pay extra only at a named call"** (D373, D375, memory: make
  hidden backend costs explicit). Under P, an unannotated program that keeps
  an older builder pays a record a write and a copy later, silently. Under
  A, the copy is a call the programmer wrote.
- **It needs no inference to be fast**, so Q1's fragility does not arise for
  builders at all. A refactor that would share a builder does not compile.
- **D903 was built because an unchecked builder was unsound** (D753 found a
  stale read). A makes that impossible by the type, so the runtime can go
  back to the plain buffer: `Builder.set` measured 3.8–3.9 ns before D903 and
  4.8–5.1 ns after (`m4-visiterm.md` §VA10).

What A costs, from `m4-unique.md` §UQ6's census, by hand, to be measured:

- **The 50 class-D sites become errors.** 48 are the corpus's tests of
  persistence (`builder-runs`, `builder-stale`), which would become tests of
  the error. 2 are the parser's backtracking (`Space.geng` 107, 144), which
  would need a `copy` where `oneOf` saves a state, or a parser state that
  does not hold a builder.
- **Class E needs higher-order types to compile, not only to be fast.**
  `Array.foldl (\x acc -> Builder.pushLast x acc) b xs` is fine once `foldl`'s
  type says that it threads its accumulator. The parser's 25
  `oneOf [ … Loop (pushLast x acc) …, … Done (toArray acc) … ]` sites capture
  one `acc` in two closures. That is two uses unless `oneOf`'s type says only
  one alternative's continuation runs, which is linear logic's additive
  choice ("with"). OxCaml has no such form: two closures capturing a unique
  value make it aliased. Whether Geng needs that form, or the parser is
  written differently, is a question for the survey.
- **Class C needs D913's exchange**, which is built (§UQ14). An element taken
  out with `get` cannot be written, since the builder still owns it.
  `update` and `swap` are the only ways in, which needs deep ownership: the
  builder owns its elements, and `set` consumes the element it stores.

**Both can hold at once.** A could cover builders and the transients, and P
could cover the plain `Array`, `Dict` and records, which must stay freely
shareable, since sharing is what a persistent value is for. A plain `Array`
in P is where uniqueness is a speed promise rather than a rule: `Array.set`
on an array nobody else holds could write in place, today a copy each
(`m3-cost.md` D753).

## OW3 · The plan

Each item is measured or read, and says which.

1. **A prototype ownership checker over Core, as a census** (a patch
   against the fork, not committed to it, as `bench/pushlast/census.patch`
   was). It classifies every write to a builder or transient, and every
   `Array.set`, `pushLast` and `Dict` update, under A's rule and P's
   inference, and gives for each refusal the use that caused it. It is run
   over the self-compile, `geng fmt`, every ported suite, the corpus and
   visiterm's probe. This replaces §UQ6's hand census with the rule's own
   count.
2. **The higher-order facts.** Which of `core`'s higher-order functions need
   an ownership type for their callers to compile under A (folds, `oneOf`,
   `loop`, `Result.map`, `Maybe.withDefault` and the rest), and whether an
   additive choice is needed or the parser can be rewritten.
3. **Locality.** From the same prototype, the allocation sites whose value
   never escapes its function, by count and, where it can be had, by bytes
   allocated at run time.
4. **The design.** Modes, multiplicities or an ownership kind; deep or
   shallow; where they are written. Beside `m4-refine.md`'s binders and
   checker, with examples of each error a programmer would meet, what
   semver does with an ownership change, and what each means on the BEAM.
5. **What A would remove**, measured: the builder screen and `bench/memory`
   with D903's handle gone (the unsound mode of `bench/unique/` is A's
   runtime, sound once the checker has refused the programs it would get
   wrong).
6. **For Gilbert**: A or P or both, and the design to take into syntax.

## OW4 · The census: an affine rule over the code there is (2026-10-25)

§OW3's first item. `bench/own/census.patch` is `Core.Pass.OwnCensus` against
the fork at `4afee030`: a report, not a pass. It runs on Core as lowered,
before any pass, so it judges the program as written, and it leaves the Core
as it was. `bench/own/census.py build` builds the self-compile, `geng fmt`,
every ported suite (node and native) and visiterm's builder probe with it,
and `report` takes each line once however many programs hold it. Every
suite passed under it. Built and run 2026-10-25 against `core` `c06a315`.

### OW4.1 · The rule

- **Affine**: a value whose type holds an `Array.Transient` or a
  `Bytes.Transient`, a `Builder` among them, through a record field, a data
  type's constructor field with its parameters given, or an argument of a
  built-in container. A function holds nothing: what a closure captures is
  checked where it is made.
- **Used once**: consumed (written through, stored, answered, handed to a
  parameter that consumes it) at most once on each path, and read only
  before that. Each affine field of a record is a place of its own, as a
  Rust move path is, so one field can be consumed and another read.
- **Summaries**: every parameter of every top-level function is borrowed,
  used once, or used more than once, inferred to a fixed point from "all
  borrowed" over the whole program, whatever its type. For a parameter that
  is a function, "more than once" means it may be called more than once.
- **Closures**: what a lambda uses of the places around it is captured when
  the lambda is made, as OxCaml's rule has it. A lambda capturing an affine
  value and handed to a parameter that may call it more than once is
  refused. A captured function parameter counts as called many times.
- **Type parameters**: lowering puts no type application in Core (C2's M1a
  note), so a use's instantiation is recovered by matching the global's
  declared type against the use's. A polymorphic function that keeps a value
  of one of its type parameters twice (a data binder, not a function) is
  recorded as duplicating it, to a fixed point, and every use that
  instantiates such a parameter at an affine type is refused.

The violations it writes, each with its spans:

| kind | what was found |
|---|---|
| `twice` | consumed twice on one path |
| `read-after` | read after it was consumed |
| `captured-and-used` | captured by a closure and used directly too |
| `captured-twice` | captured by two closures |
| `closure-many` | captured by a closure that may run more than once |
| `element` | an affine element read out of a container that still holds it |
| `top-level` | a top-level affine value used, which every caller shares |
| `generic-many` | a polymorphic function that keeps a value of a type parameter twice, given an affine type for it |
| `to-many` | handed to a parameter that uses it more than once: follows from a violation in the callee |

It also writes every builder write (`Array.Builder`'s writers and the
transient primitives) with whether the handle's binder had a violation:
`proved` is what D913's pass, written to this rule, would make a store.

**Held to known answers.** `bench/own/known/` is one program with a function
for each shape: a fold, a read after a write, two writes from one builder,
Q1's `withDefault` example, `viaWhen` (the same step with `when`), a row read
out of a screen, `update`, two record fields written, a closure reading a
builder in a fold, two closures over one builder, a helper that consumes
its builder, and a generic function that keeps its argument twice beside
one that keeps it once. `census.py known` holds the census's lines for it to
`known/expected.tsv`: the six shapes that should be refused are, with the
kinds above, the generic one as `generic-many`, and none of the six that
should not be. A line taken out of the expected file fails it.

**What building it found wrong first**, each fixed before the numbers below
and each a thing a real checker must get right: a record update's base
consumed before its fields are evaluated (`{ s | base = phys s 1 }` read as
a read after a move); a callback that is only called counted as borrowed;
a fixed point started from "unknown is consumed", which is not monotone and
locked `Array`'s merge sort into "used many"; a type argument taken as a
container (`Parser c x a` is a function of states, not a holder of `c`); a
generic binder tracked whole, so reading `s.src` and `s.offset` counted as
two uses of the payload; and sharing a function taken to share values of
its argument types.

### OW4.2 · What it found

Writes to a builder, each once (test suites' own modules left out):

| tree | proved | shared |
|---|---:|---:|
| `core` | 30 | 3 |
| `compiler-common` | 3 | 25 |
| `gren-format-lib` | 76 | 4 |
| visiterm's probe | 15 | 7 |
| `c-backend`, `gren-bignum`, `gren-diff`, `os`, `protobuf`, `url`, `core-wire` | 25 | 0 |

**Under P, a proof needs no annotation for 149 of 188 writes outside the
tests (79%), and for every write outside the parser and visiterm but
three.** `core`'s three shared are `String.Parser.Advanced`'s
`sequenceEnd…` loops, the parser shape below.

Violations, each once, outside the test suites, leaving out `to-many` (56,
each following from one of these in a callee):

| kind | `compiler-common` | `core` | `gren-format-lib` | visiterm | all |
|---|---:|---:|---:|---:|---:|
| `generic-many` | 108 | 4 | 0 | 0 | 113¹ |
| `closure-many` | 23 | 3 | 2 | 5 | 33 |
| `captured-twice` | 21 | 3 | 2 | 0 | 26 |
| `twice` | 0 | 0 | 5 | 8 | 13 |
| `captured-and-used` | 0 | 0 | 8 | 0 | 8 |
| `top-level` | 0 | 4 | 0 | 3 | 8¹ |
| `element` | 0 | 0 | 0 | 7 | 7 |
| `read-after` | 0 | 0 | 0 | 0 | 0 |

¹ with `geng fmt`'s own module's one `generic-many` and one `top-level`.

**Under A, those are compile errors.** Read site by site, they are seven
shapes, each something a design must answer:

1. **The parser's payload holds a builder, and backtracking keeps the state
   (`generic-many`, 113).** `oneOf` (71 uses), `loop` (10), `getPayload`,
   `succeed` and the rest keep or hand out the state or a value a re-runnable
   parser also keeps, so the comment builder in the payload is held twice:
   §UQ5's `Space.geng` sharing, seen from the types. A type system answers
   it at one place, not 108: a type parameter that generic code may
   duplicate is declared so (an unrestricted kind, OxCaml's mode crossing),
   and `Parser c x a` with a builder in `c` is refused where the payload type
   is written. The parser would keep its comments in something persistent,
   or collect them after parsing.
2. **Two alternatives capture one accumulator (`captured-twice` 26,
   `closure-many` 33 of which 23 in the parser).** `oneOf [ … Loop
   (pushLast x acc) …, … Done (toArray acc) … ]`. Only one alternative's
   continuation runs, which is linear logic's additive choice; OxCaml has no
   form for it. The alternative is the library: D720's collecting `many`
   (`m3-pushlast.md` §PL22) already parses a sequence without a loop that
   captures its accumulator.
3. **A closure that only reads (`closure-many`, visiterm's `checksum`,
   `gren-format-lib`'s two folds).** A closure reading a builder, run once an
   element. It needs closures that borrow, which OxCaml's documentation says
   it plans and does not have.
4. **A callback known to run once (`closure-many`, visiterm's `main`).**
   `Task.andThen`'s callback runs once, but its summary says "more than
   once". A `once` on callback types states it; the census has no way to
   know it.
5. **A record passed on after a field was moved out (`twice`, visiterm's
   `written`, `printUnicode`, `copyRows`).** `putBack x (update p f
   t.screen.rows) t` hands on `t` whose `screen.rows` was consumed; the
   stale field is never read, but Rust refuses the same ("use of partially
   moved value"). Either the checker lets a moved field be replaced before
   the record is used, or the code puts it back first.
6. **A strict `let` a branch does not need, and try-then-fall-back
   (`twice`, `captured-and-used`).** visiterm's `eraseDisplay` computes
   `line = eraseLine how t` before branching and then uses `t` in a branch
   that does not use `line`: two uses, and work thrown away.
   `gren-format-lib`'s `addOneComment` hands `state` to
   `tryLeadingGluedAttach` and uses the original on `Nothing`.
   `flattenBinopHelp` captures both builders in a local `finish` and uses
   them in the other branch, which a rule that moves captures when a closure
   is called, not made, would take.
7. **Seeds and placeholders (`top-level` 8, `element` 7).** `Json.Value`'s
   `noElements` and `noPairs` and visiterm's `holeRow` are one shared
   value; an affine type needs a fresh one at each use, or an empty builder
   that is not affine. visiterm's `element`s are rows read out with `get`
   for the checksum and the scrollback, which need a borrowed view of an
   element.

**What it says for §OW2.** Code written for a persistent builder is linear
almost everywhere except the parser: 79% of writes proved with no annotation,
and the rest is the seven shapes, of which 1 and 2 in the parser carry 163
of the 208 violations above (113, and 24 `captured-twice` and 26
`closure-many` in `compiler-common` and `core`'s `sequenceEnd…`). An affine builder (A) would refuse today's
parser and need answers to shapes 1–3 in the type system (kinds for type
parameters, an additive choice or a different loop, borrowing closures) and
the parser rewritten; everywhere else it would ask for a handful of local
changes. P needs none of it to compile, and its proof would take the same
79% today.

Not measured here: what a proof makes faster (Q0's column is the ceiling),
locality (§OW3 item 3), and any of the design (§OW3 item 4).
