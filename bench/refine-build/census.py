"""Which accept cases take the refined build's two runs, and what each part costs."""
import importlib.util, json, os, sys, time
from pathlib import Path
REPO = Path("/home/gram/prj/geng-lang")
spec = importlib.util.spec_from_file_location("run", REPO / "harness" / "run.py")
run = importlib.util.module_from_spec(spec); sys.modules["run"] = run; spec.loader.exec_module(run)
HERE = Path(__file__).resolve().parent
OUT = REPO / ".harness-work" / "refine-build"
OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / "probe.log"

class Probe(run.GengHaskell):
    def env(self):
        e = super().env()
        e["REAL_GENG_BIN"] = e["GENG_BIN"]
        e["GENG_BIN"] = str(HERE / "wrap.sh")
        e["GENG_FRONT"] = "binary"
        e["PROBE_LOG"] = str(LOG)
        return e

t = Probe()
ws = run.Workspace(t, 0, root=OUT / "work")
rows = []
for case in run.load_cases(["accept"]):
    if (case.path / "packages").exists() or case.dependencies or case.application:
        continue
    if LOG.exists(): LOG.unlink()
    ws.stage(case)
    t0 = time.time()
    c = ws.compile(case.entry_module, "out.js", 600)
    wall = time.time() - t0
    runs = [l.split() for l in LOG.read_text().splitlines()] if LOG.exists() else []
    rows.append({"case": case.name, "wall": wall, "rc": c.proc.returncode, "runs": runs})
    print(case.name, f"{wall:.2f}", [r[0] for r in runs], flush=True)
(OUT / "census.json").write_text(json.dumps(rows, indent=1))
