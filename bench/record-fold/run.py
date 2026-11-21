#!/usr/bin/env python3
"""The file-records survey (`docs/m4-file-records.md`): a file of fixed-size
records folded over natively, read a piece at a time (`chunks`) and read
whole (`whole`), each run's peak resident set and time from GNU time.

    ./run.py

Writes the record files (16-byte records, 10^6, 10^7 and 10^8 of them) to
`.harness-work/record-fold/` and removes the largest afterwards.
"""

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "record-fold"


def records(path: Path, n: int) -> None:
    if path.exists():
        return
    record = bytearray(16)
    with open(path, "wb") as f:
        block = bytearray()
        for i in range(n):
            record[0] = i % 256
            block += record
            if len(block) >= 1 << 20:
                f.write(block)
                block = bytearray()
        f.write(block)


def build() -> Path:
    WORK.mkdir(parents=True, exist_ok=True)
    project = WORK / "project"
    subprocess.run(["rm", "-rf", str(project)], check=True)
    (project / "src").mkdir(parents=True)
    (project / "src" / "Main.geng").write_text((HERE / "src" / "Main.geng").read_text())
    native = run.TARGETS["geng-c"]
    native.write_manifest(project)
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": ""}
    env.pop("GENG_MONO_STRICT", None)
    done = subprocess.run(native.gren() + ["make", "Main", "--output=recfold"], cwd=project, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(done.stdout + done.stderr)
    return project / "recfold"


def measure(binary: Path, path: Path, size: int, mode: str, stdin: Path | None = None) -> str:
    env = {**os.environ, "RECORD_FILE": "/dev/stdin" if stdin else str(path), "RECORD_SIZE": str(size), "RECORD_MODE": mode}
    cmd = ["/usr/bin/time", "-f", "%M %e", "systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", str(binary)]
    with open(stdin, "rb") if stdin else open(os.devnull, "rb") as given:
        done = subprocess.run(cmd, env=env, stdin=given, capture_output=True, text=True)
    peak, seconds = done.stderr.strip().split("\n")[-1].split()
    return f"{done.stdout.strip():40} {int(peak) // 1024:6} MB {float(seconds):6.2f} s"


def main() -> int:
    binary = build()
    small, medium, large = WORK / "r1e6.bin", WORK / "r1e7.bin", WORK / "r1e8.bin"
    records(small, 10**6)
    records(medium, 10**7)
    with open(large, "wb") as out:
        for _ in range(10):
            out.write(medium.read_bytes())
    for path in (small, medium, large):
        for mode in ("chunks", "whole"):
            print(f"{path.name:9} 16 {mode:6}  " + measure(binary, path, 16, mode))
    for mode in ("chunks", "whole"):
        print(f"{medium.name:9} 13 {mode:6}  " + measure(binary, medium, 13, mode))
    print(f"{'pipe':9} 13 chunks  " + measure(binary, medium, 13, "chunks", stdin=medium))
    large.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main())
