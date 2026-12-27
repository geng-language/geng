#!/usr/bin/env python3
"""Step 3's survey (docs/m3-scaling.md): what a scaling gate counted in work
would measure, and how steady it is.

    ./survey.py run [--probe P,...] [--family F,...] [--targets T,...] [--reps 3] [--stop 4.0] [--out F.tsv]
    ./survey.py compile [--probe P,...] [--reps 3] [--stop 8.0] [--out F.tsv]
    ./survey.py report F.tsv

Each probe is built as `bench/sweep/sweep.py` builds it, and each point is run
`--reps` times in a capped scope under `perf stat -e instructions:u`, natively
with `GENG_NURSERY_STATS` too, which counts the bytes allocated (D727). A series
stops growing past a point slower than `--stop` seconds.
`compile` builds a `source` probe's generated program the way the sweep's
`compile` kind does, and counts each build's instructions, the GHC runtime's
bytes allocated where the Haskell binary runs (`GHCRTS=-t`), and the
formatter drivers' work: the native one's bytes, node's instructions.
`report` gives each metric's ratio between successive sizes and its spread
across the repetitions.
"""

import argparse
import math
import os
import shutil
import signal
import statistics
import subprocess
import sys
import threading
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "bench" / "sweep"))
import sweep  # noqa: E402

WORK = REPO / ".harness-work" / "scaling"
COLUMNS = ["probe", "series", "target", "size", "rep", "state", "seconds", "instructions", "allocated", "promoted", "minors"]


GHC_WRAP = """#!{python} -I
import os, subprocess, sys
env = dict(os.environ, GHCRTS="-t")
real = env.pop("GENG_REAL_BIN")
p = subprocess.Popen([real, *sys.argv[1:]], env=env, stderr=subprocess.PIPE)
for line in p.stderr:
    if line.startswith(b"<<ghc:"):
        with open(os.environ["GENG_GHC_LOG"], "ab") as log:
            log.write(line)
    else:
        sys.stderr.buffer.write(line)
        sys.stderr.buffer.flush()
code = p.wait()
if code < 0:
    os.kill(os.getpid(), -code)
sys.exit(code)
"""


def ghc_wrapper() -> Path:
    where = WORK / "ghc-wrap"
    text = GHC_WRAP.format(python=sys.executable)
    if not (where.exists() and where.read_text() == text):
        WORK.mkdir(parents=True, exist_ok=True)
        where.write_text(text)
        where.chmod(0o755)
    return where


def one(cmd: list[str], cap: str, limit: float, native: bool, cwd: Path | None = None, extra: dict | None = None) -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    perf_out = WORK / f"perf.{os.getpid()}"
    stats = WORK / f"stats.{os.getpid()}"
    perf_out.unlink(missing_ok=True)
    stats.unlink(missing_ok=True)
    env = {**os.environ, "PATH": f"{sweep.run.devbox_bin()}{os.pathsep}{os.environ.get('PATH', '')}"}
    env.update(extra or {})
    ghc = WORK / f"ghc.{os.getpid()}"
    ghc.unlink(missing_ok=True)
    if "GHCRTS" in env:
        # The binary takes only a bare `-t` (it is linked without -rtsopts),
        # which writes its summary to standard error: GHC_WRAP keeps that line.
        del env["GHCRTS"]
        env["GENG_REAL_BIN"] = env["GENG_BIN"]
        env["GENG_BIN"] = str(ghc_wrapper())
        env["GENG_FRONT"] = "binary"
        env["GENG_GHC_LOG"] = str(ghc)
    if native:
        env["GENG_NURSERY_STATS"] = str(stats)
    full = sweep.capped(["perf", "stat", "-x,", "-e", "instructions:u", "-o", str(perf_out), "--", *cmd], cap)
    start = time.perf_counter()
    proc = subprocess.Popen(full, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=env, cwd=cwd)
    timer = threading.Timer(limit, lambda: os.killpg(proc.pid, signal.SIGKILL))
    timer.start()
    code = proc.wait()
    timer.cancel()
    wall = time.perf_counter() - start
    row = {"state": "ok" if code == 0 else ("timeout" if wall >= limit else f"exit {code}"), "seconds": wall}
    try:
        for line in perf_out.read_text().splitlines():
            parts = line.split(",")
            if len(parts) > 2 and parts[2].startswith("instructions"):
                row["instructions"] = int(parts[0]) if parts[0].isdigit() else ""
    except OSError:
        pass
    if ghc.exists():
        # Every run of the binary appends a summary; `bytes allocated` is the first of each.
        import re as _re
        row["allocated"] = sum(int(m) for m in _re.findall(r"<<ghc: (\d+) bytes", ghc.read_text()))
    if native and stats.exists():
        kv = dict(line.split() for line in stats.read_text().splitlines() if line.strip())
        row["allocated"] = kv.get("allocated_bytes", "")
        row["promoted"] = kv.get("promoted_bytes", "")
        row["minors"] = kv.get("minors", "")
    return row


