# Survey: `std/unicode`, starting with width

Status: **width built, 2026-12-21 (Dgmk110, UN7).** It began as a survey the
same day. **The second round, UN8 to UN14, was a survey** (2026-12-21) of
character properties, normalization and case folding, and word boundaries,
asked for by Gilbert before anything else needs them. **Its first piece,
categories and scripts, is built (Dgmk111, UN15),** and **its second,
normalization and case folding (Dgmk112, UN16).** Word boundaries wait for a
user (UN14). `docs/unicode.md` U4 is
where the package was promised: normalization, locale-aware casing,
Unicode-aware `Char` predicates, bidi, line breaking and word segmentation,
"when someone needs them". The first need has come: how many terminal cells a
string takes (`m4-terminal.md` §TU6). Gilbert put the package at `std/unicode`,
beside `core` and outside it (2026-12-20). This survey measures what a width
answer has to agree with, finds a user in the standard library already, and
proposes the first piece.

## UN1 · What there is to build on

`core` pins Unicode 18.0.0 (`unicode.md` U3, Dgmk108). `scripts/ucd-pins.tsv`
names the UCD files with their SHA-256s, `scripts/ucd.sh` vendors them under
`vendor/unicode/18.0.0/`, and `scripts/unicode-tables.py` generates
`Unicode.Tables`, read by `Unicode.Lookup`'s binary search over sorted ranges.
`Unicode.Lookup` is not exposed. Its own documentation says a Unicode-aware
predicate family belongs to this package and not to `core`.

What width needs and `core` does not have:

| property | file | pinned today |
|---|---|---|
| `East_Asian_Width` | `EastAsianWidth.txt` | no |
| `General_Category` | `UnicodeData.txt` | yes |
| `Default_Ignorable_Code_Point` | `DerivedCoreProperties.txt` | yes |
| `Grapheme_Cluster_Break` (`V`, `T`, `Prepend`, `Regional_Indicator`) | `auxiliary/GraphemeBreakProperty.txt` | yes |
| `Emoji_Modifier` | `emoji/emoji-data.txt` | yes |
| emoji variation bases | `emoji/emoji-variation-sequences.txt` | no |

Two new files, both fetched for this survey from `Public/18.0.0/ucd/`:
`EastAsianWidth.txt` (SHA-256 `a0cf29ea…39aa`, 2,754 lines) and
`emoji-variation-sequences.txt` (`ff170756…4da3`).

## UN2 · Who needs it here already

- **`argparse`.** `Argparse.PrettyPrinter.visibleWidth` wraps help text by
  counting codepoints, less ANSI escapes. A help line in Japanese or Korean
  takes twice the cells it counts and runs past the terminal's edge, and one
  with a combining accent wraps a cell early. `argparse`'s labels are there to
  be translated, so CJK help text is not hypothetical. This is a standard
  package that needs the answer.
- **The terminal library** (`m4-terminal.md` §TU6, §TU8): every cell it lays
  out.
- **Tables in text**: `std/test`'s `AsciiTable`, `geng`'s `Terminal.Guide`
  (`String.padRight` by codepoints), and any program that lines columns up.

## UN3 · Width has no standard, so the terminal is the standard

UAX #11 gives `East_Asian_Width` and says it is not a width. Each terminal
builds its own rule on it, and a program laid out by a different rule than its
terminal's misplaces everything after the first disagreement on a row. The
reference here is Ghostty's, for two reasons. puritty's `Vt.Width` is generated
from it (`vt/gen-width.py`, puritty `vt-core.md` §VC17), so Geng's terminal
emulator already agrees with it. And it is written down as rules over UCD
properties, in uucode 0.2.0's `Wcwidth` component, not as a hand-kept list.

**Measured: a plain UAX #11 rule against Ghostty.** The plain rule is the one
`wcwidth` implementations start from: 0 for `Mn`, `Me`, `Cf` and the Hangul
medial and final jamo, 2 for `East_Asian_Width` `W` or `F`, and 1 otherwise.
Compared with Ghostty's table (puritty's `Vt/Width.geng`, whose ranges are
Ghostty's) over the 172,808 assigned, non-control, non-private codepoints from
U+0020, **70 differ**, in eight groups:

