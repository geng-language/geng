#!/usr/bin/env python3
"""The refinement checker's conditions, held to `corpus/refine/`. `docs/m4-refine.md` §RF19.

    ./harness/refine.py                  # every case
    ./harness/refine.py -f callbacks -v  # the cases whose name contains "callbacks", with diffs
    ./harness/refine.py --show results   # print a case's report as it is now
    ./harness/refine.py --show-errors results  # and its errors

Each `corpus/refine/<case>/` is an application's `src/`, `Main` its root, and an
authored `expected.txt` (D68): one line a goal, the module, the definition, where,
what is required as written, and the outcome. The case is built with the fork's
`geng make` on node, which runs the checker between two runs of the compiler
binary (D833, `Terminal.Refine`), with two variables: `GENG_REFINE_REPORT`,
which has the CLI write every goal's line, proved or not; and
`GENG_UNCHECKED_REFINEMENTS`, which lets a case written to be refused build
anyway, so that its report is there to compare (D825). The report must equal
`expected.txt` byte for byte.

A case with a `checks-core` file is built with `GENG_REFINE_CORE` as well, so
its report holds every goal `core` raises (§RF27, D845), which a build does
not check when its `core` is the one proved; its `errors.txt` must be empty,
since `core` is held to every goal proved. **When such a case passes, the
fingerprint of the `core` it proved is written to the fork's `core-proved`**,
beside the `geng` binary that reads it (review-2026-11-21 R16,
`m4-refine-wrap.md` §WR94): a build whose `core` is not named there checks
`core`'s goals itself. The binary writes the fingerprint to the file
`GENG_CORE_FINGERPRINT` names. A changed `core-proved` is committed with the
change to `core` that moved it. The `core` case runs before the rest, so that
after an edit to `core` the others are built against a `core` it has just
proved rather than checking `core` again, which would put its goals in their
reports.

A third, `GENG_REFINE_ERRORS`, has the CLI write the errors the goals that
are not proved would refuse the program with, without colour (§RF26, D811),
and those must equal the case's `errors.txt`. The case's `src/` is copied into
the work directory, so an error's header names `src/Main.geng` as an
application's would.

Builds go to `.harness-work/refine/<case>/`, with a `GENG_HOME` of the gate's
own so a user's cache is not touched, shared by the cases so `core` is built once.

**The semver cases** (§RF29, D855). Each `corpus/refine/semver/<case>/` is two
versions of a package's one module, `old.geng` and `new.geng`. The old one is
committed to a git repository and tagged `v1.0.0`, which git is told to fetch
`https://example.com/refined` from (an `insteadOf` prefix, which the `.git`
URL matches too), and the new one is the working copy.
`geng package diff 1.0.0` there must print the case's `expected.txt`, and
`geng package bump`, with no input, the first line of its `versions.txt`. Then
the working copy is committed as 1.0.1, a PATCH, and tagged, and
`geng package validate` must print the rest, which is a refusal unless the
case is one. The repository git fetches from is a bare clone holding only
1.0.0, so that 1.0.1 is not taken for a version already published. Each case
has a cache of its own, since the package cache keeps a version's clone by its
number. `old/` and `new/` hold modules only that version has, and `name.txt`
the package's name when it is not `example.com/refined`: only a first-party
package may declare a class (`m4-self-host.md` §SH69).
package may declare a class (`releasing.md` §RL23). `unexposed.txt` names
modules of `src/`, `old/` or `new/` the package does not expose, one a line
(`m4-test-gaps.md` §TG6.14, Dgmk138).

**The package cases** (§RF30, D858–D861). Each `corpus/refine/package/<case>/`
is a package's one module, `Refined.geng`, and an application's `Main.geng`
that lists the package by path. The package is committed, tagged `v1.0.0` and
published as the semver cases' is. `expected.txt` holds four commands' output:
`geng make` in the package, `geng package validate` there as a first release,
`geng make Main` in the application, which is beside the package's repository,
and `geng make Main` in the same application inside it, where the package is
the application's own code (workspaces.md Dnene126). The progress lines a build prints are
dropped, each line kept from its last carriage return, and the work directory
is written `<work>` wherever it shows.

**The bootstrap step** (review-2026-11-21 R13). `GENG_BOOTSTRAP` lets the
front end's first build through `build_front_end.sh` unchecked, and nothing
else: `power-bases`, a refused case, is built with it set, to `1` and to the
fork's own directory, and must be refused both times.

**Each case as a package** (`as_package.py`, `m4-test-gaps.md` §TG6.11). Each
case is also made a package, `Main` its one exposed module, renamed and
documented as a package's rules ask, and `geng package validate` there must
refuse exactly when `geng make` there does, with the same errors, which must
be the case's `errors.txt`'s headers. A case that uses `Debug` is skipped and
says so.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import as_package

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CORPUS = REPO / "corpus" / "refine"
FORK = REPO / "compiler"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
WORK = REPO / ".harness-work" / "refine"

MANIFEST = """[application]
geng = "0.1.0 <= v"
runtime = "node"
source-directories = ["{src}"]

