# Refinements in the standard library: when to add them

Status: **advice and a survey, 2026-12-03, on nene; §SR11 built three of
§SR7's promises the same day.** Gilbert asked, before
releasing 0.1.0, whether more of the standard library's code should carry
refinement constraints, and asked for the answer written down, since it will
be good advice again later, and for the survey it proposed. §SR1 to §SR4 are
the advice; §SR5 on is the survey, measured.

Governing decisions: **D807, D856** (a changed refinement's semver magnitude,
`m4-refine.md` §RF11, §RF29), **D808** (a published refinement names only
arguments, literals and `core`'s measures, to be compared), **D853** (a
refinement that tells the caller something asks nothing of it), **Dnene89,
Dnene90** (`releasing.md` §RL13.2: what breaking means before 1.0).

---

## SR1 · The two kinds of refinement cost different things

The semver table in `docs/user/refinements.md` ("In a package") prices them:

| change | magnitude |
|---|---|
| a result promises more, or a refinement is added to one | MINOR |
| an argument asks for more, or a refinement is added to one | MAJOR |
| a result promises less, or its refinement is removed | MAJOR |
| an argument asks for less | MINOR |

- **What a result promises** (a *postcondition*: `Array.map` keeps the
  length, `String.split` with a separator answers at least one piece) costs
  a caller nothing. A program with no refinements of its own builds exactly
  as before, and the function can still be passed by its name (D853).
  Adding one is MINOR, so it can be done in any release. **There is no
  deadline for these.**
- **What an argument must be** (a *precondition*: `getProven`'s index inside
  the array) is paid by every caller. Each call has to be proved, and the
  function can no longer be passed by its bare name to code that cannot see
  its calls. Adding one, or tightening one, is MAJOR.

## SR2 · Keep the total function; add a proven one beside it

`core`'s pattern (`m4-refine.md` §RF28, §RF32): the function everyone calls
stays total (`Array.get` answers a `Maybe`; `Bytes.toHexString` ends the
program past 2^31 − 1 bytes), and a refined sibling takes the proof instead
(`Array.getProven`, `Bytes.getProven`, `Bytes.toHexStringProven`,
`Char.fromCodeProven`). A new `…Proven` function is MINOR. Putting the
precondition on the existing function instead is MAJOR and makes every
caller prove it, including callers to whom the `Maybe` was the right answer
(input, `FromOutside`).

So the standard library adds preconditions only as new functions, and adds
postconditions freely.

## SR3 · What to do before a release that fixes an API

Before 1.0 a 0.x minor release may break (`releasing.md` §RL13.1), so even
MAJOR changes are possible later. But they still cost users, so before any
release:

1. **Add only facts that real programs were missing.** A result promise is
   added when a program's goal failed, or needed a fallback, for want of it:
   the survey below is that list. A speculative promise is cheap to add, but
   it has to stay true. Removing one later is MAJOR.
2. **Settle the shape where a refinement would change it.** A function that
   answers `Maybe` only because an index might be out of range keeps its
   shape, and gets a `…Proven` sibling (§SR2). A function whose shape would
   *change* (the `Maybe` dropped) is the one decision that is cheapest before
   the release.
3. **Publish only refinements written with `core`'s measures.** A refinement
   that calls the package's own `@measure` is compared by its text: any
   change to it is MAJOR, "the checker cannot read it" (D808). Until a
   package's measures are settled, its exposed refinements use `core`'s
   (`Array.length`, `String.count`, `Dict.count`, …), which compare exactly.
4. **Leave packages that are leaving alone.** A package moving out of the
   standard library (`releasing.md` §RL13.6) versions its own refinements.

## SR4 · How to find what is missing

`geng checks` lists every fallback the checker shows a value reaching
(`can run`), every one it shows nothing reaches (`never runs`), and every
`meant` mark. A fallback that runs because the *standard library* does not
say something it could, such as an index it answers or a length it keeps, is a
missing result promise. One that runs because the input can be anything
(`FromOutside`), or because the program's own structure is what keeps it
from running, is not the standard library's to fix. The survey below
classifies each site that way.

---

## SR5 · The survey: method

**Question:** in real programs, which fallbacks exist only because a
standard-library function does not promise something it could?

**What was read.** Two applications, each reported with `geng checks` by the
fork at `dafd0363` (compiler) on 2026-12-03:

