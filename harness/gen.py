#!/usr/bin/env python3
"""The generated programs as a release gate (`docs/m4-test-gaps.md` §TG6.14,
Dgmk139): a fixed set of `gen_programs.py`'s programs on the three targets a
program ships to, with `Core.Lint` after every pass.

    ./harness/gen.py                       # seed 3, 200 programs, about 40 minutes at -j 3
    ./harness/gen.py --seed 41 --count 1000   # a long run on new seeds

The programs are written under `.harness-work/gen/` and are the same for the
same seed. A failure is shrunk with `gen_programs.py --split`. It is in
`gates.py`'s release set, not in every run."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / ".harness-work" / "gen"
TARGETS = ("geng-hs", "geng-beam", "geng-c")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("-j", "--jobs", type=int, default=4)
    ap.add_argument("-t", action="append", help="targets (default: geng-hs, geng-beam, geng-c)")
    a = ap.parse_args()
    out = WORK / f"seed-{a.seed}"
    shutil.rmtree(out, ignore_errors=True)
    subprocess.run([sys.executable, str(HERE / "gen_programs.py"), str(out), str(a.seed), str(a.count)], check=True)
    cases = sorted(str(p) for p in out.iterdir() if p.is_dir())
    targets = a.t or list(TARGETS)
    cmd = [sys.executable, str(HERE / "gen_run.py"), "--lint", "-j", str(a.jobs)]
    for t in targets:
        cmd += ["-t", t]
    code = subprocess.run(cmd + cases).returncode
    print(f"gen: {len(cases)} programs of seed {a.seed} on {len(targets)} targets, {'all pass' if code == 0 else 'some fail'}")
    return code


if __name__ == "__main__":
    sys.exit(main())
