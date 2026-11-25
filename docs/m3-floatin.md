# M3 · A `let` binding moved into the branch that reads it: a survey (D878)

Status: **built 2026-10-23 as D879–D885 (§FI11, §FI12; §FI13 a `let` chain as one run, 2026-10-25), on Gilbert's
answers to §FI9; the survey, written the same day before anything was built,
is §FI1–§FI10.** `m3-sweep.md` §SW41.7's
step 4 asked for a float-in, and D719 (`m3-pushlast.md` §PL21) withdrew the
warning beside it and kept it. Gilbert asked for it on 2026-10-23, after
reading `docs/user/performance.md`'s fork: a step that pushes onto one
version twice in a `let` and keeps one with an `if` is quadratic natively and
on node, and the remedy a warning or an error would describe is mechanical.
An error was considered and set aside, since keeping both versions is a
correct program whose copy is needed (§FI1). He asked for the "slow Debug"
case, a `Debug.log` a pass may not move, to be written down in
`performance.md` too.

Every figure was measured on Linux 6.8.0, on an AMD Ryzen 7 8845HS (16
threads), with the fork at `65a57933`, `core` at `5199722`, `compiler-common`
at `a0fb7c6` and this repository at `7b0e434f`. The prototype is
`bench/floatin/prototype.patch` against `65a57933`, built into the fork's
`geng` for the measurements and never committed to the fork; it runs only
when `GENG_FLOATIN=1` is set, and without it the fork builds its own front
end byte for byte as before. The probe is
`bench/floatin/array-branch`, run under `bench/sweep` (the README says how);
`bench/floatin/census.py` reads the census the prototype writes. As with the other surveys, these sections
stay as written when work lands below them.

Governing decisions: **D878** (this survey), **D879–D884** (its answers), **D885** (a
scaling series judged from another size, §FI12),
**D719** (no warnings about
cost; the float-in kept), **D708** (the forked shapes stay quadratic under
the slice), **D483** (floating out, the pass this mirrors), and C2's barrier
(`core.md`: no pass may eliminate, duplicate, hoist or reorder a
`debug_log`).

- **D878 · A float-in is surveyed and prototyped before it is built**, as
  §SW41.7's step 4 and D719 left it: §FI2 measures the example, §FI3 and
  §FI4 say what may move and what may not, §FI5 counts what it finds, §FI6
  what it costs, and §FI9 asks Gilbert six questions.

---

## FI1 · What was asked, and what was found

The shape (`performance.md`, "What is still quadratic"):

```gren
step x acc =
    let
        withX = Array.pushLast x acc
        withMarker = Array.pushLast marker acc
    in
    if isMarked x then withMarker else withX
```

Both pushes run every step, and only one of them can write past the end of
`acc`; the other copies. A float-in moves each binding into the one branch
that reads it, so a step runs one push:

```gren
step x acc =
    if isMarked x then Array.pushLast marker acc else Array.pushLast x acc
```

It is not the "error" alternative's opposite: a program that keeps both
versions, `( Array.pushLast a acc, Array.pushLast b acc )`, reads both
bindings, so neither moves and the copy it needs is made. The pass only stops
computing a value that no path reading it is taken.

| found | § |
|---|---|
| the example is **linear on every target** with the prototype: 0.042 s natively and 0.067 s on node at 80,000, where 0.888 s and **27.6 s** without; the BEAM was linear already | FI2 |
| **renaming a binding does not make the loop linear**, as `performance.md` says it can: with the kept push named to sort first it is as quadratic (1.47 s natively, 34.4 s on node, against 1.56 and 34.1 under the same load). One push of the two always copies; the name decides only which | FI2 |
| the example's `if` is **an argument of the recursive call**, not the `let`'s body, so a pass that follows only `let`s and `case`s does not reach it. Following the operands evaluated exactly once (a call's function and arguments, a constructor's, a record's, a primitive's) does | FI3 |
| C2's barrier is held by **never moving a binding whose evaluation can reach a `debug_log`**: one that runs it, runs a global that reaches one, or calls a local function, whose body is unknown, each looked for outside lambdas, which run only when called | FI4 |
| the pass sees **every module but not the program's roots** (`Generate.hs`), so it cannot tell whether a program uses `Debug.log` at all: `core`'s `Debug.debugLog` is always there. A rule relaxed for programs without a log would need the roots, and would make adding a log change the speed of unrelated code | FI4 |
| **the slow-Debug case is per target**: a `Debug.log` written inside the push (`Array.pushLast (Debug.log "m" marker) acc`) blocks the move on node, 28.3 s at 80,000; natively the inliner binds the logged argument to its own binding first, which stays, and the push moves: 0.128 s with all 80,000 lines written | FI4 |
| **today's code has no fork for it to fix** (as §PL18.2 found): over the compiler, `geng fmt` and all 41 suites, 521 bindings move, 197 of them written by a person, none of them a fork; 10 are refused | FI5 |
| it **costs nothing measurable**: `geng fmt --check` on node 4,872–4,960 ms against 4,848–4,988; natively 970 ms against 993 | FI6 |
| on JavaScript a binding moved into a branch in expression position becomes a **function called on the spot**, D483's cost: one in the whole front end, against 151 already there | FI6 |
| the 41 suites pass with it, on node, the BEAM and natively, and the corpus on four targets, its six divergences the recorded ones | FI7 |
| a binding that would **crash** now crashes only on the path that reads it; one that never crashed is unchanged | FI8 |

