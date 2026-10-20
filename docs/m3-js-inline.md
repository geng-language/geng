# M3 · A narrow inliner on JavaScript: a survey (D791)

Status: **built 2026-10-20 as D792–D796 (§JI9, §JI10), on Gilbert's answers
to §JI8; the survey, written the same day before anything was built, is
§JI1–§JI8.** D660 took
§BA4's `Maybe` a byte on node to be answered by "a narrow inliner on
JavaScript, surveyed first": an inliner that opens only a function answering a
constructor its caller matches, with `pre-m3-js.md` §JS7's second way for the
guard it leaves, held to `geng fmt` on node not slowing (D487's 12%), the stage
read and `bench/js-languages`. This is that survey. It re-measures, builds the
inliner D660 describes and the backend change beside it as a prototype, and
measures both on the four programs D660 named.

Every figure was measured on Linux 6.8.0, on an AMD Ryzen 7 8845HS (16
threads), on node v22.23.2, with the fork at `759dd4fd`, `core` at `6c663ad`
and this repository at `2b3a0476`. The prototype is `bench/js-inline/prototype.patch`
against `759dd4fd`, built as a separate binary and never committed to the
fork; every setting it adds is off unless named, and with none named it builds
the compiler's own front end byte for byte as the fork's `geng` does. The
programs and scripts are in `bench/js-inline/` (its README says how to run
them). As with the other surveys, these sections stay as written when work
lands below them.

Governing decisions: **D791** (this survey), **D792–D796** (its answers),
**D660** (the narrow inliner,
surveyed first; no unchecked read in `core`), **D487** (no inliner on
JavaScript), **D483** (what the inliner leaves on JavaScript, and the
conditional expression), **D442** (the inliner, built for the BEAM), and
`m3-bytes-access.md` §BA4 (the `Maybe` a byte).

---

## JI1 · What was asked, and what was found

| found | § |
|---|---|
| the full inliner now costs the formatter **about 4%** on node, not D487's 12%; it still takes the byte loops from 160 to 92 ms | JI2 |
| D660's rule as first written, a call a `case` matches whose body answers only constructors, **does not open `Bytes.get`**: in that mode `get`'s own guard is opened first and it grows past the size limit | JI3 |
| it also made `WordCount` **9% slower**: where case-of-case is refused, the opened body builds the same constructor in a function called in place | JI3 |
| three rules fix both: **open only a call the `case` is then decided by**, open `core`'s **one-primitive wrappers** anywhere, and **fold a `case` whose branches are all the same**. With them the narrow inliner equals the full one on every byte loop, at 24 nodes | JI3 |
| §JS2's second way, a `let`'s block written as **statements of the function around it** where a function was made and called, is a backend change of 60 lines; alone it takes the stage read 9% faster | JI4 |
| the two together: the byte loops **3× faster** than today (`sum x16` 160 → 53 ms), the stage read **15% faster**, the formatter **2% faster**, `fib` 22%, no workload slower, and the front end 1% *smaller* | JI5 |
| with the hoist, the full inliner is as fast as the narrow one except on `MapSum` (54 against 47 ms), and its bundles are 18–26% larger, so **D487 can stand for the full inliner** | JI5 |
| the corpus on node (271 pass, 17 skip), its accept cases under `--optimize` (184, 23) and ten ported suites pass with both switched on | JI6 |

## JI2 · Re-measured

`bench/js-inline/run.py` builds `src/Access.geng`, `bench/bytes-access`'s
program less the `Bytes.indexOf` workload, since `core` never took `indexOf`.
It builds the program once with JavaScript's default passes and once with
`inline` added where the other targets run it. Each workload is the best of
seven in the program, over five runs of each build interleaved:

| ms | default | `inline` |
|---|---:|---:|
| `sum, get` (a MiB) | 10 | 5 |
| `sum x16, get` | 160 | 92 |
| `varint, get` | 10 | 6 |
| `split, get` | 89 | 67 |
| `runs, get` | 49 | 31 |
| `sum, Decode` | 36 | 37 |
| `split, Decode` | 431 | 457 |

§BA4's 161 → 93 ms for the 16 MiB sum holds. The first run of this survey,
one run of each build, printed 177, 37 and 182 ms for the default's `sum x16`,
`varint` and `runs`. The repeats never came near those, so every table here is
the best of several runs, interleaved.

`geng fmt --check` (`bench/js-inline/fmt.sh`) runs over `core`'s sources and
the compiler's own, 76 files and 1.5 MB, with the front end rebuilt each way:
4,928–5,033 ms by default against 5,115–5,239 with `inline`, best and worst of
seven. That is **about 4%**. D487 measured 12% on 74 files, before D786
moved the formatter onto a worker, so the two are not the same measurement.

## JI3 · The narrow inliner

The prototype gives `Core.Pass.Inline` a second mode, `Matched`, run as
`inlinematch` in `GENG_CORE_PASSES` in `inline`'s place. Its candidates are
`inline`'s, by the same rules and the same knot; what changes is where a call
to one is opened.

**As D660 wrote it.** In `caseOf`, a `case` whose scrutinee is a saturated
call to a candidate every leaf of whose body is a constructor, a literal or a
crash is opened there, and case-of-case then decides it. `node`'s rule that
opens every call is off. Built that way, the byte loops did not move
(`sum x16` 143 ms against 160), and the emitted loop still called
`$core$$Bytes$get$`. The cause is the knot. A candidate's body is the body
*this* mode optimized, and in `get`'s body `index >= 0` is a `case` on
`Basics.ge`, which answers `True` or `False`. So `ge` was opened inside `get`,
and `compare` inside `ge`, and case-of-case copied `lt`'s call into both of
the leaves it pushed into. The body grew past `sizeLimit`'s 24 nodes, and
`get` stopped being a candidate. At a limit of 48 it was opened, and the loops
matched the full inliner's (`sum x16` 99 ms).

**It made `WordCount` slower.** `bench/js-languages`, three runs, ms a round:

| | default | `inline` | narrow, as D660 wrote it |
|---|---:|---:|---:|
| `WordCount` | 102.2–102.9 | 98.6–99.0 | 110.4–111.6 |

The diff of the two bundles shows two shapes:

1. `Dict.removeHelp` matches `compare targetKey key` with branches too large
   for case-of-case to copy (`copyLimit`), so the push is refused. The opened
   body is then a function called in place that builds `LT`, `EQ` or `GT`,
   which is the call it replaced with a closure added.
2. Where the push does happen, a branch copied into two leaves leaves
   `case 0 < c of True -> x; False -> x`. The JavaScript tests the same
   comparison twice, and `allSame` folds such a `case` only when its branches
   are nullary constructors or literals.

**Three rules, all in the patch:**

- **A call is opened only when the `case` is then decided.** After opening and
  simplifying, the scrutinee must be one `select` decides or `caseOfCase`
  pushes into, through `letOfCase` for the `let`s in front. Otherwise the call
  stays and the copy is dropped. That makes D660's "a constructor its caller
  matches" a check on the result, not on the callee alone.
- **A candidate whose body is one primitive of its parameters is opened
  anywhere**: `core`'s `@prim` declarations, such as `ltInt`. The JavaScript
  backend already writes those calls as the operator, so on its own this
  changes no output. What it changes is Core: `pure_` takes `prim i32_lt a b`
  to have no effect and an `app Basics.ltInt a b` to have one, so the fold
  below could not drop the duplicated test without it. It also keeps `get`
  small. With it, `get` is opened at 24 nodes, where it needed 48 before.
- **A `case` whose branches are all the same expression**, of a scrutinee with
  no effect and with no pattern binding anything, is that expression
  (`sameBranches`). Plain equality on `Core.Expr` is enough, because
  case-of-case puts the one branch into each leaf.

The two folds and the decided check are in `Matched` only, so the full
inliner's output, which the BEAM's and native's goldens pin, is unchanged.

With the three rules, the narrow inliner on its own gives:

| | default | `inline` | narrow |
|---|---:|---:|---:|
| `sum x16, get`, ms | 160 | 92 | 92 |
| `runs, get`, ms | 49 | 31 | 31 |
| `WordCount`, ms a round | 103.2 | 99.2 | 96.8 |
| `fib`, ms a round | 19.3 | 15.2 | 15.1 |
| `geng fmt --check`, ms | 4,928–5,033 | 5,115–5,239 | 4,911–4,981 |
| front-end bundle | 5,144,151 B | 5,901,919 B | 5,043,668 B |

`fib` gains for the same reason `get` does. `n < 2` is a `case` on `lt`,
which answers `True` or `False`, so the narrow rule opens the comparison chain
D442 was built to collapse. The front end is 2% smaller than with no
inliner, since the one-primitive wrappers and the chains they end in go.

## JI4 · The guard: a `let`'s block as statements

What the narrow inliner leaves in a `get` loop is the guard, the one §BA4
found:

```js
var $m1 = function () {
    var $m0 = index < 0;
    if ($m0) { return false; } else { }
    var $n1 = bytes.byteLength;
    return index < $n1;
}();
```

D483's conditional expression takes a block of `if`s and `return`s, and this
one binds `$n1`. §JS2 named a second way, which is backend work: write the
block as statements of the enclosing function, each `return e` an assignment
and a jump out. The prototype does it in `localBind`, behind
`GENG_JS_HOIST=1`:

```js
$m1$9:
if (true) {
    var $m0 = index < 0;
    if ($m0) { var $m1 = false; break $m1$9; } else { }
    var $n1 = bytes.byteLength;
    var $m1 = index < $n1;
    break $m1$9;
} else { }
```

`var` may be declared again, so each `return e` becomes `var x = e;` and a
`break` out of the labelled statement. The `if (true)` is there because the
printer writes a `JS.Block` without braces; a built version would print a
labelled block. The block's `var`s become the enclosing function's, so a
block is taken only when that cannot change what anything reads:

- **it makes no function** (no lambda, no `let rec`, no join), so no closure
  made in a loop can share a variable the loop overwrites;
- **every name it binds is one the passes made** (`$m`, `$n`, `$j`), whose
  counters restart at each definition, so it rebinds nothing around it.

On the formatter's front end the hoist leaves 220 of the 865 functions called
in place by default, and 275 of 1,165 with the narrow inliner. The rest bind a
name someone wrote (`Just b ->`) or make a closure.

## JI5 · The four measurements

Each column is one build. *hoist* is `GENG_JS_HOIST=1`, *narrow* is
`inlinematch` with the three rules, and *inline* is the full inliner, the
other targets' `inline`. Each set of columns was run together, interleaved.

**The byte loops**, ms, best of seven in the program over five runs:

| | default | hoist | inline | narrow | narrow + hoist |
|---|---:|---:|---:|---:|---:|
| `sum, get` | 10 | 6 | 5 | 5 | 3 |
| `sum x16, get` | 160 | 105 | 92 | 92 | 53 |
| `varint, get` | 10 | 7 | 6 | 6 | 3 |
| `split, get` | 89 | 72 | 67 | 67 | 56 |
| `runs, get` | 49 | 35 | 31 | 31 | 17 |
| `split, Decode` | 431 | 431 | 457 | 420 | 419 |

The full inliner with the hoist gave 53, 3, 57 and 16 ms on the four `get`
rows in a later run, where narrow plus hoist gave 49, 3, 56 and 17.

**`geng fmt --check`**, 76 files, best and worst of seven:

| | ms | bundle | `}();` |
|---|---|---:|---:|
| default | 4,928–5,033 | 5,144,151 B | 865 |
| hoist | 4,923–5,022 | 5,186,062 B | 220 |
| inline | 5,115–5,239 | 5,901,919 B | 3,435 |
| narrow | 4,911–4,981 | 5,043,668 B | 1,165 |
| narrow + hoist | 4,816–4,887 | 5,097,911 B | 275 |
| inline + hoist | 4,822–4,939 | 6,069,274 B | 549 |

Every bundle prints the same report. With the hoist, the full inliner no
longer slows the formatter. That bears out §JS7's reading: most of what D487
measured was the functions the inlined bodies are made and called in, not the
inlining.

**The stage read**, `bench/native-self`'s node driver: the C backend reading
its own passed stage (C10's canonical protobuf, through `Protobuf.Wire.byte`
and so through `Bytes.get`), lowering it and printing C. Best and worst of
five, ms between reading the files and writing the C:

| | compile | bundle |
|---|---|---:|
| default | 2,733–2,792 | 1,130,421 B |
| hoist | 2,472–2,507 | 1,136,070 B |
| inline | 2,684–2,767 | 1,342,111 B |
| narrow | 2,562–2,628 | 1,085,886 B |
| narrow + hoist | 2,326–2,449 | 1,095,426 B |

A second run, three columns: default 2,736–2,803, narrow + hoist 2,400–2,466,
inline + hoist 2,401–2,479 at 1,377,972 B. Every column writes the same C.
Before the three rules, the narrow inliner on its own was within the noise
here. `Wire.byte` already lost its `Just` then, so the `Maybe` was not where
the stage read's time goes. The gain comes from the rules' folds and from the
hoist.

**`bench/js-languages`**, ms a round, best of seven:

| | default | hoist | inline | narrow | narrow + hoist | inline + hoist | stock | plain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `Fib` | 19.3 | 19.4 | 15.2 | 15.1 | 15.0 | 15.0 | 13.6 | 15.2 |
| `MapSum` | 50.9 | 50.4 | 54.4 | 46.7 | 46.7 | 54.2 | 78.8 | 13.6 |
| `SplitCount` | 9.0 | 9.0 | 8.8 | 9.5 | 8.8 | 9.0 | 5.7 | 6.3 |
| `WordCount` | 103.2 | 103.2 | 99.2 | 96.8 | 97.1 | 98.9 | 104.3 | 14.0 |

The *inline + hoist* column is from a separate run, whose default was 19.5,
51.4, 8.9 and 103.4. Why the full inliner makes `MapSum` slower was not looked
into. `bench/js-languages/run.sh`'s own `inline` column still names
D487's pass list, from before `foldspec`, `transient` and `arraypop`. The
columns here name today's.

## JI6 · What was checked

- With no setting named, the prototype binary builds the compiler's front end
  byte for byte as the fork's `geng` does, and with `inline` named, byte for
  byte as before the patch.
- With the narrow inliner and the hoist both on, `./harness/run.py -t geng-hs`
  passes 271 case-runs and skips 17, and with `-k accept --optimize` passes
  184 and skips 23.
- `./harness/suites.py` passes `core` (910), `test` (394 and 1),
  `compiler-common` (469), `compiler-node` (75), `url` (105), `argparse`
  (136), `bignum` (208), `civil-time` (101 and 3), `toml` (266) and `diff`
  (10), each at its count and its recorded give-ups.
- Every benchmark column printed the same check values, the same `fmt`
  report and the same C.

Not checked: the other gates, which would run when it is built; the BEAM and
native, where nothing changes, since `Matched` and the hoist are JavaScript's
alone.

## JI7 · What is left

- **A tail call's arguments are not hoisted.** In the sum loop
  `$temp$total = function () { var $n3 = $n2; return (total + $n3) | 0; }()`
  is still made and called on every byte. The full inliner leaves it too: a
  `let` that renames a variable to another. It is not a `let`'s right-hand
  side, so the hoist does not reach it. Substituting a variable bound to a
  variable would.
- **A block that binds a written name stays a function.** That is 220 of the
  front end's 275 with both on. Taking them needs the names to be unique in a
  definition, which nothing promises today: a specialized witness method keeps
  its names (D780).
- **The two new folds are `Matched`'s only.** `sameBranches` and the decided
  check would apply to the full inliner on the BEAM and natively, unmeasured.
- **The size limit.** 24 nodes is `inline`'s and is enough once the wrappers
  open. 48 changed nothing measured.

## JI8 · For Gilbert

1. **Build the narrow inliner as JavaScript's `inline`**, with JI3's three
   rules, in JavaScript's default passes. *Leaning: yes.* It is what D660
   asked for, it takes §BA4's `Just` and `fib`'s chain, nothing measured is
   slower, and the bundle is smaller.
2. **Build the hoist in the JavaScript backend, on by default.** *Leaning:
   yes, with the narrow inliner.* It is most of the stage read's 15% and half
   the byte loops' gain, and without the inliner it costs nothing measured.
3. **D487 stands for the full inliner.** *Leaning: yes.* With the hoist it is
   no faster than the narrow one anywhere measured, it is slower on `MapSum`,
   and its bundles are 18–26% larger.
4. **The two folds on the other targets' inliner**, measured on the BEAM and
   natively as their own item. *Leaning: registered, not now.*
5. **JI7's first two leftovers** (substituting a variable bound to a variable,
   and unique names so a written name can be hoisted). *Leaning: the first
   with the build, since it is the loop's last function called in place; the
   second registered.*

