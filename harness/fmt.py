#!/usr/bin/env python3
"""The formatter's gate: `geng fmt` must not change what a program means.

`DESIGN.md` §8 item 3 asks for parser round-trip as a test, `syntax.md` S4
points at it again as D61's correctness argument, and D62 is the first
deliverable that can build it. `docs/m1a-fmt.md` §F6 is the brief.

What it drives is `geng fmt` itself — the subcommand in the fork's front-end
bundle, not the standalone `gren-format` the formatting library also backs. The
gate predates the subcommand by one commit and ran against the standalone until
it existed; testing the tool that ships is the point of the gate.

    ./harness/fmt.py                  # every corpus case, probe, bench, and package module
    ./harness/fmt.py -f string        # only sources whose path contains this
    ./harness/fmt.py -v               # show the diffs
    ./harness/fmt.py --fmt-bin PATH   # a different front-end build

Four checks over programs, in increasing strength, a fifth over the
formatter's own fixtures, a sixth over this repository's own sources, a
seventh over the editor grammars, and an eighth over the commit hook:

1. **It parses.** The formatter accepts every source the compiler accepts.
   This is not a formality: Geng has *two* parsers of its own syntax — the
   front end's, in `internal/front/src/Geng/Front/Parser`, that `geng make`
   compiles with, and the one in `std/compiler/src/Compiler/Parse` that the
   formatter reads with (D86). Neither is a subset of the other by construction, so their agreement is a thing to test
   rather than to assume. A syntax change that lands in one and not the other
   fails here.

2. **`--check` agrees with what it would have done.** The CI mode S4 asks for
   is only worth anything if it fails on exactly the files a real run rewrites.
   Every source is asked twice — `geng fmt --check` before, and whether the
   bytes moved after — and the two answers have to match. A `--check` that
   passes a file `geng fmt` then reformats is the failure that matters, because
   it is invisible until someone's build is already green.

3. **It is idempotent.** `fmt(fmt(x)) == fmt(x)`. The formatter guards this
   itself; this is a second opinion, over programs it was not developed
   against.

4. **It does not change the program.** The formatted source is compiled and its
   Core compared against `harness/core-golden/` — the same recorded bytes, not
   merely the same observable output. A behavioural check would pass a
   formatter that reordered two independent bindings; `docs/core.md` C6 went to
   the trouble of specifying every order that could move, so the golden is the
   right question to ask.

5. **It reproduces the formatter's own fixtures.** `gren-format-lib`'s
   `tests/testfiles/` are pairs of a `.dirty.geng` and the `.formatted.geng` it
   must become, and they are Geng source (D325). Every dirty file is formatted
   and compared byte for byte with its pair, and every formatted file must pass
   `--check`. The library's own runner asks the same of them, through the
   library rather than `geng fmt`, and is the `format` suite in `suites.py`
   since it became a `geng.toml` application; this is the check that holds the
   fixtures to the formatter that ships (`docs/m1b-manifest.md` §MF10.7). It
   runs before check 4, which it does not need.

6. **This repository's own Geng is formatted.** Every tracked `.geng` file
   outside `corpus/` — the packages, the benches, the harness's own programs
   and probes — passes `geng fmt --check` as it is in the tree. Checks 1 to 3
   ask what formatting *would* do, on a copy, and are content with a file that
   formatting changes; nothing asked whether anybody had run it, and on
   2026-09-22 40 of the 101 had not been (`docs/m2-interop.md` §EI21.2). It
   runs first, in one `node` run, since it needs nothing the others make.
   `corpus/` is left out: a reject case's layout is part of its expectation
   (below), and every accept case's layout is check 4's question.

7. **The editor grammars know every keyword.** `tools/check-keywords.py` reads
   the parser's reserved words and keywords and fails when Vim's
   `tools/vim/syntax/geng.vim` or the TextMate `tools/textmate/geng.tmLanguage.json`,
   which the website copies, does not color one, so a keyword added to the
   language is not left plain in an editor. It runs first, with check 6, since
   it needs nothing built.

**Reject cases get 1 to 3 only.** A reject case's `expected.txt` is the
compiler's error report, which quotes source lines *by number*, so its
expectation is coupled to its layout — formatting one and demanding the same
report back would be testing the recording, not the formatter.

Benches get 1 to 3 as well: they have no goldens. They were also the only
programs here with ports, effect managers and a real flags decoder in them,
until those three left with `Platform` and the benchmarks that measured them
went too (`m1b-source.md` §SO19).

So does `core`'s own source (`m1b-str.md` §T24). §8.3's gate makes every
corpus case third-party, so no corpus source may declare a class or an
instance, and `core` is the only place the syntax of either is written:
`instance (Eq k, Eq v) => Eq (Dict k v)` was checked by hand once and nothing
said so again. Formatting is allowed to change a file, so the modules in `core`
that are not already formatted are not an obstacle; that it parses, that
`--check` agrees, and that a second pass changes nothing are what is asked.

**And so does every other package the fork builds** (`m1b-test.md` §TS8.4):
`node`, this repository's `packages/`, the standard `compiler` package and
`compiler-node`, the test framework and runners, and the ported `gilramir`
libraries. Check 1 is D86's agreement, and until 2026-09-18 it was asked of the
corpus and `core` only, so two layouts in `compiler`'s own sources that
`geng make` compiles and this parser refused went unseen: branches at the
column of a `when` that begins a line, and an argument on the next line at its
function's column. `gren-coverage-node`, which indexes a package with this
parser, is what found them.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import filecmp
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GOLDEN = HERE / "core-golden"
WORK = REPO / ".harness-work" / "fmt"

# The fork's front-end bundle, which is where `geng fmt` lives. `devbox run
# build` in that checkout produces it.
DEFAULT_FMT = REPO / "compiler" / "app"

# What gets mirrored and formatted. The first two carry goldens; the others do
# not and are here for their syntax.
TREES = ("corpus", "probe", "bench", "core", "packages")

# `core`'s sources: the one tree that may declare a class or an instance, since
# §8.3's gate makes every corpus case third-party.
CORE_SRC = REPO / "std" / "core" / "src"

# Every other package the fork builds, by the name its mirror has, and the
# directory its sources are in. A package's own tests are its suite's to check
# (`harness/suites.py`), not the parser's, so it is `src/` only.
PACKAGE_SRCS = {
    "node": "std/node/src",
    "test": "std/test/src",
    "test-runner-node": "std/test-runner-node/src",
    "compiler": "std/compiler/src",
    "compiler-node": "std/compiler-node/src",
    # The command line's parser, printer and reports, in the fork since
    # releasing.md Dnene118.
    "cli": "compiler/cli",
    "url": "std/url/src",
    "web-streams": "std/web-streams/src",
    "crypto": "std/crypto/src",
    "log": "std/log/src",
    "protobuf": "std/protobuf/src",
    "core-wire": "internal/core-wire/src",
    "beam-backend": "internal/beam-backend/src",
    "beam": "std/beam/src",
    "os": "std/os/src",
    "argparse": "std/argparse/src",
    "argparse-node": "std/argparse-node/src",
    "argparse-os": "std/argparse-os/src",
    "argparse-beam": "std/argparse-beam/src",
    "civil-time": "std/civil-time/src",
    "toml": "std/toml/src",
    "unicode": "std/unicode/src",
    "compression": "std/compression/src",
    "simulation": "std/simulation/src",
    "ansi": "std/ansi/src",
    "termui-screen": "std/termui-screen/src",
    "termui": "std/termui/src",
    "termui-node": "std/termui-node/src",
    "termui-os": "std/termui-os/src",
    "termui-beam": "std/termui-beam/src",
    "gren-format-lib": "std/format/src",
    "gren-coverage-node": "tools/coverage/src",
}

# The formatter's fixture pairs (check 5).
FIXTURES = REPO / "std" / "format" / "tests" / "testfiles"

# Sources the formatter cannot parse yet, with the issue that says why.
KNOWN = HERE / "fmt-known.txt"


def devbox_bin() -> Path:
    return REPO / ".devbox" / "nix" / "profile" / "default" / "bin"


class Formatter:
    def __init__(self, app: Path) -> None:
        self.app = app

    def available(self) -> str | None:
        if not self.app.exists():
            return (
                f"no front-end at {self.app} — run `devbox run build` in "
                f"compiler"
            )
        if not (devbox_bin() / "node").exists():
            return "no node in the devbox profile"
        return None

    def env(self) -> dict[str, str]:
        return {"PATH": f"{devbox_bin()}:/usr/bin:/bin"}

    def format(self, path: Path) -> str | None:
        """Format in place. None on success, else the error text.

        One file per invocation rather than one directory per run: a whole-tree
        `geng fmt` would be faster and would say only that *something* did not
        parse, and `fmt-known.txt` excuses a named file.
        """
        env = self.env()
        proc = subprocess.run(
            [str(self.app), "fmt", str(path)],
            capture_output=True,
            env=env,
            timeout=300,
        )
        if proc.returncode == 0:
            return None
        return (proc.stderr + proc.stdout).decode("utf-8", "replace").strip()

    def check(self, path: Path) -> bool:
        """Does `geng fmt --check` say this file is already formatted?

        A file that does not parse comes back False here, the same as an
        unformatted one — `--check`'s exit code is one bit and the caller
        already knows, from the format pass, which files parse.
        """
        env = self.env()
        proc = subprocess.run(
            [str(self.app), "fmt", "--check", str(path)],
            capture_output=True,
            env=env,
            timeout=300,
        )
        return proc.returncode == 0


def git_ignored(tree: str) -> set[Path]:
    """The files and directories under `tree` that git ignores, each as an
    absolute path; an ignored directory is listed once, for itself."""
    listed = subprocess.run(
        ["git", "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", tree],
        cwd=REPO, capture_output=True, text=True, check=True,
    ).stdout.split("\n")
    return {(REPO / line.rstrip("/")).resolve() for line in listed if line}


def mirror(dest: Path) -> dict[str, Path]:
    """A scratch copy of every tree, so nothing formats the repository."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    roots = {}
    shutil.copytree(REPO / "corpus", dest / "corpus")
    roots["corpus"] = dest / "corpus"
    shutil.copytree(GOLDEN / "probe", dest / "probe")
    roots["probe"] = dest / "probe"
    # Other tools' build output is not a bench's source: rebar3's and mix's
    # `_build`, `_checkouts` and `deps` hold symlinks that dangle once a build
    # moves on (`bench/otp-app`, `m2-otp-app.md`), a deployed release is a
    # copy of OTP, and a build's own `.otp`/`.ebin` holds Erlang, not Geng.
    #
    # Nor is what git ignores: a bench's working leftovers, such as a copy of
    # an older `core` kept beside it for comparison (`bench/beam-json`'s
    # `ref-core`), are in no commit and in no later syntax's keeping.
    by_pattern = shutil.ignore_patterns(
        "gren_packages", ".gren", ".geng", "app", "out*",
        "_build", "_checkouts", "deps", "deploy", "*.otp", "*.ebin",
    )
    ignored = git_ignored("bench")

    def skip(directory: str, names: list[str]) -> set[str]:
        return set(by_pattern(directory, names)) | {
            n for n in names if (Path(directory) / n).resolve() in ignored
        }

    shutil.copytree(REPO / "bench", dest / "bench", ignore=skip)
    roots["bench"] = dest / "bench"
    shutil.copytree(CORE_SRC, dest / "core", ignore=shutil.ignore_patterns("*.js"))
    roots["core"] = dest / "core"
    for name, src in PACKAGE_SRCS.items():
        shutil.copytree(REPO / src, dest / "packages" / name, ignore=shutil.ignore_patterns("*.js"))
    roots["packages"] = dest / "packages"
    return roots


