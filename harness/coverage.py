#!/usr/bin/env python3
"""What the corpus and the packages' suites run of each package, and what they never do.

    ./harness/coverage.py                  # every accept case and every suite
    ./harness/coverage.py -f bytes         # accept cases whose id contains "bytes"
    ./harness/coverage.py --no-suites -j 8
    ./harness/coverage.py --report         # rewrite the report from the last run

This is a survey, not a gate (`m1b-test.md` §TS9). The differential harness
compares what a program prints, so it checks exactly the code the corpus runs
and nothing else: a function in `core` that no case calls is checked on no
backend at all, and M2's backend will be held to the same corpus. Coverage says
which functions those are.

Each program is built by the fork with `--sourcemaps`, run under
`NODE_V8_COVERAGE`, and joined by `gren-coverage-node` (`vendor/gilramir`,
ported to Geng on its `geng` branch) against an index of every measured
package's sources, which the tool reads with `compiler`'s parser. The
joins are merged region by region: a function is **hit** if any program ran
it, **never** if some program linked it and none ran it, **eliminated** if every
program that linked the module dropped it as dead code, and **absent** if no
program linked the module at all. The last two are the corpus not reaching a
function, as much as never is; the difference is only whether the linker saw it.

The accept cases run on `geng-hs`, the default pipeline, and on
`geng-hs-bodies`, which compiles each extern's Geng body, the code a backend
with no host implementation runs, in shells of their own under
`.harness-work/coverage/`. A case whose `requires` the target lacks
is skipped, as `run.py` skips it. The suites are `harness/suites.py`'s, except
toml-test's, which runs a node process per file. `core-wire`, which no corpus
case imports, is measured by `wire.py`'s codec program over the files the last
`wire.py` run left. What a run leaves behind:

- `harness/coverage/REPORT.txt`, the committed summary: per package, the four
  counts for functions and for branches, and per module the functions no
  program ran. It records states, never counts, so a run that exercises the
  same code writes the same bytes.
- `.harness-work/coverage/merged.json`, the merged `coverage.json`, which
  `gren-coverage-node render text` reads as it reads its own, for the branch
  detail: `node .harness-work/coverage/tool/app render text
  .harness-work/coverage/merged.json --module Array` from the repository root.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pinned

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORK = REPO / ".harness-work" / "coverage"
TOOL_SRC = REPO / "tools" / "coverage"
TOOL = WORK / "tool" / "app"
ENGINE = TOOL_SRC / "gren-coverage.js"
REPORT = HERE / "coverage" / "REPORT.txt"
MERGED = WORK / "merged.json"

# The packages measured, by the directory whose `geng.toml` names their sources.
PACKAGES = {
    "core": "std/core",
    "node": "std/node",
    "url": "std/url",
    "web-streams": "std/web-streams",
    "crypto": "std/crypto",
    "log": "std/log",
    "protobuf": "std/protobuf",
    "core-wire": "internal/core-wire",
    "compiler": "std/compiler",
    "compiler-node": "std/compiler-node",
}

# The corpus runs on both: `geng-hs` is what JavaScript runs, and
# `geng-hs-bodies` compiles each extern's Geng body instead of its JavaScript,
# which is what a backend with no host implementation runs, M2's among them.
# `String.Ryu`'s digit loop is the example: D328 took it off JavaScript's path,
# so only the second target reaches it.
CORPUS_TARGETS = ("geng-hs", "geng-hs-bodies")

# Best first: what a merged region is, given what each program said.
RANK = {"hit": 0, "never-called": 1, "eliminated": 2, "absent": 3}


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def node() -> str:
    return str(REPO / ".devbox" / "nix" / "profile" / "default" / "bin" / "node")


class Program:
    """One built program: where it is, how to run it, and where its counts go."""

    def __init__(self, name: str, app: Path, cwd: Path, cmd: list[str], env: dict[str, str]) -> None:
        self.name = name
        self.app = app
        self.cwd = cwd
        self.cmd = cmd
        self.env = env
        self.cov = WORK / "v8" / name
        self.out = WORK / "joined" / f"{name}.json"


def safe(name: str) -> str:
    return name.replace("/", "-")


def build_tool() -> None:
    suites = load("suites")
    TOOL.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [str(suites.FORK / "app"), "make", "Main", f"--output={TOOL}"],
        cwd=TOOL_SRC,
        env=suites.env(),
        capture_output=True,
        text=True,
        timeout=900,
    )
    if proc.returncode != 0:
        sys.exit("gren-coverage-node does not build:\n" + proc.stdout + proc.stderr)


def index() -> list[dict]:
    """Every measured package's functions and branches, with repository-relative files."""
    modules = []
    for package, directory in PACKAGES.items():
        proc = subprocess.run(
            [node(), str(TOOL), "index"], cwd=REPO / directory, capture_output=True, text=True, timeout=600
        )
        if proc.returncode != 0 or proc.stderr.strip():
            sys.exit(f"indexing {package} failed:\n{proc.stderr}")
        for module in json.loads(proc.stdout):
            file = Path(module["file"])
            module["file"] = str((file if file.is_absolute() else REPO / directory / file).relative_to(REPO))
            module["package"] = package
            modules.append(module)
    names = [m["module"] for m in modules]
    clashes = sorted({n for n in names if names.count(n) > 1})
    if clashes:
        sys.exit(f"two measured packages have a module of the same name: {', '.join(clashes)}")
    return modules


