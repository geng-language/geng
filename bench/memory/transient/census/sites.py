#!/usr/bin/env python3
"""sites.py <program> <sites> : bytes by function and by Geng line, from
mem2.c's sites file (array helper allocations already charged to their
caller). Writes <sites>.byfn and <sites>.byline (TSV: bytes, count, share, name)."""
import bisect, subprocess, sys, collections
prog, sites = sys.argv[1], sys.argv[2]
symbols = []
for line in subprocess.run(["nm", "-n", "--defined-only", prog], capture_output=True, text=True).stdout.splitlines():
    p = line.split()
    if len(p) == 3 and p[1] in "tT":
        symbols.append((int(p[0], 16), p[2]))
starts = [a for a, _ in symbols]
where = {n: a for a, n in symbols}
lines = open(sites).read().splitlines()
shift = int(lines[0].split()[1], 16) - where["geng_alloc"]
rows = []
for l in lines[1:]:
    at, c, b = l.split()
    rows.append((int(at, 16) - shift, int(c), int(b)))
addrs = sorted({a for a, _, _ in rows})
out = subprocess.run(["addr2line", "-e", prog] + [hex(a - 1) for a in addrs], capture_output=True, text=True).stdout.splitlines()
loc = dict(zip(addrs, out))
byfn = collections.defaultdict(lambda: [0, 0]); byline = collections.defaultdict(lambda: [0, 0]); bysite = collections.defaultdict(lambda: [0, 0])
total = sum(b for _, _, b in rows)
for a, c, b in rows:
    i = bisect.bisect_right(starts, a) - 1
    fn = symbols[i][1] if i >= 0 else "?"
    ln = loc[a].replace("/home/gram/prj/geng-lang/", "")
    for d, k in ((byfn, fn), (byline, ln), (bysite, fn + "\t" + ln)):
        d[k][0] += b; d[k][1] += c
for d, suffix in ((byfn, ".byfn"), (byline, ".byline"), (bysite, ".bysite")):
    with open(sites + suffix, "w") as f:
        for k, (b, c) in sorted(d.items(), key=lambda x: -x[1][0]):
            f.write(f"{b}\t{c}\t{b / total:.4%}\t{k}\n")
print(f"total {total:,} bytes over {sum(c for _, c, _ in rows):,} allocations")
