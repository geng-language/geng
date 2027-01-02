# The conformance corpus

One suite that every Geng backend must pass, so that "supported platform" has a
definition rather than a vibe. `DESIGN.md` §8.

## Why it exists before the fork does

Every case records what **stock Gren** does with it, and for four of them that
recording is stock's own wording rather than a note — `reject/polymorphic-recursion`
and the three `reject/main-*` cases, whose `case.json` says
`"error-recorded-for": ["stock-gren", "geng-hs"]`. `DESIGN.md` §9 argues the
baseline is only trustworthy if it predates the fork, so entries are recorded
against a stated stock compiler version and re-checked when that version moves.

## Layout

| Path | Meaning |
|---|---|
| `reject/<name>/` | Must **fail** to compile. |
| `accept/<name>/` | Must compile and run; output compared across every backend. |
| `interop/<name>/` | A library build called from Erlang: the modules `geng make` is given, a `driver.erl`, and what it prints (`harness/beam.py`, `docs/m2-interop.md` §EI13); or a `beam` program with a `main.txt` and its arguments, environment and status (§EI15). |
| `resolve/<name>/` | A sequence of `geng` runs against prepared git repositories: what was fetched, what `geng.lock` says, and what was refused (`harness/resolve.py`). |
| `browser/<name>/` | A `runtime = "browser"` application, loaded as a page and as a script in Chromium, Firefox and WebKit; what the page shows, with its errors, is `expected.txt` (`harness/browser.py`, `docs/browser.md` §BR8). |
| `ast/<name>/` | Modules under `src/` and what `geng generate ast --report=json src` answers: exit status, trees and reports, as `expected.json` (`harness/docs.py`, `docs/generate-ast.md` §GA4). |
| `proto/` | `.proto` files for `geng generate protobuf` (`harness/proto.py`). |
| `refine/<name>/` | An application's `src/` and the refinement checker's report of every goal and the errors it refuses with (`harness/refine.py`). |
| `own/<name>/` | An application's `src/`, the ownership checker's errors and its lines for the case's own modules, each case built cold and warm (`harness/own.py`, `docs/m4-own.md` §OW27). |

A case is source and expectations, not a project: `src/`, `case.json`,
`expected.txt`, and an optional `divergence.txt`. The harness generates the
project shell around it, so the package pins live in one place
(`harness/run.py`) rather than once per case, and so an accept case's source
stays free of any platform package — the BEAM and native targets have no
manifest to pin.

`harness/README.md` has the full layout, the `case.json` keys, and what a
`divergence.txt` means.

One case is **generated** rather than written: `accept/graphemes` is
`GraphemeBreakTest.txt` for the pinned Unicode version, and
`scripts/unicode-tables.py` writes both its source and its `expected.txt` from
that file (`case.json` says so in `generated-by`). That is not a hole in D68 —
the file is the published specification of the algorithm and nothing is captured
from a run — and `./scripts/unicode-tables.py --check` is what says the case
still matches it (`docs/m1b-str.md` §T19.2).

Seven more, `accept/expression-shapes-<form>`, are each expression form at each
type shape, written by `scripts/expression-shapes.py` with their expectations,
which the script states rather than captures. `run.py` runs its `--check`
first, so a case edited by hand fails the gate (`docs/m4-test-gaps.md` §TG6.8).

## Running it

```bash
./harness/run.py                     # every target this machine can run
./harness/run.py -t stock-gren -j 8
```

## Entries

The table is the index; each case's `case.json` says what decision it backs.
`A`, `C`, `D` and `U` numbers are `docs/arithmetic.md`, `docs/core.md`,
`docs/open-items.md` and `docs/unicode.md`; a bare `§G` is `docs/m1b-classes.md`.