- **puritty** at `2764c09`, through `scripts/checks.sh --json`: 3,321 checks
  hold, nothing open, 13 fallbacks that never run, and 2,017 fallbacks marked
  `meant` with a reason. Its earlier survey (puritty `docs/refine-survey.md`
  RS1–RS9, 2026-11-21) had already turned every fallback the checker could
  prove into a proved read and marked the rest. So what is left is what the
  author judged real. Marks whose reason cannot be the standard library's
  to fix (`NotSet`, `FromOutside`, `NotOpen`, `NotYet`, `Gone`, `Refused`)
  were left out. What was read: every `OutOfRange` mark (222), every
  `NoMore` (175), every eighth `NotKnown` (30), and the 13 never-run
  fallbacks.
- **hangil-collab** at `7b269e6` (gmktec7's work, cloned read-only): the
  web app, the importer and the BEAM server, which share the model
  package. 212 distinct fallback sites, 205 that can run and 7 that never
  do. None is marked: the app has not had puritty's pass. Its model's test
  program was not reported, because it asks for a gren-unit-node range this
  machine's checkout is past.

**How.** Each site, with its source, was read by an agent against one brief,
as `m4-refine.md` §RF7's census was. The agents checked `core`'s current
signatures before naming a missing fact. Each site went into one class:

- **`stdlib-promise`:** a result promise the function does not make today
  would settle it.
- **`stdlib-proven`:** a `…Proven` sibling that does not exist would.
- **`exists`:** the fact or the proven function is already there, unused.
- **`checker`:** the checker would need membership, a relation between two
  structures, or a fact through a callback.
- **`app`:** the program's own refinement or invariant would settle it.
- **`real`:** the fallback runs by design.

Every `stdlib-promise` was then checked by hand against `core`'s source.
The rows, and the script that counts them, are in
`bench/refine/stdlib-survey/`. hangil-collab's rows keep no source text.

## SR6 · The counts

```
$ python3 bench/refine/stdlib-survey/tally.py
hangil-collab    212  app 6  checker 3  exists 5  real 197  stdlib-promise 1
puritty-range    235  app 34  checker 25  exists 11  real 164  stdlib-promise 1
puritty-more     208  app 7  checker 6  exists 1  real 192  stdlib-promise 2
all              655  app 47  checker 34  exists 17  real 553  stdlib-promise 4
```

**Four sites of 655 are the standard library's to settle, and none asks for a
new `…Proven` function.** Each of the four also needs something the program
states. 553 run by design: input that can be anything, a selection in a list
that can be empty, the end of a sequence, a key that can be missing. The
standard library being silent is not why any of them exist.

## SR7 · The missing result promises

Checked against `core` at the fork's current commit:

| function | today | the promise | sites |
|---|---|---|---|
| `String.popFirst` | no refinement | `Maybe.isJust r == (String.count s > 0)` | 2, puritty `TmuxKeys.keyName`, `TmuxMode.emacsKey` |
| `String.toArray`, `String.slice` | no refinement | `Array.length r == String.count s`; for `0 <= a && a <= b && b <= String.count s`, `String.count r == b - a` | 1, hangil-collab `Order.valueOf`, with the app's `at` stating its result's count |
| `Array.Builder.swap` | promises the builder's length, not `r.old` | `index < 0 \|\| Maybe.isJust r.old == (index < Array.Builder.length builder)`, as `get` has it | 1, puritty `TmuxMode.keepPanes`, with the app stating a length |

And two for consistency, which settle no site on their own:

- **`String.popLast`:** the promise `popFirst` gets.
- **`Bytes.Owned.get`:** promises nothing, where `Bytes.get` and `Array.Builder.get`
  promise `isJust` from the index. It appeared at two puritty sites, each
  also needing an index refined in a helper.

These are result promises, MINOR at any release (§SR1), and none is urgent:
each settles at most two sites.

## SR8 · Facts that exist and are not used: 17

Sixteen are fallbacks the checker already proves never run, written before
the proved form existed or without it. One, `Vt.Sixel.run`, is a marked
fallback that reads `Array.last` before testing for empty:

- **`Array.getProven`,** 10: puritty `Search.findFrom` ×2, `SettingsGui.sideBar`,
  `Vt.Compact.compacted` ×4; hangil-collab `Classes.weekday`, and
  `pointsDecoder` ×2 at an index from `Array.range`.
- **`Bytes.getProven`,** 2: puritty `Drop.decodeFrom`, `Ssh.Agent.needed`.
- **`String.split`'s first piece and `Array.first`/`last` on a non-empty array,**
  5: puritty `Diag.command`, `Josa.number`, `Vt.Sixel.run`; hangil-collab
  `boardOf`, `styled`.

The tool for these is `geng checks` itself: its `never runs` lines are this
list. That argues for showing them more prominently, not for adding to the
standard library.

## SR9 · What else the survey found

- **A wrong answer in hangil-collab** (verified by reading):
  `Collab.Classes.weekday` (`app/model/src/Collab/Classes.geng:318`) is
  documented to answer "" for anything that is not a `YYYY-MM-DD` date. For
  month 13, `Array.get 12` is `Nothing`, the offset defaults to 0, and it
  answers a day name. For month 0, `Array.get -1` counts from the end and
  reads December's offset. Days are not checked either (`2024-02-99`). A
  test of `1 <= m && m <= 12` with `Array.getProven` fixes it and removes
  the fallback. Its input is `String.takeFirst 10` of an item's stamp, so
  only a malformed stamp reaches it. This is gmktec7's code, so it is
  reported here, not changed.
- **`geng checks` on a module that is not there is an internal error**
  (`open-items.md`, M7): found by reporting hangil-collab's server, whose
  root module is `Collab.Server.Tree`.
- **puritty marks that do not fit.**
  - Fallbacks that cannot run: `TmuxMode.commonPrefix`,
    `TmuxPrompt.completed` and `targetCompleted` (the callback holds at
    `k = 0`), `TmuxTree.searchTree`, and `TmuxMenu.readied`'s
    `enabledAt`.
  - Counterexamples no caller can produce: `controlName` at
    `b = -97`, `crcEntry` at `k = 256`, `pageNameOf` (the checker does not
    expand the top-level `hostsPage`).
  - Reasons that do not fit: `Vt.inkFrom` (an empty cell, not
    `OutOfRange`), `SshConfig.aliases`, `Main.downloads` ×2,
    `TmuxMode.modeClicked`, `Main.askClose`.

  None hides a wrong answer. They are puritty's to tidy, by the same pass
  RS9 made.

## SR10 · The answer

**Before 0.1.0, add no refinements to the standard library for these
programs' sake.** The two applications that use refinements most heavily
ran into the standard library's silence at 4 sites in 655. Those 4 are
result promises that can be added in any release (§SR7). What would remove
more fallbacks is, in order:

1. **The programs' own refinements** (47 sites): helper functions stating the
   bounds their callers already test, and record invariants.
2. **The checker** (34): relations between two structures, mostly `Vt.Jpeg`'s
   arrays and `Vt.Compact`'s maps, and a few Dict memberships (D804).
3. **Using what exists** (17, §SR8).

§SR7's four promises are worth adding when next in `core`, since they are
cheap and keep `String` consistent with `Array`. A program that meets
a fallback for want of one is the signal to add the next.

## SR11 · Built: `popFirst`, `popLast` and `swap`; not `toArray` or `slice`

Gilbert, 2026-12-03: "add the four missing String and Builder promises to
core". `core`'s promises are proved from its bodies, not trusted, except a
primitive's (D847), so each was written and the `refine` gate asked.

| function | promise | how it is proved |
|---|---|---|
| `String.popFirst`, `String.popLast` | `Maybe.isJust r == (String.count string > 0)` | from `primEnd`, which now promises `0 <= r` and `(r == 0) == (String.count s == 0)`: trusted, the 51st such signature, true on each target's unit (UTF-16, bytes) |
| `Array.Builder.swap` | adds `index < 0 \|\| Maybe.isJust r.old == (index < Array.Builder.length builder)` | from the body, as `get`'s is |

- **`core`'s report** gains the four `popFirst`/`popLast` goals and changes
  `swap`'s two, all proved. `splitHelp`'s inferred invariant is now
  `0 < sepEnd`, not `True`, since `primEnd` says more. Nothing else moved:
  `refine` 122 of 122, and the fork's `core-proved` names the new `core`.
- **`primEnd`'s promise is held at its ends** by `Test.Contracts`: the
  empty string, one character of each UTF-8 and UTF-16 width, U+0000,
  U+FFFF, and strings built by appends (a rope on JavaScript, one grown at
  its front on the BEAM). `core` is 1055 tests on node, BEAM and native.
- **`corpus/refine/checks/core-contracts`** reads all three in a program:
  `initial`, `final` and `swapped` report `never runs`. Against `core`
  without the promises the same three report `can run`.

**`String.toArray` and `String.slice` are not built.** Neither is provable
from its body, and the reason is a missing fact, not missing inference:

- `toArray` is `primFoldl` into a builder, and nothing says a string's fold
  steps once per character, so the builder's length is not tied to
  `String.count`.
- `slice` cuts at offsets (`primSlice`), and nothing ties a span of offsets
  to a count of characters. The checker does not even read `primLength`,
  which `count` is, as `String.count`: its counterexample has `length = -1`.

Each needs a trusted fact a primitive would have to carry: a
`str_to_codepoints` (or a refined `primFoldl` that counts), and a slice by
character index. That is a new primitive on every backend, its kernel
tests, `prim-coverage` and the wire schema, for one site in an app
(`Order.valueOf`, hangil-collab) that is out of date. Gilbert decides.
The smaller fix is the checker reading `str_length` as `String.count`, as
D847 reads `arr_length` as `Array.length`. It proves neither promise alone,
but it would let a `slice` written over indexes say more.

## SR12 · Built: the checker reads `str_length` as `String.count`

Gilbert, 2026-12-03: "teach the checker that primLength is String.count".
The measure table (`Check.Values.measureTable`) names the primitive that
computes each measure, and a call of a one-primitive wrapper is read by it
(D847). `String.count`'s row had none, so `primLength`, which is `count`,
was read as an unknown `Int`. It now names `str_length`, the codepoint
count on every target. A string's offsets (`str_end`, `str_next`) stay
unread as measures.

- **What it changes today: nothing in a report.** No `core` goal reads
  `primLength`. The checker walks a function only when it has a signature,
  and none of `primLength`'s callers (`slice`, `takeLast`, `dropFirst`,
  `dropLast`, `firstIndexOfFrom`, `lastIndexOf`) has one. `refine` is 122 of
  122 with every report as it was, and `core-proved` did not move.
