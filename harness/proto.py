#!/usr/bin/env python3
"""`geng generate protobuf`, held to its corpus. `docs/m1b-protobuf.md` §Q17, §Q18.

    ./harness/proto.py                 # every file under corpus/proto/
    ./harness/proto.py -f enum -v      # the ones whose name contains "enum", with diffs
    ./harness/proto.py --protoc        # and each file's second opinion from protoc

Two directories of `.proto` files, each beside an authored `.expected` (D68):

    corpus/proto/accept/<name>.proto     `geng generate protobuf --describe` must exit 0
    corpus/proto/accept/<name>.expected  and print exactly this
    corpus/proto/reject/<name>.proto     `geng generate protobuf --output=DIR` must exit 1
    corpus/proto/reject/<name>.expected  and print exactly this to stderr

A refusal names the file as it was given, so each is run from its own directory
and the lines read `<name>.proto:line:col: reason`.

Every file's first line says what `protoc` does with it, `// protoc: accepts`
or `// protoc: refuses`, since `geng generate protobuf` refuses some files `protoc`
takes (proto2, imports, services; D178, D186) and the corpus should say which.
`--protoc` checks that line against `protoc`, and for an accepted file checks
the `.expected` against `scripts/protobuf-survey/parser/describe.py`, which
writes the same format from `protoc`'s descriptor. It needs a Python with
`grpcio-tools` (`--python`, default `/tmp/geng-protoc-venv/bin/python`), so the
gate runs without it, and it was run once when the corpus was written.

Generation (§Q18). Every accepted file must also generate a module, and a file
whose opening comment has a line `// generates: PATH` must generate exactly the
file at `PATH`: `demo.proto` and `edges.proto` name the `Demo` and `Edges`
modules `accept/protobuf-messages` and `accept/protobuf-edges` run, which were
written by hand before the generator existed. A refused file is run the way a
user generates, so a refusal from the mangling (D182) and one from the checker
look the same. `schema/geng/core/v7.proto` must be accepted and generate
exactly `internal/core-wire/src/Geng/Core/V7.geng`: that is M2's Core codec,
checked in so a Geng program can depend on it, and `harness/wire.py` runs it.
`schema/geng/solve/v1.proto` likewise generates exactly
`internal/solve/src/Geng/Solve/V1.geng`, the constraint dump the solver in Geng
reads (`docs/m4-self-host.md` §SH12), and `schema/geng/interface/v1.proto`
generates exactly `internal/front/src/Geng/Interface/V1.geng`, a module's
interface as the front in Geng reads it (§SH40, Dnene199), and
`schema/geng/build/v1.proto` exactly `internal/front/src/Geng/Build/V1.geng`,
a project's record of what it compiled as the builder in Geng keeps it
(§SH50, Dnene211).

Then two things of everything generated: `geng fmt --check` must pass on it, so
that a project formatting its sources in CI is not failed by generated ones, and
the modules must compile together on `geng-hs`, in a project shell of
`harness/run.py`'s with `github.com/geng-language/protobuf` in it.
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
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CORPUS = REPO / "corpus" / "proto"
FORK = REPO / "compiler"
V7 = REPO / "schema" / "geng" / "core" / "v7.proto"
# The schemas checked in with the module each generates: the file, and the
# module's path under a generated `src/`.
SCHEMAS = [
    (V7, Path("Geng") / "Core" / "V7.geng"),
    (REPO / "schema" / "geng" / "solve" / "v1.proto", Path("Geng") / "Solve" / "V1.geng"),
    (REPO / "schema" / "geng" / "interface" / "v1.proto", Path("Geng") / "Interface" / "V1.geng"),
    (REPO / "schema" / "geng" / "build" / "v1.proto", Path("Geng") / "Build" / "V1.geng"),
]
DESCRIBE = REPO / "scripts" / "protobuf-survey" / "parser" / "describe.py"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
WORK = REPO / ".harness-work" / "proto"


def env() -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_STD"] = str(REPO / "std")
    return e


def geng(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(DEVBOX_BIN / "node"), str(FORK / "app"), "generate", "protobuf", *args],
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


def generates(path: Path) -> Path | None:
    """The module an accepted file must generate exactly, from its opening comment."""
    for line in path.read_text().splitlines():
        if not line.startswith("//"):
            return None
        if line.startswith("// generates: "):
            return REPO / line[len("// generates: ") :].strip()
    return None


def load_run():
    spec = importlib.util.spec_from_file_location("run", HERE / "run.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["run"] = module
    spec.loader.exec_module(module)
    return module


def modules_under(src: Path) -> list[str]:
    return sorted(
        ".".join(p.relative_to(src).with_suffix("").parts) for p in src.rglob("*.geng")
    )


def compile_generated(project: Path) -> str | None:
    """Every generated module compiled together on `geng-hs`, or why not."""
    harness = load_run()
    target = harness.TARGETS["geng-hs"]
    problem = target.available()
    if problem:
        return f"geng-hs is not available: {problem}"
    src = project / "src"
    imports = "".join(f"import {m}\n" for m in modules_under(src))
    target.write_manifest(project)
    (src / "ProtoGateMain.geng").write_text(
        "module ProtoGateMain exposing (main)\n\n"
        + imports
        + "import Task exposing (Task)\n\n\nmain : Task Never {}\nmain =\n"
        + "    Task.succeed {}\n"
    )
    proc = subprocess.run(
        target.compile_cmd("ProtoGateMain", "/dev/null"),
        cwd=project,
        env=target.env(),
        capture_output=True,
        text=True,
        timeout=900,
    )
    (src / "ProtoGateMain.geng").unlink()
    if proc.returncode != 0:
        return proc.stdout + proc.stderr
    return None


def protoc_says(path: Path) -> str:
    first = path.read_text().splitlines()[0] if path.read_text() else ""
    if first.strip() == "// protoc: accepts":
        return "accepts"
    if first.strip() == "// protoc: refuses":
        return "refuses"
    return ""


def generate(proto: Path, src: Path, verbose: bool) -> list[str]:
    """An accepted file's module: written, and equal to its `// generates:` file."""
    out = WORK / "one" / proto.stem
    shutil.rmtree(out, ignore_errors=True)
    result = geng([f"--output={out}", proto.name], proto.parent)
    if result.returncode != 0:
        return [f"generating: exit {result.returncode}:\n{result.stderr}"]
    written = sorted(out.rglob("*.geng"))
    if len(written) != 1:
        return [f"generating wrote {len(written)} modules, not one"]
    problems = []
    want = generates(proto)
    if want is not None:
        if not want.exists():
            problems.append(f"it names {want.relative_to(REPO)}, which does not exist")
        elif want.read_text() != written[0].read_text():
            problems.append(
                f"the generated module differs from {want.relative_to(REPO)}"
                + (":\n" + diff(want.read_text(), written[0].read_text()) if verbose else "")
            )
    dest = src / written[0].relative_to(out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(written[0], dest)
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-f", "--filter", help="only files whose name contains this")
    ap.add_argument("-v", "--verbose", action="store_true", help="show the diffs")
    ap.add_argument("--protoc", action="store_true", help="also check each file against protoc")
    ap.add_argument("--python", default="/tmp/geng-protoc-venv/bin/python", help="a Python with grpcio-tools")
    args = ap.parse_args()

    failures = 0
    checked = 0
    shutil.rmtree(WORK, ignore_errors=True)
    project = WORK / "project"
    (project / "src").mkdir(parents=True)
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

            if kind == "accept":
                result = geng(["--describe", proto.name], proto.parent)
                if result.returncode != 0:
                    problems.append(f"exit {result.returncode}, refused:\n{result.stderr}")
                elif expected is not None and result.stdout != expected:
                    problems.append("the description differs" + (":\n" + diff(expected, result.stdout) if args.verbose else ""))
                problems += generate(proto, project / "src", args.verbose)
            else:
                result = geng([f"--output={WORK / 'refused'}", proto.name], proto.parent)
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

    for schema, module in SCHEMAS:
        label = str(schema.relative_to(REPO))
        if args.filter and args.filter not in label:
            continue
        checked += 1
        result = geng(["--describe", str(schema)], REPO)
        made = geng(["--proto-path=schema", f"--output={project / 'src'}", label], REPO)
        want = generates(schema)
        written = project / "src" / module
        if result.returncode != 0 or made.returncode != 0:
            failures += 1
            print(f"[ FAIL ] {label}\n         {result.stderr}{made.stderr}")
        elif want is None or not want.exists() or want.read_text() != written.read_text():
            failures += 1
            print(f"[ FAIL ] {label}\n         the generated module differs from {want}")
        else:
            print(f"[  ok  ] {label}")

    generated = sorted((project / "src").rglob("*.geng"))
    if generated:
        checked += 1
        fmt = subprocess.run(
            [str(DEVBOX_BIN / "node"), str(FORK / "app"), "fmt", "--check", *map(str, generated)],
            cwd=project,
            env=env(),
            capture_output=True,
            text=True,
            timeout=300,
        )
        if fmt.returncode != 0:
            failures += 1
            print(f"[ FAIL ] geng fmt --check would change generated modules:\n{fmt.stdout}{fmt.stderr}")
        else:
            print(f"[  ok  ] geng fmt --check leaves the {len(generated)} generated modules alone")

        checked += 1
        problem = compile_generated(project)
        if problem:
            failures += 1
            print("[ FAIL ] the generated modules do not compile together:\n         " + problem.replace("\n", "\n         "))
        else:
            print(f"[  ok  ] the {len(generated)} generated modules compile together on geng-hs")

    print(f"\n{checked} checked, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
