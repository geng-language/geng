# `gren make`'s memory grows with every signature that mentions a large record alias: the solver builds the alias's whole expansion at each mention

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3, node 22.23.2
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-11-20-closed-alias-memory
**Filed:** not yet.

An application's `Model` is typically a record alias whose fields are other
record aliases, and most of the main module's functions take or return it.
Each signature that mentions it costs `gren make` memory in proportion to
the alias's whole size. A module of 400 functions `Model -> Model`, with a
`Model` of 2,000 `Int`s three aliases deep, peaks at 1.5 GB; the same 400
functions over `Int` peak at 96 MB.

## Reproduction

`./run.sh` expects `gren` 0.6.6 on the path. `generate.py N model` writes
`src/Main.gren`: `Inner` is 20 `Int` fields, `Mid` 10 `Inner` fields,
`Model` 10 `Mid` fields and a `count`, and N functions

```gren
stepK : Model -> Model
stepK m =
    { m | count = m.count + K }
```

`generate.py N plain` writes the same N functions as `Int -> Int`.
`run.sh` builds each from an empty `.gren` cache and prints GNU `time`'s
peak resident set. `GREN_BIN=/path/to/gren ./run.sh` does the same with
another compiler binary, which is how the patched column was measured;
`fix.patch` applies to the `0.6.6` tag.

| signatures | 0.6.6, `Model -> Model` | 0.6.6 with `fix.patch` | 0.6.6, `Int -> Int` |
|---|---|---|---|
| 50 | 273 MB | 127 MB | 92 MB |
| 100 | 414 MB | 167 MB | 101 MB |
| 200 | 787 MB | 192 MB | 100 MB |
| 400 | 1,531 MB | 423 MB | 96 MB |

Unpatched, about 3.6 MB for each signature, which mentions `Model` twice.
The first and third columns are a binary built from the `0.6.6` tag; the
released 0.6.6 gives the same within a few percent (1,501 MB at 400).

## Why

`Type.Instantiate.fromSrcType` turns an annotation's `Can.Type` into a
`Type.Type.Type`, the type a `Constraint` holds, and an alias becomes an
`AliasN` carrying its whole expansion. Each time `Type.Solve` meets one,
`typeToVar` registers a fresh variable for every node of it: a signature's
arguments through a `let`'s header, its result through the expectation
(`expectedToVariable`). A closed structure is given the outermost rank when
its `let` generalizes, so none of these copies is freed before the module
is solved.

A closed alias (one with no type variable, which every alias without
parameters is) cannot be changed by unification, so every mention's copy is
equal to every other's. The solver already shares closed structure where it
finds it: `makeCopyHelp` returns a variable whose rank is not `noRank`
rather than copying it.

## A fix

`fix.patch`, against the `0.6.6` tag, in two parts.

**Sharing** (`Type.Solve`). The solve's state holds a map from a closed
alias (its name and its arguments, each with no variable and no open
record) to one variable, built the first time the alias is met, at the
outermost rank and in no pool. `typeToVar` answers an `AliasN` from it. That
alone takes 400 signatures from 1,531 MB to 384 MB.

**Keeping every error report** (`Type.Unify`, `Type.UnionFind`). Sharing
alone loses errors. A mismatch unions both sides into `Error`, and unifying
anything with `Error` merges it into `Error`; done to the shared variable,
every later mention of the alias accepts anything. `errors/` holds a module
with five mistakes, each against `Big` or `Inner` and each in its own
definition: 0.6.6 reports all five, and with sharing alone only two
(`five` and `two`). The patch marks a shared variable's class with the top
bit of the union-find's weight, which `union` keeps when either side has it
and leaves out of the comparison of weights. A mismatch then makes only the
side that is not shared `Error`, and unifying with `Error` leaves a shared
class as it is. With the whole patch `errors/` reports the same five
errors, byte for byte, as 0.6.6, and 400 signatures peak at 423 MB.
