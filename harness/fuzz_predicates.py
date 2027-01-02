"""`fuzz.py`'s part `predicates`: what a refinement says, and not what the code
under it does.

`sound` and `widths` make the code random and keep the refinement small. Here
the function answers `{}` and its refinement is random: sums, products,
divisions and bits of the arguments, whose values are integers of any size
(D809), so what is named for a type may be past it. The false proofs of
`docs/m4-lemmas.md` §LM61 were of these, but for a measure's. An argument is often held to one
value, where a proof of anything says that what the solver was told
contradicts itself.

The model here is the integers, and `Bitwise` on a value's low bits, which is
what the program's operation sees."""

from __future__ import annotations

import random
import re

from fuzz_widths import RANGE, literal

TYPES = [t for t in RANGE if t != "BigInt"]
NAMES = "abc"


def bits_of(t: str) -> int:
    low, high = RANGE[t]
    return (high - low).bit_length()


def held(t: str, n: int) -> int:
    """N as a value of T holds its low bits."""
    low, _ = RANGE[t]
    return (n - low) % 2 ** bits_of(t) + low


def count(n: int) -> int:
    return held("Int", n)


def truncated(n: int, d: int) -> int:
    q = abs(n) // abs(d) if d else 0
    return q if (n < 0) == (d < 0) else -q


def floored(t: str, d: int, n: int) -> int:
    # by -1 a signed type's least value is its own quotient (review R6)
    if d == -1 and RANGE[t][0] < 0 and n == RANGE[t][0]:
        return n
    return n // d if d else 0


def left(t: str, k: int, n: int) -> int:
    return held(t, n) if k < 1 else 0 if k >= bits_of(t) else held(t, held(t, n) << k)


def right(t: str, k: int, n: int) -> int:
    return held(t, n) >> max(0, min(k, bits_of(t)))


def right_zeros(t: str, k: int, n: int) -> int:
    return held(t, n) if k < 1 else held(t, (held(t, n) % 2 ** bits_of(t)) >> min(k, bits_of(t)))


def factors(text: str) -> int:
    """How many values an expression multiplies, as the compiler counts them:
    a refinement may have four (`NONLINEAR REFINEMENT`, m4-lemmas.md §LM37)."""
    if re.fullmatch(r"\(?-?\d+\)?", text):
        return 0
    depth = 0
    for at, c in enumerate(text):
        depth += (c == "(") - (c == ")")
        if depth == 1 and text[at : at + 3] in (" * ", " + ", " - "):
            x, y = factors(text[1:at]), factors(text[at + 3 : -1])
            return x + y if text[at + 1] == "*" else max(x, y)
    return 1


