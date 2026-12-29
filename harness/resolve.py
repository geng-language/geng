#!/usr/bin/env python3
"""Where packages come from, held to its corpus. `docs/packaging.md` K6, K9;
`docs/m1b-manifest.md` §MF8.

    ./harness/resolve.py              # every case under corpus/resolve/
    ./harness/resolve.py -f moved -v  # the ones whose name contains "moved", with diffs
    ./harness/resolve.py --record     # write an expectation file that is missing

A resolution case is not a program, so `run.py`'s shapes do not fit it: what it
checks is what `geng` fetched, what it wrote to `geng.lock`, and what it refused.
Each case is a directory:

    corpus/resolve/<name>/case.json     title, backs, the repositories and the steps
    corpus/resolve/<name>/repos/<path>/<snapshot>/   a repository's tree at each commit
    corpus/resolve/<name>/app/          the project `geng` is run in; without
                                        one, an empty directory (`geng init`)
    corpus/resolve/<name>/config/       optional: the user's configuration directory,
                                        `geng/config.toml` for machine-wide `[sources]`
    corpus/resolve/<name>/*.txt         what a step compares against

`"app-git": ["v1.0.0"]` in `case.json` makes `app/` a git repository of its
own, one commit with these tags, as a package being published is; without it,
`app/` is a directory in no repository but the one the work directory is in.
`"app-remote": "git@git.test:acme/tools.git"` gives that repository an `origin`
with this URL, as a clone has; nothing is fetched from it.

The repositories are made fresh for every run, one commit per snapshot in
order, with a fixed author and fixed dates, so a commit's hash is the same on
every machine and a lock file can be compared byte for byte. `case.json` names
each snapshot's tags:

    "repos": { "acme/widget": { "1": ["v1.0.0"], "2": ["v1.1.0"] } }

They are served by a `git daemon` on a free local port, under the host
`git.test`, which no machine resolves, so a case can only reach them through a
`[sources]` entry. `{GIT}` in the project's `geng.toml`, or in any file of a
case's `config/`, is the daemon's URL. `config/git/config` is git's own, and an
`insteadOf` there reaches git as a user's `~/.gitconfig` does.

A step is one of:

    {"geng": ["make", "Main"], "exit": 0}           run the compiler's front end
    {"geng": [...], "exit": 1, "report": "x.txt"}    and compare what it printed
    {"geng": [...], "in": "game"}                    in a directory below app/: a
                                                    workspace's member (Dnene124)
    {"geng": [...], "input": "yes"}                  with 2 MB of `y` lines on its
                                                    standard input, more than a pipe
                                                    holds, as `yes |` gives (Dnene174)
    {"geng": [...], "backend": "crash.sh"}           with GENG_BIN set to this file of
                                                    the case, a stand-in for the
                                                    backend (releasing.md §RL23 item 15)
    {"lock": "lock-1.txt"}                          geng.lock is exactly this file
    {"file": "geng.toml", "expect": "toml-1.txt"}    a file of the project is exactly this
    {"git": "git-1.txt"}                             the repositories git was asked
                                                    for since the last such step
    {"edit": {"file": "geng.toml", "from": "…", "to": "…"}}
    {"retag": {"repo": "acme/widget", "tag": "v1.0.0", "snapshot": "2"}}
    {"clear-cache": true}                           empty the package cache
    {"cache-write": {"file": "…", "text": "…"}}     write a file into every checkout
                                                    in the package cache

What is compared has the case's work directory written `{WORK}` and the daemon's
URL `{GIT}`. `git` is run through a shim on `PATH` that records each `ls-remote`
and `clone` and the repository git parsed from its arguments, which is how a
case says a package was found without probing, or a build needed no network at
all.

`"git-answers"` in case.json maps a URL to a file of the case: an `ls-remote` of
that URL prints the file to standard error and exits 128, as git does when a
server refuses. It is how a case replays what a server it cannot reach said,
such as gitlab.com's framed `remote:` lines (Dnene174); the files hold what the
server was measured to say.

Each case gets its own package cache and configuration directory, so nothing on
the machine and no other case can answer for it.

After the cases, an unfiltered run holds `compiler/bootstrap.js`'s command to
the front end's (`harness/bootstrap.py`, `docs/releasing.md` §RL22.26).
"""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CORPUS = REPO / "corpus" / "resolve"
WORK = REPO / ".harness-work" / "resolve"

HEADER = re.compile(r"-- [A-Z][A-Z ]* - ")


