# What `==` costs, before and after D141

`docs/m1b-classes.md` §G39 pointed `(==)` at `Eq`'s method. Before that it was
`Basics.equal`, which is `Gren.Kernel.Utils.equal`, which is the kernel's
**structural walker**: a loop with an explicit stack that reads the shape of two
values at run time and decides what to compare. After it, `a == b` is whichever
instance the type picks — generated code that already knows the shape, or a
witness built for a record on the spot (§G38).

Four shapes, because the change did four different things to them.

## Running it

From this directory, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`):

```bash
export GREN_BIN=../../vendor/gren-lang/compiler/gren
APP=../../vendor/gren-lang/compiler/app

for m in Ints Texts Records Unions; do
    GENG_CORE_PASSES=case,tailcall node $APP make $m --output=app-$m
done

for m in Ints Texts Records Unions; do time node app-$m; done
```

The tail-call pass is not optional: the loops recurse 2,000,000 deep. The output
has to be extensionless, as `bench/deep-tail-recursion` explains.

Every comparison in these loops is an **equal** one — each array's element
against the same element of a second array holding the same values — because an
equal comparison is the one that runs to the end. An unequal one stops at the
first difference and says more about the data than about the mechanism. Two
arrays rather than one because a compiler is entitled to notice that `x == x`.

## What it said, 2026-09-09

Node 22, best of seven, wall clock for the whole process — so roughly 35 ms of
that is startup, in every row. 2,000,000 comparisons each.

| | before D141 | after D141 | |
|---|---|---|---|
| `Ints` — `==` at `Int` | 86 ms | 85 ms | unchanged |
| `Texts` — `==` at `String` | 95 ms | 85 ms | **10% faster** |
| `Records` — `==` at `{ x : Int, y : Int }` | 129 ms | 142 ms | 10% slower |
| `Unions` — `==` at a three-constructor type | 138 ms | **84 ms** | **39% faster** |

"Before" is the two repositories at the commit before the flag day, rebuilt: the
compiler has to be the old one too, because the new one has no `Basics.equal`
for `(==)` to point at.

Four things worth reading off that table.

**A custom type is where the win is, and it is large.** The walker was reading
`x.$`, `typeof`, `Array.isArray` and a `for…in` over the fields on every
comparison; the derived instance is a `case` on the constructor and a field
comparison per payload, decided at compile time. That is 39% on a type with
three constructors and one payload each, and it grows with the type.

**`Int` did not move**, which was a surprise worth writing down. `Eq Int`'s
method is `Basics.equal`, so `a == b` at `Int` still reaches the same walker it
always did — the flag day changed which name gets there, not what it does. The
open item about deleting the walker (`docs/open-items.md`) is what moves this
row: `Eq Int` wants `===`, not a structural walk, and the walk is only correct
for an `Int` by accident.

**`String` got 10% faster for a reason that has nothing to do with D141.**
`Generate.CoreJS.Expression`'s operator table has had an entry for `"eq"` since
before D124 renamed `Basics.eq` to `Basics.equal` — so for two checkpoints the
entry named nothing and `==` compiled to a generic call. Renaming it restored
the direct kernel call, and the entry is now something a reader can check
against `Basics` rather than a name that used to be there (§G39.5).

**A record is 10% slower**, and that is the price of a mechanism rather than a
regression in one: the witness `Type.Resolve` builds is a real record with a
real lambda in it, and the walker did the same work without allocating one. It
is also the row with the most room in it — a built witness is a value the
specializer now understands (§G38.4), so it is a candidate for being hoisted and
shared rather than built at each site.
