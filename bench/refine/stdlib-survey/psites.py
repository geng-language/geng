"""puritty's fallback sites for the survey: every `never`, every mark whose
reason is OutOfRange or NoMore, and every 8th NotKnown mark, with context."""
import json, os, csv, random
P = "/home/gram/prj/puritty"
roots = {"app": [f"{P}/app/src", f"{P}/app/linux/src"],
         "github.com/gilramir/puritty-vt": [f"{P}/vt/src"],
         "github.com/gilramir/puritty-ssh": [f"{P}/packages/ssh/src"],
         "github.com/gilramir/puritty-tmux": [f"{P}/packages/tmux/src"],
         "github.com/gilramir/puritty-x11": [f"{P}/packages/x11/src"]}
d = json.load(open("puritty-checks.json"))
rows = []; notknown = 0
for m in d["modules"]:
    pkg = m.get("package") or "app"
    path = next((p for r in roots[pkg] for p in [os.path.join(r, *m["name"].split(".")) + ".geng"] if os.path.exists(p)), "")
    lines = open(path).read().splitlines() if path else []
    for g in m["goals"]:
        if g["kind"] != "fallback": continue
        reason = g["meant"].split(".")[-1] if g["meant"] else ""
        take = g["verdict"] == "never" or reason in ("OutOfRange", "NoMore")
        if reason == "NotKnown":
            notknown += 1; take = notknown % 8 == 0
        if not take: continue
        r = g["row"]
        ctx = " ⏎ ".join(l.strip() for l in lines[max(0, r - 4):r + 2])
        rows.append([pkg, m["name"], g["def"], r, g["col"], g["verdict"], g["meant"], g["about"], g["values"], path, ctx[:600]])
for name, keep in [("p-range.tsv", lambda r: r[5] == "never" or r[6].endswith("OutOfRange")),
                   ("p-more.tsv", lambda r: r[6].endswith("NoMore") or r[6].endswith("NotKnown"))]:
    with open(f"survey/{name}", "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["package", "module", "def", "row", "col", "verdict", "meant", "about", "values", "file", "context"])
        sel = [r for r in rows if keep(r)]
        w.writerows(sel); print(name, len(sel), "missing files:", sum(1 for r in sel if not r[9]))
