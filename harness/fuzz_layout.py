"""`fuzz.py`'s `layout` part (`docs/m4-self-host.md` §SH102): random programs
that hand records through code that knows only some of their fields.

node finds a field by its name and a native program by its offset, which the
types give, so a type the compiler gets wrong is a wrong answer natively and a
right one on node: the two must print the same. A function takes a record that
extends a variable, written as itself, as an alias at any name, as an alias of
an alias, at an open record, or in a type of the program's own, and hands it on:
to another function, through a closure, a `Maybe`, an `Array`, a `Dict`, a pair,
an update, a local function. It is called on records of other fields, with
those the function names among them at other offsets."""

from __future__ import annotations

import random

FIELDS = ["able", "beta", "code", "data", "edge", "fork", "gate", "hold", "item", "join", "kind", "left", "mark", "next", "open", "part"]

# A type: how it is shown, and values of it.
TYPES = {
    "Int": ("String.fromInt {}", lambda r: lit(r.randint(-99, 99))),
    "Float": ("String.fromFloat {}", lambda r: lit(r.randint(-9, 9) + 0.5)),
    "Int64": ("String.fromInt (Int64.toInt {})", lambda r: f"(Int64.fromInt {lit(r.randint(-99, 99))})"),
    "UInt8": ("String.fromInt (UInt8.toInt {})", lambda r: f"(UInt8.fromIntWrap {r.randint(0, 255)})"),
    "Char": ("String.fromChar {}", lambda r: f"'{r.choice('abcxyz')}'"),
    "Bool": ("showBool {}", lambda r: r.choice(["True", "False"])),
    "Color": ("showColor {}", lambda r: r.choice(["Red", "Green", "Blue"])),
    "String": ("{}", lambda r: f'"{r.choice(["p", "qq", "rst", ""])}"'),
    "Array Int": ("showInts {}", lambda r: "[ " + ", ".join(str(r.randint(0, 9)) for _ in range(r.randint(1, 3))) + " ]"),
    "Maybe Float": ("showMaybe {}", lambda r: r.choice(["Nothing", "(Just 2.5)", "(Just -0.5)"])),
    "{ x : Int, y : Float }": ("showPoint {}", lambda r: f"{{ x = {lit(r.randint(-9, 9))}, y = {lit(r.randint(0, 9) + 0.25)} }}"),
}


def lit(n) -> str:
    return f"({n})" if n < 0 else str(n)


PRELUDE = '''

type Color
    = Red
    | Green
    | Blue


type Holder a
    = Holder a


type Pair a b
    = Pair { first : a, second : b }


type Chain a
    = Stop
    | Link { value : a, rest : Chain a }


showBool : Bool -> String
showBool b =
    if b then
        "T"

    else
        "F"


showColor : Color -> String
showColor c =
    when c is
        Red ->
            "red"

        Green ->
            "green"

        Blue ->
            "blue"


showInts : Array Int -> String
showInts items =
    String.join "." (Array.map String.fromInt items)


showMaybe : Maybe Float -> String
showMaybe m =
    when m is
        Just f ->
            String.fromFloat f

        Nothing ->
            "-"


showPoint : { x : Int, y : Float } -> String
showPoint p =
    String.fromInt p.x ++ "/" ++ String.fromFloat p.y


same : a -> a
same x =
    x


twice : (a -> a) -> a -> a
twice f x =
    f (f x)


heldBy : Holder a -> a
heldBy (Holder x) =
    x


firstOf : Pair a b -> a
firstOf (Pair p) =
    p.first


secondOf : Pair a b -> b
secondOf (Pair p) =
    p.second


chained : (a -> String) -> Chain a -> String
chained show chain =
    when chain is
        Stop ->
            "."

        Link { value, rest } ->
            show value ++ chained show rest


'''


