#!/usr/bin/env python3
"""docs/m4-self-host.md §SH12: the type solver ported to Geng, against the
Haskell's, over the corpus and the standard packages.

    ./run.py [--jobs N] [--runs N] [--keep] [--only KIND/NAME ...]

1. **Dump.** Every accept and reject case is compiled by the tree's compiler
   with `GENG_DUMP_SOLVE` naming a directory of the case's own, in a
   `GENG_HOME` made empty for the run, so that the standard packages a case
   is the first to need are compiled, and dumped, too. Each module the
   Haskell solves leaves `<package>/<Module>.solve.pb`, the constraint before
   the solve, and `<Module>.solved.txt`, what the solve made of it.
2. **Solve.** `node/Main.geng` and `native/Main.geng` read every directory of
   dumps, solve each module with `Geng.Solve`, and write its `.solved.txt`.
3. **Compare.** Each `.solved.txt` the drivers write has to be the Haskell's,
   byte for byte. A difference is printed as the module and the first line
   that differs, and the run exits 1.
4. **Time.** The `core` package's dumps are solved `--runs` times (default
   5) by each driver; the best of each phase's time is printed. Beside them
   is the Haskell's, the sum of each module's `.solve.ns`: its solve, with
   the result's maps forced, as the build that wrote the dumps timed it, one
   module of a parallel build at a time.

`--keep` reuses the dumps of an earlier run, for work on the Geng side only.
Every build and run is in a 8 GB scope.
"""

import argparse
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
# The oracle is the compiler binary, which only this asks for (m4-self-host.md
# §SH78).
os.environ["GENG_FRONT"] = "binary"
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-solve"
DUMPS = WORK / "dumps"
OUT = WORK / "out"
PACKAGES = {
    "github.com/geng-language/solve": REPO / "internal" / "solve",
    "github.com/geng-language/core-wire": run.WIRE_PKG,
}


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


# DUMP


def dump(jobs: int, only: list[str]) -> None:
    shutil.rmtree(DUMPS, ignore_errors=True)
    home = WORK / "home"
    shutil.rmtree(home, ignore_errors=True)
    os.environ["GENG_HOME"] = str(run.geng_home(home))
    # The workspaces' warming builds dump too, into a directory of their own.
    os.environ["GENG_DUMP_SOLVE"] = str(DUMPS / "_warm")
    run.WORK = WORK / "corpus"
    target = run.TARGETS["geng-hs"]
    cases = [c for c in run.load_cases(["accept", "reject"]) if not only or c.id in only]
    workers = max(1, min(jobs, len(cases)))
    pool = [run.Workspace(target, i, root=WORK / "corpus") for i in range(workers)]
    free = list(pool)

    def one(case: run.Case) -> str:
        ws = free.pop()
        try:
            here = run.PackagesWorkspace(target, case) if case.packages or case.dependencies or case.application else ws
            here.stage(case)
            # The project's own cache, so that a module another case already
            # compiled in this workspace (a `Harness.Runner` the same as its)
            # is compiled, and dumped, again; the dependencies' cache is
            # `GENG_HOME`'s, and stays.
            shutil.rmtree(here.dir / ".geng", ignore_errors=True)
            root = case.root_module if case.kind == "reject" else case.entry_module
            env = {**(case.meta.get("build-env") or {}), "GENG_DUMP_SOLVE": str(DUMPS / case.kind / case.name)}
            try:
                here.compile(root, "/dev/null", 600, env)
            except subprocess.TimeoutExpired:
                return f"{case.id}: timed out"
            return ""
        finally:
            free.append(ws)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        problems = [p for p in ex.map(one, cases) if p]
    for p in problems:
        print(f"!! {p}")
    print(f"dumped {len(cases)} cases, {len(dump_dirs())} directories of dumps, {len(list(DUMPS.rglob('*.solve.pb')))} modules")


def dump_dirs() -> list[Path]:
    return sorted({p.parent for p in DUMPS.rglob("*.solve.pb")})


# THE DRIVERS


def project(name: str, driver: str, target: run.Target) -> Path:
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    shutil.copyfile(HERE / driver / "Main.geng", where / "src" / "Main.geng")
    target.write_manifest(where, PACKAGES)
    return where


def native_env(cc: str) -> dict[str, str]:
    native = run.TARGETS["geng-c"]
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / cc), "GENG_CFLAGS": ""}
    env.pop("GENG_MONO_STRICT", None)
    return env


