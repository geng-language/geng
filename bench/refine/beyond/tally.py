#!/usr/bin/env python3
"""Counts `docs/m4-refine-next.md` quotes from this directory's TSVs."""

import collections
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNGS = ["T0", "T1", "T2", "T3", "T4", "T5", "type", "none"]


def rows(name):
    with open(HERE / name, newline="") as f:
        return [r for r in csv.DictReader(f, delimiter="\t")]


def line(label, rs, key="rung", order=RUNGS):
    c = collections.Counter(r[key] for r in rs)
    extra = sorted(set(c) - set(order))
    print(f"{label:<34} {len(rs):>4}  " + "  ".join(f"{k} {c[k]}" for k in order + extra if c[k]))


files = {
    "census re-judged: core, libraries, format": "retier-core-libraries-format.tsv",
    "census re-judged: compiler, backends": "retier-compiler-backends.tsv",
    "visiterm": "visiterm.tsv",
    "properties: core, os": "properties-core-os.tsv",
}
every = []
for label, name in files.items():
    rs = rows(name)
    bad = [r for r in rs if len(r) != 9 or None in r.values()]
    if bad:
        sys.exit(f"{name}: {len(bad)} malformed rows")
    every += [dict(r, source=label) for r in rs]
    line(label, rs)

print("\nnot real, by rung (the branches and properties at stake):")
stake = [r for r in every if r["class"] != "real"]
line("all four", stake)
census = [r for r in stake if r["source"].startswith("census")]
line("census rows", census)
for cls in ["size", "membership", "pairing", "structural", "property"]:
    line(f"  {cls}", [r for r in stake if r["class"] == cls])
print("\ninferable, among rows not real:")
line("all four", stake, "inferable", ["yes", "no", "n/a"])
print("\nownership, among rows not real:")
line("all four", stake, "ownership", ["yes", "no"])
print("\nreachable:")
line("all four", every, "reachable", ["yes", "unsure", "no"])
cum = 0
print("\ncumulative share of the not-real rows reached by each rung:")
c = collections.Counter(r["rung"] for r in stake)
for k in ["T0", "T1", "T2", "T3", "T4", "T5"]:
    cum += c[k]
    print(f"  up to {k}: {cum} of {len(stake)} ({100 * cum / len(stake):.0f}%)")
print(f"  type: {c['type']}, none: {c['none']}")
