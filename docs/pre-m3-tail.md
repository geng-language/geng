# Pre-M3: mutual tail recursion, surveyed

`open-items.md`'s "Pre-M3 gate" holds one question, tabled by Gilbert on
2026-09-21 to be decided before the native backend's work begins: **mutual tail
recursion has no depth guarantee on JavaScript**, and the cheaper candidate
named there — a Core pass that turns a local group whose calls between members
are all tail calls into one self-recursive function over a member index, so that
`Core.Pass.TailCall` makes it a loop on every backend — was to be decided "with
a survey: how often the shape occurs in the corpus, `core` and the suites, and
what the rewrite costs per backend". This is that survey, 2026-09-26, at
geng-lang e405528 and compiler 3ce40013.

What it built, all in `bench/deep-tail-recursion/`:

- **the bench, ported** (e405528): the last `bench/` project on a `gren.json`,
  now two `geng.toml`s over one `src/`, built for node with the passes and
  without and for the BEAM, and holding six shapes of recursion beside its own
  two programs (§MT1);
- **`census.py`**, which dumps the wire Core of every corpus accept case, every
  suite program and the compiler's front end, and classifies every recursive
  group in it (§MT2);
- **`Cost.geng` and `cost.sh`**, each shape as written and as the rewrite would
  leave it, timed on both backends (§MT3).

## MT1 · How deep each shape goes

