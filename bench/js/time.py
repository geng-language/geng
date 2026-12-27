#!/usr/bin/env python3
"""docs/m4-self-host.md §SH18: P2 step 4, the JavaScript backend in Geng
measured against the binary's.

    ./time.py [--runs N] [--keep] [--skip-cold]

1. **The front end's stage.** `compiler/`'s Main is built to a `passed`
   stage once, then emitted from it as a bare `.js` and as a Node script with
   a source map: by the binary (`GENG_STAGE_READ`, `GENG_JS_BACKEND=binary`),
   timed alone through a `GENG_BIN` wrapper and with node starting the front
   end around it; and by `bench/js`'s drivers, the Geng backend on node and
   natively, each printing its phases (`JS_TIMES`). Each driver's file has to
   be the binary's, where the binary writes one (it is killed at 8 GB
   writing the map, §SH16).
2. **A build of `compiler/`**, through the front end, with the hand-off
   (the Geng backend on the worker) and with `GENG_JS_BACKEND=binary`:
   warm in a copy of the tree, nothing changed since the last build, and
   cold in that copy, with an empty `.geng` and `GENG_HOME`, as §SH5 measured.
   Both ways write the same `app`, which is checked.

Every number is the best of `--runs` (3), each run under `systemd-run
MemoryMax=8G`, wall seconds, user CPU seconds and the peak RSS of the
largest process.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402
import stage0  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("benchjs", HERE / "run.py")
benchjs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(benchjs)

WORK = REPO / ".harness-work" / "bench-js-time"
COMPILER = REPO / "compiler"
DEVBOX = run.devbox_bin()


def capped(cmd: list[str], gb: int = 8) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={gb}G", "-p", "MemorySwapMax=0", *cmd]


class Cost:
    def __init__(self, wall: float, user: float, rss_gb: float, code: int, out: str):
        self.wall, self.user, self.rss_gb, self.code, self.out = wall, user, rss_gb, code, out

    def __str__(self) -> str:
        return f"{self.wall:6.2f} s  {self.user:6.2f} s user  {self.rss_gb:5.2f} GB"


def measure(cmd: list[str], env: dict[str, str], cwd: Path, gb: int = 8) -> Cost:
    start = time.monotonic()
    p = subprocess.Popen(capped(cmd, gb), cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = p.stdout.read().decode(errors="replace")
    _, status, usage = os.wait4(p.pid, 0)
    return Cost(time.monotonic() - start, usage.ru_utime, usage.ru_maxrss / 1024 / 1024, os.waitstatus_to_exitcode(status), out)


def best(costs: list[Cost]) -> Cost:
    return min(costs, key=lambda c: c.wall)


def front_end(cwd: Path, output: str, flags: list[str], env: dict[str, str]) -> list[str]:
    return ["node", str(COMPILER / "app"), "make", "Main", f"--output={output}", *flags]


def base_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GENG_")}
    env.update({"PATH": f"{DEVBOX}{os.pathsep}{env.get('PATH', '')}", "GENG_BIN": str(COMPILER / "geng"),
                "GENG_STD": str(REPO / "std"), "NO_COLOR": "1", "GENG_FRONT": "binary"})  # fmt: skip
    return env


# THE FRONT END'S STAGE


VARIANTS = [("bare", "out.js", []), ("node-map", "app", ["--sourcemaps"])]


def stage_front_end(where: Path) -> None:
    shutil.rmtree(where, ignore_errors=True)
    (where / "stage").mkdir(parents=True)
    env = {**base_env(), "GENG_STAGE_WRITE": f"passed:{where / 'stage'}"}
    done = measure(front_end(COMPILER, str(where / "unused.js"), [], env), env, COMPILER, 24)
    if done.code != 0:
        sys.exit(f"!! the front end did not stage:\n{done.out}")


def binary_runs(where: Path, runs: int) -> dict[str, dict[str, Cost]]:
    """The binary from the stage, each variant: its own cost (a `GENG_BIN`
    wrapper), and the front end's command around it."""
    wrapper = where / "geng-timed"
    wrapper.write_text(f'#!/bin/sh\nexec /usr/bin/time -f "%e %U %M %x" -a -o "$GENG_TIMES" "{COMPILER / "geng"}" "$@"\n')
    wrapper.chmod(0o755)
    costs: dict[str, dict[str, Cost]] = {}
    for name, output, flags in VARIANTS:
        d = where / name
        d.mkdir(exist_ok=True)
        times = d / "binary-times.txt"
        times.unlink(missing_ok=True)
        whole = []
        for _ in range(runs):
            env = {**base_env(), "GENG_BIN": str(wrapper), "GENG_TIMES": str(times), "GENG_JS_BACKEND": "binary",
                   "GENG_STAGE_READ": f"passed:{where / 'stage'}", "GENG_DUMP_JS_REQUEST": str(d / "request")}  # fmt: skip
            whole.append(measure(front_end(COMPILER, str(d / output), flags, env), env, COMPILER))
            if name == "node-map":
                break  # killed at 8 GB, so once is enough
        alone = []
        for line in times.read_text().splitlines():
            parts = line.split()
            if len(parts) == 4 and parts[3].lstrip("-").isdigit():
                alone.append(Cost(float(parts[0]), float(parts[1]), int(parts[2]) / 1024 / 1024, int(parts[3]), ""))
            elif parts and parts[0] == "Command":
                alone.append(Cost(float("nan"), float("nan"), float("nan"), -9, line))
        costs[name] = {"binary, alone": best([c for c in alone if c.code == 0] or alone), "binary, from node": best(whole)}
    return costs


