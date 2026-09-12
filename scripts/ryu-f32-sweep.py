#!/usr/bin/env python3
"""Run Geng's `String.fromFloat32` over every `Float32` there is.

    ./scripts/ryu-f32-sweep.py                    # all 2^32 bit patterns
    ./scripts/ryu-f32-sweep.py --shards 4
    ./scripts/ryu-f32-sweep.py --from 0 --to 1000000

`docs/m1b-ryu.md` §Y14. What it checks is in `scripts/ryu-f32-sweep.js`, which
is one shard of it; this file builds the thing being checked and divides the
range up.

**Why this exists rather than a sample.** §Y12.4 measured the double's digits
over 3,401,688 values because there is no measuring all of them. A single has
2^32 bit patterns, and at about eight microseconds each that is ten hours on one
core and forty minutes on sixteen — so the port at this width can be held to
*every* value, and a table entry wrong in its last bit has nowhere to hide.

**How the compiled Gren is called.** The fork emits a module wrapped in one
function whose last line hands `main` to `_Platform_export`; replacing that line
with an assignment onto the wrapper's own parameter makes any binding in the
program callable from node. So what runs is the real compiled `core` and not a
transcription of it, which is the difference §Y12.4 records between this
measurement and §Y10.2's.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORK = REPO / ".harness-work" / "ryu-f32-sweep"

# The probe. `render` is what the shard calls; `results` is there because the
# harness's runner is what compiles, and because a binding nothing reaches is a
# binding the linker is entitled to drop.
CASE = """module Case exposing (results, render)

import Float32


render : UInt32 -> String
render bits =
    String.fromFloat32 (Float32.fromBits bits)


results : Array { name : String, value : String }
results =
    [ { name = "render", value = render 1065353216u32 }
    ]
"""

PATTERNS = 1 << 32


def harness():
    spec = importlib.util.spec_from_file_location("harness_run", REPO / "harness" / "run.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["harness_run"] = module
    spec.loader.exec_module(module)
    return module


def build(run) -> Path:
    """Compile the probe with the fork and export `render` out of it."""
    target = run.GengHaskell()
    why = target.available()
    if why:
        sys.exit(why)

    if WORK.exists():
        shutil.rmtree(WORK)
    (WORK / "src" / "Harness").mkdir(parents=True)
    (WORK / "gren.json").write_text(json.dumps(target.shell(), indent=4) + "\n")
    (WORK / "src" / "Case.gren").write_text(CASE)
    (WORK / "src" / "Harness" / "Runner.gren").write_text(run.JS_RUNNER)

    env = target.env()
    env["GENG_DEP_ERRORS"] = "1"
    proc = subprocess.run(
        target.compile_cmd("Harness.Runner", "app"),
        cwd=WORK,
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        sys.exit(proc.stdout + proc.stderr)

    app = (WORK / "app").read_text()
    start = app.index("_Platform_export({")
    tail = "this.Gren.Harness.Runner.init({});\n"
    end = app.index(tail) + len(tail)
    export = "scope.render = $author$project$Case$render;"
    lib = WORK / "lib.js"
    lib.write_text(app[:start] + export + "}(this.module ? this.module.exports : this));\n" + app[end:])
    return lib


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", type=int, default=16)
    ap.add_argument("--from", dest="lo", type=int, default=0)
    ap.add_argument("--to", dest="hi", type=int, default=PATTERNS)
    args = ap.parse_args()

    run = harness()
    lib = build(run)
    node = str(run.devbox_bin() / "node")

    span = -(-(args.hi - args.lo) // args.shards)
    procs = []
    for i in range(args.shards):
        lo = args.lo + i * span
        hi = min(lo + span, args.hi)
        if lo >= hi:
            break
        procs.append(
            subprocess.Popen(
                [node, str(HERE / "ryu-f32-sweep.js"), str(lib), str(lo), str(hi)],
                stdout=subprocess.PIPE,
                text=True,
            )
        )

    totals = {
        k: 0
        for k in (
            "n",
            "roundTrip",
            "grammar",
            "form",
            "digitsBad",
            "shorter",
            "ties",
            "boundary",
            "twoStep",
        )
    }
    examples = []
    for proc in procs:
        out, _ = proc.communicate()
        if proc.returncode != 0:
            sys.exit(f"a shard exited {proc.returncode}")
        shard = json.loads(out)
        for k in totals:
            totals[k] += shard[k]
        examples.extend(shard["examples"])

    print(f"values      {totals['n']:,}")
    print(f"round trip  {totals['roundTrip']:,} failures")
    print(f"grammar     {totals['grammar']:,} failures")
    print(f"form        {totals['form']:,} failures")
    print(f"digits      {totals['digitsBad']:,} failures")
    print(f"not short   {totals['shorter']:,} failures")
    print(f"ties        {totals['ties']:,} (rounded to even, not a failure)")
    print(f"boundaries  {totals['boundary']:,} (nearest decimal outside the interval, not a failure)")
    print(f"two-step    {totals['twoStep']:,} (correct, and unreadable by Number() + fround)")
    for e in examples[:12]:
        print(f"  {e['kind']}: bits={e['bits']} got={e['s']} {e.get('extra', '')}")

    bad = sum(totals[k] for k in ("roundTrip", "grammar", "form", "digitsBad", "shorter"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
