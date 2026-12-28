"""`geng package diff`, `bump` and `validate` in the situations no semver case
of the corpus is in (docs/m4-self-host.md §SH91): a version that does not
build, one that may not follow, a question answered, a manifest written in
another way. `harness/reports.py` runs each and holds what it prints, and the
manifest `bump` leaves, to a recording.

Each case is a package in a repository of its own, with `corpus/refine/semver`'s
`patch`, `minor` or `major` as its two versions, and its published versions
tags of a bare repository its name's https URL is sent to. Nothing leaves the
machine.
"""

import os
import pty
import re
import select
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SEMVER = REPO / "corpus" / "refine" / "semver"
VERSION = 'version = "1.0.0"\n'
TOML = f"""[package]
name = "example.com/refined"
{VERSION}summary = "A semver case"
license = "BSD-3-Clause"
geng = "0.1.0 <= v"

[platform]
runtime = "any"

[modules]
exposed = ["Refined"]
"""
KNOWN = ["1.0.0", "1.1.0", "1.1.1", "1.1.2", "1.2.0", "2.0.0", "2.0.1"]


@dataclass
class PackageCase:
    """`steps` are run in order: a command's words, or `state VERSION`, which
    writes the manifest's version, commits it and tags it."""

    name: str
    steps: list[str]
    size: str = "patch"
    broken: dict[str, str] = field(default_factory=dict)  # "old" or "new", and how
    published: list[str] = field(default_factory=lambda: ["1.0.0"])
    toml: str = TOML
    typed: str | None = None  # what is typed at a terminal


def broken(module: str, toml: str, how: str) -> tuple[str, str]:
    if how == "type":
        module += '\n\nwrong : Int\nwrong =\n    "one"\n'
    elif how == "syntax":
        module += "\n\nwrong =\n    (1\n"
    elif how == "words":
        module = module.replace(" exposing (", " exposing (unwritten, ", 1) + "\n\nunwritten : Int\nunwritten =\n    1\n"
    elif how == "debug":
        module += '\n\nsaid : Int\nsaid =\n    Debug.log "one" 1\n'
    elif how == "nothing":
        toml = toml.replace('exposed = ["Refined"]', "exposed = []")
    elif how == "gone":
        toml = toml.replace('exposed = ["Refined"]', 'exposed = ["Gone"]')
    elif how == "target":
        toml = toml.replace('runtime = "any"\n', 'runtime = "any"\ntarget = ["js"]\n')
    return module, toml


def cases() -> list[PackageCase]:
    out = []
    for how in ("type", "syntax", "words", "nothing", "gone", "target", "debug"):
        for which in ("new", "old"):
            out.append(PackageCase(f"broken-{which}-{how}", ["package diff 1.0.0", "package bump", "state 1.0.1", "package validate"], broken={which: how}))
    for size in ("patch", "minor", "major"):
        # what a version may follow; `major` asks, and answers no with no terminal
        steps = [s for v in KNOWN + ["1.1.3", "3.0.0"] for s in (f"write {v}", "package bump")]
        out.append(PackageCase(f"bump-from-{size}", steps, size=size, published=KNOWN))
        steps = [s for v in ("1.0.1", "1.1.3", "1.1.4", "1.2.1", "1.3.0", "2.0.2", "2.1.0", "2.1.1", "3.0.0", "4.0.0") for s in (f"state {v}", "package validate")]
        out.append(PackageCase(f"validate-{size}", steps, size=size, published=KNOWN))
    out.append(PackageCase("bump-from-unpublished", ["write 1.5.0", "package bump"], published=KNOWN))
    out.append(PackageCase("validate-first", ["state 1.0.0", "package validate"], published=[]))
    out.append(PackageCase("validate-first-not-1", ["state 1.2.0", "package validate"], published=[]))
    for name, typed in {"enter": "\n", "yes": "y\n", "capital": "Y\n", "no": "n\n", "again": "yes\nN\n\nno\nn\n", "again-yes": "what\ny\n"}.items():
        out.append(PackageCase(f"asked-{name}", ["package bump", "manifest"], size="major", typed=typed))
    for name, toml in {
        "indented": TOML.replace(VERSION, '  version="1.0.0"\n'),
        "no-end": TOML.rstrip("\n"),
        "commented": TOML.replace(VERSION, 'version = "1.0.0"  # the version\n'),
        "missing": TOML.replace(VERSION, ""),
        "elsewhere": "[other]\n" + VERSION + "\n" + TOML,
        "spaced": TOML.replace("[package]", "  [package]  # about").replace(VERSION, 'version   = "1.0.0"\n'),
        "returns": TOML.replace("\n", "\r\n"),
        "unquoted": TOML.replace(VERSION, "version = 1\n"),
        "blank-end": TOML + "\n\n",
    }.items():
        out.append(PackageCase(f"toml-{name}", ["package bump", "manifest"], size="minor", toml=toml, typed="y\n"))
    return out


