# M1a's first task is not the lowering

Status: **a finding, not a decision.** Written 2026-09-05 while starting M1a.
It names a prerequisite that `DESIGN.md` §5 and `core.md` §C1 both assume
exists and that does not. Nothing here overrides a decision; it says what has
to be built before the decided thing can be.

---

## N1 · What C1 assumes

> Core is a **typed, explicit-datatype IR** lowered from `Canonical` plus the
> solved type annotations […] Every binder and every node carries a type and a
> source span.
>
> — `core.md` §C1, §C2

The phrase doing the work is *"plus the solved type annotations"*. It reads as
though the type checker hands the lowering a type for every node and the
lowering attaches it.

## N2 · What the frontend actually produces

It produces one annotation per **top-level definition**, and nothing else:

```haskell
-- compiler/src/Type/Solve.hs
run :: Constraint -> IO (Either (NE.List Error.Error) (Map.Map Name.Name Can.Annotation))

-- compiler/src/Compile.hs
data Artifacts = Artifacts
  { _modul  :: Can.Module
  , _types  :: Map.Map Name.Name Can.Annotation   -- <- top-level names only
  , _graph  :: Opt.LocalGraph
  }
```

The solver runs over a constraint graph whose type variables are mutable
`IORef`s in a union-find. When it finishes, it generalizes and zonks exactly the
top-level definitions and lets everything else go. There is nowhere a per-node
type is written down, because nothing downstream ever wanted one:
`AST.Optimized`'s `Expr` carried regions and no types at all, and the JS backend
never asked. (That IR is gone — `m1a-js-on-core.md` §J18 — which changes the
history and not the conclusion: nothing before Core computed a per-node type.)

So the input a typed Core lowering needs is not merely un-plumbed. It is not
computed.

## N3 · What `Canonical` already caches, and why it is not enough

Canonicalization caches type information on the nodes where later phases needed
it, and the coverage is real but partial:

| Node | Carries |
|---|---|
| `VarForeign`, `VarCtor`, `VarDebug`, `VarOperator` | its `Annotation` |
| `Binop` | the operator's `Annotation` |
| `PatternCtorArg` | the argument's `Type` |
| `TypedDef` | argument types and the result type |

What is missing is most of an expression:

- `VarLocal` and `VarTopLevel` — a bare name with no type.
- Every literal. `Can.Int 5` is `number a`; which of the numeric types it
  settles on is a solver result, and under D2 that becomes four possible
  answers rather than two.
- `Call`'s result, `If`'s and `Case`'s branch type, `Let`'s body type,
  `Array`'s element type, `Record`, `Access`, `Update`, `Accessor`, `Negate`.
- `Def` — the *un*typed definition. A `let` binding with no signature gets a
  generalized type that exists only inside the solver.

Reconstructing the rest from what is cached is not mechanical for the same
reason: an unannotated local definition needs inference, not propagation.

## N4 · Regions are not node identity

The obvious cheap fix — record `(region, type)` pairs during constraint
generation and join them back onto Canonical afterwards — does not work,
because a region does not identify a node.

Two demonstrations, both in the canonicalizer rather than in exotic code:

1. **`detectCycles` gives every nested `Let` the same region.**

   ```haskell
   -- compiler/src/Canonicalize/Expression.hs
   detectCycles letRegion sccs body = …
     Define def ->
       A.At letRegion . Can.Let def <$> detectCycles letRegion subSccs body
   ```

   A `let` with three bindings becomes three nested `Can.Let` nodes carrying
   one identical `letRegion`. Their types differ.

2. **`Parens` hands the outer region to the inner expression.**

   ```haskell
   Src.Parens _ expr _ ->
     A.toValue <$> canonicalize env expr
   ```

   `(x)` becomes a `Can.VarLocal` whose region spans the parentheses.

Regions are a reporting convenience. They were never an identity and the
canonicalizer has no reason to treat them as one.

## N5 · The options

### A · Record a type at every node during constraint generation

`Type.Constrain.Expression.constrain` already receives, for each node, the
`Expected Type` it is being checked against — and in this constraint system that
expected type *is* the node's type once solving is done. Accumulate
`(nodeId, Type)` as constraints are generated, then zonk the accumulated
variables in the same pass that zonks the top-level annotations.

