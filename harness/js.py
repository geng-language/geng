#!/usr/bin/env python3
"""The JavaScript backend in Geng against the compiler binary's own, over the
corpus (`docs/m4-self-host.md` §SH13 to §SH17, Dnene188, Dnene190).

    ./harness/js.py [-j N]

Since the cut (§SH17) a JavaScript build's file is written by the backend in
Geng, so every other gate holds that one. This gate holds it to the binary's
JavaScript, which the binary still writes when no front end takes the
backend's part: `bench/js/run.py` stages every accept case and every
`corpus/browser` case, emits each variant from its stage with the binary,
and has the backend in Geng write the same request; each file has to be the
binary's byte for byte. It runs in dev and under `--optimize`.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-j", "--jobs", type=int, default=4)
    args = parser.parse_args()
    failed = 0
    for mode in ([], ["--optimize"]):
        cmd = [sys.executable, str(REPO / "bench" / "js" / "run.py"), "--jobs", str(args.jobs), *mode]
        print(f"=== {' '.join(['bench/js/run.py', *mode])}", flush=True)
        done = subprocess.run(cmd)
        failed |= done.returncode != 0
    print("js: the backend in Geng writes the binary's JavaScript" if not failed else "js: FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
