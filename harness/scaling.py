#!/usr/bin/env python3
"""Hold every sweep probe to how its work grows, counted rather than timed.

    ./harness/scaling.py                     # the gate: every series at its three recorded sizes
    ./harness/scaling.py -j 8 --probe set-union,member-scan
    ./harness/scaling.py measure [--probe P,...] [--stop 4.0] [--out F.tsv]
    ./harness/scaling.py choose F.tsv...     # sizes.tsv from a measured run

The twelfth gate (`m3-scaling.md` §SG10, D726). Time cannot make a gate at sizes a
gate can afford (§SG3.1); counted work repeats run to run, so each series is
run once at three sizes n, 4n and 16n (or the probe's own factor), and a step's
ratio of work above the baseline is held to a bound: 6 where the probe expects
linear growth, 7 for n log n, 24 for quadratic. A series is flagged when both
of its steps break the bound, the sweep's two-step rule.

What is counted, by target:

| target | counts |
|---|---|
| `native` | user-space instructions (`perf stat -e instructions:u`), and the bytes the runtime allocated (`GENG_NURSERY_STATS`'s `allocated_bytes`, D727) |
| `node`, `beam` | user-space instructions; the BEAM on one scheduler that does not spin before it sleeps (`m3-scaling.md` §SG12, D947) |
| `front`, `passes`, `native-passes` | a native driver's bytes, and for `front` its instructions (`scaling/driver`, `m4-self-host.md` §SH76, Dnene227): the `source` family's front end, and the Core passes a JavaScript build runs and a native one |
| `native-make` | a native `geng make` whose C compiler compiles nothing: the whole build's instructions, the backend's lowering among them (D780) |
| `fmt-native` | the native formatter driver's instructions and bytes |
| `fmt-node` | the formatter driver's instructions on node |

The baseline is the empty probe on the target for a program, the size-2 build
of the same generator for a `source` probe, and a one-declaration input for a
`fmt` probe. Every `kind = "program"` probe of the sweep is covered on native,
node and the BEAM, every `fmt` probe on both drivers, and every `compile` probe
by its front end, passes, native build and formatter drivers. The native
build's C compiler is a stub, so clang's own growth is not counted (D780); the
BEAM's backend waits for its phase to be split from `erlc`'s (D728), and the
ported suites are not covered (D729, §SG7).

`harness/scaling/sizes.tsv` records each series' smallest size per target,
chosen by `choose` from a `measure` run (or `bench/scaling/survey.py`'s
results): the largest three sizes in a row whose largest point took at most
0.5 s (2 s for `front` and `passes`, 4 s for `native-passes` and 8 s for the
native build, whose smallest point must also be clear of its baseline: 1% of
its bytes for `front`, 0.05% for the passes, 8% of its instructions for
`native-make`), or the smallest three when none is that fast.
A probe may give a target a cap of its own (`chosen_seconds`, `m3-scaling.md`
§SG14), where the target's chooses sizes its growth has not settled at.
`harness/scaling/expected.tsv` is every flag the gate must raise: the quadratic
canaries (D730), and the known-open steps of the register (D692's per-node
types, §SW35.3's comment placement). A flag not on the list fails the gate, and
so does a row that is not flagged, which asks for the list to be brought down.
A point that does not run to completion fails it too.

Counts do not count waiting, so the points run `-j` at a time. Builds are the
sweep's, cached under `.harness-work/sweep/` by the toolchain's commits; after a
compiler change every probe is built again on each target. Results go to
`.harness-work/scaling/gate.tsv` in the survey's columns.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import itertools
import math
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "bench" / "sweep"))
import sweep  # noqa: E402

WORK = REPO / ".harness-work" / "scaling"
SIZES = HERE / "scaling" / "sizes.tsv"
EXPECTED = HERE / "scaling" / "expected.tsv"
COLUMNS = ["probe", "series", "target", "size", "rep", "state", "seconds", "instructions", "allocated", "promoted", "minors"]

BOUND = {"1": 6.0, "nlogn": 7.0, "2": 24.0}
METRICS = {
    "native": ("instructions", "allocated"),
    "node": ("instructions",),
    "beam": ("instructions",),
    "front": ("instructions", "allocated"),
    "passes": ("allocated",),
    "native-passes": ("allocated",),
    "native-make": ("instructions",),
    "fmt-native": ("instructions", "allocated"),
    "fmt-node": ("instructions",),
}
PROGRAM_TARGETS = ("native", "node", "beam")
COMPILE_STAGES = ("front", "passes", "native-passes", "native-make", "fmt-native", "fmt-node")
# What only a native build runs.
NATIVE_STAGES = ("native-passes", "native-make")
# What the native driver runs.
DRIVEN = ("front", "passes", "native-passes")
# `choose`: the largest point of a series' three, in seconds, and the floor a
# compile stage's smallest point must clear above its baseline's bytes.
CAP = {"front": 2.0, "passes": 2.0, "native-passes": 4.0, "native-make": 8.0}
CAP_DEFAULT = 0.5
# `choose`: how far above its baseline a compile stage's smallest point must
# be, by the count it is judged on. The driver's bytes repeat exactly, and the
# passes' are mostly `core`'s (2.7 GB, natively 10.6), hence 0.05%; its
# instructions vary by 0.3%, more than a probe adds to the passes, which are
# judged on bytes alone. A whole native build runs on node, whose instructions
# drift by up to 10 G of 172 G between sizes that add nothing, hence 8%
# (`m4-self-host.md` §SH78).
COMPILE_FLOOR = {"front": ("allocated", 0.01), "passes": ("allocated", 0.0005), "native-passes": ("allocated", 0.0005), "native-make": ("instructions", 0.08)}
# Seconds, for a build that hangs. The slowest `native-make` point takes 91 s
# with only this running, and longer beside the other gates (§SH78).
POINT_LIMIT = 300.0
BASE_SIZE = {"fmt": 1, "compile": 2}

# A `GENG_BIN` that keeps the command the command line gives the compiler
# binary, one line, and compiles nothing. A held build leaves its input open.
KEEP_COMMAND = """#!/bin/sh
head -n 1 > "$SCALING_COMMAND"
exit 1
"""

STUB_CC = """#!/bin/sh
# A C compiler that compiles nothing: what -o names is made empty. With
# GENG_STUB_KEEP set, the program's own C is copied there first (Dgmk141).
while [ $# -gt 0 ]; do
  if [ "$1" = "-o" ]; then : > "$2"; shift; fi
  case "$1" in
    */program.c) if [ -n "$GENG_STUB_KEEP" ]; then cp "$1" "$GENG_STUB_KEEP"; fi ;;
  esac
  shift
