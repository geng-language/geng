#!/usr/bin/env python3
"""docs/m4-self-host.md §SH40 to §SH42: the front ported to Geng, against
the Haskell's, over the corpus, the standard packages and, if asked,
puritty.

    ./run.py [--jobs N] [--keep] [--only KIND/NAME ...] [--show N] [--puritty CHECKOUT]
             [--native] [--times [--keep-times]]

1. **Dump.** Every accept and reject case is compiled by the tree's compiler
   with `GENG_DUMP_CANONICAL` and `GENG_DUMP_INTERFACE` naming one directory
   of the case's own, in a `GENG_HOME` made empty for the run, so that the
   standard packages a case is the first to need are dumped too. Each module
   canonicalize sees leaves `<package>/<Module>.source.geng`, `.imports.pb`
   and its imports' `.iface.pb`, and what canonicalize made of it,
   `<Module>.can.txt` or `<Module>.can-errors.txt`. Then every standard
   package is built as `harness/docs.py` builds it, a project of its own in
   a `GENG_HOME` of its own, and dumped below `std/<name>`; a dependency
   dumped by several is compared once. With `--puritty`, the checkout's
   last commit is exported (`git archive`), and its `Main` built and dumped
   below `puritty/app`: its `Main` shows as 664 MB, which with its
   constraint takes the driver some 19 GB and several minutes, so it is not dumped
   unless asked.
2. **The front.** `node/Main.geng`, and with `--native` `native/Main.geng`
   too, read each directory's modules and write what the front makes of
   each below `OUT/<driver>`: the canonical text or its errors, and for a
   canonical module its constraint's dump and its solve (§SH41), and each
   phase's milliseconds, `.times.txt`.
3. **Compare.** Each module's file has to be the Haskell's, the same name and
   the same bytes. The run prints how many are, and the first `--show`
   (default 20) that are not, each with the first line that differs and
   where in it.

`--keep` reuses the dumps of an earlier run, for work on the Geng side only.
`--times` (§SH42) builds everything again with only `GENG_DUMP_FRONT_TIMES`,
below `times/`, one build at a time, runs both drivers one directory at a
time, and prints each group's phases, the binary's beside the drivers';
`--keep-times` reuses that build.
Every build and run is in an 8 GB scope but puritty's: 28 GB for its
build, 24 GB for the driver on it.
"""

import argparse
import collections
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
# The oracle is the compiler binary, which only this asks for (m4-self-host.md
# §SH78).
os.environ["GENG_FRONT"] = "binary"
sys.path.insert(0, str(REPO / "harness"))
import docs  # noqa: E402
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-front"
DUMPS = WORK / "dumps"
TIMES = WORK / "times"
OUT = WORK / "out"
# Where the dumps go and what is dumped: the binary's dumps, or, for
# `--times`, only its front's times (`GENG_DUMP_FRONT_TIMES`), from a build
# that writes nothing else, since the dumps slow it.
ROOT = DUMPS
DUMP_VARS = ("GENG_DUMP_CANONICAL", "GENG_DUMP_INTERFACE", "GENG_DUMP_SOLVE")


def dump_env(where: str, brief: bool = False) -> dict[str, str]:
    if ROOT == TIMES:
        return {"GENG_DUMP_FRONT_TIMES": where}
    env = {var: where for var in DUMP_VARS}
    if brief:
        env["GENG_DUMP_SOLVE_BRIEF"] = "1"
    return env
PACKAGES = {
    "github.com/geng-language/front": REPO / "internal" / "front",
    "github.com/geng-language/solve": REPO / "internal" / "solve",
    "github.com/geng-language/core-wire": run.WIRE_PKG,
}
RESULTS = (".can.txt", ".can-errors.txt")


def capped(cmd: list[str], memory: str = "8G") -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={memory}", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


# DUMP


