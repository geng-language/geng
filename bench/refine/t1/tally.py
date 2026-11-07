#!/usr/bin/env python3
"""Counts features.tsv, the 182 T1 rows of bench/refine/beyond tagged by the
features each needs (docs/m4-refine-t1.md TO1): rows per feature, and rows
fully provable after each step of an order.

    bench/refine/t1/tally.py
"""
import csv, collections, itertools, pathlib

rows = list(csv.DictReader(open(pathlib.Path(__file__).parent / "features.tsv"), delimiter="\t"))
needs = [set(r["needs"].split(",")) for r in rows]
print(f"{len(rows)} rows")
print("needs includes:", dict(collections.Counter(f for n in needs for f in n).most_common()))
print("only one:", dict(collections.Counter(next(iter(n)) for n in needs if len(n) == 1).most_common()))

STEPS = {
    "field": {"field"},
    "measure+ctor": {"measure", "ctor"},
    "typearg": {"typearg"},
    "prim+divmod+toplevel": {"prim", "divmod", "toplevel"},
}


def reach(order):
    built, out = set(), []
    for step in order:
        built |= STEPS[step]
        out.append(sum(1 for n in needs if n <= built))
    return out


best = max(itertools.permutations(STEPS), key=lambda o: sum(reach(o)))
for order in [best, ("prim+divmod+toplevel", "field", "measure+ctor", "typearg")]:
    print(" -> ".join(order), reach(order))
print("never by these four (need other):", sum(1 for n in needs if "other" in n))