[dependencies]
"""


def standard_library(case: Path, work: Path) -> Path:
    """The standard library a case is built with: the repository's, or for a
    case with a `std` of its own, one in its work directory holding the
    case's packages beside the repository's. Only a standard package may
    write `@trusted` (corpus/refine/trusted, m4-lemmas.md §LM13, Dbee8)."""
    own = case / "std"
    if not own.is_dir():
        return REPO / "std"
    std = work / "std"
    shutil.rmtree(std, ignore_errors=True)
    std.mkdir(parents=True)
    for package in (REPO / "std").iterdir():
        (std / package.name).symlink_to(package)
    for package in own.iterdir():
        shutil.copytree(package, std / package.name)
    return std


def env(work: Path, with_core: bool = False, explain: bool = False, std: Path = REPO / "std") -> dict[str, str]:
    e = dict(os.environ)
    if with_core:
        e["GENG_REFINE_CORE"] = "1"
        e["GENG_CORE_FINGERPRINT"] = str(work / "core-fingerprint")
    # A case with an `explain` file has its errors say where a fact about each
    # goal was let go of (m4-investigate.md I5).
    if explain:
        e["GENG_REFINE_EXPLAIN"] = "1"
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_STD"] = str(std)
    e["GENG_HOME"] = str(WORK / "home")
    e["NO_COLOR"] = "1"
    e["GENG_UNCHECKED_REFINEMENTS"] = "1"
    e["GENG_REFINE_REPORT"] = str(work / "report.txt")
    e["GENG_REFINE_ERRORS"] = str(work / "errors.txt")
    e["GENG_REFINE_JSON"] = str(work / "report.json")
    return e


CORE_PROVED = FORK / "core-proved"


def record_core(printed: Path) -> str:
    """The fork's `core-proved` made to name the `core` the case just proved,
    and what changed, or "" when it already did (R16)."""
    if not printed.exists():
        raise RuntimeError(f"the build wrote no {printed.name}: is the fork's binary older than R16?")
    fingerprint = printed.read_text().strip()
    text = (
        "# The fingerprint of the core harness/refine.py's core case last proved\n"
        "# (geng-lang review-2026-11-21 R16, m4-refine-wrap.md §WR94). A build\n"
        "# whose core is not this one checks core's goals itself.\n"
        f"{fingerprint}\n"
    )
    if CORE_PROVED.exists() and CORE_PROVED.read_text() == text:
        return ""
    CORE_PROVED.write_text(text)
    return f"recorded core {fingerprint} in {CORE_PROVED.relative_to(REPO)}: commit it with the fork"


def report(case: Path) -> tuple[str | None, str]:
    """The case's report and its errors, or None and why they could not be had."""
    work = WORK / case.name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    shutil.copytree(case / "src", work / "src")
    (work / "geng.toml").write_text(MANIFEST.format(src="src"))
    proc = subprocess.run(
        [str(FORK / "app"), "make", "Main", "--output=app"],
        cwd=work,
        env=env(work, (case / "checks-core").exists(), (case / "explain").exists(), standard_library(case, work)),
        capture_output=True,
        timeout=600,
    )
    if proc.returncode != 0:
        return None, (proc.stdout + proc.stderr).decode("utf-8", "replace")
    out = work / "report.txt"
    errors = work / "errors.txt"
    if not out.exists():
        return None, "the build wrote no report"
    if not errors.exists():
        return None, "the build wrote no errors file"
    return out.read_text(), errors.read_text()


def refusing(document: str) -> set[tuple]:
    """The goals a report refuses outside `core`, each by where it is and what
    it is about."""
    return {
        (g["package"], g["module"], g["definition"], g["span"]["start"]["row"], g["span"]["start"]["col"], g["about"]["text"], g["verdict"])
        for g in json.loads(document)["goals"]
        if g["refuses"] and g["package"] != "core"
    }


def every_module(case: Path) -> str | None:
    """The case's `report.json` built with `GENG_REFINE_EVERY_MODULE=1`, which
    stages and walks every module, or None when it does not build. A default
    build walks only what the binary decides owes a check; review-2026-11-21
    §8.2 holds that decision to walking everything: the refusals outside
    `core` must be the same (R3 was an alias whose elements alone were
    refined, which the binary never staged)."""
    work = WORK / "every" / case.name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    shutil.copytree(case / "src", work / "src")
    (work / "geng.toml").write_text(MANIFEST.format(src="src"))
    e = env(work, (case / "checks-core").exists(), (case / "explain").exists(), standard_library(case, work))
    e["GENG_REFINE_EVERY_MODULE"] = "1"
    proc = subprocess.run(
        [str(FORK / "app"), "make", "Main", "--output=out.js"],
        cwd=work,
        env=e,
        capture_output=True,
        timeout=600,
    )
    report_json = work / "report.json"
    if proc.returncode != 0 or not report_json.exists():
        return None
    return report_json.read_text()


