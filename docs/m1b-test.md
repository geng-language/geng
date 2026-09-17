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

- **Two stock defects in `gren-lang/test`**, both written up and not filed:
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
