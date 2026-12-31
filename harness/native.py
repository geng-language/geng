#!/usr/bin/env python3
"""The C backend's gate: the spike's seven programs through `internal/c-backend`.
`docs/m3-native.md` §NA21.

    ./harness/native.py                 # every program
    ./harness/native.py -f closures     # the ones whose name contains "closures"

The seven programs are the M1a spike's (`docs/m1a-c-spike.md` §X9), one per
thing `DESIGN.md` D22 named -- "ints, floats, records, custom types, closures,
one trampoline" -- laid out as the spike laid them out:

    native/<name>/src/<Module>.geng     a module exposing `answer`
    native/<name>/expected              the value a human wrote
    native/<name>/divergence            why geng-hs cannot agree, if it cannot
    native/<name>/cflags                more compile flags, if it needs them
    native/<name>/timeout               seconds each run may take, if not 600
    native/<name>/max-c-lines           the most lines its C may have, if it says
    native/<name>/max-c-function        the most statements its C's largest function may have

§NA16's fourth step retired the spike -- `Core.Low` and `Generate.LowC` in the
fork, and its hand-written kernel -- once the Geng backend passed these, so
this is what they are the gate of now. Each program is built the way a native
build is, which is not the way the spike built it:

    geng make, target = "native", GENG_STAGE_WRITE=passed:  the stage
    node c-backend <stage> program.c --root=<Module>.answer  the C
    clang -O2 | gcc -O2 | clang -fsanitize=undefined        three binaries

The build is a native application on `os` whose `main` prints the answer, and
the backend links from `answer` rather than from `main`: there is no runtime
to run a `main` with until §NA16's sixth step, and the C `main` prints the
root's value by its type instead. The same application built by `geng-hs` is
the cross-check, as it was the spike's. Expectations are authored and never
captured (D68).

**The primitives are held first** (`harness/c-prim-diff`, §NA22): every one
`geng_prim.h` defines, at every combination of `beam-prim-diff/gen.js`'s edge
values, against the JavaScript the JS backend emits for it, under the same
three compiles. A primitive the kernel does not have yet is named, not failed.

**Then the scheduler's loop** (`harness/c-runtime/loop.c`, D527, `m3-os.md`
§OS16): waits on descriptors beside timers, written in C through the runtime's
own calls since no row waits on one yet, each scenario a process of its own
under the same three compiles, and the stall the loop reports when nothing is
left to wait on.

**Every binary has to agree.** clang is the default compiler and gcc the
second configuration (D496), which also holds both of D14's forms: clang makes
a group's tail calls `musttail` calls and gcc goes through the trampoline
(D989); the third is D490's UBSan build, with
`-fno-sanitize-recover=all`, so undefined behaviour in emitted C or the
kernel is a failure here from the first program. Every compile passes D490's
flags and sets `NIX_HARDENING_ENABLE=""` (§NA20), and a warning is an error:
a warning in emitted C is a finding about `Geng.C.Print`.

**`geng run` is held last** (§NA28): it builds the same program as `geng make`,
at `-O0`, into `.geng/`, and runs the executable, so over `RUN_CASES` the bytes
on its standard output and its status must be what `geng make` and `./app`
give. Its compile is headless, so a build that printed progress to standard
output would be caught here.

**Then a profile-guided build** (`m4-profile.md` §PF12, Dnene31):
`native-profile/`'s loop built with `--profile-generate`, run twice, and
built again with `--profile-use` from what the runs counted.

**Then `--debug-info`** (D511–D514, §NA30): `native-lines/`'s program built
with it, and its line table read with readelf. Every file the table names has
to be on disk, which is the claim that every `#line` name was mapped to a real
file, and the rows a person would break on have to have code, which is the
claim that the passes kept the call site.

**Then `--symbols`** (`docs/native-symbols.md` §NS8): `native-symbols/`'s
program built with it and without, the same bytes; its symbol file read by the
schema and none of the compiler's code; each layout held to DWARF's, each
address to the symbol table's, and the hash to the code before and after
`strip`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PROGRAMS = HERE / "native"
WORK = REPO / ".harness-work" / "native"

sys.path.insert(0, str(HERE))
import run  # noqa: E402
import wire  # noqa: E402

UBSAN = ["-fsanitize=undefined,float-cast-overflow", "-fno-sanitize-recover=all"]

# (name, compiler, extra flags)
CONFIGS = [
    ("clang -O2", "clang", ["-O2"]),
    ("gcc -O2", "gcc", ["-O2"]),
    ("clang ubsan", "clang", ["-O1", "-g", *UBSAN]),
]

MAIN = """module Main exposing (main)

-- Generated by harness/native.py. Do not edit; edit the harness instead.

import {module}
import Console
import Task exposing (Task)


main : Task Never {{}}
main =
    Console.write (({render}) ++ "\\n")
"""


class Program:
    """One program: its source, its module name and its expectation."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.dir = PROGRAMS / name
        modules = sorted((self.dir / "src").glob("*.geng"))
        if len(modules) != 1:
            raise SystemExit(f"{name}: expected exactly one module in src/, found {len(modules)}")
        self.module = modules[0].stem
        self.expected = (self.dir / "expected").read_text().strip()
        # A registered divergence: the C is right and `geng-hs` cannot agree.
        # `# geng-hs:` gives the answer JS does give, where it gives one, so a
        # *change* in the divergence is still a failure.
        self.divergence = None
        self.js_answer = None
        div = self.dir / "divergence"
        if div.exists():
            self.divergence = div.read_text()
            for line in self.divergence.splitlines():
                if line.startswith("# geng-hs:"):
                    self.js_answer = line.split(":", 1)[1].strip()
        # `full-reservation`'s small nursery (D643), and how long a run may
        # take, which is what it holds.
        flags = self.dir / "cflags"
        self.cflags = flags.read_text().split() if flags.exists() else []
        timeout = self.dir / "timeout"
        self.timeout = int(timeout.read_text()) if timeout.exists() else 600
        # How large the C may be: a program whose subject is the shape of the
        # C, not only its answer (`nested-literal-tables`, m3-sweep.md §SW46).
        lines = self.dir / "max-c-lines"
        self.max_c_lines = int(lines.read_text()) if lines.exists() else None
        # and its largest function (`nested-literal-fills`, Dgmk140)
        largest = self.dir / "max-c-function"
        self.max_c_function = int(largest.read_text()) if largest.exists() else None

    def render(self) -> str:
        text = (self.dir / "src" / f"{self.module}.geng").read_text()
        for line in text.splitlines():
            if line.startswith("answer :"):
                kind = line.split(":", 1)[1].strip()
                if kind == "Float":
                    return f"String.fromFloat {self.module}.answer"
                if kind == "String":
                    return f"{self.module}.answer"
        return f"String.fromInt {self.module}.answer"


def collect(only: str | None) -> list[Program]:
    names = sorted(d.name for d in PROGRAMS.iterdir() if (d / "src").is_dir())
    if only:
        names = [n for n in names if only in n]
    return [Program(n) for n in names]


def indent(text: str) -> str:
    return "\n".join("    " + line for line in text.splitlines())


def stage(target: run.Target, program: Program, directory: Path) -> None:
    shutil.rmtree(directory, ignore_errors=True)
    (directory / "src").mkdir(parents=True)
    target.write_manifest(directory)
    shutil.copytree(program.dir / "src", directory / "src", dirs_exist_ok=True)
    (directory / "src" / "Main.geng").write_text(MAIN.format(module=program.module, render=program.render()))


def sh(cmd: list[str], cwd: Path, env: dict[str, str], timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)


