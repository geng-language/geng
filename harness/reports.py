#!/usr/bin/env python3
"""What `geng` prints when the builder refuses a project, held to recordings
in every form it has: plain, in color, as JSON, and on a second build
(`docs/m4-self-host.md` §SH91, Dnene234).

    ./harness/reports.py [-f NAME] [-j N] [--record] [--binary]

A reject case of the corpus is one module `make` refuses, and its text is
recorded plain. The projects here are the ones it cannot be: packages, several
roots, other outputs, `generate docs`, dependencies that do not build. They
are written in `harness/refusals.py`. Beside them is a sample of the reject
cases, for the two forms the corpus does not record: one of each title.

`harness/reports/refusals/<name>.txt` holds each one's exit status and what it
printed, a section a form. A path is written from the case's own directory.
`--record` writes them from this build, for a person to read.

`harness/reports/packages/<name>.txt` holds what `geng package diff`, `bump`
and `validate` print for the cases of `harness/package_cases.py`.

`harness/reports/errors/<family>/` holds the wording of every constructor of
the front's errors, most of which no case reaches. Its `src/Values.geng` is
errors made at random by `bench/syntax`, `canonicalize`, `types` and `checks`,
each with a source its regions are in, and its `Main.geng` prints each one's
report: the title, the region, the text and the text in color.
`expected.txt` is what it printed when the Haskell printed the same. A
constructor added since needs a value written by hand.

`harness/reports/passes/<case>.txt` holds what the passes' own reports and
censuses (`docs/environment-variables.md`) say of an accept case's module,
through native's passes and `arraytr`. `quad` holds the one it is about.

`--binary` runs the same with the front end in Haskell, while the tree has
it. The recordings were held to both.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cache  # noqa: E402
import package_cases  # noqa: E402
import refusals  # noqa: E402
import run  # noqa: E402

REPO = HERE.parent
RECORDED = {"refusals": HERE / "reports" / "refusals", "packages": HERE / "reports" / "packages", "passes": HERE / "reports" / "passes"}
ERRORS = HERE / "reports" / "errors"
WORK = REPO / ".harness-work" / "reports"
FORK = REPO / "compiler"
# The range a manifest gives this compiler's own packages.
VERSIONS = cache.compiler_range()
FORMS = {
    "plain": ({"NO_COLOR": "1"}, []),
    "color": ({"FORCE_COLOR": "1"}, []),
    "json": ({"NO_COLOR": "1"}, ["--report=json"]),
    "again": ({"NO_COLOR": "1"}, []),
}


def environment(home: Path, binary: bool) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GENG_") and k not in ("NO_COLOR", "FORCE_COLOR")}
    env["PATH"] = f"{run.devbox_bin()}{os.pathsep}{env.get('PATH', '')}"
    env["GENG_STD"] = str(REPO / "std")
    env["GENG_BIN"] = str(FORK / "geng")
    env["GENG_HOME"] = str(run.geng_home(home))
    if binary:
        env["GENG_FRONT"] = "binary"
    return env


def in_order(text: str) -> str:
    """The Haskell writes a dependency's modules in the order its threads
    finished; the recordings have them by name, as the plain report does."""
    if '"dependency":' not in text:
        return text
    found = json.loads(text)
    found.get("errors", []).sort(key=lambda module: module["name"])
    return json.dumps(found, separators=(",", ":"), ensure_ascii=False) + ("\n" if text.endswith("\n") else "")


def warm(binary: bool) -> Path:
    """A home that `core` is compiled in, which every case starts from a copy
    of: compiling it is most of a small build, and no case is about it."""
    work = WORK / ("binary" if binary else "geng") / "warm"
    shutil.rmtree(work, ignore_errors=True)
    (work / "project" / "src").mkdir(parents=True)
    (work / "project" / "geng.toml").write_text(refusals.application())
    (work / "project" / "src" / "Main.geng").write_text(refusals.MAIN.format(name="Main"))
    subprocess.run(
        [str(FORK / ("app-node" if binary else "app")), "make", "Main", refusals.NULL],
        cwd=work / "project", env=environment(work / "home", binary), check=True, capture_output=True, timeout=600,
    )
    return work / "home"


def published(case: refusals.Refusal, work: Path) -> dict[str, str]:
    """Each dependency in a repository of its own, tagged with its version,
    and the environment in which its name's https URL is that repository. The
    project says where none of them is, so it reaches them by version."""
    env = {**os.environ, "GIT_CONFIG_GLOBAL": str(work / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1"}
    config = "[user]\n\tname = reports.py\n\temail = reports.py@example.com\n"
    for name in sorted({path.split("/")[0] for path in case.files} - {"project"}):
        config += f'[url "file://{work / f"{name}.git"}"]\n\tinsteadOf = https://example.com/refused/{name}\n'
    (work / "gitconfig").write_text(config)
    for name in sorted({path.split("/")[0] for path in case.files} - {"project"}):
        for git in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "1.0.0"], ["tag", "v1.0.0"], ["clone", "-q", "--bare", ".", str(work / f"{name}.git")]):
            subprocess.run(["git", *git], cwd=work / name, env=env, check=True, capture_output=True)
        shutil.rmtree(work / name)
    manifest = work / "project" / "geng.toml"
    manifest.write_text(manifest.read_text().split("\n[sources]")[0] + "\n")
    return {k: env[k] for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")}


def sample() -> list[refusals.Refusal]:
    """A reject case of each title whose project is its `Main` alone, the
    first by name, for the forms the corpus does not record."""
    found = {}
    for case in sorted(run.CORPUS.glob("reject/*/case.json")):
        where = case.parent
        meta = json.loads(case.read_text())
        plain = where / "expected.txt"
        if [p.name for p in where.glob("**/*.geng")] != ["Main.geng"] or (where / "geng.toml").exists() or not plain.exists():
            continue
        if meta.keys() & {"packages", "dependencies", "build-env", "application"}:
            continue
        title = re.match(r"-- (.*?) -+", plain.read_text())
        if title and title.group(1) not in found:
            files = {"project/geng.toml": refusals.application(), "project/src/Main.geng": next(where.glob("**/Main.geng")).read_text()}
            found[title.group(1)] = refusals.Refusal(f"corpus-{where.name}", files, ["make", "Main", refusals.NULL])
    return list(found.values())


def answer(case: refusals.Refusal, binary: bool, home: Path) -> str:
    work = WORK / ("binary" if binary else "geng") / case.name
    shutil.rmtree(work, ignore_errors=True)
    for path, text in case.files.items():
        (work / path).parent.mkdir(parents=True, exist_ok=True)
        (work / path).write_text(text)
    # The project and what is beside it are one repository, so a package there
    # is the project's own and its files are named by their paths (Dnene126),
    # wherever this checkout is.
    subprocess.run(["git", "init", "-q"], cwd=work, check=True, capture_output=True)
    git = published(case, work) if case.versioned else {}
    app = FORK / ("app-node" if binary else "app")
    out = []
    for form, (colors, more) in FORMS.items():
        if case.name.startswith("corpus-") and form in ("plain", "again"):
            continue
        if form != "again":  # each form with `core` alone compiled, and the last from what `json` left
            shutil.rmtree(work / "home", ignore_errors=True)
            shutil.copytree(home, work / "home", symlinks=True)
            shutil.rmtree(work / "project" / ".geng", ignore_errors=True)
        elif case.retarget:
            manifest = work / "lib" / "geng.toml"
            manifest.write_text(re.sub(r"(?m)^target = .*$", lambda _: f"target = {json.dumps(case.retarget['target'])}", manifest.read_text()))
        env = {**environment(work / "home", binary), **case.env, **git, **colors}
        done = subprocess.run(
            ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", str(app), *case.args, *more],
            cwd=work / "project", env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600,
        )
        for what, text in (("output", done.stdout), ("error", done.stderr)):
            if form == "json" and text.startswith("{"):
                text = in_order(text)
            text = placed(text, work)
            out.append(f"=== {form} {what}{f', exit {done.returncode}' if what == 'output' else ''}\n{text}\n")
    return "".join(out)


def printed(family: Path) -> str:
    """What a family's program prints, built for node."""
    work = WORK / "errors" / family.name
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(family / "src", work / "src")
    names = ("front", "solve", "core-wire")
    (work / "geng.toml").write_text(
        '[application]\ngeng = "0.1.0 <= v"\nruntime = "node"\n\n[dependencies]\n'
        + "".join(f'"github.com/geng-language/{n}" = "{VERSIONS}"\n' for n in names)
        + "\n[sources]\n"
        + "".join(f'"github.com/geng-language/{n}" = {{ path = "{REPO / "internal" / n}" }}\n' for n in names)
    )
    env = environment(work / "home", False)
    built = subprocess.run(
        ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", str(FORK / "app"), "make", "Main", "--output=reports"],
        cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1200,
    )
    if built.returncode != 0:
        return f"did not build:\n{built.stdout}{built.stderr}"
    # the values are one array, which node's own stack is too short for
    ran = subprocess.run(["sh", "-c", 'ulimit -s 1048576; exec node --stack-size=60000 ./reports'], cwd=work, env=env, capture_output=True, timeout=600)
    text = ran.stdout.decode().replace("\x1b", "\\e")
    return text if ran.returncode == 0 else f"exited {ran.returncode}:\n{ran.stderr.decode()[-2000:]}"


