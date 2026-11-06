#!/usr/bin/env python3
"""Run every gate at once, each into a log of its own.

    ./harness/gates.py                    # all eighteen, at the same time
    ./harness/gates.py --build            # `devbox run build` in the fork first
    ./harness/gates.py -g core-golden -g fmt
    ./harness/gates.py -j 4               # each gate's own worker count (default 3)

`CLAUDE.md` names the gates, and a change is not finished until all of them
agree. Run one after another they took about 34 minutes on a 16-CPU machine,
with most of it one CPU at a time. Here they run concurrently, and the five
that compile case after case also split their own work across workers
(`-j`). What makes that safe is written down in `harness/README.md`, under
"Running the gates together": every gate has a work directory of its own, a
gate that deletes a compiler cache gives each worker a `GENG_HOME` of its own,
and the one cache every gate shares, the dependencies' artifacts under
`~/.cache/geng`, is written by rename (D101).

Measured on 2026-09-13 on 16 CPUs: all seven gates then defined took 456 s with `-j 8` and
452 s with `-j 3`, with the load average near 19 both times. The machine is
saturated either way, so the default is the smaller number: fewer processes and
less memory for the same time. What is left is CPU work, and 96% of a cold
compile's CPU is the Haskell backend, which `build_dev_bin.sh` built `-O0` then;
since D691 `devbox run build` builds it `-O2`.

**`suites` runs first, alone** (`m1b-test.md` §TS10.6). Some of the packages'
own tests measure wall-clock time: `core`'s integration tests hold
`Task.concurrent` to a bound, and `compiler-node`'s lock tests race two
processes. At a load average of 20 they failed while the other nine gates ran
beside them, and passed alone. So the one gate that measures time is given a
quiet machine, which costs its own minute or so, and the other nine start when
it is done.

The logs are `.harness-work/gates/<gate>.log`. Each gate's last line is printed
when it finishes, and the run fails if any gate does.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
LOGS = REPO / ".harness-work" / "gates"
FORK = REPO / "vendor" / "gren-lang" / "compiler"

# In the order `CLAUDE.md` lists them. `run.py` has always taken `-j`; the other
# gates that compile case after case took it when this driver was written, and
# `native.py` has ten programs and the primitive differential, three compiles each, and runs in about two minutes. `proto.py` runs the front
# end once per `.proto` file and takes about ten seconds (`m1b-protobuf.md` §Q17).
# `suites.py` builds and runs seven packages' own suites, and `-j` is how many
# of them at once. `beam.py` compiles the BEAM runtime and runs its rules, and
# then compiles every accept case to a stage directory and holds the Geng
# linker to the compiler's own link; `-j` is how many cases at once. `fmt-fuzz.py` builds the formatter's CLI and runs its
# fuzzers over Geng's syntax, and `-j` is each fuzzer's workers
# (`m1a-fmt.md` §F18); `scaling.py` counts each sweep probe's work at three
# sizes, and `-j` is how many points run at once (`m3-scaling.md` §SG10); it builds the CLI's `app` that `suites`' `format-cli`
# also builds, which is safe because `suites` runs alone, first.
GATES = {
    "run": ["run.py"],
    # D659: the accept cases under `--optimize`, on the three targets a
    # program ships to, in a work directory of its own (m3-closeout.md §CL11).
    "optimize": ["run.py", "--optimize", "-k", "accept", "-t", "geng-hs", "-t", "geng-beam", "-t", "geng-c"],
    "core-golden": ["core-golden.py"],
    "fmt": ["fmt.py"],
    "native": ["native.py"],
    "wire": ["wire.py"],
    "cache": ["cache.py"],
    "proto": ["proto.py"],
    "resolve": ["resolve.py"],
    # The refinement checker's reports over corpus/refine/ (m4-refine.md §RF19).
    "refine": ["refine.py"],
    # Every question the checker puts to its solver, put to Z3 (m4-refine.md §RF25, D803).
    "oracle": ["oracle.py"],
    # The ownership checker's refusals over corpus/own/, each case built cold
    # and warm (m4-own.md §OW27).
    "own": ["own.py"],
    # The quadratic shapes report over corpus/quad/ (m4-quadratic.md §QD12, D1070).
    "quad": ["quad.py"],
    # corpus/browser/ in Playwright's Chromium, Firefox and WebKit (browser.md
    # §BR8, D1098).
    "browser": ["browser.py"],
    "suites": ["suites.py"],
    "beam": ["beam.py"],
    "embed": ["embed.py"],
    "scaling": ["scaling.py"],
    "fmt-fuzz": ["fmt-fuzz.py"],
}
TAKES_JOBS = {"run", "optimize", "core-golden", "fmt", "wire", "cache", "suites", "beam", "embed", "scaling", "fmt-fuzz"}


# Gates that measure wall-clock time, and so run alone before the rest.
QUIET = ("suites",)


def last_line(path: Path) -> str:
    lines = [l for l in path.read_text(errors="replace").splitlines() if l.strip()]
    return lines[-1].strip() if lines else ""


def run_gate(name: str, jobs: int) -> tuple[str, int, float]:
    cmd = [sys.executable, str(HERE / GATES[name][0])] + GATES[name][1:]
    if name in TAKES_JOBS:
        cmd += ["-j", str(jobs)]
    log = LOGS / f"{name}.log"
    start = time.monotonic()
    with log.open("wb") as out:
        code = subprocess.run(cmd, cwd=REPO, stdout=out, stderr=subprocess.STDOUT).returncode
    return name, code, time.monotonic() - start


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-g", "--gate", action="append", choices=list(GATES), help="gate(s) to run")
    ap.add_argument("--build", action="store_true", help="devbox run build in the fork first")
    ap.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=3,
        help="workers inside each gate that takes them (default 3)",
    )
    args = ap.parse_args()

    LOGS.mkdir(parents=True, exist_ok=True)
    names = args.gate or list(GATES)

    if args.build:
        log = LOGS / "build.log"
        start = time.monotonic()
        with log.open("wb") as out:
            code = subprocess.run(
                ["devbox", "run", "build"], cwd=FORK, stdout=out, stderr=subprocess.STDOUT
            ).returncode
        print(f"[{'  ok  ' if code == 0 else ' FAIL '}] build  {time.monotonic() - start:5.0f}s")
        if code != 0:
            print(f"         see {log.relative_to(REPO)}")
            return 1

    print(f"running {', '.join(names)}; logs in {LOGS.relative_to(REPO)}/")
    start = time.monotonic()
    failed = []

    def report(name: str, code: int, seconds: float) -> None:
        if code != 0:
            failed.append(name)
        status = "  ok  " if code == 0 else " FAIL "
        print(f"[{status}] {name:12} {seconds:5.0f}s  {last_line(LOGS / f'{name}.log')}")
        sys.stdout.flush()

    alone = [n for n in names if n in QUIET]
    together = [n for n in names if n not in QUIET]
    for name in alone:
        report(*run_gate(name, args.jobs))
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(together))) as ex:
        futures = [ex.submit(run_gate, n, args.jobs) for n in together]
        for future in concurrent.futures.as_completed(futures):
            report(*future.result())

    print(f"\n{len(names) - len(failed)}/{len(names)} gates pass in {time.monotonic() - start:.0f}s")
    if failed:
        print("failed: " + ", ".join(f"{n} ({(LOGS / f'{n}.log').relative_to(REPO)})" for n in failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
