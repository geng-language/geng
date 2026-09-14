#!/usr/bin/env python3
"""`geng protobuf`'s reader, held to its corpus. `docs/m1b-protobuf.md` §Q17.

    ./harness/proto.py                 # every file under corpus/proto/
    ./harness/proto.py -f enum -v      # the ones whose name contains "enum", with diffs
    ./harness/proto.py --protoc        # and each file's second opinion from protoc

Two directories of `.proto` files, each beside an authored `.expected` (D68):

    corpus/proto/accept/<name>.proto     `geng protobuf --describe` must exit 0
    corpus/proto/accept/<name>.expected  and print exactly this
    corpus/proto/reject/<name>.proto     it must exit 1
    corpus/proto/reject/<name>.expected  and print exactly this to stderr

A refusal names the file as it was given, so each is run from its own directory
and the lines read `<name>.proto:line:col: reason`.

Every file's first line says what `protoc` does with it, `// protoc: accepts`
or `// protoc: refuses`, since `geng protobuf` refuses some files `protoc`
takes (proto2, imports, services; D178, D186) and the corpus should say which.
`--protoc` checks that line against `protoc`, and for an accepted file checks
the `.expected` against `scripts/protobuf-survey/parser/describe.py`, which
writes the same format from `protoc`'s descriptor. It needs a Python with
`grpcio-tools` (`--python`, default `/tmp/geng-protoc-venv/bin/python`), so the
gate runs without it, and it was run once when the corpus was written.

`schema/geng/core/v5.proto` is read as well, and must be accepted: it is the file
step 5 generates M2's Core codec from.
"""

from __future__ import annotations

import argparse
import difflib
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CORPUS = REPO / "corpus" / "proto"
FORK = REPO / "vendor" / "gren-lang" / "compiler"
V5 = REPO / "schema" / "geng" / "core" / "v5.proto"
DESCRIBE = REPO / "scripts" / "protobuf-survey" / "parser" / "describe.py"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"


def env() -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    return e


def geng(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(DEVBOX_BIN / "node"), str(FORK / "app"), "protobuf", *args],
        cwd=cwd,
        env=env(),
        capture_output=True,
        text=True,
        timeout=120,
    )


def diff(expected: str, actual: str) -> str:
    return "".join(
        difflib.unified_diff(
            expected.splitlines(keepends=True),
            actual.splitlines(keepends=True),
            "expected",
            "actual",
        )
    )


def protoc_says(path: Path) -> str:
    first = path.read_text().splitlines()[0] if path.read_text() else ""
    if first.strip() == "// protoc: accepts":
        return "accepts"
    if first.strip() == "// protoc: refuses":
        return "refuses"
    return ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-f", "--filter", help="only files whose name contains this")
    ap.add_argument("-v", "--verbose", action="store_true", help="show the diffs")
    ap.add_argument("--protoc", action="store_true", help="also check each file against protoc")
    ap.add_argument("--python", default="/tmp/geng-protoc-venv/bin/python", help="a Python with grpcio-tools")
    args = ap.parse_args()

    failures = 0
    checked = 0
    for kind in ("accept", "reject"):
        for proto in sorted((CORPUS / kind).glob("*.proto")):
            name = f"{kind}/{proto.stem}"
            if args.filter and args.filter not in name:
                continue
            checked += 1
            problems = []
            expected_file = proto.with_suffix(".expected")
            expected = expected_file.read_text() if expected_file.exists() else None
            if expected is None:
                problems.append(f"no {expected_file.name}")
            said = protoc_says(proto)
            if not said:
                problems.append("the first line does not say `// protoc: accepts` or `// protoc: refuses`")

            result = geng(["--describe", proto.name], proto.parent)
            if kind == "accept":
                if result.returncode != 0:
                    problems.append(f"exit {result.returncode}, refused:\n{result.stderr}")
                elif expected is not None and result.stdout != expected:
                    problems.append("the description differs" + (":\n" + diff(expected, result.stdout) if args.verbose else ""))
            else:
                if result.returncode != 1:
                    problems.append(f"exit {result.returncode}, where a refusal exits 1:\n{result.stdout}{result.stderr}")
                elif expected is not None and result.stderr != expected:
                    problems.append("the refusal differs" + (":\n" + diff(expected, result.stderr) if args.verbose else ""))
                if result.stdout:
                    problems.append(f"a refusal printed to stdout:\n{result.stdout}")

            if args.protoc and said:
                run = subprocess.run(
                    [args.python, "-m", "grpc_tools.protoc", f"-I{proto.parent}", "--descriptor_set_out=/dev/null", proto.name],
                    cwd=proto.parent,
                    capture_output=True,
                    text=True,
                )
                actually = "accepts" if run.returncode == 0 else "refuses"
                if actually != said:
                    problems.append(f"protoc {actually} it, and the file says protoc {said} it:\n{run.stderr}")
                if kind == "accept" and actually == "accepts" and expected is not None:
                    theirs = subprocess.run(
                        [args.python, str(DESCRIBE), str(proto)], capture_output=True, text=True
                    ).stdout
                    if theirs != expected:
                        problems.append("protoc's descriptor describes it differently:\n" + diff(expected, theirs))
                if kind == "reject" and args.verbose and run.stderr:
                    print(f"         protoc on {name}:\n" + "".join("           " + l + "\n" for l in run.stderr.splitlines()))

            if problems:
                failures += 1
                print(f"[ FAIL ] {name}")
                for p in problems:
                    print("         " + p.replace("\n", "\n         "))
            else:
                print(f"[  ok  ] {name}")

    if not args.filter or args.filter in "v5":
        checked += 1
        result = geng(["--describe", str(V5)], REPO)
        if result.returncode != 0:
            failures += 1
            print(f"[ FAIL ] schema/geng/core/v5.proto\n         {result.stderr}")
        else:
            print("[  ok  ] schema/geng/core/v5.proto")

    print(f"\n{checked} checked, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