def corpus_programs(run, pattern: str | None, jobs: int, target_name: str) -> tuple[list[Program], list[str]]:
    """Build every accept case with source maps, a worker's shell at a time."""
    run.WORK = WORK / "corpus"
    target = run.TARGETS[target_name]
    if target.available() is not None:
        sys.exit(f"geng-hs is not available: {target.available()}")
    cases = [c for c in run.load_cases(["accept"]) if not pattern or pattern in c.id]
    runnable = [c for c in cases if not [f for f in c.requires if f not in target.features]]
    skipped = [f"{target_name} {c.id}: requires {', '.join(f for f in c.requires if f not in target.features)}" for c in cases if c not in runnable]

    import queue

    shells: queue.Queue = queue.Queue()
    for i in range(max(1, jobs)):
        shells.put(run.Workspace(target, i))

    def build(case) -> Program | str:
        ws = shells.get()
        try:
            own = run.PackagesWorkspace(target, case) if case.packages or case.dependencies or case.application else ws
            own.stage(case)
            name = f"cov-{target_name}-" + safe(case.id)
            proc = own.sh(target.compile_cmd(case.entry_module, name) + ["--sourcemaps"], 900)
            if proc.returncode != 0:
                return f"{target_name} {case.id}: does not build"
            app = WORK / "apps" / name
            app.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(own.dir / name), app)
            program = Program(f"{target_name}/{case.id}", app, own.dir, [node(), str(app)], dict(target.env()))
            # Now, while the shell is still this case's: a case may read what
            # its project holds, and the next case restages it.
            failure = measure(program)
            return failure if failure else program
        finally:
            shells.put(ws)

    # One at a time per shell: a shell is one project directory.
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        results = list(ex.map(build, runnable))
    programs = [r for r in results if isinstance(r, Program)]
    failed = [r for r in results if isinstance(r, str)]
    return programs, skipped + failed


def suite_programs() -> tuple[list[Program], list[str]]:
    suites = load("suites")
    programs, notes = [], []
    for suite in suites.SUITES:
        if suite.kind == "toml-test":
            notes.append(f"suite {suite.name}: not measured, since it runs a node process per file")
            continue
        if suite.kind == "compile":  # built and not run
            continue
        try:
            for name in suite.pinned:
                pinned.fetch(name)
        except pinned.Unfetched as e:
            notes.append(f"suite {suite.name}: {e}")
            continue
        project = REPO / suite.project
        for where, module, output in suite.prebuild:
            subprocess.run(
                [str(suites.FORK / "app"), "make", module, f"--output={output}"],
                cwd=REPO / where,
                env=suites.env(),
                capture_output=True,
                timeout=900,
            )
        for r in suite.runs:
            name = "cov-suite-" + safe(f"{suite.name}-{r.module}")
            app = project / r.output if r.output else WORK / "apps" / name
            app.parent.mkdir(parents=True, exist_ok=True)
            proc = subprocess.run(
                [str(suites.FORK / "app"), "make", r.module, f"--output={app}", "--sourcemaps"],
                cwd=project,
                env=suites.env(),
                capture_output=True,
                text=True,
                timeout=900,
            )
            if proc.returncode != 0:
                notes.append(f"suite {suite.name} {r.module}: does not build")
                continue
            if suite.kind == "node-test":
                app.chmod(0o755)
                shutil.rmtree(project / ".lock", ignore_errors=True)
                cmd = [node(), "--test", r.script]
            else:
                cmd = [node(), str(app), *r.args]
            programs.append(Program(f"suite/{suite.name}/{r.module}", app, project, cmd, suites.env()))
    return programs, notes


