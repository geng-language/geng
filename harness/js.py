#!/usr/bin/env python3
"""The JavaScript a build writes, held to recordings of a few programs that
have every shape of it between them (`docs/m4-self-host.md` §SH91), and to the
Haskell backend's over the corpus while the tree has it (§SH13 to §SH17,
Dnene188, Dnene190).

    ./harness/js.py [-j N] [-f NAME] [--record] [--recorded-only]

**The recordings** are `harness/js/<case>/`: for each program of `NODE`, an
accept case, the `.js` file `geng make` writes (`plain.js`), the same under
`--optimize` (`optimized.js`), and the source map's names, sources and
mappings (`map.json`); a simulation for `SIMULATED`; and for `BROWSER`, a
`corpus/browser` case, the page and the script. What the programs do is every
other gate's to hold; this holds how they are written, so that a change to
the backend shows as text a person can read. After one that is meant,
`--record` writes them again.

The map is recorded as it is, which is not where it should point: see the
source maps' item in `docs/open-items.md`.

**The Haskell's.** `bench/js/run.py` stages every accept case and every
`corpus/browser` case, emits each variant from its stage with the binary, and
has the backend in Geng write the same request; each file has to be the
binary's byte for byte, in dev and under `--optimize`.
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import difflib
import json
import os
import queue
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import browser  # noqa: E402
import run  # noqa: E402

REPO = HERE.parent
RECORDED = HERE / "js"
WORK = REPO / ".harness-work" / "js"
# `prim-coverage` calls every primitive; the others are a shape each.
NODE = [
    "prim-coverage", "pattern-shapes", "closure-in-tail-loop", "mutual-tail-deep", "identifier-letters-past-the-engine",
    "identifier-keyword-prefix", "ffi-task-shapes", "ffi-extern-body", "derive-ord", "update-in-place",
    "string-literal-codepoints", "one-constructor-untagged", "main-exit-status",
]  # fmt: skip
SIMULATED = ["task-race"]
BROWSER = ["events-click"]


def the_map(text: str) -> str:
    """The source map at the end of `text`, without the sources' own text."""
    found = json.loads(base64.b64decode(text.split("base64,")[-1].split()[0]))
    found.pop("sourcesContent", None)
    found["mappings"] = found["mappings"].split(";")
    return json.dumps(found, indent=0, ensure_ascii=False) + "\n"


def built(build, out: Path, flags: list[str]) -> str:
    out.unlink(missing_ok=True)
    done = build(str(out), flags)
    if done.returncode != 0:
        return f"did not build:\n{done.stdout}{done.stderr}"
    return out.read_text()


def node_case(name: str, slots: queue.Queue) -> dict[str, str]:
    target = run.TARGETS["geng-hs"]
    case = next(c for c in run.load_cases(["accept"]) if c.name == name)
    out = WORK / "out" / name
    out.mkdir(parents=True)
    ws = slots.get()
    try:
        ws.stage(case)
        build = lambda output, flags: ws.sh(target.compile_cmd(case.entry_module, output) + flags, 600, case.meta.get("build-env") or {})
        if name in SIMULATED:
            return {"simulated.js": built(build, out / "out.js", ["--simulate"])}
        return {
            "plain.js": built(build, out / "out.js", []),
            "optimized.js": built(build, out / "out.js", ["--optimize"]),
            "map.json": the_map(built(build, out / "app", ["--sourcemaps"])),
        }
    finally:
        slots.put(ws)


def browser_case(name: str) -> dict[str, str]:
    project = WORK / "browser" / name
    shutil.copytree(REPO / "corpus" / "browser" / name / "src", project / "src")
    (project / "geng.toml").write_text(browser.MANIFEST)
    env = {**browser.env(), "GENG_HOME": os.environ["GENG_HOME"]}
    build = lambda output, flags: subprocess.run(
        [str(REPO / "compiler" / "app"), "make", "Main", f"--output={output}", *flags], cwd=project, env=env, capture_output=True, text=True, timeout=600
    )
    return {"page.html": built(build, project / "page.html", []), "script.js": built(build, project / "script.js", [])}


def recordings(jobs: int, only: str, record: bool) -> int:
    shutil.rmtree(WORK, ignore_errors=True)
    kept = os.environ.get("GENG_HOME")
    os.environ["GENG_HOME"] = str(run.geng_home(WORK / "home"))
    works = [(n, "node") for n in NODE + SIMULATED if only in n] + [(n, "browser") for n in BROWSER if only in n]
    slots: queue.Queue = queue.Queue()
    for i in range(jobs):
        slots.put(run.Workspace(run.TARGETS["geng-hs"], i, root=WORK / "corpus"))
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        for (name, kind), got in zip(works, pool.map(lambda w: browser_case(w[0]) if w[1] == "browser" else node_case(w[0], slots), works)):
            where = RECORDED / name
            if record:
                where.mkdir(parents=True, exist_ok=True)
            for file, text in got.items():
                if record:
                    (where / file).write_text(text)
                    continue
                want = (where / file).read_text() if (where / file).exists() else ""
                if want != text:
                    failed += 1
                    diff = list(difflib.unified_diff(want.splitlines(True), text.splitlines(True), "recorded", "this build", n=1))
                    print(f"FAIL {name}/{file}: {sum(d[0] in '+-' for d in diff[2:])} lines differ")
                    sys.stdout.writelines(d[:300] if d.endswith("\n") and len(d) < 300 else d[:300] + "\n" for d in diff[:30])
    if kept is None:
        del os.environ["GENG_HOME"]
    else:
        os.environ["GENG_HOME"] = kept
    print(f"{len(works)} programs' JavaScript: " + ("recorded" if record else f"{failed} files not as recorded"), flush=True)
    return failed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-j", "--jobs", type=int, default=4)
    parser.add_argument("-f", "--filter", default="")
    parser.add_argument("--record", action="store_true", help="write the recordings from this build")
    parser.add_argument("--recorded-only", action="store_true", help="leave the Haskell's out")
    args = parser.parse_args()
    failed = recordings(args.jobs, args.filter, args.record) != 0
    if args.record or args.recorded_only or args.filter:
        return 1 if failed else 0
    for mode in ([], ["--optimize"]):
        cmd = [sys.executable, str(REPO / "bench" / "js" / "run.py"), "--jobs", str(args.jobs), *mode]
        print(f"=== {' '.join(['bench/js/run.py', *mode])}", flush=True)
        done = subprocess.run(cmd)
        failed |= done.returncode != 0
    print("js: as recorded, and the backend in Geng writes the binary's JavaScript" if not failed else "js: FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
