#!/usr/bin/env python3
"""Pin the Core the frontend emits, so that a traversal order cannot move quietly.

`docs/core.md` C6 asks that every traversal which can affect Core output be an
ordered one, and C10's gate is that two frontends produce **byte-identical**
Core. Neither is checkable by reading: the orders that matter are spread across
canonicalization, the type checker's naming and the lowering, and most of them
are inherited from a container rather than written down. So this pins the bytes.

    ./harness/core-golden.py                 # check every golden
    ./harness/core-golden.py --update        # rewrite them
    ./harness/core-golden.py -f record       # only matching items
    ./harness/core-golden.py -f new --update # record one new case, and its slice of the deps manifests
    ./harness/core-golden.py --geng-bin PATH # a different backend build
    ./harness/core-golden.py -j 8            # eight workers (default: half the CPUs)

What it holds, under `harness/core-golden/`:

    accept/<case>/<Module>.core   one file per module of each corpus accept case
    probe/<name>/src/*.geng       programs written only to pin a Core shape,
                                  built with GENG_UNCHECKED_REFINEMENTS so that
                                  one may hold a refinement nothing proves (D825)
    probe/<name>/<Module>.core    their Core
    link/<case>.txt               what linking that case's program reaches, and
                                  what it refers to that Core cannot supply yet,
                                  twice: before the passes and as emitted (D380)
    deps.sha256                   a digest per dependency module's Core, over
                                  every module any case's build includes
    passed/<case>/<Module>.core   an accept case's own modules after Core.Pass
    passed/deps.sha256            the dependency modules after Core.Pass, per case
    mono/<case>/<Module>.core     the same after native's passes, monomorphization
                                  among them (D491)
    mono/deps.sha256              their dependency modules, per case
    js/deps.sha256                a digest per module, the case's own too, after
                                  the passes a JavaScript build runs

The corpus cases come along because they are the programs the project already
believes in; the probes exist because the interesting orders — a record's
fields, a module's definitions, a `let` run's bindings — need input that
distinguishes one order from another, and no corpus case does.
`docs/m1a-determinism.md` says what each probe is evidence for, and
`docs/core.md` C14 is the order two of them pin.

**`passed/` is the Core a backend reads** (X19). Everything else here is
pre-pass Core, which is what C11 says two frontends must agree on. But C11 also
moves the passes to a Geng program at M2, and that program has to produce what
`Core.Pass` does byte for byte, so its output is pinned too, from the same
compile that writes the link. Only accept cases have it: a probe has no `main`,
so nothing runs the passes over it.

**`mono/` is what native's passes make** (`docs/m3-native.md` §NA19). There
is no native backend yet, and `Core.Pass.Mono` is not among any other target's
passes, so a third compile of each accept case names `run.py`'s
`NATIVE_PASSES` with `GENG_MONO_STRICT=1`, and pins what comes out as
`passed/` is pinned. A copy is named by the shapes it was made for
(`map$kPP`), so the untyped dump shows which copies a program asked for; a
case that says `"core-types"` shows their types too. The copies of `core`'s
definitions live in `core`'s modules, so `mono/deps.sha256` is per case, as
`passed/deps.sha256` is.

**`js/` is what JavaScript's passes make** (`docs/m4-self-host.md` §SH91).
Its list has `inlinematch`, which no other does, and only the comparison with
the Haskell's passes saw what that wrote. It is digests alone, since the
modules would be another 127 MB. A build with `GENG_DUMP_PASSED=DIR` writes
the text of what a digest stands for.

**A case can ask for its types.** The dump leaves every node's type out, and
JavaScript and the BEAM erase them, so a type Core records wrongly is seen by
nothing until a pass lays a value out by it. A case whose `case.json` says
`"core-types": true` has its own modules dumped with them (`GENG_DUMP_TYPES`
names the module), `accept/record-nothing-fields` first (D494).

**It is every pass's output, the BEAM's list.** Since D487 a `js` build leaves
`inline` out (`docs/pre-m3-js.md` §JS12), so the Core the two backends read
differs by that pass. These builds are `geng-hs`'s, which is `js`,
and they name `GENG_CORE_PASSES` in full (`run.py`'s `ALL_PASSES`) so that
`passed/` still pins what the inliner makes. What `js` reads is that pipeline
less one pass, and the corpus running green on `geng-hs` is what holds it.
`beam.py`'s link check builds its stage the same way, since it compares
against `link/`.

The post-pass dependency modules are not one set, as the pre-pass ones are:
specialization writes each copy into the module that declared the generic
binding, so `core.Array` after the passes depends on what the program asked
of it. `passed/deps.sha256` gives each module the digest most cases share,
marked `*`, and a line of its own for each other digest naming the cases that
produce it.

The dependency modules (`gren-lang/core`, `node`, `url` — 46 of them, and far
more real code than the cases) are held as digests rather than as files: 2MB of
checked-in Core would be reviewed by nobody, while a digest still fails the day
the lowering changes. Regenerate with `--update` and read the diff of
`deps.sha256` as "the lowering changed for these modules".

**These are recordings, not specifications.** `DESIGN.md` D68 says a corpus
expectation is authored from the specification and never captured from a run;
this file is the second exception to that, alongside a reject case's error text,
and for the same reason: Core's printed form is not specified anywhere, so
inventing it by hand would test nothing. What the goldens are for is change
control — a diff here means the frontend now emits different Core, and the
commit had better say why.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import difflib
import hashlib
import importlib.util
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GOLDEN = HERE / "core-golden"
# `--work` replaces it, so that `fmt.py`'s run of this gate over formatted sources
# has workspaces of its own and the two gates can run at the same time.
WORK = REPO / ".harness-work" / "core-golden"

# An application has no package identifier of its own, so the compiler dumps its
# modules under `Pkg.application`, `app`. Everything else in the dump is a
# dependency: `core.Basics`, `github_dcom-geng_hlanguage-node.FileSystem`.
OWN = "app."


def load_harness():
    """The harness owns the project shell, so the package pins stay in one place."""
    spec = importlib.util.spec_from_file_location("harness_run", HERE / "run.py")
    module = importlib.util.module_from_spec(spec)
    # Registered before it is executed: `run.py` uses `@dataclass`, which looks
    # its own module up in `sys.modules` while the class body is being processed.
    sys.dont_write_bytecode = True
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class Item:
    """One program whose Core is pinned: a corpus accept case, or a probe."""

    def __init__(
        self, kind: str, name: str, src: Path, root: str, shape: str = "pure", meta: dict | None = None
    ) -> None:
        self.meta = meta or {}
        self.kind = kind
        self.name = name
        self.src = src
        self.root = root
        self.shape = shape

    @property
    def id(self) -> str:
        return f"{self.kind}/{self.name}"

    @property
    def golden_dir(self) -> Path:
        return GOLDEN / self.kind / self.name


def collect(harness, corpus: Path = None, probe_src: Path = None) -> list[Item]:
    """The items, with their sources taken from wherever they are told to be.

    The goldens stay under `GOLDEN` whatever `corpus`/`probe_src` say: what a
    caller wants to vary is the *input*, so that the same recorded Core can be
    demanded of a transformed copy of the same programs. `harness/fmt.py` is the
    caller that does — it formats a mirror of both trees and asks for the same
    bytes back (`docs/m1a-fmt.md` §F6).
    """
    corpus = corpus or REPO / "corpus"
    probe_src = probe_src or GOLDEN / "probe"
    items: list[Item] = []
    for case in sorted((corpus / "accept").iterdir()):
        if not (case / "case.json").is_file():
            continue
        meta = json.loads((case / "case.json").read_text())
        supported = harness.TARGETS["geng-hs"].features
        if any(f not in supported for f in meta.get("requires", [])):
            # A case naming a feature the fork does not have does not compile,
            # which is the point of `requires` (`harness/README.md`) and is not
            # something a golden can hold. `run.py` reports it as a skip; here
            # it is simply not an item. A feature the fork *does* have is no
            # reason to skip: the goldens are the fork's Core, and `core` being
            # the fork's is what put a `requires` on a case that compiles (D104).
            continue
        items.append(
            Item(
                "accept",
                case.name,
                case / "src",
                meta.get("root-module", "Case"),
                meta.get("shape", "pure"),
                meta,
            )
        )
    probes = GOLDEN / "probe"
    if probes.is_dir():
        for probe in sorted(probes.iterdir()):
            src = probe_src / probe.name / "src"
            if not src.is_dir():
                continue
            modules = sorted(src.glob("*.geng"))
            if len(modules) != 1:
                raise SystemExit(
                    f"probe {probe.name}: expected exactly one module in src/, "
                    f"found {len(modules)}"
                )
            items.append(Item("probe", probe.name, src, modules[0].stem))
    return items


class Runner:
    """One warm project shell, and a fresh dump directory per compile."""

    def __init__(self, harness, geng_bin: str | None, work: Path, index: int, home: Path) -> None:
        self.harness = harness
        self.target = harness.TARGETS["geng-hs"]
        self.env = dict(self.target.env())
        self.env["GENG_CORE_PASSES"] = harness.ALL_PASSES
        self.home = home
        self.env["GENG_HOME"] = str(harness.geng_home(home))
        if geng_bin:
            self.env["GENG_BIN"] = geng_bin
            self.env["GENG_FRONT"] = "binary"
            # and `run.py`'s targets start node's build, which can start it
            os.environ["GENG_FRONT"] = "binary"
        self.dir = work / f"w{index}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.target.write_manifest(self.dir)
        self.compile_source("Warm", "module Warm exposing (x)\n\n\nx : Int\nx =\n    0\n", None)

    def compile_source(self, root: str, text: str, dump: Path | None) -> None:
        self.typed = None
        src = self.dir / "src"
        if src.exists():
            shutil.rmtree(src)
        src.mkdir(parents=True)
        (src / f"{root}.geng").write_text(text)
        self.run(root, dump)

    def compile_item(self, item: Item, dump: Path) -> None:
        self.stage(item)
        # A probe may carry refinements nothing proves, which the checker
        # refuses (D833); its Core is what step 3 is pinned by, so it is
        # built unchecked (`m4-refine.md` §RF18, D825).
        extra = {"GENG_UNCHECKED_REFINEMENTS": "1"} if item.kind == "probe" else None
        self.run(item.root, dump, extra=extra)

    def compile_program(
        self,
        item: Item,
        dump: Path,
        program: Path,
        link: Path,
        prims: Path | None = None,
        passed: Path | None = None,
    ) -> None:
        """Compile all the way to JavaScript, so that `Generate` actually runs.

        `Generate` is where a program's Core is assembled, and it runs only when
        there is code to generate — which needs a `main`, which a corpus case
        does not have. So this stages the harness's runner around the case, the
        way `run.py` does, and asks for an output file.
        """
        self.stage(item)
        root = self.stage_runner(item)
        self.run(root, dump, program, output="app", link=link, prims=prims, passed=passed)

    def compile_mono(self, item: Item, passed: Path) -> None:
        """The same program through native's passes (`run.py`'s `NATIVE_PASSES`),
        for `mono/`: what `Core.Pass.Mono` makes of it, with `GENG_MONO_STRICT`
        on, so that a program the pass leaves a type variable in fails here as
        it fails `geng-hs-mono` (`docs/m3-native.md` §NA19)."""
        self.stage(item)
        root = self.stage_runner(item)
        extra = {"GENG_CORE_PASSES": self.harness.NATIVE_PASSES, "GENG_MONO_STRICT": "1"}
        self.run(root, None, output="app", passed=passed, extra=extra)

    def compile_js(self, item: Item, passed: Path) -> None:
        """The same program through JavaScript's passes, for `js/`."""
        self.stage(item)
        extra = {"GENG_CORE_PASSES": ",".join(self.harness.JS_PASSES)}
        self.run(self.stage_runner(item), None, output="app", passed=passed, extra=extra)

    def stage_runner(self, item: Item) -> str:
        """The module to build: the harness's runner around the case, or the
        case itself when it is about `main` and declares its own
        (`m1b-source.md` §SO12)."""
        if item.shape == "main":
            return item.root
        runner = self.dir / "src" / "Harness"
        runner.mkdir(parents=True, exist_ok=True)
        (runner / "Runner.geng").write_text(self.harness.runner_source(item.shape, item.meta))
        return "Harness.Runner"

    def stage(self, item: Item) -> None:
        # A case whose point is its types says so, and its own modules are
        # dumped with every node's type; nothing else is, since a typed dump is
        # a wall and a dependency's is digested once for every case.
        self.typed = item.root if item.meta.get("core-types") else None
        src = self.dir / "src"
        if src.exists():
            shutil.rmtree(src)
        shutil.copytree(item.src, src)

    def cold(self) -> None:
        """Throw both artifact caches away before a compile that dumps Core.

        `GENG_DUMP_IR` writes a module as `Core.Lower.Module` produces it, and
        a module that came out of a cache was never lowered — so a warm build
        dumps a *subset*, and this gate would compare it against everything the
        backend was handed and call the difference a failure. It did, the day the
        cache started working (D96--D99), and it did again the day the
        dependencies' artifacts moved out of the project (D101).

        Two caches, because there are two: `.geng/` holds what this project
        compiled, and `$GENG_HOME/<key>/artifacts/` holds the dependencies',
        which is why `Runner` sets a `GENG_HOME` of the harness's own rather
        than deleting anything of the user's.

        Compiling cold is what this gate was always doing, since until then the
        cache was written and never read. What it deliberately does *not* check
        is that a cached module equals the lowered one; that is
        `harness/cache.py`, which is the gate written for it.
        """
        for cache in [self.dir / ".geng", *self.home.glob("*-geng.*/artifacts")]:
            if cache.exists():
                shutil.rmtree(cache)

    def run(
        self,
        root: str,
        dump: Path | None,
        program: Path | None = None,
        output: str | None = None,
        link: Path | None = None,
        prims: Path | None = None,
        passed: Path | None = None,
        extra: dict[str, str] | None = None,
    ) -> None:
        env = dict(self.env)
        env.update(extra or {})
        # every pass's Core held to Core.Lint (review-2026-11-21 §8.5): a
        # violation stops the build, naming the pass
        env["GENG_CORE_LINT"] = "1"
        if self.typed:
            env["GENG_DUMP_TYPES"] = self.typed
        if passed is not None:
            env["GENG_DUMP_PASSED"] = str(passed)
        if prims is not None:
            env["GENG_DUMP_PRIMS"] = str(prims)
        if dump is not None:
            self.cold()
            env["GENG_DUMP_IR"] = str(dump)
        if program is not None:
            env["GENG_DUMP_PROGRAM_IR"] = str(program)
        if link is not None:
            env["GENG_DUMP_LINK"] = str(link)
        proc = subprocess.run(
            self.target.compile_cmd(root, output),
            cwd=self.dir,
            env=env,
            capture_output=True,
            timeout=600,
        )
        if proc.returncode != 0:
            out = (proc.stderr + proc.stdout).decode("utf-8", "replace")
            raise RuntimeError(f"{root} did not compile:\n{self.harness.normalize(out)}")


