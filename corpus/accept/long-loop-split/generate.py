#!/usr/bin/env python3
"""Writes src/Case.geng and expected.txt (`docs/m6-jvm.md` §JV30).

Three functions that tail-call each other, each a `when` of ARMS arms with a
loop's work in every one, and each taking values of other shapes in another
order: too long for one method, with every arm going round again. The answer is
this program's own, from the same table.
"""
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS, ROUNDS, M = 60, 300, 1_000_003
random.seed(30)
NAMES = ["red", "green", "blue"]
# per arm: what k is multiplied and moved by, what is added to the long, the float's step, whether the text is changed, who is next
TABLE = {n: [(random.randrange(3, 999), random.randrange(1, 9999), random.randrange(1, 10**12), random.randrange(1, 64), i % 47 == 5, random.randrange(3)) for i in range(ARMS)] for n in NAMES}


def call(who: int, n: str, k: str, big: str, x: str, text: str) -> str:
    args = [[n, k, big, x, text], [text, big, n, x, k], [x, n, text, k, big]][who]
    return " ".join([NAMES[who], *(f"({a})" if " " in a else a for a in args)])


out = ["module Case exposing (results)", "", "import Int64", ""]
TYPES = {"n": "Int", "k": "Int", "big": "Int64", "x": "Float", "text": "String"}
for who, name in enumerate(NAMES):
    params = call(who, "n", "k", "big", "x", "text").split()[1:]
    out += ["", f"{name} : {' -> '.join(TYPES[p] for p in params)} -> String", f"{name} {' '.join(params)} =",
            "    if n <= 0 then", '        String.join " " [ String.fromInt k, String.fromInt64 big, String.fromFloat x, text ]', "", "    else", f"        when modBy {ARMS} k is"]
    for i, (mul, add, long, step, change, then) in enumerate(TABLE[name]):
        t = f'String.takeLast 12 (text ++ "{name[0]}{i}")' if change else "text"
        out += [f"            {i if i < ARMS - 1 else '_'} ->", "                let", "                    next =", f"                        modBy {M} (k * {mul} + {add})", "                in",
                f"                if modBy 7 next == {i % 7} then", "                    " + call((then + 1) % 3, "n - 1", f"modBy {M} (next + {i})", f"big + Int64.fromInt next", f"x + {step / 64}", t), "",
                "                else", "                    " + call(then, "n - 1", "next", f'Int64.fromInt (modBy 1000 next) + big', f"x - {step / 128}", t), ""]
    out.pop()
    out.append("")
out += ["", "results : Array { name : String, value : String }", "results =", f'    [ {{ name = "loop", value = red {ROUNDS} 1 (Int64.fromInt 0) 0.5 "" }} ]', ""]
(HERE / "src/Case.geng").write_text("\n".join(out))

who, k, big, x, text = 0, 1, 0, 0.5, ""
for _ in range(ROUNDS):
    i = k % ARMS
    mul, add, long, step, change, then = TABLE[NAMES[who]][i]
    new = (k * mul + add) % M
    if change:
        text = (text + f"{NAMES[who][0]}{i}")[-12:]
    if new % 7 == i % 7:
        who, k, big, x = (then + 1) % 3, (new + i) % M, big + new, x + step / 64
    else:
        who, k, big, x = then, new, big + new % 1000, x - step / 128
(HERE / "expected.txt").write_text(f"loop = {k} {big} {x!r} {text}\n" if x != int(x) else f"loop = {k} {big} {int(x)} {text}\n")