def bootstrap_refused() -> str | None:
    """`GENG_BOOTSTRAP` lets only the front end's first build through
    unchecked (review-2026-11-21 R13): `power-bases`, which is refused, built
    with it set to `1` and to the fork's own directory, from the case's, must
    be refused both times. None if it is, else what happened."""
    case = CORPUS / "power-bases"
    work = WORK / "bootstrap"
    for value in ("1", str(FORK)):
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        shutil.copytree(case / "src", work / "src")
        (work / "geng.toml").write_text(MANIFEST.format(src="src"))
        e = env(work)
        e.pop("GENG_UNCHECKED_REFINEMENTS", None)
        e["GENG_BOOTSTRAP"] = value
        proc = subprocess.run(
            [str(FORK / "app"), "make", "Main", "--output=out.js"],
            cwd=work,
            env=e,
            capture_output=True,
            timeout=600,
        )
        if proc.returncode == 0:
            return f"built with GENG_BOOTSTRAP={value}"
        if b"CANNOT SHOW A REFINEMENT" not in proc.stdout + proc.stderr:
            return f"failed with GENG_BOOTSTRAP={value}, but not refused by the checker"
    return None


SEMVER = CORPUS / "semver"

PACKAGE = """[package]
name = "example.com/refined"
version = "1.0.0"
summary = "A semver case"
license = "BSD-3-Clause"
geng = "0.1.0 <= v"

[platform]
runtime = "any"

[modules]
exposed = ["Refined"]
"""


def semver_env(work: Path) -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GENG_BIN"] = str(FORK / "geng")
    e["GENG_STD"] = str(REPO / "std")
    e["NO_COLOR"] = "1"
    e["XDG_CACHE_HOME"] = str(work / "cache")
    e["GIT_CONFIG_GLOBAL"] = str(work / "gitconfig")
    e["GIT_CONFIG_NOSYSTEM"] = "1"
    for name in ("GENG_REFINE_STAGE", "GENG_REFINE_VERDICTS", "GENG_UNCHECKED_REFINEMENTS"):
        e.pop(name, None)
    return e


def semver(
    case: Path, queries: Path | None = None, root: Path = WORK, inherited: dict[str, str] | None = None
) -> tuple[str | None, str]:
    """`geng package diff`'s output for the case and `bump`'s, or None and why.
    The case is built under `root`, which the oracle gives its own: run beside
    this gate, it would otherwise share a directory with it. `inherited` is
    set in the environment every command inherits (`leftover_handoffs`)."""
    work = root / "semver" / case.name
    shutil.rmtree(work, ignore_errors=True)
    repo = work / "repo"
    (repo / "src").mkdir(parents=True)
    package = PACKAGE
    if (case / "platform.txt").exists():
        # a case whose package declares its targets (geng-doc.md Dgmk48)
        package = package.replace('runtime = "any"\n', (case / "platform.txt").read_text())
    # a case that declares classes, which only a first-party package may
    name = (case / "name.txt").read_text().strip() if (case / "name.txt").exists() else "example.com/refined"
    package = package.replace('"example.com/refined"', json.dumps(name))
    (repo / "geng.toml").write_text(package)
    (repo / ".gitignore").write_text(".geng/\ngeng.lock\n")
    # modules the package has and does not expose (Dgmk138)
    unexposed = set((case / "unexposed.txt").read_text().split()) if (case / "unexposed.txt").exists() else set()
    if (case / "src").is_dir():
        # modules both versions have beside `Refined`, exposed too, since a
        # package compiles only what its exposed modules reach
        shutil.copytree(case / "src", repo / "src", dirs_exist_ok=True)
        shared = sorted(p.stem for p in (case / "src").glob("*.geng") if p.stem not in unexposed)
        package = package.replace('exposed = ["Refined"]', "exposed = " + json.dumps(["Refined", *shared]))
        (repo / "geng.toml").write_text(package)

    def version(which: str) -> None:
        # modules only this version has, exposed as well (`old/`, `new/`)
        if (case / "old").is_dir() or (case / "new").is_dir():
            for stale in repo.glob("src/*.geng"):
                if not (case / "src" / stale.name).exists():
                    stale.unlink()
            if (case / which).is_dir():
                shutil.copytree(case / which, repo / "src", dirs_exist_ok=True)
            exposed = sorted({"Refined", *(p.stem for p in (repo / "src").glob("*.geng"))} - unexposed)
            (repo / "geng.toml").write_text(re.sub(r"(?m)^exposed = .*$", lambda _: "exposed = " + json.dumps(exposed), package))
        shutil.copy(case / f"{which}.geng", repo / "src" / "Refined.geng")

    version("old")
    e = semver_env(work)
    e.update(inherited or {})
    (work / "gitconfig").write_text(
        f'[url "file://{work / "published.git"}"]\n\tinsteadOf = https://{name}\n'
        "[user]\n\tname = refine.py\n\temail = refine.py@example.com\n"
    )
    for git in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "1.0.0"], ["tag", "v1.0.0"]):
        subprocess.run(["git", *git], cwd=repo, env=e, check=True, capture_output=True)
    if (case / "published.txt").exists():
        # versions published after it, a tag a line (Dnene225)
        for tag in (case / "published.txt").read_text().split():
            subprocess.run(["git", "tag", tag], cwd=repo, env=e, check=True, capture_output=True)
    subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(work / "published.git")], env=e, check=True, capture_output=True)
    version("new")
    if queries is not None:
        e["GENG_REFINE_QUERIES"] = str(queries)
    def geng(*command: str, refusing: bool = False) -> str:
        try:
            proc = subprocess.run(
                [str(FORK / ("app-node" if e.get("GENG_FRONT") == "binary" else "app")), *command],
                cwd=repo,
                env=e,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=600,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"geng {' '.join(command)} did not finish in 600 seconds")
        text = (proc.stdout + proc.stderr).decode("utf-8", "replace")
        if proc.returncode != 0 and not refusing:
            raise RuntimeError(f"geng {' '.join(command)} exited {proc.returncode}:\n{text}")
        return text

    try:
        diff = geng("package", "diff", "1.0.0")
        e.pop("GENG_REFINE_QUERIES", None)
        # a refusal is an answer too, compared like any other (debug-added)
        bump = geng("package", "bump", refusing=True)
        toml = repo / "geng.toml"
        toml.write_text(re.sub(r'(?m)^version = ".*"$', 'version = "1.0.1"', toml.read_text()))
        (repo / "README.md").write_text("# Refined\n\n" + "A semver case of the refinement checker's gate. " * 8 + "\n")
        (repo / "LICENSE").write_text("BSD-3-Clause\n")
        for git in (["add", "-A"], ["commit", "-qm", "1.0.1"], ["tag", "v1.0.1"]):
            subprocess.run(["git", *git], cwd=repo, env=e, check=True, capture_output=True)
        validate = geng("package", "validate", refusing=True)
    except RuntimeError as failed:
        return None, str(failed)
    return diff, bump + validate


