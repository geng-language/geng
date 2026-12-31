"""`fuzz.py`'s part `promises`: what `core`'s signatures promise, evaluated.

The refinement checker takes a primitive's signature, and a `@trusted`
function's, with no proof (`m4-refine.md` D847). A refinement is itself an
expression of Geng's, so every one in `core`'s signatures is read from its
source, unexposed functions' too, called with arguments made up here, and
evaluated beside the answer, on every backend. A signature added to `core` is
met with nothing written here; one whose arguments this cannot make is named
in `SKIPPED`, or the part fails.

The programs are built with the checker off: an argument that a requirement
refuses is not called with, which the program tests itself."""

from __future__ import annotations

import random
import re
import shutil
from pathlib import Path

# How many calls each function of a program makes.
TURNS = 64

# Signatures not called, each with why.
SKIPPED: dict[str, str] = {}

EDGES = [0, 1, -1, 2, 3, 4, 7, 8, 31, 32, 33, 127, 128, 255, 256, 0x7FF, 0x800, 0xD7FF, 0xD800, 0xDFFF, 0xE000, 0xFFFF, 0x10000, 0x10FFFF, 0x110000, 2**31 - 1, 2**31 - 2, -(2**31), -(2**31) + 1]
SHARED = re.compile(r"[A-Za-z_][\w.]*|0x[0-9A-Fa-f]+|\d+|->|=>|&&|\|\||==|/=|<=|>=|[^\sA-Za-z_0-9]")
SENTINEL = -777777


class Unmade(Exception):
    """A type no argument is made of here."""


def tokens(text: str) -> list[str]:
    return SHARED.findall(text)


# --------------------------------------------------------------- signatures


class Reader:
    """A signature's type, from its tokens:
    ("fn", [arguments], answer), ("where", name, type, predicate tokens),
    ("taken", name, type), ("app", name, [types]), ("var", name) or
    ("record", {name: type})."""

    def __init__(self, toks: list[str]) -> None:
        self.t, self.i = toks, 0

    def peek(self) -> str:
        return self.t[self.i] if self.i < len(self.t) else ""

    def take(self, want: str = "") -> str:
        got = self.peek()
        if want and got != want:
            raise SyntaxError(f"{want} wanted at {' '.join(self.t[self.i : self.i + 8])}")
        self.i += 1
        return got

    def function(self):
        parts = [self.applied()]
        while self.peek() == "->":
            self.take()
            parts.append(self.applied())
        return ("fn", parts[:-1], parts[-1]) if len(parts) > 1 else parts[0]

    def applied(self):
        if self.peek()[:1].isupper():
            name, args = self.take(), []
            while self.peek() and (self.peek() in "({" or re.match(r"[A-Za-z]", self.peek()) and self.peek() != "where"):
                args.append(self.atom())
            return ("app", name, args)
        return self.atom()

    def atom(self):
        got = self.take()
        if got == "{":
            fields = {}
            while self.peek() != "}":
                name = self.take()
                self.take(":")
                fields[name] = self.function()
                if self.peek() == ",":
                    self.take()
            self.take("}")
            return ("record", fields)
        if got != "(":
            return ("app", got, []) if got[0].isupper() else ("var", got)
        taken = self.peek() == "taken" and self.t[self.i + 1] != ":"
        if taken:
            self.take()
        if self.t[self.i + 1] == ":":
            name = self.take()
            self.take(":")
        else:
            name = ""
        inner = self.function()
        predicate: list[str] = []
        if self.peek() == "where":
            self.take()
            depth = 0
            while depth or self.peek() != ")":
                depth += {"(": 1, ")": -1}.get(self.peek(), 0)
                predicate.append(self.take())
        self.take(")")
        return ("named", name, inner, predicate, taken) if name or predicate else inner


def uncommented(text: str) -> str:
    return re.sub(r"\{-.*?-\}", "", re.sub(r"--[^\n]*", "", text), flags=re.S)


