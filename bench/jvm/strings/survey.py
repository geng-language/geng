#!/usr/bin/env python3
"""Where Geng programs grow strings (`docs/m6-jvm.md` §JV12).

    ./bench/jvm/strings/survey.py [--again] [NAME=DIRECTORY ...]

Each DIRECTORY has a `geng.toml` for a native program whose root is `Main`; with
none given it is the compiler's. `--again` counts the stages the last run left. `survey/Main.geng` says what each kind is. The
counts are of places in the program, not of times run, and a specialized
function's copies are one: names are cut at the passes' suffixes.
"""

import collections
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "harness"))
import native  # noqa: E402
import run  # noqa: E402

WORK = REPO / ".harness-work" / "jvm-strings"


def driver() -> Path:
    at = WORK / "driver"
    shutil.rmtree(at, ignore_errors=True)
    (at / "src").mkdir(parents=True)
    target = run.TARGETS["geng-hs"]
    target.write_manifest(at, {"github.com/geng-language/c-backend": run.C_PKG, "github.com/geng-language/core-wire": run.WIRE_PKG})
    shutil.copyfile(Path(__file__).parent / "survey" / "Main.geng", at / "src" / "Main.geng")
    made = native.sh(target.compile_cmd("Main", "app"), at, target.env())
    if made.returncode != 0:
        raise SystemExit(made.stdout + made.stderr)
    return at / "app"


def count(name: str, stage: Path, app: Path, target: run.Target) -> None:
    said = native.sh([str(run.devbox_bin() / "node"), "--stack-size=50000", "--max-old-space-size=12000", str(app), str(stage)], WORK, target.env())
    if said.returncode != 0:
        raise SystemExit(f"{name}: {said.stderr[-2000:]}")
    (WORK / f"{name}.txt").write_text(said.stdout)
    rows = [l.split() for l in said.stdout.splitlines()]
    places = {(k, re.sub(r"(_d[skq][0-9A-Za-z]+)+$", "", fn), int(n) > 0) for k, fn, n in (r for r in rows if len(r) == 3)}
    print(f"{name}: {rows[-1][1]} appends")
    tally = collections.Counter((k, read) for k, _, read in places)
    for kind in sorted({k for k, _ in tally}):
        print(f"  {kind:18}{tally[kind, False]:5} never read in the round{tally[kind, True]:5} read")


def main() -> int:
    again = "--again" in sys.argv
    programs = [a.split("=", 1) for a in sys.argv[1:] if a != "--again"] or [["compiler", str(REPO / "compiler" / "native")]]
    app = driver()
    target = run.TARGETS["geng-c"]
    for name, directory in programs:
        stage = WORK / name
        if again and stage.is_dir():
            count(name, stage, app, target)
            continue
        shutil.rmtree(stage, ignore_errors=True)
        stage.mkdir(parents=True)
        made = native.sh(target.compile_cmd("Main", str(WORK / f"{name}.out")), Path(directory), {**target.env(), "GENG_STAGE_WRITE": f"passed:{stage}"})
        if made.returncode != 0 or not any(stage.iterdir()):
            raise SystemExit(f"{name}: {made.stdout[-2000:]}{made.stderr[-2000:]}")
        count(name, stage, app, target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