def check(c_app: Path, program: Program) -> str | None:
    """Run one program. Returns the failure, or None."""
    native = run.TARGETS["geng-c"]
    out = WORK / program.name
    build = out / "native"
    stage(native, program, build)
    # The stage, not the executable: a native `geng make` stops there when it
    # is asked to (§NA25), and this links from `answer` rather than `main`.
    env = {**native.env(), "GENG_STAGE_WRITE": f"passed:{run.STAGE_DIR}/passed"}
    made = sh(native.compile_cmd("Main", "app"), build, env)
    if made.returncode != 0:
        return "the native build failed:\n" + indent(made.stdout + made.stderr)
    c_file = out / "program.c"
    backend = sh(
        [str(run.devbox_bin() / "node"), str(c_app), str(build / run.STAGE_DIR / "passed"), str(c_file), f"--root={program.module}.answer"],
        out,
        env,
    )
    if backend.returncode != 0:
        return "the C backend failed:\n" + indent(backend.stdout + backend.stderr)
    if program.max_c_lines is not None:
        with c_file.open("rb") as c_text:
            lines = sum(1 for _ in c_text)
        if lines > program.max_c_lines:
            return f"the C is {lines} lines, and max-c-lines allows {program.max_c_lines}"
    if program.max_c_function is not None:
        largest = run.c_largest(c_file.read_text())
        if largest > program.max_c_function:
            return f"the C's largest function is {largest} statements, and max-c-function allows {program.max_c_function}"

    for label, compiler, flags in CONFIGS:
        binary = out / ("program-" + label.replace(" ", "-"))
        cc = sh(
            [str(run.devbox_bin() / compiler), *run.C_FLAGS, "-Werror", *flags, *program.cflags, *run.C_RUNTIME_INCLUDES,
             "-o", str(binary), str(c_file), *[str(f) for f in run.C_RUNTIME_SOURCES], *run.c_boehm(), "-lm"],
            out,
            {**os.environ, **run.c_env(), "PATH": f"{run.devbox_bin()}:{os.environ.get('PATH', '')}"},
        )
        if cc.returncode != 0 or cc.stderr.strip():
            return f"{label} did not compile the C cleanly:\n" + indent(cc.stdout + cc.stderr)
        try:
            ran = sh(capped([str(binary)]), out, dict(os.environ), program.timeout)
        except subprocess.TimeoutExpired:
            return f"{label}: the binary took more than {program.timeout} s"
        if ran.returncode != 0:
            return f"{label}: the binary exited {ran.returncode}:\n" + indent(ran.stderr)
        if ran.stdout.strip() != program.expected:
            return f"{label}: C said {ran.stdout.strip()!r}, and the authored value is {program.expected!r}"

    js = run.TARGETS["geng-hs"]
    cross = out / "js"
    stage(js, program, cross)
    made = sh(js.compile_cmd("Main", "app"), cross, js.env())
    if made.returncode != 0:
        return "the geng-hs build failed:\n" + indent(made.stdout + made.stderr)
    if program.divergence is not None and program.js_answer is None:
        # A registered divergence with no answer: geng-hs cannot run it.
        return None
    ran = sh(js.run_cmd("app"), cross, js.env())
    got = ran.stdout.strip()
    want = program.js_answer if program.divergence is not None else program.expected
    if ran.returncode != 0 or got != want:
        return (
            f"geng-hs said {got!r} (exit {ran.returncode}), and "
            + ("the registered divergence says " if program.divergence is not None else "the authored value is ")
            + repr(want)
        )
    return None


# THE CARRIED RUNTIME (§NA25)
#
# `Geng.C.Runtime` carries the runtime's files as strings, so that `geng make`
# writes them beside the program and needs no install step (D389's reason for
# the BEAM's). `--embed` writes it; a plain run holds it to the files.

EMBEDDED = run.C_PKG / "src" / "Geng" / "C" / "Runtime.geng"
# Each platform's part is in a directory of its own, which a build compiles
# the one of (`docs/m4-windows.md` §WN14).
CARRIED = ["geng.h", "geng_prim.h", "geng.c", "geng_rt.c", "geng_sys.h",
           "linux/geng_platform.h", "linux/geng_sys.c", "windows/geng_platform.h", "windows/geng_sys.c"]
# A library's (`docs/m3-embed.md` §EM17): the boundary, and Boehm's source,
# compressed (D627).
CARRIED_LIBRARY = ["geng_embed.h", "geng_embed.c"]
BOEHM = run.C_PKG / "boehm"


def boehm_files() -> list[Path]:
    """What a library's Boehm is built from: every file under boehm/ but its
    README.md, which is ours and says where the rest came from."""
    return sorted(p for p in BOEHM.rglob("*") if p.is_file() and p.name != "README.md")


def boehm_bundle() -> str:
    """boehm/'s files, each its path and its text after a NUL, gzipped at
    level 9 with no name and no time in its header, as base64: 1.35 MB of C
    is 0.45 MB here, which `Geng.C.Build.boehm` reads back (D627)."""
    import base64
    import gzip

    parts = []
    for path in boehm_files():
        text = path.read_text(encoding="utf-8")
        if "\0" in text:
            sys.exit(f"{path} holds a NUL, which the bundle separates files by")
        parts += [path.relative_to(BOEHM).as_posix(), text]
    return base64.b64encode(gzip.compress("\0".join(parts).encode("utf-8"), compresslevel=9, mtime=0)).decode("ascii")


def embedded() -> str:
    import beam

    lines = [
        "module Geng.C.Runtime exposing (boehm, library, sources)",
        "",
        "{-| The C a native build needs that no program emits: the runtime's header,",
        "the kernel, the allocator and D489's thread, and §E18's scheduler, with what",
        "each platform's part is in a directory of its own (`docs/m4-windows.md`",
        "§WN14); and for a library (`docs/m3-embed.md` §EM17), its boundary and",
        "Boehm's source.",
        "",
        "**This module is generated.** `./harness/native.py --embed` writes it from",
        "`internal/c-backend/runtime/` and `internal/c-backend/boehm/`, and a plain",
        "run of that gate holds it to the files, so the two cannot drift.",
        "",
        "It is carried rather than found on disk for D389's reason: the runtime is the",
        "backend's, and a compiler that had to be told where its own backend keeps its",
        "C would need an install step this one does not. A package's `src/Ext/*.c` is",
        "not carried: an extern's implementation is the package's (`ffi.md` F1).",
        "",
        "@docs sources, library, boehm",
        "",
        "-}",
        "",
        "",
        "{-| The runtime's files, each by the name a build writes it under, a",
        "platform's part under the platform's name. -}",
        "sources : Array { name : String, text : String }",
        "sources =",
    ]
    names = ["gengH", "gengPrimH", "gengC", "gengRtC", "gengSysH",
             "linuxPlatformH", "linuxSysC", "windowsPlatformH", "windowsSysC"]
    for index, (file, name) in enumerate(zip(CARRIED, names)):
        head = "    [ " if index == 0 else "    , "
        lines.append(f'{head}{{ name = "{file}", text = {name} }}')
    lines.append("    ]")
    library_names = ["gengEmbedH", "gengEmbedC"]
    lines += [
        "",
        "",
        "{-| What a library adds to them: the boundary its exports are entered by",
        "(D624), compiled only into a library. -}",
        "library : Array { name : String, text : String }",
        "library =",
    ]
    for index, (file, name) in enumerate(zip(CARRIED_LIBRARY, library_names)):
        head = "    [ " if index == 0 else "    , "
        lines.append(f'{head}{{ name = "{file}", text = {name} }}')
    lines.append("    ]")
    lines += [
        "",
        "",
        "{-| Boehm's source, which a library compiles into itself single-threaded and",
        "hidden (D616, D626): `internal/c-backend/boehm/`'s files, each its path and its",
        "text after a NUL, gzipped and in base64 (D627), which",
        "[`Geng.C.Build.boehm`](Geng-C-Build#boehm) reads back once it is",
        "decompressed. -}",
        "boehm : String",
        "boehm =",
        "    " + beam.literal(boehm_bundle()),
    ]
    for file, name in [*zip(CARRIED, names), *zip(CARRIED_LIBRARY, library_names)]:
        lines += ["", "", f"{name} : String", f"{name} =", "    " + beam.literal((run.C_RUNTIME / file).read_text(encoding="utf-8"))]
    return "\n".join(lines) + "\n"