def driver_runs(where: Path, drivers: dict[str, list[str]], runs: int) -> tuple[dict[str, dict[str, Cost]], list[str]]:
    costs: dict[str, dict[str, Cost]] = {}
    problems = []
    for name, output, _ in VARIANTS:
        d = where / name
        costs[name] = {}
        for driver, cmd in drivers.items():
            out = where / "out" / driver / name
            out.mkdir(parents=True, exist_ok=True)
            env = {**os.environ, "JS_IN": str(where / "stage"), "JS_ORDER": str(out / "order.txt"), "JS_OUT": str(out / output),
                   "JS_REQUEST": str(d / "request"), "JS_TIMES": "1"}  # fmt: skip
            got = [measure(cmd, env, where) for _ in range(runs)]
            if any(c.code != 0 for c in got):
                problems.append(f"{driver} {name}: exited {[c.code for c in got]}\n{got[-1].out}")
                continue
            costs[name][driver] = best(got)
            theirs = d / output
            if theirs.exists() and name == "bare" and theirs.read_bytes() != (out / output).read_bytes():
                problems.append(f"{driver} {name}: not the binary's file")
            costs[name][driver + ", size"] = Cost((out / output).stat().st_size, 0, 0, 0, "")
    return costs, problems


# A BUILD OF compiler/


def builds(runs: int, cold: bool) -> tuple[dict[str, dict[str, Cost]], list[str]]:
    tree = WORK / "tree"
    compiler = stage0.copy_tree(tree)
    costs: dict[str, dict[str, Cost]] = {"warm": {}, "cold": {}}
    outputs: dict[str, bytes] = {}
    problems = []
    home = WORK / "home"
    for way, extra in (("hand-off", {}), ("binary", {"GENG_JS_BACKEND": "binary"})):
        env = {**base_env(), "GENG_HOME": str(home), **extra}
        app = WORK / f"app-{way}"
        cmd = front_end(compiler, str(app), [], env)
        # warm: one build to fill the caches, then the measured ones
        measure(cmd, env, compiler, 24)
        warm = [measure(cmd, env, compiler, 24) for _ in range(runs)]
        costs["warm"][way] = best(warm)
        if cold:
            got = []
            for _ in range(runs):
                shutil.rmtree(compiler / ".geng", ignore_errors=True)
                shutil.rmtree(home, ignore_errors=True)
                home.mkdir(parents=True)
                got.append(measure(cmd, env, compiler, 24))
            costs["cold"][way] = best(got)
        if any(c.code != 0 for c in warm):
            problems.append(f"{way}: a build failed\n{warm[-1].out}")
        outputs[way] = app.read_bytes()
    if outputs["hand-off"] != outputs["binary"]:
        problems.append("the two ways wrote different apps")
    return costs, problems


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--keep", action="store_true", help="reuse the front end's stage of an earlier run")
    parser.add_argument("--skip-cold", action="store_true")
    parser.add_argument("--skip-builds", action="store_true")
    args = parser.parse_args()
    where = WORK / "front-end"
    if not args.keep:
        stage_front_end(where)
    drivers = benchjs.build(["node", "native"])
    stage_costs = binary_runs(where, args.runs)
    driven, problems = driver_runs(where, drivers, args.runs)
    print(f"== the front end's stage, {len(list((where / 'stage').glob('*.corepb')))} files, best of {args.runs}")
    for name, _, _ in VARIANTS:
        for who, c in {**stage_costs[name], **driven[name]}.items():
            if who.endswith(", size"):
                print(f"  {name:9} {who:22} {int(c.wall):,} bytes")
            elif c.code != 0:
                print(f"  {name:9} {who:22} killed or failed ({c.code})")
            else:
                phases = next((line for line in c.out.splitlines() if line.startswith("read ")), "")
                print(f"  {name:9} {who:22} {c}  {phases}")
    if not args.skip_builds:
        built, more = builds(args.runs, not args.skip_cold)
        problems += more
        print(f"== a build of compiler/, best of {args.runs}")
        for when, ways in built.items():
            for way, c in ways.items():
                print(f"  {when:5} {way:9} {c}")
    for p in problems:
        print(f"!! {p}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
