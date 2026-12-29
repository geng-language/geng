#!/usr/bin/env python3
"""The browser gate (D1098, docs/browser.md §BR7).

Every case in corpus/browser/ is a `runtime = "browser"` application. Each is
built twice, as the page `geng make` writes (`index.html`) and as a script
(`--output=main.js`) loaded by a page of the harness's own, and each build is
loaded in Playwright's Chromium, Firefox and WebKit. A third build, the page
with `--optimize`, is loaded in Chromium alone: what `--optimize` can break is
the JavaScript, the same in every engine (docs/browser.md §BR21). What the page
shows, and every uncaught error and console.error after it
(harness/browser-runner/run.mjs), must be the case's expected.txt, in every
engine and every shape. A case's
`actions` in case.json (clicks, typing) are done first; run.mjs lists them.
Its `before` is a script run in the page ahead of the page's own.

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
FORK = REPO / "compiler"
FORK_CORE = REPO / "std" / "core"
FORK_STD = REPO / "std"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
RUNNER = HERE / "browser-runner"
WORK = REPO / ".harness-work" / "browser"
ENGINES = ["chromium", "firefox", "webkit"]
# the engine the optimized page is loaded in (§BR21)
OPTIMIZED_ENGINE = "chromium"

BROWSER = REPO / "std" / "browser"

MANIFEST = f"""[application]
geng = "0.1.0 <= v"
runtime = "browser"
source-directories = ["src"]

[dependencies]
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
    e["GENG_STD"] = str(FORK_STD)
    e["GENG_HOME"] = str(WORK / "home")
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
    # the optimized page is built from a copy of its own, since it is also
    # index.html (§BR21)
    optimized = work / "optimized"
    shutil.copytree(case / "src", optimized / "src")
    (optimized / "geng.toml").write_text(MANIFEST)
    root = "Main"
    for where, args in ((work, []), (work, ["--output=main.js"]), (optimized, ["--optimize"])):
        proc = subprocess.run(
            ["node", str(FORK / "app"), "make", root, *args],
            cwd=where,
            env=env(),
            capture_output=True,
            timeout=600,
        )
        if proc.returncode != 0:
            return {}, (proc.stdout + proc.stderr).decode("utf-8", "replace")
    (work / "script.html").write_text(SCRIPT_PAGE.format(name=root))
    return {"page": work / "index.html", "script": work / "script.html", "optimized": optimized / "index.html"}, ""


def load(engine: str, page: Path, actions: list | None = None, server: str = "", before: str = "") -> tuple[str | None, str]:
    """What the page shows in the engine after the actions, with the runner's
    WebSocket server ("websocket") or HTTP servers ("http") if asked for, and
    the case's `before` script run ahead of the page's own; None and why if it
    could not run."""
    proc = subprocess.run(
        ["node", str(RUNNER / "run.mjs"), engine, page.as_uri(), json.dumps(actions or []), server, before],
        cwd=RUNNER,
        env=env(),
        capture_output=True,
        timeout=120,
    )
    if proc.returncode != 0:
        return None, proc.stderr.decode("utf-8", "replace")
    return proc.stdout.decode("utf-8", "replace"), proc.stderr.decode("utf-8", "replace")


# The oldest engines the release notes promise a program runs on (Dgmk69).
# Playwright runs its own builds, newer than these, so the gate names what it
# ran beside them: what the corpus holds here is not yet held at the floor
# (releasing.md §RL23 item 13).
FLOORS = {"chromium": "Chrome 111", "firefox": "Firefox 119", "webkit": "Safari 16.4"}


def unavailable(engine: str) -> str | None:
    """Why the engine's browser cannot start here, or None if it can. It
    prints the version that started."""
    probe = WORK / "probe.html"
    probe.parent.mkdir(parents=True, exist_ok=True)
    probe.write_text("<!DOCTYPE html><body>ok</body>")
    shown, why = load(engine, probe)
    if shown == "ok\n--- html\nok\n":
        version = next((l.split(": ", 1)[1] for l in why.splitlines() if l.startswith("engine version: ")), "unknown")
        print(f"{engine} {version} (the notes promise {FLOORS[engine]})")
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
        server = "websocket" if spec.get("websocket-server") else "http" if spec.get("http-server") else ""
        # a script run in the page before the page's own (§BR19)
        before = spec.get("before", "")
        for engine in runnable:
            # An engine whose page shows something the others' do not has
            # an expected file of its own (§BR13: WebKit reports a refused
            # WebSocket URL as an error the page threw, though it caught it).
            own = case / f"expected.{engine}.txt"
            for shape, page in pages.items():
                if shape == "optimized" and engine != OPTIMIZED_ENGINE:
                    continue
                # and a shape whose page shows something the other's does not
                # has one of its own: `geng make`'s index.html shows an error
                # its script threw while loading, a bare script page does not
                # (§BR19); the optimized page is a `geng make` page too
                shaped = case / f"expected.{'page' if shape == 'optimized' else shape}.txt"
                expected = (own if own.exists() else shaped if shaped.exists() else case / "expected.txt").read_text()
                shown, why = load(engine, page, actions, server, before)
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
