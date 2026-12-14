#!/usr/bin/env python3
"""What the C backend makes of the corpus (`docs/m3-native.md` §NA21).

    ./bench/native-survey/c-size.py [-j N]

Every accept case `geng-c` builds, through `harness/run.py`'s own workspace
and steps, and then:

  - the lines of C `internal/c-backend` prints for it;
  - the primitives and externs the program calls at more than one C
    signature (`--prototypes`' report), which a kernel written by shape has to
    tell apart (§NA16 step 5);
  - clang's and gcc's time to compile the C at -O0 and -O2, for the largest.

A measurement, not a gate: `run.py`'s `geng-c` is the gate.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import os
import queue
import statistics
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "c-size"
C_APP = None


def one(target: run.Target, index: int, case: run.Case) -> dict:
    ws = run.Workspace(target, WORK / f"w{index}")
    ws.stage(case)
    # The stage, which a native `geng make` stops at when asked (§NA25), and
    # then the C backend's driver over it, whose `--prototypes` report is the
    # primitives and externs called at more than one signature.
    passed = f"{run.STAGE_DIR}/passed"
    proc = ws.sh(target.compile_cmd(case.entry_module, "app"), 900, {"GENG_STAGE_WRITE": f"passed:{passed}"})
    if proc.returncode != 0:
        return {"case": case.name, "built": False, "stage": "passes"}
    proc = ws.sh([str(run.devbox_bin() / "node"), str(C_APP), passed, f"{run.STAGE_DIR}/program.c", "--prototypes"], 900)
    if proc.returncode != 0:
        return {"case": case.name, "built": False, "stage": "c backend"}
    out = proc.stdout
    c = (ws.dir / run.STAGE_DIR / "program.c").read_text()
    kept = WORK / "c" / f"{case.name}.c"
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(c)
    return {"case": case.name, "built": True, "lines": c.count("\n"), "poly": out.splitlines()}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("-j", "--jobs", type=int, default=4)
    args = parser.parse_args()
    global C_APP
    target = run.TARGETS["geng-c"]
    C_APP = run.build_c_backend(run.TARGETS["geng-hs"], WORK / "c-backend")
    cases = [c for c in run.load_cases(["accept"]) if all(f in target.features for f in c.requires)]
    slots = queue.Queue()
    for i in range(args.jobs):
        slots.put(i)

    def slotted(case: run.Case) -> dict:
        # A workspace per worker, handed back when the case is done.
        index = slots.get()
        try:
            return one(target, index, case)
        finally:
            slots.put(index)

    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(slotted, cases))
    built = [r for r in results if r["built"]]
    lines = sorted(r["lines"] for r in built)
    print(f"{len(built)} of {len(results)} cases printed as C")
    print(f"lines of C: min {lines[0]}, median {statistics.median(lines):.0f}, max {lines[-1]}, total {sum(lines)}")
    poly: dict[str, set[str]] = {}
    for r in built:
        for line in r["poly"]:
            kind, name, *sigs = line.split()
            poly.setdefault(f"{kind} {name}", set()).update(sigs)
    print(f"called at more than one signature: {len(poly)}")
    for name in sorted(poly):
        print(f"  {name}: {' '.join(sorted(poly[name]))}")
    biggest = max(built, key=lambda r: r["lines"])
    print(f"largest: {biggest['case']}, {biggest['lines']} lines")
    source = WORK / "c" / f"{biggest['case']}.c"
    for cc in ("clang", "gcc"):
        for opt in ("-O0", "-O2"):
            start = time.monotonic()
            proc = subprocess.run(
                [str(run.devbox_bin() / cc), *run.C_FLAGS, opt, "-Wno-unused-command-line-argument", "-c",
                 f"-I{run.C_RUNTIME}", "-o", str(WORK / "big.o"), str(source)],
                env={**os.environ, **run.c_env()}, capture_output=True, text=True,
            )
            took = time.monotonic() - start
            print(f"  {cc} {opt}: {took:.2f} s" + ("" if proc.returncode == 0 else f" (failed: {proc.stderr[:200]})"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
