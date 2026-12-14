#!/usr/bin/env python3
"""The prototypes of m3-sweep.md §SW19: a sweep probe built natively once,
its C kept, and compiled again with the runtime patched.

    ./proto.py build PROBE                     the probe as the sweep builds it
    ./proto.py variant PROBE NAME [PATCH...]   compiled again with the patches
    ./proto.py run PROBE NAME SIZE [VALUE...]  one run: status, time, peak RSS

PROBE is a directory under bench/sweep/probes/library/, already built
natively by a `sweep.py run` (its sources and lock are taken from there).
VALUEs are the series' variant values in the order of their keys, as
`sweep.py` passes them. A variant with no patches is the runtime as it is.
`inl32` and `inlv32` each apply on their own; `trim` applies after either.
Runs are capped at 8 GB, through the sweep's own `measure`."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sweep"))
import sweep  # noqa: E402
import run  # noqa: E402

RUNTIME = sweep.REPO / "internal" / "c-backend" / "runtime"
LIB = sweep.WORK / "library"
WORK = sweep.REPO / ".harness-work" / "native-memory"
FILES = ["geng.h", "geng_prim.h", "geng.c", "geng_rt.c"]


def build(w: Path, probe: str) -> None:
    shutil.rmtree(w, ignore_errors=True)
    w.mkdir(parents=True)
    for f in ["geng.toml", "geng.lock", "src"]:
        src = LIB / probe / "native" / f
        (shutil.copytree if src.is_dir() else shutil.copy)(src, w / f)
    sweep.sh(run.TARGETS["geng-c"].gren() + ["make", "Main", "--output=program", "--debug-info"], w, sweep.native_env(w / "cc.log"))


def variant(w: Path, name: str, patches: list[str]) -> None:
    out = w / ("v-" + name)
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(w / "program.native-build", out)
    for f in FILES:
        shutil.copy(RUNTIME / f, out / f)
    for p in patches:
        subprocess.run(["patch", "-p1", "-s", "-d", str(out), "-i", str(Path(p).resolve())], check=True)
    args = (w / "cc.log").read_text().split("\0")[:-1]
    new, skip = [], False
    for a in args:
        if skip:
            new.append(str(w / ("program." + name)))
            skip = False
        elif a == "-o":
            new.append(a)
            skip = True
        elif a == "program.native-build" or a.startswith("program.native-build/"):
            new.append(str(out) + a[len("program.native-build") :])
        else:
            new.append(a)
    sweep.sh([str(run.devbox_bin() / "clang"), *new], w, {**os.environ, **run.c_env()})


def main() -> None:
    cmd, probe = sys.argv[1], sys.argv[2]
    w = WORK / probe
    if cmd == "build":
        build(w, probe)
    elif cmd == "variant":
        variant(w, sys.argv[3], sys.argv[4:])
    elif cmd == "run":
        name, size, values = sys.argv[3], sys.argv[4], sys.argv[5:]
        state, wall, rss, out = sweep.measure([str(w / ("program." + name)), "@sweep", *values, size], "8G", 120)
        print(f"{probe} {name} {' '.join(values)} {size}: {state} {wall:.3f} s {rss / 1024:.1f} MB  {out.strip()[:60]}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