def split(dump: Path) -> tuple[dict[str, bytes], dict[str, bytes]]:
    """The item's own modules, and its dependencies', keyed by module name."""
    own: dict[str, bytes] = {}
    deps: dict[str, bytes] = {}
    for path in sorted(dump.iterdir()):
        if path.suffix != ".core":
            continue
        if path.name.startswith(OWN):
            own[path.name[len(OWN) : -len(".core")]] = path.read_bytes()
        else:
            deps[path.name[: -len(".core")]] = path.read_bytes()
    return own, deps


def diff(want: bytes, got: bytes, want_label: str, got_label: str) -> str:
    return "".join(
        difflib.unified_diff(
            want.decode("utf-8", "replace").splitlines(keepends=True),
            got.decode("utf-8", "replace").splitlines(keepends=True),
            fromfile=want_label,
            tofile=got_label,
            n=2,
        )
    )


# The per-module dump ends with a note about what the frontend could not lower
# (a module's ports or its effect manager, `docs/m1a-lowering.md` §L8). That note
# is a fact about the module, not part of its Core, and `Core.Module` does not
# carry it — so the program dump, which is written from Core alone, does not have
# it. Everything before it has to agree exactly.
UNLOWERED = b"\n-- not lowered: "


def without_trailer(data: bytes) -> bytes:
    return data.split(UNLOWERED, 1)[0]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_modules(golden_dir: Path, modules: dict[str, bytes], update: bool) -> list[str]:
    """One item's modules against a directory of goldens, or written into it."""
    golden_dir.mkdir(parents=True, exist_ok=True)
    stale = {p.name for p in golden_dir.glob("*.core")}
    bad: list[str] = []
    for module, data in sorted(modules.items()):
        golden = golden_dir / f"{module}.core"
        stale.discard(golden.name)
        if update:
            golden.write_bytes(data)
        elif not golden.is_file():
            bad.append(f"{module}: no golden (run --update)")
        elif golden.read_bytes() != data:
            bad.append(f"{module}:\n" + diff(golden.read_bytes(), data, str(golden), "emitted"))
    if update:
        for name in sorted(stale):
            (golden_dir / name).unlink()
    elif stale:
        bad.append(f"goldens with no module: {', '.join(sorted(stale))}")
    return bad