Needs a node identity, which means an `Int` stamped onto every `Can.Expr`
during canonicalization (N4 rules out reusing regions). That touches
`AST/Canonical.hs`, all of `Canonicalize/`, `Type/Constrain/*` and
`Type/Solve.hs`.

Costs memory proportional to the program during solving, which matters:
`Type/Solve.hs` is already the compiler's performance floor (`DESIGN.md` §5).

**This is the one I would build.** It records what the solver already knows, at
the moment it knows it, and the extra state is a list of pairs.

### B · A separate type-reconstruction pass over `Canonical`

Walk Canonical after solving, using the cached annotations of N3 plus the
top-level types, inferring the rest.

It is a second type checker for the cases N3 does not cover, which is exactly
the ones that need inference. Two type checkers that must agree, in a project
whose central gate is byte-identical Core, is the wrong trade.

### C · Type Core after the fact, from Core

Lower to an untyped Core and run inference over that.

Same objection as B, and worse: it puts a second inference engine downstream of
the IR whose whole point is that types have already been decided.

## N6 · What this does to the M1a plan

`DESIGN.md` §5 lists M1a as: define Core, lower `Canonical` → Core, serialize
it, re-target the JS backend, ship the corpus and the differential harness, plus
a Core → C spike. The lowering is listed first among the code items and reads as
the milestone's opening move.

It is not. The opening move is **node identity plus per-node type recording in
the type checker**, and until that lands there is nothing to lower *from*. It
belongs on the M1a list ahead of the lowering, next to the frontend determinism
audit (C6) — which is convenient, because both are edits to the same phases and
both are the kind of work that is much cheaper done together than in sequence.

The estimate that matters: this is surgery on `Type/`, which `DESIGN.md` §5
already names as the riskiest part of the eventual self-hosting port. Doing it
now at M1a, in Haskell, with the existing test suite as a net, is a much better
place to learn that code than doing it at M4 in Geng.

## N7 · Obligations

- [x] A node id on `Can.Expr`, assigned in canonicalization, deterministic in a
      fixed traversal order — the same ordering discipline C6 requires of every
      `Map` traversal that can affect Core output, so the two audits are one
      audit. *(`Canonicalize.NodeId`, 2026-09-05.)*
- [x] Per-node type recording in `Type/Constrain/*`, zonked in `Type/Solve.hs`,
      returned alongside the top-level annotations in `Compile.Artifacts`.
      *(`CNode`, `Type.Solve.Solved`, 2026-09-05.)*
- [x] A test that every node of every corpus program gets a type, so that
      "mostly typed" cannot pass. *(`GENG_CHECK_NODE_TYPES=1`; every node of
      `core`, `node`, `url` and a 40-module app has one.)*
- [x] Measure the effect on `Type/Solve.hs`'s time and allocation before and
      after. *(See N8.)*
- [x] Pattern binder types. See N9. *(A node id on `Can.Def`, 2026-09-05.)*

## N8 · What it cost

Compiling `compiler-common`'s 40-module test app on an `-O0` dev build:
**1.35s → 1.86s, +38%.** Nothing consumes the types yet, so today that is pure
overhead.

Two parts of it are avoidable and neither is worth doing before there is a
consumer to measure against:

- Zonking into `Can.Type` is allocation-heavy, and the lowering could read the
  constraint-level `Type` directly instead.
- Every module is zonked, including dependencies. Only the module being lowered
  needs it.

And some of it is not overhead at all: Core needs those types, so the work moves
rather than disappears once the lowering exists.

Evidence that inference is unchanged: a ~40-module project compiled by stock
`gren` 0.6.6 and by the fork produces **byte-identical JavaScript**, with the
coverage check on. `CNode` unifies nothing and allocates no variable, which is
what makes that possible; recording by converting the type to a variable at the
current rank could have changed what generalization sees.

## N9 · Patterns need types too, and mostly already have them

Core's `Binder` carries a type, and binders come from patterns: `PVar`, `PAs`
and `PArray`'s tail. Canonical patterns have no ids and no recorded types, so
the same question arises one level down — but the answer is different, and
cheaper.

