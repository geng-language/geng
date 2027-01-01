"""`fuzz.py`'s part `programs`: random whole programs, built many ways, which
must all print the same.

`gen_programs.py` works each program's answer out as it makes it, so it makes
only what it can work out. Here one build is held to another: node with every
pass, with loops alone, and with one left out; `--optimize`; the BEAM; and native under
UBSan, with a pass left out, and with its collector run far too often. So a
program may use anything that is the same everywhere: every kind of number,
wrapping, dictionaries and sets, recursion, types of its own.

What it makes most of is what has been wrong before: a local function used at
several types within a loop, a name used again in another scope, records with
the same fields in other places, closures kept in data, and values written in
place while something else still has them."""

from __future__ import annotations

import random
import re

INT, FLOAT, INT64, UINT8, CHAR, BOOL, STRING = "Int", "Float", "Int64", "UInt8", "Char", "Bool", "String"
PLAIN = [INT, INT, INT, FLOAT, FLOAT, INT64, UINT8, CHAR, BOOL, STRING, STRING]
KEYS = [INT, INT, STRING, CHAR, INT64]
NUMBERS = {INT, FLOAT, INT64, UINT8}
FIELDS = ["able", "beta", "code", "data", "edge", "fork"]
# few names, so that one is used again as soon as its scope has ended
NAMES = ["a", "b", "c", "n", "m", "x", "y", "z", "acc", "item", "key", "left", "rest", "row", "sum", "go", "step", "pick", "one", "two", "p", "q", "r", "s", "t", "u", "v", "w"]


def lit(n) -> str:
    return f"({n})" if str(n).startswith("-") else str(n)


def geng(t) -> str:
    """A type as written; one that takes others is within parentheses."""
    if isinstance(t, str):
        return t
    k = t[0]
    if k == "Rec":
        return "{ " + ", ".join(f"{n} : {geng(x)}" for n, x in t[1]) + " }"
    if k == "Fn":
        return "(" + " -> ".join(geng(x) for x in t[1:]) + ")"
    return f"({k} {' '.join(geng(x) for x in t[1:])})"


class Local:
    """A function defined in a `let` with no signature, at any types: what it
    is, and a call of it that answers a type."""

    def __init__(self, name: str, shape: str, field: str = "", of=None) -> None:
        self.name, self.shape, self.field, self.of = name, shape, field, of


