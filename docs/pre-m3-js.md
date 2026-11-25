# Pre-M3: what M2 learned, asked of JavaScript

Gilbert's question, 2026-09-26, before M3 starts: M2 changed a great deal to
make Geng a good BEAM target. Does any of that learning apply to JavaScript, and
does it point at an outstanding problem in the JS support? This survey answers
it the way M2 answered the BEAM's speed (`m2-beam-toptier.md` §TT10–§TT14): a
benchmark with a peer, a profile, and each cause measured on its own. It was
written at geng-lang 14c9d44, compiler 06a46021 and core 4838910, on node
v22.23.2.

What it built:

- **`bench/js-languages/`**: `bench/languages`' three pure workloads (`fib`,
  `map_sum`, `word_count`), plus `split` alone, on node, built by the fork with
  the default passes and without `inline`, by published gren 0.6.6 with
  `gren-lang/core` 7.4.2, and written as plain JavaScript (§JS1). Since D487
  the default has no `inline` and the second build is the one with it (§JS12);
- **`bench/js_string_cmp.js`** grown by two candidates and one workload (§JS3.2);
- **`bench/js-languages/plain/flat-nodes.js`**, D443's question asked on
  JavaScript (§JS4).

The short answer: **one thing M2 built made JavaScript slower, and it is the
item that matters most for M3.** D442's Core inliner, built and measured for
the BEAM, makes the compiler's own formatter 17% slower on node, because the
JS backend turns a `let` in expression position into an immediately-invoked
function (§JS2). Two of M2's other findings transfer as they stand: `split` as
the host's own (D446, §JS3.1) and flat constructors (D443, §JS4). Two
parity gaps are smaller (§JS5).

## JS1 · The benchmark

`bench/js-languages/run.sh 7`, twice. Milliseconds per round: each program
builds its input, runs its workload 20 times, and has its `Base` (the input
alone) subtracted, so node's startup is not in the number. Every answer is
checked against `plain/ref.js`'s first.

| workload | Geng | Geng, no `inline` | stock Gren | plain JS |
|---|---|---|---|---|
| `fib 32` | 14.7–14.8 | 19.1–19.2 | 13.4–13.7 | 15.4 |
| `map_sum 200000` | 65.4–66.5 | 79.1 | 78.2–78.4 | 13.7–14.1 |
| `split`, 200,000 words | 18.2–18.3 | 14.4–14.7 | 5.3–5.4 | 6.4–6.6 |
| `word_count`, 200,000 words | 148.7–150.3 | 139.5–139.8 | 106.3–106.4 | 14.2–14.8 |

**Stock Gren is the peer.** It has the same language, the same ordered
red-black `Dict` and the upstream kernel. Plain JavaScript uses `Map`, a hash
map, which D444 rules out for `Dict`, so it is a ceiling and not a target.

Against stock:

- **`fib` is even** (1.09×), with D2's `| 0` on every addition.
- **`map_sum` is ahead** (0.84×).
- **`split` is 3.4× behind** (§JS3.1).
- **`word_count` is 1.4× behind** (§JS2, §JS3).

**The inliner moves every row.** It helps where it removes a call (`fib`
19.2 → 14.7, `map_sum` 79.1 → 66.0), and it costs where it leaves an
expression-shaped `let` behind (`split` 14.5 → 18.3, `word_count` 139.7 →
149.5).

`--cpu-prof`, by samples:

| | Geng | stock |
|---|---|---|
| `word_count` | `Dict.updateHelp` 35.4%, GC 17.9%, `Dict.balance` 16.9%, the surrogate regex 10.8%, `_Str_cmp` 9.8% | `Dict.setHelp` 25.1%, `Dict.balance` 23.1%, `Dict.update` 22.1%, GC 13.4%, `_Utils_cmp` 8.9% |
| `split` | GC 52.2%, `_ArrayPrim_trPush` 19.7%, `String.splitHelp` 12.4%, `_Str_find` 6.1% | `_String_split` (`str.split(sep)`) 53.7%, GC 32.1% |
| `map_sum` | `Dict.balance` 50.4%, `Dict.setHelp` 21.6%, GC 11.8%, `Dict.foldl` 10.4% | `Dict.balance` 35.9%, GC 31.5%, `Dict.setHelp` 19.1% |

