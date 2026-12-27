# M3 · The close-out: what native must fix before it is done (a survey)

Status: **a survey, 2026-10-17. Nothing in the fork, `core` or the runtime is
changed; questions for Gilbert in §CL7.** *Answered in §CL8 and built in
§CL9–§CL31; the close-out ended 2026-10-20 with the document pass (§CL31).* §SW41.7's order is finished
(`m3-cost.md` §CO14) and every step of §NA16 is built, so M3 has no planned
step left. M4 waits for M3 to be done (`open-items.md`, "M4"). This review
asks what in the register must be fixed before native counts as done, and
what can stay registered, for a later milestone or as an accepted hole in the
native release notes (register M7, `per-target release notes`). It is the
pre-M2 gap review's shape (`warts.md` §8), one milestone later.

How it was done. Every open item in `open-items.md` was read: the 85 in the
pre-M3 gate, the native survey, the compile sweep and the M3 constraints, in
four passes, and the 64 before them and in M7 in a fifth, which kept the 24
that bear on native. `warts.md` §4, §5.2, §6 and §9 and `state-of-geng.md`
were read against the later documents. A sixth pass reproduced the two
register items in the crash class, listed every corpus case native does not
run, and ran the crash shapes natively against node. Each item was checked at
HEAD by reading the code, by finding the D-number that built it, or by
building a scratch program; what is only read is said to be read. The fork
is at `28554af6`, `core` at `33f50cb`, this repository at `1540f3d0`; node is
devbox's v22 (`/usr/bin/node` is v18 and fails on `String.isWellFormed`), clang
21. Every scratch build and run was capped at 8 GB.

## CL1 · What was found

One defect in the crash class, and it is in shipped `core`: **`Time.every`
gives a wrong value natively, with no error**, at any `msg` type that is not
boxed (§CL2). The register had it as reachable only by a builder nobody
ships.

Beside it, natively:

- a program importing `url` does not build, since `percentEncode` has no `c`
  row and no Geng body (§CL3.1);
- `core`'s 908 tests have never run, since `geng test` has no native runner
  (§CL3.2);
- three workloads are slower than node: JSON's `decode-string`, `SplitCount`,
  and `comments` `line` through remembered slots, the last also a leak that
  ends at the memory cap (§CL3.3);
- a child process nobody waits for stays a zombie, and opening a FIFO with no
  writer stops every task (§CL3.1);
- polymorphic recursion, D654's dictionary path, is still refused (§CL3.1).

The documents that describe native predate it: `warts.md` §5.2 is the plan
from before M3, `state-of-geng.md` says M3 has "§NA16's first step built",
and no native release-notes document exists (§CL3.5). And one item was found
fixed and still open: `when Array.get k items is Just (Just v)` compiles since
D593 (§CL4).

What did not turn up: no other crash. `run.log` (2026-10-17) has `geng-c` with
no diverge and 34 skips, each by platform, by feature or registered (§CL3.2),
and no `divergence.txt` names a native target. Deep recursion, `Debug.todo`
and running out of memory all end natively with exit 1 and a message, as on
node (§CL3.4). Of the register's performance items with a measured ratio,
native is ahead of node or level on every one but the three in §CL3.3.

## CL2 · `Time.every` at an unboxed type

`Time.every : Float -> Source msg -> (Posix -> msg) -> Task x Timer` hands its
row a builder, `\millis -> tagger (Posix millis)` (`core/src/Time.geng`:713),
which `Mono` specializes at the user's `msg`. The C row calls it as
`geng_call_I8` (`core/src/Ext/geng_core_time.c`:93), a function from
`int64_t` to `void *`. When `msg` is unboxed the specialized lambda answers
the value itself, and the row reads it from the wrong register:

| `msg` | node | native, `-O2` | native, UBSan |
|---|---|---|---|
| `Float`, `\p -> Int64.toFloat (Time.posixToMillis p)` | `1792233213579.0` | `6.8e-310`, three runs, exit 0 | refused: `g_core__Time__every_dkF8P__l12 … incorrect function type` |
| `Int64`, `Time.posixToMillis` | right | right, by luck: the integer is in `rax` | refused |
| a user's row, `withBuilder : (Int64 -> a) -> Task x a`, at `Float` | `42` | `5.08816456206756e-310` | refused |

A `double` comes back in `xmm0`; the row reads `rax`. At `Int`, `Bool`, `Char`
and `Int64` the bits happen to be where they are read, and it is still
undefined behaviour. `accept/time-every` uses boxed types, so the corpus does
not see it. `core`'s five other builder rows (`nowWith`, `hereWith`,
`getZoneNameWith`, `workWith`, `Process.work`'s) are each handed a constructor
and are safe today. A user's own `c` row can be written the same way and builds
at HEAD.

**Where a fix goes.** The type checker cannot refuse it: the declaration is
legal, the type is chosen at each use, and only `Mono` knows it, so a rule on
declarations would refuse `core`'s own six rows. Refusing in `Low`'s `GExtern`
branch (`packages/c-backend/src/Geng/C/Low.geng`:3053) is about 25 lines, and
would refuse natively a `Time.every` program that runs on JavaScript and the
BEAM. **Boxing at the call** is the same size: `callExtern` (`Low.geng`:3233)
passes a D507 adapter for each function parameter whose declared result is a
type variable, as `taskExtras` already does for `task_and_then`
(`Low.geng`:2630–2676, `geng_adapter_fn` at `runtime/geng.h`:385), and the six
rows call `adapter->call(build, (geng_slot[]){geng_slot_I8(x)})` and take a
slot back. That is D515's slot rule one level down. Putting the bits in the
`void *` instead would leave a pointer's tag on a non-pointer, which the
nursery may follow.

## CL3 · The rest that bears on calling native done

### CL3.1 · Correctness

- **`url` does not build natively** (`open-items.md` "`url.percentEncode`",
  M2's coverage survey). `packages/url/src/Url.geng`:268 has `js` and
  `erlang` rows and neither a `c` row nor a Geng body, so D320's gate refuses
  every native program that imports `url`. A Geng body would serve M5 and M6
  too. Small.
- **Polymorphic recursion is refused** (`open-items.md` "Natively,
  polymorphic recursion is refused", D654). `Low.geng`:2549 still answers "a
  witness abstraction, which specialization should have erased", and
  `accept/nested-type-eq` is the one accept case native does not build
  (`harness/README.md`:852). D654 decided a dictionary path natively; it is
  not built. A clean compile-time refusal, not a crash; medium to large.
  *Built 2026-10-17 as D763 (§CL12).*
- **A child nobody waits for stays a zombie** (§OS20). `geng_os_process.c`
  reaps only in `waitForExit`'s `waitid`; no `SIGCHLD` handling, no
  finalizer, so the pidfd and the process-table entry stay until exit. node
  reaps every child. Read, not run; small to medium.
- **Opening a FIFO with no writer stops every task** (`m3-os.md`, "A
  regular-file call on `os` holds the scheduler"). `open` is called in place
  without `O_NONBLOCK`. node's `fs.open` runs on its pool. A write-only open
  with no reader then fails `ENXIO`, which needs handling of its own. Read,
  not run; small.
- **A generalizing `let` of a value is built once per copy** (§NA19). A `let`
  at `Maybe a` used at `Int` and at `String` prints its `Debug.log` twice
  natively, once on JavaScript, against `log-lines`' "once per evaluation, on
  every target" (D640). Reproduced. Only `Debug` sees it, and `--optimize`
  refuses `Debug` (D346), so a release build cannot.
  *2026-12-24: a write in place sees it too, so it was a wrong answer and not
  only a cost: a record of a `Builder.pushLast` and a `Nothing`, read by a
  field, was pushed twice (`m3-sweep.md` §SW47). Dgmk123 gives a field read
  that leaves the variable open a copy another use asked for, which was that
  program's shape. A value used at two determined shapes is still built
  once for each, which is this item's case, and stays open.*
  *Closed by Dgmk124 (`m3-sweep.md` §SW48): a value that may write or log
  has one type, so one copy; a pure one built twice is only a cost.*

### CL3.2 · What nothing runs natively

- **`geng test` has no native runner** (§NA28). `Terminal/Test.geng` has the
  JavaScript and BEAM runners; `suites.py` runs 31 suites on node and five of
  them on the BEAM (D459), none natively. `core`'s 908 tests, which are the
  closest thing to a specification each primitive has, have never run on the
  C kernel. Medium. `warts.md` X17 says the same.
- **The corpus cases native skips**, 34 in `run.log`: thirteen are `node`'s
  platform or a D331 limit (`main-crash-exit-status` has the native twin
  `os-stack-crash`), eleven are about `js` rows, five are `stream` and
  `crypto`, which have only JavaScript rows, one is `nested-type-eq`
  (§CL3.1), and **four are portable subjects held only on JavaScript**
  because their test externs are `.js`: `main-exit-status`, `source-fan-in`,
  `source-race-give-back` and `task-cancel-stops`. D377's give-back
  (`geng_rt.c`:472–516) is never run natively by the corpus. `geng-c-gc` also
  skips `json-deep` by name.
- **D489's ten-million-deep floor has no case.** Two non-tail recursions to
  10,000,000 pass natively at UBSan's `-O1` and at `-O2`.
- **No gate runs `--optimize`** (D659, `m3-sweep.md` §SW32.2). `gates.py` has
  no such gate, and `run.py --optimize` can drive `geng-c`.

### CL3.3 · Slower than node

- **JSON `decode-string`** (§SW12.2 item 7). At 4,096,000, natively 0.169 s
  and 112 MB, node 0.096 s and 83 MB: 3.7× slower and 3× the memory net of
  the empty run, re-measured at HEAD; every other `json` series has native 2
  to 7× ahead. The cheap fix is one copy of each run between escapes in place
  of a slice appended per run; simdjson stays registered.
- **`SplitCount`** in `bench/native-languages`, `--runs 3` at HEAD: 10.3 ms
  with clang and 9.9 with gcc, node 8.3. Not in the register. `split` and
  `word_count`'s gcc gap is gone (10.3 against 9.9 ms, 34.5 against 34.6), so
  the "gcc is 1.5× clang" item is spent but for `fib`, where both are four
  times node.
- **Remembered slots at pinned objects pile up** (§SW30.2 item 11, §SW38.3).
  A remembered slot at a pinned object keeps every dead copy of an array
  alive. D680 took the formatter's copies out; the runtime is as it was.
  `comments` `line` reaches it at HEAD (`expected.tsv` holds the flag):
  natively 5.84 s and 138 MB at 16,000 against node's 3.27 s and 98 MB, and
  the 4 GB cap at 64,000, where node's driver steps ×2 to ×3. Any program that
  copies a large array a step does the same. A leak that ends in out of memory,
  and slower than node: large, and it needs a design (the item's two: promote
  a pinned object in place, which D600 set aside for its leak, or drop a slot
  whose array a full collection found dead).
- **Native's number costs are not measured against node.** `warts.md` §9 has
  rows for JavaScript and the BEAM and none for native: fdlibm against libm,
  `String.fromFloat` (Ryu, compiled from Geng) and `String.toInt`. §9.3's
  prediction that native lands "near fdlibm's own speed" is untested. Small:
  `bench/fdlibm` natively and a `fromFloat` loop.

Measured before later fixes, and to be measured again before anything is
decided on them: the native formatter's slopes 1.41 and 1.54 (before
D733–D735 and D741); a native build on `nesting` `lambda` and `if-chain`
(§SG6, before D743–D749); `custom-type` and `derive-types`' memory
(§SW41.8, the same).

### CL3.4 · How native fails

| shape | native | node 22 |
|---|---|---|
| deep non-tail recursion, also inside `Task.concurrent` and `inspect` of a 20,000,000-deep value | exit 1, `stack exhausted: the program recursed deeper than its 1 GiB stack`; the line before it kept | exit 1, `RangeError: Maximum call stack size exceeded` |
| `Debug.todo` | exit 1, `Error: TODO in module \`Main\` on line 37` | exit 1, the same and a JavaScript stack |
| out of memory: a growing array, `Array.repeat 2e9`, `String.repeat 1.1e9` | exit 1, `out of memory`, after one to ten `GC Warning:` lines | exit 134, V8's `FATAL ERROR … heap out of memory`; or `RangeError: Invalid string length` |
| a cgroup's limit and no `ulimit -v` | SIGKILL, 137, no message | (the platform's limit) |
| negative, `minInt` and reversed indices on `Array` and `String`; `//`, `modBy`, `remainderBy` by −1 and 0, `Int` and `Int64`, on run-time values | exit 0 | exit 0, byte-identical output |

Out of memory natively is not stderr's first line, since Boehm's warnings come
first, and has no corpus case; one would need `os`, since node aborts with
134.

### CL3.5 · Documents

- **`warts.md` §5.2** is the plan from before M3: N1 is answered by `Mono`
  (D491–D498), N3 by `c-backend` (D501–D504), N4 by the trampoline and D479,
  N5 by D489, N7 by §NA7, N8 by `m3-os.md` and `m3-embed.md`, N9 by D337; N6
  now has a nursery in front of Boehm (D561–D566); N10 stands, `String.length`
  and codepoint indexes O(n) natively (`geng_prim.h`:325, :474). It wants
  rewriting as §5.1 was for the BEAM, "built; what it cost". §4's X1, X6, X7,
  X16 and X18 are stale for native, X8 does not name D489, and §6 has had no
  M3 pass.
- **`state-of-geng.md`** is "Geng with M2's BEAM backend built", checked at
  `ac293ff`, decisions to D428, and says M3 is "under way… §NA16's first step
  built (D494)" (line 874). Its title, §1's diagram ("M3 (spiked)"), §2.6,
  §2.7 ("built on JavaScript and the BEAM"), §2.9, §3's platform table (the
  scheduler as "one-thread interpreter", `c` rows "no backend", no nursery,
  no `.so`, `Array` a "flat block"), §3's native sections, §4.1–§4.3, §5.2's
  "hypothetical" `os` program, §5.4 and §6 item 7 all predate M3.
- **No native release-notes document.** `docs/user/` holds `performance.md`
  alone. The M7 item has three native lines (D705, D636, D639); scattered
  entries it does not carry: a C compiler on the machine (D496); an old glibc
  baseline for a library others load (§EM9, which no register item carries);
  the 1 GiB stack, and `Bytes.Decode.guard` not catching its exhaustion; Boehm
  is conservative; `String.length` is O(n); `stream`, `crypto` and `node` have
  no `c` rows; the drop-then-push quadratic D708 accepts (`poppush` at 80,000,
  1.49 s natively and 29.5 s on node); and whichever of §CL3 is left.
- **Two orderings `core` does not document.** P7 and §E18.3 say
  `Task.concurrent`'s order is unspecified, and its doc comment
  (`Task.geng`:254–280) says nothing of order, while §E18.3 says
  `task-combinators` "pins the order answers arrive in". And the
  cross-process ordering of `core`'s four mandatory effects is unspecified in
  P7 and in no doc comment, where `Task.parallel` runs on several processes on
  the BEAM (D373). An audit of the corpus's concurrent cases, and a sentence
  each. A specification loosened after a release breaks programs; before it,
  it costs a sentence.

*All four done 2026-10-20 (§CL31, D790).*

## CL4 · Found done, still open

- **`when Array.get k items is Just (Just v)` natively** (§FL9.1): compiles and
  answers right at HEAD under UBSan, over the plain `when`, the self-tail loop
  pushing closures, `Array.first`, `Maybe Float`, a top-level and a literal
  array. D593 (fork `40edd0b3`, `m3-array.md` §AR13, the day after the item)
  describes the same mechanism and the same refusal. No case holds it:
  `accept/case-through-shape-copy` has a custom type, an enum and a `Result`.
- **The C kernel has no primitive at the three new widths** (M1b, `Int`):
  `geng_prim.h`:74 has `geng_prim_i64_add` and the rest (§NA22, D505).
- **A sequential `race` is not a race** (M1b, `Task`): §NA7 built §E18's
  scheduler natively and `geng-c` runs `task-race`. `warts.md` N7 says it too.
- **Scaling sweeps** (§AR13): `harness/scaling.py`, D726–D731.
- **The embedding ABI** (§NA16 step 10): built, §EM15–§EM21, with `embed.py`;
  its old-glibc line belongs in M7.
