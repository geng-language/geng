"""Recursions over trees and arrays, and measures that call themselves, for
the fuzz gate's part `recursion` (`docs/m4-lemmas.md` §LM66).

Each group is a recursive `@measure` or two of a tree or an `Int`, and a lemma
or function that recurs over one and promises something of them; or a function
over an array, of its length. What a promise says of a measure is its
definition in whole numbers, and what a function answers wraps, as the checker
has them. Calls are followed as `fuzz_recursion.py` says.
"""

from __future__ import annotations

import random

from fuzz_recursion import HIGH, LOW, POINTS, SIGNS, Long, Maker as Recursions, Run, Wrong, kept

TREE = """type Tree
    = Tip
    | Leaf Int
    | Node { left : Tree, value : Int, right : Tree }
"""


class Measure:
    """A measure, as what it is of each value."""

    def __init__(self, name: str, text: str, rule):
        self.name, self.text, self.rule = name, text, rule
        self.known: dict = {}

    def __call__(self, v, above: tuple = ()):
        if v in self.known:
            if self.known[v] is None:
                raise Long
            return self.known[v]
        if v in above:
            raise Wrong(f"`{self.name} {v}` is of itself, and never ends")
        if len(above) > 250:
            raise Long
        try:
            n = self.rule(v, lambda w: self(w, (*above, v)))
        except Long:
            if not above:
                self.known[v] = None
            raise
        self.known[v] = n
        return n


def tree(r: random.Random, depth: int):
    how = r.random()
    if depth and how < 0.6:
        return ("Node", tree(r, depth - 1), r.choice([-3, -1, 0, 1, 1, 2, 5, HIGH if r.random() < 0.1 else 3]), tree(r, depth - 1))
    return ("Leaf", r.choice([-4, -1, 0, 1, 2, 7, LOW, HIGH])) if how < 0.85 else ("Tip",)


