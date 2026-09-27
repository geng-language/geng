# How deep recursion goes, on each backend

Programs the corpus cannot hold, because what they measure is where a backend's
stack runs out, and one of them *crashes* on the build without passes.

- `src/Main.geng` recurses 200,000 deep in tail position, twice: once through
  an `if` and once through a `when`, so that the tail call is inside a branch
  body the decision-tree pass moves.
- `src/Joins.geng` has two `when`s whose last branch is reached from more than
  one leaf of the decision tree, which is the shape `docs/core.md` C15's join
  points exist for.
- `src/Shapes.geng` holds the shapes `docs/open-items.md`'s pre-M3 gate asks
  about, each run at 1,000, 5,000, 10,000, 100,000, a million and ten million
  deep, with a line printed after each, so that where a build's stack runs out
  is the last line it printed. Each has a root module of its own, so that one
  crash hides nothing else:

  | root | shape |
  |---|---|
  | `LocalSelf` | a local function calling itself in tail position: the control |
  | `LocalPair` | `isEven`/`isOdd` as `let` functions, every call between them in tail position |
  | `LocalAcc` | a local pair of two arguments, with an accumulator and a capture |
  | `LocalThree` | three local functions in a cycle, every call in tail position |
  | `TopPair` | `isEven`/`isOdd` at the top level |
  | `NonTail` | a local pair whose calls are not in tail position |

## Running it

With the fork built (`devbox run build` in `vendor/gren-lang/compiler`):

```bash
./run.sh                    # every root
./run.sh LocalPair TopPair  # some of them
```

`js/` and `beam/` are two projects over the one `src/`. Each root is built
three ways: on node as `geng-hs` builds it, on node with `GENG_CORE_PASSES=none`
as `geng-hs-nopasses` does, and on the BEAM. Each run is under a 4 GB memory
cap, since the BEAM has no stack limit and `NonTail` grows its heap instead.

## What it said, 2026-09-26

Node 22 as devbox has it, and the fork at compiler 3ce40013. The deepest of the
six depths each build finished:

| root | node | node, no passes | BEAM |
|---|---|---|---|
| `Main` (200,000) | finishes | `RangeError` | finishes |
| `Joins` | finishes | finishes | finishes |
| `LocalSelf` | 10,000,000 | 1,000 | 10,000,000 |
| `LocalPair` | 5,000 | 5,000 | 10,000,000 |
| `LocalAcc` | 1,000 | 1,000 | 10,000,000 |
| `LocalThree` | 1,000 | 1,000 | 10,000,000 |
| `TopPair` | 5,000 | 5,000 | 10,000,000 |
| `NonTail` | 5,000 | 5,000 | 10,000,000 |

Every value printed is the same on all three builds.

- **On node, only self-recursion is a loop**, and only with the passes:
  `Core.Pass.TailCall` makes it one. Every mutual shape overflows at the same
  depth with the passes as without, since no pass touches them. The groups of
  two-argument members (`LocalAcc`, `LocalThree`) overflow sooner, between
  1,000 and 5,000, since a call between members of two arguments is
  `A2(down, …)`, which calls `down.a2`: two frames a call where a member of
  one argument is called directly in one.
- **On the BEAM, all six are unbounded.** A tail call between members is a
  tail call: D397 (`docs/m2-beam.md` §BM28) emits a local group as one `fun`
  that dispatches on a member's index, and a top-level group is module
  functions. `NonTail` is ten million deep in the heap, which grows where a
  JavaScript stack cannot.

### Since D479, 2026-09-26

`Core.Pass.Mutual` makes a local group whose calls to one another are all tail
calls one function, which `TailCall` makes a loop (`docs/pre-m3-tail.md` §MT5).
On node with the passes, `LocalPair`, `LocalAcc` and `LocalThree` now finish
all six depths, ten million included, and print what the BEAM prints.
`TopPair` and `NonTail` still stop after 5,000, which the pass does not reach;
the no-passes build is unchanged.

## The pre-M3 survey

`docs/pre-m3-tail.md` is what these measured for `open-items.md`'s pre-M3 gate.
Two more tools are here for it:

```bash
./census.py dump            # the wire Core of the corpus, the suites and the compiler
./census.py report -v       # every recursive group, and where its calls are
./census.py report --passed # the same after the passes
./cost.sh                   # Cost.geng's variants, six runs each on both backends
```

`census.py dump` writes to `.harness-work/tail-census/` and takes about ten
minutes. `Cost.geng` writes each shape as it is and as the candidate rewrite
would leave it; its roots are `CostPairOriginal`, `CostPairIndexed`,
`CostAccOriginal`, `CostAccIndexed` and `CostAccSum`.

## Ported, 2026-09-26

This project was a `gren.json` on published `core` 7.4.2 and `node` 6.1.3, which
the fork cannot build (`open-items.md`, the `bench/` item). It is now two
`geng.toml`s over the vendored `core`, printing through `Console` rather than
`node`'s streams so that it builds for the BEAM too. Two things changed in
`Main` besides the platform:

- `sumWhen` walked the array with `Array.popFirst`, which copies the rest of the
  array on both backends (an `Array` is a flat array on each), so the loop was
  quadratic: 70 seconds on node and more than 300 on the BEAM at 200,000. It
  walks by index now, which keeps the tail call inside a `when` branch and is
  what the program measures.
- The sums were 20,000,100,000 and 19,999,900,000 in 2026-09-05's table, past
  the 32-bit `Int` D2 made later, so they wrapped. Each step adds a digit now.

2026-09-05's measurement of the retired pipelines, with the program sizes each
built, is in the git history of this file.
