# §FD14: writes corpus/accept/float-fdlibm (D395) from choose.py's inputs --
# every edge of the C any input reaches -- 25 seeded draws per function from
# runtimes.sh's sweep, and for atan2 and pow 20 of the inputs where V8's Math
# differs from fdlibm, with each expected value StrictMath's, printed as
# the decimal of its bits, or `nan`. Needs branches.sh to have run.
import os, random, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
work = os.path.join(here, "work")
case = os.path.join(here, "..", "..", "corpus", "accept", "float-fdlibm")
random.seed(20260923)
# (row label, Geng expression, StrictMathDriver mode, which sweep, arity)
FUNS = [
    ("sin", "Math.sin", "sin", "unary", 1),
    ("cos", "Math.cos", "cos", "unary", 1),
    ("tan", "Math.tan", "tan", "unary", 1),
    ("asin", "Math.asin", "asin", "unary", 1),
    ("acos", "Math.acos", "acos", "unary", 1),
    ("atan", "Math.atan", "atan", "unary", 1),
    ("atan2", "Math.atan2", "atan2", "binary", 2),
    ("logBase 2", "(Math.logBase 2)", "logBase2", "unary", 1),
    ("logBase 10", "(Math.logBase 10)", "log10", "unary", 1),
    ("^", "(^)", "pow", "binary", 2),
]
CHOSEN = {"logBase2": "log", "log10": "log10"}


def isnan(h):
    v = int(h, 16)
    return (v >> 52) & 0x7FF == 0x7FF and v & ((1 << 52) - 1) != 0


rows, geng = [], []
for label, expr, mode, sweep, arity in FUNS:
    chosen = open(os.path.join(work, "branches", "chosen." + CHOSEN.get(mode, mode))).read().split()
    chosen = [" ".join(chosen[i:i + arity]) for i in range(0, len(chosen), arity)]
    pool = [l for l in open(os.path.join(work, sweep + ".txt")).read().split("\n") if l]
    # where V8's Math differs from fdlibm (§FD2), so that a JavaScript backend
    # substituting its host fails more than a row or two
    v8 = []
    if mode in ("atan2", "pow"):
        j = open(os.path.join(work, "j." + mode)).read().split()
        n = open(os.path.join(work, "n." + mode)).read().split()
        v8 = [inp for inp, a, b in zip(pool, j, n) if a != b and not (isnan(a) and isnan(b))]
        v8 = random.sample(v8, 20)
    inputs = list(dict.fromkeys(chosen + random.sample(pool, 25) + v8))
    out = subprocess.run(["java", "-cp", work, "StrictMathDriver", mode], input="\n".join(inputs) + "\n",
                         capture_output=True, text=True, check=True).stdout.split()
    for inp, res in zip(inputs, out):
        rows.append(f"{label} {inp} = {'nan' if isnan(res) else int(res, 16)}")
    name = label.replace(" ", "").replace("^", "pow") + "Inputs"
    lines = []
    for i in range(0, len(inputs), 4):
        lines.append(", ".join(f'"{x}"' for x in inputs[i:i + 4]))
    geng.append((label, expr, name, arity, lines))

os.makedirs(os.path.join(case, "src"), exist_ok=True)
open(os.path.join(case, "expected.txt"), "w").write("\n".join(rows) + "\n")

src = ['''module Case exposing (results)

{-| The ten functions A9 ports from fdlibm, over inputs that take every edge
of fdlibm's C that any of about 900,000 inputs takes (D395, `m2-fdlibm.md`
§FD14), 25 more per function drawn from the sweep, and for `atan2` and `^` 20
where V8's `Math` differs from fdlibm (§FD2). Every expected value
is Java's `StrictMath`, which is specified to be fdlibm and which agreed with
fdlibm's C on all 202,000 answers `bench/fdlibm/runtimes.sh` asked of both.

Each input is given by its bits, so no parser stands between the case and the
value, and each answer is printed as the decimal of its bits, so a last-bit
difference is a different line. A NaN prints `nan`: fdlibm's is negative on
x86 and the BEAM has one NaN with no sign to carry (`warts.md` A1), and the
sign of a NaN is no part of A9.

`Math` exposes `logBase`, not `log`, so `log`'s inputs are rows of
`logBase 2`, whose expected value is `StrictMath.log(x) / StrictMath.log(2)`:
the division is correctly rounded, so Java computes what Geng does.

`bench/fdlibm/gen-case.py` wrote this file and `expected.txt`.
-}

import Math
import UInt64


hexDigit : Char -> UInt64
hexDigit c =
    let
        n =
            Char.toCode c
    in
    if n <= 57 then
        UInt64.fromInt (n - 48)

    else
        UInt64.fromInt (n - 87)


fromHex : String -> Float
fromHex text =
    Math.fromBits (String.foldl (\\c acc -> acc * 16 + hexDigit c) 0 text)


shown : Float -> String
shown r =
    if isNaN r then
        "nan"

    else
        String.fromUInt64 (Math.toBits r)


unary : String -> (Float -> Float) -> Array String -> Array { name : String, value : String }
unary label f inputs =
    Array.map (\\h -> { name = label ++ " " ++ h, value = shown (f (fromHex h)) }) inputs


binary : String -> (Float -> Float -> Float) -> Array String -> Array { name : String, value : String }
binary label f inputs =
    Array.map
        (\\pair ->
            let
                x =
                    String.slice 0 16 pair

                y =
                    String.slice 17 33 pair
            in
            { name = label ++ " " ++ pair, value = shown (f (fromHex x) (fromHex y)) }
        )
        inputs


results : Array { name : String, value : String }
results =
    Array.flatten
        [ ''']
calls = []
for label, expr, name, arity, lines in geng:
    calls.append(f'{"unary" if arity == 1 else "binary"} "{label}" {expr} {name}')
src.append("\n        , ".join(calls))
src.append("\n        ]\n")
for label, expr, name, arity, lines in geng:
    src.append(f"\n\n{name} : Array String\n{name} =\n    [ " + "\n    , ".join(lines) + "\n    ]\n")
open(os.path.join(case, "src", "Case.geng"), "w").write("".join(src))
open(os.path.join(case, "case.json"), "w").write('''{
    "title": "The ten functions A9 ports from fdlibm answer StrictMath's bits on every edge of fdlibm's C",
    "backs": "arithmetic.md A9; m2-fdlibm.md §FD14; D395",
    "spec": "docs/m2-fdlibm.md",
    "requires": ["sized-numeric-types"]
}
''')
print(len(rows), "rows")
