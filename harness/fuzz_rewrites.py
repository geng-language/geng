"""`fuzz.py`'s part `rewrites`: a program written another way that means the
same must be judged the same and answer the same.

Every other part makes programs up. This one takes programs people wrote, the
corpus's, and random ones too, and changes what should not matter:

- `again`: every local gets a name from a few, each used again wherever its
  scope has ended, as often as the language lets it be. A pass that takes one
  name for another of the same spelling is wrong on such a program.
- `apart`: every local gets a name nothing else in the module has.
- `order`: the declarations of the module, and of each `let`, in another order.
- `wrapped`: some operands and arguments go through a function that answers
  what it is given, or a test that is true.
- `split`: a random program over several modules (`fuzz_programs.py`'s `split`),
  which import each other's functions by name, qualified or under an alias.

The first three change nothing the checker should notice, so what it refuses is
held as well. A wrapped value may hide what was known of it, so there only the
answer is.

The places come from `geng generate ast`, whose tree has each name's and each
declaration's position."""

from __future__ import annotations

import random

PLAIN = {"+", "-", "*", "//", "/", "++", "==", "/=", "<", "<=", ">", ">="}


class Unsuited(Exception):
    """A program this cannot rewrite."""


class Source:
    """A module's text and tree, and the edits to make of it."""

    def __init__(self, text: str, tree: dict) -> None:
        self.text, self.tree = text, tree
        self.starts = [0]
        for line in text.split("\n"):
            self.starts.append(self.starts[-1] + len(line) + 1)
        self.edits: list[tuple[int, int, str]] = []

    def at(self, p: dict) -> int:
        return self.starts[p["row"] - 1] + p["col"] - 1

    def span(self, node: dict) -> tuple[int, int]:
        return self.at(node["start"]), self.at(node["end"])

    def put(self, node: dict, old: str, new: str) -> None:
        a, b = self.span(node)
        if self.text[a:b] != old:
            raise Unsuited(f"{old!r} is not at its place, which has {self.text[a:b]!r}")
        self.edits.append((a, b, new))

    def done(self) -> str:
        text = self.text
        for a, b, new in sorted(self.edits, reverse=True):
            text = text[:a] + new + text[b:]
        return text


class Renamer:
    """Gives every local another name. With AGAIN, the first of a few that no
    scope around it uses; without, one of its own. A signature keeps its names,
    and a refinement within reads those, never a local."""

    def __init__(self, source: Source, again: bool, stem: str) -> None:
        self.s, self.again, self.stem, self.made = source, again, stem, 0

    def bound(self, pattern: dict) -> list[tuple[dict, str, bool]]:
        """The names PATTERN binds: where, which, and whether a field's own."""
        p = pattern["value"]
        kind = p["type"]
        if kind == "var":
            return [(pattern, p["name"], False)]
        if kind == "alias":
            return [*self.bound(p["pattern"]), (p["name"], p["name"]["value"], False)]
        if kind in ("ctor", "ctorQual"):
            return self.bound(p["arg"]) if p["arg"] else []
        if kind == "array":
            return [b for q in p["patterns"] for b in self.bound(q)]
        if kind == "record":
            return [b for f in p["fields"] for b in (self.bound(f["pattern"]) if f["pattern"] else [(f["field"], f["field"]["value"], True)])]
        return []

    def bind(self, names: list[tuple[dict, str, bool]], scope: dict, depth: int) -> tuple[dict, int]:
        inner = dict(scope)
        for node, name, field in names:
            if self.again:
                new = f"{self.stem}{depth}"
                depth += 1
            else:
                self.made += 1
                new = f"{self.stem}{self.made}"
            inner[name] = new
            self.s.put(node, name, f"{name} = {new}" if field else new)
        return inner, depth

    def function(self, args: list[dict], body: dict, scope: dict, depth: int) -> None:
        inner, deeper = self.bind([b for a in args for b in self.bound(a)], scope, depth)
        self.walk(body, inner, deeper)

    def walk(self, node: dict, scope: dict, depth: int) -> None:
        e = node["value"]
        kind = e["type"]
        if kind == "var":
            if e["name"] in scope and e["varType"] == "lower":
                self.s.put(node, e["name"], scope[e["name"]])
        elif kind == "lambda":
            self.function(e["patterns"], e["body"], scope, depth)
        elif kind == "let":
            names = [b for d in e["defs"] for b in ([(d["value"]["name"], d["value"]["name"]["value"], False)] if d["value"]["type"] == "define" else self.bound(d["value"]["pattern"]))]
            inner, deeper = self.bind(names, scope, depth)
            for d in e["defs"]:
                d = d["value"]
                if d["type"] == "define":
                    if d["typeSignature"]:
                        self.signed(d, inner)
                    self.function(d["args"], d["body"], inner, deeper)
                else:
                    self.walk(d["body"], inner, deeper)
            self.walk(e["body"], inner, deeper)
        elif kind == "when":
            self.walk(e["expression"], scope, depth)
            for b in e["branches"]:
                self.function([b["pattern"]], b["body"], scope, depth)
        elif kind == "if":
            for b in e["branches"]:
                self.walk(b["test"], scope, depth)
                self.walk(b["body"], scope, depth)
            self.walk(e["elseBranch"], scope, depth)
        elif kind == "annotated":
            self.walk(e["expression"], scope, depth)
        elif kind == "update":
            self.walk(e["record"], scope, depth)
            for f in e["newValues"]:
                self.walk(f["value"], scope, depth)
        elif kind == "record":
            for f in e["fields"]:
                self.walk(f["value"], scope, depth)
        elif kind == "binops":
            self.walk(e["left"], scope, depth)
            self.walk(e["right"], scope, depth)
        elif kind == "call":
            self.walk(e["fn"], scope, depth)
            for a in e["args"]:
                self.walk(a, scope, depth)
        elif kind == "array":
            for a in e["items"]:
                self.walk(a, scope, depth)
        else:
            for k in ("expr", "inner", "expression"):
                if k in e:
                    self.walk(e[k], scope, depth)

    def signed(self, d: dict, scope: dict) -> None:
        """A `let`'s signature starts with the name again, on a line before the
        definition's."""
        name, before = d["name"]["value"], self.s.at(d["name"]["start"])
        at = self.s.at(d["typeSignature"]["type_"]["start"])
        head = self.s.text.rfind(name, 0, at)
        rest = self.s.text[head + len(name): at].strip()
        if head < 0 or head >= before or not rest.startswith(":"):
            raise Unsuited("a signature's name is not found")
        self.s.edits.append((head, head + len(name), scope[name]))


