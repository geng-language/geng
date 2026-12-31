# `gren-lang/test` on the fork, and the packages that run on it

Status: **survey §TS1–§TS5, written 2026-09-17. Built §TS6, 2026-09-17:** every
suite in §TS1.1 passes on the fork with its stock count. **§TS7, 2026-09-17:**
`core`'s own suite passes on the fork, 731 tests where stock's pin ran 741, each
difference accounted for, and every suite here is the tenth gate (D327). Close-out
item 6 is done.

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

---

## TS6 · Built

§TS2's design was built as surveyed, with §TS4's first three leanings taken.
The fourth is answered too: Gilbert created `github.com/gilramir/gren-lang-test`
and `github.com/gilramir/gren-lang-test-runner-node` on 2026-09-17, both
holding upstream's `main` at the pinned commit, and both checkouts' `gilramir`
remotes and `vendor-pins.tsv` rows already name them.

### TS6.1 · What was measured

Each suite was built on the fork with `GENG_DEP_ERRORS=1`, against the `geng`
branches of every repository it depends on as `local:` paths, and run on node 22:

| suite | stock | fork |
|---|---|---|
| `gren-lang/test` `TestsMain` | 382 (after step 1, `ba0eefa`) | 382, three runs |
| `gren-lang/test` `SeedTestsMain` | 1 | 1 |
| `gren-unit-node` `tests/` | 35 | 35 |
| `gren-bignum` `tests/` | 208 | 208 |
| `gren-civil-time` `tests/` | 101 | 101 |
| `gren-civil-time` `tests/probe.sh`, every day, second and offset | not measured | 3, in 8.3 s |
| `gren-toml` `tests/` | 266 | 266 |
| `gren-toml` `toml-test/`, runner v2.2.0 | 214, 214, 467 | 214, 214, 467 |

| repository | `geng` commits |
|---|---|
| `gren-lang/test` | `ba0eefa` step 1, `528a8d9` the port, `1ab2081` §TS6.2's float refusal |
| `gren-lang/test-runner-node` | `936011c` |
| `gren-lang/node` | `42bfb66` D292 |
| `gilramir/gren-argparse` | `e66f0c5` |
| `gilramir/gren-unit-node` | `a90829a` |
| `gilramir/gren-bignum` | `88dc190` |
| `gilramir/gren-civil-time` | `f18cfb4` |
| `gilramir/gren-toml` | `42c87e8` |
| `gren-lang/core` | `4c3a760` D294 |
| `gren-lang/compiler` | `8c51a9db` D293 |

With D293 and D294 in, `cabal test` passes 385 of 385, and all eight gates
pass. `run.py` is at 936 case-runs, which is 8b's 930 plus the new case's six:
five passes and a stock skip. `core-golden`'s moves are in §TS6.5.

### TS6.2 · `gren-lang/test`

- **A choice is a `UInt32`** (§TS4.1). `RandomRun` is a `Queue UInt32`. The
  shrinker's arithmetic on a choice (`replace`, `update`, a binary search's
  bounds) is `Int64`, and a result outside `UInt32` is skipped rather than
  wrapped. The binary search's midpoint is `low + (high - low + 1) // 2`, which
  rounds a half up as stock's did. `Fuzz.Float` keeps `hi` and `lo` as
  `UInt32`s and the mantissa as an `Int64`. `intRange` works out its width as a
  `UInt32` and adds `lo` back with wrapping arithmetic, so `intRange minInt
  maxInt` covers the whole of `Int`.
- **Failures show values with `inspect`** (§TS4.2). `Expect`, `Test.fuzz`,
  `fuzz2`, `fuzz3`, `fuzzWith` and `Test.Fuzz` take `Inspect a =>`.
  `withinCompare` answers `False` for a NaN on either side, since the fork's
  `==` on `Float` is lawful and NaN equals NaN.
- **`runThunk`** is `@externPure(js, "Test", "runThunkWith")`, handed `Ok` and
  `Err` as functions. The label hash is FNV-1a on exact `UInt32` arithmetic.
- **The seed constants were recorded again.** Both inputs to them changed:
  the fork's `Random` is a correct PCG (`gren-lang/core#146`), and the hash is
  exact. Stock's 2, 70, 110, 8,759 and −95 are 20,229, −3, 98, 38 and 17. What
  `SeedTests` checks is unchanged: the same label gets the same number, and the
  structure around it does not move it.
- **Some tests changed where they read a value's text or a stock width.** `FuzzerTests`'
  `isInt` works on the number rather than on `String.fromFloat`, which on the
  fork writes `0.0`. It still classifies as stock did: a value of 1e21 or more
  is not an int, one of 2^53 or more is, and anything else is checked with an
  `Int64` truncation. `intAtLeast` and `intAtMost` check the half of `Int` they
  promise rather than `2^32 - 1`. The exception test overflows the stack and
  expects `RangeError: Maximum call stack size exceeded`. The `floatRange`
  "(0,+) non-zero" row expects `5`, which is what it shrinks to on stock too
  (§TS6.6).
- **`Expect.equal` refuses a float by asking whether it is whole** (`1ab2081`),
  which `gren-bignum`'s suite found. Stock asks whether the printed value reads
  as a float and not as an int. Stock printed a whole double below 1e21 with no
  fraction, so `Expect.equal 1.8446744073709552e19 x` was allowed. On the fork
  `inspect` prints the fraction and `String.toInt` stops at 32 bits, so the same
  assertion was refused. The question is now asked of the number, with stock's
  answers.

### TS6.3 · The runners, and D292

**D292: `Terminal.describe : Task x (Maybe Description)` answers the attached
terminal's colour depth, columns and rows, with no `@capability`.** A test runner
formats its output to the terminal, and D258 lets only the application call
`Terminal.initialize`, so a library could not learn the width it was printing
into. `describe` mints no `Permission`: it cannot write to the terminal or
change its mode, only read three facts `Terminal.initialize` would have
reported.

- `Test.Runner.Node.run : Test -> Task Never {}` and `runWithOptions` take
  `{ runs, seed }`. A failure sets the exit code through `Node.setExitCode 1`.
- `Argparse.Program`'s `run`, `runWithContext`, `runRoot` and
  `runRootWithContext` take the `Node.Environment` as their first argument, and
  so does `init`. A library cannot call `Node.getEnvironment` (D258), and the
  application already has one.
