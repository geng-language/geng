#!/usr/bin/env python3
"""census.py [--variant V] [program ...]: the passes' census, as `build.py
--variant V --census` wrote it into census/, summarised: the fold pass's call
sites to a loop that takes a function, in code the program's main reaches, by
what they were handed and what the pass did, and the copies it made; and the
loops that take a `Dict` the transient pass took and refused."""

import collections
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    args = sys.argv[1:]
    variant = "all"
    if args[:1] == ["--variant"]:
        variant, args = args[1], args[2:]
    names = args or ["map_sum", "word_count", "cache", "undo", "records", "self", "fmt"]
    for name in names:
        rows = [l.split("\t") for l in (HERE / "census" / f"{name}-{variant}.tsv").read_text().splitlines()]
        sites = [r for r in rows if r[0] == "site" and r[-1] == "reached"]
        copies = [r for r in rows if r[0] == "copy" and r[-1] == "reached"]
        # A site in a copy is one a copy made: the source's own sites are
        # those at depth 0.
        own = [r for r in sites if r[7] == "0"]
        by_outcome = collections.Counter(r[6] for r in own)
        by_kind = collections.Counter((r[5].split(",")[0].split("+")[0], r[6]) for r in own)
        print(f"\n{name}: {len(own)} sites in reached source code, {len(sites) - len(own)} more in copies; "
              f"{len(copies)} copies reached, {sum(int(r[3]) for r in copies):,} nodes")
        print("  by outcome: " + ", ".join(f"{k} {v}" for k, v in by_outcome.most_common()))
        print("  by argument: " + ", ".join(f"{k}/{o} {v}" for (k, o), v in by_kind.most_common()))
        callee = collections.Counter((r[3] + "." + r[4].split("$")[0], r[6] in ("copied", "shared", "opened")) for r in own)
        top = collections.Counter()
        for (c, done), v in callee.items():
            top[c] += v
        print("  by callee: " + ", ".join(
            f"{c} {callee[(c, True)]}/{v}" for c, v in top.most_common(14)))
        unknown = [r for r in own if r[6] == "unknown"]
        if unknown:
            print("  unknown: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(r[5] for r in unknown).most_common()))
        transient = HERE / "census" / f"{name}-{variant}-transient.tsv"
        if transient.exists():
            # One line per parameter of type Dict; a loop is taken or not.
            loops = {}
            for l in transient.read_text().splitlines():
                r = l.split("\t")
                loops[f"{r[0]}.{r[1]}"] = r[3]
            taken = sorted(n for n, o in loops.items() if o == "taken")
            refused = sorted(n for n, o in loops.items() if o == "refused")
            print(f"  transient: {len(taken)} loops taken, {len(refused)} refused, in every module, reached or not")
            print("    taken: " + ", ".join(taken))
    return 0


if __name__ == "__main__":
    sys.exit(main())
