"""`fuzz.py`'s `data` part (`docs/m4-lemmas.md` §LM56): random functions over
arrays, a list of the program's own, bytes, dicts, sets, records, `BigInt`,
`Int64` and functions they are given, which match, loop, recur, fold and call each
other, with claims about lengths, sums, counts, contents and sizes.

An expression is its text and a function of the environment, a dict, which is
evaluated here as the program would run: `Int` wraps, and a measure in a claim
does not. A claim is fitted to what a function answers for small arguments, so
that many are true and the rest are nearly so. What a function relies on, a
callee's promise or a lemma's, is known only if that one was proved too, so a
function that calls one refused is not judged. An index or an argument outside
what a callee requires, met while an accepted function is evaluated, is a proof
of something false as well (`Broken`)."""

from __future__ import annotations

import random

LOW, HIGH = -(2**31), 2**31 - 1

PRELUDE = '''

type Items
    = End
    | More { head : Int, tail : Items }


type alias Kept =
    { ys : Array Int, n : Int where n == Array.length ys }


type alias Summed =
    { zs : Array Int, s : Int where s == sumOf zs }


@measure
total : Items -> Int
total p =
    when p is
        End ->
            0

        More { head, tail } ->
            head + total tail


@measure
count : Items -> Int
count p =
    when p is
        End ->
            0

        More { tail } ->
            1 + count tail


@measure
below : Int -> Items -> Int
below k p =
    when p is
        End ->
            0

        More { head, tail } ->
            if head < k then
                1 + below k tail

            else
                below k tail


@measure
sumOf : Array Int -> Int
sumOf xs =
    Array.foldl (\\x n -> n + x) 0 xs


@measure
small : Array Int -> Int
small xs =
    Array.foldl
        (\\x n ->
            if x < 3 then
                n + 1

            else
                n
        )
        0
        xs


@measure
folded : Array Int -> Int
folded xs =
    Array.foldr (\\x n -> n * 2 + x) 1 xs


'''


class OutOfTurns(Exception):
    """Too long to evaluate: nothing is learnt."""


class Broken(Exception):
    """A requirement not met where the program calls something."""


class Given:
    """A function an argument is: its text, for a report, and what it answers."""

    def __init__(self, text: str, value):
        self.text, self.value = text, value

    def __call__(self, x: int) -> int:
        return self.value(x)

    def __repr__(self) -> str:
        return f"<{self.text}>"


def wrap32(n: int) -> int:
    return (n + 2**31) % 2**32 - 2**31


def wrap64(n: int) -> int:
    return (n + 2**63) % 2**64 - 2**63


GIVEN = {
    "F": [Given("x", lambda x: x), Given("0", lambda x: 0), Given("x + 1", lambda x: wrap32(x + 1)), Given("negate x", lambda x: wrap32(-x)), Given("x // 2", lambda x: int(x / 2)),
          Given("x * x", lambda x: wrap32(x * x)), Given("2147483647", lambda x: 2**31 - 1), Given("-2147483648", lambda x: -(2**31))],
    "G": [Given("0", lambda x: 0), Given("99", lambda x: 99), Given("modBy 100 x", lambda x: x % 100), Given("clamp 0 99 x", lambda x: max(0, min(99, x))), Given("Bitwise.and 1 x", lambda x: x & 1)],
}  # fmt: skip


def folded(xs) -> int:
    n = 1
    for x in reversed(xs):
        n = n * 2 + x
    return n


# What a claim may say of a value of each type: the term, and its exact value.
TERMS = {
    "I": [("{}", lambda v: v)],
    "A": [("Array.length {}", len), ("sumOf {}", sum), ("small {}", lambda v: sum(x < 3 for x in v)), ("folded {}", folded)],
    "L": [("total {}", sum), ("count {}", len), ("below 2 {}", lambda v: sum(x < 2 for x in v))],
    "Y": [("Bytes.length {}", len)],
    "D": [("Dict.count {}", len)],
    "T": [("Set.count {}", len)],
    "B": [("{}", lambda v: v)],
    "W": [("{}", lambda v: v)],
    "E": [("Array.length {}", len), ("sumOf {}", sum), ("small {}", lambda v: sum(x < 3 for x in v))],
    "K": [("{}.n", lambda v: v["n"]), ("Array.length {}.ys", lambda v: len(v["ys"])), ("sumOf {}.ys", lambda v: sum(v["ys"]))],
    "S": [("{}.s", lambda v: v["s"]), ("sumOf {}.zs", lambda v: sum(v["zs"])), ("Array.length {}.zs", lambda v: len(v["zs"]))],
}
TYPES = {"I": "Int", "A": "Array Int", "L": "Items", "Y": "Bytes", "D": "Dict Int Int", "E": "Array (e# : Int where 0 <= e# && e# < 100)", "K": "Kept", "S": "Summed",
         "T": "Set Int", "B": "BigInt", "W": "Int64", "F": "(Int -> Int)", "G": "(Int -> (n# : Int where 0 <= n# && n# < 100))"}  # fmt: skip
# `n` and `s` are fields, and a name in a signature must be read by a claim.
ARGS = {"a": "I", "xs": "A", "p": "L", "b": "Y", "d": "D", "es": "E", "t": "T", "m": "B", "w": "W", "g": "F", "u": "G"}
# What an argument may be required to be: whose it is, the text, its value.
NEEDS = [
    ("a", "0 <= a", lambda e: 0 <= e["a"]),
    ("a", "0 <= a && a < Array.length xs", lambda e: 0 <= e["a"] < len(e["xs"])),
    ("a", "0 <= a && a <= Bytes.length b", lambda e: 0 <= e["a"] <= len(e["b"])),
    ("a", "0 < a && a < 1000", lambda e: 0 < e["a"] < 1000),
    ("xs", "0 < Array.length xs", lambda e: len(e["xs"]) > 0),
    ("a", "Dict.member a d", lambda e: e["a"] in e["d"]),
    ("a", "0 <= a && a < Array.length es", lambda e: 0 <= e["a"] < len(e["es"])),
    ("es", "Array.length es == Array.length xs", lambda e: len(e["es"]) == len(e["xs"])),
    ("xs", "Array.length xs <= Bytes.length b", lambda e: len(e["xs"]) <= len(e["b"])),
    ("a", "Set.member a t", lambda e: e["a"] in e["t"]),
    ("t", "0 < Set.count t", lambda e: len(e["t"]) > 0),
    ("m", "0 <= m", lambda e: e["m"] >= 0),
    ("m", "BigInt.fromInt a <= m", lambda e: e["a"] <= e["m"]),
    ("w", "0 <= w && w < 1000", lambda e: 0 <= e["w"] < 1000),
]


