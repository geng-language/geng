#!/usr/bin/env python3
"""docs/m4-self-host.md §SH49: the builder in Geng, against the binary's.
Step 4.2: the fingerprints that name the caches.

    ./run.py [--jobs N] [--keep] [--only KIND/NAME ...] [--native]
             [--puritty CHECKOUT] [--compiler]

1. **Capture.** Every accept case is built by the tree's compiler with
   `GENG_BIN` naming `capture.sh`, which keeps the command the command line
   writes the binary, in a `GENG_HOME` made empty for the run and shared by
   the cases; each case's `d.dat` is copied beside its command, since the
   workspaces are reused. Every standard package is built as
   `harness/docs.py` builds it, each in a `GENG_HOME` of its own. With
   `--puritty` the checkout's last commit (`git archive`) is built, and
   with `--compiler` the tree's `compiler/`, each in a `GENG_HOME` of its
   own.
2. **The fingerprints.** `node/Main.geng`, and with `--native`
   `native/Main.geng` too, read each command and write its dependencies'
   fingerprints (`src/Prints.geng`).
3. **Compare.** Each package's name has to be a file in its `GENG_HOME`'s
   artifacts, `<package>/<version>/<name>.dat`, and the set's fingerprint
   has to be the one the project's `d.dat` begins with: the count, eight
   bytes big-endian, and after the digest's length the 32 bytes of the
   digest. The run prints how many are, the first that are not, and the
   milliseconds each driver spent and the bytes it hashed.

`--keep` reuses the captures of an earlier run.
"""

import argparse
import collections
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
# The oracle is the compiler binary, which only this asks for (m4-self-host.md
# §SH78); `cache` reads it when it is imported.
os.environ["GENG_FRONT"] = "binary"
sys.path.insert(0, str(REPO / "harness"))
sys.path.insert(1, str(HERE))
import cache  # noqa: E402
import docs  # noqa: E402
import run  # noqa: E402
from refusals import REFUSALS, Refusal  # noqa: E402

WORK = REPO / ".harness-work" / "bench-build"
CAPTURES = WORK / "captures"
PACKAGES = {
    "github.com/geng-language/front": REPO / "internal" / "front",
    "github.com/geng-language/solve": REPO / "internal" / "solve",
    "github.com/geng-language/core-wire": run.WIRE_PKG,
}


def capped(cmd: list[str], memory: str = "8G") -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={memory}", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


# CAPTURE


def capture_env(where: Path, home: Path) -> dict[str, str]:
    where.mkdir(parents=True, exist_ok=True)
    (where / "home.txt").write_text(str(home))
    return {
        "GENG_BIN": str(HERE / "capture.sh"),
        "GENG_CAPTURE": str(where),
        "GENG_CAPTURED": str(docs.FORK / "geng"),
        # Every interface each module was given and its own (§SH48): the
        # builder reads the dependencies' from here, and is held to the
        # project's.
        "GENG_DUMP_INTERFACE": str(where / "dump"),
    }


def keep_details(project: Path, where: Path) -> str:
    """The project's `d.dat`, beside its commands, or why there is none: a
    build that wrote none failed before its dependencies were loaded."""
    # A workspace's member keeps its cache below the workspace's `.geng`.
    found = sorted(project.glob(".geng/*/d.dat")) or sorted(project.parent.parent.glob(".geng/members/*/*/d.dat"))
    if not found:
        return f"{where.relative_to(CAPTURES)}: no d.dat"
    shutil.copyfile(found[0], where / "d.dat")
    # The project's Core as the binary wrote it, `<Module>.grenc` with the
    # module's dots as dashes.
    binary = where / "binary"
    shutil.rmtree(binary, ignore_errors=True)
    binary.mkdir()
    for core in found[0].parent.glob("*.grenc"):
        shutil.copyfile(core, binary / core.name)
    return ""


def keep_docs(written: Path, where: Path) -> None:
    """The `docs.json` the command line had the binary write, the ownership
    checker's facts in it, beside the command."""
    if written.exists():
        shutil.copyfile(written, where / "binary.docs.json")


def newest(where: Path) -> Path:
    """The last command captured in `where`."""
    return max(where.glob("command-*.json"), key=lambda p: p.stat().st_mtime)


def binary_step(where: Path, name: str, compile, home: Path) -> dict | str:
    """One build of a sequence, by the binary: its command captured below
    `steps/<name>`, and the project's modules it lowered, read from
    `GENG_DUMP_IR` as harness/cache.py reads it."""
    step = where / "steps" / name
    shutil.rmtree(step, ignore_errors=True)
    extra = capture_env(step, home)
    extra.pop("GENG_DUMP_INTERFACE")
    extra["GENG_DUMP_IR"] = str(step / "ir")
    try:
        built = compile(extra)
    except subprocess.TimeoutExpired:
        return f"{name}: timed out"
    if getattr(getattr(built, "proc", built), "returncode", 0) not in (0, None):
        return f"{name}: did not build"
    ir = step / "ir"
    lowered = sorted(p.name[len("app."): -len(".core")] for p in ir.iterdir() if p.name.startswith("app.") and p.suffix == ".core") if ir.exists() else []
    return {"name": name, "out": f"steps/{name}/geng", "command": str(newest(step)), "lowered": lowered}


