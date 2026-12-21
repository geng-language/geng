# Unicode — what `core` knows, and from which version

Status: **decided, and every table is built.** This is the O10 deliverable from
`docs/open-items.md`, reopened by the 2026-09-05 review. It is `arithmetic.md`
A9's problem in another guise: hosts disagree, so anything host-supplied holes
the harness.

*`docs/m1b-str.md` is the survey that executes U2, written 2026-09-12 with D8 and
C8 beside it — the three tables are its step 4 and the graphemes its step 5,
and both are done. It
reopens nothing here; what it adds is the measurement U6's two "done" cases had
already half made, that the host is right about everything the two definitions
share and the tables are bought for agreement across backends rather than to fix
a wrong answer on JavaScript.*

***The version is pinned: Unicode 17.0.0, D161, 2026-09-12*** *(`m1b-str.md`
§T16.1). `scripts/ucd.sh` vendors the UCD under `vendor/unicode/17.0.0/` against
checksums in `scripts/ucd-pins.tsv`, `scripts/unicode-tables.py` generates
`Unicode` and `Unicode.Tables` into the `core` fork, and `Unicode.Lookup` reads
them.* **Every table exists and every one is read** *(§T16, §T17, §T18, §T19):
`String.trim`, `trimLeft`, `trimRight`, `words`, `toUpper`, `toLower`,
`Inspect`'s printable test and now `String.graphemes`, `graphemeLength` and
`foldlGraphemes` are all Geng, and `Gren/Kernel/String.js` has none of them
left. `GraphemeBreakTest.txt` runs in full as `corpus/accept/graphemes`. What is
not built is U4's package, which is not `core`'s.*

Governing decisions: **D8** (`String` is opaque, codepoint- and
grapheme-oriented), **D29** (transcendentals and float formatting are
implemented once, in Geng), **D68** (corpus outputs are authored from the
specification), **C13** (the intrinsics rule), **R1** (whole-program DCE).

---

## U1 · The surface that is actually Unicode-dependent

Smaller than the review's list, and worth being exact about, because it sizes
everything below. Checked against `vendor/gren-lang/core/src`:

| function | today | depends on |
|---|---|---|
| `Char.isUpper`, `isLower`, `isAlpha`, `isAlphaNum`, `isDigit`, `isOctDigit`, `isHexDigit` | **ASCII ranges**, in Geng (`Char.gren:101-235`); Elm's definition | nothing |
| `Char.toUpper`, `toLower` | **do not exist** in Gren | — |
| `String.toUpper`, `toLower` | ~~JS `toUpperCase()` / `toLowerCase()`~~ **Geng, over the table** since D161 (`m1b-str.md` §T17) | **full case mapping**, engine's Unicode version |
| `String.trim`, `trimLeft`, `trimRight`, `words` | ~~JS `trim()` and `/\s+/`~~ **Geng, over the table** since D161 (`m1b-str.md` §T16) | the **`White_Space`** property |
| `String.lines` | `\r\n` / `\n` split | nothing |
| grapheme API (D8) | ~~does not exist yet~~ **Geng, over the table** since D161 (`m1b-str.md` §T19) | **UAX #29** extended grapheme cluster boundaries |
| `inspect` on `String` (R5) | ~~`code < 0x20 \|\| code == 0x7F`~~ **Geng, over the table** since D161 (`m1b-str.md` §T18) | R5 says "any other non-printable" escapes as `\u{…}`, and this section is what defines it |

So there is no `Char` table problem at all, and the `String` problem is three
tables.

## U2 · The rule — **DECIDED (D75)**

> **Every Unicode-dependent operation in `core` is implemented once, in Geng,
> over property tables generated from a pinned Unicode version that is part of
> the language version. No host Unicode facility is used, and the intrinsics
> rule does not apply to them.**

Concretely:

| operation | specification | table |
|---|---|---|
| `String.toUpper`, `toLower` | full, **non-locale** case mapping: `UnicodeData.txt` simple mappings plus the unconditional entries of `SpecialCasing.txt` (`ß` → `SS`, final sigma **not** applied — that is a locale/context rule) | case mapping |
| `String.trim*`, `words` | `White_Space` — 25 codepoints, a literal array | none worth the name |
| `String.graphemes : String -> Array String`, `String.graphemeLength`, `String.foldlGraphemes` | UAX #29 extended grapheme clusters, including the emoji and Indic conjunct rules of the pinned version | `Grapheme_Cluster_Break`, `Extended_Pictographic`, `Indic_Conjunct_Break` — **one** table, the three values packed per range, because a segmenter asks all three of every character (§T19.1) |
| R5's "non-printable" | **defined as**: `Cc`, `Cf`, `Cs`, `Co`, `Cn`, `Zl`, `Zp`, and `Zs` other than U+0020 | general category, restricted to those classes |
| `Char` predicates | **stay ASCII**, as Gren and Elm define them, and the documentation says so. A `Char.isUnicodeLetter`-style family belongs to the package below | none |

