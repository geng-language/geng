"""Steps of instructions above the empty baseline, per series and target, from a `scaling.py measure` TSV (docs/m3-cost.md §CO4).

    python3 bench/cost/steps.py bench/cost/results/2026-10-16-core-loops.tsv
"""
import csv, sys
from collections import defaultdict
rows = [r for r in csv.DictReader((l for l in open(sys.argv[1]) if not l.startswith("#")), delimiter="\t")]
base = {r["target"]: float(r["instructions"]) for r in rows if r["probe"] == "_empty" and r["instructions"]}
pts = defaultdict(dict)
for r in rows:
    if r["probe"] == "_empty" or r["state"] != "ok" or not r["instructions"]:
        continue
    pts[(r["series"], r["target"])][int(r["size"])] = (float(r["instructions"]) - base[r["target"]], float(r["seconds"]))
for (series, target), by in sorted(pts.items()):
    sizes = sorted(by)
    steps = []
    for a, b in zip(sizes, sizes[1:]):
        if by[a][0] > 0.01 * base[target] and by[a][0] > 0:
            steps.append(f"{by[b][0]/by[a][0]:.1f}")
        else:
            steps.append("~")
    print(f"{series:28} {target:7} {sizes[0]:>8}-{sizes[-1]:<8} steps {' '.join(steps):40} last {by[sizes[-1]][1]:.2f}s")
