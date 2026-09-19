#!/usr/bin/env python3
"""Build every ported package's own test suite with the fork and hold it to its count.

    ./harness/suites.py                  # every suite, three at a time
    ./harness/suites.py -s core -s toml-conformance
    ./harness/suites.py -j 1 -v          # one at a time, printing each run's output

A library's own suite is its check, and none of them is a corpus case
(`m1b-test.md` §TS5). What this gate adds is that they are run at all: `core`'s
suite had not built since D131 and nothing said so (`open-items.md`), which is
the failure a suite nobody runs has. Each suite is built from its checkout under
`vendor/` with `GENG_DEP_ERRORS=1`, run on node, and must report exactly the
count recorded here, with nothing failing, so a suite that loses tests is
noticed as surely as one that fails them. The counts and where they came from
are `m1b-test.md` §TS6.1 and §TS7.

Builds go to `.harness-work/suites/`, so a checkout's own `app` is never
overwritten. Each project's cache is its own, and the dependencies' artifacts
in `~/.cache/geng` are written by rename (D101), so suites in different
projects build at the same time; two modules of one project are built one after
the other.

`toml-conformance` runs toml-test v2.2.0 against `gren-toml`'s two interfaces.
Its binary is `vendor/gilramir/gren-toml/toml-test/.bin/toml-test`, which
`toml-test/conformance.sh` installs with `go install` the first time; the gate
fails, saying so, when it is not there.
"""

from __future__ import annotations

import argparse
import json
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
FORK = REPO / "vendor" / "gren-lang" / "compiler"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
WORK = REPO / ".harness-work" / "suites"
TOML_TEST = REPO / "vendor" / "gilramir" / "gren-toml" / "toml-test" / ".bin" / "toml-test"


@dataclass
class Run:
    """One module of a project, built and run, and what it must report."""

    module: str
    expected: dict[str, int]
    args: list[str] = field(default_factory=list)
    # Where the build goes, relative to the project, when a `node-test` script
    # runs the program from there; otherwise `.harness-work/suites/`.
    output: str | None = None
    # The `node --test` script a `node-test` run runs.
    script: str | None = None


@dataclass
class Suite:
    name: str
    project: str
    runs: list[Run]
    kind: str = "test-runner-node"
    # Other programs to build first, each (project, module, output) relative to
    # the repository, for a suite that runs them as child processes.
    prebuild: list[tuple[str, str, str]] = field(default_factory=list)