def check_embedded(write: bool) -> str | None:
    want = embedded()
    if write:
        EMBEDDED.write_text(want, encoding="utf-8")
        print(f"embed: {EMBEDDED.relative_to(REPO)} written from {len(CARRIED) + len(CARRIED_LIBRARY)} files and Boehm's {len(boehm_files())}")
        return None
    have = EMBEDDED.read_text(encoding="utf-8") if EMBEDDED.exists() else ""
    if have != want:
        return f"the carried runtime has drifted from {run.C_RUNTIME.relative_to(REPO)}: run ./harness/native.py --embed"
    print(f"[  ok  ] the carried runtime: {len(CARRIED) + len(CARRIED_LIBRARY)} files and Boehm's {len(boehm_files())}, as the compiler has them")
    return None


def check_kinds() -> str | None:
    """`geng.h`'s profile kinds (m4-profile.md T2, D1004) name functions of the
    runtime: a name the runtime no longer defines would move its cost to
    another kind with nothing failing. A prefix (`GC_*`) is Boehm's and is
    not looked up."""
    head = (run.C_RUNTIME / "geng.h").read_text(encoding="utf-8")
    names = [n for line in re.findall(r"^ \* geng-kind \w+: (.*)$", head, re.M) for n in line.split()]
    if not names:
        return "geng.h has no geng-kind lines"
    code = "".join((run.C_RUNTIME / f).read_text(encoding="utf-8") for f in ("geng.h", "geng_prim.h", "geng.c", "geng_rt.c"))
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    missing = [n for n in names if not n.endswith("*") and not re.search(r"\b" + re.escape(n) + r"\s*\(", code)]
    if missing:
        return "geng.h's profile kinds name functions the runtime does not have: " + ", ".join(missing)
    print(f"[  ok  ] the profile kinds: {len(names)} names, each a function of the runtime")
    return None


PRIM_GEN = HERE / "beam-prim-diff" / "gen.js"
PRIM_CHECK = HERE / "c-prim-diff" / "check.c"
PRIM_RULES = HERE / "c-prim-diff" / "rules.c"


def prim_diff() -> str | None:
    """`harness/c-prim-diff`: every primitive `geng_prim.h` has, against the
    JavaScript the JS backend emits for it, over `beam-prim-diff/gen.js`'s edge
    values, under each of the three compiles (§NA22). The JavaScript is the
    compiler's own, dumped by `run.dump_prim_js` (`m2-beam.md` §BM34)."""
    WORK.mkdir(parents=True, exist_ok=True)
    table = WORK / "prim-rows.tsv"
    dumped = run.dump_prim_js(WORK / "prim-js")
    if isinstance(dumped, str):
        return dumped
    gen = sh([str(run.devbox_bin() / "node"), str(PRIM_GEN), str(dumped)], WORK, dict(os.environ))
    if gen.returncode != 0:
        return "gen.js failed:\n" + indent(gen.stderr)
    table.write_text(gen.stdout)
    env = {**os.environ, **run.c_env()}
    report = None
    for label, compiler, flags in CONFIGS:
        for source, argv in ((PRIM_CHECK, [str(table)]), (PRIM_RULES, [])):
            binary = WORK / (source.stem + "-" + label.replace(" ", "-"))
            cc = sh([str(run.devbox_bin() / compiler), *run.C_FLAGS, "-Werror", *flags, *run.C_RUNTIME_INCLUDES,
                     "-o", str(binary), str(source), *[str(f) for f in run.C_RUNTIME_SOURCES], *run.c_boehm(), "-lm"], WORK, env)
            if cc.returncode != 0 or cc.stderr.strip():
                return f"{label} did not compile {source.name} cleanly:\n" + indent(cc.stdout + cc.stderr)
            ran = sh([str(binary), *argv], WORK, dict(os.environ))
            if ran.returncode != 0:
                return f"{label}: {source.name} failed:\n" + indent(ran.stdout + ran.stderr)
            report = ran.stdout if report is None or source == PRIM_CHECK else report + ran.stdout
    print("[  ok  ] the primitives, under all three:")
    print(indent(report.strip()))
    return None


LOOP = HERE / "c-runtime" / "loop.c"
# Each scenario of `loop.c` and what it prints; `stall` and `quiet-stall` are
# the loop's own report, on standard error, and status 1.
LOOP_SCENARIOS = ["order", "timer-beside-io", "cancel-in-round", "hangup", "io-only", "quiet-answered",
                  "quiet-loud-again"]
LOOP_STALLS = ["stall", "quiet-stall"]
STALL = "main cannot complete: it is waiting for an event that nothing still running can deliver\n"


def runtime_loop() -> str | None:
    """`harness/c-runtime/loop.c`: the scheduler's loop with descriptors in
    it (D527, `m3-os.md` §OS16), each scenario a process of its own, under
    each of the three compiles. Returns the failure, or None."""
    WORK.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, **run.c_env()}
    for label, compiler, flags in CONFIGS:
        binary = WORK / ("loop-" + label.replace(" ", "-"))
        cc = sh([str(run.devbox_bin() / compiler), *run.C_FLAGS, "-Werror", *flags, *run.C_RUNTIME_INCLUDES,
                 "-o", str(binary), str(LOOP), *[str(f) for f in run.C_RUNTIME_SOURCES], *run.c_boehm(), "-lm"], WORK, env)
        if cc.returncode != 0 or cc.stderr.strip():
            return f"{label} did not compile {LOOP.name} cleanly:\n" + indent(cc.stdout + cc.stderr)
        for scenario in [*LOOP_SCENARIOS, *LOOP_STALLS]:
            try:
                ran = subprocess.run([str(binary), scenario], cwd=WORK, capture_output=True, text=True, timeout=10)
            except subprocess.TimeoutExpired:
                return f"{label}: {scenario} did not end in 10 s"
            want = (1, "", STALL) if scenario in LOOP_STALLS else (0, f"ok {scenario}\n", "")
            if (ran.returncode, ran.stdout, ran.stderr) != want:
                return f"{label}: {scenario} exited {ran.returncode}:\n" + indent(ran.stdout + ran.stderr)
    return None


# A push onto a full builder (review-2026-11-21 N4): each push path, on a
# transient made at 2147483647 elements, has to stop with the runtime's message
# before `live + 1` overflows.
BUILDER_LIMIT = HERE / "c-runtime" / "builder-limit.c"
BUILDER_SCENARIOS = ["push-I1", "push-I4", "push-P", "push-utf8-ascii", "push-utf8-wide"]
BUILDER_FULL = "Array.Builder: a builder of more than 2147483647 elements\n"


def builder_limit() -> str | None:
    """`harness/c-runtime/builder-limit.c` under each of the three compiles:
    every scenario exits 1 with the builder's message and nothing on stdout.
    Returns the failure, or None."""
    WORK.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, **run.c_env()}
    for label, compiler, flags in CONFIGS:
        binary = WORK / ("builder-limit-" + label.replace(" ", "-"))
        cc = sh([str(run.devbox_bin() / compiler), *run.C_FLAGS, "-Werror", *flags, *run.C_RUNTIME_INCLUDES,
                 "-o", str(binary), str(BUILDER_LIMIT), *[str(f) for f in run.C_RUNTIME_SOURCES], *run.c_boehm(),
                 "-lm"], WORK, env)
        if cc.returncode != 0 or cc.stderr.strip():
            return f"{label} did not compile {BUILDER_LIMIT.name} cleanly:\n" + indent(cc.stdout + cc.stderr)
        for scenario in BUILDER_SCENARIOS:
            try:
                ran = subprocess.run([str(binary), scenario], cwd=WORK, capture_output=True, text=True, timeout=10)
            except subprocess.TimeoutExpired:
                return f"{label}: {scenario} did not end in 10 s"
            if (ran.returncode, ran.stdout, ran.stderr) != (1, "", BUILDER_FULL):
                return f"{label}: {scenario} exited {ran.returncode}:\n" + indent(ran.stdout + ran.stderr)
    return None


