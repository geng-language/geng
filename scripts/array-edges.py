#!/usr/bin/env python3
"""Write `corpus/accept/array-edges`, the case that pins `Array`'s index rules.

`docs/m1b-arr-prim.md` §AR3: the public API's rules for a negative index, an
index past either end, crossed slice bounds and a splice that removes more than
is there exist today only as `.at()`, `.with()`, `.toSpliced()` and `.slice()`
behaving the way JavaScript specifies. D239 moves them into Geng, so they have
to be written down first, against the kernel, while it is still the oracle.

The two sides of the case come from one table of rows, and they are computed
twice: the `.geng` side is a call into `core`, and `expected.txt` is this
script's own implementation of the rule (D68 — an expected output is authored,
never captured). A row where the two disagree is either a wrong rule here or a
defect there, and both have happened.

    scripts/array-edges.py           write the case
    scripts/array-edges.py --check   write nothing; say whether the case is current
"""

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CASE = REPO / "corpus" / "accept" / "array-edges"

THREE = [10, 20, 30]
INDICES = [-5, -4, -3, -1, 0, 1, 2, 3, 4]
COUNTS = [-1, 0, 1, 2, 5]


# The rules, as §AR3 states them.


def splice_start(index: int, length: int) -> int:
    """Where a splice or a slice begins: a negative index counts from the end,
    and an index past either end clamps."""
    if index < 0:
        return max(0, length + index)
    return min(index, length)


def at(index: int, array: list[int]) -> int | None:
    """`.at()`: a negative index counts from the end, and nothing else is in
    range."""
    actual = index + len(array) if index < 0 else index
    if 0 <= actual < len(array):
        return array[actual]
    return None


def with_(index: int, value: int, array: list[int]) -> list[int]:
    """`.with()`: the same index rule, and an index out of range answers the
    array unchanged (the kernel catches the `RangeError`)."""
    actual = index + len(array) if index < 0 else index
    if 0 <= actual < len(array):
        return array[:actual] + [value] + array[actual + 1 :]
    return list(array)


def spliced(index: int, remove: int, add: list[int], array: list[int]) -> list[int]:
    """`.toSpliced()`: the start clamps, and the count clamps to what is left."""
    start = splice_start(index, len(array))
    count = max(0, min(len(array) - start, remove))
    return array[:start] + list(add) + array[start + count :]


def sliced(start: int, end: int, array: list[int]) -> list[int]:
    """`.slice()`: both bounds count from the end when negative and clamp, and
    an impossible slice is empty."""
    lo = splice_start(start, len(array))
    hi = splice_start(end, len(array))
    return array[lo:hi] if lo < hi else []


# The rows: a name, the Gren expression, and what the rule above says it is.


def lit(n: int) -> str:
    """A negative literal is an argument only inside parentheses: `f -1` is a
    subtraction."""
    return f"({n})" if n < 0 else str(n)


def show(array: list[int]) -> str:
    return f"{len(array)} [" + ",".join(str(x) for x in array) + "]"


def maybe(value: int | None) -> str:
    return "-" if value is None else str(value)


