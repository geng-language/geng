#!/usr/bin/env python3
"""`geng generate docs`, held to the standard library and to its corpus.
`docs/geng-doc.md` §DC11.

    ./harness/docs.py                  # the standard packages and corpus/docs/
    ./harness/docs.py -f instance -v   # the fixtures whose name has "instance", with diffs
    ./harness/docs.py --show CASE      # print a fixture's output as it is now

Three things.

**Every standard package generates its documentation** (Dgmk45, §DC2). The
sixteen packages of `releasing.md` §RL3.1 are each copied out of the tree, their
dependencies given as `[sources]` paths to the tree's checkouts, and `geng generate docs`
run on them. A package that cannot, because a name is not in its `@docs` lines,
a written instance has no doc comment, or the compiler fails, fails the gate, so
a gap is found by the change that makes it.

**`core`'s documentation says what only `core` can show.** Only `core` declares
operators, and most of its classes, so a few things are checked in its
`docs.json`: `(+)` is `Basics.Num`'s `add` under `Num a` (§DC3), `Basics` lists
its classes, `Dict`'s `Eq` is written and has words, `Time.Posix`'s `Ord` is
derived and carries its `Ordering:` line (Dgmk46), `Array.sort` has its
`Ord a` context (§DC4), and every module serves every target (Dgmk47); and in
`web-streams`'s, that `WebStream.Log` serves `js` and `wasm` because of `WebStream`.

**Fixtures** (Dgmk43, Dgmk46), each a first-party package (only one can declare
a class or an instance, D144):

    corpus/docs/accept/<case>/src/…      `geng generate docs` must succeed
    corpus/docs/accept/<case>/expected.txt   and its classes, instances and
                                          contexts must read exactly this
    corpus/docs/accept/<case>/docs.json  and, where there is one, be this
    corpus/docs/reject/<case>/src/…      `geng generate docs` must fail
    corpus/docs/reject/<case>/expected.txt   with exactly this report

A fixture's manifest is written here: `github.com/geng-language/docs-<case>`,
exposing every module under its `src/`, with `runtime = "any"` for its
`[platform]` unless the case has a `platform.txt`, whose lines replace it
(Dgmk48's fixtures declare a `target`, or fail to).

**`geng doc` answers lookups** (§DC16). `corpus/doc/packages/` holds small
packages: classes and instances of every origin and a refined value
(`shapes`), a module limited by another (`clock`), one written without its
documentation (`rough`), two that expose the same module (`left`, `right`),
and one reached only through another (`outer` over `inner`). Each
`corpus/doc/cases/<case>/case.toml` names the packages an application depends
on (`deps`), or a package to stand in (`own`), or no project at all
(`outside`), and the arguments; `geng doc` runs there twice, and
`expected.md` and `expected.json` hold its exit status and its answer, as
markdown and as JSON; with `tty`, `expected.tty` holds it as a terminal shows
it, run under a pseudo-terminal, with the colours taken out and noted.
`drop_core` leaves `core` out of an index, so that the
case does not move with every comment in `core`.

**The reader shows what `docs.json` holds.** For every standard package, an
application of its runtime depends on it, and `geng doc --json` on each of
its modules must give the module `geng generate docs` wrote, its `targets`
and `limitedBy` included, and its ownership facts aside, which only
`geng generate docs` asks the checker for.

**`geng generate ast` writes the trees it wrote** (`generate-ast.md` §GA4,
Dnene164). Each `corpus/ast/<case>/` is run as `geng generate ast
--report=json src`, and its exit status, trees and reports must be
`expected.json`'s; `--record-ast` writes them. Every tree carries the format's
version, so a change to the format fails here until it is re-recorded and the
version decided. And `ast/standard` runs it over every standard package's
`src/`: every module must give a tree, of that version.
"""

from __future__ import annotations

import argparse
import os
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
FORK = REPO / "compiler"
WORK = REPO / ".harness-work" / "docs"
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

sys.path.insert(0, str(HERE))
import run  # noqa: E402

# `releasing.md` §RL3.1's standard packages, by where their sources are.
STANDARD = {
    "core": REPO / "std/core",
    "node": REPO / "std/node",
    "browser": REPO / "std/browser",
    "beam": REPO / "std/beam",
    "os": REPO / "std/os",
    "web-streams": REPO / "std/web-streams",
    "url": REPO / "std/url",
    "log": REPO / "std/log",
    "crypto": REPO / "std/crypto",
    "protobuf": REPO / "std/protobuf",
    "test": REPO / "std/test",
    "test-runner-node": REPO / "std/test-runner-node",
    "test-runner-beam": REPO / "std/test-runner-beam",
    "test-runner-os": REPO / "std/test-runner-os",
    "simulation": REPO / "std/simulation",
    "argparse": REPO / "std/argparse",
    "argparse-node": REPO / "std/argparse-node",
    "argparse-os": REPO / "std/argparse-os",
    "argparse-beam": REPO / "std/argparse-beam",
    "unicode": REPO / "std/unicode",
    "compression": REPO / "std/compression",
    "ansi": REPO / "std/ansi",
    "termui-screen": REPO / "std/termui-screen",
    "termui": REPO / "std/termui",
    "termui-node": REPO / "std/termui-node",
    "termui-os": REPO / "std/termui-os",
    "termui-beam": REPO / "std/termui-beam",
}

GENG_RANGE = "0.1.0 <= v"


def env() -> dict[str, str]:
    return run.TARGETS["geng-hs"].env()


