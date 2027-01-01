"""Random functions and lemmas that call themselves and each other, for the
fuzz gate's part `recursion` (`docs/m4-lemmas.md` §LM65, Dgmk167).

A call inside a recursion assumes what the callee promises, so a recursion
that never ends could promise anything. Each group here is one to three
functions or lemmas, exposed, called from one exposed function, or local to
it, whose calls give arguments that go down, up or nowhere, some of them in a
lambda. Most promises are false or are of the arguments. One the checker
takes is called here from the ends of `Int` and around 0, and each call it
reaches must end, keep its promise and have its requirements met. Half the
groups count down to a test, so that some are right. A call met again inside itself, with the same arguments, never ends.
"""

from __future__ import annotations

import random
import sys

LOW, HIGH = -(2**31), 2**31 - 1
SIGNS = {"<=": int.__le__, ">=": int.__ge__, "<": int.__lt__, ">": int.__gt__, "==": int.__eq__, "/=": int.__ne__}
POINTS = [LOW, LOW + 1, LOW + 2, -100, -7, -5, -2, -1, 0, 1, 2, 3, 5, 7, 10, 100, HIGH - 1, HIGH]

# a call of the evaluator's is some ten of Python's
sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))


class Wrong(Exception):
    """What a function the checker took does that it may not."""


class Long(Exception):
    """More calls than are followed: nothing is known."""


def kept(n: int) -> int:
    """`Int` wraps, and a sum no promise relies on is not refused for it."""
    return (n - LOW) % 2**32 + LOW


class Run:
    """The calls of one argument, followed."""

    def __init__(self, promised: bool):
        self.promised = promised
        self.open: dict = {}
        self.calls = 0
        self.seen: list = []

    def call(self, f: dict, args: tuple, outer: dict):
        said = f"{f['name']} {' '.join(map(str, args))}"
        state = (f["name"], args)
        if state in self.open:
            raise Wrong(f"`{said}` calls itself again, and never ends")
        self.calls += 1
        if self.calls > 2000 or len(self.open) > 300:
            raise Long
        env = {**outer, **dict(zip("ab", args))}
        if f["needs"] and not all(n[1](env) for n in f["needs"] if n):
            if self.promised:
                raise Wrong(f"`{said}` is called, which its requirements refuse")
            raise Long
        self.open[state] = True
        r = f["run"](env, self)
        del self.open[state]
        self.seen.append((f["name"], {**env, "r": r}))
        if self.promised and not f["promise"][1]({**env, "r": r}):
            raise Wrong(f"`{said}` is {r if r is not None else 'taken'}, and `{f['promise'][0]}` is not so")
        return r


