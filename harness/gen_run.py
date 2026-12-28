#!/usr/bin/env python3
"""Run accept cases from outside the corpus, as `harness/gen_programs.py`
writes them, on `run.py`'s targets (`docs/m4-test-gaps.md` §TG6.12).

    harness/gen_run.py -t geng-hs -t geng-beam [--optimize] [--lint] [-j N] DIR...

Each DIR holds `src/Case.geng` and `expected.txt`. `--lint` sets
`GENG_CORE_LINT`, so Core.Lint checks the Core after every pass. The
workspaces are `.harness-work/gen-run/<target>/`. It prints each target's
count and every case that did not pass, and exits 1 if any did not."""
import argparse, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
ap.add_argument("-t", action="append", required=True)
ap.add_argument("-j", type=int, default=4)
ap.add_argument("--optimize", action="store_true")
ap.add_argument("--lint", action="store_true")
ap.add_argument("dirs", nargs="+")
a = ap.parse_args()
if a.optimize:
    run.OPTIMIZE = True
if a.lint:
    os.environ["GENG_CORE_LINT"] = "1"
cases = [run.Case(kind="accept", name=Path(d).name, path=Path(d).resolve(), meta={}) for d in a.dirs]
root = REPO / ".harness-work" / "gen-run"
failed = 0
for tname in a.t:
    target = run.TARGETS[tname]
    why = target.available()
    if why:
        print(f"{tname}: unavailable: {why}")
        continue
    target.prepare()
    wss = [run.Workspace(target, i, root=root / tname) for i in range(a.j)]
    started = time.time()

    def one(ix):
        i, case = ix
        return run.run_case(wss[i % a.j], case, 300)

    # one case per workspace at a time
    results = []
    for batch in range(0, len(cases), a.j):
        with ThreadPoolExecutor(a.j) as pool:
            results += list(pool.map(one, list(enumerate(cases))[batch : batch + a.j]))
    target.finish()
    bad = [r for r in results if r.status not in (run.PASS, run.SKIP)]
    print(f"{tname}{' --optimize' if a.optimize else ''}: {len(results) - len(bad)}/{len(results)} pass in {time.time() - started:.0f}s", flush=True)
    failed += len(bad)
    for r in bad:
        print(f"  {r.status} {r.case.name}: {r.detail[:300]}")
        if r.diff:
            print("    " + r.diff[:1500].replace("\n", "\n    "))
sys.exit(1 if failed else 0)
