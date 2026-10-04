#!/usr/bin/env python3
"""Build bench/memory's programs natively into the scratchpad with
GENG_DUMP_PASSED, so the Core after the passes can be read. No variants."""
import shutil, sys, subprocess
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "harness"))
import importlib.util, run as _harness
spec = importlib.util.spec_from_file_location("memrun", REPO / "bench" / "memory" / "run.py")
mem = importlib.util.module_from_spec(spec); spec.loader.exec_module(mem)
OUT = Path(__file__).resolve().parent / "dump"
native = mem.run.TARGETS["geng-c"]
for name in sys.argv[1:]:
    p = mem.BY_NAME[name]
    where = OUT / name / "proj"
    shutil.rmtree(OUT / name, ignore_errors=True)
    shutil.copytree(p.source, where / "src")
    if p.native_main is not None:
        shutil.copyfile(p.native_main, where / "src" / "Main.geng")
    native.write_manifest(where, p.packages)
    env = {**native.env(), "GENG_DUMP_PASSED": str(OUT / name / "passed")}
    env.pop("GENG_MONO_STRICT", None)
    cmd = mem.capped(native.gren() + ["make", p.module, "--output=program"], "6G")
    d = subprocess.run(cmd, cwd=where, env=env, capture_output=True, text=True)
    print(name, d.returncode, d.stdout[-2000:], d.stderr[-2000:], flush=True)
