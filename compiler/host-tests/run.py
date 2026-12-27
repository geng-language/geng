#!/usr/bin/env python3
"""The native host's modules against node's (docs/m4-self-host.md §SH82).

    ./run.py [PROGRAM ...]

`compiler/native` has modules of the names `std/node` has, written over `os`.
Each program in `src/` is built for node, where it gets `std/node`'s, and
natively, where it gets `compiler/native`'s, and has to write the same text.
"""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMPILER = HERE.parent


def output(host: str, program: str) -> bytes:
    where = HERE / host
    out = where / f"out-{program}"
    out.unlink(missing_ok=True)
    env = {**os.environ, "GENG_BIN": str(COMPILER / "geng"), "GENG_STD": str(COMPILER.parent / "std")}
    built = subprocess.run(["node", str(COMPILER / "app"), "make", program, f"--output={out.name}"],
                           cwd=where, env=env, capture_output=True, text=True)
    if built.returncode != 0:
        sys.exit(f"{program} does not build for {host}:\n{built.stdout}{built.stderr}")
    return subprocess.run([str(out)], cwd=where, capture_output=True, check=True).stdout


def main() -> int:
    programs = sys.argv[1:] or sorted(p.stem for p in (HERE / "src").glob("*.geng"))
    failed = 0
    for program in programs:
        with ThreadPoolExecutor() as pool:
            node, native = pool.map(lambda h: output(h, program).splitlines(), ("node", "native"))
        wrong = [(a, b) for a, b in zip(node, native) if a != b]
        same = not wrong and len(node) == len(native) and len(node) > 0
        failed += not same
        print(f"[{'  ok  ' if same else ' FAIL '}] {program}: {len(node)} lines on node, {len(native)} natively, {len(wrong)} differ")
        for a, b in wrong[:5]:
            print(f"    node:   {a.decode(errors='replace')}\n    native: {b.decode(errors='replace')}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
