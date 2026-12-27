#!/usr/bin/env python3
"""The BEAM backend's gate. `docs/m2-beam.md` §BM17.8, §BM19.

    ./harness/beam.py                  # the runtime's rules, then the link
    ./harness/beam.py -v               # show every row, not only the summary
    ./harness/beam.py --no-link        # the rules alone, in seconds
    ./harness/beam.py -f bracket       # only cases whose name contains this

`internal/beam-backend/runtime/` is the Erlang the BEAM backend's programs call: the
scheduler §E18 specifies, D375's green threads, D377's give-back, `Source` and
`main`'s endings. It is an ordinary Erlang module rather than emitted code,
which is the one place the BEAM backend is smaller than the JavaScript one
(§BM17.4).

This gate is two claims:

**It compiles clean.** `erlc +warnings_as_errors`, which is meaningful because
nothing here is generated: a warning in a hand-written runtime is a defect.

**Its rules hold.** `geng_rt_rules` is `bench/beam-survey/gt_demo.erl` turned
from a demonstration into a test -- every row states the answer it must have,
and names the corpus case that pins the same rule on JavaScript. It halts
non-zero on a row that does not hold.

`harness/beam-prim-diff` is the other half of the primitive table's claim, and
the half no one can read: `gen.js` runs the JavaScript the JS backend emits for
each primitive over a list of edge values and prints the answers, and
`check.erl` puts the same rows through `geng_prim`. The rules state the edges
in a form a reader can check by eye; this states every one of them.

`geng_core_ext_rules` does the same for `core`'s ten `erlang` extern rows,
whose implementations live in the `core` checkout under `src/Ext/` (`ffi.md`
F1). An extern never names the runtime, so these are testable with no
compiler: each is called with the `Succeed`/`Fail` pair D387 gives it, and the
row states both what it answered and whether it handed back a cancel. One of
them is a program of its own, because what it claims is the bytes on standard
output.

There is no compiler in this gate and no corpus: the runtime serves a backend
that does not exist yet, and until it does, §E18 is the only thing to hold it
to. When the backend runs the corpus, `run.py` grows a `geng-beam` target and
this gate keeps the half of the runtime that no corpus program reaches --
`Task.parallel`'s remote scheduler, the `gen_server` callback, a foreign
process crashing inside a scope.

**The link agrees with the compiler's.** `Geng.Core.Link` is
`Core/Program.hs`'s `link` ported onto `Geng.Core`, because a Geng backend
outside the Haskell binary cannot call the compiler's (§BM17.2). So every
accept case is compiled to a `passed:` stage directory, the backend's driver
is run over it, and what it reports is compared with
`harness/core-golden/link/<case>.txt`'s `== as emitted` half, which the
compiler wrote for the same program.

That comparison is only honest where the two linkers can agree. The JavaScript
link walks `Program.Backend`'s kernel edges as well as the program's own
references, and a BEAM link has no kernel to walk: on the 129 cases whose
emitted link names no kernel the two reachable sets are the same set, and the
two that name one -- `float32-single-precision` and `float-transcendentals`,
which are A9's port and `warts.md` X4's hole -- are skipped with that reason.
Two orders are normalized away, because C14's emission order is JavaScript's
problem and this linker does not compute one: the extern list and the
recursive groups are sorted on both sides.

The driver is asked for the `js` link here and not the `erlang` one, which is
what a BEAM build wants. They are different programs, and correctly so: an
`@externPure` with a `js` row and a Geng body is the row on JavaScript and the
body everywhere else (D222), and `core` has four. What is under test is the
*linker*, so both sides resolve the externs the same way; what the BEAM
compiles instead is §BM19.3's own measurement.

**A library is called from Erlang.** A `beam` build with no `main` is a
library rooted at its modules' exposed values (D399, `m2-interop.md` §EI13),
which no `run.py` case can be, so `corpus/interop/`'s cases are built here and
called by their own Erlang drivers (`run_interop`), and read by `dialyzer`,
since the checked entries D401 gives a root (§EI14) are emitted nowhere else.

Erlang comes from this repository's own devbox (`devbox.json` pins
OTP 28.5.0.6, §BM27, Dgmk117), so nothing outside the checkout is needed.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import difflib
import functools
import os
import time
import queue
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import run as harness  # noqa: E402
RUNTIME = REPO / "internal" / "beam-backend" / "runtime"
# `core`'s `erlang` extern implementations, where `ffi.md` F1 puts them:
# ordinary Erlang modules under `src/Ext/`, compiled by `erlc`. They are in the
# `core` checkout and not in this repository, and they are compiled here
# because nothing else compiles them until the backend does.
CORE_EXT = REPO / "std" / "core" / "src" / "Ext"
WORK = REPO / ".harness-work" / "beam"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"

# Each module whose `main/0` runs a set of rows and halts with the verdict.
RULES = ("geng_rt_rules", "geng_prim_rules", "geng_prim_model_rules", "geng_core_ext_rules")

# The other half of the primitive table's claim (§BM19.5): every primitive of
# a group at every combination of a list of edge values, against the
# JavaScript the JS backend emits for the same primitive.
PRIM_DIFF = HERE / "beam-prim-diff"

# What `geng_core_ext_rules:console/0` writes, byte for byte: a combining
# mark, a two-byte character, an astral-plane one, and a NUL. A Geng `String`
# is a UTF-8 binary and `Console.write` writes it through, so this is the one
# claim that cannot be made inside the node -- it is about the bytes on the
# file descriptor.
CONSOLE_BYTES = "e\u0301 caf\u00e9 \U0001f642\0\n".encode("utf-8")

# `erlc` is given these because the runtime is written by hand and read by
# hand: an unused variable or a shadowed one is a mistake in it, not noise.
# `+debug_info` so that `dialyzer` can be pointed at the same beams when D386's
# `-spec` emission arrives.
ERLC = ["+warnings_as_errors", "+debug_info"]

# The driver that reads a stage directory and links it, and the package it
# calls. It is under `harness/` and not under `internal/beam-backend/` because a Geng
# package cannot also be an application, and because this is the harness's way
# of invoking the backend until `geng make` does (D382).
BACKEND = HERE / "beam-backend"
BEAM_PKG = REPO / "internal" / "beam-backend"
WIRE_PKG = REPO / "internal" / "core-wire"

# What the compiler wrote for the same programs (D380: the second half of each
# file is the link the build emits).
LINK = HERE / "core-golden" / "link"

# Where a staged build leaves its Core, relative to the workspace.
STAGE = ".beam-stage"

# Where the backend's Erlang goes, relative to the workspace. Two checks read
# it: `run_file_attrs` reads the `.erl` it emits, and `run_build_outputs`
# compiles the same directory and builds D384's two artifacts out of it, so
# the largest program the corpus has is emitted once and asked twice.
EMIT = ".file-out"

# The generated module that carries the runtime into the compiler (D389,
# §BM24). `--embed` writes it; a plain run holds it to the Erlang beside it,
# so the generator and the check cannot disagree about what "in sync" means.
EMBEDDED = BEAM_PKG / "src" / "Geng" / "Beam" / "Runtime.geng"
BUILD = BEAM_PKG / "build"

# `dialyzer`'s own analysis of OTP, which it wants before it will look at
# anything else. These are every application the emitted Erlang, the runtime
# and `core`'s externs call -- `crypto` for `geng_core_random`'s
# `strong_rand_bytes/1`, and a missing one is an unknown function that the
# check below fails on rather than silently not checking. It takes fifteen
# seconds to build and is a cache, not a recorded artifact. The file is named
# after its applications, so that changing the list builds a new one instead
# of reusing a PLT that lacks the addition, and after the OTP it was built by
# (§BM27): `dialyzer` does notice a stale PLT and refresh it in place, but the
# refresh prints OTP's own unknown functions -- `stdlib`'s calls into
# `compiler` -- into the analysis it was asked for, which fails the check below
# on the first run after a toolchain bump.
PLT_APPS = ("erts", "kernel", "stdlib", "crypto")


@functools.cache
def plt_path() -> Path:
    otp = subprocess.run(
        [
            tool("erl"),
            "-noshell",
            "-eval",
            'R = erlang:system_info(otp_release), '
            '{ok, V} = file:read_file(filename:join([code:root_dir(), "releases", R, "OTP_VERSION"])), '
            'io:put_chars(string:trim(V)), halt().',
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    ).stdout
    return REPO / ".harness-work" / "dialyzer" / f"otp{otp}-{'-'.join(PLT_APPS)}.plt"

# The warnings `dialyzer` gives about `accept/prim-coverage` with no `-spec`
# in the question: clauses C4's decision tree emits that the program can never
# reach (§BM26.3). They are not about the specs -- they are the same with the
# specs and without them -- and they are recorded rather than fixed because
# each one is a dead clause and not a wrong answer. A move here is a change in
# what the emitter writes, and belongs in a commit that says so. 30 until
# 2026-09-23, 10 since: D442's inliner folds the literal comparisons and the
# cases of known constructors that most of them were (`m2-beam-toptier.md`
# §TT11.3). 9 since 2026-09-24: §TT18's folds exposed one comparison of two
# string literals and the case on it, and the inliner now computes that
# comparison, which takes out both and one more like them. 11 since D449
# (m2-beam-toptier.md §TT21): `Task.Context` builds a `Dict String String`, and
# the catch-all clause specialized `Dict` code leaves after D443's flat node,
# recorded already in `platform`'s and `server-collections`' cases, is reached
# twice more, in `Task.Context.toDict` and in `Dict.set` at `String`. 10 since
# D638 (m3-sweep.md §SW23): `Json.Decode`'s array decoder hands its count to
# `Array.Transient.new` and no longer to `Builder.empty`, whose `clamp` tested
# an `Array.length` against 0, the clause `Decode.geng` was named for. 11 since
# D777 (m3-closeout.md §CL18): `Json.Value.repeatsKey`'s body, which the BEAM
# compiles, folds an array of keys into a `Dict String {}`, and the catch-all
# clause D449's kind leaves is reached once more, in that `Array.foldl`. 12
# since D1018 (m4-puritty.md §VA48): the case's `Bytes fromUInt8s` row
# (Case.geng:315) reaches one more clause of D449's kind. 14 since D1031
# (m4-owned-pages.md §OP13): the case's `Bytes.Owned` row prints
# `Owned.length` with `String.fromInt` inlined, whose test for a negative
# (Case.geng:332, its clause at 333) is on a `byte_size`, which dialyzer knows
# is never below 0. 13 since 2026-11-26 (m1b-classes.md §G58): `gt`, `le`
# and `ge` are `lt` flipped, one test where `compare`'s were two, and the
# clause of the second test dialyzer found dead in `String.isDecimal`
# (String.geng:1317) is gone with it. D449's two clauses in the case moved
# lines and stayed two.
DEAD_CLAUSES = 13


def on_a_deep_stack(app: Path) -> list[str]:
    """The Geng linker `app` run for node on a worker with a 1 GiB stack, as
    `geng make` runs its backends: its reader recurses once for each level of
    the Core, and `accept/deep-else-if-chain` is 1,200 deep (m3-sweep.md
    D645)."""
    return [tool("node"), str(HERE / "core-pass" / "worker.js"), str(app)]


def tool(name: str) -> str:
    """`name` from the devbox profile, or from the path if this is not a
    devbox shell."""
    inside = DEVBOX_BIN / name
    if inside.exists():
        return str(inside)
    found = shutil.which(name)
    if found is None:
        raise SystemExit(
            f"{name} not found. It is in this repository's devbox "
            "(`devbox.json` pins OTP 28.5.0.6); run this under `devbox shell`."
        )
    return found


# THE RUNTIME, CARRIED INTO THE COMPILER (D389, `m2-beam.md` §BM24)


def carried() -> list[Path]:
    """The Erlang a BEAM build needs and no program emits.

    The runtime minus the `*_rules` modules, which are this gate's -- one
    `main/0` each over §E18's rules and D387's calling convention, called by no
    program -- and then the escript writer, which is what D384's second
    artifact is made by, and D413's checker, which a build runs over what
    `erlc` wrote. The runtime list is the same one `geng_escript.erl` leaves
    out of an archive, for the same reason.
    """
    runtime = sorted(
        p for p in RUNTIME.glob("*.erl") if not p.stem.endswith("_rules")
    )
    return runtime + BUILD_TOOLS


# The build's own four Erlang programs, carried beside the runtime and run with
# `escript`, never loaded into a program.
BUILD_TOOLS = [BUILD / "geng_escript.erl", BUILD / "geng_check.erl", BUILD / "geng_appfile.erl", BUILD / "geng_release.erl"]


def literal(text: str) -> str:
    """A Geng string literal holding `text`, on one line.

    One line and not an array of them because nobody reads this module: what a
    diff of it has to do is stay small, and a file that changed is one line
    either way.

    A printable character past ASCII (`§`, `·`) is written as itself and only a
    control character is escaped, because that is what `geng fmt` makes of the
    literal, and the module is held to being formatted (`fmt.py` check 6).
    """
    out = []
    for ch in text:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch < " " or "\x7f" <= ch <= "\x9f":
            out.append("\\u{%04X}" % ord(ch))
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def geng_name(path: Path) -> str:
    """`geng_core_ext_rules.erl` -> `gengCoreExtRules`."""
    head, *rest = path.stem.split("_")
    return head + "".join(part.capitalize() for part in rest)


def embedded() -> str:
    """The text `Geng.Beam.Runtime` must have for the Erlang beside it."""
    files = carried()
    writer, checker, app_writer, release_writer = BUILD_TOOLS
    lines = [
        "module Geng.Beam.Runtime exposing (appWriter, escriptWriter, externChecker, releaseWriter, sources)",
        "",
        "{-| The Erlang a BEAM build needs that no program emits.",
        "",
        "**This module is generated.** `./harness/beam.py --embed` writes it from",
        "`internal/beam-backend/runtime/*.erl` and `internal/beam-backend/build/*.erl`, and a",
        "plain run of that gate holds it to them, so the two cannot drift.",
        "",
        "It is carried rather than found on disk because the runtime is the backend's,",
        "the way `Generate.CoreJS.Prim`'s scheduler is the JavaScript backend's, and a",
        "compiler that had to be told where its own backend keeps its Erlang would need",
        "an install step this one does not (D389). What is *not* carried is a package's",
        "`src/Ext/*.erl`: an extern's implementation belongs to the package that declares",
        "it, where `ffi.md` F1 puts it, and a build finds it at that package's own path.",
        "",
        "@docs sources, escriptWriter, externChecker, appWriter, releaseWriter",
        "",
        "-}",
        "",
        "",
        "{-| The modules every emitted program calls, each by the file name it has to be",
        "written under for `erlc`.",
        "-}",
        "sources : Array { name : String, text : String }",
        "sources =",
    ]
    for index, path in enumerate(files[: -len(BUILD_TOOLS)]):
        head = "    [ " if index == 0 else "    , "
        lines.append(f'{head}{{ name = "{path.name}", text = {geng_name(path)} }}')
    lines += [
        "    ]",
        "",
        "",
        "{-| What writes D384's escript, which is Erlang because `escript:create/2` is",
        "(§BM22.2). A build writes it out and runs `escript` over it.",
        "-}",
        "escriptWriter : { name : String, text : String }",
        "escriptWriter =",
        f'    {{ name = "{writer.name}", text = {geng_name(writer)} }}',
        "",
        "",
        "{-| What holds each `erlang` row to a function the toolchain has, once `erlc`",
        "has written the build's modules (D413). A build writes it out and runs",
        "`escript` over it.",
        "-}",
        "externChecker : { name : String, text : String }",
        "externChecker =",
        f'    {{ name = "{checker.name}", text = {geng_name(checker)} }}',
        "",
        "",
        "{-| What writes a build's OTP application resource file, `<name>.app`, once",
        "`erlc` has written the modules, with the applications they call computed",
        "from their imports (D433). A build writes it out and runs `escript` over it.",
        "-}",
        "appWriter : { name : String, text : String }",
        "appWriter =",
        f'    {{ name = "{app_writer.name}", text = {geng_name(app_writer)} }}',
        "",
        "",
        "{-| What `geng release` assembles a release with, from a build's application:",
        "the `.rel`, the boot script, the tarball, the appup and relup from an earlier",
        "version, and the start script, with OTP's own `systools` (D437, D438).",
        "-}",
        "releaseWriter : { name : String, text : String }",
        "releaseWriter =",
        f'    {{ name = "{release_writer.name}", text = {geng_name(release_writer)} }}',
    ]
    for path in files:
        lines += [
            "",
            "",
            f"{geng_name(path)} : String",
            f"{geng_name(path)} =",
            "    " + literal(path.read_text(encoding="utf-8")),
        ]
    return "\n".join(lines) + "\n"


def run_embedded(write: bool) -> int:
    """`Geng.Beam.Runtime` against the Erlang it carries."""
    want = embedded()
    if write:
        EMBEDDED.write_text(want, encoding="utf-8")
        print(f"embed: {EMBEDDED.relative_to(REPO)} written from {len(carried())} files")
        return 0
    have = EMBEDDED.read_text(encoding="utf-8") if EMBEDDED.exists() else ""
    if have == want:
        print(f"ok   the carried runtime: {len(carried())} files, as the compiler has them")
        return 0
    print(
        f"FAIL the carried runtime has drifted from {RUNTIME.relative_to(REPO)}: "
        "run ./harness/beam.py --embed"
    )
    return 1


def compile_runtime(verbose: bool) -> None:
    sources = sorted(RUNTIME.glob("*.erl")) + sorted(CORE_EXT.glob("*.erl"))
    if not sources:
        raise SystemExit(f"no Erlang in {RUNTIME}")
    WORK.mkdir(parents=True, exist_ok=True)
    for beam in WORK.glob("*.beam"):
        beam.unlink()
    # Every build emits `geng_limits` with its own T (D609); the rules run
    # under the least, which is what a program with no long literal pattern
    # has.
    limits = WORK / "geng_limits.erl"
    limits.write_text(
        "-module(geng_limits).\n-export([str_parts_from/0, arr_tree_from/0]).\n"
        "-spec str_parts_from() -> pos_integer().\nstr_parts_from() -> 64.\n"
        "-spec arr_tree_from() -> pos_integer().\narr_tree_from() -> 64.\n"
    )
    sources.append(limits)
    cmd = [tool("erlc"), *ERLC, "-o", str(WORK), *[str(s) for s in sources]]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if verbose or proc.returncode != 0:
        sys.stdout.write(proc.stdout)
        sys.stdout.write(proc.stderr)
    if proc.returncode != 0:
        raise SystemExit(f"erlc refused {len(sources)} files")
    print(f"erlc: {len(sources)} modules, no warnings")


def run_rules(module: str, verbose: bool) -> int:
    cmd = [tool("erl"), "-noshell", "-pa", str(WORK), "-s", module, "main"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    out = proc.stdout + proc.stderr
    if verbose or proc.returncode != 0:
        sys.stdout.write(out)
    else:
        # The rows that did not hold, and the summary line.
        for line in out.splitlines():
            if line.startswith("FAIL") or " rows: " in line:
                print(f"{module}: {line}" if " rows: " in line else line)
    return proc.returncode


def run_console(verbose: bool) -> int:
    """`Console.write` writes a Geng `String` through byte for byte.

    The claim is about a file descriptor, so it is made by a program of its
    own whose whole standard output is the string. A `latin1` device -- which
    is what the locale gives where `LANG` is unset -- would decode the binary
    and re-encode it, and the astral-plane character would not survive.
    """
    cmd = [tool("erl"), "-noshell", "-pa", str(WORK), "-s", "geng_core_ext_rules", "console"]
    proc = subprocess.run(cmd, capture_output=True, timeout=300)
    if proc.stdout == CONSOLE_BYTES:
        print("ok   Console.write puts a UTF-8 binary on stdout byte for byte")
        return 0
    print("FAIL Console.write did not write the bytes it was given")
    print(f"     wanted {CONSOLE_BYTES!r}")
    print(f"     got    {proc.stdout!r}")
    if verbose:
        sys.stdout.write(proc.stderr.decode("utf-8", "replace"))
    return 1


def tty_run(program: Path, args: list[str], env: dict[str, str], size: tuple[int, int] | None, out_tty: bool, err_tty: bool) -> tuple[int, str, str]:
    """`program` run with its standard output and standard error each a
    pseudo-terminal or a pipe, the terminal `size` (columns, rows) or never
    sized: its status, and what each stream carried, `\\r\\n` made `\\n`."""
    import fcntl
    import pty
    import struct
    import termios

    master, slave = pty.openpty()
    if size is not None:
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", size[1], size[0], 0, 0))
    proc = subprocess.Popen(
        [str(program), *args],
        cwd=program.parent,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=slave if out_tty else subprocess.PIPE,
        stderr=slave if err_tty else subprocess.PIPE,
    )
    os.close(slave)
    chunks = []
    while True:
        try:
            chunk = os.read(master, 65536)
        except OSError:
            break
        if not chunk:
            break
        chunks.append(chunk)
    os.close(master)
    out, err = proc.communicate(timeout=300)
    on_tty = b"".join(chunks).decode("utf-8", "replace").replace("\r\n", "\n")
    return (
        proc.returncode,
        on_tty if out_tty else out.decode("utf-8", "replace"),
        on_tty if err_tty else err.decode("utf-8", "replace"),
    )


def run_terminal(verbose: bool) -> int:
    """`Beam.standardOutputTerminal` and `standardErrorTerminal` on a terminal,
    and `argparse-beam`'s runner by them (releasing.md §RL22.24, Dgmk98).

    `corpus/interop/platform-terminal` holds the answers with both streams
    pipes, which is all a corpus case can be; here the same program runs under
    a pseudo-terminal of 100 by 30, with one stream a pipe and the other the
    terminal, and on a terminal nobody sized, which says 0 by 0 as on `os`.
    Then `std/argparse/examples/beam-no-subcommand`'s escript: help coloured
    and wrapped to a 30-column terminal, plain with `NO_COLOR` or through a
    pipe, an error on standard error only when it is the terminal, and a
    `Failure`'s status.
    """
    target = harness.TARGETS["geng-beam"]
    missing = target.available()
    if missing:
        print(f"skip terminal: {missing}")
        return 0
    env = target.env()
    env.pop("NO_COLOR", None)
    env["TERM"] = "xterm"
    root = WORK / "terminal"
    shutil.rmtree(root, ignore_errors=True)
    built = {}
    for name, source in [
        ("probe", INTEROP / "platform-terminal"),
        ("greet", REPO / "std" / "argparse" / "examples" / "beam-no-subcommand"),
    ]:
        work = root / name
        shutil.copytree(source / "src", work / "src")
        manifest = source / "geng.toml"
        if manifest.exists():
            shutil.copyfile(manifest, work / "geng.toml")
        else:
            (work / "geng.toml").write_text(
                '[application]\ngeng = "0.1.0 <= v"\nruntime = "beam"\ntarget = "beam"\nsource-directories = ["src"]\n\n[dependencies]\n'
            )
        made = subprocess.run(target.gren() + ["make", "Main", "--output=app"], cwd=work, env=env, capture_output=True, text=True, timeout=900)
        if made.returncode != 0:
            print(f"FAIL terminal: {name} did not build:\n" + made.stdout + made.stderr)
            return 1
        built[name] = work / "app"

    probe, greet = built["probe"], built["greet"]
    sized = (100, 30)
    wrapped = (30, 20)
    rows = [
        ("both streams a terminal", tty_run(probe, [], env, sized, True, True), 0, "out: a terminal, 100 by 30\nerr: a terminal, 100 by 30\n", None),
        ("standard output a pipe", tty_run(probe, [], env, sized, False, True), 0, "out: not a terminal\nerr: a terminal, 100 by 30\n", None),
        ("standard error a pipe", tty_run(probe, [], env, sized, True, False), 0, "out: a terminal, 100 by 30\nerr: not a terminal\n", None),
        ("a terminal nobody sized", tty_run(probe, [], env, None, True, True), 0, "out: a terminal, 0 by 0\nerr: a terminal, 0 by 0\n", None),
    ]
    failed = 0
    for title, (status, out, err), want_status, want_out, _ in rows:
        if status != want_status or out != want_out:
            failed += 1
            print(f"FAIL terminal: {title}: status {status}, output {out!r}, wanted {want_out!r}")
        elif verbose:
            print(f"ok   terminal: {title}")

    esc = "\x1b["
    checks = []
    status, out, _ = tty_run(greet, ["--help"], env, wrapped, True, True)
    checks.append(("help on a terminal is coloured", status == 0 and esc in out, out))
    checks.append(("and wrapped to its 30 columns", status == 0 and all(len(re.sub(r"\x1b\[[0-9;]*m", "", l)) <= 30 for l in out.splitlines()) and "You can customize this command with the following flags:" not in out, out))
    status, out, _ = tty_run(greet, ["--help"], {**env, "NO_COLOR": "1"}, wrapped, True, True)
    checks.append(("NO_COLOR takes the colour out", status == 0 and esc not in out and "<name>" in out, out))
    status, out, _ = tty_run(greet, ["--help"], env, wrapped, False, True)
    checks.append(("help through a pipe is plain, at 80 columns", status == 0 and esc not in out and "You can customize this command with the following flags:" in out, out))
    status, out, err = tty_run(greet, ["--bad", "World"], env, wrapped, True, False)
    checks.append(("an unknown flag: status 1, plain on standard error", status == 1 and out == "" and esc not in err and "--bad" in err, out + err))
    status, out, err = tty_run(greet, ["--bad", "World"], env, wrapped, False, True)
    checks.append(("and coloured when standard error is the terminal", status == 1 and out == "" and esc in err, out + err))
    status, out, err = tty_run(greet, ["nobody"], env, sized, True, False)
    checks.append(("a Failure's message and status", status == 3 and err == "There is nobody to greet.\n", out + err))
    status, out, err = tty_run(greet, ["--loud", "World"], env, sized, True, False)
    checks.append(("a command's own output", status == 0 and out == "HELLO, WORLD!\n" and err == "", out + err))
    for title, ok, got in checks:
        if not ok:
            failed += 1
            print(f"FAIL terminal: {title}:\n" + got)
        elif verbose:
            print(f"ok   terminal: {title}")
    if failed == 0:
        print(f"ok   {len(rows) + len(checks)} terminal checks: the beam package's answers and argparse-beam's runner by them")
    return 1 if failed else 0


def run_prim_diff(verbose: bool) -> int:
    """`geng_prim` against the JavaScript, primitive by primitive (§BM19.5).

    `gen.js` prints the table and `check.erl` reads it: nothing is committed
    between the two. The numeric groups' JavaScript is the compiler's own,
    written by `GENG_DUMP_PRIM_JS` from a build of `accept/prim-coverage`
    (review-2026-11-21 §8.4), so a change to `Generate/CoreJS/Prim.hs` is
    what the BEAM's primitives are held to, not a transcription of it.
    `harness/beam-prim-diff/README.md` says what that buys and what it cannot
    catch.
    """
    dumped = harness.dump_prim_js(WORK / "prim-js")
    if isinstance(dumped, str):
        print("FAIL beam-prim-diff: " + dumped)
        return 1
    table = WORK / "prim-diff.tsv"
    gen = subprocess.run(
        [tool("node"), str(PRIM_DIFF / "gen.js"), str(dumped)], capture_output=True, text=True, timeout=300
    )
    if gen.returncode != 0:
        sys.stdout.write(gen.stderr)
        print("FAIL beam-prim-diff: node would not run gen.js")
        return 1
    table.write_text(gen.stdout)
    check = subprocess.run(
        [tool("erlc"), *ERLC, "-o", str(WORK), str(PRIM_DIFF / "check.erl")],
        capture_output=True,
        text=True,
    )
    if check.returncode != 0:
        sys.stdout.write(check.stdout + check.stderr)
        return 1
    proc = subprocess.run(
        [tool("erl"), "-noshell", "-pa", str(WORK), "-run", "check", "main", str(table)],
        capture_output=True,
        text=True,
        timeout=900,
    )
    out = proc.stdout + proc.stderr
    if verbose or proc.returncode != 0:
        sys.stdout.write(out)
    else:
        for line in out.splitlines():
            if " rows over " in line:
                print(f"beam-prim-diff: {line}")
    return proc.returncode


# ---------------------------------------------------------------------------
# the link (§BM19.3)


def build_backend() -> Path:
    """`harness/beam-backend/Main.geng`, compiled against `internal/beam-backend`.

    `run.py`'s, because `geng-beam` builds the same program for the same
    reason and two copies of the incantation would drift.
    """
    return harness.build_beam_backend(harness.TARGETS["geng-hs"], WORK / "backend")


def emitted_half(case: str) -> str | None:
    """The `== as emitted` half of a case's link golden, or None if there is
    no golden for it."""
    path = LINK / f"{case}.txt"
    if not path.exists():
        return None
    text = path.read_text()
    marker = "== as emitted\n"
    if marker not in text:
        return None
    return text.split(marker, 1)[1]


def comparable(half: str) -> tuple[bool, str]:
    """Whether the two linkers can agree on this program, and why not."""
    kernels = re.search(r"^kernels (\d+)$", half, re.M)
    if kernels is not None and kernels.group(1) != "0":
        return False, "its emitted link names a kernel module (A9, warts.md X4)"
    return True, ""


def normalize_report(text: str) -> list[str]:
    """The report with the two orders this linker does not compute sorted away.

    The extern list is C14's emission order on the compiler's side, and the
    recursive groups come out of the same pass; here they are the order the
    stage directory's files happened to be read in. §BM17.2 is why there is no
    order to compare: Erlang functions may be defined in any order.
    """
    lines = [line for line in text.rstrip("\n").split("\n")]
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        head = line.split(" ")[0]
        if head in ("externs", "recursive-groups"):
            block = []
            while i < len(lines) and lines[i].startswith("  "):
                # A group is `a, b, c`, and which member the compiler writes
                # first is its own order too.
                members = sorted(m.strip() for m in lines[i].strip().split(","))
                block.append("  " + ", ".join(members))
                i += 1
            out.extend(sorted(block))
    return out


def link_one(ws, app: Path, case, timeout: int) -> tuple[str, str | None]:
    """A case compiled to a stage directory and linked in Geng.

    Answers the case's name and what went wrong, or None if the two linkers
    agree.
    """
    golden = emitted_half(case.name)
    if golden is None:
        return case.name, "skip: no link golden"
    ok, why = comparable(golden)
    if not ok:
        return case.name, f"skip: {why}"

    ws.stage(case)
    stage_dir = ws.dir / STAGE / "passed"
    shutil.rmtree(ws.dir / STAGE, ignore_errors=True)
    # Every pass, as the golden's build names them: `geng-hs` is `js`, whose
    # default leaves `inline` out since D487.
    built = ws.sh(
        ws.target.compile_cmd(case.entry_module, "app"),
        timeout,
        {"GENG_STAGE_WRITE": f"passed:{STAGE}/passed", "GENG_CORE_PASSES": harness.ALL_PASSES},
    )
    if built.returncode != 0:
        return case.name, "did not compile to a stage:\n" + harness.normalize(
            built.stderr + "\n" + built.stdout
        )

    got = subprocess.run(
        on_a_deep_stack(app) + [str(stage_dir), "--language=js"],
        env=ws.target.env(),
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if got.returncode != 0:
        return case.name, f"the backend exited {got.returncode}:\n{got.stderr}"

    link, _, _ = got.stdout.partition("\nprims ")
    mine = normalize_report(link)
    theirs = normalize_report(golden)
    if mine == theirs:
        return case.name, None
    diff = [
        f"    - {a}" if a else "" for a in theirs if a not in mine
    ] + [f"    + {b}" for b in mine if b not in theirs]
    return case.name, "the two linkers disagree:\n" + "\n".join(diff)


def reached_prims(text: str) -> list[str]:
    """The names under `reached` in the half of a `GENG_DUMP_PRIMS` file the
    build emits (D380)."""
    if "== as emitted\n" in text:
        text = text.split("== as emitted\n", 1)[1]
    names: list[str] = []
    section = ""
    for line in text.splitlines():
        if not line.startswith("  "):
            section = line.split(" ")[0]
        elif section == "reached":
            names.append(line.strip())
    return sorted(names)


def run_prim_table(app: Path, verbose: bool) -> int:
    """`Geng.Core.Prim` against `Core.Prim.allPrims`, on one program.

    `EPrim.op` is an index into the fork's `allPrims` and the schema says the
    list is append-only, because inserting into the middle silently
    reinterprets every module ever serialized. Nothing outside the compiler
    needed the name behind the number until a backend did, so
    `Geng.Core.Prim` is that list written out in Geng -- and this is what holds
    it to the original.

    One case does it. The compiler writes which primitives a linked program
    reaches from its own table, by name; the backend answers the same question
    about the same program by looking each `EPrim`'s code up in the Geng table.
    `accept/prim-coverage` reaches every live primitive but the seven `core`
    declares nowhere reachable (D337, its `prims-unreachable` list), so those
    two lists being equal pins **164** names to their exact codes, and a name
    one row out of place is two disagreements rather than none. The seven, and
    the eight with no type at all that no program outside `core` can reach, are
    pinned by the table's length, which `Geng.Core.Wire` already refuses a code
    past.

    It costs two compiles of one case rather than one, because the two things
    being compared come from different builds: `GENG_DUMP_PRIMS` is written
    where the backend emits, and a build that stops at a stage never gets
    there.
    """
    target = harness.TARGETS["geng-hs"]
    cases = [c for c in harness.load_cases(["accept"]) if c.name == "prim-coverage"]
    if not cases:
        print("FAIL the prim table: there is no accept/prim-coverage to ask")
        return 1
    case = cases[0]
    ws = harness.Workspace(target, 0, WORK / "prims")
    ws.stage(case)

    shutil.rmtree(ws.dir / STAGE, ignore_errors=True)
    staged = ws.sh(
        target.compile_cmd(case.entry_module, "app"),
        900,
        {"GENG_STAGE_WRITE": f"passed:{STAGE}/passed"},
    )
    dump = ws.dir / "prims.txt"
    emitted = ws.sh(target.compile_cmd(case.entry_module, "app"), 900, {"GENG_DUMP_PRIMS": str(dump)})
    if staged.returncode != 0 or emitted.returncode != 0:
        print("FAIL the prim table: accept/prim-coverage did not compile")
        return 1

    got = subprocess.run(
        on_a_deep_stack(app) + [str(ws.dir / STAGE / "passed"), "--language=js"],
        env=target.env(),
        capture_output=True,
        text=True,
        timeout=900,
    )
    if got.returncode != 0:
        print(f"FAIL the prim table: the backend exited {got.returncode}\n{got.stderr}")
        return 1

    _, _, section = got.stdout.partition("\nprims ")
    ours = sorted(line.strip() for line in section.splitlines() if line.startswith("  "))
    theirs = reached_prims(dump.read_text())
    code = run_file_attrs(app, ws, ws.dir / STAGE / "passed", verbose)
    code |= run_build_outputs(verbose)
    code |= run_dialyzer(verbose)
    if ours == theirs:
        print(f"ok   the prim table: {len(ours)} names, each at the code the compiler gave it")
        return code
    print("FAIL Geng.Core.Prim disagrees with Core.Prim.allPrims:")
    for name in ours:
        if name not in theirs:
            print(f"     + {name} (the Geng table's)")
    for name in theirs:
        if name not in ours:
            print(f"     - {name} (the compiler's)")
    return 1


# A `-file` attribute, as `Geng.Beam.Emit` writes one.
FILE_ATTR = re.compile(r'^-file\("([^"]+)", (\d+)\)\.$')

# Where a package's sources are, so that the row an attribute points at can be
# looked at. The attribute names a package and a module and not a path, which
# is C5's rule (`m2-beam.md` §BM21.1), so this is the other half of the map --
# and it is here rather than in the backend because it is *this checkout's*
# answer and not a property of the program.
SOURCE_ROOTS = {
    "core": REPO / "std" / "core" / "src",
    "node": REPO / "std" / "node" / "src",
    "crypto": REPO / "std" / "crypto" / "src",
    "protobuf": REPO / "std" / "protobuf" / "src",
    "web-streams": REPO / "std" / "web-streams" / "src",
    "url": REPO / "std" / "url" / "src",
    "log": REPO / "std" / "log" / "src",
}


def run_file_attrs(app: Path, ws, stage: Path, verbose: bool) -> int:
    """Every emitted form carries a `-file` attribute, and it points at a real
    Geng row (`m2-beam.md` §BM21).

    The same staged program `run_prim_table` just compiled, asked for Erlang
    instead of a report. `accept/prim-coverage` is the largest program the
    corpus has -- 39 modules, every emission path a corpus case reaches -- so
    one emit covers both halves of `definition` and both of `externDefinition`.

    Three claims, and the third is the one that needs this checkout: the file
    the attribute names exists, and the row the *head* lands on is a line of
    it. A lost span table, a file id resolved against the wrong module, or an
    off-by-a-thousand would all show here; the drift inside a long form would
    not, and §BM21.3 measures that instead of pinning it.
    """
    out = ws.dir / EMIT
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    got = subprocess.run(
        on_a_deep_stack(app) + [str(stage), f"--emit={out}"],
        env=harness.TARGETS["geng-hs"].env(),
        capture_output=True,
        text=True,
        timeout=900,
    )
    if got.returncode != 0:
        print(f"FAIL the -file attributes: the backend exited {got.returncode}\n{got.stderr}")
        return 1

    sources: dict[str, list[str] | None] = {}

    def rows(name: str) -> list[str] | None:
        if name not in sources:
            sources[name] = None
            if name.startswith("app/"):
                path = ws.dir / "src" / name[len("app/") :]
            else:
                path = None
                for package, root in SOURCE_ROOTS.items():
                    if name.startswith(package + "/"):
                        path = root / name[len(package) + 1 :]
                        break
            if path is not None and path.is_file():
                sources[name] = path.read_text().split("\n")
        return sources[name]

    forms = 0
    problems: list[str] = []
    for module in sorted(out.glob("*.erl")):
        # `geng_main` and `geng_limits` (D609) are the emitted modules with no
        # Geng source behind them.
        if module.name in ("geng_main.erl", "geng_limits.erl"):
            continue
        lines = module.read_text().split("\n")
        index = 0
        while index < len(lines):
            if not lines[index].strip():
                index += 1
                continue
            # The preamble -- `-module`, two `-compile`s, `-export`, and the
            # `-export_type` and `-type`s §BM26 added -- is the one block that
            # is not a form.
            if lines[index].startswith("-module("):
                while index < len(lines) and lines[index].strip():
                    index += 1
                continue
            attr = FILE_ATTR.match(lines[index])
            if attr is None:
                problems.append(f"{module.name}: a form with no -file: {lines[index][:60]}")
                while index < len(lines) and lines[index].strip():
                    index += 1
                continue
            forms += 1
            # A form carrying a `-spec` has it between the attribute and the
            # head, and the attribute is written one row earlier to pay for
            # it (§BM26.2), so the head is the attribute plus the lines in
            # between -- and it has to land on the row it did before specs,
            # which is what this goes on to hold it to.
            between = 1 if index + 1 < len(lines) and lines[index + 1].startswith("-spec ") else 0
            name, head = attr.group(1), int(attr.group(2)) + 1 + between
            source = rows(name)
            if source is None:
                problems.append(f"{module.name}: -file names {name}, which is not a file here")
            elif not (1 <= head <= len(source) and source[head - 1].strip()):
                problems.append(f"{module.name}: {name}:{head} is not a line of it")
            index += 1
            while index < len(lines) and lines[index].strip():
                index += 1

    if problems:
        print(f"FAIL the -file attributes, on {len(problems)} of {forms} form(s):")
        for problem in problems[:10]:
            print(f"     {problem}")
        return 1
    if verbose:
        for name in sorted(sources):
            print(f"ok   -file {name}")
    print(f"ok   the -file attributes: {forms} forms over {len(sources)} Geng sources")
    return 0


def run_release(verbose: bool) -> int:
    """D437, D438 · `geng release`, and an upgrade of a running node with what it
    made (`m2-otp-app.md` §OA12).

    `corpus/interop/otp-tree`'s sources, as an application named `tree` with its
    tree (D436): released at 0.1.0, the release directory copied as a
    deployment and started with its own `bin/tree daemon`, then released at
    0.2.0 into the same directory, which writes the appup and relup, and the
    running deployment upgraded with `bin/tree upgrade 0.2.0`. The server the
    tree owns is the same process after the upgrade, with the state it had,
    which the new build read as its own (D452, D458, `m2-beam-toptier.md`
    §TT28), and `release_handler` has 0.2.0 permanent and 0.1.0 old. The node
    gets a name of its own in `vm.args`, which a later release keeps.
    `bench/upgrade/release.sh` is the upgrade that changes code and types.
    """
    target = harness.TARGETS["geng-beam"]
    missing = target.available()
    if missing:
        print(f"skip the release: {missing}")
        return 0
    cases = [c for c in harness.load_cases(["interop"]) if c.name == "otp-tree"]
    if not cases:
        print("FAIL the release: there is no interop/otp-tree to release")
        return 1
    case = cases[0]
    ws = harness.Workspace(target, 0, WORK / "release")
    ws.stage(case)
    rel = ws.dir / "rel"
    deploy = ws.dir / "deploy"
    for d in (rel, deploy):
        if d.exists():
            subprocess.run(["chmod", "-R", "u+w", str(d)], check=False)
            shutil.rmtree(d)
    node = f"gengtree{os.getpid()}"
    script = deploy / "bin" / "tree"

    def release(version: str) -> str | None:
        ws.target.write_manifest(ws.dir, application={**case.application, "name": "tree", "version": version})
        made = ws.sh(ws.target.gren() + ["release", "Tree", "--output=rel"], 900)
        if made.returncode != 0:
            return f"geng release {version} was refused:\n" + harness.normalize(made.stderr + made.stdout)
        return None

    def cmd(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(script), *args], capture_output=True, text=True, timeout=120)

    problem = release("0.1.0")
    if problem:
        print(f"FAIL the release: {problem}")
        return 1
    (rel / "releases" / "0.1.0" / "vm.args").write_text(f"-sname {node}\n")
    shutil.copytree(rel, deploy, symlinks=True)
    started = cmd("daemon")
    rows: list[tuple[str, str]] = []
    try:
        for _ in range(100):
            if cmd("ping").stdout.strip() == "pong":
                break
            time.sleep(0.1)
        rows.append(("0.1.0: add 5, get", cmd("eval", "{gen_server:call(store, {add, 5}), gen_server:call(store, get)}.").stdout.strip()))
        before = cmd("eval", "whereis(store).").stdout.strip()
        (rel / "releases" / "0.2.0").mkdir(parents=True, exist_ok=True)
        (rel / "releases" / "0.2.0" / "vm.args").write_text(f"-sname {node}\n")
        problem = release("0.2.0")
        if problem:
            print(f"FAIL the release: {problem}")
            return 1
        shutil.copy2(rel / "releases" / "tree-0.2.0.tar.gz", deploy / "releases" / "tree-0.2.0.tar.gz")
        rows.append(("upgrade 0.2.0", cmd("upgrade", "0.2.0").stdout.strip()))
        after = cmd("eval", "whereis(store).").stdout.strip()
        rows.append(("the store after it: the same process, get", f"{after == before}, " + cmd("eval", "gen_server:call(store, get).").stdout.strip()))
        rows.append(("releases", cmd("eval", "[{V, S} || {_, V, _, S} <- release_handler:which_releases()].").stdout.strip()))
    finally:
        cmd("stop")
        for _ in range(100):
            if cmd("ping").returncode != 0:
                break
            time.sleep(0.1)
    rows.append(("after stop, ping answers", "nothing" if cmd("ping").returncode != 0 else "pong"))
    want = [
        ("0.1.0: add 5, get", "{5,5}"),
        ("upgrade 0.2.0", '"0.2.0"'),
        ("the store after it: the same process, get", "True, 5"),
        ("releases", '[{"0.2.0",permanent},{"0.1.0",old}]'),
        ("after stop, ping answers", "nothing"),
    ]
    if rows != want or started.returncode != 0:
        print("FAIL the release: geng release and an upgrade with it are not what D437 and D438 say")
        for (name, got), (_, expect) in zip(rows, want):
            print(f"     {name}: {got!r}, want {expect!r}")
        return 1
    print("ok   geng release: a release, a running deployment upgraded from 0.1.0 to 0.2.0 in place, its server's state kept")
    return 0


def run_build_outputs(verbose: bool) -> int:
    """D384's two build outputs and `geng run`, and that they are one program
    (§BM22, §BM24, §BM25).

    A BEAM build writes a directory of `.beam` files and an escript beside it,
    because neither is derivable from the other: the directory is what a
    release, an `erl -pa` and a `gen_server` host load modules out of, and the
    escript is the single file a user is handed. `run.py`'s `geng-beam` runs
    the escript on every corpus case, so the escript is gated 152 times a run
    and the directory is gated by nothing -- `geng_main:main/0`, the entry the
    directory has and the escript does not, would rot unwatched.

    So this builds one program with **`geng make`**, the way a person would,
    and runs it three ways: the escript from a directory holding nothing but
    itself, `erl -pa` over the `<output>.otp/ebin` the same build left, and
    **`geng run`**, which builds the same program again into `.geng/` and runs
    the escript it wrote. Same bytes, same status, all three.
    `accept/prim-coverage`, the largest program the corpus has.

    `geng run` is here because §BM25 made it a `beam` build, and because what
    it prints is a claim of its own: its compile is headless, so the bytes on
    standard output are the *program's* and nothing else -- a build that
    started reporting progress there would be caught by this and by nothing in
    `run.py`, which builds and runs in two steps.

    It is `geng make` and not this gate's own assembly since §BM24, because
    both artifacts are the compiler's now: what is worth watching is what the
    compiler writes, and a directory this file assembled is a directory no
    user has. The archive carrying the runtime is the other half of the claim,
    and running the escript with nothing on the code path is what states it.
    """
    target = harness.TARGETS["geng-beam"]
    missing = target.available()
    if missing:
        print(f"skip the build outputs: {missing}")
        return 0

    cases = [c for c in harness.load_cases(["accept"]) if c.name == "prim-coverage"]
    if not cases:
        print("FAIL the build outputs: there is no accept/prim-coverage to build")
        return 1
    case = cases[0]

    ws = harness.Workspace(target, 0, WORK / "outputs")
    ws.stage(case)
    built = ws.compile(case.entry_module, "prim-coverage", 900)
    if built.proc.returncode != 0:
        print(f"FAIL the build outputs: geng make refused prim-coverage{built.where}")
        sys.stdout.write(harness.normalize(built.proc.stderr + built.proc.stdout))
        return 1

    escript = ws.dir / "prim-coverage"
    otp = ws.dir / "prim-coverage.otp"
    ebin = otp / "ebin"
    if not escript.exists() or not ebin.is_dir():
        print("FAIL the build outputs: a build left one of the two artifacts out")
        return 1
    problem = application_problem(otp, "prim_coverage", "main")
    if problem:
        print(f"FAIL the build outputs: {problem}")
        return 1

    # A directory holding nothing but the escript, which is the claim that
    # makes it an artifact rather than a shortcut for the directory beside it.
    alone = WORK / "escript-alone"
    shutil.rmtree(alone, ignore_errors=True)
    alone.mkdir(parents=True)
    shutil.copy2(escript, alone / escript.name)

    script = subprocess.run(
        ["./" + escript.name],
        cwd=alone,
        env=target.env(),
        capture_output=True,
        timeout=900,
    )
    loaded = subprocess.run(
        [tool("erl"), "-noshell", "-pa", str(ebin), "-s", "geng_main", "main"],
        cwd=ws.dir,
        capture_output=True,
        timeout=900,
    )
    # One command that builds and runs, which is what a person reaches for
    # before there is anything to hand anyone (§BM25). It writes its own
    # program under `.geng/`, so it shares nothing with the two artifacts
    # above but the source.
    ran = ws.sh(target.gren() + ["run", case.entry_module], 900)

    ways = {
        "the escript": (script.returncode, script.stdout.decode("utf-8", "replace")),
        "the directory": (loaded.returncode, loaded.stdout.decode("utf-8", "replace")),
        "geng run": (ran.returncode, ran.stdout),
    }
    statuses = {name: status for name, (status, _) in ways.items()}
    if len(set(statuses.values())) != 1:
        print("FAIL the build outputs: the three ways of running it exited differently")
        for name, status in statuses.items():
            print(f"     {name:14} {status}")
        if verbose:
            sys.stdout.write(script.stderr.decode("utf-8", "replace"))
            sys.stdout.write(loaded.stderr.decode("utf-8", "replace"))
            sys.stdout.write(ran.stderr)
        return 1
    if len({text for _, text in ways.values()}) != 1:
        print("FAIL the build outputs: the three ways of running it print different bytes")
        for name, (_, text) in ways.items():
            print(f"     {name:14} {len(text)} bytes")
        if verbose:
            sys.stdout.write(ran.stderr)
        return 1
    if not script.stdout:
        print("FAIL the build outputs: prim-coverage printed nothing any way")
        return 1

    modules = len(list(ebin.glob("*.beam")))
    size = escript.stat().st_size
    print(
        f"ok   D384's build outputs and geng run agree on prim-coverage: "
        f"{modules} modules, a {size // 1024} KB escript that runs with "
        f"nothing on the code path"
    )
    return refused_keeps_last(ws, case, otp, escript)


def application_problem(otp: Path, name: str, start: str, tree: str | None = None) -> str | None:
    """D433 · what is wrong with the OTP application a build left in `otp`, or
    None: its `ebin/<name>.app` names every module `ebin` holds and nothing
    else, the applications it needs begin with `kernel` and `stdlib`, it
    starts through `geng_app` with `start` (D434) and the manifest's
    supervision tree, `tree`, if it names one (D436), and carries the build's
    identity, a 32-character digest (D440, `geng_nodes`); `src/` holds every module's
    Erlang, the rows' under `src/ext`; and `rebar.config` is there, so that
    `rebar3` and `mix` take the directory as it is (`m2-otp-app.md` §OA8).
    """
    app = otp / "ebin" / f"{name}.app"
    if not app.exists():
        return f"it wrote no ebin/{name}.app"
    want = "library" if start == "library" else "{main,geng_main}"
    probe = subprocess.run(
        [tool("erl"), "-noshell", "-eval",
         f'{{ok, [{{application, {name}, K}}]}} = file:consult("{app}"), '
         f'M = lists:sort([list_to_atom(filename:basename(F, ".beam")) || F <- filelib:wildcard("{otp}/ebin/*.beam")]), '
         f'S = lists:sort([list_to_atom(filename:basename(F, ".erl")) || F <- filelib:wildcard("{otp}/src/*.erl") ++ filelib:wildcard("{otp}/src/ext/*.erl")]), '
         'Env = proplists:get_value(env, K), '
         'io:format("~0p~n", [{lists:sort(proplists:get_value(modules, K)) =:= M, S =:= M, '
         'lists:prefix([kernel, stdlib], proplists:get_value(applications, K)), '
         'proplists:get_value(mod, K), '
         '[proplists:get_value(geng_start, Env), proplists:get_value(geng_supervisor, Env), '
         'byte_size(proplists:get_value(geng_build, Env))]}]), halt().'],
        capture_output=True, text=True, timeout=120,
    )
    got = probe.stdout.strip()
    erl_tree = "none" if tree is None else "{app@" + tree.replace(".", "@") + ",geng_supervisor}"
    expect = f"{{true,true,true,{{geng_app,[]}},[{want},{erl_tree},32]}}"
    if got != expect:
        return f"its {name}.app is not what D433 says: {got or probe.stderr.strip()} where {expect} is right"
    if not (otp / "rebar.config").exists():
        return "it wrote no rebar.config"
    return None


def refused_keeps_last(ws, case, otp: Path, escript: Path) -> int:
    """A build the compiler refuses leaves the last good one as it was
    (`m2-interop.md` §EI18): every module and the escript byte for byte, and
    no `geng-build/` scratch. Before §EI18 the modules were cleared before the
    compiler ran, so a type error cost the program a person already had.
    """
    def snapshot() -> dict[str, bytes]:
        files = {
            str(p.relative_to(otp)): p.read_bytes()
            for p in otp.rglob("*")
            if p.is_file() and "geng-build" not in p.relative_to(otp).parts
        }
        files["<escript>"] = escript.read_bytes()
        return files

    before = snapshot()
    source = ws.dir / "src" / (case.entry_module.replace(".", "/") + ".geng")
    original = source.read_text()
    try:
        source.write_text(original + "\n\nrefusedOnPurpose : Int\nrefusedOnPurpose =\n    \"not an Int\"\n")
        refused = ws.compile(case.entry_module, "prim-coverage", 900)
    finally:
        source.write_text(original)
    if refused.proc.returncode == 0:
        print("FAIL a refused build: geng make accepted a String where an Int is declared")
        return 1
    problems = []
    if (otp / "geng-build").exists():
        problems.append("its geng-build/ scratch was left behind")
    after = snapshot()
    if after != before:
        lost = sorted(set(before) - set(after))
        changed = sorted(n for n in set(before) & set(after) if before[n] != after[n])
        problems.append(f"the last good build changed: {len(lost)} file(s) gone, {len(changed)} changed")
    if problems:
        print("FAIL a refused build: " + "; ".join(problems))
        return 1
    print(f"ok   a refused build keeps the last good one: {len(before) - 1} files and the escript unchanged")
    return 0


# A library build and the Erlang program that calls it (D399, `m2-interop.md`
# §EI13): each case is a project's sources, the modules `geng make` is given,
# an Erlang `driver` whose `main/0` prints what it called, and what it must
# print. §EI9's sixth step is this directory as a gate of its own.
INTEROP = REPO / "corpus" / "interop"


# Each hand-written Erlang module that reads a Geng record by position in
# D443's flat tuple, the type it reads, and the comment its patterns follow. A
# field added or removed changes the tuple's size, and every pattern stops
# matching; one added and another removed keeps the size, and the patterns
# would read the wrong fields. So the comment is held to the Geng type's
# fields, alphabetical (the review of 2026-11-21, its BEAM lows).
SPEC_LAYOUTS = [
    ("std/beam/src/Beam/Server.geng", "std/beam/src/Ext/geng_server.erl"),
    ("std/beam/src/Beam/StateMachine.geng", "std/beam/src/Ext/geng_statem.erl"),
]


def spec_fields(geng: str) -> list[str]:
    """The fields of `type Spec ... = Spec { ... }`, as written."""
    body = re.search(r"^type Spec\b.*?=\s*Spec\s*(\{.*?)^\s*\}", geng, re.S | re.M)
    if body is None:
        return []
    return re.findall(r"^\s*[{,]\s*(\w+)\s*:", body.group(1), re.M)


def erl_layout(erl: str) -> list[str]:
    """The fields the module's comment spells `{spec, Call, Cast, ...}`."""
    found = re.search(r"`\{spec, ([A-Z][\w, ]*)\}`", erl)
    if found is None:
        return []
    return [name[0].lower() + name[1:] for name in found.group(1).split(", ")]


