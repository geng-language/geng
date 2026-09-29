#!/usr/bin/env python3
"""What unbuffered `Console` costs (m3-os.md §OS15): `console/src/Lines.geng`,
100,000 `Console.write` calls, natively and on node, with standard output sent
to /dev/null, a file and a pipe. Best of --runs. Run it once with `core`'s rows
as they are and once with them changed to compare two versions of the rows."""

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "os-survey-console"


def capped(cmd):
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def project(name, target):
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "console" / "src", where / "src")
    target.write_manifest(where)
    return where


def build():
    native = run.TARGETS["geng-c"]
    where = project("c", native)
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": " ".join(run.c_boehm())}
    env.pop("GENG_MONO_STRICT")
    subprocess.run(capped(native.gren() + ["make", "Lines", "--output=Lines"]), cwd=where, env=env, check=True, capture_output=True)
    js = run.TARGETS["geng-hs"]
    jwhere = project("node", js)
    subprocess.run(capped(js.gren() + ["make", "Lines", "--output=Lines"]), cwd=jwhere, env=js.env(), check=True, capture_output=True)
    return {"native": [str(where / "Lines")], "node": [str(run.devbox_bin() / "node"), str(jwhere / "Lines")]}


def timed(cmd, sink, runs):
    best = 1e9
    for _ in range(runs):
        start = time.perf_counter()
        if sink == "pipe":
            p = subprocess.Popen(capped(cmd), stdout=subprocess.PIPE)
            got = len(p.stdout.read())
            p.wait()
        else:
            with open("/dev/null" if sink == "/dev/null" else WORK / "out.txt", "wb") as out:
                subprocess.run(capped(cmd), stdout=out, check=True)
            got = (WORK / "out.txt").stat().st_size if sink == "file" else None
        best = min(best, time.perf_counter() - start)
        if got is not None and got != 2_488_890:
            sys.exit(f"{cmd} wrote {got} bytes")
    return best


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=7)
    args = ap.parse_args()
    cmds = build()
    print("\t/dev/null\tfile\tpipe")
    for name, cmd in cmds.items():
        print(name + "\t" + "\t".join(f"{timed(cmd, s, args.runs) * 1e3:.0f} ms" for s in ["/dev/null", "file", "pipe"]))


main()
