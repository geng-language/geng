#!/usr/bin/env python3
"""A mock of the proof report for one module (docs/m4-proof-report.md PR5),
made from a checker report written with `probe.patch` applied and
`GENG_PROOF_PROBE`, `GENG_REFINE_EVERY_MODULE` and `GENG_REFINE_REPORT` set,
and the module's source. Each top-level definition is one row: its lines,
what the checker proved in it, and each fallback branch, unreachable or with
the values that reach it.

    bench/proof-report/mock.py REPORT SOURCE MODULE
"""
import re
import sys
from collections import defaultdict

LINE = re.compile(r"(\S+?)\.([a-z]\w*) (\d+):(\d+) (.*?): (proved|refuted|undecided|not checked|inferred)(.*)")


def definitions(source):
    """Each top-level definition's name and its first and last line."""
    text = open(source).read().splitlines()
    starts = [(i + 1, m.group(1)) for i, l in enumerate(text) if (m := re.match(r"^([a-z]\w*) :", l))]
    out = []
    for k, (row, name) in enumerate(starts):
        end = starts[k + 1][0] - 1 if k + 1 < len(starts) else len(text)
        while end > row and (text[end - 1].strip() == "" or text[end - 1].startswith(("{-", "-}", "--")) or not text[end - 1].startswith((" ", name))):
            end -= 1
        out.append((name, row, end))
    return out


def main():
    report, source, module = sys.argv[1:4]
    goals = defaultdict(list)
    for l in open(report):
        m = LINE.match(l.strip())
        if m and m.group(1) == module:
            goals[m.group(2)].append(m.groups())
    defs = definitions(source)
    total = sum(e - s + 1 for _, s, e in defs)
    print(f"{module}: {len(defs)} definitions, {total} lines\n")
    tallies = defaultdict(int)
    for name, s, e in defs:
        rows = goals.get(name, [])
        proved = [g for g in rows if g[5] == "proved" and "is unreachable" not in g[4]]
        dead = [g for g in rows if g[5] == "proved" and "is unreachable" in g[4]]
        live = [g for g in rows if g[5] != "proved" and "is unreachable" in g[4]]
        open_ = [g for g in rows if g[5] in ("refuted", "undecided") and "is unreachable" not in g[4]]
        if open_:
            mark = "OPEN"
        elif live:
            mark = "FALLBACK"
        elif proved or dead:
            mark = "PROVEN"
        else:
            mark = "TYPED"
        tallies[mark] += e - s + 1
        print(f"  {mark:9} {name:28} {s:5}-{e:<5} {len(proved)} proved")
        for g in dead:
            print(f"            line {g[2]}: {g[4].split(' on line')[0]} never runs (proved)")
        for g in live:
            how = g[6].strip(", ").replace("with ", "when ") if g[5] == "refuted" else "(undecided)"
            print(f"            line {g[2]}: {g[4].split(' on line')[0]} runs {how}")
        for g in open_:
            print(f"            line {g[2]}: {g[4]}: {g[5]}{g[6]}")
    print()
    for mark in ("PROVEN", "TYPED", "FALLBACK", "OPEN"):
        print(f"  {mark:9} {tallies[mark]:5} lines  {100 * tallies[mark] / total:5.1f}%")


if __name__ == "__main__":
    main()
