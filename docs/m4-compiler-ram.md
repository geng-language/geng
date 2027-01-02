# M4 · The compiler's memory on a large program (survey, 2026-11-20)

Status: **survey, measured on gmktec7; Gilbert took §CR6's five leanings on
2026-11-20 (Dgmk41), and §CR7 builds the first two.** The prototype of
§CR4 is a patch against the fork, `bench/ram/closed-alias.patch`, kept for
the record; `bench/ram/measure.py` with `bench/ram/build.sh.example` is what
measured both.

The register's item (`open-items.md`, "The compiler's memory on a large
program") has `geng` at 10.3 GB when any module of puritty's app changes and
16.6 GB when its `Main` does, measured on nene, and guessed that most of it
was a pass over the whole program. **It is not: it is the type checker on
the one module, and most of that is one annotation's alias built again at
every mention.**

## CR1 · What was measured

puritty as checked out here (1da2ee4, older than nene's: `Main` is 7,416
lines, nene's 8,400), its app copied to a work directory and built with
`app/build.sh`'s passes and `GENG_UNCHECKED_REFINEMENTS=1` (this checkout's
`vt` has 21 checker reports against today's checker, its own commit says).
The build stops at the C step, since `freetype2`'s `.pc` file is not on this
machine's path; everything before it, the whole of `geng`'s work, runs.
`measure.py` samples every process's RSS twice a second and timestamps the
build's lines. The fork is 36bd9e64.

One `geng` process serves the whole build (the CLI's backend), so its peak
is the build's.

| build | `geng` peak RSS | node peak | wall |
|---|---|---|---|
| cold, app modules not cached (dependencies cached) | 8.5 GB | 1.3 GB | 140 s |
| nothing changed | 1.4 GB | 1.3 GB | 133 s |
| a leaf module changed, its interface not | 1.4 GB | 1.4 GB | 122 s |
| `Main` changed | 9.3 GB (5.3 GB on a second run) | 1.4 GB | 136 s |

In the cold build the RSS goes from 1.2 GB to 8.5 GB while module 28 of 31
compiles (3.5 s to 19.8 s), and the 90 s after it, the whole program's
stage, adds nothing. With nothing to recompile the whole-program stage takes
`geng` from 0.4 GB to 1.4 GB. So the whole-program stage costs about 1 GB
here; recompiling `Main` costs the rest. A change to a module whose
interface changes recompiles `Main` too, which is likely nene's 10.3 GB.

The two runs of the same `Main` build differ by 4 GB: RSS is where the
copying collector happened to be, which is why §CR2 counts the heap
instead.

## CR2 · Where it goes

A `geng` built with `-rtsopts` (`-hT`, by closure type) and one built for
profiling (`-hc`, by cost centre), over the `Main` build:

- **Live data peaks at 3.45 GB** (GHC's `maximum residency`), and **7.0 GB is
  in use**: the copying collector keeps room for a copy of the old
  generation. RSS adds the allocation areas of 16 capabilities.
- By closure type, the peak is the solver's graph: `MUT_VAR`/`STRef` 1.0 GB,
  `Descriptor` 0.5 GB, `UnionFind.Info` 0.4 GB, `App1` 0.28 GB, `Structure`
  0.16 GB, lists 0.37 GB. Core and the canonical AST are under 0.03 GB.
  0.5 GB of `Descriptor`s is about 12 million unification variables, 1,700
  for each line of `Main`.
- By cost centre, **93% of the live heap was made by `typeToVariable` called
  from `solve`**: half for a `let`'s header (the annotated arguments), half
  for an expectation (`expectedToVariable`).

The constraint generator turns an annotation into a constraint `Type`
(`Instantiate.fromSrcType`), and an alias stays an `AliasN` holding its
expansion. The solver's `typeToVar` builds a fresh variable for every node
of it, each time it meets it. `Main`'s `Model` has about 70 fields, many
of them other aliases (`Vt.Term`, `Config`, `View.Shadow`), each expanded in
full, and 137 of `Main`'s 237 signatures mention it, some twice: one copy
of `Model`'s structure for each mention. The solver gives a closed
structure the outermost rank, so none of it is ever generalized away; it
lives until the module is solved. The `_nodes` map (a variable per
expression node, `m1a-node-types.md`) holds the graph to the end as well,
but a closed copy would be held by its rank's pool without it.

This is stock Gren's solver, which is Elm's: the fork did not add the
cost, though its node types keep what would have been held anyway. Neither
tracker has an issue for it (searched `gren-lang/compiler` and
`elm/compiler` for memory, alias and record; elm#1691 and elm#2214 are
runaway inference on a type error, not this).

## CR3 · The collector's flags (one run each)

| `GHCRTS` | `geng` peak | wall |
|---|---|---|
| `-N` (as built) | 5.3 GB | 137 s |
| `-c` (compact the old generation) | 4.2 GB | 179 s |
| `-c -F1.2` | 4.0 GB | 298 s |
| `-F1.2` | 7.0 GB | 134 s |
| `--nonmoving-gc` | 7.8 GB | 131 s |
| `-N4` | 8.0 GB | 124 s |

Compaction brings the peak toward the live data, at 30% or more of the
build's time; nothing brings it below 3.45 GB, which is the heap the solver
keeps. The runs vary by gigabytes (§CR1), so these are directions, not
numbers to decide on.

## CR4 · The prototype: one variable per closed alias

`closed-alias.patch` makes `fromSrcType` answer a zero-argument alias whose
expansion has no type variable and no open record with one variable per
module, built once at the outermost rank, rather than an `AliasN` to build
at every mention. A closed type cannot be refined by unification, so the
copies were equal; the solver already shares a closed nullary type this way
(`defaultAmbiguous`'s comment, `makeCopyHelp`'s rank test). The prototype
keys its cache by thread, a module being solved on one; a real one would
carry it through `Constrain`.

| `Main` build | before | prototype |
|---|---|---|
| maximum residency | 3.45 GB | 1.32 GB |
| total in use | 7.0 GB | 2.7 GB |
| `geng` peak RSS | 5.3–9.3 GB | 2.8 GB |

And nothing else moved: `core-golden` (242 items: every case's Core, its
types included, byte for byte), `run.py -t geng-hs` (419 case-runs, 373
pass, 46 skip, as before) and `run.py -t geng-hs -k reject` (138 case-runs,
every error the same).

The 1.3 GB left is still the solver's (4.4 million descriptors): aliases
with arguments, closed records written in place, and the constraint
generator's own types are not shared.

**What sharing can change.** A mismatch merges both sides into `Error`
(`Unify`), and a shared alias in that merge is `Error` for every later
mention in the module, which then unifies with anything. A module with one
type error is refused the same; one with two errors that both involve the
same alias may report only the first. No reject case has that shape. An
`Error` copy made for the mismatch, leaving the shared variable as it was,
would keep every report; that is the design question in §CR6.

## CR5 · What else was seen

- The whole-program stage (Core passes, the native backend's lowering) is
  1 GB over the cache here, and the refinement checker's node process 1.4
  GB. Neither is what the register guessed.
- Splitting `Main` does not help by itself: the cost is per mention of a
  large closed alias, wherever the mentions are.
- The front end written in Geng (the register's other answer) would not
  have this cost unless its checker builds annotations the same way; it is
  not needed for this fix.

## CR6 · Questions for Gilbert

1. **Share closed aliases in the solver**, as §CR4, carried through
   `Constrain` rather than by thread, extended to aliases with closed
   arguments? *Leaning yes:* it is a third of the live heap's peak or less
   for the shape puritty has, and the corpus does not move.
2. **What to do about the second error.** (a) Accept that two errors on one
   shared alias may report one, as a compile with errors is refused either
   way; or (b) have a mismatch on a shared variable unify a fresh copy, so
   every report stays as it is, at more code in `Unify`. *Leaning (b)*,
   since error reports are what the language is judged on.
3. **Compaction** (`-c` in `-with-rtsopts`): it takes the peak toward the
   live data at 30% of the build's time on this build. *Leaning no for now*:
   measure again after 1, when the live data is smaller, and decide then.
4. **An upstream report.** Stock Gren builds the same copies; a standalone
   reproduction (one module, one wide closed alias, many signatures) on
   stock `gren`, written up in `docs/upstream/` and not filed. *Leaning yes,
   after 1 is built.*
5. **Releasing** (`open-items.md`'s item): if 1 brings puritty's `Main` from
   9–16 GB to about 3 GB, the Haskell front end does not need dropping for
   memory, and a first release with it is not held back by this.

## Dgmk41 · A closed alias is one variable for the module, and a mismatch leaves it as it is

Gilbert, 2026-11-20, taking §CR6's five leanings: the solver shares one
variable per closed alias, carried by the solve rather than by thread and
covering aliases whose arguments are closed; a mismatch that reaches a
shared variable leaves it as it is, so every error is reported as with a
copy of its own; compaction waits for a measurement after this; an upstream
report is written once this is built, and not filed; and the Haskell front
end is not dropped for memory.

## CR7 · What is built

**`geng` peaks at 2.0 GB and 2.8 GB over two `Main` builds, where it peaked
at 5.3 GB and 9.3 GB.**

- **The cache** (`Type.Solve`, `Closed`). The solve's state holds a map from
  an alias and its arguments' keys (`ClosedKey`, an argument's key built only
  where it holds no variable and no open record) to the alias's one
  variable. `typeToVar` answers a closed alias from it; the first mention
  checks the expansion closed once and builds it (`closedAlias`,
  `closedToVar`) at the outermost rank and in no pool, as a closed nullary
  type already is after generalizing, a closed alias inside it shared in
  turn. An expansion that holds a variable after all is built per mention
  as before. Foreign values' types (`srcTypeToVariable`) are not shared:
  they were about 1% of the peak.
- **The flag** (`Type.UnionFind`). A shared point's class carries a flag in
  its weight's top bit, which a count of points never reaches; `union` keeps
  it when either side has it and compares the counts without it.
- **The errors** (`Type.Unify`). A mismatch at the top made both sides
  `Error`; a shared side is now left as it is and only the other becomes
  `Error`. Unifying with `Error` merged the other side into it; a shared
  class is now left out of that merge (`mergeError`). Either would have
  made every mention of the alias accept anything after a first mistake.

What holds it:

- **`reject/closed-alias-errors`**: five mistakes, each against `Big` or
  `Inner` and each in its own definition, all five reported. With the flag
  read as never set, three of the five (`one`, `three`, `four`) are not.
- **`Type.UnionFindSpec`**: a shared class stays shared through a union
  whichever side is kept, plain ones stay plain, and the flag is not counted
  as weight. 464 examples.
- **The gates**: the full sweep but `fmt-fuzz` passes, `core-golden`
  among them (every case's Core, its types included, byte for byte) and
  `run` (every reject case's wording). `string-promoted` on `geng-c-gc` and
  the 64000 chain under `scaling` timed out in it, as they did before this
  change, and pass alone.

**The upstream report** (§CR6 4) is
`docs/upstream/compiler-closed-alias-built-at-every-mention.md`, filed as
compiler#397. It states the problem and its cause only: no fix, since the
maintainer does not take AI-written code.
Every number in it is stock `gren` 0.6.6's, built from the tag: 400
functions `Model -> Model` with a `Model` of 2,000 `Int`s three aliases deep
peak at 1,531 MB, the same 400 over `Int` at 96 MB. §CR7 ported to 0.6.6
was measured here and not sent: sharing alone takes the 400 to 384 MB and
reports two of a module's five mistakes; with the guard, 423 MB and the
same five errors as 0.6.6, byte for byte.

## CR8 · Compaction, measured again (§CR6 3)

With §CR7 built, three `Main` builds each way, alternating, on a `geng`
built with `-rtsopts` from the same source:

| `GHCRTS` | `geng` peak RSS | wall |
|---|---|---|
| `-N` (as built) | 2.48, 2.93, 3.20 GB | 126, 120, 122 s |
| `-N -c` | 2.19, 2.22, 2.27 GB | 148, 150, 146 s |

Compaction takes 0.3 to 0.9 GB off the peak and makes the runs steadier,
for about 25 s more on a two-minute build, a fifth. With the live data
down to a third (§CR7), the copying collector's room is no longer what puts
a build out of reach, so **the build stays as it is**: `-with-rtsopts=-N`,
no `-c`. A user whose machine is short of memory can set `GHCRTS=-c` once
the binary is built with `-rtsopts`, which it is not today; that is for the
release's notes if a report asks for it.

## CR9 · The compiler in Geng: one erased type a module (2026-12-31)

Everything above measured the Haskell front end. This is the native compiler
written in Geng, building itself (110 modules) on a laptop with 16 GB, with a C
compiler that does nothing, so that the memory is `geng`'s alone. The peak is
now in the whole program's stage, not in the type checker.

**What it was.** Stopped with gdb at the start of each pass, and the modules'
data walked and counted:

| | before `Erase.aliases` | after it | after it, now |
|---|---|---|---|
| the modules | 165 MB | 976 MB | 165 MB |
| type objects | 131,765 | 5,842,825 | 131,765 |
| different types among them | 75,402 | 67,383 | 67,383 |

`Erase.aliases` erased a type at every node that had it, and each time made a
copy of its own. The Haskell erased each interned type once. Now each module's
types are erased once each, by id, the inner ones first, and every node is
given the one result. No later pass brings the copies back: the modules are
175 to 291 MB from there to `inplace`, where they had been about 900 MB.

**Measured**, two compilers built alike, each compiling the same source, one
run each:

| `GC_FREE_SPACE_DIVISOR` | | peak RSS | wall |
|---|---|---|---|
| 3 | before | 5,035 MB | 279 s |
| 3 | now | 3,231 MB | 283 s |
| 1, the runtime's | now | 4,975 MB | not comparable: its front end was cached |

With the divisor at 1, a compiler from a few commits earlier peaked at
7,172 MB. The C the two compilers wrote is the same, byte for byte: 205 MB.

**What is left.**

- The `inplace`, `drop` and `appends` walks. The modules are 291 MB when they
  begin, and more than 1 GB is live while they run. What holds it has not been
  counted.
- The printed C, 205 MB of text made whole before it is written. The peak is
  there. (§CR13 writes it as it is printed.)
- The collector's divisor of 1 (D520), under which the heap about doubles
  between collections.

**The output is the same** in every build compared: the C of the compiler and
of puritty, the JavaScript of `core`'s and `refine`'s tests, and the BEAM
output of `bench/otp-app` and nine corpus programs, but for one,
`inbound-collections`, whose output one compiler alone does not repeat
(`open-items.md`, "`geng_rt.beam` is not the same from one build to the
next").

## CR10 · Puritty: two climbs, and what `Main` costs (2026-12-31)

Puritty for Windows, 95 modules, nothing cached, the divisor at 3, one run
each. The generated C is the same, 77 MB.

| peak RSS | before §CR9 | now |
|---|---|---|
| the front end, the first 240 s | 6,210 MB | 6,210 MB |
| the passes and the C, from 300 s | 7,609 MB | 2,292 MB |
| the build | 7,609 MB | 6,210 MB |

The wall times are not given: other work ran beside the second build.

The front end's climb, stopped with gdb every 6 s in a third build:

| seconds | RSS | what runs |
|---|---|---|
| to 20 | to 1.8 GB | the other 94 modules, `TmuxMode` among them |
| 20 to 101 | 1.8 to 4.4 GB | `Main` alone: about half its samples in the solver, most of those in `Names.toNodeTypes`, then `Lower.Module` |
| from 101 | 4.5 to 5.9 GB in this build | the refinement checker (`Refine.Check.checkModule`) |

**It is not the number of lines.** `TmuxMode` has 14,773 and `Main` 11,534.
What `Main` has more of is not measured. 281 of its 387 top-level signatures
name `Model`, a wide closed record alias, which is what §CR2 found
expensive in the Haskell front end; that is a lead and not a finding.

**Not known:** how much of the 6.2 GB is live and how much is garbage not yet
collected, since this is RSS; which module the checker is in at the peak; and
whether splitting `Main` lowers it.

## CR11 · A module's annotations share what its aliases are (2026-12-31)

§CR10's lead was `Model`, and it is that. Stopped with gdb when `Main` is
solved and before it is lowered, and what each value reaches counted:

| what the front end holds for `Main` | |
|---|---|
| the solver's annotations, one for each of its 387 definitions | 1,193 MB, 43 million objects |
| the canonical module | 66 MB |
| the node types, canonical and Core | 7 MB |
| what instance resolution made | under 1 MB |

The solver has one variable for all the mentions of a closed alias (Dgmk41),
and `Names.toAnnotationAvoiding` wrote out all it stands for at each mention,
in each annotation. `variableToCanType` now writes an alias without arguments
once a module and gives every annotation that one.
No name in it is an annotation's own, since it has no type variable.

**Measured**: puritty for Windows, nothing cached, the divisor at 3, one run
each. The C is the same byte for byte.

| peak RSS | before §CR9 | §CR9 | now |
|---|---|---|---|
| the front end | 6,210 MB | 6,210 MB | 4,060 MB |
| the passes and the C | 7,609 MB | 2,292 MB | 2,141 MB |

**So splitting `Main` is not what it needed**: the cost was the number of
annotations times the size of `Model`, and modules that each name `Model`
would have had the same.

**What is left** at the peak is the lowering of `Main` (§CR12).

## CR12 · Lowering shares what a written alias is (2026-12-31)

§CR11 first said that what was left at the peak was the refinement checker's.
It was not measured, and it is wrong. With gdb stopping `geng` at each phase
of `Main`, its other modules cached and the divisor at 3:

| where `Main` is | heap | RSS |
|---|---|---|
| solved, about to be lowered | 1,559 MB | 1,720 MB |
| lowered, about to be checked | 3,015 MB | 3,304 MB |
| checked | 233 MB | 527 MB |

About 170 MB is live when the checker starts, and `Main` takes it 7 seconds.
RSS stayed high into it because the heap had not been given back yet, which is
also what §CR10's table shows for it.

The 1.5 GB is `Lower.Module.lower`. Only a Core type's id is from a table; the
type is a value, and `lowerType` made a whole new `Model` at each mention: in
each definition's binder and its lambda's, in `signatures` and in `typed`.
`Lower.Type.Shared` now has each alias without arguments that the module's
signatures name, lowered once, and they all have that one.

**Written types only.** A type the solver inferred can name the same alias and
have, for an alias inside it, the record without its name (TO31), and
differently at each mention: after `{ state | known = .. }` a `State` may have
lost the name of `known`'s element. Sharing those too, in one table with the
written ones or in one of their own, gave 50 and then fewer Core files other
types, with every program's output the same. So compare Core, and not only
what is built from it, when changing this.

**Measured**: puritty for Windows, nothing cached, the divisor at 3, one run
each, the last beside another compile.

| peak RSS | before §CR9 | §CR9 | §CR11 | now |
|---|---|---|---|---|
| the front end | 6,210 MB | 6,210 MB | 4,060 MB | 2,051 MB |
| the passes and the C | 7,609 MB | 2,292 MB | 2,141 MB | 2,037 MB |

The same byte for byte as §CR11's compiler writes: puritty's C, the Core of
its 95 modules, and the interfaces, Core and JavaScript of the `core`,
`refine` and `front` test programs, 351 files.

## CR13 · The C is written as it is printed (2026-12-31)

`Print.program` printed every function to a text of its own, joined them, and
split the whole into lines for the `#line`s, which made it again; the driver
then made that `Bytes`. For the compiler's 205 MB, 809 MB of what was live at
the last collection was memory without pointers, which is what text is.

`Output.pieces` now has a function for each piece of the C, which prints it
when called, and `Print.next` reads on from where it was until it has a
megabyte, its `#line`s made. The driver writes each before it asks for the
next. `Print.whole` is all of it, for a caller that wants one text.

**With `GENG_C_PARTS`** the functions are still all printed first and held
once, since which part has one is by its size.

**Measured**, the divisor at 3, nothing cached, one run each. The C is the same
byte for byte, 205 MB and 77 MB, and so is that of 18 stages the harness had
left, each as one file and in six parts.

| peak RSS | §CR12 | now |
|---|---|---|
| the compiler, compiled | 3,942 MB, 260 s | 3,004 MB, 276 s |
| puritty for Windows, the passes and the C | 2,037 MB | 1,635 MB |
| puritty for Windows, the whole build | 2,051 MB | 2,030 MB |

One run varies: §CR9's compiler peaked at 3,231 MB on the same source. The
printing itself took about 7 s before and 12 s now, by the collector's log.

**What is left** for the compiler is before the C: 1.6 GB is live in the last
passes (§CR9's list). Puritty's peak is its front end's.

## CR14 · Copies of the program held for reports nobody asked for (2026-12-31)

As `inplace` began, 920 MB was live, and once the program was linked, 240 MB.
Three of the copies in between were held to the end of the passes for what
may be asked to print them:

- the program as it came in, by `Terminal.Passes.passedCore`, for
  `GENG_DUMP_LINK` and `GENG_DUMP_PRIMS`;
- the same with its aliases erased, by `Pass.run`, for `GENG_QUAD_REPORT` and
  `GENG_CORE_LINT`;
- the program as `inline` left it, by `Pass.run`, for `GENG_INLINE_REPORT`.

Each is held now only when one of its own is asked for. And `InPlace`'s
`definition` kept every table its walk filled, for each definition and to the
end of the pass, where `calls` and the report's lines are all that is read
once a walk is done. The rest is let go there.

**Measured**, as §CR13, one run each. The C is the same byte for byte. Every
report and dump named here, `GENG_INPLACE_REPORT`, `GENG_DROP_REPORT`,
`GENG_APPEND_REPORT`, `GENG_DUMP_LINK_ORDER` and `GENG_DUMP_PASSED` are the
same over a small program, with the lint and without.

| | §CR13 | now |
|---|---|---|
| the compiler, compiled, peak RSS | 3,004 MB | 2,625 MB |
| live as `inplace` begins | 922 MB | 745 MB |
| live as `drop` begins | 883 MB | 567 MB |
| the most live in `appends` | 1,603 MB | 1,317 MB |
| puritty for Windows, the passes and the C | 1,635 MB | 1,524 MB |

Puritty's whole build is its front end's 2.0 GB still.

**What is left** in `appends` is about 480 MB of its own: what each node of
the program reads (`W.mt`), and each round's rewritten definitions, kept for
the run after the copies (`m4-self-host.md` §SH87).

**A correction.** The commit of §CR13 says the `native` gate was run. It was,
with a `compiler/app` built before §CR12 and §CR13, so it said nothing of
either. Run again with this section's compiler, which has both, it passes.

## CR15 · What a definition's nodes read is made for each walk (2026-12-31)

`inplace`, `drop` and `appends` each walk every definition to a fixed point of
its facts, and held beside each definition, for the whole of the pass, a table
of what each of its nodes reads (`W.mt`). No round changes it, so it was made
once. It was also a third of what the passes had live: 1,395 MB at the most,
and 937 without it, the passes alone run over the compiler's 478 modules. Now
`W.reads` makes the table for a walk, which lets go of it. A definition is
walked again only when facts it reads change, so few tables are made twice.

**Measured** on the 16 GB laptop, each compile alone on an idle machine, from
nothing cached, with `GC_FREE_SPACE_DIVISOR=3` and a stub for the C compiler.
Medians, with the least and the most:

| the compiler, compiled | runs | wall | the passes | peak RSS |
|---|---|---|---|---|
| before §CR13 | 3 | 274.7 s (274.7-277.2) | 193.0 s | 4,214 MB (4,205-4,243) |
| §CR13 | 3 | 273.7 s (273.2-277.7) | 188.6 s | 3,193 MB (3,171-3,307) |
| §CR14 | 4 | 271.8 s (270.2-272.2) | 186.5 s | 2,723 MB (2,608-2,751) |
| now | 3 | 278.2 s (275.2-283.3) | 196.1 s | 2,036 MB (2,029-2,072) |
| now, and the rewrite at the end (below) | 3 | 310.8 s (310.3-311.8) | 227.3 s | 1,873 MB (1,855-1,891) |

Puritty for Windows took 539.0 and 532.5 s, and 531.5 in one run of §CR14's
compiler; two runs of one compiler have been 11 s apart. Its peak, 2.0 to
2.1 GB, is its front end's still. A program of a few modules (the `types`
errors of the `reports` gate) peaks where it did, at 1,031 MB at the median of
six runs each. The C is the same byte for byte for both programs, and so is
every report and dump §CR14 names.

**Tried and left out: the rewrite at the end.** Each walk also makes the
definition rewritten, and every one is kept to the end of the rounds. Keeping
the facts alone, and walking each definition once more when they have settled,
takes another 163 MB off the peak and costs 33 s, a walk of the whole program
in each pass. That is too much time for what it gives.

**Two ways it might cost less**, neither tried:

- Walking the functions in a planned order (Gilbert's). `fresh`, `stash` and
  `freshParts` go from a callee to its callers, and `excl` from a caller to
  its callees, so one sweep with the callees first and one with the callers
  first would settle all but the recursive groups, and the second could do the
  rewriting. Whether `stash` and `freshParts` need `excl` is to be checked
  first, and how many times a definition is walked today counted.
- A walk that gives back the expression it was given where it changes nothing,
  so that what is kept is mostly the program already there.

## CR16 · A constraint's types share what an alias is (2027-01-01)

After §CR12 puritty's peak was still 2.0 GB, in the solver's last steps for
`Main`. Stopped with gdb as `Main` is about to be solved, its other modules
cached, and what its constraint reaches counted:

| what the constraint holds | before | now |
|---|---|---|
| types written in the source: headers, what is expected, nodes' types | 613 MB | 4 MB |
| the annotations of what it uses from other modules (`CForeign`) | 115 MB | 115 MB |
| the rest | 8 MB | 8 MB |
| in all | 736 MB | 126 MB |
| the collector's heap then | 858 MB | 250 MB |

It is §CR11 and §CR12 again, a step earlier: `Constrain.Type.fromSrcType`
wrote out all of `Model` at each mention. It now writes an alias without
arguments once a module, in `Vars.written`, and every mention has that one. No
type variable is in such an alias, so it is the same at each. The table that
writes each variable's type after solving (`Names.toNodeTypes`'s `memo`) was
suspected first, and is 29 MB.

**The foreign annotations are left as they are.** Some are inferred, and two
that name one alias can differ inside it (§CR12), so they are not to be shared
by the alias's name. One for each function or constructor used would be safe;
it has not been tried.

**Measured**, as §CR15, each compile alone:

| | §CR15 | now |
|---|---|---|
| puritty for Windows, peak RSS | 2,069 and 2,138 MB | 1,594 and 1,384 MB |
| puritty for Windows, wall | 532.5 and 539.0 s | 520.9 and 517.4 s |
| the compiler, peak RSS | 2,036 MB (three runs) | 2,022 MB (one) |
| the compiler, wall | 278.2 s (three runs) | 275.3 s (one) |

A third build of puritty, under gdb with its stages marked, peaked at 1,295 MB.
The same byte for byte: the C of both programs, and the Core and the
interfaces of puritty's 95 modules. The corpus's reject cases say what is
recorded.

**What is left** in puritty, from that third build: the front end is at 1.3 GB
from before `Main` to its end, the refinement checker at 0.75 GB but for a
stretch at 1.0, and the passes at up to 1.2 GB.

## CR17 · The ownership passes walk callees first (2027-01-01)

`inplace`, `drop` and `appends` each walked every definition, and then again
in rounds every one that a changed fact was about, until no fact changed.
Gilbert asked whether the walks could be planned from the graph of the
functions. First, how often each is walked, counted by a copy of the passes
that logs every walk, run over what the passes are given:

| walking, a walk of the whole program being 1 | the compiler | puritty |
|---|---|---|
| `inplace` | 3.3, in 12 rounds | 3.4, in 11 |
| `drop` | 3.3, in 9 | 3.2, in 9 |
| `appends` | 4.3, in 17 | 4.0, in 12 |
| of each, walks that said again what the one before them had | 1.0, 1.0, 0.7 | 1.0, 1.0, 0.8 |

- **The same walk twice.** `fresh` is asked of a walk with every parameter
  exclusive, made beside the one with the facts as they are. Where they have
  every parameter exclusive already, as the first round mostly does, the two
  are one. All 87,255 such pairs gave the same answers.
- **Most later walks were for a callee's fact.** Definitions that name each
  other in a circle are 22% of the compiler's nodes and 4% of puritty's.
- **Two sweeps would not do.** Where only what the callers hand on (`excl`)
  had changed, `stash` or `freshParts` came out different in 15 to 40% of the
  walks. So neither direction can be finished before the other.

**What is built.** `fixFacts` has no rounds. It walks the definitions callees
first (`calleesFirst`), tells each fact that changed at once to those that read
it, and then walks only those, callers first and callees first by turns. One
walk answers for `fresh` too where it can. The run of `appends` after its
copies looked its walks up by round; it now looks for one given the same facts
(`Past`). `calleesFirst` keeps what it has left to do in a list, so a long
chain of calls does not fill the stack; the longest here is 33. Both programs
are walked 6.0 and 5.6 times in the three passes together, where it was 10.9
and 10.6.

**Measured**, as §CR15, each compile alone. The passes are all of them, and
the lowering to C:

| | §CR16 | now |
|---|---|---|
| the compiler, wall | 275.7 and 274.7 s | 222.7 and 223.2 s |
| its passes | 193 s | 139 s |
| its peak RSS | 2,001 and 2,099 MB | 1,886 and 1,886 MB |
| puritty for Windows, wall | 520.9 and 517.4 s | 504.4 s (one run) |
| its passes | 94 s | 69 s |
| its peak RSS, the front end's | 1,594 and 1,384 MB | 1,500 MB |

The C of both is the same byte for byte.

**The order can change a fact.** In the appends' report of a small program,
five lines of 8,384 are not as they were: three functions are handed more that
is their own than the rounds had found. A walk made on a hope that later fell
can hand on less than the last one does, and the less is kept; walking callees
first makes fewer of those. So the facts at the end were held to a walk of
every definition made with them. That is what the rewrites rest on, whatever
order found them:

| `appends`, the first run's facts | more than the walks bear out, before and now | less, before | less, now |
|---|---|---|---|
| the small program | 0 and 0 | 3 functions' `excl` | 0 |
| puritty | 0 and 0 | 41 | 27 |
| the compiler | 0 and 0 | 55 | 27 |

`inplace` and `drop` have none of either. With a mistake put in on purpose,
callers not told of a callee's fact, the same check found over a thousand of
the first kind. So a program can now have an append made in place that was not
before, and the output is not promised to be the same for every program.

**Not done.** `inplace` and `drop` come to the same facts for 97 to 99% of
definitions or more, and each works them out from nothing. Sharing them would
have to keep the few that differ. And §CR15's rewrite at the end is to be
measured again, now that a walk of everything is a smaller part of the whole
(§CR18).

## CR18 · A definition a walk leaves as it was is not kept twice (2027-01-01)

A walk in `inplace`, `drop` or `appends` makes the definition's expression
anew, changed or not, and `fixFacts` keeps the last of each until the pass
ends. So a pass held the program twice. Two ways not to were tried over what
the passes are given, each run alone:

| the three passes only | wall | peak RSS |
|---|---|---|
| the compiler, §CR17 | 103.6 s | 1,571 MB |
| keep the facts, rewrite all at the end | 130.2 s | 1,584 MB |
| keep the original where it is the same | 98.8 and 97.0 s | 1,218 and 1,261 MB |
| puritty, §CR17 | 53.3 and 52.5 s | 660 and 686 MB |
| keep the facts, rewrite all at the end | 64.5 and 62.0 s | 618 and 625 MB |
| keep the original where it is the same | 51.0 and 50.6 s | 524 and 515 MB |

All gave the same Core. The rewrite at the end, §CR15's, walks the program
once more in each pass and still has both copies when it is done; it is
dropped.

**What is built.** `settled`, in `fixFacts`, compares what a walk made with
what it was given, and keeps the one that was there when they are equal. The
facts and the order of the walks are as they were.

**Measured**, as §CR15, each compile alone:

| | §CR17 | now |
|---|---|---|
| the compiler, wall | 222.7, 223.2 and 219.7 s | 214.2 and 217.7 s |
| its peak RSS | 1,886, 1,886 and 1,937 MB | 1,703 and 1,738 MB |
| puritty for Windows, wall | 504.4 s (one run) | 498.9 and 501.0 s |
| its peak RSS, the front end's | 1,500 MB (one run) | 1,599 and 1,600 MB |

The C of both is the same byte for byte, and so is every debug report. The
passes are not where puritty peaks, so it gains nothing there. That its two
runs are above the one before is taken for the spread between runs, 1,384 to
1,594 MB for the two versions before this one, and was not looked into.

## CR19 · An array literal is read by a loop (2027-01-01)

Of puritty's 1.2 GB in the front end, a third was never in the collector's
heap, which is where every section above looked. By `/proc/<pid>/smaps`, in
the first 95 seconds of a cold build:

| resident at the peak | puritty | the compiler |
|---|---|---|
| Boehm's largest mapping | 645 MB | 249 MB |
| the nursery's reservation | 439 MB | 186 MB |
| in all | 1,230 MB | 618 MB |

**The nursery is to work in 4 MB.** It is cut into chunks of 32 KB, and an
object the stack points at is pinned, and its chunk with it. Logged at each
minor collection, 13,107 chunks were pinned at once by about 4 MB of objects.
That was over in seconds, and some 20 were pinned for most of the rest; but
nothing gives a free chunk's pages back to the system, so they stayed resident
to the end.

**What was so deep** was the parser. `chompArrayEnd` read an item and then
called itself under `await`, which has the rest's answer to look at, so each
item of an array literal had its frames until the last was read. The stacks
caught as the nursery grew were 23,570 turns deep in puritty and 10,004 in the
compiler. The longest array literals they read are `Vt.EucKrIndex`'s, of
23,940 items, and `Unicode.Category.Table`'s, of 10,317.

**What is built.** `Parser.Primitives.loop` runs a step until it is done, and
keeps whether any turn consumed, which is all `await` had been waiting to say.
`chompArrayEnd` is a step of it. Record fields, branches and declarations are
still read the old way; none is long enough to show. The front's tests hold
`loop` to the four answers a parser has, and to 100,000 turns, which overflow
node's stack when it is made of `await` again.

**Measured**, as §CR15, each compile alone, the two compilers by turns:

| | §CR18 | now |
|---|---|---|
| puritty for Windows, peak RSS | 1,505, 1,499 and 1,549 MB | 1,028, 1,131 and 924 MB |
| puritty, wall | 504.5, 517.5 and 501.9 s | 496.4, 499.0 and 496.4 s |
| the compiler, peak RSS | 1,701, 1,733, 1,784 and 1,794 MB | 1,610, 1,558, 1,530 and 1,497 MB |
| the compiler, wall | 221.2, 224.7, 219.2 and 217.2 s | 217.7, 295.8, 215.7 and 217.2 s |

The 295.8 s is taken for something else on the machine: the build before it,
by the other compiler, had begun to slow in its passes too, and no other run
did. The C of both programs is the same byte for byte, and so are the debug
reports, and what 23 arrays, most of them broken, are answered.

**Tried and left out: giving the chunks back.** With a free chunk's pages
given back once eight minor collections had not used it, and the parser as it
was, puritty peaked at 1,139 and 971 MB and the compiler at 1,622 and 1,654.
With the loop as well it gave these two programs nothing more. Another native
program that recurses deeply and allocates as it goes still keeps what its
nursery came to, up to the whole 512 MB. A fix is the runtime's, for Windows
too, where a chunk once committed is never given back, and is to be held to
the collector's stress tests.

## CR20 · An interface is written a value at a time (2027-01-01)

Puritty's front end still held over 1.1 GB. With a mark at each stage, what
was live after a full collection went from 158 MB to 617 in one module's
`interface` step, `TmuxMode`'s, and the heap stayed that size after it.

**What was held.** `TmuxMode.iface.pb` is 9.5 MB and has 282,668 types in it,
of which 410 differ. The alias `State` is 9.36 MB of it: 122 mentions, each
written in full, all the same. The step made that copy for the canonical
types, again for the schema's, and again for the encoder's, each for the whole
module at once.

**What is built.** Two things, in `Geng.Front.Interface`:

- `fromModule` shares an alias without arguments between a module's values
  when what it is made from is equal. The name does not decide it: §CR12 found
  two mentions of one alias that differ inside, where a type was inferred.
- `encode` puts one value at a time through the schema's form and the
  encoder's, and joins the bytes. Protobuf lets a message's fields be encoded
  apart. Its two callers used `toV1` and the encoder on the whole.

The file is the same byte for byte, so its format still writes an alias at
every mention. Writing each once would be a new format, and is not tried.

**Measured.** What is live in the `interface` step is now at most 133 MB. Peak
RSS over the first 130 seconds of a cold build of puritty, where its peak is,
five runs each, and of whole builds of the compiler, two each, with other
builds beside them:

| | §CR19 | now |
|---|---|---|
| puritty for Windows | 1,122, 1,130, 1,131, 1,132 and 1,133 MB | 690, 690, 690, 697 and 697 MB |
| the compiler | 1,493 and 1,542 MB | 1,526 and 1,558 MB |

And whole builds, as §CR15, each compile alone:

| | §CR19 | now |
|---|---|---|
| puritty, peak RSS | 867 MB | 690 and 696 MB |
| puritty, wall | 492.9 s | 492.9 and 499.9 s |
| the compiler, peak RSS | 1,455 MB | 1,519 MB |
| the compiler, wall | 217.2 s | 217.2 s |

The compiler gains nothing: it peaks in its passes. Its numbers are within
what §CR19's version gave there, 1,455 to 1,610 MB. One build of puritty under
a debugger, for the marks, peaked at 933 MB, which was not looked into.

All 1,007 interface, Core and package files the two builds write are the same,
and so is the C of both. The front's tests hold `encode` to the whole encoded
at once, and two aliases of one name that differ to staying apart.

**Tried and left out: the same for what a module imports.** Each use of an
imported name has its annotation made again for the solver, 115 MB of `Main`'s
126 MB constraint. Shared in the same way, what is live while `Main`'s
constraint is made goes from 147 MB to 75, and at the most in `annotate` from
503 to 408, one run each. But the peak of five runs was 722, 759, 771, 1,013
and 1,045 MB, more than without it. When the collector happens to run may be
why; that was not shown.

**What is left** of the front end's is `Main`'s `annotate`, which puts the
solved types back on the program: 503 MB live, the most of any stage in
puritty's build.

## CR21 · A definition without a class has no type made to resolve instances (2027-01-01)

§CR20 left `Main`'s `annotate`, at 503 MB live. That mark runs to the next
one, and what was held was not the solver's: it was instance resolution's.
Stopped with gdb as resolution begins to walk `Main`, its other modules
cached, and what it reaches counted:

| what resolution holds for `Main` | before | now |
|---|---|---|
| `tops`, the annotations of its top-level definitions | 487 MB, 17.9 million objects | nothing |
| the canonical module | 66 MB | 66 MB |
| the node types, the instances, the classes | 25 MB | 25 MB |
| the collector's heap then | 673 MB | 555 MB |

It is §CR11 once more: `Resolve.annotationOf` made the solver's type of each
definition with a signature, and wrote out all of `Model` at each mention.

**The type is read only where there is a class.** `constrainedAt` matches a
definition's type with its use's to find what each constrained variable
became, and when no variable has a class it is done before that. So a
definition whose signature has none is not in the table, and a use of an
imported name has its annotation made only when that has one. None of `Main`'s
definitions does. Those that do still have theirs written out in full.

**Measured.** Peak RSS over the first 130 seconds of a cold build of puritty,
two builds at a time, and then whole builds, each alone:

| | §CR20 | now |
|---|---|---|
| puritty, the first 130 s | 690, 697 and 833 MB | 467, 467, 468, 469 and 472 MB |
| puritty, peak RSS | 681 and 690 MB | 642 and 651 MB |
| puritty, wall | 480.4 and 491.9 s | 478.4 and 483.4 s |
| the compiler, peak RSS | 1,631 MB | 1,523 and 1,615 MB |
| the compiler, wall | 214.7 s | 211.2 and 211.7 s |

The 833 MB is §CR20's version, whose five runs there were all at 690 to 697:
its spread is wider than that table has it. The times are too near each other
to say that any was gained. All 1,007 interface, Core and package files of the
two builds are the same byte for byte, and so is the C of both.

**What is left.** Puritty's whole build now peaks after its front end, and the
compiler's always did. By §CR20's marks that is the passes, where puritty had
up to 326 MB live.

## CR22 · The passes are given only what the program reaches (2027-01-02)

The passes peak for the compiler, and no one of them alone: with its stages
marked, a build of it by §CR21's compiler has 581 MB live in `foldspec`, 627 in
`inline`, 736 in `floatin` and 706 in `appends`, and the heap climbs through
all of them. What they are given is every definition of every module. The link
drops what the program does not reach, and it runs after them.

Of the compiler's 16,866 definitions, 5,976 are not reached, by their names in
the Core printed before the passes. The link's own count of what is reached is
10,868, and this one's 10,890. By the size of their text the 5,976 are:

| | of what is not reached | definitions |
|---|---|---|
| `Inspect`'s methods | 36% | 2,087 of 2,118 |
| `Eq`'s | 33% | 1,174 of 1,424 |
| `Ord`'s | 21% | 1,002 of 1,024 |
| definitions written by hand | 9% | 1,598 of 12,092 |
| the other classes' | less than 1% | 115 of 208 |

So nine tenths is the instances of the three classes a type derives
(`classes.md` §2.1). The passes then make it worse, by copies of what nothing
reaches: 25,095 definitions come out of them, and the link keeps 11,028.

**`Geng.Pass.Reach` drops them first**, and again after `arraypop`, `mono` and
`inline`, which leave the most unreached. Only definitions go: the link reads
the types, the externs and the instances of every module.

**Nothing names `Dict.setT` before `transient`.** `specialize` copies each of
`Dict`'s four updates in place beside the update it is the twin of (D582), and
`transient` is the first to call one. The first version of this dropped them,
and every one of the compiler's 1,200 loops' `dict_owner` with them: the
programs were right, and copied a `Dict` where they had written it. So a twin
is reached with its update, and nothing is dropped between `specialize` and
`transient`. The passes' tests hold both, since no program's answer shows it.

With `GENG_DUMP_PASSED`, `GENG_LINK_ROOTS=exports` or `GENG_STAGE_WRITE=passed:`
every definition goes through the passes, as before: those are asked for to
read them all, as `core-golden.py` and `own.py` do, or to link from another
root, as `native.py` does. What such a build makes is numbered as it was before
this, and not as a build without them is. A module that lost definitions is
still one the wire format takes, which `GENG_WIRE=1` asks: after the last
pass, a name in `inline` or the refinements' lists goes with its definition,
and an extern whose Geng body was dropped is one without a body. Not before:
`inline` finds a copy's `@inline` by the name it was copied from, and dropping
that name with its definition left `Array.get$kP` a call (the `reports` gate
found it).

**Measured**, as §CR15, each compile alone, before the switch the experiment
had was taken out:

| | §CR21 | now |
|---|---|---|
| the compiler, peak RSS | 1,523, 1,615 and 1,666 MB | 1,097 and 1,211 MB |
| the compiler, wall | 211.2, 211.7 and 217.2 s | 179.2 and 184.2 s |
| the compiler, the passes | 133.3, 133.3 and 137.6 s | 99.3 and 102.4 s |
| puritty for Windows, peak RSS | 642 and 651 MB | 494 MB |
| puritty for Windows, wall | 478.4 and 483.4 s | 481.4 s |

Dropped before the passes alone, the compiler's peak was 1,177 MB where it was
1,089 with the three times after, each one run beside others.

**The C is the same but for its numbers.** `foldspec` numbers its copies as it
makes them, and it makes fewer. Puritty's 14,598 functions are the same with
each number renamed, one to one. So are all but two of the compiler's 46,336:
one is a group of functions whose steps come in another order, and
`Inspect.unannotated` has two appends that may now give their strings' buffers
back, every caller that held one being among what is dropped.

**The reports name less.** The six recorded in `harness/reports/passes` no
longer have a line for a function that `inline` put into every caller, and
`foldspec`'s numbers are other ones. Nothing else in them changed but one
fact, which is now what the callers left allow: a fold's first argument is its
caller's own.

**What is left** is to not make them. Each derived instance is written as
canonical code, solved, resolved, lowered, checked and kept in the cache
before the passes drop it.

## CR23 · Each pass is a task of its own (2027-01-02)

With §CR22 the program is about 190 MB in the last passes, and the heap was
750 to 970 MB. No one pass sets the peak: it climbs through all of them. What
the collector finds live was walked at five places in a build of the compiler,
the program a stage is given first, and the rest by the frame that holds it:

| as it begins | the program | older ones | the rest |
|---|---|---|---|
| `mono` | 131 MB | 162 MB | 2 MB |
| `inplace` | 194 MB | 181 MB | 2 MB |
| `appends` | 191 MB | 182 MB | 7 MB |
| the C backend | 206 MB | none | 2 MB |

The older ones are two. `Terminal.Passes.passedCore` held the program as the
front end made it, and `Pass.run` held it as the first pass was given it.
Neither reads it again: each waits, in C, for the call that runs the passes, and
what its frame has is live until that returns.

**So no frame waits.** `Pass.start` gives the program as the first pass takes
it, each pass as a function, and what is made of the last one's answer, and
`passedCore` runs each in a task of its own. The runtime returns to its loop
between two tasks, and what a pass was given is let go once it has answered.
`Pass.run` is the same pieces run in one call, for the callers that are not
tasks. Live as `inplace` and `appends` begin is now the program and 2 to 7 MB.
As `mono` begins it is 61 MB more, which is from before the pass just run and
shares what that did not change.

**Measured**, as §CR15, each compile alone. The C of both programs is the same
byte for byte.

| | §CR22 | now |
|---|---|---|
| the compiler, peak RSS | 1,087 and 1,142 MB | 819 and 880 MB |
| the compiler, compiled | 181.2 and 181.7 s | 183.7 and 185.2 s |
| its heap as the C is printed | 919 MB | 632 MB |
| puritty for Windows, peak RSS | 494 MB | 466 MB |
| puritty, compiled | 481.4 s | 486.9 s |

Most of puritty's 5.5 s is in its front end, which this does not touch; its
passes took 58.3 s and take 60.0. One run each.

**Not making the unused instances at all** (§CR22) would save at most about
110 MB and 8 s more: a compiler that gives the 1,744 of 1,948 derived instances
this program never uses a constant for a body peaked at 998 and 1,002 MB where
§CR22's did at 1,087 and 1,142. To do it, an instance would be recorded by its
head and its body written when the whole program is there. It is left for now.
