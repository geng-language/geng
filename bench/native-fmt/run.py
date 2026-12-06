#!/usr/bin/env python3
"""docs/m3-os.md §OS13 step 6, and m3-native.md §NA14's last macro item:
`geng fmt --check` natively.

`src/Fmt.geng` is what the fork's `Terminal.Format` does to a file: parse,
render, parse again, compare the trees, render again and hold the two to a
fixed point, then ask whether the first rendering is the file's bytes. The
formatting is `gren-format-lib` over `compiler-common`'s parser, as it is in
the front end. `native/Main.geng` runs it as a native executable over `os`,
walking the directories it is given as `geng fmt` walks one, and
`node/Main.geng` runs it on node over `FileSystem`. The fourth column is the
front end's own `geng fmt --check` over the same directories, on node.

    ./run.py [--runs N] [DIRECTORY ...]

The directories default to `core`'s and the compiler's sources, the 1.3 MB
`pre-m3-js.md` §JS7 and §JS12 timed. Each column is run N times (default 5),
in a 4 GB scope. `format` is the best of the time each driver reports between
reading the files and answering; `whole run` is the best wall time, which adds
starting, walking and reading; `user` and `RSS` are that run's CPU time and
peak resident set. What the three drivers print has to be the same, and the
front end has to agree on how many files it looked at, before anything is
timed.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-fmt"
PACKAGES = {
    "github.com/geng-language/compiler-common": REPO / "vendor" / "gren-lang" / "compiler-common",
    "github.com/gilramir/gren-format-lib": REPO / "vendor" / "gilramir" / "gren-format-lib",
}
DIRECTORIES = [
    REPO / "vendor" / "gren-lang" / "core" / "src",
    REPO / "vendor" / "gren-lang" / "compiler" / "src",
]


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


def project(name: str, driver: str, target: run.Target) -> Path:
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    shutil.copyfile(HERE / driver / "Main.geng", where / "src" / "Main.geng")
    # The formatter's library from its sources, since the AST comparison and
    # the logical tree the benchmark drives are not exposed (releasing.md
    # Dnene118).
    shutil.copytree(REPO / "vendor" / "gilramir" / "gren-format-lib" / "src", where / "src", dirs_exist_ok=True)
    target.write_manifest(where, PACKAGES)
    return where


def native_env(cc: str) -> dict[str, str]:
    native = run.TARGETS["geng-c"]
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / cc), "GENG_CFLAGS": ""}
    env.pop("GENG_MONO_STRICT")
    return env


def build() -> dict[str, tuple[list[str], dict[str, str]]]:
    """Each column's command, and the environment it runs in."""
    native = run.TARGETS["geng-c"]
    where = project("native", "native", native)
    cmds = {}
    for column, cc in (("c", "clang"), ("gcc", "gcc")):
        sh(native.gren() + ["make", "Main", f"--output=fmt-{column}"], where, native_env(cc))
        cmds[column] = ([str(where / f"fmt-{column}")], dict(os.environ))
    js = run.TARGETS["geng-hs"]
    node = project("node", "node", js)
    sh(js.gren() + ["make", "Main", "--output=fmt"], node, js.env())
    cmds["node"] = ([str(run.devbox_bin() / "node"), str(node / "fmt")], dict(os.environ))
    # The front end needs the Haskell backend's path only to start, not to
    # format.
    cmds["geng fmt"] = (js.gren() + ["fmt", "--check"], js.env())
    return cmds


