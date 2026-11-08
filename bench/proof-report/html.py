#!/usr/bin/env python3
"""The HTML report of what the checker showed of puritty (docs/m4-proof-report.md
PR7): the probe's report joined with the program's sources, written as one
page with its data inline.

    bench/proof-report/html.py REPORT TEMPLATE OUT
"""
import json
import re
import sys
from collections import defaultdict

from roots import H, LINE, roots

INDEX_READS = {"Array.get", "Array.first", "Array.last", "Array.popFirst", "Array.popLast", "Builder.get", "Bytes.get", "String.popFirst", "String.popLast"}


def module_file(mod, R):
    rel = mod.replace(".", "/") + ".geng"
    order = ["puritty app", "puritty vt", "puritty x11", "core"] + [k for k in R if k.startswith("geng-language/")] + [k for k in R if k.startswith("gilramir/")]
    for k in order:
        if "examples" in k or k in ("gilramir/gren-coverage-node", "gilramir/gren-format", "gilramir/gren-toml/toml-test", "gilramir/gren-argparse/node"):
            continue
        if (R[k] / rel).exists():
            return k, R[k] / rel
    return None, None


def program_modules(R):
    """Every module puritty's Main imports, transitively."""
    seen, todo, out = set(), ["Main"], {}
    while todo:
        mod = todo.pop()
        if mod in seen:
            continue
        seen.add(mod)
        pkg, path = module_file(mod, R)
        if path is None:
            continue  # a kernel module, written in the backend
        out[mod] = (pkg, path)
        for m in re.finditer(r"^import\s+([A-Z][\w.]*)", path.read_text(), re.M):
            todo.append(m.group(1))
    return out


def definitions(text):
    starts = [(i + 1, m.group(1)) for i, l in enumerate(text) if (m := re.match(r"^([a-z]\w*) :", l))]
    out = []
    for k, (row, name) in enumerate(starts):
        end = starts[k + 1][0] - 1 if k + 1 < len(starts) else len(text)
        while end > row and not text[end - 1].startswith((" ", name)):
            end -= 1
        while end > row and text[end - 1].strip() == "":
            end -= 1
        out.append({"name": name, "start": row, "end": end})
    return out


def when_line(text, branch_row):
    """The `when ... is` line a fallback alternative belongs to, and its pattern line."""
    r = branch_row - 1
    pat = r
    alt = r"^\s*(Nothing|Err\b.*|_|[a-z]\w*)\s*->"
    while pat > 0 and not re.match(alt, text[pat - 1]) and pat > r - 3:
        pat -= 1
    pat_row = pat if re.match(alt, text[pat - 1]) else branch_row
    indent = len(text[pat_row - 1]) - len(text[pat_row - 1].lstrip())
    j = pat_row - 1
    while j > 0:
        l = text[j - 1]
        ind = len(l) - len(l.lstrip())
        if l.strip() and ind < indent and re.search(r"\bwhen\b", l):
            return j, pat_row
        j -= 1
    return None, pat_row


def reads(line):
    m = re.search(r"\bwhen\s+\(?\s*([A-Z]\w*(?:\.[A-Za-z]\w*)+)", line or "")
    if m:
        return m.group(1)
    m = re.search(r"\bwhen\s+\(?\s*([a-z]\w*)\s+(\S+)", line or "")
    if m and m.group(1) != "if" and m.group(2) != "is":
        return "the program's " + m.group(1)
    return "a value"


LOOKUPS = INDEX_READS | {"Dict.get", "Array.findFirst", "Array.findLast", "String.toInt", "String.toFloat", "String.toNumber", "Array.minimum", "Array.maximum", "Owned.get"}


def producer(text, row):
    """What a `withDefault`'s `Maybe` comes from, when it is a library lookup
    on its line or the one before (a pipeline)."""
    for r in (row, row - 1):
        if 1 <= r <= len(text):
            for m in re.finditer(r"\b([A-Z]\w*(?:\.[A-Za-z]\w*)+)", text[r - 1]):
                if m.group(1) in LOOKUPS:
                    return m.group(1)
    return "the program's own code"


def kind_of(about):
    if "is unreachable" in about:
        return "fallback"
    if "stays within Int" in about:
        return "overflow"
    if "invariant" in about:
        return "invariant"
    return "refinement"


def main():
    report, template, out = sys.argv[1:4]
    R = roots()
    prog = program_modules(R)
    goals = defaultdict(list)
    for l in open(report):
        m = LINE.match(l.rstrip("\n"))
        mod, defn, row, col, about, outcome, rest = m.groups()
        if defn.startswith("$"):
            continue  # written by the compiler (a derived `==` or `compare`), not by anyone
        goals[mod].append({"def": defn, "row": int(row), "col": int(col), "about": about, "outcome": outcome,
                           "values": rest.strip(", ").removeprefix("with ").strip() if outcome == "refuted" else "",
                           "reason": rest.strip(":, ").removeprefix("since ").strip() if outcome != "refuted" else "",
                           "kind": kind_of(about)})
    for mod in goals:
        if mod not in prog:
            pkg, path = module_file(mod, R)
            prog[mod] = (pkg, path)
    modules = []
    for mod, (pkg, path) in sorted(prog.items(), key=lambda x: (x[1][0], x[0])):
        text = path.read_text().splitlines()
        defs = definitions(text)
        gs = goals.get(mod, [])
        for g in gs:
            if g["kind"] == "fallback" and "the default of" in g["about"]:
                g["default"] = True
                g["when"] = None
                g["pattern"] = g["row"]
                g["reads"] = producer(text, g["row"])
                g["index"] = g["reads"] in INDEX_READS
                g["label"] = re.sub(r" on line \d+ is unreachable", "", g["about"])
            elif g["kind"] == "fallback":
                w, p = when_line(text, g["row"])
                g["when"] = w
                g["pattern"] = p
                g["reads"] = reads(text[w - 1] if w else "")
                g["index"] = g["reads"] in INDEX_READS
                g["label"] = re.sub(r" on line \d+ is unreachable", "", g["about"])
        keep_source = pkg.startswith("puritty") or bool(gs)
        modules.append({"name": mod, "package": pkg, "lines": len(text), "defs": defs, "goals": gs,
                        "source": text if keep_source else None})
    data = {"modules": modules, "made": "2026-11-08", "program": "puritty (app/src/Main.geng)"}
    page = open(template).read().replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    open(out, "w").write(page)
    print(len(modules), "modules,", sum(m["lines"] for m in modules), "lines,", len(page), "bytes")


if __name__ == "__main__":
    main()