def dump_puritty(checkout: Path) -> str:
    """puritty's `Main`, from the checkout's last commit (`git archive`, so
    that neither its tree nor its cache is touched), built in a `GENG_HOME`
    of its own and dumped below `puritty/app`."""
    work = WORK / "puritty"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    tree = subprocess.run(["git", "-C", str(checkout), "archive", "HEAD"], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(work)], input=tree, check=True)
    where = str(ROOT / "puritty" / "app")
    home = WORK / "puritty-home"
    shutil.rmtree(home, ignore_errors=True)
    # The solved text of puritty's `Main` in full is gigabytes, so it is
    # compared brief.
    env = {**docs.env(), "GENG_HOME": str(run.geng_home(home)), **dump_env(where, brief=True)}
    done = subprocess.run(
        capped(["node", str(docs.FORK / "app"), "make", "Main", "--output=/dev/null"], "28G"),
        cwd=work / "app" / "linux", env=env, capture_output=True, text=True, timeout=3600,
    )
    return "" if done.returncode == 0 else f"puritty: {(done.stdout + done.stderr)[-600:]}"


def dump(jobs: int, only: list[str], puritty: Path | None) -> None:
    shutil.rmtree(ROOT, ignore_errors=True)
    home = WORK / "home"
    shutil.rmtree(home, ignore_errors=True)
    os.environ["GENG_HOME"] = str(run.geng_home(home))
    # The workspaces' warming builds dump too, into a directory of their own.
    os.environ.update(dump_env(str(ROOT / "_warm")))
    run.WORK = WORK / "corpus"
    target = run.TARGETS["geng-hs"]
    cases = [c for c in run.load_cases(["accept", "reject"]) if not only or c.id in only]
    workers = max(1, min(jobs, len(cases)))
    pool = [run.Workspace(target, i, root=WORK / "corpus") for i in range(workers)]
    free = list(pool)

    def one(case: run.Case) -> str:
        ws = free.pop()
        try:
            here = run.PackagesWorkspace(target, case) if case.packages or case.dependencies or case.application else ws
            here.stage(case)
            # The project's own cache, so that each case's modules are
            # canonicalized, and dumped, again; the dependencies' cache is
            # `GENG_HOME`'s, and stays.
            shutil.rmtree(here.dir / ".geng", ignore_errors=True)
            root = case.root_module if case.kind == "reject" else case.entry_module
            where = str(ROOT / case.kind / case.name)
            env = {**(case.meta.get("build-env") or {}), **dump_env(where)}
            try:
                here.compile(root, "/dev/null", 600, env)
            except subprocess.TimeoutExpired:
                return f"{case.id}: timed out"
            return ""
        finally:
            free.append(ws)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        problems = [p for p in ex.map(one, cases) if p]
    standard = [] if only else standard_packages()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        problems += [p for p in ex.map(dump_standard, standard) if p]
    if puritty:
        problems += [p for p in [dump_puritty(puritty)] if p]
    for p in problems:
        print(f"!! {p}")
    print(f"dumped {len(cases)} cases, {len(standard)} standard packages{' and puritty' if puritty else ''}" + ("" if ROOT == TIMES else f", {len(modules())} modules"))


def standard_packages() -> list[tuple[str, Path]]:
    """Each standard package, by its directory's name and its checkout."""
    std = REPO / "std"
    return sorted((path.name, path) for path in docs.packages_by_name().values() if path.parent == std)


def dump_standard(package: tuple[str, Path]) -> str:
    """One standard package built as `docs.py` builds it, a project of its
    own with its dependencies given as `[sources]` paths, in a `GENG_HOME` of
    its own, so that its dependencies are canonicalized, and dumped, too."""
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
    where = str(ROOT / "std" / name)
    home = WORK / "standard-home" / name
    shutil.rmtree(home, ignore_errors=True)
    env = {**docs.env(), "GENG_HOME": str(run.geng_home(home)), **dump_env(where)}
    done = subprocess.run(
        capped(["node", str(docs.FORK / "app"), "generate", "docs", f"--output={work / 'docs.json'}"]),
        cwd=work, env=env, capture_output=True, text=True, timeout=1800,
    )
    return "" if done.returncode == 0 else f"std/{name}: {(done.stdout + done.stderr)[-600:]}"