def survey(args) -> None:
    sweep.TOOLCHAIN = sweep.toolchain()
    probes = [p for p in sweep.load_probes() if p.kind == "program"]
    if args.family:
        probes = [p for p in probes if p.family in args.family.split(",")]
    if args.probe:
        probes = [p for p in probes if p.name in args.probe.split(",") or p.id in args.probe.split(",")]
    targets = args.targets.split(",")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    new = not out.exists()
    with out.open("a") as f:
        if new:
            f.write(f"# scaling survey toolchain {sweep.TOOLCHAIN}\n" + "\t".join(COLUMNS) + "\n")
        for target in targets:
            cmd = sweep.build_program(None, target) + ["@sweep", "0"]
            for rep in range(args.reps):
                r = one(cmd, "4G", 60, target == "native", extra=sweep.BEAM_COUNT_ENV if target == "beam" else None)
                f.write("\t".join(str(x) for x in ["_empty", "-", target, 0, rep, r["state"], f"{r['seconds']:.4f}", r.get("instructions", ""), r.get("allocated", ""), r.get("promoted", ""), r.get("minors", "")]) + "\n")
        for probe in probes:
            for target in [t for t in probe.targets if t in targets]:
                try:
                    cmd = sweep.build_program(probe, target)
                except sweep.BuildFailed as e:
                    print(f"!! {probe.id} {target}: build failed: {str(e)[-300:]}", file=sys.stderr)
                    continue
                for series in probe.series():
                    sname = sweep.series_name(series)
                    for size in probe.size_steps(False):
                        slow = False
                        for rep in range(args.reps):
                            r = one(cmd + sweep.series_args(series) + [str(size)], probe.cap, args.limit, target == "native", extra=sweep.BEAM_COUNT_ENV if target == "beam" else None)
                            f.write("\t".join(str(x) for x in [probe.id, sname, target, size, rep, r["state"], f"{r['seconds']:.4f}", r.get("instructions", ""), r.get("allocated", ""), r.get("promoted", ""), r.get("minors", "")]) + "\n")
                            f.flush()
                            if r["state"] != "ok" or r["seconds"] > args.stop:
                                slow = True
                                break
                        print(f"   {probe.id:<28} {sname:<28} {target:<7} {size:>10}  {r['state']} {r['seconds']:.3f} s", flush=True)
                        if slow:
                            break


def compile_survey(args) -> None:
    sweep.TOOLCHAIN = sweep.toolchain()
    probes = [p for p in sweep.load_probes() if p.kind == "compile"]
    if args.probe:
        probes = [p for p in probes if p.name in args.probe.split(",") or p.id in args.probe.split(",")]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    new = not out.exists()
    fmt_native = fmt_node = None
    with out.open("a") as f:
        if new:
            f.write(f"# scaling survey (compile) toolchain {sweep.TOOLCHAIN}\n" + "\t".join(COLUMNS) + "\n")

        def put(probe, sname, target, size, rep, r):
            f.write("\t".join(str(x) for x in [probe, sname, target, size, rep, r["state"], f"{r['seconds']:.4f}", r.get("instructions", ""), r.get("allocated", ""), r.get("promoted", ""), r.get("minors", "")]) + "\n")
            f.flush()

        for probe in probes:
            for series in probe.series():
                sname = sweep.series_name(series)
                for size in [sweep.compile_base_size(probe), *probe.size_steps(False)]:
                    files = sweep.SOURCE_GENERATORS[probe.generator](size, series)
                    where = WORK / "compile" / probe.family / probe.name / sname / str(size)
                    slow = False
                    shown = []
                    # front and passes: the JS build's stages, the Haskell binary counted by GHC's RTS
                    project = where / "js"
                    sweep.write_project(project, "node", files)
                    t = sweep.run.TARGETS["geng-hs"]
                    stages = {
                        "front": {"GENG_STAGE_WRITE": f"front:{project / 'stage-front'}"},
                        "passes": {"GENG_STAGE_READ": f"front:{project / 'stage-front'}", "GENG_STAGE_WRITE": f"passed:{project / 'stage-passed'}"},
                    }
                    for stage in ("front", "passes"):
                        for rep in range(args.reps):
                            # Each repetition builds from nothing: the project's
                            # own cache would otherwise serve every one after
                            # the first. `passes` reads the front's stage.
                            if stage == "front":
                                shutil.rmtree(project / ".geng", ignore_errors=True)
                                shutil.rmtree(project / "stage-front", ignore_errors=True)
                            r = one(t.gren() + ["make", "Main"], probe.cap, args.limit, False, project, {**t.env(), **stages[stage], "GHCRTS": ""})
                            put(probe.id, sname, stage, size, rep, r)
                            if r["state"] != "ok" or r["seconds"] > args.stop:
                                slow = True
                                break
                        shown.append(f"{stage} {r['state']} {r['seconds']:.2f}")
                        if slow:
                            break
                    # the native backend: `geng make` whole, the Geng backend on node and clang inside it
                    if not slow and "native" in probe.targets:
                        project = where / "native"
                        sweep.write_project(project, "native", files)
                        t = sweep.run.TARGETS[sweep.TARGETS["native"]]
                        env = sweep.native_env(project / "cc.log")
                        for rep in range(args.reps):
                            shutil.rmtree(project / ".geng", ignore_errors=True)
                            r = one(t.gren() + ["make", "Main", "--output=program"], probe.cap, args.limit, False, project, {**env, "GHCRTS": ""})
                            put(probe.id, sname, "native-make", size, rep, r)
                            if r["state"] != "ok" or r["seconds"] > args.stop:
                                slow = True
                                break
                        shown.append(f"native-make {r['state']} {r['seconds']:.2f}")
                    # the formatter's drivers
                    for target in ("fmt-native", "fmt-node"):
                        if slow or target not in probe.targets:
                            continue
                        cmd = sweep.build_fmt(probe, "native" if target == "fmt-native" else "node")
                        tree = sweep.fmt_tree(where, files)
                        for rep in range(args.reps):
                            r = one(cmd + [str(tree)], probe.cap, args.limit, target == "fmt-native")
                            put(probe.id, sname, target, size, rep, r)
                            if r["state"] != "ok" or r["seconds"] > args.stop:
                                slow = True
                                break
                        shown.append(f"{target} {r['state']} {r['seconds']:.2f}")
                    print(f"   {probe.id:<28} {sname:<20} {size:>8}  " + "; ".join(shown), flush=True)
                    if slow:
                        break


