#!/usr/bin/env python3
# nl.py <dir> : build <dir>/src/Library.geng as libt.so + t.h (host library), via harness geng-c env
import sys, os, subprocess
from pathlib import Path
sys.path.insert(0, "/home/gram/prj/geng-lang/harness")
import run
d = Path(sys.argv[1]).resolve()
t = run.TARGETS["geng-c"]
m, text = t.manifest(application={"runtime": "host"})
(d / m).write_text(text)
e = t.env()
e["GENG_CFLAGS"] = " ".join(sys.argv[2:])
e["GENG_HOME"] = str(Path(__file__).parent / "home")
e["NO_COLOR"] = "1"
cmd = t.gren() + ["make", "Library", "--output=libt.so"]
p = subprocess.run(["systemd-run","--user","--scope","-q","-p","MemoryMax=6G","-p","MemorySwapMax=0","--","timeout","900",*cmd], cwd=d, env=e)
print("exit", p.returncode)
