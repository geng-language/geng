#!/usr/bin/env python3
"""The formatter's fuzzers, over Geng's syntax.

    ./harness/fmt-fuzz.py          # build the CLI, then every step below
    ./harness/fmt-fuzz.py -j 8     # each fuzzer's worker count (default 3)

`fmt.py` holds the formatter's fixture pairs to `geng fmt`, which is one input
each. What it cannot do is perturb them. `gren-format-lib`'s fuzzers do, and
until `m1a-fmt.md` §F18 they could not read a line of Geng: they drive the
`gren-format` CLI, which was built by stock Gren against stock
`compiler-common`. Now the CLI on `vendor/gilramir/gren-format`'s `geng` branch
is built by the fork, from the vendored library and parser, and this gate runs
the fuzzers over the syntax Geng added. §F14's hand sweep of a comment in every
gap found more than two hundred failures there; this is that sweep, kept.

The steps, each a gate of the library's own (`gren-format-lib/docs/testing.md`):

1. **The CLI is built** from the working trees, by `gren-format`'s
   `build.sh`, so every step below tests the formatter as it now is.
2. **`fuzz-idempotency.py`** over the Geng suites, `Classes/`, `Attributes/`,
   `ExpressionAnnotation/`, `Refinements/`, `Meant/`, `VariantDoc/` and
   `NegativePatterns/`, both
   halves of each pair: a `{- -}`, a multi-line `{- -}` and a `--` in every
   inter-token gap, and at every declaration end, each formatted twice and
   held to a fixed point with every comment kept. It fails on an unlabelled
   finding. Then **runs** of two comments in each gap (`--run 2`) and every
   ordered pair of two kinds (`--mix-pairs`), where a run's members must
   also stay in order: `m1a-fmt.md` §F24's constraint-context tear was a
   multi-line `{- -}` with another glued after it, which one comment per
   gap cannot write.
3. **`fuzz-whitespace.py`**, stretch and indent, over the same suites: the
   output may not depend on the spaces between tokens. §F24's variant-doc
   finding was this one, a doc's body moving with the spaces before it.
4. **`matrix-syntax.py --geng`**: every cell with Geng's syntax in it, an
   annotated expression in every expression context and every expression in
   an annotation, and each type in a constraint's signature, a class method,
   an instance head, a `@prim` or `@extern` signature and an annotation's
   type, and named and refined types in each of those and every type inside
   a refinement (`m4-refine.md` §RF16), each flat and broken, held to the layout oracle, to crash, AST and
   idempotency, and to the predicate audit. elm-format parity is not asked:
   Elm has none of this syntax.
5. **`matrix-syntax.py --geng --comments`**: the same cells crossed with the
   comment axis, a `{- -}`, a multi-line `{- -}` and a `--` leading and
   trailing each atom and its context, about 14,500 cells, each held to the
   same oracles and to keeping its comment exactly once. It is the axis §F14's
   bugs were on.
6. **`gen-random.py`** over a fixed range of seeds, whose modules hold
   classes, instances, attributes, contexts, annotations, refinements,
   `meant` and variants' doc comments among everything else, held to its nine oracles. Refinements are drawn
   from a stream of their own, so each seed still makes the module it made
   before them, with some of its types named or refined.

The whole library corpus, stock syntax included, is the library's own sweep
(`fuzz-idempotency.py` with no arguments) and takes far longer than a gate
should; it is not repeated here.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CLI = REPO / "vendor" / "gilramir" / "gren-format"
TESTS = REPO / "vendor" / "gilramir" / "gren-format-lib" / "tests"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"

GENG_SUITES = ("Classes", "Attributes", "ExpressionAnnotation", "Refinements", "Meant", "VariantDoc", "NegativePatterns")

# gen-random's seeds. Fixed, so a finding reproduces and the gate is a gate
# rather than a lottery; the library's `fuzzrun.py` is the open-ended search.
GEN_RANDOM_SEEDS = (900000, 300)


def env() -> dict[str, str]:
    e = dict(os.environ)
    e["PATH"] = f"{DEVBOX_BIN}{os.pathsep}{e.get('PATH', '')}"
    e["GREN_FORMAT_NODE"] = str(DEVBOX_BIN / "node")
    e["GENG_STD"] = str(REPO / "std")  # the CLI looks beside vendor/gren-lang/compiler otherwise
    return e


def step(name: str, cmd: list[str], cwd: Path) -> tuple[bool, str]:
    start = time.monotonic()
    result = subprocess.run(cmd, cwd=cwd, env=env(), capture_output=True, text=True)
    out = result.stdout + result.stderr
    tail = [l for l in out.splitlines() if l.strip()][-1:] or [""]
    ok = result.returncode == 0
    mark = "  ok  " if ok else " FAIL "
    print(f"[{mark}] {name:<16} {time.monotonic() - start:5.0f}s  {tail[0].strip()}", flush=True)
    if not ok:
        print("\n".join("    " + l for l in out.splitlines()[-60:]), flush=True)
    return ok, out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-j", "--jobs", type=int, default=3, help="each fuzzer's workers (default 3)")
    args = ap.parse_args()
    jobs = str(args.jobs)

    if not (REPO / "vendor" / "gren-lang" / "compiler" / "app").exists():
        print("no front end: run `devbox run build` in vendor/gren-lang/compiler")
        return 1

    ok, _ = step("build CLI", ["./build.sh"], CLI)
    if not ok:
        return 1

    fixtures = sorted(
        str(p.relative_to(TESTS))
        for suite in GENG_SUITES
        for p in (TESTS / "testfiles" / suite).glob("*.geng")
    )
    base, count = GEN_RANDOM_SEEDS
    results = [
        step("fuzz-idempotency", [sys.executable, "fuzz-idempotency.py", "-j", jobs] + fixtures, TESTS)[0],
        step("fuzz-runs", [sys.executable, "fuzz-idempotency.py", "-j", jobs, "--gaps", "--run", "2"] + fixtures, TESTS)[0],
        step("fuzz-mix-pairs", [sys.executable, "fuzz-idempotency.py", "-j", jobs, "--gaps", "--mix-pairs"] + fixtures, TESTS)[0],
        step("ws-stretch", [sys.executable, "fuzz-whitespace.py", "-j", jobs, "--mode", "stretch"] + fixtures, TESTS)[0],
        step("ws-indent", [sys.executable, "fuzz-whitespace.py", "-j", jobs, "--mode", "indent"] + fixtures, TESTS)[0],
        step("matrix-syntax", [sys.executable, "matrix-syntax.py", "-j", jobs, "--geng", "--no-parity"], TESTS)[0],
        step(
            "matrix-comments",
            [sys.executable, "matrix-syntax.py", "-j", jobs, "--geng", "--no-parity", "--comments"],
            TESTS,
        )[0],
        step(
            "gen-random",
            [sys.executable, "gen-random.py", "-n", str(count), "-j", jobs, "--base-seed", str(base)],
            TESTS,
        )[0],
    ]
    passed = sum(results)
    print(f"\n{passed} of {len(results)} fuzzers pass over Geng's syntax")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
