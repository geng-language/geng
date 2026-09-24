# `String` is opaque, and `Char` is a codepoint

Status: **survey §T1–§T11, written 2026-09-12; steps 1 to 5 of §T10 are
built** — §T12 (D159, a `Char` is a codepoint), §T14 (`Ord String` is codepoint
order), §T15 (D160, an index is a codepoint index), §T16 (D161, Unicode 17.0.0
pinned, and `trim`/`words` over the `White_Space` table), §T17
(`toUpper`/`toLower` over the case tables), §T18 (R5's "non-printable" is
U2's definition, and R1's bundle number is measured) and §T19 (D162, graphemes,
and `GraphemeBreakTest.txt` in full). **Every case this survey
opened with as red on all five targets is now green on the fork**, and **step 6
— the `*Units` family leaving — is what is left**; §T20 is the measurement §T9's
first question asked for, taken before the session that spends it, and §T21
(D163) is its prerequisite, done: `String.toArray` is linear. §T22 (D164) is
the parser rewrite and the family's deletion, and §T23 (D165) is `String.Regex`
leaving `core` with an identifier letter taken from the pinned database in both
frontends. **All six steps are done.**
§T1–§T11 are what was measured and what is proposed,
and they are left as written; the four questions that block the work are in §T9,
of which the second and the third are answered.

This is **verb 7's second half.** `DESIGN.md` §5's seventh verb is "rewrite
`core` against the new signatures, `Int` and `String`". The `Int` half is D2 and
is finished (`m1b-int.md` §I10–§I20); this is the `String` half, and it is the
last of M1b's spine that has no code. The corpus cases that still diverge on
**every** target are its: `string-compare-codepoint-order`,
`string-case-mapping`, `string-trim-whitespace`, and `string-index-units`, which
this survey wrote (§T2). *All four are green on the fork as of 2026-09-12, and
`stock-gren` is alone in each of their `divergence.txt` files.*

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
| `core/src/String/Parser/Advanced.gren` | ten call sites, `unitLength`, `getUnit`, `sliceUnits` — **and two more this table missed**, see below | an **offset** into the source, arithmetic on it, and O(1) slicing between two of them |
| `compiler-node/src/Cli/Report.gren` | two call sites | the **display width** of a title, to draw that many dashes |
| `core/tests/src/Test/String.gren` | twelve tests | the family's own behaviour |

*This table was short by two, found at step 3 (§T15.5): `findSubString` and
`isSubString` also call `String.firstIndexOf` and `String.indices` on slices they
took in units, and add what comes back to a unit offset. Those two moved to
`Gren.Kernel.String.indexOfUnits` and `indexesUnits` — kernel-private, so the
exposed family stays at five and nothing below changes.*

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

*Half of that is spent. Step 1 made `char_to_i32` and `i32_to_char` live
(§T12.1), so the first non-arithmetic primitive already exists and `String`
would not be it. What survives is the narrower half — `Generate.CoreJS.Prim`
still has no case for any of the 14 and `Canonicalize.Prim` no type for them —
and a second reason §T13.4 adds: C13's table says what `str_cmp` does and not
what it returns, so producing it means inventing a signature. The
recommendation stands, and step 2 shipped a kernel function instead (§T14).*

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
   **The measurement is taken** (§T20, 2026-09-12) and it moves the question:
   the `Array Char` walk costs exactly what today's code-unit walk costs,
   codepoint offsets into a `String` are quadratic and 25 seconds for a 61 KB
   source, and the whole price of the leaning is `String.toArray` being O(n²).
   The question left is a `core` restructuring, not an offset model.
2. **Which Unicode version to pin, and where the UCD files live** (U3). Vendored
   under `vendor/unicode/<version>/` and read by a checked-in generator, or
   fetched by the generator at table-build time. *Leaning: vendored, because
   `scripts/vendor.sh` is already the mechanism and because a table generator
   that needs the network is a gate that cannot run.* **Answered 2026-09-12 as
   D161** (§T16.1): Unicode 17.0.0, vendored, and the checksum rather than the
   URL is the pin.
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
2. **`compare` is codepoint order** (D8) — **done** (§T14). `Ord String` stops
   calling `_Utils_cmp`. Independent of every table and of step 1, and it turns
   the oldest of the three red cases green.
3. **An index is a codepoint index** (§T2) — **done** (§T15, D160).
   `firstIndexOf`, `lastIndexOf` and `indices`, against
   `accept/string-index-units`, which this survey wrote and which is a recorded
   divergence on all five targets until this step lands.
4. **The tables and the generator** (§T5), cheapest first: `White_Space` →
   `string-trim-whitespace` green; case mapping → `string-case-mapping` green;
   the `C*`/`Z*` category slice → `inspect-nonprintable`, and R5's rule becomes
   true rather than approximately true. — **done** (§T16, D161; §T17; §T18).
   Three tables, three readers, one generator, one pin, and R5's rule is a
   definition rather than an approximation.
5. **Graphemes** (§T7), with `GraphemeBreakTest.txt` in full. — **done**
   (§T19, D162). Three properties in one table, the file as a generated corpus
   case, and the Hangul half of the table computed rather than stored.
6. **The `*Units` family leaves**, which is the parser rewrite §T9's first
   question has to answer first, and **`String.Regex` leaves `core`**.

Steps 1–3 are independent of each other and of the tables; step 4 is where the
bulk of the work is; step 6 is the only one that cannot start until a question is
answered. That ordering is deliberate in the same way §I8's was: the three cases
the corpus has been failing since it was written go green in steps 2 and 4, and
the two steps with the most unknowns come last.

*Five of the six are done. **Step 6 is what is left of D8**, and §T9's first
question is still the thing it waits on.* *§T20 measured it and §T21 removed the
one cost it found (D163), so the `Array Char` model is ready to build.* *It is built
(§T22, D164): the parser reads an `Array Char`, the family is deleted, and
`String.Regex` is what is left.* *And that is done too (§T23, D165), so D8 is
finished.*

## T11 · Corpus obligations

U6's list, with what is done and what this survey adds:

| case | state |
|---|---|
| `accept/string-case-mapping` | **green on the four geng targets 2026-09-12** (§T17); `stock-gren` alone, and `Final_Sigma` is the one row it differs on. U6's "assigned in the most recent release" row is written, twice — U+A7CE and the astral U+16EA0 (§T17.4) |
| `accept/string-trim-whitespace` | **green on the four geng targets 2026-09-12** (§T16); `stock-gren` alone in its `divergence.txt`. Five `words` rows were added to it, and they carry a second upstream report |
| `accept/string-compare-codepoint-order` | **green on the four geng targets 2026-09-12** (§T14); `stock-gren` alone in its `divergence.txt` |
| `accept/char-predicates-ascii` | written and green; protects an answer already right |
| `accept/char-astral` | written and green |
| `accept/char-fromcode-invalid` | written, skipped everywhere; green at step 1 |
| `accept/string-index-units` | **new, this survey's** (§T2), written 2026-09-12: an index out of `firstIndexOf` indexes `slice`, over a string with an astral character before the match. **Green on the four geng targets 2026-09-12** (§T15); `stock-gren` alone in its `divergence.txt` |
| `accept/string-index-surrogate-half` | **new, step 3's** (§T15.4), written 2026-09-12: D160, a match that does not land on codepoint boundaries. Green on the four geng targets the day it was written; `stock-gren` alone, and a second upstream report |
| `accept/graphemes` | **generated and green on the four geng targets 2026-09-12** (§T19): `GraphemeBreakTest.txt` for the pinned version, 766 lines, written by `scripts/unicode-tables.py` from the file rather than by hand |
| `accept/grapheme-api` | **new, step 5's** (§T19.2), written 2026-09-12: the twelve rows the conformance file cannot hold — the empty string, `graphemeLength`, `foldlGraphemes`, and that the clusters join back to the input |
| `accept/inspect-nonprintable` | **new, §T18's**, written 2026-09-12: one character from each U2 class it is possible to write — `Cs` is a surrogate and no corpus source can hold one — plus the two that must not escape. Green on the four geng targets the day it was written |
| `accept/float-parse` | unwritten; U5's, and not this work (§T8) |
| bundle-size measurement of the three tables under R1 | **done** (§T18.2): all three reachable is 34,166 B, 20.1% of a 169,828 B program; U2's estimates were low by about 2.4×. A table with no reader is genuinely absent, which is R1's claim and had never been checked |
| `accept/unicode-version` | **new, §T17.4's**, written 2026-09-12: U3's constant, and the first corpus entry that is *expected* to change when the pin moves |

---

## T12 · Step 1 · A `Char` is a codepoint on JavaScript — **DONE, 2026-09-12**

C8's representation, on the one backend that did not have it. §T9's third
question was whether this goes first and alone; it does, and this section is
what that bought and what it cost.

**What a `Char` is now.** The number. `Generate.CoreJS.Expression` writes a
`Core.LChar` as `JS.TrackedInt` — in both modes, where before it wrote a
one-character string and, in `Mode.Dev`, that string boxed in a `String` object
by the kernel's `_Utils_chr`. §T3 counted four places in that module which knew
about the box; two of them are now one line each and **two are deleted**:

| site | before | now |
|---|---|---|
| the literal | `_Utils_chr("a")` in dev, `"a"` in prod | `97` |
| `scrutinised` | `value.valueOf()` for a `Char` in dev | gone; the matcher tests the value |
| `patternLiteral` | the bare string `"a"` | `97` |
| `kernelCall` | `Char.identical`, unwrapping in dev | gone; `Eq Char` is `Utils.identical` |

`Generate.CoreJS.Prim` is the fifth place and is where the representation is
actually stated: `char_to_i32` and `i32_to_char` were `codePointAt(0)` and
`String.fromCodePoint` through the box, and are now `a` and `a`. In `core`,
`Gren/Kernel/Char.js` is **deleted** — all 27 lines of it, `_Char_toCode`,
`_Char_fromCode` and the two `_Char_identical` modes — eleven functions in
`Gren/Kernel/String.js` take or yield a number where they took or yielded a
string, `_Utils_chr` and the `__DEBUG`-only `instanceof String` branch of
`_Utils_cmp` are gone from `Gren/Kernel/Utils.js`, and `Gren/Kernel/Bytes.js`
loses an `exposing (chr)` it had never used.

**So dev and release agree about a `Char`**, which is the part of this worth
more than the deletions. `Char` was the last value in `core` whose `Eq` instance
compiled to different JavaScript in the two modes (§G40.3), and
`accept/eq-at-a-primitive` — written to catch the box — now holds its absence.
Two build modes that disagree about a representation is a thing every later
reader has to hold in mind, and there is one fewer of them.

### T12.1 · Two declared-and-unreachable primitives are live

§T1's finding was that `core` declares exactly 100 `@prim`s and every one of them
is arithmetic, bitwise or a numeric conversion. `char_to_i32` and `i32_to_char`
were in `Core.Prim`'s table and in nobody's source: a `PrimSpec`, a wire code, a
type in `Canonicalize.Prim`, JavaScript in `Generate.CoreJS.Prim` — and no
producer. `core` declares **102** now, and two of them are not arithmetic.
`Char.toCode` **is** `char_to_i32` now, the exposed declaration rather than a
wrapper around one, because a wrapper would have nothing to add:

```gren
@prim("char_to_i32")
toCode : Char -> Int
```

`i32_to_char` stays private, because it is the unchecked half, and `fromCode`
is C8 read literally over it:

```gren
fromCode : Int -> Maybe Char
fromCode code =
    if 0 <= code && code <= 0xD7FF then
        Just (codeToCharPrim code)

    else if 0xE000 <= code && code <= 0x10FFFF then
        Just (codeToCharPrim code)

    else
        Nothing
```

Two ranges, not a range and a hole: a scalar value is a codepoint below the
surrogate block or one above it, and writing it that way means the surrogates
are excluded by construction rather than by a third comparison that could be
wrong.

The link summary the goldens pin says the same thing from the other side.
Every case now reports **13 kernel modules where it reported 14**, and one fewer
`missing` line:

```
-  kernel gren-lang/kernel:Char.toCode <- gren-lang/core:Char.toCode
```

`missing` is what Core reaches that Core cannot supply — the list a C or BEAM
backend has to answer — and this is one entry off it that nothing had to
implement, because the operation was never a call in the first place.
`bindings` is unchanged, which is the reason `toCode` is the primitive and not a
wrapper: a wrapper would have added one.

### T12.2 · D159 · The box does not come back, and the untyped printer loses `Char`

**§T3 was wrong about why the box could go**, and the mistake is worth writing
down because it is the shape of mistake a survey makes. It said: "what the box
exists for is the kernel's untyped printer telling a `Char` from a `String` —
and a number is not a string, so the box has nothing left to do." The box's job
is telling a `Char` from **the primitive it shares a representation with**. That
was `String`. It is now `Int`. So the box had something left to do, and the
decision is not to do it:

> **D159: a `Char` has one representation in every build mode, and the untyped
> printer does not get to tell one from an `Int`.** `_Debug_toAnsiString` prints
> a `Char` as its codepoint. The fix is the typed printer `m1b-classes.md` §G45
> registers, not a box.

Measured, in `harness/repl/values`:

```
> 'x'
120 : Char
> String.toArray "hi"
[104, 105] : Array Char
```

The second line is why D159 goes the way it does. A special case in
`printForRepl` — which has the entry's type sitting right there in a
`Can.Annotation` — would fix `'x'` and would still print `[104, 105]` for an
array of them, because the walker is called on the whole value and the type is
not threaded into it. So a patch there buys the common shape and leaves the
inconsistency, and the thing that actually fixes it is the REPL printing with
`inspect` — §G45.6's second bullet, which has been registered since the walker
survived D158 and is now the fix for a wrong answer rather than for an unpinned
format. The session's `divergence.txt` carries both rows and says so, and
`String.toArray "hi"` is a line this work added to the session for exactly that
purpose.

The other two callers of the walker: an incomplete `case` renders the value it
was handed, so a `Char` there is a number too, and `Debug.log` does not reach it
at all since D158. Nothing in R5's format moved — `inspect` is typed, so
`inspect 'a'` is `'a'` as it always was, and `accept/inspect-format` pins it.

### T12.3 · `Char.fromCode : Int -> Maybe Char` and its three callers

The signature change C8 asked for, and the case that had been skipped since it
was written is green: `accept/char-fromcode-invalid` gives the feature
`char-fromcode-maybe` its first target. Both were written on 2026-09-05, and
`harness/README.md`'s table has said "none yet" in that row for the week since —
it is the first feature there to acquire a target rather than be introduced with
one. That case is the boundary — both ends of
the surrogate block, both ends of the valid range, the first number past it, and
now the round trip that `accept/char-astral` carried while `fromCode` was total.

Three callers in the five vendored trees, and each one says something:

- **`Inspect.hexDigit`** built a digit with `Char.fromCode (Char.toCode '0' + n)`.
  It is `String.slice n (n + 1) "0123456789ABCDEF"` now. The arithmetic cannot
  fail, so the `Maybe` would be discarded with a default character standing in
  for a digit — and an index into the sixteen digits is a better thing to write
  down than a `withDefault` that says a hex digit might be `'?'`.
- **`corpus/accept/eq-at-a-primitive`** compared a *computed* `Char` against a
  literal one, which was the row the box would fail. It cannot use `fromCode`
  any more: the case runs on stock too, where the signature is the old one. It
  builds its computed `Char` with `String.foldl (\c _ -> c) '?'` over a
  one-character string, which both compilers answer the same way. A case that
  runs on both is worth a helper.