PASSED_DEPS = GOLDEN / "passed" / "deps.sha256"
MONO_DEPS = GOLDEN / "mono" / "deps.sha256"
JS_DEPS = GOLDEN / "js" / "deps.sha256"
EVERY_OTHER = "*"


def render_passed_deps(by_case: dict[str, dict[str, str]]) -> str:
    """`passed/deps.sha256` from each case's digest per dependency module.

    Per module, the digest the most cases produce is written once and marked
    `*`, every other case; each other digest gets a line naming its cases. A
    tie goes to the smaller digest, so the rendering is a function of the
    mapping alone.
    """
    modules = sorted({m for digests in by_case.values() for m in digests})
    lines = []
    for module in modules:
        cases: dict[str, list[str]] = {}
        for case in sorted(by_case):
            d = by_case[case].get(module)
            if d is not None:
                cases.setdefault(d, []).append(case)
        common = min(cases, key=lambda d: (-len(cases[d]), d))
        lines.append(f"{common}  {module}  {EVERY_OTHER}\n")
        for d in sorted(cases):
            if d != common:
                lines.append(f"{d}  {module}  {' '.join(cases[d])}\n")
    return "".join(lines)


def parse_passed_deps(text: str, universe: list[str]) -> dict[str, dict[str, str]]:
    """`render_passed_deps` backwards, over the cases `universe` names."""
    explicit: dict[str, dict[str, str]] = {}
    common: dict[str, str] = {}
    for line in text.splitlines():
        digest, module, cases = line.split("  ", 2)
        if cases == EVERY_OTHER:
            common[module] = digest
        else:
            for case in cases.split():
                explicit.setdefault(case, {})[module] = digest
    return {
        case: {m: explicit.get(case, {}).get(m, common[m]) for m in common}
        for case in universe
    }