def spec_arity(erl: str) -> set[int]:
    """The sizes of the `{spec, ...}` patterns that are a Spec's fields: every
    one but the `{spec, Id, Spec}` wrapper."""
    sizes = set()
    for found in re.finditer(r"\{spec, ([^{}]*)\}", erl):
        parts = [p.strip() for p in found.group(1).split(",")]
        if len(parts) > 2:
            sizes.add(len(parts))
    return sizes


def misplaced(erl: str, layout: list[str]) -> list[str]:
    """Each pattern part named after a field (`Cast`, `_Release`) that is not
    at that field's place in the layout."""
    wrong = []
    for found in re.finditer(r"\{spec, ([^{}]*)\}", erl):
        parts = [p.strip() for p in found.group(1).split(",")]
        if len(parts) != len(layout):
            continue
        for at, part in enumerate(parts):
            name = part.lstrip("_")
            field = name[:1].lower() + name[1:]
            if field in layout and layout.index(field) != at:
                wrong.append(f"{part} at {at + 1} in {{spec, {found.group(1)}}}")
    return wrong


def run_spec_layouts(verbose: bool) -> int:
    code = 0
    for geng_path, erl_path in SPEC_LAYOUTS:
        geng = (REPO / geng_path).read_text()
        erl = (REPO / erl_path).read_text()
        fields = sorted(spec_fields(geng))
        layout = erl_layout(erl)
        sizes = spec_arity(erl)
        name = Path(erl_path).name
        wrong = misplaced(erl, fields)
        if not fields or layout != fields or sizes != {len(fields)} or wrong:
            code = 1
            print(f"FAIL {name}: Spec's fields are {fields}; the comment says {layout}; its patterns have {sorted(sizes)} fields")
            for w in wrong:
                print(f"     {w}")
        elif verbose:
            print(f"ok   {name}: {', '.join(fields)}")
    if code == 0:
        print(f"ok   {len(SPEC_LAYOUTS)} Erlang modules read a Spec in its fields' order, as the Geng types have them")
    return code