def sources(roots: dict[str, Path]) -> list[tuple[str, Path]]:
    """Every `.geng` *file* under the mirrors.

    `is_file` is not a formality: a bench directory has a `.geng/` build cache
    in it, which `rglob("*.geng")` matches as happily as a module.
    """
    found = []
    for tree in TREES:
        for f in sorted(roots[tree].rglob("*.geng")):
            if f.is_file():
                found.append((tree, f))
    return found


def rel(roots: dict[str, Path], tree: str, path: Path) -> str:
    return f"{tree}/{path.relative_to(roots[tree])}"


def unparseable(roots: dict[str, Path], files: list[tuple[str, Path]]) -> dict[str, str]:
    """Corpus sources whose own case says they must not parse.

    Check 1 is that every source parses, and one corpus case is a counterexample
    on purpose: `reject/higher-kinded-class` is refused by the type grammar
    rather than by a later phase (`docs/m1b-classes.md` §G20.4), so there is
    nothing for the formatter to lay out. The case says so with `"parses":
    false` in its `case.json`, which puts the fact next to the source rather
    than in a list here.

    It is the opposite polarity to `fmt-known.txt` and not the same thing. A
    file listed there is one the formatter *cannot yet* read and the run goes
    STALE the day it can; a file here is one that must *never* parse, and the
    day it does the case has stopped testing its own rejection.
    """
    out: dict[str, str] = {}
    for tree, f in files:
        if tree != "corpus":
            continue
        meta = f.parent
        while meta != roots[tree] and not (meta / "case.json").is_file():
            meta = meta.parent
        case = meta / "case.json"
        if not case.is_file():
            continue
        if json.loads(case.read_text()).get("parses", True) is False:
            out[rel(roots, tree, f)] = case.parent.name
    return out


