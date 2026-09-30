#!/usr/bin/env python3
"""The bytes-access survey: `src/Access.geng`, reading bytes through
`Bytes.Decode` against `Bytes.get` and `Bytes.slice`, natively (clang), on
node and on the BEAM.

`get` and `slice` are not in `core`. They are a prototype over two primitives
every backend already has, `bytes_get_u8` and `bytes_slice`, applied to a
worktree of `core` at `.harness-work/core-bytes-access` (made from the
vendored checkout's HEAD with `prototype.patch` if it is not there), and every
column is built with `GENG_CORE` naming it.

    ./run.py

Each workload is timed seven times inside the program and the best printed,
with a check value; every column has to print the same check values.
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

WORK = REPO / ".harness-work" / "bytes-access"
CORE = REPO / ".harness-work" / "core-bytes-access"


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> str:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done.stdout


def prototype_core() -> None:
    if CORE.exists():
        return
    vendored = REPO / "vendor" / "gren-lang" / "core"
    subprocess.run(["git", "-C", str(vendored), "worktree", "add", "--detach", str(CORE), "HEAD"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(CORE), "apply", str(HERE / "prototype.patch")], check=True)


def project(name: str, target: run.Target) -> Path:
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    target.write_manifest(where)
    return where


def main() -> int:
    prototype_core()
    columns = {}
    native = run.TARGETS["geng-c"]
    where = project("c", native)
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": " ".join(run.c_boehm()), "GENG_CORE": str(CORE)}
    env.pop("GENG_MONO_STRICT")
    sh(native.gren() + ["make", "Access", "--output=access"], where, env)
    columns["native"] = ([str(where / "access")], dict(os.environ))
    js = run.TARGETS["geng-hs"]
    where = project("node", js)
    sh(js.gren() + ["make", "Access", "--output=access"], where, {**js.env(), "GENG_CORE": str(CORE)})
    columns["node"] = ([str(run.devbox_bin() / "node"), str(where / "access")], dict(os.environ))
    beam = run.TARGETS["geng-beam"]
    where = project("beam", beam)
    sh(beam.gren() + ["make", "Access", "--output=access"], where, {**beam.env(), "GENG_CORE": str(CORE)})
    columns["beam"] = ([str(where / "access")], beam.env())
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