class Maker:
    def __init__(self, r: random.Random) -> None:
        self.r = r
        self.functions: list[tuple[str, list, object, bool]] = []  # name, arguments, answer, costly
        self.loops = 0
        self.size = 0
        fields = [tuple(sorted(r.sample(FIELDS, r.randint(2, 4)))) for _ in range(4)]
        of = {f: r.choice(PLAIN) for f in FIELDS}
        # a field has one type in most records, so that code can be shared
        self.records = [("Rec", tuple((f, of[f] if r.random() < 0.8 else r.choice(PLAIN)) for f in fs)) for fs in fields]
        self.field_types = of
        self.shape = [("Dot", None), ("Ring", r.choice(PLAIN)), ("Box", self.records[0]), ("Many", ("Array", r.choice(PLAIN))), ("Both", ("Rec", (("one", r.choice(PLAIN)), ("two", r.choice(PLAIN)))))]
        self.types = [*self.records, "Shape", ("Tree", INT), ("Tree", r.choice(PLAIN)), ("Maybe", r.choice(PLAIN)), ("Maybe", self.records[1]), ("Array", INT), ("Array", FLOAT), ("Array", r.choice(PLAIN)), ("Array", self.records[2]), ("Dict", r.choice(KEYS), r.choice(PLAIN)), ("Dict", INT, self.records[3]), ("Set", r.choice(KEYS)), ("Pair", r.choice(PLAIN), r.choice(PLAIN)), ("Array", ("Maybe", r.choice(PLAIN)))]

    def any_type(self, plain: float = 0.6):
        return self.r.choice(PLAIN) if self.r.random() < plain else self.r.choice(self.types)

    def name(self, env: list) -> str:
        used = {n for n, _ in env} | {f[0] for f in self.functions}
        free = [n for n in NAMES if n not in used]
        if free:
            return self.r.choice(free)
        return next(f"v{i}" for i in range(1000) if f"v{i}" not in used)

    # ------------------------------------------------------------ expressions

    def e(self, t, env: list, d: int) -> str:
        """An expression of type T, within parentheses where it needs them."""
        r = self.r
        self.size += 1
        here = [n for n, x in env if x == t]
        if here and r.random() < (0.35 if d > 0 else 0.8):
            return r.choice(here)
        if d <= 0 or self.size > 700:
            return self.leaf(t, env)
        ways = [self.branch, self.let, self.when, self.local, self.local, self.call, self.field, self.loop, self.loop, self.recursion, self.applied, self.held]
        own = {INT: self.integer, FLOAT: self.fraction, INT64: self.integer, UINT8: self.integer, CHAR: self.char, BOOL: self.test, STRING: self.text}.get(t) if isinstance(t, str) else {"Rec": self.record, "Array": self.array, "Maybe": self.maybe, "Dict": self.dict, "Set": self.set, "Tree": self.tree, "Pair": self.pair}.get(t[0])
        if own and r.random() < 0.5:
            return own(t, env, d)
        return r.choice(ways)(t, env, d)

    def leaf(self, t, env: list) -> str:
        r = self.r
        if t == INT:
            return lit(r.choice([0, 1, 2, 3, 5, 7, -1, -4, 12, 100, 255, 2147483647, -2147483648]) if r.random() < 0.7 else r.randint(-999, 999))
        if t == FLOAT:
            return lit(r.choice([0.5, 1.5, -2.25, 0.1, 3.0, 1e10, -0.5, 7.75]))
        if t == INT64:
            return f"(Int64.fromInt {lit(r.choice([0, 1, -1, 9, 77, 2147483647, -2147483648]))})"
        if t == UINT8:
            return f"(UInt8.fromIntWrap {r.choice([0, 1, 7, 128, 200, 255])})"
        if t == CHAR:
            return f"'{r.choice(['a', 'b', 'k', 'z', 'é', '한'])}'"
        if t == BOOL:
            return r.choice(["True", "False"])
        if t == STRING:
            return f'"{r.choice(["", "a", "bc", "xyz", "é", "日本", "a b"])}"'
        if t == "Shape":
            name, of = r.choice(self.shape)
            return name if of is None else f"({name} {self.leaf(of, env)})"
        k = t[0]
        if k == "Rec":
            return "{ " + ", ".join(f"{n} = {self.leaf(x, env)}" for n, x in t[1]) + " }"
        if k == "Array":
            n = r.randint(0, 4)
            return "[ " + ", ".join(self.leaf(t[1], env) for _ in range(n)) + " ]" if n else "[]"
        if k == "Maybe":
            return f"(Just {self.leaf(t[1], env)})" if r.random() < 0.7 else "Nothing"
        if k == "Dict":
            return "(" + "".join(f"Dict.set {self.leaf(t[1], env)} {self.leaf(t[2], env)} <| " for _ in range(r.randint(0, 4))) + f"(Dict.empty : {geng(t)}))"
        if k == "Set":
            return "(" + "".join(f"Set.set {self.leaf(t[1], env)} <| " for _ in range(r.randint(0, 4))) + f"(Set.empty : {geng(t)}))"
        if k == "Tree":
            return "Leaf" if r.random() < 0.4 else f"(Node {{ left = Leaf, value = {self.leaf(t[1], env)}, right = {self.leaf(t, env) if r.random() < 0.4 else 'Leaf'} }})"
        if k == "Pair":
            return f"(Pair {{ first = {self.leaf(t[1], env)}, second = {self.leaf(t[2], env)} }})"
        if k == "Fn":
            return self.function(t, env, 0)
        raise ValueError(t)

    def function(self, t, env: list, d: int) -> str:
        inside, names = list(env), []
        for a in t[1:-1]:
            n = self.name(inside)
            inside.append((n, a))
            names.append(n)
        return f"(\\{' '.join(names)} -> {self.e(t[-1], inside, d)})"

    def branch(self, t, env, d):
        return f"(if {self.e(BOOL, env, d - 1)} then {self.e(t, env, d - 1)} else {self.e(t, env, d - 1)})"

    def let(self, t, env, d):
        # a name is taken in its own definition, and in those beside it
        inside, made = list(env), []
        for _ in range(self.r.randint(1, 2)):
            inside.append((self.name(inside), None))
        for i in range(len(env), len(inside)):
            of = self.any_type()
            # what needs an order says its type: a definition with no arguments
            # is given no `Ord` of its own, and one may be in any of its parts
            if of not in PLAIN or self.r.random() < 0.3:
                made.append(f"{inside[i][0]} : {geng(of)}")
            made.append(f"{inside[i][0]} = {self.e(of, inside, d - 1)}")
            inside[i] = (inside[i][0], of)
        return self.block(made, self.e(t, inside, d - 1))

    def block(self, made: list[str], body: str) -> str:
        return "(let { " + " ;; ".join(made) + " } in " + body + ")"

    def local(self, t, env, d):
        """A function with no signature, used at the type wanted and others."""
        r = self.r
        n = self.name(env)
        inside = [*env, (n, Local(n, ""))]
        shape = r.choice(["choose", "second", "twice", "wrap", "field", "apply", "keep", "count"])
        x = self.name(inside)
        y = self.name([*inside, (x, None)])
        taken = [*inside, (x, None), (y, None)]
        flag = self.e(BOOL, taken, 1)
        text = {
            "choose": f"{n} {x} {y} = if {flag} then {x} else {y}",
            "second": f"{n} _ {y} = {y}",
            "twice": f"{n} {x} {y} = {x} ({x} {y})",
            "wrap": f"{n} {x} = if {flag} then Just {x} else Nothing",
            "apply": f"{n} {x} {y} = {x} {y}",
            "keep": f"{n} {x} = [ {x}, {x} ]",
            "count": f"{n} {x} {y} = if {self.e(INT, taken, 1)} > Array.length {x} then {y} else Maybe.withDefault {y} (Array.last {x})",
        }
        if shape == "field":
            f = r.choice(FIELDS)
            if self.having(f, self.field_types[f]):
                text["field"] = f"{n} {x} = {x}.{f}"
                it = Local(n, shape, f, self.field_types[f])
            else:
                shape = "choose"
        if shape != "field":
            it = Local(n, shape)
        inside[-1] = (n, it)
        return self.block([text[shape]], self.e(t, inside, d - 1) if r.random() < 0.5 else self.using(it, t, inside, d - 1))

    def having(self, f: str, of) -> list:
        return [x for x in self.records if (f, of) in x[1]]

    def using(self, it: Local, t, env, d) -> str:
        """IT called for a T."""
        n, e = it.name, lambda x: self.e(x, env, d - 1)
        if it.shape == "choose":
            return f"({n} {e(t)} {e(t)})"
        if it.shape == "second":
            return f"({n} {self.arg(self.any_type(), env, d - 1)} {e(t)})"
        if it.shape == "twice":
            return f"({n} {self.function(('Fn', t, t), env, d - 1)} {e(t)})"
        if it.shape == "wrap":
            return f"(Maybe.withDefault {e(t)} ({n} {e(t)}))"
        if it.shape == "apply":
            of = self.any_type()
            return f"({n} {self.function(('Fn', of, t), env, d - 1)} {self.arg(of, env, d - 1)})"
        if it.shape == "keep":
            return f"(Maybe.withDefault {e(t)} (Array.first ({n} {e(t)})))"
        if it.shape == "count":
            return f"({n} {self.arg(('Array', t), env, d - 1)} {e(t)})"
        if it.shape == "field" and it.of == t:
            return f"({n} {self.e(self.r.choice(self.having(it.field, t)), env, d - 1)})"
        return e(t)

    def arg(self, t, env, d) -> str:
        """An expression whose type nothing around it says: one that says it."""
        text = self.e(t, env, d)
        return f"({text} : {geng(t)})"

    def call(self, t, env, d):
        locals_ = [x for _, x in env if isinstance(x, Local) and x.shape]
        if locals_ and self.r.random() < 0.6:
            return self.using(self.r.choice(locals_), t, env, d)
        fit = [f for f in self.functions if f[2] == t and not (f[3] and self.loops)]
        if not fit:
            return self.e(t, env, d - 1)
        name, args, _, _ = self.r.choice(fit)
        return f"({name} {' '.join(self.e(a, env, d - 1) for a in args)})"

    def field(self, t, env, d):
        fit = [(x, f) for x in self.records for f, of in x[1] if of == t]
        if not fit:
            return self.branch(t, env, d)
        x, f = self.r.choice(fit)
        how = self.r.random()
        if how < 0.4:
            return f"({self.e(x, env, d - 1)}).{f}"
        if how < 0.7 and self.field_types[f] == t:
            return f"(get_{f} {self.e(x, env, d - 1)})"
        return f"(.{f} {self.e(x, env, d - 1)})"

    def when(self, t, env, d):
        r = self.r
        of = r.choice([INT, STRING, CHAR, "Shape", ("Tree", INT), *[x for x in self.types if x[0] in ("Maybe", "Tree", "Pair")]])
        rows = []

        def row(pattern: str, more=()):
            rows.append(f"{pattern} -> {self.e(t, [*env, *more], d - 1)}")

        if of in (INT, STRING, CHAR):
            for x in {self.leaf(of, env).strip("()") for _ in range(3)}:
                if not x.startswith("-"):
                    row(x)
            n = self.name(env)
            row(n, [(n, of)])
        elif of == "Shape":
            left = r.sample(self.shape, r.randint(2, 4))
            for name, x in left:
                n = self.name(env)
                if x is None:
                    row(name)
                elif isinstance(x, tuple) and x[0] == "Rec" and r.random() < 0.7:
                    inside = list(env)
                    parts = []
                    for f, y in x[1]:
                        n = self.name(inside)
                        inside.append((n, y))
                        parts.append(f"{f} = {n}")
                    row(f"{name} {{ {', '.join(parts)} }}", inside[len(env):])
                else:
                    row(f"{name} {n}", [(n, x)])
            row("_")
        elif of[0] == "Maybe":
            n = self.name(env)
            row(f"Just {n}", [(n, of[1])])
            row("Nothing")
        elif of[0] == "Tree":
            a = self.name(env)
            b = self.name([*env, (a, None)])
            row("Leaf")
            if r.random() < 0.6:
                row(f"Node {{ left = Node {{ value = {a} }}, right = {b} }}", [(a, of[1]), (b, of)])
            row(f"Node {{ value = {a}, left = {b} }}", [(a, of[1]), (b, of)])
        else:
            a = self.name(env)
            b = self.name([*env, (a, None)])
            row(f"Pair {{ first = {a}, second = {b} }}", [(a, of[1]), (b, of[2])])
        return f"(when {self.arg(of, env, d - 1)} is {{ " + " ;; ".join(rows) + " })"

    def applied(self, t, env, d):
        of = self.any_type()
        how = self.r.random()
        if how < 0.4:
            return f"({self.arg(of, env, d - 1)} |> {self.function(('Fn', of, t), env, d - 1)})"
        mid = self.any_type()
        first = self.function(("Fn", of, mid), env, d - 1)
        if mid not in PLAIN:  # `Set.fromArray []` for one that ignores it would be of no type
            first = f"({first} : {geng(('Fn', of, mid))})"
        return f"(({first} >> {self.function(('Fn', mid, t), env, d - 1)}) {self.arg(of, env, d - 1)})"

    def held(self, t, env, d):
        """Functions kept in an array or a record, and called from it."""
        of = self.any_type()
        fn = ("Fn", of, t)
        n = self.name(env)
        if self.r.random() < 0.5:
            m = self.name([*env, (n, None)])
            taken = [*env, (n, None), (m, None)]
            fs = ", ".join(self.function(fn, taken, d - 2) for _ in range(self.r.randint(1, 3)))
            return self.block([f"{n} : {geng(of)}", f"{n} = {self.e(of, taken, d - 1)}"], f"Array.foldl (\\{m} _ -> {m} {n}) {self.e(t, [*env, (n, of)], d - 2)} [ {fs} ]")
        taken = [*env, (n, None)]
        return self.block([f"{n} : {{ able : {geng(fn)}, beta : {geng(of)} }}", f"{n} = {{ able = {self.function(fn, taken, d - 1)}, beta = {self.e(of, taken, d - 1)} }}"], f"{n}.able {n}.beta")

    def loop(self, t, env, d):
        """A fold, whose step may use all that is around it."""
        if self.loops >= 2:
            return self.e(t, env, d - 1)
        r = self.r
        over = r.choice([x for x in self.types if x[0] in ("Array", "Dict", "Set")])
        self.loops += 1
        start = self.e(t, env, d - 1)
        inside, names, kinds = list(env), [], []
        kinds = {"Array": [over[1]], "Set": [over[1]], "Dict": list(over[1:])}[over[0]]
        which = r.choice(["foldl", "foldl", "foldr"])
        if over[0] == "Array" and r.random() < 0.3:
            which, kinds = "indexedFoldl", [INT, *kinds]
        for k in [*kinds, t]:
            n = self.name(inside)
            inside.append((n, k))
            names.append(n)
        step = self.e(t, inside, d - 1)
        self.loops -= 1
        return f"({over[0]}.{which} (\\{' '.join(names)} -> {step}) {start} {self.arg(over, env, d - 1)})"

    def recursion(self, t, env, d):
        """A local function that calls itself a few times, at its end or not."""
        if self.loops >= 2:
            return self.e(t, env, d - 1)
        r = self.r
        self.loops += 1
        go = self.name(env)
        n = self.name([*env, (go, None)])
        a = self.name([*env, (go, None), (n, None)])
        inside = [*env, (go, None), (n, INT), (a, t)]
        if r.random() < 0.6:
            body = f"if {n} <= 0 then {a} else {go} ({n} - 1) {self.e(t, inside, d - 1)}"
        else:
            m = self.name(inside)
            body = f"if {n} <= 0 then {a} else {self.block([f'{m} = {go} ({n} - 1) {self.e(t, [*inside, (m, None)], d - 2)}'], self.e(t, [*inside, (m, t)], d - 1))}"
        self.loops -= 1
        return self.block([f"{go} : Int -> {geng(t)} -> {geng(t)}", f"{go} {n} {a} = {body}"], f"{go} {r.randint(1, 5)} {self.e(t, [*env, (go, None)], d - 1)}")

    # ------------------------------------------------------- each type's own

    def integer(self, t, env, d):
        r, e = self.r, lambda x=t: self.e(x, env, d - 1)
        module = "Bitwise"
        if r.random() < 0.55:
            return f"({e()} {r.choice(['+', '-', '*', '+'])} {e()})"
        if r.random() < 0.4:
            return f"({module}.{r.choice(['and', 'or', 'xor'])} {e()} {e()})"
        if r.random() < 0.3:
            return f"({module}.{r.choice(['shiftLeftBy', 'shiftRightBy', 'shiftRightZfBy'])} {r.randint(0, 9)} {e()})"
        if r.random() < 0.3:
            return f"({e()} // {self.divisor(t)})"
        if t == INT:
            return r.choice(
                [
                    lambda: f"(Array.length {self.arg(r.choice([x for x in self.types if x[0] == 'Array']), env, d - 1)})",
                    lambda: f"(Dict.count {self.arg(r.choice([x for x in self.types if x[0] == 'Dict']), env, d - 1)})",
                    lambda: f"(Set.count {self.arg(r.choice([x for x in self.types if x[0] == 'Set']), env, d - 1)})",
                    lambda: f"(String.count {e(STRING)})",
                    lambda: f"(UInt8.toInt {e(UINT8)})",
                    lambda: f"(Int64.toIntWrap {e(INT64)})",
                    lambda: f"(Char.toCode {e(CHAR)})",
                    lambda: f"(modBy {r.choice([2, 3, 7, 10])} {e()})",
                ]
            )()
        return {INT64: lambda: f"(Int64.fromInt {e(INT)})", UINT8: lambda: f"(UInt8.fromIntWrap {e(INT)})"}[t]()

    def divisor(self, t) -> str:
        n = self.r.choice([2, 3, 7, 10])
        return {INT: lit(self.r.choice([n, -n, -1])), INT64: f"(Int64.fromInt {n})", UINT8: f"(UInt8.fromIntWrap {n})"}[t]

    def fraction(self, t, env, d):
        if self.r.random() < 0.25:
            return f"(toFloat {self.e(INT, env, d - 1)})"
        return f"({self.e(t, env, d - 1)} {self.r.choice(['+', '-', '*', '/'])} {self.e(t, env, d - 1)})"

    def char(self, t, env, d):
        return f"(Maybe.withDefault {self.e(CHAR, env, d - 1)} (Array.get {self.e(INT, env, d - 1)} (String.toArray {self.e(STRING, env, d - 1)})))"

    def test(self, t, env, d):
        r = self.r
        how = r.random()
        if how < 0.5:
            of = r.choice([INT, INT, STRING, CHAR, INT64, UINT8, FLOAT])
            return f"({self.arg(of, env, d - 1)} {r.choice(['<', '<=', '>', '>=', '==', '/='])} {self.e(of, env, d - 1)})"
        if how < 0.65:
            of = r.choice([x for x in self.types if x[0] != "Fn"])
            return f"({self.arg(of, env, d - 1)} {r.choice(['==', '/='])} {self.e(of, env, d - 1)})"
        if how < 0.9:
            return f"({self.e(BOOL, env, d - 1)} {r.choice(['&&', '||'])} {self.e(BOOL, env, d - 1)})"
        return f"(not {self.e(BOOL, env, d - 1)})"

    def text(self, t, env, d):
        r = self.r
        how = r.random()
        if how < 0.5:
            return f"(String.takeFirst 9 ({self.e(STRING, env, d - 1)} ++ {self.e(STRING, env, d - 1)}))"
        if how < 0.6:
            return f"(String.fromChar {self.e(CHAR, env, d - 1)})"
        if how < 0.7:
            return f"(String.reverse {self.e(STRING, env, d - 1)})"
        return f"(String.takeFirst 12 (inspect {self.arg(self.any_type(), env, d - 1)}))"

    def record(self, t, env, d):
        here = [n for n, x in env if x == t]
        f, of = self.r.choice(t[1])
        if here and self.r.random() < 0.6:
            n = self.r.choice(here)
            return f"{{ {n} | {f} = {self.e(of, env, d - 1)} }}"
        if self.field_types[f] == of and self.r.random() < 0.3:
            return f"(set_{f} {self.e(of, env, d - 1)} {self.e(t, env, d - 1)})"
        return "{ " + ", ".join(f"{n} = {self.e(x, env, d - 1)}" for n, x in t[1]) + " }"

    def array(self, t, env, d):
        r, of = self.r, t[1]
        e, some = lambda x=t: self.e(x, env, d - 1), lambda x: self.function(("Fn", x, of), env, d - 1)
        other = r.choice([x for x in self.types if x[0] == "Array"])
        ways = [
            lambda: f"(Array.takeFirst 6 (Array.pushLast {e(of)} {e()}))",
            lambda: f"(Array.takeFirst 6 (Array.append {e()} {e()}))",
            lambda: f"(Array.set {r.randint(-2, 4)} {e(of)} {e()})",
            lambda: f"(Array.map {some(other[1])} {self.arg(other, env, d - 1)})",
            lambda: f"(Array.keepIf {self.function(('Fn', of, BOOL), env, d - 1)} {e()})",
            lambda: f"(Array.reverse {e()})",
            lambda: f"(Array.initialize {r.randint(0, 5)} {r.randint(-2, 3)} {some(INT)})",
            lambda: f"(Array.slice {r.randint(-3, 3)} {r.randint(-3, 5)} {e()})",
            lambda: f"(Array.sortBy {self.function(('Fn', of, r.choice([INT, STRING, CHAR])), env, d - 1)} {e()})",
            lambda: f"(Array.takeFirst 6 (Array.mapAndFlatten {self.function(('Fn', other[1], t), env, d - 1)} {self.arg(other, env, d - 1)}))",
            lambda: f"(Array.update {r.randint(-2, 4)} {self.function(('Fn', of, of), env, d - 1)} {e()})",
        ]
        for x in self.types:
            if x[0] == "Dict" and x[2] == of:
                ways.append(lambda x=x: f"(Dict.values {e(x)})")
            if x[0] in ("Set", "Dict") and x[1] == of:
                ways.append(lambda x=x: f"({x[0]}.{'keys' if x[0] == 'Dict' else 'toArray'} {self.arg(x, env, d - 1)})")
        return r.choice(ways)()

    def maybe(self, t, env, d):
        of = t[1]
        how = self.r.random()
        if how < 0.4:
            return f"(Just {self.e(of, env, d - 1)})"
        if how < 0.7:
            return f"(Array.get {self.e(INT, env, d - 1)} {self.e(('Array', of), env, d - 1)})"
        other = self.any_type()
        return f"(Maybe.map {self.function(('Fn', other, of), env, d - 1)} {self.arg(('Maybe', other), env, d - 1)})"

    def dict(self, t, env, d):
        _, k, v = t
        e = lambda x=t: self.e(x, env, d - 1)  # noqa: E731
        return self.r.choice(
            [
                lambda: f"(Dict.set {e(k)} {e(v)} {e()})",
                lambda: f"(Dict.remove {e(k)} {e()})",
                lambda: f"(Dict.union {e()} {e()})",
                lambda: f"(Dict.map {self.function(('Fn', k, v, v), env, d - 1)} {e()})",
                lambda: f"(Dict.keepIf {self.function(('Fn', k, v, BOOL), env, d - 1)} {e()})",
                lambda: f"(Dict.update {e(k)} {self.function(('Fn', ('Maybe', v), ('Maybe', v)), env, d - 1)} {e()})",
            ]
        )()

    def set(self, t, env, d):
        e = lambda x=t: self.e(x, env, d - 1)  # noqa: E731
        return self.r.choice([lambda: f"(Set.set {e(t[1])} {e()})", lambda: f"(Set.remove {e(t[1])} {e()})", lambda: f"(Set.union {e()} {e()})", lambda: f"(Set.fromArray {e(('Array', t[1]))})"])()

    def tree(self, t, env, d):
        return f"(Node {{ left = {self.e(t, env, d - 2)}, value = {self.e(t[1], env, d - 1)}, right = {self.e(t, env, d - 2)} }})"

    def pair(self, t, env, d):
        return f"(Pair {{ first = {self.e(t[1], env, d - 1)}, second = {self.e(t[2], env, d - 1)} }})"

    # --------------------------------------------------------------- programs

    def program(self, functions: int, depth: int) -> str:
        r = self.r
        made = []
        for i in range(functions):
            args = [self.any_type(0.4) for _ in range(r.randint(1, 3))]
            t = self.any_type(0.4)
            self.size = 0
            env: list = []
            for a in args:
                env.append((self.name(env), a))
            before = len(self.functions)
            body = self.e(t, env, depth)
            assert len(self.functions) == before
            costly = "fold" in body or " go " in body or any(f" {f[0]} " in body or f"({f[0]} " in body for f in self.functions if f[3])
            made.append(f"f{i} : {' -> '.join(geng(a) for a in args)} -> {geng(t)}\nf{i} {' '.join(n for n, _ in env)} =\n{laid(body)}\n")
            self.functions.append((f"f{i}", args, t, costly))
        rows = []
        for name, args, _, _ in self.functions:
            for _ in range(3):
                rows.append(f'"{name} " ++ inspect ({name} {" ".join(self.leaf(a, []) for a in args)})')
        fields = ""
        for f in FIELDS:
            t = geng(self.field_types[f])
            fields += f"get_{f} : {{ e | {f} : {t} }} -> {t}\nget_{f} it =\n    it.{f}\n\n\nset_{f} : {t} -> {{ e | {f} : {t} }} -> {{ e | {f} : {t} }}\nset_{f} to it =\n    {{ it | {f} = to }}\n\n\n"
        shape = "\n    | ".join(n + (f" {geng(of)}" if of is not None else "") for n, of in self.shape)
        main = "main : Task Never {}\nmain =\n    Console.write\n        (String.join \"\\n\"\n            [ " + "\n            , ".join(rows) + "\n            ]\n            ++ \"\\n\"\n        )\n"
        return f"{HEAD}\n\ntype Shape\n    = {shape}\n\n\ntype Tree a\n    = Leaf\n    | Node {{ left : Tree a, value : a, right : Tree a }}\n\n\ntype Pair a b\n    = Pair {{ first : a, second : b }}\n\n\n{fields}" + "\n\n".join(made) + "\n\n" + main


