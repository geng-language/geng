# `gren make`'s memory grows with every signature that mentions a large record alias: the solver builds the alias's whole expansion at each mention

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, `gren-lang/node` 6.1.3, node 22.23.2
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-11-20-closed-alias-memory
**Filed:** [compiler#397](https://github.com/gren-lang/compiler/issues/397), 2026-11-20.

In a typical application, `Model` is a big record, and many functions take
it or return it. Every time a type signature mentions `Model`, `gren make`
uses more memory, and the bigger `Model` is, the more each mention costs. In
our test, 400 functions of type `Model -> Model` made `gren make` use 1.5 GB.
The same 400 functions over `Int` used 96 MB.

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
another compiler binary.

| signatures | `Model -> Model` | `Int -> Int` |
|---|---|---|
| 50 | 273 MB | 92 MB |
| 100 | 414 MB | 101 MB |
| 200 | 787 MB | 100 MB |
| 400 | 1,531 MB | 96 MB |

Each added `Model -> Model` function costs about 3.6 MB, or 1.8 MB for each
of the two times its signature names `Model`. These are a
binary built from the `0.6.6` tag; the released 0.6.6 gives the same within
a few percent (1,501 MB at 400).

## Why

The type checker makes a new, complete copy of `Model` every time a type
signature mentions it.

When the type checker reads a signature such as `step : Model -> Model`, it
does not keep `Model` as a single name. It expands `Model` into its full
definition: every field, every field of every nested record, all the way
down (`Type.Instantiate.fromSrcType` makes an `AliasN` that carries the
whole expansion). The solver then turns that expansion into type variables,
one for each piece of it (`typeToVar` in `Type.Solve`). In the test,
`Model` has more than 2,000 pieces, so each mention costs over 2,000 new
variables, and `Model -> Model` mentions it twice.

None of these copies is freed until the whole module has been checked. The
solver keeps a type with no type variables in it, like `Model`, at the
outermost level, which lives until the end of the module. So the memory
grows with the number of signatures that mention `Model`, times the size of
`Model`.

The copies are all the same. A type with no type variables in it cannot be
changed by type checking, so every copy of `Model` ends up identical to
every other copy.
