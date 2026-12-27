#!/usr/bin/env python3
"""Set Geng's version everywhere it is written (docs/releasing.md §RL23,
docs/m4-test-gaps.md §TG6.5).

    release/set-version.py VERSION [--tree DIR]

The version is written in the compiler's three places (`package.json`,
`gren.cabal`, `Meta.geng`), in `core`'s `Geng.version`, in every standard and
internal package's `geng.toml`, and in every tracked `geng.lock`'s entry for
one of them, a path dependency. 0.1.1 was set by hand in those places
(fc4d4e685 on 0.1_fixes); this is that list as a program, which the version
rehearsal (`harness/rehearse.py`) also runs.

What follows from the version is not written here. Recorded outputs that hold
it, digests over the standard library (`core-proved`, core-golden's
`deps.sha256`) and the simulation's recordings are made again by their gates.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def current(tree: Path) -> str:
    return json.loads((tree / "compiler" / "package.json").read_text())["version"]


def replace_once(path: Path, pattern: str, new: str, flags: int = re.M) -> None:
    text = path.read_text()
    changed, n = re.subn(pattern, new, text, count=1, flags=flags)
    if n != 1:
        sys.exit(f"{path}: no line matches {pattern!r}")
    path.write_text(changed)


def set_version(tree: Path, new: str) -> list[Path]:
    m = VERSION.match(new)
    if not m:
        sys.exit(f"{new!r} is not MAJOR.MINOR.PATCH")
    major, minor, patch = m.groups()
    old = current(tree)
    if old == new:
        return []
    touched = []

    def edit(rel: str, pattern: str, repl: str) -> None:
        path = tree / rel
        replace_once(path, pattern, repl)
        touched.append(path)

    edit("compiler/package.json", r'^(  "version": )"[^"]*"', rf'\g<1>"{new}"')
    edit("compiler/gren.cabal", r"^Version: .*$", f"Version: {new}")
    meta = "compiler/src/Meta.geng"
    edit(meta, r"major = \d+", f"major = {major}")
    edit(meta, r"minor = \d+", f"minor = {minor}")
    edit(meta, r"patch = \d+", f"patch = {patch}")
    geng = "std/core/src/Geng.geng"
    edit(geng, rf'^    Geng\.version == "{re.escape(old)}"$', f'    Geng.version == "{new}"')
    edit(geng, rf'^(version : String\nversion =\n    )"{re.escape(old)}"$', rf'\g<1>"{new}"')

    # The standard and internal packages, which are versioned with the
    # compiler, and each lock's entries for them.
    names = set()
    for toml in sorted(list(tree.glob("std/*/geng.toml")) + list(tree.glob("internal/*/geng.toml"))):
        text = toml.read_text()
        if not re.search(rf'^version = "{re.escape(old)}"$', text, re.M):
            continue
        name = re.search(r'^name = "([^"]+)"$', text, re.M)
        if name:
            names.add(name.group(1))
        toml.write_text(re.sub(rf'^version = "{re.escape(old)}"$', f'version = "{new}"', text, count=1, flags=re.M))
        touched.append(toml)
    tracked = subprocess.run(["git", "ls-files", "*geng.lock"], cwd=tree, capture_output=True, text=True, check=True).stdout.split()
    entry = re.compile(r'(\[\[package\]\]\nname = "([^"]+)"\nversion = )"' + re.escape(old) + r'"(\npath = )')
    for rel in tracked:
        if rel.startswith("vendor/"):
            continue
        path = tree / rel
        text = path.read_text()
        changed = entry.sub(lambda m: f'{m.group(1)}"{new}"{m.group(3)}' if m.group(2) in names else m.group(0), text)
        if changed != text:
            path.write_text(changed)
            touched.append(path)
    return touched


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("version")
    ap.add_argument("--tree", type=Path, default=Path(__file__).resolve().parent.parent)
    args = ap.parse_args()
    old = current(args.tree)
    touched = set_version(args.tree, args.version)
    print(f"{old} -> {args.version}: {len(touched)} file(s)")


if __name__ == "__main__":
    main()