def known() -> dict[str, tuple[str, str]]:
    """Paths the formatter is allowed to fail on, by issue and reason."""
    out: dict[str, tuple[str, str]] = {}
    if not KNOWN.is_file():
        return out
    for line in KNOWN.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 3:
            raise SystemExit(f"{KNOWN.name}: expected 3 tab-separated fields: {line!r}")
        path, issue, why = (p.strip() for p in parts)
        out[path] = (issue, why)
    return out


def fixtures(
    fmt: Formatter,
    pool: concurrent.futures.Executor,
    only: list[str] | None,
    verbose: bool,
) -> list[str]:
    """Check 5: every fixture pair, as `geng fmt` sees it. The failures' names.

    Copies are formatted, under `WORK/fixtures`, so nothing formats the
    library's checkout.
    """
    work = WORK / "fixtures"
    if work.exists():
        shutil.rmtree(work)
    pairs = []
    failures = []
    for dirty in sorted(FIXTURES.glob("*/*.dirty.geng")):
        base = dirty.name[: -len(".dirty.geng")]
        name = f"fixtures/{dirty.parent.name}/{base}"
        if not picked(only, name):
            continue
        formatted = dirty.with_name(f"{base}.formatted.geng")
        if not formatted.is_file():
            failures.append(name)
            print(f"[ FAIL ] {name}  has no .formatted.geng")
            continue
        (work / "dirty" / dirty.parent.name).mkdir(parents=True, exist_ok=True)
        (work / "formatted" / dirty.parent.name).mkdir(parents=True, exist_ok=True)
        d = work / "dirty" / dirty.parent.name / f"{base}.geng"
        f = work / "formatted" / dirty.parent.name / f"{base}.geng"
        shutil.copyfile(dirty, d)
        shutil.copyfile(formatted, f)
        pairs.append((name, d, f, formatted))
    for formatted in sorted(FIXTURES.glob("*/*.formatted.geng")):
        base = formatted.name[: -len(".formatted.geng")]
        name = f"fixtures/{formatted.parent.name}/{base}"
        if not picked(only, name) or formatted.with_name(f"{base}.dirty.geng").is_file():
            continue
        failures.append(name)
        print(f"[ FAIL ] {name}  has no .dirty.geng")
    if not pairs:
        return failures
    print(f"\n=== the formatter's {len(pairs)} fixture pair(s), under {FIXTURES.relative_to(REPO)}")

    def one(pair: tuple[str, Path, Path, Path]) -> tuple[str | None, bool]:
        _, d, f, _ = pair
        return fmt.format(d), fmt.check(f)

    reproduced = 0
    for (name, d, f, expected), (err, fixed_point) in zip(pairs, pool.map(one, pairs)):
        ok = True
        if err is not None:
            ok = False
            print(f"[ FAIL ] {name}  the dirty file did not format")
            for line in err.splitlines()[:6]:
                print(f"         {line}")
        elif d.read_bytes() != expected.read_bytes():
            ok = False
            print(f"[ FAIL ] {name}  formats to something other than its .formatted.geng")
            if verbose:
                import difflib

                diff = difflib.unified_diff(
                    expected.read_text().splitlines(keepends=True),
                    d.read_text().splitlines(keepends=True),
                    fromfile="expected",
                    tofile="geng fmt",
                    n=2,
                )
                print("".join("         " + l for l in diff))
        if not fixed_point:
            ok = False
            print(f"[ FAIL ] {name}  --check says its .formatted.geng is not formatted")
        if ok:
            reproduced += 1
        else:
            failures.append(name)
    if not failures:
        print(f"[  ok  ] {reproduced} reproduced, and every .formatted.geng a fixed point")
    return failures


