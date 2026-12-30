#!/usr/bin/env python3
"""What the compiler writes for other programs to read, parsed as they parse
it. `docs/m4-test-gaps.md` §TG3 P12, §TG6.3.

    ./harness/outputs.py              # every check
    ./harness/outputs.py -f pattern   # only cases whose name contains "pattern"
    ./harness/outputs.py -v           # say what each failing check read

0.1.0 wrote a source map whose `sourcesContent` had each character past ASCII
encoded twice, `café` as `cafÃ©`, and a JSON report that a control character in
the source made invalid. No gate read either back: `run` runs the program and
compares what it prints, `coverage.py` reads a map's positions only, and no
case was built with `--report=json` and parsed. So this gate reads them the
way a debugger, an editor or a build tool would:

1. **Every accept case's source map.** Each case is built with `--sourcemaps`,
   on `geng-hs`. The map is the `data:` URL at the end of the JavaScript. It
   must be base64 of UTF-8 and parse as strict JSON: no control character
   raw in a string, and no lone surrogate. It must be version 3, with one
   `sourcesContent` for each of `sources`. Every source that is a file of
   the case, or of the standard library beside the compiler, must be that
   file's text exactly. Every mapping must be a well-formed VLQ segment
   whose source and line are inside that source.
2. **Every reject case's JSON report.** Each case is built with
   `--report=json`. Standard error must parse as strict JSON, and say
   `"type": "compile-errors"` or `"type": "error"`.

`accept/source-text-past-ascii` is the case whose text is the odd input:
names, strings and comments past ASCII, a tab and control characters in a
comment. So both checks meet them, and `run` holds the program on every
target.
"""

from __future__ import annotations

import argparse
import base64
import concurrent.futures
import importlib.util
import json
import os
import queue
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORK = REPO / ".harness-work" / "outputs"

