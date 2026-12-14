#!/usr/bin/env python3
"""Every @extern / @externPure in core and the other packages, with which
languages have a row and whether the declaration has a Geng body.

Run from anywhere:  ./bench/native-survey/census/externs.py [--table]
"""
import re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PACKAGES = {
    "core": REPO / "std/core/src",
    "node": REPO / "std/node/src",
    "web-streams": REPO / "std/web-streams/src",
    "crypto": REPO / "std/crypto/src",
    "log": REPO / "std/log/src",
    "url": REPO / "std/url/src",
    "protobuf": REPO / "std/protobuf/src",
    "beam": REPO / "std/beam/src",
    "beam-backend": REPO / "internal/beam-backend/src",
    "core-wire": REPO / "internal/core-wire/src",
}
ROW = re.compile(r'^@(extern|externPure)\(\s*(\w+)\s*,')


def scan(pkg, root):
    out = []
    for f in sorted(root.rglob("*.geng")):
        lines = f.read_text().splitlines()
        i = 0
        while i < len(lines):
            m = ROW.match(lines[i])
            if not m:
                i += 1
                continue
            start, kind, langs = i + 1, m.group(1), []
            while i < len(lines) and ROW.match(lines[i]):
                langs.append(ROW.match(lines[i]).group(2))
                i += 1
            sig = lines[i] if i < len(lines) else ""
            name = sig.split(":")[0].strip()
            body = i + 1 < len(lines) and lines[i + 1].startswith(name + " ")
            mod = str(f.relative_to(root)).removesuffix(".geng").replace("/", ".")
            out.append((pkg, mod, name, kind, langs, body, f"{f.relative_to(REPO)}:{start}"))
    return out


rows = [r for p, root in PACKAGES.items() if root.is_dir() for r in scan(p, root)]
for pkg, mod, name, kind, langs, body, where in rows:
    print(f"{pkg:12} {mod + '.' + name:40} {kind:10} {','.join(langs):10} "
          f"{'body' if body else '-':5} {where}")
print()
from collections import Counter
c = Counter()
for pkg, _, _, kind, langs, body, _ in rows:
    c[(pkg, kind, "+".join(sorted(langs)), body)] += 1
for k, v in sorted(c.items()):
    print(f"{v:4}  {k[0]:12} {k[1]:10} {k[2]:12} {'with Geng body' if k[3] else 'no body'}")