def unwrap_headers(text: str, work: str) -> str:
    """A report's header, `-- TITLE - path`, as one line when the path is
    the work directory's: the front end breaks a long header across lines
    at a place that moves with the path's length, so with where the
    checkout is, and `{WORK}` hides only the path. Its lines run to the
    blank line after it; an expectation file keeps the broken form it was
    recorded in, and is read the same way."""
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        j = i + 1
        if HEADER.match(lines[i]):
            while j < len(lines) and lines[j] != "":
                j += 1
        joined = "".join(lines[i:j])
        out.append(joined if j > i + 1 and work in joined else lines[i])
        if not (j > i + 1 and work in joined):
            j = i + 1
        i = j
    return "\n".join(out)

# A commit's hash covers its author, committer and dates, so they are fixed.
COMMIT_ENV = {
    "GIT_AUTHOR_NAME": "geng corpus",
    "GIT_AUTHOR_EMAIL": "corpus@example.com",
    "GIT_COMMITTER_NAME": "geng corpus",
    "GIT_COMMITTER_EMAIL": "corpus@example.com",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
}

GIT_SHIM = """#!/bin/sh
# The repository is logged as git parses it: the first argument that is not an
# option, or the one after `--`. A URL that begins with `-` and has no `--`
# before it is an option to git, and is logged as `(none)`.
case "$1" in
  ls-remote|clone)
    repo="(none)"; after=""; skip=""; first=1
    for arg in "$@"; do
      if [ -n "$first" ]; then first=""; continue; fi
      if [ -n "$skip" ]; then skip=""; continue; fi
      if [ -n "$after" ]; then repo="$arg"; break; fi
      case "$arg" in
        --) after=1 ;;
        --branch|--depth) skip=1 ;;
        -*) ;;
        *) repo="$arg"; break ;;
      esac
    done
    if [ -n "$GENG_GIT_LOG" ]; then
      printf '%s %s\\n' "$1" "$repo" >> "$GENG_GIT_LOG"
    fi
    # a server's recorded refusal, replayed (git-answers)
    if [ "$1" = ls-remote ] && [ -n "$GENG_GIT_ANSWERS" ]; then
      answer="$GENG_GIT_ANSWERS/$(printf '%s' "$repo" | tr '/:@' '___')"
      if [ -f "$answer" ]; then cat "$answer" >&2; exit 128; fi
    fi ;;
esac
exec REAL_GIT "$@"
"""


def load_harness():
    spec = importlib.util.spec_from_file_location("run", HERE / "run.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["run"] = module
    spec.loader.exec_module(module)
    return module


def git(args: list[str], cwd: Path, extra: dict[str, str] | None = None) -> str:
    env = dict(os.environ)
    env.update(COMMIT_ENV)
    env.update(extra or {})
    proc = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} in {cwd}: {proc.stderr}")
    return proc.stdout