**The intrinsics rule is switched off here**, explicitly. C13 lets a backend
replace Geng source with a native implementation when the corpus cannot tell
the difference. For these functions the corpus *can* tell, because
`String.prototype.toUpperCase` uses whatever Unicode version V8 shipped with
and `string:uppercase/1` uses whatever OTP shipped with, and the whole point
is that those drift. The reference implementation is the only
implementation.

**Table format.** Generated Geng source, checked in, with the generator script
alongside: sorted codepoint-range arrays, looked up by binary search over the
C7 `Array` (O(log n) `get` is O(1) here). No compression scheme beyond ranges;
the tables are small enough that a two-stage trie would be an optimization
without a measurement behind it.

*Built 2026-09-12 with one addition the estimate above did not have, and it is
not a compression scheme (§T16.2). The two* predicate *tables also carry their
first 128 codepoints as four 32-bit words in a record, because `Array.get`
answers with a `Maybe` and a search is four or five of them allocated per
character. The words are generated from the same ranges the search reads, so the
fast path cannot drift from the slow one — which is the whole reason it is
generated rather than written by hand, since a hand-written*
`code == 0x20 || (code >= 0x09 && code <= 0x0D)` *is a second copy of the
property and U2 exists to have one.*

**Size.** Estimated when this was written; **two of the three are measured now**
(`m1b-str.md` §T17.3), as emitted by `--optimize`:

| table | entries | estimate | measured |
|---|---|---|---|
| case mapping, both directions | 688 + 677 delta runs, 103 multi | ~10 KB minified | **23,845 B** |
| general category, `C*`/`Z*` classes only | 742 ranges | ~4 KB | **10,198 B** |
| `White_Space` | 11 ranges | "none worth the name" | **123 B** |
| grapheme break properties | ~~~1,400 ranges~~ 833 ranges after D162, 1,631 before | ~10 KB | **14,682 B** computed, 28,963 B tabulated (§T19.4) |
| **all three that existed at §T18** | | ~14 KB | **34,166 B, 20.1% of a 169,828 B program** |
| **the grapheme tables** | | ~10 KB | **14,682 B, 8.9% of a 165,518 B program** |

The estimates were low by about 2.4×, consistently enough that the cause is one
thing: they counted entries and not digits. A range is two numbers of up to six
digits plus two commas, and minification does not shorten a number. *The
grapheme row is the one that came in under its estimate, and only because half
of it turned out to be arithmetic: 11,172 Hangul syllables that the UCD writes
out one at a time and Unicode §3.12 defines as a rule (**D162**, §T19.4).*

Under R1 a program that never calls `toUpper` ships no case table, so the
cost lands only where the function is used. *That is true and it is measured —
`upperRuns` is absent from a program that only trims — and it is less
reassuring than it reads. `gren-lang/node` calls `String.toLower` on
`process.platform`, so every node program ships the 10 KB lowercase table for a
five-letter ASCII string (§T17.3, registered in `open-items.md`).*

## U3 · The Unicode version

> **`core` pins one Unicode version. It is bumped at a minor version of the
> language, never at a patch version, and every corpus entry whose expected
> output changes is listed in the release notes.**

**Dgmk108 · The version is 18.0.0 from 0.2.0** (Gilbert, 2026-12-20). It
is the first bump under this rule, and it was made the day after v0.1.0 was
tagged, so 0.1.0 is the last release at 17.0.0. 18.0.0 was final by then
(`Public/UCD/latest` named it), and puritty's width table was already at
18.0.0, which is what asked for the bump (`m4-terminal.md` §TU6). What moved,
measured by `scripts/unicode-tables.py`:

- **A rule changed, not only data.** UAX #29 revision 49 rewrote GB9c from
  `Consonant [Extend Linker]* Linker [Extend Linker]* × Consonant` to
  `Linker Extend* × Consonant`. A linker needs no consonant before it now:
  `094D 0915`, a virama and then KA, is one cluster where 17.0.0 made it two.
  `Unicode.Grapheme`'s conjunct state went from two bits to one.
  `GraphemeBreakTest.txt` went from 766 tests to 853, and 4 of the old ones
  changed their answer for this. They are `corpus/accept/graphemes`.
- **Case mapping:** 19 more delta runs each way, and 1 more multi-codepoint
  uppercase. 40 codepoints gained a mapping, among
  them U+0277 LATIN SMALL LETTER CLOSED OMEGA, assigned since 1.1, which had
  no uppercase until 18.0.0 gave it the new U+A7DD. So a bump changes the
  answer for characters that are not new.