- **`compiler-common`'s `\u{...}` escape**, which is §T12.4.

`accept/inspect-format`'s three `Char.fromCode` rows went the other way: they
became escape literals — `inspect '\u{0001}'` — which is what the literal syntax
is for. Worth noticing *how* they failed. One of them stopped compiling, because
`String.fromChar` wants a `Char`; the other three **kept compiling** and would
have printed `Just '\u{1}'`, because `inspect` is happy to render a
`Maybe Char`. The compiler catches a signature change wherever the type is
pinned by something and not where the value flows into a polymorphic function,
which is the argument for the corpus rather than for the type checker.

### T12.4 · What it found in the second frontend

`compiler-common`'s parser is the fork's second frontend (D86), and its
`\u{...}` escape had a hack in it:

```gren
character =
    Char.fromCode num

replacementCode =
    Char.toCode '\u{FFFD}'
in
-- When converting from char code, we will get the replacement character
-- if the conversion fails. The replacement character itself is valid unicode
if Char.toCode character == replacementCode && num /= replacementCode then
```

It looked for U+FFFD coming back and treated that as the failure. **No failure
produces it**, measured in stock 0.6.6: `String.fromCodePoint(0xD800)` returns a
lone surrogate, so a surrogate escape was accepted, and
`String.fromCodePoint(0x110000)` *throws a `RangeError`*, so an out-of-range
escape crashed rather than reporting a problem.

**Asking where U+FFFD came from found an upstream defect.** It is Elm's: that
kernel's `_Char_fromCode` guards the range and returns the replacement
character, and Gren's rewrite to `String.fromCodePoint` — which builds the
surrogate pair itself, and is the better primitive — dropped the guard and kept
the doc comment, which still says "with numbers outside that range, you get the
replacement character" and gives `fromCode -1 == '�'` as its example. So stock
`Char.fromCode -1` throws a `RangeError` from a function that is total in its
type, and in a compiled program the exception is invisible: the lines before it
print, stderr is empty and the process exits `0` — which is `core#142` and
`compiler#385`, both open and both this project's. The tracker has nothing for
the `fromCode` defect itself.
`docs/upstream/core-char-fromcode-throws-out-of-range.md` is the report, with
`~/prj/gren-bug-reports/2026-09-12-char-fromcode-range` as its reproduction,
**filed 2026-09-12 as
[core#149](https://github.com/gren-lang/core/issues/149)**. C8 is Geng's answer to it and was decided long before
anyone knew there was a crash to answer.

With the `Maybe` it is the question the escape is actually asking:

```gren
when Char.fromCode num is
    Nothing ->
        Parser.problem ExpectedValidUnicode

    Just character ->
        Parser.succeed character
```

**And that opens a disagreement between the fork's two frontends**, which is a
finding rather than a fix. The Haskell parser accepts `"\u{D800}"` and emits a
lone surrogate — the "related question" at the end of
`docs/upstream/compiler-u-ffff-becomes-a-surrogate-pair.md` — and
`compiler-common` now refuses it. So `geng fmt` rejects a source `geng` compiles.
Nothing in the corpus or the vendored trees contains such an escape, so nothing
fails today, and D8 says where it has to end up: an opaque `String` with a
codepoint API cannot hold half a surrogate pair, so the escape has to go from
the language and not only from one parser. `open-items.md` registers it as a
syntax decision, next to the two `String`-level ones it belongs with.

### T12.5 · The units family now hands out a number that is not a `Char`

`getUnit`, `foldlUnits` and `foldrUnits` answer with a UTF-16 code unit, and
half a surrogate pair is not a scalar value, so what they hand a caller is
typed `Char` and is not one. That was already true — `String.gren`'s own
docstring says the value "could possibly represent one half of a full code
point" — and the representation change makes it *smaller* rather than new: the
number is the code unit, where before it was a string holding an unpaired
surrogate. `core#138`, the fork's own report, is the same leak reaching
`String.Parser`.

D8 is what closes it, at step 6, by moving the family out of `core`; until then
the kernel says so in a comment above the three functions. Nothing else in
`core` is in that position: every other function that yields a `Char` yields a
codepoint.

### T12.6 · What the gates say

- **`run.py`: 365 case-runs, 288 pass, 28 known divergences, 49 skips, no
  failures.** It was 360 runs and 27 divergences before. Four cases moved and
  one is new: `accept/char-fromcode-invalid` stops being skipped on the geng
  targets and passes; `accept/char-astral` loses its `fromCode` row to it;
  `accept/eq-at-a-primitive` and `accept/inspect-format` say the same thing
  without `Char.fromCode`; and **`accept/char-compare-codepoint-order`** is
  §T12.7's.
- **`core-golden.py`: 55 items updated** (54 plus the new case), and the diff is
  one sentence: the `Char` kernel module is not reached any more. Every
  `link/*.txt` says `kernels 13` where it said 14 and drops the `Char.toCode`
  line from `missing`; `bindings` is unchanged in every one of them. Three
  cases' Core changed because the cases changed, and `deps.sha256` moved for
  `Char` and `Inspect`, the two `core` modules edited. **No case's Core changed
  because of the representation**, which is the point — a `Core.LChar` was
  already a codepoint (§T1), and this step is the JS backend catching up with
  the IR.
- **`fmt.py` (54 items, no Core moved), `wire.py` (118 modules, up one with the
  new case), `cache.py` (54 cases built twice, byte-identical) and `spike.py`
  (7 programs): all clean.** The spike needed nothing: its seven programs reach
  no `Char`, so `geng_prim_char_to_i32` has no C implementation and is not yet
  missing one.

  *One thing did not survive a check: `bench/dependency-gap`'s `Chars.gren`
  existed to show that a character literal drags in the kernel `Utils` chunk,
  and it does not any more — a literal is a number. Trying to run it found
  something else, which is that the bench project pinned the published `core`
  7.4.2 and the fork cannot compile that at all, because stock's `Basics`
  declares `number` as a type variable. **That directory is deleted**: its other
  program was spent too, for an unrelated reason, and its write-up is now
  `m1a-js-on-core.md` §J10's last subsection. Four `bench/` projects are still
  pinned to a `core` the fork rejects, which `open-items.md` registers.*
- **`repl.py`: the `values` session's divergence record grew** the two rows
  §T12.2 measured.

### T12.7 · What came green for free: `Ord Char`

Not in §T10's list, not in §T11's table, and it is the only behaviour this step
*fixed* rather than moved: `compare` at a `Char` is codepoint order now.

A `Char` was a one-character string, so `_Utils_cmp` compared it with
JavaScript `<` — UTF-16 code units. A lead surrogate is 0xD800–0xDBFF, so every
astral character sorted **below** every character in U+E000–U+FFFF, and
`Array.sort`, `Dict` and `Set` inherited it. A codepoint is a number, so the
same `_Utils_cmp` takes its first branch and the answer is the order C8 asks for.

`accept/char-compare-codepoint-order` is the case, written here and passing on
every geng target the day it was written, with `stock-gren` alone in its
`divergence.txt` — which is the opposite of how the three `String` cases stand.
It is `accept/string-compare-codepoint-order` one character wide, and the two
are separate cases because the two are fixed by different work: that one waits
for `str_cmp` at step 3, and this one came with the representation. Upstream it
is one defect and one report — `compare` at a `String` and at a `Char` are both
`_Utils_cmp`'s string branch in stock, so `core#143`'s fix closes both and there
is no second report.

That is the second time the survey's own list was short. §T2 found the index
functions by asking which unit every function answers in; this found `Ord Char`
by changing the representation and looking at what moved, which is the kind of
thing only the work finds.

### T12.8 · What step 1 does not touch

`String` is still UTF-16 and still `_Utils_cmp` at `Ord String`; the three
tables still do not exist; `firstIndexOf` still answers in code units (§T2,
`core#148`); graphemes still do not exist; the `*Units` family is still in
`core`. Steps 2 and 3 are independent of each other and of this one, and are
next.

---

## T13 · Step 2 · `compare` at a `String`, prepared — **measured; built at §T14**

Step 2 of §T10 is one instance body. This section is what was measured before
writing it: where the comparison actually happens, what four implementations of
codepoint order cost on JavaScript, and the one sentence of §T6 that step 1 spent.

### T13.1 · One instance body, and why that is the whole of it

`Ord String`'s method is `Gren.Kernel.Utils.compare`, which is `_Utils_cmp`,
which is JavaScript `<` on UTF-16 code units. Everything that orders a `String`
goes through that method and nothing bypasses it:

| caller | how it gets there |
|---|---|
| `<`, `<=`, `>`, `>=`, `min`, `max` | `Basics.lt`/`le`/`gt`/`ge` are `when compare a b is`, on the class method |
| `Array.sort`, `Array.sortBy` | `sortWith compare` and `sortWith (\x y -> compare (toKey x) (toKey y))`, in `Array.gren` |
| `Dict`, `Set` | `when compare targetKey key is`, at every search and insert |
| `Ord (Array a)`, and every derived instance | the element's instance, handed to it as a witness |

So `accept/string-compare-codepoint-order` — which exercises `compare`,
`Array.sort` and `Dict.keys` — turns green on one edit, and `Ord Char` is
already right for a different reason (§T12.7).

**Six kernel functions are unreferenced from Gren, and asking this question is
what found them.** `_Utils_lt`, `_Utils_le`, `_Utils_gt` and `_Utils_ge` lost
their callers when D131 made `Ord` a class whose only method is `compare`
(§G29), and `_Array_sort` and `_Array_sortBy` lost theirs when `sort` became
`sortWith compare` — `Array.gren` reaches the kernel for `sortWith` alone, and
that one takes its comparison from Gren. No `.gren` file in the five vendored
trees names any of the six, checked 2026-09-12. Deleting the two in `Array.js`
also takes `import Gren.Kernel.Utils exposing (cmp)` off the top of that file,
which is the last thing outside `Utils.js` that reaches `_Utils_cmp` at all.

That matters for step 2 beyond tidiness. Once those two are gone `_Utils_cmp`
has one live caller, `_Utils_compare`, which is what the `Ord` instances name;
and once `Ord String` stops naming it, **every remaining caller is comparing a
number** — `Int`, `Float`, `Bool`, `Char` and D2's four widths. Its array walk
is already dead code by another route: `Ord (Array a)` is written in Gren over
the element's witness (`compareFrom`), not by handing the kernel two arrays. So
step 2 leaves `_Utils_cmp` a three-line numeric comparison wearing a walker's
shape, which is a thing to notice and not this step's to change.

### T13.2 · What codepoint order costs, measured

`bench/js_string_cmp.js`, node 22, best of five. Four candidates, each answering
`-1`/`0`/`1`, checked against fifteen pairs whose codepoint order is stated
before anything is timed — `native` fails five of them, which is the bug:

| candidate | what it does |
|---|---|
| `native` | `a < b`. The answer today, wrong across the astral boundary, and the speed ceiling |
| `scan` | walk code units to the first difference, then compare `codePointAt(i)` on both sides |
| `guarded` | a regex test for any surrogate in either string; `<` when there is none, `scan` when there is |
| `codepoints` | `Array.from` both, compare pairwise |

800,000 comparisons per shape, in nanoseconds per comparison:

| shape | `native` | `scan` | `guarded` | `codepoints` |
|---|---|---|---|---|
| short ASCII keys | 6.9 | 24.4 | 25.7 | 67.6 |
| identifier keys, long shared prefix | 12.6 | **110.2** | **30.2** | 255.8 |
| one key in eight ending in an astral character | 13.0 | 24.4 | 29.0 | 69.1 |

`Array.sort` over 2000 identifier-shaped keys, 100 sorts: 3.6 ms native,
7.2 ms `guarded`, 23.1 ms `scan`, 49.1 ms `codepoints`.

**The shape that separates them is the shared prefix**, and it is the shape this
compiler holds: `scan` pays an interpreted loop for every unit of the prefix and
goes to 8.7× native, while `guarded` pays two native regex scans and stays at
2.4×. Keys like `gren_lang_core_Basics_…` are what a `Dict String v` in a
compiler is full of.

### T13.3 · `guarded` is the recommendation

```js
var _String_surrogate = /[\uD800-\uDFFF]/;

var _String_cmp = F2(function (a, b) {
  if (a === b) return 0;

  if (!_String_surrogate.test(a) && !_String_surrogate.test(b)) {
    return a < b ? -1 : 1;
  }

  var n = a.length < b.length ? a.length : b.length;
  var i = 0;
  while (i < n && a.charCodeAt(i) === b.charCodeAt(i)) i++;
  if (i === n) return a.length < b.length ? -1 : 1;

  return a.codePointAt(i) < b.codePointAt(i) ? -1 : 1;
});
```

Two things about it are worth stating rather than leaving to be rediscovered.
**The guard is exact, not an approximation**: UTF-16 code unit order and
codepoint order can only disagree when a surrogate is involved, because a
surrogate pair encodes a codepoint above `0xFFFF` with a lead unit in
`0xD800..0xDBFF` — below `0xE000..0xFFFF`. A string with no code unit in the
surrogate range therefore sorts identically either way, and `<` is the right
answer for it. **And `codePointAt` is what makes the slow path a one-liner**: at
the first differing unit, a lead surrogate reads as the whole astral codepoint
and a BMP unit reads as itself, so the fixup nobody wants to write by hand is
the primitive.

It returns an `Int`, so `Ord String`'s body is a `when` over `-1`/`0`/`1` the
way `Ord Float32`'s already is — or `_String_cmp` returns `Basics.LT`/`EQ`/`GT`
directly, as `_Utils_compare` does. That is a style question inside one module,
and the second costs one kernel import.

### T13.4 · Not `str_cmp`, and §T6 needs one sentence back

C13's `str_cmp` is where this operation lives when a backend that is not
JavaScript exists. §T6 recommended that D8 not produce the `str_*` primitives
yet and that recommendation stands, so step 2 is a kernel function.

Two of §T6's reasons have to be read again, though. It said producing them
"would make `String` the first non-arithmetic primitive to exist in Core" —
**step 1 spent that**: `char_to_i32` and `i32_to_char` are live, so the first
non-arithmetic primitive already exists (§T12.1), and what is left of the
argument is the narrower and still true half, that `Generate.CoreJS.Prim` has no
case for any of the 14 `str_*` operations and `Canonicalize.Prim` has no type
for them. The second is not a hole to fill in passing: C13's table says what
`str_cmp` *does* and not what it returns, so producing it means deciding between
`String -> String -> Int` and an `Order` that Core does not have — which is
exactly the kind of entry `Canonicalize.Prim`'s comment refuses to invent.

Step 2 does not need that decision and should not force it.

### T13.5 · What to expect from the gates

Stated as expectations, to be checked against what happens:

- `accept/string-compare-codepoint-order` goes from naming all five targets in
  its `divergence.txt` to naming `stock-gren` alone — the shape
  `char-compare-codepoint-order` already has, and for the same underlying defect
  (`core#143`).
- `core-golden.py`: `deps.sha256` moves for `gren-lang-core.String`, and every
  `link/*.txt` swaps one `missing` line — `Utils.compare` for a new
  `String.cmp` — unless `Ord String` keeps calling `Utils.compare` for the
  equal-length BMP case, which it will not.
- Nothing else. `compare` is not in the Core the frontend emits for a case, and
  no other harness reads a string's order.

---

## T14 · Step 2 · `compare` at a `String` is codepoint order — **DONE, 2026-09-12**

One instance body and one kernel function, which is what §T13 said it would be.
`Ord String`'s method was `Gren.Kernel.Utils.compare`; it is
`Gren.Kernel.String.compare` now, and that one is §T13.3's `guarded` — a
surrogate test on both strings, native `<` when neither has one, a code-unit
scan and `codePointAt` at the first difference when either does.

Nothing else moved. Everything that orders a `String` routes through the class
method (§T13.1), so `<`, `min`, `Array.sort`, `Dict` and `Set` are right
because the instance is, and none of them was edited.

### T14.1 · It returns an `Order`, and it is called `compare`

§T13.3 left this open: the kernel function returns `-1`/`0`/`1` and the instance
does a `when`, or it returns `Basics.LT`/`EQ`/`GT` and the instance is one call.
The second, for the reason `Utils.js` already demonstrates — that file has both,
and the convention there is the one to copy: `_Utils_cmp` is the `Int` and
`_Utils_compare` is the `Order` the instances name. So this is
`_String_compare`, not `_String_cmp`, and `Gren/Kernel/String.js` gains
`import Basics exposing (LT, EQ, GT)`, which is the one kernel import §T13.3
priced.

That is why the link summaries say `String.compare` where §T13.5 predicted
`String.cmp`. The second prediction in that sentence was wrong in a more
interesting way, and §T14.3 has it.

### T14.2 · The guard is exact, and now there is evidence as well as an argument

§T13.3's argument is still the reason to believe it: UTF-16 code unit order and
codepoint order can disagree only when a surrogate is involved, because a
surrogate pair's lead unit is in 0xD800–0xDBFF, below 0xE000–0xFFFF. A string
with no code unit in the surrogate range sorts identically either way.

An argument is not a check, though, and the benchmark's fifteen stated pairs
only say a candidate handles the cases the file's author thought of. So
`bench/js_string_cmp.js` gained a fuzz: random strings over an alphabet that
straddles every boundary that matters — U+D7FF and U+E000 either side of the
surrogate block, the non-characters, the first and last astral codepoints —
checked against `Array.from`, which is codepoint order by construction, with
three pairs in ten built so that one string extends the other, because a shared
prefix running out is the branch the stated rows reach exactly once. Every
ordered pair of the alphabet and of two-character strings over it is exhaustive
on top of that.

**457,600 pairs each, and `scan`, `guarded` and `codepoints` agree with the
reference on all of them and are antisymmetric on all of them.** `native` is
wrong on 43,951 — which is the one number in this section worth keeping, because
it is what "invisible in ordinary use" costs once a program holds text that is
not Latin: 9.6% of the pairs, over an alphabet four of whose fifteen characters
are astral.

Re-running the timings on the harness's node (22.22.3, under devbox, which is
the node the fork runs) reproduces §T13.2 closely: 24.6 ns/cmp for `guarded` on
short ASCII, 30.0 on the long-shared-prefix shape where `scan` is 108.8, and
7.2 ms for the 100 sorts against `scan`'s 23.0 — 2.5× native against 9.2×.

