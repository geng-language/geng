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
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import docs  # noqa: E402
import run  # noqa: E402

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
    }


def keep_details(project: Path, where: Path) -> str:
    """The project's `d.dat`, beside its commands, or why there is none: a
    build that wrote none failed before its dependencies were loaded."""
    # A workspace's member keeps its cache below the workspace's `.geng`.
    found = sorted(project.glob(".geng/*/d.dat")) or sorted(project.parent.parent.glob(".geng/members/*/*/d.dat"))
    if not found:
        return f"{where.relative_to(CAPTURES)}: no d.dat"
    shutil.copyfile(found[0], where / "d.dat")
    return ""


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
            return keep_details(here.dir, where)
        finally:
            free.append(ws)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return [p for p in ex.map(one, cases) if p]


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
            ["git", "-C", str(REPO), "archive", stash, "compiler/src", "compiler/cli", "compiler/geng.toml", "compiler/stage0.env", "std", "internal"],
            capture_output=True, check=True,
        ).stdout
        problems += [p for p in [capture_tree("compiler", tree, "compiler", "24G")] if p]
    for p in problems:
        print(f"!! {p}")
    print(f"captured {len(commands())} commands")


def commands() -> list[Path]:
    """Each captured command that names dependencies, and so has
    fingerprints."""
    found = []
    for path in sorted(CAPTURES.rglob("command-*.json")):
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
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
