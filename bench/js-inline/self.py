#!/usr/bin/env python3
"""The narrow-inliner survey's stage read (D660): `bench/native-self`'s node
driver, the C backend reading its own passed stage, lowering and printing it,
built once for each list of Core passes, as `run.py`'s columns are named:

    ./self.py default match=specialize,…,inlinematch,…:GENG_INLINE_MATCH_LIMIT=48

The stage is `native-self`'s, built natively first if it is not there.
Each column runs RUNS times (default 5), interleaved; `compile` is the best
of the time the driver reports between reading the files and writing the C.
Every column has to write the same C.
"""

import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("selfbench", REPO / "bench" / "native-self" / "run.py")
selfbench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(selfbench)

WORK = REPO / ".harness-work" / "js-inline-self"


def main() -> int:
    stage = selfbench.WORK / "stage"
    if not stage.exists():
        selfbench.WORK.mkdir(parents=True, exist_ok=True)
        selfbench.build()
    js = run.TARGETS["geng-hs"]
    cmds = {}
    for arg in sys.argv[1:] or ["default"]:
        spec_, *settings = arg.split(":")
        name, _, passes = spec_.partition("=")
        where = WORK / name
        shutil.rmtree(where, ignore_errors=True)
        shutil.copytree(REPO / "bench" / "native-self" / "src", where / "src")
        shutil.copyfile(REPO / "bench" / "native-self" / "node" / "Main.geng", where / "src" / "Main.geng")
        js.write_manifest(where, selfbench.PACKAGES)
        env = {**js.env()}
        if "GENG_BIN" in os.environ:
            env["GENG_BIN"] = os.environ["GENG_BIN"]
        if passes:
            env["GENG_CORE_PASSES"] = passes
        for setting in settings:
            k, _, v = setting.partition("=")
            env[k] = v
        selfbench.sh(js.gren() + ["make", "Main", "--output=self"], where, env)
        cmds[name] = [str(run.devbox_bin() / "node"), str(where / "self")]
    outs = {c: WORK / f"out-{c}.c" for c in cmds}
    for c in cmds:
        selfbench.once(cmds[c], stage, outs[c])
    first = next(iter(outs.values())).read_bytes()
    for c in cmds:
        if outs[c].read_bytes() != first:
            sys.exit(f"!! {c}'s C differs")
    runs = int(os.environ.get("RUNS", "5"))
    results = {c: [] for c in cmds}
    for _ in range(runs):
        for c in cmds:
            results[c].append(selfbench.once(cmds[c], stage, outs[c]))
    print(f"{'':<12}" + "".join(f"{c:>12}" for c in cmds) + f"   (ms, best and worst of {runs})")
    print(f"{'compile':<12}" + "".join(f"{min(r[1] for r in results[c]):>6}–{max(r[1] for r in results[c]):<5}" for c in cmds))
    print(f"{'whole run':<12}" + "".join(f"{min(r[0] for r in results[c]) * 1000:>6.0f}–{max(r[0] for r in results[c]) * 1000:<5.0f}" for c in cmds))
    print(f"{'bundle':<12}" + "".join(f"{(WORK / c / 'self').stat().st_size:>12,}" for c in cmds))
    return 0


if __name__ == "__main__":
    sys.exit(main())
