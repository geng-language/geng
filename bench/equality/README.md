# What `==` costs, across D141 and D142

`docs/m1b-classes.md` §G39 pointed `(==)` at `Eq`'s method, and §G40 deleted the
walker it used to reach. Before D141, `==` was `Basics.equal`, which was
`Gren.Kernel.Utils.equal`, which was the kernel's **structural walker**: a loop
with an explicit stack that read the shape of two values at run time and decided
what to compare. After D141, `a == b` is whichever instance the type picks —
generated code that already knows the shape, or a witness built for a record on
the spot (§G38). After D142, the five primitive instances are `===` and there is
no walker left to reach.

Four shapes, because D141 did four different things to them and D142 did a fifth
thing to all four at once.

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

Node 22, best of seven, wall clock for the whole process. Startup is 31 ms,
measured the same way with `Shapes.run "startup" (\_ acc -> acc)`, and it is in
every row. 2,000,000 comparisons each.

| | before D141 | after D141 | after D142 | net of startup |
|---|---|---|---|---|
| `Ints` — `==` at `Int` | 86 ms | 82 ms | **54 ms** | 51 → 23 ms, **55% less** |
| `Texts` — `==` at `String` | 95 ms | 86 ms | **60 ms** | 55 → 29 ms, **47% less** |
| `Records` — `==` at `{ x : Int, y : Int }` | 129 ms | 143 ms | **126 ms** | 112 → 95 ms, **15% less** |
| `Unions` — `==` at a three-constructor type | 138 ms | 85 ms | **61 ms** | 54 → 30 ms, **44% less** |

Each column is the two repositories at that commit, rebuilt: the compiler has to
move too, because the D141 one has no `Basics.equal` for `(==)` to point at and
the D142 one has no `Basics.equal` at all. The "after D141" column was
re-measured for the D142 run rather than copied, so that column and the one
beside it are one experiment; it agrees with the first measurement to within
3 ms in every row.

Five things worth reading off that table.

**A custom type is where the win is, and it is large.** The walker was reading
`x.$`, `typeof`, `Array.isArray` and a `for…in` over the fields on every
comparison; the derived instance is a `case` on the constructor and a field
comparison per payload, decided at compile time. That is 39% on a type with
three constructors and one payload each, and it grows with the type.

**`Int` did not move at D141**, which was a surprise worth writing down.
`Eq Int`'s method was `Basics.equal`, so `a == b` at `Int` still reached the
same walker it always did — the flag day changed which name got there, not what
it did. D142 is what moved it: `Eq Int` is `===` now, written as the operator
rather than reached through a kernel call, and this row lost 55% of its work.

**D142 moved every row, including the two it does not touch.** `Records` and
`Unions` have no primitive instance in them anywhere obvious — and they are made
of nothing else. A derived instance for `Line Int` compares its payload with
`Eq Int`'s method; a built record witness compares each field with that field's
method. The primitive instances are the leaves of every other instance in a
program, so making a leaf cheap shows up everywhere the tree does.

**`String` got 10% faster for a reason that has nothing to do with D141.**
`Generate.CoreJS.Expression`'s operator table has had an entry for `"eq"` since
before D124 renamed `Basics.eq` to `Basics.equal` — so for two checkpoints the
entry named nothing and `==` compiled to a generic call. Renaming it restored
the direct kernel call, and the entry is now something a reader can check
against `Basics` rather than a name that used to be there (§G39.5). D142
deleted that entry too, along with the name it pointed at.

**A record was 10% slower at D141**, and that was the price of a mechanism
rather than a regression in one: the witness `Type.Resolve` builds is a real
record with a real lambda in it, and the walker did the same work without
allocating one. D142 bought 15% of it back through the field comparisons, and it
is still the row with the most room in it — a built witness is a value the
specializer understands (§G38.4), so it is a candidate for being hoisted and
shared rather than built at each site.