def run_interop(verbose: bool) -> int:
    """Every `corpus/interop/` case: `geng make <modules> --output=lib`, then
    `driver:main/0` over `lib.otp/ebin`, held to `expected.txt`.

    A `run.py` case is a program, and what a library build makes is not one:
    its roots are the named modules' exposed values, so the only way to see
    them is to be the Erlang program that calls them. The build is also held
    to its shape. It has a `geng_main` and an escript exactly when one of its
    modules has a `main`, which is when the case has a `main.txt`, and then the
    escript must print that.
    """
    target = harness.TARGETS["geng-beam"]
    missing = target.available()
    if missing:
        print(f"skip interop: {missing}")
        return 0

    cases = [c for c in harness.load_cases(["interop"])]
    if not cases:
        print("FAIL interop: corpus/interop has no cases")
        return 1

    ws = harness.Workspace(target, 0, WORK / "interop")
    failed = 0
    for case in cases:
        problem = interop_one(ws, case)
        if problem is None:
            if verbose:
                print(f"ok   interop {case.name}")
        else:
            failed += 1
            print(f"FAIL interop {case.name}: {problem}")
    if failed == 0:
        print(f"ok   {len(cases)} interop case(s): libraries called from Erlang, programs run both ways")
    return 1 if failed else 0