- `gren-unit-node`'s `run` and `runWith` take the environment the same way.
  `runWith`'s `init` is a `Task Never perms`, and a new `fileSystem : perms ->
  Maybe FileSystem.Permission` picks the permission `--junit-xml` writes with.
  Stock acquired one for itself through `Init`, which a library cannot do now.

`gren-argparse`'s examples and its own suite, which runs on
`blaix/gren-effectful-tests`, are not ported.

### TS6.4 · The three packages

- **`gren-bignum`.** Its 24-bit limbs were chosen so that a limb times a limb
  plus a carry stays under 2^53, and on the fork that product overflows an
  `Int`. The five steps that form one (`mulByLimb`, `magDivModLimb`,
  `magShiftLeftBits`, `magShiftRightBits`, `longDivide`'s estimate) multiply
  in `Int64`, and each comes back to `Int` as a carry and a limb, or as a
  quotient under 2^25. The limbs stay 24 bits, because the 24 was chosen for
  the bases it slices into. `fromFloat` truncated with `Math.truncate`, which
  saturates at 2^31 on the fork, so it has a float-to-float truncation.
  `toInt` refuses outside 32 bits. `fromInt64` and `toInt64` are new, and
  `fromInt` goes through `fromInt64`. The differential suite's judge is `Int64`
  rather than `Int`, so the pairs around 2^24 and 2^48 are still checked.
  `BigDecimal.TooLong`'s `digits` is an `Int64`.
- **`gren-civil-time`.** `toPosix` and `fromPosix` count milliseconds in
  `Int64`, since `Time.posixToMillis` answers one. `fromPosix`'s floored
  division uses `modBy` rather than `Math.floor` on a `Float`.
  `DateTime.fromString` measures with `String.count`, which counts code points
  as `slice` does. The four types derive `Eq` and `Inspect`.
- **`gren-toml`.** `parseBytes` takes the byte order mark off itself (§TS6.6).
  Its character constants are literals, since `Char.fromCode` answers a `Maybe`.
  An eight-digit `\U` escape is held at `0x110000` while its digits
  accumulate, so the scalar-value check never sees a value that wrapped
  negative. `Char.fromCode` would have refused one anyway, so no wrong
  character got through.

Its unit suite needed D293 before it built.

### TS6.5 · D293 and D294, two gaps in the fork the suites found

**D293: a closed record derives wherever it sits in a transparent type,
including as the argument of a type constructor.** `gren-toml`'s
`Ast.TriviaPiece` has a variant `Break { comment : Maybe Comment, newline :
Newline }`, and on the fork it had no `Eq`. `Canonicalize.Implicit` still
applied §G37.4's rule that a record in an argument position cannot derive,
because nothing could supply its witness. D140 retired that reason: the
resolver builds a record's witness from its fields' witnesses, for `Eq`, `Ord`
and `Inspect`. The explicit `@derive` path already relied on this, and the
implicit one never learned it. The predicate drops its `Position`: a closed
record derives when its fields do. `accept/derive-record-argument` holds a
`Maybe` of a record, an `Array` of records and a record nested in a record in
a `Maybe`, for all three classes, across a module boundary. It fails with the
fork before this change and passes on all five `geng-*` targets after it. It is not
only new code that derives more. Types already in the tree now get instances
the old rule refused, and `core-golden` shows them. `FileSystem.WatchEvent`
holds a `Maybe Path` and now derives, so `node-filesystem-watch`'s `Case.core`
gained its `Event`'s three instances. Five dependency digests moved:
`FileSystem`, `Json.Value` and `Json.Decode` by D293, `Time` by D294, and
`Terminal` by D292's `describe`, which landed after the digests were last
recorded. One of these is registered rather than accepted
without a decision. **`Json.Value.Value` now derives `Ord`**, beside the
`Eq` and `Inspect` that `m1b-json.md` §O13 wrote. §O13.2 wrote `Eq` with its
own stack so that deep values compare, and the derived `compare` has no such
stack. Nothing decided that a JSON value has an order.

**D294: `Time.Posix` and `Time.Duration` derive `Eq`, `Ord` and `Inspect`, and
`Time.Zone` derives `Eq` and `Inspect`.** They are abstract, so §2.5 gives them
no instance unless `Time` asks for one. It had not, so `gren-civil-time`'s
suite could not compare two `Posix` values with `==`, which stock allows.
`Posix` and `Duration` are one `Int64`, and their order is the obvious one.
A `Zone` is an offset and a list of eras. Equality and a rendering mean
something for it, and an order would not. `time-every`'s `Case.core` gained its `Tick`'s three
instances, since `Tick` holds a `Posix`.

### TS6.6 · Findings

- **Two stock defects in `gren-lang/test`**, both written up and filed, as `test#2` and `test#4`:
  - `test-int52-low-half-signed.md`: `int52FromTuple` applies the signed
    `keepBits 32` after `signedToUnsigned`, so `Fuzz.float` turns the choice
    `(0, 0xFFFFFFFF)` into `-1`.
  - `test-simplify-check-is-substring.md`: the suite checks a shrink with
    `String.contains`, and `floatRange`'s row passes because `"5"` is inside
    `"1.1102230246251567e-15"`.

  The tracker has one issue, closed and unrelated. Neither defect is in the
  port: it keeps the halves as `UInt32`, and its row expects `5`.
- **A package that read a file through `Bytes.toString` depended on stock
  removing a byte order mark.** The fork keeps U+FEFF (`m1b-protobuf.md`
  §Q14.1, `gren-lang/core#155`). `gren-toml`'s `parseBytes` took the mark off
  itself when the bytes began with one, and its test corpus put one back.
  Together they gave the same text on stock. On the fork, four tests failed
  until both were changed.
- **`Math.truncate` saturating at 2^31 is a port hazard.** Code written for
  stock uses it as float truncation, on values of any size. `gren-bignum` had
  two such uses and neither was a compile error. The fork has no exposed
  float-to-float truncation, so each package writes its own through `Int64`
  below 2^52.
- `Debug.todo` answers a closure rather than crashing (`open-items.md`), and
  the suite's helpers use it for their unreachable branches, such as
  `testSimplifyingWith`'s. A test that reached one would not fail there.

### TS6.7 · What is left

- `core`'s own suite, the other half of close-out item 6, has not been tried
  against the port. *Done in §TS7.*
- §TS5's script that runs all of these suites against the fork is not written.
  *It is `harness/suites.py`, and a gate (§TS7.4, D327).*
- `gren-argparse`'s examples and suite are not ported (§TS6.3).

---

## TS7 · `core`'s own suite

