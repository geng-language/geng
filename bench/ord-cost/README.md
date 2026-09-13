# What `Ord` costs at runtime

Since D131 every `<` is a call to `Ord`'s `compare` that answers an `Order`.
`Array.sort` is `sortWith compare` rather than the kernel's structural sort,
and `Array.sortBy` computes two keys per comparison where the kernel computed
one per element. `docs/open-items.md` registered that none of this had been
measured. This is the measurement, and `docs/m1b-classes.md` §G47.5 is where
the numbers are read.

Five programs, one shape each (`src/Shapes.gren` says what each one isolates):
`SortInts`, `SortBy`, `Decorated`, `LessThan`, `DictInts`. Each runs its shape
`rounds` times over `size` values and prints a checksum, which has to agree
between every build.

## Running it

The sources compile against both `core`s: they avoid `modBy`, which lives in a
different module on each side. `gren.json` here points at the fork. For the
stock column, copy `src/` into a scratch directory next to a `gren.json` that
names published `gren-lang/core` 7.4.2, and build there with devbox's `gren`.

```bash
export PATH=../../.devbox/nix/profile/default/bin:$PATH
export GREN_BIN=../../vendor/gren-lang/compiler/gren
APP=../../vendor/gren-lang/compiler/app

for m in SortInts SortBy Decorated LessThan DictInts; do
    GENG_CORE_PASSES=none node $APP make $m --output=app-$m             # no passes
    node $APP make $m --output=spec-$m          # the default since D169: all three passes
done
```

Do not leave the fork's `GREN_BIN` exported for the stock build. Stock's front
end honours it too, and would run the fork's backend.

**Read it as a difference.** The input is built once, outside the rounds, so a
round's cost is `(time at rounds = 1001 − time at rounds = 1) / 1000`. The wall
clock of a single run measures node's startup and the input.
§G47.5 took the best of three at each round count.
