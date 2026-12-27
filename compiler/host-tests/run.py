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
import tempfile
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
    with tempfile.TemporaryDirectory(prefix="geng-host-") as made:
        prepare(Path(made))
        ran = subprocess.run([str(out)], cwd=made, capture_output=True, timeout=60)
        for shut in ("shut", "locked"):
            (Path(made) / shut).chmod(0o700)
    if ran.returncode != 0:
        sys.exit(f"{program} ended with {ran.returncode} on {host}:\n{ran.stderr.decode(errors='replace')}")
    return ran.stdout.replace(made.encode(), b"{HERE}")


def prepare(made: Path) -> None:
    """What a program finds in the directory it runs in that it cannot make
    itself: links, a script, and what its user may not open."""
    links = made / "links"
    links.mkdir()
    (links / "file").symlink_to("../script")
    (links / "dir").symlink_to("../e")
    (links / "broken").symlink_to("nowhere")
    (links / "loop").symlink_to("loop")
    (made / "script").write_text("#!/bin/sh\n")
    (made / "script").chmod(0o755)
    (made / "locked").write_text("")
    (made / "locked").chmod(0)
    (made / "shut").mkdir(mode=0)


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
