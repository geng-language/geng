#!/usr/bin/env python3
"""The differential harness: run the conformance corpus against a target.

`DESIGN.md` §8. One corpus, every backend, compare observable output — so that
every backend audits every other, and "supported platform" has a definition.

    ./harness/run.py                       # every target the machine can run
    ./harness/run.py -t stock-gren -j 8
    ./harness/run.py -t geng-hs -f arith   # cases whose name contains "arith"
    ./harness/run.py --optimize            # accept cases compiled with --optimize
    ./harness/run.py --list-targets

See `harness/README.md` for the case layout and the feature vocabulary.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

import warning_policy

REPO = Path(__file__).resolve().parent.parent
CORPUS = REPO / "corpus"
WORK = REPO / ".harness-work"

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

# Whether accept cases are compiled with `--optimize`. A property of the run
# rather than of a target — every compiler here understands the flag — and it is
# module-level because `compile_cmd` is the only place that needs to know.
#
# It is off by default because dev mode is what a divergence was recorded
# against. What it is for: `--optimize` is a different backend in the ways that
# matter to a dependency set (an unboxed constructor becomes `Basics.identity`,
# a field is shortened, an enum becomes an integer), so a Core-derived graph that
# answers the corpus in dev mode has only been half tested.
OPTIMIZE = False


def geng_home(where: Path) -> Path:
    """A `GENG_HOME` a gate owns, with the real package cache linked into it.

    The dependencies' compiled artifacts are not in the project any more
    (`docs/m1a-cache.md` D101): they are in `$GENG_HOME/<artifact key>/artifacts/`
    and are shared by every project on the machine. That is the point of them,
    and it is also why a gate that has to make a build *cold* can no longer do
    it by deleting `.geng/`. Deleting a directory under the user's real cache
    instead would be reaching outside the harness; leaving it alone would make
    the gate's result depend on whatever the user last compiled.

    So a gate gets a home of its own here. The downloaded package **sources**
    are linked in from the real cache rather than copied or fetched again --
    they are the one part of `GENG_HOME` that costs a network to make and the
    one part that cannot vary with the compiler build. Only the version
    directories are linked: a name with `-geng.` in it is a fork build's own
    output, which is exactly what must not be shared with the machine.
    """
    where.mkdir(parents=True, exist_ok=True)
    real = Path(os.environ.get("GENG_HOME", Path.home() / ".cache" / "geng"))
    if real.is_dir():
        for entry in sorted(real.iterdir()):
            if not entry.is_dir() or "-geng." in entry.name:
                continue
            link = where / entry.name
            if not link.exists():
                link.symlink_to(entry)
    return where


# The one place the corpus's package versions are pinned. Every case is built
# in a project shell generated from this, so a version bump is one edit rather
# than one edit per case.
PROJECT_SHELL = {
    "type": "application",
    "platform": "node",
    "source-directories": ["src"],
    "gren-version": "0.6.6",
    "dependencies": {
        "direct": {"gren-lang/core": "7.4.2", "gren-lang/node": "6.1.3"},
        "indirect": {"gren-lang/url": "6.0.0"},
    },
}

# ... except `core`, which is the fork's own from M1b on (`docs/m1b-bracket.md`
# §E4, D104). A `geng-*` target compiles against the checkout in `vendor/`, the
# way the fork's own front end already does; `stock-gren` keeps the published
# 7.4.2, because it is the pre-fork oracle and a forked `core` would stop it
# being one.
#
# Since 5b a fork manifest does not list `core` at all: every project has it
# (`packaging.md` K7), and the front end finds it in the standard library beside
# its own install. A checkout's standard library is `std/`, links to each
# standard package, `core` among them, so a target names it as `GENG_STD`, and
# what a run compiles against is written here and not inferred from where the
# front end happens to sit (D297, `m1b-manifest.md` §MF7, `releasing.md` §RL15).
FORK_CORE = REPO / "std" / "core"
FORK_STD = REPO / "std"

# ... and `node` with it, from the `Ord` flag day on (D131, `m1b-classes.md`
# §G29.4). A package written before classes uses `Dict` at a type variable and
# never had to say the key was ordered; the published 6.1.3 does it twice, and
# both are an `UNCONSTRAINED TYPE VARIABLE` now. That is not a defect in the
# package — it is what `DESIGN.md` §9 and §G10 mean by the fork's `core`
# diverging — and the fork's own checkout is where the corresponding edit lives.
# `stock-gren` keeps the published one, because it is still the pre-fork oracle.
FORK_NODE = REPO / "std" / "node"

# The standard packages, `node`, `web-streams`, `protobuf` and the rest, are in no
# fork shell: a build includes the ones its modules import (`releasing.md`
# §RL15, Dnene106). `LOCAL_PACKAGES` is what a shell lists besides, which is
# nothing; a gate that needs one of this tree's other packages adds it.
LOCAL_PACKAGES: dict[str, Path] = {}

# The standard packages' names, which a manifest never lists: `packages` handed
# to `manifest()` by one of these names are dropped. The Windows kit
# (`bench/windows-kit`) carries this file without `std/` and builds nothing,
# so there it is empty.
STANDARD = {p.name for p in (REPO / "std").iterdir() if (p / "geng.toml").exists()} if (REPO / "std").is_dir() else set()

# The `beam` runtime's platform package, which a `beam` shell has where a
# `js` one has `node` (D406, `m2-interop.md` §EI15).
# The BEAM's default passes, in `Core.Pass`'s order: `js`'s with `inline`,
# which D487 leaves out of it (`docs/pre-m3-js.md` §JS12), and without
# `transient`, which writes nothing in place on the BEAM (D518, D582). The
# gates that pin post-pass Core from a `geng-hs` build name it, so that what
# they pin is what the inliner makes for the BEAM.
ALL_PASSES = "specialize,foldspec,inline,float,floatin,mutual,case,tailcall"

# Native's list (D491): every pass, with `mono` after `specialize` and `arraypop`
# (D713), `inplace` after them (D984), `drop` (D1026) and `appends` last
# (D1056). There is no native backend yet, so `geng-hs-mono` runs it on node,
# and `core-golden.py` pins what it makes (`docs/m3-native.md` §NA19).
NATIVE_PASSES = "specialize,foldspec,transient,arraypop,mono,inline,float,floatin,mutual,case,tailcall,inplace,drop,appends"

BEAM_PLATFORM = REPO / "std" / "beam"
OS_PLATFORM = REPO / "std" / "os"

# The compilers a fork shell says it builds with: the series the fork is.
GENG_RANGE = "0.1.0 <= v"


def from_version(package: Path) -> str:
    """A range from a package checkout's own version to its next breaking one:
    the dependency a project would write on that checkout."""
    version = tomllib.loads((package / "geng.toml").read_text())["package"]["version"]
    major, minor, _ = (int(part) for part in version.split("."))
    upper = f"0.{minor + 1}.0" if major == 0 else f"{major + 1}.0.0"
    return f"{version} <= v < {upper}"

# The wrapper that turns a case's pure `results` into observable output. It is
# per-runtime by construction (`DESIGN.md` §6): the BEAM and native targets
# will each need their own, and the corpus source stays free of any of them.
#
# There are two sets of the JS wrappers. `STOCK_RUNNERS` are what a `stock-gren`
# program has to be, a `Node.defineSimpleProgram`; `RUNNERS` are a target's with
# the `task-main` feature, whose `main` is a `Task Never {}` (D72,
# `m1b-source.md` §SO12). A target picks with `Target.runner`.
STOCK_JS_RUNNER = """module Harness.Runner exposing (main)

-- Generated by harness/run.py. Do not edit; edit the harness instead.

import Case
import Init
import Node
import Stream
import Task exposing (Task)


main : Node.SimpleProgram a
main =
    Node.defineSimpleProgram
        (\\env -> Node.endSimpleProgram (emit env))


emit : Node.Environment -> Task Never {}
emit env =
    Case.results
        |> Array.map (\\row -> row.name ++ " = " ++ row.value)
        |> String.join "\\n"
        |> (\\text -> Stream.writeLineAsBytes text env.stdout)
        |> Task.map (\\_ -> {})
        |> Task.onError (\\_ -> Task.succeed {})
"""

# The wrapper for a case whose subject is an effect rather than a value
# (`case.json`'s `"shape": "task"`). A `Task` that releases a resource cannot
# say so in what it returns — `bracket`'s release handler is a
# `Task Never {}` and has nowhere to put an answer — so such a case writes a
# line at each point it wants observed, and the ordering of the lines is the
# expectation.
#
# The writer is a **parameter**, not an import: what the case wants is
# `Console.write` (`docs/portable-core.md` P1), which is one of M1b's four
# mandatory effects and does not exist yet, and every runtime spells the
# stand-in differently. Handing it in keeps the case source free of any
# platform package, which is the same rule the pure shape follows.
STOCK_TASK_RUNNER = """module Harness.Runner exposing (main)

-- Generated by harness/run.py. Do not edit; edit the harness instead.

import Case
import Init
import Node
import Stream
import Task exposing (Task)


main : Node.SimpleProgram a
main =
    Node.defineSimpleProgram
        (\\env -> Node.endSimpleProgram (Case.run (write env)))


write : Node.Environment -> String -> Task Never {}
write env text =
    Stream.writeLineAsBytes text env.stdout
        |> Task.map (\\_ -> {})
        |> Task.onError (\\_ -> Task.succeed {})
"""

# The wrapper for a case that needs a permission first (`"shape": "init"`).
# `node`'s effects past the environment are behind a `Permission`, so
# `ChildProcess.run` cannot be reached from a `task` case. The case is
# `task`'s with the permission as a second argument, and `case.json`'s
# `permission` names the module whose `initialize` mints it: the runner mints
# it, because minting is the application's (D258) and the runner is the
# application. Stock mints it in an `Init.Task`, which is the only place stock
# can; the case source is the same on both (`m1b-extern.md` §H16).
STOCK_INIT_RUNNER = """module Harness.Runner exposing (main)

-- Generated by harness/run.py. Do not edit; edit the harness instead.

import Case
import Init
import Node
import Stream
import Task exposing (Task)
import {permission}


main : Node.SimpleProgram a
main =
    Node.defineSimpleProgram
        (\\env ->
            Init.await {permission}.initialize <| \\permission ->
                Node.endSimpleProgram (Case.run (write env) permission)
        )


write : Node.Environment -> String -> Task Never {{}}
write env text =
    Stream.writeLineAsBytes text env.stdout
        |> Task.map (\\_ -> {{}})
        |> Task.onError (\\_ -> Task.succeed {{}})
"""

STOCK_RUNNERS = {"pure": STOCK_JS_RUNNER, "task": STOCK_TASK_RUNNER, "init": STOCK_INIT_RUNNER}

JS_RUNNER = """module Harness.Runner exposing (main)

-- Generated by harness/run.py. Do not edit; edit the harness instead.

import Case
import Console
import Task exposing (Task)


main : Task Never {}
main =
    Case.results
        |> Array.map (\\row -> row.name ++ " = " ++ row.value ++ "\\n")
        |> String.join ""
        |> Console.write
"""

# `write` is still a parameter, though every target with `task-main` has
# `Console`: stock's runner hands in a `Stream` writer, and the case source is
# the same for both.
TASK_RUNNER = """module Harness.Runner exposing (main)

-- Generated by harness/run.py. Do not edit; edit the harness instead.

import Case
import Console
import Task exposing (Task)


main : Task Never {}
main =
    Case.run (\\text -> Console.write (text ++ "\\n"))
"""

INIT_RUNNER = """module Harness.Runner exposing (main)

-- Generated by harness/run.py. Do not edit; edit the harness instead.

import Case
import Console
import Task exposing (Task)
import {permission}


main : Task Never {{}}
main =
    {permission}.initialize
        |> Task.andThen (Case.run (\\text -> Console.write (text ++ "\\n")))
"""

RUNNERS = {"pure": JS_RUNNER, "task": TASK_RUNNER, "init": INIT_RUNNER}


def runner_source(shape: str, meta: dict, task_main: bool = True) -> str:
    """The generated `Harness.Runner` for a case: its shape's template, with the
    permission an `init` case names filled in."""
    template = (RUNNERS if task_main else STOCK_RUNNERS)[shape]
    if shape == "init":
        return template.format(permission=meta["permission"])
    return template


# --------------------------------------------------------------------------
# targets


@dataclass
class Step:
    """One process of a build, with what its stage of the pipeline needs set.

    A target whose build is one process has one of these and never names it;
    `Workspace.compile` reports a stage only where there is more than one.
    """

    name: str
    cmd: list[str]
    env: dict[str, str] = field(default_factory=dict)


@dataclass
class Target:
    """A (compiler, backend, runtime) triple the corpus can be run against."""

    name: str
    description: str
    # Features of the Geng language this target implements. A case that
    # `requires` a feature no target provides is reported as skipped, never as
    # passing: the corpus is written against the specification, and most of the
    # specification does not exist yet.
    features: set[str] = field(default_factory=set)
    # The source file extension this target's compiler reads. The corpus is
    # `.geng` on disk, and a workspace names each copied source for its target
    # (D301, `m1b-manifest.md` §MF10).
    extension: str = "geng"
    # How many times `--timeout` a program built here may take.
    patience: ClassVar[int] = 1

    def available(self) -> str | None:
        """None if runnable, else why not."""
        raise NotImplementedError

    def env(self) -> dict[str, str]:
        raise NotImplementedError

    def measured_env(self) -> dict[str, str]:
        """What a run whose peak memory a case bounds (`peak-resident-mb`)
        adds to `env`, so that the figure does not depend on the machine."""
        return {}

    def core(self) -> str:
        """Where this target's `gren-lang/core` comes from."""
        return "7.4.2"

    def node(self) -> str:
        """Where this target's `gren-lang/node` comes from."""
        return "6.1.3"

    def shell(self) -> dict:
        """`PROJECT_SHELL` with this target's `core` and `node` in it."""
        shell = json.loads(json.dumps(PROJECT_SHELL))
        shell["dependencies"]["direct"]["gren-lang/core"] = self.core()
        shell["dependencies"]["direct"]["gren-lang/node"] = self.node()
        return shell

    def manifest(
        self,
        packages: dict[str, Path] | None = None,
        dependencies: dict[str, str] | None = None,
        application: dict[str, str] | None = None,
    ) -> tuple[str, str]:
        """This target's project manifest, as a file name and its text.

        `packages` are packages on disk to add by name, and `dependencies`
        entries to add verbatim. `application` sets keys of a `geng.toml`'s
        `[application]` table, which `gren.json` does not have. Stock Gren
        reads `gren.json`, and a package on disk is a `local:` dependency
        there.
        """
        shell = self.shell()
        for name, path in (packages or {}).items():
            shell["dependencies"]["direct"][name] = f"local:{path}"
        shell["dependencies"]["direct"].update(dependencies or {})
        return "gren.json", json.dumps(shell, indent=4) + "\n"

    def write_manifest(
        self,
        directory: Path,
        packages: dict[str, Path] | None = None,
        dependencies: dict[str, str] | None = None,
        application: dict[str, str] | None = None,
    ) -> None:
        """Write `manifest()` into a project directory, removing the other
        target kind's manifest if an earlier run left one there."""
        name, text = self.manifest(packages, dependencies, application)
        for other in ("gren.json", "geng.toml"):
            if other != name and (directory / other).exists():
                (directory / other).unlink()
        (directory / name).write_text(text)

    def compile_cmd(self, root_module: str, output: str | None) -> list[str]:
        raise NotImplementedError

    def compile_steps(self, root_module: str, output: str | None) -> list["Step"]:
        """The processes a build of this target is, in order.

        One for every target but `geng-hs-staged`, whose build is cut at the
        driver seam and is four (`docs/m2-seam.md` §DS5 items 5 and 6). A step
        that fails ends the build and is what the case is judged on, so a
        refusal reached only in the last stage is still the refusal compared.
        """
        return [Step("compile", self.compile_cmd(root_module, output))]

    def finish(self) -> None:
        """Anything this target leaves running after its cases, ended. Only
        `geng-c-windows` has any: Wine's processes (m4-windows.md §WN28)."""

    def prepare(self) -> None:
        """Anything this target has to build once before any case runs.

        Only `geng-hs-staged` has one: a process of its pipeline is a Geng
        program, and a Geng program has to be compiled (`docs/m2-seam.md`
        §DS6.9). It is here rather than in `available()` because a target
        whose own tooling will not build is a failure and not a reason to
        skip the corpus.
        """
        return None

    def miscompiled(self, built: "Compile", case: "Case") -> str | None:
        """What is wrong with a build that succeeded, when its target can
        tell: None for every target but `geng-beam`."""
        return None

    def unbuilt(self, built: "Compile") -> str | None:
        """A compile failure that is this target being unfinished rather than
        the program being wrong, as the reason to skip the case.

        Only `geng-beam` has one, and it is a *measured* skip rather than a
        list of cases: the backend refuses a program holding something it has
        no Erlang for, by name, and a case is skipped for exactly as long as
        that is true of it. `docs/m2-beam.md` §BM17.8's fifth commit shortens
        the list by implementing primitive groups, and nothing has to be
        edited here when it does. A failure of any other kind is still a failure, which is what
        keeps the target honest about the cases it does run.
        """
        return None

    def skipped(self, case: "Case") -> str | None:
        """Why this target does not run a case at all, as the reason to skip
        it; `None` for every case but the few a target names. Only
        `geng-c-gc` names one (D521)."""
        return None

    def unanswered(self, run: subprocess.CompletedProcess) -> str | None:
        """Why a run that finished is not an answer, as the reason to skip the
        case; `None` for every run but those a target names. Only
        `geng-hs-sim` names one: a program that starts processes, with no
        stand-ins given (`docs/m4-simulation.md` §SM16)."""
        return None

    def unrun(self) -> str | None:
        """Why a build that succeeded is not run, as the reason to skip the
        case; `None` for a target that runs what it builds.

        Only `geng-c` has one, for as long as it has no backend: its build
        stops at the passed stage and its last step reads that stage back in
        Geng, so a case it skips has built and been read, which is all there
        is to hold until `internal/c-backend` exists (`docs/m3-native.md`
        §NA20).
        """
        return None

    def run_cmd(self, output: str) -> list[str]:
        raise NotImplementedError

    def runner(self, case: "Case") -> str:
        """The generated `Harness.Runner` for a case."""
        return runner_source(case.shape, case.meta, "task-main" in self.features)


