"""run.py's geng-c target, with GENG_CC wrapped so each case's C is kept."""
import os, sys
sys.path.insert(0, "harness")
import run
orig = run.GengC.env
def env(self):
    e = orig(self)
    e["REAL_CC"] = e["GENG_CC"]
    e["GENG_CC"] = os.environ["KEEP_CC"]
    e["KEEP_DIR"] = os.environ["KEEP_DIR"]
    return e
run.GengC.env = env
sys.exit(run.main())