**Pattern types are derivable top-down** from the pattern's own type, which is
known at every use site:

| Where a pattern appears | Its type comes from |
|---|---|
| `Case scrutinee branches` | the scrutinee's node type |
| `LetDestruct pattern value _` | the value's node type |
| `Lambda args body` | the `Lambda` node's own type, which is a function type |
| `TypedDef _ _ args _ _` | cached on the def already, one `Type` per argument |

and pushing inwards is mechanical: `PCtor` already caches a `Type` per argument
(`PatternCtorArg._type`), a record pattern's fields come from the record type,
an array pattern's elements from the element type.

*(Correction, from building it: the type cached on a constructor argument is
the one the constructor was **declared** with — `Just`'s is `a` — so it has to
be instantiated from the type the pattern is matching before it is pushed
further in. See `m1a-lowering.md` L6.)*

**One gap: an untyped `Can.Def` in a `let`.** `Def name args body` has no
recorded type and no id, so its argument patterns have no root to push from.
The type exists — `constrainDef` builds it as `tipe` and puts it in the `CLet`
header — it is just not recorded.

The cheap fix is a `NodeId` on `Can.Def` and one more `CNode`, which is the
same mechanism again and a much smaller blast radius than ids on every pattern
(`Can.Pattern` is referenced in nine files, `Can.Def` in about six). Ids on
patterns are the alternative and would be uniform, but they buy nothing the
top-down derivation does not already give.

That is what was built. `Canonicalize.NodeId` numbers an untyped `Can.Def`
before its body, out of the same counter the expression nodes come from, and
`constrainDef` and `recDefsHelp` each record its `tipe` — the function type the
solver builds from the argument patterns and the body — with the `CNode` the
expression nodes already use. `Can.TypedDef` gets no id; its argument types are
cached on it and the solver has nothing to add.

The coverage check grew a second question, because for a definition presence is
not the property that matters. `GENG_CHECK_NODE_TYPES=1` now also asserts that a
definition of *n* arguments has a recorded type with at least *n* arrows, which
is the invariant the top-down derivation actually rests on: recording the
*body's* type instead of the function's would satisfy the old check and fail
this one. Verified by doing exactly that on purpose — the check fires on
`Dict.partition`'s helper.

Cost: none that a stopwatch can see. Three runs of the 40-module app before and
after, on the same `-O0` dev build, both sit at 1.9–2.0s; one `CNode` per
untyped definition does not move a number that N8's whole-module recording
moved by 38%.

## N10 · The fork shares stock's artifact cache

Not about types, but found while measuring, and it will bite:

`Directories.getCacheDir` keys the package artifact cache on
`~/.cache/gren/<compilerVersion>/`, and the fork still reports `0.6.6`. So a
project compiled by stock `gren` and then by the fork reuses the other's
compiled dependencies.

Harmless today — the two produce byte-identical output, which is exactly the
property the fork point should have — and **dangerous the moment Core changes
the shape of a compiled artifact**, which is M1a. At that point a stale
artifact is not a wrong answer, it is a crash or a silent mismatch inside the
compiler.

The fix is that the fork's cache must be its own, which means the fork's
identity has to differ. That collides with `gren.json`'s `gren-version` check,
which every existing project and every corpus case pins to `0.6.6`, so it is
not a one-line change and it is not urgent — but it has to land **before** the
first artifact-shape change, not with it.

## N10a · What N10 got wrong, and what the fix turned out to be

The paragraphs above are kept as written. Going to do the work found that the
hazard they describe cannot happen, for a reason worth more than the hazard was.

Two things were wrong. The smaller one: `~/.cache/gren/<version>/packages` holds
*package sources* — git checkouts, and the `gren_packages/*.pkg.gz` bundles made
from them — not compiled dependencies. Sources do not depend on the compiler that
reads them, so sharing that directory is not a hazard, and the frontend and the
backend both derive its name from the same version, so changing one half would
only desynchronise them. It stays as it is.