def measured(column: tuple[list[str], dict[str, str]], directories: list[Path], front_end: bool) -> tuple[float, float, int, str]:
    """Wall seconds, user seconds, peak RSS in KiB, and what it printed on
    both outputs."""
    cmd, env = column
    # RUSAGE_CHILDREN's ru_maxrss is the largest child so far, so each run is
    # measured by a fresh interpreter, which reports that one child's peak.
    probe = subprocess.run(
        [sys.executable, "-c", PROBE, *capped(cmd + [str(d) for d in directories])],
        cwd=REPO,
        capture_output=True,
        text=True,
        env=env,
    )
    found = re.match(r"(\S+) (\S+) (\d+) (-?\d+)\n", probe.stderr)
    if not found:
        sys.exit(f"!! {' '.join(cmd)}: {probe.stderr!r}")
    wall, user, rss, code = float(found.group(1)), float(found.group(2)), int(found.group(3)), int(found.group(4))
    if code != 0 and not (front_end and code == 1):
        sys.exit(f"!! {' '.join(cmd)} exited {code}:\n{probe.stdout}{probe.stderr[found.end():]}")
    return wall, user, rss, probe.stdout + probe.stderr[found.end() :]


PROBE = """
import resource, subprocess, sys, time
start = time.perf_counter()
done = subprocess.run(sys.argv[1:], capture_output=True, text=True)
wall = time.perf_counter() - start
usage = resource.getrusage(resource.RUSAGE_CHILDREN)
sys.stdout.write(done.stdout)
sys.stderr.write(f"{wall} {usage.ru_utime} {usage.ru_maxrss} {done.returncode}\\n" + done.stderr)
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("directories", nargs="*", type=Path)
    args = parser.parse_args()
    # Relative to the repository, where every column runs, so that the front
    # end's report does not wrap a long path.
    directories = [Path(os.path.relpath(d.resolve(), REPO)) for d in args.directories or DIRECTORIES]
    WORK.mkdir(parents=True, exist_ok=True)
    cmds = build()
    drivers = [c for c in cmds if c != "geng fmt"]
    first = measured(cmds["node"], directories, False)[3]
    for c in drivers:
        answer = measured(cmds[c], directories, False)[3]
        if re.sub(r"^format \d+ ms", "", answer) != re.sub(r"^format \d+ ms", "", first):
            sys.exit(f"!! {c} answered\n{answer}\nwhere node answered\n{first}")
    counted = re.match(r"format \d+ ms, (\d+) files, (\d+) bytes, (\d+) unformatted\n", first)
    files, size, unformatted = (int(g) for g in counted.groups())
    listed = sorted(first[counted.end() :].splitlines())
    front = measured(cmds["geng fmt"], directories, True)[3]
    if unformatted == 0:
        agrees = f"{files} file{'' if files == 1 else 's'} already formatted." in front
    else:
        agrees = sorted(line.strip() for line in front.splitlines() if line.startswith("    ") and line.strip().endswith(".geng")) == listed
    if not agrees:
        sys.exit(f"!! geng fmt --check answered\n{front}\nwhere the drivers found {files} files and\n{first}")
    print(f"the input: {files} files, {size:,} bytes, {unformatted} unformatted, from {', '.join(str(d) for d in directories)}")
    results = {c: [measured(cmds[c], directories, c == "geng fmt") for _ in range(args.runs)] for c in cmds}
    print(f"{'':<12}" + "".join(f"{c:>10}" for c in cmds) + f"   (best of {args.runs})")
    formats = {c: min(int(re.match(r"format (\d+) ms", r[3]).group(1)) for r in results[c]) for c in drivers}
    print(f"{'format, ms':<12}" + "".join(f"{formats[c]:>10}" if c in formats else f"{'':>10}" for c in cmds))
    best = {c: min(results[c], key=lambda r: r[0]) for c in cmds}
    print(f"{'whole, ms':<12}" + "".join(f"{best[c][0] * 1000:>10.0f}" for c in cmds))
    print(f"{'user, ms':<12}" + "".join(f"{best[c][1] * 1000:>10.0f}" for c in cmds))
    print(f"{'RSS, MB':<12}" + "".join(f"{best[c][2] / 1024:>10.0f}" for c in cmds))
    return 0


if __name__ == "__main__":
    sys.exit(main())
