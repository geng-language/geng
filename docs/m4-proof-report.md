# A proof report: what the checker shows of a program

Status: survey (2026-11-08). Nothing here is built; the probe it measured
with is `bench/proof-report/probe.patch`, not applied.

Gilbert, 2026-11-08: a coverage report says which code ran; could Geng say
which lines or functions are *proven*? Now that LLMs write much of the code,
a human cannot review all of it, and a report of how much is proven correct
would tell them where to look. He would put it in the user docs and tell the
world about Geng with it, and wants it measured before and after piece 5's
`@measure` (`m4-refine-t1.md` RX8.1, Dnene17.3). This survey says what
such a report could claim, what the checker can already answer, and what it
answers on code that exists.

## PR1 · What a line can be said to have

A report is only as useful as the classes it puts code in, and each class
has to be a claim the compiler can stand behind. Five:

1. **Guaranteed by the language.** Every line Geng compiles: types hold,
   every `when` is exhaustive, no null, no exception, no read past an
   array's end (`Array.get` answers a `Maybe`), and the ownership checker's
   facts (`m4-own.md`). A coverage report has no such class, and it is most
   of the case for Geng: in a language with exceptions the reviewer's
   question "can this crash?" is open on every line, and here it is closed
   on all of them, except running out of memory.
2. **Proven.** A goal the refinement checker proved: a refined argument at
   a call, a refined result at a tail, an `Int` sum that cannot wrap, a
   `getProven` read in range.
3. **Unreachable fallback, proven.** A branch written for a missing value,
   `Nothing ->` or `Err _ ->`, that the checker shows never runs. The
   program is right either way; the report can say the branch is dead.
4. **Reachable fallback.** The same branch, with the values that reach
   it. This is what a reviewer wants pointed at: the place where the
   program quietly substitutes a default, which is correct only if that
   default is.