done
"""

# Dgmk141 (m4-test-gaps.md §TG6.16): a probe's `c_sizes` hold the written C's
# largest function, by its statements, to growing at most this much a step,
# and this many statements besides. A table's rows are constants, not
# statements, so a literal written as a table is held and one written a
# statement per item, bug 2's shape (Dgmk114), is not.
C_STEP = 1.25
C_SLACK = 64


def c_sizes_check(s: "Series") -> list[str]:
    """A probe's native C at its `c_sizes`, held to `C_STEP` a step."""
    p = s.probe
    got = []
    for size in p.c_sizes:
        files = sweep.SOURCE_GENERATORS[p.generator](size, s.series)
        project = WORK / "c-sizes" / p.family / p.name / s.name / str(size)
        sweep.write_project(project, "native", files)
        t = sweep.run.TARGETS["geng-c"]
        kept = project / "kept.c"
        env = {**t.env(), "GENG_CC": str(script("stub-cc", STUB_CC)), "GENG_CFLAGS": "", "GENG_STUB_KEEP": str(kept)}
        env.pop("GENG_MONO_STRICT", None)
        r = count(t.gren() + ["make", "Main", "--output=program"], p.cap, cwd=project, extra=env)
        if r["state"] != "ok" or not kept.exists():
            return [f"c-sizes: {p.id} {s.name} at {size}: {r['state']} {r['err'][-200:]}"]
        got.append(sweep.run.c_largest(kept.read_text()))
        shutil.rmtree(project, ignore_errors=True)
    shown = ", ".join(f"{n:,}: {c:,}" for n, c in zip(p.c_sizes, got))
    with _lock:
        print(f"c-sizes  {p.id} {s.name}: largest function's statements at {shown}", flush=True)
    if any(hi > lo * C_STEP + C_SLACK for lo, hi in zip(got, got[1:])):
        return [f"the C grows: {p.id} {s.name}, its largest function's statements at {shown} (bound {C_STEP:g} a step)"]
    return []

_counter = itertools.count()
_lock = threading.Lock()


def script(name: str, text: str) -> Path:
    """A program of the gate's own, written once: `STUB_CC` for the
    `native-make` stage's `GENG_CC`, and `KEEP_COMMAND`."""
    where = WORK / name
    with _lock:
        if not (where.exists() and where.read_text() == text):
            WORK.mkdir(parents=True, exist_ok=True)
            where.write_text(text)
            where.chmod(0o755)
    return where


_driver: Path | None = None
_driver_lock = threading.Lock()
_warm: set[str] = set()