def modules() -> list[tuple[Path, str, str]]:
    """Each dumped module that canonicalize gave a result for: its case's
    directory, its package and its name."""
    found = []
    # A standard package's dependencies are dumped with each package that
    # needs them: one copy of each source is enough.
    seen = set()
    for source in sorted(DUMPS.rglob("*.source.geng")):
        name = source.name[: -len(".source.geng")]
        if not any((source.parent / (name + r)).exists() for r in RESULTS):
            continue
        case = next(p for p in [DUMPS / "_warm", *DUMPS.glob("*/*")] if p in source.parents)
        package = str(source.parent.relative_to(case))
        if case.parent == DUMPS / "std":
            key = (package, name, source.read_bytes())
            if key in seen:
                continue
            seen.add(key)
        found.append((case, package, name))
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
    """The node driver, and with `native` the native one, under clang as
    `bench/solve` builds its own: each one's executable."""
    for var in ("GENG_HOME", "GENG_DUMP_FRONT_TIMES", *DUMP_VARS):
        os.environ.pop(var, None)
    js = run.TARGETS["geng-hs"]
    where = project("node", "node", js)
    sh(js.gren() + ["make", "Main", "--output=front"], where, js.env())
    drivers = {"node": where / "front"}
    if native:
        target = run.TARGETS["geng-c"]
        where = project("native", "native", target)
        env = {**target.env(), "GENG_CC": str(run.devbox_bin() / "clang"), "GENG_CFLAGS": ""}
        env.pop("GENG_MONO_STRICT", None)
        sh(target.gren() + ["make", "Main", "--output=front"], where, env)
        drivers["native"] = where / "front"
    return drivers


def driver(kind: str, front: Path, heap: int) -> list[str]:
    """A stack of 1 GiB, as the compiler's worker runs its pure work with
    (D645): the canonical module and the constraint are walked
    recursively."""
    if kind == "native":
        return ["sh", "-c", f'ulimit -s 1048576 && exec "{front}"']
    return ["sh", "-c", f'ulimit -s 1048576 && exec "{run.devbox_bin() / "node"}" --stack-size=1000000 --max-old-space-size={heap} "{front}"']


# An elaboration whose text is longer than this is not written by the driver
# (puritty's `Main`'s is a gigabyte, which node cannot hold): its Core is
# compared instead.
ELAB_LIMIT = 256 * 1024 * 1024


def elab_flag(binary: Path) -> str:
    return "\t-elab" if binary.exists() and binary.stat().st_size > ELAB_LIMIT else ""


def canonicalize(kind: str, front: Path, case: Path, entries: list[tuple[str, str]]) -> str:
    out = OUT / kind / case.relative_to(DUMPS)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    listing = out / "modules.tsv"
    listing.write_text("".join(f"{p}\t{m}{elab_flag(case / p / (m + '.elab.txt'))}\n" for p, m in entries))
    env = {**os.environ, "FRONT_IN": str(case), "FRONT_OUT": str(out), "FRONT_LIST": str(listing)}
    # puritty's `Main` shows as 664 MB of text, which with its constraint
    # solved takes 19.4 GB on node.
    if case.parent == DUMPS / "puritty":
        env["FRONT_BRIEF"] = "1"
        cmd = capped(driver(kind, front, 20000), "24G")
    else:
        cmd = capped(driver(kind, front, 6144))
    done = subprocess.run(cmd, env=env, capture_output=True, text=True)
    return "" if done.returncode == 0 else (done.stdout + done.stderr).strip()


# COMPARE


def first_difference(want: bytes, got: bytes) -> str:
    wl, gl = want.decode().split("\n"), got.decode().split("\n")
    n = next((i for i in range(min(len(wl), len(gl))) if wl[i] != gl[i]), min(len(wl), len(gl)))
    w, g = (wl[n] if n < len(wl) else ""), (gl[n] if n < len(gl) else "")
    c = next((i for i in range(min(len(w), len(g))) if w[i] != g[i]), min(len(w), len(g)))
    lo = max(0, c - 60)
    return f"line {n + 1}, column {c + 1}\n   haskell …{w[lo:c + 100]}\n   geng    …{g[lo:c + 100]}"


def first_byte(want: bytes, got: bytes) -> str:
    n = next((i for i in range(min(len(want), len(got))) if want[i] != got[i]), min(len(want), len(got)))
    return f"{len(want)} bytes, the port's {len(got)}, first apart at byte {n}"