def bodies(module: dict):
    """Each function of a module: its arguments and its body."""
    for v in module["values"]:
        yield v["value"]["value"]["args"], v["value"]["value"]["body"]
    for i in module["instances"]:
        for m in i["value"]["value"]["methods"]:
            yield m["value"]["args"], m["value"]["body"]
    for x in module["externs"]:
        if x["value"]["value"]["definition"]:
            yield x["value"]["value"]["definition"]["args"], x["value"]["value"]["definition"]["body"]


def renamed(s: Source, again: bool) -> str:
    stem = next(stem for stem in ("it", "local", "renamed", *(f"name{n}x" for n in range(100))) if stem not in s.text)
    names = Renamer(s, again, stem)
    for args, body in bodies(s.tree["module"]):
        names.function(args, body, {}, 0)
    return s.done()


def reordered(s: Source, r: random.Random) -> str:
    """The declarations shuffled, each with the comment above it, or, half the
    time, those of every `let`."""
    m = s.tree["module"]
    if r.random() < 0.5:
        parts = sorted(s.span(d) for kind in ("values", "classes", "instances", "unions", "aliases", "prims", "externs") for d in m[kind])
        head = max([s.at(m["name"]["end"]), *(s.span(i)[1] for i in m["imports"] + m["binops"] + ([m["docs"]] if m["docs"] else []))])
        after = s.text.find("\n\n", head)
        if len(parts) < 2 or after < 0 or after > parts[0][0]:
            raise Unsuited("nothing to put in another order")
        chunks, last = [], after
        for _, end in parts:
            chunks.append(s.text[last:end])
            last = end
        r.shuffle(chunks)
        return s.text[:after] + "".join(chunks) + s.text[last:]
    lets: list[list[dict]] = []

    def find(node) -> None:
        """The outermost `let`s of two definitions or more."""
        if isinstance(node, dict):
            if node.get("type") == "let" and len(node.get("defs", [])) > 1:
                lets.append(node["defs"])
                return
            for v in node.values():
                find(v)
        elif isinstance(node, list):
            for v in node:
                find(v)

    find([b for _, b in bodies(m)])
    if not lets:
        raise Unsuited("no `let` of two")
    for defs in lets:
        spans = [s.span(d) for d in defs]
        new = [s.text[a:b] for a, b in spans]
        r.shuffle(new)
        s.edits += [(a, b, text) for (a, b), text in zip(spans, new)]
    return s.done()


def wrapped(s: Source, r: random.Random) -> str:
    found: list[tuple[int, int]] = []

    def find(node) -> None:
        if isinstance(node, dict):
            if node.get("type") == "binops" and node["operator"]["value"] in PLAIN:
                found.extend(s.span(node[k]) for k in ("left", "right") if node[k]["value"]["type"] != "binops")
            elif node.get("type") == "call":
                found.extend(s.span(a) for a in node["args"])
            elif node.get("type") == "record" and node["fields"] and "value" in node["fields"][0]:
                found.extend(s.span(f["value"]) for f in node["fields"])
            for v in node.values():
                find(v)
        elif isinstance(node, list):
            for v in node:
                find(v)

    find([b for _, b in bodies(s.tree["module"])])
    found = [(a, b) for a, b in found if "\n" not in s.text[a:b]]
    r.shuffle(found)
    taken: list[tuple[int, int]] = []
    for a, b in found:
        if len(taken) < 12 and all(b <= x or y <= a for x, y in taken):
            taken.append((a, b))
            e = s.text[a:b]
            s.edits.append((a, b, r.choice([f"((\\given -> given) ({e}))", f"(if True then {e} else {e})", f"({e})", f"(when {{ given = {e} }} is {{ given }} -> given)"])))
    if not taken or "given" in s.text:
        raise Unsuited("nothing to wrap")
    return s.done()


WAYS = {
    "again": lambda s, r: renamed(s, True),
    "apart": lambda s, r: renamed(s, False),
    "order": reordered,
    "wrapped": wrapped,
}
