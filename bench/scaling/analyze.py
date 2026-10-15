#!/usr/bin/env python3
"""The survey's tables (docs/m3-scaling.md §SG3): each metric's spread across
repetitions, and how a bound on the ratio between n and 4n would judge every
series, by the size it starts at.

    ./analyze.py native.tsv node.tsv beam.tsv
"""

import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import survey  # noqa: E402

METRICS = ("seconds", "instructions", "allocated")
# The bound a gate would hold a step to: 4n's work over n's, above the empty run.
BOUND = {"1": 6.0, "nlogn": 7.0, "2": 24.0}
# Canaries whose series are meant to break the bound.
QUADRATIC = {("canary/set-union", "ORDER=acc-first")}


def load(paths):
    groups = defaultdict(list)
    for path in paths:
        for r in survey.read(Path(path)):
            if r["state"] == "ok":
                groups[(r["probe"], r["series"], r["target"], int(r["size"]))].append(r)
    return groups


def main() -> int:
    groups = load(sys.argv[1:])
    expect = {p.id: p.expect for p in survey.sweep.load_probes()}
    empty = {}
    for (probe, _, target, _), rs in groups.items():
        if probe == "_empty":
            empty[target] = {m: min(float(r[m]) for r in rs if r[m]) if any(r[m] for r in rs) else 0.0 for m in METRICS}
    print("empty run:", {t: {m: f"{v:.4g}" for m, v in e.items()} for t, e in empty.items()})

    # Spread: (max - min) / min across a point's repetitions, for points whose
    # work above the empty run is at least a tenth of the empty run's, or 30 ms.
    print("\n## spread across repetitions (median / 90th / max), points above the floor")
    spreads = defaultdict(list)
    for (probe, series, target, size), rs in groups.items():
        if probe == "_empty" or len(rs) < 2:
            continue
        for m in METRICS:
            vals = [float(r[m]) for r in rs if r[m]]
            if len(vals) < 2 or min(vals) <= 0:
                continue
            base = empty.get(target, {}).get(m, 0.0)
            floor = 0.03 if m == "seconds" else base * 0.1
            if min(vals) - base < floor:
                continue
            spreads[(target, m)].append((max(vals) - min(vals)) / min(vals))
    for key in sorted(spreads):
        v = sorted(spreads[key])
        print(f"   {key[0]:<7} {key[1]:<13} n={len(v):5}  {statistics.median(v) * 100:6.2f}%  {v[int(len(v) * 0.9)] * 100:6.2f}%  {v[-1] * 100:7.2f}%")

    # Ratios: each step n -> 4n in a series, by the smaller size.
    series = defaultdict(dict)
    for (probe, sname, target, size), rs in groups.items():
        if probe != "_empty":
            series[(probe, sname, target)][size] = rs
    steps = []  # (target, metric, probe, series, n, ratio, expect)
    for (probe, sname, target), by_size in series.items():
        sizes = sorted(by_size)
        for a, b in zip(sizes, sizes[1:]):
            for m in METRICS:
                va = [float(r[m]) for r in by_size[a] if r[m]]
                vb = [float(r[m]) for r in by_size[b] if r[m]]
                if not va or not vb:
                    continue
                base = empty.get(target, {}).get(m, 0.0)
                if 2 in by_size:
                    # A compile series: its size-2 build is the baseline.
                    if a == 2:
                        continue
                    vs = [float(r[m]) for r in by_size[2] if r[m]]
                    base = min(vs) if vs else base
                lo, hi = min(va) - base, min(vb) - base
                if lo <= 0:
                    ratio = float("inf") if hi > 0 else 1.0
                else:
                    ratio = hi / lo
                # A step of more than 4x between sizes (array-forked's 2x) is scaled to one of 4x.
                factor = b / a
                if factor != 4:
                    import math

                    ratio = ratio ** (math.log(4) / math.log(factor)) if ratio > 0 and ratio != float("inf") else ratio
                steps.append((target, m, probe, sname, a, ratio, expect.get(probe, "1")))

    print("\n## steps past the bound (1: 6, nlogn: 7, 2: 24), by the smaller size; quadratic canaries apart")
    floors = [1000, 4000, 16000, 64000, 256000]
    for target in ("native", "node", "beam"):
        for m in METRICS:
            cells = []
            for floor in floors:
                mine = [s for s in steps if s[0] == target and s[1] == m and s[4] >= floor and (s[2], s[3]) not in QUADRATIC]
                bad = [s for s in mine if s[5] > BOUND[s[6]]]
                cells.append(f"≥{floor // 1000}k {len(bad):3}/{len(mine):4}")
            caught = [s for s in steps if s[0] == target and s[1] == m and (s[2], s[3]) in QUADRATIC and s[5] > BOUND["1"]]
            total = [s for s in steps if s[0] == target and s[1] == m and (s[2], s[3]) in QUADRATIC]
            print(f"   {target:<7} {m:<13} " + "  ".join(cells) + f"   canary {len(caught)}/{len(total)}")

    print("\n## every step past the bound from 16k, instructions and allocated")
    for s in sorted(steps):
        if s[1] != "seconds" and s[4] >= 16000 and s[5] > BOUND[s[6]] and (s[2], s[3]) not in QUADRATIC:
            print(f"   {s[0]:<7} {s[1]:<13} {s[2]:<28} {s[3][:34]:<34} {s[4]:>9} {s[5]:8.2f}  expect {s[6]}")

    print("\n## series with two steps in a row past the bound (the sweep's rule), from each floor")
    by_series = defaultdict(list)
    for st in steps:
        by_series[(st[0], st[1], st[2], st[3])].append(st)
    for target in ("native", "node", "beam"):
        for m in METRICS:
            cells = []
            for floor in floors:
                flagged, canary = [], 0
                for key, sts in by_series.items():
                    if key[0] != target or key[1] != m:
                        continue
                    sts = sorted(x for x in sts if x[4] >= floor)
                    two = any(a[5] > BOUND[a[6]] and b[5] > BOUND[b[6]] for a, b in zip(sts, sts[1:]))
                    if (key[2], key[3]) in QUADRATIC:
                        canary += two
                    elif two:
                        flagged.append(key)
                cells.append(f"≥{floor // 1000}k {len(flagged):3}")
            print(f"   {target:<7} {m:<13} " + "  ".join(cells) + f"   canary {canary}")
            if m != "seconds":
                for key in sorted(set(k for k, sts in by_series.items() if k[0] == target and k[1] == m and (k[2], k[3]) not in QUADRATIC and any(a[5] > BOUND[a[6]] and b[5] > BOUND[b[6]] for a, b in zip(sorted(x for x in sts if x[4] >= 4000), sorted(x for x in sts if x[4] >= 4000)[1:])))):
                    print(f"      {key[2]} {key[3]}")

    print("\n## the largest ratio a linear series' step reaches, by metric and floor (instructions, allocated)")
    for target in ("native", "node", "beam"):
        for m in ("instructions", "allocated"):
            row = []
            for floor in floors:
                v = [s[5] for s in steps if s[0] == target and s[1] == m and s[4] >= floor and s[6] == "1" and (s[2], s[3]) not in QUADRATIC and s[5] != float("inf")]
                row.append(f"≥{floor // 1000}k {max(v) if v else float('nan'):6.2f}")
            print(f"   {target:<7} {m:<13} " + "  ".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
