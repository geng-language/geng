#!/usr/bin/env python3
"""How steady each count D754 could hand a test is, and whether its steps
tell a linear loop from a quadratic one (docs/m3-cost.md §CO12).

    systemd-run --user --scope -p MemoryMax=24G python3 bench/cost/noise.py [--reps 10] [--out F.tsv]

Each point is one of `library/core-loops`' series at a size, run `--reps`
times on each target from the sweep's own builds. What is read, per run:

- the child's CPU time, user and system, from `getrusage(RUSAGE_CHILDREN)`
  around it: what `clock_gettime(CLOCK_PROCESS_CPUTIME_ID)` natively and
  `process.cpuUsage()` on node would answer from inside, read from outside;
- on the BEAM, the reductions `erlang:statistics(reductions)` counts over the
  run, from an `erl` that loads the build's modules and calls
  `geng_main:run/2` between two reads, and that `erl`'s CPU time;
- the wall clock, for comparison.

Run the whole script in one capped scope rather than each program in its
own: a program `systemd-run` starts is not this script's child, and its
CPU time would not reach `getrusage`.
"""

from __future__ import annotations

import argparse
import os
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "bench" / "sweep"))
sys.path.insert(0, str(REPO / "harness"))
import sweep  # noqa: E402

PROBE = "core-loops"
# A linear series and a quadratic one per target, at three sizes ×4 apart.
POINTS = {
    "native": [("builder-set", [16000, 64000, 256000]), ("array-set", [4000, 16000, 64000]), ("dict-count", [4000, 16000, 64000])],
    "node": [("builder-set", [16000, 64000, 256000]), ("array-set", [4000, 16000, 64000]), ("dict-count", [4000, 16000, 64000])],
    "beam": [("builder-set", [16000, 64000, 256000]), ("array-set", [16000, 64000, 256000]), ("dict-count", [1000, 4000, 16000])],
}

# Sizes past start-up: natively and on node a point of 0.1-1 s.
LARGE = {
    "native": [("builder-set", [1024000, 4096000, 16384000]), ("array-set", [16000, 64000, 128000])],
    "node": [("builder-set", [256000, 1024000, 4096000]), ("array-set", [8000, 16000, 32000])],
}


def cpu_of(cmd: list[str], env: dict[str, str]) -> tuple[float, float, str]:
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.perf_counter()
    done = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=600)
    wall = time.perf_counter() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    if done.returncode != 0:
        raise RuntimeError(f"{cmd}: exit {done.returncode}: {done.stderr[-400:]}")
    return cpu, wall, done.stdout


def beam_cmd(program: Path, args: list[str]) -> list[str]:
    ebin = program.parent / "program.otp" / "ebin"
    quoted = ", ".join(f'"{a}"' for a in args)
    script = (
        "{R0, _} = erlang:statistics(reductions), "
        f"Code = geng_main:run([{quoted}], undefined), "
        "{R1, _} = erlang:statistics(reductions), "
        'io:format(standard_error, "reductions ~p~n", [R1 - R0]), '
        "erlang:halt(Code)."
    )
    return [str(sweep.run.devbox_bin() / "erl"), "-noshell", "-pa", str(ebin), "-eval", script]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--out", default=str(REPO / "bench" / "cost" / "results" / "noise.tsv"))
    ap.add_argument("--load", type=int, default=0, help="busy loops to run beside the points")
    ap.add_argument("--large", action="store_true", help="sizes where a point takes 0.1-1 s natively and on node")
    args = ap.parse_args()
    probe = next(p for p in sweep.load_probes() if p.name == PROBE)
    points = LARGE if args.large else POINTS
    hogs = [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range(args.load)]
    sweep.TOOLCHAIN = sweep.toolchain()
    env = {**os.environ}
    env["PATH"] = f"{sweep.run.devbox_bin()}{os.pathsep}{env.get('PATH', '')}"
    rows = ["target\tseries\tsize\trep\tcpu\twall\treductions"]
    for target, series in points.items():
        cmd = sweep.build_program(probe, target)
        tenv = {**env, **sweep.run.TARGETS[sweep.TARGETS[target]].env()}
        for op, sizes in series:
            for size in sizes:
                for rep in range(args.reps):
                    point = sweep.series_args({"OP": op})[1:] + [str(size)]
                    reductions = ""
                    if target == "beam":
                        before = resource.getrusage(resource.RUSAGE_CHILDREN)
                        start = time.perf_counter()
                        done = subprocess.run(beam_cmd(Path(cmd[-1]), ["@sweep", *point]), env=tenv, capture_output=True, text=True, timeout=600)
                        wall = time.perf_counter() - start
                        after = resource.getrusage(resource.RUSAGE_CHILDREN)
                        cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
                        if done.returncode != 0:
                            raise RuntimeError(done.stderr[-400:])
                        reductions = done.stderr.split("reductions ")[1].split()[0]
                    else:
                        cpu, wall, _ = cpu_of(cmd + ["@sweep", *point], tenv)
                    rows.append(f"{target}\tOP={op}\t{size}\t{rep}\t{cpu:.4f}\t{wall:.4f}\t{reductions}")
                    print(rows[-1], flush=True)
    for h in hogs:
        h.kill()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(rows) + "\n")
    report(rows[1:])
    return 0


def report(rows: list[str]) -> None:
    """Each count's spread at each point, and the steps of its medians."""
    by: dict[tuple[str, str], dict[int, dict[str, list[float]]]] = {}
    for r in rows:
        target, series, size, _, cpu, wall, red = r.split("\t")
        d = by.setdefault((target, series), {}).setdefault(int(size), {"cpu": [], "wall": [], "reductions": []})
        d["cpu"].append(float(cpu))
        d["wall"].append(float(wall))
        if red:
            d["reductions"].append(float(red))
    for (target, series), sizes in sorted(by.items()):
        for count in ("cpu", "wall", "reductions"):
            if not sizes[min(sizes)][count]:
                continue
            meds = []
            spreads = []
            for size in sorted(sizes):
                xs = sizes[size][count]
                m = statistics.median(xs)
                meds.append(m)
                spreads.append(f"{100 * (max(xs) - min(xs)) / m:.1f}%")
            steps = [f"{b / a:.1f}" for a, b in zip(meds, meds[1:])]
            print(f"{target:6} {series:18} {count:10} spread {' '.join(spreads):24} steps {' '.join(steps)}")


if __name__ == "__main__":
    sys.exit(main())