def driver() -> Path:
    """`scaling/driver`, built natively, and again only when the compiler or
    a source of it changed: it has the whole front end in it, and takes
    minutes."""
    global _driver
    with _driver_lock:
        if _driver is None:
            where = WORK / "driver"
            main = HERE / "scaling" / "driver" / "Main.geng"
            packages = {n: REPO / "internal" / n for n in ("core-wire", "front", "own", "passes", "refine", "sat", "solve")}
            made_of = [main, REPO / "compiler" / "app", REPO / "compiler" / "geng"]
            for package in (REPO / "std", *packages.values()):
                made_of += sorted(f for f in package.rglob("*") if f.suffix in (".geng", ".c", ".h", ".js", ".toml") and not {".geng", "node_modules"} & set(f.relative_to(package).parts) and f.is_file())
            digest = hashlib.sha256()
            for f in made_of:
                digest.update(f"{f}\0{f.stat().st_size}\0".encode() + f.read_bytes())
            key = digest.hexdigest()
            stamp = where / "built"
            if not (stamp.exists() and stamp.read_text() == key and (where / "program").exists()):
                shutil.rmtree(where, ignore_errors=True)
                (where / "src").mkdir(parents=True)
                shutil.copyfile(main, where / "src" / "Main.geng")
                t = sweep.run.TARGETS["geng-c"]
                t.write_manifest(where, {f"github.com/geng-language/{n}": p for n, p in packages.items()})
                sweep.sh(t.gren() + ["make", "Main", "--output=program"], where, sweep.native_env(where / "cc.log"), "16G")
                stamp.write_text(key)
            # its dependencies' cache is of the front end it was built with
            shutil.rmtree(WORK / "driver-home", ignore_errors=True)
            _driver = where / "program"
    return _driver


def driven(project: Path, target: str, cap: str, stage: str, checks: bool) -> dict:
    """The driver's count of one stage of a project. Its front end reads the
    command the command line writes for it; the first of each target's builds
    the dependencies first, uncounted."""
    command = project / "command.json"
    env = {"SCALING_STAGE": stage, "SCALING_COMMAND": str(command), "SCALING_HOME": str(WORK / "driver-home"), "SCALING_PROJECT": str(project / "driven"), "SCALING_CHECKS": "1" if checks else ""}
    program = driver()
    # The constraint and the Core are walked recursively: a stack of 1 GiB.
    cmd = ["sh", "-c", f'ulimit -s 1048576 && exec "{program}"']
    if stage == "front":
        t = sweep.run.TARGETS[target]
        asked = {**os.environ, **t.env(), "GENG_BIN": str(script("keep-command", KEEP_COMMAND)), "GENG_FRONT": "binary", "SCALING_COMMAND": str(command)}
        subprocess.run(t.gren(binary=True) + ["make", "Main"], cwd=project, env=asked, capture_output=True, timeout=POINT_LIMIT)
        if not command.exists():
            raise sweep.BuildFailed(f"the command line gave no command in {project}")
        with _driver_lock:
            if target not in _warm:
                sweep.sh(cmd, project, {**os.environ, **env}, "8G")
                shutil.rmtree(project / "driven")
                _warm.add(target)
    return count(cmd, cap, native=True, cwd=project, extra=env)


def count(cmd: list[str], cap: str, *, native: bool = False, beam: bool = False, cwd: Path | None = None, extra: dict | None = None) -> dict:
    """One run in a capped scope under `perf stat`: its state, wall seconds,
    user-space instructions, and, natively, the bytes the runtime's
    statistics say it allocated. A `beam` program
    runs on one scheduler that does not spin (`sweep.BEAM_COUNT_ENV`)."""
    tmp = WORK / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    n = next(_counter)
    perf_out, stats = tmp / f"perf.{n}", tmp / f"stats.{n}"
    for p in (perf_out, stats):
        p.unlink(missing_ok=True)
    env = {**os.environ, **(sweep.BEAM_COUNT_ENV if beam else {}), **(extra or {})}
    env["PATH"] = f"{sweep.run.devbox_bin()}{os.pathsep}{env.get('PATH', '')}"
    if native:
        env["GENG_NURSERY_STATS"] = str(stats)
    full = sweep.capped(["perf", "stat", "-x,", "-e", "instructions:u", "-o", str(perf_out), "--", *cmd], cap)
    start = time.perf_counter()
    proc = subprocess.Popen(full, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, start_new_session=True, env=env, cwd=cwd)

    def kill():
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    timer = threading.Timer(POINT_LIMIT, kill)
    timer.start()
    err = proc.stderr.read()
    code = proc.wait()
    timer.cancel()
    wall = time.perf_counter() - start
    if code == 0:
        state = "ok"
    elif wall >= POINT_LIMIT:
        state = "timeout"
    elif code in (-signal.SIGKILL, -signal.SIGTERM):
        state = "cap"
    else:
        state = f"exit {code}"
    row = {"state": state, "seconds": wall, "instructions": "", "allocated": "", "promoted": "", "minors": "", "err": err.decode(errors="replace")[-400:]}
    try:
        for line in perf_out.read_text().splitlines():
            parts = line.split(",")
            if len(parts) > 2 and parts[2].startswith("instructions") and parts[0].isdigit():
                row["instructions"] = int(parts[0])
    except OSError:
        pass
    if native and stats.exists():
        kv = dict(line.split() for line in stats.read_text().splitlines() if line.strip())
        row["allocated"] = int(kv["allocated_bytes"]) if "allocated_bytes" in kv else ""
        row["promoted"] = kv.get("promoted_bytes", "")
        row["minors"] = kv.get("minors", "")
    for p in (perf_out, stats):
        p.unlink(missing_ok=True)
    return row


