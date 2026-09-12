#!/usr/bin/env python3
"""Generate `Unicode` and `Unicode.Tables` from the pinned Unicode Character
Database. `docs/unicode.md` U2 and U3, `docs/m1b-str.md` §T16, D161.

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
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PINS = REPO / "scripts" / "ucd-pins.tsv"
UCD = REPO / "vendor" / "unicode"
CORE = REPO / "vendor" / "gren-lang" / "core" / "src"

MAX_CODEPOINT = 0x10FFFF

# U2's definition of "non-printable", as general category names.
NON_PRINTABLE = {"Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp", "Zs"}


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
    """One property out of `PropList.txt`, as the ranges the file already has."""
    out: list[tuple[int, int]] = []
    for line in path.read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        codes, name = [x.strip() for x in line.split(";")]
        if name != prop:
            continue
        lo, _, hi = codes.partition("..")
        out.append((int(lo, 16), int(hi or lo, 16)))
    return sorted(out)


# --- rendering ---------------------------------------------------------------


def literal(name: str, kind: str, values: list[str], doc: str) -> str:
    """One binding, in the layout `gren format` produces: leading commas, four
    spaces, one entry per line."""
    rows = "\n    , ".join(values)
    return f"""{{-| {doc}
-}}
{name} : Array {kind}
{name} =
    [ {rows}
    ]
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


def gren_chars(s: str) -> str:
    """An `Array Char` literal, escaped to ASCII so the generated source is
    readable in a terminal that is not sure what encoding it has.

    Characters rather than a `String`, and that is not cosmetic: `String`
    imports `Unicode.Lookup`, so anything the tables mention `String` in would
    be an import cycle.
    """
    return "[ " + ", ".join(f"'\\u{{{ord(c):04X}}}'" for c in s) + " ]"


def tables_module(version: str, ws, upper_runs, upper_multi, lower_runs, lower_multi, np) -> str:
    def flat2(rs):
        return [str(x) for r in rs for x in r]

    def flat3(rs):
        return [str(x) for r in rs for x in r]

    return f"""module Unicode.Tables exposing
    ( lowerAscii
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
    )

{{-| The Unicode {version} property tables `core` answers from.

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

@docs whitespaceRanges, whitespaceAscii
@docs upperRuns, upperAscii, upperMultiFrom, upperMultiTo
@docs lowerRuns, lowerAscii, lowerMultiFrom, lowerMultiTo
@docs nonPrintableRanges, nonPrintableAscii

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

{words_literal("nonPrintableAscii", ascii_words(np), "R5's non-printable set")}"""


def version_module(version: str) -> str:
    return f"""module Unicode exposing (version)

{{-| The Unicode version `core` was built against.

**Generated by `scripts/unicode-tables.py` in the `geng-lang` repository — do
not edit.**

-}}

import String exposing (String)


{{-| The version of the Unicode Character Database that every
Unicode-dependent function in `core` answers from — case mapping, whitespace,
and what `inspect` calls non-printable.

    Unicode.version == "{version}"

`docs/unicode.md` U3: `core` pins one version, and it is bumped at a minor
version of the language and never at a patch, because a bump changes what
programs print.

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
    return version, {
        CORE / "Unicode.gren": version_module(version),
        CORE / "Unicode" / "Tables.gren": tables_module(
            version, ws, upper_runs, upper_multi, lower_runs, lower_multi, np
        ),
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
