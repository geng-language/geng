# `gren-lang/test` on the fork, and the packages that run on it

Status: **survey §TS1–§TS5, written 2026-09-17.** Nothing is built.

This is close-out item 6's first half, "Port `gren-lang/test` and
`test-runner-node`", brought forward inside item 5's first checkpoint by D291
(`m1b-manifest.md` §MF6). 5a ports `gren-toml`, `gren-bignum` and
`gren-civil-time` so the front end can read `geng.toml`, and checks them with
their own unit suites. Those suites run on `gilramir/gren-unit-node`, which runs
on `gren-lang/test`, and none of the three builds on the fork.

Governing decisions: **D2** (`Int` is a 32-bit integer, and `Int64`, `UInt32`
and `UInt64` are types of their own), **A6** (integer arithmetic wraps),
**D158** (`inspect` is a class method, and `Debug.log` carries `Inspect a =>`),
**D45** (the kernel splicer goes: a package's JavaScript is `@extern`), **D72**
and **D271** (a program is a `main : Task Never {}`; `node` keeps no program
API), **D23** (our own packages are ported by hand), **D290** and **D291**.

---

## TS1 · What is true today, measured

### TS1.1 · The stock baselines

Measured on stock `gren` 0.6.6 with each repository at its current `main`, in a
scratch copy:

| suite | result |
|---|---|
| `gren-bignum` `tests/` | 208 passed |
| `gren-civil-time` `tests/` | 101 passed |
| `gren-toml` `tests/` | 266 passed, 714 of them corpus files |
| `gren-toml` `toml-test/`, the official runner v2.2.0 | valid 214 passed, encoder 214 passed, invalid 467 passed |

These are what each port has to reproduce. `gren-argparse` and `gren-unit-node`
have suites too: `gren-argparse`'s runs on `test-runner-node` and
`blaix/gren-effectful-tests`, and `gren-unit-node`'s on itself.

### TS1.2 · `gren-lang/test`'s own suite does not build on stock either

`gren-lang/test` 5.0.0 (2025-07-18) is upstream's current `main`. Its `tests/`
application names `core` 5.0.0, `node` 4.0.0, `test-runner-node` 4.0.0 and
`gren-version` 0.4.0, and was last changed 2024-06-22. With its dependencies
moved to the current releases (`core` 7.4.2, `node` 6.1.3, `test-runner-node`
7.0.0), stock 0.6.6 stops on 3 modules with parse errors: the suite still writes
Gren 0.4's `case … of` in 30 places, and an older arrow syntax. It is 3,572 lines
in ten modules: `FuzzerTests`, `ShrinkingChallengeTests`, `SeedTests`,
`RunnerTests`, `FloatWithinTests`, `PerformanceRegressionTests` and their mains.

So the suite that says whether the fuzzer is right has no baseline anywhere
today, stock included. It is also exactly what a port of the fuzzer has to be
held to.

### TS1.3 · `gren-lang/test` against the fork

8,220 lines in 24 modules and one kernel file. Built as application sources on
the fork, so the compiler reports it module by module:

| kind | where | what |
|---|---|---|
| **kernel JavaScript** | `Gren/Kernel/Test.js` | `_Test_runThunk`, which runs a test's thunk inside `try` and builds `Ok` or `Err` itself |
| **a universal `toString`** | `Test.Internal.toString = Gren.Kernel.Debug.toString`, 13 uses in `Expect` and `Test.Fuzz`; `Debug.toString` 10 more in `Test.Runner.String.Format` and `Simplify`, one of them in a comment | how a failure shows the expected and actual values. The fork has no such function: D158 made `inspect` a method of `Inspect` |
| **UTF-16 lengths** | `String.unitLength` in `AsciiTable` and `Format`, 4 uses | D8 has code points only; `String.count` |
| **constraints** | `Diff` uses `==` at a type variable in 7 signatures; `MicroDictExtra.increment` needs `Ord` | the fork's classes |
| **32-bit unsigned values in `Int`** | §TS1.4 | the fuzzer's design |

The first four are mechanical, and were tried while measuring: `runThunk` as an
`@externPure`, `inspect` for `toString`, `String.count` and the constraints.
After them the reports that remained were `MicroBitwiseExtra`'s, and the modules
that import it were not reached, so what else they hold is not measured.

### TS1.4 · The fuzzer keeps unsigned 32-bit numbers in `Int`

`gren-lang/test`'s fuzzer is Hypothesis's design. A generated value is a
`RandomRun`, a `Queue Int` of choices capped at 65,536, and every fuzzer maps
choices to a value. Shrinking works on the run, not the value: it deletes,
zeroes, sorts, swaps and binary-searches the choices, comparing them as
numbers, and replays the fuzzer. A choice is drawn by
`rollDice n (Random.int 0 n)` and is anything from `0` to `n`.

On stock an `Int` is a double, so a choice may be any unsigned 32-bit number,
and the library relies on it throughout:

- `Fuzz.int` draws from a table whose widest entry is `{ bits = 32 }`
  (`0..4294967295`), through `intBits`, which is `uniformInt ((2 ^ bits) - 1)`.
  `intAtLeast` promises "values in range n..2^32-1".
- `intRange lo hi` fuzzes `hi - lo` and adds `lo`. For `intRange minInt maxInt`
  that difference is 2^32 − 1.
- `Fuzz.float` splits a double's 64 bits into two 32-bit choices, `hi` and
  `lo` (`Fuzz.Float`, 298 lines, and `Simplify.Cmd`'s `MinimizeFloat`). The top
  bit of `hi` is the `isFractional` flag. `int52FromTuple` multiplies by
  `0x0000000100000000`, and the mantissa is shrunk as one 52-bit `Int`
  (`Simplify` 357–385).
- `MicroBitwiseExtra` (166 lines) holds the 52-bit helpers, `ones 32 =
  0xFFFFFFFF`, and `isBitSet` for an index past 32.
- `Fuzz.int32` is `uniformInt 0xFFFFFFFF`, and `Fuzz.Float.fromBytes` writes a
  choice with `Bytes.Encode.unsignedInt32`.

**On the fork none of those numbers is an `Int`.** Four literals are refused
outright, which is how the measurement found them. The rest would compile and
be wrong: a choice above 2^31 − 1 wraps negative (A6), a binary search between 0
and a negative bound never shrinks, and `hi - lo` overflows for any range
wider than an `Int`. **A port that narrowed choices to 31 bits would compile
and pass the three packages' suites, none of which fuzzes, and it would quietly
weaken every integer and float fuzzer.** That is D291's reason for porting it
whole.

### TS1.5 · The runners

- **`test-runner-node` 7.0.0** is 211 lines in two modules. It is a
  `Node.SimpleProgram` through `Init`, 8 uses, both of which the fork deleted
  (§SO14, §SO19).
- **`gilramir/gren-unit-node`** is 1,649 lines, on `gren-argparse`,
  `gren-lang/test` and `node`: `Node.SimpleProgram` 5 times, `Init` twice,
  `Stream.Log` once (now `geng/stream`), and `Debug.toString` once in code.
- **`gilramir/gren-argparse`** is 2,791 lines: `Node.SimpleProgram` and
  `defineSimpleProgram` 10 times, `Init` 3 times, `Stream.Log` once. On the fork
  it fails with `PROBLEM BUILDING DEPENDENCIES` and **no reason, even with
  `GENG_DEP_ERRORS=1`**, which is a reporting defect of the fork's (§TS1.6).

### TS1.6 · Two defects in how the fork reports a dependency's errors

Found while measuring, and not about `gren-lang/test`:

1. **A dependency that imports a module it does not depend on fails with an empty
   report.** `gren-argparse` imports `Stream.Log` without listing `geng/stream`,
   and imports `Init`, which is gone. `GENG_DEP_ERRORS=1` prints `PROBLEM
   BUILDING DEPENDENCIES` with an empty information block. `GENG_DEP_ERRORS`
   exists for exactly this case (CLAUDE.md), and this path does not reach it.
2. **Errors from several modules of one dependency interleave character by
   character.** `gren-lang/test`'s reports for `MicroDictExtra`, `Diff` and
   `MicroBitwiseExtra` came out mixed together and unreadable. The backend is
   not built `-threaded`, so the interleaving is between green threads writing
   to one handle. The same package's errors read cleanly when its `src/` is an
   application's source directory, which is how §TS1.3 was measured.

---

## TS2 · The design

### TS2.1 · A choice is a `UInt32`

The fuzzer's unit of randomness is an unsigned 32-bit number by construction,
and the fork has that type. `RandomRun` becomes a `Queue UInt32`,
`rollDice` draws a `UInt32`, `Simplify` compares, halves and zeroes `UInt32`s,
and every fuzzer converts a choice to its value where it produces one: `Int`
fuzzers through `UInt32.toIntWrap` for a bit pattern or a checked narrowing for
a count, and `Fuzz.float` keeps `hi` and `lo` as two `UInt32`s. The 52-bit
mantissa becomes an `Int64`, which has every bit it needs and a total order.

A `UInt32` is a JavaScript number brought back into range with `>>> 0` (§I12),
so the change costs nothing in speed. `Int64` is a `BigInt` on JavaScript and is
used only for the float mantissa's shrink.

### TS2.2 · A failure shows values through `inspect`

`Expect.equal : a -> a -> Expectation` becomes
`(Eq a, Inspect a) => a -> a -> Expectation`, and so on through `Expect` and
the fuzz entry points that report a counterexample. It is what D158 did to
`Debug.log`, for the same reason: a value becomes text through a class the type
answers, not through a walker that reads the runtime representation. A test
that compares values of a concrete type is unchanged, since the instance is
found. A test that compares a type with a function in it no longer compiles,
which is the fork's `Eq` rule and not this port's.

### TS2.3 · The rest

- `runThunk` is `@externPure(js, "Test", "runThunkWith")` taking the two
  constructors, since an implementation file may not name a Geng constructor.
- The runners become task mains: `Test.Runner.Node.run : Test -> Task Never {}`,
  and the same for `gren-unit-node`'s entry points and `gren-argparse`'s
  `Argparse.Program`.
- `gren-lang/test`'s own suite is first brought to current syntax **on stock**,
  so it has a baseline, and then ported.

---

## TS3 · Steps

1. **A stock baseline for `gren-lang/test`'s suite**: its `tests/` brought to
   Gren 0.6.6's syntax and to `core` 7.4.2, `node` 6.1.3 and `test-runner-node`
   7.0.0, run on stock, and its counts recorded. A commit on `geng` that changes
   only the tests.
2. **`test-runner-node`** as a task main.
3. **`gren-lang/test`**: §TS2, until its suite passes on the fork with step 1's
   counts.
4. **`gren-argparse` and `gren-unit-node`** as task mains, with `gren-unit-node`'s
   suite.
5. **`gren-bignum`, `gren-civil-time`, `gren-toml`**, each until its suite
   passes with §TS1.1's counts, and `gren-toml` until the conformance runner
   does.

Steps 2 to 5 each end with a commit in the repository they change. Step 5
is 5a's checkpoint in this repository.

---

## TS4 · The questions

1. **Are choices `UInt32`?** *Leaning: yes* (§TS2.1). The alternative is `Int64`
   everywhere, which is simpler arithmetic and a `BigInt` per choice on
   JavaScript, in the loop that replays a fuzzer a hundred times per test.
2. **Does the assertion API take `Inspect a =>`?** *Leaning: yes* (§TS2.2), as
   D158 did for `Debug.log`. This changes `gren-lang/test`'s public signatures,
   which is what a port under D23 is allowed to do.
3. **Is upstream's stale test suite fixed on stock first?** *Leaning: yes*
   (§TS3 step 1). Without it the fuzzer's port has nothing to be compared with.
4. **Where does `gren-lang/test`'s and `test-runner-node`'s `geng` work get
   backed up?** Both are upstream's repositories, so `scripts/push.sh` needs a
   backup remote for each, as `gren-lang-core` has. *This is Gilbert's: two
   repositories to create, `github.com/gilramir/gren-lang-test` and
   `github.com/gilramir/gren-lang-test-runner-node`.* Nothing local waits on it,
   but until they exist the work in those two checkouts is on this machine only.

## TS5 · Corpus and gate obligations

None of this is a corpus case: a library's own suite is its check. What this
repository holds is where each suite is and how it was run, the counts, and, once
item 5 ends, a script that runs all of them against the fork. Registered, not
built: the two reporting defects of §TS1.6.
