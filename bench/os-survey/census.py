#!/usr/bin/env python3
"""What the tree's programs use of `node`'s platform API (m3-os.md §OS2).

Every .geng file outside the `node` package's own `src/`, grouped by the
project its nearest geng.toml names, and every reference to an exposed value
of the platform modules below, qualified through its import's alias or
exposed by name. Prints, per module and value, the use sites and projects,
split into node's own tests and everything else.
"""

import collections
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NODE_SRC = os.path.join(ROOT, "vendor/gren-lang/node/src")
MODULES = [
    "Node", "Terminal", "FileSystem", "FileSystem.Path", "FileSystem.FileHandle",
    "ChildProcess", "HttpClient", "HttpServer", "HttpServer.Response",
    "WebSocketServer", "WebSocketServer.Connection", "Stream",
]
SKIP = {".gren", ".harness-work", "node_modules", ".git", "gluon", "elm-protobuf",
        "elm-protocol-buffers", "JSONTestSuite", "unicode"}


def exposed(module):
    rel = module.replace(".", "/") + ".geng"
    path = os.path.join(NODE_SRC, rel)
    if not os.path.exists(path):
        path = os.path.join(ROOT, "packages/web-streams/src", rel)
    text = open(path).read()
    start = text.index("(", text.index("exposing"))
    depth, i = 0, start
    while True:
        depth += {"(": 1, ")": -1}.get(text[i], 0)
        if depth == 0:
            break
        i += 1
    names = re.findall(r"\b([a-z][A-Za-z0-9_]*)\b", re.sub(r"--.*", "", text[start + 1:i]))
    return set(names)


def project_of(path):
    d = os.path.dirname(path)
    while d.startswith(ROOT) and d != ROOT:
        if os.path.exists(os.path.join(d, "geng.toml")):
            return os.path.relpath(d, ROOT)
        d = os.path.dirname(d)
    return "."


IMPORT = re.compile(r"^import\s+([A-Z][\w.]*)(?:\s+as\s+([A-Z]\w*))?(?:\s+exposing\s*\(([^)]*)\))?", re.M)


def main():
    api = {m: exposed(m) for m in MODULES}
    sites = collections.Counter()
    projects = collections.defaultdict(set)
    importers = collections.defaultdict(set)
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        if dirpath.startswith(NODE_SRC) or dirpath.startswith(os.path.join(ROOT, "packages/web-streams/src")):
            continue
        for name in filenames:
            if not name.endswith(".geng"):
                continue
            path = os.path.join(dirpath, name)
            text = open(path, errors="replace").read()
            proj = project_of(path)
            body = re.sub(r"\{-.*?-\}", "", text, flags=re.S)
            body = re.sub(r"--[^\n]*", "", body)
            for m in IMPORT.finditer(body):
                module, alias, expo = m.group(1), m.group(2), m.group(3)
                if module not in api:
                    continue
                importers[module].add(proj)
                q = re.escape(alias or module)
                for use in re.findall(r"(?<![\w.])" + q + r"\.([a-z]\w*)", body):
                    if use in api[module]:
                        sites[(module, use)] += 1
                        projects[(module, use)].add(proj)
                for use in re.findall(r"\b([a-z]\w*)\b", expo or ""):
                    if use in api[module]:
                        n = len(re.findall(r"(?<![\w.])" + use + r"\b", body)) - 1
                        sites[(module, use)] += max(n, 0)
                        projects[(module, use)].add(proj)
    own = lambda p: p.startswith("vendor/gren-lang/node/")
    print("module\tvalue\tsites\tprojects\tprojects outside node's own tests")
    for module in MODULES:
        for value in sorted(api[module]):
            k = (module, value)
            ps = projects.get(k, set())
            print(f"{module}\t{value}\t{sites[k]}\t{len(ps)}\t{len([p for p in ps if not own(p)])}")
    print()
    print("module\timporting projects\toutside node's own tests")
    for module in MODULES:
        ps = importers[module]
        print(f"{module}\t{len(ps)}\t{len([p for p in ps if not own(p)])}")
    if "-v" in sys.argv:
        for module in MODULES:
            print(module, sorted(p for p in importers[module] if not own(p)))


main()