`core/tests` pinned published `gren-lang/test` 5.0.0, which does not build
against the fork's `core` (`open-items.md`, found in `m1b-str.md` §T21.4). With
§TS6's ports it is a `geng.toml` application like `gren-lang/test`'s own
`tests/`: its dependencies are `[sources]` paths to the `geng` checkouts, its
`geng.lock` is committed (D316), its sources are `.geng`, as D323 said
upstream's suites would be once ported, and `Main` is a `main : Task Never {}`.

### TS7.1 · What was measured

| build | `core` | tests | passed | failed |
|---|---|---|---|---|
| stock 0.6.6, published `test` 5.0.0, `test-runner-node` 7.0.0 | the fork point, `ee36bbf` | the pin's | 741, twice | 0 |
| the fork | `geng` | ported | 731, three runs | 0 |
| the fork, `--optimize` | `geng` | ported | 731 | 0 |

Every one of the ten is accounted for:

| | tests | why |
|---|---|---|
| stock, at the pin | 741 | |
| `String`'s `*Units` family | −12 | deleted with the functions (D164, `b78edb4`) |
| `Test.Regex` | −6 | `String.Regex` left `core` (D165, `8afd694`) |
| the parser's astral characters | +7 | added with the fix for `gren-lang/core#138` (`c887492`) |
| `Array.Builder`'s "Cannot detect mutation with equality" | −1 | §TS7.2 |
| `Json.Decode.int` past 32 bits | +2 | §TS7.2 |
| the fork | **731** | |

The first three were in `core/tests` before this port, and nothing had run them.

### TS7.2 · What the port changed

Nothing in `core` changed. The suite found no defect in the fork: every change
is to a test, and each is one of these.

- **A test written against a stock width moved to the fork's.** `String.toInt`'s
  four rows around 2^53, added upstream with `core#135`, are the ends of `Int`'s
  range and one past each (D2). `Json.Decode.int`'s "large int" rows decoded
  1801439850948, which D214 refuses. They decode 2147483647 and -2147483648, and
  two new rows keep upstream's number as a refusal. `CodeGen`'s hex literals
  above 2^31 are `u32` literals, since what they test is that the literal is
  emitted whole.
- **A test that cannot be written on the fork is deleted where it stood**, with
  a comment saying why. There is one. "Cannot detect mutation with equality"
  compared two `Array.Builder`s with `==`. A `Builder` is the transient and has
  no `Eq` (D240), so the mutation it guarded against cannot be observed that
  way at all.
- **`number` is an ordinary type variable** (D131). `CodeGen`'s four
  annotations that used it as the magic one are `Num number =>`.
- **An `==` at a value with no type of its own needs one.** Stock's `==` was
  untyped, so `Expect.equal [] (Set.toArray Set.empty)` compiled, and on the
  fork it is `AMBIGUOUS TYPE`, since the instance is chosen by the element type.
  There are 17 such sites, in `Array`, `ArrayBuilder`, `Dict`, `Result`, `Set` and
  `String.Parser`. Each is fixed with a signature on a `let` or a top-level
  value. None needed an expression annotation, which the language does not
  have. Three helpers that pass a value to `Expect.equal` gained `Eq a =>` or
  `(Eq a, Inspect a) =>`.
- **Renamed or moved API.** `Debug.toString` is `inspect` (D158), in eight
  `Basics` rows and five of `String.Parser`'s failure messages. `Math.modBy` and
  `Math.remainderBy` are `Basics`'s. `Char.fromCode` answers a `Maybe`. The runner
  is a task main (D292).

**`inspect` prints what `Debug.toString` printed** for all eight of `Basics`'
rows, whose expected text did not change: an `Int`, the float `42.52`, a `Char`
and its quote escapes, a `String` and its escapes, and `{ field = [0] }`.

### TS7.3 · Stock's view of the same suite

The ported suite cannot be built by stock, since the fork's `core` is Geng. The
stock count is the pin's suite on the pin's `core`, and the table in §TS7.1 is
what connects the two. `core`'s `devbox.json` still has upstream's `test:unit`
script, `gren run Main`, which stock can no longer run in `tests/`. Nothing on
the `geng` branch runs `devbox` scripts, so it is left as upstream wrote it.

### TS7.4 · The gate

**D327: every suite in this document is a gate, `harness/suites.py`, held to its
exact count.** §TS5 asked for a script, and a script is what `core/tests` already
was: it stopped building at D131, and nothing noticed until §T21.4 tried it. A
gate would have caught it the day it broke. The gate builds each suite with the
fork and `GENG_DEP_ERRORS=1` into `.harness-work/suites/`, runs it on node, and
requires the recorded count, passed and failed, so a suite that loses tests fails
as surely as one whose tests fail. Seven suites: `core` 731, `gren-lang/test`'s
`TestsMain` 382 and `SeedTestsMain` 1, `gren-unit-node` 35, `gren-bignum` 208,
`gren-civil-time` 101 and its probe 3, `gren-toml` 266, and toml-test v2.2.0
against `gren-toml`'s interfaces, 214, 214 and 467. With warm caches it takes 16 s on its own,
the civil-time probe being 10 s of that, and 55 s beside the other nine gates. Both ways of failing were checked by
breaking a test: a `core` row answered `passed 730, failed 1`, and a `gren-bignum`
assertion answered `passed 207, failed 1`, and each failed the gate.

The toml-test binary is not in the tree. `toml-test/conformance.sh` installs it
with `go install`, and the gate fails with that instruction when it is missing.

## TS8 · The compiler's own packages' suites

`open-items.md` registered upstream's runners as unbuilt since D131 (§SO19,
D276): `core/integration_tests`, `node`'s two, `compiler-common/tests`,
`compiler-node/tests`, and `gren-format`'s. Asked before M2 which tests were
missing (2026-09-18), these two were first, because M2's backend is a Geng
program and M4 grows out of `compiler-common`, and the X20 refactor that opens
M2 is in the driver `compiler-node` tests. Each is a port on §TS7's pattern: a
`geng.toml` application with `[sources]` paths to the `geng` checkouts, `.geng`
sources, a task main, and a row in `harness/suites.py` with its count.

### TS8.1 · What was measured

| suite | tests | failed |
|---|---|---|
| `compiler-common/tests` | **403** | 0 |
| `compiler-node/tests` | **75** | 0 |
| `compiler-node/integration-tests` (`node --test`) | **10** | 0 |