def render_deps(deps: dict[str, bytes]) -> str:
    return "".join(f"{digest(v)}  {k}\n" for k, v in sorted(deps.items()))


def check_program(
    runner: Runner, item: Item, tmp: Path, n: int
) -> tuple[str | None, bytes, dict[str, bytes], dict[str, bytes]]:
    """What the backend was handed has to be what the frontend lowered.

    `Generate` assembles a program's Core from the dependencies' and the
    project's own, so a module missing from that assembly would otherwise be a
    silently smaller program — and the assembly is the plumbing M1a's JS backend
    is going to read. Compiling with both dumps on and comparing them as
    directories is the whole test.

    The same compile writes the link summary, since linking needs a program and
    a program needs this compile. That comes back for its own golden, and so
    does the post-pass Core, split as `split` splits the pre-pass.
    """
    lowered_dir = tmp / f"m{n}"
    handed_dir = tmp / f"p{n}"
    link_file = tmp / f"l{n}.txt"
    undeclared = item.meta.get("prims-unreachable")
    prims_file = tmp / f"q{n}.txt" if undeclared is not None else None
    passed_dir = tmp / f"z{n}"
    runner.compile_program(item, lowered_dir, handed_dir, link_file, prims_file, passed_dir)
    l_own, l_deps = split(lowered_dir)
    h_own, h_deps = split(handed_dir)
    lowered = {**l_own, **l_deps}
    handed = {**h_own, **h_deps}
    missing = sorted(set(lowered) - set(handed))
    extra = sorted(set(handed) - set(lowered))
    differing = sorted(
        name
        for name, data in handed.items()
        if name in lowered and without_trailer(lowered[name]) != data
    )
    parts = [
        f"never reached the backend: {', '.join(missing[:5])}" if missing else "",
        f"reached it without being lowered: {', '.join(extra[:5])}" if extra else "",
        f"changed on the way: {', '.join(differing[:5])}" if differing else "",
        prim_coverage(prims_file, undeclared) if prims_file is not None else "",
    ]
    detail = "; ".join(p for p in parts if p)
    p_own, p_deps = split(passed_dir) if passed_dir.is_dir() else ({}, {})
    if not p_own:
        detail = "; ".join(p for p in [detail, "no post-pass Core was written"] if p)
    return detail or None, link_file.read_bytes(), p_own, p_deps