The larger one: **compiled dependencies are not cached anywhere.** Every build
recompiles every exposed module of every dependency from source. The only
compiled artifacts written to disk are the project's *own* modules, in
`<project>/.gren/<version>/`, and nothing ever reads those back either — the
reader for `d.dat` was removed upstream in June 2025 and the writer stayed, which
also made the `.greni` and `.greno` readers unreachable, since `d.dat` is what
carried the list of modules that could be reused. Measured: a 1201-module project
rebuilds in 0.84 s with a full cache and 0.99 s with none, and the two-module
corpus shell is 0.15 s either way. That is
`docs/upstream/compiler-artifact-cache-is-write-only.md`.

So the demonstration N10 predicted does not reproduce. Compile the
`accept/string-literal-codepoints` case with stock in a directory, then with the
fork in the same directory without touching a source file, and the fork answers
`\u{FFFF} = 65535` over the top of stock's `55295+57343`: stock's artifacts are
sitting right there and the fork does not look at them.

### The fix, and why it is still worth landing

What N10 was reaching for survives the correction, and gets sharper. The
directory name is the *entire* guard on the artifact format — the files carry no
version tag of their own, and `Data.Binary` will happily decode a record written
by a different compiler into garbage rather than an error. Keying that name on
the language version is keying it on the wrong thing: the language version is
what a project's `gren-version` is checked against, and the fork answers that
question the same way stock does **on purpose**, so that every existing project
and every corpus case still compiles. Two compilers agreeing there says nothing
about their artifacts. The fork is exactly that case.

So `.gren/` is now keyed on the compiler *build*:

```
.gren/0.6.6/                        stock
.gren/0.6.6-geng.b6a3e070c82cdbf1/  the fork
```

`Directories.artifactKey` is the language version, the fork's name, and a
64-bit FNV-1a fingerprint of the backend executable — its canonical path, its
size and its modification time. `V.compiler` is untouched at `0.6.6`, so nothing
about `gren-version`, `gren init` or a package's constraint moves.

Fingerprinting the binary rather than bumping a revision by hand is the whole
point: every rebuild of the fork gets a fresh key, so an artifact can never
outlive the compiler that wrote it. The alternative — a `-geng.1` bumped when
someone remembers an artifact changed shape — fails silently in exactly the case
that matters, and M1a is a milestone whose business is changing the IR. It costs
nothing to be strict about: as measured above, there is no work to lose.

This lands **before** the first artifact-shape change, as N10 asked, and it is
now also a precondition for something N10 did not anticipate — turning the cache
back *on*. Geng will want one: it has more passes than Gren, and a BEAM backend
to come. Restoring a cache whose key names the language version would build the
silent-mismatch bug in on day one.

What is deliberately *not* done: the write-only cache is left alone. Deleting the
dead writes, or reviving `d.dat`'s reader, is upstream's decision to make in
upstream's shape, and the fork carrying a diff there buys nothing today.

*Reversed, 2026-09-06: `m1a-cache.md`, D96–D100. What changed is that C10's wire
format landed, which is what a cached module's Core needed to have; "buys
nothing today" stopped being true the moment there was something to cache. The
key this section put in place is what made it safe to switch on, and the fork's
cache is keyed on the sources' **content** rather than on their modification
times — which it can be, because the frontend hands the builder every byte
before the build starts. The write-only cache stays as it is upstream and the
report stays unfiled for the user to send.*

## N11 · A node's type is built once per variable

*2026-10-16, D743–D746 (`m3-sweep.md` §SW44).* N5's choice recorded a type
per node, and `Type.toNodeTypes` converted each by walking its variable, so a
module whose nodes share a type of size s paid n·s, and the lowering and the
encoder paid it again. `toNodeTypes` now keeps what each union-find class
comes to, its `Can.Type` and the Core type it lowers to, and the lowering
reads the Core type a node has instead of lowering its `Can.Type`. Core types
are interned, one value for each type in the process. The `Can.Type`s are
left lazy: only the nodes `Type.Resolve` elaborates are ever read, and a
record access's row would otherwise be built at every access.

*2026-10-16, D747 (`m3-sweep.md` §SW45.1).* An access's subject records a
variable of its own, unified with the subject's type, and no longer a copy of
`{ ext | f : a }` that nothing unified, so the node's type is the whole
record and the row is not kept.