def with_action(step: dict | str, action: str) -> dict | str:
    """A step of the binary's with what the driver does to its cache first."""
    return step if isinstance(step, str) else {**step, "action": action}


def capture_cases(jobs: int, only: list[str]) -> list[str]:
    home = WORK / "home"
    shutil.rmtree(home, ignore_errors=True)
    os.environ["GENG_HOME"] = str(run.geng_home(home))
    run.WORK = WORK / "corpus"
    target = run.TARGETS["geng-hs"]
    cases = [c for c in run.load_cases(["accept"]) if (not only or c.id in only) and run.runs_on(c, target) and all(f in target.features for f in c.requires)]
    workers = max(1, min(jobs, len(cases)))
    pool = [run.Workspace(target, i, root=WORK / "corpus") for i in range(workers)]
    free = list(pool)

    def one(case: run.Case) -> str:
        ws = free.pop()
        try:
            here = run.PackagesWorkspace(target, case) if case.packages or case.dependencies or case.application else ws
            here.stage(case)
            shutil.rmtree(here.dir / ".geng", ignore_errors=True)
            where = CAPTURES / case.kind / case.name
            env = {**(case.meta.get("build-env") or {}), **capture_env(where, home)}
            try:
                here.compile(case.entry_module, "/dev/null", 600, env)
            except subprocess.TimeoutExpired:
                return f"{case.id}: timed out"
            kept = keep_details(here.dir, where)
            if kept or here is not ws:
                return kept
            # harness/cache.py's checks 1, 5, 6a and 6b, on the binary, each
            # build's command and what it lowered kept; touching (4) changes no
            # byte the builder is given.
            root = case.root_module
            cache = here.dir / ".geng"

            def edit() -> None:
                target = here.dir / "src" / f"{root}.geng"
                target.write_text(target.read_text() + "\n\n-- harness/cache.py was here\n")

            def regrow() -> None:
                for core in cache.rglob(f"{root.replace('.', '-')}.grenc"):
                    core.unlink()

            def scribble() -> None:
                for path in [p for p in cache.rglob("*") if p.is_file()]:
                    path.write_bytes(b"not an artifact\n")

            steps = [{"name": "cold", "out": "geng", "command": str(newest(where)), "action": "none"}]
            for name, act, action in [
                ("warm", None, "none"),
                ("edit", edit, "none"),
                ("regrow", regrow, f"delete-core:{root}"),
                ("scribble", scribble, "scribble"),
            ]:
                if act:
                    act()
                step = with_action(binary_step(where, name, lambda extra: here.compile(case.entry_module, "/dev/null", 600, {**(case.meta.get("build-env") or {}), **extra}), home), action)
                if isinstance(step, str):
                    return f"{case.id}: {step}"
                steps.append(step)
            (where / "steps.json").write_text(json.dumps(steps, indent=1))
            return ""
        finally:
            free.append(ws)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return [p for p in ex.map(one, cases) if p]


# The three ways the binary writes a refused build's reports (Dnene215):
# plain, as to a pipe; colored, as to a terminal or with FORCE_COLOR set and
# not 0; and as --report=json has the command ask. An empty NO_COLOR is no
# NO_COLOR.
REPORT_MODES = {
    "plain": {"FORCE_COLOR": "0", "NO_COLOR": ""},
    "ansi": {"FORCE_COLOR": "1", "NO_COLOR": ""},
    "json": {"FORCE_COLOR": "0", "NO_COLOR": ""},
}

# What the binary writes on standard output for the command line, which waits
# for it before it says `go` (Core.Stage).
STAGED = "\0geng-refine-staged\0\n"

# The directories the command line makes for a run, which a replay needs new.
RUN_DIRECTORIES = ["GENG_JS_HANDOFF", "GENG_REFINE_STAGE"]


def captured_env(command: Path) -> dict[str, str]:
    text = command.with_name(command.name.replace("command-", "env-").replace(".json", ".txt")).read_bytes().decode()
    return dict(entry.split("=", 1) for entry in text.split("\0") if entry)


def replay(command: Path, project: Path, mode: str, base: dict[str, str]) -> subprocess.CompletedProcess:
    """The binary given a captured command again, as the command line gave
    it, in one of `REPORT_MODES`, and told to go on when it asks."""
    env = {**base, **captured_env(command), **REPORT_MODES[mode]}
    asked = json.loads(command.read_bytes().split(b"\n", 1)[0])
    asked["report-json"] = mode == "json"
    with tempfile.TemporaryDirectory(prefix="replay-", dir=WORK) as scratch:
        for name in RUN_DIRECTORIES:
            if env.get(name):
                env[name] = str(Path(scratch) / name)
                Path(env[name]).mkdir()
        if env.get("GENG_STAGE_WRITE"):
            env["GENG_STAGE_WRITE"] = env["GENG_STAGE_WRITE"].split(":", 1)[0] + ":" + str(Path(scratch) / "stage")
        # The command line's first run of `docs` stages the package for the
        # ownership checker and prints nothing; its second is this.
        env["GENG_OWN_STAGE"] = ""
        return subprocess.run(
            capped([str(docs.FORK / "geng")]), cwd=project, env=env, input=json.dumps(asked) + "\ngo\n",
            capture_output=True, text=True, timeout=600,
        )


