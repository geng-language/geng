#!/usr/bin/env python3
"""Compile every kept program.c for x86_64-w64-mingw32, compile only, with
both compilers, and tally failures and diagnostics (m4-windows.md §WN3).

Usage, inside devbox: compile_kept.py <keep-dir> [-O0|-O2]
The keep dir is what keep_run.py and keep-cc.sh filled.
"""
import collections, concurrent.futures as cf, pathlib, re, subprocess, sys

keep = pathlib.Path(sys.argv[1])
opt = sys.argv[2] if len(sys.argv) > 2 else "-O0"
rt = pathlib.Path(__file__).resolve().parents[2] / "internal/c-backend"
cc = {"gcc": "x86_64-w64-mingw32-gcc", "clang": "x86_64-w64-mingw32-clang"}
dirs = sorted(d for d in keep.iterdir() if (d / "program.c").exists())

def one(arg):
    d, name = arg
    p = subprocess.run([cc[name], "-std=c11", opt, "-c", "-Wall", "-Wextra", "-ffp-contract=off", "-fno-fast-math",
                        "-I", str(d), "-I", str(rt / "runtime"), "-I", str(rt / "boehm/include/gc"),
                        "-I", str(rt / "boehm/include"), "-o", "/dev/null", str(d / "program.c")],
                       capture_output=True, text=True)
    return name, p.returncode, p.stderr

res = collections.defaultdict(list)
with cf.ThreadPoolExecutor(16) as ex:
    for name, rc, err in ex.map(one, [(d, n) for d in dirs for n in cc]):
        res[name].append((rc, err))
for name, rows in res.items():
    diags = collections.Counter()
    for rc, err in rows:
        for line in err.splitlines():
            m = re.search(r"(error|warning): (.*?)(\[-W[^\]]+\])?$", line)
            if m:
                diags[(m.group(1), re.sub(r"'[^']*'", "'_'", m.group(2))[:90], m.group(3) or "")] += 1
    print(f"{name} {opt}: {len(rows)} programs, {sum(1 for r in rows if r[0])} fail")
    for k, v in diags.most_common(15):
        print(f"   {v:5} {k[0]}: {k[1]} {k[2]}")