There is no stock count to set beside them. `compiler-common/tests` named
`core` as `local:../../core`, which has been Geng since D131, so no stock build
of it has existed since; and `compiler-node/tests` pinned published
`compiler-common` 3.0.0 and `parser` 6.2.0.

### TS8.2 · What the port of `compiler-common/tests` changed

The suite had not been run since the fork's parser grew classes, suffixes and
text literals, and nearly every module needed something. Nothing was deleted
for being unportable.

- **A parse result carried the parser's context, which has no `Eq`.**
  `String.Parser.Advanced.DeadEnd` holds the payload, and this parser's payload
  holds its comments as an `Array.Builder`, the transient (D240), which has
  neither `Eq` nor `Inspect`. So no test comparing a failure could compile.
  `Test.Compiler.Parse.Run.run` is `Parser.run` with each dead end's payload
  dropped, and the twelve parser test modules call it.
- **Two opaque types derive.** `ModuleName` has `@derive(Eq, Inspect)` and
  `SemanticVersionRange` gained `Inspect`. The rest needed nothing: a type whose
  constructors are exposed has structural instances already, and the compiler
  refuses a redundant `@derive` on one.
- **A number literal is its text** (D153). `Number.Integer 5` is
  `Number.Integer { text = "5", suffix = Nothing }` throughout, `PInt`'s
  `value` is `text` and `suffix`, and `Test.Compiler.Parse.Number` gained a
  `Suffixes` group: the eight suffixes of D154 and D348, a negative literal
  keeping its suffix, `1.5i64` read (the frontend refuses it), `0xFFu8`,
  `0xFFf32` as three more hex digits, and `42i640`, `42i32` and `42_` refused
  (§NI2.5). Upstream's hex rows just below 2^53 tested `hexFolder`'s float
  rounding. A hex literal no longer folds, so they test `hexParser`, which
  still does for escapes, inside the 32-bit `Int` (D2).
- **`PackageName` is K7's.** The `author/name` tests are replaced by the rules
  `fromString` states for a URL path: `core`, hosts and elements, twenty
  refusals, `isPrefix`, `hasPrefix` and `dropPrefix` a whole element at a time,
  `toFileName`'s escapes, and `isCore`.
- **`Dependencies` is K9's.** Upstream's `solve` went with its solver. The
  tests are minimal version selection in its three steps: what `wanted` asks
  for (lower bounds, pins, a passed-over version's requirements, order and no
  repeats), what `select` chooses (the highest asked for, the pin, reachability
  through the chosen version, a cycle), and what `check` reports and why.
- **The AST grew.** `Module` has `prims` and `externs`, `Value` has
  `capability` (D258).
- **Smaller things.** `Debug.toString` is `inspect`. One test written for D279
  called `Result.isOk`, which `Result` does not expose, so it had never compiled.
  It is `Expect.err`. `(-10)` as a pattern is refused (`m1b-int.md` §I20), and
  the test that expected a `PInt` of `-10` expects the refusal. A helper that
  inspects or compares a value of a type variable says `Inspect e =>` or
  `(Eq a, Inspect a, Inspect e) =>`.

### TS8.3 · It found a specializer defect

The first full run threw in two tests and neither module threw alone: one
test's `inspect` ran another module's instance. A record's witness was keyed
by its type before the copy's type variables were fixed, so two generic helpers
constrained at `Located a` shared one specialized `Expect.equal`. That is
`m1b-classes.md` §G53, **D351**, with `accept/record-witness-per-copy`.

### TS8.4 · And a parser disagreement, through the coverage tool

`gren-coverage-node` (§TS9) indexes a package with this parser, and it refused
two of `compiler-common`'s own modules, which `geng make` compiles. That is
`m1a-fmt.md` §F13, **D352**: upstream's `compiler-common#11` and `#14`, one
indentation rule written differently in the two parsers. `open-items.md` had
the `when` half registered. `Test.Compiler.Parse.Indentation` holds the rule, and
its twelve tests were each checked against `geng make` first. `fmt.py` now reads
every package the fork builds, which is where it would have been caught.

### TS8.5 · `compiler-node`

Of `compiler-node/tests`' 17 modules, `Main` imported two, `Test.Cli.Parser` and
`Test.Cli.PrettyPrinter`. The other fourteen were copies of `compiler-common`'s
tests from before the two packages split, which nothing compiled, and they are
deleted. `compiler-common`'s own suite is where those tests live. The two that
ran needed three things. `Cli.PrettyPrinter.Document` is opaque and derives
`Eq` and `Inspect`, since `CommandParseResult` carries one. A `.geng` file name
wherever the tests passed a `.gren` one, since `grenFileParser` takes `.geng`
only (§MF10), and one new test that a `.gren` file is refused. And one
`Expect.equal []` at an element type nothing fixed, which a typed `let` fixes.
75 pass.

`compiler-node/integration-tests` was ported at §MF8 and passed 10 of 10 then,
but no gate ran it. It is a `node --test` script over a built `bin/app`, so
`suites.py` gains a fourth kind, `node-test`: the program is built into the
project where the script expects it, the script's `# pass` and `# fail` are
the counts, and a missing `node_modules` fails the run and says to run
`npm ci` there, as a missing toml-test binary does. Its three lock tests are
timing tests. A holder sleeps 1000 ms while a second process retries three
times at 500 ms. All ten passed on their own, and in one run made while the
other nine gates were running, at a load average of 20, two of them failed:
"Already Locked" where the retrying process should have got the lock. That is
recorded here rather than excused. The gates are run together, and §TS8.6 says
what this one did there.

### TS8.6 · Gates

10 of 10, run together on 2026-09-18 after D351 and D352, with `fmt.py` run
again on its own after the two fixtures were re-recorded. `run.py`: 1,056
case-runs, 909 pass, 33 diverge, 114 skip. The five more passes are
`accept/record-witness-per-copy` on the fork's five targets, and the one more
skip is the same case on stock, which lacks `classes`. `core-golden.py`: 128
items, the new case's goldens recorded and nothing else moved. So D351 changed
no Core the corpus already had. `wire.py`'s `SIZES.txt` and `COVERAGE.txt` count
that case's two modules (216, from 214). `fmt.py`: 488 sources parse, format
and are idempotent, the `packages` tree among them, 371 fixtures reproduced,
and no Core changed. `suites.py`: 10 of 10, with `compiler-node-cli`'s lock
tests passing this time beside the other nine gates. `repl`, `spike`, `cache`,
`proto` and `resolve` unmoved.

## TS9 · Coverage: what the tests run, and what they never do

