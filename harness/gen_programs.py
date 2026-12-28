#!/usr/bin/env python3
"""Random well-typed Geng programs, each evaluated here as it is generated, so
every program carries its own answer (`docs/m4-test-gaps.md` §TG6.12, P1's
survey; a tool, not a gate).

    harness/gen_programs.py OUT SEED COUNT [ROWS [DEPTH]]

writes OUT/g<SEED>-<n>/src/Case.geng and expected.txt, an accept case each,
ROWS rows (8) of expressions DEPTH deep (4). `harness/gen_run.py` runs them on
`run.py`'s targets. A program is the same for the same seed.

    harness/gen_programs.py --split CASE OUT

writes each row of CASE as a case of its own, OUT/<case>-r<n>, with its
helpers: the first step in shrinking a failure.

The forms: literals, arithmetic held small, if, let (one-line and a helper's
block), lambdas and closures, application and partial application of
top-level helpers of two and three arguments, operators as values, records,
extensible records, accessors (applied, point-free, mapped), record update,
Maybe and a custom type matched by `when` in helpers, constructors as values,
Array literals, map, foldl, pushLast in a fold (written in place natively),
get, length, pipes both ways, composition, and a let that generalizes, used
at two types.
"""
from __future__ import annotations

import random
import sys
from dataclasses import dataclass
from pathlib import Path

# ---- types ------------------------------------------------------------------


@dataclass(frozen=True)
class T:
    k: str  # Int Str Bool Maybe Arr Fn Rec Shape
    args: tuple = ()
    fields: tuple = ()  # for Rec: ((name, T), ...)

    def geng(self) -> str:
        if self.k == "Int":
            return "Int"
        if self.k == "Str":
            return "String"
        if self.k == "Bool":
            return "Bool"
        if self.k == "Shape":
            return "Shape"
        if self.k == "Maybe":
            return f"Maybe ({self.args[0].geng()})"
        if self.k == "Arr":
            return f"Array ({self.args[0].geng()})"
        if self.k == "Fn":
            return f"({self.args[0].geng()} -> {self.args[1].geng()})"
        if self.k == "Rec":
            return "{ " + ", ".join(f"{n} : {t.geng()}" for n, t in self.fields) + " }"
        raise ValueError(self.k)


INT, STR, BOOL, SHAPE = T("Int"), T("Str"), T("Bool"), T("Shape")


def MAYBE(t):
    return T("Maybe", (t,))


def ARR(t):
    return T("Arr", (t,))


def FN(a, b):
    return T("Fn", (a, b))


def REC(*fields):
    return T("Rec", (), tuple(fields))


# ---- values -----------------------------------------------------------------

M = 997  # arithmetic is held below this, so no target's Int can overflow