# D511–D514's program, and the rows of it a person would break on: each arm of
# `area`'s `when`, whose arithmetic is `core`'s, inlined (D514), and `depth`'s
# `if`, which case-of-case rebuilds (D514), its two branches and its call.
LINES = HERE / "native-lines"
LINE_ROWS = {16, 19, 24, 25, 28}


def readelf() -> str:
    return str(run.devbox_bin() / "readelf")


def line_table(exe: Path) -> dict[str, set[int]]:
    """The rows `exe`'s line table has statements on, by the file each is in, as
    readelf's decoded dump names it: a header line naming the file, then its
    rows."""
    dump = subprocess.run(
        [readelf(), "--debug-dump=decodedline", str(exe)], capture_output=True, text=True, check=True
    ).stdout
    table: dict[str, set[int]] = {}
    current = None
    for line in dump.splitlines():
        if line.endswith(":") and " " not in line:
            current = line[:-1]
            table.setdefault(current, set())
            continue
        fields = line.split()
        if current and len(fields) == 4 and fields[3] == "x" and fields[1].isdigit():
            table[current].add(int(fields[1]))
    return table


def check_lines() -> str | None:
    """`geng make --debug-info` (D511–D514, §NA30), without anything a machine
    sets up by hand: every file the line table names is on disk, so every
    `#line` name was mapped; `LINE_ROWS` of `Main.geng` have code; and the build
    directory is kept with the flag and gone without it. Returns the failure,
    or None."""
    target = run.TARGETS["geng-c"]
    project = WORK / "lines"
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(LINES / "src", project / "src")
    target.write_manifest(project)
    # -O0, since at -O2 the C compiler folds `depth 5` away.
    env = {**target.env(), "GENG_CFLAGS": "-O0"}
    plain = sh(target.gren() + ["make", "Main", "--output=plain"], project, env)
    if plain.returncode != 0:
        return "geng make refused it:\n" + indent(plain.stdout + plain.stderr)
    if (project / "plain.native-build").exists():
        return "a build without --debug-info kept its build directory"
    made = sh(target.gren() + ["make", "Main", "--debug-info"], project, env)
    if made.returncode != 0:
        return "geng make --debug-info refused it:\n" + indent(made.stdout + made.stderr)
    if not (project / "app.native-build" / "program.c").exists():
        return "geng make --debug-info did not keep program.c"
    table = line_table(project / "app")
    missing = sorted(f for f in table if not (project / f).exists())
    if missing:
        return "the line table names files that are not there:\n" + indent("\n".join(missing))
    main = [rows for f, rows in table.items() if f.endswith("/Main.geng")]
    if not main:
        return "the line table has no Main.geng"
    absent = sorted(LINE_ROWS - set().union(*main))
    if absent:
        return f"Main.geng rows with no code: {absent}"
    return None


# A program with a constructor of every layout, and records with one alias, two
# and none (`docs/native-symbols.md` §NS8).
SYMBOLS = HERE / "native-symbols"
SYMBOLS_SCHEMA = run.REPO / "schema" / "geng" / "symbols" / "v1.proto"
SHAPE_LETTERS = {"POINTER": "P", "INT32": "I4", "INT64": "I8", "INT16": "I2", "INT8": "I1", "FLOAT64": "F8", "FLOAT32": "F4", "UNIT": "U"}


def read_symbols(file: Path) -> dict:
    """A `.gengsym`, by the schema and no code of the compiler's: each message
    a dictionary with every field in it, an absent one as its default."""
    schema = wire.parse_schema(SYMBOLS_SCHEMA)

    def message(name: str, data: bytes) -> dict:
        fields = schema.messages[name].by_tag()
        out: dict = {
            f.name: [] if f.label == "repeated" else None if f.type_name in schema.messages else b"" if f.type_name in ("string", "bytes") else 0
            for f in fields.values()
        }
        i = 0
        while i < len(data):
            key, i = wire.read_varint(data, i)
            f = fields[key >> 3]
            value: object
            number, i = wire.read_varint(data, i)
            if key & 7 == 2:
                part, i = data[i : i + number], i + number
                if f.type_name in schema.messages:
                    value = message(f.type_name, part)
                elif f.type_name in ("string", "bytes"):
                    value = part
                else:
                    j = 0
                    while j < len(part):
                        one, j = wire.read_varint(part, j)
                        out[f.name].append(one)
                    continue
            else:
                value = schema.enums[f.type_name][number] if f.type_name in schema.enums else number
            if f.label == "repeated":
                out[f.name].append(value)
            else:
                out[f.name] = value
        for f in fields.values():
            if f.type_name in schema.enums and out[f.name] == 0:
                out[f.name] = schema.enums[f.type_name][0]
        return out

    data = file.read_bytes()
    if data[:9] != b"GENGSYMB\x01":
        raise ValueError(f"{file.name} starts with {data[:9]!r}")
    read = message("Symbols", data[9:])
    read["strings"] = [""] + [text.decode() for text in read["strings"]]
    return read


def dwarf_structs(exe: Path) -> dict[str, dict]:
    """Each named struct of `exe`'s DWARF: its size and its members' offsets."""
    # `objdump` and not `readelf`, for a Windows program's too
    dump = subprocess.run([str(run.devbox_bin() / "objdump"), "--dwarf=info", str(exe)], capture_output=True, text=True, check=True).stdout
    structs: dict[str, dict] = {}
    current: dict | None = None
    tag = member = ""
    for line in dump.splitlines():
        if at := re.match(r" <(\d+)><\w+>: .*\((DW_TAG_\w+)\)", line):
            tag = at[2]
            if tag == "DW_TAG_structure_type":
                current = {"size": 0, "members": {}}
            elif at[1] in "01":
                current = None
        elif current is not None and (at := re.search(r"(DW_AT_\w+)\s*: (.*)", line)):
            value = at[2].split("): ")[-1].strip()
            if tag == "DW_TAG_structure_type" and at[1] == "DW_AT_name":
                structs[value] = current
            elif tag == "DW_TAG_structure_type" and at[1] == "DW_AT_byte_size":
                current["size"] = int(value, 0)
            elif tag == "DW_TAG_member" and at[1] == "DW_AT_name":
                member = value
            elif tag == "DW_TAG_member" and at[1] == "DW_AT_data_member_location":
                current["members"][member] = int(value, 0)
    return structs


def text_of(exe: Path) -> bytes:
    """The bytes of a program's `.text`: a Windows one's to where its section
    ends in memory, since the file pads it."""
    raw = exe.read_bytes()
    if raw[:2] == b"MZ":
        pe = int.from_bytes(raw[60:64], "little")
        count, optional = int.from_bytes(raw[pe + 6 : pe + 8], "little"), int.from_bytes(raw[pe + 20 : pe + 22], "little")
        for k in range(count):
            header = raw[pe + 24 + optional + 40 * k :][:40]
            if header[:8].rstrip(b"\0") == b".text":
                size, start = int.from_bytes(header[8:12], "little"), int.from_bytes(header[20:24], "little")
                return raw[start : start + size]
        raise ValueError(f"{exe.name} has no .text")
    for line in subprocess.run([readelf(), "-SW", str(exe)], capture_output=True, text=True, check=True).stdout.splitlines():
        if at := re.search(r"\] \.text\s+\S+\s+\w+\s+(\w+)\s+(\w+)", line):
            start, size = int(at[1], 16), int(at[2], 16)
            return exe.read_bytes()[start : start + size]
    raise ValueError(f"{exe.name} has no .text")


def timeless(exe: Path) -> bytes:
    """The program without when it was linked, which a Windows one's header
    says, and without the checksum that covers that."""
    raw = bytearray(exe.read_bytes())
    if raw[:2] == b"MZ":
        pe = int.from_bytes(raw[60:64], "little")
        raw[pe + 8 : pe + 12] = raw[pe + 88 : pe + 92] = bytes(4)
    return bytes(raw)


