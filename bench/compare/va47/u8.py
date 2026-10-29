"""m4-visiterm.md §VA47: PACK=points' pages written as bytes straight from the
ring's cells, into two `Array.Builder UInt8`, each made `Bytes` by the
patched core's `Bytes.fromUInt8s` (from-uint8s.patch).

usage: python3 -I u8.py HOT_GENG   (rewrites the file in place)

Each row's cells go once as UTF-8 into the text builder, and its extent and
style runs into the attribute builder, as `join`'s `PackPoints` and
`attrRuns` make them, so the pages are PACK=points' byte for byte.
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
                            packRows 0 rest s older.text older.runs
                    in
                    Joined
                        { text = Bytes.fromUInt8s (Builder.toArray both.text)
                        , attrs = Bytes.fromUInt8s (Builder.toArray both.runs)
                        }

"""
fns_at = "\npushPage : Page"
fns = """
{-| The rows in physical slots `p` to `stop`, each row's text appended to
`text` as UTF-8 and its extent and style runs to `runs`, as `join`'s
`PackPoints` and `attrRuns` make them. -}
packRows : Int -> Int -> Screen -> (moved text : Builder UInt8) -> (moved runs : Builder UInt8) -> { text : Builder UInt8, runs : Builder UInt8 }
packRows p stop s text runs =
    if p >= stop then
        { text = text, runs = runs }

    else
        let
            o =
                p * stride

            ext =
                Maybe.withDefault 0 (Builder.get (o + cols) s.cells)

            row =
                packCells o (o + ext) s text (Builder.pushLast (UInt8.fromInt ext) runs) 0 0
        in
        packRows (p + 1) stop s row.text row.runs


packCells : Int -> Int -> Screen -> (moved text : Builder UInt8) -> (moved runs : Builder UInt8) -> Int -> Int -> { text : Builder UInt8, runs : Builder UInt8 }
packCells i stop s text runs style count =
    if i >= stop then
        { text = text, runs = pushRun style count runs }

    else
        let
            c =
                Maybe.withDefault 0 (Builder.get i s.cells)

            st =
                Bitwise.shiftRightZfBy 22 c

            next =
                if Bitwise.and 0x200000 c /= 0 then
                    text

                else
                    pushUtf8 (textPoint c) text
        in
        if count > 0 && st == style then
            packCells (i + 1) stop s next runs style (count + 1)

        else if count > 0 then
            packCells (i + 1) stop s next (pushRun style count runs) st 1

        else
            packCells (i + 1) stop s next runs st 1


pushRun : Int -> Int -> (moved runs : Builder UInt8) -> Builder UInt8
pushRun style count runs =
    Builder.pushLast (UInt8.fromInt count) (Builder.pushLast (UInt8.fromInt style) runs)


pushUtf8 : Int -> (moved b : Builder UInt8) -> Builder UInt8
pushUtf8 cp b =
    if cp < 0x80 then
        Builder.pushLast (UInt8.fromInt cp) b

    else if cp < 0x800 then
        b
            |> Builder.pushLast (UInt8.fromInt (Bitwise.or 0xC0 (Bitwise.shiftRightZfBy 6 cp)))
            |> Builder.pushLast (UInt8.fromInt (Bitwise.or 0x80 (Bitwise.and 0x3F cp)))

    else if cp < 0x10000 then
        b
            |> Builder.pushLast (UInt8.fromInt (Bitwise.or 0xE0 (Bitwise.shiftRightZfBy 12 cp)))
            |> Builder.pushLast (UInt8.fromInt (Bitwise.or 0x80 (Bitwise.and 0x3F (Bitwise.shiftRightZfBy 6 cp))))
            |> Builder.pushLast (UInt8.fromInt (Bitwise.or 0x80 (Bitwise.and 0x3F cp)))

    else
        b
            |> Builder.pushLast (UInt8.fromInt (Bitwise.or 0xF0 (Bitwise.shiftRightZfBy 18 cp)))
            |> Builder.pushLast (UInt8.fromInt (Bitwise.or 0x80 (Bitwise.and 0x3F (Bitwise.shiftRightZfBy 12 cp))))
            |> Builder.pushLast (UInt8.fromInt (Bitwise.or 0x80 (Bitwise.and 0x3F (Bitwise.shiftRightZfBy 6 cp))))
            |> Builder.pushLast (UInt8.fromInt (Bitwise.or 0x80 (Bitwise.and 0x3F cp)))

"""
assert s.count(branch_at) == 1 and s.count(fns_at) == 1
s = s.replace(branch_at, branch + branch_at).replace(fns_at, fns + fns_at)
open(p, "w").write(s)