class Maker:
    def __init__(self, r: random.Random):
        self.r, self.n = r, 0
        fields = r.sample(FIELDS, 9)
        # each name has one type in a program, so that any record fits any use
        self.types = {f: r.choice(list(TYPES)) for f in fields}
        self.aliases: list[tuple[str, set[str]]] = []
        self.boxes: list[tuple[str, set[str]]] = []
        self.functions: list[dict] = []

    def name(self, stem: str) -> str:
        self.n += 1
        return f"{stem}{self.n}"

    def some(self, low: int, high: int, among=None) -> set[str]:
        among = sorted(among if among is not None else self.types)
        return set(self.r.sample(among, min(len(among), self.r.randint(low, high))))

    def fields(self, names) -> str:
        return ", ".join(f"{f} : {self.types[f]}" for f in sorted(names, key=lambda f: self.r.random()))

    def shown(self, f: str, of: str) -> str:
        return "(" + TYPES[self.types[f]][0].format(f"{of}.{f}") + ")"

    def value(self, names) -> str:
        return "{ " + ", ".join(f"{f} = {TYPES[self.types[f]][1](self.r)}" for f in sorted(names)) + " }"

    def declarations(self) -> str:
        text = ""
        for _ in range(4):
            name, own = self.name("Alias"), self.some(1, 3)
            var = self.r.choice("abrz")
            if self.aliases and self.r.random() < 0.5:
                other, had = self.r.choice(self.aliases)
                own -= had
                if not own:
                    continue
                text += f"type alias {name} {var} =\n    {other} {{ {var} | {self.fields(own)} }}\n\n\n"
                own = own | had
            else:
                text += f"type alias {name} {var} =\n    {{ {var} | {self.fields(own)} }}\n\n\n"
            self.aliases.append((name, own))
        for _ in range(3):
            name, var = self.name("Box"), self.r.choice("abrz")
            how = self.r.random()
            if self.boxes and how < 0.35:
                other, own = self.r.choice(self.boxes)
                text += f"type {name} {var}\n    = {name} ({other} {var})\n    | {name}Not\n\n\n"
                self.boxes.append((name, own))
                continue
            if how < 0.6:
                alias, own = self.r.choice(self.aliases)
                inside = f"({alias} {var})"
            else:
                own = self.some(1, 3)
                inside = f"{{ {var} | {self.fields(own)} }}"
            text += f"type {name} {var}\n    = {name} {inside}\n    | {name}Not\n\n\n"
            self.boxes.append((name, own))
        self.inside = {}
        return text

    def signature(self, need: set[str], var: str) -> tuple[str, set[str]]:
        """A type of the records that have NEED, and all it says they have."""
        fits = [(a, own) for a, own in self.aliases if own & need]
        if fits and self.r.random() < 0.75:
            alias, own = self.r.choice(fits)
            more = need - own
            if more or self.r.random() < 0.2:
                more = more or self.some(1, 2, set(self.types) - own)
                return f"{alias} {{ {var} | {self.fields(more)} }}", own | more
            return f"{alias} {var}", own | need
        return f"{{ {var} | {self.fields(need)} }}", set(need)

    def block(self, v: str, has: set[str], d: int) -> list[str]:
        """Lines of a `String`, of the record V, known to have the fields HAS."""
        r = self.r
        if d <= 0 or r.random() < 0.12:
            return [" ++ ".join(self.shown(f, v) for f in sorted(self.some(1, 4, has)))]
        q, how = self.name("q"), r.randrange(22)
        callees = [f for f in self.functions if f["need"] <= has and f["box"] is None]
        boxed = [f for f in self.functions if f["need"] <= has and f["box"]]
        boxes = [(b, own) for b, own in self.boxes if own <= has]
        rest = lambda: self.block(q, has, d - 1)  # noqa: E731
        let = lambda text, body: ["let", f"    {q} =", f"        {text}", "in", *body]  # noqa: E731
        shows = lambda: " ++ ".join(self.shown(f, q) for f in sorted(self.some(1, 3, has)))  # noqa: E731
        if how <= 3 and callees:
            f = r.choice(callees)
            if f["same"]:
                return let(f"{f['name']} {v}", rest())
            return let(f"{f['name']} {v}", [f"{q} ++ {self.shown(r.choice(sorted(has)), v)}"])
        if how <= 6 and boxed:
            f = r.choice(boxed)
            return let(f"{f['name']} {self.wrapped(f['box'], v)}", [f"{q} ++ {self.shown(r.choice(sorted(has)), v)}"])
        if how == 7 and boxes:
            b, _ = r.choice(boxes)
            return let(self.wrapped(b, v), self.opened(b, q, has, d - 1))
        if how == 8:
            f = r.choice(sorted(has))
            return let(f"{{ {v} | {f} = {TYPES[self.types[f]][1](r)} }}", rest())
        if how == 9:
            return let(f"{r.choice(['same', 'twice same', 'twice (twice same)'])} {v}", rest())
        if how == 10:
            return let(f"heldBy (Holder {v})", rest())
        if how == 11:
            other = TYPES[r.choice(list(TYPES))][1](r)
            return let(r.choice([f"firstOf (Pair {{ first = {v}, second = {other} }})", f"secondOf (Pair {{ first = {other}, second = {v} }})"]), rest())
        if how == 12:
            k = self.name("k")
            return ["let", f"    {k} _ =", f"        {v}", "", f"    {q} =", f"        {k} {{}}", "in", *rest()]
        if how == 13:
            return [f"when {r.choice([f'Just {v}', f'Array.first [ {v} ]', f'Dict.get 1 (Dict.set 1 {v} Dict.empty)', f'Array.last [ {v}, same {v} ]'])} is", f"    Just {q} ->", *deeper(rest(), 2), "", "    Nothing ->", '        ""']
        if how == 14:
            return [f'String.join "," (Array.map (\\{q} -> {shows()}) [ {v}, {v} ])']
        if how == 15:
            return [f'Array.foldl (\\{q} acc -> acc ++ {shows()}) "" [ {v}, same {v} ]']
        if how == 16:
            return [f"chained (\\{q} -> {shows()}) (Link {{ value = {v}, rest = Link {{ value = {v}, rest = Stop }} }})"]
        if how == 17:
            # a local function that is itself of any record
            g, f = self.name("g"), r.choice(sorted(has))
            text = TYPES[self.types[f]][0].format(f"{q}.{f}")
            return ["let", f"    {g} {q} =", f"        {text}", "in", f"{g} {v} ++ {g} {{ {f} = {v}.{f} }} ++ {g} (same {v})"]
        if how >= 19:
            # a function of the caller's own, used at several types in a loop's
            # callback, and perhaps in a loop inside it
            g, k, n = self.name("g"), self.name("k"), self.name("n")
            kinds = r.sample(list(TYPES), r.randint(1, 3))
            whole = " ++ ".join(self.shown(f, f"({g} {v} {q})") for f in sorted(self.some(1, 3, has)))
            uses = [whole, *(f"({TYPES[t][0].format(f'({g} {TYPES[t][1](r)} {TYPES[t][1](r)})')})" for t in kinds)]
            r.shuffle(uses)
            if r.random() < 0.3:
                uses[-1] = f'Array.foldl (\\{n} {k} -> {k} ++ {uses[-1]}) "" [ 1, 2 ]'
            else:
                k, n = "", ""
            loop = r.choice([f'Array.foldl (\\{q} acc -> acc ++ {" ++ ".join(uses)}) "" [ {v}, same {v} ]', f'Dict.foldl (\\_ {q} acc -> acc ++ {" ++ ".join(uses)}) "" (Dict.set 1 {v} Dict.empty)', f'String.join "," (Array.map (\\{q} -> {" ++ ".join(uses)}) [ {v} ])'])
            flag = r.choice(["True", "False"])
            return ["let", f"    {g} x y =", f"        if {flag} then", "            x", "", "        else", "            y", "in", loop]
        k, f = self.name("k"), r.choice(sorted(has))
        return ["let", f"    {k} =", f"        {{ whole = {v}, extra = 1.5 }}", "", f"    {q} =", f"        {k}.whole", "in", *rest()]

    def wrapped(self, box: str, v: str) -> str:
        chain = [box]
        while chain[-1] in self.nested:
            chain.append(self.nested[chain[-1]])
        for b in reversed(chain):
            v = f"({b} {v})"
        return v

    def opened(self, box: str, v: str, has: set[str], d: int) -> list[str]:
        q = self.name("q")
        inner = self.opened(self.nested[box], q, has, d) if box in self.nested else self.block(q, has, d)
        return [f"when {v} is", f"    {box} {q} ->", *deeper(inner, 2), "", f"    {box}Not ->", '        "not"']

    def function(self) -> str:
        r, name, var = self.r, self.name("f"), self.r.choice("abckrz")
        kind = r.random()
        if kind < 0.35:
            box, own = r.choice(self.boxes)
            tipe, need, body = f"{box} {var}", own, self.opened(box, "v", own, 3)
            self.functions.append({"name": name, "need": set(need), "box": box, "same": False})
            return self.written(name, f"{tipe} -> String", body)
        need = self.some(1, 4)
        tipe, need = self.signature(need, var)
        if kind < 0.55:
            f = r.choice(sorted(need))
            body = r.choice([["v"], [f"{{ v | {f} = {TYPES[self.types[f]][1](r)} }}"], ["same v"], ["heldBy (Holder v)"]])
            self.functions.append({"name": name, "need": need, "box": None, "same": True})
            return self.written(name, f"{tipe} -> {tipe}", body)
        body = self.block("v", need, 4)
        self.functions.append({"name": name, "need": need, "box": None, "same": False})
        return self.written(name, f"{tipe} -> String", body)

    def written(self, name: str, tipe: str, body: list[str]) -> str:
        head = f"{name} : {tipe}\n" if self.r.random() < 0.85 else ""
        return f"{head}{name} v =\n" + "\n".join(deeper(body)) + "\n\n\n"

    def program(self, functions: int) -> str:
        text = self.declarations()
        # which box holds which
        self.nested = {}
        for line in text.split("\n"):
            words = line.replace("(", " ").replace(")", " ").split()
            if len(words) == 4 and words[0] == "=" and words[2].startswith("Box"):
                self.nested[words[1]] = words[2]
        text += "".join(self.function() for _ in range(functions))
        calls = []
        for f in self.functions:
            for _ in range(3):
                v = self.value(f["need"] | self.some(0, 5))
                given = f"({v})" if not f["box"] else self.wrapped(f["box"], v)
                call = f"{f['name']} {given}"
                if f["same"]:
                    call = f"(({call}) |> \\v -> " + " ++ ".join(self.shown(x, "v") for x in sorted(f["need"])) + ")"
                calls.append(f'"{f["name"]} " ++ {call}')
        main = "main : Task Never {}\nmain =\n    Console.write\n        (String.join \"\\n\"\n            [ " + "\n            , ".join(calls) + '\n            ]\n            ++ "\\n"\n        )\n'
        return "module Main exposing (main)\n\nimport Console\nimport Dict\nimport Int64\nimport Task exposing (Task)\nimport UInt8\n" + PRELUDE + text + main


def deeper(lines: list[str], by: int = 1) -> list[str]:
    return [("    " * by + line) if line else line for line in lines]