def c_largest(text: str) -> int:
    """The statements of the largest function in a program's C: the lines that
    end in `;` between a function's head, at the start of a line, and its
    closing brace there. A table's rows end in `,` and are not counted
    (Dgmk141, `docs/m4-test-gaps.md` §TG6.16)."""
    most = n = 0
    inside = False
    for line in text.splitlines():
        if not inside:
            if line.endswith("{") and "(" in line and "=" not in line and not line.startswith((" ", "#", "struct", "typedef", "/*")):
                inside, n = True, 0
        elif line == "}":
            most, inside = max(most, n), False
        elif line.rstrip().endswith(";"):
            n += 1
    return most


def java_home() -> Path:
    """Devbox's JDK, or JAVA21's."""
    return Path(os.environ["JAVA21"]) if os.environ.get("JAVA21") else devbox_bin().parent


def devbox_bin() -> Path:
    return REPO / ".devbox" / "nix" / "profile" / "default" / "bin"


# What running under node gives every JavaScript target, stock's included
# (warts.md X22, D347). The corpus used to assume these; a case needing one
# now says so, so that a target without it skips the case instead of
# failing it at D320's gate or on a message only V8 writes.
#
#   node    the `node` package, and node and V8 themselves: a stack limit
#           that ends in V8's `RangeError`
#   web-streams  the `web-streams` package, whose externs are JavaScript only
#   crypto  the `crypto` package, the same
PLATFORM = {"node", "web-streams", "crypto"}


class GrenJsTarget(Target):
    """A `gren`-compatible compiler emitting JS, run under node."""

    def gren(self) -> list[str]:
        raise NotImplementedError

    def available(self) -> str | None:
        if not devbox_bin().is_dir():
            return f"no devbox profile at {devbox_bin()} (run `devbox install`)"
        if not (devbox_bin() / "node").exists():
            return "no node in the devbox profile"
        return None

    def env(self) -> dict[str, str]:
        e = dict(os.environ)
        e["PATH"] = f"{devbox_bin()}{os.pathsep}{e.get('PATH', '')}"
        return e

    def compile_cmd(self, root_module: str, output: str | None) -> list[str]:
        cmd = self.gren() + ["make", root_module]
        if output:
            cmd.append(f"--output={output}")
            if OPTIMIZE:
                # Only where there is code to generate: a reject case's
                # expectation is the compiler's error message, which this flag
                # has no business changing.
                cmd.append("--optimize")
        return cmd

    def run_cmd(self, output: str) -> list[str]:
        return ["node", output]


class StockGren(GrenJsTarget):
    """The published compiler, from devbox. The pre-fork baseline.

    `DESIGN.md` §9 item 2: the baseline is only trustworthy if it predates the
    fork, and it stops being an oracle at M1b where D2, D8 and the class
    signatures deliberately diverge.
    """

    def __init__(self) -> None:
        super().__init__(
            name="stock-gren",
            description="published gren 0.6.6 (devbox) -> JS -> node",
            # Stock's `core` has Web Streams as its module `Stream`, and a
            # case imports them as the fork's `WebStream` (`releasing.md`
            # Dnene166), so a case that needs them is not stock's.
            features=set(PLATFORM) - {"web-streams"},
            extension="gren",
        )

    def available(self) -> str | None:
        base = super().available()
        if base:
            return base
        if not (devbox_bin() / "gren").exists():
            return "no gren in the devbox profile"
        return None

    def gren(self) -> list[str]:
        return ["gren"]


class GengJs(GrenJsTarget):
    """Geng, `compiler/app`, making JavaScript for node: `internal/js-backend`
    links the program and writes it. `devbox run build` in `compiler` makes it.

    The name is from when the compiler was in Haskell and one in Geng was to be
    beside it (`docs/m4-self-host.md` §SH94). `stock-gren` is the oracle here: it
    predates the fork.

    It is the compiler as it ships, so it runs the Core->Core passes, which are
    the default since D169 (`docs/m1b-classes.md` §G47.7): specialization,
    decision trees and self tail calls. `geng-hs-nopasses` is the same compiler
    with them off.
    """

    def __init__(self) -> None:
        super().__init__(
            name="geng-hs",
            description="the geng fork, as it ships: Core, its passes -> JS -> node",
            # `core` is the fork's, so what the fork's `core` has is a feature
            # of the target. `task-bracket` is the first of them (D103).
            # `classes` is D124's `class Eq` and the `@derive` that fills it in:
            # stock has neither the class nor a parser for the attribute.
            # `inspect` is the `Inspect` module and its default import (§G43),
            # which is a second thing again: a case may need classes without
            # needing a class stock has no module for.
            # `sized-numeric-types` is D2's `Int64`, `UInt32`, `UInt64` and
            # `Float32` and the four modules beside them (§I13), and D342's
            # four narrow ones with theirs (m1b-narrow-int.md §NI8): stock has no
            # such types, so a case naming one does not compile there at all
            # and a divergence record would have nothing to record.
            # `char-fromcode-maybe` is C8's signature, which the fork has since
            # a `Char` became a codepoint (`m1b-str.md` §T12): stock's
            # `Char.fromCode : Int -> Char` cannot refuse a surrogate, so a case
            # asking it to does not compile there.
            # `graphemes` is D8's grapheme API — `String.graphemes`,
            # `graphemeLength` and `foldlGraphemes` (`m1b-str.md` §T19). Stock's
            # `String` has no such function, so `accept/graphemes` does not
            # compile there and there is no answer of stock's to record.
            # `scalar-value-escapes` is a `\u{...}` escape refusing a surrogate
            # (`m1b-str.md` §T24): stock accepts one, so a reject case naming
            # one compiles there and there is no rejection to check.
            # `ascii-module-names` is D171 (`m1b-str.md` §T25): stock's parser takes
            # `_` in an import alias, so the reject case compiles there.
            # `constrained-binding-monomorphic` is D157 (`classes.md` §0.3,
            # `m1b-classes.md` §G50): an unannotated value does not generalize a
            # constrained variable. Stock has no sized types for a width to be
            # wrong at, so there is nothing of stock's to compare.
            # `protobuf-runtime` is `std/protobuf` in the project shell
            # (`LOCAL_PACKAGES`), which stock's shell does not have and could
            # not build (`m1b-protobuf.md` §Q13).
            # `bytes-decode-reason` is D187's `Bytes.Decode.failWith` and
            # `decodeWithReason` (§Q16), which are the fork's `core` only.
            features=PLATFORM
            | {
                # D441's `Log`, which is `std/log` in the project shell.
                "log",
                # Dnene132's `ChildProcess.ProgramEnding`: the fork's `node`
                # says how a failed run ended, where stock has `exitCode`.
                "childprocess-ending",
                # Dgmk116: the fork's `node` writes a program's restore bytes
                # and puts stdin back at every ending (`Terminal.setRestoreBytes`,
                # `suspend`, m4-terminal.md §TU15); stock has neither.
                "terminal-restore",
                # Dnene137: a project's own module takes the name of a core
                # module that is not a default import; stock refuses it.
                "local-wins-over-core",
                # Dnene139: a pattern matches a negative number, `-1 ->`;
                # stock refuses one as "not possible ... at this time".
                "negative-number-patterns",
                # Dgmk100: a control character written as itself in a string
                # literal. Stock's backend leaves the `\u0007` the front end's
                # JSON carries as its six characters, and its parser refuses
                # them (compiler#407, docs/upstream/compiler-json-escapes-in-sources.md).
                "raw-controls-in-strings",
                # `std/url`, the fork's since D298, in the project shell;
                # stock's has the published `gren-lang/url` under another name.
                "url",
                "task-bracket",
                "task-race",
                # D373's `Task.parallel`, which only the fork's `core` has.
                "task-parallel",
                # D449's `Task.Context`, likewise.
                "task-context",
                "classes",
                "inspect",
                "sized-numeric-types",
                "char-fromcode-maybe",
                "unicode-version",
                "graphemes",
                "scalar-value-escapes",
                # D603: a multi-line string is indented from its opening
                # quotes' column (m1a-fmt.md §F22). Stock's parser takes the
                # indentation from the first line, so it compiles a string
                # whose lines start left of its quotes and there is no
                # rejection to check.
                "multiline-quote-indentation",
                # D604: a direction control written as itself in a literal or a
                # comment is refused (m1a-fmt.md §F22). Stock compiles one, so
                # there is no rejection to check.
                "bidi-controls-refused",
                "ascii-module-names",
                # Dnene101 (releasing.md §RL18): a Geng module under the `Ext`
                # or `Gren.Kernel` prefix is refused, since an extern's
                # implementation file is named there (m1b-extern.md §H15).
                # Stock compiles one, so there is no rejection to check.
                "reserved-module-prefixes",
                # Dnene121 (releasing.md §RL18.5): a written `exposing (..)`
                # is refused, on an import and on a module's header, with
                # the list to write instead. Stock compiles both.
                "exposing-everything-refused",
                "constrained-binding-monomorphic",
                "protobuf-runtime",
                "bytes-decode-reason",
                # D637: what core 7.5.0 added that the fork carries,
                # `Result.sequence`, `String.firstIndexOfFrom` and
                # `Char.replacementChar` (m3-sweep.md §SW22). Stock is held at
                # 7.4.2, which has none of them.
                "core-7-5-additions",
                # D682: what core 7.6.0 added that the fork carries,
                # `Bytes.toHexString` (m3-sweep.md §SW39).
                "core-7-6-additions",
                # Dnene88: `Time.fromTzif` and `Time.fromPosixRule`, and a
                # zone's era holding from its `start` minute on
                # (time-zones.md TZ5). Stock has neither function, and its
                # era starts a minute late (elm/time#7).
                "time-zone-rules",
                # D753: `Array.Builder.set` and `get`, which stock's builder
                # does not have (m3-cost.md §CO11), and D903's soundness of
                # them (m4-puritty.md §VA10).
                "builder-set",
                # D904 and D905: `Array.Builder.setMany`, `fill` and
                # `copyWithin`, and `Bytes.fromCodePoints` (m4-puritty.md
                # §VA11). Stock has none of them.
                "builder-runs",
                # D1031: `Bytes.Owned`, an affine bytes type only the fork's
                # `core` has (m4-owned-pages.md §OP13).
                "bytes-owned",
                # D863: `Bytes.flattenChecked`, `Bytes.Encode.encodeChecked`,
                # `Bytes.toHexStringChecked`, `Bytes.toHexStringProven` and
                # `Bytes.toStringLossyChecked` (m4-refine.md §RF32). Stock has
                # none of them.
                "bytes-checked",
                # Dnene5: `Array.rangeChecked`, and `Array.range` past 2^31 - 1
                # elements ending the program naming the limit (m4-refine.md
                # §RF41). Stock has no `rangeChecked`, and its `range` tries to
                # build the elements.
                "array-checked",
                # D641: `String.Parser.keyword` ends a word at a letter or
                # number in any script (m3-sweep.md §SW25). Stock 7.4.2 ends it
                # at ASCII, so `let` matches the front of `letés`.
                "keyword-unicode-boundary",
                "extern",
                # An extern implemented in JavaScript: a case that ships
                # `src/Ext/*.js`, or is about the `js` row's own rules (D347).
                # `extern` alone is the attribute, which every backend has.
                "extern-js",
                "filehandle-metadata",
                "crypto-unreleased",
                # D71's mailbox, which replaces `Platform.Sub`. Only the fork
                # has it: stock `core` has no `Source` module at all.
                "source",
                # D72's `main : Task Never {}` (`m1b-source.md` §SO12). Stock
                # runs a `Program`, a `String` or an `Html` and nothing else,
                # and it picks the harness's runner templates as well as gating
                # the cases about `main`.
                "task-main",
                # `Console` (D34, `portable-core.md` P1), the one effect every
                # runtime has. Stock's `core` has `Stream.Log` in its place.
                "console",
                # D754's `Process.work`, a count of the work done so far
                # (m3-cost.md §CO13). Stock's `core` has no such function.
                "process-work",
                # D479's `Core.Pass.Mutual`: a local group whose calls to one
                # another are all tail calls is a loop, so D481's floor for it
                # is a million deep. Stock has no such pass.
                "mutual-tail-loops",
                # D482: a local group of unannotated functions that call one
                # another is generalized as one group. Stock refuses
                # `accept/let-rec-generalize`'s `pick` at `String` (compiler#389).
                "let-rec-generalizes",
                # D258: a package may not refer to another package's
                # `@capability`. Stock has no such attribute.
                "capabilities",
                # The command managers' functions as tasks (m1b-source.md
                # §SO16): `Random.generate` and `seedFromEntropy`, and
                # `ChildProcess.spawn` answering a `Child`. Stock's are `Cmd`s.
                "commands-as-tasks",
                # `Platform`, `Cmd` and `Sub` are gone, and with them effect
                # managers, ports and every `main` but a task (m1b-source.md
                # §SO19). Stock has all of them.
                "no-platform",
                # D279: `port` is an ordinary name (m1b-source.md §SO20).
                # Stock reserves it.
                "port-not-reserved",
                # D358: `(e : T)`, an annotation on a parenthesized expression
                # (expr-annotation.md §EA8). Stock's parser refuses the colon.
                "expression-annotation",
                # D814: `(name : Type where predicate)`, a named and refined
                # argument or result (m4-refine.md §RF13), read by both parsers
                # and checked by `geng make` on every target (D833). Stock's
                # parser refuses the colon.
                "refinement-syntax",
                # D920, D921: `(taken b : T)` in a signature and `@affine` on a
                # custom type (m4-own.md §OW21), read by both parsers and
                # carried into Core and the documentation. Stock's parser
                # refuses both.
                "ownership-marks",
                # K7, D297: `core` comes with the compiler, and a manifest that
                # lists it is refused for that (m1b-manifest.md §MF7). Stock's
                # `core` is a published package every manifest lists.
                "toolchain-core",
                # D649: a nested type's derived `Eq` calls itself at a larger
                # type, which no specializer can enumerate (m3-sweep.md §SW31).
                # It runs where a dictionary is left at run time, so not on
                # `geng-hs-spec`, which refuses a give-up; natively since D763,
                # a per-shape copy taking its witnesses as arguments. Stock
                # compiles the `Array` shape and has no classes.
                "polymorphic-recursion",
                # D894: `Time.monotonic`, P1's monotonic clock (m4-puritty.md
                # §VA4). Stock's `Time` has no monotonic clock.
                "time-monotonic",
                # Dgmk124: the effect restriction (m3-sweep.md §SW48). A `let`
                # whose right side may write in place or log has one type.
                # Stock generalizes it, and compiles a use at two types.
                "effect-restriction",
            },
        )
        self.root = REPO / "compiler"

    def available(self) -> str | None:
        base = super().available()
        if base:
            return base
        if not (self.root / "app").exists():
            return (
                "not built — run `devbox run build` in compiler"
            )
        return None

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_STD"] = str(FORK_STD)
        return e

    def gren(self) -> list[str]:
        """The command line, `compiler/app`."""
        return [str(self.root / "app")]

    def core(self) -> str:
        return f"local:{FORK_CORE}"

    def node(self) -> str:
        return f"local:{FORK_NODE}"

    def manifest(
        self,
        packages: dict[str, Path] | None = None,
        dependencies: dict[str, str] | None = None,
        application: dict[str, str] | None = None,
    ) -> tuple[str, str]:
        """A `geng.toml`: no standard package, since a build includes the ones
        its modules import (`releasing.md` §RL15, Dnene106), and every other
        package by its identifier (D295) with a `[sources]` path, so nothing
        is fetched (`m1b-manifest.md` §MF8). A dependency's range starts at the
        version its checkout's manifest has, which is the version a path source
        builds with. The runtime follows the target: `beam` for a `beam`
        project (D405), `jdk` for a `jvm` one, `os` for a `native` one (`m3-native.md` §NA20), `host`
        for a native library (D619), and `node` otherwise."""
        target = (application or {}).get("target")
        if target == "native" and (application or {}).get("runtime") == "host":
            runtime = "host"
        elif target == "beam":
            runtime = "beam"
        elif target == "jvm":
            runtime = "jdk"
        elif target == "native":
            runtime = "os"
        else:
            runtime = "node"
        shell = {**LOCAL_PACKAGES}
        on_disk = {name: path for name, path in {**shell, **(packages or {})}.items() if name not in STANDARD}
        keys = {"geng": GENG_RANGE, "runtime": runtime, **(application or {})}
        lines = ["[application]"]
        lines += [f"{key} = {json.dumps(value)}" for key, value in keys.items()]
        lines += ["", "[dependencies]"]
        for name, path in on_disk.items():
            lines.append(f"{json.dumps(name)} = {json.dumps(from_version(path))}")
        for name, constraint in (dependencies or {}).items():
            lines.append(f"{json.dumps(name)} = {json.dumps(constraint)}")
        lines += ["", "[sources]"]
        for name, path in on_disk.items():
            lines.append(f"{json.dumps(name)} = {{ path = {json.dumps(str(path))} }}")
        return "geng.toml", "\n".join(lines) + "\n"


