import importlib.util, sys
from pathlib import Path
REPO = Path("/home/gram/prj/geng-lang")
HERE = Path(__file__).resolve().parent
OUT = REPO / ".harness-work" / "refine-build"
OUT.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location("suites", REPO / "harness" / "suites.py")
s = importlib.util.module_from_spec(spec); sys.modules["suites"] = s; spec.loader.exec_module(s)
orig = s.env
def env(report=None):
    e = orig(report)
    e["REAL_GENG_BIN"] = e["GENG_BIN"]
    e["GENG_BIN"] = str(HERE / "wrap.sh")
    e["GENG_FRONT"] = "binary"
    e["PROBE_LOG"] = str(OUT / "suites.log")
    return e
s.env = env
sys.argv = ["suites.py", "-j", "1"]
sys.exit(s.main())