# What `geng fmt` calls a source it cannot parse.
NOT_READ = "FAILED TO PARSE"

# Tracked `.geng` files check 6 leaves out. The formatter's own fixtures, its
# test inputs (`*.dirty.geng`, written unformatted on purpose), the CLI's test
# projects and the examples of its divergences, are what they are to show something. `std/test`'s
# performance regressions, which its suite never builds (`Tests.geng` names
# them in a comment), are written with a tuple type, which Gren dropped. The
# rest of the trees folded in from the forks (releasing.md §RL21) were
# formatted when the check first reached them (§RL21.6).
NOT_CHECKED = (
    "std/format/tests/testfiles/",
    "std/format/example/",
    "tools/format/tests/testfiles/",
    "std/test/tests/src/PerformanceRegressionTests.geng",
)


def picked(only: list[str] | None, name: str) -> bool:
    """Whether `-f` takes NAME: no filter takes every name, and several take
    a name any one of them is in."""
    return not only or any(o in name for o in only)


def held(name: str) -> bool:
    """Whether NAME is a source check 6 and the commit hook hold to its format.

    A package's `tools/templates/` holds Jinja2 templates of the test modules
    its generators write, which are not Geng until rendered: the rendered
    modules are held here, the templates never (`std/civil-time`'s and
    `std/toml`'s, releasing.md §RL16)."""
    return (
        name.endswith(".geng")
        and not name.startswith("corpus/")
        and "/tools/templates/" not in name
        and not name.startswith(NOT_CHECKED)
    )


