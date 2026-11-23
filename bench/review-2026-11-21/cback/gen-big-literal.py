#!/usr/bin/env python3
"""gen-big-literal.py N > t8/src/Main.geng

A function answering an N-row record literal, called 100 times with allocation
between the calls (docs/review-2026-11-21.md, finding N1). Built natively,
N = 4000 prints "wrong tables: 0 of 100"; N = 4200 or 6000 corrupts the heap.
"""
import sys

n = int(sys.argv[1]) if len(sys.argv) > 1 else 6000

HEAD = """module Main exposing (main)

import Console
import Task exposing (Task)


type alias Row =
    { a : Int, b : String }


table : {} -> Array Row
table _ =
"""

TAIL = """

churn : Int -> Int -> Int
churn n acc =
    if n == 0 then
        acc

    else
        churn (n - 1) (acc + String.count (String.fromInt n ++ "x"))


sum : Array Row -> Int
sum rows =
    Array.foldl (\\r acc -> acc + r.a + String.count r.b) 0 rows


loop : Int -> Int -> Int
loop n bad =
    if n == 0 then
        bad

    else
        let
            t =
                table {}

            junk =
                churn 50000 0
        in
        if sum t + junk - junk == EXPECTED then
            loop (n - 1) bad

        else
            loop (n - 1) (bad + 1)


main : Task Never {}
main =
    Console.write ("wrong tables: " ++ String.fromInt (loop 100 0) ++ " of 100\\n")
"""

rows = ",\n".join('    { a = %d, b = "s%d" }' % (i, i) for i in range(n))
expected = sum(i + len("s%d" % i) for i in range(n))
print(HEAD + "    [ " + rows.lstrip() + "\n    ]\n" + TAIL.replace("EXPECTED", str(expected)), end="")