class Module:
    def __init__(self, name: str, text: str) -> None:
        self.name, self.raw = name, text
        text = uncommented(text)
        self.values = set(re.findall(r"^([a-z]\w*) :", text, re.M))
        self.types = set(re.findall(r"^type (?:alias )?([A-Z]\w*)", text, re.M))
        self.modules, self.names = {name: name}, {}
        for imported, alias, exposed in re.findall(r"^import ([\w.]+)(?: as (\w+))?(?: exposing \((.*)\))?", text, re.M):
            self.modules[alias or imported] = imported
            for one in re.findall(r"[A-Za-z]\w*", re.sub(r"\([^()]*[^\w.()][^()]*\)|\(\.\.\)", "", exposed)):
                self.names[one] = f"{imported}.{one}"
        exposed = re.search(r"^module [\w.]+ exposing\s*\((?:[^()]|\([^()]*\))*\)", text, re.M)
        exposed = set(re.findall(r"\w+", exposed[0].split("exposing", 1)[1])) if exposed else set()
        self.signatures = {}
        for d in re.finditer(r"^([a-z]\w*) :((?:.*\n)(?:[ \t]+.*\n)*)", text, re.M):
            toks = tokens(d[2])
            above = text[: d.start()].rstrip().split("\n")[-1]
            # a helper that is neither exposed nor trusted is proved for the
            # calls its module makes, which can say more than its signature
            if ("where" in toks or "Nat" in toks) and (d[1] in exposed or above.startswith(("@prim", "@trusted", "@extern"))):
                self.signatures[d[1]] = toks

    def full(self, name: str) -> str:
        """NAME as written in this module, by its module's whole name."""
        if "." in name:
            home, _, last = name.rpartition(".")
            return f"{self.modules[home]}.{last}" if home in self.modules else name
        if name in self.values or name in self.types:
            return f"{self.name}.{name}"
        return self.names.get(name, name)


def modules(core: Path) -> list[Module]:
    out = []
    for f in sorted((core / "src").rglob("*.geng")):
        m = Module(".".join(f.relative_to(core / "src").with_suffix("").parts), f.read_text())
        if m.signatures:
            out.append(m)
    return out


def opened(std: Path, to: Path) -> list[Module]:
    """A copy of the standard packages at TO whose `core` exposes everything."""
    shutil.rmtree(to, ignore_errors=True)
    to.mkdir(parents=True)
    for package in std.iterdir():
        if package.name == "core":
            shutil.copytree(package, to / "core", ignore=shutil.ignore_patterns("tests", "*_tests", ".*"))
        else:
            (to / package.name).symlink_to(package)
    found = modules(to / "core")
    for m in found:
        f = to / "core" / "src" / (m.name.replace(".", "/") + ".geng")
        head = re.search(r"^module [\w.]+ exposing\s*\((?:[^()]|\([^()]*\))*\)", m.raw, re.M)
        assert head, m.name
        kept = re.findall(r"(?<!\w)[A-Z]\w*(?:\(\.\.\))?|\([^\w\s]+\)", re.sub(r"--[^\n]*", "", head[0].split("exposing", 1)[1]))
        kept += sorted(m.types - {re.match(r"\w*", k)[0] for k in kept})
        values = m.values | set(re.findall(r"\b[a-z]\w*", re.sub(r"--[^\n]*", "", head[0].split("exposing", 1)[1])))
        f.write_text(m.raw.replace(head[0], f"module {m.name} exposing\n    ( " + "\n    , ".join([*kept, *sorted(values)]) + "\n    )", 1))
    manifest = to / "core" / "geng.toml"
    text = manifest.read_text()
    listed = set(re.findall(r'^    "([\w.]+)",', text, re.M))
    hidden = [m.name for m in found if m.name not in listed]
    manifest.write_text(text.rstrip("\n") + '\n"Opened" = [\n' + "".join(f'    "{m}",\n' for m in hidden) + "]\n")
    return found


# ---------------------------------------------------------------- arguments

ORDERED = ["Int", "String", "Float", "UInt8", "Int64", "Char"]
PLAIN = [*ORDERED, "{ k : Int, s : String }", "Array Int", "Maybe Int", "Bool"]