| n | plain | Ghostty | what they are | Ghostty's rule |
|---|---|---|---|---|
| 32 | 0 | 1 | `Cf` prepended concatenation marks, U+0600… | `Prepend` keeps its standalone width |
| 26 | 1 | 2 | regional indicators U+1F1E6–1F1FF (`East_Asian_Width` `N`) | `Regional_Indicator` is 2 |
| 5 | 1 | 0 | `Lo` Kirat Rai vowel signs U+16D63… (`GCB=V`) | `V` and `T` are 0, not only Hangul's |
| 2 | 2 | 0 | Hangul fillers U+115F, U+3164 (`W`) | `Default_Ignorable_Code_Point` is 0, before `W` |
| 1 | 1 | 0 | U+FFA0 halfwidth Hangul filler | the same |
| 2 | 1 | 2 | U+2E3A two-em dash, U+2E3B three-em dash | named: 2, and 3 capped at 2 |
| 1 | 1 | 0 | U+2028 line separator | `Zl`, `Zp` are 0 |
| 1 | 1 | 0 | U+2029 paragraph separator | the same |

**Measured: uucode's rules, written out from the UCD alone, reproduce
Ghostty's table exactly: 0 differences over U+0100 to U+10FFFF.** Below U+0100
Ghostty prints every codepoint in one cell, U+00AD included, and so does the
rule. The rules, in order:

1. `Cc`, `Cs`, `Zl`, `Zp`: 0. U+00AD: 1. `Default_Ignorable_Code_Point`: 0.
   U+2E3A: 2, U+2E3B: 3. `East_Asian_Width` `W` or `F`: 2.
   `Regional_Indicator`: 2. Otherwise 1. U+20E3 is 2 alone. This is the
   *standalone* width. U+20E3 is `Me`, so rule 3 still makes it 0 as a
   codepoint: its 2 is uucode's, and Ghostty's table does not use it.
2. A codepoint is *zero in a cluster* if its standalone width is 0, or it is an
   `Emoji_Modifier`, `Mn`, `Me`, or `GCB` `V`, `T` or `Prepend`.
3. A codepoint's width is 0 if it is zero in a cluster and neither an
   `Emoji_Modifier` nor `Prepend`, and otherwise its standalone width, at most 2.

Over every codepoint the result is **1,011 runs of equal width, 510 of them not
1**, the size of one of `core`'s middling tables (`graphemeRanges` is 2,529
entries). `East_Asian_Width` `A`, ambiguous, covers 1,271 assigned codepoints
outside private use, and Ghostty gives them 1. Terminals with a CJK legacy
setting give them 2. That is a setting, not data (UN6 Q2).

The other terminals of `m4-terminal.md` §TU4.1 were not measured here, and
each has a rule of its own. A program on one of them may disagree with this
rule on codepoints like UN3's seventy, and the library cannot know which
terminal it is on. What it can do is say whose rule it is.

## UN4 · Clusters

A terminal without mode 2027 gives each codepoint its own width. A terminal with
it gives each grapheme cluster one width, and Ghostty's is
`unicode/grapheme.zig`'s `graphemeWidth`, "the same segmentation and width rules
as Terminal.print with mode 2027":

- the cluster starts at its first codepoint's width;
- VS16 (U+FE0F) after an emoji variation base makes it 2, VS15 (U+FE0E) makes
  it 1, and after anything else either one is ignored. There are 371 bases in
  18.0.0's `emoji-variation-sequences.txt`, 359 of them
  `Extended_Pictographic`;
- any later codepoint that is not zero in a cluster makes it 2.