HEAD = """module Main exposing (main)

import Array exposing (Array)
import Bitwise
import Char exposing (Char)
import Console
import Dict exposing (Dict)
import Int64
import Maybe exposing (Maybe(..))
import Set exposing (Set)
import String exposing (String)
import Task exposing (Task)
import UInt8
"""


def laid(text: str) -> str:
    """`(let { a ;; b } in c)` and `(when x is { p -> e ;; q -> f })`, written
    on one line here, over lines as Geng has them."""
    out: list[str] = []
    line, column = "    ", 4
    stack: list[int] = []
    i = 0
    quote = ""

    def fresh(at: int) -> None:
        nonlocal line
        out.append(line.rstrip())
        line = " " * at

    while i < len(text):
        c = text[i]
        if quote:
            line += c
            if c == quote:
                quote = ""
            i += 1
        elif c == '"' or c == "'":
            quote = c
            line += c
            i += 1
        elif text.startswith("let { ", i):
            at = len(line)
            line += "let"
            stack.append(at)
            fresh(at + 4)
            i += 6
        elif text.startswith(" } in ", i) and stack and stack[-1] >= 0:
            at = stack.pop()
            fresh(at)
            line += "in"
            fresh(at)
            i += 6
        elif text.startswith(" is { ", i):
            line += " is"
            at = len(line) - len(line.lstrip()) + 4
            stack.append(-at)
            fresh(at)
            i += 6
        elif text.startswith(" ;; ", i):
            at = stack[-1]
            fresh(at + 4 if at >= 0 else -at)
            i += 4
        elif text.startswith(" })", i) and stack and stack[-1] < 0 and closes(text, i):
            stack.pop()
            i += 2
        else:
            line += c
            i += 1
    out.append(line)
    return "\n".join(out)


