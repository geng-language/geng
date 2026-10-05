#!/usr/bin/env python3
"""docs/m3-array.md §AR6: arrays of `len` elements built by `Array.foldl` and
a push, 20,000,000 elements in all, persistently (`Array.pushLast`) and with
`Array.Builder`, natively and on node, best of three by wall time.

    ./array/push/run.py 10,100,1000,10000

Each (way, length) is its own program, made from `Push.template`, in
`progs/` (ignored by git)."""
import importlib.util
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
spec = importlib.util.spec_from_file_location("memrun", REPO / "bench" / "memory" / "run.py")
mem = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mem)
TOTAL = 20_000_000
native = mem.run.TARGETS["geng-c"]
js = mem.run.TARGETS["geng-hs"]
for length in [int(x) for x in sys.argv[1].split(",")]:
    for make in ("persistent", "builder"):
        name = f"{make}-{length}"
        source = (HERE / "Push.template").read_text()
        source = source.replace("MAKE", make).replace("LEN", str(length)).replace("TOTAL", str(TOTAL))
        row = []
        for kind, target in (("native", native), ("node", js)):
            where = HERE / "progs" / name / kind
            shutil.rmtree(where, ignore_errors=True)
            (where / "src").mkdir(parents=True)
            (where / "src" / "Push.geng").write_text(source)
            target.write_manifest(where, {})
            env = mem.native_env(where / "cc.log") if kind == "native" else js.env()
            mem.sh(target.gren() + ["make", "Push", "--output=program"], where, env)
            cmd = [str(where / "program")] if kind == "native" else [str(mem.run.devbox_bin() / "node"), str(where / "program")]
            best, out = float("inf"), ""
            for _ in range(3):
                start = time.perf_counter()
                done = subprocess.run(mem.capped(cmd, "8G"), capture_output=True, text=True)
                best = min(best, time.perf_counter() - start)
                out = done.stdout.strip() or done.stderr[-200:]
            row.append(f"{kind} {best:6.2f} s ({out})")
        print(f"{name:<20}", "  ".join(row), flush=True)
