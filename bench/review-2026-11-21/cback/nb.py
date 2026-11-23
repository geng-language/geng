#!/usr/bin/env python3
# nb.py <dir> [cc] [cflags...] : build <dir>/src/Main.geng natively to <dir>/out, with harness's geng-c target env
import sys, os, subprocess
from pathlib import Path
sys.path.insert(0, "/home/gram/prj/geng-lang/harness")
import run
d = Path(sys.argv[1]).resolve()
cc = sys.argv[2] if len(sys.argv) > 2 else "clang"
flags = sys.argv[3:]
t = run.TARGETS["geng-c"] if isinstance(run.TARGETS, dict) else [x for x in run.TARGETS if x.name == "geng-c"][0]
if callable(t): t = t()
t.write_manifest(d)
e = t.env()
e["GENG_CC"] = str(run.devbox_bin() / cc)
e["GENG_CFLAGS"] = " ".join(flags)
e["GENG_HOME"] = str(Path(__file__).parent / "home")
e["GENG_UNCHECKED_REFINEMENTS"] = os.environ.get("UNCHECKED", "")
if not e["GENG_UNCHECKED_REFINEMENTS"]: del e["GENG_UNCHECKED_REFINEMENTS"]
e["NO_COLOR"] = "1"
for k in ("GENG_KEEP_C",):
    if k in os.environ: e[k] = os.environ[k]
os.makedirs(e["GENG_HOME"], exist_ok=True)
cmd = t.compile_cmd("Main", "out") + (["--debug-info"] if os.environ.get("DBG") else [])
print(cmd, file=sys.stderr)
p = subprocess.run(["systemd-run","--user","--scope","-q","-p","MemoryMax=6G","-p","MemorySwapMax=0","--","timeout","900",*cmd], cwd=d, env=e)
print("exit", p.returncode)