def prim_coverage(prims_file: Path, undeclared: list[str]) -> str:
    """D337: a case that names `prims-unreachable` must reach every live
    primitive but those, which are the ones no program outside `core` can reach:
    declared nowhere in `core`, or declared where nothing exposed calls them --
    and `debug_log`, which only a program `--optimize` refuses reaches, so
    `accept/debug-log-barrier` reaches it instead (D640).

    `GENG_DUMP_PRIMS` is the backend's own table, read when it links the
    program, so a primitive appended to `Core.Prim` is unreached here until the
    case calls it, and one of the listed ones that `core` starts declaring is
    reached and has to leave the list. Either way the message names it.

    **The table read is the emitted one** (D380). The file holds two, the front
    end's and the one the build emits, and the question this asks is which
    primitives a backend has to implement -- so it is the second. The two
    agreed on every case the day D380 was measured; what would make them differ
    is a pass removing a primitive's last use.
    """
    unreached: list[str] = []
    section = ""
    text = prims_file.read_text()
    marker = "== as emitted\n"
    if marker in text:
        text = text.split(marker, 1)[1]
    for line in text.splitlines():
        if not line.startswith("  "):
            section = line.split(" ")[0]
        elif section == "unreached":
            unreached.append(line.strip())
    missed = sorted(set(unreached) - set(undeclared))
    now_reached = sorted(set(undeclared) - set(unreached))
    parts = []
    if missed:
        parts.append(f"live primitives the program does not reach: {', '.join(missed)}")
    if now_reached:
        parts.append(f"listed as unreachable but reached, so take them off the list: {', '.join(now_reached)}")
    return "; ".join(parts)


