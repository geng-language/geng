# Survey: `std/unicode`, starting with width

Status: **built, 2026-12-21 (Dgmk110, UN7).** It began as a survey the same
day. `docs/unicode.md` U4 is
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