def codec_program(run) -> tuple[list[Program], list[str]]:
    """`wire.py`'s sixth and seventh checks as programs: `core-wire`'s reader,
    the codec `geng generate protobuf` generates and the round trip through `Geng.Core`,
    over every `.corepb` the last `wire.py` run left, every corpus module and
    every malformed file. `core-wire` is M2's front door and nothing else runs
    it."""
    wire = load("wire")
    # One file per distinct content, as `wire.py` hands the codec: the dumps
    # repeat every dependency module once per worker and per case.
    import hashlib

    seen: dict[str, Path] = {}
    for f in sorted(p for p in wire.WORK.rglob("*.corepb") if p.is_file()):
        seen.setdefault(hashlib.sha256(f.read_bytes()).hexdigest(), f)
    files = sorted(seen.values())
    if not files:
        return [], [f"core-wire: no .corepb under {wire.WORK}; run harness/wire.py first"]
    target = run.TARGETS["geng-hs"]
    project = WORK / "codec"
    shutil.rmtree(project, ignore_errors=True)
    (project / "src").mkdir(parents=True)
    target.write_manifest(project, {"github.com/geng-language/core-wire": REPO / "internal" / "core-wire"})
    shutil.copyfile(wire.CODEC / "Main.geng", project / "src" / "Main.geng")
    app = WORK / "apps" / "cov-core-wire"
    proc = subprocess.run(
        target.compile_cmd("Main", str(app)) + ["--sourcemaps"], cwd=project, env=target.env(), capture_output=True, timeout=900
    )
    if proc.returncode != 0:
        return [], ["core-wire: the codec does not build"]
    return [
        Program("wire/codec", app, project, [node(), str(app), "check", *map(str, files)], dict(target.env())),
        # `check` reads and never writes, so the model and the writer D381 added
        # would read as dead without this second run (`wire.py` check 7).
        Program("wire/identity", app, project, [node(), str(app), "identity", *map(str, files)], dict(target.env())),
    ], []


def measure(program: Program) -> str | None:
    shutil.rmtree(program.cov, ignore_errors=True)
    program.cov.mkdir(parents=True)
    env = dict(program.env)
    env["NODE_V8_COVERAGE"] = str(program.cov)
    try:
        subprocess.run(program.cmd, cwd=program.cwd, env=env, capture_output=True, stdin=subprocess.DEVNULL, timeout=900)
    except subprocess.TimeoutExpired:
        return f"{program.name}: timed out"
    program.out.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [node(), str(ENGINE), "--app", str(program.app), "--cov", str(program.cov), "--index", str(WORK / "index.json"), "--out", str(program.out)],
        capture_output=True,
        text=True,
        timeout=900,
    )
    if proc.returncode != 0:
        return f"{program.name}: the join failed: {proc.stderr.strip().splitlines()[-1:]}"
    return None


def region_key(region: dict) -> tuple:
    return (region.get("kind"), region.get("name") or region.get("owner"), region.get("pattern"),
            region["start"]["row"], region["start"]["col"], region["end"]["row"], region["end"]["col"])


def merge(index_modules: list[dict], joined: list[Path]) -> dict:
    """One `coverage.json` for every program, a region's state the best any program gave it."""
    merged: dict[str, dict] = {}
    for m in index_modules:
        merged[m["module"]] = {
            "module": m["module"],
            "file": m["file"],
            "inSourceMap": False,
            "functions": {region_key(f): dict(f, state="absent", count=0, mapped=0) for f in m.get("functions", [])},
            "branches": {region_key(b): dict(b, state="absent", count=0, mapped=0) for b in m.get("branches", [])},
            "lines": {},
        }
    for path in joined:
        data = json.loads(path.read_text())
        for m in data["modules"]:
            into = merged.get(m["module"])
            if into is None or not m.get("inSourceMap"):
                continue
            into["inSourceMap"] = True
            for kind in ("functions", "branches"):
                for region in m[kind]:
                    have = into[kind].get(region_key(region))
                    if have is None:
                        continue
                    if RANK[region["state"]] < RANK[have["state"]]:
                        have["state"] = region["state"]
                    have["count"] += region.get("count") or 0
                    have["mapped"] = max(have["mapped"], region.get("mapped") or 0)
            for line in m.get("lines", []):
                into["lines"][line["line"]] = into["lines"].get(line["line"], 0) + line["count"]

    modules = []
    tally = {k: {s: 0 for s in ("hit", "never-called", "eliminated", "absent", "total")} for k in ("functions", "branches")}
    for name in sorted(merged):
        m = merged[name]
        out = {
            "module": name,
            "file": m["file"],
            "inSourceMap": m["inSourceMap"],
            "functions": list(m["functions"].values()),
            "branches": list(m["branches"].values()),
            "lines": [{"line": n, "count": c} for n, c in sorted(m["lines"].items())],
        }
        for kind in ("functions", "branches"):
            for region in out[kind]:
                if region["state"] in ("absent", "eliminated"):
                    region["count"] = None
                tally[kind][region["state"]] += 1
                tally[kind]["total"] += 1
        modules.append(out)
    return {"app": "corpus and suites", "summary": tally, "modules": modules}