`./run.sh`, each shape at 1,000, 5,000, 10,000, 100,000, a million and ten
million, the deepest each build finished (the README has the table with the
bench's own programs):

| shape | node | node, no passes | BEAM |
|---|---|---|---|
| a local function calling itself in tail position | 10,000,000 | 1,000 | 10,000,000 |
| a local pair, one argument, calls between them in tail position | 5,000 | 5,000 | 10,000,000 |
| a local pair, two arguments, an accumulator and a capture | 1,000 | 1,000 | 10,000,000 |
| three local functions in a cycle, two arguments, all tail | 1,000 | 1,000 | 10,000,000 |
| a top-level pair, one argument, all tail | 5,000 | 5,000 | 10,000,000 |
| a local pair whose calls are not in tail position | 5,000 | 5,000 | 10,000,000 |

- **Node makes a loop of self-recursion only**, and only with the passes. Every
  mutual shape stops at the same depth with the passes as without them.
- **A member of two arguments halves the depth**: a call between two such
  members is `A2(down, …)`, which calls `down.a2`, two frames for one call.
- **The BEAM is unbounded in all six**, the non-tail pair included, which grows
  the heap where JavaScript has a fixed stack. D397 emits a local group as one
  `fun` over a member index, and a top-level group is module functions.

## MT2 · How often the shape occurs

`./census.py dump` then `./census.py report [-v] [--passed]`. A *group* is a
strongly connected set of more than one function: members of one `letrec` (split
into its strongly connected parts, since the specializer puts every copy of a
constrained local into the one `letrec`), or definitions of one module. Every
reference from a member to a member is **tail** (saturated, in tail position of
the member's body, which runs through `let`, `letrec`, case alternatives and
both halves of a join, as `TailCall`'s own definition does), **nontail**
(saturated, anywhere else), **partial**, or a **value**. A group is *all-tail*
when every reference is tail. That is exactly what the candidate reaches.

**679 distinct modules**: 289 of the corpus's own, 146 of the suites' own, 24 of
the compiler's own, and 220 of 21 packages, `core`'s 50 among them. A package
module is counted once, however many builds hold it. A suite that compiles its
package's source as its own counts it again as the suite's: `gren-toml`'s seven
top-level groups are among the suites' fifteen.

| | local groups | all-tail | top-level groups | all-tail |
|---|---|---|---|---|
| before the passes | 11 | 7 | 62 | 1 |
| after the passes | 12 | 8 | 63 | 1 |

The compiler's own groups of an instance and its methods (82 before the passes,
3 after) are not counted: they refer to each other as values and are not
recursion anyone wrote. After the passes one more local group appears because
the specializer copies `constrainedGroup` once per type, and nothing is
polymorphic any more.

**Where the all-tail local groups are.** Four of the seven are
`corpus/accept/let-rec-groups`, which exists to test the shape. The other three:

| group | members | signatures | how deep it goes |
|---|---|---|---|
| `gren-argparse` `Argparse.Parser.parseRawTokens` | 4, arities 3, 3, 3, 2 | differ | one level a command-line token |
| `compiler-node` `Cli.Parser.parseRawTokens` (the same code) | 3, arities 3, 3, 2 | differ | one level a command-line token |
| `gren-unit-node` `Test.Runner.UnitNode.Glob.go` | 2, arity 1 | the same | one level a character of a test name, and a backtrack |

**The one all-tail top-level group** is `gren-bignum`'s `shiftLeftBy` and
`shiftRightBy`, each calling the other once for a negative count: depth 1.

**Every other group has calls that are not tail calls**, and they are the
recursion real code is made of: the parsers of `compiler-common` and
`gren-toml`, the formatter's renderers (one group of 44 members), the BEAM
backend's emitter, `core-wire`'s codecs, `Dict.removeHelp`. They recurse over a
tree and go as deep as the tree does. No tail-call rewrite reaches them, on any
backend; D331 already says their depth is a resource limit.

So **nothing in the corpus, the suites, `core`, the packages or the compiler goes
deep through a mutual tail call today.** The shape's natural use is a state
machine, which `parseRawTokens` is. Over command-line tokens it is shallow, but
the same code written over the characters of a string would pass JavaScript's
5,000 on the first long input. That is the program the gate protects, and it
has two things the census shows: members of different arities, and a capture of
the enclosing function's arguments.

## MT3 · What the rewrite costs

`Cost.geng` writes each shape as it is and as the rewrite would leave it, by
hand: one local `group` over a member index, whose calls to itself `TailCall`
makes a `while (true)` (the emitted JavaScript was read to confirm it), and the
member names as wrappers that call it. Each runs a thousand deep, a million
times, so a thousand million calls between members; the median and range of six
runs of `./cost.sh`, in seconds:

| | node | BEAM |
|---|---|---|
| pair, one argument, as written | 2.04 (2.03–2.07) | 3.20 (3.13–3.35) |
| pair, over an index | **0.62** (0.61–0.63) | **1.89** (1.88–1.90) |
| pair, two arguments, as written | 7.66 (6.56–9.13) | 26.31 (25.64–27.48) |
| pair, two arguments, over an index | **0.71** (0.71–0.72) | **2.58** (2.57–2.62) |
| pair, two arguments, over a sum type | 3.92 (3.91–3.93) | 4.79 (4.74–4.93) |

- **The rewrite is not a cost, it is faster on both backends**: 3.3× and 10.8×
  on node, 1.7× and 10.2× on the BEAM. On node a loop replaces a call per step,
  and `A2`'s two frames with it.
- **The BEAM's two-argument group is slow because of D397's own shape.** A
  member takes one argument at the head of the group's `fun` (§BM28.2: "every
  member takes exactly one argument at the head and two arguments are enough for
  any group"), so a member of two arguments returns a closure over the first
  and applies it to the second: a closure built on every call between members,
  26.31 s against 2.58. That is a finding about D397 whether or not the pass is
  built, and it is not in the register yet.
- **Members of different signatures need a sum type.** Core is typed, so one
  function over a member index can take only one list of parameter types. A
  group whose members take different ones (both `parseRawTokens`) needs a data
  type of one constructor per member, carrying that member's arguments, with a
  constructor built on every call. The table's sum-type row is the upper bound:
  written in source, a Gren constructor takes one argument, so it builds a
  record and a constructor, two allocations, where Core's `ECtor` holds the
  fields itself and the pass would build one. Even so it is faster than the
  group as written, on both backends.
- **The results agree**: a tail call from one member to another makes their
  result types one, so only the parameters can differ.

## MT4 · What the pass would be

A Core pass between `Inline` and `TailCall` (`Core/Pass.hs` runs specialize,
inline, then `TailCall` and `Case`), so that it sees groups after the specializer
has erased every type and witness abstraction and split constrained copies, and
hands `TailCall` a self-recursive function:

1. Split each `ELetRec` into its strongly connected parts.
2. Take a part of two or more members when every reference between members is a
   saturated tail call. A member named as a value, or called with fewer
   arguments or anywhere else, leaves the part as it is.
3. Members of one signature: one `group` of a member index and those
   parameters, a case over the index whose alternatives are the members' bodies
   with each call to a member rewritten to a call to `group`. Members of
   different signatures: a data type of a constructor per member, and `group`
   of one argument, a case over it.
4. Each member the `let`'s body names becomes a wrapper that calls `group`; one
   named nowhere outside the group is not written at all.

`TailCall` then makes `group` a loop, on every backend, C included. What it adds
is about `TailCall`'s size (177 lines), plus a generated data declaration for
the second form, which Core has no precedent for inside a module's own
definitions: every data declaration today is one the source wrote.

**What it does not reach**, and what the census says of each:

- **top-level groups**: one all-tail group in 679 modules, depth 1. The pass
  could take them too, as a module-level `group` and the members as wrappers,
  but nothing asks.
- **recursion that is not a tail call**: every deep recursion real code has.
  D331's resource limit, on every backend but the BEAM.
- **general tail calls**, a call to a function value in tail position, which
  D14's trampoline takes on native and which no Core rewrite can see.

**For M3.** `warts.md` N4 says native mutual tail calls need D14's trampoline.
With the pass, a local group reaches C as a loop and never touches the
trampoline. Top-level groups and general tail calls still do, so D14 stays, and
so does its use as a preemption point (`concurrency-native.md` §N1).

## MT4.1 · Questions for Gilbert — *answered 2026-09-26, §MT5*

1. **Build the pass, for both forms?** The census says no program today needs
   it for depth. The case for it is that the shape is how a state machine is
   written, that it becomes unbounded everywhere at once, and that it makes the
   code faster on both backends rather than slower. The case against is a
   generated data type for the second form, for a shape found three times in
   679 modules. *Recommendation: build it for both forms.* The one-signature
   form alone would miss `parseRawTokens`, which is the realistic program. A
   corpus case would hold it: `let-rec-groups`' pairs at a million deep on every
   target, and a state machine of different arities over a long string.
2. **D397's closure per call on the BEAM.** With the pass, the groups it
   reaches no longer reach D397's dispatch. A group the pass leaves (a member
   used as a value, a non-tail call) still builds a closure per call between
   members of more than one argument. D397's dispatch could take every argument
   of the widest member instead of one, since Erlang is untyped. *Recommendation:
   register it and fix it when a program shows it*, since the only groups left
   to it have a non-tail call, whose own cost is the frame.