| Case | Backs | State against stock Gren |
|---|---|---|
| `reject/polymorphic-recursion` | D9 | rejected, error text recorded |
| `reject/main-bad-type` | C19, D85 | rejected, error text recorded |
| `reject/platform-worker` | D271, D273, D278 | stock compiles it, so it needs `no-platform` and stock skips it |
| `reject/main-in-a-cycle` | C19, D85 | rejected, error text recorded |
| `reject/class-third-party` | `classes.md` §8.3, §8.4 | rejected — but as a parse error, since `class` is an ordinary identifier there |
| `reject/higher-kinded-class` | `classes.md` §5, §8.3 | rejected — likewise |
| `reject/instance-third-party` | `classes.md` §8.3, §8.4, §8.5 | rejected — likewise, `instance` being an ordinary identifier |
| `reject/ambiguous-beside-a-number` | `classes.md` §0; D494; `m3-native.md` §NA18 | skipped on stock — needs classes. Compiled on the fork before D494, when an undetermined variable took the default of a numeric one that shared its name |
| `reject/constraint-unknown-class` | D111 | rejected — likewise, `=>` not being in its type grammar |
| `reject/derive-transparent` | `classes.md` §2.5, §8.1 | rejected — likewise, `@derive` not being an attribute there |
| `reject/eq-without-derive` | `classes.md` §2.5, §8.5 | rejected — but as a naming error, stock having no `eq` |
| `reject/eq-on-a-function` | `classes.md` §2.3, §8.5; §G39 | skipped on stock — it compiles `f == g` and crashes at run time |
| `reject/debug-tostring-removed` | `syntax.md` S8; D16, D66; §G45 | skipped on stock — `Debug.toString` is a name it has |
| `reject/debug-log-at-a-function` | D158; `syntax.md` S8; `classes.md` §2.3; C13; §G46 | skipped on stock — its `Debug.log` has no constraint, so it compiles there |
| `reject/instance-context-not-discharged` | `classes.md` §2.3, §8.5; §G23.6, §G26 | skipped on stock — needs classes |
| `reject/method-at-unconstrained-variable` | `classes.md` §1.1, §8.2; §G26 | skipped on stock — needs classes |
| `reject/method-at-a-numeric-variable` | `classes.md` §0; §G28, §G32 | skipped on stock — needs classes |
| `reject/num-constraint-violated` | `classes.md` §1.2; §G21.3, §G32 | skipped on stock — needs classes |
| `reject/prim-outside-core` | C13; `m1b-int.md` §I4, §I10 | rejected — but as a parse error, `@` starting no declaration there |
| `accept/int-division-by-zero` | A3 | passes |
| `accept/int-remainder-by-zero` | A3, A11 | skipped on stock — needs classes; **closed in the fork** (D145, `m1b-int.md` §I12). It *was* the `NaN`-in-an-`Int` divergence, and lost that column when `remainderBy` moved module |
| `accept/int-mod-by-zero` | A3, A11 | skipped on stock — needs classes; **closed in the fork** (D145). It *was* the crashes-and-exits-0 divergence, for the same reason |
| `accept/pow-negative-exponent` | A7 | diverges — `0.5` and `Infinity` in an `Int`; **closed in the fork** (D145). It kept its stock column where the two above lost theirs, because `^` is an operator |
| `accept/shift-count-saturates` | A4, A5, A10 | diverges — JavaScript masks the count to five bits, and `shiftRightZfBy 0 -1` is `4294967295` in an `Int`; **closed in the fork** (D145) |
| `accept/random-is-the-documented-pcg` | A4, A5, A6; §I12.5 | diverges — stock's `peel` multiplies in float64 and loses PCG's low bits, so its generator is not the algorithm it cites. Reported as [core#146](https://github.com/gren-lang/core/issues/146) |
| `accept/int64-narrow-range` | D2, A6, D474 | agrees on every backend; `erlc` refused it (`m2-beam-toptier.md` §TT45.1) |
| `accept/int-wrapping` | D2, A6 | diverges — `Int` is a double; **closed in the fork** (D144, `m1b-int.md` §I11) |
| `accept/float-eq-total` | A2 | diverges — `Ord Float` is not antisymmetric; **closed in the fork** (D131, §G29) |
| `accept/float-nan-dict-key` | A2 | diverges — a NaN key makes `Dict` lose entries it still lists; **closed in the fork** (D131, §G29) |
| `accept/eq-at-a-primitive` | `classes.md` §2.1, D142 | passes — the five primitive `Eq` instances, `Char`'s dev-mode box included |
| `accept/eq-at-a-record` | `classes.md` §2.1, §8.5; §G38 | skipped on stock — needs classes |
| `accept/eq-at-a-dict` | `classes.md` §2.5, §7; §G41 | skipped on stock — needs classes |
| `accept/derive-implicit` | `classes.md` §2.1, §2.5, §8.5; §G37 | skipped on stock — needs classes |
| `accept/derive-abstract` | `classes.md` §2.1, §2.5, §8.1, §8.5 | skipped on stock — needs classes |
| `accept/derive-parameterized` | `classes.md` §2.1, §8.1; §G26 | skipped on stock — needs classes |
| `accept/derive-ord` | `classes.md` §2.1, §2.2, §2.3, §7; §G42 | skipped on stock — needs classes |
| `accept/inspect-format` | `representation.md` R5, R6; §G43 | skipped on stock — needs the `Inspect` module |
| `accept/inspect-core-types` | `classes.md` §2.1; `representation.md` R5; §G44 | skipped on stock — needs the `Inspect` module |
| `accept/inspect-floats` | `representation.md` R5, R6; `m1b-ryu.md` §Y3, §Y4, §Y6 | skipped on stock — needs the `Inspect` module |
| `accept/instance-recursive` | `classes.md` §8.5; §G22.2, §G29 | skipped on stock — needs classes |
| `accept/constrained-function` | `classes.md` §1.1, §8.2; §G26 | skipped on stock — needs classes |
| `accept/inferred-constraint` | `classes.md` §0, §1.1; §G33 | skipped on stock — needs classes |
| `accept/closed-class-constraint` | `classes.md` §1.2; §G32, §G34 | skipped on stock — needs classes |
| `accept/defaulting` | `classes.md` §0, §0.2; §G28 | skipped on stock — needs classes |
| `accept/append-class` | `classes.md` §4; §G34, §G35 | skipped on stock — needs classes |
| `accept/char-astral` | C8 | passes |
| `accept/char-fromcode-invalid` | C8; `m1b-str.md` §T12 | passes on the fork; skipped on stock, whose `Char.fromCode` cannot fail (`char-fromcode-maybe`) |
| `accept/char-compare-codepoint-order` | C8; D8; `m1b-str.md` §T12.7 | diverges on stock alone — a `Char` there is a one-character string, so `compare` orders UTF-16 code units and every astral character sorts below U+E000–U+FFFF. `core#143`'s defect, one character wide |
| `accept/char-predicates-ascii` | U2 | passes |
| `accept/string-literal-codepoints` | C8 | diverges — a `\u{FFFF}` literal comes out as a surrogate pair; **closed in the fork**, stock waits on `compiler#384` |
| `accept/string-compare-codepoint-order` | D8 | diverges — `compare` orders UTF-16 code units |
| `accept/string-index-units` | D8; C13; `m1b-str.md` §T2 | diverges — `firstIndexOf`, `lastIndexOf` and `indices` answer in UTF-16 code units while every consumer of an index takes codepoints. Reported as [core#148](https://github.com/gren-lang/core/issues/148) |
| `accept/string-case-mapping` | U2 | diverges — JS case mapping, not `unicode.md`'s |
| `accept/graphemes` | U2; D8; `m1b-str.md` §T19 | skipped on stock, which has no grapheme API; green on the fork. `GraphemeBreakTest.txt` for the pinned Unicode version, 766 lines, **generated from the file** by `scripts/unicode-tables.py` — both the source and `expected.txt` |
| `accept/grapheme-api` | U2; D8; `m1b-str.md` §T19.2 | skipped on stock; green on the fork. What a file of boundaries cannot ask: the empty string, `graphemeLength`, `foldlGraphemes`, and that the clusters join back |
| `accept/string-trim-whitespace` | U2 | diverges — JS `WhiteSpace`, not `White_Space`; and `words ""` is one empty word there, reported as [core#151](https://github.com/gren-lang/core/issues/151) |
| `accept/identifier-keyword-prefix` | D86 | passes |
| `accept/partial-application` | C3 | passes |
| `accept/pattern-shapes` | C4 | passes |
| `accept/record-nothing-fields` | D494; `m3-native.md` §NA3, §NA18 | passes; its subject is the types in its Core, which `core-golden.py` pins with them (`"core-types"`) — two `Nothing`s in one record were one variable there |
| `accept/refinements-checked` | D805, D827, D829–D835; `m4-refine.md` §RF24 | skipped on stock (`refinement-syntax`); every goal is proved, a top-level array's length among the facts, and the program runs on every target with its refinements erased |
| `accept/meant` | Dnene55; `m4-refine-t1.md` TO23 | skipped on stock (`refinement-syntax`); `meant` marks on a branch, a parenthesized default, a lazy default's body and a `_` written over two lines, with a reason bare and qualified from another module: the program runs on every target, each value its expression's |
| `accept/ownership-marks` | D920, D921, D942–D945; `m4-own.md` §OW21 | skipped on stock (`ownership-marks`); `taken` before an argument's name, with a predicate and without, in a top-level and a `let` signature, and `@affine` on a custom type holding a builder, carried into Core and erased from what runs; `(moved : Int where 0 <= moved)` names an argument `taken` |
| `accept/update-in-place` | D984–D986; `m4-puritty.md` §VA17 | skipped on stock (`builder-set`); 16 rows, each reading a record that holds a builder after an update of it (in a later or earlier argument, in the caller after a call, through a `let`, a pattern's binder, a record that holds it, a closure) or updating one nothing reads again (a loop, an inlined call, a swap of two fields): what a copy answers, on every target, with the pass marking some in place and copying the rest |
| `accept/drop-builder` | D1026; `m4-free.md` §FR11 | skipped on stock (`builder-set`); 7 rows, each a record holding a builder that the native drop pass drops where it is read last (then another allocated over it, in a loop, a parameter every caller hands over last) or must not (a borrow of an element read after, a builder frozen into an array read after, a record a closure captures, a record handed `taken` on): what no drop answers, on every target, including `geng-c-gc` |
| `accept/drop-owned` | D1031, D1032; `m4-owned-pages.md` §OP13 | skipped on stock (`builder-set`, `bytes-owned`); 9 rows of `Bytes.Owned` values and the records, arrays and builders that hold them, each dropped natively where it is read last (bare, a record's fields, an array's elements whole and after `Array.takeFirst`, a builder's elements in a record, two ranges copied out first, shortened in place) or not (a borrow of an element's bytes read after the array), and owned bytes copied out as `Bytes` read after the drop: what no drop answers, on every target, including `geng-c-gc`, where the borrow's row answered 0 before D1032's fix to the walk |
| `accept/bracket-release-on-failure` | D57 | skipped on stock — `Task.bracket` is the fork's `core` |
| `accept/bracket-nested` | D57 | skipped on stock — `Task.bracket` is the fork's `core` |
| `accept/concurrent-cancel-waits` | D107 | skipped on stock — `Task.bracket` is the fork's `core` |
| `accept/task-race` | D109, D110 | skipped on stock — `Task.race` does not exist there |
| `accept/task-map2-settled` | D606; `m3-sweep.md` §SW15 | passes — stock's answers are the scope's, which is what the case holds the shortcut to |
| `accept/string-append-shared` | D607; `m3-sweep.md` §SW16 | passes — the rows hold what any target must; natively they hold the in-place writes at both ends |
| `accept/bitwise-primitives` | C13; `m1b-int.md` §I10 | passes — the same answers through stock's kernel |
| `accept/sized-integer-widths` | D2, A3–A6, A10, A11; `m1b-int.md` §I13 | skipped on stock — needs D2's types |
| `accept/sized-to-sized-conversions` | D2, A10, D150, D151; `m1b-int.md` §I14 | skipped on stock — needs D2's types |
| `accept/float-to-integer` | D2, A10, D152; `m1b-int.md` §I15 | skipped on stock — needs D2's types |
| `accept/float32-single-precision` | D2, A2, A8, A9, D149; `m1b-int.md` §I13 | skipped on stock — needs D2's types |
| `accept/annotated-literals` | D358, D359, D154, D86; `syntax.md` S5; `representation.md` R5; `expr-annotation.md` §EA12 | skipped on stock — needs D2's types; `accept/suffixed-literals` until D359 |
| `accept/time-past-2-to-the-31` | D2; `int64-migration.md` M3, M5; `DESIGN.md` §8 item 8; `m1b-int.md` §I19 | skipped on stock — needs D2's types |
| `accept/duration-arithmetic` | `int64-migration.md` M3, M6; D23; `m1b-int.md` §I19 | skipped on stock — needs D2's types |
| `accept/float-bits` | A9, D155, C13; `m1b-ryu.md` §Y11 | skipped on stock — needs D2's types |
| `accept/inspect-float32` | `representation.md` R5, R6; A1, A8; D156; `m1b-ryu.md` §Y14 | skipped on stock — needs the `Inspect` module and D2's types |
| `accept/constrained-binding-monomorphic` | D157; `classes.md` §0.3; D149; `m1b-classes.md` §G50 | skipped on stock — needs D2's types |
| `reject/literal-out-of-range` | D63, D2; `syntax.md` S5; `m1b-int.md` §I20 | skipped on stock — needs D2's types |
| `accept/literal-at-a-type-variable` | D170, D149; `m1b-classes.md` §G49; `arithmetic.md` A6 | skipped on stock — needs classes and D2's types |
| `reject/literal-pattern-at-a-type-variable` | D172, D170, D154; `m1b-classes.md` §G49.7 | skipped on stock — needs classes |
| `reject/literal-pattern-at-a-float` | D172, D154; `m1b-classes.md` §G49.7 | skipped on stock — needs classes; stock refuses it too, as a type mismatch |
| `reject/negative-literal-pattern` | D86; `syntax.md` S5; `m1b-int.md` §I20 | rejected by both parsers, error text recorded |
| `reject/binding-used-at-two-widths` | D157; `classes.md` §0.3; `m1b-classes.md` §G50 | skipped on stock — needs D2's types |
| `reject/recursive-value-at-two-types` | D157; review-2026-11-21 T1; `m1b-classes.md` §G50.1 | skipped on stock — needs classes. A value with no argument patterns that recurses is monomorphic too |
| `reject/destructured-value-at-two-types` | D157; review-2026-11-21 T1 | skipped on stock — needs classes. A destructured value is monomorphic |
| `reject/dependency-missing-import` | `m2-beam-toptier.md` §TT37; `docs/upstream/compiler-dependency-failure-says-nothing.md` | skipped on stock (`task-main`); stock rejects it as `example/lib 1.0.0` and an empty note, naming no module |
| `reject/host-export-does-not-cross` | D619, D620, D623; `ffi.md` F2; `m3-embed.md` §EM15 | skipped on stock (`classes`, `toolchain-core`); a library's export with a type variable, a constraint, an open record or a `Task`, each named, and the wrapper beside them accepted |
| `reject/host-main` | D619, D622; `portable-core.md` P8 | skipped on stock (`toolchain-core`); a library has no `main`, refused at the `main` |
| `reject/host-nothing-to-export` | D619, D622 | skipped on stock (`toolchain-core`); a library whose module exposes no value |
| `reject/refinement-not-proved` | D799, D805, D829, D830, D833; `m4-refine.md` §RF24 | skipped on stock (`refinement-syntax`); the checker refuses five goals it cannot prove, on every target: a read under too weak a test, a sum that can wrap, a loop counting below 0 and its step, and a read in a lambda passed to `Array.map`; the one it proves is not named. It replaces D819's `refinement-not-checked-yet` and `named-argument-not-checked-yet` |
| `reject/refinement-names` | D814, D821; §RF17 | skipped on stock (`refinement-syntax`); a predicate names only its signature's arguments, a result only in its own predicate and a callback's arguments only in the callback's, each name once, and a name nothing reads is refused |
| `reject/refinement-content` | D808, D822; §RF17 | skipped on stock (`refinement-syntax`); a non-`Int` read directly, a name that is not a measure, a `*` with no literal side and two compared conditions are refused |
| `reject/meant-not-a-fallback` | Dnene55; TO23 | skipped on stock (`refinement-syntax`); a `meant` on a `Just` branch and one as a value of its own: `MEANT IS NOT A FALLBACK`, twice, from the checker |
| `reject/meant-reason-arguments` | TO23 | skipped on stock; a reason that takes an argument: `MEANT REASON TAKES ARGUMENTS` |
| `reject/meant-reason-unknown` | TO23 | skipped on stock; a reason no constructor in scope names: the naming error |
| `reject/meant-no-reason` | TO23 | skipped on stock; `meant` with no reason after it: `MISSING REASON`, a syntax error |
| `reject/meant-reason-without-words` | Dnene55; TO24 | skipped on stock; a reason with no doc comment on its variant, named by two `meant`s: `REASON WITHOUT WORDS`, once |
| `reject/refinement-type-errors` | D822, D823; §RF17 | skipped on stock (`refinement-syntax`); a predicate that is not a `Bool`, an `Int` under `&&` and a measure of the wrong type, one of them of an enclosing signature's argument, are type errors |
| `reject/refinement-enclosing` | D821, D823; §RF17.5 | skipped on stock (`refinement-syntax`); a `let`'s predicate reads only an enclosing signature's arguments, not its result or a callback's argument, gives no name one around it gives, and an argument no `let` reads is still unused |
| `reject/refinement-misplaced` | D816; §RF17 | skipped on stock (`refinement-syntax`); a refinement as a type's argument, a record field and an expression annotation is `MISPLACED REFINEMENT` |
| `reject/taken-misplaced`, `reject/taken-misplaced-alias` | D920, D943; `m4-own.md` §OW21 | skipped on stock (`ownership-marks`); `taken` on a result, on a callback's argument and in a type alias is `MISPLACED TAKEN` |
| `reject/moved-retired` | Dnene18; `m4-own.md` §OW38 | skipped on stock (`ownership-marks`); `moved`, the mark's word before Dnene18, is refused with what to write |
| `reject/affine-misplaced` | D921, D944; `m4-own.md` §OW21 | skipped on stock (`ownership-marks`); `@affine` on a type alias is refused by both parsers |
| `reject/refinement-misplaced-alias`, `reject/refinement-misplaced-variant` | D816; §RF17 | skipped on stock (`refinement-syntax`); in a type alias and on a variant's argument |
| `reject/refinement-float-literal` | D808, D815 | skipped on stock (`refinement-syntax`); rejected by both parsers, `BAD REFINEMENT` at the float |
| `reject/refinement-operator-outside-grammar` | D808, D815 | skipped on stock (`refinement-syntax`); rejected by both parsers, `BAD REFINEMENT` at the `\|>` |
| `accept/bytes-decode-fail` | D179; `m1b-protobuf.md` §Q4, §Q11 | diverges — `Bytes.Decode.fail` throws past `decode` and the program dies printing nothing, exit 0. Reported in `docs/upstream/core-bytes-decode-fail-crashes.md`, not yet filed |
| `accept/bytes-decode-slice-bounds` | D179; `m1b-protobuf.md` §Q4, §Q11 | diverges — `Bytes.Decode.bytes` on a slice reads on into the parent's bytes. Reported in `docs/upstream/core-bytes-decode-bytes-reads-past-its-input.md`, not yet filed |
| `accept/bytes-decode-length-wrap` | `m4-refine.md` §RF7.4, §RF15 | skipped on stock — needs sized numeric types; stock's `Int` does not wrap, so it would answer `Nothing` as the fork now does |
| `accept/bytes-flatten-slices` | D179, D177; `m1b-protobuf.md` §Q4, §Q11 | diverges — `Bytes.flatten` copies a slice from the start of its buffer; [core#137](https://github.com/gren-lang/core/issues/137) |
| `accept/bytes-unsigned-int32` | D184; D2; `m1b-protobuf.md` §Q13 | skipped on stock, which has no `UInt32`; green on the fork. `unsignedInt32` read and written at `UInt32`, where it had answered an `Int` holding `4294967295` |
| `accept/bytes-eq-inspect` | D184; `classes.md` §2.5; `representation.md` R5; `m1b-protobuf.md` §Q13 | skipped on stock, which has no classes; green on the fork. `Bytes` compares by content, a slice equal to a copy, and `inspect` is `Bytes [10, 20, 30]` |
| `accept/protobuf-wire` | D181; D183; `packaging.md` K5; `m1b-protobuf.md` §Q13 | skipped on stock, which cannot build `geng/protobuf`; green on the fork. 57 rows: every proto3 scalar at its edges, and the lone values a reader refuses |
| `accept/protobuf-messages` | D175–D177; D180–D183; `packaging.md` K5; `m1b-protobuf.md` §Q2, §Q13 | skipped on stock, likewise. 54 rows over a module written by hand in K5's generated shape: proto3's decoding rules, unknown fields kept and written back, malformed input refused, and `canonical` against §Q2's table |
| `accept/json-kernel-edges` | D212–D218; `m1b-json.md` §O2, §O11, §O12 | diverges — 226 rows over every `Json` function, recorded against `Json.js` before the port; 61 moved when `Json` became Geng, each by a decision, and stock keeps the old answers, four of them stock defects reported for review |
| `accept/json-deep` | D216; `m1b-json.md` §O6, §O12.5 | diverges — stock's `JSON.stringify` runs out of stack; so do `geng-hs-nopasses` and `geng-hs-spec`, which leave out the tail-call pass that makes the parser a loop. 100,000 levels parsed, encoded and parsed back |
| `accept/array-length-past-tuple` | review-2026-11-21 E2; `m2-beam-toptier.md` §TT44.2 | passes — an array of 17,000,000 elements, a tree on the BEAM, and its length times 127, which wraps on every target |
| `accept/dict-transient-floatin` | review-2026-11-21 P1; `m3-floatin.md` §FI4 | passes — a read of a `Dict` and a `Set` before their in-place update in a loop stays before it |
| `accept/let-signature-beside-inferred` | review-2026-11-21 T2; `m1b-classes.md` §G33 | skipped on stock — needs classes. A `let` signature's type variable and the enclosing unannotated function's are two |
| `accept/large-pointer-literal` | review-2026-11-21 N1; `m3-memory.md` §MM12 | passes — generated; 4,200 records in one literal, allocated old natively and filled under the write barrier |

*Recounted 2026-09-13 with `ls`, when the four rows above were added: **69**
accept cases, **27** rejections and **18** divergence records. None of the four
has a divergence record, because stock skips each of them.*

*Recounted 2026-09-13 with `ls`, when the three `bytes-` rows were added: **65**
accept cases, **27** rejections and **18** divergence records. The paragraphs
below are the earlier counts and are left as they were written; the table had
fallen behind the directory between them.*

Twelve of the fifty-two accept cases diverge from stock, which is the point:
they are the M1b work list written as tests that change colour when the work
lands. *The sentence said ten of thirty-eight and was recounted 2026-09-12 with
the paragraph below.*

*Recounted 2026-09-12, when the thirteen rows above were added — D2's, Ryu's and
D157's cases had been written without being indexed here, which is the one thing
this table is for. There are **fifty-two** accept cases and **twenty-one**
rejections now, and **twelve** divergence records. The eleventh is
`accept/string-index-units`, written 2026-09-12 by D8's survey
(`docs/m1b-str.md` §T2); the twelfth is
`accept/char-compare-codepoint-order`, written the same day by the first step
of the work that survey proposed (§T12.7) — and it is the first case here
written __after__ the fork already answered it, because making a `Char` a
codepoint made `compare` codepoint order without anything asking. **Eight of the
twelve name `stock-gren` alone**, so the fork answers them the specified way;
the four that name every target are `string-compare-codepoint-order`,
`string-case-mapping`, `string-trim-whitespace` and `string-index-units` — D8's
and U2's work, which is what is left of the "six still open" below and what
`docs/m1b-str.md` surveys.*

**Four have changed colour** — `float-eq-total` and `float-nan-dict-key` when
`core` declared `Ord` (D131, §G29), `string-literal-codepoints` when the fork
stopped writing a surrogate pair for a `\u{FFFF}` escape, and `int-wrapping`
when `Num` grew methods and `Int` became 32 bits wide (D144, `m1b-int.md` §I11)
— and their `divergence.txt` now names `stock-gren` alone. **The four still open
on every target** are D8's and D75's Unicode work: `string-compare-codepoint-order`,
`string-index-units`, `string-case-mapping` and `string-trim-whitespace`.
*`accept/char-compare-codepoint-order` is not a fifth colour change: it was
written 2026-09-12 already naming `stock-gren` alone, because the step that
fixed it landed first (§T12.7).* Most of the twelve are not design divergences at
all but stock defects, filed in `docs/upstream/`.

### The class cases

**Twenty-eight of the fifty-five**, sixteen accept and twelve reject, and they
are `classes.md` §8.5's obligations plus what the build turned up on the way.
*The twenty-eight are the count of this section's own set and are left as
written: `"requires": ["classes"]` is on thirty-one of the seventy-three cases
as of 2026-09-12, because D2's arithmetic needs `Num`'s methods and D157's needs
the rule that generalizes them. A case carrying the flag is not a class case; it is a case stock cannot
compile.*
All twelve rejections record their error text for `geng-hs` alone, and twenty-one
of the twenty-eight are flagged so that the target with no classes is not asked
at all — seventeen with `"requires": ["classes"]` and four,
`accept/inspect-format`, `accept/inspect-core-types`, `accept/inspect-floats`
and `reject/debug-tostring-removed`, with `"requires": ["inspect"]`, because a
case can need classes without needing a class stock has no module for (§G43).

Seven do not, and they split in two. `accept/eq-at-a-primitive` needs no flag
because `==` is `==` on both compilers: what changed underneath it — D141, the
operator becoming `Eq`'s method, and D142, the structural walker it used to call
being deleted — is invisible to the program. The other six are rejections stock
makes for a reason that has nothing to do with what they test: `class`,
`instance` and `@derive` are ordinary identifiers or a syntax error there, and
`eq` is simply not a name. That is still a rejection, which is what the corpus
asks of every target, so there is no reason to skip them; there is just no stock
wording worth pinning.

`reject/eq-on-a-function` is one of two that had to be flagged rather than left
to reject accidentally: stock **accepts** `double == triple` and crashes at run
time, so an unflagged case would fail rather than pass.
`reject/debug-tostring-removed` is the other and is the plainer version of it —
stock simply *has* `Debug.toString`, and the case exists because the fork does
not (§G45). It is the only class-adjacent case whose subject is a deletion. The line between it and
the six is where stock's accidental answer happens to be the right colour, and
nothing more principled than that — `reject/derive-transparent` and
`reject/eq-without-derive` are semantic checks that sit on the unflagged side
only because stock cannot parse or resolve them.

`accept/inspect-format` is the odd one out twice over. It backs
`representation.md` rather than `classes.md`, and it is the only case that
compares a **format** rather than an answer: R5 pins what `inspect` writes so
that §8's harness can compare it byte for byte across backends, and a format
that is pinned but not written down is neither. Forty-eight rows, and writing
them corrected R5 four times (§G43.4).

`accept/inspect-floats` is R6's obligation and the one case whose subject is a
number's *spelling*: R5 pins shortest round-trip digits laid out with a digit
either side of the point and `1.0e21` past the thresholds, and this is that
table with the subnormals and the exponent boundaries in it. Its digits come
from JavaScript today and **that is the design** — `m1b-ryu.md` §Y2 measured
them to be the ones the Ryu port will produce, so the case was written *before*
the port in order to be something the port can be wrong against. Its last group
is the four values `String.fromFloat` renders differently from `inspect`, which
R5 says it does on purpose.

`accept/inspect-core-types` is the other `inspect` case and is aimed at `core`
rather than at the format. Its fifteen rows are transparent types that `core`
itself declares — `Time.Month`, `Crypto.Sha256`, `Bytes.LE`,
`String.Parser.Expecting "a digit"` — which derived nothing until their modules
imported `Inspect` (§G44), because inside `core` the class is not a default
import and cannot be. The renderings are ordinary, so what the case catches is
the direction it fails in: a module dropping the import makes a row stop
compiling rather than stop matching.

`accept/derive-ord` is §2.2's, and it is the only case in the corpus whose
subject is what an answer *means* rather than whether there is one: a custom
type ordered by constructor declaration order and a record ordered
alphabetically, pinned by a record whose two candidate orders disagree
(`m1b-classes.md` §G42). Its last group is §2.3's headline — a `Dict` keyed by
a derived type — which is the thing the whole of §2 was for.

`accept/eq-at-a-dict` is the one that is not §8.5's but §7's: `Dict` and `Set`
are the two types `classes.md` §2.5 names as writing their own instance because
the derived answer would be *wrong*, and the case is that section's own example
— two dictionaries with the same contents built in different orders, which have
different tree shapes and must compare equal (`m1b-classes.md` §G41).

`classes.md` §8.5 lists two cases that are still unwritten and one that will
never be: `accept/method-call` and `reject/method-no-instance` became writable
when `core` declared a class of its own (verb 7), and are covered in substance
by `accept/eq-at-a-primitive` and `reject/eq-without-derive` under other names;
`reject/instance-nontermination` has no source to write at all, because every
constraint that parses already satisfies the Paterson conditions.

### The four `Task` cases

**Back D57, D107, D109 and D110**, and they are the first cases that are an
**effect** rather than a value. A case is normally `module Case exposing (results)`, a pure array the
runner prints; `Task.bracket`'s release handler is a `Task Never {}` and has
nothing it can contribute to a result, so what these four assert is the order of
the lines a task writes. `case.json` says `"shape": "task"` and the case exposes
`run : (String -> Task Never {}) -> Task Never {}`, taking the writer as an
argument because `Console.write` (`docs/portable-core.md` P1) does not exist
yet and every runtime spells the stand-in differently
(`docs/m1b-bracket.md` §E5, D105).

They are also the first cases stock Gren is skipped on for a reason other than
an unwritten feature: `Task.bracket` is in the **fork's** `core`, which the
`geng-*` targets now compile against and `stock-gren` does not (§E4, D104).

`concurrent-cancel-waits` is the third, and the one that constrains how the
other two may be written. `Task.concurrent` answers only once the children it
cancelled have released (D107), which is a **happens-before edge** and is
specified; the order two *running* children's effects reach the world is an
**interleaving**, which P7 and §N7.3 forbid the corpus asserting on. The case
keeps to the first by having exactly one child that writes anything. It is also
the one place the corpus uses an API the design deletes — `Process.sleep`, as a
structural fence for "still running" — because `core` has no other way to say
it (`docs/m1b-bracket.md` §E13).

`task-race` uses the same two fences and the same one-writer discipline, and
pins the guarantee from both sides: a section where the winner **failed** — a
deadline, which is what `race` is for — and one where it **succeeded**. Either
way the loser has released before the caller is told anything. A `race` that
cancelled on only one of the two outcomes passes exactly one of those sections.

`accept/identifier-keyword-prefix` is the odd one, and worth saying why it is
here. It passes on stock and always did — stock's frontend is the Haskell one.
It is in the corpus because Geng has a *second* frontend, the Gren parser
`geng fmt` reads with (D86), and that one rejected all four of the case's
top-level names. Nothing else in the corpus is aimed at a divergence between
two of the fork's own halves; `harness/fmt.py` is what catches those, and this
case is the part of that finding a corpus can hold (`docs/m1a-fmt.md` §F10).

### The three `reject/main-*` cases

**Back C19 and D85.** Verified against **stock `gren 0.6.6`**, whose wording
they record, and against the fork.

They are the only user-facing rejections the *old* pipeline owned.
`Optimize.Module` made all three on its way to building a graph — a `main` the
platform cannot run (`BAD MAIN TYPE`), a `Platform.Program` whose flags cannot
come from JavaScript (`BAD FLAGS`), and a `main` inside a recursive group
(`BAD MAIN`) — so retiring that pipeline had to move them somewhere that is
about the question rather than about the graph. These three cases are what says
the wording did not move with them; `Nitpick.Main` is where they went, reading
the one classification of `main` that `Core.Lower.Module.mainOf` states (C19).

`main-in-a-cycle` is the subtle one. Canonicalization rejects a cycle of plain
values on its own, so the check is only reachable through a cycle of
*functions*, which is legal Gren — `main s = helper s` and `helper s = main s`.
Its `main` also has a type no platform can run, so the case pins the *order* of
two rejections as much as either one.

### `reject/polymorphic-recursion`

**Backs D9.** Verified against **stock `gren 0.6.6`**.

Full monomorphization terminates only if the set of type instantiations
reachable from a monomorphic root is finite, and polymorphic recursion is
exactly what makes it infinite — `depth` would need instances at `Nested a`,
`Nested (Array a)`, `Nested (Array (Array a))`, without end.

Gren rejects it **even with a full type annotation**: the recursive occurrence
is typed monomorphically, as in textbook Hindley–Milner. This matches
`constrainRecursiveDefs` (`compiler/src/Type/Constrain/Expression.hs:478`),
where an annotated definition's body is checked against rigid skolems that its
own recursive occurrence shares.

**This is a property of the current type system, not a permanent fact.**
`SEED.md` anticipates syntax changes; if any of them admits polymorphic
recursion, higher-rank types, or first-class polymorphism, layer 2 of
`DESIGN.md` §3.3 silently stops terminating and collapses back to witness
passing everywhere. This test is how we find out loudly instead.