class Maker:
    def __init__(self, r: random.Random):
        self.r = r
        self.claimed: list[dict] = []

    # expressions

    def constant(self) -> int:
        return self.r.choice([-5, -2, -1, 0, 0, 0, 1, 1, 2, 3, 5, 7, 10, 100])

    def test(self, names: list[str]):
        r = self.r
        sign = r.choice(list(SIGNS))
        x = r.choice(names)
        if len(names) > 1 and r.random() < 0.3:
            y = r.choice([n for n in names if n != x])
            return f"{x} {sign} {y}", lambda e: SIGNS[sign](e[x], e[y])
        k = r.choice([0, 0, self.constant(), LOW, HIGH])
        return f"{x} {sign} {k}", lambda e: SIGNS[sign](e[x], k)

    def number(self, names: list[str], depth: int = 1):
        """An `Int`, most often a name less or more a little."""
        r = self.r
        x = r.choice(names)
        how = r.randrange(16)
        k = r.choice([1, 1, 1, 2, 3])
        if how < 6:
            return f"({x} - {k})", lambda e: kept(e[x] - k)
        if how < 8:
            return f"({x} + {k})", lambda e: kept(e[x] + k)
        if how < 10:
            return x, lambda e: e[x]
        if how == 10:
            d = r.choice([2, 3, -2])
            return f"({x} // {d if d > 0 else f'({d})'})", lambda e: abs(e[x]) // abs(d) * (1 if (e[x] < 0) == (d < 0) else -1)
        if how == 11:
            d = r.choice([2, 3, 7])
            return f"(modBy {d} {x})", lambda e: e[x] % d
        if how == 12:
            c = self.constant()
            return f"({c})", lambda e: c
        if how == 13:
            y = r.choice(names)
            sign = r.choice("+-")
            return f"({x} {sign} {y})", lambda e: kept(e[x] + e[y] if sign == "+" else e[x] - e[y])
        if how == 14:
            name, f = r.choice([("min", min), ("max", max)])
            c = self.constant()
            return f"({name} ({c}) {x})", lambda e: f(c, e[x])
        if not depth:
            return x, lambda e: e[x]
        (ct, c), (yt, y), (nt, n) = self.test(names), self.number(names, 0), self.number(names, 0)
        return f"(if {ct} then {yt} else {nt})", lambda e: y(e) if c(e) else n(e)

    def called(self, f: dict, names: list[str]):
        """A call, direct, piped or from a lambda handed on."""
        r = self.r
        made = [self.number(names) for _ in f["params"]]
        if self.steady and r.random() < 0.9:
            k = r.choice([1, 1, 1, 2])
            made[0] = r.choice([(f"(a - {k})", lambda e: kept(e["a"] - k))] * 3 + [("(a // 2)", lambda e: abs(e["a"]) // 2 * (1 if e["a"] >= 0 else -1))])
        args = [t for t, _ in made]

        def run(e, on):
            return on.call(f, tuple(x(e) for _, x in made), {"p": e["p"]} if "p" in e else {})

        how = r.random()
        # a lemma is called as a fact of its own, and no other way
        if how < 0.75 or f["marked"]:
            return f"{f['name']} {' '.join(args)}", run
        if how < 0.9:
            return f"{args[-1]} |> {' '.join([f['name'], *args[:-1]])}", run
        if f["lemma"]:
            return f"Array.foldl (\\z _ -> {' '.join([f['name'], *args[:-1]])} z) {{}} [ {args[-1]} ]", run
        return f"Array.foldl (\\z _ -> {' '.join([f['name'], *args[:-1]])} z) 0 [ {args[-1]} ]", run

    # bodies

    def body(self, me: dict, group: list[dict], names: list[str], depth: int, pad: str, top: bool = False):
        r = self.r
        how = r.random()
        if top and self.steady:
            k = r.choice([0, 0, 1, 2])
            yt, y = self.body(me, group, names, 0, pad + "    ", False)
            nt, n = self.body(me, group, names, depth, pad + "    ", False)
            return f"{pad}if a <= {k} then\n{yt}\n\n{pad}else\n{nt}", lambda e, on: y(e, on) if e["a"] <= k else n(e, on)
        if depth and how < 0.45:
            ct, c = self.test(names)
            yt, y = self.body(me, group, names, depth - 1, pad + "    ")
            nt, n = self.body(me, group, names, depth - 1, pad + "    ")
            return f"{pad}if {ct} then\n{yt}\n\n{pad}else\n{nt}", lambda e, on: y(e, on) if c(e) else n(e, on)
        if depth and how < 0.9:
            f = r.choice(group)
            at, a = self.called(f, names)
            self.turn += 1
            name = "_" if f["lemma"] else f"x{self.turn}"
            rt, rest = self.body(me, group, names if f["lemma"] else names + [name], depth - 1, pad)
            text = f"{pad}let\n{pad}    {name} =\n{pad}        {at}\n{pad}in\n{rt}"
            return text, lambda e, on: rest({**e, name: a(e, on)}, on)
        if me["lemma"]:
            return f"{pad}{{}}", lambda e, on: None
        same = [f for f in group if not f["lemma"]]
        if same and (depth or not self.steady) and r.random() < 0.4:
            at, a = self.called(r.choice(same), names)
            return f"{pad}{at}", a
        xt, x = self.number(names)
        return f"{pad}{xt}", lambda e, on: x(e)

    # what is promised

    def need(self, v: str):
        r = self.r
        how = r.random()
        if how < 0.35:
            return f"{v} >= 0", lambda e: e[v] >= 0
        if how < 0.5:
            k = r.choice([5, 10, 100])
            return f"0 <= {v} && {v} <= {k}", lambda e: 0 <= e[v] <= k
        if how < 0.6:
            return f"{v} > {LOW}", lambda e: e[v] > LOW
        return None

    def promise(self, f: dict, seen: list[dict]):
        r = self.r
        names = f["params"] + ([] if f["lemma"] else ["r", "r"])
        how = r.random() if not self.steady or r.random() < 0.2 else 0.3
        if how < 0.1:
            return "0 == 1", lambda e: False
        if how < 0.15:
            return f"{names[0]} < {names[0]}", lambda e: False
        if how < 0.6 and seen:
            # what was seen to hold
            v = r.choice(names)
            sign, k = r.choice([("<=", max(e[v] for e in seen)), (">=", min(e[v] for e in seen))])
            return f"{v} {sign} {k}", lambda e: SIGNS[sign](e[v], k)
        xt, x = self.test(sorted(set(names)))
        if r.random() < 0.3:
            yt, y = self.test(sorted(set(names)))
            return f"{xt} && {yt}", lambda e: x(e) and y(e)
        return xt, x

    def signature(self, f: dict) -> str:
        read = " ".join([f["promise"][0], *(n[0] for n in f["needs"] if n)]).split()
        types = [f"({v} : Int{' where ' + n[0] if n else ''})" if v in read else "Int" for v, n in zip(f["params"], f["needs"])]
        result = f"({{}} where {f['promise'][0]})" if f["marked"] else f"(r : {{}} where {f['promise'][0]})" if f["lemma"] else f"(r : Int where {f['promise'][0]})"
        return f"{f['name']} : {' -> '.join([*types, result])}"

    def group(self, i: int) -> None:
        r = self.r
        self.turn = 0
        self.steady = r.random() < 0.5
        how = r.choice(["exposed", "exposed", "called", "local"])
        size = r.choice([1, 1, 2, 2, 3])
        fs = []
        for j in range(size):
            params = ["a", "b"][: r.choice([1, 1, 2])]
            fs.append({"name": f"g{i}f{j}", "lemma": how != "local" and r.random() < 0.5, "marked": False, "params": params, "needs": [self.need(v) for v in params]})
            fs[-1]["marked"] = fs[-1]["lemma"] and r.random() < 0.7
        pad = "        " if how == "local" else ""
        for f in fs:
            extra = ["p"] if how == "local" and r.random() < 0.5 else []
            f["text"], f["run"] = self.body(f, fs, f["params"] + extra, r.choice([1, 2, 2, 3, 4]), pad + "    ", True)
        root = {"name": f"g{i}", "how": how, "functions": fs, "exposed": [f"g{i}"]}
        if how == "exposed":
            root["exposed"] = [f["name"] for f in fs]
            root["starts"] = [(f, {}, args) for f in fs for args in self.within(f)]
        else:
            first = fs[0]
            made = [(v, lambda e: e["p"]) if r.random() < 0.5 else self.number(["p"]) for v in first["params"]]
            made = [("p", x) if t in "ab" else (t, x) for t, x in made]
            root["starts"] = [(first, {"p": p} if how == "local" else {}, made, p) for p in POINTS]
        seen = self.followed(root, False)[1]
        for f in fs:
            f["promise"] = self.promise(f, [e for name, e in seen if name == f["name"]])
        declared = []
        for f in fs:
            mark = f"{pad}@lemma\n" if f["marked"] else ""
            declared.append(f"{mark}{pad}{self.signature(f)}\n{pad}{' '.join([f['name'], *f['params']])} =\n{f['text']}\n")
        text = ("\n" if how == "local" else "\n\n").join(declared)
        if how != "exposed":
            call = f"{fs[0]['name']} {' '.join(t for t, _ in made)}"
            result = "{}" if fs[0]["lemma"] else "Int"
            if fs[0]["marked"]:
                call = f"let\n        _ =\n            {call}\n    in\n    {{}}"
            head = f"{root['name']} : Int -> {result}\n{root['name']} p =\n"
            text = f"{head}    let\n{text}    in\n    {call}\n" if how == "local" else f"{head}    {call}\n\n\n{text}"
        root["text"] = text
        root["names"] = [root["name"]] if how == "local" else list(dict.fromkeys(([] if how == "exposed" else [root["name"]]) + [f["name"] for f in fs]))
        self.groups.append(root)

    def within(self, f: dict):
        points = [(a,) for a in POINTS] if len(f["params"]) == 1 else [(a, b) for a in POINTS for b in POINTS[::2] + [0, 1]]
        return [p for p in points if all(n is None or n[1](dict(zip("ab", p))) for n in f["needs"])]

    def followed(self, root: dict, promised: bool):
        """What goes wrong, and the calls answered."""
        seen = []
        for f, outer, args, *p in root["starts"]:
            on = Run(promised)
            try:
                on.call(f, tuple(x({"p": p[0]}) for _, x in args) if p else args, outer)
            except Long:
                pass
            except Wrong as wrong:
                if promised:
                    at = f"{root['name']} {p[0]}" if p else f"{f['name']} {' '.join(map(str, args))}"
                    return f"from `{at}`, {wrong}", seen
            seen += on.seen
        return None, seen

    def module(self, groups: int) -> str:
        self.groups, self.claimed = [], []
        text = ""
        for i in range(groups):
            self.group(i)
        for g in self.groups:
            text += f"\n\n{g['text']}"
            self.claimed += [{"name": name, "text": g["text"]} for name in g["names"]]
        exposed = ", ".join(name for g in self.groups for name in g["exposed"])
        return f"module Main exposing ({exposed})\n\nimport Array\n{text}"

    def judged(self, refused: set[str]):
        # a function that relies on one refused is shown nothing of
        for g in self.groups:
            if not refused & set(g["names"]):
                wrong = self.followed(g, True)[0]
                for name in g["names"]:
                    yield {"name": name, "text": g["text"]}, wrong
