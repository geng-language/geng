#!/usr/bin/env python3
"""Where code reads an array's element and then needs a fact about it that an
element refinement would give (`docs/m4-refine-wrap.md` §WR28).

A heuristic over source text, as §WR21's count of `Bitwise` calls was; its
rows are read by hand afterwards. A name is an *element* where it is bound

- by `Just n ->` in a `when` whose scrutinee reads an array (`Array.get`,
  `Array.first`, `Array.last`, `Builder.get`, …),
- by `let n = Array.getProven …` (or `unsafeGet`, or `… |> Maybe.withDefault`
  after one of the reads above),
- as the element parameter of a lambda given straight to `Array.foldl`,
  `foldr`, `map`, `indexedMap`, `any`, `all`, `keepIf`, `mapAndKeepJust`,
  `findFirst` or `forEach`,

and its use is counted, within the lines indented under the binding, as

- `index`: the first argument of another array read or write (`Array.get n`,
  `getProven n`, `set n`, `update n`, `Builder.get n`, …),
- `bound`: compared with something before use (`n < …`, `… > n`, `n >= …`),
  the test an element refinement makes unneeded.

    ./census.py [--show index|bound] TREE...
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

READ = r"(?:Array|Builder|Array\.Builder|Array\.Transient)\.(?:get|first|last|getProven|unsafeGet|popFirst|popLast)"
WRITE_OR_READ_AT = r"(?:Array|Builder|Array\.Builder|Array\.Transient)\.(?:get|getProven|unsafeGet|set|update|setProven|updateProven|slice|takeFirst|dropFirst)"
FOLDS = r"Array\.(?:foldl|foldr|map|indexedMap|any|all|keepIf|mapAndKeepJust|findFirst|forEach|mapAndFlatten)"
SKIP = ("node_modules", ".gren", "gren_packages", ".geng", ".harness-work", "dist-newstyle")


def indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def elements(lines: list[str]):
    """(line number, name, how) for each element binding."""
    for i, line in enumerate(lines):
        m = re.search(r"\bJust\s+([a-z][A-Za-z0-9_]*)\s*->", line)
        if m:
            back = "\n".join(lines[max(0, i - 4) : i + 1])
            if re.search(r"\bwhen\b[^\n]*" + READ, back) or re.search(READ + r"[^\n]*\bis\s*$", back, re.M):
                yield i, m.group(1), "when"
        m = re.match(r"\s*([a-z][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if m:
            rhs = m.group(2) + " " + (lines[i + 1] if i + 1 < len(lines) else "")
            if re.search(r"\b(?:Array\.getProven|Array\.unsafeGet|unsafeGet|getProven)\b", rhs) or (
                re.search(READ, rhs) and "Maybe.withDefault" in rhs
            ):
                yield i, m.group(1), "let"
        for m in re.finditer(FOLDS + r"\s*\(\s*\\\s*([a-z_][A-Za-z0-9_]*)\s+([a-z_][A-Za-z0-9_]*)?", line):
            name = m.group(2) if "indexedMap" in m.group(0) and m.group(2) else m.group(1)
            if name != "_":
                yield i, name, "fold"


def uses(lines: list[str], at: int, name: str):
    base = indent(lines[at])
    n = re.escape(name)
    index = re.compile(WRITE_OR_READ_AT + r"\s+\(?\s*" + n + r"\b")
    bound = re.compile(r"\b" + n + r"\s*(?:<|<=|>|>=)\s*[^=]|[^=<>]\s*(?:<|<=|>|>=)\s*" + n + r"\b")
    kinds = set()
    first_use = None
    for j in range(at, min(len(lines), at + 40)):
        line = lines[j]
        if j > at and line.strip() and indent(line) <= base and not line.strip().startswith(("|", ")", "]", "}", ",")):
            break
        text = line if j > at else line.split("->", 1)[-1] if "->" in line else line
        if index.search(text):
            kinds.add("index")
            first_use = first_use or j
        if bound.search(text):
            kinds.add("bound")
            first_use = first_use or j
    return kinds, first_use


def census(tree: Path):
    rows = []
    for f in sorted(tree.rglob("*.geng")):
        if any(part in SKIP for part in f.parts):
            continue
        lines = f.read_text(errors="replace").splitlines()
        for at, name, how in elements(lines):
            kinds, where = uses(lines, at, name)
            rows.append((f, at + 1, name, how, kinds, where))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trees", nargs="+")
    ap.add_argument("--show", choices=["index", "bound"])
    args = ap.parse_args()
    print("| tree | element reads | used as an index | tested against a bound | either |")
    print("|---|---:|---:|---:|---:|")
    for t in args.trees:
        tree = Path(t).expanduser()
        rows = census(tree)
        c = Counter()
        for _, _, _, _, kinds, _ in rows:
            c["all"] += 1
            for k in kinds:
                c[k] += 1
            if kinds:
                c["either"] += 1
        print(f"| {t} | {c['all']} | {c['index']} | {c['bound']} | {c['either']} |")
        if args.show:
            for f, line, name, how, kinds, where in rows:
                if args.show in kinds:
                    print(f"    {f.relative_to(tree)}:{line} {name} ({how}) -> line {where + 1}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