def compare(kind: str, front: Path, jobs: int) -> tuple[tuple[int, list[str]], tuple[int, list[str]], tuple[int, list[str]], tuple[int, list[str]], tuple[int, list[str]], tuple[int, list[str]]]:
    """One driver's canonical modules, the constraints of those the binary
    solved, what `Geng.Solve` made of the port's constraint, the instances
    resolved where the binary resolved them, the Core where it lowered
    (§SH44), and the module's own interface where it compiled (§SH48): each
    how many are the same, and what differs."""
    by_case = collections.defaultdict(list)
    for case, package, name in modules():
        by_case[case].append((package, name))
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
        failed = dict(zip(by_case, ex.map(lambda c: canonicalize(kind, front, c, by_case[c]), by_case)))
    same, differ = 0, []
    solved, unsolved = 0, []
    right, wrong = 0, []
    resolved, unresolved = 0, []
    lowered, unlowered = 0, []
    faced, unfaced = 0, []
    for case, entries in by_case.items():
        if failed[case]:
            differ.append(f"{case.relative_to(DUMPS)}: the driver failed: {failed[case][:400]}")
            continue
        out = OUT / kind / case.relative_to(DUMPS)
        for package, name in entries:
            label = f"{case.relative_to(DUMPS)}/{package}/{name}"
            want = next(case / package / (name + r) for r in RESULTS if (case / package / (name + r)).exists())
            made = [p for p in (out / package).glob(name + ".*.txt") if p.name[len(name):] in (*RESULTS, ".parse-errors.txt")]
            if not made:
                differ.append(f"{label}: nothing written")
            elif made[0].name != want.name:
                differ.append(f"{label}: wrote {made[0].name}, the binary {want.name}\n   {made[0].read_text()[:300]}")
            elif made[0].read_bytes() != want.read_bytes():
                differ.append(f"{label}{want.name[len(name):]}: {first_difference(want.read_bytes(), made[0].read_bytes())}")
            else:
                same += 1
            constraint = case / package / (name + ".solve.pb")
            if constraint.exists():
                mine = out / package / (name + ".solve.pb")
                if not mine.exists():
                    unsolved.append(f"{label}.solve.pb: nothing written")
                elif mine.read_bytes() != constraint.read_bytes():
                    unsolved.append(f"{label}.solve.pb: {first_byte(constraint.read_bytes(), mine.read_bytes())}")
                else:
                    solved += 1
                text = case / package / (name + ".solved.txt")
                mine = out / package / (name + ".solved.txt")
                if text.exists():
                    if not mine.exists():
                        wrong.append(f"{label}.solved.txt: nothing written")
                    elif mine.read_bytes() != text.read_bytes():
                        wrong.append(f"{label}.solved.txt: {first_difference(text.read_bytes(), mine.read_bytes())}")
                    else:
                        right += 1
                verdict = resolution(case / package, out / package, name)
                if verdict is None:
                    pass
                elif verdict:
                    unresolved.append(f"{label}{verdict}")
                else:
                    resolved += 1
                core = case / package / (name + ".core.pb")
                if core.exists():
                    mine = out / package / (name + ".core.pb")
                    if not mine.exists():
                        other = out / package / (name + ".core.txt")
                        unlowered.append(f"{label}.core.pb: nothing written" + (f": {other.read_text()[:300]}" if other.exists() else ""))
                    elif mine.read_bytes() != core.read_bytes():
                        unlowered.append(f"{label}.core.pb: {first_byte(core.read_bytes(), mine.read_bytes())}")
                    else:
                        lowered += 1
                    iface = case / package / (name + ".iface.pb")
                    if iface.exists():
                        mine = out / package / (name + ".iface.pb")
                        if not mine.exists():
                            unfaced.append(f"{label}.iface.pb: nothing written")
                        elif mine.read_bytes() != iface.read_bytes():
                            unfaced.append(f"{label}.iface.pb: {first_byte(iface.read_bytes(), mine.read_bytes())}")
                        else:
                            faced += 1
    return (same, differ), (solved, unsolved), (right, wrong), (resolved, unresolved), (lowered, unlowered), (faced, unfaced)


