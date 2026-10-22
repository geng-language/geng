#!/usr/bin/env python3
"""The refinement checker's conditions, held to `corpus/refine/`. `docs/m4-refine.md` §RF19.

    ./harness/refine.py                  # every case
    ./harness/refine.py -f callbacks -v  # the cases whose name contains "callbacks", with diffs
    ./harness/refine.py --show results   # print a case's report as it is now
    ./harness/refine.py --show-errors results  # and its errors

Each `corpus/refine/<case>/` is an application's `src/`, `Main` its root, and an
authored `expected.txt` (D68): one line a goal, the module, the definition, where,
what is required as written, and the outcome. The case is built with the fork's
`geng make` on node, which runs the checker between two runs of the compiler
binary (D833, `Terminal.Refine`), with two variables: `GENG_REFINE_REPORT`,
which has the CLI write every goal's line, proved or not; and
`GENG_UNCHECKED_REFINEMENTS`, which lets a case written to be refused build
anyway, so that its report is there to compare (D825). The report must equal
`expected.txt` byte for byte.

A case with a `checks-core` file is built with `GENG_REFINE_CORE` as well, so
its report holds every goal `core` raises (§RF27, D845), which no build
checks; its `errors.txt` must be empty, since `core` is held to every goal
proved.

A third, `GENG_REFINE_ERRORS`, has the CLI write the errors the goals that
are not proved would refuse the program with, without colour (§RF26, D811),
and those must equal the case's `errors.txt`. The case's `src/` is copied into
the work directory, so an error's header names `src/Main.geng` as an
application's would.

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


def env(work: Path, with_core: bool = False) -> dict[str, str]:
    e = dict(os.environ)
    if with_core:
        e["GENG_REFINE_CORE"] = "1"
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_HOME"] = str(WORK / "home")
    e["GENG_DEP_ERRORS"] = "1"
    e["NO_COLOR"] = "1"
    e["GENG_UNCHECKED_REFINEMENTS"] = "1"
    e["GENG_REFINE_REPORT"] = str(work / "report.txt")
    e["GENG_REFINE_ERRORS"] = str(work / "errors.txt")
    return e


def report(case: Path) -> tuple[str | None, str]:
    """The case's report and its errors, or None and why they could not be had."""
    work = WORK / case.name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    shutil.copytree(case / "src", work / "src")
    (work / "geng.toml").write_text(MANIFEST.format(src="src"))
    proc = subprocess.run(
        ["node", str(FORK / "app"), "make", "Main", "--output=out.js"],
        cwd=work,
        env=env(work, (case / "checks-core").exists()),
        capture_output=True,
        timeout=600,
    )
    if proc.returncode != 0:
        return None, (proc.stdout + proc.stderr).decode("utf-8", "replace")
    out = work / "report.txt"
    errors = work / "errors.txt"
    if not out.exists():
        return None, "the build wrote no report"
    if not errors.exists():
        return None, "the build wrote no errors file"
    return out.read_text(), errors.read_text()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-f", "--filter", action="append", default=[], help="only cases whose name contains this")
    parser.add_argument("-v", "--verbose", action="store_true", help="print each failing case's diff")
    parser.add_argument("--show", metavar="CASE", help="print CASE's report as the checker writes it now")
    parser.add_argument("--show-errors", metavar="CASE", help="print CASE's errors as the CLI writes them now")
    args = parser.parse_args()

    if args.show or args.show_errors:
        text, errors = report(CORPUS / (args.show or args.show_errors))
        if text is None:
            sys.stdout.write(errors)
            return 1
        sys.stdout.write(text if args.show else errors)
        return 0

    cases = sorted(p for p in CORPUS.iterdir() if (p / "src").is_dir())
    if args.filter:
        cases = [c for c in cases if any(f in c.name for f in args.filter)]
    failed = []
    for case in cases:
        text, errors = report(case)
        if text is None:
            print(f"[ FAIL ] {case.name}: does not build")
            if args.verbose:
                print(errors)
            failed.append(case.name)
            continue
        differs = []
        for name, got in (("expected.txt", text), ("errors.txt", errors)):
            path = case / name
            if not path.exists():
                differs.append(f"no {name}")
                continue
            want = path.read_text()
            if got != want:
                differs.append(f"{name} differs")
                if args.verbose:
                    sys.stdout.writelines(
                        difflib.unified_diff(
                            want.splitlines(keepends=True),
                            got.splitlines(keepends=True),
                            fromfile=f"{case.name}/{name}",
                            tofile="now",
                        )
                    )
        if (case / "checks-core").exists() and errors != "":
            differs.append("core has a goal not proved")
        if differs:
            print(f"[ FAIL ] {case.name}: " + ", ".join(differs))
            failed.append(case.name)
        else:
            refused = errors.count("\n-- ") + (1 if errors.startswith("-- ") else 0)
            print(f"[  ok  ] {case.name}: {len(text.splitlines())} goals, {refused} errors")
    print(f"\n{len(cases) - len(failed)}/{len(cases)} cases pass")
    if failed:
        print("failed: " + " ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
