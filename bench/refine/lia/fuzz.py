#!/usr/bin/env python3
"""Random linear integer problems, answered by Z3 and by the Omega test
prototype, compared (docs/m4-refine.md §RF9).

    fuzz.py LIA Z3 [-n N] [--seed S] [--keep DIR]

LIA is the prototype built from bench/refine/lia, Z3 a z3 binary. Each problem
is one SMT-LIB file of many push/pop scopes, so the prototype starts once.
The problems are drawn to reach the parts of the Omega test that the census's
conditions do not: coefficients other than 1 (the dark and grey shadows),
equalities with no unit coefficient (the mod-hat step), `div` by a constant,
and disjunctions; every variable is bounded, so each problem is decidable by
a search and the answers have a ground truth beyond the two solvers.
"""
import argparse
import re
import pathlib
import random
import subprocess
import tempfile
import time


def num(n):
    return str(n) if n >= 0 else f"(- {-n})"


def term(rng, names):
    picked = rng.sample(names, rng.randint(1, len(names)))
    parts = []
    for n in picked:
        c = rng.choice([1, -1, 2, -2, 3, -3, 5, -7, 11, 13, -17]) if rng.random() < 0.7 else rng.randint(-40, 40) or 1
        parts.append(n if c == 1 else f"(* {c} {n})" if c > 0 else f"(* (- {-c}) {n})")
    if rng.random() < 0.15:
        parts.append(f"(div {rng.choice(names)} {rng.choice([2, 3, 4, 7])})")
    k = rng.randint(-60, 60)
    parts.append(str(k) if k >= 0 else f"(- {-k})")
    return "(+ " + " ".join(parts) + ")" if len(parts) > 1 else parts[0]


def atom(rng, names):
    op = rng.choice(["<", "<=", ">", ">=", "<=", "=", "="])
    return f"({op} {term(rng, names)} {term(rng, names)})"


def formula(rng, names, depth=0):
    r = rng.random()
    if depth < 2 and r < 0.15:
        return f"(or {formula(rng, names, depth + 1)} {formula(rng, names, depth + 1)})"
    if depth < 2 and r < 0.22:
        return f"(not {formula(rng, names, depth + 1)})"
    return atom(rng, names)


def problem(rng):
    names = [f"x{i}" for i in range(rng.randint(2, 4))]
    lines = ["(push 1)"] + [f"(declare-const {n} Int)" for n in names]
    bound = rng.choice([20, 100, 2**31])
    for n in names:
        lines.append(f"(assert (and (<= (- {bound}) {n}) (<= {n} {bound - 1})))")
    for _ in range(rng.randint(1, 5)):
        lines.append(f"(assert {formula(rng, names)})")
    lines += ["(check-sat)", "(pop 1)"]
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lia")
    ap.add_argument("z3")
    ap.add_argument("-n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--keep", type=pathlib.Path)
    ap.add_argument("--timeout", type=float, default=10.0)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    work = args.keep or pathlib.Path(tempfile.mkdtemp())
    work.mkdir(parents=True, exist_ok=True)
    problems = [problem(rng) for _ in range(args.n)]
    counts, slow, wrong = {}, [], 0
    models_ok = models_bad = 0
    times = {"z3": 0.0, "prototype": 0.0}
    for i, lines in enumerate(problems):
        path = work / f"p{i}.smt2"
        path.write_text("(set-logic ALL)\n" + "\n".join(lines) + "\n")
        t0 = time.perf_counter()
        w = subprocess.run([args.z3, str(path)], capture_output=True, text=True, timeout=60).stdout.strip()
        t1 = time.perf_counter()
        try:
            g = subprocess.run([args.lia, str(path), "1", "--model"], capture_output=True, text=True, timeout=args.timeout).stdout.strip()
        except subprocess.TimeoutExpired:
            g = "timeout"
        if g.startswith("sat ("):
            model = dict(re.findall(r"\(([^\s()]+) (-?\d+)\)", g))
            g = "sat"
            names = re.findall(r"\(declare-const (\S+) Int\)", "\n".join(lines))
            fixed = [f"(assert (= {n} {num(int(model.get(n, 0)))}))" for n in names]
            check = path.with_suffix(".model.smt2")
            body = [l for l in lines if l not in ("(check-sat)", "(pop 1)")]
            check.write_text("(set-logic ALL)\n" + "\n".join(body + fixed + ["(check-sat)"]) + "\n")
            verdict = subprocess.run([args.z3, str(check)], capture_output=True, text=True, timeout=60).stdout.strip()
            if verdict == "sat":
                models_ok += 1
                check.unlink()
            else:
                models_bad += 1
                print(f"  BAD MODEL {check}")
        t2 = time.perf_counter()
        times["z3"] += t1 - t0
        times["prototype"] += t2 - t1
        if t2 - t1 > 1.0:
            slow.append((t2 - t1, path.name))
        counts[(w, g)] = counts.get((w, g), 0) + 1
        if g in ("sat", "unsat") and w != g:
            wrong += 1
            print(f"  WRONG {path}: z3 {w}, prototype {g}")
        elif g in ("sat", "unsat"):
            path.unlink()
    print(f"{args.n} problems, seed {args.seed}: z3 {times['z3']:.2f} s, prototype {times['prototype']:.2f} s, one process each")
    for (w, g), n in sorted(counts.items()):
        print(f"  z3 {w:6} prototype {g:8} {n}")
    print(f"disagreements: {wrong}; slower than 1 s: {len(slow)} {sorted(slow, reverse=True)[:5]}")
    print(f"models: {models_ok} satisfy their problem, {models_bad} do not")


if __name__ == "__main__":
    main()