# --------------------------------------------------------------------------
# what is run


class Series:
    """One series of one probe on one target (for a `compile` probe, all of
    its stages): how to run it at a size, and its baseline."""

    def __init__(self, probe: sweep.Probe, series: dict[str, str], target: str):
        self.probe, self.series, self.target = probe, series, target
        self.name = sweep.series_name(series)

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.probe.id, self.name, self.target)

    def targets(self) -> list[str]:
        if self.probe.kind == "compile":
            return [s for s in COMPILE_STAGES if ("native" if s in NATIVE_STAGES else s) in self.probe.targets]
        return [self.target]


def load_series(args) -> list[Series]:
    probes = sweep.load_probes()
    if args.probe:
        wanted = args.probe.split(",")
        probes = [p for p in probes if p.name in wanted or p.id in wanted]
    if args.family:
        probes = [p for p in probes if p.family in args.family.split(",")]
    out = []
    for p in probes:
        for s in p.series():
            if p.kind == "program":
                out += [Series(p, s, t) for t in PROGRAM_TARGETS if t in p.targets and t in args.targets]
            elif p.kind == "fmt":
                out += [Series(p, s, f"fmt-{t}") for t in ("native", "node") if t in p.targets]
            elif p.kind == "compile" and args.source:
                out.append(Series(p, s, "compile"))
    return out


_built: dict[tuple[str, str], list[str] | None] = {}
_build_locks: dict[tuple[str, str], threading.Lock] = {}


def build(s: Series) -> list[str] | None:
    """The command for a program or `fmt` series; None for `compile`, whose
    every point is a build. Each (probe, target) is built once: the series
    of one probe share its build directory, and two builds into it at once
    delete each other's work."""
    key = (s.probe.id, s.target)
    with _lock:
        lock = _build_locks.setdefault(key, threading.Lock())
    with lock:
        if key not in _built:
            if s.probe.kind == "program":
                _built[key] = sweep.build_program(s.probe, s.target)
            elif s.probe.kind == "fmt":
                _built[key] = sweep.build_fmt(s.probe, s.target.removeprefix("fmt-"))
            else:
                _built[key] = None
        return _built[key]


def fmt_drivers(probe: sweep.Probe) -> dict[str, list[str]]:
    """A `fmt` probe names its drivers `native` and `node`, a `compile`
    probe `fmt-native` and `fmt-node`."""
    return {t: sweep.build_fmt(probe, t.removeprefix("fmt-")) for t in ("fmt-native", "fmt-node") if t in probe.targets or t.removeprefix("fmt-") in probe.targets and probe.kind == "fmt"}


def run_point(s: Series, cmd: list[str] | None, size: int, stages: list[str], drivers: dict[str, list[str]]) -> dict[str, dict]:
    """Every wanted target's count of one series at one size."""
    p = s.probe
    if p.kind == "program":
        return {s.target: count(cmd + sweep.series_args(s.series) + [str(size)], p.cap, native=s.target == "native", beam=s.target == "beam")}
    if p.kind == "fmt":
        return {s.target: count(cmd + [str(sweep.fmt_input(p, s.series, size))], p.cap, native=s.target == "fmt-native")}
    # compile: the front end, then the passes from the Core it left, then a
    # native build's passes and the build, then the formatter's drivers over
    # the same modules.
    files = sweep.SOURCE_GENERATORS[p.generator](size, s.series)
    where = WORK / "compile" / p.family / p.name / s.name / str(size)
    out: dict[str, dict] = {}
    for target, platform, passes in (("geng-hs", "node", "passes"), ("geng-c", "native", "native-passes")):
        if passes not in stages and not (platform == "node" and "front" in stages):
            continue
        project = where / f"driven-{platform}"
        sweep.write_project(project, platform, files)
        # A probe with counts of its own is there for the checkers' walk.
        r = driven(project, target, p.cap, "front", bool(p.judged))
        if platform == "node" and "front" in stages:
            out["front"] = r
        if passes in stages:
            out[passes] = driven(project, target, p.cap, "passes", False) if r["state"] == "ok" else {**r, "state": f"front {r['state']}", "allocated": ""}
        shutil.rmtree(project, ignore_errors=True)
    # A native build, with a C compiler that compiles nothing: the backend's
    # lowering, which no other stage runs (D780).
    if "native-make" in stages:
        project = where / "native"
        sweep.write_project(project, "native", files)
        t = sweep.run.TARGETS["geng-c"]
        env = {**t.env(), "GENG_CC": str(script("stub-cc", STUB_CC)), "GENG_CFLAGS": ""}
        env.pop("GENG_MONO_STRICT", None)
        # The first build after the compiler changed checks `core` again, which
        # a baseline would count and nothing after it would: one goes uncounted.
        with _driver_lock:
            if "native-make" not in _warm:
                count(t.gren() + ["make", "Main", "--output=program"], p.cap, cwd=project, extra=env)
                shutil.rmtree(project / ".geng", ignore_errors=True)
                _warm.add("native-make")
        out["native-make"] = count(t.gren() + ["make", "Main", "--output=program"], p.cap, cwd=project, extra=env)
        shutil.rmtree(project, ignore_errors=True)
    wanted = [t for t in ("fmt-native", "fmt-node") if t in stages]
    if wanted:
        tree = sweep.fmt_tree(where, files)
        for t in wanted:
            out[t] = count(drivers[t] + [str(tree)], p.cap, native=t == "fmt-native")
        shutil.rmtree(tree, ignore_errors=True)
    return out


