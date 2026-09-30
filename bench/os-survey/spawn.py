#!/usr/bin/env python3
"""What starting a program costs through `Os.Process` (m3-os.md §OS20):
`spawn/os/Spawn.geng` natively and `spawn/node/Spawn.geng`, the same on
`node`'s `ChildProcess`, on node, each holding each heap given in MiB while it
starts `/bin/true` --count times with `spawn` and then with `run`. Best of
--runs."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "os-survey-spawn"


def capped(cmd):
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=6G", "-p", "MemorySwapMax=0", *cmd]


def project(name, source, target):
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    (where / "src").mkdir(parents=True)
    shutil.copy(HERE / "spawn" / source / "Spawn.geng", where / "src")
    target.write_manifest(where)
    return where


def build():
    native = run.TARGETS["geng-c"]
    where = project("c", "os", native)
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": " ".join(run.c_boehm())}
    env.pop("GENG_MONO_STRICT")
    subprocess.run(capped(native.gren() + ["make", "Spawn", "--output=Spawn"]), cwd=where, env=env, check=True, capture_output=True)
    js = run.TARGETS["geng-hs"]
    jwhere = project("node", "node", js)
    subprocess.run(capped(js.gren() + ["make", "Spawn", "--output=Spawn"]), cwd=jwhere, env=js.env(), check=True, capture_output=True)
    return {"os, native": [str(where / "Spawn")], "node": [str(run.devbox_bin() / "node"), str(jwhere / "Spawn")]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--count", type=int, default=1000)
    ap.add_argument("heaps", nargs="+", help="MiB")
    args = ap.parse_args()
    for name, cmd in build().items():
        for mib in args.heaps:
            best = {}
            for _ in range(args.runs):
                out = subprocess.run(capped(cmd + [mib, str(args.count)]), check=True, capture_output=True, text=True).stdout
                for line in out.strip().splitlines():
                    fields = line.split("\t")
                    if fields[0] != "held":
                        best[fields[0]] = min(best.get(fields[0], 1e12), int(fields[2].split()[0]))
            for what, us in best.items():
                print(f"{name}\t{what}\theap {mib} MiB\t{us} us/child")


main()
