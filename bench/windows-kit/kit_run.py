#!/usr/bin/env python3
"""Run the Windows kit (`m4-windows.md` §WN11 step 5) on Windows:

    python run.py            everything automatic; writes results.txt
    python run.py -f os-     only the cases whose name holds "os-"

Each case's `app.exe` was built on Linux by `bench/windows-kit/build.py`, as
`geng-c-windows` builds it. Here it runs in a new folder of its own, and
`harness/run.py`'s `run_accept`, the harness's own code, judges what it did
against `expected.txt` and any `divergence.txt`. Every run is timed. Then the
probes: timer resolution, paths, the manifest, the zone's name, `strtod`'s
two parsers, the stack, and how long a new `.exe` takes to start.

`console` is not run here, since it is a window you type into: see
README.md.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT / "harness"))
import run as H  # noqa: E402

TIMEOUT = 120
out_lines: list[str] = []
# For trying the kit on Linux before it is copied: each Windows program run
# under this, `wine`.
WRAP = os.environ.get("GENG_KIT_WRAP", "").split()


def say(text: str = "") -> None:
    print(text, flush=True)
    out_lines.append(text)


def kill_tree(proc: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    proc.kill()


def run_timed(cmd: list[str], cwd: Path, env: dict[str, str] | None = None, stdin: bytes | None = None, timeout: int = TIMEOUT) -> tuple[subprocess.CompletedProcess, float]:
    """The command's result and the seconds it took. On a timeout the
    program and everything it started are ended, and `TimeoutExpired` is
    raised, as `subprocess.run` raises it."""
    if cmd and cmd[0].endswith(".exe"):
        cmd = [*WRAP, *cmd]
    start = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        out, err = proc.communicate(stdin, timeout=timeout)
    except subprocess.TimeoutExpired:
        kill_tree(proc)
        proc.communicate()
        raise
    return subprocess.CompletedProcess(cmd, proc.returncode, out, err), time.perf_counter() - start


class KitTarget(H.GengCWindows):
    """`geng-c-windows`, with Windows itself where Wine was."""

    def env(self) -> dict[str, str]:
        e = dict(os.environ)
        # As on Linux: `accept/core-time` records the zone without TZ.
        e.pop("TZ", None)
        return e

    def run_cmd(self, output: str) -> list[str]:
        return [f"{output}.exe"]


class KitWorkspace:
    """A case's own new folder, with its `app.exe` copied in: the program's
    working directory, as the harness's workspace is."""

    def __init__(self, target: KitTarget, case: H.Case, root: Path) -> None:
        self.target = target
        self.dir = root / case.name
        self.dir.mkdir(parents=True)
        shutil.copy2(case.path / "app.exe", self.dir / "app.exe")
        self.seconds: float | None = None
        self.status: int | None = None

    def compile(
        self, root_module: str, output: str | None, timeout: int, build_env: dict[str, str] | None = None
    ) -> H.Compile:
        return H.Compile(subprocess.CompletedProcess([], 0, "", ""), None)

    def sh(self, cmd: list[str], timeout: int, extra_env: dict[str, str] | None = None, stdin: bytes | None = None) -> subprocess.CompletedProcess:
        env = self.target.env()
        env.update(extra_env or {})
        if cmd and cmd[0] == "app.exe":
            cmd = [str(self.dir / "app.exe"), *cmd[1:]]
        proc, self.seconds = run_timed(cmd, self.dir, env, stdin, timeout)
        # Windows hands back the whole status, 0xC000013A for Ctrl-C's
        # default; Wine hands the harness its last byte, which is what the
        # corpus records (§WN13). The whole one is kept for the case's line.
        if proc.returncode > 255:
            self.status = proc.returncode
            proc.returncode &= 0xFF
        return H.decoded(proc)


# What the harness does on Linux that has no Windows form here: the case is
# run without it, and the result says so.
H.Case.limited = lambda self, cmd: cmd
H.Case.measured = lambda self, cmd, peak: cmd


