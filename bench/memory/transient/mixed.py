#!/usr/bin/env python3
"""D576's condition, measured (docs/m3-inplace.md §IP4, m3-fold.md §FL10):
on node, a transient's `Dict` nodes carry a property `$o` a persistent node
does not, so the same persistent code reads nodes of two shapes. This times
that code on trees of each kind.

    ./transient/mixed.py [--n N] [--rounds R] [--runs K]

Builds `transient/mixed/src` with the fork for node, and calls `Mixed` from
the JavaScript `geng make` writes: for each of a tree every node of which a
persistent loop made, one a transient made, and a persistent tree half of
whose paths a transient copied, `Dict.get` of every key `R` times and
`Dict.foldl` over it `R` times. Each figure is the best of `K`, and the three
kinds are timed in turn so that drift falls on all three. It runs twice: all
three kinds in one process, where the code that reads them sees both shapes,
and each kind in a process of its own, where it sees one.
"""

import argparse
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("memrun", HERE.parent / "run.py")
mem = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mem)

TIMER = r"""
var N = __N__, R = __R__, K = __K__, KINDS = __KINDS__;
var trees = {};
KINDS.forEach(function (k) { trees[k] = A2($app$$Mixed$built, N, k); });
function once(f) { var t = process.hrtime.bigint(); f(); return Number(process.hrtime.bigint() - t) / 1e6; }
var best = {};
KINDS.forEach(function (k) { best[k] = { get: Infinity, fold: Infinity }; });
for (var run = 0; run < K; run++) {
  KINDS.forEach(function (k) {
    var d = trees[k];
    best[k].get = Math.min(best[k].get, once(function () { A3($app$$Mixed$lookups, R, N, d); }));
    best[k].fold = Math.min(best[k].fold, once(function () { A2($app$$Mixed$total, R, d); }));
  });
}
KINDS.forEach(function (k) { console.log(k + '\t' + best[k].get.toFixed(1) + '\t' + best[k].fold.toFixed(1)); });
process.exit(0);
"""

KINDS = ["persistent", "transient", "mixed"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=200000)
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--runs", type=int, default=7)
    args = parser.parse_args()
    js = mem.run.TARGETS["geng-hs"]
    where = mem.WORK / "transient-mixed"
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "mixed" / "src", where / "src")
    js.write_manifest(where)
    mem.sh(js.gren() + ["make", "Main", "--output=program.js"], where, js.env())
    text = (where / "program.js").read_text()
    end = "}(this.module ? this.module.exports : this));"
    node = str(mem.run.devbox_bin() / "node")
    print(f"n {args.n}, rounds {args.rounds}, best of {args.runs}; ms for Dict.get of every key, then Dict.foldl")
    for label, groups in (("together", [KINDS]), ("alone", [[k] for k in KINDS])):
        print(label)
        for kinds in groups:
            timer = (
                TIMER.replace("__N__", str(args.n))
                .replace("__R__", str(args.rounds))
                .replace("__K__", str(args.runs))
                .replace("__KINDS__", "[" + ", ".join(f"'{k}'" for k in kinds) + "]")
            )
            script = where / "time.js"
            script.write_text(text.replace(end, timer + end))
            got = subprocess.run(mem.capped([node, str(script)], "8G"), capture_output=True, text=True, timeout=1800)
            if got.returncode != 0:
                print(got.stderr)
                return 1
            for line in got.stdout.splitlines():
                kind, get, fold = line.split("\t")
                print(f"  {kind:<12}{get:>10}{fold:>10}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