- Spent by later decisions, read but not run: §NA21's `|>` rewrite (no
  `apR`/`apL` survives in the C, §NA32.5); reference counting with reuse
  (D557); the nursery (D563, step 4 as D582/D583); the BEAM's abandoned
  readers (D567, D569, D572, D574); the compiler-inserted array transient
  (D697, D703, D709); `pushLast` in a loop (D715–D724); the transient's owner
  (`runtime/geng.h`:313); D18's scheduler and release handlers (D495); the
  §SW41.8 intermediate binary, which the final one does not reproduce.

## CL5 · Left registered

Of the 85 M3 items and the 24 older ones bearing on native, the rest stay
where they are, each for a reason its item gives: BEAM-only or JavaScript-only
items (D480's closure, hibernation, `fib` at 1.4× stock, `Os.Process` on the
BEAM, the EUC-KR variable); native performance a decision set aside or no
program has paid for (pretenuring D564, parallel marking D558, update in
place D518, the transient pass's five next cases, Boehm's inline allocation,
`module-mesh` at 3× stock, the pinned walk's sawtooth); tooling (gdb, coverage,
the Boehm build cache, the stream order under load, the two canaries, the
formatter items); and the same on every target (`Time.here`, the exit code's
width, D519). The rebuild importing 1,024 modules, 1.1 GB where stock takes
356 MB at four times the imports, is the compiler's and not native's, and is
§CL7's question 5.

## CL6 · The leanings

1. **`Time.every` first, by boxing at the call** (§CL2): D507's adapter for a
   builder whose result is a type variable, the six `core` rows taking a slot,
   and a case `accept/extern-builder-unboxed` that runs `Time.every` into a
   `Source Float` and a `Source Int` and a test row at `Float`. Refusing would
   make a portable program native's error.
2. **`url`'s `percentEncode` as a Geng body**, the rows kept where they are
   faster, so it builds natively and on the next targets.
3. **`geng test` natively, and `suites.py` holding the suites on it** as D459
   holds five on the BEAM, `core`'s first. Whatever it finds is close-out work.
4. **The coverage cases**: nested-`Maybe` rows in `case-through-shape-copy`;
   the ten-million floor natively; the four portable cases given `c` test
   externs; the generalizing `let` as a recorded `geng-c` divergence. **And
   the `--optimize` gate** D659 decided.
5. **The `os` pair**: reap a child when its handle is dropped, through a
   `SIGCHLD` handler that walks the pidfds; open a FIFO non-blocking and wait
   on it through the scheduler, as a read does.
6. **Slower than node, fixed where it is cheap**: `decode-string`'s one copy a
   run; `SplitCount` profiled first. Native's number rows measured into
   `warts.md` §9 before anything is decided on them.
7. **Remembered slots, as a survey** of its own (`m3-memory.md`'s next
   section): it is a leak, the second of Gilbert's rules, and slower than
   node, and its two candidates trade a leak against a copy.
8. **Polymorphic recursion, D654, last**, since it refuses at compile time and
   one case meets it; or to M7 if the rest runs long.
9. **The re-measures** of §CL3.3's last paragraph, each ticked or re-recorded.
10. **The documents**: `warts.md` §4, §5.2 and §6 for native; `state-of-geng.md`
    rewritten as "with M3 built"; `docs/user/native.md`, the native release
    notes, gathering §CL3.5's entries and the M7 item's; the two ordering
    sentences in `Task`. Then M3 is done, and M4's survey is next.
11. **§CL4's items ticked** with the evidence above, in the commit that
    records the answers.

## CL7 · Questions for Gilbert

1. **`Time.every`: box at the call** (§CL2), or refuse natively in `Low`?
2. **Is "native beats node" a close-out bar for every workload** the register
   and the benches measure, so `decode-string`, `SplitCount` and
   `comments` `line` are M3's, or a goal held by the release notes for
   micro-workloads?
3. **`geng test` natively, and `core`'s suite in `suites.py`**, inside the
   close-out? It is the largest gap, and what it finds is unbounded.
4. **Remembered slots: a survey inside the close-out**, or M7's, with the
   documented way out (no array copied a step)?
5. **The rebuild that imports 1,024 modules** (§SW30.2 item 13): the
   close-out's, M4's question of the Haskell compiler's lifetime, or later?
6. **Polymorphic recursion natively, D654**: build it now, or an M7 hole
   until a program needs it?

## CL8 · Gilbert's answers: D757–D762

