#!/usr/bin/env python3
"""The census's bounds facts as verification conditions under four models of
Int, run through Z3 and cvc5 (docs/m4-refine.md §RF8).

    models.py [--z3 PATH] [--cvc5 PATH] [--keep DIR]

Each case is a fact a refinement checker would have to prove at a call site in
Geng's own code: the path's tests, the values in scope with what is known
about them, the arithmetic the program does, and the reads it must show are in
bounds. The four models:

  M0  unbounded   Int is a mathematical integer. Liquid Haskell's model.
                  Unsound for Geng: it proves facts that wrap at run time.
  M1  obligation  Int is a mathematical integer held to [-2^31, 2^31 - 1];
                  every + and - the program does must be shown not to leave
                  that range from the facts at that point, and is then exact.
  M2  wrap        Int is a 32-bit two's-complement bit vector; + and - wrap,
                  and the reads must be in bounds under the wrapped values.
  M3  capped      M1, with every measure (a length) at most 2^30 - 1, as it
                  would be if the runtime refused to build anything longer.

A case is `proved` under a model when every condition is unsatisfiable, that
is, no counterexample exists. Linear integer arithmetic for M0, M1 and M3
(QF_LIA, with division by a constant as SMT-LIB's `div`), bit vectors for M2
(QF_BV).
"""
import argparse
import pathlib
import subprocess
import tempfile
import time

MIN, MAX = -(2**31), 2**31 - 1
CAP = 2**30 - 1

# Expressions are tuples: ("var", n), ("int", k), ("+", a, b), ("-", a, b),
# ("*k", k, a) multiplication by a constant, ("div", a, k), and comparisons
# ("<", a, b), ("<=", a, b), and ("and", ...), ("or", ...), ("not", a).


def v(n):
    return ("var", n)


def k(n):
    return ("int", n)


def add(a, b):
    return ("+", a, b)


def sub(a, b):
    return ("-", a, b)


def lt(a, b):
    return ("<", a, b)


def le(a, b):
    return ("<=", a, b)


def AND(*xs):
    return ("and",) + xs


def NOT(a):
    return ("not", a)


class Case:
    """One call site.

    ints:     the Int values in scope
    measures: the subset of ints that are lengths (>= 0 always; capped in M3)
    known:    what is known before the tests, from refinements on the
              arguments: a loop's invariant, a measure's relation to a cursor
    tests:    the path's conditions, in the order the program tests them
    reads:    (index, measure) pairs that must be in bounds, 0 <= i < m
    ensures:  further facts the site must show (a recursive call's invariant,
              a slice's end)
    """

    def __init__(self, name, where, ints, measures, known, tests, reads=(), ensures=(), note=""):
        self.name, self.where, self.note = name, where, note
        self.ints, self.measures = ints, measures
        self.known, self.tests = list(known), list(tests)
        self.reads, self.ensures = list(reads), list(ensures)