def symbols_of(exe: Path) -> dict[str, set[tuple[int, int]]]:
    """Each symbol's address, from the image's base, and its size, which a
    Windows program's symbols do not say and is 0."""
    raw = exe.read_bytes()
    pe = int.from_bytes(raw[60:64], "little") if raw[:2] == b"MZ" else None
    base = int.from_bytes(raw[pe + 48 : pe + 56], "little") if pe else 0
    table: dict[str, set[tuple[int, int]]] = {}
    for line in subprocess.run([str(run.devbox_bin() / "nm"), "-S", str(exe)], capture_output=True, text=True, check=True).stdout.splitlines():
        parts = line.split()
        if len(parts) == 4:
            table.setdefault(parts[3], set()).add((int(parts[0], 16) - base, int(parts[1], 16)))
        elif len(parts) == 3 and pe:
            table.setdefault(parts[2], set()).add((int(parts[0], 16) - base, 0))
    return table


def check_symbols(windows: bool = False) -> str | None:
    """`geng make --symbols` (`docs/native-symbols.md` §NS8): the program is the
    same with it and without; each constructor's and record's layout is the one
    DWARF has; every entry's address and size are its name's in the symbol
    table; the hash is of the code, before `strip` and after; the types read as
    `native-symbols/src/Main.geng` writes them; each signature says the
    parameters the C function's body names, and no other (§NS12), and what the
    source calls each; and another target refuses it. With `windows`, the same
    of the program built for Windows, which is read here and not run.
    Returns the failure, or None."""
    target = run.TARGETS["geng-c-windows" if windows else "geng-c"]
    make = target.gren() + ["make", "Main"] + (["--platform=windows"] if windows else [])
    suffix = ".exe" if windows else ""
    project = WORK / f"symbols{'-windows' if windows else ''}"
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(SYMBOLS / "src", project / "src")
    target.write_manifest(project)
    env = {**target.env(), "GENG_CFLAGS": ""}
    for args in ([f"--output=plain{suffix}"], ["--symbols", f"--output=app{suffix}"], ["--symbols", "--debug-info", f"--output=debug{suffix}"]):
        made = sh(make + args, project, env)
        if made.returncode != 0:
            return f"geng make {' '.join(args)} refused it:\n" + indent(made.stdout + made.stderr)
    if timeless(project / f"plain{suffix}") != timeless(project / f"app{suffix}"):
        return "the program is another with --symbols"
    if (project / f"plain{suffix}.gengsym").exists():
        return "a build without --symbols wrote a symbol file"

    wrong: list[str] = []
    for name in ("app", "debug"):
        exe = project / f"{name}{suffix}"
        read = read_symbols(project / f"{name}{suffix}.gengsym")
        table = symbols_of(exe)
        for entry in read["entries"]:
            symbol = read["strings"][entry["symbol"]]
            if (entry["address"], entry["size"]) not in table.get(symbol, set()):
                wrong.append(f"{name}: {symbol} is not at {entry['address']:#x}, {entry['size']} bytes")
        ours = {n for n in table if re.match(r"(geng_(slot|done|clo|info|mk|papc?|papm|paps)_)?g_|geng_sl_", n)}
        if absent := ours - {read["strings"][e["symbol"]] for e in read["entries"]}:
            wrong.append(f"{name}: no entry for {sorted(absent)[:5]}")
        if read["code"] != hashlib.sha256(text_of(exe)).digest():
            wrong.append(f"{name}: the hash is not of its code")
        stripped = project / f"{name}.stripped"
        subprocess.run([str(run.devbox_bin() / "strip"), "-o", str(stripped), str(exe)], check=True)
        if read["code"] != hashlib.sha256(text_of(stripped)).digest():
            wrong.append(f"{name}: the hash is another once it is stripped")

    strings, types, layouts = read["strings"], read["types"], read["layouts"]

    def shown(index: int) -> str:
        if index == 0:
            return "?"
        type_ = types[index - 1]
        if type_["named"]:
            return " ".join([strings[type_["named"]["name"]]] + [f"({a})" if " " in a else a for a in map(shown, type_["named"]["args"])])
        if type_["function"]:
            return f"({', '.join(map(shown, type_['function']['args']))}) -> {shown(type_['function']['result'])}"
        if type_["record"]:
            return strings[type_["record"]["name"]] or "{" + ", ".join(strings[f["name"]] + " : " + shown(f["type"]) for f in layouts[type_["record"]["layout"] - 1]["fields"]) + "}"
        return type_["shape"]

    # -- the layouts, against DWARF: an application's constructors by the name
    # the C gives each struct, and records by the set of their offsets
    structs = dwarf_structs(project / f"debug{suffix}")
    held = 0
    constructors = {}
    for type_ in types:
        named = type_["named"]
        if named and strings[named["module"]] == "Main":
            base = f"geng_d_{strings[named['package']]}__Main__{strings[named['name']]}"
            for ctor in named["constructors"]:
                layout = layouts[ctor["layout"] - 1] if ctor["layout"] else None
                constructors[strings[ctor["name"]]] = {strings[f["name"]]: shown(f["type"]) for f in layout["fields"]} if layout else None
                if layout is None:
                    continue
                struct = structs.get(f"{base}__c{ctor['tag']}")
                if struct is None:
                    continue
                offsets = {f"f{i}": f["offset"] for i, f in enumerate(layout["fields"])}
                there = {k: v for k, v in struct["members"].items() if k != "tag"}
                if there != offsets or struct["size"] != layout["size"] or ("tag" in struct["members"]) != bool(layout["tagged"]):
                    wrong.append(f"{strings[ctor['name']]}: {offsets} of {layout['size']}, and DWARF has {there} of {struct['size']}")
                held += 1
        elif type_["record"]:
            layout = layouts[type_["record"]["layout"] - 1]
            name = "geng_r_" + "__".join(f"{strings[f['name']]}_{SHAPE_LETTERS[types[f['type'] - 1]['shape'].removeprefix('SHAPE_')]}" for f in layout["fields"])
            struct = structs.get(name)
            if struct is None:
                continue
            offsets = {f"f_{strings[f['name']]}": f["offset"] for f in layout["fields"]}
            if struct["members"] != offsets or struct["size"] != layout["size"]:
                wrong.append(f"{shown(types.index(type_) + 1)}: {offsets} of {layout['size']}, and DWARF has {struct['members']} of {struct['size']}")
            held += 1
    if held < 8:
        wrong.append(f"only {held} layouts are in DWARF to hold")
    want = {
        "Circle": {"0": "Float"},
        "Rect": {"height": "Float", "width": "Float"},
        "Named": {"0": "String"},
        "Group": {"at": "Point", "count": "Int", "open": "Bool", "shapes": "Array Shape", "wide": "Int64"},
        "Empty": {},
    }
    for name, fields in want.items():
        if constructors.get(name) != fields:
            wrong.append(f"{name} is {constructors.get(name)}")
    signatures = {
        strings[e["symbol"]].removeprefix("g_app__Main__"): (list(map(shown, e["signature"]["params"])), shown(e["signature"]["result"]))
        for e in read["entries"] if e["signature"]
    }
    # -- each parameter's name: what the C calls it, which is from the source's
    # too, and none for one the compiler made
    program = (project / f"debug{suffix}.native-build" / "program.c").read_text()
    named = {
        strings[e["symbol"]]: [strings[n] if n else None for n in e["signature"]["names"]]
        for e in read["entries"] if e["signature"]
    }
    for name, names in SYMBOL_PARAMETERS.items():
        if named.get(f"g_app__Main__{name}") != names:
            wrong.append(f"{name}'s parameters are {named.get(f'g_app__Main__{name}')}, not {names}")
    for name, names in named.items():
        if m := re.search(rf"^(?:GENG_\w+ )*static [^\n]*?\b{name}\(([^\n]*)\) \{{$", program, re.M):
            there = [p.split()[-1].lstrip("*") for p in m[1].split(", ")][1:]
            for said, c in zip(names, there, strict=True):
                made = c.startswith("v__d")
                if made != (said is None) or said and not c.startswith("v_" + said.replace("_", "_u") + "_"):
                    wrong.append(f"{name}: {c} is said to be {said}")
    for name, signature in SYMBOL_SIGNATURES.items():
        if signatures.get(name) != signature:
            wrong.append(f"{name} is {signatures.get(name)}, not {signature}")
    # -- the parameters a function reads, against the C that was kept
    reads = c_reads(program)
    held = 0
    for e in read["entries"]:
        name = strings[e["symbol"]]
        if e["signature"] and name in reads:
            held += 1
            if e["signature"]["used"] != reads[name]:
                wrong.append(f"{name} says it reads {e['signature']['used']}, and its C names {reads[name]}")
    if held < 5 or reads.get("g_app__Main__second") != [2]:
        wrong.append(f"{held} functions are in the C to hold, and `second` reads {reads.get('g_app__Main__second')}")
    slots = {strings[e["symbol"]]: shown(e["type"]) for e in read["entries"] if e["type"]}
    if slots.get("geng_slot_g_app__Main__points") != "Array Point":
        wrong.append(f"points is {slots.get('geng_slot_g_app__Main__points')}")

    # -- what has no file
    made = sh(make + ["--symbols", f"--output=gone{suffix}"], project, {**env, "GENG_CFLAGS": "-s"})
    if made.returncode == 0 or "NO SYMBOL FILE" not in made.stdout + made.stderr or (project / f"gone{suffix}.gengsym").exists():
        wrong.append("a program linked with -s was not refused:\n" + indent(made.stdout + made.stderr))
    if windows:
        return "\n".join(wrong) or None
    node = WORK / "symbols-node"
    shutil.rmtree(node, ignore_errors=True)
    shutil.copytree(SYMBOLS / "src", node / "src")
    run.TARGETS["geng-hs"].write_manifest(node)
    made = sh(target.gren() + ["make", "Main", "--symbols"], node, env)
    if made.returncode == 0 or "ONLY A NATIVE PROGRAM" not in made.stdout + made.stderr:
        wrong.append("a node program was not refused:\n" + indent(made.stdout + made.stderr))
    return "\n".join(wrong) or None


