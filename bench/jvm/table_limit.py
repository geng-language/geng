#!/usr/bin/env python3
"""Where javac refuses a static array literal (docs/jvm.md §V4.2).

Binary-searches the element count at which `static final T[] A = {...}` stops
compiling with `code too large`, for large values (a constant-pool entry each)
and for small ones (a short push instruction). Needs `javac` on PATH.
"""
import os, random, subprocess, tempfile

def compiles(decl, values):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "T.java")
        with open(path, "w") as f:
            f.write(f"class T {{ static final {decl} A = {{{','.join(values)}}}; }}")
        return subprocess.run(["javac", "-d", d, path], capture_output=True).returncode == 0

KINDS = {
    "int[], large values": ("int[]", lambda n: [str(random.randrange(-2**31, 2**31)) for _ in range(n)]),
    "long[], large values": ("long[]", lambda n: [str(random.randrange(-2**63, 2**63)) + "L" for _ in range(n)]),
    "int[], values below 100": ("int[]", lambda n: [str(i % 100) for i in range(n)]),
}

for name, (decl, gen) in KINDS.items():
    lo, hi = 100, 40000
    while hi - lo > 20:
        mid = (lo + hi) // 2
        random.seed(mid)
        lo, hi = (mid, hi) if compiles(decl, gen(mid)) else (lo, mid)
    print(f"{name}: compiles at {lo}, fails by {hi}")
