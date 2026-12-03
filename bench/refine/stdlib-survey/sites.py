"""Unique fallback sites (verdict reach or never) from checks JSON reports,
with the source around each, as one TSV row per site."""
import json, sys, os, csv
out = sys.argv[1]
specs = sys.argv[2:]   # report.json=pkgname:srcdir,app:srcdir,...
rows = {}
for spec in specs:
    report, roots = spec.split("=", 1)
    rootmap = dict(r.split(":", 1) for r in roots.split(","))
    d = json.load(open(report))
    for m in d["modules"]:
        pkg = m.get("package") or "app"
        root = rootmap.get(pkg)
        path = os.path.join(root, *m["name"].split(".")) + ".geng" if root else None
        lines = open(path).read().splitlines() if path and os.path.exists(path) else []
        for g in m["goals"]:
            if g["kind"] != "fallback" or g["verdict"] not in ("reach", "never"):
                continue
            key = (pkg, m["name"], g["row"], g["col"])
            if key in rows:
                continue
            r = g["row"]
            ctx = " ⏎ ".join(l.strip() for l in lines[max(0, r - 4):r + 2]) if lines else ""
            rows[key] = [pkg, m["name"], g["def"], r, g["col"], g["verdict"], g.get("meant", ""), g["about"], g["values"], path or "", ctx[:600]]
with open(out, "w", newline="") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["package", "module", "def", "row", "col", "verdict", "meant", "about", "values", "file", "context"])
    for k in sorted(rows):
        w.writerow(rows[k])
print(len(rows), "sites")
