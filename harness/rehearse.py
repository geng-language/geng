#!/usr/bin/env python3
"""A release rehearsal: the gates that hold the version, run at other versions
(docs/m4-test-gaps.md §TG6.7, P11).

    ./harness/rehearse.py                 # at X.Y.7 and 1.2.3 (or (X+1).2.3)
    ./harness/rehearse.py -V 0.2.9        # at one version
    ./harness/rehearse.py --keep          # leave the scratch trees for a look

Every gate had only ever run at the version the tree was at, so two bugs met
only while cutting 0.1.1 (m4-test-gaps.md §TG1, bugs 11 and 12): a range
`bootstrap.js` wrote, which agreed with the front end's at x.y.0 alone, and a
`0.1.0` written into the simulated install's cache path. This gate does what
cutting a release does, at versions no release has had, and holds what it can
to what the tree records.

First, in this tree: the version, as `Meta.geng` has it, is written in source
code only where `release/set-version.py` writes it, or on a line of
`harness/rehearse/allowed.txt` (another program's version that happens to be
the same).

Then, for each version, in a scratch worktree of this tree's commit with its
tracked changes (`git stash create`; untracked files are not in it), under
`.harness-work/rehearse/<version>`:

1. `release/set-version.py <version>`, and the compiler built;
2. what is a digest of the standard library made again there, since no rule
   maps it: `core-proved` (refine's `core` case) and the simulation's backend
   recordings;
3. the expectation files of `corpus/resolve/` and `corpus/doc/` given the new
   version, its range and its series' floor, in the forms the compiler writes
   them (`map_expectations`), where they have this one's;
4. `resolve`, `docs`, `simulation` and `cache` run there.

A failure is a place where the version means more than its text: what the
gates would meet on the day of a release.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WORK = REPO / ".harness-work" / "rehearse"
ALLOWED = REPO / "harness" / "rehearse" / "allowed.txt"
sys.path.insert(0, str(REPO / "release"))

VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
CODE = ["*.geng", "*.hs", "*.js", "*.py", "*.sh", "*.erl", "*.c", "*.h", "*.go"]
# Records and fixtures, whose numbers are their own, and the script that
# writes the version.
NOT_CODE = ["vendor", "docs", "corpus", "bench", "harness/simulation/backend/recordings", "release/set-version.py"]
GATES = [("resolve", ["resolve.py"]), ("docs", ["docs.py"]), ("simulation", ["simulation.py"]), ("cache", ["cache.py"])]
# Cases that hold this version's behaviour by design, and from which version
# on they cannot: a resolve case's name, the first version it fails at, and
# why. Any other failure fails the rehearsal.
KNOWN = {
    "resolve": [
        (
            "compiler-range-from-gren",
            "0.6.0",
            "the hint that a range in 0.6 is Gren's numbering is given only for a range above this compiler, "
            "which 0.6 is not from Geng 0.6 on (m4-test-gaps.md §TG6.7)",
        )
    ]
}
RECORDINGS = ["hello-beam", "hello-native"]


def current(tree: Path) -> str:
    meta = (tree / "compiler" / "src" / "Meta.geng").read_text()
    parts = [re.search(rf"{p} = (\d+)", meta).group(1) for p in ("major", "minor", "patch")]
    return ".".join(parts)


def compatible(version: str) -> str:
    major, minor, _ = (int(x) for x in VERSION.match(version).groups())
    following = f"{major}.{minor + 1}.0" if major == 0 else f"{major + 1}.0.0"
    return f"{major}.{minor}.0 <= v < {following}"


def key(version: str) -> tuple[int, ...]:
    return tuple(int(x) for x in VERSION.match(version).groups())


def defaults(now: str) -> list[str]:
    """A patch past this version, and a later major with a minor and a patch."""
    major, minor, _ = (int(x) for x in VERSION.match(now).groups())
    return [f"{major}.{minor}.7", f"{max(major + 1, 1)}.2.3"]


def env() -> dict:
    e = dict(os.environ)
    e["PATH"] = f"{REPO}/compiler/.devbox/nix/profile/default/bin:{REPO}/.devbox/nix/profile/default/bin:{e.get('PATH', '')}"
    e.pop("GENG_HOME", None)
    return e


def capped(cmd: list[str], memory: str = "30G") -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={memory}", *cmd]


def allowed_check(now: str) -> list[str]:
    """Each line of source code with this version that set-version does not
    write and allowed.txt does not list."""
    allowed = []
    for line in ALLOWED.read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            path, _, text = line.partition("\t")
            allowed.append((path, text))
    hits = subprocess.run(
        ["git", "grep", "-nF", now, "--", *CODE, *[f":!{p}" for p in NOT_CODE]],
        cwd=REPO, capture_output=True, text=True,
    ).stdout.splitlines()
    problems = []
    for hit in hits:
        path, _, rest = hit.partition(":")
        _, _, text = rest.partition(":")
        if path == "std/core/src/Geng.geng":
            continue  # Geng.version and its example, which set-version writes
        if not any(path == p and t in text for p, t in allowed):
            problems.append(f"{path}: {text.strip()}")
    return problems


def run(cmd: list[str], cwd: Path, log: Path, timeout: int) -> bool:
    with log.open("a") as out:
        out.write(f"$ {' '.join(cmd)}\n")
        out.flush()
        try:
            return subprocess.run(cmd, cwd=cwd, env=env(), stdout=out, stderr=subprocess.STDOUT, timeout=timeout).returncode == 0
        except subprocess.TimeoutExpired:
            out.write(f"timed out after {timeout}s\n")
            return False


def scratch(version: str) -> Path:
    """A worktree of this tree's commit and tracked changes, set to VERSION."""
    tree = WORK / version
    if tree.exists():
        subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=REPO, capture_output=True)
        shutil.rmtree(tree, ignore_errors=True)
    subprocess.run(["git", "worktree", "prune"], cwd=REPO, check=True)
    commit = subprocess.run(["git", "stash", "create"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    commit = commit or "HEAD"
    WORK.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "worktree", "add", "-q", "--detach", str(tree), commit], cwd=REPO, check=True)
    (tree / "vendor").symlink_to(REPO / "vendor")
    for d in (".devbox", "compiler/.devbox"):
        shutil.copytree(REPO / d, tree / d, symlinks=True)
    # The compiler that builds the tree's, as the last build's does here: with
    # none, the build starts from stage 0, which the `stage0` gate holds.
    shutil.copy2(REPO / "compiler" / "app", tree / "compiler" / "app")
    return tree


