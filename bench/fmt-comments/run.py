#!/usr/bin/env python3
"""The formatter on many comments (`docs/m3-comments.md`).

    ./run.py build                         the native and node formatter drivers, over the vendored checkouts
    ./run.py run [--shapes S,...] [--sizes N,...] [--targets native,node] [--env K=V]

`build` builds `bench/native-fmt`'s two drivers as `bench/sweep`'s
`build_fmt` does, into `.harness-work/fmt-comments/<target>`. `run` writes
each shape at each size (`shapes.py`) and formats it with each driver in a
scope capped at 4 GB, natively under `perf stat -e instructions:u`, and
prints a row per point: instructions, seconds and peak resident kB. With
`--env GENG_NURSERY_STATS=FILE` and the like, the variable reaches the
program. Never run two at once.
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "bench" / "sweep"))
sys.path.insert(0, str(HERE))
import sweep  # noqa: E402
import shapes  # noqa: E402

WORK = REPO / ".harness-work" / "fmt-comments"
PEAK = REPO / "harness" / "peak-resident.py"


def build(target: str) -> None:
    t = sweep.run.TARGETS[sweep.TARGETS[target]]
    probe = next(p for p in sweep.load_probes() if p.family == "source" and p.name == "comments")
    dest = WORK / target
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(sweep.FMT / "src", dest / "src")
    shutil.copyfile(sweep.FMT / target / "Main.geng", dest / "src" / "Main.geng")
    t.write_manifest(dest, sweep.fmt_packages(probe))
    env = sweep.native_env(dest / "cc.log") if target == "native" else t.env()
    sweep.sh(t.gren() + ["make", "Main", "--output=program"], dest, env)
    print(dest / "program")


def program(target: str) -> list[str]:
    if target == "native":
        return [str(WORK / "native" / "program")]
    return [str(sweep.run.devbox_bin() / "node"), str(WORK / "node" / "program")]


def measure(target: str, where: Path, env: dict[str, str]) -> str:
    perf, peak = WORK / f"perf.{os.getpid()}", WORK / f"rss.{os.getpid()}"
    for p in (perf, peak):
        p.unlink(missing_ok=True)
    counted = ["perf", "stat", "-x,", "-e", "instructions:u", "-o", str(perf), "--"] if target == "native" else []
    cmd = sweep.capped([sys.executable, "-I", str(PEAK), str(peak), *counted, *program(target), str(where)], "4G")
    start = time.perf_counter()
    done = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **env})
    seconds = time.perf_counter() - start
    instructions = next((l.split(",")[0] for l in perf.read_text().splitlines() if "instructions" in l), "") if perf.exists() else ""
    rss = peak.read_text().strip() if peak.exists() else ""
    report = done.stdout.strip().splitlines()[0] if done.returncode == 0 and done.stdout else f"failed {done.returncode}: {done.stderr.strip()[-200:]}"
    return f"{instructions}\t{seconds:.2f}\t{rss}\t{report}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "run"])
    ap.add_argument("--shapes", default=",".join(shapes.SHAPES))
    ap.add_argument("--sizes", default="1000,4000,16000")
    ap.add_argument("--targets", default="native,node")
    ap.add_argument("--env", action="append", default=[])
    a = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    targets = a.targets.split(",")
    if a.command == "build":
        sweep.TOOLCHAIN = sweep.toolchain()
        for t in targets:
            build(t)
        return
    env = dict(e.split("=", 1) for e in a.env)
    print("shape\tsize\ttarget\tinstructions\tseconds\trss_kb\treport")
    for s in a.shapes.split(","):
        for n in (int(x) for x in a.sizes.split(",")):
            where = WORK / "inputs" / s / str(n)
            where.mkdir(parents=True, exist_ok=True)
            (where / "Probe.geng").write_text(shapes.SHAPES[s](n))
            for t in targets:
                print(f"{s}\t{n}\t{t}\t{measure(t, where, env)}", flush=True)


if __name__ == "__main__":
    main()