PORTED = (b"instances", b"capabilities", b"patterns", b"literals", b"main")


def resolution(binary: Path, driver: Path, name: str) -> str | None:
    """`None` where the binary wrote nothing after the solve that the port
    makes (§SH44), `""` where the driver wrote what the binary did, and what
    differs otherwise: `.elab.txt`, and `.refused.txt` when the phase that
    refused is one ported."""
    wanted = []
    if elab_flag(binary / (name + ".elab.txt")):
        pass
    elif (binary / (name + ".elab.txt")).exists():
        wanted.append(".elab.txt")
    refused = binary / (name + ".refused.txt")
    if refused.exists() and refused.read_bytes().split(b"\n", 1)[0] in PORTED:
        wanted.append(".refused.txt")
    if not wanted:
        return None
    for suffix in wanted:
        want = binary / (name + suffix)
        mine = driver / (name + suffix)
        if not mine.exists():
            other = [s for s in (".elab.txt", ".refused.txt") if (driver / (name + s)).exists()]
            return f"{suffix}: nothing written" + (f", but {other[0]}" if other else "")
        if mine.read_bytes() != want.read_bytes():
            return f"{suffix}: {first_difference(want.read_bytes(), mine.read_bytes())}"
    return ""


# TIMES

# `core types` is the binary's alone: its solve leaves the Core node types
# lazy, and `.later.ns` forces them first (§SH44); the drivers' solve builds
# them.
PHASES = ("parse", "canonicalize", "constrain and solve", "core types", "resolve", "checks", "lower")


def group(case: Path, package: str, name: str) -> str:
    if case.parent == DUMPS / "puritty":
        return "puritty's `Main`" if (package, name) == ("app", "Main") else "puritty's other modules"
    return "the standard packages" if case.parent == DUMPS / "std" else "the corpus"


def binary_times(case: Path, package: str, name: str) -> dict[str, float] | None:
    """The binary's phases for one module, in seconds, from its times-only
    build; `None` where it timed nothing."""
    where = TIMES / case.relative_to(DUMPS) / package
    lines = []
    for ext in ("parse", "front", "later"):
        path = where / f"{name}.{ext}.ns"
        if path.exists():
            lines += path.read_text().split("\n")
    phases = dict((k, int(v) / 1e9) for k, v in (line.split(" ") for line in lines if line))
    if "parse" not in phases:
        return None
    return {
        "parse": phases["parse"],
        "canonicalize": phases.get("canonicalize", 0.0),
        "constrain and solve": phases.get("constrain-solve", 0.0),
        "core types": phases.get("core-types", 0.0),
        "resolve": phases.get("resolve", 0.0),
        "checks": phases.get("checks", 0.0),
        "lower": phases.get("lower", 0.0),
    }


def driver_times(kind: str, case: Path, package: str, name: str) -> dict[str, float] | None:
    path = OUT / kind / case.relative_to(DUMPS) / package / f"{name}.times.txt"
    if not path.exists():
        return None
    phases = dict((k, int(v) / 1e3) for k, v in (line.split(" ") for line in path.read_text().split("\n") if line))
    return {
        "parse": phases["parse"],
        "canonicalize": phases.get("canonicalize", 0.0),
        "constrain and solve": phases.get("constrain", 0.0) + phases.get("solve", 0.0),
        "core types": 0.0,
        "resolve": phases.get("resolve", 0.0),
        "checks": phases.get("checks", 0.0),
        "lower": phases.get("lower", 0.0),
    }


def report_times(kinds: list[str]) -> None:
    """Each group's phases, summed over the modules every side timed."""
    sums: dict[str, dict[str, dict[str, float]]] = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(float)))
    counts: dict[str, int] = collections.Counter()
    for case, package, name in modules():
        sides = {"binary": binary_times(case, package, name), **{k: driver_times(k, case, package, name) for k in kinds}}
        if any(v is None for v in sides.values()):
            continue
        g = group(case, package, name)
        counts[g] += 1
        for side, phases in sides.items():
            for phase, t in phases.items():
                sums[g][side][phase] += t
    sides = ["binary", *kinds]
    print("\n| modules | phase | " + " | ".join(sides) + " |")
    print("|---|---|" + "---:|" * len(sides))
    for g in ("the corpus", "the standard packages", "puritty's other modules", "puritty's `Main`"):
        if not counts[g]:
            continue
        for phase in (*PHASES, "all"):
            cells = [sum(sums[g][side].values()) if phase == "all" else sums[g][side][phase] for side in sides]
            label = f"{g}, {counts[g]}" if phase == PHASES[0] else ""
            print(f"| {label} | {phase} | " + " | ".join(f"{c:.2f} s" for c in cells) + " |")
    report_interfaces(kinds)