def packages_by_name() -> dict[str, Path]:
    """Every package checkout in the tree, by its manifest's name."""
    found = {}
    manifests = (
        list(REPO.glob("std/*/geng.toml"))
        + list(REPO.glob("internal/*/geng.toml"))
        + list(REPO.glob("vendor/geng-language/*/geng.toml"))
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


def docs(work: Path, *args: str) -> tuple[int, str, dict | None]:
    """`geng generate docs` in `work`: its exit status, its output, and the JSON."""
    out = work / "docs.json"
    out.unlink(missing_ok=True)
    p = subprocess.run(
        [str(FORK / "app"), "generate", "docs", f"--output={out}", *args],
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
        return [f"geng generate docs failed:\n{output[-3000:]}"], None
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
    problems += geng_module_checks(found)
    problems += std_version_checks()
    return problems


def std_version_checks() -> list[str]:
    """Every standard package's manifest says the toolchain's version: they
    are released with it and are not chosen apart from it (Dnene156)."""
    want = toolchain_version()
    problems = []
    for manifest in sorted((REPO / "std").glob("*/geng.toml")):
        m = re.search(r'^version = "([^"]*)"', manifest.read_text(), re.M)
        if m is None:
            problems.append(f"std/{manifest.parent.name}/geng.toml has no version")
        elif m.group(1) != want:
            problems.append(f"std/{manifest.parent.name} is version {m.group(1)}, and the toolchain is {want}")
    return problems


def geng_module_checks(found: dict) -> list[str]:
    """`Geng` says the release that built a program, and Unicode's tables stay
    core's own (Dgmk96): `Geng.version` is the release's version as the
    compiler, its package.json and core's geng.toml each say it."""
    problems = []
    names = {v["name"] for v in found.get("Geng", {}).get("values", [])}
    if names != {"version", "unicodeVersion"}:
        problems.append(f"Geng exposes {sorted(names)}, not version and unicodeVersion")
    exposed = sorted(name for name in found if name == "Unicode" or name.startswith("Unicode."))
    if exposed:
        problems.append(f"core exposes {exposed}, which are its own")
    source = (REPO / "std/core/src/Geng.geng").read_text()
    said = re.search(r'^version =\n    "([^"]*)"', source, re.M)
    want = {
        "the compiler (Meta.geng)": toolchain_version(),
        "compiler/package.json": json.loads((REPO / "compiler/package.json").read_text())["version"],
        "std/core/geng.toml": re.search(r'^version = "([^"]*)"', (REPO / "std/core/geng.toml").read_text(), re.M).group(1),
    }
    if said is None:
        problems.append("Geng.version is not a string literal in std/core/src/Geng.geng")
    else:
        for where, version in want.items():
            if said.group(1) != version:
                problems.append(f"Geng.version is {said.group(1)}, and {where} says {version}")
    return problems


EVERY_TARGET = ["beam", "js", "native", "wasm"]


def stream_checks(found: dict) -> list[str]:
    """A module limited by another, as only a package of two can show (Dgmk47)."""
    log = found.get("WebStream.Log", {})
    want = {"targets": ["js", "wasm"], "limitedBy": [{"package": "web-streams", "module": "WebStream"}]}
    got = {"targets": log.get("targets"), "limitedBy": log.get("limitedBy")}
    return [] if got == want else [f"WebStream.Log's targets are {got}, not {want}"]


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
                lines.append(f"  {m['name']} : {ctx(m.get('context', []))}{m['type']}")
        for i in module.get("instances", []):
            lines.append(f"instance {i['origin']} {ctx(i.get('context', []))}{i['class']} ({i['type']}){words(i.get('comment'))}")
        for v in module["values"]:
            if v.get("context"):
                lines.append(f"value {name}.{v['name']} : {ctx(v['context'])}{v['type']}")
        for b in module["binops"]:
            method = f" = {b['method']['class']}.{b['method']['name']}" if b.get("method") else ""
            lines.append(f"binop {name}.({b['name']}) : {ctx(b.get('context', []))}{b['type']}{method}")
    return "".join(line + "\n" for line in lines)


def manifest(case: Path) -> str:
    """A fixture's `geng.toml`, which exposes every module it has."""
    modules = sorted(str(p.relative_to(case / "src").with_suffix("")).replace("/", ".") for p in (case / "src").rglob("*.geng"))
    return (
        "[package]\n"
        f'name = "github.com/geng-language/docs-{case.name}"\n'
        'version = "1.0.0"\n'
        'summary = "A geng docs fixture"\n'
        'license = "BSD-3-Clause"\n'
        f'geng = "{GENG_RANGE}"\n\n'
        "[platform]\n"
        + ((case / "platform.txt").read_text() if (case / "platform.txt").exists() else 'runtime = "any"\n')
        + "\n[modules]\n"
        f"exposed = {json.dumps(modules)}\n"
    )


def fixture(case: Path) -> tuple[bool, str]:
    """Whether `geng generate docs` did what the case's kind asks, and its output."""
    work = WORK / "fixtures" / case.parent.name / case.name
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(case / "src", work / "src")
    (work / "geng.toml").write_text(manifest(case))
    status, output, found = docs(work)
    if case.parent.name == "accept":
        if status != 0:
            return False, output
        recorded = case / "docs.json"
        if recorded.exists() and json.loads(recorded.read_text()) != found:
            return False, "docs.json is not the recorded one:\n" + json.dumps(found, indent=1, ensure_ascii=False)
        return True, project(found)
    # the same refusal as JSON, which a source line quoted in it must not break
    _, reported, _ = docs(work, "--report=json")
    try:
        json.loads(reported)
    except json.JSONDecodeError as problem:
        return False, f"--report=json is not JSON: {problem}\n{reported}"
    return status != 0, output.replace(str(work), "<case>")


DOC = REPO / "corpus" / "doc"


def doc(cwd: Path, args: list[str], command: str = "doc") -> tuple[int, str]:
    """`geng doc`, or `geng help`, in `cwd`, not on a terminal: its exit
    status and stdout."""
    e = env()
    e["NO_COLOR"] = "1"
    p = subprocess.run(
        [str(FORK / "app"), command, *args],
        cwd=cwd,
        env=e,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=900,
    )
    return p.returncode, ANSI.sub("", p.stdout) + ("" if p.returncode in (0, 1, 2) else p.stderr)


def doc_tty(cwd: Path, args: list[str], command: str = "doc") -> tuple[int, str, bool]:
    """`geng doc` on a terminal (a pseudo-terminal here): its exit status, its
    output with the colours taken out, and whether it had any."""
    import os
    import pty

    e = env()
    e.pop("NO_COLOR", None)
    e["TERM"] = "xterm"
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(cwd)
        os.execvpe(str(FORK / "app"), [str(FORK / "app"), command, *args], e)
    chunks = []
    while True:
        try:
            chunk = os.read(fd, 65536)
        except OSError:
            break
        if not chunk:
            break
        chunks.append(chunk)
    _, status = os.waitpid(pid, 0)
    raw = b"".join(chunks).decode("utf-8", "replace").replace("\r\n", "\n")
    return os.waitstatus_to_exitcode(status), ANSI.sub("", raw), ANSI.search(raw) is not None


def doc_project(work: Path, deps: list[str], runtime: str = "node", extra: dict[str, Path] | None = None) -> None:
    """An application in `work` depending on these packages, each by its path."""
    shutil.rmtree(work, ignore_errors=True)
    (work / "src").mkdir(parents=True)
    # A standard package is never listed: in a project, `geng doc` and `geng
    # help --llm` reach every one the runtime can use (Dnene107).
    paths = {n: p for n, p in (extra or {}).items() if n not in STANDARD}
    for short in deps:
        paths[f"github.com/geng-language/doc-{short}"] = DOC / "packages" / short
    if "github.com/geng-language/doc-outer" in paths:
        paths["github.com/geng-language/doc-inner"] = DOC / "packages" / "inner"
    direct = [n for n in paths if not n.endswith("doc-inner") or "inner" in deps]
    target = {"beam": "beam", "os": "native"}.get(runtime, "js")

    def version(name: str) -> str:
        v = tomllib.loads((paths[name] / "geng.toml").read_text())["package"]["version"]
        return f"{v} <= v < {int(v.split('.')[0]) + 1}.0.0"

    (work / "geng.toml").write_text(
        f'[application]\ngeng = "{GENG_RANGE}"\nruntime = "{runtime}"\ntarget = "{target}"\n\n[dependencies]\n'
        + "".join(f"{json.dumps(n)} = {json.dumps(version(n))}\n" for n in sorted(direct))
        + "\n[sources]\n"
        + "".join(f"{json.dumps(n)} = {{ path = {json.dumps(str(p))} }}\n" for n, p in sorted(paths.items()))
    )


def drop_core(text: str, as_json: bool) -> str:
    if as_json:
        found = json.loads(text)
        found["packages"] = [p for p in found["packages"] if p["name"] != "core"]
        return json.dumps(found)
    kept, skipping = [], False
    for line in text.splitlines(True):
        if line.startswith("## "):
            skipping = line.startswith("## core ")
        if not skipping:
            kept.append(line)
    return "".join(kept)


def doc_case(case: Path) -> dict[str, str]:
    """The case's answers by the file that holds each: `expected.md` and
    `expected.json`, and `expected.tty` for a case that asks for the
    terminal's too (`tty`). A `geng help` case (`command = "help"`) has no
    JSON."""
    spec = tomllib.loads((case / "case.toml").read_text())
    work = WORK / "doc" / case.name
    if spec.get("outside"):
        import tempfile
        shutil.rmtree(work, ignore_errors=True)
        work = Path(tempfile.mkdtemp(prefix="geng-doc-case-"))
    elif "own" in spec:
        shutil.rmtree(work, ignore_errors=True)
        shutil.copytree(DOC / "packages" / spec["own"], work)
    else:
        doc_project(work, spec.get("deps", []))
    command = spec.get("command", "doc")
    answers = {}
    for as_json in (False, True) if command == "doc" else (False,):
        status, out = doc(work, spec["args"] + (["--json"] if as_json else []), command)
        if spec.get("drop_core") and status == 0:
            out = drop_core(out, as_json)
        if as_json:
            try:
                out = json.dumps(json.loads(out), indent=2, sort_keys=True) + "\n"
            except json.JSONDecodeError:
                pass
        answers["expected.json" if as_json else "expected.md"] = f"exit {status}\n{out}"
    if spec.get("tty"):
        status, out, coloured = doc_tty(work, spec["args"], command)
        answers["expected.tty"] = f"exit {status}{'' if coloured else ' (no colour)'}\n{out}"
    if spec.get("outside"):
        shutil.rmtree(work, ignore_errors=True)
    return answers


# A standard package's runtime, for the application that reads it.
RUNTIME = {"node": "node", "test-runner-node": "node", "browser": "browser", "beam": "beam", "test-runner-beam": "beam", "os": "os", "test-runner-os": "os", "argparse-node": "node", "argparse-os": "os", "argparse-beam": "beam", "termui-node": "node", "termui-os": "os", "termui-beam": "beam"}


def reader_checks(name: str, path: Path, written: dict, known: dict[str, Path]) -> list[str]:
    """`geng doc --json` on each module gives what `geng generate docs` wrote."""
    if name == "core":
        return []  # every application reaches it: checked with each of the others
    work = WORK / "reader" / name
    full = tomllib.loads((path / "geng.toml").read_text())["package"]["name"]
    extra = {full: path}
    for d in dependencies(path, known, set()):
        extra[d] = known[d]
    doc_project(work, [], RUNTIME.get(name, "node"), extra)
    problems = []
    for module, want in sorted(written.items()):
        status, out = doc(work, [full, module, "--json"])
        if status != 0:
            problems.append(f"geng doc {module}: exit {status}: {out[-500:]}")
            continue
        got = json.loads(out)["module"]
        for m in (got, want):
            for v in m.get("values", []):
                v.pop("ownership", None)
        if got != want:
            keys = sorted(k for k in set(got) | set(want) if got.get(k) != want.get(k))
            problems.append(f"geng doc {module} differs from docs.json in {keys}")
    return problems


HELP = FORK / "help"

# `geng help --llm` is held to this many characters, about 12,000 tokens
# (geng-doc.md §DC17.5): the syntax summary and the index of every package
# the project can reach.
LLM_BUDGET = 48_000

# The node packages of the standard library: the project that reaches the most
# of them, for the budget.
NODE_STANDARD = ["node", "web-streams", "url", "log", "crypto", "protobuf", "test", "test-runner-node", "simulation", "argparse", "argparse-node", "unicode", "compression", "ansi", "termui-screen", "termui", "termui-node"]


# The pages whose examples are whole declarations, compiled (Dgmk54): the
# language guide, testing's (releasing.md §RL17.7), `--llm`'s summary and the
# hints. The pages moved from
# geng-lang's docs/user/ show fragments too, and wait for piece 5 (§DC9, §DC18).
GATED_PAGES = ["language.md", "testing.md", "simulation.md", "llm.md"]

# The packages a gated page's examples use beyond the standard library, by
# path. None now: the simulation guide's, `simulation`, is standard since
# releasing.md Dgmk87.
PAGE_PACKAGES: dict[str, dict[str, Path]] = {}


def example_module(block: str, n: int) -> tuple[str, str]:
    """A `geng` block of a help page as a module that compiles on its own: as
    it is when it has a `module` line, and otherwise under a header that
    exposes its top-level names, after its own imports. The module's name and
    its source."""
    m = re.match(r"module (\S+)", block)
    if m:
        return m.group(1), block
    names = re.findall(r"^([a-z][A-Za-z0-9_]*) :", block, re.M)
    names += [t + "(..)" for t in re.findall(r"^type ([A-Z][A-Za-z0-9_]*)", block, re.M) if not t == "alias"]
    names += re.findall(r"^type alias ([A-Z][A-Za-z0-9_]*)", block, re.M)
    name = f"Example{n}"
    if not names:
        # imports alone: a module exposes something
        block += "\n\nexample : Int\nexample =\n    0\n"
        names = ["example"]
    return name, f"module {name} exposing ({', '.join(names)})\n\n{block}"


def help_examples() -> list[str]:
    """Every `geng` block of every help page compiles (Dgmk54), each in an
    application of `core` alone, built to a file: `/dev/null` skips the
    target check and `Debug`'s (§DC13.4, §DC18)."""
    work = WORK / "help-examples"
    problems = []
    pages = [HELP / name for name in GATED_PAGES] + sorted((HELP / "hint").glob("*.md"))
    n = 0
    for page in pages:
        blocks = re.findall(r"^```geng\n(.*?)^```", page.read_text(), re.M | re.S)
        for index, block in enumerate(blocks, 1):
            n += 1
            # an indented block, inside a list item, is the same code
            block = "\n".join(line[2:] if line.startswith("  ") and all(l.startswith("  ") or not l.strip() for l in block.splitlines()) else line for line in block.splitlines()) + "\n"
            name, source = example_module(block, n)
            doc_project(work, [], extra=PAGE_PACKAGES.get(page.name))
            target = work / "src" / (name.replace(".", "/") + ".geng")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(source)
            if name != "Main":
                # a library module builds to a file only under a program
                (work / "src" / "Main.geng").write_text(
                    f"module Main exposing (main)\n\nimport Console\nimport {name}\nimport Task exposing (Task)\n\n\nmain : Task Never {{}}\nmain =\n    Console.write \"\"\n"
                )
            p = subprocess.run(
                [str(FORK / "app"), "make", "Main", "--output=out.js"],
                cwd=work, env=env(), capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900,
            )
            if p.returncode != 0:
                where = page.relative_to(FORK)
                problems.append(f"{where}, block {index} ({name}):\n" + ANSI.sub("", p.stdout + p.stderr)[-1500:])
    return problems


# A summary in `geng help --llm`'s index of modules and packages, one line
# each, that reads as something other than a sentence about the module: a
# heading or an `@docs` line taken for prose, a sentence that ends introducing
# an example, Markdown's link syntax, or a decision or a design document's
# section, which mean nothing to the reader (geng-doc.md §DC23, Dnene154).
SUMMARY_LINE = re.compile(r"^- ([A-Za-z][\w.-]*)(?: \[[^\]]*\])?: (.*)$")
SUMMARY_FAULTS = [
    (re.compile(r"^(#|@docs)"), "a heading or @docs line"),
    (re.compile(r":$"), "a sentence that ends in a colon"),
    (re.compile(r"\]\("), "a Markdown link"),
    (re.compile(r"\bD(nene|gmk)?\d+\b|§|\.md\b"), "a decision or a document's section"),
]


def summary_problems(where: str, out: str) -> list[str]:
    """Each summary line of a `geng help --llm` answer, held to `SUMMARY_FAULTS`."""
    problems = []
    for line in out.splitlines():
        m = SUMMARY_LINE.match(line)
        if not m:
            continue
        for fault, what in SUMMARY_FAULTS:
            if fault.search(m.group(2)):
                problems.append(f"geng help --llm {where}: {m.group(1)}'s summary is {what}: {m.group(2)[:100]}")
    return problems


def help_budget(known: dict[str, Path]) -> list[str]:
    """`geng help --llm` stays under `LLM_BUDGET`, outside a project and in
    one that depends on every node package of the standard library; and in
    those, and in a project on each other runtime, every module's and
    package's summary reads as a sentence about it (`SUMMARY_FAULTS`)."""
    import tempfile

    problems = []
    outside = Path(tempfile.mkdtemp(prefix="geng-llm-"))
    try:
        status, out = doc(outside, ["--llm"], "help")
    finally:
        shutil.rmtree(outside, ignore_errors=True)
    answers = [("outside a project", status, out)]
    work = WORK / "llm"
    extra = {}
    for short in NODE_STANDARD:
        path = STANDARD[short]
        full = tomllib.loads((path / "geng.toml").read_text())["package"]["name"]
        extra[full] = path
        for d in dependencies(path, known, set()):
            extra[d] = known[d]
    doc_project(work, [], "node", extra)
    status, out = doc(work, ["--llm"], "help")
    answers.append(("in a project of every node package", status, out))
    budgeted = len(answers)
    for runtime in ["os", "beam"]:
        doc_project(WORK / f"llm-{runtime}", [], runtime)
        status, out = doc(WORK / f"llm-{runtime}", ["--llm"], "help")
        answers.append((f"in a project on {runtime}", status, out))
    for k, (where, status, out) in enumerate(answers):
        if status != 0:
            problems.append(f"geng help --llm {where}: exit {status}: {out[-800:]}")
            continue
        problems += summary_problems(where, out)
        if k >= budgeted:
            continue
        if len(out) > LLM_BUDGET:
            problems.append(f"geng help --llm {where} is {len(out)} characters, over {LLM_BUDGET}")
        else:
            print(f"     geng help --llm {where}: {len(out)} characters of {LLM_BUDGET}")
    return problems


def help_found() -> list[str]:
    """`geng help` finds its pages on disk (geng-doc.md §DC19, Dgmk57): beside
    the front end through a link to it, as an install's `bin/` reaches it; in
    the directory `GENG_HELP` names, with a page added there listed; and a
    `GENG_HELP` that names nothing is refused with exit 1, saying where it
    looked and what to set."""
    import tempfile

    problems = []
    tmp = Path(tempfile.mkdtemp(prefix="geng-help-"))
    try:
        link = tmp / "linked-app"
        link.symlink_to(FORK / "app")

        def run(script: Path, extra: dict[str, str]) -> subprocess.CompletedProcess:
            e = {**env(), "NO_COLOR": "1", **extra}
            if "GENG_HELP" not in extra:
                e.pop("GENG_HELP", None)
            return subprocess.run([str(script), "help"], cwd=tmp, env=e, capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL, timeout=300)

        p = run(link, {})
        if p.returncode != 0 or "`geng help TOPIC`" not in p.stdout:
            problems.append(f"through a link to the front end: exit {p.returncode}: {(p.stdout + p.stderr)[-400:]}")
        if not (FORK / "help").is_dir():
            problems.append(f"{FORK / 'help'} is not there")
            return problems
        copy = tmp / "pages"
        shutil.copytree(FORK / "help", copy)
        (copy / "added.md").write_text("# Added\n\nA page added to the copy.\n")
        p = run(FORK / "app", {"GENG_HELP": str(copy)})
        if p.returncode != 0 or not re.search(r"^  added +Added$", p.stdout, re.M):
            problems.append(f"GENG_HELP naming a copy with a page added: exit {p.returncode}: {(p.stdout + p.stderr)[-400:]}")
        missing = tmp / "not-there"
        p = run(FORK / "app", {"GENG_HELP": str(missing)})
        if p.returncode != 1 or str(missing) not in p.stderr or "GENG_HELP" not in p.stderr:
            problems.append(f"GENG_HELP naming nothing: exit {p.returncode}: {(p.stdout + p.stderr)[-400:]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return problems


# Source in a help page that may pass 80 columns, by the start of its line
# (geng-doc.md §DC27, Dnene179): the formatter keeps a refinement on one line,
# and a TOML inline table cannot span lines. A page's tool output, in a bare
# or `text` fence, is as wide as the tool makes it and is not held.
WIDE_SOURCE = [
    "-> (r : Maybe a where Maybe.isJust r == (index < Array.length array",  # refinements: Array.get
    "(m : { items : Array Item, index : Int } where",  # refinements: Move
    ", pc : Int where 0 <= pc && pc < Builder.length memory",  # refinements: Machine
    "= Path { bytes : Bytes, sep : Int where",  # refinements: Path
    "clampedSum : Int -> Int -> Int -> Int -> Int -> Int -> Int -> Int -> (r : Int",  # refinements: @proofBudget
    '"codeberg.org/someone/toml" = { git =',  # packages: an inline table
]


def help_width() -> list[str]:
    """Every page `geng help` prints fits in 80 columns, as a person reads it
    (geng-doc.md §DC27, Dnene179): its prose and tables, which the printer
    fills, and its source, but for `WIDE_SOURCE`. Read as a pipe shows it,
    which is wrapped as a terminal is."""
    pages = [p.stem for p in sorted(HELP.glob("*.md")) if p.name != "llm.md"]
    hints = [p.stem for p in sorted((HELP / "hint").glob("*.md"))]
    problems = []
    used = set()
    for args in [[], ["hint"]] + [[p] for p in pages] + [["hint", h] for h in hints]:
        p = subprocess.run([str(FORK / "app"), "help", *args], env={**env(), "NO_COLOR": "1"},
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
        where = " ".join(["geng help", *args])
        if p.returncode != 0:
            problems.append(f"{where}: exit {p.returncode}: {p.stderr[-300:]}")
            continue
        fence = None
        for line in p.stdout.splitlines():
            if line.lstrip().startswith("```"):
                fence = None if fence is not None else (line.strip()[3:] or "output")
                continue
            if len(line) <= 80 or fence in ("output", "text"):
                continue
            allowed = [w for w in WIDE_SOURCE if fence is not None and line.strip().startswith(w)]
            if allowed:
                used.update(allowed)
            else:
                problems.append(f"{where}: {len(line)} columns{' of ' + fence if fence else ''}: {line[:90]}")
    problems += [f"WIDE_SOURCE names a line no page has: {w}" for w in WIDE_SOURCE if w not in used]
    return problems


def doc_kept() -> list[str]:
    """`geng doc` keeps the standard library's lookup for an install and
    answers from it (geng-doc.md §DC28, Dnene180): in a copy of an install's
    layout around this tree's standard library, outside a project and in an
    application of no dependencies, the first run asks the compiler and keeps
    its answer, and the second gives the same answer from it; a compiler that
    changed, the binary or the front end in Geng, is asked again; and the tree's own standard library, which is
    not an install's, keeps nothing."""
    import tempfile

    problems = []
    tmp = Path(tempfile.mkdtemp(prefix="geng-doc-kept-"))
    try:
        lib = tmp / "lib" / "geng"
        (lib / "bin").mkdir(parents=True)
        (lib / "std").symlink_to(REPO / "std")
        # as an install has it: one program, and no backend (m4-self-host.md §SH90)
        binary = env().get("GENG_FRONT") == "binary"
        if binary:
            shutil.copy2(env()["GENG_BIN"], lib / "bin" / "geng-backend")
        shutil.copy2(FORK / ("app-node" if binary else "app"), lib / "bin" / "geng")
        (lib / "SOURCES").write_text(".\tthe tree\n")
        (lib / "VERSION").write_text(toolchain_version() + "\n")
        home = tmp / "home"
        app = tmp / "app"
        (app / "src").mkdir(parents=True)
        (app / "geng.toml").write_text('[application]\ngeng = "0.1.0 <= v"\nruntime = "node"\nsource-directories = ["src"]\n')
        outside = tmp / "outside"
        outside.mkdir()
        installed = {**env(), "NO_COLOR": "1", "GENG_HOME": str(home), "GENG_BIN": str(lib / "bin" / "geng-backend"), "GENG_STD": str(lib / "std")}

        def doc(cwd: Path, e: dict[str, str], *args: str) -> str:
            app = lib / "bin" / "geng" if e is installed else FORK / "app"
            p = subprocess.run([str(app), "doc", *args], cwd=cwd, env=e, capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, timeout=300)
            return f"exit {p.returncode}\n{p.stdout}{p.stderr}"

        def kept() -> list[str]:
            return sorted(f.name for f in home.rglob("standard-*.json"))

        for where, label in ((outside, "all"), (app, "node")):
            want = doc(where, {**env(), "NO_COLOR": "1", "GENG_HOME": str(tmp / "plain")}, "Array.get")
            first = doc(where, installed, "Array.get")
            files = kept()
            second = doc(where, installed, "Array.get")
            if not want.startswith("exit 0"):
                problems.append(f"{where.name}: the tree's answer: {want[:300]}")
            if f"standard-{label}.json" not in files:
                problems.append(f"{where.name}: nothing kept as standard-{label}.json: {files}")
            if first != want or second != want:
                problems.append(f"{where.name}: an installed answer differs from the tree's:\n{second[:300]}")
        if list((tmp / "plain").rglob("standard-*.json")):
            problems.append("the tree's own standard library kept a lookup")
        compiler = lib / "bin" / ("geng-backend" if binary else "geng")
        changed = compiler.stat().st_mtime + 10
        os.utime(compiler, (changed, changed))
        stamp = next(home.rglob("standard-all.json")).read_bytes().split(b"\n", 1)[0]
        doc(outside, installed, "Array.get")
        after = next(home.rglob("standard-all.json")).read_bytes().split(b"\n", 1)[0]
        if after == stamp:
            problems.append("a compiler that changed was not asked again")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return problems


def doc_side() -> list[str]:
    """An application's `geng doc` reads what is kept beside each
    dependency's artifacts, not their Core (geng-doc.md §DC29, Dnene182): in
    an application with a path dependency, the first lookup compiles it and
    writes a `.docs` beside each `.dat`; the second answers the same with
    every `.dat` made unreadable, which it would compile again if it read
    them; with the `.docs` gone or damaged the lookup loads the artifacts as
    a build does, writes them again, and answers the same. The front end in
    Geng's files are named otherwise and held to the same."""
    import tempfile

    problems = []
    tmp = Path(tempfile.mkdtemp(prefix="geng-doc-side-"))
    try:
        lib = tmp / "lib"
        (lib / "src").mkdir(parents=True)
        (lib / "geng.toml").write_text(
            '[package]\nname = "example.com/lib"\nversion = "1.0.0"\nsummary = "A library"\n'
            'license = "BSD-3-Clause"\ngeng = "0.1.0 <= v"\n\n[platform]\nruntime = "any"\n\n'
            '[modules]\nexposed = ["Lib"]\n')
        (lib / "src" / "Lib.geng").write_text('module Lib exposing (one)\n\n{-| A library. -}\n\n\n{-| One. -}\none : Int\none =\n    1\n')
        app = tmp / "app"
        (app / "src").mkdir(parents=True)
        (app / "geng.toml").write_text(
            '[application]\ngeng = "0.1.0 <= v"\nruntime = "node"\nsource-directories = ["src"]\n\n'
            '[dependencies]\n"example.com/lib" = "1.0.0 <= v < 2.0.0"\n\n[sources]\n"example.com/lib" = { path = "../lib" }\n')
        e = {**env(), "NO_COLOR": "1", "GENG_HOME": str(tmp / "home")}

        def answers() -> list[str]:
            out = []
            for args in ((), ("Lib",), ("FileSystem",), ("Array.get",)):
                p = subprocess.run([str(FORK / "app"), "doc", *args], cwd=app, env=e, capture_output=True,
                                   text=True, stdin=subprocess.DEVNULL, timeout=300)
                out.append(f"exit {p.returncode}\n{p.stdout}{p.stderr}")
            return out

        def files(suffix: str) -> list[Path]:
            return sorted((tmp / "home").rglob(f"*{suffix}"))

        first = answers()
        if not all(a.startswith("exit 0") for a in first) or "Lib" not in first[0]:
            problems.append(f"the first lookup: {[a[:200] for a in first]}")
        # the binary's cache has a `.docs` beside each `.dat`; the front end's
        # has a directory a package, `docs.json` beside its modules' Core
        # (m4-self-host.md §SH51)
        sides = files(".docs")
        if sides:
            name, dats = ".docs", [s.with_suffix(".dat") for s in sides]
        else:
            name, sides = "docs.json", files("docs.json")
            dats = [d for s in sides for d in sorted(s.parent.glob("*.core.pb"))]
        if len(sides) < 2 or not all(d.exists() for d in dats) or {d.parent for d in dats} != {s.parent for s in sides}:
            problems.append(f"not a {name} beside each dependency's artifacts: {len(dats)} artifacts, {len(sides)} {name}")
            return problems
        kept = {d: d.read_bytes() for d in dats}
        for d in dats:
            d.write_bytes(b"not an artifact")
        if answers() != first:
            problems.append(f"the lookup from the {name} answers differently")
        if any(d.read_bytes() != b"not an artifact" for d in dats):
            problems.append(f"the lookup read a dependency's artifacts when the {name} were there")
        for d, b in kept.items():
            d.write_bytes(b)
        for side in sides[1:]:
            side.unlink()
        sides[0].write_bytes(b"damaged")
        if answers() != first:
            problems.append(f"the lookup without the {name} answers differently")
        if len(files(name)) != len(sides) or sides[0].read_bytes() == b"damaged":
            problems.append(f"the lookup without the {name} did not write them again")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return problems


def help_pages_current() -> list[str]:
    """Every hint an error message names has its page in `help/hint/`, and
    `src/Help/Standard.geng` is what the standard packages' manifests make."""
    p = subprocess.run(["node", "scripts/help-pages.js", "--check"], cwd=FORK, env=env(), capture_output=True, text=True)
    return [] if p.returncode == 0 else [p.stderr.strip()]


# Where a message or a page may name a command: the help pages, the front
# end's sources, the backend's, and the packages a program that reads Geng is
# built from (m4-test-gaps.md §TG3 P14). `Terminal/Unknown.geng` names
# misspelled commands on purpose, to suggest the right one.
COMMAND_SOURCES = ["compiler/help", "compiler/src", "compiler/cli", "compiler/node", "compiler/browse", "compiler/native/src", "internal/front/src", "compiler/terminal", "compiler/builder/src", "compiler/compiler/src", "std/compiler/src", "std/compiler-node/src"]
COMMAND_EXEMPT = {"compiler/src/Terminal/Unknown.geng"}
# "geng" followed by a word that is English, not a command: "the geng
# repository", "Written by geng from", "run geng again"
NOT_COMMANDS = {"command", "repository", "from", "then", "and", "is", "was", "are", "as", "again", "source", "reads", "takes", "lists", "says"}
COMMAND_NAMED = re.compile(r"(?<![\w./@-])geng ([a-z][a-z-]*)(?: ([a-z][a-z-]*))?(?: ([a-z][a-z-]*))?")
LISTED = re.compile(r"^ +geng ([a-z-]+)$", re.M)
TOPIC = re.compile(r"^  ([a-z][a-z-]*)(?: NAME)? {2,}", re.M)


def geng_out(*args: str) -> str:
    return subprocess.run([str(FORK / "app"), *args], cwd=REPO, env=env(), capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300).stdout


def commands_known() -> tuple[dict[str, set[str]], set[str], set[str]]:
    """The commands `geng --help` lists, each with the subcommands its own
    `--help` lists (none for most), `geng help`'s topics and `geng help hint`'s
    pages: read from the command line itself, so the check cannot drift from
    it."""
    known = {}
    for command in LISTED.findall(geng_out("--help")):
        known[command] = set(re.findall(rf"^ +geng {command} ([a-z][a-z-]*)$", geng_out(command, "--help"), re.M))
    return known, set(TOPIC.findall(geng_out("help"))), set(TOPIC.findall(geng_out("help", "hint")))


def help_commands() -> list[str]:
    """Every `geng X`, `geng X Y` and `geng help hint Z` a page or a message
    names is a command, a topic or a page the command line has. 0.1.0's
    messages named `geng bump` and `geng diff`, which do not exist
    (releasing.md §RL23 item 9 on 0.1_fixes)."""
    known, topics, hints = commands_known()
    if len(known) < 10 or len(topics) < 10 or len(hints) < 10:
        return [f"read {len(known)} commands, {len(topics)} help topics and {len(hints)} hints: too few for the check to mean anything"]
    files = subprocess.run(["git", "ls-files", *COMMAND_SOURCES], cwd=REPO, capture_output=True, text=True).stdout.split()
    problems = []
    for name in files:
        if not name.endswith((".md", ".geng", ".hs", ".js")) or name in COMMAND_EXEMPT:
            continue
        for n, line in enumerate((REPO / name).read_text(errors="replace").splitlines(), 1):
            for m in COMMAND_NAMED.finditer(line):
                first, second, third = m.groups()
                where = f"{name}:{n}"
                if first in NOT_COMMANDS:
                    continue
                if first not in known:
                    problems.append(f"{where}: geng {first} is not a command")
                elif first == "help":
                    if second is None or second in NOT_COMMANDS:
                        continue
                    if second not in topics:
                        problems.append(f"{where}: geng help {second} is not a topic")
                    elif second == "hint" and third is not None and third not in hints and third not in NOT_COMMANDS:
                        problems.append(f"{where}: geng help hint {third} is not a hint page")
                elif known[first] and second is not None and second not in known[first] and second not in NOT_COMMANDS:
                    problems.append(f"{where}: geng {first} {second} is not a command; geng {first} has {', '.join(sorted(known[first]))}")
    return problems


# The documentation site's packages (§DC24): the standard ones above, the two
# that joined the standard library at step 1.2 (`releasing.md` §RL16), and the
# compiler's own three.
SITE_PACKAGES = dict(STANDARD)
SITE_PACKAGES["toml"] = REPO / "std/toml"
SITE_PACKAGES["civil-time"] = REPO / "std/civil-time"
# and the three for programs that read and write Geng source
SITE_PACKAGES["compiler"] = REPO / "std/compiler"
SITE_PACKAGES["format"] = REPO / "std/format"
SITE_PACKAGES["compiler-node"] = REPO / "std/compiler-node"
SITE_KNOWN = HERE / "docs-site-known.txt"


def toolchain_version() -> str:
    meta = (FORK / "src" / "Meta.geng").read_text()
    return ".".join(re.search(rf"{k}\s*=\s*(\d+)", meta).group(1) for k in ("major", "minor", "patch"))


def site_build(out: Path, names: list[str], app: str | None = None, say=print) -> list[str]:
    """`geng generate docs --html out` on each package, into the one tree."""
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    known = packages_by_name()
    problems = []
    for name in names:
        path = SITE_PACKAGES[name]
        dest = WORK / "site-work" / name
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(path / "src", dest / "src")
        text = (path / "geng.toml").read_text()
        deps = sorted(dependencies(path, known, set()))
        if deps and "[sources]" not in text:
            text += "\n[sources]\n" + "".join(f"{json.dumps(d)} = {{ path = {json.dumps(str(known[d]))} }}\n" for d in deps)
        (dest / "geng.toml").write_text(text)
        if (path / "README.md").exists():
            shutil.copy(path / "README.md", dest / "README.md")
        p = subprocess.run(
            [app or str(FORK / "app"), "generate", "docs", f"--html={out}"],
            cwd=dest, env=env(), capture_output=True, text=True, timeout=1800,
        )
        if p.returncode != 0:
            problems.append(f"geng generate docs --html failed on {name}:\n{ANSI.sub('', p.stdout + p.stderr)[-3000:]}")
        else:
            say(f"     documented {name}")
    return problems


def site_links(root: Path) -> list[str]:
    """Every link from a page to a page or an anchor of the tree that is not
    there, as `page -> href`. A link with a scheme is not followed."""
    from urllib.parse import unquote

    def unescape(text: str) -> str:
        return text.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&amp;", "&")

    pages = sorted(root.rglob("*.html"))
    texts = {p: p.read_text() for p in pages}
    ids = {p.resolve(): {unescape(i) for i in re.findall(r'\sid="([^"]*)"', t)} for p, t in texts.items()}
    broken = []
    for p, t in texts.items():
        for href in re.findall(r'href="([^"]*)"', t):
            href = unescape(href)
            if re.match(r"[a-z]+:", href):
                continue
            path, _, frag = href.partition("#")
            target = (p.parent / unquote(path)).resolve() if path else p.resolve()
            if not target.exists() or (frag and target.suffix == ".html" and unquote(frag) not in ids.get(target, set())):
                broken.append(f"{p.relative_to(root)} -> {href}")
    return sorted(set(broken))


def site_checks(root: Path, names: list[str]) -> list[str]:
    """What the tree must hold: a page and its markdown for every module, the
    tree's own files, the links the known list allows, and a few things only
    the renderer decides (§DC24)."""
    problems = []
    for f in ("index.html", "docs.css", "docs.js", "search-index.js", "llms.txt", "packages.json"):
        if not (root / f).exists():
            problems.append(f"the tree has no {f}")
    for name in names:
        kept = root / name / "package.json"
        if not kept.exists():
            problems.append(f"{name} has no package.json")
            continue
        for module in json.loads(kept.read_text())["docs"]:
            for ext in ("html", "md"):
                if not (root / name / f"{module}.{ext}").exists():
                    problems.append(f"{name} has no {module}.{ext}")
    known = {l for l in SITE_KNOWN.read_text().split("\n") if l and not l.startswith("#")} if SITE_KNOWN.exists() else set()
    broken = set(site_links(root))
    for link in sorted(broken - known):
        problems.append(f"a link goes nowhere: {link}")
    for link in sorted(known - broken):
        problems.append(f"a link the known list holds works now, so take it off {SITE_KNOWN.name}: {link}")

    def page(rel: str) -> str:
        f = root / rel
        return f.read_text() if f.exists() else ""

    array = page("core/Array.html")
    if '<section class="entry value" id="map">' not in array:
        problems.append("core/Array.html has no entry for map")
    if 'href="#Array" title="Array.Array"' not in array:
        problems.append("core/Array.html does not link Array.Array to its own entry")
    decode = page("core/Json.Decode.html")
    m = re.search(r'id="map8">.*?<pre class="sig"><code>(.*?)</code></pre>', decode, re.S)
    if not m or m.group(1).count("\n") < 9:
        problems.append("Json.Decode.map8's signature is not broken at its arrows")
    if 'href="../core/Task.html#Task"' not in page("node/HttpServer.html"):
        problems.append("node/HttpServer.html does not link core's Task")
    if not page("core/Array.md").startswith("## Array"):
        problems.append("core/Array.md is not geng doc's markdown of the module")
    # The standard library's pages are Geng's: geng-lang.org's icons, its
    # wordmark, and a way back to it (releasing.md Dgmk92)
    if not page("favicon.svg").startswith("<svg"):
        problems.append("the tree has no favicon.svg, geng-lang.org's")
    for rel in ("index.html", "core/Array.html"):
        text = page(rel)
        for want, what in (('rel="icon"', "geng-lang.org's icons"), ('class="wordmark"', "Geng's wordmark"),
                           ('class="home" href="https://geng-lang.org"', "link back to geng-lang.org")):
            if want not in text:
                problems.append(f"{rel} has no {what}")
    # The header stays at the top, and the module list keeps its place when a
    # link in it loads another page (geng-language.github.io has the same)
    css, js = page("docs.css"), page("docs.js")
    if not re.search(r"\.top \{[^}]*position: sticky", css):
        problems.append("docs.css does not keep the header at the top")
    if "max-height: calc(100vh - var(--top" not in css:
        problems.append("docs.css does not fit the module list below the header")
    if "sessionStorage" not in js or "kept.at" not in js:
        problems.append("docs.js does not keep the module list's place across pages")
    # The standard packages carry the toolchain's version, which the title
    # says once; no page says it again beside a package's name (Dnene156)
    index = page("index.html")
    if f"<title>Geng {toolchain_version()} standard library</title>" not in index:
        problems.append(f"index.html's title does not name Geng {toolchain_version()}")
    for rel in ("index.html", "core/index.html", "core/Array.html"):
        if 'class="version"' in page(rel):
            problems.append(f"{rel} shows a package's version beside its name")
    if "<title>Array · core</title>" not in page("core/Array.html"):
        problems.append("core/Array.html's title is not Array · core")
    return problems


def site_unbranded() -> list[str]:
    """Anyone's package documented with the same command carries none of
    Geng's branding (Dgmk92): the doc corpus's `clock`, alone in a tree."""
    work, out = WORK / "site-third", WORK / "site-third-out"
    for d in (work, out):
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(DOC / "packages" / "clock", work)
    p = subprocess.run([str(FORK / "app"), "generate", "docs", f"--html={out}"],
                       cwd=work, env=env(), capture_output=True, text=True, timeout=900)
    if p.returncode != 0:
        return [f"geng generate docs --html failed on doc-clock:\n{ANSI.sub('', p.stdout + p.stderr)[-3000:]}"]
    text = (out / "index.html").read_text()
    problems = [f"doc-clock's index.html has {what}" for want, what in
                (('class="wordmark"', "Geng's wordmark"), ("geng-lang.org", "a link to geng-lang.org"), ('rel="icon"', "geng-lang.org's icons"))
                if want in text]
    if (out / "favicon.svg").exists():
        problems.append("doc-clock's tree has geng-lang.org's favicon.svg")
    if "Package documentation" not in text:
        problems.append("doc-clock's index.html is not titled Package documentation")
    return problems


AST = REPO / "corpus" / "ast"


def preview() -> list[str]:
    """`geng package preview` (geng-doc.md §DC26, Dnene177) on the doc corpus's
    `rough`, a package written without its documentation, in a copy: the pages
    are served with the banner listing what `geng package validate` refuses and
    links into core; a save replaced twice by renaming and then edited, as
    `sed -i` and many editors save, is seen, and the pages say the gaps are
    gone; a change that does not compile keeps the pages with the problem on
    them; and a port in use is said before any build."""
    import socket
    import time
    import urllib.request
    import urllib.error

    work = WORK / "preview"
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(DOC / "packages" / "rough", work)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    log = work.parent / "preview.log"
    problems: list[str] = []

    def get(path: str) -> tuple[int, str, dict]:
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args, **kwargs):
                return None
        opener = urllib.request.build_opener(NoRedirect)
        try:
            with opener.open(base + path, timeout=30) as r:
                return r.status, r.read().decode(), dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(), dict(e.headers)

    def generation() -> int:
        try:
            return json.loads(get("/_preview/state")[1])["generation"]
        except (OSError, ValueError, KeyError):
            return -1

    def wait(what, test, seconds: float = 120) -> bool:
        end = time.time() + seconds
        while time.time() < end:
            if test():
                return True
            if server.poll() is not None:
                problems.append(f"the preview ended while waiting for {what}:\n{ANSI.sub('', log.read_text())[-2000:]}")
                return False
            time.sleep(0.2)
        problems.append(f"no {what} in {seconds:.0f} s:\n{ANSI.sub('', log.read_text())[-2000:]}")
        return False

    source = work / "src" / "Rough.geng"
    with open(log, "w") as out:
        server = subprocess.Popen([str(FORK / "app"), "package", "preview", f"--port={port}"],
                                  cwd=work, env=env(), stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        if not wait("first build", lambda: "The preview is at" in log.read_text()):
            return problems
        said = ANSI.sub("", log.read_text())
        if f"{base}/github.com/geng-language/doc-rough/" not in said:
            problems.append(f"the preview does not say where it is:\n{said[-1500:]}")
        if "that geng package validate refuses" not in said or "NO DOCS" not in said:
            problems.append(f"the terminal does not list rough's gaps:\n{said[-1500:]}")
        status, _, headers = get("/github.com/geng-language/doc-rough")
        if status != 302 or headers.get("Location", headers.get("location")) != "/github.com/geng-language/doc-rough/":
            problems.append(f"a package's directory without its slash is {status}, not a redirect to it with one")
        status, page, _ = get("/github.com/geng-language/doc-rough/Rough.html")
        if status != 200:
            problems.append(f"Rough.html is {status}")
        if "refuses this documentation" not in page or "NO DOCS" not in page:
            problems.append("Rough.html's banner does not list what validate refuses")
        if "/_preview/state" not in page:
            problems.append("Rough.html has no script to reload it")
        if "core/Basics.html#Int" not in page:
            problems.append("Rough.html's Int is not a link into core")
        if get("/core/Basics.html")[0] != 200:
            problems.append("core's pages are not served beside the package's")
        first = generation()

        # a save replaced twice, then edited in place
        documented = source.read_text().replace(
            "module Rough exposing (double, half, Pair)\n",
            "module Rough exposing (double, half, Pair)\n\n{-| Rough.\n\n@docs double, half, Pair\n\n-}\n").replace(
            "\ntype alias Pair", "\n{-| Two numbers. -}\ntype alias Pair").replace(
            "\ndouble : Int", "\n{-| Twice. -}\ndouble : Int")
        for text in (source.read_text() + "\n", source.read_text()):
            (work / "src" / "Rough.geng~").write_text(text)
            (work / "src" / "Rough.geng~").rename(source)
            time.sleep(0.3)
        if not wait("build after the replacements", lambda: generation() > first):
            return problems
        settled = generation()
        time.sleep(0.5)
        with open(source, "w") as f:
            f.write(documented)
        if not wait("build after a save", lambda: generation() > settled and "finds nothing missing" in get("/github.com/geng-language/doc-rough/Rough.html")[1]):
            return problems

        # a change that does not compile
        fixed = generation()
        with open(source, "a") as f:
            f.write("\nbroken : Int\nbroken = \"x\"\n")
        if not wait("build after a broken save", lambda: generation() > fixed):
            return problems
        status, page, _ = get("/github.com/geng-language/doc-rough/Rough.html")
        if status != 200 or "does not build" not in page or "Twice." not in page:
            problems.append(f"a broken save does not keep the last pages with the problem on them ({status})")

        # a port in use, said before a build
        start = time.time()
        p = subprocess.run([str(FORK / "app"), "package", "preview", f"--port={port}"],
                           cwd=work, env=env(), capture_output=True, text=True, timeout=120)
        if p.returncode == 0 or "is in use" not in p.stdout + p.stderr or "Building" in p.stdout:
            problems.append(f"a second preview on the same port does not stop before building:\n{ANSI.sub('', p.stdout + p.stderr)[-1500:]}")
        elif time.time() - start > 10:
            problems.append(f"a port in use took {time.time() - start:.1f} s to say")
    finally:
        import os
        import signal
        try:
            os.killpg(server.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        server.wait(timeout=30)
    return problems


def ast(cwd: Path, args: list[str]) -> tuple[int, list, list]:
    """`geng generate ast` in `cwd`: its exit status, its trees and its JSON reports."""
    r = subprocess.run([str(FORK / "app"), "generate", "ast", "--report=json", *args],
                       cwd=cwd, env=env(), capture_output=True, text=True)
    trees = [json.loads(line) for line in r.stdout.splitlines() if line]
    reports, rest = [], r.stderr.strip()
    decoder = json.JSONDecoder()
    while rest:
        value, end = decoder.raw_decode(rest)
        reports.append(value)
        rest = rest[end:].strip()
    return r.returncode, trees, reports


def ast_case(case: Path) -> str:
    status, trees, reports = ast(case, ["src"])
    return json.dumps({"exit": status, "trees": trees, "reports": reports}, indent=2, ensure_ascii=False) + "\n"


def ast_standard() -> list[str]:
    """Every standard module gives a tree, of the version the goldens hold."""
    want = {t["version"] for c in AST.iterdir() if (c / "expected.json").exists() for t in json.loads((c / "expected.json").read_text())["trees"]}
    problems = []
    for name, path in STANDARD.items():
        status, trees, reports = ast(path, ["src"])
        count = sum(1 for f in (path / "src").rglob("*.geng") if f.name[0].isupper() and not any(part.startswith(".") for part in f.relative_to(path).parts))
        if status != 0 or reports:
            problems.append(f"{name}: exit {status}, {len(reports)} reports: {[r.get('path') for r in reports][:3]}")
        if len(trees) != count:
            problems.append(f"{name}: {len(trees)} trees for {count} modules")
        versions = {t["version"] for t in trees}
        if versions - want:
            problems.append(f"{name}: version {sorted(versions)}, where the goldens hold {sorted(want)}")
    return problems


def browse_words() -> list[str]:
    """`geng doc --browse`'s pages hold every word of the standard library's
    comments, signatures and notes, in order (m4-terminal.md §TU40):
    `compiler/browse-tests`' `Words` program, over the `docs.json` the
    standard checks above wrote."""
    files = sorted(str(f) for f in (WORK / "standard").glob("*/docs.json"))
    if not files:
        return ["no standard docs.json to read: run the gate without a filter first"]
    out = WORK / "browse-words"
    p = subprocess.run([str(FORK / "app"), "make", "Words", f"--output={out}"],
                       cwd=REPO / "compiler" / "browse-tests", env=env(), capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        return [f"geng make Words failed:\n{ANSI.sub('', p.stdout + p.stderr)[-3000:]}"]
    p = subprocess.run(["node", str(out), *files], env=env(), capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        return [(p.stdout + p.stderr)[-3000:]]
    return []


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("-f", "--filter", default="")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--show", metavar="CASE", help="print a fixture's output as it is now")
    p.add_argument("--no-standard", action="store_true", help="the fixtures only")
    p.add_argument("--show-doc", metavar="CASE", help="print a geng doc case's two answers as they are now")
    p.add_argument("--record-doc", action="store_true", help="write every geng doc case's expected files from this build")
    p.add_argument("--record-ast", action="store_true", help="write every corpus/ast case's expected.json from this build")
    a = p.parse_args()

    if a.record_ast:
        for case in sorted(c for c in AST.iterdir() if c.is_dir()):
            (case / "expected.json").write_text(ast_case(case))
            print(f"recorded ast/{case.name}")
        return

    if a.show:
        case = next(CORPUS.glob(f"*/{a.show}"), None)
        if case is None:
            sys.exit(f"no fixture {a.show}")
        _, output = fixture(case)
        sys.stdout.write(output)
        return

    if a.show_doc:
        sys.stdout.write("\n".join(doc_case(DOC / "cases" / a.show_doc).values()))
        return
    if a.record_doc:
        for case in sorted((DOC / "cases").iterdir()):
            for f, text in doc_case(case).items():
                (case / f).write_text(text)
            print(f"recorded {case.name}")
        return

    failed = 0
    passed = 0
    if not a.no_standard and not a.filter:
        known = packages_by_name()
        for name, path in STANDARD.items():
            problems, found = standard(name, path, known)
            if name == "core" and found is not None:
                problems += core_checks(found)
            if name == "web-streams" and found is not None:
                problems += stream_checks(found)
            if found is not None:
                problems += reader_checks(name, path, found, known)
            if problems:
                failed += 1
                print(f"FAIL standard/{name}")
                for problem in problems:
                    print("  " + problem.replace("\n", "\n  "))
            else:
                passed += 1
                print(f"ok   standard/{name}")

    if not a.no_standard and (not a.filter or "browse" in a.filter):
        problems = browse_words()
        if problems:
            failed += 1
            print("FAIL browse/words")
            for prob in problems:
                print("     " + prob.replace("\n", "\n     "))
        else:
            passed += 1
            print("ok   browse/words")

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
            why = "" if ok else (" (geng generate docs succeeded)" if case.parent.name == "reject" else " (geng generate docs failed)")
            print(f"FAIL {name}{why}")
            if a.verbose:
                sys.stdout.write("".join(difflib.unified_diff(want.splitlines(True), output.splitlines(True), "expected.txt", "this build")))

    for case in sorted((DOC / "cases").iterdir()):
        if a.filter not in case.name:
            continue
        answers = doc_case(case)
        name = f"doc/{case.name}"
        bad = [(f, want, got) for f, got in answers.items() if (want := (case / f).read_text() if (case / f).exists() else "") != got]
        if not bad:
            passed += 1
            print(f"ok   {name}")
        else:
            failed += 1
            print(f"FAIL {name}")
            if a.verbose:
                for f, want, got in bad:
                    sys.stdout.write("".join(difflib.unified_diff(want.splitlines(True), got.splitlines(True), f, "this build")))

    for case in sorted(c for c in AST.iterdir() if c.is_dir()):
        if a.filter not in case.name and a.filter != "ast":
            continue
        want = (case / "expected.json").read_text() if (case / "expected.json").exists() else ""
        got = ast_case(case)
        if got == want:
            passed += 1
            print(f"ok   ast/{case.name}")
        else:
            failed += 1
            print(f"FAIL ast/{case.name}")
            if a.verbose:
                sys.stdout.write("".join(difflib.unified_diff(want.splitlines(True), got.splitlines(True), "expected.json", "this build")))

    if not a.no_standard and (not a.filter or a.filter == "ast"):
        problems = ast_standard()
        if problems:
            failed += 1
            print("FAIL ast/standard")
            for prob in problems:
                print("     " + prob)
        else:
            passed += 1
            print("ok   ast/standard")

    if not a.filter or "help" in a.filter:
        known = packages_by_name()
        for name, check in (("help/pages", help_pages_current), ("help/commands", help_commands), ("help/found", help_found), ("help/examples", help_examples), ("help/width", help_width), ("doc/kept", doc_kept), ("doc/side", doc_side), ("help/llm", lambda: help_budget(known))):
            problems = check()
            if problems:
                failed += 1
                print(f"FAIL {name}")
                for prob in problems:
                    print("     " + prob.replace("\n", "\n     "))
            else:
                passed += 1
                print(f"ok   {name}")

    if not a.filter or "preview" in a.filter:
        problems = preview()
        if problems:
            failed += 1
            print("FAIL preview")
            for prob in problems:
                print("     " + prob.replace("\n", "\n     "))
        else:
            passed += 1
            print("ok   preview")

    if not a.no_standard and (not a.filter or "site" in a.filter):
        root = WORK / "site" / toolchain_version()
        names = list(SITE_PACKAGES)
        problems = site_build(root, names, say=lambda _: None)
        if not problems:
            problems = site_checks(root, names) + site_unbranded()
        if problems:
            failed += 1
            print("FAIL site")
            for prob in problems:
                print("     " + prob.replace("\n", "\n     "))
        else:
            passed += 1
            print("ok   site")

    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