def c_reads(program: str) -> dict[str, list[int]]:
    """Which of its parameters each Geng function of this C names, by their
    place, other than to say it does not use one."""
    out = {}
    for m in re.finditer(r"^(?:GENG_\w+ )*static [^\n]*?\b(g_\w+)\(([^\n]*)\) \{\n(.*?)^\}", program, re.M | re.S):
        body = re.sub(r"^\s*\(void\) \w+;$", "", m[3], flags=re.M)
        names = [p.split()[-1].lstrip("*") for p in m[2].split(", ")]
        out[m[1]] = [i for i, n in enumerate(names) if re.search(rf"\b{n}\b", body)]
    return out


# What functions of `native-symbols/src/Main.geng` say: a record by its alias
# when just one has its fields, and by its fields otherwise.
SYMBOL_SIGNATURES = {
    "describe": (["Shape"], "String"),
    "swap": (["{left : Int, right : Int}"], "{left : Int, right : Int}"),
    "label": (["Tagged"], "String"),
    "loose": (["{depth : Int, name : String}"], "String"),
    "only": (["Only"], "Int64"),
}


# What some of its functions call their parameters. A pattern has no name.
SYMBOL_PARAMETERS = {
    "describe": ["shape"],
    "swap": ["pair"],
    "second": [None, "count"],
    "only": [None],
}


# An application's `nursery-mib` and what each build starts with (Dnene198,
# m4-self-host.md §SH34): bytes as `GENG_NURSERY_STATS` reports them.
NURSERY_SCENARIOS = [
    ("none", None, None, 4 << 20),
    ("8 MiB", 8, None, 8 << 20),
    ("8 MiB, GENG_NURSERY 2 MiB", 8, str(2 << 20), 2 << 20),
]
NURSERY_REFUSED = [0, 300]


def check_nursery() -> str | None:
    """`[native]`'s `nursery-mib`: the program starts with that budget, as the
    runtime's report says; `GENG_NURSERY` still overrides it; a value outside 1
    to 256 is refused with the manifest's error. Returns the failure, or None."""
    target = run.TARGETS["geng-c"]
    project = WORK / "nursery"
    for name, mib, override, want in NURSERY_SCENARIOS:
        shutil.rmtree(project, ignore_errors=True)
        shutil.copytree(LINES / "src", project / "src")
        target.write_manifest(project)
        if mib is not None:
            with open(project / "geng.toml", "a") as f:
                f.write(f"\n[native]\nnursery-mib = {mib}\n")
        made = sh(target.gren() + ["make", "Main"], project, target.env())
        if made.returncode != 0:
            return f"{name}: geng make refused it:\n" + indent(made.stdout + made.stderr)
        stats = project / "stats.txt"
        env = {**os.environ, "GENG_NURSERY_STATS": str(stats)}
        env.pop("GENG_NURSERY", None)
        if override is not None:
            env["GENG_NURSERY"] = override
        ran = sh(["./app"], project, env)
        if ran.returncode != 0:
            return f"{name}: ./app exited {ran.returncode}:\n" + indent(ran.stdout + ran.stderr)
        got = [line.split()[1] for line in stats.read_text().splitlines() if line.startswith("nursery_least_bytes ")]
        if got != [str(want)]:
            return f"{name}: the program started with {got or 'no report'}, not {want} bytes"
    for mib in NURSERY_REFUSED:
        shutil.rmtree(project, ignore_errors=True)
        shutil.copytree(LINES / "src", project / "src")
        target.write_manifest(project)
        with open(project / "geng.toml", "a") as f:
            f.write(f"\n[native]\nnursery-mib = {mib}\n")
        made = sh(target.gren() + ["make", "Main"], project, target.env())
        said = f"{mib} is not a nursery: it is a whole number of MiB from 1 to 256"
        if made.returncode == 0 or said not in " ".join((made.stdout + made.stderr).split()):
            return f"nursery-mib = {mib} was not refused as {said!r}:\n" + indent(made.stdout + made.stderr)
    return None


PROFILE = HERE / "native-profile"
# The line `fill`'s write is on, which the profile has to rank first, and the
# row of its `else if`, which the C's test of `i < 0` has to carry (§PF11).
PROFILE_ROW = 23
PROFILE_ELSE_IF_ROW = 19


