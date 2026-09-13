# What the Core→Core passes are worth, and what they cost

Two programs the corpus cannot hold, because what they measure is not an answer:
one of them *crashes* without the tail-call pass, and the other is about the
shape of the generated JavaScript rather than about a value.

`src/Main.gren` recurses 200,000 deep in tail position, twice — once through an
`if` and once through a `when` over `Array.popFirst`, so that the tail call is
inside a branch body the decision-tree pass moves.

`src/Joins.gren` has two `when`s whose last branch is reached from more than one
leaf of the decision tree, which is the shape `docs/core.md` C15's join points
exist for.

## Running it

From this directory, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`):

```bash
export GREN_BIN=../../vendor/gren-lang/compiler/gren
APP=../../vendor/gren-lang/compiler/app

node $APP make Main --output=app-core                                   # no passes
GENG_CORE_PASSES=case,tailcall \
    node $APP make Main --output=app-passes                             # both passes
```

The output has to be extensionless: a `.js` output is a module for someone else
to import, and only the other kind runs itself under `node`.

## What it said, 2026-09-05

The table below has three rows because there were three ways to build this
program when it was measured. Two of them were the old pipeline and the
Core-path-through-it, both retired in §J18; what is left is the two rows the
`geng-hs-nopasses` and `geng-hs` targets are (the second ran the passes as
`geng-hs-passes` until D169 made them the default).

| | `countDown 200000` | `sumWhen 200000` |
|---|---|---|
| Optimize path (`geng-hs`) | 20000100000 | 19999900000 |
| Core, no passes | **`RangeError: Maximum call stack size exceeded`** | — |
| Core, both passes | 20000100000 | 19999900000 |

That crash is `docs/m1a-js-on-core.md` §J3 item 4 in one line: the Core path did
no tail-call rewriting, so deep self-recursion grew the JS stack where it did
not before. `Core.Pass.TailCall` is what closes it, and the generated function
is the same `label: while (true) { … continue label; }` the Optimize path emits.

Sizes, whole program including `core` and `node`, dev mode:

| | `Main` | `Joins` |
|---|---|---|
| Optimize path | 97,832 | 97,427 |
| Core, no passes | 99,425 | 99,175 |
| Core, both passes | 101,144 | 101,131 |

So the passes cost about 1.7% of bytes on programs this size. That is the
expected direction: a naive right-nested chain is *smaller* than a decision
tree — it repeats tests rather than duplicating structure — and what the tree
buys is tests not performed, which these programs are too small to show. The
pass exists because C4 promised it and because C15's join points need a
producer, not because it makes small programs smaller.