def build() -> dict[str, list[str]]:
    for var in ("GENG_HOME", "GENG_DUMP_SOLVE"):
        os.environ.pop(var, None)
    js = run.TARGETS["geng-hs"]
    node = project("node", "node", js)
    sh(js.gren() + ["make", "Main", "--output=solve"], node, js.env())
    # A stack of 1 GiB, which is what the compiler on node runs its pure work
    # with (D645's worker): `accept/append-chain-4000` unifies a type 4,000
    # deep, recursively, as the Haskell does on a stack that grows.
    cmds = {
        "node": [
            "sh",
            "-c",
            f'ulimit -s 1048576 && exec "{run.devbox_bin() / "node"}" --stack-size=1000000 "{node / "solve"}"',
        ]
    }
    native = run.TARGETS["geng-c"]
    where = project("native", "native", native)
    sh(native.gren() + ["make", "Main", "--output=solve"], where, native_env("clang"))
    cmds["native"] = [str(where / "solve")]
    return cmds


def solve(cmd: list[str], source: Path, out: Path) -> str:
    out.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "SOLVE_IN": str(source), "SOLVE_OUT": str(out)}
    done = subprocess.run(capped(cmd), env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} on {source}:\n{done.stdout}{done.stderr}")
    return done.stdout


# COMPARE


def compare(column: str, cmd: list[str]) -> list[str]:
    differ = []
    for source in dump_dirs():
        out = OUT / column / source.relative_to(DUMPS)
        shutil.rmtree(out, ignore_errors=True)
        solve(cmd, source, out)
        for want in sorted(source.glob("*.solved.txt")):
            got = out / want.name
            if not got.exists():
                differ.append(f"{want.relative_to(DUMPS)}: not written")
                continue
            a, b = want.read_bytes(), got.read_bytes()
            if a != b:
                wl, gl = a.decode().split("\n"), b.decode().split("\n")
                n = next((i for i in range(min(len(wl), len(gl))) if wl[i] != gl[i]), min(len(wl), len(gl)))
                differ.append(
                    f"{want.relative_to(DUMPS)}: line {n + 1}\n"
                    f"   haskell {wl[n] if n < len(wl) else '(end)'}\n"
                    f"   geng    {gl[n] if n < len(gl) else '(end)'}"
                )
    return differ


# TIME

PHASES = re.compile(r"solve (\d+) ms, decode (\d+) ms, render (\d+) ms, (\d+) modules")


def timed(cmds: dict[str, list[str]], runs: int) -> None:
    core = [d for d in dump_dirs() if d.name == "core"]
    if not core:
        print("no core dumps to time")
        return
    source = core[0]
    files = list(source.glob("*.solve.pb"))
    print(f"\ncore: {len(files)} modules, {sum(p.stat().st_size for p in files):,} bytes of dumps, best of {runs}")
    print(f"{'':8} {'solve':>8} {'decode':>8} {'render':>8}")
    times = list(source.glob("*.solve.ns"))
    if times:
        ms = sum(int(p.read_text()) for p in times) // 1_000_000
        print(f"{'haskell':8} {ms:>6} ms {'':>8} {'':>8}   (the solve, in the build that dumped them)")
    for column, cmd in cmds.items():
        best = None
        for _ in range(runs):
            m = PHASES.search(solve(cmd, source, OUT / "time" / column))
            if not m:
                sys.exit(f"!! {column} printed no times")
            t = tuple(int(x) for x in m.groups()[:3])
            best = t if best is None else tuple(min(a, b) for a, b in zip(best, t))
        print(f"{column:8} {best[0]:>6} ms {best[1]:>5} ms {best[2]:>5} ms")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--keep", action="store_true", help="reuse an earlier run's dumps")
    parser.add_argument("--only", nargs="*", default=[], help="cases to dump, as accept/NAME or reject/NAME")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if not args.keep:
        dump(args.jobs, args.only)
    cmds = build()
    failed = False
    for column, cmd in cmds.items():
        differ = compare(column, cmd)
        total = len(list(DUMPS.rglob("*.solved.txt")))
        print(f"{column}: {total - len(differ)} of {total} modules the same")
        for d in differ:
            print(f"  {d}")
        failed = failed or bool(differ)
    timed(cmds, args.runs)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