Geng's `update` is one descent since §TT14.7 and stock's is two (`get`, then
`insert` or `remove`), which is why stock's profile has `update` beside
`setHelp`. Geng is still behind, and the reasons are the regex and the inliner's
blocks, not the tree.

## JS2 · The inliner leaves `let`s in expression position

D442's inliner (`m2-beam-toptier.md` §TT11) and §TT18's folds are Core passes, so
every backend runs them. They were measured on the BEAM alone.

`Generate.CoreJS.Expression.codeToExpr` turns any `JsBlock` that is needed as
an expression into `(function () { … })()`: a `let` or a `case` whose value is
an argument, a field, or the right-hand side of another `let`. Erlang has `case`
and `begin` expressions, so the BEAM backend never pays for this shape. The
inliner produces it constantly. It binds each inlined argument to a `$nK` `let`,
and when the inlined body is used as a value, those `let`s are the value.
`String.splitHelp` as the default passes emit it:

```js
var $n2 = function () {
    var $n1 = function () {
        var $n0 = string.length;
        return string.slice(start, $n0);
    }();
    return _ArrayPrim_trPush(acc, $n1);
}();
return _ArrayPrim_trToArray($n2);
```

Without `inline`, the same function is one line:
`return _ArrayPrim_trToArray($core$$Array$Builder$pushLast$(string.slice(start, string.length), acc));`.

**On a real program.** The compiler's front end (`vendor/gren-lang/compiler/app`)
is a Geng program on node. It was rebuilt twice from the same sources, once as
`build_front_end.sh` builds it (byte-identical to `app`) and once with
`GENG_CORE_PASSES=specialize,mutual,case,tailcall`:

| | default passes | no `inline` |
|---|---|---|
| bundle | 4,546,869 B | 3,338,533 B |
| immediately-invoked functions (`}();`) | 7,988 | 621 |
| `geng fmt --check` over 74 files, 1.3 MB of `core` and the compiler's own source, best of 5, twice | 4,931–4,978 ms | 4,215–4,236 ms |
| `--version`, best of 5, twice | 122–123 ms | 99–102 ms |

Both answer the same bytes. **The formatter is 17% slower with the inliner, and
the bundle is 36% larger.**

**Where the blocks are.** 7,951 of the 7,988 are the right-hand side of a
`var`. Of those, about 7,720 begin with another `var`, which is a `let` nested
in a `let`'s right-hand side. 224 begin with an `if`, which is a `case`.
Nesting is the inliner's `$nK` pattern above: `let a = (let b = e in c) in d`.

**Two ways to remove them**, not exclusive:

1. **Float nested `let`s in Core**, after `Inline`: `let a = (let b = e in c)
   in d` becomes `let b = e in let a = c in d`. Names are unique after the
   inliner's renaming, and Core is pure and strict, so the binding is evaluated
   in the same order as before. This reaches the ~7,720 and costs every backend
   nothing. It also helps M3: C has no `let` expression either, and `Low` would
   otherwise meet the same nesting.
2. **A `case` on a `let`'s right-hand side as statements** in the JS backend:
   `var a;` and each branch assigning `a` where it now returns, when the branch
   ends in a value rather than a jump. This reaches the 224 and the tail-call
   arguments (76), and it is backend work.

Neither is built. The first is the one that matters. It is small, it is a
Core pass, and it would decide whether the inliner is a win on JavaScript
everywhere, as it is in `fib` and `map_sum`. The number to measure it by is
the formatter's 4.2 s against 4.9 s.

*The first was built as D483 (§JS7). The second was built 2026-10-20 as D793
(`m3-js-inline.md` §JI10), for a block that makes no function and binds only
names the passes made: with it the full inliner no longer slows the
formatter, and the stage read is 9% faster without any inliner.*

## JS3 · `String`: `split` and `compare`

