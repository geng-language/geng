# corpus/refine

The refinement checker's conditions, one case a directory (`docs/m4-refine.md`
§RF19). Each `<case>/src/` is an application's sources, `Main` its root.
`<case>/expected.txt` is the report the checker must write for it: one line a
goal, in the order the walk meets them, written by hand from what each goal
should come to. `<case>/errors.txt` is the errors the goals that are not
proved refuse the program with, as `geng make` prints them without colour
(§RF26, D811): recorded from the CLI and read through, each against the
report line it explains, before it was kept. `harness/refine.py` builds each
case with `GENG_UNCHECKED_REFINEMENTS`, so that a case written to be refused
still writes both (D825), and compares them.

`core/` is the one case whose report is not written by hand. A case with a
`checks-core` file is built with `GENG_REFINE_CORE`, so its report holds every
goal `core` owes, which no build checks (§RF27, D845): 425 lines with
§RF28's API, recorded from the checker and read through. Its `errors.txt` is
empty, and `refine.py` refuses it any error, since every one of `core`'s goals
is to be proved. When it passes, `refine.py` records the fingerprint of the
`core` it proved in the fork's `core-proved`, and a build whose `core` is not
that one checks `core`'s goals itself (`m4-refine-wrap.md` §WR94, Dnene73).

`termination/` is the termination check's case (`docs/m4-lemmas.md` §LM10,
§LM12): a line at each call inside a recursive group, top-level or a `let`'s,
where the checker assumes a result refinement of the group, proved when the
recursion is shown to end, with what goes down there, and refused otherwise.
It has one recursion of each kind the check tells apart; `core`'s 14 such
calls are among its goals. Its two McCarthy functions (§LM14) are a loop
nothing calls, which is given no inferred invariant and is refused, and one
whose inferred invariant rules out its recursive calls, whose lines say
`never reached`.

`axioms/` holds the standard library's first axioms, `Set.memberCounts`
and `Dict.memberCounts` (`docs/m4-lemmas.md` §LM21): a count of at least 1
proved with each, and refused without it.

`custom-measures/` holds measures of custom types that call themselves
(`docs/m4-lemmas.md` §LM23): a list's length and total, a tree's size and a
`Bool` measure, lemmas about them proved by structural induction, results
proved through the values code builds, and what is false refused, with a
measure whose recursion does not end.

`lemmas/` is `@lemma`'s case (`docs/m4-lemmas.md` §LM20): a lemma whose
answer is written `({} where P)`, proved by induction, a function proved
with it called as a fact, and its answer read and the lemma passed as a
value, both refused.

`proof-budget/` is `@proofBudget`'s case (`docs/m4-lemmas.md` §LM47): a sum
of values each an `if` of 0 or 1, at least 0 case by case, proved for seven
within the checker's budget, undecided for eight, the error naming the
budget, and proved for eight under `@proofBudget(4096)`.

`sequence-lengths/` is the length of a sequence a predicate makes
(`docs/m4-lemmas.md` §LM48): `Bytes.length` of a fold measure's call,
`Bytes.length (runText runs)`, proved of a push and two, as a fact at a call
and of a value code computed, and `Array.length` or `Bytes.length` of
`core`'s `pushLast`, `append`, `flatten` of two and a slice; a push promised
to lengthen the bytes, and a run of one byte given where two are needed, are
refuted.

`fold-counts/` is a count kept beside a fold (`docs/m4-lemmas.md` §LM49):
the control runs counted by `foldl` and by `foldr` proved to be `controls`
of the runs, the measure of what the fold has visited, and a count of the
other runs refuted; a count of the bytes refuted, since its sum can wrap.

`measure-arithmetic/` holds a measure's arithmetic owed at a call of it
(`docs/m4-lemmas.md` §LM22): a sum in the body of `sides`, and of `twice`
called without a lemma, each refused at the call that unfolds it and named
by that call.

`measure-bounds/` is a measure's answer read as an integer, exactly
(`docs/m4-lemmas.md` §LM50): a fold measure's total and a tree's size past
`Int`'s top refuted, with the note that says why, where the checker had
proved them, and `size r == 0 - 5` among them; a bound a refinement gives,
and a `Bytes` the program has, proved. Code's call of a measure,
`codeSize`, is refused since §LM51.

`measure-calls/` is code's call of a measure (`docs/m4-lemmas.md` §LM51):
`length xs` and `sizeOf t` on an argument with no bound refused at the sum
the measure's unfolding does, which code's call may wrap; the same call
with `length xs <= 100` proved; `last xs`, which does no arithmetic,
owing nothing.