UNPROVED = CORPUS / "core-unproved"
BROKEN_FIND_INDEX = (
    "findIndex fn array =\n    findIndexHelp fn array 0 (unsafeLength array)\n",
    "findIndex fn array =\n    unsafeLength array\n",
)


def unproved_core() -> str | None:
    """What is wrong with how a build treats a `core` the gate did not prove,
    or None (review-2026-11-21 R16, `m4-refine-wrap.md` §WR94): a copy of
    `core` whose `Array.findIndex` answers past the end under its unchanged
    contract is not in the fork's `core-proved`, so `core-unproved/Main.geng`,
    which trusts that contract, must be refused at `findIndex`'s result; and
    the same program against the `core` the record names must build, with its
    one goal and none of `core`'s."""
    work = WORK / "core-unproved"
    shutil.rmtree(work, ignore_errors=True)
    # A standard library of its own, holding the broken copy of `core` alone
    # (`releasing.md` §RL15).
    copy = work / "std" / "core"
    shutil.copytree(REPO / "std" / "core", copy, ignore=shutil.ignore_patterns(".git", ".gren", ".geng", ".devbox"))
    array = copy / "src" / "Array.geng"
    text = array.read_text()
    if text.count(BROKEN_FIND_INDEX[0]) != 1:
        return "Array.findIndex's body is not the one this check breaks; update BROKEN_FIND_INDEX"
    array.write_text(text.replace(*BROKEN_FIND_INDEX))
    results = {}
    for label, core in (("copy", copy), ("proved", REPO / "std" / "core")):
        app = work / label
        (app / "src").mkdir(parents=True)
        shutil.copy(UNPROVED / "Main.geng", app / "src" / "Main.geng")
        (app / "geng.toml").write_text(MANIFEST.format(src="src"))
        e = env(app)
        e.pop("GENG_UNCHECKED_REFINEMENTS")
        e["GENG_STD"] = str(core.parent if label == "copy" else REPO / "std")
        proc = subprocess.run(
            [str(FORK / "app"), "make", "Main", "--output=/dev/null"],
            cwd=app,
            env=e,
            capture_output=True,
            timeout=600,
        )
        report = app / "report.txt"
        results[label] = (proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", "replace"), report.read_text() if report.exists() else "")
    code, out, _ = results["copy"]
    if code == 0 or "`findIndex` promises this of its result" not in out:
        return "the copy of core with findIndex broken was not refused at findIndex's result"
    code, out, report = results["proved"]
    if code != 0:
        return "the program does not build against the proved core:\n" + out
    if len(report.splitlines()) != 1:
        return f"against the proved core the report has {len(report.splitlines())} goals, not the program's one: is core-proved current?"
    return None


def leftover_handoffs(case: Path) -> str | None:
    """Why `geng package diff` and `bump` answered otherwise with the variables
    the CLI hands the binary between a check's two runs left in the
    environment it inherits, or None (review-2026-11-21 §8.6). A leftover
    `GENG_REFINE_VERDICTS` had the binary's first run skip staging the values
    to compare and read the leftover file as the verdicts; the CLI now hands
    each one it does not set to the binary empty (`Main.handOffVariables`)."""
    work = WORK / "leftover"
    work.mkdir(parents=True, exist_ok=True)
    verdicts = work / "verdicts"
    verdicts.write_text("")
    facts = work / "facts"
    facts.mkdir(exist_ok=True)
    inherited = {
        "GENG_REFINE_VERDICTS": str(verdicts),
        "GENG_REFINE_CHECKED": "1",
        "GENG_REFINE_HOLD": "1",
        "GENG_OWN_FACTS": str(facts),
    }
    diff, bump = semver(case, root=work, inherited=inherited)
    if diff is None:
        return bump.splitlines()[0] if bump else "failed"
    wrong = [f for f, got in (("expected.txt", diff), ("versions.txt", bump)) if got != (case / f).read_text()]
    return ", ".join(f"{f} differs" for f in wrong) or None


PACKAGES = CORPUS / "package"

APPLICATION = """[application]
geng = "0.1.0 <= v"
runtime = "node"

[dependencies]
"example.com/refined" = "1.0.0 <= v < 2.0.0"

[sources]
"example.com/refined" = { path = "../repo" }
"""


def package(case: Path, queries: Path | None = None, root: Path = WORK) -> tuple[str | None, str]:
    """The four commands' output for a package case, or None and why, built
    under `root` as `semver`'s is."""
    work = root / "package" / case.name
    shutil.rmtree(work, ignore_errors=True)
    repo = work / "repo"
    app = work / "app"
    (repo / "src").mkdir(parents=True)
    (app / "src").mkdir(parents=True)
    (repo / "geng.toml").write_text(PACKAGE.replace('"A semver case"', '"A package case"'))
    (repo / ".gitignore").write_text(".geng/\ngeng.lock\n")
    (repo / "README.md").write_text("# Refined\n\n" + "A package case of the refinement checker's gate. " * 8 + "\n")
    (repo / "LICENSE").write_text("BSD-3-Clause\n")
    shutil.copy(case / "Refined.geng", repo / "src" / "Refined.geng")
    (app / "geng.toml").write_text(APPLICATION)
    shutil.copy(case / "Main.geng", app / "src" / "Main.geng")
    e = semver_env(work)
    (work / "gitconfig").write_text(
        f'[url "file://{work / "published.git"}"]\n\tinsteadOf = https://example.com/refined\n'
        "[user]\n\tname = refine.py\n\temail = refine.py@example.com\n"
    )
    for git in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "1.0.0"], ["tag", "v1.0.0"]):
        subprocess.run(["git", *git], cwd=repo, env=e, check=True, capture_output=True)
    subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(work / "published.git")], env=e, check=True, capture_output=True)

    def geng(where: Path, *command: str, extra: dict[str, str] | None = None) -> str:
        proc = subprocess.run(
            [str(FORK / "app"), *command],
            cwd=where,
            env={**e, **(extra or {})},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=600,
        )
        text = (proc.stdout + proc.stderr).decode("utf-8", "replace")
        # A progress line is rewritten in place: keep what is after its last return.
        text = "\n".join(line.split("\r")[-1].rstrip() for line in text.split("\n"))
        text = re.sub(r"(?m)^Compiling \.\.\.$\n?", "", text).replace(str(work), "<work>").strip("\n") + "\n"
        return f"exit {'0' if proc.returncode == 0 else 'non-zero'}\n{text}"

    try:
        made = geng(repo, "make", extra={"GENG_REFINE_QUERIES": str(queries)} if queries else None)
        validated = geng(repo, "package", "validate")
        # The switch that lets a build through with a goal not proved does
        # not let a version through validate (review-2026-11-21 R15): the
        # answer is the same with it set.
        unchecked = geng(repo, "package", "validate", extra={"GENG_UNCHECKED_REFINEMENTS": "1"})
        if unchecked != validated:
            return None, "package validate answered otherwise with GENG_UNCHECKED_REFINEMENTS set:\n" + unchecked
        # The application's own questions too: a case whose package has no
        # goals of its own asks everything here (corpus/refine/package/boundary).
        application = geng(
            app,
            "make",
            "Main",
            "--output=/dev/null",
            extra={"GENG_REFINE_QUERIES": str(queries.with_name(queries.stem + "-app.smt2"))} if queries else None,
        )
        # The same application inside the package's repository, where the
        # package is its own code and its errors read as the application's
        # (workspaces.md Dnene126): the package is a repository of its own
        # beside `app`, which is why the row above has the dependency line.
        own = repo / "app"
        (own / "src").mkdir(parents=True)
        (own / "geng.toml").write_text(APPLICATION.replace('path = "../repo"', 'path = ".."'))
        shutil.copy(case / "Main.geng", own / "src" / "Main.geng")
        owned = geng(own, "make", "Main", "--output=/dev/null")
    except (subprocess.SubprocessError, OSError) as failed:
        return None, str(failed)
    return (
        f"== geng make, in the package\n{made}\n"
        f"== geng package validate, a first release\n{validated}\n"
        f"== geng make Main, in an application that lists it\n{application}\n"
        f"== geng make Main, in an application in the package's repository\n{owned}"
    ), ""


