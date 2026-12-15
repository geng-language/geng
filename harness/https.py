#!/usr/bin/env python3
"""The `https://` resolver gate (`docs/releasing.md` §RL22.16, §RL21.2 step 7).

    ./harness/https.py         # every check; needs the network
    ./harness/https.py -v      # and what each command printed

Every other resolve check fetches from a git daemon on this machine
(`harness/resolve.py`). This one fetches the separate packages (§RL21.8,
Dnene105) from where a user's build will: GitHub, over `https://`, with no
credentials, no git configuration, an empty `GENG_HOME` and no `[sources]`.
So a private repository, a tag not pushed, or a tag that names a commit this
tree did not test, fails here before it fails for a user.

1. **The tags.** Each package's repository answers `git ls-remote` without
   credentials, and has its `v0.1.0` (argparse's `node/` and `os/` too). Each
   names the commit the checkout in `vendor/` tagged, which is the `main` this
   tree's gates built.
2. **The builds.** argparse's own `examples/one-level`, its `[sources]` taken
   out, built for node and run; `examples/os-no-subcommand` built native and
   run, where a C compiler is found; and a program that uses geng-diff,
   geng-i18next and explore.
3. **The lock.** `geng.lock` names each package at 0.1.0 and the tag's commit.
   With the package cache emptied, a second build clones what the lock names
   and asks no server for its tags.
4. **The package commands** the release gate leaves to this one, since they
   reach the network: `geng package outdated` has nothing newer, and `geng
   package install` adds geng-diff at `0.1.0 <= v < 0.2.0` to a new project.

Not in `gates.py`'s set, which runs with no network; it is run before a
release and by CI.
"""

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
VERSION = "0.1.0"

# repository -> the tags a 0.1.0 release of it has
PACKAGES = {
    "geng-language/argparse": ["v0.1.0", "node/v0.1.0", "os/v0.1.0"],
    "geng-language/explore": ["v0.1.0"],
    "gilramir/geng-diff": ["v0.1.0"],
    "gilramir/geng-i18next": ["v0.1.0"],
}

# What a user's git has: no configuration of this machine's (no credential
# helper, no `insteadOf` rewriting https to ssh) and no prompt.
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_TERMINAL_PROMPT": "0",
    "GIT_ASKPASS": "/bin/false",
    "SSH_ASKPASS": "/bin/false",
}

LIBS = """module Main exposing (main)

import Console
import Geng.Explore
import I18Next
import Task exposing (Task)
import UnifiedDiff


main : Task Never {}
main =
    Console.write
        (UnifiedDiff.unifiedDiffStrings "a\\nb\\n" "a\\nc\\n"
            ++ "keys: "
            ++ String.fromInt (Array.length (I18Next.keys I18Next.initialTranslations))
            ++ ", graphs: "
            ++ String.fromInt (Array.length [ Geng.Explore.unfair ])
            ++ "\\n"
        )
"""

LIBS_MANIFEST = """[application]
geng = "0.1.0 <= v"
runtime = "node"
source-directories = ["src"]

[dependencies]
"github.com/geng-language/explore" = "0.1.0 <= v < 0.2.0"
"github.com/gilramir/geng-diff" = "0.1.0 <= v < 0.2.0"
"github.com/gilramir/geng-i18next" = "0.1.0 <= v < 0.2.0"
"""


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def without_sources(manifest: str) -> str:
    """A manifest with its `[sources]` table taken out."""
    out, skipping = [], False
    for line in manifest.splitlines():
        if line.strip().startswith("["):
            skipping = line.strip() == "[sources]"
        if not skipping:
            out.append(line)
    return "\n".join(out).rstrip() + "\n"


def lock_entries(text: str) -> dict[str, dict[str, str]]:
    """`geng.lock`'s packages, by name: just enough TOML for its one shape."""
    entries: dict[str, dict[str, str]] = {}
    current: dict[str, str] | None = None
    for line in text.splitlines():
        line = line.strip()
        if line == "[[package]]":
            current = {}
        elif current is not None and " = " in line:
            key, value = line.split(" = ", 1)
            current[key] = value.strip('"')
            if "name" in current and current["name"] not in entries:
                entries[current["name"]] = current
    return entries


