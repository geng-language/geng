# M4 · Ownership in Geng's types: a survey (D918)

Status: **started 2026-10-25.** Nothing is built. §OW1 sets out what is
asked; §OW2 the design question the survey turns on; §OW3 the plan of
measurements. Sections are added as each is measured, and stay as written
when work lands below them.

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