### JS3.1 · `split` is D446's finding again

`String.split` is Geng (`splitHelp` over `primFind`, `primSlice` and
`Array.Builder`) on JavaScript, and an `erlang` row over `binary:split` on the
BEAM since D446 (§TT15). Stock's is `str.split(sep)`. The profile is the
Builder: each piece is a `_ArrayPrim_trPush`, which allocates a transient
(C7), and an `Offset` box per step; GC is 52%.

Patched into the built program, a `js` body for a non-empty separator
(`if (sep !== "") return string.split(sep);`) takes `split` from 18.2–18.6 to
**6.1–6.3 ms**, level with stock (5.4) and plain JS (6.5), and `word_count`
down 8 ms with it. JavaScript's `split` is right for any non-empty separator: a
`String` holds no lone surrogate (D209), so a separator is whole codepoints and
cannot match inside a pair. The empty separator stays Geng's, which is what
D209's comment in `split` is about.

It is a `js` row beside the `erlang` one on a function that keeps its Geng body,
which is the rule `core` keeps (D73 amended by D338, C13).

### JS3.2 · `compare` at `String`: the regex is a trade, and §T13 chose it

`_Str_cmp` is §T13.3's `guarded`: two regex tests for a surrogate, then `<`.
In `word_count` the regex is 10.8% of samples and `_Str_cmp` 9.8%. Patched
into the built program, a comparison that looks for a surrogate only at the
first differing unit (`lift` below) takes `word_count` from 147 to 126 ms.

But that is a scan, and §T13.2 rejected a scan for the shape the compiler
holds: identifier keys with a long shared prefix. `bench/js_string_cmp.js`, run
again with two candidates added (`lift` lifts a surrogate above `0xFFFF` at the
first difference; `bounded` scans 16 units and falls back to `guarded`) and
`word_count`'s keys as a fourth workload, all passing the fuzz:

| ns per comparison | native (wrong) | `scan` | `guarded` (today) | `lift` | `bounded` |
|---|---|---|---|---|---|
| short ASCII | 6.6 | 23.2 | 24.0 | 23.6 | 24.2 |
| long shared prefix | 11.7 | 106.0 | **29.3** | 111.7 | 222.5 |
| one key in eight astral | 12.4 | 23.4 | 27.8 | 23.9 | 93.8 |
| `word_count`'s keys | 7.3 | 12.0 | 22.4 | **12.4** | 44.0 |
| `Array.sort`, 2,000 identifiers ×100 | 3.5 ms | 22.6 | **7.1** | 22.6 | 45.0 |

No candidate is better on every shape: `lift` is 1.8× faster on short keys that
differ early and 3.8× slower on shared prefixes. `bounded` was meant to get
both and got neither. **§T13's choice stands.** The 21 ms in `word_count` is
the price of the shape a compiler's `Dict String` holds, and nothing here
changes that. This is not an item.

## JS4 · Flat constructors are D443's finding again

Core's `Dict` node is `RBNode_gren_builtin { color, key, left, right, value }`,
one field that is a record. The fork emits it as two objects,
`{ $: 'RBNode_gren_builtin', a: { color: …, key: …, … } }`, and stock emits
the same. D443 made it one tuple on the BEAM and took `map_sum` from 1.24–1.30×
to 0.76–0.78× Erlang (§TT15.5).

`plain/flat-nodes.js` asks the question on node. A red-black insert and fold of
200,000 keys, median of 7, three runs:

| | nested (today) | flat |
|---|---|---|
| ms | 72.2, 75.1, 73.2 | 52.5, 52.4, 53.3 |

**1.4× on the tree alone**, before GC, which is 12–18% of the `Dict` profiles in
§JS1. That is hand-written JavaScript, not the fork's output. The emitted gain
is unmeasured until it is built.

