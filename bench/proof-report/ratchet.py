#!/usr/bin/env python3
"""The ratchet of the proof report (docs/m4-proof-report.md PR8, Dnene20):
hold a program to its list of reachable fallbacks and open checks, so a change
that adds one is seen. What the command's `--baseline FILE` will do, written
over the probe's report until the command exists.

    bench/proof-report/ratchet.py REPORT BASELINE           compare
    bench/proof-report/ratchet.py REPORT BASELINE --update  record

An entry is the module, the definition and what was asked, without line
numbers, so moving code does not move the list. A definition with two of the
same keeps a count. New entries fail; entries gone are reported and pass, and
`--update` writes the list again with them gone.
"""
import sys
from collections import Counter

from roots import LINE


def entries(report):
    out = Counter()
    for l in open(report):
        m = LINE.match(l.rstrip("\n"))
        if not m:
            continue
        mod, defn, _, _, about, outcome, _ = m.groups()
        if defn.startswith("$") or outcome in ("proved", "inferred"):
            continue  # compiler-written, or nothing to look at
        if "is unreachable" in about:
            what = about.split(" on line")[0] + (" reachable" if outcome == "refuted" else " undecided")
        else:
            what = f"{about}: {outcome}"
        out[f"{mod}\t{defn}\t{what}"] += 1
    return out


def read(path):
    out = Counter()
    try:
        for l in open(path):
            if l.strip() and not l.startswith("#"):
                n, key = l.rstrip("\n").split("\t", 1)
                out[key] = int(n)
    except FileNotFoundError:
        pass
    return out


def main():
    report, baseline = sys.argv[1:3]
    now = entries(report)
    if "--update" in sys.argv[3:]:
        with open(baseline, "w") as f:
            f.write("# count\tmodule\tdefinition\twhat (bench/proof-report/ratchet.py)\n")
            for key in sorted(now):
                f.write(f"{now[key]}\t{key}\n")
        print(f"recorded {sum(now.values())} entries in {baseline}")
        return 0
    was = read(baseline)
    new = now - was
    gone = was - now
    for key, n in sorted(gone.items()):
        print(f"gone  {n}  {key.replace(chr(9), '  ')}")
    for key, n in sorted(new.items()):
        print(f"NEW   {n}  {key.replace(chr(9), '  ')}")
    print(f"{sum(now.values())} entries, {sum(new.values())} new, {sum(gone.values())} gone")
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