def staged(fmt: Formatter) -> int:
    """`.githooks/pre-commit`: what is staged of the sources `held` names, as
    it is staged and not as it is on disk, is formatted (docs/m1a-fmt.md §F25).
    It changes nothing. A clone with no compiler built is let through, since
    `gates.py --changed` looks again."""

    def git(*args: str, given: bytes | None = None) -> bytes:
        return subprocess.run(["git", *args], input=given, capture_output=True, check=True).stdout

    listed = git("diff", "--cached", "--name-only", "--no-renames", "--diff-filter=ACM", "-z")
    files = [f for f in listed.decode("utf-8", "surrogateescape").split("\0") if held(f)]
    if not files:
        return 0
    if not fmt.app.exists():
        print(f"pre-commit: {fmt.app} is not built, so the format of {len(files)} source(s) was not checked", file=sys.stderr)
        return 0
    with tempfile.TemporaryDirectory(prefix="geng-staged-") as d:
        git("checkout-index", f"--prefix={d}/", "-z", "--stdin", given="\0".join(files).encode("utf-8", "surrogateescape"))
        unformatted, unread = [], []
        for f in files:
            proc = subprocess.run([str(fmt.app), "fmt", "--check", f], cwd=d, env=fmt.env(), capture_output=True, timeout=300)
            if proc.returncode == 0:
                continue
            said = (proc.stdout + proc.stderr).decode("utf-8", "replace")
            (unread if NOT_READ in said else unformatted).append((f, said))
    for f, said in unread:
        print(f"pre-commit: compiler/app cannot read {f}:\n\n{said.strip()}\n", file=sys.stderr)
    if unread:
        print("If the syntax is new, build the compiler first: (cd compiler && devbox run build)\n", file=sys.stderr)
    if unformatted:
        print("pre-commit: not formatted as staged:\n", file=sys.stderr)
        for f, _ in unformatted:
            print(f"    {f}", file=sys.stderr)
        print(f"\nFormat and stage again:\n\n    {os.path.relpath(fmt.app)} fmt {' '.join(shlex.quote(f) for f, _ in unformatted)}\n", file=sys.stderr)
    return 1 if unread or unformatted else 0


