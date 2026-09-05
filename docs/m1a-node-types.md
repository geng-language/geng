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
`AST.Optimized`'s `Expr` carries regions and no types at all, and the JS backend
never asks.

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

- [ ] A node id on `Can.Expr`, assigned in canonicalization, deterministic in a
      fixed traversal order — the same ordering discipline C6 requires of every
      `Map` traversal that can affect Core output, so the two audits are one
      audit.
- [ ] Per-node type recording in `Type/Constrain/*`, zonked in `Type/Solve.hs`,
      returned alongside the top-level annotations in `Compile.Artifacts`.
- [ ] A test that every node of every corpus program gets a type, so that
      "mostly typed" cannot pass. The lowering should not be able to construct
      a Core node without one.
- [ ] Measure the effect on `Type/Solve.hs`'s time and allocation before and
      after, since it is the compiler's floor and this adds to it.
