"""`fuzz.py`'s part `elements`: proofs about what is in an array, a set, a
dictionary, a builder, a `Maybe` or a `Result`.

What `core`'s functions do with elements is a table of the refinement
checker's (`internal/refine/src/Geng/Refine/Check/Table.geng`), held to their
types and to no body: a row that says `Dict.diff` keeps the second's values
would be believed. Each argument here has numbers of its own, `xs` 0 to 9 and
`ys` 100 to 109, so what comes out says which it came from. As in
`fuzz_widths.py`, functions are run with no claim, a claim is made of what some
runs answered, and one the checker proves must be so of every run."""

from __future__ import annotations

import random
import re

# Each argument: its type with each number's refinement, and its numbers.
ARGUMENTS = {
    "n": ("(n : Int where 900 <= n && n <= 909)", [900]),
    "xs": ("Array (e1 : Int where 0 <= e1 && e1 <= 9)", [0]),
    "ys": ("Array (e2 : Int where 100 <= e2 && e2 <= 109)", [100]),
    "s": ("Set (e3 : Int where 200 <= e3 && e3 <= 209)", [200]),
    "t": ("Set (e4 : Int where 205 <= e4 && e4 <= 214)", [205]),
    "d": ("Dict (k1 : Int where 400 <= k1 && k1 <= 409) (v1 : Int where 500 <= v1 && v1 <= 509)", [400, 500]),
    "e": ("Dict (k2 : Int where 405 <= k2 && k2 <= 414) (v2 : Int where 600 <= v2 && v2 <= 609)", [405, 600]),
    "m": ("Maybe (e5 : Int where 700 <= e5 && e5 <= 709)", [700]),
    "w": ("Result Int (e7 : Int where 850 <= e7 && e7 <= 859)", [800, 850]),
}
PLAIN = {"n": "Int", "xs": "Array Int", "ys": "Array Int", "s": "Set Int", "t": "Set Int", "d": "Dict Int Int", "e": "Dict Int Int", "m": "Maybe Int", "w": "Result Int Int"}
RESULT = {"I": "(r : Int where #)", "A": "Array (r : Int where #)", "S": "Set (r : Int where #)", "M": "Maybe (r : Int where #)", "D": "Dict (rk : Int where #) (rv : Int where #)", "R": "Result Int (r : Int where #)"}
CASES = 24


