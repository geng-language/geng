# M3 · What `core` costs, and a scaling assertion: a survey (D750)

Status: **a survey, 2026-10-16. Nothing in `core` is changed; questions for
Gilbert in §CO8.** It is §SW41.7's fifth step: "an audit of `core` for
operations dearer than they look, with each function's cost in its
documentation (C7 promises none), and a scaling assertion for users in
`gren-unit-node`." D721 (`m3-pushlast.md` §PL21) made this step and the
scaling gate the way a user finds a quadratic: no compiler warning (D719), no
report on request. So the survey asks what each exposed function of `core`
costs on each target, which of those costs a reader would not expect, what
the documentation says now, and what a test could count to hold a user's own
function to a growth.

How it was done. `core`'s exposed modules were read down to the primitives on
each target (the JavaScript in the fork's `Generate/CoreJS/Prim.hs`, the C in
`packages/c-backend/runtime/geng_prim.h`, the Erlang in
`packages/beam-backend/runtime/geng_prim.erl`), split over four read-only
passes whose notes are summarized here; what is only read is said to be
read. What a reader would mistake was then measured: a new sweep probe,
`library/core-loops`, calls each suspect once a step of a loop, and two
existing probes, repaired (§CO2), do the same for `String`. Each was measured
by `./harness/scaling.py measure` on native, node and the BEAM, counting
user-space instructions above the empty program at sizes ×4 apart, the
scaling gate's count (D726); a call that costs O(n) makes its loop step ×16,
one that costs O(1) or O(log n) ×4 to ×5. The machine and toolchains are
§SG's: Linux 6.8.0, an AMD Ryzen 7 8845HS, clang 21 at `-O2`, node v22.22.3
and OTP 27, with the fork at `28554af6`, `core` at `b1a8cfc` and this
repository at `57dd0b92`. The results are `bench/cost/results/`
(`2026-10-16-core-loops.tsv`, `-strings.tsv`), and `bench/cost/steps.py`
prints the steps from them. As with the other surveys, these sections stay
as written when work lands below them.

## CO1 · What was found

- **Two sweep probes never measured what they name** (§CO2). `string-scan`
  and `string-graphemes` read their two variant values in the wrong order,
  so since §SW4 every series of both ran on ASCII text and did nothing. With
  the order put right, the five loop series of `string-scan` are quadratic
  on every target for most scripts (§CO4).
- **Twelve operations measured quadratic in a loop on at least one target**
  where reading the name suggests otherwise (§CO4): `Array.set`,
  `Array.remove 0` and `Array.insert 0`, `++` onto an accumulator on the
  BEAM, `Array.Builder.toArray`, `Dict.count`, `Set.diff` with the big set
  second, `String.slice`, `dropFirst` and `takeFirst`, `firstIndexOf` and
  `firstIndexOfFrom` from a moving offset, `startsWith` and `endsWith`,
  `Json.Decode.field`, `inspect` of a nested value, and `Bytes.flatten` onto
  an accumulator.
- **The documentation says almost nothing** (§CO5). Of the exposed functions
  read, eight doc comments state a cost, and `Array.pushLast`'s is wrong for
  the BEAM since D715. C7's published table in `core.md` is stale on three
  of its four rows. The module headers of `Dict` and `Set` file `count`, which
  is O(n), under operations they say are O(log n).
- **Costs differ by target in opposite directions** (§CO3): `Array.set` is
  O(n) on JavaScript and natively and O(log n) on the BEAM, while `acc ++
  chunk` is linear on JavaScript and natively and quadratic on the BEAM.
- **No target lets a program count its own work** (§CO6). Every target has
  `Time.now`, a wall clock in milliseconds, and nothing else: no monotonic
  clock, CPU time, instruction or reduction count, or bytes allocated is
  exposed to Geng code, though each runtime keeps or can read one.

## CO2 · Two probes that never measured

`bench/sweep/sweep.py`'s `series_args` hands a probe its variant values in
the sorted order of their keys, and `array-builder-hint` says so in a
comment. `string-scan` and `string-graphemes` have the keys `OP` and `TEXT`,
so `OP` comes first, and both read index 0 as the text and index 1 as the
operation. Every series therefore built ASCII text out of a chunk named
after the operation and fell to the probe's default, answering `-1`: the
sweep's results from 2026-10-06 (`results/2026-10-06-2a1bd6da08.tsv`) give
every one of `string-scan`'s 95 series the same output digest at each size,
and all nine of `string-graphemes`' theirs. The other five probes with two
keys read them in order.

What rested on them: §SW18's "`string-scan` and the other `json` series did
not move" (`m3-sweep.md`), §SG3.2's note that every one of `string-scan`'s
95 series steps 6.4–6.7 natively once, from 256,000, which was a program
that built a text and did nothing with it (`m3-scaling.md`), and the scaling
gate's rows for both probes since §SG10. Both
probes now read index 0 as the operation, with a comment saying why. The
sweep's interface stays as it is; a probe that took its values by name would
not have had this, and that is §CO8's question 6.

## CO3 · What reading `core` says

The exposed modules are `core`'s `geng.toml` `[modules.exposed]`;
`Array.Transient`, `Bytes.Transient`, `Json.Value`, `Unicode.Grapheme` and
`Unicode.Lookup` are not among them. What follows is read, not measured,
except where §CO4 measures it.