def own_sources(fmt: Formatter, only: list[str] | None) -> list[str]:
    """Check 6: the tracked `.geng` files outside `corpus/` and templates that
    `geng fmt --check` says are not formatted, read back off its report."""
    listed = subprocess.run(
        ["git", "ls-files", "*.geng"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.split()
    files = [f for f in listed if held(f) and picked(only, f)]
    if not files:
        return []
    proc = subprocess.run(
        [str(fmt.app), "fmt", "--check", *files],
        capture_output=True,
        env=fmt.env(),
        cwd=REPO,
        timeout=600,
    )
    if proc.returncode == 0:
        return []
    said = (proc.stdout + proc.stderr).decode("utf-8", "replace").split()
    named = [f for f in files if f in said]
    # A failure that names no file (it did not start, say) is a failure too.
    return named or ["(geng fmt --check failed without naming a file)"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-f", "--filter", action="append", help="only sources whose path contains this; given more than once, any of them")
    ap.add_argument("-v", "--verbose", action="store_true", help="show the diffs")
    ap.add_argument("--fmt-bin", type=Path, default=DEFAULT_FMT)
    ap.add_argument(
        "--no-core",
        action="store_true",
        help="skip check 4 (the Core comparison), leaving the source-level ones",
    )
    ap.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=max(1, (os.cpu_count() or 2) // 2),
        help="files formatted at once, and core-golden.py's workers",
    )
    ap.add_argument("--staged", action="store_true", help="only what is staged for a commit, as .githooks/pre-commit asks")
    args = ap.parse_args()

    fmt = Formatter(args.fmt_bin)
    if args.staged:
        return staged(fmt)
    why = fmt.available()
    if why:
        print(f"formatter unavailable: {why}", file=sys.stderr)
        return 2

    # 6 — THIS REPOSITORY'S OWN GENG IS FORMATTED, first, since it needs nothing
    unformatted = own_sources(fmt, args.filter)
    for name in unformatted:
        print(f"[ FAIL ] {name}  is not formatted — run geng fmt on it")
    if unformatted:
        print(f"\n{len(unformatted)} of this repository's own source(s) not formatted")
        return 1
    print("[  ok  ] this repository's own sources outside corpus/ are formatted")

    # 7 — THE EDITOR GRAMMARS KNOW EVERY KEYWORD, which needs nothing either
    vim = subprocess.run(
        [sys.executable, str(HERE.parent / "tools/check-keywords.py")],
        capture_output=True,
        text=True,
    )
    if vim.returncode != 0:
        print(f"[ FAIL ] {(vim.stderr or vim.stdout).strip()}")
        return 1
    print(f"[  ok  ] {vim.stdout.strip()}")

    # 8 — THE COMMIT HOOK refuses what 6 would, and lets the rest by
    hook = subprocess.run([sys.executable, str(HERE / "test_fmt_staged.py")], capture_output=True, text=True)
    if hook.returncode != 0:
        print(f"[ FAIL ] the commit hook\n{hook.stderr.strip()}")
        return 1
    print("[  ok  ] the commit hook")

    roots = mirror(WORK / "first")
    files = sources(roots)
    if args.filter:
        files = [(t, f) for t, f in files if picked(args.filter, rel(roots, t, f))]
    if not files:
        if args.filter and any(
            picked(args.filter, f"fixtures/{d.parent.name}/{d.name[: -len('.dirty.geng')]}")
            for d in FIXTURES.glob("*/*.dirty.geng")
        ):
            # A filter that names only fixtures runs check 5 alone.
            pool = concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs))
            bad = fixtures(fmt, pool, args.filter, args.verbose)
            if bad:
                print(f"\n{len(bad)} fixture(s) not reproduced")
            return 1 if bad else 0
        if args.filter and all(o.endswith(".geng") and (REPO / o).is_file() for o in args.filter):
            # `gates.py --changed` names sources of this repository's own,
            # which check 6 has read.
            return 0
        print("no sources matched", file=sys.stderr)
        return 1

    excused = known()
    by_design = unparseable(roots, files)

    # 1 — IT PARSES, and 2 — `--check` AGREES WITH IT
    failures: list[str] = []
    stale: list[str] = []
    skipped: set[str] = set()
    changed = 0
    disagreed: list[str] = []
    print(f"=== formatting {len(files)} source(s)")

    def first_pass(tree_f: tuple[str, Path]) -> tuple[bytes, bool, str | None]:
        _, f = tree_f
        before = f.read_bytes()
        # Asked before the file is rewritten, which is the only moment the
        # question means anything.
        said_formatted = fmt.check(f)
        return before, said_formatted, fmt.format(f)

    # Each file is its own two `node` runs and touches only itself, so they go
    # out at once; the verdicts below are read back in file order.
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs))
    for (tree, f), (before, said_formatted, err) in zip(files, pool.map(first_pass, files)):
        name = rel(roots, tree, f)
        if name in by_design:
            if err is None:
                failures.append(name)
                print(
                    f"[ FAIL ] {name}  parses now — "
                    f"reject/{by_design[name]} no longer tests its own rejection"
                )
            else:
                skipped.add(name)
                print(f"[  ok  ] {name}  does not parse, as its case says")
            continue
        if err is not None:
            if name in excused:
                issue, _ = excused[name]
                skipped.add(name)
                print(f"[ known] {name}  does not parse ({issue})")
                continue
            failures.append(name)
            print(f"[ FAIL ] {name}  did not format")
            for line in err.splitlines()[:6]:
                print(f"         {line}")
            continue
        if name in excused:
            # It parsed, and `fmt-known.txt` says it cannot. Fail loudly: a
            # stale entry quietly excuses the next real failure.
            stale.append(name)
            print(f"[ STALE] {name}  parses now — drop it from {KNOWN.name}")
            continue
        was_changed = f.read_bytes() != before
        if was_changed:
            changed += 1
        if said_formatted == was_changed:
            disagreed.append(name)
            print(
                f"[ FAIL ] {name}  --check said "
                f"{'formatted' if said_formatted else 'not formatted'}, "
                f"and formatting {'changed' if was_changed else 'did not change'} it"
            )
    failures += disagreed
    if not args.filter:
        # Only on a whole run: a filtered one legitimately does not reach most
        # of the list.
        for name in sorted(set(excused) - skipped - set(stale)):
            failures.append(name)
            print(f"[ FAIL ] {name}  listed in {KNOWN.name} but not among the sources")
    if failures or stale:
        print(f"\n{len(failures) + len(stale)} source(s) failed the parse check")
        return 1
    print(
        f"[  ok  ] {len(files) - len(skipped)} parse and format "
        f"({changed} changed, {len(skipped)} not parsed)"
    )
    print(f"[  ok  ] --check agreed on all {len(files) - len(skipped)}")

    # 3 — IT IS IDEMPOTENT
    second = mirror(WORK / "second")
    # Start the second pass from the *formatted* text, not the original.
    todo = []
    for tree, f in files:
        name = rel(roots, tree, f)
        if name in skipped:
            continue
        dst = second[tree] / f.relative_to(roots[tree])
        shutil.copyfile(f, dst)
        todo.append((name, dst))
    for (name, _), err in zip(todo, pool.map(lambda t: fmt.format(t[1]), todo)):
        if err is not None:
            failures.append(name)
            print(f"[ FAIL ] {name}  second pass did not format")
    if failures:
        return 1

    unstable = []
    for tree, f in files:
        if rel(roots, tree, f) in skipped:
            continue
        dst = second[tree] / f.relative_to(roots[tree])
        if not filecmp.cmp(f, dst, shallow=False):
            unstable.append((tree, f, dst))
    if unstable:
        for tree, f, dst in unstable:
            name = rel(roots, tree, f)
            print(f"[ FAIL ] {name}  fmt(fmt(x)) != fmt(x)")
            if args.verbose:
                import difflib

                diff = difflib.unified_diff(
                    f.read_text().splitlines(keepends=True),
                    dst.read_text().splitlines(keepends=True),
                    fromfile="once",
                    tofile="twice",
                    n=2,
                )
                print("".join("         " + l for l in diff))
        print(f"\n{len(unstable)} source(s) not idempotent")
        return 1
    print(f"[  ok  ] {len(files) - len(skipped)} idempotent")

    # 5 — IT REPRODUCES ITS OWN FIXTURES, before 4, which it does not need
    bad = fixtures(fmt, pool, args.filter, args.verbose)
    if bad:
        print(f"\n{len(bad)} fixture(s) not reproduced")
        return 1

    # 4 — IT DOES NOT CHANGE THE PROGRAM
    if args.no_core:
        print("[ skip ] Core comparison (--no-core)")
        return 0
    if args.filter:
        # The goldens are per case; a filtered run would compare a subset of
        # formatted sources against all of them.
        print("[ skip ] Core comparison (a filtered run formats only some cases)")
        return 0

    print("\n=== the formatted sources' Core, against harness/core-golden/")
    # Flushed, or the child's output lands ahead of everything printed above it.
    sys.stdout.flush()
    cmd = [
        sys.executable,
        str(HERE / "core-golden.py"),
        "--corpus",
        str(roots["corpus"]),
        "--probe-src",
        str(roots["probe"]),
        "--work",
        str(WORK / "core-golden"),
        "-j",
        str(max(1, args.jobs)),
    ]
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        print("\nformatting changed the Core — the diffs are above")
        return 1

    print("\nformatting changed no Core")
    return 0


if __name__ == "__main__":
    sys.exit(main())
