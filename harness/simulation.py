#!/usr/bin/env python3
"""The simulation gate: `harness/simulation/check.sh`, the checks of the
simulation build and `geng simulate` that no corpus case can make (seeds,
lateness, a program's own simulation, the BEAM refused, the search, its
report and replay, faults, stand-ins, a host's files, and the front end built
with `erlc`, `escript` and `clang` recorded; `docs/m4-simulation.md` §SM12 to §SM28).

It joined the gates on 2026-12-15 (`docs/releasing.md` §RL22.12, Dgmk93):
two regressions got past every gate because nothing ran it. The script puts
the devbox's tools on `PATH` itself and is run outside the devbox: the
recorded native build holds an RPATH from the environment it was
made in (§RL22.7).

    harness/simulation.py
"""

import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    start = time.monotonic()
    p = subprocess.run(["bash", str(HERE / "simulation" / "check.sh")], stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(p.stdout, end="")
    passed = sum(1 for l in p.stdout.splitlines() if l.startswith("ok "))
    failed = sum(1 for l in p.stdout.splitlines() if l.startswith("FAIL "))
    print(f"\nsimulation: {passed} passed, {failed} failed, exit {p.returncode}, {time.monotonic() - start:.0f}s")
    sys.exit(1 if p.returncode != 0 or failed else 0)


if __name__ == "__main__":
    main()