`core`'s `String.foldlGraphemes` segments by the same UAX #29 at the same
version, so the library needs no segmenter of its own. Ghostty's own tests of
`graphemeWidth` (`expectGraphemeWidthParity` in `Terminal.zig`: U+2764 U+FE0F,
`x` U+FE0F U+FE0F, U+231A U+FE0E U+FE0F, a pirate flag's ZWJ sequence, a keycap)
are cases to carry over.

## UN5 · The first piece, proposed

**Placement: standard, `std/unicode`.** `releasing.md` §RL3.1 makes a package
standard when another standard package needs it, and `argparse` does (UN2).
The table must also be at `core`'s Unicode version, which only the same
generator and the same pins guarantee. A hosted package would lag a bump.

**Generation:** `scripts/unicode-tables.py` writes `std/unicode`'s table beside
`core`'s, from the same pins, with the two new files added to
`scripts/ucd-pins.tsv`. A bump then moves both, and the gates see both.

**API**, one module to start:

```
module Unicode.Width exposing (char, string, codepoints)

char : Char -> Int          -- 0, 1 or 2: a codepoint alone (UN3's rule 3)
string : String -> Int      -- the sum over grapheme clusters (UN4): mode 2027
codepoints : String -> Int  -- the sum over codepoints: a terminal without 2027
```

A control character is 0, as in a terminal that does not print it. ANSI escape
sequences are text to this module; skipping them is the caller's job, as
`argparse` does now, or the terminal library's.

**`argparse` moves to it** in the same piece: `visibleWidth` sums
`Unicode.Width.string` over the text between escapes. That is the change a user
sees, and the test of the API.

**Tests:** `std/unicode/tests` (with `suites.py`'s count), a corpus case authored
from UN3's eight groups and UN4's cluster cases (D68), and puritty's `Vt.Width`
as a second opinion. Its ranges are Ghostty's, so a test can hold every
codepoint of the generated table to them while the two are at the same version.

**Registering a standard package** is what §RL22.22 did for `argparse`
(f9631f535): `geng.toml`, the `Help.Standard` list the build regenerates,
`docs.py` and `fmt.py`, `corpus/doc/cases/index`,
`reject/bare-name-not-standard`'s message, `suites.py`, and the
`releasing.md` list.

## UN6 · Questions for Gilbert, answered

Gilbert took the four proposals as they stood (2026-12-21): Ghostty's rule,
ambiguous characters at 1, `Unicode.Width.char`, `string` and `codepoints`, and
`argparse` in the same piece.

## UN7 · Decisions, and what was built

**Dgmk110 · `std/unicode` is standard, and its width is Ghostty's rule**
(Gilbert, 2026-12-21). UN5 as proposed, built the same day:

- `scripts/ucd-pins.tsv` pins `EastAsianWidth.txt` and
  `emoji/emoji-variation-sequences.txt` at 18.0.0, and
  `scripts/unicode-tables.py`'s `width_tables` writes UN3's three rules once,
  into `std/unicode/src/Unicode/Width/Table.geng`: 509 runs of width 0 or 2
  from U+0080, 16 ranges that are zero only inside a cluster, and 183 ranges of
  variation bases. `core`'s generated modules did not change.
- **The table equals Ghostty's.** Read back out of the generated module, it
  differs from puritty's `Vt.Width` ranges on no codepoint from U+0100 to
  U+10FFFF.
- `Unicode.Width.char`, `string` and `codepoints` (UN4's cluster rule, as
  Ghostty's `graphemeWidth` has it) read it, answering ASCII without it. The
  generator refuses a table that disagrees with that ASCII answer.
- `std/unicode/tests`, 56 tests, and `corpus/accept/unicode-width`, 28 rows,
  passing on geng-hs, geng-beam and geng-c. Two of the tests' first answers were
  wrong and the code right. U+20E3 is 0 as a codepoint (rule 3, above), and an
  unassigned tag, U+E0080, is 0, because the whole tags block is
  `Default_Ignorable_Code_Point`.
- `argparse` measures text in cells. `visibleWidth` takes `Unicode.Width.string`
  of the text between escapes, the word wrapper and the indent arithmetic use
  it, and the hard split cuts by cells between grapheme clusters, never inside
  one. There are four new tests, and all four fail on the code before.
- `std/unicode` is registered as `argparse` was (§RL22.22). `Help.Standard`
  and `doc`'s index case list it, `reject/bare-name-not-standard`'s message
  names it, and `fmt.py`, `docs.py`, `suites.py` and `THIRD-PARTY-NOTICES.md`
  know it.

## UN8 · The second round: what else the package was promised

Gilbert asked (2026-12-21) what else belongs in `std/unicode` before the terminal
work goes on, whether or not the terminal needs it. `unicode.md` U4's list is
normalization, locale-aware casing, Unicode-aware `Char` predicates, bidi, line
breaking and word segmentation. This round measures three of them, in the order
they were put to Gilbert: character properties (UN10), normalization with case
folding (UN11) and word boundaries (UN12). UN13 says why the rest wait.

The files they read, fetched for this survey from `Public/18.0.0/ucd/`, none of
them pinned yet:

| file | SHA-256 | for |
|---|---|---|
| `Scripts.txt` | `0071fd81…2a6a` | `Script` |
| `ScriptExtensions.txt` | `5c9d34a9…ec23` | `Script_Extensions` |
| `CaseFolding.txt` | `a0047976…7b0d` | case folding |
| `DerivedNormalizationProps.txt` | `98ac7f67…1ccd` | `Full_Composition_Exclusion`, the quick-check properties |
| `NormalizationTest.txt` | `25a50d81…dde3` | the conformance file, as `GraphemeBreakTest.txt` is for graphemes |
| `auxiliary/WordBreakProperty.txt` | `8dbfa170…1aec` | `Word_Break` |
| `auxiliary/WordBreakTest.txt` | `3dd70c07…86a5` | the conformance file |

`General_Category`, `Canonical_Combining_Class` and the decomposition mappings
are in `UnicodeData.txt`, `Extended_Pictographic` in `emoji-data.txt`, both
pinned already. `CompositionExclusions.txt` is not needed:
`Full_Composition_Exclusion` derives it.

## UN9 · Who needs them here already

Searched: every `.geng` outside tests in `compiler/src`, `std/`, puritty, the
Story Point Saloon and Oh No! Type!.

- **Comparing names without case.** The Saloon refuses a second member with the
  same name by `String.toLower m.name == String.toLower who.name`
  (`shared/src/Saloon/Room.geng:289`), and Oh No! Type! finds players the same
  way (`game/src/Players.geng:198`, `Main.geng:1809`). `toLower` is not a
  caseless match. Measured, with the tables of UN11:

  | a | b | `toLower` equal | folded equal | NFD, folded, NFD equal |
  |---|---|---|---|---|
  | `STRASSE` | `straße` | no | yes | yes |
  | `ΣΟΦΟΣ` | `σοφος` | no | yes | yes |
  | `José` (U+00E9) | `José` (`e` U+0301) | no | no | yes |

  The last row is two people typing the same name on two keyboards, and the
  last column is Unicode's *canonical caseless match* (§3.13, D145). Neither
  program can say it today.
- **Letters past ASCII.** Oh No! Type!'s `Lesson.isPunctuation` is
  `String.all (\c -> not (Char.isAlphaNum c))`, and `Char.isAlphaNum` is ASCII,
  so `é` or `ñ` would be drilled as punctuation. No Latin course has an accented
  letter yet, so it is latent. Its `Pinyin.isHan` is two hand-kept ranges,
  U+4E00–9FFF and U+3400–4DBF. `Script` `Han` is 21 ranges, and the ones it
  misses include the compatibility ideographs and every supplementary-plane
  extension (`𠮷`, U+20BB7).
- **Word motion.** puritty has two: `TextEdit.wordLeft`/`wordRight` (Ctrl+Left
  and Ctrl+Right in its text boxes) and `Vt.View.wordLeft`/`wordRight` (a
  double-click selects a word). Both are rules of their own, and the first is
  deliberately not UAX #29 (UN12).
- **Not the compiler.** A name is letters (`Lu`, `Ll`, `Lt`, `Lm`, `Lo`, from
  `Parse.Letters`) and never a combining mark. So a precomposed `café` is a
  name and a decomposed one is not, and the parser does not need to normalize
  to tell two names apart. Measured against the built front end, a decomposed
  name is refused, but by the fallback message: "I got stuck while parsing the
  `cafe` definition", with the caret on the mark and no word about why. Text that
  arrives decomposed, as macOS file names often do, meets exactly that. This is the
  parser's message to fix, not this package's work (UN14 Q4).

## UN10 · Character properties

**Measured over Unicode 18.0.0**, encoded as `core`'s tables are (`[lo, hi,
value]` from U+0080, the commonest value left out), with the width table's 12.6
bytes of generated source a number as the yardstick:

| property | values | ranges | source |
|---|---|---|---|
| `General_Category` | 30 | 3,439 | about 127 KiB |
| `Script` | 178, `Unknown` among them | 995 | about 37 KiB |
| `Script_Extensions` | 120 distinct sets | 210 lines | small |

For scale: `core`'s `graphemeRanges` is 843 ranges, `Width.Table` 509 runs and
`core`'s whole `Unicode.Tables` 119 KB of source. A full `General_Category` would be
bigger than any table `core` has. The predicates alone need less: the
families `L` 694 ranges, `M` 333, `N` 148, `P` 200, `S` 245, `Z` 8. Compiling whole
programs (`representation.md` R1) ships only the tables a program's calls
reach, as `unicode.md` says of `core`'s case table, so the cost falls on
programs that ask.

**What other libraries call `isLetter`.** Go's `unicode.IsLetter` and Python's
`str.isalpha` are `General_Category` `L*`. Rust's `char::is_alphabetic` is the
derived `Alphabetic` property, which adds `Nl` and the `Other_Alphabetic` marks,
such as Devanagari's vowel signs. For a word typed in Hindi the two answers
differ inside the word (UN14 Q1).

**Value sets that grow.** Between Unicode 17.0 and 18.0
`PropertyValueAliases.txt` gained three scripts (Jurchen, Proto_Cuneiform,
Seal) and no general category or `Word_Break` value: 176 to 179 `sc` lines, 38
`gc` lines both times, 23 `WB` lines both times. A Geng custom type with a
constructor for each script would break every exhaustive `when` at each Unicode
bump. One for each category would not, as measured over this bump (UN14 Q2).

## UN11 · Normalization, and case folding

**Measured: the four forms come out of the tables alone.** A prototype built
only from `UnicodeData.txt`'s decompositions and combining classes,
`Full_Composition_Exclusion`, and Hangul's arithmetic (§3.12, as `core`'s
graphemes already do) gives NFC, NFD, NFKC and NFKD of every column of all
**20,171 rows of `NormalizationTest.txt` with 0 differences**, and leaves every
codepoint outside its Part 1 (17,154 listed) unchanged, as the file requires.
Without the reordering of combining marks, 11,650 rows fail, so the test can
fail. The tables:

| what | size |
|---|---|
| canonical decompositions | 2,081 |
| compatibility decompositions | 3,901 |
| codepoints in all the mappings | 8,812, about 182 KiB of source with their keys |
| non-zero `Canonical_Combining_Class` | 1,002 codepoints, 422 ranges, 56 values |
| primary composites (pairs that compose) | 961 |
| quick-check ranges | `NFC_QC` 74 `N` and 50 `M`; `NFKC_QC` 400 `N` and 50 `M` |

Hangul's 11,172 syllables are arithmetic and in none of these. This is U4's
"several times the size of everything above" measured, and is why it is here
and not in `core`. A program that calls only `nfc` needs the canonical half
alone. The compatibility mappings, about two thirds of the entries, are only for
NFKC and NFKD.

**Case folding.** `CaseFolding.txt` has 1,501 common, 105 full, 32 simple and
2 Turkic entries. Full folding, read from it, equals Python's `str.casefold` on
all 286,719 codepoints that Python's Unicode 15.0 knows. That is a check of the
reading, not of the version. Measured against `core`:

- full folding differs from `String.toLower` on 298 codepoints: Cherokee (92 in
  the U+13xx block and 80 at U+AB70), Greek Extended (80, 64 of them the iota-subscript forms),
  ligatures such as U+FB00, and `ß`, `ς`, `ſ` and the like.
- **`fold (toLower x)` equals `fold x` on every codepoint**, all 1,114,112. So
  `fold` can be `String.toLower` and then one table of the **184 codepoints a
  lowercase can hold that still fold to something else**. That is far less
  than a table of its own (1,351 runs and 105 longer mappings), and it reuses
  `core`'s case table rather than copying it, though `Unicode.Lookup` is not
  exposed.

Canonical caseless matching is then `nfd (fold (nfd a)) == nfd (fold (nfd b))`,
the table of UN9. The Turkic `T` entries are locale and stay out with the rest
of locale (UN13).

## UN12 · Word boundaries

**Measured: UAX #29's word rules at 18.0.0 come out of `Word_Break` and
`Extended_Pictographic`.** A prototype of WB1 to WB999, the rules
`WordBreakTest.txt` cites, gives all **1,944 rows with 0 differences**. With
WB13 (Katakana) removed, 3 rows fail. `Word_Break` has 19 values and 1,100
ranges from U+0080, about 41 KiB of source. `core`'s grapheme machinery is the
model: a `State` and a `step`, as `Unicode.Grapheme` has.

**What it does not do, measured on the prototype:**

| text | UAX #29 words |
|---|---|
| `สวัสดีครับ` (Thai) | `ส`, `วั`, `ส`, `ดี`, `ค`, `รั`, `บ` |
| `日本語のテキスト` | `日`, `本`, `語`, `の`, `テキスト` |
| `한국어 문장` | `한국어`, ` `, `문장` |
| `user@host.example:/path` | `user`, `@`, `host.example`, `:`, `/`, `path` |
| `can't stop 3.14 été` | `can't`, `stop`, `3.14`, `été` and the spaces |

Thai and Chinese words need a dictionary. UAX #29 says so, and its default
rules break Thai into syllable pieces and Han one ideograph at a time. Oh No!
Type! has Thai courses, so it would not get Thai words from this. And
`host.example` is one word, where puritty's `TextEdit` stops at the `.` on
purpose ("so Ctrl+Left stops inside `user@host:/path`"). Of UN9's users none
would move to UAX #29 words as they stand. Its value is for text in Latin,
Greek, Cyrillic, Korean or kana, in a program that has no rule of its own yet,
such as the terminal library's text field when it has one (UN14 Q3).

## UN13 · What waits

- **Line breaking (UAX #14):** when `argparse` or a terminal text view wraps
  prose in Chinese, Japanese or Thai. Today `argparse` wraps at spaces and cuts
  between grapheme clusters (UN7), right for the languages it is translated into
  so far.
- **Bidi (UAX #9):** large, and terminals mostly do not reorder, so the
  terminal library gains nothing from it.
- **Locale: Turkic casing, final sigma, collation.** These need CLDR data as
  well as the UCD, so they are a package of their own. Collation is CLDR's root
  order and tailorings, not a UCD table.
- **Names and confusables (UTS #39):** large tables, and nothing here asks for
  them.

## UN14 · Proposed, and questions for Gilbert, answered

**Proposed: two pieces, in this order**, each with its tests (a
`std/unicode/tests` module, a corpus case, and the conformance file run as
`corpus/accept/graphemes` runs `GraphemeBreakTest.txt`), its pins, and its
section here:

1. **`Unicode.Category` and `Unicode.Script`.**
   ```
   category : Char -> Category      -- a custom type, the 30 values
   isLetter, isMark, isNumber, isPunctuation, isSymbol, isSeparator : Char -> Bool
   script : Char -> Script          -- opaque
   hasScript : Script -> Char -> Bool   -- by Script_Extensions
   ```
   with a named `Script` value for each script (`Unicode.Script.han`), and
   `code : Script -> String` giving ISO 15924's (`"Hani"`).
2. **`Unicode.Normalize` and `Unicode.Case`.**
   ```
   nfc, nfd, nfkc, nfkd : String -> String
   isNfc : String -> Bool           -- the quick check, then the full test on Maybe
   Unicode.Case.fold : String -> String
   Unicode.Case.equal : String -> String -> Bool   -- canonical caseless match
   ```
   `fold` as UN11 measured it: `String.toLower`, then the 184.

Word boundaries (UN12) are measured and would be cheap to build, but no user
here would take them as they are. The proposal is to leave them until one does,
which is a change from what was put to Gilbert before the measurement.

**Q1 · Which letters are letters?** `isLetter` as `General_Category` `L*`, like
Go and Python, or as `Alphabetic`, like Rust? *Proposed:* `L*`, named for
the category, since `category` exposes the same answer. An `isAlphabetic` can
follow if a user needs one.

**Q2 · `Script` opaque, `Category` a custom type?** Scripts grow with each
Unicode version (UN10), and categories did not across this bump. *Proposed:*
as above.

**Q3 · Word boundaries now or later?** *Proposed:* later, with the first
program that wants them.

**Q4 · The parser's message for a mark in a name** (UN9). *Proposed:* a
register item in `open-items.md`. A name that stops at a combining mark should
say that a name is letters, and that the file may be decomposed (NFD).

**Answered** (Gilbert, 2026-12-21): all four as proposed. `isLetter` is
`General_Category` `L*`. `Script` is opaque with a named value for each script,
and `Category` is a custom type. Word boundaries wait for a user. The parser's
message is a register item (`open-items.md`, M4). The two pieces go ahead in
the proposed order.

## UN15 · Decisions, and what was built: categories and scripts

**Dgmk111 · `Unicode.Category` and `Unicode.Script`, by UN14's answers**
(Gilbert, 2026-12-21). UN14's first piece, built the same day:

- `scripts/ucd-pins.tsv` pins `Scripts.txt`, `ScriptExtensions.txt` and
  `PropertyValueAliases.txt` at 18.0.0. `scripts/unicode-tables.py` writes
  `Unicode/Category/Table.geng` (each ASCII codepoint's category, and 3,439
  runs from U+0080 without `Unassigned`, 121 KB of source),
  `Unicode/Script/Table.geng` (178 codes and names, 995 script runs, 179
  extension runs over 120 sets, 52 KB) and the whole of `Unicode/Script.geng`,
  since a named value for each script has to live in the module that hides
  `Script`'s constructor.
- **`Category` is a custom type** of the thirty categories in UAX #44's order,
  so a family is a range of indexes. Its constructors are hand-written and the
  generator refuses a `type Category` whose order is not the table's. Unicode's
  stability policy says "The enumeration of General_Category property values
  is fixed. No new values will be added.", so a `when` over the thirty is safe
  across bumps. It promises nothing of the kind for `Script` or `Word_Break`.
  A type that exposes its constructors derives `Eq`, `Ord` and `Inspect`
  without asking, and the compiler refuses a redundant `@derive`.
- **`Script` is opaque** (`@derive(Eq, Ord, Inspect)`), ordered by ISO 15924
  code, with `script`, `hasScript` (by `Script_Extensions`, which replaces a
  character's `Common` or `Inherited`: `hasScript common '、'` is `False`),
  `code`, `name`, `fromCode`, and a value for each script named for its UCD
  name (`oldItalic`). The generator refuses a name that is a Geng keyword or
  clashes with a function. ASCII is answered without the tables, Latin letters
  and everything else `Common`, and the generator refuses a database that says
  otherwise. So does `ScriptExtensions.txt` listing an ASCII codepoint.
- `Unicode.Ranges`, not exposed, is the one copy of the halving search the
  package's tables are read with. `Unicode.Width` moved onto it from its own
  copy, which is one more binding in `unicode-width`'s link (95 to 96).
- **The tables equal the database.** Read back out of the generated modules,
  categories differ from `UnicodeData.txt`, scripts from `Scripts.txt` and
  extension sets from `ScriptExtensions.txt` on no codepoint of the 1,114,112.
  Python's `unicodedata` (Unicode 15.0) disagrees on two it assigns, U+0295
  (`Ll` there, `Lo` in 18.0) and U+1171E (`Mn` there, `Mc`), which the
  categories have changed to since.
- Tests: `std/unicode/tests` gains `Categories` (63: one character of each
  category, inside the first-and-last blocks, two letters new in 18.0, each
  family in and out) and `Scripts` (43, two of them its order), 162 in all. A
  wrong category for the C1 controls and a wrong script for ASCII letters fail
  4 of them, and expecting `adlam` after `arabic` fails its test.
  `corpus/accept/unicode-category-script`, 41 rows, passes on every target that
  has `std/unicode`.

## UN16 · Decisions, and what was built: normalization and case folding

**Dgmk112 · `Unicode.Normalize` and `Unicode.Case`, by UN14's answers**
(Gilbert, 2026-12-21). UN14's second piece, built the same day:

- `scripts/ucd-pins.tsv` pins `DerivedNormalizationProps.txt`,
  `CaseFolding.txt` and `NormalizationTest.txt` at 18.0.0. The generator writes
  `Unicode/Normalize/Table.geng` (422 combining-class runs; the full canonical
  decompositions of 2,081 codepoints and the full compatibility ones of the
  3,917 whose compatibility decomposition is not their canonical one; 961
  primary composites under 391 first codepoints, at most 19 under one; 124
  `NFC_Quick_Check` runs; 367 KB of source) and `Unicode/Case/Table.geng`
  (UN11's 184 foldings, 10 KB).
- **The generator runs UAX #15 over the tables before it writes them**, in
  Python, the algorithm `Unicode.Normalize` is, and refuses them unless all
  four forms of all five columns of every row of `NormalizationTest.txt` are
  the file's. Leaving out the reordering of marks, folding by the `S` entries
  instead of the `F` ones, and composing excluded composites each stop it,
  naming the row or codepoint. It also refuses a fold table unless
  `String.toLower` and then the table is `CaseFolding.txt`'s full folding on
  every codepoint, and a Part 1 of `NormalizationTest.txt` that is not single
  codepoints in order.
- `Unicode.Normalize`: `nfc`, `nfd`, `nfkc`, `nfkd` and `isNfc`. A mark is
  placed by insertion behind the marks of a higher class, so marks of one
  class keep their order (`Array.sortBy` does not promise to be stable).
  Composition is UAX #15's, and Hangul is arithmetic, as in `core`'s
  graphemes. Each form returns its input without copying when every
  codepoint is below a floor the generator computes (U+00C0 for the canonical
  forms, U+00A0 for the compatibility ones), and `nfc` also when the quick
  check says yes. `isNfc` normalizes only on the quick check's maybe.
- `Unicode.Case`: `fold` is `String.toLower`, then the 184-entry table, as
  UN11 measured; `equal` is §3.13's canonical caseless match,
  `nfd (fold (nfd x))` on both sides. The Turkic entries stay out with locale.
- **A table of sequences is one flat `Array Char` and the index each starts
  at.** The first version held them as `Array (Array Char)`. A literal of
  sixteen or more constants is a static table and a loop in the C backend's
  output (D664), but an array of arrays is an allocation and a store for each
  inner array's items, so `compatibilityValues` alone was one
  function of 43,044 lines. clang with D490's UBSan flags took 126 s and 6 GB
  over the program, and the conformance case took 170 s to build on
  `geng-c`. Flat, clang takes 1.9 s and the case 13 s, and the program runs in
  1.0 s. That cost is the backend's shape for a nested literal, which
  0.1.1 fixes on the branch `0.1_fixes`, which is not merged into `main`
  (the register item, `open-items.md` M4).
- `Unicode.Ranges.find` gains the stride-1 search of single sorted keys, which
  `core`'s `halve` has and UN15's copy had left out.
- Tests: `std/unicode/tests` gains `Normalizing` (41) and `Folding` (24), 227
  in all, every expectation read from the files. With the reordering of marks
  turned off in `Unicode.Normalize`, 4 of them fail and the conformance case
  below reports 30 of Part 0's 46 rows wrong, all 2,004 of Part 2's and 281 of
  Part 4's 735. With `fold` not reading its table, 12 fail and so does
  `unicode-case-fold`.
  `corpus/accept/unicode-normalize-conformance` is generated from
  `NormalizationTest.txt` as `corpus/accept/graphemes` is from
  `GraphemeBreakTest.txt`: its 20,171 rows, kept as the file writes them, hex
  and semicolons in 54 strings of up to 400 rows, read when it runs, and
  checked against every condition of the file, Part 1's invariance over the
  other 1,094,910 codepoints included. Twenty thousand literals would have
  made it the largest program in the corpus; as it is the source is 1.1 MB.
  The targets that keep a call for every step of a loop (`geng-hs-nopasses`,
  `geng-hs-spec`) overflowed node's stack mapping Part 1's 17,154 rows at
  once, so every loop in it goes a piece, or a block of 256 codepoints, at a
  time. `geng-c-gc`, which collects every thousand allocations, passes it in
  678 s, past the harness's 180 s, so it skips it as it skips `json-deep`.
  `corpus/accept/unicode-case-fold`, 21 rows, holds a folding of each kind and
  the quick check's three answers, and runs there.

