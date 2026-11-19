#!/usr/bin/env python3
"""A step loop updating a large array (docs/m4-refine-wrap.md §WR39): the
same machine over a plain `Array` and over an owned `Array.Builder`,
`src/Main.geng`, natively (clang), on node and on the BEAM.

    ./run.py [TARGET...]
    ./run.py vt [TARGET...]

TARGET is any of native, node, beam (all three by default). It prints, for
each memory and size, the nanoseconds a step took, best of three, less
the same memory's run of no steps (making, converting and summing it), and the
check value, which every memory and target must agree on.

`./run.py vt` times `vt/src/Main.geng`, puritty's `vt` driven through
`invert`, `paint` and `compose` (§WR39.7), natively and on node, over `vt`
as it is (`PURITTY`, default `~/prj/puritty`) and over the copy
`vt/patch.py` makes, whose folds write a builder. Both are built with
`GENG_UNCHECKED_REFINEMENTS` (D825): `vt` has refinements today's checker
does not prove, which a timing does not need.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-inplace"


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> str:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done.stdout


def build(column: str) -> tuple[list[str], dict[str, str]]:
    target = run.TARGETS[{"native": "geng-c", "node": "geng-hs", "beam": "geng-beam"}[column]]
    where = WORK / column
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    target.write_manifest(where)
    env = target.env()
    if column == "native":
        env = {**env, "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": ""}
        env.pop("GENG_MONO_STRICT", None)
    sh(target.gren() + ["make", "Main", "--output=inplace"], where, env)
    if column == "node":
        return [str(run.devbox_bin() / "node"), str(where / "inplace")], dict(os.environ)
    if column == "native":
        return [str(where / "inplace")], dict(os.environ)
    return [str(where / "inplace")], env


VT = "github.com/gilramir/puritty-vt"


def vt(columns: list[str]) -> int:
    puritty = Path(os.environ.get("PURITTY", Path.home() / "prj" / "puritty"))
    patched = WORK / "vt-builder"
    subprocess.run([sys.executable, str(HERE / "vt" / "patch.py"), str(puritty / "vt"), str(patched)], check=True)
    rows: dict[str, dict[str, tuple[float, str]]] = {}
    for column in columns:
        target = run.TARGETS[{"native": "geng-c", "node": "geng-hs"}[column]]
        for kind, path in (("array", puritty / "vt"), ("builder", patched)):
            where = WORK / "vt" / column / kind
            shutil.rmtree(where, ignore_errors=True)
            shutil.copytree(HERE / "vt" / "src", where / "src")
            target.write_manifest(where, {VT: path})
            # `vt` carries refinements today's checker does not prove (puritty
            # 1da2ee4's 21 reports); the CLI checks them and refuses nothing
            # with D825's switch, which is all a timing needs
            env = {**target.env(), "GENG_UNCHECKED_REFINEMENTS": "1"}
            if column == "native":
                env = {**env, "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": ""}
                env.pop("GENG_MONO_STRICT", None)
            sh(target.gren() + ["make", "Main", "--output=vt"], where, env)
            cmd = [str(where / "vt")] if column == "native" else [str(run.devbox_bin() / "node"), str(where / "vt")]
            for line in sh(cmd, WORK, dict(os.environ)).splitlines():
                name, size, calls, ms, check = line.split("\t")
                rows.setdefault(f"{name} {size}", {})[f"{column} {kind}"] = (int(ms) * 1000 / int(calls), check)
    heads = [f"{c} {k}" for c in columns for k in ("array", "builder")]
    print(f"{'us a call':<20}" + "".join(f"{h:>16}" for h in heads) + "   check")
    for name, row in rows.items():
        checks = {check for _, check in row.values()}
        if len(checks) != 1:
            sys.exit(f"!! {name}: the builds disagree: {row}")
        print(f"{name:<20}" + "".join(f"{row[h][0]:>16.0f}" if h in row else f"{'':>16}" for h in heads) + f"   {checks.pop()}")
    return 0


def main() -> int:
    if sys.argv[1:2] == ["vt"]:
        return vt(sys.argv[2:] or ["native", "node"])
    columns = sys.argv[1:] or ["native", "node", "beam"]
    rows: dict[tuple[str, int], dict[str, tuple[float, str]]] = {}
    for column in columns:
        cmd, env = build(column)
        for line in sh(cmd, WORK, env).splitlines():
            name, size, steps, ms, check = line.split("\t")
            rows.setdefault((name, int(size)), {})[column] = (int(ms), check, int(steps))
    # a step's cost is the run's less the same memory's run of no steps
    for (name, size), row in rows.items():
        if name.endswith(" base"):
            continue
        base = rows[(name.split(" ")[0] + " base", size)]
        for column, (ms, check, steps) in row.items():
            row[column] = (max(0, ms - base[column][0]) * 1e6 / steps, check, steps)
    rows = {k: v for k, v in rows.items() if not k[0].endswith(" base")}
    for size in sorted({s for _, s in rows}):
        a, b = rows.get(("array", size), {}), rows.get(("builder", size), {})
        for c in a:
            if c in b and a[c][1] != b[c][1]:
                sys.exit(f"!! {c} at {size}: array and builder disagree")
    print(f"{'ns a step':<22}{'steps':>8}" + "".join(f"{c:>12}" for c in columns) + "   check")
    for (name, size), row in sorted(rows.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        checks = {check for _, check, _ in row.values()}
        if len(checks) != 1:
            sys.exit(f"!! {name} at {size}: the targets disagree: {row}")
        steps = {s for _, _, s in row.values()}.pop()
        cells = "".join(f"{row[c][0]:>12.0f}" if c in row else f"{'':>12}" for c in columns)
        print(f"{name + ' ' + str(size):<22}{steps:>8}" + cells + f"   {' '.join(sorted(checks))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