def record_reports(where: Path, project: Path, home: Path, base: dict[str, str], refusal: Refusal | None) -> str:
    """The command captured in `where` run by the binary in each of
    `REPORT_MODES` from an empty project cache, then once more over what
    that left (`warm`): `binary.<mode>.txt` is what it wrote to standard
    error and `binary.<mode>.out.txt` to standard output. `steps.json` has
    the driver build the same, a cold and a warm build, after the command
    as it was if the refusal is of a cached package."""
    command = last_command(where)
    env = captured_env(command)
    (where / "directories.txt").write_text(env.get("GENG_OWN_PACKAGES", ""))
    (where / "held.txt").write_text("held" if env.get("GENG_REFINE_STAGE") else "")
    first = []
    if refusal and (refusal.versioned or refusal.retarget):
        asked, *rest = command.read_text().split("\n", 1)
        if refusal.cached:
            shutil.copyfile(command, where / "before.json")
            first = [{"name": "before", "out": "geng-before", "command": str(where / "before.json"), "action": "none"}]
        else:
            shutil.rmtree(inside_work(home), ignore_errors=True)
            run.geng_home(home)
        asked = json.loads(asked)
        for name, dependency in asked["dependencies"].items():
            if refusal.versioned:
                dependency["local"] = False
            if refusal.retarget and name != "core":
                for key in ("runtime", "runtime-targets", "target"):
                    dependency["outline"].pop(key, None)
                dependency["outline"].update(refusal.retarget)
        command.write_text("\n".join([json.dumps(asked), *rest]))
    for mode in [*REPORT_MODES, "warm"]:
        if mode != "warm":
            shutil.rmtree(inside_work(project / ".geng"), ignore_errors=True)
        try:
            done = replay(command, project, "plain" if mode == "warm" else mode, base)
        except subprocess.TimeoutExpired:
            return f"{where.relative_to(CAPTURES)}: the binary timed out"
        (where / f"binary.{mode}.txt").write_text(done.stderr)
        (where / f"binary.{mode}.out.txt").write_text(done.stdout.replace(STAGED, ""))
        if mode == "plain":
            keep_details(project, where)
    report = {"command": str(command), "action": "report"}
    (where / "steps.json").write_text(json.dumps([*first, {"name": "cold", "out": "geng", **report}, {"name": "warm", "out": "geng-warm", **report}], indent=1))
    return ""


def inside_work(path: Path) -> Path:
    """`path`, which is about to be removed, if it is below the bench's own
    directory; nothing else is."""
    if WORK.resolve() not in path.resolve().parents:
        sys.exit(f"!! {path} is not below {WORK}")
    return path


def capture_rejects(jobs: int, only: list[str]) -> list[str]:
    """Each reject case the node target builds, and each of `REFUSALS`, run
    once by the command line, which captures the command, and then by the
    binary alone in each way it reports (`record_reports`, §SH58, §SH63).
    What the command line printed is `cli.txt`. A project the command line
    refuses before the binary runs has no command, and is not compared; the
    output is a file, since a build of `/dev/null` stops before the checks
    of what is made."""
    target = run.TARGETS["geng-hs"]
    home = WORK / "home"
    os.environ["GENG_HOME"] = str(run.geng_home(home))
    run.WORK = WORK / "corpus"
    cases = [c for c in run.load_cases(["reject"]) if (not only or c.id in only) and run.runs_on(c, target) and all(f in target.features for f in c.requires)]
    refusals = [r for r in REFUSALS if not only or f"refusal/{r.name}" in only]
    workers = max(1, min(jobs, len(cases) + len(refusals)))
    pool = [run.Workspace(target, i, root=WORK / "corpus") for i in range(workers)]
    free = list(pool)

    def finish(where: Path, project: Path, own: Path, base: dict[str, str], proc, refusal: Refusal | None) -> str:
        (where / "cli.txt").write_text(proc.stderr)
        if not any(p.parent == where for p in commands(where)):
            (where / "by-the-command-line.txt").write_text("")
            return ""
        return record_reports(where, project, own, base, refusal)

    def one(case: run.Case) -> str:
        ws = free.pop()
        try:
            here = run.PackagesWorkspace(target, case) if case.packages or case.dependencies or case.application else ws
            here.stage(case)
            where = CAPTURES / case.kind / case.name
            # A case's own packages have its own contents under a name and
            # version another case's share, so each such case has a home of
            # its own: one cache would keep only the last built.
            own = home if here is ws else WORK / "homes" / case.name
            env = {**(case.meta.get("build-env") or {}), **capture_env(where, own), **REPORT_MODES["plain"]}
            if here is not ws:
                shutil.rmtree(own, ignore_errors=True)
                env["GENG_HOME"] = str(run.geng_home(own))
            shutil.rmtree(here.dir / ".geng", ignore_errors=True)
            try:
                proc = here.sh(target.compile_cmd(case.root_module, "app"), 600, env)
            except subprocess.TimeoutExpired:
                return f"{case.id}: timed out"
            return finish(where, here.dir, own, {**target.env(), **env}, proc, None)
        finally:
            free.append(ws)

    def refused(refusal: Refusal) -> str:
        work = WORK / "refusals" / refusal.name
        shutil.rmtree(work, ignore_errors=True)
        for path, text in refusal.files.items():
            (work / path).parent.mkdir(parents=True, exist_ok=True)
            (work / path).write_text(text)
        where = CAPTURES / "refusal" / refusal.name
        own = WORK / "homes" / f"refusal-{refusal.name}"
        shutil.rmtree(own, ignore_errors=True)
        env = {**target.env(), **refusal.env, **capture_env(where, own), **REPORT_MODES["plain"], "GENG_HOME": str(run.geng_home(own))}
        try:
            proc = subprocess.run(
                capped([*target.gren(), *refusal.args]), cwd=work / "project", env=env, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, timeout=600,
            )
        except subprocess.TimeoutExpired:
            return f"refusal/{refusal.name}: timed out"
        keep_docs(work / "project" / "docs.json", where)
        return finish(where, work / "project", own, env, proc, refusal)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return [p for p in [*ex.map(refused, refusals), *ex.map(one, cases)] if p]


