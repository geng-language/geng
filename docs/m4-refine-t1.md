# T1: the next rung of refinements

Status: **begun 2026-11-06 on nene, at Gilbert's word ("Begin the refinement
work in the order you wish").** TO1 chooses the order (Dnene12); TO2 surveys
the first step, refined records, and TO3 is its plan. Pieces 1 and 2 are
built (TO4, TO5); TO6 is what the rows' code needed of the checker besides,
and TO7 the rows re-judged with it, which ends piece 3. TO8 is piece 4, the
per-field form (Dnene15). TO9 surveys the second step, measures with
constructors, and orders it into six pieces (Dnene16), whose syntax
questions Dnene17 answers; TO10 is the first, a builder's length, TO11
the second, constructors in the checker, TO12 the third, which constructor
a `Maybe` is, and TO13 the fourth, refined payloads.

`m4-refine-next.md` is the survey this follows: its ladder (RX2), the 182 rows
it filed at T1 (RX3), and RX7's suggested order, which put T1 first. RX8's
proposed syntax is the starting point for every form here, and stays a
proposal where this document does not decide it.

---

## TO1 · The order of T1's pieces

T1 is six features, not one. To order them, each of the 182 T1 rows was
tagged with every feature it needs before it can be proved
(`bench/refine/t1/features.tsv`; an agent read each row's note and, where it
was unclear, the source, and a sample was checked by hand).
`bench/refine/t1/tally.py` counts the file:

