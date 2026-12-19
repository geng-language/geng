#!/usr/bin/env python3
"""docs/m4-self-host.md §SH14: the JavaScript backend ported to Geng, against
the Haskell's, over the corpus (Dnene188).

    ./run.py [--jobs N] [--keep] [--only KIND/NAME ...] [--stage DIR ...]

1. **Stage.** Every accept case is built by the tree's compiler for node with
   `GENG_STAGE_WRITE=passed:` naming a directory of the case's own, then
   built again from that directory (`GENG_STAGE_READ`), which emits the
   JavaScript and, under `GENG_DUMP_LINK_ORDER`, the link order. Both builds
   read the same files the Geng side will, so a difference is the backend's.
2. **Order.** `node/Main.geng` reads each stage directory, links it with
   `Geng.Core.Link`, and writes `linkOrder` a name a line. It has to be the
   Haskell's, byte for byte; a difference is printed as the case and the
   first line that differs, and the run exits 1.

`--keep` reuses the stages of an earlier run, for work on the Geng side only.
`--stage DIR` checks only the given stage directories, each with an
`order.txt` the Haskell wrote beside it. Every build and run is in an 8 GB
scope.
"""

import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-js"
STAGES = WORK / "stages"
OUT = WORK / "out"
PACKAGES = {
    "github.com/geng-language/core-wire": run.WIRE_PKG,
}


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


# STAGE


def stage(jobs: int, only: list[str]) -> None:
    shutil.rmtree(STAGES, ignore_errors=True)
    home = WORK / "home"
    shutil.rmtree(home, ignore_errors=True)
    os.environ["GENG_HOME"] = str(run.geng_home(home))
    run.WORK = WORK / "corpus"
    target = run.TARGETS["geng-hs"]
    cases = [
        c
        for c in run.load_cases(["accept"])
        if (not only or c.id in only) and all(f in target.features for f in c.requires)
    ]
    workers = max(1, min(jobs, len(cases)))
    pool = [run.Workspace(target, i, root=WORK / "corpus") for i in range(workers)]
    free = list(pool)

    def one(case: run.Case) -> str:
        ws = free.pop()
        try:
            here = run.PackagesWorkspace(target, case) if case.packages or case.dependencies or case.application else ws
            here.stage(case)
            where = STAGES / case.kind / case.name
            where.mkdir(parents=True)
            base = case.meta.get("build-env") or {}
            try:
                built = here.compile(case.entry_module, str(where / "out.js"), 600, {**base, "GENG_STAGE_WRITE": f"passed:{where}"})
                if built.proc.returncode != 0:
                    shutil.rmtree(where)
                    return ""
                built = here.compile(
                    case.entry_module,
                    str(where / "out.js"),
                    600,
                    {**base, "GENG_STAGE_READ": f"passed:{where}", "GENG_DUMP_LINK_ORDER": str(where / "order.txt")},
                )
                if built.proc.returncode != 0:
                    return f"{case.id}: built to the stage and not from it:\n{built.proc.stdout}{built.proc.stderr}"
            except subprocess.TimeoutExpired:
                return f"{case.id}: timed out"
            return ""
        finally:
            free.append(ws)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        problems = [p for p in ex.map(one, cases) if p]
    for p in problems:
        print(f"!! {p}")
    print(f"staged {len(stage_dirs())} of {len(cases)} cases")


def stage_dirs() -> list[Path]:
    return sorted(p.parent for p in STAGES.rglob("order.txt"))


# THE DRIVER


def project(name: str, driver: str, target: run.Target) -> Path:
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    shutil.copyfile(HERE / driver / "Main.geng", where / "src" / "Main.geng")
    target.write_manifest(where, PACKAGES)
    return where


def build() -> list[str]:
    os.environ.pop("GENG_HOME", None)
    js = run.TARGETS["geng-hs"]
    node = project("node", "node", js)
    sh(js.gren() + ["make", "Main", "--output=js"], node, js.env())
    # The stack D645's worker gives the compiler's pure work on node: the
    # backend recurses once for each level of the Core it reads.
    return [
        "sh",
        "-c",
        f'ulimit -s 1048576 && exec "{run.devbox_bin() / "node"}" --stack-size=1000000 --max-old-space-size=16384 "{node / "js"}"',
    ]


# COMPARE


def first_difference(a: Path, b: Path) -> str:
    left = a.read_text().splitlines()
    right = b.read_text().splitlines()
    for i, (x, y) in enumerate(zip(left, right)):
        if x != y:
            return f"line {i + 1}: haskell {x!r}, geng {y!r}"
    return f"haskell has {len(left)} lines, geng {len(right)}"


def order(cmd: list[str], dirs: list[Path]) -> list[str]:
    def one(source: Path) -> str:
        out = OUT / source.relative_to(STAGES) if source.is_relative_to(STAGES) else OUT / source.name
        out.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, "JS_IN": str(source), "JS_ORDER": str(out / "order.txt")}
        done = subprocess.run(capped(cmd), env=env, capture_output=True, text=True)
        if done.returncode != 0:
            return f"{source}: the driver failed:\n{done.stdout}{done.stderr}"
        if (source / "order.txt").read_bytes() != (out / "order.txt").read_bytes():
            return f"{source}: {first_difference(source / 'order.txt', out / 'order.txt')}"
        return ""

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        return [p for p in ex.map(one, dirs) if p]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--only", nargs="*", default=[])
    parser.add_argument("--stage", nargs="*", default=[])
    args = parser.parse_args()

    if args.stage:
        dirs = [Path(d).resolve() for d in args.stage]
    else:
        if not args.keep:
            stage(args.jobs, args.only)
        dirs = stage_dirs()
    cmd = build()
    differ = order(cmd, dirs)
    for d in differ:
        print(f"!! {d}")
    print(f"order: {len(dirs) - len(differ)} of {len(dirs)} the same")
    sys.exit(1 if differ else 0)


if __name__ == "__main__":
    main()
