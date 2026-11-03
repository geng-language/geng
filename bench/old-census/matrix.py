#!/usr/bin/env python3
"""What exp.py's frees buy (m4-dies-old.md).

    ./matrix.py CORE_BENCH_EXP CORE_VIEW_EXP SELF_EXP SELF_STAGE [--runs N]

Each workload in each GENG_EXP mode, the modes interleaved run by run, in an
8 GB scope. Printed per workload and mode, the median of N runs: the
program's own time where it reports one (core-bench's resizes, the
self-compile's compile) else wall time, user and system time and page faults
(getrusage of the child), full collections and the heap at exit
(GENG_NURSERY_STATS). The resize rows are net of the feeding (`resizes 0`)
for collections and faults, as m4-free.md §FR4's are.
"""

import argparse
import os
import re
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

HOME = Path.home()
RESIZE = HOME / "prj/visiterm/.harness-work/perf/resize"
INPUTS = HOME / "prj/visiterm/.harness-work/perf/inputs"
BACKS = ",".join(str(i) for i in range(37, 14764, 37))
CAP = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G"]


def run(cmd, env, own):
    """One run, waited for here so that its rusage is the child's."""
    stats = tempfile.NamedTemporaryFile(delete=False)
    e = {**os.environ, **env, "GENG_NURSERY_STATS": stats.name}
    start = time.perf_counter()
    pid = os.fork()
    if pid == 0:
        fd = os.open("/dev/null", os.O_WRONLY)
        out = os.open(stats.name + ".out", os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
        os.dup2(out, 1)
        os.dup2(fd, 2)
        os.execvpe(cmd[0], cmd, e)
    _, status, ru = os.wait4(pid, 0)
    wall = time.perf_counter() - start
    text = Path(stats.name + ".out").read_text(errors="replace")
    os.unlink(stats.name + ".out")
    s = dict(l.split() for l in Path(stats.name).read_text().splitlines() if len(l.split()) == 2)
    os.unlink(stats.name)
    if status != 0:
        raise SystemExit(f"!! {cmd} exited {status}")
    return {"ms": own(text) if own else wall * 1000, "user": ru.ru_utime * 1000, "sys": ru.ru_stime * 1000, "faults": ru.ru_minflt,
            "gcs": int(s["collections"]), "heap": int(s["heap_bytes"]) / 1e6}


def resizes(text):
    return float(re.search(r"resizes in (\d+) ms", text).group(1))


def compile_ms(text):
    return float(re.search(r"compile (\d+) ms", text).group(1))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cb")
    p.add_argument("cv")
    p.add_argument("self_")
    p.add_argument("stage")
    p.add_argument("--runs", type=int, default=7)
    p.add_argument("--only")
    a = p.parse_args()
    work = {
        "long-10000, 20 resizes": ([a.cb, str(RESIZE / "long-10000"), "resizes", "20", "80", "50", "2000000000"], resizes,
                                   [a.cb, str(RESIZE / "long-10000"), "resizes", "0", "80", "50", "2000000000"]),
        "long-10000, 100 resizes": ([a.cb, str(RESIZE / "long-10000"), "resizes", "100", "80", "50", "2000000000"], resizes,
                                    [a.cb, str(RESIZE / "long-10000"), "resizes", "0", "80", "50", "2000000000"]),
        "short-10000, 20 resizes": ([a.cb, str(RESIZE / "short-10000"), "resizes", "20", "80", "50", "2000000000"], resizes,
                                    [a.cb, str(RESIZE / "short-10000"), "resizes", "0", "80", "50", "2000000000"]),
        "long-100000, 20 resizes": ([a.cb, str(RESIZE / "long-100000"), "resizes", "20", "80", "50", "2000000000"], resizes,
                                    [a.cb, str(RESIZE / "long-100000"), "resizes", "0", "80", "50", "2000000000"]),
        "gitlog, 20 resizes": ([a.cb, str(INPUTS / "gitlog.txt"), "resizes", "20", "80", "50", "2000000000"], resizes,
                               [a.cb, str(INPUTS / "gitlog.txt"), "resizes", "0", "80", "50", "2000000000"]),
        "frames over gitlog, 399 views": ([a.cv, "160", "50", str(INPUTS / "gitlog.txt"), "16384", "", "focused", "", BACKS], None, None),
        "self-compile": ([a.self_], compile_ms, None),
    }
    for name, (cmd, own, base) in work.items():
        if a.only and a.only not in name:
            continue
        rows = {m: [] for m in (0, 1, 2, 3)}
        bases = {m: [] for m in (0, 1, 2, 3)}
        for _ in range(a.runs):
            for m in (0, 1, 2, 3):
                env = {"GENG_EXP": str(m)}
                if name == "self-compile":
                    env.update({"SELF_IN": a.stage, "SELF_OUT": "/dev/null"})
                rows[m].append(run(CAP + cmd, env, own))
                if base:
                    bases[m].append(run(CAP + base, env, None))
        print(f"\n{name}")
        print(f"  {'mode':<22}{'ms':>8}{'user':>8}{'sys':>7}{'faults':>8}{'full GCs':>9}{'heap MB':>9}")
        labels = {0: "0 as built", 1: "1 builder growth", 2: "2 accumulators", 3: "3 both"}
        for m in (0, 1, 2, 3):
            med = {k: statistics.median(r[k] for r in rows[m]) for k in rows[m][0]}
            if base:
                b = {k: statistics.median(r[k] for r in bases[m]) for k in bases[m][0]}
                for k in ("user", "sys", "faults", "gcs"):
                    med[k] -= b[k]
            print(f"  {labels[m]:<22}{med['ms']:>8.1f}{med['user']:>8.1f}{med['sys']:>7.1f}{med['faults']:>8.0f}{med['gcs']:>9.1f}{med['heap']:>9.1f}")


if __name__ == "__main__":
    main()