@dataclass
class Compiled:
    """One item's compiles, done on some worker: what the ordered pass needs."""

    own: dict[str, bytes]
    deps: dict[str, bytes]
    link: bytes | None
    error: str | None = None
    passed_own: dict[str, bytes] = field(default_factory=dict)
    passed_deps: dict[str, bytes] = field(default_factory=dict)
    mono_own: dict[str, bytes] = field(default_factory=dict)
    mono_deps: dict[str, bytes] = field(default_factory=dict)
    js: dict[str, bytes] = field(default_factory=dict)


@dataclass
class Worker:
    """Two workspaces and the `GENG_HOME` they share, used by one item at a time.

    The pair is the determinism check: every item is compiled in both, and the
    Core has to agree. The home is per worker rather than per gate because
    `Runner.cold` deletes the artifacts in it before a compile that dumps Core,
    and a worker must not delete them from under another worker's compile.
    """

    first: Runner
    second: Runner | None

    @staticmethod
    def make(harness, args, k: int) -> "Worker":
        home = args.work / f"home{k}"
        first = Runner(harness, args.geng_bin, args.work, 2 * k, home)
        second = None
        if not args.no_determinism:
            second = Runner(harness, args.geng_bin, args.work, 2 * k + 1, home)
        return Worker(first, second)

    def compile(self, item: Item, tmp: Path, n: int, args) -> Compiled:
        dump = tmp / f"a{n}"
        try:
            self.first.compile_item(item, dump)
        except RuntimeError as err:
            return Compiled({}, {}, None, f"[ FAIL ] {item.id}\n{indent(str(err))}")
        own, deps = split(dump)

        link: bytes | None = None
        p_own: dict[str, bytes] = {}
        p_deps: dict[str, bytes] = {}
        m_own: dict[str, bytes] = {}
        m_deps: dict[str, bytes] = {}
        js: dict[str, bytes] = {}
        if item.kind == "accept" and not args.no_program:
            detail, link, p_own, p_deps = check_program(self.first, item, tmp, n)
            if detail:
                return Compiled(own, deps, link, f"[ FAIL ] {item.id}  ({detail})")
            mono_dir = tmp / f"y{n}"
            try:
                self.first.compile_mono(item, mono_dir)
            except RuntimeError as err:
                return Compiled(own, deps, link, f"[ FAIL ] {item.id}  (native's passes)\n{indent(str(err))}")
            m_own, m_deps = split(mono_dir) if mono_dir.is_dir() else ({}, {})
            if not m_own:
                return Compiled(own, deps, link, f"[ FAIL ] {item.id}  (no monomorphized Core was written)")
            js_dir = tmp / f"z{n}"
            try:
                self.first.compile_js(item, js_dir)
            except RuntimeError as err:
                return Compiled(own, deps, link, f"[ FAIL ] {item.id}  (JavaScript's passes)\n{indent(str(err))}")
            js_own, js_deps = split(js_dir) if js_dir.is_dir() else ({}, {})
            if not js_own:
                return Compiled(own, deps, link, f"[ FAIL ] {item.id}  (no Core was written after JavaScript's passes)")
            js = {**js_own, **js_deps}

        if self.second is not None:
            twice = tmp / f"b{n}"
            try:
                self.second.compile_item(item, twice)
            except RuntimeError as err:
                return Compiled(
                    own, deps, link,
                    f"[ FAIL ] {item.id}  (the second workspace failed)\n{indent(str(err))}",
                )
            own2, deps2 = split(twice)
            unstable = [
                name
                for name, data in list(own.items()) + list(deps.items())
                if {**own2, **deps2}.get(name) != data
            ]
            if unstable:
                return Compiled(
                    own, deps, link,
                    f"[ FAIL ] {item.id}  (not deterministic: {', '.join(unstable[:5])})",
                )
        return Compiled(own, deps, link, passed_own=p_own, passed_deps=p_deps, mono_own=m_own, mono_deps=m_deps, js=js)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-f", "--filter", help="only items whose id contains this")
    ap.add_argument("--update", action="store_true", help="rewrite the goldens")
    ap.add_argument(
        "--geng-bin",
        help="backend binary to use instead of compiler/geng",
    )
    ap.add_argument(
        "--no-determinism",
        action="store_true",
        help="skip the second compile in a second workspace",
    )
    ap.add_argument(
        "--no-program",
        action="store_true",
        help="skip the compile that checks what reaches the backend",
    )
    ap.add_argument(
        "--corpus",
        type=Path,
        help="take accept-case sources from here instead of corpus/",
    )
    ap.add_argument(
        "--probe-src",
        type=Path,
        help="take probe sources from here instead of harness/core-golden/probe/",
    )
    ap.add_argument(
        "--work",
        type=Path,
        default=WORK,
        help="where the workspaces go (default .harness-work/core-golden)",
    )
    ap.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=max(1, (os.cpu_count() or 2) // 2),
        help="workers, each with its own two workspaces and GENG_HOME",
    )
    args = ap.parse_args()

    if (args.corpus or args.probe_src) and args.update:
        print(
            "--update writes goldens and must read the real sources; "
            "it cannot be combined with --corpus/--probe-src",
            file=sys.stderr,
        )
        return 2

    harness = load_harness()
    why = harness.TARGETS["geng-hs"].available()
    if why and not args.geng_bin:
        print(f"geng-hs is unavailable: {why}", file=sys.stderr)
        return 2

    items = collect(harness, args.corpus, args.probe_src)
    if args.filter:
        items = [i for i in items if args.filter in i.id]
    if not items:
        print("no items selected", file=sys.stderr)
        return 2

    workers = max(1, min(args.jobs, len(items)))
    slots: queue.Queue[Worker] = queue.Queue()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for w in ex.map(
            lambda k: Worker.make(harness, args, k), range(workers)
        ):
            slots.put(w)

    deps_seen: dict[str, bytes] = {}
    deps_owner: dict[str, str] = {}
    passed_seen: dict[str, dict[str, str]] = {}
    mono_seen: dict[str, dict[str, str]] = {}
    js_seen: dict[str, dict[str, str]] = {}
    failures: list[str] = []

    with tempfile.TemporaryDirectory() as tmp:

        def compile_one(n_item: tuple[int, Item]) -> Compiled:
            n, item = n_item
            worker = slots.get()
            try:
                return worker.compile(item, Path(tmp), n, args)
            finally:
                slots.put(worker)

        # The compiles are independent and run on every worker at once. What
        # depends on order -- the dependency Core compared against the first
        # item that had each module, the goldens, the output -- happens below, in item order, as
        # each result is taken in turn.
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for item, done in zip(items, ex.map(compile_one, enumerate(items))):
                if done.error:
                    failures.append(item.id)
                    print(done.error)
                    continue
                own, deps, link = done.own, done.deps, done.link

                # A build includes the standard packages its modules import
                # and no others (releasing.md §RL15, Dnene106), so cases have
                # different dependency modules. What holds is that a module's
                # Core is the same in every case that has it, and
                # `deps.sha256` is every module any case has.
                changed = sorted(k for k in deps if k in deps_seen and deps[k] != deps_seen[k])
                if changed:
                    failures.append(item.id)
                    print(
                        f"[ FAIL ] {item.id}  (dependency Core differs from "
                        f"{deps_owner[changed[0]]}: {', '.join(changed[:5])})"
                    )
                    continue
                for k, v in deps.items():
                    if k not in deps_seen:
                        deps_seen[k] = v
                        deps_owner[k] = item.id

                bad: list[str] = []
                if link is not None:
                    golden = GOLDEN / "link" / f"{item.name}.txt"
                    if args.update:
                        golden.parent.mkdir(parents=True, exist_ok=True)
                        golden.write_bytes(link)
                    elif not golden.is_file():
                        bad.append(f"link: no golden (run --update)")
                    elif golden.read_bytes() != link:
                        bad.append("link:\n" + diff(golden.read_bytes(), link, str(golden), "emitted"))
                bad += check_modules(item.golden_dir, own, args.update)
                if done.passed_own:
                    bad += [
                        "after the passes, " + b
                        for b in check_modules(GOLDEN / "passed" / item.name, done.passed_own, args.update)
                    ]
                    passed_seen[item.name] = {k: digest(v) for k, v in done.passed_deps.items()}
                if done.mono_own:
                    bad += [
                        "monomorphized, " + b
                        for b in check_modules(GOLDEN / "mono" / item.name, done.mono_own, args.update)
                    ]
                    mono_seen[item.name] = {k: digest(v) for k, v in done.mono_deps.items()}
                if done.js:
                    js_seen[item.name] = {k: digest(v) for k, v in done.js.items()}

                if bad:
                    failures.append(item.id)
                    print(f"[ FAIL ] {item.id}")
                    for b in bad:
                        print(indent(b))
                else:
                    print(f"[  ok  ] {item.id}  ({len(own)} module(s))")

    if deps_seen and args.filter:
        failures += check_deps_slice(GOLDEN / "deps.sha256", deps_seen, args.update)
    elif deps_seen:
        manifest = GOLDEN / "deps.sha256"
        rendered = render_deps(deps_seen)
        if args.update:
            manifest.parent.mkdir(parents=True, exist_ok=True)
            manifest.write_text(rendered)
            print(f"[update] deps.sha256  ({len(deps_seen)} modules)")
        elif not manifest.is_file():
            failures.append("deps.sha256")
            print("[ FAIL ] deps.sha256  (missing; run --update)")
        elif manifest.read_text() != rendered:
            failures.append("deps.sha256")
            print("[ FAIL ] deps.sha256")
            print(indent(diff(manifest.read_bytes(), rendered.encode(), str(manifest), "emitted")))
        else:
            print(f"[  ok  ] deps.sha256  ({len(deps_seen)} modules)")

    for manifest, seen in [(PASSED_DEPS, passed_seen), (MONO_DEPS, mono_seen), (JS_DEPS, js_seen)]:
        if seen:
            failures += check_case_deps(harness, manifest, seen, args.update, bool(args.filter))

    print()
    verb = "updated" if args.update else "checked"
    print(f"{len(items)} item(s) {verb}" + (f", {len(failures)} failing" if failures else ""))
    return 1 if failures else 0


