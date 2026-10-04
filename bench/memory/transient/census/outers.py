#!/usr/bin/env python3
"""outers.py <program> <outers> <total-bytes>: Dict/Set allocation charged to
the first frame outside core's Dict and Set, by function and Geng line."""
import bisect, subprocess, sys, collections, re
prog, path, total = sys.argv[1], sys.argv[2], int(sys.argv[3])
symbols = []
for line in subprocess.run(["nm", "-n", "--defined-only", prog], capture_output=True, text=True).stdout.splitlines():
    p = line.split()
    if len(p) == 3 and p[1] in "tT":
        symbols.append((int(p[0], 16), p[2]))
starts = [a for a, _ in symbols]; where = {n: a for a, n in symbols}
lines = open(path).read().splitlines()
shift = int(lines[0].split()[1], 16) - where["geng_alloc"]
rows = []
for l in lines[1:]:
    at, outer, c, b = l.split()
    o = int(outer, 16) - shift if outer != "(nil)" else 0
    rows.append((o, int(c), int(b), int(at, 16) - shift))
addrs = sorted({r[0] for r in rows if r[0]})
out = subprocess.run(["addr2line", "-e", prog] + [hex(a - 1) for a in addrs], capture_output=True, text=True).stdout.splitlines()
loc = dict(zip(addrs, out))
agg = collections.defaultdict(lambda: [0, 0])
dict_total = 0
inner_kind = collections.defaultdict(int)
def kind(name):
    m = re.search(r'g_core__(Dict|Set)__([A-Za-z]+)', name)
    return (m.group(1) + "." + m.group(2)) if m else name
for a, c, b, at in rows:
    j = bisect.bisect_right(starts, at) - 1
    inner = kind(symbols[j][1])
    inner_kind[inner] += b
    dict_total += b
    i = bisect.bisect_right(starts, a) - 1
    fn = symbols[i][1] if a and i >= 0 else "?"
    ln = loc.get(a, "?").replace("/home/gram/prj/geng-lang/", "").split(" (")[0]
    upd = inner.split(".")[1] in ("balance", "setHelp", "set", "removeHelp", "removeHelpEQGT", "removeHelpPrepEQGT", "removeMin", "moveRedLeft", "moveRedRight", "updateHelp", "update", "insert", "remove", "getMin")
    agg[(fn, ln + ("" if upd else "  [non-update: " + inner + "]"))][0] += b; agg[(fn, ln + ("" if upd else "  [non-update: " + inner + "]"))][1] += c
print("by inner function:", ", ".join(f"{k} {v / dict_total:.1%}" for k, v in sorted(inner_kind.items(), key=lambda x: -x[1])))
print(f"Dict/Set bytes {dict_total:,} = {dict_total / total:.2%} of {total:,}")
for (fn, ln), (b, c) in sorted(agg.items(), key=lambda x: -x[1][0]):
    print(f"{b / total:7.3%} {b / dict_total:7.2%} {b:>12,} {c:>10,}  {ln}  {fn}")
