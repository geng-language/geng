#!/usr/bin/env python3
"""The artifact cache's gate. `docs/m1a-cache.md` §A8.

    ./harness/cache.py                 # every check
    ./harness/cache.py -f pattern      # only cases whose name contains "pattern"
    ./harness/cache.py -v              # say what each build recompiled

A cache is a claim that skipping work changes nothing, and the only way to hold
it to that is to do the work both ways and compare. So every check below is the
same shape: build a thing twice, once from an empty cache and once from a full
one, and demand that the two agree **byte for byte** rather than merely agreeing
about the answer. That is C10's discipline pointed at the cache, and it is the
right strength here for C10's own reason — a cache that returned a program with
two bindings swapped would compute the same answers and would still be a bug,
because `docs/core.md` C6 went to the trouble of specifying every order that
could move.

**There are two caches and they answer different questions** (D101). `.geng/`
holds what *this project* compiled; `$GENG_HOME/<artifact key>/artifacts/` holds
the *dependencies'*, one file per package version, shared by every project on
the machine. Checks 1 to 7 are about the first and check 8 is about the second,
and this gate runs against a `GENG_HOME` of its own so that "cold" is something
it can arrange without touching the user's cache — see `run.geng_home`.

**What a build recompiled is observable, and that is what makes this testable
at all.** `GENG_DUMP_IR` is written by `Compile`, one file per module, as each
module is lowered — so a module that came out of `.geng/` leaves no file, and
the dump's contents are exactly the set of modules that were *not* reused. Every
check below that says "nothing was recompiled" or "these three were" is reading
that set. Without it a cache gate can only say the answers match, which is what
a cache that never hits also does.

Six checks per corpus accept case:

1. **A warm build is byte-identical.** Each accept case is compiled from cold,
   then again with nothing touched. The generated JavaScript must be the same
   bytes, and the second build must have recompiled **nothing at all**.

2. **The Core the backend was handed is the same Core.** The same two builds
   with `GENG_DUMP_PROGRAM_IR` on, compared as directories. This is the check
   that says the round-trip through `.grenc` and the shared cache — which is
   C10's wire format, encoded by `Core.Wire` and decoded by it a build later —
   gives back the module that went in. Check 1 would pass if the backend were
   handed something different that happened to generate the same JavaScript;
   this one would not.

3. **The program still runs, and prints what it printed.** Cheap, and it is the
   only check here that looks at the thing the user actually gets.

4. **A modification time is not a reason to recompile.** Every source is
   `touch`ed and the build must still reuse everything (D96). A time-keyed cache
   fails this, which is the point of it: the fork is handed the bytes and asks
   the bytes.

5. **A changed byte is.** One module's source is edited in a way that changes
   nothing anybody can observe — a comment — and that module, and only that
   module, must be recompiled. Its dependents must not be, because its interface
   did not move.

6. **A damaged project cache is a slow build and not a wrong one.** Twice: one
   `.grenc` deleted with the rest of the cache intact, and then every file
   under `.geng/` overwritten with garbage. Both must produce the cold build's
   bytes. This is what decides whether the cache is safe to leave switched on --
   `.geng/` is an ordinary directory that an editor, a `git clean`, a full disk
   or another compiler can scribble in -- and the first half is the narrower
   check: a module recompiled because *its own* artifact went missing, while
   every module it imports is still cached, is the one recompile that has to go
   and read its imports' interfaces off disk rather than being handed them.

And four scenarios, authored here rather than taken from the corpus, because
each is a *sequence of builds*, or a shape of project, and not a program:

7. **The module nobody rebuilt.** `docs/m1a-cache.md` D99's case, and the one
   reason the cache needs build numbers at all. Two entrypoints share a library;
   the library's interface changes during a build the first entrypoint is not
   part of; the first entrypoint is then built again from sources that have not
   moved since it was last compiled. Nothing about *its* bytes says it is stale.
   The fixture makes the staleness observable by shifting a constructor tag, so
   a stale build prints the wrong answer instead of failing.

8. **The dependencies nobody recompiled.** `docs/m1a-cache.md` D101, and what
   the shared cache is for. Three projects in three directories: the first
   compiles the 46 dependency modules, the second must compile none of them and
   generate the same JavaScript, and the third must survive every file in the
   shared cache being overwritten with something that is not an artifact — by
   recompiling all of them and still generating the same JavaScript.

9. **The local dependency nobody special-cased.** Stock will not cache a project
   with a filesystem-path dependency at all; D101 claims there is nothing here to
   special-case, because a package's fingerprint is over its own sources and a
   local package's sources are sources. Editing one must recompile that package
   and the project module that imports it, and nothing from the registry.

10. **The build that died part way** (review-2026-11-21 B1, B3). A build that
   wrote a library's new interface and died before `d.dat` must not leave the
   next build believing that interface was the last finished build's, and a
   `.grenc` truncated to half must be recompiled, not decoded as a smaller
   module. Each module's `.greni` and `.grenc` fingerprints are in `d.dat`,
   and the files are written by rename.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import importlib.util
import json
import queue
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORK = REPO / ".harness-work" / "cache"

# What a project's own cache names its files: the record of the last finished
# build, and each module's Core. The front end in Geng and the compiler binary
# each have their own (`docs/m4-self-host.md` §SH50).
IN_GENG = os.environ.get("GENG_FRONT") != "binary"
RECORD = "details.pb" if IN_GENG else "d.dat"


def core_file(module: str) -> str:
    return module + (".core.pb" if IN_GENG else ".grenc")


# An application has no package identifier of its own, so the compiler dumps its
# modules under `Pkg.application`, the way `harness/core-golden.py` says.
OWN = "app."


def dependencies(lowered: set[str]) -> set[str]:
    """The dependency modules in a build's lowering.

    `Project.build` strips the `app.` prefix the compiler dumps the project's
    own modules under, so what is left carrying a package prefix is a
    dependency. A package prefix is `core` or an escaped identifier whose host
    comes first (`github_dcom-…`), so it begins with a lower-case letter, and a
    module name never does: the first character settles it.
    """
    return {m for m in lowered if m[:1].islower()}


def load_run():
    spec = importlib.util.spec_from_file_location("run", HERE / "run.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["run"] = module
    spec.loader.exec_module(module)
    return module


class Project:
    """A project shell that keeps its `.geng/` between builds, on purpose."""

    def __init__(self, harness, name: str, packages: dict[str, Path] | None = None) -> None:
        self.harness = harness
        self.target = harness.TARGETS["geng-hs"]
        self.env = dict(self.target.env())
        self.env["GENG_HOME"] = str(harness.geng_home(WORK / "home"))
        self.dir = WORK / name
        shutil.rmtree(self.dir, ignore_errors=True)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.target.write_manifest(self.dir, packages)

    @property
    def src(self) -> Path:
        return self.dir / "src"

    @property
    def cache(self) -> Path:
        return self.dir / ".geng"

    def stage_case(self, case) -> None:
        shutil.rmtree(self.src, ignore_errors=True)
        shutil.copytree(case.path / "src", self.src)
        if case.shape != "main":
            runner = self.src / "Harness"
            runner.mkdir(parents=True, exist_ok=True)
            (runner / "Runner.geng").write_text(self.harness.runner_source(case.shape, case.meta))

    def write(self, module: str, text: str) -> None:
        path = self.src / f"{module}.geng"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    @property
    def shared(self) -> list[Path]:
        """The dependencies' artifacts, wherever this compiler build put them.

        A glob rather than a computed path: the key is a fingerprint of the
        `gren` executable (`Directories.artifactKey`) and nothing outside the
        compiler can work it out. There is one directory here per fork build
        that has run under this `GENG_HOME`, which the harness created and
        nothing else writes.
        """
        return sorted((WORK / "home").glob("*-geng.*/artifacts"))

    def cold(self) -> None:
        """Forget what this project compiled. The dependencies survive."""
        shutil.rmtree(self.cache, ignore_errors=True)

    def cold_shared(self) -> None:
        """Forget the dependencies too, which is a different question (D101)."""
        for path in self.shared:
            shutil.rmtree(path, ignore_errors=True)

    def scribble(self) -> int:
        """Overwrite every cached artifact with something that is not one."""
        return scribble_over(self.cache)

    def scribble_shared(self) -> int:
        return sum(scribble_over(path) for path in self.shared)

    def build(self, root: str, output: str, program_core: Path | None = None) -> set[str]:
        """Compile, and return the set of modules that were recompiled.

        `GENG_DUMP_IR` goes to a fresh directory every time, so what is in it
        afterwards is this build's lowering and no other's.
        """
        lowered = self.dir / ".lowered"
        shutil.rmtree(lowered, ignore_errors=True)
        env = dict(self.env)
        env["GENG_DUMP_IR"] = str(lowered)
        if program_core is not None:
            shutil.rmtree(program_core, ignore_errors=True)
            env["GENG_DUMP_PROGRAM_IR"] = str(program_core)
        proc = subprocess.run(
            self.target.compile_cmd(root, output),
            cwd=self.dir,
            env=env,
            capture_output=True,
            timeout=600,
        )
        if proc.returncode != 0:
            text = (proc.stderr + proc.stdout).decode("utf-8", "replace")
            raise RuntimeError(f"{root} did not compile:\n{self.harness.normalize(text)}")
        if not lowered.exists():
            return set()
        return {
            p.name[len(OWN) : -len(".core")] if p.name.startswith(OWN) else p.name[: -len(".core")]
            for p in lowered.iterdir()
            if p.suffix == ".core"
        }

    def run(self, output: str) -> str:
        """What the program did, as `run.py` observes it.

        Standard output, the exit status when it is not 0, and the **first
        line** of standard error, which is all `run.py` ever holds a program
        to. The rest of a crash's stack trace is not the program's: which frame
        V8 runs out of stack in depends on how far its background compiler has
        got, so `accept/main-crash-exit-status` names `Int.add`'s entry in one
        run and its body in the next, from the same bytes (`m1b-manifest.md`
        §MF7.5). Comparing the whole trace made this check fail on a cache that
        had changed nothing.
        """
        proc = subprocess.run(
            self.target.run_cmd(output),
            cwd=self.dir,
            env=self.env,
            capture_output=True,
            timeout=600,
        )
        normalize = self.harness.normalize
        observed = normalize(proc.stdout.decode("utf-8", "replace"))
        if proc.returncode != 0:
            observed += f"\n[exit {proc.returncode}]"
        crash = normalize(proc.stderr.decode("utf-8", "replace")).splitlines()
        if crash:
            # A `Log` line starts with the time it was written (D441), which two
            # runs of one program never share; the rest of it they do.
            observed += "\n" + re.sub(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z ", "", crash[0])
        return observed


def scribble_over(root: Path) -> int:
    files = [p for p in root.rglob("*") if p.is_file()] if root.exists() else []
    for path in files:
        path.write_bytes(b"not an artifact\n")
    return len(files)


def tree(root: Path) -> dict[str, bytes]:
    if not root.exists():
        return {}
    return {p.name: p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def compare(what: str, cold: dict[str, bytes], warm: dict[str, bytes]) -> str | None:
    missing = sorted(set(cold) - set(warm))
    extra = sorted(set(warm) - set(cold))
    differing = sorted(k for k in cold.keys() & warm.keys() if cold[k] != warm[k])
    for label, names in (
        (f"{what} missing from the warm build", missing),
        (f"{what} the warm build invented", extra),
        (f"{what} that differ", differing),
    ):
        if names:
            return f"{label}: {', '.join(names[:5])}"
    return None


# --------------------------------------------------------------------------
# the per-case checks


def check_case(project: Project, case, verbose: bool) -> list[str]:
    problems: list[str] = []
    project.stage_case(case)

    cold_core = project.dir / ".core-cold"
    warm_core = project.dir / ".core-warm"

    project.cold()
    recompiled = project.build(case.entry_module, "app", cold_core)
    cold_js = (project.dir / "app").read_bytes()
    cold_out = project.run("app")
    if verbose:
        print(f"           cold: {len(recompiled)} module(s) lowered")
    if not recompiled:
        problems.append("the cold build recompiled nothing, so there is nothing to cache")

    # 1, 2 and 3.
    warm = project.build(case.entry_module, "app", warm_core)
    if warm:
        problems.append(f"the warm build recompiled {', '.join(sorted(warm)[:5])}")
    if (project.dir / "app").read_bytes() != cold_js:
        problems.append("the warm build generated different JavaScript")
    problems += [p for p in [compare("modules", tree(cold_core), tree(warm_core))] if p]
    if project.run("app") != cold_out:
        problems.append("the warm build's program printed something else")

    # 4.
    for path in sorted(project.src.rglob("*.geng")):
        path.touch()
    touched = project.build(case.entry_module, "app")
    if touched:
        problems.append(f"touching recompiled {', '.join(sorted(touched)[:5])}")

    # 5. A comment changes the bytes and nothing else, so exactly the module it
    # was added to must be recompiled -- its interface cannot have moved, so
    # nothing that imports it may be.
    root = case.root_module
    target = project.src / f"{root}.geng"
    target.write_text(target.read_text() + "\n\n-- harness/cache.py was here\n")
    edited = project.build(case.entry_module, "app")
    if edited != {root}:
        problems.append(
            f"editing {root} recompiled {', '.join(sorted(edited)) or 'nothing'}, wanted {root}"
        )
    if (project.dir / "app").read_bytes() != cold_js:
        problems.append("a comment changed the generated JavaScript")

    # 6a. One `.grenc` missing, everything else intact -- the path that
    # recompiles a module whose imports all came back unchanged, which is the
    # one place a recompile has to go and load its imports' interfaces rather
    # than being handed them.
    for path in project.cache.rglob(core_file(root)):
        path.unlink()
    regrown = project.build(case.entry_module, "app")
    if regrown != {root}:
        problems.append(
            f"deleting {core_file(root)} recompiled {', '.join(sorted(regrown)) or 'nothing'}, wanted {root}"
        )
    if (project.dir / "app").read_bytes() != cold_js:
        problems.append("rebuilding one module changed the generated JavaScript")

    # 6b.
    project.scribble()
    project.build(case.entry_module, "app")
    if (project.dir / "app").read_bytes() != cold_js:
        problems.append("a corrupt cache changed the generated JavaScript")
    if project.run("app") != cold_out:
        problems.append("a corrupt cache changed what the program printed")

    return problems


# --------------------------------------------------------------------------
# check 7: the module nobody rebuilt

LIB = """module Lib exposing (Shape(..), value)

