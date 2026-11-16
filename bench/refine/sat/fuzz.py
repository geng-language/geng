#!/usr/bin/env python3
"""m4-refine-wrap.md §WR22: the SAT prototype against Z3 on random CNF.

    ./fuzz.py SAT Z3 [-n N] [--seed S] [--vars LO HI] [--ratio R] [--width K] [--plain]

Writes N random K-CNF problems (default 3) of LO to HI variables with R
clauses a variable (4.26 by default, where random 3-SAT is hardest); one
problem in five has a few clauses of one or two literals, and a clause in
fifty a repeated literal or one in a hundred a tautology, unless `--plain`.
`SAT` (the native prototype `run.py` builds) and Z3 each answer every one. Every answer must agree, and the prototype checks each of
its models against every clause itself. Prints the count of each answer and
the totals of conflicts and time.
"""

import argparse
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def problem(rng, vars_, ratio, width, plain):
    clauses = []
    # a problem in five has a few short clauses, which most often settle it
    short = not plain and rng.random() < 0.2
    for _ in range(max(1, round(vars_ * ratio))):
        k = width
        roll = rng.random() if short else 1.0
        if roll < 0.01:
            k = 1
        elif roll < 0.05:
            k = 2
        clause = [rng.choice([-1, 1]) * rng.randint(1, vars_) for _ in range(k)]
        roll = 1.0 if plain else rng.random()
        if roll < 0.02:
            clause.append(clause[0])
        elif roll < 0.03:
            clause.append(-clause[0])
        clauses.append(clause)
    return "p cnf %d %d\n" % (vars_, len(clauses)) + "".join(" ".join(map(str, c)) + " 0\n" for c in clauses)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sat")
    ap.add_argument("z3")
    ap.add_argument("-n", type=int, default=500)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--vars", type=int, nargs=2, default=[5, 120])
    ap.add_argument("--ratio", type=float, default=4.26)
    ap.add_argument("--width", type=int, default=3)
    ap.add_argument("--plain", action="store_true", help="no short, repeated or tautological clauses")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    counts = {}
    ours = theirs = 0.0
    conflicts = 0
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "p.cnf"
        for i in range(args.n):
            text = problem(rng, rng.randint(*args.vars), args.ratio, args.width, args.plain)
            path.write_text(text)
            t = time.perf_counter()
            done = subprocess.run([args.sat, str(path)], capture_output=True, text=True)
            ours += time.perf_counter() - t
            t = time.perf_counter()
            want = subprocess.run([args.z3, "-dimacs", str(path)], capture_output=True, text=True).stdout.split("\n")[0]
            theirs += time.perf_counter() - t
            got = done.stdout.split("\n")[0]
            if done.returncode != 0 or got != want:
                keep = Path(f"fuzz-failure-{args.seed}-{i}.cnf")
                keep.write_text(text)
                sys.exit(f"!! problem {i}: prototype {got!r} {done.stderr.strip()!r}, Z3 {want!r}; kept as {keep}")
            conflicts += int(next(l for l in done.stdout.split("\n") if l.startswith("c conflicts")).split()[2])
            counts[got] = counts.get(got, 0) + 1
    print("%d problems, seed %d: %s; %d conflicts; prototype %.2f s, Z3 %.2f s, each a process"
          % (args.n, args.seed, ", ".join("%s %d" % kv for kv in sorted(counts.items())), conflicts, ours, theirs))


if __name__ == "__main__":
    main()