The differential harness checks exactly the code the corpus runs. A function in
`core` that no case calls is checked on no backend, and M2's backend will be held
to the same corpus. So before M2 the question "which tests are missing" is
asked of the code rather than guessed: `gilramir/gren-coverage-node` joins a
program's V8 coverage, through its source map, against every function and
`when`/`if` branch in a package's source, and reports each as hit, never,
eliminated or absent.

### TS9.1 · The tool, ported

It was a stock `gren.json` application on published `compiler-common` 3.0.0,
and it measured the fork's output as it stood, with two workarounds, on
2026-09-18. On `gren-toml`'s own suite, built by the fork with `--sourcemaps`,
it answered 394 of 416 functions hit, 22 eliminated, and 548 of 712 branches
hit, 79 never and 85 eliminated. So the fork's source maps carry through Core.
The workarounds were a stand-in `gren.json` and copies of the sources named
`.gren`, since `join` discovered a project by neither. The other limit was
worse: its parser was stock's, which reads none of Geng's own syntax, so
`Basics`, `Array` and `Int8` did not parse, and `core` could not be measured
at all.

It is a `vendor/` checkout now (`scripts/vendor-pins.tsv`), ported on its own
`geng` branch as the other libraries were: a `geng.toml` with `[sources]` paths
to the `geng` checkouts of `compiler-common`, `compiler-node`, `node` and
`gren-argparse`, `.geng` sources, and a task main over `Argparse.Program`. It
finds a project by its `geng.toml`, through `compiler-node`'s outline reader. It
indexes with the parser `geng fmt` uses, and keeps only `.geng` files from what
`Outline.findSourceFiles` answers, since the build reads an extern's JavaScript
with the sources. It labels a number literal by its text and suffix (D153). The
same `gren-toml` run through the port gives the same numbers without either
workaround, and all 45 of `core`'s modules index: 1,126 functions and 1,365
branches.

Indexing every package the fork builds is what found §TS8.4's two refusals.
That check is now `fmt.py`'s (`m1a-fmt.md` §F13).

### TS9.2 · The survey

`harness/coverage.py` is the survey. It is not a gate, since a percentage is a
vibe and §8 asks for answers, not scores. It measures nine packages: `core`,
`node`, this repository's `url`, `stream`, `crypto`, `protobuf` and `core-wire`,
and the compiler's `compiler-common` and `compiler-node`. They are measured
against every accept case, built and run twice, and every suite in `suites.py`
but toml-test's, which starts a node process per file. `core-wire`, which no
case imports, is measured through `wire.py`'s codec program over the 702
distinct `.corepb` files `wire.py` leaves. The joins are merged region by
region, and `harness/coverage/REPORT.txt` is the committed result: per package,
four counts for functions and for branches, and per module the top-level
definitions nothing ran. It records states, not counts, and two runs with
the gates between them wrote the same bytes.

**The corpus runs on two targets, and it has to.** On `geng-hs` alone, the digit
loop of `String.Ryu` (`decimal`, `shortest`, `mulShift`, `umul128`) was
eliminated in every program. D328 took shortest digits off JavaScript's path,
so nothing JavaScript runs reaches the code the BEAM backend will print every
`Float` with. `geng-hs-bodies` compiles each extern's Geng body, which is what a
backend without a host implementation runs, and it runs Ryu across the whole
corpus (`m1b-ryu.md` §Y16, step 4). Measuring both is the M2 question exactly.
It took `core` from 1,029 functions run to 1,072, and `core-wire` from 0, before
its program was measured, to all 232.

Before and after the tests of §TS9.3, 272 programs:

| package | functions | run before | run after | branches | run before | run after |
|---|---|---|---|---|---|---|
| `core` | 1,126 | 1,072 | **1,115** | 1,365 | 1,157 | **1,175** |
| `url` | 52 | 9 | **46** | 69 | 14 | **53** |
| `core-wire` | 232 | 232 | 232 | 516 | 348 | 348 |
| `protobuf` | 154 | 154 | 154 | 269 | 215 | 215 |
| `crypto` | 161 | 160 | 160 | 70 | 45 | 45 |
| `stream` | 36 | 34 | 34 | 13 | 10 | 10 |
| `node` | 213 | 165 | 165 | 167 | 76 | 76 |
| `compiler-common` | 287 | 246 | 246 | 396 | 175 | 175 |
| `compiler-node` | 200 | 103 | 103 | 297 | 109 | 109 |

### TS9.3 · The tests written from it

- **`core`, 74 tests** in its own suite, 731 to 805, and also under
  `--optimize`. `Set`'s `first`, `last`, `findFirst`, `findLast`, `any`, `all`
  and `mapAndKeepJust`. `Result`'s `hasValue`, `checkValue` and
  `withDefaultLazy`. `Array.indexedFoldr`. A new `Test.Random` for `constant`,
  `uniform`, `pair`, `map2`, `map3`, `andMap`, `andThen` and `lazy`, as
  properties over a few hundred draws from a fixed seed, never recorded
  numbers. A new `Test.Time` for `toMonth` across 2024, at a leap day's last
  millisecond and before 1970, and for `milliseconds`. A new
  `Test.SizedIntegers` for `Int16.toFloat` and `UInt8.toFloat` at their ends and
  `UInt64`'s checked conversions at `Int`'s. A new
  `Test.String.ParserCombinators` for `andThen`, `lazy` (a recursive parser),
  `backtrackable` and `commit`, `mapChompedString`, `getSource`, `sequence`
  under each trailing rule, and `Advanced.setPayload`.
- **`url`, 105 tests**, `packages/url/tests`, a new suite. Upstream
  `gren-lang/url` has none. They are the modules' own documented examples:
  `fromString` and what it refuses, `toString` round trips, `percentEncode` and
  `percentDecode`, every `Url.Builder` example, and every `Url.Parser` and
  `Url.Parser.Query` example. The examples are Elm's and do not compile as
  written (tuples, `Dict.fromArray`, `Array.filterMap`, a two-argument
  variant), so the tests are their compiled form, and the docs are left as
  upstream wrote them.

What is left of `core` is three things, none a missing test. `Debug.log` and
`Debug.todo` are lowered specially and never reach a source map. `Maybe.isJust`
is private and nothing calls it. `Json.Value.foldHost`, with its three helpers,
is exposed, and its only callers were `Platform.js` and `Sqlite.js`, both
deleted (§SO19, §SO24). `url`'s six are `Query.map3` to `map8`.