**JavaScript is the easier place to do it.** On the BEAM, D443 moved D367's
promise about what Erlang sees and five Erlang files that read the old shape.
On JavaScript, D192 already says an extern may not read a constructor or a
record. Nothing in `core`'s or `node`'s `src/Ext/*.js` and no helper in
`Generate.CoreJS` reads one: checked by searching them for `.a.` and `.$ ===`,
none. So the change is inside the backend: `Geng.Beam.Flat`'s rule (a
constructor whose one field is a closed record) applied to the JS emitter's
constructor expressions and patterns.

## JS5 · Smaller gaps M2 closed on the BEAM only

- **A crash names JavaScript lines.** On the BEAM every form carries a `-file`
  attribute and a crash names `package/Module.geng` and a row (§BM21). On node,
  a default build's `RangeError` names `app:937:12`. With `--sourcemaps` and
  `node --enable-source-maps` it names `Crash:9:8`, the module without its
  directory or extension, for a bundle 3.0× the size (97,798 B against 32,771).
  `geng run` passes `sourcemaps = False` and runs `node` without the flag, and
  no gate builds with `--sourcemaps` (`m2-seam.md` §DS6.2). What a JS build
  should do by default is a question, and so is naming the file as C5 and
  §BM21 do.
- **A ticker into a closed source runs until the program ends.** D430's rule is
  that `emit` into an ended source answers `closed`, so `Time.every`'s ticker
  stops. On JavaScript `_SourcePrim_emit` answers nothing and `Time.every`'s
  `setInterval` ignores it, so a timer whose source was closed without
  `Time.cancel` fires, and is dropped, until `main` ends. F4 records "on
  JavaScript … `emit` answers nothing". A JS extern author therefore cannot
  write what D430 lets an Erlang one write. This was found by reading
  `Prim.hs` and `Time.js`, and is not measured. The fix is `emit` answering
  `closed` after a close, and the ticker clearing its interval on that answer.
- **`Task.map` is a node on the BEAM and `andThen` on JavaScript** (D477).
  `bench/tasks`' fold of 300,000 `map2`s, a fifth slower since the scheduler
  moved (`open-items.md`), is the case to measure it against.

Not transferring, and why:

- D467's deadline scan, D468's scheduler state and D480's closure per call are
  the BEAM runtime's own structures.
- D474's range analysis removes a wrap that costs 1.9× on the BEAM and is one
  `| 0` on node, where `fib` is already even with stock.
- D412's kept values: a JS program's top-level values are computed once at
  load.

## JS6 · Questions for Gilbert — *answered 2026-09-26, §JS7–§JS11*

1. **Float nested `let`s after `Inline` (§JS2 way 1)?** *Recommendation: yes,
   before M3.* The inliner is a win on node only where it leaves no block, it
   is a 17% loss on the one real program measured, and C at M3 meets the same
   shape. It is to be held by `fmt --check`'s 4.2 s against 4.9 s, the
   bundle's `}();` count, and `core-golden`, whose Core it moves. §JS2 way 2
   is to be measured after it, not before.
2. **A `js` row for `String.split` (§JS3.1)?** *Recommendation: yes.* It is
   one line of JavaScript, stock's own answer, and the BEAM already has the
   `erlang` row beside the same Geng body.
3. **D443's flat constructors on JavaScript (§JS4)?** *Recommendation: yes,
   after 1, measured by `map_sum` and `word_count` against stock.* No boundary
   moves on this platform.
4. **The two parity gaps in §JS5: source maps by default, and `emit`
   answering `closed` on JavaScript?** *Recommendation: `emit` yes, since it is
   F4's contract made the same on both runtimes. Source maps: register them
   for M7's review of the command (D439) and do not change the default now*,
   since the size cost is 3× and no program has asked.

Gilbert took all four recommendations on 2026-09-26 and asked that `split` be
shown to be right for characters above U+FFFF. §JS7–§JS11 are what they
became: compiler d580d03e and core b8c9090, measured there.

## JS7 · D483: what the inliner leaves on JavaScript

**D483 · A `let` in a `let`'s right-hand side or a `case`'s scrutinee is floated
out by a Core pass after `Inline`; the inliner substitutes a lambda argument
used once and makes `x |> f a` and `f a <| x` the one call; and the JS backend
writes a block of only `if`s and `return`s as a conditional expression.**

