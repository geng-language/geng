#!/usr/bin/env python3
"""`geng package docs`, held to the standard library and to its corpus.
`docs/geng-doc.md` §DC11.

    ./harness/docs.py                  # the standard packages and corpus/docs/
    ./harness/docs.py -f instance -v   # the fixtures whose name has "instance", with diffs
    ./harness/docs.py --show CASE      # print a fixture's output as it is now

Three things.

**Every standard package generates its documentation** (Dgmk45, §DC2). The
sixteen packages of `releasing.md` §RL3.1 are each copied out of the tree, their
dependencies given as `[sources]` paths to the tree's checkouts, and `geng package docs`
run on them. A package that cannot, because a name is not in its `@docs` lines,
a written instance has no doc comment, or the compiler fails, fails the gate, so
a gap is found by the change that makes it.

**`core`'s documentation says what only `core` can show.** Only `core` declares
operators, and most of its classes, so a few things are checked in its
`docs.json`: `(+)` is `Basics.Num`'s `add` under `Num a` (§DC3), `Basics` lists
its classes, `Dict`'s `Eq` is written and has words, `Time.Posix`'s `Ord` is
derived and carries its `Ordering:` line (Dgmk46), `Array.sort` has its
`Ord a` context (§DC4), and every module serves every target (Dgmk47); and in
`stream`'s, that `Stream.Log` serves `js` and `wasm` because of `Stream`.

**Fixtures** (Dgmk43, Dgmk46), each a first-party package (only one can declare
a class or an instance, D144):

    corpus/docs/accept/<case>/src/…      `geng package docs` must succeed
    corpus/docs/accept/<case>/expected.txt   and its classes, instances and
                                          contexts must read exactly this
    corpus/docs/reject/<case>/src/…      `geng package docs` must fail
    corpus/docs/reject/<case>/expected.txt   with exactly this report

A fixture's manifest is written here: `github.com/geng-language/docs-<case>`,
exposing every module under its `src/`, with `runtime = "any"` for its
`[platform]` unless the case has a `platform.txt`, whose lines replace it
(Dgmk48's fixtures declare a `target`, or fail to).
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CORPUS = REPO / "corpus" / "docs"
FORK = REPO / "vendor" / "gren-lang" / "compiler"
WORK = REPO / ".harness-work" / "docs"
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

sys.path.insert(0, str(HERE))
import run  # noqa: E402

# `releasing.md` §RL3.1's standard packages, by where their sources are.
STANDARD = {
    "core": REPO / "vendor/gren-lang/core",
    "node": REPO / "vendor/gren-lang/node",
    "browser": REPO / "packages/browser",
    "beam": REPO / "packages/beam",
    "os": REPO / "packages/os",
    "stream": REPO / "packages/stream",
    "url": REPO / "packages/url",
    "log": REPO / "packages/log",
    "crypto": REPO / "packages/crypto",
    "protobuf": REPO / "packages/protobuf",
    "test": REPO / "vendor/gren-lang/test",
    "test-tasks": REPO / "packages/test-tasks",
    "test-runner-node": REPO / "vendor/gren-lang/test-runner-node",
    "test-runner-beam": REPO / "packages/test-runner-beam",
    "test-runner-os": REPO / "packages/test-runner-os",
    "test-tasks-node": REPO / "packages/test-tasks-node",
}

GENG_RANGE = "0.6.0 <= v < 0.7.0"


def env() -> dict[str, str]:
    return run.TARGETS["geng-hs"].env()


def packages_by_name() -> dict[str, Path]:
    """Every package checkout in the tree, by its manifest's name."""
    found = {}
    manifests = (
        list(REPO.glob("packages/*/geng.toml"))
        + list(REPO.glob("vendor/gren-lang/*/geng.toml"))
        + list(REPO.glob("vendor/gilramir/*/geng.toml"))
    )
    for manifest in manifests:
        t = tomllib.loads(manifest.read_text())
        if "package" in t:
            found[t["package"]["name"]] = manifest.parent
    return found