def check_profile() -> str | None:
    """`geng profile` (m4-profile.md T2, D1004) over `native-profile/`'s loop:
    it runs, says it profiled, and its JSON charges the program's own code and
    the builder's ownership checks, ranks the write's line first, and names
    nearly every instruction's line; and `--debug-info`'s `compile.sh`
    (D1002) compiles the kept C again into a program that prints the same.
    Skipped where valgrind or addr2line is missing. Returns the failure, or
    None."""
    for tool in ("valgrind", "addr2line"):
        if not shutil.which(tool):
            print(f"[ skip ] geng profile: no {tool}")
            return None
    target = run.TARGETS["geng-c"]
    project = WORK / "profile"
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(PROFILE / "src", project / "src")
    target.write_manifest(project)
    env = target.env()
    env.pop("GENG_CFLAGS", None)
    done = sh(capped(target.gren() + ["profile", "Main", "--json", "profile.json", "--html", "profile.html", "--ops", "200000"]), project, env)
    if done.returncode != 0:
        return "geng profile failed:\n" + indent(done.stdout + done.stderr)
    if "PROFILE:" not in done.stdout or "By kind:" not in done.stdout:
        return "geng profile printed no report:\n" + indent(done.stdout)
    if not (project / "profile.html").read_text().startswith("<!doctype html>"):
        return "geng profile wrote no page"
    report = json.loads((project / "profile.json").read_text())
    kinds = report["kinds"]
    for kind in ("program", "ownership"):
        if kinds.get(kind, 0) <= 0:
            return f"the profile charges nothing to {kind}: {kinds}"
    lines = sorted(report["lines"].items(), key=lambda kv: -sum(kv[1].values()))
    if not lines or not lines[0][0].endswith(f"Main.geng:{PROFILE_ROW}"):
        return f"the costliest line is {lines[0][0] if lines else 'none'}, not Main.geng:{PROFILE_ROW}"
    # The Inline pass's account (D1005): the loop's `Builder.set` is a call,
    # its body over the size limit, and the profile says so on its line.
    notes = report.get("notes", {}).get(lines[0][0], [])
    if not any(n.startswith("Array.Builder.set is a call:") and "limit" in n for n in notes):
        return f"the profile does not say why Builder.set on Main.geng:{PROFILE_ROW} is a call: {notes}"
    # How many times each line's instructions ran (§PF11): the write's line
    # has instructions that ran once a write.
    runs = report.get("runs", {}).get(lines[0][0], {})
    if not any(abs(int(times) - 200000) <= 2 for times in runs):
        return f"the profile's runs of Main.geng:{PROFILE_ROW} have no instructions run once a write: {runs}"
    build = project / ".geng" / "app.native-build"
    # An `else if`'s test is on its own row, not the chain's first `if`'s.
    c = (build / "program.c").read_text().split("\n")
    rows = [c[k - 1].strip() for k, text in enumerate(c) if "geng_prim_i32_lt(" in text and "INT32_C(0))" in text and k > 0]
    if f'#line {PROFILE_ELSE_IF_ROW} "app/Main.geng"' not in rows:
        return f"the C's test of the else if is not on Main.geng:{PROFILE_ELSE_IF_ROW}: {rows}"
    again = sh(["sh", str(build / "compile.sh"), str(project / "again")], project, env)
    if again.returncode != 0:
        return "compile.sh failed:\n" + indent(again.stdout + again.stderr)
    first = done.stdout.split("\n")[0]
    rerun = sh(capped([str(project / "again")]), project, env)
    if rerun.stdout.strip() != first.strip():
        return f"compile.sh's program printed {rerun.stdout.strip()!r}, the profiled one {first.strip()!r}"
    print(f"[  ok  ] geng profile: {report['total'] / 200000:.0f} instructions a write, its line first with its runs, why Builder.set is a call, and the else if on its own row; compile.sh compiles the kept C again")
    return None


def check_pgo() -> str | None:
    """A profile-guided build (m4-profile.md §PF12, Dnene31) over
    `native-profile/`'s loop: `--profile-generate` builds a program whose two
    runs write one `.profraw` into `gen.profile/`; `--profile-use` with that
    directory builds one that prints the same, and clang finds no function's
    counts out of date; with both flags, or with a directory holding no
    counts, `geng make` refuses. Skipped where `llvm-profdata` is missing.
    Returns the failure, or None."""
    target = run.TARGETS["geng-c"]
    env = target.env()
    env.pop("GENG_CFLAGS", None)
    profdata = env.get("GENG_LLVM_PROFDATA") or shutil.which("llvm-profdata", path=env.get("PATH"))
    if not profdata:
        print("[ skip ] profile-guided build: no llvm-profdata")
        return None
    project = WORK / "pgo"
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(PROFILE / "src", project / "src")
    target.write_manifest(project)
    gen = sh(target.gren() + ["make", "Main", "--output=gen", "--profile-generate"], project, env)
    if gen.returncode != 0:
        return "geng make --profile-generate refused it:\n" + indent(gen.stdout + gen.stderr)
    first = sh(capped([str(project / "gen")]), project, env)
    second = sh(capped([str(project / "gen")]), project, env)
    if first.returncode != 0 or second.stdout != first.stdout:
        return f"the instrumented program exited {first.returncode}, or printed two things: {first.stdout!r} {second.stdout!r}"
    raws = sorted((project / "gen.profile").glob("*.profraw")) if (project / "gen.profile").is_dir() else []
    if len(raws) != 1:
        return f"two runs wrote {len(raws)} .profraw files into gen.profile/, not one"
    used = sh(target.gren() + ["make", "Main", "--output=used", "--profile-use=gen.profile"], project, env)
    if used.returncode != 0:
        return "geng make --profile-use refused it:\n" + indent(used.stdout + used.stderr)
    if "out of date" in used.stdout + used.stderr:
        return "clang found the counts of the program they came from out of date:\n" + indent(used.stdout + used.stderr)
    ran = sh(capped([str(project / "used")]), project, env)
    if (ran.returncode, ran.stdout) != (first.returncode, first.stdout):
        return f"the profile-guided program printed {ran.stdout!r}, the instrumented one {first.stdout!r}"
    both = sh(target.gren() + ["make", "Main", "--output=both", "--profile-generate", "--profile-use=gen.profile"], project, env)
    if both.returncode == 0 or "ONE HALF OF A PROFILE-GUIDED BUILD" not in both.stdout + both.stderr:
        return "geng make took both --profile-generate and --profile-use:\n" + indent(both.stdout + both.stderr)
    (project / "empty").mkdir()
    empty = sh(target.gren() + ["make", "Main", "--output=none", "--profile-use=empty"], project, env)
    if empty.returncode == 0 or "THERE IS NO PROFILE THERE" not in empty.stdout + empty.stderr:
        return "geng make took a profile directory with no counts:\n" + indent(empty.stdout + empty.stderr)
    print("[  ok  ] profile-guided build: two runs counted into one file, the build with them prints the same, and both refusals")
    return None


# `prim-coverage` is the corpus's largest program; `os-exit-status` ends with a
# status of its own (D509), which `geng run` has to hand on.
RUN_CASES = ["prim-coverage", "os-exit-status"]


def capped(cmd: list[str]) -> list[str]:
    """A command in a 4 GB scope: a built program's run is capped on this
    machine, and under `geng run` the program is a child of the compiler."""
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0", *cmd]


def check_run() -> str | None:
    """`geng run` against `geng make` and `./app`, over `RUN_CASES`. Returns
    the failure, or None."""
    target = run.TARGETS["geng-c"]
    cases = {c.name: c for c in run.load_cases(["accept"]) if c.name in RUN_CASES}
    missing = [name for name in RUN_CASES if name not in cases]
    if missing:
        return "there is no accept case " + ", ".join(missing)
    ws = run.Workspace(target, 0, WORK / "geng-run")
    problems = []
    for name in RUN_CASES:
        case = cases[name]
        ws.stage(case)
        built = ws.compile(case.entry_module, "app", 900)
        if built.proc.returncode != 0:
            problems.append(f"{name}: geng make refused it:\n" + indent(built.proc.stdout + built.proc.stderr))
            continue
        made = ws.sh(capped(target.run_cmd("app")), 900)
        ran = ws.sh(capped(target.gren() + ["run", case.entry_module]), 900)
        if (made.returncode, made.stdout) != (ran.returncode, ran.stdout):
            problems.append(
                f"{name}: geng make and ./app exit {made.returncode} with {len(made.stdout)} bytes, "
                f"geng run exits {ran.returncode} with {len(ran.stdout)}:\n" + indent(ran.stderr)
            )
        elif ran.returncode != case.meta.get("exit", 0):
            problems.append(f"{name}: both exit {ran.returncode}, and the case says {case.meta.get('exit', 0)}")
        elif not ran.stdout:
            problems.append(f"{name}: printed nothing either way")
    return "\n".join(problems) or None


# Which C compiler a build runs when `GENG_CC` names none (Dgmk84): the first
# of clang, gcc and cc on PATH. Each scenario's PATH is a directory of its own
# holding `node` and a shim for each compiler named, which writes its name to a
# log and runs the real one; the build has to run the first, and only it. With
# none, the build is refused before anything is compiled.
CC_CASE = "os-exit-status"
CC_SCENARIOS = [(["clang", "gcc", "cc"], "clang"), (["gcc", "cc"], "gcc"), (["cc"], "cc"), ([], None)]


