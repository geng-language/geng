#!/usr/bin/env python3
"""What `Os.File` and `Os.Directory` cost (m3-os.md §OS19): `walk/os/Walk.geng`
natively and `walk/node/Walk.geng`, the same walk on `node`'s `FileSystem`, on
node, over each directory given: `fsops.c`'s walk, which lists, stats and reads
every file. Best of --runs."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "os-survey-walk"


def capped(cmd):
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def project(name, source, target):
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    (where / "src").mkdir(parents=True)
    shutil.copy(HERE / "walk" / source / "Walk.geng", where / "src")
    target.write_manifest(where)
    return where


def build():
    native = run.TARGETS["geng-c"]
    where = project("c", "os", native)
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": " ".join(run.c_boehm())}
    env.pop("GENG_MONO_STRICT")
    subprocess.run(capped(native.gren() + ["make", "Walk", "--output=Walk"]), cwd=where, env=env, check=True, capture_output=True)
    js = run.TARGETS["geng-hs"]
    jwhere = project("node", "node", js)
    subprocess.run(capped(js.gren() + ["make", "Walk", "--output=Walk"]), cwd=jwhere, env=js.env(), check=True, capture_output=True)
    return {"os, native": [str(where / "Walk")], "node": [str(run.devbox_bin() / "node"), str(jwhere / "Walk")]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("roots", nargs="+")
    args = ap.parse_args()
    for name, cmd in build().items():
        for root in args.roots:
            best, what = 1e9, ""
            for _ in range(args.runs):
                out = subprocess.run(capped(cmd + [root]), check=True, capture_output=True, text=True).stdout
                _, ms, what = out.strip().split("\t")
                best = min(best, int(ms.split()[0]))
            print(f"{name}\t{root}\t{what}\t{best} ms")


main()