MAP_URL = re.compile(rb"//# sourceMappingURL=data:application/json(?:;charset=utf-8)?;base64,([A-Za-z0-9+/=]+)\s*$")
B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
B64_VALUE = {c: i for i, c in enumerate(B64)}


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def strict_json(data: bytes, what: str) -> tuple[object | None, str | None]:
    """`data` parsed as a strict reader parses it: UTF-8, no control
    character raw in a string (Python's `json` refuses one unless told not
    to), and no lone surrogate, which a UTF-8 writer could not write."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as e:
        return None, f"{what} is not UTF-8: {e}"
    try:
        value = json.loads(text)
    except json.JSONDecodeError as e:
        return None, f"{what} is not JSON: {e}"
    try:
        json.dumps(value, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError as e:
        return None, f"{what} holds a lone surrogate: {e}"
    return value, None


def vlq_segments(mappings: str) -> list[list[list[int]]] | str:
    """The mappings as lines of segments of absolute values, or why not."""
    lines: list[list[list[int]]] = []
    state = [0, 0, 0, 0, 0]
    for line in mappings.split(";"):
        state[0] = 0
        segments = []
        for segment in line.split(",") if line else []:
            values: list[int] = []
            shift = value = 0
            for c in segment:
                if c not in B64_VALUE:
                    return f"a mapping has {c!r}, which is not base64"
                digit = B64_VALUE[c]
                value += (digit & 31) << shift
                if digit & 32:
                    shift += 5
                else:
                    values.append(-(value >> 1) if value & 1 else value >> 1)
                    shift = value = 0
            if shift:
                return f"the segment {segment!r} ends inside a number"
            if len(values) not in (1, 4, 5):
                return f"the segment {segment!r} has {len(values)} fields"
            for i, v in enumerate(values):
                state[i] += v
            segments.append(state[: len(values)])
        lines.append(segments)
    return lines


def source_file(project_dir: Path, source: str) -> Path | None:
    """The file a map's source is, when the gate can read it. The map names a
    source by its module (`Array`, `Harness.Runner`), or by its package and
    module (`core/Dict`) when two packages of the program have a module of
    that name. So it is the case's own module of that name, or else the one
    standard package's under `std/` that has it; a name two standard packages
    have, with no package, is not read."""
    package, _, module = source.rpartition("/")
    relative = Path(*module.split(".")).with_suffix(".geng")
    std = REPO / "std" / package.rpartition("/")[2] / "src" / relative if package else None
    if std is not None and std.is_file():
        return std
    own = project_dir / "src" / relative
    if own.is_file():
        return own
    if package:
        return None
    found = [p for p in (REPO / "std").glob(f"*/src/{relative}") if p.is_file()]
    return found[0] if len(found) == 1 else None


def check_map(project_dir: Path, js: bytes) -> list[str]:
    found = MAP_URL.search(js)
    if found is None:
        return ["the JavaScript has no inline source map at its end"]
    try:
        raw = base64.b64decode(found.group(1), validate=True)
    except ValueError as e:
        return [f"the map is not base64: {e}"]
    value, problem = strict_json(raw, "the map")
    if problem:
        return [problem]
    if not isinstance(value, dict):
        return ["the map is not a JSON object"]
    problems = []
    if value.get("version") != 3:
        problems.append(f"the map's version is {value.get('version')!r}, not 3")
    sources, contents = value.get("sources"), value.get("sourcesContent")
    if not isinstance(sources, list) or not isinstance(contents, list) or len(sources) != len(contents):
        return problems + ["the map's sources and sourcesContent are not two lists of one length"]
    read = 0
    for source, content in zip(sources, contents):
        path = source_file(project_dir, source)
        if path is None:
            continue
        read += 1
        text = path.read_bytes().decode("utf-8", "replace")
        if content != text:
            at = next((i for i, (a, b) in enumerate(zip(content or "", text)) if a != b), min(len(content or ""), len(text)))
            problems.append(f"sourcesContent for {source} is not the file's text, from character {at}: {(content or '')[at:at + 20]!r} where the file has {text[at:at + 20]!r}")
    if read == 0:
        problems.append("no source of the map is a file of the case or the standard library")
    segments = vlq_segments(value.get("mappings", ""))
    if isinstance(segments, str):
        return problems + [segments]
    lines = [(c or "").count("\n") + 1 for c in contents]
    for n, line in enumerate(segments, 1):
        for seg in line:
            if len(seg) >= 4:
                source, original = seg[1], seg[2]
                if not 0 <= source < len(sources):
                    problems.append(f"line {n} of the JavaScript maps to source {source}, of {len(sources)}")
                elif not 0 <= original < lines[source]:
                    problems.append(f"line {n} of the JavaScript maps to line {original + 1} of {sources[source]}, which has {lines[source]}")
                if problems[-1:] and len(problems) > 5:
                    return problems
    return problems


def check_accept(project, case) -> list[str]:
    project.stage_case(case)
    proc = subprocess.run(
        project.target.compile_cmd(case.entry_module, "app") + ["--sourcemaps"],
        cwd=project.dir,
        env=project.env,
        capture_output=True,
        timeout=600,
    )
    if proc.returncode != 0:
        return [f"did not compile with --sourcemaps: {(proc.stderr + proc.stdout).decode('utf-8', 'replace')[-400:]}"]
    return check_map(project.dir, (project.dir / "app").read_bytes())


def check_reject(project, case) -> list[str]:
    project.stage_case(case)
    proc = subprocess.run(
        project.target.compile_cmd(case.root_module, None) + ["--report=json"],
        cwd=project.dir,
        env={**project.env, **case.meta.get("build-env", {})},
        capture_output=True,
        timeout=600,
    )
    if proc.returncode == 0:
        return []  # run's reject cases hold that it is refused
    value, problem = strict_json(proc.stderr, "the report")
    if problem:
        return [problem]
    if not isinstance(value, dict) or value.get("type") not in ("compile-errors", "error"):
        return [f"the report's type is {value.get('type') if isinstance(value, dict) else type(value).__name__!r}"]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("-f", "--filter", action="append", default=[], help="only cases whose name contains this; given more than once, any of them")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("-j", "--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    args = parser.parse_args()

    cache = load("cache")
    cache.WORK = WORK
    harness = cache.load_run()
    target = harness.TARGETS["geng-hs"]
    problem = target.available()
    if problem:
        print(f"geng-hs is not available: {problem}")
        return 1

    todo = [(case, check_accept if case.kind == "accept" else check_reject)
            for case in harness.load_cases(["accept", "reject"])
            if (not args.filter or any(f in case.name for f in args.filter)) and all(f in target.features for f in case.requires)]  # fmt: skip
    workers = max(1, min(args.jobs, len(todo) or 1))
    projects: queue.Queue = queue.Queue()
    for k in range(workers):
        projects.put(cache.Project(harness, f"w{k}"))

    def check(item) -> list[str]:
        case, how = item
        project = projects.get()
        try:
            return how(project, case)
        except subprocess.TimeoutExpired:
            return ["the compiler timed out"]
        finally:
            projects.put(project)

    failed = {"accept": 0, "reject": 0}
    counted = {"accept": 0, "reject": 0}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for (case, _), problems in zip(todo, pool.map(check, todo)):
            counted[case.kind] += 1
            if problems:
                failed[case.kind] += 1
                print(f"[ FAIL ] {case.name}")
                for p in problems if args.verbose else problems[:3]:
                    print(f"           {p}")
            else:
                print(f"[  ok  ] {case.name}")
    print(
        f"\nsource maps: {counted['accept'] - failed['accept']} of {counted['accept']} accept cases;"
        f" JSON reports: {counted['reject'] - failed['reject']} of {counted['reject']} reject cases"
    )
    return 1 if failed["accept"] or failed["reject"] else 0


if __name__ == "__main__":
    sys.exit(main())