### TS9.4 · Two defects in the tool, found by measuring suites

`gren-coverage.js` took a script as the app's when its URL *contained* the
app's file name, and when a program ran more than once, as a suite's
integration script runs its app, it kept one process's count per range, the
last it read. That could report as never run a region another process ran. It
now takes the script whose URL is the app's own file URL, and sums a range's
counts across processes. On a single process the numbers do not move, which
`gren-toml`'s run confirmed: 394 of 416 functions and 548 of 712 branches, as in
§TS9.1.

Two servers, `http-server`'s and `websocket`'s, were stopped by their scripts
with SIGTERM, and node writes V8 coverage only on an exit. Each now listens for
SIGTERM on the `Source` it reads and exits.

### TS9.5 · What the survey leaves open

- **`Json.Value.foldHost` and `Maybe.isJust` are dead code** in `core`.
  Deleting them moves `core-golden`'s dependency Core, so it is registered
  (`open-items.md`) rather than done in passing.
- **`compiler-node`'s `Lock`, `Backend`, `Package` and most of `Outline`** run
  only inside the compiler's front end, which `resolve.py` drives and this does
  not measure. Its 43 absent functions are that.
- **`core-wire` never takes 62 branches.** Ten are in `Geng.Core.Wire`: five
  refusals no malformed file reaches, an unrecognized `MainKind` and
  `ExternLanguage`, and `ETyLam` and `ETyApp`, which no corpus program's Core
  contains (`wire/COVERAGE.txt`, held by `WireSpec.hs`). The other 52 are in
  the generated `Geng.Core.V6`.
- **`url.percentEncode` has no Geng body.** It is JavaScript only, so it is a
  kernel name the BEAM backend owes.

### TS9.6 · Gates

10 of 10 in 1,458 s, `suites` 20 of 20: `core` 805, `url` 105. `run.py`: 909
pass, 33 diverge, 114 skip. The other gates did not move.

## TS10 · The rest of upstream's runners: `node`, `core/integration_tests`, `gren-argparse`

What §TS8 left of `open-items.md`'s runner item, ported the same way and held
by `suites.py`. This takes the gate from 10 suites to 19.