class Maker:
    def __init__(self, r: random.Random, found: list[Module]) -> None:
        self.r, self.found, self.pace = r, found, 0
        self.uncovered: dict[str, str] = {}

    def int(self) -> int:
        how = self.r.random()
        if how < 0.5:
            return self.r.randint(-3, 12)
        return self.r.choice(EDGES) if how < 0.9 else self.r.randint(-(2**31), 2**31 - 1)

    def size(self) -> int:
        return self.r.choice([0, 0, 1, 1, 2, 3, 4, 5, 8, 31, 32, 33, 40, 70])

    def char(self) -> str:
        return self.r.choice(["a", "b", "c", "x", " ", ",", "é", "ß", "한", "€", "\U0001f600", "\U0001d11e", "\u0301"])

    def value(self, t: str) -> str:
        """An expression of type T, a type as Geng writes it, all plain."""
        r = self.r
        if t == "Int":
            n = self.int()
            return str(n) if n >= 0 else f"({n})"
        if t == "UInt8":
            return f"(UInt8.fromInt {r.choice([0, 1, 127, 128, 255, r.randrange(256)])})"
        if t == "Int64":
            return f"(Int64.fromInt ({self.int()}))"
        if t == "BigInt":
            return f"(BigInt.shiftLeftBy {r.choice([0, 0, 0, 1, 31, 32, 64, 90])} (BigInt.fromInt ({self.int()})))"
        if t == "Float":
            return r.choice(["0", "(-0.0)", "1.5", "(-2.25)", "(0 / 0)", "(1 / 0)", "3", "0.1"])
        if t == "Bool":
            return r.choice(["True", "False"])
        if t == "Char":
            return f"'{self.char()}'"
        if t == "String":
            if r.random() < 0.5:
                # few enough characters that one is often within another
                return '"' + "".join(r.choice("abé") for _ in range(r.choice([1, 1, 2, 3, 9]))) + '"'
            return '"' + "".join(self.char() for _ in range(r.choice([0, 1, 1, 2, 3, 6, 20]))) + '"'
        if t == "Bytes.Bytes":
            if r.random() < 0.3:
                return f"(Bytes.fromString {self.value('String')})"
            return f"(Bytes.fromUInt8s {self.value('Array UInt8')})"
        if t == "{ k : Int, s : String }":
            return f"{{ k = {self.value('Int')}, s = {self.value('String')} }}"
        if t.startswith("Array "):
            of = t[6:].strip("()") if not t.startswith("Array {") else t[6:]
            n = self.size() if of in ("Int", "UInt8", "Float") else min(self.size(), 9)
            if n > 9:
                few = ", ".join(self.value(of) for _ in range(5))
                return f"(repeated {n} [ {few} ])"
            return f"[ {', '.join(self.value(of) for _ in range(n))} ]" if n else "[]"
        if t.startswith("Maybe "):
            return "Nothing" if r.random() < 0.3 else f"(Just {self.value(t[6:].strip('()'))})"
        if t.startswith("{"):
            fields = [f.split(" : ") for f in t[2:-2].split(", ")]
            return "{ " + ", ".join(f"{k} = {self.value(v)}" for k, v in fields) + " }"
        raise Unmade(t)

    # The type of an argument, its variables chosen.

    def type(self, m: Module, t, chosen: dict[str, str]) -> str:
        kind = t[0]
        if kind == "named":
            return self.type(m, t[2], chosen)
        if kind == "var":
            return chosen[t[1]]
        if kind == "record":
            return "{ " + ", ".join(f"{k} : {self.type(m, v, chosen)}" for k, v in t[1].items()) + " }" if t[1] else "{}"
        if kind == "fn":
            raise Unmade("a function in a type")
        name = {"Nat": "Int"}.get(t[1], m.full(t[1]))
        name = re.sub(r"^(Basics|String|Char|Array|Maybe|Dict|Set|BigInt|Int64|UInt8)\.(?=[A-Z]\w*$)", "", name)
        args = [self.type(m, a, chosen) for a in t[2]]
        return " ".join([name, *(f"({a})" if " " in a and a[0] != "{" else a for a in args)])

    def several(self, one) -> str:
        """One of a few of what ONE makes, by the turn: each argument's
        choice moves on at a pace of its own, so the turns combine them."""
        self.pace += 1
        few = [one() for _ in range(4)]
        return f"(choose (turn // {[1, 4, 16, 3, 5, 7][self.pace % 6]}) {few[0]} [ {', '.join(few[1:])} ])"

    def argument(self, t: str, size: str = "") -> tuple[str, dict[str, str]]:
        """An expression of type T, and what its measures are, by the measure
        (a value that is taken cannot be asked after)."""
        r = self.r
        for whole, plain, make, measure in [
            ("Array.Transient.Transient ", "Array", "Array.transientFromArray", "Array.length"),
            ("Array.Builder.Builder ", "Array", "Array.Builder.fromArray", "Array.length"),
        ]:
            if t.startswith(whole):
                inside = t[len(whole) :]
                of = self.several(lambda: self.value("Array " + inside))
                if size:
                    of = f"(resized ({size}) {DEFAULT[inside]} {of})"
                return f"({make} {of})", {"length": f"(Array.length {typed(of, 'Array ' + t[len(whole):])})"}
        if t in ("Bytes.Transient.Transient", "Bytes.Owned.Owned"):
            of = self.several(lambda: self.value("Bytes.Bytes"))
            if size:
                of = f"(Bytes.fromUInt8s (resized ({size}) (UInt8.fromInt 7) []))"
            if t.endswith("Owned"):
                made = f"(Bytes.Owned.fromBuilder (Array.Builder.fromArray (bytesOf {of})))"
            else:
                made = f"(Bytes.primSetBytes (Bytes.Transient.new (Bytes.length {of})) 0 {of})"
            return made, {"length": f"(Bytes.length {of})"}
        for whole, function in [("Dict ", "Dict"), ("Set ", "Set")]:
            if t.startswith(whole):
                parts = split(t[len(whole) :])
                return self.several(lambda: self.tree(function, parts)), {}  # noqa: B023
        return self.several(lambda: self.value(t)), {}

    def tree(self, function: str, parts: list[str]) -> str:
        """A `Dict` or a `Set`, made a key at a time, some taken out again."""
        keys = [self.value(parts[0]) for _ in range(self.r.choice([0, 1, 2, 3, 7, 20]))]
        out = f"{function}.empty"
        for k in keys:
            out = f"({function}.set {k} {self.value(parts[1]) + ' ' if function == 'Dict' else ''}{out})"
            if self.r.random() < 0.2:
                out = f"({function}.remove {self.r.choice(keys)} {out})"
        return out

    def callback(self, m: Module, t, chosen: dict[str, str], rename) -> str:
        """A function of T. One handed an argument its type refuses answers
        SENTINEL, where it can."""
        _, args, answer = t
        names, bad, own = [], [], {}
        for i, a in enumerate(args):
            names.append(f"p{i}")
            if a[0] == "named":
                own[a[1]] = f"p{i}"
                if a[3]:
                    bad.append(rename(a[3], own))
        out = self.type(m, answer, chosen)
        same = [f"p{i}" for i, a in enumerate(args) if self.type(m, a, chosen) == out]
        body = self.r.choice(same) if same and self.r.random() < 0.6 else (self.r.choice(["LT", "EQ", "GT"]) if out.endswith("Order") else self.value(out))
        if out.endswith("Order") and self.type(m, args[0], chosen) in ORDERED and self.r.random() < 0.7:
            body = "Basics.compare p0 p1"
        elif out == "Bool" and self.type(m, args[-1], chosen) in ORDERED:
            body = f"p{len(args) - 1} {self.r.choice(['==', '<', '>='])} {self.value(self.type(m, args[-1], chosen))}"
        if bad and out == "Int":
            body = f"if {' && '.join(f'({b})' for b in bad)} then {body} else ({SENTINEL})"
        used = [n if re.search(rf"\b{n}\b", body) else "_" for n in names]
        return f"(\\{' '.join(used)} -> {body})"

    # ----------------------------------------------------------------- calls

    def call(self, m: Module, name: str, tag: str) -> str:
        """A function `tag : Int -> Int` that makes one call, its turn's: 0
        where the promise held, 1 where an argument was refused, 2 where it is
        broken."""
        toks = m.signatures[name]
        classes: dict[str, str] = {}
        if "=>" in toks:
            at = toks.index("=>")
            classes = {b: a for a, b in re.findall(r"([A-Z]\w*) ([a-z]\w*)", " ".join(toks[:at]))}
            toks = toks[at + 1 :]
        t = Reader(toks).function()
        args, answer = (t[1], t[2]) if t[0] == "fn" else ([], t)
        text = " ".join(toks)
        chosen = {v: self.r.choice(ORDERED if v in classes or v == "k" else PLAIN) for v in sorted(set(re.findall(r"(?<![\w.])[a-z]\w*(?![\w.])", text)))}
        if m.name in ("Set", "Dict") and "a" in chosen:
            chosen["a"] = self.r.choice(ORDERED)
        if any(a[0] == "fn" and any(p[0] == "named" and p[3] for p in a[1]) for a in args) and self.r.random() < 0.8:
            chosen["b" if "b" in chosen else "a"] = "Int"

        measured: dict[str, dict[str, str]] = {}

        def rename(predicate: list[str], bound: dict[str, str], whole: bool = True) -> str:
            out, i = [], 0
            while i < len(predicate):
                tok = predicate[i]
                head = tok.split(".")[0]
                if i + 1 < len(predicate) and predicate[i + 1] in measured and tok.split(".")[-1] in measured[predicate[i + 1]]:
                    out.append(measured[predicate[i + 1]][tok.split(".")[-1]])
                    i += 2
                    continue
                if head in bound:
                    out.append(bound[head] + tok[len(head) :])
                elif re.match(r"[A-Za-z_]", tok):
                    out.append(m.full(tok))
                else:
                    out.append(tok)
                i += 1
            out = whole_numbers(out) if whole and any(a in ("+", "-", "*") and i and re.search(r"[\w)]$", out[i - 1]) for i, a in enumerate(out)) else out
            return re.sub(r"(?<=[(&|=]) - (?=\d)|^- (?=\d)", " -", " ".join(out)).replace("== - 1", "== -1").replace("( ", "(").replace(" )", ")")

        lines, bound, given, needs = [], {}, [], []
        for i, a in enumerate(args):
            called, inner = f"_{i}", a
            while inner[0] == "named":
                called, inner = inner[1] or called, inner[2]
            bound[called] = f"a{i}"
            if inner[0] == "app" and m.full(inner[1]) in MEASURED:
                measured[called] = {"length": f"n{i}"}
        for i, a in enumerate(args):
            called, inner, predicate, natural = f"_{i}", a, [], False
            while inner[0] == "named":
                called, predicate = inner[1] or called, predicate + ([predicate and "&&"] if predicate and inner[3] else []) + inner[3]
                inner = inner[2]
            natural = inner == ("app", "Nat", [])
            if inner[0] == "fn":
                given.append(("fn", inner, called))
                continue
            ty = self.type(m, inner, chosen)
            exact = re.match(r"^(\w+) == (.+)$", " ".join(predicate))
            if exact and exact[1] == called and "&&" not in predicate:
                made, ways = rename(predicate[2:], bound, False), {}
            else:
                size = re.match(r"^[\w.]+\.length (\w+) (==|<=) (.+)$", " ".join(predicate))
                size = rename(size[3].split(), bound, False) + self.r.choice(["", "", "", " - 1"][: 3 if size[2] == "==" else 4]) if size and size[1] == called and "&&" not in predicate else ""
                made, ways = self.argument(ty, size)
                key = re.search(r"(\w+)\.member (\w+) (\w+)", " ".join(predicate))
                if key and key[3] == called and key[2] in bound and self.r.random() < 0.8:
                    held = f"{self.value(split(ty[5:])[1])} " if key[1] == "Dict" else ""
                    made = f"({key[1]}.set {bound[key[2]]} {held}{made})"
                if re.search(rf"\.count {called} == 0", " ".join(predicate)) and self.r.random() < 0.5:
                    made = f"{ty.split(' ')[0]}.empty"
                if exact is None and ty == "Int" and predicate:
                    kept = made
                    made = self.several(lambda: self.likely(predicate, called, bound, rename, kept))  # noqa: B023
            here = f"a{i}"
            bound[called] = here
            if ways:
                # it is taken by the call: its measures are of what it was made of
                lines += [f"        n{i} =", f"            {ways['length']}", ""]
            else:
                lines += [f"        {here} : {ty}", f"        {here} =", f"            {made}", ""]
            if natural:
                needs.append(f"0 <= {here}")
            if predicate:
                needs.append(rename(predicate, bound))
            given.append(("value", made if ways else here, called))
        if f"{m.name}.{name}" in LIMITS:
            needs.append(rename(tokens(LIMITS[f"{m.name}.{name}"]), bound))
        call = [f"{m.name}.{name}"]
        for kind, made, _ in given:
            call.append(self.callback(m, made, chosen, lambda p, b: rename(p, {**bound, **b})) if kind == "fn" else made)
        result = self.type(m, answer, chosen)
        # what is promised: of the answer, and of a `Maybe`'s own payload
        promises, inner, what = [], answer, "r"
        if inner == ("app", "Nat", []):
            promises.append("0 <= r")
        while inner[0] == "named":
            if inner[3]:
                promises.append(rename(inner[3], {**bound, inner[1]: what}))
            inner = inner[2]
        if inner[0] == "app" and inner[1] == "Maybe" and inner[2][0][0] == "named":
            p = inner[2][0]
            promises.append(f"(when r is\n                        Nothing ->\n                            True\n\n                        Just inner ->\n                            {rename(p[3], {**bound, p[1]: 'inner'})}\n                    )")
        if re.match(r"Array Int$", result) and str(SENTINEL) in " ".join(call):
            promises.append(f"not (Array.any (\\x -> x == ({SENTINEL})) r)")
        if result == "Int" and str(SENTINEL) in " ".join(call):
            promises.append(f"r /= ({SENTINEL})")
        held = " && ".join(f"({p})" for p in promises)
        let = ["    let", *lines[:-1], "    in"] if lines else []
        body = [
            f"    if {' && '.join(f'({n})' for n in needs) or 'True'} then",
            "        let",
            f"            r : {result}",
            "            r =",
            f"                {' '.join(call)}",
            "        in",
            f"        if {held} then" if held else f"        if {'False' if re.search('Transient|Builder|Res ', result) else 'String.count (inspect r) < 0'} then",
            *(["            0", "", "        else", "            2"] if held else ["            2", "", "        else", "            0"]),
            "",
            "    else",
            "        1",
        ]
        return f"{tag} : Int -> Int\n{tag} {'turn' if 'turn' in ' '.join([*let, *body]) else '_'} =\n" + "\n".join([*let, *body]) + "\n"

    def likely(self, predicate: list[str], called: str, bound: dict[str, str], rename, made: str) -> str:
        """An `Int` near what its requirement compares it with."""
        ends = []
        text = " ".join(predicate)
        for bound_text in re.findall(rf"(?:^|&& |\( ?){called} (?:<=|<|==) ([^&|()]+?)(?= \)| &&| \|\||$)", text) + re.findall(rf"(?:^|&& |\( ?)([^&|()]+?) (?:<=|<) {called}(?= |$)", text):
            if called not in bound_text.split():
                ends.append(rename(bound_text.split(), bound, False))
        how = self.r.random()
        if how < 0.4:
            return str(self.r.randrange(5))
        if not ends or how < 0.5:
            return made
        return f"({self.r.choice(ends)} + ({self.r.choice([-2, -1, -1, 0, 0, 0, 1, 1, 2, 3])}))"

    def program(self, each: int) -> tuple[str, list[str]]:
        made, order = [], []
        for m in self.found:
            for name in m.signatures:
                whole = f"{m.name}.{name}"
                if whole in SKIPPED:
                    continue
                for _ in range(each):
                    tag = f"t{len(order)}"
                    try:
                        made.append(self.call(m, name, tag))
                    except Unmade as e:
                        self.uncovered[whole] = str(e)
                        break
                    order.append(whole)
        names = sorted({m.name for m in self.found} | {"Array", "Array.Builder", "Basics", "BigInt", "Bytes", "Bytes.Owned", "Bytes.Transient", "Dict", "Int64", "Set", "String", "UInt8", "Char", "Maybe"})
        exposed = {"Array": "Array", "Dict": "Dict", "Set": "Set", "String": "String", "Char": "Char", "Maybe": "Maybe(..)"}
        imports = "".join(f"import {n}{f' exposing ({exposed[n]})' if n in exposed else ''}\n" for n in names if n != "Basics") + "import Basics\nimport Console\nimport Task exposing (Task)\n"
        rows = "\n            , ".join(f"turns {t.split(' ', 1)[0]}" for t in made)
        main = f'''main : Task Never {{}}
main =
    Console.write
        (String.join " "
            (Array.map identity
                [ {rows.replace(chr(10) + "            ,", chr(10) + "                ,")}
                ]
            )
            ++ "\\n"
        )


{{-| How many of a call's turns held, and the first that broke its promise. -}}
turns : (Int -> Int) -> String
turns call =
    let
        said =
            Array.initialize {TURNS} 0 (\\i -> call i)
    in
    String.fromInt (Array.length (Array.keepIf (\\one -> one == 0) said)) ++ ":" ++ String.fromInt (Array.findIndex (\\one -> one == 2) said)


choose : Int -> a -> Array a -> a
choose at one others =
    Maybe.withDefault one (Array.get (Basics.modBy 4 at) others)


repeated : Int -> Array a -> Array a
repeated n few =
    if Array.length few >= n then
        few

    else
        repeated n (Array.append few few)


resized : Int -> a -> Array a -> Array a
resized n one xs =
    Array.initialize (Basics.min 5000 n) 0 (\\i -> Maybe.withDefault one (Array.get (if Array.isEmpty xs then 0 else i |> Basics.modBy (Basics.max 1 (Array.length xs))) xs))


bytesOf : Bytes.Bytes -> Array UInt8
bytesOf bytes =
    Array.initialize (Bytes.length bytes) 0 (\\i -> Maybe.withDefault (UInt8.fromInt 0) (Bytes.get i bytes))


'''
        return f"module Main exposing (main)\n\n{imports}\n\n{main}" + "\n\n".join(made), order