The decision does not depend on that runtime, but the margin does, and it is
worth writing down which number is which. On node 18.19.1 the same file gives
`guarded` 39.4 ns and `scan` 99.2 on that shape — 1.8× native against 4.4×. So
`guarded` is 3.6× faster than `scan` on node 22 and 2.5× faster on node 18, and
in the sort 3.2× and 2.4×. It wins on both; the eight-fold-against-native figure
§T13.2 quoted for `scan` is a node 22 number and node 18 shows half of it. What
is stable across the two is the ordering and the reason for it: `scan` pays an
interpreted loop per unit of the shared prefix and `guarded` pays two native
regex scans instead.

### T14.3 · What the gates say

- **`run.py`: 365 case-runs, 292 pass, 24 known divergences, 49 skips, no
  failures.** It was 288 and 28. The four are one case on four targets:
  `accept/string-compare-codepoint-order` named all five and names `stock-gren`
  alone now, which is the shape `accept/char-compare-codepoint-order` has had
  since §T12.7 and for the same upstream defect, `core#143`. No other case moved
  in either direction.
- **`core-golden.py`: 55 items updated.** `deps.sha256` moves for
  `gren-lang-core.String`, as predicted. The `link/*.txt` prediction was wrong:
  51 of them **gain** a line rather than swapping one — each one's `missing N`
  becomes `N + 1`, with `String.compare <- String.$i$Ord$String$compare` added
  and `Utils.compare` still sitting there. Of course it is: `Utils.compare` is `Ord Int`'s
  method too, and `Ord Int` is reached by every program that has a number in it.
  `bindings` is unchanged in all 51, and no case's Core changed — `compare` at a
  `String` is a call to a class method in the IR either way, and which kernel
  name the instance body reaches is a `core` question, not a Core one.
- **`wire.py`: 118 modules, clean, and its `SIZES.txt` moves by one byte** —
  the *text* line, not the encoded one. That is the interning working: the wire
  writes a kernel reference as a module index and a name, `Gren.Kernel.String`
  was already in `String`'s Core (`append`, `join`, `popFirst` and a dozen
  more), and the name is `compare` either way, so the encoding is unchanged; the
  `Core.Pretty` text spells the module out and `String` is one character longer
  than `Utils`.
- **`fmt.py` (55 items, no Core moved), `cache.py` (54 cases built twice,
  byte-identical), `spike.py` (7 programs) and `repl.py` (20 comparisons, the
  same 20 known divergences): all unchanged.** The spike is
  untouched for the reason §T13.4 gives: this is a kernel function and not a
  primitive, so there is no new `geng_prim_*` for its `absent` list to be empty
  of.

### T14.4 · `_Utils_cmp`'s array walk is now unreachable from Gren

§T13.1 predicted it and it holds. Four instance bodies still name
`Gren.Kernel.Utils.compare`, checked across the five vendored trees: `Ord Int`,
`Ord Bool`, `Ord Char` and `Ord Float`'s non-NaN branch. Every one of them hands
it a JavaScript number or boolean, so every one takes the `typeof x !== "object"`
line, and the `for` loop underneath — the array walk, plus the `x.length -
y.length` at the end — has no caller: `Ord (Array a)` is written in Gren over
the element's witness, and the six kernel functions that could still reach it
(`_Utils_lt`/`le`/`gt`/`ge`, `_Array_sort`, `_Array_sortBy`) are the ones §T13.1
found unreferenced.

So `_Utils_cmp` is a three-line numeric comparison wearing a walker's shape.
Saying so is this step's contribution; deleting it belongs with the six, and
neither is step 2's work.

### T14.5 · What step 2 does not touch

The three tables still do not exist, so `toUpper`, `trim` and `Inspect`'s
printable test are still JavaScript's answers rather than Unicode's.
`firstIndexOf`, `lastIndexOf` and `indices` still answer in code units (§T2,
`core#148`) — that is step 3 and it is independent of this one. Graphemes still
do not exist. The `*Units` family is still in `core` and still hands out a number
that is not a `Char` (§T12.5). And D8 still does not produce the `str_*`
primitives (§T6, §T13.4): when a backend that is not JavaScript needs this
comparison, `str_cmp` is where it goes and this kernel function is what it
replaces.

---

## T15 · Step 3 · An index is a codepoint index — **DONE, 2026-09-12**

§T2 measured this one and called it cheap. It was not expensive, but it was not
one edit either: the three functions convert, two more had to agree with them
about what a match is, one caller in `core` is in the other unit model and had to
keep it, and a question §T2 did not ask — what a match that lands inside a
character means — turned into D160 and an upstream report.

**What changed.** `firstIndexOf`, `lastIndexOf` and `indices` answer codepoint
indices. Their signatures are unchanged and so is the Core: `String.gren` names
the same three kernel functions and the bodies moved underneath.

### T15.1 · Two questions, kept apart, and that is what makes it cheap

A unit offset raises two questions and they have very different costs.

**Does the match land on codepoint boundaries?** Two `charCodeAt`s at each end,
no scan. A UTF-16 offset is inside a surrogate pair exactly when the unit before
it is a lead and the unit at it is a trail, and that is `_String_splitsPair`.

**What codepoint offset does a unit offset correspond to?** The unit offset minus
the number of surrogate *pairs* that start before it — a pair is the only thing
that spends two units on one codepoint, and a lone surrogate is one codepoint of
one unit and must not be counted. That one needs a walk, and §T15.2 is about
making the walk native.

Keeping them apart is the whole design. The alignment test is the one that runs
on every match, and it is free; the conversion is the one that costs, and it runs
once per answer.

### T15.2 · What a codepoint index costs, measured

`bench/js_string_index.js`, node 22.22.3 under devbox, best of five. Five ways
to convert a unit offset, checked against `Array.from(str.slice(0, i)).length`
on fourteen stated rows and then on 200,000 random strings and offsets:

| candidate | what it does |
|---|---|
| `units` | no conversion. The answer we had, and the ceiling |
| `scan` | `charCodeAt` over the prefix, counting pairs |
| `guarded` | a regex test for any surrogate in the whole string, then `scan`. §T13.3's shape, which is what step 2 shipped |
| `pairScan` | a `/[\uD800-\uDBFF][\uDC00-\uDFFF]/g` exec loop, counting matches that start before the offset, stopping at the first that does not |
| `arrayFrom` | `Array.from(str.slice(0, i)).length` |

2000 conversions over 64 distinct 30 KB strings, in microseconds per conversion:

| shape | `units` | `scan` | `guarded` | `pairScan` | `arrayFrom` |
|---|---|---|---|---|---|
| ascii, offset near the start | 0.03 | 0.25 | 0.014 | 0.016 | 0.15 |
| ascii, offset near the end | 0.005 | **179** | 0.014 | **0.016** | 207 |
| two-byte, no surrogates, near the end | 0.005 | 175 | 18.6 | 18.9 | 221 |
| astral every 500, near the end | 0.005 | 180 | **174** | **20.3** | 215 |

**`pairScan` is the answer** and the last row is why: `guarded`'s regex says
"there is a surrogate somewhere" and then hands the work to the same interpreted
loop, so it is 174 µs where `pairScan` is 20. Step 2's shape does not transfer,
because step 2's guard answered the whole question and this one only answers half
of it.

`indices` is a second choice on top, because it answers every match:

| way | ascii | two-byte, no surrogates | astral every 500 |
|---|---|---|---|
| `units` (wrong) | 0.2 ms | 0.2 | 0.2 |
| per match, `scan` | 1042 | 1042 | 1085 |
| per match, `guarded` | 0.3 | 222 | 1048 |
| per match, `pairScan` | 0.3 | 222 | 125 |
| **one pass of the pair regex** | **0.2** | **0.3** | **0.4** |

Eight calls over 30 KB sources with 1500 matches each. Converting per match is
quadratic in the string; the unit offsets come out increasing, so one pass of the
regex converts all of them, and that is what shipped.

### T15.3 · The number that is not about this code at all

The first run of the benchmark said a whole-string regex scan of 30 KB took
12 nanoseconds, which is faster than reading the string. The benchmark was wrong
in the obvious way as well — one `(string, offset)` pair timed repeatedly, which
lets a cache answer — and fixing that to 64 distinct strings changed nothing.
The number is real:

| 1000 distinct 30 KB strings | `/[\uD800-\uDFFF]/.test` | `PAIR.exec` |
|---|---|---|
| one byte per character (Latin-1) | 0.049 µs | 0.061 µs |
| two bytes per character, no surrogates | 19.5 µs | 19.6 µs |

**V8 stores a string whose every character is at or below U+00FF in one byte per
character, and no such string can contain a surrogate**, so the search is decided
from the string's kind and never reads it. Four hundred times, and the line it
falls on is "does this string hold a character above U+00FF", not "does it hold a
surrogate".

What was measured is the timing; the one-byte representation is the explanation
that fits it, and it is V8's documented one. Measured on node 22.22.3 only —
nothing here depends on other engines doing the same, because the fork runs on
node, and a runtime without the short circuit pays one native scan, which is the
two-byte row and not a different design.

That is why the conversion is free on source code, which is the input this
compiler actually has, and it is why the table in §T15.2 needs the two-byte row:
without it every candidate looks free and the one that is 174 µs on real input
looks like the one that is 0.014.

It also says something about step 2. `_String_compare`'s guard (§T13.3) has the
same property — free on Latin-1, a real scan on a two-byte string — which §T13.2
measured without knowing it: its "short ASCII keys" and "identifier keys" shapes
are both one-byte, so the 2.5× it reported is the one-byte number. Nothing to
change, and worth writing down before someone measures it again and is surprised.

### T15.4 · D160, and the case that caught the fork checking one end

> **D160: a match that does not land on codepoint boundaries at both ends is not
> a match.** `firstIndexOf`, `lastIndexOf`, `indices`, `contains`, `startsWith`
> and `endsWith` all skip it. An index into a `String` is a codepoint index, and
> the promise that makes one useful is that slicing at it returns the needle;
> for a match inside a character there is no index that keeps that promise, so
> the honest answer is that there is nothing there.

It is reachable, by five routes checked against stock 7.4.2: `sliceUnits` cutting
a pair, `getUnit` handing back half of one as a `Char`, `foldlUnits` doing the
same, a `\u{DD1E}` escape in a literal, and `Char.fromCode 0xDD1E`. A surrogate
is a codepoint, so anything that turns a codepoint into a `String` can make one.

**Three of the five are already closed in the fork and the other two are dated.**
`Char.fromCode` refuses a surrogate as of step 1 — C8's two valid ranges, §T12.3 —
and the escape is §T12.4's open item, where `compiler-common`'s parser already
refuses what the Haskell one accepts. What is left is the `*Units` family, which
leaves `core` at step 6 (§T4). So D160's guard is a rule the fork will soon have
almost no way to exercise, which is the right shape for it: the corpus case is
what keeps it honest, and stock has all five routes open.

**The corpus case caught the first implementation checking only the start of the
match.** `accept/string-index-surrogate-half` was written to pin D160 and its
`startsWith the lead half` row failed: the *lead* half of `𝄞` matches at offset
0, which is aligned at the start and runs out in the middle. Both ends, and the
fix was one function.

The needles in that case are made with `sliceUnits` rather than escapes, so it
depends on nothing the two frontends disagree about (§T12.4) and it runs under
`fmt.py` like any other case.

**Stock has this too, and it is a second report.** `contains`, `startsWith` and
`endsWith` there say a string contains half of one of its characters, and the
three index functions hand back an offset pointing between the two halves of a
codepoint — which is not `core#148`'s "wrong unit", because there is no right
unit to convert it to. `docs/upstream/core-string-matches-half-a-surrogate-pair.md`
is the report and `~/prj/gren-bug-reports/2026-09-12-string-half-surrogate` the
reproduction; **filed 2026-09-12 as core#150** after review. The tracker was
checked first: `core#148`, `#143`, `#138`, `#130` and `#129` are the neighbouring
issues and none of them is this.

### T15.5 · §T4's table was short by two, and the parser keeps its units

§T4 counted `String.Parser.Advanced`'s uses of the units family as `unitLength`,
`getUnit` and `sliceUnits`, ten call sites. It missed two more, and step 3 is
what found them: `findSubString` and `isSubString` call `String.firstIndexOf` and
`String.indices` on slices they took in units, and they add what comes back to a
unit offset. `findSubString`'s `newOffset = offset + idx` is the arithmetic that
would have broken silently — `newRow` is a count and survives either unit, and
`newCol` would have quietly become a *better* answer, a codepoint column where
today it is a unit column.