def report_interfaces(kinds: list[str]) -> None:
    """How long each driver took to decode the interfaces its modules import
    (§SH46): the bytes, the same for every driver, and the time. The binary
    reads its own `.greni` instead, which no dump times."""
    sums: dict[str, dict[str, float]] = collections.defaultdict(lambda: collections.defaultdict(float))
    for case, package, name in modules():
        g = group(case, package, name)
        for kind in kinds:
            path = OUT / kind / case.relative_to(DUMPS) / package / f"{name}.interfaces.txt"
            if not path.exists():
                continue
            read = dict((k, int(v)) for k, v in (line.split(" ") for line in path.read_text().split("\n") if line))
            sums[g][kind] += read["decode"] / 1e3
            sums[g][f"{kind} bytes"] += read["bytes"]
    print("\n| modules | interfaces read | " + " | ".join(kinds) + " |")
    print("|---|---:|" + "---:|" * len(kinds))
    for g in ("the corpus", "the standard packages", "puritty's other modules", "puritty's `Main`"):
        if not sums[g]:
            continue
        mb = sums[g][f"{kinds[0]} bytes"] / 1e6
        print(f"| {g} | {mb:.1f} MB | " + " | ".join(f"{sums[g][k]:.2f} s" for k in kinds) + " |")


def main() -> int:
    global ROOT
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--keep", action="store_true", help="reuse an earlier run's dumps")
    parser.add_argument("--only", nargs="*", default=[], help="cases to dump, as accept/NAME or reject/NAME")
    parser.add_argument("--show", type=int, default=20, help="how many differences to print")
    parser.add_argument("--puritty", type=Path, help="a puritty checkout, whose last commit's Main is dumped too")
    parser.add_argument("--native", action="store_true", help="run the native driver too")
    parser.add_argument("--times", action="store_true", help="time the binary's front and both drivers', one build or driver at a time")
    parser.add_argument("--keep-times", action="store_true", help="with --times, reuse an earlier run's times-only build")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    jobs = 1 if args.times else args.jobs
    if not args.keep:
        dump(args.jobs, args.only, args.puritty)
    if args.times and not args.keep_times:
        ROOT = TIMES
        dump(1, args.only, args.puritty)
        ROOT = DUMPS
    drivers = build(args.native or args.times)
    failed = False
    for kind, front in drivers.items():
        (same, differ), (solved, unsolved), (right, wrong), (resolved, unresolved), (lowered, unlowered), (faced, unfaced) = compare(kind, front, jobs)
        print(f"{kind}: {same} of {same + len(differ)} modules the same")
        for d in differ[: args.show]:
            print(f"  {d}")
        print(f"{kind}: {solved} of {solved + len(unsolved)} constraints the same")
        for d in unsolved[: args.show]:
            print(f"  {d}")
        print(f"{kind}: {right} of {right + len(wrong)} solves the same")
        for d in wrong[: args.show]:
            print(f"  {d}")
        print(f"{kind}: {resolved} of {resolved + len(unresolved)} resolves the same")
        for d in unresolved[: args.show]:
            print(f"  {d}")
        print(f"{kind}: {lowered} of {lowered + len(unlowered)} lowerings the same")
        for d in unlowered[: args.show]:
            print(f"  {d}")
        print(f"{kind}: {faced} of {faced + len(unfaced)} interfaces the same")
        for d in unfaced[: args.show]:
            print(f"  {d}")
        failed = failed or bool(differ or unsolved or wrong or unresolved or unlowered or unfaced)
    if args.times:
        report_times(list(drivers))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