class Maker(Recursions):
    def measure_of_tree(self, name: str) -> Measure:
        r = self.r
        tip = r.choice([0, 0, 0, 1, -1, 2])
        lt, leaf = r.choice([("1", lambda v: 1), ("0", lambda v: 0), ("v", lambda v: v), ("if v > 0 then\n                v\n\n            else\n                0", lambda v: max(v, 0))])
        parts = [("1", lambda v, m: 1), (f"{name} left", lambda v, m: m(v[1])), (f"{name} right", lambda v, m: m(v[3])), ("value", lambda v, m: v[2]), (f"2 * {name} left", lambda v, m: 2 * m(v[1]))]
        said = r.sample(parts, r.choice([1, 2, 3, 3]))
        shown = " + ".join(t for t, _ in said)
        used = [x for x in ("left", "value", "right") if x in shown]
        text = f"@measure\n{name} : Tree -> Int\n{name} a =\n    when a is\n        Tip ->\n            {tip}\n\n        Leaf {'v' if 'v' in lt else '_'} ->\n            {lt}\n\n        Node {'{ ' + ', '.join(used) + ' }' if used else '_'} ->\n            {shown}\n"
        return Measure(name, text, lambda v, m: tip if v[0] == "Tip" else leaf(v[1]) if v[0] == "Leaf" else sum(f(v, m) for _, f in said))

    def measure_of_int(self, name: str) -> Measure:
        r = self.r
        k, base, more = r.choice([0, 0, 0, 1, -1]), r.choice([0, 0, 1, 2, -1]), r.choice([0, 1, 2, 3, -1])
        sign = r.choice(["<=", "<=", "<=", "==", ">="])
        wt, w = r.choice([("a - 1", lambda a: a - 1)] * 5 + [("a - 2", lambda a: a - 2), ("a + 1", lambda a: a + 1), ("a", lambda a: a), ("1 - a", lambda a: 1 - a)])
        st, s = r.choice([(str(more), lambda a: more)] * 3 + [("a", lambda a: a)])
        text = f"@measure\n{name} : Int -> Int\n{name} a =\n    if a {sign} {k} then\n        {base}\n\n    else\n        {st} + {name} ({wt})\n"
        return Measure(name, text, lambda a, m: base if SIGNS[sign](a, k) else s(a) + m(w(a)))

    # terms of a promise

    def terms(self, f: dict):
        """What a promise may read, each with what it is."""
        found = [(f"{m.name} a", lambda e, m=m: m(e["a"])) for m in self.measures]
        if self.kind == "array":
            found += [("Array.length a", lambda e: len(e["a"]))] * 2
        if self.kind == "int":
            found.append(("a", lambda e: e["a"]))
        if "b" in f["params"]:
            found.append(("b", lambda e: e["b"]))
        return found + ([] if f["lemma"] else [("r", lambda e: e["r"])] * 2)

    def promise(self, f: dict, seen: list[dict]):
        r = self.r
        terms = self.terms(f)
        xt, x = r.choice(terms)
        others = [t for t in terms if t[0] != xt]
        how = r.random()

        def over(y):
            """X less Y over what was seen, where both are known."""
            found = []
            for e in seen:
                try:
                    found.append(x(e) - y(e))
                except (Long, Wrong):
                    pass
            return found

        if how < 0.06:
            return f"{xt} < {xt}", lambda e: False
        if how < 0.35 and others and xt != "b":
            # a line through two that were seen
            yt, y = r.choice(others)
            c = r.choice([2, 3, -1])
            gaps = over(lambda e: c * y(e))
            if gaps and len(set(gaps)) < 3 and abs(gaps[0]) < 1000:
                d = gaps[0]
                return f"{xt} == {c} * {yt} + {d}".replace("+ -", "- "), lambda e: x(e) == c * y(e) + d
        if how < 0.7 and others:
            yt, y = r.choice(others)
            gaps = over(y)
            if gaps:
                sign, d = r.choice([("<=", max(gaps)), (">=", min(gaps)), ("==", gaps[0])])
                if abs(d) < 1000:
                    return f"{xt} {sign} {yt} + {d}".replace("+ -", "- "), lambda e: SIGNS[sign](x(e), y(e) + d)
        gaps = over(lambda e: 0)
        sign, k = r.choice([("<=", max(gaps)), (">=", min(gaps)), (">=", 0), ("==", gaps[0])]) if gaps else (">=", 0)
        k = max(LOW, min(HIGH, k))  # a literal is an `Int`
        return f"{xt} {sign} {k}", lambda e: SIGNS[sign](x(e), k)

    # what a call gives

    def given(self, v: str, names: list[str]):
        r = self.r
        if v == "b":
            some = [n for n in names if n in ("b", "v", "value", "first") or (n == "a" and self.kind == "int")]
            return self.number(some) if some else ("1", lambda e: 1)
        if self.kind == "int":
            return self.number([n for n in names if n != "b"]) if r.random() < 0.3 else ("(a - 1)", lambda e: kept(e["a"] - 1))
        if self.kind == "array":
            ways = [("a", lambda e: e["a"]), ("(Array.dropFirst 1 a)", lambda e: e["a"][1:]), ("(Array.dropLast 1 a)", lambda e: e["a"][:-1]), ("(Array.reverse a)", lambda e: e["a"][::-1]), ("(Array.pushLast 1 a)", lambda e: (*e["a"], 1)), ("(Array.keepIf (\\x -> x > 0) a)", lambda e: tuple(x for x in e["a"] if x > 0)), ("(Array.dropFirst 1 (Array.pushLast 2 a))", lambda e: (*e["a"], 2)[1:])]
            if "rest" in names:
                ways += [("rest", lambda e: e["rest"])] * 9 + [("(Array.pushFirst first rest)", lambda e: (e["first"], *e["rest"]))]
            return r.choice(ways)
        ways = [("a", lambda e: e["a"]), ("Tip", lambda e: ("Tip",))]
        if "left" in names:
            ways += [("left", lambda e: e["left"]), ("right", lambda e: e["right"])] * 5
            ways += [("(Node { left = right, value = value, right = left })", lambda e: ("Node", e["right"], e["value"], e["left"])), ("(Node { left = left, value = 1, right = Tip })", lambda e: ("Node", e["left"], 1, ("Tip",)))]
        return r.choice(ways)

    def called(self, f: dict, names: list[str]):
        made = [self.given(v, names) for v in f["params"]]
        return f"{f['name']} {' '.join(t for t, _ in made)}", lambda e, on: on.call(f, tuple(x(e) for _, x in made), {})

    def arm(self, f: dict, group: list[dict], names: list[str], calls: int, pad: str):
        """Calls, and then an answer."""
        r = self.r
        bound, runs = "", []
        numbers = [n for n in names if n in ("value", "first", "b", "v") or (n == "a" and self.kind == "int")]
        for _ in range(calls):
            g = r.choice(group)
            t, run = self.called(g, names)
            self.turn += 1
            name = "_" if g["lemma"] else f"x{self.turn}"
            numbers += [] if g["lemma"] else [name] * 3
            bound += f"{pad}let\n{pad}    {name} =\n{pad}        {t}\n{pad}in\n"
            runs.append((name, run))
        if f["lemma"]:
            at, answer = "{}", lambda e: None
        else:
            k = r.choice([0, 1, 1, 2])
            some = r.sample(numbers, min(len(numbers), r.choice([0, 1, 2])))
            at, answer = " + ".join([*some, str(k)]), lambda e: kept(sum(e[n] for n in some) + k)

        def go(e, on):
            for name, run in runs:
                e = {**e, name: run(e, on)}
            return answer(e)

        return f"{bound}{pad}{at}", go

    def over(self, f: dict, group: list[dict]):
        """A body that looks at `a` first."""
        r = self.r
        names = list(f["params"])
        n = r.choice([1, 1, 2, 2, 0])
        if self.kind == "tree":
            arms = [("Tip", [], 0), ("Leaf v", ["v"], 0), ("Node { left, value, right }", ["left", "value", "right"], n)]
            made = [(p, more, *self.arm(f, group, names + more, c if r.random() < 0.9 else 1, "            ")) for p, more, c in arms]
            text = "    when a is\n" + "\n\n".join(f"        {p} ->\n{t}" for p, _, t, _ in made)
            return text, lambda e, on: made[["Tip", "Leaf", "Node"].index(e["a"][0])][3]({**e, **dict(zip(made[["Tip", "Leaf", "Node"].index(e["a"][0])][1], e["a"][1:]))}, on)
        if self.kind == "array" and r.random() < 0.6:
            (nt, none), (st, some) = self.arm(f, group, names, 0, "            "), self.arm(f, group, names + ["first", "rest"], n, "            ")
            text = f"    when Array.popFirst a is\n        Nothing ->\n{nt}\n\n        Just {{ first, rest }} ->\n{st}"
            return text, lambda e, on: some({**e, "first": e["a"][0], "rest": e["a"][1:]}, on) if e["a"] else none(e, on)
        k = r.choice([0, 0, 0, 1, 2])
        what, size = ("Array.length a", len) if self.kind == "array" else ("a", lambda v: v)
        (yt, y), (nt, no) = self.arm(f, group, names, 0, "        "), self.arm(f, group, names, n, "        ")
        return f"    if {what} <= {k} then\n{yt}\n\n    else\n{nt}", lambda e, on: y(e, on) if size(e["a"]) <= k else no(e, on)

    def signature(self, f: dict) -> str:
        read = " ".join([f["promise"][0], *(n[0] for n in f["needs"] if n)]).split()
        of = {"a": {"int": "Int", "tree": "Tree", "array": "Array Int"}[self.kind], "b": "Int"}
        types = [f"({v} : {of[v]}{' where ' + n[0] if n else ''})" if v in read else of[v] for v, n in zip(f["params"], f["needs"])]
        result = f"({{}} where {f['promise'][0]})" if f["marked"] else f"(r : {{}} where {f['promise'][0]})" if f["lemma"] else f"(r : Int where {f['promise'][0]})"
        return f"{f['name']} : {' -> '.join([*types, result])}"

    def group(self, i: int) -> None:
        r = self.r
        self.turn, self.steady = 0, False
        self.kind = r.choice(["tree", "tree", "int", "int", "array"])
        make = {"tree": self.measure_of_tree, "int": self.measure_of_int}.get(self.kind)
        self.measures = [make(f"m{i}n{j}") for j in range(r.choice([1, 1, 2]))] if make else []
        fs = []
        for j in range(r.choice([1, 1, 1, 2])):
            params = ["a", "b"][: r.choice([1, 1, 1, 2])]
            lemma = r.random() < 0.6
            needs = [self.need(v) if v == "b" or self.kind == "int" else None for v in params]
            if self.kind == "int" and r.random() < 0.7:
                needs[0] = ("0 <= a && a <= 100", lambda e: 0 <= e["a"] <= 100)
            fs.append({"name": f"g{i}f{j}", "lemma": lemma, "marked": lemma and r.random() < 0.7, "params": params, "needs": needs})
        for f in fs:
            f["text"], f["run"] = self.over(f, fs)
        values = {
            "int": POINTS,
            "tree": [("Tip",), ("Leaf", 0), ("Leaf", LOW), ("Leaf", HIGH), ("Node", ("Leaf", HIGH), 1, ("Leaf", 5)), *(tree(r, 3) for _ in range(20))],
            "array": [(), (0,), (1,), (-1, 2), (1, 2, 3), (0, 0, 0, 0), *(tuple(r.choice([-2, 0, 1, 4, HIGH]) for _ in range(r.randrange(9))) for _ in range(8))],
        }[self.kind]
        root = {"name": f"g{i}", "functions": fs, "measures": self.measures, "values": values, "exposed": [f["name"] for f in fs] + [m.name for m in self.measures]}
        root["starts"] = []
        for f in fs:
            points = [(v,) for v in values] if len(f["params"]) == 1 else [(v, b) for v in values for b in (LOW, -1, 0, 1, 5, HIGH)]
            root["starts"] += [(f, {}, p) for p in points if all(n is None or n[1](dict(zip("ab", p))) for n in f["needs"])]
        seen = self.followed(root, False)[1]
        for f in fs:
            its = [e for name, e in seen if name == f["name"]]
            # a call that goes on for long answers often: some of them will do
            f["promise"] = self.promise(f, its[:: max(1, len(its) // 200)])
        declared = [m.text for m in self.measures]
        for f in fs:
            mark = "@lemma\n" if f["marked"] else ""
            declared.append(f"{mark}{self.signature(f)}\n{' '.join([f['name'], *f['params']])} =\n{f['text']}\n")
        root["text"] = "\n\n".join(declared)
        root["names"] = root["exposed"]
        self.groups.append(root)

    def followed(self, root: dict, promised: bool):
        if promised:
            for m in root["measures"]:
                for v in root["values"]:
                    try:
                        m(v)
                    except Long:
                        pass
                    except Wrong as wrong:
                        return str(wrong), []
        return super().followed(root, promised)

    def module(self, groups: int) -> str:
        text = super().module(groups)
        return text.replace("module Main exposing (", "module Main exposing (Tree(..), ", 1).replace("\nimport Array\n", f"\nimport Array exposing (Array)\n\n\n{TREE}", 1)


__all__ = ["Maker", "Run"]