CASES = [
    Case(
        "probe-sub",
        "bench/refine/lowered fixed32",
        ["at", "len"], ["len"], [],
        [le(k(0), v("at")), le(v("at"), sub(v("len"), k(4)))],
        reads=[(v("at"), v("len")), (add(v("at"), k(3)), v("len"))],
        note="the subtraction form: at <= length - 4",
    ),
    Case(
        "probe-sum",
        "the same test written as people write it",
        ["at", "len"], ["len"], [],
        [le(k(0), v("at")), le(add(v("at"), k(4)), v("len"))],
        reads=[(v("at"), v("len")), (add(v("at"), k(3)), v("len"))],
        note="at + 4 <= length, at unconstrained but for the test",
    ),
    Case(
        "cursor-sum",
        "packages/protobuf/src/Protobuf/Wire.geng:264",
        ["at", "len"], ["len"], [le(k(0), v("at")), le(v("at"), v("len"))],
        [NOT(lt(v("len"), add(v("at"), k(8))))],
        reads=[(v("at"), v("len")), (add(v("at"), k(7)), v("len"))],
        note="a cursor known to be in the input; not (at + 8 > length)",
    ),
    Case(
        "loop-step",
        "bench/refine/lowered sumFrom",
        ["at", "len"], ["len"], [le(k(0), v("at")), le(v("at"), v("len"))],
        [lt(v("at"), v("len"))],
        reads=[(v("at"), v("len"))],
        ensures=[AND(le(k(0), add(v("at"), k(1))), le(add(v("at"), k(1)), v("len")))],
        note="test, read, recurse at + 1 under the invariant 0 <= at <= length",
    ),
    Case(
        "index-plus-one",
        "vendor/gren-lang/core/src/Bytes.geng:423",
        ["index", "count"], ["count"], [le(k(0), v("index")), lt(v("index"), v("count"))],
        [lt(add(v("index"), k(1)), v("count"))],
        reads=[(add(v("index"), k(1)), v("count"))],
        note="index + 1 < count under index < count",
    ),
    Case(
        "midpoint",
        "a binary search, lo + hi halved (gren-format-lib RenderTree.geng:387)",
        ["lo", "hi", "len"], ["len"],
        [le(k(0), v("lo")), le(v("lo"), v("hi")), lt(v("hi"), v("len"))],
        [],
        reads=[(("div", add(v("lo"), v("hi")), 2), v("len"))],
        note="(lo + hi) // 2, the classic overflow",
    ),
    Case(
        "midpoint-safe",
        "the same, lo + (hi - lo) // 2",
        ["lo", "hi", "len"], ["len"],
        [le(k(0), v("lo")), le(v("lo"), v("hi")), lt(v("hi"), v("len"))],
        [],
        reads=[(add(v("lo"), ("div", sub(v("hi"), v("lo")), 2)), v("len"))],
    ),
    Case(
        "append-index",
        "a read of a ++ b at i < length a + length b",
        ["i", "la", "lb"], ["la", "lb"], [],
        [le(k(0), v("i")), lt(v("i"), add(v("la"), v("lb")))],
        reads=[(v("i"), add(v("la"), v("lb")))],
        note="the length of an append is a sum of two measures",
    ),
    Case(
        "decode-bytes",
        "vendor/gren-lang/core/src/Bytes/Decode.geng:396 (the crash)",
        ["offset", "n", "len"], ["len"], [le(k(0), v("offset")), le(v("offset"), v("len"))],
        [NOT(lt(v("n"), k(0))), NOT(lt(v("len"), add(v("offset"), v("n"))))],
        ensures=[le(v("offset"), add(v("offset"), v("n"))), le(add(v("offset"), v("n")), v("len"))],
        note="not (length < offset + n); the slice must have start <= end <= length",
    ),
    Case(
        "decode-bytes-fixed",
        "the same, n tested against length - offset",
        ["offset", "n", "len"], ["len"], [le(k(0), v("offset")), le(v("offset"), v("len"))],
        [NOT(lt(v("n"), k(0))), NOT(lt(sub(v("len"), v("offset")), v("n")))],
        ensures=[le(v("offset"), add(v("offset"), v("n"))), le(add(v("offset"), v("n")), v("len"))],
    ),
    Case(
        "protobuf-length",
        "packages/protobuf/src/Protobuf/Decode.geng:955",
        ["lengthEnd", "length", "len"], ["len"],
        [le(k(0), v("lengthEnd")), le(v("lengthEnd"), v("len"))],
        [le(k(0), v("length")), NOT(lt(v("len"), add(v("lengthEnd"), v("length"))))],
        ensures=[le(v("lengthEnd"), add(v("lengthEnd"), v("length"))), le(add(v("lengthEnd"), v("length")), v("len"))],
        note="end = lengthEnd + length, refused only when end > length",
    ),
    Case(
        "fuzz-weights",
        "vendor/gren-lang/test/src/Fuzz.geng:1212",
        ["w1", "w2", "w3"], [], [le(k(1), v("w1")), le(k(1), v("w2")), le(k(1), v("w3"))],
        [],
        ensures=[le(v("w1"), add(add(v("w1"), v("w2")), v("w3")))],
        note="three weights of at least 1 sum to at least the first",
    ),
    Case(
        "hex-escape",
        "vendor/gren-lang/compiler/src/Proto/Lexer.geng:455",
        ["d0", "d1"], [], [le(k(0), v("d0")), le(v("d0"), k(15)), le(k(0), v("d1")), le(v("d1"), k(2**28 - 1))],
        [NOT(lt(k(0x10FFFF), add(("*k", 2**28, v("d0")), v("d1"))))],
        ensures=[le(k(0), add(("*k", 2**28, v("d0")), v("d1")))],
        note="eight hex digits as d0 * 16^7 + the rest; a code that passed <= 0x10FFFF must be >= 0",
    ),
    Case(
        "count-plus-piece",
        "packages/os/src/Os/Process.geng (the captured-output limit)",
        ["count", "piece", "limit"], ["piece"], [le(k(0), v("count")), le(v("count"), v("limit"))],
        [NOT(lt(v("limit"), add(v("count"), v("piece"))))],
        ensures=[le(v("count"), add(v("count"), v("piece"))), le(add(v("count"), v("piece")), v("limit"))],
        note="count + length piece > limit refuses a piece that would pass the limit",
    ),
]