class Maker:
    def __init__(self, r: random.Random) -> None:
        self.r = r
        self.t = r.choice(TYPES)
        low, high = RANGE[self.t]
        n = bits_of(self.t)
        near = [0, 1, 2, 3, 7, -1, -2, -3]
        edges = [low, low + 1, high, high - 1, high // 2, high // 2 + 1, 2 ** (n // 2), 2 ** (n // 2) - 1, 2 ** (n // 2) + 1, -(2 ** (n // 2)), 2 ** (n - 2), low // 2]
        self.values = sorted({v for v in near + edges if low <= v <= high})

    def constant(self) -> int:
        return self.r.choice(self.values)

    def expression(self, depth: int):
        """An integer's text and its value, given what the arguments are."""
        r, t = self.r, self.t
        if depth <= 0 or r.random() < 0.15:
            if r.random() < 0.75:
                v = r.choice(NAMES)
                return v, lambda e: e[v]
            k = self.constant()
            return literal(k), lambda e: k
        how = r.randrange(13)
        xt, x = self.expression(depth - 1)
        yt, y = self.expression(depth - 1)
        if how < 2:
            return f"({xt} + {yt})", lambda e: x(e) + y(e)
        if how == 2:
            return f"({xt} - {yt})", lambda e: x(e) - y(e)
        if how == 3 and factors(xt) + factors(yt) <= 4:
            return f"({xt} * {yt})", lambda e: x(e) * y(e)
        if how == 3:
            return f"({xt} + {yt})", lambda e: x(e) + y(e)
        if how == 4:
            k = r.choice([v for v in self.values if v])
            return f"({xt} // {literal(k)})", lambda e: truncated(x(e), k)
        if how in (5, 6):
            return f"(modBy {xt} {yt})", lambda e: y(e) % x(e) if x(e) else y(e)
        if how == 7:
            return f"(divFloor {xt} {yt})", lambda e: floored(t, x(e), y(e))
        if how == 8:
            return f"(remainderBy {xt} {yt})", lambda e: y(e) - x(e) * truncated(y(e), x(e)) if x(e) else y(e)
        if how == 9:
            name, f = r.choice([("and", int.__and__), ("or", int.__or__), ("xor", int.__xor__)])
            return f"(Bitwise.{name} {xt} {yt})", lambda e: held(t, f(held(t, x(e)), held(t, y(e))))
        if how == 10:
            return f"(Bitwise.complement {xt})", lambda e: held(t, ~held(t, x(e)))
        name, f = r.choice([("shiftLeftBy", left), ("shiftRightBy", right), ("shiftRightZfBy", right_zeros)])
        k = r.choice([-1, 0, 1, 1, 2, 3, 7, 8, 15, 31, 32, 63, 64])
        return f"(Bitwise.{name} {literal(k)} {xt})", lambda e: f(t, count(k), x(e))

    def need(self, v: str):
        """What an argument is held to: mostly one value."""
        r = self.r
        k = self.constant()
        how = r.random()
        if how < 0.5:
            return f"{v} == {literal(k)}", lambda e: e[v] == k
        if how < 0.6:
            return f"{v} <= {literal(k)}", lambda e: e[v] <= k
        if how < 0.7:
            return f"{v} >= {literal(k)}", lambda e: e[v] >= k
        return None

    def claim(self):
        r = self.r
        needs = [self.need(v) for v in NAMES]
        # one in three asks the bit-blaster, which reads every atom as a word
        if r.random() < 0.35:
            v, w = r.choice(NAMES), r.choice(NAMES)
            k = r.choice([1, 2, 3, 5])
            # the two share a value with the rest, or the fact is not asked of
            bits = (f"Bitwise.and {v} {w} /= {literal(k)}", lambda e: held(self.t, e[v] & e[w]) != k)
            at = max(NAMES.index(v), NAMES.index(w))
            had = needs[at]
            needs[at] = bits if had is None else (f"{had[0]} && {bits[0]}", lambda e: had[1](e) and bits[1](e))
        points = [dict(zip(NAMES, (a, b, c))) for a in self.values for b in self.values for c in self.values]
        points = [p for p in points if all(n is None or n[1](p) for n in needs)]
        xt, x = self.expression(r.choice([1, 2, 2, 3]))
        # of literals alone it would be an `Int`, whatever the type here
        while not re.search(r"\b[abc]\b", xt):
            xt, x = self.expression(2)
        seen = [x(p) for p in points[:: max(1, len(points) // 60)]]
        low, high = RANGE[self.t]
        signs = {"<=": int.__le__, ">=": int.__ge__, "==": int.__eq__, "/=": int.__ne__}
        sign, k = r.choice(list(signs)), self.constant()
        # often what the values seen keep to, and the type's own ends
        if seen and r.random() < 0.6:
            sign, k = r.choice([("<=", max(seen)), (">=", min(seen)), ("<=", high), (">=", low), ("==", seen[0])])
            k = max(low, min(high, k))
        return needs, f"{xt} {sign} {literal(k)}", lambda e: signs[sign](x(e), k), points

    def module(self, claims: int) -> str:
        self.claimed = []
        text = ""
        for i in range(claims):
            needs, said, holds, points = self.claim()
            types = [f"({v} : {self.t}{' where ' + n[0] if n else ''})" for v, n in zip(NAMES, needs)]
            # a name no refinement reads is refused: each argument is read
            said = f"{said} || {' || '.join(f'{v} < {v}' for v in NAMES)}"
            one = f"f{i} : {' -> '.join(types)} -> (r : {{}} where {said})\nf{i} _ _ _ =\n    {{}}\n"
            self.claimed.append({"name": f"f{i}", "said": said, "holds": holds, "points": points, "text": one})
            text += f"\n\n{one}"
        return f"module Main exposing ({', '.join(c['name'] for c in self.claimed)})\n\nimport Bitwise\n" + text

    def judged(self, refused: set[str]):
        for c in self.claimed:
            if c["name"] not in refused:
                wrong = next((p for p in c["points"] if not c["holds"](p)), None)
                yield c, wrong and f"{', '.join(f'{v} = {n}' for v, n in wrong.items())}, and `{c['said']}` is not so"