class Gate:
    def __init__(self, verbose: bool) -> None:
        self.verbose = verbose
        self.problems: list[str] = []
        harness = load("run")
        self.target = harness.TARGETS["geng-hs"]
        self.work = Path(tempfile.mkdtemp(prefix="geng-https-"))
        shim_dir = self.work / "shim"
        shim_dir.mkdir()
        shim = shim_dir / "git"
        shim.write_text(load("resolve").GIT_SHIM.replace("REAL_GIT", shutil.which("git")))
        shim.chmod(0o755)
        self.git_log = self.work / "git.log"
        self.env = dict(self.target.env())
        self.env.update(GIT_ENV)
        self.env["PATH"] = f"{shim_dir}{os.pathsep}{self.env['PATH']}"
        self.env["GENG_HOME"] = str(self.work / "home")
        self.env["XDG_CONFIG_HOME"] = str(self.work / "config")
        self.env["XDG_CACHE_HOME"] = str(self.work / "xdg-cache")
        self.env["GENG_GIT_LOG"] = str(self.git_log)
        # the commit each tag names in the checkout this tree built
        self.tested: dict[str, str] = {}

    def fail(self, what: str) -> None:
        self.problems.append(what)
        print(f"[ FAIL ] {what}")

    def ok(self, what: str) -> None:
        print(f"[  ok  ] {what}")

    def run(self, args: list[str], cwd: Path, stdin: str = "") -> subprocess.CompletedProcess:
        proc = subprocess.run(args, cwd=cwd, env=self.env, input=stdin, capture_output=True, text=True, timeout=900)
        if self.verbose:
            print(f"         $ {' '.join(args)}  (exit {proc.returncode})")
            for line in (proc.stdout + proc.stderr).splitlines()[:40]:
                print(f"           {line}")
        return proc

    def geng(self, args: list[str], cwd: Path, stdin: str = "") -> subprocess.CompletedProcess:
        return self.run(self.target.gren() + args, cwd, stdin)

    def check_tags(self) -> bool:
        reachable = True
        for repo, tags in PACKAGES.items():
            checkout = REPO / "vendor" / repo
            proc = subprocess.run(
                ["git", "ls-remote", "--tags", f"https://github.com/{repo}"],
                env={**os.environ, **GIT_ENV},
                capture_output=True,
                text=True,
                timeout=120,
            )
            if proc.returncode != 0:
                reachable = False
                self.fail(f"{repo}: no answer to git ls-remote without credentials (private?): {proc.stderr.strip().splitlines()[-1:]}")
                continue
            remote: dict[str, str] = {}
            for line in proc.stdout.splitlines():
                commit, ref = line.split("\t")
                name = ref.removeprefix("refs/tags/")
                if name.endswith("^{}"):
                    remote[name[:-3]] = commit  # an annotated tag's commit
                else:
                    remote.setdefault(name, commit)
            for tag in tags:
                local = subprocess.run(
                    ["git", "-C", str(checkout), "rev-parse", f"{tag}^{{commit}}"], capture_output=True, text=True
                )
                if local.returncode != 0:
                    self.fail(f"{repo}: the checkout in vendor/ has no tag {tag}")
                    continue
                self.tested[f"{repo} {tag}"] = local.stdout.strip()
                if tag not in remote:
                    reachable = False
                    self.fail(f"{repo}: {tag} is not on GitHub (git -C vendor/{repo} push origin {tag})")
                elif remote[tag] != local.stdout.strip():
                    self.fail(f"{repo}: {tag} names {remote[tag][:9]} on GitHub and {local.stdout.strip()[:9]} here")
                else:
                    self.ok(f"{repo} {tag} is {remote[tag][:9]}, the commit this tree built")
        return reachable

    def example(self, name: str, runtime_output: str, run_args: list[str], expect: str) -> Path | None:
        """argparse's own example, as a user would copy it: no `[sources]`."""
        src = REPO / "vendor" / "geng-language" / "argparse" / "examples" / name
        project = self.work / name
        shutil.copytree(src, project, ignore=shutil.ignore_patterns(".geng", "geng.lock"))
        manifest = project / "geng.toml"
        manifest.write_text(without_sources(manifest.read_text()))
        made = self.geng(["make", "Main", f"--output={runtime_output}"], project)
        if made.returncode != 0:
            self.fail(f"argparse's {name} does not build: {(made.stdout + made.stderr).strip()[-600:]}")
            return None
        # a name without .js is a program, node's or native (Dgmk90)
        ran = self.run([str(project / runtime_output)] + run_args, project)
        if expect not in ran.stdout + ran.stderr:
            self.fail(f"argparse's {name}, run with {' '.join(run_args)}, did not print {expect!r}: {(ran.stdout + ran.stderr).strip()[-300:]}")
            return None
        self.ok(f"argparse's {name} builds from GitHub and runs")
        return project

    def check_lock(self, project: Path, names: list[str]) -> None:
        lock = project / "geng.lock"
        if not lock.exists():
            self.fail(f"{project.name}: no geng.lock")
            return
        entries = lock_entries(lock.read_text())
        for name in names:
            entry = entries.get(name)
            repo = "/".join(name.split("/")[1:3])
            sub = name.split("/")[3:]
            tag = "/".join(sub + [f"v{VERSION}"])
            want = self.tested.get(f"{repo} {tag}")
            if entry is None:
                self.fail(f"{project.name}: geng.lock has no {name}")
            elif entry.get("version") != VERSION or entry.get("commit") != want:
                self.fail(f"{project.name}: geng.lock has {name} at {entry.get('version')}, {entry.get('commit', '')[:9]}; want {VERSION}, {str(want)[:9]}")
        if not any(p.startswith(project.name) for p in self.problems):
            self.ok(f"{project.name}: geng.lock names each package at {VERSION} and its tag's commit")

    def check_relock(self, project: Path) -> None:
        """The package cache emptied: the lock's commits are cloned, no tags asked."""
        home = Path(self.env["GENG_HOME"])
        for d in home.glob(f"{VERSION}/packages"):
            shutil.rmtree(d)
        self.git_log.write_text("")
        made = self.geng(["make", "Main", "--output=/dev/null"], project)
        log = self.git_log.read_text().splitlines()
        if made.returncode != 0:
            self.fail(f"{project.name}: the build from geng.lock failed: {(made.stdout + made.stderr).strip()[-400:]}")
        elif any(line.startswith("ls-remote") for line in log):
            self.fail(f"{project.name}: the build from geng.lock asked for tags: {log}")
        elif not any(line.startswith("clone") for line in log):
            self.fail(f"{project.name}: the build after the cache was emptied cloned nothing: {log}")
        else:
            self.ok(f"{project.name}: from geng.lock, {len(log)} clone(s) and no ls-remote")

    def check_libs(self) -> None:
        project = self.work / "libs"
        (project / "src").mkdir(parents=True)
        (project / "geng.toml").write_text(LIBS_MANIFEST)
        (project / "src" / "Main.geng").write_text(LIBS)
        made = self.geng(["make", "Main", "--output=app"], project)
        if made.returncode != 0:
            self.fail(f"geng-diff, geng-i18next and explore do not build: {(made.stdout + made.stderr).strip()[-600:]}")
            return
        ran = self.run([str(project / "app")], project)
        for want in ("-b", "+c", "keys: 0, graphs: 1"):
            if want not in ran.stdout:
                self.fail(f"the program using geng-diff, geng-i18next and explore did not print {want!r}: {ran.stdout.strip()}")
                return
        self.ok("geng-diff, geng-i18next and explore build from GitHub and run")
        self.check_lock(project, ["github.com/geng-language/explore", "github.com/gilramir/geng-diff", "github.com/gilramir/geng-i18next"])
        outdated = self.geng(["package", "outdated"], project)
        if outdated.returncode != 0 or "new versions" in outdated.stdout:
            self.fail(f"geng package outdated: exit {outdated.returncode}: {(outdated.stdout + outdated.stderr).strip()}")
        else:
            self.ok("geng package outdated finds nothing newer")
        self.check_relock(project)

    def check_install(self) -> None:
        project = self.work / "fresh"
        project.mkdir()
        init = self.geng(["init"], project, "y\n")
        if init.returncode != 0:
            self.fail(f"geng init: exit {init.returncode}: {(init.stdout + init.stderr).strip()[-300:]}")
            return
        inst = self.geng(["package", "install", "github.com/gilramir/geng-diff"], project, "y\ny\n")
        manifest = (project / "geng.toml").read_text()
        want = f'"github.com/gilramir/geng-diff" = "{VERSION} <= v < 0.2.0"'
        if inst.returncode != 0 or want not in manifest:
            self.fail(f"geng package install: exit {inst.returncode}, geng.toml lacks {want}: {(inst.stdout + inst.stderr).strip()[-300:]}")
        else:
            self.ok("geng package install adds geng-diff at its 0.1.0 range")

    def main(self) -> int:
        print(f"work: {self.work}")
        if not self.check_tags():
            print("\nThe packages cannot be fetched as a user would, so nothing is built.")
            return 1
        one = self.example("one-level", "app", ["--help"], "todo")
        if one is not None:
            self.check_lock(one, ["github.com/geng-language/argparse", "github.com/geng-language/argparse/node"])
        if any(shutil.which(cc, path=self.env["PATH"]) for cc in ("clang", "gcc", "cc")):
            self.example("os-no-subcommand", "app", ["--help"], "greet")
        else:
            print("[ skip ] argparse's os-no-subcommand (no C compiler)")
        self.check_libs()
        self.check_install()
        print()
        print(f"https: {len(self.problems)} failed")
        if not self.problems:
            shutil.rmtree(self.work, ignore_errors=True)
        return 1 if self.problems else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-v", "--verbose", action="store_true")
    sys.exit(Gate(ap.parse_args().verbose).main())
