# `String` is opaque, and `Char` is a codepoint

Status: **survey, written 2026-09-12. Nothing is built.** §T1–§T11 are what is
measured and what is proposed; the four questions that block the work are in §T9
and the steps are §T10. What happens when the code lands goes below them, the way
`m1b-int.md` §I10 and `m1b-ryu.md` §Y10 do.

This is **verb 7's second half.** `DESIGN.md` §9's seventh verb is "rewrite
`core` against the new signatures, `Int` and `String`". The `Int` half is D2 and
is finished (`m1b-int.md` §I10–§I20); this is the `String` half, and it is the
last of M1b's spine that has no code. The corpus cases that still diverge on
**every** target are its: `string-compare-codepoint-order`,
`string-case-mapping`, `string-trim-whitespace`, and `string-index-units`, which
this survey wrote (§T2).

Governing decisions: **D8** (`String` is opaque, the portable API is codepoint-
and grapheme-oriented, the encoding is per backend, and the `*Units` family
leaves `core`), **C8** (`Char` is a Unicode scalar value, `Int32`-sized, on every
backend; a surrogate is not a `Char` and `Char.fromCode` returns `Maybe`),
**D75** with `unicode.md` **U2** (every Unicode-dependent operation is
implemented once in Geng over tables generated from a pinned version, and the
intrinsics rule is switched **off** for them), **U3** (one pinned Unicode
version, bumped at a minor), **U5** (correctly rounded decimal→float, where the
intrinsics rule is switched back **on**), **C13** (the `str_*` primitives and
the intrinsics rule), **R5** (the `inspect` format, whose "non-printable" U2 is
what defines), **D68** (an expectation is authored, never captured), **D23**
(breaking `core` signatures costs nothing extra at M1b).

**What the deliverable is.** Not "`String` is UTF-8" — D8 explicitly withdrew
that, and the withdrawal is the reason this work is smaller than it sounds:
**the API is portable and the encoding is not.** The deliverable is that every
`String` operation answers the same on every backend, and that what the answer
*is* comes from a table Geng owns rather than from whichever Unicode version the
host shipped with. Two of the three red corpus cases are exactly that sentence
failing today, and neither is a defect in stock Gren.

---

## T1 · What is true today, measured

**The API.** `String` exposes one type and 56 functions, five of which are the
code-unit family D8 deletes: `unitLength`, `getUnit`, `foldlUnits`, `foldrUnits`,
`sliceUnits`. `Gren/Kernel/String.js` is 275 lines and 35 functions; `Char.gren`
is 312 lines and exposes seven ASCII predicates, `toCode` and `fromCode`; and
`Gren/Kernel/Char.js` is 27 lines, half of which are `Eq Char` and its dev-mode
box.

**Which unit does each function index in?** This had never been measured. `𝄞` is
U+1D11E: one codepoint, two UTF-16 units, so `"𝄞ab"` is 3 codepoints and 4 units.
Both compilers, same answers — the fork inherits `core`'s kernel unchanged:

| call | answer | unit it used | right? |
|---|---|---|---|
| `count "𝄞ab"` | `3` | codepoints | yes |
| `unitLength "𝄞ab"` | `4` | units | yes — it is the units API |
| `slice 1 2 "𝄞ab"` | `"a"` | codepoints | yes |
| `takeFirst 1 "𝄞ab"` | `"𝄞"` | codepoints | yes |
| `dropFirst 1 "𝄞ab"` | `"ab"` | codepoints | yes |
| `reverse "𝄞ab"` | `"ba𝄞"` | codepoints | yes |
| `toArray "𝄞ab"` | 3 elements | codepoints | yes |
| `pad 5 '.' "𝄞ab"` | `".𝄞ab."` | codepoints | yes |
| **`firstIndexOf "a" "𝄞ab"`** | **`Just 2`** | **units** | **no — the codepoint answer is 1** |
| **`lastIndexOf "b" "𝄞ab"`** | **`Just 3`** | **units** | **no — 2** |
| **`indices "b" "𝄞ab"`** | **`[3]`** | **units** | **no — `[2]`** |

So the module is codepoint-oriented everywhere except the three functions that
*produce* an index, and every function that *consumes* one takes codepoints.
§T2 is that finding.

**`Char` is a one-character JavaScript string.** C8 says it is an `Int32`
codepoint on every backend. It is not one on JS: `Char.toCode` is
`char.codePointAt(0)`, `Char.fromCode` is `_Utils_chr(String.fromCodePoint(code))`,
and in dev mode `_Utils_chr` returns a `String` **object** so that the kernel's
untyped printer can tell a `Char` from a `String`. Four places in the emitter
know about that box, all in `Generate.CoreJS.Expression`: the literal
(`Core.LChar` → `_Utils_chr("a")` in dev, a bare string in prod), the scrutinee of
a `when` (`valueOf()`), a literal pattern (the bare string), and `Eq Char`. `Char.fromCode : Int -> Char` still returns a `Char` for a
surrogate, which C8 forbids.