## FI2 · The example, measured

`library/array-branch` (`expect = "1"`) is `performance.md`'s step in a loop
of `size` steps, every thousandth marked, built by `./sweep.py run` on each
target, with and without `GENG_FLOATIN=1`. `branch` is the example,
`decided` its documented rewrite, `logged` the example with
`Debug.log "marker"` around the dropped push's element, and `renamed` the
example with its bindings named `aWithX` and `zWithMarker`, so that C14
evaluates the kept one first. Wall seconds:

| | native 20k / 40k / 80k | node 20k / 40k / 80k | BEAM 20k / 40k / 80k |
|---|---|---|---|
| `branch` | 0.115 / 0.280 / **0.888** | 1.30 / 6.88 / **27.6** | 0.152 / 0.158 / 0.156 |
| `branch`, float-in | 0.038 / 0.034 / **0.042** | 0.065 / 0.066 / **0.067** | 0.150 / 0.150 / 0.160 |
| `decided` | 0.033 / 0.036 / 0.036 | 0.065 / 0.068 / 0.080 | 0.143 / 0.152 / 0.158 |
| `logged` | 0.148 / 0.335 / 0.997 | 1.36 / 7.00 / 27.9 | 0.203 / 0.258 / 0.387 |
| `logged`, float-in | 0.061 / 0.083 / 0.128 | 1.37 / 7.10 / **28.3** | 0.206 / 0.262 / 0.376 |

The sweep flags `branch` and `logged` natively and on node without the
prototype, and only `logged` on node with it. The BEAM's `Array` is a
persistent tree past a short tuple (D715), on which both pushes are
logarithmic, so it never had the problem.

With the final prototype `renamed` is as fast as `branch`, 0.041 s natively
and 0.070 s on node at 80,000, and `logged` on node is still 28.0 s.

`renamed`, run without the prototype beside the corpus, so slower across the
board: natively 0.167 / 0.468 / 1.469 s where `branch` took 0.173 / 0.474 /
1.562 in the same run; on node 1.57 / 8.45 / 34.4 against 1.61 / 8.51 /
34.1. `m3-pushlast.md` §PL13.4.2 found that C14's name order picks which push
claims the room; it does not follow that the other is free. Whichever push
goes second copies the whole array, and both run every step, so the loop is
quadratic in either order. `performance.md`'s "Renaming a binding can change
whether the loop is linear" is wrong, and its section is rewritten when the
pass lands.

## FI3 · What may move, and where to

The prototype (`Core.Pass.FloatIn`, 225 lines) runs after `float`, before
`mutual`, per module. For each binding of a non-recursive `let`, last first,
it looks for the one place in the binding's scope that reads it, walking:

- through a `let` whose bindings do not read it, into its body;
- into a `case`'s **one alternative** that reads it, when the scrutinee, the
  other alternatives and the fallback do not; this is where a move gains;
- into a `case`'s scrutinee, when no alternative reads it;
- into the one operand that reads it of a node whose operands are each
  evaluated exactly once: a call's function and arguments, a constructor's
  fields, a record's, an update's, an access's base, an array literal's items,
  a primitive's arguments.

It never enters a lambda, a recursive group's bindings or a join, which would
run the binding a different number of times, and it moves a binding only if
the walk ends inside an alternative. Nothing on the way may bind the
binding's name or a name its right-hand side reads, so nothing is captured.
A binding read by nothing is left (§FI5). A binding moved is looked at again
where it lands, so one inside nested `if`s goes to the innermost branch that
reads it.

Without the operand rule the prototype did not take the example: its `if` is
the third argument of `branch (i + 1) n (if … then withMarker else withX)`.
It is sound for the same reason the `case` rule is: Core is strict (C2), so
an operand is evaluated exactly once whenever its node is, and a pure
binding evaluated later inside it is not observable.

## FI4 · `Debug.log`, and what else cannot move

