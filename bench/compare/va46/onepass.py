"""m4-visiterm.md §VA46: PACK=points made in one pass over the ring's slots.

usage: python3 -I onepass.py HOT_GENG   (rewrites the file in place)

Each row's cells go once into a builder of code points and its extent and
style runs into a builder of run bytes; the page is one `fromCodePoints` and
one encode of the run bytes. Its pages are PACK=points' byte for byte.
"""
import sys

p = sys.argv[1]
s = open(p).read()

branch_at = """                _ ->
                    join back.pack"""
branch = """                PackPoints ->
                    let
                        first =
                            phys s (0 - s.hist)

                        firstStop =
                            min s.size (first + pageRows)

                        rest =
                            pageRows - (firstStop - first)

                        older =
                            packRows first firstStop s (Builder.empty (pageRows * 8)) (Builder.empty (pageRows * 4))

                        both =
                            packRows 0 rest s older.cps older.runs
                    in
                    Joined
                        { text = Result.withDefault Bytes.empty (Bytes.fromCodePoints (Builder.toArray both.cps))
                        , attrs = Encode.encode (Encode.sequence (Array.map (\\v -> Encode.unsignedInt8 (UInt8.fromInt v)) (Builder.toArray both.runs)))
                        }

"""
fns_at = "\npushPage : Page"
fns = """
{-| The rows in physical slots `p` to `stop`, each row's text appended to
`cps` and its extent and style runs to `runs`, as `join`'s `PackPoints` and
`attrRuns` make them. -}
packRows : Int -> Int -> Screen -> (moved cps : Builder Int) -> (moved runs : Builder Int) -> { cps : Builder Int, runs : Builder Int }
packRows p stop s cps runs =
    if p >= stop then
        { cps = cps, runs = runs }

    else
        let
            o =
                p * stride

            ext =
                Maybe.withDefault 0 (Builder.get (o + cols) s.cells)

            row =
                packCells o (o + ext) s cps (Builder.pushLast ext runs) 0 0
        in
        packRows (p + 1) stop s row.cps row.runs


packCells : Int -> Int -> Screen -> (moved cps : Builder Int) -> (moved runs : Builder Int) -> Int -> Int -> { cps : Builder Int, runs : Builder Int }
packCells i stop s cps runs style count =
    if i >= stop then
        { cps = cps, runs = Builder.pushLast count (Builder.pushLast style runs) }

    else
        let
            c =
                Maybe.withDefault 0 (Builder.get i s.cells)

            st =
                Bitwise.shiftRightZfBy 22 c

            next =
                if Bitwise.and 0x200000 c /= 0 then
                    cps

                else
                    Builder.pushLast (textPoint c) cps
        in
        if count > 0 && st == style then
            packCells (i + 1) stop s next runs style (count + 1)

        else if count > 0 then
            packCells (i + 1) stop s next (Builder.pushLast count (Builder.pushLast style runs)) st 1

        else
            packCells (i + 1) stop s next runs st 1

"""
assert s.count(branch_at) == 1 and s.count(fns_at) == 1
s = s.replace(branch_at, branch + branch_at).replace(fns_at, fns + fns_at)
open(p, "w").write(s)