`measure-looks/` is what a recursive measure's body looks at
(`docs/m4-lemmas.md` §LM52): `head + 1` passed on below 1000 proved, and
code's call of that measure proved the measure; `size l` tested, `k + 1`
tested and `head + 1` passed on with no bound refuted, as the measure's own
goals, and each claim that code's call is the measure refused, the first
element bounded at the call among them.

`multi-measures/` holds measures of several arguments (`docs/m4-lemmas.md`
§LM24): two `Int`s, one of them recursive, and an `Int` with a list, called
in predicates and in code, lemmas and results proved with them, a wrong
constant refused, and a call on a list the program wrote read to its end.

`measure-arms/` holds measures whose arm is an `if` (`docs/m4-lemmas.md`
§LM28): a recursive one over a list, a `Bool`, an `Int`'s `else if` and one
not recursive, results proved and refuted with them, an induction, and a
code call read to its end.

`foreign-measures/` holds another module's measures of several arguments
(`docs/m4-lemmas.md` §LM29): qualified and exposed, an `Int`'s term, in
results, lemmas and code, two refuted.

`empty-members/` holds that an empty container has no member
(`docs/m4-lemmas.md` §LM26): the axioms `Set.emptyHasNoMember` and
`Dict.emptyHasNoMember`, `isEmpty`'s contract, and a code call of `member`
answering what a refinement says of it.

`product-expansion/` holds products of sums multiplied out (`docs/m4-lemmas.md`
§LM25): of a predicate's sums and of the sums code computed, and a product
with a factor the hypotheses fix, so that Gauss's formula is proved by
induction and a wrong one refused.

`product-degrees/` holds products of three and four values
(`docs/m4-lemmas.md` §LM37): one atom however grouped, a cube multiplied
out and in code within `Int`, Nicomachus's theorem proved by induction, a
wrong formula and a wrong cube refused, and a square past `Int` refused
at `n = 46341` and a cube at `n = 1291` and `n = -1291` (§LM39).

`recursive-measures/` holds a measure of an `Int` that calls itself and
lemmas about it proved by induction (`docs/m4-lemmas.md` §LM19): two
proved, one refused at its base case, one undecided for want of expanding a
product of sums, and a measure that never answers refused by the
termination check.

`set-dict-contracts/` holds `Set.set`'s, `Set.remove`'s, `Dict.set`'s and
`Dict.remove`'s `@trusted` contracts on `member` and `count`
(`docs/m4-lemmas.md` §LM15): the document-sharing model of §LM3's probe, a
`Dict`'s counts through two calls, and one promise refused.

`trusted/` is `@trusted`'s case (`docs/m4-lemmas.md` §LM13). Only a standard
package may write the attribute, so the case has a `std/` of its own:
`refine.py` builds a case that has one with a standard library in its work
directory, which holds the case's packages (here `trusted-probe`) beside
links to the repository's. Each trusted promise is a `not checked` line that
refuses nothing, and callers rely on it. What a caller passes and what the
body reads are asked as anywhere.

`core-unproved/Main.geng` is not a case of its own (it has no `src/`): it
trusts `Array.findIndex`'s result refinement, and `refine.py` builds it
against a copy of `core` whose `findIndex` answers past the end, which must
be refused at `findIndex`'s result, and against the proved `core`, which
must build with its one goal and none of `core`'s (review-2026-11-21 R16).

`semver/` holds the cases for comparing two versions' refinements (§RF29,
D854–D856): each `semver/<case>/` is `old.geng` and `new.geng`, the one
module of a package `example.com/refined` at 1.0.0 and in its working copy.
`expected.txt` is `geng package diff 1.0.0`'s output, and `versions.txt`
`geng package bump`'s and then, with the working copy committed as 1.0.1,
`geng package validate`'s. Each was recorded from the CLI and read through
against §RF11.4's table: `patch`'s changes are the same both ways, `minor`'s
ask no more and promise no less, and each of `major`'s breaks a caller, with
values that show it.

`package/` holds the cases for a package's own goals (§RF30, §RF31,
D858–D861): each `package/<case>/` is `Refined.geng`, the one module of a
package `example.com/refined` at 1.0.0, and `Main.geng`, an application that
lists it by path and imports it. `expected.txt` is four commands' output:
`geng make` in the package, `geng package validate` as a first release,
`geng make Main` in the application beside the package's repository, and
`geng make Main` in the same application inside it, where the package is
its own code (`workspaces.md` Dnene126). `unproved` owes two goals it cannot
prove and one it can, and every command refuses it: the application beside
the repository's errors say whose they are, and the one inside's read as its
own. `proved` passes all four. `does-not-compile` has a type error, which the
application inside the repository shows under its file's path, and the one
outside under the package and module.