**Core already says C8 and one backend already means it.** `Core.AST.Literal`
has `LChar !Int32`, documented as "a codepoint (C8) … surrogates are not valid
`Char` values", and `Generate.LowC` emits `INT32_C(<code>)`. `Generate.CoreJS`
turns the same node back into a string. So the IR and the C spike agree with C8
and the JS backend does not, and nothing compares them: no spike program has a
`Char` in its observable output.

**The primitives are declared and unreachable.** `Core.Prim.StrPrim` is 14
operations — `length append slice eq cmp foldl foldr to_codepoints
from_codepoints index_of to_utf8 from_utf8 utf8_valid` — with wire codes and a
`PrimSpec` entry each. `core` declares exactly 100 `@prim`s and **every one of
them is arithmetic, bitwise or a numeric conversion**; there is no `str_*`,
`arr_*`, `bytes_*`, `tr_*`, `task_*` or `debug_log` among them. The JS emitter
matches: `Generate.CoreJS.Prim.prim` has cases for the integer, float and
conversion primitives and an `error` for everything else. `String` reaches the
kernel through the splicer, as it always has.

**The tables do not exist.** `String.toUpper`/`toLower` are
`str.toUpperCase()`/`toLowerCase()`; `trim`, `trimLeft`, `trimRight` are
`str.trim()` and friends; `words` is `str.trim().split(/\s+/g)`, so it inherits the host's whitespace twice over, and `lines` splits on `/\r\n|\r|\n/g`, which needs no table and is already right. U2's three tables — case
mapping, grapheme break properties, the `C*`/`Z*` slice of the general category
— are unwritten, as is the generator that would produce them and the
`Unicode.version` constant U3 asks for. `inspect`'s escape rule is the ASCII
subset of R5's: `Inspect.escape` escapes `\\`, the enclosing quote, `\n`, `\r`,
`\t`, anything below U+0020, and U+007F. R5's "any other non-printable", which
U2 defines as `Cc`, `Cf`, `Cs`, `Co`, `Cn`, `Zl`, `Zp` and `Zs` other than
U+0020, is **not implemented** — a `\u{2028}` renders as itself today.

**Graphemes do not exist**, in `core` or in the corpus.

**`String.Regex` is still in `core`**, wrapping JavaScript `RegExp`.
`portable-core.md` P2 and P9 say it leaves at M1b for a `geng/regex` package,
"so anything depending on it breaks at that point".

**What the three red cases record.** The three that predate this survey name
every target, and only one is a defect:

| case | what diverges | whose fault |
|---|---|---|
| `string-compare-codepoint-order` | `Ord String` is `_Utils_cmp`, which is JavaScript `<` on UTF-16 units, so `U+10000 < U+FFFE` | a defect — filed as `core#143` |
| `string-case-mapping` | `toLower` applies `SpecialCasing.txt`'s `Final_Sigma`, correctly; U2 chose the context-free mapping | neither — a deliberate divergence |
| `string-trim-whitespace` | ECMAScript's `WhiteSpace` is not Unicode's `White_Space`: U+0085 and U+FEFF disagree, in opposite directions | neither — two codepoints wide |

`accept/string-literal-codepoints` was a fourth and changed colour when the fork
stopped writing a `\u{FFFF}` escape as a surrogate pair (stock still waits on
`compiler#384`). `accept/char-astral` and `accept/char-predicates-ascii` pass on
every target and protect answers that are already right.

## T2 · The three index functions answer in code units — and that is upstream's

`firstIndexOf`, `lastIndexOf` and `indices` are `str.indexOf`, `str.lastIndexOf`
and a loop over `str.indexOf`, so all three return **UTF-16 offsets**. Every
function that takes an index — `slice`, `takeFirst`, `takeLast`, `dropFirst`,
`dropLast` — takes a **codepoint** offset, because `_String_slice` is
`Array.from(str).slice(start, end).join("")`. So the obvious composition is
wrong:

```gren
-- "𝄞ab", and the "a" is at codepoint 1, unit 2
when String.firstIndexOf "a" s is
    Just i ->
        String.slice i (i + 1) s   -- "b", not "a"
    Nothing ->
        ""
```

