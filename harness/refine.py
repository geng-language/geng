#!/usr/bin/env python3
"""The refinement checker's conditions, held to `corpus/refine/`. `docs/m4-refine.md` §RF19.

    ./harness/refine.py                  # every case
    ./harness/refine.py -f callbacks -v  # the cases whose name contains "callbacks", with diffs
    ./harness/refine.py --show results   # print a case's report as it is now

Each `corpus/refine/<case>/` is an application's `src/`, `Main` its root, and an
authored `expected.txt` (D68): one line a goal, the module, the definition, where,
what is required as written, and the outcome. The case is built with the fork's
`geng make` on node with three variables: `GENG_UNCHECKED_REFINEMENTS`, because
every target still refuses a refinement until the checker decides (D819, D825);
`GENG_DUMP_WIRE`, which has the build write every module of the program as
pre-pass Core; and `GENG_REFINE_REPORT`, which has the CLI walk the
application's modules over that Core and write the report (`Terminal.Refine`).
The report must equal `expected.txt` byte for byte.

Builds go to `.harness-work/refine/<case>/`, with a `GENG_HOME` of the gate's
own so a user's cache is not touched, shared by the cases so `core` is built once.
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
CORPUS = REPO / "corpus" / "refine"
FORK = REPO / "vendor" / "gren-lang" / "compiler"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
WORK = REPO / ".harness-work" / "refine"

MANIFEST = """[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "node"
source-directories = ["{src}"]

[dependencies]
"""


def env(work: Path) -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_HOME"] = str(WORK / "home")
    e["GENG_DEP_ERRORS"] = "1"
    e["NO_COLOR"] = "1"
    e["GENG_UNCHECKED_REFINEMENTS"] = "1"
    e["GENG_DUMP_WIRE"] = str(work / "wire")
    e["GENG_REFINE_REPORT"] = str(work / "report.txt")
    return e


def report(case: Path) -> tuple[str | None, str]:
    """The case's report, or None and why it could not be had."""
    work = WORK / case.name
    shutil.rmtree(work, ignore_errors=True)
    (work / "wire").mkdir(parents=True)
    src = os.path.relpath(case / "src", work)
    (work / "geng.toml").write_text(MANIFEST.format(src=src))
    proc = subprocess.run(
        ["node", str(FORK / "app"), "make", "Main", "--output=out.js"],
        cwd=work,
        env=env(work),
        capture_output=True,
        timeout=600,
    )
    if proc.returncode != 0:
        return None, (proc.stdout + proc.stderr).decode("utf-8", "replace")
    out = work / "report.txt"
    if not out.exists():
        return None, "the build wrote no report"
    return out.read_text(), ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-f", "--filter", action="append", default=[], help="only cases whose name contains this")
    parser.add_argument("-v", "--verbose", action="store_true", help="print each failing case's diff")
    parser.add_argument("--show", metavar="CASE", help="print CASE's report as the checker writes it now")
    args = parser.parse_args()

    if args.show:
        text, why = report(CORPUS / args.show)
        sys.stdout.write(text if text is not None else why)
        return 0 if text is not None else 1

    cases = sorted(p for p in CORPUS.iterdir() if (p / "src").is_dir())
    if args.filter:
        cases = [c for c in cases if any(f in c.name for f in args.filter)]
    failed = []
    for case in cases:
        expected_path = case / "expected.txt"
        text, why = report(case)
        if text is None:
            print(f"[ FAIL ] {case.name}: does not build")
            if args.verbose:
                print(why)
            failed.append(case.name)
            continue
        if not expected_path.exists():
            print(f"[ FAIL ] {case.name}: no expected.txt")
            failed.append(case.name)
            continue
        expected = expected_path.read_text()
        if text == expected:
            print(f"[  ok  ] {case.name}: {len(text.splitlines())} goals")
        else:
            print(f"[ FAIL ] {case.name}: the report differs")
            if args.verbose:
                sys.stdout.writelines(
                    difflib.unified_diff(
                        expected.splitlines(keepends=True),
                        text.splitlines(keepends=True),
                        fromfile=f"{case.name}/expected.txt",
                        tofile="report",
                    )
                )
            failed.append(case.name)
    print(f"\n{len(cases) - len(failed)}/{len(cases)} cases pass")
    if failed:
        print("failed: " + " ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
