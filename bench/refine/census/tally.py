#!/usr/bin/env python3
"""Tally the refinement census (docs/m4-refine.md §RF7) from the slices' TSVs.

Each TSV is one slice of the code, written to BRIEF.md's columns. Run from
anywhere: python3 bench/refine/census/tally.py
"""
import collections
import csv
import pathlib

here = pathlib.Path(__file__).parent
rows = []
for path in sorted(here.glob("*.tsv")):
    with path.open() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            row = {k: (v or "").strip() for k, v in row.items()}
            row["slice"] = path.stem
            rows.append(row)


def count(items, key):
    return collections.Counter(key(r) for r in items).most_common()


print(f"rows: {len(rows)}")
for col in ["class", "rt1", "branch", "wrap", "restructure", "reachable"]:
    print(f"{col}: {count(rows, lambda r: r[col])}")
impossible = [r for r in rows if r["class"] != "real"]
print(f"\nimpossible (class not real): {len(impossible)}")
print(f"  by class and rt1: {sorted(count(impossible, lambda r: (r['class'], r['rt1'])))}")
print(f"  by branch: {count(impossible, lambda r: r['branch'])}")
print(f"  by slice and rt1: {sorted(count(impossible, lambda r: (r['slice'], r['rt1'])))}")
print(f"  rt1 no but restructure yes: {sum(1 for r in impossible if r['rt1'] == 'no' and r['restructure'] == 'yes')}")
