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
A warm build follows a cold one with nothing changed. A refused build
follows a warm one with a type error added at the end of `Main`; its wall
time has the report in it, which the driver writes plain, colored and as
JSON, and the plain one must be the binary's. Each is run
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


ERROR = """

refusedByTheBench : Int
refusedByTheBench =
    "not a number"
"""


def refused_command(where: Path, command: Path) -> Path:
    """`command` with a type error at the end of `Main`, and beside the
    capture what the driver reads to print a report (`record_reports`)."""
    asked, *rest = command.read_text().split("\n", 1)
    asked = bench.json.loads(asked)
    asked["sources"]["Main"]["data"] += ERROR
    path = where / "times" / "refused.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([bench.json.dumps(asked), *rest]))
    env = bench.captured_env(command)
    (where / "directories.txt").write_text(env.get("GENG_OWN_PACKAGES", ""))
    (where / "held.txt").write_text("held" if env.get("GENG_REFINE_STAGE") else "")
    return path


def binary(name: str, command: Path, project: Path, home: Path, memory: str, report: Path | None = None) -> float:
    """One build by the binary: its wall time in seconds. With `report`, the
    build is to be refused, and what it says is written there."""
    env = {**docs.env(), **bench.REPORT_MODES["plain"], "GENG_HOME": str(run.geng_home(home))}
    with command.open("rb") as given:
        started = time.monotonic()
        done = subprocess.run(
            bench.capped([str(docs.FORK / "geng")], memory), stdin=given, cwd=project, env=env, capture_output=True,
        )
        took = time.monotonic() - started
    if report:
        if done.returncode == 0 or b"TYPE MISMATCH" not in done.stderr:
            sys.exit(f"!! the binary did not refuse {name}: {done.stdout[-600:]!r}{done.stderr[-600:]!r}")
        report.write_bytes(done.stderr)
        return took
    # Run without the command line, the binary refuses to go on past the
    # build, which is done by then: its ownership check is the command
    # line's (`OWNERSHIP NOT CHECKED`), and a `null` output has nothing after.
    finished = b"Success!" in done.stdout and b"OWNERSHIP NOT CHECKED" in done.stderr
    if done.returncode != 0 and not finished:
        sys.exit(f"!! the binary's build of {name}: {done.stdout[-600:]!r}{done.stderr[-600:]!r}")
    return took


def driver(kind: str, path: Path, where: Path, command: Path, out: str, action: str = "time") -> tuple[float, int, int]:
    """One build by `kind`'s driver: its wall time, and its own milliseconds
    for the dependencies and the project."""
    listing = bench.WORK / "out" / kind / "times.txt"
    listing.parent.mkdir(parents=True, exist_ok=True)
    listing.write_text(f"{where}\t{command}\t{out}\t{action}\n")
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
    print(f"{'project':<10} {'who':<8} {'build':<7} {'wall':>8} {'deps':>8} {'project':>8}")
    for name in args.only:
        where = bench.CAPTURES / name
        command = bench.last_command(where)
        project = Path(bench.json.loads(command.open().readline())["project-path"])
        home = Path((where / "home.txt").read_text().strip())
        caches = PROJECTS[name](project)
        memory = "28G" if name == "puritty" else "16G"
        cold, warm, refused = [], [], []
        broken = refused_command(where, command)
        said = where / "times" / "refused.txt"
        for _ in range(args.runs):
            clear([home, *caches])
            cold.append(binary(name, command, project, home, memory))
            warm.append(binary(name, command, project, home, memory))
            refused.append(binary(name, broken, project, home, memory, said))
        print(f"{name:<10} {'binary':<8} {'cold':<7} {statistics.median(cold):>7.2f}s")
        print(f"{name:<10} {'binary':<8} {'warm':<7} {statistics.median(warm):>7.2f}s")
        print(f"{name:<10} {'binary':<8} {'refused':<7} {statistics.median(refused):>7.2f}s")
        for kind, path in drivers.items():
            results = {"cold": [], "warm": [], "refused": []}
            for _ in range(args.runs):
                clear([Path(str(home) + "-geng"), where / "geng-cache"])
                results["cold"].append(driver(kind, path, where, command, "times/cold"))
                results["warm"].append(driver(kind, path, where, command, "times/warm"))
                results["refused"].append(driver(kind, path, where, broken, "times/refused", "time-report"))
                if (where / "times/refused/report.plain.txt").read_text().strip() != said.read_text().strip():
                    print(f"   !! the {kind} driver's report is not the binary's")
            for build, runs in results.items():
                wall = statistics.median(r[0] for r in runs)
                deps = statistics.median(r[1] for r in runs) / 1000
                own = statistics.median(r[2] for r in runs) / 1000
                print(f"{name:<10} {kind:<8} {build:<7} {wall:>7.2f}s {deps:>7.2f}s {own:>7.2f}s")
            warm_built = [line for line in (where / "times/warm/build.txt").read_text().splitlines() if line.endswith((" new", " same"))]
            if warm_built:
                print(f"   !! the {kind} driver's warm build compiled {len(warm_built)} modules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
