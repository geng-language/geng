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
  `gren-lang/core` 7.4.2, and written as plain JavaScript (§JS1);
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

## JS6 · Questions for Gilbert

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
