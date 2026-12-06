#!/usr/bin/env python3
"""Rewrite elm-style test modules to `test`'s suites (releasing.md §RL17).

    scripts/convert-elm-tests.py FILE...

Each FILE is a test module or a suite's `Main`, rewritten in place:

  - In a test module, `describe` becomes `group` and `test` becomes `pure`
    (bare, or as `Test.describe` and `Test.test`, and in an `exposing` list);
    `fuzz`, `fuzz2`, `fuzz3` and `fuzzWith` are kept. A type `Test` becomes
    `Test {}`, the fixture of a suite without one.
  - Its `tests : Test`, whose body ends in a `describe "NAME" [...]`, becomes
    `suites : Array Test.Suite`: a suite named NAME without fixtures, whose
    tests are the list. The module exposes `suites` instead of `tests`.
  - A `Main` whose `main` runs `describe "..." [ A.tests, ... ]` runs
    `A.suites ++ ...` with `Test.Runner.Node.run`, given the environment.

The rewrite reads code outside string literals and comments only. What it
cannot rewrite it leaves, and says so; the compiler finds the rest, and each
suite is held to the count it had (`harness/suites.py`). The output is meant
to be formatted with `geng fmt` afterwards.
"""

import re
import sys
from pathlib import Path

NO_FIXTURES = [
    "setUpSuite = Test.noSuiteFixture",
    "tearDownSuite = Test.noTearDown",
    "setUp = Test.noFixture",
    "tearDown = Test.noTearDown",
]


