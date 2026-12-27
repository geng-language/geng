#!/usr/bin/env python3
"""docs/m3-pushlast.md §PL18: what the step-4 warning (D708) would see.

    ./pushlast/warn.py build     # the fork as built, its census switched on
    ./pushlast/warn.py report [-v]

`build` builds bench/memory's `self` and `fmt` and every ported suite of
harness/suites.py on node, as census.py does, with the passes the BEAM runs
(D697's whole pass, `arraytr`, in JavaScript's list) and
GENG_ARRAYTR_CENSUS writing `warn/<program>.tsv` (ignored by git). The census
is `Core.Pass.ArrayTransient`'s own (`logged`): a `loop` line per `Array`
parameter of a loop D583 sees, taken, refused while it grows the array, or
reading it; a `step` line per function that does not call itself and grows
its own `Array` parameter; a `fork` line per `let` or array literal growing
one name twice. `report` takes each line once however many programs hold it.
"""

import collections
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "warn"
PASSES = "specialize,foldspec,transient,arraytr,float,mutual,case,tailcall"

sys.path.insert(0, str(HERE))
import census  # noqa: E402


def build() -> None:
    OUT.mkdir(exist_ok=True)
    geng = str(census.REPO / "compiler" / "geng")
    mem = census.load("memrun", census.REPO / "bench" / "memory" / "run.py")
    js = mem.run.TARGETS["geng-hs"]
    extra = lambda out: {"GENG_BIN": geng, "GENG_FRONT": "binary", "GENG_ARRAYTR_CENSUS": str(out), "GENG_CORE_PASSES": PASSES}
    for name in ("self", "fmt"):
        out = OUT / f"{name}.tsv"
        out.unlink(missing_ok=True)
        p = mem.BY_NAME[name]
        where = p.project("node", js)
        mem.sh(js.gren(binary=True) + ["make", p.module, "--output=program"], where, {**js.env(), **extra(out)})
        print(f"{name}: {len(out.read_text().splitlines()) if out.exists() else 0} lines", flush=True)
    suites = census.load("suites", census.REPO / "harness" / "suites.py")
    plain = suites.env
    for suite in suites.SUITES:
        if suite.kind == "beam":
            continue
        out = OUT / f"suite-{suite.name}.tsv"
        out.unlink(missing_ok=True)
        suites.env = lambda report=None, out=out: {**plain(report), **extra(out)}
        _, ok, lines, secs = suites.run_suite(suite, False)
        n = len(out.read_text().splitlines()) if out.exists() else 0
        print(f"suite {suite.name}: {'ok' if ok else 'FAILED'} in {secs:.0f} s, {n} lines", flush=True)


def report(verbose: bool) -> None:
    norm = lambda text: re.sub(r"\$q\d+", "$q", text)
    seen = collections.defaultdict(set)
    for f in sorted(OUT.glob("*.tsv")):
        for line in f.read_text().splitlines():
            seen[norm(line)].add(f.stem)
    loops = collections.Counter()
    steps, forks, refused = [], [], []
    for line in sorted(seen):
        cols = line.split("\t")
        if cols[0] == "loop":
            loops[(cols[4], cols[5])] += 1
            if cols[5] == "refused":
                refused.append(cols)
        elif cols[0] == "step":
            steps.append(cols)
        elif cols[0] == "fork":
            forks.append(cols)
    print("loops, by shape and outcome:")
    for (shape, outcome), n in sorted(loops.items()):
        print(f"  {shape:7} {outcome:8} {n}")
    print(f"refused loops that grow: {len(refused)}")
    by_module = collections.Counter(c[1] for c in steps)
    print(f"steps that grow their own Array parameter: {len(steps)} in {len(by_module)} modules")
    print(f"forks: {len(forks)} ({collections.Counter(c[5] for c in forks)})")
    if verbose:
        for title, rows in (("refused", refused), ("steps", steps), ("forks", forks)):
            print(f"\n{title}:")
            for c in rows:
                print("  " + "  ".join(c[1:]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"]:
        build()
    elif sys.argv[1:2] == ["report"]:
        report("-v" in sys.argv)
    else:
        print(__doc__)
        sys.exit(2)
