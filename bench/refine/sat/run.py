#!/usr/bin/env python3
"""m4-refine-wrap.md §WR22, §WR23: `Geng.Sat` (`internal/sat`) on the bit
questions' CNFs, natively and on node, against Z3's SAT core.

    ./run.py Z3 [CNF...]

With no CNF named, every `*.cnf` `../bit-ops/queries.py` wrote beside itself.
Builds `src/` natively and with `node/Main.geng` on node under
`.harness-work/bench-sat/`, then answers each file once and REPEAT times in
a process, so that a solve's time is the difference over REPEAT - 1, and
prints each answer, the conflicts, and the milliseconds a solve took. Every
answer must be Z3's, and a model is checked against each clause by the
program itself.
"""

import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-sat"
REPEAT = 11


def capped(cmd):
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0", *cmd]


def build(name, driver, target):
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    shutil.copyfile(driver, where / "src" / "Main.geng")
    target.write_manifest(where, {"github.com/geng-language/sat": REPO / "internal" / "sat"})
    done = subprocess.run(capped(target.gren() + ["make", "Main", "--output=sat"]), cwd=where, env=target.env(), capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! building {name}:\n{done.stdout}{done.stderr}")
    return where / "sat"


def timed(cmd, env=None):
    started = time.perf_counter()
    done = subprocess.run(capped(cmd), capture_output=True, text=True, env=env)
    elapsed = time.perf_counter() - started
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)}:\n{done.stdout}{done.stderr}")
    return done.stdout, elapsed


def answer(out):
    lines = out.split("\n")
    stats = next((l for l in lines if l.startswith("c conflicts")), "").split()
    return lines[0].split()[1], int(stats[2]) if stats else 0


def main():
    z3 = sys.argv[1]
    cnfs = [Path(p) for p in sys.argv[2:]] or sorted((HERE.parent / "bit-ops").glob("*.cnf"))
    if not cnfs:
        sys.exit("no CNF files: run ../bit-ops/queries.py first")
    native = build("native", HERE / "src" / "Main.geng", run.TARGETS["geng-c"])
    js = run.TARGETS["geng-hs"]
    node_program = build("node", HERE / "node" / "Main.geng", js)
    node = str(run.devbox_bin() / "node")

    def on_node(cnf, repeat):
        env = {**js.env(), "SAT_FILE": str(cnf), "SAT_REPEAT": str(repeat)}
        return timed([node, str(node_program)], env)

    print("%-24s %-6s %7s %10s %10s %8s" % ("cnf", "answer", "confl", "native ms", "node ms", "z3 confl"))
    for cnf in cnfs:
        z = subprocess.run([z3, "-dimacs", "-st", str(cnf)], capture_output=True, text=True).stdout
        want = z.split("\n")[0].split()[1]
        zconf = next((l.split()[1] for l in z.split("\n") if ":sat-conflicts" in l), "0").rstrip(")")
        out1, n1 = timed([str(native), str(cnf), "1"])
        _, nr = timed([str(native), str(cnf), str(REPEAT)])
        jout1, j1 = on_node(cnf, 1)
        _, jr = on_node(cnf, REPEAT)
        got, conflicts = answer(out1)
        jgot, _ = answer(jout1)
        if got != want or jgot != want:
            sys.exit(f"!! {cnf.name}: native {got}, node {jgot}, Z3 {want}")
        per = lambda one, many: max(0.0, (many - one) / (REPEAT - 1) * 1000)
        print("%-24s %-6s %7d %10.2f %10.2f %8s" % (cnf.name, {"SATISFIABLE": "sat", "UNSATISFIABLE": "unsat"}.get(got, got), conflicts, per(n1, nr), per(j1, jr), zconf))


if __name__ == "__main__":
    main()