class Program:
    def __init__(self, rng: random.Random):
        self.rng = rng
        self.helpers: list[str] = []
        self.n = 0
        self.replaying = 0

    def helper(self, text: str) -> None:
        # a lambda's body is generated again for each call: its helpers once
        if not self.replaying:
            self.helpers.append(text)

    def fresh(self, base="v"):
        self.n += 1
        return f"{base}{self.n}"

    # Every gen_* returns (code, value). A function's value is a Python
    # callable of one argument; a record's a dict; Maybe is ("Just", v) or
    # ("Nothing",); a Shape is ("Circle", r) | ("Box", {w,h}) | ("Dot",).

    def gen(self, t: T, env: list, d: int):
        r = self.rng
        # a variable in scope of the type
        same = [(n, v) for n, vt, v in env if vt == t]
        if same and r.random() < 0.3:
            n, v = r.choice(same)
            return n, v
        if d <= 0:
            return self.leaf(t, env)
        choices = [self.leaf, self.g_if, self.g_let, self.g_apply_lambda, self.g_pipe]
        if t == INT:
            choices += [self.g_arith, self.g_arith, self.g_access, self.g_fold, self.g_length, self.g_partial, self.g_when_maybe, self.g_when_shape, self.g_get, self.g_op_value, self.g_poly_let, self.g_update_access, self.g_compose]
        if t == STR:
            choices += [self.g_concat, self.g_fromint]
        if t == BOOL:
            choices += [self.g_compare]
        if t.k == "Arr" and t.args[0] == INT:
            choices += [self.g_map, self.g_build, self.g_map_access]
        if t.k == "Maybe":
            choices += [self.g_just_ctor]
        if t.k == "Rec":
            choices += [self.g_update]
        if t.k == "Fn":
            choices = [self.leaf, self.g_lambda, self.g_lambda, self.g_partial_fn]
        return r.choice(choices)(t, env, d)

    def leaf(self, t, env, d=0):
        r = self.rng
        if t == INT:
            v = r.randint(0, 50)
            return str(v), v
        if t == STR:
            v = r.choice(["a", "bc", "", "xyz", "é", "日本"])
            return f'"{v}"', v
        if t == BOOL:
            v = r.random() < 0.5
            return ("True" if v else "False"), v
        if t.k == "Maybe":
            if r.random() < 0.3:
                return "Nothing", ("Nothing",)
            c, v = self.leaf(t.args[0], env)
            return f"(Just {c})", ("Just", v)
        if t.k == "Arr":
            items = [self.leaf(t.args[0], env) for _ in range(r.randint(0, 4))]
            return "[ " + ", ".join(c for c, _ in items) + " ]" if items else "[]", [v for _, v in items]
        if t == SHAPE:
            k = r.randint(0, 2)
            if k == 0:
                x = r.randint(0, 9)
                return f"(Circle {x})", ("Circle", x)
            if k == 1:
                w, h = r.randint(0, 9), r.randint(0, 9)
                return f"(Box {{ w = {w}, h = {h} }})", ("Box", {"w": w, "h": h})
            return "Dot", ("Dot",)
        if t.k == "Rec":
            parts = [(n, self.leaf(ft, env)) for n, ft in t.fields]
            return "{ " + ", ".join(f"{n} = {c}" for n, (c, _) in parts) + " }", {n: v for n, (_, v) in parts}
        if t.k == "Fn":
            return self.g_lambda(t, env, 0)
        raise ValueError(t)

    def g_arith(self, t, env, d):
        (a, av), (b, bv) = self.gen(INT, env, d - 1), self.gen(INT, env, d - 1)
        op = self.rng.choice(["+", "-", "*"])
        v = {"+": av + bv, "-": av - bv, "*": av * bv}[op]
        return f"(modBy {M} ({a} {op} {b}))", v % M

    def g_concat(self, t, env, d):
        (a, av), (b, bv) = self.gen(STR, env, d - 1), self.gen(STR, env, d - 1)
        return f"({a} ++ {b})", av + bv

    def g_fromint(self, t, env, d):
        a, av = self.gen(INT, env, d - 1)
        return f"(String.fromInt {a})", str(av)

    def g_compare(self, t, env, d):
        (a, av), (b, bv) = self.gen(INT, env, d - 1), self.gen(INT, env, d - 1)
        op = self.rng.choice(["<", "==", ">=", "/="])
        v = {"<": av < bv, "==": av == bv, ">=": av >= bv, "/=": av != bv}[op]
        return f"({a} {op} {b})", v

    def g_if(self, t, env, d):
        c, cv = self.gen(BOOL, env, d - 1)
        (a, av), (b, bv) = self.gen(t, env, d - 1), self.gen(t, env, d - 1)
        return f"(if {c} then {a} else {b})", av if cv else bv

    def g_let(self, t, env, d):
        vt = self.rng.choice([INT, STR, ARR(INT), FN(INT, INT)])
        n = self.fresh("x")
        e, ev = self.gen(vt, env, d - 1)
        b, bv = self.gen(t, env + [(n, vt, ev)], d - 1)
        return f"(let {n} = {e} in {b})", bv

    def g_lambda(self, t, env, d):
        a, res = t.args
        p = self.fresh("p")
        # the body is generated once, as a tree of code; its value needs the
        # argument, so the body's generation is replayed per call with the
        # same random choices
        state = self.rng.getstate()
        n_before = self.n
        body, _ = self.gen(res, env + [(p, a, default(a))], max(d - 1, 0))
        after_state, n_after = self.rng.getstate(), self.n

        def call(x, state=state, n_before=n_before):
            saved, saved_n = self.rng.getstate(), self.n
            self.rng.setstate(state)
            self.n = n_before
            self.replaying += 1
            _, v = self.gen(res, env + [(p, a, x)], max(d - 1, 0))
            self.replaying -= 1
            self.rng.setstate(saved)
            self.n = saved_n
            return v

        self.rng.setstate(after_state)
        self.n = n_after
        return f"(\\{p} -> {body})", call

    def g_apply_lambda(self, t, env, d):
        a = self.rng.choice([INT, STR])
        f, fv = self.g_lambda(FN(a, t), env, d - 1)
        x, xv = self.gen(a, env, d - 1)
        return f"({f} {x})", fv(xv)

    def g_pipe(self, t, env, d):
        a = self.rng.choice([INT, STR])
        f, fv = self.g_lambda(FN(a, t), env, d - 1)
        x, xv = self.gen(a, env, d - 1)
        if self.rng.random() < 0.5:
            return f"({x} |> {f})", fv(xv)
        return f"({f} <| {x})", fv(xv)

    def g_compose(self, t, env, d):
        (f, fv), (g, gv) = self.g_lambda(FN(INT, INT), env, d - 1), self.g_lambda(FN(INT, INT), env, d - 1)
        x, xv = self.gen(INT, env, d - 1)
        if self.rng.random() < 0.5:
            return f"(({f} >> {g}) {x})", gv(fv(xv))
        return f"(({f} << {g}) {x})", fv(gv(xv))

    def g_partial(self, t, env, d):
        """A helper of three Int arguments applied to one, then the rest."""
        h = self.fresh("add")
        k = self.rng.randint(1, 5)
        self.helper(f"{h} : Int -> Int -> Int -> Int\n{h} a b c =\n    modBy {M} (a * {k} + b - c)\n")
        (a, av), (b, bv), (c, cv) = (self.gen(INT, env, d - 1) for _ in range(3))
        v = (av * k + bv - cv) % M
        shape = self.rng.randint(0, 2)
        f, g, acc = self.fresh("f"), self.fresh("g"), self.fresh("acc")
        if shape == 0:
            return f"(let {f} = {h} {a} in {f} {b} {c})", v
        if shape == 1:
            return f"(let {f} = {h} {a} {b} in {f} {c})", v
        return f"(Array.foldl (\\{g} {acc} -> {g} {acc}) 0 [ {h} {a} {b} ] + 0 * {c})", (av * k + bv - 0) % M

    def g_partial_fn(self, t, env, d):
        a, res = t.args
        if a == INT and res == INT:
            h = self.fresh("mix")
            k = self.rng.randint(1, 5)
            self.helper(f"{h} : Int -> Int -> Int\n{h} a b =\n    modBy {M} (a + b * {k})\n")
            x, xv = self.gen(INT, env, d - 1)
            return f"({h} {x})", lambda b, xv=xv, k=k: (xv + b * k) % M
        return self.g_lambda(t, env, d)

    def g_op_value(self, t, env, d):
        op = self.rng.choice(["+", "*", "-"])
        xs, xv = self.gen(ARR(INT), env, d - 1)
        acc = 1 if op == "*" else 0
        for x in xv:
            acc = {"+": x + acc, "*": x * acc, "-": x - acc}[op] % M
        x, a = self.fresh("x"), self.fresh("a")
        return f"(Array.foldl (\\{x} {a} -> modBy {M} (({op}) {x} {a})) {1 if op == '*' else 0} {xs})", acc

    def g_access(self, t, env, d):
        rt = REC(("n", INT), ("s", STR), ("f", FN(INT, INT)))
        r, rv = self.gen(rt, env, d - 1)
        way = self.rng.randint(0, 3)
        if way == 0:
            return f"({r}).n", rv["n"]
        if way == 1:
            return f"(.n {r})", rv["n"]
        if way == 2:
            x, xv = self.gen(INT, env, d - 1)
            return f"(.f {r} {x})", rv["f"](xv)
        # an extensible record's field, through a helper
        h = self.fresh("getN")
        self.helper(f"{h} : {{ q | n : Int }} -> Int\n{h} q =\n    q.n\n")
        return f"({h} {r})", rv["n"]

    def g_update(self, t, env, d):
        r, rv = self.gen(t, env, d - 1)
        name, ft = self.rng.choice(t.fields)
        x, xv = self.gen(ft, env, d - 1)
        v = dict(rv)
        v[name] = xv
        n = self.fresh("r")
        return f"(let {n} = {r} in {{ {n} | {name} = {x} }})", v

    def g_update_access(self, t, env, d):
        rt = REC(("n", INT), ("s", STR), ("f", FN(INT, INT)))
        r, rv = self.g_update(rt, env, d - 1)
        return f"({r}).n", rv["n"]

    def g_map_access(self, t, env, d):
        k = self.rng.randint(0, 3)
        items = [self.leaf(REC(("n", INT), ("m", INT)), env) for _ in range(k)]
        code = "[ " + ", ".join(c for c, _ in items) + " ]" if items else "[]"
        return f"(Array.map .n {code})", [v["n"] for _, v in items]

    def g_fold(self, t, env, d):
        xs, xv = self.gen(ARR(INT), env, d - 1)
        f, fv = self.g_lambda(FN(INT, INT), env, d - 1)
        acc = 0
        for x in xv:
            acc = (fv(x) + acc) % M
        x, a = self.fresh("x"), self.fresh("a")
        return f"(Array.foldl (\\{x} {a} -> modBy {M} ({f} {x} + {a})) 0 {xs})", acc

    def g_length(self, t, env, d):
        xs, xv = self.gen(ARR(INT), env, d - 1)
        return f"(Array.length {xs})", len(xv)

    def g_get(self, t, env, d):
        xs, xv = self.gen(ARR(INT), env, d - 1)
        i = self.rng.randint(0, 4)
        dflt, dv = self.gen(INT, env, d - 1)
        return f"(Maybe.withDefault {dflt} (Array.get {i} {xs}))", xv[i] if i < len(xv) else dv

    def g_map(self, t, env, d):
        f, fv = self.g_lambda(FN(INT, INT), env, d - 1)
        xs, xv = self.gen(ARR(INT), env, d - 1)
        return f"(Array.map {f} {xs})", [fv(x) for x in xv]

    def g_build(self, t, env, d):
        """pushLast in a fold, which a native build writes in place."""
        f, fv = self.g_lambda(FN(INT, INT), env, d - 1)
        xs, xv = self.gen(ARR(INT), env, d - 1)
        x, acc = self.fresh("x"), self.fresh("acc")
        return f"(Array.foldl (\\{x} {acc} -> Array.pushLast ({f} {x}) {acc}) [] {xs})", [fv(v) for v in xv]

    def g_just_ctor(self, t, env, d):
        inner = t.args[0]
        x, xv = self.gen(inner, env, d - 1)
        if self.rng.random() < 0.5:
            return f"(Maybe.map identity (Just {x}))", ("Just", xv)
        # the constructor as a value
        return f"(Maybe.withDefault Nothing (Array.first (Array.map Just [ {x} ])))", ("Just", xv)

    def g_when_maybe(self, t, env, d):
        h = self.fresh("orElse")
        k = self.rng.randint(0, 9)
        self.helper(
            f"{h} : Maybe Int -> Int\n{h} m =\n    when m is\n        Just v ->\n            v + {k}\n\n        Nothing ->\n            {k}\n"
        )
        m, mv = self.gen(MAYBE(INT), env, d - 1)
        return f"({h} {m})", (mv[1] + k) if mv[0] == "Just" else k

    def g_when_shape(self, t, env, d):
        h = self.fresh("area")
        self.helper(
            f"{h} : Shape -> Int\n{h} s =\n    when s is\n        Circle r ->\n            r * 3\n\n        Box {{ w, h }} ->\n            w * h\n\n        Dot ->\n            0\n"
        )
        s, sv = self.gen(SHAPE, env, d - 1)
        v = sv[1] * 3 if sv[0] == "Circle" else (sv[1]["w"] * sv[1]["h"] if sv[0] == "Box" else 0)
        return f"({h} {s})", v

    def g_poly_let(self, t, env, d):
        """A let that generalizes, used at Int and at String."""
        n = self.fresh("twice")
        h = self.fresh("poly")
        a, av = self.gen(INT, env, d - 1)
        self.helper(
            f"{h} : Int -> Int\n{h} a =\n    let\n        {n} f x =\n            f (f x)\n    in\n    {n} (\\y -> modBy {M} (y + 1)) a + String.count ({n} (\\s -> s ++ \"!\") \"\")\n"
        )
        return f"({h} {a})", (av + 2) % M + 2