**It is inherited, not ours**: stock `gren 0.6.6` and the fork print the same
eleven rows in §T1's table. And it is the same mistake as `core#130`, which this
project filed and which upstream **fixed** — by counting codepoints in
`_String_slice`, which is what makes the slicing side codepoint-oriented today.
That fix is what turns this from an ambiguity into an inconsistency: the
maintainers chose codepoints for the consumer and the producers were not
touched.

The tracker has no issue for it. `core#21` ("characters vs UTF-16 code units")
was about the *documentation* and was closed in 2024 by pointing at
`elm/core#1061`; `core#130` and `core#129` are the slice and `popLast` bugs, both
closed; `core#143` and `core#138` are the compare order and the parser's
surrogate halves, both open and both ours. So this is new, and
`docs/upstream/core-string-index-functions-return-utf16-offsets.md` is the
report, **filed 2026-09-12 as
[core#148](https://github.com/gren-lang/core/issues/148)**.

For Geng it is step 3 of §T10 and it is cheap: an index into an opaque `String`
is a codepoint index, full stop, and `index_of` (C13) says "wrapped to `Maybe` in
Geng" about exactly this function.

## T3 · `Char` is the flag day, and it should go first and alone

C8 is decided, Core implements it, `Generate.LowC` implements it, and the JS
backend does not. What "implementing it on JS" costs is a flag day of D2's shape
rather than a module rewrite:

- `Char.toCode` becomes the identity and `Char.fromCode : Int -> Maybe Char`
  becomes a range-and-surrogate check. That signature change is
  `corpus/accept/char-fromcode-invalid`'s, which has been written and skipped
  since the corpus was seeded — the feature `char-fromcode-maybe` is declared by
  **no target** (`harness/README.md`).
- The dev-mode box goes, and with it four places in
  `Generate.CoreJS.Expression` that know about it: the literal itself, the
  scrutinee of a `when` (`scrutinised`), a literal pattern (`patternLiteral`,
  which compares the *bare* string), and `Eq Char` at a saturated call, which is
  `identical (valueOf a) (valueOf b)` in dev and `===` in prod. All four are in
  that one module. What the box exists for is the kernel's untyped printer telling
  a `Char` from a `String` — and a number is not a string, so the box has nothing
  left to do. (The printer keeps its two remaining callers either way; §G46.2.)
- Every kernel function that takes or yields a `Char` changes shape:
  `_String_pushFirst`, `pushLast`, `popFirst`, `popLast`, `fromArray`, `foldl`,
  `foldr`, `any`, `map`, `keepIf`, `_Char_toCode`, `_Char_fromCode`, and
  `Eq Char`.
- `Char` as a `Dict`/`Set` key, `inspect`'s `'x'` rendering, and `Ord Char`
  follow the representation rather than the API.

It should go **first**, because everything else in this document is about
`String` and a `Char` that is sometimes a string and sometimes a number would be
in the middle of all of it. It should go **alone**, because D2's flag day (§I19,
§I20) is the measured precedent for what a representation change costs when it
rides with anything else.

## T4 · The `*Units` family cannot simply be deleted

D8 says the five functions leave `core` for a `target = "js"` package. They have
three kinds of caller, and one of them is a rewrite:

| caller | uses | what it wants |
|---|---|---|
| `core/src/String/Parser/Advanced.gren` | ten call sites, `unitLength`, `getUnit`, `sliceUnits` | an **offset** into the source, arithmetic on it, and O(1) slicing between two of them |
| `compiler-node/src/Cli/Report.gren` | two call sites | the **display width** of a title, to draw that many dashes |
| `core/tests/src/Test/String.gren` | twelve tests | the family's own behaviour |

The parser is the real one. `State` is
`{ src : String, offset : Int, row : Int, col : Int, payload : payload }`, the
`offset` is a code-unit offset threaded through every combinator, and `core#138`
— `chompIf`/`chompWhile` handing the predicate half a surrogate pair — is that
model leaking, filed and open. Three ways out, and this is §T9's first question:

1. **Codepoint offsets into the `String`.** Simplest and portable, and slow in
   the one way that matters: every `slice` between two offsets walks the prefix,
   so a parser over an *n*-character source goes from O(n) to O(n²). `geng fmt`
   is what would feel it, since `fmt.py` parses every corpus source on every run.
2. **Codepoint offsets into an `Array Char`.** `src` becomes the source
   materialised once by `to_codepoints`, and an offset indexes it in O(1) — C7's
   `Array` is flat and dense and `arr_get` is O(1) on every backend. One O(n)
   walk per parse, at the cost of holding the source twice; `row` and `col`
   arithmetic stops needing to know anything about encodings.
