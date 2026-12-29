# Re-targeting the JS backend onto Core: what stands between here and there

Status: **a survey, a plan, five landed steps, and three decisions taken.**
Written 2026-09-05, after the artifact-cache fix (`m1a-node-types.md` §N10a)
and the determinism audit (`m1a-determinism.md`) cleared the two things that had
to land first. Steps 0, 1 and 6 are done and committed (§J2, §J5, §J8) — the JS
backend reads Core and the corpus says so — and the rest is the work list, in
the order the dependencies force.

M1a's stated success criterion (`DESIGN.md` D1, D22) is that the JS backend
reads Core and the existing test suite still passes. That is one sentence and
seven pieces of work, because the backend does not read an IR — it reads an IR
*plus* five things the frontend currently computes on the side.

---

## J1 · What the JS backend actually consumes today

`Generate.dev`/`prod` do not hand `Generate.JavaScript` a module. They hand it an
`Opt.GlobalGraph`: a flat `Map Global Node` for the whole program, plus the set
of every record field name that appears anywhere in it. `JS.generate` then walks
that graph from the roots — the `main` of each root module — and emits only what
it reaches.

So the backend's input is a **linked, dead-code-eliminated program**, and
`AST.Optimized` is not Core with different constructors. It is Core after five
passes:

| what the graph carries | where it comes from | Core's answer |
|---|---|---|
| one flat `Map Global Node` for the program | `objectsToGlobalGraph`, unioning every module's `LocalGraph` | one `Core.Module` per module; **no linker** |
| reachability from the roots | `JS.generate`'s walk over `Node`'s `Set Global` dependency sets | Core records no dependency sets; **no DCE** |
| `Case Name Name (Decider Choice) [(Int, Expr)]` | `Optimize.Case` and `Optimize.DecisionTree` | `ECase` with patterns preserved (C4); **no decision trees** |
| `TailCall` / `DefineTailFunc` | `Optimize.Expression`'s self-tail-call detection | nothing; **no tail-call marking** |
| `Kernel [K.Chunk]`, `VarKernel` | `Gren.Kernel` splicing JavaScript from `core`'s `Gren/Kernel/*.js` | nothing — a kernel module never reaches `Compile.compile`, so it has no Core |
| `PortIncoming`/`PortOutgoing`/`PortTask`, `Manager` | `Optimize.Port` and the effect-manager machinery | nothing (§L8); Core does not carry ports or managers |
| `Ctor`/`Enum`/`Box`/`Link` shapes | `Optimize.Module`'s constructor specialization | `ECtor` and `DataDecl`; the shapes are recoverable, but not for free |
| `_g_fields`, for `--optimize` field shortening | counted while optimizing | recoverable by a walk over Core |
| `ES.String` — JS string-literal *source* | `Gren.String`, escapes left as written | `Core.Text`, real characters (deliberately, §C2) — the backend has to **encode** rather than paste |

Two of those rows are the interesting ones. **There is no linker and no DCE for
Core**, and everything else on the list is a pass that has to exist somewhere.
The rest is a translation exercise.

## J2 · Step 0, done: Core reaches the backend

Nothing could start until the backend could see Core at all, and it could not:
`Compile.Artifacts` carried `_core` and every caller pattern-matched it away.

Landed: Core travels the same route the objects do. `Details.Artifacts` and
`Details.Extras` carry the dependencies' Core, `Build.Module`'s `Fresh` and
`Build.Root`'s `Outside` carry the project's own, and `Generate.programCore`
assembles the two into a `Map ModuleName.Canonical Core.Module` for the whole
program. Every field is lazy, so a build that generates no code lowers nothing.

The test is `GENG_DUMP_PROGRAM_CORE`, which writes what `Generate` was handed
using the same file names as `GENG_DUMP_CORE`'s per-module dump, so the two are
comparable as directories. `harness/core-golden.py` compiles every corpus accept
case with both on and requires them to agree — 48 modules, byte for byte, modulo
the `-- not lowered:` note that only the per-module dump carries. A deliberately
sabotaged `programCore` that drops one dependency fails that check, which is how
we know the check works rather than merely passes.

What this does *not* do: generate anything. The JS backend still reads
`Opt.GlobalGraph`, and the JS it emits is still byte-identical to stock 0.6.6 for
a 1201-module project, at both `--optimize` and dev.

## J3 · The order of the rest

The dependencies are real, so the order is nearly forced.

1. **A Core linker and DCE** (`Core.Program`). *Done — see §J5.*

2. **Pattern-match compilation** (`Core.Pass.Case`). *Done — see §J9.* C4's
   optional pass, ported from `Optimize.DecisionTree` onto `Core.Pattern` with a
   Core output, and the first producer of C15's `EJoin`/`EJump`.