def interop_libraries(ws, case) -> str | None:
    """A case's third-party Erlang libraries (D418), as rebar3 would leave
    them: each `libraries/<app>/src/*.erl` compiled into
    `<libraries>/<app>/ebin` in the workspace, with its `.app` and its
    `include/`, so that the case's `erlang-libraries` names an `ERL_LIBS`
    directory."""
    root = ws.dir / case.meta["libraries"]
    shutil.rmtree(root, ignore_errors=True)
    for app in sorted((case.path / "libraries").iterdir()):
        dest = root / app.name
        (dest / "ebin").mkdir(parents=True)
        if (app / "include").is_dir():
            shutil.copytree(app / "include", dest / "include")
        for src in (app / "src").glob("*.app.src"):
            shutil.copyfile(src, dest / "ebin" / src.name[: -len(".src")])
        sources = sorted(str(p) for p in (app / "src").glob("*.erl"))
        compiled = subprocess.run(
            [tool("erlc"), "-I", str(app / "include"), "-o", str(dest / "ebin"), *sources],
            capture_output=True,
            text=True,
        )
        if compiled.returncode != 0:
            return f"erlc refused the library {app.name}:\n" + compiled.stdout + compiled.stderr
    return None


def interop_one(ws, case) -> str | None:
    ws.stage(case)
    # A case's own `[application]` keys (D418's `erlang-libraries`), and
    # otherwise the workspace's plain manifest back, since cases share it.
    ws.target.write_manifest(ws.dir, application=case.application)
    for old in ("lib", "driver"):
        path = ws.dir / old
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
    shutil.rmtree(ws.dir / "lib.otp", ignore_errors=True)
    run_env = dict(os.environ)
    if "libraries" in case.meta:
        problem = interop_libraries(ws, case)
        if problem is not None:
            return problem
        run_env["ERL_LIBS"] = str(ws.dir / case.meta["libraries"])

    modules = case.meta.get("modules", [])
    built = ws.sh(ws.target.gren() + ["make", *modules, "--output=lib"], 900)
    if built.returncode != 0:
        return "geng make refused it:\n" + harness.normalize(built.stderr + built.stdout)

    otp = ws.dir / "lib.otp"
    ebin = otp / "ebin"
    escript = ws.dir / "lib"
    has_main = (case.path / "main.txt").exists()
    if (ebin / "geng_main.beam").exists() != has_main:
        return f"geng_main.beam is {'missing' if has_main else 'there'}, and the case {'has' if has_main else 'has no'} main.txt"
    if escript.exists() != has_main:
        return f"the escript is {'missing' if has_main else 'there'}, and the case {'has' if has_main else 'has no'} main.txt"
    problem = application_problem(otp, "lib", "main" if has_main else "library", case.application.get("supervisor"))
    if problem:
        return problem

    if (case.path / "driver.erl").exists():
        driver = ws.dir / "driver"
        driver.mkdir()
        compiled = subprocess.run(
            [tool("erlc"), "-o", str(driver), str(case.path / "driver.erl")],
            capture_output=True,
            text=True,
        )
        if compiled.returncode != 0:
            return "erlc refused the driver:\n" + compiled.stdout + compiled.stderr
        called = subprocess.run(
            [tool("erl"), "-noshell", "-pa", str(ebin), "-pa", str(driver), "-s", "driver", "main"],
            cwd=ws.dir,
            env=run_env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        want = (case.path / "expected.txt").read_text()
        if called.returncode != 0 or called.stdout != want:
            return (
                f"the driver exited {called.returncode}:\n"
                + "".join(difflib.unified_diff(want.splitlines(True), called.stdout.splitlines(True), "expected", "driver"))
                + called.stderr
            )

    if case.meta.get("unspecialized") and (case.path / "driver.erl").exists():
        # A check a witness carries is made at the caller's type once the
        # specializer has run, and through the holes it was handed where it has
        # not (`m2-interop.md` §EI23), so a case that asks is built again with
        # the passes off and held to the same output.
        shutil.rmtree(otp, ignore_errors=True)
        rebuilt = ws.sh(ws.target.gren() + ["make", *modules, "--output=lib"], 900, {"GENG_CORE_PASSES": "none"})
        if rebuilt.returncode != 0:
            return "geng make refused it with GENG_CORE_PASSES=none:\n" + harness.normalize(rebuilt.stderr + rebuilt.stdout)
        called = subprocess.run(
            [tool("erl"), "-noshell", "-pa", str(ebin), "-pa", str(ws.dir / "driver"), "-s", "driver", "main"],
            cwd=ws.dir,
            env=run_env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        want = (case.path / "expected.txt").read_text()
        if called.returncode != 0 or called.stdout != want:
            return (
                f"with GENG_CORE_PASSES=none the driver exited {called.returncode}:\n"
                + "".join(difflib.unified_diff(want.splitlines(True), called.stdout.splitlines(True), "expected", "driver"))
                + called.stderr
            )

    if has_main:
        # The program run both ways a built one is entered (D384): the escript,
        # with the case's arguments and environment, and `erl -s geng_main main`
        # over the directory, whose arguments are `-extra`'s. Same bytes, and
        # the status the case says (D406, §EI15).
        args = [str(a) for a in case.meta.get("args", [])]
        env = {**ws.target.env(), **case.meta.get("env", {})}
        status = case.meta.get("status", 0)
        want = (case.path / "main.txt").read_text()
        ways = {
            "the escript": subprocess.run(["./lib", *args], cwd=ws.dir, env=env, capture_output=True, text=True, timeout=300),
            "erl -s geng_main main": subprocess.run(
                [tool("erl"), "-noshell", "-pa", str(ebin), "-s", "geng_main", "main", "-extra", *args],
                cwd=ws.dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=300,
            ),
        }
        for name, ran in ways.items():
            if ran.returncode != status or ran.stdout != want:
                return (
                    f"{name} exited {ran.returncode} (the case says {status}):\n"
                    + "".join(difflib.unified_diff(want.splitlines(True), ran.stdout.splitlines(True), "main.txt", name))
                    + ran.stderr
                )

    # The checked entries and F3's normalizers are emitted only for a library's
    # roots, which `prim-coverage` has none of, so `dialyzer` reads each
    # library too (§EI14). A warning is compared without its position, and the
    # case lists the ones it expects: an extern whose failure type is `Never`
    # is handed a `Fail` that can only crash, which is true and is reported.
    if plt() is None:
        externs = sorted((case.path / "src" / "Ext").glob("*.erl")) if (case.path / "src" / "Ext").is_dir() else []
        # A case's third-party libraries (D418) are read with it, as a real
        # project's dependencies would be, or every call into one is unknown.
        libraries = sorted((case.path / "libraries").glob("*/src/*.erl"))
        includes = [arg for d in sorted((case.path / "libraries").glob("*/include")) for arg in ("-I", str(d))]
        found = sorted(
            # A position is `file:line:column:` in a hand-written module and
            # `file:line:` in an emitted one, whose `{error_location, line}`
            # leaves the column out (m2-beam-toptier.md §TT37.2).
            re.sub(r"^\S+:\d+:(\d+:)? ", "", w)
            for w in dialyze(
                sorted((otp / "src").glob("*.erl"))
                + sorted(CORE_EXT.glob("*.erl"))
                + sorted((harness.BEAM_PLATFORM / "src" / "Ext").glob("*.erl"))
                + sorted((REPO / "std" / "log" / "src" / "Ext").glob("*.erl"))
                + externs
                + libraries,
                includes,
                600,
                run_env,
            )
        )
        wanted = sorted(case.meta.get("dialyzer", []))
        if found != wanted:
            return "dialyzer says:\n  " + "\n  ".join(found or ["nothing"]) + "\nand the case expects:\n  " + "\n  ".join(wanted or ["nothing"])
    return None


def plt() -> str | None:
    """`dialyzer`'s PLT, built once and reused, or why there is none.

    `dialyzer` refuses to run without one. The file is named after the OTP
    that builds it, so a missing file is also how a toolchain bump shows up
    here, and a PLT is never refreshed in place.
    """
    if plt_path().exists():
        return None
    plt_path().parent.mkdir(parents=True, exist_ok=True)
    built = subprocess.run(
        [tool("dialyzer"), "--build_plt", "--output_plt", str(plt_path()), "--apps", *PLT_APPS],
        capture_output=True,
        text=True,
        timeout=900,
    )
    # A PLT build warns about OTP's own code and exits 2 for it, which is not
    # a failure: the file is what matters.
    if not plt_path().exists():
        return built.stdout + built.stderr
    return None


def dialyze(sources: list[Path], extra: list[str], timeout: int, env: dict[str, str] | None = None) -> list[str]:
    """`dialyzer` over `sources`, as the lines it printed about them.

    `--src` and not the `.beam` files, because the emitted Erlang is what this
    is a claim about and because a source run needs no `+debug_info` in a
    user's build (§BM24.3). The two framing lines and the trailing summary are
    dropped; what is left is one warning per entry, a warning being one line
    and the indented lines under it.
    """
    proc = subprocess.run(
        [tool("dialyzer"), "--plt", str(plt_path()), "--src", *extra, *[str(p) for p in sources]],
        capture_output=True,
        text=True,
        timeout=timeout,
        env=env,
    )
    found: list[str] = []
    for line in (proc.stdout + proc.stderr).splitlines():
        if line.startswith("  Checking") or line.startswith("  Proceeding"):
            continue
        if line.startswith(" done") or line.startswith("done"):
            continue
        if not line.strip():
            continue
        if line.startswith(" ") and found:
            found[-1] += " " + line.strip()
        else:
            found.append(line.rstrip())
    return found


def run_dialyzer(verbose: bool) -> int:
    """D386's verification layer: the emitted Erlang against the `-spec`s the
    backend derived from Core (`m2-beam.md` §BM26).

    Core carries every node's type (C2), so `Geng.Beam.Spec` writes a `-spec`
    for every form and a `-type` for every data declaration the program
    reached. That makes each one an **independent** statement of what the
    emitted Erlang must do: without it `dialyzer` can only catch the emitted
    code disagreeing with itself, and with it, it catches the emitted code
    disagreeing with the type the front end proved.

    **The claim is that no emitted function can return a value its Geng type
    forbids**, which `dialyzer` calls `missing_return` and does not report
    unless it is asked. It is asked twice, once without the flag and once
    with, because the difference between the two runs is exactly the warnings
    the specs bought and needs no reading of `dialyzer`'s English -- an OTP
    bump may reword a message and cannot change which run it appears in.

    What the first run finds is §BM26.3's dead clauses, which are not about
    the specs at all and are held to a count.

    It reads the program `run_build_outputs` just built with `geng make`,
    because that is the Erlang a user gets: the emitted modules and the
    runtime beside them in `<output>.otp/src`. The `src/Ext/*.erl` a package
    carries are the third piece and live at that package's own root (F1), so
    they are named here -- without them every extern is an unknown function
    and `dialyzer` says so instead of checking anything.
    """
    missing = harness.TARGETS["geng-beam"].available()
    if missing:
        print(f"skip dialyzer: {missing}")
        return 0

    src = WORK / "outputs" / "w0" / "prim-coverage.otp" / "src"
    if not src.is_dir():
        print("FAIL dialyzer: the build outputs check left no prim-coverage.otp to read")
        return 1

    why = plt()
    if why:
        print("FAIL dialyzer: the PLT would not build")
        sys.stdout.write(why)
        return 1

    sources = [src, CORE_EXT]
    base = dialyze(sources, [], 900)
    with_specs = dialyze(sources, ["-Wmissing_return"], 900)

    unknown = [line for line in base if line.startswith("Unknown")]
    if unknown:
        print("FAIL dialyzer: it could not see every module it was asked about")
        for line in unknown:
            print(f"     {line}")
        return 1

    bought = [line for line in with_specs if line not in base]
    if bought:
        print(f"FAIL dialyzer: {len(bought)} emitted function(s) can return what their Geng type forbids")
        for line in bought:
            print(f"     {line}")
        return 1

    if len(base) != DEAD_CLAUSES:
        print(
            f"FAIL dialyzer: {len(base)} clauses it calls unreachable, "
            f"and {DEAD_CLAUSES} are recorded (§BM26.3)"
        )
        if verbose:
            for line in base:
                print(f"     {line}")
        return 1

    specs = sum(
        path.read_text().count("\n-spec ") for path in src.glob("*.erl")
    )
    print(
        f"ok   dialyzer holds prim-coverage to its Core types: {specs} specs, "
        f"no return a type forbids, {len(base)} dead clauses"
    )
    return 0


# The accept cases built a second time with the passes off, because what they
# hold is a shape only the unspecialized program has: a recursive local with a
# class constraint of its own is an `EWitLam` under an `ETyLam` until the
# specializer erases it. Since D357 the specializer erases every one the corpus
# and the suites have, so with the passes on nothing reaches the backend in
# that shape, and this build is the only thing that holds it (§BM28).
UNSPECIALIZED = ("let-rec-groups",)


class GengBeamNoPasses(harness.GengBeam):
    """`geng-beam` with `GENG_CORE_PASSES=none`, as `geng-hs-nopasses` is
    `geng-hs` with it. Not a corpus target: one more full run of the corpus
    would buy a check on a handful of cases."""

    def __init__(self) -> None:
        super().__init__()
        self.name = "geng-beam-nopasses"

    def env(self) -> dict[str, str]:
        e = super().env()
        e["GENG_CORE_PASSES"] = "none"
        return e


def run_unspecialized(verbose: bool) -> int:
    target = GengBeamNoPasses()
    missing = target.available()
    if missing:
        print(f"skip the unspecialized builds: {missing}")
        return 0
    cases = [c for c in harness.load_cases(["accept"]) if c.name in UNSPECIALIZED]
    if len(cases) != len(UNSPECIALIZED):
        print("FAIL the unspecialized builds: a case in UNSPECIALIZED is not in the corpus")
        return 1
    ws = harness.Workspace(target, 0, WORK / "nopasses")
    failed = 0
    for case in cases:
        result = harness.run_case(ws, case, 600)
        if result.status != harness.PASS:
            failed += 1
            print(f"FAIL unspecialized {case.name}: {result.detail}")
            sys.stdout.write(result.diff)
        elif verbose:
            print(f"ok   unspecialized {case.name}")
    if failed == 0:
        print(f"ok   {len(cases)} accept case(s) pass with the passes off: {', '.join(UNSPECIALIZED)}")
    return 1 if failed else 0


def run_link(jobs: int, pattern: str | None, verbose: bool) -> int:
    target = harness.TARGETS["geng-hs"]
    missing = target.available()
    if missing:
        print(f"skip the link: {missing}")
        return 0

    cases = [
        case
        for case in harness.load_cases(["accept"])
        if pattern is None or pattern in case.name
    ]
    app = build_backend()

    # A work directory of this gate's own. `run.py`'s workers live under
    # `.harness-work/geng-hs/w<N>`, and a gate that borrowed them copied one
    # case's sources over another's while `run` was compiling it.
    pool: "queue.Queue" = queue.Queue()
    for index in range(jobs):
        pool.put(harness.Workspace(target, index, WORK / "ws"))

    def one(case):
        ws = pool.get()
        try:
            return link_one(ws, app, case, 600)
        finally:
            pool.put(ws)

    agreed = 0
    skipped = []
    failed = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool_exec:
        for name, problem in pool_exec.map(one, cases):
            if problem is None:
                agreed += 1
                if verbose:
                    print(f"ok   link {name}")
            elif problem.startswith("skip: "):
                skipped.append((name, problem[6:]))
            else:
                failed.append((name, problem))
    for name, why in skipped:
        print(f"skip link {name}: {why}")
    for name, problem in failed:
        print(f"FAIL link {name}: {problem}")
    print(
        f"link: {agreed} of {len(cases)} programs, "
        f"{len(skipped)} skipped, {len(failed)} failed"
    )
    return (1 if failed else 0) | run_prim_table(app, verbose)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-v", "--verbose", action="store_true", help="show every row")
    ap.add_argument("-f", "--filter", help="only cases whose name contains this")
    ap.add_argument("--no-link", action="store_true", help="the rules alone")
    ap.add_argument(
        "--embed",
        action="store_true",
        help="rewrite internal/beam-backend/src/Geng/Beam/Runtime.geng and stop",
    )
    # The rules are one Erlang node; `-j` is how many corpus cases the link
    # check compiles at once.
    ap.add_argument("-j", "--jobs", type=int, default=3)
    args = ap.parse_args()

    if args.embed:
        return run_embedded(True)

    compile_runtime(args.verbose)
    code = run_embedded(False)
    for module in RULES:
        code |= run_rules(module, args.verbose)
    code |= run_console(args.verbose)
    code |= run_prim_diff(args.verbose)
    code |= run_unspecialized(args.verbose)
    code |= run_spec_layouts(args.verbose)
    code |= run_interop(args.verbose)
    code |= run_terminal(args.verbose)
    code |= run_release(args.verbose)
    if not args.no_link:
        code |= run_link(args.jobs, args.filter, args.verbose)
    print("the BEAM runtime, core's erlang rows and the link hold" if code == 0 else "they do not hold")
    return 1 if code else 0


if __name__ == "__main__":
    sys.exit(main())