def answer(case: PackageCase, work: Path, app: Path, env: dict[str, str], capped: list[str]) -> str:
    shutil.rmtree(work / "repo", ignore_errors=True)
    shutil.rmtree(work / "published.git", ignore_errors=True)
    repo = work / "repo"
    (repo / "src").mkdir(parents=True)
    env = {**env, "GIT_CONFIG_GLOBAL": str(work / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1", "XDG_CACHE_HOME": str(work / "cache"),
           # a commit's name is in what `validate` says of one
           "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"}  # fmt: skip
    (work / "gitconfig").write_text(
        f'[url "file://{work / "published.git"}"]\n\tinsteadOf = https://example.com/refined\n'
        "[user]\n\tname = reports.py\n\temail = reports.py@example.com\n[init]\n\tdefaultBranch = main\n[advice]\n\tdetachedHead = false\n"
    )

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)

    def write(which: str) -> None:
        module, toml = broken((SEMVER / case.size / f"{which}.geng").read_text(), case.toml, case.broken.get(which, ""))
        (repo / "src" / "Refined.geng").write_text(module)
        (repo / "geng.toml").write_bytes(toml.encode())

    write("old")
    (repo / ".gitignore").write_text(".geng/\ngeng.lock\n")
    (repo / "README.md").write_text("# Refined\n\n" + "A case of the reports gate's package commands. " * 8 + "\n")
    (repo / "LICENSE").write_text("BSD-3-Clause\n")
    git("init", "-q")
    git("add", "-A")
    git("commit", "-qm", "old")
    for version in case.published:
        git("tag", f"v{version}")
    subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(work / "published.git")], env=env, check=True, capture_output=True)
    write("new")
    out = []
    for step in case.steps:
        verb, _, rest = step.partition(" ")
        if verb in ("state", "write"):
            text = (repo / "geng.toml").read_text()
            (repo / "geng.toml").write_text(re.sub(r'(?m)^version = ".*"$', f'version = "{rest}"', text))
            if verb == "state":
                git("add", "-A")
                git("commit", "-qm", rest, "--allow-empty")
                git("tag", "-f", f"v{rest}")
            out.append(f"=== {step}\n")
        elif verb == "manifest":
            out.append(f"=== manifest\n{(repo / 'geng.toml').read_bytes().decode()!r}\n")
        else:
            command = [*capped, str(app), *step.split(" ")]
            for form, colors in (("plain", {"NO_COLOR": "1"}), ("color", {"FORCE_COLOR": "1"})):
                kept = (repo / "geng.toml").read_bytes()
                if case.typed is None:
                    done = subprocess.run(command, cwd=repo, env={**env, **colors}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)
                    code, text = done.returncode, done.stdout + done.stderr
                elif form == "plain":
                    code, text = typed(command, repo, {**env, **colors, "TERM": "dumb"}, case.typed)
                else:
                    continue
                out.append(f"=== {step}, {form}, exit {code}\n{text}\n")
                if step == "package bump" and case.typed is None:
                    (repo / "geng.toml").write_bytes(kept)
    return "".join(out)


def typed(command: list[str], where: Path, env: dict[str, str], text: str) -> tuple[int, str]:
    """The command at a terminal, with `text` typed a line at a time, each
    when it has said nothing more for half a second after a question."""
    ours, theirs = pty.openpty()
    process = subprocess.Popen(command, cwd=where, env=env, stdin=theirs, stdout=theirs, stderr=theirs, start_new_session=True)
    os.close(theirs)
    said, lines = b"", text.splitlines(True)
    asked = 0
    while True:
        ready, _, _ = select.select([ours], [], [], 0.5)
        if ready:
            try:
                more = os.read(ours, 65536)
            except OSError:
                break
            if not more:
                break
            said += more
        elif lines and len(said) > asked and said.rstrip(b" ").endswith((b":", b"?", b"]")):
            os.write(ours, lines.pop(0).encode())
            asked = len(said)
    os.close(ours)
    return process.wait(timeout=60), said.decode().replace("\r\n", "\n")