def machine() -> None:
    say(f"machine: {platform.platform()}, {platform.machine()}, {os.cpu_count()} processors")
    say(f"python: {sys.version.split()[0]}")
    if os.name == "nt":
        import ctypes

        k32 = ctypes.windll.kernel32
        say(f"code pages: ANSI {k32.GetACP()}, OEM {k32.GetOEMCP()}, console output {k32.GetConsoleOutputCP()}, console input {k32.GetConsoleCP()}")
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as key:
                long_paths = winreg.QueryValueEx(key, "LongPathsEnabled")[0]
        except OSError:
            long_paths = "not set"
        say(f"LongPathsEnabled: {long_paths}")
    say(f"Windows Terminal: {'yes' if os.environ.get('WT_SESSION') else 'no'}")
    say(f"kit: {(KIT / 'built-from.txt').read_text().strip()}")


def cases(filter_text: str, root: Path) -> list[tuple[H.Result, float | None]]:
    target = KitTarget()
    results = []
    dirs = sorted(d for d in (KIT / "cases").iterdir() if (d / "app.exe").exists() and filter_text in d.name)
    say(f"\n=== {len(dirs)} accept cases, as geng-c-windows")
    for d in dirs:
        meta = json.loads((d / "case.json").read_text())
        notes = []
        if "open-files" in meta:
            notes.append(f"its open-files limit of {meta['open-files']} not set")
        if meta.pop("peak-resident-mb", None) is not None:
            notes.append("its peak memory not measured")
        case = H.Case("accept", d.name, d, meta)
        ws = KitWorkspace(target, case, root)
        r = H.run_accept(ws, case, TIMEOUT)
        if ws.status is not None:
            notes.append(f"status {ws.status:#010x}, compared by its last byte")
        mark = {H.PASS: "  ok  ", H.FAIL: " FAIL ", H.SKIP: " skip ", H.DIVERGES: " div  ", H.STALE: "STALE "}[r.status]
        detail = "; ".join(([r.detail] if r.detail else []) + notes)
        took = f" {ws.seconds:.2f}s" if ws.seconds is not None else ""
        say(f"[{mark}]{took} {case.id}{f'  ({detail})' if detail else ''}")
        if r.diff and r.status in (H.FAIL, H.STALE, H.DIVERGES):
            say(H.indent(r.diff))
        results.append((r, ws.seconds))
    counts: dict[str, int] = {}
    for r, _ in results:
        counts[r.status] = counts.get(r.status, 0) + 1
    say(f"\n{len(results)} case-runs: " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())))
    times = sorted(s for _, s in results if s is not None)
    if times:
        say(f"run time: median {statistics.median(times):.3f}s, fastest {times[0]:.3f}s, slowest {times[-1]:.3f}s")
        slow = sorted(((s, r.case.name) for r, s in results if s is not None), reverse=True)[:8]
        say("slowest: " + ", ".join(f"{n} {s:.2f}s" for s, n in slow))
    return results


