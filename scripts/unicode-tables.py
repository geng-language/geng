#!/usr/bin/env python3
"""Generate `Unicode` and `Unicode.Tables` from the pinned Unicode Character
Database. `docs/unicode.md` U2 and U3, `docs/m1b-str.md` §T16, D161. Also
`std/unicode`'s `Unicode.Width.Table` (`docs/m4-unicode.md`, Dgmk110), its
`Unicode.Category.Table`, `Unicode.Script` and `Unicode.Script.Table`
(UN15, Dgmk111), the identifier letters, and `corpus/accept/graphemes`.

    ./scripts/unicode-tables.py            # write the two modules
    ./scripts/unicode-tables.py --check    # fail if what is on disk is not this

The input is `vendor/unicode/<version>/`, which `scripts/ucd.sh` fetches and
checksums against `scripts/ucd-pins.tsv`. The output is checked in, in the
`core` fork, so nothing but this script ever needs the UCD present.

Three tables, and one shape between them: a sorted array of ranges, searched by
halving. A range is stored flat — `[lo, hi, lo, hi, ...]` — rather than as an
array of records, for `ryu-tables.py`'s reason: a record is an allocation, and
a table with a thousand of them charges a program for a thousand.

  * **`whitespaceRanges`** — the `White_Space` property from `PropList.txt`.
    Eleven ranges, twenty-five codepoints. U2 calls it "none worth the name" as
    tables go and it is here for the two codepoints where ECMAScript's
    whitespace and Unicode's disagree (`corpus/accept/string-trim-whitespace`).

  * **`upperRuns` / `lowerRuns`** — full, non-locale case mapping: the simple
    mappings in fields 12 and 13 of `UnicodeData.txt`, overridden by the
    *unconditional* entries of `SpecialCasing.txt`. A run is `[lo, hi, delta]`,
    which is what makes the table small: 1,580 uppercase pairs are 688 runs,
    because case mappings come in alphabets. The mappings that produce more
    than one codepoint cannot be a delta and are a second, tiny table —
    `upperMultiFrom` and the strings in `upperMultiTo`.

    The conditional entries are dropped, which is U2's decision and costs
    `Final_Sigma`: `toLower "ΟΔΟΣ"` is `"οδοσ"` here and `"οδος"` in a
    context-aware implementation.

  * **`nonPrintableRanges`** — R5's "non-printable", which U2 *defines* as
    general categories `Cc`, `Cf`, `Cs`, `Co`, `Cn`, `Zl`, `Zp` and `Zs` other
    than U+0020. `Cn` is the interesting one: unassigned codepoints are not
    listed in `UnicodeData.txt` at all, so the table is built by marking the
    whole codespace non-printable and clearing the codepoints the file assigns
    to some other category. That is also why this table moves the most when the
    pin moves, and why U3 makes a Unicode bump a minor version.

  * **`wordRanges`** — general categories `L*` and `N*` above ASCII, which is
    where `String.Parser.keyword` says a word goes on (`docs/m3-sweep.md`
    §SW25, D641). Below 128 the answer is `Char.isAlphaNum`, and the generator
    refuses a database in which the ASCII letters and digits are anything else.

And one table that is not `core`'s:

  * **`Compiler.Parse.Letters`**, in `compiler` — which letters an
    identifier may start with or contain, as `[lo, hi, class, ...]` over the
    general categories `Lu`/`Lt` (may start an upper-case name), `Ll` (a
    lower-case one) and `Lm`/`Lo` (may only continue one). That is the Haskell
    frontend's rule (`Parse/Variable.hs`: `isUpper`, `isLower`, `isAlpha`), and
    it lives beside the parser rather than in `core` because what a name is
    belongs to the language, not to `Char` (`docs/m1b-str.md` §T23).

  * **`Parse.Letters`**, in the Haskell frontend — the same table, so that the
    two frontends answer from the pinned version and not one from GHC's
    `Data.Char` and the other from this file.

  * **`Geng.Front.Parser.Letters`**, in `internal/front` — the same module as
    `Compiler.Parse.Letters`, for the compiler's own parser in Geng.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PINS = REPO / "scripts" / "ucd-pins.tsv"
UCD = REPO / "vendor" / "unicode"
CORE = REPO / "std" / "core" / "src"
CASE = REPO / "corpus" / "accept" / "graphemes"
COMMON = REPO / "std" / "compiler" / "src"
HASKELL = REPO / "compiler" / "compiler" / "src"
FRONT = REPO / "internal" / "front" / "src" / "Geng" / "Front"
UNICODE = REPO / "std" / "unicode" / "src"

MAX_CODEPOINT = 0x10FFFF

# U2's definition of "non-printable", as general category names.
NON_PRINTABLE = {"Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp", "Zs"}

# UAX #29's three properties, packed into one value per codepoint: the
# `Grapheme_Cluster_Break` class in the low four bits, `Extended_Pictographic`
# in the fifth, and `Indic_Conjunct_Break` above it. `Other`, no pictograph and
# `InCB=None` is zero, which is what a codepoint the table does not mention
# means. `graphemeClasses` in the generated module is these same numbers, so
# `Unicode.Grapheme` reads the layout rather than repeating it.
GCB = {
    "Other": 0,
    "Control": 1,
    "CR": 2,
    "LF": 3,
    "Extend": 4,
    "ZWJ": 5,
    "Regional_Indicator": 6,
    "Prepend": 7,
    "SpacingMark": 8,
    "L": 9,
    "V": 10,
    "T": 11,
    "LV": 12,
    "LVT": 13,
}
GCB_MASK = 15
PICTOGRAPHIC = 16
INCB = {"None": 0, "Consonant": 32, "Extend": 64, "Linker": 96}
INCB_MASK = 96


def pins() -> tuple[str, dict[str, Path]]:
    """The pinned version and its files, verified. One version per run: a
    generator that could read two would produce a table from neither."""
    version = None
    files = {}
    for line in PINS.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        v, name, want = line.split("\t")
        if version is None:
            version = v
        elif v != version:
            raise SystemExit(f"{PINS} pins two versions: {version} and {v}")
        path = UCD / v / name
        if not path.exists():
            raise SystemExit(f"{path} is missing; run ./scripts/ucd.sh")
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        if got != want:
            raise SystemExit(f"{path} is not the pinned file; run ./scripts/ucd.sh")
        files[name] = path
    if version is None:
        raise SystemExit(f"{PINS} pins nothing")
    return version, files


def unicode_data(path: Path) -> tuple[list[tuple[int, int, str]], dict[int, list[int]], dict[int, list[int]]]:
    """`UnicodeData.txt` as (category runs, simple uppercase, simple lowercase).

    A block of codepoints with one category is written as two lines whose names
    end in `, First>` and `, Last>` rather than as one line each — that is how a
    2.2 MB file covers 1.1 million codepoints — and only that form is a range
    here; every other line is a range of one.
    """
    runs: list[tuple[int, int, str]] = []
    upper: dict[int, list[int]] = {}
    lower: dict[int, list[int]] = {}
    lines = path.read_text().splitlines()
    i = 0
    while i < len(lines):
        f = lines[i].split(";")
        cp = int(f[0], 16)
        if f[1].endswith(", First>"):
            last = int(lines[i + 1].split(";")[0], 16)
            runs.append((cp, last, f[2]))
            i += 2
            continue
        runs.append((cp, cp, f[2]))
        if f[12]:
            upper[cp] = [int(x, 16) for x in f[12].split()]
        if f[13]:
            lower[cp] = [int(x, 16) for x in f[13].split()]
        i += 1
    return runs, upper, lower


def special_casing(path: Path) -> tuple[dict[int, list[int]], dict[int, list[int]]]:
    """The *unconditional* entries of `SpecialCasing.txt`, as (upper, lower).

    The format is `code; lower; title; upper; (condition;) # name`. A fifth
    field is a condition — a locale (`tr`, `az`, `lt`) or a context
    (`Final_Sigma`, `More_Above`) — and U2 takes none of them.
    """
    upper: dict[int, list[int]] = {}
    lower: dict[int, list[int]] = {}
    for line in path.read_text().splitlines():
        line = line.split("#")[0].strip().rstrip(";")
        if not line:
            continue
        fields = [x.strip() for x in line.split(";")]
        if len(fields) >= 5 and fields[4]:
            continue
        cp = int(fields[0], 16)
        lower[cp] = [int(x, 16) for x in fields[1].split()]
        upper[cp] = [int(x, 16) for x in fields[3].split()]
    return upper, lower


def mapping(simple: dict[int, list[int]], special: dict[int, list[int]]) -> dict[int, list[int]]:
    """One mapping: the simple one, overridden by the unconditional special one,
    with the codepoints that map to themselves dropped."""
    merged = dict(simple)
    merged.update(special)
    return {k: v for k, v in merged.items() if v != [k]}


def runs_and_multi(m: dict[int, list[int]]) -> tuple[list[tuple[int, int, int]], list[tuple[int, str]]]:
    """Split a mapping into delta runs and multi-codepoint entries.

    A run is a maximal block of *consecutive* codepoints that each map to one
    codepoint at the same distance, so a codepoint inside a run is always in the
    mapping and the two tables never overlap: an entry that maps to more than
    one codepoint breaks the run it would have been in.
    """
    runs: list[tuple[int, int, int]] = []
    multi: list[tuple[int, str]] = []
    for cp in sorted(m):
        to = m[cp]
        if len(to) != 1:
            multi.append((cp, "".join(chr(c) for c in to)))
            continue
        delta = to[0] - cp
        if runs and runs[-1][1] + 1 == cp and runs[-1][2] == delta:
            runs[-1] = (runs[-1][0], cp, delta)
        else:
            runs.append((cp, cp, delta))
    return runs, multi


def non_printable(runs: list[tuple[int, int, str]]) -> list[tuple[int, int]]:
    """R5's non-printable codepoints as ranges, `Cn` included by construction."""
    printable = bytearray(MAX_CODEPOINT + 1)
    for lo, hi, cat in runs:
        if cat not in NON_PRINTABLE:
            printable[lo : hi + 1] = b"\x01" * (hi - lo + 1)
    printable[0x20] = 1  # U2: every `Zs` but the space itself
    out: list[tuple[int, int]] = []
    cp = 0
    while cp <= MAX_CODEPOINT:
        if printable[cp]:
            cp += 1
            continue
        start = cp
        while cp <= MAX_CODEPOINT and not printable[cp]:
            cp += 1
        out.append((start, cp - 1))
    return out