class GengNoPasses(GengJs):
    """The fork with every Core->Core pass turned off.

    `docs/core.md` C4 says decision-tree construction is an *optional* pass
    whose output is still Core, and C12 turns that into an obligation: the same
    programs, with and without the passes, answering the same. Since D169
    (`docs/m1b-classes.md` §G47.7) the passes are the compiler's default, so
    `geng-hs` is the "with" half and this is the "without": witnesses passed at
    run time, pattern matches as nested tests, and self tail calls as calls.

    It was `geng-hs-passes` until 2026-09-13, which turned the passes *on* when
    the default was off. The pair tests the same thing from the other side.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-hs-nopasses"
        self.description = "the geng fork, no Core->Core passes -> node"

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_CORE_PASSES"] = "none"
        return e


class GengSpecialize(GengJs):
    """The fork with specialization on, and nothing else.

    `docs/m1b-classes.md` §G27 is the pass and this is its gate: the same
    programs, with and without it, answering the same. It gets a target of its
    own rather than riding on `geng-hs`, which runs all three passes, because it
    is the one pass that is not a function of a single module — it reads every
    module's Core to find what instantiations a program asks for, and it writes
    new bindings into the module that declared the generic one. A failure here is
    the specializer's; a failure only in `geng-hs` is the three of them
    interacting, which is the other thing worth being able to tell apart.

    What it erases is witnesses, not types (D126): `Core.Lower.Expression` emits
    no `ETyLam` or `ETyApp` and nothing else does either, so the two type-level
    nodes C2 marks have nothing to erase until something produces them.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-hs-spec"
        self.description = "the geng fork, witnesses specialized away -> node"
        self.features = self.features - {"polymorphic-recursion"}

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_CORE_PASSES"] = "specialize"
        # D127: the claim is about a linked program, so the compiler checks it
        # where the roots are known and refuses to emit one that still carries a
        # witness node. §G27.3 lets the pass give up on a site, so this is the
        # target's flag rather than an ordinary build's — what it turns into a
        # standing gate is that the pass is *complete* on every case here.
        e["GENG_SPECIALIZE_STRICT"] = "1"
        return e


class GengMono(GengJs):
    """The fork with native's passes, monomorphization among them, run on node.

    `Core.Pass.Mono` is the native target's (D491, `docs/m3-native.md` §NA19):
    every type variable a program reaches is copied away, one copy per
    definition and per the shape of each variable (D492), and what nothing
    determines is `{}` (D493). There is no native backend to run the result
    yet, and JavaScript does not need it, but JavaScript runs it: the copies,
    their names and every rewritten reference are a program that has to answer
    what the program did before the pass. So this is native's pass list on
    `geng-hs`'s backend, and `GENG_MONO_STRICT=1` refuses a linked program in
    which a reachable binding still has a type variable, which makes the
    corpus the standing measure that the pass leaves none.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-hs-mono"
        self.description = "the geng fork, native's passes (monomorphized by shape) -> node"

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_CORE_PASSES"] = NATIVE_PASSES
        e["GENG_MONO_STRICT"] = "1"
        return e


class GengArrayTransient(GengJs):
    """The fork with JavaScript's passes and `arraytr`, run on node.

    `Core.Pass.ArrayTransient` (D697, `docs/m3-pushlast.md` §PL16) is the
    BEAM's alone (D703), and the BEAM's transient is Erlang's persistent
    `array`, so a rewrite the rule should not have made still answers the same
    there. JavaScript's transient is written in place, and copies first through
    a header that has been written through or handed out: that copy is what
    makes the pass a cost rule and not a safety rule (§PL5), and this target is
    where a corpus case can show it is not.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-hs-arraytr"
        self.description = "the geng fork, JavaScript's passes and the Array transient pass -> node"

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_CORE_PASSES"] = "specialize,foldspec,transient,arraytr,inlinematch,float,floatin,mutual,case,tailcall"
        return e


class GengSimulate(GengJs):
    """The fork with `--simulate`: every effect on the engine's virtual clock.

    `docs/m4-simulation.md` §SM12, Dgmk63. A simulation build takes each
    `Task` extern from its package's `src/Ext/Sim/`, and a case that reaches
    only `core`'s effects answers here as it does on `geng-hs`: the console's
    text in the same order, a sleep finishing in no real time. So every such
    case checks the simulations against the real externs. A case that reaches
    an extern with no simulation is refused at build time (EXTERN HAS NO
    SIMULATION), and is a skip here, not a failure. So is one that starts a
    program, which a simulation runs a stand-in for and a case gives none
    (§SM16).
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-hs-sim"
        self.description = "the geng fork with --simulate: core's effects simulated, seed 1 -> node"

    def compile_cmd(self, root_module: str, output: str | None) -> list[str]:
        cmd = super().compile_cmd(root_module, output)
        if output:
            cmd.append("--simulate")
        return cmd

    def unbuilt(self, built: "Compile") -> str | None:
        text = built.proc.stdout + built.proc.stderr
        if "EXTERN HAS NO SIMULATION" not in text:
            return None
        files = sorted({line.split(": src/Ext/Sim/", 1)[1].split(" ", 1)[0] for line in text.splitlines() if " is not in its package" in line and ": src/Ext/Sim/" in line})
        functions = sorted({line.rsplit(" does not declare ", 1)[1].strip() for line in text.splitlines() if " does not declare " in line})
        parts = (["no simulation of " + ", ".join(files)] if files else []) + (["simulations lack " + ", ".join(functions)] if functions else [])
        return "; ".join(parts)

    def unanswered(self, run: subprocess.CompletedProcess) -> str | None:
        # A case run as it is gives no stand-ins: its programs are only
        # simulated under `geng simulate`, harness/simulation/programs.
        if run.returncode != 0 and "this run was given none" in run.stderr:
            return "starts a program, and has no stand-ins"
        return None


# `GENG_HARNESS_NODE20` names another node to run in its place, to find which
# release of 20 a case first passes on (m4-test-gaps.md §TG6.9).
NODE20 = Path(os.environ.get("GENG_HARNESS_NODE20") or REPO / "harness" / "node20" / ".devbox" / "nix" / "profile" / "default" / "bin" / "node")


class GengNode20(GengJs):
    """`geng-hs`'s programs run under Node.js 20.12.2, the oldest engine the
    release notes promise that devbox offers (Dgmk69, Dgmk137;
    m4-test-gaps.md §TG6.9, P5).

    Every other JavaScript target runs the devbox's one Node.js, so a program
    that needs something newer than the floor passes everywhere. Bug 1 of
    §TG1 was one: a name with a letter past the engine's Unicode stopped the
    program loading, and the harness's engine knew the letter. 20.12.2 is at
    Unicode 15.0. Its own devbox project, `harness/node20`, keeps its `node`
    off every other target's PATH. A reject case compiles here exactly as it
    does on `geng-hs`, so it is skipped.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-hs-node20"
        self.description = "geng-hs's programs under Node.js 20.12.2, the oldest the notes promise"

    def available(self) -> str | None:
        base = super().available()
        if base:
            return base
        if not NODE20.exists():
            return f"no node at {NODE20} (run `devbox install` in harness/node20)"
        return None

    def skipped(self, case: "Case") -> str | None:
        if case.kind == "reject":
            return "a reject case compiles as it does on geng-hs"
        return None

    def run_cmd(self, output: str) -> list[str]:
        return [str(NODE20), output]


class GengWire(GengJs):
    """The fork with every module put through the Core wire format.

    `docs/core.md` C10 is the wire format and D90 is why this target exists: a
    codec that nothing calls is a codec whose bugs are found at M2. With
    `GENG_WIRE=1` set, `Generate.programCore` encodes each module, decodes the
    bytes back and hands the backend what came out — so every case here answers
    from Core that has been through the bytes, and a codec that drops a field
    fails on a program computing a different answer rather than on an assertion.

    It is the whole-program half of the serializer's gate. `harness/wire.py` is
    the other half, and it asks the questions a running program cannot: whether
    the bytes are in canonical form, and whether a second implementation reading
    the schema alone agrees about them.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-hs-wire"
        self.description = "the geng fork, Core through the wire format -> node"

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_WIRE"] = "1"
        return e


class GengBodies(GengJs):
    """The fork with every extern that has a Geng body compiled as its body.

    D222 lets an `@extern` carry a Geng body, which a backend with no row in the
    extern's language compiles, and D225 is why this target exists: an
    implementation and its body have to answer the same, and on JavaScript the
    implementation always wins, so without a setting the body would only ever run
    on a backend nobody has written yet. `GENG_EXTERN_BODIES=1` makes
    `Core.Program.chooseExterns` keep the body everywhere, so every case here runs
    through the Geng code the other backends will run, beside `geng-hs` running
    the same case through the host (`docs/m1b-json.md` §O17, §O19).

    Everything else is `geng-hs`'s: all three passes, no wire round trip. A case
    whose answer differs only here is an implementation and its body
    disagreeing.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-hs-bodies"
        self.description = "the geng fork, externs compiled as their Geng bodies -> node"

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_EXTERN_BODIES"] = "1"
        return e


