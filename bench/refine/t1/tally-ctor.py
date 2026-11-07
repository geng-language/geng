#!/usr/bin/env python3
"""Counts ctor-measure.tsv, the 86 rows TO1 and TO7 left at measures and
constructors, split by the sub-feature each needs (docs/m4-refine-t1.md TO9):
rows per sub-feature, and rows fully provable after each step of an order.

    bench/refine/t1/tally-ctor.py
"""
import csv, collections, itertools, pathlib

rows = list(csv.DictReader(open(pathlib.Path(__file__).parent / "ctor-measure.tsv"), delimiter="\t"))
BUILT = {"field", "none"}
LATER = {"typearg", "prim", "divmod", "toplevel", "other", "bool", "uninterp"}
needs = [set(r["needs"].split(",")) - BUILT for r in rows]
print(f"{len(rows)} rows")
print("needs includes:", dict(collections.Counter(f for n in needs for f in n).most_common()))
print("only one:", dict(collections.Counter(next(iter(n)) for n in needs if len(n) == 1).most_common()))
print("first:", dict(collections.Counter(r["first"] for r in rows).most_common()))
print("provable already:", sum(1 for n in needs if not n))
print("blocked by a later step:", sum(1 for n in needs if n & LATER))

STEPS = {
    "libmeasure": {"libmeasure"},
    "which+payload": {"which", "payload"},
    "maybefact": {"maybefact"},
    "refpayload": {"refpayload"},
    "measure1": {"measure1"},
    "measurerec": {"measurerec"},
}


def reach(order):
    built, out = set(), []
    for step in order:
        built |= STEPS[step]
        out.append(sum(1 for n in needs if n <= built))
    return out


best = max(itertools.permutations(STEPS), key=lambda o: sum(reach(o)))
for order in [best, ("libmeasure", "which+payload", "maybefact", "refpayload", "measure1", "measurerec")]:
    print(" -> ".join(order), reach(order))
