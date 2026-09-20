#!/usr/bin/env python3
"""The BEAM runtime held to `m1b-bracket.md` §E18. `docs/m2-beam.md` §BM17.8.

    ./harness/beam.py                  # compile the runtime and run its rules
    ./harness/beam.py -v               # show every row, not only the summary

`packages/beam/runtime/` is the Erlang the BEAM backend's programs call: the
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

Erlang comes from this repository's own devbox (`devbox.json` pins
`erlang@27`), so nothing outside the checkout is needed.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
RUNTIME = REPO / "packages" / "beam" / "runtime"
# `core`'s `erlang` extern implementations, where `ffi.md` F1 puts them:
# ordinary Erlang modules under `src/Ext/`, compiled by `erlc`. They are in the
# `core` checkout and not in this repository, and they are compiled here
# because nothing else compiles them until the backend does.
CORE_EXT = REPO / "vendor" / "gren-lang" / "core" / "src" / "Ext"
WORK = REPO / ".harness-work" / "beam"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"

# Each module whose `main/0` runs a set of rows and halts with the verdict.
RULES = ("geng_rt_rules", "geng_core_ext_rules")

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
            "(`devbox.json` pins erlang@27); run this under `devbox shell`."
        )
    return found


def compile_runtime(verbose: bool) -> None:
    sources = sorted(RUNTIME.glob("*.erl")) + sorted(CORE_EXT.glob("*.erl"))
    if not sources:
        raise SystemExit(f"no Erlang in {RUNTIME}")
    WORK.mkdir(parents=True, exist_ok=True)
    for beam in WORK.glob("*.beam"):
        beam.unlink()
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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-v", "--verbose", action="store_true", help="show every row")
    # Taken and ignored, so that `gates.py` may pass it as it does to the
    # gates that split their work. There is one Erlang node to run.
    ap.add_argument("-j", "--jobs", type=int, default=1, help=argparse.SUPPRESS)
    args = ap.parse_args()

    compile_runtime(args.verbose)
    code = 0
    for module in RULES:
        code |= run_rules(module, args.verbose)
    code |= run_console(args.verbose)
    print("the BEAM runtime and core's erlang rows hold" if code == 0 else "they do not hold")
    return 1 if code else 0


if __name__ == "__main__":
    sys.exit(main())
