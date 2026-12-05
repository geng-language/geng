#!/usr/bin/env python3
"""The quadratic shapes report, held to `corpus/quad/`. `docs/m4-quadratic.md` §QD12, D1070.

    ./harness/quad.py                 # every case
    ./harness/quad.py -f rewalk -v    # the cases whose name contains "rewalk", with diffs
    ./harness/quad.py --show forked   # print a case's report as it is now

Each `corpus/quad/<case>/` is an application's `src/`, `Main` its root, and an
authored `expected.txt` (D68): the report's lines for the application's own
modules, the package column left out, sorted. A case is either a check's,
whose functions the report must name, or a refinement's (§QD3, 1–7), whose
functions are the false positive the refinement took away and must be named
by nothing. Lines for `core` and the other packages are not compared: they
move with code no case is about.

The case is built with the fork's `geng make` on node and
`GENG_QUAD_REPORT`. The report is written by the passes, which a build with
`--output=/dev/null` does not run, so the build writes a file. The first case
is also built once without the variable, which must write no report.

Builds go to `.harness-work/quad/<case>/`, with a `GENG_HOME` of the gate's
own, shared by the cases so `core` is built once.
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
CORPUS = REPO / "corpus" / "quad"
FORK = REPO / "vendor" / "gren-lang" / "compiler"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
WORK = REPO / ".harness-work" / "quad"

MANIFEST = """[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "node"
source-directories = ["src"]

[dependencies]
"""


def env(report: Path | None) -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_STD"] = str(REPO / "std")
    e["GENG_HOME"] = str(WORK / "home")
    e["GENG_DEP_ERRORS"] = "1"
    e["NO_COLOR"] = "1"
    e.pop("GENG_QUAD_REPORT", None)
    if report is not None:
        e["GENG_QUAD_REPORT"] = str(report)
    return e


def build(case: Path, reporting: bool = True) -> tuple[Path | None, str]:
    """Build the case; the report's path, or None and why the build failed."""
    work = WORK / case.name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    shutil.copytree(case / "src", work / "src")
    (work / "geng.toml").write_text(MANIFEST)
    report = work / "report.tsv"
    proc = subprocess.run(
        ["node", str(FORK / "app"), "make", "Main", "--output=out.js"],
        cwd=work,
        env=env(report if reporting else None),
        capture_output=True,
        timeout=600,
    )
    if proc.returncode != 0:
        return None, (proc.stdout + proc.stderr).decode("utf-8", "replace")
    return report, ""


def own_lines(report: Path) -> str:
    """The application's lines of a report, without the package column, sorted."""
    if not report.exists():
        return ""
    lines = set()
    for line in report.read_text().splitlines():
        cols = line.split("\t")
        if len(cols) == 6 and cols[1] == "app":
            lines.add("\t".join([cols[0], *cols[2:]]))
    return "".join(f"{l}\n" for l in sorted(lines))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-f", "--filter", action="append", default=[], help="only cases whose name contains this")
    parser.add_argument("-v", "--verbose", action="store_true", help="print each failing case's diff")
    parser.add_argument("--show", metavar="CASE", help="print CASE's lines as the report writes them now")
    args = parser.parse_args()

    if args.show:
        report, why = build(CORPUS / args.show)
        if report is None:
            sys.stdout.write(why)
            return 1
        sys.stdout.write(own_lines(report))
        return 0

    cases = sorted(p for p in CORPUS.iterdir() if (p / "src").is_dir())
    if args.filter:
        cases = [c for c in cases if any(f in c.name for f in args.filter)]
    failed = []

    if cases and not args.filter:
        silent, why = build(cases[0], reporting=False)
        if silent is None:
            print(f"[ FAIL ] {cases[0].name} without the variable: does not build")
            failed.append(f"{cases[0].name} (silent)")
        elif silent.exists():
            print(f"[ FAIL ] {cases[0].name} without the variable: a report was written")
            failed.append(f"{cases[0].name} (silent)")

    for case in cases:
        report, why = build(case)
        if report is None:
            print(f"[ FAIL ] {case.name}: does not build")
            if args.verbose:
                print(why)
            failed.append(case.name)
            continue
        if not report.exists():
            print(f"[ FAIL ] {case.name}: the build wrote no report")
            failed.append(case.name)
            continue
        got = own_lines(report)
        path = case / "expected.txt"
        want = path.read_text() if path.exists() else None
        if got != want:
            print(f"[ FAIL ] {case.name}: " + ("no expected.txt" if want is None else "expected.txt differs"))
            if args.verbose and want is not None:
                sys.stdout.writelines(
                    difflib.unified_diff(
                        want.splitlines(keepends=True),
                        got.splitlines(keepends=True),
                        fromfile=f"{case.name}/expected.txt",
                        tofile="now",
                    )
                )
            failed.append(case.name)
            continue
        named = got.count("\n")
        print(f"[  ok  ] {case.name}: {named} line(s)")

    print(f"\n{len(cases) - len([f for f in failed if not f.endswith('(silent)')])}/{len(cases)} cases pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