def floor(version: str) -> str:
    major, minor, _ = VERSION.match(version).groups()
    return f"{major}.{minor}.0"


def map_expectations(tree: Path, now: str, version: str) -> int:
    """The resolve and doc expectation files, given VERSION where they have
    this one. A case's inputs (its app/, repos/, src/ and case.json) keep
    theirs, since a manifest asking for this version still builds.

    In resolve's reports only the forms the compiler writes are mapped, since
    a fixture's own tags and versions may be the same number: the range a
    standard dependency is given, the `geng = "X.Y.0 <= v"` that `geng init`
    writes and the reports suggest (the series' floor, not the version), the
    compiler's version in a report, and the cache's directory, which a report
    may wrap after its `ng/`. `geng doc`'s headings name only standard
    packages, so every one is mapped."""
    forms = [
        (re.escape(compatible(now)), compatible(version)),
        (re.escape(f'geng = "{floor(now)} <= v"'), f'geng = "{floor(version)} <= v"'),
        (re.escape(f"compiler with version {now},"), f"compiler with version {version},"),
        (r"(?<=ng/)" + re.escape(now) + r"(?=/)", version),
    ]
    changed = 0
    for case in sorted((tree / "corpus" / "resolve").iterdir()):
        for f in sorted(case.iterdir()):
            if f.is_file() and f.name != "case.json":
                text = f.read_text()
                new = text
                for pattern, repl in forms:
                    new = re.sub(pattern, repl.replace("\\", "\\\\"), new)
                if new != text:
                    f.write_text(new)
                    changed += 1
    for f in sorted((tree / "corpus" / "doc").glob("cases/*/expected.*")):
        text = f.read_text()
        new = text.replace(now, version)
        if new != text:
            f.write_text(new)
            changed += 1
    return changed