## JI9 · The decisions, 2026-10-20

Gilbert took every leaning of §JI8.

- **D792 · JavaScript's inliner is the narrow one.** `inlinematch`, the
  inliner's `Matched` mode, is in JavaScript's default passes where the other
  targets run `inline`. It opens a call only where a `case` matches it, its
  candidate answering only constructors, literals or crashes, and only when
  the `case` is then decided; and `core`'s one-primitive wrappers anywhere.
  It folds a `case` whose branches are all the same.
- **D793 · The JavaScript backend writes a `let`'s block as statements** of
  the function around it, each `return e` the `var` again and a `break` out
  of a labelled block, when the block makes no function and binds only names
  the passes made. Otherwise it is made and called on the spot, as before.
- **D794 · D487 stands for the full inliner.** `GENG_CORE_PASSES` naming
  `inline` still runs it on JavaScript.
- **D795 · The two folds for the full inliner** are registered, to be
  measured on the BEAM and natively as their own piece of work.
- **D796 · Of §JI7's leftovers, the tail call's block is taken with the
  build; a block binding a written name is registered.**

## JI10 · Built

D792 and D793 are built in the fork. D796's first leftover is taken by
D792's rule. The prototype's switches are gone: `inlinematch` sits in
JavaScript's default passes after `arraypop`, and the hoist is always on.
Measured on the same machine as §JI5.

