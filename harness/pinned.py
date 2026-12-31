"""The projects of other repositories the `suites` gate builds, each at the
commit `pinned.tsv` names. `docs/m1b-test.md` §TS12.

A checkout is `.harness-work/pinned/NAME-COMMIT/`, so a moved pin is a new
directory and one that is there is used without the network. It is made beside
its place and renamed into it, so a fetch that is cut off leaves none.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / ".harness-work" / "pinned"
GITHUB = "https://github.com/"
TRIES = 3


class Unfetched(Exception):
    """A pinned project that is not here and could not be fetched."""


def read(path: Path = HERE / "pinned.tsv") -> dict[str, tuple[str, str]]:
    """Each project's repository and commit."""
    pins = {}
    for line in path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        name, repository, _, commit = line.split("\t")
        if len(commit) != 40 or set(commit) - set("0123456789abcdef"):
            raise SystemExit(f"pinned.tsv: {name}'s commit is not a whole one: {commit}")
        pins[name] = (repository, commit)
    return pins


PINS = read()


def where(name: str) -> Path:
    return WORK / f"{name}-{PINS[name][1][:12]}"


def fetch(name: str, github: str = GITHUB, wait: float = 10) -> Path:
    """NAME's checkout, fetched if it is not here."""
    repository, commit = PINS[name]
    at = where(name)
    if at.is_dir():
        return at
    WORK.mkdir(parents=True, exist_ok=True)
    new = WORK / f".{at.name}.{os.getpid()}"
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    said = ""
    for n in range(TRIES):
        if n:
            time.sleep(wait * n)
        shutil.rmtree(new, ignore_errors=True)
        try:
            for command in (["init", "-q", str(new)],
                            ["-C", str(new), "-c", "credential.helper=", "fetch", "-q", "--depth", "1", github + repository, commit],
                            ["-C", str(new), "checkout", "-q", "--detach", commit]):  # fmt: skip
                subprocess.run(["git", *command], env=env, check=True, capture_output=True, text=True, timeout=120)
        except subprocess.CalledProcessError as e:
            said = e.stderr.strip()
            continue
        except subprocess.TimeoutExpired:
            said = "no answer in 120 s"
            continue
        try:
            new.rename(at)
        except OSError:
            # another run's, made since
            if not at.is_dir():
                raise
            shutil.rmtree(new, ignore_errors=True)
        return at
    shutil.rmtree(new, ignore_errors=True)
    raise Unfetched(f"{name}: {github}{repository} at {commit[:12]} could not be fetched in {TRIES} tries: {said}")


def erlang_libraries(names: list[str], erlc: Path, into: Path) -> None:
    """The Erlang libraries NAMES, each after what it needs, compiled to
    `INTO/NAME/ebin`, as rebar3 leaves them for `erlang-libraries`."""
    made = into / "made"
    says = " ".join([str(erlc.resolve()), *(PINS[n][1] for n in names)])
    if made.exists() and made.read_text() == says:
        return
    shutil.rmtree(into, ignore_errors=True)
    for name in names:
        source, ebin = where(name), into / name / "ebin"
        ebin.mkdir(parents=True)
        for app in (source / "ebin").glob("*.app"):
            shutil.copy(app, ebin)
        # what `-include_lib` of it reads
        if (source / "include").is_dir():
            shutil.copytree(source / "include", into / name / "include")
        done = subprocess.run(
            [str(erlc), "-I", str(source / "include"), "-pa", str(ebin), "-o", str(ebin), *map(str, sorted((source / "src").glob("*.erl")))],
            env={**os.environ, "ERL_LIBS": str(into)}, capture_output=True, text=True, timeout=300,
        )  # fmt: skip
        if done.returncode:
            raise Unfetched(f"{name} does not compile: {(done.stdout + done.stderr)[-2000:]}")
    made.write_text(says)
