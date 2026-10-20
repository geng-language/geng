#!/usr/bin/env python3
"""The narrow-inliner survey (D660): `src/Access.geng`, `../bytes-access`'s program less `indexOf`, built
for node once for each list of Core passes named on the command line, and each
workload's best of seven printed per column.

    ./run.py default inline=specialize,foldspec,transient,arraypop,inline,float,mutual,case,tailcall

A column is `name` (the default passes), `name=passes`, or either followed by
`:VAR=value` settings for its build. GENG_BIN names the compiler binary
(default: the fork's `geng`). Each program runs RUNS times (default 5),
the columns interleaved, and the best of all of them is printed. Every column
has to print the same check values.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "js-inline"


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> str:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done.stdout


def main() -> int:
    js = run.TARGETS["geng-hs"]
    columns = {}
    for arg in sys.argv[1:] or ["default"]:
        spec, *settings = arg.split(":")
        name, _, passes = spec.partition("=")
        where = WORK / name
        shutil.rmtree(where, ignore_errors=True)
        shutil.copytree(HERE / "src", where / "src")
        js.write_manifest(where)
        env = {**js.env()}
        if "GENG_BIN" in os.environ:
            env["GENG_BIN"] = os.environ["GENG_BIN"]
        if passes:
            env["GENG_CORE_PASSES"] = passes
        for setting in settings:
            k, _, v = setting.partition("=")
            env[k] = v
        sh(js.gren() + ["make", "Access", "--output=access"], where, env)
        columns[name] = [str(run.devbox_bin() / "node"), str(where / "access")]
    table: dict[str, dict[str, tuple[str, str]]] = {}
    for _ in range(int(os.environ.get("RUNS", "5"))):
        for column, cmd in columns.items():
            for line in sh(cmd, WORK, dict(os.environ)).splitlines():
                name, ms, check = line.split("\t")
                ms = int(ms.removesuffix(" ms"))
                old = table.setdefault(name, {}).get(column)
                table[name][column] = (str(min(ms, int(old[0])) if old else ms), check)
    print(f"{'ms, best of 7':<16}" + "".join(f"{c:>10}" for c in columns) + "   check")
    for name, row in table.items():
        checks = {check for _, check in row.values()}
        if len(checks) != 1:
            sys.exit(f"!! {name}: the columns disagree: {row}")
        print(f"{name:<16}" + "".join(f"{row[c][0]:>10}" for c in columns) + f"   {checks.pop()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
