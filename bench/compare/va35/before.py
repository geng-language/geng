"""m4-visiterm.md §VA35: the runtime as it was before D1014 (geng-lang
6973dce1), its handle keeping `owner` and reaching its items through `link`.
Written over a kept build's copy of the runtime. python3 -I before.py BUILD_DIR"""
import pathlib, subprocess, sys

d = pathlib.Path(sys.argv[1])
repo = pathlib.Path(__file__).resolve().parents[3]
for name in ["geng.h", "geng_prim.h", "geng.c"]:
    text = subprocess.run(["git", "-C", str(repo), "show", f"6973dce1:packages/c-backend/runtime/{name}"],
                          check=True, capture_output=True, text=True).stdout
    assert (d / name).exists(), f"{name}: not in the build"
    (d / name).write_text(text)