| feature | what | rows that need it | rows that need only it |
|---|---|---:|---:|
| `field` | a refinement on a record, naming its fields | 85 | 30 |
| `measure` | a package's own measure (a tree's size, a `Builder`'s length to user code) | 53 | 13 |
| `typearg` | a refinement inside `Maybe`, `Result`, a `Task`'s result, an array's elements | 50 | 14 |
| `ctor` | which constructor matched, and a measure's value per constructor | 40 | 5 |
| `prim` | a primitive's or `core` function's contract as a result refinement | 37 | 1 |
| `divmod` | `modBy`, `remainderBy`, bitwise operations by a constant | 33 | 8 |
| `toplevel` | a fact about a top-level constant (a table's length) | 10 | 1 |
| `other` | outside T1: termination, `UInt32`/`UInt64`, products of two values | 18 | |

Rows fully provable after each step, of all 24 orders of four steps the best
and the one that starts with the cheapest:

| order | after 1 | after 2 | after 3 | after 4 |
|---|---:|---:|---:|---:|
| **records; measures and constructors; contracts, `modBy` and constants; type arguments** | **30** | **84** | **116** | **164** |
| contracts, `modBy` and constants first, then the same | 17 | 55 | 116 | 164 |

18 rows stay out of reach, each one of RX5's items outside the ladder.

### Dnene12 · T1 is built records first, then measures with constructors, then contracts with `modBy` and constants, then type arguments

Records reach the most alone, and measures with constructors reach the most
once records are there (54 more, many rows needing both: a `Term`'s
`Builder` whose length is a field's). Contracts and `modBy` are the
cheapest piece, a table and a solver rule with no syntax, but alone they
reach 17 rows, and they reach their full 32 only once the first two are
built; taken third they cost no row. Type arguments come last: they need
variance, which §RF11's published interfaces must then carry, and reach 48.

## TO2 · Survey: refined records

### TO2.1 · What the rows need

The 85 rows that need a refined record are of three shapes:

- **A record's invariant over its own fields**, kept by every function that
  takes and gives one: puritty's `Term` (the cursor below the width at five
  `min (cols - 1)` sites, `Term.geng:264`; its palette of 16, `Palette.geng:45`),
  `Resize`'s `Flow`, `gren-format`'s `ScanState` (two arrays kept the same
  length, `RemoveUnusedImports.geng:569`), the BEAM backend's non-empty
  `packages` (`Terminal/Beam.geng:959`).
- **A record built in one place and read in another**, the reader trusting
  what the builder established: an index beside the array it indexes.
- **A field read twice**: the first read tested, the second used, which needs
  the two reads to be one value.

### TO2.2 · What Core and the checker have today, measured

- **Core's types are structural.** A record value's type is
  `TRecord { fields, row }`; its alias's name is not on it. D630 keeps closed
  record aliases in a module's `aliases`, for a native header to name a struct
  by, and no pass reads them. So **a refinement cannot follow a record value**;
  it can follow only the signatures that name the alias, as D867's refined
  aliases already do for `Nat`.
- **A refined alias over a record is already the right place for one.**
  D867 refines an alias as the whole of its body, `(name : Type where
  predicate)`, and D872 expands it at each signature position that names it.
  A record's invariant is then

  ```gren
  type alias Move =
      (m : { items : Array Item, index : Int } where 0 <= m.index && m.index < Array.length m.items)
  ```

  and every function whose signature takes or answers a `Move` is held to it
  and knows it.
- **But a predicate cannot read a field.** D808's grammar has names,
  literals, measures and operators. The probe above, built with today's fork,
  stops at `m.index` with `UNFINISHED PARENTHESES`: both parsers' predicate
  operand (§RF16.1, `operand`) has no field access.
- **And the checker does not see into a record.** `ERecord` and `EUpdate`
  answer a value it knows nothing about, and each `EAccess` a fresh atom
  (`Check.geng:1372`–`1383`). Two reads of `move.index` are two unrelated
  values, and a record built with `index = 3` says nothing of its `index`.

### TO2.3 · The design

1. **A predicate may read a field of a value it names**, to any depth
   (`m.cursor.x`), and apply a measure to one (`Array.length m.items`). That
   widens D808 by one node. A published refinement then names a field too,
   and §RF11's entailment compares two versions exactly as before, since a
   field read is an atom like a measure.
2. **The checker reads a record as its fields.** A record built in place is a
   value that maps each field to the value written there; an update is its
   base with the fields written replaced; a record that came from an argument,
   a call or a field is read lazily, each field read an atom keyed by the
   record's atom and the field's name, so two reads of `m.index` are the same
   value. A record's fields are values of any kind: an `Int`'s atom, a
   container whose measures are atoms of their own, another record.
3. **A refined record alias goes where D869 lets any refined alias go:** an
   argument or a result of a top-level or `let` signature, a callback's
   included. Inside a type argument, another record's field or a variant it
   is still refused, with D869's message, until TO1's last step. A `Term`
   held in a `Model`'s field is then checked only where a function takes or
   gives the `Term` itself.
4. **RX8.1's per-field form is sugar for 1–3, later.** `index : Int where
   0 <= index && index < Array.length items` on a field would be the alias's
   predicate with each field name read as `m.field`. It is the form a reader
   expects, and the one RX8 proposed; it is a grammar change in a record type,
   which the whole-alias form does not need. So the whole-alias form is
   built first, and the per-field form when the first is held by the corpus,
   as its own decision.

### TO2.4 · What it touches

| piece | where |
|---|---|
| a field read in a predicate | both parsers (`Parse/Type.hs`, `compiler-common`'s `Compiler.Parse.Type`), `gren-format-lib`'s printer, `harness/fmt.py`'s two-parser check |
| its scope and type | canonicalization: the record's name must be a named value; the type checker types the read as it would in an expression |
| the interface | D871's encoding of an alias's predicate gains the node |
| into Core | nothing: a predicate is lowered as an expression, and `EAccess` is already a Core node |
| the checker | record values, field atoms and measures of a field (TO2.3 item 2), and substituting a call's record argument into a callee's predicate |
| semver | nothing new beyond reading the node: entailment over atoms |
| the guide | `docs/user/refinements.md` gains refined records |

## TO3 · The plan for refined records

Each piece a checkpoint held to the gates:

1. **The checker first, on what it can already be given.** Record values and
   field atoms change what the checker proves of code with no refinement on
   a field: a field tested and then used (`if 0 <= move.index && move.index <
   Array.length move.items then Array.getAt move.index move.items`) is proved, where today
   the second read is a fresh atom. That is held by `corpus/refine`, and it
   needs no syntax.
2. **A field read in a predicate**: both parsers, the formatter, scope,
   type, D871's encoding. A refined record alias is then accepted and
   checked, by D872's expansion and piece 1.
3. **The corpus and the guide**: `corpus/refine/records` with each shape of
   TO2.1, accept and reject cases on every target, the per-shape rows of the
   survey re-judged with the checker's report, and the guide's section.
4. **The per-field form**, as TO2.3 item 4 says, when 1–3 hold.

## TO4 · Piece 1 built: the checker reads a record's fields

Built 2026-11-06. **A record is a value the checker sees into.** `Check`'s
`Value` gains `VRecord { key, known }`: `known` holds the fields a literal or
an update wrote, and any other field is the value its key and name make,
`v3.index` for an `Int`, a container `v3.items` whose `Array.length v3.items`
is a measure like any other, or a record keyed `v3.move`. Nothing is
remembered between reads: the key makes two reads of one field the same atom.

- an argument, a call's result and a `case`'s joined value of a closed record
  type are records with fresh keys and nothing known;
- a literal knows each field it writes; an update is its base with the fields
  it writes replaced, so the others are still the base's;
- a field read answers what was written, or the field's atom;
- a record pattern binds each field's pattern to the field's value, where its
  binder says the type;
- a field's atom is shown as its record is, `move.index`, and is in its
  record's place in the order facts are listed.

A loop's invariant is not inferred over a record's fields yet: a record
parameter is not one of the candidates' shapes, and a call that passes a
record where a fact names one of its fields gives the fact up, as it gives up
any argument of another kind (`substitute`, `mentionsValue`).

**What it proves.** `corpus/refine/records` holds six shapes, each a field
tested and then passed to `Array.getProven`: a record argument, one taken
apart by a pattern, one built in place, one updated, one inside another, one
a call answered; and `wrong`, which tests one side of the bound and is
refuted. Built with the checker before this piece, five of the six were
refuted, each with a counterexample naming two unrelated "field at" atoms;
only the pattern was proved, since its binders were already one value each.
Now all six are proved, and `wrong`'s counterexample is `Array.length
move.items = 0, move.index = -1`. No other case's report moved, `core`'s 651
goals among them.

**Gates.** The eighteen non-syntax gates pass, none moved: `refine` has the
new case, 17 of 17; `oracle` puts 9,202 questions to Z3, seven more, and
agrees; `run` is 4641 case-runs, 3833 pass, 60 diverge, as before.

## TO5 · Piece 2 built: a predicate reads a field

Built 2026-11-07. **A predicate may read a field of a value it names, to any
depth, and apply a measure to one, so a refined alias over a record states
the record's invariant, and every signature that names the alias asks it and
knows it.**

### Dnene13 · A predicate reads a named value's fields

D808 kept a predicate to literals, names, `core`'s measures and the
operators. It now reads `m.index`, `o.move.index` and `Array.length m.items`
too: a name followed by fields, each `.field` glued to what it reads, as in an
expression. The field must be the record's, and an `Int` read directly or a
container under a measure, as a name must. A published refinement may name a
field; semver compares it as any other atom (§RF11), the field's atom keyed
by its record's.

### TO5.1 · What was built

| where | what |
|---|---|
| fork, `Parse/Type.hs` | `predicateFields` after a name, and after a measure's argument |
| fork, `Canonicalize/Type.hs` | `predicatePath` types each field through its record's type (aliases looked through); a path is an `Int` read directly, or a measure's argument; `renamePredicate` and `predicateLocals` walk `Access` |
| fork, `Reporting/Error/Canonicalize.hs` | `NO SUCH FIELD IN A REFINEMENT`, naming the record's fields, or saying it is not a record; `NOT A MEASURE`'s text admits a field |
| fork, `Reporting/Error/Syntax.hs` | `BAD REFINEMENT` lists fields among what a predicate holds |
| fork, `AST/Canonical.hs` | D871's encoding writes `Access` as node 7, so an alias over a record is read from another module's interface |
| `compiler-common` | the same grammar in `Compiler.Parse.Type` (`predicateFields`) |
| `gren-format-lib` | `InsertTypes` prints a field path as one leaf; `Refinements/RefinementFields` is a fixture pair |
| `packages/refine` | `pathValue` reads a path in a callee's predicate from the call's values, `fieldValue` a record's field with nothing remembered, and `keyDisplay` shows a field's atom by its record's name when no walk named it |

Type checking and lowering needed nothing: a predicate is typed and lowered
as an expression, and both already took `Access`.

### TO5.2 · What holds it

- **`corpus/refine/record-aliases`**: `Move` in one module, used in another.
  `first` makes one, `next` keeps it on both tails, `broken` steps past the
  end and is refuted with `move.index = 0` beside a length of 1, `deep` reads
  a field of a field, and in `Main` a `Move` passed on, a record literal that
  keeps the predicate and one whose index is past its one item, refuted. 16
  goals, 2 errors.
- **`corpus/accept/refined-records`**: a `Move` made, stepped, read and
  walked to its end, a record pattern, and a field of a field, every goal
  proved, so it builds and runs: the same five lines on the twelve targets
  that run it.
- **`corpus/reject/refinement-fields`**: a field the record has not got, a
  field of an `Int`, and a container field read without a measure, each
  refused with its message. Three reject recordings took the new wording of
  `BAD REFINEMENT` and `NOT A MEASURE`.

Two things read less well than they could, left as they are. A bare alias's
fact is named as the alias names its value (D872), so `broken`'s error says
"from the refinement on `m`" of an argument written `move`. And an array
literal in a record literal is "the array at 27:35" in a counterexample, as
any array literal is.

**Gates.** All nineteen run, `fmt-fuzz` among them since the grammar grew,
and pass, none moved but by the new cases: `refine` 18 of 18; `oracle` 9,218
questions, sixteen more, agreed with; `run` 4667 case-runs, 3857 pass, 60
diverge as before, the 24 new ones passing; `optimize` 786, three more, its
4 diverges as before; `embed` 166 pass, one more; `cache` 230. `core-golden`
and `fmt` failed only for want of the new case's goldens, recorded here, one
line added to `mono/deps.sha256` and nothing else moved; the wire reports
count one module more. `fmt-fuzz`'s four fuzzers pass.

## TO6 · The checker keeps an invariant through the code that keeps it

Built 2026-11-07. Piece 3 began by writing the palette row's invariant,
`Array.length t.named == 16`, on puritty's `Term` (TO7.1) and reading the
errors; four agents then did the same for the other 29 rows, each in a copy
of the row's package, and handed back a reproduction for each thing the
checker got wrong. These are what they found, each fixed and held by a case.

| what | before | now | held by |
|---|---|---|---|
| a record-valued `if` or `when`, `t = if c then { t1 \| x = 0 } else t1` | a record nothing is known of | merged field by field: a field the same in every branch is that value, one that is not is `key.field` defined under one atom for the branch taken | `record-branches` `updatedOrNot`, `calledOrNot`, `chosen` |
| `f <\| x`, `x \|> f` | a refined `f` "used as a value" (D829) | the call `f x` | `piped`, `backwards` |
| a signature's record with a refined alias for a field, `{ term : Term, replies : Array Bytes }` | refused, a record's field (D869) | Dnene14, below | `split`, `fromSplit`, `given`, `emptied` |
| a `Bool` argument or an unrefined call's `Bool` | nothing: `w && x < cols - 1` lost `x < cols - 1` with `w` | an atom `b`, the formula `b == 1`, so a test of it is a formula, a value chosen by `if w` is the branch's, and two reads of one `Bool` field are one | the agents' `gap1`s; a counterexample shows it `True` or `False` |
| an extensible record, `{ r \| s : Int }` or a `let` function's inferred argument | each read of `r.s` a fresh atom | read as a closed record is | agent D's `gap1b` |
| `a ++ b` at `Array` | an array of no known length: the instance's `append` has the class's signature | its module's own `append`, `Array.append`'s refinement | agents C's and D's `gap2`/`gap3` |
| a goal whose conjuncts are hypotheses | the search's leaves multiplied by each, undecided at 1024 with eight | proved with no search; a conjunct of constants that holds (`start <= start`) too | agent A's `repro2` |

**A soundness defect, older than T1.** A call's result refinement was a fact
of the whole definition (`state.known`), so it held in branches the call was
not in: `if b then below n else need n`, with `below : (n : Int) -> (r : Int
where 0 <= r && r < n)`, proved `need`'s `1 <= n` in the `else` branch from
`below`'s result in the `then` branch (agent B's `gap4`, and puritty's
`resizeScreen` at 170, which proved `keepPages`'s `1 <= cols` of an unrefined
`cols` that way). A result refinement's fact now holds only in the scope the
call was made in: each alternative of a `case`, each lambda's body and each
definition's has its own. An alternative's facts leave it as `c => fact`
when its condition `c` is exact (its pattern's and every earlier
alternative's are all the checker states), and only those about the
alternative's own value, which a merge after the `case` reaches; leaving all
of them, every `setU8` result in `Bytes.Builder.pushCodePoint`'s branches,
was a disjunction more in each later goal and left 15 undecided. With the
scoping alone `core`'s report did not move.

### Dnene14 · A record at a signature's position may have a refined alias for a field

D869 kept a refined alias to the positions a signature names a value at,
since a predicate must be about a value. A field of a record at such a
position is a value there too: `{ term : Term, replies : Array Bytes }`, as
an argument or a result, is the record position refined by `Term`'s
predicate read through the field, `Array.length t2.term.named == 16`, asked
of a result and known of an argument as the bare `Term` would be. A record
of such records is read the same way, to any depth, and the record is named
as its first refined field's alias names its value (D872's bare naming). A
refined alias in a record's field anywhere else, in a type argument
(`Maybe { total : Nat }`) or another alias's body, is refused as before, and
D869's message now says where it may go. In the fork, `Canonicalize/Type.hs`'s
`recordRefinement` builds the predicate from each field's alias
(`throughField`).

### TO6.1 · What is still not right

- **A fact defined after it is tested is not found**: `cp = if len > room then
  -1 else len`, then `if cp >= 0 then need (room - len)` is refuted (agent
  A's `repro3`). The goal's cone follows a definition from the atom it
  defines and never back (D1069), so the test on `cp` is never reached from
  `room` and `len`. Following definitions back is a choice about the cone's
  size, not made here.
- **A sum is owed where a test reaches it**, so `min t.cols (t.x + count)`
  owes `t.x + count`'s range once a later test shares an atom with a goal,
  and not before (agent A's `repro1`). That is D827 as designed; `count` is
  unbounded, and the sum can wrap.
- **`core` gives no length for** `Array.dropLast`, `dropFirst`, `repeat`,
  `takeFirst`, `range` or `slice`, nor a contract for `String.popFirst`:
  TO1's `prim` step.

**Gates.** All nineteen run, `fmt-fuzz` among them since the fork's
canonicalizer changed, and pass. `refine` is 19 of 19, the new case
`record-branches` among them, and `core`'s report gained one line, proved:
`Bytes.Builder.pushCodePoint`'s `buffer0 - 4`, a goal the record merge now
reaches. `oracle` agreed with 9,241 questions, 23 more, over 22 programs.
`reject` holds `refinement-alias-misplaced` with D869's new wording.
`run` (4667 case-runs, 3857 pass, 60 diverge), `optimize` (786, 4 diverge),
`embed` (166 pass), `cache` (230), `core-golden` (231), `suites` (41 of 41),
`own`, `quad`, `beam`, `native`, `wire`, `scaling` and `browser` did not
move.

## TO7 · The rows re-judged

The 30 rows TO1 tagged `field` alone, each with its invariant written as a
programmer would, the site made a checked read (`Array.getProven`) or the
fact stated there by a refined helper, and the package built with the
report. Measured with TO6's checker.

| row | verdict | what it took, or what blocks it |
|---|---|---|
| puritty `Palette.geng:45` | proved | `Array.length t.named == 16` on `Term`; the read is `getProven i t.named` under `0 <= i && i < 16` |
| `View.geng:251` | proved, 4 changes | `t.cols >= 1`, and on `fresh`, `resizeTo`, `resized` and `t.config`; a `positive` helper at the 7 `modBy`/`//` sites, there being no `modBy` fact |
| `Vt.geng:1348` | proved, about 6 changes | `0 <= t.x < t.cols` and the margins; the caller `ground` owes a `0 <= i` no record holds |
| `View.geng:1288` | proved | the same predicate; two dead tests went |
| `Screen.geng:108` | proved in `slot` and `phys`; 44 callers owe | `s.size <= 2^30` had to be added for `s.base + y`; the callers' `y` comes from loops with no inferred range |
| `Pages.geng:63` | proved in `pageOut`; 4 callers owe | the callers need a `Term` conjunct that holds only on the main screen |
| `Resize.geng:1317` | proved, 1 change | `0 <= f.hist <= Array.length f.rows` on `Flow` |
| `Resize.geng:306` | proved, 3 changes | `Array.length rows == hist + rows`, written on 9 signatures, since the height is not `Flow`'s field |
| `Resize.geng:391` | proved, 3 changes | the same, and `finalRow`'s result |
| `Resize.geng:518` | proved, 2 changes | `0 <= p.x < cols` on `offEdge`'s argument and result |
| compiler `Terminal/Beam.geng:959` | proved, 3 changes | `Array.length c.packages >= 1` on `Config`; `[a, b] ++ ...` needed TO6's `++` |
| `Glob.geng:57` | proved, 3 changes | signatures on `loop` and `backtrack`, which call each other, so nothing is inferred |
| `InsertExpressions.geng:205` | proved, 4 changes | `flattenBinop`'s result; a `let` function's signature |
| `Term.geng:264` | partly; blocked | 16 errors are CSI parameters, facts of an array's elements (not T1); `Saved` inside `Maybe Screen` (`typearg`) |
| `Term.geng:249` | blocked | `Screen` refined is a field of `Term`'s alias and of `View`'s (D869); `other : Maybe Screen` (`typearg`) |
| `Charset.geng:53` | blocked by `ctor` | `Decoder` is now `type Decoder = Decoder Int`; with the predicate on `go`'s `lead` both reads are proved, and `decode`'s match of `(Decoder lead)` knows nothing |
| `Resize.geng:817` | blocked by `typearg` | `li` is an element of `Array.range 0 used` in a fold |
| `Resize.geng:1302` | blocked, D822 | `keep \|\| flow.hist == 0` reads a `Bool` |
| `View.geng:450` | not a record invariant | it relates two values, and the reads it serves need `cols * rows` |
| `Vt.geng:160` | not judged | the shape of `Pages.geng:63`, across `t.screen` and `t.back` |
| core `String/Parser/Advanced.geng:126` | blocked by `ctor` | `State` reaches each combinator through `Parser`'s function and `PStep`'s `Good` record; a probe taking a refined `PState` proves all 6 goals |
| os `Path.geng:94` | blocked by `ctor` | `type Path = Path Fields`; every read inside is proved |
| os `Path.geng:150` | outside T1 | `r.bytes == b` is an equality of `Bytes`; only its length is T1 |
| c-backend `Low.geng:4572` | blocked by `ctor`, `prim`, `measure` | `e` comes from `Just (GExtern e)`; `takeFirst` has no length; params come from a `Core.Type`'s arity |
| beam `Erl.geng:144` | blocked by `ctor`, `typearg` | the names come from `ECtor`/`PCtor`/`TCon` payloads and from fold callbacks; `String.popFirst` has no contract |
| gren-format `RemoveUnusedImports.geng:569` | blocked by `ctor`, `typearg` | `Array.last` answering `Just` does not say the length; `initScanState` is a fold's accumulator |
| test `Queue.geng:136`, `:153` | blocked by `ctor` | `type Queue a = Queue (Payload a)`; with `Queue` an alias, `popFirst`'s `Nothing` does not say the length is 0. It found a defect: `updateFront` leaves an empty front before a non-empty rear (`docs/upstream/test-queue-updatefront-loses-items.md`) |
| format-lib `MakeRenderBox.geng:524`, `:576` | blocked; the premise is wrong | `flattenBinopNodes` answers no operands for no children; the fact holds only through a `RenderNode` tree invariant (`ctor`), then a `Result`'s payload and a fold (`typearg`) |

**13 of the 30 are proved at their site**, 4 of them owing facts at their
callers (`Screen.geng:108`, `Pages.geng:63`, `Vt.geng:1348`, and
`Resize.geng:306`'s length fact further up). Of the other 17, by the first
thing each waits on, **10 wait on `ctor`** (a custom type's payload, or which
constructor matched), 3 on `typearg` or a refined alias in another alias's
field, and 4 are outside T1 or not judged (a `Bool` in a predicate, `Bytes`
equality, a relation of two values, `Vt.geng:160`). TO1 counted all of them
`field` alone: the tagging read a custom type's record payload (`Path`,
`Queue`, the parser's `State`) as a record. The order Dnene12 chose is the
one these rows ask for: its next step, measures with constructors, is what
10 of the 17 wait on first.

### TO7.1 · What it costs

- **The checker's time grows with an invariant's size.** puritty's `vt`
  checks in 1.8 s with `Term`'s first predicate, 39 s with 17 conjuncts, and
  4 min 21 s with agent A's final 31 conjuncts on `Term` and 12 on `Screen`
  (1822 goals, 143 errors, 26 undecided; before TO6's last fixes 146 and
  31). The undecided are invariants asked of an updated record, whose atoms
  are not the hypotheses'.
- **Frame facts are most of the writing.** Once `t.screen.rows == t.rows`
  ties two records, each of the 35 `Screen -> Screen` functions a caller
  adjusts after needs `r.rows == s.rows && r.cols == s.cols` on its result.
  A function that only updates other fields keeps them; inferring that, or a
  shorthand for it, would remove most of the 35.
- **puritty's app cannot hold a refined `Term`** until a refined alias may
  be another alias's field and a type argument (`Model`'s `term : Vt.Term`,
  threaded through `Task Error Model`): `typearg`, TO1's last step. A record
  invariant that crosses a package boundary waits for it.

## TO8 · The per-field form

TO2.3 item 4 left RX8.1's per-field form for its own decision once pieces
1–3 held. TO7 found it reaches no row the whole-record form does not; what
it changes is how an invariant reads. Agent A's `Term` had to be split into
`type alias Fields = { ...40 fields... }` and `type alias Term = (t : Fields
where ...)` only to name the record, and its predicate was one line of 31
conjuncts away from the fields they bound. Asked on 2026-11-07, Gilbert
chose to build it now, ahead of constructors, as this weekend's work on the
type system, and took the suggested answer to each of its four questions.

### Dnene15 · A record field may carry a predicate, read as the whole record's

```gren
type alias Move =
    { items : Array Item
    , index : Int where 0 <= index && index < Array.length items
    }
```

1. **It is sugar for the whole-record form.** A record whose fields carry
   predicates is the refined record whose predicate is their conjunction,
   each bare field name read as the record's field: `Move` above is
   `(move : { items : Array Item, index : Int } where 0 <= move.index &&
   move.index < Array.length move.items)`. Nothing after canonicalization
   sees which form was written: the checker, D871's interface encoding and
   §RF11's entailment are unchanged.
2. **A field's predicate names any of the record's fields**, before it or
   after it, since a record's fields have no order. A field's name hides any
   other in its predicate, as a `let`'s would, and a name that is not a field
   is refused (`UNKNOWN NAME IN REFINEMENT`, naming the fields): a predicate
   that reads a signature's argument goes on the whole record.
3. **The two forms combine.** `(m : { ..., index : Int where index <
   Array.length items } where m.index >= 0)` is both predicates, joined by
   `&&`. A fact tying two fields may go on either; the guide suggests the
   field it bounds.
4. **It goes where a refined alias goes** (D869, Dnene14): a type alias's
   body, and an argument or a result of a signature, written named or bare.
   A type argument, another record's field and a variant's argument refuse
   it, as they refuse a refined alias, until `typearg` and `ctor`. An
   extensible record refuses it until a program shows it is wanted.

**Naming.** An alias's record is named as the alias, lowercased: `Move`'s
is `move`, so a bare `Move` in a signature is `move`, where the whole-record
form's is the name written there (`m`). A record written in a signature is
named as written, `(o : { ... })`, or `record` bare, made distinct from the
signature's other names as a bare alias is. A record that also has a refined
alias for a field (Dnene14) is named after that field's alias, as before.

### TO8.1 · What was built

| piece | where |
|---|---|
| the grammar | the fork's `Parse/Type.hs` (`fieldType`: a `where` and `chain`'s predicate after a field's type, into `Src.TWhere`); `compiler-common`'s `Compiler.Parse.Type` (`whereClause`, shared with a named type, into `TRecordField.refinement`) |
| the formatter | `gren-format-lib`'s `InsertTypes` lays the predicate after the field's type on the field's line; its JSON and `Compare` carry it, so `harness/fmt.py`'s two-parser check sees it; `gen-random.py` writes one on 8% of record fields, from a stream of its own so every seed's module is otherwise the one it was; `gren-format`'s `--remove-unused-imports` reads a field's predicate for the imports it uses (`refsFromType`) and moves it with the rest of the file when it cuts an import (`ShiftPositions`) |
| canonicalization | `Canonicalize/Type.hs`: `fieldPredicates` rewrites a closed record's field predicates into the whole record's, the tree (`throughRecord`) and the source text (`prefixFields`) alike; `canonicalizeAliasBody` reads an alias's record so, `recordRefinement` a signature's; `checkFieldNames` refuses a name that is not a field; `canonicalize` refuses the record anywhere else |
| errors | `MISPLACED REFINEMENT` for a refined record in a type argument, a record's field, a variant (`FieldRefinementMisplaced`) and an extensible record (`FieldRefinementExtensible`); `UNKNOWN NAME IN REFINEMENT` for a name not a field (`FieldRefinementUnknown`); the hint for `(i : Int where ...)` as a field now points at the per-field form |

### TO8.2 · What holds it

- `corpus/refine/field-refinements`: `Move` and `Span` (two refined fields,
  one with `||`), a signature's record bare, named and combined with a whole
  predicate, all proved; `broken` refuted; and from another module, through
  the interface, `Move` passed on proved, two `Span` literals proved and one
  refuted. 14 goals, 2 errors.
- `corpus/accept/refined-fields`: the same shapes built and run on every
  target, the refinements erased: 12 targets pass, the stock one skips.
- `corpus/reject/refinement-field-placement` (a type argument, a name not a
  field, two errors), `-alias` (another record's field), `-open` (an
  extensible record) and `-variant`. A module's type declarations stop at
  their first refusal, so each of those is a case of its own.
- `gren-format-lib`'s `Refinements/FieldRefinements` fixture pair, and two
  `compiler-common` parser tests (a field's `where` and where it starts, and
  one on each field of an extensible record), which take its suite from 482
  to 484 on node, the BEAM and natively.
- `gren-format`'s `RemoveUnusedImports/FieldRefinementUsage` fixture: an
  import only a field's predicate uses, which the cut removed before, and a
  comment after that signature, which the cut's unshifted predicate drew
  inside the record; `format-cli` goes from 90 to 91. `gen-random` found the
  second (seed 900046, `rui-non-idempotent`).

**Gates.** All nineteen run, `fmt-fuzz` among them since the grammar grew.
Sixteen passed the first time, moved only by the new cases: `refine` 20 of
20; `oracle` 23 programs, 9,255 questions, fourteen more, agreed with;
`optimize` 789 case-runs, three more, its 4 diverges as before; `embed` 167
pass, one more; `cache` 231; `core-golden` 232, the new case's goldens
recorded and one line of `mono/deps.sha256` changed; the wire reports count
one module more. `run` had 4732 case-runs, 3916 pass, 60 diverge as before,
and one failure: `reject/refinement-misplaced`, whose hint now points at the
per-field form, re-recorded and passing on its rerun. `suites` failed on
`compiler-common`'s tests, whose source records lacked the new field; with
that fixed and the two tests added, it passes 41 of 41. `fmt-fuzz` failed in
`gen-random` on the `--remove-unused-imports` bug above; with `gren-format`
fixed, its four fuzzers pass, seed 900046 among them.


## TO9 · Survey: measures with constructors

Begun 2026-11-07, the second step of Dnene12's order. TO1's tags were too
coarse for this step: `measure` covered a tree's size and `Builder`'s length
alike, and TO7 found 10 `field` rows that wait on a custom type's payload.
So the 76 rows of `features.tsv` that need `measure` or `ctor`, and those 10,
were tagged again by what each needs of this step
(`bench/refine/t1/ctor-measure.tsv`; an agent read about 30 rows' source and
the survey's notes for the rest, and a sample was checked by hand).
`bench/refine/t1/tally-ctor.py` counts the file.

### TO9.1 · What the rows need

| sub-feature | what | rows that need it | rows that need only it |
|---|---|---:|---:|
| `which` | which constructor matched, in its branch and in the ones after it; "`r` is `Just`"; an array pattern's length (`[]`, `[p]`) | 51 | 1 |
| `maybefact` | a `core` function's `Maybe` tied to a length: `Array.first a` is `Just` exactly when `Array.length a > 0`, `Array.get i a` when `i` is in range | 30 | 0 |
| `payload` | a constructor's payload is one value: two matches of `Decoder lead` give one `lead`, and `Foo x` matched gives back `x` | 23 | 0 |
| `libmeasure` | `Array.Builder.length` as a measure user code may name, and `Builder`'s functions' length contracts | 23 | 16 |
| `refpayload` | a refinement on a variant's argument, asked where the constructor is applied and known where it is matched | 21 | 3 |
| `measure1` | a package's own measure that does not recurse: a `when` over constructors, an accessor | 19 | 0 |
| `measurerec` | a package's own recursive measure: `Dict`'s black height and count, `Outbox`'s total | 10 | 0 |

41 of the 86 need a step after this one besides: `typearg` 25 (15 of them
nothing else), `prim` 10, `other` 7, a `Bool` in a predicate 5 (D822), a
measure with no body whose facts come from primitives' contracts 4, `divmod`
4, `toplevel` 2. 2 are provable already. **This step reaches the other 43.**

Every `maybefact` row can be stated on the `Maybe` itself, as which
constructor it is; none needs a refinement inside it, but for the length of
`popFirst`'s `rest` (`Array.geng:1041`, `String.geng:1677`), which is
`typearg`.

**Where TO1's premise was wrong.** `Os/Signal.geng:105` needs nothing: its
`when` answers a literal in each arm, and a result refinement is asked arm by
arm (judged from the checker, not built to confirm). `Low.geng:4471`'s "measure" is `Array.length info.fields`, and
`Comments.geng:308`'s is a record field. `Bytes/Builder.geng:200` has been
`field` alone since `Bytes.Builder` became opaque, and `Pages.geng:514` and
`Recut.geng:401` need the page invariant held for every page in a container,
which is `typearg`. The 10 rows TO7 sent here are single-constructor wrappers
(`Path`, `Queue`, `RenderNode`, the parser's `State`) whose invariant belongs
on the payload: `refpayload` more than `which`.

### TO9.2 · What Core and the checker have, measured

- **Core keeps constructors.** `ECtor` and `PCtor` carry the constructor's
  tag, and each module's `dataDecls` lists a type's constructors, so the
  checker can know how many there are without the source.
- **The checker knows nothing of a custom-type value.** It is `VOther`;
  `bindPattern` binds each binder inside a `PCtor` to a fresh atom, and
  `patternFacts` states a fact only for `True`, `False` and an `Int`
  literal. Two matches of one value are unrelated, and a value built with
  `Decoder 0` says nothing of its `lead` when matched.
- **An array pattern says nothing of the length either**: `[p]` matched and
  `_` after it know nothing.
- **A refinement on a variant's argument is refused** (D869, Dnene15 item 4).
  Core expands every alias, so a refined alias written as a variant's
  argument would be lost at lowering. It need not change the wire format: a
  module's `signatures` holds a function's named arguments by binder, and a
  constructor applied is a call; the constructor's own signature,
  `Decoder : (lead : Lead) -> Decoder`, can be one of them.
- **`Builder`'s length is `Array.Transient.length`**, a measure only `core`
  may name (D846): `type alias Builder a = T.Transient a`. `Array.Builder`
  exposes `length`, but the measure table does not list it, and `get`
  answers a `Maybe`.

### TO9.3 · The design

1. **A custom-type value is a value the checker sees into**, as TO4 made a
   record one. It has a key; its constructor is an atom, the tag, between 0
   and the count of the type's constructors less one; and each argument of
   each constructor is the value the key, the constructor and the argument's
   place name, read lazily, so two matches of one value give one payload. A
   value built in place knows its tag and its arguments. Matching
   constructor `k` states `tag == k` in the alternative and `tag /= k` in
   the ones after; a `case` that answers a custom type in each branch merges
   them as TO6 merges records. `Maybe`, `Result` and `Order` are custom types
   like any other, so "`r` is `Just`" is a fact the checker can hold.
2. **An array pattern states its length**: `[]`, `[p]`, `[p, q]` that it is
   0, 1, 2 in the alternative, and that it is not in the ones after.
3. **`Array.Builder.length` is a measure** user code may name, the same atom
   as `Array.Transient.length`; `Builder`'s functions carry their length
   contracts, as `Array`'s do, and `Builder.getProven` reads under them.
4. **A `Maybe`'s constructor in a predicate** (`maybefact`): `core`'s
   `Array.first`, `last`, `get`, `popFirst`, `popLast`, `Bytes.get` and
   `Bytes.Decode.decode` say when they answer `Just`. That needs a predicate
   to name which constructor a value is, which D808's grammar cannot: the
   form is a question for when the piece begins (TO9.5).
5. **A refined alias or a refined record as a variant's argument**
   (`refpayload`), lifting D869's refusal there: `type Decoder = Decoder
   Lead`, `type Path = Path { bytes : Bytes, sep : Int where ... }`. The
   lowering gives the constructor a signature; the checker asks it where the
   constructor is applied and knows it where it is matched.
6. **A package's own measures**, RX8.1's `@measure`: a function the checker
   may use in a predicate, a `when` over its argument's constructors whose
   arms are predicates over the payload. Matching or building constructor
   `k` states the measure's value as arm `k` says. One that recurses only on
   its argument's payload (`measurerec`) is an atom per value, unfolded one
   level at each match, as Liquid Haskell's measures are.

### Dnene16 · Measures with constructors are built in six pieces: `Builder`'s length, constructors in the checker, a `Maybe`'s constructor in `core`'s contracts, refined payloads, measures, recursive measures

Taken in that order, the rows fully provable after each piece are 18, 19,
24, 32, 39 and 45 of the 86 (18, 18, 23, 31, 39 and 45 once TO11.3 re-tagged
a row); of the 720 orders of the six, none reaches
more rows summed over the pieces, and one other reaches as many.
`Builder`'s length is independent of the rest and reaches 16 puritty rows
alone, so it comes first. Constructors in the checker reach one row alone,
but every later piece is built on them. Recursive measures come last: they
add 6 rows, `Dict`'s red-black rows and `Outbox`'s total, and need everything
before them. The first two pieces need no syntax.

### TO9.4 · What it touches

| piece | where |
|---|---|
| `Builder`'s length | the fork's measure table (`Canonicalize/Type.hs` `measures`), the checker's (`measureOf`, `isOperator`'s list), `core`'s `Array.Builder` contracts and `getProven` |
| constructors | `packages/refine`'s `Value`, `patternFacts`, `bindPattern`, `ECtor`, the `case` merge, `substitute` for a call's custom-type argument; the module's `dataDecls` into the checker's context |
| a `Maybe`'s constructor | the predicate grammar in both parsers, the formatter, D871's encoding, `core`'s contracts |
| refined payloads | canonicalization's refusal (`MISPLACED REFINEMENT`), the lowering's `signatures`, the checker's `ECtor` and `PCtor` |
| measures | `@measure` in both parsers and the formatter, canonicalization's check that a measure is total and recurses only on its argument's payload, the interface, the checker's unfolding |

### TO9.5 · Questions, each for when its piece begins

1. **How a predicate names a constructor** (piece 3). Leaning: `core`
   gives `Maybe.isJust` as a measure, and a measure that answers a `Bool` is
   a predicate's atom, so `Array.first`'s result is `(r : Maybe a where
   Maybe.isJust r == (Array.length a > 0))`. It is one node more in D808,
   and the same node piece 5's `Bool` measures (`isRed`) need.
2. **An inline refinement on a variant's argument** (piece 4), `type Decoder
   = Decoder (lead : Int where lead == 0 || (0x81 <= lead && lead <= 0xFE))`,
   beside the alias and the per-field record. Leaning: not at first; the
   alias and the record need no grammar.
3. **`@measure`'s form** (piece 5), as RX8.1 proposed it.

### Dnene17 · TO9.5's three answers are its leanings: `Maybe.isJust` a `Bool` measure, no inline variant refinement at first, `@measure` as RX8.1 has it

Gilbert, 2026-11-07, after the three were walked through: "Take all your
leanings." So, when each piece begins:

1. **Piece 3**: `core` gives `Maybe.isJust` (and `Result.isOk`) as
   measures, and a measure answering a `Bool` is an atom of a predicate:
   `(r : Maybe a where Maybe.isJust r == (Array.length a > 0))`. One node
   more in D808, the node piece 5's `Bool` measures need. What is inside a
   `Just` stays the step after this one's (refinements inside type
   arguments).
2. **Piece 4**: a variant's argument is refined through a refined alias or
   a refined record (`type Decoder = Decoder Lead`); the inline form waits
   until code written with the alias asks for it.
3. **Piece 5**: `@measure` on an ordinary function, as RX8.1's `size`:
   answering an `Int` or a `Bool`; its body one `when` over its argument,
   each arm a predicate's term or another measure's call; recursing only
   into its argument's payload (piece 6); anything else refused with the
   rule it breaks, never silently not a measure. A measure is declared in
   its type's own module, as `core`'s are (D846), so its facts are known at
   every match of the type, not only where it is imported.

## TO10 · Piece 1 built: a builder's length

Built 2026-11-07, the first of Dnene16's pieces. **`Array.Builder.length` is
a measure a program may name**, and `Array.Builder`'s functions say what
they do to it, so an index read out of a builder is proved as one read out
of an array is.

### TO10.1 · What was built

| where | what |
|---|---|
| fork, `Canonicalize/Type.hs` | `Array.Builder.length` in `measures`; `ownsType` lets `Array.Builder` apply it, inside its own module (D846), to the transient its `Builder` is an alias of |
| fork, `Reporting/Error/Canonicalize.hs` | `NOT A MEASURE` lists it |
| `core`, `Array.Builder` | result refinements on `empty`, `repeat`, `fromArray`, `pushLast`, `append`, `set`, `update`, `swap` (its record's `builder`), `fill`, `copyWithin`, `moveWithin`, `rotate` and `toArray`; `getProven`, exposed, a read the caller proves in range, as `Array.getProven` is |
| `packages/refine` | `Array.Builder.length` is the transient's atom, so the facts `core`'s primitives state of a `T.length` are a program's facts of its `Builder.length`; outside `core` the atom is shown as `Array.Builder.length` (`measureNames`), in a counterexample and in an inferred invariant alike |

`fromArray` and `toArray` are primitives, so theirs are trusted (D847); the
other eleven are proved from their bodies and the transient's contracts.
`setMany`, `appendSlice` and `copy` say nothing yet: no row needs them, and
`setMany`'s length is a maximum the predicate grammar cannot write.

### TO10.2 · What holds it

- **`corpus/refine/builders`**: an index tested against the length, an
  offset refined by it (puritty's `o + cols <= Builder.length cells`), a
  read after two pushes, after a `set` and after `toArray`, a record whose
  `cols` field is bounded by its builder's length, and a loop that pushes
  once a step, whose invariant `y == Array.Builder.length acc` is inferred.
  `wrong` reads at the length and is refuted, with `Array.Builder.length b =
  1`. 15 goals and the invariant, 1 error.
- **`corpus/accept/builder-lengths`**: the same shapes built and run, every
  goal proved: 12 targets pass, the stock one skips.
- **`core`'s report** gains 37 goals, every one proved, and one inferred
  invariant gains a conjunct: `Bytes.toArrayFrom`'s loop now knows `index ==
  Array.Transient.length builder`.
- `reject/refinement-content` takes `NOT A MEASURE`'s new list.

### TO10.3 · Two rows re-judged

In a copy of puritty's `vt`:

- **`Vt.geng:2283`** (`dcsHeader`): the read is `Builder.getProven i str`
  under the test `i >= Builder.length str` already there, and `i` is
  refined `0 <= i`. Proved, its loop's invariant `0 <= i && i <=
  Array.Builder.length str` inferred, and each of its three calls of itself
  proved to keep `0 <= i`.
- **`Screen.geng:132`** (`metaAt`): with `o` refined `0 <= o && o + s.cols <
  Builder.length s.cells`, the read is refuted only for want of `0 <=
  s.cols`, which is `Screen`'s invariant (TO7's `Screen.geng:108`), and its
  14 callers owe the offset fact, as TO7 found of `slot`'s 44. The measure no
  longer blocks it.

**Gates.** The eighteen non-syntax gates run (`fmt-fuzz` not: the grammar
did not change) and pass, moved only by the new cases and `Array.Builder`'s
Core. `refine` 21 of 21, `core`'s report as above; `oracle` 24 programs,
9,365 questions, agreed with; `run` 4745 case-runs, 3929 pass, 60 diverge as
before, `reject/refinement-content` re-recorded; `optimize` 792, its 4
diverges as before; `embed` 168 pass; `cache` 232. `core-golden` and `fmt`
failed only for want of `builder-lengths`' goldens and for `deps.sha256`,
whose moved lines are `core.Array.Builder`'s hashes and the new case in
`core.Array`'s and `core.Array.Transient`'s lists; recorded, both pass. The
wire reports count one module more. `suites` (41 of 41), `own`, `quad`,
`beam`, `native`, `wire`, `scaling`, `proto`, `resolve` and `browser` did
not move.

## TO11 · Piece 2 built: constructors in the checker

Built 2026-11-07, the second of Dnene16's pieces, with no syntax. **A custom
type's value is one the checker sees into**, as TO4 made a record one, and
**an array pattern says the array's length**: TO9.3 items 1 and 2.

### TO11.1 · What was built

All in `packages/refine`'s `Check.geng`.

| what | how |
|---|---|
| the value | `VCustom { key, tag, ctor, known }`: a constructor written in place has its tag as a constant, its name, and its arguments under `Ctor.i`; any other value of a type that is not an `Int`, a `Bool`, a record or a measured container has the atom `key.#tag`, and an argument nothing wrote is the value `key.Ctor.i` names, read lazily, so two matches of one value give one payload |
| a pattern's facts | `patternCondition`: a constructor states `tag == k`, and its type's range of tags wherever it is matched (from every module's `dataDecls`); an array pattern `[p, q]` states its length is 2, and one with a rest at least 2; a record pattern and a constructor's arguments state what their own patterns do of the field or payload, to any depth; a pattern holds exactly when its parts do, so the alternatives after it know its negation |
| a pattern's binders | `bindPattern` binds a constructor's arguments and a record's fields to the values `patternCondition` read, so what it said of them is said of the names; an array's rest is a fresh array whose length is the array's less the items' |
| merging | a `case` whose two branches each answer a custom type answers one whose tag is each branch's under the branch's condition, as D850's `Int`; an `Int` argument likewise, its definition naming the tag, so a payload's goal reaches the fact that says which constructor matched; any other argument kept when both branches built it as one value |
| the cone | a fact over tags alone joins every problem (`gather`): an alternative no value reaches, `Nothing` after a `Just` of the same value, is known to be one |
| the error | `key.#tag == k` is shown `m is Just`, by the constructor's name noted where it was matched or built; tags are left out of a counterexample |

**A defect it showed, fixed.** Inferring a loop's invariant asked each
candidate over every fact the walk had learned, whatever scope it was
learned in. `Bytes.fromCodePoints`' alternative `size == -1` makes
`primNewOrCrash -1`, whose result's length is `-1`: true only in a branch
that crashes. Once `Ok`'s merged value tied that branch's facts to the
others', the facts were contradictory, and `Bytes.utf8From` was inferred
`offset == size && size < offset`, refused at its call on line 389. An
invariant is held to at every call, so this could only refuse a program,
never accept a wrong one; each call's candidates are now asked over the
facts in scope at the call (`visible`), and `core`'s report is as it was.

### TO11.2 · What holds it

- **`corpus/refine/constructors`**: the third item of an array read under
  `[] -> ..; [x] -> ..; _ ->`; a `Maybe` matched twice, its second `Nothing`,
  which reads past the end, proved because no value reaches it; `Just 2`
  matched as written; a `Maybe` chosen by an `if`; `Array.popFirst`'s
  `Just { rest = more }` after `Just { rest = [] }`, so `more` is not empty;
  and a type of the program's own, whose `Box` alternative no value
  reaches. `wrong` reads a payload nothing tested and is refuted with `m is
  Just` among what is known. 8 goals proved, 1 refused.
- **`core`'s report** does not move: no goal in `core` was waiting on a
  constructor alone.

### TO11.3 · The rows

`Outbox.geng:131`, the one row TO9 counted for this piece alone, needs a
predicate to say `pieces is Cons`, which over puritty's own `Pieces` is a
`Bool` measure (Dnene17 item 3): re-tagged `measure1`. Dnene16's order now
reaches 18, 18, 23, 31, 39 and 45 of the 86 rows; this piece proves none
alone, and every piece after it is built on it. Taking piece 4 before
piece 3 would reach 21 and then 31, so the order stands.

**Gates.** The eighteen non-syntax gates run (`fmt-fuzz` not: the grammar
did not change) and pass. `refine` 22 of 22, the new case among them and
`core`'s report unchanged; `oracle` 25 programs, 9,374 questions, agreed
with (TO10's 24 and 9,365, the new case the difference); `run` 4745
case-runs, 3929 pass, 60 diverge as before; `optimize` 792, its 4 diverges
as before; `embed` 168 pass; `cache` 232; `core-golden` 233 items; `suites`
41 of 41. `fmt` first failed on `Check.geng` itself, unformatted; formatted,
it passes. Nothing else moved: no golden, wire report or expected file was
re-recorded but the new case's.

## TO12 · Piece 3 built: which constructor a `Maybe` is

Built 2026-11-07, the third of Dnene16's pieces, in the form Dnene17 item 1
took. **`Maybe.isJust` and `Result.isOk` are measures that answer a
`Bool`**, each a condition of a predicate, and **`==` and `/=` may compare
two conditions**, so `core`'s functions that answer a `Maybe` say when it is
a `Just`:

```gren
first : (array : Array a) -> (r : Maybe a where Maybe.isJust r == (Array.length array > 0))
```

No grammar changed. Both parsers already read a qualified call of one
argument and `==` between two parenthesized comparisons; D822's rule that a
comparison compares two sums was canonicalization's (`checkShape`), and D871's
encoding already writes a call. Dnene17's "one node more in D808" is one
meaning more for a node the grammar had.

### TO12.1 · What was built

| where | what |
|---|---|
| fork, `Canonicalize/Type.hs` | `boolMeasures`, `Maybe.isJust` and `Result.isOk`, in the measure table; a call of one is a condition (`isCondition`), so it may stand alone, be joined with `&&`, or be compared with `==` or `/=` to another condition (`equatesConditions`); a condition compared with `<` or with a sum is refused as before. In its own module a `Bool` measure is typed to answer a `Bool` (D846's path) |
| fork, `Type/Constrain/Expression.hs` | `atInt` gives `==` and `/=` between two conditions `Bool`'s signature in place of `Int`'s, so the elaborator gives them `Eq Bool`'s instance |
| fork, `Reporting/Error/Canonicalize.hs` | `NOT A MEASURE` lists the two; `COMPARED CONDITIONS` says `==` and `/=` may compare two conditions |
| `core`, `Maybe` and `Result` | `isJust` and `isOk` exposed, with documentation that says they are for refinements. Upstream keeps both internal ("use `when`"); a measure a program reads in `core`'s signatures and cannot call would read as a name that does not exist |
| `core`, `Array` and `Bytes` | `Maybe.isJust r == …` on `Array.get` (`index < Array.length array && 0 <= index + Array.length array`, since a negative index counts from the end), `first`, `last`, `popFirst`, `popLast`, `minimum` and `maximum` (`Array.length array > 0`), and `Bytes.get` (`0 <= index && index < Bytes.length bytes`). None is a primitive, so all 14 goals are proved from the bodies, none trusted |
| `packages/refine` | `OIsCtor`: `Maybe.isJust m` is `m.#tag == 0`, in a predicate and in code (`Just` and `Ok` are tag 0); `OEquiv`: `==` and `/=` at `Eq Bool` are the two conditions the same or different, in a predicate and in code. A constructor given every argument through the lambda Core wraps it in where it is a value is the constructor written in place (`constructorCall`), so `Just <| foldl …`, as `minimum` writes it, knows its tag. An error shows an equivalence as `get's result at 93:10 is Just == (i < …)`, as written, not as the `or` of two `and`s it is, and leaves out a fact that still reads a tag once rendered |

**What came up.** `Array`'s contracts naming `Maybe.isJust` bring `Maybe`'s
module into the checker's context, so its constructors' range of tags is now
known where a `Maybe` is matched (TO11's `patternCondition`). Those range
facts were shown in `constructors`' error as `0 <= m.#tag` and `m.#tag <=
1`, an atom no program has; they are no longer shown, and the error is as
TO11 recorded it. `minimum` and `maximum` were refuted at first for the
`<|`: a constructor through `piped` was a lambda applied, a call the checker
knew nothing of.

`String.popFirst` and `String.popLast` say nothing yet: they test
`primEnd string == 0`, a byte count, and nothing ties it to `String.count`.
No row needs them alone (`Erl.geng:144` also waits on `refpayload` and
`typearg`).

### TO12.2 · What holds it

- **`corpus/refine/is-just`**: `Array.first`'s `Just` reading index 0; an
  array refined not empty whose `popLast` `Nothing` is never taken;
  `Bytes.get`'s `Just` reading under `Bytes.getProven`; `Maybe.isJust
  (Array.first a)` as an `if`'s test; a function of the program's own
  promising `Maybe.isJust r == (0 <= x)`, and one promising `Result.isOk r
  /= (x < 0)` whose `Ok` a caller reads under; and puritty's `pagedCell`
  shape (`Pages.geng:539`), `Array.first` after `[]` and `[p]`, whose
  `Nothing` no array reaches. `wrong` takes `Array.get`'s `Just` as saying
  its index is not negative and is refuted with `i = -1`; `wrongPromise`
  answers `Just 0` where it promised `Nothing` and is refuted with `x = 0`.
  10 goals proved, 2 refused.
- **`core`'s report** gains the 14 goals, every one proved; nothing else in
  it moved.
- **`reject/refinement-content`**: `bools`, `(n < 0) /= (n > 9)`, is now a
  refinement. It is `(n < 0) < (n > 9)`, and a new `mixed` is `(n < 0) ==
  n`, the two shapes still refused, in two functions since `checkShape`
  stops at a chain's first offence: written as one predicate joined by `||`,
  the second was never reported.

### TO12.3 · The rows

Of the 86, the five Dnene16 counted for this piece: `Array.geng:493`
(`minimum`) is proved in `core`, with `maximum` beside it; `Pages.geng:539`
is proved in the corpus's copy of its shape. `Fuzz.geng:1173`
(`popFirst`'s `Just { rest = [] }` before `Just { rest }`),
`BoxOps.geng:93` and `FlowAssembly.geng:1363` (`popFirst` of a
`Builder.toArray` after a `pushLast`) are judged from the pieces they need,
each built, not run in their packages. Dnene16's order stands at 18, 18
and 23 of 86 after three pieces.

**Gates.** The eighteen non-syntax gates run (`fmt-fuzz` not: the grammar
did not change) and pass. `refine` 23 of 23, the new case among them and
`core`'s report its 14 goals more; `oracle` 26 programs, 9,478 questions,
agreed with (TO11's 25 and 9,374, the new case the difference); `run` 4745
case-runs, 3929 pass, 60 diverge as before, `reject/refinement-content`
re-recorded as above; `optimize` 792, its 4 diverges as before; `embed` 168
pass; `cache` 232; `suites` 41 of 41; `scaling` no failure. `core-golden`
and `fmt` failed only on `deps.sha256`, whose moved lines are the hashes of
`core.Array`, `core.Bytes`, `core.Maybe` and `core.Result`, every case list
the same; recorded, both pass. The wire reports count the new signatures'
nodes (the `var` row 27,314 to 27,335, and the like), re-written by the
`wire` gate, which passes. `own`, `quad`, `beam`, `native`, `proto`,
`resolve` and `browser` did not move.

## TO13 · Piece 4 built: refined payloads

Built 2026-11-08, the fourth of Dnene16's pieces, in the form Dnene17 item 2
took. **A variant's whole argument may be a refined alias, or a record with
refined fields, and that is the constructor's contract**: asked of its
argument wherever the constructor is applied, in any module, and known of
what a `when` binds wherever it is matched, as a call's argument
refinement is asked and a signature's is known.

```gren
type alias Lead =
    (lead : Int where lead == 0 || (0x81 <= lead && lead <= 0xFE))

type Decoder
    = Decoder Lead

type Path
    = Path { bytes : Bytes, sep : Int where 0 <= sep && sep <= Bytes.length bytes }
```

No grammar changed: both forms were D869's and Dnene15's refusal, which is
lifted for a variant's whole argument and nowhere else. A name or predicate
written on the argument itself, `Decoder (lead : Int where ...)`, is still
`MISPLACED REFINEMENT`, as Dnene17 has it.

### TO13.1 · Where the contract lives

A constructor has no binder, so the contract cannot be one of Core's
`signatures`, which the ownership checker and the refinement checker pair
with a definition (`isTopLevel`, `markLines`). It is a field of Core's
`Ctor` instead: `optional Named refinement = 4` in `v7.proto`, a `Named` at
`[StepArg 0]`, its binder named as the alias or record names its value
(`lead`, `record`). A pure addition at an unused tag, as `signatures` was,
so the version stays 7; a module with no refined constructor writes the
same bytes as before.

### TO13.2 · What was built

| where | what |
|---|---|
| fork, `Canonicalize/Type.hs`, `Environment/Local.hs` | `canonicalizeVariantArg`: a variant's argument read as `refinedPositionAt` reads a signature's position, the alias's or record's refinement kept; anything else canonicalized as before. The constructors are added after the aliases' predicates are read, so a contract has the finished predicate |
| fork, `AST/Canonical.hs` | `Can.Module._ctorRefinements`, each refined constructor and its refinement |
| fork, `Canonicalize/NodeId.hs`, `Type/Constrain/Module.hs`, `Type/Resolve.hs` | a contract's predicate numbered, typed (its name at the argument's type, the type's variables flexible) and elaborated, as a signature's is; without them its `==` had no instance and the lowering stopped |
| fork, `Core/AST.hs`, `Core/Lower/*.hs`, `Core/Pretty.hs`, `Core/Wire/*.hs` | `Ctor._ctorRefinement`, lowered with the predicate (`ctorNamed`), printed under the constructor, written and read at tag 4; the reader refuses a contract not at `[StepArg 0]` or on a constructor without one field |
| fork, `builder/src/Generate.hs` | `owing` counts a module that applies or matches a constructor with a contract, and `checkerReads` keeps a module whose contract a walked module uses, with what its predicate reads, though none of its definitions is named |
| fork, `Reporting/Error/Canonicalize.hs` | the two `MISPLACED REFINEMENT` messages name a variant's whole argument among the places a refined alias or record goes |
| `schema/geng/core/v7.proto`, `packages/core-wire` | the field; `Geng.Core.V7` generated again (`proto` holds it to the generator); `Core.Ctor.refinement`, read with `CtorRefinementNotItsArgument` for the same refusal, and seen in the string table in the order the Haskell writer writes it |
| `packages/refine` | the contracts of every module's constructors (`ctorContracts`, beside `ctorTags`); `ECtor` with its argument `require`s the contract, as a call's argument refinement; `bindPattern` knows it of the payload a `PCtor` binds, out of a constructor the walk built or, for a value it knows nothing of, a fresh value of the argument's type; `refs` records a constructor (`c:`), so `callsRefined` and `owingDefs` count a module and a definition that build a refined one |

### TO13.3 · What came up

- **The checker never saw the second module.** The builder chooses which
  modules the checker walks before the checker runs (`owing`, D874), from
  signatures and calls of refined functions; a module that only built a
  refined constructor was not among them, and its goals went unasked. The
  checker's own selection (`callsRefined`, `owingDefs`) had the same gap.
  Both count constructors now.
- **A constructor passed as a value is refused**, `Array.map Decoder bytes`:
  Core makes it a lambda, whose argument the checker knows nothing of, as a
  refined function's would be. The counterexample first named that argument
  by Core's name for it, `$0 = -1`. It is shown by the contract's own name,
  `lead = -1`, which the error's first line names, and the error ends with a
  note: `Decoder` is used as a function, so nothing is known of the argument
  it will be given; write a lambda that tests it (2026-11-08, after Gilbert
  asked for the message to be fixed before piece 5).
- A type with one constructor of one argument is unboxed by the backends,
  but Core keeps the `ECtor` and the `PCtor`, so the checker sees both.

### TO13.4 · What holds it

- **`corpus/refine/refined-payload`**: `Charset` declares `Decoder` and
  `Path`; `fresh`, `afterLead` and `path` build them under their contracts,
  `rowOf` reads `Array.getProven (lead - 0x81)` on the contract's word
  alone, and `lastBefore` reads `Bytes.getProven (sep - 1)`, both matching a
  value the walk knows nothing of. `Main` builds `Decoder` in another module
  with no signature of its own. `wrongLead` (`b = 128`), `wrongPath` (empty
  bytes, `sep = 1`), `twoAhead` (`b = 254`) and `asValue` are refused. 16
  goals, 4 errors.
- **`accept/refined-payload`**: an EUC-KR decoder's state kept across six
  bytes and a path's last byte, every goal proved, runs on every target.
- **`reject/refinement-field-variant`** is retired: it was this form,
  refused "until a constructor may carry a predicate". The other three
  `MISPLACED REFINEMENT` cases move only in the message's sentence.

### TO13.5 · The rows

Of the 86, 31 are fully provable after four pieces, as Dnene16 counted
(`tally-ctor.py`, judged from the pieces each row needs, each built, as
TO12.3 judged its rows): the three that needed only refined payloads,
`Vt/Charset.geng:53`, whose shape is the corpus case's `Decoder`,
`Os/Path.geng:94` and `String/Parser/Advanced.geng:126`; and five that needed
them beside constructors and a `Maybe`'s constructor, `Json/Value.geng:1695`,
`InsertExpressions.geng:995` and `:1089`, and `Queue.geng:136` and `:153`.
None was changed in its package.

**Gates.** The eighteen non-syntax gates run (`fmt-fuzz` not: the grammar did
not change) and pass. `refine` 24 of 24, the new case among them; `oracle`
27 programs and 9,494 questions agreed with (TO12's 26 and 9,478, the new
case the difference); `run` 4,758 case-runs, 3,941 pass, 60 diverge as
before, the new accept case passing on every target and the retired reject
case gone; `optimize` 795, its 4 diverges as before; `embed` 169 pass;
`cache` 233; `core-golden` 234, its only moves the new case and its line in
`mono/deps.sha256`; `wire` re-writes its reports with the new case's nodes
(330 pre-pass modules where there were 329), and `proto` holds the
regenerated `Geng.Core.V7` to the generator. The fork's own suite,
`cabal test`, is 444 examples with no failure, two of them the new
refusals; its check of the primitive table's size, which had said 215 since
Dnene5 added the 216th, says 216.

## TO14 · Piece 5: a package's own measures (`@measure`) — the build

Begun 2026-11-08, the fifth of Dnene16's pieces, in the form Dnene17 item 3
took. The plan, written before the code, so that what was built can be held
to it:

1. **The form.** `@measure`, bare, on an annotated value, as `@inline` is
   (D545), and in any package. Both parsers (the fork's
   `Parse/Declaration.hs`, `compiler-common`'s `Compiler.Parse.Declaration`)
   and `gren-format-lib` (its AST's flag, `Compare`, JSON and layout) carry
   it as they carry `@inline`.
2. **The rules**, checked in canonicalization, each refused with the rule
   it breaks (Dnene17.3: never silently not a measure):
   - one argument, whose type is declared in the measure's own module (a
     custom type, or a record alias), so its facts are known at every match
     of the type (D846's rule for `core`'s);
   - an answer of `Int` or `Bool`;
   - a body that is either a term over the argument (an accessor,
     `Array.length t.items`) or one `when` over the argument whose every
     arm is such a term over what its pattern binds; a term is what D808's
     predicate grammar reads, `True` and `False` among them for a `Bool`;
   - no call of itself (recursion is piece 6, `measurerec`).
3. **Naming it in a predicate.** Its own module names it bare, as
   `core`'s modules do theirs (D846); another module names it as it names
   `Array.length`, qualified or exposed. The interface carries the
   module's measures, so the canonicalizer knows an imported one.
4. **Core and the wire.** A module lists its measures, sorted by name,
   each a binding in `defs`, as `inline` does: `Module` field 20 of
   `v7.proto`, a pure addition at an unused tag, so the version stays 7;
   `Geng.Core.V7` regenerated by `geng protobuf`; printed Core shows the
   section only when it is not empty, so no golden moves for it.
5. **The checker** unfolds a measure where a predicate, or code, calls one:
   its body is walked with its parameter bound to the argument's value, a
   `when` over constructors giving one condition per constructor, as
   `evalCase` already does for a `Bool`, and, for an `Int`, a value equal to
   each arm's under its constructor's condition, as §RF27's two-armed `if`
   is, for any number of arms. The builder's cut sends the checker the
   module of every measure a checked module's predicates call.
6. **Tests.** `corpus/refine/measures` (each form, proved and refuted);
   `reject/measure-*` for each rule; the formatter's fixture; a
   `compiler-common` parser test; the fork's `cabal test`; the user guide's
   refinements section. All nineteen gates, `fmt-fuzz` among them.

### TO14.1 · What was built

Built 2026-11-08, to the plan above, with one change to it (item 5) and one
addition (the parser's bare call).

| where | what |
|---|---|
| fork, `Parse/Declaration.hs`, `Parse/Module.hs` | `@measure`, bare, on an annotated value, else `MISPLACED ATTRIBUTE`; `Src.Module` lists the module's measures |
| fork, `Parse/Type.hs` | a predicate's name followed by a name is a call, `size t`, looked ahead at so that a name before an operator is a name as before |
| fork, `Canonicalize/Measure.hs` (new) | the rules, each `NOT A MEASURE` with the rule: one argument by name, a type of this module, an `Int` or `Bool` answer, a body of terms, no call of itself |
| fork, `Canonicalize/Type.hs`, `Environment*.hs` | the environment's measures, imported (from each interface) and the module's own (from its annotations as written); a predicate calls its own bare, held to the type it measures by name, and an imported one qualified or exposed; an own or imported function that is no measure is `NOT A MEASURE`, naming `@measure` |
| fork, `Gren/Interface.hs` | an interface lists its exposed measures |
| fork, Core | `_moduleMeasures`, written at field 20 and read back held to name order and to the module's bindings; printed Core shows a `measures` section only when there is one; the checker's cut keeps what a kept measure's body calls |
| `core-wire` | `Core.Module.measures`, its wire codec and `MeasureNotABinding`; `Geng.Core.V7` regenerated |
| `packages/refine` | a measure's call unfolded, in a predicate and in code |
| `compiler-common` | `@measure` and the bare call, as the fork parses them |
| `gren-format-lib` | `@measure` laid out as `@inline` is, in its AST, `Compare` and JSON |

**Item 5, as built.** The plan had the checker walk the body with the
evaluator. In code it does (`unfold`, under `callDirect`), with no goal
asked inside the body and a measure being unfolded not unfolded again, so
two that call each other end. A predicate is read by a pure function,
though, which has no state for an `Int` measure's atom, so a predicate's
calls are first rewritten (`unfoldMeasures`, at each of the four places a
predicate is read: a goal, a constructor's contract, a call's result, a
definition's own arguments): a `Bool` measure's call becomes its condition,
for each arm "the argument is this arm's constructor and the arm holds"; an
`Int` measure's an atom for that measure of that value, defined as each
arm's value under its arm's condition, as §RF27's `if` is. An arm is under
the negation of the arms before it unless every arm so far tests one
constructor and nothing inside it, which their tags already keep apart.
The patterns' constructors name their tags, so an error says `s is not
Empty`.

**Measured on the corpus case.** `corpus/refine/measures`: a `Bool` measure
and a three-armed `Int` one over a custom type, and an accessor over a record
alias, in a module of their own, used bare there and qualified and exposed in
`Main`. Eleven goals: a call on a constructor built in place, after a `when`
that took `Empty`, under `if isEmpty s`, and under the caller's own
refinement, proved; one with nothing known, refuted (`s is not Empty`); a
result promised as `Shape.corners s`, proved arm by arm, and refuted in the
arm that answers 1 for a `Circle`; the accessor's bound proving a
`getProven`.

**What is open.** `geng package diff` compares a refinement that calls a
package's own measure by its text: unchanged is no change, changed is MAJOR
("cannot read it"). A measure whose body changes changes what every
refinement naming it means, unseen. A measure is not yet recursive (piece
6).

**Tests.** `corpus/refine/measures`; seven reject cases, one a rule:
`measure-argument`, `-not-own-type`, `-answer`, `-term`, `-recursion`,
`-misplaced` (on a custom type), and `refinement-not-measure-own` (a
predicate calling its module's own function not declared one);
`refinement-content` re-recorded for `NOT A MEASURE`'s new wording, which
now names `@measure`; `compiler-common`'s suite 491 (five tests: the
attribute, refused without an annotation and on a type, the bare call, a
name before an operator); `gren-format-lib`'s `Attributes/MeasureAttribute`
fixture; the fork's `cabal test` 446 (the wire's round trip of `measures`,
and its refusals).

**The gates.** All nineteen pass. Two moved, both explained: `wire`'s
`unknown-field` case wrote field 20 as the field no reader knows, and field
20 is now `measures`, so it was refused as an empty packed field instead; it
moves to field 21, as it moved from 15 to 19 each time a field was added.
`fmt`'s first run refused `measure-misplaced`, a reject case that does not
parse (`@measure` on a type is a parse error), until its `case.json` said
`"parses": false`. Nothing else moved: `core-golden` holds its 234 items
byte for byte, since a module with no measures writes no field 20 and
prints no `measures` section; `refine` 25/25 and `oracle` 28/28 (9505
questions) with the new case among them; `fmt-fuzz` 4/4 over the new
syntax.

### TO14.2 · The rows

Of TO9's 86, 39 are provable after five pieces, as Dnene16 counted
(`tally-ctor.py`, judged from the pieces each row needs, as TO13.5 judged
its rows; none was changed in its package or tried): the eight that needed
`measure1` beside the pieces built, `Dict.geng:417` (`set`'s root colour),
`Low.geng:1743` (`childCount`), `BigDecimal.geng:354` and `:1028` and
`BigInt.geng:1268` (`isZero` through `BigInt`'s record), `BinopLayout.geng:77`,
`FlowAssembly.geng:1325`, and puritty's `Outbox.geng:131`.

## TO15 · Survey: the 41 sites a record's invariant would settle (2026-11-08)

`m4-proof-report.md` PR11 classed 41 of puritty's reachable fallbacks as
needing an invariant on a record that is a field of another, which the
language refuses (`MISPLACED REFINEMENT`). Gilbert, 2026-11-08: "we'll look
at the blocker of those 41 sites. That would be very interesting to solve."
This is what each needs, read from the classification
(`bench/proof-report/puritty-vt-classified-2.tsv`) and puritty's code.

### TO15.1 · Where the limit is now

Dnene14 already lets a refined alias be a record's field where a signature
names the record, `{ term : Term, replies : Array Bytes }`, read through the
field. What is refused is a refined alias as a field in **another alias's
body** (`type alias Term = { screen : Screen, … }`, the app's `Model` with
`term : Term`) and in **a type's argument** (`Maybe Screen`, `Array Row`).
TO2.3 point 3 left the first "until TO1's last step"; this is the first
program that asks for it.

### TO15.2 · The 41, by what they need

| record | sites | the invariant | needs nesting | needs a product |
|---|---:|---|---|---|
| `Screen` | 29 | `cells` holds `size * stride`, `stride == cols + 1`, a row's offset is `phys y * stride` with `phys y < size` | in `Term.screen`, and `Term.other : Maybe Screen` | `size * stride`, `phys y * stride` |
| `Shadow` (the renderer's) | 7 | its cells hold `rows * cols`; a read is at `y * cols + x` | in the app's `Model` | `rows * cols`, `y * cols` |
| `Keys` | 2 | `0 <= at && at < Array.length stack` | `Term.keys`, `Term.otherKeys` | no |
| `Term` | 1 | `Array.length named == 16` | `Model.term` | no |
| `Flow` | 1 | `hist <= Array.length rows` | no: it is only ever an argument, a result or a signature's record's field, `{ flow : Flow, … }`, which Dnene14 allows | no |
| `Term` | 1 | the style cache is `2 * styleCacheSize` long, a slot is `2 * (key & (size - 1))` | `Model.term` | no, but `Bitwise` |

So **nesting alone settles 4**: `Keys` twice and `named`, and with a bound
on `Bitwise.and` the style cache. **`Flow` needs nothing new**: PR11's
reader took `{ flow, pages, clusters }` for a nested record, but it is a
signature's, which Dnene14 allows, so puritty can write `Flow`'s invariant
today. **The other 36 need the checker to
reason about a product of two values**, which D808 keeps out of a predicate
and §RF22.2 left out of the checker ("none of §RF7's census rows needed
one"). puritty's screen is one flat `Builder Int64` of `size` rows of
`stride` cells, a row found by `rowOffset s y = phys s y * s.stride`; its
reads are `o + x` with `x <= cols`, in range because `phys s y < size` and
the builder is `size * stride` long. Every step after the product is linear.

### TO15.3 · The routes

**A. Nested refined aliases.** A refined alias as a field in an alias's
body: the outer alias's predicate is its own and each such field's, read
through the field, as Dnene14 reads a signature's record. It is asked
wherever the outer record is built or a field of it is replaced, and known
wherever one is read. Type arguments stay refused; puritty's `other : Maybe
Screen` becomes its own custom type (`NoOther | Other Screen`), which a
variant's whole argument already allows (Dnene17), or `alt` and `other`
become one type, which PR11 suggested on its own account. Small: the
canonicalizer's `recordRefinement` already builds the predicate through
fields (`throughField`), and the checker already reads records as fields.
Settles 4, and is a step the other 36 need.

**B. Products as atoms, with the lemmas a layout needs.** A predicate may
multiply two values (widening D808), and the checker reads `a * b` as an
atom of its own, as it reads a sum, plus the one fact a flat layout rests
on: for `0 <= p < n` and `0 <= s`, `p * s + s <= n * s`, put in a goal's
problem for each pair of products in its cone with a factor in common.
Still linear arithmetic over the atoms, so the solver and the oracle (Z3)
do not change; the lemma is sound for the integers, and a product owes its
`Int` range as a sum does, decided under the factors' bounds (`size *
stride` is small for a screen, but must be shown so). Medium: a new kind of
atom, the lemma's instantiation, and D808's grammar. With A, it settles the
36.

**C. puritty changes its layout instead.** Rows as `Array (Builder Int64)`,
so a row is `Array.get (phys s y)` and a cell is read in a row of known
length: linear, but "every row has `stride` cells" is a fact about every
element of an array, a refinement in a type argument, which is further than
A or B. And the flat builder is the layout `perf.py` is held to (§VC34);
changing it is a performance decision before it is a checking one. Not
recommended.

**Leaning: A, then B.** A is small, settles 4 at once, and B's 36 need it.
B is the interesting one: it is what lets the checker see a two-dimensional
layout, the shape most of a terminal's, an image's or a matrix's reads
have, and every step after the product is the linear arithmetic it already
decides. Each is built as the pieces before it were: a corpus case of its
own, the reject cases for its refusals, `refine` and `oracle` held, and
puritty's sites written and counted again (the case study's next snapshot).

### TO15.4 · Questions for Gilbert

1. A, then B, or one of them only?
2. For B, products in a predicate only (`Builder.length cells == size *
   stride` in a record's invariant), or in code too (`phys s y * s.stride`
   becomes an atom whose range is owed)? The second is the one the reads
   need; the first alone states the invariant and proves nothing.
3. A puritty change the first piece leans on: `other : Maybe Screen` as a
   custom type of its own (or with `alt`, one type), since type arguments
   stay refused.

### Dnene21 · A, then B, products in code too, and the alternate screen a type of its own

Gilbert, 2026-11-08, on TO15.4: "A then B, products in code too; yes to the
custom type. Let's do the best we can; i'm eager to increase this 'check
coverage' for puritty and make Geng more useful."

1. Route A first: a refined alias, or a record with refined fields, may be
   a field of a closed record that is a type alias's body; the alias is then
   refined, named after itself (`term` for `Term`), its predicate each such
   field's read through the field, and a record holding it is refined the
   same way. Type arguments stay refused.
2. Then route B, with products in code as well as in predicates: `a * b`
   of two values is an atom with its exact value, owes its `Int` range as a
   sum does, and the layout lemma is instantiated for products that share a
   factor.
3. puritty's `other : Maybe Screen` becomes a custom type of its own.

## TO16 · Route A built: a refined alias as a field of an alias's record (2026-11-08)

Built to Dnene21.1.

| where | what |
|---|---|
| fork, `Canonicalize/Type.hs` | `canonicalizeAliasBody`: a closed record whose field is a refined alias, or a record with refined fields, goes through `recordRefinementAs`, named after the alias (`term` for `Term`), its predicate each such field's read through the field and its own fields' predicates; the first pass gives a placeholder, as for any refined alias. An alias whose body is a refined alias is that alias (`type alias Term = State.Term`). |
| fork, `Canonicalize/Environment/Local.hs` | `refineAliases` reads the aliases in the order of what each names, each into the scope the next is read in, so `Term` reads `Keys`'s predicate and not its placeholder |
| fork, `Canonicalize/Type.hs` | `distinctAliasNames` keeps a bare alias's name off the values in scope: puritty's tests have a function `term`, and a bare `Term`'s `term` was read as it |
| fork, `Reporting/Error/Canonicalize.hs` | `MISPLACED REFINEMENT` names a field of a type alias's record among the places |
| `packages/refine` | a refined constant used as a value, `noKeys : Keys`, is a call with no arguments, so what its signature promises is known where it is used; it was a refined function "used as a value" |

**Tests.** `corpus/refine/nested-aliases`: `Keys` in `Term` in `Model`, a
read two fields down proved, a record built in place held to `Keys`'s
predicate (accepted inside the stack, refuted past it), an update that
moves `at` past the stack refused, an inline record with a refined field
as a field, an alias of `Term`, a value named `term` beside a bare `Term`,
and the constant `fresh`. `reject/refinement-field-alias` refused a
record with a refined field as an alias's field, which is now accepted;
it now holds the boundary, the same record inside a `Maybe` there.
`refinement-alias-misplaced` and `-field-placement` move only in the
message's sentence.

**Gates.** All eighteen pass (no syntax changed, so not `fmt-fuzz`):
`refine` 26 of 26, `nested-aliases` the new one; `oracle` 29 programs,
9,550 questions; nothing else moved. The three fork files were put
through `ormolu` after, which also orders imports it had left; `refine`
and the refinement reject cases were run again on that build.

### TO16.1 · What puritty showed

`Keys`'s invariant (`0 <= at && at < Array.length stack`, written with
tests where `modBy 8` was, since a class method's signature cannot be
refined) and `named`'s length (16) were written on `Term` and accepted
inside `vt`: `keyOptions`, `keyFlags` and `paletteColour` read with
`getProven`. Three things it took inside `vt`, each a finding:

- `Array.foldl` over a `Term` loses it: the accumulator is a type
  variable, which keeps no refinement. Six folds became loops of their
  own. A loop over a callback (`eachParam f`) lost the `Term`'s being its
  own to the in-place pass, and every throughput count rose 6–114%
  (`vte-scrolling_*_region` +114%); four loops with no callback gave the
  counts back exactly.
- A partial application of a function that takes a `Term` is not a call
  the checker sees (D829); it is written as a lambda.
- `x - last > 1` in `View.runEnd` came to owe its range; `last + 1 < x` is
  the same test and cannot wrap.

**It stops at the app.** `Model` holds `term : Vt.Term`, so `Model` is
refined, and the app answers `Task x Model` throughout: a type's argument,
where a refined alias is refused. Holding the terminal in a type of its
own (`type HeldTerm = HeldTerm Vt.Term`, Dnene17's constructor contract)
makes `Model` plain again, but each of `Main`'s 40 reads then goes through
a function that answers the `Term`, and a `Term` holds buffers written in
place, so the ownership checker counts each such read as a use. `Flow`'s
invariant (PR11's one "needs nothing new") was written too and asked
twenty proofs of the resize's arithmetic for its one site; it was taken
out. With the app not building, puritty's changes were all taken out
again, the alternate screen's type among them (it cost the long resizes
1.7–1.9%, for nothing until `Term` keeps an invariant). puritty is as it
was; the language change stays, held by its corpus case.

So **route B waits on the same thing**: `Screen`'s layout is an invariant
of a `Screen` held in a `Term` held in the app's `Model`.

### TO16.2 · The question it leaves

A value that lives in an application's state is threaded through `Task`,
and nothing refined can be a type's argument. Three ways on, for Gilbert:

1. **A refined record alias as a type invariant.** Its predicate holds of
   every value of the type: asked wherever a record of that alias is built
   or updated, as the type checker sees the alias, and known wherever one
   is read, through a `Task` or a `Maybe` too. This is how a reader takes
   `type alias Term = { keys : Keys, … }` already. The cost is in the
   compiler: construction sites must carry the alias to the checker (Core
   erases aliases, §RF3), and an extensible record's update, `{ r | keys =
   k }` in code that never names `Term`, can break a predicate that ties
   two fields, so it would have to be refused or checked at the
   instantiation.
2. **puritty makes `Term` opaque**, `type Term = Term TermFields`, the
   smart-constructor pattern Dnene17 already checks: no language change,
   but every function in `vt` unwraps and wraps, and whether the in-place
   pass keeps a `Term`'s buffers its own through a constructor is
   unmeasured.
3. **A read through a constructor that the ownership checker lends**, so
   that `HeldTerm` works: smallest, but particular to holding one value.

Leaning: 1. It is what the 41 sites, and route B after them, need, and it
is the shape users will write.

## TO17 · Survey: a refined record alias as a type invariant (2026-11-08)

TO16.2's leaning, asked of Gilbert, who leans to it as well ("let's do the
survey first"). **A type invariant** is a refinement that holds of every
value of the type wherever it goes: asked wherever a record of the type is
built or updated, and known wherever one is read, through a `Task`, a
`Maybe` or a fold's accumulator too. Today a refinement holds only where a
signature names the type (D869), and is lost where a value passes through
a type's argument; that is where puritty stopped (TO16.1).

### TO17.1 · The hazard: structural records

Geng's records are structural, so a function can update a field of any
record that has it without naming the record's type:

```gren
setAt : Int -> { r | at : Int } -> { r | at : Int }
setAt n rec =
    { rec | at = n }
```

`setAt 99 keys` gives a `Keys` whose `at` is past its stack, and the update
was written where nothing knew it was a `Keys`. Nominal records (Haskell's,
under Liquid Haskell) never have this; Geng has to place the check.

### TO17.2 · Where each part of an invariant is checked

- **A part that is a field's own type's invariant** (`Term`'s `keys : Keys`)
  cannot be broken by any update: whatever is put in the field is a `Keys`,
  and every `Keys` keeps `Keys`'s. Nothing to check beyond `Keys`'s own.
- **A part that ties fields together** (`at < Array.length stack`, a
  field's own `where`) is checked at each update, where the type is known:
  - **code that names or infers the type**: `{ t | keys = … }` where `t` is
    a `Term`, and every record literal of the type, checked there, as a
    construction;
  - **a `let` helper with no annotation**, whose inferred type is generic
    (`bump t = { t | at = t.at + 1 }`): checked at each call the checker
    sees, where it already reads the helper with its actual record (TO6);
    one passed as a value (a fold's step) is checked nowhere, so it needs
    its annotation, after which its update is checked in its body;
  - **a top-level function generic in a record** that answers the record
    with a field changed, used at a type whose invariant reads that field:
    nothing is known of what it wrote, so the call is refused, with the
    invariant, the field and the fix (a function typed with the type
    itself). One that only reads, `{ r | at : Int } -> Int`, is untouched.

### TO17.3 · Counted

Top-level signatures (`bench/proof-report` scratch scripts, by text; a
signature's lines joined):

| tree | signatures | with an extensible record | answering it |
|---|---:|---:|---:|
| puritty `vt` | 823 | 0 | 0 |
| puritty app | 75 | 0 | 0 |
| puritty packages | 27 | 0 | 0 |
| `core` | 1,405 | 0 | 0 |
| `node` | 263 | 0 | 0 |
| `compiler-common` | 265 | 0 | 0 |
| `gren-format-lib` | 766 | 1 | 0 |
| geng-lang's packages | 2,290 | 4 | 0 |

**The refused case occurs nowhere**: of 5,914 signatures, 5 take an
extensible record, and all 5 only read it (`itemsSpanRows`, protobuf's
`unknown`, the checker's `gather` and `solve`, the wire's `spanOf`).

Record updates, and those in a `let` helper with no annotation updating
its own parameter (the case that needs an annotation if its record has a
relational invariant):

| tree | updates | in such a helper |
|---|---:|---:|
| puritty `vt` | 290 | 0 |
| puritty app | 48 | 0 |
| `core` | 12 | 1 (`String`'s `step`) |
| `node`, `compiler-common` | 18 | 0 |
| `gren-format-lib` | 97 | 14 |
| geng-lang's packages | 598 | 15 |

The 30 are fold steps and walks (`step x acc`, `walk e acc`) over records
of no refined alias; each would need its annotation only if its record
came to have an invariant. puritty has none.

### TO17.4 · What a value's type is, with structural records

`{ stack : Array Int, at : Int }` written out is `Keys`. So "every value
of type `Keys`" is every record of that shape. **The checker can match by
shape**: Core erases aliases (§RF3) but keeps each expression's record
type, field by field, so a record literal, an update or a value read is
held to, or known to keep, the invariant of the refined alias whose fields
and field types it has. Counted: puritty's `vt` has 44 record aliases, the
app 2, `core` 11, and no two share a field set; two signatures in `vt`
write an alias's fields out instead of its name (`Cell`'s, `View`'s), and
neither alias is refined. Two refined aliases of the same shape would each
hold of both; none exists to say whether that should be refused instead.

That keeps type inference as it is. The compiler's part is to list each
refined record alias with its body in the interface, as it lists measures
(TO14), so the checker sees `Term`'s invariant in a module that never
names `Term`.

### TO17.5 · What it costs, and what it would settle

- The checker matches record types against the refined aliases in scope at
  every literal, update and read of a record; puritty's 290 updates and its
  reads are the work.
- A fact is now known of every value of the type, not of named arguments
  alone: each read of `m.term.keys.at` in the app knows `Keys`'s. That is
  more facts per problem, which the solver's pruning (`m4-proof-report.md` PR13) is there for.
- The refused case and the helpers to annotate: none in puritty, none in
  `core`'s signatures, one helper in `core`.

It would settle what TO16 could not: `Term` keeps `Keys`'s and `named`'s
invariants through `Task x Model`, so puritty's 4 nesting sites are
provable as TO16.1 found them inside `vt`; and route B's `Screen` layout
becomes an invariant of every `Screen`, the 36 sites' precondition.

### TO17.6 · For Gilbert

1. Accept: a refined record alias is a type invariant, checked where a
   record of its shape is built or updated and known wherever one is read,
   the generic-update case refused as TO17.2 says.
2. Two refined aliases of one shape: each holds of both, or refused?
   (None exists; refusing is the cautious default.)

### Dnene22 · A refined record alias is a type invariant; two of one shape are refused

Gilbert, 2026-11-08, on TO17.6: "accept TO17; refuse two refined aliases of
one shape (we'll cross that bridge when we come to it)".

1. A refined alias whose body is a record (fields refined, a refined field
   alias, or a predicate on the whole) holds of every record of its shape:
   asked wherever one is built or updated, known wherever one is met with
   nothing known of it, through a type's argument too. Matched by shape,
   Core's record type; each module lists its refined record aliases.
2. An update of a record whose type is not known (an extensible record's)
   that writes a field an invariant reads is refused (TO17.2).
3. Two refined record aliases of one shape are refused; an alias of a
   refined alias is that alias, not a second.

## TO18 · Type invariants built (2026-11-08)

Built to Dnene22.

| where | what |
|---|---|
| fork, `AST/Canonical.hs` | `aliasInvariant`: a refined alias with no parameters whose body is a closed record; an alias of another alias is not one (its shape is the other's) |
| fork, `NodeId`, `Constrain/Module`, `Resolve` | an invariant's predicate numbered, typed and elaborated as a constructor's contract is; typed under the name `$refined`, since a value of the module with the predicate's name would be found first (an outer name wins in the solver's scope), which a contract had too |
| fork, `Canonicalize/Type.hs` | an invariant alias where it is written is its type: no name, nothing asked of a caller, and a record holding one is not refined by it; it may be a type's argument (`Task x Model`, `Maybe Term`) |
| fork, Core | `Alias.invariant`, wire field 4 of `Alias`, a `Named` at `[StepArg 0]`, held to that and to an alias with no parameters; printed under the alias |
| fork, `builder/Generate.hs` | a module that builds or updates a record of an invariant's shape, or updates an open record writing an invariant's field, is walked; a module declaring an invariant is kept, with what its predicate reads (`Core.Refs.recordWrites`) |
| `schema`, `core-wire` | `Alias.invariant`, `AliasInvariantNotItsRecord`; `V7.geng` regenerated |
| `packages/refine` | invariants collected by shape (`shapeKey`, Core's record type written out); a second alias of one shape refused at its predicate; a record literal or update of the shape asked the invariant (`TypeInvariant`, "the invariant of `Keys`"); a record of the shape met with nothing known (a parameter, a call's result, a field, what a pattern binds, a constant) known to keep it, once a record; an update of an open record writing a field an invariant reads refused |

**What moved.** A refined record alias written in a signature asked its
predicate at each call and knew it in the body (Dnene13, D872); it now asks
it where each record is built, so the goals of `record-aliases`,
`record-branches`, `field-refinements` and `nested-aliases` move from calls
and results to record literals and updates. Every refutation is still
made, at the record that breaks the invariant rather than at the call it
is passed to: `uses` line 27's literal, `broken`'s update, `dropped`'s
record (line 67, which its call at 72 was refuted for), `emptied`. Every
proof holds. `Term` holding `Keys` no longer repeats `Keys`'s predicate in
its own: every `Keys` keeps `Keys`'s.

**Tests.** `nested-aliases` now holds a `Term` through a `Maybe`, a fold's
accumulator and a `Task`, each read proved; `setAt`, generic in its record
and writing `at`, refused; `Twin`, `Keys`'s shape refined again, refused.
The fork's `cabal test` 448 (an invariant's round trip; one not of its
record, and one on an alias with parameters, refused).

### TO18.1 · puritty

`Keys` (`0 <= at && at < Array.length stack`, its wraps written with tests
where `modBy 8` was) and `Term`'s `named` (16 long) are written, and
`keyFlags`, `keyOptions` and `paletteColour` read with `getProven`. Nothing
else in puritty changed: the folds over a `Term`, the functions taking one
used as values, and the app's `Model` through `Task` all build as they
were. The unit tests 68 of 68, replay 325 of 325, the charset gate, the
app built, and every `perf.py` count the same to the 0.1 M it prints.

### TO18.2 · What the gates found: a shape is not a type across packages

Eighteen gates were run on TO18; most of what failed is one cause.
`accept/refined-fields` declares a refined `Span = { start : Int, end : Int
}`, and the program it is built into includes `node`, whose
`FileSystem.readFileStream` builds `{ start = 0, end = -1 }` for a file read
to its end. Matched by shape program-wide (TO17.4), that record is held to
`Span`'s invariant and refused, in a package that has never heard of
`Span`. So the case does not compile, and `beam`, `optimize`, `cache`,
`wire` and `fmt` fail on it; `core-golden` moves for that and for the
`invariant` the Core of `builder-lengths`, `refined-fields` and
`refined-records` now carries. `scaling`'s one failure was
`source/declarations` timing out at 64,000 under the gates' load; run
alone it passes (3.84 and 4.20 a step against a bound of 6).

TO17.4 counted no two *aliases* of one shape, but a record literal is not
an alias: libraries build `{ start, end }`, `{ x, y }`, `{ row, col }` for
their own reasons, and a program's refined `Point` would be imposed on all
of them. Shape is a type's identity only where the alias can be seen.

**Scoping alone is not sound.** If the invariant held only in code that
can see the alias (its package and the packages that depend on it), a
record built in `node` and handed to user code typed `Span` would arrive
unchecked, and assuming the invariant of it would prove what is false. So
scoping needs its boundary checked: where a value of the shape crosses from
code that cannot see the alias into code that can, it is asked, as a
signature's refinement was before TO18:

- a call to a function of a package that cannot see the alias, whose
  result is (or holds) a record of the shape: asked of the result;
- a function called back by such a package (a callback passed to it):
  its parameter of the shape is not assumed, and is asked where used;
- what a pattern binds out of such a value, and its fields, likewise.

### TO18.3 · For Gilbert

1. **Scoped invariants with a checked boundary** (above): the invariant is
   asked of every record of the shape built where the alias can be seen,
   assumed of every one met there, and asked of every one that comes in
   from code that cannot see it. Keeps structural records; the boundary is
   the work.
2. **A refined record alias is nominal**: a record of the shape is the
   alias's only where the program says so (an annotation, a signature),
   and the type checker carries the alias to Core. Exact, but a language
   change: today an alias is only a name for a structural type.
3. **Opaque types** for invariants (`type Span = Span { … }`, Dnene17's
   contract): no new mechanism, but every use unwraps.

Leaning: 1. The code built for TO18 is all of it but the scoping; it is
not committed, and puritty's §VC50 waits with it.

### Dnene23 · Scoped invariants with a checked boundary

Gilbert, 2026-11-08, on TO18.3: "go with option 1, scoped invariants with a
checked boundary".

### TO18.4 · Scoping built

- **Who sees an invariant**: a module of the alias's package, or one that
  names a definition of that package. One that reaches it only through
  another package is taken not to, which errs toward checking.
- **Asked and assumed only there**: a record literal or update is asked
  only in a module that sees the invariant, so `node`'s `{ start = 0, end
  = -1 }` is not; a record met with nothing known is assumed to keep it
  only there.
- **The boundary**: a value of a module that cannot see an invariant this
  one does, whose type names its shape, is checked where it is used. Its
  call's answer, when that answer is a record of the shape and the type
  names the shape nowhere else, is asked the invariant, with nothing
  assumed of it; any other mention (inside a `Maybe` it answers, given to
  a callback, the value passed as a function) is refused, since the record
  cannot be held to it where it crosses. A constructor of such a module
  matched here binds what is not assumed to keep it.
- **What is walked**: the checker and the builder walk a definition, and
  keep a module, that names such a value, as they do one that builds a
  record of an invariant's shape.

**Tests.** `corpus/refine/package/boundary`: a package that builds `{
start, end }` with `end = -1` for its own reasons builds and validates
clean; an application with a refined `Span` of that shape that calls it is
refuted where `spanOf`'s answer crosses (with `start = -1`, `end = 0`),
refused where `maybeSpan`'s and `eachSpan`'s do, and proved where it
builds its own. `accept/refined-fields`, which TO18.2 found refused in
`node`, builds.

**Not yet**: a record of the shape that crosses and is only read, never
passed on, is asked all the same; asking only where a crossing record is
passed on, stored or returned would let a module test its fields first.

## TO19 · Route B: a product of two values (2026-11-08)

Built to Dnene21's second point, on TO15.3's design: a product of two
values is an atom of its own, in a refinement and in code, and the problem
around it stays linear, so the solver and the oracle do not change.

- **The atom.** `a * b` multiplies out over its operands' linear forms,
  `(A + c)(B + d) = AB + dA + cB + cd`, and each product of two atoms is the
  atom `p[x*y]`, the same whichever is written first. Its name holds both
  factors (a measure's space and a field's dot written `~` and `!`), so a
  refinement's product, which `term` makes with no state, is the same atom
  as code's: `Array.length a == rows * cols` and a read at `y * cols` share
  `cols`, and two writings of `phys s y * s.stride` are one atom. A product
  of three values (`a * b * c`, or a product atom times another value) is
  not multiplied out: in code it is `not checked`, as every product of two
  values was; the fork refuses it in a refinement (`NONLINEAR REFINEMENT`,
  now "multiplies more than two values", D808 widened).
- **What a problem knows of it.** A product atom is exact, as a
  refinement's arithmetic is (D809): it is not held to `Int`'s range. The
  cone follows it to its factors as it follows a sum to its operands, and a
  fact about a product counts as about its factors when the cone chooses
  facts, so `Array.length a == rows * cols` joins a problem that reaches
  `y * cols` through `cols`. Each product the problem reaches brings two
  facts of the integers, as disjunctions: two factors at least 0 make a
  product at least 0; and for two products with a factor in common, `a *
  s` and `n * s`, the layout lemma: `a < n` and `s >= 0` give `a * s + s
  <= n * s`, a row's last cell before the next row's first.
- **Its range.** A product in code is a sum (D827) whose exact value is the
  product atom, and owes that it stays inside `Int`. The lemma settles the
  layout's: `y * cols + cols <= rows * cols`, which is a length. When an
  obligation with a product is not proved, each factor's least power of
  two, `|x| <= 2^k`, is found by halving, and when the two powers multiply
  to at most `2^30` that bounds the product inside `Int`, a fact added and
  the problem asked again (TO19.3; first built as boxes tried from the
  square one out, for every problem with a product, which TO19.3 measured).
  The halving is a factor of two short of the boxes at the edge: `2^16`
  and `2^15 - 1` was a box, and is `2^31` by powers, so not shown.
  And an obligation that is one product, still
  undecided, is refuted when the facts allow both factors past 46,340 (with
  either sign), whose square is past `Int`: those values, and the product
  they make, are the report's.
- **No false counterexamples.** A model of the linear problem may give a
  product atom a value its factors do not multiply to. Such a model is not
  a counterexample of the integers, so the outcome is `undecided`, with a
  reason of its own (`Undecided` now carries one; the solver's budget is
  the empty one), and not `refuted`.

**Tests.** `corpus/refine/products`: a read at `y * cols + x` of an array
`rows * cols` long, proved with its product's and its sum's range; the same
with `x <= cols`, refuted with one row and one column, `x = 1`; a product of
two values at least 0 at least 0, proved, its range refuted at 46,341 each
without bounds or with sides up to 2^20, proved with sides up to 4,096 and
100,000 (a box), and undecided with sides up to 50,000 and 40,000, which is
inside `Int` but which no box shows. `obligations`'s `area`, whose
`r >= 0` was refuted with `w * h = -1`, a value no product of its factors
has, is proved, and its range refuted at 46,341 each.
`reject/refinement-content` refuses `n * m * n`, where it refused `n * m`.

### TO19.1 · A loop's parameters keep their invariant

A self-calling local function walks its body once with values it infers
for its parameters, and each call checks its arguments against them. The
values the walk was given held no type invariant: a fresh parameter of a
type with one is assumed to keep it, but a loop's were not, so a loop over
a `Back` lost `16 <= pageRows` from its second step on. Each parameter now
keeps its type's invariant as a fresh one does.

**Test.** `corpus/refine/invariant-loops`: a `Back` whose invariant is
`16 <= rows && rows <= 4096`; `dropAll`, a loop that calls a function
needing the invariant, is proved, and `shrinkAll`, whose loop shrinks
`rows` past it, is refuted with `back.rows = 16`.

### TO19.2 · A fact's conjuncts chosen one at a time

The cone (§RF19) chose whole facts: a fact any atom of which the goal
reached joined the problem whole. A type invariant is one fact of many
conjuncts, and puritty's `Term` has twenty-one, so a goal about the cursor's
`x` brought the scroll region, the margins and the stored configuration's
sizes, and each atom those name brought more. Each conjunct is now a fact
of its own to the cone, chosen when it reaches the goal, and the error
still shows the facts as written: each of which a conjunct was chosen.

It did not make puritty's build faster by itself (12:30 where the build
before it took 10 minutes, with more refinements in puritty at the same
time to check); TO19.3 found where the time was.

### TO19.3 · The search's cost: split only where the values break an `or`

With TO18's invariants on `Screen` and `Term` and the 1000 × 1000 caps,
puritty's `vt` took 12 min 31 s to build (860 s of CPU), where it took
about 5 s before them. Two causes, each measured on the 2,622 questions the
build recorded (`GENG_REFINE_QUERIES`) and replayed through a Python port
of the solver that follows it step for step, `bench/refine/replay`, which
gives every recorded verdict back:

- **Products bounded on every problem.** The boxes of TO19 were tried, 31 of
  them each two linear questions, on every problem with a product that was
  not proved, a goal's or an obligation's. A V8 profile had them the
  largest cost: the build ran past 25 minutes. Only an obligation's own
  products are bounded now, each factor's power of two found by halving,
  about ten questions for a product: the build was 4.5 minutes with
  `Screen`'s invariant alone, 10 with `Term`'s configuration, and the
  12:31 above with the rest of `Term`'s and the screen helpers'
  refinements.
- **Every `or` split in turn.** Each `or` of the problem, and each `/=`,
  was split in order, the plain comparisons put to the Omega test first
  (PR13's pruning), and each leaf put to it again. A question whose facts
  hold a dozen `or`s walked their combinations: two of `printPoint`'s
  questions used up the budget of 1,024 leaves, with 12,453 prunings
  besides, which the budget does not count, and came back undecided after
  13,477 Omega tests each (on the recording before `Term`'s invariants,
  226 s of the replay's 262 s).

**The change (Dnene25).** The comparisons alone go to the Omega test, and
when the values it gives meet every `or` too, they are the answer. When
they break one, the last broken is split, and each branch is put to the
test again. A problem whose comparisons settle its `or`s is one test. The
goal's negation is put after the hypotheses, so splitting the last broken
splits the goal's first, which is what a proof needs. The budget counts
Omega tests. And the Omega test keeps, of the inequalities with the same
coefficients, only the tightest, where it kept every weaker copy of a
bound, each atom's `Int` range among them, and combined each with every
bound on the other side; a pair of opposite forms whose constants cross
is a contradiction, and one whose constants meet is an equality, which is
what the old step found for exact opposites.

**Measured.** On the replay of the 2,622 questions (Python, so slower than
the checker):

| search | time | Omega tests | verdicts moved |
| --- | ---: | ---: | --- |
| before (each `or` in turn) | 302.5 s | 75,400 | — |
| split where broken, first broken | 16.2 s | 7,873 | 8 undecided decided |
| … and tightest bound kept | 8.5 s | 7,826 | the same 8 |
| … and last broken split (built) | 1.9 s | 6,067 | the same 8 |

The 8 that moved were undecided at the budget: 6 are proved and 2
refuted, and Z3 agrees with each (`replay.py --z3`). No decided verdict
moved, of those recorded. On the older recording of 1,394 questions (before `Term`'s
invariants), the search before took 262 s and the built one 2.6 s, with
the same kind of 8 moved.

puritty's `vt` builds in **7.4 s** (12 s of CPU), from 12 min 31 s, with 90
errors where it had 96. A counterexample is now the values of the branch the search
reached, not of the first leaf in order, so some differ: 259 of the 1,586
refutations recorded show other values, each still breaking its goal
(the oracle gate holds every one to Z3). puritty's next checks snapshot
will show them.

**What moved in the corpus.** `constructors`, `loops`, `obligations`,
`results` and `errors` show other values for one or two refutations each,
as does `reject/refinement-not-proved`'s first error (`i = 0` for `-1`),
`midpoint`'s `lo + hi` now `lo = 2, hi = 2147483646` where it was the two
halves. `errors`' `manyCases`, the goal past the budget, was proved: ten
values each 0 or 1 settle the goal in one test now. It is written again
as twelve values each −1 or 1, whose sum is even, so that `i == sum` and
`-1 <= i` give `0 <= i` only by parity; the values the solver gives the
`/=`s not yet split always break one more, so the search walks 3,432
tests where the budget is 1,024, and the read is undecided, as the case
means. Z3 finds it `unsat`.

### TO19.4 · Values whose products break, asked again with them held

A model of the linear problem may give a product atom a value its
factors do not multiply to, and TO19 answered such a question undecided,
with the products' reason. With `Screen`'s invariant every problem about
a screen holds `size * stride == Array.Builder.length cells`, so a goal
that has nothing to do with the product, `rowOffset`'s `y` with no bound
on `y`, was undecided whenever the values the solver chose broke that
product: 63 of puritty's 90 errors were, each saying that it was about a
product of two values, which it was not.

Such a question is now asked once more with each product's factors held
to their values in the model and the product to theirs. That problem is
still linear, and each of its solutions keeps every product, so a
solution is a counterexample of the integers: the error is a refutation
with values, `y = -2` and a screen of one cell. When it has none, the
question stays undecided with the products' reason. A goal that holds
within `Int` only by the product's value, as `corpus/refine/products`'
sides of 50,000 and 40,000, stays undecided, since held to values that
multiply inside `Int` it has no solution.

The products' reason said a product stays inside `Int` when one value is
at most `2^k` and the other below `2^(31 - k)`, "as when both are at most
46,340": the boxes of TO19, which never showed 46,340 (no box holds it).
It now says what the halving shows: values at most `2^j` and `2^k` with
`j + k` at most 30, as when both are at most 32,768
(`docs/user/refinements.md` too).

puritty's 63 are now refutations, each a call whose row the caller does
not bound, which is the adoption's to settle.

### Dnene25 · Split an `or` only where the solver's values break it

A disjunction is split only when the values the Omega test gives the
comparisons break it, the last broken first, and the budget counts Omega
tests; the Omega test keeps the tightest of the bounds with the same
coefficients. A decided question is decided the same, and a counterexample
is a solution of the branch reached, which can differ from the first leaf
the walk in order found, as an error's values (PR13's promise of the same
values is withdrawn). Chosen for TO19.3's measurements: the walk in order
spent most of puritty's build on two undecided questions.


### TO19.5 · A record a callee's predicate reads keeps its invariant

A body that reads `t.screen` assumes `Screen`'s invariant of it (`fieldOf`,
TO15). A callee's predicate read with the caller's values did not: `ringRows
0 t.rows t`, whose `y` must be at least `0 - t.screen.hist`, asked for
`0 <= t.screen.hist` and knew nothing of `t.screen`, since the caller's
body never read it. `unfoldMeasures`, which every predicate read with
values goes through, now walks the predicate first and assumes the
invariant of each record it reads a field out of (`assumeRead`).

### TO19.6 · A branch's facts that reach its value through its own

A `case` keeps, under each alternative's condition, the facts the
alternative learned about its own value (`leaveBranch`, D850's era), and
drops the rest, since every fact kept is a disjunction in every later
question. A fact about a call inside a call was dropped: in

```gren
left =
    if x > 0 then
        Builder.set 0 x (Builder.set 1 x cells)

    else
        cells
```

the outer `set`'s fact names the branch's value and the inner one's, and
the inner `set`'s fact names the inner one's and `cells`; only the first
was kept, so `left` was not known to have `cells`' length. puritty's
`splitWhole` and three writers of a row were refused so.

`leaveBranch` now keeps every fact of the alternative that reaches its
value through the alternative's own facts, and through the definition of
the value when an inner `case` merged it, so that `else if` chains and an
`if` inside a `when`'s alternative carry their calls' results out too
(Dnene26). A version that also followed every definition any such fact
named (C) found 3 more of puritty's errors while they were being fixed
but took its build from 42 s to 2 min 8 s: it pulled in every merged field
of every record in reach, and `toAlt`'s question, a record of ten fields
merged over three levels, ran out of its 1,024 Omega tests, 20 s by
itself. The version built steps only from the value to its own
definition, which each level then does again for the level inside it.

Measured on puritty's `vt` as committed (TO19.8), the machine idle, the
least of three builds:

| checker | errors left | build |
|---|---:|---:|
| before this work (Dnene25) | 6 | 12.7 s |
| A: TO19.5 | 3 | 16.0 s |
| B: A, and the facts that reach the value through the branch's own | 0 | 16.8 s |
| as built: B, and through the value's own definition | 0 | 17.5 s |

TO19.5 costs the most: every function that reads `t.screen` now asks its
questions with `Screen`'s invariant, eleven conjuncts and a product, in
them. The last row's step costs puritty 0.7 s and gains it nothing (it
has its `else if` chains in functions of their own, below); it is what
makes `chosen` and `inWhen` below proved.

A three-way `if` choosing a screen in a `let` (`printPoint`'s insert,
`toAlt`'s alternate screen) is still not decided: with the facts now
carried, its question merges each of the screen's fields at each level,
and the search runs out of its budget. puritty gives each its own function
with a result refinement (`insertFor`, `altScreen`), which costs nothing
at run time (TO19.8).

**Tests.** `corpus/refine/call-reads`: a `Term` holding a `Screen` whose
invariant gives `0 <= hist`, passed to a function whose `y` must be at
least `0 - t.screen.hist`, proved from two callers that never read the
screen; `twice` (a `set` of a `set` in one branch), `chosen` (the same in
an `else if`) and `inWhen` (an `if` inside a `when`'s alternative)
proved; `grown`, whose inner branch pushes, refuted with `cells` empty and
`left` of one element.

### TO19.7 · `core`: lengths `setMany` and `takeFirst` keep

puritty's `writeRow` writes `Array.takeFirst s.cols row.cells` into its
row with `Array.Builder.setMany`, and neither said anything of a length.
`Array.Builder.bound` and `Array.sliceBound` now say their result is at
most the index when the index is not negative, which `setMany` and
`Array.slice` need; `setMany` says the builder's length is kept when its
values fit (`index < 0 || length builder < index + length values ||
length r == length builder`); `slice` and `takeFirst` say they answer at
most the array's length and at most `to` (`n`) elements when that is not
negative. Each is proved; `corpus/refine/core` gains those five goals and
moves the rest by the lines the documentation took.

### TO19.8 · puritty: every read of a screen row in range

puritty's `vt` went from 90 errors at TO19.4 to none. What it took:

- `Term`'s invariant says its screen is its size (`screen.rows == rows`,
  `screen.cols == cols`), and `Screen`'s that its scrollback fits in its
  ring (`0 <= hist`, `hist + rows <= size`, and `rows < size`, which every
  ring but a view's already was; a view takes one row more).
- Every function that makes a screen from a screen says it keeps its
  `rows`, `cols`, `hist` and `size` (36 of them), and every row a function
  takes is refined: a logical row `0 - s.hist <= y && y < s.rows`, or the
  ring's bounds for the functions that move rows (`moveRows`).
- A resize sets the new screen in the same update as the new size
  (`Scroll.resized` takes the screen), the old one settled into the term
  first so that nothing takes it twice.
- Where a fact cannot be written, a test the code already passes says it:
  the hidden screen of `toAlt`/`toMain` is the term's size, which a
  `Maybe Screen` cannot carry, so one that were not is made again (or the
  main screen not shown); `screenUp` keeps a row only when there is room,
  which `pageOut` makes, and `pageOut` packs at most `hist` rows; a queued
  cell of `spreadWork` outside the screen is skipped; `cursorOf` reads the
  cursor's row only once it knows the row is in view; `unheadAbove` does
  nothing with no row above; the hidden screen's `hist` is clamped to what
  its invariant says, which the checker does not know of a screen out of a
  `Maybe` there (`open-items.md`). None of these
  branches is taken by puritty's 68 unit tests or its 325 replay cases,
  which all pass.

The last 10 were in `Vt`'s scrollback and selection arithmetic
(`rowsBetween`, `rowsHash`, `promptJump`): they subtracted counts of rows
nothing bounded, the scrollback's (`t.back.rows`) and every row ever
pushed out of it (`t.back.gone`, `rowsPushed`). The second only grew, and
at 32 bits would have wrapped after 2^31 rows, about an hour of `yes`.
Gilbert chose to cap them: `Back` counts at most 2^29 rows in its pages and
2^29 dropped, an invariant kept by adding with saturation and by dropping a
page at the cap as at the byte limit, so that the ring's, the pages' and
the dropped rows' sum stays inside `Int`; an absolute row from the app is
read through one function that saturates far above any scrollback. `vt`
now builds with every refinement proved (puritty `docs/vt-core.md` §VC51).

**What it costs at run time.** The first build was up to 118% slower on
scrolling, and the cause was not a check: `resizeTo`, rewritten to settle
the screen into the term, handed `t.screen` to a reader, so its result was
not fresh, nor `dispatch`'s, and the in-place pass copied the screen at
every line feed. Taking the screen first, as before, and setting the new
one with the new size in one update, put it back. Of the run-time tests
added, one form of `printAscii`'s stop, `i + min (n - i) (cols - t.x)`,
cost 17% on `vte-light_cells` though it does no more than `min n (i + cols
- t.x)`; `if n - i <= room then n else i + room`, computed once, costs
nothing. puritty's counts are now within 1% of its record but for
`vte-scrolling` (+1.35%), the four region cases (+1.87%), `vte-unicode`
(+1.35%), all from the overflow-safe forms in `decodeRun` and `printAscii`,
and two resizes (+3.7%, with two others 3.5% lower); Gilbert accepted them
and the record was moved.

### Dnene26 · A branch keeps the facts that reach its value

`leaveBranch` keeps, under an alternative's condition, every fact the
alternative learned that reaches its value through its other facts or
through the definition of the value an inner `case` merged; not every
definition such a fact names. Chosen for TO19.6's measurements: the facts
about the value alone lost a call inside a call, and every definition in
reach made one of puritty's questions run out of its budget.

## TO20 · A `Bool` in a refinement (2026-11-09)

D822 let a predicate read a name directly only if it was an `Int`, since
the checker reasons about `Int`s; a `Bool` was among the types "it cannot
use". It could: the checker already gave a `Bool` argument an atom that is
1 when it is `True` (`boolAtom`), and `predicate` read such a name as a
condition. What refused it was the front end. puritty needed it twice
(TO19.8): `screenUp` keeps a row only when its caller has made room in the
ring, and `unheadIf` reads the row above `y` only when `stale`, and with a
`Bool` that could say neither, each tested at run time what its callers
already knew.

**Built.**

| where | what |
|---|---|
| fork, `Canonicalize/Type.hs` | a name or field read directly may be a `Bool` (`isBool`); `boolPath` says whether a path is one, by the types of the names it starts from, and the shape check counts it a condition, so `r == (0 < n)` compares two conditions, as Dnene17's `==` does, and `(n < 0) == n` is still refused as comparing a condition with a sum |
| fork, `Type/Constrain/Expression.hs` | `atInt` gives `==` and `/=` their `Bool` signature when a side is a `Bool` read directly, by the signature's names' types |
| fork, `Reporting/Error/Canonicalize.hs` | "not an `Int` or a `Bool`", and that a `Bool` is a condition |

**Tests.** `corpus/refine/bool-refinements`: `push : (keep : Bool) -> (room :
Int where not keep || 0 < room)`, proved from `push True 3`, `push False 0`
and a caller's own test, refuted from `push True 0`; `onlyOn : (flag : Bool
where flag)`, refuted from `onlyOn False`; a `Bool` field, `not cfg.on || n
< cfg.limit`; and `positive : (n : Int) -> (r : Bool where r == (0 <
n))`, whose `True` proves `0 < n` at a call. `reject/refinement-content` and
`reject/refinement-fields` move only in the message's words.

**puritty.** `screenUp`'s `bottom` says `not keep || screen0.hist +
screen0.rows < screen0.size`, which its callers prove from their own test
before `pageOut` or from `pageOut`'s result, and `unheadIf`'s `y` says `not
stale || 1 - s.hist <= y`, which every `stale` gives, since each includes
`t.y > 0`. The two run-time tests are gone, and `perf.py` counts the same
to 0.1 M: they cost nothing, and were never taken.

### Dnene29 · A predicate may read a `Bool` as a condition

A name or field a predicate reads directly is an `Int`, or a `Bool`, which
is a condition: it may stand alone, be joined with `&&`, `||` and `not`,
and be compared with `==` or `/=` to another condition. Amends D822, whose
reason (the checker reasons about `Int`s) did not hold for a `Bool`.
Gilbert asked for it, 2026-11-09, after TO19.8's run-time tests.

### TO20.1 · A constructor whose fields are type variables makes nothing foreign

TO18.3's boundary takes what a constructor of a module that cannot see an
invariant binds as from that module, since records are structural and such
a module could have built one of the invariant's shape that breaks it. That
holds for a constructor with a record among its fields; it does not for
`Just`, `Ok` or `Err`, whose fields are type variables: by parametricity
`Maybe` cannot have built the `Screen` a `Just` holds, which came from
whoever applied `Just`. `GENG_REFINE_EXPLAIN` showed it was this
(`m4-investigate.md` IV6): puritty's `hiddenHist`, matching `Just main` on
a `Maybe Screen`, was refused with `hist = -1`, `core`'s `Maybe` being among
the modules that cannot see `Screen`. `checkWith` now gathers the
constructors every field of which is a type variable, and a match of one of
them is not a boundary. puritty's clamp in `hiddenHist` is gone.

No small program reproduces the refusal: an application or a package with
an invariant of its own, matching `Just` on a `Maybe` of it, with `core`
built from source or not, was proved by the checker before the change too,
so `core`'s `Maybe` is among the blind modules only in a build like
puritty's, which was not reduced further; the boundary's own cases
(`corpus/refine/package/boundary`) still refuse what crosses from the
package, `maybeSpan`'s record among them, built inside it.


## TO21 · `core`: a filter keeps no more, a sort keeps the length (2026-11-13)

puritty's choose-buffer list keeps a selected row, and drawing it worked
out the first row shown as `selected - height + 1`, which `geng checks`
found could wrap: nothing tied `selected` to the rows. The rule that does
(`0 <= selected && (selected == 0 || selected < Array.length rows)`, a
type invariant on puritty's `Listing`) needs to hold at each write, and
most writes clamp to the rows *shown*, a sorted copy of the rows the
filter kept. Neither `Array.keepIf` nor `Array.sortWith` said anything of
a length, so the rows shown could not be shown to be no more than the
rows.

- `keepIf` and `indexedKeepIf` answer at most the array's length. Their
  helpers carry `T.length acc <= index` and `index <= len`, and answer
  `T.length r <= len`: each step pushes at most one value.
- `sortWith`, and `sort` and `sortBy` on it, answer the array's length.
  `sortPasses` now says what it already did (`T.length r == len`): it
  answers `src` or a merge pass over `dst`, both that length.

Each is proved; `corpus/refine/core` gains the new goals and moves the
rest by a line. `core-golden` moves by `core.Array`'s digests only (178
lines, no other module). `Array.findFirst`'s index is still promised
nothing: a refined field inside `Maybe` is refused (`MISPLACED
REFINEMENT`), so it cannot say `0 <= index < Array.length array`; a
caller clamps at its write (puritty `vt-core.md` §VC63).


## TO22 · `core`: `Array.findIndex`, and `remove`'s length (2026-11-13)

RX9.1's suggestion B, chosen by Gilbert: `Array.findIndex : (a -> Bool) ->
(array : Array a) -> (r : Int where -1 <= r && r < Array.length array)`,
-1 for none, proved from its loop; `max 0 (findIndex p xs)` is an index of
a nonempty `xs`. And `Array.remove` and `removeMany` say what they leave:
an index of 0 or more inside the array (and a count that fits) leaves it
that many shorter. Proving them took `spliceStart` saying it answers the
index when the index is inside (`index < 0 || len < index || r ==
index`), and `removeMany` testing "nothing to remove" itself rather than
`count == 0` of a `clamp`, which the checker does not trace back to how
`count` was made; the code does the same.

puritty's tab order (`tabs.md` TB15) uses both. `corpus/refine/core`
gains the goals, every one proved; `core`'s suite gains three
`findIndex` tests at its four sizes (1,021, on node, natively and on the
BEAM); `core-golden` moves by `core.Array`'s digests only.

**A trap that is not a refinement's to catch.** `Array.append a b` puts
`a` after `b` (its documentation says so), where `++` and `prepend` keep
the order written. puritty's first use of it had the right length, so
every rule held, and the order was wrong; its tests caught it.


## TO23 · `meant`: a fallback meant, marked where it is (plan, 2026-11-13)

Gilbert chose RX11's design (`m4-refine-next.md` RX10, RX11, Dnene55):
`meant REASON EXPRESSION`, a keyword expression whose value is its
expression's, accepted as the whole body of a fallback branch or the
whole default of `Maybe.withDefault`, `withDefaultLazy` or
`Result.withDefault`; `REASON` a constructor with no arguments, of any
type of the program's. The steps:

1. **The compiler's parser** (`Parse/Expression.hs`): `meant` is reserved
   (`Parse/Variable.hs`), and read where an expression may begin, as `if`
   is: the keyword, a capital name, qualified or not, then an expression.
   `Src.Meant`.
2. **Canonicalization**: the reason resolves as a constructor (`MEANT
   REASON NOT A CONSTRUCTOR`; one with arguments, `MEANT REASON TAKES
   ARGUMENTS`); the expression is canonicalized and answered as it is, so
   no stage after sees `meant`. The mark, its expression's region and the
   constructor's canonical name, rides up the canonicalizer's warning
   channel as a constructor that is not a warning, and `Canonicalize.Module`
   puts the marks in `Can.Module`.
3. **Core**: `Module.meant`, field 21, each a span and the reason's name,
   sorted by span; `v7.proto`, both codecs, the wire gate's unknown field
   moving to 22. No pass and no backend reads it.
4. **The checker**: a fallback whose value is a marked expression is
   classed `meant`, with its reason; a mark on anything else refuses the
   build (`MEANT IS NOT A FALLBACK`, Dnene55's first row), in every
   module that has a mark, whether or not it has a refinement.
5. **`geng checks`**: `meant` lines and a count; a meant fallback the
   checker shows never runs fails the guard (Dnene55's second row), and a
   constructor of a type used as a reason that no mark uses is reported
   and fails it; the baseline holds no meant fallback.
6. **The formatter**: its parser (`compiler-common`) and printer read and
   write `meant`; the `fmt` gate, and `fmt-fuzz`, the syntax having
   changed.
7. **Cases and documents**: `corpus/refine/meant`, reject cases for each
   error, an accept case run on every target; `docs/user/checks.md`,
   `core.md`.

RX11.4's verified `Input` waits on RX10's D (where a value came from),
not part of this piece.

### TO23.1 · Built

Each step as planned, with these findings on the way:

- **`meant` reserved bit its own codec.** `Core.Module`'s field and the
  report's record fields were named `meant`, which the keyword makes a
  reserved word; they are `marks`, `meantReason` and `meantCount`. A
  search of every Geng source, puritty's included, found `meant` only in
  comments and strings.
- **The marks ride up the warning channel.** `Reporting.Result.listen`
  hands back what a computation warned; `Canonicalize.Module` takes the
  marks out of the values' and the instances' warnings. `Compile` drops
  canonicalization's warnings, so nothing else sees them.
- **A parenthesized `meant` takes the parentheses' region**, since the
  region a value has in Core is the outermost one, and a default is
  written `withDefault (meant Unset 80)`.
- **A module with a mark is walked whole.** The first cut walked only the
  definitions whose body's span held a mark; a build refused every mark
  in `accept/meant` that way while `geng checks`, which walks everything,
  took them: the span test did not hold of a definition's lambda. A
  module with a mark is rare and small enough to walk whole, which is
  also the strict choice: no mark goes unchecked for a cut's sake.
- **The walk's state is reset per definition** (`carry`), goals and
  queries kept; the taken marks are kept now too, or every mark but the
  last definition's read as misplaced.
- **`withDefaultLazy`'s default is a function**: its mark is on the
  function's body, `\_ -> meant Unset 24`.
- **Gren has no doc comment on a constructor**, which RX11.3 assumed: a
  reason's words are an ordinary comment beside it, and the report shows
  its name.
- **A reason no mark uses** is reported at the first mark of its type,
  Core's data declarations having no span; the line names the type.

**The formatter** (`compiler-common` 455b103, `gren-format-lib` 534e63a,
`gren-format` e463ec9, `gren-coverage-node` 55ab142): the parser and AST,
`meant` reserved, the printer (`meant Reason` never breaks; the expression
stays beside it when written so, and drops below, indented, when written
there or when it is an `if`, `when` or `let`), the unused-imports pass
counting a qualified reason as a use of its import, and the coverage
index walking it. `compiler-common`'s suite 498 (7 new), `gren-format-lib`
394 (1 new).

**Cases.** `corpus/refine/checks/meant`: a meant branch and default that
can run, a stale mark and an unused reason, the run failing with `A MEANT
THAT IS NOT SO`. `accept/meant` runs on every target. Four reject cases:
`meant-not-a-fallback` (the checker's two refusals), `meant-reason-arguments`,
`meant-reason-unknown`, `meant-no-reason` (`MISSING REASON`). `run.py -f
meant`: 65 case-runs, 60 pass, 5 skipped on stock.

**Gates**, all nineteen, `fmt-fuzz` among them, the syntax having changed:
17 of 19 in 3,354 s, then the other two after their recordings: `fmt`
asked for `Geng.Core` and the checker's module to be formatted, and
`core-golden` for `accept/meant`'s goldens, `core.Maybe`'s digest gaining
the case's line. `compiler-common` 498 in `suites`, `wire`'s unknown field
22, and `proto`'s generated `V7.geng` regenerated from `v7.proto`.


## TO24 · A variant's doc comment, and a reason must say why (plan, 2026-11-13)

Gilbert, on TO23's finding that Gren has no doc comment on a constructor:
"We can change Geng if it helps." It helps `meant`: a reason's words reach
the report, and a reason with no words is refused. The steps:

1. **The parsers** (the compiler's `Parse/Type.variant`, and
   `compiler-common`'s): a variant may be preceded by a doc comment,
   `| {-| what was missing -} Input` or on the line above it; the
   formatter keeps it there. `Src.UnionVariant` gains it.
2. **Canonicalization** gives `Can.Module` each constructor's words
   (`_ctorDocs`, by name), as it gives the constructors' contracts; no
   other stage sees them.
3. **Core**: `Ctor.doc`, field 5, an index into `strings` (0 for none);
   `v7.proto`, both codecs. Printed Core shows it after the constructor.
4. **The checker**: a `meant` whose reason has no doc comment refuses the
   build, `REASON WITHOUT WORDS` (what is wrong is in the code as written,
   Dnene55's first row); the report shows a reason's words beside each
   `meant`, `STALE` and `UNUSED` line.
5. **The formatter** prints a variant's doc comment where it was;
   `fmt`, `fmt-fuzz`.
6. **Cases and documents**: `corpus/refine/checks/meant` and `accept/meant`
   with words, a reject case for a reason without; the user guide, the
   corpus README, `core.md`.

The docs JSON's `cases` are pairs of a name and its arguments, a format
Gren's other tools read; a variant's words are left out of it here, to
be added with Geng's own documentation tool.

### TO24.1 · Built

Each step as planned, and one finding that reached back into TO23:

- **The checker was not handed a reason's module.** The build gives the
  checker the modules it walks and, of the others, only the definitions it
  needs (`Generate.checkerReads`, D874), dropping a module none of whose
  definitions is needed. A module that declares only a `Reason` type, as
  `accept/meant`'s does, was dropped, so its words, and its type's other
  constructors, never reached the checker: the reason read as wordless,
  and a reason nothing used there would never have been reported, TO23's
  hole too. A module declaring a constructor a walked module's `meant`
  names is kept now.
- **`REASON WITHOUT WORDS` is said once for a reason** in a module, at its
  first `meant`, however many name it.
- **The report's lines** carry the words in brackets after the reason:
  `meant: Main.Input (what came from outside was missing)`, and the same on
  `STALE` and `UNUSED` lines; `--json` has them as `meantWords`.
- **The formatter** (`compiler-common` 22aabaa, `gren-format-lib` 1c339b2,
  `gren-format` af59bad) puts a variant's doc comment on the separator's
  row and the variant under it, aligned with the `{-|`, wherever it was
  written; a doc comment of several rows keeps its shape. `compiler-common`
  502 (4 new), `gren-format-lib` 395 (1 new), the format CLI 91.

**Cases.** `checks/meant` and `accept/meant` give their reasons words (the
accept case on the line above and beside the `|`), `meant-not-a-fallback`
too, so that it stays about one thing; `reject/meant-reason-without-words`
names a wordless reason twice and is refused once. `run.py -f meant`: 78
case-runs, 72 pass, 6 skipped on stock. `core-golden`: `accept/meant`'s
`Reason` module prints its constructors' words.

**Gates**, all nineteen, `fmt-fuzz` among them, split with gmktec7
(`gates.py --remote gmktec7`): 18 of 19 in 2,414 s, and `fmt` after
`Geng.Core`'s `Ctor` was formatted.

## TO25 · `meant` on a real program: puritty's 1,114 (2026-11-13)

Gilbert: apply it to puritty and check the reports. puritty's
`geng checks Main` (`app/linux`) listed 1,114 fallbacks that can run.
Each was read and given a reason; the program's own record of the work is
puritty `docs/vt-core.md` §VC64.

| | before | after |
|---|---:|---:|
| checks hold | 1,985 | 1,985 |
| fallbacks never run | 47 | 47 |
| can run, in the baseline | 1,114 | 133 |
| meant | — | 981 |
| open | 0 | 0 |

Nine reasons were enough for the whole program (`FromOutside`, `NotSet`,
`NotOpen`, `NotKnown`, `OutOfRange`, `NoMore`, `NotYet`, `Gone`,
`Refused`), one `Reason` type per package, each package holding only the
ones it uses. No `STALE` and no `UNUSED` after the marks were placed.

**What reading every fallback found.** Of the 1,114, 121 cannot run but
the checker cannot see why, and 11 are bugs that a fallback was hiding
(in puritty's ssh client: a malformed `Port` becoming 22, unreadable
channel data dropped, a failed seal counted as sent). Neither kind is
marked: `meant` there would be a false claim, so they stay in the
baseline. The marks are what made the reading worth doing; a bare count
had not prompted it.

**What the language and tools should take from it:**

- **`String.split` should say its result is not empty.** A dozen of the
  121 are `Array.first`/`Array.last` of a split. A contract in `core`
  (`1 <= Array.length r`) would prove them; the same kind as TO21.
- **A default's place is its call's.** The report's row and column for a
  `withDefault` default is where the call starts, which in a pipeline is
  the pipeline's first word, up to twenty rows above the `withDefault`
  itself, and two defaults in one pipeline share a place. Placing marks
  by script had to search forward and was wrong twice, which the report
  caught: one mark went on the inner default where the outer was meant,
  the checker matched neither, and the report said `open` for both. The
  `--json` report should carry the default's own span.
- **A `Maybe` that means yes or no** (`Nothing` is success, or "not this
  key") has no reason that fits, and reads oddly as a fallback. Not a
  change to `meant`: those are better as a `Result` or a `Bool`.

## TO26 · `x /= Nothing` is a test of `x`'s tag (2026-11-13)

Working down puritty's fallbacks that cannot run (`docs/vt-core.md`
§VC64's 121, its round 10) found that the checker learned nothing from
`m.menu /= Nothing`: `==` and `/=` were read at `Int` and `Bool` only. A
`when m.menu is` after the test, in the same function, had its `Nothing`
branch reported as one that can run.

**Now:** `==` and `/=` at another type are an operation of their own
(`OEqCustom`), in either form the lowering writes: `Basics.eq` or
`Basics.notEqual` with an instance, or a `core` instance's own method
(`Maybe.$i$Eq$Maybe$eq`, which is what `==` at a `Maybe` lowers to; `/=`
stays `Basics.notEqual`). When one side is a constructor with no fields
written in place (`Nothing`, a custom type's `Closed`), the two are equal
exactly when their tags are, whatever the other's fields hold; the formula
also says both tags are among the type's (the range a match's bounds give,
`ctorTags`), so that "not `Nothing`" is "`Just`" and the default of a
`withDefault` after it is never used. Two values that may both have fields
say nothing, as before. An `Eq` instance outside `core` is not read: one
written by hand need not compare tags.

A refinement's predicate cannot write a constructor (`BAD REFINEMENT`), so
the operation is read in bodies only.

**Case:** `refine/checks/tested-ctor`: a `when` after `/= Nothing` (its
`Nothing` branch never runs), a `withDefault` after `== Nothing`'s `else`
(never used), and `a == b && a /= Nothing` before a `withDefault` of `b`
(can run: nothing is said of `b`).

**puritty:** 4 of the list's fallbacks never run with the checker alone
(`Main.handleOne`'s two menu branches, `SettingsWindow.rowsKey`,
`TmuxMode.dueAt`), and it made the rest of the round possible: a mode's
handler takes the mode's value from a caller that matched it under the
test (puritty §VC67).

## TO27 · A local function, and a fold's step: two limits, measured (survey, 2026-11-13)

Gilbert's #4 after round 10 (puritty §VC67): the two checker limits PR17
named. This section measures them and sets out the choices; it builds
nothing, since each is a decision about how much the checker infers.

**Measured** (`geng checks` on one program, `at : (k : Int where 0 <= k)
-> (r : Int where r == k + 1)`, every array at least long enough):

| form | report |
|---|---|
| `Array.get (at 1) a` | the default never used |
| `let next k = at k in Array.get (next 1) a` | `open viaLocal:22 at's k "0 <= k" does not hold, when k = -1`, and the default can run |
| the same `next` with `(k : Int where 0 <= k) -> (r : Int where r == k + 1)` written on it | the default never used |
| `Array.foldl (\x n -> step x n) 0 xs`, `step`'s `n` and result `0..100`, read at the result | `open viaFold:50 step's n "0 <= n && n <= 100" does not hold, when n = -1`, and the default can run |
| the same as a self-calling `loop` | the default never used; `loop`'s invariant inferred |

### TO27.1 · A local function with no signature

**What happens.** A `let`'s function is walked once, its parameters fresh,
like a top-level function's; a call of it is then a call of a function with
no promises. So a helper that forwards to a refined function is refused
inside (nothing is known of `k`) and gives nothing to its callers (nothing
is known of the result). PR17 met it in `Window.decode`'s `next k =
advance b at k`, and moved the calls to `advance`.

**Choices:**

- **A. Write the signature** (what works today). Clear, and the rule the
  guide can state: a local function the checker should see through has a
  signature, as a top-level one does. Costs the annotation, which Gren
  code seldom writes on a `let`'s functions.
- **B. Walk it at each call** (unfold it, as a measure is unfolded, TO14):
  a non-recursive local function with no signature, used only in
  saturated calls the checker sees, is walked with the call's arguments,
  so its goals are proved with what each call knows and its result is
  what its body answers. Sound under that condition; one used any other
  way (passed to `Array.map`, partly applied) stays as now. Costs a walk
  per call, and a goal inside it reported once per call (or merged).
- **C. Infer its contract** from its calls (the weakest precondition its
  body needs, the strongest result): more general, much more work, and
  its failures harder to explain.

**Recommendation:** B, with A as the documented way to state intent. It
matches how a reader reads a helper of three lines, and it is the
measure-unfolding the checker already does.

### TO27.2 · A fold's step

**What happens.** `Array.foldl f init xs` is a call of `foldl`, whose
callback is not refined; a lambda passed to it is walked with its
parameters fresh (D829), so nothing is known of the accumulator, and a
refined function called on it is refused. A self-calling local function
is a loop, whose parameters' invariant the checker infers (TO19.1), so
the same work written as a loop is proved. PR17: `Array.foldl sizePane`
became a loop for that reason.

**Choices:**

- **A. Write it as a loop** (what works today).
- **B. A fold is a loop to the checker:** `Array.foldl`, `foldr`,
  `indexedFoldl` and the like walk their step as a loop over an element
  nothing is known of, the accumulator's invariant inferred from `init`
  and the step as a loop's is. Built into the checker for `core`'s folds,
  by name, as the measures are.
- **C. Refinements over a type variable in `core`'s signatures** (an
  abstract refinement, `foldl : (a -> (b where p) -> (b where p)) -> (b
  where p) -> Array a -> (b where p)`): what Liquid Haskell does, and the
  general answer, but a new kind of refinement in the language and its
  syntax.

**Recommendation:** B. It reuses the loop inference already built and
proved, needs no syntax, and covers the folds `core` has; C is worth a
survey of its own if a package outside `core` wants the same.

**Not measured yet:** how many of puritty's 103 remaining fallbacks either
would remove. The two PR17 met were rewritten by hand at the time.

**Decided (Gilbert, 2026-11-14): Dnene56.** A local function with no
signature is walked at each saturated call (TO27.1 B); writing its
signature (A) is the guide's way to state intent. **Dnene57.** `core`'s
folds are loops to the checker (TO27.2 B); abstract refinements (C) wait
for a package outside `core` that needs them. Both are built without first
counting what they remove from puritty's 103; the count is taken after.

## TO28 · `core` contracts for round 10's leftovers (proposal, for review, 2026-11-13)

Gilbert asked to review these before any is built (#2). About two dozen of
puritty's 103 remaining fallbacks wait on `core` promising more. Each
below: what the function does today, the contract proposed, what it
settles in puritty (round 9's readers' notes, `docs/vt-core.md` §VC64),
and what is open.

**1. `String.split` is never empty** (18 sites: the first or last piece of
a split, in `Main`, `Platform`, `Chord`, `TmuxMode`, `Tmux.Syntax`,
`Tmux.Customize`, `Vt.Osc`). Today `split sep s` with a separator is at
least `[""]`, but `split "" ""` is `[]` (a codepoint each of nothing,
D209), which is why PR13 gave it no contract. Two ways:

- **1a. Say it as it is:** `split : (sep : String) -> (string : String) ->
  (r : Array String where 1 <= Array.length r || (String.count sep == 0 &&
  String.count string == 0))`. No behavior changes. It proves the 18 only
  where the checker knows the separator is not empty: a literal's count
  is known if the checker reads string literals' lengths, which needs
  checking (if not, that is a small checker change).
- **1b. Change `split "" ""` to `[""]`:** then `1 <= Array.length r`
  always, the simplest contract and nothing for a caller to prove. It is
  a behavior change from Gren, in a corner nobody relies on that we know
  of; `split "" s` would then mean "each codepoint, and one empty piece
  for an empty string", which reads oddly.

Recommendation: 1a, and the checker knowing a literal's length if it does
not.

**2. `Char.fromCode` says when it answers** (4 sites: `Tmux.Command`'s
printable ASCII twice, `TmuxMode.paneNumber`'s `0x61 + 0..24`,
`Vt.Dump.escapeReply`'s `0x21..0x7E`): `fromCode : (code : Int) -> (r :
Maybe Char where Maybe.isJust r == ((0 <= code && code <= 0xD7FF) ||
(0xE000 <= code && code <= 0x10FFFF)))`. Its body is those two tests
already, so the contract is proved as written. No open question.

**3. `Array.repeat` says its length** (no site in the list itself; it is
what a length rule on `Term.styleCache` needs, which would prove
`Sgr.withPen`'s two reads without changing them to `getProven` on a hot
path): `repeat : (n : Int) -> a -> (r : Array a where (n < 1 &&
Array.length r == 0) || (1 <= n && Array.length r == n))`. Its body goes
through the transient (`T.fill (T.new n) …`), whose own contracts may
need stating first.

**4. `String.toInt` on digits: no contract proposed.** 4 sites
(`Vt.Osc.digits`'s five digits, and `Ssh.Session.resolveOne`'s three
numbers `Config.checked` made). What makes it `Just` is the string's
characters, which a predicate cannot read. Better: each site keeps the
number it already parsed instead of its text (`Config.checked` can store
the `Int`; `digits` can parse once), a puritty change, not `core`'s.

Gates when built: `suites` (core's own suite and its counts), `refine`,
`oracle`, `run`, `core-golden` (a contract is in the Core), `wire`.

**Decided (Gilbert, 2026-11-14): Dnene58.** All four as recommended:
`String.split`'s contract as it is (1a), `split "" ""` unchanged, and the
checker taught a string literal's length if it does not know it;
`Char.fromCode`'s contract; `Array.repeat`'s length, with the transient's
contracts it needs; and no `String.toInt` contract, its four sites in
puritty keeping the number they parsed instead.

## TO29 · TO27 and TO28 built, and what they met (2026-11-14)

Built as Dnene56 to Dnene58 decided, with Dnene60 below, which they made
necessary. `packages/refine`'s `Check.geng`, `core`'s `String`, `Array` and
`Char`; three checks cases, `corpus/refine/checks/local-helper`,
`fold-step` and `core-contracts`, each with a case that must stay unproved.

### TO29.1 · What was built

- **A local function walked at each call** (Dnene56): a `let`'s function
  with no refined signature, every later use of it a call with all its
  arguments (`usesOf`; Gren has no shadowing, so a name is one function),
  and called at least once, is bound as `VInline`, and each call walks its
  body with the call's arguments among the names around its definition.
  One used otherwise is walked once, as before. A plain signature on it
  does not change this, since only refined signatures reach Core: TO27.1's
  "A" is a *refined* signature.
- **Its goals once, at the helper**: the body's goals are reported under
  the definition the helper is written in, and the goals of one place,
  about one thing, are merged into one whose outcome is the worst of
  theirs (`mergeRepeats`). Without that, puritty's report counted 219
  `meant` lines more than once (`TmuxMode.paneLine:2761` 28 times).
- **A fold is a loop** (Dnene57): `foldAsLoop` writes `core`'s
  `Array`, `String`, `Set` and `Dict` folds as the loop they are, for the
  existing loop inference to walk: each turn an element nothing is known
  of, and for an indexed fold a fresh index tested `0 <= i < length`, so
  no order of the elements is assumed. The loop's names have spaces in
  them, so none is the program's; the accumulator keeps the lambda's own
  name. What the step reports is the function's (`viaFold`, not
  `viaFold.foldl's step`).
- **What a loop's body asks is a candidate** for its invariant: before, the
  candidates were signs, lengths, orders and the body's own comparisons, so
  a step calling `step : … (n : Int where 0 <= n && n <= 100) …` never had
  `n <= 100` offered. Each part of each condition the body asks of a loop's
  values is now offered too (`asked`); pruning tries those first, so an
  invariant already inferred keeps its wording. One in `core` became
  stronger: `Bytes.continuations`' `start < count && taken <= count` is now
  `start + taken <= count`, what its body asks.
- **A loop's result**: when every way out of a loop's body answers one
  parameter unchanged (`answersParam`), what the invariant says of that
  parameter alone holds of the result. Every fold is such a loop; so is a
  hand-written `Nothing -> n`. TO27's measured "loop" had its invariant on
  a refined signature; without one, its result was unknown before this.
- **`core`'s contracts** (Dnene58): `String.split : (sep : String) ->
  String -> (r : Array String where 1 <= Array.length r || String.count sep
  == 0)` (TO28's 1a, but not its second clause, `String.count string == 0`:
  the empty separator's branch is a fold over the characters, and no
  invariant says its count of pieces is the string's), `splitHelp`'s `1 <=
  Array.length r`, `Char.fromCode`'s and `Array.repeat`'s as proposed, all
  proved from their bodies. The checker knows a string literal's count
  (and a top-level string's, `ConstSized`), and that equal strings, arrays
  or dictionaries have one size and two empty ones are equal (`str_eq`, and
  `==` on them), so `primEq sep ""` is `String.count sep == 0`.

### TO29.2 · Dnene60 · A goal's cone follows a tested sum back

**The defect, older than this work**: `if rest > 15 then … Bytes.get (at
+ 15) b` with `rest = Bytes.length b - at` was refused, `at + 15` "can
wrap" and the `get` "can run", while `if j < rest then … (at + j)` was
proved. The goal reads `at`; the test reads `rest`'s atom, a sum; a cone
follows a sum to its operands and never back (D830), so from `at` the test
was never reached. With `j`, the test also read `j`, which joined it. This
is TO6.1's first item and `open-items.md`'s `Builder.get` entry, left as "a
choice about the cone's size, not made here".

Walking a helper at each call makes it common: puritty's `Window.decode`
reads `byte 15` through `byte i = if i >= 0 && i < rest then … (at + i)`,
proved with a fresh `i` and refused with `15` (19 entries).

**Dnene60**: a sum or merged value that some fact in scope *tests* is
followed back from the atoms its definition reads, once one of them is
reached (`tested` in `gather`). A sum no fact tests is still never reached
from its operands, so D830's hash `h = i * 31 + 7` owes nothing. Dnene35's
lean try, without the facts that bring in sums the goal does not reach,
gathers without following back, since that would bring them in again.

**And the walk after a loop's inference starts clean**: a `let`'s loops
were walked a second time from the trial walk's state, its facts, sums and
the records it had assumed kept their invariants still in it. Following
back reached a trial sum made without the invariant (`loops`' `search`,
`hi - lo` refuted), and an assumed record whose fact was gone
(`TmuxMode.replied`, 28 refusals). It now starts from the state before the
trial, as a top-level loop's walk does, keeping only the counters, names
and measures. `loops`' `escapes.go` error lost a fact from the trial walk
that did not hold where it was shown.

### TO29.3 · Measured

The `refine` gate: 40 of 40, three cases new; `core` gains the three
contracts' goals, all proved, and the two folds' lines; `loops`,
`nested-aliases` move as said above.

puritty, `scripts/checks.sh` (VC67's figures before):

| | after round 10 (VC67) | now |
|---|---|---|
| checks hold | 2,003 | 2,051 |
| fallbacks never run | 58 | 77 |
| can run, on the list | 103 | 78 |
| meant | 990 | 992 |
| open | 0 | 0 |

Of the 25 gone, the contracts and the walked helpers took most. Getting to
0 open took changes in puritty (`docs/vt-core.md` VC68): a helper walked
with a sum asks that sum's range where the helper reads with it, so twelve
sums were asked their range for the first time (`byteAt (4 * g)`, `moved
(l.selected + 10)`, `get (k + 1)`), and each was bounded or written as a
difference. A fallback question that can run still owes the sums it reads
(`checks/fallbacks`' "the sum can wrap, and it feeds a read"): a wrapped
index reads the wrong element, so that stays.

## TO30 · A refined record alias as a nominal type: survey (2026-11-22)

`docs/review-2026-11-21.md` R4: an invariant is found by the exact text of
a record's type (Dnene22's shape), so a record built while its type still
has a type variable is never asked, and is assumed once the type is
instantiated: `read (mk [] 9)` with `mk : a -> b -> { stack : a, at : b }`
reads out of bounds, and so does a `let`-generalized literal and `core`'s
`Array.findFirst` answering `{ index : Int, value : a }`. The review gave two
fixes: match shapes up to type variables (structural, as Dnene22 is), or make
the invariant belong to the alias's name (nominal, TO18.3's option 2,
which Dnene23 passed over for scoping). Gilbert, 2026-11-22: "I think
Nominal is the correct choice, but yes do a survey, including the puritty
code, to see what the change would mean for us."

### TO30.1 · What nominal would mean

1. **An invariant holds of a value whose type names the alias**: a binder
   declared `Screen` (an argument, a `let`, a field of a record alias, a
   call's result whose signature says `Screen`), and one whose inferred
   type is `Screen` (a lambda's parameter given a `Screen`, a `let` of a
   named value, what a pattern binds out of a `Maybe Screen`). It is
   assumed there.
2. **An update of a named record is the record's alias**, and is asked the
   invariant where it is written, as today: `{ s | top = 0 }` of a `Screen`
   is a `Screen`.
3. **Where a value whose type does not name the alias enters a place that
   does** (an argument whose parameter is `Screen`, a result the signature
   says is `Screen`, a field of a record alias typed `Screen`, an annotated
   `let`), it is asked the invariant there. A record literal is asked where
   it enters its named place, which for almost every literal is where it is
   written.
4. **A record whose type does not name the alias is a record**: nothing is
   asked of it and nothing assumed.

What goes: matching by shape (`shapeKey`), Dnene22's refusal of two refined
aliases of one shape (two names are two types), Dnene23's scoping by package
and its boundary (TO18.4; a package that builds `{ start, end }` for its own
reasons builds a record, and the crossing of rule 3 is the only boundary),
and Dnene22's refusal of a generic update that writes an invariant's field
(`setAt n keys` answers a record; it is asked where it becomes a `Keys`).
R4's three faces become rule 3: `read (mk [] 9)` is asked at `read`'s
argument and refuted; the `let`-generalized literal at `flags k`; `findFirst`'s
record when it is given the name `Found`, and never assumed before.

### TO30.2 · How it was measured

A survey hook in the fork's `Compile.hs`, not committed to the fork
(`bench/nominal-survey/compile-hook.patch`): with
`GENG_NOMINAL_SURVEY` set, each module writes every refined record alias it
declares, every expression whose type is a closed record with the alias
name its node type carries, and every read of a local with the alias name
its **binder's** type carries (an annotated argument's from the annotation,
an unannotated one's, a lambda's and a `let`'s from the inferred type). A
read's own node type is not the measure: `k.at` asks for any record with an
`at` field, and Gren's unifier, meeting an alias and a structure, unifies
the alias's body with the structure and leaves the structure unnamed, so
the read of a `Keys` argument is an unnamed record at that node. What names
a value is its binder.

The checker's invariant goals are its report's `the invariant of` lines.
puritty at `ad491c9` (2026-11-21), copied, its app built as `geng make Main
--output=/dev/null` with a fresh cache.

### TO30.3 · Counted

**Aliases.** 19 record aliases with an invariant and one with element
refinements only (`Vt.Jpeg.Parsed`): `Main.Model`, `TmuxMode.State`,
`TmuxMode.Listing`, `Tmux.Layout.Pane`, `Vt.Term.Term`, `Screen`, `Back`,
`Keys`, `Placement`, `Vt.View.Band`, `Vt.Placed.Geo`, `Vt.Png.Header`,
`Vt.Inflate.Huffman`, five of `Vt.Jpeg`'s and `gren-toml`'s
`Toml.Ast.Document`. No two share a shape.

**Asked today**: 956 invariant goals, all proved: 923 at record updates and
33 at record literals. Under rule 2 every update of a named record is asked
where it is now. Of the literals, 16 have the alias as their node's type
(they are where a `Screen` is expected) and 17 do not; under rule 3 those
17 are asked where they enter their named place.

**Assumed today, read through a binder** (each read of a local whose type
is an invariant's shape):

| binder | names the alias | names an alias of it | names none |
|---|---:|---:|---:|
| an annotated argument | 5,299 | 291 | 0 |
| a `let` with no annotation | 750 | 20 | 372 |
| a lambda's parameter | 66 | 47 | 285 |
| an unannotated function's argument | 7 | 5 | 14 |
| **all** | **6,122** | **363** | **671** |

"An alias of it" is `type alias Term = Vt.State.Term` and the like, which
Dnene21 already makes the alias itself. So 91% of reads already carry the
name, every annotated argument does, and 671 (9%) would know nothing under
rule 4. By alias: `Main.Model` 189 of 1,747, `TmuxMode.State` 145 of 1,397,
`Tmux.Layout.Pane` 130 of 422, `Vt.Term.Term` 108 of 2,321, `Placement` 70
of 143; `Screen`, `Back`, `Keys`, `Geo`, `Header`, `Frame`, `Huffman`,
`Parsed` none.

**Why the 671 name nothing.**
- **A `let` bound to an update** (372): `cleared = { moded | copy = … }`,
  `t = { t0 | x = t0.x - amount }`, `grabbed = if … then { s | grab = … }
  else …`. Gren types an update structurally. Rule 2 names every one whose
  base is named, so these are named by the rule, not by code.
- **A lambda's parameter** (285): `Array.keepIf (\p -> p.z /= Nothing)
  panes`, `Task.andThen (\next -> handle next.remote ms rest next)`. The
  lambda is checked before the argument it is applied to; `p.z` makes `p`'s
  type a structure first, and when `Array Pane` arrives the alias cannot
  rename it. A Gren lambda takes no annotation, so the name has to come
  from the checker: a type variable unified with a structure and then with
  an alias whose body it matches takes the alias's name, or the element
  type of the container a callback is handed names its parameter. Either
  is a change to inference, small, and measured only once built.
- **An unannotated function's argument** (14): helpers in `let`s; an
  annotation names them.

### TO30.4 · What it would mean for puritty

- **Nothing to write for the 956 asks**: every one stays where it is, or
  moves from a literal to the place the literal enters, with the same
  values known.
- **The 671 unnamed reads** become 0 to 14 with rule 2 and the inference
  change, the 14 being helpers that take an annotation. Whether any of them
  needs its invariant (a goal proved today only because of it) is not
  known without the checker built: the survey counts reads, not the facts a
  proof used. A first build would run puritty's checks list and say.
- **What it removes**: the boundary refusals of TO18.4 (none in puritty
  today), the two-of-one-shape refusal (none), and any chance of a library's
  `{ start, end }` being held to puritty's alias (none today, but the class
  of TO18.2).

### TO30.5 · What it would cost the compiler

- **Core carries the name.** Core erases aliases (§RF3). Rule 1 needs a
  binder's type, a signature's, and a record alias's field types to say
  which alias they are: a record type in Core gains the alias it was
  written as (a field of `TRecord`, on the wire, absent where none), kept by
  lowering from annotations and inferred types, ignored by every pass and
  backend. A schema change, and `core-golden` moves where a type names an
  alias.
- **The checker** loses `shapeKey`, the scoping and the boundary, and gains
  rule 3's crossing, found by comparing an expression's type with its
  place's: one test where three mechanisms are now.
- **Inference**: names for a lambda's parameter (TO30.3), measured once
  built.
- **The corpus**: 22 `corpus/refine` cases hold 88 invariant goals; most
  stay, `package/boundary` and the cases written for Dnene22's refusals
  change their point, and R4's three faces become cases.
- **The guide**: `docs/user/refinements.md`'s record aliases section says
  an invariant holds of every record of its shape and is asked wherever one
  is built or updated, and that two aliases of one shape are refused; it
  would say every value of the type, and drop the refusal.

### TO30.6 · For Gilbert

1. **Nominal, as TO30.1's four rules**: supersedes Dnene22's shape matching
   and its two refusals, and Dnene23's scoping and boundary.
2. **A lambda's parameter**: name it by inference (TO30.3), or leave the
   285 unnamed and let rule 3 ask where they matter. Leaning: inference,
   since a Gren lambda cannot be annotated.
3. **Order of work**: Core carries the name and nothing reads it (one
   commit, every gate unmoved but `core-golden`); then the checker's
   rules, with puritty's checks list as the measurement TO30.4 could not
   make.

### Dnene67 · A refined record alias is a nominal type

Gilbert, 2026-11-22, on TO30.6: "I accept your leanings. Yes, let's do
this."

1. TO30.1's four rules: an invariant is assumed of a value whose type names
   its alias; an update of a named record is the record's alias and is
   asked there; a value whose type does not name the alias is asked where
   it enters a place that does; a record that names no alias is a record.
   This supersedes Dnene22's matching by shape and its two refusals, and
   Dnene23's scoping and boundary.
2. A lambda's parameter is named by inference (TO30.3), since a Gren
   lambda takes no annotation.
3. The order of work: Core carries the alias name with nothing reading it,
   then the checker's rules, measured against puritty's checks list.

## TO31 · Dnene67, step 1: Core carries the alias's name (plan, 2026-11-22)

**Where the name lives.** Core's types are hash-consed and compared by id
(`Core.AST.Type`), and the passes key on them: `Specialize`, `Mono` and
`FoldSpec` name a copy by its types. A name in the type would make a named
and an unnamed record two types to every pass, and copies would split. So
the name is carried only as far as the checker reads:

- `TRecord_` gains the alias it was written as, a closed record's only.
  `TRecord fields row` matches any record and builds an unnamed one, so no
  reader changes; `recordAlias` reads the name, and lowering alone builds a
  named record (`namedRecord`).
- Lowering names a record where the type checker's type for it is the
  alias: from an annotation, a node's or binder's inferred type, an alias's
  body, a field typed with an alias.
- The checker's stage, and the cache's `.grenc`, carry the names; the wire
  writes them as `TRecord.alias`, field 3, absent for none.
- `Core.Erase.aliases` maps every type in a module to its unnamed one, and
  `Generate` runs it before `Pass.run` and before any backend reads Core.
  The passes and the backends see the Core they see today.

**What holds it.** `core-golden`'s `passed/` and `mono/` goldens, the
`run` gate's output and every other gate are unmoved; the `accept/` and
`link/` goldens and the checker's stage move where a type names an alias,
and the `wire` gate's second codec reads field 3.

### TO31.1 · Built (2026-11-22)

| where | what |
|---|---|
| fork, `Core/AST.hs` | `TRecord_` holds the alias; `TRecord` matches any record and builds an unnamed one; `namedRecord`, `recordAlias`; an interned type knows whether a named record is in it (`typeHasAlias`) |
| fork, `Core/Lower/Type.hs`, `Type/Type.hs` | an alias whose body is a closed record lowers to that record named; an alias of an alias takes the inner one's name; node types are named the same way |
| fork, `Core/Erase.hs` | `eraseType`, each type once a run by its id, and `aliases` over a whole module |
| fork, `Generate.hs` | `passed` erases before `Pass.runAccounted`; `owing` compares an invariant's shape with a record write's erased type |
| fork, `Core/Wire`, `schema` | `TRecord.alias`, field 3, a qualified name; a named record's type-table key is an unnamed one's and then `1, alias` |
| fork, `Core/Pretty.hs` | a named record prints `{ … } as Main.Keys` |
| `core-wire`, `harness/wire.py` | the field, read and written, and the key |
| `c-backend`, `own` | the record types they build say `alias = Nothing`; `refine` only matches records, and is unchanged |

**What the gates found on the way.** `owing` compared a record write's type
with an invariant alias's body by identity: once the write was named and the
body was not, `wide-record`, `invariant-loops` and `alias-elements-alone`
were not walked at all, and their goals left the report (the oracle failed
on two of them). It compares erased types now. And `scaling`'s
`source/records`, updates of a 250-field record, allocated 10.8 times per
doubling in the passes, against a bound of 6: every update node's named
record was erased afresh. `eraseType` keeps what it erased by id, and the
series is in bounds.

**What moved.** The 35 `core-golden` `accept/` goldens and the dependency
Core's hashes, where a type names a record alias, each by `as <Alias>`; no
`passed/` or `mono/` golden, which is the Core every pass and backend reads.
puritty's checks report is the same 4,507 lines, built with the final
compiler. The wire's 345 modules are 10,009 bytes (0.27%) larger
(`harness/wire/SIZES.txt`): 8,499 of them under a type, since a named
record is a type-table entry of its own (`FieldType` 5,706, `TRecord`
913), and 1,510 elsewhere.

## TO32 · Dnene67, step 2: the checker's rules, and what they found (2026-11-22)

**Built first**, and changed by Dnene68 before it was committed (TO33 says
what stayed): the checker keys an invariant by the alias's name
(`aliasKey`) and knows, of each record, the alias it is (`assumed`, record
key to alias). A literal whose type names the alias is asked where it is
written; an update is its base's alias and asked there; a value entering a
place whose type names an alias (an argument, by the callee's declared type;
a result, through the result's tail; a `let`'s binder; a literal's field) is
asked unless known to be the alias's. A record merged from branches that are
all one alias's is that alias's. Package scoping, the boundary and both
Dnene22 refusals are gone.

Three changes in the fork made the names reach the checker:

- `Core.Lower.Type`'s collapse of a function's result took apart every
  alias there, a record's too, so `first : … -> Move` had an unnamed result.
  Only an alias for a function is taken apart now.
- Gren's unifier, meeting an alias and a structure, unifies the structure
  with the alias's real type and leaves the structure unnamed. A record
  meeting an alias of a closed record now becomes the alias (`namedRecord`
  in `Type/Unify.hs`), so a read's node, a pattern's payload and a lambda's
  parameter are the alias's: `Array.map (\x -> x.a) ts` over an `Array T`
  types `x` as `T` (TO30.3). A structure that is the alias's own real type
  is left alone (a variable cannot be its own alias: the first build of the
  front end ran out of memory on that), and a closed record kept as a chain,
  `{ a | { b } }`, after meeting an open one, is followed to its end.

95 of the 98 refine cases pass; `nested-aliases` and `record-aliases` move
as the rules say (the refusals gone; a literal given to a parameter written
as a plain record is a record).

**What it found.** `package/boundary`'s `width (Refined.spanOf 3)`, a
package's `{ start = 3, end = -1 }` given to `width : Span -> Int`, is asked
nothing, and proved. Gren's types are structural, so inference names the
package's record `Span` because it is used as one, and rule 1 assumes the
invariant of a value whose type names the alias. Naming by inference is
sound for asking and unsound for assuming, and the same leak has no
crossing to ask at when it goes through generic code or a container
(`Array.map Refined.spanOf ns` given where an `Array Span` is wanted).

### Dnene68 · A refined record alias is nominal in the type checker

Gilbert, 2026-11-22, choosing between this, assuming only where a value's
origin is known, and going back to shapes: "with these better error
messages, I agree. I choose this one." It revises Dnene67's rules 1, 3 and
4; rule 2 and the order of work stand.

1. **A refined record alias** (one with an invariant or element
   refinements) **unifies with a record literal's type, an update's, an open
   record's** (a field read, a record pattern, an annotation `{ r | f : t }`)
   **and a type variable, and not with a closed record type written out**:
   an annotation's, a library's signature's, a constructor's argument's.
   Every value of the alias is then one built or updated as the alias, and
   asked there, so the invariant is assumed of every value whose type names
   it. An alias with no refinement is structural, as in Gren.
2. **Where a closed record written out meets the alias**, the type checker
   reports it (`NOT A SPAN`): the alias's invariant, the function the record
   came from, and a hint by where that function is. One that can name the
   alias is told to say so in its type (`spanOf : Int -> Span`), so its
   record is asked where it is built; one that cannot (another package,
   `core`) is shown building the alias from the record, where the literal
   is asked.
3. **A function generic in a record's row** (`{ r | start : Int } -> { r |
   start : Int }`) can update a field the invariant reads and answer the
   alias's value unasked: its answer is asked where the call's type names
   the alias and the callee's declared result does not. A function generic
   in a type variable cannot make a value of it, so its answer (`Maybe.withDefault`'s)
   is assumed.
4. The R4 faces: `read (mk [] 9)` and `findFirst`'s record given as a
   `Found` are type errors; the `let`-generalized literal is measured once
   built.

## TO33 · Dnene68 built: nominal in the type checker (2026-11-22)

**Where a closed record came from** is kept at the end of its row
(`Type.Type.Closure`, on `EmptyRecord1` and `EmptyRecordN`): `Born` for a
record literal's, `Written` for a record type written out (an annotation, a
signature, an interface's type), and `Refined home name` for a nominal
alias's body. A nominal alias is one refined by an invariant or by its
fields' elements; the canonicalizer knows which (`Env.Alias`'s new flag)
and says so on the alias it names (`Can.AliasType`'s `Holey`/`Filled`
carry it, and interfaces with them), and `Type.Instantiate` and
`Type.Solve.srcTypeToVar` end the alias's body record in its name. Two
row ends meet as `meetClosures` says: a literal becomes what it meets, two
written records are one, and a written record and a nominal alias, or two
nominal aliases, are a mismatch. Since the row end is a variable of its
own, the mark survives every row unification: a field read's record, a
pattern's payload, a lambda's parameter and an update's record are the
alias's when their row ends in it. A literal's row end is shared by every
use of a generalized definition (Gren never generalizes an empty record), so
a literal that is the alias's anywhere is the alias's where it is written.

**Core** names a record by its row end (`recordOf`, `emptyRecordOf`), and
an inferred type in an interface keeps the name (`termToCanType` wraps
the record in its alias). The unifier change of TO32 (`namedRecord`) is
gone: row ends do what it did, and soundly.

**The error.** Where the two sides of a mismatch differ only in a nominal
alias, `Reporting.Error.Type` reports `REFINED TYPE NEEDED` (a fixed title,
Gilbert's choice over one naming the alias): what was wanted, the record
given and where it came from, the alias's invariant as written, and a hint
by where the record came from. `Compile` hands the reporter each nominal
alias the module sees, with its invariant (`Nominals`), and the module's
own definitions; a call of one of those is told to say the alias in its
type, anything else is shown the literal that builds one.

**The checker** asks a literal whose type is the alias, and an update of
the alias's value, where they are written, and assumes the invariant of
every value whose type is the alias. The crossings of TO32 (an argument,
a result, a `let`'s binder, a literal's field) went: every value of the
alias was built as one and asked there, so asking again at a crossing only
asked what the checker had lost track of (puritty's `Vt.Kitty`, 1471, was
refuted that way). A function generic in its result's row is the one
crossing left (`rowResults`): where a call of one has the alias's type,
what it answers is asked, not assumed (Dnene68 rule 3;
`corpus/refine/nested-aliases`' `pastTheEnd`, refuted).

**What moved.**

| where | what |
|---|---|
| `corpus/reject` | `refined-alias-from-written-record`, the hint to say `Span` in `spanOf`'s type; `refined-alias-from-core-record`, `findFirst`'s record given as a `Found` (R4's third face), the hint to build one |
| `corpus/refine` | `nominal-literals`: R4's first face, `mk` with no signature, is asked at its literal and refused, since its `stack` and `at` are type variables there, with the fix in the reason (`genericLiteral`: "Give `mk` a type that answers a `Keys`"); the second, a `let`'s literal, is asked where it is written and proved; so is a lambda's handed through `Array.map` |
| `core-golden` | 20 `accept/` goldens and 14 dependency hashes, each by `as <Alias>` on a result: `Core.Lower.Type`'s collapse no longer takes a record alias apart (TO32) |
| `harness/oracle.py` | a package case the type checker refuses asks nothing, and is passed with that said (`package/boundary`) |
| `harness/wire/SIZES.txt` | 1,213 bytes smaller over 345 modules (3,709,162 to 3,707,949): a record named by its row end in one place is the same type-table entry where it was two |
| `corpus/refine/package/boundary` | the package's `spanOf` and `maybeSpan` records given as `Span`s are type errors, where Dnene23 asked one and refused the other |
| `corpus/refine/nested-aliases` | `Twin` is a type of its own, not refused; `setAt`'s update is not refused, and its answer given as a `Keys` is asked at the call |
| `corpus/refine/record-aliases` | a literal given to `deep`, whose parameter is a record written out, is a record, and asked nothing (`deep`'s own predicate is) |
| 17 cases' `errors.txt` | "so a record of its shape built or updated here must" is "so one made here must" |
| `docs/user/refinements.md` | the record alias section: a type of its own, the error, row-generic functions |

**puritty** type-checks unchanged: no `REFINED TYPE NEEDED` in its 47
modules and their dependencies. Its checks report is 4,515 lines against
4,507, the 8 new all proved or inferred and none gone: updates in `let`
helpers whose record is now known to be the alias (`TmuxMode`'s `State` in
`listKey`, `menuKey`, `treeKey`, `viKey`; `Main.Model` in `sshAsked`), and
a literal built as `Vt.Jpeg.Info`.

All 18 gates pass (`fmt-fuzz` not run: no syntax changed), and the fork's
464 tests.
