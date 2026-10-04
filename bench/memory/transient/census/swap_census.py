#!/usr/bin/env python3
"""The census variant again, into the scratchpad, with mem2.c (array helper
allocations charged to their caller) and debug info kept, so that addr2line
can name the Geng line of each site."""
import os, shutil, sys, subprocess
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "harness"))
import run
HERE = Path(__file__).resolve().parent
WORK = REPO / ".harness-work" / "bench-memory"
import importlib.util
spec = importlib.util.spec_from_file_location("memrun", REPO / "bench" / "memory" / "run.py")
mem = importlib.util.module_from_spec(spec); spec.loader.exec_module(mem)
for name in sys.argv[1:]:
    original = HERE / "swap" / name / "native" / "program.native-build"
    where = HERE / "swap" / name / "census2"
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(original, where)
    (where / "geng.c").write_text(mem.patched_runtime((original / "geng.c").read_text()))
    args = (HERE / "swap" / name / "cc.args").read_text().split("\0")[:-1]
    new, skip = [], False
    for a in args:
        if skip:
            new.append(str(where / "program")); skip = False
        elif a == "-o":
            new.append(a); skip = True
        elif a == "program.native-build" or a.startswith("program.native-build/"):
            new.append(str(where) + a[len("program.native-build"):])
        else:
            new.append(a)
    extra = ["-DGENG_MEM_CENSUS", "-DGENG_NO_NURSERY", "-fno-omit-frame-pointer", "-include", str(REPO / "bench/memory/runtime/bump.h"), str(HERE / "mem2.c")]
    cmd = mem.capped([str(run.devbox_bin() / "clang"), *extra, *new], "6G")
    d = subprocess.run(cmd, cwd=where, env={**os.environ, **run.c_env()}, capture_output=True, text=True)
    print(name, d.returncode, d.stderr[-3000:])