class GengStaged(GengJs):
    """The fork with the driver seam cut: a build is four processes, one of
    them Geng.

    `docs/m2-seam.md` §DS5 items 5 and 6, and it is the standing form of what
    §DS6.6 measured once by hand. `Core.Stage`'s two switches make one `geng
    make` three, and `harness/core-pass` is the fourth, between the first two:

        GENG_STAGE_WRITE=front:front                   the front end's Core
        node core-pass front geng                      the Geng identity pass
        GENG_STAGE_READ=front:geng  GENG_STAGE_WRITE=passed:passed   the passes
        GENG_STAGE_READ=passed:passed                  the backend

    Each stage after the first takes the program from `.corepb` files a
    different process wrote — a module each, and a `program.corepb` holding
    D378's roots, target, mode and runtime — so what this target answers with
    is a program that crossed the wire three times as files rather than as
    bytes in a round trip. `geng-hs-wire` is the round trip (D90); this is the
    seam C11 and D1 put a Geng pass program and the BEAM backend into.

    __The Geng process is what makes this a build in two languages.__ It reads
    the front end's Core into `Geng.Core`, writes it back with D92-D94's
    tables and D95's deltas rebuilt from the content (D381), and fails if the
    bytes it wrote are not the bytes it read — so the passes compile a program
    a Geng program produced, and a divergence ends the build at the stage that
    caused it rather than surviving into the answer. It is folded into this
    target rather than given one of its own because a second target would
    re-run the same three processes for a claim this one already
    makes, at four times the cost of the process it is here to add.

    __Only accept cases are staged.__ A reject case's subject is a refusal,
    and most refusals come before a program exists at all: the front end never
    reaches `Generate`, so stage 1 writes no directory and stage 2 would fail
    on a directory that is not there — a rejection for the wrong reason, which
    `run_reject` cannot tell from the right one. So a reject case is compiled
    here as `geng-hs` compiles it, in one process, and what this target adds
    is the accept half. The refusals a staged build *could* reach differently
    are the backend's, and `geng-hs` holds those.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-hs-staged"
        self.description = "the geng fork, built as four processes over Core files, one of them Geng -> node"
        self.pass_app: Path | None = None

    def prepare(self) -> None:
        self.pass_app = build_core_pass(self)
        # A compiler that ignores GENG_STAGE_READ builds every case from its
        # source and passes them all with nothing staged, as the front end in
        # Geng did at first (docs/m4-self-host.md §SH75).
        ignored = subprocess.run(
            self.compile_cmd("Main", "ignored"),
            cwd=self.pass_app.parent,
            env={**self.env(), "GENG_STAGE_READ": "front:no-such-stage"},
            capture_output=True,
            timeout=900,
        )
        if ignored.returncode == 0:
            raise SystemExit("geng-hs-staged: a build told to read a stage that is not there succeeded, so GENG_STAGE_READ is not read and this target would test nothing")

    def compile_steps(self, root_module: str, output: str | None) -> list[Step]:
        cmd = self.compile_cmd(root_module, output)
        front = f"{STAGE_DIR}/front"
        rewritten = f"{STAGE_DIR}/geng"
        passed = f"{STAGE_DIR}/passed"
        return [
            Step("front end", cmd, {"GENG_STAGE_WRITE": f"front:{front}"}),
            Step("geng pass", [str(devbox_bin() / "node"), str(CORE_PASS / "worker.js"), str(self.pass_app), front, rewritten]),
            Step(
                "passes",
                cmd,
                {"GENG_STAGE_READ": f"front:{rewritten}", "GENG_STAGE_WRITE": f"passed:{passed}"},
            ),
            Step("backend", cmd, {"GENG_STAGE_READ": f"passed:{passed}"}),
        ]


CORE_PASS = REPO / "harness" / "core-pass"


def build_core_pass(target: Target) -> Path:
    """`harness/core-pass/Main.geng`, compiled against `internal/core-wire`.

    Its own shell, for the reason `wire.py`'s codec has one: in
    `LOCAL_PACKAGES` the package would be compiled into every case's workspace
    and its modules into `core-golden.py`'s `deps.sha256`, for a package no
    corpus case imports.
    """
    project = WORK / "core-pass"
    shutil.rmtree(project, ignore_errors=True)
    (project / "src").mkdir(parents=True)
    target.write_manifest(
        project, {"github.com/geng-language/core-wire": REPO / "internal" / "core-wire"}
    )
    shutil.copyfile(CORE_PASS / "Main.geng", project / "src" / "Main.geng")
    app = project / "app"
    proc = subprocess.run(
        target.compile_cmd("Main", "app"),
        cwd=project,
        env=target.env(),
        capture_output=True,
        timeout=900,
    )
    if proc.returncode != 0:
        raise SystemExit(
            "the Geng pass program does not build:\n"
            + (proc.stdout + proc.stderr).decode("utf-8", "replace")
        )
    return app


# Where a staged build's stage directories go, relative to the workspace, which
# is a build's working directory. `Core.Stage.write` clears the `.corepb` files
# already there, so one pair of directories serves every case a workspace runs.
STAGE_DIR = ".geng-stage"


# THE BEAM TARGET (`docs/m2-beam.md` §BM19.4)

BEAM_PKG = REPO / "internal" / "beam-backend"
WIRE_PKG = REPO / "internal" / "core-wire"
BEAM_BACKEND = REPO / "harness" / "beam-backend"


def build_beam_backend(target: Target, project: Path) -> Path:
    """`harness/beam-backend/Main.geng`, compiled against `internal/beam-backend`.

    Its own shell, for the reason `build_core_pass`'s is: in `LOCAL_PACKAGES`
    these packages would be compiled into every corpus case's workspace and
    their modules into `core-golden.py`'s `deps.sha256`, for packages no case
    imports.

    `project` is the caller's, and it is an argument because two callers
    wanted one: this target and `harness/beam.py`. Since §BM24 only the latter
    calls it -- a corpus build runs the backend inside `geng make` -- and the
    argument stays because a work directory of one's own is
    `harness/README.md`'s rule for running the gates together, which sharing
    this one broke twice in one day.
    """
    shutil.rmtree(project, ignore_errors=True)
    (project / "src").mkdir(parents=True)
    target.write_manifest(
        project,
        {
            "github.com/geng-language/beam-backend": BEAM_PKG,
            "github.com/geng-language/core-wire": WIRE_PKG,
        },
    )
    shutil.copyfile(BEAM_BACKEND / "Main.geng", project / "src" / "Main.geng")
    proc = subprocess.run(
        target.compile_cmd("Main", "app"),
        cwd=project,
        env=target.env(),
        capture_output=True,
        timeout=900,
    )
    if proc.returncode != 0:
        raise SystemExit(
            "the BEAM backend's driver does not build:\n"
            + (proc.stdout + proc.stderr).decode("utf-8", "replace")
        )
    return project / "app"


# THE C TARGET (`docs/m3-native.md` §NA20, §NA21)

C_PKG = REPO / "internal" / "c-backend"
C_RUNTIME = C_PKG / "runtime"
C_BACKEND = REPO / "harness" / "c-backend"

# D490's flags, which every native compile passes whatever else it does, and
# the warnings: a warning in emitted C is a finding about `Geng.C.Print`.
C_FLAGS = [
    "-std=c11",
    "-Wall",
    "-Wextra",
    "-ffp-contract=off",
    "-fno-fast-math",
    "-fstack-clash-protection",
]


# D490's UBSan build, which `geng-c` compiles every case with: undefined
# behaviour in emitted C, the kernel or the runtime ends the run.
C_UBSAN = ["-O1", "-g", "-fsanitize=undefined,float-cast-overflow", "-fno-sanitize-recover=all"]
# The runtime as a Linux build compiles it: the shared files and Linux's part,
# whose directory is on the include path (`docs/m4-windows.md` §WN14).
C_RUNTIME_SOURCES = [C_RUNTIME / "geng.c", C_RUNTIME / "geng_rt.c", C_RUNTIME / "linux" / "geng_sys.c"]
C_RUNTIME_INCLUDES = [f"-I{C_RUNTIME}", f"-I{C_RUNTIME / 'linux'}"]
# `core`'s `c` rows, where ffi.md F1 puts them (D499, §NA24).
C_CORE_ROWS = REPO / "std" / "core" / "src" / "Ext"


C_BOEHM = C_PKG / "boehm"


def c_boehm() -> list[str]:
    """Boehm for a C compile the harness runs itself: the carried source's
    headers and an executable's threaded object, built as `geng make` builds
    it (D644, `m3-sweep.md` §SW29), once for each state of the source, into
    `.harness-work/boehm/`. A `geng make` brings its own Boehm, so this is
    never given to one through `GENG_CFLAGS`, where it would be linked twice."""
    sources = sorted(p for p in C_BOEHM.rglob("*") if p.is_file())
    digest = hashlib.sha256()
    for path in sources:
        digest.update(str(path.relative_to(C_BOEHM)).encode() + b"\0" + path.read_bytes())
    obj = REPO / ".harness-work" / "boehm" / digest.hexdigest()[:16] / "gc.o"
    if not obj.exists():
        obj.parent.mkdir(parents=True, exist_ok=True)
        part = obj.with_name(f"gc.o.{os.getpid()}")
        subprocess.run(
            [str(devbox_bin() / "clang"), "-c", "-O2", "-fPIC", "-fvisibility=hidden", "-DGC_THREADS",
             "-I", str(C_BOEHM / "include" / "gc"), "-o", str(part), str(C_BOEHM / "geng_gc.c")],
            check=True,
            env={**os.environ, **c_env()},
        )
        os.replace(part, obj)
    return [f"-I{C_BOEHM / 'include' / 'gc'}", f"-I{C_BOEHM / 'include'}", str(obj), "-lpthread"]


def pkg_config_env() -> dict[str, str]:
    """devbox's `pkg-config` and the profile's `.pc` files, so that a
    package's `[native]` table (D890) is answered from Nix's libraries and never
    the machine's (`m4-puritty.md` §VA2): `accept/native-pkg-config` links
    zlib this way."""
    profile = devbox_bin().parent
    return {
        "GENG_PKG_CONFIG": str(devbox_bin() / "pkg-config"),
        "PKG_CONFIG_PATH": f"{profile / 'share' / 'pkgconfig'}:{profile / 'lib' / 'pkgconfig'}",
    }


def c_env() -> dict[str, str]:
    """nixpkgs' compiler wrapper adds `-fwrapv` and three other hardening flags
    to every compile unless this is empty, and `-fwrapv` hides a signed
    overflow from UBSan (§NA20, D500)."""
    return {"NIX_HARDENING_ENABLE": ""}


def build_c_backend(target: Target, project: Path) -> Path:
    """`harness/c-backend/Main.geng`, compiled against `internal/c-backend`,
    in a shell of its own for `build_beam_backend`'s reason."""
    shutil.rmtree(project, ignore_errors=True)
    (project / "src").mkdir(parents=True)
    target.write_manifest(
        project,
        {
            "github.com/geng-language/c-backend": C_PKG,
            "github.com/geng-language/core-wire": WIRE_PKG,
        },
    )
    shutil.copyfile(C_BACKEND / "Main.geng", project / "src" / "Main.geng")
    proc = subprocess.run(
        target.compile_cmd("Main", "app"),
        cwd=project,
        env=target.env(),
        capture_output=True,
        timeout=900,
    )
    if proc.returncode != 0:
        raise SystemExit(
            "the C backend's driver does not build:\n"
            + (proc.stdout + proc.stderr).decode("utf-8", "replace")
        )
    return project / "app"


def erlc_warnings(text: str) -> list[str]:
    """The warnings `erlc` gave, each without its place: the message after
    `Warning: `, and a line it names (`a previous clause at line 14`) left out,
    so that a record does not move with the code around it."""
    return [
        re.sub(r" at line \d+", "", line.split("Warning: ", 1)[1].strip())
        for line in text.splitlines()
        if "Warning: " in line
    ]


