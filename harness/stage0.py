#!/usr/bin/env python3
"""The bootstrap from a released compiler reaches a fixed point
(`docs/m4-self-host.md` §SH7, §SH11, Dnene185).

    ./harness/stage0.py

Stage 0 is the released Geng that `compiler/stage0.env` pins, installed
outside the tree (`scripts/stage0.sh`). From a copy of the tree's compiler
sources, each build cold, with an empty project cache and a `GENG_HOME` of
its own:

    stage 1   stage 0 builds the compiler for node, with its own backend and
              standard library (`GENG_BIN`, `GENG_STD` and `GENG_HELP` cleared)
    stage 2   stage 1 builds it, natively and for node, with this tree's
              backend and `std/`
    stage 3   the native stage 2 builds both, the same way

and each stage 3 has to be stage 2 byte for byte (§SH89). So the native
program is one the released compiler can lead to, and it writes what the same
sources write on node.

`compiler/build_front_end.sh` starts from the last build's `app`, and from
stage 0 only when there is none. This gate is what holds that the way from
stage 0 is still there, and it is kept apart, so that it never touches
`compiler/.geng` or `compiler/app` while other gates run, and so that no stage
reads what another one cached. The copy is the compiler's sources, `std/` and
`internal/`, since the compiler's manifests reach both by relative path.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / ".harness-work" / "stage0"
DEVBOX = ROOT / ".devbox" / "nix" / "profile" / "default" / "bin"
SKIP = shutil.ignore_patterns(".geng", "node_modules", ".harness-work", "geng-native", "out-*")


def stage0_dir() -> Path:
    out = subprocess.run([str(ROOT / "scripts" / "stage0.sh"), "dir"],
                         capture_output=True, text=True, check=True)
    return Path(out.stdout.strip())


def copy_tree(dest: Path) -> Path:
    """The compiler's sources, `std/` and `internal/`, laid out as in the tree."""
    if dest.exists():
        shutil.rmtree(dest)
    compiler = dest / "compiler"
    compiler.mkdir(parents=True)
    for name in ("geng.toml", "geng.lock"):
        shutil.copy2(ROOT / "compiler" / name, compiler / name)
    for name in ("src", "cli", "node", "browse", "browse-node", "stage1", "native"):
        shutil.copytree(ROOT / "compiler" / name, compiler / name, ignore=SKIP)
    for name in ("std", "internal"):
        shutil.copytree(ROOT / name, dest / name, ignore=SKIP, symlinks=True)
    # Stage 1 is built without `geng doc --browse`, whose packages stage 0 does
    # not have (m4-self-host.md §SH79).
    subprocess.run([str(ROOT / "compiler" / "scripts" / "stage1.sh"), str(compiler)], check=True)
    return compiler


def build(n: str, command: list[str], env: dict[str, str], cwd: Path) -> tuple[bool, str]:
    """One stage, cold: no project cache and an empty home."""
    shutil.rmtree(cwd / ".geng", ignore_errors=True)
    home = WORK / f"home{n}"
    shutil.rmtree(home, ignore_errors=True)
    home.mkdir(parents=True)
    env = {**env, "GENG_HOME": str(home), "NO_COLOR": "1"}
    log = WORK / f"stage{n}.log"
    start = time.monotonic()
    with open(log, "w") as out:
        p = subprocess.Popen(command, cwd=cwd, env=env, stdout=out, stderr=subprocess.STDOUT)
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
    wall = time.monotonic() - start
    # ru_maxrss is in KiB on Linux.
    cost = f"{wall:.1f} s, {usage.ru_maxrss / 1024 / 1024:.2f} GiB"
    if p.returncode != 0:
        tail = log.read_text(errors="replace").replace("\r", "\n").strip().splitlines()[-20:]
        return False, f"exit {p.returncode} ({cost}); the end of {log}:\n    " + "\n    ".join(tail)
    return True, cost


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    stage0 = stage0_dir()
    check = subprocess.run([str(ROOT / "scripts" / "stage0.sh"), "check", str(stage0)])
    if check.returncode != 0:
        print("stage0: FAIL, no pinned stage 0")
        return 1
    version = (stage0 / "lib" / "geng" / "VERSION").read_text().strip()

    WORK.mkdir(parents=True, exist_ok=True)
    compiler = copy_tree(WORK / "tree")
    base = {k: v for k, v in os.environ.items()
            if k not in ("GENG_BIN", "GENG_STD", "GENG_HELP", "GENG_BOOTSTRAP", "GENG_HOME")}
    base["PATH"] = f"{DEVBOX}{os.pathsep}{base.get('PATH', '')}"
    tree = {**base, "GENG_BIN": str(ROOT / "compiler" / "geng"), "GENG_STD": str(WORK / "tree" / "std")}
    tree["GENG_C_PARTS"] = "8"
    node, native = compiler, compiler / "native"

    # Each stage's builds: a name, who builds, the command, where. Those of one
    # stage run at once, each in a project and a home of its own.
    stages = [
        [("1", f"Geng {version}", str(stage0 / "bin" / "geng"), base, compiler / "stage1")],
        [("2", "stage 1", str(WORK / "stage1"), tree, native), ("2-node", "stage 1", str(WORK / "stage1"), tree, node)],
        [("3", "stage 2", str(WORK / "stage2"), tree, native), ("3-node", "stage 2", str(WORK / "stage2"), tree, node)],
    ]
    for stage in stages:
        with ThreadPoolExecutor() as pool:
            made = []
            for n, by, command, env, cwd in stage:
                out = WORK / f"stage{n}"
                out.unlink(missing_ok=True)
                made.append((n, by, out, pool.submit(build, n, [command, "make", "Main", f"--output={out}"], env, cwd)))
        for n, by, out, built in made:
            ok, said = built.result()
            print(f"stage {n}, built by {by}: {said}")
            if not ok:
                print(f"stage0: FAIL, stage {n} did not build")
                return 1
            print(f"  {digest(out)}")

    for kind in ("", "-node"):
        if (WORK / f"stage2{kind}").read_bytes() != (WORK / f"stage3{kind}").read_bytes():
            print(f"stage0: FAIL, stage 3{kind} is not stage 2{kind} byte for byte")
            return 1
    print(f"stage0: PASS, built from Geng {version}, stage 3 is stage 2 byte for byte, natively and for node")
    return 0


if __name__ == "__main__":
    sys.exit(main())
