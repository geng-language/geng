#!/usr/bin/env python3
"""m4-refine-wrap.md §WR25: §WR21.2's 17 goals asked of the bit-blaster
(`Geng.Refine.Blast`, answered by `Geng.Sat`), natively and on node.

    ./run.py [GOAL...]

Builds `src/` natively and with `node/Main.geng` on node under
`.harness-work/bench-blast/`, then asks each goal once and REPEAT times in a
process, so that a goal's time is the difference over REPEAT - 1, and prints
its answer, the graph's nodes, the clauses and the conflicts. Every answer
must be the one the goal has (`src/Probe.geng`), a refutation's values
checked by the program itself.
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

WORK = REPO / ".harness-work" / "bench-blast"
REPEAT = 11
PACKAGES = {
    "github.com/geng-language/refine": REPO / "packages" / "refine",
    "github.com/geng-language/sat": REPO / "packages" / "sat",
    "github.com/geng-language/core-wire": REPO / "packages" / "core-wire",
    "github.com/gilramir/gren-bignum": REPO / "vendor" / "gilramir" / "gren-bignum",
}
GOALS = ["restrict", "addFlag", "removeFlags", "lowest", "lowestWrong", "clearLowest", "oneFlag", "openMode", "bitAbove",
         "shifted", "shiftedTop", "pack", "unpackGreen", "unpackLeaky", "mixByte", "undo", "grayStep"]


def capped(cmd):
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0", *cmd]


def build(name, driver, target):
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    shutil.copyfile(driver, where / "src" / "Main.geng")
    target.write_manifest(where, PACKAGES)
    done = subprocess.run(capped(target.gren() + ["make", "Main", "--output=blast"]), cwd=where, env=target.env(), capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! building {name}:\n{done.stdout}{done.stderr}")
    return where / "blast"


def timed(cmd, env=None):
    started = time.perf_counter()
    done = subprocess.run(capped(cmd), capture_output=True, text=True, env=env)
    elapsed = time.perf_counter() - started
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)}:\n{done.stdout}{done.stderr}")
    return done.stdout, elapsed


def main():
    goals = sys.argv[1:] or GOALS
    native = build("native", HERE / "src" / "Main.geng", run.TARGETS["geng-c"])
    js = run.TARGETS["geng-hs"]
    node_program = build("node", HERE / "node" / "Main.geng", js)
    node = str(run.devbox_bin() / "node")

    def on_node(goal, repeat):
        return timed([node, str(node_program)], {**js.env(), "BLAST_GOAL": goal, "BLAST_REPEAT": str(repeat)})

    print("%-12s %-8s %6s %7s %6s %10s %10s  %s" % ("goal", "answer", "nodes", "clauses", "confl", "native ms", "node ms", "values"))
    for goal in goals:
        out1, n1 = timed([str(native), goal, "1"])
        _, nr = timed([str(native), goal, str(REPEAT)])
        jout1, j1 = on_node(goal, 1)
        _, jr = on_node(goal, REPEAT)
        if out1 != jout1:
            sys.exit(f"!! {goal}: natively {out1!r}, on node {jout1!r}")
        words = out1.split()
        stats = dict(w.split("=", 1) for w in words if w.startswith(("nodes=", "clauses=", "conflicts=")))
        values = " ".join(w for w in words[2:] if "=" in w and not w.startswith(("nodes=", "clauses=", "conflicts=")))
        per = lambda one, many: max(0.0, (many - one) / (REPEAT - 1) * 1000)
        print("%-12s %-8s %6s %7s %6s %10.2f %10.2f  %s" % (goal, words[1], stats["nodes"], stats["clauses"], stats["conflicts"], per(n1, nr), per(j1, jr), values))


if __name__ == "__main__":
    main()