**What was built.**

- `Core.Pass.Inline` has a `Mode`. `Full` is `inline` as before, and
  `Matched` is `inlinematch`, with §JI3's three rules.
- In `Matched`, a call of a one-primitive wrapper whose parameters are the
  primitive's arguments, in order, becomes the primitive applied to the
  call's arguments. No `let` is made for an argument.
- `Generate.JavaScript.Builder` has a `LabelledBlock`. The backend's
  `localBind` writes a hoistable block (no lambda, `letrec`, type or witness
  lambda, or join; every binder a name the passes made) as `label: { … }`,
  each `return e` turned into `var x = e; break label;`. Any other block is
  made and called as before.
- `harness/run.py`'s `geng-hs-arraytr` and `bench/js-languages/run.sh`'s
  `inline` column name today's pass lists.

**§JI7's tail call was misread.** The `var $n3 = $n2` in the sum loop was not
a `let` renaming a variable. It came from opening `$i$Num$Int$add`'s body,
whose argument was not atomic, so it got a `let`, and that `let` was a tail
call's argument, out of the hoist's reach. The direct-primitive rule above
writes `(total + $n0) | 0` in its place, and the loop makes no function:

```js
if ($m1) {
	var $n0 = bytes.getUint8(index);
	var $temp$bytes = bytes,
	$temp$index = (index + 1) | 0,
	$temp$total = (total + $n0) | 0;
```