*Amended 2026-10-29 — `m4-puritty.md` §VA52, D1021.* A fourth refusal came
with D976 (`m4-own.md` §OW35): a binding that names an affine local which a
later binding or the body names, since a builder is written in place. It now
compares what the names alias, not the names: a local bound to a field of
one, or to a call on one, and a pattern's binder, share with what they read.
The inliner binds every argument that is not atomic (a variable, a literal,
a constructor without fields) to such a local, a field among them, and a
read through one once moved past a write of the field.

C2 makes `debug_log` a barrier no pass may eliminate. A binding whose
evaluation writes a line is not pure, and moving it into a branch not taken
would eliminate the line. The prototype refuses a binding when evaluating
its right-hand side:

1. runs `debug_log` (census: `blocked-log`);
2. names a global from which one is reachable, through every module's
   definitions (`blocked-logging-global`); or
3. calls a local function: a parameter, or a closure bound earlier, whose
   body the pass cannot see (`blocked-unknown-call`).

Each is looked for outside lambdas only. A lambda is a value: making one
runs none of its body, and where it is called it runs wherever the binding
is. The prototype's first version looked inside them too, and refused 31
bindings by rule 3 where it refuses 10; the 21 were closures such as
`Protobuf.Decode.repeated`'s `elements _ = …`, which reads the field's
`get` and `set` only when called.

The first version also applied rule 3 only "when the program has a
`debug_log`", meant to spare programs that log nothing. The census showed
that it applied always: the compiler's own build, which has no `Debug.log`,
had 20 bindings refused by it. `Generate.passed` hands the passes every module but not the roots
(the comment above `checked` says so), and `core`'s `Debug` module, with its
`@prim("debug_log")` wrapper, is among them in every program. Telling the
two kinds of program apart would need the roots passed down, and then adding
one `Debug.log` while debugging would refuse moves in code far from it: a
loop could turn quadratic because of a log in another module. Rule 3
applied always costs 10 bindings across the compiler and the suites, none of
them growing an `Array` (§FI5).

**The slow-Debug case.** A `Debug.log` in the binding the step drops keeps
that binding where it is, and with it the copy:

```gren
withMarker =
    Array.pushLast (Debug.log "marker" marker) acc
```

On node this stays quadratic with the prototype (28.3 s at 80,000). Natively
it does not: the full inliner opens `Array.pushLast` and binds its arguments
first, so `Debug.log "marker" marker` becomes its own binding, which stays
and writes its 80,000 lines, and the push, which no longer contains it,
moves (0.128 s). Which happens depends on the inliner, which differs by
target (D487, D792). What `performance.md` can promise is the safe half: a
binding with a `Debug.log` in it, or a call of a function that logs, is not
moved, and a step that was linear because of the move can be quadratic while
the log is there.