def check_cc_fallback() -> str | None:
    """`geng make` without `GENG_CC`, over `CC_SCENARIOS`. Returns the failure,
    or None."""
    target = run.TARGETS["geng-c"]
    cases = {c.name: c for c in run.load_cases(["accept"]) if c.name == CC_CASE}
    if CC_CASE not in cases:
        return f"there is no accept case {CC_CASE}"
    case = cases[CC_CASE]
    real = {"clang": str(run.devbox_bin() / "clang"), "gcc": shutil.which("gcc"), "cc": shutil.which("gcc")}
    if real["gcc"] is None:
        return "there is no gcc on PATH to stand behind the shims"
    ws = run.Workspace(target, 0, WORK / "cc-fallback")
    ws.stage(case)
    base = target.env()
    for name in ["GENG_CC", "GENG_CXX"]:
        base.pop(name, None)
    base["GENG_CFLAGS"] = ""
    problems = []
    for present, expected in CC_SCENARIOS:
        label = "+".join(present) or "none"
        bin_dir = WORK / "cc-fallback" / f"path-{label}"
        shutil.rmtree(bin_dir, ignore_errors=True)
        bin_dir.mkdir(parents=True)
        (bin_dir / "node").symlink_to(run.devbox_bin() / "node")
        log = bin_dir / "ran.log"
        for name in present:
            shim = bin_dir / name
            shim.write_text(
                f"#!/bin/sh\necho {name} >> {log}\nPATH={shlex.quote(os.environ.get('PATH', ''))}\nexport PATH\nexec {shlex.quote(real[name])} \"$@\"\n"
            )
            shim.chmod(0o755)
        (ws.dir / "app").unlink(missing_ok=True)
        env = {**base, "PATH": str(bin_dir)}
        made = subprocess.run(
            target.compile_cmd(case.entry_module, "app"), cwd=ws.dir, env=env, capture_output=True, text=True, timeout=900
        )
        ran = sorted(set(log.read_text().split())) if log.exists() else []
        if expected is None:
            if made.returncode == 0:
                problems.append(f"{label}: the build succeeded with no C compiler on PATH")
            elif "I CANNOT FIND A C COMPILER" not in made.stdout + made.stderr:
                problems.append(f"{label}: refused, but not as no compiler found:\n" + indent(made.stdout + made.stderr))
            continue
        if made.returncode != 0:
            problems.append(f"{label}: geng make refused it:\n" + indent(made.stdout + made.stderr))
        elif ran != [expected]:
            problems.append(f"{label}: ran {ran or 'nothing'}, where {expected} was expected")
        else:
            app = subprocess.run(capped([str(ws.dir / "app")]), cwd=ws.dir, capture_output=True, timeout=300)
            if app.returncode != case.meta.get("exit", 0):
                problems.append(f"{label}: ./app exits {app.returncode}, and the case says {case.meta.get('exit', 0)}")
    return "\n".join(problems) or None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-f", "--filter", help="only programs whose name contains this")
    parser.add_argument("--embed", action="store_true", help="write Geng.C.Runtime from runtime/ and stop")
    args = parser.parse_args()
    if args.embed:
        check_embedded(True)
        return 0

    programs = collect(args.filter)
    if not programs:
        print("no programs matched", file=sys.stderr)
        return 2
    unavailable = run.TARGETS["geng-c"].available()
    if unavailable:
        raise SystemExit(f"geng-c: {unavailable}")

    WORK.mkdir(parents=True, exist_ok=True)
    failures = 0
    drifted = check_embedded(False)
    if drifted:
        failures += 1
        print("[ FAIL ] " + drifted)
    unkind = check_kinds()
    if unkind:
        failures += 1
        print("[ FAIL ] " + unkind)
    if not args.filter:
        failure = prim_diff()
        if failure:
            failures += 1
            print("[ FAIL ] the primitives")
            print(indent(failure))
        failure = runtime_loop()
        if failure:
            failures += 1
            print("[ FAIL ] the scheduler's loop")
            print(indent(failure))
        else:
            print(f"[  ok  ] the scheduler's loop, under all three: {', '.join(LOOP_SCENARIOS)}, {', '.join(LOOP_STALLS)}")
        # the native host's modules against node's (m4-self-host.md §SH89)
        host = subprocess.run([sys.executable, str(REPO / "compiler" / "host-tests" / "run.py")], env={**os.environ, "PATH": run.TARGETS["geng-c"].env()["PATH"]}, capture_output=True, text=True)
        if host.returncode != 0:
            failures += 1
            print("[ FAIL ] the native host's modules against node's")
            print(indent(host.stdout + host.stderr))
        else:
            print("[  ok  ] the native host's modules against node's: " + host.stdout.strip().splitlines()[-1])
        failure = builder_limit()
        if failure:
            failures += 1
            print("[ FAIL ] a push onto a full builder")
            print(indent(failure))
        else:
            print(f"[  ok  ] a push onto a full builder, under all three: {', '.join(BUILDER_SCENARIOS)}")
    c_app = run.build_c_backend(run.TARGETS["geng-hs"], WORK / "c-backend")
    program_failures = 0
    for program in programs:
        try:
            failure = check(c_app, program)
        except subprocess.TimeoutExpired as err:
            failure = f"timed out: {err}"
        if failure:
            failures += 1
            program_failures += 1
            print(f"[ FAIL ] {program.name}")
            print(indent(failure))
        elif program.divergence:
            print(f"[ ok/d ] {program.name}  = {program.expected}  (geng-hs diverges)")
        else:
            print(f"[  ok  ] {program.name}  = {program.expected}")
    if not args.filter:
        failure = check_run()
        if failure:
            failures += 1
            print("[ FAIL ] geng run")
            print(indent(failure))
        else:
            print(f"[  ok  ] geng run agrees with geng make and ./app on {', '.join(RUN_CASES)}")
        failure = check_cc_fallback()
        if failure:
            failures += 1
            print("[ FAIL ] the C compiler without GENG_CC")
            print(indent(failure))
        else:
            print("[  ok  ] the C compiler without GENG_CC: " + ", ".join(
                f"{'+'.join(p) or 'none'} -> {e or 'refused'}" for p, e in CC_SCENARIOS))
        failure = check_nursery()
        if failure:
            failures += 1
            print("[ FAIL ] [native] nursery-mib")
            print(indent(failure))
        else:
            print("[  ok  ] [native] nursery-mib: " + ", ".join(f"{n} -> {w >> 20} MiB" for n, _, _, w in NURSERY_SCENARIOS)
                  + f"; {' and '.join(str(m) for m in NURSERY_REFUSED)} refused")
        failure = check_profile()
        if failure:
            failures += 1
            print("[ FAIL ] geng profile")
            print(indent(failure))
        failure = check_pgo()
        if failure:
            failures += 1
            print("[ FAIL ] profile-guided build")
            print(indent(failure))
        failure = check_lines()
        if failure:
            failures += 1
            print("[ FAIL ] --debug-info's line table")
            print(indent(failure))
        else:
            print(f"[  ok  ] --debug-info: every file the line table names is there, and Main.geng rows {sorted(LINE_ROWS)} have code")
        for windows in (False, True):
            name = "--symbols" + (" --platform=windows" if windows else "")
            absent = run.TARGETS["geng-c-windows"].available() if windows else None
            failure = None if absent else check_symbols(windows)
            if absent:
                print(f"[ skip ] {name}: {absent}")
            elif failure:
                failures += 1
                print(f"[ FAIL ] {name}")
                print(indent(failure))
            else:
                print(f"[  ok  ] {name}: the same program, each layout as DWARF has it, each address as the symbol table does")
    print()
    print(f"{len(programs)} programs, {len(CONFIGS)} compiles each: {len(programs) - program_failures} pass, {program_failures} fail"
          + ("" if failures == program_failures else "; the primitives, the loop or geng run FAIL"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