{extra}
type Shape
    = {first}Square
    | Circle


value : Shape
value =
    Square
"""

APP = """module App{tag} exposing (main)

import Console
import Lib
import Task exposing (Task)


main : Task Never {{}}
main =
    (when Lib.value is
        Lib.Square ->
            "App{tag} sees Square\\n"

        _ ->
            "App{tag} sees something else\\n"
    )
        |> Console.write
"""


def check_stale_across_entrypoints(harness, verbose: bool) -> list[str]:
    """Two entrypoints, one library, and a build the first one sat out.

    `Lib` gains a constructor **in front of** `Square`, which is what makes the
    staleness show: a constructor's tag is its position, so `AppA`'s Core tests
    the wrong number the moment `Lib` is rebuilt without it. The interface
    change is real and `AppA`'s own source never moves, so the only thing that
    can catch it is `Details.Local`'s pair of build numbers (D99).
    """
    problems: list[str] = []
    project = Project(harness, "stale")
    project.src.mkdir(parents=True, exist_ok=True)
    project.write("Lib", LIB.format(extra="", first=""))
    project.write("AppA", APP.format(tag="A"))
    project.write("AppB", APP.format(tag="B"))

    project.build("AppA", "appA")
    first = project.run("appA")
    if first != "AppA sees Square":
        return [f"the fixture is wrong: AppA printed {first!r}"]

    # AppB's build changes Lib's interface. AppA is not part of it.
    project.write("Lib", LIB.format(extra="", first="Triangle\n    | "))
    rebuilt = project.build("AppB", "appB")
    if "AppA" in rebuilt:
        return ["the fixture is wrong: AppA was rebuilt by AppB's build"]
    if project.run("appB") != "AppB sees Square":
        problems.append("AppB read the new Lib wrongly")

    # Now AppA again, from sources that have not moved since it was compiled.
    again = project.build("AppA", "appA")
    if verbose:
        print(f"           third build lowered: {', '.join(sorted(again)) or 'nothing'}")
    if "AppA" not in again:
        problems.append(
            "AppA was served from the cache although Lib's interface moved "
            "in a build it was not part of"
        )
    answer = project.run("appA")
    if answer != "AppA sees Square":
        problems.append(f"AppA printed {answer!r}, which is the stale answer")
    return problems


def check_interrupted_build(harness, verbose: bool) -> list[str]:
    """A build that died part way, and a `.grenc` cut short.

    review-2026-11-21 B1: a build that wrote `Lib`'s new `.greni` and died
    before `d.dat` left the next build comparing `Lib`'s interface against
    that file, finding it the same, and serving `AppA` compiled against the
    old one. The death is simulated as the review did it: a whole build of
    `AppB` with the new `Lib`, and then the `d.dat` from before it put back.
    B3: a `.grenc` truncated to half could decode as a smaller module; with
    its fingerprint in `d.dat` it is recompiled.
    """
    problems: list[str] = []
    project = Project(harness, "interrupted")
    project.src.mkdir(parents=True, exist_ok=True)
    project.write("Lib", LIB.format(extra="", first=""))
    project.write("AppA", APP.format(tag="A"))
    project.write("AppB", APP.format(tag="B"))

    project.build("AppA", "appA")
    if project.run("appA") != "AppA sees Square":
        return ["the fixture is wrong: AppA did not see Square"]
    details = sorted(project.cache.rglob(RECORD))
    if len(details) != 1:
        return [f"the fixture is wrong: {len(details)} {RECORD} files under .geng/"]
    before = details[0].read_bytes()

    project.write("Lib", LIB.format(extra="", first="Triangle\n    | "))
    project.build("AppB", "appB")
    details[0].write_bytes(before)

    again = project.build("AppA", "appA")
    if verbose:
        print(f"           after the interrupted build, lowered: {', '.join(sorted(again)) or 'nothing'}")
    if "AppA" not in again:
        problems.append("AppA was served from the cache after a build died having written Lib's new interface")
    answer = project.run("appA")
    if answer != "AppA sees Square":
        problems.append(f"AppA printed {answer!r} after the interrupted build, which is the stale answer")

    grencs = sorted(project.cache.rglob(core_file("AppA")))
    if len(grencs) != 1:
        return problems + [f"the fixture is wrong: {len(grencs)} {core_file('AppA')} files under .geng/"]
    whole = grencs[0].read_bytes()
    grencs[0].write_bytes(whole[: len(whole) // 2])
    third = project.build("AppA", "appA")
    if "AppA" not in third:
        problems.append(f"a truncated {core_file('AppA')} was read rather than recompiled")
    answer = project.run("appA")
    if answer != "AppA sees Square":
        problems.append(f"AppA printed {answer!r} after its .grenc was truncated")
    return problems


# --------------------------------------------------------------------------
# check 8: the dependencies are the machine's, not the project's

SHARER = """module Sharer exposing (main)