class GengBeam(GengJs):
    """The fork's front end and passes, and a Geng backend that writes Erlang.

    `docs/m2-beam.md` §BM17.8's fourth commit, and the first target whose
    runtime is not JavaScript. The backend is a Geng package the compiler's
    own front end imports (D382), so **a build is one process, and this target
    runs the command a person would**:

        geng make Main --output=app    -> app, and app.otp/ beside it

    Inside it, `geng make` runs the binary with `GENG_STAGE_WRITE` set, links
    and emits the Core it left, writes out the runtime it carries, runs `erlc`
    over that and over each package's `src/Ext/*.erl`, and writes D384's
    escript (§BM23, §BM24). `erlc` and `escript` come off `PATH`, which
    `Target.env` puts the devbox profile on; `--erlc=` and `--escript=` are
    how a build is pointed at another toolchain, and nothing here needs them.

    What runs the program is the escript, which is D384's answer to what a
    user is handed: a single file carrying every module, the runtime with
    them, which runs from anywhere with nothing on the code path. The
    directory it was built from stays, because it is the artifact a release,
    an `erl -pa` and a `gen_server` host want, and `geng_main:main/0` is still
    how they enter.

    **The gate is the compiler's, not this target's.** D320's check — every
    extern a build reaches serves the target it is built for — runs in the
    first process, against `target = "beam"`, so a program naming a
    JavaScript-only extern is refused there and with the compiler's wording.
    That is why the feature set below drops `extern-js`, `node`, `web-streams` and
    `crypto`: those 25 cases are about JavaScript, and a case the corpus marks
    for a feature this target does not have is skipped rather than failed
    (§BM17.6).
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-beam"
        self.description = "the geng fork, Core emitted as Erlang by a Geng backend -> erlc -> the BEAM"
        self.features = self.features - {
            "extern-js",
            "node",
            "web-streams",
            "crypto",
            "crypto-unreleased",
            "filehandle-metadata",
            # `deep-stack`: a process's stack grows on the heap. `beam`: the
            # `beam` package's own modules, `Beam.Terminal` among them
            # (Dgmk117), which only a `beam` project has.
        } | {"deep-stack", "beam"}

    def manifest(
        self,
        packages: dict[str, Path] | None = None,
        dependencies: dict[str, str] | None = None,
        application: dict[str, str] | None = None,
    ) -> tuple[str, str]:
        return super().manifest(
            packages, dependencies, {"target": "beam", **(application or {})}
        )

    def available(self) -> str | None:
        base = super().available()
        if base:
            return base
        for tool in ("erlc", "erl", "escript"):
            if not (devbox_bin() / tool).exists():
                return f"no {tool} in the devbox profile (`devbox.json` pins OTP 28.5.0.6)"
        return None

    # What the compiler writes when it will not emit a program
    # (`Terminal.Beam.build`, verbatim on standard error).
    UNBUILT = "the BEAM backend has no Erlang for "

    def unbuilt(self, built: "Compile") -> str | None:
        text = built.proc.stdout + built.proc.stderr
        if self.UNBUILT not in text:
            return None
        missing = sorted(
            {
                line.split(": the ", 1)[1].split(",", 1)[0]
                for line in text.splitlines()
                if ": the " in line
            }
        )
        count = text.split(self.UNBUILT, 1)[1].split(" ", 1)[0]
        detail = ", ".join(missing[:3]) + ("…" if len(missing) > 3 else "")
        return f"the backend has no Erlang for {count} bindings: {detail or 'see the log'}"

    def measured_env(self) -> dict[str, str]:
        # The BEAM starts a scheduler a hardware thread, each with its own
        # allocator instances, and each keeps the carriers its share of a
        # case's processes freed: `source-parallel-children-freed` peaks at
        # 72 MB on one scheduler, 120 on 16 and 168 on 32, where idle `erl`
        # is 66, 74 and 84. A leak grows with the work and not with the
        # threads (670 MB before D569), so the bound is held at 16, the
        # machine the bounds were set on (`m4-puritty.md` §VA12).
        return {"ERL_FLAGS": "+S 16"}

    def miscompiled(self, built: "Compile", case: "Case") -> str | None:
        # `erlc` compiles the emitted Erlang with every warning on that the
        # emitter does not turn off (`Geng.Beam.Emit.preamble`), so one it
        # still gives is a defect in what Geng emits, as `suites.py` holds
        # the suites' BEAM builds to. A case may record the warnings it is
        # known to give (`erlc-warnings`): one it gives that is not recorded
        # fails it, and so does one recorded that it no longer gives, so that
        # the record comes down with the fix (`m4-terminal.md` §TU20.3,
        # `m3-sweep.md` §SW51).
        found = sorted(set(erlc_warnings(built.proc.stdout + built.proc.stderr)))
        recorded = sorted(set(case.meta.get("erlc-warnings", [])))
        if found == recorded:
            return None
        new = [w for w in found if w not in recorded]
        if new:
            return f"erlc warns about the emitted code: {new[0]}"
        gone = [w for w in recorded if w not in found]
        return f"erlc no longer warns {gone[0]!r}: take it out of the case's erlc-warnings"

    def run_cmd(self, output: str) -> list[str]:
        # The escript, by its shebang, which is how a user runs it: `escript`
        # is in the devbox profile and `Target.env` puts that on `PATH`.
        # Nothing here names the build directory, which is the whole claim --
        # the archive carries the modules. `geng_main:main/1` enters,
        # `main/0` halts with what `geng_rt:run_main` answered, and that is
        # how an exit status leaves a BEAM node (§E18.7).
        return ["./" + output]


class GengC(GengJs):
    """The fork built for `target = "native"`: `geng make`, which runs the
    front end, D320's gate and native's passes, then `internal/c-backend` and
    the C compiler in the same process (`Terminal.Native`, §NA25), and then
    the executable it made.

    `docs/m3-native.md` §NA20–§NA25. A case is built as a `native`
    application running on `os`, with the command a person would run:

        geng make Main --output=app      the stage, the C, and the binary
        ./app                            run

    The C is compiled as D490's UBSan gate asks, through `GENG_CFLAGS`:
    `-O1 -fsanitize=undefined,float-cast-overflow -fno-sanitize-recover=all`,
    and `-Wall -Wextra -Werror`, since a warning in emitted C is a finding
    about `Geng.C.Print`. They reach the compile of the Boehm `geng make`
    carries too (D644). `GENG_MONO_STRICT=1` holds `Mono` to leaving no
    type variable.

    The features are `geng-beam`'s: the 25 cases about JavaScript are the
    same 25 here (§NA4). A case whose program reaches an extern with no `c`
    row is refused at D320's gate, which on an accept case is this target
    being unfinished, and it is skipped naming the externs. `core`'s ten have
    rows (D499), and since §NA31 the three §NA4 said needed rows of their own
    or a package's have them, so none is skipped for want of one.

    `Log`'s native rows write JavaScript's line (D517), so a case's
    `stderr-js` is held here as on JavaScript.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-c"
        self.description = "the geng fork built for native by geng make: Core -> C by a Geng backend -> clang (UBSan) -> run"
        self.features = self.features - {
            "extern-js",
            "node",
            "web-streams",
            "crypto",
            "crypto-unreleased",
            "filehandle-metadata",
            # `deep-stack`: D489's 1 GiB stack holds D331's floor for a
            # recursion without a tail call, ten million deep, which node's
            # does not (`accept/recursion-ten-million`).
            # `signal-masks`: D895's two threads and what each blocks, which
            # Java's runtime has not (`accept/os-signal-masks`).
        } | {"os", "deep-stack", "posix", "signal-masks"}

    def manifest(
        self,
        packages: dict[str, Path] | None = None,
        dependencies: dict[str, str] | None = None,
        application: dict[str, str] | None = None,
    ) -> tuple[str, str]:
        return super().manifest(
            packages, dependencies, {"target": "native", **(application or {})}
        )

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_MONO_STRICT"] = "1"
        e["GENG_CC"] = str(devbox_bin() / "clang")
        # a package's C++ (Dgmk70, `accept/c-row-cxx`), by the C compiler's
        # own C++ driver; GENG_CFLAGS reach it too
        e["GENG_CXX"] = str(devbox_bin() / "clang++")
        e.update(pkg_config_env())
        e["GENG_CFLAGS"] = " ".join(
            [*C_UBSAN, "-Wall", "-Wextra", "-Werror", "-Wno-unused-command-line-argument"]
            # a run's own defines, such as `os`'s RHEL8 fallbacks
            # (`-DGENG_OS_NO_PIDFD_OPEN -DGENG_OS_NO_ADDFCHDIR`, m3-os.md §OS36)
            + os.environ.get("GENG_RUN_CFLAGS", "").split()
        )
        e.update(c_env())
        return e

    def run_cmd(self, output: str) -> list[str]:
        # Capped, as every built program's run is on this machine. What a
        # caller appends is the program's arguments, through the shell's "$@".
        # glibc's malloc arenas capped too: on 32 cores it makes up to 256,
        # each reserving 64 MB of address space and more while it is made, and
        # accept/c-post's C helper mallocs on 100 threads at once, which ran
        # into the 4 GB cap on about half its runs (open-items, D1000's
        # gates). Eight is glibc's own default for 1 core; nothing a Geng
        # program does reads the count.
        return ["sh", "-c", f'ulimit -v 4000000; MALLOC_ARENA_MAX=8 exec ./{output} "$@"', "sh"]

    GATE = "-- NOT AVAILABLE ON THIS TARGET"

    def unbuilt(self, built: "Compile") -> str | None:
        text = built.proc.stdout + built.proc.stderr
        if self.GATE not in text:
            return None
        # Each export the program reaches and may not is a line four in, and the
        # path to it is eight in, under it.
        body = text.split(self.GATE, 1)[1].split("An extern serves", 1)[0]
        rows = [line.strip() for line in body.splitlines() if re.match(r"    \S", line)]
        return "no c row: " + "; ".join(rows)


class GengJvm(GengC):
    """The JVM, through `internal/jvm-backend` (`docs/m6-jvm.md` §JV15).

    A case is an application for `jdk` with `target = "jvm"`, and `geng make`
    writes its JAR (§JV21). A case that reaches an extern with no `java` row is
    refused for what its `main` reaches (Dnene263), and one that needs the `os` package at its runtime; both
    are skipped, naming what is missing, so the list shortens as rows are
    written. `harness/jvm.py`, the `jvm` gate, runs this target's accept
    cases, and hands their JARs to D8.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-jvm"
        self.description = "the geng fork, Core written as class files by a Geng backend -> a JAR -> Java 21"
        # `os` stays: a case whose program imports it is refused, and one that
        # only runs as an application of the machine's is not.
        self.features = self.features - {"signal-masks"} | {"extern-java"}

    def manifest(
        self,
        packages: dict[str, Path] | None = None,
        dependencies: dict[str, str] | None = None,
        application: dict[str, str] | None = None,
    ) -> tuple[str, str]:
        return super().manifest(packages, dependencies, {**(application or {}), "target": "jvm"})

    def available(self) -> str | None:
        return super().available() or (None if (java_home() / "bin/javac").exists() else "no JDK in the devbox profile (`devbox.json` pins 21), and JAVA21 names none")

    def env(self) -> dict[str, str]:
        return {**super().env(), "JAVA_HOME": str(java_home())}

    def compile_steps(self, root_module: str, output: str | None) -> list["Step"]:
        steps = [Step("compile", self.compile_cmd(root_module, output))]
        # `jvm.py` hands every JAR of a run to D8 at its end.
        kept = os.environ.get("GENG_JVM_JARS")
        if output and kept:
            steps.append(Step("keep", ["sh", "-c", 'cp "$1" "$(mktemp -p "$2" XXXXXXXX.jar)"', "sh", output, kept]))
        return steps

    def measured_env(self) -> dict[str, str]:
        # Java's heap grows to what it may before it is collected, a quarter
        # of the machine's memory unasked, so what a case keeps shows only
        # under a limit: past this one it ends out of memory.
        return {"JDK_JAVA_OPTIONS": "-Xmx64m"}

    def run_cmd(self, output: str) -> list[str]:
        # HotSpot takes 4 GB of its own to unwind the 1 GiB stack that
        # `accept/os-stack-crash` runs out of.
        cap = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=6G", "-p", "MemorySwapMax=0"]
        return [*cap, str(java_home() / "bin/java"), "-jar", output]

    def unbuilt(self, built: "Compile") -> str | None:
        gate = super().unbuilt(built)
        if gate is not None:
            return gate.replace("no c row", "no java row", 1)
        text = " ".join((built.proc.stdout + built.proc.stderr).split())
        found = re.search(r"INCOMPATIBLE RUNTIME.*?(\S+) works on the (\w+) runtime, and this project is for jdk", text)
        return f"{found[1]} is for {found[2]}" if found else None


class GengCGc(GengC):
    """`geng-c` with the nursery and the heap collected every few hundred
    allocations (D521, D561).

    `docs/m3-native.md` §NA36, `docs/m3-memory.md` §MM12. The runtime built
    with `-DGENG_GC_STRESS=1000` collects the nursery before every 250th
    allocation and the whole heap after every fourth of those, so an object
    that only a pointer the collectors do not recognise holds is moved or freed
    and its memory handed to a later allocation, and the output shows it. The
    nursery's free chunks are filled with a pointer into it that is to no
    object, and every pointer a minor collection follows is checked to be to
    an object's start, so a pointer field a program leaves unset, or a header
    naming a word that is not a pointer, is a crash. Every allocation would be
    stricter and does not finish: `accept/gc-deep-views` took 0.1 s at
    10,000, 1.0 s at 1,000, 9.3 s at 100 and more than the timeout at 1. With
    interior pointers off, that is a pointer in the heap more than 4 KB into
    its object, which a `String` or `Bytes` view is unless it holds its block
    (`accept/gc-deep-views`). A stack or a register keeps any object it
    points into, so the question is only what the heap holds.

    A header word (D559, `docs/m3-memory.md` §MM11) is what a minor collection
    copies an object by, so one that leaves a pointer out leaves what it points
    at behind in the nursery, to be overwritten. The same build allocates
    Boehm's objects by their headers too: Boehm's typed allocation, with the
    header's map as its descriptor, so Boehm scans only the words the header
    says are pointers (`accept/gc-wide-layouts` for the structs too wide for
    the map).
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-c-gc"
        self.description = "geng-c with the nursery collected every 250 allocations, the heap every 1,000 (-DGENG_GC_STRESS=1000)"

    # A case whose live heap grows to megabytes, which collecting every
    # thousand allocations makes quadratic: it does not finish in the timeout.
    SLOW = {
        "accept/json-deep": "a 100,000-level document is live throughout, and collecting it every thousand allocations does not finish",
        "accept/json-deep-order": "json-deep's 100,000-level values, two live at once; collecting them every thousand allocations takes four minutes",
        "accept/gc-leftover-words": "102,400 rows are live throughout, and collecting them every thousand allocations does not finish; this build's Boehm objects are typed, so no leftover word is read as a pointer in it anyway",
        "accept/unicode-normalize-conformance": "normalizes 20,171 rows and 1,094,910 codepoints four ways each, with std/unicode's tables live throughout; collecting every thousand allocations it passed in 678 s (m4-unicode.md UN16), and accept/unicode-case-fold holds the same module here",
    }

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_CFLAGS"] += " -DGENG_GC_STRESS=1000"
        return e

    # accept/string-promoted runs 195 s on gmktec7 beside the other gates, and
    # beelink1 is slower (m4-self-host.md §SH99).
    patience = 3

    def skipped(self, case: "Case") -> str | None:
        return self.SLOW.get(f"{case.kind}/{case.name}")


class GengCGcc(GengC):
    """`geng-c` compiled by gcc (review-2026-11-21 N7).

    gcc is the Windows compiler (§WN15) and was never given the accept corpus:
    `native` compiles twelve programs with it, and nothing else does. It
    evaluates a call's arguments right to left where clang goes left to
    right, so a program whose generated C depends on the order (N2) answers
    differently here, a differential for free. UBSan as `geng-c` has it; the
    machine's gcc, since the devbox carries none.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-c-gcc"
        self.description = "geng-c compiled by gcc, which evaluates arguments right to left (UBSan)"

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_CC"] = shutil.which("gcc") or "gcc"
        e["GENG_CXX"] = shutil.which("g++") or "g++"
        # gcc's C says "no return statement" of a function whose body is a
        # loop that never ends (`Basics.never`), where clang says nothing;
        # `geng-c` holds the backend's returns to clang's -Werror
        e["GENG_CFLAGS"] += " -Wno-return-type"
        return e

    def available(self) -> str | None:
        return super().available() or (None if shutil.which("gcc") else "no gcc on PATH")


class GengCParts(GengC):
    """`geng-c` with the program's C compiled in three parts
    (`m4-self-host.md` §SH88, Dnene240), every function in one of them alone.

    `GENG_C_PARTS=3:0`: a case is small, and with the 2,500 characters a
    build asks for when it says no size, hardly a function of it would be
    called from another part. What this holds is that nothing the C or the
    runtime's headers define is one for the program only because the program
    was one file, as `geng_prim.h`'s count of a `Dict`'s owners was.
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-c-parts"
        self.description = "geng-c with its C compiled in three parts and linked (GENG_C_PARTS=3:0)"

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_C_PARTS"] = "3:0"
        return e


# The JavaScript passes (`Core.Pass.defaultNames`), and the ones a
# `geng-hs-without-<pass>` target takes out alone: all but `specialize`, and
# but `mutual` and `tailcall`, whose constant stack for a tail call is a
# guarantee and not an optimization (D331): without them eleven deep cases
# overflow the stack, as they should.
JS_PASSES = ["specialize", "foldspec", "transient", "arraypop", "inlinematch", "float", "floatin", "mutual", "case", "tailcall", "inplace"]
ABLATED = ["foldspec", "transient", "arraypop", "inlinematch", "float", "floatin", "case", "inplace"]


class GengWithout(GengJs):
    """`geng-hs` with one of its passes taken out (review-2026-11-21 §8.7).

    No pass but `specialize` has unit tests, and nothing tests two together:
    `geng-hs` runs them all and `geng-hs-nopasses` none, so a pass that is
    only right because another ran before or after it passes both. Each of
    these runs every case with the default list less one pass, so a program
    answers the same with any one of them gone.
    """

    def __init__(self, gone: str) -> None:
        super().__init__()
        self.gone = gone
        self.name = f"geng-hs-without-{gone}"
        self.description = f"geng-hs without its {gone} pass -> node"

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_CORE_PASSES"] = ",".join(p for p in JS_PASSES if p != self.gone)
        return e


WINDOWS_TOOLS = REPO / ".harness-work" / "windows-toolchain"


