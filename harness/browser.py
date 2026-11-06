#!/usr/bin/env python3
"""The browser gate (D1098, docs/browser.md §BR7).

Every case in corpus/browser/ is a `runtime = "browser"` application. Each is
built twice, as the page `geng make` writes (`index.html`) and as a script
(`--output=main.js`) loaded by a page of the harness's own, and each build is
loaded in Playwright's Chromium, Firefox and WebKit. What the page shows, and
every uncaught error and console.error after it (harness/browser-runner/run.mjs),
must be the case's expected.txt, in every engine and both shapes. A case's
`actions` in case.json (clicks, typing) are done first; run.mjs lists them.

The runner is an npm package pinned to one Playwright release:

    cd harness/browser-runner && npm install && npx playwright install

with node from this repository's devbox, since Playwright needs node 20 or
later. An engine whose browser cannot start on this machine is reported as
unavailable, and the gate fails unless it is left out with -e. Playwright's
own check of the host's libraries is skipped: it asks devbox's `ldd`, which
cannot see the system's, and the browser's own launch is the check that
counts.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CORPUS = REPO / "corpus" / "browser"
FORK = REPO / "vendor" / "gren-lang" / "compiler"
FORK_CORE = REPO / "vendor" / "gren-lang" / "core"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
RUNNER = HERE / "browser-runner"
WORK = REPO / ".harness-work" / "browser"
ENGINES = ["chromium", "firefox", "webkit"]

BROWSER = REPO / "packages" / "browser"

MANIFEST = f"""[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "browser"
source-directories = ["src"]

[dependencies]
"github.com/geng-language/browser" = "0.1.0 <= v < 0.2.0"

[sources]
"github.com/geng-language/browser" = {{ path = "{BROWSER}" }}
"""

SCRIPT_PAGE = """<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><title>{name}</title></head>
<body>
<script src="main.js"></script>
</body>
</html>
"""


def env() -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_CORE"] = str(FORK_CORE)
    e["GENG_HOME"] = str(WORK / "home")
    e["GENG_DEP_ERRORS"] = "1"
    e["NO_COLOR"] = "1"
    # Playwright checks a browser's libraries with the `ldd` on PATH before it
    # launches one, and devbox's is Nix's, which does not search the system's
    # library directories: on Linux Mint it reported GTK, glib and libstdc++
    # missing, all installed, and refused Firefox and WebKit. A library that
    # is missing still stops the launch, which is reported as unavailable.
    e["PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS"] = "1"
    return e


def build(case: Path) -> tuple[dict[str, Path], str]:
    """Both shapes of the case; the pages to load, or {} and why it failed."""
    work = WORK / case.name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    shutil.copytree(case / "src", work / "src")
    (work / "geng.toml").write_text(MANIFEST)
    root = "Main"
    for args in ([], ["--output=main.js"]):
        proc = subprocess.run(
            ["node", str(FORK / "app"), "make", root, *args],
            cwd=work,
            env=env(),
            capture_output=True,
            timeout=600,
        )
        if proc.returncode != 0:
            return {}, (proc.stdout + proc.stderr).decode("utf-8", "replace")
    (work / "script.html").write_text(SCRIPT_PAGE.format(name=root))
    return {"page": work / "index.html", "script": work / "script.html"}, ""


def load(engine: str, page: Path, actions: list | None = None, server: bool = False) -> tuple[str | None, str]:
    """What the page shows in the engine after the actions, with the runner's
    WebSocket server if asked for; None and why if it could not run."""
    proc = subprocess.run(
        ["node", str(RUNNER / "run.mjs"), engine, page.as_uri(), json.dumps(actions or []), "websocket" if server else ""],
        cwd=RUNNER,
        env=env(),
        capture_output=True,
        timeout=120,
    )
    if proc.returncode != 0:
        return None, proc.stderr.decode("utf-8", "replace")
    return proc.stdout.decode("utf-8", "replace"), ""


def unavailable(engine: str) -> str | None:
    """Why the engine's browser cannot start here, or None if it can."""
    probe = WORK / "probe.html"
    probe.parent.mkdir(parents=True, exist_ok=True)
    probe.write_text("<!DOCTYPE html><body>ok</body>")
    shown, why = load(engine, probe)
    if shown == "ok\n--- html\nok\n":
        return None
    lines = [l for l in why.splitlines() if l.strip() and not l.lstrip().startswith("at ")]
    return " / ".join(lines[:6]) or "no output"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-f", "--filter", action="append", default=[], help="only cases whose name contains this")
    parser.add_argument("-e", "--engine", action="append", choices=ENGINES, help="only this engine (repeatable)")
    parser.add_argument("-v", "--verbose", action="store_true", help="print each failure's diff")
    args = parser.parse_args()

    if not (RUNNER / "node_modules" / "playwright").exists():
        print(f"no Playwright: run `npm install && npx playwright install` in {RUNNER}")
        return 1

    failed = 0
    runnable = []
    for engine in args.engine or ENGINES:
        why = unavailable(engine)
        if why:
            print(f"UNAVAILABLE {engine}: {why}")
            failed += 1
        else:
            runnable.append(engine)

    cases = sorted(p for p in CORPUS.iterdir() if (p / "case.json").exists())
    cases = [c for c in cases if not args.filter or any(f in c.name for f in args.filter)]
    passed = 0
    for case in cases:
        pages, why = build(case)
        if not pages:
            print(f"FAIL {case.name}: does not build")
            if args.verbose:
                sys.stdout.write(why)
            failed += 1
            continue
        spec = json.loads((case / "case.json").read_text())
        actions = spec.get("actions", [])
        server = spec.get("websocket-server", False)
        for engine in runnable:
            # An engine whose page shows something the others' do not has
            # an expected file of its own (§BR13: WebKit reports a refused
            # WebSocket URL as an error the page threw, though it caught it).
            own = case / f"expected.{engine}.txt"
            expected = (own if own.exists() else case / "expected.txt").read_text()
            for shape, page in pages.items():
                shown, why = load(engine, page, actions, server)
                label = f"{case.name} [{engine}, {shape}]"
                if shown == expected:
                    passed += 1
                    continue
                failed += 1
                print(f"FAIL {label}")
                if args.verbose:
                    if shown is None:
                        sys.stdout.write(why)
                    else:
                        sys.stdout.writelines(
                            difflib.unified_diff(
                                expected.splitlines(True), shown.splitlines(True), "expected", "shown"
                            )
                        )
    print(f"browser: {passed} passed, {failed} failed, over {len(cases)} cases and {len(runnable)} engines")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