class Maker:
    def __init__(self, r: random.Random) -> None:
        self.r = r
        self.depth = self.top = 0

    # Each case's arguments.

    def case(self) -> str:
        r = self.r
        some = lambda low, most: [low + r.randrange(10) for _ in range(r.choice([0, 1, 1, 2, 3, most]))]  # noqa: E731
        row = {"n": str(900 + r.randrange(10))}
        for v, (_, low) in ARGUMENTS.items():
            if v in ("xs", "ys"):
                row[v] = f"[ {', '.join(map(str, some(low[0], 9)))} ]".replace("[  ]", "[]")
            elif v in ("s", "t"):
                row[v] = f"Set.fromArray [ {', '.join(map(str, some(low[0], 8)))} ]".replace("[  ]", "[]")
            elif v in ("d", "e"):
                row[v] = "Dict.empty" + "".join(f" |> Dict.set {k} {low[1] + r.randrange(10)}" for k in some(low[0], 8))
            elif v == "m":
                row[v] = "Nothing" if r.random() < 0.3 else f"Just {low[0] + r.randrange(10)}"
            elif v == "w":
                row[v] = f"Err {low[0] + r.randrange(10)}" if r.random() < 0.5 else f"Ok {low[1] + r.randrange(10)}"
        return "{ " + ", ".join(f"{k} = {v}" for k, v in row.items()) + " }"

    # Functions handed over.

    def name(self) -> str:
        self.depth += 1
        return f"x{self.depth}"

    def test(self, *names: str) -> str:
        v = self.r.choice(names)
        return self.r.choice([f"{v} > {self.near()}", f"modBy {self.r.choice([2, 3])} {v} == {self.r.choice([0, 1])}", f"{v} /= {self.near()}", "True", "False"])

    def near(self) -> int:
        return self.r.choice([0, 100, 200, 205, 400, 405, 500, 600, 700, 800, 850, 900]) + self.r.randrange(10)

    def predicate(self, arity: int = 1) -> str:
        names = [self.name() for _ in range(arity)]
        body = self.test(*names)
        return f"(\\{' '.join(n if re.search(rf'{n}(?!\d)', body) else '_' for n in names)} -> {body})"

    def of(self, *names: str) -> str:
        """An `Int` made of an element: itself, more often than not."""
        v = self.r.choice(names)
        return self.r.choice([v, v, v, f"{v} + {self.r.randrange(4)}", f"min {v} {self.near()}", f"if {v} > {self.near()} then {v} else {self.r.randrange(10)}", str(self.near())])

    def function(self, arity: int = 1, wrap: str = "{}") -> str:
        names = [self.name() for _ in range(arity)]
        body = wrap.format(self.of(*names))
        return f"(\\{' '.join(n if re.search(rf'{n}(?!\d)', body) else '_' for n in names)} -> {body})"

    def maybe(self, arity: int = 1) -> str:
        names = [self.name() for _ in range(arity)]
        body = f"if {self.test(*names)} then Just ({self.of(*names)}) else Nothing"
        return f"(\\{' '.join(n if re.search(rf'{n}(?!\d)', body) else '_' for n in names)} -> {body})"

    def index(self) -> str:
        return self.r.choice(["0", "0", "1", "1", "2", "3", "(-1)", "(-2)", "20"])

    # An expression of each type.

    def make(self, t: str, depth: int) -> str:
        r = self.r
        if depth <= 0:
            return {"I": r.choice(["n", "n", str(r.randrange(10))]), "A": r.choice(["xs", "ys", "xs", "ys", "([] : Array Int)", "[ n ]"]), "S": r.choice(["s", "t"]), "D": r.choice(["d", "e"]), "M": r.choice(["m", "m", "(Just n)", "(Array.get 0 xs)"]), "R": "w", "B": f"(Array.Builder.fromArray {r.choice(['xs', 'ys'])})"}[t]
        I, A, S, D, M, R, B = (lambda t=t: self.make(t, depth - 1) for t in "IASDMRB")  # noqa: E741
        k, f, f2, p, p2, g, g2 = self.index, self.function, lambda: self.function(2), self.predicate, lambda: self.predicate(2), self.maybe, lambda: self.maybe(2)
        x, y = self.name(), self.name()
        ways = {
            "I": [
                lambda: f"(Maybe.withDefault {I()} {M()})", lambda: f"(Result.withDefault {I()} {R()})",
                lambda: f"(Array.foldl (\\{x} {y} -> {r.choice([x, y, f'max {x} {y}', f'min {x} {y}'])}) {I()} {A()})".replace(f"\\{x} {y}", self.unused(x, y)),
                lambda: self.fold("Array.foldl", I(), A()), lambda: self.fold("Array.foldr", I(), A()), lambda: self.fold("Set.foldl", I(), S()), lambda: self.fold("Set.foldr", I(), S()),
                lambda: self.fold("Dict.foldl", I(), D(), 2), lambda: self.fold("Dict.foldr", I(), D(), 2),
                lambda: f"(when {M()} is\n        Just {x} ->\n            {x}\n\n        Nothing ->\n            {I()}\n    )",
            ],
            "A": [
                lambda: f"(Array.map {f()} {A()})", lambda: f"(Array.indexedMap (\\_ {x} -> {self.of(x)}) {A()})".replace(f"\\_ {x} ->", f"\\_ {x} ->"), lambda: f"(Array.initialize {r.randrange(5)} {k()} {f()})", lambda: f"(Array.repeat {r.randrange(4)} {I()})",
                lambda: f"(Array.keepIf {p()} {A()})", lambda: f"(Array.indexedKeepIf {p2()} {A()})", lambda: f"(Array.mapAndKeepJust {g()} {A()})", lambda: f"(Array.reverse {A()})",
                lambda: f"(Array.set {k()} {I()} {A()})", lambda: f"(Array.setMany {k()} {A()} {A()})", lambda: f"(Array.update {k()} {f()} {A()})", lambda: f"(Array.insert {k()} {I()} {A()})", lambda: f"(Array.insertMany {k()} {A()} {A()})",
                lambda: f"(Array.remove {k()} {A()})", lambda: f"(Array.removeMany {k()} {k()} {A()})", lambda: f"(Array.pushFirst {I()} {A()})", lambda: f"(Array.pushLast {I()} {A()})", lambda: f"(Array.splice {k()} {k()} {A()} {A()})",
                lambda: f"(Array.prepend {A()} {A()})", lambda: f"(Array.append {A()} {A()})", lambda: f"(Array.flatten [ {A()}, {A()} ])", lambda: f"(Array.mapAndFlatten (\\{x} -> [ {self.of(x)}, {x} ]) {A()})", lambda: f"(Array.intersperse {I()} {A()})",
                lambda: f"(Array.map2 {f2()} {A()} {A()})", lambda: f"(Array.slice {k()} {k()} {A()})", *[lambda n=n: f"(Array.{n} {k()} {A()})" for n in ("dropFirst", "dropLast", "takeFirst", "takeLast")],
                lambda: f"(Array.partition {p()} {A()}).{r.choice(['trues', 'falses'])}", lambda: f"(Array.sort {A()})", lambda: f"(Array.sortBy {f()} {A()})", lambda: f"(Array.sortWith (\\{x} {y} -> compare {y} {x}) {A()})",
                lambda: f"(when Array.{r.choice(['popFirst', 'popLast'])} {A()} is\n        Just {x} ->\n            {x}.REST\n\n        Nothing ->\n            {A()}\n    )",
                lambda: f"(Set.toArray {S()})", lambda: f"(Dict.keys {D()})", lambda: f"(Dict.values {D()})", lambda: f"(Array.Builder.toArray {B()})", lambda: f"(Array.Builder.slice {k()} {k()} {B()})", lambda: f"(Array.singleton {I()})",
                lambda: f"(Array.foldl (\\{x} {y} -> Array.{r.choice(['pushLast', 'pushFirst'])} ({self.of(x)}) {y}) {A()} {A()})",
            ],
            "S": [
                lambda: f"(Set.singleton {I()})", lambda: f"(Set.set {I()} {S()})", lambda: f"(Set.toggle {I()} {S()})", lambda: f"(Set.remove {I()} {S()})", lambda: f"(Set.union {S()} {S()})", lambda: f"(Set.intersect {S()} {S()})", lambda: f"(Set.diff {S()} {S()})",
                lambda: f"(Set.fromArray {A()})", lambda: f"(Set.map {f()} {S()})", lambda: f"(Set.keepIf {p()} {S()})", lambda: f"(Set.mapAndKeepJust {g()} {S()})", lambda: f"(Set.partition {p()} {S()}).{r.choice(['trues', 'falses'])}",
            ],
            "D": [
                lambda: f"(Dict.set {I()} {I()} {D()})", lambda: f"(Dict.remove {I()} {D()})", lambda: f"(Dict.update {r.choice([I(), str(400 + r.randrange(14))])} (\\{x} -> {r.choice([x, f'Maybe.map {f()} {x}', f'Maybe.withDefault {I()} {x} |> Just'])}) {D()})",
                lambda: f"(Dict.updateWithDefault {r.choice([I(), str(400 + r.randrange(14))])} {I()} {f()} {D()})", lambda: f"(Dict.singleton {I()} {I()})", lambda: f"(Dict.union {D()} {D()})", lambda: f"(Dict.intersect {D()} {D()})", lambda: f"(Dict.diff {D()} {D()})",
                lambda: f"(Dict.map {f2()} {D()})", lambda: f"(Dict.keepIf {p2()} {D()})", lambda: f"(Dict.mapAndKeepJust {g2()} {D()})", lambda: f"(Dict.partition {p2()} {D()}).{r.choice(['trues', 'falses'])}",
            ],
            "M": [
                lambda: f"(Array.get {k()} {A()})", *[lambda n=n: f"(Array.{n} {A()})" for n in ("first", "last", "minimum", "maximum")], lambda: f"(Maybe.map .value (Array.{r.choice(['findFirst', 'findLast'])} {p()} {A()}))",
                lambda: f"(Set.{r.choice(['first', 'last'])} {S()})", lambda: f"(Set.{r.choice(['findFirst', 'findLast'])} {p()} {S()})", lambda: f"(Dict.get {r.choice([I(), str(400 + r.randrange(14))])} {D()})",
                lambda: f"(Maybe.map .{r.choice(['key', 'value'])} (Dict.{r.choice(['first', 'last'])} {D()}))", lambda: f"(Maybe.map .{r.choice(['key', 'value'])} (Dict.{r.choice(['findFirst', 'findLast'])} {p2()} {D()}))",
                lambda: f"(Maybe.map {f()} {M()})", lambda: f"(Maybe.map2 {f2()} {M()} {M()})", lambda: f"(Maybe.keepIf {p()} {M()})", lambda: f"(Maybe.andThen {g()} {M()})", lambda: f"(Maybe.orElseLazy (\\_ -> {M()}) {M()})", lambda: f"(Result.toMaybe {R()})", lambda: f"(Array.Builder.get {k()} {B()})",
            ],
            "R": [
                lambda: f"(Result.map {f()} {R()})", lambda: f"(Result.mapError {f()} {R()})", lambda: f"(Result.fromMaybe {I()} {M()})", lambda: f"(Result.andThen (\\{x} -> if {self.test(x)} then Ok ({self.of(x)}) else Err ({self.of(x)})) {R()})",
                lambda: f"(Result.onError (\\{x} -> if {self.test(x)} then Ok ({self.of(x)}) else Err ({self.of(x)})) {R()})",
            ],
            "B": [
                lambda: f"(Array.Builder.fromArray {A()})", lambda: f"(Array.Builder.pushLast {I()} {B()})", lambda: f"(Array.Builder.append {A()} {B()})", lambda: f"(Array.Builder.appendSlice {k()} {k()} {B()} {B()})", lambda: f"(Array.Builder.set {k()} {I()} {B()})", lambda: f"(Array.Builder.update {k()} {f()} {B()})",
                lambda: f"(Array.Builder.setMany {k()} {A()} {B()})", lambda: f"(Array.Builder.fill {k()} {k()} {I()} {B()})", lambda: f"(Array.Builder.copyWithin {k()} {k()} {k()} {B()})", lambda: f"(Array.Builder.moveWithin {k()} {k()} {k()} {I()} {B()})", lambda: f"(Array.Builder.rotate {k()} {k()} {k()} {B()})",
                lambda: f"(Array.Builder.copy {B()})", lambda: f"(Array.Builder.swap {k()} {I()} {B()}).builder", lambda: f"(Array.Builder.repeat {r.randrange(4)} {I()})",
            ],
        }  # fmt: skip
        made = r.choice(ways[t])()
        while made.startswith("(when") and depth < self.top:
            made = r.choice(ways[t])()  # one within an expression would be laid out wrong
        if ".REST" in made:
            made = made.replace(".REST", ".rest" if "popFirst" in made.split(" is\n")[0].rsplit("when ", 1)[-1][:20] else ".initial", 1)
        return made

    def unused(self, *names: str) -> str:
        return "\\" + " ".join(names)

    def fold(self, name: str, start: str, over: str, arity: int = 1) -> str:
        names = [self.name() for _ in range(arity)]
        acc = self.name()
        one = self.r.choice(names)
        body = self.r.choice([one, f"max {one} {acc}", f"min {one} {acc}", f"if {self.test(one)} then {one} else {acc}"])
        return f"({name} (\\{' '.join(n if re.search(rf'{n}(?!\d)', body) else '_' for n in [*names, acc])} -> {body}) {start} {over})"

    # Programs.

    HEAD = "\nimport Array exposing (Array)\nimport Array.Builder\nimport Dict exposing (Dict)\nimport Maybe exposing (Maybe(..))\nimport Result exposing (Result(..))\nimport Set exposing (Set)\n"

    def program(self, functions: int) -> str:
        self.made = []
        for i in range(functions):
            t = self.r.choice("IAASSDDDMMR")
            self.top = self.r.choice([1, 1, 2, 2, 3])
            self.made.append({"name": f"f{i}", "type": t, "body": self.make(t, self.top)})
        plain = {"I": "Int", "A": "Array Int", "S": "Set Int", "M": "Maybe Int", "D": "Dict Int Int", "R": "Result Int Int"}
        text = f"module Main exposing (main)\n{self.HEAD}import Console\nimport String\nimport Task exposing (Task)\n\n\n"
        for f in self.made:
            text += f"{f['name']} : {' -> '.join(PLAIN.values())} -> {plain[f['type']]}\n{f['name']} {self.names(f)} =\n    {f['body']}\n\n\n"
        text += "type alias Case =\n    { " + ", ".join(f"{k} : {v}" for k, v in PLAIN.items()) + " }\n\n\n"
        text += "cases : Array Case\ncases =\n    [ " + "\n    , ".join(self.case() for _ in range(CASES)) + "\n    ]\n\n\n"
        text += """numbers : Array Int -> String
numbers xs =
    String.join "," (Array.map String.fromInt xs)


showI : Int -> String
showI n =
    String.fromInt n


showA : Array Int -> String
showA xs =
    numbers xs


showS : Set Int -> String
showS s =
    numbers (Set.toArray s)


showM : Maybe Int -> String
showM m =
    when m is
        Just n ->
            String.fromInt n

        Nothing ->
            ""


showD : Dict Int Int -> String
showD d =
    numbers (Dict.keys d) ++ ";" ++ numbers (Dict.values d)


showR : Result Int Int -> String
showR w =
    when w is
        Err _ ->
            ""

        Ok v ->
            String.fromInt v


every : (Case -> String) -> String
every one =
    String.join " " (Array.map (\\c -> "." ++ one c) cases) ++ "\\n"


"""
        args = " ".join(f"c.{v}" for v in PLAIN)
        return text + "main : Task Never {}\nmain =\n    Console.write\n        (" + "\n            ++ ".join(f"every (\\c -> show{f['type']} ({f['name']} {args}))" for f in self.made) + "\n        )\n"

    def names(self, f: dict) -> str:
        return " ".join(v if re.search(rf"(?<![\w.]){v}(?![\w.])", f["body"]) else "_" for v in PLAIN)

    def answers(self, printed: str) -> bool:
        rows = printed.strip("\n").split("\n")
        if len(rows) != len(self.made):
            return False
        for f, row in zip(self.made, rows):
            f["all"] = [[[int(n) for n in part.split(",") if n] for part in one[1:].split(";")] for one in row.split(" ")]
            if len(f["all"]) != CASES:
                return False
        return True

    def claims(self) -> str:
        self.claimed = []
        for f in self.made:
            for seen in (f["all"], f["all"][: self.r.choice([3, 6, 12])]):
                bounds = []
                for part in range(len(seen[0])):
                    found = [n for one in seen for n in one[part]]
                    low, high = (min(found), max(found)) if found else (self.r.randrange(900), 0)
                    if not found:
                        high = low + 9
                    elif self.r.random() < 0.6:
                        # whole arguments' worth of numbers, which start at 0 or 5
                        low, high = low // 5 * 5, high // 5 * 5 + 4
                    bounds.append((low, high))
                text = RESULT[f["type"]]
                for binder, (low, high) in zip(re.findall(r"\((r\w?) :", text), bounds):
                    text = text.replace("#", f"{low} <= {binder} && {binder} <= {high}", 1)
                name = f"g{len(self.claimed)}"
                types = " -> ".join(a[0] for a in ARGUMENTS.values())
                self.claimed.append({"name": name, "bounds": bounds, "said": text, "of": f, "text": f"{name} : {types} -> {text}\n{name} {self.names(f)} =\n    {f['body']}\n\n\n"})
        return f"module Main exposing ({', '.join(c['name'] for c in self.claimed)})\n{self.HEAD}\n\n" + "".join(c["text"] for c in self.claimed)

    def judged(self, refused: set[str]):
        for c in self.claimed:
            if c["name"] in refused:
                continue
            wrong = None
            for i, one in enumerate(c["of"]["all"]):
                for part, (low, high) in zip(one, c["bounds"]):
                    wrong = wrong or next((f"case {i} answers {one}, and `{c['said']}` is not so" for n in part if not low <= n <= high), None)
            yield c, wrong