That module is `compiler-common`'s parser, so `geng fmt` is what would have felt
it, and `fmt.py` is the gate that would have caught it. It did not have to,
because the two call sites moved to `Gren.Kernel.String.indexOfUnits` and
`indexesUnits` — the old bodies, kept for the one caller that is explicitly in
the unit model.

**They are not exposed from `String`.** The `*Units` family stays at five
functions and D8's plan for it (§T4, step 6) is unchanged: adding two more to a
family that is leaving would be paying twice. A kernel call from inside `core`
costs no public API and dies with the offset model it serves.

The choice not made here is the one §T9's first question is about. Rewriting the
offset model to codepoints is step 6 and it needs an answer about `String.Parser`'s
performance first; step 3 does not need it and does not force it.

### T15.6 · What the gates say

- **`run.py`: 370 case-runs, 300 pass, 21 known divergences, 49 skips, no
  failures.** It was 365, 292 and 24. `accept/string-index-units` goes from all
  five targets to `stock-gren` alone, and `accept/string-index-surrogate-half` is
  new — five runs, four green, `stock-gren` in its `divergence.txt`. Both `core`
  cases in §T11's table that were red for a reason other than the tables are now
  green.
- **`core-golden.py`: 56 items, and only the new case and `deps.sha256` moved.**
  No `link/*.txt` changed at all, which is the interesting half: `String.gren`
  names the same three kernel functions it always did, so the Core is identical
  and only the JavaScript underneath is different. `deps.sha256` moved for
  `gren-lang-core.String.Parser.Advanced` — the two call sites — and **not** for
  `gren-lang-core.String`, whose only change this step is documentation.
- **`fmt.py`: 56 items, no Core moved.** That is the check that §T15.5 worked:
  `compiler-common`'s parser runs on every corpus source through this gate, and
  it formats every one of them to the same Core as before.
- **`wire.py` (119 modules, up one with the new case), `cache.py` (55 cases built
  twice, byte-identical), `spike.py` (7 programs) and `repl.py` (20 comparisons,
  the same 20 known divergences): all clean.**

### T15.7 · What step 3 does not touch

The three Unicode tables still do not exist, so `toUpper`, `trim` and `Inspect`'s
printable test are still JavaScript's answers (step 4, and it is where the bulk
of the work is). Graphemes still do not exist. The `*Units` family is still in
`core`, still five functions, and still hands out a number that is not a `Char`
(§T12.5) — and it now has two kernel-private companions that leave with it. D8
still does not produce the `str_*` primitives (§T6), so `index_of` is a kernel
function like `cmp` before it.

Steps 1, 2 and 3 were the three independent ones and they are done. Step 4 is
next and is not independent of anything: it is the tables, and every one of them
needs §T9's second question answered — which Unicode version to pin.

## T16 · Step 4 · The pin, the generator, and the first table — **`White_Space` DONE, 2026-09-12**

Step 4 is the three tables, and it is the step where the bulk of D8's work is.
This section is its first third: **§T9's second question is answered** (D161),
`scripts/ucd.sh` and `scripts/unicode-tables.py` exist, and the `White_Space`
table is wired up — `trim`, `trimLeft`, `trimRight` and `words` are Geng now,
and `accept/string-trim-whitespace` is green on the four fork targets after
being red on all five since the corpus was seeded.

The generator writes all three tables, because there is one generator and one
pin and splitting them across three commits would mean three versions of the
same file. What the other two tables do not have yet is a consumer: §T17 is
`toUpper`/`toLower` and §T18 is `Inspect`'s printable test. Under R1 that costs
a program nothing — the link summary for `string-trim-whitespace` gained
twenty-six bindings and none of them is a case table.

### T16.1 · D161 · The pin is 17.0.0, and the UCD is vendored

> **D161: `core` pins Unicode 17.0.0. The UCD files the generator reads are
> vendored under `vendor/unicode/<version>/`, fetched and checksummed by
> `scripts/ucd.sh` from `scripts/ucd-pins.tsv`, and the tables generated from
> them are checked in.**

This is §T9's second question, and both halves of it had a leaning that the
facts confirmed.

**Which version.** 17.0.0 is what `Public/UCD/latest` resolved to on 2026-09-12;
18.0.0 exists as a directory on unicode.org and redirects to `Public/draft/`,
which is the answer to whether to pin it. Nothing else was in the running: U3
makes the version part of the language version and bumps it at a minor, so
pinning a draft would mean the first bump is a correction rather than a Unicode
release.

**Two nodes on this machine carry two Unicode versions**, which is U2's
argument without needing a second backend at all. The devbox node is 22, ICU
78.3, Unicode 17.0 — the pinned version exactly. The system node is 18.19.1, ICU
74.2, Unicode 15.1. Same machine, same language, same program, and a `toUpper`
of a character assigned in 16.0 answers differently depending on which one runs
it. The table is not bought to fix a wrong answer on JavaScript; it is bought so
that the answer stops depending on which ICU happens to be underneath.

**Where the files live.** Vendored, for the reason the leaning gave — a
generator that needs the network is a gate that cannot run — and with one
addition the leaning did not have. **The checksum is the pin and the URL is
not.** `Public/<version>/` is immutable once a version is final, but a fetch
that quietly returned something else would put a wrong table in `core` with
nothing to say so, and `scripts/ucd.sh --verify` is a check that needs no
network at all.

Only the three files the generator reads are pinned: `UnicodeData.txt`,
`PropList.txt` and `SpecialCasing.txt`. Step 5's four — `GraphemeBreakProperty.txt`,
`DerivedCoreProperties.txt`, `emoji-data.txt` and `GraphemeBreakTest.txt` — get
rows when something reads them, because a checksum nothing verifies is not a pin.

`Unicode.version : String` is U3's constant and is generated with the tables, so
the pin cannot drift from what the tables were built from.

### T16.2 · What the table costs, measured

`str.trim()` is one call into a C++ scanner. `String.trim` is now a Geng loop
that asks `Unicode.Lookup.isWhitespace` once per character it strips. The
difference is the price of U2, and `bench/unicode-tables` and
`bench/js_unicode.js` are the two halves of the measurement: the same two loops,
one in Geng against the table and one in JavaScript against the host.

Node 22, this machine, node's own startup (0.02 s) subtracted:

| shape | per call, no passes | per call, specialized | node's own |
|---|---|---|---|
| `trim` of a short padded line | 0.90 µs | **0.35 µs** | 0.034 µs |
| `words` of a 1 KB ASCII paragraph | 195 µs | **85 µs** | 4.3 µs |

Two things in that table are worth more than the ratios.

**The ASCII fast path halves it, and it is generated rather than written.** The
first version searched the ranges for every character: eleven ranges, four or
five `Array.get`s, and therefore four or five `Maybe`s allocated *per character*
— because `Array.get` has no other shape. Codepoints 0 to 127 are now four
32-bit words in a record, so ASCII is a field read and two integer operations
and no allocation. `trim` went from 1.7 µs to 0.90 and `words` from 355 to 195 at
the no-passes setting where both were measured. The words come out of
`scripts/unicode-tables.py`, from the same ranges the search reads, which is
what makes this an optimization rather than a second copy of the property that
can drift: a hand-written `code == 0x20 || (code >= 0x09 && code <= 0x0D)` is
correct today and is exactly the thing U2 exists to stop anyone writing.

**The rest is not the table.** A CPU profile of the `words` loop puts 39% in
anonymous functions, 24% in `A2`, 15% in the garbage collector, 8% in
`_Utils_update` — and 6% in `Basics.lt` and `Ord Int`'s `compare`, which is the
interesting one. `a < b` at `Int` emits `A2(Basics$lt($i$Ord$Int), a, b)`: the
dictionary application builds a **fresh `F2` closure on every comparison**, and
the comparison itself is a kernel call that returns an `Order` value which is
then tested. `asciiBit` makes three such comparisons and `isWhitespace` a
fourth. That is not this work's cost and not this work's to fix — it is what the
specializer is for, and the specialized column above is 2.3 to 2.6× the
un-specialized one almost entirely because of it. It is registered in `open-items.md`, because
what it says is that **`geng-hs`, the target with no passes, is not a pipeline
anyone should ship**, and nothing had put a number on that before.

`Unicode.Lookup.asciiBit` is 1.1% of the profile. The table is not the expensive
part of the table.

### T16.3 · `words` had a defect in it, and it is upstream's

`words` is the fourth function on the `White_Space` table, and writing it in
Geng meant deciding what it answers for a string that has no words in it.
Stock's answer is `[ "" ]` — one word, and that word is empty. So is
`words "   "`, because `str.trim().split(/\s+/g)` turns every whitespace-only
input into the empty-string case and `"".split` is `[ "" ]` for every separator.

It is a defect rather than a choice because `words` drops empty pieces
everywhere else: `words " a "` is `[ "a" ]` and a run of whitespace between two
words does not produce an empty word between them, so every caller may assume a
word is non-empty, and exactly one input breaks that assumption.
`docs/upstream/core-words-of-nothing-is-one-empty-word.md` is the report,
**filed 2026-09-12 as core#151** after review; the runnable reproduction is
`~/prj/gren-bug-reports/2026-09-12-words-of-nothing`. The fork answers `[]`.

The tracker was checked first and nothing in it covered this — `gh issue list`
over `gren-lang/core` has `core#144` on `String.Parser.keyword` and `core#55` on
`split`'s capture groups, and neither is it.

Five rows went into `accept/string-trim-whitespace` for it rather than into a
case of its own, because `trim` and `words` read the same table and the rows
that catch the defect sit next to the rows that catch the whitespace divergence:
`words` does not split `a<NEL>b` and does split `a<ZWNBSP>b`, which is the trim
rows' pair of codepoints asked of the function that splits.

### T16.4 · What the gates say

- `accept/string-trim-whitespace` is **green on the four fork targets** and
  `stock-gren` is alone in its `divergence.txt`, which is the shape steps 2 and
  3 left behind them. **Three of the four cases this survey opened with as red
  on every target are now green**; `string-case-mapping` is the fourth and is
  §T17's.
- `harness/run.py`: 370 case-runs, 17 known divergences, no failures.
- `harness/core-golden.py`: `Case.core` and the link summary for
  `string-trim-whitespace` moved, and `deps.sha256` moved for `String` and the
  three new `Unicode*` modules. The link summary is the readable half — three
  `missing` lines for the kernel's `trim`, `trimLeft` and `trimRight` are gone,
  `Array.get`, `String.popLast` and `String.pushLast` have arrived, and the
  binding count went from 99 to 125.
- `harness/fmt.py`, `harness/cache.py`, `harness/repl.py`: unmoved.
- `scripts/unicode-tables.py --check` is the generator's own gate, in
  `scripts/ryu-tables.py`'s shape and for its reason.

`Gren/Kernel/String.js` lost four functions and gained a comment saying where
they went. Nothing in `core` calls `str.trim()` any more.

### T16.5 · What step 4 has left

The case-mapping table and the category table are generated and have no reader.
§T17 is `toUpper` and `toLower` over the first, which turns
`accept/string-case-mapping` green except for `Final_Sigma`, which U2 gives up
on purpose. §T18 is `Inspect.escape` over the second, which needs
`accept/inspect-nonprintable` written — U6 asks for one character from each of
U2's classes — and which is where R5's rule stops being approximately true.

The bundle-size measurement U2 owes R1 comes after both, because it is a
measurement of three tables and only one of them is reachable from a program
today.

## T17 · Step 4 · Case mapping is the fork's, at a pinned version — **DONE, 2026-09-12**

`toUpper` and `toLower` are Geng now, over the table `scripts/unicode-tables.py`
generates. `accept/string-case-mapping` is green on the four fork targets and
`stock-gren` is alone in its `divergence.txt` — which closes the last of the
four cases this survey opened with as red on **every** target.

`toUpperCase()` and `toLowerCase()` are out of `Gren/Kernel/String.js`. Here the
host was not wrong so much as dated, which is a distinction the two new corpus
rows make concrete rather than argue.

### T17.1 · Two tables, three cases, and one of them is nearly every character

`UnicodeData.txt`'s fields 12 and 13 give 1,505 uppercase and 1,488 lowercase
simple mappings; the unconditional entries of `SpecialCasing.txt` override 103
of them and add the multi-codepoint ones. U2 takes the conditional entries not
at all, which costs `Final_Sigma` and nothing else that a program will notice.

What makes the table small is that case mappings come in alphabets. Sorted and
run-length encoded by *distance* — `[lo, hi, delta]`, every codepoint from `lo`
to `hi` mapping to itself plus `delta` — 1,580 uppercase pairs become **688
runs** and 1,488 lowercase pairs become **677**. The mappings that produce more
than one codepoint cannot be a delta and are a second, tiny table: 102 entries
for the uppercase (`ß` → `SS` and its kind) and **one** for the lowercase,
U+0130, the dotted capital I.

The two tables cannot both hold a codepoint, and that is a property of the
generator rather than a coincidence: a multi-codepoint mapping is exactly what
breaks a run. So `String.mapCase` asks them in the order they are cheap and the
order does not affect the answer — a delta, then an expansion, then the
character itself, which is what nearly every character of nearly every string
gets.

**`Unicode.Lookup` still does not mention `String`**, which is why a case
mapping comes back as an `Int` distance and an `Array Char` rather than as text:
`String` imports `Unicode.Lookup`, so a `String` in a signature there would be
an import cycle. `String.mapCase` is the only place that knows how to turn
either into a string.

### T17.2 · What it costs, and the ASCII run that is checked rather than assumed

Same benchmark as §T16.2, a third shape added: `String.toUpper` over short
mixed-case words, mostly ASCII with an accented and a Greek one so that the run
table is reached and not only its ASCII end.

| shape | per call, no passes | per call, specialized | node's own |
|---|---|---|---|
| `trim` of a short padded line | 0.85 µs | **0.33 µs** | 0.034 µs |
| `words` of a 1 KB ASCII paragraph | 190 µs | **85 µs** | 4.2 µs |
| `toUpper` of a short word | 1.75 µs | **0.55 µs** | 0.044 µs |

The `toUpper` row is 3× better than the first version measured, and for §T16.2's
reason in a second shape. **ASCII is one run in each direction and nothing else
below 128 maps at all** — `a`-`z` at −32 and `A`-`Z` at +32 — so a letter does
not have to binary-search 688 entries and then miss in the expansion table. The
first version did: 5.15 µs and 1.45 µs, against 1.75 and 0.55 now.

What makes that safe is that it is **checked and not assumed**. The generator
pulls the ASCII run out of the table it is already building, and raises if a
future Unicode gives some other codepoint below 128 a mapping or makes an ASCII
mapping longer than one codepoint:

    if len(below) != 1 or below[0][1] >= 128:
        raise SystemExit(f"{what}: ASCII is no longer one run: {below}")

That check is the difference between an optimization and a second copy of the
property. A hand-written `if code >= 0x61 && code <= 0x7A then code - 32` is
correct today and is precisely the thing U2 exists to stop anyone writing.

### T17.3 · The R1 number, early, because a neighbour package forced it

U2 owes R1 a bundle-size measurement and §T11 puts it after all three tables.
Two of the three have readers now and the third has none, so here is two thirds
of it — and the reason not to wait is that the link summaries said something
nobody had predicted.

**Every corpus program's link summary moved**, not just the case-mapping one.
`gren-lang/node`'s `Node.platformFromString` and `archFromString` call
`String.toLower` on `process.platform` and `process.arch`, so every node program
in the corpus now reaches the lowercase table. Emitted with `--optimize`:

