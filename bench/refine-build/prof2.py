import json, sys, re, collections
p = json.load(open(sys.argv[1])); root_pat = sys.argv[2]
nodes = {n["id"]: n for n in p["nodes"]}
parent = {c: n["id"] for n in p["nodes"] for c in n.get("children", [])}
dt = collections.Counter()
for s, d in zip(p["samples"], p["timeDeltas"]): dt[s] += d
name = lambda i: nodes[i]["callFrame"]["functionName"] or "(anon)"
# for samples under root, attribute to the deepest named Geng function among ancestors whose names match "Refine|Check"
incl = collections.Counter()
for i, d in dt.items():
    chain = []; j = i
    while j is not None: chain.append(name(j)); j = parent.get(j)
    if not any(re.search(root_pat, n) for n in chain): continue
    seen = set()
    for n in chain:
        if n in seen: continue
        seen.add(n); incl[n] += d
for k, v in incl.most_common(40):
    print(f"{v/1e6:7.3f} {re.sub(r'^.*?\$\$', '', k)}")