**Not reached at all:** `Parser.oneOf`'s alternatives, each built with its
push before the parser runs (`performance.md`, "A parser that builds an
array"). They are elements of an array literal, both read; neither binding
is read by one branch, so the float-in leaves them, and D720's collecting
parser is still the answer there.

## FI5 · What it finds in today's code

The census (`GENG_FLOATIN_CENSUS`) is one line per binding the walk looked
at. Over the compiler's own front end built on node and the 41 suites
(`./harness/suites.py` with `GENG_FLOATIN=1`: node, the BEAM and natively),
each binding counted once, specialization's copies and the compiler's
numbered names folded together:

| outcome | written | compiler-made | of which grow an `Array` |
|---|---:|---:|---:|
| moved | 197 | 324 | 11 |
| refused: runs `debug_log` | 0 | 0 | 0 |
| refused: names a logging global | 0 | 0 | 0 |
| refused: calls a local function | 9 | 1 | 0 |
| read by nothing | 3 | 9 | 0 |
| stays | 3,761 | 3,545 | 185 |

Of these, the front end alone moves 174 (145 written) and refuses 7. The 324
compiler-made bindings are the inliner's `$nK` arguments; in the front end's
JavaScript most of the diff is an array read (`var $n5 = _Arr_get(a, $n4)`)
moved into the branch whose index check passed. The 197 written are local
helpers of one branch:
`Formatter.Render.BackwardPipeline`'s `gluedAt` and `leadOwnRowAt`,
`Basics.powFloat`'s `ix` and `yisint`, `BigInt.scanDigits`' `isDigitOfBase`.
The 11 that grow an `Array` are not forks: each is read by one branch that
builds something from it (`BigInt.twosComplement`'s `pattern` moves into the
branch of the inlined `Array.initialize` that runs when the width is
positive). The 10 refused are calls of a parameter or a closure:
`Geng.Core.Link.chooseIn`'s `external` and `geng`,
`Formatter.Logical.Comments.classifyCommentKind`'s three, and an inliner argument in `Set.map`.

As §PL18.2 found, every fork the sweeps met was fixed by hand, so this pass
fixes nothing in today's code; what it changes is what a user's next fork
costs.

**Read by nothing**: 12, which the prototype leaves. 9 are inliner
arguments a specialized body no longer reads (`Array.compareFrom`'s `$n6`);
3 are written (`Inspect`'s instance for `Array` binds `inner`, which its
specialized copies at a type with no annotation do not read). Dropping them
is the same move into zero branches, under the same rule; the
`debug-log-barrier` case's `unused` is a binding read by nothing that must
still write its line, and rule 1 keeps it.

## FI6 · What it costs

`geng fmt --check` over `core`'s and the compiler's sources (77 files, 1.5
MB), best and worst of seven, interleaved (`bench/js-inline/fmt.sh`):

| | without | float-in |
|---|---:|---:|
| node, the front end built each way | 4,848–4,988 ms | 4,872–4,960 ms |
| natively (`bench/native-fmt`, best of 7) | 993 ms | 970 ms |
| gcc | 1,107 ms | 1,095 ms |

Level, as the census says it should be: what moves in this code is cheap.
The front end's bundle grows 1,119 bytes, 5,376,813 to 5,377,932. The first
version of the prototype measured the same way: 4,942–5,044 against
4,862–5,037 on node, 971 against 975 natively.

**On JavaScript, a move into an expression.** One binding in the front end,
`Formatter.Render.ElmStructure`'s `contentVertical`, read by the `else` of
`forceVertical || contentVertical` in a call's argument, moved into a branch
the backend writes as an expression, which it can only do as a function
called on the spot: D483's cost, the one `float` exists to remove. The
bundle has 152 of them where 151. The example's move is the same kind (its
`if` is an argument) and is still 400 times faster. Refusing a move into an
expression on JavaScript would give up the example there; writing such a
`let` as assignments to the function's own variables would remove the cost
for every pass, and is not part of this.

## FI7 · Correctness

With `GENG_FLOATIN=1`, the first version of the prototype: `./harness/suites.py`,
41 of 41, the counts as recorded (node, the BEAM's six and native's six);
the corpus on `geng-hs`, `geng-c`, `geng-beam` and `geng-c-gc`, 1,212
case-runs, 1,079 passing, 127 skipped and 6 diverging, each a divergence
the corpus records as known (`let-generalized-log` natively, §CL3.1; four
on the BEAM). The final version (§FI4's rules outside lambdas), which moves
22 more bindings: the suites 40 of 41, `compiler-node-cli`'s file-lock
test answering `Already Locked` under the other suites' load; alone it
passes twice with float-in and once without. Without `GENG_FLOATIN` either
version's binary builds the front end byte for byte as the fork's does. `core-golden` was not run: the pass changes the
Core it pins, by design, and is re-recorded when the pass is built.

## FI8 · Crashes

C5 has four crashes: `Debug.todo`, an incomplete match, the stack exhausted
and the unreachable. A binding that would crash, moved into a branch not
taken, does not crash. A program that finished before still finishes with
the same answer; one that crashed may finish, or crash at a later point.
Where two bindings would crash, the one moved now runs later, so the message
can be the other's. The register's item for step 4 already says "the same
but for where a crash happens", and Gilbert's rule is fewer crashes over more
(`crashes worst`). A `Debug.todo` is not a barrier the way `Debug.log` is:
it writes nothing unless it crashes.

## FI9 · Questions for Gilbert

1. **What may move, and where to: §FI3's walk**, into one alternative
   through `let`s, a scrutinee and the operands evaluated exactly once, never
   into a lambda. *Leaning: yes.*
2. **§FI4's three refusals, rule 3 always**, so that a `Debug.log` added in
   one place never changes how fast code elsewhere runs, at the cost of 10
   bindings. *Leaning: yes.*
3. **Drop a binding read by nothing**, under the same refusals (12 today).
   *Leaning: yes; it is the same move.*
4. **Every target's defaults**, the BEAM's too, where the example was linear
   already but the moved work is still not done. *Leaning: yes.*
5. **On JavaScript, accept the function called on the spot** a move into an
   expression makes (one in the front end), rather than refuse such a move.
   *Leaning: yes, and register the backend's fix (§FI6).*
6. **§FI8: a crash happens only on a path that reads it.** *Leaning: yes,
   written into C2 beside the barrier.*

## FI10 · The steps, if the answers are the leanings

1. `Core.Pass.FloatIn` from the prototype, rule 3 unconditional and the
   roots not needed, with dead bindings dropped; `floatin` in every target's
   defaults after `float`; its census kept behind `GENG_FLOATIN_CENSUS` as
   `GENG_ARRAYTR_CENSUS` is.
2. `core.md`: the pass beside `float` in C11, and C2's barrier sentence
   given its consequence for a binding (a pure binding may move or go; one
   that can reach a `debug_log` may not).
3. The corpus: an accept case moving a binding into each place §FI3 names
   and refusing each of §FI4's three, with the answers the same either way;
   `debug-log-barrier` gains a log in a binding read by one branch, written
   whichever branch runs. `core-golden` re-recorded, the change explained.
4. `library/array-branch` into the scaling gate: `branch`, `decided` and
   `renamed` linear on every target, `logged`'s node series a recorded flag.
5. `performance.md`: the fork section says the step is linear now, the false
   sentence about renaming goes, what still copies (both versions kept, or
   both read before the decision, as `array-forked`'s `two` is) stays, and
   the slow-Debug case is written as §FI4 gives it.
6. The register: §SW41.7's step 4 built; the JavaScript expression `let`
   (§FI6) registered.

## FI11 · The decisions, 2026-10-23

Gilbert took the six leanings. Building them found that §FI4's rules as the
prototype wrote them let two kinds of log through, so D880 is the rule as
built, not as surveyed.

- **D879 · A `let` binding moves into the one branch that reads it** (§FI9.1):
  `Core.Pass.FloatIn`, the walk of §FI3, after `float` and before `mutual`.
- **D880 · A binding moves only if evaluating it can reach no `debug_log`,
  whatever the program logs** (§FI9.2). Its right-hand side is a lambda, or it
  contains no `debug_log` (inside a lambda or not), names no global from
  which one is reachable, and reads no local value whose type can hold a
  function. The prototype looked for logs only outside lambdas and for local
  functions only where called, which misses `Array.map (\y -> Debug.log "y"
  y) xs` (the lambda runs while the binding is evaluated) and `Array.map f
  xs` with `f` a parameter (it is handed on, not called); with either moved,
  a line would not be written. The rule as built asks of the binding's
  locals' types instead: a function, a type variable, an open record, or a
  data type one of whose constructors holds one apart from its parameters,
  to a fixed point over every module's declarations. `accept/float-in-barrier`
  holds each of the five.
- **D881 · A binding nothing reads goes**, under D880 (§FI9.3).
- **D882 · Every target** (§FI9.4): `floatin` is in the defaults of
  JavaScript, native and the BEAM, and in `harness/run.py`'s `ALL_PASSES`,
  `NATIVE_PASSES` and `geng-hs-arraytr`'s list.
- **D883 · On JavaScript a move into an expression is taken**, and the
  backend's fix is registered (§FI9.5, `open-items.md`, M3 close-out).
- **D884 · A crash happens only on a path that reads it** (§FI9.6), written
  into C2: `Debug.todo`, running out of stack and running out of memory are
  the crashes a moved binding can have (C5's incomplete match and
  unreachable crash are never made from a user's code), and a program that
  finishes answers the same with and without the passes.
- **D885 · `source/type-depth`'s native formatter series is judged from
  16**, where it was 64: from 64 every step lands between 5.6 and 6.6 with or
  without the pass, the registered saw of the minor collections (§FI12).

## FI12 · What was built

- **The pass**, `Core.Pass.FloatIn` (fork), 302 lines: `program` reads every
  module once for the globals that reach a `debug_log` and the data types
  that hold a function, and `run` walks each module; the census stays behind
  `GENG_FLOATIN_CENSUS`. `core.md` C2 is amended with what the barrier means
  for a binding, and C11 has the pass beside `float`.
- **The corpus**: `accept/float-in` moves a binding into each place §FI3
  names, drops one read by nothing and leaves one read by both branches and
  one read by the scrutinee, its answers written by hand and the same under
  `geng-hs-nopasses`; `accept/float-in-barrier` refuses each of D880's
  five, every line written whichever branch runs. On node all five stay; on
  native the inliner has bound each `Debug.log` call to its own binding,
  which stays and writes its line, and the log-free rest moves. `core-golden`
  re-recorded: of its 200 items, 32 cases' passed and monomorphized Core
  change, a binding moved into a branch or a dead `$nK` gone, the two new
  cases are pinned, and both dependency hashes move; and `debug-log-barrier`
  loses only `$n9 = 5`, its `unused` log kept.
- **The scaling gate**: `library/array-branch` with its `branch`, `decided`,
  `logged` and `renamed` series at 20,000, 40,000 and 80,000 on every
  target, linear; `logged` on node, quadratic by D880, is recorded `-` and not
  judged, as `array-forked`'s node series are.
- **`performance.md`**: the fork's row split in two (linear when a branch
  that reads neither push keeps one, quadratic when both are read or kept),
  the section rewritten to say why, and "What the compiler does not move",
  the slow-Debug case with its fix: the log, or the call of a function the
  step was handed, in a binding of its own that the pushes read. Checked on
  node: that binding stays and writes its line, and both pushes move.

**The census, as built**, over the front end and the 41 suites:

| outcome | written | compiler-made | of which grow an `Array` |
|---|---:|---:|---:|
| moved | 190 | 305 | 11 |
| dropped, read by nothing | 3 | 9 | 0 |
| refused: contains `debug_log` | 0 | 0 | 0 |
| refused: names a logging global | 0 | 0 | 0 |
| refused: reads a value that can hold a function | 16 | 10 | 0 |
| stays | 3,761 | 3,548 | 185 |

D880's type rule refuses 26 where the prototype's refused 10, none of them
growing an `Array`. The front end's bundle is 5,376,875 bytes, 62 more than
without the pass; it has 152 functions called on the spot, as §FI6 found.
`geng fmt --check` on node, best and worst of seven: 4,825–4,948 ms with the
front end built by the pass, 4,854–5,016 without; natively 984 ms both ways.

**What the gates found.** The first run, all fifteen beside each other but
`fmt-fuzz` (the syntax is unchanged), passed ten. Of the five failures:

- **`scaling`, `source/let`: the pass was N².** A chain of N one-binding
  `let`s, each reading the last, which both of the probe's shapes become in
  Core, made the Haskell binary's passes allocate ×10.9 and ×14.1 a 4× step
  from 1,000 (`passes`, and `native-bin`, which runs them too), where the
  bound is 6. At each `let` the pass asked whether the rest of the chain
  reads the name by building the rest's whole free set. It now asks
  `occursFree`, which stops at the first read, and carries what the bindings
  already kept in a run read and bind as two sets instead of rescanning them
  (`sinkRun`): every decision is the same, and the series step ×4.02 and
  ×4.14.
- **`scaling`, `source/type-depth` in the native formatter: the registered
  saw (D739, D742), D885.** The series stepped 6.50 and 6.18 against 6. Built
  without the pass it steps 6.63 and 5.60; with a 4 GB nursery, no minor
  collection running, both are linear (×4.09, ×4.02) and the pass's build
  does 0.5% fewer instructions (349.4 against 351.4 million at 1,024). From
  64 every step of either build is between 5.6 and 6.6, the minors' cost
  growing as §SG11.7 registered, so whichever side of 6 a step lands on is
  the saw and not the code. D885: the series is judged from 16, where its
  first step is 4.2–4.5 with or without the pass.
- **`scaling`, `library/bytes` `encode-nested` on the BEAM** stepped 6.35
  and 6.59 beside the other gates and 3.80 and 6.62 alone: noise under load.
- **`run`: `accept/float-in` did not compile on stock Gren**, which has no
  `modBy` in scope. The case now tests `(i // 3) * 3 == i`.
- **`fmt`** read `bench/floatin/array-branch/Probe.geng`, moved to
  `bench/sweep/probes/library/array-branch/` while the gate ran.
- **`refine` and `oracle`** both failed in `semver/major`'s `git commit`:
  both build that case in `.harness-work/refine/semver/major`, and beside
  each other they raced. `refine.py`'s `semver` and `package` take the
  directory to build in, and the oracle gives them its own.

The second run, after those fixes, beside each other: eleven of fifteen
pass, `run`'s 3,660 case-runs with 55 recorded diverges, `optimize`'s 639
with 4, `suites` 41 of 41, `oracle` 18 programs and 7,902 questions with Z3
agreeing, `refine` 15 of 15, `embed` 142 pass and 7 skip, `cache` and `wire`
holding. Of the four that failed, each passes alone or after its fix:
`core-golden` and `fmt`'s Core check read `accept/float-in`'s link golden
from before its `modBy` went (five fewer bindings, re-recorded); `fmt` read
the moved probe, unformatted and not yet tracked, which it now is, laid out
by `geng fmt`; `beam` failed one runtime timing row (a source sent to a
process that drops it is freed), which passes alone; and `scaling` flagged
the BEAM's `string-scan` `toArray` on emoji at 15.95 and 6.56, which steps
2.47 and 6.34 alone, as D758 found its CJK series flaky at 16,000. `fmt-fuzz` was not
run, the syntax being unchanged.

## FI13 · A chain of `let`s is one run (2026-10-25)

D934 (`m4-own.md` §OW20) binds a record's computing fields, where they are
written out of name order, each by a `let` of its own above the record, and
`scaling` flagged the shape: `source/records`' `update` probe went to 9.8
and 13.4 for each fourfold step of its passes' bytes allocated, 10.4 and
13.7 natively, and `GENG_CORE_PASSES=floatin` alone gave 10.8 and 14.0
where every other pass alone gave 4.0–4.1. A lowered `let` run is a frame a
binding, so the pass looked at each binding as a run of one, and asked
`occursFree` of the rest of the chain, which in this shape finds its read
only in the record at the bottom: N bindings, N² steps. §FI12's chain, each
binding reading the last, found its read at once, which is why `source/let`
never showed it; a written `let` of N bindings read only by its body is the
same Core as D934's, so it had the same cost, though no probe measured one.

**The change.** `walk` takes the whole chain of non-recursive `let`s, one
in the next's body, as one run to `sinkRun`, which still looks at it last
first, and whether the body reads a binding is a set, `Refs.freeLocals` of
the body, taken once and again only when a binding moves into it. Each kept
binding goes back to its own frame by its place in the chain, not its name:
the first build went by name, and the bundle the fork builds of its own
Geng backend then crashed, since a pass before this one binds a name twice
in one chain.

**What it moves.** Not exactly what it moved. With the change undone and
the lowering kept, `core-golden` differs on three accept cases' passed and
monomorphized Core and on both dependency hashes (the dependencies' Core
is pinned by hash only, so not read), and every difference in the three is
a binding moving deeper because one below it, which read it, moved first:
looked at outermost first, the run of one saw that reader still in the
chain and kept the binding; looked at last first, the reader has gone into
its branch and the binding follows. In `local-constrained` a specialized
`same$s1` goes into the branch with its one caller, in
`bytes-from-code-points` `string` goes into the `Ok` branch that reads it,
and in `array-edges` an `arr_get` nothing reads is dropped. Each move is
one §FI3 and §FI4 allow, checked by the same rules.

**Measured.** `update`'s passes are 5.3 and 7.6 after it, natively 5.0 and
7.2: not flagged (a series is flagged when both steps break 6), and above
linear still. What is left is `sink` asking each of the record's N operands
whether it reads a binding, for each of N bindings; it is in the register,
since the probe's smallest record has 250 fields. All fifteen gates pass.

## FI14 · A read is not moved past `Transient`'s in-place write (2026-11-21)

Review-2026-11-21 P1. `Transient` runs before this pass and makes a loop's
`Dict.set` a twin that writes the version in place, and a `Dict` is not
affine, so §FI4's rule did not hold a read of it: in a loop that read
`Dict.get 0 d`, updated `d`, and used the read in one branch only, the read
moved into the branch, past the write, and read the new value. A `Set`'s
twin added an element that should not have been there. Both on node's and
native's default passes.

A binding no longer moves when it reads a local that a later binding or
the body hands to an in-place write (`written-in-place`): an argument of a
call of a global that writes in place (`writing`: one holding `dict_edit`
or `dict_edit_value`, and every global naming one, to a fixed point, but
for a loop's entry, which makes an owner of its own and writes only the
nodes it makes) or of those primitives, a local a plain `let` binds such a
one to, and the scrutinee of a `case` whose pattern binds one (natively the
inliner opens a `Set`'s twin, and the `Dict` written is the binder of a
`case` on the `Set`). Without the entry's exception the closure reached
every caller of a loop that builds a `Dict`, and the census showed
`Json.Value.run`'s bindings refused for writes it does not make.

One golden moved: in `set-transient`'s native Core a read of `Set.size s`
stays before the `case` on `s` where it moved into it. Both read before the
write; the rule cannot tell that step from one that crosses it, and keeps
the read where it is.
`ArrayTransient` writes only a transient, which is affine already; its
`tr_from_array` copies. `corpus/accept/dict-transient-floatin` holds both
loops. Making in-place writes visible in Core (review §8.3) is not done.


## FI15 · Which types hold an affine value, in one module (2026-11-24)

Review-2026-11-21 §8.3. Four predicates answered whether a type holds an
affine value, two in this pass and two in `InPlace`, and they differ at a
type variable, a function and an open record: `FloatIn.fieldHoldsAffine`
and the second half of `InPlace.holdsRecAffine` say no, `FloatIn.holdsAffine`
says yes. Each is right for its question, and nothing said which question
was which. `Core.Affine` now has the set of affine data types (`declared`)
and both questions, side by side with a table of their answers: `holds`,
what the type says by itself (a data type's field, the record `InPlace`
marks), and `mayHold`, what a value of it might carry (this pass's
refusal). `InPlace`'s memoized walk keeps its own pass over a type and
answers `holds` beside its question; it names `Affine.holds` as its
definition. The emitted Core is unchanged (`core-golden`).

**The rest of §8.3 is not done.** `Transient` and `arraypop` still run before
`inline`, `float`, `floatin`, `mutual` and `case`, and only this pass knows
a local is written in place (§FI14). Measured 2026-11-24, on `geng-hs`:
`dict-transient`, `dict-transient-floatin`, `set-transient` and
`array-set-transient` pass with `GENG_CORE_PASSES=specialize,transient` and
each of `inline`, `inlinematch`, `float`, `case`, `mutual`, `floatin` and
`tailcall` added alone, so none of the others moves those reads today. That
is four programs, not a rule; the choice between running the writing passes
after every pass that moves an expression and one `writesInPlace` the
movers consult was open here; §FI16 settles it (Dnene71).

## FI16 · A read after a write in place, held after every pass (2026-11-24)

Review-2026-11-21 §8.3, the rest of it: `Transient` and `arraypop` run
before `inline`, `float`, `floatin`, `mutual` and `case`, and what they make
looks pure, so a pass that moves a read past an in-place write makes the
read answer what was written (P1, §FI14). §FI15 left two ways open: run the
writing passes after every pass that moves an expression, or one
`writesInPlace` that the movers consult.

**Running them last loses natively every `Dict` loop.** Measured over the
accept corpus with `GENG_TRANSIENT_CENSUS` and `GENG_ARRAYTR_CENSUS`,
`transient` and `arraypop` moved to after `case`, before `tailcall` (which
makes a loop's self call a jump, which neither recognizes):

| | loops `transient` takes | loops `arraypop` takes |
|---|---:|---:|
| `geng-hs`, today | 2,248 | 509 |
| `geng-hs`, after `case` | 2,246 (`fill`, `fillS` lost) | 503 (`glued*`, `pop*` lost) |
| `geng-c`, today | 2,311 | 523 |
| `geng-c`, after `case` | **0** | 517 |

On `dict-transient` and `dict-transient-floatin` natively, leaving `inline`
out of that order gives back 12 loops and leaving `mono` out 4: the twins are
named by the specializer's copies, which `mono` renames, and the calls
`Transient` matches are what `inline` opens.

**Which passes can move a read past a write.** Read pass by pass, only
this one evaluates anything later than the source does. `float` moves a
`let` out of a `let`'s right-hand side or a scrutinee, which Core's strict,
sequential `let` evaluates in the same order. `inline` binds each argument
that is not a variable, a literal or a field of a local by a `let` where
the call was, in order, and drops only a binding that nothing names and
that has no effect. `case` evaluates a scrutinee once, first, and a join
shares a branch's body. `mutual` merges bodies without reordering them, and
`tailcall` evaluates a jump's arguments where the call's were. So a
`writesInPlace` for the movers would be asked by one pass, which asks it
already (§FI14), and would hold nothing a new pass does.

**What holds it instead is the lint** (review §8.5), which runs after every
pass under `GENG_CORE_LINT`, as `core-golden` builds every case natively and
on JavaScript. `Core.Writes` (in the fork) says where the writes are:

- `writtenParams`: each global's parameters it writes, by position, to a
  fixed point from `dict_edit`'s and `dict_edit_value`'s node, through `let`
  aliases and a pattern's binder (writing a `Set`'s `Dict` writes the
  `Set`). A global that makes an owner of its own, a loop's entry, writes
  none.
- `readsAfterWrite`: each read of a local, in evaluation order, after it was
  handed to such a parameter. A call's arguments are evaluated left to right
  before it; a `case`'s alternatives each from what the scrutinee left, and a
  local handed in one is handed after the `case`; a join from what was handed
  at the jumps to it, to a fixed point; a name bound again, by a `let` or a
  pattern in a loop's body, holds a new value, and a lambda's parameters too;
  and a call handed an owner made there, an entry the inliner opened, writes
  nothing it is handed.

`Core.Lint` reports each as "the local d is read after it was handed to a
write in place", except in `core`'s `Dict` and `Set`, whose twins read a node
they handed to an edit where the edit wrote nothing (`updateT`'s `member`
after its help answers the empty dictionary), which `Dict.geng` argues.
`FloatIn`'s `writing` and `writtenIn` moved to the same module, unchanged.

**Measured.** The first walk reported in every native program, for three
reasons, each a rule above: a join walked from the end of its `EJoin`'s body
rather than from its jumps (the inlined `blackenT`), a loop's `let` binding
its names again each time round, and an inlined entry. With those, the
accept corpus has no report on `geng-hs` or `geng-c`, nor puritty's native
build. With `FloatIn`'s guard taken out, `dict-transient-floatin` prints the
wrong answer on both targets, as P1 did; with the lint on, the build stops
"after floatin, 2 violation(s)", `fill$tr`'s `d` and `fillS$tr`'s `s`. The
lint's spec has ten cases for the rule (483 examples).

§8.3 is done.

### Dnene71 · In-place writes held by the lint after every pass, not by running the writers last

Gilbert, 2026-11-24, took running `transient` and `arraypop` after every pass
that moves an expression, if measuring showed it cost nothing, and a check
the movers consult if not. It costs natively every `Dict` loop, so not; and
of the movers only `floatin` changes when anything is evaluated, and it
consults one already. The guarantee is `Core.Lint`'s instead: no local is
read after it was handed to a write in place, after every pass, which the
`core-golden` gate holds and which stops P1 at the pass that makes it.