def dependencies(path: Path, known: dict[str, Path], seen: set[str]) -> set[str]:
    t = tomllib.loads((path / "geng.toml").read_text())
    for name in t.get("dependencies", {}):
        if name in known and name not in seen:
            seen.add(name)
            dependencies(known[name], known, seen)
    return seen


def docs(work: Path) -> tuple[int, str, dict | None]:
    """`geng package docs` in `work`: its exit status, its output, and the JSON."""
    out = work / "docs.json"
    out.unlink(missing_ok=True)
    p = subprocess.run(
        ["node", str(FORK / "app"), "package", "docs", f"--output={out}"],
        cwd=work,
        env=env(),
        capture_output=True,
        text=True,
        timeout=1800,
    )
    text = ANSI.sub("", p.stdout + p.stderr)
    return p.returncode, text, json.loads(out.read_text()) if p.returncode == 0 and out.exists() else None


def standard(name: str, path: Path, known: dict[str, Path]) -> tuple[list[str], dict | None]:
    work = WORK / "standard" / name
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(path / "src", work / "src")
    text = (path / "geng.toml").read_text()
    deps = sorted(dependencies(path, known, set()))
    if deps and "[sources]" not in text:
        text += "\n[sources]\n" + "".join(f"{json.dumps(d)} = {{ path = {json.dumps(str(known[d]))} }}\n" for d in deps)
    (work / "geng.toml").write_text(text)
    status, output, found = docs(work)
    if status != 0:
        return [f"geng package docs failed:\n{output[-3000:]}"], None
    return [], found


def core_checks(found: dict) -> list[str]:
    """What only `core` can show (§DC3, §DC4, Dgmk43, Dgmk46)."""
    problems = []
    basics = found["Basics"]
    plus = next((b for b in basics["binops"] if b["name"] == "+"), None)
    if plus is None or plus.get("method") != {"class": "Basics.Num", "name": "add"}:
        problems.append(f"Basics.(+) is not Basics.Num's add: {plus}")
    elif plus.get("context") != [{"class": "Basics.Num", "var": "a"}]:
        problems.append(f"Basics.(+) has not Num a for its context: {plus.get('context')}")
    classes = {c["name"] for c in basics.get("classes", [])}
    if not {"Num", "Eq", "Ord"} <= classes:
        problems.append(f"Basics lists the classes {sorted(classes)}")
    dict_eq = [i for i in found["Dict"].get("instances", []) if i["class"] == "Basics.Eq"]
    if not dict_eq or dict_eq[0]["origin"] != "written" or not dict_eq[0].get("comment", "").strip():
        problems.append(f"Dict's Eq is not written with words: {dict_eq}")
    posix = [i for i in found["Time"].get("instances", []) if i["class"] == "Basics.Ord" and i["type"] == "Time.Posix"]
    if not posix or posix[0]["origin"] != "derive" or not posix[0].get("comment", "").startswith("Ordering:"):
        problems.append(f"Time.Posix's Ord is not derived with its Ordering line: {posix}")
    sort = next((v for v in found["Array"]["values"] if v["name"] == "sort"), None)
    if sort is None or sort.get("context") != [{"class": "Basics.Ord", "var": "a"}]:
        problems.append(f"Array.sort has not Ord a for its context: {sort and sort.get('context')}")
    # every module of core builds for every target (Dgmk47)
    narrow = sorted(name for name, m in found.items() if m.get("targets") != EVERY_TARGET)
    if narrow:
        problems.append(f"core's modules that do not serve every target: {narrow}")
    return problems


EVERY_TARGET = ["beam", "js", "native", "wasm"]


def stream_checks(found: dict) -> list[str]:
    """A module limited by another, as only a package of two can show (Dgmk47)."""
    log = found.get("Stream.Log", {})
    want = {"targets": ["js", "wasm"], "limitedBy": [{"package": "github.com/geng-language/stream", "module": "Stream"}]}
    got = {"targets": log.get("targets"), "limitedBy": log.get("limitedBy")}
    return [] if got == want else [f"Stream.Log's targets are {got}, not {want}"]


