#!/usr/bin/env python3
"""Run one job and write what it cost: `jobsched.py` starts this inside the job's
own systemd scope, so the scope's cgroup holds the job and nothing else.

    jobwrap.py STATS.json -- COMMAND...

After the command exits, the scope's `memory.peak`, `cpu.stat` and
`memory.events` are the whole job's: every process it started, not only the
largest one, which is all `getrusage` would give. A gate that starts a
systemd scope of its own (`native`, `oracle`, `own`, `suites`) puts that
part of its work in a sibling cgroup, outside these numbers.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path


def cgroup_dir() -> Path | None:
    try:
        for line in Path("/proc/self/cgroup").read_text().splitlines():
            if line.startswith("0::"):
                return Path("/sys/fs/cgroup") / line[3:].lstrip("/")
    except OSError:
        pass
    return None


def read_key(path: Path, key: str) -> int | None:
    try:
        for line in path.read_text().splitlines():
            k, _, v = line.partition(" ")
            if k == key:
                return int(v)
    except (OSError, ValueError):
        pass
    return None


def main() -> int:
    if len(sys.argv) < 4 or sys.argv[2] != "--":
        print("usage: jobwrap.py STATS.json -- COMMAND...", file=sys.stderr)
        return 2
    stats_path = Path(sys.argv[1])
    start = time.monotonic()
    try:
        code = subprocess.run(sys.argv[3:]).returncode
    except OSError as e:
        print(f"jobwrap: cannot run {sys.argv[3]!r}: {e}", file=sys.stderr)
        code = 127
    wall = time.monotonic() - start
    stats: dict[str, object] = {"code": code, "wall": round(wall, 1)}
    cg = cgroup_dir()
    if cg is not None:
        try:
            stats["peak_mb"] = round(int((cg / "memory.peak").read_text()) / 2**20)
        except (OSError, ValueError):
            pass
        usec = read_key(cg / "cpu.stat", "usage_usec")
        if usec is not None:
            stats["cpu"] = round(usec / 1e6, 1)
        stats["oom_kills"] = read_key(cg / "memory.events", "oom_kill") or 0
    stats_path.write_text(json.dumps(stats))
    return code


if __name__ == "__main__":
    sys.exit(main())