class GengCWindows(GengC):
    """`geng-c` built for Windows and run under Wine (`docs/m4-windows.md`
    §WN15, D1080). A case is built with the command a person cross-building
    would run, and run as Wine runs a Windows program:

        geng make Main --output=app.exe --platform=windows
        wine ./app.exe

    The compiler is the toolchain `scripts/windows-toolchain.sh` builds,
    `pkgsCross.ucrt64`'s clang (D1073), and the link takes its
    `-L<mcfgthreads>/lib` through `GENG_LDFLAGS` (D1083). UBSan's runtime is
    not in that toolchain (§WN8), so the C is compiled with UBSan in trap mode:
    undefined behaviour is an illegal instruction, which ends the run with
    status 29 and no message. That holds the Windows runtime to D490's gate;
    the message is Linux's to give.

    Wine runs in a prefix of its own, under this target's work directory, with
    its debugger off (`winedbg.exe=d`, §WN13), so a crash prints Wine's one
    line and the status is the low byte of the Windows status.

    The features are `geng-c`'s, with `windows` for `posix`: a case whose
    spec is the platform's, `Os.Path`'s syntax or what an argument can hold,
    says which (D1087). `os`'s rows for Windows are written a module at a time
    (§WN11 step 4), and a case reaching one not written yet is skipped,
    naming it (`unbuilt`).
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-c-windows"
        self.description = "geng-c built for Windows by geng make --platform=windows: mingw clang (UBSan trapping) -> run under Wine"
        # A case whose spec is the platform's says which (D1087): `Os.Path`
        # reads Windows' syntax here, and arguments, variables and names are
        # UTF-16 rather than bytes.
        self.features = self.features - {"posix"} | {"windows"}

    def available(self) -> str | None:
        base = super().available()
        if base:
            return base
        for tool in ("clang/bin/x86_64-w64-mingw32-clang", "wine/bin/wine", "mcf/lib", "zlib-dev/lib/pkgconfig", "pkg-config/bin/x86_64-w64-mingw32-pkg-config"):
            if not (WINDOWS_TOOLS / tool).exists():
                return f"no {WINDOWS_TOOLS / tool} (run scripts/windows-toolchain.sh)"
        return None

    def prefix(self) -> Path:
        return WORK / self.name / "prefix"

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_CC"] = "x86_64-w64-mingw32-clang"
        # a package's C++ (Dgmk70) by mingw's own g++: nixpkgs' cross
        # clang++ has its libstdc++'s headers and links neither that nor the
        # mcfgthread it was built against
        e["GENG_CXX"] = "x86_64-w64-mingw32-g++"
        e["GENG_CFLAGS"] = " ".join(
            [
                "-O1",
                "-g",
                "-fsanitize=undefined,float-cast-overflow",
                "-fsanitize-trap=all",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-Wno-unused-command-line-argument",
            ]
        )
        e["GENG_LDFLAGS"] = f"-L{(WINDOWS_TOOLS / 'mcf').resolve()}/lib"
        e["PATH"] = f"{WINDOWS_TOOLS / 'clang' / 'bin'}:{WINDOWS_TOOLS / 'gcc' / 'bin'}:{WINDOWS_TOOLS / 'wine' / 'bin'}:{e['PATH']}"
        # `pkg-config` is nixpkgs' wrapper for the Windows target, answering
        # from the Windows libraries alone: the devbox profile's wrapper and
        # its `.pc` files are Linux's (D890, `accept/native-pkg-config`).
        e["GENG_PKG_CONFIG"] = str(WINDOWS_TOOLS / "pkg-config" / "bin" / "x86_64-w64-mingw32-pkg-config")
        # The wrapper reads its target's variable inside a nix build and the
        # plain one outside it, so both are set.
        windows_pc = str(WINDOWS_TOOLS / "zlib-dev" / "lib" / "pkgconfig")
        e["PKG_CONFIG_PATH_x86_64_w64_mingw32"] = windows_pc
        e["PKG_CONFIG_PATH"] = windows_pc
        e["WINEPREFIX"] = str(self.prefix())
        e["WINEDEBUG"] = "-all"
        e["WINEDLLOVERRIDES"] = "winedbg.exe=d"
        # A console program needs no display, and with one Wine's debugger
        # and its first-run dialogs would try to open windows.
        e.pop("DISPLAY", None)
        e.pop("WAYLAND_DISPLAY", None)
        # `Time.getZoneName` names the zone from `TZ` on Windows and answers
        # the offset without it (§WN14), so a `TZ` in the harness's shell
        # would change what `accept/core-time` records.
        e.pop("TZ", None)
        return e

    # A case whose answer a Windows clock's resolution decides by chance.
    COARSE = {
        "accept/process-work": "Process.work moves in 10 ms steps under Wine (15.6 ms on Windows), and the case's loop takes well under one (the whole run is 10 ms), so whether it adds to the count is whether the loop straddles a step: 20 runs of 20 said no (m4-windows.md §WN15)",
    }

    def skipped(self, case: "Case") -> str | None:
        return self.COARSE.get(f"{case.kind}/{case.name}")

    def unbuilt(self, built: "Compile") -> str | None:
        """`os`'s rows for Windows are written a module at a time (§WN11
        step 4), and a program reaching one not written yet fails to link,
        naming it. That is a measured skip, as `geng-beam`'s is: a case is
        skipped while every symbol its link misses is an `os` row, and
        nothing here changes when a row is written. A link missing anything
        else is a failure."""
        base = super().unbuilt(built)
        if base is not None:
            return base
        text = built.proc.stdout + built.proc.stderr
        missing = set(re.findall(r"undefined reference to `([A-Za-z0-9_]+)'", text))
        if not missing or not all(m.startswith("geng_os_") for m in missing):
            return None
        names = sorted(missing)
        detail = ", ".join(names[:3]) + ("…" if len(names) > 3 else "")
        return f"no Windows row yet for {len(names)} of os's: {detail}"

    def prepare(self) -> None:
        # The prefix is made once, before the workers run in it at the same
        # time: two first runs would each start making it.
        self.prefix().parent.mkdir(parents=True, exist_ok=True)
        # A Wine left running in the prefix by a run that was killed holds
        # console servers that never end, and `wineboot` waits on it.
        self.finish()
        subprocess.run(["wineboot", "--init"], env=self.env(), capture_output=True, timeout=600, check=True)

    def finish(self) -> None:
        # Each child a program spawns with pipes has a hidden console
        # (CREATE_NO_WINDOW, m3-os.md §OS42), which under Wine is a headless
        # conhost.exe that may outlive it (§WN28); the prefix's Wine is ended.
        subprocess.run(["wineserver", "-k"], env=self.env(), capture_output=True, timeout=120)

    def compile_cmd(self, root_module: str, output: str | None) -> list[str]:
        if output is None:
            return super().compile_cmd(root_module, output) + ["--platform=windows"]
        return super().compile_cmd(root_module, f"{output}.exe") + ["--platform=windows"]

    def run_cmd(self, output: str) -> list[str]:
        # Capped as `geng-c`'s runs are: the cap is on Wine's processes,
        # which is what holds the program here. Its outputs go through files,
        # given back once it has ended: a headless conhost.exe Wine starts
        # for a child's hidden console inherits them and may outlive the
        # program, and on a pipe it would keep the harness waiting for their
        # end (m4-windows.md §WN28). The files are outside the workspace, so
        # a case that lists its directory sees nothing new.
        return [
            "sh",
            "-c",
            'ulimit -v 4000000; d=$(mktemp -d) || exit 125; '
            f'wine ./{output}.exe "$@" >"$d/out" 2>"$d/err"; c=$?; '
            'cat "$d/out"; cat "$d/err" >&2; rm -rf "$d"; exit $c',
            "sh",
        ]


TARGETS: dict[str, Target] = {
    t.name: t
    for t in [
        StockGren(),
        GengJs(),
        GengNoPasses(),
        GengSpecialize(),
        GengMono(),
        GengArrayTransient(),
        GengWire(),
        GengSimulate(),
        GengNode20(),
        GengBodies(),
        GengStaged(),
        GengBeam(),
        GengC(),
        GengJvm(),
        GengCGc(),
        GengCGcc(),
        GengCParts(),
        GengCWindows(),
        *[GengWithout(p) for p in ABLATED],
    ]
}


# --------------------------------------------------------------------------
# cases


@dataclass
class Case:
    kind: str  # "accept" | "reject"
    name: str
    path: Path
    meta: dict

    @property
    def id(self) -> str:
        return f"{self.kind}/{self.name}"

    @property
    def root_module(self) -> str:
        return self.meta.get("root-module", "Case" if self.kind == "accept" else "Main")

    @property
    def requires(self) -> list[str]:
        return list(self.meta.get("requires", []))

    @property
    def shape(self) -> str:
        """`pure` — a `results` value — `task`, an effect that writes lines,
        `init`, a `task` that needs a permission first, or `main`, a case whose
        subject is `main` itself and which declares its own."""
        return self.meta.get("shape", "pure")

    def args(self) -> list[str]:
        """The arguments the built program is run with (`case.json`'s
        `args`), beside the variables its `env` adds. A byte that is not UTF-8
        is written as a lone surrogate, `\\udcff` for `FF`, which Python's
        file-system encoding turns back into the byte, as `interop/platform`
        writes one on the BEAM."""
        return [str(a) for a in self.meta.get("args", [])]

    def stdin(self) -> bytes | None:
        """What the built program reads on its standard input (`case.json`'s
        `stdin`), with a byte that is not UTF-8 written as a lone surrogate as
        in `args`; without one it inherits the harness's."""
        given = self.meta.get("stdin")
        return None if given is None else given.encode("utf-8", "surrogateescape")

    def stdout_text(self, run: subprocess.CompletedProcess) -> str:
        """The program's standard output as the case compares it. With
        `case.json`'s `"stdout": "bytes"`, every byte above `7F` is written
        `\\xb0`, so that `expected.txt` holds the exact bytes of a program
        that writes another encoding, EUC-KR in `accept/os-euc-kr` (`m3-os.md`
        D546), where some pairs would read as UTF-8 by chance; otherwise each
        run that is not UTF-8 is U+FFFD."""
        if self.meta.get("stdout") == "bytes":
            return run.stdout_bytes.decode("ascii", "backslashreplace")
        return run.stdout

    def limited(self, cmd: list[str]) -> list[str]:
        """The command, under `case.json`'s `open-files`: the most descriptors
        the program may hold at once, as `ulimit -n` sets it, so that a leak
        shows in a thousand opens rather than in this machine's million
        (`accept/os-no-file-leak`, `m3-os.md` §OS19)."""
        limit = self.meta.get("open-files")
        if limit is None:
            return cmd
        return ["sh", "-c", f'ulimit -n {int(limit)}; exec "$@"', "sh", *cmd]

    def measured(self, cmd: list[str], peak: Path) -> list[str]:
        """The command, under `harness/peak-resident.py` when `case.json`
        bounds its peak memory (`peak-resident-mb`), which writes the most any
        process of the run was resident in to `peak`, so that a leak the
        output cannot show fails the case: `accept/source-abandoned-readers`,
        whose readers a runtime that keeps them holds a few KB each of
        (`m3-memory.md` §MM13, D566), and `accept/source-closed-freed`, whose
        closed sources the BEAM kept until D567 (§MM16)."""
        if self.meta.get("peak-resident-mb") is None:
            return cmd
        peak.unlink(missing_ok=True)
        return [sys.executable, str(REPO / "harness" / "peak-resident.py"), str(peak), *cmd]

    @property
    def packages(self) -> dict[str, str]:
        """Packages the case holds beside its source, by name: a directory
        relative to the case, added to the case's project as a path source."""
        return dict(self.meta.get("packages", {}))

    @property
    def dependencies(self) -> dict[str, str]:
        """Entries the case adds to its project's own dependencies, verbatim:
        what the case is about is the manifest, not a package beside it."""
        return dict(self.meta.get("dependencies", {}))

    @property
    def application(self) -> dict[str, str]:
        """Keys the case sets in its project's `[application]` table, such as
        the `target` it is built for (`m1b-manifest.md` §MF9)."""
        return dict(self.meta.get("application", {}))

    @property
    def entry_module(self) -> str:
        """The module an accept case is compiled from."""
        return self.root_module if self.shape == "main" else "Harness.Runner"

    def expected(self) -> str:
        return (self.path / "expected.txt").read_text()

    def divergence(self, target: str) -> str | None:
        """The recorded output of targets known not to match the spec.

        A divergence file is a *record*, not a specification: it says what a
        compiler does today and which milestone is supposed to end it. Expected
        outputs are authored from the specification and never captured from a
        run (D68) — this is the one place a run's output is written down, and it
        is never the answer the corpus is asking for.

        Its `# targets:` header names the targets it excuses, one file for all
        of them. A target that is not named is not excused: a new backend has to
        be added by hand, which is the point.
        """
        f = self.path / "divergence.txt"
        if not f.exists():
            return None
        text = f.read_text()
        listed = divergence_headers(text).get("targets", "")
        if target not in [t.strip() for t in listed.split(",")]:
            return None
        return text


def load_cases(kinds: list[str]) -> list[Case]:
    cases: list[Case] = []
    for kind in kinds:
        root = CORPUS / kind
        if not root.is_dir():
            continue
        for d in sorted(p for p in root.iterdir() if p.is_dir()):
            meta_file = d / "case.json"
            meta = json.loads(meta_file.read_text()) if meta_file.exists() else {}
            cases.append(Case(kind=kind, name=d.name, path=d, meta=meta))
    return cases


# --------------------------------------------------------------------------
# running


PASS = "pass"
FAIL = "FAIL"
SKIP = "skip"
DIVERGES = "diverges"
STALE = "STALE"


@dataclass
class Result:
    case: Case
    target: str
    status: str
    detail: str = ""
    diff: str = ""

    @property
    def ok(self) -> bool:
        return self.status in (PASS, SKIP, DIVERGES)


def strip_ansi(text: str) -> str:
    return ANSI.sub("", text)


def diff_text(want: str, got: str, want_label: str, got_label: str) -> str:
    import difflib

    lines = difflib.unified_diff(
        want.splitlines(keepends=True),
        got.splitlines(keepends=True),
        fromfile=want_label,
        tofile=got_label,
        n=2,
    )
    return "".join(lines)


def render_cr(text: str) -> str:
    """Apply carriage-return overwrite, the way a terminal would.

    The compiler draws its progress on one line (`Compiling ...\rDetected
    problems in 1 module.`), so the bytes on stdout are not what a reader sees.
    """
    return "\n".join(line.rsplit("\r", 1)[-1] for line in text.split("\n"))


def normalize(text: str) -> str:
    """Trailing whitespace is not part of any expectation."""
    return "\n".join(
        line.rstrip() for line in render_cr(strip_ansi(text)).rstrip().splitlines()
    )


@dataclass
class Compile:
    """What a build did, and which of its processes said so.

    `stage` is `None` for a target whose build is one process, so a message
    about it names no stage; for `geng-hs-staged` it is the step that ended the
    build, which is what tells a front-end refusal from one the backend reached
    over Core files.
    """

    proc: subprocess.CompletedProcess
    stage: str | None

    @property
    def where(self) -> str:
        return f" at the {self.stage} stage" if self.stage else ""