| program | total | tables in it |
|---|---|---|
| `bench/unicode-tables` `Trims` | 144,931 B | `lowerRuns` 10,486 + `lowerMulti*` 23 + `whitespaceRanges` 123 = **10,632 B, 7.3%** |
| `bench/unicode-tables` `Uppers` | 155,467 B | both directions, 23,845 B, **15.3%** |

Three things are in that table.

**R1's dead-code elimination works at the granularity U2 assumed.** `upperRuns`
is *absent* from the first program and `nonPrintableRanges` from both: a table
with no reader costs nothing, which is the claim U2 made and nobody had
checked.

**U2's size estimate was optimistic by about 2.4×.** It guessed ~10 KB minified
for case mapping in *both* directions; one direction alone is 10.5 KB as
emitted, and minification does not compress a list of integers. `unicode.md`'s
estimate table now carries the measured numbers beside the guesses.

**And 10 KB is in every node program for a five-letter ASCII string.** U2 wrote
that "a program that never calls `toUpper` ships no case table, so the cost
lands only where the function is used", which is true and turns out not to be
the reassurance it reads as: the function is used, one package over, on
`"linux"`. That is registered in `open-items.md` rather than fixed here —
`process.platform` is documented lowercase so the call could simply go, but
deleting a defensive `toLower` from a second vendored package is a decision of
its own and not this section's.

### T17.4 · The two new corpus rows, and what they caught

U6 asked for "a character assigned in the pinned version's most recent release"
and §T11 recorded that it could not be written because there was no pinned
version. There is now, so it is written — twice, because there are two questions
in it:

| row | why |
|---|---|
| `toLower U+A7CE` | LATIN CAPITAL LETTER PHARYNGEAL VOICED FRICATIVE, assigned in 17.0, inside the BMP |
| `toLower U+16EA0` | BERIA ERFE CAPITAL LETTER ARKAB — a bicameral *script* added in 17.0, and **astral**, so the row also asks whether a mapping survives a character stored as two code units |

**The interesting part is what the harness's own node does with them**: it
agrees. The devbox node is 22, ICU 78.3, Unicode 17.0 — the same version D161
pins — so `stock-gren` answers 93883 for the second row exactly as the fork
does. The system node on the same machine is 18.19.1, ICU 74.2, Unicode 15.1,
and it answers **93856**: U+16EA0 is unassigned there and an unassigned
character lowercases to itself.

Same call, same machine, two answers, and nothing in the program says which one
it gets. U2's argument had been made from two *backends* until now; this is it
made from two runtimes of one backend, and it is the sharpest form of it. The
`divergence.txt` records it, because that agreement is an accident of which node
is on the PATH and the corpus should not be able to be read as saying otherwise.

`accept/unicode-version` is new and small: `Unicode.version` is `"17.0.0"`, and
one `trim` row beside it so the case says the constant and the tables come from
the same place. It is the first case that is **expected to change** — U3 says a
Unicode bump is a minor version of the language and that every corpus entry
whose output moves is listed in the release notes, and this is the entry that
says a bump happened at all. It needs a feature, `unicode-version`, because
stock has no `Unicode` module to import.

### T17.5 · What the gates say

- `accept/string-case-mapping` names `stock-gren` alone, and `Final_Sigma` is
  the only row it disagrees about — which U2 gives up on purpose and which is
  still the corpus's only divergence that is not a defect in stock Gren.
- `accept/unicode-version` is new: green on the four fork targets, skipped on
  `stock-gren`.
- `harness/run.py`: 375 case-runs, 13 known divergences, no failures. Four fewer
  divergences than before §T16, and all four are `string-case-mapping`'s.
- `harness/core-golden.py`: 54 files moved, which is §T17.3's finding in the
  form it was found — every program that reaches `gren-lang/node` reaches the
  lowercase table.
- `harness/fmt.py`, `harness/cache.py`, `harness/repl.py`: unmoved.

### T17.6 · What step 4 has left

One table and one reader: the `C*`/`Z*` category slice and `Inspect.escape`
(§T18). `accept/inspect-nonprintable` has to be written — U6 wants one character
from each of U2's classes — and it is where R5's "any other non-printable"
stops being approximately true, since what `Inspect` escapes today is
`< 0x20` and `0x7F` and nothing else.

The third of the R1 measurement follows it, and then step 4 is done.

## T18 · Step 4 · R5's "non-printable" is a definition now — **STEP 4 DONE, 2026-09-12**

`Inspect.escape` asks `Unicode.Lookup.isNonPrintable` instead of testing
`code < 0x20 || code == 0x7F`, `accept/inspect-nonprintable` is written and
green, and **step 4 is finished**: three tables, three readers, one generator,
one pin.

### T18.1 · One line of code and a rule that changed meaning

The edit is one condition. What it changes is what R5 *means*.

R5 has said since it was written that `inspect` escapes "any other
non-printable as `\u{XXXX}` with uppercase hex and no leading zeros", and until
today nothing said what non-printable was — so `Inspect` tested the C0 controls
and DELETE, which is the set every C programmer means by the word and is not a
Unicode category at all. U2 is what defines it: `Cc`, `Cf`, `Cs`, `Co`, `Cn`,
`Zl`, `Zp`, and `Zs` other than U+0020 itself.

Five of those eight classes used to print as themselves. The one worth naming
is `Zs`: U+00A0 is a no-break space, it looks exactly like a space, and
`inspect "a\u{00A0}b"` used to render it as a space — which is how an invisible
character gets into a log line, survives the one tool whose job is to make
values visible, and is still there an hour later. It is `"a\u{A0}b"` now.

**`Cn` is the class with consequences.** An unassigned codepoint is
non-printable, so `inspect` of a character nobody has defined prints its number.
That is right — there is nothing to print — and it means a program's output
moves when the pin moves, which is exactly what U3 makes a minor version of the
language. `accept/inspect-nonprintable`'s U+0378 row is the entry that says so.

**`Cs` is in the table and unreachable from the corpus.** A surrogate is a `Cs`
and the ranges have them, but there is no way to write one in a corpus source:
`\u{D800}` is what the two frontends disagree about (§T12.4) and `Char.fromCode`
refuses it under C8. The case says that rather than pretending otherwise, and it
is the open item in `open-items.md` about the escape, not a hole in the table.

### T18.2 · The R1 measurement, finished

U2 owed R1 a bundle-size number for the three tables and §T17.3 paid two thirds
of it early. Here is the whole of it, from one program that trims, uppercases
and inspects, emitted with `--optimize`:

| table | U2's estimate | measured |
|---|---|---|
| case mapping, both directions | ~10 KB minified | 23,845 B |
| general category, `C*`/`Z*` only | ~4 KB | 10,198 B |
| `White_Space` | "none worth the name" | 123 B |
| **all three** | ~14 KB | **34,166 B, 20.1% of a 169,828 B program** |

The estimates were low by about 2.4× and 2.5×, consistently enough that the
cause is one thing: they counted entries and not digits. A range is two numbers
of up to six digits plus two commas, and minification does not shorten a number.

**What is not wrong is R1.** Dead-code elimination is doing precisely what U2
assumed, at the granularity U2 assumed: in the program that only inspects,
`upperRuns` and `whitespaceRanges` are *absent*; in the one that only trims,
`upperRuns` and `nonPrintableRanges` are absent. A table with no reader costs
nothing, and that had never been checked.

The uncomfortable number is §T17.3's and it is unchanged: `gren-lang/node` calls
`String.toLower` on `process.platform`, so `lowerRuns` — 10,486 B of the 34,166
— is in every node program whether or not it ever asked for a case mapping. It
is registered rather than fixed, with three ways out and no decision.

### T18.3 · What the gates say

- `accept/inspect-nonprintable` is **new and green** on the four fork targets
  and skipped on `stock-gren`, which has neither `Inspect` nor the tables. It
  was green the first time it ran, which is worth saying because it was written
  against U2's list of classes rather than against the implementation.
- `harness/run.py`: 380 case-runs, 13 known divergences, no failures.
- `harness/core-golden.py`: only `inspect-core-types` and `inspect-format` moved
  — five bindings and four fields each — because `Inspect` is the only module
  that changed and nothing else reaches it. A much smaller blast radius than
  §T17's, and for the same reason that one was large: what a link summary
  records is reachability.
- `harness/fmt.py`, `harness/cache.py`, `harness/repl.py`: unmoved.

### T18.4 · Step 4 is done, and what step 5 inherits

All of §T5's first four rows exist and are read. What the table below still owes
is step 5's, and step 5 now starts from a much shorter list than it would have:

| piece | state |
|---|---|
| `White_Space` | done, §T16 |
| simple case mapping | done, §T17 |
| unconditional special casing | done, §T17 |
| general category, `C*`/`Z*` | done, §T18 |
| `Grapheme_Cluster_Break` | done, §T19 |
| `Extended_Pictographic` | done, §T19 |
| `Indic_Conjunct_Break` | done, §T19 |
| `GraphemeBreakTest.txt` | done, §T19 — the corpus case, generated from it |
| `Unicode.version` | done, §T16 |

Step 5 needs four more UCD files, and `scripts/ucd-pins.tsv` gets four rows when
something reads them — the generator, `scripts/unicode-tables.py`, is already
the shape that wants them, and `harness/`'s next gate is a conformance file
rather than an authored table (§T7 says why that is not a D68 violation).

Three things step 5 inherits that step 4 did not have: a pinned version to
generate against, a `--check` that fails when the checked-in tables are not what
the generator produces, and the measured knowledge that a range table costs
about 14 bytes an entry — so the ~1,400 grapheme-break ranges are about 20 KB
and that is worth knowing *before* choosing a representation, which is the one
thing §T5's estimates could not tell anybody.

*All five rows are done (§T19). The three properties went in as **one** table
rather than three, because one search answers all three questions; the four
files are pinned; and the 20 KB estimate landed at 28.7 KB tabulated and
14.3 KB once D162 computed the Hangul half of it. The per-entry number was right
and the entry count was not: a grapheme range carries three numbers.*

## T19 · Step 5 · Graphemes, and the one file that is a specification — **DONE, 2026-09-12**

`String.graphemes`, `String.graphemeLength` and `String.foldlGraphemes` exist,
`Unicode.Grapheme` is UAX #29's sixteen rules in Geng, and
`corpus/accept/graphemes` is `GraphemeBreakTest.txt` for the pinned version —
**766 lines, in full, and green on the four fork targets the first time it ran.**

Step 5 was the step §T5 had the least of: four UCD files nobody had read, a
table nobody had sized, and an algorithm with more context in it than the other
three put together. What it cost was one module of 250 lines, four rows in
`scripts/ucd-pins.tsv`, and a generator that grew a second job.

### T19.1 · Three properties, one table, one search

