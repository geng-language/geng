# Re-targeting the JS backend onto Core: what stands between here and there

Status: **a survey and a plan.** Written 2026-09-05, after the artifact-cache
fix (`m1a-node-types.md` §N10a) and the determinism audit
(`m1a-determinism.md`) cleared the two things that had to land first. Steps 0 and
1 are done and committed (§J2, §J5); the rest is the work list, in the order the
dependencies force.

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

2. **Pattern-match compilation** (`Core.Pass.Case`). C4 says decision trees are
   an *optional Core→Core pass whose output is still Core*, so this is a port of
   `Optimize.DecisionTree` from `Can.Pattern`/`Opt.Choice` to `Core.Pattern` and
   a `Core` output. The BEAM backend will skip it; JS will not. **It needs one
   decision first — see §J6 — and it does not block item 6.**

3. **Kernel modules.** The hard one, and the one with a decision in it. `core`'s
   JavaScript is spliced in as `K.Chunk`s with `VarKernel` references, and a
   kernel module has no Gren source to lower. Core has `EPrim` and C13's
   primitive table for exactly this, but `core` does not use `@prim` yet (§L4),
   so nothing can be lowered onto it. Two ways through, and they are not
   equivalent: carry kernel chunks alongside Core as an opaque per-backend blob
   (fast, and it puts JavaScript inside the IR's program representation), or
   finish enough of C13's `@prim` table that the kernel functions Core needs
   become `EPrim` (slower, and it is M1b's work brought forward). **§J7 measures
   both, and finds a third way that needs neither.**

4. **Tail calls.** `Opt` marks self-tail-calls and the JS backend turns them into
   a loop; without it, `core` recurses itself to death on any large input. Either
   a Core→Core pass that marks them (a new node, or a `Bind` annotation) or
   recognition inside the JS backend. A node in Core is more honest — every
   backend wants this — and C2 has no room for it today, so it is a specification
   question as much as an implementation one.

5. **Ports and effect managers** (§L8). Unlowered, and `core`'s `Task`, `Time`,
   `Random` and seven `node` modules declare a manager, so no real program links
   without them. §J7 counts the surface: **ten names**, one `command` or
   `subscription` per manager, and no ports at all in `core`, `node` or `url`. `portable-core.md` P3 and `ffi.md` F4 remove them at M1b — which
   means M1a either lowers them or M1a's gate cannot be met with today's `core`.
   The third option is the honest one: lower a manager as ordinary Core
   (`$fx$` is a record of functions) and let M1b delete the machinery rather than
   the lowering.

6. **The JS emitter itself** (`Generate.JavaScript.FromCore`). Once 1–5 exist
   this is mechanical, and it should be a second entry point beside
   `JS.generate` rather than a replacement, selected by an environment variable
   at first and by a flag later. Both emitters live side by side while the corpus
   decides which one is right.

7. **The corpus gate.** A third harness target, `geng-core-js` — same fork, Core
   path, JS, node — so that every corpus case is answered twice by the same
   compiler and any divergence is a two-line diff. That is the shape of the whole
   project's argument (`DESIGN.md` §8) applied to its own backend, and it is what
   turns "the test suite passes" from a claim into a table.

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

Thirteen unit tests hold the four properties a backend will depend on:
unreachable bindings are dropped and chains and module boundaries are followed;
a definition comes after everything it uses; independent definitions are ordered
by name and not by where they were written; a mutually recursive pair stays one
group while a self-recursive binding is not a group at all.

`GENG_DUMP_LINK=<file>` writes the summary, and
`harness/core-golden/link/<case>.txt` keeps one per corpus case. The interesting
column is what the linker cannot resolve, because that is a measurement of §J3
items 3 and 5 rather than an opinion about them. For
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

## J6 · The decision-tree pass needs a join point, or a licence to duplicate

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

**Recommendation: (c), and (a) if the node is refused.** A node is a wire-format
change (C10), and M1a is when the wire format is still being written, so the cost
of adding it is at its lowest now and rises from here. If it is refused,
duplicate: the measurement says the bill is six copies, and a note in `core.md`
that a pathological `when` can blow up is honest in a way that (b) is not.

**This does not block item 6.** The JS emitter can compile patterns internally
from `Core.ECase`, exactly as it does from `Can.Pattern` today, and keep the
decision-tree pass ahead of it as a Core→Core optimization that arrives later.
`corpus/accept/pattern-shapes` is written and passing, so whichever order the two
land in, the answers are pinned.

## J7 · How big the kernel is, and how much of it C13 has already decided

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

So item 3's decision is still a decision, and it is no longer on M1a's critical
path. What it decides is when `core` stops having a kernel at all, which is
`portable-core.md` and `ffi.md` F7's business at M1b.