CHECKS = CORPUS / "checks"


def checks(case: Path) -> tuple[str | None, str]:
    """`geng report proofs Main` in a checks case's `app` (m4-proof-report.md PR15,
    Dnene34), its text with the exit status, and `--json` and `--html` held
    to being written: the JSON parses with its totals, and the page has the
    data in place of its placeholder. A `baseline.tsv` in the case is the
    list `--baseline` holds the run to. None and why, when it could not run."""
    work = WORK / "checks" / case.name
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(case, work)
    # the case is a repository of its own, so that its program is named
    # after it and a package beside the application is the program's own
    subprocess.run(["git", "init", "-q"], cwd=work, check=True, capture_output=True)
    app = work / "app"
    e = env(work)
    e.pop("GENG_UNCHECKED_REFINEMENTS", None)
    e.pop("GENG_REFINE_REPORT", None)
    e.pop("GENG_REFINE_ERRORS", None)
    command = [str(FORK / "app"), "report", "proofs", "Main", "--json", "out.json", "--html", "page"]
    if (work / "baseline.tsv").exists():
        command += ["--baseline", "../baseline.tsv"]
    try:
        proc = subprocess.run(command, cwd=app, env=e, stdin=subprocess.DEVNULL, capture_output=True, timeout=600)
    except (subprocess.SubprocessError, OSError) as failed:
        return None, str(failed)
    text = (proc.stdout + proc.stderr).decode("utf-8", "replace")
    text = "\n".join(line.split("\r")[-1].rstrip() for line in text.split("\n"))
    text = re.sub(r"(?m)^(Compiling \.\.\.|Success! Compiled \d+ modules?\.)$\n?", "", text).replace(str(work), "<work>").strip("\n") + "\n"
    problems = []
    try:
        data = json.loads((app / "out.json").read_text())
        if "totals" not in data:
            problems.append("out.json has no totals")
    except (OSError, ValueError) as bad:
        problems.append(f"out.json: {bad}")
    page = app / "page" / "index.html"
    if not page.exists() or "/*DATA*/null" in page.read_text():
        problems.append("the page was not written with its data")
    if problems:
        if proc.returncode != 0 and not (app / "out.json").exists():
            # a program that does not compile has no report to write
            # (PR18): its errors and the status are the case's output
            return f"exit non-zero\n{text}", ""
        return None, "; ".join(problems) + "\n" + text
    return f"exit {'0' if proc.returncode == 0 else 'non-zero'}\n{text}", ""