def held(t: str, v):
    """V where it becomes a T of the program's: an argument, an answer or a
    `let` with a signature. A record nothing has named owes no invariant."""
    if t == "K" and v["n"] != len(v["ys"]) or t == "S" and v["s"] != sum(v["zs"]):
        raise Broken(f"the invariant of {TYPES[t]}, with {v}")
    if t == "E" and any(not 0 <= x < 100 for x in v):
        raise Broken(f"an element's `0 <= e && e < 100`, with {v}")
    if t == "G" and not isinstance(v, Given):

        def answers(x):
            n = v(x)
            if not 0 <= n < 100:
                raise Broken(f"a given function's `0 <= n && n < 100`, with {n} of {x}")
            return n

        return answers
    return v


def big(n: int) -> int:
    if n.bit_length() > 3000:
        raise OutOfTurns
    return n


def sized(v):
    if len(v) > 4000:
        raise OutOfTurns
    return v


def cut(v, lo: int, hi: int):
    """`Array.slice` and `Bytes.slice`: a negative end counts from the end."""
    n = len(v)
    lo, hi = (max(0, n + k) if k < 0 else min(n, k) for k in (lo, hi))
    return v[lo:hi] if lo < hi else v[:0]


# Claims of a whole answer: what it is, or what is in it.
WHOLE = {
    "A": [("r == xs", lambda e, v: v == e["xs"]), ("r == Array.pushLast a xs", lambda e, v: v == e["xs"] + (e["a"],)), ("r == Array.slice 0 a xs", lambda e, v: v == cut(e["xs"], 0, e["a"])),
          ("r /= xs", lambda e, v: v != e["xs"]), ("Array.slice 0 (Array.length xs) r == xs", lambda e, v: v[: len(e["xs"])] == e["xs"]), ("Array.slice 0 (Array.length r) xs == r", lambda e, v: e["xs"][: len(v)] == v)],
    "Y": [("r == b", lambda e, v: v == e["b"]), ("r == Bytes.slice 0 a b", lambda e, v: v == cut(e["b"], 0, e["a"])), ("r /= b", lambda e, v: v != e["b"]), ("Bytes.slice 0 (Bytes.length r) b == r", lambda e, v: e["b"][: len(v)] == v)],
    "D": [("Dict.member a r", lambda e, v: e["a"] in v), ("not (Dict.member a r)", lambda e, v: e["a"] not in v), ("Dict.member a r == Dict.member a d", lambda e, v: (e["a"] in v) == (e["a"] in e["d"])),
          ("Dict.member a d || Dict.count r <= Dict.count d", lambda e, v: e["a"] in e["d"] or len(v) <= len(e["d"]))],
    "T": [("Set.member a r", lambda e, v: e["a"] in v), ("not (Set.member a r)", lambda e, v: e["a"] not in v), ("Set.member a r == Set.member a t", lambda e, v: (e["a"] in v) == (e["a"] in e["t"])),
          ("Set.member a t || Set.count r <= Set.count t", lambda e, v: e["a"] in e["t"] or len(v) <= len(e["t"]))],
    "I": [("Set.member r t", lambda e, v: v in e["t"]), ("Dict.member r d", lambda e, v: v in e["d"]), ("r == 0 || Dict.member a d", lambda e, v: v == 0 or e["a"] in e["d"]), ("0 <= r && (r < Array.length xs || r == 0)", lambda e, v: 0 <= v and (v < len(e["xs"]) or v == 0))],
}  # fmt: skip