Given 2026-10-17, with two questions explained further first (§CL7's 5 and 6).
The rebuild was measured again at HEAD to explain question 5: `modules`
`star`, `js-rebuild`, 509 MB and 0.96 s at 1,024 imports and 1.71 GB and
2.4 s at 4,096, where 2026-10-10's binary took 1.0 GB at 1,024 and reached the
4 GB cap at 4,096. D743–D749 halved it, and from 1,024 to 4,096 it steps ×4.4,
so it is linear now and about 4.8 times stock's memory (356 MB, 0.8 s).

- **D757 · `Time.every` is fixed by boxing at the call.** Every function a `c`
  row takes is followed by an adapter for the shapes its use calls it at
  (D507's), and the row calls it with every argument at once as slots and
  takes a slot back. Not only a function whose declared type has a variable:
  `geng_call_*` answered a `void *`, so a builder of a concrete unboxed result
  was as wrong, and those helpers are gone. Built, §CL9.
- **D758 · Native beating node is a goal, not a close-out bar.** Every place
  it does not hold gets a written explanation, and where meeting it is
  difficult the two of us decide what to do, case by case.
- **D759 · `geng test` natively is the close-out's**, with the suites held on
  it in `suites.py`, `core`'s first.
- **D760 · Remembered slots at pinned objects are surveyed now**, inside the
  close-out.
- **D761 · The rebuild that imports 1,024 modules is not fixed.** The Haskell
  compiler is to be replaced by a compiler written in Geng at the end, so its
  front end's costs are not worth the work; the numbers above are the
  record. This also says what M4's "the Haskell compiler's lifetime" is
  heading for.
- **D762 · Polymorphic recursion natively, D654, is solved soon**, inside the
  close-out and not left for a later milestone.

## CL9 · D757 built, 2026-10-17

`Low`'s `ExternRow` says which of a row's parameters are functions
(`adaptedParams`), and `callExtern` follows each with an `XAdapter` for the
use's shapes, every argument along its result (`adapterSig`), so
`UInt32 -> UInt32 -> seed` is called with both at once and a lambda answering a
lambda is applied through `geng_apply_`. An extern used as a value is wrapped
per use, its wrapper named by the adapters' shapes too, since an adapted
function's own shape is `P` whatever it answers. `geng.h`'s four
`geng_call_*` are one `geng_call(f, adapter, args)`, answering a slot, and
`core`'s six rows (`now`, `here`, `getZoneName`, `every`, `entropy`, `work`)
take an adapter beside each builder; `every`'s ticker keeps it, unmarked,
since it is the program's static. No other package's `c` row and no corpus
case takes a function.

`accept/extern-builder-unboxed` holds it: `Time.every` into a `Float`, an
`Int64`, a `Bool` and an `Int` source, and the case's own rows calling a builder
of one argument and of two at a `Float`, an `Int`, a `Bool` and a `String`, by
a lambda answering a lambda, and an extern used as a value. It passes on node,
the BEAM, native and native under `GENG_GC_STRESS`, and every `time`,
`random` and `process-work` case passes natively under both.

**The gates**, the twelve beside each other: ten pass in 3,163 s, `run`'s
3,288 case-runs with the 47 recorded diverges, `suites` 31 of 31, `scaling`
with 94 expected flags, `native`, `embed` (129 pass, 7 skip), `beam`, `cache`
184, `proto`, `resolve` and `wire`, whose reports grow by the new case's
module. `core-golden` and `fmt` failed on the new case alone, which had no
golden, and on `deps.sha256`'s rows naming it; no module's digest moved.
Recorded, the two pass. `scripts/upstream-drift.sh` lists nothing undecided.

## CL10 · `url` natively, and three coverage cases, 2026-10-17

**`url` builds natively.** `percentEncode` and `percentDecodeWith` had rows
for JavaScript and the BEAM and nothing else, so D320's gate refused every
native program importing `Url`. Each has a Geng body now, over the string's
UTF-8 read through `Bytes.get` (`Bytes.toArray` is not exposed), written to
the Erlang row's rules: every byte but a letter, a digit and `-_.!~*'()` is
`%XX` upper-case, and a decode answers `Nothing` for a `%` without two hex
digits after it or bytes that are not UTF-8. `url`'s suite passes 105 of 105
with `GENG_EXTERN_BODIES=1`, which compiles the bodies in place of the rows,
and fails with a body broken on purpose, so the suite does read them.
`accept/url-percent` holds every target to them: twenty rows, whose expected
lines are node's `encodeURIComponent` and `decodeURIComponent`, and a URL's
round trip, on the eleven fork targets; stock skips it by a new `url`
feature, its shell having the published package under another name.

**Three cases.** `case-through-shape-copy` gains `Just (Just v)` over an
`Array (Maybe Int)` by `Array.get` and an `Array (Maybe Float)` by
`Array.first` (§CL4), passing on all twelve targets.
`accept/recursion-ten-million` is D489's floor: two recursions without a
tail call, ten million deep, which allocate nothing so that no collection
scans the stack. It requires a new feature, `deep-stack`, which `geng-c`,
`geng-c-gc` and `geng-beam` have and `embed.py` takes away, a library running
on its host's thread. `accept/let-generalized-log` says a generalized
let-bound value is evaluated once (D640); natively it is evaluated once per
shape (§NA19), which its `divergence.txt` records for `geng-hs-mono`,
`geng-c` and `geng-c-gc` by a `# stderr:` header `run.py` now reads, a
target's lines joined by ` | `, where before a case's `stderr` failed whatever
its record said.

**What the four JavaScript-only cases need first.** `source-fan-in`'s and
`source-race-give-back`'s rows close their source, which F4 gives a host
beside `emit`, and natively a row has `geng_source_emit` and no close.
`source-fan-in`'s `wrongType` row is JavaScript's check of an emitted value
against the source's type, which a C row cannot be held to the same way: it
emits a slot, and a slot of the wrong shape is read as the reader's shape.
`main-exit-status` is node's event loop kept alive by an open interval, which
natively is no resource at all. These are the next checkpoint's.

**The gates**, the twelve beside each other: nine pass in 3,196 s, `run`'s
3,324 case-runs with 50 diverges (the three new are
`let-generalized-log`'s), `suites` 31 of 31, `scaling` with 94 expected flags,
`embed` 131 pass and 8 skip (`recursion-ten-million` the new skip). `core-golden`
and `fmt` failed on the three new or changed cases and on `deps.sha256`, and
`beam` on `case-through-shape-copy`'s link golden, which its `String.fromFloat`
moved. Of the digests, `url`'s moved in every case, since every case's
workspace compiles it, and so did `core.Array`'s and `core.Maybe`'s after the
passes, whose specializations `url`'s new bodies add to; no other module's but
`core.Debug`'s in the new case. Recorded, the three pass.

## CL11 · The JavaScript-only cases on every target, and the `optimize` gate, 2026-10-17

**A row closes its source natively.** F4 hands an implementation a source's
`emit` and `close`; JavaScript's wrapper and the BEAM's `source_handle` give
both, and natively a row had `geng_source_emit` alone. `geng.h` gains
`geng_source_shut`, the runtime's `source_shut`: the source is closed and a
reader parked on it answered `Nothing`, and closing twice is not an error.

**Three cases run everywhere.** `source-fan-in`, `source-race-give-back` and
`task-cancel-stops` required `extern-js` only because their implementations
were JavaScript; each now has a C file and an Erlang module beside it, written
to the JavaScript's comments, and requires what its subject needs. Natively
all three pass, under `GENG_GC_STRESS` too, so D377's give-back
(`geng_rt.c`'s `source_give_back`) and D286's per-process wait are held there
for the first time; three repetitions on the BEAM and both native targets
agree. One row diverges on the BEAM, recorded: `emitThenFail` emits and fails
in one call, and on the BEAM an emit is a message to the source's process, so
the fail settles the race before the reader is answered; the event comes back
and is read once, which is what the case holds, and the order of two answers
from one call is the unspecified order §CL3.5 is about.

`source-fan-in`'s `wrongType` row is `source-emit-checked` now, on JavaScript:
the message is JavaScript's wrapper's. The BEAM checks an emitted value too, as
a boundary crash in the implementation (`geng_rt:source_handle/2`, D401), and
natively nothing checks; that is registered, with the comparison a check would
be. `main-exit-status` stays JavaScript's: its subject is node's event loop
kept alive by an interval left open, which natively and on the BEAM is no
resource at all.

**The `optimize` gate (D659).** `run.py --optimize` on the accept cases, on
`geng-hs`, `geng-beam` and `geng-c`, the three targets a program ships to;
under it `run.py` works in `.harness-work/optimize/`, so the gate runs beside
`run`. Measured alone before it joined: 591 case-runs, 497 pass, 4 recorded
diverges and 90 skipped, most of them a `debug` case `--optimize` refuses
(D346).

**Gates**, the fourteen beside each other, `fmt-fuzz` among them: all pass,
`run`'s 3,336 case-runs with 51 recorded diverges, `optimize`'s 591 with 4,
suites 31 of 31, scaling with 94 expected flags. The first run beside `run`
failed 59 and 61 case-runs on the two gates, `optimize` building in `run`'s
`.harness-work/geng-hs/w2` at the same time; `run.py --optimize` now builds
under `.harness-work/optimize/`. `core-golden` and `beam` failed on the changed
cases' goldens and `source-emit-checked`'s missing ones, `mono/deps.sha256`
gaining that case's two rows alone, and pass recorded. `wire`'s sizes move
with the new case.

## CL12 · Polymorphic recursion natively, D763, 2026-10-17

D654 decided a dictionary path natively and D762 put it in the close-out.
Read first: what reaches `Low` for `accept/nested-type-eq` is already what the
path needs. The specializer gives up on the site whose demand grows, and keeps
its `EWitLam` and `EWitApp`. `Mono` walks a witness abstraction as it walks a
lambda, so it copies a constrained definition per shape, the witness still a
parameter, and the copy at `Nest (Array $P)` asks for itself, a fixed point.
Every binding a program reaches is closed; `geng-hs-mono` ran the case under
`GENG_MONO_STRICT=1` all along. What was missing was `Low`, which refused the
two nodes. It is the copy-by-shape argument of `m3-native.md` §NA3, with the
witness arriving at run time instead of compile time: a copy does nothing with
an `a` but move it, and whatever inspects one goes through the witness.

- **D763 · Natively, a kept witness is a parameter.**
  - `Low` takes an `EWitLam` over a lambda as one C function: the witnesses
    first, then the arguments. A site applying both is one call; a site
    applying the witnesses alone, a method stored in a table, is a partial
    application.
  - A table with a context, an `EWitLam` over a record, is a function of its
    witnesses. It is never a CAF, since what it answers depends on them.
  - A witness application with an argument list after it is one spine to
    `globalAt`. Any other head is an `XApply`. A witness is a record of
    methods at `P`, or `{}` at `U` for a class with none, as the binder it
    meets has it.
  - The two `XCannot`s are gone (`Low.geng` `funParts`, `witnessApplied`).

Two fixes to the fork came with it:

- **Mono's copy of a constrained definition had `{}` for its variables** in
  its binder type: `$i$Eq$Nest$eq$kP : (Case.Nest {  }, …)`. `substT`
  leaves a `TForall`'s own variables alone, and `closeT` closed them.
  `instance_` and `copyLocal` now substitute through the quantifier, giving
  `Case.Nest Basics.$P`. `Low` reads a function's shapes from its lambda's
  binders and was not affected; the dump and anything that reads binder types
  were.
- **`Core.Pass.TailCall` loops through an unchanged witness.** `Array`'s
  `eqFrom` behind a kept `Eq (Array a)` calls itself as
  `app (witapp eqFrom $w) …`, which `loopify` did not count as a self call. So
  each element was a frame on every target. Measured before the fix on
  `Nest Int` two levels down:

  | elements | node | BEAM | native |
  |---|---|---|---|
  | 1,000 | passes | passes | passes |
  | 5,000 | stack exceeded | passes | passes |
  | 10,000,000 | stack exceeded | passes | passes |

  The BEAM has no stack limit, and native's 1 GiB stack covers it (D489).
  A self call passing the same witness variables now loops inside the
  abstraction, and node compares a million. A self call at other witnesses,
  the one that grows, stays a call, and its depth is the value's nesting,
  not its length.

**What the reading predicted and the cases did not find.** Specialize's written-out chain
of tables gives every inner node the outer node's type
(`Specialize.hs` `pending`, and `rewrite`'s `Nothing` branch). `Mono` would
then key an inner table from the wrong type: `P` where `I4` is right, a
miscompile. JavaScript and the BEAM erase types, so neither would see it.

The chain is written out only when a *table* binding grows. A derived
instance's method asks for itself (`$i$Eq$Tree$eq` at
`Tree (Maybe (Array a))`), and the chain it passes, `Maybe`'s table over
`Array`'s, is copied closed at every shape (`Maybe.$i$Eq$Maybe$sdd4d7f1f`),
or kept with each node at its own type inside the copy. A table grows only
from a hand-written instance whose context recurses. Only the packages the
toolchain ships may write an instance (`INSTANCE DECLARATION NOT ALLOWED
HERE`), and none of them gives up: every suite's give-up list is empty
(D356), and `geng-hs-spec` refuses any corpus program that gives up. So it is
unreachable today. It is registered, to be fixed when user-defined classes
open, where a case can reach it.

**Cases.**
- `accept/nested-type-eq` runs natively.
- `accept/nested-type-shapes` (`core-types`) pins the shapes:
  - `Nest` at `Int`, `Float` and an enum.
  - `compare` and `inspect`, each as polymorphic-recursive as `Eq`.
  - Two variables of which one grows, keyed `[P, I4]`.
  - `Tree`'s chain of tables through `Maybe`.
- `accept/nested-type-long` compares a hundred thousand elements two levels
  down. Its one divergence is `geng-hs-nopasses`, which leaves `TailCall` out.
- The `polymorphic-recursion` feature is gone from `geng-c`, and so from
  `geng-c-gc` and `embed.py`. It stays off `geng-hs-spec`.

**Gates**, the thirteen beside each other: twelve pass.
- `run`: 3,360 case-runs with 52 recorded diverges, the new one
  `nested-type-long` on `geng-hs-nopasses`.
- `optimize`: 597 case-runs with 4 diverges.
- `embed`: 134 pass, two more than before, the new cases.
- suites 31 of 31, and scaling with 94 expected flags.
- `beam` failed on the two `geng_rt` rows the register has as failing under
  load (§SW45.3), and passes alone.
- `core-golden` was recorded before the run:
  - `core.Array`, `core.Basics`, `core.Dict`, `core.Json.Value` and
    `core.String.Parser.Advanced` move in every case's digests. Each has a
    constrained self-recursive definition kept generic in its module's Core,
    which a program reaches only through a give-up and which is now a loop.
  - `record-witness-applied-instance`'s `Helper.sameAfter` is one too.
  - `nested-type-eq`'s copies gain `$P`.

## CL13 · `geng test` natively, and five suites held there, D759 and D764, 2026-10-17

D759 put `geng test` natively in the close-out, with the suites held there in
`suites.py`, `core`'s first. Four things were missing: a `c` row for
`gren-lang/test`'s `runThunkWith`, which every test runs through; a runner; a
native branch in `geng test`; and a native run of the suites.

- **D764 · Natively, a test's thunk runs inside the runtime's catch.** The row,
  `geng_test_run_thunk_with`, calls the thunk inside `geng_catch`, which `geng.h`
  gains. `geng_catch` sets a `sigsetjmp`, and each crash goes back to it with
  its message before it would print and exit:
  - `geng_crash` and `geng_crash_todo`: a `Debug.todo`, out of memory, the
    runtime's own refusals;
  - a `Handle` opened at the wrong shape;
  - in an executable, D489's fault in the guard, the stack exhausted.

  The row hands the message to the runner's `Err`, which makes it the test's
  failure, "This test failed because it threw an exception", as a JavaScript
  throw is and a BEAM process's crash is (D460). A library's boundary already
  works this way, by `siglongjmp` (D21, `m3-embed.md` §EM16), and the
  collectors find roots by scanning the stack, so the frames the jump drops
  need no unwinding.
  - **A crash inside the runtime's slow path is not caught.** A collection
    there may be half done, so the program ends as before. The slow path now
    counts its depth in an executable too, where it was a library's alone.
  - **Inside a catch the slow path keeps D618's 256 KB in reserve.** It is not
    begun with less of the stack left: that is the stack exhausted, caught.
    So a recursion that allocates on every frame is caught before it can
    reach the guard inside a collection.
  - **The stack a caught overflow touched is given back** (`madvise`, below
    the catch). Measured: a run that peaks at 1.05 GB with the overflow holds
    5,156 kB after it.
  - **In a library** the stack exhausted still ends the call, as before. A
    call that crashes back to the boundary forgets any catch it was inside
    (`geng_library_crashed`).
  - **The cost** is one `sigprocmask` per test, from the jump restoring the
    mask so that a fault's handler leaves its signal unblocked.

  A process per test was the other way. A test's answer is an
  `Array Expectation` in the heap, which a child would have to serialize to
  its parent, and a crash is the exception rather than the rule.

**The runaway test hung natively.** `gren-lang/test`'s own suite has a test
whose thunk recurses without end, `overflow n = 1 + overflow (n + 1)`, to hold
that a crash is a failure. Natively it never finished. clang compiles the thunk
to `jmp .` (read in `objdump`): its tail-recursion elimination carries the
`1 +` in an accumulator, and the recursion becomes a loop that touches no
stack. `accept/os-stack-crash` met the same thing (`m3-os.md` §OS15) and pushes onto an
array after the call, which no C compiler can make a loop. The suite's test
now does that too. A second test holds a `Debug.todo`, the crash every backend
has (D347): 394 tests where there were 393, passing on node, the BEAM and
natively. A program whose recursion never ends can therefore run forever
natively, where node and the BEAM end it. That goes in the register's native
release notes.

**The runner** is `packages/test-runner-os`, `Test.Runner.Os`. It has `run`
and `runWithOptions`, and `runTasks` and `runTasksWithOptions` for D463's task
tests, in one package as the BEAM's are. It writes `test-runner-node`'s summary
through `Console`, and sets status 1 through `Os.Env.setExitCode` when a test
failed. It has no heap limit, which the BEAM's runner needs because a BEAM
process has no stack limit. Natively a runaway recursion is caught at the stack,
and the process's memory bound is D566's. A native program has no scope for an
`await`, so what a task test starts it stops itself, as on node.

**`geng test`** chooses the runner by the project's target
(`Terminal.Test.runnerFor`), so a native project needs `test-runner-os`. It
builds as `geng run` does, through the Geng backend at `-O0`, and runs the
executable. A crash a test does not catch, one inside a collection, ends the
run with D489's status 1.

**The suites.** `suites.py` marks a suite `native` and runs it again as
`NAME-native`, held to the same count. The project is derived as the BEAM's
is, now one `derive` over a `Platform`: runtime `os`, `os` and `test-runner-os`
for `node` and `test-runner-node`, and `harness/os-runner/` handing the suite
to `Test.Runner.Os`. Each is compiled as `run.py`'s `geng-c` compiles the
corpus: clang under UBSan at `-O1`, every warning an error, and
`GENG_MONO_STRICT=1`. Each runs in the 4 GB scope. None is held to a
specializer report, since a native build writes none, as a `beam` one does not.
The five the BEAM runs are the five that can run natively; every other suite
depends on `node` or on `gren-unit-node`.

| suite | node | BEAM | native | native, `GENG_GC_STRESS=1000` |
|---|---|---|---|---|
| `core` | 908 | 908 | 908 | 908 |
| `test` `TestsMain` | 394 | 394 | 394 | 394 |
| `test` `SeedTestsMain` | 1 | 1 | 1 | not run |
| `compiler-common` | 469 | 469 | 469 | 469 |
| `url` | 105 | 105 | 105 | 105 |
| `diff` | 10 | 10 | 10 | 10 |

The stress column was run once by hand, with `geng-c-gc`'s flag added to the
suite's: `core` in 58 s, `compiler-common` in 198 s, and `test`'s `TestsMain`
in 2,983 s, the caught overflow included; where that time goes was not
measured. That is too slow for the gate, which runs the suites unstressed.

All five passed natively the first time they built: `core`'s 908 tests, the
closest thing each primitive has to a specification, find nothing on the C
kernel. Only the runaway test above stopped one.

**`geng test` is held** by two fixtures:
- `harness/geng-test/native`: node's modules, 9 pass.
- `harness/geng-test/failing-native`: the BEAM's three task failures, and two
  crashes in `Crashes`, a `Debug.todo` and the stack exhausted. It is held to
  2 passing and 5 failing, exit status 1, and each failure's words. The test
  after the crashes passes.

**Gates**, the thirteen beside each other: eleven pass.
- `run`: 3,360 case-runs with the 52 recorded diverges.
- `optimize`: 597 case-runs with 4 diverges.
- `suites`: 38 of 38, where there were 31: the five `NAME-native` runs and the
  two native `geng-test` fixtures.
- `embed`: 134 pass and 7 skip, as before. A library's runtime now counts its
  slow path for the catch too, and forgets a catch when a call crashes.
- `native`, `beam`, `cache`, `proto`, `resolve`, `core-golden` and `fmt` pass.
- `scaling` failed on three BEAM `string-scan` `toArray` series, and `wire` on a
  timeout in its codec's worker. Neither touches what changed, and both pass
  alone, `scaling` with its 94 expected flags.

`scripts/upstream-drift.sh` lists nothing undecided.

## CL14 · Remembered slots at pinned objects, surveyed, D765, 2026-10-17

D760's survey is `m3-remset.md`. At HEAD the native formatter on 16,000 line
comments peaks at 2.82 GB, and at 24,000 and 32,000 passes 4 GB, where Boehm
alone takes 49–92 MB. Three of the nursery's lists keep the dead array copies
(D600's slots, the barrier's, and old records remembered whole again), and
what they point at is pinned for the whole run: 17 top-level parsers by their
static slots, and live locals of the comment fold. A prototype of weak lists,
top-level values as precise roots and a cheaper old-array scan takes 32,000 to
4.26 s and 121 MB, against node's 12.6 s and 325 MB, and the formatter over the
real sources from 63 MB to 38 MB. Gilbert said to build it, and that the
formatter must be fixed eventually (§RS11).

On the way, `geng.c` gained `<sys/mman.h>` outside the nursery's part, since
D764's `madvise` had made `-DGENG_NO_NURSERY` fail to compile, and
`harness/geng-test/failing-native`'s `Crashes.geng` was formatted, which D759
left unformatted (its `Debug.todo` stays on line 28, which `suites.py` asks
for).

Gates, the thirteen beside each other: twelve pass, run's 3,360 case-runs with
52 recorded diverges, optimize's 597 with 4, suites 38 of 38, scaling with 94
expected flags; `fmt` failed on `Crashes.geng` alone and passes formatted.

## CL15 · Remembered slots at pinned objects, fixed, D766–D768, 2026-10-17

Built as `m3-remset.md` §RS12 has it: the nursery remembers weakly what it
carries past a collection (D766), a top-level value of a pointer shape is a
precise root (D767), and the old-array scan leaves an old item alone (D768).
`comments` `line` natively: 16,000 in 0.99 s and 65 MB, 32,000 in 3.70 s and
154 MB, where they took 3.34 s and 2.82 GB, and 14.9 s and 9.5 GB. Node takes
2.29 s and 165 MB, and 12.6 s and 325 MB. The formatter over the real sources
takes 38 MB, where it took 63. `accept/remembered-pinned-copies` bounds
peak memory at 200 MB, which the runtime before the fix passes at 3.3 GB;
the sweep's `canary/remembered-pinned` is the reproduction, held by the
scaling gate. The formatter's own copying is still owed (§RS11).

Gates, the thirteen beside each other: nine pass, run's 3,372 case-runs with
54 recorded diverges (the new case's two), optimize's 600 with 4, suites 38
of 38, embed 134 of 141 with 7 skipped. core-golden and fmt failed on the new
case's missing goldens, recorded as additions alone; beam failed on the row
"a source sent to a process on this node, which drops it, is freed" and
scaling on `library/string-scan` `toArray` emoji on the BEAM, neither touched
by a C runtime change. The four together after it all pass, scaling with 94
expected flags and 0 failures.

## CL16 · A source's emit checked natively, D772, 2026-10-18

§CL11 left it registered: a C row hands `geng_source_emit` a slot, and the
reader takes it at its own shape, so an `Int` emitted into a `Source String`
is read as a pointer. The register's sketch compared shapes where a value meets
a reader, in `geng_source_emit` for a parked one and in `next_run` for a queued
one. That would crash in whichever process reads, perhaps long after the row
returned. JavaScript's wrapper throws at the emit and the BEAM crashes the
emitting implementation (D401), so the check belongs at the emit too, and it
can be there if the source knows its element's shape from the start.

- **D772 · Natively, a source keeps its element's shape, and an emit is held
  to it.**
  - `Source.new` is named by the shape `Task x (Source a)` gives `a`, as
    `task_concurrent` is by its element's (D505): `geng_source_new` takes the
    shape and the source keeps it.
  - `geng_source_emit` compares the slot's shape with the source's before
    anything else, closed or not. Another shape is a boundary crash in the
    emitting row: `a value emitted into a Source is an Int, a UInt32, a Char or
    an enum where its type asks for a value in the heap`. Its wording and its
    path through a catch and a library's crash are an `inbound` of the wrong
    shape's (D516), both through one `shape_crash` in `geng.c`.
  - `source_next` loses its suffix: what it needed a shape for, the empty
    array a closed source answers, is the source's. The parked reader's
    `waiting_shape` and `geng_next`'s are gone with it.
  - What the shape cannot see is not seen: a `Bool` emitted where an `Int`
    is asked for is `I4` either way, and a record where a `String` is asked
    for is `P` either way. JavaScript's wrapper and the BEAM's `Check` look
    at the value; natively a slot carries its shape and no more, as a
    `Handle`'s does.

**What is below the shape, D773.** The worse half is the pointer shape,
not `Bool` against `Int`: a record emitted where a `String` is asked for
passes, and the reader reads a record as a string, which can corrupt memory.
A wrong `Bool` or enum tag cannot: every `switch` the backend prints has a
`default:` arm, and a `Bool` is read as `== GENG_TRUE`, so an unknown tag is
a wrong answer, not a crash. Natively the pointer case cannot be checked. The
BEAM's normalizer works because a term describes itself (D401), and a C
pointer to the wrong thing is unsafe to look at, since reading it is the fault;
Boehm's objects carry no header to read (D560). Nor is the gap the source's:
a row's answer, a callback's arguments and a `Handle`'s contents cross the
same way, and a C row can write anywhere in memory already.

- **D773 · Natively a C row's values are trusted below their shape.** The
  runtime checks the shape where it has one to check, an emit (D772) and a
  `Handle` (D516), because a number where a pointer belongs is the likely
  mistake and a certain memory fault. Below the shape it checks nothing, and
  that is written down rather than built: in `ffi.md` F3, and among native's
  release notes (register, M7). A range check on `Bool`, enum and `Char`
  values, which `Source.new` could carry as a tag count beside the shape, was
  considered and not built: it catches only wrong answers.

**Cases.** `accept/source-emit-native-shape-crash` emits `42` into a
`Source String` from a C row and holds the crash's first line and exit
status on `geng-c` and `geng-c-gc`; it needs `os`, as
`inbound-native-shape-crash` does, so it is native's alone. Without the check
the program wrote its line and exited 0. `source-emit-checked`'s comment says
what natively does now. Every source case passes natively, under
`GENG_GC_STRESS` too.

**Gates**, the thirteen beside each other: all pass. `run`'s 3,384 case-runs
with 54 recorded diverges, the new case's two native runs among the passes;
`optimize`'s 603 with 4; suites 38 of 38; embed 134 of 141 with 7 skipped;
scaling with 92 expected flags and 0 failures. No golden moved: the new case
is a `main` case with no Core pinned, and `source-emit-checked`'s change is
its module comment.

## CL17 · The `os` pair, D774 and D775, 2026-10-18

§CL6's fifth item, built and written in `m3-os.md` §OS24. **D774**: a child
is reaped when it exits, waited for or not, through a wait on its pidfd from
the spawn that the stall rule does not count (`geng_io_quiet`), not §CL6's
`SIGCHLD` handler, which would take a process-wide signal from a runtime that
is also a library loaded into another program. **D775**: `Os.File.open` opens
without blocking; a FIFO's handle is a pipe whose read waits for a writer
first, and an open to write that finds no reader is made again on a timer,
1 ms doubling to 64 ms, since nothing announces a reader. Held by
`accept/os-process-reaped`, `os-fifo` and `os-stalled-beside-child`, each
failing with its rule broken, and three more scenarios in
`harness/c-runtime/loop.c`. `spawn`'s cost is unchanged (0.55 to 0.61 ms a
child). Left: the whole-file calls on a FIFO, in the register.


## CL18 · Where native is slower than node, D776–D779, 2026-10-18

§CL6's sixth item, under D758: every place native does not beat node is
fixed or explained, and the hard ones decided with Gilbert. The survey was
every `library` probe on `native` and `node`
(`bench/sweep/results/2026-10-18-cl18-native-node.tsv`), with a new
`math-fns` probe and `bench/native-numbers` for `warts.md` §9's rows: 20
`native-slower` and 52 `native-larger` flags, net of each target's smallest
run. The `source` family's failures are the compiler's, held by the scaling
gate (§SG10), not native against node. Each fix was measured probe by probe
afterwards (`results/2026-10-18-cl18-{after,final,final2,final3}-*.tsv`);
the last runs shared the machine with another session's workload, so times
below a tenth of a second are only read where they moved several times over,
and memory is read throughout.

### CL18.1 · Fixed

- **A search finds the first byte with `memchr`** and compares the rest
  there, where it was a byte loop (`geng_prim_str_find`). `contains`, `count`,
  `indices` and `lines` on Greek and CJK text are no longer slower than node.
  Still O(n·m) at worst, which `String`'s comments say.
- **A string or bytes with no buffer or block is atomic.** `geng_bytes_new`
  allocates its inline data with `geng_alloc_atomic`, and a promotion past
  the free lists of one that points only into itself is atomic too, so
  Boehm neither clears nor scans it. *Since D900 (`m4-puritty.md` §VA7.7,
  2026-10-24), one on the free lists is atomic too.* `bytes-flatten` was 55% `GC_mark_from`
  and 21% `memset`; at 256,000 it took 0.138 s against node's 0.046, and
  takes 0.035 against node's 0.049, flag gone.
- **D776 · `Json`'s string with an escape is decoded by a `c` row**
  (`geng_core_json_unescape`, core's `src/Ext/geng_core_json.c`): two passes
  over the bytes, one string made, where the Geng scan appended a slice and a
  piece at every escape. Where the scan would fail the row answers
  `notFound` and the scan runs to say why. `accept/json-unescape-row` holds
  29 strings (every escape, both halves of a pair alone, each failure) on
  every target; stock Gren diverges on D209's lone surrogates and D217's
  messages, recorded. `decode-string` at 4,096,000: 0.144 s and 90 MB, then
  0.060 s and 80 MB, against node's 0.042 and 33.
- **D777 · Whether a JSON object's keys repeat is a `c` row with a hash
  set** (`repeatsKey`, `geng_core_json_repeats_key`), and the runtime reads
  a short decimal by one division. The profile of `json-field` was 56%
  `dedupe`, building a `Dict` of every key (the 32-bit bloom fills past about
  8 keys), and 10% `strtod`. The row is open addressing over the keys'
  indices, nothing allocated from the collector; the body the row replaces is
  what JavaScript and the BEAM compile. The decimal path takes at most 15
  digits, a `-` and one point and no exponent, an integer below 2^53 divided
  by a power of ten up to 10^15, both exact, so the one division is
  correctly rounded (Clinger's fast path); fuzzed against `strtod` over 20
  million strings, 13.3 million taken by the path and every answer the same
  bits, signed zeros included. `json-field` at 1,024,000: 51.0 s, then 18.4
  with the row, then 11.8 with the decimal path, against node's 27 to 34. It
  is quadratic on both targets, the probe reading a wide object field by
  field. `string-numbers`' `toFloat` did not move (0.461 s, then 0.486), its
  cost being the check before the parse.
- **D778 · A string's count of characters is kept in `geng_bytes.pad`**:
  0 until something counts it, the count plus one after, written relaxed
  since a literal is shared by a library's threads. A slice of a string
  counted to be all ASCII knows its own count, an append of two counted
  strings the sum, and an offset into an all-ASCII string is its index. So
  `slice` and its family cost O(1) on ASCII text after its first count, as V8's
  one-byte strings make them on node. At their largest sizes before:

  | loop (ASCII) | size | native before | native after | node |
  |---|---|---|---|---|
  | `dropFirst-loop` | 1,024,000 | 74.98 s | 0.024 s | 0.041 s |
  | `slice-loop` | 1,024,000 | 74.41 s | 0.019 s | 0.079 s |
  | `startsWith-loop` | 1,024,000 | 14.72 s | 0.012 s | 0.015 s |
  | `takeFirst-loop` | 256,000 | 11.56 s | 0.025 s | 0.082 s |
  | `firstIndexOf-loop` | 4,096,000 | 58.49 s | 0.012 s | 0.021 s |

  All five are linear, and the scaling gate's five expected native flags
  for them (D750) are gone from `harness/scaling/expected.tsv`.
- **D779 · The 128 one-byte strings are one static table**
  (`geng_one_ascii`), which `slice` of one ASCII character and
  `fromCodepoints` of one answer, as V8 shares its single-character strings.
  `graphemes` at 4,096,000: ASCII 287 → 75 MB (node 107), emoji 228 → 100
  (node 126), combining 198 → 140 (node 114), its clusters being two code
  points each. `bytes_slice` still makes a view, a bytes transient being
  written in place.
- **`String.repeat` no longer doubles its chunk past the last bit of the
  count**, where it made a string twice the result's length that nothing
  read; on every target. `make` at 4,096,000: CJK 38 → 28 MB, Greek 26 →
  16, combining 23 → 12 and unflagged; `decode-string`, whose input it
  builds, 80 → 61 MB.

### CL18.2 · Explained

- **`int-div` was noise**: best of seven, native 50 ms net against node's
  52.
- **The index loops on text that is not ASCII are quadratic on both
  targets.** Each step's view is a new string nobody has counted, so `slice`
  counts it again, natively by reading UTF-8 and on node by scanning UTF-16
  for surrogates, which V8 skips only below U+0100. Native's constant is 1.0
  to 1.6 times node's on CJK and combining text, and ahead on emoji, where
  node times out first. `String`'s comments send a walk along a string to
  `popFirst`, O(1) on both; a vectorized count would shrink the constant and
  not the shape, so nothing is built.
- **A string costs 48 bytes before its text**: `geng_bytes`' 40 (length,
  count, data, buffer, block) and the 8-byte header, against V8's 16 to 20 for
  a flat or sliced string. Every flag that is many strings is this:
  `array-builder-hint` at `ELEM=string` (943–1,011 MB against node's 545–797
  at 16,384,000), `equality` `array-string` (503 against 362), `lines` and
  `split` (17–41 against 17–33), `graphemes` on combining text, and
  `SplitCount` in `bench/native-languages`, 8.2 ms a round against node's
  7.4 (`--runs 5`), whose profile is 26% `forward`, the promotion of each
  piece's view, and 14% Boehm's marking, against 6% for the search. A
  smaller string is a layout change through the runtime, its views, its
  buffers and the embedding ABI, and is left to M7 as a note.
- **Text that is not ASCII is larger in UTF-8 than in V8's UTF-16**: three
  bytes a CJK character against two, and V8 holds `repeat`'s appends as a
  rope. `make` on CJK text is 28 MB against 9, and every CJK row that makes
  its text first (`contains`, `count`, `foldl`, `popFirst-loop`, `trim`)
  carries it.
- **`decode-string`'s memory is its input's**: 20 MB built by `repeat` and
  two appends, each a copy natively and a rope on node, for a 12 MB answer;
  61 MB against node's 33. Its time, 0.060 s against 0.042 in the quieter
  run, is the same copies.
- **A large array copy costs more natively even unpinned** (the register's
  item from `m3-remset.md` §RS7): a copy over a chunk is allocated old, so it
  is scanned whole at the next minor, dead or not, and Boehm grows its heap to
  about 100 MB before its first collections. After D768, 0.62 s against 0.22
  at 16,000 and 116 MB against 100 at 64,000, `canary/remembered-pinned`
  showing both; young large objects (§RS7's option H) would take the dead
  copies' scan away. Left registered with that design.
- **Native's number rows** (`warts.md` §9.4): within 0.9 to 4.2 times
  glibc's libm, and 4 to 9 times faster than node on every `Math` row;
  `String.fromFloat`, `fromInt`, `toFloat` and `toInt` are 2.1 to 2.7 times
  faster than node. None is a native-slower point.

### CL18.3 · What is left flagged, at the last runs

`core-loops` `bytes-flatten` at 256,000 (0.078 against 0.076, under the load)
and `string-scan` `split` on ASCII at 4,096,000 (0.096 against 0.070, not
flagged before and under the load) are within noise; the memory rows above;
the non-ASCII loops. Nothing else in `library` flags native against node.

### CL18.4 · Gates

The thirteen pass, run beside each other under another session's load:
`run`'s 3,432 case-runs with 55 recorded diverges, the new case's stock-Gren
run among them; `optimize`'s 615 with 4; suites 38 of 38; embed 135 of 142
with 7 skipped. What moved, and why:

- **`core-golden`**: 21 items, every line a renumbered `$q` name, a
  `bindings` count two to four higher where `Json` is linked (the two new
  rows' bindings), or the hashes of `core.String` and `core.Json.Value`;
  `json-unescape-row`'s goldens are new.
- **`beam`**: `dialyzer` finds 11 dead clauses where 10 were recorded. The
  11th is a third `Array.geng:223`, the catch-all D449's kind leaves, reached
  by `repeatsKey`'s body folding the keys into a `Dict String {}`; recorded
  in `harness/beam.py`.
- **`scaling`**: D750's five native ASCII loop flags are not raised, and
  their rows are out of `expected.tsv` (92 → 87), the five series judged
  from 256,000 as linear. `make` and `count` on ASCII natively are not
  judged (`-` in `sizes.tsv`): with the text's count known their counted work
  is under an instruction a character, most of it `memcpy`, whose
  instructions do not grow with its bytes (glibc moves a large copy with
  `rep movsb`), and they stepped ×5.5 to ×7.5 a ×4 in either `repeat`.
  `toArray` on CJK text on the BEAM is judged from 64,000: at 16,000 it
  flagged in two runs of three with the old `repeat` as well, and one run's
  count there was below the empty run's. The new `math-fns` probe's 33 series
  are sized.

## CL19 · The re-measures, 2026-10-19

§CL6's ninth item: §CL3.3's last paragraph named three measurements taken
before the fixes that might have moved them. Each was run again at compiler
`23fb3a6e`, this repository's `bb6d0d0d`, on an idle machine
(`bench/sweep/results/2026-10-19-cl6-remeasure.tsv`,
`2026-10-19-cl6-ifchain-native.tsv`,
`bench/scaling/results/2026-10-19-cl6-compile.tsv`). Two are ticked. The third
is worse than it was recorded: `if-chain` cannot be built natively at 16,000.

### CL19.1 · The native formatter's slopes: linear

§SW38.3 recorded `custom-type` at slope 1.41 and `when` `nested` at 1.54 to
64,000, before D733–D735 and D741. Both are linear now, and native is four to
five times ahead of node:

| series | size | §SW38 native | now native | now node |
|---|---|---|---|---|
| `custom-type` | 16,000 | 1.73 s, 376 MB | 1.09 s, 364 MB | 4.63 s, 814 MB |
| `custom-type` | 64,000 | 12.27 s, 1,089 MB | 4.42 s, 1,348 MB | 19.07 s, 1,409 MB |
| `when` `nested` | 16,000 | 2.28 s, 370 MB | 1.53 s, 247 MB | 6.78 s, 849 MB |
| `when` `nested` | 64,000 | 19.26 s, 1,534 MB | 6.34 s, 1,521 MB | 31.41 s, 2,008 MB |

Both step ×4.1 in time. The sweep raises two memory flags. One is `growth-rss`
on `when` `nested` natively, slope 1.34, because 16,000 now takes 247 MB where
it took 370 and 64,000 takes the same as before. The other is
`native-larger` on `custom-type` at 64,000, 1,337 MB net against node's
1,337 MB, a few hundred kilobytes apart. Both are Boehm's heap growing in
steps, and neither is a slope in the work.

### CL19.2 · The front end's memory: linear, and about as recorded

§SW41.8 recorded `custom-type` at 64,000 as 3.5 GB in the front end and 2.4
GB in the passes, and `derive-types` at 16,000 as 2.6 GB, before D743–D749.
Now, as peak RSS:

| series | size | front | passes |
|---|---|---|---|
| `custom-type` | 16,000 | 4.51 s, 903 MB | 3.96 s, 609 MB |
| `custom-type` | 64,000 | 17.21 s, 3,206 MB | 14.32 s, 2,260 MB |
| `derive-types` | 4,000 | 4.76 s, 773 MB | 3.79 s, 552 MB |
| `derive-types` | 16,000 | 19.11 s, 3,010 MB | 13.66 s, 1,591 MB |

Every step is ×2.9 to ×3.9. D743–D749 moved `custom-type` little: 3.2 GB
against §SW41.5's 3.4 in the front end, 2.26 against 2.3 in the passes.
§SW41.8's 2.6 GB for `derive-types` does not name its stage. The front end
now takes 3.0 GB and the passes 1.6. Linear, and re-recorded here.

### CL19.3 · A native build on `if-chain` and `nesting` `lambda`: two causes

§SG6 found the Haskell binary's bytes in a native `geng make` stepping ×9.2
on `if-chain` from 1,000, and ×7.5 then ×11.9 on `nesting` `lambda` from 16,
while the front end and the passes stepped under ×6. Measured again they
step ×8.3, and ×7.05 then ×11.94. The binary is not the larger part of
it. Each phase of a native build of `if-chain`, net of the size-2 build:

| size | whole | binary | clang | Geng backend | `program.c` |
|---|---|---|---|---|---|
| 1,000 | 0.89 s | 0.11 s | 0.62 s | 0.16 s | 6.9 MB |
| 4,000 | 10.93 s | 1.32 s | 8.26 s | 1.35 s | 99.3 MB |
| 16,000 | fails after 34.9 s | | | `RangeError: Invalid string length` | |

**The C's local names are the path from the function's root** (`Low`'s
`ctx.path`, one character a step). An `else if` is a `Bool` case in the
`False` branch of the one before it, so the n-th test's scrutinee is
`geng_w_` and about 2n characters (`121212…`). D652 took out the nesting and
the indentation, and the names were left. The file's lines grow ×3.6, and
names of 100 characters or more are 6.0 of its 6.9 MB at 1,000 and 96.2 of
99.3 MB at 4,000. clang's time and the backend's follow the bytes. At 16,000
the file passes node's longest string, and the build fails in
`String.append`. That is the compiler refusing a program it accepts on
JavaScript, a 16,000-branch `if`. `nesting` `lambda`'s C, with `inline`
off, steps ×1.5 and then ×4.7 at depths of 16, 64 and 256, which is the same
shape, though its names were not counted.

**The binary's growth is the `inline` pass.** The native target runs two
passes the sweep's `passes` stage, built for JavaScript, does not: `mono`
and `inline` (`Core.Pass.defaults`). With `GENG_CORE_PASSES` the native list less
`inline`, `if-chain`'s bytes above size 2 step ×4.1 (0.151 to 0.616 GB). With
it they step ×8.3 (0.259 to 2.146). On `nesting` `lambda`, `inline` adds
2.112, 2.134 and 2.408 GB at 16, 64 and 256, against a flat 1.52 to 1.59
without it. Part of it is `thinned`. At every case it takes `Refs.freeLocals`
of each branch's body and then compares the thinned branches with the old
ones whole (`alts' /= alts`), and both are the subtree's size at every level
of a chain. Thinning only a pattern that binds a name, and comparing patterns,
took `if-chain` at 4,000 from 4.26 to 2.80 GB and the step from ×8.3 to
×6.6. The rest was not located. The experiment was taken back out, and
nothing is changed. *(The ×6.6 was wrong: its size-2 build was the first after
the binary was rebuilt, which also builds the packages the binary caches, and
read 2.19 GB where it reads 2.11. Measured again, the guard alone makes the
step ×4.06, §CL20.)*

Both stay registered, with the cause found. Neither was §CL3's list, so how
to fix them waits on Gilbert. The names want a short counter per function
in place of the path. That is the larger change, since `Low`'s paths are
also how two lowered copies stay apart. The pass wants its per-level walks
cached or guarded.

## CL20 · Deep nesting built linearly natively, D780, 2026-10-19

Gilbert's answer to §CL19.3: fix both. **D780**: a path deeper than 32
characters names its locals by a hash, and the `inline` pass stops walking a
whole subtree at every level of a nest. The scaling gate now builds every
`source` probe natively, which it did not. Its first runs found three more
super-linear costs in a native build, fixed here too: `mono`'s and `inline`'s
walks of whole types (§CL20.4), and `Low`'s check of a `when`'s labels
(§CL20.5). Measured on the `-O2` binary on an idle
machine. The `if-chain` and `nesting` builds are §CL19's projects; every size
is a build from nothing.

### CL20.1 · Names: the path's hash past 32 characters

`Low` keeps a `Path` in place of the path's text (`Geng.C.Low.Path`). Its
`text` is the path spelled as it always was while that is at most 32
characters, so an ordinary program's C is the same byte for byte. Two 32-bit
lanes take each step's code, an index or a negative tag, through murmur3's
finalizer and Wellons's `lowbias32`, and a longer path is spelled `H` and their
16 hex digits. `H` is in no path's text. A step costs the same at any depth, so
the C of a node n deep no longer carries n characters in each of its names.

Two paths hash alike about once in 2⁶⁴ pairs, and the program's C makes that
an error rather than a wrong program. Two such names in one scope are a
redefinition. Two in sibling scopes are two variables. One shadowing the other
is the one silent case, and `Print` now writes
`#pragma GCC diagnostic error "-Wshadow"` after the program's includes, so
clang and gcc refuse it. The pragma is in the program's C only, since `geng.c`
and a package's own C are compiled with the same flags. Before the change, the
accept corpus built natively with the pragma and nothing in it shadowed:
179 pass, 1 recorded diverge, 25 skips. A test file that shadows a local fails
under both compilers.

The C of `if-chain` at 1,000 is the same as before line for line, apart from
the names past the limit, which are `H…`.

| `if-chain` | before | D780 |
|---|---|---|
| `program.c` at 1,000 | 6.93 MB | 1.04 MB |
| `program.c` at 4,000 | 99.3 MB | 3.73 MB |
| at 16,000 | fails in the backend, `RangeError: Invalid string length` | builds, gcc 17.1 s in all; answers 128,040,000 |

### CL20.2 · The `inline` pass: two whole-subtree walks a level

- **`thinned`**, which drops the names a branch does not read from its
  pattern, took `Refs.freeLocals` of every branch's body at every case and
  compared the thinned branches with the old ones whole. It now leaves a
  pattern that binds no name, which an `if`'s `True` and `False` do not, and
  compares patterns only.
- **A lambda applied in place** was opened by `bindAll`, which renames every
  binder of its body and substitutes the arguments throughout, and then its
  whole body was simplified again. In a nest of them that is both walks at
  every level. The parameters are now bound by `let`s around the body as it
  stands when three things hold. The body is at least 64 nodes (`openLimit`,
  counted no further than that). No argument is atomic, a constructor, a lambda
  or a value known itself: `bindAll` would substitute those, and a rule could
  fold them. And every parameter's name is bound exactly once in the
  definition when the pass starts on it (`boundOnce`, one walk), and is not a
  name the pass's own `fresh` makes. The body is already simplified, and the
  names it keeps then shadow nothing.
- The last condition came from the gates. Without it, `record-witness-deep`
  failed on `geng-hs-mono` with `Cannot read properties of undefined (reading
  'inner')`. Specialization copies a witness's method with its names, one copy
  a level, and a copy opened inside another bound `$el = access .inner $el`
  under the outer `$el`. A first version also let a variable through as an
  argument, which bound `$n15 = $n14` where `bindAll` substitutes. It moved
  `array-transient`'s Core and `core.Maybe`'s hashes. With both conditions,
  core-golden passes unchanged: the Core of the corpus and its packages is what
  it was.

The Haskell binary's bytes in a native `make`, above the size-2 build:

| series | sizes | before | D780 |
|---|---|---|---|
| `if-chain` | 1,000 → 4,000 | ×8.3 | ×4.06 (0.169 to 0.685 GB) |
| `nesting` `lambda` | 16 → 64 → 256, above 16 | +0.022, +0.27 GB (×12) | +0.0083, +0.042 GB (×5.1, for 48 and 240 levels) |

`nesting` `lambda`'s C steps ×3.9 from 64 to 256, and its names stay short.

### CL20.3 · What is left of a deep `if` chain natively: two hosts

At 16,000, `if-chain` builds natively with gcc in 17.1 s, and with clang it
passes the sweep's 120 s limit. Neither remaining cost is the C's size or a
Geng pass:

- **clang 21 is quadratic on a long chain of `if`s.** On a plain C function of
  `if (k == i) return …;` lines it takes 0.15, 1.42 and 23.2 s at 1,000, 4,000
  and 16,000, where gcc takes 0.04, 0.07 and 0.46. On Geng's C at 4,000, clang
  takes 7.67 s at `-O2`, 7.55 at `-O1` and 0.38 at `-O0`, and gcc 0.60 at
  `-O2`. `-ftime-report` puts 6.4 of the 7.3 s in `InstCombinePass`. This is
  LLVM's, and LLVM's tracker was not searched.
- **node collects the backend's deep stack at every minor collection.** The
  backend's worker spends 0.20, 0.50 and 3.33 s collecting at 1,000, 4,000 and
  16,000, and 1.12, 1.45 and 2.64 s on everything else, which is linear. The
  lowering recurses once a level, and every scavenge scans the whole stack,
  the shape `m3-scaling.md` §SG10.3 found in native's minor collections. That
  is the likely cause, not a measured one. A 256 MB young generation for the worker
  takes the build at 16,000 from 17.5 to 15.0 s. It is not taken: the saving
  is the constant, and the shape stays.

### CL20.4 · Types walked whole: `mono`'s `closeT`, `inline`'s `refine`

The scaling gate's new native stage (§CL20.5) found `nesting` `record` and
`array` quadratic in the binary's bytes, ×14.7 and ×14.4 from 1,024 to 4,096 deep.
`record` went from 0.68 to 10.0 GB above the size-2 build. Leaving one pass
out located it. Without `inline` it stays quadratic. Without `mono` it is
×4.2.

`mono` gives every node its type under the copy's substitution, with what is
still free made `{}` (`fixT`, D493). `closeT` rebuilt the whole type to do it
even when nothing in it is free. Since D743 a type is interned, so a rebuild
looks up every level of it again: a node k from the bottom of a nest n deep
cost about n − k. `closeT` and `substT` now answer a type that `typeIsClosed`
says has no variable as it is, which is what rebuilding it interned anyway.
`Specialize`'s substitution already did this.

| native `make`, binary's bytes above size 2 | 1,024 | 4,096 | step |
|---|---|---|---|
| `nesting` `record`, before | 0.68 GB | 10.0 GB | ×14.7 |
| `nesting` `record`, D780 | 0.076 GB | 0.318 GB | ×4.2 |
| `nesting` `array`, before | 0.27 GB | 3.91 GB | ×14.4 |
| `nesting` `array`, D780 | 0.046 GB | 0.191 GB | ×4.2 |

JavaScript builds have no `mono`, so the `passes` stage could not see this.
§CL3.3 never covered a native build of these probes, and §CL19 measured only
`if-chain` and `lambda` natively.

The same stage found `type-depth` steep natively, its bytes +0.24, +1.79 and
+20.6 GB at 256, 1,024 and 4,096 (×7.4, ×11.5) where the JavaScript passes
grow ×4.1. `mono` makes `==` at `Maybe` n deep into n copies, one at each
depth, and leaving `inline` out took the step to ×5.3. `refine`, which
`bindAll` and `freshen` give a binder's and a variable's type, walked both
types whole even when they were the same type. It now answers an interned
type equal to the other, by id, as it is: `refine a a` was `a` on every
path of the walk. `type-depth` is +0.74 and +3.89 GB at 1,024 and 4,096,
×5.3, what the build without `inline` steps.

Both changes leave every type as it was, and core-golden passes unchanged.

### CL20.5 · The scaling gate builds natively

`m3-scaling.md` §SG10's gate counted a `source` probe's front end, its
JavaScript passes and the formatter. A native build's own passes and its
backend were counted nowhere, which is how §CL19.3's two defects reached
§CL6 unflagged. `harness/scaling.py` now builds every `source` probe natively
too. Each point is a `geng make` from nothing, through a C compiler that only
makes empty files, so clang's own growth (§CL20.3) is not counted. The build
gives two counts, each with its own sizes in `sizes.tsv`:

- **`native-bin`**: the Haskell binary's bytes, which hold the native passes.
  A project's size-2 build repeats to 0.01% and is about 2.07 GB, nearly all
  of it the packages. A series is judged where its smallest point is 0.25%
  above that.
- **`native-make`**: the whole build's instructions, the backend's lowering
  among them. These vary by about 1.7% from run to run, so the floor is 5%.

`front` and `passes` keep their 1% floor of bytes. `choose` reads all three
floors from one table. A `measure` of the `source` family
(`.harness-work`, not kept) chose 35 series for `native-bin` and 26 for
`native-make`. The `nesting` series are judged on `native-bin` only, at 64
for `lambda` and 256 for `record` and `array`, since their instructions do
not clear 5% below the sizes the front end can build.

What the first runs found, besides §CL20.4:

- **`when` on `Int` and `String`**: the instructions step ×6.55 and ×12.41
  from 4,000, and 64,000 branches take 18.1 s. 84% of the backend's time was
  `Low`'s check that an arm's label is not an earlier arm's, an `Array.any`
  over every arm so far. A label of an `Int`, a `Char` or a `String` is now
  looked up in a set by a key. A float's label still takes the scan, since
  `==` on floats is not its spelling's. 64,000 branches now take 4.8 s,
  and the C is the same size.
- **`records` `update`** is quadratic in the backend, and at 4,000 fields
  out of node's heap. **`strings` `multiline`** is linear to 1,024,000 lines
  and out of heap at 4,096,000. **clang** crashes on `nesting` `record` 768
  deep, on one C expression that deep. All three are registered and left.
  The first two have no three sizes that build, so they are not judged.

### CL20.6 · Gates

Twelve of the thirteen pass beside each other: `run`'s 3,432 case-runs with 55
recorded diverges, `optimize`'s 615 with 4, suites 38 of 38, embed 135 of 142
with 7 skipped, `native`'s 11 programs under clang, gcc and UBSan with the
`-Wshadow` pragma in each. `core-golden` does not move: neither the `inline`
guards nor `closeT`'s and `refine`'s shortcuts change a pass's output.
`scaling` judges 978 series and 1,507 counts, the native stages among them,
with 0 failures and the same 87 expected flags: `when` on `Int` and `String`
is no longer flagged, and nothing new is.

`beam` failed on one row, `interop/otp-state-machine`'s "press 4 while open
… answered after the lock closed", which read `false`, and passed alone. The
row assumes press 4 reaches the machine within 100 ms of `status` reading
`open`, when the open state's timeout locks it again; under load the door was
already locked, and the press was answered at once. D780 changes no BEAM code.
It is the 2026-10-09 kind, a time where an event is wanted, on a row that
fix left; registered.

## CL21 · A record's struct name, D781, 2026-10-19

The first of §CL20.5's leftovers: a native build of `records` `update`, one
update of every field of an n-field record, was quadratic, and out of the
backend's heap at 4,000 fields. The cause was not the update itself.

### CL21.1 · What it was

`Low.recordName` names a record's struct by spelling every field and its
shape, `geng_r_f0_I4__f1_I4__…`, about 9 KB at 1,000 fields. Every field
read casts to that struct, so the name was written once a read: `program.c`
was 9.48 MB at 1,000 fields, nearly all of it the name. A read also pays
O(n) before it is printed: `Low` rebuilds the record's layout from its type
(`recordLayout`, a shape a field) and `Print` spells the name from the
layout. A profile at 4,000 put most of the backend's 17.5 s on that
spelling and its garbage. The same cost reaches an ordinary program: a
30-field record read in 10,000 places wrote its 250-character name 10,000
times.

### CL21.2 · What was done (option A)

Gilbert chose the cheap fix, **D781**:

- **The struct's name** is its spelling while that is at most 64 characters,
  and past that `H` and the spelling's 64-bit hash, through the two lanes a
  path is hashed with (§CL20.1). `H` is in no spelling.
- **A clash is refused.** Two layouts whose spellings hash alike would share
  one struct. `Print` keeps the layout each name was given, and a name given
  a second, different layout becomes an `#error` naming it. With the hash
  forced to a constant, two 8-field records of different fields stop clang at
  `#error "two record layouts hash to the struct name geng_r_H0000000000000000"`.
- **A record literal and an update in place** find each field's value in a
  `Dict` by name, where each layout field searched the given fields.

| `update`, native build | before | D781 |
|---|---|---|
| `program.c` at 1,000 fields | 9.48 MB | 0.49 MB |
| `program.c` at 4,000 fields | out of heap | 1.28 MB |
| build at 4,000, stub C compiler | out of heap after 23 s | 18.9 s |
| instructions above size 2, 250 / 1,000 / 4,000 | 1.7 / 13.2 billion / — | 3.4 / 18.1 / 259.8 billion |

The real build at 1,000 fields, clang included, takes 6.7 s.

### CL21.3 · What is left (option B, registered)

The work is still quadratic, ×5.4 then ×14.4 a step: each read still
rebuilds the layout and the spelling, O(n) a read. Making a read O(1) needs a
record type to carry an identity that `Low` can key a table of layouts by.
The wire sends each type once in a type table, but the decoder resolves the
indices into shared values and keeps no key. Registered with these numbers.

The scaling gate judges `update`'s `native-bin` from 250, linear. Its
`native-make` stays unjudged: the steps are 5.58 and 14.34, the first under
the bound of 6 by less than the instructions vary run to run against a
28.6-billion baseline, so judging it would flag on some runs and not others.
The size whose first step would clear the bound takes longer than the cap.
`pattern` is linear natively, 0.37, 1.9 and 8.6 billion above size 2 at
250, 1,000 and 4,000. It is unjudged because at 16,000 its one line passes
65,535 columns, which is registered (`m3-sweep.md` §SW45.3).

### CL21.4 · Gates

The thirteen pass beside each other: `run`'s 3,432 case-runs with 55
recorded diverges, `optimize`'s 615 with 4, suites 38 of 38, embed 135 of
142 with 7 skipped, `native`'s 11 programs. `core-golden` does not move,
since the change is the backend's. `scaling` judges 1,508 counts, one more
than §CL20.6's, the new one `update`'s `native-bin`, with the same 87
expected flags and no failure. Nothing outside `Low` and `Print` spells a
record's struct name, the embedding's header included.

## CL22 · A long string literal's heap, D782, 2026-10-19

The second of §CL20.5's leftovers: a native build of `strings` `multiline`,
one literal of n lines, built to 1,024,000 lines and stopped at 4,096,000 on
the backend worker's heap limit. That is a 52 MB literal, and node gives the
worker 4,144 MB.

### CL22.1 · What it was

A heap reading after a forced collection at each step of the worker
(an instrumented copy of the bundle, not kept) put it in one place:

| live heap, 4,096,000 lines | before |
|---|---|
| the stage read | 18 MB |
| linked | 70 MB |
| lowered | 71 MB |
| `Print.utf8`, its bytes collected | 562 MB |
| the C printed, before `lineDirectives` | 1,755 MB |
| after `lineDirectives` | 131 MB |

The C, 64.5 MB of text, held 1.7 GB while it was a rope. `String.join` is
a Geng fold of `primAppend` in the fork (§SW12.3, D206–D211), and on
JavaScript that makes a cons cell of 32 bytes for every piece until
something reads the string. `utf8` joins one piece a byte, 52 million of
them. `lineDirectives`' `split` flattens it, and the heap falls back. Before
that, `utf8` held an array of the literal's bytes and a second of their
pieces, 8 bytes a byte each, which is why its own reading is 491 MB above
the one before it.

The smallest `--max-old-space-size` that builds the program, found by
halving, was 610 MB at 1,024,000 lines and 4,114 MB at 4,096,000, ×6.7 for
×4 of literal. `escapes` at 4,096,000 needs 406 MB: its literal is 4 MB
decoded, so it has a tenth of the pieces.

### CL22.2 · What was done

**D782**, in two places:

- **`String.join` on JavaScript** is an extern of `core`'s `Ext/String.js`,
  as `split` is (D484), and the Geng body stays for the other targets and
  `geng-hs-bodies`. A piece under 64 characters joins a run that
  `Array.join` writes flat, at most 4,096 to a run, and a longer piece goes
  onto the rope as it is. A short piece is copied once and a long one never,
  so every pattern stays linear, `join "" [ acc, piece ]` in a loop among
  them, which is what made stock's `strs.join(sep)` quadratic (§SW12.3). The
  rope gets one cell for each long piece or run. `String`'s Costs section
  now says what a rope costs to hold, and `join`'s says what it does by
  target.
- **`Print.utf8`** pushes one piece a character onto a builder and counts
  the bytes in a second fold, where it built an array of the bytes and
  mapped it to a second array of pieces.

The C is byte for byte what it was for `multiline`, `escapes` and `long` at
1,000 and 1,024,000.

| `multiline`, native build, stub C compiler | before | D782 |
|---|---|---|
| heap needed at 1,024,000 | 610 MB | 191 MB |
| heap needed at 4,096,000 | 4,114 MB | 735 MB |
| build at 4,096,000, node's default heap | out of heap after 24.5 s | 14.5 s |
| peak resident at 4,096,000 | 3.34 GB (heap raised) | 2.10 GB |

With clang the 4,096,000-line build takes 19.1 s and the program prints
4096001, one more than the lines, each holding one `e`.

The `join` half reaches every Geng program built for JavaScript, the
backends and the node formatter among them.

On node, the sweep's `library/string-build` (net of the empty program, three
runs each, the outputs alike):

| at 4,096,000 | before | D782 |
|---|---|---|
| `join`, one call of 4,096,000 pieces | 0.380 s, 224 MB | 0.224 s, 96 MB |
| `join-fold-pieces`, `[ acc, piece ]` in a fold | 0.509 s, 206 MB | 0.541 s, 207 MB |

### CL22.3 · What it moves

`Inline` never inlines a body that names an extern (it is how the pass keeps
out of a call a backend reads by name), and the pass runs before any backend.
So a function that calls `join` is no longer inlined, on any target, as one
that calls `split` already was. `core-golden` moved for that and nothing
else: each of the 158 links gains `String.join` among its externs with the
bindings its body reached gone, 44 modules after the passes and 202
monomorphized keep a call to a small function that calls `join` where they
had its body, and the three dependency hashes move with `core`. Re-recorded.
`fmt` reads the same goldens, and `beam`'s check of its linker against the
compiler's link did too; both pass on the new ones.

### CL22.4 · Gates

Ten of the thirteen passed beside each other: `run`'s 3,432 case-runs with
55 recorded diverges, `optimize`'s 615 with 4, suites 38 of 38, embed 135 of
142 with 7 skipped, `native`'s 11 programs, and `scaling` 1,508 counts with
the same 87 expected flags. `core-golden`, `fmt` and `beam` failed on the
stale goldens, as above, and `beam` also on its known row "a source sent to
a process on this node, which drops it, is freed" (`{2,0}` for `{1,0}`,
`m3-sweep.md` §SW39.1). With the goldens re-recorded, the three pass.

## CL23 · A record nested past clang's parser, D783, 2026-10-19

The third of §CL20.5's leftovers: `nesting` `record` builds natively at 512
deep and at 768 clang 21 stops with `stack nearly exhausted` and signal 11.
gcc builds it, and so does JavaScript.

### CL23.1 · What it was

`Print.value` writes a node that is a value as one C expression with its
children inside it, and only a call in an argument list is taken into a
temporary first (D506). A record literal is a call of its maker on its fields
and a field read is a cast and a `->`, so `x =` a record 768 deep printed one
line of 16,176 characters, `geng_new_…(geng_new_…(…))`, and its read
`x.a.a…a` one of 22,314, `((struct …*) ((struct …*) …)->f_a)->f_a`. The read
is the line clang dies on.

Measured on one-function C files of each shape alone, `-O2`:

| C expression | clang 21 builds up to | fails from | gcc at 16,384 |
|---|---|---|---|
| field reads, `((struct P *) e)->f_a` | 592 | 600 | 6.1 s |
| calls in arguments, `mk(mk(…))` | 1,472 | 1,480 | 3.9 s |

A chain of `+` is not one of these: `operators` at 4,096 builds with clang.

### CL23.2 · What was done

**D783**: `Low` ends with a pass, `shallow`, over every function and CAF
body, the lifted lambdas among them. Bottom-up and once over the tree, it
counts how deep `Print.value` writes each node: a value one level more than
its deepest child, a child D506 takes into a temporary one, and a statement
one, since it is written into a temporary too (`ownTemp` is `Print.callId`,
and the two have to agree). Where a child of a value reaches `depthLimit`, 64
levels, a tenth of the read chain's limit, the child is bound to a
temporary as a `let` is, and the node reads it; so every C expression is at
most 64 levels deep, however deep the Geng is. Each earlier sibling that
could print anything before itself is bound first, in order, so a call in
one still runs before a call in the next (D506). The temporary is named
`geng_d_` and the child's path in the pass, spelled as every other name
`Low` gives (D780), so nothing is counted.

| `nesting` `record`, native build with clang | before | D783 |
|---|---|---|
| 768 deep | clang crashes | 5.2 s, prints 2 |
| 4,096 deep | clang crashes | 8.0 s, prints 2 |
| `program.c` at 768 | 178,658 bytes, a line of 22,314 | 186,042 bytes, at most 1,896 |

At 16,384 the parser refuses the record (`UNFINISHED RECORD`), before
anything native runs; the probe's sizes stop at 4,096.

The corpus's C is byte for byte what it was: every `geng-c` accept case's
`program.c`, 180 of them, saved before and after through a `GENG_CC` that
copies it. No program the corpus has reaches 64 levels.

`corpus/accept/deep-record` holds it on every target: a record 1,000 deep, a
level's depth beside the next level at each, read at the top, the middle and
the bottom. With `depthLimit` set past the record it fails on `geng-c`, and
with 64 it passes on all twelve targets. Its source is generated by:

```python
n = 1000
expr = "1"
for k in range(n - 1, -1, -1):
    expr = f"{{ a = {expr}, b = {k} }}"
# results: x.b, x.a….b at 500 and 999, and x.a….a (1,000) + 1
```

The node formatter cannot format the case: it overflows node's stack on a
record 500 deep, with one field or two, and formats 250. That is open-items'
"a recursion node's stack cannot hold" (§SW30.2 item 12), so the case is the
first entry `harness/fmt-known.txt` has held since 2026-09-07, and the `fmt`
gate says STALE when the formatter takes it. A read 1,000 long formats.

### CL23.3 · Gates

All thirteen beside each other: `run`'s 3,444 case-runs with the same 55
diverges, `optimize`'s 618 with 4, suites 38 of 38, embed 136 of 143 with 7
skipped, `native`'s 11 programs, `cache` 192, `proto` 31, `resolve` 10,
`wire`, `beam`, and `scaling` 1,508 counts with the same 87 expected flags
and none failing. `core-golden` and `fmt` failed on the new case alone, one
for its missing goldens and one on the formatter's stack; with its goldens
recorded and the case listed in `fmt-known.txt`, both pass. `wire`'s
reports gain the case's nodes.

## CL24 · A long tail cut into functions, D784, 2026-10-19

The fourth of §CL20.5's leftovers, §CL20.3's first host: clang 21 takes
`if-chain` at 16,000 past the sweep's 120 s, where gcc takes 17.1 s.

### CL24.1 · What it was

Two of LLVM's costs, both quadratic in a function's tail, and neither in
the C's size:

- **InstCombine over branches on one value.** `computeKnownBitsFromContext`
  and `foldICmpWithDominatingICmp` look, for each compare, at the compares
  that dominate it on the same value, and in a chain of n tests on `k` that
  is every earlier one. `-ftime-report` put 6.4 of 7.3 s there at 4,000
  (§CL20.3).
- **SimplifyCFG's one return block.** Every `return` meets in one block, and
  `TryToSimplifyUncondBranchFromEmptyBlock` walks its predecessors for each
  of the n returns it folds. It is LLVM issue #90419, open, where the
  maintainers' advice is smaller functions.

Neither of the C ways round that §CL20.3 named is one. Measured on plain C,
one function `int pick(int k)` of n tests, `-O2`, clang 21:

| C shape | 4,000 | 16,000 | 64,000 |
|---|---|---|---|
| `if (k == i) return …;` chain | 1.6–1.8 s | 25–33 s | |
| `switch` of n `case`s | 0.7–0.8 s | 13–15.6 s | |
| a binary search tree of tests | 1.41 s | 28.1 s | |
| the chain, an empty `asm` barrier every 64 | 0.31 s | 3.82 s | 56.7 s |
| the chain cut into `noinline` functions of 64, each calling the next | 0.16 s | 0.65 s | 2.72 s |
| the same, functions of 256 | 0.23 s | 0.92 s | 3.86 s |

A switch halves the constant and keeps the shape; a barrier ends the
InstCombine cost and not the return block's; only smaller functions end
both. gcc is linear on all of them (the barrier chain at 64,000, 7.09 s).

### CL24.2 · What was done

**D784**: `Low` ends with a second pass, `splitFuns`, before D783's, over
every function and every lambda it lifts, CAFs' among them. It walks a
function's tail bottom-up, counting the returns under each tail position,
the arms of a `when`, the branches of an `if` and a join's body and rest.
Where a position's count passes `returnLimit`, 128, its largest children are
moved one at a time into functions of their own until it fits. Each is named
for its function and its path, `top__o<path>`, as a lifted lambda is with
`__l`; takes as parameters the locals it reads, sorted by name, and the
captured variables it reads, as `geng_c_<name>`; and is called where it was,
`return top__o…(…);`. Its body keeps the Geng location of the place it came
from, so its `#line`s are the ones it had. An `else if` chain of n is then
n / 64 functions, each calling the next: `if-chain` at 16,000 is 254.

A child is moved only when it jumps to no join outside itself and bounces
nowhere, since neither crosses a C function; one that does is counted and
left. The members of a trampolined group are not walked, their tail
positions being bounces. A `when` on a scalar or a `String` of more
than `returnLimit` arms is first written as switches of `armChunk`, 64,
arms, each holding the next in its default, so that it can be cut the same
way; a scrutinee that is not a variable is bound once, outside the first.
Each node is visited once and each moved child walked once more for what it
reads, so the pass is linear in the function.

What it costs at run time is a tail call per 64 links, not measured. No
`noinline` and no `asm`: a helper is an ordinary function.

| native build, clang | before, clang on `program.c` | D784 | D784, whole build |
|---|---|---|---|
| `if-chain` 1,000 | 1.99 s | 1.48 s | 5.1 s |
| `if-chain` 4,000 | 9.54 s | 1.85 s | 6.4 s |
| `if-chain` 16,000 | 137.4 s | 3.42 s | 13.9 s |
| `if-chain` 64,000 | not built | 9.90 s | 81.2 s |
| `when` on `Int`, 4,000 | 2.08 s | 1.45 s | 5.07 s |
| `when` on `Int`, 16,000 | 14.3 s | 1.71 s | 5.90 s |
| `when` on `Int`, 64,000 | 252.3 s | 2.85 s | 8.99 s |
| `when` on `String`, 4,000 | 2.74 s | 1.94 s | 5.60 s |
| `when` on `String`, 16,000 | clang crashes | 3.70 s | 7.90 s |
| `when` on `String`, 64,000 | clang crashes | 11.2 s | 17.7 s |

"Before" is the same fork with `returnLimit` set past every probe. A
`when` on a `String` is printed as one `else if` chain, each `else` nesting
the next, and at 16,000 arms clang's parser says `stack nearly exhausted`
and dies with signal 11, D783's failure on statements; written as switches
of 64 and cut, no chain is longer than 64. An `Int` `when` is a C `switch`,
which never nested.

The rest of a whole build is the backend and the front end, and at
`if-chain` 64,000 most of it is §CL20.3's second host, node's collections
over the backend's deep stack, still registered. Each program prints what
it printed: `if-chain` 502500, 8010000, 128040000 and 2048160000.

Of the 180 `geng-c` accept cases' `program.c`, saved before and after as in
§CL23.2, two change: `derive-ord-many-ctors`, whose derived `compare` gains
one helper, and `deep-else-if-chain`, whose `pick` is 57 helpers, its C
without `#line`s 625,094 bytes to 630,666. A first build gave the helpers no
Geng location and took that case's `#line`s from 18,723 to 3,165; each
helper's body is now wrapped in the location of the place it was cut from,
and the case has 18,837.

`corpus/accept/long-tail-split` holds it on every target: `when`s of 300
arms on an `Int`, on a `String` and on `k * 2`, each written as five
switches and cut, and `else if` chains of 200 in a `let` lambda reading a
captured variable and in a lambda a top-level value holds, each three
helpers, the captured one's reading it through 200 uses of `geng_c_`
parameters. It passes on all twelve targets. `k * 2` is not where the `geng_on_`
binding is reached: Core had bound it to a variable already, and no program
the corpus has reaches that path. The module's header, `results` and
`sumOver` are written by hand, and the rest is generated by:

```python
def when(name, sig, on, arms):
    out = [f"{name} : {sig}", f"{name} {on[0]} =", f"    when {on[1]} is"]
    for label, value in arms:
        out += [f"        {label} ->", f"            {value}", ""]
    return out + ["        _ ->", "            -1", "", ""]

def chain(indent, test, body, rest):
    p = " " * indent
    out = []
    for i in range(200):
        out += [p + ("if" if i == 0 else "else if") + f" {test(i)} then",
                p + "    " + body(i), ""]
    return out + [p + "else", p + "    " + rest]

lines = when("onInt", "Int -> Int", ("k", "k"), [(k, k * 7 % 1009) for k in range(300)])
lines += when("onString", "String -> Int", ("s", "s"), [(f'"s{k}"', k * 11 % 1013) for k in range(300)])
lines += when("onTwice", "Int -> Int", ("k", "k * 2"), [(2 * k, k + 1) for k in range(300)])
lines += ["captured : Int -> Int", "captured offset =", "    let", "        pick k ="]
lines += chain(12, lambda i: f"k == {i}", lambda i: "offset" if i == 0 else f"offset + {3 * i}", "-1")
lines += ["    in", "    sumOver 210 pick", "", "", "held : Array Int", "held =", "    Array.map", "        (\\k ->"]
lines += chain(12, lambda i: f"k == {i}", lambda i: str(5 * i + 5), "0")
lines += ["        )", "        (Array.range 0 209)"]
```

### CL24.3 · What it leaves

Only a tail is cut. A `when` or an `if` chain whose value is used where it
stands, an argument or a `let`'s value, ends in a jump to the code after it,
and is left whole: `wh-string` at 16,000 with its `when` given to a lambda,
`(\v -> v * 2 + k2 v) <| when k is …`, crashes clang's parser as it did
before, and an `Int` `when` there keeps the switch's quadratic constant.
Writing it as switches of 64 in place is not enough on its own, since each
holds the next in its `else` and 64,000 arms would nest 1,000 blocks, past
clang's default bracket depth of 256. Registered.

### CL24.4 · Gates

All thirteen beside each other: `run`'s 3,456 case-runs with the same 55
diverges, `optimize`'s 621 with 4, suites 38 of 38, embed 137 of 144 with 7
skipped, `native`'s 11 programs, `core-golden` 193 with the new case's
goldens recorded, `cache` 193, `proto` 31, `resolve` 10, `wire`, and
`scaling` 1,508 counts with the same 87 expected flags and none failing.
`fmt` failed on `Low.geng` itself, a lambda the formatter lays out on
lines of its own, and passed once it was formatted. `beam` failed on
"a source sent to a process on this node, which drops it, is freed", the
timing row of §CL22.4, and passed alone with `fmt`. `wire`'s reports gain
the case's nodes.

## CL25 · node's collections over the backend's deep stack, D785, 2026-10-19

The fifth of §CL20.5's leftovers, §CL20.3's second host: the C backend's
worker collects for longer than it works on a deep program. This section
measures it and decides to leave it registered; nothing is changed. Measured
on node v22.23.2, the fork at `2e45b52d`, this repository at `53b20414`,
every build a native `geng make` of the sweep's `if-chain` with the scaling
gate's stub C compiler, under an 8 GB cap.

### CL25.1 · What it costs

After D784, with node's `--trace-gc`, split by isolate:

| `if-chain` | worker's scavenges | worker's scavenging | whole build |
|---|---|---|---|
| 1,000 | 203 | 0.17 s | 2.4 s |
| 4,000 | 268 | 0.52 s | 3.4 s |
| 16,000 | 511 | 4.04 s | 9.5 s |
| 64,000 | 1,606 | 44.4 s | 60.8 s |

The main thread's collections are under 0.15 s at every size, and the
worker's mark-compacts 0.60 s at 64,000. Each scavenge grows dearer as the
program grows, 0.84 ms at 1,000 and 27.6 ms at 64,000, while what it frees
stays about the same.

### CL25.2 · The cause: the stack, measured

`--trace-gc-nvp` at 16,000 puts 3.08 s of the worker's 3.76 s of scavenge
pause in `scavenge.roots`, where V8 scans the stack, and 0.46 s in
`scavenge.parallel`, the copying. §CL20.3 called the stack the likely cause;
a worker of plain JavaScript, started with the backend's 1,024 MB stack, that
recurses d deep and then allocates 40 million small objects at the bottom,
measures it:

| depth | 2,022 scavenges' roots |
|---|---|
| 10 | 0.06 s |
| 16,000 | 1.77 s |
| 64,000 | 6.83 s |
| 256,000 | 26.9 s |

About 55 ns a frame a scavenge, linear in the depth, whatever is allocated.
A recursion d deep that allocates in proportion to d is d² on node, the shape
`m3-scaling.md` §SG10.3 named for the native runtime's minor collections. It is
any Geng program's on node, not the backend's alone; the backend is the one
the sweep reaches.

### CL25.3 · Where it is: reading the stage, not lowering

A `--cpu-prof` of the worker at 16,000, each `(garbage collector)` sample
given to the backend function sampled just before it:

| running when the scavenge began | scavenging | running |
|---|---|---|
| `Protobuf.Decode`, `Protobuf.Wire` | 2.42 s | 1.00 s |
| `Geng.Core.Wire`, `Link`, `Geng.C.Low`, `Print` | 1.60 s | 1.59 s |

The register said a lowering that did not recurse a level would end it; the
larger part is the decoder reading the stage the front end wrote, in C10's
canonical mode. It recurses `readValue` into `diagnoseFields` once a message,
and an `else if` is three messages, an `Expr` holding an `ECase` holding an
`Alt`, allocating for every field it reads at that depth. The BEAM backend
reads the stage the same way and was not measured.

### CL25.4 · What would end it, and what would only shrink it

Only work kept off the JavaScript stack ends the shape. A continuation on
the heap is promoted once and not scanned again, where the stack is scanned
whole at every scavenge. That is every pass from the decoder to `Print`
written as continuations run by a trampoline: the decoder, a user-facing
library, slower at every ordinary decode for it, and `Low` and `Print`'s
9,000 lines. Ending only the decoder's share leaves the other 40%.

A larger young generation makes the scavenges fewer and leaves the shape
(peak RSS, three runs each):

| | 10 lines | `if-chain` 16,000 | 64,000 |
|---|---|---|---|
| as it is | 2.2 s, 296 MB | 9.5 s, 660 MB | 60.8 s |
| the worker's `maxYoungGenerationSizeMb` 48 | 2.3 s, 297 MB | 9.3 s, 655 MB | |
| the same, 192 | 2.2 s, 393 MB | 6.9 s, 800 MB | |
| the same, 768 | 2.2 s, 393 MB | 6.7 s, 1,210 MB | |
| `--max-semi-space-size=256`, the whole process | 2.3 s, ~400 MB | 7.4 s, 1,240 MB | 22.4 s, scavenging 5.0 s |

Every size that helps costs every native build about 100 MB, a program of 10
lines among them. Giving the worker the larger young generation only when the
stage is large would spare a small build, but the stage's bytes say nothing of
how deep it nests.

### CL25.5 · Decided

**D785**: neither is taken, and the item stays registered with this section's
measurement. At 1,000 deep the whole cost is 0.17 s; a flat 100 MB on every build for programs 16,000 deep
and more is the wrong trade, and does not change the shape. What would change
it is heap-held continuations through the backend, which waits for a program
that needs it.

## CL26 · `geng fmt` on D645's worker, D786, 2026-10-19

The last of §CL20.5's leftovers to be taken up, and the half of §SW30.2 item 12
that §SW33.2 left: on node's default stack, `geng fmt` overflowed on a record
500 deep (§CL23), on `let`s one after another and on nesting about 1,000 deep.
`gren-format-lib` recurses once for each level of the source, so the formatter
is the backends' case again, and the leaning §SW33.2 wrote down is what was
built. Measured on node v22, the fork at `2e45b52d` with this change, under a
6 GB cap.

### CL26.1 · What changed

**D786: `geng fmt` finds its files on the main thread and reads, formats,
checks and writes them on a worker with D645's 1 GiB stack.** `Terminal.Format`
sends the worker one request, `--check` and every file's path, and the worker
(`Terminal.Format.serve`, dispatched from `Main.serveBackend` as `"target":
"fmt"`) runs the same `formatOne` fold the command always ran, stopping at the
first file that fails. It answers the tally, or that failure as its kind, its
path and what was said, from which the main thread rebuilds the `Error` and
the report is the one it was. Finding the files stays where it was because it
writes to standard output (a skipped symbolic link); nothing the worker does
writes there.

`BackendWorker.call` now takes the name of what ran, so a worker that ends
without an answer is `THE FORMATTER STOPPED` here and `THE BACKEND STOPPED` for
a build. Checked with a bundle edited to recurse forever in `serve`: node's
`RangeError` on standard error, then that report, and status 1. `--check`'s
exit status, a parse failure's report and a missing path's are as they were.

Not done: trying the main thread first and the worker only on an overflow. It
would save the worker's start on every run, about 90 ms, and needs a
`RangeError` caught in the middle of Geng code. Under a second does not buy a
second path.

### CL26.2 · What it costs and what it reaches

A one-file `geng fmt --check` of a 20-line module: 0.19 s and 104 MB before,
0.29 s and 152 MB after, three runs each; a worker that loads the bundle and
answers at once is 90 ms of it.

Every source probe of the sweep at 1,000, 4,096 and 16,384, `geng fmt --check`
on the generated project, the bundle before and after (time limit 180 s):

| probe | before | after: 1,000 / 4,096 / 16,384 |
|---|---|---|
| `nesting` `parens` | overflow from 1,000 | 0.36 / 0.70 / 2.98 s |
| `nesting` `lambda` | overflow from 1,000 | 0.86 / 3.10 / 22.69 s |
| `nesting` `record` | overflow from 1,000 | 0.54 / 1.51 / 10.24 s |
| `nesting` `array` | overflow from 1,000 | 0.38 / 0.81 / 3.98 s |
| `let` `sequence` | overflow from 1,000 | 0.76 / 3.92 / 61.96 s |
| `type-depth` | overflow from 1,000 | 0.61 / 1.84 / 10.88 s |
| `comments` `nested` | overflow from 1,000 | 0.26 / 0.31 / 0.46 s |
| `arity` `annotated` | overflow from 4,096 | 0.44 / 0.86 / 2.78 s |

`corpus/accept/deep-record`, 1,000 deep, formats in 0.71 s. Every other probe
and series passed before and passes after, each run about 0.1 s slower, except
`modules` `chain` and `star` at 16,384, 21.2 and 21.1 s before and 10.8 after,
not looked into; `module-mesh` passes the limit at 4,096 before and after.

What the overflow hid: four of the shapes it stopped grow faster than the
source. `let` `sequence` steps ×5.2 and ×15.8, `nesting` `lambda` ×3.6 and
×7.3, `nesting` `record` and `type-depth` about ×3 and ×6. Those are the
library's own costs and are registered (open-items, M3, "The formatter has a
cubic").

### CL26.3 · Gates

`corpus/accept/deep-record` is out of `harness/fmt-known.txt`, which a comment
there records, and the `fmt` gate formats it.

All thirteen beside each other, 3,719 s: `run`'s 3,456 case-runs with the same
55 diverges, `optimize`'s 621 with 4, suites 38 of 38, embed 137 of 144 with 7
skipped, `native`'s 11 programs, `cache` and `core-golden` 193, `proto` 31,
`resolve` 10, `wire`, `beam`, and `scaling` 1,508 counts with the same 87
expected flags and none failing. `fmt` took 2,040 s of it, formatting 869
sources one `geng fmt` each, every one now paying the worker's start.

## CL27 · What the formatter's overflow hid: a survey, 2026-10-19

§CL26 let `geng fmt` take the shapes node's stack refused, and four of them
grow faster than the source: `let` `sequence`, `nesting` `lambda`, `nesting`
`record` and `type-depth`. This section finds out why, on both targets.
Nothing is changed. Measured on node v22, the fork at `759dd4fd`,
`gren-format-lib` at `8c2088c`, this repository at `8914df31`; node is `geng
fmt --check` (on §CL26's worker), native is `bench/native-fmt`'s clang driver
built fresh; every run under a 6 or 8 GB cap.

### CL27.1 · The four shapes on both targets

Seconds and peak resident memory; the driver formats one generated `Probe`:

| shape, n | native | node |
|---|---|---|
| `let` `sequence` 1,000 / 2,000 / 4,096 / 8,192 | 0.26, 0.89, 3.81, 18.58 s; 6.3 GB at 8,192 | 0.76, 1.40, 3.94, 15.18 s; 958 MB |
| `nesting` `lambda` 1,000 / 2,000 / 4,096 / 8,192 | 0.27, 0.76, 2.43, 7.68 s; 1.95 GB | 0.86, 1.46, 3.13, 7.74 s |
| `nesting` `record` 1,000 / 4,096 / 8,192 | 0.16, 1.49, 4.95 s | 0.54, 1.51, 3.61 s |
| `type-depth` 1,000 / 4,096 / 8,192 | 0.14, 1.33 s, **aborts** at 8,192 | 0.61, 1.87, 4.12 s |

So it is not node's alone, and natively one of them is a crash. There are
four causes.

### CL27.2 · A nested `let` restacks every line under it, both targets

The renderer has no `let` of its own: a `let`, its definitions, `in` and its
body are a flow, and the flow's box is `Box.stack1` of its children's boxes,
the body's among them. `stack1` concatenates its children's lines into one
array, so a `let` 8,192 deep copies the lines of every `let` inside it, n²/2
line copies. On node, `stack1`'s share of the profile is 0.17, 1.25 and 7.93 s
at 2,000, 4,096 and 8,192, of 1.33, 4.00 and 15.64, and the collector's 0.38,
1.34 and 4.95 is mostly the copies' garbage. Natively it is most of what is
left once §CL27.3 is taken out: 13.3 s at 8,192.

`stack1`'s own docs record the same quadratic fixed once already for a long
stack; this is it again in depth. `indent` and `prefix` map every line of the
box they are given, so a construct that indents its child at every level is
quadratic the same way. What would end both: a `Stack` whose lines are a tree,
concatenation and indentation as nodes, flattened once by `render`.

### CL27.3 · The AST comparison builds its context eagerly, quadratic natively

`Compiler.Ast.Compare` names where it is with a string, and every level adds to
it before it knows whether anything differs: `compareExpr (ctx ++ " lambda.body")`,
`(ctx ++ " call.fn")`, 90 sites. At depth k the string is about 40k bytes. On
node `++` makes a rope cell and costs nothing; natively it copies, and each copy
past 32 KB is allocated outside the nursery, which ends a minor cycle early
(D592), so each one also brings forward a scan of the whole deep stack.
`nesting` `lambda` natively: 2.26 GB of these large allocations at 4,096 and
9.31 GB at 8,192, ×4.1 a doubling.

Measured with the contexts stubbed out in a scratch build (every `ctx ++ x`
answering `ctx`; reverted):

| natively | before | stubbed |
|---|---|---|
| `let` `sequence` 8,192 | 17.12 s, 6.86 GB | 13.32 s, 622 MB |
| `nesting` `lambda` 4,096 / 8,192 | 2.40 s, 682 MB / 7.52 s, 1.82 GB | 1.76 s, 297 MB / 5.47 s, 611 MB |
| `nesting` `record` 8,192 | 4.95 s, 734 MB | 4.38 s, 653 MB |
| `type-depth` 4,096 | 1.34 s, 372 MB | 1.02 s, 195 MB |

What would end it: the context as a path built only when something differs, a
list of segments the error joins, so a level costs one cell.

### CL27.4 · The native runtime aborts when the nursery's chunks are scattered

`type-depth` at 8,192, and `nesting` `lambda` at 8,192 with
`GC_INITIAL_HEAP_SIZE=4G`, end with Boehm's `Unexpected mark stack overflow`
and SIGABRT. Under `gdb`: `GC_push_all` from `push_nursery`, from
`GC_mark_some`, a full collection that a copy's `GC_malloc_many` started inside
`minor_scan`. `push_nursery` gives Boehm one `GC_push_all` for each run of
chunks in use, and Boehm's `GC_push_all` aborts when its mark stack is full
rather than overflowing as marking does; its comment says to use it only "if
there is no possibility of mark stack overflow". A deep stack keeps chunks
pinned among free ones, so the runs are many. It is the native runtime's, not
the formatter's: any program deep enough to pin that many separate chunks can
reach it. The register does not have it.

What would end it: push the runs so that an overflow is the one marking already
handles, `GC_push_all_eager` or Boehm's other overflow-safe pushes, or one entry
per run on a stack of our own; to be checked against what a full collection
sees, since the free chunks between runs hold stale words.

### CL27.5 · The rest is the deep stack's collections, already registered

On node, the three one-line shapes spend most of their time collecting: 4.58
of 8.51 s for `nesting` `lambda` at 8,192, 1.73 of 3.71 for `record`, 2.33 of
4.13 for `type-depth`. That is D785's shape (§CL25), node scanning the worker's
whole stack at every scavenge, with the formatter as a second host. Natively,
once §CL27.3 is out, `minor_scan` is 70% of `nesting` `lambda` at 8,192, and
the instructions step ×2.6, ×2.4 and ×2.2 from 1,024 to 8,192 and ×5.2 to
16,384; minors 464 and 697, objects pinned 13.9 and 34.2 million at 4,096 and
8,192: every minor walks the objects the deep stack pins, D737's registered
saw.

### CL27.6 · Questions for Gilbert

1. **§CL27.4 first**: it is a crash. Leaning: an overflow-safe push in
   `push_nursery`, held by a `harness/native` case that scatters chunks.
2. **§CL27.3**: the comparison's context as a lazy path, in
   `gren-format-lib`'s `Compiler.Ast.Compare`, on `geng` and on `main`.
   Leaning: yes; it is small and every message stays the same.
3. **§CL27.2**: a `Box` of line trees, in `gren-format-lib`. Leaning: yes, on
   `geng`, held byte for byte by the library's differential fuzzing
   (`fuzzrun.py --diff-against`); larger than the other two.
4. §CL27.5 stays registered under D785 and D737.

## CL28 · A full collection behind a deep stack no longer aborts, D787, 2026-10-19

Gilbert's order from §CL27.6: the crash first (§CL27.4), then the comparison's
context on `gren-format-lib`'s `geng` and `main` (§CL27.3), then the line
copying (§CL27.2).

### CL28.1 · The cause, corrected

§CL27.4 put the abort on the number of runs of chunks `push_nursery` gives
Boehm. That is half of it. A runtime built with `push_nursery` printing what it
pushed counted 4 runs at most on `type-depth` at 4,096 and 31 on `nesting`
`lambda` at 8,192, far from the 4,096 entries Boehm's mark stack starts with.
What fills the stack is what Boehm pushes before `push_nursery`'s own ranges:
the runtime turns interior pointers off, so Boehm scans each thread's stack at
once (`GC_push_all_stack` falls to `GC_push_all_eager`), and pushes every
object with pointers it finds there. Behind a deep stack that overflows the
mark stack. That overflow is one marking recovers from: Boehm drops entries,
leaving room for about 440 (`GC_MARK_STACK_DISCARDS`), and rescans the heap
later. Then `push_nursery` gives each run to `GC_push_all`, which does not
recover: on a full mark stack it aborts with `Unexpected mark stack overflow`.
A scratch Boehm exposing the room left showed 437 of 8,192 and 440 of 4,096 at
`push_nursery` on the case below once it was deep enough; with 351 runs it
passed, and with more it aborted. So it takes both a stack holding thousands of
old objects with pointers and more runs than the room the overflow leaves.

### CL28.2 · The change

**D787: every range `push_nursery` gives Boehm, and a library's handles in
`geng_embed_push_roots`, goes through `geng_gc_push_range`**, a function in
`geng_gc.c`, Boehm's translation unit, since it reads the mark stack's bounds:
`GC_push_all` while the mark stack has more than an eighth of its initial
size free, and `GC_push_all_eager` when it has not, which scans the range at
once and pushes what it finds as marking does, overflow included. It is
`GC_push_all_stack`'s rule with interior pointers on. An eager scan of a
chunk takes interior pointers as a thread's stack does, so it can keep a little
more than the lazy one; it runs only when the mark stack is near full.

### CL28.3 · The case

`harness/native/deep-old-roots`, 20,002 frames under 4 KiB chunks (`cflags`):
each frame keeps an old array of pointers, 8 KB, whose elements are one old
array of `Int`s, so nothing young is pinned by it, and a young array the stack
pins, with more than a chunk of young garbage before the next frame's; at the
bottom, large arrays until Boehm collects in full. It aborts on the runtime
before D787 in 7.8 s and passes after under clang, gcc and UBSan. Getting
there: old arrays of `Int`s hold no pointers, which Boehm marks without
pushing, and passed; old arrays of young strings pinned the strings, and 65%
of the time went to `pinned`'s search for 1,000 slots of every array at every
minor (a cost of its own, not this one), past the 120 s limit.

The formatter: `type-depth` at 8,192 formats natively in 4.22 s, and `nesting`
`lambda` at 8,192 under `GC_INITIAL_HEAP_SIZE=4G` in 7.71 s, where both
aborted.

Gates: 13 of 13 in 3,745 s, `native` at 12 programs where it was 11, the new
case among them; no other gate moved.

## CL29 · The comparison's context is built only for an error, D788, 2026-10-20

- **D788 · `Compiler.Ast.Compare` names where it is with a path, joined only
  when something differs**, on `gren-format-lib`'s `geng` (a853794) and `main`
  (8ea510a) (§CL27.6 item 2). Gilbert: "fix geng fmt and also fix the main branch on
  gren-format-lib too".

### CL29.1 · The change

A context is `type Ctx = Root String | Within { parent : Ctx, part : String }`.
Every `ctx ++ " lambda.body"` is `within ctx " lambda.body"`, one cell a level;
every name a comparison starts from, `"module name"` or
`"function '" ++ name ++ "'"`, is a `Root`; and every `Err (ctx ++ ": …")` is
`Err (renderCtx ctx ++ ": …")`, which walks to the root pushing each part onto
a `Builder`, reverses it and joins it. `compareArray`'s name is a `Ctx` too, and
`compareBinops`' level contexts are `within ctx " binop.left"` and
`within ctx (" binop.left*" ++ String.fromInt level)`. The few parts still built
with `++`, `" let." ++ name ++ ".body"` and `" field '" ++ name ++ "'"`, join
names to a constant and do not grow with depth.

It was written as a script over the file, run on `geng`'s `Compare.geng` and on
`main`'s `Compare.gren`, which is older (no classes or instances, the same binop
loop); `main` has `Array.Builder` in stock core 7.4.2, so the code is the same.
Its comment on `main` says that a string append is a rope on JavaScript, so the
change there is for the two branches to stay alike rather than for a time.

### CL29.2 · Every message is the same

- A scratch program parses pairs of modules and prints `compareModules`' answer
  for each: every `.formatted` fixture with six random tokens changed one at a
  time (a string, a number, a name), and nested `let`s, records, lambdas, binop
  chains and types up to 500 deep with a difference at the bottom. Built against
  the library before and after, its output is byte for byte the same: on `geng`
  2,330 pairs, 1,162 of them errors; on `main` with stock Gren 0.6.6, 2,414
  pairs, 1,224 errors.
- `geng`: the library's 391 tests pass. `gen-random.py -n 20000
  --diff-against` the CLI built at 8c2088c finds no `layout-drift`; its 15
  `break-ignored` findings are the old formatter's, as §CM7.1's were, and their
  45 inputs, shrunk inputs and unbroken forms format the same under both CLIs
  with `--show`.
- `main`: the library's 415 tests pass and the `gren-format` CLI's 93 pass on
  it, and `gen-random.py -n 20000 --diff-against` the stock CLI built from
  `main` at 7a70183 finds all 20,000 modules clean.

### CL29.3 · What it saves

The native formatter (`bench/native-fmt`'s driver, clang, D787's runtime), best
of two, with the library before and after; the outputs are the same:

| natively | before | after |
|---|---|---|
| `let` `sequence` 8,192 | 16.92 s, 6.36 GB | 13.24 s, 638 MB |
| `nesting` `lambda` 4,096 | 2.43 s, 695 MB | 1.76 s, 296 MB |
| `nesting` `lambda` 8,192 | 7.47 s, 1.85 GB | 5.45 s, 619 MB |
| `nesting` `record` 8,192 | 4.95 s, 734 MB | 4.76 s, 676 MB |
| `type-depth` 4,096 | 1.37 s, 372 MB | 1.01 s, 195 MB |

The stub of §CL27.3 measured 13.32 s and 622 MB on `let` `sequence`, so the
contexts were the whole of it. What is left of `let` `sequence`'s time is
§CL27.2's restacking (D789, next).

Gates: 11 of 13 in 3,719 s, the other eleven as at D787. `beam` failed on
`geng_rt_rules`' two rows that fail under load, a `sys` call during a declared
sleep and a parent's shutdown answering `{ok,done}` (§SW45.3), and alone holds
all 111 three runs of three; `run` failed on `reject/escape-surrogate` on
`geng-hs` without its closing `Detected problems in 1 module.`, the two streams'
order under load (§CO10), and alone passes. Both are in the register, seen a
second time. The runtime and the compiler's error text are not what this
changes.

## CL30 · A nested `let` no longer restacks its lines, D789, 2026-10-20

- **D789 · `Box.Stack` keeps its first and last lines and a tree of the lines
  between, flattened once by `render`**, on `gren-format-lib`'s `geng`
  (104e9d1) (§CL27.6 item 3). Gilbert: "The line copying, fix it." On `main`
  too (769af79, §CL30.4): "Fix the gren-format-lib main branch Box performance
  problem as you did the geng branch".

### CL30.1 · The change

`Stack (Array Line)` is `Stack { first : Line, middle : Lines, last : Line,
height : Int }`, and `Lines` is `Run (Array Line) | Join (Array Lines)`.
`stack1` folds its children once: a `SingleLine` child's line, and a `Stack`
child's first line, join a run of the lines met one at a time; a `Stack`
child's `middle` goes under a new `Join` as it is, its last line held back until
the next child shows whether it goes between or last. Nothing is copied but the
runs, so a `let` k deep is one node a level where it was every line under it,
k²/2 line copies.

`first` and `last` are kept because the combinators work there: `addSuffixBox`
glues onto `last`, `endsOpen` reads it, and `prefix` and `indent` map `first`
apart from the rest (`mapLinesTree` keeps the tree's shape). `height` is kept in
the node, where it was the array's length. `render`, `toJson` and `destructure`
flatten through one `Builder`; `destructure`'s one caller,
`BoxOps.glueLeadingCommentPrefix`, does it once per comment glued to a
declaration, which is not the nesting shape, and is left. `stackPrime` is gone.
No module outside `Box` matches its constructors.

### CL30.2 · The output is the same

- The library's 391 tests pass, and `gen-random.py -n 20000 --diff-against`
  the CLI built at a853794 finds no `layout-drift`: 19,985 clean, and the 15
  `break-ignored` findings are the seeds §CL29.2's run found, the old
  formatter's.
- The deep shapes give the same bytes under both CLIs: `let` `sequence` at
  1,000, 2,000, 4,096 and 8,192, and `nesting` `lambda`, `record`, `parens`
  and `type-depth` at 4,096.

### CL30.3 · What it saves

`let` `sequence`, best of two, with the library before (a853794) and after; the
outputs are the same:

| | 2,000 | 4,096 | 8,192 |
|---|---|---|---|
| the CLI on node, before | 1.29 s, 258 MB | 3.84 s, 511 MB | 15.29 s, 930 MB |
| the CLI on node, after | 0.97 s, 193 MB | 1.79 s, 274 MB | 3.61 s, 366 MB |
| natively, before | 0.73 s, 175 MB | 2.78 s, 325 MB | 13.57 s, 604 MB |
| natively, after | 0.38 s, 143 MB | 1.08 s, 259 MB | 3.97 s, 576 MB |

The CLI is `gren-format --show` under node 22 with a 60,000 KB stack; natively
it is `bench/native-fmt`'s driver. On node it is now linear. Natively it still
grows faster than the source, and a profile at 8,192 finds no `Box` frame:
`minor_scan` is 62% of it and the collector's other parts most of the rest,
the nursery collections over the deep stack that §CL27.5 left registered under
D737. `nesting` `lambda`, `record`, `parens` and `type-depth` take the same time
as before; their cost was not in `stack1`.

`geng fmt --check`, best of two on node, takes 1.06, 1.92 and 3.56 s at 2,000,
4,096 and 8,192, where §CL27.2 measured 15.2 s at 8,192.

`indent` and `prefix` still map every line of the box they are given
(§CL27.2's second half); no shape measured here pays for it, and it stays as it
is.

Gates: 13 of 13 in 3,716 s, `fmt` formatting the corpus with the fork rebuilt
on the new `Box`.

### CL30.4 · On the library's `main`, 2026-10-20

`main`'s `Box.gren` at 8ea510a was `geng`'s `Box.geng` at a853794 byte for
byte, so D789's patch applies to it unchanged (769af79); it uses only
`Array.Builder`, which stock core 7.4.2 has.

- The library's 415 tests pass, and the `gren-format` CLI's 93 pass on it.
- `gen-random.py -n 20000 --diff-against` the stock CLI built from `main` at
  8ea510a finds all 20,000 modules clean.
- `let` `sequence` gives the same bytes under both CLIs at 2,000, 4,096 and
  8,192.

The stock CLI (`gren-format --show`, Gren 0.6.6, node 22 with a 60,000 KB
stack), best of two, before (8ea510a) and after:

| | 2,000 | 4,096 | 8,192 |
|---|---|---|---|
| before | 2.06 s, 283 MB | 4.88 s, 484 MB | 15.18 s, 950 MB |
| after | 1.81 s, 190 MB | 3.55 s, 276 MB | 7.37 s, 427 MB |

It is linear now, as on `geng`. The stock CLI takes about twice `geng`'s at
every size after the change, and more than `geng`'s before it too (2.06 s
where 1.29 at 2,000), so the difference is the stock build's, not `Box`'s;
it is not looked into here. At 16,384 both builds die with signal 11 in
6.8 s, node's 60,000 KB stack being more than the 8 MB the shell gives the
main thread, the depth D786 moved `geng fmt` onto a worker for; the stock CLI
has no worker.

## CL31 · The document pass, and the two orderings, D790, 2026-10-20

§CL3.5's last item and §CL6's tenth, which close M3.

### CL31.1 · What was rewritten

- **`state-of-geng.md`** is "Geng with M3 built", checked at `8cd4a7fe`, the
  fork at `759dd4fd` and `core` at `f7528d9`: §1's diagram, the FFI with
  `c` rows and what crosses them, the primitive table at 190 codes and no
  kernel file, the platform table's native column, the native sections of §3
  (with D649's nested type, which D9's premise did not cover), M3's pieces in
  build order, the numbers, the tooling and its fourteen gates, and §5.2's
  `os` program, which is now real: it was built natively and run, and gives
  65, a missing file's error with exit 1, and the usage line.
- **`warts.md`**: X1, X6, X7, X8, X16 and X18 say what native answered; §5.2
  is a record, "built; what it cost", as §5.1 is for the BEAM; §6 has a third
  pass of eleven rows.
- **`docs/user/native.md`**, the native release notes, gathers the register
  M7 item's native lines and this section's: a C compiler, Linux on x86-64,
  the 1 GiB stack and what it does not catch, Boehm, `String` indexes, the
  packages with no `c` row, the file calls that hold the thread, a library's
  old glibc. Three things no document had said were measured for it:
  - an executable from `devbox`'s clang names the Nix store's loader and
    glibc 2.42 (`file`, `ldd`), and one built with `GENG_CC=/usr/bin/gcc`
    (gcc 13) the system's, linking libc and libm alone;
  - `hello` is 313 KB at `-O2`, 4.6 MB resident, and `geng make` took 4.4 s;
  - its reservations, the 1 GiB stack and the nursery's 512 MiB, keep it from
    starting under `ulimit -v` below about 1.6 GB: 1,575,000 KB fails with
    `could not start the program's thread`, 1,600,000 runs, and 500,000
    fails earlier with `the nursery: no reservation`.
- Stale lines found on the way and fixed: `Task.parallel`'s doc comment
  named only JavaScript and the BEAM; `m3-native.md` §NA6 still said
  `fwrite`; the register's M7 item cited D779 for a `String`'s 48 bytes; and
  `classes.md` §2.1 and `DESIGN.md`'s D9 row said derivation's types cannot
  grow, which D649 found false for a nested type.

### CL31.2 · The two orderings: D790

An audit of every corpus case that uses `Task.concurrent`, `parallel`,
`race`, `map2` and its family or `Process.spawn`, 25 of them. All three
backends answer the same way: results by the position of their task, the
first failure to happen as the answer, children started in order and stepped
first in first out, and a `Console` write arriving whole (one `write(2)` loop
natively, one `stream.write` on node, one `io:put_chars` on the BEAM).
Natively `task_parallel` is `geng_task_concurrent` on the one program thread.
No case pins an order across `parallel`'s processes.

**D790 · What `core` promises about order is written where a programmer reads
it.** `Task.concurrent`: results in the order the tasks were given, whatever
order they finish in; the first failure to happen is the answer; the order the
tasks run in, and so of their effects, is not specified, and a task that needs
another's effect first waits for it. `map2` and `race` say the same of their
tasks. `Task.parallel`: tasks in different processes are ordered only by what
they wait for, and between two that wait for nothing of each other's `core`
orders no effect, not two writes, two readings of the clock or the ends of two
sleeps. `Console.write`: concurrent writes reach the output in an order not
specified, each whole. Promising whole writes is the one new guarantee; a
multi-threaded native runtime would pay a lock per descriptor for it. P7 is
amended to point at the doc comments, P9's `task-concurrent-order` is marked
never written, and §E18.3's "pins the order answers arrive in" says what
`task-combinators` pins: placement by position.

What the audit found against it:

- **`accept/log-lines`** held, in its `stderr-js`, the order two concurrent
  children's `Log` lines arrive in, on JavaScript and natively. That is the
  interleaving P7 and §N7.3 say no case may assert. Its two lines are now one
  child's, in sequence inside the `concurrent`, which still holds what D449
  asks: a concurrent child's lines carry the `withFields` around it. The
  expected output is unchanged.
- **`task-map2-settled`** (the first runs until it waits before the second's
  failure is acted on) and **`source-race-give-back`**'s third row (a sibling
  that fails at once beats a read answered from the queue) hold §E18.3's
  rules, which every backend keeps and no program is promised. Their comments
  say so now. So does the `sleep 0` fence six cases use: a zero timer fires
  after every queued process has run until it waits, which is §E18's on all
  three schedulers and not in any doc comment, deliberately.

### CL31.3 · §CL4's items ticked

In the register, with §CL4's evidence: the C kernel's three widths, the
sequential `race`, the scaling sweeps and the embedding ABI. The nursery in
front of Boehm was also still open, kept as D563 since 2026-10-02, and is
ticked. `when Array.get k items is Just (Just v)` was ticked with §CL10.

M3 has nothing left in its close-out. What stays registered is §CL5's list and
the items §CL9–§CL30 registered, and the native ones a user meets are in
`docs/user/native.md`. M4's survey is next (`open-items.md` "M4").

### CL31.4 · Gates

12 of 13 in 4,153 s. `core-golden` holds the three re-recorded `log-lines`
goldens and nothing else moved, and `wire`'s reports count the case's new
`Task.sequence`, a node or a few more of each kind; `run` holds 3,456 case-runs, 2,955 pass, 446
skip and 55 diverge, as before. `beam` failed on four of `geng_rt_rules`' 111
rows: the two registered as failing under load (§CL29), and two `sys` rows
beside the first of them, a `sys` call during a sleep made in place and during
a direct function's call, each answered while its task is waiting. Alone
`harness/beam.py` holds all 111 rows in 419 s. The register's item now names
all four. `core`'s doc comments and one corpus case's body are not what moves
the runtime.