- **What it changes for `slice`'s promise**, tried and taken out again:
  its two sums (`String.count string + start`, `+ end`) are proved where
  they were refuted at `length = -1`, and so is its promise where it
  answers "". The two branches that cut with `primSlice` are still refuted,
  for want of §SR11's offset-to-count fact.
- **Held by `refine`'s suite:** `Check.primMeasure`, the checker's own
  reading of a primitive (`Ops.primOperation`), is tested at `arr_length`,
  `str_length`, `str_end` and `str_next`. The test fails with the row's
  primitive taken out. The suite is 318 on node, BEAM and native.

## SR13 · Built: `Array.Builder.primSlice` promises its length

`m4-model-check.md` §MK9: a deep copy of `Vt.Term` copies every builder it
holds, and `Array.Builder.copy` did it element by element (`copyRange`,
a `get` and a `pushLast` each), which a profile of the explorer put at
44% of its time with `tr_new` 15% more. `copy` is now `fromArray
(primSlice builder 0 len)`: the platform's slice of the builder's array,
then a builder over it, which on JavaScript copies once more at its first
write and not before (an array nobody writes is never copied twice).

`copy` promised nothing and had to promise its length, since its callers'
refinements read it (`Vt.copyScreen`'s `cols` and `rows`, `TmuxMode`'s
panes). Its body is `primSlice`, which promised nothing either, so its
result now promises `Array.length r == to - from`: trusted, the 52nd such
signature, true of `tr_slice` on each target for `0 <= from <= to <=
length`, the only way `copy` and `slice` call it.

- **`core`'s report** loses `copyRange`'s goals and gains four for `copy`,
  all proved. Nothing else moved: `refine` 122 of 122, and the fork's
  `core-proved` names the new `core`.
- **Held by `Test.Contracts`:** "primSlice (slice, copy) is as long as
  asked", through both callers, the empty builder and a full one. `core`
  is 1056 tests on node, BEAM and native.
- **`core-golden`** moves in four cases that copy a builder
  (`builder-outgrown`, `builder-runs`, `builder-stale`, `ownership-marks`)
  and `core.Array.Builder`'s hashes: `copyRange`'s call is the slice and
  `tr_from_array`, and nothing else.
