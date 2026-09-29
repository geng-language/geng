#!/usr/bin/env python3
"""What `Os.Path` costs (m3-os.md §OS17): `path/os/Paths.geng` natively and
`path/node/Paths.geng`, the same work on `node`'s `FileSystem.Path`, on node.
Each prints milliseconds for 100,000 paths a step; best of --runs."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "os-survey-path"


def capped(cmd):
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def project(name, source, target):
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    (where / "src").mkdir(parents=True)
    shutil.copy(HERE / "path" / source / "Paths.geng", where / "src")
    target.write_manifest(where)
    return where


def build():
    native = run.TARGETS["geng-c"]
    where = project("c", "os", native)
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": " ".join(run.c_boehm())}
    env.pop("GENG_MONO_STRICT")
    subprocess.run(capped(native.gren() + ["make", "Paths", "--output=Paths"]), cwd=where, env=env, check=True, capture_output=True)
    js = run.TARGETS["geng-hs"]
    jwhere = project("node", "node", js)
    subprocess.run(capped(js.gren() + ["make", "Paths", "--output=Paths"]), cwd=jwhere, env=js.env(), check=True, capture_output=True)
    return {"os, native": [str(where / "Paths")], "node": [str(run.devbox_bin() / "node"), str(jwhere / "Paths")]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=7)
    args = ap.parse_args()
    for name, cmd in build().items():
        best = {}
        for _ in range(args.runs):
            out = subprocess.run(capped(cmd), check=True, capture_output=True, text=True).stdout
            for line in out.splitlines():
                step, ms, _ = line.split("\t")
                best[step] = min(best.get(step, 1e9), int(ms.split()[0]))
        print(name + "\t" + "\t".join(f"{step} {ms} ms" for step, ms in best.items()))


main()