**`Array`.** JavaScript and native share a design since D703 and D709: an
array is flat or a view into a buffer with room at either end, an append
writes in place onto the version that ends at the buffer's end, a slice is a
view when it keeps a quarter of its buffer, and `arr_set`, `arr_insert` and
`arr_remove` copy the whole array (`Prim.hs`:1526-1583, 601-602;
`geng_prim.h`:619-697, 780-795). The BEAM's array is a tuple until it is 64
long and grown, sliced or set, and then a persistent 32-way tree (D715):
`get` is O(log₃₂ n) on a tree, `set` converts a long tuple once and is then
O(log₃₂ n), and an append of two tuples longer than 32 concatenates them
into a new tuple, which stays a tuple (`geng_prim.erl`:1236-1310). So:

| | JavaScript, native | BEAM |
|---|---|---|
| `get`, `first`, `last` | O(1) | O(1) on a tuple, O(log₃₂ n) on a tree |
| `set`, `update` | **O(n)** | O(n) once on a long tuple, then O(log₃₂ n) |
| `insert`, `remove` | **O(n)**, even at either end | O(n) on a tuple; on a tree O(log₃₂ n) at an end |
| `pushLast`, `pushFirst`, `popFirst`, `popLast` | amortized O(1) on the latest version; O(n) onto an older one | O(log₃₂ n) on a tree |
| `slice` and its family | a view, or a copy below a quarter | a copy below 64; a tree view or pops above |
| `++` | in place onto the latest version, else O(n+m) | **O(n+m) and still a tuple** for two tuples over 32; else the shorter pushed |
| `Builder.toArray` | O(1), and the next push copies | **O(n)** each time |
| traversals, `sort` | O(n), O(n log n) | times O(log₃₂ n) on a tree |

**`String`.** JavaScript's string is V8's, an offset a UTF-16 unit, and
`str_length` a regex scan that V8 answers at once on a one-byte string
(`m1b-str.md` §T15.3). Native's is UTF-8 with no cached length or index, and
`str_find` a naive loop, O(n·m) at worst (`geng_prim.h`:292-471). The BEAM's
is a binary, or a pair once grown at the front, with `str_find_last`
walking forward from offset 0 (`geng_prim.erl`:803-1090). On top of these,
`String.slice`, `takeFirst`, `takeLast`, `dropFirst` and `dropLast` count the
whole string at every call (`String.geng`:394, 469, 483) and walk from offset
0 to the code point on any non-ASCII text natively and on the BEAM, or any
astral text on JavaScript (419-435); `firstIndexOfFrom` does the same
(594, 610); `startsWith` searches the whole string for its prefix (527), and
`endsWith` searches backwards from the end, through all of it when it does
not match (543). `count` is O(n) everywhere but a one-byte string on
JavaScript. Ordering two strings on JavaScript runs a surrogate check over
both whole strings whenever they differ (`Prim.hs`:440-447), so a `Dict
String` with non-Latin-1 keys pays the keys' whole length at every
comparison there, against their common prefix natively and on the BEAM.

