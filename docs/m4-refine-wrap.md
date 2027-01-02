# M4 · Wrapping arithmetic, bit operations and other integer types in the checker

Status: **planned 2026-11-15 (Dgmk5); the probe is run (§WR1); remainders
built in code (§WR4) and in predicates (§WR5, Dgmk6); `==` on records built
(§WR6, Dgmk7); equal calls built (§WR7, Dgmk8); small top-level helpers walked
at each call (§WR8, Dgmk9); what holds each, §WR9; the report as JSON
built (§WR10, Dgmk10); `@candidate` built (§WR11, Dgmk11); `Bitwise` by a
constant built (§WR12, Dgmk12); a case of a constructor bound in place
keeps no dead fallback (§WR13, Dgmk13); `Bitwise.popCount` at every
integer type built (§WR14, Dgmk14); the other integer types built (§WR15,
Dgmk15); how the checker's time grows measured, a conjunction asked one
conjunct at a time, and 300 fields checked natively in 1.1 s (§WR16,
Dgmk16); the checker on the CLI's worker, and a `let` of 1,000 names
checked through the CLI (§WR17, Dgmk17); a chain of 1,000 names, each an
`if` of the one before, checked in 1.7 s natively where 400 did not build
in 600 s (§WR18, Dgmk18); a step of 300 fields and 3,000 names checked
natively in 6.1 s, and the report linear in the step's size (§WR19,
Dgmk19); `Bitwise` by a constant read at every integer type, and its
readings' remainders typed wide enough to be sound (§WR20, Dgmk20); bit
operations between two values surveyed (§WR21); a SAT solver in Geng
chosen for them (Dgmk21) and its prototype measured fast enough (§WR22);
the solver built as `packages/sat` (§WR23); a record update on JavaScript
written as a spread, 5 to 30 times as fast (§WR24, Dgmk22); the
bit-blaster built, its goals answered in at most 11 ms natively but one,
213 ms (§WR25); a question of bit operations between values that the
Omega test does not prove answered by it, with values the program can
have, and held by Z3 as bit vectors (§WR26, Dgmk23); `Bitwise` between
values, shifts by a value and `popCount` in a predicate, each the atom code's
call is (§WR27, Dgmk24); refinements on an array's elements surveyed
(§WR28), and lengths first and elements by a table chosen (Dgmk25); every
array `core` builds says how long it is (§WR29); an array's elements refined
at a signature's arguments and result, read and owed by a table of `core`'s
functions (§WR30, Dgmk26); the elements `map`, `indexedMap` and
`initialize`'s callback makes, the callback walked again for each element
read or owed (§WR31, Dgmk27); a record alias's fields' elements, owed where
a record is built or updated and known wherever one is met (§WR32,
Dgmk28); a `Maybe`'s payload, its element, refined where an array's
element may be (§WR33, Dgmk29), which ends Dgmk25; a fixed-width
unsigned type wider than 64 bits surveyed, bytes against a `BigInt`
(§WR34), and a `core` `BigInt` chosen, each platform's own integer
(Dgmk30); its type, primitives and modules built, `gren-bignum` left, and
every operation at most 160 ns to 512 bits on every target (§WR35); the
checker reading it, a type with no range, its module's functions exact
(§WR36); and `^` between two literals in a predicate, folded where the
predicate is read (§WR37, Dgmk31), which ends Dgmk30; and `2 ^ k` with `k`
a value, an exponent an `Int` at every type, read as code's `pow` with its
facts, and a `BigInt`'s shifts, mask and fit by a width a value names
through it (§WR38, Dgmk32); and a step loop updating a large array
surveyed, an owned builder in place at every size where `Array.set` copies,
and one gap found, a callback's element handed on (§WR39, Dgmk33), and
`Array.set` in a loop's body measured, 2 to 5 times as fast in place
where a loop sets each cell of a row (§WR39.7), and written in place
through the transient (§WR40, Dgmk34), the quadratic shapes report no
longer naming one (§WR41); and the gap closed, an element a callback of
`core`'s is handed known as one of its array's, and a `let`'s constant
read as a top-level one is (§WR42, Dgmk33); and the `BigInt` module's
exact functions in a predicate (§WR43); and a name a pop left read by
`get` through the transient (§WR44); and code's `b ^ k` at a fixed width
owing its type's range, as a `*` does (§WR45); and a `Set`'s elements and
a `Dict`'s keys and values refined, read and owed as an array's elements
are (§WR46, Dgmk35); and a function's own callback promised only its
container's elements, `(x : a where Array.member x items) -> b`, asked
where the function calls it and known in a caller's lambda (§WR47,
Dgmk36); and a function passed by its name, or given some of its
arguments, for a callback `core` hands elements read as the lambda that
calls it (§WR48, Dgmk37); and §WR19's two scans made lookups, a
cone grown from facts indexed by atom and a branch's definitions found by
key, `layers` at 1,000 fields checked natively in 19.0 s where it was
30.9 s, and a fold specializer defect that made the native checker refute
what it proves found and fixed (§WR49, Dgmk38); and the facts the walk
learns indexed as it learns them, so a question costs its cone and
`layers` grows linearly, 1,000 fields checked natively in 12.2 s (§WR50,
Dgmk39); and the elements `mapAndKeepJust`, `mapAndFlatten` and `update`
make, and what `reverse`, `keepIf` and the other keeping functions return
known to be the original's (§WR51); and `BigInt.abs`, `min` and `max`
in a predicate, the comparison holding one split on the choice (§WR52);
and `withDefault` of a `Maybe` a callback made, and `String`'s found
indexes within its count (§WR53); and a `Result`'s `Ok` refined as a
`Maybe`'s payload is (§WR54); and `BigInt`'s divisions' `Maybe`s, and a
square at least 0 (§WR55); and a join's elements where a callback made one
side (§WR56); and `Dict.update`'s values, with four holes found on the way
(§WR57); and a value equal to a container's element one of its members
(§WR58); and a remainder's call operand bracketed, a refutation that
assumes a call's result saying so, and a `pow`'s wrong model asked again
(§WR59); and a record alias's field's element written as a refined alias
(§WR60); and a signature's record's fields' elements, by a field step in
a name's path (§WR61, Dgmk40), and a variant's record's (§WR62); and a
floored quotient by a value known on each side of its divisor's sign, so a
`BigInt` shifted right past its bits is 0 (§WR63); and the last reference cases, each as expected (§WR64); and a goal undecided in a larger problem asked again of the facts nearest it, a product's counterexample made exact, and a product of products bounded (§WR65).**

The refinement checker (`m4-refine.md`, `m4-refine-t1.md`) reads linear
`Int` arithmetic, `//` by a positive literal, `core`'s measures and tag
tests. Code shaped as a state machine (`step : State -> Input -> State`,
with its invariants as field refinements), code over packed binary formats
and code that indexes a ring buffer or a power-of-two table needs more:
indices that wrap (`modBy 8 (tail + 1)`), masks and shifts by a constant,
`==` on records, two calls of one function known equal, and integer types
other than `Int`. This document plans that work, from a probe of what the
checker does today.

Several of these were already on T1's list (`m4-refine-next.md` RX3,
`m4-refine-t1.md` Dnene12: "contracts with `modBy` and constants" is T1's
third piece; type arguments its fourth). The rest are new.

## WR1 · The probe: what is read today

`corpus/refine/idioms-probe`, written by hand, asks five idioms of the
checker as it is (fork `3a0bad5c`, `core` `521b217`):

| Definition | Idiom | Today |
|---|---|---|
| `tick` | a `Bool` counted as `if admit then 1 else 0`, then summed, against a pool's bound | **proved** |
| `update`, `nextCopy` | a copy that lags its source by one update, only while `pending` | **proved** |
| `detailIgnored` | `(if e then d1 else s) == (if e then d2 else s)` is true unless `e` | **proved** |
| `sameStyle` | `{ fg = x, bold = True } == { fg = x, bold = True }` | refuted, the comparison unknown |
| `congruent` | `opaque x == opaque x`, `opaque` top-level and unrefined | refuted, two fresh values |
| `mul` | `a * b == b * a` | **proved**; each product's "stays within `Int`" refuted at 46341, as it must be with no bounds |

The first row is Dnene26 at work (`m4-refine-t1.md` TO19.6): a branch's
facts that reach its value are kept at the merge, so `add == 1` exactly when
`admit`. A Boolean counted as a bit needs nothing new. `sameStyle` and
`congruent` are §WR2's pieces 2 and 3, and their lines in the case's
`expected.txt` move to proved when those are built.

## WR2 · The pieces, in order

Each piece is a checkpoint of its own, with the `refine`, `oracle` and
`fmt` gates; one that touches `core` also runs `run`, `native`, `beam`
and `suites`.

1. **Remainders.** `modBy`, `remainderBy` and `divFloor` at `Int` by a
   literal `k > 0`, in code and in predicates. `modBy k a` is a fresh `r`
   with a fresh `q`, `a == k*q + r` and `0 <= r && r < k` (Euclidean, as
   `Basics`' A11 table has it); `divFloor k a` is that `q`; `remainderBy`
   is truncating, so it takes `divide`'s two sign cases. In code the result
   owes nothing (it is always in range); `a` owes its own obligations as
   today. By a non-literal divisor known positive, only the range
   `0 <= r < k` (the quotient relation would be a product of two values).
   A predicate accepts the three names, and `//`, applied to a literal and a
   term, which the fork's validator, `gren-format-lib` and the `fmt` gate
   (D86) must all agree on. The Omega test's splinters are where the cost
   may show: each remainder brings a quotient. Cases: `corpus/refine/modulo`,
   `ring-buffer`, `ring-size-strengthen`, `packed-counter`.
2. **`==` on records.** Field by field, through nested records, for fields
   of `Int`, `Bool` and records of them; `/=` as the disjunction. A field of
   another type is unknown unless both sides are one value.
   Case: `collapsed-view`.
3. **Equal calls give equal results.** Within one definition's walk, a call
   of a global function (not a parameter, not a `Task`) whose arguments are
   equal linear forms or the same atoms yields one atom, across `let`s and
   branches. Purity makes it sound. Calls known equal only through a fact
   (`b == a`, then `f a == f b`) are left until a case needs them; if they
   are built, as Ackermann clauses, which keep the oracle's queries in
   QF_LIA.
4. **A small top-level function walked at each call.** Dnene56 walks a
   `let`'s function at each call; the same for a top-level function of the
   same module that is not recursive and has no refined result. Never
   across packages: a caller's proofs would then depend on a body that a
   PATCH release may change, which `Semver` (§RF29) does not see.
5. **The report as data.** A JSON form of `GENG_REFINE_REPORT`, one object
   per goal: the goal, its definition, its span, what it is about, the
   predicate as written and as instantiated, the outcome, the counterexample
   and the facts with where each came from. Everything is in `Error.geng`'s
   message already. A documented, versioned interface for tools (editors,
   CI annotations, code generators that rewrite errors in their own terms),
   not a test format. Errors in generated code are mapped back to the
   generator's input by the generator, from this report; Geng gains no
   `#line`-style directive (C5's module-name file table stands).
6. **Candidate refinements.** `@candidate` before a definition makes its
   refinements questions: a refuted one is reported, not an error, while
   every other refinement still refuses the build. **A candidate may not be
   called**, or a refuted result refinement would be assumed at its call
   sites. For tools that propose refinements (from tests, from values seen,
   from heuristics) and keep the proved ones. Case: `progress`.
7. **`Bitwise` by a constant**, in code and in predicates: `and` with
   `2^k - 1` as `modBy (2^k)` (exact for negative values too, two's
   complement low bits being the Euclidean remainder); `and` with another
   constant by its runs of ones; `or`/`xor` with a constant as sums when the
   other side is known non-negative, a range otherwise; `shiftRightBy k` as
   `divFloor (2^k)`; `shiftRightZfBy k` likewise when the value is known
   non-negative; `shiftLeftBy k` as `* 2^k` with its obligation. Protobuf
   tags, UTF-8, RGB565, power-of-two tables (puritty's style cache, TO16.1).
   Case: `bitwise-constants`.
8. **`Bitwise.popCount`** at every integer type, on every target.
9. **The other integer types.** `Int8` to `UInt64` read as `Int` is, each
   with its own range for "stays within". A bare literal in a predicate
   takes the type of what it is compared with; two integer types compared
   in a predicate are refused, as in code. Case: `widths`.
10. **How the checker's time grows** with records of many refined fields and
    functions of many bindings: `bench/refine/wide-records`, generated
    modules at 10, 100 and 1,000 fields, measured as `m3-scaling.md` does
    (time, queries, query size, splinters). Target: 300 fields in under
    10 s natively. Built, §WR16: 1.12 s.

## WR3 · Surveys, after the pieces

- **Refinements on an array's elements.** Not built: type arguments are
  refused (`m4-refine-t1.md` TO15.3). Dnene12's fourth piece, then RX8.3's
  element predicates naming other values.
- **Bit operations between two values**: `and`, `or`, `xor`, shifts by a
  variable, `popCount` in predicates, a flag set's allowed bits, at most one
  flag. Linear arithmetic does not reach these. The lean (Dgmk5) is
  bit-blasting to a SAT solver written in Geng, which keeps RF9's reasons
  (no 40 MB dependency, one answer on every machine), measured first on how
  many such queries the cases make; Z3 stays the oracle. `open-items.md`'s
  model checker for pure state machines (M4, puritty TK4) wants a SAT
  encoding of the same kind, so the two should share it.
- **A fixed-width unsigned type wider than 64 bits** (IPv6 addresses,
  UUIDs, hashes), read by the checker as an exact integer. Representation
  open: bytes (`Array UInt8`, Gilbert's suggestion) or `BigInt`. After
  piece 9. Also: whether a predicate's lexer takes a literal past 2^31
  (`Lin`'s coefficients are `BigInt` already). Surveyed in §WR34.
- **A step loop updating a large array in place**
  (`run n s = run (n - 1) (step s)`, with `s.memory` a plain `Array`): a
  benchmark for `m4-unique.md`'s option C. With an owned `Builder` it is in
  place today (`m4-own.md` §OW35).
- **Facts about order**, a queue returning what was put in, in order:
  `open-items.md`'s sequence item (puritty TK3.4) asks for the same theory.

## Dgmk5 · Remainders, record equality, equal calls, the report as data, candidates, bit operations by a constant, other integer types; surveys after

Gilbert, 2026-11-15, taking the leanings: §WR2's ten pieces in that order,
then §WR3's surveys. Within them: a non-literal divisor known positive gives
only the range; `Bitwise` by a constant is readable in predicates as in
code; equal calls are equal when their arguments are syntactically equal,
with calls equal through facts left to a case that needs them; a bare
literal in a predicate takes its comparison's type; the wide type is
deferred, its representation open; `@candidate` definitions may not be
called; no source directive; bit operations between values are surveyed
before any solver is chosen; same-module top-level functions are walked at
each call.

## WR4 · Remainders in code, built (2026-11-15)

`Check.integral` reads `Integral Int`'s `modBy`, `divFloor` and
`remainderBy`, each taking its divisor first, as `Basics`' instance computes
them:

| divisor | `modBy d n` | `divFloor d n` | `remainderBy d n` |
|---|---|---|---|
| `0` | `n` | `0` | `n` |
| a literal `k` | a fresh `r`, with a fresh `q`: `n == k*q + r`, `r` in `0..k-1` (or `k+1..0` for `k < 0`); by `-1` at a signed type's least value, `q` is that value (§WR66) | that `q` | `n - abs k * (n // abs k)`, by `divide` |
| anything else | `r` on `d`'s side of 0 and nearer it than `d`; `r == n` at `d == 0`; `r <= n` when `n >= 0` and `d > 0` (mirrored for `d < 0`) | fresh, `0` at `d == 0` | `r` on `n`'s side, nearer 0 than `d` and no further than `n`; `n` at `d == 0` |

Dgmk5 said "only the range" for a divisor that is not a literal. What is
built is the range for each sign of the divisor, written as one `or` of
three cases, so nothing is asked of the solver to choose one: a divisor
known positive takes the first, one of either sign keeps all three, and the
counterexample says which (`anySign`, `d = 0, n = -1`). None of the three
owes a "stays within `Int`": none can leave it.

Cases: `corpus/refine/modulo` (18 goals: the cursor, `weekday`, a count
already in range unchanged and one of 16 wrapped, `modBy 1`, by `0`, by a
negative literal, `divFloor` of a negative count, `remainderBy`'s sign, a
slot of a table whose size is only known positive, a divisor of either
sign), and `corpus/refine/packed-counter`: a counter kept in a byte and in
four bits of a packed one, stepped together, proved equal while both stay at
most 12, and refuted with `inByte = 7` when the second is three bits and the
total may reach 15. The `refine` gate passes 43 of 43, the `oracle` gate 38
programs, Z3 agreeing on all 18 and 8 new questions.

## WR5 · Remainders in predicates, and one atom for each (2026-11-15)

A field's invariant can now say `tail == modBy 8 (head + size)`, and a ring
buffer is proved: `corpus/refine/ring-buffer`'s `Ring.apply`, a put and a
take in one operation, keeps every field's invariant and reads in range;
the same with no contract on the operation is refuted with a full ring put
to, one that forgets to move the tail with an empty ring put to, and a
caller in another module that puts without asking for room is refused at
its call (`r.size = 8`). `corpus/refine/ring-size-strengthen` holds the
lesson that a true invariant may need strengthening: `size <= 8` beside
indices modulo 16 is refuted with indices that say empty and a size that
says full, a state no put reaches; tied to the indices,
`count == modBy 16 (tail - head)`, it is proved.
`corpus/refine/remainder-predicates` holds the rest: a pointer pair, `//` by
a negative literal, `divFloor` and `modBy` put back together, `remainderBy`
by `-4` as by `4`, and an even number said with `modBy 2`.

**One atom for each remainder.** §WR4 gave a remainder in code a fresh
value with its facts in the walk's state. A predicate is read with no state
(`term`), as a product is, so a remainder is now an atom named by what it is
of, `r[` its kind, divisor and dividend `]`, as a product is `p[a*b]`
(TO19), and `remainderLemmas` adds what is known of each one a problem
reaches, as `productLemmas` does. Code and predicates make the same atom
for the same remainder of the same sum, so `modBy 8 (p.wptr + 1)` in a
push and the invariant's `modBy 8 (rptr + count)` meet in one problem
without a fact carried between them, and two `modBy 8 x` are one value.
The cone follows a remainder to its divisor's and dividend's atoms as it
follows a product to its factors. Its name holds the two `Lin`s written out,
each atom in them escaped (`%2E` for a dot and the like), so that a
remainder of a product, a product of a remainder or a remainder of a
remainder reads back as made, and so that it holds no space, dot or `|`,
which a measure's name, a field's and an SMT-LIB symbol take as theirs. A
quotient a lemma names, `divFloor` beside `modBy`, is not shown in a
counterexample unless the goal reaches it; the counterexamples of §WR4's
cases lost those lines.

**The grammar.** Both parsers (D86) read `//` as an operator and `modBy`,
`divFloor` and `remainderBy` followed by two operands, each a literal, a
name with its fields, a negation or a parenthesized chain. The fork
resolves them as `Integral`'s methods (`Can.VarMethod`), so the witness is
chosen at the use's type as in a body, and a refined alias's predicate
writes the method in its binary form (`putPredicate`, node 8). Two things
the work found in what was there: a field predicate's check that every name
is a field counted a call's function among its names, so `modBy` was taken
for a field; it no longer counts it. And a remainder's divisor in a
predicate may be any operand, as in code, where Dgmk5 had said a literal:
the checker reads one that is not a literal by its sign (§WR4), and a
predicate means what the code means.

Gates: `refine` 46 of 46, `oracle` 41 programs with Z3 agreeing, the
refinement and measure cases of `run` on `geng-hs` (24), and `fmt`.

## Dgmk6 · A predicate may hold `//` and the three remainders; each remainder is one atom

Built as §WR5 says: `//`, `modBy`, `divFloor` and `remainderBy` in the
predicate grammar of both parsers, the divisor any operand; a remainder an
atom named by its definition, with its facts added where a problem reaches
it, the same for code and predicates.

## WR6 · `==` on records, by walking the instance (2026-11-15)

The compiler writes `==` at a record type with the instance in place: `a ==
b` is `(record { eq = \$el $er -> case $el.bold == $er.bold of True ->
$el.fg == $er.fg; False -> False }).eq a b`, each field compared at its own
type's instance and joined as `&&` is lowered, and `a /= b` is
`Basics.notEqual` with that record as its witness. So the checker needs no
rule for records of its own: it walks that `eq` where it is called, as
Dnene56 walks a `let`'s function (`inlineOf`), and negates it for `/=`
(`recordEquality`). Inside, a field's comparison reads its method off an
instance, `access .eq Basics.$i$Eq$Int`, which `headOf` now reads as the
method itself, `Basics.$i$Eq$Int$eq`, as written anywhere else. A nested
record's field is its own instance written in place, walked the same way.
A field of another type is compared as that type is: two strings are equal
when they are one value (new: a container compared with itself is `True`),
and have one length when equal (TO28); anything else is unknown.

`corpus/refine/collapsed-view`: an unselected cell's style ignores the
selection colour, proved; a selected one's does not, refuted with `sel1 =
0, sel2 = 1`; `/=` of styles differing in `bold`; equal styles with equal
`fg`; a nested record; a string field, unknown for two strings and proved
for one. `detailIgnoredInView`, the same through a top-level `view`, stays
refuted until §WR2's piece 4 walks `view` at its calls. The probe's
`sameStyle` moved to proved, as §WR1 said it would.

A predicate cannot compare two records (`REFINEMENT READS A NON-INT`): that
is the grammar's, and no case here asked for it.

Gates: `refine` 47 of 47, `oracle` 42 programs, Z3 agreeing.

## Dgmk7 · `==` on records is the instance the compiler writes, walked where it is called

Rather than a rule of the checker's for records, which would have to agree
with the compiler's instance on every field type, the instance itself is
walked (§WR6); what it compares, the checker reads as it reads that
comparison anywhere.

## WR7 · Equal calls give equal results (2026-11-15)

A call of a top-level function the checker does not walk (no refined
result, not inlined) was a fresh value at each call, so `mix k == mix k`
was refuted. Now, when the function answers an `Int` or a `Bool` and every
argument is one the checker can name (an `Int`'s linear form, or a value it
knows by a key: a container, a record nothing was written into), the call
is an atom named by the function and its arguments, `u[` or `b[` as the
answer is an `Int` or a `Bool` (`callKey`), as a remainder is (§WR5). Two
calls with the same arguments are one atom; purity is what makes that
sound, and Geng's functions are pure. For calls whose arguments are equal
only by what is known, `callLemmas` adds Ackermann's clause for each pair of
calls of one function a problem reaches: their results are equal, or some
`Int` argument differs. So the leaning of Dgmk5, syntactic first, came out
as both at once: the clause costs nothing until two calls of one function
meet in a problem, and its number is the square of those.

Not keyed: a call with an argument the checker cannot name (a function, a
`Bool` condition, a record built in place) or with a type witness, and a
call one of whose arguments only the compiler named (`$eta0`, a function
passed as a callback): such a call is shown by where it is, as before,
since the name would tell a reader nothing.

`corpus/refine/equal-calls`: one key mixed twice; equal keys written
differently share a bucket (`b == a`); a key computed back to itself (`mix
(b - 1) == mix a` with `b = a + 1`); different keys refuted (`a = -1, b =
0, mix a = -1, mix b = 0`); a `Bool` function asked twice; arguments
swapped refuted. The probe's `congruent` moved to proved, as §WR1 said.

Gates: `refine` 48 of 48, `oracle` 43 programs, Z3 agreeing.

## Dgmk8 · A call of a pure function is one value for its arguments, and equal arguments give equal results

As §WR7 says: the call's atom is named by its function and arguments, and
Ackermann's clause ties two calls of one function in a problem.

## WR8 · A small top-level helper walked at each call (2026-11-15)

Dgmk5 took the leaning that a non-recursive top-level function of the same
module with no refined result is walked at each call, as Dnene56 walks a
`let`'s. Built that way first, it moved four cases, and two of the moves
were wrong in a way the leaning had not seen:

- `record-branches`' `apply : Move -> Int`, whose argument's type is a
  refined alias: walked at a call, `move` inside was the caller's record,
  without the invariant `Move` promises inside `apply`, and a read proved
  before was refuted.
- `records`' `makeMove n = { items = …, index = n - 1 }`: walked at its
  call, its `n - 1` fed the caller's test and owed its range, refuted at
  `n = minInt`. Sound, since `n - 1` does wrap there, but a program
  accepted before was refused, by a goal in a function its author had
  not refined.

So a helper is walked at its calls only when walking it can add no goal
there (`helpers` in `checkModule`): it has no refinement in its
signature; it calls no other function of its module, so it is never
recursive and each walk is its body once; it owes nothing of its own (no
call that asks something, no constructor with a contract, no record
built of a shape with an invariant); no parameter's type has an
invariant; and it does no `Int` arithmetic (`Basics.$i$Num$`), whose sums
would owe their range at each call. A function that does arithmetic is an
equal-calls atom instead (§WR7). With that, every case's report is as it
was but for `collapsed-view`'s `detailIgnoredInView`, now proved through
`view`, and `equal-calls`' `twice` and `swapped`, whose helpers are
walked and whose `Bitwise` calls are equal calls in turn.

Two things equal calls (§WR7) needed for that: a class method's call,
`Bitwise.and` at `Int`, is named with its witness; and a call of a global
with a refined result (`callRefined`) is an atom of its own as an
unrefined one is, its result refinement known of it, so `core`'s report
shows `bound to (Array.Transient.length builder)` where it showed
`bound's result at 467:18`. A call with an argument only the compiler
named keeps its fresh value, as before.

Gates: `refine` 48 of 48, `oracle` 43 programs, Z3 agreeing.

## Dgmk9 · A top-level helper is walked at its calls only when that can add no goal there

Dgmk5's leaning, narrowed by what building it found (§WR8): no
refinement, no call of its own module's functions, nothing owed, no
parameter with an invariant, and no `Int` arithmetic. A program accepted
before stays accepted.

## WR9 · What holds each piece (2026-11-15)

Each piece above is held by the gates, at three levels.

**Whole programs.** `corpus/refine/`'s cases (`idioms-probe`, `modulo`,
`packed-counter`, `remainder-predicates`, `ring-buffer`,
`ring-size-strengthen`, `collapsed-view`, `equal-calls`), each with a case
that must stay refuted; the `refine` gate holds every goal's line and every
error's text byte for byte, and the `oracle` gate puts every question they
ask to Z3. `corpus/reject/refinement-remainder-operand` (a remainder with
one operand, refused by both parsers, held to that by the `fmt` gate too)
and `refinement-remainder-type` (a remainder of a `Bool`, and a remainder
as a condition, refused by the type checker); the `BAD REFINEMENT` hint
now lists `//` and the remainders, and the two cases that record it moved.

**The atoms.** The names a remainder or a call is known by, and the facts
added of them, moved out of `Check` into `Geng.Refine.Atom`, which the
package's unit suite (`packages/refine/tests`, the `suites` gate on node,
the BEAM and native) tests directly, 18 tests beside `Formula`'s 17:
every linear form and every kind of atom name the checker makes (a field's,
a measure's, a product's, a remainder's, a call's, one with `%` `/` `;`
`:` in it) reads back as written; a remainder's name holds no space, dot
or `|`; a remainder of a remainder of a product reads back; and each
remainder's facts are held to `Basics`' own `modBy`, `divFloor`,
`remainderBy` and `//` for every literal divisor from -5 to 5 and every
dividend from -20 to 20, true of the value `Basics` answers and, by a
literal, of no other pair in a box around it, and for a divisor that is a
value, from -6 to 6 with 0, true of what `Basics` answers. Loosening one
bound (`r < k` to `r <= k`) fails two of them, so they can fail. Equal
calls' clause is held to refusing equal arguments with different results
and allowing the rest. `Formula.holdsAt` is exposed for these tests: a
formula's truth at given values.

**The syntax.** `gren-format-lib`'s fixture pair
`Refinements/RemainderPredicates` (both remainders and `//`, a negative
divisor written both ways, a comment between a remainder's operands), in
its own suite and the `fmt` gate's; and its random-module generator now
writes remainders and `//` into predicates from a stream of its own, so
every seed still writes what it wrote before, which the `fmt-fuzz` gate
runs, as Geng's syntax changed.

**What the generator found at once.** Its first run quarantined one module
of 300 (seed 900188): `(modBy xs xs /= xs)` did not parse, in either
parser. A remainder's operands were read as any operand, and a name
followed by a name is a call (a program's own measure, TO14), so `modBy d n`
read `d n` as the divisor and found no dividend. Every case so far had a
literal divisor in a predicate, so none had met it. Both parsers now read a
remainder's operands by a rule of their own (`remainderOperand`): a literal,
a name and its fields, a negation of one of these, or a chain in
parentheses, and never a call. A first version of the rule still took a
measure, `modBy Array.length a n`, as `modBy (Array.length a) n`, which is
not what the same text means in code, where `modBy` would be given three
arguments: a predicate means what its text means anywhere else (D815), so
a measure there is written in parentheses, as in code. Held by
`remainder-predicates`' `slot` (`r == modBy size hash`) and `wrapped` (`r ==
modBy (Array.length a) i`), both proved; `corpus/reject/refinement-remainder-call`
(the bare measure, refused by both parsers); and the fixture's
`modBy size h`, `divFloor -size h.index` and `remainderBy (Array.length h)
size`. `BAD REFINEMENT`'s hint says what a remainder's operand may be, and
the three cases that record it moved. The 300 seeds are clean.

## WR10 · The report as JSON (2026-11-15)

`GENG_REFINE_JSON=<file>` has `geng make` write every goal as JSON
(`Geng.Refine.Report`, written by `Terminal.Refine` beside
`GENG_REFINE_REPORT`'s lines): one document, `{ "version": 1, "goals": [ …
] }`, a goal a line. A goal carries what the checker's `Goal` holds, as
data: module, package, definition; the module's source file as the build
read it (`locate`, the path errors print); the span's start and end;
`about`, its kind (`argument`, `arithmetic`, `type-invariant` and ten more)
with that kind's fields and the report's words for it; the predicate as
written and as instantiated; the facts, each with its origin; the verdict,
a refutation's values in the order its error shows them, or the reason; an
overflowing sum's `exact` value and its `rewrite`; the notes; and whether
the goal refuses the build. The schema is `Geng.Refine.Report`'s module
documentation and `docs/user/refinements.md`: a field may be added under a
version, and one removed or changed in meaning raises it.

What the request asked and this leaves: errors in generated code are mapped
back to the generator's input by the generator, from `file`, `span` and
`model` (Dgmk5: no `#line` directive). A command-line flag in place of the
variable waits until a tool other than the gate reads the file.

Held three ways. The `refine` gate writes every case's JSON and holds it to
the line report it already pins: it parses, is version 1, and has a goal for
each line, in order, whose fields render to that line, a refutation's values
too (`json_disagrees`); all 48 cases agree. `corpus/refine/ring-buffer`'s
`report.json` pins one document byte for byte, two modules, refutations
with their facts. And the unit suite tests the encoder (7 tests, 42 in
all): a goal read back with a JSON decoder, the version, a proved goal and
a fallback that do not refuse, a file the build had none of as `null`, every
`about` kind's name and every verdict's; renaming one kind fails it.

## Dgmk10 · The report as JSON, versioned, in a file a variable names

As §WR10 says: `GENG_REFINE_JSON`, schema version 1, a goal's `Goal`
fields as data with its source file, the schema documented in the module
that writes it.

## WR11 · Candidate refinements: asked, not required (2026-11-15)

`@candidate` before an annotated value makes its annotation's refinements
questions: the checker walks it as any definition, reports each goal, and a
refuted one refuses nothing. For a tool that proposes refinements (from
tests, from values seen, from heuristics) and keeps the ones proved, and
for asking about unfamiliar code: "is `size` ever above 4 here?"

```gren
@candidate
halfFull : Ring -> (same : Ring where same.size <= 4)
halfFull r =
    r
```

**The rules** (`Canonicalize/Candidate.hs`), each refused with its own
error: the annotation refines something (`CANDIDATE ASKS NOTHING`); the
module does not expose it (`EXPOSED CANDIDATE`); and nothing in the module,
no definition and no instance method, names it (`CANDIDATE USED`). The last
two are Dgmk5's "a candidate may not be called": a refuted result refinement
would otherwise be assumed at a call. Since nothing names a candidate,
nothing in it ever runs, so a read inside one (`Array.getProven i items`
with nothing known of `i`) is a question too, and refuses nothing. The
attribute anywhere but before an annotated value is `MISPLACED ATTRIBUTE`,
in both parsers.

**Carried as `@measure` is** (TO14): both parsers (`Decl.Candidate`, a
value's `candidate` flag); `Src.Module` and the canonical module list the
candidates; Core lists them sorted by name, `Module` field 22 of `v7.proto`,
a pure addition so the version stays 7, printed only when there is one, so
no golden moves; `core-wire` reads and writes it, holding each entry to a
binding of the module (`CandidateNotABinding`), and `Geng.Core.V7` is
regenerated. The `wire` gate's unknown-field row moved from 22 to 23, as it
moved for each field before. The formatter lays `@candidate` out as it does
`@measure`.

**The checker** marks a goal raised in a candidate, or in a `let` inside
one (`isCandidate`), and `refused` passes it over. The report's line ends
`(a candidate)`, and the JSON goal gains `"candidate": true`, a field added
under version 1. The errors file holds only the goals that refuse, so a
candidate's answer is in the report and the JSON, with its facts and
values.

**Held by:** `corpus/refine/candidates` (one refuted at `r.size = 5`, one
proved, one at `n = 75`, a read refuted at `i = -1`, and an ordinary
function's refutation beside them; its `report.json` pins `"refuses":
false` for each candidate and `true` for the ordinary one), and a build of
it with the ordinary function and without it, by hand: refused with only
the ordinary function's error, and built when only candidates are refuted.
`corpus/reject/candidate-asks-nothing`, `candidate-exposed`,
`candidate-used` and `candidate-misplaced`. `gren-format-lib`'s
`Attributes/CandidateAttribute` fixture, and its random generator writing
`@candidate` over signed values from a stream of its own.

## Dgmk11 · `@candidate`: refinements asked and not required, on a value nothing names

As §WR11 says: the attribute on an annotated value that refines something,
neither exposed nor named in its module; its goals reported, marked, and
never refusing; carried in Core at field 22.

## WR12 · `Bitwise` by a constant (2026-11-15)

Piece 7. `Bits Int`'s seven methods reach Core as
`Bitwise.$i$Bits$Int$and` and the rest, with no witness, and the checker
reads each with a constant where it needs one as a linear form over the
remainder atoms of §WR4 (`Geng.Refine.Bits.read`), the same function in
code and in a predicate:

| operation | read as |
|---|---|
| `and c x` | the runs of ones in `c`: `Σ (modBy (2^hi) x - modBy (2^lo) x)`; for `c < 0`, `x` less the same over its runs of zeros |
| `or c x` | `x + c - and c x` |
| `xor c x` | `x + c - 2 * and c x` |
| `complement x` | `-x - 1` |
| `shiftRightBy k x` | `divFloor (2^k) x`, `k` at most 31 |
| `shiftRightZfBy k x` | `divFloor (2^k) (modBy (2^32) x)` |
| `shiftLeftBy k x` | `modBy (2^32) (x * 2^k + 2^31) - 2^31` |

with A4's counts: below 1 the identity, 32 or more saturating. Each is
exact for every `Int`, negative ones too, since an `Int`'s low `h` bits read
as an unsigned number are its floored remainder by `2^h`, and `a + b ==
or a b + and a b` holds of two's complement integers of any width. The
constant may be on either side of `and`, `or` and `xor`; with every operand
a constant the answer is `Bitwise`'s own. With no constant where one is
needed, the call is what it was before: one atom for equal operands
(§WR7), shown as code writes it, `Bitwise.and a b`, not as `Basics`' `and`.

**Two departures from §WR2's plan, both Dgmk12.** `or` and `xor` are exact
for any value, not only for one known not negative, by the identity above;
the plan's "a range otherwise" is not needed. And `shiftLeftBy k` is the
product **wrapped**, as `Bitwise` defines it, rather than the product with an
obligation that it stays within `Int`: putting a byte in a word's top byte,
`shiftLeftBy 24 b`, is what a shift is for, and an obligation would refuse
that correct code. A wrap a refinement did not expect is still found, as a
refutation with the value that wraps (`intoTop` below, at `b = 128`).

**In a predicate** `Bitwise`'s methods are written qualified, as code writes
them (`Bitwise.and 255 x`, `Bitwise.shiftRightBy 3 key`), each operand as a
remainder's is (§WR9: a literal, a name and its fields, a negation, or a
chain in parentheses; never a call). Both parsers read them; canonicalization
resolves the qualified name through `_q_methods` to `Bits`' method, whose
instance the type at that use chooses, as a remainder's does. Since the
checker can read one only by a constant, a call with none, `Bitwise.and a b`
or a shift whose count names a value, is refused where it is written: `BIT
OPERATION BY A VALUE`. "Constant" is syntactic there, an operand that names
nothing. The grammar's `BAD REFINEMENT` hint names the new form, which
re-records four reject cases' text.

**What it reports.** The values of a refutation are the remainders it was
read as: `intoTop`'s is `modBy 4294967296 (16777216 * b + 2147483648) = 0`
at `b = 128`, which is the shift's wrap shown as the arithmetic it is.
`equal-calls`' `swapped` puts `shiftLeftBy 16 x` inside an `or` of two
values, so its refutation now shows the shift that way too, where it showed
an opaque `shiftLeftBy 16 x` before, with values a shift could not give.

**Held by:** `corpus/refine/bitwise-constants`, 29 goals, 26 proved: a
byte mask in range and equal to `modBy 256`, a negative mask aligning
down, a middle mask, a byte kept and a 256 not kept (refuted at `b =
256`), a table of 1,024 slots indexed by `and 1023` of any hash, a top bit
set, a UTF-8 continuation byte, a toggled bit, `or` with a negative
constant, the complement, a protobuf key split into field and wire type and
put back, a byte's high nibble, the sign by `shiftRightBy 31`, the top
nibble of any value by `shiftRightZfBy 28`, a count of 40 saturating, a
byte moved up one place, a negative count, RGB565's red and green fields;
`and` of two values refuted and one value twice proved (§WR7); and three
predicates: a result `== Bitwise.and 15 x` proved of `modBy 16 x`, a byte
said as `Bitwise.and 255 b == b`, and a flag by `Bitwise.shiftRightBy 3
flags == 1`. It checks in about a second. `corpus/reject/refinement-bits-by-value`
and `refinement-bits-count-by-value`. `packages/refine/tests`'
`Test.Bits`, 13 tests: each reading, its remainders evaluated as `Basics`
computes them, against `Bitwise` itself for 17 masks (runs of ones
anywhere, negative ones, the smallest `Int`) and every count from -2 to 34,
over 97 values that include both ends of `Int`, and a fuzzer over masks and
values; breaking the wrap or the run sum fails four of them.
`gren-format-lib`'s `Refinements/BitwisePredicates` fixture, and its random
generator writing `Bitwise` calls in predicates from a stream of its own
(18 over 150 seeds replayed, all seven methods among them).

Not done here, and §WR3's survey: two values (`or (shiftLeftBy 11 r)
(shiftLeftBy 5 g)`, packing RGB565 rather than reading it), shifts by a
value, and `popCount`, which is piece 8.

## Dgmk12 · `Bitwise` by a constant is exact, `shiftLeftBy` wraps, and a predicate's needs a constant

As §WR12 says: the seven methods at `Int` read as sums of remainders, exact
for every value; `or` and `xor` by the identity with `and`, with no range
fallback; `shiftLeftBy` read as the wrapped product, owing nothing; in a
predicate, qualified as in code, and refused (`BIT OPERATION BY A VALUE`)
with no constant where one is needed.

## WR13 · A case of a constructor bound in place (2026-11-15)

*Found by §WR12's unit tests on the BEAM, and fixed in the Core inliner
(Gilbert, 2026-11-15).*

`Test.Bits` compared each reading with `readAt … /= Just (BigInt.fromInt
…)`, and under `suites.py`'s `refine-beam` the build failed: `erlc` warned
four times that "this clause cannot match because a previous clause …
always matches", which the suite gate refuses (`m2-beam-toptier.md`
§TT30.5). Eight lines reproduce it, a `beam` application with `differs :
Maybe BigInt -> Int -> Bool` as `m /= Just (BigInt.fromInt v)`.

Inlining `Maybe`'s `==` binds its second argument by a `let`, since it is
not atomic, and matches it:

```
let $n0 = Just (BigInt.fromInt64 (i32_to_i64 v))
in case $n0 of
     Just $r0 -> BigInt.$i$Eq$BigInt$eq $l0 $r0
     _ -> False
```

The inliner (`Core/Pass/Inline.hs`, D442) knows `$n0`'s constructor
(`_known`), but cannot take the branch whole, since binding `$r0` would copy
the call. Its `pruned` rule dropped only the branches of other constructors
and kept the fallback. The program was right; only the fallback was dead.
At `Maybe Int`, `==` is a primitive and there is no case.

**The rule now**: of a variable a `let` bound to a constructor, a branch of
that constructor whose fields are all names or wildcards always matches, so
the branches after it and the fallback are dropped. A case of one branch
and no fallback is what `Core.Pass.Case` writes itself, so every backend
already reads it. It is Core → Core, so JavaScript and native lose the
same dead test, which only `erlc` reported.

**What moved**: core-golden's `passed/` and `mono/` pins for eight accept
cases, every hunk a removed fallback after a branch of the known
constructor: `bytes-builder`, `bytes-from-code-points`, `deep-type-eq`,
`derive-record-argument` (an `LT`), `eq-at-a-dict` (three), `eq-at-a-record`,
`flat-constructor-uses` (four, `rect` bound to `Rect { w = 3, h = 4 }`,
whose record field is not atomic) and `json-instances` (two). No dependency
module's digest moved. `corpus/accept/case-of-known-constructor-field`
holds the shape, `Maybe`'s `==` at a type with an equality of its own,
seven rows on every target, and its pinned Core is the case without the
fallback. `Test.Bits` compares with `== Just …` again, and `refine-beam`
builds it with no warning.

**Found by the same full gate run**: `compiler-common`'s own suites had not
built since §WR11, whose `candidate` field its parser tests' expected
declarations lacked; §WR11 and §WR12 had run only the refine suites. The
field is added, and the suite gains six tests (502 → 508): `@candidate` on
an annotated value, refused without an annotation and on a custom type; a
remainder of two operands in a predicate (§WR5); `Bitwise`'s methods in one;
and a field's predicate ending at the comma after a shift, which fails when
the parser does not know `shiftRightBy`. A piece that changes
`compiler-common` runs its three suites from now on.

**And by the scaling gate**: five `front` series grew as a square
(`source/operators`' `plus`, `pipe` and `mixed`, `source/long-lines`' `sum`,
`source/nesting`' `array`), each 4× step allocating 11 to 16 times more,
against a bound of 6. §WR11's candidate check walked every module's
expressions, candidates or none, with a walker that appended each side's
list, so a chain of operators nested to the left cost its length squared.
The walker now builds onto an accumulator, and a module with no candidate is
not walked at all; the three probes are back under their bounds and the
gate passes. §WR11 had not run the scaling gate.

## Dgmk13 · A case of a constructor bound in place drops what follows a branch that always matches

As §WR13 says: in the Core inliner, not the BEAM emitter, since the dead
test is in the Core every backend reads.

## WR14 · `Bitwise.popCount` at every integer type (2026-11-15)

Piece 8. **`popCount : a -> Int` is a method of `Bits`**, so it is one name
at the eight integer types, as the class's own doc already promised ("a
popcount … should be writable once"). It counts the one bits of the
value's pattern at its width: a negative value counts its two's complement
ones, so `-1` is the width at a signed type and the minimum is one bit.

**`popcnt` is appended at all four widths**, codes 220 to 223 (`i32`,
`i64`, `u32`, `u64`), after Dnene32's 219 and outside the int group's
comprehension, which still stops at `ushr`, so no earlier code moves
(`core.md` C13; `Core.Prim`, `Canonicalize.Prim`, `Geng.Core.Prim`). Each
answers a value of its own width, `unary` like `clz`, and `core` converts
it to an `Int` (`i64_to_i32`, `u32_as_i32`, `u64_to_u32`), which cannot
change a count of at most 64. The narrow types use `i32_popcnt` on the
widened value, masked to 8 or 16 bits first where the type is signed.

| target | `popcnt` |
|---|---|
| JavaScript | `_Bits_popcount32`: pairs, nibbles and bytes summed in place, then one `Math.imul`; `_Bits_popcount64`: the unsigned pattern's two 32-bit halves, as a `BigInt`. Both in `bitsHelpers`, emitted when a program reaches one of the eleven (`isBits`, which was `isFloatBits`) |
| C | `__builtin_popcount` and `__builtin_popcountll` on the unsigned pattern |
| BEAM | a loop clearing the lowest one bit, over the pattern masked to the width; `Range` bounds `i32_popcnt` from 0 to 32 |

**The checker**: `Bits.read` answers `Bitwise.popCount` of a constant
itself. Of a value, the call is one atom (§WR7), shown as `Bitwise.popCount
x`, and `Atom.callLemmas` bounds it from 0 to 32 at `Int`. That is all it
knows: a refuted goal's counterexample gives the count a value in range
that need not be the count of the value it shows (`fewer` is refuted with
`Bitwise.popCount x = 32, x = 0`), as two equal calls' counterexamples
already could. Other integer types are piece 9, and `popCount` in a
predicate §WR3's survey.

**Bootstrapping a primitive `core` declares.** The front end is built by
the previous `app`, whose ownership checker reads Core through the old
`Geng.Core.Prim`, so the first build refused `core.Bitwise` ("NoSuchPrim
(220 : UInt32)"). It takes two builds: one with `core` not yet calling the
new primitives, which makes an `app` that knows their codes, then one with
it.

**What holds it**: `corpus/accept/bitwise-popcount`, nine rows over the
eight types' edges and a generic `ones : Bits a => Array a -> String`, on
every target, its answers counted by Python; `accept/prim-coverage` reaches
all four (`Int popCount = [3, 31, 0, 32, 1]` and one row per wide type);
both primitive differentials (`beam-prim-diff`'s `gen.js` transcribes the
two helpers, and `c-prim-diff` checks the four C functions against it);
`geng_prim_rules.erl`, nine rows; `tests/Core/PrimSpec.hs` pins 224 codes
and the four new ones; `wire.py`'s `no-such-prim` is 224;
`corpus/refine/popcount`, nine goals, six proved and three refuted (a
count of 32 is possible, a table of 32 is one short, two values are not
tied); `Test.Bits` and `Test.Atom`, five tests (55 → 60), the bound's
upper end set to 31 failing one.

The fork's Haskell test suite had not compiled since TO23 and TO24 added
`_moduleMeant` and a constructor's doc to Core, and §WR11 `_moduleCandidates`:
no gate runs it. The 14 places are brought up to date and it passes, 452
examples.

## Dgmk14 · `popCount` is a `Bits` method, `popcnt` a primitive at every width, and the checker bounds it

As §WR14 says.

## WR15 · The other integer types (2026-11-15)

Piece 9. **The probe**: until now the compiler refused a predicate that read
a `UInt8`, an `Int64` or any integer but `Int` (`REFINEMENT READS A
NON-INT`), D822's rule, since the checker reasoned about 32-bit `Int`s and
nothing else. Every place the checker took `Int`'s range for granted had to
change with it, and one of them was a soundness question: `atomBounds`
bounded every atom within `Int`'s 32 bits by its name alone, so an `Int64`
atom would have been "known" below 2^31 and a true claim about
3,000,000,000 refuted, or a false one about a `UInt64` proved.

**An atom's type is in its name** (`Geng.Refine.Width`). A value of an
integer type other than `Int` is an atom whose name ends in `^` and the
type, `v3^UInt8`, as a remainder's meaning is in `r[…]` and a call's in
`u[…]`; one with no `^` is an `Int`, so every name made before reads as it
did. `atomBounds` bounds each atom by the type its name says, which the
solver, the semver comparison and the oracle all read the same way. Typed
are fresh values and parameters (`freshFor`), fields (`lazyValue`), sums
(`newSum`, from the expression's type), call atoms (`pureCall`), remainders
and quotients and a quotient's partner (`remainder`, `Atom.remainderLemmas`),
`min`, `max` and `clamp`, a merged `case`, and `//` by a literal. Reading a
name back for display or for its parts strips the type first.

**Each type is read as `Int` is, with its own range.** The arithmetic,
comparisons, remainders and `min`/`max` of every integer type are
recognized by their instance (`$i$Num$UInt8$add`, a witness `$i$Ord$Int64`),
and a sum owes that it stays within its own type: "the sum `b + 1` stays
within `UInt8`", refuted at `b = 255` with "past the largest `UInt8`, 255".
`Int64`, `UInt32` and `UInt64` literals are read exactly. A conversion to a
wider type (`i8_to_i32`, `u8_to_i32`, `i16_to_i32`, `u16_to_i32`,
`i32_to_i64`, `u32_to_i64`, `u32_to_u64`) is the same value; any other is a
value of its type known only by its range. `Bitwise` is read exactly at
`Int` alone, its formulas being 32 bits' (§WR12): at another type it is a
call, in code a value in its type's range and in a predicate not checked,
which the report says (read at every type since §WR20). `popCount` is
bounded by its type's width.

**A predicate is typed as code is.** The fork lets a predicate read a name
of any of the eight types (`isInteger`), and its arithmetic and comparisons
keep their classes' signatures for the type checker in place of D822's
`Int` ones (`Type.Constrain.Expression`), so a bare literal is the type of
what it is compared with, a literal outside that type is refused (`NUMBER
OUT OF RANGE`, as in code), and two types compared do not unify (`TYPE
MISMATCH`). The error for any other type is `REFINEMENT READS A
NON-INTEGER` and lists the eight. The JSON report's arithmetic goal gains a
`type` when it is not `Int`, so an `Int` report is unchanged.

**What holds it**: `corpus/refine/widths`, 26 goals, 23 proved and 3
refuted: a byte's successor and its wrap at 255, unsigned subtraction at 0
and not past a positive value, `Int8`'s and `Int16`'s ranges, an `Int64`
product past 2^31, `UInt64`'s top, a byte widened to index a table of 256, a
`UInt16` widened, a wrap to `UInt8`, `modBy` at `UInt8`, `popCount` of a byte
at most 8 and not less, `min` at `Int8`, a `UInt16` field, and a literal
typed by its comparison; `corpus/reject/refinement-mixed-widths`, an `Int`
compared with a `UInt8`; `refinement-content` and `refinement-fields`
re-recorded for the new error; `Test.Width`, eight tests (each range, a
name's type round trip, an `Int`'s name unchanged, `Int8` beside `UInt8`, a
remainder's own type, each type's bounds at its ends and past them,
`popCount` at each width, a partner's type) and one in `Test.Report`
(60 → 69), marking every type `Int8` failing two.

## Dgmk15 · Every integer type is read as `Int` is, with its own range, its atoms typed by name, and a predicate typed as code is

As §WR15 says. Supersedes D822's `Int`-only rule for the integer types.

## WR16 · How the checker's time grows with a record's fields (2026-11-16)

Piece 10. `bench/refine/wide-records/` writes a program whose state is a
record of N refined fields and whose step binds names for each (`gen.py`),
in two shapes: `queues`, N/2 bounded queues side by side, each a count
`c<i>` (0 to 8) and a mark `u<i> <= c<i>`, so a field's refinement reads at
most one other, a step of four bindings a queue with a flag added as 0 or 1
and a clamp; and `stages`, N bytes passed down a line, each the one before
plus its index modulo 256 unless the line is held. `run.py` builds each on
node through the CLI, keeps the staged Core (`bench/refine-build/wrap.sh`),
and runs `driver/check`, the checker built natively, on it: its time less
the time reading the Core takes, and the questions it asked, their Omega
tests and their size.

**What it found first.** The record built at the end of a step owes its
type's invariant, one goal, the conjunction of every field's refinement.
Its question held every field's facts, since the cone of a goal that names
every field is everything: at 40 fields 540 hypotheses over 180 atoms, and
the time a test takes grows with that faster than the number of tests
does (169, 337, 677 tests at 10, 20, 40 fields). Natively 0.54 s at 10
fields, 5.17 s at 20, 59.5 s at 40, and 100 not done in 900 s; the node
build 4.1 s, 18.7 s, 207 s.

**A conjunction is asked one conjunct at a time** (Dgmk16). `H => A && B`
holds exactly when `H => A` and `H => B` do, so `decideHow` asks each
conjunct of a goal on its own (`askConjunct`, the cone and Dnene35's lean
try as before), and the goal is proved when every one is. Each question is
then one field's: 27 hypotheses over 9 atoms at most, at every width. The
first conjunct not proved is the goal's outcome, and every conjunct is
still asked, so that each sum one reaches owes its obligation as before
(without that, `ring-size-strengthen`'s `c.tail + 1` was never asked once
the size was refuted). A refuted conjunct's counterexample names its own
cone's atoms, which for a record is the one field that fails
(`refine/wide-record`: `stepUnguarded`'s fifth queue, with `s.c4 = 8` and a
put, where the whole goal named all twelve fields' values); one whose cone
has no atoms, `n < n` from `f n` for `0 <= i && i < n`, is asked again under
the whole goal's cone, so that it still says `n = 0`. Verdicts are
unchanged in every refine case; five cases' counterexamples are now the
failing conjunct's alone (`candidates`, `constructors`, `ring-buffer`,
`ring-size-strengthen`, `package/boundary`) and `loops`' another of the
same goal's, and `ring-size-strengthen`'s goals come in another order.
The reject case `refinement-not-proved` re-records one line: `i = -1`,
which breaks `0 <= i`, where it said `Array.length a = 0` and `i = 0`.

**What it found second.** With questions of a fixed size the time still
grew as N^3: 6.5 s natively at 300 fields, 289 s at 1,000. `perf` put it in
`tidy`, which the report runs on each fact it shows: a predicate of N
conjuncts parses as `a && (b && (c && …))`, and `tidy` flattened it a level
at a time, each level rendering every part below it to compare them, N^2
for each of the N goals that show the invariant as a fact. It now spreads a
chain of its own kind to its leaves first and tidies each once. The text is
the same in every case.

**Measured** (`run.py`, gmktec7, the native time less reading the Core):

| shape | fields | node build | native check | questions | tests | hypotheses (mean, largest) | atoms (mean, largest) |
|---|---|---|---|---|---|---|---|
| queues | 10 | 2.50 s | 0.02 s | 50 | 218 | 13, 27 | 4, 9 |
| queues | 100 | 2.34 s | 0.23 s | 500 | 2,196 | 13, 27 | 4, 9 |
| queues | 250 | stack | 0.83 s | 1,250 | 5,494 | 13, 27 | 4, 9 |
| queues | 300 | stack | **1.12 s** | 1,500 | 6,594 | 13, 27 | 4, 9 |
| queues | 1,000 | stack | 12.45 s | 5,000 | 21,994 | 13, 27 | 4, 9 |
| stages | 10 | 1.13 s | 0.00 s | 51 | 87 | 8, 20 | 2, 7 |
| stages | 100 | 1.67 s | 0.10 s | 501 | 897 | 8, 20 | 2, 7 |
| stages | 200 | 2.91 s | 0.31 s | 1,001 | 1,797 | 8, 20 | 2, 7 |
| stages | 250 | 3.85 s | 0.48 s | 1,251 | 2,247 | 8, 20 | 2, 7 |
| stages | 1,000 | stack | 9.25 s | 5,001 | 8,997 | 8, 20 | 2, 7 |

The target, 300 fields checked in under 10 s natively, is met with room:
1.12 s. What is left grows as N^2 (0.23 s, 1.12 s, 12.45 s at 100, 300,
1,000 queues fields): every question gathers its cone from all the facts in
scope, which a step of N bindings holds N of. Indexing the facts by atom
once a definition would make each question's cone its own size; not done,
since 1,000 fields in 12 s is not yet what anyone waits on.

**What it found third: the CLI cannot read the Core of such a step on
node.** A step of some hundreds of bindings is a Core `let` some hundreds
deep, and `Terminal.Refine` reads the staged Core and runs the checker on
node's own stack, where the backends and the formatter run on a worker
with a stack of 1 GiB (D645, D786). From 300 bindings (`stages` at 300
fields, `queues` at 200; 250 bindings build) the build either refuses with `CANNOT CHECK REFINEMENTS`
(`StackExhausted`, from `Protobuf.Decode`'s guard) or ends on a JavaScript
`RangeError` in `Geng.Core.Wire`'s second stage, past the guard: a crash.
The native checker reads the same files on its 8 MiB stack, and a native
build of the same program without refinements builds. The fix is the
checker on the worker as well; `open-items.md` has it as the next piece.

## Dgmk16 · A goal that is a conjunction is asked one conjunct at a time

As §WR16 says: each conjunct with its own cone, the first not proved the
goal's outcome, every one asked for the sums it reaches, and a refuted one
with no atoms of its own asked again under the whole goal's cone for its
counterexample.

## WR17 · The checker on the CLI's worker (2026-11-16)

§WR16 found the CLI could not read the Core of a wide step on node. The
cause is that `Terminal.Refine` read the staged Core and ran the checker on
the CLI's main thread, whose stack node does not let a program raise, and
both recurse once for each level of a term. A `let` of N names is a term N
deep.

**Built.** The check runs where the backends, the formatter and the
ownership checker run (D645, D786, D963): on a worker thread with
`Terminal.BackendWorker`'s 1 GiB stack.

- `Terminal.Refine.serve` takes a request, `{ "target": "refine", "stage":
  dir, … }`. It names what to check: every module or only those owing a
  goal, fallbacks or not, `core` or not, the packages to leave out, and
  whether to answer the questions and the profile.
- The worker reads the stage, checks it, and answers the goals as
  `Geng.Refine.Report`'s JSON, with the questions and the profile already
  rendered when asked for, since those hold formulas.
- `Report.decode` (new, beside `json`) reads the goals back on the main
  thread. There the report, the JSON file, the summary, the errors and
  the refusal are made from them as before.
- `geng checks` and `geng package validate`'s own goals take the same
  request, and the version comparison (`decideVersions`) has a request of
  its own (`"versions": dir`) answering the verdicts' text.
- `checks` is now given the packages to leave out rather than a predicate,
  so that the request can carry it.

Nothing about a goal changes. `refine` is 54/54 with `deep-let` new, and
every other case's text is as it was. The one place the move could have
changed behaviour is `validate`'s check of the version's own Core, which
was asked when the binary staged an `own` directory with Core in it. It is
still asked only then: a package with no goals of its own stages the
directory empty (`package/boundary`).

**What holds it.**

- `corpus/refine/deep-let`: a function whose `let` binds 1,000 names. The
  CLI before this refused it ("I cannot read app.Main.corepb: byte 10:
  StackExhausted"), and refused the same shape from 600 names (400
  built). Now it checks in about a second.
- `packages/refine/tests`' `Test.Report`: six tests of `decode`.
  - every `about` kind with every verdict, read back equal;
  - the optional fields set and not;
  - no goals;
  - a span's file index, which the JSON does not carry, reading back as 0;
  - another version refused;
  - an unknown kind refused.

  The suite is 75; a decoder that reads a missing `type` as `Int64` fails
  one of them.

**Measured** (`bench/refine/wide-records/run.py`, gmktec7; "node build" is
the whole `geng make` through the CLI, compile and check):

| shape | fields | node build | native check |
|---|---|---|---|
| queues | 10 | 2.64 s | 0.01 s |
| queues | 100 | 2.13 s | 0.22 s |
| queues | 300 | **6.44 s** | 1.11 s |
| queues | 1,000 | 64.4 s | 12.5 s |
| stages | 10 | 1.08 s | 0.01 s |
| stages | 100 | 1.57 s | 0.09 s |
| stages | 300 | 4.50 s | 0.69 s |
| stages | 1,000 | 53.9 s | 9.24 s |

Every size builds through the CLI, where 300 and up did not. Node's check
is some five times the native one.

**What it found: a chain of names, each an `if` of the one before, is
cubic.** The first shape tried for `deep-let` bound `n<i> = if held then
n<i-1> else x`.

- At 400 names it did not build in 600 s.
- Through the CLI: 1.36 s at 40, 7.3 s at 80, 65 s at 160.
- The native checker on the 160 stage: 17 s for 4 questions, two Omega
  case splits of 319 tests each, over 483 hypotheses and 161 atoms.

The tests grow linearly and so do the questions, but each test eliminates
over the whole chain, so the time is N^3. `perf` on the native check
puts it in the collector (`forward`, `minor_scan`: 24%), lookups by an
atom's name (`Dict.get` and `memcmp`: 20%), `BigInt` arithmetic (12%) and
the Omega test's bounds: none of it in reading or walking. It is not
the stack, and `deep-let` reads `x` in each name instead. Substituting a
name defined by an equality before the Omega test, or splitting on `held`
once rather than once for each name, would each answer it. Both are
`open-items.md`'s, and neither is done here.

## Dgmk17 · The refinement checker runs on the CLI's worker, and answers its goals as the report's JSON

As §WR17 says: the stage read, checked and answered on
`Terminal.BackendWorker`'s stack, the goals read back with `Report.decode`,
and everything the CLI makes of them made on its own thread as before.

## WR18 · A chain of names, each an `if` of the one before (2026-11-16)

§WR17 found this shape cubic:
`n<i> = if held then n<i-1> else x`, the result the last name. Measured
first, then fixed. `bench/refine/wide-records` has it now as `chains`.

**Measured** (the native checker on the stage, gmktec7, before any change):

| names | native | tests a question | hypotheses, atoms (largest) |
|---|---|---|---|
| 40 | 0.24 s | 79 | 123, 41 |
| 80 | 1.96 s | 159 | 243, 81 |
| 160 | 18.2 s | 319 | 483, 161 |

The CLI took 65 s at 160 names, and 400 did not build in 600 s. Each
doubling cost about 9 times as much, so N^3. The checker's own walk and
gathering were under 1% of it: `perf` put 99% in `Omega.solve`. The cost
was two factors:

- **2N tests a question.** Each name is an `or` on `held`. The solver splits
  an `or` only where the test's values break it, and splits one at a time.
  Deciding `held` in one `or` told the other N - 1 nothing, so the search
  went N deep, one Omega test a level, each over the chain so far.
- **N^2 a test** (6 ms at 80 atoms, 28 ms at 160). This was
  `normIneq` 41%, `boundsOf` 31% and `normEq` 9%.
  - `solve` normalised every form of the problem after every equality it
    solved.
  - `eliminate` computed the bounds of every variable, a pass over every
    inequality each, to choose one. It did this at every step, which is
    V^2 passes for V variables. Most of a chain's variables are named only
    by their own `Int` range.

**Built** (Dgmk18), three changes, none of which changes an answer or a
model:

- **`Formula.propagate`, before each test.** It reads what the conjunction
  already says: each form it holds equal to 0 or not 0, either way round,
  and each variable an equality of that variable alone fixes. Then for each
  `or`:
  - an alternative this makes false is dropped;
  - an `or` with an alternative made true is met, and dropped;
  - an `or` with one alternative left is that alternative, taken into the
    conjunction (which may settle more, so it runs again);
  - one with none left is no solution, with no test spent.

  The chain is then three tests a question at every size: one with nothing
  split, and one for each side of `held`.
- **`Omega.solve` normalises only what a step makes or changes.**
  `satisfiable` normalises every form once. After that, a substitution
  normalises the forms that name its variable, a shadow its combinations,
  and a splinter its equality.
- **`Omega.eliminate` chooses in one pass.** `census` counts each variable's
  lower and upper bounds, whether either side is all of coefficient 1, and
  whether every inequality naming it names nothing else, all in one pass;
  `boundsOf` runs only for the variable chosen. A variable of that last
  kind, *solo*, is named only by its own bounds, which `tighten` has
  already held to meeting. So every solo variable goes in one step, and
  each takes the value nearest 0 between its bounds, as `pick` gave it
  when it went one at a time.

**Measured after** (native, the same stages; the CLI's whole build through
`run.py` beside it):

| names | native: propagation only | + normalising once | + census | CLI build |
|---|---|---|---|---|
| 40 | 0.03 s | 0.02 s | 0.02 s | |
| 160 | 0.45 s | 0.27 s | **0.06 s** | |
| 300 | | | 0.08 s | 1.49 s |
| 400 | 4.53 s | 3.24 s | 0.47 s | |
| 1,000 | 50.6 s | 37.0 s | **1.71 s** | 6.47 s |

Before the census, the CLI at 1,000 names ran its worker out of heap.

`queues` and `stages` are unchanged in time: their cost is §WR16's N^2
gathering, and their questions were small already. `queues` takes 19,000
tests at 1,000 fields, where it took 21,994.

**What holds it.**

- `corpus/refine/chain-let`: 400 names, 2.8 s through the gate.
- `refine` and `oracle` pass with every report and counterexample
  unchanged, so the models are the same.
- `packages/refine/tests`' `Test.Formula`, three new tests:
  - a chain of 60 names proved in at most 4 tests;
  - solo variables taking the value nearest 0;
  - a second fuzzer, of two to five `or`s each of two `and`s, over small
    coefficients and mostly `==` and `/=`, so that a comparison repeats and
    an equality fixes a value. It is held to the brute-force search of the
    box, as the first fuzzer is.

  Each fails on a mutation: `settle` reading a known `/=` as making `/=`
  false fails the new fuzzer; propagation left out fails the chain test;
  every variable taken as solo fails five tests. The suite is 78.

## Dgmk18 · What a split settles is settled in every `or` before the next test, and the Omega test does each step's work once

As §WR18 says: `Formula.propagate` before each Omega test; `Omega.solve`
normalising only the forms a step makes or changes; `Omega.eliminate`
choosing from one census pass, with every solo variable taken in one step.
Answers and models are unchanged.

## WR19 · A step of a few hundred fields and thousands of names (2026-11-16)

§WR16 measured records of many fields, but its steps bound one to four
names a field. A step of hundreds of fields can bind thousands of names,
and the check is meant to run on every build, through the CLI.
`bench/refine/wide-records` has that shape now as `layers`: N bytes, each
through ten bindings of its own (`t<i>_<j> = if op.f<i> then modBy 256
(t<i>_<j-1> + j) else t<i>_<j-1>`).

**Measured** (gmktec7, the checker as §WR18 left it):

| shape | fields | names | CLI build | native check |
|---|---|---|---|---|
| queues | 300 | 600 | 5.80 s | 0.94 s |
| queues | 1,000 | 2,000 | 62.45 s | 11.80 s |
| stages | 1,000 | 1,000 | 53.05 s | 9.04 s |
| layers | 100 | 1,000 | 8.67 s | 1.97 s |
| layers | 300 | 3,000 | 37.43 s | **15.12 s** |

`layers` at 300 fields was over the 10 s budget. Its questions are the
same size at every N (47 hypotheses, 18 atoms, about 200 characters of atom
names), so the growth was outside the solver. Three things grew:

- **Every goal's facts were rendered, proved or not, and a fact was shown
  whole.** A goal reaching one field of the input record's invariant
  showed the whole invariant, N conjuncts. The JSON report was 3.1 MB at
  300 `queues` fields and 33 MB at 1,000 for 4,001 facts. On the CLI,
  though, the JSON itself is cheap: `node --cpu-prof` of `layers` at 300
  put 0.25 s of the worker's 35.5 s in encoding it and 0.06 s on the main
  thread in decoding it. What cost was rendering the facts (6.5 s), which
  `perf` put at 16% natively.
- **Every question split every fact in scope into its conjuncts again**,
  and took each conjunct's atoms again, to choose its cone (`gatherWith`,
  35% natively at 1,000 `queues` fields, 27% of it `F.conjuncts`).
- **A goal of N conjuncts merged its conjuncts' facts by searching what it
  had** (`Array.member` on whole facts): N^2 deep comparisons for a
  record's invariant.

The minor collection's cost per collection is part of it too, though not
what grows: a nursery of 64 MiB in place of 4 MiB takes `layers` at 300
from 7.2 s to 5.7 s, and it is N^2 at any nursery size.

**Built** (Dgmk19):

- **A fact is shown as the conjuncts its goal's cone chose.** A record's
  invariant over N fields shows the one field's comparisons a goal reached;
  a fact all of whose conjuncts were chosen is shown as written. The text
  changes only where a fact had conjuncts the cone did not reach:
  `wide-record`, `ring-size-strengthen`, `ring-buffer` and `candidates`
  are re-recorded, each losing only conjuncts no goal there read, as
  `Array.length r.items == 8` beside a ring's indexes.
- **A fact carries its conjuncts and their atoms** (`Fact.parts`,
  `Known.parts`), split once by `factOf` where the fact is made, and
  `gatherWith` reads them.
- **A goal's conjuncts' facts are appended**, not searched: `shownFacts`
  already keeps the first of each text.

**Measured after** (`run.py`, the same machine):

| shape | fields | names | CLI build | native check | JSON report |
|---|---|---|---|---|---|
| queues | 300 | 600 | 4.49 s | 0.59 s | 0.3 MB |
| queues | 1,000 | 2,000 | 24.44 s | 3.91 s | 1.1 MB |
| stages | 1,000 | 1,000 | 15.38 s | 2.67 s | 0.8 MB |
| layers | 100 | 1,000 | 7.41 s | 1.70 s | |
| layers | 300 | 3,000 | 24.95 s | **6.14 s** | 3.3 MB |
| layers | 1,000 | 10,000 | 134.04 s | 34.09 s | |
| chains | (1,000 names) | 1,000 | 5.75 s | 1.53 s | |

Step by step, `layers` at 300: 15.12 s, 7.73 s with facts shown as chosen,
7.04 s with the parts kept, 6.47 s with the facts appended. `queues` at
1,000: 11.80 s, 11.66 s, 4.27 s. The counts (goals, questions, tests) are
unchanged in every row.

**What is left** is still N^2, now only past the budget's sizes: 1.70 s,
6.14 s and 34.09 s for `layers` at 100, 300 and 1,000. The solver grows
linearly (3.4 times for 3.3 times the fields), and `perf` at 1,000 puts
the rest in two places:

- `gatherWith` (about 9 s): each question still visits every part in
  scope, on each round of growing its cone. Indexing the parts by atom as
  they come into scope would make a question its own size.
- `leaveBranch` (about 4 s): each `if` left looks through every definition
  in `state.defined` for those about its value. An index by the key's
  prefixes, kept by `define`, would make it a lookup.

On the CLI the check runs on node about four times slower than natively,
so `layers` at 300 is 25 s there.

**What holds it.** The four re-recorded reports; `refine` (55 cases) and
`oracle` pass with every other report and counterexample unchanged, and
the `reject/refinement-*` cases unchanged; the bench rows above.

## Dgmk19 · A fact is shown as the conjuncts its goal reached, and split once where it is made

As §WR19 says: a goal shows of each fact in its cone the conjuncts its cone
chose, and the fact as written when it chose them all; a fact carries its
conjuncts and their atoms from where it is made; a goal's conjuncts' facts
are appended and deduplicated by their text when shown.

## WR20 · `Bitwise` at every integer type, and a remainder held to too narrow a type (2026-11-16)

§WR15 left `Bitwise` read exactly at `Int` alone: at another type a call
was a value known only by its range, and in a predicate it was not checked.
`Bits.read` now takes the type. Each of `Bitwise`'s instances is the same
two's-complement arithmetic at its own width (`core`'s `Bitwise.geng`), so
§WR12's table holds at `n` bits with three differences:

- the counts clamp at `n`, not 32;
- an unsigned type's `complement x` is `2^n - 1 - x`;
- an unsigned type's two right shifts are both `divFloor (2^k) x`, and its
  `shiftLeftBy` wraps without the sign's offset, `modBy (2^n) (x * 2^k)`.

A run of ones up to an unsigned type's top bit reads the value itself
rather than its remainder by `2^n`, which is the same number: a `UInt8`'s
`and 0xF0 b` is `b - modBy 16 b`. A constant is a `BigInt`, so a 64-bit
mask is read; one outside the type is not read. With every operand a
constant, the remainders are computed: `Bitwise`'s answer at the type.
`operation` takes `$i$Bits$<type>$<method>` at each of the eight types.

**It found a soundness bug in §WR12.** Every atom is held to its type's
range (§WR15), and a remainder's atom with no type is an `Int`. §WR12's
`shiftRightZfBy k x` reads `divFloor (2^k) (modBy (2^32) x)`, whose
`modBy (2^32) x` is `x + 2^32` for a negative `x`: past `Int`. Held to
`Int`, it left a problem with a negative `x` no solution, and so this was
proved:

```
notFive : (x : Int where x < 0) -> (r : Int where r == 5)
notFive x =
    Bitwise.shiftRightZfBy 1 x
```

`shiftLeftBy`'s `modBy (2^32) (x * 2^k + 2^31)` had the same hole, for
the values that wrap past `2^31`. Each atom a reading makes is now typed
by the range it takes: `modBy (2^h)` is `Int` up to `h = 31`, `Int64` up
to 63 and `UInt64` at 64, and a quotient by `2^k` is `Int` of a type of at
most 32 bits and `Int64` of a wider one. The unit tests evaluate every
atom of every reading at every value they try and hold it to its type's
range, which is how this would have been found; §WR12's tests evaluated
the readings but never the bounds every problem puts on their atoms.

**A remainder inside another is shown in parentheses**: `divFloor 2
(modBy 4294967296 x)`, where it was `divFloor 2 modBy 4294967296 x`.
`remainderDisplay` writes an operand that is itself a remainder in
parentheses; every other operand is written as before.

`equal-calls`' `swapped` is refuted with other values: `x = -1`, `y = 0`,
whose `modBy 4294967296 (65536 * y + 2147483648)` is `2147483648`, past
`Int`, which the remainder's `Int` type had ruled out. Both models are
right; the solver could not reach this one before.

**What holds it.**

- `corpus/refine/bitwise-widths`, the 56th case, 16 goals, 12 proved and 4
  refuted: a `UInt8`'s low and high nibbles, its complement, a mask no
  larger than the byte, and a predicate's `Bitwise.and 15 b` proved of
  `modBy 16 b`; an `Int8`'s sign and top bit; a `UInt16`'s high byte; a
  `UInt32` over `2^31` halved; an `Int64`'s low 40 bits; a `UInt64`'s high
  word. Refuted: a byte doubled (`b = 128`), a `UInt32` doubled (`n =
  2^31`), and the two `Int` shifts above, `notFive` among them. The
  checker before this refuted 13 of the 16 with values outside their types
  and proved `notFive`.
- `packages/refine/tests`' `Test.Bits`, 67 new tests: at each of the eight
  types, each method by a constant, read and evaluated at the type's two
  ends, around 0 and around the powers of two at each width's edges,
  against `Bitwise` at that type through `core`'s conversions; masks of
  runs, alternating bits and the type's ends; every count from -2 to two
  past the width; constants alone and `popCount` of one; and every atom of
  every reading within its type. Typing every remainder `Int` again fails
  13 of them, `Int`'s own `shiftLeftBy` and `shiftRightZfBy` among them;
  reading an unsigned `complement` as a signed one fails 4. The suite is
  145.
- `refine` (56 cases) and `oracle` (51 programs, 11,484 questions, Z3
  agreeing on each).

## Dgmk20 · `Bitwise` is read at its own type, and each remainder a reading makes is typed by the range it takes

As §WR20 says: `Bits.read` takes the type, and the formulas are §WR12's at
the type's width, signed or not; each `modBy (2^h)` atom is `Int`, `Int64`
or `UInt64` by `h`, and each quotient `Int` or `Int64` by the type's width,
so that no atom is held to a range narrower than its values.

## WR21 · Survey: bit operations between two values (2026-11-16)

§WR3's second survey, Dgmk5's "surveyed before any solver is chosen": how
often code asks the checker about `and`, `or`, `xor`, `complement`, a shift
by a value and `popCount` between two values, how large those questions
are, and what would answer them.

**Leaning: bit-blast a question whose cone holds such an operation, at
widths no value overflows, to a CDCL SAT solver written in Geng, as Dgmk5
leaned; Z3 stays the oracle. Existing code asks almost no such questions
today: puritty's `vt`, with 191 bit operations between values, makes 4
goals out of 2,142 that reach one. The questions refinements would ask
are small, at most 588 variables and 2,814 clauses at 32 bits, and 16 of
the probe's 17 take a CDCL solver at most 220 conflicts; the one that
relates two `popCount`s takes 6,307. Predicates have to be opened to these
operations first, and `popCount` made a measure. (Gilbert)**

### WR21.1 · What code asks today

The checker reads a bit operation between two values as a call: a value
of its type's range, equal for equal arguments (§WR7, §WR14), nothing more.
In a predicate it is refused (`BIT OPERATION BY A VALUE`), and so is
`popCount` (`NOT A MEASURE`).

`Bitwise` calls in the trees the checker can read, counted by their
first operand (a literal or not, so a named constant counts as a value;
`complement`, `popCount` and `countLeadingZeros` take one):

| tree | calls | by a literal | between values | one operand |
|---|---|---|---|---|
| puritty (58 of its 167 modules) | 788 | 423 | 346 | 19 |
| `core` | 181 | 75 | 104 | 2 |
| `packages/` (Geng's own) | 95 | 35 | 55 | 5 |
| `compiler-common` | 1 | 1 | 0 | 0 |

puritty's `vt` package, where 382 of those calls are, 191 between
values (packing a cell's
style into a word, a bitset of parameters tested by `shiftLeftBy k 1`,
three colour bytes packed into one value, a hash mixed with `xor`), built
with the checker's JSON report: **2,142 goals, and 4 of them reach a
`Bitwise` call at all, all 4 proved.** Its 22 goals not proved are all
`Int` overflow obligations on screen arithmetic (`top * cols`). No
refinement in `vt` says anything about a flag word, so nothing asks. The
demand is from refinements that cannot be written yet, so the survey's
cases are those refinements.

### WR21.2 · The probe

`bench/refine/bit-ops/probe` is 17 goals in the families `open-items.md`
names, each one's truth worked out by hand: flag sets (only allowed flags
passed on; a flag added below 256 stays below 256; flags removed never
added; the lowest set bit is one bit of the set; clearing it leaves one
fewer; `and g (g - 1) == 0` is a single flag; an open mode is read, write
or both), a bitset tested by a variable shift, three bytes packed and one
unpacked, and `xor` (two bytes give a byte; twice by one key undoes it; a
Gray code's successive values differ in one bit). 14 are true and 3 false.

**What the checker does with it today.** 8 of the 17 are refused before
any question is asked: 5 call `popCount` in a predicate, 5 an operation
between values there (2 do both). The other nine are `asked/`:

| goal | true? | today |
|---|---|---|
| `openMode`: `Bitwise.and r 3 /= 0` of `1 <= m <= 3` | T | proved (by a constant, §WR12) |
| `addFlag`: `or` of two flag bytes is a byte | T | refuted, `Bitwise.or flags more = -1` |
| `removeFlags`: `and f (complement g) <= f` | T | refuted, `... = -1` |
| `pack`: three bytes in 24 bits | T | refuted, `Bitwise.or ... = -1` |
| `unpackGreen`: the green byte comes back | T | refuted |
| `mixByte`: `xor` of two bytes is a byte | T | refuted, `Bitwise.xor a b = -1` |
| `undo`: `xor (xor x key) key == x` | T | refuted |
| `shiftedTop`: `shiftLeftBy k 1 >= 1` for `k < 32` | F | refuted, but with `k = 0` and the call `0`: a false model |
| `unpackLeaky`: blue not masked | F | refuted |

Six true goals are refuted, each with a model in which a call has a value
it cannot take (`Bitwise.or 0 0 = -1`). Two smaller things showed: a call
inside a remainder is written without parentheses (`divFloor 256 pack
(modBy 256 red) g (modBy 256 blue)`; §WR20 parenthesises only a remainder
inside another); and a refutation whose model gives a call a value is not
known to be one, which the report should say ("cannot show", with the
model as a guess) rather than "refuted".

### WR21.3 · The same questions as bit vectors

`bench/refine/bit-ops/queries.py` writes the 17 as SMT-LIB `QF_BV` at 32
bits by hand (the hypotheses, and the goal negated; `popCount` as the
usual adder tree, `gray` unfolded) and has Z3 5.1.0 answer each. Then Z3's
tactics bit-blast each to CNF (`tseitin-cnf`), once after its word-level
`simplify` and once without, and Z3's SAT core alone answers each CNF
from DIMACS: its conflicts are how hard the CNF is for a CDCL solver,
which is what one written in Geng would be. Without `simplify` is the
fairer row, since a first encoder in Geng would not have it.

| goal | Z3 | vars | clauses | conflicts | ms | vars, plain | clauses, plain | conflicts, plain | ms, plain |
|---|---|---|---|---|---|---|---|---|---|
| restrict | proved | 0 | 1 | 0 | 2.3 | 125 | 229 | 37 | 1.6 |
| addFlag | proved | 49 | 96 | 0 | 2.1 | 49 | 96 | 0 | 1.5 |
| removeFlags | proved | 3 | 6 | 0 | 1.9 | 3 | 6 | 0 | 2.1 |
| lowest | proved | 319 | 1,204 | 118 | 3.3 | 264 | 1,597 | 220 | 3.2 |
| lowestWrong | refuted, `set = 0` | 186 | 570 | 13 | 2.5 | 185 | 567 | 36 | 1.9 |
| clearLowest | proved | 588 | 2,436 | 4,199 | 37.3 | 445 | 2,008 | 6,307 | 58.7 |
| oneFlag | proved | 342 | 1,346 | 16 | 2.5 | 266 | 1,039 | 7 | 2.3 |
| openMode | proved | 88 | 174 | 0 | 2.2 | 88 | 173 | 0 | 1.5 |
| bitAbove | proved | 327 | 964 | 33 | 2.2 | 359 | 2,020 | 47 | 2.7 |
| shifted | proved | 219 | 2,814 | 32 | 2.8 | 177 | 2,619 | 32 | 2.5 |
| shiftedTop | refuted, `k = 31` | 180 | 481 | 0 | 1.6 | 180 | 481 | 0 | 1.8 |
| pack | proved | 73 | 95 | 0 | 1.5 | 73 | 95 | 0 | 2.0 |
| unpackGreen | proved | 47 | 95 | 0 | 2.0 | 47 | 95 | 0 | 1.5 |
| unpackLeaky | refuted, `g = 0`, `blue = 65280` | 80 | 160 | 16 | 1.6 | 80 | 160 | 16 | 2.2 |
| mixByte | proved | 74 | 173 | 0 | 2.1 | 74 | 173 | 0 | 2.2 |
| undo | proved | 0 | 1 | 0 | 2.3 | 129 | 418 | 128 | 1.8 |
| grayStep | proved | 374 | 1,569 | 27 | 2.6 | 298 | 1,251 | 31 | 2.5 |

The times are the SAT core as a process, best of five, an empty run
being about 1.5 ms of each. All 17 answers are right, the 3 false goals
refuted with real values, and each CNF's answer is the same with and
without `simplify`. Z3 answering the `QF_BV` itself takes 10 ms or less a
goal as it reports its own time (`-st`, to 10 ms), 50 ms for
`clearLowest`.

Sixteen are easy for any CDCL solver: 220 conflicts at most, most of them
none past unit propagation. `clearLowest`, `popCount (and s (s - 1)) ==
popCount s - 1`, is not: 6,307 conflicts, because two adder trees over
related bits must be shown equal, which a SAT solver does by search. A
solver in Geng a few times slower than Z3's core would take a few hundred
milliseconds there, on node more. Relations between two counts are the
family to watch, and a cap on conflicts that answers "could not decide"
(as RF9's grey-shadow cap does) is how a slow one stays bounded.

### WR21.4 · The options

1. **Range lemmas, no new solver.** `and x y` from 0 to `x` when `x` is at
   least 0, whatever `y`; for `x` and `y` at least 0, `or x y` at least
   each and at most `x + y`, `xor x y` from 0 to `x + y`, and each of the
   three below `2^k` when both operands are. By hand, these
   prove `addFlag`, `removeFlags`, `pack` and `mixByte` of the probe's 14
   true goals, and none of the `popCount`, lowest-bit, `undo` or unpacking
   ones. Cheap, but a ceiling, and a step the next option makes unneeded.
2. **Bit-blasting to a SAT solver written in Geng (Dgmk5's lean).** A
   question whose cone holds a bit operation between values, or `popCount`
   of a value, is encoded whole as bits: each atom at its type's width,
   each sum and product at a width no value of it overflows (the Omega
   test works over unbounded integers, so the encoding must not wrap where
   the integers would not: a sum of two 32-bit values at 33 bits, a
   product at 64), `and`/`or`/`xor` bit by bit, a shift by a value as a
   barrel shifter, `popCount` as an adder tree; then Tseitin's encoding
   and a CDCL solver (watched literals, clause learning, restarts:
   MiniSat's design, not measured here for size; RF9's Omega test was
   1,078 lines). Every atom has a type, so every question is finite and
   the procedure complete over what the cone knows: a model's bit
   operations have the values they would have. A question
   with no such operation goes to the Omega test as today. Keeps RF9.1's
   reasons (no 40 MB dependency, one answer on every machine). The oracle
   gate already runs Z3; it gains `QF_BV` queries. `open-items.md`'s model
   checker for pure state machines wants the same SAT solver.
3. **Z3 as a process, opt-in.** Right on all 17 now, at 10 to 50 ms a
   question with startup. Against it, RF9.1 in full, and every machine's
   answer depending on the Z3 it has.
4. **Bits as `Bool`s in today's solver**: `x` as `x0 … x7`, split by
   `Formula.decide`'s `or`s. No new solver, but that splitting is not a SAT
   procedure: 2^n branches for an `n`-bit value. A stopgap for 4-bit sets at
   most.

What any option needs first, in the front end and predicate syntax:
predicates that read `and`, `or`, `xor`, `complement` and shifts between
values, and `popCount` as a measure of an integer (a new kind: `core`'s
measures so far are of containers). `grayStep` needs a small top-level
function unfolded in a predicate's code, which §WR8 does at calls.

**What would hold it**: the probe as a corpus case, its 17 answers as
Z3's; every bit question the refine gate makes, Z3 holding each through
the oracle gate as it holds the Omega test's; and the SAT solver fuzzed
against Z3 on random CNF as `bench/refine/lia/fuzz.py` fuzzed the Omega
test.

## WR22 · A SAT solver in Geng, the prototype (2026-11-16)

Gilbert, 2026-11-16, of §WR21's options: a SAT solver written in Geng,
started as a prototype that measures whether one is fast enough, as
RF9.2's Omega test was. The plan after it: the solver as its own package,
a bit-blaster, the checker routing a question to it when the question's
cone holds a bit operation between values, and only then predicates opened
to those operations and to `popCount` (Dgmk21).

**It is fast enough, and right on every problem it was given. The bit
questions' hardest, `clearLowest`, takes 105 ms natively and 333 ms on
node (Z3's SAT core, 59 ms as a process); every other takes a few
milliseconds. Its search is Z3's equal (its conflicts within 11% of Z3's
on eight of ten hard random problems); each conflict costs
3 to 6 times Z3's, more as learnt clauses pile up, since the prototype
never deletes one.**

### WR22.1 · What it is

`bench/refine/sat/src/Sat.geng`, 713 lines as `geng fmt` lays them out:
conflict-driven clause learning as MiniSat does it. Two watched literals a
clause; the clause of the first unique implication point learnt from each
conflict, and a jump back to its second-highest level; a decision on the
unassigned variable of most activity, bumped by each conflict's clause and
decayed by 0.95 a conflict, with its last value (phase saving); restarts
on the Luby sequence, 100 conflicts a unit. Past a budget of conflicts it
answers `Unknown`. Every array the search writes, the assignment, the
trail, the clause arena, the watch lists (a builder of builders), is an
owned `Array.Builder` written in place (§OW35); the state is one record of
them, taken by every function that writes it. Two things a solver for real
use would do better are left out: a learnt clause is never deleted, and a
decision scans every variable for the most active rather than keeping a
heap. Neither changes an answer.

`src/Dimacs.geng` reads DIMACS and checks a model against every clause
before it is printed, so a wrong model is a failure, not an answer.
`src/Main.geng` is the native front end, `node/Main.geng` the same on
node.

Writing it found nothing in Geng to change: the ownership checker asked
for `taken` on each function that writes the state, refused
`Builder.repeat` of a builder (it would keep one value twice), and refused
reading a field of the state after the state was stored, each rightly.

### WR22.2 · Right

- **The 34 bit questions** of §WR21 (`../bit-ops/queries.py`'s CNFs, with
  and without Z3's `simplify`): every answer Z3's, natively and on node.
- **Random CNF against Z3** (`fuzz.py`), 4,200 problems, every answer
  equal and every model checked:

| family | problems | sat / unsat | conflicts |
|---|---|---|---|
| 3-SAT at 4.26 clauses a variable, 5 to 120 variables, a clause in 50 of one literal and one in 20 of two | 1,000 | 122 / 878 | 3,985 |
| the same, 1 to 12 variables | 1,000 | 586 / 414 | 979 |
| the same, 100 to 200 variables | 300 | 2 / 298 | 1,825 |
| 2-SAT, 1 clause a variable, 5 to 200 variables | 300 | 250 / 50 | 95 |
| 5-SAT at 21 clauses a variable, 10 to 40 variables | 300 | 0 / 300 | 134 |
| 3-SAT at 4.26, 5 to 120 variables, short clauses in 1 problem in 5 | 1,000 | 505 / 495 | 100,695 |
| plain 3-SAT at 4.26, 100 to 200 variables | 300 | 147 / 153 | 856,864 |

The first five ran before the fuzzer was rebalanced: with short clauses in
every problem, most were settled in a few conflicts. Since then one
problem in five has them; the last two are the ones that search.

### WR22.3 · Fast enough

`run.py` builds both front ends and times each solve as the difference of
11 solves and 1 in a process, over 10:

| question | conflicts | natively | on node | Z3's SAT core |
|---|---|---|---|---|
| `clearLowest`, plain CNF | 4,522 | 105 ms | 333 ms | 6,307 conflicts, 59 ms a process |
| `clearLowest`, simplified | 5,595 | 161 ms | 511 ms | 4,199 conflicts, 37 ms a process |
| the other 32 | 0 to 128 | at most 2.3 ms | at most 8.7 ms | at most 220 conflicts |

At the other 32's size the difference of two runs is within the noise of a
process's start; what they show is that none is near a millisecond's order
of the hard one.

On harder problems than the checker asks, ten plain random 3-SAT of 204 to
260 variables at 4.26, one process each, against Z3 on the same files:

| problem | answer | conflicts | prototype | Z3 conflicts | Z3 |
|---|---|---|---|---|---|
| h0, 216 variables | sat | 1,044 | 0.03 s | 1,098 | 0.01 s |
| h1, 260 | unsat | 85,061 | 12.25 s | 77,926 | 2.10 s |
| h2, 236 | unsat | 101,520 | 18.31 s | 92,343 | 2.90 s |
| h3, 217 | unsat | 13,552 | 0.47 s | 12,331 | 0.14 s |
| h4, 204 | sat | 499 | 0.01 s | 1,062 | 0.00 s |
| h5, 260 | unsat | 94,696 | 14.51 s | 96,715 | 2.83 s |
| h6, 231 | unsat | 48,562 | 3.87 s | 54,416 | 1.43 s |
| h7, 232 | sat | 67,289 | 7.73 s | 9,697 | 0.11 s |
| h8, 253 | sat | 2,446 | 0.06 s | 2,485 | 0.02 s |
| h9, 223 | unsat | 23,099 | 1.09 s | 22,038 | 0.35 s |

The conflicts are Z3's within 11% on eight of the ten; the other two are
satisfiable, where luck decides how soon a model is met: h4 took half as
many as Z3, h7 seven times as many. The time a conflict costs is the gap:
3 times Z3's at 13,000 conflicts, 6 times at 100,000, and growing with
them, since every learnt clause is kept and watched (h2's process reached
55 MB). A run of 250 to 300 variables was stopped after one problem passed
two minutes. Learnt-clause deletion (by the clause's count of distinct
levels, as Glucose does) is the first thing the real solver takes, a heap
for decisions the second.

### WR22.4 · What comes next

As the plan says (Dgmk21): `packages/sat`, with learnt-clause deletion,
the decision heap and clause minimisation, its own suite (small problems
against brute force, every model checked, pigeonhole formulas, and
mutations that must fail it: learning off, a watch list not restored) and
`fuzz.py` against Z3 in the bench; then the bit-blaster
(`Geng.Refine.Blast`), each part held exhaustively at 4 to 6 bits and held
against the Omega test on questions both can answer; then the checker's
routing, with the oracle gate writing these questions for Z3 over the
integers; then the predicates.

## WR23 · `packages/sat`: the solver as a package (2026-11-16)

Dgmk21's first step after the prototype: the solver as a package of its
own, `github.com/geng-language/sat`, whose `Geng.Sat` the checker will
call and the model checker for pure state machines (`open-items.md`) can.

**Built, and right on everything it was given: 22 tests on node, the BEAM
and natively; 2,900 random problems and §WR21's 34 against Z3; and every
one of six broken solvers fails the suite. On the hardest bit question it
costs what the prototype did a conflict, 136 ms natively and 433 ms on
node; on ten hard random problems it takes 19.0 s where the prototype took
58.3 s and Z3 9.8 s. Getting there found that a record of builders is
copied at each update on JavaScript unless every path to it is shown to be
its own, and how to keep the solver's that way.**

### WR23.1 · What it adds to the prototype

- **Learnt clauses reduced**, Glucose's way: each learnt clause keeps its
  count of distinct levels (LBD); at 2,000 conflicts and then 300 later
  each time, the half with the most levels, then the longest, is deleted,
  but for one of two levels or fewer and one that is the reason a variable
  is assigned. A deleted clause is marked and dropped from a watch list
  when the list is next walked; its literals stay in the arena, so a
  reason read in analysis still reads.
- **A heap of variables by activity**, each one's slot kept, in place of
  scanning every variable at each decision; a bump moves the variable up,
  backtracking puts the unassigned back.
- **The learnt clause minimised**, MiniSat's basic way: a literal whose
  reason's other literals are all in the clause, or assigned before any
  decision, is dropped.
- **`Options`**: the conflict budget and the reduction's schedule, so that a
  test can reduce every few conflicts; `Result` says how many clauses were
  deleted.
- A satisfied clause is left as it is when its watched literal is made
  false; a clause that moves its watch writes its literals in one update;
  only a clause that implies a literal has it moved first.

### WR23.2 · Right

`packages/sat/tests` (the `sat` suite, 22, on node, the BEAM and
natively): small cases (an empty clause, a tautology, a repeated literal,
a chain of implications, a literal past the variables); 500 random
problems of 1 to 10 variables against brute force, twice, once with
clauses reduced every few conflicts; every model checked against every
clause; 100 problems of 30 to 80 variables at 4.26 clauses a variable made
to hold of a hidden assignment, all satisfiable, twice; pigeonhole
formulas of 2 to 6 holes, unsatisfiable, and with as many pigeons as
holes, satisfiable; a parity chain held both odd and even; the budget's
`Unknown`; and the reduction deleting clauses and not before its schedule
says.

Each of six broken solvers fails it:

| broken | how the suite fails |
|---|---|
| a literal dropped from a learnt clause though its reason does not imply it | 2 tests, the hidden-assignment problems answered unsatisfiable |
| a watch list emptied after it is walked | 4 tests |
| a new watch not added when a clause moves its watch | 7 tests |
| a reason's implied literal not moved first | hangs (the suite's 400 s) |
| the learnt clause not added | hangs |
| the jump one level short of the learnt clause's | hangs |

The minimisation was missed at first: problems of 10 variables seldom
learn a clause where it matters, and §WR22's fuzzer caught it on its
fourth problem of 20 to 60. The hidden-assignment problems are what catch
it in the suite, with no Z3. A broken solver that hangs loops inside one
conflict's analysis, where no conflict is counted, so the budget does not
end it; every test has a budget of 100,000 conflicts so that one that
stops learning answers `Unknown` and fails. Two changes that are policy,
not soundness, pass, as they should: deleting a clause of two levels or
fewer, and deleting a reason (whose literals stay readable).

`bench/refine/sat` now builds `Geng.Sat`: every answer on §WR21's 34 CNFs
is Z3's, natively and on node, and on 2,900 random problems against Z3
(`fuzz.py`, seeds 31 to 35, the families of §WR22.2) every answer agrees.

### WR23.3 · What a record of builders costs on JavaScript

The package as first written, one record of 33 fields, took 363 ms
natively and 8,934 ms on node on `clearLowest` (the prototype's 105 and
333). Node's profile: 77% in `_Record_update`. Two things compound.

- **The update copies.** `{ s | f = v }` is `_Record_update`, which copies
  every field into a new object, unless `Core.Pass.InPlace` (`m4-puritty.md`
  §VA17, D984) shows the record is reached only through the update's base,
  when it is `_Record_assign`, written in place. A builder inside is
  written in place either way; the record around it is what is copied.
- **A copy of a big record is slow on V8.** `_Record_update` builds the copy
  with `for … in` into `{}`, and from 20 fields V8 keeps the object as a
  dictionary (`%HasFastProperties`; §WR24 has why, and first said "past
  16"): measured, a copy is 0.21 µs at 16 fields, 1.21 µs at 20 and 1.69 µs
  at 33. §WR24 writes an update as a spread instead.

The solver updates its state at every step of propagation, of the heap and
of analysis, so every step copied 33 fields into a dictionary. What fixed
it, measured on `clearLowest` on node: the state split into records of at
most 13 fields (the assignment, the trail, the heap, the clause database
and the state that holds them), 1,412 ms; `visit` updating the state only
when it writes, 969 ms; then every update made in place, 433 ms, the
prototype's cost a conflict (74 µs; 23 µs natively, 136 ms).

`GENG_INPLACE_REPORT=<file>` lists each update and why it copies. The pass
proves a function's parameter exclusive only when every call hands it a
value nothing else holds, a fixed point over the program, so one call that
does not poisons every function downstream; here two did:

- `(addClause cleaned 0 s).s`, a field of a call's result taken directly
  ("a field of something not a local"): bound by a `let` first, it is the
  call's own.
- `reduce` ranked the learnt clauses by handing `s.d` to a function whose
  result went to `Array.sortBy` and `Array.map`, which may keep what they
  are given, so the state was "kept": reading the counts out as arrays of
  numbers first (`Builder.slice`) holds nothing of the state.

After the two, all 46 of `Geng.Sat`'s updates are in place. A lambda that
captures the state is refused by the ownership checker outright (a
function takes what it captures when it is made), so the solver loops by
recursion where a fold would capture it.

### WR23.4 · Fast enough

`run.py`, per solve, the difference of 11 solves and 1 in a process:

| question | conflicts | natively | on node | the prototype |
|---|---|---|---|---|
| `clearLowest`, plain CNF | 5,768 | 136 ms | 433 ms | 4,522 conflicts, 105 ms and 333 ms |
| `clearLowest`, simplified | 6,027 | 166 ms | 526 ms | 5,595 conflicts, 161 ms and 511 ms |
| the other 32 | 0 to 294 | at most 5.7 ms | at most 22 ms | |

Per conflict it is the prototype's; the conflicts are a different
search's, since decisions now break ties by the heap and not by variable
number.

The ten hard random problems of §WR22.3, one process each:

| problem | answer | conflicts | `Geng.Sat` | the prototype | Z3 conflicts | Z3 |
|---|---|---|---|---|---|---|
| h0, 216 variables | sat | 764 | 0.02 s | 0.03 s | 1,098 | 0.01 s |
| h1, 260 | unsat | 85,075 | 3.74 s | 12.25 s | 77,926 | 2.10 s |
| h2, 236 | unsat | 121,716 | 6.02 s | 18.31 s | 92,343 | 2.87 s |
| h3, 217 | unsat | 13,170 | 0.35 s | 0.47 s | 12,331 | 0.14 s |
| h4, 204 | sat | 1,958 | 0.05 s | 0.01 s | 1,062 | 0.01 s |
| h5, 260 | unsat | 106,774 | 5.02 s | 14.51 s | 96,715 | 2.79 s |
| h6, 231 | unsat | 58,657 | 2.23 s | 3.87 s | 54,416 | 1.42 s |
| h7, 232 | sat | 27,270 | 0.88 s | 7.73 s | 9,697 | 0.11 s |
| h8, 253 | sat | 376 | 0.02 s | 0.06 s | 2,485 | 0.02 s |
| h9, 223 | unsat | 22,114 | 0.67 s | 1.09 s | 22,038 | 0.35 s |
| all ten | | 437,874 | 19.0 s | 58.3 s | 370,111 | 9.8 s |

On the six unsatisfiable ones a conflict costs 1.5 to 2.3 times Z3's (h1
44 µs against 27, h2 49 against 31, h3 27 against 11), where the
prototype's grew to 6 times as its learnt clauses piled up: the reduction
keeps the clause set from growing with the conflicts. The next step is the
bit-blaster (Dgmk21's second).

## WR24 · A record update on JavaScript is a spread (2026-11-16)

§WR23.3 found an update of a record of 33 fields 1.69 µs on node, and
registered it. Why, and the fix:

**Why from 20 fields.** `_Record_update` began with `{}` and wrote each field
with `newRecord[key] = …`, the key a variable. `{}` has room for 4 fields in
the object (`%DebugPrint`: "inobject properties: 4"); the rest go to a
backing store that grows 3 at a time. V8 (`Map::TooManyFastProperties`, as
we read it) lets a store by a computed key fill at most 12 fields of that
store, checked when it is full, where a store by a name written in the code
may fill 128; past the limit the object becomes a dictionary. 4 and 15 is
19, so the 20th field turns it: node 22 keeps a copy of 19 fields fast and
not one of 20. The same fields written by name stay fast at 33, and
`Object.assign({}, r)` turns at 20 too.

**And slow before that.** The helper was one site that every record of a
program passed through, its loop a keyed load and store for each field. Per
update, node 22, a record of 4, 16 and 33 fields:

| update | 4 | 16 | 33 | 8 shapes at their own sites |
|---|---|---|---|---|
| `_Record_update`, `for … in` | 55 ns | 193 ns | 978 ns | 313 ns |
| the helper as `{ ...o, ...u }` | 57 ns | 177 ns | 385 ns | 166 ns |
| `{ ...o, f: v }` where it is written | 11 ns | 22 ns | 34 ns | 20 ns |

A spread where the update is written copies the base's shape, which the site
has seen, in one step, and the field it names is a store to a field the copy
has; through one helper the site sees every shape. So
`Generate.CoreJS.Expression` writes `{ r | f = v }` as `{ ...r, f: v }`
(`JS.TrackedUpdate`), and `_Record_update` is gone. A record has only its own
enumerable fields, which is what both copied, and the spread evaluates the
base and then the values in order, as the call did. An update
`Core.Pass.InPlace` marked is `_Record_assign` as before: 17.7 ns against
4.6 for a store written as `(r.f = v, r)`, registered (`open-items.md`).

**Measured on the solver**, on node: `bench/refine/sat`'s node front end
built against each solver and each compiler, the best of three runs, a
solve of `clearLowest` the difference of 6 solves and 1 in a process:

| solver | question | `_Record_update` | spread |
|---|---|---|---|
| `Geng.Sat` as built, every update in place | `clearLowest`, a solve | 515 ms | 531 ms |
| | h1, a process | 11.9 s | 12.1 s |
| | h9, a process | 2.15 s | 2.13 s |
| §WR23.3's first, one record of 33 fields | `clearLowest`, a solve | 8,113 ms | 457 ms |
| | h1, a process | 199.6 s | 12.6 s |
| | h9, a process | 44.5 s | 2.7 s |

The solver as first written, with 33 fields copied at nearly every step, is
now as fast as the one split into records of 13 and made to update in place:
what §WR23.3 had to do by hand, the spread does. Built, it stays as it is.

`corpus/accept/wide-record-update` holds it on every target: a record of 24
fields updated in one field and in three, the base read after, two fields
swapped from the base, and a thousand updates in a row each kept. With the
spread written after the fields (`{ f: v, ...r }`), four rows fail.

## WR25 · The bit-blaster (2026-11-16)

Dgmk21's second step: `Geng.Refine.Blast` writes a question as a graph of
gates (`Geng.Refine.Aig`), the graph as clauses, and has `Geng.Sat` answer
them. It is not yet called by the checker; the routing is the next step.

**Built, and right on everything it was given: 41 tests on node, the BEAM
and natively, every word operation against every value at 4 to 6 bits,
each `Bitwise` method at `Int8` and `UInt8` against `core`'s own, and 150
random problems against the Omega test; seven broken blasters each fail
the suite. All 17 of §WR21.2's goals are answered right, 16 of them in 11
ms or less natively and 33 on node; `clearLowest` takes 213 ms natively
and 688 on node, its 6,099 conflicts about what Z3's own CNF of it costs
(§WR21.3, 6,307).**

### WR25.1 · What it is

`Geng.Refine.Aig` is an and-inverter graph with `xor` nodes. A literal is
`2 * node`, or `2 * node + 1` negated; node 0 is false. A gate asked for
twice is the same node (a `Dict` keyed by its two literals), and one with a
constant or two alike folds. An `xor` takes its inputs' negations out to
its result, so `a xor b` and `not a xor b` are one node. A word is an
array of literals, lowest bit first, read as two's complement, and every
operation keeps the width it is given and wraps there: `add`, `sub`,
`negateWord`, `mulConstant`, `mul`, `shiftBy` (left, right with the sign,
right with zeros), `popCount` (an adder tree), `isZero` and `sign`.
`toCnf` writes the roots' cone by Tseitin's encoding: node `n` is variable
`n + 1`, three clauses for an `and`, four for an `xor`.

`Geng.Refine.Blast` gives each atom a word at its type's width (an
unsigned type's `n` bits and a sign of 0), and reads:

- **a linear form** at a width it cannot overflow:
  `bitLength(Σ|c|·2^(w−1) + |k|) + 2` bits, so `>= 0`, `== 0` and `/= 0`
  are its sign and whether it is zero;
- **a `Bitwise` call between values** (an atom `Atom.callParts` reads as a
  `Bitwise` method of a `Bits` type) from its operands' words, each
  operand's linear form wrapped at the type as the machine does it; a
  shift's count is wrapped at 32 bits and, as `core`'s, below 1 leaves the
  value and at the width or more saturates;
- **a product atom** `p[x*y]` exactly, at the width of both factors;
- **any other atom** as inputs, free in its type's range.

A model is read back by evaluating the graph from the inputs' values,
since a node outside the clauses' cone is a variable no clause holds.

### WR25.2 · Right

`packages/refine`'s suite goes from 145 tests to 186:

- **`Test.Aig`, 20**: `add`, `sub`, `negateWord`, `mul` and `mulConstant`
  at every value of their inputs at 4 to 6 bits; `and`, `or`, `xor` and
  `popCount` likewise; `isZero`, `sign`, `resize` and `constant`; shifts
  of 4 bits by every 6-bit count and of 8 bits by every 5-bit one; gates
  shared and folded, an `xor`'s negations taken out; and 300 random
  graphs of 3 to 8 inputs, `Geng.Sat`'s answer against every assignment,
  each model checked.
- **`Test.Blast`, 21**: each method between values at `Int8` and `UInt8`
  against `Bitwise` itself over every pair of operands, and that no other
  value of the call is possible; ten of §WR21.2's goals at `Int` and
  `UInt16`, three refuted with the values that refute them; products and
  wide forms; and 150 random linear problems over an `Int8`, a `UInt8`
  and an `Int16` against `F.satisfiable` (the Omega test), each answer
  the same and each model checked.

Seven broken blasters, each failing the suite: a form computed at its
type's width and not wider (7 tests fail), a shift that does not saturate
(6), an unsigned value read as signed (2), a signed right shift bringing
in zeros (1), an `xor` missing its fourth clause (17), an `xor` evaluated
as its negation (13) and a cone that stops at node 40 (12).

### WR25.3 · Fast enough

`bench/refine/blast/run.py`, per goal, the difference of 11 answers and 1
in a process, on an idle machine, as built:

| goal | answer | nodes | clauses | conflicts | natively | on node |
|---|---|---|---|---|---|---|
| restrict | proved | 162 | 293 | 33 | 0.96 ms | 4.58 ms |
| addFlag | proved | 515 | 1,152 | 37 | 2.58 ms | 8.97 ms |
| removeFlags | proved | 338 | 777 | 138 | 3.49 ms | 9.42 ms |
| lowest | proved | 462 | 1,296 | 206 | 7.43 ms | 24.66 ms |
| lowestWrong | refuted, `s = 0` | 196 | 517 | 36 | 1.86 ms | 6.31 ms |
| clearLowest | proved | 738 | 2,377 | 6,099 | 213.15 ms | 687.55 ms |
| oneFlag | proved | 568 | 1,651 | 49 | 2.33 ms | 7.87 ms |
| openMode | proved | 264 | 531 | 2 | 1.23 ms | 2.99 ms |
| bitAbove | proved | 751 | 1,982 | 218 | 10.43 ms | 32.02 ms |
| shifted | proved | 651 | 1,783 | 60 | 4.22 ms | 16.45 ms |
| shiftedTop | refuted, `k = 31` | 414 | 978 | 0 | 1.69 ms | 3.01 ms |
| pack | proved | 675 | 1,484 | 74 | 2.99 ms | 12.17 ms |
| unpackGreen | proved | 368 | 764 | 50 | 3.36 ms | 8.27 ms |
| unpackLeaky | refuted, `g = 0` | 355 | 799 | 28 | 1.85 ms | 5.97 ms |
| mixByte | proved | 515 | 1,184 | 17 | 1.97 ms | 6.07 ms |
| undo | proved | 403 | 1,171 | 376 | 10.03 ms | 32.97 ms |
| grayStep | proved | 557 | 1,704 | 75 | 3.05 ms | 10.08 ms |

`clearLowest` under each encoding tried in turn:

| encoding | nodes | clauses | conflicts | natively | on node |
|---|---|---|---|---|---|
| `and` nodes, every node written | 1,289 | 3,771 | 8,649 | 443.84 ms | 1,506.81 ms |
| the roots' cone | 1,289 | 3,750 | 8,811 | 433.86 ms | 1,473.83 ms |
| `xor` nodes | 738 | 2,377 | 6,099 | 213.15 ms | 687.55 ms |

The cone takes up to nearly half the clauses off the easy goals (`openMode`
1,288 to 703) and nothing off `clearLowest`, whose graph is all needed.
An `xor` of `and`s is three nodes and nine clauses where Tseitin's is one
variable and four, and adders and `popCount` are mostly `xor`: it halves
`clearLowest`. Z3's CNF of it, plain, is 445 variables and 2,008 clauses
(§WR21.3), and `Geng.Sat` answers that in 136 ms natively and 433 on
node (§WR23.4); ours is a third larger and as hard, 35 µs a conflict
natively against 24. A refutation's values may differ between runs of
the bench (`unpackLeaky`'s `blue`); each is checked by the program.

The next step is the routing (Dgmk21's third): a question whose cone
holds a bit operation between values goes to the blaster, and the oracle
gate writes these questions for Z3.

## WR26 · The checker asks the bit-blaster (2026-11-17)

Dgmk21's third step: the checker puts a question to `Geng.Refine.Blast` when
the Omega test cannot answer it, and the oracle gate holds those answers.

**Of `corpus/refine/bits-between`'s 19 goals over bit operations between
values, the Omega test alone refuted all 19, 15 of them with values no
program can have (`Bitwise.and 0 0 = -1`); now 15 are proved and the 4
false ones refuted with values that break them (`s = 0`, `k = 31`). Six
refutations already in the corpus had impossible values and now have true
ones. Z3 holds every such question as bit vectors, and six broken
semantics in that encoding each fail the gate.**

### WR26.1 · The routing

`Check.solve` asks the Omega test first, as before, and a proof there
stands. A question that is not proved and names a `Bitwise` call between
values (`Blast.isBitCall`: `and`, `or`, `xor`, `complement`, a shift by a
value, `popCount`; one by a constant is read exactly already, §WR12) goes
to the blaster with the same hypotheses, a product's bounds among them:

| the blaster says | the goal is |
|---|---|
| unsatisfiable | proved |
| a model | refuted, with the model's values |
| past 100,000 conflicts | undecided |

No goal the Omega test proves moves, so the corpus moves only where it
refuted. The budget is 16 times `clearLowest`'s 6,099 conflicts (§WR25.3),
about 3.5 s natively and 11 s on node at its rate; the corpus's questions
take at most `clearLowest`'s.

**Small values.** A solver's model is any that satisfies, its values what
its decisions on gates left them: `Bitwise.and a b < 0` came back as
`a = -2113927168`, `b = -2147483648`. Deciding inputs first, or giving a
signed atom its bits relative to its sign, did not change that, since after
the first conflicts gate nodes outrank the inputs in the decision heap. So
`Blast.satisfiable` takes its model and, for each atom that is not a call
or a product in turn, asks again with the atom held to 0, else 1, else -1,
with what it held before, each time under 1,000 conflicts; an atom it
cannot hold keeps the last model's value. `a` and `b` are then -1; `apart`'s
counts are told apart by `x = 1, y = 0`.

### WR26.2 · What moved

`corpus/refine/bits-between` is §WR21.2's goals written as code's own,
the predicates over the results since predicates cannot yet name these
operations (§WR21.4), and six shifts at the edges of `core`'s clamp
(`Bitwise`: a count below 1 is the identity, one of the width or more
gives 0, or -1 for a negative value shifted with its sign):

| goal | the Omega test alone | now |
|---|---|---|
| `removeFlags`, `addFlag`, `mixByte`, `common` (`UInt8`) | refuted | proved |
| `pack`, `unpackGreen` | refuted | proved |
| `shifted`, `gone`, `kept`, `signOnly`, `zerosOnly`, `byteGone` (`UInt8`) | refuted | proved |
| `lowest`, `clearLowest`, `undo` | refuted | proved |
| `unpackLeaky` | refuted | refuted, `g = 0`, `blue = 256` |
| `shiftedTop` | refuted | refuted, `k = 31` |
| `almostGone` | refuted | refuted, `k = 31`, `x = 1` |
| `lowestWrong` | refuted | refuted, `s = 0` |

The case builds in 2.9 s on node, `popcount`'s in 0.7.

Six refutations in four cases had values a call could not take and now
have ones it does: `popcount`'s `apart` (`popCount x = 0` with `x = -1`,
now `x = 1, y = 0`), `fewer` and `shortTable` (`popCount x = 32` with
`x = 0`, now `x = -1`); `widths`'s `nine` (`popCount b = 8` with `b = 0`,
now `b = 255`); `bitwise-constants`'s `both` (`Bitwise.and a b = -1` with
`a = b = 0`, now -1 each); and `equal-calls`'s `swapped`. §WR21
registered that a refutation whose model gives a call a value may be
impossible; it is settled for `Bitwise`'s calls, and still so for others.

`packages/refine`'s suite goes to 188, with two tests that a model's values
are made small: `a = b = -1` for an `and` below 0, and an atom held to 0 where
another is held above 5.

### WR26.3 · The oracle

Over `Int`, Z3 knows a call as a value of its range, as the Omega test does,
so it could not hold the blaster's proofs, and it took the old models'
impossible values. The checker now writes, for each `Bitwise` call and
product a question names, a line saying what it is:

    ; define (popCount Int |u[…]| (+ (* 1 |v1|) 0))

and `harness/oracle_bits.py` writes a question with a bit call as
`QF_BV`, apart from the blaster's code: one width for the question, two
bits past the largest bound of an atom, a product or a linear form
(`Σ|c|·2^bits + |k|`), so that no arithmetic there wraps where the
integers would not; every other atom held to its type's range; each call
its operands' low `n` bits, `core`'s method with Z3's operators, widened by
its type's sign. Z3's incremental solver, which `push` gives, took
`clearLowest` past the 20 s timeout after the case's other questions,
where alone it answers in 0.08 s; `(check-sat-using (then simplify
bit-blast sat))` answers it in 0.07 s in place. Over `Int` with
`int2bv` and `bv2int` it did not answer `clearLowest` in two minutes.

Each of these breaks of the encoding fails the gate:

| break | fails |
|---|---|
| `and` and `or` swapped | `bits-between` 7, `equal-calls` 1 |
| a left shift past the width not 0 | `bits-between` 2 |
| a signed right shift past the width 0 | `bits-between` 1 |
| a count of -1 shifting | `bits-between` 1 |
| `popCount` missing the top bit | `popcount` 2, `widths` 1 |
| a result widened by zeros at a signed type | `bits-between` 2, `bitwise-constants` 1, `equal-calls` 1 |

And `popcount`'s old model for `fewer`, `x = 0` with a count of 32, put
back: Z3 finds the goal holds there ("the checker's model does not break
the goal").

The next step is the predicates (Dgmk21's fourth): `and`, `or`, `xor`,
`complement` and shifts between values in a predicate, and `popCount` as
a measure.

## WR27 · Bit operations between values in a predicate (2026-11-17)

Dgmk21's fourth step: a predicate may say what §WR26 lets the checker
answer.

**`Bitwise.and a b`, a shift by a value and `Bitwise.popCount x` are read
in a predicate as the atom the same call is in code, so a fact one gives
reaches the bit-blaster and a goal one makes is its to answer.
`corpus/refine/bits-predicates`'s 14 goals: 10 proved, and the 4 false
ones refuted with values that break them.**

**The front end.** §WR12 refused a call with no constant where one was
needed (`BIT OPERATION BY A VALUE`), since the checker could read only a
sum of remainders. Now canonicalization takes any of `Bits`' methods with
its operands, and the error is gone, with its two reject cases. Both
parsers read `Bitwise.popCount` as `complement` is read: one operand,
written as a remainder's (a literal, a name and its fields, a negation, or
a chain in parentheses). Before, `popCount` was parsed as a measure
(applied to a name only) and refused there as `NOT A MEASURE`, since it is
a method, not one of `core`'s measures. As a remainder's operand,
`Bitwise.popCount Array.length items` is refused where it stands, as code
reads it as two arguments (`corpus/reject/refinement-popcount-operand`);
the measure is written in parentheses.

**The checker.** `Check.term` reads a predicate's call as before, by a
constant through `Bits.read`, and otherwise as the atom `pureCallAtom`
makes of it. That is `pureCall`'s key, split out of it: the function, with
its instance, and the operands' linear forms, so `Bitwise.and a b` in a
predicate is the atom `Bitwise.and a b` is in the body. `predicate` keeps no
state, so `unfoldMeasures`, which every checker path runs a predicate
through first, names each such atom for the report as code's are
(`nameBitCalls`). Without the name, an atom is shown by its key
(`u[core%3ABitwise%2E$i$Bits$Int$and/…]`).

| goal | answer |
|---|---|
| `intersect`: `r == Bitwise.and a b` of `Bitwise.and b a` | proved |
| `join`: `r == a + b` of `Bitwise.or a b`, given `Bitwise.and a b == 0` | proved |
| `single`: `Bitwise.and x (x - 1) == 0`, given `Bitwise.popCount x == 1` | proved |
| `single`: `x - 1` within `Int` | refuted, `x = -2147483648`, whose count is 1 |
| `fewer`: a count below `x`'s after clearing the lowest bit | refuted, `x = 0` |
| `twice`: `2 * Bitwise.shiftLeftBy (k - 1) 1 == Bitwise.shiftLeftBy k 1`, `1 <= k <= 30` | proved, and the product within `Int` |
| `zeros`: `popCount b == 8 - popCount (complement b)` at `UInt8` | proved |
| `within`: a `Mask`'s `some` from 0 to its `all`, by the field's `Bitwise.and some all == some` | proved |
| `pack`: `join lo (Bitwise.shiftLeftBy 4 hi)` for two nibbles | proved |
| `doubled`: `join x x` | refuted, `x = 1` |
| `narrowed`: a `Mask` of `Bitwise.and g all` | proved |

`single`'s overflow is real: the smallest `Int` has one bit set. The case
checks in 2.6 s. Z3 agrees on its 16 questions in the oracle gate.

**What holds it**: `bits-predicates` and the reject case; giving the
predicate's atom a key that is not code's (an extra operand) moves 11 of
the 14 goals, each refuted with an atom shown by its key. `compiler-common`'s
parser suite goes to 510: `popCount` of a remainder's operand, and of a
measure unparenthesized refused. `gren-format-lib`'s
`Refinements/BitwisePredicates` fixture gains an operation between values,
a shift by a value and `popCount` of a chain, and its random generator
writes them from a stream of its own.

## WR28 · Survey: refinements on an array's elements (2026-11-17)

§WR3's next survey: "an array's elements can carry a refinement, including
one that names another field, so a table of indexes into another table is
checked once, where it is built, rather than at every read." A screen of
cells whose colour indexes are valid in a 256-entry palette, a graph's
adjacency entries below its node count, a histogram's bins.

**Code reads 11 tables of indexes today, each through a default no run
takes; the probe's 15 goals are all refused, at the first refinement in a
type argument. Every question an element refinement asks is linear, one
fresh atom for "an element", so the Omega test answers them as they are;
the work is in the front end, Core's paths and a table of `core`'s array
functions. Ten of those functions say nothing of their result's length,
which the probe needs first.**

### WR28.1 · What code asks today

`bench/refine/elements/census.py` finds each name bound to an array's
element (a `Just` of a read, a `getProven`, a lambda's parameter given to a
fold or a map) and counts the ones used as another array's index, or tested
against a bound, within the lines under the binding:

| tree | element reads | used as an index | tested against a bound |
|---|---:|---:|---:|
| puritty `vt` | 137 | 3 | 6 |
| puritty `app` | 360 | 3 | 31 |
| puritty `packages` | 278 | 6 | 23 |
| `core` | 44 | 0 | 2 |
| `packages/` (Geng's own) | 1,088 | 6 | 41 |
| `compiler-common` | 7 | 0 | 2 |
| `compiler-node` | 12 | 0 | 0 |
| `gren-format-lib` | 137 | 0 | 5 |

Read by hand, the 18 index rows are 11 tables of indexes, each read
through a default or a test that never fails: puritty's styles table by a
style id (`Maybe.withDefault plainAttrs`), its pages by a span's page, its
word table by a cell's word, three filters' orders into the rows they
filter (`== Just True`); the SAT solver's clause numbers into its dead marks
and into its sizes and levels (`Maybe.withDefault 0`), the AIG's literals
into a model and a mark table, the ownership checker's lent arguments into
its binders. The other seven are six reads of an index plus one in a test,
genuinely absent at the end, and a range's offsets. The bound rows are
nearly all data read and classified (a character's class, a digit), not an
invariant held. As §WR21 found for bit operations, the demand is in the
refinements that cannot be written: no code states a table's invariant,
since nothing could check it.

### WR28.2 · The probe

`bench/refine/elements/probe` is 15 goals, 11 true and 4 false:

| goal | true? | what it needs |
|---|---|---|
| `colourAt`: a cell's index read with `getProven` into the palette | T | an element read gives the element's fact |
| `paint`: `Array.set` of an index proved in range | T | a write owes the element's fact |
| `paintPast`: `Array.set` of 256 | F | the same, refuted |
| `blank`: `[0, 7, 255]` as cells | T | a literal owes each element's |
| `blankPast`: `[0, 256]` | F | the same, refuted |
| `quantize`: `Array.map (\x -> modBy 256 x)` as cells | T | a map's callback owes it at its result |
| `extend`: `Array.pushLast` of an index in range | T | a write, and the rest kept |
| `degreeOfEnd`: an edge's end indexes the degree table | T | an element's fact naming another field, `e < nodes` |
| `addNode`: one more node | T | a named field changed: every element's fact still holds, `e < nodes` ⇒ `e < nodes + 1` |
| `dropNode`: one fewer node | F | the same, refuted at `e = nodes - 1` |
| `histogram`: each sample a bin of `Array.update` | T | a fold's element gives its fact; `update` keeps the length |
| `everyBin`: `Array.range 0 (n - 1)` as bins | T | `range`'s elements and length |
| `sizeOfLive`: a live entry indexes the sizes | T | a fact naming another field's length |
| `grow`: the sizes grown | T | a named length changed, `c < len` ⇒ `c < len + 1` |
| `shrink`: the sizes shrunk | F | refuted at `c = len - 1` |

**Today** every goal is refused before a question is asked:
`MISPLACED REFINEMENT` at `cells : Array (c : Int where 0 <= c && c < 256)`,
"an argument of a type is no such value". Without the element
refinements, the same code asks what `core` should already answer and does
not: `histogram`'s `Array.length r == n` is refuted (`Array.update`'s
result has no length, so the fold's inferred invariant is `True`), and so
is `everyBin`'s (`Array.range` has none either), and `getProven k` over
`Array.range 0 (n - 1)` is refuted at `k = -1`.

### WR28.3 · What it takes

**One atom for "an element".** An element refinement is a predicate over
a bound name, `c` in `Array (c : Int where 0 <= c && c < 256)`. The checker
can keep, for each array value it knows, a fact over a fresh atom that
stands for any of its elements, and every use is one question with no
quantifier in it:

- a read (`get`'s `Just`, `getProven`, `first`, a fold's or a map's
  parameter) is a fresh atom with the fact assumed;
- showing an array meets a refinement `P` is `fact(e) ⇒ P(e)` for a fresh
  `e`: a literal's fact is `e == 0 || e == 7 || e == 255`, a `set`'s is the
  old fact or `e == v`, a map's is its callback's result for a fresh
  parameter with the source's fact;
- a named value changed, `nodes` to `nodes + 1`, with the array kept, is
  the same implication with the new value.

All of it is linear arithmetic the Omega test decides; the oracle holds it
as it holds every other question. The fold that walks an array is already
a loop over a fresh element each turn (`foldAsLoop`), where the fact goes
in.

**`core`'s array functions.** `Array` exposes 57 functions. As to elements
they are of four kinds: 10 give one out (`get`, `getProven`, `first`,
`last`, `findFirst`, `findLast`, `minimum`, `maximum`, `popFirst`,
`popLast`), about 21 pass one to a callback (the maps, folds, filters,
finds, `any`, `all`, `partition`, `sortBy`, `sortWith`, `update`), about
20 keep their input's (`reverse`, `slice`, the `take`s and `drop`s,
`sort`, `remove`, `append`, `flatten`, `keepIf`), and about 18 write new
ones (`singleton`, `repeat`, `range`, `initialize`, `set`, `setMany`,
`insert`, the pushes, `splice`, the maps' results, a literal). Their
signatures cannot say it: "the result is an element of `array`" needs a
refinement that is a parameter of the signature (RX8.3's braces, Liquid
Haskell's abstract refinements), which is a design of its own. A table in
the checker, as `core`'s measures are a table (§RF2), says it for these.
`Array.Builder` has the same four kinds.

**Lengths first.** Ten of `Array`'s functions give no length today:
`singleton`, `initialize`, `range`, `rangeChecked`, `setMany`, `update`,
`insert`, `dropFirst`, `dropLast`, `takeLast`. `histogram` and `everyBin`
need two of them whatever is built for elements; each is a result
refinement in `core`'s own signature, as `set`'s and `pushLast`'s are.

**The front end.** A refinement in a type argument is refused by
canonicalization (TO15.3, "type arguments stay refused" in Dnene21).
Allowing it at `Array` and `Array.Builder`, in a signature's argument or
result and in a record field, needs a new step in a name's path in Core
(`[StepArg 0, StepElement]`, a wire change), the predicate's names resolved
as a field's are (other fields, other arguments), and the published
interface carrying it (§RF11): an array is immutable, so an element
refinement is covariant, weakened where it is read and strengthened where
it is given, as an argument's and a result's are. A plain `Array Int`
given where an element refinement is asked is shown only by how it was
built; one from a function whose signature says nothing cannot be, and is
"cannot show" as any unknown value is.

### WR28.4 · The options

1. **Lengths, no syntax.** The ten length refinements in `core`'s
   signatures. Small, needed by any option, and answers `histogram`'s and
   `everyBin`'s length today.
2. **Element refinements on `Array` and `Array.Builder`, by a table.** The
   syntax in a type argument of those two; `StepElement` in Core; the
   checker's element fact, read and owed by a table of `core`'s functions,
   the rest of `core` and every other function by its signature. Element
   predicates may name what a field's may. Settles the probe's 15.
3. **Abstract refinements** (RX8.3's braces) in place of the table:
   `core`'s signatures say what each function does with elements, and a
   program's own generic functions can too. General, and the right end
   point, but a syntax and a design of their own, and the table is what it
   would replace one function at a time.
4. **Other type arguments by the same table**: `Maybe`'s payload
   (`findIndex`'s index in range), `Dict`'s values. After 2, on the same
   machinery.

**Leaning: 1, then 2; 4 as each is asked for; 3 when a program's own
generic functions need it.** Each is built as the pieces before were: a
corpus case from the probe, the reject cases for what stays refused (a
refinement in another type's argument), `refine` and `oracle` held, and
the census's 11 tables written with element refinements and counted again.

### WR28.5 · Questions for Gilbert

1. Lengths, then element refinements on `Array` and `Array.Builder` by a
   table of `core`'s functions?
2. May an element's predicate name other fields and arguments, as the
   probe's `Graph` and `Clauses` do? (Leaning yes: a table of indexes
   into another table is that, and the census's tables all are.)
3. `Maybe`'s payload in the same piece, or after?

## WR29 · Every array `core` builds says how long it is (2026-11-17)

Dgmk25's first piece: the lengths §WR28.3 found missing.

**Nine of `Array`'s functions gain a length in their own signatures, each
proved of its body; a fold that updates a table keeps the table's length,
and a range is as long as its ends say. `corpus/refine/array-lengths`: 13
results, the 10 true ones proved and the 3 false ones refuted (`range 1
(n - 1)` at `n = 1`, two dropped from an empty array, `setMany` past the
end).**

| function | its result's length |
|---|---|
| `singleton` | 1 |
| `initialize n` | `n`, or 0 for `n < 1`, as `repeat`'s |
| `range from to` | `to - from + 1` for `from <= to` below the limit; 0 for `to < from`; nothing past the limit, where it ends the program |
| `update` | the array's |
| `insert` | one more |
| `setMany i values` | at least the array's and at most it with `values` |
| `dropFirst n`, `dropLast n` | `n` fewer, for `0 <= n <= length` |
| `takeLast n` | `n`, for `0 <= n <= length` |

They rest on `slice` and `sliceBound`, which now also say the exact length
for an index within the array (`slice from to` is `to - from` long when
`0 <= from <= to <= length`), and `splice`, which `setMany` calls and which
had no refinement. `rangeChecked` answers a `Maybe`, whose payload a
refinement cannot yet name (Dgmk25's third answer), so it waits.

**Three bodies change, none in what they answer.** Naming the arguments
makes the checker hold three bodies it had not, and each had a subtraction
that wraps: `range` found a span past the limit by `to - from` wrapping
below 0, now asked as `from <= 0 && 2147483646 + from < to`, which is the
same test without the wrap (from 1 up no span reaches the limit); and
`dropLast n` and `takeLast n` computed `length - n`, which wraps for a
negative `n` on an array of 2^31 − 1, and now answer a negative `n` first
with what `slice` gave (the whole array; none).

**A fold's start.** `histogram`'s length was still refuted: a fold is a
loop (`foldAsLoop`), whose invariant is inferred from candidates over its
parameters and the values its body reads, and the fold's step never reads
`n`; only its start, `Array.repeat n 0`, does. The values passed by the one
call that enters a group of loops, when that call is the group's whole
body as a fold's is, are now among the values read, so `n == Array.length
bins` is a candidate, and it holds. No other refine case moves.

**What holds it**: `array-lengths`; `core`'s own report, with every new
goal proved (`corpus/refine/core`); taking the start out of the candidates
refutes `histogram` again.

## WR30 · Refinements on an array's elements at a signature's arguments and result (2026-11-17)

Dgmk25's second piece, at a signature's arguments and result; what a
callback makes and a record's fields come after (§WR30.5).

**An `Array`'s or an `Array.Builder`'s element may be named and refined
where a signature names a value, `Array (c : Int where 0 <= c && c < 256)`,
its predicate reading what that position's may. The checker knows it of an
element where one is read and asks it of an array where one is given, and a
table says what `core`'s array functions do with elements.
`corpus/refine/array-elements`: 26 results, the 20 true ones proved and the
6 false ones refuted, each with the value that breaks it.**

### WR30.1 · The syntax and what it may read

The parser always took a name inside a type's argument; canonicalization
refused it (`MISPLACED REFINEMENT`, "an argument of a type"). At a
signature's position (`Canonicalize.Type.positionType`), a type that is
`core`'s `Array` or `Array.Builder` with its element named, or written as a
refined alias (`Array Nat`), now gives a name of the signature at the
position's path and a last step `Element`; the position's type is the
container of the element's type with the name taken off. Anywhere else, a
`Maybe`'s argument, a record's field, a variant, an alias's body, it is
refused as before, the hint now saying where it is allowed.

An element's name stands for each element in turn, not for one value, so
only its own predicate reads it (`NAME OUT OF REACH`, a new text). Its
predicate reads what its container's position may (the signature's
arguments; a result's, the result), so `(nodes : Int where 0 <= nodes) ->
Array (e : Int where 0 <= e && e < nodes)` is a table of indexes into
another of `nodes` entries. `taken` on an element is refused (`MISPLACED
TAKEN`): an element is taken with its array. An element whose type is itself
an array is not named: the element's type is canonicalized as any type's
argument is, so `Array (Array (c : Int))` is refused as before. A callback's
arguments and result have elements as a signature's own do.

### WR30.2 · Core, the wire and the interface

`Core.Step` gains `StepElement`, only ever a name's last step:
`[StepArg 1, StepElement]` is each element of the second argument. On the
wire it is not a step: `Named` gains field 6, `bool element`, the path
holding the position as before (Dgmk26). A field at an unused tag is a pure
addition (the schema's own rule), so the version stays 7, an old reader
refuses the field by name, and `Geng.Core.V7` is regenerated from
`v7.proto`. The published interface (`docs.json`'s `named`) writes the step
as `"element"`, and `geng package diff` shows the name inside its container,
`Array.Array (c : Basics.Int where 0 <= c && c < 256)`. Semver compares an
element's predicate place by place as any other: an argument's element's
requirement asking more is MAJOR (`semver/major`), a result's element's
promising more MINOR (`semver/minor`).

### WR30.3 · The checker

**A fact for each array, over one element.** An array value is a key
(`VContainer`), and an array is never changed, so what holds of its elements
where the key is made holds wherever it is read. `State.elements` keeps, by
key, a formula over a placeholder atom that stands for any one element. A
fact is known of an element only where one is read, never of the array
alone: an empty array's elements may be said to be anything, and an array
of `Array (c : Int where c /= c)` is empty, so knowing its fact of nothing
in particular would prove anything (`none` in the case, whose `Just` branch
is proved only because it cannot run).

**Read.** An element read is a fresh value that the array's fact is known
of, where it is read: `getProven`'s result; a fold's element, the `an
element` of `foldAsLoop`'s turn, whose array is `the folded value`; and the
`Just` that a match finds in what `get`, `first` and `last` answer, known in
that branch alone, so the `Nothing` branch's model names no payload.

**Owed.** An array given where an element refinement is asked, an argument
at a call or the result at each tail, owes it of one element nothing else is
known of: that the array has an element and what its elements are known to
be imply the predicate, read with the call's or the definition's names.
`Array.length` at least 1 makes an array known to be empty meet any
refinement, as it does.

**`core`'s table** (`elementTable`), for what no signature can say:

| kind | functions | the result's elements |
|---|---|---|
| give one out | `Array.getProven`, `Array.Builder.getProven`; `get`, `first`, `last` (their `Just`) | one of the array's |
| write | `singleton x`, `repeat n x`, `Builder.empty` | `x`; none |
| write and keep | `pushFirst`, `pushLast`, `insert`, `set`, `intersperse`, `Builder.pushLast`, `Builder.set`, `Builder.fill` | the value written or one of the array's |
| join | `append`, `prepend`, `setMany`, `insertMany`, `splice`, `Builder.append`, `Builder.setMany` | one of either array's |
| keep | `slice`, `takeFirst`, `takeLast`, `dropFirst`, `dropLast`, `reverse`, `sort`, `sortBy`, `sortWith`, `keepIf`, `indexedKeepIf`, `remove`, `removeMany`; `Builder.fromArray`, `toArray`, `copy`, `slice`, `copyWithin`, `rotate` | one of the array's |
| between ends | `range from to` | `from <= e && e <= to` |

A literal's elements are its items. A value that is not an `Int` the
checker follows, or an array whose elements are not known, leaves the
result's elements unknown, as any function outside the table does, unless
its own signature refines them.

### WR30.4 · What holds it

`corpus/refine/array-elements`: reads through `getProven`, a fold and
`get`; a literal, `set`, `pushLast`, `range`, a builder, `append` of kept
arrays, an array given unchanged where a larger count is asked; a caller
asked its argument's elements. The six refuted: a literal's 256, `set`'s
256, `range` one past its end, one node fewer, an array nothing is known of
appended, a caller's 300. Making a read know nothing refutes four of the
proved goals. `semver/major` and `semver/minor` gain an element each way.
The reject cases: `refinement-element-out-of-reach` (another argument's, the
result's and a `let`'s predicate reading an element) and
`refinement-element-taken`; `refinement-misplaced` and
`refinement-alias-misplaced` move their type argument from `Array` to
`Maybe`. `gren-format-lib` gains the fixture `ElementRefinements` and a
stream of its own in `gen-random.py`, which names a type's argument; the
fork's wire test round-trips an argument's and a result's element. No other
refine case moves.

### WR30.5 · What it does not do yet

- **What a callback makes.** `map`, `indexedMap`, `initialize`, `update`,
  `mapAndKeepJust` and `mapAndFlatten` give elements their callback makes;
  the fact is the callback's result for an element of the array, an
  existential the placeholder alone does not carry, and the callback's own
  facts (a remainder's range, for `modBy 256`) are learned inside its walk.
  Their results' elements are unknown, so the probe's `quantize` is
  refuted. (`map`, `indexedMap` and `initialize`: §WR31.)
- **A record's field.** The probe's `Screen`, `Graph` and `Clauses` refine
  a field's elements, read through the record; Core's alias invariant is one
  predicate over the record, and an element's fact is not a predicate.
  (§WR32.)
- **A loop's accumulator.** A fold that builds an array infers no fact of
  its elements.
- **`Maybe`'s payload** (Dgmk25's third answer; §WR33).

## WR31 · The elements a callback makes (2026-11-17)

§WR30.5's first item. **`Array.map`'s, `indexedMap`'s and `initialize`'s
result's elements are each the callback's result for one element of the
array, or one index, and the checker walks the callback again for each
element read or owed to learn it (Dgmk27).
`corpus/refine/array-made`: 34 goals, the 30 true ones proved and the 4
false ones refuted; making the second walk learn nothing refutes 15 of the
30.**

### WR31.1 · Why the callback, not a formula

§WR30's fact is a formula over one placeholder atom, renamed to the element
read. What `map (\x -> modBy 256 x) raw` makes is `f x` for some element
`x` of `raw`: a formula over the placeholder and `x` both, and `x` must be
a fresh atom at each read, or two elements read would be one (`same` in the
case, refuted with two). Renaming `x` alone is not enough: the remainder's
atom is named by its operands (`remainderKey`), `modBy 256 x`, as a sum's
and a call's are, so `x` sits inside other atoms' names, and those the walk
made inside the callback, not the formula. Walking the callback again
makes all of them fresh as the first walk did, and learns what it learns
the same way: a remainder's range, a refined callee's result, a sum.

### WR31.2 · What is kept and when it is walked

`ElementFact` gains `made`, the callbacks that made the elements: each
with the call's module and environment, the callback (a name passed is
`\x -> f x`, `etaExpand`'s), the binder that is an element of which array,
and the binder that is an index from what up to what:

| function | element binder | index binder |
|---|---|---|
| `map f a` | `f`'s first, of `a` | none |
| `indexedMap f a` | `f`'s second, of `a` | `f`'s first, `0` up to `Array.length a` |
| `initialize n offset f` | none | `f`'s first, `offset` up to `offset + n` |

Where an element `e` is read (§WR30.3's reads), each callback is walked
again: its binders fresh, the element's binder an element read of its
array, which may itself be a callback's (`twice`, a map of a map), the
index within its ends, the facts where the call was known, and `e` its
result. What it learns holds where `e` is read. Where an array is owed an
element refinement, the walk is in a scope of the goal's own, since the
element it is about may not exist. The walk's goals were asked by the
call's own walk and are not asked again; its sums owe what the first
walk's do, and a goal that reaches one asks it (`doubled`'s `x * 2`, proved
with the digits' range, which the call's own walk did not know). A
function that keeps one array's elements (`reverse`, the rest of the
table's keep row) keeps its callbacks with its other facts.

### WR31.3 · What it does not do yet

`update`'s elements are either the array's or the callback's result for
one of them, a disjunction `made` does not hold; `mapAndKeepJust`'s are a
`Just`'s payload and `mapAndFlatten`'s an array's elements; a join's
(`append`) facts are a disjunction of its arrays', and keep their formulas
but not their callbacks. `Array.Builder` has no `map`. A record's field's
elements and a loop's accumulator stay as §WR30.5 says.

## WR32 · The elements a record alias's fields name (2026-11-17)

§WR30.5's second item. **A record alias with no parameters may name the
elements of an array in one of its fields, `cells : Array (c : Int where 0
<= c && c < 256)`, its predicate reading the element and the record's
fields; the checker asks it where a record of the shape is built or updated
and knows it wherever one is met, as it does the invariant (Dgmk28).
`corpus/refine/record-elements`, the probe's `Screen`, `Graph` and
`Clauses`: 26 goals, the 21 true ones proved and the 5 false ones refuted,
each of the probe's thirteen as its comment says it is.**

### WR32.1 · The syntax and what it may read

Before an alias's body is canonicalized, each field whose type is `core`'s
`Array` or `Array.Builder` with its element named
(`Canonicalize.Type.aliasFieldElements`) is the field with the name taken
off, and an element: its name, type and predicate, the predicate's bare
field names read through the record as a field's predicate's are
(Dnene15), the element's own name hiding a field's. The record is named as
the alias's invariant names it, the name written around the record or the
alias's, lowercased. Only an alias with no parameters whose body is a closed
record has them, as only such an alias has an invariant (TO17); anywhere
else the name is refused where it was (`MISPLACED REFINEMENT`, its hint
naming the record alias's field). A predicate that reads a name that is no
field is refused as a field's is (`UNKNOWN NAME IN REFINEMENT`), an element
with no predicate as an unused name, and `taken` as in any alias. The
element's predicate is typed with the record and the element bound, and
its operators get their instances, as an invariant's do.

### WR32.2 · Core, the wire and the interface

`Can.Alias` and `Core.Alias` gain `elements`, each a `FieldElement`: the
field, the record's name and the element, a `Named` at `[StepArg 0,
StepElement]`. On the wire it is `Alias`'s field 5, `repeated FieldElement`,
a message of its own (`field`, `record`, `named`), a pure addition that
keeps the version (Dgmk26's rule); `Geng.Core.V7` is regenerated, and
`Geng.Core.Wire` refuses an element whose path is not that or that is on an
alias with parameters (`AliasElementNotItsField`). The published interface
gives the alias `elements`, each with its field; a changed element is a
MAJOR change, as a changed refined alias is (`semver/major`), and `geng
package diff` shows each after the record, `-- cells element c where 0 <= c
&& c < 256`.

### WR32.3 · The checker

An alias's elements join its invariant: one refined only on its elements
has an invariant with no predicate, its record named as the elements name
it, and the fields an element reads, and its own field, are fields the
invariant reads. Where a record of the shape is met with nothing known of
it (`assumeInvariant`), each element's fact is known of its field's array,
the key `record.field` that every read of the field gives; where one is
built or updated (`askInvariant`), each is owed of the field's array as an
argument's element refinement is (§WR30.3), read with the record's name
for the record. An update that leaves the field as it was owes it of the
same key, whose fact is known from the record updated (`grow`: a table
grown keeps its live entries, read through the new record's `sizes`).

### WR32.4 · What holds it

`corpus/refine/record-elements` is the probe's three records: reads through
`getProven` with no test (`colourAt`, `degreeOfEnd`, `sizeOfLive`); a
record built from a literal, a `map` (`quantize`, §WR31) and a parameter;
updates by `set`, `pushLast`, a count grown and a table grown; the four
false: a literal's 256, `set`'s 256, a node count shrunk under its edges,
a table shrunk under its live entries. `addNode`'s `g.nodes + 1` is refuted
for a count of 2147483647, as any sum of a count is. Knowing nothing where
the invariant is assumed refutes seven of the 21 proved; owing nothing
loses the four refuted elements. `semver/major` gains a field's element
asking more; the reject cases are `refinement-field-element-params`,
`-unknown`, `-unused` and `-taken`. The fork's wire test round-trips a
field's element and refuses one off its path or on an alias with
parameters; `gren-format-lib`'s `ElementRefinements` fixture gains a
record alias.

### WR32.5 · What it does not do yet

A record at a signature's position, not an alias, names no element of its
fields, nor does a variant's argument; a field's element written as a
refined alias (`cells : Array Byte`) is refused as before. `Maybe`'s
payload (Dgmk25's third answer) is next (§WR33).

## WR33 · A `Maybe`'s payload (2026-11-17)

Dgmk25's third answer. **A `Maybe`'s payload may be named and refined
wherever an array's element may, `Maybe (d : Int where 0 <= d && d < 16)`
at a signature's argument or result and at a record alias's field: a
`Maybe` is an array of at most one, so the payload is its element, carried
in Core and on the wire as one is, and the checker keeps the payload's fact
under the `Maybe`'s own key, known where a match finds `Just` and owed,
where it is `Just`, where one is given (Dgmk29). `corpus/refine/maybe-payloads`:
35 goals, the 29 true ones proved and the 6 false ones refuted. `core`'s
`Array.rangeChecked`, which §WR29 left waiting for this, says how long its
`Just`'s array is.**

### WR33.1 · What code asks

`bench/refine/payloads/census.py`, after §WR28's element census, finds
each name a `Just` binds in a `when` whose subject is not an array's read,
and counts the ones used as an array's index or tested against a bound
within the lines under it; and the signatures whose result is a `Maybe` of
a number, where a payload refinement would be written:

| tree | payload reads | used as an index | tested against a bound | either | `-> Maybe <number>` |
|---|---:|---:|---:|---:|---:|
| puritty `vt` | 65 | 0 | 4 | 4 | 13 |
| puritty `app` | 348 | 10 | 9 | 19 | 16 |
| puritty `packages` | 141 | 4 | 2 | 6 | 8 |
| `core` | 62 | 0 | 1 | 1 | 18 |
| `packages/` (Geng's own) | 458 | 5 | 4 | 9 | 6 |
| `compiler-common` | 34 | 0 | 0 | 0 | 1 |
| `compiler-node` | 23 | 0 | 0 | 0 | 0 |
| `gren-format-lib` | 198 | 1 | 7 | 8 | 3 |

Read by hand, 13 of the 20 index rows are `Array.findFirst`'s `Just`,
its `index` or its `value` read into another table: puritty's panes by a
pane's id, `Builder.set found.index` and `Builder.update found.index`,
under a refinement that the two are as long. No refinement can say today
that `found.index` is in the array searched. Five are a record in a `Maybe`
whose own fields index its rows (a listing's selected row), which the
record's invariant already says and a `Just` match already assumes; two
are a `Dict`'s value, which is not this piece. The signatures are where
the payload is a digit (`hexDigit`, 0 to 15, in two trees), an index in a
string (`String.firstIndexOf`, `lastIndexOf`), a row below a terminal's
(`Vt.promptUp`, `promptDown`), a button of a dialog (`Dialog.buttonAt`),
or a range checked against the limit (`Array.rangeChecked`, §WR29).

### WR33.2 · The probe

`bench/refine/payloads/probe` is 16 goals, 12 true and 4 false: a digit
that may be missing owed where it is built (`hexDigit`; `hexDigitPast`'s
`f` is 16) and read where a match finds it, through `withDefault` (a
default of 0, and of 16, false), `Maybe.map` and `Maybe.andThen`; an index
that may be missing as an argument (`Nothing`, `Just 3` past an empty
array, false, and the last index); a record alias's selection kept by a
row added, taken by a row dropped (false), and cleared; and where
`findFirst` found it indexing an array as long as the one searched.
**Today** each is refused at the first payload refinement, as §WR28's
were; with each `Maybe Int` plain the six reads are each refuted at a
payload of -1.

### WR33.3 · The front end, Core and the wire

`Canonicalize.Type.containerOf`, which said which types have a named
element, gains `core`'s `Maybe`, its payload as its element: so a payload
is named, typed and given its predicate's instances wherever an `Array`'s
element is, at a signature's argument and result and at a record alias's
field (§WR32), and written as a refined alias (`Maybe Nat`) as an
element may be. Its path ends in `Element` and the wire carries it as
`Named.element`, so Core, the wire, `Geng.Core.Wire`, the published
interface and `geng package diff` are as they were: a changed payload is a
MAJOR change as a changed element is (`semver/major`'s `digit`). Another
type's argument stays refused (`Result String (n : Int where n > 0)`), and
the hints name the payload: a type argument's, a refined alias's, a name
out of reach's and `taken`'s.

### WR33.4 · The checker

**A payload is an element.** The fact over one element (§WR30.3) is kept
under the `Maybe`'s key: an argument's or a result's refinement is known
of it, a match that finds `Just` reads it (`bindCtor`), and a `Maybe` given
where a payload refinement is asked owes the predicate of its payload with
its tag `Just` known: what was written in place, `Just (code - 48)`, a
branch's payload merged as any custom type's is, or the value its key
names with what the key is known to be. `Nothing` owes nothing, since its
tag is not `Just`. A `Maybe` written in place has its payload's fact under
its key where a function is given it (`payloadKnown`), `Just x` an array
of `x` and `Nothing` of none.

**`core`'s functions, by the table.** `Array.get`, `first` and `last` give
their `Maybe` the array's element fact under its own key, which the
`payloads` map of §WR30 did for a match alone, so the payload is also
known where it is given or defaulted; `Maybe.map` makes its payload by its
callback, walked again for the payload as §WR31's are; `Maybe.andThen`'s
is one of its callback's result's (`Made.flatten`); `keepIf` keeps its
argument's; `withDefault d m` answers `d` or one of `m`'s payloads. A
`Just` that `findFirst` or `findLast` answered has an `index` within the
array it searched and a `value` that is one of its elements.

**A payload that is not an `Int`.** §WR30's facts are over an `Int`
atom; a record's or an array's payload is one value at its key, so its
refinement is kept as it is written, with the names it reads
(`PayloadFact`), and known of the payload where a match finds `Just` or
where it is given, as a constructor's contract is (TO13). So a record
whose fields are refined is a payload (`Maybe { index : Int where index
>= 0 }`), owed and known; it was refused as a type's argument, and an
`Array`'s element of that type, accepted since §WR30, is owed and not
known, as before.

**`rangeChecked`.** Its `Just` holds `range from to`, and its signature
now says how long: `Maybe (r : Array Int where (to < from && Array.length r
== 0) || (from <= to && Array.length r == to - from + 1))`. Naming its
arguments makes the checker hold its body, whose `to - from` wraps; the
test is now `2147483646 + min from 1 < to`, the same as before for every
argument (from 1 up no span reaches the limit, and `2147483647 < to` never
holds) without computing the span. Written as `range`'s test, `from <= 0
&& 2147483646 + from < to`, the body was 26 nodes and the inliner's limit
is 24, so `rangeChecked 0 2147483647` stopped folding to `Nothing`; the
`min` form is under it, and `core-golden`'s `array-range-limit-checked`
and `prim-coverage` fold as they did. The `core` case gains its three
goals, proved.

### WR33.5 · What holds it

`corpus/refine/maybe-payloads` is the probe's 16 and seven more: a
record's payload with a refined field, known after a match and owed of `Just
{ index = 1 }` and of `Just { index = -1 }` (false); an array's payload's
length owed of `Just [ x, x ]` and `Just [ x ]` (false) and read with no
test; and `rangeChecked`'s `Just` indexed at `n - 1`. Knowing nothing where a
match finds `Just` refutes six of the 29 proved; owing nothing loses five
of the six refuted, the sixth a read; `findFirst`, `withDefault` and
`Maybe.map` giving nothing each refute the goal that reads them.
`semver/major` gains `digit`, its payload asking less; the reject cases are
`refinement-payload-out-of-reach` and `refinement-payload-taken`, and
`refinement-misplaced` and `refinement-alias-misplaced` move their type
argument from `Maybe` to `Result`; `refinement-field-placement`'s record
with a refined field inside a `Maybe` is now a payload, so its case puts it
in a `Result`. `gren-format-lib`'s
`ElementRefinements` fixture gains a signature's and a record alias's
payload.

### WR33.6 · What it does not do yet

`withDefault` of a `Maybe` a callback made knows nothing of the default's
other side, since a callback's walk is not a formula; nor does an `Int`
payload's `withDefault` of a `Maybe` whose payload is a record. A `Dict`'s
values, `Result`'s `Ok` and a custom type's arguments are other types'
arguments, still refused; `String.firstIndexOf`'s index needs a string's
length the checker reads, and `findIndex`'s -1 a refinement of its own.
Dgmk25 is done.

## WR34 · Survey: a fixed-width unsigned type wider than 64 bits (2026-11-18)

§WR3's third survey: IPv6 addresses and prefixes (128 bits), UUIDs (128),
hashes and keys (256), sets of more than 64 flags, and widths up to 1,024,
whose values the checker reads as exact integers. Dgmk5 left the
representation open, bytes or `BigInt`; Gilbert, 2026-11-17, asked for
both to be measured, `BigInt` moved into `core` if it is the one, and its
name laid out as a question.

**Measured: a `BigInt` that is each platform's own integer is 2 to 37
times as fast as an `Array UInt8` on node and 3 to 241 times on the BEAM,
and a tenth of its memory there or less; natively an `Array UInt8` is
packed and fast. `gren-bignum`'s `BigInt` as it is, pure Geng, is the slowest of all.
Read as one integer, a wide value answers every goal the request names,
9 of 9 at every width to 512 bits in at most 0.26 ms natively; as an
`Array UInt8`, widths are lengths and a field of bytes is a number, but
an order, a range, one more, a prefix's members and two values equal have
no predicate to be written in.**

### WR34.1 · What code has today

No package here or in puritty holds a number wider than 64 bits. Hashes,
keys and random bytes are `core`'s `Bytes` (`packages/crypto`, puritty's
`ssh` and `ssh-crypto`); `BigInt` is imported by the checker and by
`gren-toml`'s numbers, nowhere else. So the type is new work for programs
that do not exist yet, and a representation that costs nothing to programs
that never use it is the only constraint the census puts on it.

### WR34.2 · Run time

`bench/refine/wide/run.py`: ten operations, each done 100,000 times over
1,000 values at 64, 128, 256 and 512 bits, best of five, in nanoseconds
an operation. The same workloads (`src/Main.geng`) run over three
`W` modules: `big/W.geng`, `gren-bignum`'s `BigInt` with each result
masked to its width; `octets/W.geng`, an `Array UInt8` high byte first,
its width its length, carries through a builder; and `word/W.geng`,
`UInt64` at 64 bits. `platform.js` and `platform.erl` are the same
workloads over JavaScript's `BigInt` and the BEAM's integers, the floor a
`core` type backed by them would have. Every representation and target
prints the same check value at each width. Native is clang, at 1 ms
resolution over 100,000 operations, so 10 ns is its step.

| 512 bits, ns | native `BigInt` | native bytes | node `BigInt` | node bytes | JS `BigInt` | BEAM `BigInt` | BEAM bytes | Erlang integer |
|---|---|---|---|---|---|---|---|---|
| compare | 10 | 0 | 60 | 180 | 9 | 90 | 80 | 29 |
| equal | 20 | 50 | 140 | 440 | 12 | 360 | 970 | 20 |
| add | 1,760 | 90 | 14,270 | 630 | 29 | 42,290 | 7,960 | 33 |
| sub | 300 | 90 | 1,300 | 850 | 33 | 5,280 | 8,050 | 34 |
| low half | 6,120 | 0 | 56,130 | 110 | 31 | 135,030 | 330 | 32 |
| high half | 2,010 | 10 | 16,970 | 110 | 36 | 31,040 | 330 | 32 |
| shift 13 | 3,630 | 210 | 31,260 | 710 | 39 | 56,760 | 5,950 | 35 |
| field 16 | 260 | 0 | 2,950 | 100 | 37 | 7,210 | 90 | 33 |
| join | 3,920 | 10 | 32,450 | 290 | 49 | 59,420 | 1,250 | 50 |
| xor | 3,820 | 130 | 31,250 | 480 | 34 | 55,930 | 4,870 | 45 |

At 128 bits the bytes are 0 to 60 ns natively, 70 to 260 on node and 80
to 1,910 on the BEAM; the platforms' integers are 9 to 47 ns on node and
19 to 46 on the BEAM, nearly flat in the width. `UInt64` at 64 bits is
under the native step, and 0 to 80 ns on node and 30 to 170 on the BEAM.

`gren-bignum`'s cost is its implementation, not the idea: `maskTo` is a
long division by `2^w` where cutting limbs would do, and its shifts and
bit operations rebuild the limb array through a two's complement one limb
wider. Fixed, it would still be pure Geng over 24-bit limbs, below the
bytes natively at best and far above the platforms' integers elsewhere.
A native `BigInt` of 64-bit limbs written in C was not measured; it does
per limb what the bytes do per byte.

### WR34.3 · Memory

`./run.py memory`: the peak resident size of `memory/Main.geng` holding
200,000 values, less that holding one, over 199,999. On node and the BEAM
a peak counts garbage not yet collected, so those are upper bounds;
`platform.js` measured JavaScript's `BigInt` by its heap after a
collection, and Erlang's by `erts_debug:flat_size`.

| bytes a value | native `BigInt` | native bytes | node `BigInt` | node bytes | JS `BigInt` | BEAM `BigInt` | BEAM bytes | Erlang integer |
|---|---|---|---|---|---|---|---|---|
| 128 bits | 99 | 66 | 410 | 358 | 32 | 447 | 874 | 24 |
| 512 bits | 170 | 114 | 507 | 734 | 80 | 755 | 2,643 | 72 |

Natively an `Array UInt8` is a byte an element and a header; on node an
element is a number, and on the BEAM a byte array is the costliest of all.

### WR34.4 · What the checker can say

**As bytes, today.** `bench/refine/wide/probe` is 10 goals over `type
alias Ipv6 = (a : Array UInt8 where Array.length a == 16)`, run through the
checker as it is. Proved: the routing prefix and the interface identifier
are 8 bytes (`slice`), the two joined are 16 (`prepend`), a byte replaced
keeps 16 (`set`), the subnet id read from two bytes is below 2^16, and the
low 32 bits of a `UInt64` are below 4294967296. Refuted, as they should
be: a /48 prefix is not 8 bytes, the subnet id is not below 2^15. Refuted
though true: two addresses `xor`ed by `Array.map2` (no length refinement
on `map2`), and one more than an address carried through a builder loop
(the loop's builder's length is not kept). What cannot be written: a
predicate reads an array's measures, not its elements, so two addresses'
order, an address within a prefix's range, `next a` being `a + 1`, and a
split joined again being the address have no predicate. Equality of two
values is the request's own example.

**As one integer.** No refinement can name a `BigInt` today, so
`bench/refine/wide/solver` asks the Omega test (`Geng.Refine.Omega`) the
questions the checker would: a value `0 <= a < 2^w`, a shift right by a
constant its quotient and a mask its remainder, as `modBy` by a constant
already is (§WR4), each goal asked as its negation. `./run.py solver`, at
64 to 512 bits:

| goal | answer | µs at 128, native / node | µs at 512, native / node |
|---|---|---|---|
| the top half is below `2^(w/2)` | proved | 25 / 120 | 55 / 390 |
| ... below `2^(w/2 - 1)` | refuted | 10 / 70 | 30 / 210 |
| a top and a bottom half joined fit | proved | 10 / 50 | 20 / 155 |
| split and joined is itself | proved | 5 / 40 | 5 / 60 |
| one more, wrapped, is one more below the top | proved | 35 / 205 | 100 / 755 |
| within a /48's range, the /48 is its prefix | proved | 75 / 400 | 260 / 1,900 |
| a smaller value's top half is no larger | proved | 40 / 195 | 95 / 600 |
| ... and smaller | refuted | 50 / 245 | 115 / 730 |
| a 16-bit field is below `2^16` | proved | 5 / 45 | 15 / 90 |

Every answer is right at every width, and the time grows with the
constants' size, about linearly. The solver needs nothing new; the checker
would need `BigInt`'s operations in its table of `core`'s (each exact,
none with a range obligation, a shift by a constant a quotient, a mask a
remainder, `or` of a shifted value and one below the shift a sum) and a
`BigInt` atom with no type range.

**Literals.** The predicate lexer already reads a literal of any size
exactly: `r < 340282366920938463463374607431768211456` at `UInt64` is
refused only by `UInt64`'s range, and at `BigInt` it would stand. There is
no `2^k` form; `core`'s `(^)` exists in code, so a predicate could take
`2 ^ 128`, both sides literals, folded to one constant.

### WR34.5 · The options

1. **Bytes, as they are.** `Array UInt8` (or `Bytes`) with a module of
   operations; no new type. Fast natively, 2 to 241 times the platforms'
   integers on node and the BEAM, and the heaviest on the BEAM. The checker
   reads widths as lengths and fields of bytes as numbers, after two gaps
   are closed (`map2`'s length, a builder loop's length); no numeric fact
   about the whole value can be written.
2. **`gren-bignum`'s `BigInt` moved into `core` as it is.** The checker
   reads it as one integer; the slowest on every target but at compare
   and equal, up to 600 times the bytes.
3. **A `BigInt` in `core` that is each platform's own integer:**
   JavaScript's `BigInt`, the BEAM's integer, and a limb array in the C
   runtime, written here (no library, as RF9 kept the solver). Fastest on
   node and the BEAM, the bytes' cost natively or better; the checker
   reads it as one exact integer, a width a refinement (`0 <= x && x <
   2 ^ 128`), wrapping written as `modBy (2 ^ 128)`. The most work: a
   kernel type on three back ends, its primitives, its `inspect` and wire
   rows, and literals (`(5 : BigInt)`, D358's form). `UInt64` stays below
   64 bits.

**Leaning: 3**, with `gren-bignum`'s API as its API so `BigDecimal` and
the checker's own `Lin` move onto it, and `2 ^ k` in predicates. Bytes stay
what bytes are for: data read and written, with `fromBytes` and `toBytes`
between the two.

**The name.** `Bits` is taken: `Bitwise.Bits` is `core`'s class of the
types bitwise operations work on, and a type of the same name would be read
as it. `Nat` is taken too, `Basics`'s refined `Int`. `BigInt` says what it
is, a signed integer of any size, and is the name code already imports;
`Integer` is Haskell's for the same thing. A fixed width is a refinement
of it in either case.

### WR34.6 · Questions for Gilbert

1. The representation: 3, a `core` `BigInt` that is each platform's own
   integer, with a limb array written in C natively?
2. The name: `BigInt` (leaning: it is what it is, and `gren-bignum`'s users
   move by changing an import), `Integer`, or another?
3. `2 ^ k` in a predicate with both sides literals, folded to a constant?
4. The order: the type and its run time first, then the checker's table of
   its operations, then `2 ^ k`?

## WR35 · `BigInt` in `core`, each platform's own integer (2026-11-18)

Dgmk30's first piece: the type and its run time. **`BigInt` is a type of
`Basics` with sixteen primitives, JavaScript's own `BigInt`, an Erlang
integer and natively a limb array the C runtime owns; `core` gains the
`BigInt` and `BigDecimal` modules, `gren-bignum`'s API and answers on them;
and nothing of Geng's uses `gren-bignum` any more.**

### WR35.1 · The type

`type BigInt = BigInt` in `Basics`, as `Int64` is, a member of `Num` and
`Integral` and not of `Bitwise.Bits`, whose `shiftRightZfBy`, `complement`
at a width and `popCount` of a pattern need a width (`arithmetic.md` A5).
`+`, `-`, `*`, `^`, `//`, `modBy`, `remainderBy`, `==` and `compare` are its
instances, A3's zero divisor rule written once in `Basics` over the raw
primitives. A literal is `(n : BigInt)` (D358) or a number under a signature
saying `BigInt`, of any size: D63's range check has none for it, and Core's
`LBigInt` holds an `Integer`. On the wire it is `Literal.big`, tag 10, its
decimal digits in the string table; a reader refuses any other spelling of
the number (`NotABigInt`, and `wire.py`'s `big-literal-leading-zero`).
`inspect` writes `(n : BigInt)`, and a literal pattern matches by value on
every target, natively a chain of `geng_prim_big_eq` tests as a string
pattern's is.

### WR35.2 · The primitives

Codes 224–239, `Core.Prim.BigPrim`: `big_add big_sub big_mul big_neg
big_quot big_rem big_eq big_lt big_and big_or big_xor big_shl big_shr
i32_to_big i64_to_big big_to_i64`. Division truncates with a non-zero divisor
as a precondition, bit operations read a negative value as two's complement
of unbounded width, `big_shr` floors, and `big_to_i64` is the low 64 bits:
JavaScript's and Erlang's own readings, so on those two each is the operator
with no wrap. Natively a `BigInt` is one RAW object, a sign, a length and
32-bit limbs least significant first with no leading zero limb, allocated
atomic and never written once made; the arithmetic is `static inline` in
`geng_prim.h` beside the other primitives, schoolbook multiplication and
Knuth's algorithm D for division, so every program and `c-prim-diff` have it
with no new file to build. Everything else, parsing and printing among it,
is Geng in the `BigInt` module, and `maskTo` is one `and` with `2^w - 1`
where `gren-bignum`'s was a long division.

### WR35.3 · Leaving `gren-bignum`

`core`'s `BigInt` and `BigDecimal` are `gren-bignum`'s two modules on the
primitives, their names, argument order, documentation and answers kept, so
the move is an import: `import BigInt exposing (BigInt)` becomes `import
BigInt`, the type being `Basics.BigInt` as an `Int64`'s is. The checker's
`Lin`, `Omega`, `Atom` and their neighbours, its tests, `gren-toml` (whose
floats are `BigDecimal`s), the benches and every manifest moved: the fork's
`geng.toml`, `packages/refine`, three benches, `gren-toml`'s three and
puritty's six, and their locks. `scripts/vendor-pins.tsv`, `fmt.py`'s
libraries and the suites gate no longer name it. Its suite, 208 checks,
moved into `core` as `bigint_tests/`, the suites gate's `bigint` on node and
`bigint-native` natively (`os/Native.geng`), both 208 passed.

The type and the modules arrive together because a project that saw both
`core`'s `BigInt` module and `gren-bignum`'s would have two modules of one
name; and a primitive `core` declares takes two builds of the fork, the first
with `BigInt` out of `Type.Class.members` so that `core` builds without it.

### WR35.4 · What holds it

- **`corpus/accept/bigint`**, on every target: `2 ^ 200` and 30 factorial,
  division and its signs, a zero divisor, `quotRemBy` and `divModBy` across
  2^64, bits of negatives, shifts, text in bases 2 to 36, the widths, a
  literal pattern past 64 bits, a `Dict` keyed by `BigInt`, sorting,
  `BigDecimal`, `inspect`.
- **`accept/prim-coverage`** reaches all sixteen; core-golden holds it, and
  183 of its other goldens moved only in the specializer's numbering, which
  `Basics`' new instances shift.
- **`c-prim-diff` and `beam-prim-diff`**: `gen.js` gains rows for each
  primitive over values to 2^200 on both sides of zero; 52,589 rows over 181
  primitives, 0 disagreeing, under clang, gcc and UBSan and on the BEAM.
  `geng_prim_rules` gains the six edges a reader should see.
- **The suites** `bigint` and `bigint-native`, 208 each; the fork's
  `PrimSpec` (240), `WireSpec` (a `BigInt` past every width, both signs),
  `LowerExpressionSpec` and `ClassSpec`, 455 examples.
- **`wire`**: `big` in the literal census, `NoSuchPrim (240 : UInt32)`, and the
  malformed literal refused by both readers.
- **Every gate but `fmt-fuzz`**, Geng's syntax unchanged: `scaling`'s two
  timeouts and `string-promoted` on `geng-c-gc` came under the full run's
  load and pass alone, and `run`'s 58 divergences are the recorded ones.

### WR35.5 · What it does not do yet

The checker reads a `BigInt` literal as a constant and nothing else of the
type: its operations' table and an atom with no range are §WR34's second
piece (§WR36), and `2 ^ k` in a predicate the third. No `BigInt` crosses an FFI
boundary on JavaScript or natively (the BEAM's inbound check takes any
integer). A literal natively is parsed where it is evaluated.

### WR35.6 · Measured

`bench/refine/wide/run.py` again, its `big` column now `core`'s `BigInt`,
on the same machine and workloads as §WR34.2, every check value the same
on every target and representation:

| 512 bits, ns | native `BigInt` | native bytes | node `BigInt` | node bytes | BEAM `BigInt` | BEAM bytes |
|---|---|---|---|---|---|---|
| compare | 0 | 0 | 30 | 190 | 60 | 80 |
| equal | 10 | 50 | 30 | 460 | 40 | 1,000 |
| add | 70 | 90 | 80 | 670 | 70 | 8,470 |
| sub | 70 | 90 | 80 | 890 | 70 | 8,530 |
| low half | 110 | 0 | 130 | 110 | 140 | 340 |
| high half | 70 | 10 | 100 | 110 | 130 | 340 |
| shift 13 | 90 | 220 | 90 | 750 | 110 | 6,300 |
| field 16 | 70 | 0 | 90 | 100 | 100 | 90 |
| join | 120 | 10 | 120 | 310 | 140 | 1,370 |
| xor | 100 | 140 | 120 | 490 | 120 | 5,210 |

At 64 to 512 bits `BigInt` is 0 to 120 ns natively, 20 to 130 on node and
40 to 160 on the BEAM, nearly flat in the width; `gren-bignum`'s was up to
6,120, 56,130 and 135,030 at 512 bits. On node and the BEAM it is as
fast as the bytes or faster except at the two halves and `field 16`, and
`join` at 64 bits on the BEAM, by 10 to 50 ns; at 512 bits its `add`,
`shift 13` and `xor` are 4 to 121 times the bytes' speed. Natively the
bytes are ahead where they only cut or copy bytes, the halves, `field 16`
and `join`, by 40 to 110 ns, and by 10 to 30 ns at `add`, `sub` and `xor`
to 128 bits; `BigInt` is ahead at `shift 13` from 256 bits and `xor` at
512. Each `BigInt` result is a new object, and `maskTo` builds its
`2^w - 1` at each call; neither cost has been measured apart.

| bytes a value | native `BigInt` | native bytes | node `BigInt` | node bytes | BEAM `BigInt` | BEAM bytes |
|---|---|---|---|---|---|---|
| 128 bits | 65 | 65 | 165 | 375 | 233 | 736 |
| 512 bits | 115 | 113 | 291 | 731 | 451 | 2,388 |

§WR34.3's caveat holds: node's and the BEAM's are peaks, garbage included,
where `platform.js` and `platform.erl` measured 80 and 72 bytes for the
platform's own 512-bit integer. `./run.py solver` answers the nine goals
as §WR34.4 did at every width, `core`'s `BigInt` now its arithmetic.

## WR36 · The checker reads `BigInt` (2026-11-18)

Dgmk30's second piece. **A `BigInt` is an integer type with no range: its
atoms are bounded by nothing, its arithmetic is exact and owes nothing, and
the `BigInt` module's arithmetic, tests and bits by a constant are read as
`Basics`' and `Bitwise`'s are, as two's complement of unbounded width.**
Every goal §WR34.4 put to the Omega test as one integer is now code
`corpus/refine/bigint` checks, and Z3 agrees on its 32 questions.

### WR36.1 · A type with no range

`Width` was a name, a range and a width in bits; it is now a name and a
`fixed : Maybe Fixed`, `BigInt` the ninth type and the one without, so
every reader of a range had to say what it does without one, and the
compiler found each. An atom `n@…^BigInt` is bounded by nothing
(`Width.within` is `True`), `Basics`' instances at the type
(`$i$Num$BigInt$add`, `$i$Ord$BigInt`, …) are read by the table that reads
the other eight, and the fork's predicate reader takes `BigInt` among the
integers a refinement may name. A literal is its value, in code and in a
predicate: `wideLiteral` read `LBigInt` since §WR35, but neither walker
asked it.

Arithmetic at `BigInt` is its exact form, with no sum and so no obligation:
`a + 1` is `a + 1`, not an atom owing a range, and a product of two values,
which `multiply` makes a product atom, stays exact as at every type. A
division and a remainder by a literal are the atoms they are at every type,
typed `BigInt`, `remainderLemmas` giving each its exact meaning.

### WR36.2 · The module's functions

`bigIntOperation` reads `core`'s `BigInt` module by name, each exact:

| functions | read as |
|---|---|
| `add`, `mul`, `negate` | `+`, `*`, negation |
| `subBy b a` | `a - b` |
| `abs`, `min`, `max` | `max a (-a)`, and `Basics`' `min` and `max` |
| `fromInt`, `fromInt64` (and `i32_to_big`, `i64_to_big`) | the same value |
| `isZero`, `isNegative` | `x == 0`, `x < 0` |
| `isEven`, `isOdd` | `modBy 2 x == 0`, and not |
| `fitsSigned w x`, `fitsUnsigned w x` | `-2^(w-1) <= x < 2^(w-1)`, `0 <= x < 2^w`, by a constant `w`; `x == 0` below 1 |
| `and`, `or`, `xor`, `complement` | by a constant, `Bits.read`'s runs, at no width |
| `shiftLeftBy k`, `shiftRightBy k` | `x * 2^k` and `divFloor (2^k) x`, a negative `k` the other way |
| `maskTo w`, `toSigned w` | `modBy (2^w) x`, and `modBy (2^w) (x + 2^(w-1)) - 2^(w-1)`; `0` below 1 |

`Bits.read` at `BigInt` is `unbounded`: the signed column of its table with
nothing to saturate or wrap, the runs of a mask taken over the mask's own
bits, its complement's for a negative one. A remainder by `2^h` is typed as
at a fixed width up to 64 bits (`Int`, `Int64`, `UInt64`) and is a `BigInt`
past it, bounded only by its lemmas; a quotient is a `BigInt`.

The divisions (`quotBy`, `remainderBy`, `divBy`, `modBy`, and the two
pairs) give a `Maybe` and are calls; so are `compare`, `toInt`, `powBy`,
`bitLength` and `popCount`, the last two with `0` as a floor. Two values'
bits, `BigInt.or hi lo`, are a call the checker does not see inside, and
the bit-blaster, which needs a word for every atom, answers a problem with
a `BigInt` atom `Unknown` without building it; a join is written with `+`.
A predicate cannot call the module yet, its functions not being among
the fork's parser's `Bitwise` methods: a width is written with comparisons
and `modBy`.

### WR36.3 · What holds it

- **`corpus/refine/bigint`**, 21 goals: halves, a mask, a split joined, a
  join by `+`, a field, `and` with a negative mask, `or`, `toSigned`, one
  more wrapped and not, sums with no wrap to prove, `abs` of `subBy`,
  `fitsUnsigned`, `isEven` known in each branch, `modBy` past every fixed
  width, `fromInt`; each false one refuted with values that break it, and
  `a * a >= 0` undecided, a product of two values, with the reason told
  without `Int`'s bound, which a `BigInt` has none of.
- **`Test.Bits`'s `BigInt` tests**, 12: each reading evaluated against the
  `BigInt` module's own answer at values to 2^200 of both signs, masks of
  each sign and size, counts both ways past 128 and widths to 130, every
  remainder within its type; breaking `shiftRightBy`'s direction fails
  them. `Test.Width` holds that a `BigInt` atom is bounded nowhere. The
  suite is 200 on node, the BEAM and natively.
- **The oracle**: Z3 agrees on all 32 of the case's questions. A question
  with a `BigInt` atom is never put as bit vectors (`oracle.py`), and
  `oracle_bits.type_of` refuses a type it has no width for rather than
  reading it as `Int`.

### WR36.4 · Left

`2 ^ k` in a predicate, Dgmk30's third piece, which §WR37 builds; the
module's functions in a predicate, which §WR43 builds; its divisions' `Maybe`s; and a square known to be at least 0,
which would hold at every type and so is not a `BigInt` change.

## WR37 · `^` between literals in a predicate (2026-11-18)

Dgmk30's third piece, which ends it. **A predicate's `^` is between two
literals and is the number it makes, folded where the predicate is
canonicalized, so `a < 2 ^ 128` is the bound in its digits to everything
after: the type checker, the lowering, the wire and the checker see a
literal.** Every goal `corpus/refine/exponent` writes with `^` is the goal
§WR36's `bigint` writes in digits, with the same answer.

### WR37.1 · Where it folds

Both parsers' predicate grammars take `^` among their operators, the fork's
`Parse.Type` and `compiler-common`'s, the formatter reading the second;
`^` is `Basics`' operator, `infix right 8`, so the chain is given its
precedence as any other, `2 * 2 ^ 3` being 16 and `2 ^ 2 ^ 3` 256.
`Canonicalize.Type.foldExponents` then walks the tree innermost first and
makes each `^` of two literals one `Can.Int` (Dgmk31). Nothing after it
knows `^` was written: D822's `Int` signatures for the operators need no
row, the checker's predicate reader no case, and a report says the
predicate as written, its source text kept (D812), its arithmetic in
digits where the checker rewrites it.

Refused, `EXPONENT IN A REFINEMENT`, at the operand at fault:

| written | why |
|---|---|
| `2 ^ k`, `b ^ 2` | a side the refinement names: not linear |
| `2 ^ -1` | an exponent below zero makes a fraction at every base but 1 and -1 |
| `2 ^ 5000` | past 4,096, at a base other than -1, 0 and 1 |

4,096 is past every width a type is written at, eight times the widest
§WR34 measured, and keeps a typo from building a number of millions of digits;
a larger one is written in its digits. The folded number is held to its
type's range as a literal in digits is, so `r < 2 ^ 40` at `Int` is D63's
`NUMBER OUT OF RANGE`, pointing at `2 ^ 40` and saying the value.

### WR37.2 · What holds it

- **`corpus/refine/exponent`**, 16 goals: a `U128` written `a < 2 ^ 128`,
  its halves, a join, a mask's width `2 ^ 100 - 1`, one more wrapped and
  not, `10 ^ 21` as a remainder's bound; `Int` bounds `2 ^ 10` to `2 ^ 20`
  and an `Int64`'s `-(2 ^ 61)`; and precedence, `2 * 2 ^ 3`, `2 ^ 2 ^ 3`,
  `(-2) ^ 3` and `7 ^ 0`, each `==` a literal, so a wrong fold is a refuted
  goal: making `sixteen` 64 fails the case. Three goals are refuted with
  the values §WR36's are.
- **`reject/refinement-exponent`**: a named exponent, a named base, a
  negative exponent and `2 ^ 5000`, each refused at its operand;
  **`reject/refinement-exponent-range`**: `2 ^ 40` at `Int`.
- **`gren-format-lib`'s `ExponentPredicates`** fixture: `^` spaced as any
  operator, beside `*`, to the right, a negative base in parentheses, in a
  field's predicate and an argument's, a comment between its operands
  kept; `geng fmt` reproduces it too.

### WR37.3 · Left

An exponent a value names, `2 ^ k` with `k` an argument, which is not
linear and would need the checker to read `^` as `shiftLeftBy` reads its
count, and which §WR38 builds; the module's functions in a predicate; its
divisions' `Maybe`s; and a square at least 0 at every type.

## WR38 · `2 ^ k` with `k` a value (2026-11-18)

§WR37's first item left. **A predicate's `b ^ k` with a literal base of at
least 2 and an exponent a value names is the atom code's `pow` of the same
operands is, an exponent being an `Int` at every integer type; `powLemmas`
says what that atom is, and a `BigInt`'s `maskTo`, `shiftLeftBy`,
`shiftRightBy`, `fitsUnsigned` and `fitsSigned` by a width a value names
read through it.** A width given as an argument, `(k : Int where 1 <= k)
-> BigInt -> (r : BigInt where 0 <= r && r < 2 ^ k)`, is checked as one
written in digits is.

### WR38.1 · The front end

`Num`'s `pow` is `a -> a -> a`, so `a < 2 ^ k` with `a` a `BigInt` would
want `k` a `BigInt`, where a width is an `Int`. The canonicalizer writes a
predicate's `2 ^ k` as `2 ^ fromInt k` (Dgmk32): `fromInt`, `Num`'s own
method, takes the exponent as an `Int` at whatever type the base is, and
`2 ^ BigInt.fromInt k` is what code writes, so the two lower to one call.
A base the predicate names, `b ^ 2`, is refused as before (`b * b` is the
product it is); a literal base below 2 of an exponent a value names is
refused too, its every value 0, 1 or -1. `reject/refinement-exponent`'s
named exponent is now that base, `1 ^ k`.

### WR38.2 · The checker

A predicate reads `pow` at an integer type as the atom `pureCallAtom`
makes of code's call, and `Num`'s `fromInt` as the same value at `Int`,
`Int64` and `BigInt`, which hold every `Int`. `pureCallAtom` names `pow`
by its instance's method whichever form the lowering wrote, so code's,
a predicate's and a shift's are one atom.

`powLemmas` gives a call of `b ^ e`, `b` at least 2 and `e` not a
constant, its meaning, `top` being the largest exponent whose value the
type holds (none at `BigInt`):

| fact | when |
|---|---|
| `v == 0` | `e < 0`, the integer part of a fraction |
| `v >= 1` and `v >= (b - 1) * e + 1` | `0 <= e <= top` |
| `v1 >= v2`, and `v1 >= b * v2` past it | two calls at one base and type, `e2 <= e1` and `e2 < e1` |
| `v1 == b^c * v2` | exponents `c` apart: a constant difference, or, apart by a sum's definition (`k + 1` in code is a sum of its own), each `c` from 1 to 4 and each constant up to 4,096 the problem holds |
| `e <= m` exactly when `v <= b^m` | each `m` the problem's constants name: the exponent a constant is (`k <= 64`), the largest whose value is within one (`a < 2^64`), and one either side |
| `v == 0` from `e >= w`, an even base; `v` the least value at `e == w - 1`, base 2 at a signed type | a fixed width of `w` bits, which holds `b^e` modulo `2^w` |

The thresholds are what bring a constant in: without them `widest`,
`a < 2 ^ k` with `k <= 64` giving `a < 2 ^ 64`, is refuted with `pow 2 k`
past `2^64` at `k = 0`, which no lemma forbade. Each is an `or` the Omega
test splits only when its values break it (§RF9.2), so a problem with a
`pow` pays for those it needs; `corpus/refine/exponent-value` checks in
2.7 s with the case's build.

A `BigInt`'s bits by a count a value names, where `Bits.read` takes a
constant, are a value of their own defined through `2^k`:

| call | read as |
|---|---|
| `maskTo k x` | `modBy (2^k) x` where `k >= 1`, 0 below |
| `shiftLeftBy k x` | `x * 2^k` where `k >= 0` |
| `shiftRightBy k x` | `divFloor (2^k) x` where `k >= 0` |
| `fitsUnsigned k x`, `fitsSigned k x` | `0 <= x < 2^k`, `-2^(k-1) <= x < 2^(k-1)` where `k >= 1`, `x == 0` below |

A negative count shifts the other way and is left a value of its own. A
remainder by a divisor a value names has §WR5's lemmas, so `maskTo` is
exact in its bounds; a floored quotient by one has only that the divisor
is not 0, so `shiftRightBy k a == 0` for `a < 2^k` is not shown. At a
fixed width a shift by a value stays the bit-blaster's (§WR26).

At a fixed width `2 ^ k` is code's, wrapping past `top`: `(k : Int where 0
<= k && k <= 31) -> (r : Int where r > 0)` of `2 ^ k` is refuted at
`k = 31`, `pow 2 k = -2147483648`. Code's `2 ^ k` owed nothing here, where
a `*` owes its type's range; §WR45 has it owe its range too.

### WR38.3 · What holds it

- **`corpus/refine/exponent-value`**, 15 goals: `2 ^ k` at least 1, the
  same in code and predicate at `BigInt` and `Int`, `maskTo k` below
  `2 ^ k` and not below `2 ^ (k - 1)`, `a < 2 ^ k` with `k <= 64` below
  `2 ^ 64` and not with `k <= 65`, `2 ^ (k + 1)` twice `2 ^ k`, `2 ^ j`
  below `2 ^ k` past `j`, a join by `shiftLeftBy k`, `fitsUnsigned k`,
  `10 ^ k` within `10^9`, and `2 ^ 31` wrapping at `Int`; the three false
  ones refuted with values that break them. Dropping the thresholds
  refutes `widest` and `tens` with values no `pow` gives.
- **`Test.Atom`'s `pow` tests**, 21: every lemma held to `BigInt.powBy`
  wrapped to each of seven types (`Int`, `Int8`, `UInt8`, `UInt16`,
  `Int64`, `UInt64`, `BigInt`) at bases 2, 3 and 10, three calls at `x`,
  `x + 1` and `s`, exponents from below 0 to past the width, under
  constants that make every threshold and offset; making the
  `(b - 1) * e + 1` lemma `b * e + 1` fails all 21. The suite is 221.
- **`reject/refinement-exponent`**: a named base and a base below 2.

### WR38.4 · Left

A `pow` in code owing its type's range, as a `*` does (§WR45); a floored quotient
by a divisor a value names, which `shiftRightBy` by a value needs; `2 ^ k`
whose exponent is not an `Int` in a predicate (`k` a `BigInt`); a join's
bound, `2 ^ (2 * k)`, a product of two `pow`s; the module's functions in a
predicate (§WR43); its divisions' `Maybe`s; a square at least 0 at every type.

## WR39 · A step loop updating a large array: a survey (2026-11-18)

§WR3's last survey: `run n s = run (n - 1) (step s)`, the state a record
whose memory is a plain `Array`, each step reading one element and writing
one. What it costs on each target, what the checker answers about it, where
code writes arrays this way, and what would make the plain `Array` form
write in place. Measured on the AMD Ryzen 7 8845HS, natively under clang
21.1.8, on node v22.23.2 and on the BEAM, the fork at `cd34ce76` and `core`
at `d24945b`. The probe is `bench/refine/inplace/`.

**Found: an owned `Array.Builder` is the step loop's memory today.
Natively and on node a step over one costs 7 to 21 ns at every size from
256 to 2^20 elements, where `Array.set` copies the array, 20 ns to 4.3 ms a
step; on the BEAM both are the same persistent tree, 124 to 716 ns. The
checker proves the same 34 goals of either machine and refutes the same
false ones. A pass that wrote `Array.set` in place would not fire on this
shape, since the step is a function of its own that the loop calls, and
the code there is calls `Array.set` in a loop on short arrays only. The
survey found one gap of the checker's: an element `Array.map`'s callback
hands to a function that needs its refinement is refuted.**

### WR39.1 · The probe

`bench/refine/inplace/src/Main.geng` is one machine twice:

```gren
type alias ArrayMachine =
    { memory : Array (x : Int where 0 <= x && x < 256)
    , pc : Int where 0 <= pc && pc < Array.length memory && Array.length memory <= 1048576
    , acc : Int where 0 <= acc && acc < 256
    }

stepArray : ArrayMachine -> ArrayMachine
stepArray s =
    let
        n = Array.length s.memory
        x = Array.getProven s.pc s.memory
        acc = modBy 256 (s.acc + x * 3 + 1)
        at = modBy n (s.pc * 7 + acc)
    in
    { memory = Array.set at acc s.memory, pc = modBy n (s.pc + 1 + acc), acc = acc }
```

and `BuilderMachine`, the same with `Builder` for `Array` and `stepBuilder :
(taken s : BuilderMachine) -> BuilderMachine` (`m4-own.md` §OW35). Each
loop runs `stepsAt size` steps, enough to copy about 2^27 elements in all
(200 to 100,000), and the builder a second time for 10,000,000 steps,
long enough to time one. `run.py` subtracts each memory's run of no steps
(making it, a builder's `fromArray` and `toArray`, and summing it) and
checks that the two memories and every target print the same check value.

### WR39.2 · What a step costs

Nanoseconds a step, best of three:

| size | native `Array` | native builder | node `Array` | node builder | BEAM `Array` | BEAM builder |
|---:|---:|---:|---:|---:|---:|---:|
| 256 | 20 | 7 | 70 | 8 | 124 | 142 |
| 4,096 | 305 | 7 | 1,160 | 8 | 214 | 233 |
| 65,536 | 13,184 | 9 | 231,445 | 10 | 382 | 405 |
| 1,048,576 | 185,000 | 16 | 4,270,000 | 20 | 683 | 671 |

The BEAM's `Array` column is from a run of 1,000,000 steps at every size,
since `stepsAt`'s few steps at the larger sizes leave the first `set`'s
conversion of the tuple to a tree, O(n) once, inside the step's time (977
and 250,000 ns there).

- **Natively and on node an `Array.set` copies the array**, as its
  documentation says: 0.08 ns an element natively at 256 and 0.18 at 2^20,
  so a step over a 4 KB memory is already 40 times the builder's; on node
  0.28 ns an element to 4,096 and 3.5 to 4.1 past 65,536, where the copy
  leaves V8's young generation.
- **A builder's step does not grow with the memory**: 7 ns to 4,096, 16 to
  20 at 2^20, where the reads and writes miss the cache.
- **On the BEAM they are the same**: an array that has been set is the
  32-way tree a builder is (`Array`'s "Costs"), O(log₃₂ n) a write, within
  10% of each other at every size.

### WR39.3 · What the checker answers

The probe builds, so every goal of both machines is proved: 34 proved and
2 invariants inferred, the same 17 for each memory (the read at `pc`, the
step's four sums and products, the record's invariant and its elements).
`probe/src/Main.geng` asks 26 goals over both memories, 20 proved and 6
refuted: three that are false, each refuted with the value that breaks it,
and three that hold (the second item below). The false ones: a byte of 256 stored (`x = 256`, in each memory), and
the `pc` advanced past the end (`Array.length s.memory = 1, s.pc = 0`).
Nothing about the memory's representation changes what the checker can
say: `Array.Builder.set` and `getProven` carry the same length and element
facts `Array`'s do (Dgmk26).

Two things it asked of the probe that a reader should expect:

- **A memory needs a bound on its length for `pc + 1` to stay within
  `Int`**: with only `pc < Array.length memory`, a memory of 2^31 - 1
  elements and `pc` at its last makes `pc + 1 + acc` wrap. The probe's
  invariant says `Array.length memory <= 1048576`.
- **An element `Array.map`'s callback hands on is not known**. With `sizes
  : Array (n : Int where n <= 1048576)`, `Array.map (\n -> needs n) sizes`
  is refuted, `n = 1048577`, for a `needs` that requires `n <= 1048576`;
  piped, or over a literal, the same. `Array.map (\x -> x * 2) bytes` into
  `Array (y : Int where 0 <= y && y < 512)` is proved, since the made
  element's walk (§WR31) reads `x` as an element; the call's obligation
  inside the callback is asked without it. A goal refuted that holds stops
  the build, so a program has to test what it already knows.

### WR39.4 · Where code calls `Array.set` in a loop

Every call of `Array.set` and `Array.update` outside tests, probes,
benches and the corpus, in `core`, `packages/`, `compiler-common`,
`gren-format-lib` and puritty's `vt` and `app`:

| where the call is | sites | what the array is |
|---|---:|---|
| a fold's or a loop's body, the array its accumulator or a field of it | 15 | a row's cells or a screen's rows in `vt` (`Vt.geng` 245, 253, 383, 528 twice, 532, `Pages.geng` 684, 733), the formatter's comments (`Comments.geng` 2143, 2146), `Geng.Own.Error.group`, `Geng.Refine.Check`'s kept goals, `Fdlibm`'s chunks, the C backend's outlined expressions (`Low.geng` 1501) |
| once, outside a loop | 17 | a clause's literals in `Geng.Sat` (three), `Fdlibm`'s last words (three), a declaration's comment, a cell mended, a row trimmed, a span cut, a key stack (three), a menu's item (three) |
| a step function a loop calls | 0 | |

The arrays a loop writes are short: a row of terminal cells (80 to a few
hundred), a screen's rows (tens), a handful of chunks or clauses, so each
copy is WR39.2's first row or less; the longest is `Low.geng`'s, one
function's expressions, a copy for each one outlined. Where puritty's screen is written
element at a time it is a builder already (`Hot.geng`, `m4-unique.md`
§UQ6). No code there is has the probe's shape.

### WR39.5 · What would write `Array.set` in place

1. **Nothing: a step loop's memory is an owned builder.** In place today,
   checked by the ownership checker, which refuses a program that would
   keep an old version (`m4-own.md` §OW27), and what the probe measures.
   `Array.set`'s documentation already sends a loop to `Builder.set`. The
   cost is the program's: `taken` on the step, and `Builder.toArray` where
   the result leaves the loop.
2. **`Core.Pass.ArrayTransient` widened to `Array.set` and `update`**, a
   write beside a push, under the same `linear` check (D976). It reaches
   WR39.4's first row, the array a loop's own body writes, once
   `FoldSpec` has opened the fold. It does not reach the probe: the
   loop's body calls `Main.stepArray s`, and handing the version to
   another function refuses the loop (the passed Core of `runArray` has
   `app Main.stepArray s` inside the join; the inliner leaves a step of
   this size where it is). Natively and on JavaScript only, as `arraytr`
   is; the BEAM's tree needs nothing.
3. **That, across calls**: a function whose `Array` parameter is only
   read, written and answered gets a twin over a transient, which a loop
   calls with its own. This is D913's `$u` copies (`m4-unique.md` §UQ12),
   which D918 and the ownership work replaced with a type a programmer
   writes; built here it would be a second way to say what `taken` says,
   inferred and silently lost by a refactor (`m4-unique-questions.md` Q1's
   example).

### WR39.6 · For Gilbert (answered in §WR39.7)

1. **The step loop's memory is an owned `Array.Builder`, and nothing is
   built to write `Array.set` in place (Dgmk33).** *Leaning: yes.* It is in
   place on every target now, 7 to 21 ns a step at any size, the checker
   answers the same goals, and the ownership checker promises it, which
   option 3 could not. `docs/user/refinements.md` gains the probe's
   machine as its example of a refined memory, written over a builder.
2. **Option 2, `ArrayTransient` taking `Array.set`.** *Leaning: registered,
   not now.* Its sites are short arrays, its gain WR39.2's first row; a
   loop over a long array is a builder's.
3. **The callback gap, WR39.3's second item**: an element a callback is
   handed carries the array's element fact wherever the callback is
   walked, not only where its result is made. *Leaning: build it next*: it
   is a goal refuted that holds, which stops a build, and it is met as soon
   as a program refines what it maps over.

### WR39.7 · Gilbert's answers, and option 2 measured (2026-11-18)

Gilbert took the first and third leanings (Dgmk33) and asked for option
2 to be measured before it is decided: "probably yes we should do #2, but
measure first". The census's loops are short arrays, but a loop that sets
each element of one copies it once a step, so the question is what that
comes to where code does it.

`bench/refine/inplace/vt/` drives puritty's `vt` (at puritty `1da2ee4`)
through the three calls whose folds set an array an element at a time,
`run.py vt` building the driver twice: over `vt` as it is, and over the
copy `vt/patch.py` makes, in which each of those folds writes a builder,
made from the array where the loop starts and an array again where it
ends. That copy is what a pass writing `Array.set` in place would make of
the loops, its two conversions included. Both are built with D825's
switch, since `vt` has refinements today's checker does not prove (21 of
them, puritty `1da2ee4`'s message); the CLI checks them and refuses
nothing, and every row's check value agrees between the two builds.

- `invert` turns every cell of the screen inverse: a fold over the screen's
  rows, each row's cells set in a fold of their own (`Vt.geng` 245, 253).
- `paint` writes a row of text into every row: `paintCells`' fold over the
  row (`Vt.geng` 528, 532).
- `compose` lays two panes side by side: `composePane`'s fold over the
  screen's rows, one set a pane row (`Vt.geng` 383).

Microseconds a call, best of three:

| call | screen | native `Array` | native in place | node `Array` | node in place |
|---|---|---:|---:|---:|---:|
| `invert` | 80×24 | 80 | 45 | 440 | 390 |
| `invert` | 200×60 | 700 | 320 | 4,020 | 2,780 |
| `invert` | 400×100 | 3,300 | 1,000 | 20,900 | 9,900 |
| `paint` | 80×24 | 60 | 25 | 200 | 150 |
| `paint` | 200×60 | 560 | 160 | 2,640 | 1,040 |
| `paint` | 400×100 | 2,700 | 550 | 13,250 | 3,900 |
| `compose` | 80×24 | 65 | 60 | 465 | 375 |
| `compose` | 200×60 | 440 | 460 | 3,520 | 2,940 |
| `compose` | 400×100 | 1,650 | 1,600 | 12,300 | 11,900 |

- **A loop setting each cell of a row is where it shows**: `invert` 1.8 to
  3.3 times as fast natively and 1.1 to 2.1 on node, `paint` 2.4 to 4.9
  and 1.3 to 3.4, the gain growing with the row, since each set copied
  the row. At 200×60 that is 0.38 and 0.40 ms a call natively and 1.2 and
  1.6 ms on node.
- **A set a row is not**: `compose` sets the screen's rows once a pane
  row, and its time is the cells' own work; within noise either way.
- **`Low.geng` 1501 is bounded without a timing**: its array is one
  `when`'s tail arms, set only while the `when` holds more than
  `returnLimit` (128) returns, once an arm moved out, so a `when` of n arms
  costs at most n copies of n pointers. At WR39.2's native rate (305 ns
  for 4,096 elements) a `when` of 1,000 arms is under 0.1 ms of a build.
- `Pages.geng` 684 and 733 set a cell only for a combining mark or a
  protected cell as a page is read back, and `unpackText` builds its row
  by pushes; they were not timed.

What the pass would have to take, from these loops: a version read by
`Array.get` as well as `Array.length`, each read while it is live (D976's
`linear` already allows `tr_get`); written by `Array.set` and `update`; and
a version that is an element read out of another version (`invert`'s row,
`Array.get sp.row acc.rows`), copied once where its loop starts as any
entry's is. `invert`'s inner loop is inside the outer one's lambda, so
both folds have to be opened as loops (`FoldSpec`) for both to be taken.

### WR39.8 · For Gilbert (answered: Dgmk34, §WR40)

**Option 2 is built (Dgmk34)**: `Core.Pass.ArrayTransient` takes
`Array.set` and `Array.update` as writes, `Array.get` as a read while
live, under D976's `linear`, natively and on JavaScript. *Leaning: yes.*
`invert` and `paint` are 2 to 5 times as fast natively at the sizes a
terminal has, and up to 3.4 on node; nothing a program writes changes,
and a loop the rule refuses copies as it does today. The step loop of
WR39.1 stays a builder's (Dgmk33): the pass does not reach a step
function the loop calls, and only a builder promises it.

## WR40 · `Array.set` in a loop's body written in place (Dgmk34, 2026-11-18)

Gilbert took §WR39.8's leaning: Dgmk34, `Core.Pass.ArrayTransient` takes
`Array.set`, `Array.update` and `Array.get`, then the callback gap
(Dgmk33's third part).

**Built: a loop that sets, updates and reads elements of the array it
hands back to itself, in its own body, is written through C7's transient
natively and on JavaScript, under D976's `linear`, as one that pops and
pushes back is. puritty's `vt` as it is now runs as fast as §WR39.7's copy
written over builders: `invert` at 200×60 0.70 → 0.28 ms natively and 4.0
→ 2.8 ms on node, `paint` 0.56 → 0.16 and 2.6 → 0.96. In `core`,
`Fdlibm`'s `chunks` is taken.**

### WR40.1 · What the pass takes

The rule (the module's header) gains a read and a write:

- **written** by `Array.set i x a` or `Array.update i f a` where `a` is the
  version, or a growth or write of it: `i` and `x` (or `f`) are evaluated
  first, as the call's arguments are, so that a read of the version in
  either comes before the write gives it up; then `Array`'s index rule over
  the transient, a negative index counting from the end and one still
  outside leaving it as it is, and a `tr_set` where it lands. `update`
  reads the element with `tr_get` and binds what `f` makes of it before the
  write, so the read is while the transient is live.
- **read** by `Array.get i a` (the same index rule, `Just (tr_get …)` or
  `Nothing`), and by the primitives `arr_length` and `arr_get` that
  `Array.length` and `getProven` already are by the time the pass runs.

The names it binds carry how deep the call is among the calls it rewrites
(`$ats2i`, `$atg1l`), so two nested in one another, a pipeline's, bind
different names. The first build named them by the call's span, and the
`fmt` gate refused it: formatting a case moved the span, and the Core with
it. A name is from the Core's shape alone.

A loop that writes in place is taken as one that grows is (`grows || writes`),
and `arraypop`, the pass as JavaScript's and native's defaults run it,
takes a loop that writes, so a loop that only sets is taken there; the BEAM,
whose array is a tree, runs neither. Everything else is as it was: a version
handed to another function, captured by a lambda, or read after it was
given up refuses the loop, and it copies as before.

### WR40.2 · What it fires on

`corpus/accept/array-set-transient`, every target: thirteen rows, each a
loop the pass takes beside the same work in one it refuses (every version
handed to `keep`), and three it must refuse. The census
(`GENG_ARRAYTR_CENSUS`) on `geng-hs` takes all ten that should be, `set`, a
negative index, indexes past either end, `update`, a value read from the
version, two sets as a pipeline, a record's field, `Array.foldl` handed a
lambda that sets, and both folds of a row set inside a fold over rows
(`invert`'s shape, the row read out of the version and copied where its
own loop starts), and refuses the three: an element read after a set, two
sets of one version both kept, an `update` whose function reads the
version (refused before `linear`, since the lambda names the version).
`bench/refine/inplace`'s step loop is not taken, as §WR39.5 said: the
write is in `stepArray`, which `runArray` calls.

**The case can fail.** With `atIndex` writing at every index, the native
build crashes (exit -11) on the indexes past either end; with `linear`
switched off, two of the refused rows disagree on every target.

`core-golden`: `mono/deps.sha256` moves for every case. `Fdlibm.chunks`
is taken, so `core.Array`'s Core loses `set` and `primSet` at the float
shape, which nothing else calls; every other module's Core is as it was
(dumped with the pass and without it, the two differ in `core.Array` and
`core.Math.Fdlibm` alone).

### WR40.3 · What it buys

`bench/refine/inplace/run.py vt` again, microseconds a call, `vt` as it is
now beside the copy written over builders:

| call | screen | native `Array` | native builder | node `Array` | node builder |
|---|---|---:|---:|---:|---:|
| `invert` | 80×24 | 45 | 45 | 390 | 350 |
| `invert` | 200×60 | 280 | 260 | 2,760 | 2,400 |
| `invert` | 400×100 | 900 | 950 | 10,150 | 9,150 |
| `paint` | 80×24 | 25 | 30 | 145 | 145 |
| `paint` | 200×60 | 160 | 160 | 960 | 920 |
| `paint` | 400×100 | 550 | 550 | 3,800 | 3,800 |
| `compose` | 200×60 | 480 | 440 | 2,940 | 3,260 |

Within noise of the builders at every size, where §WR39.7 had the plain
`Array` 1.8 to 4.9 times slower natively.

`scaling`: `library/core-loops`' `array-set`, `Array.set` at every index
in `Array.foldl`'s function, was a flag recorded as D750's natively, for
allocations and instructions; it is linear now, and the two rows are gone
from `harness/scaling/expected.tsv`.

### WR40.4 · Left

A version read out of a `Popped` name (D699) by `get` is not taken; §WR44
takes it. The step loop across a call stays the builder's (Dgmk33).

## WR41 · The quadratic shapes report asks the transient pass (2026-11-18)

Gilbert, on §WR40's first draft, which left Quad's `accwalk` naming a
loop's `Array.set`: "see if you can fix that false positive reporting in
this case".

**Built: refinement 8 of `m4-quadratic.md` §QD3. The report is given the
sets a loop the transient pass takes writes in place, and names no
`accwalk` there, nor counts one as a walk when it works out which
functions walk their parameters.**

The report reads the Core the front end lowered, before any pass, and the
pass reads the Core `specialize`, `foldspec` and `transient` make, where a
fold's function is a loop of its own. So the report asks the pass:
`ArrayTransient.writtenAt` runs its rule over that Core and answers each
`Array.set` and `update` call inside a loop it takes, by the call's span,
which the passes before it keep; `Core.Pass` hands that set to
`Quad.report`, and it is computed only when the report is asked for. A
span carries its file, so it names one call in the program. The set is the
one `arraypop` takes, the same on every target: on the BEAM, where the
pass does not run, a set of a tree is a few steps and not a walk either.

| where | what |
|---|---|
| fork, `Core/Pass/ArrayTransient.hs` | `writtenAt` |
| fork, `Core/Pass/Quad.hs` | `report` and `findings` take the set; a walk at one of its spans is no `Walk` event |
| fork, `Core/Pass.hs` | the set, from `specialize`, `foldspec` and `transient` over the report's own Core |
| `corpus/quad/refine-in-place` | new: a recursion's set, a fold's and an `update`, named by nothing |
| `corpus/quad/accwalk` | `setEach` sets through a step function the loop calls, which the pass does not take, and is named by `Main.doubled` |
| `m4-quadratic.md` §QD3 | refinement 8 |

**The case fails without it**: `accwalk`'s recording before this change
named `setEach`'s `Array.set i (i * 2) acc` as a walk, the shape
`refine-in-place` now holds. On puritty's `vt`, `invert`'s and `paint`'s
folds are no longer named; `Pages.unpackText`'s set and `Term.popKeys`'s
still are, and both are loops the pass refuses (the first hands its array
to its local `guarded`), so both still copy.

## WR42 · An element a callback is handed (2026-11-19)

Dgmk33's second half, §WR39.3's gap. **A lambda passed to one of `core`'s
callbacks that is handed elements of an array, or the payload of a
`Maybe`, it is given knows each such argument as an element read of it:
what the array's elements are known to be holds inside the callback, where
its goals are asked. A `let`'s constant with a refined type is read as a
call with no arguments, as a top-level one is (TO15), so what its
signature says of it and of its elements is known where it is read.
`corpus/refine/array-handed`: 20 goals, the 17 true ones proved and the 3
false ones refuted; the bench probe's three `handed` goals (§WR39.3), each
refuted before, are proved.**

### WR42.1 · Why the first walk did not know

§WR31 walks `map`'s callback again wherever an element of what it made is
read, its element binder read as one of the array's (`madeElement`), so
what the callback *makes* is known. Its goals are asked by the call's own
walk, the first, and there the lambda was an argument like any other:
walked in order, before the array after it was, its binders fresh and
nothing known of them. `Array.map (\n -> needs n) sizes` asked `needs`'s
`n <= 1048576` of an `n` nothing was known of, and refuted it with
`n = 1048577` whatever `sizes`' elements were.

### WR42.2 · What is built

`handedOf` is a table of `core`'s callbacks that are handed elements: of
each, the callback's argument and, of its binders, which are elements of
which of the call's arguments.

| function | the callback | its binders that are elements |
|---|---|---|
| `Array.map`, `keepIf`, `mapAndKeepJust`, `mapAndFlatten`, `findFirst`, `findLast`, `any`, `all`, `partition`, `sortBy` | first | its first, of the array |
| `Array.indexedMap` | first | its second, of the array |
| `Array.update` | second | its first, of the array |
| `Array.sortWith` | first | both, of the array |
| `Maybe.map`, `andThen`, `keepIf` | first | its first, the payload |

Where a lambda is passed for one (`callRefined`, for a callee with a
signature's names, and `callUnknown`, for one without), it is walked after
the call's other arguments, so the array's key is known, by
`callbackLambda`, which binds its binders fresh as before and then reads
each one the table names as an element of that key: its payload's facts
(`knowPayload`) and its element facts with the callbacks that made them
(`readElement`), as `madeElement` reads its own binder. `indexedMap`'s
index was already a refined callback's argument, `0 <= i < Array.length
array`; its element is now read beside it. A function passed by name is
not walked here: one whose arguments are refined cannot be passed as a
value (D829), and one whose are not owes nothing.

The folds are not in the table: `foldAsLoop` walks their step as a loop's
body, and its element is read where the loop's `an element` is
(§WR30), which the first walk already did.

A `let`'s constant with a signature is a `VFunction` of no arguments, and
reading it was `VOther`: its signature's result was proved where it was
defined and known nowhere it was used. `eval`'s `EVar` now calls it as
`globalValueOf` calls a top-level constant, `callRefined` with no
arguments, so its result refinement, and its elements' (§WR30), are known
of a fresh value at each read. A `let`'s function is as it was.

### WR42.3 · What it holds

| case | goals | what |
|---|---|---|
| `mapped`, `piped`, `literal`, `remade` | 4 proved | `map`'s element: an array's refinement, piped, a literal's values, another `map`'s made element |
| `indexed`, `kept` (`keepIf`, `any`, `findFirst`), `updated`, `sorted` (both), `payload` | 8 proved | each callback in the table but the folds' |
| `letSizes.sizes`, `letSizes`, `letOne.size`, `letOne`, `letSizesWide.sizes` | 5 proved | a `let`'s constant's elements and its own refinement, read where it is used |
| `mappedWide`, `letSizesWide` | 2 refuted | elements up to 1048577, `n = 1048577` |
| `unknown` | 1 refuted | an array nothing is known of, `n = -1` |

**Each half fails without it**: with the element read dropped from
`callbackLambda` the case, then its first 14 goals, refuted all 14, and
with the `let` read put back to `VOther`, `letSizes` is refuted (`n = -1`)
and `letOne` is not checked. Every other `refine` case reports as it did,
`core`'s among them, and `oracle` and `quad` hold.

On puritty's `vt` the change moves nothing: its 22 goals not proved are
each a sum or a product that may wrap (`plainHeads`, `splitAt`,
`bandEdges`), none a callback's element.

### WR42.4 · What it does not do yet

A callback in a package's own function that hands its argument elements is
not in the table, which is `core`'s; a signature cannot say so yet, as it
cannot say what a callback makes (§WR31). `Dict`'s and `Set`'s callbacks
are handed keys and values nothing is known of, since neither carries
element facts. A name passed for a callback, `Array.map needs sizes`, is
refused as a value as before (D829); `\n -> needs n` is the way.

## WR43 · `BigInt`'s functions in a predicate (2026-11-19)

§WR36.4's and §WR38.4's "the module's functions in a predicate". **A
predicate may call the `BigInt` module's functions the checker reads exactly
in code, `BigInt.fitsUnsigned 64 x`, `BigInt.isEven r`, `r == BigInt.add
(BigInt.shiftLeftBy 32 hi) lo`, `r == BigInt.fromInt n`, each read as the
same call in code is. `corpus/refine/bigint-predicate`: 18 goals, the 14
true ones proved and the 4 false ones refuted.**

### WR43.1 · Which functions

The ones `bigIntOperation` reads exactly (§WR36.2), less those a
predicate's terms cannot hold:

| in a predicate | read as |
|---|---|
| `add`, `mul`, `subBy`, `negate` | `+`, `*`, `a - b` for `subBy b a`, negation |
| `fromInt`, `fromInt64` | the same value: an `Int`'s or an `Int64`'s said of a `BigInt` |
| `isZero`, `isNegative`, `isEven`, `isOdd` | the conditions they compute |
| `fitsSigned w x`, `fitsUnsigned w x` | the range, by a constant width or one a value names (§WR38) |
| `and`, `or`, `xor`, `complement`, `shiftLeftBy`, `shiftRightBy`, `maskTo`, `toSigned` | `Bits.read`'s runs by a constant, as in code; between values the atom code's call is |

`abs`, `min` and `max` are a choice between two values: in code the walk
makes one (`OChoose`), but a predicate is a formula with no case split in
its terms, so each is refused, its error saying what to write instead
(`-10 < x && x < 10` for `abs x < 10`). The divisions answer a `Maybe`, and
`bitLength`, `popCount`, `compare`, `toInt` and `powBy` are calls with no
linear meaning.

### WR43.2 · The front end, the formatter and the checker

| where | what |
|---|---|
| fork, `Parse/Type.hs` | `bitOperations` takes the module's names, their operands read as a remainder's, one or two as `oneOperand` says |
| fork, `Canonicalize/Type.hs` | a qualified call whose home is `core`'s `BigInt` (`ModuleName.bigIntModule`) is a `VarForeign` typed by its own annotation, when `bigIntFunctions` has it with all its arguments; anything else from the module is `RefinementBigIntFunction` |
| fork, `Reporting/Error/Canonicalize.hs` | `NOT A MEASURE` for it, listing what a predicate may call and what to write for `abs` |
| `compiler-common`, `Compiler/Parse/Type.geng` | the formatter's parser, the same names |
| `packages/refine`, `Check.geng` | `predicate` reads `OBigTest` by `bigTest`, and `term` reads `OSame` as its operand |

The parser goes by the name, not the module, as it does for `Bitwise`'s
methods: it sees only the qualifier, which an import may rename, and the
canonicalizer says which module the name must be in. A one-argument measure
of another module with one of these names (`Shape.isEven s`) reads its
argument as a remainder's operand, which a path is, so it means what it
did; a two-argument name, `Shape.add x`, would need its second operand.

### WR43.3 · What holds it

- **`corpus/refine/bigint-predicate`**, 18 goals: a mask to 64 bits fits
  them and one to 65 does not (`2^64`); `toSigned 8` fits 8 signed bits;
  twice a value is even and one more is not; a negative value's negation is
  neither negative nor zero; odd as not even; two 32-bit halves joined, said
  with `add` and `shiftLeftBy`, fitting 64 bits, and its low half the low
  argument, by its result; `subBy` each way round, one refuted; a field by
  `and 255`; `fromInt` and `fromInt64` the same value, the second fitting 64
  signed bits and not 63; a mask to a width a value names fitting it. With
  the predicate's test and `fromInt` readings dropped, 14 of the goals are
  not checked and `lowHalf`'s result is refuted.
- **`corpus/reject/refinement-bigint-choice`**: `BigInt.abs x < 10`, its
  error naming what a predicate may call.
- **`compiler-common`'s parser tests**, 3: the names with a width and a
  value, `fromInt` of a name, and `fitsUnsigned` of a measure
  unparenthesized refused, as code reads it as three arguments; the suite
  is 514 on node, the BEAM and natively, and dropping `fitsUnsigned` from
  the list fails 2.

### WR43.4 · Left

The divisions' `Maybe`s, §WR36.4's; `abs`, `min` and `max`, which would
need a predicate's terms to split; a `BigInt` exponent in `2 ^ k`
(§WR38.4).

## WR44 · A name a pop left, read by `get` (2026-11-19)

§WR40.4's. **A loop that pops the array it hands back to itself and reads
an element of what the pop left before pushing onto it is written through
the transient, natively and on JavaScript: `when Array.popLast acc is Just
{ last, initial } -> Array.pushLast (f last (Array.get k initial))
initial`.**

### WR44.1 · What changed in `Core.Pass.ArrayTransient`

- **`plain` reads a `Popped` name's element.** `Array.get k initial` is
  `Array`'s index rule over the popped length, `n - 1` (`atIndexOf`, which
  `atIndex` now is over the transient's own length), and `Just (tr_get …)`
  or `Nothing`; the primitive `arr_get` on the name is `tr_get`. The
  popped slot, `n - 1`, is outside, as it is outside `initial`, though the
  transient still holds `last` there.
- **A push onto a `Popped` name binds its elements first.** It was `tr_set
  src (n - 1) x`, with `x` written into the call, and Core evaluates a
  primitive's arguments in order, so `linear` saw `src` given up before `x`
  read it, and refused the loop. The elements are now `let`-bound before
  the write, as the call's arguments are evaluated (`$atp…e0`), which is
  §WR40.1's order for `set` too.

Nothing else moves: a read after the push still refuses the loop, by
`linear`, since the write gave the transient up.

### WR44.2 · What holds it

`corpus/accept/array-set-transient` gains two rows, every target passing:

- **an element of what a pop left**: 3,000 rounds of a pop and a push back
  of `last * 3 + get k initial + length initial` over 19 elements, `k`
  from -2 to 20, so past both ends, a negative index and the popped slot
  each come up. The census (`GENG_ARRAYTR_CENSUS`) on `geng-hs` takes
  `popGet` and refuses `popGetKept`, which hands every version to `keep`.
  Before the binding it refused both.
- **an element of what a pop left read after the push**, refused, as it
  must be: the census refuses `popGetAfter`.

**The case can fail.** With the index rule over the transient's length
instead of `n - 1`, the popped slot reads as `Just last`, and the first row
disagrees on `geng-hs` and `geng-c`.

## WR45 · Code's `b ^ k` owes its type's range (2026-11-19)

§WR38.4's first. **Code's `b ^ k` at a fixed width, `b` a constant of at
least 2 and `k` a value, owes that `k` is at most `top`, the largest
exponent whose value the type holds, where a goal reaches it, as a `*`
owes its range: `(k : Int where 0 <= k && k <= 31) -> (r : Int where r /=
0)` of `2 ^ k` is refused with `ARITHMETIC MAY WRAP`, "with `k = 31`, `2 ^
k` is 2147483648, past the largest `Int`".** `top` is §WR38.2's: 30 for 2
at `Int`, 9 for 10, 62 at `Int64`, 7 at `UInt8`. A negative `k` gives 0,
the integer part of a fraction, and owes nothing more.

### WR45.1 · In the checker

A power's atom is `pureCallAtom`'s, not a sum's, so `callUnknown`'s
`owePower` keeps it with the sums under the atom's key, with a `power`
field the `Sum` record gains: its base, its exponent and `top`. `gather`
takes as its problem's sums every reached atom kept there, a sum's or a
power's, ordered as they were made, so `oweSums` raises a power's
obligation when a goal's problem first reaches it, once, under the facts
where the call was. `oweSum` asks `k <= top` of it; a refutation shows the
power's exact value, `b^k` under the model, where `k` is at most 4,096.
Nothing assumes the obligation in other problems: §WR38.2's lemmas already
say a power's value from 0 to `top`, and past it what wrapping gives.

Any other `pow` owes nothing, as before: a base a value names (`x ^ 2`,
which is `x * x` and not linear), a negative base, two constants, and
`BigInt`, which does not wrap. As with a sum, a power no goal reaches owes
nothing: arithmetic that feeds no refinement wraps as it always has.

### WR45.2 · What holds it

- **`corpus/refine/power-range`**, 20 goals: `2 ^ k` within `Int` to 30,
  `Int64` to 62 and `UInt8` to 7, and `10 ^ k` to 9, proved; one past at
  `2` and at `10`, refuted with their values; a negative exponent; `2 ^ w -
  1`, the power and the difference both owed; and a power under the `if`
  that tests its exponent. With `top` one larger, `bitTooFar` and
  `tensTooFar`'s powers are proved and the case fails.
- **`corpus/refine/exponent-value`** gains three lines: `atInt`'s and
  `tens`' powers proved and `atIntWraps`' refuted at `k = 31`.

### WR45.3 · Left

At `10 ^ 10`, past `top` but short of the width, the lemmas say only the
type's range, so the result goal's counterexample may give the power a
value wrapping would not (`pow 10 k = 0` where the program has
1410065408); the obligation beside it says what is wrong. A power of a
base a value names, and §WR38.4's others.

### WR45.4 · Each place a power is written (2026-11-26)

Two powers with the same arguments are one atom (`pureCallAtom`), and the
obligation was kept with that atom, so it was owed once, under the facts of
the first place the walk met (review-2026-11-21 R25). A second `2 ^ k`
under `k >= 31` was never asked. It was not unsound, since the lemmas model
the wrap and the result goal was refuted, but the power's own error was
missing. A power's record now keeps each later place it is written
(`PowerSite`, its facts, scope, definition and span). Each place owes the
obligation under its own facts. A place met after the atom was owed is owed
the next time a goal reaches the atom (`oweSums`, `owePowerLater`).
**`corpus/refine/power-sites`** holds it: `twice`'s second power is
refuted at `k = 31` with the error at line 21, where the old checker
reported only the result. The other 114 refine cases and puritty's refine
report are unchanged.

## WR46 · A `Set`'s elements and a `Dict`'s keys and values (2026-11-19)

§WR42.4's second. **A signature may name and refine a `Set`'s elements,
`Set (d : Int where 0 <= d && d < 16)`, and a `Dict`'s keys and values,
`Dict (k : Int where 0 <= k && k < 16) (v : Int where v > 0)`, at its
arguments and result and, for a `Set`, at a record alias's field. What
they are is known wherever one is read, a lambda `core`'s callbacks hand
them to among it, and asked wherever one is given.
`corpus/refine/dict-set-elements`: 31 goals, the 23 true ones proved and
the 8 false ones refuted.**

### WR46.1 · What code does with them

Counted over the trees, by the calls written:

| | puritty | `packages/` | `corpus/` |
|---|---|---|---|
| `Dict.get` | 201 | 258 | 27 |
| `Dict.foldl` | 13 | 58 | 11 |
| `Dict.keys`, `values` | 11 | 63 | 22 |
| `Dict.map`, `keepIf`, `any`, `update`, the rest | 13 | 51 | 7 |
| `Set.toArray`, `keepIf`, `foldl` | 0 | 20 | 4 |

and by type: puritty's `Dict`s are keyed by `String` 76 times, `Int` 19,
`Int64` 5; `packages/`' by `String` 255 times; the two write 33 `Dict`s of
`Int` values. A key is a number a quarter of the time in puritty, so a key
is named as a value is, not left out.

### WR46.2 · The front end and the wire

`containerOf` takes `Set` as it takes `Array`: its element is
`Can.Element`. A `Dict`'s two arguments are each a position,
`containerElement`'s `withDict`: its value is `Can.Element`, as an
array's element, and its key a new last step `Can.Key`
(`Core.StepKey`), either named or both. On the wire a key is
`Named.key`, field 7, beside `element`'s field 6, so the version holds
(Dgmk26's reasoning); `Geng.Core.V7` is regenerated and `Geng.Core.Wire`
reads and writes it, refusing a name that is both (`NamedElementAndKey`,
as `Core.Wire.Decode` does). The interface writes the step `"key"`, and
`geng package diff` prints a `Dict` whose key or value is named.

A key or value is an element to every rule an element has: its name is
read only by its own predicate (`NAME OUT OF REACH`), and it is never
`taken` (`MISPLACED TAKEN`). The messages that list where a name goes now
say `Set` and `Dict`.

### WR46.3 · The checker

A `Dict`'s values are its elements, under its own key, as an array's are.
Its keys are a container of their own under the dictionary's key with
`#keys` after it (`keysOf`), so every element rule reads them unchanged:
a signature's key name is known (`elementsFromNamed`) and owed
(`owesElements`) of `keysOf` the value, and `slotOf` picks which for a
result's name.

`elementTable` gains `Set`'s and `Dict`'s rows: `Set.set`, `toggle`,
`singleton` and `union` make elements of what they are given; `remove`,
`keepIf`, `intersect`, `diff`, `fromArray` and `toArray` keep some;
`first`, `last`, `findFirst` and `findLast` give one out in a `Maybe`, and
`map` is its callback's. `Dict.get` gives a value out; `set` and
`singleton` make a value and a key of what they are given; `union`,
`remove`, `keepIf`, `intersect` and `diff` keep both; `keys` and `values`
are arrays of each; `update`, `updateWithDefault` and `mapAndKeepJust`
keep the keys; `map`'s values are its callback's, walked again with its
key one of the dictionary's (`Made.key`). `handedOf` gains `Set`'s and
`Dict`'s `map`, `keepIf`, `mapAndKeepJust`, `findFirst`, `findLast`,
`any`, `all` and `partition`, a `Dict`'s handing its key and its value. A
fold's key and value, `foldLoop`'s "a key" and "a value", are read as an
element already is.

### WR46.4 · What holds it

- **`corpus/refine/dict-set-elements`**, 31 goals: a `Set`'s elements
  handed to `any` and `keepIf`, folded, and `first`'s; a `Dict`'s by
  `get`, handed to `any` with its key, folded, and through `keys` and
  `values`; `Set.set`, `toArray` of `union`, `Dict.set`, `map` and
  `update` owing the result's; `Set.map`'s made elements; a record alias's
  `Set` field. Refuted: a set or a key one past, a value of 0, a mapped
  value past its bound, a key past a callee's, and a `Dict` nothing is
  known of. With `keysOf` answering nothing, every key goal is refuted or
  not checked and the case fails.
- **`corpus/reject/refinement-key-taken`** and
  **`refinement-key-out-of-reach`**; seven reject cases re-recorded for
  the messages' new wording.
- **`corpus/refine/semver/major`** gains a `Dict` whose key's range
  narrows, a MAJOR change.
- The fork's `WireSpec` signature round-trips a key. Nothing makes a name
  that is both an element and a key, so neither decoder's refusal of one
  is exercised.

### WR46.5 · Left

`Dict.first`, `last`, `findFirst` and `findLast` give a record in a
`Maybe`, whose fields are not followed; `update`'s callback is handed a
`Maybe` of a value, and `updateWithDefault`'s a value or the default, so
neither is handed one; `toKeyValues`, `fromStringPairs` and both
`partition`s' records are not in the table. A dictionary's keys have no
measure of their own, so that it has a key is not known where its keys
are owed. A package's own callbacks handing elements is §WR42.4's first.

## WR47 · A function's own callback handed its container's elements (2026-11-19)

§WR42.4's first and §WR46.5's last. **A signature may say that its
callback is handed only elements of one of its containers,
`((x : a where Array.member x items) -> Bool) -> (items : Array a) -> Bool`,
or `Set.member x s`, or `Dict.member k d` of a dictionary's keys. Where the
function calls the callback, the argument is asked to be one, which it is
when it was read out of `items`; where a caller passes a lambda, the lambda
knows its argument is one, and so knows what `items`' elements are known
to be. `corpus/refine/member-callbacks`: 21 goals, the 14 true ones
proved, the 6 false ones refuted, and a callback passed by its name not
checked, as D829 has it.**

### WR47.1 · The form

The callback's own argument is refined, as `each`'s `(i : Int where 0 <= i
&& i < n)` already is, by a call a program could write: `Array.member x
items` is what `x` is, so it is not a new syntax, and the name it reads,
`items`, is an argument after it, which a callback's predicate may already
name (§RF13.2). A signature promising its callback nothing writes `(a ->
Bool) -> Array a -> Bool` as before. The other form considered was a
marker on the container, which would have been grammar of its own.

Code writes its own such functions: a rough count of top-level signatures
taking a function and an `Array`, `Set` or `Dict` finds 7 in puritty and 48
in `packages/`, outside tests.

### WR47.2 · The front end

Both parsers take `member` as they take `BigInt`'s two-operand functions,
by the name (`bitOperations`; `compiler-common`'s parse test gains one, 515
tests). The canonicalizer accepts it only of `core`'s `Array`, `Set` or
`Dict`, and only of two names or fields: it says where a value came from,
so `Array.member (x + 1) items` is `NOT A MEASURE` with what it takes
(`RefinementMemberArguments`). `member` asks `Eq` or `Ord` of its type; a
membership is no comparison, so its annotation is taken with its classes
cleared, and the signature is asked for neither and Core is handed no
dictionary.

### WR47.3 · The checker

A membership is a `Bool`'s atom, `member <value> of <container>`, its
container the key that container's elements are known by (a `Dict`'s
keys' for `Dict.member`, `keysOf`). A value is named by what it is: an
`Int` by its sum, a record, a custom type's value or a container by its
key, and a value of a type variable by a key of its own, `VOpaque`, where
before it was a value nothing could be said of. A refutation shows it as
the predicate reads, `member x items = False`, and `geng package diff`'s
reasons do too.

`readElement` knows the membership of what it reads, in its container and
in every container that container is within: a `Maybe` that `get`,
`first`, `last`, `findFirst` or `findLast` gives is within its array
(`State.within`), so `when Array.get 0 items is Just x -> keep x` is
proved. Where a refinement is known, each top-level `member` of it is read
as if the value were read out of its container (`knowMembers`): a
function's own arguments at its entry, a callback's arguments in a
caller's lambda, and a call's result. That last is how a caller's lambda
learns `needs x`'s `0 <= x`: `x` is one of `sizes`', whose elements are.

### WR47.4 · What holds it

- **`corpus/refine/member-callbacks`**, 21 goals, two modules: the
  callback called with `Array.any`'s, `Array.map`'s, `get`'s and `last`'s
  element, with an argument promised the same, and through another
  function promising the same; a `Set`'s members and a `Dict`'s keys; a
  caller's lambda knowing its array's, set's and keys' facts, in its own
  module and across one. Refuted: a value the caller gave, an element of
  another array, `x + 1`, and a caller whose elements may be one past, or
  of whom nothing is known. With `readElement` knowing no membership the
  case fails.
- **`corpus/reject/refinement-member-arguments`**.
- **`corpus/refine/semver/major`** gains a callback whose membership
  promise is gone, a MAJOR change.
- **Every gate but `fmt-fuzz`**, as `member` is a call's name and no new
  syntax: `scaling`'s `source/declarations` timeout and `string-promoted`
  on `geng-c-gc` came under the full run's load and pass alone; `refine`
  is 71 cases, `oracle` 66 programs.

### WR47.5 · Left

A value is one of a container's by what it is named, not by what it
equals: `keep 3` is not proved when `3` is known to be an element, nor is
an element of `Array.reverse items` or `keepIf`'s known to be one of
`items`', as only a `Maybe` is within its array. `Dict.member` is of keys;
a dictionary's values have no `member`. The callback passed by its name
to a function, `Array.any keep items`, is not followed (D829); the lambda
`\x -> keep x` is the way. (§WR48 follows it.)

## WR48 · A function passed by its name for a callback `core` hands elements (2026-11-19)

§WR42.4's and §WR47.5's "the name passed for a callback is not followed".
**`Array.map needs sizes` is read as `Array.map (\n -> needs n) sizes`,
and `Array.map (scaled 2) sizes` as `Array.map (\n -> scaled 2 n) sizes`,
wherever `core`'s table says the callback is handed an array's elements, a
`Maybe`'s payload, a `Set`'s members or a `Dict`'s keys and values: the
call inside is one the checker sees, knowing what it is handed, where
before the name was a value and its refinements `not checked` (D829).
`corpus/refine/named-callbacks`: 24 goals, 19 proved, 3 refuted, a name
handed to a function not `core`'s not checked as before, and a fold's
inferred invariant.**

### WR48.1 · What it reads

`callbackLambda` (§WR42) walks a lambda passed where `handedOf` names a
callback, for a callee with a signature and without. A name there,
global or a `let`'s, of a function type, is now first made the lambda
that calls it by `etaExpand` (D853), which a refined callback already
used; a partial application, `f a`, the lambda `\x -> f a x`. The
lambda's arguments take the names the function gives its own, so a
refutation reads `n = -1` and not `$eta0 = -1`, except where the name
is one the given arguments may read: in `Array.map (bounded n) sizes` the
element is `$eta0` and `bounded`'s `k` is refuted with the caller's
`n = -1`, as it should be.

A name passed anywhere else, to a function of a package's that takes a
callback with nothing refined, is a value as before (D829): its calls are
not seen. A fold's named step was already called with each turn's values
(Dnene57); a refined step in `Array.foldl step 0 sizes` is proved.

### WR48.2 · What holds it

- **`corpus/refine/named-callbacks`**: `map`, piped `map`, `keepIf`,
  `indexedMap`, `Maybe.map`, `Set.any`, a `let`'s function with a
  signature, a fold's step and a partial application, each proved;
  refuted, elements up to one past (`n = 1048577`), an array nothing is
  known of (`n = -1`) and the capture above; and a name handed to a
  function of the program's, not checked. With `handedCallback` taking
  only a lambda, as before, the case fails.
- **`callbacks`**: `Array.map (getProven 0) rows` was `not checked` (the
  call gives 1 of its 2 arguments) and is refuted, `Array.length a = 0`:
  a row may be empty.
- **`member-callbacks`**: `byName`'s `Array.any keep items`, `not
  checked` in §WR47, is proved.
- **`loops`**: `escapes` handed its loop to `Array.map`, which now sees
  its calls; it hands it to a function of its own instead, so the loop
  used as a value is still held, its report unchanged.
- **Every gate but `fmt-fuzz`**, no syntax changed: `string-promoted` on
  `geng-c-gc` came under the full run's load and passes alone; `refine`
  is 72 cases, `oracle` 67 programs.

### WR48.3 · Left

A name handed to a package's own function that takes a callback, with
nothing refined of it, is not followed; nor is one stored in a record or
returned. A partial application of a constructor or of a lambda is read
as a value as before.

## WR49 · The checker's cone and branches by index, and a fold copy typed in its own rows (2026-11-20)

§WR19's "what is left": each question visited every fact in scope on each
round of growing its cone (`gatherWith`), and each `if` left looked
through every definition (`leaveBranch`).

**Measured before** (gmktec7, the checker at §WR48, `bench/refine/wide-records`):

| shape | fields | CLI build | native check |
|---|---|---|---|
| queues | 300 | 3.36 s | 0.52 s |
| queues | 1,000 | 19.56 s | 3.81 s |
| stages | 1,000 | 14.98 s | 2.73 s |
| chains | 1,000 | 3.59 s | 1.14 s |
| layers | 300 | 14.32 s | 4.95 s |
| layers | 1,000 | 98.31 s | 30.92 s |

### WR49.1 · What was built

- **A branch's definitions by key.** `define` files each definition under
  the key it is about and each of that key's prefixes at a `.`
  (`State.definedAbout`), which is what `leaveBranch`'s `about` asks, so
  an `if` left looks up its value's keys rather than walking
  `state.defined`.
- **A cone grown by a worklist.** `coneIndex` takes a goal's facts once:
  each conjunct, the conjuncts by the atoms they read, the tested
  definitions by theirs, and the conjuncts of tags alone. `gatherFrom`
  grows a cone from it, each atom reached bringing in only what reads
  it, where each round had walked every conjunct in scope. The closure is
  the same, so every cone is.
- **One index for a goal's conjuncts.** `decideHow` asks a conjunction one
  conjunct at a time (§WR16), each of the same facts; the index is built
  once for them. Asking only marks sums owed and changes no definition,
  so it holds for each.

**Measured after**, with every count (goals, verdicts, questions, Omega
tests, hypotheses and atoms) the same as before in every row:

| shape | fields | CLI build | native check |
|---|---|---|---|
| queues | 300 | 2.78 s | 0.37 s |
| queues | 1,000 | 13.69 s | 2.18 s |
| stages | 1,000 | 9.97 s | 1.39 s |
| chains | 1,000 | 2.62 s | 0.96 s |
| layers | 300 | 11.36 s | 4.10 s |
| layers | 1,000 | 66.62 s | 18.97 s |

Step by step at `layers` 1,000, natively: 30.92 s, 20.55 s with the
worklist and the definitions' index, 18.97 s with the index shared.

**What is left** is `layers`: 1.20, 4.10 and 18.97 s at 100, 300 and
1,000 fields, still more than linear. `perf` at 1,000 puts 51% in the
solver, whose questions are the same size at every N, and 36% in
`coneIndex`: an invariant asked where each record is built is a question of
its own, and indexes every fact in scope again. An index kept beside the
facts as they come into scope would make a question its own size, but
facts are plain values with no identity, appended in sixteen places, so
that is a change of its own.

### WR49.2 · A fold copy typed in its own rows

The first build of the worklist proved every goal through the CLI and
refuted most of them in the native driver: `stages` at 100 fields, 102
goals proved on JavaScript and 2 natively. The checker's source was the
same; the native build differed. Building the driver with the Core passes
named one at a time (`GENG_CORE_PASSES`) found it: with `foldspec` the
answer was wrong, without it right.

`grow` hands `choosePart`, a `let`'s function, to `Array.foldl`.
`choosePart` reads `.key` and `.atoms` of a part, so it generalized as
`{ z1 | atoms, key }`, and it captures `reachAll`. The fold specializer's
`classify` retyped a `let`'s function by matching its type against its
use's, with `Specialize.matchT`, which binds no row variable; the use
inside `grow`, itself generic in its accumulator's row, still carried
`choosePart`'s rows, so the capture was typed in `z1`. The copy's call then
had the capture in `z1` beside an array of six-field parts, and Mono, which
keeps the first binding of a variable, closed `z1` to the two fields
written and laid each part out as two. Natively `.key` and `.atoms` were
read at the wrong offsets; JavaScript reads a field by name.

**Fixed** (fork, `Core.Pass.FoldSpec`): a `let`'s function is matched to
the callee's parameter at the call, which carries the instance, and rows
are matched and substituted as Mono's are (`rowMatch`, `rowSubst`).
`corpus/accept/fold-captured-row` is the checker's `gatherWith` with its
formulas made small; it failed on `geng-c` before and passes on every
target now. The fork's suite (394 examples) passes.

### WR49.3 · What holds it

- Every `refine` case's report unchanged (72), and the counts above.
- **`corpus/accept/fold-captured-row`**: before the fix, `geng-c` lost the
  invariant's parts from every cone (`v0 = tag held, tag held`), with
  `stock-gren`, `geng-hs` and `geng-beam` agreeing.
- **`core-golden`** re-recorded for two cases the fix moved, and for the
  new case. In `append-by-field` the fold's copy is now typed at its call
  as the closed record it is folded over, so its signature drops the row
  variable and Mono no longer makes a second copy of it (`$kR…`). In
  `local-generic-copied` the copy's accumulator binder is no longer renamed
  by that second copy. The `deps.sha256` lists only add the new case's
  modules; no hash of `core`'s Core changed.

## WR50 · The facts the walk learns indexed as it learns them (2026-11-20)

§WR49's "what is left": `layers` still grew faster than its size, a third
of its time in `coneIndex`.

**Where the time was.** A trace of each question at `layers` 100 found two
`decide`s in the whole step, the result record's invariant at 200
conjuncts and `s`'s; the 902 goals are nearly all sums' obligations
(`oweSum`), one for each `modBy 256 (t + k)` and raised under a
conjunct's question as its cone reaches the sum. Each obligation took its
facts as `sum.facts ++ visible sum.scope (takeFirst sum.known
state.known)` and indexed them all, and among them is the invariant
assumed of `s`, 2N conjuncts. So each of 9N obligations indexed 2N parts:
§WR49's "an invariant asked at each record built" was this.

### WR50.1 · What was built

- **An index of `State.known` kept in `State`** (`knownIndex`): each fact
  the walk learns is indexed by `indexKnown` before the next question, its
  parts by the atoms they read, with the scope it holds in and its place in
  `known`. A question's cone takes a learned part only if its scope holds
  where the question is asked (what `visible` tested) and, for a sum's
  obligation, if it was learned before the sum was made (what `takeFirst
  sum.known` cut). Only the `Env`'s own facts, a handful, are indexed for
  each question (`questionIndex`, `sumIndex`). `known` only grows, so the
  index is good up to `upTo` and extended from there.
- **Definitions by the atoms they read** (`State.readers`), filled where a
  definition is made (`define`, a sum with an exact value). Following a
  tested sum back (TO29) asked for every atom any fact in scope read, to
  find the sums and definitions among them; now a reached atom looks up the
  definitions reading it and keeps each that a fact holding here reads.
  `readers` is copied wherever `defined` is (the two restarts after a trial
  walk); a sum it names that the state does not have is passed over.
- **Dnene35's lean question** is the same index with each fact that brings
  in another sum left out, asked once per fact as its first part is met,
  where it had filtered and indexed every fact again.

The first build kept only the definitions' keys and recomputed each
candidate's atoms per reached atom: `stages` at 1,000 fields went from 1.45
to 2.82 s natively, 77% in `atomSet`. Each definition's atoms are now kept
beside it (`Readers.reads`).

**Measured after** (gmktec7, `run.py --sizes 100,300,1000`), every count,
goals, verdicts, questions, Omega tests, hypotheses and atoms, the same as
§WR49's in every row:

| shape | fields | CLI build | native check |
|---|---|---|---|
| queues | 300 | 2.62 s | 0.32 s |
| queues | 1,000 | 13.34 s | 1.26 s |
| stages | 1,000 | 10.62 s | 1.25 s |
| chains | 1,000 | 2.69 s | 0.93 s |
| layers | 100 | 3.73 s | 1.17 s |
| layers | 300 | 9.97 s | 3.63 s |
| layers | 1,000 | 42.69 s | 12.21 s |

Step by step at `layers` 1,000, natively with the time to read the Core
left in: 20.26 s at §WR49, 19.20 s with `known` indexed for `decide`
alone, 13.55 s with sums' obligations asked of it, 13.27 s with each
definition's atoms kept. `layers` now grows 3.1 and 3.4 times for 3 and
3.3 times the fields. `perf` at 1,000 puts 71% in the solver
(`Formula.decide`), whose questions are the same size at every N, 6% in
growing cones, and none in indexing.

### WR50.2 · What holds it

- Every `refine` case's report unchanged (72), the `oracle` gate's 67
  programs, and the counts above, row for row.
- The full gate set but `fmt-fuzz` (no syntax changed): `run`'s
  `accept/string-promoted` on `geng-c-gc` and `scaling`'s
  `source/declarations` at 64,000 timed out under the full load and pass
  alone, the two flakes seen before.

## WR51 · The elements `mapAndKeepJust`, `mapAndFlatten` and `update` make (2026-11-20)

What §WR31.3 and §WR47 left. **`corpus/refine/element-gaps`: 21 goals,
the 17 true ones proved and the 4 false ones refuted.**

- **`mapAndKeepJust` and `mapAndFlatten`** (`Array`'s, `Set`'s
  `mapAndKeepJust`, and `Dict`'s for its values, its callback handed a key
  and a value) are §WR33's `flatten`: each element is one of the
  callback's result's, a `Just`'s payload or an array's element, walked
  again as §WR31 walks `map`'s. A payload taken so is known to come from a
  `Just` (`justTag`); without that, `if 0 <= x && x < 256 then Just x
  else Nothing` was refuted with `x = -1`, the `Nothing` branch's payload.
  The same holds for `Maybe.andThen`'s payload, which is read only where
  its result is a `Just`.
- **`update`** (`Array`'s and `Array.Builder`'s): `Made.orElement`, the
  element handed or the callback's result for it, `x == r || f x == r`,
  the disjunction §WR31.3 said `made` did not hold. `Builder.update`'s
  callback is handed an element, as `Array.update`'s was.
- **Kept elements are members** (§WR47): what `slice`, `take…`, `drop…`,
  `reverse`, the sorts, `keepIf`, `remove…`, `Builder`'s copies and `Set`'s
  `intersect`, `diff`, `remove`, `keepIf`, `fromArray` and `toArray` return
  holds only the original's elements (`knowWithin`), so an element read out
  of it is `Array.member` of the original. One `pushFirst` made is not.

**Left:** a join's (`append`'s) callbacks; `Dict.update`'s values, its
callback handed a `Maybe`; a value one of a container's by equality.

## WR52 · `BigInt.abs`, `min` and `max` in a predicate (2026-11-20)

What §WR43 left. **`corpus/refine/bigint-choice`: 12 goals, the 9 true
ones proved and the 3 false ones refuted, each refutation's values ones
that break it.**

A predicate's term was one `Lin`, and `abs`, `min` and `max` are a choice
between two. The checker now reads a term as its cases (`termCases`): a
`Lin` under the conditions it is that value in, one case with none for
every term but these. A comparison, or a `BigInt` test, holding a term of
more than one case is the disjunction of each way of taking one case of
each operand, its guards with it: `BigInt.min a b < c` is `(a <= b && a <
c) || (b < a && b < c)`. That is the comparison's meaning, not a
weakening, so it reads the same as a goal and as a fact, and a nested
choice, `BigInt.add x 1 <= BigInt.min lo hi`, splits through the sum. A
predicate with no choice reads exactly as before.

The fork's parser takes `abs` of one operand and `min` and `max` of two
(`Parse.Type.oneOperand`, `bitOperations`), its canonicalizer adds them to
`bigIntFunctions`, and the refusal's text lists them and names what is
still refused: the divisions, which answer a `Maybe`, and the counts,
`bitLength` and `popCount`. `compiler-common`'s parser, the formatter's,
matches, with a test (516). `corpus/reject/refinement-bigint-choice`
became `refinement-bigint-count`, refusing `BigInt.bitLength`.

**Held by:** the quick gate set (refine 74/74, oracle 69/69, the refine
and `compiler-common` suites on every runtime, every `geng-hs` case) and
the fork's suite (455 examples). The full sweep is pending.

## WR53 · `withDefault` of a callback's payload, and `String`'s found indexes (2026-11-20)

Two of what §WR33.6 left. **`corpus/refine/payload-gaps`: 8 goals, the 5
true ones proved and the 3 false ones refuted.**

- **`withDefault` of a `Maybe` a callback made** (`Maybe.map`'s,
  `andThen`'s, `Array.first` mapped): the payload's fact is a callback to
  walk (§WR31), not a formula, and `withDefault` read only the formula.
  The callback is now walked for a payload atom of its own, in a scope of
  its own, and what that walk learns is taken back only inside the
  disjunct it belongs to: the result is the default, or that payload with
  everything the walk learned. Learned outside it, the facts would hold
  where there is no payload and the callback never ran.
- **`String.firstIndexOf`, `firstIndexOfFrom` and `lastIndexOf`** answer
  `Maybe (i : Int where 0 <= i && i <= String.count string)`. The index is
  `primOffsetToIndex` of an offset `primFind` or `primFindLast` answered,
  and that prim now declares it: an offset of at least 0, at a codepoint's
  boundary and within the string, is an index from 0 to the count, as
  every runtime's conversion counts codepoints before it. Its other use,
  in `Json.Value`, is a declaration of its own and unchanged. Clamping
  with `min (count string)` instead would have proved it in Geng, but
  `count` is a scan on JavaScript where the search may stop early. `core`'s
  report gains eleven goals, every one proved, and `core-golden` moves only
  `core.String`'s hashes.

**Left:** `Result`'s `Ok` and a custom type's arguments refined, which the
fork still refuses in that place; `findIndex`'s -1; `withDefault` of a
`Maybe` whose payload is a record, for an `Int` read.

## WR54 · A `Result`'s `Ok` refined (2026-11-20)

What §WR33.6 left. **`corpus/refine/result-ok`: 19 goals, the 17 true
ones proved and the 2 false ones refuted.**

A `Result`'s `Ok` is its element, as a `Maybe`'s `Just` is: `Result
String (d : Int where 0 <= d && d < 10)`. Both are their type's first
constructor, tag 0, so every tag test §WR33 wrote holds unchanged; what
differs is the payload's name, `Ok.0` against `Just.0`.

- **The fork** (`Canonicalize.Type.containerElement`) takes a name on a
  `Result`'s second argument as its element, at `[..., Element]`; its first,
  the error, is canonicalized as any type's argument, so a name there is
  refused as before. The placement errors list a `Result`'s `Ok` beside a
  `Maybe`'s payload; ten reject recordings move by that wording alone.
- **The checker's custom value** carries the constructor whose argument is
  its element (`Custom.payload`, `Just` or `Ok`), set from the type where a
  value is made fresh (`payloadOf`) and from the constructor where one is
  written or matched (`payloadOfCtor`). `payloadKnown` reads `Err` as
  `Nothing`, a match on `Ok` reads its argument as a `Just`'s is, and a
  payload owed is named `.Ok.0` in a refutation.
- **`core`'s `Result`** joins the element table: `map` and `andThen` as
  `Maybe`'s (walked callbacks, §WR31, §WR33), `withDefault` sharing
  `Maybe`'s row (with §WR53's walk), `toMaybe`, `fromMaybe` and `mapError`
  keeping their argument's payload; `handedOf` hands `map`'s and
  `andThen`'s callbacks the `Ok`.

The three reject cases that refined an `Ok` to be refused
(`refinement-misplaced`, `refinement-alias-misplaced`,
`refinement-field-placement`) refine the error instead.

**Left:** a custom type's arguments beyond these; `Result`'s `Ok` in
`geng package diff`'s comparison, which reads a payload's step but has not
been tried on a `Result`.

## WR55 · `BigInt`'s divisions' `Maybe`s, and a square (2026-11-20)

What §WR36.4 left. **`corpus/refine/bigint-division`: 20 goals, the 17
true ones proved, 2 false ones refuted and one undecided, as written; the
old checker refuted or left undecided six of the 17.**

- **The divisions** (`BigInt.modBy`, `divBy`, `remainderBy`, `quotBy`,
  `quotRemBy`, `divModBy`) answer a `Just` exactly where the divisor is not
  0, known where they are called: `(tag == Just && d /= 0) || (tag ==
  Nothing && d == 0)`. `modBy`'s, `divBy`'s and `remainderBy`'s payload is
  the remainder atom code's own `modBy`, `divFloor` and `remainderBy` make
  (`remainder` at `Width.bigInt`), so `remainderLemmas` gives it its meaning
  and `Maybe.withDefault 0 (BigInt.modBy 10 n)` is a digit. `quotBy`'s is
  the truncating quotient's atom, by a literal divisor only, as `//`'s is;
  by a value divisor it is known only to be there. The two that answer a
  record know their tag and nothing of the record.
- **A square** is at least 0, `x * x >= 0` whatever `x`'s sign
  (`productLemmas`), at every type: it was the sign lemma, which knows a
  product of two values at least 0. `corpus/refine/bigint`'s `square`, left
  undecided by §WR36 for this, is proved. A product of two different
  values is still undecided where its sign is in question.

## WR56 · A join's callbacks (2026-11-20)

What §WR31.3 left. **`corpus/refine/joined-elements`: 14 goals, the 11
true ones proved and the 3 false ones refuted.**

A join's elements (`append`'s, `pushLast`'s, every row of the element
table that makes elements of several containers or values) were the
disjunction of each side's formula, and a side's callbacks were dropped: an
array `map` made has no formula, so `append fixed (map (modBy 256) raw)`
knew nothing of half its elements. Folding the callbacks into the formula
when the join is made is not sound, for §WR31.1's reason: the callback's
binder would be one atom for every element read, and two elements read
would be one (`two`, refuted with `x = 0` and `x = 1`).

`ElementFact` gains `oneOf`, sets of containers and values an element is
one of. Where it is read (`readElement`, `owesElements`, `withDefault`'s
walk, through `walkMade`), each container's element is read for it in a
scope of its own, as §WR53 walks a payload, and what each read learned is
one side of a disjunction whose other sides are the values. `madeOf` makes
one only when a side carries callbacks or is itself one of others', so a
join of formulas is read as before and no other report moves.

**Left:** `Dict.update`'s values, its callback handed a `Maybe` of one of
the dictionary's values and answering one, which §WR57 builds.

## WR57 · `Dict.update`'s values, and four holes found on the way (2026-11-20)

What §WR56 left. **`corpus/refine/joined-elements` gains `Dict.update`'s
three, two proved and one refuted, and `payload-gaps` gains `rewrapped`,
proved where it was refuted.**

`Dict.update k f d`'s values are each one of `d`'s or the payload of what
`f` answers for a `Maybe` of one of them: a `oneOf` (§WR56) over `d` and a
container of `f`'s answers, whose element `f` makes (`Made.flatten`). Making
it prove meant four fixes, each a hole of its own:

- **A callback's binder that is a `Maybe` of an element** is given its
  container's elements (`madeElement`), as an `Int` binder is given one
  element's facts.
- **A partial application passed as a callback**, `Maybe.map f`, is
  `etaExpand`ed to `Maybe.map f m`, its arguments added to the application,
  where it had been `(Maybe.map f) m`, a call of one argument no row of the
  element table matched.
- **`withDefault` reads the tag**: the default where there is no payload,
  the payload where there is one. It had been "the default or the
  payload", which a `Nothing` merged out of a `when` leaves free: the
  merge's payload atom is defined only on the `Just` side. A fact reading a
  fresh value's tag is shown as `is Just` or `is not Just`, as a merged
  one's is; three recorded errors gain the condition, and `digitOrTen`'s
  counterexample becomes an empty array, which is the one that breaks it.
- **What binding a pattern learned leaves the branch** with the rest
  (`leaveBranch` counts the branch's facts from before the pattern is
  bound): `when m is Just v -> Just v` had lost `v`'s refinement, so
  `withDefault 0` of it was refuted with `v = -1`. A merged custom value
  whose payload is not one atom of its own takes its branches' elements, as
  a `oneOf` over them.

No other report moved.

## WR58 · A member by equality (2026-11-20)

What §WR47 left. **`corpus/refine/member-equal`: 13 goals, the 11 true
ones proved and the 2 false ones refuted.**

`Array.member x items` was an atom named by `x`'s text and `items`, so a
value equal to an element read was a different atom, and nothing related
the two: `if y == Array.getProven 0 items then keep y` was refuted. An
`Int`'s membership is now a call's atom, `b[member of items/i…]` of the
sum (`Identity`, `memberFormula`), so §WR7's `callLemmas` relate two of one
container: equal values are both members or neither. Another value's, a
record's, a custom value's or a type variable's, is its key as before, with
no arithmetic to compare. `memberParts` reads both back as they were shown,
so reports and `geng package diff` print `member y items` as before.

Filed under its value, every element read would bring its membership into
every cone about that value. An `Int`'s membership is filed instead under
its container (`membersOf`, an atom no problem keeps), so a goal or a
fact about one membership takes in the container's others, and only it;
reached, it opens to its value, as a call opens to its arguments.

`member-callbacks`' `nextOf`, `keep (x + 1)` for an `x` of `items`, now
also owes `x + 1` its range, refuted at `x = 2147483647`: the membership
reaches the sum, and a sum reached owes (D799). `packages/refine`'s suite
gains two tests that both atoms read back (223).

## WR59 · Two report fixes §WR21 left (2026-11-20)

- **A remainder's operand in parentheses** where its text has a space: a
  call, a measure, a product or another remainder, `divFloor 256
  (Bitwise.or … blue)` and `modBy (pow 2 k) a` where both were written
  without them (`remainderDisplay`). A sum shown already in its own
  parentheses is not given a second pair. `bits-between` and
  `exponent-value` move by that alone.
- **A refutation whose values give a call a result** the checker cannot
  check, a pure function's of the program or of `core` (`mix a`,
  `getProven 0 bytes`), now says so beside the values: "These values give
  `mix a`, `mix b` results I do not check the calls can answer, so they may
  be values the program cannot have." (`callNotes`). It stays refuted,
  since the values are what the checker has and usually are a real case;
  making it undecided, tried first, emptied eleven useful counterexamples. A
  bit operation is not named, since the bit-blaster reads it exactly
  (§WR26), nor a membership, which values agreeing on equal values always
  meet (§WR58), nor a `pow` whose value is its arguments' power wrapped to
  its type, computed from the model (`powHolds`).
- **A `pow` whose model value is not the power** is asked again knowing
  the power at that exponent, `e /= k || pow == b^k`, a fact of `pow`, for
  at most four rounds (`powAt`), as a product's values are pinned
  (TO19.4); the lemmas are recorded with the question, so the oracle's Z3
  reads what proved it. `power-range`'s `tensTooFar`, `10 ^ k >= 1` for `k`
  from 0 to 10 at `Int`, was refuted with `pow 10 k = 0` at `k = 10`; the
  power there is 1,410,065,408, and the goal, true at every `k` in range,
  is proved. Its `10 ^ k` still owes `Int`'s range and is refuted at `k =
  10`, as it should be.

## WR60 · A record alias's field's element written as a refined alias (2026-11-20)

What §WR32 left. **`corpus/refine/aliased-elements`: 7 goals, the 5 true
ones proved and the 2 false ones refuted.**

`type alias Screen = { width : Int, cells : Array Byte }`, `Byte` a refined
alias, was the plain `Array Int`: a cell read knew nothing and a screen
built of 257s was accepted. It is now the field element `cells : Array (b :
Int where 0 <= b && b < 256)` would be, named by the alias's own name for
its value (`b`) and with its predicate, an invariant of `Screen` (TO17):
owed where a record of the shape is built or updated, known wherever one is
met. The fork reads it in `aliasFieldElements` as a second kind of field
element, `FieldElementAliased`, the alias resolved while the record alias is
canonicalized (`elementAliasesPlain`, so the field's type is the plain
`Array Int` everywhere else). A field whose alias names another field's
alias as well is left as it was: the name would be the record's twice.

## WR61 · A signature's record's fields' elements (2026-11-20)

What §WR32 left, by Dgmk40. **`corpus/refine/field-elements`: 24 goals, the
20 true ones proved and the 4 false ones refuted.**

`firstCell : { width : Int, cells : Array (c : Int where 0 <= c && c <
256) } -> ...` was refused as a misplaced refinement. A record at a
signature's position whose field names its elements is now that position's
contract (TO6): asked of the record a caller gives (`firstCell { width = 1,
cells = [ 1, 300 ] }` is refuted, `c = 300`), known by the function of the
record it is given, and the same of a result. A field of a field
(`innerCell`), a `Dict`'s value (`sizeOf`), and a record that has a field's
own predicate (TO8, `cursorCell`) or a refined alias's field (`scaled`)
beside the named elements, are each read; both the record's predicate and
the elements are asked and known.

- **The path.** A name's path gains `StepField name` after its positional
  steps and before `StepElement` or `StepKey`: `[StepArg 0, StepField
  "cells", StepElement]`. The fork's `containerElement` builds it from a
  closed record with a field that names elements (`namesElement`),
  canonicalizing the record with the names off; `recordRefinement` reads
  such a field's type the same way, and `position` gathers the elements
  beside a record's own refinement (`recordElements`).
- **The wire.** `Named` gains field 8, `fields`, the field names in order
  (indexes into `strings`); `path` keeps the positional steps, and a
  decoder refuses fields with neither `element` nor `key`
  (`NamedFieldsWithoutSlot`). It is a pure addition, so the version stays 7
  (Dgmk26's field 6 was the same). `core.md`'s `Named` grammar says it.
- **The checker.** Where a name was matched on `[StepArg i, StepElement]`
  it is matched on its path with the field steps off (`slotPath`), and the
  value is walked through the fields (`slotThrough`, `throughFields`),
  each field read by the record type at that place: the argument's type
  from the signature, a call's argument's type, a result's from the
  signature's result. A record value the walk has no field for, or whose
  type is unknown, gives an unknown value, so the goal is undecided rather
  than passed. A callback's names keep their own paths, and a field step is
  not a callback's (`isCallbackPath`).
- **`geng package diff`** keys a name by its path (`pathKey`), a field step
  as `f` and its name, so a tightened field element is the change it is.
  `geng docs` writes the step as `field f`.

A variant's record (`type T = T { cells : Array (c : ...) }`) is §WR62.

## WR62 · A variant's record's fields' elements (2026-11-20)

What §WR32 left, by Dgmk40's other half. **`corpus/refine/variant-elements`:
18 goals, the 13 true ones proved and the 5 false ones refuted.**

`type Screen = Screen { width : Int, cells : Array (c : Int where 0 <= c &&
c < 256) }` names a field's elements in a variant's record. They are part
of the constructor's contract (TO13): asked where `Screen` is applied
(`Screen { width = 1, cells = [ 1, 300 ] }` is refuted, `c = 300`) and known
where a pattern matches it, whether the value matched is one the checker
built or one it knows nothing of. A field of a field, a `Dict`'s value, and
a record with a refined alias's field beside the named elements
(`Tally { count : Count, marks : Array (m : ...) }`, both asked and known)
are read as a signature's are (§WR61).

- **The fork.** `canonicalizeVariantArg` gathers a closed record's element
  names at `[Arg 0]` (`recordElements`), each read by its own predicate
  only, and the module carries them by constructor (`_ctorElements`, beside
  `_ctorRefinements`): numbered, typed (`constrainCtorElement`, the
  element's type variables flexible as a contract's are) and resolved as a
  contract is. Lowering gives each constructor its elements as `Named`s,
  the signature's form (`Expr.named`); `checkerReads` keeps a module whose
  constructors carry them, and what their predicates read.
- **The wire.** `Ctor` gains field 6, `elements`, each a `Named` at
  `[StepArg 0]` with its field steps (§WR61) and `element` or `key` set. A
  decoder refuses one not at its one argument's field
  (`CtorElementNotItsField`). A pure addition; the version stays 7.
- **The checker.** A constructor's contract is now its refinement, its
  elements and its argument's type (`CtorContract`). Where it is applied,
  each element is owed of the field's container (`owesElements` through
  `slotThrough`); where it is matched, each is known (`knowCtorContract`).

`geng package diff` compares signatures only, as before: a constructor's
contract, an alias's invariant and now these elements are not compared,
which `open-items.md` now registers.

## WR63 · A floored quotient by a value (2026-11-20)

What §WR38.4 left. **`corpus/refine/quotient-value`: 12 goals, the 9 true
ones proved and the 3 false ones refuted; the old checker proved one, by 0.**

`divFloor d n` by a divisor a value names had one fact, that `d` is not 0
or the quotient is. It now has what holds on each side of `d`'s sign
(`Atom.remainderLemmas`), as one `or` with nothing for the solver to choose
but the case: for `d` at least 1, the quotient is 0 where `0 <= n < d`, -1
where `-d <= n < 0`, from 1 to `n` where `n >= d`, and from `n` to -2 below
`-d`; for `d` at most -1, the same of `-n` by `-d`; and 0 by 0. Each is a
fact of the integers, and the problem stays linear. So
`BigInt.shiftRightBy k a` is 0 for `0 <= a < 2 ^ k`, and -1 for `-(2 ^ k)
<= a < 0`, which §WR38 left unshown.

The quotient is not `n / d`: `r + r <= n` at `d == 2` would need `2 * r`
against `d * r`, a product of two values. Its model then gives the quotient
a value `Basics` would not (`divFloor 2 6 = 4`), so a model's remainder or
quotient by a value is asked again knowing its value at those operands, as
a `pow`'s is (§WR59), and one still wrong after the rounds is named in the
refutation's caveat that the values may be ones the program cannot have.

- **`Test.Atom`**: the fact pins the quotient, 0 or -1, wherever the
  dividend is within one divisor of 0 on either side, and no other value in
  a box around it (the old fact pinned none); the soundness test against
  `Basics.divFloor` at every divisor from -6 to 6 holds as before. The suite
  is 224.

**Left:** a join's bound, `2 ^ (2 * k)`, which needs `hi * 2^k + lo <
2^k * 2^k` from `hi < 2^k`, a product bounded by a product, past what the
linear lemmas say of products. `//` by a value has no atom of its own and
stays a value as before.

## WR64 · The last reference cases (2026-11-20)

Three of the plan's reference cases were not yet cases of their own. **All
three now are, each as expected, with no change to the checker:**

- **`corpus/refine/progress`**, 6 goals: a counter whose `done` never passes
  its `total`, stepped with a restart and a tick, proved; the same step with
  the restart's new total allowed up to 16 refuted at `newTotal = 13`, a
  looser contract on an argument breaking a fact about the state.
- **`corpus/refine/lagging-copy`**, 3 goals: `idioms-probe`'s copy that lags
  its source by one update, proved, and `nextCopyWrong`, which looks at
  `changed` where `pending` decides, refuted.
- **`corpus/refine/bit-flags`**, 9 goals: only allowed flags passed on, a
  bitset's lowest set bit a single bit of the set, an attribute word's
  two-bit field read by a shift and a mask, and successive Gray codes one
  bit apart, all proved; `lowestWrong` refuted at `set = 0`.

**Left:** `nextCopyWrong`'s refutation shows the record's `Bool` field as
`m.pending = 1`, where it should say `True`.

## WR65 · A goal undecided in a larger problem (2026-11-21)

Bringing puritty's work from nene onto this checker left 19 open checks in
its checks list (`open-items.md`, "A goal decided alone is undecided in a
larger problem"): 18 in `Vt.Jpeg`, one in `Vt.Parse.printUnicode`. Three
gaps in the checker were behind them, each found from the questions it put
to its solver (`geng checks` now writes them where `GENG_REFINE_QUERIES`
says, as `build` does, and the questions a `Maybe.withDefault`'s fallback
asks are no longer dropped from them):

1. **The search ran past its budget on facts the proof does not need.**
   `64 * blockIndex`, `blockIndex` a `clamp 0 6250000` of an element of
   `Array.range 0 (bpl * f.mcusY * c.v - 1)`: the `clamp` settles it, but
   the cone takes in the range's end and its products' case splits, and
   the 1,024 Omega tests ran out. A question past the budget is now asked
   again (`nearer`): every fact that does not split, which the Omega test
   takes in one test, and of the `or`s only the nearest the goal, by the
   ring each is first reached in, the nearest 1, 2, 4 and so on, the
   nearest put where the search splits first. Fewer facts that prove a
   goal prove it under all of them; one refuted by fewer stays undecided.
   `printUnicode`'s fallback at line 379, 155 facts and 21 `or`s, is
   proved so; Z3 proves it from the nearest 7, and taking the facts whole
   by rings took in all 21 two rings out.
2. **A counterexample through products was never one of the integers.**
   The solver treats a product as a value of its own; its model had
   `f.mcusX * c.h = 1` with both factors 0. The retry that held each
   factor and product to the model's values contradicted itself where a
   factor is a product's value (`bpl = f.mcusX * c.h` in `bpl *
   f.mcusY`). It is now also asked with one factor of each product held to
   a small value (its model's, within -64 to 64, 1 for 0), so each product
   is linear and exact: the JPEG fallback that can run says so, with
   `coefs` empty and every factor 1, and `bigint-division`'s `x * y >= 0`
   for `x`, `y` in -100 to 100 is refuted at `x = -1, y = 1` where it was
   undecided.
3. **A product of products had no bound.** `(by * mcusX) * h` with each
   factor bounded: only the goal's own products were bounded, and the
   inner product, or a name defined as one, had none. The problem's other
   products are now bounded first, a pass at a time.

`corpus/refine/checks/products-in-context` holds the first two.

**puritty** states the bounds its JPEG decoder already keeps, which the
first two gaps had hidden behind "could not decide": a component's
sampling factors 1 to 4 and a frame's sizes as `frameOf` tests them (a
`Component` and a `Frame` invariant), a block's place through `blockBase`'s
clamps, a scan's segment count and a band's base clamped, and a run length
masked to the 4 bits a symbol byte gives it. Its checks list then has
nothing open, and `TmuxMode.listKey`'s entry is gone from its baseline
(the fallback is proved never to run).

**Left:** the second item registered with it, a sum the cone reaches owing
its range though the proof does not use it, stays as the rule is, by
Gilbert's choice (2026-11-21).

## WR66 · The code review's first fixes (2026-11-21)

`docs/review-2026-11-21.md` found sixteen critical holes; its §10 puts the
small ones first. Five are the checker's and are fixed here, each with a
case that was "proved" or unchecked before and is refused now:

1. **R1, two bases' powers.** `powLemmas` related any two `^` atoms of one
   type by their exponents, so `3 ^ k` and `2 ^ k` were each at least the
   other and `(3 ^ k) - (2 ^ k) == 0` was proved. A pair is now related only
   at one base. `corpus/refine/power-bases`: `differ` and `notAbove`
   refuted, `oneBase` (one base, one apart) proved.
2. **R6, `divFloor (-1)` at the least value.** §WR4's table says a literal
   divisor gives `n == k*q + r`, which over the integers makes
   `divFloor (-1) n` equal `-n`. At a signed type's least value the code's
   negation wraps and answers that value; held within `Int`, the lemma made
   `n /= minInt` a fact everywhere the atom was, and a contradiction proved
   anything (`Array.getProven (q + 7) a` beneath `n < -2147483647`). Now, by
   a literal `-1` and by a value that is `-1`, the least value is its own
   quotient, at the atom's own width: `corpus/refine/least-by-minus-one`,
   four refuted at `Int` and `Int8`, the negation above the least value
   proved. `remainderLemmas` is also total by a literal: by `0` it says the
   quotient is 0 and the remainder the dividend, as `Basics` computes, where
   it said `False`, and a truncating remainder by a negative literal is
   bounded by the divisor's size. `Test.Atom` holds each against `Basics` at
   `Int`, `Int8` and `Int16` (231 tests, 224 before; the seven fail on the
   old lemmas).
3. **R9, constants at other widths.** A constant sum was folded if it was
   within `Int`, at every type: `200 + 100 : UInt8` was 300 and owed
   nothing. It is folded only within its own type, and otherwise a sum that
   owes its range: `corpus/refine/widths`' `overByte`, `allOnes`
   (`0 - 1 : UInt32`) and `pastInt8` are each `ARITHMETIC MAY WRAP`.
4. **R3, a module refined only on an alias field's elements.** The binary's
   rule for which modules owe a check (`Generate.owing`) and what the
   checker reads (`checkerReads`) looked at a record alias's invariant and
   not at its field's elements (§WR32), which the checker asks where a
   record is built and assumes where one is read. A module that built such a
   record and owed nothing else was never walked, and the module reading it
   trusted it. Both now read either (`holdsInvariant`), and an element's
   predicate is kept with an invariant's: `corpus/refine/alias-elements-alone`'s
   `Screen.build` is refuted with `c = -1`. The rule is still written twice,
   in the binary and in the checker (review R14, §8.2), which is how it
   drifted.
5. **R13, `GENG_BOOTSTRAP`.** Dnene64's flag built any project unchecked,
   by refinement and by ownership, and said nothing. It is honored now only
   when its value is the directory the running binary is in and the build
   is run from there, as `build_front_end.sh` runs it, and then a line on
   stderr says `UNCHECKED BUILD`. `refine.py`'s `bootstrap` step builds
   `power-bases` with it set to `1` and to the fork's directory and holds it
   refused both times.

The counterexample `differ` shows, `pow 2 k = 82, pow 3 k = 81` at `k = 9`,
is not a value the program can have, and the error says so ("results I do
not check the calls can answer"); the verdict is right. A power's value at
an exponent the problem does not name is not known exactly, so the model
is free there.

## WR67 · The code review's second fixes (2026-11-21)

Four more of `docs/review-2026-11-21.md`'s critical findings are the
checker's (§10 step 2), each with a case that was proved and is refused now:

1. **R2, a signature's names beside values of the same name.**
   `constrainRefinements` bound a signature's names under their own names,
   and in the solver an outer binding of the name is found first: beside a
   top-level `n : UInt8`, `(n : Int where Bitwise.complement n > 0)` was
   typed, and its instance chosen, at `UInt8`, and `f 1000` was proved. A
   `let` signature naming an enclosing argument of another type was a
   spurious TYPE MISMATCH. Each name is now bound under `$sig$<name>` and
   each predicate renamed to read it, as a contract's and an element's are
   (`$refined`). `corpus/refine/signature-name-beside-value`: `callF` and
   `g` refuted, `callPositive` (a name beside a `String`) proved.
2. **R5, a callback's callback.** `callbackLambda` bound a lambda's binders
   fresh, so a binder the callee hands a function for, whose own arguments
   the callback's signature refines, was an unknown function and nothing was
   asked where the lambda called it; the callee assumed it. Such a binder is
   now a function with those refinements, as `refined` binds a refined
   function's callback. `corpus/refine/nested-callbacks`: a lambda in range
   proved, one out of range refuted, three levels deep likewise, and a named
   function, eta-expanded, refused as "not checked" (D829), its binder shown
   as "the function `h` hands its callback" where the expansion's `$eta0` was.
3. **R7, a quotient of exact arithmetic.** A predicate's arithmetic is
   exact (D809), so `(x * y) // 1` divides a product that may be past `Int`;
   `atomBounds` held the quotient's atom to `Int`, and the remainder lemma
   then held the product there, so `x * y` in the body was proved to stay
   within `Int`. A remainder or quotient atom is held to its type only when
   its dividend is one value of the program (`heldToType`: a constant, or a
   single atom that is itself held); otherwise its lemmas bound it from its
   dividend. `corpus/refine/exact-quotient`: `product` and `total` owe their
   range and are refused; `halved`, a quotient of a value, is proved as
   before. `Blast`'s fallback of 32 bits for an atom it cannot type (R19b)
   is not changed and is still open.
4. **R8, a `Bitwise` call with two meanings.** By a constant count `Bits`
   read a shift over the unbounded integer, `shiftRightBy 1 (x + y)` as
   `divFloor 2 (x + y)`; by a count that is a value, `Blast` takes the
   operand's low bits. An operand of `complement`, `and`, `or`, `xor` and
   the shifts (not a shift's count) is now wrapped to its type first, as the
   machine holds it, unless its range, from its atoms' types, is already
   within the type (`fitsIn`): `-set - 1` of an `Int` is, `x + y` is not.
   `corpus/refine/bits-exact-operand`: `g`'s call refuted with
   `x = y = 2147483647`; inside `f`, `x + y` is now proved to stay within
   `Int` from `y`'s refinement, which is true: an arithmetic shift of a
   negative is negative at any count. `bit-flags`' counterexample is
   unchanged because of `fitsIn`; without it the wrap showed through.

The refine gate holds 98 cases.

## WR68 · An atom is one value: the review's high findings R10 to R12 (2026-11-22)

Three of `docs/review-2026-11-21.md`'s high findings (§10 step 5), each a
place where one atom stood for two values. `corpus/refine/atom-identity`
holds a case of each that was proved and is refused now, beside one that is
still proved.

1. **R10, a user measure's atom read as a `core` measure's.** `isMeasure`
   was "the name holds a space", and a user `@measure`'s atom,
   `u:<measure>@<its argument's keys>`, holds one whenever an argument's
   key does: `depth (Square (Array.length a))` was held at least 0, as
   `Array.length v3` is, and with `depth`'s own definition (−4) the facts
   were contradictory and anything was proved. A user measure's atom now
   escapes its keys (`userMeasureKey`, `Atom.escapeAtom` and `^`), so it
   holds no space and does not take an argument's width as its own; its
   width is its result type's. `isMeasure` reads exactly `measureKey`'s
   shape, two words, so a membership's atom (`member v4 of v3`) is no
   longer held at least 0 either. `deepSquare` refuted with `depth s = -4`;
   `measures`' `wrongCount`, refuted before without values, now shows
   `corners s = 0`, with its user measure's atom named the new way (why
   the old name gave no values was not looked into).
   §8.1's whole change, one `Atom.classify`, is not done.
2. **R11, an update keeping its base's key.** `{ b | off = 5 }` had `b`'s
   key with `off` known, and a key is an identity: a measure's atom is
   keyed by its argument's keys, so `offOf { b | off = 5 }` and
   `offOf { b | off = 7 }` were one unknown, and `Array.member x items` was
   proved of `{ x | n = 0 }`. A `Record` now has `from` beside `key`: the
   key is which value it is, and `from` is where a field nothing wrote is
   read, `from.field`. A literal's `from` is its key; an update's key is
   fresh, shown as written (`{ b | off = 5 }`), and its `from` is its
   base's, so an unwritten field is the base's field, one atom. One key is
   then one value wherever a key is read as an identity (`assumed`,
   membership, measures, `valueKeys`), not by convention at each.
   Copying the unwritten fields, the review's first suggestion, was tried
   and is wrong where the update's type does not list them: puritty's
   `TmuxMode` updates `State` in a `let` function generalized over the
   record's other fields, and copying by that type lost `ids` and `panes`,
   so `State`'s invariant was refuted at five updates that keep it.
   `updates` refuted with `five = 5`, the update by 7 proved; `padKept`, an
   unwritten field read through the update, proved; `moveTo`, puritty's
   shape, proved; `anyOf`'s `keep { x | n = 0 }` refuted, `keep x` proved.
3. **R12, `Array.initialize`'s promise of a wrapped sum.** The kernel hands
   the callback `offset + index` in wrapping `Int`, and
   `Array.Transient.generate`, a primitive whose signature is trusted
   (D847), promised `offset <= i && i < offset + n` exactly, as did
   `initialize` and the element table (Dnene65):
   `Array.initialize 3 2147483646 (\i -> big i)` was proved and handed
   `big` −2147483648. The promise is now weakened to what is true:
   `2147483647 - n < offset - 1 || (offset <= i && i < offset + n)`, the
   ends only when the last index is an `Int`, and the table's index fact is
   the same disjunction, but where the low end is a constant of at most 1
   (`indexedMap`'s 0, an `offset` of 0 or 1), whose last index is at most
   the count, an `Int`: there the disjunct can never hold, and a message
   would only show it. An `offset` of 0 rules the first out, so every index
   from 0 is known as before. Requiring `offset - 1 <= 2147483647 - n`
   of every call, the review's first suggestion, was tried: it refused
   puritty's `Window.decode`, whose `offset` is a position in the bytes and
   whose callback asks nothing of its index, and, since a requirement
   reaches the arithmetic in `n`, `Os.Path.plain`'s `2 * count - 1`; a call
   owes nothing for a promise its callback does not use. `wrapped` and
   `wrappedElements` refused, `fromZero` and `fromZeroElements` proved.
   Every other trusted signature (50 in `core` with a refinement) was read
   for a `+` or `-` in a promise: the rest are lengths,
   `Array.Transient.length t + n`, `to - from`, which the program's values
   cannot wrap, since a length is what the array has; none other promises
   an `Int` the kernel computes.

The refine gate holds 100 cases.

## WR69 · Chained bit operations: the review's RP1, a stopgap (2026-11-23)

An atom is named by its operands (§WR4), and `Bits.read` answers a bit
operation by a constant as a sum of two floored atoms per run of the mask,
each naming the whole of its operand. A second operation's atoms name the
first's sum, so the names, and the work over them, grew by the runs of each
mask in turn. A 32-bit reversal's steps, each masked by `0x55555555`,
`0x33333333`, `0x0F0F0F0F`, `0x00FF00FF`, then `Bitwise.and s 7` to index an
array of 8:

| steps | before | after |
|---|---|---|
| 2 | 2.38 s, 376 MB | 1.86 s, 298 MB |
| 3 | 7.14 s, 1.45 GB | 0.85 s, 266 MB |
| 4 | out of memory after 31 s, 2.4 GB | 0.84 s, 252 MB |

(`make` of the one module, wall time and peak resident memory, `/usr/bin/time`.)

Now a `Bits.read` answer of more than one atom is bound to a fresh atom,
`freshIntKey`, defined equal to it (`define`, as a `case`'s value is), so the
next operation's atoms name that one atom. Nothing is lost to the solver,
which has the definition. §8.1's interning, one name per value, is the
review's real fix and is not done; this is its stopgap, at the one place
`Bits.read`'s sums enter a value.

`corpus/refine/bits-chained` holds four steps in one function and five
through a call, both proved. The same shape refuted still runs out of
memory, before and after, at one step as at four:
`Bitwise.and (Bitwise.shiftLeftBy 1 (Bitwise.and x m)) 15` against an array
of 8 is refuted in 0.95 s at `m = 5` and 2.75 s at `0x15`, and runs out of
memory at `0x55`. `GENG_REFINE_PROFILE` at `0x15` counts one Omega test for
the refuted goal and no bit-blasting: each run is two floored atoms, and a
satisfiable question's inexact eliminations over them splinter, the review's
RP4.

The refine gate holds 101 cases.

## WR70 · A refuted model made small with one solver: the review's RP2 (2026-11-23)

A model the bit-blaster finds is made small before an error shows it (§WR26):
each plain atom in turn held to 0, else 1, else −1, with the values held
before it. Each try encoded the whole graph again and solved from nothing,
up to three times an atom. `bench/review-2026-11-21/bits/h4`, sixty
constraints of `xor` and `shiftLeftBy` between values, 62 plain atoms, 64,387
nodes and 188,104 clauses: 31.4 s here (the review measured 33.0 s), of
which the first solve is under a second.

Measured on the way, each on `h4` (`node`, wall time):

| change | time |
|---|---|
| none | 31.4 s |
| encoded once, a value the last model gives read and not asked | 30.5 s |
| and the solver started at the last model's values | 13.5 s |
| a run of atoms held to 0 at once instead (a solver each question) | 16.7 s |
| a run at once, every question asked of one solver | 5.6 s |

Asking the solver costs two ways. A question with a model sets every one of
the 64,387 variables, 15,000 to 20,000 decisions each time; one with none is
contradicted by a held bit at once, no decision made, but a solver made for
it read and indexed every clause first. Holding a run of atoms to 0 at once,
and splitting the run in two only where it cannot be, makes 30 questions
with a model where there were 36, and 113 with none; one solver read once
makes the 113 nearly free.

So `Geng.Sat` has a `Solver`: `start` reads the clauses, and `solveUnder`
asks under assumptions, literals true for that question alone, decided
first each at a level of its own as MiniSat takes them; one already false
answers `Unsatisfiable` for that question, and a conflict with no decision
under it answers it for every question after. The learnt clauses,
activities and saved phases stay from one question to the next. `solve` is
`start` and one question with none, the same search as before. The suite's
six new tests ask each of 500 random problems four times under random
literals against brute force, with and without learnt clauses deleted every
few conflicts; turning off the check of an assumption already false fails
three of them. 28 tests, from 22.

The values are the ones before, where they are made small: each atom's is
the first of 0, 1, −1 there is a model for with those before it held, and a
run can be 0 at once exactly when each of its atoms can in turn. An atom that
can be none keeps what the last model gave, which was and is any model's;
on `h4` 21 such atoms differ, the other 41 are the same. No case's report or
errors changed. The review's third suggestion, to make small only the atoms
an error shows, was not needed.

## WR71 · A `let`'s function walked at each call, up to a bound: the review's RP3 (2026-11-23)

Dnene56 walks a `let`'s function with no signature at each call, with that
call's arguments, so a helper proves at the call what its caller's test
gives. A helper that calls another walks it at each of its calls, so helpers
each calling the last twice walk the first 2^d times: the review's
`walk/perf11`, eleven of them, took 8.0 s, and each level doubled it.

A helper is now walked at each call only while one call of it walks at most
32 bodies, its own and those of the helpers it calls (`inlineLimit`). Its
count (`Inline.walks`) is 1 and, for each call in its body of a helper walked
at each call, that helper's count, the helpers a `let` inside it binds
counted the same way (`walksIn`): a bound, since every call is counted as
made whichever branch it is in. Past 32 it is walked once, as a helper passed
as a value is, its parameters knowing nothing of the caller's; the helpers it
calls are still walked at its calls, and one that calls it counts it as a
call of a value, so the count starts again past it. The count saturates at 33, so it cannot
wrap. A top-level helper (§WR8) calls none of its module's functions and
counts 1.

| `walk/perf11` | before | after |
|---|---|---|
| build | 8.0 s, 363 MB | 1.9 s, 287 MB |
| report lines | 67 | 16 |

The report is shorter because its range goals are owed only when a goal's
problem reaches their sums, and `h5`, past the bound and walked once, now
stands between `h6`…`h11` and the read: their subtractions reach no goal.
`h0`'s read is proved, and `h1`'s `k - 1` is still refuted, so a strict
build still refuses the program, as it did. A helper past the bound that
needed its caller's facts would now not be proved there. That is the cost
of the bound, and a refined signature on it says what it needs, as for a
helper passed as a value. `corpus/refine/inline-bound` holds twelve helpers
over a read guarded in the first, whose read proves, and a helper within the
bound whose read proves by its caller's test.

The `scaling` gate has `source/let-helpers`, N helpers in one `let` each
calling the last twice, judged on the front end's instructions as
`source/local-functions` is (`m4-own.md` §OW42). Above an empty program it
is 2.7, 9.7 and 57.5 billion instructions at 64, 256 and 1,024 helpers, and
816 billion at 4,096: linear in depth, and quadratic in how many helpers one
`let` has. That part was there before and was not separated. A likely cause
is `callInline` copying the locals around a helper's definition into the
caller's at every call. The row expects it quadratic.

The refine gate holds 102 cases.

## WR72 · One Omega test's work held to a budget: the review's RP4 (2026-11-23)

The Omega test's one budget was `splinterBudget`: 4,096 splinters for one
lower bound at one elimination. Nothing held their product, though each
splinter is a problem that splinters again, and nothing held Fourier–Motzkin's
combinations at all. §WR69's refuted mask,
`Bitwise.and (Bitwise.shiftLeftBy 1 (Bitwise.and x 0x55)) 15` against an
array of 8, ran out of the checker's memory in one test.

Now a test has `stepBudget` of work. Each step, an equality solved or a
variable eliminated, costs the forms the problem holds then. A shadow costs
the combinations it would make, paid before they are made. The work left
goes with the answer through each recursion (`Run`), and a test past it
answers `Unknown`. The budget is 1,000,000 plus 16 times the problem's forms
times its variables. Eliminating every variable exactly costs about that,
and a flat budget held an easy problem as tight as a hard one:

| budget | changed |
|---|---|
| 10,000 flat | `chain-let` undecided; three goals of puritty's undecided |
| 100,000 flat | `chain-let` undecided (a `let` of 400 names) |
| 10,000 + 16 × forms × variables | nothing: refine, oracle, puritty's report |
| 1,000,000 + 16 × forms × variables | nothing, as kept |

The floor kept is a hundred times the one that changed nothing.

| `make` of the one module | before | after |
|---|---|---|
| mask `0x55`, undecided | out of memory after 20.2 s, 2.38 GB | 2.39 s, 644 MB |
| mask `0x15`, refuted | | 0.47 s, 229 MB |

An `Unknown` now says why: `Omega.Cause` is `Splits`, `Splinters`, `Steps`,
`Conflicts` or `Unbounded`. Those are `Formula`'s tests, the splinters, this
budget, the bit-blaster's conflicts, and a value of no fixed width the blaster
cannot take. `F.Undecided` carries it to the goal, and `nearer`, which asks
again of fewer facts, keeps the whole question's. Every undecided goal's
error said that the facts need more cases than the checker tries for one
goal (1,024), whichever limit it was. Only `Splits` still says that. The
others say "I cannot decide it:" and which limit, and what can settle it, as
`docs/user/refinements.md` now shows.

A shadow that spends the budget answers `Unknown Steps` at once. The first
build went on to the grey shadow with no work left, whose splinter count was
checked first, and the error named the splinters.

`corpus/refine/omega-budget` holds the two masks: `0x15` refuted with its
values, `0x55` undecided with the step budget's words. The refine gate holds
103 cases.

## WR73 · A memo of questions, measured on puritty and not built: the review's RP5 (2026-11-23)

The review counted a quarter to a third of `corpus/refine/loops`'s
questions as exact repeats, most from Houdini's rounds, and asked for a
measurement on a puritty-sized build before a cache. On puritty's `app`
build (47 modules, 76 s wall), `GENG_REFINE_QUERIES` recorded 26,692
questions. Taken as their text before the model, 16,068 are distinct and
10,624 (39.8%) are repeats, 9,829 of them inside the definition that asked
them first.

They are the cheap ones. `node --cpu-prof` puts the refinement worker at
56.9 s, from 18.6 s into the build to its end, so it is the critical path:
the main thread is idle and the ownership worker takes 15.6 s beside it.
Of the 56.9 s, `Formula.validCounted` holds 11.5 s and `Blast.satisfiable`
13.3 s. `bench/refine/replay`'s port of the solver timed each question:
46.9 s in all, and 4.9 s (10.4%) on the repeats. The port has no
bit-blaster, and its verdict differs from the recording on 48 questions.
Of the 1,103 questions
that name bits, 521 are repeats. The blaster's clauses are counted by
definition and not by question, so its share is bounded by each
definition's clauses times its share of repeats: about 26% of them, most
from `Vt.Inflate.decodeLen`.

| solver | time in the worker | repeats' share | at most saved |
|---|---|---|---|
| Omega (`validCounted`) | 11.5 s | 10.4% of the port's time | 1.2 s |
| bit-blaster | 13.3 s | about 26% of clauses, by definition | 3.4 s |

### Dnene70 · No memo of the checker's questions yet

At most 4.6 s of a 76 s build, 6%, before the cost of keying each of
26,692 questions by its formulas, and a key is as long as the question.
That is not worth a cache's state threaded through the walk, by the rule
that a small saving does not buy one. The design, if a larger build makes
it worth it: a dictionary in `State` from a question's text (hypotheses
and goal, after `F.normal`) to its verdict and tests. A blasted question
would be keyed separately, as the blaster asks a different question. The
register holds it (`open-items.md`, "A memo of the refinement checker's
questions").

## WR74 · A site's facts indexed once a round, and the rest of RP6 measured (2026-11-23)

The review read three repeated costs off the code: the cone of a goal
rescanning every hypothesis each round, `Omega.tighten` building a string
key per inequality per step, and `termCases` translating subterms again.
Profiled on puritty's `app` build with `node --cpu-prof`, before any
change:

| function | inclusive time in the 56.9 s worker |
|---|---|
| `Loops.infer` (Houdini's rounds) | 32.9 s |
| `Goals.coneIndex` | 11.7 s |
| `Omega.tighten` | 4.4 to 5.0 s |
| `termCases` | 0.1 s |

`coneIndex` was most of it, and nearly all of that from `Loops.infer`:
each candidate invariant at each site asked `gather`, which indexed the
site's facts again for every goal, though they are the same for every
candidate in a round. `Goals` now exposes `coneIndex` and `gatherFrom`,
and `infer` indexes each site's facts once a round (`sitesIndexed`) and
asks each candidate and each range of the index it built.

| | before | after |
|---|---|---|
| `Goals.coneIndex` | 11.7 s | 3.0 s |
| `Loops.infer` | 32.9 s | 23.7 s |
| the refinement worker | 56.9 s | 48.8 s |
| puritty's build, profiled | 76.2 s | 68.4 s |

The report is the same, line for line (4,515 lines), and the gates pass
(18/18).

`Omega.tighten`'s time is spread over its `Dict`'s operations and the
comparisons of their string keys, with no one site to remove. Shorter
variable names in each test, tried, moved `Omega.satisfiable` from 9.5 s
to 9.9 s, and were taken back. Much of a string key's cost is not the
checker's: the JavaScript backend's `_Str_cmp` tests both strings for
surrogates with a regular expression at every comparison that is not
of equal strings, 2.3 s of self time in this
worker, and every `Dict` with `String` keys pays it; the register holds
it (`open-items.md`, "The JavaScript backend's string comparison tests for
surrogates at each call"). `termCases`, at 0.1 s, is left as it is.

## WR75 · An atom's kind read by one function, and every name made beside it: §8.1's first step (2026-11-23)

The review's §8.1 found an atom's kind recovered from its name by string
tests in five modules, with two escaping schemes, and R10 was one kind's
name read as another's. Its first step is done; interning, an atom as an
id with its parts in a table, is not.

`Atom.classify` reads a name (its `^Type` taken off) as one of fifteen
kinds: `Remainder`, `IntCall`, `BoolCall`, `IntMembership`, `Membership`,
`MembersOf`, `Product`, `Sum`, `BoolValue`, `Branch`, `Tag`, `Measure`,
`UserMeasure`, `Element` and `Value`. Each kind's constructor is in
`Atom.geng` beside its test: `remainderKey`, `callKey`, `intMemberKey`,
`memberKey`, `membersOf`, `productKey`, `sumKey`, `valueKey`, `boolKey`,
`branchKey`, `tagKey`, `measureKey`, `userMeasureName` and `elementKey`,
and `isSum`, `isProduct`, `isTag`, `isMeasure`, `isMembersOf`,
`isRemainder` and `isBool` ask `classify`. `Terms`, `Goals`, `Blast` and
`Bits` read no prefix of their own. `freshKeyAs` takes a constructor in
place of a prefix, and `intArgument`, written four times, is written once.

One escaping scheme. A product's factors were written with `~` for a
space and `!` for a dot, and nothing else, so a product of a product
(`p[p[a*b]*c]`) split on its inner `*` and had no factors; a user
measure's arguments were escaped with `escapeAtom` and `^` besides. Both
now use `escapeAtom`, which also takes `^`, `,` and `@`, so a typed atom
inside a remainder or a call no longer puts a `^` in its outer name and
`Width.ofAtom` reads the outer type alone. `callParts` gives its function
unescaped, and its callers no longer unescape it.

A `Sum`, `BoolValue` or `Branch` is its letter and a number and nothing
else: `isSum` had answered `True` for any name starting with `s`.

`packages/refine/tests`' `Test.Atom` holds each constructor's name, of
any atoms inside it, to its own kind, and each that has parts to reading
them back, a product of a product among them: 262 tests, 18 new. Atom
names have changed, so a question's atoms sort differently; on puritty,
the report is the same line for line (4,515 lines), and the refine,
oracle and own gates pass.

## WR76 · Constant arithmetic at every width, held to the compiled program: the review's §8.4 (2026-11-23)

The review asked for a differential test of the checker's folding of
constants at every width against the compiled functions, as R9 found
`200 + 100 : UInt8` folded to 300. `harness/fold_widths.py` writes
`corpus/refine/fold-widths`: 984 functions, one for each of `+`, `-`,
`*`, `//`, `divFloor`, `remainderBy`, `modBy` and `negate` on constants
at each of the eight fixed-width types, the type's ends, -1, 0 and 1 as
operands, each promising the value the operation gives at its type,
wrapped. `main` writes every value. `harness/refine.py` now runs a case
with an `output.txt` and holds its output to it, and the script writes
that file from Python's arithmetic, so the compiled functions and the
script agree on all 984 (on node, which the refine gate builds for).

`--check` holds the report to the rule R9 broke: where the exact value is
within the type the promise is proved and nothing in the function is
refused, and where it is not the arithmetic is refused. A division past
its type, the minimum by -1, is the exception: `Basics` defines it to
wrap, it owes nothing, and its promise is proved.

The first run found 72 functions breaking it, all `//` on two constants:
the checker folded a quotient by a positive constant only when the
dividend was a value (`divide`), and left any other quotient unknown,
true but unproved. `divFloor`, `remainderBy` and `modBy` were folded by
their lemmas, at their type (`divFloor -1 -128 : Int8` is -128, and a
promise of 5 for it is refuted). `//` of two constants is now folded as
`Basics` computes it at the type (`constantQuotient`): truncating, 0 by 0,
and wrapped. All 984 keep the rule: 864 within their type, 120 past it.
The quotient of a value by a negative constant is still unknown.

## WR77 · Every trusted contract in `core` called at its ends, on each backend: the review's §8.4 (2026-11-23)

The review asked for a test of each refined `@prim` and `@externPure`
signature in `core`, which the checker takes without proof, at the edges
of what it asks, on each backend. There are 50 such signatures in 15
modules (five primitives are copied into several: `primNewOrCrash`,
`primSetBytes`, `primToBytes`, `primGetU8`, `primSlice`).
`vendor/gren-lang/core/tests/src/Test/Contracts.geng` holds each of them
to its promise, through the public function that reaches it, since
`Array.Transient` and `Bytes.Transient` are not exposed: `Array.get`,
`range`, `flatten`, `set`, `slice`, `append`, `insert`, `removeMany`,
`initialize` (past `Int`'s end too, where R12 weakened the promise);
`Array.Builder`'s `fromArray`, `toArray`, `pushUtf8` at each UTF-8
length's ends and past them, `spanMasked` and `appendNarrowed` from the
start, at the end, past it and backwards, `setMany`, `append`, `slice`,
`pushLast`, and the transient's `set`, `get`, `fill`, `copyWithin`,
`rotate` and `appendSlice`; `Bytes`' `flatten`, `spanWithin`, `get`,
`fromCodePoints`, `slice` and `toHexString`; `Bytes.Owned`'s `get`,
`appendTo`, `takeFirst` and `toBytes`; `Bytes.Builder`, `Encode` and
`Decode`; and `String.split` and the index functions past a surrogate
pair (`primOffsetToIndex`). A promise that bounds an answer rather than
giving it (`spanMasked`'s, `spanWithin`'s) is checked as the bound, and
at one input as the value.

33 cases, all of which hold on node, BEAM and native, as `core`'s suite
runs on all three (`harness/suites.py`'s `core`, `core-beam`,
`core-native`; 1021 tests before, 1054 now). The test is written by hand,
not generated: a new refined primitive needs a case added, which the
suite does not enforce.

## WR78 · One table of what `core`'s functions do with elements, held to their signatures: the review's R21 (2026-11-23)

Three hand-written tables said what `core`'s functions do with elements,
each by argument position: `Walk.elementTable` (what the elements of a
call's answer are), `Elements.handedOf` (what a callback is handed, Dgmk33)
and `Calls.foldAsLoop` (which folds are walked as loops, Dnene57). The
review found them right for the fifteen functions it read, and nothing to
stop a reordered argument in `core`, or a new function whose name matched
one of their lists, from becoming a false fact.

`Check/Table.geng` is the one table now: 121 rows, one a function and
argument count, each naming the role of each argument and of the result
(`Container`, `Callback`, `Value`), and any of an `Effect` (19 kinds,
`Gives` to `DictUpdated`, each naming arguments by position), the
`Handed` callback and its binders, and a `Fold`. The three read their part
of the row (`Table.find`); the bodies of `elementTable`'s cases are as
they were, selected by the effect. The name lists (`slice`, `takeFirst`
and the rest kept some of their last argument's elements at any count)
are a row each at the function's own count, so a call with fewer arguments
than the function takes, which answered nothing an element could be known
of, finds no row.

Two checks hold it:

- `Check.elementTableMisused`, held empty by the refine suite's
  `Test.Table`: every position an effect, callback or fold names is one of
  the row's arguments, in the role the row gives it, and no function has
  two rows. Making `Array.get`'s `MaybeGives 1` a `MaybeGives 0` fails it.
- `harness/element_table.py`, the refine gate's `element-table` step: each
  row's function is read from `core`'s source, its type split at the
  top-level arrows with refinement binders and `where` dropped, and each
  argument and the result given a role (a function type, a container type
  by its head, any other). Swapping `Array.get`'s two roles, making
  `indexedMap`'s callback a value, or misspelling `Set.toggle` fails it,
  each with the signature.

All 121 rows agree with `core`, and the checker reads them as it read the
three: the refine gate's reports and puritty's refine report (4515 lines)
are unchanged.

## WR79 · Fail closed: hand-off variables scrubbed, an unasked requirement not checked, the unchecked switch said (review §8.6, 2026-11-23)

review-2026-11-21 §8.6 asks that an unknown case answer "not safe". Four
of its five parts were findings fixed before this (O3, O4, R5, R13); this
is the rest.

**The hand-off variables.** The CLI tells the binary which run of a check
it is in, and where the other run's answer is, in seven variables:
`GENG_REFINE_STAGE`, `_HOLD`, `_CHECKED`, `_VERDICTS`, `GENG_OWN_STAGE`,
`_FACTS` and `_CHECKER`. The binary read them from the environment it
inherited, so one left in a shell was read as an answer. Measured before the
fix, with `GENG_REFINE_VERDICTS` (an empty file), `GENG_REFINE_CHECKED`,
`GENG_REFINE_HOLD` and `GENG_OWN_FACTS` set: `geng package validate` on
`semver/major` did not finish in 600 seconds, its first run holding for a
verdict nothing would send. `Main.startBackend` now hands each of the seven
the caller does not set to the binary empty (`handOffVariables`), which
every read of them takes as unset. The refine gate's
`semver/leftover-handoffs` runs `semver/major`'s `package diff`, `bump` and
`validate` with those four set, and holds them to the case's own answers.

**A requirement at a place the walk does not ask.** `callRefined` asked a
call's requirements on the argument itself, on an argument's elements or
keys, and (through `callbackLambda`) on a callback; a requiring predicate
anywhere else fell to `_ -> acc` and was dropped (R20). `Elements.askedAt`
now names where each path is asked (`AskedArgument`, `AskedElements i`,
`AskedByCallback`, `Unasked`), the walk dispatches on it, and an `Unasked`
requirement is `notChecked`, "the checker does not ask a requirement at this
place in the signature". The front end refuses a refinement at those places
today (a record argument's field is `MISPLACED REFINEMENT`, Dnene15), so no
program reaches the arm; the refine suite's `Test.Asked` holds nine paths to
their answers, three of them unasked, through `Check.requirementAskedAt`.
The refine gate's reports and puritty's refine report are unchanged.

R20's other sites are not requirements a call asks. The definition's
own (`facts`, `measuredEntry`, `elementEntry`, `memberEntry`) and
`callbackLambda`'s binders are refinements *assumed*, and one dropped there
is a fact the body is not given, which can refuse a program and not pass
one. What a lambda passed for a callback owes is its result, read by
`resultTail` at a result path or a result's element or key; a nested
callback's requirements are asked through the `VFunction` R5 binds. A
requirement on a callback's result at any other path (a field of it, which
the front end also refuses) is still dropped there: `resultTail` is the
place to hold it to `askedAt`'s rule when the front end relaxes.

**The unchecked switch says so.** `GENG_UNCHECKED_REFINEMENTS` let a build
through without a word. The binary now writes a line on stderr wherever it
does: `UNCHECKED REFINEMENTS: ...` after the CLI's check, when a goal it did
not prove has not stopped the build, and `UNCHECKED BUILD: ...` when no
checker ran at all, as `GENG_BOOTSTRAP`'s line does (R13).

**`GENG_INPLACE_ROUNDS` is gone** (P9). It stopped `InPlace`'s fixed point
after a given number of rounds and emitted code from the facts so far,
which is unsound; it was written to diagnose D988 and no document named it
since. A diagnosis that wants it again edits `fixFacts`.

## WR80 · The oracle holds the product bounds' questions, and a product of products has a case (review §8.7, 2026-11-24)

review-2026-11-21 §8.7 found that the oracle gate did not see the questions
`boundsWith` asks to bound a product before an obligation is put again
(§WR65's third item): about ten per product, each "is this value within
`2^k`" for a `k` found by halving, answered by the Omega test and kept by
no record. A wrong answer there is a wrong bound, and a wrong bound a wrong
proof.

`boundsWith` and `productBounds` now answer the questions they asked with
the bounds (`Goals.Bounded`), and `solve`, when the state is recording,
keeps each as a query of kind `bound` ahead of the obligation's own. The
oracle puts them to Z3 as it puts every other: 14,307 questions over its 96
programs, 14,175 before, the 132 new ones 50 proved and 82 refuted, Z3
agreeing on each (14,385 over 97 with the case below). Recording every bound question as proved, whatever the
Omega test said, fails six programs (`core`, `bigint-division`,
`exact-quotient`, `idioms-probe`, `obligations`, `products`), 82
disagreements. Nothing the checker decides changed: the refine gate's
reports and puritty's refine report are as they were.

`corpus/refine/products-nested` is §WR65's third item's case, positive and
negative. `(a * b) * c` with each factor below 1,000 stays within `Int`
only through the inner product's bound (`2^20`, then `2^30`): proved, and
undecided with `productBounds`' inner passes taken out. Below 2,000 the
whole can pass `2^31`, and the obligation stays undecided.

**Left from §8.7:** a negative case for `nearer` (a question past the
1,024-test budget, retried on its nearest facts) and for Dnene35's lean
question (a goal tried without the facts that bring in another sum): each
can only prove what the whole problem would, so a negative case is one
where the smaller question fails and the whole is asked, which no case
shows yet. Unit tests for `Check.Goals` and `Check.Calls`, and for the
Core passes, are still to write.

## WR81 · Tables with one copy: `Int`'s range, the bit operations, the measures (review §8.8, 2026-11-24)

review-2026-11-21 §8.8 lists the checker's tables written more than once,
each a place one copy can change and another not. Three are one copy now;
the decisions read from them are as they were (the refine gate's reports,
the oracle's 14,385 questions and puritty's refine report are unchanged).

- **`Int`'s range** was a literal in `Terms` (`intMax`, and `intMin`, which
  nothing read), `Blast.fixedOf`, `Atom.callBounds` and `Walk`'s index
  test, beside `Width.int`. `Width.intLo` and `intHi` are the one place;
  `Width.int` and `Width.intFixed` are built from them and every other
  reads them. `Test.Width` holds them to where `Int` wraps, `intHi + 1`
  being `intLo` (refine suite 273).
- **The bit operations' names and arities** were in `Terms.bitsMethod`
  (twice: `Bits`' methods and `BigInt`'s) and `Blast.arity`.
  `Width.bitsArity` is the list, by type: `Bits`' methods at a fixed-width
  type, `BigInt`'s own at `BigInt`. `harness/oracle_bits.py`'s
  `BIT_METHODS` is still its own copy, in Python.
- **The measures** were three lists in `Terms`: the functions that are one,
  the primitives that compute one, and the types that have one.
  `Terms.measureTable` is one row a function: its type, its primitive and
  the measure it is read as. `Array.Builder.length` is read as its
  transient's (TO10), as the arm before the list had it, and its row has no
  type, as `measureOf` had none.

**Left from §8.8:** splitting `Check/Terms.geng` and `Check/Walk.geng`, the
predicate grammar's two parsers and canonicalizer, `oracle_bits.py`'s list,
and an assertion for each of the walk's unwritten conventions.

## WR82 · The oracle's bit operations held to `core`'s (review §8.8, 2026-11-24)

`harness/oracle_bits.py` writes a bit call as Z3's bit vectors from its own
list of methods and types, apart from the checker's on purpose (§WR26):
two writings of a method's meaning hold each other. The list of *which*
methods there are, and their arities, is not a meaning, and it was a copy
that could fall behind `Width.bitsArity` (§WR81) with nothing failing: a
define whose method the list did not have was left out of `has_bits`, and
its question went to Z3 over `Int` with the call an unread atom.

- **`harness/bits_table.py`**, the refine gate's `bits-table` case, holds
  three places to `core`. `Width.bitsArity`'s fixed-width branch must be
  `Bitwise`'s `class Bits` methods with their arities; its `BigInt` branch
  must name `BigInt` functions of that arity whose result is a `BigInt`,
  and must have every `BigInt` function named as a `Bits` method unless its
  result is not a `BigInt` (`BigInt.popCount`, an `Int`, the one left out).
  `Width.all`'s fixed-width types must be `Bits`'s instances, and
  `oracle_bits.BIT_METHODS` (now each method's arity) and `TYPES` must be
  the checker's. All agree: 8 methods at 8 types, and `BigInt`'s 8.
  Seven mutations of copies (a method dropped from either branch, an arity
  changed, a type's sign flipped, `popCount` added at `BigInt` or dropped
  from the oracle) each fail it.
- **A define the oracle does not read fails its program** (`check_define`):
  a method it does not know, a type it does not know, or another number of
  operands is a `ValueError`, which `oracle.hold` records as a wrong answer
  for that program rather than a question left over `Int`.

The oracle's 97 programs and 14,385 questions are unchanged; the refine
gate is 108 cases.

## WR83 · The walk's conventions: the fold's names held, shadowing and `readElement` argued (review §8.8, 2026-11-24)

review-2026-11-21 §8.8 names three conventions of the walk that nothing
enforces: no shadowing by bare name, the fold's magic names, and
`readElement` only where an element exists. Each was read for what it
rests on before an assertion was written for it.

- **The fold's names.** `Calls.foldLoop` walks a fold as a loop with names
  of its own (`the folded value`, `the accumulator`, `the index`, `an
  index`, `whether it goes on`, `an element`, `a key`, `a value`, and
  `foldl's step`), and `Walk.leaf` and `Walk.definition` read them back by
  their text: a fresh `an element` is read as one of `the folded value`'s
  elements, and a definition whose name has a space is the fold's loop. Two
  things were unwritten: the names were literals in three modules
  (`Calls`, `Walk`, `Table`'s fold rows), and they are safe only because a
  program's name never has a space. The names are now written once, in
  `Check.Table` (`theFoldedValue`, …, `stepOf`, and `isCheckers`, the
  space test), and `Walk.definition` asks of every top-level definition,
  before any fold is walked, whether the program itself names anything
  with a space (`Table.namedByTheProgram` over `Loops.refs`, which now also
  records a lambda's and a pattern's binders as `"n:"`, since an unused
  parameter named `the folded value` would hide the fold's). One that does
  is reported as not checked rather than walked. No program the compiler
  lowers has one, so nothing moves; `Test.Table`'s seven new cases hold
  every fold name to `isCheckers` and find a spaced name read, bound by a
  lambda, a `let`, a pattern and an as-pattern (refine suite 280).
- **Shadowing by bare name.** `Core.Lint` (§8.5) found lowering's `$0`
  binders shadowing in nested pattern lambdas, so the premise "Gren has no
  shadowing", written at `foldLoop`'s accumulator, is false of Core. It is
  not needed, though: the walk's `locals` is a dictionary passed down,
  so a binding shadows lexically, and every fact is over fresh atoms rather
  than names. `foldLoop`'s parameter takes the step lambda's own name for
  the accumulator, and shadows one around it only in the loop's body, which
  is the lambda's body, where that name was the lambda's already; its
  comment now says that. `usesOf` and `walksIn` count by bare name, and a
  shadowed name can only miscount: `inlinable` then declines to inline, or
  inlines a function at no call, and `walksIn` is a bound on work, not a
  fact. No assertion is needed, and none is added.
- **`readElement` only where an element exists.** Each of its 13 calls
  reads a value that an element is, by where it is: a fold's turn (the
  turn's element is fresh, and the body's facts hold of no turn when there
  is none), a callback's argument the table says it is handed (`Handed`,
  held to `core` by R21), a `Just`'s or `Ok`'s payload under the tag test
  it was matched by, `findFirst`'s and `findLast`'s value under its `Just`,
  a `Gives` effect's result, an element of what a flattening callback
  answered (`madeElement`), and a member a predicate's `member` names.
  Asserting it at each call would be a question to the solver per read, a
  cost and a report change for a fact each call has by construction; the
  list above is the argument, and the R21 table is what holds the
  callbacks' and effects' rows to `core`.

The refine gate's reports, the oracle's 14,385 questions and puritty's
refine report are unchanged.

**Left from §8.8:** splitting `Check/Terms.geng` and `Check/Walk.geng`, and
the predicate grammar's two parsers and canonicalizer.

## WR84 · `Check/Terms.geng` and `Check/Walk.geng` split (review §8.8, 2026-11-24)

review-2026-11-21 §8.8 asked for the checker's two largest files to be
split: `Check/Terms.geng` (4,055 lines, 147 definitions) and
`Check/Walk.geng` (3,689 lines, 56). Both are split now, every definition
moved whole: a script compared each one's text, with its doc comment, in
the new modules against the old file, and all 147 of `Terms`'s are
byte for byte what they were, and all 56 of `Walk`'s apart from 22 calls
renamed as below. The refine gate's reports, the oracle's questions and
puritty's refine report are unchanged.

**`Terms`** had no cycle wider than five definitions, so its modules are a
layering of its call graph, each importing only those before it:

| module | lines | what |
|---|---|---|
| `Check.Facts` | 358 | goals, facts and their parts, a fact known where it is, keys |
| `Check.Show` | 368 | a `Lin`, an atom, a call, a tag and a goal written for a person |
| `Check.Values` | 539 | the atoms of values, `measureTable`, elements, tags, payloads, fields |
| `Check.Arith` | 429 | `Basics`'s arithmetic on `Lin`: sums, products, division, remainders |
| `Check.Ops` | 702 | what a call is as an `Operation`, at each type and of `BigInt` |
| `Check.Predicate` | 827 | a predicate read into a formula, and a type's bounds on an atom |
| `Check.Invariants` | 564 | an alias's invariant assumed, measures unfolded, elements by `Named` |
| `Check.Apply` | 418 | a value made where the walk meets it, an operation applied |

The review's names were nine; `Product` is in `Arith` (a product is two
functions there), `Measures` is split between `Values` (the table, which
`freshFor` reads) and `Invariants` (the unfolding, which is in one cycle
with `assumeInvariant`), and `Apply` is what sat above the invariants:
`freshFor` assumes a type's invariant, and `applyOperation` and
`arithmetic` make fresh values.

**`Walk`** was one cycle of 38 definitions and 2,980 lines through `eval`,
as the review said. `eval` and `definition` are reached through the
`Context` instead (`Types.Walker`, a custom type since a record alias cannot
hold a function of itself, read by `evalWith` and `definitionWith`), and
the 22 calls of them outside `Walk` now go that way. What is left are
cycles of four, seven and two definitions, each inside one module:

| module | lines | what |
|---|---|---|
| `Check.Walk.Read` | 923 | an element, payload or pattern read, and what is owed of a result's elements |
| `Check.Walk.Effects` | 746 | a `core` function's effect on elements, its callbacks |
| `Check.Walk.Let` | 496 | a `let`'s bindings, walking at each call, loops inferred together |
| `Check.Walk.Call` | 995 | a name's value and a call by its head, `callRefined` |
| `Check.Walk.Case` | 188 | a `when` and its alternatives |
| `Check.Walk` | 518 | `eval`, `definition` and `refined` |

The review's "bind binders against a `Named` list" was not extracted
first: the cut through `eval` alone left no cycle across modules, so its
three copies stay where they were, now in three modules (`Walk.refined`,
`Walk.Effects.callbackLambda`, `Walk.Call.callRefined`), for the change
that factors them out.

**Left from §8.8:** the predicate grammar's two parsers and canonicalizer.

## WR85 · The predicate grammar's tables in one module, held (review §8.8, 2026-11-24)

review-2026-11-21 §8.8: the predicate grammar was in three places, the
compiler's parser (`Parse/Type.hs`), the formatter's (`compiler-common`'s
`Compiler/Parse/Type.geng`) and the canonicalizer (`Canonicalize/Type.hs`).
What they share is tables: the chain's 13 operators, the 3 unqualified
remainders, and the qualified functions with their operand counts, 8 of
`Bitwise`'s, 23 of `BigInt`'s, and a container's `member`. The parsers read
a qualified function's count by its name alone, as two lists, and the
canonicalizer by its module, as two more, with `complement` and `popCount`
written a third time where it counts a `Bitwise` call's operands.

- **`AST/Predicate.hs`** in the fork holds each table once: `operators`,
  `remainders`, `bitsMethods`, `bigIntFunctions`, `bigIntTests`,
  `containerMember`, and `qualifiedArities`, their union by name. The
  parser's two lists are made from it, and the canonicalizer reads its
  tables and counts a `Bitwise` call's operands by `bitsMethods`.
- **`harness/predicate_grammar.py`**, the refine gate's
  `predicate-grammar` case, holds what cannot read that module. The Geng
  parser's operators, remainders and functions of one and two operands
  must be the module's; no name may have two counts, since the parsers read
  one; `bitsMethods` must be `core`'s `class Bits`, each remainder a method
  of two arguments of `class Integral`, each `BigInt` function `core`'s of
  its count and each test answer a `Bool`, `member` each container's; and
  `Canonicalize/Type.hs`'s `bigIntAnnotation`, the types the `BigInt`
  module's own predicates are given before its annotations are solved,
  must be `core`'s signatures, all 23. All agree. Eight mutations of copies
  (an operator dropped from the Geng parser or added to the module, a count
  changed in the parser and in the module, `xor` given two counts, a test
  that answers a `BigInt`, a wrong annotation, a remainder `core` lacks)
  each fail it.

The grammar's shape, which operand each position takes, is still written
in both parsers, as code; the Geng one is the formatter's, which has to
read a predicate back exactly as written. What holds the two shapes to
each other is the corpus: every predicate in it is compiled by the one
(the `run` gate) and formatted unchanged by the other (the `fmt` gate). The refine gate is
109 cases; the reports, the oracle and puritty's refine report are
unchanged.

§8.8 is done.

## WR86 · `nearer` and the lean question, at their negative cases (review §8.7, 2026-11-24)

review-2026-11-21 §8.7: §WR65's `nearer` and Dnene35's lean question each
had cases where they prove a goal, and none where they must not.

- **`nearer`**, which asks a goal past the budget again of the facts nearest
  it, is now a test, `Test.Nearer` (exported through `Check.nearer`), on
  three `or`s: two reach the goal `x >= 1` at once, the third a ring out.
  The nearest one and the nearest two each refute the goal and all three
  prove it, which `nearer` answers. Without the third, with facts that
  have no `or`, under a fact that pins `x` to 0, and for `x >= 2`, which no
  subset proves, it answers undecided with the cause it was given, never
  refuted and never proved. Answering the last subset's verdict instead
  fails four of the five.
- **The lean question**, a goal asked first without the facts that bring
  in a sum it does not reach, is `corpus/refine/lean-question`. `lean`'s
  `0 <= r` holds of `a` without `a + b < 10`, and the sum owes nothing.
  `needs`' `r < 10` does not hold without the test: the full problem is
  asked, the sum owes its range, and it is refuted at `a = 2147483647,
  b = 1`; `bounded`'s holds. Making only the goal's own sums owe in the
  full problem builds the compiler, which checks its own front end, and
  fails this case. Keeping the lean problem when it does not prove the goal
  does not build the compiler at all.

The refine suite is 285 tests (280); the refine gate 110 cases. The
reports, the oracle and puritty's refine report are unchanged. Left of
§8.7: unit tests of `Check.Goals` and `Check.Calls` beyond these, and of
the Core passes.

## WR87 · `Check.Goals` and `Check.Calls` under unit tests (review §8.7, 2026-11-24)

review-2026-11-21 §8.7: neither module had tests of its own, and
`productBounds` had no negative case. Each function tested is exported
through `Check`, as `nearer` is (§WR86).

- **`Test.Goals`**, eight tests of `productBounds`. `x` within 3 and `y`
  within 5 bound `x * y` within 32, their least powers of two's product,
  and not within 31; no factor bound, or factors whose product's power is
  past `Int` (`2^20` each), give none. A goal's product whose factor is a
  product of the problem's is bounded from that one's bound (128), and is
  not when the problem does not have it; the problem's other products are
  bounded too. Every question it asks is kept with the verdict the solver
  gives it, which §WR80's `bound` queries rest on.
- **`Test.Calls`**, sixteen: `answersParam` (D805) answers a loop's
  parameter by place, through a `let`, and nothing when two ways out
  answer different parameters, one answers a local or another function's
  call, or every way out is the loop again; `piped` (D829) makes `x |> f`,
  `f <| x` and `x |> f a` calls, and nothing of another `Basics` function
  or a pipe given one argument; `constructorCall` writes a constructor in
  place of the lambda around it, and nothing when the lambda reorders its
  parameters, is given too few, or is not a constructor.

Taking out `boundsWith`'s `kx + ky <= 30` fails "no bound past Int", and
`answersParam`'s check that every way out answers one name fails "two ways
out answer different parameters". The refine suite is 309 tests (285).

## WR88 · A signature's arguments bound in one place (review §8.8, 2026-11-25)

review-2026-11-21 §8.8 asked for "bind binders against a `Named` list" to
be factored out, which §WR84 left in its three copies: `Walk.refined` (a
function's own signature), `Walk.Effects.callbackLambda` (a lambda passed
for a refined callback) and `Walk.Call.callRefined` (a call's arguments).
The copies were not the same. A callback's argument refinements were read
without their measures unfolded (TO14), so a refinement reading a
`@measure` was no fact in the lambda, and its element refinements only at
the argument itself, so a field's elements (§WR61) were not known there.
Each was a fact lost, never one assumed, so the lambda was refused where a
function written with the callback's signature was not.

Each piece is one function now, and the copies call them in their own
order:

| function | module | what |
|---|---|---|
| `callbacksAt` | `Check.Elements` | the names under argument `i` that are a callback's |
| `argumentNames` | `Check.Elements` | each argument's name bound to its value |
| `argumentFacts` | `Check.Walk.Read` | each argument predicate a fact, its measures unfolded and defined |
| `argumentElements` | `Check.Walk.Read` | element and key refinements through fields, said of the argument's elements |
| `argumentMembers` | `Check.Walk.Read` | a `member` an argument predicate says, read as one |

`refined` reads what it read before, in the same order; its facts are now
read with the state the measures' definitions are threaded through rather
than the one before them, and the formulas are the same, since a measure's
atom is named by its argument. A callback's argument facts are read as a
refined function's are, its element refinements through its binders' types.

`corpus/refine/callback-arguments` holds the two: `withShape s (\t -> side
t)`, where the callback is given `not (isEmpty s)`, and a lambda reading
the first of a record's `cells`, whose elements the callback's signature
says are bytes. With the copies as they were, both were refuted; both are
proved, beside a lambda for an unrefined callback and a cell past a byte,
which stay refuted. No other case's report moved.

## WR89 · Interning atoms measured, and not built (review §8.1, 2026-11-25)

review-2026-11-21 §8.1 asked for atoms to be interned: a structural key to
an id, the name `r#<id>`, the parts in a side table. It gave three reasons.
RP1's names, which grew with each chained bit operation; R10's new kind
matching an old kind's shape; and the typing of R7's and R19a's atoms.
§WR69 bound a chained operand to a fresh atom (RP1, four steps 0.84 s from
out of memory), §WR72 put a budget on Omega (RP4), and §WR75's
`Atom.classify`, one escaping scheme and `Test.Atom` hold each kind's name
to its kind. What is left is speed, so it was measured.

**Names.** Over the oracle's 99 programs (`GENG_REFINE_QUERIES`, 14,405
questions), 9,024 distinct atoms: half 12 characters or fewer, 99% 302,
the longest 723 (`bits-chained`). On puritty's `app` build, 8,682: half
12, 99% 221, 69 over 300, the longest 5,109, a run of `xor`s and `or`s;
names are 41% of the 100 MB the questions are written as.

**Time**, `node --cpu-prof` on puritty's `app` build, the refinement
worker's self time:

| where | before | after the three below |
|---|---|---|
| the worker | 50.6 s | 48.1 s |
| `_Str_cmp` and its surrogate test, `Dict`s keyed by atoms (`Omega`, `Lin`, `Goals`, `Cases`, `Formula`) | 4.8 s | about 4 s |
| `String.split`/`join` reading names (`Width.ofAtom`, `Atom.twoWords`, `unescapeAtom`) | 2.3 s | 0.75 s |

Three readers split every name before the test that makes the split
needless for most: `Width.ofAtom` split on `^` and then asked whether
there was one, `twoWords` split on a space most names lack, and
`unescapeAtom` ran fourteen replacements over names with no `%`. Each now
tests first; the answers are the same for every name, and puritty's
refine report is byte for byte as it was. The build is 70.4 s to 68.0 s.

### Dnene72 · Atoms are not interned yet

What interning would still save is the comparisons, about 4 s of a 68 s
build (6%), and the 0.75 s of parsing, against a change to every function
that reads an atom's parts, `Check.Show`, `harness/oracle_bits.py`'s
reading of names and the questions' text, which the oracle compares with
Z3 by name. The reasons other than speed are met (§WR69, §WR72, §WR75), so
by the rule that a small saving does not buy a rewrite it waits. Comparing
an atom costs what its name's length does, so a build whose names are
longer (bit-heavy code past puritty's) would change this; the register
holds it with these numbers.

## WR90 · The unchecked switch does not reach a version's commands (review R15, 2026-11-25)

review-2026-11-21 R15: `GENG_UNCHECKED_REFINEMENTS` was silent, and
`package validate` honored it. §WR79 made it say so on stderr. The other
half is done now: `geng package diff`, `bump` and `validate` speak for a
version to be published, so `Main.versionsBackendIn` takes the switch out
of the environment the checker reads and hands it to the binary empty. A
version with a goal not proved is refused whatever the switch says, as one
with an ownership violation always was (D977).

The refine gate's package cases (`harness/refine.py`, `package`) run
`validate` a second time with the switch set and fail if it answers
otherwise. Run against the binary before the change, `package/unproved`
validated (`exit 0`, "Everything looks good!", the stderr line) where it is
refused, and `package/proved` differed by the line; both answer the same
now. A build (`geng make`) still honors the switch, which is what the
corpus's cases written to be refused are built with.

## WR91 · A counterexample checked before it is shown (review R22, 2026-11-25)

review-2026-11-21 R22: neither solver checks its own answer, so a solver
bug on the `Sat` side would show a user values that do not break the goal.
The oracle gate puts every refuted question's model back to Z3, but only
for the corpus. Now the checker does it on every build, once, where a
verdict is settled (`Check.Goals`' `settled`): the final question's
hypotheses must hold at the model's values and the goal must not
(`Formula.holdsAt`), whichever solver answered, Omega, the product and
`pow` rounds or the bit-blaster. Values that fail make the goal undecided
with a new cause, `Omega.Unconfirmed`, whose reason says the fault is the
checker's and asks for a report; the build refuses, as for any undecided
goal, and shows no values. `geng package diff`'s comparison of two
versions' refinements checks its models the same way (`Semver.implies`).

No report moved (the refine and oracle gates and the refine suite pass
unchanged), so every counterexample the corpus shows holds up. With the
check run on each model shifted by one, every refuted goal of
`corpus/refine/modulo` became undecided, so the check is reached. `Unsat`,
the answer that proves, still has no certificate outside the oracle's
questions; a RUP checker over `Geng.Sat`'s learnt clauses is the review's
optional second half and is not built.

## WR92 · Latent holes closed where they are, and one that was not latent (review R19, 2026-11-25)

review-2026-11-21 R19 lists holes each closed by something in another
module. Each is now closed where it is, with a test run once against the
old code to see it fail:

- **b.** `Blast` gave an atom whose type it could not read `Int`'s 32
  bits (`fixedOf`), and a product whose name did not read as two factors a
  free word. `fixedOf` is gone: an atom of no fixed width, a call at one, or
  an unreadable product marks the state `wordless`, and the answer is
  `Unknown Unbounded`, the same as for a `BigInt` atom at the top
  (§WR36). `Test.Blast` asks three such questions; before, each answered
  `Sat` with made-up values.
- **R7's other half.** The same place gave a remainder or quotient of
  exact arithmetic, `(x * y) // 1` in a predicate, a word of `Int`'s bits.
  §WR67 stopped the Omega side bounding it, but a `Bitwise` call between
  values sends the question to the blaster, and there the word bounded the
  dividend again: `exact-quotient`'s new `productBits`, R7's example with
  `Bitwise.and x y >= 0` added, was "proved" to keep `x * y` within `Int`,
  and `productBits 46341 46341` wraps. `heldToType` moved to `Atom`, and
  a remainder or quotient it does not hold to its type gets a word that
  holds every value it can take (`remainderWord`): a remainder's as wide as
  its divisor, a constant or a value's word, and a quotient's as wide as its
  dividend's word, built for it, since a quotient by a whole number is no
  further from 0. A first try gave such atoms no word at all, and lost
  `bits-between`'s, `bits-predicates`' and `equal-calls`' proofs and
  refutations about shifts, whose low bits `Bits` reads as `divFloor` of a
  sum; with the wide word they are back, and `productBits` is refuted with
  the blaster's own values, whose product is past `Int` (R22's check
  holds them up).

  The oracle gate had not caught the false proof because it had the same
  hole: `harness/oracle_bits.py` held every atom of a bit-vector question
  to its type's range, the quotient too, and so agreed with "proved". It
  now holds such an atom to its divisor's or dividend's range, as the
  blaster does (`held_to_type`, written apart from the checker's code); run
  against the old blaster it reports `productBits`' "proved" as a
  counterexample Z3 finds, and against the new one agrees.
- **c.** `Calls.substitute` rewrote a parameter only where it stands
  alone; a product, remainder or call over it kept the loop's name. It
  answers `Nothing` now when an atom it does not replace names a parameter
  among its operands, read piece by piece and through escapes, so `n2` is
  not `n` (`operandNamed`). `Loops.candidates` holds no such atom, so
  nothing moved.
- **d.** `productsHold` answered `True` for a product it could not read; it
  answers `False`, and the refutation becomes undecided. `productKey`
  already escaped `*` (`escapeAtom`, §8.1).
- **e.** `Geng.Sat` dropped a literal past `vars`, which strengthened its
  clause; `vars` now widens to the clauses' largest variable. The sat
  suite's test that pinned the drop (`[[5, 0], [1]]` "unsat") is turned
  round.
- **f.** `callBounds` and `Blast.bitCall` take `core`'s `BigInt` and
  `Bitwise` by the whole name, `core:` first, and `numMethod` and the walk's
  `True`/`False` ask for `core`'s `Basics`; `operation` already did.
- **a, g** are registered in `open-items.md` against interning and
  user-defined classes, the days they would open.

The refine suite has 317 tests (309); no other report moved.

## WR93 · `geng package diff` sees a type's contracts and a measure's body (review R17, 2026-11-25)

review-2026-11-21 R17: `geng package diff` compared signatures only, so a
constructor's contract that tightened, or a `@measure` whose body changed,
was a PATCH. Both were registered (§WR62; `m4-refine-t1.md` TO14.1) and
waited on a published package with either; the review asks for them before
one is.

The documentation (`Gren.Docs`) now carries both, and the diff compares them
as it compares a refined alias (D872), by what is written:

- **A constructor's contract.** `Docs.Union` holds each of an open type's
  constructors' contracts: the refined alias or refined fields its argument
  is, at `[Arg 0]`, and the elements its record's fields name, each a
  `Named` at its path, as a signature's are (`contracts` in `docs.json`,
  absent when there are none). Two unions whose contracts differ in any
  path, name or predicate are a MAJOR change, and the diff prints each
  version's contracts under the type, `-- Amount n where 1 <= n`. A closed
  type's are not kept: no caller builds or matches one.
- **A measure's body.** The parser keeps each `@measure` declaration's text,
  as it keeps a predicate's (`Parse.Type.withSource`), through
  `Src._measures` and `Can._measures`, now a map from name to text, to
  `Docs.Module`'s `measures`, exposed ones only. A measure whose text
  changed is MAJOR, with the reason "It is a measure whose declaration
  changed, so each refinement that names it means something else"; one that
  is no longer a measure is MAJOR, and one that has become one MINOR. The
  text is held, not its meaning, so a measure only reformatted is MAJOR
  too; a comparison of the two bodies by the checker is what would let
  that through, and waits on a package that wants it.

Two semver cases, `contract` (a private refined alias under an exposed
constructor, its predicate tightened) and `measure` (`isEmpty`'s body
changed, `corners`' requirement naming it written the same), are each
MAJOR; run against the old fork, both said "No API changes detected, so
this is a PATCH change." Neither asks the solver anything, since the
docs alone decide them and no signature is compared, so `harness/oracle.py`
passes a semver case whose diff is MAJOR and wrote no queries with that
said, as it passes `package/boundary`; it had called both "does not
build".

## WR94 · A build's `core` is the one the gate proved, or it is checked (review R16, 2026-11-25)

review-2026-11-21 R16: a build does not check `core`'s goals (§RF27,
D845), since `harness/refine.py`'s `core` case holds every one of them, but
nothing tied the `core` a build has to the one that case checked. `core` is
found by path (`GENG_CORE`, or beside the front end), so a copy of it, or
an edit to the working tree between two gate runs, was trusted as proved.

Measured first, with a copy of `core` whose `Array.findIndex` answers
`unsafeLength array` under its unchanged contract (`-1 <= r && r <
Array.length array`), and a program that reads
`Array.getProven i a` behind `i >= 0` for `i = Array.findIndex …`: the
build succeeded with one goal, the program's, "proved".

### Dnene73 · A record of the proved `core` beside the binary, and a `core` not in it owes

- **The fingerprint is the one the artifact cache already keys `core` on**
  (`Gren.Details.packageFingerprints`, D101): its name, its version, the
  parts of its manifest that reach its artifacts and every byte of every
  source. `Details` keeps `core`'s own as `_coreFingerprint`.
- **The record is `core-proved` beside the `geng` binary**, a line of
  hexadecimal under three comment lines, committed in the fork and shipped
  with the binary. The checker is the binary's too, so the record says what
  this compiler's gate proved. `harness/refine.py` writes it when the `core`
  case passes, every report and error matching and no goal of `core`'s
  unproved, from the fingerprint the binary writes to the file
  `GENG_CORE_FINGERPRINT` names, and says so; a changed record is committed
  with the change to `core` that moved it. The `core` case now runs before
  the others.
- **A `core` not in the record owes, as any package does, rather than
  being refused** (`Generate.Owing.coreProved`, `owesCheck`): its modules
  are staged as `GENG_REFINE_CORE` stages them, and `core-unproved` in the
  stage has the CLI's `goalErrors` check `core`'s goals too, so a goal it
  does not prove refuses the build as a program's does. Refusing would have
  stopped every build after any edit to `core` until the gate ran again; a
  check is what the record stands in for, so doing it is never wrong, only
  slower. No record at all is the same as one naming another `core`. A
  build with no `core` among its dependencies, `core` itself, has none.
- **What it costs.** A warm build of the reproduction against the real
  `core`, the cache already built, three runs each: 0.47 to 0.49 s with
  the record, 1.72 to 1.74 s without, the report 1 goal against 801.
- **What it does not defend.** The fingerprint is D97's 64-bit FNV-1a, not
  a cryptographic hash: an edit is caught, a pair built to collide is not.

Run against the reproduction: with no record, the copy is refused at
`findIndex`'s result ("With this value for its result, it can never
hold", in `core`, a dependency); with the copy's own fingerprint written
into the record, which is the old trust, it builds with the one goal; the
real `core` with no record builds with its 800 goals checked, and with the
record the gate wrote, with one. `refine.py` holds the first and the last as
`core-unproved` (`corpus/refine/core-unproved/Main.geng`, the copy made from
the working tree's `core` each run); with the copy's fingerprint added to the
record it fails.

## WR95 · An array literal's record elements, asked as written (review R29, 2026-11-26)

review-2026-11-21 R29: `use [ { n = 3, tag = 1 } ]` against `Array (r : R
where r.n > 0)` was refuted with `r.n = 0`, a false refusal. An element fact
(§WR30) is a formula over one `Int` atom, and an array literal's elements
were kept only when they were `Int`s (`madeOfInts`) or containers
(`madeOfContainers`, Dnene65). A record's fields went nowhere, so the
element the requirement was asked of was one nothing was known of.

An array literal whose elements are neither `Int`s nor containers now keeps
them by its key (`State.literalElements`, `Walk.Call.literalElements`). A
requirement on that array's elements is asked of each one as written, all of
them in one goal (`Goals.requireEach`, from `Walk.Read.owesElements`), as
the signature's name bound to each in turn. An array of no elements, and one
of `Int`s or containers, is asked as before.

**`corpus/refine/record-literal-elements`** holds it: two good elements
proved; one bad element refuted ("it can never hold"); a field from an
argument refuted with `k = 0`; and the same under `if k > 0` proved. On the
old checker `fine` was refuted with `r.n = 0`. The other 116 refine cases
and puritty's refine report are unchanged.

### WR95.1 · Left

An element of such a literal read back (`Array.get`, a fold's step) is still
one nothing is known of, as a record element of any array is. Keeping a
record's fields as element facts would need element facts over more than one
atom. *Done 2026-11-26* (§WR98).


## WR96 · Two counterexamples the program cannot have (review R26, 2026-11-26)

review-2026-11-21 R26 found two refusals whose counterexample is not a value
the program can have. Both were facts the walk did not keep, and both are
kept now.

**An `if` of two arrays.** In `made = if Array.isEmpty other then cells else
other`, Dnene66's merge (`Cases.mergeValue`) keeps the length of each branch
under its condition. It also kept `made`'s elements as each one of a
branch's (`madeOf`), but only when every branch's elements are known. `other`'s
are not, so nothing was kept, and `Array.get 0 made` was refuted with
`isEmpty other = True` and an element of -1, which `cells` cannot hold.
`Elements.madeOfBranches` now adds, when `madeOf` kept nothing and some branch
says something, each branch's element fact under that branch's condition: a
branch whose elements are not known adds its condition alone. It is sound
because an `if`'s value is exactly the branch that ran. The same read is
still refuted, now with `other` non-empty and its element -1, which can
happen. Under `if Array.isEmpty other` it is proved.

**`n // d` by a negative literal.** Code's `//` by a positive literal is
`divide`'s atom with its bounds, and by a negative one it was an atom nothing
was known of. `flip : (n : Int where 0 < n && n < 5) -> (r : Int where r <
0)`, `flip n = n // -1`, was refuted with a quotient of 0. Truncating, `n //
d` is `-(n // |d|)`, but for `minValue // -1`, which wraps to `minValue`, so
`Apply`'s `ODivide` now says exactly that, at the operands' width.

**What holds it.**
- `corpus/refine/if-branch-elements`: `inside` is proved, and `either` is
  refuted with `isEmpty other = False`. On the old checker both were refuted
  with `isEmpty other = True`.
- `corpus/refine/divide-by-negative`: `flip` and `third` are proved, and
  `wrapped` is refuted with `n = -2147483648`, the one value that wraps. On
  the old checker `flip` was refuted with the quotient 0.
- The other refine cases, the oracle, and puritty's refine report are
  unchanged.


## WR97 · A refutation checked apart from the search (review R22, 2026-11-26)

review-2026-11-21 R22's second half: `Unsatisfiable`, the answer that
proves, had no certificate outside the oracle gate's questions, which Z3
answers too. `Geng.Sat` now keeps every clause it learns, in order, units
included (`S.lemmas`, one push of an array it already holds), and
`solveWithLemmas` answers them beside the result.
`Geng.Sat.Rup.refutes` checks them apart from the search and shares none
of its code. Each lemma must follow from the problem and the lemmas before
it by unit propagation alone (RUP), and then the empty clause must. It is
slow on purpose, a `Dict` and a pass over every clause per round, and is
for tests.

**What holds it.** The SAT suite (34 tests, from 28, then 37 with §WR97.1) checks every
`Unsatisfiable` it gets:
- 1,000 small random problems, half with learnt clauses reduced every few
  conflicts;
- pigeonhole at 2 to 5 holes, and parity at 8.

And three refusals show the checker is not a yes:
- pigeonhole 4 with no lemmas;
- the same with a lemma that does not follow, put first;
- a satisfiable problem with the lemmas its search learnt.

With the log made to drop the last literal of each lemma of three or more,
as a wrong minimisation would, a refutation failed the check. The suite
passes on node, the BEAM and natively, in 3 s on node. The refine suite,
the refine gate and puritty's refine report are unchanged, and puritty
builds in 69 s.

### WR97.1 · Questions under assumptions

A `Solver` asked under assumptions, as the bit-blaster asks, learns clauses
that follow from the clauses alone, since an assumption is only a decision.
So `solveUnderWithLemmas` answers every lemma since `start`, and an
`Unsatisfiable` answer is checked as the clauses with each assumption a
clause of its own. A solver refuted while it was read keeps no lemmas, and
propagation refutes its clauses.

`solveUnder` shares the code and does not copy the log, which is its length
on every question. The bit-blaster asks one solver again and again.

The SAT suite gains three tests (37 in all):
- 1,000 problems asked four times each under random literals, half with
  reduction, every refutation checked;
- pigeonhole 4 opened by a fresh variable in each "some hole" clause, so
  that it is satisfiable, then asked with the variable false. That is
  refuted under the assumption, and the refutation checks. Under the
  planted fault this test failed too, where the small problems' lemmas,
  too short to lose a literal, did not.

A refutation is still not checked in a build, and the oracle gate's
questions stay Z3's to cross-check. puritty's refine report is unchanged,
and it builds in 68.9 s.


## WR98 · A record read back out of an array knows its fields (§WR95.1, 2026-11-26)

§WR95.1 was left: an element fact is a formula over one placeholder atom, so
an array of records kept nothing of its elements' fields. A record read out
of one, `Array.get 0 [ { n = 3, tag = 1 } ]`, was one nothing was known of,
and `need r.n` was refuted with `n = 0`, a value no record the program wrote
has. The same was true of the records `Array.map`'s callback writes, and of
the record `pushLast` put at the end that `last` reads. That last shape
failed for an `Int` too: an element `pushLast` made was one of the array's or
the value, and an array with no facts made that nothing.

Gilbert chose the general way (option A of the three put to him), and it
is built in three parts:
- **an element fact over fields**;
- **the fields of a callback's record**;
- **the ends `pushFirst` and `pushLast` wrote**.

**An element fact over fields.** An array of records' element fact is a
formula over its placeholder's fields, atoms named as a record's unwritten
field is, `P.n` and `P.b^UInt8` (`Values.recordFormula`).
- A read renames each to the read record's field (`Values.recordElementsAs`,
  `Read.readElement`'s record branch): the value it was written with, or the
  atom a read of it names.
- Two facts joined, or a fact carried to another key, rename the fields with
  the placeholder (`Values.renamePlaceholder`, which `elementsAs` uses
  whenever its target is an atom). So §WR96's `if` of two arrays carries
  records too.
- `Elements.madeOfRecords` makes one for an array literal of records, and
  for each `Made` row of the table (`pushLast`, `append`, `set`, …): each
  element is one of the records given, field by field, or one of the given
  arrays' elements. It is kept only when every value is a record and every
  array has a fact, as `madeOfInts` keeps an array of `Int`s'.

**The fields of a callback's record.** A record read out of an array a
callback made walks the callback again (§WR31), as an `Int` element does, and
where the callback answers a record, the element's fields are its, field by
field (`Read.madeElement`'s `ForRecord` target, `Values.recordsEqual`).

**The ends `pushFirst` and `pushLast` wrote.**
- `State.ends` keeps, by the array a push made, the value at the end it
  pushed onto, which always holds.
- It keeps the same value at the other end, which holds only where the array
  it was given was empty.
- `first` and `last` of that array then know their payload (`Effects.atEnd`),
  an `Int` or a record.

**What holds it.** `corpus/refine/record-elements-read` proves `literal`,
`mapped`, `pushed`, `pushedFirst`, `narrow` (a `UInt8` field, whose atom is
typed) and `pushedInt`. Each of them was refuted on the old checker with a
field of 0. The case keeps five refusals, each with values the program can
have:
- a literal with one bad record;
- a callback writing what it was given;
- the first of what `pushLast` made onto an array that may hold one already;
- a second push of a bad record;
- a bad record `set` over a good one.

The other refine cases, the oracle and the refine suite are unchanged.

**What it cost, measured on puritty.** Its refine report moved in two lines.
`Vt.Jpeg.frameOf`'s folds over `comps`, an `Array.map` over `read`, itself
an `Array.map` building records, now read each element's fields through both
callbacks. That brings `6 + 3 * i` into the loop candidate `0 < acc`'s cone,
and loop inference drops a candidate whose cone holds a sum that may wrap
(D848), so the invariant inferred is `True` where it was `0 < acc`. No
goal's outcome moved: `hmax` is `clamp 1 4` of the fold either way.

Asking the candidate again without the sum kept it. But the final walk asks
each kept invariant under its whole cone, and 13 of puritty's sums became
refuted goals. Making the two agree is a change to how kept invariants are
re-asked, and it is not made. puritty builds in 69 s as before.


## WR99 · `geng checks` shows a sum that cost a loop its invariant (Dnene74, 2026-11-27)

When loop inference drops a candidate because a sum its proof reaches may
wrap (D848), only the refine report's loop line said so, as prose
("inferred, since i + 2 can wrap, so 0 <= i is not kept"). Nothing an
author reads pointed at the sum. Raising puritty's `Vt.Cell.byteAt` to a
refined result showed what that costs (puritty 2d9f9e0). Two sums in
`Vt.Inflate.stored` could wrap. They surfaced only because a stronger
callee happened to pull them into an inferred invariant's re-ask, as a
refusal. The same refusal says that the checker's two sides do not
agree, and the register keeps that fix ("Loop inference drops a candidate
for a sum it does not need").

Gilbert, 2026-11-27, choosing between the two ways put to him for an
author to learn of it (Dnene74): **say it in `geng checks`, every time**.
The other way, an opt-in setting that owes every sum in the build, is not
built. puritty's count under it is to be measured before it is decided.

**What is built.**
- `Goal.About` gains `InvariantLost { kind, text, width, loop }`: a sum, at
  the place it is written, that cost the loop `loop` the candidates its
  requirement names. Its outcome is the solver's answer about the sum's
  range during inference: `Refuted` with the values that wrap it, or
  `Undecided` with the reason.
- `Loops.infer` keeps, for each candidate it drops for a sum, the sum's
  definition, span, kind, type and that answer (`Types.Lost`, `Wrap`), not
  just its text. `Walk.reportLoop` writes one goal per sum after the
  loop's line, with every candidate the sum cost.
- `Check.refused` leaves it out, as it leaves out a fallback: nothing
  written asked about the sum, so the build takes the program as before.
- The JSON report writes it as `invariant-lost` with `operation`,
  `written`, `loop` and `type` when not `Int`, and `Report.decode` reads it
  back.
- `geng checks` (`Terminal.Checks`, and the page's script) shows it as
  **open**: "the sum i + 2 can wrap, when Array.length a = 2147483647, i =
  2147483646, so walk's invariant 0 <= i is not inferred". It counts
  against a `--baseline` like any open check.

**What holds it.**
- `corpus/refine/checks/lost-invariant`: `walk` steps by two to the end and
  has the line. `walkWithin` stops two before the end, so its sum cannot
  wrap, and it keeps `0 <= i && i <= Array.length a`.
- `checks/fold-step` gains a line at `grows`, where `min 1000 (n + 1)`
  costs the fold `0 <= n`. That sum cannot wrap in the program, since `n`
  never passes 1000, but the checker does not infer `n <= 1000`. So the
  line can be the checker's limit and not the program's. The answer then is
  to write the bound, or to ignore the line.
- `refine/loops` gains its two, at `byTwos` and `compareLevels`.
- `Test.Report` round-trips the new kind, at `Int` and at `UInt16`.
- The refine report's goal lines are otherwise unchanged. No question
  changed, so the oracle is unchanged.

**What it says of puritty.** 46 lines. 40 are refuted with values, 6 are
products the checker could not decide. In 20 of the 40, a length or count
is within 7 of the largest `Int` (2,147,483,647), so the wrap needs a buffer
of about 2 GiB. The rest are counters, accumulators and binary searches
(`lo + hi`). puritty's `scripts/checks.sh` was already failing on its
empty baseline before this change, on two open checks and a stale `meant`.
With this change it lists 48 entries. Fixing them or recording them in
its baseline is puritty's decision, not made here.

## WR100 · A product a loop's invariant reads is bounded by its factors (2026-11-27)

After §WR99, puritty's `geng checks` listed six products as undecided
where a loop's inferred invariant read them, all with both factors
bounded: `clamp 0 10000 b.by * f.mcusX` in `Vt.Jpeg.progressiveBlock`
(three loops), with `mcusX` at most 1,250 by `Frame`'s invariant;
`f.width * f.height` in `pixelsOf`, each at most 10,000; `slot * width`
in `Vt.Sixel.paintRun`, at most 59 and 10,000; `k * clamp 1 10 r.aspect`
in `paintBits`. As obligations, each would have been proved: a product
whose factors are at most `2^j` and `2^k` with `j + k <= 30` is inside
`Int` (`m4-refine-t1.md` TO19). `solve` adds that range only when its
question is an obligation's (`kind == "obligation"`), and loop inference
asked a sum's range as `"invariant"`, so it never had it.

**What is built.** Loop inference asks a sum's range as `"range"`
(`Check.Loops`), and `solve` bounds a product from its factors for a
`"range"` question as for an obligation's (`Check.Goals`). The query keeps
its own kind in the query list, so a range question reads as one. The
candidates' own questions are unchanged: a product is bounded only where a
range is asked, as before.

**What holds it.** `corpus/refine/checks/lost-product`: `go`'s entry
passes `clamp 0 10000 by * f.w`, `f.w` at most 1,250 by its record, and
`go` keeps `0 <= base && i <= base`; before this change the line was open
and the invariant lost. `goWide`'s factor is `max 0 width`, at least 0 with
no upper bound: its product is open, undecided as an obligation's would
be, since one factor is at most 10,000 and the other may pass 46,340.

**What it does in puritty.** Five of the six are settled: Jpeg's four and
`paintRun`'s. `paintBits`' `k` is the loop's own counter, `0 <= k <= 5`
known only inside `paintBits`, not at the `paintRows` loop's entry whose
invariant reads it, so puritty writes `clamp 0 5 k` (puritty
`docs/vt-core.md` VC80). puritty's checks list, 50 entries after its pull
of 2026-11-27, is empty after VC80 and this change.

## WR101 · Two things a game found: a matched invariant, and `isEmpty` (2026-12-07)

*Why.* Oh No! Type! (`~/prj/ohnotype`), a browser game written in Geng,
listed what it wished Geng had (its `docs/geng-wishlist.md`). Two of them
are this checker's, and both were reproduced here first.

**Item 10: a record alias's invariant is lost by a match.** In

```geng
type alias Round =
    { items : Array Int
    , at : Int where 0 <= at && at < Array.length items
    }

type Screen
    = Menu
    | InPlay Round
```

`Array.getProven r.at r.items` was proved for an argument `r : Round`, but
refuted after `InPlay r ->`, with only "s is InPlay" known. `geng help
refinements` says that every match knows a constructor's contract of what
it binds. A record alias with refined fields is a type invariant (TO17,
Dnene22): every value of the alias keeps its rule, and the checker applies
it wherever a binder's type names the alias (`assumeInvariant`). The
alias's name was there in Core's constructor, but the binder's type had
lost it. Lowering instantiates a constructor's argument type for its
pattern (`Core.Lower.Expression.substitute`), and that rebuilt every closed
record with `TRecord`, which names no alias. Since TO31 (Dnene67), the
alias's name rides on the record type, and only a record built by
`namedRecord` keeps it. `substitute` now rebuilds a named record by
`namedRecord`, so the binder is a `Round`, and its invariant is known. An
inline record with refined fields was a constructor's contract instead,
and was already known.

**Item 11: `Array.isEmpty` was not a fact.** `if Array.isEmpty us then …
else Array.getProven 0 us` was refuted, though `isEmpty`'s body is
`length array == 0`: the checker reads only the signature of a `core`
function. `Array.isEmpty` and `Bytes.isEmpty` now say so in their result,
as `bool-refinements`' `positive` does:

```geng
isEmpty : (array : Array a) -> (empty : Bool where empty == (Array.length array == 0))
```

The `core` case proves both (two goals more), and the fork's
`core-proved` records the new `core`. `String`, `Dict` and `Set` are left.
`String.isEmpty` is `string == ""`, and the others match on a tree, so
neither body shows a count, and changing the body to compute one would
cost time to buy a fact.

**What errors show.** A `Bool` known from a call, `isEmpty other`, was
shown as an equation, `isEmpty other == 1`, and a side of an `==` that is
a comparison was shown without parentheses. So the new fact read
`isEmpty other == 1 == Array.length other == 0`. `renderFormula` now shows
a `Bool`'s atom as itself or its `not`, and puts a compared side in
parentheses: `isEmpty other == (Array.length other == 0)`. That changes
how 15 existing cases' errors show what is known, and nothing else in
them:
- `member x items == 1` is `member x items`;
- `selected /= 1` is `not selected`;
- `… is Just == 0 < Array.length …` is `… is Just == (0 < Array.length …)`.

`ring-buffer`'s `report.json` changes in its `instantiated` text, the
same way.

**Tested.** Two refine cases:
- **`invariant-matched`:** reads that need `Round`'s invariant, out of a
  variant, out of a record a variant holds, and out of a `Maybe Round`.
  All are proved. `loose`, the same record written without the alias, is
  refuted. The variant read is the shape the game hit, and it was refuted
  against the fork before the change.
- **`is-empty`:** `Array.isEmpty` and `Bytes.isEmpty` in either branch,
  and under `not`. `unknown` tests a different array, and is refuted.

**The gates**, all but `fmt-fuzz`:
- **`refine`:** 129 cases, the two new ones included.
- **`oracle`:** 114 programs and 14627 questions, the new cases' 24 among
  them.
- **`core-golden` and `fmt`:** only `core.Array`'s and `core.Bytes`'
  hashes in the three `deps.sha256` files move. No case's own Core does,
  since an alias's name is taken off before any pass.
- **`wire`:** its reports count the predicates of the two new result
  refinements in every program that builds `Array` or `Bytes`.
- **`docs`:** it lost all of `core` to a decoder fault that the change
  only exposed (`geng-doc.md` §DC21). It passes once that is fixed.
- **The rest pass unmoved.**

## WR102 · An empty `Set` or `Dict` holds nothing of any kind, and six refusals like it (2026-12-10)

*Why.* The website's review compiled `f : Set Nat -> …` called as
`f Set.empty` and was refused, `CANNOT SHOW A REFINEMENT … 0 <= n`, with
`n = -1`; `Dict.empty` for a `Dict Int Nat` the same. `[]` for an
`Array Nat` was proved.

**The cause.** Dnene65 (above) has `core`'s `Set.empty` and
`Dict.empty` made of nothing, so anything holds of their elements. It
recorded that in `madeContainers` alone, the place an element that is
itself a container is asked, and not where an `Int` element is
(`madeOfInts`), nor for a `Dict`'s keys (`#keys`). `[]` goes through
`madeOf`, which does both kinds. `globalValueOf`'s empty case now calls
`madeOf` for the container and for its keys.

**Measured.** `corpus/refine/empty-containers`: `Set.empty`, `Dict.empty`
for keys and values, and `[]` given where `Nat` elements are asked, and
`Set.empty` as a result whose elements are refined, proved;
`Set.singleton -1`, refuted with `n = -1`. Before the change the `Dict`'s
keys were refuted. The refine gate passes, 131 of 131.

### WR102.1 · A probe for the same kind of gap

A probe (`Set`, `Dict` keys and values, `Array`, `Array.Builder`, `Maybe`
and `Result` payloads, records as elements, joins, merges, and a sweep of
programs that must be refuted) found six more refusals of true claims. It
found no false proof: folds, recursion and builder loops that add `-1` to
an empty container, `update`s that write `-1`, a shared `Set.empty` beside
`Set.set -1 Set.empty`, merges with one bad side, and bad keys and values
in `set`, `union` and `singleton` were each refuted. All six are fixed in
§WR102.2:

1. **A join whose sides hold no element loses its fact.**
   `Dict.update "a" (\m -> m) Dict.empty`, and `Array.append` of `[]` and
   a `mapAndKeepJust` whose callback answers `Nothing`, are refuted.
   `knowOneOf` (`Walk/Read.geng`) makes one disjunct a side, an empty side's
   is `False` and a `Nothing` side's names only its tag, so the whole fact
   names no element atom and `F.cone` drops it.
2. **A record element asked of an array that is not a literal** is never
   proved, `countArr a` for `a` of the very type asked among them.
   `owesElements` (`Walk/Read.geng`) answers an `Int` element and a
   container element, and nothing for a record.
3. **A record element known of an argument is lost by a function that
   makes a new container** (`Array.set`, `Dict.values`). `elementsFromNamed`
   (`Invariants.geng`) keeps it in `payloadFacts` only, which
   `madeOfInts` and `madeOfRecords` do not read.
4. **`Dict.set`, `singleton` and `union` keep no record value.** The
   `Table.Made` branch calls `madeOfRecords` (`Walk/Effects.geng`); the
   `Table.MadeKeyed` branch, which every `Dict` row takes, does not.
5. **An `if` or `when` of two `Dict`s drops their keys.** `Cases.geng`'s
   merge calls `madeOf` and `madeOfBranches` for the values only: the
   omission this section fixed for `Dict.empty`.
6. **A merge of a `Maybe` with a written `Just`, or a `Result` with `Ok`,
   loses the payload** (`if c then m else Just 1`). `mergeCustoms`'s
   `intOf` names the payload of the branch that did not write it, an atom
   nothing is known of, and records it as known, so the `oneOf` over the
   branches' elements is skipped.

Five gaps it met are not in any list of what is not followed: `Table`
rows for `Array.minimum`, `maximum`, `popFirst`, `popLast` and `flatten`,
`Maybe.withDefaultLazy`, `Result.withDefaultLazy` and `Result.onError`, and
`Array.Builder.moveWithin` and `appendSlice`, each refused where its
sibling is proved; an unannotated top-level array constant, whose length
is known and its elements not; and `Array.isEmpty a` true, which does not
make `a`'s elements vacuous.

### WR102.2 · The six, and the missing rows, fixed

Each with a case of its own in `corpus/refine/`, holding what must be
proved and what must still be refuted:

1. **A join's empty sides** (`join-empty-sides`). `knowOneOf` leaves out a
   side whose facts alone cannot be satisfied, an empty one or one whose
   callback keeps nothing, so the `or` that is left names the element's
   atom; with no side left there is no element, and the fact is `False`.
2. **A record element asked of an array not written out**
   (`record-elements-asked`). `owesElements` reads a record element by
   `recordElementsAs`, as a read does (§WR98).
3. **A record element through a new container** (the same case).
   `elementsFromNamed` says a record element's refinement of the
   placeholder's fields too, an element fact as `madeOfRecords` writes one,
   besides the payload fact a read used, so `set`, `values` and the other
   rows that make a container from one carry it.
4. **`Dict` rows' record values** (the same case). The `MadeKeyed` branch
   calls `madeOfRecords` for the values, of the `Dict`'s value type
   (`valueTypeOf`), as `Made` does.
5. **A `Dict` merge's keys** (`dict-merge-keys`). The merge calls `madeOf`
   and `madeOfBranches` for the keys too. A `when` of more than two
   branches is not merged, for keys as for anything (`m4-refine.md`), so
   the case's `when` has two.
6. **A `Maybe` or `Result` merge with a written payload**
   (`payload-merge-written`). `mergeCustoms`'s `intOf` answers nothing for
   a branch whose elements are known, so the merge is the `oneOf` over the
   branches' elements, as it is for two arguments.

**The rows** (`element-rows`). `Array.minimum` and `maximum` are `first`'s
`MaybeGives`. `Array.Builder.appendSlice` is made of both builders and
`moveWithin` of its builder and the vacated value. Three effects are new:
`Pops`, `popFirst`'s and `popLast`'s record, whose `first` or `last` is one
of the elements where there is a `Just`, and whose `rest` or `initial`
holds only them; `Flattens`, each element one of an element's, read from
the containers a literal was written with or, failing that, from what an
element of it is known to be; and `Recovered`, `onError`'s payload, the
given one's or what the callback answers for an error nothing is known of.
`Maybe.withDefaultLazy` and `Result.withDefaultLazy` with a lambda are
rewritten where pipes are (`Calls.piped`) to `withDefault` of the lambda's
body, its parameter bound to `{}`.

**Measured.** The six cases and `empty-containers` report as they should;
the probe's soundness sweep still refutes every program that must be. The
refine gate's `element-table` case holds the new rows to `core`'s
signatures.

## WR103 · A `when`'s value merged from up to 32 branches, and past them with no condition (2026-12-11)

**A `case`'s value is merged from up to 32 branches, each value under its
branch's condition, where D850 merged an `if`'s two. Past 32 an `Int`, or a
container's measure, elements and keys, is one of the branches' values with
no condition, and a record or a custom type is unknown, as before (Dgmk68).
`corpus/refine/many-branches`.**

D850 merged only two branches because "a `when` over many literals, as
`core`'s tables are, would be a disjunction of hundreds". That was a
guess at the cost. This section measures it. There were two limits, not one:
`Cases.mergeValue`'s `two` for containers, records and custom types, and
`Walk.Case`'s own test for an `Int`-valued `case`, which merged any number
only while a measure's definition was unfolded.

**The cost, with the conditions.** Each limit raised with no cap, a
program whose one claim reads a `when` of N literal `Int` branches
(`getProven x a` behind `x < Array.length a`), `geng make` of it, wall
time:

| branches | seconds |
|---|---|
| 3 to 32 | 0.70 to 0.74 |
| 48 | 0.95 |
| 64 | 1.55 |
| 96 | 5.07 |
| 128 | 13.93 |
| 192 | 70.39 |
| 300 | 684.6 |

The baseline is 0.7 s. Above it the cost grows as the fourth power of the
branches: 64 to 128 is 16 times, 128 to 192 is 5.3 times (1.5⁴ is 5.1).
The values' disjunction is not the cost; their conditions are. The fallback
branch's condition is that the scrutinee is none of the N - 1 literals, and
each `!=` is a split.

**The cost, with no condition.** With the result only one of the values,
64, 128 and 192 branches take 0.71 to 0.75 s, and the 300-branch
program 0.83 s against 684.6. The 300-branch program's other claim,
`useNat (table k)` with `table` the same `when` and no signature, is
proved as well, where with the conditions it was refuted. An array's
length and elements past the cap, the same way: 33 and 64 branches 0.72 s,
192 branches 1.53 s.

**So the rule is two-sided.** Up to `Cases.mergeCap`, 32, every branch's
value under its condition, as an `if`'s are. A claim that relates the
result to the scrutinee, `when k is 0 -> 1; 1 -> 2; _ -> k` read as
positive for a `Nat` `k`, holds. Past 32, where a `when` is a table, the
value is one of the branches', which is what a table's claims need (a
bound, an index), and costs nothing measurable. A record or a custom type
past 32 stays unknown: its merge reads the conditions for each field and
tag, and none of the measured programs had one. The probe walk merges
nothing, as D850 has it.

A refusal past the cap says why: the fact's origin is "from the case on
line 93 (40 branches: not which gave which)", so a reader sees why the
condition is missing.

**`corpus/refine/many-branches`**, 11 goals. Proved: a three-way `when`
over a custom type, a claim that needs the fallback's condition, 40
branches read as an index, 40 arrays' lengths and their elements. Refuted,
with their values: a branch of -3 among three, a fallback that answers its
argument, a branch of -1 among 40, an empty array among 40, an element of
-1 among 40, and the claim that needs the fallback's condition, past the
cap, a false refusal kept to show the cap.

**What it changed.** puritty's `geng checks` (`app/linux`): 3,355 checks
hold before and 3,360 after, `menuPlace`'s sums that cannot wrap 11 to 16;
of the fallback lines that run, four now name values they run under
(`draw`, `sceneWith`, `fill`, `dispatchOther`) and three name more of
them (`terminalMain`, `askOf`, `readied`), and nothing else moves. All of that is the containers' and records' merge; the
`Int` merge moved nothing there. Its time is noise: 114.7 s at 1.27 GB peak with the checker before, 118.4 s at 1.23 GB after, and 113.5, 115.5 and 116.2 s in three runs of the new merge on the way. The refine gate's 136 cases
report as they did, in 306 s before and 313.5 s after with the new case; the refine
suite in 23 s and 21 s; `core`'s 807 goals are proved as before, and `oracle` holds, 121 programs.

## Dgmk68 · A `case`'s value is merged from up to 32 branches under their conditions, and past them with none

D850's two branches were a guess at the cost. Measured (§WR103), the
conditions cost nothing to 32 branches and grow as the fourth power past
it, while a merge without them costs nothing at 300. So up to
`Cases.mergeCap`, 32, each value is under its branch's condition; past it
an `Int`, a container's measure, its elements and a `Dict`'s keys are one
of the branches' values, and a record or a custom type is unknown. A
refusal past the cap names the branches in its fact's origin. Rejected: a
cap with nothing past it, since the 300-branch table then proves nothing
it reads; and no cap, since a 192-branch table took 70 s.

## Dgmk25 · Lengths first, then refinements on `Array`'s and `Array.Builder`'s elements by a table of `core`'s functions

Gilbert, 2026-11-17, taking §WR28.5's leanings: the lengths `core`'s array
functions do not give, first; then element refinements on `Array` and
`Array.Builder`, read and owed by a table of `core`'s functions, an
element's predicate naming what a field's may (other fields and
arguments); `Maybe`'s payload after, on the same machinery.

## Dgmk26 · An array's element is a name of its signature, carried as `Named.element` on the wire

The element of an `Array` or `Array.Builder` at a signature's position is a
name of that signature, its path the position's and a last step `Element`
(`Core.StepElement`), read only by its own predicate. On the wire it is
`Named`'s field 6, not a step code, since every code is already an argument
or the result and a pure addition keeps the version (§WR30.2). The checker
keeps a fact over one element for each array, known only of an element
read, and a table of `core`'s functions for what they do with elements.

## Dgmk27 · An element a callback made is learned by walking the callback again

An array a callback made keeps the callback with its element fact, and an
element read or owed walks it again, with fresh binders, an element of its
array or an index within its ends, and the facts where it was called;
the result is the element (§WR31). A formula with existential atoms was the
other way, and fails at atoms named by their operands.

## Dgmk28 · A record alias's field's element is a field element beside its invariant

The elements a record alias's fields name are `Alias.elements` in Core,
each its field, the record's name and a `Named` at `[StepArg 0,
StepElement]`, beside `invariant` rather than in it, since an element's
predicate holds of each element and the invariant of the record; on the
wire `Alias`'s field 5. The checker asks them where it asks the invariant
and knows them where it knows it (§WR32).

## Dgmk30 · A `core` `BigInt` that is each platform's own integer

Gilbert, 2026-11-18, taking §WR34.6's leanings: the wide type is a `BigInt`
in `core`, named `BigInt`, whose JavaScript value is JavaScript's `BigInt`,
whose BEAM value is an Erlang integer and whose native value is a limb
array written in the C runtime; a fixed width is a refinement of it. Geng's
own code stops using `gren-bignum` altogether: the checker's `Lin` and its
neighbours, `gren-toml`, the benches and their manifests move onto `core`'s
`BigInt`, and `gren-bignum`'s `BigDecimal`, which `gren-toml`'s floats are,
moves into `core` beside it; puritty's manifests, which name `gren-bignum`
only for `gren-toml`, drop it in the same piece. A predicate may hold
`2 ^ k`, both sides literals, folded to one constant. The order is
§WR34.6's: the type and its run time first, then the checker's reading of
its operations, then `2 ^ k`.

## Dgmk31 · A predicate's `^` folds where it is canonicalized, its exponent 0 to 4,096

Dgmk30's `2 ^ k`, both sides literals, is folded by the compiler before
anything reads the predicate rather than read by the checker, so no reader
after it, the type checker's operator table, the wire, the checker's term
reader, learns a new operator; a side that is not a literal, an exponent
below zero and one past 4,096 are refused where they are written, the
number being one a type is written at (§WR37).

## Dgmk38 · A cone is grown from an index of its facts, and a branch's definitions are found by key

A goal's facts are indexed once, conjuncts and tested definitions by the
atoms they read, and a cone grows by a worklist from it; a conjunction's
conjuncts share the index. Definitions are filed by key and prefix as they
are made. Neither changes a cone (§WR49).

## Dgmk39 · The facts the walk learns are indexed in its state as they are learned

`State.known` is indexed as it grows, each part with the scope its fact
holds in and its place, and a question takes a learned part only where
that scope holds and, for a sum's obligation, if it was learned before the
sum; the definitions are filed by the atoms they read as they are made. A
question indexes only its `Env`'s facts. No cone changes (§WR50).

## Dgmk40 · A record's field at a signature's or a variant's position may name its elements, by a field step in the name's path

Gilbert, 2026-11-20, taking §WR32.5's last leftover: `f : { cells : Array
(c : Int where c < 256) } -> ...` and `type T = T { cells : Array (c :
...) }` name a field's elements where the record is, as a record alias's
field does. It extends the split TO6 and TO17 already make for a field's
value to its elements: at a signature's or a variant's position it is a
contract of that crossing, asked where a value crosses it and known on the
other side; on a record alias it is the type's invariant, asked where a
record of the shape is built or updated and known wherever one is met.
Where both apply to one record, both are asked and known. The name's path
gains a step, `StepField name`, after its positional steps and before an
element or a key; on the wire it is `Named`'s field 8, the field names in
order, a pure addition that keeps the version (as Dgmk26's field 6 did).

## Dgmk37 · A function passed by its name for a callback `core` hands elements is the lambda that calls it

Where `core`'s table says a callback is handed elements, a function's
name, or a partial application of one, is read as the lambda that calls
it with the rest of its arguments, as D853 reads one passed for a refined
callback, its arguments named as the function names its own unless that
would capture a name (§WR48). D829 holds everywhere else.

## Dgmk36 · A callback handed only its container's elements says so with `member`

A function promises its callback only elements of its container by
refining the callback's argument with `Array.member x items`,
`Set.member x s` or `Dict.member k d`, a call a program could write and no
new grammar. The checker reads it as where the value came from, an atom
an element read out of the container makes true, never as a comparison,
so the type is asked for no `Eq` or `Ord` (§WR47).

## Dgmk35 · A `Dict`'s value is its element and its key a step of its own

A `Set` is a container of one argument, refined as an array is. A
`Dict`'s value is its element, `StepElement`, and its key a new last
step, `StepKey`, on the wire `Named.key`, field 7; the checker keeps its
keys' facts as a container of their own beside its values', so every
element rule reads them unchanged (§WR46).

## Dgmk34 · A loop's own `Array.set`, `update` and `get` go through the transient

`Core.Pass.ArrayTransient` takes a loop that sets, updates and reads
elements of the array it hands back to itself, in its own body, under
D976's `linear`, natively and on JavaScript: `arraypop` takes a loop that
writes, a pop's or a set's (§WR40). A step function the loop calls is not
followed; that loop's memory is a builder (Dgmk33).

## Dgmk33 · A step loop's memory is an owned builder, and an element a callback is handed carries its fact

A loop that steps a large array writes it as an owned `Array.Builder`,
in place on every target and promised by the ownership checker; nothing
is built to write a plain `Array`'s `set` in place across a call
(§WR39.5's option 3). `ArrayTransient` taking `Array.set` (option 2) is
measured before it is decided (§WR39.7). The checker's gap is built next:
an element a callback is handed carries the array's element fact wherever
the callback is walked, not only where its result is made (§WR39.3).
Built in §WR42, with a `let`'s constant read as a top-level one is.

## Dgmk32 · A predicate's `2 ^ k` is code's `pow` with an `Int` exponent, known by its facts

A predicate's `b ^ k` with a literal base of at least 2 and an exponent a
value names is written `b ^ fromInt k`, so the exponent is an `Int` at
every integer type, as a width is, and the call is the one code's
`2 ^ BigInt.fromInt k` is; the checker knows it by the facts of `pow`
(`powLemmas`), not by a new operator in its arithmetic, and at a fixed
width it is code's, wrapping past the type (§WR38).

## Dgmk29 · A `Maybe`'s payload is its element

A `Maybe` is an array of at most one: its payload is named and refined
where an array's element may be, carried as an element is in Core and on
the wire, and its fact kept under the `Maybe`'s own key, known where a
match finds `Just` and owed, under its tag being `Just`, where one is
given (§WR33). A payload that is not an `Int` keeps its refinement as
written, known of the one payload its key names, as a constructor's
contract is. A step of its own for a payload, and a wire field for it, was
the other way, and would carry what `Element` carries.

## Dgmk21 · Bit operations between values are answered by a SAT solver written in Geng

Gilbert, 2026-11-16, of §WR21's options and the plan §WR22 opens with: a
question whose cone holds a bit operation between values, a shift by a
value or `popCount` of a value is bit-blasted, at widths no value
overflows, and answered by a CDCL solver written in Geng, in a package of
its own; every other question goes to the Omega test as before, and Z3
stays the oracle. Predicates take those operations and `popCount` only
once the solver answers them. The prototype (§WR22) is fast enough.

## Dgmk22 · A record update on JavaScript is a spread where it is written

`{ r | f = v }` is `{ ...r, f: v }` in the JavaScript, in place of a call of
`_Record_update` (D288), which copied key by key and kept a copy of 20
fields or more as a dictionary (§WR24). An update made in place is
`_Record_assign` as before.

## Dgmk23 · A question of bit operations between values the Omega test does not prove is the bit-blaster's

When the Omega test does not prove a goal and the question names a
`Bitwise` call between values, `Geng.Refine.Blast` answers it: proved,
refuted with its model's values made small, or undecided past 100,000
conflicts. The oracle gate holds those questions as bit vectors, from
`; define` lines the checker writes (§WR26).

## Dgmk24 · A predicate may hold `Bitwise` between values and `popCount`, each the atom code's call is

As §WR27 says: `BIT OPERATION BY A VALUE` is gone; `Bitwise.popCount` takes
one operand written as a remainder's; and a call the checker cannot read by
a constant is the atom the same call is in code, which the bit-blaster
reads.

## Dnene64 · The front end's first build is unchecked; its second checks it and must match

**What happened (2026-11-21, nene).** After 74 commits of geng-lang and 33
of the fork were pulled, `devbox run build` built the binary and failed in
`build_front_end.sh`: "CANNOT CHECK OWNERSHIP … I cannot read
core.Array.corepb: byte 37576: UnknownField { number = 6, wireType = 0 }".
The front end is built by the previous `app` driving the new `geng`. The
new binary writes Core in its format, which had grown a field since
(Named's field 6, an element's refinement, §WR30, which `core`'s `Array`
now uses), and the old `app`'s ownership checker reads that Core with the
decoder it was built with, which refuses a field it does not know. nene's
`app` was from 2026-11-18; gmktec7's, rebuilt as each change landed, had
never fallen behind one. §WR14's new primitive was the same failure.

It was got past by copying gmktec7's `app`, built at the same fork commit
(`cce34a5c`): the bundle is JavaScript and the same on every machine, and
the build from it gave a bundle byte for byte its (SHA-256 `e40ded97…`).

**The decision.** The first of `build_front_end.sh`'s two builds sets
`GENG_BOOTSTRAP`, and the binary takes a build with it as checked
(`Generate.refinementCut`): nothing is staged, so the old `app` reads no
Core. The flag is the binary's because the binary is the new one in that
build; the old `app` could not learn a flag of its own. The second build is
the new bundle's of itself, with its own ownership and refinement checkers,
and must give the same bundle byte for byte before it replaces `app`, as it
already had to (§G49.2), so no bundle replaces `app` that has not passed
its own checks.

*Narrowed 2026-11-21 (§WR66, review R13):* the flag took any build as
checked, wherever it was set. It is honored only when its value is the
directory the running binary is in and the build is run from there, which
`build_front_end.sh` now sets, and then the binary says `UNCHECKED BUILD`
on stderr.

**Measured.** With `app` from 2026-11-14, older than every wire change of
the week (the gates mirror's on gmktec7, SHA-256 `7f75caad…`): built without
the flag, the failure above, byte for byte; through `build_front_end.sh`,
success, and `app` is `e40ded97…`, the bundle gmktec7 built.

**When the compiler is Geng's alone.** This failure goes with the Haskell
binary: a self-hosted compiler's first stage is the old compiler writing and
reading its own format, and the second the new one, with caches kept apart
by the compiler's key. What stays is the bootstrap every self-hosting
compiler has: the first stage must compile the new sources, which fails
when they (or `core`, which it compiles too) use what the old compiler does
not have, or pass only a newer checker than its. The answer carried over
from here: the first stage is built unchecked, the second with every check
and must reproduce itself; and a pinned bootstrap compiler, a release, the
sources of the compiler and `core` held to what it compiles by a gate, as
Go's bootstrap toolchain and Rust's stage0 do. In the register
(`open-items.md`, with the self-hosted compiler's item).

## Dnene65 · An element's own measures, a `Dict`'s value in a record alias's field, and an index `initialize` hands

Three gaps puritty's refinement pass met (puritty `docs/refine-survey.md`
RS7), each closed here.

**1. A record alias's field may name a `Dict`'s values.** `{ quant : Dict Int
Quant }`, `Quant` a refined alias, was `MISPLACED REFINEMENT`, where an
`Array`'s element in the same place was allowed (Dgmk28) and a `Dict`'s
value in a signature too (Dgmk35). `Canonicalize.Type.aliasFieldElements`
now takes a `Dict`'s second argument as the field's element (its value, as
the checker reads it), the key left as written (`fieldContainer`).

**2. An element's own measures.** The fix above let puritty write the
field, and showed the larger gap under it: an element that is itself a
container, refined by its own measure (`Array (q : Array Int where
Array.length q == 64)`), was neither known where one is read nor asked
where one is given; the checker followed `Int` elements and a `Maybe`'s
payload only. Now, for an element of that kind:

- **Known where it is read.** The refinement is kept for the container
  (`payloadFacts`, which a `Maybe`'s payload used alone), and
  `knowPayload` reads it for a payload of the container itself and of every
  container it is within (§WR47), so `get`'s `Just`, a `Dict`'s `get` and
  a record field's are each known it.
- **Asked where it is given.** `madeOf` keeps, beside what it kept of `Int`
  elements, the containers given as a container's elements and those its
  elements came from (`madeContainers`). An element asked is then one of
  the given, its measure theirs, or an element of a source, which has one
  and is what the source's refinements and making say of it, two sources
  deep. `core`'s `Dict.empty`, `Set.empty` and `Array.empty` are made of
  nothing and count 0, so anything holds of their elements; `[]` already
  was.
- **`withDefault`'s value** is the default, its measure the result's, where
  there is no payload, and the payload, what its containers say of their
  elements, where there is one: `Maybe.withDefault (Array.repeat 64 1)
  (Dict.get k quants)` is 64 long, as `Vt.Jpeg` reads its tables.
- **Not followed**: elements a callback made (`map`, `initialize`), which
  stay refused as they were, and records' and customs' elements.

**3. `initialize` hands its callback an index from `offset` to `offset +
n - 1`.** It said only the array's length; its callback's argument is now
`(i : Int where offset <= i && i < offset + n)`, which the lambda knows as
any callback's refined argument is (`indexedMap` and `indexedFoldl` already
said theirs). `indexedKeepIf` says its index too, and the helpers both
hand their callbacks to (`indexedKeepIfHelp`, the primitive
`Array.Transient.generate`) say the same, so `core`'s own goals are proved
and not left unchecked. `Char.fromCodeProven` is the character of a code
`fromCode` answers `Just` of, with no `Maybe`; `Maybe.orElseLazy` is a
grammar's next alternative, made only when the one before is `Nothing`, so
that a library's alternatives are not written as fallbacks (gren-toml's
were, below).

**The libraries puritty takes** (puritty `docs/refine-survey.md` RS9):
gren-toml, gren-argparse, gren-civil-time and gren-i18next report no
fallback that can run unmarked, none that never runs and nothing open.
gren-toml's marks were then read for what `meant` is for, a fallback that
runs by design: its grammar's alternatives are `orElseLazy` and
`Result.onError` chains, its upserts match a `Slot` of `Absent` and
`Present`, `Toml.Ast.Document` says it has its last line, `TableArrayValue`
at least one table and `Toml.Literal.key` a key of at least one part, which
prove its empties, 78 marks to 57.

**Measured.** `corpus/refine/element-measures`: an array's, a `Dict`'s and
a record's `Dict` field's element read and proved, and `withDefault` with a
default of 64 proved and of 3 refuted; a literal's, a `Dict.set`'s
and an empty record's elements asked and proved; a pushed element of 64 onto
refined elements proved; one of 63, a `Dict.set` of 63, an array of plain
arrays and a callback's elements refused, each with its counterexample.
puritty's `Vt.Jpeg` keeps its quantization tables as `Dict Int Quant` in its
`Parsed` record, with no wrapper type, and `unzigAt i` in `Array.initialize
64 0 (\i -> …)` needs no clamp. One finding in puritty's own code by the
`initialize` change: an input method's preedit span, `p.first + p.length`
from the X server, could wrap, and is now clamped to the old text.

## Dnene66 · A `BigInt` narrowed to an `Int`, `BigInt`'s bits between two values, an `if` as a record's field, and the bit-blaster's words

Four requests from a program generator that writes Geng: its output keeps
wide values as `BigInt`, cuts them down to `Int` to index arrays, and holds
its memories as refined arrays in records. Each request came with a
reproduction, refuted or slow where it should be proved and quick.

**1. A narrowing the checker sees through.** `BigInt.toInt : BigInt -> Maybe
Int` said nothing, so `Maybe.withDefault 0 (BigInt.toInt x)` of an `x` from
0 to 31 was refuted at -1. `toInt` now says it:

    toInt : (value : BigInt) -> (r : Maybe (n : Int where BigInt.fromInt n == value) where Maybe.isJust r == BigInt.fitsSigned 32 value)

and `BigInt.toIntProven`, its `Just` for a value known to fit, has no
`Maybe`. Three things made that signature possible, each in the fork's
canonicalizer or the checker:

- `BigInt` names its own exact functions by its own name in a refinement,
  `BigInt.fromInt n`, as `core`'s containers name their measures (§RF27),
  typed from the table (`bigIntAnnotation`), since its own annotations are
  not solved where its signatures are;
- a `BigInt` test (`isZero` … `fitsUnsigned`) is a condition, which `==`
  may compare with another (`bigIntTests`);
- the two narrowing primitives `toIntProven` is made of are read exactly,
  `i64_to_i32` as `toSigned 32` and `big_to_i64` as `toSigned 64`, through
  remainders as `Bits.read` reads `toSigned` (`ONarrow`), where each was a
  value known only by its type's range. A value that fits is itself.

`withDefault`'s payload then carries the `Just`'s fact (Dnene65), so the
generator's code is proved as written.

**2. `BigInt`'s `and`, `or` and `xor` between two values.** By a constant
each is exact (§WR36); between two values each was an atom the bit-blaster
has no word for, refuted at -1 for two operands below `2^32`.
`Atom.bigIntBitLemmas` gives each such atom what two's complement over
unbounded integers says of it: `and` of a value at least 0 is from 0 to that
value, and of two below 0 below 0; `or` of two at least 0 is from the larger
to their sum, of one below 0 below 0; `xor` of one sign is at least 0, of
two at least 0 at most their sum, of two signs below 0; and for each power
of two the question holds a constant at or one from, operands from 0 to
below it give a result from 0 to below it, as `powLemmas` takes its
exponents from the question's constants (§WR38).

**3. An `if` as a record's field.** `{ cells = if c then Array.set i d
m.cells else m.cells }` kept the cells' length and lost their elements'
range, where the same `if` as a function's result, or around the whole
record, kept both. `Cases.mergeValue` merged the branches' containers'
measures and not their elements; it now says each element of the merged
container is one of a branch's (`madeOf`, as a container a function builds
from its sources is, Dnene65).

**4. Checking time.** The generator's programs are one large step function
each. Two, measured on nene:

| program | goals | before | after the bit-blaster's words | and the kept atoms |
|---|---|---|---|---|
| 255 lines | 37 | 15.9 s; 955,366 clauses | 140,817 clauses | 7.1 s |
| 941 lines | 179 | 15.8 s | 16.0 s | 8.7 s |

Wall times of `geng make`, the checker included, each taken with gates
running beside it, so each is if anything high.

Every column is with items 1 to 3; the second program's 3 refuted goals
were item 1's, and it is 178 proved and 1 undecided in both. Its time on
the generator's machine, several minutes, was with an older compiler.

The profile (`GENG_REFINE_PROFILE`, `m4-investigate.md` I1) counted the
Omega test alone, 1,278 tests for the first, while a CPU profile put most of
its time in the bit-blaster's SAT solver. Each question now records the
bit-blaster's clauses and its solver's conflicts, and the profile shows both
beside the tests. Five questions took about 190,000 clauses each: every
`Int` atom was a word of 32 bits, though the program's values are of 2 to
4 bits, and every sum and comparison over them was as wide. Two changes to
`Blast`, each exact:

- **An atom's word holds its range and no more.** `rangesOf` takes the
  ranges the question's conjuncts give its atoms: an atom's own bounds, and
  through each equality and inequality over several from the others' ranges
  (`s = last + 2`, `s = 4 * q + m`), a few rounds over; and a disjunction's
  as the hull of its branches', so that a value an `if` chooses,
  `(c && v == 1) || (not c && v == 0)`, is from 0 to 1. Every value that
  satisfies the question is within them, and the narrower word extends to
  its type's width wherever an operation reads it, so the answers are the
  same.
- **A fact every value of its atoms' words satisfies is `True`**, and one
  none does `False`, with no sum built: the type's range each atom is stated
  within, above all, two 34-bit comparisons for every atom before.

A third program, about 6,300 lines in one function, ran 40 minutes without
an answer before and still does: sampled over five minutes, most of its time
was in taking the atoms of very deep formulas, a nested `if`'s merged value
defined over its branches' conditions. Two places took them again for each
question though `define` keeps them (`State.readers.reads`): the cone,
opening a definition it reaches, and the lean question's test of each
definition for a sum it does not reach; and leaving a branch took them for
each definition about the value. Each now reads the kept atoms, and the
same five minutes spend 69,144 samples there where they spent 232,544. The
program then ran its checking thread out of JavaScript heap at 33 minutes:
the formulas' size is the question, kept in `open-items.md`.

The first program's 37 verdicts are the same; its clauses fall 6.8 times
and the SAT solver's own functions took over 5 s of its busy time before, and
the bit-blaster with its solver takes 2.2 s now; the Omega test
is now the larger part. The second's time was not the bit-blaster's (no
question reached it), and its one undecided goal, a record invariant of 94
conjuncts, is the same with and without the change.

**Measured.** `corpus/refine/bigint-narrowing`: the narrowing through
`withDefault`, `toIntProven` of a value below 256 and of a masked one, `xor`
of two below `2^32`, `or` between its operands and 256, `and` at most its
non-negative operand, and the `if` as a record's field, proved; a default
outside its range, `toIntProven` of any value, an operand of 9 bits against
a bound of 8, a negative operand to `or`, and a branch writing 256 into
elements below 256, refuted, each with its counterexample. `core`'s own
goals in `toInt` and `toIntProven` proved (the refine gate's `core` case).

## WR106 · A sum's range is known where the sum is done (2026-12-30)

The number is `main`'s next: §WR105 is there and not on this branch. `main`'s
account is `m4-lemmas.md` §LM53.

**The checker proved a falsehood**, in 0.1.0 and 0.1.1 too. A random program on
`main` met it, and it reduces to:

```geng
atLeast : (a : Int) -> (r : Int where a <= r)
atLeast a =
    5 + (if a < 0 then a + 2147483642 else 0)
```

It built, and `atLeast 100` is 5. A question that reaches a sum's atom takes
the sum's range as known, since the sum owes it (D799). It owes it under the
facts where it is done, and the range was taken as known everywhere: with the
sum's definition it says `a <= 5` of every `a`.

- **Dgmk147 · A sum's range is a bound only where the sum is done.** Each
  alternative's scope keeps its condition where the checker states it exactly
  (`Env.conditions`, `Facts.enterWhen`), and a question knows the scope it is
  asked in (`ConeIndex.scope`). A sum done in a scope the question is not in is
  `far` (`Goals.gatherFrom`): its range is a hypothesis under the conditions of
  the scopes between them, and is not known where one of those is not.

**Held by** `corpus/refine/branch-sums`: eight false shapes refused and two
true claims proved.

## WR107 · A record that extends a variable extends what it becomes (2026-12-30)

Not the checker's, but the second fix of the same day, so it is written here.
**Native programs computed wrong answers**, in 0.1.0 and 0.1.1. Of `type alias
Tables a = { a | beans : Array Int, zed : Int }`, a function that takes a `Tables
c`, or a `Tables { b | code : Int }`, read the wrong memory: `-673185779` for
`8,107,10`. node and the BEAM find a field by its name and are right.

**Two causes.** Putting types for variables left a record's row, the `a` of `{ a
| ... }`, as it was, in the front end's aliases (`AST.Utils.Type`), in lowering, in
`Case`, `Specialize` and `InPlace`, and in the Geng packages' ownership checker
and two backends. `Core.Pass.Mono` finds nothing for that row and closes the
record at the fields it can see. There is one rule now, `Core.extendedRecord`
and in Geng `Core.extended`: a row that is one of the variables is renamed, or is
the fields and the row of the record it stands for. And `Mono` did not know that
the `k` of `Box k` is a row, when it is `type Box r = Box { r | zed : Int }`, and
laid the record out without it; `rowParams` finds such parameters.

**Held by** `corpus/accept/extensible-aliases`, whose records have fields on both
sides of the alias's own, and which is wrong only natively. And once by `main`'s
random programs (`fuzz_layout.py` there): the first eight were all wrong or did
not compile with 0.1.1, and twelve of twelve print natively what they print on
node with this. `main` also checks each value's layout after `Mono`
(`Geng.Pass.Layout`); that is not brought here.

## WR108 · A generic function a loop's callback captures is captured once for each type (2026-12-30)

**A crash, or a wrong answer, from ordinary code**, in 0.1.0 and 0.1.1,
only natively:

```elm
let
    choose a b = if flip then b else a
in
Array.foldl (\n acc -> { i = choose (acc.i + n) acc.i, f = choose (acc.f + 0.5) acc.f }) start items
```

`FoldSpec` copies a loop for the function it is handed, and what that function
captures becomes a parameter of the copy. `choose` is one name and is used at
`Int` and at `Float`; a parameter has one type, and was given the first. `Mono`
then made the copy of `choose` for an `Int` and called it with a `Float`, which is
handed over in another register. One that reads a field of two kinds of record
reads both at the first's offset. Where every type is a pointer nothing went
wrong.

`FoldSpec.apart` gives a name used at several types a name for each before the
copy is made, and the caller hands it over once for each. One used at one type
is as it was. And `Mono` types a local whose quantifier names a variable that the
definition around it has a type for as it judges it, where it wrote `{}`.
**Held by** `corpus/accept/captured-generic`.

## WR109 · `appendNarrowed` compares its ends before it subtracts them (2026-12-30)

From `main` (`m4-lemmas.md` §LM57 there), which found it by calling every
promise in `core`'s signatures at random. Natively
`Array.Builder.appendNarrowed 5 -2147483648` took `stop - from` past `int32_t`'s
end, to a count of two billion, and copied that many: a segmentation fault, in
0.1.0 and 0.1.1. §WR77's case for it tried a `stop` before `from`, but only by
one. `Test.Contracts` has the ends now, on node, the BEAM and natively.

## WR110 · A name used again in another scope is never read for the first (2026-12-31)

From `main` (`m4-self-host.md` §SH104, §SH105 and §SH108 there), which found
these with random whole programs and with this repository's own, renamed. All
four are in 0.1.0 and 0.1.1. The rule is that no binder shadows another:
the front end refuses it, `Core.Lint` states it, and the passes rely on it.
Four places broke it or were broken by it.

- **The inliner, on every target: a wrong answer with no error.** A `let` in a
  `when`'s subject moves out over the branches, and one may bind its name
  again. What the inliner knew of the first was then read for the second:

      when (let r = { a = z, b = 2 } in …) is
          Just n -> Array.map (\r -> r.a + n) [ … ]

  answered with `z + n` for every element. When a branch binds one of the
  scrutinee's names, the scrutinee's are now renamed first (`moved`, for a
  `let` and for a `case` pushed into another's branches); a partial
  application's arguments are not moved to where a name they bind is bound; and
  a name bound again is no longer known.
- **JavaScript: a closure read another `let`'s variable.** `Float` puts two
  `let`s that were beside each other in one run, and both `one`s were one
  `var one`. The closure kept from the first read the second.
- **JavaScript: a `TypeError`.** A closure made in a loop is made by a function
  of what it captures (`lifted`). A recursive function that captures nothing of
  the loop's captured itself, `var go = $mk0(go)`. It stays where it is.
- **`floatin`**, which moves a `let` into the branch that reads it, may land a
  name bound inside that `let`'s value under one of the branch's. No wrong
  answer from it is known.

`Core.Apart` gives a variable bound within another of its name one of its own,
`one$again1`, which a source map still calls `one`. It runs on what `Float` and
`FloatIn` made, and on each definition before JavaScript is written.

**Held by** `corpus/accept/let-name-again-beside-a-closure`,
`let-moved-among-its-names`, two rows of `closure-in-tail-loop`, and
`Core.ApartSpec`.

`core`'s own `Set` and `Time` get such names, and their Core is otherwise what
it was, so the simulation gate's recordings `hello-beam` and `hello-native` are
made again.

## WR111 · A wide value's remainder is small and its quotient is not (2027-01-01)

From `main`'s `m4-lemmas.md` §LM60; `0.1.0` and `0.1.1` have it. This was proved:

```
noLess : (b : UInt64) -> (r : UInt64 where r >= b)
noLess b =
    if Bitwise.popCount b <= 9 then 18446744073709551615 else Bitwise.complement (Bitwise.and 1 b)
```

`and 1 b` is `modBy 2 b`, an `Int` whatever `b` is. Its lemma is `b == 2 * q + r`, and
`q` was named with the remainder's type. The Omega test is given no range for `q`,
and is right; the bit-blaster makes each atom a word of its type, 32 bits, which
said that `b` is below 2^33. Every claim false only of larger values was then
proved. A quotient is held to its type only where that holds every value of the
dividend's (`Atom.heldToType`); any other gets a word as wide as its values.
`corpus/refine/wide-remainder` has the claim at `UInt64` and `Int64`, both refuted
now, and a true one that is still proved.

`oracle` held Z3 to the same mistake, since `oracle_bits.py` gives an atom the range
of its name's type, and so it agreed with the false proof. It has the same
correction, and now agrees with the refutation.

## WR112 · What is exact is not held to the type it is named for (2027-01-01)

From `main`'s `m4-lemmas.md` §LM61, and its §LM50 for measures; `0.1.0` and `0.1.1`
have all of it. A refinement's arithmetic is of integers of any size (D809). These
were held to `Int` because their names say so, and each then proved anything:

- **a remainder by what may be past the type**, `modBy (x + x) a`, or by a negative
  divisor at an unsigned type (`Atom.heldToType`), and one by what may be 0, which is
  the dividend (`Blast.remainderWord`);
- **the value a model is corrected with** (`Goals.remainderExact`), wrapped where the
  lemma is exact;
- **`Bitwise` by a constant on a product** (`Bits.read`), which reads its low bits;
- **`c // -k`**, named with no type, and so an `Int`'s at `Int64`;
- **a user's `@measure`** (`Predicate.isExact`), which is what its body computes: of
  `l.first + l.first` with both 2147483647, `size r == 12` was proved. It has no range
  now, and the bit-blaster leaves out a fact that reads one unless the facts bound it.

`corpus/refine/exact-past-its-type` has one of each, and true ones beside them, proved but for one.

## WR113 · A large question may take fewer conflicts (2027-01-01)

From `main`'s §LM62. The conflicts a question for the bit-blaster may take and its
clauses, multiplied, stay within a billion (`Blast.conflictsWithin`): a product of two
`Int64`s beside a bit operation took `main` 251 s to be left undecided, and takes 18 s.

## WR114 · A comparison of versions knows what a remainder is (2027-01-01)

From `main`'s `m4-lemmas.md` §LM63; `0.1.0` and `0.1.1` have it. `Semver.implies` gave
the solver each atom's range and nothing of what a remainder is of its operands. So a
requirement added that is true of every value, `modBy 4 x < 4`, was MAJOR, for
`r[m/4/0;1:p_a0] = 4`.

- It is given `Atom.remainderLemmas` and `Atom.callLemmas`, as a goal of the checker is.
- The values shown are worked out from their operands (`Semver.settled`), and where
  none then break the requirement the answer is that the checker cannot decide.
- Each is written as code writes it (`Show.linWritten`, `Show.remainderWritten`).

`corpus/refine/semver/arithmetic-holds` is a PATCH that was MAJOR, and
`arithmetic-broken` has the values.

## Decisions

- **Dgmk5** — the plan and its answers (above).
- **Dgmk6** — `//` and the remainders in predicates; one atom for each
  remainder (§WR5).
- **Dgmk7** — `==` on records is the compiler's instance, walked where it
  is called (§WR6).
- **Dgmk8** — equal calls give equal results: a call's atom named by its
  function and arguments, with Ackermann's clause (§WR7).
- **Dgmk9** — a top-level helper is walked at its calls only when that can
  add no goal there (§WR8).
- **Dgmk10** — the report as JSON, versioned, in the file
  `GENG_REFINE_JSON` names (§WR10).
- **Dgmk11** — `@candidate`: refinements asked and not required, on a
  value nothing names (§WR11).
- **Dgmk12** — `Bitwise` by a constant is exact, `shiftLeftBy` wraps, and
  a predicate's needs a constant (§WR12).
- **Dgmk13** — a case of a constructor bound in place drops what follows a
  branch that always matches (§WR13).
- **Dgmk14** — `popCount` is a `Bits` method, `popcnt` a primitive at every
  width, and the checker bounds it (§WR14).
- **Dgmk15** — every integer type is read as `Int` is, with its own range,
  its atoms typed by name, and a predicate typed as code is (§WR15).
- **Dgmk16** — a goal that is a conjunction is asked one conjunct at a
  time, each with its own cone (§WR16).
- **Dgmk17** — the refinement checker runs on the CLI's worker, and
  answers its goals as the report's JSON (§WR17).
- **Dgmk18** — what a split settles is settled in every `or` before the
  next test, and the Omega test does each step's work once (§WR18).
- **Dgmk19** — a fact is shown as the conjuncts its goal reached, and
  split once where it is made (§WR19).
- **Dgmk20** — `Bitwise` is read at its own type, and each remainder a
  reading makes is typed by the range it takes (§WR20).
- **Dgmk21** — bit operations between values are answered by a SAT solver
  written in Geng (§WR21, §WR22).
- **Dgmk22** — a record update on JavaScript is a spread where it is
  written (§WR24).
- **Dgmk23** — a question of bit operations between values that the Omega
  test does not prove is the bit-blaster's, and the oracle holds it as bit
  vectors (§WR26).
- **Dgmk24** — a predicate may hold `Bitwise` between values and
  `popCount`, each the atom code's call is (§WR27).
- **Dgmk25** — lengths first, then refinements on `Array`'s and
  `Array.Builder`'s elements by a table of `core`'s functions, naming
  other fields and arguments; `Maybe`'s payload after (§WR28, §WR29).
- **Dgmk26** — an array's element is a name of its signature, carried as
  `Named.element` on the wire; a fact over one element for each array,
  known only of an element read (§WR30).
- **Dgmk27** — an element a callback made is learned by walking the
  callback again for it (§WR31).
- **Dgmk28** — a record alias's field's element is a field element beside
  its invariant, `Alias.elements` (§WR32).
- **Dgmk29** — a `Maybe`'s payload is its element: refined where an
  array's element may be, its fact under the `Maybe`'s key (§WR33).
- **Dgmk30** — the wide type is a `core` `BigInt`, each platform's own
  integer, a width its refinement; `gren-bignum` dropped, its `BigDecimal`
  into `core` too; `2 ^ k` in predicates (§WR34).
- **Dgmk31** — a predicate's `^` is between two literals, folded where
  the predicate is canonicalized, its exponent 0 to 4,096 (§WR37).
- **Dgmk32** — a predicate's `2 ^ k` is code's `pow` with an `Int`
  exponent, known by its facts (§WR38).
- **Dgmk33** — a step loop's memory is an owned builder; an element a
  callback is handed carries its fact; `Array.set` in place measured first
  (§WR39, built §WR42).
- **Dgmk34** — a loop's own `Array.set`, `update` and `get` go through the
  transient (§WR40).
- **Dgmk35** — a `Set` is refined as an array; a `Dict`'s value is its
  element and its key a step of its own, `Named.key` on the wire (§WR46).
- **Dgmk36** — a callback handed only its container's elements says so
  with `member`, read as where the value came from (§WR47).
- **Dgmk37** — a function passed by its name, or partially applied, for a
  callback `core` hands elements is the lambda that calls it (§WR48).
- **Dgmk38** — a cone is grown from an index of its facts, shared by a
  conjunction's conjuncts, and a branch's definitions are found by key
  (§WR49).
- **Dnene64** — the front end's first build, the previous `app`'s, is
  unchecked (`GENG_BOOTSTRAP`); the second, the new bundle's of itself,
  checks it and must match byte for byte; a self-hosted compiler keeps the
  rule and adds a pinned bootstrap compiler.
- **Dnene65** — an element that is a container is known and asked by its
  own measures, `withDefault`'s payload too; a record alias's field may name
  a `Dict`'s values; `initialize` and `indexedKeepIf` say their callbacks'
  index; `core` gains `Char.fromCodeProven` and `Maybe.orElseLazy`.
- **Dnene66** — `BigInt.toInt` says its `Just` is the value and is there
  exactly when it fits, and `toIntProven` takes one known to; `BigInt`
  names its own functions in a refinement, its tests are conditions, and
  the narrowing primitives are read exactly; `and`, `or` and `xor` between
  two `BigInt`s have their sign and power-of-two lemmas; an `if`'s merged
  container keeps its elements' facts; the bit-blaster gives an atom the
  bits of its range, folds facts its words decide, and the profile counts
  its clauses and conflicts; a definition's atoms are read as `define`
  kept them, not taken again for each question.
- **Dnene74** — a sum that may wrap and costs a loop an inferred
  invariant is open in `geng checks`, at the sum, with its values and the
  candidates it cost, and never refuses a build (§WR99); an opt-in to owe
  every sum is to be measured first.
- **Dgmk68** — a `case`'s value is merged from up to 32 branches, each
  under its condition; past 32 an `Int` or a container is one of the
  branches' with no condition, and a record or a custom type unknown
  (§WR103).

## WR115 · A sum's range is asked without what it has no need of (2027-01-02)

`main`'s §WR106, here. With `foot` first this was refused for `h - 1`, which can
wrap and which nothing relies on, and with `foot` last it was taken:

```geng
foot =
    if w > 14 then Array.range 0 (h - 1) else []

room =
    if w > 3 then atLeastZero (w - 3) else 0
```

`atLeastZero`'s promise needs `w - 3` in range. That question's cone holds all that
is connected to it, `foot` by its test of `w`, and `foot`'s own sum was owed as well.
A goal is tried first without the facts that bring in a sum it does not reach
(Dnene35), and if it holds so those sums owe nothing. The range of a sum, and of a
power, is now asked so too, by the same function (`Goals.askLean`).

**Only where every sum of the question is the program's own** (`Goals.askSumLean`). On
`main` a measure's sum left out let false results be taken. There a sum says what it
was unfolded from; here a measure's body is walked where it is called and nothing
said so, so a sum now does (`Sum`'s `unfolded`). Built without that test, this branch's
`refine` gate gives the same answers: no case here needs it. It is kept because it
only leaves a question as it was.

**What holds it.** `corpus/refine/let-order`: both orders and a power's exponent prove,
where the first order and the power were refused. A sum or a power that a promise
relies on, and a measure's sum, are refused as they were. `core`, `maybe-payloads`,
`record-aliases` and `record-branches` have the same lines in another order.