PASSES = ["array-transient", "inplace-affine-elements", "drop-builder", "append-loop-entry", "fold-captured-row", "update-in-place"]
PASS_REPORTS = [
    "GENG_INLINE_REPORT", "GENG_INPLACE_REPORT", "GENG_DROP_REPORT", "GENG_APPEND_REPORT",
    "GENG_FOLDSPEC_CENSUS", "GENG_TRANSIENT_CENSUS", "GENG_ARRAYTR_CENSUS", "GENG_FLOATIN_CENSUS",
]  # fmt: skip


@dataclass
class Named:
    name: str


def reported(named: Named, home: Path) -> str:
    """The lines of each report that are of the case's own module: those of
    `core` move with code no case is about."""
    work = WORK / "passes" / named.name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    shutil.copytree(home, work / "home", symlinks=True)
    target = run.TARGETS["geng-hs"]
    case = next(c for c in run.load_cases(["accept"]) if c.name == named.name)
    ws = run.Workspace(target, 0, root=work)
    ws.stage(case)
    passes = run.NATIVE_PASSES.replace("transient,", "transient,arraytr,")
    env = {r: str(work / r) for r in PASS_REPORTS} | {"GENG_CORE_PASSES": passes, "GENG_HOME": str(work / "home")}
    done = ws.compile(case.entry_module, str(work / "out.js"), 600, env).proc
    if done.returncode != 0:
        return f"did not build:\n{done.stdout}{done.stderr}"
    out = []
    for report in PASS_REPORTS:
        lines = (work / report).read_text().splitlines() if (work / report).exists() else []
        own = [line for line in lines if case.root_module in line.split("\t")[:2]]
        out.append(f"=== {report}\n" + "".join(line + "\n" for line in own))
    return "".join(out)