3. **An opaque cursor** whose representation is the backend's — a unit offset on
   JS, a byte offset on a UTF-8 backend — with `advance`, `slice` and `atEnd`
   over it. This is the one that sounds most portable and is the one §T6's test
   rejects: C13 has no cursor primitive, so it would need a fifteenth `str_*`
   operation that every backend has to implement, and the whole point of the
   table is that `String`'s API is expressible in what is already in it.

Keeping the units API inside `core` unexported is a fourth option and is
cheapest today and wrong tomorrow: a UTF-8 backend has no code units to offer,
so the private API would have to become a per-backend primitive anyway, which is
(3) without saying so.

The `Cli/Report.gren` caller is worth separating out because it is not a
code-unit question at all. It wants **display width**, which is East Asian Width
plus the zero-width classes, which is a *fourth* table U2 does not have and D8
does not mention. The honest short answer is `String.count` — wrong for CJK and
for combining marks, and no more wrong than `unitLength` is today.

## T5 · Three tables, a generator, and a version

U2 names the three tables, their estimated sizes (~10 KB, ~10 KB, ~4 KB
minified) and their format: generated Geng source, checked in, sorted
codepoint-range arrays, binary search over a C7 `Array`, no compression beyond
ranges. None of it exists. What has to:

| piece | source | what it feeds |
|---|---|---|
| `White_Space` | `PropList.txt` | `trim`, `trimLeft`, `trimRight`, `words` — 25 codepoints, "none worth the name" as tables go |
| simple case mapping | `UnicodeData.txt` fields 12–14 | `toUpper`, `toLower` |
| unconditional special casing | `SpecialCasing.txt`, the entries with no condition | `ß` → `SS`, the ǅ digraph, the ﬁ ligature |
| general category, `C*`/`Z*` only | `UnicodeData.txt` field 2 | R5's "non-printable" in `Inspect.escape` |
| `Grapheme_Cluster_Break` | `GraphemeBreakProperty.txt` | `String.graphemes` and friends |
| `Extended_Pictographic` | `emoji-data.txt` | the emoji rule of UAX #29 |
| `Indic_Conjunct_Break` | `DerivedCoreProperties.txt` | the Indic rule |
| `GraphemeBreakTest.txt` | the UCD | the corpus case, verbatim |
| `Unicode.version : String` | the pin | a program can say what it was built against (U3) |

Two measurements already bound the first two rows. `string-trim-whitespace`
says the host is right about 23 of the 25 `White_Space` codepoints and about
three of the four lookalikes, so the `trim` table buys **two codepoints**:
U+0085, which is `White_Space` and ECMAScript does not trim, and U+FEFF, which is
not and ECMAScript does. `string-case-mapping` says the host gets `ß` → `SS`, the
digraph and the ligature right, and the one thing U2 gives up is the conditional
`Final_Sigma`. So the tables are not bought to fix wrong answers on JavaScript —
they are bought so that *every* backend gives the same answer without each one
carrying its own Unicode version, which is U2's argument and D29's.

## T6 · Whether D8 produces the `str_*` primitives

It does not have to, and the recommendation is that it does not. `core`
implements `String` over the kernel splicer today; the 14 `str_*` primitives are
what a backend that is not JavaScript needs, and there is no such backend yet.
Producing them would make `String` the first non-arithmetic primitive to exist in
Core — ahead of `debug_log`, whose own §G46.5 argument for waiting is that
`Generate.CoreJS.Prim` has no case for any of them.

What D8 *does* owe C13 is that the API it settles on is expressible in those 14
operations. §T4's question is exactly that test: an offset model that needs
`getUnit` needs a primitive C13 does not have, and one built on `SFoldl`/`SFoldr`
and `SToCodepoints` needs nothing new.

## T7 · Graphemes, and the one place a published suite exists

`String.graphemes : String -> Array String`, `graphemeLength` and a fold are
U2's, over UAX #29 extended grapheme clusters including the emoji and Indic
conjunct rules. Nothing is built.

`GraphemeBreakTest.txt` is the interesting part. U6 says to run it in full and
verbatim, and it is worth saying why that does not violate D68. D68 forbids
*capturing* an expectation from a run, because a capture pins what the code does
rather than what it should do. A Unicode conformance file is neither a capture
nor our own authorship: it is the specification, published by the body that
defines the algorithm, in a form a harness can read. That is better than an
authored table, not a loophole in the rule — and it is the only place in this
work where such a thing exists.

## T8 · What is adjacent and is not this work