def make_repos(case_dir: Path, repos: dict, root: Path) -> dict[str, dict[str, str]]:
    """Every repository, a commit per snapshot, and the commit of each snapshot."""
    commits: dict[str, dict[str, str]] = {}
    for repo_path, snapshots in repos.items():
        repo = root / repo_path
        repo.mkdir(parents=True)
        git(["init", "--quiet", "--initial-branch=main"], repo)
        commits[repo_path] = {}
        for index, snapshot in enumerate(sorted(snapshots, key=int)):
            for entry in repo.iterdir():
                if entry.name != ".git":
                    shutil.rmtree(entry) if entry.is_dir() else entry.unlink()
            shutil.copytree(case_dir / "repos" / repo_path / snapshot, repo, dirs_exist_ok=True)
            # A copy keeps the source's mtime, and two snapshots' files of the
            # same size would look unchanged to the index, so it starts empty.
            git(["rm", "-r", "--cached", "--quiet", "--ignore-unmatch", "."], repo)
            git(["add", "--all"], repo)
            date = f"2026-01-01T00:00:{index:02d}Z"
            git(
                ["commit", "--quiet", "--allow-empty", "-m", f"snapshot {snapshot}"],
                repo,
                {"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date},
            )
            commits[repo_path][snapshot] = git(["rev-parse", "HEAD"], repo).strip()
            for tag in snapshots[snapshot]:
                git(["tag", tag], repo)
    return commits


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Daemon:
    def __init__(self, root: Path) -> None:
        self.port = free_port()
        self.url = f"git://127.0.0.1:{self.port}/"
        self.proc = subprocess.Popen(
            [
                "git", "daemon", "--reuseaddr", "--export-all", "--listen=127.0.0.1",
                f"--port={self.port}", f"--base-path={root}", str(root),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1", self.port)) == 0:
                    return
            time.sleep(0.05)
        self.stop()
        raise RuntimeError("git daemon did not start")

    def stop(self) -> None:
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def diff(expected: str, actual: str) -> str:
    return "".join(
        difflib.unified_diff(
            expected.splitlines(keepends=True), actual.splitlines(keepends=True), "expected", "actual"
        )
    )


def run_case(harness, case_dir: Path, verbose: bool, record: bool) -> list[str]:
    meta = json.loads((case_dir / "case.json").read_text())
    work = WORK / case_dir.name
    shutil.rmtree(work, ignore_errors=True)
    served = work / "repos"
    served.mkdir(parents=True)
    commits = make_repos(case_dir, meta.get("repos", {}), served)
    app = work / "app"
    if (case_dir / "app").is_dir():
        shutil.copytree(case_dir / "app", app)
    else:
        app.mkdir()

    shim_dir = work / "bin"
    shim_dir.mkdir()
    shim = shim_dir / "git"
    shim.write_text(GIT_SHIM.replace("REAL_GIT", shutil.which("git")))
    shim.chmod(0o755)
    git_log = work / "git.log"
    git_log.write_text("")

    target = harness.TARGETS["geng-hs"]
    env = dict(target.env())
    env["PATH"] = f"{shim_dir}{os.pathsep}{env.get('PATH', os.environ.get('PATH', ''))}"
    env["XDG_CACHE_HOME"] = str(work / "xdg-cache")
    env["XDG_CONFIG_HOME"] = str(work / "config")
    # The case's own home, so its package cache is its own: the front end keeps
    # packages in GENG_HOME and hands the backend the same (Dgmk95). The
    # compiled dependencies are shared all the same, by a link to the build's
    # directory in a home every case uses.
    shared = REPO / ".harness-work" / "resolve-home"
    shared.mkdir(parents=True, exist_ok=True)
    home = work / "cache" / "geng"  # where XDG_CACHE_HOME put it, as reports say
    env["GENG_HOME"] = str(home)
    link_builds(shared, home)
    env["GENG_GIT_LOG"] = str(git_log)
    answers = work / "git-answers"
    answers.mkdir()
    for url, name in meta.get("git-answers", {}).items():
        shutil.copy(case_dir / name, answers / url.replace("/", "_").replace(":", "_").replace("@", "_"))
    env["GENG_GIT_ANSWERS"] = str(answers)

    daemon = Daemon(served)
    problems: list[str] = []
    try:
        # every manifest: a workspace's members have theirs below app/
        for manifest in app.rglob("geng.toml"):
            manifest.write_text(manifest.read_text().replace("{GIT}", daemon.url))
        if "app-git" in meta:
            git(["init", "--quiet", "--initial-branch=main"], app)
            git(["add", "--all"], app)
            date = "2026-01-02T00:00:00Z"
            git(["commit", "--quiet", "-m", "the package"], app, {"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})
            for tag in meta["app-git"]:
                git(["tag", tag], app)
            if "app-remote" in meta:
                git(["remote", "add", "origin", meta["app-remote"]], app)
        if (case_dir / "config").is_dir():
            shutil.copytree(case_dir / "config", work / "config")
            # every file, not only geng's: `config/git/config` is git's own,
            # and its `insteadOf` reaches git as a user's ~/.gitconfig does
            for f in (work / "config").rglob("*"):
                if f.is_file():
                    f.write_text(f.read_text().replace("{GIT}", daemon.url))

        def normal(text: str) -> str:
            text = unwrap_headers(harness.normalize(text), str(work))
            return text.replace(str(work), "{WORK}").replace(daemon.url, "{GIT}") + "\n"

        def compare(what: str, expected_name: str, actual: str) -> None:
            expected_file = case_dir / expected_name
            if not expected_file.exists() and record:
                expected_file.write_text(actual)
                return
            if not expected_file.exists():
                problems.append(f"step {n}: no {expected_name}; {what} was:\n{actual}")
                return
            expected = unwrap_headers(expected_file.read_text(), "{WORK}")
            if expected != actual:
                problems.append(f"step {n}: {what} differs from {expected_name}" + (":\n" + diff(expected, actual) if verbose else ""))

        for n, step in enumerate(meta["steps"], start=1):
            if "geng" in step:
                proc = subprocess.run(
                    target.gren() + step["geng"],
                    cwd=app / step.get("in", "."),
                    env={**env, "GENG_BIN": str(case_dir / step["backend"])} if "backend" in step else env,
                    capture_output=True,
                    timeout=600,
                    # a pipe that keeps writing; the write that finds it
                    # closed is ignored, as `yes` is killed by SIGPIPE
                    **({"input": b"y\n" * (1 << 20)} if step.get("input") == "yes" else {}),
                )
                output = normal((proc.stdout + proc.stderr).decode("utf-8", "replace"))
                if proc.returncode != step.get("exit", 0):
                    problems.append(f"step {n}: exit {proc.returncode}, expected {step.get('exit', 0)}:\n{output}")
                elif "report" in step:
                    compare("the report", step["report"], output)
            elif "lock" in step:
                lock = app / "geng.lock"
                compare("geng.lock", step["lock"], normal(lock.read_text()) if lock.exists() else "(no geng.lock)\n")
            elif "file" in step:
                path = app / step["file"]
                compare(step["file"], step["expect"], normal(path.read_text()) if path.exists() else f"(no {step['file']})\n")
            elif "git" in step:
                compare("the git commands", step["git"], normal(git_log.read_text()) if git_log.read_text() else "(none)\n")
                git_log.write_text("")
            elif "edit" in step:
                path = app / step["edit"]["file"]
                text = path.read_text()
                if step["edit"]["from"] not in text:
                    problems.append(f"step {n}: {step['edit']['file']} has no {step['edit']['from']!r}")
                    break
                path.write_text(text.replace(step["edit"]["from"], step["edit"]["to"]))
            elif "retag" in step:
                retag = step["retag"]
                git(["tag", "--force", retag["tag"], commits[retag["repo"]][retag["snapshot"]]], served / retag["repo"])
            elif "clear-cache" in step:
                shutil.rmtree(work / "cache", ignore_errors=True)
                link_builds(shared, home)
            elif "cache-write" in step:
                checkouts = [
                    d
                    for d in sorted((work / "cache").rglob("*"))
                    if d.is_dir() and len(d.name) == 40 and (d / ".git").is_dir()
                ]
                if not checkouts:
                    problems.append(f"step {n}: the package cache holds no checkout")
                for d in checkouts:
                    (d / step["cache-write"]["file"]).write_text(step["cache-write"]["text"])
            else:
                problems.append(f"step {n}: not a step: {step}")
            if problems:
                break
    finally:
        daemon.stop()
        keep_builds(home, shared)
    return problems


def link_builds(shared: Path, home: Path) -> None:
    """Link each build directory in the shared home into a case's."""
    home.mkdir(parents=True, exist_ok=True)
    for entry in sorted(shared.glob("*-geng.*")):
        if entry.is_dir() and not (home / entry.name).exists():
            (home / entry.name).symlink_to(entry)


def keep_builds(home: Path, shared: Path) -> None:
    """A build directory a case made, moved to the shared home for the next."""
    for entry in sorted(home.glob("*-geng.*")):
        if entry.is_symlink() or not entry.is_dir():
            continue
        try:
            entry.rename(shared / entry.name)
        except OSError:
            pass  # another case got there first, or the shared one is there


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-f", "--filter", help="only cases whose name contains this")
    ap.add_argument("-v", "--verbose", action="store_true", help="show the diffs")
    ap.add_argument("--record", action="store_true", help="write expectation files that do not exist yet")
    args = ap.parse_args()

    harness = load_harness()
    why_not = harness.TARGETS["geng-hs"].available()
    if why_not:
        print(f"geng-hs: {why_not}")
        return 1

    failures = 0
    checked = 0
    for case_dir in sorted(p for p in CORPUS.iterdir() if (p / "case.json").exists()):
        if args.filter and args.filter not in case_dir.name:
            continue
        checked += 1
        try:
            problems = run_case(harness, case_dir, args.verbose, args.record)
        except Exception as err:  # a broken case is a failure, not a crash of the gate
            problems = [f"{type(err).__name__}: {err}"]
        if problems:
            failures += 1
            print(f"[ FAIL ] {case_dir.name}")
            for problem in problems:
                print("        " + problem.replace("\n", "\n        "))
        else:
            print(f"[  ok  ] {case_dir.name}")

    # `compiler/bootstrap.js` is a second reader of the manifests and the
    # standard library, so it is held here to the front end's own command
    # (`docs/releasing.md` §RL22.26, Dgmk100); a filtered run leaves it out.
    bootstrap, bootstrap_failed = "", False
    if not args.filter:
        spec = importlib.util.spec_from_file_location("bootstrap", HERE / "bootstrap.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        bootstrap_failed = module.main() != 0
        bootstrap = "; bootstrap.js FAIL" if bootstrap_failed else "; bootstrap.js's command is the front end's"

    print(f"\n{checked} cases: {checked - failures} pass" + (f", {failures} FAIL" if failures else "") + bootstrap)
    return 1 if failures or bootstrap_failed else 0


if __name__ == "__main__":
    sys.exit(main())