3. **A floor for D331.** Whatever is decided, the corpus holds a floor for each
   resource. Today `let-rec-groups` goes to depth 999 because JavaScript allows
   it. *With the pass the floor for a local all-tail group can be "unbounded",
   held at a million; without it, 999 is the floor and should be written down as
   such.*

## MT5 · D479–D481: the pass, built

Gilbert took all three recommendations on 2026-09-26.

**D479 · A local group whose calls to one another are all saturated tail
calls becomes one self-recursive function, in `Core.Pass.Mutual`, which runs
after `Inline` and before `Case` builds its constructor table. Members of one
signature become a function of a member index and those parameters. Members of
different parameters become a function of a data type the pass declares in the
module, `$G` and a number, with a constructor per member carrying its
arguments.** `TailCall` then makes the function a loop, on every backend. It is
§MT4's design, with two things learned in building it:

- **A letrec is split into its strongly connected parts before anything else,
  and bound part around part**, dependencies outermost. A letrec with no group
  the pass takes is left exactly as it was, so no Core changes but a group's.
- **The data type has a parameter for every type variable the members'
  parameters mention**, since a local group can take the enclosing function's
  `a`: no `ETyLam` is ever emitted (`harness/run.py`'s `geng-hs-spec`), so the
  variable is still in the binders' types after specialization. `words`' `$G4`
  in the new case has a parameter `number1` it should not have: the frontend
  records `inWord` as `forall number1 number2. (Int, Int, number1, number2 ->
  Int)` before any pass runs, where its body resolves `max` at `Int` and stock's
  checker refuses a `Float` there, and the specializer's copy `inWord$s0`
  carries the variable no witness names. *This said at first that the
  specializer left it; it is the frontend's recorded type, registered in
  `open-items.md`'s pre-M3 gate and traced in §MT6.* Both backends erase types,
  so it is harmless to them.

`GENG_CORE_PASSES` names it `mutual`, on by default. The C spike's
`mutual-recursion` program is a top-level pair, which the pass does not take,
so it stays D14's trampoline's test; `harness/spike.py` names its own passes
(`specialize,case,tailcall`) and does not run this one either.

**D480 · D397's closure per call between members of more than one argument
on the BEAM is registered, to be fixed when a program shows it** (§MT3: 26.31 s
against 2.58). The groups D479 takes no longer reach D397's dispatch. The ones
it leaves each have a call that is not a tail call, or a member used as a value,
and pay for the frame or the closure anyway.

**D481 · D331's floor for a local group whose calls to one another are all
tail calls is a million deep on every target**, held by
`corpus/accept/mutual-tail-deep`: two groups of each form, one of them over
the enclosing function's type variable and used at two types, and one with a
helper in the same `let`, each a million deep. `geng-hs-nopasses` and
`geng-hs-spec` overflow, as they do on `eq-deep-chain`, and a `divergence.txt`
records it as never resolved by what those targets are. The case requires a new
feature, `mutual-tail-loops`, which only the fork's targets have.

**Found while writing the case**: two unannotated local functions that call
each other fix the enclosing function's type variable, so `pick : a -> a ->
Int -> a` was refused at `String`. Stock Gren does it too, and it is open in
Elm as elm/compiler#1766. It is written up as
`upstream/compiler-mutual-let-fixes-type-variable.md`, filed by Gilbert as
compiler#389, with the
reproduction in `~/prj/gren-bug-reports/2026-09-26-mutual-let-generalization`.
The case annotates one member, which is the workaround.

### MT5.1 · What it measured

`bench/deep-tail-recursion/run.sh` on node with the passes: `LocalPair`,
`LocalAcc` and `LocalThree` each run ten million deep, where they stopped at
5,000, 1,000 and 1,000 (§MT1), and print what the BEAM prints. `TopPair` and
`NonTail` stop where they did, as §MT4 says they must.

**Gates 10/10.** `run` is 1,680 case-runs, 1,466 pass, 37 diverge and 177 skip:
the new case passes on the five fork targets, diverges on the two "without"
targets and is skipped on stock. `core-golden` moved on `let-rec-groups`,
whose `parity`, `captured`, `constrainedGroup` and `nested` pairs are now
functions over an index, and `fmt`'s Core comparison with it; both were updated
and rerun. The goldens for `mutual-tail-deep` are new. The fork's Haskell suite
has `Core.PassMutualSpec`, eight examples, and is 412 in all.

## MT6 · D482: a recursive `let` group, generalized as one

§MT5's `$G4 number1` was the first sign of a defect in the type checker's
constraints, and `compiler#389`, found the same afternoon, is the same defect.

### MT6.1 · What was recorded

Four `let` groups, each in a function `Int -> Int`, with the binder types the
frontend records for Core read back from the wire dump:

| group | recorded |
|---|---|
| one member, `b k best len`, `max best len` | `b : forall number3. (Int, number3, number3 -> number3)`, right |
| two members, `a k best` and `b k best len`, `best + len` | `a : (Int, Int -> Int)`, `b : (Int, Int, number2 -> Int)`: `len` a free `number2` beside the `Int` it is added to |
| the same with `max best len`, the body calling `b` | every parameter `Int`, one group monomorphic that should be general |
| two members, not recursive | right |

Stock's checker is sound on the same program: it accepts `b 0 0 2.5`, which
runs the group at `Float`, and it refuses `inWord` at a `Float` where the
group's `inSpace` fixes `Int`. So the checker's answer is one variable shared by
the group, and only what Core records split it.

### MT6.2 · The cause

`Type.Constrain.Expression.recDefsHelp` builds a group of unannotated members.
For each member it called `argsHelp args (Pattern.State Map.empty flexVars [])`,
seeding the member's *pattern* state with the variables of the members before
it, and then set the group's variables to `newFlexVars`, the current member's
alone. So the group's `CLet` introduced only the last member's argument and
result variables, and each other member's were introduced in the next member's
pattern `CLet`. A variable is ranked at the `CLet` that introduces it and
generalized when that `CLet` closes, if nothing outside pinned it, so a member's
variables were generalized inside a sibling's definition, before the rest of
the group and the `let` body had used them. `defaultStuck` closes a numeric
variable left at a rank and skips a generalized one, which would account for
the split §MT6.1 records, some parameters `Int` and one `number2`. Elm's `recDefsHelp` is the same code (fetched from
`elm/compiler` 2026-09-26), which is why elm#1766 has the same symptom and the
same workaround.

