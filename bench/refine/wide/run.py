#!/usr/bin/env python3
"""The wide type survey's run times (docs/m4-refine-wrap.md §WR34): the same
workloads, `src/Main.geng`, over `gren-bignum`'s `BigInt` (`big/W.geng`), an
`Array UInt8` (`octets/W.geng`) and `UInt64` (`word/W.geng`, 64 bits only),
natively (clang), on node and on the BEAM.

    ./run.py [TARGET...]
    ./run.py solver
    ./run.py memory [TARGET...]

TARGET is any of native, node, beam (all three by default). Each workload is
timed five times inside the program and the best kept; it prints nanoseconds
an operation, over 100,000. Every representation has to print the same check
value at a width, and every target the same as each other.

`./run.py solver` asks the checker's Omega test the questions a wide value
read as one integer would raise (`solver/Main.geng`), natively and on node,
and prints each goal's answer and the microseconds a solve took.
`./run.py memory` prints the bytes a value of 128 and of 512 bits takes in
each representation: the peak resident size of `memory/Main.geng` holding
200,000 values, less that holding one.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-wide"
BIGNUM = {"github.com/gilramir/gren-bignum": REPO / "vendor" / "gilramir" / "gren-bignum"}
REPRS = ["word", "big", "octets"]
OPS = 100000


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> str:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done.stdout


def project(name: str, repr_: str, target: run.Target, program: str | None = None, source: str | None = None) -> Path:
    where = WORK / name / repr_ / (program or "time")
    shutil.rmtree(where, ignore_errors=True)
    if source is None:
        shutil.copytree(HERE / "src", where / "src")
    else:
        (where / "src").mkdir(parents=True)
        (where / "src" / "Main.geng").write_text(source)
    shutil.copyfile(HERE / repr_ / "W.geng", where / "src" / "W.geng")
    target.write_manifest(where, BIGNUM if repr_ == "big" else None)
    return where


def build(column: str, repr_: str, program: str | None = None, source: str | None = None) -> tuple[list[str], dict[str, str]]:
    if column == "native":
        target = run.TARGETS["geng-c"]
        where = project(column, repr_, target, program, source)
        env = {**target.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": ""}
        env.pop("GENG_MONO_STRICT", None)
        sh(target.gren() + ["make", "Main", "--output=wide"], where, env)
        return [str(where / "wide")], dict(os.environ)
    if column == "node":
        target = run.TARGETS["geng-hs"]
        where = project(column, repr_, target, program, source)
        sh(target.gren() + ["make", "Main", "--output=wide"], where, target.env())
        return [str(run.devbox_bin() / "node"), str(where / "wide")], dict(os.environ)
    target = run.TARGETS["geng-beam"]
    where = project(column, repr_, target, program, source)
    sh(target.gren() + ["make", "Main", "--output=wide"], where, target.env())
    return [str(where / "wide")], target.env()


PACKAGES = {
    "github.com/geng-language/refine": REPO / "packages" / "refine",
    "github.com/geng-language/sat": REPO / "packages" / "sat",
    "github.com/geng-language/core-wire": REPO / "packages" / "core-wire",
    **BIGNUM,
}


def solver() -> int:
    """The `BigInt` reading's questions, `solver/Main.geng`, natively and on node."""
    out = {}
    for column, target in (("native", run.TARGETS["geng-c"]), ("node", run.TARGETS["geng-hs"])):
        where = WORK / "solver" / column
        shutil.rmtree(where, ignore_errors=True)
        (where / "src").mkdir(parents=True)
        shutil.copyfile(HERE / "solver" / "Main.geng", where / "src" / "Main.geng")
        target.write_manifest(where, PACKAGES)
        env = target.env()
        if column == "native":
            env = {**env, "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": ""}
            env.pop("GENG_MONO_STRICT", None)
        sh(target.gren() + ["make", "Main", "--output=solver"], where, env)
        cmd = [str(where / "solver")] if column == "native" else [str(run.devbox_bin() / "node"), str(where / "solver")]
        for line in sh(cmd, WORK, dict(os.environ)).splitlines():
            name, width, said, us = line.split("\t")
            out.setdefault((name, int(width)), {})[column] = (said, us)
    print(f"{'goal':<24}{'width':>6}  {'answer':<10}{'native us':>10}{'node us':>10}")
    for (name, width), row in out.items():
        saids = {s for s, _ in row.values()}
        if len(saids) != 1:
            sys.exit(f"!! {name} at {width}: {row}")
        print(f"{name:<24}{width:>6}  {saids.pop():<10}{row['native'][1]:>10}{row['node'][1]:>10}")
    return 0


MEMORY_COUNT = 200000


def peak_kb(cmd: list[str], env: dict[str, str]) -> int:
    done = subprocess.run(capped(["/usr/bin/time", "-f", "%M", *cmd]), cwd=WORK, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)}:\n{done.stdout}{done.stderr}")
    return int(done.stderr.strip().splitlines()[-1])


def memory(columns: list[str]) -> int:
    """Bytes a value, `memory/Main.geng`: the peak resident size with
    MEMORY_COUNT values less that with one, over MEMORY_COUNT - 1."""
    print(f"{'bytes a value':<16}" + "".join(f"{c + ' ' + r:>14}" for c in columns for r in ("big", "octets")))
    for width in (128, 512):
        cells = []
        for column in columns:
            for repr_ in ("big", "octets"):
                peaks = []
                for n in (1, MEMORY_COUNT):
                    source = (HERE / "memory" / "Main.geng").read_text()
                    source = source.replace("count =\n    200000", f"count =\n    {n}").replace("width =\n    128", f"width =\n    {width}")
                    name = f"memory-{width}-{n}"
                    cmd, env = build(column, repr_, name, source)
                    peaks.append(peak_kb(cmd, env))
                cells.append((peaks[1] - peaks[0]) * 1024 / (MEMORY_COUNT - 1))
        print(f"{str(width) + ' bits':<16}" + "".join(f"{c:>14.0f}" for c in cells))
    return 0


def main() -> int:
    if sys.argv[1:] == ["solver"]:
        return solver()
    if sys.argv[1:2] == ["memory"]:
        return memory(sys.argv[2:] or ["native", "node", "beam"])
    columns = sys.argv[1:] or ["native", "node", "beam"]
    rows: dict[tuple[str, int], dict[str, tuple[float, str]]] = {}
    for column in columns:
        for repr_ in REPRS:
            cmd, env = build(column, repr_)
            for line in sh(cmd, WORK, env).splitlines():
                name, width, ms, check = line.split("\t")
                ns = int(ms) * 1e6 / OPS
                rows.setdefault((name, int(width)), {})[f"{column} {repr_}"] = (ns, check)
    heads = [f"{c} {r}" for c in columns for r in REPRS]
    print(f"{'ns an operation':<20}" + "".join(f"{h:>15}" for h in heads) + "   check")
    for (name, width), row in sorted(rows.items(), key=lambda kv: (kv[0][1], list(dict.fromkeys(n for n, _ in rows)).index(kv[0][0]))):
        checks = {check for _, check in row.values()}
        if len(checks) != 1:
            sys.exit(f"!! {name} at {width}: the columns disagree: {row}")
        cells = "".join(f"{row[h][0]:>15.0f}" if h in row else f"{'':>15}" for h in heads)
        print(f"{name + ' ' + str(width):<20}" + cells + f"   {checks.pop()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
