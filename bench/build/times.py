#!/usr/bin/env python3
"""Cold and warm builds of `compiler/` and puritty, by the binary and by the
builder in Geng on node and natively (geng-lang `docs/m4-self-host.md`
§SH52, P4 step 4.5).

Reads what `./run.py --puritty CHECKOUT --compiler` captured, builds the
drivers again as it does, and runs nothing it did not: the binary is given the command the
command line gave it, on its input in the project's directory with the
same `GENG_HOME`, as the command line runs it (the binary takes no
arguments, and with the output `null` it stops once the build is done,
`terminal/Make.hs`; it then refuses for want of the command line's
ownership check, which comes after the build). The drivers build the same capture, the dependencies
and then the project, as `run.py` does.

A cold build starts with no cache: the binary's `GENG_HOME` and the
project's `.geng/` removed, the driver's `<home>-geng/` and `geng-cache/`.
A warm build follows a cold one with nothing changed. Each is run
`--runs` times (default 3) and the median wall time of the process is
printed, the driver's own count of its dependencies and its project
beside it, which leaves out its start and the command's decoding.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_bench():
    spec = importlib.util.spec_from_file_location("bench_build_run", HERE / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bench = load_bench()
run = bench.run
docs = bench.docs

PROJECTS = {
    # name: the cache below the project, or the workspace's for a member
    "compiler": lambda project: [project / ".geng"],
    "puritty": lambda project: [project / ".geng", project.parent.parent / ".geng"],
}


def inside_work(path: Path) -> Path:
    """`path`, which is about to be removed, if it is below the bench's
    directory; nothing else is ever removed."""
    resolved = path.resolve()
    if bench.WORK.resolve() not in resolved.parents:
        sys.exit(f"!! refusing to remove {path}: not below {bench.WORK}")
    return resolved


def clear(paths: list[Path]) -> None:
    for path in paths:
        shutil.rmtree(inside_work(path), ignore_errors=True)


def binary(name: str, command: Path, project: Path, home: Path, memory: str) -> float:
    """One build by the binary: its wall time in seconds."""
    env = {**docs.env(), "GENG_HOME": str(run.geng_home(home))}
    with command.open("rb") as given:
        started = time.monotonic()
        done = subprocess.run(
            bench.capped([str(docs.FORK / "geng")], memory), stdin=given, cwd=project, env=env, capture_output=True,
        )
        took = time.monotonic() - started
    # Run without the command line, the binary refuses to go on past the
    # build, which is done by then: its ownership check is the command
    # line's (`OWNERSHIP NOT CHECKED`), and a `null` output has nothing after.
    finished = b"Success!" in done.stdout and b"OWNERSHIP NOT CHECKED" in done.stderr
    if done.returncode != 0 and not finished:
        sys.exit(f"!! the binary's build of {name}: {done.stdout[-600:]!r}{done.stderr[-600:]!r}")
    return took


def driver(kind: str, path: Path, where: Path, command: Path, out: str) -> tuple[float, int, int]:
    """One build by `kind`'s driver: its wall time, and its own milliseconds
    for the dependencies and the project."""
    listing = bench.WORK / "out" / kind / "times.txt"
    listing.parent.mkdir(parents=True, exist_ok=True)
    listing.write_text(f"{where}\t{command}\t{out}\ttime\n")
    (where / out).mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    done = subprocess.run(
        bench.capped(bench.driver_cmd(kind, path), "28G"),
        env={**os.environ, "BUILD_LIST": str(listing), "BUILD_MODE": "build"}, capture_output=True, text=True,
    )
    took = time.monotonic() - started
    if done.returncode != 0:
        sys.exit(f"!! the {kind} driver's build of {where.name}: {done.stdout[-600:]}{done.stderr[-600:]}")
    counts = dict(line.split(" ", 1) for line in (where / out / "build.txt").read_text().splitlines() if line.startswith(("deps ", "ms ")))
    return took, int(counts["deps"]), int(counts["ms"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--native", action="store_true", help="time the native driver too")
    parser.add_argument("--only", nargs="*", default=list(PROJECTS), choices=list(PROJECTS))
    args = parser.parse_args()
    drivers = bench.build(args.native)
    print(f"{'project':<10} {'who':<8} {'build':<5} {'wall':>8} {'deps':>8} {'project':>8}")
    for name in args.only:
        where = bench.CAPTURES / name
        command = bench.last_command(where)
        project = Path(bench.json.loads(command.open().readline())["project-path"])
        home = Path((where / "home.txt").read_text().strip())
        caches = PROJECTS[name](project)
        memory = "28G" if name == "puritty" else "16G"
        cold, warm = [], []
        for _ in range(args.runs):
            clear([home, *caches])
            cold.append(binary(name, command, project, home, memory))
            warm.append(binary(name, command, project, home, memory))
        print(f"{name:<10} {'binary':<8} {'cold':<5} {statistics.median(cold):>7.2f}s")
        print(f"{name:<10} {'binary':<8} {'warm':<5} {statistics.median(warm):>7.2f}s")
        for kind, path in drivers.items():
            results = {"cold": [], "warm": []}
            for _ in range(args.runs):
                clear([Path(str(home) + "-geng"), where / "geng-cache"])
                results["cold"].append(driver(kind, path, where, command, "times/cold"))
                results["warm"].append(driver(kind, path, where, command, "times/warm"))
            for build, runs in results.items():
                wall = statistics.median(r[0] for r in runs)
                deps = statistics.median(r[1] for r in runs) / 1000
                own = statistics.median(r[2] for r in runs) / 1000
                print(f"{name:<10} {kind:<8} {build:<5} {wall:>7.2f}s {deps:>7.2f}s {own:>7.2f}s")
            warm_built = [line for line in (where / "times/warm/build.txt").read_text().splitlines() if line.endswith((" new", " same"))]
            if warm_built:
                print(f"   !! the {kind} driver's warm build compiled {len(warm_built)} modules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
