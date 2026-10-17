#!/usr/bin/env python3
"""Remembered slots at pinned objects, measured (D760, `docs/m3-remset.md`).

    ./remset.py build [--variants V,...] [--probe ID]    the native program once, and a variant of it for each
    ./remset.py series [--sizes N,...] [--probe ID]      `comments` `line` (or --series), or the probe's series, each variant
    ./remset.py real [--runs N]                          core's and the compiler's sources, as bench/native-fmt does
    ./remset.py report F.tsv                             each point, with the counters it wrote

The program is `bench/native-fmt`'s native formatter driver, or with
`--probe remset/remembered-pinned` the probe in `probes/` (the sweep's
layout, outside the sweep). A variant is its C compiled again: names joined
by `+`, each a patch here applied to `geng.c` (`count`, `cafs`, `weak`,
`inline`, `zero`) or a `-D` flag (`DGENG_WEAK_REMEMBERED`,
`DGENG_WEAK_BARRIER`, `DGENG_NO_NURSERY`, `DGENG_GC_STRESS=1000`); `base` is
the runtime as it is and `node` the same program on node. `cafs` also puts
the emitted top-level slots in their section. The patches are against
`geng.c` at `e98ecea5` with §RS8.1's include. Every run is in a capped scope
under `perf stat -e instructions:u` with `GENG_NURSERY_STATS` set, its peak
resident memory from `harness/peak-resident.py`; `--nursery B` sets
`GENG_NURSERY` and `--env K=V` anything else (`GENG_REMSET_FINAL_GC=1`,
`GENG_REMSET_WHERE=1` and `GENG_REMSET_GCLOG=1` are the patches' own). Results
go to `.harness-work/remset/`. Never run two at once: the scratch files are
per process, the timings are not.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "bench" / "sweep"))
import sweep  # noqa: E402

WORK = REPO / ".harness-work" / "remset"
FMT = WORK / "fmt"
PEAK = REPO / "harness" / "peak-resident.py"
VARIANTS = ["base", "count"]
STATS = ("minors", "old_minors", "collections", "heap_bytes", "pinned", "slot_visits", "slots_max", "slot_arrays_max",
         "slot_array_bytes_max", "slot_array_bytes_mean", "slot_dups_max", "barrier_entries", "scan_entries", "slot_targets_max", "slot_target_bytes_max",
         "slot_target_age_max", "pinned_max", "pin_age_max", "pins_repeated", "target_by_stack", "target_by_static",
         "target_by_any", "target_by_none", "target_words", "target_raw", "target_array", "target_bytes",
         "target_layout", "weak_visits", "weak_dropped", "cells_used", "weak_max", "cells_live_max", "cells_bytes_max", "heap_max", "heap_free_at_max", "final_heap", "final_live", "large_bytes", "allocated_bytes")


def find_probe(pid: str) -> "sweep.Probe":
    """A probe of this directory's own `probes/`, in the sweep's layout (a
    sweep probe would need the scaling gate's sizes), or the sweep's."""
    saved = sweep.PROBES
    try:
        sweep.PROBES = HERE / "probes"
        found = [p for p in sweep.load_probes() if p.id == pid]
    finally:
        sweep.PROBES = saved
    return found[0] if found else next(p for p in sweep.load_probes() if p.id == pid)


def project(pid: str | None) -> tuple[Path, Path]:
    """Where a program is built once natively, and where its variants go:
    the formatter driver's, or a sweep probe's (`--probe`)."""
    if pid is None:
        return FMT, WORK
    where = WORK / ("p-" + pid.replace("/", "-"))
    return where / "base", where


def build(variants: list[str], pid: str | None) -> None:
    t = sweep.run.TARGETS[sweep.TARGETS["native"]]
    home, outs = project(pid)
    if not (home / "program.native-build").exists():
        shutil.rmtree(home, ignore_errors=True)
        if pid is None:
            probe = next(p for p in sweep.load_probes() if p.family == "source" and p.name == "nesting")
            shutil.copytree(sweep.FMT / "src", home / "src")
            shutil.copyfile(sweep.FMT / "native" / "Main.geng", home / "src" / "Main.geng")
            t.write_manifest(home, sweep.fmt_packages(probe))
        else:
            probe = find_probe(pid)
            (home / "src").mkdir(parents=True)
            (home / "src" / "Probe.geng").write_text(sweep.probe_source(probe, False))
            (home / "src" / "Main.geng").write_text(sweep.FORK_MAIN.replace("PLATFORM", sweep.PLATFORMS["native"]))
            t.write_manifest(home, {})
        sweep.sh(t.gren() + ["make", "Main", "--output=program", "--debug-info"], home, sweep.native_env(home / "cc.log"))
    for v in variants:
        out = outs / f"v-{v}"
        shutil.rmtree(out, ignore_errors=True)
        shutil.copytree(home / "program.native-build", out)
        flags = []
        for part in v.split("+"):
            if part.startswith("D"):
                flags.append(f"-{part}")
            elif part != "base":
                if part == "cafs":
                    # What Print.geng's defineCaf would emit: a pointer-shaped
                    # slot in the section the patch forwards precisely.
                    c = (out / "program.c").read_text()
                    (out / "program.c").write_text(re.sub(r"^static void \*(geng_slot_\w+);$", r'static void *\1 __attribute__((section("geng_cafs"), used));', c, flags=re.M))
                subprocess.run(["patch", "-p0", "--no-backup-if-mismatch", str(out / "geng.c"), str(HERE / f"{part}.patch")], check=True, capture_output=True)
        args = (home / "cc.log").read_text().split("\0")[:-1]
        new, skip = [], False
        for a in args:
            if skip:
                new.append(str(out / "program"))
                skip = False
            elif a == "-o":
                new.append(a)
                skip = True
            elif a == "program.native-build" or a.startswith("program.native-build/"):
                new.append(str(out) + a[len("program.native-build"):])
            else:
                new.append(a)
        subprocess.run([str(sweep.run.devbox_bin() / "clang"), *new, *flags], cwd=home, env={**os.environ, **sweep.run.c_env()}, check=True)
        print(out / "program")


NODE: list[str] = []


def node_driver(pid: str | None) -> list[str]:
    """The same program on node: the formatter's `bench/native-fmt/node`
    driver, or the probe, as the sweep builds them."""
    if not NODE:
        sweep.TOOLCHAIN = sweep.toolchain()
        if pid is None:
            probe = next(p for p in sweep.load_probes() if p.family == "source" and p.name == "comments")
            NODE.extend(sweep.build_fmt(probe, "node"))
        else:
            NODE.extend(sweep.build_program(find_probe(pid), "node"))
    return NODE


def measure(variant: str, args: list[str], env_extra: dict[str, str], cap: str, pid: str | None = None) -> dict:
    stats, perf, peak = (WORK / f"{k}.{os.getpid()}" for k in ("stats", "perf", "rss"))
    for p in (stats, perf, peak):
        p.unlink(missing_ok=True)
    env = {**os.environ, "GENG_NURSERY_STATS": str(stats), **env_extra}
    program = node_driver(pid) if variant == "node" else [str(project(pid)[1] / f"v-{variant}" / "program")]
    cmd = sweep.capped([sys.executable, "-I", str(PEAK), str(peak), "perf", "stat", "-x,", "-e", "instructions:u", "-o", str(perf), "--",
                        *program, *args], cap)
    start = time.perf_counter()
    done = subprocess.run(cmd, capture_output=True, text=True, env=env)
    seconds = time.perf_counter() - start
    out = done.stdout
    rss = peak.read_text().strip() if peak.exists() else ""
    if done.returncode != 0 or not out:
        return {"instructions": "", "seconds": f"{seconds:.3f}", "rss": rss, "report": f"failed {done.returncode}: {done.stderr.strip()[-200:]}"}
    r = {"instructions": next(l.split(",")[0] for l in perf.read_text().splitlines() if "instructions" in l), "seconds": f"{seconds:.3f}", "rss": rss}
    if stats.exists():
        for line in stats.read_text().splitlines():
            k, _, v = line.partition(" ")
            if k in STATS:
                r[k] = v
    for p in (stats, perf, peak):
        p.unlink(missing_ok=True)
    first = out.splitlines()[0]
    r["report"] = first if pid else " ".join(first.split(" ")[0:1] + first.split(",")[1:]).strip()
    return r


HEADER = ["name", "series", "size", "variant", "instructions", "seconds", "rss_kb", *STATS, "report"]


def row(name: str, series: str, size: int, variant: str, r: dict) -> str:
    return "\t".join([name, series, str(size), variant, r["instructions"], r["seconds"], r.get("rss", ""), *(r.get(k, "") for k in STATS), r["report"]]) + "\n"


def tree(gen: str, series: str, size: int) -> Path:
    s = dict([series.split("=")]) if series != "-" else {}
    return sweep.fmt_tree(WORK / "inputs" / f"{gen}-{series}" / str(size), sweep.SOURCE_GENERATORS[gen](size, s))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "series", "real", "report"])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--nursery")
    ap.add_argument("--env", action="append", default=[])
    ap.add_argument("--cap", default="4G")
    ap.add_argument("--series", default="comments:KIND=line")
    ap.add_argument("--sizes", default="1000,4000,16000,64000")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    ap.add_argument("--probe", help="a sweep probe's id (canary/remembered-pinned) in place of the formatter")
    a = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    variants = a.variants.split(",")
    if a.command == "build":
        return build(variants, a.probe)
    if a.command == "report":
        return report(Path(a.file))
    env = dict(e.split("=", 1) for e in a.env)
    if a.nursery:
        env["GENG_NURSERY"] = a.nursery
    out = open(a.out or WORK / f"{a.command}.tsv", "w")
    out.write("\t".join(HEADER) + "\n")
    if a.command == "series" and a.probe:
        for series in find_probe(a.probe).series():
            name = sweep.series_name(series)
            for n in (int(x) for x in a.sizes.split(",")):
                for v in variants:
                    r = measure(v, sweep.series_args(series) + [str(n)], env, a.cap, a.probe)
                    out.write(row(a.probe, name, n, v, r))
                    out.flush()
                    print(a.probe, name, n, v, r["instructions"], r["seconds"], r.get("rss"), r.get("report", "")[:60], flush=True)
    elif a.command == "series":
        for spec in a.series.split(","):
            gen, series = spec.split(":")
            for n in (int(x) for x in a.sizes.split(",")):
                for v in variants:
                    r = measure(v, [str(tree(gen, series, n))], env, a.cap)
                    out.write(row(gen, series, n, v, r))
                    out.flush()
                    print(gen, series, n, v, r["instructions"], r["seconds"], r.get("rss"), r.get("report", "")[:60], flush=True)
    elif a.command == "real":
        dirs = [str(REPO / "vendor" / "gren-lang" / "core" / "src"), str(REPO / "vendor" / "gren-lang" / "compiler" / "src")]
        for k in range(a.runs):
            for v in variants:
                r = measure(v, dirs, env, a.cap)
                out.write(row("real", "-", k, v, r))
                out.flush()
                print("real", k, v, r["instructions"], r["seconds"], r.get("rss"), flush=True)


def report(file: Path) -> None:
    lines = file.read_text().splitlines()
    head = lines[0].split("\t")
    for line in lines[1:]:
        f = dict(zip(head, line.split("\t")))
        ins = f["instructions"]
        print(f"{f['name']:9} {f['series']:11} {f['size']:>6} {f['variant']:12} "
              f"{(int(ins) / 1e9 if ins else float('nan')):7.2f}G {float(f['seconds']):7.2f}s {f['rss_kb']:>8}kB "
              + " ".join(f"{k}={f[k]}" for k in head[7:-1] if f.get(k)))


if __name__ == "__main__":
    main()
