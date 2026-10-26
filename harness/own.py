#!/usr/bin/env python3
"""The ownership checker's refusals, held to `corpus/own/`. `docs/m4-own.md` §OW27.

    ./harness/own.py                  # every case
    ./harness/own.py -f once -v       # the cases whose name contains "once", with diffs
    ./harness/own.py --show once      # print a case's errors as they are now
    ./harness/own.py --show-lines once  # and its own modules' lines

Each `corpus/own/<case>/` is an application's `src/`, `Main` its root, and two
authored files (D68): `errors.txt`, the errors the build is refused with, as
`GENG_OWN_ERRORS` has the CLI write them without colour, empty for a case the
checker accepts; and `lines.txt`, the report's lines for the case's own modules
(`app:`), as `GENG_OWN_REPORT` has the CLI write them (`Geng.Own.Check`'s
columns), which pin the facts the errors are drawn from. The case is built with
the fork's `geng make` on node, which runs the checker in the build's held run
(D963, `Terminal.Own`), and a build with errors must be refused: exit non-zero,
with the errors on its output.

**Cold and warm.** Every case is built twice, and the second build, which reads
every module's check from its record (§OW26, D957), must write the same report
and the same errors as the first, byte for byte, the dependencies' lines and
`core`'s with the case's own. The builds share a `GENG_HOME` the gate makes
afresh each run, so the first case's first build checks `core` too, and every
case's first build checks its own modules: a warm report held to a cold one.

Builds go to `.harness-work/own/<case>/`. The case's `src/` is copied there, so
an error's header names `src/Main.geng` as an application's would.
"""

from __future__ import annotations

import argparse
import difflib
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CORPUS = REPO / "corpus" / "own"
FORK = REPO / "vendor" / "gren-lang" / "compiler"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
WORK = REPO / ".harness-work" / "own"

MANIFEST = """[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "node"
source-directories = ["src"]

[dependencies]
"""


def env(work: Path, build: str) -> dict[str, str]:
    e = dict(os.environ)
    for name in ("GENG_OWN_RULES", "GENG_UNCHECKED_OWNERSHIP", "GENG_OWN_REPORT", "GENG_OWN_ERRORS"):
        e.pop(name, None)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_HOME"] = str(WORK / "home")
    e["GENG_DEP_ERRORS"] = "1"
    e["NO_COLOR"] = "1"
    e["GENG_OWN_REPORT"] = str(work / f"report-{build}.tsv")
    e["GENG_OWN_ERRORS"] = str(work / f"errors-{build}.txt")
    return e


class Built:
    def __init__(self, status: int, output: str, report: str, errors: str):
        self.status = status
        self.output = output
        self.report = report
        self.errors = errors

    def own_lines(self) -> str:
        return "".join(line + "\n" for line in self.report.splitlines() if line.split("\t")[1:2] and line.split("\t")[1].startswith("app:"))


def build(case: Path, which: str) -> Built | str:
    """One build of the case, or why it could not be had."""
    work = WORK / case.name
    if which == "cold":
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        shutil.copytree(case / "src", work / "src")
        (work / "geng.toml").write_text(MANIFEST)
    for f in (work / f"report-{which}.tsv", work / f"errors-{which}.txt"):
        f.unlink(missing_ok=True)
    proc = subprocess.run(
        ["systemd-run", "--user", "--scope", "-p", "MemoryMax=8G", "-q", "node", str(FORK / "app"), "make", "Main", "--output=out.js"],
        cwd=work,
        env=env(work, which),
        capture_output=True,
        timeout=600,
    )
    output = (proc.stdout + proc.stderr).decode("utf-8", "replace")
    report = work / f"report-{which}.tsv"
    errors = work / f"errors-{which}.txt"
    if not report.exists():
        return "the build wrote no report:\n" + output
    if not errors.exists():
        return "the build wrote no errors file:\n" + output
    return Built(proc.returncode, output, report.read_text(), errors.read_text())


def diff(want: str, got: str, name: str) -> str:
    return "".join(difflib.unified_diff(want.splitlines(True), got.splitlines(True), f"{name} (expected)", f"{name} (this build)"))


def check(case: Path, verbose: bool) -> list[str]:
    """What is wrong with the case, empty when it holds."""
    cold = build(case, "cold")
    if isinstance(cold, str):
        return [cold]
    warm = build(case, "warm")
    if isinstance(warm, str):
        return [warm]
    problems = []
    want_errors = (case / "errors.txt").read_text()
    want_lines = (case / "lines.txt").read_text()
    if cold.errors != want_errors:
        problems.append("errors differ" + ("\n" + diff(want_errors, cold.errors, "errors.txt") if verbose else ""))
    if cold.own_lines() != want_lines:
        problems.append("lines differ" + ("\n" + diff(want_lines, cold.own_lines(), "lines.txt") if verbose else ""))
    refused = want_errors != ""
    if refused and cold.status == 0:
        problems.append("the build has errors and was not refused")
    if not refused and cold.status != 0:
        problems.append("the build was refused:\n" + cold.output)
    if refused and want_errors.splitlines()[0] not in cold.output:
        problems.append("the refusal does not show the errors:\n" + cold.output)
    if warm.report != cold.report:
        problems.append("the warm report is not the cold one" + ("\n" + diff(cold.report, warm.report, "report") if verbose else ""))
    if warm.errors != cold.errors:
        problems.append("the warm errors are not the cold ones" + ("\n" + diff(cold.errors, warm.errors, "errors") if verbose else ""))
    if warm.status != cold.status:
        problems.append(f"the warm build exited {warm.status}, the cold one {cold.status}")
    return problems


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("-f", "--filter", default="")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--show", metavar="CASE", help="print a case's errors as they are now")
    p.add_argument("--show-lines", metavar="CASE", help="print a case's own modules' lines as they are now")
    a = p.parse_args()
    shutil.rmtree(WORK / "home", ignore_errors=True)
    if a.show or a.show_lines:
        built = build(CORPUS / (a.show or a.show_lines), "cold")
        if isinstance(built, str):
            sys.exit(built)
        sys.stdout.write(built.errors if a.show else built.own_lines())
        return
    cases = sorted(c for c in CORPUS.iterdir() if c.is_dir() and a.filter in c.name)
    failed = 0
    for case in cases:
        problems = check(case, a.verbose)
        print(f"[{'  ok  ' if not problems else ' FAIL '}] own/{case.name}", flush=True)
        for problem in problems:
            print("        " + problem.replace("\n", "\n        "))
        failed += bool(problems)
    print(f"\n{len(cases)} cases: {len(cases) - failed} pass" + (f", {failed} FAIL" if failed else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
