#!/usr/bin/env python3
"""Inputs of one terminal operation repeated, for pricing each operation of
visiterm's core alone (docs/m4-visiterm.md §VA15).

    ./bench/core-survey/ops.py DIR [N]     # N copies of each, default 2,000,000

Feed each to the builder probe (visiterm probes/geng/core, probe-hot) under
`perf stat -e instructions:u`, or a smaller N under callgrind, and divide by
N; one operation's price is its file's less the file it adds to (`y_cr`
less `cr` is a one-character print run).
"""
import os
import sys

OPS = {
    "cr": b"\r",
    "lf": b"\n",
    "y_cr": b"y\r",
    "y_cr_lf": b"y\r\n",
    "cup": b"\x1b[10;10H",
    "cell": b"\x1b[10;10Hx",
    "sgr": b"\x1b[38;5;100;48;5;200;1m",
    "line80_cr_lf": b"x" * 80 + b"\r\n",
}

if __name__ == "__main__":
    out = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2_000_000
    os.makedirs(out, exist_ok=True)
    for name, op in OPS.items():
        with open(os.path.join(out, name + ".txt"), "wb") as f:
            f.write(op * n)
