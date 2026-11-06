#!/usr/bin/env python3
"""Geng programs built by `geng make --platform=windows` and run under Wine
(docs/m4-windows.md §WN14), each beside its Linux build:

- `posts/`, C threads answering rows through posts (D897), with a timer race;
  its Linux build and its Windows build must both print `expected.txt`.
- `corpus/accept/array-edges`, a program that prints, and
  `corpus/accept/os-stack-crash`, one that writes a line and then exhausts
  its stack: status 1 and D489's message.

It prints a line a check, as run.sh does, and exits nonzero if one fails. The
harness's `geng-c` target supplies the compiler and its environment; the
Windows build swaps in the cross toolchain from scripts/windows-toolchain.sh.
Run from the repository, inside devbox, with the toolchain built.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "harness"))
import run  # noqa: E402

HERE = Path(__file__).resolve().parent
WORK = ROOT / ".harness-work" / "windows-survey" / "programs"
TOOLS = ROOT / ".harness-work" / "windows-toolchain"
TARGET = run.GengC()
failed = False


def check(name: str, want: str, got: str) -> None:
    global failed
    if want == got:
        print(f"ok    {name}: {got}")
    else:
        print(f"FAIL  {name}: got [{got}], want [{want}]")
        failed = True


def env(platform: str) -> dict[str, str]:
    e = TARGET.env()
    if platform == "windows":
        e.update({
            "GENG_CC": "x86_64-w64-mingw32-clang",
            "GENG_CFLAGS": "-Wall -Wextra -Werror -Wno-unused-command-line-argument",
            "GENG_LDFLAGS": f"-L{(TOOLS / 'mcf').resolve()}/lib",
            "PATH": f"{TOOLS / 'clang' / 'bin'}:{TOOLS / 'wine' / 'bin'}:{e['PATH']}",
            "WINEPREFIX": str(ROOT / ".harness-work" / "windows-survey" / "prefix"),
            "WINEDEBUG": "-all",
            "WINEDLLOVERRIDES": "winedbg.exe=d",
        })
        e.pop("DISPLAY", None)
    return e


def build(project: Path, module: str, platform: str) -> Path | None:
    output = "app.exe" if platform == "windows" else "app"
    cmd = TARGET.compile_cmd(module, output) + [f"--platform={platform}"]
    p = subprocess.run(cmd, cwd=project, env=env(platform), capture_output=True, text=True, timeout=900)
    if p.returncode != 0:
        check(f"{project.name} builds for {platform}", "0", f"{p.returncode}: {(p.stdout + p.stderr)[-2000:]}")
        return None
    return project / output


def run_program(program: Path, platform: str) -> subprocess.CompletedProcess:
    # Capped as the harness caps every built program's run (geng-c's run_cmd).
    cmd = f'ulimit -v 4000000; MALLOC_ARENA_MAX=8 exec ./{program.name}'
    if platform == "windows":
        cmd = f"exec wine ./{program.name}"
    return subprocess.run(["sh", "-c", cmd], cwd=program.parent, env=env(platform), capture_output=True, timeout=300)


def posts() -> None:
    want = (HERE / "posts" / "expected.txt").read_text()
    for platform in ["linux", "windows"]:
        project = WORK / "posts" / platform
        shutil.rmtree(project, ignore_errors=True)
        shutil.copytree(HERE / "posts", project)
        program = build(project, "Main", platform)
        if program is None:
            continue
        done = run_program(program, platform)
        same = done.returncode == 0 and done.stdout.decode() == want
        check(f"posts on {platform}", "expected.txt", "expected.txt" if same else f"status {done.returncode}: {done.stdout[-300:]!r} {done.stderr[-300:]!r}")


def corpus() -> None:
    cases = {c.name: c for c in run.load_cases(["accept"])}
    ws = run.Workspace(TARGET, 0, WORK / "corpus")
    for name in ["array-edges", "os-stack-crash"]:
        case = cases[name]
        ws.stage(case)
        program = build(ws.dir, case.entry_module, "windows")
        if program is None:
            continue
        done = run_program(program, "windows")
        out = done.stdout.decode()
        if name.endswith("array-edges"):
            check(f"accept/{name} on windows", "expected.txt", "expected.txt" if done.returncode == 0 and out == (case.path / "expected.txt").read_text() else f"status {done.returncode}")
        else:
            first = done.stderr.decode().splitlines()[:1]
            check(f"accept/{name} on windows", f"1, {case.meta['stderr-first-line']}", f"{done.returncode}, {first[0] if first else ''}")
            check(f"accept/{name} keeps its line", "before the crash\n", out)


posts()
corpus()
sys.exit(1 if failed else 0)
