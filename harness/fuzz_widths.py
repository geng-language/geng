"""`fuzz.py`'s part `widths`: proofs about arithmetic, bits and conversions at
every integer type, held to what the program answers.

`sound` evaluates what was proved with a model of `Int` of its own. There are
nine integer types more, each with its own division, shifts and conversions, and
a second model of them here could repeat a mistake of the checker's. So the
program is the model: random functions are built with no claim, run at ordinary
arguments and at the types' ends, and what they answer is printed. A claim is
made of what a function answered at some of them, the checker is asked for it,
and one it proves must be so of every answer printed."""

from __future__ import annotations

import random
import re

# Each type's least and greatest, `BigInt`'s none.
RANGE = {
    "Int8": (-(2**7), 2**7 - 1), "UInt8": (0, 2**8 - 1), "Int16": (-(2**15), 2**15 - 1), "UInt16": (0, 2**16 - 1), "Int": (-(2**31), 2**31 - 1),
    "UInt32": (0, 2**32 - 1), "Int64": (-(2**63), 2**63 - 1), "UInt64": (0, 2**64 - 1), "BigInt": (-(2**100), 2**100),
}  # fmt: skip
SMALL = ["Int8", "UInt8", "Int16", "UInt16"]
SHOWN = {"Int": "String.fromInt", "UInt32": "String.fromUInt32", "Int64": "String.fromInt64", "UInt64": "String.fromUInt64", "BigInt": "BigInt.toString", **{t: f"String.fromInt << {t}.toInt" for t in SMALL}}
# A type to another: what is written before the value.
TURNS: dict[tuple[str, str], list[str]] = {
    ("UInt32", "Int"): ["UInt32.toInt", "UInt32.toIntWrap"],
    ("Int64", "Int"): ["Int64.toInt", "Int64.toIntWrap"],
    ("UInt64", "Int"): ["UInt64.toInt", "UInt64.toIntWrap"],
    ("Int", "Int64"): ["Int64.fromInt"],
    ("UInt32", "Int64"): ["Int64.fromUInt32"],
    ("UInt64", "Int64"): ["Int64.fromUInt64", "Int64.fromUInt64Wrap"],
    ("Int", "UInt32"): ["UInt32.fromInt", "UInt32.fromIntWrap"],
    ("Int64", "UInt32"): ["UInt32.fromInt64", "UInt32.fromInt64Wrap"],
    ("UInt64", "UInt32"): ["UInt32.fromUInt64", "UInt32.fromUInt64Wrap"],
    ("Int", "UInt64"): ["UInt64.fromInt", "UInt64.fromIntWrap"],
    ("UInt32", "UInt64"): ["UInt64.fromUInt32"],
    ("Int64", "UInt64"): ["UInt64.fromInt64", "UInt64.fromInt64Wrap"],
    ("Int", "BigInt"): ["BigInt.fromInt"],
    ("Int64", "BigInt"): ["BigInt.fromInt64"],
    ("BigInt", "Int"): ["Maybe.withDefault 0 <| BigInt.toInt"],
    ("BigInt", "Int64"): ["Maybe.withDefault 0 <| BigInt.toInt64"],
    **{(t, "Int"): [f"{t}.toInt"] for t in SMALL},
    **{("Int", t): [f"{t}.fromInt", f"{t}.fromIntWrap", f"Maybe.withDefault 1 <| {t}.fromIntChecked"] for t in SMALL},
}


def literal(n: int) -> str:
    return str(n) if n >= 0 else f"({n})"


