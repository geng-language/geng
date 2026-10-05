#!/usr/bin/env python3
"""docs/m3-array.md §AR11 (D588): Boehm's bytes between collections floored at
the nursery's budget, `GC_set_min_bytes_allocd(N.budget * CHUNK)` wherever
`geng.c` sets the budget, as a copy of each program's own C.

    ./array/floor.py programs [--only P,...]
        bench/memory's programs, after `run.py build`, into `variants/floor`,
        so `./run.py time --columns stock,floor` times them
    ./array/floor.py push LEN TOTAL
        §AR6's persistent push at LEN elements, TOTAL in all, as built, with
        the floor, and on node, one run each under /usr/bin/time

The push program is built in `push/progs/floor-LEN/` (ignored by git). The
floor is in the runtime since D590 (§AR12), so this measures it only against a
`geng.c` from before, and stops at one that already sets it."""

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
spec = importlib.util.spec_from_file_location("memrun", HERE.parent / "run.py")
mem = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mem)

LINES = ("    N.budget = N.least;\n", "    N.budget = roots > N.least ? roots : N.least;\n")
FLOOR = "    GC_set_min_bytes_allocd(N.budget * CHUNK);\n"


def recompile(build: Path, args: list[str], cwd: Path, out: Path) -> None:
    """`build`'s C copied to `out`, `geng.c` floored, compiled by `args`."""
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(build, out)
    c = (out / "geng.c").read_text()
    for line in LINES:
        if c.count(line) != 1:
            sys.exit(f"!! geng.c no longer has one {line!r}")
        c = c.replace(line, line + FLOOR)
    (out / "geng.c").write_text(c)
    new, skip = [], False
    for a in args:
        if skip:
            new.append(str(out / "program"))
            skip = False
        elif a == "-o":
            new.append(a)
            skip = True
        elif a == "program.native-build" or a.startswith("program.native-build/"):
            new.append(str(out) + a[len("program.native-build") :])
        else:
            new.append(a)
    mem.sh([str(mem.run.devbox_bin() / "clang"), *new], cwd, {**os.environ, **mem.run.c_env()})


def programs(only: list[str]) -> None:
    for name in only:
        native = mem.WORK / name / "native"
        args = (mem.WORK / name / "cc.args").read_text().split("\0")[:-1]
        recompile(native / "program.native-build", args, native, mem.WORK / name / "variants" / "floor")
        print(f"built {name} floor", flush=True)


def push(length: int, total: int) -> None:
    source = (HERE / "push" / "Push.template").read_text()
    source = source.replace("MAKE", "persistent").replace("LEN", str(length)).replace("TOTAL", str(total))
    root = HERE / "push" / "progs" / f"floor-{length}"
    runs = []
    for kind, target in (("native", mem.run.TARGETS["geng-c"]), ("node", mem.run.TARGETS["geng-hs"])):
        where = root / kind
        shutil.rmtree(where, ignore_errors=True)
        (where / "src").mkdir(parents=True)
        (where / "src" / "Push.geng").write_text(source)
        target.write_manifest(where, {})
        env = mem.native_env(where / "cc.log") if kind == "native" else target.env()
        keep = ["--debug-info"] if kind == "native" else []
        mem.sh(target.gren() + ["make", "Push", "--output=program", *keep], where, env)
        if kind == "native":
            args = (where / "cc.log").read_text().split("\0")[:-1]
            recompile(where / "program.native-build", args, where, where / "floor")
            runs += [("as built", [str(where / "program")]), ("floor", [str(where / "floor" / "program")])]
        else:
            runs.append(("node", [str(mem.run.devbox_bin() / "node"), str(where / "program")]))
    for label, cmd in runs:
        done = subprocess.run(["/usr/bin/time", "-f", "%e s %M KB", *mem.capped(cmd, "8G")], capture_output=True, text=True)
        print(f"{length:>7} {label:<9} {done.stderr.strip().splitlines()[-1]}  ({done.stdout.strip()})", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="what", required=True)
    p = sub.add_parser("programs")
    p.add_argument("--only", default="map_sum,word_count,cache,seen,undo,records,self,fmt")
    q = sub.add_parser("push")
    q.add_argument("length", type=int)
    q.add_argument("total", type=int)
    args = parser.parse_args()
    if args.what == "programs":
        programs(args.only.split(","))
    else:
        push(args.length, args.total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
