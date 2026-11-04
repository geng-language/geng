"""D1060: GENG_QUAD_REPORT over the ported suites, the self-compile and visiterm."""
import os, subprocess, sys, shutil
from pathlib import Path
R = Path("/home/gram/prj/geng-lang")
S = Path(sys.argv[1])
sys.path.insert(0, str(R / "harness"))
import run, suites
import importlib.util
spec = importlib.util.spec_from_file_location("selfrun", R / "bench/native-self/run.py"); selfrun = importlib.util.module_from_spec(spec); spec.loader.exec_module(selfrun)
hs = run.TARGETS["geng-hs"]

def build(label, cwd, module, report, extra_env=None):
    env = hs.env(); env["GENG_QUAD_REPORT"] = str(report)
    if extra_env: env.update(extra_env)
    out = S / "out" / (label.replace("/", "_") + "-" + module)
    out.parent.mkdir(exist_ok=True)
    cmd = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0",
           *[f"-E{k}={v}" for k, v in env.items() if k.startswith(("GENG", "PATH"))],
           "node", str(R / "vendor/gren-lang/compiler/app"), "make", module, f"--output={out}"]
    before = report.stat().st_size if report.exists() else 0
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=1800)
    after = report.stat().st_size if report.exists() else 0
    print(f"{label:28} {module:14} exit {p.returncode} report +{after-before} bytes", flush=True)
    if p.returncode != 0:
        print("   ", (p.stdout + p.stderr)[-400:].replace("\n", "\n    "), flush=True)

which = sys.argv[2:] or ["suites", "self", "visiterm"]
if "suites" in which:
    for s in suites.SUITES:
        if s.kind in ("test-runner-node", "node-test", "unit-node", "toml-test"):
            for (where, module, _) in s.prebuild:
                build(s.name + "-pre", R / where, module, S / "q-suites.tsv")
            for r in s.runs:
                build(s.name, R / s.project, r.module, S / "q-suites.tsv")
if "self" in which:
    where = selfrun.project("quad-self-node", "node", hs)
    build("self-compile", where, "Main", S / "q-self.tsv")
if "visiterm" in which:
    build("visiterm", Path.home() / "prj/visiterm/app", "Main", S / "q-visiterm.tsv")