5. **Open.** A goal refuted or undecided. Under a normal build a refuted
   goal on a stated refinement refuses the program, so this class holds
   only what a normal build does not ask (PR4's overflow obligations) or
   what `GENG_UNCHECKED_REFINEMENTS` let through.

## PR2 · What exists

- `GENG_REFINE_REPORT` writes one line per goal: module, definition,
  position, what it is about, and proved, refuted with a counterexample,
  undecided or inferred (`Check.render`). `harness/refine.py` pins it.
- `GENG_REFINE_EVERY_MODULE` walks every module, not only those that owe a
  goal, so overflow obligations and loop invariants are asked everywhere.
- Nothing asks whether a fallback branch is reachable, and nothing reports
  per definition or per line. The checker has the facts at each `when`
  alternative already (`evalCase`'s `branch`): asking `False` under them
  is one more call of `decide`.

## PR3 · The census

`bench/proof-report/census.py` counts, from the source text, what there is
to classify:

| tree | lines | definitions | refined signatures | `Nothing ->` | `Err` | `withDefault` | `Maybe`-answering reads |
|---|---:|---:|---:|---:|---:|---:|---:|
| core | 42,130 | 1,405 | 114 | 105 | 30 | 34 | 89 |
| packages | 55,624 | 2,275 | 0 | 451 | 34 | 182 | 405 |
| gilramir libraries | 56,517 | 1,762 | 0 | 511 | 96 | 84 | 311 |
| puritty vt | 26,892 | 823 | 0 | 97 | 0 | 115 | 148 |
| puritty app | 2,326 | 75 | 0 | 20 | 2 | 18 | 21 |
| compiler front end | 20,034 | 535 | 0 | 157 | 47 | 88 | 128 |
| compiler-common | 12,971 | 265 | 0 | 40 | 1 | 17 | 28 |
| all | 216,494 | 7,140 | 114 | 1,381 | 210 | 538 | 1,130 |

Every refined signature is in `core`. No program and no library outside it
states a refinement today, so on today's code class 2 is `core`'s and the
classes that move are 3 and 4.

## PR4 · The probe

`probe.patch` (196 lines) adds a goal kind, `Fallback`, and with
`GENG_PROOF_PROBE` set asks at each `Nothing` or `Err` alternative whether
`False` follows from the facts there: proved is unreachable, refuted comes
with the values that reach it. The goal never refuses a program
(`Check.refused` skips it). With the probe off nothing changes.

On `corpus/refine/is-just` it says what the case's comments say: the
`Nothing` in `lastOf` (a refined non-empty array) and in `pagedShape`
(past `[]` and `[p]`) never runs; `headOr`'s runs when the array is empty,
`wrong`'s when `Array.length a = 0, i = 0`.

**puritty, every module of the program** (`app`, built with
`GENG_REFINE_EVERY_MODULE`; `core`, `os`, the TOML, JSON, argparse, bignum
and civil-time libraries among them; 35 s, the report is
`bench/proof-report/puritty-report.txt`):

| goals | proved | refuted | undecided | other |
|---|---:|---:|---:|---:|
| refinements (all `core`'s) | 505 | 0 | 0 | |
| `Int` sums that cannot wrap | 242 | 13 | 0 | 1 not checked |
| loop invariants | | | | 259 inferred |
| fallback branches | 9 unreachable | 389 reachable | 7 | |

Of the 97 fallback branches in `vt` (the census's 97), 2 are proved
unreachable, 7 undecided and 88 reachable. By what the `when` reads, the
reachable ones are mostly index reads: `Array.get` 26, `Array.last` 7,
`Builder.get` 6, `Bytes.get` 3, then `Dict.get` 7 and a long tail of the
program's own `Maybe` functions. An index read's branch is reachable
because nothing says the index is in range, e.g. `Vt.Resize.countBlank`'s
"runs when `Array.length rows = 0, i = 0`". These 42 are the ones a stated
bound would close, and stating bounds about a record's fields is what
`@measure` is for, so they are the before/after number Gilbert asked for.

The 13 refuted sums are real: `Vt.Resize.lineStart`'s `count - k` wraps
at `count = 2147483647, k = -1`. A normal build does not ask them, because
it walks only the modules that owe a goal (`Check.checkWith`); walked anyway, every
unrefined `Int` parameter can be anything.

## PR5 · A mock report

`bench/proof-report/mock.py` makes one row per top-level definition from
the probe's report and the source: **PROVEN** when every goal asked there
holds and there is one, **FALLBACK** when a fallback branch is reachable,
**OPEN** when a goal is refuted or undecided, **TYPED** (class 1 only)
otherwise. `Vt.Paste`, whole:

```
Vt.Paste: 6 definitions, 49 lines

  TYPED     bracketStart                    25-27    0 proved
  TYPED     bracketEnd                      30-32    0 proved
  TYPED     encode                          36-42    0 proved
  TYPED     piece                           46-48    0 proved
  PROVEN    pieceFrom                       51-66    1 proved
            line 64: the Nothing branch never runs (proved)
  TYPED     byteOut                         69-85    0 proved
```

and from `Vt.Resize` (61 definitions, 1,051 lines):

```
  OPEN      lineStart                      492-507   1 proved
            line 507: the Nothing branch runs when Array.length pages = 0, count = 1, k = 0
            line 498: the difference count - k stays within Int: refuted, with count = 2147483647, k = -1
  FALLBACK  countBlank                     686-701   0 proved
            line 701: the Nothing branch runs when Array.length rows = 0, i = 0, stop = 0
```

By lines: `Vt.Resize` 0% proven, 62.5% typed, 32.0% fallback, 5.5% open;
`Vt.Pages` 0 / 72.3 / 27.7 / 0; `Vt.Recut` 0 / 47.6 / 52.4 / 0; `Vt.View`
14.0 / 73.9 / 8.1 / 4.0.

What the mock shows is wrong with it:

- **PROVEN oversells.** `pieceFrom`'s sixteen lines are "proven" because one
  branch is dead and one sum cannot wrap; nothing is proved of what it
  computes. `Vt.View`'s 14% is all such sums. A reviewer reading
  "proven" will read "correct". The report has to say *what* was proved,
  per definition, and a headline percentage of "proven lines" should not
  exist until a definition's own result is refined.
- **A reachable fallback is not a defect.** `Dict.get` of a user's key
  should have a `Nothing`. The report can only point at it; the counterexample
  ("when `Array.length rows = 0`") is what makes the pointing useful, since
  the reviewer can say at once whether that state happens.
- **Line ranges come from text.** The checker knows spans of goals, not of
  definitions; a real report would take them from Core's binders.

## PR6 · Questions for Gilbert

1. **What it is called and where it lives.** `geng proof` (a command over a
   program, as `geng make`), or a flag of `make` writing a file, as the
   report variables do now.
2. **Its formats.** Text as above for a terminal, JSON for tools, and an
   HTML page beside the source, as coverage tools make.
3. **The headline.** Not "N% proven" (PR5). A candidate: the five classes'
   counts, then the reachable fallbacks listed with their counterexamples,
   index reads first.
4. **The overflow obligations.** Walking every module asks them of code no
   build asks them of, and refutes some (13 in puritty). Report them as
   OPEN, report them apart, or leave them out until `Int` parameters can be
   refined cheaply.
5. **A ratchet.** CI could hold a program to its count of reachable
   fallbacks, as `scaling.py` holds counts, so an LLM's change that adds a
   silent default is seen.
6. **`withDefault` and the `_ ->` fallback.** The probe asks only explicit
   `Nothing`/`Err` alternatives; `Maybe.withDefault` (538 in the census) and
   a `_ ->` after `Just` are the same idea and are next.

The before/after for `@measure`: the probe is rerun on puritty after piece
5 and the 42 index-read fallbacks in `vt` counted again.

## PR7 · Gilbert's answers, and the HTML report (Dnene20, 2026-11-08)

**Dnene20.** Gilbert's answers to PR6:

- "Proven" is toned down. A definition whose checks all hold is labelled
  *checks hold*, and the report says what held there ("2 sums cannot wrap ·
  1 fallback never runs"); no class is called proven.
- Formats (2): text, JSON and HTML, all three.
- The headline (3) is PR6's candidate: the five classes' counts, then the
  reachable fallbacks with the values that reach them, index reads first.
- Overflow obligations (4) are reported, as open, for now; Gilbert will
  judge them on the report.
- `Maybe.withDefault` and the `_ ->` fallback (6) are probed next.
- The command is **`geng checks`** (1), shaped as `geng profile` is:
  `geng checks Main`, text by default, `--json`, `--html DIR`. Coverage is
  to join them in the toolset (`m4-coverage.md`).
- The ratchet (5): see PR8.

**The HTML report.** `bench/proof-report/html.py` joins the probe's report
with the program's sources (`roots.py` says where each package is) into one
page from `template.html`: the five classes, the reachable fallbacks grouped
as index reads, other library lookups and the program's own functions,
each with an excerpt from its `when` to its branch, the open checks, and a
table of modules, each opening to its definitions, labelled, and its source
with every check marked on its line. It covers puritty's own code (35
modules, 29,668 lines) or the whole program (108 modules, 90,504 lines).

Derived instances, the `==` and `compare` the compiler writes for `Maybe`
and `Result`, had 12 of PR4's fallback goals; the page leaves out
compiler-written definitions, so the whole program has 377 reachable
fallbacks, not 389. puritty's own code has 110 reachable, 2 never run, 7
undecided, 36 sums that cannot wrap and 8 that can.

## PR8 · The ratchet (Dnene20, 2026-11-08)

Gilbert took both contexts for PR6's question 5: the ability goes into the
command, for any Geng program's CI, and the project uses it first.
`bench/proof-report/ratchet.py` is what the command's `--baseline FILE`
will do, written over the probe's report until the command exists. It keeps
a list of the reachable fallbacks and open checks by module, definition and
what was asked, without line numbers so that moving code does not move it,
with a count where a definition has two of the same. A new entry fails;
an entry gone is reported and passes; `--update` writes the list again.

`bench/proof-report/puritty-baseline.tsv` is puritty's whole program: 398
entries. Run against its own report it passes; with one reachable
`Nothing` added to `Vt.Resize.countBlank` it fails, naming it.

The HTML report has a bar of links to its sections, its summary cards link
to theirs, and the source window under the module table is named and
explained.

The page's open checks said "can wrap, when :" for the one sum the checker
did not check (`Unicode.Lookup.halve`'s `mid * stride`, "a product of two
values is not linear"): it took every unproved sum as refuted. An open
check now says which of the three it is: can wrap, with the values;
undecided; or not checked, with the checker's reason.

## PR9 · `withDefault` and the catch-all (2026-11-08)

PR6's sixth question, taken. The probe (`probe.patch`, now 284 lines) asks
two more things:

- **A catch-all after `Just` or `Ok`**: a `_ ->`, or a plain name, as an
  alternative after the first of a `when` over a `Maybe` or `Result`, in the
  alternatives or as `ECase`'s `fallback`, is the program's `Nothing` or
  `Err` branch written another way, and is asked as one: whether `False`
  follows from the facts there. The first alternative is never asked; a
  `_` first is the whole `when`.
- **`withDefault`**: at `Maybe.withDefault d m`, `Maybe.withDefaultLazy`
  and `Result.withDefault`, whether `m`'s tag is 0, `Just`'s and `Ok`'s
  (the checker's `OIsCtor 0`); proved is a default never used. `m` is walked
  once for the question and the walk's own goals dropped, so the call's
  walk raises them once, as before.

A sample of four, built with `GENG_REFINE_EVERY_MODULE`: `Array.last a |>
Maybe.withDefault 0` on a refined non-empty array is never used, and on a
plain array is used when `Array.length a = 0`; a `_` after `Just` on a
non-empty array never runs, and an `other` after `Just` on a plain array
runs when it is empty. Without `GENG_REFINE_EVERY_MODULE` the two plain
ones are not walked, as PR4's were not.

puritty's whole program, compiler-written definitions left out:

| fallback | never runs | reachable | undecided |
|---|---:|---:|---:|
| `Nothing` or `Err` branch | 9 | 377 | 7 |
| `_` or a name after `Just`/`Ok` | 0 | 16 | 0 |
| `withDefault`'s default | 8 | 158 | 3 |

In puritty's own code the defaults are 8 never used, 114 used, 3
undecided; of the 114, `Array.get` 40 and `Builder.get` 37, index reads
again. The census counted 133 `withDefault`s in `vt` and `app` as text; the probe
asked 125. Two ways one goes unasked are known (a `Maybe` the walk has no
tag for, and `withDefault` passed as a function rather than called); which
of them the 8 are was not looked at.

The page says "is used" of a default where it says "runs" of a branch,
and groups a default by the lookup on its line or the one before it.
The ratchet's list is written again, 586 entries where it was 398: the
188 new are the two new kinds, which it reported as new before the list
was rewritten.

## PR10 · puritty after `@measure`, before its own measures (2026-11-08)

The second snapshot for the case study: the checker with piece 5 in it
(geng-lang d2a2558b, `m4-refine-t1.md` TO14.1), on puritty b6e465d
unchanged, built as the first was (`GENG_UNCHECKED_REFINEMENTS`,
`GENG_REFINE_EVERY_MODULE`, `GENG_PROOF_PROBE`).

The report is byte for byte the first one,
`puritty-report-1-before-measure.txt`: 1,640 lines, nothing moved. That is
what was expected and is now measured: puritty declares no measure, so
nothing is unfolded, and the probe's questions and their answers are
unchanged. The baseline stays 586 entries. The counts that are to move
are the third snapshot's, once puritty's own types have measures:
the reachable fallbacks of PR9's table, and among them the index reads
(`vt`'s 42 branches and 77 defaults before).

`probe.patch` is written again against the checker with measures in it
(its `State` and `checkModule` gained fields on both sides), and applies
from the repository's root as before.

## PR11 · What each of `vt`'s reachable fallbacks needs (2026-11-08)

Before puritty is changed for the third snapshot, every fallback the
report finds reachable or undecided in `vt`, puritty's own terminal
core, was read and put in one class by what would rule it out. 202
sites, read in four groups by module; the table, with each site's
evidence and fix, is `bench/proof-report/puritty-vt-classified-2.tsv`.

| class | sites | what it is |
|---|---:|---|
| intended | 92 | reachable by design: an escape sequence's missing parameter, a key or byte from input, a sentinel callers test for, a loop's own end |
| record, nested | 41 | an invariant between one record's fields, which that record cannot carry because it is a field of another record |
| restructure | 24 | an index-free form exists: `Array.map2` over two arrays pushed together, an element carried instead of its index |
| parameter | 17 | every caller passes an index in range; a refinement on the parameter moves the read's question to them |
| checker | 11 | the fact is in the code and the checker does not use it |
| loop | 8 | a helper's bound is its caller's test, which inference does not reach (`m4-refine.md` §RF27) |
| unsure | 7 | |
| record | 1 | |
| measure | 1 | `Charset.go`'s lead byte, a `Decoder`'s |

**`@measure` is not what puritty needs.** puritty declares three custom
types (`Charset`, `Decoder`, `Plainness`), none holding an array or a
count, and one site in 202 is a measure's. The index reads hang off
records and plain parameters, which the refinements built before piece 5
already state. The third snapshot is of those.

**The nesting limit is the largest blocker.** 41 sites need an invariant
of a record that is a field of another (`MISPLACED REFINEMENT`,
`refinements.md`): `Screen`'s layout (`cells` covers `size * stride`
cells, `stride` is `cols + 1`, a row's offset is a multiple of `stride`)
for 26 of them, `Screen` being `Term.screen` and inside `Term.other :
Maybe Screen`; `Term` itself, a field of the app's `Model` and of the
`{ term, … }` results of three functions; the renderer's `Shadow`; and
`Flow`. The `Screen` and `Shadow` invariants multiply two variables as
well, which a predicate allows only by a literal (D808). Both are the
language's to lift, if they are to be.

**`core` hides facts at three functions.** `Maybe.map` promises nothing
of whether its result is `Just`, so `Maybe.withDefault d (Maybe.map f
(Array.get i a))` loses `Array.get`'s; `Array.Builder.get` has no result
refinement at all, where `Array.get` has; `String.split` does not
promise a non-empty result. Each is a contract to write in `core`, and
`Builder.get`'s is a step before some 25 sites rather than a fix of them.

**Three reads are safe by construction, not by a test.** None is a bug
today; each was checked by hand:

- `Pages.unpackText`: a mark after a wide tail reads `n - 2`, which is
  -1, the last cell, if the array held only a tail; a tail is only ever
  pushed together with its head.
- `Resize.promptIn`: a search that ends at 0 reads `starts` at -1, its
  last start's mark; a line's first start is at 0, and an empty line has
  none.
- `Sgr.pastColons` has no bound where `colonRun` stops at 32, and a
  shift by 32 is a shift by 0 on JavaScript; the parser sets no colon bit
  past `paramMax`, 24.

**The order.** (a) puritty alone: the restructures, parameters, loops,
the record and the measure, 51 sites, each change built and puritty's
tests run; then the probe again, the third snapshot. (b) `core`'s three
contracts. (c) The nesting limit and two variables multiplied: Gilbert's
to decide.

## PR12 · The third snapshot: puritty's first refinements (2026-11-08)

PR11's order (a), in part: puritty 644dc64 (its `vt-core.md` §VC48) takes
18 of `vt`'s reachable fallbacks away, the probe built as PR10's, the
checker with piece 5 in it.

| `vt` | before (PR10) | after |
|---|---:|---:|
| fallbacks asked | 212 | 194 |
| never run | 10 | 10 |
| can run | 192 | 174 |
| undecided | 10 | 10 |
| other checks that hold | 46 | 101 |
| other checks refuted | 15 | 10 |

The rest of the program is the same line for line. No fallback became one
that "never runs": each change takes the fallback away, so that a read the
probe asked of is a read the build proves (`Array.getProven`, a refinement
on a parameter), which is the stronger form. That is why the never-run
count holds still and the held checks grow: 21 of the 55 are
`Charset.Decoder`'s contract, `Lead`, asked at each of `go`'s calls and
tails, and the rest the reads' bounds, the parameters' refinements and the
sums that feed them.

The 18, by PR11's class: 11 restructures (two arrays walked with
`Array.map2`, a slice counted, a span's start carried, a match before a
read), 6 loops and parameters (a bound written, or the index tested at the
read where writing it would ask a `+` nothing bounds not to wrap), and the
one PR11 called a measure's, `Charset.go`, which a constructor's contract
answers better than a measure: the fact is the payload's own.

The ratchet (PR8) saw the change as it should: 24 entries gone (the 18 and
the sums they asked) and one new, `lineCps`'s `Nothing` branch, the
default it had at line 463 written as a match; the list is written again,
563 entries. Kept: `puritty-report-3-refined.txt` and
`puritty-baseline-3-refined.tsv`, `puritty-report.txt` now the same.
`puritty-vt-classified-2.tsv` is PR11's, against the second snapshot.

What is left in `vt`'s 174: PR11's intended 92, the 41 the nesting limit
blocks, and the rest needing `core`'s contracts or larger changes, which
are orders (b) and (c).

## PR13 · `core`'s contracts, the solver's splits, and the fourth snapshot (2026-11-08)

PR11's order (b), and what it needed of the checker.

**`Maybe.map` promises `Maybe.isJust r == Maybe.isJust maybe`**, proved of
its body; `Maybe.withDefault d (Maybe.map f (Array.get i a))` keeps what
`Array.get` says of `i`. **`Array.Builder.get` does not get its contract**
(the register's item): as `actualIndex` is written the checker cannot prove
it (a sum's test does not reach a goal about its operand, D827), and both
forms it can prove move puritty's throughput by percents. **`String.split`
gets none**: `String.split "" ""` is `[]`, and a predicate cannot say the
separator is not empty.

**The solver prunes before it splits.** With `Maybe.map`'s contract,
`Vt.lineCps`'s read of a wide tail's head, proved in PR12, went past the
budget of 1,024 leaves: each `Maybe.map` in its cone is an `iff`, two
branches, and the goal's negation, `x - 1 < 0` against `0 < x`, was only
found to contradict at each leaf. `Formula.search` now puts the comparisons
gathered so far, and those still to come outside any `or`, to the Omega test
before it splits, and tries no branch when they have no solution. A pruned
branch held no solution and the branches are tried in the same order, so a
question that was decided is decided the same, with the same values; one
that ran past the budget may now be decided. On puritty it decides all ten
of `vt`'s undecided fallbacks (below), and the gates hold every question to
its answer (the gates paragraph below).

**puritty** (its `vt-core.md` §VC49): `promptStartIn` matches the row,
which tells `continuationsIn` its `y` is a row, so that one reads with
`getProven`; `lineCps` reads the row after `r` only when `r` is a row,
since `r + 1` now feeds a fact. And a correction: PR12's `perf.py` record
was taken from a bench binary built before the round's last changes;
`lineStart`'s `getProven` over the pages cost `short-10000` 12 M, so it
reads with `when Array.get` again, and its fallback is now one that never
runs.

| `vt` | PR12 | after |
|---|---:|---:|
| fallbacks asked | 194 | 194 |
| never run | 10 | 14 |
| can run | 174 | 180 |
| undecided | 10 | 0 |
| other checks that hold | 101 | 107 |
| other checks refuted | 10 | 14 |

Never run, four more: `View.cellAt` and `Resize.recutPages`'s default, by
`Maybe.map`'s contract; `Keys.functionKey`'s, by the pruning; `lineStart`'s,
by its match. Can run, six more: the nine undecided the pruning decided
(`Keys.afterPc`'s five, `Osc.clipDispatch` and `oscDispatch`'s two,
`Resize.recutPages`'s `Nothing`, all of input a remote program sends and
PR11's *intended*), less `continuationsIn`'s, gone, and `cellAt` and
`recutPages`'s, never run. The refuted checks that are not fallbacks are
sums the new facts reach under the probe, as PR7's overflow obligations
are: reported, not errors of the build. The rest of the program moves only
by those sums (8 to 17 refuted). The ratchet saw 23 entries new, each
one of these (the nine decided, `promptStartIn`'s branch, the sums), and
15 gone; its list is written again, 571 entries. Kept: `puritty-report-4-contracts.txt` and
`puritty-baseline-4-contracts.tsv`.

**The gates.** Eighteen run (no syntax changed, so not `fmt-fuzz`). Three
moved, each explained: `refine`'s `core` case gained `Maybe.map`'s two
tails, proved; its `errors` case held `manyCases` as the goal past the
budget, and the pruning decides it (proved, as it is: `i` can only be 0),
so `manyCases` is written again as one no branch of which can be pruned,
ten values each 0 or 1 that bound `i`, 2,048 leaves, and is undecided as
before; the case's other lines move only by its three new lines.
`core-golden` (and `fmt`'s Core check, which reads the same pins) moved in
`core.Maybe` alone, its signature now carrying the contract; the wire's
coverage report counts the predicate's nodes (3 calls, 3 globals, 2
variables before the passes). `oracle` agreed with all 9,535 questions,
the pruned ones among them.

## PR14 · The fifth snapshot: type invariants (2026-11-08)

The checker with type invariants in it (`m4-refine-t1.md` TO18, Dnene22,
Dnene23; geng-lang 13212c04), on puritty 8c5fed9 (its `vt-core.md`
§VC50, TO18.1): `Term`'s `named` array keeps its 16 entries and `Keys`
keeps `0 <= at < Array.length stack`, each as a refined record alias.
Built as PR13's. `probe.patch`'s checker half is merged with the checker's
new `State` fields and its boundary at calls, and applies as before.

| `vt` | PR13 | after |
|---|---:|---:|
| fallbacks asked | 194 | 191 |
| never run | 14 | 14 |
| can run | 180 | 177 |
| undecided | 0 | 0 |
| other checks that hold | 107 | 112 |
| type invariants kept | — | 234 |
| other checks refuted | 14 | 14 |

Three fallbacks are gone, as PR12's were: each read is now
`Array.getProven`, by an invariant the record carries, so there is no
fallback to ask about. They are `Vt.keyOptions`'s and `Term.keyFlags`'s
reads of the key stack's top, and `Palette.paletteColour`'s read of the
16 colours. `withPalette`'s fallback stays one that can run (a remote
program's palette may be short), and its counterexample now has
`Array.length t.named = 16` where it had 1: the invariant is assumed of
every `Term`, so the values the report shows are ones that can happen.

The 234 are the invariant asked where a record of its shape is built or
updated, every one proved: 230 of `Term`, most of them updates that do
not touch `named` (`Dispatch.dispatchRare` 16, `Modes.setPrivate` 11,
`Parse.feed` 9), and 4 of `Keys`. They are counted apart because one
invariant on a record updated everywhere asks once per update: they are
checks the build makes, but not 234 facts about the program. The other
five that hold are the reads' bounds: the three new `getProven` reads'
indexes, and two rows. The rest of the program, outside `vt`, is
unchanged line for line.

The ratchet: 0 entries new, 3 gone, the three fallbacks; its list is
written again, 568 entries. Kept: `puritty-report-5-invariants.txt` and
`puritty-baseline-5-invariants.tsv`, `puritty-report.txt` now the same.

## PR15 · `geng checks` built (2026-11-09)

Dnene20's command, built: the probe moved into the checker, and the
prototype's report, page and ratchet into the toolchain. Gilbert asked for
it, 2026-11-09, before puritty's sixth round, so that the round is made with
the command and not the patch.

| where | what |
|---|---|
| `packages/refine`, `Check` | `About`'s `Fallback`; `checkWith`'s `fallbacks` asks at each `Nothing` or `Err` alternative, each catch-all after the first alternative of a `when` over a `Maybe` or `Result`, and each `withDefault` (`Maybe`'s, `withDefaultLazy`, `Result`'s) whether `False` follows there (`askFallback`, `fallbackKind`, `catchAll`, `probeDefault`, PR4, PR9); `refused` never counts one |
| fork, `Terminal/Refine.geng` | `checks`: the build held at the cut as `build` holds it, every module staged (`GENG_REFINE_EVERY_MODULE`), the checker over the modules the command calls the program's own, the goals to the report, and the binary told to stop |
| fork, `Terminal/Checks.geng` | the report: the four groups, type invariants counted apart (PR14), compiler-written definitions left out; text, `--json FILE`, `--html DIR`, `--baseline FILE` and `--update` (PR8) |
| fork, `Terminal/ChecksPage.geng` | the prototype's `template.html`, its puritty-specific words and its scope toggle gone, carried as a string; the data replaces its placeholder |
| fork, `Main`, `Parser` | `geng checks [MODULE...]`; the program's own code is the application and each package from a path inside the repository the project is in (the nearest directory above it with a `.git`) |
| `harness/refine.py`, `corpus/refine/checks/` | three cases: every kind of fallback with its list (passes), the same with an entry missing from the list (fails, naming it), and a package beside the application, reported as the program's own, `core` not |

**What is the program's own.** The prototype took puritty's packages by
name. The command takes the application and each package its manifest takes
from a path, when that path is inside the project's repository: puritty's
`vt` and `x11`, and not geng-lang's `os`, which puritty also takes from a
path. A fetched package and `core` are read for what they promise and not
reported. The checker is given the same predicate, so it walks only those
modules: puritty's report takes 23 s.

**puritty, against the prototype's fifth snapshot.** `vt` alone: 178
fallbacks can run (177 at PR14), 14 never run (14), 13 checks open (14
refuted). The checks that hold are 1,218 where PR14 counted 112 (and 291
type invariant checks where it counted 234): the day's refinements of every
screen row's read (puritty `vt-core.md` §VC51) are most of the difference.
The application and `x11` add 43 fallbacks that can run and 10 open checks.

**Not done.** The page's line ranges are read from the source's text, as
the prototype's were, not from Core's binders; `--baseline`'s keys hold the
text of what was asked, so a reworded message moves them.

### Dnene34 · `geng checks` is a command of the toolchain

`geng checks [MODULE...]` builds the program as `make` does up to the
refinement checker, has the checker ask of every fallback in the program's
own code whether it can run, and reports what holds, what never runs, what
can run with the values that reach it, and what is open; `--json`, `--html`
and `--baseline` as Dnene20 set them. The probe is part of the checker,
asked only by this command, and never refuses a program.

## PR16 · puritty's sixth round, made with `geng checks` (2026-11-09)

The first round made with the command. `vt`'s fallbacks that could run, read
against PR11's classes: 93 intended, 36 an invariant of a record inside
another, 15 restructures, 14 parameters, 7 the checker's, 8 unsure, 1 a
loop, 4 new since PR11. Nearly all of the 36 were `Builder.get` reads of a
screen's cells, with no values beside them: `core`'s `Array.Builder.get`
promised nothing (PR13).

**`Builder.get`'s contract.** For an index of 0 or more, the answer is a
`Just` exactly when the index is inside the builder:

```gren
get : (index : Int) -> (builder : Builder a) -> (r : Maybe a where index < 0 || Maybe.isJust r == (index < Array.Builder.length builder))
```

`actualIndex`'s result now says what it is for such an index (the index,
or -1 past the end), and both are proved of their bodies. PR13's obstacle
was the negative index's sum; the contract leaves it out. Nothing runs
differently: refinements are erased.

**What it cost, and two changes to the checker.** With the contract, every
`Builder.get` whose index is a sum made that sum owe its range wherever the
call's fact joined a goal's problem, and a normal build of puritty was
refused at sums no goal needed (`o + cols` in `Screen.extendTo`, where the
goal was about the cells' length). `Array.get`'s contract does the same
today (`Array.get (a + b) arr` beside an unrelated `getProven` is refused).
Two changes to `packages/refine`, Dnene35:

1. **A fact's sum owes only when the goal needs the fact.** When the facts
   bring sums into a goal's problem that the goal does not reach itself,
   the goal is first decided without those facts, and without the values
   defined through them; when it holds, those sums owe nothing (dropping a
   hypothesis only weakens what is assumed, so this is sound). Otherwise
   the goal is decided as before. It removed all but three of the refusals.
2. **Products of equal factors are equal.** `productLemmas` adds, for each
   pair of products in a problem, `p == q` unless a factor differs, in
   either order: a screen's `size * stride` and that of the screen a
   helper gave back with the same `size` and `stride`. This is the
   equality PR13 and puritty §VC52 met, which had cost 36 refined functions;
   with it, a helper that promises the screen's size and width carries its
   cells' length.

**puritty** (its `vt-core.md` §VC57): row offsets refined through 46 signatures
(`metaAt`, `extentAt`, `cellAt`, `peekCell`, `widen`, `trim`, `shifted`,
`cutAt`, the margin edits, the view's readers, …), `extentAt` clamped to
the row's width (one compare, no measured cost), a read at -1 in
`splitWhole` guarded, and `eraseChars`'s `x + count` and `wordRight`'s
`x + 1` written so they cannot wrap. Instructions within 0.2% on every
input, cycles within noise.

| `vt` | before (PR15) | after |
|---|---:|---:|
| fallbacks never run | 14 | 41 |
| fallbacks can run | 178 | 151 |
| checks hold | 1,218 | 1,597 |
| open | 13 | 24 |

The 11 more open checks are sums the contract now asks about and nothing
yet bounds: the renderer's previous frame read at `y * cols + x` (its
`Shadow` keeps no rule tying its length to `rows * cols`), `withPen`'s
style cache, `scanY`. They are the next round's. puritty keeps its list in
`corpus/checks/baseline.tsv` (228 entries).

**Found on the way.** `splitWhole o x x`, from an insert at column 0, read
its last cell at `o - 1`, which on the buffer's first row is -1, and
`Builder.get` counts that from the end: it looked at the buffer's last
cell instead of nothing. Harmless (a meta slot never reads as a wide
head), and now guarded. And the site's guide gave `Array.initialize` a
signature promising its callback an index in range; `core`'s takes an
offset and promises nothing (the site is corrected).

### Dnene35 · A fact's sum owes only where the goal needs the fact; products of equal factors are equal

A goal is decided first without the facts that bring in sums it does not
reach, and those sums owe their range only when it does not hold without
them. Each pair of products in a problem is equal when their factors are.
Both make the checker accept more programs without assuming anything
unproved, and both were needed for `Array.Builder.get`'s contract, which
is now `core`'s.

## PR17 · puritty's seventh round: the whole program, before local tabs (2026-11-11)

Gilbert asked, before puritty's local tabs, where it stands. Since PR16 the
report's scope had grown with puritty: `geng checks Main` in `app/linux`
now covers the ssh and tmux packages, the settings window and the app,
written after PR16 without refinements. Snapshots:
`bench/proof-report/puritty-report-7-before.txt` and `-after.txt` (with
their `--json`), puritty 18c7a61 before and f3c7669 after.

| whole program | before | after |
|---|---:|---:|
| checks hold | 1,662 | 1,891 |
| fallbacks never run | 42 | 46 |
| fallbacks can run | 740 | 736 |
| open | 51 | 0 |
| type invariant checks | 298 | 420 |

**The narrative, report entry to refinement** (puritty `vt-core.md` §VC58,
§VC59, `tmux.md` TM33, TM34):

- PR16's open `y * cols` sums in the renderer: the rows the frame walks were
  `0 - s.hist <= y`; they start at 0, which the signatures now say, so a
  negative row cannot reach the shadow (where `Builder.get` would count it
  from the end). The checker shows a product of two bounded values does
  not wrap but not its size, so a helper states the row's first index
  (`rowStart`, `clamp 0 999000 (y * cols)`), and the sums after it hold.
- 12 open sums over tmux pane boxes and menu boxes: one type invariant on
  `Tmux.Layout.Pane` (0 to 16,384 on each axis, clamped as tmux's layout is
  read) settled the pane sums; menu and view boxes take the window's size
  and promise their box inside it.
- 12 open sums in the window's event decoder (`at + 9 + n` over bytes from
  C): every read and step held to the bytes left, through a top-level
  `advance` with a stated result.
- A new invariant, not a fallback: TmuxMode's pane ids and terminals are
  two lists; `Array.length ids == Builder.length panes` on the state, 116
  more type invariant checks.

**What the round found about the checker and `core`:**

1. **A local function's result is opaque.** `next k = advance b at k`
   inside `decode`'s `let` hid `advance`'s refined result: every call
   `decode b (next 5)` was refused `0 <= at`. Calling the top-level function
   directly settled it. Worth stating in the guide, or carrying a local
   function's result type through.
2. **A function passed to a fold is not followed** (D829, already known):
   `Array.foldl sizePane` had to become a loop for its invariant to hold.
3. **`Array.findFirst` promises nothing about its index**: every "find the
   id, read the terminal at its index" stays a fallback. A contract (the
   index inside the array when the answer is `Just`) is `core`'s to add; it
   would prove each such read in puritty, and in its tabs.
4. **A cost first put on a `let` before an `if`; it is a stale stack word
   (PR17.1).** puritty's `Resize.writeRows` with `at = if … then from + y
   else -1` bound before its `if` made `perf.py`'s long-line resizes 12%
   dearer (265 M instructions against 237 M); inside the branch it costs
   nothing. PR17.1 found why, and it is neither the `let` nor any pass.

**The ratchet.** The list (`puritty corpus/checks/baseline.tsv`, 480
lines) was last recorded at PR16 for the core, `x11` and `Main`; the 376
entries the new code brought were read by kind and module and recorded, so
`geng checks` fails again on anything new. That is the guard for the tabs.

### PR17.1 · The 12%: a stack word left by one call pins for another (2026-11-11)

Gilbert asked for the compiler to be fixed before puritty's tabs, taking
PR17's item 4 as a compiler defect. Measured on two `core-bench` builds of
puritty, A with the `let` and B without, `--debug-info` (puritty
`vt-core.md` §VC58 has the code):

1. **The passes do the same.** `GENG_INPLACE_REPORT` gives the same 7,080
   lines for both (the screen updated in place alike), and
   `GENG_DUMP_PASSED` differs only in `writeRows`, whose `let` the passes
   had already moved into the branch. Its C differs only in where an
   `int32_t` is computed, before or after a call to `phys`.
2. **The program does the same.** `GENG_NURSERY_STATS`: 260,429,289 bytes
   allocated in both, the same buffers dropped, outgrown and appended, 42
   minor collections each. But A **promotes 45.3 MB** from the nursery and
   B 27.2 MB, with 18 more objects pinned (1,555 against 1,537).
   Callgrind puts A's extra instructions in the minor's copying
   (`forward`, `copy_alloc`, `scan`, `old_alloc`) and Boehm's large-block
   allocation, not in any of puritty's functions.
3. **One stack word.** A runtime patched to log each stack word that pins
   (in the kept build's `geng.c`, not committed) shows A with one more, at
   every other minor from the fifth on: 7,032 bytes below the stack's top,
   pinning a 32-byte array whose contents are what the extra megabytes
   are. gdb at the fifth minor puts that word 8 bytes above the stack
   pointer of `Recut.recut`'s frame (with `lines` and `plainSpans` inlined
   into it): a slot `recut` has not written yet in that call, still
   holding what an earlier call left at that depth. That earlier call is
   `writeRows`, whose frame A lays out differently, leaving a pointer
   there where B leaves none. The nursery's scan of the stack is
   conservative (D561), so it pins.
4. **What does not move it:** a change elsewhere in the program (a string
   in `Vt.Dcs` the benchmark never reaches: 237 M, as B), and clang's
   `-ftrivial-auto-var-init=zero` (265 M and 237 M again: the word is in a
   spill slot, not a declared variable).

**So it is the cost Q4 registered** (`m4-unique-questions.md`, D915: a
stale word on the stack keeps what it reaches, `m3-remset.md` §RS13), met
again: any change to a function's frame can move such a word onto or off a
large young object. Nothing in the passes is wrong, and moving the `let`
in puritty did not fix anything; it moved the word. The remedy Q4 priced is
precise stack roots for the nursery, a shadow stack in every emitted frame
that holds pointers, costing a store per pointer per call; D915 registered
it and did not take it. Gilbert to decide whether to take it up now.
*Surveyed in `m4-roots.md` (2026-11-11): the shadow stack measured at
16–65% more instructions, against stale words that moved what is
promoted on three programs of twelve, this one the largest.*


## PR18 · A program that does not compile fails `geng checks` (2026-11-18)

`geng checks` exited 0 when the program did not compile. `checksCommand`
(`src/Main.geng`) ended in `Task.map (\_ -> 0)`, dropping the build's
status that `Terminal.Refine.checks` hands back; the errors were printed,
but no report followed, and nothing failed. puritty's unit gate
(`harness/units.py`, VC66) read the status alone and called its checks
`ok` with an empty report while `app/linux` did not build: a new module
there named `Array.keepJust`, which no test compiled.

Fixed: the build's status is the command's. A program that compiles and
is held at the refinement cut still exits 0 (puritty's whole program,
73 entries against its list, 0 new: exit 0); one that does not exits
non-zero. puritty's gate also requires the report's "entries against"
line now, so neither alone can pass it. The refine gate's `checks` cases
take a run with no report when it failed (`harness/refine.py`), and the
new case `checks/does-not-compile` holds it: a name not defined, its
error and `exit non-zero`. Under the old command the case has no report
and status 0, which the harness calls "does not run".
