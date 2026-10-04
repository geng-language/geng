#!/usr/bin/env python3
"""chain.py <program> <arrays-sites> : array bytes by (prim inlined, Geng line,
function), from addr2line -f -i's inline chain."""
import bisect, subprocess, sys, collections
prog, path = sys.argv[1], sys.argv[2]
symbols = []
for line in subprocess.run(["nm", "-n", "--defined-only", prog], capture_output=True, text=True).stdout.splitlines():
    p = line.split()
    if len(p) == 3 and p[1] in "tT": symbols.append((int(p[0], 16), p[2]))
starts = [a for a, _ in symbols]; where = {n: a for a, n in symbols}
lines = open(path).read().splitlines()
shift = int(lines[0].split()[1], 16) - where["geng_alloc"]
rows = [(int(a, 16) - shift, int(c), int(b)) for a, c, b in (l.split() for l in lines[1:])]
total = sum(r[2] for r in rows)
agg = collections.defaultdict(lambda: [0, 0])
for a, c, b in rows:
    out = subprocess.run(["addr2line", "-f", "-i", "-e", prog, hex(a - 1)], capture_output=True, text=True).stdout.splitlines()
    pairs = list(zip(out[0::2], out[1::2]))
    prim = next((f for f, _ in pairs if f.startswith("geng_prim_") or f.startswith("geng_transient")), "-")
    geng = next((l for f, l in pairs if ".geng:" in l), "?").replace("/home/gram/prj/geng-lang/", "").split(" (")[0]
    i = bisect.bisect_right(starts, a) - 1
    agg[(prim, geng, symbols[i][1])][0] += b; agg[(prim, geng, symbols[i][1])][1] += c
byprim = collections.defaultdict(int)
for (prim, _, _), (b, _) in agg.items(): byprim[prim] += b
print("by prim:", ", ".join(f"{k} {v / total:.1%}" for k, v in sorted(byprim.items(), key=lambda x: -x[1])))
for (prim, geng, fn), (b, c) in sorted(agg.items(), key=lambda x: -x[1][0])[:60]:
    print(f"{b / total:7.2%} {b:>12,} {c:>9,}  {prim:28} {geng:70} {fn}")