def tsv_row(probe: str, series: str, target: str, size: int, rep: int, r: dict) -> str:
    return "\t".join(str(x) for x in [probe, series, target, size, rep, r["state"], f"{r['seconds']:.4f}", r["instructions"], r["allocated"], r["promoted"], r["minors"]]) + "\n"


def read_tsv(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text().splitlines():
        if line.startswith("#") or line.startswith("probe\t"):
            continue
        rows.append(dict(zip(COLUMNS, line.split("\t"))))
    return rows


# --------------------------------------------------------------------------
# the recorded tables


def read_sizes() -> dict[tuple[str, str, str], int | None]:
    out = {}
    for line in SIZES.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        probe, series, target, n = line.split("\t")
        out[(probe, series, target)] = None if n == "-" else int(n)
    return out


def read_expected() -> dict[tuple[str, str, str, str], str]:
    out = {}
    for line in EXPECTED.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        probe, series, target, metric, why = line.split("\t")
        out[(probe, series, target, metric)] = why
    return out


def metrics(probe: sweep.Probe, target: str) -> tuple[str, ...]:
    """The counts a series is judged on: its target's, or the probe's own
    `judged` for that target."""
    return tuple(probe.judged.get(target, METRICS[target]))


def floor_of(probe: sweep.Probe, target: str) -> tuple[str, float]:
    """`choose`'s floor for a compile stage: its own, or for a probe judged
    on other counts, the first of them at 1%, three times what the driver's
    instructions vary by."""
    metric, floor = COMPILE_FLOOR[target]
    own = probe.judged.get(target)
    if own and own[0] != metric:
        return own[0], 0.01
    return metric, floor


def factor(probe: sweep.Probe) -> int:
    return probe.sizes[1] // probe.sizes[0] if len(probe.sizes) == 3 else 4


def three(probe: sweep.Probe, n: int) -> list[int]:
    f = factor(probe)
    return [n, n * f, n * f * f]


# --------------------------------------------------------------------------
# judging


def ratio(base: float, lo: float, hi: float, f: int) -> float:
    """A step's ratio of work above the baseline, scaled to a step of 4."""
    lo, hi = lo - base, hi - base
    if lo <= 0:
        return math.inf if hi > 0 else 1.0
    r = hi / lo
    if f != 4 and r > 0:
        r = r ** (math.log(4) / math.log(f))
    return r


def judge(probe: sweep.Probe, base: dict, points: list[dict], metric: str) -> tuple[list[float], bool]:
    vals = [float(p[metric]) for p in points]
    b = float(base[metric])
    f = factor(probe)
    steps = [ratio(b, vals[0], vals[1], f), ratio(b, vals[1], vals[2], f)]
    return steps, all(r > BOUND[probe.expect] for r in steps)


# --------------------------------------------------------------------------
# the gate


def perf_allowed() -> str:
    """Why `perf stat` cannot count a user's own process, or "" when it can:
    `kernel.perf_event_paranoid` above 2 refuses it (Debian's 3 and 4)."""
    try:
        level = int(Path("/proc/sys/kernel/perf_event_paranoid").read_text())
    except (OSError, ValueError):
        return ""
    if level > 2:
        return (f"kernel.perf_event_paranoid is {level}, and perf counts nothing above 2: "
                "echo 'kernel.perf_event_paranoid = 2' | sudo tee /etc/sysctl.d/60-perf-user.conf && sudo sysctl -p /etc/sysctl.d/60-perf-user.conf")
    return ""


def gate(args) -> int:
    if why := perf_allowed():
        print(f"FAIL {why}")
        return 1
    sweep.TOOLCHAIN = sweep.toolchain()
    sizes = read_sizes()
    expected = read_expected()
    everything = load_series(args)
    chosen = [s for s in everything if any(sizes.get((s.probe.id, s.name, t)) for t in s.targets())]
    unjudged = sum(1 for s in everything for t in s.targets() if (s.probe.id, s.name, t) in sizes and sizes[(s.probe.id, s.name, t)] is None)
    missing = sorted({(s.probe.id, s.name, t) for s in everything for t in s.targets()} - set(sizes))
    out_path = WORK / "gate.tsv"
    WORK.mkdir(parents=True, exist_ok=True)
    out = out_path.open("w")
    out.write(f"# scaling gate toolchain {sweep.TOOLCHAIN}\n" + "\t".join(COLUMNS) + "\n")
    failures: list[str] = [f"no recorded sizes: {' '.join(k)}" for k in missing]
    start = time.monotonic()

    # Builds first, the baselines' among them, each (probe, target) once.
    commands: dict[tuple[str, str, str], list[str] | None] = {}
    drivers: dict[str, dict[str, list[str]]] = {}
    empties: dict[str, list[str]] = {}
    pool = concurrent.futures.ThreadPoolExecutor(args.jobs)
    jobs = {}
    for t in sorted({s.target for s in chosen if s.probe.kind == "program"}):
        jobs[pool.submit(sweep.build_program, None, t)] = ("empty", t)
    by_build = {}
    for s in chosen:
        if s.probe.kind == "program":
            by_build.setdefault((s.probe.id, s.target), s)
    for s in by_build.values():
        jobs[pool.submit(build, s)] = ("program", s)
    # The formatter drivers are shared between probes with the same packages,
    # so they are built one after the other.
    fmt_probes = {}
    for s in chosen:
        if s.probe.kind in ("fmt", "compile"):
            fmt_probes.setdefault(s.probe.id, s.probe)
    for probe in fmt_probes.values():
        try:
            drivers[probe.id] = fmt_drivers(probe)
        except sweep.BuildFailed as e:
            failures.append(f"build failed: {probe.id} formatter: {str(e)[-300:]}")
    for fut in concurrent.futures.as_completed(jobs):
        what, it = jobs[fut]
        try:
            cmd = fut.result()
        except sweep.BuildFailed as e:
            failures.append(f"build failed: {what} {it if isinstance(it, str) else it.key}: {str(e)[-300:]}")
            continue
        if what == "empty":
            empties[it] = cmd + ["@sweep", "0"]
        else:
            commands[(it.probe.id, it.target)] = cmd
    print(f"built in {time.monotonic() - start:.0f}s", flush=True)

    # Baselines: the empty probe three times on each target, the least of each count.
    bases: dict = {}

    def empty_base(t: str) -> dict:
        rs = [count(empties[t], "4G", native=t == "native", beam=t == "beam") for _ in range(3)]
        bad = [r for r in rs if r["state"] != "ok"]
        if bad:
            raise RuntimeError(f"the empty probe on {t}: {bad[0]['state']} {bad[0]['err']}")
        return {m: min(r[m] for r in rs) if all(r[m] != "" for r in rs) else "" for m in ("instructions", "allocated")} | {"state": "ok", "seconds": min(r["seconds"] for r in rs), "promoted": "", "minors": ""}

    for t, fut in [(t, pool.submit(empty_base, t)) for t in empties]:
        try:
            bases[("_empty", t)] = fut.result()
            out.write(tsv_row("_empty", "-", t, 0, 0, bases[("_empty", t)]))
        except RuntimeError as e:
            failures.append(str(e))

    def one_series(s: Series) -> list[str]:
        """Run a series at its baseline and its three sizes and judge it;
        answer what failed."""
        problems = c_sizes_check(s) if s.probe.kind == "compile" and s.probe.c_sizes else []
        cmd = commands.get((s.probe.id, s.target)) if s.probe.kind == "program" else None
        if s.probe.kind == "program" and cmd is None:
            return problems  # its build failure is already reported
        if s.probe.kind == "fmt":
            cmd = drivers.get(s.probe.id, {}).get(s.target)
            if cmd is None:
                return problems
        stages = [t for t in s.targets() if sizes.get((s.probe.id, s.name, t))]
        if s.probe.kind == "compile" and any(t.startswith("fmt-") for t in stages) and s.probe.id not in drivers:
            return problems
        # baseline
        if s.probe.kind == "program":
            base = {s.target: bases.get(("_empty", s.target))}
            if base[s.target] is None:
                return problems
        else:
            reps = 3 if s.probe.kind == "fmt" else 1
            runs = [run_point(s, cmd, BASE_SIZE[s.probe.kind], stages, drivers.get(s.probe.id, {})) for _ in range(reps)]
            base = {}
            for t in stages:
                rs = [r[t] for r in runs]
                if any(r["state"] != "ok" for r in rs):
                    problems.append(f"baseline failed: {s.probe.id} {s.name} {t}: {rs[0]['state']} {rs[0]['err'][-200:]}")
                    continue
                base[t] = {m: min(r[m] for r in rs) if all(r[m] != "" for r in rs) else "" for m in ("instructions", "allocated")}
                with _lock:
                    out.write(tsv_row(s.probe.id, s.name, t, BASE_SIZE[s.probe.kind], 0, rs[0] | base[t]))
        # the three sizes; a compile probe's stages may each have their own
        wanted = {t: three(s.probe, sizes[(s.probe.id, s.name, t)]) for t in stages if t in base}
        got: dict[str, dict[int, dict]] = defaultdict(dict)
        for size in sorted({n for ns in wanted.values() for n in ns}):
            these = [t for t in wanted if size in wanted[t]]
            for t, r in run_point(s, cmd, size, these, drivers.get(s.probe.id, {})).items():
                got[t][size] = r
                with _lock:
                    out.write(tsv_row(s.probe.id, s.name, t, size, 0, r))
                    out.flush()
        lines = []
        for t, ns in wanted.items():
            pts = [got[t][n] for n in ns]
            bad = [(n, p) for n, p in zip(ns, pts) if p["state"] != "ok"]
            if bad:
                problems.append(f"failed: {s.probe.id} {s.name} {t} at {bad[0][0]}: {bad[0][1]['state']} {bad[0][1]['err'][-200:]}")
                continue
            for m in metrics(s.probe, t):
                if base[t][m] == "" or any(p[m] == "" for p in pts):
                    problems.append(f"no count: {s.probe.id} {s.name} {t} {m}")
                    continue
                steps, flagged = judge(s.probe, base[t], pts, m)
                k = (s.probe.id, s.name, t, m)
                shown = f"{s.probe.id} {s.name} {t} {m} at {ns[0]}: {steps[0]:.2f}, {steps[1]:.2f}"
                if flagged and k not in expected:
                    problems.append(f"too steep: {shown} (bound {BOUND[s.probe.expect]:g})")
                elif not flagged and k in expected:
                    problems.append(f"not flagged, recorded as {expected[k]}: {shown}; bring the record down")
                lines.append(("flag" if flagged else "    ") + "  " + shown)
        if args.verbose:
            with _lock:
                print("\n".join(lines), flush=True)
        return problems

    done = 0
    futures = [pool.submit(one_series, s) for s in chosen]
    for fut in concurrent.futures.as_completed(futures):
        try:
            failures += fut.result()
        except Exception as e:  # a harness defect: report it, do not hide the rest
            failures.append(f"harness error: {type(e).__name__}: {e}")
        done += 1
    pool.shutdown()
    out.close()
    for f in sorted(failures):
        print(f"FAIL {f}")
    judged = sum(len(metrics(s.probe, t)) for s in chosen for t in s.targets() if sizes.get((s.probe.id, s.name, t)))
    print(f"scaling: {len(chosen)} series, {judged} counts judged, {unjudged} not judged, {len(expected)} expected flags, {len(failures)} failures, {time.monotonic() - start:.0f}s")
    return 1 if failures else 0


# --------------------------------------------------------------------------
# measuring and choosing sizes


def measure(args) -> int:
    """Every series at every declared size once, until a point is slower than
    `--stop` or fails, for `choose`."""
    if why := perf_allowed():
        print(why, file=sys.stderr)
        return 1
    sweep.TOOLCHAIN = sweep.toolchain()
    chosen = load_series(args)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out = out_path.open("w")
    out.write(f"# scaling measure toolchain {sweep.TOOLCHAIN}\n" + "\t".join(COLUMNS) + "\n")
    drivers = {}
    for s in chosen:
        if (s.probe.kind == "fmt" or s.probe.kind == "compile" and not args.stages) and s.probe.id not in drivers:
            drivers[s.probe.id] = fmt_drivers(s.probe)
    pool = concurrent.futures.ThreadPoolExecutor(args.jobs)
    for t in sorted({s.target for s in chosen if s.probe.kind == "program"}):
        cmd = sweep.build_program(None, t) + ["@sweep", "0"]
        out.write(tsv_row("_empty", "-", t, 0, 0, count(cmd, "4G", native=t == "native", beam=t == "beam")))

    def one_series(s: Series) -> None:
        try:
            cmd = build(s) if s.probe.kind == "program" else drivers.get(s.probe.id, {}).get(s.target)
        except sweep.BuildFailed as e:
            print(f"!! {s.key}: build failed: {str(e)[-300:]}", flush=True)
            return
        live = [t for t in s.targets() if not args.stages or t in args.stages.split(",")]
        sizes = s.probe.size_steps(False)
        if s.probe.kind != "program":
            sizes = [BASE_SIZE[s.probe.kind], *sizes]
        for size in sizes:
            if not live:
                break
            rs = run_point(s, cmd, size, live, drivers.get(s.probe.id, {}))
            for t, r in rs.items():
                with _lock:
                    out.write(tsv_row(s.probe.id, s.name, t, size, 0, r))
                    out.flush()
                if r["state"] != "ok" or r["seconds"] > args.stop:
                    live = [x for x in live if x != t]
            if "front" not in live and "passes" in live:
                live.remove("passes")
            print(f"   {s.probe.id:<28} {s.name:<26} {s.target:<10} {size:>9}  " + " ".join(f"{t} {r['state']} {r['seconds']:.2f}" for t, r in rs.items()), flush=True)

    list(pool.map(one_series, chosen))
    out.close()
    return 0


def choose(args) -> int:
    """`sizes.tsv` from measured runs: per series and target, the largest
    three sizes in a row whose largest point took at most its cap, or the
    smallest three."""
    probes = {p.id: p for p in sweep.load_probes()}
    points: dict[tuple[str, str, str], dict[int, dict]] = defaultdict(dict)
    for path in args.results:
        for r in read_tsv(Path(path)):
            if r["probe"] == "_empty" or r["rep"] not in ("0", ""):
                continue
            points[(r["probe"], r["series"], r["target"])][int(r["size"])] = r
    rows = []
    for (pid, sname, target), by_size in sorted(points.items()):
        probe = probes.get(pid)
        if probe is None or target not in METRICS:
            continue
        cap = probe.chosen_seconds.get(target, CAP.get(target, CAP_DEFAULT))
        base_size = BASE_SIZE.get(probe.kind)
        base = by_size.get(base_size) if base_size else None
        declared = probe.size_steps(False)
        best = None
        for i in range(len(declared) - 2):
            trio = declared[i : i + 3]
            if not all(n in by_size and by_size[n]["state"] == "ok" for n in trio):
                continue
            if target in COMPILE_FLOOR:
                metric, floor = floor_of(probe, target)
                if base is None or not base[metric]:
                    continue
                if float(by_size[trio[0]][metric]) - float(base[metric]) < floor * float(base[metric]):
                    continue
            if float(by_size[trio[2]]["seconds"]) <= cap or best is None:
                best = trio
        # A series with no three sizes that ran, or for a compile stage none
        # clear of the floor, is recorded as not judged.
        rows.append(f"{pid}\t{sname}\t{target}\t{best[0] if best else '-'}")
    old = SIZES.read_text().splitlines() if SIZES.exists() and args.merge else []
    keep = {tuple(l.split("\t")[:3]): l for l in old if l and not l.startswith("#")}
    for r in rows:
        keep[tuple(r.split("\t")[:3])] = r
    SIZES.parent.mkdir(parents=True, exist_ok=True)
    SIZES.write_text(
        "# Each series' smallest size per target (m3-scaling.md §SG10, D726): the gate runs\n"
        "# it at that size and the probe's next two. Written by `scaling.py choose`.\n"
        "# probe\tseries\ttarget\tn\n" + "\n".join(keep[k] for k in sorted(keep)) + "\n"
    )
    print(f"{len(rows)} series chosen, {len(keep)} in {SIZES.relative_to(REPO)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-j", "--jobs", type=int, default=4)
    ap.add_argument("-v", "--verbose", action="store_true", help="print every judged count")
    ap.add_argument("--probe")
    ap.add_argument("--family")
    ap.add_argument("--targets", default=",".join(PROGRAM_TARGETS), help="program targets")
    ap.add_argument("--no-source", dest="source", action="store_false", help="leave out the compile probes")
    sub = ap.add_subparsers(dest="command")
    m = sub.add_parser("measure")
    m.add_argument("--stages", help="only these of the compile probes' stages")
    m.add_argument("--stop", type=float, default=4.0)
    m.add_argument("--out", default=str(WORK / "measure.tsv"))
    c = sub.add_parser("choose")
    c.add_argument("results", nargs="+")
    c.add_argument("--merge", action="store_true", help="keep sizes.tsv's rows the results do not cover")
    args = ap.parse_args()
    args.targets = args.targets.split(",")
    if args.command == "measure":
        return measure(args)
    if args.command == "choose":
        return choose(args)
    return gate(args)


if __name__ == "__main__":
    sys.exit(main())