# ---------------------------------------------------------------- SMT-LIB


def lia(e):
    t = e[0]
    if t == "var":
        return e[1]
    if t == "int":
        return str(e[1]) if e[1] >= 0 else f"(- {-e[1]})"
    if t in ("+", "-"):
        return f"({t} {lia(e[1])} {lia(e[2])})"
    if t == "*k":
        return f"(* {e[1]} {lia(e[2])})"
    if t == "div":
        return f"(div {lia(e[1])} {e[2]})"
    if t in ("<", "<="):
        return f"({t} {lia(e[1])} {lia(e[2])})"
    if t == "and":
        return "(and " + " ".join(lia(x) for x in e[1:]) + ")" if len(e) > 1 else "true"
    if t == "or":
        return "(or " + " ".join(lia(x) for x in e[1:]) + ")"
    if t == "not":
        return f"(not {lia(e[1])})"
    raise ValueError(e)


def bv(e):
    t = e[0]
    if t == "var":
        return e[1]
    if t == "int":
        return f"(_ bv{e[1] % 2**32} 32)"
    if t == "+":
        return f"(bvadd {bv(e[1])} {bv(e[2])})"
    if t == "-":
        return f"(bvsub {bv(e[1])} {bv(e[2])})"
    if t == "*k":
        return f"(bvmul (_ bv{e[1] % 2**32} 32) {bv(e[2])})"
    if t == "div":
        # Geng's // on Int truncates toward zero; for the operands here, which
        # are not negative when the case is sound, bvsdiv is the same.
        return f"(bvsdiv {bv(e[1])} (_ bv{e[2]} 32))"
    if t == "<":
        return f"(bvslt {bv(e[1])} {bv(e[2])})"
    if t == "<=":
        return f"(bvsle {bv(e[1])} {bv(e[2])})"
    if t == "and":
        return "(and " + " ".join(bv(x) for x in e[1:]) + ")" if len(e) > 1 else "true"
    if t == "or":
        return "(or " + " ".join(bv(x) for x in e[1:]) + ")"
    if t == "not":
        return f"(not {bv(e[1])})"
    raise ValueError(e)


def arith(e):
    """Every + and - (and * by a constant) inside e, innermost first."""
    out = []
    if e[0] in ("+", "-"):
        out += arith(e[1]) + arith(e[2])
        out.append(e)
    elif e[0] == "*k":
        out += arith(e[2])
        out.append(e)
    elif e[0] == "div":
        out += arith(e[1])
    elif e[0] in ("<", "<=", "not", "and", "or"):
        for x in e[1:]:
            out += arith(x)
    return out


def goals(case):
    return [AND(le(k(0), i), lt(i, m)) for i, m in case.reads] + case.ensures