§JS2's recommendation was the first of these. Built and measured, it took the
formatter from 4.93 to 4.73 s and no further, so the survey's premise, that the
functions made for `let`s were the cost, was only partly right. Each of the
other three was found by reading the profile and the emitted code after the
one before:

| change | why | front end: `}();` | `geng fmt --check`, best of 5 |
|---|---|---|---|
| before | | 7,988 | 4,882–5,006 ms |
| `Core.Pass.Float` | the inliner's `$nK` `let`s nested in right-hand sides, and in scrutinees (the backend's `$mK`) | 3,029 | 4,709–4,749 |
| `conditional` in `codeToExpr` | `p1 \|\| p2` inlined from `Basics.or` is a `case` in a record field of `String.Parser.Advanced.map2`, a function made per parse step | 2,600 | 4,679–4,699 |
| a lambda argument used once is substituted | `f <\| \s -> …` inlined bound the lambda to a `let` and called it through the variable, which §TT18's fold cannot see | 2,635 | 4,605–4,666 |
| `\|>` and `<\|` are the call they spell | `x \|> f a` inlined bound the partial application `f a` to a `let` and called the closure, where the JS backend has always emitted `f(a, x)` | 2,596 | 4,619–4,627 |

**Every one keeps evaluation order.**

- `Float` moves only a binder bound once in its whole top-level definition, so
  a wider scope captures nothing.
- A lambda is a value, and a candidate's body has no lambda of its own for the
  one use to sit under.
- `<|` keeps its order. `|>` is folded only when the moved value or the
  partial application's arguments are free of effects.
- A conditional expression is the block it replaces, since the block binds
  nothing.

The pipe fold is in Core, so the BEAM gains it too.

**What is left, measured.** With all of it and the rest of this section's
changes, the formatter is 4,631–4,689 ms against 5,000–5,006 before (7%
faster), and the bundle 4,161,759 B against 4,546,869. The same build without
`inline` is 4,141–4,165 ms. So **the inliner still costs the formatter 12% on
node**. The bisect over its 1,462 candidates, with a temporary list of which
may be inlined, found no one responsible:

- core's 793 candidates on their own cost 190 ms, the rest 60, and every
  halving below 99 candidates fell inside the ±100 ms the runs vary by;
