# M4 · Ownership in Geng's types: a survey (D918)

*The ownership mark is written `taken` here; it was `moved` until 2026-11-07
(Dnene18, `open-items.md`), and commit messages before then use that word.*

Status: **started 2026-10-25; §OW16.6's seven pieces built 2026-10-26.** Builders are written in place with no record (§OW35). The checker refuses on every build
(§OW27), holds a signature's marks (§OW28) and reads a pattern's binders
as paths (§OW30). §OW1 sets out what is
asked; §OW2 the design question the survey turns on; §OW3 the plan of
measurements; §OW4 is the first, a census of an affine rule over the code
there is (`bench/own/`); §OW5 the higher-order facts, locality set aside, and
what an affine builder removes; §OW6 the design; §OW7 the questions for
Gilbert; §OW8 the words and marks taken with him (D920, D921); §OW9 his
answers (D922–D926); §OW10 D923 built, as D927 (the parser's builders are
arrays again; 208 violations are 44); §OW11 D925's survey of borrowed
elements and borrowing closures, measured, with five questions for Gilbert;
§OW12 his answers (D928–D932); §OW13 D931 built, `core`'s
`Builder.slice` and `Builder.copy`; §OW14 §OW8's two open rules, measured,
with five questions for Gilbert, explained in `m4-own-questions.md`;
§OW15 his answers (D933–D937), which close §OW8's open rules; §OW16 the checker's design,
and §OW17 his answers (D938–D940); §OW18 a `let`'s order, found
starting D934, with one question, explained in `m4-own-let-order.md`, and
§OW19 his answer (D941); §OW20 D934 and D941 built; §OW21 the marks built
(D942–D946); §OW22–§OW26 the checker as a report, its lends and its cache
(D948–D958); §OW27 the refusal (D959–D963); §OW28 the marks held, and a pattern's
binders not borrows (D964–D966); §OW29 the binders as paths, surveyed, and §OW30 taken and built (D967, D968).
§OW31 the census gone (D969); §OW32 the facts in the docs and the diff, surveyed, and §OW33 built (D970–D974); §OW34 the runtime, surveyed, and §OW35 his answers and piece 7 built (D975–D977).
The user's guide, written ahead of the checker, is `user/affine.md`. Sections are added as each is measured, and stay as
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
  4.8–5.1 ns after (`m4-puritty.md` §VA10).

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
   puritty's probe. This replaces §UQ6's hand census with the rule's own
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
every ported suite (node and native) and puritty's builder probe with it,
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
| puritty's probe | 15 | 7 |
| `c-backend`, `gren-bignum`, `gren-diff`, `os`, `protobuf`, `url`, `core-wire` | 25 | 0 |

**Under P, a proof needs no annotation for 149 of 188 writes outside the
tests (79%), and for every write outside the parser and puritty but
three.** `core`'s three shared are `String.Parser.Advanced`'s
`sequenceEnd…` loops, the parser shape below.

Violations, each once, outside the test suites, leaving out `to-many` (56,
each following from one of these in a callee):

