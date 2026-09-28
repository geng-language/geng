#!/usr/bin/env python3
"""Build a program of this survey natively, keeping its C (`docs/m3-native.md` §NA29).

    ./bench/line-survey/build.py shapes -O0 -g
    ./bench/line-survey/build.py fib -O2 -g -fno-omit-frame-pointer --cc=gcc

The project is written into `.harness-work/line-survey/<name>/` with a native
`geng.toml` from `harness/run.py`'s `geng-c` target, and built with `geng make`.
The flags go through `GENG_CFLAGS`, with Boehm's paths and a
`-ffile-prefix-map` for the project's `app/` and `core`'s `core/`, so the debug
information names the real files. `cc-keep.sh` is the C compiler, so the build
directory `geng make` deletes is kept as `app.kept/`. With the prototype
applied (`c-backend.patch`, `inline.patch`), its `program.c` carries the
`#line`s; without it, none.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("program", help="shapes or fib")
    parser.add_argument("--cc", default="clang", help="clang or gcc, from the devbox profile")
    args, flags = parser.parse_known_args()

    target = run.TARGETS["geng-c"]
    project = REPO / ".harness-work" / "line-survey" / args.program
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(HERE / args.program / "src", project / "src")
    target.write_manifest(project)

    core = REPO / "vendor" / "gren-lang" / "core" / "src"
    env = target.env()
    env["REAL_CC"] = str(run.devbox_bin() / args.cc)
    env["GENG_CC"] = str(HERE / "cc-keep.sh")
    env["KEEP_DIR"] = str(project / "app.kept")
    env["GENG_CFLAGS"] = " ".join(
        flags
        + [f"-ffile-prefix-map=app/={project / 'src'}/", f"-ffile-prefix-map=core/={core}/"]
        + run.c_boehm()
    )
    made = subprocess.run(target.gren() + ["make", "Main", "--output=app"], cwd=project, env=env)
    if made.returncode == 0:
        print(project / "app")
    return made.returncode


if __name__ == "__main__":
    sys.exit(main())