class Maker:
    """One module, made from R. INTEGER is `fuzz.py`'s `number` and TEST its
    `test`, the arithmetic; WRAP its `Int`."""

    def __init__(self, r: random.Random, integer, test, wrap):
        self.r, self.arithmetic, self.compare, self.wrap = r, integer, test, wrap
        self.made: dict[str, dict] = {}
        self.fresh = self.serial = 0
        self.lemmas: list[str] = []
        self.new: set[str] = set()

    def name(self, stem: str) -> str:
        self.fresh += 1
        return f"{stem}{self.fresh}"

    def type(self, t: str) -> str:
        """A signature may not name two things alike."""
        return TYPES[t].replace("#", self.name("")) if "#" in TYPES[t] else TYPES[t]

    def of(self, env: dict, t: str) -> list[str]:
        return [v for v, k in env.items() if k == t]

    # EXPRESSIONS

    def expr(self, t: str, env: dict, d: int):
        if d > 0 and self.r.random() < 0.18:
            called = self.call(t, env, d - 1)
            if called:
                return called
        if d > 0 and self.r.random() < 0.12:
            (ct, c), (at, a), (bt, b) = self.test(env, d - 1), self.expr(t, env, d - 1), self.expr(t, env, d - 1)
            return f"(if {ct} then {at} else {bt})", lambda e: a(e) if c(e) else b(e)
        return getattr(self, "expr" + t)(env, d)

    def small(self, env: dict):
        """An `Int` that is mostly a name or a small number, for an index."""
        if self.r.random() < 0.6:
            v = self.r.choice(self.of(env, "I"))
            return v, lambda e: e[v]
        k = self.r.choice([0, 0, 1, 1, 2, 3, -1, -2])
        return (f"({k})" if k < 0 else str(k)), lambda e: k

    def exprI(self, env: dict, d: int):
        ints = self.of(env, "I")
        how = self.r.randrange(22) if d > 0 else 9
        if how == 0:
            at, a = self.expr("A", env, d - 1)
            return f"(Array.length {at})", lambda e: len(a(e))
        if how == 1:
            at, a = self.expr("L", env, d - 1)
            m, f = self.r.choice([("total", sum), ("count", len), ("below 2", lambda v: sum(x < 2 for x in v))])
            return f"({m} {at})", lambda e: self.wrap(f(a(e)))
        if how == 2:
            at, a = self.expr("A", env, d - 1)
            it, i = self.small(env)

            def got(e):
                v, k = a(e), i(e)
                k = k + len(v) if k < 0 else k
                return v[k] if 0 <= k < len(v) else -7

            return f"(Array.get {it} {at} |> Maybe.withDefault (-7))", got
        if how in (3, 4):
            # an index the checker must show is inside
            v = self.r.choice(self.of(env, "A") + self.of(env, "E"))
            it, i = self.small(env)

            def proven(e):
                if not 0 <= i(e) < len(e[v]):
                    raise Broken(f"Array.getProven {it} {v}, with {i(e)} of {len(e[v])}")
                return e[v][i(e)]

            inside = f"(Array.getProven {it} {v})"
            if self.r.random() < 0.2:
                return inside, proven
            test = self.r.choice([(f"0 <= {it} && {it} < Array.length {v}", lambda e: 0 <= i(e) < len(e[v])), (f"{it} >= 0 && {it} <= Array.length {v} - 1", lambda e: 0 <= i(e) <= len(e[v]) - 1), (f"{it} < Array.length {v}", lambda e: i(e) < len(e[v])), (f"{it} >= 0 && {it} <= Array.length {v}", lambda e: 0 <= i(e) <= len(e[v]))])  # fmt: skip
            return f"(if {test[0]} then {inside} else 0)", lambda e: proven(e) if test[1](e) else 0
        if how == 5:
            t = self.r.choice(["K", "S"])
            at, a = self.expr(t, env, d - 1)
            field = {"K": "n", "S": "s"}[t]
            return f"{at}.{field}" if at.startswith("(") or at.isidentifier() else f"({at}).{field}", lambda e: a(e)[field]
        if how == 6:
            at, a = self.expr("Y", env, d - 1)
            return f"(Bytes.length {at})", lambda e: len(a(e))
        if how == 7:
            return self.fold("I", env, d)
        if how in (10, 11):
            at, a = self.expr("D", env, d - 1)
            it, i = self.small(env)
            if how == 10:
                return f"(Dict.count {at})", lambda e: len(a(e))
            return f"(Dict.get {it} {at} |> Maybe.withDefault 0)", lambda e: a(e).get(i(e), 0)
        if how == 12:
            k, x, acc = self.name("k"), self.name("x"), self.name("acc")
            (at, a), (ft, f) = self.expr("D", env, d - 1), self.expr("I", {**env, k: "I", x: "I", acc: "I"}, d - 1)

            def along(e):
                now = 0
                for key, item in sorted(a(e).items()):
                    now = f({**e, k: key, x: item, acc: now})
                return now

            return f"(Dict.foldl (\\{k} {x} {acc} -> {ft}) 0 {at})", along
        if how in (14, 15):
            at, a = self.expr("T", env, d - 1)
            if how == 14:
                return f"(Set.count {at})", lambda e: len(a(e))
            x, acc = self.name("x"), self.name("acc")
            ft, f = self.expr("I", {**env, x: "I", acc: "I"}, d - 1)

            def through(e):
                now = 0
                for item in sorted(a(e)):
                    now = f({**e, x: item, acc: now})
                return now

            return f"(Set.foldl (\\{x} {acc} -> {ft}) 0 {at})", through
        if how in (16, 17):
            g, (it, i) = self.r.choice(self.of(env, "F") + self.of(env, "G")), self.expr("I", env, d - 1)
            return f"({g} {it})", lambda e: e[g](i(e))
        if how == 18:
            at, a = self.expr("B", env, d - 1)
            return f"(BigInt.toInt {at} |> Maybe.withDefault 0)", lambda e: v if LOW <= (v := a(e)) <= HIGH else 0
        if how == 19:
            at, a = self.expr("W", env, d - 1)
            return f"(Int64.toIntWrap {at})", lambda e: wrap32(a(e))
        return self.arithmetic(self.r, ints, max(0, min(d, 2)))

    def exprF(self, env: dict, d: int):
        if d <= 0 or self.r.random() < 0.5:
            v = self.r.choice(self.of(env, "F") + self.of(env, "G"))
            return v, lambda e: e[v]
        x = self.name("x")
        bt, b = self.expr("I", {**env, x: "I"}, min(d - 1, 1))
        return f"(\\{x} -> {bt})", lambda e: lambda n: b({**e, x: n})

    def exprG(self, env: dict, d: int):
        """A function whose answers are within 0 to 99, or nearly."""
        if d <= 0 or self.r.random() < 0.4:
            v = self.r.choice(self.of(env, "G"))
            return v, lambda e: e[v]
        x = self.name("x")
        bt, b = self.expr("I", {**env, x: "I"}, min(d - 1, 1))
        u = self.r.choice(self.of(env, "G"))
        ways = [(f"modBy 100 {bt}", lambda e, n: n % 100), (f"clamp 0 99 {bt}", lambda e, n: max(0, min(99, n))), (f"max 0 {bt}", lambda e, n: max(0, n)), (f"Bitwise.and 63 {bt}", lambda e, n: n & 63),
                (f"99 - {u} {bt}", lambda e, n: 99 - e[u](n)), (f"{u} {bt} + 1", lambda e, n: e[u](n) + 1), (f"{u} {bt} // 2", lambda e, n: e[u](n) // 2)]  # fmt: skip
        ft, f = self.r.choice(ways)
        return f"(\\{x} -> {ft})", lambda e: lambda n: f(e, b({**e, x: n}))

    def exprT(self, env: dict, d: int):
        v = self.r.choice(self.of(env, "T"))
        if d <= 0 or self.r.random() < 0.25:
            if self.r.random() < 0.8:
                return v, lambda e: e[v]
            return "Set.empty", lambda e: frozenset()
        how = self.r.randrange(10)
        if how == 9:
            at, a = self.expr("A", env, d - 1)
            return f"(Set.fromArray {at})", lambda e: frozenset(a(e))
        at, a = self.expr("T", env, d - 1)
        it, i = self.small(env)
        if how <= 2:
            return f"(Set.set {it} {at})", lambda e: a(e) | {i(e)}
        if how <= 4:
            return f"(Set.remove {it} {at})", lambda e: a(e) - {i(e)}
        if how == 5:
            return f"(Set.toggle {it} {at})", lambda e: a(e) ^ {i(e)}
        if how == 6:
            x = self.name("x")
            ct, c = self.compare(self.r, [x, *self.of(env, "I")], 0)
            return f"(Set.keepIf (\\{x} -> {ct}) {at})", lambda e: frozenset(y for y in a(e) if c({**e, x: y}))
        if how == 7:
            ft, f = self.expr("F", env, d - 1)
            return f"(Set.map {ft} {at})", lambda e: frozenset(map(f(e), a(e)))
        bt, b = self.expr("T", env, d - 1)
        name, f = self.r.choice([("union", frozenset.union), ("intersect", frozenset.intersection), ("diff", frozenset.difference)])
        return f"(Set.{name} {at} {bt})", lambda e: f(a(e), b(e))

    def wide(self, t: str, env: dict, d: int):
        """`BigInt`, which has no end, and `Int64`, which wraps."""
        v = self.r.choice(self.of(env, t))
        module, fit = {"B": ("BigInt", big), "W": ("Int64", wrap64)}[t]
        k = self.r.choice([0, 1, 1, 2, 3, 10, 100, 2**31, 2**32 - 1, 2**53])
        if d <= 0 or self.r.random() < 0.15:
            if self.r.random() < 0.8:
                return v, lambda e: e[v]
            return f"({k} : {TYPES[t]})", lambda e: k
        how = self.r.randrange(10)
        if how <= 1:
            it, i = self.expr("I", env, d - 1)
            return f"({module}.fromInt {it})", i
        if how == 2 and t == "B":
            it, i = self.expr("W", env, d - 1)
            return f"(BigInt.fromInt64 {it})", i
        at, a = self.expr(t, env, d - 1)
        if how == 3:
            return f"(negate {at})", lambda e: fit(-a(e))
        bt, b = self.expr(t, env, d - 1) if self.r.random() < 0.5 else (str(k), lambda e: k)
        if how == 4:
            return f"({at} * {bt})", lambda e: fit(a(e) * b(e))
        if how == 5:
            name = self.r.choice(["min", "max"])
            return f"({name} {at} {bt})", lambda e: (min if name == "min" else max)(a(e), b(e))
        if how <= 7:
            return f"({at} - {bt})", lambda e: fit(a(e) - b(e))
        return f"({at} + {bt})", lambda e: fit(a(e) + b(e))

    def exprB(self, env: dict, d: int):
        return self.wide("B", env, d)

    def exprW(self, env: dict, d: int):
        return self.wide("W", env, d)

    def fold(self, t: str, env: dict, d: int):
        x, acc = self.name("x"), self.name("acc")
        at, a = self.expr(self.r.choice("AAE"), env, d - 1)
        st, s = self.expr(t, env, 0)
        ft, f = self.expr(t, {**env, x: "I", acc: t}, d - 1)
        left = self.r.random() < 0.7

        def run(e):
            v, now = a(e), s(e)
            for item in v if left else reversed(v):
                now = f({**e, x: item, acc: now})
                if isinstance(now, tuple):
                    sized(now)
            return now

        return f"(Array.fold{'l' if left else 'r'} (\\{x} {acc} -> {ft}) {st} {at})", run

    def exprA(self, env: dict, d: int):
        v = self.r.choice(self.of(env, "A"))
        if d <= 0 or self.r.random() < 0.15:
            if self.r.random() < 0.75:
                return v, lambda e: e[v]
            return "[]", lambda e: ()
        how = self.r.randrange(17)
        if how == 15:
            (ft, f), (at, a) = self.expr("F", env, d - 1), self.expr("A", env, d - 1)
            return f"(Array.map {ft} {at})", lambda e: tuple(map(f(e), a(e)))
        if how == 16:
            at, a = self.expr("T", env, d - 1)
            return f"(Set.toArray {at})", lambda e: tuple(sorted(a(e)))
        if how == 0:
            parts = [self.expr("I", env, d - 1) for _ in range(self.r.randint(1, 3))]
            return "[ " + ", ".join(p for p, _ in parts) + " ]", lambda e: tuple(f(e) for _, f in parts)
        if how == 11:
            return self.fold("A", env, d)
        if how == 10:
            t = self.r.choice(["K", "S"])
            at, a = self.expr(t, env, d - 1)
            field = {"K": "ys", "S": "zs"}[t]
            return f"{at}.{field}", lambda e: a(e)[field]
        if how == 12:
            return self.expr("E", env, d - 1)
        if how in (13, 14):
            # the index a callback is given, which it may rely on
            v = self.r.choice(self.of(env, "A") + self.of(env, "E"))
            k, x = self.name("k"), self.name("x")
            jt, j = self.r.choice([(k, lambda i, n: i), (k, lambda i, n: i), (f"(Array.length {v} - 1 - {k})", lambda i, n: n - 1 - i), (f"({k} + 1)", lambda i, n: i + 1), (f"({k} // 2)", lambda i, n: i // 2)])
            if how == 13:
                nt, n = f"(Array.length {v})", lambda e: len(e[v])
                if self.r.random() < 0.2:
                    nt, n = self.small(env)
                text = f"(Array.initialize {nt} 0 (\\{k} -> Array.getProven {jt} {v}))"
            else:
                w = self.r.choice(self.of(env, "A")) if self.r.random() < 0.3 else v
                nt, n = "", lambda e: len(e[w])
                text = f"(Array.indexedMap (\\{k} {x} -> Array.getProven {jt} {v} - {x}) {w})"

            def each(e):
                out = []
                for i in range(min(n(e), 4001)):
                    at = j(i, len(e[v]))
                    if not 0 <= at < len(e[v]):
                        raise Broken(f"Array.getProven {jt} {v}, with {at} of {len(e[v])}")
                    out.append(e[v][at] if how == 13 else self.wrap(e[v][at] - e[w][i]))
                return sized(tuple(out))

            return text, each
        at, a = self.expr("A", env, d - 1)
        if how in (1, 2):
            it, i = self.expr("I", env, d - 1)
            if how == 1:
                return f"(Array.pushLast {it} {at})", lambda e: sized(a(e) + (i(e),))
            return f"(Array.pushFirst {it} {at})", lambda e: sized((i(e),) + a(e))
        if how == 3:
            bt, b = self.expr("A", env, d - 1)
            return f"({at} ++ {bt})", lambda e: sized(a(e) + b(e))
        it, i = self.small(env)
        if how in (4, 5):
            jt, j = self.small(env)
            return f"(Array.slice {it} {jt} {at})", lambda e: cut(a(e), i(e), j(e))
        if how == 6:
            return f"(Array.dropFirst {it} {at})", lambda e: a(e)[max(0, i(e)):]
        if how == 7:
            return f"(Array.takeFirst {it} {at})", lambda e: a(e)[: max(0, i(e))]
        x = self.name("x")
        if how == 8:
            bt, b = self.arithmetic(self.r, [x, *self.of(env, "I")], 1)
            return f"(Array.map (\\{x} -> {bt}) {at})", lambda e: tuple(b({**e, x: y}) for y in a(e))
        ct, c = self.compare(self.r, [x, *self.of(env, "I")], 0)
        return f"(Array.keepIf (\\{x} -> {ct}) {at})", lambda e: tuple(y for y in a(e) if c({**e, x: y}))

    def exprL(self, env: dict, d: int):
        v = self.r.choice(self.of(env, "L"))
        if d <= 0 or self.r.random() < 0.4:
            if self.r.random() < 0.75:
                return v, lambda e: e[v]
            return "End", lambda e: ()
        it, i = self.expr("I", env, d - 1)
        at, a = self.expr("L", env, d - 1)
        return f"(More {{ head = {it}, tail = {at} }})", lambda e: sized((i(e),) + a(e))

    def exprY(self, env: dict, d: int):
        v = self.r.choice(self.of(env, "Y"))
        if d <= 0 or self.r.random() < 0.25:
            if self.r.random() < 0.75:
                return v, lambda e: e[v]
            return "Bytes.empty", lambda e: b""
        if self.r.random() < 0.6:
            at, a = self.expr("Y", env, d - 1)
            (it, i), (jt, j) = self.small(env), self.r.choice([self.small(env), (f"(Bytes.length {v})", lambda e: len(e[v]))])
            return f"(Bytes.slice {it} {jt} {at})", lambda e: cut(a(e), i(e), j(e))
        parts = [self.expr("Y", env, d - 1) for _ in range(self.r.randint(1, 3))]
        return "(Bytes.flatten [ " + ", ".join(p for p, _ in parts) + " ])", lambda e: sized(b"".join(f(e) for _, f in parts))

    def exprD(self, env: dict, d: int):
        v = self.r.choice(self.of(env, "D"))
        if d <= 0 or self.r.random() < 0.25:
            if self.r.random() < 0.8:
                return v, lambda e: e[v]
            return "Dict.empty", lambda e: {}
        at, a = self.expr("D", env, d - 1)
        it, i = self.small(env)
        how = self.r.randrange(7)
        if how <= 2:
            jt, j = self.expr("I", env, d - 1)
            return f"(Dict.set {it} {jt} {at})", lambda e: {**a(e), i(e): j(e)}
        if how <= 4:
            return f"(Dict.remove {it} {at})", lambda e: {k: x for k, x in a(e).items() if k != i(e)}
        if how == 5:
            bt, b = self.expr("D", env, d - 1)
            return f"(Dict.union {at} {bt})", lambda e: {**b(e), **a(e)}
        k, x = self.name("k"), self.name("x")
        ct, c = self.compare(self.r, [k, x, *self.of(env, "I")], 0)
        return f"(Dict.keepIf (\\{k} {x} -> {ct}) {at})", lambda e: {key: y for key, y in a(e).items() if c({**e, k: key, x: y})}

    def exprE(self, env: dict, d: int):
        """An array of elements each within 0 to 99, or nearly."""
        v = self.r.choice(self.of(env, "E"))
        if d <= 0 or self.r.random() < 0.2:
            if self.r.random() < 0.85:
                return v, lambda e: e[v]
            return "[]", lambda e: ()
        how, x = self.r.randrange(10), self.name("x")
        if how >= 8:
            (ft, f), (at, a) = self.expr("G", env, d - 1), self.expr("A", env, d - 1)
            return f"(Array.map {ft} {at})", lambda e: tuple(map(f(e), a(e)))
        ints = [x, *self.of(env, "I")]
        if how <= 1:
            at, a = self.expr("A", env, d - 1)
            bt, b = self.arithmetic(self.r, ints, 1)
            ways = [(f"modBy 100 {bt}", lambda n: n % 100), (f"clamp 0 99 {bt}", lambda n: max(0, min(99, n))), (f"min 99 {bt}", lambda n: min(99, n)), (f"Bitwise.and 63 {bt}", lambda n: n & 63)]  # fmt: skip
            ft, f = self.r.choice(ways)
            return f"(Array.map (\\{x} -> {ft}) {at})", lambda e: tuple(f(b({**e, x: y})) for y in a(e))
        if how == 2:
            at, a = self.expr("A", env, d - 1)
            ct, c = self.r.choice([("0 <= {} && {} < 100", lambda n: 0 <= n < 100), ("{} >= 0 && {} <= 99", lambda n: 0 <= n <= 99), ("0 <= {} || {} < 100", lambda n: True)])
            return f"(Array.keepIf (\\{x} -> {ct.format(x, x)}) {at})", lambda e: tuple(y for y in a(e) if c(y))
        at, a = self.expr("E", env, d - 1)
        it, i = self.small(env)
        if how == 3:
            ct, c = self.r.choice([(f"0 <= {it} && {it} < 100", lambda n: 0 <= n < 100), (f"{it} < 100", lambda n: n < 100)])
            return f"(if {ct} then Array.pushLast {it} {at} else {at})", lambda e: sized(a(e) + (i(e),)) if c(i(e)) else a(e)
        if how == 4:
            bt, b = self.expr("E", env, d - 1)
            return f"({at} ++ {bt})", lambda e: sized(a(e) + b(e))
        if how == 5:
            return f"(Array.dropFirst {it} {at})", lambda e: a(e)[max(0, i(e)):]
        if how == 6:
            return f"(Array.reverse {at})", lambda e: a(e)[::-1]
        k = self.r.choice([0, 1, 99, 99, 100])
        return f"(Array.map (\\{x} -> {k} - {x}) {at})", lambda e: tuple(k - y for y in a(e))

    def exprK(self, env: dict, d: int):
        v = self.of(env, "K")
        if v and self.r.random() < 0.4:
            w = self.r.choice(v)
            how = self.r.random()
            if how < 0.5 or d <= 0:
                return w, lambda e: e[w]
            at, a = self.expr("A", env, d - 1)
            nt, n = self.r.choice([(f"Array.length {at}", lambda e: len(a(e))), (f"{w}.n", lambda e: e[w]["n"]), (f"{w}.n + 1", lambda e: self.wrap(e[w]["n"] + 1))])
            if how < 0.6:
                return f"({{ {w} | n = {nt} }})", lambda e: {"ys": e[w]["ys"], "n": n(e)}
            return f"({{ {w} | ys = {at}, n = {nt} }})", lambda e: {"ys": a(e), "n": n(e)}
        at, a = self.expr("A", env, max(0, d - 1))
        if self.r.random() < 0.8:
            return f"{{ ys = {at}, n = Array.length {at} }}".join("()"), lambda e: {"ys": a(e), "n": len(a(e))}
        nt, n = self.expr("I", env, max(0, d - 1))
        return f"({{ ys = {at}, n = {nt} }})", lambda e: {"ys": a(e), "n": n(e)}

    def exprS(self, env: dict, d: int):
        v = self.of(env, "S")
        if v and self.r.random() < 0.5:
            w = self.r.choice(v)
            it, i = self.expr("I", env, max(0, d - 1))
            if self.r.random() < 0.5:
                return w, lambda e: e[w]
            return f"({{ zs = Array.pushLast {it} {w}.zs, s = {w}.s + {it} }})", lambda e: {"zs": sized(e[w]["zs"] + (i(e),)), "s": self.wrap(e[w]["s"] + i(e))}
        if self.r.random() < 0.6:
            return "({ zs = [], s = 0 })", lambda e: {"zs": (), "s": 0}
        it, i = self.expr("I", env, 0)
        return f"({{ zs = [ {it} ], s = {it} }})", lambda e: {"zs": (i(e),), "s": i(e)}

    def test(self, env: dict, d: int):
        how = self.r.random()
        if how < 0.25:
            v = self.r.choice(self.of(env, "A"))
            return f"Array.isEmpty {v}", lambda e: not e[v]
        if how < 0.4:
            it, i = self.small(env)
            v = self.r.choice(self.of(env, "Y"))
            return f"{it} <= Bytes.length {v}", lambda e: i(e) <= len(e[v])
        if how < 0.5:
            (it, i), v = self.small(env), self.r.choice(self.of(env, "D"))
            return f"Dict.member {it} {v}", lambda e: i(e) in e[v]
        if how < 0.57:
            (it, i), v = self.small(env), self.r.choice(self.of(env, "T"))
            return f"Set.member {it} {v}", lambda e: i(e) in e[v]
        if how < 0.67:
            t = self.r.choice("BW")
            (at, a), (bt, b) = self.expr(t, env, min(d, 1)), self.expr(t, env, 0)
            sign, holds = self.r.choice([("<", lambda x, y: x < y), ("<=", lambda x, y: x <= y), (">", lambda x, y: x > y), ("==", lambda x, y: x == y)])
            return f"{at} {sign} {bt}", lambda e: holds(a(e), b(e))
        if how < 0.78:
            (at, a), (bt, b) = self.expr("I", env, min(d, 1)), self.small(env)
            return f"{at} < {bt}", lambda e: a(e) < b(e)
        return self.compare(self.r, self.of(env, "I"), min(max(d, 0), 1))

    def call(self, t: str, env: dict, d: int):
        """A call of a function made before, guarded by what it requires or,
        one time in five, not."""
        fits = [n for n, f in self.made.items() if f["type"] == t]
        if not fits:
            return None
        name = self.r.choice(fits)
        f = self.made[name]
        self.calls.add(name)
        given, need = {}, f["needs"][1] if f["needs"] else ""
        for v, k in ARGS.items():
            names = self.of(env, k)
            given[v] = self.expr(k, env, d) if self.r.random() < 0.4 and not need else (lambda w: (w, lambda e: e[w]))(self.r.choice(names))

        def run(e):
            inner = {v: held(ARGS[v], g(e)) for v, (_, g) in given.items()}
            if not f["fits"](inner):
                raise Broken(f"a call of {name}, which requires {need}, with {inner}")
            self.turns += 1
            if self.turns > 4000:
                raise OutOfTurns
            return held(t, f["value"](inner))

        text = f"({name} " + " ".join(given[v][0] for v in ARGS) + ")"
        if not need or self.r.random() < 0.2:
            return text, run
        # its own names replaced by the call's, each a name
        for v in ARGS:
            need = " ".join(given[v][0] if w == v else w for w in need.split(" "))
        ot, o = self.expr(t, env, 0)

        def guarded(e):
            return run(e) if f["fits"]({v: g(e) for v, (_, g) in given.items()}) else o(e)

        return f"(if {need} then {text} else {ot})", guarded

    # BODIES, as lines indented from 0

    def block(self, t: str, env: dict, d: int):
        how = self.r.random()
        if d > 0 and how < 0.28:
            k = self.r.choice("IIAALYDEKSTTBBW")
            x = self.name("v")
            (xt, value), (rest, inner) = self.expr(k, env, d - 1), self.block(t, {**env, x: k}, d - 1)
            if self.r.random() < 0.5:
                return ["let", f"    {x} : {self.type(k)}", f"    {x} =", f"        {xt}", "in", *rest], lambda e: inner({**e, x: held(k, value(e))})
            return ["let", f"    {x} =", f"        {xt}", "in", *rest], lambda e: inner({**e, x: value(e)})
        if d > 0 and how < 0.33 and self.lemmas:
            lemma = self.r.choice(self.lemmas)
            self.calls.add(lemma)
            p, a = self.r.choice(self.of(env, "L")), self.r.choice(self.of(env, "I"))
            rest, inner = self.block(t, env, d - 1)
            return ["let", "    _ =", f"        {lemma} {p} {a}", "in", *rest], inner
        if d > 0 and how < 0.5:
            (ct, c), (at, a), (bt, b) = self.test(env, d - 1), self.block(t, env, d - 1), self.block(t, env, d - 1)
            return [f"if {ct} then", *indented(at), "", "else", *indented(bt)], lambda e: a(e) if c(e) else b(e)
        if d > 0 and how < 0.68:
            p, h, q = self.r.choice(self.of(env, "L")), self.name("h"), self.name("q")
            (at, a), (bt, b) = self.block(t, env, d - 1), self.block(t, {**env, h: "I", q: "L"}, d - 1)
            return [f"when {p} is", "    End ->", *indented(at, 2), "", f"    More {{ head = {h}, tail = {q} }} ->", *indented(bt, 2)], lambda e: b({**e, h: e[p][0], q: e[p][1:]}) if e[p] else a(e)
        if d > 0 and how < 0.76:
            v, h = self.r.choice(self.of(env, "A")), self.name("h")
            first = self.r.random() < 0.5
            (at, a), (bt, b) = self.block(t, env, d - 1), self.block(t, {**env, h: "I"}, d - 1)
            return [f"when Array.{'first' if first else 'last'} {v} is", "    Nothing ->", *indented(at, 2), "", f"    Just {h} ->", *indented(bt, 2)], lambda e: b({**e, h: e[v][0 if first else -1]}) if e[v] else a(e)  # fmt: skip
        text, value = self.expr(t, env, d)
        return [text], value

    def looped(self, t: str, name: str):
        """A body that is a loop of its own, along the list or an index."""
        inside = {**ARGS, "acc": t}
        passed, given = " ".join(ARGS), [self.type(k) for k in ARGS.values()]
        st, start = self.expr(t, dict(ARGS), 1)
        if self.r.random() < 0.4:
            env = {**inside, "h": "I", "q": "L"}
            (et, end), (nt, nxt) = self.expr(t, inside, 1), self.expr(t, env, 2)

            def run(e):
                acc, p = held(t, start(e)), e["p"]
                while p:
                    acc = held(t, nxt({**e, "p": p, "h": p[0], "q": p[1:], "acc": acc}))
                    p = p[1:]
                return end({**e, "p": p, "acc": acc})

            lines = ["when p is", "    End ->", f"        {et}", "", "    More { head = h, tail = q } ->", f"        {name}loop {passed.replace(" p ", " q ")} {nt}"]
            head, call = f"{passed} acc", f"{name}loop {passed} {st}"
            types = [*given, self.type(t)]
        else:
            env = {**inside, "i": "I"}
            (et, end), (nt, nxt) = self.expr(t, env, 1), self.expr(t, env, 2)
            stop, stopped = self.r.choice([("i >= Array.length xs", lambda e: e["i"] >= len(e["xs"])), ("i >= a", lambda e: e["i"] >= e["a"]), ("i >= Bytes.length b", lambda e: e["i"] >= len(e["b"])), ("i >= Dict.count d", lambda e: e["i"] >= len(e["d"]))])
            step = self.r.choice([1, 1, 1, 2])

            def run(e):
                acc, i = held(t, start(e)), 0
                for _ in range(600):
                    now = {**e, "i": i, "acc": acc}
                    if stopped(now):
                        return end(now)
                    acc, i = held(t, nxt(now)), self.wrap(i + step)
                raise OutOfTurns

            lines = [f"if {stop} then", f"    {et}", "", "else", f"    {name}loop {passed} (i + {step}) {nt}"]
            head, call = f"{passed} i acc", f"{name}loop {passed} 0 {st}"
            types = [*given, "Int", self.type(t)]
        helper = f"{name}loop : {' -> '.join(types)} -> {self.type(t)}\n{name}loop {head} =\n" + "\n".join(indented(lines)) + "\n\n\n"
        return [call], run, helper

    def recurred(self, t: str, name: str, needs, fits):
        """A body that calls its function again and uses what that answers,
        along the list or a number."""
        r = self.r
        along = r.random() < 0.6
        step = r.choice([1, 1, 2])
        rest = self.name("rest")
        env = {**ARGS, rest: t, **({"h": "I", "q": "L"} if along else {})}
        (et, end), (nt, nxt) = self.expr(t, dict(ARGS), 1), self.expr(t, env, 2)

        def run(e):
            calls = [e]
            while calls[-1]["p"] if along else calls[-1]["a"] > 0:
                now = calls[-1]
                calls.append({**now, "p": now["p"][1:]} if along else {**now, "a": now["a"] - step})
                if not fits(calls[-1]):
                    raise Broken(f"{name} calling itself, which requires {needs[1]}, with {calls[-1]}")
                if len(calls) > 600:
                    raise OutOfTurns
            now = held(t, end(calls.pop()))
            for one in reversed(calls):
                now = held(t, nxt({**one, rest: now, **({"h": one["p"][0], "q": one["p"][1:]} if along else {})}))
            return now

        again = " ".join("q" if v == "p" and along else f"(a - {step})" if v == "a" and not along else v for v in ARGS)
        deeper = ["let", f"    {rest} =", f"        {name} {again}", "in", nt]
        if along:
            return ["when p is", "    End ->", f"        {et}", "", "    More { head = h, tail = q } ->", *indented(deeper, 2)], run
        return ["if a <= 0 then", f"    {et}", "", "else", *indented(deeper)], run

    # CLAIMS

    def claim(self, t: str | None, seen: list[tuple[dict, object]]):
        """A claim about a `t` answered, or a lemma's about its arguments,
        that SEEN all bear out: its text and its value of (arguments, answer)."""
        r = self.r
        inputs = [(m.format(v), v, f) for v, k in ARGS.items() if k not in "BWFG" for m, f in TERMS[k] if t is not None or v in ("a", "p")]
        if t in ("B", "W"):
            # a sum is of one type, and only `BigInt.fromInt` turns one
            ints = [("BigInt.fromInt " + (f"({m})" if " " in m else m), w, f) for m, w, f in inputs if m in ("a", "Array.length xs", "Set.count t")] if t == "B" else []
            inputs = [(v, v, f) for v, k in ARGS.items() if k == t for _, f in TERMS[t]] * 2 + ints
        if t in WHOLE and r.random() < 0.35:
            text, holds = r.choice(WHOLE[t])
            return (text, holds) if all(holds(e, v) for e, v in seen) else None
        subject = None
        if t is not None:
            m, f = r.choice(TERMS[t])
            subject = (m.format("r"), lambda e, v: f(v))
        else:
            m, w, f = r.choice(inputs)
            subject = (m, lambda e, v, f=f, w=w: f(e[w]))
        picked = r.sample(inputs, min(len(inputs), r.choice([0, 1, 1, 1, 2, 2])))
        signs = [r.choice([1, 1, 1, -1]) for _ in picked]
        side = lambda e: sum(k * f(e[w]) for k, (_, w, f) in zip(signs, picked))  # noqa: E731
        gaps = [subject[1](e, v) - side(e) for e, v in seen]
        low, high = min(gaps), max(gaps)
        text = "".join((" - " if k < 0 else " + ") + m for k, (m, _, _) in zip(signs, picked))
        text = ("0" + text if text.startswith(" -") else text[3:]) or "0"
        plus = lambda k: f"{text} + {k}" if k > 0 else f"{text} - {-k}" if k < 0 else text  # noqa: E731
        s = subject[1]
        if low == high:
            said, holds = f"{subject[0]} == {plus(low)}", lambda e, v: s(e, v) == side(e) + low
        elif r.random() < 0.5:
            said, holds = f"{plus(low)} <= {subject[0]}", lambda e, v: side(e) + low <= s(e, v)
        else:
            said, holds = f"{subject[0]} <= {plus(high)}", lambda e, v: s(e, v) <= side(e) + high
        # a constant that large was met, and is not so
        return (said, holds) if (abs(low) if low == high or ' <= ' + subject[0] in said else abs(high)) <= 40 else None

    def claimed(self, t: str | None, seen: list):
        """The first of some tries that says something. Mostly SEEN has edges
        in it, so that a claim is true, or false where few look."""
        for _ in range(40):
            said = self.claim(t, seen)
            if said:
                return said
        return None

    # A MODULE

    def arguments(self, wide: bool) -> dict:
        r = self.r
        if not wide:
            some = lambda: tuple(r.randint(-5, 9) for _ in range(r.choice([0, 0, 1, 2, 3, 4])))  # noqa: E731
            return {"t": frozenset(r.randint(-3, 6) for _ in range(r.randint(0, 4))), "m": r.randint(-5, 9), "w": r.randint(-5, 9), "g": r.choice(GIVEN["F"]), "u": r.choice(GIVEN["G"]),
                    "d": {r.randint(-3, 6): r.randint(-5, 9) for _ in range(r.randint(0, 4))}, "es": tuple(r.randint(0, 12) for _ in range(r.randint(0, 4))),
                    "a": r.randint(-3, 6), "xs": some(), "p": some(), "b": bytes(r.randrange(256) for _ in range(r.randint(0, 5)))}
        edge = lambda: r.choice([LOW, LOW + 1, -1, 0, 1, 2, 3, HIGH - 1, HIGH, r.randint(LOW, HIGH), r.randint(-9, 9), r.randint(-9, 9), 1 << 30])  # noqa: E731
        some = lambda: tuple(edge() for _ in range(r.choice([0, 1, 2, 3, 5, 9])))  # noqa: E731
        ends = [s * 2**k + j for k in (31, 32, 53, 63) for s in (1, -1) for j in (-1, 0, 1)]
        return {"t": frozenset(edge() for _ in range(r.choice([0, 1, 2, 5]))), "m": r.choice([edge(), *r.sample(ends, 2), 2**70, -(2**70)]), "w": wrap64(r.choice([edge(), *r.sample(ends, 3)])),
                "g": r.choice(GIVEN["F"]), "u": r.choice(GIVEN["G"]),
                "d": {edge(): edge() for _ in range(r.choice([0, 1, 2, 5]))}, "es": tuple(r.choice([0, 1, 2, 50, 98, 99]) for _ in range(r.choice([0, 1, 2, 5, 9]))),
                "a": edge(), "xs": some(), "p": some(), "b": bytes(r.choice([0, 1, 2, 4, 9, 40]))}

    def signature(self, name: str, claim: str, needs, result: str) -> str:
        said = f" {claim} {needs[1] if needs else ''} ".replace(".", " ").replace("(", " ").replace(")", " ").split()
        parts = []
        for v, k in ARGS.items():
            where = f" where {needs[1]}" if needs and needs[0] == v else ""
            parts.append(f"({v} : {self.type(k)}{where})" if where or v in said else f"({self.type(k)})" if k == "E" else self.type(k))
        return f"{name} : {' -> '.join(parts)} -> {result}\n"

    def answered(self, t: str, value, fits, tries: int, wide: bool):
        for _ in range(tries):
            e = self.arguments(wide)
            if fits(e):
                self.turns = 0
                try:
                    yield e, held(t, value(e))
                except OutOfTurns:
                    pass

    def lemma(self, name: str):
        said = self.claimed(None, [(self.arguments(k % 2 == 1), None) for k in range(120)])
        if not said or " p " not in f" {said[0]} ":
            return None
        named = f"(p : Items) -> {'(a : Int)' if ' a ' in f' {said[0]} ' else 'Int'}"
        text = (f"@lemma\n{name} : {named} -> ({{}} where {said[0]})\n{name} p a =\n    when p is\n        End ->\n            {{}}\n\n"
                f"        More {{ tail }} ->\n            let\n                _ =\n                    {name} tail a\n            in\n            {{}}\n\n\n")  # fmt: skip
        return {"text": text, "said": said, "value": lambda e: None, "fits": lambda e: True, "calls": set(), "needs": None, "type": None}

    def function(self, name: str):
        t = self.r.choice("IIIIAAALLYYDDEEKKSTTBBW")
        self.calls = set()
        helper = ""
        needs = self.r.choice(NEEDS) if self.r.random() < 0.5 else None
        fits = needs[2] if needs else lambda e: True
        how = self.r.random()
        if how < 0.25:
            lines, value, helper = self.looped(t, name)
        elif how < 0.45:
            lines, value = self.recurred(t, name, needs, fits)
        else:
            lines, value = self.block(t, dict(ARGS), 3)
        try:
            seen = list(self.answered(t, value, fits, 90, False))
            if self.r.random() < 0.9:
                seen += self.answered(t, value, fits, 90, True)
        except Broken:
            # met by small arguments: kept, one time in four, to see it refused
            if self.r.random() < 0.75:
                return None
            return {"text": self.signature(name, "", needs, self.type(t)) + f"{name} {' '.join(ARGS)} =\n" + "\n".join(indented(lines)) + f"\n\n\n{helper}",
                    "said": ("nothing", lambda e, v: True), "value": value, "fits": fits, "calls": self.calls, "needs": needs, "type": t}  # fmt: skip
        said = self.claimed(t, seen) if len(seen) >= 12 else None
        if not said:
            return None
        text = self.signature(name, said[0], needs, f"(r : {self.type(t)} where {said[0]})") + f"{name} {' '.join(ARGS)} =\n" + "\n".join(indented(lines)) + f"\n\n\n{helper}"
        return {"text": text, "said": said, "value": value, "fits": fits, "calls": self.calls, "needs": needs, "type": t}

    def module(self, functions: int) -> str:
        """The functions kept so far and FUNCTIONS new ones, which may call them."""
        for _ in range(functions):
            self.serial += 1
            name = f"f{self.serial}"
            if self.r.random() < 0.12:
                one = self.lemma(name)
                if one:
                    self.lemmas.append(name)
            else:
                one = self.function(name)
            if one and len(one["text"]) < 3500:
                self.new.add(name)
                self.made[name] = one
        head = f"module Main exposing ({', '.join(['Items(..)', 'Kept', 'Summed', 'below', 'count', 'folded', 'small', 'sumOf', 'total', *self.made])})\n\nimport Bitwise\nimport Bytes exposing (Bytes)\nimport BigInt\nimport Dict exposing (Dict)\nimport Int64\nimport Set exposing (Set)\n"
        return head + PRELUDE + "".join(f["text"] for f in self.made.values())

    def keep(self, refused: set[str]) -> None:
        """Only what was proved, for the next round's functions to rely on."""
        for name in list(self.made):
            if name in refused or self.made[name]["calls"] - set(self.made):
                del self.made[name]
        self.lemmas = [n for n in self.lemmas if n in self.made]
        self.new = set()

    def judged(self, refused: set[str], tries: int):
        """Each function neither refused nor relying on one that was, with
        the first arguments that make what was proved of it false, or None."""
        out = set(refused)
        for name, f in self.made.items():
            if f["calls"] & out:
                out.add(name)
        for name, f in self.made.items():
            if name in out or name not in self.new:
                continue
            wrong, last = None, {}
            try:
                for wide in (False, True):
                    for _ in range(tries):
                        last = self.arguments(wide)
                        if not f["fits"](last):
                            continue
                        self.turns = 0
                        try:
                            v = held(f["type"], f["value"](last))
                        except OutOfTurns:
                            continue
                        if not f["said"][1](last, v):
                            wrong = f"{last} answers {v}, and `{f['said'][0]}` is not so"
                            break
                    if wrong:
                        break
            except Broken as broken:
                wrong = f"{last} reaches {broken}"
            yield name, wrong


def indented(lines: list[str], by: int = 1) -> list[str]:
    return [("    " * by + line) if line else line for line in lines]
