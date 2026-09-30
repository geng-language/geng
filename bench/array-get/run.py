#!/usr/bin/env python3
"""The array-get survey (docs/m3-bytes-access.md §BA11.1): `src/Get.geng`,
`Array.get` in a loop, natively (clang), on node and on the BEAM.

    ./run.py

Each workload is timed seven times inside the program and the best printed,
with a check value; every column has to print the same check values. The
inliner's survey knobs (`inline-knobs.patch`, applied to the fork and built)
are read from the environment: `GENG_INLINE_FORCE=Array.get` opens every call
to `Array.get` whatever its size, and `GENG_INLINE_SIZE=N` sets `sizeLimit`.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "array-get"


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> str:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done.stdout


def project(name: str, target: run.Target) -> Path:
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    target.write_manifest(where)
    return where


def main() -> int:
    columns = {}
    native = run.TARGETS["geng-c"]
    where = project("c", native)
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": " ".join(run.c_boehm())}
    env.pop("GENG_MONO_STRICT")
    sh(native.gren() + ["make", "Get", "--output=get"], where, env)
    columns["native"] = ([str(where / "get")], dict(os.environ))
    js = run.TARGETS["geng-hs"]
    where = project("node", js)
    sh(js.gren() + ["make", "Get", "--output=get"], where, js.env())
    columns["node"] = ([str(run.devbox_bin() / "node"), str(where / "get")], dict(os.environ))
    beam = run.TARGETS["geng-beam"]
    where = project("beam", beam)
    sh(beam.gren() + ["make", "Get", "--output=get"], where, beam.env())
    columns["beam"] = ([str(where / "get")], beam.env())
    table: dict[str, dict[str, tuple[str, str]]] = {}
    for column, (cmd, env) in columns.items():
        for line in sh(cmd, WORK, env).splitlines():
            name, ms, check = line.split("\t")
            table.setdefault(name, {})[column] = (ms.removesuffix(" ms"), check)
    print(f"{'ms, best of 7':<16}" + "".join(f"{c:>10}" for c in columns) + "   check")
    for name, row in table.items():
        checks = {check for _, check in row.values()}
        if len(checks) != 1:
            sys.exit(f"!! {name}: the columns disagree: {row}")
        print(f"{name:<16}" + "".join(f"{row[c][0]:>10}" for c in columns) + f"   {checks.pop()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
