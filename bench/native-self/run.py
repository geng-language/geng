#!/usr/bin/env python3
"""docs/m3-native.md §NA14's macro half: the C backend compiling itself.

`src/Compile.geng` is what `geng make` hands `packages/c-backend` for a
`native` build: a stage directory's files, linked, lowered and printed as C.
`native/Main.geng` runs it as a native executable, through rows of its own for
the files (`native/Ext/geng_self.c`), and `node/Main.geng` runs it on node.
The stage both read is the native driver's own passed stage, so the program
compiled is the C backend and the program compiling it is the C backend.

    ./run.py [--runs N]

Each column is run N times (default 5), in a 4 GB scope. `compile` is the best
of the time each driver reports between reading the files and writing the C;
`whole run` is the best wall time, which adds starting, reading and writing.
The two C files have to be the same bytes before anything is printed.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-self"
PACKAGES = {
    "github.com/geng-language/c-backend": run.C_PKG,
    "github.com/geng-language/core-wire": run.WIRE_PKG,
}


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


def project(name: str, driver: str, target: run.Target) -> Path:
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    shutil.copyfile(HERE / driver / "Main.geng", where / "src" / "Main.geng")
    if (HERE / driver / "Ext").is_dir():
        shutil.copytree(HERE / driver / "Ext", where / "src" / "Ext")
    target.write_manifest(where, PACKAGES)
    return where


def native_env(cc: str) -> dict[str, str]:
    native = run.TARGETS["geng-c"]
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / cc), "GENG_CFLAGS": " ".join(run.c_boehm())}
    env.pop("GENG_MONO_STRICT")
    return env


def build() -> tuple[Path, dict[str, list[str]]]:
    native = run.TARGETS["geng-c"]
    where = project("native", "native", native)
    stage = WORK / "stage"
    shutil.rmtree(stage, ignore_errors=True)
    sh(native.gren() + ["make", "Main"], where, {**native_env("clang"), "GENG_STAGE_WRITE": f"passed:{stage}"})
    cmds = {}
    for column, cc in (("c", "clang"), ("gcc", "gcc")):
        sh(native.gren() + ["make", "Main", f"--output=self-{column}"], where, native_env(cc))
        cmds[column] = [str(where / f"self-{column}")]
    js = run.TARGETS["geng-hs"]
    node = project("node", "node", js)
    sh(js.gren() + ["make", "Main", "--output=self"], node, js.env())
    cmds["node"] = [str(run.devbox_bin() / "node"), str(node / "self")]
    return stage, cmds


def once(cmd: list[str], stage: Path, out: Path) -> tuple[float, int]:
    env = {**os.environ, "SELF_IN": str(stage), "SELF_OUT": str(out)}
    start = time.perf_counter()
    done = subprocess.run(capped(cmd), env=env, capture_output=True, text=True)
    wall = time.perf_counter() - start
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)}:\n{done.stdout}{done.stderr}")
    found = re.match(r"compile (\d+) ms", done.stdout)
    if not found:
        sys.exit(f"!! {' '.join(cmd)} printed {done.stdout!r}")
    return wall, int(found.group(1))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    stage, cmds = build()
    files = sorted(p for p in stage.iterdir() if p.name.endswith(".corepb"))
    print(f"the stage: {len(files)} files, {sum(p.stat().st_size for p in files):,} bytes")
    outs = {c: WORK / f"out-{c}.c" for c in cmds}
    for c in cmds:
        once(cmds[c], stage, outs[c])
    first = outs["node"].read_bytes()
    for c in cmds:
        if outs[c].read_bytes() != first:
            sys.exit(f"!! {c}'s C is not node's: diff {outs[c]} {outs['node']}")
    print(f"the C: {len(first):,} bytes, the same from every column")
    print(f"{'':<12}" + "".join(f"{c:>10}" for c in cmds) + "   (ms, best of {args.runs})".format(args=args))
    results = {c: [once(cmds[c], stage, outs[c]) for _ in range(args.runs)] for c in cmds}
    print(f"{'compile':<12}" + "".join(f"{min(r[1] for r in results[c]):>10}" for c in cmds))
    print(f"{'whole run':<12}" + "".join(f"{min(r[0] for r in results[c]) * 1000:>10.0f}" for c in cmds))
    return 0


if __name__ == "__main__":
    sys.exit(main())