No pass substitutes a variable for a variable; nothing measured needs one.

**The byte loops**, ms, best of seven. *nomatch* is the built compiler with
`inlinematch` left out of `GENG_CORE_PASSES`, so it has the hoist alone:

| | default | nomatch |
|---|---:|---:|
| `sum, get` | 2 | 6 |
| `sum x16, get` | 47 | 105 |
| `varint, get` | 3 | 7 |
| `split, get` | 55 | 72 |
| `runs, get` | 17 | 35 |
| `split, Decode` | 413 | 428 |
| `varint, Decode` | 43 | 45 |

`sum x16` was 160 ms before any of this (§JI5).

**`geng fmt --check`**, 76 files, best and worst of five. *app* is the
fork's front end built by the built compiler, *app.prev* the one before:

| | ms | bundle | `}();` |
|---|---|---:|---:|
| app | 4,731–4,829 | 4,915,938 B | 221 |
| app.prev | 4,967–5,127 | 5,144,151 B | 865 |

Both print the same report. The bundle is 4% smaller and the formatter 5%
faster. The 221 functions still called in place are mostly blocks binding a
name someone wrote (D796's registered item).

**The stage read**, best and worst of five:

| | compile | whole run | bundle |
|---|---|---|---:|
| default | 2,250–2,358 | 2,367–2,484 | 1,036,256 B |
| nomatch | 2,421–2,628 | 2,587–2,746 | 1,133,816 B |

**`bench/js-languages`**, ms a round, best of seven, two runs:

| | default | nomatch | stock | plain |
|---|---:|---:|---:|---:|
| `Fib` | 15.3, 14.8 | 19.5, 19.2 | 13.5, 13.7 | 15.8, 15.4 |
| `MapSum` | 49.6, 46.9 | 50.7, 50.8 | 77.6, 77.9 | 14.1, 13.7 |
| `SplitCount` | 8.9, 8.7 | 8.5, 8.9 | 5.6, 5.6 | 6.6, 6.6 |
| `WordCount` | 99.0, 98.7 | 103.0, 102.9 | 104.6, 106.4 | 14.0, 14.2 |

`SplitCount` swaps order between the runs, inside the spread §JI5 saw.
Nothing measured is slower.

**Gates.** All thirteen, beside each other, in 3,650 s: `run`'s 3,456
case-runs with the same 55 diverges, `optimize`'s 621 with 4, suites 38 of
38, embed 137 of 144 with 7 skipped, scaling with its 87 expected flags and
no failures, and the rest passing. `harness/wire/COVERAGE.txt`'s *post*
column moved, as it should: it counts the Core after the passes, and with
the wrappers opened `prim` goes from 3,426 to 103,691 while `app` goes from
197,036 to 101,561 and `global` from 217,173 to 113,433.
