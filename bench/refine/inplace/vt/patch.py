#!/usr/bin/env python3
"""Copy puritty's `vt` to DEST with its three folds that set an array an
element at a time written over a builder instead (geng-lang
`m4-refine-wrap.md` §WR39.7): `invert`'s folds over a row's cells and the
screen's rows, `paintCells`' fold over a row, and `composePane`'s fold over
the screen's rows. Each array becomes a builder where its loop starts and an
array where it ends, which is what a pass writing `Array.set` in place would
make of the loop.

    ./patch.py VT DEST
"""

import shutil
import sys
from pathlib import Path


def swap(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        sys.exit(f"!! not found once: {old[:80]!r}")
    return text.replace(old, new)


def main() -> int:
    src, dest = Path(sys.argv[1]), Path(sys.argv[2])
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("tests", ".geng*", "geng-stuff"))
    p = dest / "src" / "Vt.geng"
    s = p.read_text()

    # invert: the screen's rows and each row's cells as builders
    s = swap(s, "            start =\n                { rows = Array.map (\\r -> r.cells ++ Array.repeat (cols - Array.length r.cells) (Int64.fromInt 0)) read.rows, styles = t.styles }",
             "            start =\n                { rows = Builder.fromArray (Array.map (\\r -> r.cells ++ Array.repeat (cols - Array.length r.cells) (Int64.fromInt 0)) read.rows), styles = t.styles }")
    s = swap(s, "                        when Array.get sp.row acc.rows is\n                            Just cells ->",
             "                        when Builder.get sp.row acc.rows is\n                            Just cells ->")
    s = swap(s, "                                                when Array.get x a.cells is",
             "                                                when Builder.get x a.cells is")
    s = swap(s, "{ cells = Array.set x (Bitwise.or (styleBits interned.id) (Bitwise.and (Bitwise.complement (styleBits 0xFFFF)) c)) a.cells, styles = interned.styles }",
             "{ cells = Builder.set x (Bitwise.or (styleBits interned.id) (Bitwise.and (Bitwise.complement (styleBits 0xFFFF)) c)) a.cells, styles = interned.styles }")
    s = swap(s, "                                            { cells = cells, styles = acc.styles }",
             "                                            { cells = Builder.fromArray cells, styles = acc.styles }")
    s = swap(s, "                                { rows = Array.set sp.row turned.cells acc.rows, styles = turned.styles }",
             "                                { rows = Builder.set sp.row (Builder.toArray turned.cells) acc.rows, styles = turned.styles }")
    s = swap(s, "writeRows (Array.map (\\cells -> { cells = cells, wrapped = False, prompt = 0 }) done.rows) 0 0 t.rows t.screen, styles = done.styles }",
             "writeRows (Array.map (\\cells -> { cells = cells, wrapped = False, prompt = 0 }) (Builder.toArray done.rows)) 0 0 t.rows t.screen, styles = done.styles }")

    # paintCells: the row as a builder
    s = swap(s, """                        , cells = acc.cells |> Array.set acc.x (Int64.fromInt (Bitwise.or wideHead cp)) |> Array.set (acc.x + 1) (Int64.fromInt wideTail)""",
             """                        , cells = acc.cells |> Builder.set acc.x (Int64.fromInt (Bitwise.or wideHead cp)) |> Builder.set (acc.x + 1) (Int64.fromInt wideTail)""")
    s = swap(s, "                        { x = acc.x + 1, cells = Array.set acc.x (Int64.fromInt cp) acc.cells }",
             "                        { x = acc.x + 1, cells = Builder.set acc.x (Int64.fromInt cp) acc.cells }")
    s = swap(s, "                { x = col, cells = mended }\n                points\n    in\n    written.cells",
             "                { x = col, cells = Builder.fromArray mended }\n                points\n    in\n    Builder.toArray written.cells")

    # composePane: the screen's rows as a builder
    s = swap(s, "                    target =\n                        Maybe.withDefault [] (Array.get ty a.rows)",
             "                    target =\n                        Maybe.withDefault [] (Builder.get ty a.rows)")
    s = swap(s, "                { rows = Array.set ty (Array.setMany px moved.cells target |> Array.takeFirst cols) a.rows",
             "                { rows = Builder.set ty (Array.setMany px moved.cells target |> Array.takeFirst cols) a.rows")
    s = swap(s, "        )\n        acc\n        read.rows\n",
             "        )\n        { rows = Builder.fromArray acc.rows, styles = acc.styles, clusters = acc.clusters }\n        read.rows\n        |> (\\done -> { rows = Builder.toArray done.rows, styles = done.styles, clusters = done.clusters })\n")
    p.write_text(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
