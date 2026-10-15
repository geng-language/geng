#!/usr/bin/env python3
"""What a minor collection spends on a deep stack, and four patches to the
runtime that change it (`docs/m3-scaling.md` §SG11).

    ./stackscan.py build                 the native formatter driver, and a variant of it for each patch
    ./stackscan.py series [--out F.tsv]  §SG10.3's five series at their gate sizes and one 4x past
    ./stackscan.py deep [--out F.tsv]    `nesting` `parens` at 8,192 and 16,384
    ./stackscan.py real [--runs N] [--out F.tsv]   core's and the compiler's sources, as bench/native-fmt does
    ./stackscan.py report F.tsv          each series' points and its steps above size 2

Each variant is the formatter's own C compiled again with one patch applied to
`geng.c` (`bench/sweep/sweep.py`'s `repatch_runtime`, the other way round).
The patches are cumulative: `bitmap` holds `merge`, `statics` and `budget4`
hold `bitmap`, and `statics-budget4` holds `statics` and `budget4`'s line. Every run is in a capped scope under `perf stat -e
instructions:u` with `GENG_NURSERY_STATS` set; `--nursery B` sets
`GENG_NURSERY`. Results go to `.harness-work/scaling/stackscan/`.

The patches are to `geng.c` as at `1f0f630e`. `statics-pinned` landed as
D733–D735 (§SG11.6.1), so they no longer apply to the runtime.
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "bench" / "sweep"))
import sweep  # noqa: E402

WORK = REPO / ".harness-work" / "scaling" / "stackscan"
FMT = WORK / "fmt"
VARIANTS = ["base", "merge", "bitmap", "statics", "budget4", "statics-budget4", "statics-pinned"]
SERIES = [
    ("nesting", "KIND=array", [2, 64, 256, 1024, 4096]),
    ("nesting", "KIND=lambda", [2, 16, 64, 256, 1024]),
    ("nesting", "KIND=parens", [2, 64, 256, 1024, 4096]),
    ("type-depth", "-", [2, 64, 256, 1024, 4096]),
    ("comments", "KIND=nested", [2, 1000, 4000, 16000, 64000]),
]
STATS = ("minors", "pinned", "chunks", "allocated_bytes", "heap_bytes")


def build() -> None:
    probe = next(p for p in sweep.load_probes() if p.family == "source" and p.name == "nesting")
    t = sweep.run.TARGETS[sweep.TARGETS["native"]]
    shutil.rmtree(FMT, ignore_errors=True)
    shutil.copytree(sweep.FMT / "src", FMT / "src")
    shutil.copyfile(sweep.FMT / "native" / "Main.geng", FMT / "src" / "Main.geng")
    t.write_manifest(FMT, sweep.fmt_packages(probe))
    sweep.sh(t.gren() + ["make", "Main", "--output=program", "--debug-info"], FMT, sweep.native_env(FMT / "cc.log"))
    # `statics` cuts Boehm's own tables out of the statics a minor scans; their
    # size is the symbol's.
    nm = subprocess.run(["nm", "-S", str(FMT / "program")], capture_output=True, text=True, check=True).stdout
    size = next(int(f[1], 16) for f in (l.split() for l in nm.splitlines()) if len(f) == 4 and f[3] == "GC_arrays")
    for v in VARIANTS:
        out = WORK / f"v-{v}"
        shutil.rmtree(out, ignore_errors=True)
        shutil.copytree(FMT / "program.native-build", out)
        if v != "base":
            subprocess.run(["patch", "-p0", "--no-backup-if-mismatch", str(out / "geng.c"), str(HERE / f"{v}.patch")], check=True, capture_output=True)
        args = (FMT / "cc.log").read_text().split("\0")[:-1]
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
        extra = [f"-DGENG_GC_ARRAYS_SIZE={size}"] if v.startswith("statics") else []
        subprocess.run([str(sweep.run.devbox_bin() / "clang"), *new, *extra], cwd=FMT, env={**os.environ, **sweep.run.c_env()}, check=True)
        print(out / "program")


def measure(variant: str, args: list[str], nursery: str | None = None) -> dict:
    stats, perf = WORK / "stats", WORK / "perf"
    for p in (stats, perf):
        p.unlink(missing_ok=True)
    env = {**os.environ, "GENG_NURSERY_STATS": str(stats)}
    if nursery:
        env["GENG_NURSERY"] = nursery
    cmd = sweep.capped(["perf", "stat", "-x,", "-e", "instructions:u", "-o", str(perf), "--", str(WORK / f"v-{variant}" / "program"), *args], "8G")
    start = time.perf_counter()
    done = subprocess.run(cmd, capture_output=True, text=True, env=env)
    seconds = time.perf_counter() - start
    out = done.stdout
    if done.returncode != 0 or not out:
        return {"instructions": "", "seconds": f"{seconds:.3f}", "report": f"failed {done.returncode}: {done.stderr.strip()[-200:]}"}
    r = {"instructions": next(l.split(",")[0] for l in perf.read_text().splitlines() if "instructions" in l), "seconds": f"{seconds:.3f}"}
    for line in stats.read_text().splitlines():
        k, _, v = line.partition(" ")
        if k in STATS:
            r[k] = v
    # The driver's report, its time taken out, which every variant must print alike.
    r["report"] = " ".join(out.splitlines()[0].split(" ")[0:1] + out.splitlines()[0].split(",")[1:]).strip()
    return r


def row(name: str, series: str, size: int, variant: str, r: dict) -> str:
    return "\t".join([name, series, str(size), variant, r["instructions"], r["seconds"], *(r.get(k, "") for k in STATS), r["report"]]) + "\n"


def tree(gen: str, series: str, size: int) -> Path:
    s = dict([series.split("=")]) if series != "-" else {}
    return sweep.fmt_tree(WORK / "inputs" / f"{gen}-{series}" / str(size), sweep.SOURCE_GENERATORS[gen](size, s))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "series", "deep", "real", "report"])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--nursery")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    a = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    variants = a.variants.split(",")
    if a.command == "build":
        return build()
    if a.command == "report":
        return report(Path(a.file))
    out = open(a.out or WORK / f"{a.command}.tsv", "w")
    if a.command == "series":
        for gen, series, sizes in SERIES:
            for n in sizes:
                for v in variants:
                    out.write(row(gen, series, n, v, measure(v, [str(tree(gen, series, n))], a.nursery)))
                    out.flush()
    elif a.command == "deep":
        for n in (8192, 16384):
            for v in variants:
                out.write(row("nesting", "KIND=parens", n, v, measure(v, [str(tree("nesting", "KIND=parens", n))], a.nursery)))
                out.flush()
    elif a.command == "real":
        dirs = [str(REPO / "vendor" / "gren-lang" / "core" / "src"), str(REPO / "vendor" / "gren-lang" / "compiler" / "src")]
        for k in range(a.runs):
            for v in variants:
                out.write(row("real", "-", k, v, measure(v, dirs, a.nursery)))
                out.flush()


def report(file: Path) -> None:
    points: dict = {}
    for line in file.read_text().splitlines():
        f = line.split("\t")
        points.setdefault((f[0], f[1], f[3]), {})[int(f[2])] = int(f[4])
    for (name, series, v), p in points.items():
        sizes = sorted(p)
        if name == "real":
            xs = [p[n] for n in sizes]
            print(f"{name:10} {v:8} median {sorted(xs)[len(xs) // 2] / 1e9:.2f}G")
            continue
        work = [p[n] - p[sizes[0]] for n in sizes[1:]]
        steps = " ".join(f"{work[i + 1] / work[i]:.2f}" for i in range(len(work) - 1))
        print(f"{name:10} {series:12} {v:8} " + " ".join(f"{n}:{p[n] / 1e6:.0f}M" for n in sizes[1:]) + f"  steps {steps}")


if __name__ == "__main__":
    main()
