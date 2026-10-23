# M3 · A `let` binding moved into the branch that reads it: a survey (D878)

Status: **surveyed 2026-10-23; nothing is built.** `m3-sweep.md` §SW41.7's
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

Governing decisions: **D878** (this survey), **D719** (no warnings about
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
