#!/usr/bin/env python3
"""self built against a scratch copy of core-wire (swap/core-wire), with
the C compiler's command recorded, into swap/self/native."""
import shutil, sys, subprocess
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "harness"))
import importlib.util, run
spec = importlib.util.spec_from_file_location("memrun", REPO / "bench" / "memory" / "run.py")
mem = importlib.util.module_from_spec(spec); spec.loader.exec_module(mem)
HERE = Path(__file__).resolve().parent
p = mem.BY_NAME["self"]
native = run.TARGETS["geng-c"]
where = HERE / "swap" / "self" / "native"
shutil.rmtree(where, ignore_errors=True)
shutil.copytree(p.source, where / "src")
shutil.copyfile(p.native_main, where / "src" / "Main.geng")
pk = dict(p.packages); pk["github.com/geng-language/core-wire"] = HERE / "swap" / "core-wire"
native.write_manifest(where, pk)
log = HERE / "swap" / "self" / "cc.args"
env = mem.native_env(log)
d = subprocess.run(mem.capped(native.gren() + ["make", "Main", "--output=program", "--debug-info"], "6G"), cwd=where, env=env, capture_output=True, text=True)
print(d.returncode, d.stdout[-1500:], d.stderr[-1500:])