class Maker:
    def __init__(self, r: random.Random) -> None:
        self.r = r
        self.a, self.b = r.choice(list(RANGE)), r.choice(list(RANGE))
        self.points = {v: self.ends(t) for v, t in (("a", self.a), ("b", self.b))}

    def ends(self, t: str) -> list[int]:
        """Ordinary values of T, then those at its ends and other types'."""
        low, high = RANGE[t]
        near = [n for n in (0, 1, 2, 3, 5, 8, 13, -1, -2, -3, -7) if low <= n <= high]
        edges = {low, low + 1, low + 2, high, high - 1, high // 2, high // 2 + 1}
        edges |= {s * 2**k + d for k in (3, 5, 7, 8, 15, 16, 31, 32, 33, 53, 63, 64) for d in (-1, 0, 1) for s in (1, -1)}
        edges = [n for n in edges if low <= n <= high and n not in near]
        self.r.shuffle(edges)
        must = [n for n in (low, high) if n not in near]
        more = [self.r.randint(low, high) for _ in range(2)] + [self.r.randint(max(low, -500), min(high, 500)) for _ in range(2)]
        return near + must + [n for n in edges if n not in must][:9] + more

    def constant(self, t: str) -> int:
        low, high = RANGE[t]
        n = self.r.choice([0, 1, 1, 2, 3, 4, 7, 10, 15, 16, 31, 100, 127, 128, 255, 256, 4095, 65535, 65536, 2**31 - 1, 2**31, 2**32 - 1, 2**32, 2**63 - 1, low, high, high // 2, -1, -1, -2, -3, -8, -128])
        return n if low <= n <= high else self.r.choice([1, 2, 3, 7, high])

    def shift(self, t: str) -> str:
        r = self.r
        if r.random() < 0.85:
            return literal(r.choice([0, 1, 1, 2, 3, 4, 7, 8, 12, 15, 16, 24, 31] + ([32, 33, 48, 63, 64] if "64" in t or t == "BigInt" else [32, 40, -1])))
        return "a" if self.a == "Int" and t != "BigInt" else "(modBy 40 a)" if self.a == "Int" else "5"

    def expression(self, t: str, depth: int) -> str:
        r = self.r
        if depth <= 0 or r.random() < 0.12:
            here = [v for v, vt in (("a", self.a), ("b", self.b)) if vt == t]
            if here and r.random() < 0.85:
                return r.choice(here)
            if r.random() < 0.8:
                for v, vt in r.sample([("a", self.a), ("b", self.b)], 2):
                    if (vt, t) in TURNS:
                        return self.turned(vt, t, v)
                    if (vt, "Int") in TURNS and ("Int", t) in TURNS:
                        return self.turned("Int", t, self.turned(vt, "Int", v))
            return literal(self.constant(t))
        one = lambda: self.expression(t, depth - 1)  # noqa: E731
        by = lambda: literal(self.constant(t)) if r.random() < 0.75 else self.expression(t, depth - 1)  # noqa: E731
        how = r.randrange(16)
        if how < 3:
            return f"({one()} {r.choice('+-')} {by()})"
        if how == 3:
            return f"({one()} * {literal(self.constant(t)) if t != 'BigInt' else r.choice(['2', '3', '256', '(-1)'])})"
        if how == 4 and t != "BigInt":
            return f"({one()} // {by()})"
        if how == 5 and t != "BigInt":
            return f"({r.choice(['modBy', 'modBy', 'remainderBy'])} {by()} {one()})"
        if how == 6:
            return f"({r.choice(['min', 'max'])} {one()} {by()})"
        if how == 7:
            return f"(clamp {literal(self.constant(t))} {literal(self.constant(t))} {one()})"
        module = "BigInt" if t == "BigInt" else "Bitwise"
        if how in (8, 9):
            return f"({module}.{r.choice(['and', 'and', 'or', 'xor'])} {by()} {one()})"
        if how in (10, 11):
            return f"({module}.{r.choice(['shiftLeftBy', 'shiftRightBy', 'shiftRightZfBy' if t != 'BigInt' else 'maskTo', 'shiftRightBy' if t != 'BigInt' else 'toSigned'])} {self.shift(t)} {one()})"
        if how == 12:
            return f"({module}.complement {one()})"
        if how == 13:
            if t == "Int" and r.random() < 0.3:
                other = r.choice([self.a, self.b])
                if other != "BigInt":
                    # its type said: nothing else says a literal's
                    return f"(Bitwise.popCount ({self.expression(other, depth - 1)} : {other}))"
            if t == "BigInt":
                return f"(BigInt.abs {one()})"
            return f"({one()} ^ {r.choice([0, 1, 2, 3])})" if r.random() < 0.3 else f"(negate {one()})" if RANGE[t][0] < 0 else one()
        if how == 14:
            other = r.choice([s for s, to in TURNS if to == t] or [t])
            return self.turned(other, t, self.expression(other, depth - 1)) if other != t else one()
        same = r.choice([self.a, self.b])
        return f"(if ({self.expression(same, 1)} : {same}) {r.choice(['<', '<=', '>', '>=', '==', '/='])} {literal(self.constant(same)) if r.random() < 0.5 else self.expression(same, 0)} then {one()} else {one()})"

    def turned(self, t: str, to: str, value: str) -> str:
        return f"({self.r.choice(TURNS[t, to])} {value})"

    # What an argument may be required to be: its text and its value.

    def need(self, v: str, t: str):
        r = self.r
        low, high = RANGE[t]
        k = max(low, min(high, r.choice([0, 0, 1, 3, 10, 100, 127, 255, 1000, 65535, 2**31 - 1])))
        return r.choice([
            None, None,
            (f"{literal(k)} <= {v}", lambda x: k <= x),
            (f"{v} <= {literal(k)}", lambda x: x <= k),
            (f"0 <= {v} && {v} <= {literal(k)}", lambda x: 0 <= x <= k),
            (f"{v} /= {literal(k)}", lambda x: x != k),
        ])  # fmt: skip

    def program(self, functions: int) -> str:
        """Functions with no claim, and what each answers at every point."""
        self.made = []
        for i in range(functions):
            t = self.r.choice([self.a, self.b, self.a, self.b, "Int", self.r.choice(list(RANGE))])
            body = self.expression(t, self.r.choice([1, 1, 2, 2, 3]))
            self.made.append({"name": f"f{i}", "type": t, "body": body, "needs": {v: self.need(v, vt) for v, vt in (("a", self.a), ("b", self.b))}})
        text = f"module Main exposing (main)\n{self.imports()}import Console\nimport String\nimport Task exposing (Task)\n\n\n"
        for f in self.made:
            text += f"{f['name']} : {self.a} -> {self.b} -> {f['type']}\n{f['name']} {self.names(f)} =\n    {f['body']}\n\n\n"
        text += f"firsts : Array {self.a}\nfirsts =\n    [ {', '.join(map(literal, self.points['a']))} ]\n\n\nseconds : Array {self.b}\nseconds =\n    [ {', '.join(map(literal, self.points['b']))} ]\n\n\n"
        text += f"every : ({self.a} -> {self.b} -> String) -> String\nevery one =\n    String.join \" \" (Array.mapAndFlatten (\\a -> Array.map (\\b -> one a b) seconds) firsts) ++ \"\\n\"\n\n\n"
        text += "main : Task Never {}\nmain =\n    Console.write\n        (" + "\n            ++ ".join(f"every (\\a b -> ({SHOWN[f['type']]}) ({f['name']} a b))" for f in self.made) + "\n        )\n"
        return text

    def imports(self) -> str:
        return "\nimport Array exposing (Array)\nimport BigInt\nimport Bitwise\nimport Int16\nimport Int64\nimport Int8\nimport UInt16\nimport UInt32\nimport UInt64\nimport UInt8\n"

    def names(self, f: dict) -> str:
        return " ".join(v if re.search(rf"\b{v}\b", f["body"]) else "_" for v in "ab")

    def answers(self, printed: str) -> bool:
        """What was printed, taken in: each function's (a, b, answer)s."""
        rows = printed.strip("\n").split("\n")
        if len(rows) != len(self.made):
            return False
        for f, row in zip(self.made, rows):
            pairs = [(a, b) for a in self.points["a"] for b in self.points["b"]]
            values = row.split(" ")
            if len(values) != len(pairs):
                return False
            fits = lambda a, b, needs=f["needs"]: all(needs[v] is None or needs[v][1](x) for v, x in (("a", a), ("b", b)))  # noqa: E731
            f["all"] = [(a, b, int(v)) for (a, b), v in zip(pairs, values) if fits(a, b)]
        return True

    def claims(self) -> str:
        """The module with a claim of each function's answer."""
        r = self.r
        self.claimed = []
        for f in self.made:
            ordinary = [s for s in f["all"] if abs(s[0]) <= 13 and abs(s[1]) <= 13]
            for wide in r.sample([False, True, True], 2):
                seen = f["all"] if wide else ordinary
                if len(seen) < 4:
                    continue
                low, high = min(s[2] for s in seen), max(s[2] for s in seen)
                same = lambda t: t == f["type"]  # noqa: B023, E731
                ways = [(f"{literal(low)} <= r", lambda a, b, v, low=low: low <= v), (f"r <= {literal(high)}", lambda a, b, v, high=high: v <= high)]
                ways += [(f"{x[0]} && {y[0]}", lambda a, b, v, low=low, high=high: low <= v <= high) for x, y in [ways[:2]]]
                shapes = []
                for name, t, at in (("a", self.a, 0), ("b", self.b, 1)):
                    if not same(t):
                        continue
                    for sign, holds in (("==", int.__eq__), ("<=", int.__le__), (">=", int.__ge__), ("<", int.__lt__), ("/=", int.__ne__)):
                        shapes.append((f"r {sign} {name}", lambda a, b, v, at=at, holds=holds: holds(v, (a, b)[at])))
                    k = self.constant(t)
                    up = min(abs(k), RANGE[t][1])
                    shapes += [(f"r == {name} + {literal(k)}", lambda a, b, v, at=at, k=k: v == (a, b)[at] + k), (f"r <= {name} + {up}", lambda a, b, v, at=at, up=up: v <= (a, b)[at] + up)]
                for m in (2, 3, 4, 8, 16, 256):
                    if m <= RANGE[f["type"]][1] and f["type"] != "BigInt":
                        for left in {seen[0][2] % m, 0}:
                            shapes.append((f"modBy {m} r == {left}", lambda a, b, v, m=m, left=left: v % m == left))
                if low <= RANGE[f["type"]][1]:
                    shapes.append((f"r == {literal(low)} || r == {literal(high)}", lambda a, b, v, low=low, high=high: v in (low, high)))
                ways += [s for s in shapes if all(s[1](*p) for p in seen)] * 2
                said, holds = r.choice(ways)
                needs = {v: n and n[0] for v, n in f["needs"].items()}
                name = f"g{len(self.claimed)}"
                types = [f"({v} : {t}{' where ' + needs[v] if needs[v] else ''})" if needs[v] or re.search(rf"\b{v}\b", said) else t for v, t in (("a", self.a), ("b", self.b))]
                self.claimed.append({"name": name, "said": said, "holds": holds, "of": f, "text": f"{name} : {types[0]} -> {types[1]} -> (r : {f['type']} where {said})\n{name} {self.names(f)} =\n    {f['body']}\n\n\n"})
        return self.module()

    def module(self) -> str:
        return f"module Main exposing ({', '.join(c['name'] for c in self.claimed) or 'none'})\n{self.imports()}\n\n" + "".join(c["text"] for c in self.claimed) + ("" if self.claimed else "none : Int\nnone =\n    0\n")

    def judged(self, refused: set[str]):
        """Each claim proved, with the first answer that makes it false."""
        for c in self.claimed:
            if c["name"] not in refused:
                wrong = next((p for p in c["of"]["all"] if not c["holds"](*p)), None)
                yield c, wrong and f"a = {wrong[0]}, b = {wrong[1]} answers {wrong[2]}, and `{c['said']}` is not so"