def read(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text().splitlines():
        if line.startswith("#") or line.startswith("probe\t"):
            continue
        rows.append(dict(zip(COLUMNS, line.split("\t"))))
    return rows


def report(args) -> None:
    rows = read(Path(args.results))
    groups = defaultdict(list)
    for r in rows:
        if r["state"] == "ok":
            groups[(r["probe"], r["series"], r["target"], int(r["size"]))].append(r)
    empty = {}
    for (probe, _, target, _), rs in groups.items():
        if probe == "_empty":
            empty[target] = {m: min(float(r[m]) for r in rs if r[m]) if any(r[m] for r in rs) else 0.0 for m in ("seconds", "instructions", "allocated")}
    series = defaultdict(dict)
    for (probe, sname, target, size), rs in groups.items():
        if probe != "_empty":
            series[(probe, sname, target)][size] = rs
    print(f"{'probe':<28} {'series':<26} {'tgt':<6} {'n':>9} " + " ".join(f"{m[:5]:>15}" for m in ("seconds", "instructions", "allocated")))
    for key in sorted(series):
        sizes = sorted(series[key])
        for a, b in zip(sizes, sizes[1:]):
            cells = []
            for m in ("seconds", "instructions", "allocated"):
                va = [float(r[m]) for r in series[key][a] if r[m]]
                vb = [float(r[m]) for r in series[key][b] if r[m]]
                if not va or not vb:
                    cells.append(f"{'':>15}")
                    continue
                base = empty.get(key[2], {}).get(m, 0.0)
                if 2 in series[key] and a != 2:
                    vs = [float(r[m]) for r in series[key][2] if r[m]]
                    base = min(vs) if vs else base
                elif a == 2:
                    continue
                lo, hi = min(va) - base, min(vb) - base
                spread = max((max(v) - min(v)) / min(v) if min(v) else 0 for v in (va, vb))
                cells.append(f"{(hi / lo if lo > 0 else float('nan')):7.2f} ±{spread * 100:5.1f}%")
            print(f"{key[0]:<28} {key[1][:26]:<26} {key[2]:<6} {b:>9} " + " ".join(cells))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run")
    r.add_argument("--probe")
    r.add_argument("--family")
    r.add_argument("--targets", default="native")
    r.add_argument("--reps", type=int, default=3)
    r.add_argument("--stop", type=float, default=4.0)
    r.add_argument("--limit", type=float, default=60.0)
    r.add_argument("--out", default=str(WORK / "survey.tsv"))
    c = sub.add_parser("compile")
    c.add_argument("--probe")
    c.add_argument("--reps", type=int, default=3)
    c.add_argument("--stop", type=float, default=8.0)
    c.add_argument("--limit", type=float, default=120.0)
    c.add_argument("--out", default=str(WORK / "compile.tsv"))
    rep = sub.add_parser("report")
    rep.add_argument("results")
    args = parser.parse_args()
    if args.command == "run":
        survey(args)
    elif args.command == "compile":
        compile_survey(args)
    else:
        report(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