def closes(text: str, i: int) -> bool:
    """Whether the brace at I + 1 ends a `when`'s rows, and not a record."""
    depth, k, quote = 0, i, ""
    # back to the brace it matches
    k = i
    while k >= 0:
        c = text[k]
        if c == '"':
            k = text.rfind('"', 0, k)
        elif c == "}" and k != i + 1:
            depth += 1
        elif c == "{":
            if not depth:
                return text.startswith(" is { ", k - 4)
            depth -= 1
        k -= 1
    return False


def split(text: str, r: random.Random) -> dict[str, str]:
    """The program TEXT, as `geng fmt` leaves it, over several modules, by name: its types in one, what
    reads and sets a field in one, its functions in some more, each of which
    calls those before it, and `main` in `Main`. Where a module's functions are
    called by its name, they are `g0`, `g1` ... in it as in every other such, so
    two modules have a function of one name; else they keep theirs."""
    _, *blocks = text.split("\n\n\n")
    kinds = [b for b in blocks if b.startswith("type ")]
    fields = [b for b in blocks if re.match(r"[gs]et_", b)]
    made = [b.strip("\n") for b in blocks if re.match(r"f\d+ :", b)]
    main = blocks[-1]
    assert len(kinds) + len(fields) + len(made) + 1 == len(blocks) and main.startswith("main :")
    groups: list[list[str]] = [[]]
    for b in made:
        if groups[-1] and r.random() < 0.6:
            groups.append([])
        groups[-1].append(b)
    homes, called, own = {}, {}, {}
    for g, group in enumerate(groups):
        module, short = r.choice([f"Part{g}", f"Parts.Part{g}"]), r.choice([None, "", f"P{g}"])
        for k, b in enumerate(group):
            f = b.split(" ", 1)[0]
            homes[f] = (module, short)
            own[f] = f if short is None else f"g{k}"
            called[f] = f if short is None else f"{short or module}.g{k}"

    def within(b: str, module: str) -> str:
        def one(m: re.Match) -> str:
            f = m.group(0)
            return f if f not in homes else own[f] if homes[f][0] == module else called[f]

        return re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|(?<![\w.])f\d+\b', one, b)

    def whole(module: str, exposed: str, body: list[str]) -> str:
        said = "\n\n\n".join(body)
        lines = [line for line in HEAD.split("\n")[2:] if line]
        if module != "Kinds":
            lines.append("import Kinds exposing (Pair(..), Shape(..), Tree(..))")
        if module not in ("Kinds", "Fields"):
            lines.append("import Fields exposing (" + ", ".join(b.split(" ", 1)[0] for b in fields) + ")")
            for name, short in dict.fromkeys(homes.values()):
                if name == module:
                    break
                lines.append(f"import {name}" + (f" exposing ({', '.join(f for f in homes if homes[f][0] == name)})" if short is None else f" as {short}" if short else ""))
        return f"module {module} exposing ({exposed})\n\n" + "\n".join(lines) + "\n\n\n" + said + "\n"

    modules = {"Kinds": whole("Kinds", "Pair(..), Shape(..), Tree(..)", kinds), "Fields": whole("Fields", ", ".join(b.split(" ", 1)[0] for b in fields), fields)}
    for group in groups:
        names = [b.split(" ", 1)[0] for b in group]
        module = homes[names[0]][0]
        modules[module] = whole(module, ", ".join(own[f] for f in names), [within(b, module) for b in group])
    modules["Main"] = whole("Main", "main", [within(main, "Main")])
    return modules
