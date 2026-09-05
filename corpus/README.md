# The conformance corpus

One suite that every Geng backend must pass, so that "supported platform" has a
definition rather than a vibe. `DESIGN.md` §8.

## Why it exists before the fork does

Two of these tests are not about Geng at all — they pin properties of **stock
Gren** that Geng design decisions depend on. `DESIGN.md` §9 argues the baseline
is only trustworthy if it predates the fork, so entries are recorded against a
stated stock compiler version and re-checked when that version moves.

## Layout

| Path | Meaning |
|---|---|
| `reject/<name>/` | Must **fail** to compile. `expected.txt` is the error, ANSI stripped. |
| `accept/<name>/` | Must compile and run; output compared across every backend. |

Each case is a self-contained project with a pinned `gren.json`.
`gren_packages/` and `.gren/` are git-ignored — the pins make re-download
deterministic.

## Entries

### `reject/polymorphic-recursion`

**Backs D9.** Verified against **stock `gren 0.6.6`**.

Full monomorphization terminates only if the set of type instantiations
reachable from a monomorphic root is finite, and polymorphic recursion is
exactly what makes it infinite — `depth` would need instances at `Nested a`,
`Nested (Array a)`, `Nested (Array (Array a))`, without end.

Gren rejects it **even with a full type annotation**: the recursive occurrence
is typed monomorphically, as in textbook Hindley–Milner. This matches
`constrainRecursiveDefs` (`compiler/src/Type/Constrain/Expression.hs:478`),
where an annotated definition's body is checked against rigid skolems that its
own recursive occurrence shares.

**This is a property of the current type system, not a permanent fact.**
`SEED.md` anticipates syntax changes; if any of them admits polymorphic
recursion, higher-rank types, or first-class polymorphism, layer 2 of
`DESIGN.md` §3.3 silently stops terminating and collapses back to witness
passing everywhere. This test is how we find out loudly instead.
