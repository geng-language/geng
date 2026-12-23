#!/usr/bin/env python3
"""docs/m4-self-host.md §SH40: canonicalize ported to Geng, against the
Haskell's, over the corpus and the standard packages.

    ./run.py [--jobs N] [--keep] [--only KIND/NAME ...] [--show N]

1. **Dump.** Every accept and reject case is compiled by the tree's compiler
   with `GENG_DUMP_CANONICAL` and `GENG_DUMP_INTERFACE` naming one directory
   of the case's own, in a `GENG_HOME` made empty for the run, so that the
   standard packages a case is the first to need are dumped too. Each module
   canonicalize sees leaves `<package>/<Module>.source.geng`, `.imports.pb`
   and its imports' `.iface.pb`, and what canonicalize made of it,
   `<Module>.can.txt` or `<Module>.can-errors.txt`.
2. **Canonicalize.** `node/Main.geng` reads each directory's modules and
   writes what the port makes of each, below `OUT`.
3. **Compare.** Each module's file has to be the Haskell's, the same name and
   the same bytes. The run prints how many are, and the first `--show`
   (default 20) that are not, each with the first line that differs and
   where in it.

`--keep` reuses the dumps of an earlier run, for work on the Geng side only.
Every build and run is in an 8 GB scope.
"""

import argparse
import collections
import concurrent.futures
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-front"
DUMPS = WORK / "dumps"
OUT = WORK / "out"
PACKAGES = {"github.com/geng-language/front": REPO / "internal" / "front"}
RESULTS = (".can.txt", ".can-errors.txt")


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
    os.environ["GENG_DUMP_CANONICAL"] = str(DUMPS / "_warm")
    os.environ["GENG_DUMP_INTERFACE"] = str(DUMPS / "_warm")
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
            # The project's own cache, so that each case's modules are
            # canonicalized, and dumped, again; the dependencies' cache is
            # `GENG_HOME`'s, and stays.
            shutil.rmtree(here.dir / ".geng", ignore_errors=True)
            root = case.root_module if case.kind == "reject" else case.entry_module
            where = str(DUMPS / case.kind / case.name)
            env = {**(case.meta.get("build-env") or {}), "GENG_DUMP_CANONICAL": where, "GENG_DUMP_INTERFACE": where}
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
    print(f"dumped {len(cases)} cases, {len(modules())} modules")


def modules() -> list[tuple[Path, str, str]]:
    """Each dumped module that canonicalize gave a result for: its case's
    directory, its package and its name."""
    found = []
    for source in sorted(DUMPS.rglob("*.source.geng")):
        name = source.name[: -len(".source.geng")]
        if not any((source.parent / (name + r)).exists() for r in RESULTS):
            continue
        case = next(p for p in [DUMPS / "_warm", *DUMPS.glob("*/*")] if p in source.parents)
        found.append((case, str(source.parent.relative_to(case)), name))
    return found


# THE DRIVER


def build() -> list[str]:
    for var in ("GENG_HOME", "GENG_DUMP_CANONICAL", "GENG_DUMP_INTERFACE"):
        os.environ.pop(var, None)
    js = run.TARGETS["geng-hs"]
    where = WORK / "node"
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    shutil.copyfile(HERE / "node" / "Main.geng", where / "src" / "Main.geng")
    js.write_manifest(where, PACKAGES)
    sh(js.gren() + ["make", "Main", "--output=front"], where, js.env())
    return ["sh", "-c", f'ulimit -s 1048576 && exec "{run.devbox_bin() / "node"}" --stack-size=1000000 "{where / "front"}"']


def canonicalize(cmd: list[str], case: Path, entries: list[tuple[str, str]]) -> str:
    out = OUT / case.relative_to(DUMPS)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    listing = out / "modules.tsv"
    listing.write_text("".join(f"{p}\t{m}\n" for p, m in entries))
    env = {**os.environ, "FRONT_IN": str(case), "FRONT_OUT": str(out), "FRONT_LIST": str(listing)}
    done = subprocess.run(capped(cmd), env=env, capture_output=True, text=True)
    return "" if done.returncode == 0 else (done.stdout + done.stderr).strip()


# COMPARE


def first_difference(want: bytes, got: bytes) -> str:
    wl, gl = want.decode().split("\n"), got.decode().split("\n")
    n = next((i for i in range(min(len(wl), len(gl))) if wl[i] != gl[i]), min(len(wl), len(gl)))
    w, g = (wl[n] if n < len(wl) else ""), (gl[n] if n < len(gl) else "")
    c = next((i for i in range(min(len(w), len(g))) if w[i] != g[i]), min(len(w), len(g)))
    lo = max(0, c - 60)
    return f"line {n + 1}, column {c + 1}\n   haskell …{w[lo:c + 100]}\n   geng    …{g[lo:c + 100]}"


def compare(cmd: list[str], jobs: int) -> tuple[int, list[str]]:
    by_case = collections.defaultdict(list)
    for case, package, name in modules():
        by_case[case].append((package, name))
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
        failed = dict(zip(by_case, ex.map(lambda c: canonicalize(cmd, c, by_case[c]), by_case)))
    same, differ = 0, []
    for case, entries in by_case.items():
        if failed[case]:
            differ.append(f"{case.relative_to(DUMPS)}: the driver failed: {failed[case][:400]}")
            continue
        out = OUT / case.relative_to(DUMPS)
        for package, name in entries:
            label = f"{case.relative_to(DUMPS)}/{package}/{name}"
            want = next(case / package / (name + r) for r in RESULTS if (case / package / (name + r)).exists())
            made = [p for p in (out / package).glob(name + ".*.txt") if p.name[len(name):] in (*RESULTS, ".parse-errors.txt")]
            if not made:
                differ.append(f"{label}: nothing written")
            elif made[0].name != want.name:
                differ.append(f"{label}: wrote {made[0].name}, the binary {want.name}\n   {made[0].read_text()[:300]}")
            elif made[0].read_bytes() != want.read_bytes():
                differ.append(f"{label}{want.name[len(name):]}: {first_difference(want.read_bytes(), made[0].read_bytes())}")
            else:
                same += 1
    return same, differ


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--keep", action="store_true", help="reuse an earlier run's dumps")
    parser.add_argument("--only", nargs="*", default=[], help="cases to dump, as accept/NAME or reject/NAME")
    parser.add_argument("--show", type=int, default=20, help="how many differences to print")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if not args.keep:
        dump(args.jobs, args.only)
    cmd = build()
    same, differ = compare(cmd, args.jobs)
    print(f"{same} of {same + len(differ)} modules the same")
    for d in differ[: args.show]:
        print(f"  {d}")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