| kind | `compiler-common` | `core` | `gren-format-lib` | puritty | all |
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
3. **A closure that only reads (`closure-many`, puritty's `checksum`,
   `gren-format-lib`'s two folds).** A closure reading a builder, run once an
   element. It needs closures that borrow, which OxCaml's documentation says
   it plans and does not have.
4. **A callback known to run once (`closure-many`, puritty's `main`).**
   `Task.andThen`'s callback runs once, but its summary says "more than
   once". A `once` on callback types states it; the census has no way to
   know it.
5. **A record passed on after a field was moved out (`twice`, puritty's
   `written`, `printUnicode`, `copyRows`).** `putBack x (update p f
   t.screen.rows) t` hands on `t` whose `screen.rows` was consumed; the
   stale field is never read, but Rust refuses the same ("use of partially
   moved value"). Either the checker lets a moved field be replaced before
   the record is used, or the code puts it back first.
6. **A strict `let` a branch does not need, and try-then-fall-back
   (`twice`, `captured-and-used`).** puritty's `eraseDisplay` computes
   `line = eraseLine how t` before branching and then uses `t` in a branch
   that does not use `line`: two uses, and work thrown away.
   `gren-format-lib`'s `addOneComment` hands `state` to
   `tryLeadingGluedAttach` and uses the original on `Nothing`.
   `flattenBinopHelp` captures both builders in a local `finish` and uses
   them in the other branch, which a rule that moves captures when a closure
   is called, not made, would take.
7. **Seeds and placeholders (`top-level` 8, `element` 7).** `Json.Value`'s
   `noElements` and `noPairs` and puritty's `holeRow` are one shared
   value; an affine type needs a fresh one at each use, or an empty builder
   that is not affine. puritty's `element`s are rows read out with `get`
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

## OW5 · The higher-order facts, locality, and what A removes (2026-10-25)

**§OW3 item 2, the higher-order facts**, from the census's notes: every
`closure-many` names the callee whose parameter may run a closure more than
once, outside the tests:

| callee | sites | what is true of it |
|---|---:|---|
| `String.Parser.Advanced.map` | 14 | a parser is a function that may run many times; a builder captured in one is shared |
| `String.Parser.Advanced.succeed` | 12 | the same: `succeed acc` hands the same `acc` out at every run |
| `Array.foldl` | 5 | runs its callback once an element; these closures only read |
| `Task.andThen` | 3 | runs its callback once; the census cannot know, since `task_and_then` is a primitive and every callback handed to a primitive is taken to run many times |

So of the facts §UQ6 thought a rule would need, the fold's is already
answered without one: the census takes a fold's accumulator as linear from
`foldl`'s own body, since the callback's parameter is checked inside the
callback and `foldlHelp` hands its accumulator on once. What a design needs
written down is **`once` on callbacks a primitive runs once** (`Task`'s
`andThen`, `onError`, `map` and the rest), and **closures that borrow** for a
fold that only reads. The parser's captures are not a missing fact: they
really are shared, and the answer is a combinator that does not capture its
accumulator (D720's `many`).

**§OW3 item 3, locality, is set aside.** Q0 bounds everything memory
management can win at the right-hand column of its table: within 0.1 s of
an arena that never frees on six programs of eight. Stack allocation can win
only inside that column, and a count of allocations that never escape their
function would not change §OW2's choice. Registered, to measure if Q0's
column grows.

**§OW3 item 5, what A removes, is already measured.** `m4-unique.md` §UQ3's
mode `-DGENG_TR_UNIQUE` writes every builder write in place with no handle
and no record, which is unsound for a persistent builder and is exactly an
affine builder's runtime, sound once the checker has refused the programs it
would get wrong. puritty's builder screen is 1.1–2.1× faster under it and
meets D902 on 4 inputs of 13 where D903 meets 1 (`m4-unique-questions.md` Q0
has the table); `bench/memory` does not move. Natively it keeps D903's copy
once a collection, or D916's merging barrier: what A removes is the handle
and the record, not the generational question. `Builder.set` a cell was
3.8–3.9 ns before D903 and 4.8–5.1 after (`m4-puritty.md` §VA10).

## OW6 · The design (2026-10-25)

§OW3 item 4. Read from the census and the literature (`m4-unique-questions.md`
Q2); nothing here is built or measured. The syntax in the examples is only an
illustration: Gilbert will settle it once the design is chosen.

### OW6.1 · What the census says a design must express

| | feature | the shapes it answers (§OW4.2) | sites |
|---|---|---|---:|
| F1 | **an affine kind**: a type whose values may be used once, `Builder` and the transients, and any type that holds one | all of them: it is what makes a double use an error | |
| F2 | **a bound on type parameters**: whether generic code may duplicate a value of the parameter's type, so that instantiating a duplicating parameter at an affine type is an error where the type is written | 1 (the parser's payload) | 113 |
| F3 | **borrowed parameters**: a function that only reads a value takes it without consuming it (`length`, `get`, a helper that measures) | every read before a write; it is what makes 79% of writes provable | — |
| F4 | **`once` callbacks**: a callback the callee runs at most once (`Task.andThen`) may capture an affine value | 4 | 3 |
| F5 | **borrowing closures and borrowed elements**: a closure that only reads, run many times; an element read out of a builder it stays in | 3, 7 | 12 |
| F6 | **moving a field out and putting it back**: a record whose affine field was consumed may be used again once that field is replaced | 5 | 3 |
| F7 | **an additive choice**: alternatives of which only one runs may each capture the same value | 2 | 26 |

F7 is the one no shipped design has, and the census says what to do instead:
the 26 sites are parser loops, and a combinator that does not capture its
accumulator (D720's `many`) removes them. So the proposal below has no F7.

### OW6.2 · Three framings

**Modes** (OxCaml). A mode is a property of a use, not of a type: `t @
unique`, `f @ once`, `x @ local`. Modes are inferred inside a module and
written at its interface. F3 is `borrow_` and `local`; F4 is `once`; F2 is
mode crossing and kinds; F5 is planned and not shipped; there is no F7.
Uniqueness is checked, and overwriting in place is not implemented yet.

**Multiplicities** (Idris 2's quantitative type theory). Every binder
carries 0 (erased), 1 (used once) or ω (unrestricted). It joins linearity and
dependent types in one checker: Geng's refinements are already
multiplicity 0. It has no borrowing: a value used once is consumed by its
one use, so `length b` followed by a write of `b` is two uses unless the
read hands `b` back. F3 would have to be added; it is most of the census's
writes.

**An ownership kind** (Clean's `*`, Rust's affine default, Swift's
`~Copyable`). Affinity belongs to the type: `Builder a` is affine, and so is
a record that holds one. Parameters are borrowed or consumed (Swift's
`borrowing` and `consuming`), and type parameters have a bound (Rust's
`Copy`, Swift's `~Copyable` generics). F1, F2, F3 and F6 are its native
features; F4 and F5 are additions.

### OW6.3 · The proposal: affine in-place types, persistent everything else

**H · A hybrid.** The types that are written in place, `Builder` and the
transients, are affine (A); the persistent types, `Array`, `Dict`, `String`
and records of them, stay freely shared, and in place for them stays a
speed the compiler finds (D579, D703, D913's analysis), never a rule (P).
The guarantee Gilbert asked for is where the mutation is: a program that
writes a builder writes it in place on every path, or does not compile.

The pieces, each inferred inside a module and written only in an exposed
function's signature, as refinements are (`m4-refine.md` §RF11):

1. **Affinity is a kind** (F1). A type is affine when it holds a builder or
   transient, as the census computes it. It is not written; it follows.
2. **A parameter is borrowed or consumed** (F3), as the census's summaries
   infer: `length : Builder a -> Int` borrows, `pushLast : a -> Builder a ->
   Builder a` consumes. In an exposed signature a consumed affine parameter
   is marked; a borrowed one is the default, since most are.
3. **A type parameter may be duplicated unless it says otherwise** (F2).
   Generic code that keeps a value of `a` twice (`oneOf`'s state, `pair v =
   { x = v, y = v }`) cannot be given an affine `a`; code linear in `a`
   (`Maybe.map`, `foldl`'s accumulator, `identity`) can, and says so in an
   exposed signature. The census found seven used at an affine type: six of
   `core`'s parser (`oneOf`, `loop`, `succeed`, `getPayload`,
   `scopedUpdatePayload`, `multiComment`) and `compiler-common`'s
   `indentedParser`. How many other generic functions duplicate a type
   parameter without being used so, it does not count.
4. **A callback may be `once`** (F4) where the callee says so: `Task`'s
   callbacks, `Maybe.map`'s. A `once` callback may capture an affine value.
5. **A moved field is put back by an update** (F6): `{ t | rows =
   Builder.update i f t.rows }` is one use of `t.rows`, and `t` may be used
   after it. Passing on `t` while its field is out is an error.
6. **Borrowed elements through a callback** (F5), not a mode: `Builder.read
   i (\row -> …) screen` hands the element to a function that may only
   borrow it, which is F3 again and needs no new kind of value. A closure
   that only reads a builder is a borrowing closure; it may be run many
   times only if it is created and run while the builder is borrowed, which
   is OxCaml's planned rule. This is the piece most worth designing
   carefully, and the census has only 12 sites for it.

**What a programmer sees.** Most code says nothing new. Where it shares a
builder, it is refused with where and why, as the refinement errors are
(D811):

```
-- OWNERSHIP ------------------------------------------------ src/Render.geng

`acc` is a Builder, which is written in place, so it can be used once. Here
it is used twice:

14|         |> Maybe.map (\x -> Builder.pushLast x acc)
                                                    ^^^
15|         |> Maybe.withDefault (Builder.pushLast 0 acc)
                                                      ^^^
The first is captured by this function, and the second is computed before
`Maybe.withDefault` is called, whichever is used.

Hint: a `when` on the Maybe uses `acc` once in each branch. If you want two
builders, `Builder.copy acc` makes the second one.
```

```
-- OWNERSHIP ------------------------------------------- src/Parse/Space.geng

The payload of this parser holds a Builder:

12| type alias Payload = { comments : Builder Comment, … }

but `Parser.oneOf` keeps the state it started from, to try the next
alternative, so the payload would be held twice.

Hint: keep the comments in an Array, which can be shared, or collect them
after parsing.
```

**Semver** (D854). A parameter that changes from borrowed to consumed, a
type parameter that becomes duplicating, or a callback that loses `once` is
MAJOR; the reverse is MINOR. The same as a refinement made stronger or
weaker.

**On the BEAM** a builder stays a persistent tree, which is correct whatever
the checker says, so H costs nothing there and gains nothing; a program
refused natively is refused on the BEAM too, since the language is one.

**Where the checker lives.** The refinement checker is Geng, over Core,
between two runs of the compiler (D833). An ownership checker is the
census's rule, which already runs over Core; it could live in either place.
Its errors need the source excerpts the refinement errors already draw
(D840).

### OW6.4 · What would change in the code there is

| what | where | how |
|---|---|---|
| the parser's comments | `compiler-common`'s payload (`Space.geng`) | an `Array`, or collected after parsing; 113 errors become none |
| parser loops capturing an accumulator | `compiler-common` (21), `core`'s `sequenceEnd…` (3) | `many` (D720), or the loop's step answering the item |
| seeds and placeholders | `Json.Value`'s `noElements`, `noPairs`; puritty's `holeRow`; `Compiler.Parse.Context.empty` | a fresh builder at each use; an empty builder could be made unrestricted, since writing it allocates anyway |
| try-then-fall-back | `gren-format-lib`'s `addOneComment` | `tryLeadingGluedAttach` borrows the state and answers what to change |
| a local closure over builders | `gren-format-lib`'s `flattenBinopHelp` | `finish` a function of the two builders |
| partial moves, strict `let` | puritty's `written`, `printUnicode`, `copyRows`, `eraseDisplay` | put the field back with an update first; move the `let` into its branch |
| tests of persistence | `accept/builder-runs`, `builder-stale`, `core`'s suite | become tests of the error, and of `Builder.copy` |

### OW6.5 · What it means for D913

Under H, a builder needs no proof: the checker has refused every program in
which a write could not be a store. D913's pass, its `_u` twins and its
census are then not needed for builders, and D903's handle and records go:
the runtime is §UQ3's mode, sound. D913's analysis would still have a use
for the persistent types: `Array.set` on an array nobody else holds could
write in place, as a speed and never a rule, which is where P belongs.
`update`, `swap` and `moveWithin` (D913's first step) stay: they are F6's
and F5's shape for a builder of builders.

### OW6.6 · What is written in place today, and what may be

Read from the code, 2026-10-25. `Array.Builder` is the only value written in
place that a program outside `core` can name: every package and fork that
writes in place imports it and nothing else. Inside, `Array.Transient` is
its alias, `Bytes.Transient` is `core`'s own (`Bytes`, `Bytes.Encode`,
`Json.Decode`), and `Dict`'s owned nodes are what the compiler inserts in a
loop it has proved (D579, D582). The slice's push (D703) and `String`'s spare
capacity (D607) write in place under a check at run time and stay
persistent, so H leaves them alone. Likely candidates later, each affine
under H, are registered: a bytes builder, a `Dict` builder, and Q7's buffer
in C behind a pure extern, which is sound exactly when its type is affine.

## OW7 · For Gilbert

1. **A, P or H.** An affine builder (A) is the guarantee: every builder
   write is a store or the program does not compile, D903's machinery goes,
   and §UQ3's column is the speed. A persistent builder with a proof (P)
   compiles everything there is and takes 79% of writes in place today,
   silently less after a refactor. H is A for the types written in place and
   P's speed for the persistent ones. *Leaning: H.* It puts the promise
   where the mutation is, and the census says the cost is the parser and a
   handful of local changes (§OW6.4).
2. **If H: the parser's comments leave the payload, and its loops use
   `many`.** That is `compiler-common` and `core`'s `sequenceEnd…`, 163 of
   the 208 errors. *Leaning: yes, as the first piece, since it is worth
   doing under P as well: it is D720's library fix and §UQ5's sharing.*
3. **The framing.** An ownership kind with inferred borrowed and consumed
   parameters, a bound on type parameters, `once` callbacks and update-based
   moves (§OW6.3), rather than OxCaml's modes or Idris 2's multiplicities.
   *Leaning: the kind.* It needs the fewest new ideas for F1–F6, it is
   what Swift and Rust ship, and it does not close the door on
   multiplicities if dependent types come, whose 0 the refinements already
   are.
4. **Borrowed elements and closures (F5).** A `read` that hands an element
   to a function that borrows it, and closures that may only borrow, needs
   its own design. *Leaning: survey it next, with the parser change, since
   it is the one piece with no shipped precedent to copy.*
5. **D913 under H.** The builder pass and its twins are not needed (§OW6.5);
   the analysis moves to the persistent types as a speed. *Leaning: hold
   D913's remaining steps until 1 is answered.*

## OW8 · The words and the marks, with Gilbert (2026-10-25)

A conversation after §OW7, recorded as Gilbert took it. §OW7's questions are
not answered by it; what follows holds if H (§OW6.3) is taken.

**D920 · `taken` marks a parameter whose value the function takes; nothing
marks the default.**

- **The words that were turned down, and why.** Swift's `consuming` and
  `borrowing` read as mutation, though neither says the value changes: they
  say who may use a name after the call. `read` for the default
  distinguishes nothing in a language where every function only reads.
  `once` is imprecise: most parameters of every type are used once. What
  the mark states is narrower: the function takes the value (it ends up in
  the result, or is used up), so the caller cannot use it after the call.
  `taken` says that; Gilbert chose `moved`, which Rust's "use of moved
  value" has made familiar, and which the errors use in the same sense.
- **Rust's default is the other way round**: an unmarked Rust argument is
  moved and a borrow is `&`. Here an unmarked affine parameter is only
  looked at. The errors correct the expectation the first time it matters.
- **The mark is only for affine types.** On an `Array` it would state
  nothing, since sharing one changes nothing for the caller; written there
  it is an error. On an affine parameter it is how the signature says
  whether the function takes it: unmarked means it only looks, and the
  checker holds the body to that, at the definition, not at a caller.
- **No word for the default.** An unmarked affine parameter is one of two
  states, checked, so it is as precise as a marked one. When a type becomes
  affine later (a record gains a builder), every function taking it
  defaults to "only looks", and each body that moves it fails to compile
  until its signature says `taken`; a required word would catch nothing
  more.
- **Nothing at call sites.** `render input (move report)` would show where a
  value is lost, at the cost of every step of a pipeline that moves its
  value. Left unmarked, the error says where the move was; revisit once
  there is code to read.

```
addLines : Array Line -> (taken b : Builder Line) -> Builder Line
addLines lines b =
    Array.foldl (\line acc -> Builder.pushLast line acc) b lines


lineCount : Report -> Int
lineCount report =
    Builder.length report.lines


setLine : (i : Int where 0 <= i && i < Builder.length b) -> Line -> (taken b : Builder Line) -> (r : Builder Line where Builder.length r == Builder.length b)
setLine i line b =
    Builder.set i line b
```

The mark sits in a refinement's binder position. `setLine`'s predicates
name `b` after it is moved, which a checker must allow: refinements are
checked and erased, Idris 2's multiplicity 0.

**D921 · A type written in place is declared `@affine`; a custom type that
holds one says so too; a record follows from its fields.**

```
@affine
type Transient a
```

An attribute, since it is a property of a declaration, as `@prim`, `@extern`
and `@inline` are. Who may write it: `core`, on a type its primitives write
in place (`Array.Transient`, `Bytes.Transient`); an `@extern` type whose host
code writes in place (Q7's buffer); a user's use-once protocol type is a
later question, the same mark for a different feature. A custom type that
holds an affine one must be declared `@affine` itself, as Swift requires
`~Copyable` of a struct with such a field (Rust infers it); a record type is
structural and can appear in a signature with no declaration, so it is
affine when a field is, and the documentation shows it.

**Left open, for the design:**

- Whether a field that is not affine (`report.title`) may be read after its
  record was moved. Rust refuses it after a whole-value move; the census's
  field paths would allow it.
- How a type parameter says that generic code may not duplicate it (F2): the
  same question one level up, for `pair v = { x = v, y = v }`.
- The errors' wording, drafted in this conversation:

```
-- OWNERSHIP ------------------------------------------------ src/Report.geng

`report` was moved here:

46|             render [] report
                          ^^^^^^
and is used again here:

48|     { written | title = report.title ++ "!" }
                            ^^^^^^^^^^^^
Use `written.title`, which is the same text.
```

**Next** (for the next session): Gilbert answers §OW7. On its leanings, the
order would be the parser's comments out of its payload and its loops on
`many` (§OW7 2, worth doing under P as well), then a survey of borrowed
elements and borrowing closures (F5, §OW7 4), then the two open rules
above; D913's remaining steps stay held (§OW7 5).

## OW9 · Gilbert's answers to §OW7 (2026-10-25)

Gilbert took §OW7's leanings, with §OW8's words and marks (D920, D921) in
place of the syntax §OW6 sketched.

- **D922 · H.** The types written in place are affine: `Builder` and the
  transients, declared `@affine` (D921), and whatever holds one. The
  persistent types stay freely shared, and in place for them stays a speed
  the compiler finds, never a rule.
- **D923 · The parser goes first.** `compiler-common`'s comments leave the
  parser's payload (an `Array`, or collected after parsing), and its loops
  that capture an accumulator, with `core`'s `sequenceEnd…`, move to `many`
  (D720) or to a step that answers the item. 163 of §OW4's 208 errors, and
  worth doing under P too: it is §UQ5's sharing and D720's library fix.
- **D924 · An ownership kind.** Affinity belongs to the type (D921); a
  parameter is moved or only looked at (D920); a type parameter has a bound
  on whether generic code may duplicate it; callbacks may be `once`; a moved
  field is put back by an update. Not OxCaml's modes or Idris 2's
  multiplicities, which stay open if dependent types come.
- **D925 · Borrowed elements and borrowing closures (F5) are surveyed next,
  after D923.** The one piece with no shipped design to copy.
- **D926 · D913's remaining steps are held.** Under H a builder needs no
  proof pass, `_u` twins or census; its analysis moves to the persistent
  types as a speed, and is decided after D924's checker is designed.

**Next**: D923, the parser change, then D925's survey, then §OW8's open
rules (a non-affine field read after its record is moved; how a type
parameter says it is not duplicated).


## OW10 · D923 built: the parser holds nothing written in place (2026-10-25)

**D927 · The parser's comments and its loops' accumulators are `Array`s, not
`Array.Builder`s.** D923 named `many` (D720) or a step that answers the item
for the loops. Neither is needed, because the reason the builders went in
has since gone: D594 (`m3-array.md` §AR13, 2026-10-05) gave every collecting
`Parser.loop` a builder because `Array.pushLast` copied, and D703
(2026-10-13) made a push onto the newest version of an array write in place,
amortized O(1) natively and on JavaScript and O(log₃₂ n) on the BEAM
(`m3-cost.md`). An `Array` is persistent, so under D922 the payload and a
loop's state may be shared by backtracking and by two alternatives, as they
are, and nothing in the parser is affine. The other two routes were weighed
and set aside:

- **`many`** stops on an item that fails without chomping and drops that
  item's expected set, so `oneOf [ separator then item, ender ]` written as
  `many (separator then item)` and then `ender` loses "expected `,`" from
  the error at a missing `]`, in `core`'s `sequence` and in every
  compiler-common loop of that shape. It also cannot hold
  `argOrOperatorLoop`, whose builder is one field of a state record that an
  operator resets.
- **A combinator that holds the accumulator and runs a step answering the
  item** (`fold step initial item`) keeps the `oneOf`, and so the errors,
  unchanged, but the parser it returns captures `initial` and may run more
  than once, which is the `generic-many` the census finds in `loop`. It
  would need its seed as a thunk or as a parser, API that `core` would carry
  for one caller.

With an `Array`, every loop reads as it did, each push still runs only in
the alternative that matched, and the error messages are unchanged.

What changed, in four checkouts:

| where | what |
|---|---|
| `compiler-common` | `Context.comments : Array (Located Comment)`, `Space`'s two pushes `Array.pushLast`; the 23 loops in `Declaration`, `Expression`, `Module`, `Pattern` and `Type`, `argOrOperatorLoop`'s `currentArgs` among them, on `Array`; two tests' readers |
| `core` | `String.Parser.Advanced`'s `sequenceEndForbidden`, `…Optional` and `…Mandatory` on `Array`, and `sequence`'s cost sentence in both modules; `many` keeps its builder, which is an argument of a function on `PStep`, never captured |
| `gren-format-lib` | three readers of `ctx.comments` (`Context.Json`, `Logical.Comments`, the format test) |
| `gren-format` | `RemoveUnusedImports` reads and writes `ctx.comments` as an array |

**The census, rerun** (`bench/own/census.py`, the same `census.patch`
compiler, since the fork is still at `4afee030`; `known` first, as expected):
compiler-common has no violation left (152 before) and no builder write
(25 shared, 3 proved, before); `core`'s three `sequenceEnd…` loops are gone,
along with its four `generic-many`, leaving its four `top-level` seeds
(§OW4.2's shape 7). The fork's own `geng fmt` module has neither its
`generic-many` nor its `top-level` (`Context.empty`'s builder). Outside the
test suites, **§OW4.2's 208 violations are 44**: 163 gone as D923 counted
them, and `Context.empty`. What is left is `gren-format-lib`'s 17 (shapes
3 and 6) and puritty's probe's 23 (shapes 3, 4, 5 and 7), as §OW6.4 lists
them. Builder writes outside the tests are **146 proved of 157 (93%)**, where
they were 149 of 188: the 31 that went were compiler-common's 28 and
`core`'s three, 28 of them shared. Every program the census builds passes,
`gren-format`'s CLI suite once its reader was changed.

**What it costs**, measured with the formatter's two drivers
(`bench/native-fmt`) built over compiler-common and `gren-format-lib` at
their commits before this change, and over the working trees, on §AR13's
inputs (`perf stat` instructions, one run each):

| input | driver | builders | arrays | change |
|---|---|---:|---:|---:|
| `wide` 16,000 | native | 7.84 G | 7.61 G | −2.9% |
| `wide` 64,000 | native | 32.4 G | 30.6 G | −5.5% |
| `list` 16,000 | native | 3.24 G | 3.19 G | −1.7% |
| `list` 64,000 | native | 14.7 G | 12.6 G | −13.8% |
| `wide` 16,000 | node | 32.2 G | 32.6 G | +1.2% |
| `wide` 64,000 | node | 109.4 G | 105.1 G | −3.9% |
| `list` 16,000 | node | 15.4 G | 15.6 G | +1.2% |
| `list` 64,000 | node | 43.5 G | 43.8 G | +0.6% |

Natively the arrays also allocate 1.3–6.7% fewer bytes. Wall time moves by
at most 0.12 s on any row, and down (64,000 `wide` on node, 5.75 → 5.63 s;
natively 1.72 → 1.64 s), and is up by at most 0.02 s on the 16,000 rows on node. Every
column grows about four times from 16,000 to 64,000, so nothing is
quadratic; the scaling gate holds the same drivers to that over three
sizes (`fmt-wide-control`).

**The gates.** Fifteen pass (`fmt-fuzz` not run: no syntax changed).
`core-golden`'s three `deps.sha256` move by `core.String.Parser.Advanced`'s
hash alone, and no case's Core moves; `wire`'s reports move by at most
270 nodes a kind: `sequenceEnd…` makes array literals where it called
`Builder.empty` and `Builder.toArray`.

**Next**: D925's survey, borrowed elements and borrowing closures (F5), which
is what most of the 44 left need (shapes 3 and 7); then §OW8's two open
rules.

## OW11 · D925's survey: borrowed elements and borrowing closures (2026-10-25)

F5 (§OW6.1) is the piece of D924's design with no shipped precedent to copy.
This section reads its sites again, sets out what others do, proposes a rule,
and measures that rule with the census (`bench/own/census.py --borrow`,
`GENG_OWN_BORROW=1`). Nothing in the compiler is built.

### OW11.1 · The sites, read again

§OW6.1 counted 12 sites for F5. Read one by one after D927, **nine are F5**,
all in puritty's probe, and all are one thing: reading a row of a
`Builder (Builder Int)` without taking it out.

- `rowAt y s` answers the row at `y` (`Builder.get`), which stays in the
  screen: `element`. Its callers `checksum` and `screenUp` only read the row,
  to fold over it or keep its first cells as a scrolled-off line: four more
  `element`s, two each, since the census took `rowAt` to read the screen's
  `rows` and `extent` both.
- `screenUp` and `printUnicode` each give `Maybe.withDefault` a row that
  `Builder.swap` had already taken out: two more `element`s, which the census
  misread. The row is theirs; a `when` that binds a value of a type parameter
  moves the `Maybe` it scrutinizes, which the rule below assumes.
- `checksum` folds over the rows with a closure that reads `t.screen`, run
  once a row: two `closure-many`.

`gren-format-lib`'s two `closure-many` (`assembleFlowImpl`'s `step` and
`placeCommentItem`, run by `Array.foldl`) are not F5. Both capture `noRow`,
a record holding an empty builder, and put it into what they answer, which
consumes it at every element: shape 7, a seed, answered by a fresh `noRow`
at each use.

### OW11.2 · What others do

| | a borrowed element | a closure that borrows | what is written |
|---|---|---|---|
| **Rust** | `get(&self, i) -> Option<&T>`: a reference with a lifetime | `Fn` closures capture by reference, checked by lifetimes | `&`, lifetimes where inference stops (structs, some signatures) |
| **Swift** | `borrowing` parameters (SE-0377); an accessor that yields (`_read`, SE-0474's yielding accessors); returning a value that depends on an argument (`@lifetime(borrow x)`) is still a pitch behind an experimental flag, since SE-0446 left it out | closure parameters do not escape unless marked `@escaping`, and a non-escaping closure may capture a borrowed value | `borrowing`, `consuming`, `@escaping` |
| **Hylo** | a `subscript` *yields* a part of a value to its caller for the length of an access, and there are no first-class references, which is how it does without Rust's lifetimes | a closure sees a `let` parameter as read-only, for the call | parameter conventions (`let`, `inout`, `sink`), subscripts |
| **OxCaml** | the paper (Lorenzen et al., ICFP 2024) borrows a unique value as `aliased` and `local` for a region, after which it is unique again; the documentation says a `global` value cannot hold a `local` one, so a borrow cannot leave its region | a closure that captures a `local` value is itself `local`, and can only be passed to a parameter that promises not to keep it (`List.iter`'s `local` `f`) | modes, inferred in a module and written at its interface |
| **Clean** | none: a unique array's element is taken out and put back (`uselect`, `replace`) | none | uniqueness attributes |
| **Mojo** | `read` arguments, and *origins* (lifetimes) that are inferred and rarely written | the same | `read`, `mut`, `owned`, origins where inference stops |

Two ideas recur. **A borrow is second-class**: it may be used, and handed on
to something that only uses it, but not kept (Swift's non-escaping closures
and borrowing parameters, OxCaml's `local`, Hylo's `let`). And **a part may
be handed out for the length of a use** without a reference that outlives
it (Hylo's subscripts, Swift's yielding accessors). What only Rust has, and
Swift is adding, is a returned value that names how long it lives.

### OW11.3 · The rule proposed

A **borrow** is one of three things, all inferred:

1. an affine parameter the function only looks at (D920's default);
2. an element read out of an affine container that still holds it
   (`Builder.get`), or a value built from one (`Just row`), or bound to one
   (`when … is Just row`, `let row = …`);
3. a closure that only reads the affine values it captures.

**What a borrow may do.** Be read any number of times, and be handed to a
parameter that only looks (a borrow of a borrow is a borrow). Nothing else:
it may not be moved (handed to a `taken` parameter, written through),
stored in a record, constructor or array, or captured by a closure that
escapes. And **the value it borrows from may not be moved while the borrow
is used later**: `let row = rowAt 0 s in … Builder.set 1 x s … Builder.length
row` is refused, as a read after a move is (§OW4.1).

**Closures.** A function parameter **escapes** when the function keeps it:
stores it, answers it, captures it in a closure that escapes, or hands it to
a parameter that escapes. Calling it is not escaping. Whether each parameter
escapes is inferred, as the census infers whether a parameter is moved. A
closure that only reads what it captures may be handed to a parameter that
does not escape, and run there any number of times: its reads happen at the
call, while what it reads is still there. `Array.foldl (\y sum -> … rowAt y
t.screen …) 0 ys` is accepted; the same closure handed to `Task.andThen`,
which keeps it in the task, is not.

**Borrowed results.** A function may answer a borrow of one of its
parameters, as `rowAt` answers a borrow of `s.rows`; its call is then a
borrow of the argument. This is Swift's `@lifetime(borrow s)` and a Hylo
subscript, inferred. Without it, every function that hands out an element
(`Array.get`, `Array.first`, `Array.findFirst`, `Builder.get`) would be
refused at an affine element type, and `rowAt` would have to be written to
take a callback.

**Written below the rule.** `core`'s `Builder.update`, `swap` and
`moveWithin` take an element out while the builder still holds it and put
something in its place before anyone can look, which is what they exist for
(D913). They are checked as primitives are: by their own tests, not by the
rule, and each takes its builder once and answers what it took out as its
own.

**A copying read.** `Builder.toArray` takes its builder: under D922 the
array it answers is the builder's buffer, frozen, with no copy. A borrowed
row cannot be given to it, and both of puritty's remaining sites need the
same thing, a read that copies. `core` would gain a function that only looks
and answers a fresh array (and one that answers a fresh builder, which
§OW6.3's error hint already names as `Builder.copy`).

### OW11.4 · The census under the rule

`census.patch` gains the rule behind `GENG_OWN_BORROW=1`: an escape summary
for every parameter, inferred to a fixed point from "none escapes" (every
primitive is taken to keep a function it is given); a lambda handed to a
parameter that does not escape, which only reads its captures, reads them at
the call; a borrow is tracked to the places it borrows, its uses are reads of
them, and a use that moves, stores or answers it is `borrow-escapes`; a
function answering a borrow of a parameter is summarized (an `R` line) and
its call is a borrow of the argument; a type variable counts as possibly
affine wherever a borrow is inferred, so that generic readers are summarized,
and a `when` that binds a value of a type parameter moves what it scrutinizes;
and `update`, `swap` and `moveWithin` are taken as written below the rule.
Without the variable the census is as it was, and `known/expected.tsv` holds
it so.

**Held to known answers.** `known/` gains seven shapes, each with its answer
both ways: a row only read (`element`, then proved), a row stored in a record
(the record is then a borrowed result), `rowAt` (an `R` line) and a caller
that only measures its row (proved), a caller that hands it to `toArray`
(`borrow-escapes`), a row read after its screen was written (`read-after`),
and a reading closure kept by a function that stores it (`read-after` both
ways, since a closure that escapes captures and does not borrow).
`readInFold` is proved under the rule and `rowOut`, which writes the row it
read, is `borrow-escapes`. `census.py known --borrow` holds the rule to
`known/expected-borrow.tsv`.

**What it found, outside the test suites**, against §OW10's 44:

| tree | §OW10 | the rule | what moved |
|---|---:|---:|---|
| puritty's probe | 23 | 17 | the 7 `element`s go; one of `checksum`'s 2 `closure-many` goes, and the other stays only because its closure hands a borrowed row to `toArray`; that, and `screenUp`'s, are 2 `borrow-escapes` |
| `core` | 4 | 5 | its 4 seeds stay; `Array.mergeRuns` is new |
| `gren-format-lib` | 17 | 17 | none of its shapes is F5 |
| `test` | 0 | 2 | `Queue.front` and `dequeue`: the census's limit, below |

**With a copying read**, measured on a copy of the probe in which `checksum`
and `screenUp` read the row element by element into an array (what such a
function would do), both `borrow-escapes` and the last `closure-many` go:
**every F5 site is accepted**, and the probe has 14 left, none of them F5:
8 `twice` (shapes 5 and 6, a record passed on after a field was moved and a
strict `let`), 3 `holeRow` seeds (shape 7) and `main`'s 3 `closure-many`,
which are `Task.andThen` running its callback once (F4). Builder writes
proved in the probe go from 15 to 16 of 22; the six still shared are
`copyRows`' four, `screenUp`'s `swap` and `written`'s `update`, each on a
binder whose violation is a shape-5 or shape-7 one or follows from one in a
callee (`screenUp`'s `s0` is handed to `copyRows`).

**`Array.mergeRuns` is a finding.** `core`'s merge sort reads an element out
of `src` and writes it into `dst` while `src` still holds it. For an
affine element type that is two owners, so sorting an array of builders
would duplicate them; the plain census never saw it, because inside generic
code the element is a type variable. It is §OW8's second open rule (F2: how
a type parameter says generic code may not duplicate it) seen from the
other side: under the rule, generic code that keeps a borrowed value of a
type parameter is generic code that duplicates it, and `Array.sortWith` is
one. The checker would mark that parameter duplicating, and refuse
`sortWith` at an affine type, rather than report it in `core`.

**How often a function's parameter escapes**, every function-typed
parameter of every definition the census sees, each once:

| | stays | escapes |
|---|---:|---:|
| `core` | 121 | 68 |
| everything else | 163 | 154 |
| all | 284 | 222 |

`core`'s escapes are mostly real: a `Decoder`, a `Parser`, a `Task`, a
`Random.Generator` and `composeL` all keep the function they are given in
what they build (`Json.Decode` 10, `String.Parser.Advanced` 15, `Task` 9,
`Bytes.Decode` 6, `Random` 5). About a dozen are the census being careful:
`String.foldl`, `map`, `keepIf` and `all` hand their function to a primitive,
as do `Array.initialize` and `Transient.generate`, and `Dict.merge` and
`partition` capture theirs in a local helper. A checker would read a
primitive's callbacks from its declaration, as the refinements read a
primitive's preconditions.

**How often a function answers a borrow**: 15 in `core` and 8 elsewhere.
All but `rowAt` are generic readers of an element, borrowed only when the
element type is affine: `Array.get`, `getProven`, `first`, `last`,
`findFirst`, `findLast` and their helpers, `Builder.get` and
`Transient.get` in `core`; `core-wire`'s `indexAt`, `url`'s `getFirstMatch`,
`test`'s `arrayClassicGet` and `gren-format-lib`'s four `findIndexed…`
outside it. `Array.popFirst`, `popLast` and `Result.sequence` (with its
helper) are counted too, and are moves, not borrows: each answers what it
read together with the rest of the array it consumed.

**What the census cannot tell, and a checker must:**

- a move from a borrow: `popFirst` reads `first` out of the array and answers
  it with the array's rest, consuming the array, so `first` is its own;
- a part of a parameter taken apart by its pattern: `Queue.front (Queue q)`
  answers an element of `q`, which is the parameter's, and the census sees
  `q` as a local of its own and calls it `borrow-escapes`;
- a primitive's callback: every primitive is taken to keep the function it
  is given.

### OW11.5 · What it means for the design

- **F5 needs no new kind of value and no lifetimes.** Second-class borrows,
  escape summaries and borrowed results, all inferred, accept every F5 site
  there is once `core` has a copying read, and refuse the shapes they should
  (a borrowed row written, stored past its screen's write, or kept by a
  closure that escapes).
- **Borrowed results are what keep generic code working.** Without them
  every element reader is refused at an affine type; with them, inferred,
  nothing in any signature changes. Swift is adding the same thing, written
  (`@lifetime`); Geng can infer it because a function's body is always
  there, as Hylo argues for its subscripts.
- **F2 and F5 meet.** A generic function that keeps a borrowed value of a
  type parameter duplicates it. The borrow rule finds those for F2's bound
  without a separate analysis: one in `core`, its merge sort.
- **The API gap is one function, maybe two.** A copying read of a builder
  into an array, and a copy of a builder.

### OW11.6 · For Gilbert

1. **The borrow rule as §OW11.3 sets it out**: borrows are second-class,
   inferred, and may be read and handed to what only looks; closures that only
   read may go to a parameter that does not escape; functions may answer a
   borrow of a parameter. *Leaning: yes.* It accepts every F5 site with
   one `core` function added, and needs no syntax.
2. **Whether an exposed function's escaping parameters are written.**
   D805 and D920 write a contract in the exposed signature. Escaping is
   different in two ways: 222 of the 506 parameters escape, mostly in
   `Task`-, `Decoder`- and `Parser`-shaped APIs that never see a builder, so
   a word (Swift's `@escaping`) would be written about 220 times across the
   code there is to tell callers something only a closure capturing a
   builder cares about; and it is read off the body exactly, never guessed.
   *Leaning: inferred and not written; recorded in the package's interface,
   printed by `geng docs`, and compared by `geng package diff`, where a
   parameter that starts to escape is MAJOR and one that stops is MINOR.*
3. **Whether a borrowed result is written.** *Leaning: the same as 2.* The
   functions that answer one are element readers, whose borrow only exists
   at an affine element type, and writing it on `Array.get` would explain to
   every reader a case almost none of them meet. The documentation prints
   it, and `diff` holds it.
4. **The copying read.** `Builder.toArray` stays the consuming freeze that
   costs nothing. The copy needs a name: `Builder.copyToArray`, or
   `Builder.slice` with `Array.slice`'s arguments (which puritty's
   scrolled-off line wants anyway, the row's first `extent` cells), and
   `Builder.copy` for a builder. *Leaning: `Builder.slice` and
   `Builder.copy`.*
5. **`Array.sortWith` at an affine element type** is refused under F2's bound
   (its merge sort keeps an element in two places), rather than `core` being
   given a sort that moves. *Leaning: refused, until a program wants to sort
   builders.*

**Next** (after Gilbert's answers): §OW8's two open rules, now with the
second partly answered (a generic function duplicates a type parameter when
it keeps a value of it twice, a borrowed one included); then the checker's
own design, where it lives (§OW6.3), and the first piece to build.

## OW12 · Gilbert's answers to §OW11 (2026-10-25)

Gilbert took §OW11.6's leanings.

- **D928 · The borrow rule.** A borrow is second-class, as §OW11.3 sets it
  out: an affine parameter that only looks (D920's default), an element read
  out of a container that still holds it, or a closure that only reads what
  it captures. It may be read any number of times and handed to what only
  looks; it may not be moved, stored, or captured by a closure that escapes;
  and what it borrows from may not be moved while it is still used. `core`'s
  `Builder.update`, `swap` and `moveWithin` are written below the rule and
  held by their tests, as a primitive is.
- **D929 · Whether a function parameter escapes is inferred and never
  written.** Read off the body exactly, recorded in the package's
  interface, printed by `geng docs`, and compared by `geng package diff`: a
  parameter that starts to escape is MAJOR, one that stops is MINOR. A
  primitive's callbacks are read from its declaration. Unlike D805's
  refinements and D920's `taken`, nothing is written, since about 220 of
  the 506 parameters there are escape in APIs that never see a builder,
  and the only caller who learns anything from it is a closure that reads
  one, which the error tells.
- **D930 · Whether a function answers a borrow of a parameter is inferred
  and never written**, the same way: in the interface, in the docs, and in
  `diff`, where a result that becomes a borrow is MAJOR and one that stops
  being one is MINOR. The functions that answer one are element readers
  (`Array.get`, `first`, `findFirst`, `Builder.get`) whose borrow only exists
  at an affine element type, and helpers like puritty's `rowAt`.
- **D931 · `core` gains `Builder.slice` and `Builder.copy`**, each of which
  only looks at its builder. `slice : Int -> Int -> Builder a -> Array a`
  answers a fresh array of the elements between two indexes, with
  `Array.slice`'s arguments; `copy : Builder a -> Builder a` answers a second
  builder with its own buffer. Each is O(n). `Builder.toArray` stays the
  freeze that takes the builder and costs nothing.
- **D932 · `Array.sortWith` and the sorts built on it are refused at an
  affine element type**, under F2's bound, since the merge sort keeps an
  element in two places (§OW11.4), rather than `core` being given a sort
  that moves. To revisit when a program wants to sort builders.

**Next**: D931's two functions in `core`, which can be built now; then §OW8's
two open rules, the second now partly answered (a generic function
duplicates a type parameter when it keeps a value of it twice, a borrowed one
included); then the checker's own design.

## OW13 · D931 built: copying reads of a builder (2026-10-25)

`core`'s `Array.Builder` has `slice` and `copy` as §OW12 decided them:

```gren
slice : Int -> Int -> Builder a -> Array a
copy : Builder a -> Builder a
```

`slice` bounds its indexes as `Array.slice` and `fill` do (a negative one
counts back from the end, one past either end stops there) and answers `[]`
when the ends cross; `copy` answers a builder with a buffer of its own. Both
are one private loop, `copyRange`, which pushes the builder's elements from
one index up to another onto a fresh transient made with room for them, with
the transient's `get` and `push`. So there is no new primitive, they are the
same on every target, and neither writes the builder it reads, which is what
D928 needs of a function given a borrow.

**The indexes are proved.** `copyRange`'s `get` is `tr_get`, refined to an
index inside the transient. Its signature says `0 <= i` and
`to <= T.length b`, and the checker infers the loop's invariant
`0 <= i && to <= length b && i <= to` from it and from the two callers; the
eleven goals `slice`, `copy` and `copyRange` raise are proved, and
`corpus/refine/core/expected.txt` holds them. Changed to pass one past the
end, `copy` is refuted by the `refine` gate, with a builder of length 0 as
the counterexample.

**Tests.** Ten in `Test.ArrayBuilder`: `slice` at plain, negative,
past-both-ends and crossed indexes, of an empty builder, of a builder then
written, and of a row of a builder of rows; `copy`, of an empty builder, and
a copy and its original written apart. The fuzz of every builder of a chain
of writes gains a `copy` and a `slice` made a builder again, against
`Array.slice`. Core's suite is 971 on JavaScript, the BEAM and natively.

**What it costs, measured** with `bench/builder-runs`, the three probes added
there (a million calls, three runs, ns an element): a row of 160 that stays
a builder, read out with `slice` (158 or 159 cells, by the loop's index, so
the call is not hoisted) or copied whole with `copy`, and, for what a
copying primitive would cost, `Array.flatten` of the row and one element
more, a primitive that allocates once. `Array.slice` is no measure here: on
a long array it answers a view, and copies nothing.

| | natively | node |
|---|---:|---:|
| `Builder.slice` | 2.33–2.35 | 5.29–5.46 |
| `Builder.copy` | 2.31–2.38 | 4.07–4.08 |
| a primitive copy (`Array.flatten`) | 0.29 | 2.19–2.25 |

A copy of a 160-cell row is about 370 ns natively and 650 ns on node. A
`tr_slice` primitive would save about 2 ns an element natively, 330 ns a row,
and 2–3 ns an element on node. puritty's use is a scrolled-off line, one row a
line scrolled, so it is not built; if a program copies builders in a loop
that matters, the primitive is the step (`open-items.md`). The BEAM is not
measured: there a builder is a persistent tree, and each loop step is a
`get` and a `push`, O(log n), so a copy is O(n log n), as the
documentation says.

`docs/user/affine.md` lists the copying reads as built.

**Next**: §OW8's two open rules, the second partly answered (a generic
function duplicates a type parameter when it keeps a value of it twice, a
borrowed one included); then the checker's own design.

## OW14 · §OW8's two open rules, measured (2026-10-25)

§OW8 left two rules open: whether a field that is not affine may be read
after its record was moved, and how a type parameter says generic code may
not duplicate it. This section measures both with the census
(`bench/own/census.py --open`, `GENG_OWN_OPEN=1`, on top of the borrow rule)
and proposes an answer to each, with what the measurements turned up on the
way. Nothing in the compiler is built.

**The census, extended.** Each affine record gets, at each level, one more
place, `$plain`, for its fields that are not affine: moving the record whole
consumes it, and reading such a field reads it, so a read after the move is
a `plain-after`, which changes no summary and no other verdict. And a `G`
line for every polymorphic definition names the type parameters the census
already found it may keep a value of twice, which it had computed (§OW4.1)
and not written. `known/` gains four shapes, each with its answer: a title
read after its report was moved (`plain-after`), read before (proved), read
after only the lines were moved (proved, as Rust allows), and a nested
record moved whole, beside a plain field of the outer one (`plain-after` on
the inner only); `known/expected-open.tsv` holds them with `pair`'s `G`
line, and `known` and `known --borrow` are unchanged. `census.patch` now
carries its hook into `Core.Pass` and `gren.cabal`, which it lacked: it held
the module alone.

### OW14.1 · A plain field after its record was moved

**Measured.** In everything the census builds, **two** sites read a plain
field of a record after moving it, both in puritty's probe:

- `feed` (`Hot:564`): `csi bytes n 0 { t | ps = 0, params = [] } t.params
  t.cur t.priv`, the update consuming `t` before the three fields are read
  as arguments after it;
- `eraseDisplay` (`Hot:1179`, `1185`): `line = eraseLine how t`, then `t.y`
  in a branch (the same function's shape-6 `twice`, §OW4.2).

**What others do.** Rust refuses any use of a value after it is moved whole,
a field included (E0382), and allows the other fields
after one field is moved out. Swift refuses any use after a `consume`, and
since SE-0429 allows a noncopyable field to be consumed out of a struct
with the rest still usable.

**Proposed: allowed.** Rust refuses because a moved value's memory belongs
to its new owner, which may drop it or reuse it. Neither holds here. D921
makes a record affine through its fields, so moving a record moves its
affine fields, and those are all that are written in place; a plain field
is a persistent value that nothing writes, and the record the caller still
names holds the same one. The collector keeps the record alive while a
field of it is read, and reusing a record's allocation for an update stays
what D922 makes it, the compiler's choice by liveness, which a later read
already rules out. So the rule stays the census's: each affine field is a
place, and only those places are moved. The same holds for an `@affine`
custom type's constructor fields when a pattern binds only the plain ones.
§OW8's draft error, which reads `report.title` after `report` was moved,
would then be accepted, and its example becomes an affine field read.

**Found on the way: a record's fields are evaluated by name.** Core keeps a
record literal's fields in name order (`core-golden`'s
`probe/record-field-order` pins it), and the backends evaluate them in that
order: `{ zebra = Debug.log "zebra" …, apple = Debug.log "apple" … }` logs
`apple` first, natively and on node. So in `{ t = report.title, r = render
report }` the move comes first, and the census's known shape had to be
written `{ a = …, b = … }` to read before it. For a plain field that does
not matter under the proposal; for an affine one it decides whether a read
sees a builder before or after a write in place. A checker that follows the
real order accepts `{ a = Builder.length b, z = Builder.pushLast 1 b }` and
refuses `{ z = Builder.length b, a = Builder.pushLast 1 b }`, the same
record with its fields renamed.
The shape is a natural one: `user/affine.md`'s own example of
`Builder.copy`, `variants`, `{ a = Builder.pushLast 1 (Builder.copy b), b =
Builder.pushLast 2 b }`, reads `b` in one field and moves it in the other,
and is accepted only because `a` sorts before `b`. Two ways to make the
rule not depend on names:

- **Evaluate a record's fields as written.** Lowering binds each field's
  value in source order before it builds the record, and the checker
  follows that order. `variants` is accepted as
  written, under any names. It is a change to lowering, whose cost is not
  measured, and two things a pure program can see change with it:
  `Debug.log`'s order, and which of two fields that crash crashes first.
- **Refuse a read and a move of one affine place in two fields of one
  record**, whichever is first, with an error that says to bind the read
  with a `let`. The language stays as it is, and `variants` needs the `let`.

**Proposed: the first**, since it makes the order the reader sees the order
that runs. How often code has the shape is not measured: the census follows
the order, and reports only the move-then-read half, of which there is none
outside the tests.

### OW14.2 · Generic code that keeps a value twice

**Measured.** Of 952 polymorphic definitions outside the test programs, the
census marks 269 as keeping a value of a type parameter twice; `core` 104
of 394. **No program instantiates any of them at an affine type**: after
D927 there is no `generic-many` anywhere.

Read one by one, `core`'s 104 are:

| | n | what | a checker |
|---|---:|---|---|
| kept by something that runs again | 55 | `String.Parser`'s and `Json.Decode`'s `succeed`, `oneOf`, `loop` and their kin, `Bytes.Decode.succeed`, `Random.constant`, `uniform`, `weighted`, `getByWeight`, `Json.Value.foldHost` (its `null` answered at every null); `Array.intersperse`; `sortWith` and its merge (D932) | refuses at an affine type: each is a real second owner |
| copies elements out of a container it only looks at | 8 | `Array.keepIf`, `indexedKeepIf`, `partition` and their helpers; `Json.Value.dedupe`, `members` | refuses: the caller still holds the input, and the output holds the same elements |
| hands an element to a callback, and keeps it | 17 | `Array`'s, `Set`'s and `Dict`'s `all`, `any`, `findFirst`, `findLast`; `Dict.map`'s key; `Maybe.keepIf`; `Result.firstOk` | accepts, if the callback is given a borrow (below) |
| splits a container it takes into disjoint parts | 7 | `Array.remove`, `removeMany`, `insertMany`, `setMany`, `splice`, `popLast`; `Task.sequence` | cannot see that the parts are disjoint |
| a callback that runs once | 3 | `Task.finally`, `Task.Context.with`, `Random.generate` | F4's `once` |
| the census's limit | 14 | `Dict`'s rebalancing (`balance`, `moveRedLeft`, `removeMin` and their `T` twins, `getMin`, `compareSizes`), `Json.Value.take` | the census reads a `when` as moving its scrutinee in every arm, and an arm that does not match took nothing |

And it **misses five**, each a real second owner: `Array.repeat` and
`Builder.fill`, through `tr_fill`, which the census reads as using its value
once and which stores it n times; and D931's `Builder.copy`, `slice` and
their `copyRange`, which push an element read out of a builder that still
holds it (`borrow-escapes` there, which the census does not count as
duplicating). So a copy of a builder of builders would share its rows, and
D931's two functions are refused at an affine element type, as `sortWith`
is (D932). A checker reads a primitive's duplication from the primitive's
declaration, as D929 has it read a primitive's callbacks.

Outside `core` the 165 are the same kinds: decoders, parsers, fuzzers and
generators (`Toml.Decode`, `Protobuf.Decode`, `Fuzz`, `Argparse.Parser`,
`Url.Parser`) that keep a value in something that runs again, and
`Task`-shaped APIs (`FileSystem.FileHandle`, `HttpClient`, `Stream`) whose
callbacks run once.

**Proposed: inferred and never written, as D929 and D930.** Whether a
function may keep a value of each type parameter twice is read off its body
to a fixed point, as the census does it, recorded in the package's
interface, printed by `geng docs`, and compared by `geng package diff`, a
parameter that starts to be duplicated MAJOR (`user/affine.md` already lists
it) and one that stops MINOR. The refusal is at the use that instantiates it
at an affine type, and names the line in the callee where the value is kept
the second time. Written instead, as Rust's `T: Clone` or Swift's
`~Copyable` on a generic parameter, it would be about 270 marks on
signatures no program hands a builder, or 680 the other way round.

**Three things a checker has to settle that the census could not:**

1. **A callback's parameter.** When a generic function hands a value to a
   callback and keeps it too (`if fn value then T.push acc value`), the
   callback is given a borrow: the lambda the caller writes is checked to
   only look, and the error, if it does not, names the function that keeps
   the value. This is D928's rule applied to a lambda's own parameter, and
   takes the 17 above.
2. **Disjoint parts.** `Array.remove` slices its array twice, and each
   element lands in one of the two; the rule sees the array used twice.
   **Proposed:** refused at an affine element type until a program wants
   one, as D932 does for `sortWith`; written below the rule then, as
   `Builder.update` is (D928). The code there is holds builders in
   `Builder`s, not `Array`s, and consumes a container's element only
   through `Builder.update`, `swap`, or a pattern (`Result.map
   Builder.toArray` in `gren-format-lib`).
3. **A class method.** A method's modes cannot be read off a body, since
   another instance may be written later. Today every instance is derived
   (D10), and the four open classes only look (`eq`, `compare`, `inspect`)
   or take both arguments (`append`). **Proposed:** the class declaration
   says it, as D920's `taken` would in any signature, and an instance is
   checked against it once D10 opens instances to users.

### OW14.3 · For Gilbert

Each is explained at length, with background, the measurements and
examples, in `m4-own-questions.md`.

1. **A plain field read after its record was moved** is allowed: only the
   affine fields are moved (§OW14.1). *Leaning: yes.* Two sites in all the
   code there is, and refusing them buys nothing at run time.
2. **A record's fields are evaluated as written**, not by name, so that a
   read and a move of one builder in two fields are judged in the order the
   reader sees. *Leaning: yes*, over refusing the two in either order,
   which would refuse the guide's own `variants`; either way the rule
   stops depending on what the fields are called.
3. **Whether generic code duplicates a type parameter is inferred and not
   written**, in the interface, the docs and `diff` (§OW14.2). *Leaning:
   yes*, as D929 and D930.
4. **A callback given a value the function also keeps is given a borrow.**
   *Leaning: yes.*
5. **Functions that split a container they take into disjoint parts**
   (`Array.remove`, `splice`, `popLast`) are refused at an affine element
   type until a program wants one, then written below the rule. *Leaning:
   yes*, as D932. Those that copy elements out of a container that keeps
   them (`keepIf`, `repeat`, `Builder.copy`) are real second owners, which
   D924's bound refuses with no question to answer.

**Next** (after Gilbert's answers): the checker's own design, where it
lives (§OW6.3), and the first piece to build; the user's guide changes
with each answer.

## OW15 · Gilbert's answers to §OW14 (2026-10-25)

Gilbert took §OW14.3's five leanings, each as `m4-own-questions.md` sets it
out.

- **D933 · A plain field may be read after its record was moved.** A move
  takes a record's affine fields; its plain fields stay readable, since
  sharing them costs nothing at run time (§OW14.1, Q1's A). puritty's two
  sites are accepted as written, and the guide's draft error reads an affine
  field after the move instead of `report.title`. The one-line rule is "a
  move takes the builders out of a record", not Rust's "a moved value is
  gone": Rust refuses the read to protect memory, which Geng's shared plain
  values do not need.
- **D934 · A record's fields are evaluated in the order they are written**,
  not by name (Q2's A). Lowering orders a record expression's fields by
  their source region, which the canonical AST already keeps in each key,
  and binds each value in that order before building the record; the
  checker follows the same order, so no rule depends on what a field is
  called, and the guide's `variants` is accepted under any names. It is a
  compiler change, not yet built or measured, and a difference from
  upstream Gren that only a program logging or crashing in two fields of
  one record can see (`Debug.log`'s order, which crash comes first).
- **D935 · Whether generic code duplicates a type parameter is inferred and
  never written** (Q3's A), as D929 and D930: read off each body to a fixed
  point, recorded in the package's interface, printed by `geng docs`, and
  compared by `geng package diff`, where a type parameter that starts being
  duplicated is MAJOR and one that stops is MINOR. The refusal is at the
  call that passes an affine value, and points into the callee. No
  signature in `core` or elsewhere gains a mark.
- **D936 · A callback is given a borrow when the function keeps the value or
  uses it again, and the value when the function hands it over and never
  touches it again** (Q4), read off the generic function's body and never
  written: D928's borrow rule applied to a lambda's own parameter. So
  `Array.findFirst` and `any` take a callback that only looks, and
  `Maybe.map Builder.toArray` and `Result.map Builder.toArray` consume their
  contents. This removes §OW14.2's 17 callback cases from what D935 marks.
- **D937 · Functions that split a container they take into disjoint parts
  are refused at an affine element type** until a program wants one (Q5's
  A), as D932 did for `sortWith`: `Array.remove`, `removeMany`,
  `insertMany`, `setMany`, `splice`, `popLast` and `Task.sequence`. The
  error points at a `Builder` and `Builder.moveWithin`. **Gilbert expects
  that Q5's B will be needed eventually**, the seven written below the rule
  as `Builder.update` is (each declared to hand each element on once, the
  checker trusting it and their tests holding it), and asks that it be
  weighed before the public release if no program has asked for it by then,
  so that the first users do not meet the refusal. The register carries it
  under M7. Functions that copy out of a container the caller keeps
  (`keepIf`, `partition`, `repeat`, `Builder.copy`) are second owners under
  D924's bound, and were never in question.

With these, §OW8's open rules are decided. F4's `once` is still to be
designed in detail.

**Next**: the checker's own design: where in the compiler it runs
(§OW6.3), how it reads Core, and the first piece to build. D934's field
order is a separate compiler change, which can be built before the checker
and measured on its own.

## OW16 · The checker's design: where it runs, what it reads, what it costs (2026-10-25)

§OW15 closed the rules. This section is the checker that holds a program to
them: what it decides, what Core gives it, where it runs and what that costs
on every build, and the pieces in the order they would be built. Nothing is
built. The fork is at `4afee030`, `core` at `7ee6bdf`; the census binary is
`bench/own/census/geng-census-open`, built from `census.patch` against it.

### OW16.1 · What the checker decides

For each definition, two things: a **verdict**, the violations of §OW4.1's
rule as D920–D937 amend it, each with its spans; and **facts**, which the
callers' checks read and which are the package's interface:

| fact | of | decided by |
|---|---|---|
| looks, moved, or used more than once | each parameter | D920, §OW4.1's summaries |
| escapes | each function parameter | D929 |
| answers a borrow of | each parameter, by field path | D930 |
| may keep a value of it twice | each type parameter | D935 |
| given a borrow, or the value | each callback's argument | D936 |
| runs at most once | each callback | D924's F4, not designed |
| affine | each type | D921: `@affine` on a custom type, a record by its fields |

A written signature is held to its facts: an affine parameter marked `taken`
must be moved somewhere, one unmarked must only be looked at, and `taken` on
a type that is not affine is an error (D920). A definition with no
signature, a local one or a top-level one, has its facts inferred and
nothing to hold them to. The other facts are never written (D929, D930,
D935, D936); they go where D854's refinements go, into `geng docs` and the
comparison `geng package diff` makes.

### OW16.2 · What Core gives it

Read off the fork, with the places:

- **A type and a span on every expression and every binder** (`Core/AST.hs`
  540–545, 606–611): lambda parameters, `let`s, `letrec`s, case binders and
  top-level definitions. Both go over the wire (`Core/Wire/Encode.hs`
  837–841, 893–897) and `packages/core-wire` reads them
  (`Geng/Core.geng` 346–350, 394–398). This is what the census reads, and
  what it needs: affinity is a walk of a binder's type over the program's
  data declarations, and a generic use's instantiation is the global's
  declared type matched against the use's (§OW4.1), since lowering puts no
  type application in Core.
- **A record's fields in alphabetical order** (`Core/Lower/Expression.hs`
  702–709; `ERecord` is documented so, `Core/AST.hs` 105–109). The
  canonical AST keeps each field's region in its key, and lowering drops it.
  JavaScript evaluates an object literal in Core's order, and C in the record
  layout's, alphabetical too. D934 is a change to that one function: bind
  each field's value in source order with a `let`, then build the record
  from the names. The checker then reads the order a program runs in with
  nothing of its own.
- **No ownership marks yet.** `taken` sits in a refinement's binder position
  (D920) and `@affine` on a type (D921). Refinements travel from
  `Parse/Type.hs`'s `namedType` through the canonical `Signature` into
  `_moduleSignatures`, wire field 18; the nearest model for `@affine` is
  `@derive`, an attribute on a type declaration (`Parse/Declaration.hs`
  117–155, `AST/Source.hs` 321). Either needs both parsers (D86), as any
  syntax change does.
- **Each module's Core cached on disk.** An application's module is written
  as `.grenc` beside its `.greni` (`builder/src/Build.hs` 787–815); a
  dependency's Core is in the package's artifact, keyed by its fingerprint
  (D101, `Gren/Details.hs` 516–540), and re-lowered only on a miss. What runs
  on every build is `Pass.run` over the whole program (`Generate.hs`
  551–554), where the census sits.

So D797's condition holds for this checker as it did for refinements: Core
as lowered carries what the checker reads, and only the marks are new.

### OW16.3 · Where it runs

Three places, each measured or costed:

**A · A Haskell pass over the whole program, where the census is.**
`census.patch` is that pass. Measured today, warm, on the compiler's own
CLI (`node app make Main`, the fork's `src/`, §RF36's 210 modules, whose
7,184 top-level functions the census summarizes): 2.31–2.38 s with the census off, 17.7–18.4 s with it on,
whether or not the borrow and open rules are on. A census binary that logs
its fixed point shows 8 rounds before the summaries stop changing; Haskell's
laziness spreads the work, but about a quarter of the added time is in the
rounds and the rest is the report it writes. On `known/`'s small program,
built natively, it adds 0.23 s to 3.43 s. Whatever the split, a pass over
every module of the program on every build is wrong for a large one, and
the port to a Geng front end (D761, D797) rewrites it.

**B · Geng over Core, the whole program on every build, through
refinement's held run** (D833, D876). The decode alone is §RF36.2's
measure: 0.37 s for a small program's 79 modules and 1.34 s for the CLI's
210, most of it `core`'s and the dependencies'. Every program that names a
builder, and through `core` every program, would pay it, where a refined
build pays only when it owes a goal (§RF36.1).

**C · Geng over Core, a module at a time, with each module's facts
cached** (proposed). There are no import cycles, so a module's facts depend
only on its own Core and its imports' facts, and within a module the
definitions are taken a strongly connected component at a time, each
component to its fixed point, where the census iterates the whole program.
The facts and the verdict of a module are kept keyed by its Core's bytes,
its imports' facts and the checker's version: D860's (b), registered for
refinements, built here because every build needs it. A build checks the
modules without a record, which after a first build is the modules just
edited and those whose imports' facts changed; a dependency is checked on
this machine when it is first built and not again, which is D860's
correctness with (b)'s cost. The checker is Geng, as the refinement checker
and the backends are, so it carries over to a Geng front end unchanged and
leaves the Haskell compiler a valid oracle for the port (D797).

What C needs measured before it is promised:

| | measured | not measured |
|---|---|---|
| modules a build walks | after a first build, the edited ones and their dependents whose imports' facts moved | how often a fact moves on an edit |
| where builders are | outside the compiler, 24 modules import a builder or transient module: `core` 10 of 54, `gren-format-lib` 12 of 36, `gren-bignum` 1 of 2, `gren-diff` 1 of 1; the compiler's `src/` none | how many more hold one through a type |
| a cold build | the decode, as B's, once a machine | the walk, in Geng, per definition |

A module with no affine type in any binder still has facts, since D935 and
D936 are about type parameters, so every module is walked once; only the
violation search can skip one.

**Why not the Haskell type checker.** Affinity follows from types the type
checker has, and Rust's and Swift's checks run after type checking for the
same reason the census does: the rule is about paths through the code,
which Core makes plain (a `when` is a case, `&&` is a case on `Bool`, a
`let` is strict) and the canonical AST does not. D797 put refinements over
Core for this reason too.

### OW16.4 · Errors

The checker's errors are `OWNERSHIP` errors in the refinement errors' form
(D811), with excerpts from the source the CLI sent the binary (D840); a
dependency's says whose it is (D861). The spans come from Core, which has
one on every node. The drafts in `user/affine.md` are their shape.

### OW16.5 · What it pays for: the runtime

The checker is there so that a builder can be a buffer written in place with
no record of what each write replaced. That is a change to the runtime after
the checker refuses, not before:

- **Natively and on JavaScript, D903's handle goes**: no owner, passed and
  frozen states, no record, no links. A write writes the buffer and answers
  the same handle, which is §UQ3's mode, 1.1–2.1× faster on puritty's
  probe. `accept/builder-stale` and `builder-runs` become reject cases and
  tests of `Builder.copy`.
- **D916 first.** Writing pointers in place into an old buffer with no copy
  rule took `bottom_small_region` from 247 ms to 7.4 s (§UQ5); the barrier
  must merge remembered slots before D903's copy once a collection goes.
- **The BEAM is unchanged**: a builder stays a persistent tree there, correct
  whatever the checker says (§OW6.3).
- **D913's pass is not built for builders** (D926, §OW6.5), and its analysis
  is decided for the persistent types afterwards.

Until then a program the checker accepts runs as it does today, and one it
refuses is refused on every target, the BEAM included, since the language
is one.

### OW16.6 · The pieces, in order

1. **D934, fields evaluated as written.** One function in lowering, and
   independent of the rest; it moves Core wherever a record literal's fields
   are not already in alphabetical order, which core-golden and the wire
   reports will count. `run.py` holds every target to the same output, and a
   corpus case logging from two fields says the order.
2. **The marks.** `taken` in the binder position and `@affine` on a type,
   both parsers, into Core and into `geng docs`. Nothing checked yet.
   `core`'s functions written below the rule need no mark (below).
3. **The checker, as a report.** `packages/own`, over `packages/core-wire`,
   a module at a time with its facts (C), run on every build through the
   held run but refusing nothing, writing the census's lines. It is held to
   `known/`'s three expected files, and to the census's counts over
   everything `census.py` builds, each difference explained. F4's `once` is
   designed here, against what the report says needs it (`Task.andThen`,
   `update`'s function).
4. **The cache** (C's record), measured on the CLI cold, warm and after an
   edit.
5. **The refusal**, with the errors, a gate of its own as `refine.py` is
   (`corpus/own/`, each case's errors pinned), and the reject cases.
   puritty's and `gren-format-lib`'s remaining violations (§OW10's 44, §OW11's
   41) are rewritten first, as §OW6.4 lists, so that nothing the gates build
   is refused.
6. **The facts in `geng docs` and `geng package diff`**, D929, D930, D935
   and D936's MAJOR and MINOR, as D854 compares refinements.
7. **The runtime** (§OW16.5): D916, then D903's handle out natively and on
   node.

The census stays until 3 matches it, and goes with 5.

### OW16.7 · For Gilbert

1. **The checker is Geng over Core as lowered, a module at a time, each
   module's facts and verdict kept by its Core, its imports' facts and the
   checker's version, through refinement's held run (C).** *Leaning: yes.*
   It is D797's argument for refinements, and the only one of the three
   whose cost does not grow with the whole program on every build: A costs
   the CLI 15 s and is rewritten at the port, B decodes every module every
   time.
2. **The order above, with D934 first.** *Leaning: yes.* It is small, it
   changes what every target does, and the checker's design assumes it.

**`core`'s functions written below the rule are a list in the checker,
not a mark.** `Builder.update`, `swap` and `moveWithin` (D928) are refused
by the rule and safe: each takes an element out while the builder still
holds its slot, and writes the slot before anything reads it. The checker
takes their signatures as written and does not check their bodies; their
tests hold them, as a primitive's do. An attribute would show the trust in
the source, but it is syntax in both parsers (D86) for three functions in
one module of `core`, which nothing outside `core` may use, and a comment on
each shows a reader the same. A list by name is what the census does, and
what the specializer's twins table does for `Dict`'s (`Core/Pass/
Specialize.hs`). Primitives instead would put the same code below the rule
in C, JavaScript and Erlang. A mark is designed if a user's code needs the
trust, as an `@extern` buffer in C might (§OW6.6).

**Next** (after the answers): D934.

## OW17 · Gilbert's answers to §OW16 (2026-10-25)

Gilbert took both of §OW16.7's leanings, and the third question it first
asked, an attribute for `core`'s functions written below the rule, was
withdrawn in favour of a list.

- **D938 · The checker is Geng over Core as lowered, a module at a time,**
  each module's facts and verdict kept by its Core's bytes, its imports'
  facts and the checker's version, run through refinement's held run
  (§OW16.3's C). A dependency is checked on this machine when it is first
  built.
- **D939 · `core`'s functions written below the rule are named in the
  checker**, `Builder.update`, `swap` and `moveWithin` (D928), with a
  comment on each in `Array/Builder.geng` saying so. No attribute: the
  trust is three functions in one module that only `core` may have.
- **D940 · The pieces are built in §OW16.6's order**, D934's field order
  first.

**Next**: D934, record fields evaluated in the order they are written.

## OW18 · A `let`'s bindings run in name order too (2026-10-25)

Starting D934, its premise was checked: that with a record's fields in
written order, no ownership rule depends on a name. It does not hold for a
`let`. C14 (D79) orders a `let` run's independent bindings by the least
name, and a temporary corpus case logging from two `let` bindings written
`zebra` then `apple` printed `apple` first on node, natively and on the BEAM,
where stock Gren 0.6.6 prints `zebra` first; records are in name order on all
four, stock Gren's included. The census refuses a read of a builder in a
binding `n` and its push in a binding `b2`, and accepts the same code with
the push called `pushed`; nesting the second `let` inside the first is
merged into the same run and refused the same way. Every one prints the
right answer today, under D903.

One question for Gilbert, explained with the examples in
`m4-own-let-order.md`: whether a `let` run's ready bindings go in written
order, C14's tie-break changed for `let` runs only and built with D934.
*Leaning: yes.* Modules' and the program's order keep the least name.

## OW19 · Gilbert's answer to §OW18 (2026-10-25)

Gilbert took the leaning, `m4-own-let-order.md`'s A.

- **D941 · A `let` run's ready bindings go in the order they are
  written.** C14's (D79) tie-break changes for `let` runs only:
  dependencies first, as now, and where several bindings are ready, the one
  written first goes first. A module's definitions and a linked program's
  bindings keep the least name. A `let` run is all in one file and no two of
  its bindings share a position (D63), so the order is as reproducible as
  C14 asks. With D934, no rule the checker applies to a builder's reads and
  moves depends on a name, and `Debug.log` in a `let` comes out as written,
  as in stock Gren.

**Next**: D934 and D941, built together, one change to lowering and one
gate run.

## OW20 · D934 and D941 built (2026-10-25)

Both in lowering (`Core/Lower/Expression.hs`), with `core.md` C14 amended to
say them.

- **D941.** A `let` run's items are keyed by where they are written, then
  the least name, in place of the least name, then where; `Core.Order`
  takes the key as it is. A destructuring is ordered by where its pattern is
  written, and a nameless `_ =` is no longer a case of its own. A module's
  definitions and a linked program's bindings are as they were.
- **D934.** Where a record's fields that compute, those that are not a
  literal or a global, are written out of name order, each is bound first
  by a `let` of its own, in the order written, and the record is built from
  the binders; otherwise nothing changes. A binder is `$f` and the field,
  with `$` and the depth after it in a record that sits in another's field
  (`$fyak$1`), so no binder shadows another. The first build named them by
  row and column, and the `fmt` gate refused it: formatting a file moved
  its Core. An update's record is always a name, and is taken after its
  fields, as before, so `{ s | extent = Builder.pushLast 1 s.extent }` reads
  before it moves.
- **`FloatIn` takes a chain of `let`s as one run** (`m3-floatin.md`
  §FI13). D934's shape is N bindings read only by the record under them, and
  the pass asked of each whether the rest of the chain read it: `scaling`
  flagged `source/records`' `update` probe, fields `f0`…`f249` being out of
  name order, at 9.8 and 13.4 for each fourfold step of its passes' bytes
  and 10.4 and 13.7 natively (bound 6). After the change, 5.3 and 7.6, and
  5.0 and 7.2: not flagged, and above linear still, which is the register's
  now (`open-items.md`).

**Measured.** A new corpus case, `accept/evaluation-order-as-written`,
logs from a `let`, a dependency written before what it uses, a nested
`let`, a destructuring, a record literal, an update and a record in a field,
each written `zebra` before `apple`; every Geng target prints them as
written, and stock Gren, which runs records by name and a destructuring
after the binding beside it, is recorded in its `divergence.txt`.
`core-golden`: 33 of 78 dependency modules' Core moves, and 45 files of the
accept cases', 120 bindings of D934 among them in 25; the `let-order` and
`record-field-order` probes say the new rules, the second with a computed
literal, an update, a nested record and one already in order. Core over the
wire grows from 2,994,299 bytes to 3,035,696 over 301 modules, the new
case's among them. `refine`'s `core` case reports the same goals, six of them
a line earlier, in written order. All fifteen gates pass (fmt-fuzz not run: no
syntax changed).

**The census, with the new lowering** (`census.patch` over it, with
`GENG_OWN_BORROW=1` and `GENG_OWN_OPEN=1`): `m4-own-let-order.md`'s
`letRefused`, `nestedLet` and `recordRefused` are accepted, as A said, and
two functions written push first and read second are refused whatever their
names, `{ items = Builder.pushLast 1 b, size = Builder.length b }` and a
`let` of `pushed` then `n`. The second was accepted under name order. The
census's own known answers hold, plain, `--borrow` and `--open`.

**Next**: the checker's second piece, §OW16.6's marks.

## OW21 · The marks built (2026-10-25)

§OW16.6's second piece: `taken` before an argument's name (D920) and
`@affine` on a custom type (D921), read by both parsers (D86), carried into
Core, over the wire and into `geng docs`, and checked by nothing yet. Five
decisions were small enough to take in the building, and each is the
smallest that holds the design.

- **D942 · `taken` is a word only before a name in a signature,
  `(taken b : Builder a)`.** It is not reserved: `(taken : Int where 0 <=
  taken)` names an argument `taken`, as before, and `takenX` is a name. A
  moved name needs no predicate to read it: D821 refuses a name nothing
  reads because it would look as if it meant something, and a moved one
  does mean something. A moved name may have a predicate too, on the same
  name.
- **D943 · `taken` goes on an argument of a signature's own arrows and
  nowhere else**: top-level, a `let`'s, and a `@prim`'s annotation, which
  takes names already. On a result, on a callback's argument and in a type
  alias it is `MISPLACED TAKEN`: a result is the function's to give, a
  callback's arguments are D936's, inferred and never written, and an alias
  names no argument. Everywhere a name is already refused (a type's
  argument, a record's field, a variant, an annotation, an `@extern`'s
  annotation), `taken` is refused with it, as `MISPLACED REFINEMENT`.
- **D944 · `@affine` is a bare attribute on a custom type and nothing
  else.** A record is affine by its fields (D921), so `@affine` on a type
  alias has nothing to declare and both parsers refuse it, as `@derive` on
  one is refused. A declaration takes one attribute, as before, so a type
  cannot be both `@affine` and `@derive(…)` (register).
- **D945 · `core`'s two transients are `@affine`**, `Array.Transient`, which
  `Array.Builder.Builder` is, and `Bytes.Transient`, each with a comment
  saying why. No function of `core` is marked `taken` yet: which of its
  parameters a function takes is a fact the checker infers, and the third
  piece, the checker as a report, says which signatures need the mark and
  holds each written one to the body.
- **D946 · A signature whose names only say `taken` asks the refinement
  checker nothing**, so a module with no other refinement does not take a
  refined build's held run (`Generate.owing`); and `geng package diff`
  shows `taken` in the signatures it prints but compares neither mark,
  which is the sixth piece's (D929, D930, D935, D936 with it).

**Where each goes.**

| | the Haskell compiler | Core and the wire | Geng |
|---|---|---|---|
| `taken` | `Src.TNamed`'s first field, where it is written; `Can.Refinement._ref_taken`; `Canonicalize.Type.checkTaken` (D943), `checkRead` (D942) | `Named.taken`, field 5 of `Named` in `v7.proto` | `compiler-common`'s `TNamed.takenAt`; the formatter's `taken` leaf, a token with its own position as `where` has; `Geng.Core.Named.taken` |
| `@affine` | `Decl.Affine`, collected as `@inline` is into `Src.Module._affines` and `Can.Module._affines` | `DataDecl.affine`, field 6 of `DataDecl` | `compiler-common`'s `Union.affine`; the formatter's `@affine` line; `Geng.Core.DataDecl.affine` |

`Core.Pretty` writes `affine data` and `arg 1 moved b : …`, and docs.json
has `"taken": true` on a named entry and `"affine": true` on a type, each
only when it is so. Both fields are added to `v7` as every field since D95
has been, a `bool` the canonical profile leaves out when false, so no module
that writes neither mark changes a byte; `V7.geng` is regenerated from the
schema.

**Measured.**

- `accept/ownership-marks` writes `taken` with and without a predicate, in
  a top-level and a `let` signature, a moved custom value, an argument
  called `taken`, and an `@affine` type holding a builder, and prints the
  same on every Geng target, `geng-hs-wire` and `geng-hs-staged` (Core
  through the wire and the Geng reader) among them; stock is skipped
  (`ownership-marks`, as `refinement-syntax`). A `where True` stands in for
  the builder's length, since `Builder`'s length is not a measure a program
  may read (`m4-refine.md` §RF7.3 counted it; registered now), so D920's
  own `setLine` cannot be written yet.
- `reject/taken-misplaced` (a result, a callback's argument),
  `reject/taken-misplaced-alias` and `reject/affine-misplaced` (refused by
  both parsers) pin the errors.
- `core-golden`: of the dependency modules only `core.Array.Transient` and
  `core.Bytes.Transient` move, by the flag, in the pre-pass, post-pass and
  monomorphized sets (the last in each of `Array.Transient`'s 18 shapes);
  every accept case's own Core is unchanged but the new case's.
- `wire`: Core over the wire is 3,038,330 bytes over 302 modules, from
  3,035,696 over 301, the new case nearly all of it; `DataDecl`'s bytes
  grow from 1,349 to 1,359.
- A package's docs.json, built with `geng docs` from a scratch package
  exposing an `@affine` type and a function with a moved argument, carries
  both.
- `fmt`: the formatter's fixtures gain `Attributes/AffineAttribute` and
  `Refinements/TakenLayout`, a comment between `taken` and the name among
  them, and formatting moves no Core. The fuzzers draw both marks:
  `matrix-syntax.py` has `tyMoved`, `tyMovedRefined` and a `movedArgType`
  context, and `gen-random.py` draws `taken` and `@affine` from a stream of
  their own, so every seed still makes the module it made before.
- The fork's Haskell tests pass, 433 of them, `Core.Wire`'s round trip carrying
  a moved name and an affine type; and `bench/own/census.patch` still
  applies to the fork.

**The gates.** Fourteen of sixteen passed on the first run, fmt-fuzz
included, since the syntax changed. `suites`: `compiler-common`'s own tests
build its `Union` and `TNamed` records, which gained a field each; with them
and seven new tests of the marks it is 482 on node, the BEAM and natively,
from 475. `scaling` flagged two BEAM instruction counts,
`array-builder-hint`'s `string` series and one of `core-loops`; run alone
they flag different series from run to run, with a step of `inf`, and with
`core`'s two `@affine` lines stashed, the only change those probes can see,
three runs out of three flag the same series or more. The count does not
repeat on this host, which is the register's now; this change does not move
it.

**Next**: the third piece, the checker as a report (§OW16.6): `packages/own`
over `packages/core-wire`, a module at a time with its facts, through the
held run and refusing nothing, held to `known/`'s expected files and the
census's counts. It says which of `core`'s signatures need `taken` (D945).

## OW22 · The checker as a report (2026-10-25)

§OW16.6's third piece. `packages/own`'s `Geng.Own.Check` is the census
(`census.patch`'s `Core.Pass.OwnCensus`) written in Geng over
`packages/core-wire`'s Core, a module at a time with its facts (§OW16.3's C,
D938), run in a build's held run when asked and refusing nothing. Over the
same Core it writes the census's lines exactly, in all three of the census's
rule sets, on `known/` and on every program `census.py` builds. Under the rules
decided it also says which parameters each function takes, which is D945's
answer.

### OW22.1 · What was built

| where | what |
|---|---|
| `packages/own`, `Geng/Own/Check.geng` | the census's walk, function by function (`ex`, `occur`, `close`, `lambdaWith`, `app`, `prim`, `borrowSrc`, `escWalk`, `definition`), the facts of a module to their fixed point with its imports' given (`checkModule`), and a program's modules in order (`check`) |
| `packages/own/report` | `node app RULES DIR`: the checker over a directory of `.corepb` |
| fork, `Generate.hs` | `cutAt`: `GENG_OWN_REPORT` with a stage cuts every build, stages every module and holds |
| fork, `Terminal/Own.geng` | the report, appended to `GENG_OWN_REPORT`'s file in `GENG_OWN_RULES`'s rules, before the refinement check in `Terminal.Refine.build` |
| `bench/own/census.py` | `build --dump`: every build the census makes writes its Core under `dump/<program>/`, a directory a build; `compare`: the checker over each dump, held to the census's lines; `known --checker`: `known/` built by the fork with its report asked for |

Four decisions were taken in the building.

- **D948 · The report runs only when a build asks for it**, with
  `GENG_OWN_REPORT` naming a file, and not on every build as §OW16.6 put it.
  It reads every module, so a build that asks stages every module and
  decodes it, which is §OW16.3's B, 1.34 s on the CLI before the walk; the
  cache that makes C's cost (piece 4) is what lets every build pay for it.
  A build not asked is cut where it was and pays nothing. The lines are
  appended, since a suite builds more than once.
- **D949 · The checker carries the census's three rule sets**
  (`Check.census "plain" | "borrow" | "open"`, `GENG_OWN_RULES`), so that it is
  held to the census line for line until the census goes (§OW16.6), and
  **`Check.rules` is the rules decided**: D928's borrow rule, D933's plain
  field read after its record is moved (no `$plain` leaf, so no
  `plain-after`), D935's `G` lines, and the `M` lines below. D936, a
  callback given a borrow or the value as the function treats it, is not in
  it yet; the census has nothing to hold it to, and it changes which `G`
  lines there are (§OW14.2's 17 callbacks).
- **D950 · A program's modules are checked each after every module whose
  definitions it names**, read off `EGlobal`s, each module's facts to their
  fixed point with the earlier ones' given; and **every module's data types
  and top-level types are read first**, since they are declarations and not
  facts, and a type's affinity walks the declarations of every type it holds,
  which an import's import may declare. The census took the whole program to
  one fixed point; the facts are monotone, so the least fixed point is the
  same, and the comparison below found no line that differs. The cache's key
  (piece 4) is then a module's Core, its imports' facts, and the declarations
  its types reach.
- **D951 · An `M` line holds each top-level function's parameter to its
  signature's mark** (D920): for a parameter whose type is affine, or that is
  marked `taken`, its index and name, the mark, whether the body `takes` it
  (used once or more) or `looks` at it, and whether the two agree. It is
  written under `rules` only.

**What the port needed beyond the census.** The census reads `core`'s two
transients by name; the checker reads `DataDecl.affine` (D921), which
`core`'s two are (D945), and the lines are the same. A `Dict` key is a record
whose fields are named so that their derived order, alphabetical (classes.md
§2.2), is the census's `Map` order, name and then span, since which of two
findings is reported first follows it. And one change for speed: the census
walks a type's declarations to ask whether it holds an affine type, every
time, and a binder of the compiler's AST types walks the whole AST, which was
70% of the first port's time on the self-compile. `reaching` takes the data
types that can reach an affine one at all, whatever their arguments, once per
batch of declarations, and `holds` is false at once for a type that names
none of them (and, where type variables count, has none). That is exact: an
affine type `holds` finds is one a declaration reaches or an argument
brings. The self-compile's 89 modules went from 9.0 s to 1.67 s, the lines
the same.

### OW22.2 · Held to the census

`census.patch` built against the fork as it is (`480553e1`), and its known
answers hold: plain 16 lines, `--borrow` 12, `--open` 15, as expected. Then
each program's lines, census against checker, as sets over the same builds:

| rule set | programs | census | checker | only the census | only the checker |
|---|---|---|---|---|---|
| `known/`, plain | 1 | 823 | 823 | 0 | 0 |
| `known/`, `borrow` | 1 | 1,076 | 1,076 | 0 | 0 |
| `known/`, `open` | 1 | 1,498 | 1,498 | 0 | 0 |
| everything, plain | 39 | 44,830 | 44,830 | 0 | 0 |
| everything, `borrow` | 39 | 57,869 | 57,869 | 0 | 0 |
| everything, `open` | 39 | 80,756 | 80,756 | 0 | 0 |

"Everything" is `self`, `fmt`, puritty's probe and the 36 suites `census.py`
builds, each over the Core its builds dumped. No line differs, so the
census's counts are the checker's.

### OW22.3 · What the report says, under the rules decided

Each line once, over the same 39 programs: 127 `V`, 203 `W`, 3,667 `S`,
23 `R`, 1,083 `G`, 520 `E` and 159 `M`. The violations are the census's,
less the `plain-after` lines D933 accepts: in puritty (74), the `core`
suite's own tests (11 in each of its node and native builds),
`gren-format-lib` (17), `core` (12: ten `top-level`, two `borrow-escapes`) and
`test` (2).

**D945's answer: 66 parameters of 62 of `core`'s functions are taken and
not marked.** No function of `core` is marked yet (D945), so every affine
parameter the body takes is a `differs`, and the 11 it only looks at agree.
By module:

| module | functions | parameters taken |
|---|---|---|
| `Array` | 17 | `acc` of the twelve `…Help` loops and `pushAll`; `dst` of `mergeRuns`, `mergePass`, `sortPasses` and `src` of the last; `t` of `transientSetArray` and `transientToArray` |
| `Array.Builder` | 12 | `builder` of `append`, `pushLast`, `set`, `setMany`, `fill`, `copyWithin`, `swap`, `update`, `moveWithin`; `acc` of `copyRange`; `t` of `primSetArray`; `toArray`'s argument |
| `Array.Transient` | 5 | `t` of `push`, `set`, `fill`, `copyWithin`, `generate` |
| `Bytes`, `Bytes.Encode`, `Bytes.Transient` | 19 | the transient threaded through each encoder and decoder loop, `t` of the primitives' wrappers, `setU8`'s |
| `Json.Decode`, `Json.Value`, `Result`, `String`, `String.Parser.Advanced` | 9 | the accumulators `arrayHelp`, `pairsHelp`, `toArray`, `run` (`stack`, `elements`, `pairs`), `sequenceHelp`, `sequenceMapHelp`, `closeWord`, `indicesHelp`, `splitHelp`, `manyHelp` build |

Of the eleven that look, `Builder.get`, `length`, `slice`, `copy` and
`actualIndex`, `copyRange`'s `b`, `mergeRuns`' and `mergePass`'s `src`, and
the transients' `get` and `length`, none needs a mark. `Builder.toArray` is a
`@prim` whose annotation names no argument (`Builder a -> Array a`), as do
`Array.Transient.length` and `Bytes.Transient.length`, so marking `toArray`
means naming its argument first.

Outside `core`: 32 in `gren-format-lib`, 36 in puritty's probe, 3 each in
`os` and `protobuf`, one each in `core-wire` and `url`, and one in the `core`
suite's tests (in both builds), all `takes` and unmarked; and puritty's 4
that look.

**F4's `once`, against the report.** A closure that captures a builder and is
handed to a parameter that may call it more than once is `closure-many`, and
there are six in everything: five through `Array.foldl`, whose function does
run more than once, and one through `Task.andThen`, in puritty's `main`,
three places in one call. `once` would accept the last and nothing else, and
`Builder.update`'s function is below the rule (D939) and not refused. So the
report gives `once` one call to be designed against (§OW22.5).

### OW22.4 · What it costs

`node app` over a dump, warm, on this host: `known/`'s 61 modules, `core`'s
all among them, 0.77 s; the self-compile's 89 modules and 3.2 MB of Core,
1.66–1.69 s, of which decoding is about 0.5 s and the walk the rest, at
180 MB. Through the CLI, `known/`'s native build takes 3.47–3.50 s, and
4.18–4.21 s with `GENG_OWN_REPORT` set, three runs each. The census, in Haskell over the CLI's 210 modules, added 15 s to a
build (§OW16.3). Every program in the census's set, through `compare`, took
about 90 s for all three rule sets' dumps.

**The gates.** All fifteen pass on the first run, `fmt-fuzz` not run since no
syntax changed: a build not asked for the report is cut where it was, so
nothing a gate builds moves; `fmt`'s check 6 holds `packages/own`'s two
modules formatted. `census.py known --checker` holds the fork's own build,
its report asked for, to `known/`'s three expected files, and its `open`
report is the census's line for line.

### OW22.5 · For Gilbert

**F4's `once`: design it now, or when a program needs it?** *Leaning: when
one does, with the refusal (piece 5).* §OW16.6 had it designed in this piece
against what the report needs, and the report needs it at one call,
puritty's `Task.andThen` in `main`, which the refusal's rewrite of puritty
(§OW10's list) reaches anyway. Designed, it is an inferred fact as D929's
escapes are: a function parameter called at most once on every path and
never stored or handed on, read off the body, with the task primitives'
callbacks (`task_and_then`, `task_on_error`, `task_map`) declared once; a
closure handed to such a parameter is a use of what it captures, not a
`closure-many`. Nothing the report shows now would test it.

**Next**: the marks in `core` that the report asks for (D945, D951), the 66
parameters above, `Builder.toArray`'s argument named to take one; then D936
in the checker, since it changes the `G` facts the cache will hold; then the
cache (piece 4).

## OW23 · Gilbert's answer to §OW22.5, and `core`'s marks (2026-10-26)

Gilbert took §OW22.5's leaning.

- **D952 · F4's `once` is designed with the refusal (piece 5)**, not before:
  the report needs it at one call, puritty's `Task.andThen` in `main`,
  which the refusal's rewrite of puritty reaches anyway, and nothing the
  report shows now would test it. Its shape stays §OW22.5's: an inferred
  fact, a function parameter called at most once on every path and never
  stored or handed on, with the task primitives' callbacks declared once.

Then the marks the report asked for.

- **D953 · Every affine parameter a function of `core` takes is `taken`, and
  none it only looks at is**, as the report's `M` lines read them under the
  rules decided (D951). That is D945's deferral spent: 66 parameters of 62
  functions in eleven modules, §OW22.3's list, and the 11 that look are left
  as they are. `Builder.update`, `swap` and `moveWithin` are marked as well:
  D939 puts their bodies below the rule, not their signatures, and each does
  take its builder.

**How they are written.** A parameter the signature already named for a
refinement gains the word, `(taken acc : Transient b where T.length acc ==
index)`; one it did not is named with the body's own name,
`(taken builder : Builder a)`. `Builder.toArray` is a `@prim` whose
annotation named no argument, and is now `(taken builder : Builder a) ->
Array a`, as the transients' primitives name theirs. `String.closeWord`'s is
a record, `{ done : Builder String, current : String }`, affine because a
field is, and marked like the rest. `Json.Value.run`'s signature is one
arrow a line, and its three, `stack`, `elements` and `pairs`, are marked on
their own lines.

**What it moves.** Over `known/` under the rules decided, the report's 77
`M` lines for `core` all `agree`, where 66 `differed`, and no other line of
the report changes: nothing the checker infers reads a mark yet (D951).

**The refinement checker took them for refinements.** The first gates run
failed `refine`'s `core` case with 16 new lines, the loop invariants of
`Json.Decode`, `Json.Value`, `Result`, `String` and `String.Parser.Advanced`,
whose only named arguments are the new `taken` ones. Core carries a
signature for every function with a named argument, and `Check.owingDefs`
took any signature of a definition's own as one that owes a goal, where the
fork's `owes` (`Generate.hs`, D874) already asks for a predicate. D946 says a
moved-only signature owes nothing, so `owingDefs` now takes a signature only
when one of its names has a predicate. The oracle asks 9,085 questions with
`core`'s marks and without them.

**The gates.** Fifteen pass, `fmt-fuzz` not run since no syntax changed.
`core-golden` moves the eleven modules marked and nothing else, in its
three dependency files; `fmt`'s Core check, held to the same files, moved
with it. `wire`'s report grows by 1,368 bytes, the signatures' names.
`refine` passes once `owingDefs` is fixed, and the rest passed on the first
run.

**Next**: D936 in the checker, then the cache (piece 4).

## OW24 · D936 built: a callback lent what the function uses again (2026-10-26)

D936 in `packages/own`, under the rules decided only (`Options.lend`), so
the census's three rule sets are untouched: over all 39 programs the checker
still writes the census's 44,830, 57,869 and 80,756 lines, none differing,
and `known/` holds its three expected files from the census and from the
checker.

**Measured first.** §OW14.2's functions that hand an element to a callback
and keep it had their `G` line from one shape, all but one: a call of a
callback parameter consumed its argument, since a local function has no
summary, and the function then answered or stored the value too
(`findFirstHelp`'s `if fn value then Just { index = index, value = value }`,
`Dict.map`'s key). The one, `Maybe.keepIf`, is the census's limit
instead: a `when` that binds an affine value takes its scrutinee, and
`keepIf` answers `maybe` after matching it.

### OW24.1 · What was built

- **D954 · A function lends its callback an argument when the value is used
  again on the same path, and gives it otherwise; the fact is kept per
  callback parameter and argument, and printed as an `L` line.** A call of
  one of the definition's own function parameters hands each argument whose
  type may hold an affine value in a mode of its own: a borrow, a binder
  lent to the lambda the walk is in, or an element read out of a container
  that still holds it is lent at once; any other name is taken, as before,
  and marked. Where a binder's uses on one path come to two and one of them
  was such a mark, the definition is walked again with that argument lent.
  One extra walk, only of a definition that needs it, keeps "used again"
  to a path: `Array.foldl`'s accumulator is returned in one arm and handed
  to the step in the other, and is given. A callback parameter handed to a
  function that lends its own callback, by name or from inside a lambda that
  is itself lent, lends the same.
- **At the caller**, a lambda in a lent position is checked to only look at
  what it is lent: a take of it is `callback-keeps`, a violation at an affine
  type and, at a type variable of the caller, a value kept twice for D935.
  A global function handed there that takes the argument at an affine type
  is `callback-keeps` at the call.
- **D955 · `Builder.update`, `swap` and `moveWithin` lend their callbacks
  nothing**, with the rest of D939's trust: `update`'s body reads the
  element out of the builder before writing the slot back, which the walk
  sees as a lend, and the trust is that the callback is handed the element.
  The first measurement had puritty's probe refused at `Hot.written`, which
  hands its row writer to `Builder.update`.

`known/src/Lend.geng` is D936's shapes with known answers, each function's
comment saying what the checker must write: a finder that lends, a `map`
that gives, a callback handed on by name and from inside a lambda, a fold
that lends the element and gives the accumulator, a lambda that looks, one
that writes what it is lent, a function that takes passed where it is lent,
and a step that copies an element out (`G a`). `census.py known --checker
--rules` holds its lines to `known/expected-rules.tsv`, nine of them; the
census has no rule set to hold it to.

### OW24.2 · What it says

Over the same 39 programs, each line once, against the checker before:

| | before | after |
|---|---:|---:|
| `G` lines with a type parameter kept twice | 299 | 264 |
| `L` lines | 0 | 112 |
| `V` lines | 116 | 119 |

49 `G` lines change. **41 lose every variable they kept**: §OW14.2's
callback functions but `Maybe.keepIf`, with `findFirst`'s and `findLast`'s
helpers, and the functions built on the same shape (`Array.keepIf`,
`partition` and their helpers; the sort's merge passes, whose comparison is
lent both elements; `String.Parser.Advanced.many`; `Stream`'s custom
transformations; `gren-format-lib`'s `findIndexed` family and
`Formatter.Results`; `c-backend`'s `takeWhile` and `packed`;
`Protobuf.Decode.fixed`; `test`'s `findIndex` and `Queue.filter`). Two
lose one of two (`Json.Decode.oneOrMore` and its helper keep `value`).
**Six gain one**, each a lambda that stores a value out of an element a
fold or a map is only lent, so that the array and the result share it, a
second owner the census did not count because the element's escape was
exempt inside `foldl`'s body: `Dict.fromStringPairs` (`v`),
`Json.Decode.dict` (`a`), `Protobuf.Encode.repeated` (`a`),
`test`'s `AsciiTable.view` (`a`) and `collectPairs` (`a b`), and a parse
test's `run` (`p x`). None is instantiated at an affine type.

The three new `V` lines are `core`'s own Builder tests, each
`callback-keeps` through `Array.map`: twice `Array.map (\v -> Builder.toArray
v.builder) versions`, a test of stale versions that shares on purpose, and
once `Builder.toArray |> Array.map Builder.toArray` over a builder of rows.
The fourth moved line is `mergeRuns`' `borrow-escapes`, reported at its next
site since the comparison it had at the first is now lent.

**What it costs.** The self-compile's 89 modules take 1.64–1.67 s, from
1.54–1.57 s, three runs each: the second walk is about 6%.

**The gates.** All fifteen pass on the first run, `fmt-fuzz` not run since
no syntax changed: a build not asked for the report does not run the checker
(D948), and `fmt`'s check 6 holds `Check.geng` and `Lend.geng` formatted.

### OW24.3 · For Gilbert

**`Array.map` lends each element, so mapping an array of builders with a
function that takes them is refused.** `map`, `indexedMap` and `foldl` read
each element out of an array that still holds it, which D928 makes a
borrow, so their callbacks are lent the element, as `findFirst`'s is. That is
right while the array lives on, and it is what D936 says. But
`Array.map Builder.toArray rows` on an array that is dead after the call is
safe, and the only code that does it is `core`'s own test above. It is the
same shape as D937's splitters: a function that takes its container and
hands each element on once could be written below the rule, as
`Builder.update` is, and is not until a program wants it. *Leaning: leave
it lent, as D937 does, and weigh it with D937's list before the public
release (M7)*, since a builder of rows taken one at a time is already
written with `Builder.update` and `swap`, and `core`'s test can build its
rows in a `Builder` when the refusal comes (piece 5).

**Next**: the cache (piece 4): a module's facts, now with its lends, kept by
its Core, its imports' facts and the checker's version.

## OW25 · Gilbert's answer to §OW24.3 (2026-10-26)

- **D956 · `Array.map`, `indexedMap` and `foldl` keep lending each element**
  (D954), so a callback that takes an affine element is `callback-keeps`
  there even when the array is dead after the call. Gilbert left it for
  now; it is weighed with D937's splitters before the public release (M7),
  and `core`'s three Builder tests that map builders with `toArray` are
  rewritten with the refusal (piece 5).

**Next**: the cache (piece 4).

## OW26 · The cache (2026-10-26)

§OW16.6's fourth piece: each module's check kept as a record, so that a
build checks only the modules without one. The report still runs only when
a build asks for it (D948); what every build would pay once the refusal
runs on every build is measured below.

### OW26.1 · Where a report's time went

On the compiler's own CLI (`node app make Main` in the fork, 212 modules,
7.1 MB of Core, of which the CLI's own 28 modules are 0.93 MB), warm, three
runs each: 2.45–2.52 s without the report and 7.18–7.28 s with it. Split:

| | cost |
|---|---|
| the binary encoding and writing every module's Core | about 1.2 s (3.67–3.74 s with `GENG_DUMP_WIRE`), almost all of it the encoding |
| the CLI decoding it | 1.23–1.26 s |
| the walk | about 2.8 s (4.05–4.08 s decoding and walking) |

So a cache of facts alone saves the walk and leaves 2.4 s of encoding and
decoding on every build: the records have to let a build not read the
modules they hold at all, which only the binary can arrange, since it is
what writes the stage, and Core carries no list of a module's imports for the
CLI to key a record by before decoding it.

### OW26.2 · What was built

- **D957 · The binary keys each module's record and stages only the
  modules without one.** With the report asked for and `GENG_OWN_CHECKER`
  naming the CLI's script, `Generate.ownStage` writes `ownership/manifest`
  in the stage, a line for each module with its record's key and whether the
  record is there, and the Core of each module without one beside it. The
  records are under `$GENG_HOME/<artifact key>/ownership/<checker>/`, so a
  build of the fork, as for the dependencies' artifacts (D101), has its own,
  and a gate with a `GENG_HOME` of its own has its own; `<checker>` is the
  fingerprint of the CLI's script and of `GENG_OWN_RULES`, so a change to the
  checker, or another rule set, reads none of the old ones. The CLI
  (`Terminal.Own`) reads the records the manifest names, decodes what was
  staged, runs `Check.checkAll` with the records given, appends every
  module's lines in the same order whichever were records, and writes a
  record for each module it checked: its declarations' Core (its data types
  and its definitions' types, each value dropped), then its facts and lines
  as text, each written beside its name and moved there. The refinement
  checker's stage is what it was without the report (`checkerReads`),
  since the report no longer reads it.
- **D958 · A dependency's key is the checker, the dependency set's
  fingerprint and the module's name; a project module's adds the
  fingerprint of every project module's encoded Core.** The dependency set's
  fingerprint is the artifacts' own (D101): every package's version and every
  byte of its sources, through its dependencies', so a dependency is checked
  once on a machine for a dependency set, as D938 has it. A project module's
  key is coarser than D938's: an edit to any project module checks every
  project module again, not only those whose imports' facts moved. The
  finer key needs each module's imports and a fingerprint of its current
  source, and the `Details` a build hands `Generate` holds the last build's
  (`Build.hs` writes this build's only into the header it saves); the
  encoded Core is current by construction. What the coarser key costs is
  below, and it is the project's modules only.

`Check.checkAll` takes records and modules, checks each module after every
module it names with the records' facts given, and answers a record for
each; `Check.check`, which the census is held to, is it with no records, and
the census's three rule sets still match line for line over all 39
programs. Held before the build was wired: over every one of the 46 builds
the 39 programs dumped, every record written to text and back and its
declarations through `Wire.write` and `Wire.read`, and the program checked
again with the dependencies' records given and the project's modules fresh,
and with every module a record: the same lines, in the same order, and the
same records, in all 46.

### OW26.3 · Measured

The CLI's build, the same three runs:

| | time | against no report |
|---|---|---|
| no report | 2.45–2.52 s | |
| the report, no cache (§OW26.1) | 7.18–7.28 s | +4.75 s |
| cold: no records, all 212 written (3.3 MB, 424 files) | 7.74 s | +5.3 s |
| warm | 2.86–2.90 s | +0.4 s |
| after an edit to one project module | 3.61–3.63 s | +1.1 s (2.50–2.57 s without the report) |

The warm report is byte for byte the cold one; over the same sources the
set of lines is the uncached report's, less nothing and plus `Terminal.Own`'s
own new definitions. A function written to use a builder twice in one of
the CLI's modules is reported on the next warm build, and once it is taken
out the report is byte for byte the cold one again. `known/` holds its four
expected files twice running, the second from records, and `url` built as
the project (`packageCut`'s path) reports the same cold and warm.

What is left on a warm build is the binary encoding the project's modules
for their key (0.93 MB here) and the CLI reading 212 records; after an
edit, the project's 28 modules decoded and walked again, which D958's
coarser key costs and a finer one would mostly save.

**The gates.** All fifteen pass on the first run, `fmt-fuzz` not run since
no syntax changed: no gate asks for the report, and a build not asked is
cut and staged as before.

### OW26.4 · What it leaves

- **Every build could now pay for the report**, at +0.4 s warm and +1.1 s
  after an edit on the CLI, and once on a machine +5.3 s for a dependency
  set. Whether it does is the refusal's (piece 5), which is when a build has
  a reason to; D948 stands until then.
- **D958's key is coarse.** If the refusal's numbers make 1.1 s after an
  edit matter, the finer key is each project module's encoded Core and the
  keys of the modules it imports, which needs the build's own imports in
  `Generate`.
- **No gate holds a warm report to a cold one** yet; the refusal's gate
  will, building each case both ways with a `GENG_HOME` of its own.
- **Records are never removed**, as the dependencies' artifacts are not:
  3.3 MB for the CLI's dependency set and one version of its project
  modules, and a set of the project's records more for every version of
  them a build has seen. A record is only read through its key, so a stale
  one is never wrong, only kept.

**Next**: the refusal (piece 5), with `once` (D952), puritty's and
`gren-format-lib`'s rewrites, and the cache's numbers above.

## OW27 · The refusal (2026-10-26)

§OW16.6's fifth piece: the checker refuses what it finds, on every build and
every target, with errors of its own and a gate that pins them. Before it
could, everything the gates build had to be accepted, so it began as a
survey of what the rules decided refuse, and the survey found four things
wrong with the checker as well as code to rewrite.

### OW27.1 · What the rules refused

The report under the rules decided, over the Core of the 39 programs
`census.py` dumps (§OW22.2) and over every `accept` case built on `geng-hs`
with `GENG_OWN_REPORT`, each line once:

| where | `V` lines | what |
|---|---:|---|
| puritty's probe | 74 | 4 `top-level` (`holeRow`), 11 `twice` at 4 roots, 3 `closure-many` (`Task.andThen` in `main`), `checksum`'s and `screenUp`'s `toArray` of a borrowed row, and 50 `to-many` that follow from those in the functions called |
| `core`'s Builder tests | 14 | D903's older builders (12) and `Array.map Builder.toArray` (D956) |
| `gren-format-lib` | 17 | `assembleFlowImpl`, `renderWhenBranchesBox`, `addOneComment`, the two flatten helpers |
| `core` | 12 | 10 `top-level`: `Json.Value`'s `noElements` and `noPairs`; 2 `borrow-escapes`: `Builder.copyRange`'s and the merge sort's `mergeRuns` |
| `test` | 2 | `Queue.front` and `dequeue`, `borrow-escapes` |
| `accept/builder-stale`, `builder-runs` | 27, 30 | D903's older builders, which they exist to read |

No other accept case is refused. Two, `deep-record` and `deep-else-if-chain`,
failed outright: the CLI's Core reader answers `StackExhausted` on a record
1,000 deep on node's own stack, which the backends met in §SW30 and D645
answered with a worker.

### OW27.2 · What was wrong with the checker

Read against the rules, four of those were the checker's and not the code's.

- **D959 · A borrow kept at a type that is not affine keeps a value of each
  type variable the type holds twice, a `G` fact, and is not a violation.**
  `copyRange` pushes `T.get b i` into another builder: at an element type
  that is affine that is two owners of one element, D931's refusal of
  `copy` on a builder of builders; at `Int` it is nothing. The checker
  refused it inside `core`, at the type variable, because the transient is
  affine; and where the container was not a tracked place, an `Array a`,
  the same borrow was dropped without a word, so `Array.keepIf` over an
  `Array (Builder Int)` was accepted, two arrays holding each kept builder.
  Under D959 both are the same `G` line: 31 lines gain a type variable kept
  twice and 3 keep one more, among them `copy`, `slice`, `keepIf`,
  `partition`, `reverse`, `flatten`, the sort's passes, `Result.sequence`
  and `firstOk` in `core`, `test`'s `Queue`, and the caller of one at an
  affine element type is refused there (`generic-many`). `core`'s and
  `test`'s four `borrow-escapes` go. The one call it refuses in what the
  gates build is `core`'s own D903 test, `Array.reverse versions`, which the
  rewrite below removes.
- **D960 · F4's `once`, as D952 shaped it, with what it needs to be
  sound.** `task_and_then`, `task_on_error` and `task_map` run the callback
  they are handed at most once, so a callback handed to `Task.andThen`,
  `onError` or `map` may take what it captures; every other primitive's
  callback may run many times, as before. Inferred `once` was already there:
  a function's callback parameter called at most once on every path is
  `POnce`, and a lambda handed to it takes what it captures once. What
  `once` adds is the hole it would open. A task is a description that can be
  run twice, `Task.map2 f t t`, and a record or a closure a function answered
  can hold a callback as well; none of those types is affine, so the
  builder inside was lost. Now a value whose type may hold a function (a
  function, a type variable, `Task.Internal.Task`, or a record, custom type
  or container holding one), bound by a `let` and made from something
  tracked that it took, is tracked as a closure is, and one handed straight
  to a parameter that may use it twice is `closure-many`; and a lambda handed
  to a parameter that neither keeps it nor may call it twice takes once what
  it captures at a type variable, where it was `captured`, a use many times.
  puritty's three `closure-many` go, and `corpus/own/once` holds the rest:
  a step taking a builder accepted, the task holding it run twice refused, a
  record of functions holding it called twice refused.
- **D961 · A function a `let` binds has its parameters' facts, as a
  top-level one has, and a row-polymorphic record's row is a place of its
  own.** A call of a local function took every argument, since a local had
  no summary, so `hasLast acc` in `renderWhenBranchesBox`, a test of
  `acc.last`, took `acc` and its builder. A local's facts are walked once
  more, with the locals inside it walked without facts of their own so that
  nesting costs a walk a level and not twice as many; one that answers a
  borrow of an argument keeps taking what it is handed, since a local's
  call has no borrowed result. A local is usually generic, `\r -> r.count ==
  0` at `{ a | count : number }`, and its record's row variable `a` was not a
  place, so reading `count` was a use of all of it: the row is now the leaf
  `$row`. What is left (§OW27.7): `count` there is a `number`, and `==` is a
  method of an instance the checker cannot see, so the local still takes the
  record; with its signature, `{ r | count : Int } -> Bool`, it does not.
- **`Queue.front` and `dequeue`** answered a borrow of a binder a
  constructor pattern bound, which no `R` fact can name; under D959 the
  answer is at a type that is not affine, `Maybe a`, so it is the `G` fact
  `a` kept twice.

### OW27.3 · The rewrites

With the checker corrected, everything left was the code's.

- **`core`**: `Json.Value`'s `noElements` and `noPairs` are functions of
  `{}`, a builder made at each use. The Builder tests of D903's older
  builders are tests of `Builder.copy` (D931), each older builder a copy made
  first and the chains of versions read by `Builder.slice`; upstream's three
  "Cannot detect mutation" tests write copies; and the three
  `Array.map Builder.toArray` read each row with `slice` (D956). The suite is
  971 still.
- **`gren-format-lib`**: `tryLeadingGluedAttach` answers the state back in
  `Err` when no comment glues, where its caller kept a second one; the
  flatten helpers' local `finish` is handed the builders; `noRow` is
  `noRow {}`; `ownLine`, `hasLast` and `rowIsEmpty` are handed the fields they
  read (`rowIsEmpty` with a signature, §OW27.7); and `step` counts the rows
  of `acc.core` before handing it to `stepUnwrapped`, and writes `measures`
  before `core` in the record, since fields run in the order written (D934).
  That last is the checker's limit and not a defect: `totalRows` reads only
  plain fields, which a step does not write, but it adds `doneHeight`, a
  `number` in the local, through a method the checker cannot see, so the
  local is taken to take the record (§OW27.7). The formatter's fixtures and
  fuzzers are its gates.
- **puritty's probe**: `holeRow {}`; a `Term`'s row written by `written`
  and `printUnicode` with the term rebuilt once, `putBack` folded into each;
  `eraseDisplay`'s `let` moved into the branches that use it; `dispatch`
  answers `{ t | saved = Nothing }` where it answered `t` after taking
  `t.saved`; `copyRows` puts a row back it took when the extent is missing;
  `screenUp` takes the row leaving the screen out with `swap`, its slot
  written over on every path, and swaps a blank row in when the whole ring
  turns; and `checksum` reads each row with `slice`. Every one of the 13
  inputs' screens is the same, and five runs each, least and most, in ms:

| input | before | after |
|---|---|---|
| ls | 154–160 | 155–157 |
| gitlog | 203–207 | 202–205 |
| cup | 127–132 | 129–132 |
| vte-scrolling | 263–265 | 274–278 |
| vte-scrolling_top_region | 228–231 | 239–243 |
| vte-scrolling_top_small_region | 390–397 | 423–430 |
| vte-scrolling_bottom_region | 222–226 | 230–233 |
| vte-scrolling_bottom_small_region | 266–271 | 270–275 |
| the other five | level | level |

  The scrolls that keep the leaving row pay one write more, the `swap` that
  takes it out before its slot is written, which D903 records; the probe
  handed out the buffer of a row the screen still held, which is what the
  refusal is for. The runtime change (piece 7) takes the record away. The
  first rewrite, with `putBack` split from `written` and the row copied by
  `slice`, cost `ls` 37% and was not kept.
- **`accept/builder-stale` and `builder-runs`** read D903's older builders,
  as §OW16.5 said they would stop doing. Each older builder is now the
  original and each newer one is written on a `Builder.copy` of it, nested
  lambdas are `let`s (a lambda takes what it captures when it is made, before
  its argument reads it), and the shared top-level builders are functions of
  `{}`: the same answers, so they are tests of `copy` beside the runs and
  sets, on every target. One row of each, a builder inside a builder read
  through the outer's older value, only D903 answers, since copying a builder
  of builders is refused (D931); those two rows leave `expected.txt`. The
  cases as they were are `corpus/own/d903-stale` and `d903-runs`, refused.
  Building them unchecked on every target instead would have meant teaching
  six gates that build accept cases a variable of the case's; no checked
  program can reach an older builder now, and the runtime change takes the
  machinery away.

### OW27.4 · The errors

- **D962 · An `OWNERSHIP` error a violation, in the refinement errors' form
  (D811), drawn from the report's `V` line.** Under the rules decided a `V`
  line ends with each place's span in full and what the value is ("a
  Builder", "a Screen, which holds a Builder", "a Task holding a function
  that captured a value written in place"), so a module whose check is a
  record (§OW26) is refused with the same errors as one checked. Each kind
  has its words, with an excerpt of the source the CLI sent (D840), a caret
  under each place, two on one line in one excerpt, and a long line shown
  around its places with `...`, since the CLI's printer breaks a line at 80
  columns; a dependency's says whose it is (D861). `Geng.Own.Error` makes
  them, and `Terminal.Refine` lays them out before the refinement checker's
  in one refusal. Two rules make the errors fewer than the lines: the places
  one use refuses together, `t.screen.rows` and `t.saved`, are one error;
  and a `to-many`, a value handed to a function that uses that argument
  twice, is left out when that function is refused itself, or is generic
  code refused at the call (`generic-many`), so that a refusal names where
  the value is used twice and not every caller above it.

```
-- OWNERSHIP ----------------------------------------------------- src/Main.geng

`acc` is a Builder, which is written in place, so it can be used once. Here a
function captures it, and it is used again:

20|         |> Maybe.map (\x -> Builder.pushLast x acc)
                         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

21|         |> Maybe.withDefault (Builder.pushLast 0 acc)
                                                     ^^^

A function takes what it captures when it is made, whether or not it is ever
called.

Hint: hand it to the function as an argument where the function is called.
```

### OW27.5 · The refusal on every build

- **D963 · Every build is checked, in the held run, on the backends'
  worker, and what the checker finds refuses it.** The CLI names its script
  (`GENG_OWN_CHECKER`) on every build it holds, and with it the binary holds
  at the cut and stages what has no record, as D957 does for a report
  (`Generate.cutAt`). The check, the stage read, the records and the record
  writes, runs on a worker thread with D645's stack, as the C and BEAM
  backends and the formatter do (`Terminal.Own.serve`), which is what
  `deep-record` needed. `GENG_OWN_REPORT` still names a file for the lines,
  `GENG_OWN_ERRORS` names one for the errors' text, and
  `GENG_UNCHECKED_OWNERSHIP` builds a refused program anyway, a development
  switch as D825's is. A census rule set (`GENG_OWN_RULES`) refuses nothing,
  since its lines have no spans. D948, the report run only when asked, is
  spent.

What it costs, warm, three or four runs each:

| build | without the check | with it |
|---|---|---|
| the compiler's CLI (212 modules) | 2.51–2.64 s | 3.02–3.07 s |
| `corpus/own/accepted` (`core` and one module) | 0.35–0.38 s | 0.53 s, 0.51–0.54 s after an edit, 1.27 s with no records |

A machine pays `core`'s check once for a dependency set, about 0.9 s on a
small program (§OW26.3 measured the CLI's +5.3 s); after that a build pays
the worker, the records and its own modules.

**What the scaling gate found.** The first gate run with the refusal on
found three things the survey had not, since the census never built the
sweep's probes:

- **Two walks were quadratic, and every build now pays them.** The escape
  summary (D929, `escWalk`) collected every local name in an escaping
  position and unioned the sets up each nested `let`, so `source/let`'s
  chain of 16,000 timed out: the check of its one module took 95 s, where
  4,000 took 5.7 s. It now collects only the function's own parameters,
  the names the fact is about, and the same build takes 2.2–2.7 s in all.
  `homes`, the modules a definition names, unioned a set per subexpression
  up `module-mesh`'s sums of N globals, cubic over N modules: 512 modules
  checked cold in 14.9 s, 13.0 s of it there; it adds into one set as it
  walks, and they take 4.7 s cold and 2.0 s warm. Both answer what they
  answered: the census's three rule sets still match line for line.
- **A sweep probe read a builder back and kept it.** `core-loops`'
  `builder-toarray` measures a builder read back after every push (D750);
  it read it with `toArray` and kept it, and reads it with `Builder.slice`
  now, the same copy each step, so the gate's expected flags for it stand.
- **The formatter canary `fmt-wide`** builds `gren-format-lib` at
  `f5f596f`, from before D591, D594 and D923, on purpose: its parser keeps a
  builder in its payload, which is refused. `sweep.py` builds the
  formatter's packages at an old commit with `GENG_UNCHECKED_OWNERSHIP`,
  since that code is the probe's subject.

### OW27.6 · The gate

`harness/own.py` holds `corpus/own/` (D963): eleven cases, each an
application with its authored `errors.txt`, the refusal's text, and
`lines.txt`, the report's lines for its own modules. A case with errors must
be refused and one without must build. Every case is built twice with a
`GENG_HOME` the gate makes afresh, and the second build, from records, must
write the same report, every module's, and the same errors, byte for byte:
the warm report held to the cold one that §OW26.4 left ungated. The cases
are a kind each (`twice`, `read-after`, `closure-many`, `to-many`,
`top-level`, `borrowed`), `once`, `locals`, the two D903 cases, and
`accepted`, the user guide's accepted shapes, which is refused nothing. The
gate takes about 10 s, and fails on an edited expectation.

### OW27.7 · What it leaves

- **D920's marks are not held yet.** A function whose signature takes an
  affine parameter it does not mark `taken` is refused by D920, and the
  report has 71 such `M` lines outside `core` (puritty 34, `gren-format-lib`
  32, `os` 3, `protobuf` 3, `core-wire` 1, `url` 1, a `core` test 1) and a few
  in corpus cases. Holding them needs to know which definitions have a
  written signature, which Core does not say: it carries a signature only
  for one with a named argument, and the refinement checker reads a
  signature's presence as a contract and stops inferring for it, so an empty
  one cannot be emitted for the rest. Soundness does not wait on it: callers
  read the facts the bodies are walked for, and nothing reads a mark (D951).
- **A generic field of a local.** `\r -> r.count == 0` takes `r` (§OW27.2);
  a parameter's facts would need to be by field, the leaves of its type,
  for the call to take only `r.count`, a `number` there and an `Int` at the
  caller.
- **A local closure takes what it captures where it is made**, so a local
  helper that closes over an accumulator and is called in some branches is
  `captured-and-used` with the others (`gren-format-lib`'s `ownLine`): a
  local that is only called, never stored or handed on, could take its
  captures at each call.
- **`geng package validate`** compares versions through its own run of the
  binary (D855) and is not checked for ownership; `geng make` in the package
  is.
- **The binary alone** builds without the check when no CLI holds it, as
  every unchecked direct run did before; until piece 7 the runtime is
  correct either way.
- **The census** stays the oracle of the checker's three census rule sets
  until the marks are held, and goes with them.

**The gates.** All sixteen a non-syntax change needs pass, in 2,870 s
together: `own` 11 of 11, `suites` 41 of 41, `run` 3,852 case-runs with 58
known divergences, `optimize` 675 with 4, `scaling` 989 series with 87
expected flags and no failure (`builder-toarray`'s two flags re-worded for
`Builder.slice`), `core-golden` 208 items with `builder-runs` and
`builder-stale` moved by their rewrites and eleven other programs' link
lists one binding shorter, from `Json.Value`'s two functions, and `wire`, `cache`, `embed`, `beam`, `native`, `fmt`,
`proto`, `resolve`, `refine` and `oracle` as they were. `fmt-fuzz` is not
run: no syntax changed.

**Next**: D920's marks held, which needs Core to say which definitions have
a written signature; then the census goes.

## OW28 · The marks held (2026-10-26)

§OW27.7's first item: a signature's `taken` marks are held to the body.

### OW28.1 · What was built

- **D964 · Core says which definitions are written with a signature.**
  `Module.typed`, wire field 19, is the binder of every definition, top-level
  or in a `let`, that has a type signature, whether or not it names
  anything, exactly as its `Bind` has it and sorted by where it starts
  (`core.md`). `Module.signatures` could not say it: it holds a signature
  only when it names something, and the refinement checker reads an entry
  there as a contract and stops inferring for that definition, so an empty
  entry for every other one would change what it proves. The refinement
  stage's Core leaves `typed` empty, since that checker does not read it. The
  Core dump prints it as a `typed` section of names, without where each
  starts, since `fmt.py` holds a formatted program's dump to the golden and
  formatting moves a definition. A
  pure addition at an unused tag, as `signatures` was, so the version stays
  7; `wire.py`'s unknown field moves to 20.
- **D965 · A definition written with a signature is held to its marks, at
  the definition.** Under the rules decided, three kinds of `V` line, each
  an `OWNERSHIP` error:
  - `not-taken`: an affine parameter the body takes once and the signature
    does not mark; the error shows the parameter and then where the body
    takes it, and its hint is the mark. A parameter the body uses twice is
    refused for that (`twice` and its kin) and not again for the mark, so a
    function has one error for it, not two.
  - `taken-looks`: a parameter marked `taken` that the body only looks at.
    A caller cannot use what it handed a `taken` parameter, so the mark
    costs every caller for nothing.
  - `taken-plain`: `taken` on a type that is not affine. A type parameter
    is not affine: what generic code may do with a builder it is given is
    D935's inferred `G` fact, so `(taken x : a)` is refused, and an unmarked
    `a -> a` that answers its argument is accepted.

  A definition with no signature, top-level or local, has its facts
  inferred and is held to nothing, which D920 said. A local's facts were
  already worked out where the `let` binds it (D961), and its marks are held
  there. These lines say nothing about sharing, so a write in a definition
  refused only for a mark is still `proved` in its `W` line. A parameter
  that is a pattern has no name; its error calls it "this argument" and
  its hint is to name it in the signature, `(taken name : …)`, since a
  signature's name is its own and the definition may still destructure.

**A bootstrap.** The compiler's CLI is built by the CLI before it, which
checks the build and reads its Core. A CLI that does not know field 19
refuses the Core of a binary that writes it, `UnknownField { number = 19 }`,
with `GENG_UNCHECKED_OWNERSHIP` too, since that switch builds a refused
program and the read comes first. So the change went in two steps: the
binary as it was builds the new CLI, whose codec knows the field; then the
new binary, which writes it. Any later Core field the checker reads takes
the same two steps.

### OW28.2 · What it refused

Every refusal was `not-taken`: a builder, a record holding one or a state
holding one, threaded through a recursion or a fold and answered. Each was
marked; none was a body to change, none was `taken-looks` or `taken-plain`.

| where | parameters | which |
|---|---|---|
| `gren-format-lib` | 32 | `MakeLogical`'s 15 `process…` functions' `root` and `addRootChild`'s builder; `SortSymbols`' five accumulators; `Comments`' four `state`s; `InsertExpressions`' four; `Compare`'s two; `Box.flattenInto` |
| puritty's probe | 34 | 20 functions' `Term`, 11 functions' `Screen`, three rows; the probe-hot binary is byte for byte the same |
| `protobuf` | 3 | `Decode.packed`, `repeatedRun`, `Wire.group` |
| `os` | 3 | `Os.Internal.octetsFrom`, `Os.Path.keep` and `split` |
| `core-wire`, `url`, `beam-backend` | 1 each | `eachFrom`, `decodeFrom`, `binaryChar` |
| `core`'s tests | 1 | `Test.ArrayBuilder.runWrite`'s destructured state, named to be marked |
| accept cases | 8 | `builder-runs` 3, `builder-stale` 3, `array-builder-huge-hint` 1, `ownership-marks`' `render` (§OW28.3) |
| `corpus/own` | 6 | `d903-runs` and `d903-stale`, marked so that their errors stay D903's |

§OW27.7's count was of the census's programs, which do not build
`beam-backend`; the CLI's build does. `corpus/own/marks`
holds each kind, a local with a signature and one without, a definition
with none, a record read for a plain field, a type parameter, a value used
twice with one error, and a pattern's argument: eight errors.

### OW28.3 · What it leaves

- **A pattern takes what it matches.** A `when` that binds an affine value
  takes its scrutinee (§OW24's `Maybe.keepIf`), and so does a constructor
  or record pattern in an argument, at the definition. Under D965 that
  limit reaches a signature: a function that reads an `@affine` type
  through its constructor must say `taken` though it only reads
  (`accept/ownership-marks`' `render`), and the error shows the take at the
  function's name, where the pattern is lowered. Reading a pattern's
  binders as borrows of the scrutinee until one is taken would answer
  both; it is a rule of its own, asked of Gilbert in the register.
  **D966 · A pattern's binders are not borrows** (Gilbert, the same day): a
  borrow may not be stored or answered (D930), so `titled t (Lines r) =
  Lines { r | title = t }`, which rebuilds the value from its binder, would
  be refused as a borrow that escapes. What is proposed instead, to be
  surveyed before it is decided: a binder is a **path** into the scrutinee,
  as `s.lines` is into a record under D933, a constructor's field a step of
  it, so reading `r.title` reads that path of `s`, taking `r.body` takes
  that path, and rebuilding from `r` takes `s`. `render` would then only
  look, and `Maybe.keepIf` take its argument once.
- **A definition written point-free**, `f : Builder a -> Builder a` and
  `f = Builder.pushLast 1`, has no parameters in its Core, so nothing is
  held, and nothing is wrong: its marks are not checked.
- **An instance's method** is written without a signature of its own, and
  the class's is not held to it.
- **puritty's `core-ops` probe** is refused, for a borrow that escapes
  `builderBoth` (since §OW27) and two marks; no gate builds it.

**The gates.** All sixteen a non-syntax change needs pass. The first run
failed four, each this change's: `fmt`, since the `typed` section first
printed where each definition starts and formatting moves a definition;
`wire`, whose unknown field's expected text still said 19; `run`, since
stock Gren cannot read `taken` in `array-builder-huge-hint`, which now
requires `ownership-marks` as `ownership-marks` does; and `scaling`, whose
`array-builder-hint` probe threads a builder through two functions that
did not mark it. Those four and `core-golden` then passed in 2,278 s: `run`
3,852 case-runs with its 58 known divergences, `scaling` 989 series with no
failure, `core-golden` 208 items, every dump gaining its `typed` section and
the eight marked cases their marks. The other eleven passed on the first
run: `own` 12 of 12, `suites` 41 of 41, `optimize` 675 case-runs with its 4
known divergences, and `cache`, `embed`, `beam`, `native`, `proto`,
`resolve`, `refine` and `oracle` as they were. Core over the wire grows by
48,201 bytes of 3,039,847, 1.6% (`SIZES.txt`). The fork's 434 unit tests
pass. `fmt-fuzz` is not run: no syntax changed.

**Next**: the census goes (§OW27.7), now that the checker's marks are held.
*Before it, Gilbert asked for D966's survey, §OW29.*

## OW29 · A pattern's binders as paths: a survey (2026-10-26)

D966's survey. Today a `when` that binds what may hold an affine value takes
its scrutinee, and each arm's binders are owners of their own; a constructor
or record pattern in an argument is lowered to such a `when`. §OW28.3 found
what that costs: `render (Lines r) = r.title`, which only reads, must say
`taken`. D966 turned down reading the binders as borrows, since `titled t
(Lines r) = Lines { r | title = t }` rebuilds the value from one. The
proposal measured here: **a binder is a path into what was matched**, as
`s.lines` is into a record under D933, so reading `r.title` reads `s` there,
taking `r.body` takes that part of `s`, and rebuilding from `r` takes `s`.

### OW29.1 · The prototype

`Options.paths`, in no rule set a build uses; `packages/own/report`'s `paths`
is the rules decided with it. Under it:

- **A `when` on a place only looks at it**, a local in scope that is not a
  borrow. Each arm binder that may hold an affine value is an alias,
  `Env.aliases`, for the place at its path: a record field's name, or
  `#Ctor@i` for a constructor's `i`th field, an `as` binder the path so far.
  Every lookup of a name resolves it first: an occurrence, which closures'
  captures go through too, a borrow's source, a builder write's site, and
  whether a place is affine. A binder under an array pattern has no path,
  and such a `when` is read as today.
- **A constructor's fields are leaves.** Under the rules decided a custom
  type is one leaf, so `Json.Value.run`'s `when stack is Frame f` took
  `f.below`, `f.elements` and `f.pairs` as three uses of the whole of
  `stack`: `twice`. Refining the leaves only inside the arm would be
  unsound, since a take in the arm and a take after the `when` would land on
  different places and never meet. So the type's leaves are its
  constructors' fields' wherever it is tracked, both the affine leaves and
  the type-variable leaves the `G` facts read, a type met again inside
  itself one leaf, so that a recursive type has finitely many.
- **A type variable's leaf used twice is the `G` fact's.** With `Dict k v`'s
  `k` a path into the dictionary, a body that compares `k` and then keeps it
  made the dictionary parameter `used twice`, which would refuse `Dict.set`
  on a `Dict String (Builder …)` though only the key is used twice. A
  parameter whose only second use is of a constructor's field holding no
  affine type is taken once, and the field's type variables are the `G`
  line's, each binder's duplicated leaf giving its own variables rather than
  every variable of the parameter's type. The first try left such leaves out
  of the parameter's summary altogether, which is unsound: `unwrap : Maybe
  a -> a` would only look, and a caller could use the builder it gave
  after. It moved 741 `S` lines.

### OW29.2 · What it changes

Over the 39 programs of §OW22, 46 builds dumped afresh with the fork as it
is, each checked under the rules decided and under `paths`
(`report/app rules` and `paths`): 5,548 distinct lines, of which 137 differ.

| line | changed | what |
|---|---|---|
| `V` | 0 | every program is accepted under both |
| `M` | 0 | no parameter marked `taken` comes to only look, which would be a new `taken-looks` |
| `G` | 12 | every one loses type variables kept twice: nine of `Dict`'s rebalancing functions (`balanceT`, `blackenT`, `compareSizes`, `getMin`, `moveRedLeftT`, `removeMinT`, …), `Json.Value.take`, `Maybe.keepIf`, and a parser test's `run` (`p x` to `x`); §OW14's census-limit row, a `when` that answers what it matched |
| `S` | 132 parameters | 86 used twice to once, 8 used twice to only looks, 31 once to only looks, 6 once to used twice, 1 a different reason |
| `W` | 9 | `Test.ArrayBuilder.runWrite`'s writes, `builder` now named by the argument `$1` it is a path into, still `proved` |
| `L` | 1 | `Maybe.keepIf` lends its callback the value, which it answers after |

**Looking where it took.** `Dict.count`, `Set.isEmpty`, `Queue.size` and
`front`, `Protobuf.Decode`'s `decode`, `canonical` and `whole`,
`String.Parser.Advanced`'s derived `Line` instances and the compiler
tests' `expect…` helpers now only look at what they match, as `render` does.
**Once where it was twice.** `Dict`'s writers and rebalancers, `Array`'s
`sortWith`, `setMany`, `insertMany` and `remove` (an `Array` is a
constructor over its elements in Core, so its elements are a
type-variable leaf), `Json.Value.foldLoop`: each used a component twice, now
the `G` fact's.

**Twice where it was once.** Six parameters, two kinds:
- A record pattern whose field holds only a type variable, used twice:
  `String.Parser.Advanced.nestableComment` destructures `{ string = cStr,
  expecting = cX }` and uses `cX` twice (both its parameters),
  `Test.Runner.simplify` keeps `value` in a record and hands it to
  `getExpectation`, and `Test.Crypto.randomValueTestsHelper`'s closures each
  capture `min` and `max`. Writing `close.expecting` twice already counts so
  under D933: consistent with field access, not a loss.
- `Simplify.binarySearchShrink` and `binarySearchLoop` match `({ low,
  state } as options)`, take `state`, and hand on `options`, which holds
  `state`. Today's rule binds `options` and `state` as two owners and never
  sees the overlap in the parameter's fact (the `G` line records `a` kept
  twice either way). Under paths both are paths into one argument and it
  is caught.

**The corpus.** `corpus/own`'s twelve cases, under both rule sets: the same
84 `V` lines, case for case.

**What it costs.** The compiler's 89 modules check in 2.61 s with `paths`
where they take 2.46 (+6%); all 46 builds, six at a time, 80.5 s against
74.4.

**The gates.** The prototype is in the tree, off in every rule set a build
uses, and all sixteen gates pass with it, in 2,884 s. The census's `known
--checker --rules` had not run since D965 and gains `givenTaken`'s
`not-taken`, a signature that takes its `m` unmarked; `census.py` builds
`known/` with `GENG_UNCHECKED_OWNERSHIP`, since every build of it has
been refused since §OW27.

### OW29.3 · What it leaves

- **Escape facts read names.** `escWalk` and `mentions` follow the function's
  own parameters by name, so a function-typed field of a parameter reached
  through a pattern binder is not followed. That is as today, where the
  binder is an owner of its own, so paths does not make it worse; it has to
  be closed before paths is built.
- **A type variable's field in a record** used twice still makes the
  parameter used twice (`nestableComment`, `Test.Runner.simplify`,
  `randomValueTestsHelper`), as D933 has field access. Under
  paths the same leaf of a constructor is the `G` fact's. One rule for both
  would be consistent; it changes what field access means today and is not
  measured.
- **An array pattern** keeps today's reading.

### OW29.4 · For Gilbert

1. **Take paths as the rule** (it would be D967), with the constructor
   leaves and the type-variable split above, after the escape facts follow
   aliases. *Leaning yes:* the 39 programs accept and refuse what they did,
   twelve generic functions stop being counted as keeping their type
   parameters twice, `render`'s `taken` goes, and one overlap today's rule
   misses (`as`) is caught, for 6% of the report.
2. **The type-variable split for record fields too**, so that a record's
   field holding only a type variable, used twice, is the `G` fact's as a
   constructor's is. *Leaning yes, measured first:* it is the same reasoning,
   and today the two disagree.

## OW30 · Paths taken, and built (2026-10-26)

Gilbert took §OW29.4's leanings.

- **D967 · A pattern's binders are paths into what it matched**, as §OW29
  measured them: a `when` on a place only looks at it, each binder that may
  hold an affine value names the place at its path, and a custom type's
  constructors' fields are its leaves wherever it is tracked. Built in the
  rules decided (`Options.paths`); the census's three rule sets keep the
  reading before it, as their oracle does.
- **D968 · A field that holds only type variables, used more than once, is
  the `G` fact's, a record's as a constructor's**, and the parameter is taken
  once for it. Measured first, as asked: over §OW29's run, the six
  parameters that went from once to used twice, all a record field holding
  a type variable (`nestableComment`, `Test.Runner.simplify`,
  `randomValueTestsHelper`, the two `binarySearch` `as` patterns'
  parameters), are taken once again, and 23 more parameters go from used
  twice to once. A bare type-variable parameter, `x : a` used twice, keeps
  its fact as it was; nothing measured asks about it.

### OW30.1 · What was built

- **The escape facts follow a binder of the whole value.** A function value
  cannot be taken apart, so the one way a pattern names a function-typed
  parameter is binding all of it, `when f is g -> …`, which `escWalk` did not
  follow: the scrutinee was walked as not escaping and `g` was not a name it
  asked about. A `when` that binds its whole scrutinee now walks it as
  escaping, as a `let`'s value already is. It is in every rule set, and
  moves no line of the 39 programs.
- **`paths` is on in the rules decided**, with D968, and the report app's
  separate `paths` is gone. Against the rules as they were, over the 39
  programs: no `V` or `M` line moves; 12 `G` lines lose type variables kept
  twice (§OW29.2's); 149 parameter facts move, 109 from used twice to once,
  31 from once to only looking, 8 from used twice to only looking, and one
  from one reason to another; `runWrite`'s nine `W` lines name `$1`.
- **The errors name what the program wrote.** A constructor's step is
  `#Ctor@i`, with no `.` in it, and an error leaves it out, so
  `l.#Lines@0.body` is `l.body`; an argument that is a pattern is named by
  the path in it, `lines`, not `$0.lines`; and what a value is follows a
  constructor's fields, `a Builder` where it said `a Lines`. A `not-taken`
  through a pattern shows the take where it is, `Builder.toArray lines`,
  where it showed the function's name.
- **`corpus/own/paths`**, the thirteenth case: a read through a constructor
  and a rebuild from its binder accepted, a constructor's two fields each
  taken once accepted, and a field then the whole, and an `as` name's part
  then the whole, refused. `corpus/own/marks` re-records `lastLine`'s take;
  `accept/ownership-marks`' `render` loses its `taken`. The census's `known
  --checker --rules` is unchanged.
- **The user's guide** (`user/affine.md`) says how a pattern reads.

**The gates.** All sixteen a non-syntax change needs pass. The first run
failed two, both `accept/ownership-marks`' Core: `render`'s signature lost
its `taken` and a comment moved the lines below it, so `core-golden` holds
the case re-recorded and `fmt` against it; both then passed. `own` holds 13
cases, `suites` 41, `run` 3,852 case-runs with its 58 known divergences,
`scaling` 989 series with no failure. `fmt-fuzz` is not run: no syntax
changed.

**Next**: the census goes (§OW27.7).

## OW31 · The census goes (2026-10-26)

§OW27.7's last item, which §OW16.6 put with the refusal: the census was the
checker's oracle while the checker was ported from it (§OW22), and the
checker has refused on every build since §OW27 and held its marks since §OW28.
Nothing reads the census's three rule sets now but the census.

- **D969 · The checker has one set of rules, the ones decided.** `Options`
  and `Check.census` are gone, and with them `GENG_OWN_RULES`, which let a
  build ask for the census's `plain`, `borrow` or `open` in place of the
  rules decided and kept their records apart. A rule not yet decided is
  prototyped in a scratch change to the checker and measured against the
  rules as they are (`bench/own/measure.py`, below), as §OW29 measured paths;
  it is built when it is decided, and has no switch.

### OW31.1 · What went

- **`bench/own/census.patch`** (1,103 lines, `Core.Pass.OwnCensus` against the
  fork at `4afee030`) and **`census.py`** (351), with the census binaries
  and their outputs, which were never committed. Both are in the history
  at `9b8a4562` for anyone who reads §OW4–§OW14 and wants to rerun them.
- **The census's rules in `Geng.Own.Check`**: the `plain` leaf (`$plain`,
  `plain-after`, §OW14.1's rule that D933 decided against), the `element`
  violation the census reported without the borrow rule, and the branch
  for each rule that was off in a census rule set. `Check.geng` goes from
  4,501 lines to 4,219; `check`, `checkAll` and `checkModule` take no
  options. What each rule is, which the options' documentation said, is in
  the module's header as the list of rules, with the decision each is.
  `locals`, which the walk of a local function turns off for the locals
  inside it (D961), is a field of the walk's environment.
- **`GENG_OWN_RULES`** in the fork: `Terminal.Own` asks the worker for the
  stage alone, and `Generate.ownStage` keys a record by the checker's script
  alone, so every record kept before this is a miss once.
- **`packages/own/report`** is `node app DIR`, with no rule set.

**The checker is the same.** Over the 46 builds' Core the census's last run
dumped (`build --dump`), the report app before the change, asked for the
rules decided, and after it write the same 102,061 lines, byte for byte.
`measure.py build` then dumped the programs again with the fork as it is
now, and `run` over its dumps gives each program the same lines as the old
dumps did: 85,741, each program's once. The programs are 38, not the 39
§OW22 on counted: 35 of `suites.py`'s 41 suites (the six on the BEAM are
not built), `self`, `fmt` and puritty's probe; the census's runs dumped
the same 38.

### OW31.2 · What was kept

- **`known/` is `corpus/own/known`**, the fourteenth case. Its shapes were
  the census's own check from §OW3 on, held to four expected files: the
  census's three rule sets and, from §OW24, D936's shapes in `Lend` under
  the rules decided. The gate now holds them under the rules decided, errors
  and lines. Each function that takes an affine parameter says `taken`, since
  under D965 a shape written without its marks is refused for them first:
  12 `not-taken` errors in `Main` that said nothing of the shapes. Each
  function's comment says what the checker says, and what the census said
  where it differed; `Main`'s 10 `V` lines are its comments', and `Lend`'s
  `V`, `G` and `L` lines are `expected-rules.tsv`'s, as they were.
- **`bench/own/measure.py`**, the census's driver without the census.
  `build` dumps the Core of every build of the 39 programs with the fork's
  own `geng` (`GENG_DUMP_WIRE`), the check off (`GENG_UNCHECKED_OWNERSHIP`)
  so that puritty's probe, which is refused, is dumped too; `run NAME`
  runs the report app over every dump into `measure/NAME/`, a program's
  builds' lines once each; `diff A B` says which lines a change moves, by
  program and kind; and `report NAME` is the census's summary of `V`, `W`
  and `G` lines. The scratch scripts §OW29 measured with are `run` and
  `diff`.

**The gates.** All sixteen a non-syntax change needs pass. `own` holds 14
cases, `suites` 41, `run` 3,852 case-runs with its 58 known divergences,
`optimize` 675 with 4, `scaling` 989 series with its 87 expected flags and no
failure, `core-golden` 208 items, `oracle` 9,085 questions; `cache`, `embed`,
`native`, `wire`, `fmt`, `proto`, `resolve` and `refine` as they were. `beam`
failed once with the others, one row of the runtime's rules counting a dropped
source a moment too soon on a loaded host (`{2,0}` for `{1,0}`), and passed
alone straight after; it is registered. `fmt-fuzz` is not run: no syntax
changed.

**Next**: piece 6 of §OW16.6, the facts in `geng docs` and `geng package
diff` (D929, D930, D935 and D936's MAJOR and MINOR, as D854 compares
refinements).

## OW32 · The facts in the docs and the diff: a survey (2026-10-26)

§OW16.6's piece 6, surveyed before it is built: what a package's documentation
would carry, what `geng package diff` would compare, where each hooks in, and
what it costs. Nothing is built.

### OW32.1 · What there is

- **`geng docs`** writes `docs.json` in the binary (`terminal/Docs.hs`,
  `Gren.Docs`), from a build of the package's exposed modules
  (`Build.fromExposed`). No ownership check runs on that path: the check is
  in the CLI, on a build's held run (§OW27), and `docs` builds no program.
- **`geng package diff`, `bump` and `validate`** already run in two
  processes when the refinement checker has something to decide (D855):
  the binary's first run stages each version's Core of the modules whose
  values need it under `GENG_REFINE_STAGE` and stops; the CLI decides them
  (`Terminal.Refine.compareVersions`) and runs the binary again with the
  verdicts, `Module value MAGNITUDE` lines. A value is staged only when its
  erased type is the same in both versions and its names or predicates are
  not (`Deps.Diff.refinementCandidates`); `sameNamed` drops a name there only
  to say `taken` (D946).
- **The facts are not in any interface.** D929, D930 and D935 say each fact
  is "recorded in the package's interface"; nothing is. Every build
  recomputes every module's facts from its Core, dependencies included, and
  a module's record (§OW26) is keyed by the checker's own script, so a build
  never reads a fact another checker wrote.

### OW32.2 · The facts a caller can break on

Each is a fact the checker infers of a function and its callers' checks
read. Six, four of them named by piece 6 and two by §OW6's semver paragraph
("a parameter that changes from borrowed to consumed … or a callback that
loses `once` is MAJOR"), which piece 6's list left out:

| fact | line | what a caller's check reads | MAJOR when it | MINOR when it |
|---|---|---|---|---|
| a function parameter escapes (D929) | `E` | a closure handed there that reads a builder is refused | starts to escape | stops |
| answers a borrow of a parameter (D930) | `R` | the result is a borrow: the argument may not be written while it lives | starts | stops |
| may keep a value of a type parameter twice (D935) | `G` | refused where that parameter is an affine type | starts | stops |
| lends a callback an argument (D936) | `L` | a lambda there may only look at that argument | starts to lend (was given) | starts to give |
| takes a parameter whose type holds a type variable | `S` | at an affine type, the caller's value is used up | goes from looks to takes | from takes to looks |
| calls a callback parameter more than once (F4, D952, D960) | `S` | a closure handed there may not take what it captures | goes from at most once to more | from more to at most once |

A parameter of an affine type is the seventh, and is written: `taken`
(D920), held to the body (D965). Its rule is the fifth row's, `taken` added
MAJOR and removed MINOR; D946 left `diff` comparing neither mark. `@affine`
on an exposed type is a written fact of a type: added, a value of it may no
longer be used twice, MAJOR; removed, MINOR.

### OW32.3 · Measured

Over the Core `bench/own/measure.py build` dumped (§OW31), every module a
package exposes in its `geng.toml` (181 modules of 30 packages; 28 of the
packages are reached), each exported definition's parameters read from its
Core by a scratch app over `core-wire` (whether each is a function, holds a
type variable, or neither), joined with the checker's lines from
`measure.py run`:
**2,031 exposed functions, of which 452 have at least one fact of §OW32.2's
table that a caller can break on**, and the other 1,579 none: no callback,
no generic parameter taken, nothing kept twice.

| package | functions | `E` escapes | `R` | `G` keeps twice | `L` lends | generic param taken | callback called more than once | none |
|---|---|---|---|---|---|---|---|---|
| core | 598 | 55 | 10 | 59 | 40 | 163 | 92 | 356 |
| node | 156 | 6 | 0 | 22 | 0 | 23 | 6 | 125 |
| gren-toml | 121 | 5 | 0 | 12 | 0 | 12 | 5 | 107 |
| compiler-common | 110 | 1 | 0 | 7 | 0 | 6 | 1 | 102 |
| test | 99 | 16 | 0 | 21 | 4 | 20 | 17 | 58 |
| compiler-node | 71 | 3 | 0 | 6 | 0 | 11 | 3 | 59 |
| beam | 61 | 13 | 0 | 0 | 0 | 17 | 9 | 31 |
| protobuf | 51 | 8 | 0 | 7 | 2 | 12 | 8 | 35 |
| gren-argparse | 40 | 3 | 0 | 9 | 0 | 14 | 3 | 21 |
| url | 35 | 11 | 0 | 3 | 0 | 3 | 11 | 21 |
| the other 18 | 689 | 16 | 0 | 7 | 2 | 14 | 10 | 664 |
| **all** | **2,031** | **137** | **10** | **153** | **48** | **295** | **165** | **1,579** |

`core`'s 14 functions with an affine parameter are all `Array.Builder`'s and
`Array.Transient`'s, and all say `taken` where they take it (D953).

**The two facts piece 6 did not name are the commonest**: a generic
parameter taken, 295 functions (`Array.append`, `dropFirst`, `foldl`'s
accumulator), and a callback called more than once, 165 (`Array.any`,
`foldl`); 44 call their callback at most once (`Array.update`,
`Dict.update`, `Basics.apL`).

**A fact belongs to the checker that inferred it.** Building §OW29's
checker (`2dac56d7`, before D967's paths) and running it over the same
dumps: the rule change alone, with no line of code changed, moves the facts
of **35 exposed functions**, 22 of them `core`'s (`Array.insertMany`,
`remove` and `setMany` go from a parameter used twice to once,
`Maybe.keepIf` from keeping `a` twice to lending its callback its
argument), 8 `protobuf`'s, and one or two each of `test`, `url`,
`core-wire` and `stream`. A version's facts read from its published
`docs.json` would differ from the same version's facts under today's
checker, and a diff of the two would report a change neither version made.

**A fact says how a function is written.** `Array.all` is `findFirst (not <<
fn) array`, and `not << fn` is a closure holding `fn`, so `all`'s callback
escapes where `any`'s, written with `findFirst fn`, stays: a caller handing
`all` a lambda that reads a builder is refused, and handing `any` the same
is not. That is the checker's precision, not the design's: the closure
`<<` makes goes straight to a parameter that does not escape. Published, it
would make rewriting `all` with a lambda a MINOR change. Registered.

**What it costs.** The checker over one build of a package with every
dependency, `core` among them, cold, by the report app: `gren-toml`'s suite
(141 modules) 1.50 s, `core`'s (124) 1.24 s, `url`'s (106) 1.10 s, `self`
(89) 1.94 s; 150–200 MB. A diff checks two versions; a dependency's check
is kept as a record (§OW26) whichever version names it.

### OW32.4 · What it would take

1. **The docs.** `geng docs` checks the package as a build does, in two
   runs: the binary stages the Core of the package's modules and its
   dependencies, as `Generate.ownStage` does, the CLI checks them, and the
   binary's second run writes each exposed value's facts into `docs.json`
   beside D854's `named`, as a field present only when a fact holds. A
   function's facts are printed under its signature, each by its parameter's
   name, only those that hold: `fn escapes`, `answers a borrow of array`,
   `may keep a value of a twice`, `lends fn its 1st argument`, `takes acc`,
   `calls fn more than once`.
2. **The diff.** Every value exposed in both versions with an equivalent
   type is compared fact by fact with §OW32.2's rules, by parameter index,
   so that a renamed parameter is the same fact; every type exposed in both
   by `@affine`. Unlike a refinement, a fact changes when only a body does,
   so there is no candidate to stage by: both versions are always checked,
   by the running checker over each version's Core, never read from a
   `docs.json`. That makes every `diff`, `bump` and `validate` two runs,
   where today it is one unless a refinement changed: about a second and a
   half on each version cold, less warm.
3. **The reasons.** A MAJOR names the fact and the parameter (`fn` now
   escapes), and, as a refused build's error does, where in the new body it
   comes from.

### OW32.5 · For Gilbert

1. **All six facts, and the two written marks, are compared and printed.**
   The two piece 6 left out are §OW6's own semver paragraph, and the
   commonest of the six. *Leaning: yes.*
2. **A version's facts are always recomputed by the running checker**, both
   versions, and `docs.json`'s facts are what the checker that wrote them
   said, for a reader, never read back by `diff`. "Recorded in the package's
   interface" in D929, D930 and D935 becomes this. *Leaning: yes;* the 35
   functions one rule change moved are why.
3. **`diff`, `bump` and `validate` always check both versions**, two runs
   each, since no signature says which bodies changed a fact. *Leaning:
   yes,* at about 1.5 s a version cold.
4. **The facts printed under a signature in words**, only those that hold,
   each by its parameter's name (§OW32.4's list), and `docs.json`'s field
   holding them by parameter index. *Leaning: yes; the wording is yours.*
5. **`@affine` added to an exposed type is MAJOR, removed MINOR; `taken`
   likewise.** *Leaning: yes.*

## OW33 · The facts in the docs and the diff, built (2026-10-26)

Gilbert took all five of §OW32.5's leanings, and left the wording to us.

- **D970 · An exposed function's interface is six inferred facts and two
  written marks**: a function parameter that escapes (D929), a borrowed
  result (D930), a type parameter kept twice (D935), a callback lent its
  argument (D936), a parameter taken whose type is affine or holds a type
  variable, and a callback that may run more than once (F4); and `taken`
  and `@affine`. `taken` is the taken fact written down and held to it
  (D965), so it is compared as that fact; `@affine` from the type.
- **D971 · A version's facts are always computed by the checker that runs**,
  both versions; the facts a `docs.json` holds are what the checker that
  wrote it said, for a reader, and nothing reads them back. "Recorded in the
  package's interface" in D929, D930 and D935 means this.
- **D972 · `geng docs`, `diff`, `bump` and `validate` check the package
  they document or compare**, in two runs of the binary as a checked build
  is: the first stages each version with its dependencies' Core for the
  ownership checker, and the second is given the facts.
- **D973 · The facts are printed in words under a signature**, only those
  that hold, each parameter by its name (a pattern by its place, "its 1st
  argument"), and `docs.json` holds them as an `ownership` list by
  parameter index. The words: ``takes `acc` ``, ``keeps `fn` after it
  returns``, ``answers a borrow of `array` `` (with its field path when it
  has one), `may keep a value of type a twice`, ``lends `fn` its 1st
  argument to look at``, ``may call `fn` more than once``.
- **D974 · Every fact restricts a caller, so a version that gains one is
  MAJOR and one that loses one MINOR**, `@affine` added MAJOR and removed
  MINOR. A fact is matched by its parameter's index, so a renamed parameter
  is the same fact, and a type parameter by the renaming the type comparison
  found.

### OW33.1 · What was built

| where | what |
|---|---|
| `Geng.Own.Check` | the `I` line: each exported definition's facts as tokens, `escapes:0:fn`, `borrows:1:array:path`, `keeps-twice:a`, `lends:0.1:fn`, `takes:1:acc`, `uses-many:0:fn`, written only when one holds; a record keeps it with the module's other lines |
| `Gren.Docs` | `Value`'s `[Fact]`, read from `I` lines (`withFacts`), written and read as `ownership` in `docs.json`, and in words (`factWords`) |
| `Deps.Diff` | a value of an equivalent type takes the larger of its refinement verdict and `ownershipVerdict`; a union compares `@affine` |
| `Generate.packageOwnStage` | a package's modules and its dependencies' Core staged for the checker, as a build's `ownStage` does |
| `Deps.Refinements.decide` | the first run of `diff`, `bump` and `validate` always stops, each version staged under `old` and `new`; the second reads `GENG_OWN_FACTS` |
| `terminal/Docs.hs` | `GENG_OWN_STAGE` builds quietly, stages and stops; `GENG_OWN_FACTS` writes the documentation with the facts |
| `terminal/Package/Diff.hs` | a value's facts under its signature, `@affine type` |
| `Terminal.Own` | `interface`, a staged package's `I` lines from the checker's worker; `docs`, `geng docs`'s two runs |
| `Terminal.Refine.compareVersions` | each version's facts to `facts/old.tsv` and `facts/new.tsv`, and the checker's records used (`GENG_OWN_CHECKER`) |
| `corpus/own/semver/` | `major`, `minor` and `patch`, each two versions of a module; `harness/own.py` runs `diff`, `bump`, `validate` and `docs` on each |

`major` gains one of each fact, `@affine` and a `taken`; `minor` is `major`
backwards, every fact lost; `patch` rewrites four bodies and renames every
parameter and a type variable with the same facts, and is "No API changes
detected". `docs.txt` pins each case's `ownership` lists, and `bump` says
2.0.0, 1.1.0 and 1.0.1.

### OW33.2 · Measured

- **The `I` lines move nothing else.** `measure.py run` before and after over
  the 46 builds: 495 lines more, every one an `I` line, and no other line
  moved. `corpus/own`'s cases' `lines.txt` are unchanged, since an
  application's `Main` exposes only `main`.
- **What the docs say is what the survey counted.** `geng docs` in
  `packages/url` gives 14 of its values facts, the 35 functions less the 21
  §OW32.3 found with none.
- **The cost**, warm, by the CLI as it was and as it is: `geng docs` in
  `packages/url` 0.24 s before and 0.53 s after, 1.38 s the first time, when
  the dependencies are checked and their records written. `geng package diff`
  on `major` takes 0.66 s warm; it was one run of the binary before unless a
  refinement changed, and is two now (D972).
- `refine.py`'s semver and package cases print the same: none of their
  functions has a fact. `own` holds 17 cases.

### OW33.3 · What it leaves

- **The binary run by itself has no facts**: `geng docs` writes none and
  `diff` compares none, as §OW27.7's unchecked binary builds unchecked.
- **`validate` does not refuse a version for its ownership violations**
  (§OW27.7); the check it now runs on both versions finds them, and an error
  for them is the register's item still.
- **An exposed operator** is documented by the function it names, whose
  facts a `Binop` does not carry; as §RF29.3 found for refinements.
- **A fact says how a function is written** (§OW32.3's `Array.all`), so a
  rewrite can be a MINOR or MAJOR change; registered.

**The gates.** All sixteen a non-syntax change needs pass on the first run:
`own` 17 cases, `refine` 16 and `oracle` 9,085 questions as they were,
`suites` 41, `run` 3,852 case-runs with its 58 known divergences, `optimize`
675 with 4, `scaling` 989 series with its 87 expected flags and no failure,
and `core-golden`, `wire`, `cache`, `embed`, `beam`, `native`, `fmt`,
`proto` and `resolve` as they were. The fork's 434 unit tests pass.
`fmt-fuzz` is not run: no syntax changed. Of the fork's Haskell, the files
ormolu found unformatted before this change (`Generate.hs` and three of
`terminal/Package/`) are left as they were, and the rest are formatted.

**Next**: piece 7 of §OW16.6, the runtime (§OW16.5): D916, then D903's
handle out natively and on node.

## OW34 · The runtime: a survey (2026-10-26)

§OW16.6's piece 7, surveyed before it is built: what writing a builder in
place with no record would change, what it buys, what D916 asks first, and
what still makes an array transient without the checker having seen it.
Nothing is built. The fork is at `bb7ef72b`, `core` at `2457d83`, puritty at
`12e61ef`; the measuring patch is `bench/unique/inplace.patch`, which is
`unique.patch` (§UQ3) with two switches added, below.

### OW34.1 · What there is

- **Natively** a builder is D903's handle (`geng.h`'s `geng_transient`,
  `geng_prim.h`'s `TransientOp`): an owner writes in place and is passed
  on to a new 48-byte handle, the old one keeping the item it replaced;
  a passed or frozen handle copies before it writes; `depth` bounds what
  an old handle keeps alive, and an owner a collection has seen copies a
  pointer buffer under 1 MiB once (`epoch`, `GENG_TR_COPY_SEEN`).
- **On JavaScript** the same, `_ArrayPrim_Transient` in
  `Generate/CoreJS/Prim.hs`, with no epoch.
- **On the BEAM** a builder is a persistent tree; nothing changes there.
- **`Bytes.Transient`** already writes in place with no record (D233):
  nothing in it is D903's.
- **Who makes an array transient.** `core`'s `Array.Transient`,
  `Array.Builder` and the modules that use them, all checked (D963), with
  D939's three functions below the rule; and **`Core.Pass.ArrayTransient`**,
  which turns an `Array` a loop only appends to into a transient after the
  checker has run (`arraypop` by default natively and on node, `arraytr`
  when `GENG_CORE_PASSES` names it). Its header says what that pass relies
  on: "a cost rule, not a safety rule … a version used twice costs a copy,
  never a wrong answer, and nothing here checks that a version is used
  once." The checker sees an `Array`, which is not affine, so it says
  nothing about what the pass makes of it.
- **Passes that move a binding.** `Core.Pass.FloatIn` moves a `let`
binding later when evaluating it writes nothing (D878–D884); a read of a
builder writes nothing, so it may be moved past a write of the same
builder. The checker reads Core as lowered, in written order (D941), and
accepts a read before the write.
- **What builds unchecked.** `GENG_UNCHECKED_OWNERSHIP`, set by
  `bench/sweep/sweep.py` for `fmt-wide` (`gren-format-lib` at `f5f596f`,
  whose parser keeps a builder in its payload under backtracking, on
  purpose, §OW27.5) and by `bench/own/measure.py`, which dumps Core and
  runs the suites; and the binary run without the CLI (§OW27.7). Every
  harness and bench build goes through the CLI's `node app`.

### OW34.2 · In place, measured

The patch's mode `-DGENG_TR_UNIQUE` (§UQ3): a write goes into the handle's
own buffer and answers the same handle, no record and no depth, growing or
copying only when there is no room or the buffer is not the handle's; a
pointer buffer under 1 MiB that a collection has seen is copied young once,
D903's rule. `-DGENG_TR_NOCOPY` drops that copy. On JavaScript the same
mode is `bench/unique/jsinplace.py`, which rewrites a built program's
`_ArrayPrim_tr*` functions.

**puritty's builder screen** (`probes/geng/core`, `Hot.geng` on the
exchange, §UQ14), ms, least–most of five runs, every checksum the same:

| input | D903 | in place | D902's budget |
|---|---:|---:|---:|
| `cup` | 129–150 | 96–99 | 56 |
| `gitlog` | 203–207 | 154–160 | 132 |
| `ls` | 155–158 | **103–106** | 124 |
| `cursor_motion` | 60–61 | 47–50 | 28 |
| `dense_cells` | 59–63 | 55–60 | 28 |
| `light_cells` | 36–39 | **18–20** | 24 |
| `scrolling` | 272–276 | 232–235 | 42 |
| `bottom_region` | 230–235 | 187–190 | 37 |
| `bottom_small_region` | 270–274 | 182–186 | 132 |
| `fullscreen` | 45–47 | **28–29** | 45 |
| `top_region` | 239–242 | **198–203** | 223 |
| `top_small_region` | 420–422 | 276–279 | 125 |
| `unicode` | 59–61 | 49–52 | 25 |

1.1–2.0× faster, and 4 inputs of 13 within D902's budget where D903 meets
at most `fullscreen`, at 45–47 against 45. The region scrolls §UQ14 lost on
the exchange are faster than before it too (`bottom_region` 204–217 then,
187–190 now; `top_small_region` 333–337, 276–279): its two writes are
stores.

**A pointer builder of N boxes written 20 million times at scattered
indices with fresh boxes** (`bench/unique/big/`), ms, three runs:

| N | buffer | D903 | in place |
|---|---:|---:|---:|
| 16,384 | 128 KB | 302–328 | 112–118 |
| 65,536 | 512 KB | 364–371 | 146–147 |
| 262,144 | 2 MB | 369–379 | 355–363 |
| 1,048,576 | 8 MB | 449–459 | 411–421 |

On node, the same probe with 5 million writes: 74–84 ms against 40–46 at
16,384, and 156–221 against 173–195 at 262,144, level within the noise.
A large buffer's writes are cache misses whatever the runtime does.

### OW34.3 · D916, measured

D916 asked the barrier to merge remembered slots before anything writes old
buffers in place past D903's copy once a collection, and to measure first a
pointer buffer over 1 MiB, which D903 already writes with an entry a write.

| | `bottom_small_region`, ms, least–most of five |
|---|---:|
| in place, D903's copy kept | 182–186 |
| in place, no copy | 10,019–11,420 |
| no copy, the remembered set sorted and merged at each collection | 2,882–2,985 |
| no copy, a slot remembered once by a hash set at the barrier | 360 (one run) |
| D903's copy kept and the hash set | 185 (one run) |

`perf`: with no copy, 70% in `forward` and 27% in `minor_scan` (§UQ5's
7.4 s, again); sorting, 63% in the sort; the hash set, a third in its
probe, since every row written into an old screen is a barrier hit, where
the copy keeps the screen young and the barrier's first test fails.

The large buffer: at 262,144 and 1,048,576 boxes, scattered (above) or
written over a window of 64 or 4,096 slots again and again, in place is
level with D903 or faster, with the copy (which a buffer that size does not
take) or without; no row of it is pathological. The hash set adds 15–45% to
every scattered row there (at 262,144: 511–524 against 349–363).

So **the copy once a collection is the cheapest merge measured, and piece 7
keeps it**: the handle keeps `epoch`, and nothing writes old buffers in
place past what D903 does. D916's condition is not met by piece 7, and a
card table stays what it was, the answer if a program makes the copy cost
(a screen over 1 MiB written row by row).

### OW34.4 · What the checker does not see

**The array pass.** `harness/run.py` on `geng-hs`, `geng-c` and
`geng-c-gc`, with every builder written in place (the mode made the
default natively and the JavaScript rewritten in `Prim.hs`, the compiler's
own front end built that way too): 963 case-runs, the two known
`let-generalized-log` divergences, and **one case failing on all three**,
`accept/array-transient`'s "pop what a push made":

```
let grown = Array.pushLast (next i) acc in
... when Array.popLast grown is Just { last, initial } ->
        Array.pushLast (last + Array.length acc) initial
```

`arraypop` takes the loop, and in place `Array.length acc`, read after the
push, sees `grown`'s length. A version grown twice fails the same way,
natively and on node, `arraypop` and `arraytr` alike (a scratch probe:
`1 2 1003 1007 1007 1007 7` where `1 2 1003 8 1007 8 7` is right). Every
other case, `builder-runs` and `builder-stale` among them, answers as it
does today, since the checker refuses what D903 was there for.

What making the pass a safety rule would cost: over the compiler's CLI
build, `GENG_ARRAYTR_CENSUS` has the pass take 7 loops (refusing 136), and
none has a `let` that grows its version twice. Whether any reads a version
after growing it the census does not say.

**The passes that move a binding.** `harness/suites.py` the same way:
39 of 41 suites pass, and `core`'s fails on node and natively, one test of
971, "an array `toArray` handed out of a copy does not change":

```
builder = Builder.fromArray [ 1, 2, 3 ] |> Builder.pushLast 4
frozen = Builder.toArray (Builder.copy builder)
_ = Builder.set 1 7 builder
```

`frozen` reads `[ 1, 7, 3, 4 ]`. The checker accepts it, rightly: the copy
is read before the write, in the order written. `FloatIn` then moves
`frozen` into the `let`'s body, past `_`, since evaluating it writes
nothing, and in place the copy reads the write. With `floatin` left out of
`GENG_CORE_PASSES` it reads `[ 1, 2, 3, 4 ]` (`bench/unique/order/`). Every
other suite, the compiler's front end, the formatter's and `gren-toml`'s
among them, passes, as the front end that built them did, built in place
itself.

So the checker's verdict is about Core as lowered, and **two passes after
it change what it was about**: `ArrayTransient` makes a builder the
checker never saw, and `FloatIn` reorders a builder's uses. The other
passes keep each binding's evaluations and their order (`Float`'s
"changes no evaluation and no binding", `Inline`'s copies of a body at a
call, case-of-case's copies into branches that run one at a time), read
from their headers, not measured.

**Unchecked builds.** `fmt-wide`'s parser is §UQ5's case: built in place
it reads a module wrongly (`Different number of imports: 1 vs 2`), and its
scaling series would measure that.

### OW34.5 · What piece 7 would be

1. **The passes hold to the checker** (first). `FloatIn` does not move a
   binding that names a local whose type is affine, as it does not move
   one that names a local that may hold a function (D880's
   `holdsFunction`). `Core.Pass.ArrayTransient` becomes a safety rule: a version, and
   each name bound to it or to a growth of it, used once on every path,
   and `Array.length` of it read only before it is grown. Held by
   `accept/array-transient` with the in-place runtime, and by the census:
   the loops taken over the CLI, the corpus and the suites, before and
   after, each one refused explained. And a gate that says they hold: the
   checker run over the Core the passes answer, a transient affine there,
   must refuse nothing it accepted before them.
2. **Natively**: `geng_transient` keeps `live`, `epoch`, `owner` and the
   buffer, and two states, owner and frozen (an `Array`'s, or one
   `toArray` handed out, copied at its first write). A write stores and
   answers the same handle. Records, `depth`, `RANGE`, the rebuild and the
   walk go; so does `bench/unique/`'s mode, which is then the runtime.
3. **On JavaScript**: the same, with no epoch.
4. **Unchecked builds** (§OW34.6's question 3).
5. **The documents**: `Array/Transient.geng`'s and `Array/Builder.geng`'s
   doc comments, which promise a non-linear use stays correct; `core.md`'s
   C7; `user/memory.md`; puritty's `Hot.geng`, whose comment says the
   same; `m3-pushlast.md` §PL5's cost rule.

The gates then: `own`'s new oracle, `run`, `optimize`, `suites` (`core`'s fuzz of every older
builder against an `Array` is a persistence test and goes or becomes
`copy`'s), `native`, `embed` and `scaling`, whose builder probes move.

### OW34.6 · For Gilbert

1. **D903's copy once a collection stays**, and D916 is not built before
   piece 7: it is the cheapest merge measured (182 ms where a hash set
   takes 360 and nothing 10,000), and with it nothing writes old buffers
   in place past what D903 does. *Leaning: yes.*
2. **The passes after the checker hold to it, and a gate says so**, before
   the runtime changes: `FloatIn` moves nothing that names an affine local,
   `ArrayTransient` becomes a safety rule (a version used once on every
   path, its length read before it grows), and the checker is run over the
   passes' Core as an oracle of the two. They are the only things the
   in-place runtime broke, a corpus case and a `core` test. *Leaning: yes.*
   The other way, keeping D903's handle for the pass's transients, keeps
   all of D903's code for a pass that takes 7 loops in the CLI, and does
   nothing for `FloatIn`.
3. **An unchecked build stops making programs.** `GENG_UNCHECKED_OWNERSHIP`
   would only stage and dump (what `measure.py` needs), and the binary run
   without the CLI would refuse to generate code, rather than build a
   program that may answer wrong. `fmt-wide` keeps its
   old commit with D923's change to the parser's comments carried as a
   sweep patch, if it applies there, so that it is checked and still
   measures the parser it was chosen for; if it does not, the canary moves
   to the first commit after D923. *Leaning: yes;*
   it is D963's "every build is checked" made a rule.

## OW35 · Gilbert's answers to §OW34, and piece 7 built (2026-10-26)

Gilbert took all three of §OW34.6's leanings.

- **D975 · D903's copy once a collection stays, and D916 is not built
  first.** Natively a buffer of pointers of at most 1 MiB that a minor
  collection has seen is copied young at its next write, once a collection;
  nothing writes old buffers in place past what D903 did. D916 stays
  registered, for a program the copy costs.
- **D976 · The passes after the checker hold to it, and a gate says so;
  then a builder is written in place with no record**, natively and on
  JavaScript. `FloatIn` moves no binding past another use of an affine
  local it names;
  `ArrayTransient` refuses a loop whose copy uses a transient after giving
  it up; `harness/own.py` runs the checker over the passes' Core.
- **D977 · Nothing builds a program the checker refuses.** The binary run
  without the CLI refuses to generate a program, and
  `GENG_UNCHECKED_OWNERSHIP` goes. Answered as "only stage and dump", it
  had nothing left to do: a refused build has written its Core
  (`GENG_DUMP_WIRE`, `GENG_DUMP_PASSED`) and its report before the check
  refuses it, which is what `bench/own/measure.py` reads. `fmt-wide`'s pins
  at `93e6954` and `f5f596f` are refused for more than D923's builder (the
  formatter's `ctx` first), so the canary moves to the first commits after
  D923 the checker accepts, `compiler-common` `b7db1f1` and `gren-format-lib`
  `b7beca0`.

### OW35.1 · What was built

| where | what |
|---|---|
| `geng.h`, `geng_prim.h` | `geng_transient` is `live`, `state` (owner or frozen), `epoch`, `owner` and the buffer: 24 bytes where it was 48, made once by `tr_new` or `tr_from_array`. A write stores and answers the same handle; `geng_transient_writable` copies only when the buffer has no room, holds another shape, is frozen, or is one of pointers under 1 MiB a collection has seen. Records, `depth`, `PASSED`, `RANGE`, the rebuild and the walk are gone |
| `Generate/CoreJS/Prim.hs` | `_ArrayPrim_Transient` is `live`, `state` and the array; `trOwn` copies a frozen one's array at its first write |
| `Core.Pass.FloatIn` | `affine`, the types declared `@affine` and those holding one, and `holdsAffine`: a binding that moves may not name a local whose type can hold one when a later binding or the body names it too (`affine-value` in the census). A binding that goes unread is still dropped, and one whose transient nothing else names still moves |
| `Core.Pass.ArrayTransient` | `linear`, over the copy a loop would get: each transient, and each field of a record that holds one, read (`tr_length`, `tr_get`) only while live and used otherwise at most once a path, in Core's order; a field holding no transient read whenever; an update giving up only the fields it does not replace; nothing of it in a lambda, join or recursive group. A safety rule now, as D583's is |
| `Generate.refinementCut`, `Exit` | a program build that no CLI holds (no `GENG_OWN_CHECKER`) is refused, `OWNERSHIP NOT CHECKED` |
| `Terminal.Refine.refuseWith` | no switch lets a refused program through |
| `harness/own.py` | every accepted case built a third time with `ORACLE_PASSES` and its passed Core checked: no violation. `passes-order` and `passes-array`, the two shapes §OW34.4 found |
| `core`'s `Array.Builder`, `Array.Transient` | their costs as they are now: no "older builder", no copy on a shared one |
| `bench/sweep` | `fmt-wide` checked, at its new pins |

**The oracle catches what it is for.** With `FloatIn`'s new refusal taken
out for one build, `passes-order`'s passed Core gives `V … frozenOf builder
read-after`; with `ArrayTransient`'s `linear` taken out, `passes-array`'s
gives `twice` in `grow$at` and `popBack$at`; with both in, nothing. The
checker does not read `case`'s and `tailcall`'s joins (it reports
`read-after` in `copyRange`'s loop, which is linear), so the oracle stops at
`floatin`; the passes after it change a loop's shape and not its order.

**What the passes give up.** The first form of each was stricter than it
needed to be, and core-golden said so. `FloatIn` refusing any binding that
named an affine local kept `accept/float-in`'s unread `tr_new`–`tr_fill`–
`tr_to_array` chain, and stopped `local-constrained`'s and
`refinements-checked`'s `tr_to_array` moving into the branch that reads it;
none of those transients is named anywhere else, and with the rule above all
three are as they were. `linear` first gave up a record at an update's base
and at any field read, which refused `accept/array-transient`'s
`gluedField`, `{ acc | out = Array.pushLast i acc.out }` with `acc.count`
read after the push; by field it is taken again. What the pass refuses that
it took is `accept/array-transient`'s `pushPop`, "pop what a push made",
the loop that answered wrong, and `passes-array`'s two. Over the compiler's
CLI build it takes the same loops as before.

### OW35.2 · Measured

**puritty's builder screen**, the same inputs and build as §OW34.2, ms,
least–most of five runs, every checksum the same:

| input | D903 | piece 7 | §OW34.2's mode | D902's budget |
|---|---:|---:|---:|---:|
| `cup` | 129–133 | 91–92 | 96–99 | 56 |
| `gitlog` | 204–217 | 135–137 | 154–160 | 132 |
| `ls` | 154–159 | **80–85** | 103–106 | 124 |
| `cursor_motion` | 60–62 | 44–45 | 47–50 | 28 |
| `dense_cells` | 59–65 | 54–55 | 55–60 | 28 |
| `light_cells` | 36–38 | **12–13** | 18–20 | 24 |
| `scrolling` | 273–275 | 220–222 | 232–235 | 42 |
| `bottom_region` | 228–235 | 173–175 | 187–190 | 37 |
| `bottom_small_region` | 270–273 | 171–172 | 182–186 | 132 |
| `fullscreen` | 45–47 | **21–23** | 28–29 | 45 |
| `top_region` | 238–243 | **183–184** | 198–203 | 223 |
| `top_small_region` | 419–423 | 256–261 | 276–279 | 125 |
| `unicode` | 59–61 | 47–49 | 49–52 | 25 |

1.1–3.0× faster than D903, and faster than §OW34.2's measuring mode on
every input: the mode kept D903's 48-byte handle and its tests on every
write, where the handle is now 24 bytes and a write tests one owner. `gitlog`
is 3–5 ms over its budget; the four in budget are §OW34.2's.

**`bench/unique/big/`**, natively, ms, three runs: 103–109 at 16,384 boxes
(D903 302–328), 160–168 at 65,536 (364–371), 339–346 at 262,144 (369–379),
400–416 at 1,048,576 (449–459). On node, five runs: 43–50 ms at 16,384
against D903's 77–113, and 183–269 against 179–213 at 262,144, level within
node's noise.

**The gates.** All sixteen a non-syntax change needs pass, on the second run.
The first run failed four, each this change's: `native`'s primitive table
read the transient a write was given after the write (`tr_reverse` read the
older handle, and the four run rows answered what it still held), D903's
persistence, which nothing may do now, so `gen.js`, `check.c` and
`check.erl` read the array instead and answer the written array alone;
`refine`'s `core` report, every goal the same and `Array/Builder.geng`'s
moved by its shorter doc comments; and `core-golden` and `fmt`, which
compares against it, by the stricter first forms of the two passes above
and `core`'s two digests. Then: `own` 19 cases with the oracle, `suites` 41,
`run` 3,852 case-runs with its 58 known divergences, `optimize` 675 with 4,
`scaling` 989 series with its 87 expected flags and no failure (`fmt-wide`
checked at its new pins), `core-golden` 208 items, `array-transient`'s
`pushPop` no longer a transient and three digests moved, and `wire`,
`cache`, `embed`, `beam`, `native`, `fmt`, `proto`, `resolve`, `refine` and
`oracle` as they were. `fmt-fuzz` is not run: no syntax changed.

### OW35.3 · What it leaves

- **The oracle stops at `floatin`.** The checker does not read the joins
  `case` and `tailcall` make; those passes are held by reading them, not by
  the gate.
- **A screen over 1 MiB of pointers** is written in place with an entry a
  write; §OW34.3 found that level, and D916 is its answer if a program shows
  otherwise.
- **`bench/memory`'s `unique` variant** is now the stock program; kept so
  that §UQ3's column can be built again.
- **D913's analysis** is not built for builders (D926); the checker is what
  makes a write a store.

**Next**: M4's ownership work is done to §OW16.6's last piece. What follows
is the register's.

## OW36 · `validate` refuses what the checker refuses (2026-10-26)

§OW27.7 left `geng package validate` unchecked for ownership, and §OW33
made it check both versions for their facts without turning the new
version's violations into a refusal. It does now: `Terminal.Refine.
compareVersions` takes `refuseOwnership`, which only `validate` sets, and
then checks the version staged under `new` as a build is checked and
refuses it with the errors a build of it would get (`refuseNewVersion`).
`diff` and `bump` compare and report as before: they publish nothing.

`corpus/own/semver/refused` is a version 1.0.1 that adds a function writing
one builder twice: `diff` says MINOR, `bump` 1.1.0, and `validate` gives
the `OWNERSHIP` error a build would and exits non-zero. `own` holds 20
cases.

## OW37 · A primitive that stores a value many times (D1016, 2026-10-29)

`m4-puritty.md` §VA43's survey found a builder of builders whose rows were
one buffer. The probe's erase was `Builder.fill pf (pf + run) (blankRow {})
s.rows`, and a character printed after it showed in every erased row. The
checker accepted it. §OW14 had named the case: `Array.repeat` and
`Builder.fill` reach `tr_fill`, "which the census reads as using its value
once and which stores it n times", and a checker would have to read a
primitive's duplication from the primitive. D935's inference was built, and
it reads `tr_slice` and `tr_append_slice` as keeping their element twice
(§VA16, D996). `tr_fill` was not among them, so the inference saw one use.

A program that fills three slots with one row, then writes through slot 0
and reads all three (`bench/compare/va43/fill-aliases.geng`), measured on
each backend:

| backend | `fill` | `repeat` |
|---|---|---|
| native (`geng-c`) | `7 7 7` | `7 7 7` |
| JavaScript (`geng-hs`) | `7 7 7` | `7 7 7` |
| the BEAM (`geng-beam`) | `7 0 0` | `7 0 0` |

So the program meant `7 0 0`, two backends answered something else, and
they disagreed with the third.

- **D1016 · `tr_fill` and `tr_copy_within` keep their element twice, and
  `moveWithin` keeps what it keeps.** `Geng.Own.Check.prim` adds each
  primitive's element type variables to what its function keeps twice:
  - `tr_fill`, since it stores one value in every slot of its run;
  - `tr_copy_within`, since it copies elements over others and leaves them
    where they were.

  `Builder.moveWithin`, one of the three definitions written below the
  borrow rule (D928, D939), keeps what its body keeps twice. Before, the
  trusted path dropped it with everything but its writes. `update`'s and
  `swap`'s reads of the element they take out stay trusted: that is the
  exchange D913 built them for.

  So `Array.repeat`, `Builder.fill`, `Builder.copyWithin` and
  `Builder.moveWithin` are refused at an affine element type. The refusal
  is D935's, at the call, and names the function. `Array.initialize`, which
  makes each element, and `swap` and `rotate`, which move elements without
  copying them, are not refused.

`corpus/own/fill-rows` holds it. Its program uses all four functions on a
builder of builders, each refused, and `swap` accepted beside them.

**What it takes from programs.** puritty's probe filled rows with one
blank row, and it moved them with `moveWithin`, leaving D913's hole rows,
which are made fresh at each use but stored in every vacated slot. Both are
refused now. The probe no longer does either: H4 (`m4-puritty.md` §VA43)
keeps its cells in one builder of `Int`s, where `fill` and `copyWithin` are
what they look like. `docs/user/affine.md`'s table of refusals has the four
functions, and its advice for moving rows names `rotate` and `swap`.

**The gates.** The other fifteen pass unchanged. In `own`, two cases move,
each as D1016 says:
- `own/d903-runs`, the record of what the checker refuses in D903's
  stale-read program, has one refusal more. Its row of row builders moves
  rows with `copyWithin`, which leaves the rows it copied where they were.
  Its comment says so, and the comment's two lines move the rest of its
  record.
- `own/semver/refused`'s `Refined.filled`, which fills an array with a value
  of its type parameter, now says `keeps-twice: a` in `geng docs`.


## OW38 · `moved` is renamed `taken` (Dnene18, 2026-11-07)

Gilbert chose the word on 2026-11-07 (Dnene18, `open-items.md`): `taken`
says what the function does to the value, and Rust's word brought Rust's
default, which is the reverse of Geng's. No one uses Geng yet, so nothing
is migrated; the old word is refused with what to write, as D359's number
suffixes are.

**What changed.** Everything that means the mark:

- **Both parsers** read `taken` where they read `moved` (the Haskell
  parser's `Keyword.taken_`, `compiler-common`'s `namedHead`). It is still a
  word only before a name, so `(taken : Int)` names a value `taken` (D942).
- **The old word is refused.** `(moved b : T)` is `MOVED IS NOW TAKEN` from
  the Haskell parser, at the word, with the form to write, and
  `RetiredMoved` from `compiler-common`'s. Both look ahead for `moved`, a
  name and a colon, so `(moved : Int)` is still a name.
  `reject/moved-retired` holds the report; `compiler-common`'s suite has a
  test of each.
- **The errors**: `MISPLACED MOVED` is `MISPLACED TAKEN`, and the ownership
  checker's kinds are `not-taken`, `taken-looks` and `taken-plain`, its
  hints saying `(taken name : …)`. `reject/moved-misplaced` and
  `moved-misplaced-alias` are `taken-misplaced` and `taken-misplaced-alias`.
- **What the compiler writes**: printed Core and `geng diff` say `taken `,
  and `geng docs`' JSON has `"taken": true` on a named entry.
- **The wire format**: `Named`'s field 5 in `v7.proto` is `taken`. Its tag
  and type are the same, so no byte of the wire changes, and
  `Geng.Core.V7` is still exactly what `geng protobuf` generates from the
  schema (the `proto` gate).
- **The names inside**, so that a reader of the code meets one word:
  `_ref_taken`, `_namedTaken`, `takenAt`, `TakenMisplaced`, `checkTaken`,
  `takenParams` and the like, in the fork, `compiler-common`,
  `gren-format-lib` (its AST comparison and JSON too) and `core-wire`.
- **Every source that writes the mark**: `core`, the packages, the corpus,
  the benches, puritty, and the user guides and the site, prose included
  where it named the mark (`docs/user/affine.md`). The formatter's
  `Refinements/MovedLayout` test is `TakenLayout`, and its random program
  generator writes `taken`.

What stays: English uses of "moved" (a binding moved into a branch, a git
tag that moved), Rust's own word where this document and the guides
compare with Rust, the naming discussion in D920 and the register, and
puritty's `Page.moved`, which is a page a reflow kept. The matrix test's
construct names (`tyMoved`) key its recorded baselines and stay. Each
design document that writes the mark says once, under its title, that it
was `moved` until this date.

**The gates.**
All nineteen, `fmt-fuzz` among them since the syntax changed. What
moved, each as the rename says:

- `core-golden`: the fifteen cases whose signatures carry the mark print
  `arg 1 taken b` where they printed `arg 1 moved b`, nothing else in any
  `.core` file changing, and the dependency hashes follow `core`'s and the
  packages' sources. Re-recorded.
- `own`: the eleven cases with an `M` line for a marked parameter say
  `taken` in its mark column, and the kinds in the `V` lines are renamed.
- `suites`: `compiler-common` is 486 where it was 484, its two new tests.
- `scaling`: the `fmt-wide` canary pins `gren-format-lib` at `b7beca0`,
  which writes `moved` (D977 moved the pin there). `bench/sweep/sweep.py`
  rewrites the word in a pinned export, the one change such a commit needs
  to build, so the canary still measures that commit's code.
- `fmt`: `reject/moved-retired` says it does not parse, and the
  formatter's `TakenLayout` fixture writes `taken` with odd spacing, a
  comment after it, across a line, and as a plain name.

puritty's core, built with the renamed compiler, gives the same dump of
every bench input and the same count of every `perf.py` case as before
it, to 0.1 M instructions; replay passes 325 of 325 and its unit tests 68
of 68.

## OW39 · A partial application and an unknown primitive keep what they are handed (2026-11-21)

Two of `docs/review-2026-11-21.md`'s critical findings, both accepted
programs that answered wrong:

- **O1.** A call short of the callee's parameters makes a closure that
  holds every argument until it is called, but the walk gave each argument
  the callee's parameter mode: `let f = look2 b` beside a write of `b`
  counted as a look, and `f 0` read the write. A partial application is now
  read as the lambda it makes (`etaExpand`: `f a` with one argument missing
  is `let $a = a in \x -> f $a x`, an argument that is not a name or a
  literal bound outside, since the call evaluates it once), and the lambda
  rules apply: kept while its builder is written, it is refused ("a function
  captures it"). Two places keep the reading it had, since the closure
  lives only for one call there: a pipe's function, which `Basics.apR`
  applies on the spot, and a partial application handed to a parameter the
  callee calls and does not keep (`Array.map`'s, `Maybe.map`'s,
  `Array.foldl`'s), where a lambda borrows what it captures too
  (`Env.piped`). The escape analysis reads an escaping partial application
  as its lambda, and one whose type it cannot read as escaping whole.
  The first version consumed every argument of any partial application;
  puritty was refused at 27 sites (`Array.map (fittedIn s h) panes`,
  `Maybe.map (ownTerm m boxed) m.ssh`) and `core`'s suite at its pipes,
  neither of which this rule refuses. `corpus/own/partial-application`
  holds the refused shape and both accepted ones.
- **O3.** A primitive with no row borrowed every argument, and
  `Task.succeed` and `Task.fail` store theirs: `Task.succeed b` beside
  another use of `b` printed `[2, 1] [2]`. An unlisted primitive now
  consumes; arithmetic, conversions, `BigInt`'s, a string's and `debug_log`
  borrow (`readOnlyPrim`). `corpus/own/primitive-keeps`. A test that every
  primitive of `Geng.Core.Prim` has a row is not written yet.


## OW40 · A borrowed argument is read during the call (2026-11-22)

`docs/review-2026-11-21.md` O2, the last of its critical findings: a call
sequenced each argument where it is written, a place handed to a parameter
that borrows it included, and a later argument's in-place write was then
after the borrow. But a borrow is read by the callee, during the call,
after every argument is evaluated, so the write came first: `grew b
(Builder.pushLast 1 b)` answered 0 for 1. A lambda handed to a call is the
same, since what it captures is read when the callee calls it, and so is a
record whose field a later argument writes (`lenOf t (Builder.pushLast 1
t.x)`, 11 for 10). `app` and `prim` now sequence a borrowed place and a
lambda after the other arguments and after the places the call consumes
(`during`), so each of the three is a read after a use, and refused; read
the value into a `let` first. `corpus/own/borrow-during-call` holds the
three and the `let` that is accepted.

## OW41 · A fixed point that settles or refuses, and a closure kept twice (2026-11-22)

Three of `docs/review-2026-11-21.md`'s high findings (§10 step 5), each a
program that was accepted and wrote one builder from two places.

1. **O4, a fixed point cut short.** A module's facts were iterated to a
   fixed point that stopped at its 41st step and kept what it had, and the
   iteration was Jacobi: every definition read the step before's facts, so
   a fact moved one call a step. A chain of 46 calls whose last writes its
   argument was still "only looks" at the top, and `{ x = f1 b, y = f1 b }`
   was accepted. A step now walks the definitions callees first (`inOrder`
   over the globals each names, `Record.globalsInto`), each with what the
   step already found of those before it, so a chain settles in one step and
   only a cycle takes more. The limit is `64 + 16` a definition, and a module
   that reaches it is refused (`unsettled`, a limit of the checker the
   message says to report) rather than given facts that are not ones; the
   escape summaries' fixed point stops after one step a parameter, past
   which each only grows, and takes every parameter to escape short of it.
   What a definition reads is one view, the step before's facts with the
   imports', each walked definition's key replaced in it as it is walked.
   The first version built that view anew for each definition, five
   unions over the module's facts, and the scaling gate's front end timed
   out on 16,000 declarations: a step was quadratic in a module's size.
   The escape summaries' step reads the same way, callees first: with the
   limit lifted it was still Jacobi, and `source/constraint-chain` (4,000
   generic functions each calling the last) took 4,000 steps over 4,000
   functions, its front end 68 s where it had been 1 s.
   `corpus/own/long-call-chain`.
2. **O6, generic code that keeps a closure twice.** `instantiate` refused a
   generic callee's duplicated variable only at an affine type, and a
   closure that captured a builder is not affine itself:
   `Array.repeat 2 (\x -> toArray (pushLast x b))`, each closure then
   called, gave `[[5], [5, 6]]`. A parameter whose type holds a variable
   the callee may keep twice (`heldVars`: not inside a function's type),
   given a type that may hold a function as written (`holdsFnAsWritten`, a
   type variable left to the caller's callers as `dups` leaves it), is now
   walked in `Many` (`keptTwiceArgs`), and a closure there that captured an
   affine value is `closure-many`. An argument that is affine itself keeps
   its own rules: the first version took every parameter that mentioned the
   variable, and refused `core`'s `appendSlice` of two transients and
   `mergeRuns`' comparison function, so the front end could not build
   itself.
3. **O5, a top-level function made once.** `counter = let b = Builder.empty
   4 in \x -> toArray (pushLast x b)` is one closure, called at every use:
   `counter 1`, `counter 2` gave `[1]`, `[1, 2]`. A top-level value whose
   type is a function is now walked in `Many`, and the refusal names it as
   a top-level value made once. Only a function: walking every value that
   may hold one so, a `Task` like `main` included, refused `main`'s own
   builders, which it uses once when it is made. **Open:** a top-level
   `Task` or record whose closures capture a builder is not held to this.
   `corpus/own/closures-kept-twice` holds the three refusals beside a
   closure that captured nothing affine, one handed to `Array.map`, and a
   function value that captures nothing, all accepted.

The own gate holds 31 cases.

## OW42 · A local's captures read off its walk (2026-11-23)

`docs/review-2026-11-21.md`'s O8: a build's time doubled with each level of
nested local functions. `letIn` walks a `let`-bound value once, and then
`capturesAffine` asked whether it is a lambda that captures an affine value
by walking its body again, in which each nested `let` did the same, so a
local d deep was walked 2^d times. A local nested 16 deep took 14.2 s to
build, its front end 214.6 billion instructions against 12.3 billion with
nothing in it. The first walk already answers it: `lambdaWith`'s uses are
the lambda's captures, each place from around it that it uses, and
`capturedAffine` reads them, a lambda (through `ETyLam`, as before) that uses
a place holding leaves or a closure.

The two were run side by side first, the build crashing where they
disagreed, over the `own`, `refine`, `run` and `suites` gates and puritty's
build: none did. Then the old walk went. Depth 16 builds in 0.8 s, and 128
in 1.1 s.

What is left is D961's: a local's facts walk it once more with the locals
inside it walked without facts of their own, so a local d deep is walked
d + 1 times, quadratic in depth. The scaling gate holds that as
`source/local-functions`, a local N deep on one line at 32, 128 and 512,
expected quadratic. Its front end above an empty program is 2.1, 9.7 and
112 billion instructions, steps of 4.7 and 11.6 against the bound of 24.
The row needed two things the gate did not have (`harness/README.md`,
"How work grows"):

- **The checkers are not in the front end's bytes.** The gate judged the
  `source` family's front end by GHC's bytes (D728), and the checkers run
  in node after it. The old walk's depth 16 allocated 1,305,464,136 bytes
  against the new one's 1,305,413,912, while its instructions were 17 times
  as many. A probe now names the counts its stage is judged on, here the
  front end's instructions.
- **A checked module is not checked again.** D957 keeps each module's
  record in the home by its Core and the checker's fingerprint, so a second
  gate run with the same checker counted no walk at all: depth 512 was 6.6 s
  cold and 0.9 s warm. Such a probe's module gets a value no other run has.

Found on the way, not followed: one line of nested `let`s 1,024 deep stops
`geng fmt` on node (exit 1) and takes the native formatter 2.4 s.


## OW43 · Every primitive's row written out, and held to the table (2026-11-23)

The review's O3 found the checker's primitives decided by default, every
argument borrowed, and §OW39 inverted it: an unknown primitive consumes
every argument. What was left was the test against `Geng.Core.Prim` the
review asked for, so that a new primitive is decided and not defaulted,
and one thing more: the borrowing primitives were still decided by their
names' prefixes (`str_`, `i32_`, `big_` and the rest), so a new `str_`
primitive that keeps what it is handed would have been taken to borrow it.

`Check/Uses.geng`'s `primRows` now names each of the 240 primitives with
its row: every argument borrowed (181), every argument consumed (43), the
first consumed and the rest borrowed (2), or each argument its own mode
(14). It was written from what the prefixes decided, so no primitive's
modes changed. `primModes` reads it, and a primitive it does not name
consumes every argument, as before. `Geng.Own.Check.primitivesUndecided`
is the table against `Geng.Core.Prim.names` both ways, and
`packages/own/tests`, a new suite in `harness/suites.py`, holds it empty:
removing `debug_log`'s row fails it, naming the primitive.


## OW44 · A top-level `Task` or record's closures are made once (review O5, 2026-11-26)

§OW41.3 left this open: a top-level value that is not a function, a `Task`
or a record of functions, was walked once, so a closure in it that captured
a builder was accepted. That value is made once, and its closures run at
every use of it. `corpus/own/closures-in-top-level-values` showed both
cases, built and run:

| program | answered |
|---|---|
| `pushed`, a `Task.map` over a captured builder, run twice | `[[1], [1, 1]]` |
| `ops.add`, a record's function over a captured builder, called twice | `[[5], [5, 6]]` |

Each call wrote the one builder.

**The value's own work is still walked once, and its closures are held to
`Many`.** The walk's `Env` carries `madeOnce` inside such a value.
- A lambda walked under it that captures an affine local is `closure-many`.
  The refusal says it is the value's closure: the function is made once,
  with the value, and may run at every use of it.
- Entering a lambda clears `madeOnce`. A local bound inside the lambda is
  made at each call, and a capture of an outer local makes the outer lambda
  capture it too, so the outer lambda is the one refused.

Two shapes are the value's own work, done once when it is made, and are not
held to it:
- **a lambda applied where it is written** (`onTheSpot`). Its captures are
  used once, now, but `madeOnce` carries into its body, so a closure it
  makes is still refused (`viaSpot`);
- **a `let`-bound function only ever called with all its arguments**
  (`calledHere`). A local kept whole in the value (`stored`), or applied
  short of its arguments (`partly`), is still under `madeOnce`.

The first build had neither exemption. It refused `own/d903-stale`'s
applied lambda and `accept/drop-builder`'s local function, which each run
once while their value is made.

**What holds it.**
- `corpus/own/closures-in-top-level-values` refuses `pushed`, `ops`,
  `viaSpot`, `stored` and `partly`, and accepts `fresh`, `built`, `spot`
  and `calledHere`. The checker before refused none of them.
- The own gate holds 32 cases. The geng-hs corpus and the suites build as
  before.
- puritty builds with no ownership error, and its refine report is
  unchanged.

## OW45 · `g << f` is the lambda it answers (§OW32.3, 2026-11-26)

§OW32.3 registered it: `Array.all fn` is `findFirst (not << fn)`, and the
closure `composeL` answers holds `fn`, so `all`'s callback escaped where
`any`'s, `findFirst fn`, stayed. A lambda that reads a builder was refused
by `all` and accepted by `any`, though the two call it the same way.

**The checker reads a complete call of `composeL` or `composeR` as the
lambda it answers**, `\x -> g (f x)` (`Uses.composed`), in the walk, in
the escape facts (`escWalk`) and where an argument is followed as a lambda
(D928).
- An argument that is a name or a lambda goes in place. A lambda given as
  `f` or `g` is applied there, its parameter replaced: `f`'s by `x`, and
  `g`'s only where it is used once outside a lambda, so nothing is
  evaluated twice. Any other argument is bound by a `let` first, so it is
  evaluated once, where the call was.
- A copy specialization made of either (`composeL$kI4I4I4`) is read the
  same way.

**The passes make one more shape.** Inlining `Array.all` binds `not << fn`
to a local and hands the local to `findFirst`'s loop. A local closure handed
to a function that calls it many times is refused. So a `let` binding of
`g << f` used exactly once, outside any lambda, is read where it is used
(`inlinedOnce`), which Core's lack of shadowing makes exact.

The first version read every function a `let` binds and uses once in
place. That lost the checks a local function has of its own: its `taken`
marks (`own/marks`), its facts (`own/locals`), and the refusal of a partial
application kept in a top-level value (`own/closures-in-top-level-values`).
So it is narrowed to the composition.

**What holds it.**
- `corpus/own/composed-callback` accepts a builder-reading lambda handed
  to `Array.all` and `Array.any`, and to a function of its own written with
  `>>`. Each write is proved, where the old checker refused the first and
  third.
- `keep fn = not << fn` still has its callback escape.
- The passed Core is held too.
- The own gate holds 33 cases. The geng-hs corpus and the suites build as
  before, and puritty builds with no ownership error and its refine report
  unchanged.
- `Array.all`'s published fact moves from `escapes` to `stays`, which
  §OW32.3 already called a MINOR change.

## OW46 · Ownership errors said better: a `let` binding a part, no echo, one arm's places (2026-11-28)

Puritty's MA12 (its `docs/tabs.md` TB28) made the shown tab one field of
`Main.Model`, `session : Tab`. The first rewrite wrote each update
through a binding, `let sh = m.session in { m | session = { sh | … } }`,
and the build was refused with 28 errors, a later version of it with
31. They read as a limit of the
checker on nested records, and were taken for one. They were not: the
same updates written in place, `{ m | session = { m.session | term =
poke m.session.term } }`, are accepted and written in place, and the
rewrite done so left one real error. Three things in the errors hid
that.

**The hint pointed elsewhere.** For a `let` that binds a part,

    stepBranch i m =
        let
            sh =
                m.session
        in
        if i == 0 then
            pass m

        else
            { m | session = { sh | term = poke i sh.term } }

the error named the two places, `m.session` and `pass m`, rightly, and
then hinted `Builder.copy`, which is the hint for a value wanted twice.
What was wanted is that the binding takes `m.session` when the `let`
runs, on every path. An error whose places include a `let`'s binding of
a place, a name, then dots and field names, which is the whole right
side of a binding, now says so and hints at writing the place where the
name is used:
- **the binding is the first use** (`twice`): "A name bound to a part of
  a value takes that part when the `let` runs, before anything in its
  body, so on every path through the body, whether that path uses `sh`
  or not". The hint: write `m.session` where `sh` is used, `{ m.session
  | … }` in an update, or bind `sh` only in the branch that uses it;
- **a later one**, after a piece was taken (`t = poke i m.session.term`,
  then `sh = m.session`): the binding "takes the whole of `m.session`
  … the part used before it too". The hint: an update `{ m.session | … }`
  takes only the fields it keeps;
- **a `read-after`** whose use is the binding: the binding named, and
  the hint is to read through `sh`.
The binding is found in the source, as `excerpt` reads it
(`Error.letPart`): the place alone on its line under `name =`, which
`geng fmt` writes, or between `let name =` and `in` on one line, which
the rewrite wrote. Without a source the error is as before. Writing it
found that `Array.takeLast 3` of a two-word line answers one word, in
stock Gren as in Geng's `core`
(`docs/upstream/core-takelast-past-length.md`), so `letPart` does not
use it.

**The places shown were other arms'.** A `when` whose arms each use a
value is one use, and `altU` kept the count of the arm that uses it most
but the places of every arm, the first four. So an arm that used the
session twice, `TmuxMode.newWindow m.session.tmux` and then `sh =
m.session`, was reported with the four places of the first four arms,
`spawnSelf args m`, `startRenaming m`, `startColoring m` and `reopenTab
m`, of which only one ever runs, and neither of its own. `altU` now keeps
the places of the arm with the larger count, the first arm's of two that
each use it twice, and both arms' when each uses it once, as before, so
that a use after the `when` is shown with one from inside it.

**One refusal was said again up the calls.** A refused function's
parameter is summarized as used more than once (`S … PMany
"read-after"`). §OW27.4 already leaves out a `to-many` against such a
callee, but not a `closure-many`: a record that holds a function, handed
to a caller of the refused function, is "a function that captures `m.b`
… handed to `Main.mid` here, which may call it more than once", though
`mid` calls nothing more than once. In puritty, `Main.Model` holds
functions, so each caller up the chain from one refused function gave
one: `handleOne`, `owned` twice and `handle`, four of the five errors
after the rewrite. A `closure-many` whose callee is a global refused in
the same build is now left out too, as `to-many` is. A top-level value's
`closure-many` and a local function's are kept.

**What holds it.**
- `corpus/own/let-part`: the three shapes, each named, and `stepInline`,
  the form that is accepted.
- `corpus/own/refused-callee`: `bad` reads a builder after writing it,
  `mid` calls it, `top` hands `mid` a record with a function. One error,
  `bad`'s, where the old checker gave two.
- The own gate holds 35 cases, the 33 before with their errors and
  lines unchanged under all three changes. The `own` suite passes.
- Puritty's first rewrite, Main with every update through `sh`, built
  with the checker before and after: 28 errors before, 16 now. The 12
  gone are all `closure-many` echoes. 13 of the 16 name the binding; the
  other 3 are a function capturing `m.session` through a `let` inside
  it, which `captured-and-used` says as before. None hints
  `Builder.copy`, which 11 did. Puritty's Main as committed builds with
  no error.
