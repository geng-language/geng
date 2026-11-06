#!/usr/bin/env python3
"""What a change to a published refinement means for semver, decided by
entailment (docs/m4-refine.md §RF11).

    cases.py --z3 Z3

A caller's proof of an argument refinement still holds after a release when
the old refinement implies the new one (the new one asks no more); a caller's
use of a result refinement still holds when the new one implies the old (the
new one promises no less). Each case is a function's refinement before and
after, and the magnitude those rules give: PATCH when both directions hold
(the same fact, written differently), MINOR when only the compatible one
does, MAJOR otherwise, and MAJOR when the solver cannot decide.
"""
import argparse
import subprocess
import tempfile
import pathlib

MAX = 2**31 - 1

# (name, where the refinement is, variables, old, new); a refinement is an
# SMT-LIB formula over the variables, with "len" a length.
CASES = [
    ("getProven, the same fact rewritten", "argument", ["i", "len"],
     "(and (<= 0 i) (< i len))", "(and (<= 0 i) (<= i (- len 1)))"),
    ("getProven, a negative index from the end allowed", "argument", ["i", "len"],
     "(and (<= 0 i) (< i len))", "(and (<= (- len) i) (< i len))"),
    ("getProven, the last four bytes kept back", "argument", ["i", "len"],
     "(and (<= 0 i) (< i len))", "(and (<= 0 i) (< i (- len 4)))"),
    ("a refinement added where there was none", "argument", ["i", "len"],
     "true", "(<= 0 i)"),
    ("a refinement removed", "argument", ["i", "len"],
     "(<= 0 i)", "true"),
    ("fixed32: offset + 4 within, both ways", "argument", ["at", "len"],
     "(and (<= 0 at) (<= at (- len 4)))", "(and (<= 0 at) (<= (+ at 4) len))"),
    ("a result promised non-empty, then also at most n", "result", ["r", "n"],
     "(<= 1 r)", "(and (<= 1 r) (<= r n))"),
    ("a result promise weakened", "result", ["r", "n"],
     "(and (<= 1 r) (<= r n))", "(<= 0 r)"),
    ("a different fact, neither implies the other", "argument", ["i", "len"],
     "(< i len)", "(<= 0 i)"),
]


def implies(z3, names, a, b):
    lines = ["(set-logic QF_LIA)"]
    for n in names:
        lines.append(f"(declare-const {n} Int)")
        low = 0 if n == "len" else -(2**31)
        lines.append(f"(assert (and (<= (- {-low}) {n}) (<= {n} {MAX})))" if low < 0 else f"(assert (and (<= 0 {n}) (<= {n} {MAX})))")
    lines.append(f"(assert {a})")
    lines.append(f"(assert (not {b}))")
    lines.append("(check-sat)")
    path = pathlib.Path(tempfile.mkdtemp()) / "q.smt2"
    path.write_text("\n".join(lines) + "\n")
    out = subprocess.run([z3, str(path)], capture_output=True, text=True).stdout.strip()
    return {"unsat": True, "sat": False}.get(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--z3", required=True)
    args = ap.parse_args()
    print(f"{'case':55} {'where':9} {'old=>new':9} {'new=>old':9} magnitude")
    for name, where, names, old, new in CASES:
        fwd = implies(args.z3, names, old, new)
        back = implies(args.z3, names, new, old)
        if fwd is None or back is None:
            mag = "MAJOR (undecided)"
        elif fwd and back:
            mag = "PATCH"
        elif where == "argument":
            mag = "MINOR" if fwd else "MAJOR"
        else:
            mag = "MINOR" if back else "MAJOR"
        print(f"{name:55} {where:9} {str(fwd):9} {str(back):9} {mag}")


if __name__ == "__main__":
    main()