def ascii_words(ranges: list[tuple[int, int]]) -> list[int]:
    """Codepoints 0..127 of a range table, as four 32-bit words.

    The ASCII block is where nearly every character of nearly every string
    lives, so the lookups read it out of four integers instead of searching the
    ranges — no `Array.get`, and therefore no `Maybe`, per character
    (`docs/m1b-str.md` §T16.2). The words are generated from the same ranges the
    search reads, so the fast path cannot drift away from the slow one.

    Signed, because `Int` is 32 bits (D2) and a word with its top bit set — the
    C0 controls, in the non-printable table — is a negative number there.
    """
    words = [0, 0, 0, 0]
    for lo, hi in ranges:
        for cp in range(lo, min(hi, 127) + 1):
            words[cp // 32] |= 1 << (cp % 32)
    return [w - (1 << 32) if w >> 31 else w for w in words]


def ascii_run(runs, multi, what: str) -> tuple[int, int, int]:
    """The one case-mapping run that covers ASCII, as `(lo, hi, delta)`.

    ASCII's mappings are `a`-`z` one way and `A`-`Z` the other, which is a single
    run at each of the two directions and nothing else below 128 — so the lookups
    can answer ASCII without touching the 688-entry search
    (`docs/m1b-str.md` §T17.2). That is a fact about the database rather than
    about this code, so it is checked here instead of assumed: if a future
    version gives some other ASCII codepoint a mapping, this raises rather than
    generating a table that quietly answers the old thing.
    """
    below = [r for r in runs if r[0] < 128]
    if len(below) != 1 or below[0][1] >= 128:
        raise SystemExit(f"{what}: ASCII is no longer one run: {below}")
    if any(cp < 128 for cp, _ in multi):
        raise SystemExit(f"{what}: an ASCII codepoint now maps to more than one")
    return below[0]


def prop_list_ranges(path: Path, prop: str) -> list[tuple[int, int]]:
    """One binary property out of `PropList.txt` or `DerivedCoreProperties.txt`,
    as the ranges the file already has."""
    out: list[tuple[int, int]] = []
    for line in path.read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        # DerivedCoreProperties.txt has a third field on its InCB lines
        codes, name = [x.strip() for x in line.split(";")][:2]
        if name != prop:
            continue
        lo, _, hi = codes.partition("..")
        out.append((int(lo, 16), int(hi or lo, 16)))
    return sorted(out)


def two_field_ranges(path: Path) -> list[tuple[int, int, str]]:
    """A `codes ; value` UCD file, as ranges with the value they carry.

    `GraphemeBreakProperty.txt`'s shape, and `emoji-data.txt`'s — the latter
    writes `; Extended_Pictographic# E0.6` with no space before the comment,
    which is why the comment is cut before the fields are split rather than
    after.
    """
    out: list[tuple[int, int, str]] = []
    for line in path.read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        codes, value = [x.strip() for x in line.split(";")]
        lo, _, hi = codes.partition("..")
        out.append((int(lo, 16), int(hi or lo, 16), value))
    return out


def incb_ranges(path: Path) -> list[tuple[int, int, str]]:
    """`Indic_Conjunct_Break` out of `DerivedCoreProperties.txt`.

    Three fields rather than two — `094D ; InCB; Linker` — and the file holds
    every derived property, so this is the one place a property is selected by
    name out of a file that is mostly something else.
    """
    out: list[tuple[int, int, str]] = []
    for line in path.read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        fields = [x.strip() for x in line.split(";")]
        if len(fields) != 3 or fields[1] != "InCB":
            continue
        lo, _, hi = fields[0].partition("..")
        out.append((int(lo, 16), int(hi or lo, 16), fields[2]))
    return out


def without_hangul(
    table: list[tuple[int, int, int]], block: tuple[int, int, int]
) -> list[tuple[int, int, int]]:
    """The table without the syllables `hangul_syllables` has just proved are
    arithmetic. Half the entries, and the lookup answers them first."""
    lo, hi, _ = block
    return [r for r in table if not (lo <= r[0] and r[1] <= hi)]


def grapheme_classes(
    gcb: list[tuple[int, int, str]],
    pict: list[tuple[int, int, str]],
    incb: list[tuple[int, int, str]],
) -> list[tuple[int, int, int]]:
    """The three grapheme properties as one table of ranges.

    UAX #29 asks three questions of every character — its
    `Grapheme_Cluster_Break` class, whether it is `Extended_Pictographic` (GB11)
    and its `Indic_Conjunct_Break` value (GB9c) — and a segmenter asks all three
    of nearly every character it walks. Three tables would be three binary
    searches; one table with the three answers packed into its value is one.

    The packing is `GCB | pictographic | InCB`, and `GRAPHEME_CLASSES` is the
    only place it is written down: the Gren side reads the same numbers out of
    `Unicode.Tables.graphemeClasses` rather than spelling them again.
    """
    packed = bytearray(MAX_CODEPOINT + 1)
    for lo, hi, name in gcb:
        value = GCB[name]
        for cp in range(lo, hi + 1):
            packed[cp] |= value
    for lo, hi, name in pict:
        if name != "Extended_Pictographic":
            continue
        for cp in range(lo, hi + 1):
            packed[cp] |= PICTOGRAPHIC
    for lo, hi, name in incb:
        value = INCB[name]
        for cp in range(lo, hi + 1):
            packed[cp] |= value

    out: list[tuple[int, int, int]] = []
    cp = 0
    while cp <= MAX_CODEPOINT:
        value = packed[cp]
        if value == 0:
            cp += 1
            continue
        start = cp
        while cp <= MAX_CODEPOINT and packed[cp] == value:
            cp += 1
        out.append((start, cp - 1, value))
    return out


def hangul_syllables(table: list[tuple[int, int, int]]) -> tuple[int, int, int]:
    """The Hangul syllable block, as `(lo, hi, step)` — and the check that makes
    it safe to compute rather than to store.

    Half of `GraphemeBreakProperty.txt`'s ranges are one Hangul syllable each:
    11,172 codepoints written as 798 entries, `LV` where the syllable has no
    final consonant and `LVT` where it has one. That is not a property anyone
    looked up character by character — it is arithmetic, defined in Unicode's
    §3.12 as `LV` exactly when the codepoint is a multiple of 28 above the
    block's base — and the file spells it out because a `codes ; value` file has
    no way to say a rule.

    So `Unicode.Lookup` computes it, the generator drops those ranges, and what
    stands between the two is this: the block is derived from the table (its
    bounds and its step are read off, not written down) and then every codepoint
    in it is checked against the rule, and no `LV` or `LVT` may exist outside it.
    A version that reshaped the block raises here (§T19.4, D162).
    """
    lv = GCB["LV"]
    lvt = GCB["LVT"]
    block = [r for r in table if r[2] in (lv, lvt)]
    lo = block[0][0]
    hi = block[-1][1]
    step = next(r[0] for r in block[1:] if r[2] == lv) - lo
    for cp in range(lo, hi + 1):
        want = lv if (cp - lo) % step == 0 else lvt
        got = next((r[2] for r in block if r[0] <= cp <= r[1]), None)
        if got != want:
            raise SystemExit(
                f"hangul: U+{cp:04X} is {got}, not {want}; the block is no longer "
                f"{step} syllables to an LV"
            )
    for r in table:
        if r[2] in (lv, lvt) and not (lo <= r[0] and r[1] <= hi):
            raise SystemExit(f"hangul: LV or LVT outside the block at U+{r[0]:04X}")
    return lo, hi, step


def grapheme_ascii(table: list[tuple[int, int, int]]) -> list[tuple[int, int]]:
    """The ASCII codepoints whose grapheme class is `Control`, as ranges.

    ASCII is three classes and a default: `CR` at U+000D, `LF` at U+000A,
    `Control` for the other C0 controls and U+007F, and `Other` for every
    printable character — no ASCII codepoint is `Extended_Pictographic` (the
    lowest is U+00A9) and none has an `InCB` value. `Unicode.Lookup` answers
    ASCII from that shape without searching, so this checks it rather than
    assuming it: a version that gave some ASCII codepoint another class would
    raise here instead of generating a table that quietly answers the old thing.
    """
    control: list[tuple[int, int]] = []
    for lo, hi, value in table:
        if lo > 127:
            break
        for cp in range(lo, min(hi, 127) + 1):
            if cp == 0x0D and value == GCB["CR"]:
                continue
            if cp == 0x0A and value == GCB["LF"]:
                continue
            if value != GCB["Control"]:
                raise SystemExit(
                    f"grapheme: U+{cp:04X} is no longer Other, Control, CR or LF: {value}"
                )
            if control and control[-1][1] + 1 == cp:
                control[-1] = (control[-1][0], cp)
            else:
                control.append((cp, cp))
    return control


# --- rendering ---------------------------------------------------------------


def literal(name: str, kind: str, values: list[str], doc: str) -> str:
    """One binding, in the layout `gren format` produces: leading commas, four
    spaces, one entry per line."""
    rows = "\n    , ".join(values)
    # geng fmt keeps a one-item array on one line
    body = f"[ {rows} ]" if len(values) == 1 else f"[ {rows}\n    ]"
    return f"""{{-| {doc}
-}}
{name} : Array {kind}
{name} =
    {body}
"""


def words_literal(name: str, words: list[int], what: str) -> str:
    """The ASCII bitmap as a record of four fields rather than a four-element
    array: a field is a property read and `Array.get` is a `Maybe`, and this is
    read once per character of every string that is trimmed or inspected."""
    w0, w1, w2, w3 = words
    return f"""{{-| Codepoints 0 to 127 of {what}, as four 32-bit words —
`w0` holds 0 to 31 with codepoint 0 in the low bit, `w1` holds 32 to 63, and so
on.
-}}
{name} : {{ w0 : Int, w1 : Int, w2 : Int, w3 : Int }}
{name} =
    {{ w0 = {w0}
    , w1 = {w1}
    , w2 = {w2}
    , w3 = {w3}
    }}
"""


def run_literal(name: str, run: tuple[int, int, int], what: str) -> str:
    """The ASCII case-mapping run as a record, for the same reason the bitmaps
    are one: a field is a property read and `Array.get` is a `Maybe`."""
    lo, hi, delta = run
    return f"""{{-| The one run of the {what} mapping that covers ASCII: `lo` to `hi`
inclusive, each mapping to itself plus `delta`. Nothing else below 128 maps at
all, which `scripts/unicode-tables.py` checks rather than assumes.
-}}
{name} : {{ lo : Int, hi : Int, delta : Int }}
{name} =
    {{ lo = {lo}
    , hi = {hi}
    , delta = {delta}
    }}
"""


def grapheme_case(path: Path) -> tuple[str, str]:
    """`corpus/accept/graphemes` out of `GraphemeBreakTest.txt`.

    The file is the specification in a form a harness can read — published by
    the body that defines UAX #29, one line per case, with `÷` at every break
    and `×` at every non-break — so the corpus case is generated from it rather
    than authored beside it, and both halves come from the same read: the source
    holds each line's codepoints as a string literal, and `expected.txt` holds
    the clusters the `÷` marks say those codepoints make.

    That is not the D68 exception a reject case's error text is. D68 forbids
    *capturing* an expectation from a run; nothing here runs, and what the
    expectation is derived from is the specification itself.
    """
    rows: list[tuple[list[int], list[list[int]]]] = []
    for line in path.read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        clusters: list[list[int]] = []
        codes: list[int] = []
        for token in line.split():
            if token == "\u00f7":  # ÷, a break: the cluster so far is finished
                if clusters and not clusters[-1]:
                    clusters.pop()
                clusters.append([])
            elif token == "\u00d7":  # ×, no break: the cluster continues
                continue
            else:
                cp = int(token, 16)
                codes.append(cp)
                clusters[-1].append(cp)
        clusters = [c for c in clusters if c]
        rows.append((codes, clusters))

    def hexes(codes: list[int]) -> str:
        return " ".join(f"{c:04X}" for c in codes)

    literals = "\n    , ".join(
        't "' + "".join(f"\\u{{{c:04X}}}" for c in codes) + '"' for codes, _ in rows
    )
    expected = "".join(
        f"{hexes(codes)} = {' / '.join(hexes(c) for c in clusters)}\n" for codes, clusters in rows
    )
    source = f"""module Case exposing (results)

{{-| `GraphemeBreakTest.txt` for the pinned Unicode version, in full and
verbatim: {len(rows)} lines, each a sequence of codepoints the file marks with a
`÷` at every grapheme cluster boundary and a `×` everywhere the cluster
continues.

**Generated by `scripts/unicode-tables.py` in the `geng-lang` repository — do
not edit.** `docs/unicode.md` U2 and U6, `docs/m1b-str.md` §T19. The file is the
one published conformance suite this work has, which is why this case is
generated from it and not written: what `expected.txt` holds is where the file
puts its `÷`, one row per line, and nothing here was captured from a run.

Each row reports the codepoints of the input and the codepoints of every cluster
`String.graphemes` finds in it, separated by ` / `. Codepoints rather than
characters because most of these are invisible — a combining mark, a zero-width
joiner, a regional indicator — and because a terminal that renders them would be
reading the answer rather than showing it.
-}}
results : Array {{ name : String, value : String }}
results =
    [ {literals}
    ]


{{-| One line of the file: what went in, and what came out.
-}}
t : String -> {{ name : String, value : String }}
t input =
    {{ name = hex input
    , value =
        String.graphemes input
            |> Array.map hex
            |> String.join " / "
    }}


{{-| A string as its codepoints, four hex digits each and more where a codepoint
needs more — `GraphemeBreakTest.txt`'s own spelling.
-}}
hex : String -> String
hex string =
    String.toArray string
        |> Array.map (\\c -> String.padLeft 4 '0' (base16 (Char.toCode c)))
        |> String.join " "


base16 : Int -> String
base16 n =
    if n < 16 then
        digit n

    else
        base16 (n // 16) ++ digit (Basics.modBy 16 n)


{{-| One hex digit, by slicing rather than by `Char.fromCode`: C8 makes that a
`Maybe` and a case that has to answer one has invented an error path of its own.
-}}
digit : Int -> String
digit n =
    String.slice n (n + 1) "0123456789ABCDEF"
"""
    return source, expected


def hangul_literal(block: tuple[int, int, int]) -> str:
    lo, hi, step = block
    return f"""{{-| The Hangul syllable block: `lo` to `hi` inclusive, every `step`-th
codepoint from `lo` an `LV` and every other one an `LVT`.

11,172 codepoints that `GraphemeBreakProperty.txt` writes out one syllable at a
time and Unicode §3.12 defines as arithmetic. `Unicode.Lookup` computes them
and `graphemeRanges` does not hold them, which is half the table's entries
(D162, `docs/m1b-str.md` §T19.4); `scripts/unicode-tables.py` checks every
codepoint of the block against the rule rather than assuming it.
-}}
graphemeHangul : {{ lo : Int, hi : Int, step : Int }}
graphemeHangul =
    {{ lo = {lo}
    , hi = {hi}
    , step = {step}
    }}
"""


def classes_literal() -> str:
    """`graphemeClasses`, the one description of what a value in
    `graphemeRanges` means. A record rather than eighteen bindings because it is
    one fact, and a record of constants costs a program a property read."""
    return f"""{{-| What a value in `graphemeRanges` means.

The `Grapheme_Cluster_Break` class is the low four bits, `pictographic` is the
fifth, and the `Indic_Conjunct_Break` value is above it — so one search answers
the three questions UAX #29 asks of every character, and a codepoint the table
does not mention is `other`, not pictographic, `InCB=None`, which is zero.

`gcbMask` and `incbMask` select the two fields; the `incb*` values are already
shifted, so `Bitwise.and class incbMask == incbLinker` is the whole test.
-}}
graphemeClasses :
    {{ other : Int
    , control : Int
    , cr : Int
    , lf : Int
    , extend : Int
    , zwj : Int
    , regionalIndicator : Int
    , prepend : Int
    , spacingMark : Int
    , hangulL : Int
    , hangulV : Int
    , hangulT : Int
    , hangulLv : Int
    , hangulLvt : Int
    , pictographic : Int
    , incbConsonant : Int
    , incbExtend : Int
    , incbLinker : Int
    , gcbMask : Int
    , incbMask : Int
    }}
graphemeClasses =
    {{ other = {GCB["Other"]}
    , control = {GCB["Control"]}
    , cr = {GCB["CR"]}
    , lf = {GCB["LF"]}
    , extend = {GCB["Extend"]}
    , zwj = {GCB["ZWJ"]}
    , regionalIndicator = {GCB["Regional_Indicator"]}
    , prepend = {GCB["Prepend"]}
    , spacingMark = {GCB["SpacingMark"]}
    , hangulL = {GCB["L"]}
    , hangulV = {GCB["V"]}
    , hangulT = {GCB["T"]}
    , hangulLv = {GCB["LV"]}
    , hangulLvt = {GCB["LVT"]}
    , pictographic = {PICTOGRAPHIC}
    , incbConsonant = {INCB["Consonant"]}
    , incbExtend = {INCB["Extend"]}
    , incbLinker = {INCB["Linker"]}
    , gcbMask = {GCB_MASK}
    , incbMask = {INCB_MASK}
    }}
"""


def gren_chars(s: str) -> str:
    """An `Array Char` literal, escaped to ASCII so the generated source is
    readable in a terminal that is not sure what encoding it has.

    Characters rather than a `String`, and that is not cosmetic: `String`
    imports `Unicode.Lookup`, so anything the tables mention `String` in would
    be an import cycle.
    """
    return "[ " + ", ".join(f"'\\u{{{ord(c):04X}}}'" for c in s) + " ]"


def word_ranges(runs: list[tuple[int, int, str]]) -> list[tuple[int, int]]:
    """Every codepoint of a general category `L*` or `N*`, as `(lo, hi)` above
    ASCII, adjacent ranges merged.

    `Unicode.Lookup.isLetterOrNumber` answers below 128 with `Char.isAlphaNum`,
    so the ASCII part is checked rather than trusted, as `letter_ranges` does.
    """
    out: list[tuple[int, int]] = []
    for lo, hi, cat in runs:
        if cat[0] not in "LN":
            continue
        if out and out[-1][1] + 1 == lo:
            out[-1] = (out[-1][0], hi)
        else:
            out.append((lo, hi))
    ascii = [(lo, min(hi, 127)) for lo, hi in out if lo < 128]
    if ascii != [(0x30, 0x39), (0x41, 0x5A), (0x61, 0x7A)]:
        raise SystemExit(f"the ASCII letters and digits are not 0-9, A-Z and a-z: {ascii}")
    above = [(max(lo, 128), hi) for lo, hi in out if hi >= 128]
    return above


def tables_module(version: str, ws, upper_runs, upper_multi, lower_runs, lower_multi, np, gr, hangul, word) -> str:
    def flat2(rs):
        return [str(x) for r in rs for x in r]

    def flat3(rs):
        return [str(x) for r in rs for x in r]

    return f"""module Unicode.Tables exposing
    ( graphemeClasses
    , graphemeControlAscii
    , graphemeHangul
    , graphemeRanges
    , lowerAscii
    , lowerMultiFrom
    , lowerMultiTo
    , lowerRuns
    , nonPrintableAscii
    , nonPrintableRanges
    , upperAscii
    , upperMultiFrom
    , upperMultiTo
    , upperRuns
    , whitespaceAscii
    , whitespaceRanges
    , wordRanges
    )

{{-| The Unicode {version} property tables `core` answers from.

They are generated from the Unicode Character Database, Copyright © Unicode,
Inc., under the Unicode License v3, which `core`'s `LICENSE` holds.

**Generated by `scripts/unicode-tables.py` in the `geng-lang` repository — do
not edit.** `docs/unicode.md` U2 is the rule these exist to keep — every
Unicode-dependent operation in `core` is answered from a pinned version rather
than from the host — and `docs/m1b-str.md` §T16 is where they were built.

Every table is a sorted array of ranges, stored flat, and every lookup in
`Unicode.Lookup` is a binary search over one of them.

  - `whitespaceRanges` and `nonPrintableRanges` are `[lo, hi, ...]`.
  - `whitespaceAscii` and `nonPrintableAscii` are the first 128 codepoints of
    those two, as a record of four 32-bit words — the same answer, reachable
    without a search and without allocating (§T16.2).
  - `upperRuns` and `lowerRuns` are `[lo, hi, delta, ...]`: every codepoint
    from `lo` to `hi` maps to itself plus `delta`. `upperAscii` and `lowerAscii`
    are the single run of each that covers ASCII, lifted out so that a letter
    does not pay for a search of the other 687 (§T17.2).
  - `upperMultiFrom` and `upperMultiTo` are the mappings that produce more than
    one codepoint, which no delta can express — `ß` to `SS` and its kind. They
    are `Array Char` and not `String` because `String` imports the lookups that
    read these tables, and a `String` here would close that circle.
  - `graphemeRanges` is `[lo, hi, class, ...]`, where a class packs the three
    properties UAX #29 asks about — see `graphemeClasses`, which is what the
    packing means. `graphemeControlAscii` is the ASCII half of it, which is
    three classes and a default, and `graphemeHangul` is the syllable block,
    which is arithmetic rather than a table (D162).
  - `wordRanges` is `[lo, hi, ...]` over the letters and numbers above ASCII,
    general categories `L*` and `N*`, which is where `String.Parser.keyword`
    says a word goes on.

@docs whitespaceRanges, whitespaceAscii
@docs upperRuns, upperAscii, upperMultiFrom, upperMultiTo
@docs lowerRuns, lowerAscii, lowerMultiFrom, lowerMultiTo
@docs nonPrintableRanges, nonPrintableAscii
@docs graphemeRanges, graphemeClasses, graphemeControlAscii, graphemeHangul
@docs wordRanges

-}}

import Array exposing (Array)
import Basics exposing (Int)
import Char exposing (Char)


{literal("whitespaceRanges", "Int", flat2(ws), f"The `White_Space` property: {len(ws)} ranges, {sum(h - l + 1 for l, h in ws)} codepoints.")}

{words_literal("whitespaceAscii", ascii_words(ws), "the `White_Space` property")}

{literal("upperRuns", "Int", flat3(upper_runs), f"Uppercase mapping, {len(upper_runs)} runs of one codepoint to one.")}

{run_literal("upperAscii", ascii_run(upper_runs, upper_multi, "upper"), "uppercase")}

{literal("upperMultiFrom", "Int", [str(c) for c, _ in upper_multi], f"The {len(upper_multi)} codepoints whose uppercase is more than one codepoint.")}

{literal("upperMultiTo", "(Array Char)", [gren_chars(s) for _, s in upper_multi], "What each of them uppercases to, in the same order.")}

{literal("lowerRuns", "Int", flat3(lower_runs), f"Lowercase mapping, {len(lower_runs)} runs of one codepoint to one.")}

{run_literal("lowerAscii", ascii_run(lower_runs, lower_multi, "lower"), "lowercase")}

{literal("lowerMultiFrom", "Int", [str(c) for c, _ in lower_multi], f"The {len(lower_multi)} codepoints whose lowercase is more than one codepoint.")}

{literal("lowerMultiTo", "(Array Char)", [gren_chars(s) for _, s in lower_multi], "What each of them lowercases to, in the same order.")}

{literal("nonPrintableRanges", "Int", flat2(np), f"R5's non-printable codepoints: {len(np)} ranges covering {sum(h - l + 1 for l, h in np)} codepoints, most of them unassigned.")}

{words_literal("nonPrintableAscii", ascii_words(np), "R5's non-printable set")}

{literal("graphemeRanges", "Int", [str(x) for r in gr for x in r], f"UAX #29's three properties over the {len(gr)} ranges that carry any of them: `Grapheme_Cluster_Break`, `Extended_Pictographic` and `Indic_Conjunct_Break`, packed one value to a range.")}

{classes_literal()}

{words_literal("graphemeControlAscii", ascii_words(grapheme_ascii(gr)), "the grapheme class `Control`")}

{hangul_literal(hangul)}

{literal("wordRanges", "Int", flat2(word), f"General categories `L*` and `N*` above ASCII: {len(word)} ranges, {sum(h - l + 1 for l, h in word)} codepoints.")}"""


LETTER_CLASSES = {"Lu": 1, "Lt": 1, "Ll": 2, "Lm": 3, "Lo": 3}


def letter_ranges(runs: list[tuple[int, int, str]]) -> list[tuple[int, int, int]]:
    """Every letter as `(lo, hi, class)`, adjacent codepoints of one class merged.

    The ASCII letters are checked rather than trusted: `Compiler.Parse.Variable`
    answers codepoints below 128 without searching, as `A`-`Z` upper and `a`-`z`
    lower and nothing else a letter, and a database in which that stopped being
    true would make the fast path wrong without making anything fail.
    """
    out: list[tuple[int, int, int]] = []
    for lo, hi, cat in runs:
        k = LETTER_CLASSES.get(cat)
        if k is None:
            continue
        if out and out[-1][1] + 1 == lo and out[-1][2] == k:
            out[-1] = (out[-1][0], hi, k)
        else:
            out.append((lo, hi, k))
    ascii = [(lo, min(hi, 127), k) for lo, hi, k in out if lo < 128]
    if ascii != [(0x41, 0x5A, 1), (0x61, 0x7A, 2)]:
        raise SystemExit(f"the ASCII letters are not A-Z and a-z: {ascii}")
    return [r for r in out if r[0] >= 128]


def letters_module(version: str, letters: list[tuple[int, int, int]], name: str = "Compiler.Parse.Letters") -> str:
    count = {k: sum(hi - lo + 1 for lo, hi, c in letters if c == k) for k in (1, 2, 3)}
    return f"""module {name} exposing (lower, other, ranges, upper)

{{-| The non-ASCII letters a Geng identifier may use, from Unicode {version}.

**Generated by `scripts/unicode-tables.py` in the `geng-lang` repository — do
not edit.** The version is `core`'s pin (`docs/unicode.md` U3), so this parser
and `core` answer from one database rather than from whichever one the host
shipped.

The rule is the Haskell frontend's: a name starts with `upper` or `lower` as its
case requires, and continues with any of the three. `docs/m1b-str.md` §T23.

@docs ranges, upper, lower, other

-}}

import Array exposing (Array)


{{-| A letter that may start an upper-case name: general category `Lu` or
`Lt`, {count[1]} codepoints above ASCII.
-}}
upper : Int
upper =
    1


{{-| A letter that may start a lower-case name: general category `Ll`,
{count[2]} codepoints above ASCII.
-}}
lower : Int
lower =
    2


{{-| A letter that may only continue a name: general category `Lm` or `Lo`,
{count[3]} codepoints.
-}}
other : Int
other =
    3


{literal("ranges", "Int", [str(x) for r in letters for x in r], f"Every letter above ASCII as `[lo, hi, class, ...]`, {len(letters)} ranges sorted by `lo`; a codepoint no range holds is not a letter.")}"""


def haskell_letters_module(version: str, letters: list[tuple[int, int, int]]) -> str:
    # Ormolu's layout, one element to a line, so `devbox run format` leaves
    # the generated file alone.
    rows = ",\n      ".join(str(x) for r in letters for x in r)
    return f"""-- | The non-ASCII letters a Gren identifier may use, from Unicode {version}.
--
-- __Generated by @scripts/unicode-tables.py@ in the @geng-lang@ repository — do
-- not edit.__ It is the table @compiler@'s @Compiler.Parse.Letters@
-- holds, so both frontends answer from @core@'s pinned version rather than one
-- of them from GHC's @Data.Char@ (@docs/m1b-str.md@ §T23).
module Parse.Letters
  ( letterClass,
    upper,
    lower,
    other,
  )
where

import Data.Vector.Unboxed qualified as U

-- | May start an upper-case name: @Lu@ or @Lt@.
upper :: Int
upper = 1

-- | May start a lower-case name: @Ll@.
lower :: Int
lower = 2

-- | May only continue a name: @Lm@ or @Lo@.
other :: Int
other = 3

-- | The class of a codepoint above ASCII, or @0@ if it is not a letter.
letterClass :: Char -> Int
letterClass c = search 0 (U.length ranges `div` 3 - 1)
  where
    code = fromEnum c
    search low high
      | low > high = 0
      | code < U.unsafeIndex ranges (mid * 3) = search low (mid - 1)
      | code > U.unsafeIndex ranges (mid * 3 + 1) = search (mid + 1) high
      | otherwise = U.unsafeIndex ranges (mid * 3 + 2)
      where
        mid = low + (high - low) `div` 2

-- | @[lo, hi, class, ...]@, {len(letters)} ranges sorted by @lo@.
ranges :: U.Vector Int
ranges =
  U.fromList
    [ {rows}
    ]
"""



# WIDTH (`docs/m4-unicode.md` UN3, UN4, Dgmk110)


def width_tables(
    cat_runs: list[tuple[int, int, str]],
    eaw: list[tuple[int, int, str]],
    ignorable: list[tuple[int, int]],
    gcb: list[tuple[int, int, str]],
    emoji: list[tuple[int, int, str]],
    variation: Path,
) -> tuple[list[tuple[int, int, int]], list[tuple[int, int]], list[tuple[int, int]]]:
    """How many terminal cells each codepoint takes, by uucode 0.2.0's `Wcwidth`
    rules, which are Ghostty's and so puritty's (`m4-unicode.md` UN3): the runs
    of width 0 or 2, the ranges that have a width alone and none inside a
    cluster, and the emoji variation bases VS15 and VS16 may follow.

    The rules, written once here:

    1. Standalone: `Cc`, `Cs`, `Zl`, `Zp` are 0; U+00AD is 1;
       `Default_Ignorable_Code_Point` is 0; U+2E3A is 2 and U+2E3B 3;
       `East_Asian_Width` `W` or `F` is 2; `Regional_Indicator` is 2; anything
       else is 1. U+20E3 is 2 alone.
    2. Zero in a cluster: standalone 0, or `Emoji_Modifier`, `Mn`, `Me`, or
       `Grapheme_Cluster_Break` `V`, `T` or `Prepend`.
    3. Width: 0 if zero in a cluster and neither `Emoji_Modifier` nor
       `Prepend`; otherwise the standalone width, at most 2.
    """
    size = MAX_CODEPOINT + 1
    cat = ["Cn"] * size
    for lo, hi, c in cat_runs:
        for cp in range(lo, hi + 1):
            cat[cp] = c
    wide = bytearray(size)
    for lo, hi, v in eaw:
        if v in ("W", "F"):
            for cp in range(lo, hi + 1):
                wide[cp] = 1
    ignore = bytearray(size)
    for lo, hi in ignorable:
        for cp in range(lo, hi + 1):
            ignore[cp] = 1
    klass = [""] * size
    for lo, hi, v in gcb:
        for cp in range(lo, hi + 1):
            klass[cp] = v
    modifier = bytearray(size)
    for lo, hi, v in emoji:
        if v == "Emoji_Modifier":
            for cp in range(lo, hi + 1):
                modifier[cp] = 1

    def standalone(cp: int) -> int:
        if cat[cp] in ("Cc", "Cs", "Zl", "Zp"):
            return 0
        if cp == 0x00AD:
            return 1
        if ignore[cp]:
            return 0
        if cp == 0x2E3A:
            return 2
        if cp == 0x2E3B:
            return 3
        if wide[cp] or klass[cp] == "Regional_Indicator":
            return 2
        return 1

    widths = bytearray(size)
    cluster_zero = bytearray(size)
    for cp in range(size):
        alone = 2 if cp == 0x20E3 else standalone(cp)
        zero = (
            standalone(cp) == 0
            or modifier[cp]
            or cat[cp] in ("Mn", "Me")
            or klass[cp] in ("V", "T", "Prepend")
        )
        if zero and not modifier[cp] and klass[cp] != "Prepend":
            widths[cp] = 0
        else:
            widths[cp] = min(2, alone)
            cluster_zero[cp] = 1 if zero else 0

    # `Unicode.Width` answers ASCII without the table, so the table must agree
    # with what it answers there: the C0 controls and DEL take no cell, and every
    # printable character one.
    for cp in range(0x80):
        want = 0 if cp < 0x20 or cp == 0x7F else 1
        if widths[cp] != want:
            raise SystemExit(f"width of U+{cp:04X} is {widths[cp]}, and Unicode.Width answers {want}")
        if cluster_zero[cp]:
            raise SystemExit(f"U+{cp:04X} is zero in a cluster and not alone; Unicode.Width does not ask")

    runs: list[tuple[int, int, int]] = []
    for cp in range(0x80, size):
        w = widths[cp]
        if w == 1:
            continue
        if runs and runs[-1][1] == cp - 1 and runs[-1][2] == w:
            runs[-1] = (runs[-1][0], cp, w)
        else:
            runs.append((cp, cp, w))
    zero_ranges = ranges_of([cp for cp in range(size) if cluster_zero[cp]])

    bases = set()
    for line in variation.read_text().splitlines():
        line = line.split("#")[0].strip()
        if line:
            seq = line.split(";")[0].split()
            if len(seq) != 2 or seq[1] not in ("FE0E", "FE0F"):
                raise SystemExit(f"{variation}: a sequence that is not a base and a selector: {line}")
            bases.add(int(seq[0], 16))
    return runs, zero_ranges, ranges_of(sorted(bases))


def ranges_of(codes: list[int]) -> list[tuple[int, int]]:
    """Sorted codepoints as the ranges they make."""
    out: list[tuple[int, int]] = []
    for cp in codes:
        if out and out[-1][1] == cp - 1:
            out[-1] = (out[-1][0], cp)
        else:
            out.append((cp, cp))
    return out


def width_module(version: str, runs, cluster_zero, bases) -> str:
    run_values = [v for lo, hi, w in runs for v in (f"0x{lo:04X}", f"0x{hi:04X}", str(w))]
    zero_values = [v for lo, hi in cluster_zero for v in (f"0x{lo:04X}", f"0x{hi:04X}")]
    base_values = [v for lo, hi in bases for v in (f"0x{lo:04X}", f"0x{hi:04X}")]
    return f"""module Unicode.Width.Table exposing (clusterZeroRanges, variationBaseRanges, widthRuns)

{{-| Generated by `scripts/unicode-tables.py` from the Unicode Character Database
{version}: do not edit. `docs/m4-unicode.md` UN3 and UN4 say what the three
tables are, and the generator's `width_tables` is the rule that made them.

Ranges are flat, `[lo, hi, lo, hi, ...]`, and runs `[lo, hi, width, ...]`, as in
`core`'s `Unicode.Tables`. ASCII is not here: `Unicode.Width` answers it
without searching.

-}}


{literal("widthRuns", "Int", run_values, f"The runs of codepoints from U+0080 that take 0 or 2 cells, as `[lo, hi, width]`; every other codepoint takes 1. {len(runs)} runs.")}

{literal("clusterZeroRanges", "Int", zero_values, f"The codepoints that take a cell alone and none inside a grapheme cluster: the emoji modifiers and the prepended marks. {len(cluster_zero)} ranges.")}

{literal("variationBaseRanges", "Int", base_values, f"The codepoints `emoji-variation-sequences.txt` lists before VS15 or VS16, which a terminal honours only after one of these. {len(bases)} ranges.")}"""


# UAX #44 §5.7.1's order, which is `Unicode.Category`'s constructors' order: the
# families are contiguous, so a predicate is a range of indexes.
CATEGORY_ORDER = [
    "Lu", "Ll", "Lt", "Lm", "Lo", "Mn", "Mc", "Me", "Nd", "Nl", "No",
    "Pc", "Pd", "Ps", "Pe", "Pi", "Pf", "Po", "Sm", "Sc", "Sk", "So",
    "Zs", "Zl", "Zp", "Cc", "Cf", "Cs", "Co", "Cn",
]

GENG_KEYWORDS = {
    "if", "then", "else", "when", "is", "let", "in", "type", "alias", "module",
    "import", "exposing", "as", "port", "where", "instance", "class", "infix",
}


def property_value_aliases(path: Path, prop: str) -> list[tuple[str, str]]:
    """One property's values in `PropertyValueAliases.txt`, as (short, long),
    in the file's order."""
    out: list[tuple[str, str]] = []
    for line in path.read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        f = [x.strip() for x in line.split(";")]
        if f[0] == prop:
            out.append((f[1], f[2]))
    return out


def category_constructors(path: Path, aliases: list[tuple[str, str]]) -> None:
    """Refuse a `Unicode.Category` whose `type Category` is not CATEGORY_ORDER's
    long names, in that order: the table's numbers are indexes into it."""
    long = dict(aliases)
    want = [long[a].replace("_", "") for a in CATEGORY_ORDER]
    text = path.read_text()
    start = text.index("type Category\n")
    body = text[start:].split("\n\n")[0]
    got = [line.strip().lstrip("=|").strip() for line in body.splitlines()[1:]]
    if got != want:
        raise SystemExit(f"{path}'s type Category is {got}, and the table's order is {want}")


def category_tables(runs: list[tuple[int, int, str]]) -> tuple[list[int], list[tuple[int, int, int]]]:
    """`General_Category` as (the index of each ASCII codepoint's, the runs from
    U+0080 as `(lo, hi, index)`). An unlisted codepoint is `Cn`, and the runs
    leave `Cn` out."""
    index = {a: i for i, a in enumerate(CATEGORY_ORDER)}
    cn = index["Cn"]
    ascii_ = [cn] * 128
    out: list[tuple[int, int, int]] = []
    for lo, hi, cat in sorted(runs):
        i = index[cat]
        for cp in range(lo, min(hi, 127) + 1):
            ascii_[cp] = i
        lo = max(lo, 128)
        if lo > hi:
            continue
        if out and out[-1][1] == lo - 1 and out[-1][2] == i:
            out[-1] = (out[-1][0], hi, i)
        else:
            out.append((lo, hi, i))
    if cn in ascii_:
        raise SystemExit("UnicodeData.txt leaves an ASCII codepoint unassigned")
    return ascii_, out


def lower_camel(long: str) -> str:
    parts = long.split("_")
    head = parts[0][0].lower() + parts[0][1:]
    return head + "".join(p[0].upper() + p[1:] for p in parts[1:])


def script_tables(scripts: list[tuple[int, int, str]], extensions: list[tuple[int, int, str]], aliases: list[tuple[str, str]]):
    """`Script` and `Script_Extensions`. The scripts are the values
    `Scripts.txt` gives a codepoint, and `Unknown`, which it gives none, ordered
    by their ISO 15924 codes as `PropertyValueAliases.txt` lists them.

    Returns (the scripts as (code, long name), the runs from U+0080 as `(lo, hi,
    index)` without `Unknown`, the extension runs as `(lo, hi, set)`, the sets
    as sorted indexes, and the indexes of Latin, Common and Unknown)."""
    used = {v for _, _, v in scripts} | {"Unknown"}
    listed = [(code, long) for code, long in aliases if long in used]
    if {long for _, long in listed} != used:
        raise SystemExit(f"Scripts.txt names scripts PropertyValueAliases.txt does not: {used - {l for _, l in listed}}")
    if [code for code, _ in listed] != sorted(code for code, _ in listed):
        raise SystemExit("PropertyValueAliases.txt lists the scripts out of their codes' order, which Unicode.Script's Ordering line says")
    index = {long: i for i, (_, long) in enumerate(listed)}
    by_code = {code: i for i, (code, _) in enumerate(listed)}
    latin, common, unknown = index["Latin"], index["Common"], index["Unknown"]
    for cp in range(128):
        want = latin if chr(cp).isascii() and chr(cp).isalpha() else common
        got = [index[v] for lo, hi, v in scripts if lo <= cp <= hi]
        if got != [want]:
            raise SystemExit(f"Scripts.txt's U+{cp:04X} is not what Unicode.Script answers without the table")
    runs: list[tuple[int, int, int]] = []
    for lo, hi, v in sorted(scripts):
        lo = max(lo, 128)
        if lo > hi:
            continue
        i = index[v]
        if runs and runs[-1][1] == lo - 1 and runs[-1][2] == i:
            runs[-1] = (runs[-1][0], hi, i)
        else:
            runs.append((lo, hi, i))
    sets: list[tuple[int, ...]] = []
    ext: list[tuple[int, int, int]] = []
    for lo, hi, v in sorted(extensions):
        if lo < 128:
            raise SystemExit("ScriptExtensions.txt lists an ASCII codepoint, which Unicode.Script answers without the table")
        members = tuple(sorted(by_code[c] for c in v.split()))
        if members not in sets:
            sets.append(members)
        k = sets.index(members)
        if ext and ext[-1][1] == lo - 1 and ext[-1][2] == k:
            ext[-1] = (ext[-1][0], hi, k)
        else:
            ext.append((lo, hi, k))
    names = [lower_camel(long) for _, long in listed]
    clash = set(names) & (GENG_KEYWORDS | {"script", "hasScript", "code", "name", "fromCode"})
    if clash or len(set(names)) != len(names):
        raise SystemExit(f"a script's name cannot be a Geng value: {clash}")
    return listed, runs, ext, [list(m) for m in sets], (latin, common, unknown)


def category_module(version: str, ascii_: list[int], runs: list[tuple[int, int, int]]) -> str:
    run_values = [v for lo, hi, i in runs for v in (f"0x{lo:04X}", f"0x{hi:04X}", str(i))]
    return f"""module Unicode.Category.Table exposing (asciiCategories, categoryRuns)

{{-| Generated by `scripts/unicode-tables.py` from the Unicode Character Database
{version}: do not edit. `docs/m4-unicode.md` UN15 says what the tables are.

A category is its index in `Unicode.Category`'s `type Category`, which is
UAX #44's order, and the generator refuses a `Category` that is not.

-}}


{literal("asciiCategories", "Int", [str(i) for i in ascii_], "The category of each ASCII codepoint, by codepoint.")}

{literal("categoryRuns", "Int", run_values, f"The runs of one category from U+0080, as `[lo, hi, category]`; a codepoint in none is `Unassigned`. {len(runs)} runs.")}"""


def script_table_module(version: str, listed, runs, ext, sets) -> str:
    run_values = [v for lo, hi, i in runs for v in (f"0x{lo:04X}", f"0x{hi:04X}", str(i))]
    ext_values = [v for lo, hi, k in ext for v in (f"0x{lo:04X}", f"0x{hi:04X}", str(k))]
    set_values = ["[ " + ", ".join(str(i) for i in m) + " ]" for m in sets]
    return f"""module Unicode.Script.Table exposing (codes, extensionRuns, extensionSets, names, scriptRuns)

{{-| Generated by `scripts/unicode-tables.py` from the Unicode Character Database
{version}: do not edit. `docs/m4-unicode.md` UN15 says what the tables are.

A script is its index in `codes`: ISO 15924's order, as
`PropertyValueAliases.txt` lists them.

-}}


{literal("codes", "String", [f'"{c}"' for c, _ in listed], f"Each script's ISO 15924 code. {len(listed)} scripts.")}

{literal("names", "String", [f'"{l}"' for _, l in listed], "Each script's name, as the Unicode Character Database writes it.")}

{literal("scriptRuns", "Int", run_values, f"The runs of one script from U+0080, as `[lo, hi, script]`; a codepoint in none is `Unknown`. {len(runs)} runs.")}

{literal("extensionRuns", "Int", ext_values, f"The runs of one `Script_Extensions` set, as `[lo, hi, set]`, the set an index into `extensionSets`. {len(ext)} runs.")}

{literal("extensionSets", "(Array Int)", set_values, f"The sets of scripts `extensionRuns` names, each sorted. {len(sets)} sets.")}"""


def script_module(version: str, listed, special: tuple[int, int, int]) -> str:
    latin, common, unknown = special
    names = [lower_camel(long) for _, long in listed]
    exposing = "\n    , ".join(["Script"] + sorted(["script", "hasScript", "code", "name", "fromCode"] + names))
    docs = "\n".join(f"@docs {n}" for n in names)
    values = "\n\n\n".join(
        f"""{{-| {long.replace("_", " ")} (`{code}`).
-}}
{n} : Script
{n} =
    Script {i}"""
        for i, ((code, long), n) in enumerate(zip(listed, names))
    )
    return f"""module Unicode.Script exposing
    ( {exposing}
    )

{{-| The script a character belongs to, from the Unicode Character Database at
`Geng.unicodeVersion` ([UAX #24](https://www.unicode.org/reports/tr24/)).

**Generated by `scripts/unicode-tables.py`: do not edit.** `docs/m4-unicode.md`
UN15 says what was built and why.

    script 'a' == latin

    script '中' == han

    script '1' == common

    code (script 'ж') == "Cyrl"

A character used by many scripts, such as a digit or a full stop, is `common`,
and a combining mark that takes the script of the letter before it is
`inherited`. [`hasScript`](#hasScript) answers by `Script_Extensions`, the
scripts a character is actually used with: `hasScript han '、'` is `True`,
though `script '、'` is `common`.

New scripts arrive with new versions of Unicode, which is why `Script` is not
a custom type to match on: a `when` over every script would stop compiling at
each Unicode bump. Compare with `==`, or keep scripts in a `Set`.

@docs Script, script, hasScript, code, name, fromCode


## The scripts

One value for each script, named for the Unicode Character Database's name for
it, ordered by ISO 15924 code.

{docs}

-}}

import Unicode.Ranges as Ranges
import Unicode.Script.Table as Table


{{-| A script. Two are equal when they are the same script.

Ordering: by ISO 15924 code, so `adlam` is less than `arabic`, and both are less
than `latin`.
-}}
@derive(Eq, Ord, Inspect)
type Script
    = Script Int


{{-| The script of a character: its `Script` property. A codepoint that Unicode
has not assigned is `unknown`.
-}}
script : Char -> Script
script c =
    Script (indexOf (Char.toCode c))


{{-| Whether a character is used with a script: its `Script_Extensions`
property, which lists more than one script for a character that several share,
and otherwise is its [`script`](#script).

    hasScript latin 'a' == True

    hasScript han '、' == True -- an ideographic comma

    hasScript hiragana '、' == True

    hasScript common '、' == False

-}}
hasScript : Script -> Char -> Bool
hasScript (Script s) c =
    let
        at =
            Char.toCode c

        run =
            if at < 0x80 then
                -1

            else
                Ranges.find at Table.extensionRuns 3
    in
    if run < 0 then
        indexOf at == s

    else
        when Array.get (run * 3 + 2) Table.extensionRuns |> Maybe.andThen (\\set -> Array.get set Table.extensionSets) is
            Just set ->
                Array.member s set

            Nothing ->
                indexOf at == s


{{-| A script's four-letter ISO 15924 code: `code han == "Hani"`.
-}}
code : Script -> String
code (Script i) =
    Maybe.withDefault "Zzzz" (Array.get i Table.codes)


{{-| A script's name, as the Unicode Character Database writes it:
`name oldItalic == "Old_Italic"`.
-}}
name : Script -> String
name (Script i) =
    Maybe.withDefault "Unknown" (Array.get i Table.names)


{{-| The script with an ISO 15924 code, if Unicode has it: `fromCode "Hani" ==
Just han`. The code is matched exactly, capital first.
-}}
fromCode : String -> Maybe Script
fromCode wanted =
    Array.findFirst (\\c -> c == wanted) Table.codes
        |> Maybe.map (\\found -> Script found.index)


indexOf : Int -> Int
indexOf at =
    if at < 0x80 then
        if (at >= 0x41 && at <= 0x5A) || (at >= 0x61 && at <= 0x7A) then
            {latin}

        else
            {common}

    else
        let
            run =
                Ranges.find at Table.scriptRuns 3
        in
        if run < 0 then
            {unknown}

        else
            Maybe.withDefault {unknown} (Array.get (run * 3 + 2) Table.scriptRuns)


-- THE SCRIPTS


{values}
"""


# Hangul, UAX #15 / Unicode §3.12: syllables decompose and compose by arithmetic.
S_BASE, L_BASE, V_BASE, T_BASE = 0xAC00, 0x1100, 0x1161, 0x11A7
L_COUNT, V_COUNT, T_COUNT = 19, 21, 28
N_COUNT = V_COUNT * T_COUNT
S_COUNT = L_COUNT * N_COUNT


def derived_normalization(path: Path) -> tuple[set[int], list[tuple[int, int, str]]]:
    """`DerivedNormalizationProps.txt` as (`Full_Composition_Exclusion`, the
    `NFC_QC` ranges that are not `Yes`)."""
    exclusion: set[int] = set()
    quick: list[tuple[int, int, str]] = []
    for line in path.read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        fields = [x.strip() for x in line.split(";")]
        lo, _, hi = fields[0].partition("..")
        lo_, hi_ = int(lo, 16), int(hi or lo, 16)
        if fields[1] == "Full_Composition_Exclusion":
            exclusion.update(range(lo_, hi_ + 1))
        elif fields[1] == "NFC_QC":
            quick.append((lo_, hi_, fields[2]))
    return exclusion, sorted(quick)


def normalization_data(path: Path) -> tuple[dict[int, int], dict[int, list[int]], dict[int, list[int]]]:
    """`UnicodeData.txt`'s fields 3 and 5: (non-zero combining classes,
    canonical mappings, compatibility mappings), one level each, as the file
    gives them. A range written as `First>`/`Last>` has class 0 and no mapping,
    Hangul's syllables among them."""
    ccc: dict[int, int] = {}
    canonical: dict[int, list[int]] = {}
    compat: dict[int, list[int]] = {}
    for line in path.read_text().splitlines():
        f = line.split(";")
        cp = int(f[0], 16)
        if int(f[3]):
            ccc[cp] = int(f[3])
        if f[5]:
            parts = f[5].split()
            if parts[0].startswith("<"):
                compat[cp] = [int(x, 16) for x in parts[1:]]
            else:
                canonical[cp] = [int(x, 16) for x in parts]
    return ccc, canonical, compat


def full_decompositions(canonical, compat):
    """Each mapping applied until nothing in it maps again: (canonical,
    compatibility), the second holding only the codepoints whose compatibility
    decomposition is not their canonical one."""
    def expand(cp: int, with_compat: bool) -> list[int]:
        to = canonical.get(cp) or (compat.get(cp) if with_compat else None)
        if to is None:
            return [cp]
        return [x for c in to for x in expand(c, with_compat)]

    full_canonical = {cp: expand(cp, False) for cp in canonical}
    full_compat = {}
    for cp in sorted(set(canonical) | set(compat)):
        k = expand(cp, True)
        if k != full_canonical.get(cp, [cp]):
            full_compat[cp] = k
    return full_canonical, full_compat


def compositions(canonical, exclusion) -> dict[int, list[tuple[int, int]]]:
    """The primary composites, by first codepoint: each pair a canonical
    mapping of two that `Full_Composition_Exclusion` does not exclude, as
    (second, composite), sorted by second."""
    by_first: dict[int, list[tuple[int, int]]] = {}
    for cp, to in canonical.items():
        if len(to) == 2 and cp not in exclusion:
            by_first.setdefault(to[0], []).append((to[1], cp))
    return {k: sorted(v) for k, v in sorted(by_first.items())}


class Normalizer:
    """UAX #15 over the generated tables, and nothing else: what
    `Unicode.Normalize` does, run here so that a table that cannot reproduce
    `NormalizationTest.txt` is refused before it is written."""

    def __init__(self, ccc, full_canonical, full_compat, composes):
        self.ccc, self.canonical, self.compat, self.composes = ccc, full_canonical, full_compat, composes

    def decompose(self, codes: list[int], with_compat: bool) -> list[int]:
        out: list[int] = []
        for cp in codes:
            if S_BASE <= cp < S_BASE + S_COUNT:
                s = cp - S_BASE
                out += [L_BASE + s // N_COUNT, V_BASE + (s % N_COUNT) // T_COUNT]
                if s % T_COUNT:
                    out.append(T_BASE + s % T_COUNT)
            elif with_compat and cp in self.compat:
                out += self.compat[cp]
            else:
                out += self.canonical.get(cp, [cp])
        # the canonical ordering: each run of non-starters, stably by class
        result: list[int] = []
        run: list[int] = []
        for cp in out + [-1]:
            if cp >= 0 and self.ccc.get(cp, 0):
                run.append(cp)
                continue
            result += sorted(run, key=lambda c: self.ccc[c])
            run = []
            if cp >= 0:
                result.append(cp)
        return result

    def pair(self, first: int, second: int) -> int | None:
        if L_BASE <= first < L_BASE + L_COUNT and V_BASE <= second < V_BASE + V_COUNT:
            return S_BASE + ((first - L_BASE) * V_COUNT + (second - V_BASE)) * T_COUNT
        if S_BASE <= first < S_BASE + S_COUNT and (first - S_BASE) % T_COUNT == 0 and T_BASE < second < T_BASE + T_COUNT:
            return first + (second - T_BASE)
        for s, c in self.composes.get(first, []):
            if s == second:
                return c
        return None

    def compose(self, codes: list[int]) -> list[int]:
        out: list[int] = []
        starter = -1  # where the last starter is in `out`
        last = 0  # the class of the last codepoint appended
        for cp in codes:
            k = self.ccc.get(cp, 0)
            if starter >= 0 and (last < k or last == 0 and len(out) - 1 == starter):
                c = self.pair(out[starter], cp)
                if c is not None:
                    out[starter] = c
                    continue
            if k == 0:
                starter = len(out)
            last = k
            out.append(cp)
        return out

    def forms(self, codes: list[int]) -> tuple[list[int], list[int], list[int], list[int]]:
        d = self.decompose(codes, False)
        kd = self.decompose(codes, True)
        return self.compose(d), d, self.compose(kd), kd


def normalization_test(path: Path) -> list[tuple[str, list[list[int]]]]:
    """`NormalizationTest.txt`'s rows as (part, its five columns)."""
    rows: list[tuple[str, list[list[int]]]] = []
    part = ""
    for line in path.read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        if line.startswith("@"):
            part = line[1:].split()[0]
            continue
        cols = [[int(x, 16) for x in c.split()] for c in line.split(";")[:5]]
        rows.append((part, cols))
    return rows


def check_normalization(n: Normalizer, rows) -> None:
    """UAX #15's conformance conditions, every row: NFC of c1..c3 is c2 and of
    c4..c5 is c4; NFD of c1..c3 is c3 and of c4..c5 is c5; NFKC of every
    column is c4 and NFKD c5."""
    for part, (c1, c2, c3, c4, c5) in rows:
        want = [(c2, c3, c4, c5)] * 3 + [(c4, c5, c4, c5)] * 2
        for col, w in zip((c1, c2, c3, c4, c5), want):
            if n.forms(col) != w:
                raise SystemExit(f"NormalizationTest.txt {part}: {col} normalizes to {n.forms(col)}, not {w}")


def case_folding(path: Path) -> dict[int, list[int]]:
    """`CaseFolding.txt`'s full folding: its `C` and `F` entries. `S` is the
    simple folding a full one replaces, and `T` is Turkic, which is locale
    (UN13)."""
    fold: dict[int, list[int]] = {}
    for line in path.read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        cp, status, to = [x.strip() for x in line.split(";")[:3]]
        if status in ("C", "F"):
            fold[int(cp, 16)] = [int(x, 16) for x in to.split()]
    return fold


def fold_after_lower(fold: dict[int, list[int]], lower: dict[int, list[int]]) -> dict[int, list[int]]:
    """What `Unicode.Case.fold` does after `String.toLower`: the folding of
    each codepoint a lowercase can hold that still folds to something else
    (UN11). Refused unless that equals full folding on every codepoint."""
    def lowered(cp: int) -> list[int]:
        return lower.get(cp, [cp])

    held = set()
    for cp in range(MAX_CODEPOINT + 1):
        held.update(lowered(cp))
    table = {c: fold[c] for c in sorted(held) if c in fold}
    for cp in range(MAX_CODEPOINT + 1):
        if 0xD800 <= cp <= 0xDFFF:
            continue
        got = [x for c in lowered(cp) for x in table.get(c, [c])]
        if got != fold.get(cp, [cp]):
            raise SystemExit(f"U+{cp:04X}: String.toLower and then the table give {got}, not CaseFolding.txt's {fold.get(cp, [cp])}")
    return table


def char_literal(c: int) -> str:
    return f"'\\u{{{c:04X}}}'"


def flat(values: list[list[int]]) -> tuple[list[str], list[str]]:
    """A table of sequences as one flat `Array Char` and the index each starts
    at, with one more index for the end of the last. One literal of scalars is
    data on every backend, where an array of arrays is a statement for each
    inner array in the C one: a full decomposition table that way took clang two
    minutes (UN16)."""
    starts = [0]
    for v in values:
        starts.append(starts[-1] + len(v))
    return [char_literal(c) for v in values for c in v], [str(i) for i in starts]


def normalize_table_module(version: str, ccc, full_canonical, full_compat, composes, quick) -> str:
    ccc_runs: list[tuple[int, int, int]] = []
    for cp in sorted(ccc):
        if ccc_runs and ccc_runs[-1][1] == cp - 1 and ccc_runs[-1][2] == ccc[cp]:
            ccc_runs[-1] = (ccc_runs[-1][0], cp, ccc[cp])
        else:
            ccc_runs.append((cp, cp, ccc[cp]))
    ccc_values = [v for lo, hi, k in ccc_runs for v in (f"0x{lo:04X}", f"0x{hi:04X}", str(k))]
    quick_values = [v for lo, hi, q in quick for v in (f"0x{lo:04X}", f"0x{hi:04X}", "1" if q == "N" else "2")]
    pair_chars, pair_starts = flat([[x for s, c in v for x in (s, c)] for v in composes.values()])
    canonical_chars, canonical_starts = flat(list(full_canonical.values()))
    compat_chars, compat_starts = flat(list(full_compat.values()))
    # Below `canonical`, nothing decomposes, combines, needs a second look or
    # follows anything it could compose with, so text made only of such
    # codepoints is every canonical form of itself; below `compatibility`, it is
    # also every compatibility form.
    canonical_floor = min(
        min(full_canonical), min(ccc), min(lo for lo, _, _ in quick),
        min(s for v in composes.values() for s, _ in v), L_BASE,
    )
    compatibility_floor = min(canonical_floor, min(full_compat))
    longest = max(len(v) for v in composes.values())
    return f"""module Unicode.Normalize.Table exposing
    ( canonicalChars
    , canonicalKeys
    , canonicalStarts
    , combiningRuns
    , compatibilityChars
    , compatibilityKeys
    , compatibilityStarts
    , composeFirsts
    , composePairs
    , composeStarts
    , floors
    , quickCheckRuns
    )

{{-| Generated by `scripts/unicode-tables.py` from the Unicode Character Database
{version}: do not edit. `docs/m4-unicode.md` UN16 says what the tables are.

The decompositions are full ones, applied until nothing in them decomposes
again, and none is Hangul's, which is arithmetic. A table of sequences is one
flat array of characters and the index each sequence starts at, the one after
the last being where it ends. The generator runs UAX #15
over these tables and refuses them unless they reproduce every row of
`NormalizationTest.txt`.

-}}


{{-| Below `canonical`, every codepoint is a starter that no canonical form
changes, composes with nothing before it and is `NFC_Quick_Check` `Yes`; below
`compatibility`, no compatibility form changes it either.
-}}
floors : {{ canonical : Int, compatibility : Int }}
floors =
    {{ canonical = 0x{canonical_floor:04X}
    , compatibility = 0x{compatibility_floor:04X}
    }}


{literal("combiningRuns", "Int", ccc_values, f"The runs of one non-zero `Canonical_Combining_Class`, as `[lo, hi, class]`; a codepoint in none is a starter, class 0. {len(ccc_runs)} runs.")}

{literal("canonicalKeys", "Int", [f"0x{c:04X}" for c in full_canonical], f"The codepoints with a canonical decomposition, sorted. {len(full_canonical)} of them.")}

{literal("canonicalStarts", "Int", canonical_starts, "Where in `canonicalChars` the decomposition of each of `canonicalKeys` starts.")}

{literal("canonicalChars", "Char", canonical_chars, "The full canonical decompositions, one after another.")}

{literal("compatibilityKeys", "Int", [f"0x{c:04X}" for c in full_compat], f"The codepoints whose compatibility decomposition is not their canonical one, sorted. {len(full_compat)} of them.")}

{literal("compatibilityStarts", "Int", compat_starts, "Where in `compatibilityChars` the decomposition of each of `compatibilityKeys` starts.")}

{literal("compatibilityChars", "Char", compat_chars, "The full compatibility decompositions, one after another.")}

{literal("composeFirsts", "Int", [f"0x{c:04X}" for c in composes], f"The codepoints that begin a primary composite, sorted. {len(composes)} of them.")}

{literal("composeStarts", "Int", pair_starts, "Where in `composePairs` the pairs of each of `composeFirsts` start.")}

{literal("composePairs", "Char", pair_chars, f"For each of `composeFirsts`, what follows it and what the two compose to, `second, composite`, sorted by second, {longest} pairs at most. {sum(len(v) for v in composes.values())} composites.")}

{literal("quickCheckRuns", "Int", quick_values, f"The runs of `NFC_Quick_Check` that are not `Yes`, as `[lo, hi, answer]`, `1` for `No` and `2` for `Maybe`. {len(quick)} runs.")}"""


def case_table_module(version: str, table: dict[int, list[int]]) -> str:
    fold_chars, fold_starts = flat(list(table.values()))
    return f"""module Unicode.Case.Table exposing (floor, foldChars, foldKeys, foldStarts)

{{-| Generated by `scripts/unicode-tables.py` from the Unicode Character Database
{version}: do not edit. `docs/m4-unicode.md` UN16 says what the tables are.

`String.toLower` and then this table is full case folding: the generator
refuses the table unless that equals `CaseFolding.txt`'s `C` and `F` entries on
every codepoint.

-}}


{{-| Below this, `String.toLower` has already folded a codepoint.
-}}
floor : Int
floor =
    0x{min(table):04X}


{literal("foldKeys", "Int", [f"0x{c:04X}" for c in table], f"The codepoints a lowercase can hold that still fold to something else, sorted. {len(table)} of them.")}

{literal("foldStarts", "Int", fold_starts, "Where in `foldChars` the folding of each of `foldKeys` starts, the one after the last being where it ends.")}

{literal("foldChars", "Char", fold_chars, "The full case foldings, one after another.")}"""


NORMALIZATION_CASE = REPO / "corpus" / "accept" / "unicode-normalize-conformance"


def normalization_case(rows) -> tuple[str, str]:
    """`corpus/accept/unicode-normalize-conformance` out of
    `NormalizationTest.txt`, as `grapheme_case` makes `corpus/accept/graphemes`
    out of `GraphemeBreakTest.txt`, and for its reason (D68): the expectation is
    the specification's, and nothing is captured from a run.

    The file is too big to be twenty thousand literals, so the source holds its
    rows as the file writes them, hex and semicolons, a few hundred to a string,
    and the case reads them as it runs. Each row of `expected.txt` is a part
    and how many rows it has, all of which agree; the last is Part 1's other
    condition, that a codepoint it does not list is its own four forms.
    """
    chunk = 400
    pieces: list[tuple[str, list[str]]] = []
    counts: dict[str, int] = {}
    for part, cols in rows:
        text = ";".join(" ".join(f"{c:04X}" for c in col) for col in cols)
        counts[part] = counts.get(part, 0) + 1
        if not pieces or pieces[-1][0] != part or len(pieces[-1][1]) == chunk:
            pieces.append((part, []))
        pieces[-1][1].append(text)
    literals = "\n    , ".join(f'{{ part = "{part}", rows = "{chr(10).join(texts)}" }}'.replace("\n", "\\n") for part, texts in pieces)
    part1 = [cols[0] for part, cols in rows if part == "Part1"]
    if any(len(c) != 1 or 0xD800 <= c[0] <= 0xDFFF for c in part1) or part1 != sorted(part1):
        raise SystemExit("NormalizationTest.txt's Part 1 is not single codepoints in order, which the case walks it as")
    listed = len(part1)
    outside = MAX_CODEPOINT + 1 - 0x800 - listed
    expected = "".join(f"{part} = {n} rows, every one as the file says\n" for part, n in counts.items())
    expected += f"outside Part1 = {outside} codepoints, each its own four forms\n"
    parts = ", ".join(f'"{p}"' for p in counts)
    source = f"""module Case exposing (results)

{{-| `NormalizationTest.txt` for the pinned Unicode version, in full and
verbatim: {len(rows)} rows of five columns, in {len(counts)} parts.

**Generated by `scripts/unicode-tables.py` in the `geng-lang` repository — do
not edit.** `docs/m4-unicode.md` UN16, Dgmk112. The file is UAX #15's
conformance suite, as `GraphemeBreakTest.txt` is UAX #29's for
`corpus/accept/graphemes`, so this case is generated from it and not written:
what `expected.txt` holds is how many rows each part has, all of which must
agree, and nothing in it was captured from a run.

A row is five columns `c1` to `c5`, and agrees when, as UAX #15 says, `nfc` of
`c1`, `c2` and `c3` is `c2` and of `c4` and `c5` is `c4`, `nfd` of `c1` to `c3`
is `c3` and of `c4` and `c5` is `c5`, and `nfkc` and `nfkd` of every column are
`c4` and `c5`. The rows are kept as the file writes them, hex and semicolons,
and read here, because twenty thousand literals would make the largest program
the corpus has. A row that disagrees is reported with its codepoints. The last
result is Part 1's other condition: every codepoint it does not list, the
surrogates aside, is its own NFC, NFD, NFKC and NFKD.

`requires: unicode-version`, because stock has no `std/unicode`.

-}}

import Unicode.Normalize as Normalize


results : Array {{ name : String, value : String }}
results =
    Array.map (\\part -> report part (Array.keepIf (\\piece -> piece.part == part) chunks)) [ {parts} ]
        |> Array.pushLast outsidePart1


report : String -> Array {{ part : String, rows : String }} -> {{ name : String, value : String }}
report part pieces =
    let
        checked =
            Array.map
                (\\piece ->
                    let
                        rows =
                            String.split "\\n" piece.rows
                    in
                    {{ count = Array.length rows, wrong = Array.keepIf (\\row -> not (agrees row)) rows }}
                )
                pieces

        count =
            Array.foldl (\\piece sum -> sum + piece.count) 0 checked

        wrong =
            Array.flatten (Array.map .wrong checked)
    in
    {{ name = part
    , value =
        if Array.isEmpty wrong then
            String.fromInt count ++ " rows, every one as the file says"

        else
            String.fromInt (Array.length wrong) ++ " of " ++ String.fromInt count ++ " rows disagree, the first " ++ String.join " | " (Array.slice 0 3 wrong)
    }}


agrees : String -> Bool
agrees row =
    when Array.map decode (String.split ";" row) is
        [ Just c1, Just c2, Just c3, Just c4, Just c5 ] ->
            Array.all (\\c -> Normalize.nfc c == c2 && Normalize.nfd c == c3) [ c1, c2, c3 ]
                && Array.all (\\c -> Normalize.nfc c == c4 && Normalize.nfd c == c5) [ c4, c5 ]
                && Array.all (\\c -> Normalize.nfkc c == c4 && Normalize.nfkd c == c5) [ c1, c2, c3, c4, c5 ]

        _ ->
            False


{{-| A column, codepoints in hex separated by spaces, as text; `Nothing` if one
is not a codepoint.
-}}
decode : String -> Maybe String
decode column =
    String.split " " column
        |> Array.foldl
            (\\hex acc ->
                Maybe.map2 (\\chars c -> Array.pushLast c chars) acc (Char.fromCode (fromHex hex))
            )
            (Just [])
        |> Maybe.map String.fromArray


fromHex : String -> Int
fromHex hex =
    String.foldl (\\c acc -> acc * 16 + hexDigit c) 0 hex


hexDigit : Char -> Int
hexDigit c =
    let
        code =
            Char.toCode c
    in
    if code >= 0x41 then
        code - 0x41 + 10

    else
        code - 0x30


{{-| Every codepoint but the surrogates and those Part 1 lists, each its own four
forms. The codespace is walked as planes of blocks of 256, and every list is
made a piece at a time, so that no loop here is deeper than a few hundred: the
targets that keep a call for every step of a loop have a stack no deeper than
that allows.
-}}
outsidePart1 : {{ name : String, value : String }}
outsidePart1 =
    let
        listed =
            Array.keepIf (\\piece -> piece.part == "Part1") chunks
                |> Array.map (\\piece -> Array.map (\\row -> fromHex (Maybe.withDefault "" (Array.first (String.split ";" row)))) (String.split "\\n" piece.rows))
                |> Array.flatten

        unchanged code =
            when Char.fromCode code is
                Just c ->
                    let
                        s =
                            String.fromChar c
                    in
                    Normalize.nfc s == s && Normalize.nfd s == s && Normalize.nfkc s == s && Normalize.nfkd s == s

                Nothing ->
                    True

        visit code state =
            if 0xD800 <= code && code <= 0xDFFF then
                state

            else if Array.get state.at listed == Just code then
                {{ state | at = state.at + 1 }}

            else if unchanged code then
                {{ state | count = state.count + 1 }}

            else
                {{ state | count = state.count + 1, changed = Array.pushLast code state.changed }}

        upTo n =
            Array.initialize n 0 (\\i -> i)

        final =
            Array.foldl
                (\\plane planeState ->
                    Array.foldl
                        (\\block blockState -> Array.foldl (\\low -> visit (plane * 0x10000 + block * 0x100 + low)) blockState (upTo 0x100))
                        planeState
                        (upTo 0x100)
                )
                {{ at = 0, count = 0, changed = [] }}
                (upTo 17)
    in
    {{ name = "outside Part1"
    , value =
        if Array.isEmpty final.changed then
            String.fromInt final.count ++ " codepoints, each its own four forms"

        else
            String.fromInt (Array.length final.changed) ++ " of " ++ String.fromInt final.count ++ " codepoints change, the first " ++ String.join " " (Array.map String.fromInt (Array.slice 0 5 final.changed))
    }}


chunks : Array {{ part : String, rows : String }}
chunks =
    [ {literals}
    ]
"""
    return source, expected


def version_module(version: str) -> str:
    return f"""module Unicode.Version exposing (version)

{{-| The version of the Unicode Character Database `core`'s tables were
generated from, which [Geng.unicodeVersion](Geng#unicodeVersion) exposes.

**Generated from the Unicode Character Database — do not edit.**

@docs version

-}}

import String exposing (String)


{{-| The version of the Unicode Character Database.
-}}
version : String
version =
    "{version}"
"""


def modules() -> tuple[str, dict[Path, str]]:
    version, files = pins()
    cat_runs, simple_upper, simple_lower = unicode_data(files["UnicodeData.txt"])
    special_upper, special_lower = special_casing(files["SpecialCasing.txt"])
    upper_runs, upper_multi = runs_and_multi(mapping(simple_upper, special_upper))
    lower_runs, lower_multi = runs_and_multi(mapping(simple_lower, special_lower))
    ws = prop_list_ranges(files["PropList.txt"], "White_Space")
    np = non_printable(cat_runs)
    gr = grapheme_classes(
        two_field_ranges(files["auxiliary/GraphemeBreakProperty.txt"]),
        two_field_ranges(files["emoji/emoji-data.txt"]),
        incb_ranges(files["DerivedCoreProperties.txt"]),
    )
    hangul = hangul_syllables(gr)
    gr = without_hangul(gr, hangul)
    case, expected = grapheme_case(files["auxiliary/GraphemeBreakTest.txt"])
    letters = letter_ranges(cat_runs)
    width_runs, cluster_zero, bases = width_tables(
        cat_runs,
        two_field_ranges(files["EastAsianWidth.txt"]),
        prop_list_ranges(files["DerivedCoreProperties.txt"], "Default_Ignorable_Code_Point"),
        two_field_ranges(files["auxiliary/GraphemeBreakProperty.txt"]),
        two_field_ranges(files["emoji/emoji-data.txt"]),
        files["emoji/emoji-variation-sequences.txt"],
    )
    pva = files["PropertyValueAliases.txt"]
    category_constructors(UNICODE / "Unicode" / "Category.geng", property_value_aliases(pva, "gc"))
    ascii_categories, category_runs = category_tables(cat_runs)
    listed, script_runs, ext_runs, ext_sets, special = script_tables(
        two_field_ranges(files["Scripts.txt"]),
        two_field_ranges(files["ScriptExtensions.txt"]),
        property_value_aliases(pva, "sc"),
    )
    ccc, canonical, compat = normalization_data(files["UnicodeData.txt"])
    exclusion, quick = derived_normalization(files["DerivedNormalizationProps.txt"])
    full_canonical, full_compat = full_decompositions(canonical, compat)
    composes = compositions(canonical, exclusion)
    normalization_rows = normalization_test(files["NormalizationTest.txt"])
    check_normalization(Normalizer(ccc, full_canonical, full_compat, composes), normalization_rows)
    normalization_source, normalization_expected = normalization_case(normalization_rows)
    fold_table = fold_after_lower(case_folding(files["CaseFolding.txt"]), mapping(simple_lower, special_lower))
    return version, {
        CORE / "Unicode" / "Version.geng": version_module(version),
        CORE / "Unicode" / "Tables.geng": tables_module(
            version, ws, upper_runs, upper_multi, lower_runs, lower_multi, np, gr, hangul,
            word_ranges(cat_runs),
        ),
        COMMON / "Compiler" / "Parse" / "Letters.geng": letters_module(version, letters),
        FRONT / "Parser" / "Letters.geng": letters_module(version, letters, "Geng.Front.Parser.Letters"),
        HASKELL / "Parse" / "Letters.hs": haskell_letters_module(version, letters),
        UNICODE / "Unicode" / "Width" / "Table.geng": width_module(version, width_runs, cluster_zero, bases),
        UNICODE / "Unicode" / "Category" / "Table.geng": category_module(version, ascii_categories, category_runs),
        UNICODE / "Unicode" / "Script" / "Table.geng": script_table_module(version, listed, script_runs, ext_runs, ext_sets),
        UNICODE / "Unicode" / "Script.geng": script_module(version, listed, special),
        UNICODE / "Unicode" / "Normalize" / "Table.geng": normalize_table_module(
            version, ccc, full_canonical, full_compat, composes, quick
        ),
        UNICODE / "Unicode" / "Case" / "Table.geng": case_table_module(version, fold_table),
        CASE / "src" / "Case.geng": case,
        CASE / "expected.txt": expected,
        NORMALIZATION_CASE / "src" / "Case.geng": normalization_source,
        NORMALIZATION_CASE / "expected.txt": normalization_expected,
    }


def main() -> int:
    version, out = modules()
    check = "--check" in sys.argv[1:]
    for path, text in out.items():
        if check:
            if not path.exists():
                print(f"{path} does not exist")
                return 1
            if path.read_text() != text:
                print(f"{path} is not what scripts/unicode-tables.py generates")
                return 1
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
    verb = "is current" if check else "written"
    print(f"Unicode {version}: {len(out)} modules {verb}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