def check_deps_slice(manifest: Path, seen: dict[str, bytes], update: bool) -> list[str]:
    """`deps.sha256` under `-f`: only the modules this run compiled.

    The manifest is every module any case has, so a filtered run holds each of
    its modules to its line and leaves the others; `--update -f` rewrites
    those lines and keeps the rest. Only a whole run can drop a module.
    """
    recorded: dict[str, str] = {}
    if manifest.is_file():
        for line in manifest.read_text().splitlines():
            d, m = line.split("  ", 1)
            recorded[m] = d
    got = {m: digest(v) for m, v in seen.items()}
    if update:
        recorded.update(got)
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text("".join(f"{recorded[m]}  {m}\n" for m in sorted(recorded)))
        print(f"[update] deps.sha256  ({len(got)} of {len(recorded)} modules)")
        return []
    if not recorded:
        print("[ FAIL ] deps.sha256  (missing; run --update)")
        return ["deps.sha256"]
    want = "".join(f"{recorded[m]}  {m}\n" for m in sorted(got) if m in recorded)
    have = "".join(f"{got[m]}  {m}\n" for m in sorted(got))
    if want != have:
        print("[ FAIL ] deps.sha256")
        print(indent(diff(want.encode(), have.encode(), str(manifest), "emitted")))
        return ["deps.sha256"]
    print(f"[  ok  ] deps.sha256  ({len(got)} of {len(recorded)} modules)")
    return []


