#!/usr/bin/env python3
"""arraysites.py <program> <arrays> [N]: array bytes (mem2.c's GENG_Q1_ARRAYS,
charged to the frame above geng.c's helpers) by the Geng line that made them:
the first frame of addr2line's inline chain in a .geng file outside core (the core line it went through after "via"), since the
primitive that allocates is inlined from geng_prim.h. For m3-array.md."""
import bisect, subprocess, sys, collections
prog, path = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 40
symbols = []
for line in subprocess.run(["nm", "-n", "--defined-only", prog], capture_output=True, text=True).stdout.splitlines():
    p = line.split()
    if len(p) == 3 and p[1] in "tT":
        symbols.append((int(p[0], 16), p[2]))
starts = [a for a, _ in symbols]
where = {nm: a for a, nm in symbols}
lines = open(path).read().splitlines()
shift = int(lines[0].split()[1], 16) - where["geng_alloc"]
rows = [(int(a, 16) - shift, int(c), int(b)) for a, c, b in (l.split() for l in lines[1:])]
total = sum(b for _, _, b in rows)
geng_line = {}
for a in sorted({a for a, _, _ in rows}):
    out = subprocess.run(["addr2line", "-i", "-f", "-e", prog, hex(a - 1)], capture_output=True, text=True).stdout.splitlines()
    frames = [out[i + 1] for i in range(0, len(out) - 1, 2)]
    g = [f for f in frames if ".geng:" in f]
    outside = [f for f in g if "gren-lang/core/" not in f]
    pick = outside[0] if outside else g[0] if g else frames[-1] if frames else "?"
    inner = [f for f in g if "gren-lang/core/" in f]
    tag = (" via " + inner[0].rsplit("/", 1)[-1].split(" (")[0]) if inner and outside else ""
    geng_line[a] = pick.replace("/home/gram/prj/geng-lang/", "").split(" (")[0] + tag
agg = collections.defaultdict(lambda: [0, 0, set()])
for a, c, b in rows:
    i = bisect.bisect_right(starts, a) - 1
    k = geng_line[a]
    agg[k][0] += b; agg[k][1] += c; agg[k][2].add(symbols[i][1] if i >= 0 else "?")
print(f"total {total / 1e6:,.1f} MB over {sum(c for _, c, _ in rows):,} allocations")
for k, (b, c, fns) in sorted(agg.items(), key=lambda x: -x[1][0])[:n]:
    print(f"{b / 1e6:8.1f} MB {b / total:6.1%} {c:>9,} {b / c:>8.0f} B/each  {k}  [{', '.join(sorted(f.split('__', 1)[-1] for f in fns))[:110]}]")
