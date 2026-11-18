#!/usr/bin/env python3
"""Where code takes a `Maybe`'s payload and then needs a fact about it that a
payload refinement would give (`docs/m4-refine-wrap.md` §WR33).

A heuristic over source text, as §WR28's element census is; its rows are read
by hand afterwards. A name is a *payload* where it is bound by `Just n ->` in a
`when` whose scrutinee is not an array read (those are §WR28's elements), and
its use is counted, within the lines indented under the binding, as

- `index`: the first argument of an array read or write,
- `bound`: compared with something before use (`n < …`, `… >= n`).

It also counts the signatures whose result is a `Maybe` of a number (`Maybe
Int`, `Maybe UInt32`, …), the places a payload refinement would be written,
and `Maybe.withDefault d` after a call, whose default is the case a payload
refinement cannot remove but whose payload it can bound.

    ./census.py [--show index|bound|sig] TREE...
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "elements"))
from census import READ, SKIP, indent, uses  # noqa: E402

NUMBER = r"(?:Int|UInt8|UInt16|UInt32|Int8|Int16|Int32|Int64|Float|Char)"
SIG = re.compile(r"^([a-z][A-Za-z0-9_]*)\s*:.*->\s*Maybe\s+" + NUMBER + r"\s*$")
SIG_NO_ARGS = re.compile(r"^([a-z][A-Za-z0-9_]*)\s*:\s*Maybe\s+" + NUMBER + r"\s*$")


def payloads(lines: list[str]):
    for i, line in enumerate(lines):
        m = re.search(r"\bJust\s+([a-z][A-Za-z0-9_]*)\s*->", line)
        if not m:
            continue
        back = "\n".join(lines[max(0, i - 4) : i + 1])
        if re.search(r"\bwhen\b[^\n]*" + READ, back) or re.search(READ + r"[^\n]*\bis\s*$", back, re.M):
            continue
        scrut = re.findall(r"\bwhen\s+(.*?)\s+is\s*$", back, re.M)
        yield i, m.group(1), (scrut[-1] if scrut else "?")


def census(tree: Path):
    rows, sigs = [], []
    for f in sorted(tree.rglob("*.geng")):
        if any(part in SKIP for part in f.parts):
            continue
        lines = f.read_text(errors="replace").splitlines()
        for at, name, scrut in payloads(lines):
            kinds, where = uses(lines, at, name)
            rows.append((f, at + 1, name, scrut, kinds, where))
        for i, line in enumerate(lines):
            if SIG.match(line) or SIG_NO_ARGS.match(line):
                sigs.append((f, i + 1, line.strip()))
    return rows, sigs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trees", nargs="+")
    ap.add_argument("--show", choices=["index", "bound", "sig"])
    args = ap.parse_args()
    print("| tree | payload reads | used as an index | tested against a bound | either | `-> Maybe <number>` signatures |")
    print("|---|---:|---:|---:|---:|---:|")
    for t in args.trees:
        tree = Path(t).expanduser()
        rows, sigs = census(tree)
        c = Counter()
        for _, _, _, _, kinds, _ in rows:
            c["all"] += 1
            for k in kinds:
                c[k] += 1
            if kinds:
                c["either"] += 1
        print(f"| {t} | {c['all']} | {c['index']} | {c['bound']} | {c['either']} | {len(sigs)} |")
        if args.show == "sig":
            for f, line, text in sigs:
                print(f"    {f.relative_to(tree)}:{line} {text}", file=sys.stderr)
        elif args.show:
            for f, line, name, scrut, kinds, where in rows:
                if args.show in kinds:
                    print(f"    {f.relative_to(tree)}:{line} {name} <- {scrut} -> line {where + 1}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