- a size limit of 2 costs nothing, and 3 (which admits `apR`'s `f x`) and
  everything above it cost 150–400 ms;
- a limit of 0, which leaves the folds on and inlines nothing, is as fast as no
  inlining at all;
- four times the input keeps the gap at 11.5%, so it is not warm-up;
- the inlined build optimizes 1,732 functions against 1,172 and deoptimizes
  154 times against 134.

It is spread across the program, and the likeliest reading is that V8 already
inlines what the pass copies and does worse with the larger functions. The
micro-benchmarks still gain (§JS11). The item is registered with these numbers
rather than decided here: turning the inliner off on JavaScript trades `fib`'s
and `map_sum`'s gains for the formatter's, and that is Gilbert's call.
*Decided 2026-09-27: off on JavaScript, D487 (§JS12).*

## JS8 · D484: `String.split` on JavaScript

**D484 · `String.split` has a `js` row: `string.split(sep)` for a non-empty
separator and `Array.from(string)`, which walks codepoints, for the empty one,
beside the `erlang` row and the Geng body.**

**Astral characters are right by construction, and the corpus holds it.** A
`String` holds no lone surrogate on the fork (D209: `Char.fromCode` refuses one,
`Json.Decode.string` makes one U+FFFD, and every extern's `String` result is
checked with `isWellFormed`, which `node` has had to pass since its last kernel
file became an extern). So a separator begins and ends on a whole codepoint and
cannot match half of a pair. D160's guard in `_Str_find`, which the Geng body
uses, never rejects a match of a well-formed separator. JavaScript's `split` is
wrong only for the empty separator, which cuts a pair (core#163), and that case
goes to `Array.from`.

`accept/string-split-astral` holds it: 15 rows, each piece shown as
codepoints. They cover:

- an astral separator at both ends, doubled, overlapping, longer than the text
  and the whole text;
- U+1F600, U+1F601 and U+1F602, which share their high surrogate, as separator
  and text;
- U+D7FF and U+E000 beside the separator;
- U+10FFFF in a separator of two characters;
- an ASCII separator between astral characters;
- the empty separator over astral characters;
- `join` of `split` giving the text back.

It passes on all seven fork targets. `geng-hs-bodies` compiles the Geng body
in place of the row, so the two are held to the same answers. Stock diverges
on the two empty-separator rows alone, which is core#163 again. Every stock row
with a non-empty separator agrees, which is this section's argument run on
stock's own `split`.

Measured (`bench/js-languages`): `split` 18.2–18.3 → 8.4–8.8 ms a round, and
`word_count` down with it. Stock is 5.4–5.7. **The rest is the extern
boundary**: the row's result goes through `_Extern_Array` and `_Extern_String`,
a copy of the array and an `isWellFormed` per piece, 2.4 ms over 200,000
pieces. The raw patch was 6.2 ms. Whether a `core` row's result is checked at
all is F3's rule and not this change's, and it is registered.

## JS9 · D485: flat constructors on JavaScript

**D485 · A constructor whose one field is a closed record, in a type of more
than one constructor, is `{ $: tag, f1: …, fn: … }` on JavaScript, the record's
fields beside the tag: `Geng.Beam.Flat`'s rule (D443).**

In `Generate.CoreJS`:

- `ctorEntries` gives such a constructor its field names.
- `ctor` builds it straight from a record written out in place, and copies the
  fields from any other record.
- `match` reads a record pattern's fields off the constructor itself, and
  builds the record back only for a name that binds it whole.

The runtime's own types are left alone, as on the BEAM. So is a
one-constructor type, which `--optimize` already unboxes to its payload. No
extern reads a constructor (D192, checked in §JS4), so nothing outside the
backend moves.

**`--optimize` found one thing.** Its field table is the program's field set,
and a flat constructor's definition names every field of its record, including
fields the program never writes: four cases (`core-crypto`, `json-test-suite`,
`node-childprocess-spawn`, `string-index-surrogate-half`) stopped on `Map.!`.
`CoreJS.fieldNames` adds the flat records' fields. The corpus under
`--optimize` is 211 passing and 2 skipped. **No gate runs `--optimize`**; that
is registered.
*Decided 2026-10-10 as D659 (`m3-sweep.md` §SW32.2): `--optimize` is a gate.
Not built.*

Measured: `map_sum` 65.4–66.5 → 58.6–59.5 ms a round (stock 78.3–78.7), and
`word_count` with the rest of §JS7–§JS8 149–150 → 126–128 (stock 105).

## JS10 · D486: `emit` answers `closed` on JavaScript

**D486 · On JavaScript an extern's source handle's `emit` answers `'ok'`, or
`'closed'` once the source is closed, and `Time.every`'s ticker clears its
interval on `'closed'`: F4's rule as the BEAM keeps it (D430).**

A program is one tree on JavaScript, so a source ends when it is closed.
`accept/time-every-closed-source` starts a ticker, reads one tick, closes the
source without cancelling the timer, and waits on a source nothing emits into.
With the ticker stopped, node's event loop empties and D263 reports the stall
with status 1. Without it the interval kept the loop alive and the program
hung, which the case showed with the old `Time.js` put back (timed out). It
passes on the six JavaScript fork targets. The BEAM stops its ticker too, but
has no stall to report (D372), so it is recorded as a hang there, as
`main-stalled-exit-status` is.

## JS11 · Where the benchmark stands

`bench/js-languages/run.sh 7`, twice, milliseconds a round. The no-`inline`
column keeps the float pass now:

| workload | Geng | Geng, no `inline` | stock Gren | plain JS | Geng ÷ stock, §JS1 → now |
|---|---|---|---|---|---|
| `fib 32` | 15.0–15.5 | 19.0–19.3 | 13.7–13.8 | 15.4–15.6 | 1.09 → 1.11 |
| `map_sum 200000` | 58.6–59.5 | 66.3–66.6 | 78.3–78.7 | 13.8–14.2 | 0.84 → 0.75 |
| `split` | 8.4–8.8 | 8.4–8.9 | 5.4–5.7 | 6.7–6.9 | 3.4 → 1.55 |
| `word_count` | 125.7–127.7 | 120.5–121.8 | 105.4–105.6 | 14.0 | 1.41 → 1.20 |

Source maps by default, §JS6's fourth question's other half, are registered for
M7's review of the command (D439) and not changed.


## JS12 · D487: no inliner on JavaScript

**D487 · `inline` is not among JavaScript's default passes. The BEAM keeps it,
and so do the targets not yet built, until their own measurements say
otherwise. A `GENG_CORE_PASSES` list that names it still runs it on
JavaScript.**

Gilbert's decision, 2026-09-27, on §JS7's question. Keeping the inliner on
JavaScript, even at a smaller size, would need benchmarks better than four
micro-workloads and one real program, and those are not worth building now.
What the evidence says is enough to choose:

- the one real program, the compiler's own front end, is 12% slower with it;
- the workloads it helps (`fib`, `map_sum`) are small hot loops, the one shape
  V8 already inlines;
- it was built for the BEAM (D442), where nothing else inlines across modules.

It can be looked at again when there are better benchmarks.

*Looked at again 2026-10-20 (`m3-js-inline.md`, D791–D796): D487 stands for
this inliner, and JavaScript runs a narrow one in its place, `inlinematch`
(D792), with the backend writing a `let`'s block as statements (D793).*

`Core.Pass.run` takes the target, and its `defaults` list for `Target.Js` is
the others' less `inline`. `Core.Dump.corePasses` is now `Nothing` when the
variable is unset, so a named list means the same on every target. D483's
float pass, lambda-argument substitution and pipe fold stay on for JavaScript.
The pipe fold is in `Core.Pass.Inline`, so it goes with the inliner, but
without it the JS backend emits `x |> f a` as the call `f(a, x)`, as it always
has.

**Measured**, compiler at the commit that builds this, node v22.22.3:

| | default passes (no `inline`) | with `inline` (as before) |
|---|---|---|
| front end bundle | 3,400,130 B | 4,161,759 B |
| functions called in place (`}();`) | 564 | 2,595 |
| `geng fmt --check`, the same 74 files, best of 5, twice | 4,172–4,188 ms | 4,579–4,663 ms |

Both answer the same bytes, and the build with `inline` is byte-identical to
the `app` it replaced. `bench/js-languages/run.sh 7`, twice, now builds its
second column *with* `inline`:

| workload | Geng | Geng with `inline` | stock Gren | plain JS | Geng ÷ stock, §JS11 → now |
|---|---|---|---|---|---|
| `fib 32` | 19.1–19.3 | 14.8–15.0 | 13.2–13.8 | 15.5–15.7 | 1.11 → 1.40 |
| `map_sum 200000` | 66.6–66.8 | 58.1–58.5 | 78.0 | 13.6–13.8 | 0.75 → 0.85 |
| `split` | 8.8 | 8.5–8.6 | 5.3–5.7 | 6.7–6.8 | 1.55 → 1.6 |
| `word_count` | 121.6–121.8 | 125.1–125.4 | 103.3–104.0 | 14.2–14.3 | 1.20 → 1.17 |

`fib` is the cost, as §JS7 said it would be: 1.4× stock, where it was even
with it. Why stock's `fib` is faster than Geng's without the inliner has not
been measured. It is registered with the inliner's item.

**The goldens pin every pass.** `harness/core-golden.py` builds with the
`geng-hs` target, which is `js`, so it now names all six passes
(`ALL_PASSES`). `passed/` still pins what the inliner makes for the BEAM. The
corpus on `geng-hs` holds JavaScript's pipeline, which is the same one less a
pass.
`harness/beam.py`'s link check compares its stage against `link/`, so its stage
build names them too. Without that it failed on every case, because one side
had inlined bindings and the other did not. `harness/wire/COVERAGE.txt`'s
post-pass counts are what `js` reads now, with a tenth of the `prim` nodes and
two fifths of the `let`s.

## JS13 · The float pass's count of a name, per path (review-2026-11-21 §8.7, 2026-11-24)

The float pass (D483, §JS2) floats a binder only if it is bound once in its
definition, which is what keeps widening its scope from capturing a read of
another binding of the name. `bound` counted with `Map`'s own monoid, which
keeps the left map's value, so a node's children's counts were not added:
the first child that bound a name set its count. A name bound once in an
earlier sibling and twice under a later lambda, `\x -> let a = (let x = 2
in x) in x`, counted 1, and the inner `x` floated over the lambda's read of
its own: `\x -> let x = 2; a = x in x`, which answers 2. `PassFloatSpec`,
written for review §8.7, found it; no corpus case reaches it, since a name
bound twice on one path is one no source writes and the inliner's `$nK`
names are unique per definition.

Summing the children's counts, the rule as §JS2's argument states it, stops
floats that capture nothing: D934's `$f` bindings of a record's fields,
which repeat a name in sibling scopes, stayed in the right-hand side of the
`let` around them in `String.Ryu`, `String.Parser.Advanced` and `Url`, and
`core-golden` moved for all three. A capture needs the name bound twice on
one path from the definition's root, an enclosing binder and a floated
one; two bindings in sibling scopes cannot capture, since Core's `let` is
sequential and the later floated one shadows the earlier only past where
the earlier one's reads were. So `bound` is now the binders at a node plus
the most any child binds, which is the count on the worst path: the capture
case stays, the siblings float, and the Core the corpus emits is the same
as before.

`tests/Core/PassFloatSpec.hs` holds both, and the per-path count's doc
comment says why.

## JS14 · A pipe's operands in the order they are written (review-2026-11-21 P4, 2026-11-25)

`x |> f a` runs `x`, then `f` and `a`, as `Basics.apR x (f a)` takes its
arguments; `f a <| x` runs `f` and `a`, then `x`. The JavaScript backend
wrote `x |> f a` as the call `f(a, x)` (`basicsCall`, through `apply`),
which runs `x` last. `FoldSpec.flatten` and `Inline.pipe` make the same call
in Core for a function they reach, and bind `x` first unless the move
cannot be seen, so only a function they leave was wrong: a pair of
globals that call each other, a `let`'s recursive function, an extern.
There, which `Debug.log` line came first, and which of two crashes was
reported, differed from the BEAM's and the C's.

`basicsCall` now flattens the pipe only as `FoldSpec.flatten` would
(`pipeFlat`): when `x` is a value, or the function's head and every
argument before `x` are (a variable, a literal, a global, a lambda).
Otherwise it calls `Basics.apR`, whose arguments JavaScript runs in their
order. `corpus/accept/pipe-evaluation-order` logs each operand through
those three kinds of function and a chain of two pipes: every JavaScript
target but `geng-hs-mono` ran them out of order before, and every target
runs them as written now. Stock Gren runs them out of order too
(`A2(f, a, x)`), its `divergence.txt`: the order is Geng's decision.

## JS15 · A link with a hole in it is refused (review-2026-11-21 B4, 2026-11-25)

The link records each name reachable code refers to that no Core module
binds (`_progMissing`), and a value among them, not a kernel's function or
a `Debug` value, is a fault of lowering: every value a program names is a
binding, a constructor, a datatype or an extern. It was recorded and the
program emitted, holes and all. Now `Generate.linkCore` stops the build
with an internal error naming each value and what wanted it
(`Core.Program.holes`, held by `ProgramSpec`), and the Geng backends'
link does the same (`Geng.Core.Link.complete`, called by the C and BEAM
builds). All 490 of `harness/core-golden/link`'s summaries record none, so
no case moves; what it turns into a refusal is the next lowering bug, and a
stale artifact of the kind B1 and B3 were.
