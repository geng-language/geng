import json, sys, re, collections
p = json.load(open(sys.argv[1]))
nodes = {n["id"]: n for n in p["nodes"]}
parent = {}
for n in p["nodes"]:
    for c in n.get("children", []): parent[c] = n["id"]
dt = collections.Counter()
for s, d in zip(p["samples"], p["timeDeltas"]): dt[s] += d
total = sum(dt.values()) / 1e6
def name(n):
    f = n["callFrame"]["functionName"] or "(anon)"
    return f
def modof(fn):
    m = re.match(r"\$[a-z_]+\$[a-z_]+(?:\$[a-z_]+)?\$((?:[A-Z]\w*\$)+)", fn)
    return m.group(1).rstrip("$").replace("$", ".") if m else fn
selfmod = collections.Counter()
for i, t in dt.items(): selfmod[modof(name(nodes[i]))] += t / 1e6
print(f"total {total:.3f}s")
for k, v in selfmod.most_common(25): print(f"{v:7.3f} {k}")
# inclusive: time of samples with an ancestor matching pattern
def incl(pat):
    t = 0
    for i, d in dt.items():
        j = i
        while j is not None:
            if re.search(pat, name(nodes[j])): t += d; break
            j = parent.get(j)
    return t / 1e6
print()
for pat in sys.argv[2:]: print(f"{incl(pat):7.3f} incl {pat}")