def checks_cases() -> list[Path]:
    return sorted(p for p in CHECKS.iterdir() if (p / "app").is_dir()) if CHECKS.is_dir() else []


def package_cases() -> list[Path]:
    return sorted(p for p in PACKAGES.iterdir() if (p / "Refined.geng").exists()) if PACKAGES.is_dir() else []


def semver_cases() -> list[Path]:
    return sorted(p for p in SEMVER.iterdir() if (p / "old.geng").exists()) if SEMVER.is_dir() else []


def json_disagrees(text: str, document: str) -> list[str]:
    """Where the JSON report (`GENG_REFINE_JSON`, `m4-refine-wrap.md` §WR10)
    says something the line report does not: it parses, is version 1, and has
    one goal for each line, in order, whose module, definition, position, about,
    predicate and outcome render to that line, a refutation's values in order."""
    try:
        doc = json.loads(document)
    except json.JSONDecodeError as e:
        return [f"report.json does not parse: {e}"]
    if doc.get("version") != 1:
        return [f"report.json is version {doc.get('version')!r}, not 1"]
    lines = text.splitlines()
    goals = doc.get("goals", [])
    if len(goals) != len(lines):
        return [f"report.json has {len(goals)} goals for {len(lines)} lines"]
    out = []
    for g, line in zip(goals, lines):
        start = g["span"]["start"]
        head = f"{g['module']}.{g['definition']} {start['row']}:{start['col']} {g['about']['text']}"
        if g["predicate"] is not None:
            head += f' "{g["predicate"]}"'
        verdict = g["verdict"]
        if verdict == "refuted":
            tail = "refuted" + ("" if not g["model"] else ", with " + ", ".join(f"{v['name']} = {v['value']}" for v in g["model"]))
        elif verdict == "not-checked":
            tail = "not checked: " + g["reason"]
        elif verdict == "inferred":
            tail = "inferred" + (", since " + g["reason"] if g["reason"] else "")
        else:
            tail = verdict
        if g.get("candidate"):
            tail += " (a candidate)"
        if f"{head}: {tail}" != line:
            out.append(f"report.json's goal reads `{head}: {tail}` where the report has `{line}`")
    return out[:3]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-f", "--filter", action="append", default=[], help="only cases whose name contains this")
    parser.add_argument("-v", "--verbose", action="store_true", help="print each failing case's diff")
    parser.add_argument("--show", metavar="CASE", help="print CASE's report as the checker writes it now")
    parser.add_argument("--show-errors", metavar="CASE", help="print CASE's errors as the CLI writes them now")
    parser.add_argument("--show-json", metavar="CASE", help="print CASE's report as JSON as the CLI writes it now")
    args = parser.parse_args()

    if args.show_json:
        text, errors = report(CORPUS / args.show_json)
        if text is None:
            sys.stdout.write(errors)
            return 1
        sys.stdout.write((WORK / Path(args.show_json).name / "report.json").read_text())
        return 0

    if args.show or args.show_errors:
        name = args.show or args.show_errors
        if name.startswith("package/"):
            text, errors = package(CORPUS / name)
            sys.stdout.write(text if text is not None else errors)
            return 0 if text is not None else 1
        if name.startswith("checks/"):
            text, errors = checks(CORPUS / name)
            sys.stdout.write(text if text is not None else errors)
            return 0 if text is not None else 1
        if name.startswith("semver/"):
            text, errors = semver(CORPUS / name)
            if text is None:
                sys.stdout.write(errors)
                return 1
            sys.stdout.write(text if args.show else errors)
            return 0
        text, errors = report(CORPUS / name)
        if text is None:
            sys.stdout.write(errors)
            return 1
        sys.stdout.write(text if args.show else errors)
        return 0

    cases = sorted(p for p in CORPUS.iterdir() if (p / "src").is_dir())
    if args.filter:
        cases = [c for c in cases if any(f in c.name for f in args.filter)]
    # the `core` case first: it records the `core` it proved, which the
    # others' builds then do not check again (R16)
    cases.sort(key=lambda c: not (c / "checks-core").exists())
    failed = []
    # each case built again walking every module (§8.2), four at once beside
    # the cases' own builds
    pool = ThreadPoolExecutor(max_workers=4)
    everything = {case: pool.submit(every_module, case) for case in cases}
    # and each as a package, validate held to make (as_package.py, §TG6.11)
    # with the case's own standard library, if it has one (`trusted`)
    packaged = {
        case: pool.submit(
            as_package.agrees,
            case,
            WORK / "as-package" / case.name,
            FORK,
            {**semver_env(WORK), "GENG_STD": str(standard_library(case, WORK / "as-package-std" / case.name))},
        )
        for case in cases
    }
    for case in cases:
        text, errors = report(case)
        if text is None:
            print(f"[ FAIL ] {case.name}: does not build")
            if args.verbose:
                print(errors)
            failed.append(case.name)
            continue
        differs = []
        for name, got in (("expected.txt", text), ("errors.txt", errors)):
            path = case / name
            if not path.exists():
                differs.append(f"no {name}")
                continue
            want = path.read_text()
            if got != want:
                differs.append(f"{name} differs")
                if args.verbose:
                    sys.stdout.writelines(
                        difflib.unified_diff(
                            want.splitlines(keepends=True),
                            got.splitlines(keepends=True),
                            fromfile=f"{case.name}/{name}",
                            tofile="now",
                        )
                    )
        if (case / "checks-core").exists() and errors != "":
            differs.append("core has a goal not proved")
        # a case with an `output.txt` has its program run, built as it is
        # without the checker's verdict, and held to it: `fold-widths`'
        # values as `harness/fold_widths.py` computes them (§WR76)
        wanted = case / "output.txt"
        if wanted.exists():
            ran = subprocess.run(["node", "app"], cwd=WORK / case.name, env=env(WORK / case.name), capture_output=True, timeout=300)
            got = ran.stdout.decode("utf-8", "replace")
            if ran.returncode != 0 or got != wanted.read_text():
                differs.append("output.txt differs")
                if args.verbose:
                    sys.stdout.writelines(
                        difflib.unified_diff(
                            wanted.read_text().splitlines(keepends=True),
                            got.splitlines(keepends=True),
                            fromfile=f"{case.name}/output.txt",
                            tofile="now",
                        )
                    )
                    sys.stdout.write(ran.stderr.decode("utf-8", "replace"))
        document = (WORK / case.name / "report.json").read_text()
        disagreements = json_disagrees(text, document)
        if disagreements:
            differs.append("report.json disagrees with the report")
            if args.verbose:
                print("\n".join(disagreements))
        pinned = case / "report.json"
        if pinned.exists() and pinned.read_text() != document:
            differs.append("report.json differs")
            if args.verbose:
                sys.stdout.writelines(
                    difflib.unified_diff(
                        pinned.read_text().splitlines(keepends=True),
                        document.splitlines(keepends=True),
                        fromfile=f"{case.name}/report.json",
                        tofile="now",
                    )
                )
        every = everything[case].result()
        if every is None:
            differs.append("does not build with GENG_REFINE_EVERY_MODULE")
        else:
            missed = refusing(every) - refusing(document)
            extra = refusing(document) - refusing(every)
            if missed or extra:
                differs.append(f"walking every module refuses {len(missed)} more and {len(extra)} fewer outside core")
                if args.verbose:
                    for g in sorted(missed):
                        print(f"  only walking every module: {g}")
                    for g in sorted(extra):
                        print(f"  only by default: {g}")
        kind, why = packaged[case].result()
        if kind == "FAIL":
            differs.append("as a package: " + why.splitlines()[0])
            if args.verbose:
                print(why)
        if differs:
            print(f"[ FAIL ] {case.name}: " + ", ".join(differs))
            failed.append(case.name)
        else:
            refused = errors.count("\n-- ") + (1 if errors.startswith("-- ") else 0)
            print(f"[  ok  ] {case.name}: {len(text.splitlines())} goals, {refused} errors" + (f"; as a package, skipped: {why}" if kind == "skip" else ""))
            if (case / "checks-core").exists():
                recorded = record_core(WORK / case.name / "core-fingerprint")
                if recorded:
                    print(f"         {recorded}")
    versions = semver_cases()
    if args.filter:
        versions = [c for c in versions if any(f in f"semver/{c.name}" for f in args.filter)]
    for case in versions:
        diff, bump = semver(case)
        name = f"semver/{case.name}"
        if diff is None:
            print(f"[ FAIL ] {name}: {bump.splitlines()[0] if bump else 'failed'}")
            if args.verbose:
                print(bump)
            failed.append(name)
            continue
        differs = []
        for file, got in (("expected.txt", diff), ("versions.txt", bump)):
            path = case / file
            want = path.read_text() if path.exists() else None
            if got != want:
                differs.append(f"{file} differs" if want is not None else f"no {file}")
                if args.verbose and want is not None:
                    sys.stdout.writelines(
                        difflib.unified_diff(
                            want.splitlines(keepends=True),
                            got.splitlines(keepends=True),
                            fromfile=f"{name}/{file}",
                            tofile="now",
                        )
                    )
        if differs:
            print(f"[ FAIL ] {name}: " + ", ".join(differs))
            failed.append(name)
        else:
            print(f"[  ok  ] {name}: {diff.splitlines()[0]}")
    unproved = [UNPROVED] if not args.filter or any(f in "core-unproved" for f in args.filter) else []
    for _ in unproved:
        wrong = unproved_core()
        if wrong:
            print(f"[ FAIL ] core-unproved: {wrong}")
            failed.append("core-unproved")
        else:
            print("[  ok  ] core-unproved: a core with findIndex broken is refused, the proved one is not checked")
    leftovers = [CORPUS / "semver" / "major"] if not args.filter or any(f in "semver/leftover-handoffs" for f in args.filter) else []
    for major in leftovers:
        wrong = leftover_handoffs(major)
        if wrong:
            print(f"[ FAIL ] semver/leftover-handoffs: semver/major {wrong}")
            failed.append("semver/leftover-handoffs")
        else:
            print("[  ok  ] semver/leftover-handoffs: semver/major's answers, with every hand-off variable left set")
    packages = package_cases()
    if args.filter:
        packages = [c for c in packages if any(f in f"package/{c.name}" for f in args.filter)]
    for case in packages:
        text, why = package(case)
        name = f"package/{case.name}"
        path = case / "expected.txt"
        want = path.read_text() if path.exists() else None
        if text is None or text != want:
            print(f"[ FAIL ] {name}: " + ("does not run" if text is None else "expected.txt differs" if want is not None else "no expected.txt"))
            if args.verbose and text is None:
                print(why)
            if args.verbose and text is not None and want is not None:
                sys.stdout.writelines(
                    difflib.unified_diff(want.splitlines(keepends=True), text.splitlines(keepends=True), fromfile=f"{name}/expected.txt", tofile="now")
                )
            failed.append(name)
        else:
            refused = text.count("\n-- ")
            print(f"[  ok  ] {name}: {refused} errors over four commands")
    reports = checks_cases()
    if args.filter:
        reports = [c for c in reports if any(f in f"checks/{c.name}" for f in args.filter)]
    for case in reports:
        text, why = checks(case)
        name = f"checks/{case.name}"
        path = case / "expected.txt"
        want = path.read_text() if path.exists() else None
        if text is None or text != want:
            print(f"[ FAIL ] {name}: " + ("does not run" if text is None else "expected.txt differs" if want is not None else "no expected.txt"))
            if args.verbose and text is None:
                print(why)
            if args.verbose and text is not None and want is not None:
                sys.stdout.writelines(
                    difflib.unified_diff(want.splitlines(keepends=True), text.splitlines(keepends=True), fromfile=f"{name}/expected.txt", tofile="now")
                )
            failed.append(name)
        else:
            print(f"[  ok  ] {name}: {text.splitlines()[0]}")
    bootstraps = [] if args.filter and not any(f in "bootstrap" for f in args.filter) else ["bootstrap"]
    for name in bootstraps:
        why = bootstrap_refused()
        if why:
            print(f"[ FAIL ] {name}: {why}")
            failed.append(name)
        else:
            print(f"[  ok  ] {name}: a refused case is refused with GENG_BOOTSTRAP set")
    # the element table's rows held to core's signatures (R21, §WR78)
    tables = [] if args.filter and not any(f in "element-table" for f in args.filter) else ["element-table"]
    for name in tables:
        import element_table

        found = element_table.problems()
        if found:
            print(f"[ FAIL ] {name}: {len(found)} row(s) disagree with core's signatures")
            for p in found:
                print(f"  {p}")
            failed.append(name)
        else:
            print(f"[  ok  ] {name}: {len(element_table.rows())} rows agree with core's signatures")
    # the bit operations' table, the checker's and the oracle's, held to
    # core's (§8.8, §WR82)
    bits = [] if args.filter and not any(f in "bits-table" for f in args.filter) else ["bits-table"]
    for name in bits:
        import bits_table

        found = bits_table.problems()
        if found:
            print(f"[ FAIL ] {name}: {len(found)} disagreement(s) with core's bit operations")
            for p in found:
                print(f"  {p}")
            failed.append(name)
        else:
            print(f"[  ok  ] {name}: the checker's and the oracle's bit operations agree with core's")
    # the predicate grammar's tables, the Geng parser's and core's held to
    # the compiler's one copy (§8.8, §WR85)
    grammars = [] if args.filter and not any(f in "predicate-grammar" for f in args.filter) else ["predicate-grammar"]
    for name in grammars:
        import predicate_grammar

        found = predicate_grammar.problems()
        if found:
            print(f"[ FAIL ] {name}: {len(found)} disagreement(s) in the predicate grammar")
            for p in found:
                print(f"  {p}")
            failed.append(name)
        else:
            print(f"[  ok  ] {name}: the parsers' and the canonicalizer's tables agree with each other and core")
    cases = cases + unproved + versions + leftovers + packages + reports + bootstraps + tables + bits + grammars
    print(f"\n{len(cases) - len(failed)}/{len(cases)} cases pass")
    if failed:
        print("failed: " + " ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