**`Dict` and `Set`** are Geng on every target, a tree with no stored size,
and cost the same everywhere but for D518's in-place loops on JavaScript and
native, a constant. `count` walks every node (`Dict.geng`:158-172). `union`
costs its first argument (documented, and `canary/set-union`'s), `diff` its
**second**, undocumented (948-950). `keepIf`, `partition`,
`mapAndKeepJust`, `Set.map` and `fromArray` rebuild by insertion, O(n log n),
though the input is in order. `==` builds both sides' keys and values as
arrays before it compares a length (1181-1183).

**The rest.** `Json.Decode.field` is a linear scan of the object's members
(`Json/Decode.geng`:398), and `Json.Encode.object` builds a `Dict` for an
object of more than eight members. Derived `Inspect` renders each
constructor's argument and then scans the whole rendering to decide on
parentheses (`Inspect.geng`:199, 208), so a value nested d deep costs d².
`Bytes.flatten` is the only way to append bytes, and copies everything each
time. `Task.sequence` halves and appends, O(n log n) copies. `Math`'s
transcendental functions are fdlibm in Geng, 5.8 times the host's `log` on
JavaScript and 24.8 on the BEAM (`m2-fdlibm.md`). `Int64`, `UInt64` and so
every `Time` value are BigInt on JavaScript, 2 to 30 times an `Int`
(`int64-migration.md`). `Random.weighted` and `uniform` scan their options at
every draw. Each of these is what it looks like to someone who has read the
code, and none says so.

Found on the way, and not costs: JavaScript decodes UTF-8 twice in
`Bytes.toString`, `toStringLossy` and `Decode.string`, once to validate
(`Prim.hs`:507-518); `Bytes.slice` and a decoded JSON string with no escapes
keep their whole parent alive, with no quarter rule as `Array`'s views have
(D705); `String.Parser.getOffset`'s documentation says the offset is in
UTF-16 units and it is a code-point index (`Parser.geng`:873-880,
`Advanced.geng`:108-121); `Bytes.Encode.encode`'s example calls two
functions that do not exist and `Bytes.Decode.loop`'s is Elm.

## CO4 · Measured

`library/core-loops`, steps of instructions above the empty program from
each size to the next, ×4 apart, at the probe's sizes from 1,000 until a
point takes 4 s. A loop of O(1) or O(log n) calls steps 4 to 5, one of O(n)
calls 16. Below about 16,000 node's and the BEAM's steps are still in their
start-up constant.

| `OP` | native | node | BEAM |
|---|---|---|---|
| `array-set`, `Array.set` at every index | 20.3 30.3 13.0 13.2 | 3.8 2.5 13.1 | 1.2 2.4 3.6 3.9 4.3 |
| `array-remove-front`, a queue drained by `remove 0` | 19.6 31.8 16.1 15.1 | 3.1 2.1 *3,136* | 2.7 7.9 17.3 14.6 |
| `array-insert-front`, built by `insert 0` | 18.7 31.6 15.9 14.2 | 2.7 3.0 8.0 | 2.4 8.8 17.3 14.8 |
| `array-append-chunk`, `acc ++ chunk` of 40 | 5.6 4.5 3.9 4.1 4.2 | 1.8 1.5 1.5 1.6 2.1 | 1.4 7.2 14.9 16.1 |
| `builder-toarray`, `toArray` after every push | 11.5 38.7 15.1 10.0 | 4.5 7.4 18.0 | 11.1 15.1 16.4 |
| `dict-count`, `Dict.count` after every `set` | 15.3 15.8 15.9 16.0 | 6.2 13.4 15.7 | 10.7 15.2 15.9 |
| `set-diff-small-big`, `Set.diff small big` | 9.4 12.6 14.8 15.6 | 2.0 2.7 9.0 14.8 | 1.9 5.4 12.5 15.3 |
| `string-endswith`, a miss, `n/100` times | 11.9 13.3 15.2 15.8 15.9 | 2.0 1.6 3.9 11.5 15.5 | 0.9 1.5 3.0 3.8 7.2 |
| `string-indexfrom`, every match from the last, Greek | 15.9 15.7 15.9 16.0 | 2.9 7.1 14.1 15.8 | 10.0 15.2 15.9 |
| `json-field`, each of k fields of a k-member object | 16.8 17.8 18.4 24.8 17.2 | 2.0 3.1 6.0 13.1 16.0 | 1.2 6.8 15.5 17.5 |
| `inspect-nested`, `Nest` n/100 deep | 6.6 12.3 14.3 18.5 17.0 | 2.6 1.9 3.8 9.3 | 0.7 3.5 11.6 18.8 16.3 |
| `bytes-flatten`, `flatten [ acc, piece ]` | 4.0 4.3 16.9 17.6 12.1 | 1.8 1.3 1.2 2.0 13.0 | 2.3 0.6 2.2 3.3 5.0 |

Every one reading said was O(n) a call is quadratic where it said, and
three things reading did not say:

- **`Array.remove 0` and `insert 0` are quadratic on the BEAM too.** Read,
  not traced at run time: on a tuple they are `erlang:delete_element` and
  `insert_element` over the whole tuple (`geng_prim.erl`:1293-1310), and an
  array that is only changed by them presumably never becomes a tree.
- **On node a copy past about 16,000 elements is far dearer per element.**
  `bench/cost/splice.js`, plain JavaScript on node 22: `toSpliced(0, 1)`,
  `toSpliced(0, 0, x)` and `slice(1)` n times take 0.07 s at 16,000 and
  8.7–9.1 s at 64,000, ×125 for ×4 in n. Geng's `remove 0` loop at 64,000
  takes 57.9 s, 6.5 times the plain loop, and its `insert 0` 8.5 s; why
  `remove` is the dearer is not looked into.
- **`json-field` at k fields is k² by design**: k reads of a k-member object.
  It shows what a decoder of a record from wide objects costs, which a
  `Dict` of members would make k log k.

The repaired `string-scan`, the same count, at its five scripts. The loop
series take one code point a step for the whole text:

| `OP` | native | node | BEAM |
|---|---|---|---|
| `slice-loop`, `dropFirst-loop`, `takeFirst-loop` | ×16, every script | ×16 on Greek, CJK, emoji, combining; linear on ASCII | ×16, every script |
| `firstIndexOf-loop` (a slice, then the search) | ×16, every script | ×16 but ASCII | ×16, every script |
| `startsWith-loop` | ×16, every script | ×16 but ASCII | ×16, every script |
| `popFirst-loop` | linear | linear | linear |
| `count`, `split`, `words`, `lines`, `replace`, `indices`, `toArray`, `reverse`, `toUpper`, `foldl`, `contains`, `trim` | linear | linear | linear |

So the string functions that take an index or a prefix cost the string's
length at every call on every target, ASCII included natively and on the
BEAM, and `popFirst` is the one way along a string that is linear
everywhere. *Since D778 (`m3-closeout.md` §CL18.1, 2026-10-18) native keeps
a string's count, and passes it to a slice of an all-ASCII string, so every
loop series natively is linear on ASCII, as on node; the other scripts are
as above, and `str_find` finds the first byte with `memchr`.* `string-graphemes`' nine series are linear on all three.

### CO4.1 · In the scaling gate

The probes are in the gate, so this survey lands with them. `choose` took
`core-loops`' and the repaired `string-scan`'s and `string-graphemes`' sizes
from these measurements, and the gate on them then raised 104 flags, every
one a series above: but a quadratic's first step from 1,000 is 6.5–8.4 on
node and the BEAM, the start-up constant still in it, so five more flagged
in one run and not the next. A row of `expected.tsv` has to flag in every
run, so each of the 111 quadratic series of the two probes is judged from
the smallest size whose two steps are both past 9 and whose largest point
took at most 12 s, and the 26 with no such size (most of them node's and
the BEAM's) are `-`, not judged. Two runs of the gate on the three probes
then raised the same 113 flags, now in `expected.tsv` as D750's with their
reasons, and the gate passes on them with 122 expected flags. They come off
as §CO7's fixes land. The linear series of the three probes, `popFirst`'s
and the twelve other `string-scan` operations among them, are judged as
before and pass. The whole gate, alone, passes: 947 series, 1,402 counts
judged and 54 not, its 122 expected flags, in 407 s. Nothing in the compiler
or `core` changed, so it is the one gate this survey moves.

## CO5 · What the documentation says now

Eight of the exposed functions read state a cost in their doc comment:
`Array.pushLast`, `Bytes.slice`, `Bytes.Decode.bytes`, `String.Parser.loop`
and `many`, `Result.sequenceMap`, and `Dict.union` and `Set.union`; `Bytes.get`, `Bytes.Encode.encode` and
`Array.Builder.empty`'s hint say something near one. `UInt64` points at
"Int64's cost", which `Int64` does not state.

- `Array.pushLast` says "on the BEAM every push copies the whole array,
  unless the compiler has rewritten the loop" (`Array.geng`:596-599). Since
  D715 a push there is O(log₃₂ n), and since D716 the BEAM runs no rewrite.
- C7's table (`core.md`) publishes `get` O(1), iteration O(n), `set`,
  `insert`, `remove`, `pushLast`, `pushFirst` O(n), and `slice` O(n), "on
  every backend". A slice is a view on all three, a push amortized O(1) on
  JavaScript and native and O(log₃₂ n) on the BEAM, and `get` O(log₃₂ n) on
  a BEAM tree. C7 also names `Array.set` in a loop "the one real gap" and
  asks for a transient `set`; D240 built it inside `core`, and it is not
  exposed: `Array.Builder` has no `set` or `get`.
- `Dict`'s and `Set`'s module headers say set, remove and query operations
  take O(log n), and list `count`, `findFirst`, `any` and `all` under Query.
- `docs/user/performance.md` tells a user to time a program at n and 4n and
  then use `node --cpu-prof`, and its rule for appending to a string is the
  only statement of that cost anywhere.

## CO6 · What a test could count

`gren-unit-node`'s test is a `Task String Expectation`, its runner's core
imports nothing of node (only `Program` does), and it times each test with
`Time.now`, the only clock any target exposes. Its suites run on node in
`harness/suites.py`; the BEAM's suites run on `gren-lang/test` and
`test-runner-beam` (D459). So an assertion in it is a function in Geng that
runs the user's function at sizes n, 4n, 16n and judges the steps, as the
gate does, and the question is what it reads.

| target | what the runtime keeps | steady? | exposed to Geng |
|---|---|---|---|
| native | bytes allocated, in the nursery's struct (`geng.c`:306-310), written at exit (D727) | to the byte (§SG3.1) | no |
| native | a monotonic clock (`geng_rt.c`:929) | time spreads 3.7% | no |
| node | `process.hrtime`, `process.cpuUsage()`, `v8.getHeapStatistics()` (no total allocated) | time 5.5% | no |
| BEAM | `erlang:statistics(reductions)`, `process_info(_, reductions)` | not measured | no |
| every target | `Time.now`, milliseconds | | yes |

Instructions, the gate's count, are read with `perf stat` from outside, and
no program reads its own without a system call the runtimes do not make.
Bytes allocated cannot see a quadratic that allocates nothing
(`canary/member-scan`, §SG4). Reductions on the BEAM are a count of work
the scheduler already keeps, steady if the gate's instruction counts there
(0.27%) are a guide, and not measured. A wall-clock assertion would take the
gate's sizes (each point about 0.5 s) and its bound (×6 a step, two steps)
and run where `Time.now`'s millisecond and §SG3.1's spread allow, which on
node is a 90th percentile of 6.4% and a worst of 150% in instructions.

## CO7 · The leanings

1. **Every exposed function says what it costs, in one sentence of its doc
   comment, by target where they differ.** "O(n): copies the array on
   JavaScript and natively; O(log n) on the BEAM." A function whose cost is
   one step or one pass over its argument says that too, so that a missing
   sentence is a gap and not a promise. Module headers state the
   representation the sentences rest on. C7's table is corrected to the
   same words, and `pushLast`'s, `Dict`'s and `Set`'s are fixed first.
2. **What can be made cheap without a change to the API is fixed, not
   documented**: `Dict.diff` and `Set.diff` filtered by membership in the
   second, costing the first; `startsWith` and `endsWith` comparing a slice
   of the length; `Array.remove` and `insert` at either end through the
   slice and append that `popFirst` and `pushFirst` already use; the BEAM's
   append of two long tuples building a tree; derived `Inspect` deciding on
   parentheses from the argument's shape, not its rendering; `Dict` and
   `Set` equality comparing sizes first. Each is a `core` change measured
   by `core-loops` and held by the gate.
3. **What cannot is documented, with the linear way named**: `Array.set` in
   a loop (the BEAM aside), `Dict.count`, `String.slice` and its family at
   a moving index, `firstIndexOfFrom`, `Builder.toArray` in a loop,
   `Bytes.flatten` onto an accumulator, `Json.Decode.field` on wide objects.
   `popFirst` and `String.toArray` for strings, `Array.Builder` for arrays,
   `Bytes.Encode.sequence` for bytes.
4. **`Array.Builder` gains `set` and `get`**, the transient C7 asked for and
   D240 built, so `Array.set` in a loop has the escape hatch C7 said the
   language lacks.
5. **The scaling assertion reads a counter `core` exposes per target**:
   reductions on the BEAM, bytes allocated and the monotonic clock natively,
   and on node the CPU time; it runs the user's function at three sizes and
   holds the steps to the gate's bounds. Its noise is measured before it is
   built, starting with the BEAM's reductions, which is the cheapest to
   find out. It lives in `gren-unit-node`, with the counter in `core`.
6. **`library/core-loops` stays in the sweep and the gate**, its quadratic
   series recorded in `expected.tsv` as known and registered, coming off
   one by one as items 2 and 4 land.

## CO8 · Questions for Gilbert

1. **A cost sentence on every exposed function**, by target where they
   differ, and C7's table corrected to match? (§CO7 item 1)
2. **Fix the six that need no API change** (§CO7 item 2), each its own
   measured change?
3. **`Array.Builder.set` and `get`** published? C7 asked for them, and
   renaming `Builder` was left for the package shape (D240).
4. **The scaling assertion's counter**: a new `core` primitive answering a
   work count per target, reductions on the BEAM, bytes allocated natively
   and CPU time on node, measured for noise before anything is built? Or
   `Time.now` alone, which needs nothing new and is the noisiest?
5. **Where the assertion lives**: `gren-unit-node`, which runs only on node
   today, or `gren-lang/test`, whose runners include the BEAM's?
6. **The sweep's variants by name**: should `series_args` pass `KEY=VALUE`
   so a probe cannot read them out of order again (§CO2), at the cost of
   touching all seven probes with two keys?

## CO9 · Gilbert's answers: D751–D756

Gilbert, 2026-10-16: "1 yes, 2 yes, 3 yes, 4 i don't know, you decide, 5
gren-lang/test, 6 yes".

- **D751 · Every exposed function of `core` states its cost** in one sentence
  of its doc comment, by target where they differ, and module headers the
  representation those sentences rest on; C7's table is corrected to the
  same words. It lands after D752 and D753, so that the sentences describe
  what the code then does.
- **D752 · The six that need no API change are fixed** (§CO7 item 2), each
  its own change measured by `core-loops` and taking its rows off
  `expected.tsv`: `Dict.diff` and `Set.diff`, `String.startsWith` and
  `endsWith`, `Array.remove` and `insert` at either end, the BEAM's append of
  two long tuples, derived `Inspect`'s parentheses, and `Dict` and `Set`
  equality.
- **D753 · `Array.Builder` publishes `set` and `get`**, C7's transient
  operations, which D240 built inside `core`.
- **D754 · The assertion reads a count `core` exposes per target**, decided
  here since Gilbert left it open: reductions on the BEAM, the process's CPU
  time natively (`clock_gettime(CLOCK_PROCESS_CPUTIME_ID)`) and on node
  (`process.cpuUsage()`). The milliseconds of `Time.now` cannot tell a
  quadratic from a linear function at sizes a test can afford, and bytes
  allocated cannot see one that allocates nothing (§SG4). Each count's noise
  is measured before the primitive is built, and a target whose count is no
  steadier than its wall clock takes the wall clock, written down as such.
- **D755 · The assertion lives in `gren-lang/test`**, whose runners include
  the BEAM's (`test-runner-beam`, D459), and not in `gren-unit-node`.
- **D756 · The sweep hands a probe its variants by name**, `KEY=VALUE`,
  and each probe with variants reads them by key, so a probe cannot read
  them out of order again (§CO2).

The order: D756, then D752's six one by one, D753, D751, and D754 with
D755 last, starting from the noise.

## CO10 · D756 and D752 built, 2026-10-16

**D756.** `sweep.py`'s `series_args` passes each variant as `KEY=VALUE`, and
the generated `Main`, all four of its forms, hands `Probe.run` a function
from a key to its value, the empty string for a key the series lacks. A
probe is `run : (String -> String) -> Int -> String` and asks `given "OP"`;
the 32 program probes, the empty probe and the `source` family's generated
one were changed by a script that read each probe's keys, and the three that
matched `Array.first given` against `Just "…"` match the value. Nothing a
probe answers changed but the two of §CO2.

**D752**, each change in `core` but the fourth, which is the BEAM runtime's:

1. **`Dict.diff`**, and `Set.diff` through it, compare the two sizes by
   counting both up to a limit that doubles until one is under it, O(the
   smaller), and then keep the first's keys the second lacks, or remove the
   second's keys from the first. It costs the smaller dictionary, where it
   cost the second.
2. **`Dict`'s `==`** compares the sizes so first; equal sizes still build
   the four arrays. `Set`'s `==` is unchanged: its module cannot reach the
   size race without exposing it.
3. **`String.startsWith` and `endsWith`** compare the slice of the prefix's
   or suffix's width, in offsets, where they searched. Equal strings are
   equal offset for offset, and a slice that ends inside a codepoint is not
   equal to a whole string, which the new tests hold with two astral
   characters one UTF-16 unit apart.
4. **The BEAM's `arr_append`** joins two tuples longer than 32 into a tuple
   only when the shorter is at least a quarter of the longer, so an
   accumulator grown by chunks becomes a tree once and is pushed onto after,
   and a join of comparable halves, or an array doubled, still costs its
   length and keeps its reads O(1). The runtime reaches a build through
   `Geng.Beam.Runtime`, which `./harness/beam.py --embed` writes and the
   fork's `devbox run build` compiles into the front end; a measurement made
   between the two keyed the old runtime under the new toolchain, which is
   how the first one after this change showed nothing.
5. **`Array.insert`** at index 0 or at the length is the append `pushFirst`
   and `pushLast` are, and **`Array.remove`** of one element at either end
   is the slice `removeMany` already used for more than one.
6. **Derived `Inspect`** walks a rendering with `String.popFirst` to decide
   on parentheses, stopping at the first top-level space, where it made the
   whole rendering an `Array Char` at every level; an escaped character is
   skipped with `popFirst` too, since `String.dropFirst` counts the string.

`core`'s suite gains 34 tests for them, 897 in all, on node and the BEAM.

`core-loops`, steps in instructions as §CO4, and seconds at 1,024,000:

| `OP` | native | node | BEAM |
|---|---|---|---|
| `array-remove-front` | 3.8 3.9 4.2 4.0 4.0, 0.04 s | 4.3 1.3 1.3 1.6 2.5, 0.13 s | 11.8 4.8 4.6 from 4,000, 0.57 s |
| `array-insert-front` | 4.0 3.9 4.1 4.0 4.3, 0.06 s | 2.0 1.8 1.7 1.8 2.0, 0.16 s | 8.9 4.7 4.2 from 4,000, 0.56 s |
| `array-append-chunk` | 3.5 3.9 3.9 4.1 4.2, 0.04 s | 1.8 1.3 1.6 1.6 2.1, 0.12 s | 5.4 4.6 from 64,000, 0.41 s |
| `set-diff-small-big` | 4.7 4.6 4.9 4.9 4.5, 0.28 s | 1.9 1.4 2.1 3.6 4.3, 0.52 s | 2.0 2.9 4.5 3.9 4.9, 0.89 s |
| `string-endswith` | 2.4 4.0 3.8 4.1 4.0, 0.04 s | 1.7 1.3 1.1 1.5 1.9, 0.09 s | 2.4 2.0 5.2 4.3 from 4,000, 0.37 s |
| `inspect-nested` | 3.6 3.9 3.9 4.2 4.0, 0.04 s | 1.3 1.4 1.8 2.0 to 256,000 | 0.7 2.2 2.8 5.0 10.1, 0.55 s |

Before, the BEAM took 65.8 s at 256,000 for `array-remove-front` and 11.7 s
for `array-append-chunk`, and native 8.95 s and 10.9 s at 256,000 for
`array-remove-front` and `set-diff-small-big`. `inspect-nested` on the BEAM
still steps ×10 from 256,000: the scan is gone, so what is left is the
BEAM's own string appends around each level, registered and not looked
into.

**What it moved in the gates.** `core-golden` re-recorded 30 cases' Core
after the passes and after `mono`, 25 link goldens and the digests: every
top-level binding that moved is a derived `Inspect` instance or a case's
`results` with `Inspect.arg` inlined into it, `Dict`'s `==` (`eq-at-a-dict`),
or a body that calls `startsWith`, `endsWith`, `insert` or `remove`. `beam`'s
link check compares the Geng linker with those link goldens, and failed on
23 cases until they were re-recorded. `accept/prim-coverage` reached
`str_find_last` only through `endsWith`, so its `String indices` row also
asks `String.lastIndexOf "o"`, `Just 10` on every target. `suites` holds
`core` to 897.

**The scaling gate's rows.** The six fixed series are off `expected.tsv`,
judged at the sizes `choose` gives them, and pass. §CO4.1's rule took a
quadratic's first step from 1,000 on node and the BEAM, and beside the other
gates one of them, `firstIndexOf-loop` on combining text on the BEAM, stepped
3.01 where alone it had stepped past 9: so on node and the BEAM the rule now
starts at 4,000. The two probes' quadratic series raise 85 flags, D750's rows
now; with the nine before them, 94.

**The gates**, the twelve a non-syntax change needs, beside each other, on
the final code: eleven pass in 3,115 s, `core-golden`'s 182 items as
re-recorded, `cache`'s 182 twice to the same bytes, `suites` 31 of 31,
`embed` 129 pass and 7 skip, `beam` with its link holding, `scaling` with
its 94 expected flags. `run` failed one of its 3,264 case-runs,
`reject/negative-literal-pattern` on `geng-hs`, whose output came out with
`Compiling ...` where the recording has `Detected problems in 1 module.`;
alone it passes three runs of three, and the order of the compiler's two
streams under load is registered. The first run of the twelve, before the
link goldens and `prim-coverage` were re-recorded, also failed `beam` on one
of `geng_rt_rules`' rows ("a source sent to a process on this node, which
drops it, is freed", `{2,0}` for `{1,0}`), which held in this run; it
times the runtime, which only `arr_append` changed.

## CO11 · D753 built, 2026-10-16

*Amended by D903 (`m4-visiterm.md` §VA9.2, §VA10), 2026-10-24: `set` wrote
in place into a buffer older handles still read, so a read through one, or
an array `toArray` had handed out, saw the newer write; the eleven tests
checked a `fromArray`'s array and the loops' costs, not a stale read. A
transient is now a persistent array, and a loop of builder sets is still
linear.*

`Array.Builder` exposes `set`, `get` and `length`, over `Array.Transient`'s
`tr_set`, `tr_get` and `tr_length`, whose precondition is an index in range:
an index is taken as `Array.set` and `Array.get` take one, a negative one
counting back from the end, and one out of range leaves the builder as it is
or answers `Nothing`. `set`'s documentation says what `Array.set` costs and
that a loop of builder sets is linear on every target. `core`'s suite gains
11 tests, 908 in all, among them a sieve by `set` and `get`, and that a
builder made `fromArray` leaves its array as it was.

`core-loops` gains `builder-set`, `array-set`'s loop through a builder:

| `OP` | native | node | BEAM |
|---|---|---|---|
| `array-set` | 18.7 30.4 12.7 13.5, 18.9 s at 256,000 | 2.8 2.4 13.1, 18.1 s at 64,000 | 1.5 2.3 3.6 3.9 4.2, 0.71 s at 1,024,000 |
| `builder-set` | 3.8 4.0 4.1 4.0 4.0, 0.05 s at 1,024,000 | 3.4 1.3 1.4 1.4 2.4, 0.12 s | 1.3 1.9 2.7 3.8 4.3, 0.70 s |

It is in the scaling gate at the sizes `choose` gives it, and passes.

**The gates**, the twelve beside each other: ten pass in 3,108 s, `run`'s
3,264 case-runs with its 47 recorded diverges, `suites` 31 of 31 with `core`
at 908, `beam`, `embed` 129 pass and 7 skip, `scaling` with its 94 expected
flags, `cache` and `wire`, whose reports move with `Builder`'s added code.
`core-golden` and `fmt` failed on the digests of `core.Array.Builder` alone,
in the three `deps.sha256`, which the new functions move and nothing else
does; re-recorded, both pass.

## CO12 · D754's counts, measured

`bench/cost/noise.py` runs `core-loops`' `builder-set` (linear) beside
`array-set` and `dict-count` (quadratic on some targets) from the sweep's own
builds, ten times a point, and reads each run's CPU time from
`getrusage(RUSAGE_CHILDREN)` around it, what `CLOCK_PROCESS_CPUTIME_ID` and
`process.cpuUsage()` would answer from inside; the BEAM's reductions from an
`erl` that loads the build and reads `erlang:statistics(reductions)` around
`geng_main:run/2`; and the wall clock. Read from outside, CPU time includes
starting the program, which the count read from inside would not. Results
in `bench/cost/results/2026-10-16-noise*.tsv`.

**The BEAM's reductions** spread 0.0–0.1% from run to run at every point,
and step 3.9 and 4.0 for `builder-set`, 4.2 and 4.0 for `array-set` (linear
there) and 15.5 and 15.9 for `dict-count`. The BEAM's CPU time from outside
is `erl` starting, and steps 1.1–1.8 whatever the series.

**CPU time natively and on node**, at sizes where a point takes 0.1–1 s, on
an idle machine and beside 16 busy loops (a spread is (max − min) / median
over eight runs, at each of the three sizes):

| series | idle: CPU | idle: wall | loaded: CPU | loaded: wall |
|---|---|---|---|---|
| native `builder-set`, 1,024,000 to 16,384,000 | 12.6 6.0 3.7% | 11.8 6.0 3.7% | 6.0 2.8 4.4% | 12.4 37.0 40.1% |
| native `array-set`, 16,000 to 128,000 | 13.5 12.8 4.9% | 13.6 13.2 4.8% | 12.3 9.1 4.3% | 58.5 21.6 16.6% |
| node `builder-set`, 256,000 to 4,096,000 | 5.3 7.0 3.9% | 4.2 6.4 2.9% | 11.3 6.4 4.3% | 21.5 52.1 45.6% |
| node `array-set`, 8,000 to 32,000 | 7.5 6.1 0.5% | 6.6 5.6 0.6% | 7.9 6.4 2.2% | 32.6 65.6 14.4% |

Idle, the two are the same count; beside other work, CPU time keeps its
spread and the wall clock's grows to 65%. The steps the loaded CPU time
gives are the idle ones: native `array-set` 12.4 where idle gave 12.5
(16,000 to 64,000), `builder-set` 3.4 and 3.8 where idle gave 3.0 and 3.7.
At the small sizes of the first run, where a point takes milliseconds, both
spread 20–56% natively, so an assertion's sizes have to put each point well
past a few milliseconds. On node `array-set` steps ×23 from 16,000 to 32,000,
§CO4's copy cliff in V8.

So D754 stands as decided: reductions on the BEAM, CPU time natively and on
node, each steadier than the wall clock where they differ and no worse where
they do not.

## CO13 · D754 and D755 built, 2026-10-16

**D754.** `core`'s `Process.work : Task x Int64` answers a count of the work
the program has done so far: on the BEAM `erlang:statistics(reductions)`'s
total, natively `clock_gettime(CLOCK_PROCESS_CPUTIME_ID)` in microseconds,
and on JavaScript `process.cpuUsage()`'s user and system time in
microseconds, or `performance.now()` in microseconds in a browser, which has
no CPU time. Its documentation says only a difference between two reads on
one target means anything. It is an extern on all three, built through a
constructor, `Work`, as `Time.now` builds a `Posix`: the first version
handed the extern `identity`, and natively the C row calls its builder as a
function answering a boxed value while `identity` at `Int64` answers the
integer itself, which UBSan refused. That a builder at an unboxed type is
called through the wrong function type is registered; nothing shipped meets
it. `geng_core_ext_rules` gains a row: the count is an integer, and grows by
at least the 100,000 reductions a fold between two reads costs.

`accept/process-work` reads it around a loop of 1,600,000 steps on every
fork target and prints that it never goes back and that the loop added to
it. The first version judged growth instead, a step of four at eight, and
flipped from run to run on node, whose CPU time counts its compiler's and
collector's threads too, and under `GENG_GC_STRESS`; a ×16 step with a
warm-up still flipped on node, at a smallest point of tens of microseconds.
So the corpus holds what is the same everywhere, and growth is judged where
the sizes can be chosen for the target: below. Its loops are 4,000 deep at
most, since without the passes every loop is a recursion as deep as its
count (`geng-hs-nopasses`).

**D755.** `gren-lang/test` exposes `Test.Scaling`: `measure` runs a task at
each size between two reads of `Process.work`, `pure` makes a function a task
that runs between them and not before, and `expect` holds the points to a
`Growth`, `Linear`, `NLogN` or `Quadratic`. Each step is held to 1.5 times
the step the growth predicts for its two sizes, which for sizes four apart
is the scaling gate's 6, 7 and 24, and the expectation fails when two steps
in a row are past their bounds, the gate's rule; a point whose work is not
above zero fails as too small to judge, and so do fewer than three points.
Its failure shows each step with its sizes, works and bound.

The package's suite gains 11 tests of `expect` on points written down, 393
in all, on node and the BEAM. The `geng test` fixtures gain a `Scaling`
module each, three tests that measure for real through `Test.Task.await`: a
loop over the size passes as linear, and a membership scan inside one passes
as quadratic and fails as linear, on node (9 tests) and the BEAM (11). On
node the first size is measured twice, so that the JIT has warmed before the
steps that are judged, and each point is milliseconds of work.

**The gates**, the twelve beside each other, all pass in 3,132 s: `run`'s
3,276 case-runs with its 47 recorded diverges, `accept/process-work` among
them on every fork target; `core-golden`'s 183 items, the new case's and
`core.Process`'s digest re-recorded; `cache`'s 183 twice to the same bytes;
`suites` 31 of 31, `test` at 393 and the `geng test` fixtures at 9 and 11;
`beam` with `Process.work`'s row; `embed`, `native`, `wire`, `fmt`, `proto`,
`resolve`, and `scaling` with its 94 expected flags.

## CO14 · D751 built, 2026-10-17

Every exposed function and value of `core`'s 40 exposed modules states its
cost in one sentence at the end of its doc comment, by target where the
targets differ, and naming the linear way where a function is dear in a
loop; each module whose costs rest on a representation says what it is on
each target in a `## Costs` section above its `@docs`. Methods and operators,
which have no doc comment of their own (`Basics`' arithmetic, comparison and
appending, `Bitwise`'s seven, `inbound`, `outbound`, `migrate`), and the types
`String` and `Inspect` have theirs as a list in their module's `## Costs`.

The sentences were drafted by reading each function down to the primitives
on each target, in three parts, which are kept as written in
`bench/cost/d751/` with the two scripts that applied them, and then read
over. What was changed from the drafts: `Math`'s per-function ratios
against the host, from `m2-fdlibm.md`'s measurement of 2026-09, are now "a
constant factor over the host's own", with the measured range (1.0 to 5.6
times on JavaScript, 16.7 to 78.5 on the BEAM) in the module's header and the
caveat that the BEAM backend has changed since; `Source.next`'s sentence says
natively a ring buffer and on the BEAM a message, which it ran together. The
drafts' doubts, each a cost read and not measured, are listed at the end of
each draft: V8's ropes and `Array.prototype.shift`, the BEAM's `Task.concurrent`
map, `Task.sequence`'s O(n log n), and the BEAM's O(log₃₂ n) reads on a tree.

Text the sentences contradicted or repeated was changed with them:
`Array.pushLast`'s paragraph saying every push on the BEAM copies, wrong since
D715 and D716, is gone; `Array.Builder.set`'s paragraph is folded into its
sentence; `String.Parser.loop`'s note that an `Array.Builder` is linear
however it is pushed onto, which is not so (two pushes onto one builder copy
it on JavaScript and natively), is gone; `Dict`'s and `Set`'s headers no longer
say every query is O(log n). And three things that were wrong but not costs:
`String.Parser.getOffset` said its offset counts UTF-16 units, and it counts
codepoints on every target; `Bytes.Encode.encode`'s example called two
functions that do not exist, and `Bytes.Encode.bytes`'s passed an `Int` for a
`UInt32`; `Bytes.Decode.loop`'s example was Elm's, with tuples and `::`, and is
Gren's now, a record and `Array.pushLast`.

C7's table in `core.md` is kept as published, with the table of what each
backend does now beside it. `core`'s suite builds and passes, 908 on node and
the BEAM, which holds that the comments still parse.

**The gates**, the twelve beside each other: nine pass in 3,122 s, `run`'s
3,276 case-runs with 47 recorded diverges, `suites` 31 of 31, `scaling` with
94 expected flags, `cache`, `embed`, `native`, `proto`, `resolve`, and `wire`,
whose sizes grow by 29 bytes. `core-golden` and `fmt` failed on `core.Debug`'s
digest alone, the only module whose Core moved: `Debug.todo` carries the line
it is on, which the added sentences moved, and no other module's Core holds a
line. `beam` failed on the two `geng_rt_rules` rows already registered as
failing under load. Re-recorded, the three pass on their own.
