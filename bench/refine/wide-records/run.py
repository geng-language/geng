#!/usr/bin/env python3
"""How the refinement checker's time grows with a record's refined fields
(geng-lang `m4-refine-wrap.md` §WR16, §WR19):

    run.py [--sizes 10,100,300,1000] [--shapes queues,stages,chains,layers] [--timeout S]

For each shape and size, `gen.py` writes the program, the CLI builds it on
node with the stage kept (`bench/refine-build/wrap.sh`), and `driver/check`,
the checker built natively, runs on that stage. A row a program:

- `node_s`: the whole build on node, compile and check, wall seconds, or
  `stack` when the CLI could not read the staged Core on node's stack;
- `native_s`: the native checker, less the time it takes only to read the
  Core (`check --decode`), the median of three;
- the counts `check` prints: goals by verdict, questions, Omega tests, and
  the questions' size in hypotheses and atoms (mean, largest).

`driver/check` is built first if it is missing (delete it after a change
to the checker): `geng make Main` in
`driver/`, which needs the fork built (`devbox run build`). Every build and
run is held under `systemd-run`'s `MemoryMax`.
"""
import argparse
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FORK = REPO / "compiler"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
WORK = REPO / ".harness-work" / "wide-records"
DRIVER = HERE / "driver"
CHECK = DRIVER / "check"
CAP = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=20G"]

sys.path.insert(0, str(HERE))
import gen  # noqa: E402


def env(**extra: str) -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_HOME"] = str(WORK / "home")
    e["GENG_DEP_ERRORS"] = "1"
    e["NO_COLOR"] = "1"
    e["GENG_UNCHECKED_REFINEMENTS"] = "1"
    e.update(extra)
    return e


def build_driver() -> None:
    if CHECK.exists():
        return
    subprocess.run(CAP + ["node", str(FORK / "app"), "make", "Main", "--output=check"], cwd=DRIVER, env=env(), check=True)


def timed(command: list[str], cwd: Path, e: dict[str, str], timeout: float) -> tuple[float, subprocess.CompletedProcess]:
    start = time.monotonic()
    proc = subprocess.run(CAP + command, cwd=cwd, env=e, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL)
    return time.monotonic() - start, proc


def counts(line: str) -> dict[str, str]:
    return dict(part.split("=", 1) for part in line.split())


def measure(shape: str, n: int, timeout: float) -> dict[str, str]:
    out = WORK / f"{shape}-{n}"
    shutil.rmtree(out, ignore_errors=True)
    gen.write(shape, n, out)
    stage = out / "stage"
    e = env(
        GENG_BIN=str(REPO / "bench" / "refine-build" / "wrap.sh"),
        REAL_GENG_BIN=str(FORK / "geng"),
        GENG_FRONT="binary",
        PROBE_LOG=str(out / "probe.log"),
        KEEP_STAGE=str(stage),
        GENG_REFINE_REPORT=str(out / "report.txt"),
    )
    row = {"shape": shape, "fields": str(n)}
    try:
        node_s, proc = timed(["node", str(FORK / "app"), "make", "Main", "--output=out.js"], out, e, timeout)
    except subprocess.TimeoutExpired:
        return {**row, "node_s": f">{timeout:.0f}"}
    files = sorted(str(p) for p in stage.glob("*.corepb"))
    if proc.returncode != 0:
        text = (proc.stdout + proc.stderr).decode("utf-8", "replace")
        sys.stderr.write(f"{shape} {n}: the node build failed\n{text}\n")
        # a CLI from before the checker ran on its worker (§WR17) read the
        # stage on node's own stack, which a step of some hundreds of
        # bindings exhausts; the stage is still kept, and the native checker
        # can read it
        row["node_s"] = "stack" if "StackExhausted" in text else "failed"
        if not files:
            return row
    else:
        row["node_s"] = f"{node_s:.2f}"
    decode = statistics.median(timed([str(CHECK), "--decode", *files], out, env(), timeout)[0] for _ in range(3))
    runs = []
    for _ in range(3):
        try:
            seconds, proc = timed([str(CHECK), *files], out, env(), timeout)
        except subprocess.TimeoutExpired:
            return {**row, "native_s": f">{timeout:.0f}"}
        runs.append(seconds)
    row["native_s"] = f"{max(0.0, statistics.median(runs) - decode):.2f}"
    row.update(counts(proc.stdout.decode().strip()))
    return row


COLUMNS = ["shape", "fields", "node_s", "native_s", "goals", "proved", "refuted", "undecided", "queries", "tests", "tests_max", "hyp_mean", "hyp_max", "atoms_mean", "atoms_max"]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--sizes", default="10,100,300,1000")
    p.add_argument("--shapes", default=",".join(gen.SHAPES))
    p.add_argument("--timeout", type=float, default=900)
    a = p.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    build_driver()
    print("\t".join(COLUMNS), flush=True)
    for shape in a.shapes.split(","):
        for n in (int(s) for s in a.sizes.split(",")):
            row = measure(shape, n, a.timeout)
            print("\t".join(row.get(c, "") for c in COLUMNS), flush=True)


if __name__ == "__main__":
    main()