| suite | kind | tests |
|---|---|---|
| `node/tests` | `test-runner-node` | 36 |
| `node/integration-tests/file-system` | `node-test` | 13 |
| `node/integration-tests/child-process` | `node-test` | 3 |
| `node/integration-tests/signals` | `node-test` | 3 |
| `node/integration-tests/http-server` | `node-test` | 8 |
| `node/integration-tests/http-client` | `node-test` | 17 (19 from D524, `m1b-extern.md` §H16.7) |
| `node/integration-tests/websocket` | `node-test` | 13 |
| `core/integration_tests` | `test-runner-node` | 1,022 |
| `gren-argparse/tests` | `test-runner-node` | 136 (146 from 2026-11-30, puritty's code review LB12, LB13 and LB15) |

### TS10.1 · `blaix/gren-effectful-tests`

Two of these suites, and `http-client`'s, were written on a third-party test
runner for tasks, `blaix/gren-effectful-tests`, which is 500 lines under
BSD-3-Clause. It is ported into this repository as `packages/effectful-tests`,
under its own identifier, `github.com/blaix/gren-effectful-tests` 6.0.0, which
consumers reach through a `[sources]` path. In this repository it is backed up
with everything else; a `vendor/` fork would have needed a GitHub fork of
Gilbert's to be backed up to. `upstream-drift.sh` does not watch it. What the
port changed: `run` is a task and `Program` is `Task Never {}`; the terminal is
read with `Terminal.describe`, since a package may not mint a capability
(D258); the seed goes through `UInt32.fromInt64Wrap`, as `test-runner-node`'s
does; `Debug.toString` is `inspect`, so `await`, `awaitError` and the fuzz
wrappers carry `Inspect` constraints.

*Superseded by §TS10.7 (D354), 2026-09-18:* the port is a `vendor/` fork now,
`vendor/blaix/gren-effectful-tests` on `geng`, and `await` and `awaitError` carry
no constraint.

`http-client` was ported first, before the package, with a thirty-line
`Effectful` module of its own that prints a line per check, which its
`node --test` script turns into a test each. It is left that way: the script
gives the gate a count per check, which the package's summary would not.

### TS10.2 · `node`

The unit suite needed only its manifest and a task main. The six integration
apps were TEA programs (`Node.defineProgram`, `Cmd`, `Sub`), which D271 removed,
so each is a task main now, and a server is a loop over `Source.next` that
answers each request in a process of its own (`Process.spawn`), so that
`/slow` holds up nothing else. Each server takes its port as an argument and
says when it is listening, and each test script picks a free port and waits
for it, where upstream used a fixed port and a 100 ms sleep. The scripts run on
`node:test` rather than mocha, and on node's own `fetch`, `FormData` and
`child_process` rather than `supertest` and `clet`. Only `websocket` still
needs a package, `ws`, because its last test writes a malformed frame to the
raw socket. `suites.py` requires `node_modules` only where `package.json` lists
dependencies. Three things were not ported as written:

- **`http-client`'s `LegacyStreamTests`** smoke-tested `HttpClient.stream`, the
  message-based streaming API, which `withStreamBody` and `expectStream`
  replaced. `Tests` covers a streamed request body and response.
- **`signals`' only test** was `Node.onEmptyEventLoop`, which went with TEA
  (D249). Its SIGINT and SIGTERM tests were a TODO upstream, since `clet`
  could not signal the process; they are written now. The app installs the
  listener, says `ready`, and is sent the signal, and a third test holds that a
  task main ends when its task has. The app keeps itself alive with a spawned
  sleep while it waits, as upstream's did: a signal listener does not keep node
  running, so a `main` waiting on nothing else is told it cannot complete
  (`m1b-bracket.md` §E18). Upstream's SIGTERM branch also printed `SIGINT`.
- **`http-server`'s unknown-method test** stays commented out, for upstream's
  reason: node's HTTP stack refuses a custom method.

### TS10.3 · `core/integration_tests`

`Test.Crypto` (3,441 lines) and `Test.Task` (321) were written on the older
`gren-effectful-tests-node` 5.0.0, whose `await` takes the task first. A local
`Await` module keeps that order over the 6.0.0 port, so the tests read as
written. The port found four things.

- **Keys were compared with `==`, which tested only their parameters.** A
  `Crypto.Key` is the WebCrypto `CryptoKey` and its algorithm parameters.
  Stock's `==` walked both, and a `CryptoKey`'s properties are getters on its
  prototype, so any two keys compared equal and the parameters decided. A
  `Key` is opaque and has no `Eq` in Geng, and an `Eq` that compared only the
  parameters would call two different keys the same. The 42 comparisons export
  both keys as JWK and compare those (`Await.sameJwk`, `differentJwk`). That is
  stronger, and still says no where only the hash differs, since a JWK's `alg`
  names it.
- **Most `Crypto` tasks cannot fail**, so their error type is a variable nothing
  fixes. The package's `await` shows a failure with `inspect`, and no instance
  can be picked for a free variable, so `Await.await` says only that the task
  failed. `awaitError` does not show an unexpected success, since that is a key.
- **The random-value bounds were wrong at the ends.** `max = 128` for `int8`,
  `256` for `uint8` and `2147483648` for `int32` are each one past the type,
  and `min = -32767` for `int16` is one short. The helper is generic in the
  element type now, since the 8- and 16-bit decoders answer `Int8`, `UInt8`,
  `Int16` and `UInt16` (D349), and a literal past its type does not compile.
- **Time is `Int64`.** `Time.posixToMillis` answers one, so `duration` and
  `leeway` are `Int64`, where `leeway` was the old magic `number`.

1,022 pass in 45 s on their own, most of it `Test.Task`'s timing rows. Those
allow 800 ms of leeway, and like `compiler-node-cli`'s lock tests they measure
wall-clock time.

### TS10.4 · `gren-argparse`

The suite drives three of the package's examples as child processes, so all
seven examples are ported too: task mains that hand `env` to the
`Argparse.Program` runners, whose `init` is a task now. The examples and tests
count `geng.toml` where they counted `gren.json`, as the non-empty file that
ships beside each example. `Argparse.PrettyPrinter.Document` derives `Eq` and
`Inspect`, as `compiler-node`'s did (§TS8.5), and one `Expect.equal []` got a
typed `let`. `suites.py` gains `prebuild`, programs a suite needs built before
it runs.

### TS10.5 · What is still stock

`gilramir/gren-format`, the standalone formatter for stock Gren, and
`gren-format-lib/tests`' runner stay `gren.json` applications (D323).
`fmt.py`'s fifth check holds the fixtures to `geng fmt`. `gren-unit-node`'s
examples are the other stock sources D323 kept.

### TS10.6 · Tests that measure time, and the gate that runs them

The first run of all ten gates with these suites failed `suites` twice.
`compiler-node-cli`'s lock-retry test got "Already Locked", and
`core-integration`'s "large concurrent array of tasks" took 5,448 ms against a
bound of 2,410. That test is `Task.concurrent` over 1,000,000 ten-millisecond
sleeps, upstream's own bound. The load average was near 20.

The fork's scheduler is not what was slow. The same million sleeps as a program
of their own, five runs each on a quiet machine: the fork 1,370 to 1,428 ms,
stock 0.6.6 1,390 to 1,429 ms. Inside the suite they took 2.4 to 3.3 s even
with `suites` alone, where one run in three failed, because `Test.Crypto` ran
first and left a heap of a thousand keys for the collector. Two changes:

- **`core/integration_tests` runs `Task`'s tests before `Crypto`'s**, so the
  timing rows measure the scheduler. The bound is unchanged.
- **`gates.py` runs `suites` first, alone** (its `QUIET`), and the other nine
  after it. The lock tests race two processes on wall-clock time, and no
  reordering inside them helps against a load of 20. Alone, `suites` takes
  about 60 s, which is added to the run's total.

After both, `gates.py -g suites` passed 19 of 19 three runs out of three, and
all ten gates passed in 1,459 s, `suites` 59 s of it alone. `run.py`: 909 pass,
33 diverge, 114 skip, as at §TS8.6. `fmt.py` now reads `packages/effectful-tests`
too. The other gates did not move.

### TS10.7 · D354: `blaix/gren-effectful-tests` is a `vendor/` fork

**D354: the port lives in `vendor/blaix/gren-effectful-tests` on a `geng` branch
cut at 6.0.0 (`65b652a`), `packages/effectful-tests` is deleted, and its example
is the package's own suite.** §TS10.1 put it in `packages/` so that it would be
backed up without a GitHub fork, at the cost of `upstream-drift.sh` never
seeing upstream; Gilbert chose the fork. `vendor-pins.tsv` names it with a
backup column, which is what now marks a row as someone else's project forked
rather than Gilbert's own: `vendor.sh` gives it an https `origin` and leaves it
alone, `upstream-drift.sh` watches it, and `push.sh` pushes `geng` to the
backup, as for a `gren-lang` fork.

- **The backup was forked by hand.** `gh repo fork` from the sandbox is refused
  (HTTP 403 on the token), so Gilbert forked `gilramir/gren-effectful-tests` on
  GitHub, and `scripts/push.sh` has pushed `geng` there (2026-09-18).
- **Upstream's example is its test** (`just test` runs it), and it joins
  `suites.py` as `effectful-tests`, 7 passed. Ported: a task `main` in place of
  `Node.defineSimpleProgram` and `Init`, and nothing else. It was the program
  that found D353 (`m1b-classes.md` §G54), through `fuzz2` and `fuzz3` at
  `Fuzz.array`.
- **`await` and `awaitError` are unconstrained again**, as upstream's are.
  Upstream prints the failed task's error, or the unexpected success, with
  `Debug.toString`, which D16 deleted with no replacement for a value of
  unconstrained type (`classes.md`). §TS10.1's port asked for `Inspect` instead,
  and the example does not compile that way: it awaits a `FileSystem.Error`,
  which has no instance, and `Task.succeed "a"` and `Task.fail "failure"`,
  whose other type nothing fixes. A test that fails now says "the task failed"
  or "the task succeeded" without the value. Code written against upstream
  compiles unchanged, and the two consumers lose a constraint, not gain one.
  The `fuzz` wrappers keep theirs: `Test.fuzz` needs `Inspect` to show a
  counterexample.
- **Consumers**: `core/integration_tests` and `gren-argparse/tests` take it by
  `[sources]` path from the vendor checkout; their counts, 1,022 and 136, did
  not move. `fmt.py` reads the fork's `src`.
- **Upstream past the pin** is seven commits, all recorded in
  `upstream-seen.tsv`: two README fixes and a docstring fix the port had already
  rewritten, and 7.0.0 to 7.0.2. 7.0.0 moves `run` onto a `Config` made by an
  `Init`-based `initialize`, which D271 took away, adds `Test.Runner.Browser`
  over a WebDriver with a dependency on `blaix/gren-base64`, and drops `fuzz2`
  and `fuzz3`. Taking it is a port of its own, registered in `open-items.md`.


Gates: 10 of 10 in 1,557 s on 2026-09-18, under a 40 GB cap: `suites` 21 of
21, `effectful-tests` the new one at 7; `run.py` 914 pass, 33 diverge, 115 skip,
as with D353 alone. No other gate moved.


## TS11 · Native tests: `gren-unit-node` split into a core and two runners (Dnene54, 2026-11-13)

Gilbert asked for native tests in Geng. Native test programs existed, but
each wrote its own: puritty's `ssh-crypto-tests` and `ssh-tests` counted
their own passes, listed their own failures and set their own exit status,
and puritty's packages with C underneath (`x11`, `win32`, `text`) had no
tests at all, since the node suites cannot load them. puritty's app tests
reach `TmuxMode` on node only through a stand-in `Window` module (puritty
`tmux.md` TM68).

**Most of `gren-unit-node` was already platform-free.** The test model, the
lifecycle runner, the report, JUnit's text and glob selection import nothing
of node's. Two modules did: the facade's `run`/`runWith`, which take node's
environment, and `Program`, the command line, color, the console and the
JUnit write.

**Dnene54: `gren-unit-node` is split as `gren-argparse` 3.0.0 was, and keeps
its name for now.**
- `github.com/gilramir/gren-unit-node` 2.0.0, `runtime = "any"`: suites and
  tests (`Test.Runner.UnitNode`), `.Glob`, `.Testing`, and the new
  `.Session`, which is the run itself (the argparse command, `--list`, the
  selection, the global set-up and tear-down, the live report, the exit
  outcome) with what only a platform can do handed in as a `Platform`:
  whether to color, and writing the JUnit file.
- `github.com/gilramir/gren-unit-node/node` 1.0.0 (`node/`) and
  `.../os` 1.0.0 (`os/`): `Test.Runner.UnitNode.Program` with `run` and
  `runWith` on that platform's `Argparse.Program`, alike but for the
  platform's modules.

The name says node and the package is now for any platform. Gilbert kept
it: these packages are to be folded into Geng's standard library later,
and a rename can come then. A caller changes its manifest (the core's
range and the runner package) and `U.run env` to `Program.run env`; the
suites themselves do not change.

**Measured.** A throwaway program with a passing, a failing and an erroring
test and a failing `setUpSuite` was built three ways: on the 1.1.0 package,
on 2.0.0's node runner, and natively on 2.0.0's os runner. With no
arguments, `-v`, `--list`, a glob, `--junit-xml`, a bad flag and `--help`,
the three printed the same bytes to stdout and stderr (times masked), ended
with the same status, and wrote the same JUnit file.

**Callers moved**, every count unchanged: `gren-bignum` 208, `gren-civil-time`
101 and its probe 3, `gren-toml` 268 and toml-test's 214, 214 and 467, the
`gren-format` CLI 91, `gren-format-lib` 393 (no gate), `gren-unit-node`'s
own 35; in puritty the app's 149, the tmux package's 99 and vt's 94. `fmt.py`
over the package passes.

**In the gate.** `suites.py` gains `unit-node-native`: `gren-unit-node`'s
`tests/os/` builds `Native`, the same suites on the os runner, compiled as
the other native suites are (clang under UBSan, `-Werror`,
`GENG_MONO_STRICT=1`) and run capped at 4 GB, held to 35. The seven suites
this touches pass.

**The first user is puritty's `ssh-crypto-tests`.** Its vector check is a
suite now, a test for each kind of vector in `vectors.txt` with its counts
and first failures shown when it fails, and the runner's arguments are
taken (`-v` shows each kind's time); `--bench`, `--fuzz` and `--at-once`
are as they were. 10 tests in 3.3 s on nene, as the old program took, and
in 7.1 s on beelink1 under Windows 11, where the same `.exe` cross-compiled
with `build.sh --windows` ran the same suite. A vector changed by one hex
digit fails `Vectors.hmac` with `35 pass, 1 fail` and the line, and the
program ends with status 1.

**Then puritty's suites** (puritty `vt-core.md` §VC61): the core's, the
tmux package's and the application's run natively and as Windows programs
beside node, 94, 99 and 149 on each, the application's compiled against
the real X11 and win32 `Window`s; Windows found three tests that had
Linux's platform defaults written in. `ssh-tests`' known-hosts and config
checks are suites too.

**Not yet:** puritty's `text` package, whose Geng surface needs an open
window; a gate for the puritty runs, which are by hand;
`gren-unit-node`'s `examples/cli-tests`, stock Gren on the published 1.x,
is untouched.

## TS12 · Other repositories' projects are built at a pinned commit — **DONE 2026-12-31** (Dgmk161, on gmktec7)

`suites` built `explore`, `geng-diff` and `geng-i18next` from the checkouts in
`vendor/`, at whatever they held. They are there because they are programs people
wrote and not test cases, so a change to one of them could turn a run red that
says something of the compiler only when nothing else moved.

- **`harness/pinned.tsv`** names each project's repository and commit, and
  `harness/pinned.py` fetches that commit from GitHub over https without
  credentials into `.harness-work/pinned/NAME-COMMIT/`, three tries, once. After
  that no network is asked. A new release is taken by writing its commit there.
  A pin no suite reads fails the gate.
- **The three packages** are at their `v0.1.0`, with the counts they had.
- **Two applications are compiled and not run**, a kind of suite of its own
  (`compile`): the Story Point Saloon's page (`saloon-web`) and BEAM server
  (`saloon-server`), and Oh No! Type!'s game (`ohnotype`). Neither has a tag, so
  each is at the head of its public `main` on this date. A build may not warn,
  the specializer may give up on nothing in a JavaScript one, and node must be
  able to read what it writes. They are in `suites-optimize` too.
- **The server's Erlang library:** its externs are checked against cowboy, which
  its own build has rebar3 fetch. `cowlib`, `ranch` and `cowboy` are pinned at its
  `rebar.lock`'s versions and compiled with the devbox's `erlc`, 21 s once.
- **puritty's `vt` stays at its checkout:** it is worked on beside the compiler,
  and a commit here may need one there.

**Held by** `harness/test_pinned.py`, four cases on repositories it makes, which
`gates.py --changed` runs with the gate runner's own tests.
