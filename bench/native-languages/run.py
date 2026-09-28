#!/usr/bin/env python3
"""docs/m3-native.md §NA14's micro half: `bench/js-languages`' workloads, the
same Geng source, built natively by `geng make` and timed beside the same
program on node and on the BEAM, hand-written C (`plain/ref.c`, the ceiling)
and Go (`plain/ref.go`, the peer).

    ./run.py [--runs N] [--only COLUMN,...]

A round is (best wall time - best wall time of Base) / 20, as `bench/js-languages`
takes it, so startup and building the text are not in it. Every column's
answers are checked against `ref.c`'s before anything is timed. Every run is in
a 4 GB scope (the BEAM has no stack limit).

The native build is `geng make`'s own: clang at -O2 with D490's flags. `gcc`
is the same with `GENG_CC=gcc`. Go is `/home/gram/bin/go` or whatever `go` is
on `PATH`; it is not in devbox.
"""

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

SOURCE = REPO / "bench" / "js-languages" / "geng" / "src"
WORK = REPO / ".harness-work" / "bench-native"
WORKLOADS = ["Base", "Fib", "MapSum", "SplitCount", "WordCount"]
ROUNDS = 20
COLUMNS = ["c", "gcc", "node", "beam", "ref.c", "go"]


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> None:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")


def project(name: str, target: run.Target) -> Path:
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(SOURCE, where / "src")
    target.write_manifest(where)
    return where


def build(columns: list[str]) -> dict[str, callable]:
    """Build every column asked for; answer, per column, the command that runs
    a workload."""
    cmds = {}
    native = run.TARGETS["geng-c"]
    for column, cc in (("c", "clang"), ("gcc", "gcc")):
        if column not in columns:
            continue
        where = project(column, native)
        env = {**native.env(), "GENG_CC": str(run.devbox_bin() / cc), "GENG_CFLAGS": " ".join(run.c_boehm())}
        env.pop("GENG_MONO_STRICT")
        for w in WORKLOADS:
            sh(native.gren() + ["make", w, f"--output={w}"], where, env)
        cmds[column] = lambda w, where=where: [str(where / w)]
    if "node" in columns:
        js = run.TARGETS["geng-hs"]
        where = project("node", js)
        for w in WORKLOADS:
            sh(js.gren() + ["make", w, f"--output={w}"], where, js.env())
        cmds["node"] = lambda w, where=where: [str(run.devbox_bin() / "node"), str(where / w)]
    if "beam" in columns:
        beam = run.TARGETS["geng-beam"]
        where = project("beam", beam)
        for w in WORKLOADS:
            sh(beam.gren() + ["make", w, f"--output={w}"], where, beam.env())
        cmds["beam"] = lambda w, where=where: [str(where / w)]
    if "ref.c" in columns:
        exe = WORK / "ref-c"
        sh(
            [str(run.devbox_bin() / "clang"), "-O2", "-o", str(exe), str(HERE / "plain" / "ref.c")],
            HERE,
            {**os.environ, **run.c_env()},
        )
        cmds["ref.c"] = lambda w: [str(exe), w]
    if "go" in columns:
        exe = WORK / "ref-go"
        go = shutil.which("go") or "/home/gram/bin/go"
        sh([go, "build", "-o", str(exe), str(HERE / "plain" / "ref.go")], HERE)
        cmds["go"] = lambda w: [str(exe), w]
    return cmds


def env_for(column: str) -> dict[str, str]:
    """The BEAM's escript finds `escript` on `PATH`, by its shebang."""
    return run.TARGETS["geng-beam"].env() if column == "beam" else dict(os.environ)


def answer(cmd: list[str], column: str) -> str:
    return subprocess.run(capped(cmd), capture_output=True, text=True, env=env_for(column)).stdout.strip()


def best(cmd: list[str], column: str, runs: int) -> float:
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        subprocess.run(capped(cmd), capture_output=True, env=env_for(column), check=True)
        times.append(time.perf_counter() - start)
    return min(times)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=7)
    parser.add_argument("--only", help="comma-separated columns, of " + ", ".join(COLUMNS))
    args = parser.parse_args()
    columns = args.only.split(",") if args.only else COLUMNS
    WORK.mkdir(parents=True, exist_ok=True)
    cmds = build(sorted(set(columns) | {"ref.c"}))
    for column in columns:
        for w in WORKLOADS:
            got, want = answer(cmds[column](w), column), answer(cmds["ref.c"](w), "ref.c")
            if got != want:
                sys.exit(f"!! {column} {w} answered {got!r}, ref.c answered {want!r}")
    base = {c: best(cmds[c]("Base"), c, args.runs) for c in columns}
    print(f"{'workload':<11}" + "".join(f"{c:>10}" for c in columns) + "   (ms per round)")
    print(f"{'Base':<11}" + "".join(f"{base[c] * 1000:>10.1f}" for c in columns) + "   (ms, the whole run: start and the text)")
    for w in WORKLOADS[1:]:
        row = [(best(cmds[c](w), c, args.runs) - base[c]) * 1000 / ROUNDS for c in columns]
        print(f"{w:<11}" + "".join(f"{t:>10.1f}" for t in row), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