def rehearse(version: str, now: str, jobs: int, keep: bool) -> list[str]:
    started = time.time()
    log_dir = WORK / f"{version}-logs"
    shutil.rmtree(log_dir, ignore_errors=True)
    log_dir.mkdir(parents=True)
    tree = scratch(version)
    failed = []

    def step(name: str, cmd: list[str], cwd: Path, timeout: int = 3600) -> bool:
        log = log_dir / f"{name}.log"
        ok = run(cmd, cwd, log, timeout)
        if not ok and name in KNOWN:
            cases = re.findall(r"^\[ FAIL \] (\S+)$", log.read_text(), re.M)
            known = {case: why for case, since, why in KNOWN[name] if key(version) >= key(since)}
            if cases and all(c in known for c in cases):
                for c in cases:
                    print(f"     {version} {name}: {c} fails, as expected: {known[c]}", flush=True)
                ok = True
        print(f"{'ok  ' if ok else 'FAIL'} {version} {name}", flush=True)
        if not ok:
            failed.append(f"{version} {name} ({(log_dir / f'{name}.log').relative_to(REPO)})")
        return ok

    if not step("set-version", [sys.executable, "release/set-version.py", version], tree):
        return failed
    if not step("build", capped(["devbox", "run", "build"], "20G"), tree / "compiler", 1800):
        return failed
    said = subprocess.run(
        ["compiler/app", "--version"], cwd=tree, env={**env(), "GENG_BIN": str(tree / "compiler" / "geng")}, capture_output=True, text=True
    ).stdout.strip()
    if said != version:
        failed.append(f"{version}: the built compiler says {said!r}")
        print(f"FAIL {version} the built compiler says {said!r}")
        return failed
    step("core-proved", capped([sys.executable, "harness/refine.py", "-f", "core"]), tree)
    for project in RECORDINGS:
        out = log_dir / "recorded" / project
        if step(f"record {project}", capped(["harness/simulation/backend/record.sh", f"harness/simulation/backend/projects/{project}", str(out)], "8G"), tree):
            recording = tree / "harness" / "simulation" / "backend" / "recordings" / project
            shutil.rmtree(recording)
            shutil.copytree(out, recording, symlinks=True)
    print(f"     {version}: {map_expectations(tree, now, version)} expectation file(s) given {version}", flush=True)
    for name, script in GATES:
        cmd = [sys.executable, f"harness/{script[0]}", *script[1:]]
        if name == "cache":
            cmd += ["-j", str(jobs)]
        step(name, capped(cmd), tree, 5400)
    if not keep:
        subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=REPO, capture_output=True)
    print(f"     {version}: {round(time.time() - started)}s", flush=True)
    return failed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("-V", "--version", action="append", help="a version to rehearse; more than one may be given")
    ap.add_argument("-j", "--jobs", type=int, default=3, help="cache.py's jobs")
    ap.add_argument("--keep", action="store_true", help="leave the scratch trees")
    args = ap.parse_args()
    now = current(REPO)
    versions = args.version or defaults(now)
    for v in versions:
        if not VERSION.match(v) or v == now:
            sys.exit(f"{v!r} is not a version other than this tree's {now}")

    failed = []
    problems = allowed_check(now)
    for p in problems:
        print(f"FAIL {now} is written where set-version does not write it: {p}")
    if problems:
        failed.append(f"{len(problems)} line(s) with {now} not in {ALLOWED.relative_to(REPO)}")
    else:
        print(f"ok   {now} is written only where set-version writes it, or {ALLOWED.relative_to(REPO)} allows it")
    for v in versions:
        failed += rehearse(v, now, args.jobs, args.keep)
    subprocess.run(["git", "worktree", "prune"], cwd=REPO)
    if failed:
        print(f"rehearse: {len(failed)} failed: " + "; ".join(failed))
        return 1
    print(f"rehearse: {now} is written only where it should be, and {', '.join(versions)} pass resolve, docs, simulation and cache")
    return 0


if __name__ == "__main__":
    sys.exit(main())
