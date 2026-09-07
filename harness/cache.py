#!/usr/bin/env python3
"""The artifact cache's gate. `docs/m1a-cache.md` §A8.

    ./harness/cache.py                 # every check
    ./harness/cache.py -f pattern      # only cases whose name contains "pattern"
    ./harness/cache.py -v              # say what each build recompiled

A cache is a claim that skipping work changes nothing, and the only way to hold
it to that is to do the work both ways and compare. So every check below is the
same shape: build a thing twice, once from an empty `.gren/` and once from a
full one, and demand that the two agree **byte for byte** rather than merely
agreeing about the answer. That is C10's discipline pointed at the cache, and it
is the right strength here for C10's own reason — a cache that returned a
program with two bindings swapped would compute the same answers and would still
be a bug, because `docs/core.md` C6 went to the trouble of specifying every
order that could move.

**What a build recompiled is observable, and that is what makes this testable
at all.** `GENG_DUMP_CORE` is written by `Compile`, one file per module, as each
module is lowered — so a module that came out of `.gren/` leaves no file, and
the dump's contents are exactly the set of modules that were *not* reused. Every
check below that says "nothing was recompiled" or "these three were" is reading
that set. Without it a cache gate can only say the answers match, which is what
a cache that never hits also does.

Six checks:

1. **A warm build is byte-identical.** Each accept case is compiled from cold,
   then again with nothing touched. The generated JavaScript must be the same
   bytes, and the second build must have recompiled **nothing at all**.

2. **The Core the backend was handed is the same Core.** The same two builds
   with `GENG_DUMP_PROGRAM_CORE` on, compared as directories. This is the check
   that says the round-trip through `.grenc` and `c.dat` — which is C10's wire
   format, encoded by `Core.Wire` and decoded by it a build later — gives back
   the module that went in. Check 1 would pass if the backend were handed
   something different that happened to generate the same JavaScript; this one
   would not.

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

6. **A damaged cache is a slow build and not a wrong one.** Twice: one
   `.grenc` deleted with the rest of the cache intact, and then every file
   under `.gren/` overwritten with garbage. Both must produce the cold build's
   bytes. This is what decides whether the cache is safe to leave switched on --
   `.gren/` is an ordinary directory that an editor, a `git clean`, a full disk
   or another compiler can scribble in -- and the first half is the narrower
   check: a module recompiled because *its own* artifact went missing, while
   every module it imports is still cached, is the one recompile that has to go
   and read its imports' interfaces off disk rather than being handed them.

And one scenario, authored here rather than taken from the corpus, because it
is a *sequence of builds* and not a program:

7. **The module nobody rebuilt.** `docs/m1a-cache.md` D99's case, and the one
   reason the cache needs build numbers at all. Two entrypoints share a library;
   the library's interface changes during a build the first entrypoint is not
   part of; the first entrypoint is then built again from sources that have not
   moved since it was last compiled. Nothing about *its* bytes says it is stale.
   The fixture makes the staleness observable by shifting a constructor tag, so
   a stale build prints the wrong answer instead of failing.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORK = REPO / ".harness-work" / "cache"

# An application has no package name of its own, so the compiler dumps its
# modules under `Pkg.dummyName`, the way `harness/core-golden.py` says.
OWN = "author-project."


def load_run():
    spec = importlib.util.spec_from_file_location("run", HERE / "run.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["run"] = module
    spec.loader.exec_module(module)
    return module


class Project:
    """A project shell that keeps its `.gren/` between builds, on purpose."""

    def __init__(self, harness, name: str) -> None:
        self.harness = harness
        self.target = harness.TARGETS["geng-hs"]
        self.env = dict(self.target.env())
        self.dir = WORK / name
        shutil.rmtree(self.dir, ignore_errors=True)
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "gren.json").write_text(
            json.dumps(harness.PROJECT_SHELL, indent=4) + "\n"
        )

    @property
    def src(self) -> Path:
        return self.dir / "src"

    @property
    def cache(self) -> Path:
        return self.dir / ".gren"

    def stage_case(self, case) -> None:
        shutil.rmtree(self.src, ignore_errors=True)
        shutil.copytree(case.path / "src", self.src)
        runner = self.src / "Harness"
        runner.mkdir(parents=True, exist_ok=True)
        (runner / "Runner.gren").write_text(self.harness.JS_RUNNER)

    def write(self, module: str, text: str) -> None:
        path = self.src / f"{module}.gren"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def cold(self) -> None:
        shutil.rmtree(self.cache, ignore_errors=True)

    def scribble(self) -> int:
        """Overwrite every cached artifact with something that is not one."""
        files = [p for p in self.cache.rglob("*") if p.is_file()]
        for path in files:
            path.write_bytes(b"not an artifact\n")
        return len(files)

    def build(self, root: str, output: str, program_core: Path | None = None) -> set[str]:
        """Compile, and return the set of modules that were recompiled.

        `GENG_DUMP_CORE` goes to a fresh directory every time, so what is in it
        afterwards is this build's lowering and no other's.
        """
        lowered = self.dir / ".lowered"
        shutil.rmtree(lowered, ignore_errors=True)
        env = dict(self.env)
        env["GENG_DUMP_CORE"] = str(lowered)
        if program_core is not None:
            shutil.rmtree(program_core, ignore_errors=True)
            env["GENG_DUMP_PROGRAM_CORE"] = str(program_core)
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
        proc = subprocess.run(
            self.target.run_cmd(output),
            cwd=self.dir,
            env=self.env,
            capture_output=True,
            timeout=600,
        )
        return self.harness.normalize(
            (proc.stdout + proc.stderr).decode("utf-8", "replace")
        )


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
    recompiled = project.build("Harness.Runner", "app", cold_core)
    cold_js = (project.dir / "app").read_bytes()
    cold_out = project.run("app")
    if verbose:
        print(f"           cold: {len(recompiled)} module(s) lowered")
    if not recompiled:
        problems.append("the cold build recompiled nothing, so there is nothing to cache")

    # 1, 2 and 3.
    warm = project.build("Harness.Runner", "app", warm_core)
    if warm:
        problems.append(f"the warm build recompiled {', '.join(sorted(warm)[:5])}")
    if (project.dir / "app").read_bytes() != cold_js:
        problems.append("the warm build generated different JavaScript")
    problems += [p for p in [compare("modules", tree(cold_core), tree(warm_core))] if p]
    if project.run("app") != cold_out:
        problems.append("the warm build's program printed something else")

    # 4.
    for path in sorted(project.src.rglob("*.gren")):
        path.touch()
    touched = project.build("Harness.Runner", "app")
    if touched:
        problems.append(f"touching recompiled {', '.join(sorted(touched)[:5])}")

    # 5. A comment changes the bytes and nothing else, so exactly the module it
    # was added to must be recompiled -- its interface cannot have moved, so
    # nothing that imports it may be.
    target = project.src / "Case.gren"
    target.write_text(target.read_text() + "\n\n-- harness/cache.py was here\n")
    edited = project.build("Harness.Runner", "app")
    if edited != {"Case"}:
        problems.append(
            f"editing Case recompiled {', '.join(sorted(edited)) or 'nothing'}, wanted Case"
        )
    if (project.dir / "app").read_bytes() != cold_js:
        problems.append("a comment changed the generated JavaScript")

    # 6a. One `.grenc` missing, everything else intact -- the path that
    # recompiles a module whose imports all came back unchanged, which is the
    # one place a recompile has to go and load its imports' interfaces rather
    # than being handed them.
    for path in project.cache.rglob("Case.grenc"):
        path.unlink()
    regrown = project.build("Harness.Runner", "app")
    if regrown != {"Case"}:
        problems.append(
            f"deleting Case.grenc recompiled {', '.join(sorted(regrown)) or 'nothing'}, wanted Case"
        )
    if (project.dir / "app").read_bytes() != cold_js:
        problems.append("rebuilding one module changed the generated JavaScript")

    # 6b.
    project.scribble()
    project.build("Harness.Runner", "app")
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

import Lib
import Node
import Stream
import Task exposing (Task)


main : Node.SimpleProgram a
main =
    Node.defineSimpleProgram
        (\\env -> Node.endSimpleProgram (emit env))


emit : Node.Environment -> Task Never {{}}
emit env =
    (when Lib.value is
        Lib.Square ->
            "App{tag} sees Square"

        _ ->
            "App{tag} sees something else"
    )
        |> (\\text -> Stream.writeLineAsBytes text env.stdout)
        |> Task.map (\\_ -> {{}})
        |> Task.onError (\\_ -> Task.succeed {{}})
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


# --------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-f", "--filter", default="")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    harness = load_run()
    target = harness.TARGETS["geng-hs"]
    problem = target.available()
    if problem:
        print(f"geng-hs is not available: {problem}")
        return 1

    project = Project(harness, "w")
    failures = 0
    checked = 0
    for case in harness.load_cases(["accept"]):
        if args.filter and args.filter not in case.name:
            continue
        if any(f not in target.features for f in case.requires):
            print(f"[ skip ] {case.name} (requires {', '.join(case.requires)})")
            continue
        problems = check_case(project, case, args.verbose)
        checked += 1
        if problems:
            failures += 1
            print(f"[ FAIL ] {case.name}")
            for p in problems:
                print(f"           {p}")
        else:
            print(f"[  ok  ] {case.name}")

    problems = check_stale_across_entrypoints(harness, args.verbose)
    checked += 1
    if problems:
        failures += 1
        print("[ FAIL ] the module nobody rebuilt")
        for p in problems:
            print(f"           {p}")
    else:
        print("[  ok  ] the module nobody rebuilt")

    print()
    print(f"{checked} checked, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
