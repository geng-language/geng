#!/usr/bin/env python3
"""The ownership checker's refusals, held to `corpus/own/`. `docs/m4-own.md` §OW27.

    ./harness/own.py                  # every case
    ./harness/own.py -f once -v       # the cases whose name contains "once", with diffs
    ./harness/own.py --show once      # print a case's errors as they are now
    ./harness/own.py --show-lines once  # and its own modules' lines
    ./harness/own.py --show-semver major  # a semver case's three outputs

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

**The passes held to the checker** (D976, §OW35). The checker reads Core as
lowered, and the passes after it may not change what it read: a builder is
written in place. Every case the checker accepts is built a third time with
`ORACLE_PASSES`, the passes that move or make a value up to `floatin`, and
`arraytr`, which takes every loop `arraypop` does and more, and the Core they
answer dumped (`GENG_DUMP_PASSED`); the checker, `internal/own/report`'s app,
is run over it and must find no violation. `case` and `tailcall`, which come
after, change the shape of a loop and not its order, and the checker does not
read their joins. `passes-order` and `passes-array` are cases for the two
passes that once failed it, `floatin` and `arraytr`.

**The semver cases** (§OW33, D970–D974). Each `corpus/own/semver/<case>/` is two
versions of a package's one module, `old.geng` and `new.geng`, published and
compared as `harness/refine.py`'s semver cases are, by its own `semver`: `geng
package diff 1.0.0` must print `expected.txt`, and `bump` then `validate` the
case's `versions.txt`. Then `geng generate docs` in the new version must give its
values the facts `docs.txt` holds, a line for each value with any, its
`ownership` field as JSON, and a line for each `@affine` type.

**Each case as a package** (`as_package.py`, `m4-test-gaps.md` §TG6.11). Each
case is also made a package, `Main` its one exposed module, renamed and
documented as a package's rules ask, and `geng package validate` there must
refuse exactly when `geng make` there does, with the same errors, which must
be the case's `errors.txt`'s headers. A case that uses `Debug` is skipped and
says so.
"""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import as_package

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CORPUS = REPO / "corpus" / "own"
FORK = REPO / "compiler"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
WORK = REPO / ".harness-work" / "own"

MANIFEST = """[application]
geng = "0.1.0 <= v"
runtime = "node"
source-directories = ["src"]

[dependencies]
"""


def env(work: Path, build: str) -> dict[str, str]:
    e = dict(os.environ)
    for name in ("GENG_OWN_REPORT", "GENG_OWN_ERRORS"):
        e.pop(name, None)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_STD"] = str(REPO / "std")
    e["GENG_HOME"] = str(WORK / "home")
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


ORACLE_PASSES = "specialize,foldspec,transient,arraytr,mono,inline,float,floatin"
REPORT_APP = WORK / "report-app"


def report_app() -> Path | str:
    """`internal/own/report`'s app, built once a run with the checker as it is."""
    if REPORT_APP.exists():
        return REPORT_APP
    WORK.mkdir(parents=True, exist_ok=True)
    e = env(WORK, "app")
    for name in ("GENG_OWN_REPORT", "GENG_OWN_ERRORS"):
        e.pop(name, None)
    proc = subprocess.run(
        ["systemd-run", "--user", "--scope", "-p", "MemoryMax=8G", "-q", "node", str(FORK / "app"), "make", "Main", f"--output={REPORT_APP}"],
        cwd=REPO / "internal" / "own" / "report",
        env=e,
        capture_output=True,
        timeout=900,
    )
    if proc.returncode != 0:
        return "the checker's report app did not build:\n" + (proc.stdout + proc.stderr).decode("utf-8", "replace")
    return REPORT_APP