3. **Kernel modules.** The hard one, and the one with a decision in it. `core`'s
   JavaScript is spliced in as `K.Chunk`s with `VarKernel` references, and a
   kernel module has no Gren source to lower. Core has `EPrim` and C13's
   primitive table for exactly this, but `core` does not use `@prim` yet (§L4),
   so nothing can be lowered onto it. Two ways through, and they are not
   equivalent: carry kernel chunks alongside Core as an opaque per-backend blob
   (fast, and it puts JavaScript inside the IR's program representation), or
   finish enough of C13's `@prim` table that the kernel functions Core needs
   become `EPrim` (slower, and it is M1b's work brought forward). **§J7 measured
   both and found a third way that needs neither, which is what C16 (D81)
   took:** the chunks stay in the build system, Core stays clean, and `@prim`
   stays M1b's.

4. **Tail calls.** *Done — see §J9.* The specification question answered itself
   once §J6 was taken: a loop is a join point, so `Core.Pass.TailCall` needs no
   node of its own and no annotation on `Bind`. Before it, a 200,000-deep self
   recursion through the Core path was `RangeError: Maximum call stack size
   exceeded`; after it, the generated function is the same
   `label: while (true) … continue label` the `Optimize` path emits (D82).

5. **Ports and effect managers** (§L8). *Both done — managers in §J11, ports in
   §J12.* Both were unlowered, and `core`'s `Task`, `Time`, `Random` and seven
   `node` modules declare a manager, so no real program links without them. §J7
   counts the surface: **ten names**, one
   `command` or `subscription` per manager, and no ports at all in `core`,
   `node` or `url`. `portable-core.md` P3 and `ffi.md` F4 remove them at M1b —
   which means M1a either lowers them or M1a's gate cannot be met with today's
   `core`. The third option is the honest one: lower a manager as ordinary Core
   (`$fx$` is a record of functions) and let M1b delete the machinery rather than
   the lowering. **Half of that sketch was wrong** and D83 says which half:
   `command` is an ordinary binding, but nothing refers to `$fx$` and the record
   it would hold is the runtime's rather than Gren's, so the manager is a
   declaration. A port splits the same way with the halves the other way round
   (D84): its converter is ordinary Core and the runtime call around it is not,
   and because a port is *referred to* it needs no rule to keep it alive.

6. **The JS emitter itself.** *Done, in the form §J8 describes — and it did not
   need 2, 3, 4 or 5 first.*

7. **The corpus gate.** *Done: the `geng-core-js` target.*

## J4 · What to watch

- **`Gren.String` must not come back.** C2 kept Core's `Text` as characters
  rather than JS source on purpose, so the Core→JS emitter needs its own encoder
  from codepoints to a JavaScript literal. That is where stock's U+FFFF bug lived
  (`docs/upstream/compiler-u-ffff-becomes-a-surrogate-pair.md`), and writing the
  encoder from the specification rather than porting `Gren.String.writeChunks` is
  how the fork keeps the fix it already has.
- **Byte-identical JS is not the gate; the corpus is.** The two emitters will
  disagree on whitespace and name choices long before they disagree on
  behaviour, so `cmp` against stock stops being useful the moment step 6 starts.
  Cross-target agreement on the corpus is the criterion, and the goldens in
  `harness/core-golden/` are what keep the *input* to both emitters honest while
  that happens.
- **`--optimize` field shortening reads the whole program's field set.** Whatever
  the Core linker produces has to carry it, or `Mode.Prod` has nothing to
  shorten.

## J5 · Step 1, done: the linker, and what it measured

`Core.Program.link` takes the program's Core and its roots and produces the
reachable program: one binding table, dead code dropped, datatypes kept only
where a constructor is reachable, the program-wide field set that `--optimize`
needs, and the bindings in a **specified order** — Kahn's algorithm over the
strongly-connected components, taking the group with the least name whenever
more than one is ready. That order is reproducible from that sentence, which is
what §T2 of `m1a-determinism.md` asks of a Core order and what
`Data.Graph.stronglyConnComp`'s own output does not give. `Data.Graph` still
computes the *grouping*, because a partition into mutually recursive groups is
canonical however it is computed; only the order of the groups is chosen here.

That sentence is now `core.md` C14 (D79) and orders every list of Core bindings
rather than only this one: the linker's implementation moved to `Core.Order`,
and the lowering calls it for a module's definitions and for a `let` run.

Thirteen unit tests hold the four properties a backend will depend on:
unreachable bindings are dropped and chains and module boundaries are followed;
a definition comes after everything it uses; independent definitions are ordered
by name and not by where they were written; a mutually recursive pair stays one
group while a self-recursive binding is not a group at all.

`GENG_DUMP_LINK=<file>` writes the summary, and
`harness/core-golden/link/<case>.txt` keeps one per corpus case. The interesting
column is what the linker cannot resolve, because that is a measurement of §J3
items 3 and 5 rather than an opinion about them. *(Since D380 the file holds
two summaries, the front end's and the one the build emits — `m2-seam.md`
§DS6.5. The numbers below are the front end's, as they were measured.)* For
`accept/string-literal-codepoints` — a program of `Case`, the harness runner,
`core` and `node`:

    bindings 47
    recursive-groups 0
    data 7
    fields 19
    missing 22

and of those 22, **21 are `gren/kernel` functions** and one is
`gren-lang/core:Task.command`, the effect manager's field (§L8). So the shape of
the remaining work is now numbers rather than adjectives: kernel functions are
the whole of the gap for a program this size, effect managers add one name, and
nothing else is missing — no ports, and no lowering hole pretending to be one.
The same summary for a 1201-module synthetic project reaches 1229 bindings and
14 missing names, so the gap does not grow with the program; it is a fixed
surface, and it is `core`'s.

## J6 · The decision-tree pass needs a join point, or a licence to duplicate — **DECIDED (D80)**

A decision tree has two shapes Core has to be able to hold, and it holds one of
them.

**Tests on a path** are fine. `Optimize.DecisionTree` tests "the constructor at
`scrutinee.0.1`", and Core writes that as nested `ECase`s with shallow patterns,
binding subterms with `ELet` on the way down. Nothing new is needed.

**A body reached from more than one place** is the problem. `Optimize.Case`
counts how often each branch body is a target; a body reached once is inlined,
and a body reached more than once becomes `Opt.Jump n`, which the JS backend
emits as a labelled `while (true) { … }` block and a `break label`. Core is an
expression language with no labels and no `break`, so there are four ways out,
and they are not equivalent.

**(a) Duplicate the body.** Simple, and the worst case is the classic
exponential blowup. Measured, because "the worst case is exponential" says
nothing about whether it happens: the compiler's own front end — 741KB of
generated JavaScript, thirteen modules of its own plus `compiler-common`'s
parsers, which is as pattern-heavy as Gren code gets — uses **4 join points with
10 jumps to them**, the most-jumped one three times. A 1201-module synthetic
project with `core`, `node` and `url` uses **none at all**. So duplication would
cost six extra copies of six small bodies in the whole compiler, which is
nothing, and the cliff is still there for the program that finds it.

**(b) Bind a function and call it.** `ELet [Bind j (ELam [dummy] body)] …` with
an `ERecord []` argument, since Gren's unit is the empty record. Expressible
today with no specification change, and it turns a jump into a closure
allocation and a call unless every backend recognizes the pattern — which means
the IR says "closure" where it means "jump", and each backend has to un-say it.
That is the shape of thing C2 exists to avoid: arity is explicit, patterns are
preserved, type and witness abstraction are their own nodes, all so that a
backend reads a fact instead of recovering it.

**(c) A join point in Core.** `EJoin ![Bind] !Expr` and `EJump !Name ![Expr]`,
with the well-formedness rule that a jump appears only in tail position inside
the join's body and names a join in scope. Every backend has the construct
already: JS a labelled block and `break`, the BEAM a tail call to a local
function (which is a jump there, not a frame), C a `goto`. It is GHC's answer,
for GHC's reason — a join point you can *guarantee* compiles to a jump is worth
more than one you hope an optimizer will recognize.

**(d) Compile patterns inside each backend.** Give up C4's "output is still
Core", and let the JS backend do from `Core.ECase` what `Optimize.Case` does
today from `Can.Pattern`. The BEAM backend then redoes the analysis it did not
need, and the corpus can no longer run a program with and without the pass,
which is the *other* half of what C4 bought.

**Taken: (c), as `core.md` C15.** A node is a wire-format change (C10), and M1a
is when the wire format is still being written, so the cost of adding it is at
its lowest now and rises from here. (a) was the fallback — the measurement says
the bill is six copies — and it is not what a specification should say when
every backend already has the construct.

One thing the four options did not know, found while writing C15: **the JS
backend's own IR has no general join point.** `Opt.Case Name Name (Decider
Choice) [(Int, Expr)]` ties them to a case, with `Opt.Jump` reachable only
inside a decider. So the two Core constructors landed with the passes that
produce them, and the backend has a real jump for exactly one shape — the
tail-call pass's entry join, which is what `Opt.DefineTailFunc` already is.
Every other join is a function and every other jump a call, which is a cost in
the `Opt` hop rather than in Core. §J9.

**This does not block item 6.** The JS emitter can compile patterns internally
from `Core.ECase`, exactly as it does from `Can.Pattern` today, and keep the
decision-tree pass ahead of it as a Core→Core optimization that arrives later.
`corpus/accept/pattern-shapes` is written and passing, so whichever order the two
land in, the answers are pinned.

## J7 · How big the kernel is, and how much of it C13 has already decided — **DECIDED (D81)**

`GENG_LINK_ROOTS=exports` links from every module's exports instead of from a
program's `main`, so the answer is a property of the packages rather than of one
program. Over `gren-lang/core` 7.4.2, `node` 6.1.3 and `url` 6.0.0 — 785 exported
values, 890 reachable bindings, 91 datatypes, 164 record fields, and two mutually
recursive groups in the whole of them (`Dict.removeHelp`/`removeHelpEQGT` and
three of `Json.Decode`'s error functions):

**308 names are missing, and 298 of them are kernel functions.**

Which package wants them:

| referred to by | kernel names |
|---|---|
| `gren-lang/core` | 239 |
| `gren-lang/node` | 57 |
| `gren-lang/url` | 2 |

And `core`'s 239, by kernel module:

| kernel module | names | what C13 says it becomes |
|---|---|---|
| `String` | 34 | thirteen `str_` primitives plus Geng source |
| `Json` | 32 | **Geng source, all of it** |
| `Array` | 32 | seven `arr_` and seven `tr_` primitives plus Geng source |
| `Crypto` | 29 | hashing — **Geng source, all of it** |
| `Math` | 21 | **Geng source**: the fdlibm port (A9) |
| `Bytes` | 18 | eight `bytes_` and three `bt_` primitives plus Geng source |
| `Stream` | 16 | the scheduler's, with `task_`/`source_` (D71) |
| `Basics` | 13 | numeric primitives plus Geng derivations |
| `Utils`, `Bitwise` | 8 each | `eq`/`lt` and the bit primitives, plus Geng |
| `Scheduler`, `Platform` | 8, 5 | `task_`, `source_`, and the runtime |
| `Regex` | 6 | nothing in C13 — `Regex` is not in `core`'s API |
| `Time`, `Debug` | 3 each | the mandatory effects and `debug_log` |
| `Char`, `Process` | 2, 1 | `char_to_i32`/`i32_to_char`, and the scheduler |

So the two options in item 3 are not the same size. **The `@prim` route is
smaller than 239**: C13 already sends `Json` (32), `Crypto` (29) and `Math` (21)
to Geng source, which is 82 names that need no primitive and no blob — they need
`core` rewritten, which is M1b's work either way. That leaves 157 kernel names
over the primitive groups C13 has already enumerated.

Those 157 are not 157 primitives — many of them become Geng source over a
smaller set, which is corollary 1's whole point — but the magnitude is the same
as C13's own estimate of "about 150 primitives in total", counted from the types
up rather than from `core`'s references down. Two independent counts landing in
the same place is weak evidence and it is evidence: the table is not missing a
group.

**The blob route is 25 kernel modules**, `node`'s 57 names and `url`'s 2
included, and it is the only route that gets M1a's gate met without touching
`core` — because `FileSystem`'s 41 names are `gren-lang/node`'s business and
C13's rule ("a primitive exists for an operation on a type whose representation
the backend owns") does not reach them. `ffi.md`'s `@extern` is what covers those,
at M1b.

The ten non-kernel misses are all the same thing, and they are §J3 item 5's whole
surface:

    ChildProcess.command      FileSystem.subscription   HttpClient.command
    HttpServer.subscription   HttpServer.Response.command
    Node.subscription         Random.command            Task.command
    Terminal.subscription     Time.subscription

One `command` or `subscription` per effect manager, and **no ports anywhere** in
the three packages. So "lower a manager as ordinary Core" is ten bindings, not a
subsystem.

### The third way: the kernel is the build system's, not the IR's

Both options in item 3 assume the backend can only learn about kernel JavaScript
through Core. It cannot only learn it that way, and it does not have to: the
chunks are in the `Opt.GlobalGraph` the builder already hands to `Generate`, put
there by `Gren.Kernel` from `core`'s `Gren/Kernel/*.js`. A Core-based emitter can
read Gren code from Core and kernel chunks from that same graph.

That is not the blob option in disguise. The blob option puts JavaScript inside
the IR's program representation, where a second frontend and every non-JS backend
would have to carry it; this leaves it where it already is — in the build system,
per backend, which is exactly where `ffi.md`'s splicer lives. **Core stays clean,
`core` stays untouched, C13's `@prim` table stays M1b's work, and M1a's gate
becomes reachable without any of the three.**

Two caveats, both measured, both small:

1. **Kernel JavaScript calls back into Gren**, so the linker's roots must include
   what it calls or DCE will drop it. Across the 26 kernel files of `core` and
   `node` there are 123 distinct `__Module_name` references, and only **18 of them
   are Gren globals** — `Maybe.Just`, `Result.Ok`, `Dict.set`, `Json.Decode`'s
   error printer and eleven modules' worth of similar. The other 105 are
   kernel-to-kernel. `Opt.Kernel` already carries those 18 as its dependency set,
   so the linker takes them as extra roots and nothing else changes.
2. **Kernel JavaScript names record fields** — 113 distinct ones — so
   `--optimize`'s field shortening needs them in `_progFields`. Same source, same
   fix: read them off the kernel chunks.

**Taken: the third way, as `core.md` C16.** Item 3 is still a decision and it is
no longer on M1a's critical path; what it decides is *when* `core` stops having
a kernel at all, which is `portable-core.md` and `ffi.md` F7's business at M1b.
C9's table gains the row that says so: `Kernel`/`VarKernel` are not inherited
into Core and not carried beside it either. The two caveats above are the
Core-native emitter's obligations, not the IR's.

## J8 · Step 2, done: the JS backend reads Core

The emitter turned out not to be an emitter. `Generate.JavaScript` is good code
that already handles minification, source maps, three output shapes and every
kernel splice; what it reads is an `Opt.GlobalGraph`. So the shortest honest
route to "the JS backend reads Core" is to build that graph's **value
definitions** from Core, and leave the rest of the graph — constructor, kernel,
effect-manager and port nodes, the record-field census, and each root's `main` —
where they are.

`Generate.FromCore.redefine` does exactly that, behind `GENG_JS_FROM_CORE=1`.
Every definition's *body* then comes from Core: every expression, every literal,
every pattern.

**It runs.** Compiling a 1201-module project through Core and through
`Optimize.*` gives the same answer, in both dev and `--optimize` mode, and the
JS is within 0.8% of the same size (215,683 against 213,909 bytes at dev;
`--optimize` from Core is 213,610). The whole corpus is answered identically by
both paths — see the `geng-core-js` target below — and a compile costs about 3%
more, which is two pipelines running rather than one.

Three things it does differently, on purpose, all of them documented in the
module:

- **Pattern matching is naive**: alternatives are tested in source order as a
  right-nested `Opt.Chain`. A shared test is repeated and *no branch body is ever
  duplicated*, which is worth noticing next to §J6 — a naive matcher needs no
  join points at all, so that decision is about the optimization and never about
  correctness.
- **No tail-call rewriting** (§J3 item 4). Deep self-recursion in Gren source
  grows the JS stack where it did not before.
- **Recursive groups become ordinary definitions**, because Canonical rejects
  value cycles and a function body does not run until it is called.

One thing it does *not* do is compute a definition's dependencies from Core
alone. It unions them with the dependencies of the node it replaces, because a
`main` whose type is a `Program` has a generated flags decoder hanging off its
definition node — `Optimize.Module` passes it in as `mainDeps` — and Core does
not carry the decoder. Without that union the program refers to a `Json.Decode`
function nobody emitted, which is how the omission announced itself. The cost is
that the dependency sets are a superset, so this is not yet evidence that the
Core walk is complete; measuring the difference is on the list. **§J10 measured
it, and the union is now `main`'s alone.**

### The gate

`./harness/run.py -t geng-core-js` — the same fork, the same corpus, the JS
built from Core. It is a target rather than a claim, and the corpus is now
51 case-runs over three targets with none failing.

Every case that passes on `geng-hs` passes on `geng-core-js`, and every case that
diverges diverges identically — which is why the nine `divergence.txt` files now
name the new target too. They have to be edited by hand, and that is the point:
`harness/README.md` says a target not listed is not excused, so adding a backend
means looking at every divergence it inherits.

## J9 · Steps 3 and 4, done: the two passes, and what they cost

`Core.Pass.Case` and `Core.Pass.TailCall`, behind
`GENG_CORE_PASSES=case,tailcall`. Off by default, because C11 gives M1a's
pipeline no passes and C4 makes the first one optional in the first place; the
switch is what lets the corpus run the same programs both ways, which is C12's
obligation on `accept/pattern-shapes`.

### What the decision-tree pass had to do differently

It is `Optimize.DecisionTree`'s algorithm — the SML/NJ heuristics from Scott and
Ramsey — with `Core.Pattern` in place of `Can.Pattern` and Core in place of a
decider. Three differences, and all three come from the same fact: **Core has no
accessor for "argument 2 of that constructor"**, so the pattern that tested the
constructor is what names its arguments.

- **A path is only tested once something has bound it.** `Optimize.DecisionTree`
  may test `root.a.b` before knowing what `root` is: reading a field of the
  wrong constructor gives `undefined` in JavaScript and the test simply fails.
  Core has no such reading and the BEAM would not tolerate it either, so
  `pickPath` chooses among *bound* paths and each edge binds the children below
  it. That is one line of filtering and it is the whole difference between a
  decider over accessors and a tree of cases.
- **A single edge that covers the type is not collapsed away.** Stock drops a
  node that decides nothing; here that node is what *binds* the values under it,
  so a single-constructor type or a record becomes a one-alternative `ECase` —
  which no backend emits a test for, since the last alternative of a case never
  needs one.
- **A leaf rebinds the branch's own variables from the scrutinee**, with every
  test in the pattern replaced by a wildcard, exactly as `Optimize.Case` emits
  `Opt.Destruct`ors rooted at the scrutinee. A branch that binds nothing gets no
  wrapper at all.

One thing C2 forced that the original never had to think about: **binders carry
types**, and a pattern does not record them. The types of a constructor's
arguments come from the datatype declaration instantiated with the scrutinee
type's arguments, so the pass takes the program's datatype table and does a
substitution.

### What the tail-call pass turned out to be

§J3 item 4 called it "a specification question as much as an implementation
one": a new node, an annotation on `Bind`, or recognition inside each backend.
It is none of them. **A loop is a join point** — a function whose body is a join
over its own parameters, entered once with them — so C15's node, taken for
decision trees, is also C9's "loop form", and the pass is a rewrite with nothing
new in the IR (D82).

Tail position runs through `ELet`, `ELetRec`, an `ECase`'s alternatives and
fallback, and both halves of an `EJoin`: a jump is in tail position, so what a
join's body evaluates to is what the function returns. A self call anywhere else
stays a call, and the definition is still there to be called.

### The evidence

- **The corpus, twice.** `geng-core-js` and `geng-core-js-passes` answer all 17
  case-runs identically — the same 7 passes, the same 9 known divergences, the
  same skip — which is C4's "backends that skip it lose nothing", measured.
  `accept/pattern-shapes`, 29 rows of pattern forms, is the case that matters.
- **A 200,000-deep self recursion** (`bench/deep-tail-recursion`) returns
  20000100000 through the `Optimize` path and with the passes on, and is
  `RangeError: Maximum call stack size exceeded` on the Core path without them.
  The generated function is `countDown: while (true) { … continue countDown; }`,
  which is what the `Optimize` path emits too.
- **A join point, on purpose.** `bench/deep-tail-recursion/src/Joins.gren` has a
  branch reached from two leaves of the tree; the pass binds it once and the
  backend emits `var $j1 = function($jarg) { return 2; }` entered from both,
  rather than two copies of the body.
- **`--optimize` agrees**, and the Core goldens do not move: C11's golden
  compares *pre-pass* Core, which is exactly what it still sees.
- **16 unit tests**, eight per pass, over the shapes each promises: one level of
  test per case, a single-constructor type kept as a destructuring, a body
  reached twice bound once, a tail call found inside a case alternative and
  inside a `let`, a non-tail self call left alone, a partial application left
  alone.

### What it costs

Whole-program JavaScript, dev mode, for the two bench programs:

| | `Main` | `Joins` |
|---|---|---|
| `Optimize` path | 97,832 | 97,427 |
| Core, no passes | 99,425 | 99,175 |
| Core, both passes | 101,144 | 101,131 |

About **1.7% more bytes**, and that is the expected direction rather than a
disappointment: a naive right-nested chain is *smaller* than a decision tree
because it repeats tests instead of duplicating structure, and what the tree
buys is tests not performed. Programs this size cannot show that, and the
honest reason to have the pass is that C4 promised it and C15's node needed a
producer.

The other cost is one closure per join that is not a function's entry, because
`Opt` has no general labelled block. That is the `Opt` hop's, not Core's, and
item 6's successor — a Core-native emitter — is where it goes away.

## J10 · What the dependency-set union was covering for

§J8 shipped `keepDeps`, which unions the replaced node's dependencies into the
ones the Core body reaches, and said the plain thing about it: a superset is not
evidence. A dependency the Core walk failed to find would have been supplied by
the old node, the corpus would have passed, and nobody would know.

So the difference is now measured rather than assumed. `GENG_DEPS_GAP=<file>`
asks `Generate` for it — for every definition Core supplies, what the replaced
node depended on and Core did not, and the other way round — and
`harness/deps-gap.py` runs that over every accept case and **fails if anything in
the difference is unaccounted for**. It does not need `GENG_JS_FROM_CORE`: it
compares two dependency sets and changes neither.

Across the corpus that is up to 971 definitions per case, almost all of them
`core`, `node` and `url` rather than the case — 46 modules of real library code,
which is the only reason a 30-line corpus case can say anything about this.

### What the union was adding

Five things, and only one of them was a hole.

**1. The kernel `Utils` module, behind a character literal.** A `Char` is a
one-character JavaScript string wrapped by `_Utils_chr` in dev mode, so a literal
one costs a whole kernel chunk — that being the granularity `Gren.Kernel`
splices at. `Optimize.Expression` records it with `registerKernel Name.utils`;
Core has a character literal and no idea it costs a kernel module. **A genuine
hole**, and the only one: nothing in the Core said the emitted JavaScript would
name `_Utils_chr`.

*This particular instance is gone as of 2026-09-12: a `Char` is a codepoint
(C8, `m1b-str.md` §T12), so a character literal is a number and names nothing.
The hole is not — what it was about is a backend reaching for a kernel module
that no Core node mentions, and the answer stays whatever this section decided.
`_Utils_chr` is simply no longer an example of it, and the subsection at the end
of this one is where its probe went.*

**2. `Basics.identity`, behind an unboxed constructor.** One constructor with one
field is `Can.Unbox`, and under `--optimize` an unapplied constructor *is* the
identity function — `Generate.JavaScript.Expression` emits a reference to
`Basics.identity` for an `Opt.VarBox` in `Mode.Prod`. `Optimize.Names` records it
in `registerCtor`; Core did not. **Not a hole**, and the reason is structural: a
definition that names the constructor depends on the constructor, whose node is
an `Opt.Box`, and `Generate.JavaScript` pulls `Basics.identity` in when it emits
one. No program can lose it.

*And the fork does not make the reference at all, which is a stronger statement
than "not a hole" and was decided on other grounds:
`Core.Lower.Expression` eta-expands a constructor used as a value, so every
`ECtor` is saturated, and `Generate.CoreJS.Expression.ctorDefinition` writes the
identity function out inline rather than naming `Basics.identity` — so that a
constructor definition refers to nothing and needs no place in the link order.
The dependency this item is about cannot arise here.*

Both are now recorded, by `Generate.FromCore.need`, and both unconditionally —
the graph is built once and the mode is chosen after it, which is exactly what
`Optimize.Names` does. Recording the second one is not belt and braces; it is
what makes the check an **equality** rather than a difference nobody reads.

**3. The kernel `Array` module, behind an array literal** — 1382 definitions, the
largest single entry. `Optimize.Expression` registers it at every array literal.
The emitter does not use it: `Opt.Array` is a JavaScript array literal and names
nothing from the chunk. Stock over-approximates and Geng does not.

**4. `Basics.True` and `Basics.False`** — 977 between them. Both paths compile a
boolean to a JavaScript literal, so neither refers to the enum node
`Optimize.Module` made for it. `Generate.FromCore.deps` excludes them on purpose
and goes on doing so. Stock over-approximates again; the two dead `var`s it emits
are the whole consequence.

**5. `main`'s flags decoder.** `Json.Decode.succeed` and what it reaches, on one
definition per program. The thing `keepDeps`'s comment always said it was for,
and now the only thing it does: `keepDeps` applies to `main` and nothing else
(`Name._main`), so outside `main` the Core path's dependency sets are the Core
path's own.

### What the Core walk records and the old pipeline does not

The measurement runs both ways, and this direction is larger: 225 definitions,
7097 constructor references and 210 cycle members.

- **Constructors named only by a pattern.** `Array.all` matches on `Just` and
  `Nothing`; `Core.Refs` records both, `Optimize` records neither, because a
  pattern test reads a tag and never calls the constructor. Core keeps
  constructor functions alive that nothing calls. Harmless — a dead `var` —
  and left alone: `Core.Refs` is the *linker's* walk as much as the backend's,
  and splitting a constructor reference by position is work for the Core-native
  emitter (item 3), not for the `Opt` hop.
- **Cycle members rather than cycle groups.** The old pipeline puts every
  member's dependencies on the group and gives each member a `Link`; Core
  defines each member on its own, with its own. Different granularity, both
  correct, and the Core one is tighter. It is also why the measurement follows
  a `Link` to its group before comparing — without that, every recursive
  definition looks like a difference and the real ones are lost in them.

### The evidence

- **`./harness/deps-gap.py`** over all 15 accept cases: every dependency the
  union adds is `main`'s, a cycle member's siblings', or one of the two
  over-approximations above. Nothing else, which is the assertion the script
  makes and fails on.
- **The corpus, in both modes.** 68 case-runs pass with `keepDeps` narrowed to
  `main`, and `./harness/run.py --optimize` is new here for a reason: prod mode
  is where an unboxed constructor becomes `Basics.identity` and where a missing
  dependency would show up as a `ReferenceError` rather than as a wrong answer.
  A backend change tested only in dev mode has been half tested.
  (One case needed a second recorded line: `Mode.Prod` throws a link to a hints
  page where dev mode throws a sentence, on every target, so
  `accept/int-mod-by-zero` records both.)
- **Two probes that failed to break**, and the subsection at the end of this
  one is their write-up: neither name can be lost by any program those probes
  could be made into, which is how the second item above stopped being a hole.
  They lived in `bench/dependency-gap`, which was deleted 2026-09-12.
- **The Core goldens do not move**, since none of this touches the Core.

### What it leaves

`keepDeps` is now four lines that apply to `main`. It goes away entirely when
ports and effect managers are lowered (§J3 item 5) — the flags decoder is
`Optimize.Port`'s work, and that is the same body of work.

### The two probes, and what became of them

`bench/dependency-gap` held two programs written to make a missing dependency
*visible* — `Unboxed.gren`, an unboxed constructor used as a value under
`--optimize`, and `Chars.gren`, a character literal in a program that reached
the kernel `Utils` module no other way. Each was the smallest program that names
the thing and, as far as a `main : String` on the node platform allows, nothing
else that would reach it. **The directory was deleted 2026-09-12**; this is its
write-up, and the answer it gave is the reason both items above say what they
say.

Both programs ran, and both ran before `Generate.FromCore` recorded either
dependency — which is the result and not a disappointment:

- **`Basics.identity` was never missing**, for the structural reason item 2
  gives: the route from a definition to the identity function goes through the
  constructor's own node.
- **The kernel `Utils` module was never missing *here*, and the probe could not
  make it be.** Replacing `'x'` with `"x"` left the emitted JavaScript defining
  `_Utils_chr` anyway, because every program that links `core` reached that
  chunk through equality, comparison or append. That was a fact about the
  programs rather than about the compiler, so the dependency was recorded
  regardless: the emitter named `_Utils_chr` and something had to say so.

What carries the two names now is `Core.Program.link` — `Basics.identity`
through `ctorDefinition`, and a kernel chunk through the edges C16 puts in the
linker's input — and what *checked* the two dependency sets against each other
was `harness/deps-gap.py`, which went with `Generate.FromCore` at §J18.

So the directory was deleted rather than repaired, and three things had to be
true at once for that to be the right answer:

1. **The comparison it served has one side.** §J18 retired the pipeline that
   disagreed, and the check went with it.
2. **Both examples are spent, for unrelated reasons.** A character literal is a
   number (§T12) and names no kernel module; the fork's `ctorDefinition` never
   refers to `Basics.identity`.
3. **It could not be built.** Its `gren.json` named the published
   `gren-lang/core` 7.4.2, which the fork's frontend rejects — `Basics` there
   declares `number`, which D144's `Num` class replaced. Measured 2026-09-12,
   and it is not the only `bench/` project in that position; `open-items.md`
   registers the rest.

A record that cannot run and no longer illustrates its point is worse than the
sentence it was evidence for. The sentence is this section: a dependency the
emitter needs and the linker does not record is a way for a program to break,
and the way to find one is to compare two sets rather than to reason about one.

## J11 · Step 5, done: effect managers are Core — **DECIDED (D83)**

§J3 item 5 was the last thing a linked program was short of. Ten names —
`Task.command`, `Time.subscription` and eight more — were `MissingValue` in
every link summary, because an `effect module` becomes a manager node with no
Core counterpart at all. The JS backend never noticed: it still had the node,
and the corpus passed. `Core.Program` noticed, which is the point of having it.

### What a manager turned out to be

Item 5 sketched the answer as "lower a manager as ordinary Core (`$fx$` is a
record of functions)". Half of that survived building it.

`_Platform_createManager(init, onEffects, onSelfMsg, cmdMap, subMap)` does
return a plain record, so a manager *is* made of ordinary things. But two things
about it are not values:

- **Nothing refers to `$fx$`.** The old pipeline keeps it alive with a graph
  edge — `command` is an `Opt.Link` to it — and a Core binding nobody names is
  dropped by DCE. Core has no way to say "evaluate this for its effect" and
  should not gain one.
- **The record is the runtime's, not Gren's.** Its fields are `__init`,
  `__onEffects` and the rest, named by the kernel preprocessor. Writing them in
  Core would be Core asserting a JavaScript object layout.

So the split is different from the sketch, and `core.md` C17 (D83) records it:

- **`command` and `subscription` are ordinary bindings**, and their body is
  `Platform.leaf "<module>"`. `_Platform_leaf` closes over the module name and
  reads nothing else, so this is not a re-encoding of the value — it is the
  value. They carry the type `Type.Constrain.Module.letCmd` gives them, with
  `msg` for the variable a fresh one stands for there.
- **`_moduleManager` is a declaration**: the kind, the entries, and the four or
  five functions. Each backend assembles what its runtime wants from them.

### The rule that keeps a manager alive

Reaching `Task.command` is what makes the `Task` manager live. `Core.Program`
implements that as **edges from each entry to the five functions**, not as a
separate root set, and the difference matters: a runtime registers a manager at
load time by *reading* those five names, so they have to be emitted before the
entry is. An edge says so and a root set does not. `_progManagers` then reports
the managers whose entries were reached, which is what a backend registers.

### What the JS backend does with it

`Generate.FromCore` emits an `Opt.Link` to `$fx$` for an entry binding rather
than the Core body. `Generate.JavaScript` already emits
`var $Task$command = _Platform_leaf('Task')` as one of the manager node's own
statements, next to the `_Platform_effectManagers` assignment; emitting the Core
body as well would declare the same `var` twice, and dropping the link would
leave the manager registered nowhere. A Core-native emitter has no manager node
to link to and uses the body. Both produce the same JavaScript, which is the
test of whether the lowering is honest.

### The evidence

- **No `value` line is left in any link summary.** Every `missing` entry across
  the fifteen `harness/core-golden/link/*.txt` goldens is now `kernel`, which
  C16 already decided stays in the build system. That is item 5's whole
  criterion, and it is a golden rather than a claim.
- **`bench/effect-managers`** — a program the corpus cannot hold, since a case
  is `module Case exposing (results)` with no effects in it. It reaches three
  managers (`Random` and `Task` by `command`, `Time` by `subscription`) and
  prints the same line through all eight builds: the `Optimize` path, Core, Core
  with both passes, and stock, each in dev and `--optimize`. Its link summary
  reports `managers 3` and no missing value.
- **Six unit tests** in `tests/Core/ProgramSpec.hs`, including the two things no
  program can show: that the five functions are ordered *before* the entry, and
  that an `Fx` manager takes both entries and both maps. **No package in
  existence declares an `Fx` manager** — eleven `effect module`s across `core`
  and `node`, every one of them `command` or `subscription` — so a unit test is
  the only thing that reaches the shape.
- **The corpus, unchanged**, in both modes: 68 case-runs, no failures. The
  managers were already being emitted correctly; what changed is that Core now
  says so too.

### What was deliberately not done here, and is done in §J12

**Ports.** The argument for leaving them was that `Optimize/Port.hs` is a
subsystem rather than a shape and that **no package M1a builds against declares
a single one** — §J7 counted them and found zero across `core`, `node` and
`url` — so a lowering would be written with nothing exercising it before
`portable-core.md` P3 deletes the mechanism at M1b.

What that argument was missing is that the thing absent was a *program*, not a
reason, and `bench/ports` is now that program. §J12 and `core.md` C18 (D84) are
the result, and the split they arrive at is this section's: a port's converter is
ordinary Core, and only the runtime call around it is not.

## J12 · Step 5's other half, done: ports are Core — **DECIDED (D84)**

§J11 closed the ten dangling names an `effect module` left and said what it was
not doing: ports. `Core.Lower.Module.unloweredEffects` still reported one, the
per-module dump still carried a `-- not lowered:` trailer, and the reason given
was that nothing declared a port so nothing would exercise a lowering.

That reason was about the *evidence*, not about the work, and the way to answer
it was to write the program that was missing. `bench/ports` is that program.
`core.md` C18 (D84) is the decision it produced.

### What a port turned out to be

Two halves, in different places, and §J3 item 5's mistake about managers was the
mirror image of the mistake available here.

**The converter is ordinary Core.** `Optimize/Port.hs` derives a JSON encoder or
decoder from the payload type, and every line of it is an application of an
ordinary `core` function. `Core.Lower.Port` is that file against `Core.AST`,
about the same length, and the only thing it needed that the original did not is
a type on every node — written down rather than solved, since the expression has
no source to have been inferred from.

**The call around it is not.** Two things make it impossible to write as a Core
expression, and both are facts about the emitted JavaScript rather than
preferences:

- `_Platform_incomingPort(name, converter, isBytes)` is a **raw uncurried
  function**. It has no `F3` wrapper, so `A3(...)` — which is what `Opt.Call`
  emits for a three-argument call — falls through to `f(a)(b)(c)` and crashes.
  The dedicated `Opt.PortIncoming` node exists because no ordinary application
  compiles to that call.
- An input-less task port is
  `_Platform_taskPort('ticks', null, decoder, false, false)(null)`. **Two
  JavaScript `null`s**, one meaning "no encoder" and one meaning "no input".
  Neither is a Gren value.

So a port is a declaration: `Core.AST.Port` names the direction, the bytes flag
and the converters, `PortTask` carries the missing input as a `Maybe`, and
`Generate.FromCore.definePort` builds the same `Opt` node `Optimize.Module`
built — from a different converter.

### The rule a port does not need

A manager needed one: nothing refers to `$fx$`, so §J11 gave `Core.Program` an
edge from each entry to the five functions. A port needs nothing, because a
program refers to a port by *name* and the declaration defines that name. The
linker treats it as a definition site whose dependencies are the converters'
references, orders it with the bindings, and drops it when nothing reaches it.

`Core.Lower.Module.unloweredEffects` is deleted, and so is the `-- not lowered:`
trailer in the per-module dump. Its answer is now always empty, and a function
that always answers nothing is worse than no function: it reads as though
something is still being checked.

### The evidence

- **`bench/ports`** — six ports, and between them every branch of
  `Core.Lower.Port`: a record payload with a field of each JSON type on the way
  out, the same on the way in with `Array (Maybe Float)` nested twice, `Bytes`
  in both directions, and both task-port shapes. Eight builds — the `Optimize`
  path, Core, Core with both passes, and stock, each in dev and `--optimize` —
  print the same line, and the line has a field in it from every port.
- **The link summary reports `ports 6` and no `missing` line of kind `value`.**
  §J11 got the `value` count to zero for programs that declare no port; this is
  the other half, and it is the same golden rather than a claim.
- **`GENG_DEPS_GAP` over the bench** measures the two pipelines' dependency sets
  for each port node. Five of the six agree exactly. The sixth differs by one
  thing and only one:

  ```
  author/project:Main.fromHost was port
    only-old  ctor     gren-lang/core:Maybe.Just
    only-old  ctor     gren-lang/core:Maybe.Nothing
    only-old  define   gren-lang/core:Json.Decode.map
    only-old  define   gren-lang/core:Json.Decode.null
    only-old  define   gren-lang/core:Json.Decode.oneOf
    only-core define   gren-lang/core:Json.Decode.nullable
  ```

  which is the one deliberate difference: `core` defines `nullable` as
  `oneOf [ null Nothing, map Just d ]`, so the Core lowering names the function
  where `Optimize/Port.hs` inlines its body. It names it because a module being
  lowered cannot know `Maybe`'s constructor tags, and `ECtor` needs one.
- **Six unit tests** in `tests/Core/ProgramSpec.hs`, for the parts a running
  program cannot show: that an unreached port is dropped, that the edge to the
  converter is what keeps the encoder alive, that a port is ordered after its
  converter's dependencies, that a port is not a `MissingValue`, and that a task
  port takes one converter or two according to whether it has an input.
- **The corpus and the Core goldens, unchanged.** Nothing in `core`, `node` or
  `url` declares a port, so every per-module golden is byte-identical and the
  only movement in the link goldens is one new `ports 0` line. That is the check
  that the lowering costs nothing where there is nothing to lower.

### What it found upstream

Stock 0.6.6 can emit a port's `var` *above* the kernel `var
_Platform_effectManagers = {}` that the port registers itself in, because
`Optimize.Module.addPort` records only the converter's dependencies and not the
kernel module the generated call lands in. When the traversal goes that way the
bundle throws on load, before anything calls `init`.
`docs/upstream/compiler-a-port-is-emitted-before-its-kernel.md` is the report and
`bench/ports/src/Ordering.gren` is the reproduction; the fork carries the fix on
both paths, because a program that trips it never reaches either pipeline's
output. On the Core path the edge is added by the JS backend rather than by the
lowering, which is C16 exactly: which kernel function a port's call lands in is
the backend's business and Core names none.

### What this closes

M1a's Core now expresses everything a module can declare. The list of things it
carries beside Core is one item long and it is a decision rather than a gap:
kernel JavaScript, which C16 (D81) put in the build system on purpose. What is
left of §J3 is item 6's successor — dropping the `Opt` hop — which M1a's
criterion does not need.

---

## J13 · The linker learns the kernel, and finds it was under-linking

Dropping the `Opt` hop means a JS emitter that reads `Core.Program.link`'s output
and nothing else. Four bills come due at once when it does, and C16's two
measured obligations are the first of them — so they are paid first, and paying
them turned out to change the linker rather than the emitter.

### What crosses, and what does not

`Core.Program.link` takes one `Kernel` per kernel module:

    data Kernel = Kernel
      { _kernelGren    :: Set Core.QualName   -- Gren names its JavaScript calls
      , _kernelKernels :: Set Name            -- kernel modules it splices
      , _kernelFields  :: Set Name            -- record fields it names
      }

Three sets of names, and no JavaScript. `Generate.kernelInfo` builds them from
the chunks the builder already holds, which is C16 in one function: the code
stays in the build system, the names cross into the linker, and Core is not
asked to carry either. A kernel module becomes a node in the graph under the
same `gren/kernel:Module.$` name `AST.Optimized.toKernelGlobal` gives it, reached
as a whole — one chunk list, spliced or not — and ordered among the bindings and
the ports by C14's rule like anything else.

One thing the build system cannot decide and the linker therefore does: **which
of those Gren names are constructors.** `Maybe.Just` and `Result.Ok` are two of
the 18, a constructor is not a binding, and whether a name is one is a fact about
Core. Hand them over undistinguished and `Just` is a `MissingValue` and `Maybe`
is a datatype nothing keeps alive.

### What it measured

The link goldens are the measurement, and they moved a long way. Over the 15
corpus cases, before → after:

| | bindings | recursive groups | datatypes | fields | kernel modules | missing |
|---|---|---|---|---|---|---|
| total | 758 → 1322 | 0 → 45 | 76 → 242 | 240 → 667 | 0 → 212 | 348 → 698 |
| a typical case (`int-wrapping`) | 48 → 88 | 0 → 3 | 5 → 16 | 15 → 44 | 0 → 14 | 25 → 49 |

**The linker was under-linking by about 40%**, and that is the finding rather
than the field count. Every corpus case needs some 37 more bindings than a walk
over Core alone reaches, because `Json.Decode.errorToString`, `Dict.set`,
`Bytes.Encode.write` and the rest are called from JavaScript and from nowhere
else in the program. A backend that emitted `_progBindings` as it stood would
have produced a bundle referring to names nobody defined — and the reason nobody
noticed is §J8: the `geng-core-js` path takes its *reachability* from the
`Opt.GlobalGraph` and only its definition *bodies* from Core, so the linker's
answer has never yet been the one that decides what is emitted. It is about to
be.

Two smaller results in the same table:

- **No `MissingValue` and no `MissingDebug` appeared.** Every Gren global the
  kernel names is one Core defines, which is §J7's first caveat closing rather
  than merely being paid.
- **Three recursive groups per case, where there were none**, and each one mixes
  kernel modules with Gren bindings: `Array`/`Debug`/`Utils` with `Array.length`,
  `Dict.keys` and `Set.toArray`; `Bytes` with `Bytes.Encode.write`; `Json` with
  `Json.Decode.errorToString`. They are real cycles and they were always there —
  Gren calls the kernel, the kernel calls Gren back — and the old pipeline breaks
  them by emitting depth-first and letting `var` hoisting sort it out, which
  works because every member is a function. C14's grouping states them instead of
  breaking them, which is what an emitter that has to order a whole program needs.

### One list, in one order

`_progLinked` is the output that follows from all of this: every binding, port
and kernel module in link order, as one list.

    data Linked
      = LBind !QualName !Bind
      | LPort !ModuleName.Canonical !Port
      | LKernel !Name

`_progBindings`, `_progPorts` and the new `_progKernels` are views of it. Three
lists a backend has to re-merge is how `compiler#387` happens — a port emitted
above the kernel module it registers itself in — and the ordering between the
three kinds is the whole content of that bug. Stating it once is cheaper than
being careful three times.

### What is not done

The link summary is still only a dump: nothing generates code from it yet, so
the corpus is unmoved (68 case-runs, same answers) and only the link goldens
change. The remaining bills of §J3 item 6's successor are §J4's string encoder,
the join point that stops costing a closure, `Opt.Link`'s shortcut, and the port
call the emitter has to assemble from `Core.AST.Port` itself.

---

## J14 · `main` is Core, and `keepDeps` is gone — **DECIDED (D85)**

The second bill. An emitter that reads `Core.Program` and nothing else needs a
program's **entry point** from Core, and Core did not have one: `Opt.Main` is
built by `Optimize.Module` from `main`'s type, and for a
`Program flags model msg` it carries a flags decoder that `Optimize.Port`
generated.

That gap had a name in this document already. §J8's `keepDeps` unioned the old
node's dependency set into the Core one — for `main`, and after §J10 for `main`
alone — because "a `main` whose type is a `Program` has a generated flags decoder
hanging off its definition node and Core does not carry the decoder". D85 makes
Core carry it, and `keepDeps` is deleted.

### It cost nothing to write

`Optimize.Port.toFlagsDecoder` is *defined* as `toDecoder`. Flags arrive from the
same JavaScript an incoming port's payload does and are checked by the same
`Effects.checkPayload`, so the flags decoder **is** a port decoder, and
`Core.Lower.Port` had already been written against `Core.AST` for C18. The whole
lowering is one call to it, and the classification beside it is
`Optimize.Module.addDefHelp`'s three cases with the errors removed — that
function has already run and already rejected every other shape by the time the
lowering sees the module.

`MainString` and `MainHtml` carry nothing at all. Which kernel module a runtime
enters through — `Node` for one, `VirtualDom` for the other — is the backend's
knowledge and not Core's, the same division C16 draws for a chunk and C18 for a
port's constructor call. The JS backend supplies it in two places: as extra edges
on the `main` node (`Generate.FromCore.mainDeps`) and as extra link roots
(`Generate.coreRoots`), because nothing in a program refers to a kernel module a
runtime enters through and the program does not run without it.

### What it measured

**`harness/deps-gap.py` no longer excuses `main`.** It used to: `is_main` was one
of three things the check accounted for, and it existed because the union was
doing real work there. With the decoder in Core the excuse is removed rather than
left behind passing, and the check still passes — over 15 corpus cases and up to
981 definitions each, every dependency the old pipeline records and the Core walk
does not is one of the three named over-approximations (`Basics.True`,
`Basics.False`, the kernel `Array` module behind an array literal) or a cycle
member widened by its siblings'. **The two pipelines now agree about `main` as
exactly as they agree about everything else**, which is the thing §J10 could not
say and could not test.

The link goldens gain a `mains` line and one binding — `Json.Decode.succeed`,
which the harness runner's `Program {}` flags decode to — and one more kernel
miss with it.

### The program that runs it

`bench/flags`, for the reason `bench/ports` exists. **The corpus cannot exercise
a flags decoder**: a case is `module Case exposing (results)` with no effects in
it, and `harness/run.py` wraps it in a `Node.SimpleProgram`, whose flags are
`{}`. The decoder every corpus run exercises is `Json.Decode.succeed {}`, which
would pass whatever it had been lowered to.

So `bench/flags` is a `Platform.worker` with ten flags — one per branch of
`toDecoder`, including a record, a record inside an array, a raw `Value`, and a
`Maybe` on **both** sides, present and null, which is the branch where the two
lowerings deliberately differ (§J12). It sends what it decoded straight back out
through a port and the host compares that against what it sent, so a field
decoded into the wrong shape is a diff rather than a silent success. Eight
builds — `Optimize`, Core, Core with both passes, and stock, each in dev and
`--optimize` — print the same line.

`harness/core-golden/probe/main-program` is the other half: a probe whose golden
pins what the declaration and its decoder *look like* in Core, since no corpus
case and no dependency module has a `main` with flags worth decoding.

### What is left

One thing Core does not carry, and it is C16's decision rather than a gap: kernel
JavaScript. What is left of the emitter is the emitter — §J4's string encoder
(written, shared, and now with the U+FFFF case as a unit test), the join point
that stops costing a closure, `Opt.Link`'s shortcut, and the port and `main`
calls assembled from the declarations.

---

## J15 · The `Opt` hop is gone

`Generate.CoreJS` reads `Core.Program.link`'s output and writes JavaScript.
Behind `GENG_JS_NATIVE=1`, with `geng-core-native` and
`geng-core-native-passes` as the two new corpus targets. **102 case-runs over
six targets, none failing**, and every bench answers the same on all four
variants of the new path.

### There is no graph walk in it

`Generate.JavaScript` is a depth-first traversal from each root's `main` that
emits a node the first time it reaches one. That traversal answers two questions
at once — what is reachable, and in what order — and the order it produces is a
property of the walk rather than of the program. `compiler#387` is what that
costs when it goes wrong.

The linker has already answered both (§J5, §J13), so the emitter is a fold over
`_progLinked` and nothing else. What that leaves in the module is: a definition,
a port, a kernel splice, a constructor, a manager registration, and the export
trie.

### What it does differently, and why

- **A join point is a jump.** `EJoin` is a labelled block and `EJump` is a
  `break` or a `continue`, where `Generate.FromCore` compiles the join to a
  function and the jump to a call. That was `Opt`'s limit and never the IR's —
  C15 said so and §J6 measured it — and it is the one thing on §J13's list that
  makes the output *smaller*: with both passes on, `bench/deep-tail-recursion`
  is 100,977 bytes against the hop's 101,044.

  A join needs **two** labels, which is not obvious and is how the scheme was
  got wrong first: a jump from the scope body goes *forward*, past the block, and
  a jump from the join's own body goes *backward*, to the top of the loop. One
  label for both makes a function's entry jump a `continue` of the loop it was
  supposed to fall into, and the program hangs. The corpus said so — two cases
  timed out on `geng-core-native-passes` and on nothing else.

- **A saturated constructor is built inline** rather than called. Core has only
  saturated `ECtor` — `Core.Lower.Expression` eta-expands a constructor used as a
  value — so the record can be written where it is used, which the old pipeline
  cannot do because it reaches a constructor through `Opt.VarGlobal`.

- **An unboxed constructor writes the identity function** instead of referring to
  `Basics.identity`. `Opt.Box` under `--optimize` is that reference, which makes
  a constructor depend on a *binding* and so gives it a place in the link order;
  writing the function out costs a few bytes once and lets every constructor be
  emitted ahead of everything else. It also removes one of §J10's two remaining
  over-approximations at the source.

- **`Opt.Link` is gone.** §J11 kept it because `Generate.JavaScript` emits
  `command` as one of the manager node's statements and reaches it through a
  link; here the manager registration is a statement of its own and `command` is
  the ordinary binding Core says it is.

- **Field shortening is alphabetical, not by frequency.** `Mode.shortenFieldNames`
  reads a frequency map and gives the shortest names to the commonest fields; the
  linker's `_progFields` is a set, because C6 wants a specified order and a count
  is a property of the JavaScript rather than of the program. Any bijection is
  correct and this one is measurably a little larger — see the table.

### Two bugs it found, both about order

Neither is in the emitter. Both are the linker being asked a question the old
pipeline never asked it, because the old pipeline's DFS answered by accident.

1. **A load-time read inside a cycle.** `Array.length` *is* `_Array_length` and
   nothing else, and it is in a recursive group with the kernel `Array` module
   that defines that name (§J13 found the group; this found what it means).
   Emitted first — which C14's by-name rule does — its right-hand side reads an
   `undefined`.

   C14's relation is "refers to", which is the right one for deciding what must
   *exist*; inside a cycle it decides nothing, and for a backend with load-time
   initialization the choice is not free. So the order **within a group** is
   C14's own algorithm run again over the *strict* relation — the globals an
   expression names outside any lambda, `Core.Refs.strictIn`. The same
   specification applied twice, and a kernel module has no strict references at
   all, which states the assumption the old pipeline's traversal was making
   silently.

2. **`compiler#387` again, on the new path.** A port's `var` landed above the
   kernel `var _Platform_effectManagers = {}` it registers itself in. The first
   attempt made the kernel module an extra *root*, which is wrong for a reason
   worth writing down: **a root says a thing is reachable and says nothing about
   when.** They are edges now — `Generate.runtimeEdges` — from each port to the
   kernel module its constructor lives in, and from a static `main` to the module
   that runs it.

   That is the second half of `Core.Program.Backend`: what the build system tells
   the linker about the target that Core deliberately does not say. Both halves
   are names, never code, which is C16 held to.

### What it costs

`bench/deep-tail-recursion/Main`, whole program including `core` and `node`:

| | dev | `--optimize` |
|---|---|---|
| `Optimize` path | 97,832 | 95,841 |
| Core → `Opt` hop | 99,325 | 97,249 |
| **Core-native** | **99,450** | **97,576** |
| Core → `Opt` hop, both passes | 101,044 | 98,917 |
| **Core-native, both passes** | **100,977** | **99,044** |

So the native emitter is within 0.13% of the hop in dev and 0.34% at
`--optimize`, and *smaller* than it once the passes are on. The `--optimize`
difference is mostly the field table: alphabetical rather than by frequency, on a
program with 44 reachable fields.

### The gate

`./harness/run.py` — six targets now, 102 case-runs, none failing. Every case
that passes on `geng-hs` passes on both native targets, and every case that
diverges diverges identically, which is why the nine `divergence.txt` files name
two more targets each. They are edited by hand on purpose: `harness/README.md`
says a target not listed is not excused, and adding a backend means looking at
every divergence it inherits.

`--optimize` is not the corpus default (`harness/run.py`'s `OPTIMIZE`), so it was
run once by hand across all six targets: same 102 case-runs, same answers.

The benches are the other half, because the corpus has no effects in it:
`bench/ports` (six ports, every branch), `bench/flags` (ten flags, every branch
of the decoder), `bench/effect-managers` and `bench/deep-tail-recursion` all
answer identically on the native path, in dev and `--optimize`, with and without
the passes. `bench/ports/src/Ordering.gren` — the `compiler#387` reproduction —
loads.

### What is left

The switch. Both pipelines are still in the binary, which is what makes the
corpus a differential test; `Optimize.*`, `AST.Optimized` and
`Generate.FromCore` come out when the Core path answers everything, and that is
a deletion rather than a piece of work. `Generate.JavaScript` stays until the
REPL reads Core too.

*It was not quite a deletion. §J16 is the three things the native path was still
reading out of the old pipeline's graph, none of which was a fact about the old
pipeline.*

## J16 · The native path stops reading the old pipeline's graph

`Generate.dev` and `Generate.prod` built an `Opt.GlobalGraph` before doing
anything else, whichever backend was going to run. §J15 left the Core-native
emitter reading three things out of it:

| what it read | where it comes from now |
|---|---|
| which root modules have a `main` | `Core._moduleMain` (C19) |
| whether a module still calls `Debug` | one `Core.Refs` walk over its bindings |
| the kernel modules' JavaScript, and the names in it | `Gren.Details.loadKernels` |

With those moved, `linkCore` and `CoreJS.generate` are reached without
`loadObjects` being called at all: `objectsToGlobalGraph` is now inside the
branch that runs the old backend, and so is `gatherMains`.

### Three questions that were only ever Core's

**Roots.** `gatherMains` reads the `Opt.Main` that `Optimize.Module` attached to
each root module's `LocalGraph`; C19 records the same fact in Core beside the
binding. They are one classification and not two, deliberately:
`Core.Lower.Module.mainOf` is `Optimize.Module.addDefHelp`'s, case for case
(§J14), so a disagreement between them would be a compiler bug rather than a
missing entry. The order stays by module name, which is what `Map.keys` was
giving — the order the roots were named on the command line is not a property of
the program.

**`Debug` remnants.** `--optimize` rejects a program that still calls `Debug`,
and `Nitpick.Debug` answered by looking for `Opt.VarDebug` nodes. Both pipelines
build those from one thing: `Canonicalize.Expression.findVar` turns *any* value
whose home is the `Debug` module into `Can.VarDebug`, whatever its name, and
`Core.Lower.Expression` lowers that to an `EGlobal` with the same home. So the
Core answer is one walk over the module's bindings looking for that home, and —
like the old one — it needs no list of the `Debug` functions to be kept in step
with.

**Kernel JavaScript.** C16 says the chunks live in the build system, and they
did; reading them back out of an `Opt.GlobalGraph` was reading them out of the
one structure that used to reach `Generate`. `Gren.Details` parses them already
(`crawlKernel`) and now keeps them: `Details.Kernels`, a kernel module's short
name to its chunks, beside the `Cores` §J2 added and loaded the same way. Only a
dependency can contribute one — a project's own kernel modules are `RKernel` in
`Build`, which adds nothing to a root's artifacts — so the map is exactly the set
the graph was being filtered down to.

### It is a refactor, and the output says so

Sixteen builds — `bench/flags`, `bench/ports`, `bench/effect-managers` and
`bench/deep-tail-recursion`, each on the native emitter with and without the
passes, in dev and `--optimize` — are **byte-for-byte identical** before and
after. The corpus is 102 case-runs over six targets with none failing, in both
modes; `harness/core-golden.py` is 19 items unmoved; `harness/deps-gap.py`
reports the same three over-approximations.

The `Debug` check is the one thing with no corpus case behind it, and that is
structural rather than an oversight: `harness/run.py --optimize` compiles the
*accept* cases, and an accept case that calls `Debug` would not compile. Checked
by hand instead, on both paths and in the five shapes where the two walks could
have disagreed — a root module's own binding, a non-root module's, inside a
`let`-bound mutually recursive pair, inside a top-level mutually recursive group,
and the same program with the call removed. Same answer on both paths every
time, naming the same module.

That last one is the reason the Core walk is over `_moduleDefs` and nothing else.
A recursive group is not a nested unit there — C14 leaves its members as ordinary
bindings in the list and records the grouping in `_moduleDefsRec` — and a port's
converter, a manager's entries and a `main`'s flags decoder are compiler-built
from types, so none of them can contain a `Debug` reference that a user wrote.

### What it does not do

**The old pipeline still runs.** `Details.Result`'s `RLocal` is strict in its
`Opt.LocalGraph`, so every dependency module is still optimized during the build
and `Details` still folds the result into a graph. What has gone is the *read*:
with `GENG_JS_NATIVE=1` nothing downstream of the frontend consults it. The
deletion §J15 described is now blocked on `Generate.repl`, which still walks the
graph, and on the differential targets themselves, which are the reason both
pipelines are in the binary at all.

Two hazards are written down rather than fixed speculatively, both of them the
artifact cache's:

- A `Build.Cached` module contributes no Core, so it would contribute no `Debug`
  use either, where reading its `.greno` would have found one. The branch is
  unreachable today — `d.dat` is never read back, so `Details._locals` is empty
  and every module is `Build.Fresh`
  (`docs/upstream/compiler-artifact-cache-is-write-only.md`) — and restoring that
  cache means giving Core a file beside `.greni` and `.greno`, which is the same
  work `programCore` is already waiting on.
- `Binary Artifacts` is dead for the same reason. It now serializes the kernel
  chunks rather than dropping them, because a `Kernel.Chunk` has had a `Binary`
  instance all along — `_objects` carries the same chunks inside its `Opt.Kernel`
  nodes. `_cores` is still dropped: a Core wire format is C10's job and has its
  own gate, and writing one here to satisfy a dead instance would be a format
  nobody checked.

## J17 · The REPL is Core-native, and it has a harness

§J16 ended with the old pipeline's deletion blocked on two things: the
differential targets, which are the reason both pipelines are in the binary on
purpose, and `Generate.repl`, which was not on purpose. It was the last caller
of `loadObjects` outside a fallback branch — with `GENG_JS_NATIVE=1` a `gren
make` read no `Opt.GlobalGraph` at all, and a `gren repl` read one for every
line typed into it.

It is now the same shape as `dev`: link Core, and fall back to the graph walk
when the switch is off.

### A REPL entry is a program with different ends

The middle is identical — the same `constructors`, the same fold over
`_progLinked`, the same `managers` — and `Generate.CoreJS.generateForRepl` is
`generate` with the two ends swapped:

| | a program | a REPL entry |
|---|---|---|
| before | `(function(scope){'use strict';` | `process.on('uncaughtException', …)` |
| after | `_Platform_export({…})` | print the value, then print its type |

The tail is the one part of the old `Generate.JavaScript.generateForRepl` that
was never a graph walk, so it was exported rather than copied: `printForRepl`
has one definition and both REPLs call it. Two REPLs printing identically is
otherwise only a claim about two pieces of code that happen to agree.

### The roots, and why `Debug.toString` is one of them

A REPL entry's roots are the value being printed and `Debug.toString`, which is
`Generate.JavaScript.generateForRepl`'s pair of `addGlobal` calls, kept name for
name. Nothing generated calls `Debug.toString` — the printer calls kernel
`Debug`'s `_Debug_toAnsiString` directly — so what the root is *for* is the
kernel module that function lives in, which that binding refers to and nothing
else does.

Rooting the kernel module instead would work here, and §J13's rule says it
should: a kernel module a runtime enters through is an **edge**, because a root
says a thing is reachable and says nothing about when, which is what
`compiler#387` cost. The printer is appended after every linked item, so no
order could be wrong. The reason it is a Gren binding anyway is the harness
below: keeping the same root as the old path is what makes the two REPLs reach
the same set, and so makes comparing their output a test of the emitter rather
than of two different programs.

**Both halves of that reason are spent, and it is an edge now** (2026-09-09,
`m1b-classes.md` §G45.3). §J18 deleted the other REPL, so there is no second set
to reach; §G45 deleted `Debug.toString`, so the root did not merely stop being
justified, it stopped existing. `Generate.replBackend` adds one edge from the
printed value to kernel `Debug`, beside the `port` and static-`main` edges
`runtimeEdges` already supplies, and `replRoots` is the printed value alone.
An open item that names a *reason* rather than a fact is worth re-reading before
it is acted on: this one had been false since §J18 and said nothing.

`GENG_JS_FROM_CORE` does not apply to the REPL, and there is nothing to apply.
That switch rebuilds an `Opt.GlobalGraph` out of Core so the old backend can
walk it, and `Generate.FromCore` wants a `Build.Artifacts` the REPL does not
have. The REPL has the two ends and not the middle, so `geng-core-js` and
`geng-core-js-passes` answer a REPL session exactly as `geng-hs` does — which
the harness reports rather than assumes.

### `harness/repl.py`

Nothing in the corpus reaches the REPL. A corpus case is a program with a
`main`, compiled to a file and run; a REPL entry is a script per line, with no
module wrapper and no export, printed by the kernel's untyped walker. So the change came
with its own gate, in the shape `DESIGN.md` §8 asks for — one session, every
target, compare observable output:

```
./harness/repl.py            # every target the machine can run
./harness/repl.py -v -f errors
```

There is no `expected.txt` and deliberately so: a REPL transcript is mostly the
compiler's own prompts and reports, which §8 says are not the specification.
Each target is compared against a reference instead, `stock-gren` by default, so
that a difference from it is the fork's. Five sessions —  `values`,
`declarations`, `errors`, `effects` and `project`, the last with a module of its
own in `src/` — over six targets: **25 comparisons, all agreeing**, including
the pre-fork baseline. `errors` is in there because a REPL session is the one
place a compiler report is part of the observable output.

### It is not a refactor, and the JavaScript says so

The corpus is unmoved (102 case-runs, dev and `--optimize`) and `core-golden.py`
is unmoved, because neither goes near this path. What did move is the emitted
script. For `String.reverse "abc"`, captured by pointing the REPL's interpreter
at `cat`:

| | old path | Core-native |
|---|---|---|
| bytes | 28367 | 28515 |
| top-level definitions | 88 | 91 |

The three are `Dict.RBEmpty_gren_builtin`, `Dict.RBNode_gren_builtin` and
`Set.Set_gren_builtin` — constructor definitions, emitted for the reason §J15
gave: Core never refers to a constructor as a value, so `constructors` writes
out every reachable one because **kernel JavaScript reaches them by name**. Here
the kernel module doing the reaching is `Debug` itself, whose `toAnsiString`
calls `__Dict_toArray` and `__Set_toArray` to print those two types. The old
path's graph walk only emits a constructor node when Gren code names one as a
value, and builds the rest inline. 148 bytes on a REPL entry.

### What is left

The old pipeline's deletion is now blocked on the differential targets and on
nothing else. `Details.Result`'s `RLocal` is still strict in its
`Opt.LocalGraph`, so `Optimize.*` still runs during every build; what has gone,
everywhere and not just in `make`, is the *read*.

## J18 · The old pipeline is retired

§J17 left the deletion blocked on the differential targets and on nothing else,
which is to say: on deciding that the comparison had stopped paying for itself.
It had. `Optimize.*`, `AST.Optimized`, `Generate.FromCore` and the
graph-walking `Generate.JavaScript` are gone, and so are the two switches that
chose between them.

**4,315 lines deleted against 404 added**, over three commits, with the corpus
green at each.

### The switch was the point, and then it wasn't

`GENG_JS_NATIVE` and `GENG_JS_FROM_CORE` were never modes. They existed so that
one compiler would answer every corpus case twice, once through `Optimize.*` and
once through Core, and a disagreement would be a two-line diff rather than an
argument. That is what made §J1–§J17 measured rather than asserted, and it found
real things — a linker under-linking by 40% (§J13), two ordering bugs and
`compiler#387` (§J15), a load-time read inside a kernel cycle.

What ends it is not confidence. It is that the old path stopped being an
*independent* answer: after §J14 `main` was Core's, after §J16 the native path
read nothing out of the graph, and after §J17 neither did the REPL. A
differential between two things where one is derived from the other measures the
derivation, and the derivation was gone.

`stock-gren` is what remains of the comparison, and it is the half that was
always the oracle — it predates the fork (`DESIGN.md` §9 item 2). Six corpus
targets become three: `stock-gren`, `geng-hs`, and `geng-hs-passes`, the last of
which is the C12 obligation and the only one of the four `geng-*` targets that
was ever about Core rather than about the migration.

### The one thing the old pipeline owned

`Optimize.Module` was not only building a graph. On the way past it made three
user-facing rejections, and nothing else in the compiler made them:

| | when | error |
|---|---|---|
| `BAD MAIN TYPE` | a `main` the platform cannot run | `E.BadType` |
| `BAD FLAGS` | a `Platform.Program` whose flags cannot come from JavaScript | `E.BadFlags` |
| `BAD MAIN` | a `main` inside a recursive group | `E.BadCycle` |

Deleting the module without moving them would have deleted three diagnostics
silently, so they moved **first**, into `Nitpick.Main`, while both pipelines were
still in the binary and the corpus could watch. Three reject cases —
`main-bad-type`, `main-bad-flags`, `main-in-a-cycle` — record the wording against
stock 0.6.6 and match it byte for byte.

`Nitpick.Main` states no rule of its own, and that is the point. There were **two
classifications of `main`** in the compiler — `Core.Lower.Module.mainOf` and
`Optimize.Module.addDefHelp`, agreeing case for case by inspection, which §J14
noted and which nobody could check. `mainOf` is now total: its `MainOf` answers
every case rather than `Just`/`Nothing`, `lower` keeps `IsMain`, and
`Nitpick.Main` turns the last two into errors and supplies the region a type
alone does not have. One classification, two readers.

`main-in-a-cycle` pins an order as much as a message. Canonicalization rejects a
cycle of plain values on its own, so the check is only reachable through a cycle
of *functions* — legal Gren — whose `main` also has a type no platform can run.
Which of the two rejections wins is a property of the walk, and now it is a case.

### What went, and what stayed

Deleted: `AST.Optimized` (the IR), `Optimize.Module`, `.Expression`, `.Case`,
`.Names`, `.Port` (1,582 lines between them), `Generate.FromCore`,
`Generate.JavaScript` and `Generate.JavaScript.Expression`. With them: the
`Objects` loading in `Generate`, the `.greno` file and the `o.dat` beside it, and
`Generate.Mode.shortenFieldNames`.

Stayed, and worth saying why:

- **`Optimize.DecisionTree`.** It is not part of the old pipeline; it is the
  pattern-match compilation algorithm, and `Core.Pass.Case` is its second caller.
  The name is now the only thing about it that says `Optimize`.
- **`Generate.JavaScript.Builder`, `.Name`, `.Functions`, `.Literal`.** These are
  JavaScript the language rather than a backend, and both backends always shared
  them. `Generate.JavaScript` itself is gone, so the directory now has no module
  above it — which is honest about what is in it.
- **`Generate.CoreJS`, under that name.** It could be renamed to
  `Generate.JavaScript` now that there is nothing to distinguish it from, and it
  is not: §J13–§J17 are written about `Generate.CoreJS`, and a rename would make
  every one of those references stale to buy a word.

Three things moved rather than went. `GeneratedResult` and the REPL's printer
into `Generate.CoreJS`, which is the only thing that produces either now; and
`Gren.Compiler.Type.Extract` off `Opt.Global` onto `Core.QualName`, which it was
only ever using as an ordered `(home, name)` pair. `Make`'s "does this root have
a `main`" is asked of `Core._moduleMain` (C19) rather than of an
`Opt.LocalGraph`'s `main` field.

### One diagnostic really did become unreachable

`Reporting.Warning.MissingTypeAnnotation` had exactly one producer,
`Optimize.Module.addDef`, and it is gone. Nothing is lost that was reaching a
user: `Compile.compile` takes `snd` of the `Reporting.Result` and discards the
warnings, so the value was already unreachable — `Reporting.Warning` is rendered
by a module an editor integration would call and this compiler does not. It is
written down here rather than deleted, because the constructor and its renderer
are what a future `geng` language server would want back.

### `Details.Result` is no longer strict in a graph

The line §J16 and §J17 both ended on. `RLocal` held a `!Opt.LocalGraph`, so
`Optimize.*` ran during every build whether or not anything read the result;
§J16 removed the *read* and this removes the *run*. Nothing in the corpus times
it, so the claim here is structural rather than measured: the pass is not in the
binary.

### What is left of M1a

Not the pipeline. `geng fmt` (D62), the Core → C spike (D22), and the wire
format (C10) — which is now also what the artifact cache is waiting on, since a
module's `.greni` has no Core beside it and `.greno` is not coming back.

## J19 · The oldest JavaScript a program runs on (Dgmk69, 2026-12-11)

**Found.** hangil-collab's model tests, rebuilt on 2026-12-11 and started
with the system's node (18.19.1), stopped with `TypeError: v.isWellFormed is
not a function`, from `_Extern_String`. The register had carried it since
2026-09-15 ("An extern's `String` check needs node 20"). Every program
reaches an extern that answers a `String`, so on node 18 every program
stopped, and the error said nothing about why.

**What the runtime needs.** A scan of the emitted JavaScript of three
programs (a page, a node program and a test runner) and of every `.js` file
in `std/`, for the language features added since ES2022, found two:
`String.prototype.isWellFormed`, which `_Extern_String` checks with, and
`toWellFormed`, which `Json` makes strings whole with. `Array.prototype.at`
is used by the simulations only, and has been in node since 16.6. Both
string methods came in together: Node.js 20, Chrome 111, Firefox 119 and
Safari 16.4. Node 18 left support in April 2025.

**Dgmk69 · Node.js 20 is the floor, and a program checks it first.**
`Generate.CoreJS.prelude` writes one line after `'use strict'`: if
`String.prototype.isWellFormed` is not a function, the program throws an
error that says it was built with Geng and names Node.js 20, Chrome 111,
Firefox 119 and Safari 16.4. Nothing of the program runs before it. Node 18
is not supported by a fallback, since a runtime past its end of support
would be the only one to use it.

What a person sees:

- **node**, the program's own wrapper catches the error and prints it with
  its stack, and the exit status is 1. Seen with the system's node 18.19.1
  on hangil-collab's model tests, which pass on node 22.
- **a page `geng make` wrote**, the message is shown on the page in a
  `<pre>`, as any error thrown while the script loads is, and is the page's
  uncaught error.
- **a script on a page of one's own**, the uncaught error only.

**Checked.** `corpus/browser/runtime-floor` deletes `isWellFormed` before
the page loads (the browser gate's `before`, `browser.md` §BR19) and expects
the error in Chromium, Firefox and WebKit, in both shapes. With `before`
emptied the case fails, since the program runs. The front end is a Geng
program too, so it now refuses node 18 the same way.

*Since Dgmk137 (`releasing.md` §RL23 item 14, 2026-12-28) the floor is Node.js
20.12, where `CompressionStream` gained `deflate-raw`, and the error names
it. The check is still `isWellFormed`'s.*

**What moved.** Every emitted program is one line longer.
`harness/simulation/backend/recordings/hello/written/out.js`, the recorded
backend's output, is re-recorded; the line is its only change.