def compare_reports(dirs: list[Path]) -> tuple[collections.Counter, list[str]]:
    """What the binary printed for each reject case and refusal, in each
    mode, against the driver's: the report on standard error, or that there
    is none, and the progress on standard output. A count by outcome, and
    what differs. The reports name files by the absolute paths in the same
    command, so they are compared as they are."""
    counts: collections.Counter = collections.Counter()
    differ = []
    for where in dirs:
        if not (where / "binary.plain.txt").exists():
            continue
        label = where.relative_to(CAPTURES)
        before = len(differ)
        for mode in [*REPORT_MODES, "warm"]:
            to = where / ("geng-warm" if mode == "warm" else "geng")
            report = to / f"report.{'plain' if mode == 'warm' else mode}.txt"
            pairs = [("report", where / f"binary.{mode}.txt", report.read_text() if report.exists() else "")]
            stdout = "" if mode == "json" else (to / "stdout.txt").read_text()
            pairs.append(("progress", where / f"binary.{mode}.out.txt", stdout))
            for what, binary, got in pairs:
                want = binary.read_text()
                if mode == "json" and what == "report":
                    want = in_order(want)
                if want != got:
                    differ.append(f"{label} {mode} {what}: {first_line_difference(want, got)}")
        refused = (where / "binary.plain.txt").read_text() != ""
        if len(differ) > before:
            counts["differ"] += 1
        elif refused:
            counts["refused as the binary does"] += 1
        else:
            counts["not refused by either"] += 1
    return counts, differ


def in_order(report: str) -> str:
    """The binary's JSON with a dependency's modules by name, as its plain
    report has them. It writes them as its threads finished
    (`Gren.Details.build`), so two runs of one build may differ; everything
    else is as written."""
    if '"dependency":' not in report:
        return report
    found = json.loads(report)
    if len(found.get("errors", [])) < 2:
        return report
    found["errors"].sort(key=lambda module: module["name"])
    return json.dumps(found, separators=(",", ":"), ensure_ascii=False)


def first_line_difference(want: str, got: str) -> str:
    w, g = want.split("\n"), got.split("\n")
    for i, (a, b) in enumerate(zip(w, g)):
        if a != b:
            return f"line {i + 1}: binary {a!r}, driver {b!r}"
    return f"the binary's has {len(w)} lines, the driver's {len(g)}"