import Console
import Task exposing (Task)


main : Task Never {}
main =
    Console.write "shared\\n"
"""


def check_shared_across_projects(harness, verbose: bool) -> list[str]:
    """Three projects, three builds, one compile of the dependencies (D101).

    This is what moving the dependency artifacts out of `.geng/` was for, and
    the only check here that says anything about it: the second project must not
    lower a single dependency module, because a compiled package does not depend
    on the project that asked for it. `harness/cache.py` can ask that question
    at all because `GENG_DUMP_IR` is written by `Compile`, which is what
    `Gren.Details` compiles a dependency with -- so a dependency served from the
    shared cache leaves no file exactly as a project module served from `.geng/`
    leaves none.

    The third project is the damage check the shared cache needs and the
    project's own (check 6) cannot stand in for: `~/.cache` is an ordinary
    directory, and a file in it that will not decode has to mean a slow build
    rather than a wrong one -- now for every project on the machine at once
    rather than for one.
    """
    problems: list[str] = []

    def project(name: str) -> Project:
        p = Project(harness, name)
        p.src.mkdir(parents=True, exist_ok=True)
        p.write("Sharer", SHARER)
        return p

    first = project("shared-a")
    first.cold_shared()
    lowered = first.build("Sharer", "app")
    js = (first.dir / "app").read_bytes()
    answer = first.run("app")
    if verbose:
        print(f"           first: {len(dependencies(lowered))} dependency module(s) lowered")
    if not dependencies(lowered):
        return ["the fixture is wrong: a cold build lowered no dependency at all"]
    if answer != "shared":
        return [f"the fixture is wrong: it printed {answer!r}"]

    # A different project, its own empty `.geng/`, the same packages.
    second = project("shared-b")
    again = second.build("Sharer", "app")
    if dependencies(again):
        problems.append(
            "a second project recompiled "
            + ", ".join(sorted(dependencies(again))[:5])
            + ", which the first project had already compiled"
        )
    if "Sharer" not in again:
        problems.append("the second project did not compile its own module")
    if (second.dir / "app").read_bytes() != js:
        problems.append("the second project generated different JavaScript")
    if second.run("app") != answer:
        problems.append("the second project's program printed something else")

    # Every file in the shared cache overwritten with something that is not an
    # artifact. Slow, never wrong.
    third = project("shared-c")
    scribbled = third.scribble_shared()
    if not scribbled:
        return problems + ["the fixture is wrong: there was nothing to scribble on"]
    damaged = third.build("Sharer", "app")
    if not dependencies(damaged):
        problems.append("a corrupt shared cache was believed rather than rebuilt")
    if (third.dir / "app").read_bytes() != js:
        problems.append("a corrupt shared cache changed the generated JavaScript")
    if third.run("app") != answer:
        problems.append("a corrupt shared cache changed what the program printed")
    return problems


# --------------------------------------------------------------------------
# check 9: the local dependency nobody special-cased

def compiler_range() -> str:
    """The range of compilers this one is in, as `bootstrap.js` writes it, so
    that the package builds at any version (m4-test-gaps.md §TG6.7: a fixed
    `0.1.0 <= v < 1.0.0` refused the package at 1.2.3)."""
    major, minor, _ = (int(x) for x in json.loads((REPO / "compiler" / "package.json").read_text())["version"].split("."))
    following = f"0.{minor + 1}.0" if major == 0 else f"{major + 1}.0.0"
    return f"{major}.{minor}.0 <= v < {following}"


WIDGET_MANIFEST = """[package]
name = "example.com/acme/widget"
version = "1.0.0"
summary = "a dependency that is a directory, not a download"
license = "BSD-3-Clause"
geng = "{compiler}"