class Workspace:
    """A reusable project shell, so package extraction happens once per worker.

    `root` is the directory the workers' shells live under, and it defaults to
    this gate's own, `.harness-work/<target>`. Another gate that drives the
    corpus has to pass one of its own: `harness/README.md`'s rule for running
    the gates together is that every gate has a work directory to itself, and
    two gates sharing `w0` copy one case's sources over another's mid-compile
    (`harness/beam.py`, 2026-09-20).
    """

    def __init__(self, target: Target, index: int, root: Path | None = None) -> None:
        self.target = target
        self.dir = (root if root is not None else WORK / target.name) / f"w{index}"
        self.dir.mkdir(parents=True, exist_ok=True)
        target.write_manifest(self.dir)
        self.warm()

    def warm(self) -> None:
        """Compile once, so no case run ever sees the download chatter.

        Packages are fetched into the workspace on its first build, and that
        output lands on stdout in the middle of what a reject case is comparing.
        """
        src = self.dir / "src"
        src.mkdir(exist_ok=True)
        (src / f"Warm.{self.target.extension}").write_text(
            "module Warm exposing (x)\n\n\nx : Int\nx =\n    0\n"
        )
        try:
            self.sh(self.target.compile_cmd("Warm", None), 600)
        except subprocess.TimeoutExpired:
            pass

    def stage(self, case: Case) -> None:
        src = self.dir / "src"
        if src.exists():
            shutil.rmtree(src)
        shutil.copytree(case.path / "src", src)
        if case.kind == "reject":
            # The build directory remembers the last case's local modules, and
            # a report that suggests module names offers them too: a reject
            # case starts from none, as it would in a project of its own.
            shutil.rmtree(self.dir / ".geng", ignore_errors=True)
        if self.target.extension != "geng":
            for path in list(src.rglob("*.geng")):
                path.rename(path.with_suffix("." + self.target.extension))
        app = self.dir / "app"
        if app.exists():
            app.unlink()
        if case.kind == "accept" and case.shape != "main":
            (src / "Harness").mkdir(parents=True, exist_ok=True)
            (src / "Harness" / f"Runner.{self.target.extension}").write_text(self.target.runner(case))

    def compile(
        self, root_module: str, output: str | None, timeout: int, build_env: dict[str, str] | None = None
    ) -> "Compile":
        """The target's build, which is one process or several.

        The first step that fails ends it and is what the case is judged on:
        a refusal is a refusal whichever stage reaches it, and a stage that
        fails has no successor to hand a program to. A build of one step
        reports no stage, so every target but `geng-hs-staged` reads as before.
        `build_env` is a case's `build-env`, the variables its build reads
        (a `[native]` table's `${NAME}`, Dgmk74).
        """
        steps = self.target.compile_steps(root_module, output)
        named = len(steps) > 1
        for step in steps:
            proc = self.sh(step.cmd, timeout, {**step.env, **(build_env or {})})
            if proc.returncode != 0:
                break
        return Compile(proc, step.name if named else None)

    def sh(
        self,
        cmd: list[str],
        timeout: int,
        extra_env: dict[str, str] | None = None,
        stdin: bytes | None = None,
    ) -> subprocess.CompletedProcess:
        # Bytes, not text: Python's universal-newline translation would turn
        # the progress line's carriage return into a newline, and `render_cr`
        # needs to see the CR to know the line was overwritten.
        env = self.target.env()
        env.update(extra_env or {})
        proc = subprocess.run(
            cmd,
            cwd=self.dir,
            env=env,
            capture_output=True,
            timeout=timeout,
            input=stdin,
        )
        return decoded(proc)


def decoded(proc: subprocess.CompletedProcess) -> subprocess.CompletedProcess:
    """A finished process with its output as text, U+FFFD for what is not
    UTF-8, and its standard output's bytes kept as `stdout_bytes` for a case
    that compares them (`Case.stdout_text`)."""
    done = subprocess.CompletedProcess(
        proc.args,
        proc.returncode,
        proc.stdout.decode("utf-8", "replace"),
        proc.stderr.decode("utf-8", "replace"),
    )
    done.stdout_bytes = proc.stdout
    return done


class PackagesWorkspace(Workspace):
    """A workspace of one case's own, for a case with packages beside its source.

    A case whose subject is what a *dependency* may do needs a dependency, and
    the shared workspaces' manifest is the same for every case. So such a
    case gets a project of its own with its packages added as path sources. The packages' own dependencies are the shell's — `core` and
    `node` are the target's — and compiled dependencies are cached per machine
    (D101), so the cost is the case's own packages. `accept/*` and `reject/*`
    both may have one; `reject/capability-in-a-dependency` is the first (D258).
    A case whose subject is the project's own manifest gets one too, with the
    entries its `dependencies` names (`reject/core-in-dependencies`, K7), or
    the `[application]` keys its `application` sets
    (`reject/application-target-mismatch`, §MF9).
    """

    def __init__(self, target: Target, case: "Case") -> None:
        self.case = case
        self.target = target
        self.dir = WORK / target.name / f"packages-{case.name}"
        self.dir.mkdir(parents=True, exist_ok=True)
        target.write_manifest(
            self.dir,
            {name: (case.path / path).resolve() for name, path in case.packages.items()},
            case.dependencies,
            case.application,
        )
        self.warm()

    def sh(
        self,
        cmd: list[str],
        timeout: int,
        extra_env: dict[str, str] | None = None,
        stdin: bytes | None = None,
    ) -> subprocess.CompletedProcess:
        env = self.target.env()
        env.update(extra_env or {})
        proc = subprocess.run(cmd, cwd=self.dir, env=env, capture_output=True, timeout=timeout, input=stdin)
        return decoded(proc)


def dump_prim_js(root: Path) -> Path | str:
    """The JavaScript the JS backend emits for each numeric primitive, as
    `GENG_DUMP_PRIM_JS` writes it from a build of `accept/prim-coverage` in a
    workspace under `root` (review-2026-11-21 §8.4, `m2-beam.md` §BM34): the
    file `harness/beam-prim-diff/gen.js` reads, or why there is none. The
    beam and native gates both hold their primitives to it, each from a
    build in its own work directory.
    """
    target = TARGETS["geng-hs"]
    cases = [c for c in load_cases(["accept"]) if c.name == "prim-coverage"]
    if not cases:
        return "there is no accept/prim-coverage to build"
    ws = Workspace(target, 0, root)
    ws.stage(cases[0])
    dumped = ws.dir / "prim-js.tsv"
    dumped.unlink(missing_ok=True)
    built = ws.sh(target.compile_cmd(cases[0].entry_module, "app"), 900, {"GENG_DUMP_PRIM_JS": str(dumped)})
    if built.returncode != 0 or not dumped.exists():
        return "accept/prim-coverage did not build, or wrote no GENG_DUMP_PRIM_JS:\n" + built.stdout + built.stderr
    return dumped


def run_case(ws: Workspace, case: Case, timeout: int) -> Result:
    target = ws.target
    missing = [f for f in case.requires if f not in target.features]
    if missing:
        return Result(case, target.name, SKIP, f"requires {', '.join(missing)}")
    if OPTIMIZE and case.meta.get("debug"):
        # `--optimize` refuses a program that calls `Debug`, on every target:
        # stock always has, and the fork asks after `Debug.todo` too since D346.
        # A case whose subject needs a crash says so, rather than failing here.
        return Result(case, target.name, SKIP, "calls Debug, which --optimize refuses")

    if case.packages or case.dependencies or case.application:
        ws = PackagesWorkspace(target, case)

    ws.stage(case)

    if case.kind == "reject":
        return run_reject(ws, case, timeout)
    return run_accept(ws, case, timeout)


def drop_compiled_count(text: str) -> str:
    return re.sub(r"^Success! Compiled \d+ modules?\.$", "Success!", text, flags=re.M)


def run_reject(ws: Workspace, case: Case, timeout: int) -> Result:
    # One process, on every target. `GengStaged` explains why a reject case is
    # not staged: most refusals come before a program exists, so there would be
    # no stage directory for a second process to read, and a build that failed
    # for that reason is indistinguishable here from one that refused the case.
    # A case that pins a syntax error's constructor (`syntax-error`) has the
    # binary write it, on a target its wording is recorded for, and it is
    # compared after the text (`docs/m4-self-host.md` §SH38, Dnene204). One
    # that pins canonicalize's errors (`canonicalize-errors`, a module's name
    # to its errors' tree as shown) has the binary write them the same way
    # (§SH40).
    build_env = dict(case.meta.get("build-env") or {})
    dump = ws.dir / "syntax-dump"
    pins_syntax = "syntax-error" in case.meta and recorded(case, ws.target)
    if pins_syntax:
        dump.unlink(missing_ok=True)
        build_env["GENG_DUMP_SYNTAX"] = str(dump)
    can_dump = ws.dir / "canonical-dump"
    pins_names = "canonicalize-errors" in case.meta and recorded(case, ws.target)
    if pins_names:
        shutil.rmtree(can_dump, ignore_errors=True)
        build_env["GENG_DUMP_CANONICAL"] = str(can_dump)
    try:
        proc = ws.sh(ws.target.compile_cmd(case.root_module, None), timeout, build_env or None)
    except subprocess.TimeoutExpired:
        return Result(case, ws.target.name, FAIL, "compiler timed out")

    if proc.returncode == 0:
        return Result(
            case,
            ws.target.name,
            FAIL,
            "compiled, but the case must be rejected",
        )
    crash = crashed(proc)
    if crash is not None:
        return Result(case, ws.target.name, FAIL, crash, normalize(proc.stderr + "\n" + proc.stdout) + "\n")

    # The rejection is the specification; the wording is not. `expected.txt` is
    # checked only against the compiler it was recorded for, because Geng's
    # `Reporting/` will not phrase these the way stock Gren does.
    if not recorded(case, ws.target):
        return Result(case, ws.target.name, PASS, "rejected (wording unchecked)")

    # A compiler report is split across both streams — the rendered error on
    # stderr, the "Detected problems in N modules." tally on stdout, after it.
    # A refusal at generation comes after a compile that succeeded, and the
    # compiler says so: "Success! Compiled 1 module." the first time and
    # "Success!" once the workspace has the module cached. How many modules a
    # workspace happened to have cached is not part of the refusal, so the
    # count is left out of both sides (`reject/extern-no-implementation`).
    got = drop_compiled_count(normalize(proc.stderr + "\n" + proc.stdout))
    # The workspace named the case's sources for the target (D324), so a path in
    # a report says the target's extension. That name is the harness's, and a
    # recording shared with stock holds the corpus's: `src/Main.geng`.
    if ws.target.extension != "geng":
        got = re.sub(r"(src/[\w/]+)\." + ws.target.extension + r"\b", r"\1.geng", got)
    # A refused manifest is reported under a heading that names the file by its
    # absolute path, wrapped at the terminal's width, and the path is the
    # workspace's. The recording names the file (`reject/runtime-node-for-beam`).
    got = re.sub(r"-- FAILED TO READ OUTLINE - .*?(?=\n\n)", "-- FAILED TO READ OUTLINE - geng.toml", got, count=1, flags=re.S)
    want = drop_compiled_count(normalize(case.expected()))
    if got != want:
        return Result(
            case,
            ws.target.name,
            FAIL,
            "error text does not match the recording",
            diff_text(want + "\n", got + "\n", "expected.txt", ws.target.name),
        )
    if pins_syntax:
        written = dump.read_text().splitlines() if dump.exists() else []
        shown = [line.split("\t", 1)[1] for line in written if "\t" in line]
        if shown != [case.meta["syntax-error"]]:
            return Result(
                case,
                ws.target.name,
                FAIL,
                "the parser's error is not the constructor the case pins",
                diff_text(case.meta["syntax-error"] + "\n", "\n".join(shown) + "\n", "case.json", ws.target.name),
            )
    if pins_names:
        got_names = canonicalize_errors(can_dump)
        if got_names != case.meta["canonicalize-errors"]:
            return Result(
                case,
                ws.target.name,
                FAIL,
                "canonicalize's errors are not the ones the case pins",
                diff_text(
                    json.dumps(case.meta["canonicalize-errors"], indent=2, sort_keys=True) + "\n",
                    json.dumps(got_names, indent=2, sort_keys=True) + "\n",
                    "case.json",
                    ws.target.name,
                ),
            )
    return Result(case, ws.target.name, PASS)


def canonicalize_errors(dump: Path) -> dict[str, str]:
    """What `GENG_DUMP_CANONICAL` wrote for each module canonicalize refused:
    its name, to the errors' tree as a derived `show` in Haskell writes it (§SH40)."""
    return {f.name[: -len(".can-errors.txt")]: f.read_text().rstrip("\n") for f in sorted(dump.rglob("*.can-errors.txt"))}


def recorded(case: Case, target: "Target") -> bool:
    """Whether `expected.txt` records this target's wording."""
    recorded_for = case.meta.get("error-recorded-for", [])
    if isinstance(recorded_for, str):
        recorded_for = [recorded_for]
    return target.name in recorded_for


def runs_on(case: Case, target: "Target") -> bool:
    """A case whose subject is its wording alone (`runs-where-recorded`) runs
    only on the targets that record it. A syntax error is the front's, and the
    front is the same on every `geng-*` target, so running it on the others
    would refuse it 22 more times and check nothing more (§SH38, Dnene204)."""
    return case.meta.get("runs-where-recorded") is not True or recorded(case, target)


def crashed(proc: subprocess.CompletedProcess) -> str | None:
    """Why a compile was a crash, not a refusal: the front end ended by a
    signal (a negative status), or its status 128 and a signal's number, which
    it passes on when a signal ended the backend, with the report that says so
    (m4-test-gaps.md §TG3 P7). A reject case passed on any non-zero status, so
    a crash counted as the refusal it asked for, and an accept case's crash read
    as a build that failed."""
    rc = proc.returncode
    if rc < 0:
        return f"the compiler crashed: signal {-rc}"
    if "THE COMPILER BACKEND CRASHED" in proc.stderr or 128 < rc < 128 + 32:
        return f"the compiler crashed: status {rc}, signal {rc - 128}" if rc > 128 else "the compiler crashed"
    return None