def check_case_deps(
    harness, manifest: Path, seen: dict[str, dict[str, str]], update: bool, filtered: bool = False
) -> list[str]:
    """A per-case dependency manifest (`passed/deps.sha256`, `mono/deps.sha256`)
    against what this run compiled.

    Held to the cases this run compiled, so that `-f` checks a slice of the
    manifest and `--update -f` rewrites only that slice of it. A module's `*`
    line stands for every case, those that do not have the module too, so a
    filtered check holds each case only to the modules it compiled; a whole
    run compares the manifest entire, which is how a module no case has any
    longer is seen.
    """
    every = [i.name for i in collect(harness) if i.kind == "accept"]
    recorded = parse_passed_deps(manifest.read_text(), every) if manifest.is_file() else {}
    name = f"{manifest.parent.name}/{manifest.name}"
    if update:
        merged = {c: recorded[c] for c in every if c in recorded}
        merged.update(seen)
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(render_passed_deps(merged))
        print(f"[update] {name}  ({len(seen)} case(s))")
        return []
    if not recorded:
        print(f"[ FAIL ] {name}  (missing; run --update)")
        return [name]
    if filtered:
        want = render_passed_deps(
            {c: {m: d for m, d in recorded[c].items() if m in seen[c]} for c in seen}
        )
    else:
        want = render_passed_deps({c: recorded[c] for c in seen})
    got = render_passed_deps(seen)
    if want != got:
        print(f"[ FAIL ] {name}")
        print(indent(diff(want.encode(), got.encode(), str(manifest), "emitted")))
        return [name]
    print(f"[  ok  ] {name}  ({len(seen)} case(s))")
    return []


def indent(text: str) -> str:
    return "".join("        " + l for l in text.splitlines(keepends=True)) + "\n"


if __name__ == "__main__":
    sys.exit(main())