This is established by the fix rather than by stepping through the solver: the
one change below makes every recorded type in §MT6.1 agree with the body, and
makes `compiler#389`'s program compile.

**D482 · Every unannotated member's argument and result variables are
introduced in the group's own `CLet`**: `argsHelp args Pattern.emptyState`,
and the group's variables accumulate, `newFlexVars ++ flexVars`. A member's own
pattern `CLet` introduces only its pattern's variables. This is ordinary
Hindley–Milner for a recursive group: monomorphic inside the group, generalized
once at its end.

After it, §MT6.1's two-member groups are `forall number2. (Int, number2 ->
number2)` and `(Int, number2, number2 -> number2)`, one variable with the same
constraints on each member; `mutual-tail-deep`'s `words` records `Int`
throughout and its `$G4` has no parameter; and `pick` compiles unannotated at
`String` and at `Int`.

`corpus/accept/let-rec-generalize` holds it: `pick` unannotated at two types, a
numeric pair and a three-member cycle each used at `Int` and at `Float`. It
requires a new feature, `let-rec-generalizes`, which only the fork's targets
have, since stock refuses `pick` at `String`. `mutual-tail-deep`'s `pick` lost
the annotation it carried as a workaround.

**Gates 10/10.** `run` is 1,688 case-runs, 1,473 pass, 37 diverge and 178 skip:
`let-rec-generalize` passes on the seven fork targets and is skipped on stock.
`core-golden` and `fmt`'s Core comparison moved on two items, both expected:
`let-rec-groups`' `asValues` pair and `probe/let-order`'s pair were recorded
monomorphic at `Int` and are now generalized over `Eq` and `Num`, as their own
code says, with the witnesses passed; after the passes the only change is that
the specializer's copies are named `isEven$s0` and `isOdd$s0`. Both were
updated and the two gates rerun. The fork's Haskell suite is 412, unchanged:
its type-checker specs are about classes and resolution, and the corpus case is
what holds D482.

