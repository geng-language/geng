#!/usr/bin/env python3
"""The retention oracle's reports, summed (m3-remset.md §RS16).

    summarize.py DIR [--top N]

DIR holds the oracle-PID.txt files a run with GENG_ORACLE=DIR wrote, one per
program run. Prints the faults first (any `under`, `freed`, `filler-ptr`,
`bad-young` or `disagree`, with the examples), then what Boehm kept that the
precise trace did not reach: in all, by kind, and the programs that kept the
most at one collection.
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

FAULTS = ["under", "freed", "filler-ptr", "bad-young", "disagree"]
KINDS = ["lists", "slots", "remembered", "copied", "dead-young", "young-word", "forwarded", "old-word", "old-slack", "derived", "unknown", "below-stack", "unrooted"]


def program(exe: str) -> str:
    # .harness-work/run/<target>/<kind>/<case>/... or a path with the case in it
    if re.fullmatch(r"(accept|reject)/[^/ ]+", exe):
        return exe
    m = re.search(r"/(accept|reject)/([^/]+)/", exe)
    return f"{m.group(1)}/{m.group(2)}" if m else exe


def parse(line: str) -> dict:
    t = line.split()
    out = {"gc": int(t[1]), "minor": int(t[3]), "young": int(t[5]), "marked": int(t[7]), "marked_bytes": int(t[8]),
           "reached": int(t[10]), "retained": int(t[12]), "retained_bytes": int(t[13]),
           "under": int(t[15]), "freed": int(t[18]), "filler-ptr": int(t[20]), "bad-young": int(t[22]),
           "unknown": int(t[24]), "unknown_bytes": int(t[25]), "disagree": int(t[27]), "by": {}}
    i = 28
    while i + 1 < len(t):
        objs, nbytes, words = (int(x) for x in t[i + 1].split("/"))
        out["by"][t[i]] = (objs, nbytes, words)
        i += 2
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--top", type=int, default=15)
    a = ap.parse_args()
    runs = 0
    programs = 0
    unfinished = []
    faults = defaultdict(list)
    worst = []  # (retained bytes, marked bytes, program, kinds)
    by_bytes = defaultdict(int)
    by_max = defaultdict(int)
    total_marked = total_retained = 0
    for f in sorted(Path(a.dir).glob("oracle-*.txt")):
        lines = f.read_text(errors="replace").splitlines()
        if not lines:
            continue
        programs += 1
        name = program(lines[0][4:])
        if not lines[-1].startswith("end "):
            unfinished.append(name)
        best = None
        last = None
        for line in lines[1:]:
            if line.startswith("gc "):
                r = parse(line)
                runs += 1
                last = r
                total_marked += r["marked_bytes"]
                total_retained += r["retained_bytes"]
                for k, (o, b, w) in r["by"].items():
                    by_bytes[k] += b
                    by_max[k] = max(by_max[k], b)
                if best is None or r["retained_bytes"] > best["retained_bytes"]:
                    best = r
                for k in FAULTS:
                    if r[k]:
                        faults[k].append((name, r["gc"], r[k]))
            elif line.startswith("  ") and last is not None:
                faults["example"].append((name, last["gc"], line.strip()))
        if best is not None:
            worst.append((best["retained_bytes"], best["marked_bytes"], name, best["by"]))

    print(f"{programs} programs, {runs} full collections checked; {len(unfinished)} reports without an end line")
    for k in FAULTS:
        rows = faults.get(k, [])
        print(f"{k}: {len(rows)} collections" + ("" if not rows else f", in {len({r[0] for r in rows})} programs"))
        for name, gc, n in rows[:10]:
            print(f"    {name} gc {gc}: {n}")
    for name, gc, text in faults.get("example", [])[:20]:
        print(f"    {name} gc {gc}: {text}")
    share = 100.0 * total_retained / total_marked if total_marked else 0.0
    print(f"\nretained, summed over every collection: {total_retained:,} of {total_marked:,} marked bytes ({share:.2f}%)")
    print("by kind: summed bytes, most at one collection")
    for k in KINDS:
        if by_bytes[k] or by_max[k]:
            print(f"    {k:<11} {by_bytes[k]:>16,} {by_max[k]:>14,}")
    print(f"\nthe {a.top} programs that kept the most at one collection")
    for kept, marked, name, by in sorted(worst, reverse=True)[: a.top]:
        kinds = ", ".join(f"{k} {b:,}" for k, (o, b, w) in sorted(by.items(), key=lambda x: -x[1][1]) if b)
        print(f"    {kept:>12,} of {marked:>12,}  {name}: {kinds}")
    if unfinished:
        print("\nwithout an end line (crashed, or exited without atexit):")
        for n in unfinished[:20]:
            print(f"    {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