- **Grapheme classes:** 2,529 numbers, from 2,499.
- **Identifier letters:** both front ends' `Parse.Letters` take 18.0.0's
  letters, so U+A7DD is a letter in a name.
- **Unchanged:** `White_Space`, and the `Cc`, `Cf`, `Zs`, `Zl`, `Zp` set that
  `Json.Value`'s messages print by number.

The corpus entries whose output changed, which the 0.2.0 notes list
(`release/notes/0.2.0.md`): `accept/unicode-version`, `accept/graphemes`,
`accept/string-case-mapping` (two rows, and `stock-gren`'s answer, node 22 at
Unicode 17.0, now differs on them) and `accept/identifier-letters-unicode-17`
(one row).

**Dgmk109 · On JavaScript, a name past ASCII is escaped** (2026-12-20). The
bump's gates found a defect older than the bump. The JS backend wrote a Geng
name into the JavaScript as it was, and Geng's letters are the pinned
version's, while an engine's are those of its own ICU: node 22's is at Unicode
17.0, node 18's at 15.1, and a browser is at whatever it shipped with. A name
with a letter the engine does not know is a syntax error, and the program does
not load at all. `var $app$$Case$x꟝ = 3;` failed on node 22 as soon as U+A7DD
was a letter, and node 18 already refused `var ᲊx = 1`, a letter from 16.0. The
gate had missed it because the shipped pipeline inlines a constant like `x꟝`
away. Three of the `run` gate's geng-hs variants (`nopasses`, `spec`,
`without-inlinematch`) keep it, so it was the one failure on them. C and
BEAM were not affected.

`Generate.JavaScript.Name` now writes every codepoint past ASCII in a name as
`$u`, its hexadecimal in capitals, and `$`: `x꟝` is `x$uA7DD$`, `ᲊx` is
`$u1C8A$x`. That applies to top-level names, their direct `name$` forms, cycle
names, locals, labels and temporaries. A Geng name has no `$`, so an escape
cannot meet a name. A record field past ASCII is written as a quoted key instead,
`{ "x꟝": 1 }` and `r["x꟝"]`. The object's key is then the field's own name,
for the kernel's value printer and for an extern's JavaScript, on any engine.
ASCII names and fields are written exactly as before, so no other output
changed. `--optimize`'s short field names were ASCII already.
`accept/identifier-letters-past-the-engine` puts U+A7DD and U+1DF41 (both
new in 18.0) into each kind of name.

**Until 0.2.0, the version was 17.0.0** (D161, 2026-09-12). It was the current final version
the day it was chosen — `Public/UCD/latest` resolved to it, and the `18.0.0`
directory on unicode.org redirects to `Public/draft/`. The UCD files are
vendored rather than fetched at table-build time, and the pin that is checked is
each file's SHA-256 rather than its URL; `m1b-str.md` §T16.1 is the decision and
`scripts/ucd-pins.tsv` is where it is written down.

That pin already disagrees with a host on the machine it was made on, which is
the argument for U2 stated as a fact: the devbox node 22 carries ICU 78.3 and
Unicode 17.0, and the system node 18 carries ICU 74.2 and Unicode 15.1. Two
runtimes, one machine, two answers for `toUpper` of anything assigned since.

A Unicode bump changes program behaviour — a new script gains case mappings,
a new emoji sequence becomes one grapheme — so it cannot be a patch. It is
also not a *breaking* change in the semver sense that D51's `geng diff` polices,
because no signature moves; a major version for every yearly Unicode release
would make majors meaningless. Minor, with the corpus diff published, is the
honest middle. The pinned version is a constant, `Unicode.version : String`,
so a program can say what it was built against.

## U4 · What is not in `core`

*The package is `std/unicode` (Gilbert, 2026-12-20). `docs/m4-unicode.md` surveys
its first piece, width, and in UN8 to UN14 character properties, normalization
with case folding, and word boundaries.*

- **Normalization** (NFC, NFD, NFKC, NFKD). The composition and decomposition
  tables are several times the size of everything above, and most programs
  never normalize. A `geng/unicode` package, written to the same rule.
- **Locale-aware anything**: Turkish dotless-i casing, final sigma, collation,
  locale-sensitive width. `core` has no notion of locale, and `String.toUpper`
  is documented as the locale-independent mapping. Same package.
- **Unicode-aware `Char` predicates** (`isLetter` over all scripts, `isMark`,
  script and block lookups). Same package. `Char.isAlpha` staying ASCII will
  surprise people, and the documentation says where the other one lives.