def oracle(case: Path) -> list[str]:
    """The checker over the Core the passes answer: the violations it finds."""
    app = report_app()
    if isinstance(app, str):
        return [app]
    work = WORK / case.name
    passed = work / "passed"
    shutil.rmtree(passed, ignore_errors=True)
    passed.mkdir(parents=True)
    e = env(work, "oracle")
    e["GENG_CORE_PASSES"] = ORACLE_PASSES
    e["GENG_DUMP_PASSED"] = str(passed)
    proc = subprocess.run(
        ["systemd-run", "--user", "--scope", "-p", "MemoryMax=8G", "-q", "node", str(FORK / "app"), "make", "Main", "--output=oracle.js"],
        cwd=work,
        env=e,
        capture_output=True,
        timeout=600,
    )
    if proc.returncode != 0:
        return ["the build with the oracle's passes failed:\n" + (proc.stdout + proc.stderr).decode("utf-8", "replace")]
    done = subprocess.run(
        ["systemd-run", "--user", "--scope", "-p", "MemoryMax=6G", "-q", "node", str(app), str(passed)],
        env=e,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if done.returncode != 0:
        return ["the checker failed on the passed Core:\n" + done.stderr[-2000:]]
    found = [line for line in done.stdout.splitlines() if line.startswith("V\t")]
    if found:
        return ["the checker refuses the Core the passes answer:\n" + "\n".join(found)]
    return []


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
    if not refused and not problems:
        problems += oracle(case)
    return problems


SEMVER = CORPUS / "semver"


def refine_module():
    spec = importlib.util.spec_from_file_location("refine", HERE / "refine.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["refine"] = module
    spec.loader.exec_module(module)
    return module


def semver_outputs(case: Path) -> tuple[str, str, str] | str:
    """`diff`'s, `bump` and `validate`'s and `geng generate docs`'s output for a semver
    case, or why they could not be had."""
    refine = refine_module()
    diff, versions = refine.semver(case, root=WORK)
    if diff is None:
        return versions
    work = WORK / "semver" / case.name
    out = work / "docs.json"
    proc = subprocess.run(
        ["node", str(FORK / "app"), "generate", "docs", f"--output={out}"],
        cwd=work / "repo",
        env=refine.semver_env(work),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=600,
    )
    if proc.returncode != 0:
        return "geng generate docs failed:\n" + (proc.stdout + proc.stderr).decode("utf-8", "replace")
    docs = json.loads(out.read_text())
    lines = []
    for name, module in sorted(docs.items()):
        for union in module["unions"]:
            if union.get("affine"):
                lines.append(f"{name}.{union['name']} @affine")
        for value in module["values"]:
            if "ownership" in value:
                lines.append(f"{name}.{value['name']} {json.dumps(value['ownership'], sort_keys=True)}")
    return diff, versions, "".join(line + "\n" for line in sorted(lines))


def semver_check(case: Path, verbose: bool) -> list[str]:
    got = semver_outputs(case)
    if isinstance(got, str):
        return [got]
    problems = []
    for name, text in zip(("expected.txt", "versions.txt", "docs.txt"), got):
        want = (case / name).read_text()
        if text != want:
            problems.append(f"{name} differs" + ("\n" + diff(want, text, name) if verbose else ""))
    return problems


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("-f", "--filter", default="")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--show", metavar="CASE", help="print a case's errors as they are now")
    p.add_argument("--show-lines", metavar="CASE", help="print a case's own modules' lines as they are now")
    p.add_argument("--show-semver", metavar="CASE", help="print a semver case's diff, versions and docs as they are now")
    a = p.parse_args()
    shutil.rmtree(WORK / "home", ignore_errors=True)
    REPORT_APP.unlink(missing_ok=True)
    if a.show_semver:
        got = semver_outputs(SEMVER / a.show_semver)
        if isinstance(got, str):
            sys.exit(got)
        for name, text in zip(("expected.txt", "versions.txt", "docs.txt"), got):
            sys.stdout.write(f"==== {name}\n{text}")
        return
    if a.show or a.show_lines:
        built = build(CORPUS / (a.show or a.show_lines), "cold")
        if isinstance(built, str):
            sys.exit(built)
        sys.stdout.write(built.errors if a.show else built.own_lines())
        return
    cases = sorted(c for c in CORPUS.iterdir() if c.is_dir() and c != SEMVER and a.filter in c.name)
    versions = sorted(c for c in SEMVER.iterdir() if c.is_dir() and a.filter in f"semver/{c.name}") if SEMVER.is_dir() else []
    failed = 0
    # each case as a package as well, validate held to make, beside the
    # cases' own builds (as_package.py, m4-test-gaps.md §TG6.11)
    pool = ThreadPoolExecutor(max_workers=4)
    packaged = {case: pool.submit(as_package.agrees, case, WORK / "as-package" / case.name, FORK, env(WORK, "as-package")) for case in cases}
    for case in cases + versions:
        problems = semver_check(case, a.verbose) if case.parent == SEMVER else check(case, a.verbose)
        name = f"semver/{case.name}" if case.parent == SEMVER else case.name
        note = ""
        if case in packaged:
            kind, why = packaged[case].result()
            if kind == "FAIL":
                problems = [*problems, "as a package: " + (why if a.verbose else why.splitlines()[0])]
            elif kind == "skip":
                note = f" (as a package, skipped: {why})"
        print(f"[{'  ok  ' if not problems else ' FAIL '}] own/{name}{note}", flush=True)
        for problem in problems:
            print("        " + problem.replace("\n", "\n        "))
        failed += bool(problems)
    total = len(cases) + len(versions)
    print(f"\n{total} cases: {total - failed} pass" + (f", {failed} FAIL" if failed else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