def probe(name: str, root: Path, timeout: int = TIMEOUT) -> None:
    exe = KIT / "probes" / name / "app.exe"
    d = root / f"probe-{name}"
    d.mkdir()
    shutil.copy2(exe, d / "app.exe")
    say(f"\n=== probe: {name}")
    try:
        # Without `TZ`, as the cases run: it names the zone where it is set.
        env = {k: v for k, v in os.environ.items() if k != "TZ"}
        proc, secs = run_timed([str(d / "app.exe")], d, env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        say(f"timed out after {timeout}s")
        return
    say(proc.stdout.decode("utf-8", "backslashreplace").rstrip())
    if proc.stderr:
        say("standard error: " + proc.stderr.decode("utf-8", "backslashreplace").rstrip())
    say(f"exit {proc.returncode}, {secs:.2f}s")


def manifest(root: Path) -> None:
    """The manifest's three settings (Dnene1): the probe asks for the code
    page and long paths, and copies named like installers are started, which
    Windows would refuse without an administrator if `asInvoker` had not
    taken."""
    probe("manifest", root)
    d = root / "probe-manifest"
    for name in ("setup.exe", "update.exe"):
        shutil.copy2(d / "app.exe", d / name)
        try:
            proc, secs = run_timed([str(d / name)], d)
            say(f"{name}: started without asking for an administrator, exit {proc.returncode}")
        except OSError as e:
            say(f"{name}: not started: {e}")


def zone(root: Path) -> None:
    """The zone's name (Dnene3), with `TZ` unset as the cases run, beside
    Windows' own name for it and the user's country, which pick the row."""
    probe("zone", root)
    if os.name == "nt":
        got = subprocess.run(["tzutil", "/g"], capture_output=True, text=True)
        say(f"Windows' zone (tzutil /g): {got.stdout.strip() or got.stderr.strip()}")
        import ctypes

        k32 = ctypes.windll.kernel32
        buf = ctypes.create_unicode_buffer(8)
        geo = k32.GetUserGeoID(16)
        k32.GetGeoInfoW(geo, 4, buf, 8, 0)
        say(f"the user's country: {buf.value or 'none'}")


def strtod() -> None:
    say("\n=== strtod: mingw's (the one String.toFloat uses, D1079) and the UCRT's, against Python's float()")
    for variant in ("mingw", "ucrt"):
        proc = subprocess.run(
            [sys.executable, str(KIT / "strtod" / "parse_check.py"), str(KIT / "strtod" / f"parse-{variant}.exe"), "200000"],
            capture_output=True, text=True,
        )
        say(f"{variant}: exit {proc.returncode}")
        say(H.indent((proc.stdout + proc.stderr).strip()[-3000:]))


def stack(root: Path) -> None:
    say("\n=== stack: exhausted three times and caught, then the crash (D764, D1084)")
    want = "catch 1 1023;catch 2 1023;catch 3 1023;stack exhausted: the program recursed deeper than its 1 GiB stack;"
    try:
        proc, secs = run_timed([str(KIT / "stack" / "catch.exe"), "crash"], root)
    except subprocess.TimeoutExpired:
        say("timed out")
        return
    import re

    text = (proc.stdout + proc.stderr).decode("utf-8", "backslashreplace").replace("\r", "")
    got = "".join(re.sub(r": stack exhausted.*, (\d+) MiB deep", r" \1", l) + ";" for l in text.splitlines())
    say(f"{'ok' if got == want else 'DIFFERS'}: exit {proc.returncode}, {secs:.2f}s")
    say(H.indent(text.rstrip()))


def start_time(root: Path) -> None:
    """A new `.exe`'s first run against its second, five times: what
    Defender's scan of a program it has not seen costs (§WN9 item 6)."""
    say("\n=== start time: five new copies of one program, each run twice")
    src = KIT / "cases" / "hello" / "app.exe"
    if not src.exists():
        src = next((KIT / "cases").glob("*/app.exe"))
    say(f"program: {src.parent.name} ({src.stat().st_size // 1024} KiB)")
    d = root / "start-time"
    d.mkdir()
    for i in range(5):
        # A byte appended makes a file no scanner has a verdict on.
        exe = d / f"new{i}.exe"
        exe.write_bytes(src.read_bytes() + bytes([i]) + os.urandom(16))
        _, first = run_timed([str(exe)], d)
        _, second = run_timed([str(exe)], d)
        say(f"copy {i}: first run {first * 1000:.0f} ms, second {second * 1000:.0f} ms")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-f", "--filter", default="", help="only cases whose name holds this, and no probes")
    ap.add_argument("--keep", action="store_true", help="keep the folders the programs ran in")
    args = ap.parse_args()

    root = Path(tempfile.mkdtemp(prefix="geng-kit-"))
    try:
        machine()
        cases(args.filter, root)
        if not args.filter:
            probe("timer", root)
            probe("paths", root)
            manifest(root)
            zone(root)
            stack(root)
            start_time(root)
            strtod()
    finally:
        name = "results.txt" if not args.filter else f"results-{args.filter}.txt"
        (KIT / name).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
        print(f"\nwritten to {KIT / name}")
        if args.keep:
            print(f"the programs ran in {root}")
        else:
            shutil.rmtree(root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    # Python on Windows reads a file in the ANSI code page unless told
    # otherwise, and `harness/run.py` reads `expected.txt` without saying, as
    # Linux's UTF-8 lets it. UTF-8 mode makes UTF-8 the default for every
    # read, so the runner starts itself again in it.
    if not sys.flags.utf8_mode:
        sys.exit(subprocess.run([sys.executable, "-X", "utf8", *sys.argv]).returncode)
    sys.exit(main())