UAX #29 asks three questions of a character: its `Grapheme_Cluster_Break` class,
whether it is `Extended_Pictographic` (GB11's emoji rule), and its
`Indic_Conjunct_Break` value (GB9c's conjunct rule). §T5's table lists them as
three tables because the UCD publishes them as three files.

They are one table here, with the three answers **packed into one value** — the
class in the low four bits, the pictographic flag in the fifth, the `InCB` value
above it — because a segmenter asks all three of nearly every character it walks
and three tables would be three binary searches. `Unicode.Tables.graphemeClasses`
is what the packing means, generated beside the table so that the only place the
layout is written down is `scripts/unicode-tables.py`.

**`InCB=Extend` is not `GCB=Extend`, and at 17.0.0 the difference is one
codepoint.** GB9c joins two consonants across a linker and any number of
`InCB=Extend` marks, and a mark that is `GCB=Extend` without an `InCB` value
ends the sequence instead. Counted against the pinned database, the two sets
are the same 2,237 codepoints except for **U+200C ZERO WIDTH NON-JOINER**, which
is `GCB=Extend` and has no `InCB` value — and a ZWNJ is exactly what an author
writes to stop a conjunct from forming. So a segmenter that saved a table by
reusing the break class here would be right about every character but the one
whose job is to separate, in a script its author probably does not read. The
file's Devanagari rows are what catch it, which is the argument for running the
file rather than a sample of it.

### T19.2 · The case is generated from the file, and that is not D68's exception

`corpus/accept/graphemes` is written by `scripts/unicode-tables.py`, both
halves: the source holds each of the file's 766 lines as a string literal, and
`expected.txt` holds the clusters that line's `÷` marks say it makes. A
`case.json` key says so — `"generated-by"` — and `--check` on the generator is
what says the case still matches the file.

§T7 argued in advance that this does not violate D68 and the argument survives
contact: D68 forbids *capturing* an expectation from a run, because a capture
pins what the code does rather than what it should do. Nothing here ran. The ÷
positions are the specification, published by the body that defines the
algorithm, and deriving the expectation from them is authoring it from the
specification in the most literal sense available anywhere in this corpus.

What the file does not have is any line with no characters in it, and it asks
nothing of `graphemeLength` or `foldlGraphemes` at all — it is a file of
boundaries. So there is a second, hand-written case beside it:
**`accept/grapheme-api`**, twelve rows, which says that the empty string has no
graphemes, that the three functions are one walk, and that joining the clusters
back gives the string that went in. The first of those rows exists because
`words ""` was `[ "" ]` until §T16 and is an upstream report now (`core#151`):
closing a half-built piece at the end of a walk is exactly what
`foldlGraphemes` does, and it is exactly where that defect lives.

### T19.3 · What it costs, and the one measurement in this work that came out the other way

Two shapes, node 22 on this machine, node's own startup (0.02 s) subtracted:

| shape, per call | no passes | specialized | node's own |
|---|---|---|---|
| `graphemeLength` of a 1 KB ASCII paragraph (1,099 clusters) | 240 µs | **60 µs** | 280 µs |
| `graphemes` of the same paragraph | 465 µs | **255 µs** | 300 µs |
| `graphemes` of a short clustered string | 4.1 µs | **1.3 µs** | 3.7 µs |

**The fork is faster than the host, and that has not happened before in this
work.** §T16.2 measured `trim` at 10× node's own and `words` at 20×; here the
specialized walk is 4.7× *faster* than `Intl.Segmenter` over the same paragraph
and 2.8× faster on short strings. The honest reading is not that the Geng loop
beats ICU's algorithm — it is that the comparison is against an *API*:
`Intl.Segmenter` hands back an object per segment with its string, its index and
its input in it, and a program that only wants the count pays for all of it.
Which is worth knowing for a different reason than speed: the host's grapheme
API is the one place where U2's rule costs a program nothing at all to obey.

**Three quarters of `graphemes` is not segmentation.** The gap between rows one
and two — 60 µs against 255 µs for the same walk over the same paragraph — is
`Array.pushLast` copying a growing array once per cluster, 1,099 times. That is
`open-items.md`'s registered `pushLast` defect showing up at four times the cost
of the work it surrounds, and it is why the bench keeps both shapes: a reader
who measures only `graphemes` would conclude the tables are expensive.

### T19.4 · D162 · Half the table was arithmetic

> **D162: the Hangul syllable block is computed rather than tabulated.
> `Unicode.Lookup` answers `LV` and `LVT` from the block's base and step, and
> `scripts/unicode-tables.py` checks every codepoint of the block against
> `GraphemeBreakProperty.txt` before it drops those ranges from the table.**

The first version of the table had **1,631 ranges, 28,669 B emitted**. Half of
it — 798 ranges, 50.2% of the characters — was the Hangul syllables: 11,172
codepoints that the UCD writes out one syllable at a time because a
`codes ; value` file has no way to say a rule, and that Unicode §3.12 defines as
one. `LV` is every 28th codepoint from U+AC00 and `LVT` is the other 27.

U2 says no compression beyond ranges, and this is not a compression scheme: it
is the property's own definition, and the reason to trust it is not that it
looks right. The generator *derives* the block from the table — its bounds and
its step are read off the data, not written down — then checks all 11,172
codepoints against the file and refuses to generate anything if one disagrees,
which is the same shape as §T17.2's ASCII run check and §T19's ASCII class
check. A Unicode version that reshaped the block raises rather than quietly
answering the old thing.

| | ranges | emitted |
|---|---|---|
| tabulated | 1,631 | 28,669 B |
| computed (D162) | **833** | **14,305 B** |

With the three small bindings beside it — the class record, the ASCII control
bitmap, the block — the grapheme tables are **14,682 B, 8.9% of a 165,518 B
program**. U2 estimated ~10 KB and §T18.4 predicted ~20 KB from the measured
14 B an entry; the prediction was right about the shape and low by about a
quarter, because a grapheme range carries three numbers where a whitespace range
carries two. What D162 changes is which estimate the measurement embarrasses:
tabulated, this table is 2.9× U2's guess, and computed it is 1.5× — the closest
any of the four has come, where the other three were low by about 2.4×.

**R1 still does what U2 assumed.** `graphemeRanges` is absent from a program
that only trims, and `whitespaceRanges` from one that only segments. The
uncomfortable number is unchanged and is not this section's: `lowerRuns` is
10,534 B in both, because `gren-lang/node` calls `String.toLower` on
`process.platform`.

### T19.5 · What the gates say

- `accept/graphemes` is **new and green on the four fork targets the first time
  it ran**, and skipped on `stock-gren`, which has no grapheme API to ask.
  766 rows, every data line of `GraphemeBreakTest.txt`. `accept/grapheme-api`
  is new beside it and was green the first time too, against an `expected.txt`
  written by hand before anything ran.
- `harness/run.py`: 390 case-runs, 13 known divergences, no failures.
- `harness/core-golden.py`: two new goldens — `graphemes`'s `Case.core` is
  29,517 B, which is 766 string literals and the smallest surprise of the day —
  and `deps.sha256` moved for four modules: `String`, `Unicode.Lookup`,
  `Unicode.Tables` and the new `Unicode.Grapheme`. **No other case's Core
  moved**, which is R1 again: a module nothing reaches costs nothing, including
  in the pinned bytes.
- `harness/fmt.py`: 60 items, and formatting changed no Core. Both new sources
  parse, `--check` agrees with a real run, and the formatting is idempotent.
- `harness/wire.py`: 127 modules where there were 119, and the census is
  rewritten rather than unmoved — `lit` goes from 4,979 to 14,381, which is
  `graphemeRanges` and 766 string literals and nothing else. It moves D89's open
  number with it: what is **under a `Type`** was 9.3% of the encoding and is
  7.6%, because a table is a great many literals and no types at all. That is
  worth knowing about the number rather than about the table — it is a corpus
  average, and it moves when the corpus does.
- `harness/cache.py`: 59 checked, 0 failed. `harness/repl.py`: twenty comparisons, twenty known divergences, unmoved.
- `scripts/unicode-tables.py --check` now holds four files rather than two: the
  two `core` modules and the two halves of `accept/graphemes`.

**`geng fmt` would spell this case differently, and that is not a disagreement
about the program.** The formatter unescapes a `\u{...}` wherever the character
is printable — `"\u{1F1F3}"` becomes the flag itself and `"\u{0308}"` becomes a
bare combining diaeresis — while keeping the escape for `Cc`, `Cf`, `Zs`, `Zl`,
`Zp`, `Cs` and `Co`, so the ZWJ of an emoji sequence stays spelled out. The
generated case keeps every escape, because a conformance case for an algorithm
over codepoints should say codepoints; `fmt.py` formats a mirror rather than the
tree, so nothing is red, and the gate's own answer is the one that matters —
**the formatted spelling compiles to byte-identical Core.** It is also not a new
situation: 60 of the corpus's 109 parseable sources are not what `geng fmt`
would write.

*That comparison turned up something that outlives this section, and it is
registered rather than fixed:* **the formatter carries a second, hand-written
definition of "printable"** *(`gren-format-lib`'s `LiteralFormat.isPrintable`,
checked against Unicode 15.0 by its own comment) while `Inspect` now reads U2's
table at 17.0.0. Two copies of one property, which is the thing U2 exists to
prevent — and the formatter cannot read the table today, because
`Unicode.Lookup` is not exposed from `core`.*

### T19.6 · What step 5 does not touch, and what is left of D8

`String.Regex`, the `*Units` family and §T9's first question are all where §T15
left them. Step 5 added a fourth consumer of the tables and no new API shape:
`graphemes` takes a `String` and answers `Array String`, which is `words`'
signature, and nothing about it depends on how an offset is spelled.

Three things U2 puts outside `core` stayed outside it: normalization, locale,
and UAX #29's *word* boundaries — `String.words` is still `White_Space` and
still deliberately not a segmentation (U4).

**What is left of D8 is step 6**, and it is the one step that cannot start until
§T9's first question is answered: the `*Units` family cannot leave until
`String.Parser.Advanced` has an offset model that is not code units, and that
wants a measurement of `geng fmt`'s parse of the corpus before it is chosen. The
leaning is unchanged and is §T9's: an `Array Char`, because it is the only
candidate that is both O(1) per index and expressible in the primitives C13
already has.

## T20 · Step 6, measured before it is chosen — **the question, not the work**

Step 6 is the last of §T10 and it is the one §T9 said could not start until a
question was answered: what replaces `String.Parser.Advanced`'s code-unit
offset. §T9 also said the answer "wants a measurement on `geng fmt`'s parse of
the corpus before it is chosen". This section is that measurement, taken in the
session before the one that does the work. **It decides nothing** — the decision
is the next session's, and it lands with the code that executes it.

### T20.1 · The census, and it is smaller than §T4 said in one direction and larger in another

Every caller of the five exposed `*Units` functions in the five vendored trees,
counted 2026-09-12:

| file | sites | what it wants |
|---|---|---|
| `core/src/String/Parser/Advanced.gren` | 10 | an **offset model**: read at an offset, arithmetic on it, slice between two |
| `core/tests/src/Test/String.gren` | 12 | the family's own behaviour — they go with it |
| `compiler-common/src/Compiler/Parse/Space.gren` | 2 | strip `--` or `{- -}` off a comment |
| `compiler-common/src/Compiler/Parse/Declaration.gren` | 1 | strip `{-|` and `-}` off a doc comment |
| `compiler-node/src/Cli/Report.gren` | 2 | the **display width** of a title |

**Three of those sites are new to this table** (§T4 had the parser, the tests
and `Cli/Report`), and they are the good kind of surprise: the two parsers in
`compiler-common` use the family to **trim a prefix and a suffix**, which is
`String.dropFirst` and `String.dropLast` in codepoints and has no offset in it
at all. `sliceUnits 3 -2 doc` is `dropFirst 3 >> dropLast 2`. They are
one-line conversions, not a rewrite, and they would have been found the hard
way — by the second frontend failing to compile — if nobody had looked.

So step 6 is **one file with a model in it**, twelve tests that follow the
family out, three one-line conversions, and `Cli/Report`'s display width, which
§T4 already separated out as not a code-unit question: it wants East Asian
Width, which is a fourth table U2 does not have, and `String.count` is the
honest placeholder.

### T20.2 · The three models, measured

`bench/parser-offsets` is the shape of a tokenizer with the parsing taken out:
walk every character of a source, and cut the token that ended there every
eighth character. Node 22, specialized, node's own startup subtracted; the
sources are 100, 400 and 1600 lines of Gren-shaped text.

| per parse, source of | 3,610 | 14,935 | 61,135 codepoints |
|---|---|---|---|
| **`Units`** — today | 0.5 ms | 1.0 ms | 2.0 ms |
| **`Codepoints`** — offsets into the `String` | 55 ms | 870 ms | 24,700 ms |
| **`Chars`** — `Array Char`, walk only | 0.5 ms | 1.0 ms | ~1 ms |
| `String.toArray`, which `Chars` pays first | 2.5 ms | 47 ms | 6,558 ms |
| the same through `Array.Builder` | 0.5 ms | 1.0 ms | 3.0 ms |

Three readings, and the third is the one worth having taken the measurement for.

**§T4's first option is dead on the numbers.** Codepoint offsets into the
`String` are quadratic in the source, as predicted, and the constant is not
small: 55 ms for a 3.6 KB source and 25 seconds for a 61 KB one. The largest
source `geng fmt` has to parse in this tree is
`gren-format-lib/src/Formatter/Render/MakeRenderBox.gren` at **243,456
codepoints**, where the same curve is about seven minutes. It is not a trade-off
to weigh; it is an option to drop.

**§T4's second option costs nothing to *use*.** An `Array Char` indexed by a
codepoint offset walks at exactly the speed of today's code-unit walk — 0.5 ms
and 1.0 ms against 0.5 ms and 1.0 ms, and at 61k characters it is lost in the
noise. C7's claim that `arr_get` is O(1) holds where a parser puts weight on it.

**And the whole cost of the model is one registered defect.** `String.toArray`
is `foldl Array.pushLast []`, `pushLast` is `toSpliced`, and `toSpliced`
copies — so materialising the source is O(n²) and it is *the entire difference*
between the two columns: 6.6 seconds for a 61 KB source, which extrapolates to
about 100 seconds for the 243 KB one. The same materialisation through
`Array.Builder` is **3.0 ms**, about 2,200× faster, and linear. `String` cannot
call `Array.Builder` today — it reaches `Random`, which reaches `Task` and
`Platform`, and `String` is underneath all of them — which is exactly what
`open-items.md` registered after §T16.2 and did not act on.

So the shape of step 6 is now visible: **the offset model is not the hard part
and `String.toArray` is.** The recommendation this measurement supports is §T9's
own leaning, for a reason §T9 did not have — the `Array Char`, because its walk
is free — with the `core` restructuring that makes `toArray` linear as a
*prerequisite* rather than a follow-up. Whether that restructuring is moving
`Array.Builder` below `Random`, giving `String` a kernel `toArray`, or making
`Array.pushLast` amortised is a `core` question with three answers and no
measurement yet, and it is the first thing the next session has to decide.

**One methodological note, because it cost an hour.** The first version of
`CharsPrepared` was read straight off the wall clock, which made the array walk
look 300× slower than it is and quadratic besides. The materialisation happens
*once*, outside the timed rounds, so it is in the wall time and not in the
per-round cost: the walk is the difference between a run of 1 round and a run of
21, not the total divided by 21. A bench that pays a large one-time cost has to
be read as a difference, and this one now says so in its own README.

## T21 · Step 6 · `String.toArray` is linear, and the import cycle was one constant — **DONE, 2026-09-12 (D163)**

§T20 left step 6 with one decision in front of it: which of three `core`
restructurings makes `String.toArray` linear. **Reading the code the register
entry described dissolved the question.** It said `String` cannot call
`Array.Builder` because `Array.Builder` imports `Random`, which reaches `Task`
and `Platform`. What `Array.Builder` takes from `Random` is `Random.maxInt` —
the literal `2147483647`, used once, as the ceiling of a `clamp` on a capacity
hint. The "restructuring" was deleting an import and writing the number down.

### T21.1 · D163 · `String` builds arrays through the transient, and `Array.pushLast` stays O(n)

> **D163: `Array.Builder` imports nothing above `Array` and `Basics`, and
> `String.toArray`, `String.graphemes` and `String.words` build their answers
> through it. `Array.pushLast` keeps C7's published O(n).**

The other two fixes were live only while the first looked like a restructuring,
and each has an argument against it that does not depend on cost:

- **A kernel `String.toArray`** is JavaScript that the C and BEAM backends would
  each have to write again, and C13's table has no row it maps to — it would be
  a new `str_` primitive. `Array.Builder` is still kernel code today, the way
  `Array.get` is (`ffi.md` F7's row), so D163 does put three kernel names on
  the `missing` list of every program that reaches these functions
  (`Array.emptyBuilder`, `pushToBuilder`, `fromBuilder`) — but they are the
  three C13's `tr_` row already answers, as `tr_new`, `tr_push` and
  `tr_to_array`. This adds no primitive and no kernel function.
- **An amortised `Array.pushLast`** puts the transient's `finalized` flag on
  every `Array`, which is a change to C7's representation on all three backends
  made to fix something C7 already has a type for. `core.md` publishes
  `pushLast` as O(n) and the transient as how an array is built; D163 is that
  table being followed rather than amended.

`String.toArray` and `String.graphemes` were `foldl Array.pushLast []` in two
spellings. `String.words` had the same shape one level up — a copy per *word*
rather than per character — and is converted with them, its record carrying a
`Builder` rather than an `Array`. No behaviour moves; the corpus is what says so.

### T21.2 · What it buys, measured

`bench/parser-offsets`, the same programs and the same reading as §T20.2 — a
difference between a run of 1 round and a run of 201, over the 1,600-line
source of 61,135 codepoints:

| per materialisation of 61,135 codepoints | before | after |
|---|---|---|
| `String.toArray` (`Materialise`) | 6,558 ms | **1.7 ms** |
| `Array.Builder` directly (`Builder`) | 3.0 ms | 1.8 ms |

`String.toArray` is now `Array.Builder`, and the two rows are the same number
within the noise. **So §T20.2's `Chars` column is the whole cost of the
`Array Char` offset model**: materialise once at 1.7 ms, then walk at the speed
of today's code-unit walk. §T20.2 extrapolated the 243,456-codepoint
`MakeRenderBox.gren` to 100 seconds; a 6,400-line source of **249,535**
codepoints, measured the same way (1 round against 51), materialises in
**6.5 ms** — four times the source, 3.8 times the cost.

`Dict.keys`, `Dict.values` and two more `Dict` folds are the same
`foldl Array.pushLast []` and are **not** converted here: they are not
`String`'s, and nothing about D163 blocks them now. `open-items.md` keeps the
entry open for them.

### T21.3 · What the gates say

- `harness/run.py`: 390 case-runs, 13 known divergences, no failures — the
  same as §T19.5. `words` and `graphemes` answer as they did.
- `harness/core-golden.py`: **no case's `Case.core` moved.** `deps.sha256`
  moved for two modules, `Array.Builder` and `String`, and the link summary of
  the twelve cases that reach `toArray`, `words` or `graphemes` moved by the
  same seven lines each — four more bindings, and the three `Array.Builder`
  kernel names of §T21.1 on `missing`.
- `harness/fmt.py`: 60 items, and formatting changed no Core.
- `harness/wire.py`: 127 modules, unmoved; the census moves by a handful of
  nodes (`array` 679 → 676, `global` 9,109 → 9,118) and the encoding by 194 B.
- `harness/cache.py`: 59 checked, 0 failed. `harness/repl.py`: twenty
  comparisons, twenty known divergences, unmoved. `harness/spike.py`: 7 of 7.

### T21.4 · What step 6 has left

Everything §T20.1 counted, with the prerequisite gone: `String.Parser.Advanced`
onto an `Array Char` and a codepoint offset, the three one-line
`dropFirst`/`dropLast` conversions in `compiler-common`, `Cli/Report`'s
`String.count` placeholder, the family's deletion, and `String.Regex` out of
`core`.

**`core`'s own test suite does not build in this checkout**, and it is where
§T20.1's twelve tests live. It pins published `gren-lang/test` 5.0.0, and that
package's `MicroDictExtra` does not compile against the rewritten `Dict` — D131's
prediction, and the same cause as `gren-format-lib`'s suite
(`open-items.md`). It fails identically at `core`'s `HEAD` without this change.
So the twelve tests leave with the family as a deletion nothing runs, and the
corpus is the gate for the parser rewrite, as it has been for every step of D8.

## T22 · Step 6 · The parser reads an `Array Char`, and the `*Units` family is gone — **DONE, 2026-09-13 (D164)**

§T21 left step 6 with nothing in front of the parser rewrite, and this is the
rewrite, plus the family's deletion it was waiting for. `String.Regex` is the
half of step 6 that is not done, and §T22.6 says why it is not a deletion.

### T22.1 · D164 · One offset, and it counts codepoints

> **D164: `String.Parser.Advanced`'s `State` carries the source as an
> `Array Char` beside the `String`, materialised once by `run`, and its offset,
> its column and what a predicate is handed are all codepoints. `unitLength`,
> `getUnit`, `foldlUnits`, `foldrUnits` and `sliceUnits` are deleted from
> `core`, with §T15.5's two kernel-private index functions. No `target = "js"`
> package receives them: nothing in the five trees calls them any more.**

That is §T9's leaning and §T4's second option, and §T20.2 and §T21.2 are its
cost. The last sentence is a change to D8's wording rather than to its intent.
D8 said the family *leaves `core` for a package*. The package was there for
callers that needed code units, and after the conversions below there are none,
so writing it would mean shipping a package nobody uses. If a JavaScript program
ever needs one, it can write the package then.

What changed in the parser is the ten sites §T20.1 counted, and they collapse
into four helpers:

- **`isSubChar`** is `Array.get offset chars`. No surrogate test is left,
  because an `Array Char` has no half-characters in it. `core#138` was already
  fixed in the fork (`c887492`), and now it cannot come back.
- **`isSubString`** (behind `token` and `keyword`) compares two arrays one
  character at a time and moves `row` and `col` as it goes. `token`, `keyword`,
  `chompUntil` and `chompUntilEndOr` turn their argument into an array once,
  when the parser is built, not on every attempt.
- **`findSubString`** (behind `chompUntil`, `chompUntilEndOr` and
  `lineComment`) walks forward from the offset, trying a match at each position
  and counting rows and columns on the way. It no longer slices the rest of the
  source or searches it for newlines.
- **`sliceChars`** is `String.fromArray (Array.slice from to chars)`, so
  `getChompedString` and `variable` cost what they cut rather than what comes
  before it.

`getOffset` is observable API, and its unit changed. Upstream documents it as
counting UTF-16 code units, and nothing in the five trees calls it or
`getSource`, so no caller moves. Its docstring in `String.Parser` now says
codepoints.

### T22.2 · What the census missed, again

§T20.1 counted callers **outside** `String.gren` and excluded that file from
the search, because the family is defined there. But `String.gren` also *calls*
the family. `takeLast` and `dropFirst` were `slice n (unitLength string) string`:
a unit length used as the end of a codepoint slice. That was correct only
because the unit length is never smaller than the codepoint count, and
`_String_slice` clips an end that runs past the string. Both are now
`slice n (count string) string`. The build found them, not the census, and
that is the third time this family's caller count has come out short (§T15.5,
§T20.1).

The other three conversions are the ones §T20.1 predicted: `Parse/Space.gren`'s
two comment trims and `Parse/Declaration.gren`'s doc-comment trim are
`dropFirst`/`dropLast` now, and `Cli/Report.gren` calls `String.count`, with a
comment saying it wants display width.

### T22.3 · What the corpus did not have, and what it found

**No corpus case ran a `String.Parser`.** The parser was exercised only
through `geng fmt`, which parses corpus sources that are nearly all ASCII.
`accept/parser-codepoint-offsets` is the case this step owes. It checks what a
predicate is handed, where an offset lands after an astral character, and the
column after that character for each combinator that can consume it. It is
green on the four fork targets. `stock-gren` disagrees on eleven of its sixteen
rows, and those rows cover three different things:

- **`core#138`**, the four predicate rows. Already filed.
- **The offset rows**, which are D164's choice. Stock documents its offset as
  code units, so these are not a defect upstream.
- **Two upstream defects this step found**, and both are reports waiting for
  review:
  - `token`, `keyword`, `chompUntil`, `chompUntilEndOr` and `lineComment` move
    the column by the chomped text's **unit** length, while `chompIf` and
    `chompWhile` move it by one per character. So the column after `😀` is
    `1:2` or `1:3` depending on which combinator consumed it.
    `docs/upstream/core-parser-column-counts-code-units-in-token.md`, filed
    2026-09-24 as `core#158`.
  - `chompUntilEndOr`, when it runs out of input and the text it ran over has a
    newline in it, reports a column **one short**. That is a `- 1` in the
    not-found branch of `findSubString`, and it has nothing to do with Unicode.
    `docs/upstream/core-chompuntilendor-column-one-short.md`, filed 2026-09-24
    as `core#157`.

  Neither was in the tracker. They are two reports because fixing either one
  leaves the other in place. The fork has both defects fixed without trying to:
  counting one character at a time cannot produce either one.

**`accept/string-index-surrogate-half` needed its halves from somewhere else.**
It cut them with `sliceUnits`. It now decodes them from JSON, as
`Json.Decode.string` of the escapes `\uD834` and `\uDD1E`. That is a finding in
its own right: **taking the family out of `core` does not make a lone
surrogate unreachable.** JSON's `\u` escape names a UTF-16 code unit, and
`JSON.parse` hands back whatever it names. So D160 stays, and the registered
question about a `\u{D800}` escape in source (`open-items.md`) is narrower than
its "an opaque `String` … cannot hold half a surrogate pair" suggests.
`accept/string-index-units` lost its `unitLength` row, because no program can
ask that question now.

`bench/parser-offsets` lost `Units.gren`, for the same reason. §T20.2 keeps its
numbers.

### T22.4 · What it costs, measured

`geng fmt --check` on `gren-format-lib`'s `MakeRenderBox.gren`, 244,042 bytes,
the largest source in the five trees. Three runs each, same machine, wall
clock:

| | before | after |
|---|---|---|
| `geng fmt --check MakeRenderBox.gren` | 1.02–1.04 s | 0.86–0.88 s |

It got faster, not slower. That is a measurement and not an explanation. The
likely cause is that `findSubString` no longer slices the rest of the source and
searches it for newlines once per comment, but no profile was taken.

§T22.2's `count` is not free, and this is what it costs.
`String.count (String.dropFirst 2 s)` over a string of 180,000 codepoints, a
third of them astral, specialized. The cost per call is the difference between
a run of 1 round and a run of 21, divided by 20, as §T20.2 says a bench like
this has to be read:

| per call, 180,000 codepoints | before | after |
|---|---|---|
| `count (dropFirst 2 s)` | 10.3 ms | 12.0 ms |

That is about 1.7 ms more per call on a string that size. `dropFirst` was
already O(n), because `_String_slice` is `Array.from`, so the extra `count` adds
another pass over the string and does not change the complexity. The callers
that matter here trim a comment, which is a few dozen characters.

### T22.5 · What the gates say

- `harness/run.py`: **395 case-runs, 14 known divergences, no failures**.
  That is §T21.3's 390 and 13 plus the new case's five runs, one of which is
  `stock-gren`'s recorded divergence.
- `harness/core-golden.py`: 16 items moved, and every move has a reason:
  - `deps.sha256` moved for `String` and `String.Parser.Advanced`.
  - The two string cases' `Case.core` moved because their sources changed.
  - `parser-codepoint-offsets` is new.
  - Fourteen link summaries moved. In thirteen of them it is the same five
    lines: one binding fewer, and `kernel String.unitLength` off `missing`.
    Twelve of those reach `takeLast` or `dropFirst`, which named `unitLength`
    until §T22.2, and the thirteenth is `string-index-units`, which named it
    itself. The fourteenth is `string-index-surrogate-half`, which traded
    `sliceUnits` for `Json.Decode`.
- `harness/fmt.py`: 61 items, and formatting changed no Core. 116 sources parse
  and format, `--check` agreed on all 116, and all 116 are idempotent. That is
  the gate that runs this parser over every source in the tree: the formatter
  now parses with `String.Parser.Advanced` reading an `Array Char`, and nothing
  it reads changed. The wall clock was 38.7 s for the three source-level checks
  before, with the old front end.
- `harness/wire.py`: 128 modules, the new case's module being the extra one.
  The census moves by its nodes, and the encoding grows by 6,157 B.
- `harness/cache.py`: 60 checked, 0 failed. `harness/repl.py`: twenty
  comparisons, twenty known divergences, unchanged. `harness/spike.py`: 7 of 7.
- `core/tests` still does not build (§T21.4). §T20.1's twelve tests were
  deleted with the family, and nothing ran them before or after.

### T22.6 · What step 6 has left: `String.Regex`, and it has a caller

`String.Regex` leaving `core` (`portable-core.md` P2, P9) was listed as "a
deletion and a package" (§T8). The census for it has one caller, and it is not
a deletion's kind of caller. `compiler-common`'s `Parse/Variable.gren` decides
what a letter is with `Regex.fromString "\\p{Ll}"` and `"\\p{Lu}"`, so it asks
the **host's** Unicode version — U2's whole objection, inside the second
frontend. Taking `Regex` away means `compiler-common` needs those two
categories from a table.

Measured against the pinned UCD, **`Lu` and `Ll` together are 151 ranges and
4,169 codepoints**. Apart, they are 655 and 664 ranges, because upper and lower
case alternate codepoint by codepoint through most of Latin Extended. That is
a table of the size U2 already carries, and one generator already reads
`UnicodeData.txt`.

The next session has to measure one more thing before choosing where the table
lives. The Haskell frontend asks GHC's `Char.isUpper` and `Char.isLower`
(`Parse/Variable.hs`), and GHC documents `isUpper` as upper-case **or
title-case**. So the two frontends probably already disagree about `ǅ`
(U+01C5, `Lt`) as the first letter of a type name. That is a claim to test, the
way §T12.4's escape disagreement was tested, before a table is generated to
match one of them.

Leaning: a generated `Lu`/`Ll`(/`Lt`) table in `compiler-common`, not in
`core`. U2 says `Char.isAlpha` stays ASCII, and a language's identifier rule
belongs to the language, not to `core` — the same argument
`core-keyword-treats-non-ascii-as-a-word-boundary.md` makes about `keyword`.

*Taken the same day, §T23 (D165). The claim about the two frontends turned out
to be too small: they disagreed about seven of thirteen names.*

## T23 · `String.Regex` leaves `core`, and an identifier letter is the pinned database's — **DONE, 2026-09-13 (D165)**

§T22.6 left step 6 with one caller in its way. The reviewer took the leaning
(2026-09-13): the identifier rule belongs with the parser, so the table goes in
`compiler-common`, and Geng needs a regex engine of its own, which is a
package and not `core`. This section is that step, and the measurement §T22.6
asked for came first.

### T23.1 · The two frontends disagreed, and about more than title case

§T22.6 guessed one disagreement: `ǅ`, a titlecase letter, at the start of a
type name. The probe asked both frontends about thirteen names. For each name,
the fork compiled it with the Haskell frontend and ran `geng fmt --check`,
which parses with `compiler-common`:

| name | category | Haskell frontend | `compiler-common` |
|---|---|---|---|
| `x`, `xé`, `xÉ`, `éx`, `type Éa` | ASCII, `Ll`, `Lu` | accepts | accepts |
| `xǅ` | `Lt`, after the first letter | accepts | **rejects** |
| `xʰ` | `Lm`, after the first letter | accepts | **rejects** |
| `x中` | `Lo`, after the first letter | accepts | **rejects** |
| `type ǅa` | `Lt`, first letter of an upper-case name | accepts | **rejects** |
| `x٣`, `中x` | `Nd` after, `Lo` first | rejects | rejects |
| `xᲊ`, `ᲊx` | `Ll`, new in Unicode 16.0 | **rejects** | accepts |
| `type ᲉA` | `Lu`, new in Unicode 16.0 | **rejects** | accepts |

That is **seven disagreements, of two kinds.**

**The rule.** The Haskell frontend (`Parse/Variable.hs`) starts an upper-case
name with GHC's `isUpper` (`Lu` or `Lt`), a lower-case name with `isLower`
(`Ll`), and continues it with `isAlpha`, which is every `L*` category.
`compiler-common` had `\p{Lu}`, `\p{Ll}`, and those two again for every later
character. So `compiler-common` refused the titlecase, modifier and "other"
letters, and "other" (`Lo`) is where most of the world's scripts are: CJK,
Arabic, Hebrew, Devanagari, Thai.

**The version.** GHC 9.10's `Data.Char` answers from Unicode 15. A tally over
the codespace gives 1,831 `Lu` and 2,233 `Ll` codepoints there, against 1,886
and 2,283 at the pinned 17.0.0. `compiler-common`'s regexes answered from node's
ICU, which is 17.0. So a letter assigned in 16.0 or 17.0 was a letter to the
formatter and not to the compiler, in the opposite direction from the first
kind.

The first kind is upstream's as well. Stock `gren` 0.6.6 compiles `x中` and
published `compiler-common` 3.0.0 refuses it.
`docs/upstream/compiler-common-identifier-letters-narrower-than-gren-make.md`
is the report, filed 2026-09-14 as [compiler-common#38](https://github.com/gren-lang/compiler-common/issues/38). The second kind is not a defect anyone
upstream would recognise: it is U2's argument, that an answer which depends on
a Unicode version has to come from one pinned version, showing up inside the
compiler instead of inside `core`.

### T23.2 · D165 · One table, generated twice

> **D165: what counts as a letter in an identifier is the pinned database's.
> `scripts/unicode-tables.py` generates one table — every letter above ASCII as
> `[lo, hi, class]`, where class 1 is `Lu`/`Lt`, 2 is `Ll`, 3 is `Lm`/`Lo` —
> into `compiler-common` as `Compiler.Parse.Letters` and into the Haskell
> frontend as `Parse.Letters`. Both parsers keep their rule: a name starts with
> class 1 or 2 as its case requires and continues with any class. `String.Regex`
> leaves `core`, and `geng/regex` is a package still to be written.**

The rule is the Haskell frontend's, since that is the one the language has
always had. Only the version it reads changes. **1,900 ranges.** Classes 1 and
2 alternate codepoint by codepoint through most of Latin Extended and Greek, so
the merged table is long. Three separate tables would be 684 + 658 + 664 ranges,
about the same size, and would take three searches where this takes one:
§T19.1's argument again.

- **`compiler-common`**: `letterClass` is a binary search over
  `Letters.ranges`. Below 128 it answers 0 without searching, because the
  callers ask `Char.isLower`, `Char.isUpper` and `Char.isAlphaNum` first. The
  generator refuses to write a table in which the ASCII letters are anything
  but `A`–`Z` and `a`–`z`, which is what makes that shortcut safe.
- **Haskell**: `Parse.Letters.letterClass` searches an unboxed vector, and
  `Parse/Variable.hs`'s three `Data.Char` calls read it instead. They are asked
  only about multi-byte UTF-8 sequences, which are never ASCII. The module is
  written in Ormolu's layout, so `devbox run format` leaves it alone, and
  `ormolu --mode check` passes on both files.

After the change, the thirteen names get the same answer from both frontends,
and so do `𝐚x` (astral `Ll`) and `x꟎` (U+A7CE, `Lu`, new in 17.0).

**What is still `Data.Char`'s** in the Haskell tree, and stays that way here
because none of it decides what a program means:
- `Reporting/Render/Code.hs` colours a name in an error message.
- `builder/src/Build.hs` checks that a module name looks like one.
- `terminal/Repl.hs` decides whether a line is an expression.

All three can disagree with the parser about an unusual letter. The first
changes a colour. The other two are registered (`open-items.md`).

### T23.3 · The corpus

- **`accept/identifier-letters`**: a value name for each of `Lo`, `Lm` and
  `Lt`, an astral `Ll` first letter, Arabic after an ASCII prefix, and a type
  and constructor starting with `ǅ`. It is green on **all five targets**,
  `stock-gren` included, because these are names stock's compiler has always
  accepted. The regression it guards is the formatter's: the front end from
  before this change refuses to parse the file (`FAILED TO PARSE`), and
  `harness/fmt.py` parses every corpus source.
- **`accept/identifier-letters-unicode-17`**: two letters from 16.0 and one
  from 17.0. It `requires: unicode-version`, the feature
  `accept/unicode-version` already declares, because stock's compiler asks its
  own GHC and does not compile the file, so there is no answer of stock's to
  record. Green on the four fork targets.

### T23.4 · `String.Regex` is gone

`String/Regex.gren` (282 lines), `Gren/Kernel/Regex.js` (88 lines) and
`tests/src/Test/Regex.gren` are deleted. `String.Regex` is off `core`'s
`exposed-modules`, and `String.replace`'s docstring points at `String.Parser`
instead. **Nothing else in the five vendored trees, the corpus, the probes or
the benches named it.** P9 predicted that anything depending on `String.Regex`
would break when it left, and the one thing that did was `compiler-common`,
where the dependence was a question about letters and not about regular
expressions.

**`geng/regex` does not exist**, and nothing in the tree needs it. It is a
portable engine written in Geng (`portable-core.md` P2), and it starts the way
every milestone piece here starts: as a survey. Its questions include which
dialect, what semantics for Unicode classes (which would read this same pinned
database), and whether its backtracking is bounded. It is registered in
`open-items.md`.

### T23.5 · What the gates say

- `harness/run.py`: **405 case-runs, 14 known divergences, no failures, 54
  skips**. That is §T22.5's 395 plus the two new cases on five targets, one of
  those runs being `stock-gren`'s skip of the case that `requires
  unicode-version`.
- `harness/core-golden.py`: the two new cases are new. `deps.sha256` lost one
  line, `gren-lang-core.String.Regex`. No existing case's Core or link summary
  moved, which is the evidence that nothing reached `String.Regex`.
- `harness/fmt.py`: 61 items, and formatting changed no Core. 118 sources parse
  and format, where there were 116 — the two new cases, one of which the
  previous front end could not parse. `--check` agreed on all 118, and all 118
  are idempotent.
- `harness/wire.py`: 129 distinct modules, from 128, and the encoding grows by
  2,323 B.
- `harness/cache.py`: 62 checked, 0 failed. `harness/repl.py`: twenty
  comparisons, twenty known divergences, unchanged. `harness/spike.py`: 7 of 7.
- `ormolu --mode check` passes on `Parse/Letters.hs` and `Parse/Variable.hs`,
  and `scripts/unicode-tables.py --check` says all six generated files are
  current.

### T23.6 · D8 is done

This is step 6's last piece and the end of §T10:
- `Char` is a codepoint (§T12).
- `compare` is codepoint order (§T14).
- An index is a codepoint index (§T15).
- The three tables and their generator (§T16–§T18).
- Graphemes (§T19).
- The `*Units` family and `String.Regex` are out of `core` (§T22, §T23).

**`String` is opaque, with a codepoint and grapheme API, on every target the
fork has.** The encoding is still JavaScript's, which D8 always said it would
be on JS. What a backend that is not JavaScript owes is §T6's: an API
expressible in C13's fourteen `str_*` primitives. The parser rewrite was the
last piece of `core` that needed a fifteenth.

## T24 · The string register, closed out before the M2 review — **2026-09-13**

These are the `String`-adjacent items from the same pre-M2 audit as
`m1b-classes.md` §G47, small enough to finish rather than carry into the review.

### T24.1 · D167 · A `\u{...}` escape names a scalar value, in both frontends

> **D167: a source escape naming a surrogate, `\u{D800}` to `\u{DFFF}`, is a
> compile error, the same `BAD UNICODE ESCAPE` as `\u{110000}`. The Haskell
> parser now refuses what `compiler-common`'s already refused (§T12.4).**

This was registered as a syntax decision, and D8 and C8 had already made it: a
surrogate is half of a UTF-16 pair and not a character, and a `String` with a
codepoint API has no use for half of one. The frontends disagreed only because
`compiler-common`'s parser started asking `Char.fromCode` at step 1, and the
Haskell parser's range check predates C8. The message now says why the range
has a hole: "except D800 to DFFF: those are the halves of a UTF-16 surrogate
pair, and half of one is not a character".

§T22.3's finding still stands. `Json.Decode.string` of a `\uD834` escape
still produces a lone surrogate, so D160 is still needed. What D167 removes is
source code as a way to make one. `corpus/reject/escape-surrogate` is the case.
It `requires` a new feature, `scalar-value-escapes`, because stock compiles
the escape and a reject case there would have nothing to reject. It says
`"parses": false`, because `compiler-common` refuses it at parse time and
`fmt.py` has to know that.

### T24.2 · D168 · `String.toFloat` reads what `String.fromFloat` writes

> **D168: `String.toFloat "NaN"` is `Just` a NaN. Every other string the
> kernel's `+` turns into NaN (`"nan"`, `"cats"`) is still `Nothing`.**

`m1b-ryu.md` §Y4 gave `inspect` and `String.fromFloat` different contracts on
the grounds that `fromFloat` writes what `toFloat` reads, and NaN broke that:
`fromFloat` wrote `"NaN"` and `toFloat` refused it. The report of this was held
back from upstream in review (`docs/upstream/core-fromfloat-nan-does-not-round-trip.md`),
which left it as Geng's call. The fix is the three lines that report named: the
exact string, accepted by name, ahead of the guard that correctly refuses
everything else. The infinities already round-tripped, because `+"Infinity"`
is not NaN.

`corpus/accept/float-string-round-trip` checks the round trip for NaN, both
infinities, `1.5`, `1.0e21` and the smallest subnormal. It also checks that
`"nan"` and `"cats"` are still refused, and it pins the one thing the round
trip deliberately does not carry: `fromFloat -0.0` is `"0.0"`. `toFloat`'s
docstring says so. Stock refuses `"NaN"`, so the case records a divergence
there.

### T24.3 · Every node program no longer ships the case table

§T17.3 measured `gren-lang/node`'s `platformFromString` and `archFromString`
pulling the Unicode case-mapping tables into every node program, because each
called `String.toLower` on `process.platform` or `process.arch`. Node documents
both as fixed lowercase strings, so the call guarded against nothing. It is
deleted from both functions, with a comment saying why.

Measured on a node program whose only other string operation is `String.trim`,
with `--optimize`:

| | before | after |
|---|---|---|
| emitted bytes | 139,079 | **123,593** (−15,486, −11.1%) |
| `lowerRuns` in the output | present | absent |

The register listed two other ways out: an ASCII-only `toLower` in `core`, or
leaving it alone. The first would start the two-spellings argument U2 exists to
end. This fix touches neither `core` nor U2, and leaves only the two call sites
changed.

### T24.4 · `Dict`'s folds build through the transient

`Dict.keys`, `Dict.values`, `merge`'s left-hand array and `Inspect (Dict k v)`
were `foldl Array.pushLast []`, which D163's reasoning says is quadratic. They
build through `Array.Builder` now, the same conversion as `String.toArray`.
The builder starts empty rather than at `count dict`, because `count` walks the
tree and a capacity hint is not worth a second walk. Not re-measured: §T21.2
measured the same conversion. Behaviour is unchanged, and `accept/eq-at-a-dict`
and `accept/inspect-core-types` are the cases that would say otherwise.

`Array.partition` has the same shape, and `Array` cannot import `Array.Builder`,
because `Array.Builder` imports `Array`. It is registered in `open-items.md`
beside the `pushLast` entry.

### T24.5 · Module names follow three rules, and that is a decision for the review

`open-items.md`'s "three places in the Haskell tree still ask `Data.Char`"
named `Build.hs`'s module-name check as the one to probe. The probe found
something different from what the entry predicted. The Haskell check is
unreachable from `geng make`: the front end in `compiler-node` names the files
itself. And a module name answers to **three** rules, not two:

| rule | where | `A_b` | `A中` | `Ǆa` |
|---|---|---|---|---|
| the parser's `module` declaration | `Compiler.Parse.Variable.upperCase`, `Parse/Variable.hs` (D165) | accepts | accepts | accepts |
| a source file's name | `compiler-node`'s `Compiler.Outline`, via `Compiler.ModuleName.fromString` | **refuses** | **refuses** | **refuses** |
| a path on the command line | `builder/src/Build.hs`'s `isGoodName` — read, not probed, since `geng make` never reaches it | accepts | GHC's `isAlphaNum` | GHC's `isUpper` |

The second rule is ASCII letters and digits with no `_`, and it refuses every
file in the project when one file breaks it ("would suggest a module name like
`A_b`, but this is not a valid module name"). So a module the parser accepts
cannot exist in a project. **Stock `gren` 0.6.6 behaves identically**, measured
on `A_b`, `Aé` and `Ǆa`.

This is not fixed here because the fix is a language decision: which rule
module names follow. A module name is a file name, and file systems disagree
about case and about Unicode normalization (macOS's NFD against everyone
else's NFC). That is an argument for **ASCII module names**, enforced by the
parser with a message that says why, and not for widening `Compiler.Outline`
to match the parser. That is the leaning. It is registered for the review,
with the probe and not an upstream report, since the report depends on the
decision.

### T24.6 · What the gates say, for this section and `m1b-classes.md` §G47

- `harness/run.py`: **425 case-runs, 15 known divergences, no failures, 57
  skips**. That is §T23.5's 405 plus four new cases on five targets:
  - `accept/float-string-round-trip` diverges on `stock-gren`, recorded.
  - `reject/ambiguous-type` and `reject/derive-function-field` are skipped on
    stock (`classes`).
  - `reject/escape-surrogate` is skipped on stock (`scalar-value-escapes`).
- `harness/core-golden.py`: 64 items after `--update`. No existing case's
  `Case.core` moved.
  - `deps.sha256` moved for `Dict` and `node`'s `Node`.
  - Link summaries moved for two reasons, and only those. Every node program
    lost `String.toLower`'s bindings (`String.fromArray` and `String.pushLast`
    are off `missing` in 57 and 55 of them).
  - The programs that reach `Dict.keys`, `values`, `merge` or `inspect` gained
    §T21.1's three `Array.Builder` kernel names.
- `harness/fmt.py`: 167 sources, which is the corpus, the probes, the benches
  and now `core`'s 40 modules. All parse, `--check` agreed on all 167, all 167
  are idempotent, and formatting changed no Core.
- `harness/wire.py`: 130 modules, and the encoding grows by 3,104 B.
  `harness/cache.py`: 63 checked, 0 failed. `harness/repl.py`: twenty known
  divergences, unmoved. `harness/spike.py`: 7 of 7.
- `devbox run test` in the fork: 371 examples, 0 failures. `ResolveSpec`
  matches the new `Ambiguous` constructor, which `witnessFor` never returns.
  Ormolu passes on every changed Haskell file.

## T25 · D171 · A module name is ASCII — **DECIDED AND BUILT, 2026-09-13**

§T24.5 found module names answering to three rules and put the choice to the
review. It was answered the same day.

> **D171: a module name is one or more dot-separated segments, each an ASCII
> capital letter followed by ASCII letters and digits. That is
> `Compiler.ModuleName.fromString`'s rule, and both parsers enforce it wherever
> a module name is written: a `module` declaration, an `import`, and an
> `import … as` alias.**

The argument is §T24.5's: a module name is a file name. File systems disagree
about case, and macOS stores Unicode names decomposed while nearly everything
else stores them composed, so a module named with a non-ASCII letter is one
whose file may not be found under its own name on another machine. `_` is
excluded as well. `compiler-node` already refused a file with one, so no
project could contain such a module, and allowing it would have been a widening
nothing asked for.

It was the file-name rule already: `compiler-node` refused `A_b.gren` and
`A中.gren`, and stock does too. What changes is **where the refusal happens**.
It used to happen as a project-wide `FAILED TO FIND PROJECT SOURCES` about a
file. Now it is a parse error at the declaration, and the message says why:

- **Haskell** (`Parse/Variable.hs`): `moduleName` chomps as before, then checks
  the name it read against `isAsciiModuleName`, and refuses with the parser's
  existing `EXPECTING MODULE NAME` / `EXPECTING IMPORT NAME` reports. Their
  closing sentence now reads "…start with a capital letter and use only ASCII
  letters and digits after it. That is required: a module name is also a file
  name, and file systems disagree about everything else."
- **`compiler-common`** (`Parse/Module.gren`): `moduleNameParser` asks
  `Compiler.ModuleName.fromString` and answers `InvalidModuleName` when it says
  no.

**One name is exempt, and `harness/repl.py` is what found it.** The REPL wraps
each entry in a module the compiler writes itself, `Gren_Repl`
(`Data.Name.replModule`), and the first gate run after D171 had every REPL
session failing with `EXPECTING MODULE NAME` on that line. The `_` in it was
chosen upstream so that no user module could share the name. D171 makes that
true of every name with a `_`, so the Haskell check exempts exactly
`Name.replModule` rather than renaming it to an ASCII name a user's
`src/GrenRepl.gren` could collide with. `compiler-common` has no REPL and no
exemption.

`Build.hs`'s `isGoodName`, the third rule, still answers on GHC's `isUpper` and
`isAlphaNum`. It is reached only by a path handed to the `gren` binary
directly, which `geng make` never does. It is left for the `Data.Char` entry in
`open-items.md`, which now says so.

### T25.1 · What the gates say, for D169, D170 and D171

D170 is a decision with no code yet. The runs below are the tree with D169's
default and D171's parsers:

- `harness/run.py`: **430 case-runs, 15 known divergences, no failures, 58
  skips**. That is §T24.6's 425 plus `reject/module-name-not-ascii` on five
  targets, skipped on stock (`ascii-module-names`). With the passes on,
  `geng-hs` answers exactly as `geng-hs-nopasses` does, on every case.
- `harness/core-golden.py`: 64 items after `--update`. It pins pre-pass Core
  (D41), so D169 moves nothing, and D171 moves nothing a case reaches.
- `harness/fmt.py`: 167 sources, 4 not parsed as their cases say, and
  formatting changed no Core. The front end it drives is now built with the
  passes (§G48.1).
- `harness/repl.py`: twenty known divergences, unmoved, after the `Gren_Repl`
  exemption above. Before it, every session failed, which is the gate doing its
  job.
- `harness/wire.py`, `harness/cache.py` (63 checked, 0 failed) and
  `harness/spike.py` (7 of 7) are unmoved.
- `devbox run test` in the fork: 371 examples, 0 failures.