def conditions(case, model):
    """SMT-LIB scripts, each of which must be unsat for the case to hold."""
    logic = "QF_BV" if model == "M2" else "QF_LIA"
    head = [f"(set-logic {logic})"]
    if model == "M2":
        head += [f"(declare-const {n} (_ BitVec 32))" for n in case.ints]
        head += [f"(assert (bvsle (_ bv0 32) {m}))" for m in case.measures]
        enc = bv
    else:
        head += [f"(declare-const {n} Int)" for n in case.ints]
        if model in ("M1", "M3"):
            head += [f"(assert (and (<= {MIN} {n}) (<= {n} {MAX})))".replace(str(MIN), f"(- {-MIN})") for n in case.ints]
        head += [f"(assert (<= 0 {m}))" for m in case.measures]
        if model == "M3":
            head += [f"(assert (<= {m} {CAP}))" for m in case.measures]
        enc = lia
    scripts = []
    facts = [enc(f) for f in case.known]
    if model in ("M1", "M3"):
        # Each test's arithmetic is checked under the facts before the test,
        # then the test becomes a fact for what follows; then the goals'.
        def in_range(e):
            return f"(and (<= (- {-MIN}) {lia(e)}) (<= {lia(e)} {MAX}))"

        for test in case.tests:
            for op in arith(test):
                scripts.append(head + [f"(assert {f})" for f in facts] + [f"(assert (not {in_range(op)}))"])
            facts.append(enc(test))
        for goal in goals(case):
            for op in arith(goal):
                scripts.append(head + [f"(assert {f})" for f in facts] + [f"(assert (not {in_range(op)}))"])
    else:
        facts += [enc(t) for t in case.tests]
    for goal in goals(case):
        scripts.append(head + [f"(assert {f})" for f in facts] + [f"(assert (not {enc(goal)}))"])
    return [s + ["(check-sat)"] for s in scripts]


def run(solver, path):
    cmd = [solver, str(path)] if "z3" in solver else [solver, "--lang", "smt2", str(path)]
    start = time.perf_counter()
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.strip()
    return out.splitlines()[-1] if out else "?", time.perf_counter() - start


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--z3", default="z3")
    ap.add_argument("--cvc5", default="cvc5")
    ap.add_argument("--keep", type=pathlib.Path)
    ap.add_argument("--cap", type=lambda x: int(eval(x, {})), help="M3's largest length, e.g. 2**31-2**16 (default 2**30-1)")
    args = ap.parse_args()
    global CAP
    if args.cap:
        CAP = args.cap
    work = args.keep or pathlib.Path(tempfile.mkdtemp())
    work.mkdir(parents=True, exist_ok=True)
    models = ["M0", "M1", "M2", "M3"]
    print(f"M3 caps every length at {CAP}")
    print(f"{'case':20}" + "".join(f"{m:>10}" for m in models) + "   ms (z3 / cvc5, all models)")
    calls, total = 0, [0.0, 0.0]
    for case in CASES:
        row, times = [], [0.0, 0.0]
        for model in models:
            verdicts = []
            for i, script in enumerate(conditions(case, model)):
                path = work / f"{case.name}.{model}.{i}.smt2"
                path.write_text("\n".join(script) + "\n")
                a, ta = run(args.z3, path)
                b, tb = run(args.cvc5, path)
                times[0] += ta
                times[1] += tb
                calls += 1
                if a != b:
                    raise SystemExit(f"{path}: z3 says {a}, cvc5 says {b}")
                verdicts.append(a)
            row.append("proved" if all(x == "unsat" for x in verdicts) else "refused")
        print(f"{case.name:20}" + "".join(f"{r:>10}" for r in row) + f"   {times[0]*1000:.0f} / {times[1]*1000:.0f}")
        total[0] += times[0]
        total[1] += times[1]
    print(f"{calls} conditions; a call takes {total[0]/calls*1000:.1f} ms in z3 and {total[1]/calls*1000:.1f} ms in cvc5 on average, start-up included")


if __name__ == "__main__":
    main()