def blocks(text: str) -> dict[str, str]:
    return dict(re.findall(r"^=== (\d+ \w+)\n(.*?)(?=^=== \d+ \w+\n|\Z)", text, re.S | re.M))


def check_errors(families: list[Path], record: bool) -> int:
    failed = 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for family, got in zip(families, pool.map(printed, families)):
            file = family / "expected.txt"
            if record:
                file.write_text(got)
                continue
            want = file.read_text()
            if want == got:
                print(f"ok   {family.name}: {len(blocks(want)) // 4} errors' reports")
                continue
            failed += 1
            w, g = blocks(want), blocks(got)
            differ = [k for k in w | g if w.get(k) != g.get(k)]
            print(f"FAIL {family.name}: {len(differ)} of {len(w)} parts differ" if g else f"FAIL {family.name}: {got[:2000]}")
            for k in differ[:3] if g else []:
                sys.stdout.writelines(difflib.unified_diff(w.get(k, "").splitlines(True), g.get(k, "").splitlines(True), f"{k}, recorded", "this build"))
    return failed


def placed(text: str, work: Path) -> str:
    """`text` with the case's directory and the repository's named and not
    written, wherever a title was cut to go on at the next line: how long the
    path of a checkout is must not be in a recording."""
    manifest = "\n?".join(map(re.escape, f"{work}/repo/geng.toml"))
    text = re.sub(manifest, "<case>/repo/geng.toml", text)
    return text.replace(str(work), "<case>").replace(str(REPO), "<repo>").replace("\x1b", "\\e")


def packaged(case: package_cases.PackageCase, binary: bool, home: Path) -> str:
    work = WORK / ("binary" if binary else "geng") / "packages" / case.name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    shutil.copytree(home, work / "home", symlinks=True)
    capped = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G"]
    text = package_cases.answer(case, work, FORK / ("app-node" if binary else "app"), environment(work / "home", binary), capped)
    return placed(text, work)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-f", "--filter", default="")
    p.add_argument("-j", "--jobs", type=int, default=6)
    p.add_argument("--record", action="store_true", help="write the recordings from this build")
    p.add_argument("--binary", action="store_true", help="run the front end in Haskell")
    args = p.parse_args()
    home = warm(args.binary)
    failed = 0
    kinds = {"refusals": (refusals.every() + sample(), answer), "packages": (package_cases.cases(), packaged)}
    if not args.binary:
        kinds["passes"] = ([Named(n) for n in PASSES], lambda case, _, home: reported(case, home))
    for kind, (every, run_one) in kinds.items():
        cases = [c for c in every if args.filter in f"{kind}/{c.name}"]
        RECORDED[kind].mkdir(parents=True, exist_ok=True)
        differ = 0
        if not args.filter:
            for extra in sorted({q.stem for q in RECORDED[kind].glob("*.txt")} - {c.name for c in every}):
                print(f"FAIL {kind}/{extra}: recorded, and no case")
                failed += 1
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            for case, got in zip(cases, pool.map(lambda c: run_one(c, args.binary, home), cases)):
                file = RECORDED[kind] / f"{case.name}.txt"
                if args.record:
                    file.write_text(got)
                    continue
                want = file.read_text() if file.exists() else ""
                if want != got:
                    differ += 1
                    print(f"FAIL {kind}/{case.name}")
                    sys.stdout.writelines(difflib.unified_diff(want.splitlines(True), got.splitlines(True), "recorded", "this build"))
        print(f"{len(cases)} {kind}: " + ("recorded" if args.record else f"{len(cases) - differ} as recorded, {differ} not"))
        failed += differ
    if not args.binary:
        families = [f for f in sorted(ERRORS.glob("*")) if args.filter in f"errors/{f.name}"]
        failed += check_errors(families, args.record)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