def default(t: T):
    """A value of the type, for a lambda's parameter while its body is first
    generated: that value is thrown away."""
    if t == INT:
        return 0
    if t == STR:
        return ""
    if t == BOOL:
        return False
    if t.k == "Arr":
        return []
    if t.k == "Maybe":
        return ("Nothing",)
    if t.k == "Fn":
        return lambda x: default(t.args[1])
    if t.k == "Rec":
        return {n: default(ft) for n, ft in t.fields}
    return ("Dot",)


def show(t: T, code: str, v) -> tuple[str, str]:
    if t == INT:
        return f"String.fromInt ({code})", str(v)
    if t == STR:
        return code, v
    if t == BOOL:
        return f"(if {code} then \"True\" else \"False\")", "True" if v else "False"
    if t.k == "Arr" and t.args[0] == INT:
        return f"String.join \",\" (Array.map String.fromInt ({code}))", ",".join(str(x) for x in v)
    if t.k == "Maybe" and t.args[0] == INT:
        return f"(when {code} is Just j -> String.fromInt j; Nothing -> \"none\")", str(v[1]) if v[0] == "Just" else "none"
    raise ValueError(t)


ROW_TYPES = [INT, INT, INT, STR, BOOL, ARR(INT)]


def program(seed: int, rows: int, depth: int) -> tuple[str, str]:
    p = Program(random.Random(seed))
    lines, expected = [], []
    for i in range(rows):
        t = p.rng.choice(ROW_TYPES)
        code, v = p.gen(t, [], depth)
        sc, sv = show(t, code, v)
        lines.append(f'{{ name = "row {i}", value = {sc} }}')
        expected.append(f"row {i} = {sv}")
    src = (
        "module Case exposing (results)\n\n{-| Generated by harness/gen_programs.py, seed "
        + str(seed)
        + ". -}\n\n\ntype Shape\n    = Circle Int\n    | Box { w : Int, h : Int }\n    | Dot\n\n\n"
        + "\n\n".join(p.helpers)
        + ("\n\n" if p.helpers else "")
        + "results : Array { name : String, value : String }\nresults =\n    [ "
        + "\n    , ".join(lines)
        + "\n    ]\n"
    )
    return src, "\n".join(expected) + "\n"


def split(case: Path, out: Path) -> None:
    text = (case / "src" / "Case.geng").read_text()
    expected = (case / "expected.txt").read_text().splitlines()
    head, rows = text.split("results =\n    [ ", 1)
    rows = rows.rsplit("\n    ]", 1)[0].split("\n    , ")
    for i, row in enumerate(rows):
        d = out / f"{case.name}-r{i}"
        (d / "src").mkdir(parents=True, exist_ok=True)
        (d / "src" / "Case.geng").write_text(head + "results =\n    [ " + row + "\n    ]\n")
        (d / "expected.txt").write_text(expected[i] + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "--split":
        split(Path(sys.argv[2]), Path(sys.argv[3]))
        sys.exit(0)
    out, seed, count = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    rows = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    depth = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    for n in range(count):
        d = out / f"g{seed}-{n}"
        (d / "src").mkdir(parents=True, exist_ok=True)
        src, exp = program(seed * 100000 + n, rows, depth)
        (d / "src" / "Case.geng").write_text(src)
        (d / "expected.txt").write_text(exp)