def whole_numbers(toks: list[str]) -> list[str]:
    """A refinement's arithmetic is of whole numbers and an `Int`'s wraps, so
    one that adds is evaluated at `Int64`: its names, its numbers and what its
    measures answer, each turned to one. (A part within parentheses is one
    token where a measure of something taken was put.)"""
    out, i = [], 0
    while i < len(toks):
        tok = toks[i]
        if re.match(r"^[A-Z][\w.]*\.[a-z]\w*$", tok):
            args = [tok]
            while i + 1 < len(toks) and re.match(r"^[\w(]", toks[i + 1]) and toks[i + 1] != "(":
                i += 1
                args.append(toks[i])
            call = " ".join(args)
            out.append(f"(Int64.fromInt ({call}))" if tok.split(".")[-1] in ("length", "count", "totalLength") else call)
        elif re.match(r"^(\d|0x|[a-z(]\w*)", tok) and tok != "(":
            out.append(f"(Int64.fromInt {tok})")
        else:
            out.append(tok)
        i += 1
    return out


def typed(expression: str, t: str) -> str:
    """An empty array says no type of its own."""
    return f"(Array.append {expression} (Array.takeFirst 0 (Array.singleton {DEFAULT.get(t[6:].strip(), '0')})))" if expression == "[]" else expression