- **Bidi, line breaking (UAX #14), word segmentation (UAX #29 words).** Same
  package, when someone needs them.

`String.words` splitting on `White_Space` rather than UAX #29 word boundaries is
deliberate: it is what Gren does today, it is what people expect from a
function named `words`, and it needs no table.

## U5 · Decimal-to-float parsing — **DECIDED, with D75**

The review put this under O10 because it has the same shape. R5 pins the
*printing* side with a Ryu port; the parsing side — `String.toFloat`,
`Json.Decode.float` and `syntax.md` S5's float literals — needs a **correctly
rounded** decimal → binary conversion, and nothing had said so.

> **Correct rounding is the specification. The reference implementation is a
> Geng port of Eisel–Lemire with the arbitrary-precision fallback for the
> cases it cannot decide, and it is the implementation the frontend uses for
> literals.** Backends may substitute the host parser under C13's intrinsics
> rule, because ECMAScript's `Number()`, glibc's and musl's `strtod`, and OTP's
> `list_to_float/1` are correctly rounded and the corpus can hold them to it.

That is the opposite of U2's stance and the difference is principled: the
hosts *agree* on float parsing because IEEE 754 specifies it, and they
*disagree* on case mapping because nothing pins a Unicode version. The
intrinsics rule exists for exactly the first situation.

`corpus/accept/float-parse` carries the classic hard cases — halfway values
near 2^53, the 17-significant-digit round trips, `2.2250738585072012e-308`,
subnormals, and `inspect (parse s) == s` over R5's vector set.

## U6 · Corpus obligations

- `corpus/accept/string-case-mapping` — `toUpper`/`toLower` over ASCII, Latin
  Extended, Greek (including that `Σ` uppercases and `σ` is *not* given final-
  sigma treatment), Cyrillic, `ß` → `SS`, `ǅ` titlecase digraphs, and a
  character assigned in the pinned version's most recent release. ***Done in
  full, and green on the four fork targets 2026-09-12*** *(`m1b-str.md` §T17).
  The last row is two rows — U+A7CE and the astral U+16EA0, both new in 17.0 —
  and what they caught is that this machine's two nodes disagree about the
  second one: node 22 carries Unicode 17.0 and node 18 carries 15.1. Final sigma is the one
  divergence and it is the corpus's first that is not a defect in stock Gren:
  JavaScript's `toLowerCase` applies `SpecialCasing.txt`'s `Final_Sigma`
  condition, correctly, and U2 gives up the conditional mappings on purpose.
  Everything else — `ß` → `SS`, the ǅ digraph, the ﬁ ligature — the host already
  gets right.*
- `corpus/accept/string-trim-whitespace` — every `White_Space` codepoint is
  trimmed; U+200B (zero-width space, *not* `White_Space`) is not. ***Green on
  the four fork targets 2026-09-12*** *(`m1b-str.md` §T16); `stock-gren` is
  alone in its `divergence.txt`. It grew five `words` rows when `words` moved
  onto the same table, and those rows carry an upstream report of their own:
  `words ""` is `[ "" ]` on stock, one word and that word empty.* It
  measures the gap: 23 of the 25 `White_Space` codepoints and three of the four
  lookalikes are already right on JavaScript. The two that are not are U+0085
  NEL, which is `White_Space` and ECMAScript does not trim, and U+FEFF, which is
  not and ECMAScript does. So "three tables" is right and this one is two
  codepoints wide.
- `corpus/accept/graphemes` — the UAX #29 test file for the pinned version,
  `GraphemeBreakTest.txt`, run in full. This is the one place a published
  conformance suite exists, and it is used verbatim. ***Done, and green on the
  four fork targets the first time it ran, 2026-09-12*** *(`m1b-str.md` §T19):
  766 lines, and both halves of the case are generated from the file by
  `scripts/unicode-tables.py` — the source from its codepoints and
  `expected.txt` from where it puts its `÷`. A second case beside it,
  `accept/grapheme-api`, holds the twelve rows a file of boundaries cannot: the
  empty string, `graphemeLength`, `foldlGraphemes`, and that the clusters join
  back to the input.*
- `corpus/accept/inspect-nonprintable` — one character from each U2 class
  escapes; U+0020 and a printable astral character do not. ***Written and green
  on the four fork targets 2026-09-12*** *(`m1b-str.md` §T18), with one class
  short of the list: `Cs` is a surrogate and no corpus source can hold one,
  which the case says rather than works around. The `Cn` row is the one to
  watch — an unassigned codepoint escapes, so that row changes when the pin
  moves, which is what U3 makes a minor version.*
- `corpus/accept/char-predicates-ascii` — `Char.isAlpha 'é'` is `False`, on
  every backend, and the documentation is what says so. *Done, and it passes
  today: what it protects is the answer already given, against a backend that
  reaches for its host's `isLetter`.*
- `corpus/accept/float-parse` — per U5.
- **Bundle-size measurement** of the three tables under R1, recorded in
  `representation.md` R1's open number when M1b ships.