def segments(text: str):
    """The text as (is_code, piece) pairs: strings, chars and comments are not
    code."""
    i, n, start = 0, len(text), 0
    out = []

    def flush(upto):
        if upto > start:
            out.append((True, text[start:upto]))

    while i < n:
        if text.startswith('"""', i):
            j = text.find('"""', i + 3)
            j = n if j < 0 else j + 3
            flush(i)
            out.append((False, text[i:j]))
            i = start = j
        elif text[i] == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            j = min(n, j + 1)
            flush(i)
            out.append((False, text[i:j]))
            i = start = j
        elif text[i] == "'" and i + 1 < n:
            # A char literal, not a prime in a name.
            if i > 0 and (text[i - 1].isalnum() or text[i - 1] == "_"):
                i += 1
                continue
            j = i + 1
            while j < n and text[j] != "'":
                j += 2 if text[j] == "\\" else 1
            j = min(n, j + 1)
            flush(i)
            out.append((False, text[i:j]))
            i = start = j
        elif text.startswith("--", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            flush(i)
            out.append((False, text[i:j]))
            i = start = j
        elif text.startswith("{-", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith("{-", j):
                    depth, j = depth + 1, j + 2
                elif text.startswith("-}", j):
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            flush(i)
            out.append((False, text[i:j]))
            i = start = j
        else:
            i += 1
    flush(n)
    return out


def map_code(text: str, f) -> str:
    return "".join(f(piece) if code else piece for code, piece in segments(text))


def rename_calls(code: str) -> str:
    code = re.sub(r"\bTest\.describe\b", "Test.group", code)
    code = re.sub(r"\bTest\.test\b", "Test.pure", code)
    code = re.sub(r"(?<![.\w])describe\b", "group", code)
    code = re.sub(r"(?<![.\w])test\b(?!\s*[:=])", "pure", code)
    return code


def retype(code: str) -> str:
    # `Test` as a type: not `Test.x`, not already given its fixture.
    code = re.sub(r"\bTest\.Test\b(?!\s*\{\})", "Test.Test {}", code)
    code = re.sub(r"(?<![.\w])Test\b(?![.\w])(?!\s*\{\})", "Test {}", code)
    code = re.sub(r"\b(Array|Maybe|List) (Test(?:\.Test)? \{\})", r"\1 (\2)", code)
    return code


def fix_imports(text: str) -> str:
    def one(m):
        names = [n.strip() for n in m.group(1).split(",")]
        renamed = []
        for name in names:
            name = {"describe": "group", "test": "pure"}.get(name, name)
            if name not in renamed:
                renamed.append(name)
        return "import Test exposing (" + ", ".join(renamed) + ")"

    return re.sub(r"^import Test exposing \(([^)]*)\)", lambda m: m.group(0) if m.group(1).strip() == ".." else one(m), text, flags=re.M)


def convert_module(path: Path, text: str) -> tuple[str, list[str]]:
    problems = []
    # The header ends at the first line at column 0, after the last import,
    # that is not part of an import: an import's continuation is indented.
    head_end = 0
    last = None
    for last in re.finditer(r"^import ", text, re.M):
        pass
    if last:
        rest = re.search(r"^(?!import )\S", text[last.start():], re.M)
        head_end = last.start() + (rest.start() if rest else len(text) - last.start())
    header, body = text[:head_end], text[head_end:]
    header = fix_imports(header)
    body = map_code(body, lambda c: retype(rename_calls(c)))

    sig = re.search(r"^tests : Test \{\}\n", body, re.M)
    if not sig:
        return header + body, [f"{path}: no `tests : Test`; its suites are written by hand"]
    defn = re.search(r"^tests =\n", body, re.M)
    if not defn:
        return header + body, [f"{path}: no `tests =`; its suites are written by hand"]
    nxt = re.search(r"^\S", body[defn.end():], re.M)
    end = defn.end() + (nxt.start() if nxt else len(body[defn.end():]))
    definition = body[defn.end():end]
    trailing = definition[len(definition.rstrip()):]
    definition = definition.rstrip()
    # The last `group "NAME"` at the definition's own indentation level: the
    # body's result, directly or after `in`.
    found = None
    for g in re.finditer(r'^( *)(?:Test\.)?group ("(?:[^"\\]|\\.)*")', definition, re.M):
        found = g
    if not found:
        return header + body, [f"{path}: `tests` does not end in a `describe`; its suites are written by hand"]
    indent, name = found.group(1), found.group(2)
    before = definition[: found.start()]
    if before.strip() and not re.search(r"(^|\n) *in\s*$", before):
        return header + body, [f"{path}: `tests` does not end in a `describe`; its suites are written by hand"]
    rest = definition[found.end():].lstrip(" ")
    rest_lines = rest.split("\n")
    shifted = "\n".join([rest_lines[0]] + [("        " + l if l.strip() else l) for l in rest_lines[1:]])
    pad = indent + "    "
    suite = (
        f"{indent}[ Test.suite\n"
        f"{pad}{{ name = {name}\n"
        + "".join(f"{pad}, {f}\n" for f in NO_FIXTURES)
        + f"{pad}, tests =\n"
        + (f"{pad}    {shifted.lstrip()}\n" if not rest.startswith("\n") else shifted.rstrip() + "\n")
        + f"{pad}}}\n"
        f"{indent}]"
    )
    body = body[: sig.start()] + "suites : Array Test.Suite\n" + body[sig.end(): defn.start()] + "suites =\n" + before + suite + trailing + body[end:]
    header = re.sub(r"^(module [\w.]+ exposing \()([^)]*)\)", lambda m: m.group(1) + re.sub(r"\btests\b", "suites", m.group(2)) + ")", header, flags=re.M)
    if not re.search(r"^import Test\b", header, re.M):
        header = header.rstrip("\n") + "\nimport Test\n"
    return header + body, problems


def convert_main(path: Path, text: str) -> tuple[str, list[str]]:
    m = re.search(r"^main =\n(.*)", text, re.M | re.S)
    if not m:
        return text, [f"{path}: no `main =`"]
    items = re.findall(r"([\w.]+)\.tests\b", m.group(1))
    if not items:
        return text, [f"{path}: `main` names no module's `tests`; written by hand"]
    dropped = re.compile(r"^import (Task|Node|Test|Test\.Runner(\.\w+)*)( |$)")
    imports = [l for l in re.findall(r"^import .*$", text, re.M) if not dropped.match(l)]
    header = text[: text.index("\nimport ")] if "\nimport " in text else ""
    suites = "\n                ++ ".join(f"{i}.suites" for i in items)
    out = (
        header.rstrip("\n")
        + "\n\nimport Node\nimport Task exposing (Task)\nimport Test.Runner.Node\n"
        + "\n".join(imports)
        + "\n\n\nmain : Task Never {}\nmain =\n    Node.getEnvironment\n        |> Task.andThen\n            (\\env ->\n                Test.Runner.Node.run env\n                    ("
        + suites
        + ")\n            )\n"
    )
    return out, []


def main() -> int:
    problems = []
    for name in sys.argv[1:]:
        path = Path(name)
        text = path.read_text()
        if re.search(r"^main\b", text, re.M):
            out, found = convert_main(path, text)
        else:
            out, found = convert_module(path, text)
        problems += found
        path.write_text(out)
    for p in problems:
        print(p, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