def run_accept(ws: Workspace, case: Case, timeout: int) -> Result:
    skipped = ws.target.skipped(case)
    if skipped is not None:
        return Result(case, ws.target.name, SKIP, skipped)
    try:
        built = ws.compile(case.entry_module, "app", timeout, case.meta.get("build-env"))
    except subprocess.TimeoutExpired:
        return Result(case, ws.target.name, FAIL, "compiler timed out")

    proc = built.proc
    if proc.returncode != 0:
        unbuilt = ws.target.unbuilt(built)
        if unbuilt is not None:
            return Result(case, ws.target.name, SKIP, unbuilt)
        return Result(
            case,
            ws.target.name,
            FAIL,
            (crashed(proc) or "did not compile") + built.where,
            normalize(proc.stderr + "\n" + proc.stdout) + "\n",
        )

    miscompiled = ws.target.miscompiled(built, case)
    if miscompiled is not None:
        return Result(case, ws.target.name, FAIL, miscompiled, normalize(proc.stderr + "\n" + proc.stdout) + "\n")

    # A warning in the build, the backend's or the C compiler's, is a defect
    # in what Geng emits (harness/warning_policy.py, m4-test-gaps.md §TG6.4).
    # `erlc`'s, `Warning: `, are `geng-beam`'s `miscompiled`, which a case
    # may record.
    warned = warning_policy.in_build(proc.stdout + proc.stderr)
    if isinstance(ws.target, GengBeam):
        warned = [w for w in warned if "Warning: " not in w]
    if warned:
        return Result(case, ws.target.name, FAIL, f"the build warns: {warned[0]}", normalize(proc.stderr + "\n" + proc.stdout) + "\n")

    unrun = ws.target.unrun()
    if unrun is not None:
        return Result(case, ws.target.name, SKIP, unrun)

    recorded = case.divergence(ws.target.name)
    # A record may say this target **hangs**, which is a divergence nothing
    # else in this file can see: there is no output to compare and no status to
    # check, because the program is still running. `main-stalled-exit-status`
    # on `geng-beam` is the first (D372, `m1b-bracket.md` §E18.7's third row).
    # The wait is `HANG_SECONDS` and not the case's timeout, because a hang
    # costs whatever it is allowed on every run of the corpus.
    hangs = recorded is not None and divergence_headers(recorded).get("hangs") == "yes"
    try:
        run = ws.sh(
            case.measured(case.limited(ws.target.run_cmd("app") + case.args()), ws.dir / "peak-resident"),
            HANG_SECONDS if hangs else timeout,
            {
                **(ws.target.measured_env() if "peak-resident-mb" in case.meta else {}),
                **(case.meta.get("env") or {}),
            },
            case.stdin(),
        )
    except subprocess.TimeoutExpired:
        if hangs:
            return Result(case, ws.target.name, DIVERGES, divergence_reason(recorded))
        return Result(case, ws.target.name, FAIL, "program timed out")

    if hangs:
        # The record has been fixed and is now a lie, which is the same
        # loudness a stale output divergence gets below.
        return Result(
            case,
            ws.target.name,
            FAIL,
            f"finished, and divergence.txt says {ws.target.name} hangs",
            normalize(run.stdout) + "\n",
        )

    unanswered = ws.target.unanswered(run)
    if unanswered is not None:
        return Result(case, ws.target.name, SKIP, unanswered)

    # A warning Node.js gives the program is a defect in what the program
    # does to its runtime, unless the case's `stderr` or `stderr-js` says it
    # is what the program writes (harness/warning_policy.py, §TG6.4).
    expected_stderr = set(case.meta.get("stderr") or []) | set(case.meta.get("stderr-js") or [])
    node_warned = [w for w in warning_policy.in_run(normalize(run.stderr)) if w not in expected_stderr]
    if node_warned:
        return Result(case, ws.target.name, FAIL, f"Node.js warns: {node_warned[0]}", normalize(run.stderr) + "\n")

    got = normalize(case.stdout_text(run))
    want = normalize(case.expected())

    # A case may bound the run's peak memory (`peak-resident-mb`, D566). A
    # target whose platform keeps what the case frees records its own bound in
    # `divergence.txt`, and is held to that one, so that it still cannot grow
    # unnoticed: the BEAM never collects a process parked forever.
    bound = case.meta.get("peak-resident-mb")
    if bound is not None and run.returncode == 0:
        peak_mb = int((ws.dir / "peak-resident").read_text()) // 1024
        own = divergence_headers(recorded).get("peak-resident-mb") if recorded is not None else None
        if own is None and peak_mb > int(bound):
            return Result(
                case,
                ws.target.name,
                FAIL,
                f"peak resident memory {peak_mb} MB, the case says at most {bound} MB",
            )
        if own is not None:
            if peak_mb <= int(bound):
                return Result(
                    case,
                    ws.target.name,
                    STALE,
                    f"peak resident memory {peak_mb} MB is within the case's {bound} MB — drop {ws.target.name} from divergence.txt",
                )
            if peak_mb > int(own):
                return Result(
                    case,
                    ws.target.name,
                    FAIL,
                    f"peak resident memory {peak_mb} MB, divergence.txt says at most {own} MB",
                )
            if got == want:
                return Result(case, ws.target.name, DIVERGES, divergence_reason(recorded))

    # A case whose specified outcome is a crash says so in `case.json`, with
    # the crash message's first line, where a divergence records one it
    # excuses. `accept/ffi-arity-mismatch` is the first: F1 puts a `js`
    # extern's arity check at load, so the answer is the message.
    want_crash = case.meta.get("stderr-first-line")
    if want_crash is not None and recorded is None:
        got_crash = normalize(run.stderr).splitlines()
        got_crash = got_crash[0] if got_crash else ""
        want_exit = int(case.meta.get("exit", 0))
        if run.returncode != want_exit:
            return Result(
                case,
                ws.target.name,
                FAIL,
                f"exited {run.returncode}, the case says {want_exit}",
                normalize(run.stderr) + "\n",
            )
        if got != want:
            return Result(
                case,
                ws.target.name,
                FAIL,
                "output does not match the spec",
                diff_text(want + "\n", got + "\n", "expected.txt", "actual"),
            )
        if got_crash != want_crash:
            return Result(
                case,
                ws.target.name,
                FAIL,
                "crash message does not match the spec",
                diff_text(want_crash + "\n", got_crash + "\n", "case.json", "actual"),
            )
        return Result(case, ws.target.name, PASS)

    # D441 · a case may say what a JavaScript target writes on standard error,
    # each line's leading time taken off, since `Log`'s lines are the program's
    # diagnostics and not its output. The BEAM's lines are `logger`'s, and
    # `corpus/interop/log` holds those. A native program's are JavaScript's
    # (D517), and `geng-c` is held to them here too.
    want_stderr = case.meta.get("stderr-js")
    if want_stderr is not None and isinstance(ws.target, GrenJsTarget) and not isinstance(ws.target, GengBeam) and run.returncode == 0 and got == want:
        got_stderr = [
            re.sub(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z ", "", line)
            for line in normalize(run.stderr).splitlines()
        ]
        if got_stderr != list(want_stderr):
            return Result(
                case,
                ws.target.name,
                FAIL,
                "standard error does not match the case's stderr-js",
                diff_text("\n".join(want_stderr) + "\n", "\n".join(got_stderr) + "\n", "case.json", "actual"),
            )

    # D640 · a case may say what every target writes on standard error, line
    # for line. `Debug.log`'s lines are `inspect`'s text and a tag, the same on
    # each backend, where `Log`'s are not (`stderr-js` above).
    want_every_stderr = case.meta.get("stderr")
    if want_every_stderr is not None and run.returncode == 0 and got == want:
        got_stderr = normalize(run.stderr).splitlines()
        if got_stderr != list(want_every_stderr):
            # A target whose output is the spec's but whose lines are not may be
            # recorded by a `# stderr:` header, its lines joined by ` | `
            # (`accept/let-generalized-log`, m3-closeout.md §CL3.1).
            if recorded is not None and "stderr" in divergence_headers(recorded):
                if got_stderr == divergence_headers(recorded)["stderr"].split(" | "):
                    return Result(case, ws.target.name, DIVERGES, divergence_reason(recorded))
            return Result(
                case,
                ws.target.name,
                FAIL,
                "standard error does not match the case's stderr",
                diff_text("\n".join(want_every_stderr) + "\n", "\n".join(got_stderr) + "\n", "case.json", "actual"),
            )

    # A case with no crash may still give `exit`: the status a program that
    # completes ends with, as `accept/os-exit-status` sets one (§NA27).
    want_status = int(case.meta.get("exit", 0)) if want_crash is None else 0
    # A case whose spec is a crash is matched only by that crash: a recorded
    # target that exits 0 with the same output has not caught up with the spec
    # (`accept/httpclient-crash-in-continuation` on stock, §SW39).
    if want_crash is not None:
        got_crash = normalize(run.stderr).splitlines()
        matches_spec = (
            run.returncode == int(case.meta.get("exit", 0))
            and got == want
            and (got_crash[0] if got_crash else "") == want_crash
        )
    else:
        matches_spec = run.returncode == want_status and got == want
    if matches_spec:
        if recorded is not None:
            # The divergence has been fixed and its record is now a lie. Fail
            # loudly: a stale divergence file quietly excuses the next one.
            return Result(
                case,
                ws.target.name,
                STALE,
                f"matches the spec — drop {ws.target.name} from divergence.txt",
            )
        return Result(case, ws.target.name, PASS)

    if recorded is None:
        if run.returncode != want_status:
            return Result(
                case,
                ws.target.name,
                FAIL,
                f"program exited {run.returncode}" + (f", the case says {want_status}" if want_status else ""),
                normalize(run.stderr) + "\n",
            )
        return Result(
            case,
            ws.target.name,
            FAIL,
            "output does not match the spec",
            diff_text(want + "\n", got + "\n", "expected.txt", "actual"),
        )

    return match_divergence(case, ws.target.name, recorded, run, got)


def match_divergence(
    case: Case,
    target: str,
    recorded: str,
    run: subprocess.CompletedProcess,
    got: str,
) -> Result:
    """Hold a target to its recorded, explained departure from the spec.

    Neither matching the spec nor matching the record is a failure: something
    moved that nobody has looked at.
    """
    headers = divergence_headers(recorded)
    label = "divergence.txt"
    want_exit = divergence_exit(headers.get("exit", "0"), target)

    if run.returncode != want_exit:
        return Result(
            case,
            target,
            FAIL,
            f"exited {run.returncode}, the record says {want_exit}",
            normalize(run.stderr) + "\n",
        )

    # A crash's stack trace carries absolute paths, so only its first line —
    # the message — is recorded.
    #
    # `--optimize` can change it: `Mode.Prod` drops the message a `Debug.todo`
    # or a `_Debug_crash` would have carried and throws a link to a hints page
    # instead. That is the same message from the same crash, so it is a second
    # recorded line rather than a second divergence file, and every target does
    # it — it is a property of the mode, not of a compiler.
    want_first = headers.get("stderr-first-line")
    if OPTIMIZE and "stderr-first-line-optimize" in headers:
        want_first = headers["stderr-first-line-optimize"]
    if want_first is not None:
        got_first = normalize(run.stderr).splitlines()
        got_first = got_first[0] if got_first else ""
        if got_first != want_first:
            return Result(
                case,
                target,
                FAIL,
                "crash message does not match the record",
                diff_text(want_first + "\n", got_first + "\n", label, "actual"),
            )

    want_div = normalize(strip_comments(recorded))
    if got == want_div:
        return Result(case, target, DIVERGES, divergence_reason(recorded))

    return Result(
        case,
        target,
        FAIL,
        "matches neither the spec nor the recorded divergence",
        diff_text(want_div + "\n", got + "\n", label, "actual"),
    )


# How long a program a record says **hangs** is given to prove it. The claim is
# that it does not finish, and the harness cannot wait for ever to agree; what
# it must not be is the case timeout, which every run would then spend.
HANG_SECONDS = 15


def divergence_exit(value: str, target: str) -> int:
    """A record's `exit`: one status, or `target=status` pairs.

    The pairs are for a record whose targets crash the same way and end with
    different statuses. `accept/json-deep` is the first: stock exits 0 from a
    crash (compiler#385) and the fork exits 1 since D257.
    """
    if "=" not in value:
        return int(value)
    for pair in value.split(","):
        name, _, status = pair.partition("=")
        if name.strip() == target:
            return int(status)
    return 0


def divergence_headers(text: str) -> dict[str, str]:
    headers: dict[str, str] = {}
    for line in text.splitlines():
        if not line.startswith("#"):
            break
        if ":" in line:
            key, _, value = line[1:].partition(":")
            headers[key.strip()] = value.strip()
    return headers


def strip_comments(text: str) -> str:
    return "\n".join(l for l in text.splitlines() if not l.startswith("#"))


def divergence_reason(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("# resolved-by:"):
            return "known, " + line.split(":", 1)[1].strip()
    return "known"


# --------------------------------------------------------------------------
# cli


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-t", "--target", action="append", help="target(s) to run")
    ap.add_argument("-f", "--filter", action="append", help="substring of the case name; given more than once, any of them")
    ap.add_argument("-x", "--exclude", action="append", help="leave out cases whose name has this substring; given more than once, any of them")
    ap.add_argument("-k", "--kind", action="append", choices=["accept", "reject"])
    ap.add_argument("-j", "--jobs", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("-v", "--verbose", action="store_true", help="show every diff")
    ap.add_argument(
        "--optimize",
        action="store_true",
        help="compile accept cases with --optimize",
    )
    ap.add_argument("--list-targets", action="store_true")
    ap.add_argument("--list", action="store_true", help="list cases and exit")
    args = ap.parse_args()
    # The release gate's copy of the warning policy is this one (§TG6.4).
    differs = warning_policy.session_differs()
    if differs is not None:
        sys.exit(differs)
    # The expression-shapes cases are written by a script, so a hand edit, or
    # a change to the script not run again, is a failure here (m4-test-gaps.md
    # §TG6.8).
    shapes = subprocess.run([sys.executable, str(REPO / "scripts" / "expression-shapes.py"), "--check"])
    if shapes.returncode != 0:
        return 1

    global OPTIMIZE, WORK
    OPTIMIZE = args.optimize
    if OPTIMIZE:
        # The `optimize` gate runs beside `run`, so it builds in its own
        # directories (m3-closeout.md §CL11).
        WORK = WORK / "optimize"
    if os.environ.get("GENG_JVM_METHOD_LIMIT"):
        # `jvm.py` runs the corpus as it is and cut (§JV30) at once.
        WORK = WORK / "cut"

    if args.list_targets:
        for t in TARGETS.values():
            why = t.available()
            state = "ready" if why is None else f"unavailable: {why}"
            print(f"{t.name:12} {state}\n{'':12} {t.description}")
        return 0

    kinds = args.kind or ["accept", "reject"]
    cases = load_cases(kinds)
    if args.filter:
        cases = [c for c in cases if any(f in c.id for f in args.filter)]
    if args.exclude:
        cases = [c for c in cases if not any(x in c.id for x in args.exclude)]

    if args.list:
        for c in cases:
            req = f"  requires: {', '.join(c.requires)}" if c.requires else ""
            print(f"{c.id}{req}")
        return 0

    if not cases:
        print("no cases matched", file=sys.stderr)
        return 1

    names = args.target or list(TARGETS)
    targets = []
    for n in names:
        if n not in TARGETS:
            print(f"unknown target {n!r}", file=sys.stderr)
            return 2
        t = TARGETS[n]
        why = t.available()
        if why:
            if args.target:
                print(f"target {n!r} is unavailable: {why}", file=sys.stderr)
                return 2
            print(f"skipping target {n!r}: {why}")
            continue
        targets.append(t)

    if not targets:
        print("no target is runnable", file=sys.stderr)
        return 2

    results: list[Result] = []
    for target in targets:
        mine = [c for c in cases if runs_on(c, target)]
        if not mine:
            continue
        print(f"\n=== {target.name} — {target.description}")
        target.prepare()
        workers = max(1, min(args.jobs, len(mine)))
        pool = [Workspace(target, i) for i in range(workers)]
        free: list[Workspace] = list(pool)

        def work(case: Case) -> Result:
            ws = free.pop()
            try:
                return run_case(ws, case, args.timeout * ws.target.patience)
            finally:
                free.append(ws)

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for r in ex.map(work, mine):
                results.append(r)
                mark = {
                    PASS: "  ok  ",
                    FAIL: " FAIL ",
                    SKIP: " skip ",
                    DIVERGES: " div  ",
                    STALE: "STALE ",
                }[r.status]
                detail = f"  ({r.detail})" if r.detail else ""
                print(f"[{mark}] {r.case.id}{detail}")
                if r.diff and (args.verbose or r.status in (FAIL, STALE)):
                    print(indent(r.diff))
        target.finish()

    print()
    bad = [r for r in results if not r.ok]
    counts: dict[str, int] = {}
    for r in results:
        counts[r.status] = counts.get(r.status, 0) + 1
    summary = ", ".join(f"{v} {k}" for k, v in sorted(counts.items()))
    print(f"{len(results)} case-runs: {summary}")
    return 1 if bad else 0


def indent(text: str) -> str:
    return "".join("        " + l for l in text.splitlines(keepends=True))


if __name__ == "__main__":
    sys.exit(main())