def project(found: dict) -> str:
    """A fixture's targets, classes, instances, contexts and operators, one per line."""
    lines = []

    def ctx(context: list) -> str:
        return "".join(f"{c['class']} {c['var']} => " for c in context)

    def words(comment: str | None) -> str:
        return "" if comment is None else " -- " + " ".join(comment.split())

    for name, module in sorted(found.items()):
        if "targets" in module:
            limited = "".join(f" limited by {m['module']}" for m in module.get("limitedBy", []))
            lines.append(f"module {name} targets {', '.join(module['targets'])}{limited}")
        for c in module.get("classes", []):
            lines.append(f"class {name}.{c['name']} {c['param']}{words(c['comment'])}")
            for m in c["methods"]:
                lines.append(f"  {m['name']} : {m['type']}")
        for i in module.get("instances", []):
            lines.append(f"instance {i['origin']} {ctx(i.get('context', []))}{i['class']} ({i['type']}){words(i.get('comment'))}")
        for v in module["values"]:
            if v.get("context"):
                lines.append(f"value {name}.{v['name']} : {ctx(v['context'])}{v['type']}")
        for b in module["binops"]:
            method = f" = {b['method']['class']}.{b['method']['name']}" if b.get("method") else ""
            lines.append(f"binop {name}.({b['name']}) : {ctx(b.get('context', []))}{b['type']}{method}")
    return "".join(line + "\n" for line in lines)


def fixture(case: Path) -> tuple[bool, str]:
    """Whether `geng package docs` did what the case's kind asks, and its output."""
    work = WORK / "fixtures" / case.parent.name / case.name
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(case / "src", work / "src")
    modules = sorted(str(p.relative_to(case / "src").with_suffix("")).replace("/", ".") for p in (case / "src").rglob("*.geng"))
    (work / "geng.toml").write_text(
        "[package]\n"
        f'name = "github.com/geng-language/docs-{case.name}"\n'
        'version = "1.0.0"\n'
        'summary = "A geng docs fixture"\n'
        'license = "BSD-3-Clause"\n'
        f'geng = "{GENG_RANGE}"\n\n'
        "[platform]\n"
        + ((case / "platform.txt").read_text() if (case / "platform.txt").exists() else 'runtime = "any"\n')
        + "\n"

        "[modules]\n"
        f"exposed = {json.dumps(modules)}\n"
    )
    status, output, found = docs(work)
    if case.parent.name == "accept":
        if status != 0:
            return False, output
        return True, project(found)
    return status != 0, output.replace(str(work), "<case>")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("-f", "--filter", default="")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--show", metavar="CASE", help="print a fixture's output as it is now")
    p.add_argument("--no-standard", action="store_true", help="the fixtures only")
    a = p.parse_args()

    if a.show:
        case = next(CORPUS.glob(f"*/{a.show}"), None)
        if case is None:
            sys.exit(f"no fixture {a.show}")
        _, output = fixture(case)
        sys.stdout.write(output)
        return

    failed = 0
    passed = 0
    if not a.no_standard and not a.filter:
        known = packages_by_name()
        for name, path in STANDARD.items():
            problems, found = standard(name, path, known)
            if name == "core" and found is not None:
                problems += core_checks(found)
            if name == "stream" and found is not None:
                problems += stream_checks(found)
            if problems:
                failed += 1
                print(f"FAIL standard/{name}")
                for problem in problems:
                    print("  " + problem.replace("\n", "\n  "))
            else:
                passed += 1
                print(f"ok   standard/{name}")

    for case in sorted(CORPUS.glob("*/*")):
        if a.filter not in case.name:
            continue
        ok, output = fixture(case)
        want = (case / "expected.txt").read_text()
        name = f"{case.parent.name}/{case.name}"
        if ok and output == want:
            passed += 1
            print(f"ok   {name}")
        else:
            failed += 1
            why = "" if ok else (" (geng package docs succeeded)" if case.parent.name == "reject" else " (geng package docs failed)")
            print(f"FAIL {name}{why}")
            if a.verbose:
                sys.stdout.write("".join(difflib.unified_diff(want.splitlines(True), output.splitlines(True), "expected.txt", "this build")))

    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