def capture_scenarios() -> list[str]:
    """harness/cache.py's checks 7 and the interrupted build: two
    entrypoints sharing `Lib`, whose interface moves in a build of one of
    them, captured step by step on the binary as the corpus cases are."""
    target = run.TARGETS["geng-hs"]
    home = WORK / "home"
    problems = []

    def project(name: str) -> tuple[Path, Path]:
        work = WORK / "scenario" / name
        shutil.rmtree(work, ignore_errors=True)
        (work / "src").mkdir(parents=True)
        target.write_manifest(work)
        for module, text in [
            ("Lib", cache.LIB.format(extra="", first="")),
            ("AppA", cache.APP.format(tag="A")),
            ("AppB", cache.APP.format(tag="B")),
        ]:
            (work / "src" / f"{module}.geng").write_text(text)
        return work, CAPTURES / "scenario" / name

    def compiler(work: Path, root: str):
        return lambda extra: subprocess.run(
            capped(target.compile_cmd(root, "/dev/null")), cwd=work, env={**target.env(), **extra}, capture_output=True, timeout=600,
        )

    def moved(work: Path) -> None:
        (work / "src" / "Lib.geng").write_text(cache.LIB.format(extra="", first="Triangle\n    | "))

    def cold(work: Path, where: Path, action: str) -> dict | str:
        built = compiler(work, "AppA")(capture_env(where, home))
        if built.returncode != 0:
            return "the first build failed"
        kept = keep_details(work, where)
        return kept or {"name": "cold", "out": "geng", "command": str(newest(where)), "action": action}

    def record(where: Path, steps: list) -> None:
        bad = [s for s in steps if isinstance(s, str)]
        if bad:
            problems.append(f"{where.relative_to(CAPTURES)}: {bad[0]}")
        else:
            (where / "steps.json").write_text(json.dumps(steps, indent=1))

    # Check 7: AppB's build moves Lib's interface; AppA's sources never move.
    work, where = project("stale")
    steps = [cold(work, where, "none")]
    moved(work)
    steps.append(with_action(binary_step(where, "b", compiler(work, "AppB"), home), "none"))
    steps.append(with_action(binary_step(where, "a", compiler(work, "AppA"), home), "none"))
    record(where, steps)

    # The interrupted build: AppB's build writes Lib's new interface and its
    # record is lost; then AppA's Core file is cut to half.
    work, where = project("interrupted")
    steps = [cold(work, where, "save-record")]
    details = sorted((work / ".geng").glob("*/d.dat"))
    before = details[0].read_bytes() if details else b""
    moved(work)
    steps.append(with_action(binary_step(where, "b", compiler(work, "AppB"), home), "none"))
    if details:
        details[0].write_bytes(before)
    steps.append(with_action(binary_step(where, "a", compiler(work, "AppA"), home), "restore-record"))
    for core in (work / ".geng").rglob("AppA.grenc"):
        whole = core.read_bytes()
        core.write_bytes(whole[: len(whole) // 2])
    steps.append(with_action(binary_step(where, "truncated", compiler(work, "AppA"), home), "truncate-core:AppA"))
    record(where, steps)
    return problems


def capture_standard(package: tuple[str, Path]) -> str:
    """One standard package built as `docs.py` builds it, a project of its
    own with its dependencies given as `[sources]` paths, in a `GENG_HOME` of
    its own."""
    name, path = package
    known = docs.packages_by_name()
    work = WORK / "standard" / name
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(path / "src", work / "src")
    text = (path / "geng.toml").read_text()
    deps = sorted(docs.dependencies(path, known, set()))
    if deps and "[sources]" not in text:
        text += "\n[sources]\n" + "".join(f"{json.dumps(d)} = {{ path = {json.dumps(str(known[d]))} }}\n" for d in deps)
    (work / "geng.toml").write_text(text)
    home = WORK / "standard-home" / name
    shutil.rmtree(home, ignore_errors=True)
    where = CAPTURES / "std" / name
    env = {**docs.env(), "GENG_HOME": str(run.geng_home(home)), **capture_env(where, home)}
    done = subprocess.run(
        capped(["node", str(docs.FORK / "app"), "generate", "docs", f"--output={work / 'docs.json'}"]),
        cwd=work, env=env, capture_output=True, text=True, timeout=1800,
    )
    keep_docs(work / "docs.json", where)
    kept = keep_details(work, where)
    return kept if done.returncode == 0 else f"std/{name}: {(done.stdout + done.stderr)[-600:]}"


def capture_tree(name: str, tree: bytes, project: str, memory: str) -> str:
    """A tree exported by `git archive`, built at `project` below it with
    `make Main` in a `GENG_HOME` of its own."""
    work = WORK / name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    subprocess.run(["tar", "-x", "-C", str(work)], input=tree, check=True)
    home = WORK / f"{name}-home"
    shutil.rmtree(home, ignore_errors=True)
    where = CAPTURES / name
    env = {**docs.env(), "GENG_HOME": str(run.geng_home(home)), **capture_env(where, home)}
    done = subprocess.run(
        capped(["node", str(docs.FORK / "app"), "make", "Main", "--output=/dev/null"], memory),
        cwd=work / project, env=env, capture_output=True, text=True, timeout=3600,
    )
    kept = keep_details(work / project, where)
    return kept if done.returncode == 0 else f"{name}: {(done.stdout + done.stderr)[-600:]}"


def capture(jobs: int, only: list[str], puritty: Path | None, compiler: bool) -> None:
    shutil.rmtree(CAPTURES, ignore_errors=True)
    problems = capture_cases(jobs, only)
    problems += capture_rejects(jobs, only)
    if not only:
        problems += capture_scenarios()
    standard = [] if only else sorted(
        (path.name, path) for path in docs.packages_by_name().values() if path.parent == REPO / "std"
    )
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        problems += [p for p in ex.map(capture_standard, standard) if p]
    if puritty:
        tree = subprocess.run(["git", "-C", str(puritty), "archive", "HEAD"], capture_output=True, check=True).stdout
        problems += [p for p in [capture_tree("puritty", tree, "app/linux", "28G")] if p]
    if compiler:
        # The working tree's `compiler/` and what it builds against, staged
        # files as they are, so that a change not yet committed is measured.
        stash = subprocess.run(["git", "-C", str(REPO), "stash", "create"], capture_output=True, text=True, check=True).stdout.strip() or "HEAD"
        tree = subprocess.run(
            ["git", "-C", str(REPO), "archive", stash, "compiler/src", "compiler/cli", "compiler/node", "compiler/browse", "compiler/browse-node", "compiler/geng.toml", "compiler/stage0.env", "std", "internal"],
            capture_output=True, check=True,
        ).stdout
        problems += [p for p in [capture_tree("compiler", tree, "compiler", "24G")] if p]
    for p in problems:
        print(f"!! {p}")
    print(f"captured {len(commands())} commands")


def commands(below: Path = CAPTURES) -> list[Path]:
    """Each captured command that names dependencies, and so has
    fingerprints."""
    found = []
    for path in sorted(below.rglob("command-*.json")):
        with path.open("rb") as f:
            head = f.read(1 << 16)
        if b'"dependencies"' in head or b'"dependencies"' in path.read_bytes():
            found.append(path)
    return found


# THE DRIVER


def project(name: str, driver: str, target: run.Target) -> Path:
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(HERE / "src", where / "src")
    shutil.copyfile(HERE / driver / "Main.geng", where / "src" / "Main.geng")
    target.write_manifest(where, PACKAGES)
    return where


def build(native: bool) -> dict[str, Path]:
    os.environ.pop("GENG_HOME", None)
    js = run.TARGETS["geng-hs"]
    where = project("node", "node", js)
    sh(js.gren() + ["make", "Main", "--output=prints"], where, js.env())
    drivers = {"node": where / "prints"}
    if native:
        target = run.TARGETS["geng-c"]
        where = project("native", "native", target)
        env = {**target.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": ""}
        env.pop("GENG_MONO_STRICT", None)
        sh(target.gren() + ["make", "Main", "--output=prints"], where, env)
        drivers["native"] = where / "prints"
    return drivers


def fingerprints(kind: str, driver: Path, files: list[Path]) -> dict[Path, str]:
    """Each command's fingerprints, as `kind`'s driver writes them, read back
    by command."""
    out = WORK / "out" / kind
    shutil.rmtree(out, ignore_errors=True)
    copies = {}
    for i, path in enumerate(files):
        copy = out / f"{i:05d}.json"
        copy.parent.mkdir(parents=True, exist_ok=True)
        os.link(path, copy)
        copies[path] = copy
    listing = out / "list.txt"
    listing.write_text("".join(f"{c}\n" for c in copies.values()))
    cmd = [str(driver)] if kind == "native" else [str(run.devbox_bin() / "node"), "--max-old-space-size=8192", str(driver)]
    done = subprocess.run(capped(cmd), env={**os.environ, "BUILD_LIST": str(listing)}, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! the {kind} driver: {done.stdout}{done.stderr}")
    return {path: Path(str(copy) + ".prints.txt").read_text() for path, copy in copies.items()}


def driver_cmd(kind: str, driver: Path) -> list[str]:
    """A stack of 1 GiB, as `bench/front` runs its drivers: the canonical
    module and the constraint are walked recursively."""
    if kind == "native":
        return ["sh", "-c", f'ulimit -s 1048576 && exec "{driver}"']
    return ["sh", "-c", f'ulimit -s 1048576 && exec "{run.devbox_bin() / "node"}" --stack-size=1000000 --max-old-space-size=24000 "{driver}"']


def builds(kind: str, driver: Path, files: list[Path], jobs: int) -> list[Path]:
    """Each capture the binary built, built again by `kind`'s driver from an
    empty cache of its own: the capture's directories, the driver's files
below `geng/`. Captures that share a `GENG_HOME` share the driver's
    cache beside it and are one process's, in order; the rest are spread
    over `jobs` processes."""
    dirs = []
    lines: dict[str, list[str]] = {}
    for path in files:
        where = path.parent
        if not ((where / "d.dat").exists() or (where / "binary.plain.txt").exists()) or where in dirs:
            continue
        dirs.append(where)
        dump = where / "dump"
        foreign = sorted(str(f.relative_to(dump))[: -len(".iface.pb")] for f in dump.rglob("*.iface.pb")) if dump.exists() else []
        (where / "foreign.txt").write_text("".join(f"{str(Path(f).parent)}\t{Path(f).name}\n" for f in foreign))
        for step in steps_of(where):
            shutil.rmtree(where / step["out"], ignore_errors=True)
            (where / step["out"]).mkdir(parents=True)
            lines.setdefault((where / "home.txt").read_text().strip(), []).append(f"{where}\t{step['command']}\t{step['out']}\t{step['action']}\n")
        shutil.rmtree(where / "geng-cache", ignore_errors=True)
        (where / "geng-cache").mkdir()
    # The driver's dependency caches, beside the binary's homes, start empty.
    for home in sorted({(where / "home.txt").read_text().strip() for where in dirs}):
        shutil.rmtree(home + "-geng", ignore_errors=True)
    shards: list[list[str]] = [[] for _ in range(max(1, min(jobs, len(lines))))]
    for group in sorted(lines.values(), key=len, reverse=True):
        min(shards, key=len).extend(group)
    # The corpus's shared home, puritty and the compiler may use what one
    # process did; the others' builds are of a few modules each.
    large = {str(WORK / name) for name in ("home", "puritty-home", "compiler-home")}

    def one(numbered: tuple[int, list[str]]) -> str:
        i, shard = numbered
        listing = WORK / "out" / kind / f"builds-{i}.txt"
        listing.parent.mkdir(parents=True, exist_ok=True)
        listing.write_text("".join(shard))
        done = subprocess.run(
            capped(driver_cmd(kind, driver), "28G" if any(home in large and set(group) & set(shard) for home, group in lines.items()) else "6G"),
            env={**os.environ, "BUILD_LIST": str(listing), "BUILD_MODE": "build"}, capture_output=True, text=True,
        )
        return "" if done.returncode == 0 else f"!! the {kind} driver's builds: {done.stdout[-2000:]}{done.stderr[-2000:]}"

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(shards)) as ex:
        problems = [p for p in ex.map(one, enumerate(shards)) if p]
    if problems:
        sys.exit("\n".join(problems))
    return dirs


def steps_of(where: Path) -> list[dict]:
    """The capture's builds in order: its first, from an empty cache, and
    the steps of a sequence after it, each with what the binary lowered."""
    steps = where / "steps.json"
    if steps.exists():
        return json.loads(steps.read_text())
    return [{"name": "cold", "out": "geng", "command": str(last_command(where)), "action": "none"}]


def compare_steps(where: Path) -> tuple[int, list[str]]:
    """Each step after the first: the modules the driver compiled have to be
    the ones the binary lowered."""
    same, differ = 0, []
    for step in steps_of(where)[1:]:
        if "lowered" not in step:
            continue  # a refused build's (`compare_reports`)
        built = (where / step["out"] / "build.txt").read_text().splitlines()
        fresh = sorted(line.split(" ")[0] for line in built if line.split(" ")[-1] in ("new", "same"))
        if fresh == step["lowered"]:
            same += 1
        else:
            differ.append(f"{where.relative_to(CAPTURES)} {step['name']}: the binary lowered {step['lowered']}, the driver compiled {fresh}")
    return same, differ


def last_command(where: Path) -> Path:
    """The capture's last command that names dependencies, the build whose
    `d.dat` was kept."""
    found = [p for p in commands(where) if p.parent == where]
    return max(found, key=lambda p: p.stat().st_mtime)


def compare_dependencies(where: Path) -> tuple[int, int, int, int, list[str]]:
    """One capture's dependencies: how many modules the binary compiled
    here have its Core in the driver's cache, of how many, and how many of
    the dependencies' interfaces the binary's modules were given are the
    driver's, of how many, and what differs."""
    with last_command(where).open() as f:
        outline = json.loads(f.readline())["project-outline"]
    own = "app" if outline["type"] == "application" else outline["name"]
    label = where.relative_to(CAPTURES)
    directories = {}
    for line in (where / "geng" / "deps.txt").read_text().splitlines():
        name, directory, what = line.split(" ")
        directories[name] = None if what == "failed" else Path(directory)
    refused = {name for name, directory in directories.items() if directory is None} if (where / "binary.plain.txt").exists() else set()
    cores = ifaces = core_total = iface_total = 0
    differ = []
    dump = where / "dump"
    for package in sorted(p for p in dump.iterdir() if p.is_dir() and p.name != own and p.name not in refused) if dump.exists() else []:
        directory = directories.get(package.name)
        for core in sorted(package.glob("*.core.pb")):
            core_total += 1
            name = core.name[: -len(".core.pb")]
            mine = directory / core.name if directory else None
            if mine is not None and mine.exists() and mine.read_bytes() == core.read_bytes():
                cores += 1
            else:
                differ.append(f"{label} {package.name} {name}: Core differs")
        for iface in sorted(package.glob("*.iface.pb")):
            iface_total += 1
            name = iface.name[: -len(".iface.pb")]
            mine = where / "geng" / "deps" / package.name / iface.name
            if mine.exists() and mine.read_bytes() == iface.read_bytes():
                ifaces += 1
            else:
                differ.append(f"{label} {package.name} {name}: interface differs")
    return cores, core_total, ifaces, iface_total, differ


def compare_docs(dirs: list[Path]) -> tuple[int, int, list[str]]:
    """Each `docs.json` the binary wrote, and each dependency's
    documentation it keeps beside its artifacts (`<name>.docs`: the length in
    eight bytes and then the JSON), against the driver's, and the driver's
    read back and written again."""
    pairs = [(str(w.relative_to(CAPTURES)), (w / "binary.docs.json").read_bytes(), w / "geng") for w in dirs if (w / "binary.docs.json").exists()]
    for home in sorted({(w / "home.txt").read_text().strip() for w in dirs}):
        theirs, mine = artifacts(Path(home)), Path(home + "-geng") / "artifacts"
        if theirs is None:
            continue
        for path in sorted(mine.rglob("docs.json")):
            package = path.parent.relative_to(mine)
            data = (theirs / package.parent / f"{package.name}.docs").read_bytes()
            pairs.append((f"{Path(home).name} {package}", data[8 : 8 + int.from_bytes(data[:8], "big")], path.parent))
    differ = []
    for label, want, where in pairs:
        for name in ("docs.json", "docs.again.json"):
            got = (where / name).read_bytes() if (where / name).exists() else b""
            if got != want:
                at = next((i for i, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)))
                differ.append(f"{label} {name}: at byte {at}, binary {want[max(0, at - 60):at + 60]!r}, driver {got[max(0, at - 60):at + 60]!r}")
                break
    return len(pairs) - len(differ), len(pairs), differ


def compare_build(where: Path) -> tuple[int, int, list[str], int]:
    """One capture: how many modules the driver compiled have the binary's
    Core and interface, how many it compiled, what differs, and its
    milliseconds."""
    lines = (where / "geng" / "build.txt").read_text().splitlines()
    fresh = {}
    ms = 0
    for line in lines:
        name, what = line.split(" ", 1)
        if name == "ms":
            ms = int(what)
        elif name == "deps":
            ms += int(what)
        elif name != "cycle":
            fresh[name] = what
    compiled = sorted(n for n, w in fresh.items() if w in ("new", "same"))
    binary = {p.name[: -len(".grenc")].replace("-", "."): p for p in (where / "binary").glob("*.grenc")}
    differ = []
    same = 0
    label = where.relative_to(CAPTURES)
    for name in sorted(set(binary) - set(compiled)):
        differ.append(f"{label} {name}: the binary compiled it, the driver says {fresh.get(name, 'nothing')}")
    with last_command(where).open() as f:
        outline = json.loads(f.readline())["project-outline"]
    package = where / "dump" / ("app" if outline["type"] == "application" else outline["name"])
    for name in compiled:
        if name not in binary:
            differ.append(f"{label} {name}: the driver compiled it, the binary has no Core")
            continue
        core = where / "geng" / f"{name}.core.pb"
        iface = where / "geng" / f"{name}.iface.pb"
        want_iface = package / f"{name}.iface.pb"
        if not core.exists() or core.read_bytes() != binary[name].read_bytes():
            differ.append(f"{label} {name}: Core differs")
        elif not want_iface.exists() or iface.read_bytes() != want_iface.read_bytes():
            differ.append(f"{label} {name}: interface differs")
        else:
            same += 1
    return same, len(compiled), differ, ms


# COMPARE


def artifacts(home: Path) -> Path | None:
    found = sorted(home.glob("*/artifacts"))
    return found[0] if found else None


def check(command: Path, text: str) -> tuple[list[str], list[str], tuple[int, int]]:
    """What of one command's fingerprints is the binary's: the packages' and
    the set's, as lists of what agrees and what does not, and the driver's
    milliseconds and bytes."""
    where = command.parent
    home = Path((where / "home.txt").read_text())
    root = artifacts(home)
    same, differ = [], []
    timing = (0, 0)
    for line in text.splitlines():
        if not line:
            continue
        parts = line.split(" ")
        if parts[0] == "project":
            details = where / "d.dat"
            if not details.exists():
                continue
            data = details.read_bytes()
            want = f"{data[:8].hex()}-{data[16:32].hex()} {data[16:48].hex()}"
            got = f"{parts[1]} {parts[2]}"
            (same if want == got else differ).append(f"{where.relative_to(CAPTURES)} d.dat: want {want}, got {got}")
        elif parts[0] == "hash":
            timing = (int(parts[1]), int(parts[2]))
        else:
            name, version, print_ = parts
            file = root / Path(*name.split("/")) / version / f"{print_}.dat" if root else None
            label = f"{where.relative_to(CAPTURES)} {name} {version} {print_}"
            if file and file.exists():
                same.append(label)
            else:
                there = sorted(p.name for p in file.parent.glob("*.dat")) if file else []
                # A dependency the binary refused to build (a reject case's
                # own package, its error inside) left no file to compare.
                if there or not (where / "binary.plain.txt").exists():
                    differ.append(f"{label}: the cache has {there}")
    return same, differ, timing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--keep", action="store_true", help="reuse the captures of an earlier run")
    parser.add_argument("--only", nargs="*", default=[], help="only these cases, KIND/NAME")
    parser.add_argument("--native", action="store_true", help="run the native driver too")
    parser.add_argument("--puritty", type=Path, help="a puritty checkout, built too")
    parser.add_argument("--compiler", action="store_true", help="build the tree's compiler/ too")
    parser.add_argument("--show", type=int, default=20)
    args = parser.parse_args()
    if not args.keep:
        capture(args.jobs, args.only, args.puritty, args.compiler)
    files = commands()
    if not files:
        sys.exit("!! no command was captured")
    drivers = build(args.native)
    failed = False
    for kind, driver in drivers.items():
        texts = fingerprints(kind, driver, files)
        same, differ, ms, fed = 0, [], 0, 0
        for command in files:
            s, d, (t, b) = check(command, texts[command])
            same += len(s)
            differ += d
            ms += t
            fed += b
        print(f"{kind}: {same} of {same + len(differ)} fingerprints the same, over {len(files)} commands; "
              f"{fed / 1e6:.2f} MB hashed in {ms} ms")
        for line in differ[: args.show]:
            print(f"   {line}")
        failed = failed or bool(differ)
    for kind, driver in drivers.items():
        same, total, differ, ms = 0, 0, [], 0
        dirs = builds(kind, driver, files, args.jobs)
        for where in dirs:
            s, n, d, t = compare_build(where)
            same += s
            total += n
            differ += d
            ms += t
        print(f"{kind}: {same} of {total} modules built with the binary's Core and interface, over {len(dirs)} builds; "
              f"{ms / 1000:.1f} s building")
        dc = dct = di = dit = 0
        for where in dirs:
            c, ct, i, it, d = compare_dependencies(where)
            dc += c
            dct += ct
            di += i
            dit += it
            differ += d
        print(f"{kind}: {dc} of {dct} dependency modules the binary compiled have its Core, "
              f"{di} of {dit} dependency interfaces it gave a module are the driver's")
        written, documented, undocumented = compare_docs(dirs)
        print(f"{kind}: {written} of {documented} documentations are the binary's, and read back and written again")
        differ += undocumented
        agreed, stepped = 0, []
        for where in dirs:
            a, d = compare_steps(where)
            agreed += a
            stepped += d
        print(f"{kind}: {agreed} of {agreed + len(stepped)} later builds recompiled what the binary did")
        differ += stepped
        counts, reported = compare_reports(dirs)
        print(f"{kind}: what {sum(counts.values())} reject cases and refusals print: " + ", ".join(f"{n} {what}" for what, n in sorted(counts.items(), key=lambda kv: -kv[1])))
        differ += reported
        for line in differ[: args.show]:
            print(f"   {line}")
        failed = failed or bool(differ)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