def write_report(index_modules: list[dict], merged: dict, programs: int, notes: list[str]) -> None:
    package_of = {m["module"]: m["package"] for m in index_modules}
    lines = [
        "What the corpus's accept cases and the packages' own suites run of each package.",
        "Written by harness/coverage.py (m1b-test.md §TS9); a survey, not a gate.",
        "hit: some program ran it. never: linked, never run. elim: every program that",
        "linked the module dropped it. absent: no program linked the module.",
        "",
        f"{programs} programs measured.",
        "",
    ]
    header = f"{'package':16} {'functions':>9} {'hit':>6} {'never':>6} {'elim':>6} {'absent':>6}   {'branches':>8} {'hit':>6} {'never':>6} {'elim':>6} {'absent':>6}"
    lines.append(header)
    lines.append("-" * len(header))
    per_module = []
    for package in PACKAGES:
        mods = [m for m in merged["modules"] if package_of[m["module"]] == package]
        row = [package.ljust(16)]
        for kind in ("functions", "branches"):
            states = [r["state"] for m in mods for r in m[kind]]
            row.append(f"{len(states):>9}" if kind == "functions" else f"   {len(states):>8}")
            row += [f"{states.count(s):>6}" for s in ("hit", "never-called", "eliminated", "absent")]
        lines.append(" ".join(row))
        per_module += [(package, m) for m in mods]
    lines.append("")
    lines.append("Top-level definitions no program ran, by module (n: never, e: eliminated,")
    lines.append("a: absent). The counts above include `let`-bound functions; this list does not.")
    for package, m in per_module:
        tops = [f for f in m["functions"] if f.get("kind") == "toplevel"]
        missing = [f for f in tops if f["state"] != "hit"]
        if not missing:
            continue
        hit = len(tops) - len(missing)
        lines.append("")
        lines.append(f"{package} {m['module']}  {hit}/{len(tops)} run  {m['file']}")
        for f in sorted(missing, key=lambda f: f["start"]["row"]):
            mark = {"never-called": "n", "eliminated": "e", "absent": "a"}[f["state"]]
            lines.append(f"  {mark} {f['start']['row']:>5}  {f['name']}")
    if notes:
        lines.append("")
        lines.append("Not measured:")
        lines += [f"  {n}" for n in sorted(notes)]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-f", "--filter", help="only accept cases whose id contains this")
    ap.add_argument("-j", "--jobs", type=int, default=4, help="programs at once (default 4)")
    ap.add_argument("--no-corpus", action="store_true", help="leave out the accept cases")
    ap.add_argument("--no-suites", action="store_true", help="leave out the packages' suites")
    ap.add_argument("--report", action="store_true", help="rewrite the report from the last run, running nothing")
    args = ap.parse_args()

    start = time.monotonic()
    if args.report:
        state = json.loads((WORK / "run.json").read_text())
        index_modules = json.loads((WORK / "index.json").read_text())
        joined = [Path(p) for p in state["joined"]]
        merged = merge(index_modules, joined)
        MERGED.write_text(json.dumps(merged))
        write_report(index_modules, merged, len(joined), state["notes"])
        print(f"wrote {REPORT.relative_to(REPO)}")
        return 0

    WORK.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(WORK / "joined", ignore_errors=True)
    build_tool()
    index_modules = index()
    (WORK / "index.json").write_text(json.dumps(index_modules))
    print(f"indexed {len(index_modules)} modules of {len(PACKAGES)} packages")

    programs: list[Program] = []
    notes: list[str] = []
    if not args.no_corpus:
        for target_name in CORPUS_TARGETS:
            found, why = corpus_programs(load("run"), args.filter, args.jobs, target_name)
            programs += found
            notes += why
            print(f"built and ran {len(found)} accept cases on {target_name}")
    if not args.no_corpus:
        found, why = codec_program(load("run"))
        programs += found
        notes += why
    if not args.no_suites:
        found, why = suite_programs()
        programs += found
        notes += why
        print(f"built {len(found)} suite programs")

    suites_only = [p for p in programs if p.name.startswith(("suite/", "wire/"))]
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        failures = [f for f in ex.map(measure, suites_only) if f]
    notes += failures
    joined = [p.out for p in programs if p.out.exists()]
    (WORK / "run.json").write_text(json.dumps({"joined": [str(p) for p in joined], "notes": notes}))

    merged = merge(index_modules, joined)
    MERGED.write_text(json.dumps(merged))
    write_report(index_modules, merged, len(joined), notes)
    s = merged["summary"]
    print(
        f"functions: {s['functions']['hit']} hit of {s['functions']['total']}; "
        f"branches: {s['branches']['hit']} hit of {s['branches']['total']}"
    )
    for n in notes:
        print(f"  not measured: {n}")
    print(f"wrote {REPORT.relative_to(REPO)} in {time.monotonic() - start:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