def rows() -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []

    def row(name: str, expr: str, value: str) -> None:
        out.append((name, expr, value))

    for i in INDICES:
        row(f"get {i}", f"maybe (Array.get {lit(i)} three)", maybe(at(i, THREE)))
    for i in INDICES:
        row(f"set {i}", f"show (Array.set {lit(i)} 99 three)", show(with_(i, 99, THREE)))
    for i in INDICES:
        got = at(i, THREE)
        updated = THREE if got is None else with_(i, got + 1, THREE)
        row(f"update {i}", f"show (Array.update {lit(i)} (\\x -> x + 1) three)", show(updated))
    for i in INDICES:
        row(f"insert {i}", f"show (Array.insert {lit(i)} 99 three)", show(spliced(i, 0, [99], THREE)))
    for i in INDICES:
        row(f"remove {i}", f"show (Array.remove {lit(i)} three)", show(spliced(i, 1, [], THREE)))
    for i in INDICES:
        for n in COUNTS:
            row(
                f"removeMany {i} {n}",
                f"show (Array.removeMany {lit(i)} {lit(n)} three)",
                show(spliced(i, n, [], THREE)),
            )
    for i in INDICES:
        for n in COUNTS:
            row(
                f"splice {i} {n} [7,8]",
                f"show (Array.splice {lit(i)} {lit(n)} [ 7, 8 ] three)",
                show(spliced(i, n, [7, 8], THREE)),
            )
    for i in INDICES:
        for n in COUNTS:
            row(
                f"splice {i} {n} []",
                f"show (Array.splice {lit(i)} {lit(n)} [] three)",
                show(spliced(i, n, [], THREE)),
            )
    for lo in INDICES:
        for hi in INDICES:
            row(
                f"slice {lo} {hi}",
                f"show (Array.slice {lit(lo)} {lit(hi)} three)",
                show(sliced(lo, hi, THREE)),
            )
    for i in INDICES:
        row(
            f"setMany {i} [7,8]",
            f"show (Array.setMany {lit(i)} [ 7, 8 ] three)",
            show(spliced(i, 2, [7, 8], THREE)),
        )
        row(
            f"insertMany {i} [7,8]",
            f"show (Array.insertMany {lit(i)} [ 7, 8 ] three)",
            show(spliced(i, 0, [7, 8], THREE)),
        )
    for n in COUNTS:
        row(
            f"takeFirst {n}",
            f"show (Array.takeFirst {lit(n)} three)",
            # none for a count below zero (Dnene78), where a slice to n
            # would read the negative end from the end
            show([] if n < 0 else sliced(0, n, THREE)),
        )
        row(
            f"takeLast {n}",
            f"show (Array.takeLast {lit(n)} three)",
            # all of it for a count past the length (Dnene77), where a
            # slice from len - n would read the negative start from the end
            show(THREE if n > len(THREE) else sliced(len(THREE) - n, len(THREE), THREE)),
        )
        row(
            f"dropFirst {n}",
            f"show (Array.dropFirst {lit(n)} three)",
            # all of it for a count below zero (Dnene78)
            show(THREE if n < 0 else sliced(n, len(THREE), THREE)),
        )
        row(
            f"dropLast {n}",
            f"show (Array.dropLast {lit(n)} three)",
            # none of it for a count past the length (Dnene77)
            show([] if n > len(THREE) else sliced(0, len(THREE) - n, THREE)),
        )

    # The rest of the module's edges, which are not about an index.
    row("get 0 of empty", "maybe (Array.get 0 [])", maybe(at(0, [])))
    row("first of empty", "maybe (Array.first [])", maybe(at(0, [])))
    row("last of empty", "maybe (Array.last [])", maybe(at(-1, [])))
    row(
        "popFirst of empty",
        """when Array.popFirst [] is
                Just _ ->
                    "something"

                Nothing ->
                    "-"
        """.strip(),
        "-",
    )
    row(
        "findFirst that matches nothing",
        """when Array.findFirst (\\x -> x > 100) three is
                Just _ ->
                    "something"

                Nothing ->
                    "-"
        """.strip(),
        "-",
    )
    row(
        "findLast that matches the first",
        """when Array.findLast (\\x -> x < 20) three is
                Just found ->
                    String.fromInt found.index ++ ":" ++ String.fromInt found.value

                Nothing ->
                    "-"
        """.strip(),
        "0:10",
    )
    row("flatten of empties", "show (Array.flatten [ [], [], [ 1 ], [] ])", show([1]))
    row("intersperse of one", "show (Array.intersperse 0 [ 1 ])", show([1]))
    row("intersperse of none", "show (Array.intersperse 0 [])", show([]))
    row("map2 of unequal lengths", "show (Array.map2 (+) [ 1, 2, 3 ] [ 10, 20 ])", show([11, 22]))
    row(
        "map3 of unequal lengths",
        "show (Array.map3 (\\a b c -> a + b + c) [ 1, 2, 3 ] [ 10, 20 ] [ 100, 200, 300, 400 ])",
        show([111, 222]),
    )
    row("prepend", "show (Array.prepend [ 1 ] [ 2 ])", show([1, 2]))
    row("append", "show (Array.append [ 1 ] [ 2 ])", show([2, 1]))
    row("range 3 6", "show (Array.range 3 6)", show([3, 4, 5, 6]))
    row("range 3 3", "show (Array.range 3 3)", show([3]))
    row("range 6 3", "show (Array.range 6 3)", show([]))
    row("initialize 3 from 5", "show (Array.initialize 3 5 identity)", show([5, 6, 7]))
    row("repeat 3", "show (Array.repeat 3 7)", show([7, 7, 7]))

    # A sort keeps the order of equal keys, and `sortWith` is the one the other
    # two are written over.
    # The key is `x // 3` rather than `modBy 3 x`: `modBy` is not a default
    # import in stock 0.6.6, and stock is this case's oracle.
    tagged = [(x // 3, i) for i, x in enumerate([5, 4, 3, 2, 1, 0, 8, 7, 6])]
    stable = [tag for _, tag in sorted(tagged, key=lambda pair: pair[0])]
    row(
        "sortWith keeps the order of equal keys",
        """show (Array.map (\\r -> r.tag) (Array.sortWith (\\a b -> compare a.key b.key) (Array.indexedMap (\\i x -> { key = x // 3, tag = i }) [ 5, 4, 3, 2, 1, 0, 8, 7, 6 ])))""",
        show(stable),
    )
    row("sort of duplicates", "show (Array.sort [ 3, 1, 3, 1, 2 ])", show(sorted([3, 1, 3, 1, 2])))
    row(
        "sortBy a key with ties",
        "show (Array.sortBy (\\x -> x // 3) [ 5, 4, 3, 2, 1, 0 ])",
        show(sorted([5, 4, 3, 2, 1, 0], key=lambda x: x // 3)),
    )

    # D330 (`m1b-arr-prim.md` §AR17): a sort first asks whether the array is
    # already in order and hands it back if it is, and `sortBy` sorts its keys
    # computed once. These are the inputs that path takes, and the one that
    # scans to the last element before it finds a descent.
    row("sort of an ordered array with ties", "show (Array.sort [ 1, 2, 2, 3, 3, 3 ])", show([1, 2, 2, 3, 3, 3]))
    row("sort of an ordered array but its last", "show (Array.sort [ 1, 2, 3, 4, 0 ])", show(sorted([1, 2, 3, 4, 0])))
    ordered_by_key = [0, 2, 1, 5, 4, 3]
    row(
        "sortBy on input already ordered by the key",
        "show (Array.sortBy (\\x -> x // 3) [ 0, 2, 1, 5, 4, 3 ])",
        show(sorted(ordered_by_key, key=lambda x: x // 3)),
    )
    row(
        "sortWith flipped on a descending array with ties",
        "show (Array.sortWith (\\a b -> compare b a) [ 5, 4, 4, 1 ])",
        show(sorted([5, 4, 4, 1], reverse=True)),
    )
    return out


HEADER = '''module Case exposing (results)

{-| `Array`'s index rules, which live in `.at()`, `.with()`, `.toSpliced()` and
`.slice()` today and become Geng under D239 (`m1b-arr-prim.md` §AR3).

A negative index counts from the end, an index past either end clamps for a
splice and answers `Nothing` or the array unchanged for a read or a write, a
slice whose bounds cross is empty, and a splice removes no more than is there.
None of that was written down anywhere but in those four methods, and none of it
was in the corpus: this case is recorded against the kernel, before the port
replaces it, so that the Geng version has something to be held to.

Generated by `scripts/array-edges.py`, which also computes `expected.txt` from
the rules rather than from a run (D68). Do not edit by hand.
-}


three : Array Int
three =
    [ 10, 20, 30 ]


show : Array Int -> String
show array =
    String.fromInt (Array.length array)
        ++ " ["
        ++ String.join "," (Array.map String.fromInt array)
        ++ "]"


maybe : Maybe Int -> String
maybe m =
    when m is
        Just value ->
            String.fromInt value

        Nothing ->
            "-"


results : Array { name : String, value : String }
results =
'''


def render() -> tuple[str, str]:
    table = rows()
    lines = []
    for i, (name, expr, _) in enumerate(table):
        lead = "    [ " if i == 0 else "    , "
        lines.append(f'{lead}{{ name = "{name}"\n      , value = {expr}\n      }}')
    source = HEADER + "\n".join(lines) + "\n    ]\n"
    expected = "".join(f"{name} = {value}\n" for name, _, value in table)
    return source, expected


def main() -> int:
    source, expected = render()
    check = "--check" in sys.argv
    files = {CASE / "src" / "Case.geng": source, CASE / "expected.txt": expected}
    stale = [p for p, text in files.items() if not p.exists() or p.read_text() != text]
    if check:
        for p in stale:
            print(f"stale: {p.relative_to(REPO)}")
        print(f"{len(rows())} rows, {len(stale)} file(s) stale")
        return 1 if stale else 0
    for p, text in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    print(f"{len(rows())} rows written to {CASE.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
