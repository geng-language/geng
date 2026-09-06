#!/usr/bin/env python3
"""The formatter's gate: `geng fmt` must not change what a program means.

`DESIGN.md` §8 item 3 asks for parser round-trip as a test, `syntax.md` S4
points at it again as D61's correctness argument, and D62 is the first
deliverable that can build it. `docs/m1a-fmt.md` §F6 is the brief.

    ./harness/fmt.py                  # every corpus case, probe and bench
    ./harness/fmt.py -f string        # only sources whose path contains this
    ./harness/fmt.py -v               # show the diffs
    ./harness/fmt.py --fmt-bin PATH   # a different formatter build

Three checks, in increasing strength:

1. **It parses.** The formatter accepts every source the compiler accepts.
   This is not a formality: Geng has *two* parsers of its own syntax — the
   Haskell one in `compiler/src/Parse` that `geng make` compiles with, and the
   Gren one in `compiler-common/src/Compiler/Parse` that the formatter reads
   with (D86). They are within 3% of each other in size and neither is a
   subset of the other by construction, so their agreement is a thing to test
   rather than to assume. A syntax change that lands in one and not the other
   fails here.

2. **It is idempotent.** `fmt(fmt(x)) == fmt(x)`. The formatter guards this
   itself; this is a second opinion, over programs it was not developed
   against.

3. **It does not change the program.** The formatted source is compiled and its
   Core compared against `harness/core-golden/` — the same recorded bytes, not
   merely the same observable output. A behavioural check would pass a
   formatter that reordered two independent bindings; `docs/core.md` C6 went to
   the trouble of specifying every order that could move, so the golden is the
   right question to ask.

**Reject cases get 1 and 2 only.** A reject case's `expected.txt` is the
compiler's error report, which quotes source lines *by number*, so its
expectation is coupled to its layout — formatting one and demanding the same
report back would be testing the recording, not the formatter.

Benches get 1 and 2 as well: they have no goldens, but they are the only
programs here with ports, effect managers and a real flags decoder in them.
"""

from __future__ import annotations

import argparse
import filecmp
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GOLDEN = HERE / "core-golden"
WORK = REPO / ".harness-work" / "fmt"

# The vendored formatter, at the commit `scripts/vendor-pins.tsv` pins.
DEFAULT_FMT = REPO / "vendor" / "gilramir" / "gren-format" / "app"

# What gets mirrored and formatted. The first two carry goldens; the third does
# not and is here for its syntax.
TREES = ("corpus", "probe", "bench")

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
                f"no formatter at {self.app} — run scripts/vendor.sh, then "
                f"./build.sh in vendor/gilramir/gren-format"
            )
        if not (devbox_bin() / "node").exists():
            return "no node in the devbox profile"
        return None

    def format(self, path: Path) -> str | None:
        """Format in place. None on success, else the error text."""
        env = {"PATH": f"{devbox_bin()}:/usr/bin:/bin"}
        proc = subprocess.run(
            [str(devbox_bin() / "node"), str(self.app), str(path)],
            capture_output=True,
            env=env,
            timeout=300,
        )
        if proc.returncode == 0:
            return None
        return (proc.stderr + proc.stdout).decode("utf-8", "replace").strip()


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
    shutil.copytree(
        REPO / "bench",
        dest / "bench",
        ignore=shutil.ignore_patterns("gren_packages", ".gren", "app", "out*"),
    )
    roots["bench"] = dest / "bench"
    return roots


def sources(roots: dict[str, Path]) -> list[tuple[str, Path]]:
    """Every `.gren` *file* under the mirrors.

    `is_file` is not a formality: a bench directory has a `.gren/` build cache
    in it, which `rglob("*.gren")` matches as happily as a module.
    """
    found = []
    for tree in TREES:
        for f in sorted(roots[tree].rglob("*.gren")):
            if f.is_file():
                found.append((tree, f))
    return found


def rel(roots: dict[str, Path], tree: str, path: Path) -> str:
    return f"{tree}/{path.relative_to(roots[tree])}"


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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-f", "--filter", help="only sources whose path contains this")
    ap.add_argument("-v", "--verbose", action="store_true", help="show the diffs")
    ap.add_argument("--fmt-bin", type=Path, default=DEFAULT_FMT)
    ap.add_argument(
        "--gren-bin",
        help="backend binary, passed through to core-golden.py",
    )
    ap.add_argument(
        "--no-core",
        action="store_true",
        help="skip check 3 (the Core comparison), leaving parse and idempotence",
    )
    args = ap.parse_args()

    fmt = Formatter(args.fmt_bin)
    why = fmt.available()
    if why:
        print(f"formatter unavailable: {why}", file=sys.stderr)
        return 2

    roots = mirror(WORK / "first")
    files = sources(roots)
    if args.filter:
        files = [(t, f) for t, f in files if args.filter in rel(roots, t, f)]
    if not files:
        print("no sources matched", file=sys.stderr)
        return 1

    excused = known()

    # 1 — IT PARSES
    failures: list[str] = []
    stale: list[str] = []
    skipped: set[str] = set()
    changed = 0
    print(f"=== formatting {len(files)} source(s)")
    for tree, f in files:
        name = rel(roots, tree, f)
        before = f.read_bytes()
        err = fmt.format(f)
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
        if f.read_bytes() != before:
            changed += 1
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
        f"({changed} changed, {len(skipped)} known-unparseable)"
    )

    # 2 — IT IS IDEMPOTENT
    second = mirror(WORK / "second")
    # Start the second pass from the *formatted* text, not the original.
    for tree, f in files:
        name = rel(roots, tree, f)
        if name in skipped:
            continue
        dst = second[tree] / f.relative_to(roots[tree])
        shutil.copyfile(f, dst)
        err = fmt.format(dst)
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

    # 3 — IT DOES NOT CHANGE THE PROGRAM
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
    ]
    if args.gren_bin:
        cmd += ["--gren-bin", args.gren_bin]
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        print("\nformatting changed the Core — the diffs are above")
        return 1

    print("\nformatting changed no Core")
    return 0


if __name__ == "__main__":
    sys.exit(main())