DEFAULT = {"Int": "0", "UInt8": "(UInt8.fromInt 0)", "Int64": "(Int64.fromInt 0)", "String": '""', "Float": "0.5", "Char": "'a'", "Bool": "True", "{ k : Int, s : String }": '{ k = 0, s = "" }', "(Array Int)": "[ 0 ]", "(Maybe Int)": "(Just 0)", "Array Int": "[ 0 ]", "Maybe Int": "(Just 0)", "Bytes.Bytes": "Bytes.empty"}


def split(text: str) -> list[str]:
    out, depth, now = [], 0, ""
    for c in text:
        depth += {"(": 1, "{": 1, ")": -1, "}": -1}.get(c, 0)
        if c == " " and not depth:
            out.append(now)
            now = ""
        else:
            now += c
    return [x[1:-1] if x.startswith("(") else x for x in [*out, now] if x]


MEASURED = {"Array.Transient.Transient", "Array.Builder.Builder", "Bytes.Transient.Transient", "Bytes.Owned.Owned"}

# What keeps a call from asking for more memory than there is, in the
# signature's own names; `_0` is an argument it does not name. One that ends
# the program where it cannot answer (`OrCrash`) promises nothing there.
LIMITS = {
    "Array.initialize": "n < 5000",
    "Array.repeat": "n < 5000",
    "Array.range": "to < from || to - from < 5000",
    "Array.rangeChecked": "to < from || to - from < 5000",
    "Array.primNewOrCrash": "0 <= _0 && _0 < 5000",
    "Array.Builder.empty": "_0 < 5000",
    "Array.Builder.repeat": "n < 5000",
    "Array.Transient.new": "0 <= _0 && _0 < 5000",
    "Array.Transient.fill": "n < 5000",
    "Array.Transient.generate": "n < 5000",
    "Bytes.primNewOrCrash": "0 <= n && n < 5000",
    "Bytes.Builder.primNewOrCrash": "0 <= n && n < 5000",
    "Bytes.Encode.primNewOrCrash": "0 <= n && n < 5000",
    "Bytes.Transient.new": "n < 5000",
    # what only `mutants` calls
    "BigInt.powBy": "_0 < 50",
    "BigInt.shiftLeftBy": "_0 < 5000",
    "BigInt.maskTo": "_0 < 5000",
    "BigInt.fitsSigned": "_0 < 5000",
    "BigInt.toSigned": "_0 < 5000",
    "String.pad": "_0 < 5000",
    "String.padLeft": "_0 < 5000",
    "String.padRight": "_0 < 5000",
    "String.repeat": "_0 < 5000",
}