- **Decimal → float parsing** (U5). `String.toFloat` is the host's parser today
  and U5 *permits* that on JS, because IEEE 754 pins every host to one answer and
  the corpus can hold them to it. What is missing is the Eisel–Lemire port for
  the backends that have no such guarantee and for the frontend's own literals,
  plus `String.toFloat32`, which `m1b-ryu.md` §Y14.6 registered after finding
  that JavaScript cannot round a decimal to a single correctly — `Number` rounds
  to a double and `Math.fround` rounds again, and at one `Float32` of the 2^32
  the two roundings disagree.
- **`String.Regex` leaving `core`** is this work's, being a `core` module
  removal, but it is a deletion and a package rather than a Unicode question.
- **Normalization, locale, collation, UAX #14, script and block predicates** are
  all U4's `geng/unicode` package and explicitly not `core`'s.
- **`Char.isAlpha 'é' == False`** stays, per U2, and
  `accept/char-predicates-ascii` already says so on every target.

## T9 · The questions that block it

1. **The parser's offset model** (§T4). Codepoint offsets into the `String`, into
   an `Array Char`, an opaque cursor, or a private units API. The answer decides
   whether the `*Units` family can leave at all, and it wants a measurement on
   `geng fmt`'s parse of the corpus before it is chosen. *Leaning: the
   `Array Char`, because it is the only one of the four that is both O(1) per
   index and expressible in the primitives C13 already has — the cursor is the
   one that reads as most portable and needs a fifteenth primitive to exist.*
2. **Which Unicode version to pin, and where the UCD files live** (U3). Vendored
   under `vendor/unicode/<version>/` and read by a checked-in generator, or
   fetched by the generator at table-build time. *Leaning: vendored, because
   `scripts/vendor.sh` is already the mechanism and because a table generator
   that needs the network is a gate that cannot run.*
3. **Does `Char` go first and alone** (§T3)? *Leaning: yes, on D2's precedent.*
4. **What `Cli/Report.gren` should call** (§T4). A display-width table is a
   fourth table nobody has costed; `String.count` is the honest placeholder.

None of the four is a language-semantics question of D157's kind — they are all
about how the work is shaped — so none of them needs to wait for a review beyond
this document.

## T10 · The steps, in order

1. **`Char` is a codepoint on JS** (C8, §T3). The flag day, alone. Turns
   `accept/char-fromcode-invalid` green and gives `char-fromcode-maybe` its first
   target.
2. **`compare` is codepoint order** (D8). `Ord String` stops calling
   `_Utils_cmp`. Independent of every table and of step 1, and it turns the
   oldest of the three red cases green.
3. **An index is a codepoint index** (§T2). `firstIndexOf`, `lastIndexOf` and
   `indices`, against `accept/string-index-units`, which this survey wrote and
   which is a recorded divergence on all five targets until this step lands.
4. **The tables and the generator** (§T5), cheapest first: `White_Space` →
   `string-trim-whitespace` green; case mapping → `string-case-mapping` green;
   the `C*`/`Z*` category slice → `inspect-nonprintable`, and R5's rule becomes
   true rather than approximately true.
5. **Graphemes** (§T7), with `GraphemeBreakTest.txt` in full.
6. **The `*Units` family leaves**, which is the parser rewrite §T9's first
   question has to answer first, and **`String.Regex` leaves `core`**.

Steps 1–3 are independent of each other and of the tables; step 4 is where the
bulk of the work is; step 6 is the only one that cannot start until a question is
answered. That ordering is deliberate in the same way §I8's was: the three cases
the corpus has been failing since it was written go green in steps 2 and 4, and
the two steps with the most unknowns come last.

## T11 · Corpus obligations

U6's list, with what is done and what this survey adds:

| case | state |
|---|---|
| `accept/string-case-mapping` | written, red on every target; green at step 4. Its last row still needs the pinned version to exist |
| `accept/string-trim-whitespace` | written, red on every target; green at step 4 |
| `accept/string-compare-codepoint-order` | written, red on every target; green at step 2 |
| `accept/char-predicates-ascii` | written and green; protects an answer already right |
| `accept/char-astral` | written and green |
| `accept/char-fromcode-invalid` | written, skipped everywhere; green at step 1 |
| `accept/string-index-units` | **new, this survey's** (§T2), written 2026-09-12: an index out of `firstIndexOf` indexes `slice`, over a string with an astral character before the match. Red on every target, recorded as a divergence; green at step 3 |
| `accept/graphemes` | unwritten; `GraphemeBreakTest.txt` in full, step 5 |
| `accept/inspect-nonprintable` | unwritten; one character from each U2 class, step 4 |
| `accept/float-parse` | unwritten; U5's, and not this work (§T8) |
| bundle-size measurement of the three tables under R1 | unwritten; an R1 obligation, after step 4 |