[platform]
runtime = "any"

[modules]
exposed = ["Widget"]
"""

WIDGET = """module Widget exposing (label)


label : String
label =
    "{text}"
"""

USER = """module User exposing (main)

import Console
import Task exposing (Task)
import Widget


main : Task Never {}
main =
    Console.write (Widget.label ++ "\\n")
"""


def check_local_dependency(harness, verbose: bool) -> list[str]:
    """A dependency that is a directory is cached like any other (D101).

    Stock refuses to cache a project with a filesystem-path dependency at all
    (`containsLocalDeps`), because such a dependency's sources can change with
    nothing in anyone's manifest moving. D96 made that a non-question for the
    project's cache — the compiler is handed the bytes — and D101 makes it a
    non-question for the shared one, because a package's fingerprint is over its
    own sources and a local package's sources are sources.

    So there is nothing to special-case, and this is the check that says so
    rather than the sentence in the document saying it: the edit must recompile
    the local package and the project's own module, and **must not** recompile
    anything from the registry.
    """
    problems: list[str] = []
    lib = WORK / "local-lib"
    shutil.rmtree(lib, ignore_errors=True)
    (lib / "src").mkdir(parents=True)
    (lib / "geng.toml").write_text(WIDGET_MANIFEST.replace("{compiler}", compiler_range()))
    (lib / "src" / "Widget.geng").write_text(WIDGET.format(text="one"))

    project = Project(harness, "local-app", {"example.com/acme/widget": lib})
    project.src.mkdir(parents=True, exist_ok=True)
    project.write("User", USER)

    first = project.build("User", "app")
    js = (project.dir / "app").read_bytes()
    if "example_dcom-acme-widget.Widget" not in first:
        return [f"the fixture is wrong: the first build lowered {sorted(first)}"]
    if project.run("app") != "one":
        return [f"the fixture is wrong: it printed {project.run('app')!r}"]

    again = project.build("User", "app")
    if again:
        problems.append(f"a warm build recompiled {', '.join(sorted(again)[:5])}")

    (lib / "src" / "Widget.geng").write_text(WIDGET.format(text="two"))
    edited = project.build("User", "app")
    if verbose:
        print(f"           editing the local package lowered: {', '.join(sorted(edited))}")
    if dependencies(edited) != {"example_dcom-acme-widget.Widget"}:
        problems.append(
            "editing the local package recompiled "
            + (", ".join(sorted(dependencies(edited))) or "no dependency at all")
            + ", wanted example_dcom-acme-widget.Widget and nothing else"
        )
    if "User" not in edited:
        problems.append("the module that imports the local package was not recompiled")
    if project.run("app") != "two":
        problems.append(f"after the edit the program printed {project.run('app')!r}")
    if (project.dir / "app").read_bytes() == js:
        problems.append("editing the local package changed no JavaScript at all")
    return problems


# --------------------------------------------------------------------------


def check_pruning(harness, verbose: bool) -> list[str]:
    """Each build keeps the cache from growing without end (releasing.md
    §RL22.14, Dgmk94): it marks its own key's directory used, and at most once a
    day removes the other build and version directories unused for
    `GENG_CACHE_KEEP_DAYS` (30 by default). Names of any other shape, this
    build's own version, and links are never touched. A home of its own, so the
    removals are this check's alone; the link points outside it, at a directory
    that must survive, as a gate's home links the real cache's.
    """
    problems: list[str] = []
    home = WORK / "prune-home"
    outside = WORK / "prune-outside"
    for d in (home, outside):
        shutil.rmtree(d, ignore_errors=True)
    home.mkdir(parents=True)
    (outside / "packages").mkdir(parents=True)
    day = 86400
    now = time.time()

    def entry(name: str, age_days: float, used_days: float | None = None) -> None:
        d = home / name
        d.mkdir(exist_ok=True)
        (d / "artifacts").mkdir()
        if used_days is not None:
            (d / "used").write_text("")
            os.utime(d / "used", (now - used_days * day, now - used_days * day))
        os.utime(d, (now - age_days * day, now - age_days * day))

    p = Project(harness, "prune")
    p.env["GENG_HOME"] = str(home)
    p.env["GENG_CACHE_KEEP_DAYS"] = "30"  # the default, whatever a dev environment sets
    p.src.mkdir(parents=True, exist_ok=True)
    p.write("Sharer", SHARER)
    p.build("Sharer", "app")  # makes this build's key directory, and prunes nothing old yet
    own = sorted(d.name for d in home.glob("*-geng.*"))
    if len(own) != 1:
        return [f"the first build made {own}, not one key directory"]
    current = own[0].split("-geng.")[0]
    shutil.rmtree(home / own[0] / "used", ignore_errors=True)
    (home / "pruned").unlink(missing_ok=True)

    entry("0.0.9-geng.0123456789abcdef", 40)       # old, never marked: removed
    entry("0.0.9-geng.fedcba9876543210", 40, 1)    # old, but used yesterday: kept
    entry("0.0.8-geng.1111111111111111", 5)        # recent: kept
    entry("0.0.7", 40)                             # an old version's packages: removed
    entry(current, 40)                             # this build's version: kept
    entry("notes", 40)                             # not a cache name: kept
    entry("0.0.6-geng.short", 40)                  # not a key's shape: kept
    os.utime(outside, (now - 40 * day, now - 40 * day))
    (home / "0.0.4").symlink_to(outside)           # a link: kept, and what it points at

    def present() -> set[str]:
        return {e.name for e in home.iterdir()}

    p.build("Sharer", "app")
    left = present()
    for name, kept in (("0.0.9-geng.0123456789abcdef", False), ("0.0.9-geng.fedcba9876543210", True),
                       ("0.0.8-geng.1111111111111111", True), ("0.0.7", False), (current, True),
                       ("notes", True), ("0.0.6-geng.short", True), ("0.0.4", True), (own[0], True)):  # fmt: skip
        if (name in left) != kept:
            problems.append(f"{name} was {'removed' if kept else 'kept'}; it should have been {'kept' if kept else 'removed'}")
    if not (outside / "packages").is_dir():
        problems.append("the directory a link pointed at was removed")
    if not (home / own[0] / "used").exists():
        problems.append("the build did not mark its own key directory used")
    if not (home / "pruned").exists():
        problems.append("the build did not record that it pruned")

    # Once a day: a second build the same day removes nothing, however old.
    entry("0.0.5-geng.2222222222222222", 40)
    p.build("Sharer", "app")
    if "0.0.5-geng.2222222222222222" not in present():
        problems.append("a second build within a day pruned again")

    # A day later, and GENG_CACHE_KEEP_DAYS=3: the five-day-old directory goes.
    (home / "pruned").touch()
    os.utime(home / "pruned", (now - 2 * day, now - 2 * day))
    p.env["GENG_CACHE_KEEP_DAYS"] = "3"
    p.build("Sharer", "app")
    left = present()
    if "0.0.8-geng.1111111111111111" in left:
        problems.append("with GENG_CACHE_KEEP_DAYS=3, a directory unused for 5 days was kept")
    if "0.0.5-geng.2222222222222222" in left:
        problems.append("a day after pruning, a directory unused for 40 days was kept")
    if "0.0.9-geng.fedcba9876543210" not in left:
        problems.append("with GENG_CACHE_KEEP_DAYS=3, a directory used yesterday was removed")
    if verbose:
        print(f"           left: {sorted(left)}")
    return problems


def check_clean(harness, verbose: bool) -> list[str]:
    """`geng cache clean` empties the compiler's home now (Dgmk94): every build
    and version directory goes, whatever its age, and nothing else, nor a link
    or what it points at. Then a build in the home both halves of the compiler
    share (Dgmk95) puts the version's packages and the build's own directory
    back in that one place, and a second clean finds them.
    """
    problems: list[str] = []
    home = WORK / "clean-home"
    outside = WORK / "clean-outside"
    for d in (home, outside):
        shutil.rmtree(d, ignore_errors=True)
    for name in ("0.0.9-geng.0123456789abcdef", "0.0.7", "notes", "0.0.6-geng.short"):
        (home / name / "artifacts").mkdir(parents=True)
    (home / "pruned").write_text("")
    outside.mkdir()
    (home / "0.0.4").symlink_to(outside)

    target = harness.TARGETS["geng-hs"]
    env = dict(target.env())
    env["GENG_HOME"] = str(home)

    def clean() -> str:
        proc = subprocess.run(target.gren() + ["cache", "clean"], env=env, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            problems.append(f"geng cache clean exited {proc.returncode}: {proc.stderr.strip()}")
        return proc.stdout

    out = clean()
    left = sorted(e.name for e in home.iterdir())
    if left != ["0.0.4", "0.0.6-geng.short", "notes", "pruned"]:
        problems.append(f"after clean the home held {left}")
    if not outside.is_dir():
        problems.append("the directory a link pointed at was removed")
    if "I removed 2 cache directories" not in out:
        problems.append(f"clean said {out.strip()!r}")
    if "Nothing to remove" not in clean():
        problems.append("a second clean did not say there was nothing to remove")

    paths = subprocess.run(target.gren() + ["paths", "--cache"], env=env, capture_output=True, text=True, timeout=120)
    if Path(paths.stdout.strip()).parent != home:
        problems.append(f"with GENG_HOME set, geng paths --cache said {paths.stdout.strip()!r}, not a directory in it")

    p = Project(harness, "clean")
    p.env["GENG_HOME"] = str(home)
    p.src.mkdir(parents=True, exist_ok=True)
    p.write("Sharer", SHARER)
    p.build("Sharer", "app")
    made = sorted(e.name for e in home.iterdir() if e.name not in left)
    if not any("-geng." in n for n in made):
        problems.append(f"a build under GENG_HOME made no build directory in it: {made}")
    if verbose:
        print(f"           the build made: {made}")
    if "I removed" not in clean():
        problems.append("a clean after a build removed nothing")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-f", "--filter", default="")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=max(1, (os.cpu_count() or 2) // 2),
        help="cases checked at once, each in a project of its own",
    )
    args = parser.parse_args()

    harness = load_run()
    target = harness.TARGETS["geng-hs"]
    problem = target.available()
    if problem:
        print(f"geng-hs is not available: {problem}")
        return 1

    failures = 0
    checked = 0
    todo = []
    for case in harness.load_cases(["accept"]):
        if args.filter and args.filter not in case.name:
            continue
        todo.append(case)

    # A case's checks use only its own project's `.geng/`. The dependencies'
    # artifacts are shared by every worker, which is D101's situation on any
    # machine and why the compiler writes them by rename; nothing below deletes
    # them until the three whole-cache checks, which run after every case.
    # `--verbose` lines are printed by the worker as they happen.
    workers = max(1, min(args.jobs, len(todo) or 1))
    projects: queue.Queue[Project] = queue.Queue()
    for k in range(workers):
        projects.put(Project(harness, f"w{k}"))

    def check(case) -> list[str] | None:
        if any(f not in target.features for f in case.requires):
            return None
        project = projects.get()
        try:
            return check_case(project, case, args.verbose)
        finally:
            projects.put(project)

    pool = concurrent.futures.ThreadPoolExecutor(max_workers=workers)
    for case, problems in zip(todo, pool.map(check, todo)):
        if problems is None:
            print(f"[ skip ] {case.name} (requires {', '.join(case.requires)})")
            continue
        checked += 1
        if problems:
            failures += 1
            print(f"[ FAIL ] {case.name}")
            for p in problems:
                print(f"           {p}")
        else:
            print(f"[  ok  ] {case.name}")
    pool.shutdown()

    for label, check in (
        ("the module nobody rebuilt", check_stale_across_entrypoints),
        ("the build that died part way", check_interrupted_build),
        ("the dependencies nobody recompiled", check_shared_across_projects),
        ("the local dependency nobody special-cased", check_local_dependency),
        ("the directories nobody used for a month", check_pruning),
        ("the cache emptied on request", check_clean),
    ):
        problems = check(harness, args.verbose)
        checked += 1
        if problems:
            failures += 1
            print(f"[ FAIL ] {label}")
            for p in problems:
                print(f"           {p}")
        else:
            print(f"[  ok  ] {label}")

    print()
    print(f"{checked} checked, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