# `test-runner-node` ends with "Passed: N" and "Failed: N"; `gren-unit-node`
# with "OK — N passed" or "FAILED — N passed, N failed, N errored"; toml-test
# with a line per kind; `node --test` with "# pass N" and "# fail N".
SUITES = [
    Suite("core", "vendor/gren-lang/core/tests", [Run("Main", {"passed": 805, "failed": 0})]),
    Suite(
        "test",
        "vendor/gren-lang/test/tests",
        [
            Run("TestsMain", {"passed": 382, "failed": 0}),
            Run("SeedTestsMain", {"passed": 1, "failed": 0}),
        ],
    ),
    Suite(
        "compiler-common",
        "vendor/gren-lang/compiler-common/tests",
        [Run("Main", {"passed": 403, "failed": 0})],
    ),
    Suite(
        "compiler-node",
        "vendor/gren-lang/compiler-node/tests",
        [Run("Main", {"passed": 75, "failed": 0})],
    ),
    Suite(
        "compiler-node-cli",
        "vendor/gren-lang/compiler-node/integration-tests",
        [Run("Main", {"passed": 10, "failed": 0}, output="bin/app", script="test/commands.mjs")],
        kind="node-test",
    ),
    Suite("url", "packages/url/tests", [Run("Main", {"passed": 105, "failed": 0})]),
    Suite("node", "vendor/gren-lang/node/tests", [Run("Main", {"passed": 36, "failed": 0})]),
    Suite(
        "node-file-system",
        "vendor/gren-lang/node/integration-tests/file-system",
        [Run("Main", {"passed": 13, "failed": 0}, output="bin/app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "node-child-process",
        "vendor/gren-lang/node/integration-tests/child-process",
        [Run("Main", {"passed": 3, "failed": 0}, output="bin/app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "node-signals",
        "vendor/gren-lang/node/integration-tests/signals",
        [Run("Main", {"passed": 3, "failed": 0}, output="bin/app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "node-http-server",
        "vendor/gren-lang/node/integration-tests/http-server",
        [Run("Main", {"passed": 8, "failed": 0}, output="app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "node-http-client",
        "vendor/gren-lang/node/integration-tests/http-client",
        [Run("Tests", {"passed": 17, "failed": 0}, output="tests-app", script="test/requests.mjs")],
        kind="node-test",
        prebuild=[("vendor/gren-lang/node/integration-tests/http-client", "TestsServer", "server-app")],
    ),
    Suite(
        "node-websocket",
        "vendor/gren-lang/node/integration-tests/websocket",
        [Run("Main", {"passed": 13, "failed": 0}, output="app", script="test/requests.mjs")],
        kind="node-test",
    ),
    Suite(
        "core-integration",
        "vendor/gren-lang/core/integration_tests",
        [Run("Main", {"passed": 1022, "failed": 0})],
    ),
    Suite(
        "effectful-tests",
        "vendor/blaix/gren-effectful-tests/example",
        [Run("Main", {"passed": 7, "failed": 0})],
    ),
    Suite(
        "argparse",
        "vendor/gilramir/gren-argparse/tests",
        [Run("Main", {"passed": 136, "failed": 0})],
        prebuild=[
            ("vendor/gilramir/gren-argparse/examples/with-permissions", "Main", "app"),
            ("vendor/gilramir/gren-argparse/examples/root-with-permissions", "Main", "app"),
            ("vendor/gilramir/gren-argparse/examples/multiline-error", "Main", "app"),
        ],
    ),
    Suite(
        "unit-node",
        "vendor/gilramir/gren-unit-node/tests",
        [Run("Main", {"passed": 35, "failed": 0})],
        kind="unit-node",
    ),
    Suite(
        "bignum",
        "vendor/gilramir/gren-bignum/tests",
        [Run("Main", {"passed": 208, "failed": 0})],
        kind="unit-node",
    ),
    Suite(
        "civil-time",
        "vendor/gilramir/gren-civil-time/tests",
        [
            Run("Main", {"passed": 101, "failed": 0}),
            Run("Probe", {"passed": 3, "failed": 0}),
        ],
        kind="unit-node",
    ),
    Suite(
        "toml",
        "vendor/gilramir/gren-toml/tests",
        [Run("Main", {"passed": 266, "failed": 0})],
        kind="unit-node",
    ),
    Suite(
        "toml-conformance",
        "vendor/gilramir/gren-toml/toml-test",
        [
            Run(
                "Main",
                {
                    "valid passed": 214,
                    "valid failed": 0,
                    "encoder passed": 214,
                    "encoder failed": 0,
                    "invalid passed": 467,
                    "invalid failed": 0,
                },
            )
        ],
        kind="toml-test",
    ),
]


def env() -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_DEP_ERRORS"] = "1"
    e["NO_COLOR"] = "1"
    return e


def counts(kind: str, output: str) -> dict[str, int]:
    """The counts a run reported, by the names `Run.expected` uses."""
    found: dict[str, int] = {}
    output = re.sub(r"\x1b\[[0-9;]*m", "", output)
    if kind == "test-runner-node":
        for key in ("passed", "failed"):
            m = re.findall(rf"^{key.capitalize()}: (\d+)$", output, re.M)
            if m:
                found[key] = int(m[-1])
    elif kind == "unit-node":
        # An errored test is counted as failed: either way it did not pass.
        m = re.findall(r"^OK — (\d+) passed$", output, re.M)
        if m:
            found["passed"], found["failed"] = int(m[-1]), 0
        m = re.findall(r"^FAILED — (\d+) passed, (\d+) failed, (\d+) errored$", output, re.M)
        if m:
            passed, failed, errored = m[-1]
            found["passed"], found["failed"] = int(passed), int(failed) + int(errored)
    elif kind == "node-test":
        for key in ("pass", "fail"):
            m = re.findall(rf"^# {key} (\d+)$", output, re.M)
            if m:
                found[f"{key}ed" if key == "pass" else "failed"] = int(m[-1])
    elif kind == "toml-test":
        for m in re.finditer(r"^\s*(\w+) tests: (\d+) passed,\s+(\d+) failed", output, re.M):
            found[f"{m.group(1)} passed"] = int(m.group(2))
            found[f"{m.group(1)} failed"] = int(m.group(3))
    return found


def run_suite(suite: Suite, verbose: bool) -> tuple[Suite, bool, list[str], float]:
    start = time.monotonic()
    project = REPO / suite.project
    work = WORK / suite.name
    work.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    ok = True
    for where, module, output in suite.prebuild:
        build = subprocess.run(
            [str(DEVBOX_BIN / "node"), str(FORK / "app"), "make", module, f"--output={output}"],
            cwd=REPO / where,
            env=env(),
            capture_output=True,
            text=True,
            timeout=900,
        )
        if build.returncode != 0:
            ok = False
            lines.append(f"{where} {module}: does not build")
            lines += ["    " + l for l in (build.stdout + build.stderr).splitlines()]
    if not ok:
        return suite, ok, lines, time.monotonic() - start
    for run in suite.runs:
        exe = project / run.output if run.output else work / run.module
        exe.parent.mkdir(parents=True, exist_ok=True)
        build = subprocess.run(
            [str(DEVBOX_BIN / "node"), str(FORK / "app"), "make", run.module, f"--output={exe}"],
            cwd=project,
            env=env(),
            capture_output=True,
            text=True,
            timeout=900,
        )
        if build.returncode != 0:
            ok = False
            lines.append(f"{run.module}: does not build")
            lines += ["    " + l for l in (build.stdout + build.stderr).splitlines()]
            continue

        if suite.kind == "toml-test":
            if not TOML_TEST.exists():
                ok = False
                lines.append(f"{run.module}: {TOML_TEST.relative_to(REPO)} is missing; run toml-test/conformance.sh once")
                continue
            wrappers = []
            for word in ("decode", "encode"):
                wrapper = work / f"gren-toml-{word}"
                wrapper.write_text(f'#!/bin/sh\nexec "{DEVBOX_BIN / "node"}" "{exe}" {word} "$@"\n')
                wrapper.chmod(0o755)
                wrappers.append(wrapper)
            cmd = [str(TOML_TEST), "test", "-toml=1.1.0", f"-decoder={wrappers[0]}", f"-encoder={wrappers[1]}"]
        elif suite.kind == "node-test":
            manifest = json.loads((project / "package.json").read_text())
            needs = manifest.get("dependencies") or manifest.get("devDependencies")
            if needs and not (project / "node_modules").is_dir():
                ok = False
                lines.append(f"{run.module}: {suite.project}/node_modules is missing; run npm ci there once")
                continue
            exe.chmod(0o755)
            # A lock directory a killed run left behind makes every test wait on it.
            shutil.rmtree(project / ".lock", ignore_errors=True)
            cmd = [str(DEVBOX_BIN / "node"), "--test", run.script]
        else:
            cmd = [str(DEVBOX_BIN / "node"), str(exe), *run.args]

        result = subprocess.run(cmd, cwd=project, env=env(), capture_output=True, text=True, timeout=900)
        output = result.stdout + result.stderr
        found = counts(suite.kind, output)
        wrong = {k: (v, found.get(k)) for k, v in run.expected.items() if found.get(k) != v}
        shown = ", ".join(f"{k} {found.get(k)}" for k in run.expected)
        if wrong or result.returncode != 0:
            ok = False
            why = "; ".join(f"{k}: expected {e}, got {g}" for k, (e, g) in wrong.items())
            lines.append(f"{run.module}: {shown} (exit {result.returncode}{'; ' + why if why else ''})")
            lines += ["    " + l for l in output.splitlines()[-40:]]
        else:
            lines.append(f"{run.module}: {shown}")
            if verbose:
                lines += ["    " + l for l in output.splitlines()]
    return suite, ok, lines, time.monotonic() - start


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-s", "--suite", action="append", choices=[s.name for s in SUITES], help="suite(s) to run")
    ap.add_argument("-j", "--jobs", type=int, default=3, help="suites at once (default 3)")
    ap.add_argument("-v", "--verbose", action="store_true", help="print each run's output")
    args = ap.parse_args()

    chosen = [s for s in SUITES if not args.suite or s.name in args.suite]
    start = time.monotonic()
    failed = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        results = list(ex.map(lambda s: run_suite(s, args.verbose), chosen))
    for suite, ok, lines, seconds in results:
        print(f"[{'  ok  ' if ok else ' FAIL '}] {suite.name:17} {seconds:5.1f}s  {suite.project}")
        for line in lines:
            print(f"         {line}")
        if not ok:
            failed.append(suite.name)
    print(f"\n{len(chosen) - len(failed)}/{len(chosen)} suites pass in {time.monotonic() - start:.0f}s")
    if failed:
        print("failed: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
