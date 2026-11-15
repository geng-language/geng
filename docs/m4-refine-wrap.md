# M4 · Wrapping arithmetic, bit operations and other integer types in the checker

Status: **planned 2026-11-15 (Dgmk5); the probe is run (§WR1); remainders
in code built (§WR4), in predicates next.**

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
    10 s natively.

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
  (`Lin`'s coefficients are `BigInt` already).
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
| a literal `k` | a fresh `r`, with a fresh `q`: `n == k*q + r`, `r` in `0..k-1` (or `k+1..0` for `k < 0`) | that `q` | `n - abs k * (n // abs k)`, by `divide` |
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

## Decisions

- **Dgmk5** — the plan and its answers (above).
